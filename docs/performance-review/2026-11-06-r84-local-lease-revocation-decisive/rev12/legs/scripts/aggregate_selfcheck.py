#!/usr/bin/env python3
"""rev12 D2 self-check: the aggregate producer is **total** over degenerate leg sets.

The frozen contract (``r84-criteria-delta.md`` §10.1 + rev12 design §1.D2) says the producer
must always write ``legs/perf-results.json`` / ``retention.json`` / ``summary.md``; a leg set
that carries no timed sample is an *absent declaration* (which the checker reports as
NOT_PROVEN through G3.7), never a reason to abort the run.  rev11 raised
``NotComputable("no timed samples")`` from ``arm_latency_stats``, which aborted
``build_document`` and therefore aborted ``r84_campaign.py`` before it could write anything --
the eight H1 legs were enough to make the whole campaign unproducible.

Six degenerate shapes are exercised, each in its own temporary tree under ``/private/tmp``:

  1. ``empty``        -- no leg directory at all
  2. ``c_only``       -- a latency scenario with the C arm only
  3. ``warmup_only``  -- rows exist but every one of them is ``phase == "warmup"``
  4. ``no_duration``  -- timed rows without ``duration_ms``
  5. ``single_leg``   -- one leg for one scenario
  6. ``eighty_four_empty`` -- 84 leg directories with leg.txt/meta.json and an empty raw.jsonl
                              (exactly the shape the rev11 H1 crash left behind)
  7. ``w1_zero_timed``  -- the W1 legs exist with an empty ``raw.jsonl`` (verify2 B-1: the
                           ``gates_block`` W1 branch used to raise from ``trimmed_mean([])``)
  8. ``w1_no_duration`` -- the W1 legs exist with timed rows but no ``duration_ms`` (the second
                           B-1 shape: the arm pool is empty after the field filter)

For every shape the assertions are the same (and any single failure exits non-zero):

  * the three files exist and parse;
  * ``kind == "performance-results"``;
  * the §10.1 top-level keys are present;
  * each declared scenario block carries ``gate_sample_set`` / ``gate_sample_size`` /
    ``ci_sample_set`` / ``rounds`` / ``estimators`` / ``ci`` or an explicit
    ``not_computable`` reason (a block never silently disappears);
  * ``build_document`` returns without raising.

Usage::

  python3 -B legs/scripts/aggregate_selfcheck.py            # all six shapes
  python3 -B legs/scripts/aggregate_selfcheck.py --keep     # keep the temp trees for evidence
"""
from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import aggregate  # noqa: E402

TOP_LEVEL_KEYS = ("round", "kind", "declared_by", "generated_utc", "legs", "scenarios", "gates")
SCENARIO_KEYS = ("gate_sample_set", "gate_sample_size", "ci_sample_set", "rounds",
                 "estimators", "ci")
LEG_FIELDS = ("leg_id", "scenario", "arm", "round", "index", "rerun_index", "valid",
              "void_reasons")
# one legacy-shaped latency row; the harness writes exactly these keys for B1/X1L samples
ROW = {"scenario": "B1.batch-20", "protocol": "json-pipeline", "kind": "batch",
       "phase": "timed", "round_index": 1, "sample_index": 1, "status": 200,
       "duration_ms": 2.0, "ttfb_ms": 1.0, "request_bytes": 100, "response_bytes": 200,
       "rows": 1, "rows_read": 0, "rows_written": 0, "affected_row_count": 0,
       "query_ms": None, "outcome": "ok", "error_code": ""}


def _leg(root, name, scenario, protocol, arm, rnd, rows, status="OK", rerun_index=0,
         void_attempts=None):
    path = root / name
    path.mkdir(parents=True, exist_ok=True)
    (path / "leg.txt").write_text("\n".join([
        "leg_id: %s" % name,
        "scenario: %s" % scenario,
        "protocol: %s" % protocol,
        "arm: %s" % arm,
        "round: %d" % rnd,
        "rerun_index: %d" % rerun_index,
        "status: %s" % status,
        "",
    ]))
    (path / "meta.json").write_text(json.dumps({
        "leg_id": name, "scenario": scenario, "protocol": protocol, "arm": arm,
        "round": rnd, "leg_index": 1, "rerun_index": rerun_index, "status": status,
        "void_attempts": list(void_attempts or []),
        "raw_sha256": None, "soak_raw_sha256": None,
    }, sort_keys=True) + "\n")
    with (path / "raw.jsonl").open("w") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
    return path


def _rows(count, phase="timed", duration=True):
    out = []
    for index in range(1, count + 1):
        row = dict(ROW)
        row["sample_index"] = index
        row["phase"] = phase
        if not duration:
            row.pop("duration_ms", None)
        out.append(row)
    return out


def build_shape(root, shape):
    """Create the leg tree for one shape; returns the legs directory."""
    root.mkdir(parents=True, exist_ok=True)
    if shape == "empty":
        return root
    if shape == "c_only":
        _leg(root, "b1-json-pipeline-c-r1-1", "B1.batch-20", "json-pipeline", "C", 1,
             _rows(60))
        return root
    if shape == "warmup_only":
        _leg(root, "b1-json-pipeline-c-r1-1", "B1.batch-20", "json-pipeline", "C", 1,
             _rows(3, phase="warmup"))
        _leg(root, "b1-json-pipeline-f-r1-1", "B1.batch-20", "json-pipeline", "F", 1,
             _rows(3, phase="warmup"))
        return root
    if shape == "no_duration":
        _leg(root, "b1-json-pipeline-c-r1-1", "B1.batch-20", "json-pipeline", "C", 1,
             _rows(20, duration=False))
        _leg(root, "b1-json-pipeline-f-r1-1", "B1.batch-20", "json-pipeline", "F", 1,
             _rows(20, duration=False))
        return root
    if shape == "single_leg":
        _leg(root, "f1-json-pipeline-c-r1-1", "F1.select-1", "json-pipeline", "C", 1,
             _rows(5))
        return root
    if shape == "w1_zero_timed":
        # verify2 B-1 shape 1: the W1 legs are on disk, the root raw carries no timed row.
        for arm in ("C", "F"):
            for rnd in (1, 2):
                for index in (1, 2):
                    _leg(root, "w1-json-pipeline-%s-r%d-%d" % (arm.lower(), rnd, index),
                         "W1.insert", "json-pipeline", arm, rnd, [])
        return root
    if shape == "w1_no_duration":
        # verify2 B-1 shape 2: timed rows exist but the statistic's field is absent.
        for arm in ("C", "F"):
            for rnd in (1, 2):
                for index in (1, 2):
                    rows = _rows(20, duration=False)
                    for row in rows:
                        row["query_ms"] = 1.0
                    _leg(root, "w1-json-pipeline-%s-r%d-%d" % (arm.lower(), rnd, index),
                         "W1.insert", "json-pipeline", arm, rnd, rows)
        return root
    if shape == "eighty_four_empty":
        names = aggregate.discover_legs  # keep the import used even if the shape changes
        del names
        for index in range(1, 43):
            _leg(root, "h1-json-cursor-c-r1-%d" % index, "H1.content-20mb", "json-cursor",
                 "C", 1, [])
            _leg(root, "h1-json-cursor-f-r1-%d" % index, "H1.content-20mb", "json-cursor",
                 "F", 1, [])
        return root
    raise SystemExit("unknown shape %r" % shape)


def check_shape(d_root, shape, keep):
    base = pathlib.Path(tempfile.mkdtemp(prefix="r84-aggregate-%s-" % shape,
                                         dir="/private/tmp"))
    legs_dir = base / "legs"
    build_shape(legs_dir, shape)
    problems = []
    try:
        document = aggregate.build_document(legs_dir=legs_dir, d_root=d_root,
                                            generated_utc="2026-11-06T00:00:00Z")
    except Exception as error:                                 # noqa: BLE001 - the whole point
        return ["%s: build_document raised %s: %s" % (shape, type(error).__name__, error)], base
    receipt = aggregate.write_documents(legs_dir=legs_dir, d_root=d_root)
    for name in ("perf-results.json", "retention.json", "summary.md"):
        path = legs_dir / name
        if not path.is_file():
            problems.append("%s: %s was not written" % (shape, name))
    for name in ("perf-results.json", "retention.json"):
        path = legs_dir / name
        if path.is_file():
            try:
                json.loads(path.read_text())
            except ValueError as error:
                problems.append("%s: %s does not parse (%s)" % (shape, name, error))
    if document.get("kind") != "performance-results":
        problems.append("%s: kind=%r" % (shape, document.get("kind")))
    for key in TOP_LEVEL_KEYS:
        if key not in document:
            problems.append("%s: top-level key %r missing (delta §10.1)" % (shape, key))
    for leg in document.get("legs") or []:
        for field in LEG_FIELDS:
            if field not in leg:
                problems.append("%s: perf-results leg entry misses %r" % (shape, field))
                break
    for key, block in (document.get("scenarios") or {}).items():
        if block.get("not_computable"):
            continue
        for field in SCENARIO_KEYS:
            if field not in block:
                problems.append("%s: scenario %s misses %r" % (shape, key, field))
    if document.get("leg_count") != len(document.get("legs") or []):
        problems.append("%s: leg_count %r != len(legs) %r"
                        % (shape, document.get("leg_count"), len(document.get("legs") or [])))
    if shape.startswith("w1_"):
        # verify2 B-1: the W1 gate must be *declared* NOT_PROVEN, not raised and not PASS.
        # (The checker recomputes it independently; the producer only declares.)
        gate = (document.get("gates") or {}).get("write_w1") or {}
        if gate.get("status") != "NOT_PROVEN":
            problems.append("%s: gates.write_w1=%r (a zero timed sample must declare "
                            "NOT_PROVEN, never PASS)" % (shape, gate.get("status")))
        if gate.get("round1") != "NOT_PROVEN" or gate.get("round2") != "NOT_PROVEN":
            problems.append("%s: gates.write_w1 rounds %r/%r (both must be NOT_PROVEN)"
                            % (shape, gate.get("round1"), gate.get("round2")))
    if not keep:
        shutil.rmtree(base, ignore_errors=True)
    return problems, base


SHAPES = ("empty", "c_only", "warmup_only", "no_duration", "single_leg", "eighty_four_empty",
          "w1_zero_timed", "w1_no_duration")


def main(argv=None):
    parser = argparse.ArgumentParser(description="rev12 D2 aggregate totality self-check")
    parser.add_argument("--d-root", default=str(pathlib.Path(__file__).resolve().parent.parent.parent),
                        help="evidence root with criteria.json / thresholds.json / checks/")
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--only", default=None)
    args = parser.parse_args(argv)
    d_root = pathlib.Path(args.d_root)
    shapes = [args.only] if args.only else list(SHAPES)
    total, failed = 0, []
    for shape in shapes:
        problems, base = check_shape(d_root, shape, args.keep)
        total += 1
        status = "PASS" if not problems else "FAIL"
        print("%-6s %-20s %s" % (status, shape, base if args.keep else ""))
        for problem in problems:
            print("       - %s" % problem)
        if problems:
            failed.append(shape)
    print("AGGREGATE-SELFCHECK %d/%d shape(s) produced the three documents with the §10.1 keys"
          % (total - len(failed), total))
    if failed:
        print("AGGREGATE-SELFCHECK FAIL: %s" % ", ".join(failed))
        return 1
    print("AGGREGATE-SELFCHECK PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
