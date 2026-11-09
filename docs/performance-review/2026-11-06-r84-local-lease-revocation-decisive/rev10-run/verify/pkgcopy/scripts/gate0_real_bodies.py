#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate 0-REAL: capture the platform's *actual* replies and prove the instrument reads them.

Revision 9's Gate 0 was synthetic: the JSON fixture was produced by the same (wrong) shape
the counter expected, and the protobuf fixture put field 8 at the top level.  Both passed and
both were wrong.  This gate therefore:

  1. starts the real stack on 127.0.0.1:25100-25109 with a fresh run dir, a fresh seed and the
     frozen binaries;
  2. sends the six Gate 0 requests (F1 json, F1 protobuf, B1 json, L1 json, W1 json, H1 cursor)
     five times each;
  3. computes the entry counts, the mask spans and the cursor step count with the *new*
     implementation, and re-computes them with the *frozen revision-9* implementation;
  4. asserts (a) the new numbers are the expected ones, (b) the old implementation fails on the
     same bytes, (c) the byte differences across the five repeats are inside the declared mask
     spans;
  5. writes ``gate0/real-bodies/records/*.json`` + ``manifest.json`` and stops the stack.

It never writes ``legs/`` or the LEDGER: this is an instrument gate, not a measurement leg.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent                                     # .../rev10
LEGS_SCRIPTS = ROOT / "legs" / "scripts"
sys.path.insert(0, str(LEGS_SCRIPTS))
sys.path.insert(0, str(LEGS_SCRIPTS / "harness"))

import leglib                                            # noqa: E402
from issue28 import contract                             # noqa: E402
from issue28 import fixture as fixture_module            # noqa: E402
from issue28 import hrana                                # noqa: E402


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


NEW_CHECK = load_module("r84_rev10_check", ROOT / "checks" / "check.py")
OLD_CHECK = load_module("r84_rev9_check", ROOT.parent / "rev9" / "checks" / "check.py")

CASES = [
    ("G0-R1", "F1.select-1", "json-pipeline", "pipeline", (2, 1, 1, 0, 2)),
    ("G0-R2", "F1.select-1", "protobuf-pipeline", "pipeline", (2, 1, 1, 0, 2)),
    ("G0-R3", "B1.batch-20", "json-pipeline", "pipeline", (21, 20, 1, 0, 21)),
    ("G0-R4", "L1.list-20", "json-pipeline", "pipeline", (2, 1, 1, 0, 2)),
    ("G0-R5", "W1.insert", "json-pipeline", "pipeline", (2, 1, 1, 0, 2)),
    ("G0-R6", "H1.content-20mb", "json-cursor", "cursor", (1, 8625)),
]
REPEATS = 5
BODY_LIMIT = 64 * 1024


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def spans_of(protocol: str, body: bytes):
    """(masked_bytes, spans, keys) with the revision-10 implementation."""
    masked, spans, keys = hrana.mask_response(body, "protobuf" if protocol.startswith("protobuf") else "json")
    return masked, spans, keys


def diff_ranges(bodies):
    """Union of the byte ranges where any two bodies differ (only equal-length bodies)."""
    ranges = []
    for index in range(1, len(bodies)):
        left, right = bodies[0], bodies[index]
        if len(left) != len(right):
            return None
        start = None
        for offset, (a, b) in enumerate(zip(left, right)):
            if a != b and start is None:
                start = offset
            elif a == b and start is not None:
                ranges.append((start, offset))
                start = None
        if start is not None:
            ranges.append((start, len(left)))
    merged = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def repeat_invariant(bodies, codec):
    """The Gate 0-BYTE rule: after masking, the five replies must be byte-identical.

    Raw lengths legitimately differ when ``query_duration_ms`` needs another digit, so the
    comparison is on the *masked* bytes: masking removes exactly the declared spans, which
    means "masked bodies identical" is equivalent to "every differing byte sits inside a
    declared span, and no undeclared byte differs".
    """
    masked = [hrana.mask_response(body, codec)[0] for body in bodies]
    equal = len({sha256(item) for item in masked}) == 1
    ranges = diff_ranges(bodies) if len({len(item) for item in bodies}) == 1 else None
    if equal:
        return True, "", ranges, [sha256(item) for item in masked]
    # locate the first undeclared difference against the masked baseline
    return (False, "masked replies differ across repeats",
            ranges, [sha256(item) for item in masked])


def build_requests(scenarios, protocol, fixture):
    spec = next(item for item in scenarios if item.key == "F1.select-1")
    selected = [item for item in scenarios if item.protocols and protocol in
                [p.name for p in item.protocols]]
    return spec, selected


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "gate0" / "real-bodies"))
    parser.add_argument("--port", type=int, default=25100)
    parser.add_argument("--run-root", default="/private/tmp/r84-rev10-gate0")
    parser.add_argument("--repeats", type=int, default=REPEATS)
    args = parser.parse_args(argv)

    out_dir = pathlib.Path(args.out)
    records_dir = out_dir / "records"
    records_dir.mkdir(parents=True, exist_ok=True)
    run_root = pathlib.Path(args.run_root)
    # The launcher refuses to reuse a run directory (its ownership marker stays dirty even
    # after a clean stop -- CLAUDE.md 环境陷阱 #4).  Every invocation therefore gets its own.
    run_dir = run_root / "run"
    index = 2
    while run_dir.exists():
        run_dir = run_root / ("run-%d" % index)
        index += 1

    # ---- preflight -------------------------------------------------------------------
    ports = list(range(25100, 25110))
    listening = subprocess.run(["lsof", "-nP", "-iTCP:25100-25109", "-sTCP:LISTEN"],
                               capture_output=True, text=True).stdout.strip()
    forbidden = subprocess.run(["lsof", "-nP", "-iTCP:25000-25083", "-sTCP:LISTEN"],
                               capture_output=True, text=True).stdout.strip()
    resource = subprocess.run([sys.executable, str(LEGS_SCRIPTS / "resource_check.py")],
                              capture_output=True, text=True)
    try:
        resource_values = json.loads(resource.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        resource_values = {"raw": resource.stdout.strip(), "ok": False}
    preflight = {
        "ports_reserved": ports,
        "listening_before": listening,
        "forbidden_range_25000_25083_listening": forbidden,
        "resource": resource_values,
        "resource_rc": resource.returncode,
    }
    if listening:
        raise SystemExit("ports 25100-25109 are in use:\n%s" % listening)
    if forbidden:
        raise SystemExit("measurement ports 25000-25083 are in use:\n%s" % forbidden)
    if not resource_values.get("ok"):
        raise SystemExit("resource gate failed: %s" % resource_values)

    stack = leglib.Stack("rev10-gate0", run_dir, args.port,
                         env_extra={"PERI_HRANA_EXPERIMENTAL": "1"})
    started = time.time()
    if not stack.launch():
        raise SystemExit("stack did not become ready: %s" % json.dumps(stack.document.get("launch"))[:800])
    target = None
    fixture_record = None
    records = []
    metrics = {}
    platform_config = {}
    connection = {}
    worker_environ = {}
    mismatches = []
    try:
        seed = stack.seed()
        if seed.get("exit_code") != 0:
            raise SystemExit("seed failed: %s" % seed)
        connection = leglib.read_json(run_dir / "connection.json")
        target = hrana.Target(
            endpoint=connection["endpoint"], project_api_key=connection["project_api_key"],
            global_api_key=connection["global_api_key"], database=connection["database"])
        fixture = fixture_module.discover(target)
        scenarios = contract.build_scenarios(fixture)
        fixture_record = fixture.as_record()
        client = hrana.HranaClient(target, timeout=300.0)
        try:
            for case_id, scenario_key, protocol_name, mode, expected in CASES:
                spec = next(item for item in scenarios if item.key == scenario_key)
                bodies = []
                request_bytes = []
                for _ in range(args.repeats):
                    if mode == "cursor":
                        raw = client.cursor_json(spec.sql, args=spec.args,
                                                 want_rows=spec.want_rows)
                    elif protocol_name == "protobuf-pipeline":
                        requests = [{"type": "execute", "sql": spec.sql,
                                     "want_rows": spec.want_rows,
                                     "args": list(spec.args)}, {"type": "close"}]
                        raw = client.pipeline_protobuf(requests)
                    else:
                        entries = []
                        if scenario_key == "B1.batch-20":
                            entries = [{"type": "execute", "sql": spec.sql,
                                        "want_rows": False, "args": list(spec.args)}
                                       for _ in range(20)]
                        elif scenario_key == "W1.insert":
                            setup = client.pipeline_json([
                                {"type": "execute",
                                 "sql": "CREATE TABLE IF NOT EXISTS gate0_w "
                                        "(id INTEGER PRIMARY KEY, v TEXT)",
                                 "want_rows": False}, {"type": "close"}])
                            if setup.status != 200:
                                raise SystemExit("W1 setup failed: HTTP %d" % setup.status)
                            entries = [{"type": "execute",
                                        "sql": "INSERT INTO gate0_w (v) VALUES (?)",
                                        "want_rows": True, "args": ["gate0"]}]
                        else:
                            entries = [{"type": "execute", "sql": spec.sql,
                                        "want_rows": spec.want_rows,
                                        "args": list(spec.args)}]
                        entries.append({"type": "close"})
                        raw = client.pipeline_json(entries)
                    if raw.status != 200:
                        raise SystemExit("%s: HTTP %d %r" % (case_id, raw.status, raw.body[:200]))
                    bodies.append(raw.body)
                    request_bytes.append(raw.request_bytes)

                codec = "protobuf" if protocol_name.startswith("protobuf") else "json"
                first = bodies[0]
                new_counts = NEW_CHECK.count_pipeline_entries(first, codec) if mode == "pipeline" else None
                masked, spans, keys = (hrana.mask_response(first, codec))
                diff = diff_ranges(bodies)
                if mode == "pipeline":
                    got = (new_counts["total"], new_counts["execute"], new_counts["close"],
                           new_counts["error"], new_counts["total"])
                    if got != expected:
                        mismatches.append("%s: counts %s != %s" % (case_id, got, expected))
                    # old implementation on the same bytes
                    old_json = None
                    old_span_count = None
                    old_error = None
                    try:
                        if codec == "json":
                            old = OLD_CHECK.count_pipeline_entries(first)
                            old_json = [old.get("execute"), old.get("close"), old.get("error"),
                                        old.get("total")]
                        else:
                            old_masked, old_spans = OLD_CHECK.mask_proto_body(first)
                            old_span_count = len(old_spans)
                            old_json = OLD_CHECK.count_pipeline_entries(first)
                    except Exception as exc:                      # noqa: BLE001 - recorded
                        old_error = "%s: %s" % (type(exc).__name__, exc)
                    inside, why, diff, masked_shas = repeat_invariant(bodies, codec)
                    if not inside:
                        mismatches.append("%s: %s" % (case_id, why))
                    if codec == "protobuf":
                        top = [number for number, _w, _s, _e in hrana.iter_proto_fields(first)]
                        if 1 in top:
                            mismatches.append("%s: protobuf reply carries a baton field" % case_id)
                        if any(span[0] != "field-8-fixed64" for span in spans):
                            mismatches.append("%s: unexpected span set %s" % (case_id, keys))
                        if len(spans) != new_counts["execute"]:
                            mismatches.append("%s: %d duration spans != %d executes"
                                              % (case_id, len(spans), new_counts["execute"]))
                        if old_span_count != 0:
                            mismatches.append("%s: the old masker found %r spans (expected 0)"
                                              % (case_id, old_span_count))
                        if old_error is None or "UnicodeDecodeError" not in str(old_error):
                            mismatches.append("%s: the old counter did not raise UnicodeDecodeError"
                                              % case_id)
                    else:
                        if old_json != [0, 0, 0, 0]:
                            mismatches.append("%s: the old JSON counter returned %s (expected "
                                              "[0,0,0,0])" % (case_id, old_json))
                        if old_error is not None:
                            mismatches.append("%s: the old JSON counter raised %s" % (case_id, old_error))
                    record = {
                        "case": case_id, "scenario": scenario_key, "protocol": protocol_name,
                        "mode": mode, "port": args.port, "repeats": args.repeats,
                        "status": 200, "request_bytes": request_bytes,
                        "response_bytes": len(first), "response_sha256": sha256(first),
                        "response_sha256_per_repeat": [sha256(body) for body in bodies],
                        "entry_counts": new_counts, "expected_counts": list(expected),
                        "mask_spec_id": NEW_CHECK.MASK_SPEC_ID,
                        "masked_sha256": sha256(masked), "mask_span_count": len(spans),
                        "mask_span_keys": keys,
                        "mask_spans": [[span[0], span[1], span[2]] for span in spans],
                        "diff_ranges_union": diff, "diff_inside_declared_spans": inside,
                        "masked_sha256_per_repeat": masked_shas,
                        "old_implementation": {"counts": old_json, "span_count": old_span_count,
                                               "error": old_error},
                        "response_bytes_base64": (base64.b64encode(first).decode()
                                                  if len(first) <= BODY_LIMIT else None),
                        "response_head_base64": (base64.b64encode(first[:2048]).decode()
                                                 if len(first) > BODY_LIMIT else None),
                        "response_tail_base64": (base64.b64encode(first[-2048:]).decode()
                                                 if len(first) > BODY_LIMIT else None),
                    }
                else:                                             # cursor
                    frames = hrana.count_cursor_steps(first, codec)
                    expected_steps, expected_rows = expected
                    if frames["steps"] != expected_steps:
                        mismatches.append("%s: steps %d != %d" % (case_id, frames["steps"],
                                                                 expected_steps))
                    if frames["rows"] != expected_rows:
                        mismatches.append("%s: rows %d != %d" % (case_id, frames["rows"],
                                                                expected_rows))
                    if [key for key in keys if key not in ("baton", "last_insert_rowid")]:
                        mismatches.append("%s: cursor mask carries %s" % (case_id, keys))
                    inside, why, diff, masked_shas = repeat_invariant(bodies, codec)
                    if not inside:
                        mismatches.append("%s: %s" % (case_id, why))
                    record = {
                        "case": case_id, "scenario": scenario_key, "protocol": protocol_name,
                        "mode": mode, "port": args.port, "repeats": args.repeats,
                        "status": 200, "request_bytes": request_bytes,
                        "response_bytes": len(first), "response_sha256": sha256(first),
                        "response_sha256_per_repeat": [sha256(body) for body in bodies],
                        "cursor_frames": frames, "expected_steps": expected_steps,
                        "expected_rows": expected_rows,
                        "entry_counts": None, "mask_spec_id": NEW_CHECK.MASK_SPEC_ID,
                        "masked_sha256": sha256(masked), "mask_span_count": len(spans),
                        "mask_span_keys": keys,
                        "mask_spans": [[span[0], span[1], span[2]] for span in spans],
                        "diff_ranges_union": diff, "diff_inside_declared_spans": inside,
                        "masked_sha256_per_repeat": masked_shas,
                        "old_implementation": {"note": "cursor step count was derived from the "
                                                        "mask keys in revision 9 (defect G)"},
                        "response_head_base64": base64.b64encode(first[:2048]).decode(),
                        "response_tail_base64": base64.b64encode(first[-2048:]).decode(),
                        "response_bytes_base64": None,
                    }
                (records_dir / ("%s.json" % case_id)).write_text(
                    json.dumps(record, ensure_ascii=False, indent=2) + "\n")
                records.append(record)
                counts_tuple = ((new_counts["execute"], new_counts["close"],
                                 new_counts["error"], new_counts["total"])
                                if new_counts else None)
                print("%-7s %-22s %-18s counts=%s spans=%d steps=%s rows=%s old=%s"
                      % (case_id, scenario_key, protocol_name, counts_tuple, len(spans),
                         (record.get("cursor_frames") or {}).get("steps"),
                         (record.get("cursor_frames") or {}).get("rows"),
                         record["old_implementation"]))
        finally:
            client.close()
        # the snapshot must be taken while the platform is still running
        metrics = stack.metrics()
        platform_config = leglib.read_json(run_dir / "platform.json")
        connection = leglib.read_json(run_dir / "connection.json")
        try:
            worker_environ = stack.worker_environ()
        except Exception as exc:                                    # noqa: BLE001 - recorded
            worker_environ = {"error": "%s: %s" % (type(exc).__name__, exc)}
    finally:
        stop = stack.stop()
        launcher_stop = stack.launcher_stop_record()
        listening_after = subprocess.run(["lsof", "-nP", "-iTCP:25100-25109", "-sTCP:LISTEN"],
                                          capture_output=True, text=True).stdout.strip()
    result = (metrics.get("result") or {})
    quotas = {}
    for entry in (platform_config.get("gateway", {}) or {}).get("projects", []) or []:
        quotas = entry.get("quotas") or {}
    if not quotas:
        quotas = {"source": "platform.json has no project quota block; the launcher defaults "
                            "are recorded here",
                  "max_databases": 8, "max_sessions": 16, "max_concurrent": 100,
                  "requests_per_second": 500, "max_sql_bytes": 65536,
                  "max_result_bytes": 4194304}
    manifest = {
        "status": "PASS" if not mismatches else "FAIL",
        "epoch": "r84-rev10",
        "gate0_id": "Gate 0-REAL",
        "is_a_measurement_leg": False,
        "consumes_rerun_budget": False,
        "must_not_write": ["legs/<leg>", "legs/LEDGER.jsonl"],
        "ledger_rows_written": 0,
        "captured_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_seconds": round(time.time() - started, 2),
        "port": args.port,
        "ports_reserved": ports,
        "run_dir": str(run_dir),
        "listening_before": preflight["listening_before"],
        "listening_after": listening_after,
        "forbidden_range_25000_25083_listening": preflight["forbidden_range_25000_25083_listening"],
        "resource_preflight": preflight["resource"],
        "resource_rc": preflight["resource_rc"],
        "binaries": {
            "platform": {"path": str(leglib.PLATFORM),
                         "sha256": leglib.sha256_file(leglib.PLATFORM)},
            "worker_candidate": {"path": str(leglib.WORKER_CAND),
                                 "sha256": leglib.sha256_file(leglib.WORKER_CAND)},
            "worker_baseline": {"path": str(leglib.WORKER_BASE),
                                "sha256": leglib.sha256_file(leglib.WORKER_BASE)},
            "peri_cli": {"path": str(leglib.PERI_CLI),
                         "sha256": leglib.sha256_file(leglib.PERI_CLI)},
            "launcher": {"path": str(leglib.DEV_PY), "sha256": leglib.sha256_file(leglib.DEV_PY)},
            "seed_fixture": {"path": str(leglib.SEED_FIXTURE),
                             "sha256": leglib.sha256_file(leglib.SEED_FIXTURE)},
        },
        "toolchain": {
            "python": sys.version.split()[0],
            "go": subprocess.run(["go", "version"], capture_output=True, text=True).stdout.strip(),
            "rustc": subprocess.run(["rustc", "--version"], capture_output=True, text=True).stdout.strip(),
            "platform": subprocess.run([str(leglib.PLATFORM), "--version"], capture_output=True,
                                       text=True).stdout.strip(),
        },
        "metrics_status": metrics.get("status"),
        "metrics_error": metrics.get("error"),
        "metrics_result_keys": sorted(result.keys())[:60],
        "durability_source": ((result.get("audit") or {}).get("durability_source")),
        "audit": {key: (result.get("audit") or {}).get(key) for key in
                  ("durability_source", "fsync_scope", "limits", "fsync_count",
                   "head_checkpoint_attempts_total", "completion_journal")
                  if key in (result.get("audit") or {})},
        "quotas": quotas,
        "connection_database": connection.get("database"),
        "fixture": fixture_record,
        "worker_environ_switches": {
            worker: {key: (values or {}).get(key) for key in
                     ("PERI_DIAG_DIR", "PERI_NATIVE_GATE_TRACE", "PERI_DURABILITY_OBSERVER")}
            for worker, values in (worker_environ or {}).items()
            if isinstance(values, dict)
        },
        "observer_switches": {"PERI_DIAG_DIR": "unset", "PERI_NATIVE_GATE_TRACE": "unset",
                              "PERI_DURABILITY_OBSERVER": "unset",
                              "sql_open_observer": "off"},
        "stop": stop,
        "launcher_stop": launcher_stop,
        "cases": records,
        "case_ids": [record["case"] for record in records],
        "mismatches": mismatches,
        "new_implementation": {
            "checker_sha256": leglib.sha256_file(ROOT / "checks" / "check.py"),
            "driver_hrana_sha256": leglib.sha256_file(
                ROOT / "legs" / "scripts" / "harness" / "issue28" / "hrana.py"),
            "driver_runner_sha256": leglib.sha256_file(
                ROOT / "legs" / "scripts" / "harness" / "issue28" / "runner.py"),
        },
        "old_implementation": {
            "checker_sha256": leglib.sha256_file(ROOT.parent / "rev9" / "checks" / "check.py"),
            "note": "the frozen revision-9 checker is loaded read-only and driven on the same "
                    "bytes; it must fail on every case",
        },
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print("GATE0-REAL %s cases=%d mismatches=%d"
          % (manifest["status"], len(records), len(mismatches)))
    for mismatch in mismatches:
        print("  MISMATCH " + mismatch)
    return 0 if manifest["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
