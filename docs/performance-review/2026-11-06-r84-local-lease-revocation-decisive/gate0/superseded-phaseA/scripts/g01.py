#!/usr/bin/env python3
"""G0-1 + G0-2 + G0-6(F arm) + G0-8(2,3) on one F-arm stack (interval=1000, 30 s window).

The load is a fixed schedule of Hrana JSON pipelines `[execute SELECT 1, close]` — the F1
wire shape — one request every 100 ms for 30.5 s (305 requests, ~10 rps, well inside the
frozen 500 rps quota). Instrumentation is the frozen set: PERI_NATIVE_GATE_TRACE and the
pre-existing PERI_DIAG_SLOW/RPC_LINK sink.
"""
from __future__ import annotations

import json
import pathlib
import sys
import time
import uuid

sys.path.insert(0, '/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/gate0/scripts')
import g0lib as L  # noqa: E402

LABEL = "s1-f8b"
RUN = pathlib.Path("/private/tmp/r84-stageA-exec/runs/g0-s1-f8b")
DIAG = pathlib.Path("/private/tmp/r84-stageA-exec/g0/diag-s1h-b")
PORT = 25084
INTERVAL_MS = 1000
WINDOW_SECONDS = 30.5
PERIOD_SECONDS = 0.1

F1 = [{"type": "execute", "sql": "SELECT 1", "want_rows": True}, {"type": "close"}]

result = {"id": "s1", "label": LABEL, "started_utc": L.now_utc(),
          "window_seconds_planned": WINDOW_SECONDS, "period_seconds": PERIOD_SECONDS,
          "interval_ms": INTERVAL_MS, "run_dir": str(RUN), "port": PORT,
          "diag_dir": str(DIAG), "requests": []}

stack = L.Stack(LABEL, RUN, PORT, DIAG, L.BIN / "peri-loom-cand",
                {"PERI_LEASE_REVALIDATE_INTERVAL_MS": str(INTERVAL_MS),
                 "PERI_HRANA_EXPERIMENTAL": "1",
                 "PERI_NATIVE_GATE_TRACE": "1", "PERI_DIAG_SLOW": "1",
                 "PERI_DIAG_DIR": str(DIAG), "PERI_DIAG_RPC_LINK": "1"})
DIAG.mkdir(parents=True, exist_ok=True)
DIAG.chmod(0o700)  # dev.py rejects a diagnostic directory with group/other bits
if not stack.launch():
    L.write_json(L.RAW / "g0-1-failure.json", {"error": "stack did not start",
                                                "launch": stack.document.get("launch")})
    print("STACK_FAILED")
    sys.exit(2)

result["stack"] = stack.document["stack"]
result["binaries"] = {"worker_sha256": stack.document["worker_sha256"],
                      "platform_sha256": stack.document["platform_sha256"],
                      "dev_py_sha256": stack.document["dev_py_sha256"]}

seed = stack.seed()
result["seed"] = seed
if seed["exit_code"] != 0:
    L.write_json(L.RAW / "g0-1-seed-failure.json", {"seed": seed, "stop": stack.stop(),
                                                    "launcher_stop": stack.launcher_stop_record()})
    print("SEED_FAILED")
    sys.exit(2)

# One open session keeps handles > 0; the fixture load already made the database resident.
_, opened, error = stack.open_session()
result["session_open"] = {"status": (opened or {}).get("status"), "ok": bool((opened or {}).get("ok")),
                          "error": error}
session = (opened or {}).get("session")
_, rows, error = stack.query(session, "SELECT count(*) FROM threads")
result["fixture_read"] = {"status": (rows or {}).get("status"), "rows": (rows or {}).get("result"), "error": error}

_, state_before, _ = stack.worker_state("worker-a")
_, metrics_before, _ = stack.metrics()
_, worker_metrics_before, _ = stack.worker_metrics("worker-a")
worker_dir_before = L.tree_snapshot(RUN / "owned-proof")
audit_before = L.audit_chain(RUN)
result["before"] = {"worker_state_databases": (state_before or {}).get("result", {}).get("databases"),
                    "metrics": metrics_before, "worker_metrics": worker_metrics_before,
                    "worker_owned_proof": {k: v for k, v in worker_dir_before.items()
                                           if k != "entries"}}

# warm-up (outside the window)
for _ in range(3):
    stack.hrana_pipeline(F1)
time.sleep(0.3)

worker_tail = L.Tail(stack.logs["worker-a"])
sink_tail = L.SinkTail(DIAG / ("rust-slow-%d.jsonl" % stack.pids["worker-a"]))
worker_tail.seek_end()
sink_tail.seek_end()

trace_samples = []   # (mono, parsed)
raw_trace = []       # (mono, line)
events = []          # (mono, event)
window_start_unix_ms = int(time.time() * 1000)
started = time.monotonic()
next_at = started
count = 0
while True:
    now = time.monotonic()
    if now - started >= WINDOW_SECONDS:
        break
    if now >= next_at:
        request_id = uuid.uuid4().hex
        status, body, error = stack.hrana_pipeline(F1, request_id=request_id)
        count += 1
        result["requests"].append({"n": count, "status": status, "request_id": request_id,
                                   "ok": bool((body or {}).get("ok")) or status == 200,
                                   "error": error,
                                   "bases": [r.get("type") for r in (body or {}).get("results", [])]})
        next_at += PERIOD_SECONDS
    for line in worker_tail.new_lines():
        parsed = L.parse_summary(line)
        if parsed:
            trace_samples.append({"mono": time.monotonic(), **parsed})
            raw_trace.append(line)
        else:
            raw_trace.append(line)
    for event in sink_tail.events():
        events.append({"mono": time.monotonic(), **event})
    time.sleep(0.02)

# let the last pass finish and be read
time.sleep(1.8)
for line in worker_tail.new_lines():
    parsed = L.parse_summary(line)
    raw_trace.append(line)
    if parsed:
        trace_samples.append({"mono": time.monotonic(), **parsed})
for event in sink_tail.events():
    events.append({"mono": time.monotonic(), **event})
window_end_unix_ms = int(time.time() * 1000)

_, state_after, _ = stack.worker_state("worker-a")
_, metrics_after, _ = stack.metrics()
_, worker_metrics_after, _ = stack.worker_metrics("worker-a")
worker_dir_after = L.tree_snapshot(RUN / "owned-proof")
audit_after = L.audit_chain(RUN)

result["window"] = {"start_unix_ms": window_start_unix_ms, "end_unix_ms": window_end_unix_ms,
                    "seconds": round((window_end_unix_ms - window_start_unix_ms) / 1000.0, 3),
                    "requests": count}
result["trace_in_window"] = trace_samples
result["raw_trace_in_window"] = raw_trace
result["sink_in_window"] = events
result["audit_before"] = audit_before
result["audit_after"] = {k: v for k, v in audit_after.items() if k != "sequence_gaps" and k != "previous_mismatches"}
result["audit_after_gaps"] = audit_after["sequence_gaps"][:10]
result["audit_after_mismatches"] = audit_after["previous_mismatches"][:10]
result["after"] = {"worker_state_databases": (state_after or {}).get("result", {}).get("databases"),
                   "metrics": metrics_after, "worker_metrics": worker_metrics_after,
                   "worker_owned_proof": {k: v for k, v in worker_dir_after.items()
                                          if k != "entries"}}

# full worker log (pass continuity is checked over the whole trace, not only the window)
full_log = stack.logs["worker-a"].read_text(errors="replace").splitlines()
result["full_trace_lines"] = [line for line in full_log if "NATIVE_LEASE_REVALIDATE" in line]
result["full_other_lease_lines"] = [line for line in full_log
                                    if "lease_revalidation" in line
                                    and "NATIVE_LEASE_REVALIDATE" not in line]
result["worker_b_log_bytes"] = stack.logs["worker-b"].stat().st_size
result["status_json"] = {}
for name in ("authority", "worker-a", "worker-b"):
    path = DIAG / ("rust-slow-%d.status.json" % stack.pids[name])
    result["status_json"][name] = json.loads(path.read_text()) if path.exists() else None

stop = stack.stop()
result["stop"] = stop
result["launcher_stop"] = stack.launcher_stop_record()
result["finished_utc"] = L.now_utc()
L.write_json(L.RAW / "g0-1-s1-arm-f.json", result)
print(json.dumps({"requests": count, "trace_lines": len(trace_samples),
                  "sink_events": len(events), "stop": stop}, ensure_ascii=False))
