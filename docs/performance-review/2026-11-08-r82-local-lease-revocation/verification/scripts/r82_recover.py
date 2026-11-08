#!/usr/bin/env python3
"""CR-1r: run the supported `dev.py --recover` path on the same run directory.

The recovery launcher starts authority + platform with SQL disabled; it is not a
serving stack.  This script records its own output, its exit code and the stop
record, and checks that no marker was deleted by comparing the authority root
object bytes before and after.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import signal
import subprocess
import sys
import time

WORK = pathlib.Path("/private/tmp/r82")
DEV = WORK / "r82v" / "dev-r82.py"
BIN = WORK / "bin"


def marker_hashes(run_dir: pathlib.Path) -> dict:
    """Hash every persisted object-store file that can carry the ownership marker."""
    out = {}
    for root in (run_dir / "backend", run_dir / "authority"):
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            try:
                out[str(path.relative_to(run_dir))] = hashlib.sha256(path.read_bytes()).hexdigest()
            except OSError:
                out[str(path.relative_to(run_dir))] = None
    return out


def main() -> int:
    run_dir = pathlib.Path(sys.argv[1])
    out = pathlib.Path(sys.argv[2])
    log = pathlib.Path(sys.argv[3])
    before = marker_hashes(run_dir)
    environment = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": os.environ.get("HOME", "/tmp"),
        "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
        "PERI_RUST_BINARY": str(BIN / "worker-r82-cand"),
        "PERI_PLATFORM_BINARY": str(BIN / "peri-platform-r82-cand"),
        "PERI_HRANA_EXPERIMENTAL": "1",
    }
    launch = json.loads((run_dir / "launch.json").read_text())
    listen = launch.get("listen")
    started = time.time()
    with open(log, "wb") as handle:
        process = subprocess.Popen(
            [sys.executable, str(DEV), "--run-dir", str(run_dir), "--no-build",
             "--listen", str(listen), "--recover"],
            env=environment, stdout=handle, stderr=handle, stdin=subprocess.DEVNULL,
            start_new_session=True)
    ready = None
    deadline = time.time() + 90
    while time.time() < deadline:
        if process.poll() is not None:
            break
        text = log.read_text(errors="replace") if log.exists() else ""
        if '{"ready": true' in text:
            ready = round(time.time() - started, 2)
            break
        time.sleep(0.5)
    serving_probe = None
    connection = run_dir / "connection.json"
    if connection.exists():
        try:
            sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
            import r82_api
            stack = r82_api.load(connection, run_dir)
            status, document = stack.sql("/v1/sql/open", {"database": stack.database})
            serving_probe = {"status": status, "ok": bool(document.get("ok")),
                             "error": r82_api.redact(document.get("error"))}
            if document.get("ok"):
                session = document["result"]["session"]
                read = stack.query(session, "SELECT count(*) FROM threads")
                serving_probe["read"] = {"status": read[0],
                                         "rows": (read[1].get("result") or [[None]])[0][0]
                                         if read[0] == 200 else None,
                                         "error": r82_api.redact(read[1].get("error"))}
        except Exception as error:  # noqa: BLE001 - SQL disabled is the expected shape
            serving_probe = {"error": "%s: %s" % (type(error).__name__, error)}
    exit_code = process.poll()
    if exit_code is None:
        os.kill(process.pid, signal.SIGTERM)
        try:
            exit_code = process.wait(timeout=120)
        except subprocess.TimeoutExpired:
            os.kill(process.pid, signal.SIGKILL)
            exit_code = process.wait(timeout=10)
    after = marker_hashes(run_dir)
    changed = {key: {"before": before.get(key), "after": after.get(key)}
               for key in set(before) | set(after)
               if before.get(key) != after.get(key)}
    stop = run_dir / "launcher-stop.json"
    stop_payload = None
    if stop.exists():
        document = json.loads(stop.read_text())
        payload = document.get("payload")
        if isinstance(payload, str):
            payload = json.loads(payload)
        stop_payload = {key: payload.get(key) for key in
                        ("outcome", "reason", "unresolved_operations", "terminal_proof_written")}
    document = {
        "run_dir": str(run_dir), "recover_ready_seconds": ready,
        "exit_code": exit_code, "serving_probe": serving_probe,
        "launcher_stop": stop_payload,
        "marker_files_before": len(before), "marker_files_after": len(after),
        "marker_changed": changed,
        "log_tail": log.read_text(errors="replace")[-3000:] if log.exists() else None,
        "seconds_total": round(time.time() - started, 2),
    }
    out.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"ready": ready, "exit_code": exit_code,
                      "serving": serving_probe, "stop": stop_payload,
                      "marker_changed": list(changed)[:6]}, ensure_ascii=False)[:1200])
    return 0


if __name__ == "__main__":
    sys.exit(main())
