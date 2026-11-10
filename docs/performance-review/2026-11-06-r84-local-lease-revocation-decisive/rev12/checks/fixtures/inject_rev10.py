#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Negative controls for the revision-10 instrument (design §4.4, 17+ cases).

Each control copies the *complete* dry-run tree (including its git history), applies exactly
one mutation, runs the frozen checker on the copy and asserts that the named check turns red
with a readable message.  A control that fails to flip its own check is a FAIL of the control,
not a pass of the instrument.

Report: ``dry-run/negative-controls.md`` (+ ``.json``).
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent                                   # .../rev10
CHECK = ROOT / "checks" / "check.py"
R83 = "/private/tmp/r83-construction/wt"


def run(cmd, cwd, env=None):
    proc = subprocess.run(cmd, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          env=env)
    return proc.returncode, proc.stdout.decode("utf-8", "replace"), proc.stderr.decode("utf-8", "replace")


def read_json(path):
    return json.loads(pathlib.Path(path).read_text())


def write_json(path, payload):
    pathlib.Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def checker_status(tree, criteria=None, check_py=None, extra_env=None):
    """Run the checker on one tree and return ``{id: (status, evidence)}`` + verdict."""
    out = pathlib.Path(tree) / "checker.json"
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if extra_env:
        env.update(extra_env)
    code, stdout, stderr = run([sys.executable, "-B", str(check_py or CHECK),
                                "--legs", str(pathlib.Path(tree) / "legs"),
                                "--criteria", str(criteria or (ROOT / "criteria.json")),
                                "--r83-root", R83,
                                "--freeze", str(pathlib.Path(tree) / "identity/freeze.json"),
                                "--freeze-txt", str(pathlib.Path(tree) / "identity/freeze.txt"),
                                "--json-out", str(out), "--quiet"], ROOT, env=env)
    if not out.is_file():
        return {}, "CHECKER-ERROR", (stdout + stderr)[-400:]
    report = read_json(out)
    status = {}
    for item in report.get("static", []) + report.get("data", []):
        status[item["id"]] = (item["status"], item["evidence"])
    return status, report.get("verdict"), ""


def first_line(text, needle=None):
    for line in (text or "").splitlines():
        if needle is None or needle in line:
            return line.strip()
    return (text or "").splitlines()[0].strip() if text else ""


def edit_leg(tree, leg_id, mutator):
    path = pathlib.Path(tree) / "legs" / leg_id / "raw.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    rows = mutator(rows)
    path.write_text("".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows))


def edit_meta(tree, leg_id, mutator):
    path = pathlib.Path(tree) / "legs" / leg_id / "meta.json"
    meta = read_json(path)
    mutator(meta)
    write_json(path, meta)


def edit_leg_txt(tree, leg_id, mutator):
    path = pathlib.Path(tree) / "legs" / leg_id / "leg.txt"
    lines = path.read_text().splitlines()
    path.write_text("\n".join(mutator(lines)) + "\n")


def edit_ledger(tree, mutator):
    path = pathlib.Path(tree) / "legs" / "LEDGER.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    rows = mutator(rows)
    path.write_text("".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows))


# ---------------------------------------------------------------------------------------
# the controls
# ---------------------------------------------------------------------------------------
def control_delete_execute(tree):
    """A1: drop one execute entry from a real F1 record (the reply had 2 entries)."""
    edit_leg(tree, "f1-json-a-r1-1",
             lambda rows: [dict(row, response_execute_entries=0, response_total_entries=1)
                           if row.get("phase") == "timed" and row.get("response_execute_entries")
                           else row for row in rows])


def control_replace_entry_type(tree):
    """A2: replace the execute entry with an error entry (B1 slot -> platform signature)."""
    edit_leg(tree, "b1-json-c-r1-1",
             lambda rows: [dict(row, response_execute_entries=19, response_error_entries=1)
                           if row.get("phase") == "timed" else row for row in rows])


def control_duplicate_entry(tree):
    """A3: duplicate one execute entry (total becomes request+1)."""
    edit_leg(tree, "f1-json-a-r1-2",
             lambda rows: [dict(row, response_execute_entries=2, response_total_entries=3)
                           if row.get("phase") == "timed" else row for row in rows])


def control_request_entries_bypass(tree):
    """A4: the revision-9 self-satisfying bypass -- drop an execute *and* set request=total."""
    edit_leg(tree, "f1-json-c-r1-1",
             lambda rows: [dict(row, request_entries=1, response_execute_entries=0,
                                response_total_entries=1)
                           if row.get("phase") == "timed" else row for row in rows])


def control_missing_meta_stamp(tree):
    edit_meta(tree, "l1-json-c-r1-1", lambda meta: meta.pop("stamp", None))


def control_stamp_mismatch(tree):
    def mutate(meta):
        meta["stamp"]["criteria_sha256"] = "f" * 64
    edit_meta(tree, "l1-json-c-r1-2", mutate)


def control_stamp_misplaced(tree):
    edit_leg_txt(tree, "l1-json-f-r1-1",
                 lambda lines: [line.replace("freeze_tree:", "freeze_tree_typo:")
                                for line in lines])


def control_ledger_order(tree):
    """Two rows swapped: start_utc no longer monotonic."""
    def mutate(rows):
        rows = list(rows)
        rows[2], rows[3] = rows[3], rows[2]
        return rows
    edit_ledger(tree, mutate)


def control_ledger_missing_row(tree):
    edit_ledger(tree, lambda rows: rows[:-1])


def control_ledger_extra_row(tree):
    def mutate(rows):
        extra = dict(rows[-1])
        extra["leg_id"] = "l1-json-c-r1-99"
        return rows + [extra]
    edit_ledger(tree, mutate)


def control_proto_top_level(tree):
    """F: the revision-9 assumption -- a protobuf record whose mask found no span."""
    edit_leg(tree, "f1-protobuf-a-r1-1",
             lambda rows: [dict(row, response_mask_span_keys=[], response_mask_span_count=0)
                           if row.get("phase") == "timed" else row for row in rows])


def control_proto_field_outside_scope(tree):
    """E: a span key outside the closed protobuf set (StreamResponse 3..8)."""
    edit_leg(tree, "f1-protobuf-c-r1-1",
             lambda rows: [dict(row, response_mask_span_keys=["field-3-varint"],
                                response_mask_span_count=1)
                           if row.get("phase") == "timed" else row for row in rows])


def control_cursor_step_mismatch(tree):
    """G: the structural step count no longer matches the mask/request."""
    edit_leg(tree, "h1-json-cursor-c-r1-1",
             lambda rows: [dict(row, response_step_count=2) if row.get("record_type") == "cursor_timed"
                           else row for row in rows])


def control_threshold_changed(tree):
    """One of the 40 thresholds edited in the *criteria* copy used by the checker."""
    path = pathlib.Path(tree) / "criteria.json"
    shutil.copyfile(ROOT / "criteria.json", path)
    text = path.read_text()
    changed = text.replace('"x1_throughput_floor": 0.9', '"x1_throughput_floor": 0.91', 1)
    if changed == text:
        raise RuntimeError("threshold literal not found")
    path.write_text(changed)
    return {"criteria": str(path)}


def _package_copy(tree):
    """A copy of the whole rev10 package (the only way to reach the frozen pins)."""
    copy = pathlib.Path(tree) / "package"
    def ignore(directory, names):
        skipped = [name for name in names if name == "__pycache__" or name.endswith(".pyc")]
        if os.path.abspath(directory) == str(ROOT) and "MANIFEST.sha256" in names:
            skipped.append("MANIFEST.sha256")     # the package manifest itself is not pinned
        return skipped
    shutil.copytree(ROOT, copy, ignore=ignore)
    # the checker resolves the LEGS through --legs, the pins through its own directory
    return copy


def control_plan_changed(tree):
    copy = _package_copy(tree)
    path = copy / "legs" / "plan.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "legs" / "plan.txt", path)
    lines = path.read_text().splitlines()
    for index, line in enumerate(lines):
        if line and not line.startswith("#"):
            parts = line.split("|")
            parts[5] = str(int(parts[5]) + 1)          # a port the frozen plan does not use
            lines[index] = "|".join(parts)
            break
    path.write_text("\n".join(lines) + "\n")
    return copy


def control_drivers_changed(tree):
    copy = _package_copy(tree)
    path = copy / "legs" / "drivers.sha256"
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "legs" / "drivers.sha256", path)
    path.write_text(path.read_text().replace("lines=", "lines=0", 1))
    return copy


def control_leg_commit_mismatch(tree):
    """A LEGGER row pinned to the campaign commit: its committer time is outside the window."""
    _, campaign, _ = run(["git", "log", "--format=%H", "-1", "--grep", "^r84-campaign:"], tree)
    commit = campaign.strip().splitlines()[0]
    def mutate(rows):
        rows[0] = dict(rows[0], commit=commit)
        return rows
    edit_ledger(tree, mutate)


CONTROLS = [
    ("N01", "delete one execute entry (JSON)", control_delete_execute, "G5.8"),
    ("N02", "replace the execute entry with an error entry (B1)", control_replace_entry_type,
     "G5.8", "NOT_PROVEN"),
    ("N03", "duplicate one execute entry", control_duplicate_entry, "G5.8"),
    ("N04", "request_entries self-satisfying bypass (rev9 write)", control_request_entries_bypass,
     "G5.8"),
    ("N05", "meta.stamp removed", control_missing_meta_stamp, "G6.6"),
    ("N06", "meta.stamp differs from leg.txt", control_stamp_mismatch, "G6.6"),
    ("N07", "leg.txt stamp key misplaced", control_stamp_misplaced, "G6.6"),
    ("N08", "LEDGER rows out of order", control_ledger_order, "G6.9"),
    ("N09", "LEDGER misses the last row", control_ledger_missing_row, "G6.8"),
    ("N10", "LEDGER carries an unknown leg", control_ledger_extra_row, "G6.8"),
    ("N11", "protobuf mask flattened to the top level (defect F)", control_proto_top_level, "G5.7"),
    ("N12", "protobuf span outside the closed field set", control_proto_field_outside_scope, "G5.7"),
    ("N13", "cursor structural step count wrong (defect G)", control_cursor_step_mismatch, "G5.7"),
    ("N14", "one of the 40 thresholds edited", control_threshold_changed, "G1.7"),
    ("N15", "plan.txt port edited", control_plan_changed, "G1.9"),
    ("N16", "drivers.sha256 edited", control_drivers_changed, "G1.9"),
    ("N17", "a LEDGER row pinned to the wrong commit", control_leg_commit_mismatch, "G6.10"),
]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("source", help="the passing dry-run tree")
    parser.add_argument("--out", default="/private/tmp/r84-rev10-dryrun-neg")
    parser.add_argument("--report", default="/private/tmp/r84-rev11-neg-report")
    args = parser.parse_args(argv)
    source = pathlib.Path(args.source)
    out = pathlib.Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    baseline, base_verdict, base_error = checker_status(source)
    results = []
    for entry in CONTROLS:
        name, title, func, target = entry[:4]
        expect = entry[4] if len(entry) > 4 else "FAIL"
        tree = out / name
        shutil.copytree(source, tree)
        criteria = check_py = None
        try:
            extra = func(tree)
            if isinstance(extra, pathlib.Path):
                check_py = extra / "checks" / "check.py"
                criteria = extra / "criteria.json"
            elif isinstance(extra, dict) and "criteria" in extra:
                criteria = pathlib.Path(extra["criteria"])
            elif extra:
                criteria = pathlib.Path(extra)
        except Exception as exc:                                  # noqa: BLE001 - reported
            results.append({"control": name, "title": title, "expected_check": target,
                            "status": "CONTROL-ERROR", "evidence": "%s: %s" % (type(exc).__name__,
                                                                              exc)})
            continue
        status, verdict, error = checker_status(tree, criteria, check_py)
        got_status, evidence = status.get(target, ("ABSENT", ""))
        flipped = got_status in ("FAIL", "NOT_PROVEN") and verdict != base_verdict or \
            (got_status == "FAIL")
        # a control is satisfied only when the *named* check is red and the verdict is not PASS
        ok = got_status == expect and verdict != "PASS"
        results.append({
            "control": name, "title": title, "expected_check": target,
            "check_status": got_status, "verdict": verdict,
            "satisfied": ok,
            "evidence": first_line(evidence),
            "baseline_status": baseline.get(target, ("ABSENT", ""))[0],
        })
        print("%-4s %-52s %-6s %-9s %s"
              % (name, title, target, got_status, first_line(evidence)[:90]))
    satisfied = sum(1 for item in results if item.get("satisfied"))
    report_dir = pathlib.Path(args.report)
    report_dir.mkdir(parents=True, exist_ok=True)
    write_json(report_dir / "negative-controls.json",
               {"baseline_verdict": base_verdict, "controls": results,
                "satisfied": satisfied, "total": len(results)})
    lines = ["# r84 rev10 dry-run negative controls", "",
             "baseline verdict: `%s`  |  controls satisfied: **%d/%d**"
             % (base_verdict, satisfied, len(results)), "",
             "| # | control | expected check | check status | verdict | message |",
             "|---|---|---|---|---|---|"]
    for item in results:
        lines.append("| %s | %s | %s | %s | %s | `%s` |"
                     % (item["control"], item["title"], item["expected_check"],
                        item.get("check_status", item.get("status")), item.get("verdict", "-"),
                        (item.get("evidence") or "").replace("|", "\\|")[:150]))
    (report_dir / "negative-controls.md").write_text("\n".join(lines) + "\n")
    print("NEGATIVE-CONTROLS %d/%d" % (satisfied, len(results)))
    return 0 if satisfied == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
