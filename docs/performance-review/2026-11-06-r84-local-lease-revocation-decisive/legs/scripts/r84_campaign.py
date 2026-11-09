#!/usr/bin/env python3
"""r84 campaign wrapper: one leg at a time, resource gate, LEDGER commit, rule_8 message.

This is the `meta_scenario_writer` named by
`criteria.json -> performance.scenarios[X1S.c8-sustained]`:
it is the only place that decides which frozen scenario string a leg carries, and it
refuses to continue when `meta.json.scenario` / `leg.txt scenario:` disagree with the
frozen plan (for X1S that string is exactly `X1S.c8-sustained`).

Frozen procedure implemented here (see protocol.md §4–§8):
  resource gate -> legrun.py -> stamp/scenario check -> append legs/LEDGER.jsonl ->
  commit *only* that file with the rule_8 message -> verify the commit -> >= 2 s gap

Usage:
  python3 legs/scripts/r84_campaign.py --dry-run          # print the 84-leg plan + rule_8 messages
  python3 legs/scripts/r84_campaign.py                    # full campaign
  python3 legs/scripts/r84_campaign.py --first 3 --last 12
  python3 legs/scripts/r84_campaign.py --closing          # finishing r84-campaign commit

A dry run performs no measurement and writes nothing; it exists so the plan, the
scenario strings and the commit messages can be checked before any leg starts.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import leglib  # noqa: E402

PLAN = leglib.LEGS / "plan.txt"
LEDGER = leglib.LEGS / "LEDGER.jsonl"
RULE8_LEG = re.compile(
    r"^r84-leg: leg_id=(?P<leg>[a-z0-9-]+) scenario=(?P<sc>[A-Za-z0-9._-]+) "
    r"arm=(?P<arm>[ACF]) round=(?P<r>[12]) index=(?P<i>[1-4]) "
    r"criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40})$")
RULE8_CAMPAIGN = re.compile(
    r"^r84-campaign: criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40}) "
    r"legs=(?P<n>[0-9]+)$")
GAP_SECONDS = 2.0


def read_plan() -> list[dict]:
    rows = []
    for line in PLAN.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        scenario, protocol, arm, round_index, index, port, rerun = line.split("|")
        rows.append({"scenario": scenario, "protocol": protocol, "arm": arm,
                     "round": int(round_index), "index": int(index), "port": int(port),
                     "rerun_index": int(rerun)})
    return rows


def slug(row: dict) -> str:
    base = "%s-%s-%s-r%d-%d" % (row["scenario"].split(".")[0].lower(), row["protocol"].lower(),
                                row["arm"].lower(), row["round"], row["index"])
    return base + ("-rerun%d" % row["rerun_index"] if row["rerun_index"] else "")


def criteria_sha16() -> str:
    return leglib.sha256_file(leglib.D / "criteria.json")[:16]


def freeze_commit() -> str:
    value = leglib.frozen_field("freeze_commit") or ""
    if not re.fullmatch(r"[0-9a-f]{40}", value):
        raise SystemExit("freeze.txt has no 40-hex freeze_commit; cannot build rule_8 messages")
    return value


def message(row: dict) -> str:
    text = ("r84-leg: leg_id=%s scenario=%s arm=%s round=%d index=%d criteria_sha16=%s "
            "freeze=%s" % (slug(row), row["scenario"], row["arm"], row["round"],
                           row["index"], criteria_sha16(), freeze_commit()))
    if not RULE8_LEG.match(text):
        raise SystemExit("rule_8 message does not match: %s" % text)
    return text


def check_scenario_stamp(row: dict, leg_dir: pathlib.Path) -> list[str]:
    """The meta_scenario_writer contract: meta.json and leg.txt must both carry the
    frozen scenario string, and the five rule_3a stamps must be present and identical."""
    problems = []
    meta_path = leg_dir / "meta.json"
    leg_txt = leg_dir / "leg.txt"
    if not meta_path.exists() or not leg_txt.exists():
        return ["missing meta.json or leg.txt"]
    meta = json.loads(meta_path.read_text())
    if meta.get("scenario") != row["scenario"]:
        problems.append("meta.json.scenario=%r != %r" % (meta.get("scenario"), row["scenario"]))
    fields = {}
    for line in leg_txt.read_text().splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            fields[key.strip()] = value.strip()
    if fields.get("scenario") != row["scenario"]:
        problems.append("leg.txt scenario=%r != %r" % (fields.get("scenario"), row["scenario"]))
    stamp = meta.get("stamp") or {}
    for name in ("criteria_sha256", "criteria_commit", "freeze_tree", "protocol_sha256"):
        if not stamp.get(name):
            problems.append("meta.json.stamp.%s missing" % name)
        if fields.get(name) != (stamp.get(name) or ""):
            problems.append("leg.txt %s != meta.json.stamp.%s" % (name, name))
    if fields.get("freeze_tag_object") in (None, ""):
        problems.append("leg.txt freeze_tag_object missing")
    if stamp.get("criteria_commit") != freeze_commit():
        problems.append("criteria_commit != freeze.txt freeze_commit")
    return problems


def append_ledger(row: dict, leg_dir: pathlib.Path) -> None:
    raw = leg_dir / "raw.jsonl"
    record = {"leg_id": slug(row), "scenario": row["scenario"], "arm": row["arm"],
              "round": row["round"], "index": row["index"],
              "start_utc": None, "end_utc": None, "raw_sha256": None,
              "soak_raw_sha256": None}
    meta = json.loads((leg_dir / "meta.json").read_text())
    record["start_utc"] = meta.get("start_utc")
    record["end_utc"] = meta.get("end_utc")
    record["raw_sha256"] = leglib.sha256_file(raw) if raw.exists() else None
    soak_raw = leg_dir / "soak" / "raw.jsonl"
    record["soak_raw_sha256"] = leglib.sha256_file(soak_raw) if soak_raw.exists() else None
    with LEDGER.open("a") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def commit_ledger(text: str) -> dict:
    add = subprocess.run(["git", "-C", str(leglib.WT), "add", "-f", str(LEDGER)],
                         capture_output=True, text=True, check=False)
    commit = subprocess.run(["git", "-C", str(leglib.WT), "commit", "-m", text, "--", str(LEDGER)],
                            capture_output=True, text=True, check=False)
    head = subprocess.run(["git", "-C", str(leglib.WT), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=False).stdout.strip()
    files = subprocess.run(["git", "-C", str(leglib.WT), "show", "--name-only",
                            "--pretty=format:", "HEAD"],
                           capture_output=True, text=True, check=False).stdout.split()
    return {"add_exit": add.returncode, "commit_exit": commit.returncode,
            "commit_stderr": commit.stderr.strip()[-400:], "head": head,
            "files": files, "ok": commit.returncode == 0 and files == [
                str(LEDGER.relative_to(leglib.WT))]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, default=0)
    parser.add_argument("--closing", action="store_true")
    arguments = parser.parse_args()

    plan = read_plan()
    if arguments.dry_run:
        for number, row in enumerate(plan, 1):
            print("%02d %s %s" % (number, message(row), "port=%d" % row["port"]))
        print("# legs=%d ports=%d-%d" % (len(plan), plan[0]["port"], plan[-1]["port"]))
        return 0

    if arguments.closing:
        text = ("r84-campaign: criteria_sha16=%s freeze=%s legs=%d"
                % (criteria_sha16(), freeze_commit(), len(plan)))
        if not RULE8_CAMPAIGN.match(text):
            raise SystemExit("rule_8 closing message does not match: %s" % text)
        result = commit_ledger(text)
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["ok"] else 2

    for number, row in enumerate(plan, 1):
        if number < arguments.first:
            continue
        if arguments.last and number > arguments.last:
            break
        gate = subprocess.run([sys.executable, str(leglib.D / "legs" / "scripts" /
                                                   "resource_check.py")],
                              capture_output=True, text=True, check=False)
        if gate.returncode != 0:
            raise SystemExit("resource gate failed at leg %d: %s" % (number, gate.stdout))
        run = subprocess.run([sys.executable, str(leglib.D / "legs" / "scripts" / "legrun.py"),
                              "--scenario", row["scenario"], "--protocol", row["protocol"],
                              "--arm", row["arm"], "--round", str(row["round"]),
                              "--leg-index", str(row["index"]), "--port", str(row["port"]),
                              "--rerun-index", str(row["rerun_index"])],
                             capture_output=True, text=True, check=False)
        sys.stdout.write(run.stdout)
        sys.stderr.write(run.stderr[-2000:])
        leg_dir = leglib.LEGS / slug(row)
        problems = check_scenario_stamp(row, leg_dir)
        if problems:
            raise SystemExit("leg %d stamp/scenario problems: %s" % (number, problems))
        append_ledger(row, leg_dir)
        result = commit_ledger(message(row))
        if not result["ok"]:
            raise SystemExit("LEDGER commit failed at leg %d: %s" % (number, result))
        print(json.dumps({"leg": number, "commit": result["head"],
                          "status": json.loads((leg_dir / "meta.json").read_text()).get("status")},
                         ensure_ascii=False))
        time.sleep(GAP_SECONDS)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
