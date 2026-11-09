#!/usr/bin/env python3
"""G0-7 assertion 5: a main stack must still establish *after* the illegal-value injections.

The frozen wording is "故障注入后主栈仍可正常建立". g07.py only starts a bare worker, so this
script starts the full launcher stack (authority + platform + two workers) after the
injections, seeds the fixture, serves 20 F1 requests and stops cleanly.  It is a mechanism
check, not a performance leg: no diagnostics beyond the launcher defaults, no timed window.
"""
from __future__ import annotations

import json
import pathlib
import sys
import time
import uuid

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import g0lib as L  # noqa: E402

LABEL = "g07-post"
RUN = L.WORK.parent / "runs" / "g0-s7-post"
PORT = 25084
F1 = [{"type": "execute", "sql": "SELECT 1", "want_rows": True}, {"type": "close"}]

record = {"id": "g0-7-post-injection", "started_utc": L.now_utc(),
          "run_dir": str(RUN), "port": PORT}
diag = L.WORK / "diag-g07-post"
diag.mkdir(parents=True, exist_ok=True)
diag.chmod(0o700)
stale = L.WORK / "logs" / ("%s-launcher.log" % LABEL)
stale.unlink(missing_ok=True)
stack = L.Stack(LABEL, RUN, PORT, diag, L.BIN / "peri-loom-cand",
                {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "1000", "PERI_HRANA_EXPERIMENTAL": "1"})
if not stack.launch():
    record["error"] = "stack did not start"
    record["launch"] = stack.document.get("launch")
    L.write_json(L.RAW / "g0-7-post-injection.json", record)
    print("STACK_FAILED")
    raise SystemExit(2)
record["stack"] = stack.document["stack"]
record["binaries"] = {"worker_sha256": stack.document["worker_sha256"],
                      "platform_sha256": stack.document["platform_sha256"]}
seed = stack.seed()
record["seed"] = seed
requests = []
for _ in range(20):
    request_id = uuid.uuid4().hex
    status, body, error = stack.hrana_pipeline(F1, request_id=request_id)
    steps = (body or {}).get("results") or []
    step_error = any(isinstance(step, dict) and (step.get("error") or step.get("type") == "error")
                     for step in steps)
    requests.append({"status": status, "steps": len(steps), "step_error": step_error,
                     "ok": status == 200 and not step_error and error is None,
                     "error": error})
    time.sleep(0.02)
record["requests"] = requests
record["ok"] = sum(1 for item in requests if item["ok"])
record["trace_lines"] = len([line for line in stack.logs["worker-a"].read_text(
    errors="replace").splitlines() if "NATIVE_LEASE_REVALIDATE" in line])
record["stop"] = stack.stop()
record["launcher_stop"] = stack.launcher_stop_record()
record["finished_utc"] = L.now_utc()
L.write_json(L.RAW / "g0-7-post-injection.json", record)
print(json.dumps({"ok": record["ok"], "requests": len(requests),
                  "stop": record["stop"]}, ensure_ascii=False))
