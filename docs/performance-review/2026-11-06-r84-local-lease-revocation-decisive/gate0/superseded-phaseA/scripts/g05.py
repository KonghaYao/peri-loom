#!/usr/bin/env python3
"""G0-2 assertion 4 (A arm) + G0-5 (interval=0 vs worker-base) — 20 F1 requests each.

Arm A: PERI_SESSION_VALIDATION_LOCAL=0, interval=0 → validate_session ≈1.0/request.
Arm C0: candidate worker, interval=0, local validation default → 0 validate_session,
        0 trace lines, 0 get_database_state, 0 pass_failed; defect-B stale read.
Arm B0: base worker (e7242ea0 build), interval=0 → metrics delta must equal Arm C0.
"""
from __future__ import annotations

import json
import pathlib
import sys
import time
import uuid

sys.path.insert(0, '/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/gate0/scripts')
import g0lib as L  # noqa: E402

F1 = [{"type": "execute", "sql": "SELECT 1", "want_rows": True}, {"type": "close"}]
REQUESTS = 20
DATABASE = {"namespace": {"tenant": "local_default", "database": "demo"}, "branch": "main"}


def run_arm(label, port, run_name, worker, env_extra, use_diag, with_revoke):
    run = pathlib.Path("/private/tmp/r84-stageA-exec/runs/%s" % run_name)
    diag = pathlib.Path("/private/tmp/r84-stageA-exec/g0/diag-%s" % run_name)
    diag.mkdir(parents=True, exist_ok=True)
    diag.chmod(0o700)
    record = {"label": label, "run_dir": str(run), "port": port,
              "worker": str(worker), "worker_sha256": L.sha256_file(worker),
              "env": env_extra, "started_utc": L.now_utc()}
    stack = L.Stack(label, run, port, diag, worker, env_extra)
    if not stack.launch():
        record["error"] = "stack did not start"
        record["launch"] = stack.document.get("launch")
        return record
    record["stack"] = stack.document["stack"]
    record["binaries"] = {"worker_sha256": stack.document["worker_sha256"],
                          "platform_sha256": stack.document["platform_sha256"]}
    seed = stack.seed()
    record["seed"] = seed
    if seed["exit_code"] != 0:
        record["error"] = "seed failed"
        record["stop"] = stack.stop()
        return record
    _, session, _, _ = stack.open_session_id()
    _, rows, _ = stack.query(session, "SELECT count(*) FROM threads")
    record["fixture_read"] = (rows or {}).get("result")

    worker_tail = L.Tail(stack.logs["worker-a"]) if use_diag else None
    sink_tail = L.SinkTail(diag / ("rust-slow-%d.jsonl" % stack.pids["worker-a"])) if use_diag else None
    if worker_tail:
        worker_tail.seek_end()
        sink_tail.seek_end()

    time.sleep(2.0)  # let the deferred durable record of the session open settle
    _, metrics_before, _ = stack.metrics()
    audit_before = L.audit_chain(run)
    requests = []
    for index in range(REQUESTS):
        request_id = uuid.uuid4().hex
        status, body, error = stack.hrana_pipeline(F1, request_id=request_id)
        requests.append({"n": index + 1, "status": status, "request_id": request_id,
                         "ok": status == 200, "error": error})
        time.sleep(0.02)
    time.sleep(1.2)
    _, metrics_after, _ = stack.metrics()
    audit_after = L.audit_chain(run)

    trace_lines, sink_events = [], []
    if use_diag:
        trace_lines = [line for line in worker_tail.new_lines() if "NATIVE_LEASE_REVALIDATE" in line]
        sink_events = sink_tail.events()

    record.update({"requests": requests,
                   "metrics_before": metrics_before, "metrics_after": metrics_after,
                   "audit_before": {k: v for k, v in audit_before.items()
                                    if k not in ("sequence_gaps", "previous_mismatches")},
                   "audit_after": {k: v for k, v in audit_after.items()
                                   if k not in ("sequence_gaps", "previous_mismatches")},
                   "audit_gaps": audit_after["sequence_gaps"][:10],
                   "audit_mismatches": audit_after["previous_mismatches"][:10],
                   "trace_lines": trace_lines,
                   "sink_events": sink_events,
                   "status_json": {name: json.loads((diag / ("rust-slow-%d.status.json"
                                                             % stack.pids[name])).read_text())
                                   if (diag / ("rust-slow-%d.status.json" % stack.pids[name])).exists()
                                   else None
                                   for name in ("authority", "worker-a", "worker-b")}})
    if with_revoke:
        # A fresh session is opened right before the revoke so the deferred session close
        # of the earlier requests cannot retire it.
        _, session, _, _ = stack.open_session_id()
        _, before_read, _ = stack.query(session, "SELECT count(*) FROM threads")
        record["pre_revoke_read"] = before_read
        _, before_state, _ = stack.worker_state("worker-a")
        epoch = None
        for entry in ((before_state or {}).get("result") or {}).get("databases") or []:
            epoch = entry.get("epoch")
        revoke_id = uuid.uuid4().hex
        status, body, error = stack.authority({"command": "revoke",
                                               "request": {"request_id": revoke_id,
                                                           "database": DATABASE,
                                                           "expected_epoch": epoch}},
                                              request_id=revoke_id)
        record["revoke"] = {"status": status, "body": L.redact(body), "error": error,
                            "epoch_before": epoch}
        time.sleep(0.2)
        _, rows_after, error_after = stack.query(session, "SELECT count(*) FROM threads")
        record["stale_read"] = {"status": (rows_after or {}).get("status") if False else None,
                                "body": rows_after, "error": error_after,
                                "sql": "SELECT count(*) FROM threads"}
    record["stop"] = stack.stop()
    record["launcher_stop"] = stack.launcher_stop_record()
    record["finished_utc"] = L.now_utc()
    return record


import sys as _sys
_only = _sys.argv[1] if len(_sys.argv) > 1 else "all"
arms = {}
if _only in ("all", "A"):
    arms["A"] = run_arm("g05-a", 25085, "g0-s2-a", L.BIN / "peri-loom-cand",
                    {"PERI_SESSION_VALIDATION_LOCAL": "0",
                     "PERI_LEASE_REVALIDATE_INTERVAL_MS": "0",
                     "PERI_HRANA_EXPERIMENTAL": "1",
                     "PERI_NATIVE_GATE_TRACE": "1", "PERI_DIAG_SLOW": "1",
                     "PERI_DIAG_DIR": "/private/tmp/r84-stageA-exec/g0/diag-g0-s2-a",
                     "PERI_DIAG_RPC_LINK": "1"}, True, False)
if _only in ("all", "C0"):
    arms["C0"] = run_arm("g05-c0d", 25090, "g0-s5-c0d", L.BIN / "peri-loom-cand",
                     {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "0",
                      "PERI_HRANA_EXPERIMENTAL": "1",
                      "PERI_NATIVE_GATE_TRACE": "1", "PERI_DIAG_SLOW": "1",
                      "PERI_DIAG_DIR": "/private/tmp/r84-stageA-exec/g0/diag-g0-s5-c0d",
                      "PERI_DIAG_RPC_LINK": "1"}, True, True)
if _only in ("all", "B0"):
    arms["B0"] = run_arm("g05-b0b", 25092, "g0-s5-b0b", L.BIN / "peri-loom-base",
                     {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "0",
                      "PERI_HRANA_EXPERIMENTAL": "1"}, False, False)

L.write_json(L.RAW / ("g0-5-arms-%s.json" % _only), arms)
for name, arm in arms.items():
    print(name, {"requests": len(arm.get("requests") or []),
                 "ok": sum(1 for r in arm.get("requests") or [] if r["ok"]),
                 "trace": len(arm.get("trace_lines") or []),
                 "events": len(arm.get("sink_events") or []),
                 "audit_delta": (arm.get("audit_after") or {}).get("records", 0) -
                                (arm.get("audit_before") or {}).get("records", 0),
                 "stop": arm.get("stop")})
