#!/usr/bin/env python3
"""G0-7: inject each frozen interval value into a standalone worker process.

The worker is started without a stack (no authority reachable), so only the
startup-time parse is observed.  Success values are left running for a short
observation window and then SIGKILLed; they are this round's own processes.
Only the parse error text is recorded; tokens are supplied as throwaway
fixtures and never printed.
"""
from __future__ import annotations

import json
import os
import pathlib
import signal
import socket
import subprocess
import sys
import tempfile
import time

WORKER = pathlib.Path("/private/tmp/r82/bin/worker-r82-cand")
VALUES = ["49", "30001", "abc", "-1", "", "0", "50", "30000"]
TOKENS = {
    "PERI_WORKER_AUTHORITY_TOKEN": "g07_authority_token________________________",
    "PERI_WORKER_CONTROL_TOKEN": "g07_control_token__________________________",
    "PERI_WORKER_SQL_TOKEN": "g07_sql_token______________________________",
    "PERI_WORKER_KEY_TOKEN": "g07_key_token______________________________",
}


def free_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def run_case(value: str, observation_seconds: float = 2.5) -> dict:
    cache = tempfile.mkdtemp(prefix="r82-g07-")
    port = free_port()
    environment = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": os.environ.get("HOME", "/tmp"),
        "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
        "PERI_LEASE_REVALIDATE_INTERVAL_MS": value,
        "PERI_NATIVE_GATE_TRACE": "1",
        "PERI_KMS_ENDPOINT": "http://127.0.0.1:1",
    }
    environment.update(TOKENS)
    command = [str(WORKER), "owned-worker", "http://127.0.0.1:1", cache, "g07",
               "127.0.0.1:%d" % port]
    process = subprocess.Popen(command, env=environment, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                               start_new_session=True)
    started = time.time()
    alive = True
    try:
        stdout, stderr = process.communicate(timeout=observation_seconds)
    except subprocess.TimeoutExpired:
        alive = False
        os.kill(process.pid, signal.SIGKILL)
        stdout, stderr = process.communicate(timeout=10)
    text = (stderr or b"").decode("utf-8", "replace")
    out = (stdout or b"").decode("utf-8", "replace")
    combined = text + out
    return {
        "injected": value,
        "exited_within_observation": alive,
        "exit_code": process.returncode,
        "observed_seconds": round(time.time() - started, 2),
        "trace_lines": [line for line in combined.splitlines()
                        if line.startswith("NATIVE_LEASE_REVALIDATE")],
        "interval_error": "must be an integer number of milliseconds" in combined,
        "range_error": "must be 0 (disabled) or within [50, 30000]" in combined,
        "lease_revalidation_lines": sum(1 for line in combined.splitlines()
                                        if "event=lease_revalidation" in line),
        "stderr_head": "\n".join(text.splitlines()[:8])[:1200],
    }


def main() -> int:
    out = pathlib.Path(sys.argv[1])
    results = [run_case(value) for value in VALUES]
    document = {"binary": str(WORKER), "values": results}
    out.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
    for item in results:
        print(json.dumps({key: item[key] for key in
                          ("injected", "exited_within_observation", "exit_code",
                           "interval_error", "range_error", "trace_lines")},
                         ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
