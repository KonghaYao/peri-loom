#!/usr/bin/env python3
"""R82 stack control: start / wait / stop one dev.py launcher stack.

The launcher is the candidate `dev.py` (extracted from candidate commit e5607b14),
because the frozen protocol names that version as the launcher; the repository tree
is never modified.  Nothing secret is printed: readiness only reports status codes,
and `environ` only reports the frozen two switches plus the diagnostic names.

Usage:
  r82_stack.py start --stack-dir DIR --port PORT [--interval V] [--local V]
                     [--worker cand|base] [--platform cand|base]
                     [--trace] [--diag] [--hrana]
  r82_stack.py wait  --stack-dir DIR
  r82_stack.py stop  --stack-dir DIR
  r82_stack.py environ --stack-dir DIR
  r82_stack.py status --stack-dir DIR
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import resource
import signal
import subprocess
import sys
import time

WORK = pathlib.Path("/private/tmp/r82")
BIN = WORK / "bin"
DEV_PY = WORK / "r82v" / "dev-r82.py"
BINARIES = {
    "cand": {"platform": BIN / "peri-platform-r82-cand", "worker": BIN / "worker-r82-cand"},
    "base": {"platform": BIN / "peri-platform-base", "worker": BIN / "worker-base"},
}
WATCH = ("PERI_LEASE_REVALIDATE_INTERVAL_MS", "PERI_SESSION_VALIDATION_LOCAL",
         "PERI_NATIVE_GATE_TRACE", "PERI_DIAG_SLOW", "PERI_DIAG_RPC_LINK", "PERI_DIAG_DIR")


def _raise_fd_limit():
    try:
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        target = 92160
        if hard != resource.RLIM_INFINITY:
            target = min(target, hard)
        if soft != resource.RLIM_INFINITY and soft < target:
            resource.setrlimit(resource.RLIMIT_NOFILE, (target, hard))
    except (ValueError, OSError):
        pass


def stack_paths(stack_dir: pathlib.Path):
    return stack_dir / "run", stack_dir / "launcher.log", stack_dir / "diag"


def start(args) -> int:
    stack_dir = pathlib.Path(args.stack_dir)
    run, log_path, diag = stack_paths(stack_dir)
    stack_dir.mkdir(parents=True, exist_ok=True)
    diag.mkdir(parents=True, exist_ok=True)
    # dev.py refuses a diagnostic directory that is group/world accessible.
    os.chmod(diag, 0o700)
    if run.exists():
        print("run directory already exists; refusing to reuse it", file=sys.stderr)
        return 2
    chosen = BINARIES[args.worker]
    platform = BINARIES[args.platform]["platform"]
    environment = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin:/usr/sbin:/sbin"),
        "HOME": os.environ.get("HOME", "/tmp"),
        "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
        "LANG": os.environ.get("LANG", "en_US.UTF-8"),
        "TZ": os.environ.get("TZ", "UTC"),
        "PERI_RUST_BINARY": str(chosen["worker"]),
        "PERI_PLATFORM_BINARY": str(platform),
        "PERI_HRANA_EXPERIMENTAL": "1",
    }
    if args.interval is not None:
        environment["PERI_LEASE_REVALIDATE_INTERVAL_MS"] = str(args.interval)
    if args.local is not None:
        environment["PERI_SESSION_VALIDATION_LOCAL"] = str(args.local)
    if args.trace:
        environment["PERI_NATIVE_GATE_TRACE"] = "1"
    if args.diag:
        environment["PERI_DIAG_SLOW"] = "1"
        environment["PERI_DIAG_DIR"] = str(diag)
        environment["PERI_DIAG_RPC_LINK"] = "1"
    command = [sys.executable, str(DEV_PY), "--run-dir", str(run), "--no-build",
               "--listen", "127.0.0.1:%d" % args.port]
    with open(log_path, "ab") as log:
        process = subprocess.Popen(command, env=environment, stdout=log, stderr=log,
                                   stdin=subprocess.DEVNULL, start_new_session=True,
                                   preexec_fn=_raise_fd_limit)
    (stack_dir / "launcher.pid").write_text(str(process.pid))
    (stack_dir / "stack.json").write_text(json.dumps({
        "launcher_pid": process.pid,
        "port": args.port,
        "dev_py": str(DEV_PY),
        "platform": str(platform),
        "worker": str(chosen["worker"]),
        "environment_names": sorted(name for name in watch_names(environment)),
        "interval": args.interval,
        "local": args.local,
        "trace": bool(args.trace),
        "diag": bool(args.diag),
        "started_unix_ms": int(time.time() * 1000),
    }, indent=2) + "\n")
    print(json.dumps({"launcher_pid": process.pid, "run": str(run)}))
    return 0


def watch_names(environment: dict) -> list[str]:
    return [name for name in WATCH if name in environment]


def wait(args) -> int:
    stack_dir = pathlib.Path(args.stack_dir)
    run, _, _ = stack_paths(stack_dir)
    connection = run / "connection.json"
    deadline = time.time() + args.timeout
    last = None
    while time.time() < deadline:
        if connection.exists():
            try:
                document = json.loads(connection.read_text())
                import urllib.request
                request = urllib.request.Request(
                    document["endpoint"].rstrip("/") + "/v1/databases/status",
                    data=json.dumps({"database": document["database"],
                                     "request_id": "r82-stack-wait"}).encode(),
                    headers={"Authorization": "Bearer " + document["project_api_key"],
                             "Content-Type": "application/json"},
                    method="POST")
                with urllib.request.urlopen(request, timeout=10) as response:
                    body = json.loads(response.read() or b"{}")
                if response.status == 200 and body.get("ok"):
                    print(json.dumps({"ready": True, "elapsed_s": round(args.timeout - (deadline - time.time()), 1)}))
                    return 0
                last = "status not ok: %r" % (body.get("error"),)
            except Exception as error:  # noqa: BLE001 - readiness probe
                last = "%s: %s" % (type(error).__name__, error)
        time.sleep(0.25)
    print("stack not ready: %s" % last, file=sys.stderr)
    return 1


def launcher_pid(stack_dir: pathlib.Path) -> int | None:
    path = stack_dir / "launcher.pid"
    if not path.exists():
        return None
    try:
        pid = int(path.read_text().strip())
    except ValueError:
        return None
    return pid


def stop(args) -> int:
    stack_dir = pathlib.Path(args.stack_dir)
    run, _, _ = stack_paths(stack_dir)
    pid = launcher_pid(stack_dir)
    if pid is None:
        print("no launcher pid recorded", file=sys.stderr)
        return 2
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        pass
    else:
        os.kill(pid, signal.SIGTERM)
    deadline = time.time() + args.timeout
    while time.time() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.25)
    else:
        print("launcher still alive after %ss: %d" % (args.timeout, pid), file=sys.stderr)
        return 1
    record = run / "launcher-stop.json"
    summary = {"launcher_stop_present": record.exists()}
    if record.exists():
        try:
            document = json.loads(record.read_text())
            payload = document.get("payload")
            if isinstance(payload, str):
                payload = json.loads(payload)
            summary["launcher_stop"] = {key: payload.get(key) for key in
                                        ("outcome", "reason", "unresolved_operations",
                                         "terminal_proof_written")}
        except Exception as error:  # noqa: BLE001
            summary["launcher_stop_error"] = "%s: %s" % (type(error).__name__, error)
    print(json.dumps(summary, sort_keys=True))
    return 0


def environ(args) -> int:
    """Report only the frozen switch presence for each worker process."""
    stack_dir = pathlib.Path(args.stack_dir)
    run, _, _ = stack_paths(stack_dir)
    topology = json.loads((run / "topology.json").read_text())
    result = {}
    for name, entry in sorted(topology["processes"].items()):
        pid = int(entry["pid"])
        try:
            text = subprocess.run(["ps", "-E", "-p", str(pid), "-ww"],
                                  capture_output=True, text=True, timeout=10).stdout
        except subprocess.SubprocessError:
            text = ""
        found = {}
        for name_hit in WATCH:
            marker = name_hit + "="
            index = text.find(marker)
            if index >= 0:
                tail = text[index + len(marker):]
                value = tail.split(" ", 1)[0].strip()
                found[name_hit] = value
        result[name] = found
    print(json.dumps({"watched": result, "pid": {name: int(entry["pid"])
                                                 for name, entry in topology["processes"].items()}},
                     indent=2))
    return 0


def status(args) -> int:
    stack_dir = pathlib.Path(args.stack_dir)
    pid = launcher_pid(stack_dir)
    alive = False
    if pid is not None:
        try:
            os.kill(pid, 0)
            alive = True
        except ProcessLookupError:
            alive = False
    print(json.dumps({"launcher_pid": pid, "alive": alive}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    start_p = sub.add_parser("start")
    start_p.add_argument("--stack-dir", required=True)
    start_p.add_argument("--port", type=int, required=True)
    start_p.add_argument("--interval", default=None)
    start_p.add_argument("--local", default=None)
    start_p.add_argument("--worker", choices=("cand", "base"), default="cand")
    start_p.add_argument("--platform", choices=("cand", "base"), default="cand")
    start_p.add_argument("--trace", action="store_true")
    start_p.add_argument("--diag", action="store_true")
    for name in ("wait", "stop", "environ", "status"):
        item = sub.add_parser(name)
        item.add_argument("--stack-dir", required=True)
        item.add_argument("--timeout", type=float, default=120.0)
    args = parser.parse_args()
    return {"start": start, "wait": wait, "stop": stop,
            "environ": environ, "status": status}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
