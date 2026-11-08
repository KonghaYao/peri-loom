#!/usr/bin/env python3
"""CR-1..CR-4 kill constructions on this round's own stacks.

Modes
  worker-write            CR-1: write one row, ack, close, SIGKILL a worker
  worker-after-revoke     CR-2: revoke, wait for the local invalidation, SIGKILL a worker
  platform-after-revoke   CR-3: revoke, SIGKILL the platform before the pass can act
  worker-during-pass      CR-4: period=50 live, SIGKILL a worker mid-window

The launcher is left to notice the dead process and write its own
`launcher-stop.json`; this script never edits markers, seals or stop proofs.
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

COUNT_SQL = "SELECT count(*) FROM threads"


def launcher_pid(run_dir: pathlib.Path) -> int | None:
    topology = run_dir / "topology.json"
    if not topology.exists():
        return None
    try:
        return int(json.loads(topology.read_text())["launcher_pid"])
    except (ValueError, KeyError):
        return None


def wait_launcher(run_dir: pathlib.Path, pid: int | None, timeout: float = 120.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if pid is not None:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                break
        time.sleep(0.5)
    record = run_dir / "launcher-stop.json"
    summary = {"launcher_alive": None, "launcher_stop": None, "seconds": None}
    if pid is not None:
        try:
            os.kill(pid, 0)
            summary["launcher_alive"] = True
        except ProcessLookupError:
            summary["launcher_alive"] = False
    if record.exists():
        document = json.loads(record.read_text())
        payload = document.get("payload")
        if isinstance(payload, str):
            payload = json.loads(payload)
        summary["launcher_stop"] = {key: payload.get(key) for key in
                                    ("outcome", "reason", "unresolved_operations",
                                     "terminal_proof_written")}
    return summary


def main() -> int:
    connection, run_dir, out, mode = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), sys.argv[4]
    worker = sys.argv[5] if len(sys.argv) > 5 else "worker-a"
    stack = r82_api.load(connection, str(run_dir))
    topology = stack.topology["processes"]
    document = {"mode": mode, "worker": worker, "steps": []}

    def step(name, value):
        document["steps"].append({"name": name,
                                  "at_ms": round((time.time() - started) * 1000, 1),
                                  "value": r82_api.redact(value)})

    started = time.time()
    document["audit_chain_before"] = stack.audit_chain()
    session = None
    if mode == "worker-write":
        session = stack.open_session()
        write = stack.execute(
            session,
            "INSERT INTO threads (id,title,cwd,created_at,updated_at,message_count,hidden,archived) "
            "VALUES ('r82-cr1','cr1','/workspace/issue82',1,1,0,0,0)")
        step("write", {"status": write[0], "ok": bool(write[1].get("ok")),
                       "error": write[1].get("error")})
        read = stack.query(session, "SELECT count(*) FROM threads WHERE id='r82-cr1'")
        step("read_acked", {"status": read[0],
                            "rows": (read[1].get("result") or [[None]])[0][0]})
        close = stack.close_session(session)
        step("close", {"status": close[0], "ok": bool(close[1].get("ok"))})
        session = None
    elif mode in ("worker-after-revoke", "platform-after-revoke"):
        session = stack.open_session()
        read = stack.query(session, COUNT_SQL)
        step("read_before", {"status": read[0],
                             "rows": (read[1].get("result") or [[None]])[0][0]})
        authority = stack.database_state()
        step("revoke", {"epoch": authority.get("epoch"),
                        "status": stack.revoke(authority["epoch"])[0]})
        if mode == "worker-after-revoke":
            log_path = stack.worker_log(worker)
            before = len(r82_api.read_lines(log_path))
            invalidation = None
            deadline = time.time() + 4
            while time.time() < deadline:
                for line in r82_api.read_lines(log_path)[before:]:
                    if "event=lease_revalidation outcome=revoked" in line:
                        invalidation = line
                if invalidation:
                    break
                time.sleep(0.01)
            step("invalidation", {"line": invalidation})
        else:
            time.sleep(0.02)
    elif mode == "worker-during-pass":
        session = stack.open_session()
        stack.query(session, COUNT_SQL)
        time.sleep(0.2)
        step("pass_window", {"note": "period=50 live before the kill"})

    target = None
    if mode in ("worker-write", "worker-after-revoke", "worker-during-pass"):
        target = int(topology[worker]["pid"])
        os.kill(target, signal.SIGKILL)
        step("sigkill", {"target": worker, "pid": target})
    else:
        target = int(topology["platform"]["pid"])
        os.kill(target, signal.SIGKILL)
        step("sigkill", {"target": "platform", "pid": target})

    pid = launcher_pid(run_dir)
    document["launcher"] = wait_launcher(run_dir, pid)
    document["launcher"]["pid"] = pid

    # Reads after the crash.  A failed read is evidence too.
    for label in ("read_after_crash", "read_after_crash_late"):
        try:
            fresh = stack.open_session()
            read = stack.query(fresh, "SELECT count(*) FROM threads WHERE id='r82-cr1'" if mode == "worker-write" else COUNT_SQL)
            rows = (read[1].get("result") or [[None]])[0][0] if read[0] == 200 else None
            step(label, {"status": read[0], "rows": rows,
                         "error": read[1].get("error")})
            try:
                stack.close_session(fresh)
            except Exception:  # noqa: BLE001
                pass
        except Exception as error:  # noqa: BLE001 - the crash may take the surface away
            step(label, {"error": "%s: %s" % (type(error).__name__, error)})
        time.sleep(1.0)
    document["audit_chain_after"] = None
    try:
        document["audit_chain_after"] = stack.audit_chain()
    except Exception as error:  # noqa: BLE001
        document["audit_chain_after"] = {"error": "%s: %s" % (type(error).__name__, error)}
    document["seconds_total"] = round(time.time() - started, 2)
    filtered, hits = r82_api.redact_with_hits(document)
    filtered["redaction"] = {"filtered_fields": len(hits)}
    out.write_text(json.dumps(filtered, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"mode": mode, "launcher": document["launcher"],
                      "reads": [item for item in document["steps"]
                                if item["name"].startswith("read_after")],
                      "sigkill": [item["value"] for item in document["steps"]
                                  if item["name"] == "sigkill"]},
                     ensure_ascii=False)[:1200])
    return 0


if __name__ == "__main__":
    sys.exit(main())
