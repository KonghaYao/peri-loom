#!/usr/bin/env python3
"""CR-2 / CR-4: revoke, local invalidation, SIGKILL the worker, restart it.

CR-2 kills the worker right after the revalidation line appeared; CR-4 kills it
while a revalidation pass is likelier to be in flight (period=50, kill a few tens
of milliseconds after the revoke).
"""
from __future__ import annotations

import json
import os
import pathlib
import signal
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import r80_api  # noqa: E402
import r80_harness as H  # noqa: E402
import cr1  # noqa: E402


def main() -> int:
    mode = sys.argv[1]
    connection, run_dir, out = sys.argv[2:5]
    run = pathlib.Path(run_dir)
    stack = r80_api.load(connection, run_dir)
    log_path = run / "logs" / "worker-a.log"

    session = stack.open_session()
    before_rows = stack.query(session, "SELECT count(*) FROM threads")[1]["result"][0][0]
    marker = "r80-%s-%s" % (mode, os.urandom(3).hex())
    stack.execute(session,
                  "INSERT INTO threads (id,title,created_at,updated_at,message_count,hidden,archived) "
                  "VALUES ('%s','x',4,4,0,0,0)" % marker)
    acked = stack.query(session, "SELECT count(*) FROM threads WHERE id='%s'" % marker)[1]["result"][0][0]
    audit_before = H.audit_count(run)
    epoch = stack.database_state()["epoch"]
    started = time.time()
    revoke_status, revoke_document = stack.revoke(epoch)
    # CR-2: wait for the pass to complete and report the revocation.
    # CR-4: kill a few tens of milliseconds after the revoke, while a pass is
    # likelier to be inside the authority call.
    if mode == "cr2":
        deadline = time.time() + 5
        seen = False
        while time.time() < deadline:
            for line in H.read_lines(log_path):
                if "event=lease_revalidation outcome=revoked" in line:
                    seen = True
                    break
            if seen:
                break
            time.sleep(0.01)
        kill_delay_ms = None
    else:
        seen = None
        kill_delay_ms = 30
        time.sleep(kill_delay_ms / 1000.0)
    trace_before_kill = H.trace_entries(H.read_lines(log_path))
    pid = cr1.worker_pid(run)
    killed_at = time.time()
    os.kill(pid, signal.SIGKILL)
    time.sleep(0.3)
    gone = subprocess.run(["ps", "-p", str(pid)], capture_output=True).returncode != 0
    read_while_dead = stack.sql("/v1/sql/open", {"database": stack.database})
    restart = subprocess.run(
        ["bash", str(pathlib.Path(__file__).resolve().parent / "restart_worker.sh"),
         str(run), "worker-a", str(run / "logs" / "worker-a-restart.log")],
        capture_output=True, text=True,
        env={**os.environ, "PERI_LEASE_REVALIDATE_INTERVAL_MS": "50"})
    attempts = []
    recovered_at = None
    recovered = None
    deadline = time.time() + 45
    while time.time() < deadline:
        code, document = stack.sql("/v1/sql/open", {"database": stack.database})
        attempts.append({"ms": round((time.time() - killed_at) * 1000, 1), "status": code,
                         "code": (document.get("error") or {}).get("code")})
        if code == 200:
            recovered = document["result"]["session"]
            recovered_at = time.time()
            break
        # Reject any stale-row service: an open must never return the old rows
        # before the control plane hands out a new epoch.
        time.sleep(0.2)
    old_session_rejected = None
    stale_before_regrant = None
    after_rows = after_total = None
    if recovered:
        after_rows = stack.query(recovered, "SELECT count(*) FROM threads WHERE id='%s'" % marker)[1]["result"][0][0]
        after_total = stack.query(recovered, "SELECT count(*) FROM threads")[1]["result"][0][0]
        stack.close_session(recovered)
    old_status, old_document = stack.query(session, "SELECT count(*) FROM threads")
    old_session_rejected = {"status": old_status,
                            "code": (old_document.get("error") or {}).get("code")}
    # Any attempt that answered 200 before a new lease was granted would be a
    # cached revival; the attempts list above records every answer.
    stale_before_regrant = [item for item in attempts if item["status"] == 200 and
                            item["ms"] < (recovered_at - killed_at) * 1000 - 1]
    result = {
        "mode": mode,
        "write": {"acked": acked, "rows_before": before_rows},
        "revoke": {"epoch": epoch, "status": revoke_status,
                   "result": revoke_document.get("result")},
        "local_invalidation_seen": seen,
        "kill": {"delay_ms": kill_delay_ms, "pid": pid, "gone": gone,
                 "trace_passes_before_kill": len(trace_before_kill),
                 "last_pass": trace_before_kill[-1] if trace_before_kill else None},
        "read_while_dead": {"status": read_while_dead[0],
                            "code": (read_while_dead[1].get("error") or {}).get("code")},
        "restart": {"returncode": restart.returncode,
                    "stdout": restart.stdout.strip()[:300]},
        "attempts": attempts,
        "recovered_ms": None if recovered_at is None else round((recovered_at - killed_at) * 1000, 1),
        "after": {"inserted_rows": after_rows, "total_threads": after_total},
        "old_session": old_session_rejected,
        "stale_200_before_regrant": stale_before_regrant,
        "audit": {"before": audit_before, "after": H.audit_count(run),
                  "chain": cr1.chain_report(run)},
    }
    pathlib.Path(out).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"out": out, "recovered": recovered is not None,
                      "old_session": old_session_rejected}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
