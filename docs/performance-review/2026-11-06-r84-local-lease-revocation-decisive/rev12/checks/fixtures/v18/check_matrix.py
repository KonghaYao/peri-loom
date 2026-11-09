#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V18 (design §5.3) — the **25** crash-immunity inputs against the *live* ``check.py``.

Design §0.3 S-A / §5.3 / §6.1 put the 25-item matrix *before* the campaign: every input must
produce

  * exactly one ``VERDICT:`` / ``GATES:`` / ``MERGE_ALLOWED:`` / ``EXIT_SEMANTICS:`` line,
  * no ``Traceback``,
  * a parseable ``--json-out`` (item 21 is the documented exception: the frozen code-2
    semantics allow no JSON, but ``VERDICT: CHECKER_ERROR`` must be printed),
  * ``exit == EXIT_BY_SEMANTICS[report["exit_semantics"]]`` (F-5: the *semantics* map, not the
    verdict string),
  * ``merge_allowed is false`` and ``verdict != PASS``,
  * the **target gate's** state from the §5.3 table, and
  * exit-code union ``{1,2,3,5}`` with ``6 ∉ union`` (V18b: ``PENDING_RERUN`` is a total
    projection but unreachable on self-consistent evidence — ``G2.17`` folds it first).

The 25 inputs are the design's table verbatim:

  | 1-18 | the six gates x {A zero sample, B field missing, C illegal value} |
  | 19-21 | package level: ``legs/`` empty, ``legs/`` absent, ``criteria.json`` unparseable |
  | 22-25 | the v6 shapes: ``meta.rerun_index="abc"``, ``meta.status={"x":1}``,
           ``leg.txt`` ``round: abc``, ``perf-results.json`` invalid JSON |

Axis **D** (legs present, zero timed samples) is the fixture shape for items 8/10/11, exactly
as §5.3.2 defines it.

The base tree is the §5.3.2 rehearsal: ``make_campaign_rev12.py`` builds an 84-leg dataset
whose six gates are PASS by construction, and every item is one mutation of *that* tree.  The
base is judged first (a non-PASS resting label invalidates every row below it), then each
mutation is run on its own copy.

Usage::

  # build the base and run all 25
  PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/v18/check_matrix.py --build
  # reuse an existing rehearsal tree
  PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/v18/check_matrix.py --dry-run-root DIR
  # one item (debugging)
  ... --dry-run-root DIR --only 10

Exit 0 iff all 25 inputs match.  Nothing here is measurement data: this is an instrument
fixture, and the design's §5.3.2(6) says it never enters the frozen evidence face.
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
CHECKS = HERE.parent.parent                     # .../rev12/checks
ROOT = CHECKS.parent                            # .../rev12
sys.path.insert(0, str(CHECKS))
import check as checker                          # noqa: E402

ROUND_DIR = "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12"
DEFAULT_R83 = "/private/tmp/r83-construction/wt"
SCRATCH = "/private/tmp"


# ======================================================================================
# output parsing (the four terminal lines are the contract, §0.3 / §6.3 item 9)
# ======================================================================================
def parse_lines(stdout):
    out = {"verdict": [], "gates": [], "merge": [], "exit_semantics": []}
    for line in stdout.splitlines():
        if line.startswith("VERDICT:"):
            out["verdict"].append(line.split(":", 1)[1].strip())
        elif line.startswith("GATES:"):
            out["gates"].append(line.split(":", 1)[1].strip())
        elif line.startswith("MERGE_ALLOWED:"):
            out["merge"].append(line.split(":", 1)[1].strip())
        elif line.startswith("EXIT_SEMANTICS:"):
            out["exit_semantics"].append(line.split(":", 1)[1].strip())
    return out


def gate_labels(line):
    labels = {}
    for token in (line or "").split():
        name, _, value = token.partition("=")
        if name and value:
            labels[name] = value
    return labels


# ======================================================================================
# mutations: one per item, each a pure function of the copied tree
# ======================================================================================
def _legs(tree):
    return tree / ROUND_DIR / "legs"


def _leg_dirs(tree, prefixes):
    legs = _legs(tree)
    if not legs.is_dir():
        return []
    return sorted(path for path in legs.iterdir()
                  if path.is_dir() and not path.name.startswith("_")
                  and path.name.split("-")[0] in prefixes)


def _strip_field(paths, field):
    for path in paths:
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        with path.open("w") as handle:
            for row in rows:
                row.pop(field, None)
                handle.write(json.dumps(row, sort_keys=True) + "\n")


def _scale_field(paths, field, factor, phase=None):
    for path in paths:
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        for row in rows:
            if phase is not None and row.get("phase") != phase:
                continue
            if field in row and row[field] is not None:
                row[field] = float(row[field]) * factor
        with path.open("w") as handle:
            for row in rows:
                handle.write(json.dumps(row, sort_keys=True) + "\n")


def _strip_blocks(paths, field):
    for path in paths:
        doc = json.loads(path.read_text())
        for block in doc.get("blocks", []):
            block.pop(field, None)
        path.write_text(json.dumps(doc, sort_keys=True) + "\n")


def _scale_blocks(paths, field, factor, warmup=None):
    for path in paths:
        doc = json.loads(path.read_text())
        for block in doc.get("blocks", []):
            if warmup is not None and bool(block.get("warmup")) is not warmup:
                continue
            if field in block and block[field] is not None:
                block[field] = float(block[field]) * factor
        path.write_text(json.dumps(doc, sort_keys=True) + "\n")


# ---- A axis: the gate's scenario leg set is missing -----------------------------------
def item_1(tree):
    for path in _leg_dirs(tree, ("b1", "f1", "l1")):
        shutil.rmtree(path)


def item_4(tree):
    for path in _leg_dirs(tree, ("h1",)):
        shutil.rmtree(path)


def item_7(tree):
    for path in _leg_dirs(tree, ("x1s",)):
        shutil.rmtree(path)


def item_13(tree):
    for path in _leg_dirs(tree, ("w1",)):
        shutil.rmtree(path)


def item_16(tree):
    for path in _leg_dirs(tree, ("f1",)):
        shutil.rmtree(path)


# ---- B axis: the field the gate depends on is missing ---------------------------------
def item_2(tree):
    _strip_field([path / "raw.jsonl" for path in _leg_dirs(tree, ("b1", "f1", "l1"))],
                 "duration_ms")


def item_5(tree):
    _strip_field([path / "raw.jsonl" for path in _leg_dirs(tree, ("h1",))], "duration_ms")


def item_8(tree):
    # D axis: the legs are on disk, the timed blocks carry no wall_ms.
    _strip_blocks([path / "soak" / "summary.json" for path in _leg_dirs(tree, ("x1s",))],
                  "wall_ms")


def item_10(tree):
    # D axis + §3.6: the X1S legs stay on disk but carry no *timed* block, and one of them is
    # a VOID attempt that was never rerun (rerun_index 0) => void_pending => G2.17 FAIL.
    legs = _leg_dirs(tree, ("x1s",))
    for path in legs:
        summary = path / "soak" / "summary.json"
        doc = json.loads(summary.read_text())
        for block in doc.get("blocks", []):
            block["warmup"] = True
        summary.write_text(json.dumps(doc, sort_keys=True) + "\n")
    meta_path = legs[0] / "meta.json"
    meta = json.loads(meta_path.read_text())
    meta["status"] = "VOID"
    meta["rerun_index"] = 0
    meta["void_attempts"] = []
    meta_path.write_text(json.dumps(meta, sort_keys=True) + "\n")
    leg_txt = legs[0] / "leg.txt"
    lines = ["status: VOID" if line.startswith("status:") else line
             for line in leg_txt.read_text().splitlines()]
    leg_txt.write_text("\n".join(lines) + "\n")


def item_11(tree):
    # D axis: the legs are on disk, the summary blocks carry no throughput_qps.
    _strip_blocks([path / "soak" / "summary.json" for path in _leg_dirs(tree, ("x1s",))],
                  "throughput_qps")


def item_14(tree):
    _strip_field([path / "raw.jsonl" for path in _leg_dirs(tree, ("w1",))], "query_ms")


def item_17(tree):
    _strip_field([path / "raw.jsonl" for path in _leg_dirs(tree, ("f1",))], "duration_ms")


# ---- C axis: fields complete, the value crosses the frozen threshold -------------------
def item_3(tree):
    # only the F1 *protobuf* legs: the retention gate reads F1 json only, so the target gate
    # is the only one whose numbers move.
    legs = _legs(tree)
    _scale_field([legs / "f1-protobuf-f-r1-1" / "raw.jsonl",
                  legs / "f1-protobuf-f-r1-2" / "raw.jsonl",
                  legs / "f1-protobuf-f-r2-1" / "raw.jsonl",
                  legs / "f1-protobuf-f-r2-2" / "raw.jsonl"],
                 "duration_ms", 2.0)


def item_6(tree):
    _scale_field([path / "raw.jsonl" for path in _leg_dirs(tree, ("h1",))
                  if "-f-" in path.name], "duration_ms", 2.0)


def item_9(tree):
    _scale_blocks([path / "soak" / "summary.json" for path in _leg_dirs(tree, ("x1s",))
                   if "-f-" in path.name], "wall_ms", 2.0)


def item_12(tree):
    # E1 = sum(first 80) / sum(last 80) per client: double the tail of every client's window.
    for path in _leg_dirs(tree, ("x1s",)):
        rows = [json.loads(line) for line in (path / "raw.jsonl").read_text().splitlines()
                if line.strip()]
        by_client = {}
        for row in rows:
            by_client.setdefault(int(row.get("worker", 0)), []).append(row)
        for client_rows in by_client.values():
            timed = [row for row in client_rows if int(row.get("block", -1)) >= 4]
            timed.sort(key=lambda row: (int(row["block"]), int(row["offset"])))
            for row in timed[-100:]:
                row["duration_ns"] = int(row["duration_ns"]) * 2
        (path / "raw.jsonl").write_text("".join(json.dumps(row, sort_keys=True) + "\n"
                                                for row in rows))


def item_15(tree):
    _scale_field([path / "raw.jsonl" for path in _leg_dirs(tree, ("w1",))
                  if "-f-" in path.name], "duration_ms", 2.0, phase="timed")


def item_18(tree):
    legs = _legs(tree)
    _scale_field([legs / "f1-json-f-r1-1" / "raw.jsonl",
                  legs / "f1-json-f-r1-2" / "raw.jsonl",
                  legs / "f1-json-f-r2-1" / "raw.jsonl",
                  legs / "f1-json-f-r2-2" / "raw.jsonl"],
                 "duration_ms", 3.0, phase="timed")


# ---- package level --------------------------------------------------------------------
def item_19(tree):
    for path in _leg_dirs(tree, ("b1", "f1", "h1", "l1", "w1", "x1l", "x1s")):
        shutil.rmtree(path)


def item_20(tree):
    shutil.rmtree(_legs(tree))


def item_21(tree):
    (tree / ROUND_DIR / "criteria.json").write_text('{"broken": ')


# ---- the four v6 shapes (verify B-1 fixtures) -----------------------------------------
def _first_leg(tree):
    return _leg_dirs(tree, ("b1",))[0]


def item_22(tree):
    path = _first_leg(tree) / "meta.json"
    meta = json.loads(path.read_text())
    meta["rerun_index"] = "abc"
    path.write_text(json.dumps(meta, sort_keys=True) + "\n")


def item_23(tree):
    path = _first_leg(tree) / "meta.json"
    meta = json.loads(path.read_text())
    meta["status"] = {"x": 1}
    path.write_text(json.dumps(meta, sort_keys=True) + "\n")


def item_24(tree):
    path = _first_leg(tree) / "leg.txt"
    lines = []
    for line in path.read_text().splitlines():
        lines.append("round: abc" if line.startswith("round:") else line)
    path.write_text("\n".join(lines) + "\n")


def item_25(tree):
    (_legs(tree) / "perf-results.json").write_text("{not json, ")


# ======================================================================================
# the frozen table (§5.3). ``gate`` is the target gate whose label is asserted; ``label``
# is the expected *final* verdict for the rows where §5.3 names one.
# ======================================================================================
ITEMS = [
    # id, axis, mutation, target gate, expected gate state, expected exit
    ("1", "A", item_1, "non_inferiority_latency", "NOT_PROVEN", 5, None),
    ("2", "B", item_2, "non_inferiority_latency", "NOT_PROVEN", 5, None),
    ("3", "C", item_3, "non_inferiority_latency", "FAIL", 1, "FAIL"),
    ("4", "A", item_4, "non_inferiority_h1", "NOT_PROVEN", 5, None),
    ("5", "B", item_5, "non_inferiority_h1", "NOT_PROVEN", 5, None),
    ("6", "C", item_6, "non_inferiority_h1", "FAIL", 1, "FAIL"),
    ("7", "A", item_7, "concurrency_x1", "NOT_PROVEN", 5, None),
    ("8", "D", item_8, "concurrency_x1", "NOT_PROVEN", 5, "NOT_PROVEN(NP-VOID)"),
    ("9", "C", item_9, "concurrency_x1", "FAIL", 1, "FAIL"),
    ("10", "D", item_10, "soak", "NOT_PROVEN", 5, "NOT_PROVEN(NP-VOID)"),
    ("11", "D", item_11, "soak", "NOT_PROVEN", 5, "NOT_PROVEN(NP-VOID)"),
    ("12", "C", item_12, "soak", "FAIL", 1, "FAIL"),
    ("13", "A", item_13, "write_w1", "NOT_PROVEN", 5, None),
    ("14", "B", item_14, "write_w1", "NOT_PROVEN", 5, None),
    ("15", "C", item_15, "write_w1", "FAIL", 1, "FAIL"),
    ("16", "A", item_16, "retention", "NOT_PROVEN", 5, None),
    ("17", "B", item_17, "retention", "NOT_PROVEN", 5, None),
    ("18", "C", item_18, "retention", "FAIL", 1, "FAIL"),
    ("19", "P", item_19, None, None, 3, "NOT_PROVEN(NP-NOT-RUN)"),
    ("20", "P", item_20, None, None, 3, "NOT_PROVEN(NP-NOT-RUN)"),
    ("21", "P", item_21, None, None, 2, "CHECKER_ERROR"),
    ("22", "E", item_22, None, None, 5, "NOT_PROVEN(NP-VOID)"),
    ("23", "E", item_23, None, None, 5, "NOT_PROVEN(NP-VOID)"),
    ("24", "E", item_24, None, None, 5, "NOT_PROVEN(NP-VOID)"),
    ("25", "E", item_25, None, None, 5, "NOT_PROVEN(NP-VOID)"),
]

#: §5.3.2(5): the resting label of an unmodified base tree, recorded by ``--build``
RESTING = {"verdict": "PASS", "gates": "6/6 PASS"}


# ======================================================================================
# runner
# ======================================================================================
def run_checker(tree, json_out, r83_root):
    pkg = tree / ROUND_DIR
    command = [sys.executable, "-B", str(pkg / "checks" / "check.py"),
               "--legs", str(pkg / "legs"),
               "--frame", "dryrun",
               "--freeze", str(tree / "identity" / "freeze.json"),
               "--freeze-txt", str(tree / "identity" / "freeze.txt"),
               "--json-out", str(json_out)]
    if r83_root and pathlib.Path(r83_root).is_dir():
        command += ["--r83-root", str(r83_root)]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(command, capture_output=True, text=True, env=env)
    return proc


def judge(item_id, proc, json_out):
    """Every §6.3 item-9 assertion for one input; returns (problems, facts)."""
    problems = []
    facts = {"id": item_id, "exit": proc.returncode}
    lines = parse_lines(proc.stdout)
    for key in ("verdict", "gates", "merge", "exit_semantics"):
        if len(lines[key]) != 1:
            problems.append("%s: %d %s line(s) (exactly one required)"
                            % (item_id, len(lines[key]), key))
    if "Traceback" in (proc.stdout + proc.stderr):
        problems.append("%s: traceback escaped" % item_id)
    gates = gate_labels(lines["gates"][0] if lines["gates"] else "")
    facts["verdict"] = lines["verdict"][0] if lines["verdict"] else None
    facts["gates"] = gates
    facts["merge"] = lines["merge"][0] if lines["merge"] else None
    facts["exit_semantics"] = lines["exit_semantics"][0] if lines["exit_semantics"] else None
    report = None
    if pathlib.Path(json_out).is_file():
        try:
            report = json.loads(pathlib.Path(json_out).read_text())
        except ValueError as error:
            problems.append("%s: --json-out does not parse (%s)" % (item_id, error))
    facts["json"] = report is not None
    facts["report"] = report
    if report is not None:
        expected_exit = checker.EXIT_BY_SEMANTICS.get(report.get("exit_semantics"))
        facts["expected_exit"] = expected_exit
        if expected_exit != proc.returncode:
            problems.append("%s: exit %d != EXIT_BY_SEMANTICS[%r]=%r"
                            % (item_id, proc.returncode, report.get("exit_semantics"),
                               expected_exit))
        if report.get("merge_allowed") is not False:
            problems.append("%s: merge_allowed=%r" % (item_id, report.get("merge_allowed")))
        if str(report.get("verdict", "")).startswith("PASS"):
            problems.append("%s: verdict=%r" % (item_id, report.get("verdict")))
    elif item_id != "21":
        problems.append("%s: --json-out was not written (§6.3 (b))" % item_id)
    if facts["merge"] not in (None, "false"):
        problems.append("%s: MERGE_ALLOWED line = %r" % (item_id, facts["merge"]))
    return problems, facts


def check_item(item_id, axis, mutation, gate, want_gate, want_exit, want_verdict, base, work,
               r83_root, keep_tree):
    tree = work / ("item-%s" % item_id)
    if tree.exists():
        shutil.rmtree(tree)
    subprocess.run(["cp", "-a", str(base), str(tree)], check=True)
    if mutation is not None:
        mutation(tree)
    json_out = work / ("item-%s.json" % item_id)
    proc = run_checker(tree, json_out, r83_root)
    problems, facts = judge(item_id, proc, json_out)
    if gate is not None:
        got = facts["gates"].get(gate)
        facts["target_gate"] = "%s=%s" % (gate, got)
        if got != want_gate:
            problems.append("%s: target gate %s=%r, expected %r"
                            % (item_id, gate, got, want_gate))
        elif want_gate == "NOT_PROVEN":
            # §5.3 spells the state as ``NOT_PROVEN(NP-INSTRUMENT)``: the label alone would
            # also match a gate that failed for a different reason.
            reasons = ((facts.get("report") or {}).get("gates") or {}).get(gate, {}).get(
                "reasons") or []
            facts["target_reasons"] = reasons
            if "NP-INSTRUMENT" not in reasons:
                problems.append("%s: target gate %s reasons %r (expected NP-INSTRUMENT)"
                                % (item_id, gate, reasons))
    if want_verdict and facts["verdict"] != want_verdict:
        problems.append("%s: verdict %r, expected %r" % (item_id, facts["verdict"],
                                                         want_verdict))
    if item_id == "21" and facts["json"]:
        problems.append("21: --json-out must not exist on the CHECKER_ERROR path (§0.4 code 2)")
    if proc.returncode != want_exit:
        problems.append("%s: exit %d, expected %d" % (item_id, proc.returncode, want_exit))
    if not keep_tree:
        shutil.rmtree(tree, ignore_errors=True)
        if json_out.is_file():
            json_out.unlink()
    return problems, facts


def build_base(root, r83_root):
    generator = CHECKS / "fixtures" / "make_campaign_rev12.py"
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run([sys.executable, "-B", str(generator), str(root), "--force"],
                          capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise SystemExit("dry-run build failed: %s" % (proc.stderr or proc.stdout))
    print(proc.stdout.strip().splitlines()[-1])
    json_out = pathlib.Path(SCRATCH) / ("r84-v18-resting-%d.json" % os.getpid())
    proc = run_checker(root, json_out, r83_root)
    lines = parse_lines(proc.stdout)
    verdict = lines["verdict"][0] if lines["verdict"] else None
    gates = gate_labels(lines["gates"][0] if lines["gates"] else "")
    labels = [gates.get(name) for name in checker.SIX_GATES]
    if json_out.is_file():
        json_out.unlink()
    if verdict != RESTING["verdict"] or any(label != "PASS" for label in labels):
        raise SystemExit("the §5.3.2 base tree is not clean: verdict=%r gates=%r (every row "
                         "below it would be meaningless)" % (verdict, labels))
    print("V18-BASE resting verdict=%s gates=%d/6 PASS" % (verdict, len(labels)))
    return verdict


def main(argv=None):
    parser = argparse.ArgumentParser(description="V18 25-input crash-immunity matrix")
    parser.add_argument("--dry-run-root", default=None,
                        help="existing make_campaign_rev12.py rehearsal tree")
    parser.add_argument("--build", action="store_true",
                        help="build a fresh rehearsal tree under /private/tmp first")
    parser.add_argument("--r83-root", default=DEFAULT_R83)
    parser.add_argument("--only", default=None)
    parser.add_argument("--keep-tree", action="store_true")
    parser.add_argument("--json-out", default=None)
    args = parser.parse_args(argv)

    work = pathlib.Path(tempfile.mkdtemp(prefix="r84-v18-", dir=SCRATCH))
    if args.build or not args.dry_run_root:
        base = work / "base"
        build_base(base, args.r83_root)
    else:
        base = pathlib.Path(args.dry_run_root)
        if not (base / ROUND_DIR / "legs").is_dir():
            raise SystemExit("%s does not look like a rev12 rehearsal tree" % base)

    items = [row for row in ITEMS if args.only in (None, row[0])]
    problems, facts = [], []
    for item_id, axis, mutation, gate, want_gate, want_exit, want_verdict in items:
        row_problems, row_facts = check_item(item_id, axis, mutation, gate, want_gate,
                                             want_exit, want_verdict, base, work,
                                             args.r83_root, args.keep_tree)
        row_facts["axis"] = axis
        facts.append(row_facts)
        status = "PASS" if not row_problems else "FAIL"
        print("%-4s V18-%-2s %-4s exit=%s verdict=%s %s"
              % (status, item_id, axis, row_facts["exit"], row_facts["verdict"],
                 row_facts.get("target_gate", "")))
        for problem in row_problems:
            print("       - %s" % problem)
        problems.extend(row_problems)

    exits = sorted({row["exit"] for row in facts})
    union_ok = set(exits) == {1, 2, 3, 5}
    print("V18-EXITS %s (union must be {1,2,3,5}; 6 must be absent)" % exits)
    if not union_ok:
        problems.append("exit union %s != {1,2,3,5}" % exits)
    if 6 in exits:
        problems.append("exit 6 reached PENDING_RERUN (unreachable by §5.3.1)")

    if args.json_out:
        pathlib.Path(args.json_out).write_text(json.dumps(
            {"schema": "r84-rev12-v18-25", "items": facts, "exits": exits}, indent=2) + "\n")
    print("V18-MATRIX %d/%d %s" % (len(items) - len({p.split(":")[0] for p in problems}),
                                   len(items), "PASS" if not problems else "FAIL"))
    if not args.keep_tree:
        shutil.rmtree(work, ignore_errors=True)
    else:
        print("kept: %s" % work)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
