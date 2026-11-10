#!/usr/bin/env python3
"""A-arm self-certification (protocol.md §3 rule 3).

`PERI_DIAG_*` may not be on during a timed window (void_conditions[7]), so the
`validate_session ≈ 1.0/request (±10 %)` check for arm A runs on its own stack with
its own fresh volume, in the same F1 pipeline shape as the harness. This is not a
measurement leg and its latency is not reported as a performance number.

Corroboration: Gate 0 G0-5 measured the same ratio (20/20) on the Gate 0 stack.
"""
from __future__ import annotations

import json
import pathlib
import sys
import time
import uuid

HERE = pathlib.Path(__file__).resolve().parent
D = HERE.parent.parent
sys.path.insert(0, str(D / "gate0" / "scripts"))
sys.path.insert(0, str(HERE))

import g0lib as L  # noqa: E402

REQUESTS = 20
F1 = [{"type": "execute", "sql": "SELECT 1", "want_rows": True}, {"type": "close"}]
OUT = D / "legs" / "_selfcheck"
DIAG = pathlib.Path("/private/tmp/r84-stageA-exec/perf/diag-selfcheck")
RUN = L.pathlib.Path("/private/tmp/r84-stageA-exec/runs/perf-selfcheck-a")
PORT = 24699


def main() -> int:
    DIAG.mkdir(parents=True, exist_ok=True)
    DIAG.chmod(0o700)
    OUT.mkdir(parents=True, exist_ok=True)
    if RUN.exists():
        raise SystemExit("self-check run dir already exists: %s" % RUN)
    env = {"PERI_HRANA_EXPERIMENTAL": "1",
           "PERI_SESSION_VALIDATION_LOCAL": "0",
           "PERI_LEASE_REVALIDATE_INTERVAL_MS": "0",
           "PERI_DIAG_SLOW": "1", "PERI_DIAG_DIR": str(DIAG),
           "PERI_DIAG_RPC_LINK": "1",  # the RPC-link sink is what carries validate_session
           }
    stack = L.Stack("r83-arm-selfcheck-a", RUN, PORT, DIAG, L.BIN / "peri-loom-cand", env)
    record = {"kind": "arm-selfcheck", "measurement_leg": False, "arm": "A",
              "requests": REQUESTS, "port": PORT, "run_dir": str(RUN), "env": env,
              "started_utc": L.now_utc()}
    if not stack.launch():
        record["error"] = "stack did not start"
        record["launch"] = stack.document.get("launch")
        L.write_json(OUT / "arm-selfcheck.json", record)
        return 1
    worker_env = {}
    for name in ("worker-a", "worker-b"):
        worker_env[name] = L.ps_environ(stack.pids[name])
    record["worker_environ"] = {
        name: {key: environ.get(key) for key in
               ("PERI_SESSION_VALIDATION_LOCAL", "PERI_LEASE_REVALIDATE_INTERVAL_MS")}
        for name, environ in worker_env.items()}
    record["seed"] = stack.seed()
    try:
        sink = L.SinkTail(DIAG / ("rust-slow-%d.jsonl" % stack.pids["worker-a"]))
        sink.seek_end()
        statuses = []
        for _ in range(REQUESTS):
            status, _, error = stack.hrana_pipeline(F1, request_id=uuid.uuid4().hex)
            statuses.append({"status": status, "error": error})
            time.sleep(0.02)
        time.sleep(1.2)
        events = sink.events()
        commands = {}
        for event in events:
            name = str(event.get("command") or "?")
            commands[name] = commands.get(name, 0) + 1
        ok = sum(1 for item in statuses if item["status"] == 200)
        ratio = commands.get("validate_session", 0) / REQUESTS if REQUESTS else None
        record.update({
            "requests_ok": ok, "statuses": statuses,
            "sink_commands": commands,
            "validate_session_per_request": round(ratio, 4) if ratio is not None else None,
            "sink_events": len(events),
            "within_ten_percent": bool(ratio is not None and abs(ratio - 1.0) <= 0.10),
            "pass": bool(ok == REQUESTS and ratio is not None and abs(ratio - 1.0) <= 0.10),
        })
    finally:
        record["stop"] = stack.stop()
        record["launcher_stop"] = stack.launcher_stop_record()
        record["end_utc"] = L.now_utc()
        L.write_json(OUT / "arm-selfcheck.json", record)
    print(json.dumps({key: record.get(key) for key in
                      ("requests_ok", "sink_commands", "validate_session_per_request",
                       "within_ten_percent", "pass")}, ensure_ascii=False))
    return 0 if record.get("pass") else 1


if __name__ == "__main__":
    raise SystemExit(main())
