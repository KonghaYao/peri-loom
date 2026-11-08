#!/usr/bin/env python3
"""AM-5: authority unreachable must not revoke, and the lease deadline must.

SIGSTOP the authority process (this round's own stack), observe the revalidation
pass ledger, then read before and after the local lease deadline.  SIGCONT is sent
in a finally block so the stack can be shut down normally.
"""
from __future__ import annotations

import json
import os
import pathlib
import signal
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import r82_api  # noqa: E402


def main() -> int:
    connection = sys.argv[1]
    run_dir = pathlib.Path(sys.argv[2])
    out = pathlib.Path(sys.argv[3])
    worker = sys.argv[4] if len(sys.argv) > 4 else "worker-a"
    stack = r82_api.load(connection, str(run_dir))
    log_path = stack.worker_log(worker)
    authority_pid = int(stack.topology["processes"]["authority"]["pid"])
    session = stack.open_session()
    read_before = stack.query(session, "SELECT count(*) FROM threads")
    before_lines = len(r82_api.read_lines(log_path))
    authority_before = stack.database_state()
    started = time.time()
    document = {"worker": worker, "authority_pid": authority_pid,
                "read_before": {"status": read_before[0],
                                "rows": (read_before[1].get("result") or [[None]])[0][0]},
                "authority_before": {"epoch": authority_before.get("epoch"),
                                     "mode": authority_before.get("mode"),
                                     "remaining_ttl_ms": authority_before.get("remaining_ttl_ms")}}
    paused = False
    try:
        os.kill(authority_pid, signal.SIGSTOP)
        paused = True
        time.sleep(4.0)
        during_lines = r82_api.read_lines(log_path)[before_lines:]
        document["during"] = {
            "trace": r82_api.parse_trace(during_lines),
            "lease_revalidation_lines": [line for line in during_lines
                                         if "event=lease_revalidation" in line],
            "pass_failed_lines": [line for line in during_lines
                                  if "outcome=pass_failed" in line],
            "seconds": round(time.time() - started, 3),
        }
        early = stack.query(session, "SELECT count(*) FROM threads")
        document["read_before_deadline"] = {
            "status": early[0], "ok": bool(early[1].get("ok")),
            "rows": (early[1].get("result") or [[None]])[0][0] if early[0] == 200 else None,
            "error": r82_api.redact(early[1].get("error"))}
        # The local lease deadline is 30 s (dev.py request timeout); wait past it.
        remaining = started + 33.0 - time.time()
        if remaining > 0:
            time.sleep(remaining)
        late = stack.query(session, "SELECT count(*) FROM threads")
        document["read_after_deadline"] = {
            "status": late[0], "ok": bool(late[1].get("ok")),
            "rows": (late[1].get("result") or [[None]])[0][0] if late[0] == 200 else None,
            "error": r82_api.redact(late[1].get("error"))}
        late_lines = r82_api.read_lines(log_path)[before_lines:]
        document["all"] = {
            "trace": r82_api.parse_trace(late_lines),
            "lease_revalidation_lines": [line for line in late_lines
                                         if "event=lease_revalidation" in line],
            "pass_failed_lines": [line for line in late_lines
                                  if "outcome=pass_failed" in line],
        }
    finally:
        if paused:
            os.kill(authority_pid, signal.SIGCONT)
    time.sleep(2.0)
    recovered_lines = r82_api.read_lines(log_path)[before_lines:]
    document["after_resume"] = {
        "lease_revalidation_lines": [line for line in recovered_lines
                                     if "event=lease_revalidation" in line],
    }
    try:
        stack.close_session(session)
    except Exception:  # noqa: BLE001 - the session may already be gone
        pass
    document["metrics_after"] = r82_api.redact({
        key: stack.metrics().get(key) for key in
        ("session_seats", "active_permits", "unknown_held_permits")})
    document["seconds_total"] = round(time.time() - started, 2)
    filtered, hits = r82_api.redact_with_hits(document)
    filtered["redaction"] = {"filtered_fields": len(hits)}
    out.write_text(json.dumps(filtered, indent=2, ensure_ascii=False) + "\n")
    during = document.get("during", {}).get("trace") or []
    print(json.dumps({
        "during_passes": len(during),
        "during_errors": sum(item["errors"] for item in during),
        "during_revoked": sum(item["revoked"] for item in during),
        "pass_failed": len(document.get("during", {}).get("pass_failed_lines") or []),
        "read_before_deadline": document["read_before_deadline"]["status"],
        "read_after_deadline": {k: document["read_after_deadline"][k]
                                for k in ("status", "error")},
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
