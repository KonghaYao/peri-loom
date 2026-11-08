#!/usr/bin/env python3
"""CR-1: acknowledged write, SIGKILL worker, restart it, verify the write survived.

Usage: cr1.py <connection.json> <run-dir> <out.json> <audit-before.json>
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


def worker_pid(run: pathlib.Path) -> int:
    address = json.loads((run / "launch.json").read_text())["workers"]["worker-a"]["address"]
    out = subprocess.run(["pgrep", "-f", "owned-worker .* worker-a %s$" % address],
                         capture_output=True, text=True).stdout.split()
    if out:
        return int(out[0])
    return int(json.loads((run / "topology.json").read_text())["processes"]["worker-a"]["pid"])


def chain_report(run: pathlib.Path) -> dict:
    records = H.audit_count(run)
    entries = []
    for path in [run / "audit" / "events.json"] + sorted((run / "audit").glob("events.json.segment.*")):
        for line in H.read_lines(path):
            try:
                entries.append(json.loads(line))
            except ValueError:
                continue
    payloads = [entry["payload"] for entry in entries]
    contiguous = all(
        later["sequence"] == earlier["sequence"] + 1 for earlier, later in zip(payloads, payloads[1:]))
    linked = all(entry["payload"]["previous"] == previous["hash"]
                 for previous, entry in zip(entries, entries[1:]))
    return {"records": records, "parsed": len(payloads),
            "first_sequence": payloads[0]["sequence"] if payloads else None,
            "last_sequence": payloads[-1]["sequence"] if payloads else None,
            "sequence_contiguous": contiguous, "hash_linked": linked}


def main() -> int:
    connection, run_dir, out, audit_before_path = sys.argv[1:5]
    run = pathlib.Path(run_dir)
    stack = r80_api.load(connection, run_dir)
    started = time.time()
    session = stack.open_session()
    status, document = stack.query(session, "SELECT count(*) FROM threads")
    messages_before = stack.query(session, "SELECT count(*) FROM messages")[1]["result"][0][0]
    marker = "r80-cr1-" + os.urandom(4).hex()
    written = stack.execute(
        session,
        "INSERT INTO threads (id,title,created_at,updated_at,message_count,hidden,archived) "
        "VALUES ('%s','cr1',2,2,0,0,0)" % marker)
    acked = stack.query(session, "SELECT count(*) FROM threads WHERE id='%s'" % marker)[1]["result"][0][0]
    audit_before = H.audit_count(run)
    pid = worker_pid(run)
    os.kill(pid, signal.SIGKILL)
    killed_at = time.time()
    time.sleep(0.3)
    def alive(target: int) -> bool:
        return subprocess.run(["ps", "-p", str(target)], capture_output=True).returncode == 0
    died = not alive(pid)
    remaining = subprocess.run(["pgrep", "-f", "owned-worker .* worker-a "],
                               capture_output=True, text=True).stdout.split()
    time.sleep(1.7)
    while_dead = stack.sql("/v1/sql/open", {"database": stack.database})
    restart = subprocess.run(
        ["bash", str(pathlib.Path(__file__).resolve().parent / "restart_worker.sh"),
         str(run), "worker-a", str(run / "logs" / "worker-a-restart.log")],
        capture_output=True, text=True, env={**os.environ,
                                             "PERI_LEASE_REVALIDATE_INTERVAL_MS": "1000",
                                             "PERI_NATIVE_GATE_TRACE": "0"})
    restarted_at = time.time()
    recovered_at = None
    read_status = None
    read_document = {}
    attempts = []
    deadline = time.time() + 40
    while time.time() < deadline:
        code, reply = stack.sql("/v1/sql/open", {"database": stack.database})
        attempts.append({"t_ms": round((time.time() - restarted_at) * 1000, 1), "status": code,
                         "code": (reply.get("error") or {}).get("code")})
        if code == 200:
            read_status = code
            read_document = reply
            recovered_at = time.time()
            break
        time.sleep(0.2)
    if read_status == 200:
        fresh = read_document["result"]["session"]
        rows = stack.query(fresh, "SELECT count(*) FROM threads WHERE id='%s'" % marker)[1]["result"][0][0]
        messages_after = stack.query(fresh, "SELECT count(*) FROM messages")[1]["result"][0][0]
        total_threads = stack.query(fresh, "SELECT count(*) FROM threads")[1]["result"][0][0]
        stack.close_session(fresh)
    else:
        rows = messages_after = total_threads = None
    result = {
        "write": {"execute": {"status": written[0], "ok": written[1].get("ok")},
                  "acked_rows": acked, "messages_before": messages_before},
        "kill": {"pid": pid, "at_ms": round((killed_at - started) * 1000, 1),
                 "process_gone": died, "other_worker_a_pids": remaining},
        "read_while_dead": {"status": while_dead[0],
                            "code": (while_dead[1].get("error") or {}).get("code")},
        "restart": {"returncode": restart.returncode,
                    "stdout": restart.stdout.strip()[:500],
                    "stderr": restart.stderr.strip()[:500]},
        "recovery": {"attempts": attempts,
                     "recovered_ms": None if recovered_at is None else round((recovered_at - restarted_at) * 1000, 1)},
        "after": {"inserted_rows": rows, "messages": messages_after,
                  "total_threads": total_threads},
        "audit": {"before": audit_before, "after": H.audit_count(run),
                  "chain": chain_report(run)},
    }
    pathlib.Path(out).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    json.dump({"audit_before": audit_before}, open(audit_before_path, "w"))
    print(json.dumps({"out": out, "recovered": read_status == 200}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
