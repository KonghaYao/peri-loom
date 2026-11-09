#!/usr/bin/env python3
"""G0-4: no false revocation while the controller keeps renewing (interval=50).

Renewal fires when the remaining TTL drops to TTL/2 (30 s / 2 = 15 s,
controller/reconcile_loop.go:369-375), so a window long enough for >=10 renewal_sequence
increments on one binding is ~160 s. The F1 load runs at ~10 rps, far under the 500 rps
quota, so no 429 can void the window.
"""
from __future__ import annotations

import json
import pathlib
import sys
import time
import uuid

sys.path.insert(0, '/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/gate0/scripts')
import g0lib as L  # noqa: E402

LABEL = "g04"
RUN = pathlib.Path("/private/tmp/r84-stageA-exec/runs/g0-s4")
DIAG = pathlib.Path("/private/tmp/r84-stageA-exec/g0/diag-g04")
PORT = 25088
DB1 = {"namespace": {"tenant": "local_default", "database": "demo"}, "branch": "main"}
WINDOW_SECONDS = 165.0
PERIOD_SECONDS = 0.1
F1 = [{"type": "execute", "sql": "SELECT 1", "want_rows": True}, {"type": "close"}]

result = {"id": "G0-4", "started_utc": L.now_utc(), "run_dir": str(RUN), "port": PORT,
          "interval_ms": 50, "window_seconds": WINDOW_SECONDS, "requests": []}

stack = L.Stack(LABEL, RUN, PORT, DIAG, L.BIN / "peri-loom-cand",
                {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "50",
                 "PERI_NATIVE_GATE_TRACE": "1", "PERI_DIAG_SLOW": "1",
                 "PERI_DIAG_DIR": str(DIAG), "PERI_DIAG_RPC_LINK": "1",
                 "PERI_HRANA_EXPERIMENTAL": "1"})
DIAG.mkdir(parents=True, exist_ok=True)
DIAG.chmod(0o700)
if not stack.launch():
    L.write_json(L.RAW / "g0-4-failure.json", {"launch": stack.document.get("launch")})
    print("STACK_FAILED")
    sys.exit(2)
result["stack"] = stack.document["stack"]
result["binaries"] = {"worker_sha256": stack.document["worker_sha256"],
                      "platform_sha256": stack.document["platform_sha256"]}
seed = stack.seed()
result["seed"] = seed
if seed["exit_code"] != 0:
    result["stop"] = stack.stop()
    L.write_json(L.RAW / "g0-4-failure.json", result)
    print("SEED_FAILED")
    sys.exit(2)

_, session, _, _ = stack.open_session_id()
result["fixture_read"] = stack.query(session, "SELECT count(*) FROM threads")[1]

worker_tail = L.Tail(stack.logs["worker-a"])
sink_tail = L.SinkTail(DIAG / ("rust-slow-%d.jsonl" % stack.pids["worker-a"]))
worker_tail.seek_end()
sink_tail.seek_end()

_, authority_before, _ = stack.authority({"command": "get_database_state", "database": DB1})
result["authority_before"] = authority_before

started = time.monotonic()
next_at = started
count = 0
trace = []
events = []
while time.monotonic() - started < WINDOW_SECONDS:
    now = time.monotonic()
    if now >= next_at:
        request_id = uuid.uuid4().hex
        status, body, error = stack.hrana_pipeline(F1, request_id=request_id)
        count += 1
        result["requests"].append({"n": count, "status": status, "request_id": request_id,
                                   "ok": status == 200, "error": error})
        next_at += PERIOD_SECONDS
    for line in worker_tail.new_lines():
        parsed = L.parse_summary(line)
        if parsed:
            trace.append({"mono": time.monotonic(), **parsed})
    for event in sink_tail.events():
        events.append({"mono": time.monotonic(), **event})
    time.sleep(0.02)
elapsed = time.monotonic() - started
time.sleep(1.0)
for line in worker_tail.new_lines():
    parsed = L.parse_summary(line)
    if parsed:
        trace.append({"mono": time.monotonic(), **parsed})
for event in sink_tail.events():
    events.append({"mono": time.monotonic(), **event})

_, authority_after, _ = stack.authority({"command": "get_database_state", "database": DB1})
result["authority_after"] = authority_after
result["window"] = {"seconds": round(elapsed, 3), "requests": count}
result["trace"] = trace
result["sink_events"] = events
result["status_json"] = {name: json.loads((DIAG / ("rust-slow-%d.status.json" % stack.pids[name])).read_text())
                         if (DIAG / ("rust-slow-%d.status.json" % stack.pids[name])).exists() else None
                         for name in ("authority", "worker-a", "worker-b")}
result["full_summaries"] = [L.parse_summary(line)
                            for line in stack.logs["worker-a"].read_text(errors="replace").splitlines()
                            if L.parse_summary(line)]
result["full_lease_lines"] = [line for line in stack.logs["worker-a"].read_text(errors="replace").splitlines()
                              if "lease_revalidation" in line and "NATIVE_LEASE_REVALIDATE" not in line]
result["stop"] = stack.stop()
result["launcher_stop"] = stack.launcher_stop_record()
result["finished_utc"] = L.now_utc()
L.write_json(L.RAW / "g0-4-raw.json", result)

seq_before = (((authority_before or {}).get("result") or {}).get("binding") or {}).get("renewal_sequence")
seq_after = (((authority_after or {}).get("result") or {}).get("binding") or {}).get("renewal_sequence")
print(json.dumps({"requests": count, "seconds": round(elapsed, 1),
                  "ok": sum(1 for r in result["requests"] if r["ok"]),
                  "renewal_sequence_before": seq_before, "renewal_sequence_after": seq_after,
                  "trace_lines": len(trace), "sink_events": len(events),
                  "stop": result["stop"]}, ensure_ascii=False))
