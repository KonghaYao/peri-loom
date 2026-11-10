#!/usr/bin/env python3
"""G0-6 C arm: interval=0, same 30 s F1 load, snapshots outside the window."""
from __future__ import annotations

import json
import pathlib
import sys
import time
import uuid

sys.path.insert(0, '/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/gate0/scripts')
import g0lib as L  # noqa: E402

LABEL = "s6-c"
RUN = pathlib.Path("/private/tmp/r84-stageA-exec/runs/g0-s6-c")
DIAG = pathlib.Path("/private/tmp/r84-stageA-exec/g0/diag-s6c")
PORT = 25093
WINDOW_SECONDS = 30.5
PERIOD_SECONDS = 0.1
F1 = [{"type": "execute", "sql": "SELECT 1", "want_rows": True}, {"type": "close"}]

result = {"id": "s6-c", "label": LABEL, "started_utc": L.now_utc(),
          "window_seconds_planned": WINDOW_SECONDS, "period_seconds": PERIOD_SECONDS,
          "run_dir": str(RUN), "port": PORT,
          "arm": {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "0",
                  "PERI_SESSION_VALIDATION_LOCAL": "<unset>", "PERI_HRANA_EXPERIMENTAL": "1"},
          "requests": []}

stack = L.Stack(LABEL, RUN, PORT, DIAG, L.BIN / "peri-loom-cand",
                {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "0", "PERI_HRANA_EXPERIMENTAL": "1"})
DIAG.mkdir(parents=True, exist_ok=True)
DIAG.chmod(0o700)
if not stack.launch():
    L.write_json(L.RAW / "g0-6-c-failure.json", {"launch": stack.document.get("launch")})
    print("STACK_FAILED")
    sys.exit(2)
result["stack"] = stack.document["stack"]
result["binaries"] = {"worker_sha256": stack.document["worker_sha256"],
                      "platform_sha256": stack.document["platform_sha256"]}

seed = stack.seed()
result["seed"] = seed
if seed["exit_code"] != 0:
    L.write_json(L.RAW / "g0-6-c-seed-failure.json", {"seed": seed, "stop": stack.stop()})
    print("SEED_FAILED")
    sys.exit(2)

_, opened, _ = stack.open_session()
session = (opened or {}).get("session")
_, rows, _ = stack.query(session, "SELECT count(*) FROM threads")
result["fixture_read"] = {"rows": (rows or {}).get("result")}

_, state_before, _ = stack.worker_state("worker-a")
_, metrics_before, _ = stack.metrics()
audit_before = L.audit_chain(RUN)
worker_before = L.tree_snapshot(RUN / "owned-proof")
result["before"] = {"worker_state": state_before, "metrics": metrics_before,
                    "audit": {k: v for k, v in audit_before.items()
                              if k not in ("sequence_gaps", "previous_mismatches")},
                    "worker_owned_proof": {k: v for k, v in worker_before.items()
                                           if k != "entries"}}

for _ in range(3):
    stack.hrana_pipeline(F1, request_id=uuid.uuid4().hex)
time.sleep(0.3)

started = time.monotonic()
next_at = started
count = 0
while time.monotonic() - started < WINDOW_SECONDS:
    if time.monotonic() >= next_at:
        request_id = uuid.uuid4().hex
        status, body, error = stack.hrana_pipeline(F1, request_id=request_id)
        count += 1
        result["requests"].append({"n": count, "status": status, "request_id": request_id,
                                   "ok": status == 200, "error": error})
        next_at += PERIOD_SECONDS
    time.sleep(0.02)
elapsed = time.monotonic() - started

_, state_after, _ = stack.worker_state("worker-a")
_, metrics_after, _ = stack.metrics()
audit_after = L.audit_chain(RUN)
worker_after = L.tree_snapshot(RUN / "owned-proof")
result["window"] = {"seconds": round(elapsed, 3), "requests": count}
result["after"] = {"worker_state": state_after, "metrics": metrics_after,
                   "audit": {k: v for k, v in audit_after.items()
                             if k not in ("sequence_gaps", "previous_mismatches")},
                   "audit_gaps": audit_after["sequence_gaps"][:10],
                   "audit_mismatches": audit_after["previous_mismatches"][:10],
                   "worker_owned_proof": {k: v for k, v in worker_after.items()
                                          if k != "entries"}}
result["stop"] = stack.stop()
result["launcher_stop"] = stack.launcher_stop_record()
result["finished_utc"] = L.now_utc()
L.write_json(L.RAW / "g0-6-s6-arm-c.json", result)
print(json.dumps({"requests": count, "seconds": round(elapsed, 2),
                  "audit_before": audit_before["records"], "audit_after": audit_after["records"],
                  "stop": result["stop"]}, ensure_ascii=False))
