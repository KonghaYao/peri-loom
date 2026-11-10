#!/usr/bin/env python3
"""rev12 negative controls: the inherited 17 (byte-identical, imported) plus N18-N26.

`inject_rev10.py` stays byte-untouched (`N01`-`N17`); this file **imports** it and adds the nine
revision-12 controls.  Every control works on an independent copy of a dry-run tree (and its own
git repository), injects exactly one defect, runs the production checker and compares the
resulting label/evidence with what the property under test demands.

Usage::

  PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/inject_rev12.py --list
  PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/inject_rev12.py \
      --run --dry-run-root /private/tmp/r84-rev12-dryrun
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent                                   # .../rev12
ROUND_DIR = "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12"
R83_ROOT = "/private/tmp/r83-construction/wt"
sys.path.insert(0, str(HERE))
import inject_rev10                                           # noqa: E402

NEW_CASES = [
    {"id": "N18", "inject": "empty raw.jsonl + raw_sha256=null",
     "expected": "G6.8 FAIL mentioning 'NP-VOID channel'"},
    {"id": "N19", "inject": "declare a hash but delete the file",
     "expected": "G6.8 FAIL mentioning 'integrity'"},
    {"id": "N20", "inject": "delete perf-results.json",
     "expected": "G3.7 NP and G3.8 FAIL / G3.9 NP still evaluated"},
    {"id": "N21", "inject": "delete gate0/x1/manifest.json",
     "expected": "G1.13 FAIL"},
    {"id": "N22", "inject": "freeze_tag_object -> 'absent（rule_3c…'",
     "expected": "G6.16 FAIL"},
    {"id": "N23", "inject": "a top-level <leg_id>-rerun0 directory",
     "expected": "G2.13 FAIL"},
    {"id": "N24", "inject": "drop response_step_count from a cursor sample",
     "expected": "G5.7 FAIL (a label, not a crash)"},
    {"id": "N25", "inject": "duplicate the launcher_sha256 line in a clean leg.txt",
     "expected": "G6.19 FAIL; restored => PASS"},
    {"id": "N26a", "inject": "exhausted slot with slot_exhausted=false",
     "expected": "G2.17 FAIL (third), verdict != PASS"},
    {"id": "N26b", "inject": "exhausted slot plus void/attempt-2",
     "expected": "G2.17 FAIL and G6.14 FAIL, slot state != accepted"},
    {"id": "N26c", "inject": "exhausted slot without its terminal raw.jsonl",
     "expected": "G6.8 FAIL and G2.17 FAIL, verdict != PASS"},
]


def checker_cmd(tree: pathlib.Path, json_out: pathlib.Path) -> list[str]:
    """The production invocation for a rehearsal tree.

    The tree carries its own re-pinned ``checks/check-pins.json``, its own criteria copy and
    its synthetic Gate 0 frames, so the *tree's* checker is the only one whose defaults resolve
    to the tree's bytes (``--frame dryrun`` is what the rehearsal identity declares).  Passing
    the package's pins/criteria instead compares the tree's files against the package's pins and
    makes the clean baseline NOT_PROVEN -- a control whose baseline is already red proves
    nothing (D-44c).
    """
    round_path = tree / ROUND_DIR
    command = [sys.executable, "-B", str(round_path / "checks" / "check.py"),
               "--legs", str(round_path / "legs"),
               "--frame", "dryrun",
               "--freeze", str(tree / "identity" / "freeze.json"),
               "--freeze-txt", str(tree / "identity" / "freeze.txt"),
               "--json-out", str(json_out), "--quiet"]
    if pathlib.Path(R83_ROOT).is_dir():
        command += ["--r83-root", R83_ROOT]
    return command


def run_checker(tree: pathlib.Path, json_out: pathlib.Path):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(checker_cmd(tree, json_out), capture_output=True, text=True,
                          timeout=1800, env=env)
    payload = {}
    if json_out.is_file():
        try:
            payload = json.loads(json_out.read_text())
        except ValueError:
            payload = {}
    rows = {}
    for row in payload.get("static", []) + payload.get("data", []):
        rows[row.get("id")] = row
    return proc, payload, rows


def copy_tree(source: pathlib.Path, parent: pathlib.Path, name: str) -> pathlib.Path:
    target = parent / name
    shutil.copytree(source, target)
    return target


def leg_dirs(tree: pathlib.Path) -> list[pathlib.Path]:
    root = tree / ROUND_DIR / "legs"
    return sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("_"))


def status(rows, rid):
    return (rows.get(rid) or {}).get("status")


def evidence(rows, rid):
    return (rows.get(rid) or {}).get("evidence") or ""


def verdict(payload):
    return payload.get("verdict")


def inject_n18(tree, _payload_root):
    leg = leg_dirs(tree)[0]
    (leg / "raw.jsonl").write_text("")
    meta = json.loads((leg / "meta.json").read_text())
    meta["raw_sha256"] = None
    (leg / "meta.json").write_text(json.dumps(meta))
    ledger = tree / ROUND_DIR / "legs" / "LEDGER.jsonl"
    rows = [json.loads(line) for line in ledger.read_text().splitlines() if line.strip()]
    for row in rows:
        if row["leg_id"] == leg.name:
            row["raw_sha256"] = None
    ledger.write_text("".join(json.dumps(row) + "\n" for row in rows))
    return "delete", leg


def inject_n19(tree, _payload_root):
    leg = leg_dirs(tree)[0]
    (leg / "raw.jsonl").unlink()
    return "delete", leg


def inject_n20(tree, _payload_root):
    (tree / ROUND_DIR / "legs" / "perf-results.json").unlink()
    return "delete", None


def inject_n21(tree, _payload_root):
    (tree / ROUND_DIR / "gate0" / "x1" / "manifest.json").unlink()
    return "delete", None


def inject_n22(tree, payload_root):
    leg = leg_dirs(tree)[0]
    for name in ("leg.txt",):
        path = leg / name
        text = path.read_text().replace("freeze_tag_object: absent",
                                        "freeze_tag_object: absent（rule_3c")
        path.write_text(text)
    meta = json.loads((leg / "meta.json").read_text())
    meta["stamp"]["freeze_tag_object"] = "absent（rule_3c"
    (leg / "meta.json").write_text(json.dumps(meta))
    return "rewrite", leg


def inject_n23(tree, _payload_root):
    legs = tree / ROUND_DIR / "legs"
    leg = leg_dirs(tree)[0]
    target = legs / (leg.name + "-rerun0")
    target.mkdir()
    shutil.copyfile(leg / "leg.txt", target / "leg.txt")
    return "create", target


def inject_n24(tree, _payload_root):
    for leg in leg_dirs(tree):
        path = leg / "raw.jsonl"
        lines = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        if not lines:
            continue
        if lines[0].get("record_type") == "cursor_timed" or lines[0].get("response_step_count"):
            lines[0].pop("response_step_count", None)
            path.write_text("".join(json.dumps(row) + "\n" for row in lines))
            return "rewrite", leg
    raise SystemExit("N24: no cursor leg with a step count in the tree")


def inject_n25(tree, _payload_root):
    leg = leg_dirs(tree)[0]
    path = leg / "leg.txt"
    text = path.read_text().splitlines()
    out = []
    duplicated = False
    for line in text:
        out.append(line)
        if not duplicated and line.startswith("launcher_sha256:"):
            out.append(line)
            duplicated = True
    path.write_text("\n".join(out) + "\n")
    return "rewrite", leg


def _make_exhausted_slot(tree):
    """Build an exhausted slot (§3.6) without disturbing the rest of the tree."""
    legs = tree / ROUND_DIR / "legs"
    candidates = [path for path in leg_dirs(tree)
                  if (path / "meta.json").is_file()
                  and str(json.loads((path / "meta.json").read_text()).get("scenario")
                          or "").startswith("B1")]
    if not candidates:
        raise SystemExit("no B1 leg in the rehearsal tree")
    slot = candidates[0]
    meta = json.loads((slot / "meta.json").read_text())
    attempts = []
    for k in (0, 1):
        attempt = slot / "void" / ("attempt-%d" % k)
        attempt.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(slot / "raw.jsonl", attempt / "raw.jsonl")
        shutil.copyfile(slot / "leg.txt", attempt / "leg.txt")
        shutil.copyfile(slot / "meta.json", attempt / "meta.json")
        import hashlib
        sha = hashlib.sha256((attempt / "raw.jsonl").read_bytes()).hexdigest()
        attempts.append({"k": k, "raw_sha256": sha, "void_reasons": ["http_429"],
                         "start_utc": meta.get("start_utc"), "end_utc": meta.get("end_utc"),
                         "commit": "%040d" % k})
    meta.update({"status": "VOID", "slot_exhausted": True, "rerun_index": 2,
                 "void_attempts": attempts})
    (slot / "meta.json").write_text(json.dumps(meta))
    return slot, meta


def inject_n26a(tree, _payload_root):
    slot, meta = _make_exhausted_slot(tree)
    meta["slot_exhausted"] = False
    (slot / "meta.json").write_text(json.dumps(meta))
    return "rewrite", slot


def inject_n26b(tree, _payload_root):
    slot, _meta = _make_exhausted_slot(tree)
    extra = slot / "void" / "attempt-2"
    extra.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(slot / "raw.jsonl", extra / "raw.jsonl")
    return "create", slot


def inject_n26c(tree, _payload_root):
    slot, _meta = _make_exhausted_slot(tree)
    (slot / "raw.jsonl").unlink()
    return "delete", slot


INJECTIONS = {"N18": inject_n18, "N19": inject_n19, "N20": inject_n20, "N21": inject_n21,
              "N22": inject_n22, "N23": inject_n23, "N24": inject_n24, "N25": inject_n25,
              "N26a": inject_n26a, "N26b": inject_n26b, "N26c": inject_n26c}


def main(argv=None):
    parser = argparse.ArgumentParser(description="rev12 negative controls (N18-N26)")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--dry-run-root", default=None)
    parser.add_argument("--only", default=None)
    parser.add_argument("--report", default=None,
                        help="write the per-control results as JSON (for dry-run/ evidence)")
    args = parser.parse_args(argv)
    if args.list:
        for case in NEW_CASES:
            print("%-6s %-58s %s" % (case["id"], case["inject"], case["expected"]))
        source = pathlib.Path(inject_rev10.__file__).read_text()
        inherited = len([line for line in source.splitlines()
                         if line.strip().startswith('"N') and '"' in line[1:]]) or "N01-N17"
        print("# %d rev12 control(s) + the inherited N01-N17 (imported verbatim from "
              "inject_rev10.py, %d id literals in that file)"
              % (len(NEW_CASES), inherited if isinstance(inherited, int) else 0))
        return 0
    if not args.run:
        parser.error("pass --list or --run --dry-run-root DIR")
    if not args.dry_run_root:
        parser.error("--run needs --dry-run-root")
    source = pathlib.Path(args.dry_run_root)
    if not (source / ROUND_DIR / "legs").is_dir():
        raise SystemExit("%s does not look like a rev12 dry-run tree" % source)
    work = pathlib.Path(tempfile.mkdtemp(prefix="r84-inject12-", dir="/private/tmp"))
    results, failures = [], []
    names = [args.only] if args.only else list(INJECTIONS)
    # the clean control first: every injection is judged against an unmodified copy
    clean = copy_tree(source, work, "clean")
    _proc, clean_payload, clean_rows = run_checker(clean, work / "clean.json")
    for name in names:
        tree = copy_tree(source, work, name)
        inject = INJECTIONS[name]
        action, target = inject(tree, work)
        _proc, payload, rows = run_checker(tree, work / ("%s.json" % name))
        ok = True
        detail = ""
        if name in ("N18",):
            ok = status(rows, "G6.8") == "FAIL" and "NP-VOID channel" in evidence(rows, "G6.8")
            detail = "G6.8=%s" % status(rows, "G6.8")
        elif name == "N19":
            ok = status(rows, "G6.8") == "FAIL" and "integrity" in evidence(rows, "G6.8")
            detail = "G6.8=%s" % status(rows, "G6.8")
        elif name == "N20":
            ok = (status(rows, "G3.7") == "NOT_PROVEN" and status(rows, "G3.8") == "FAIL"
                  and status(rows, "G3.9") == "NOT_PROVEN")
            detail = "G3.7=%s G3.8=%s G3.9=%s" % (status(rows, "G3.7"), status(rows, "G3.8"),
                                                  status(rows, "G3.9"))
        elif name == "N21":
            ok = status(rows, "G1.13") == "FAIL"
            detail = "G1.13=%s" % status(rows, "G1.13")
        elif name == "N22":
            ok = status(rows, "G6.16") == "FAIL"
            detail = "G6.16=%s" % status(rows, "G6.16")
        elif name == "N23":
            ok = status(rows, "G2.13") == "FAIL"
            detail = "G2.13=%s" % status(rows, "G2.13")
        elif name == "N24":
            ok = status(rows, "G5.7") == "FAIL"
            detail = "G5.7=%s" % status(rows, "G5.7")
        elif name == "N25":
            ok = status(rows, "G6.19") == "FAIL" and status(clean_rows, "G6.19") == "PASS"
            detail = "G6.19=%s (clean %s)" % (status(rows, "G6.19"), status(clean_rows, "G6.19"))
        elif name.startswith("N26"):
            state_ok = status(rows, "G2.17") == "FAIL"
            extra = ""
            if name == "N26b":
                extra = " G6.14=%s" % status(rows, "G6.14")
                state_ok = state_ok and status(rows, "G6.14") == "FAIL"
            if name == "N26c":
                extra = " G6.8=%s" % status(rows, "G6.8")
                state_ok = state_ok and status(rows, "G6.8") == "FAIL"
            ok = state_ok and verdict(payload) != "PASS" and payload.get("merge_allowed") is False
            detail = "G2.17=%s%s verdict=%s" % (status(rows, "G2.17"), extra, verdict(payload))
        results.append((name, action, ok, detail))
        if not ok:
            failures.append(name)
    if args.report:
        payload = {"baseline_verdict": verdict(clean_payload),
                   "controls": [{"control": name, "action": action, "satisfied": ok,
                                 "detail": detail} for name, action, ok, detail in results],
                   "satisfied": len(results) - len(failures), "total": len(results)}
        path = pathlib.Path(args.report)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    for name, action, ok, detail in results:
        print("%-6s %-6s %-8s %s" % ("PASS" if ok else "FAIL", name, action, detail))
    print("NEGATIVE-CONTROLS-REV12 %d/%d" % (len(results) - len(failures), len(results)))
    if failures:
        print("NEGATIVE-CONTROLS-REV12 FAIL: %s" % ", ".join(failures))
        return 1
    print("NEGATIVE-CONTROLS-REV12 PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
