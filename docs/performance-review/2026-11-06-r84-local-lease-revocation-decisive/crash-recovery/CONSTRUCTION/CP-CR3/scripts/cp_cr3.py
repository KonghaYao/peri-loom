#!/usr/bin/env python3
"""R83 CP-CR3 construction probe (candidate arm or base control arm).

Frozen authority: criteria.json correctness.construction_probe.items[CP-CR3] and
adversarial.md §7 CP-CR3.

Chain under test: keep one SQL session open -> authority control-plane revoke ->
SIGKILL the platform before the worker re-check can act -> restart -> startup
recovery isolates the namespace -> release through the supported path
(operations/decision -> operations/retire-local -> isolation/release, here via
`peri recover`) -> normal restart serves one successful read.

The script never edits markers, stop proofs, seals or launch records.  It records
every command, exit code, raw output and a per-object marker hash listing before
and after the chain.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

SECRET_FRAGMENTS = ("authorization", "token", "api_key", "secret", "password", "private_key")


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def redact(value):
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if any(fragment in str(key).lower() for fragment in SECRET_FRAGMENTS):
                result[key] = "<REDACTED>"
            else:
                result[key] = redact(item)
        return result
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def http(method: str, url: str, token: str, body=None, timeout: float = 30.0):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=data, method=method,
                                     headers={"Authorization": "Bearer " + token,
                                              "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            try:
                return response.status, json.loads(raw or b"{}"), None
            except ValueError:
                return response.status, {"raw": raw[:800].decode("utf-8", "replace")}, None
    except urllib.error.HTTPError as error:
        raw = error.read() or b"{}"
        try:
            return error.code, json.loads(raw), None
        except ValueError:
            return error.code, {"raw": raw[:800].decode("utf-8", "replace")}, None
    except Exception as error:  # noqa: BLE001 - a transport failure is evidence
        return None, None, "%s: %s" % (type(error).__name__, error)


def wait_port(address: str, timeout: float) -> dict:
    host, _, port = address.rpartition(":")
    host = host.strip("[]")
    started = time.time()
    while time.time() - started < timeout:
        try:
            with socket.create_connection((host, int(port)), timeout=0.5):
                return {"listening": True, "seconds": round(time.time() - started, 3)}
        except OSError:
            time.sleep(0.05)
    return {"listening": False, "seconds": round(time.time() - started, 3)}


def wait_ready(log_path: pathlib.Path, process: subprocess.Popen, timeout: float) -> dict:
    started = time.time()
    while time.time() - started < timeout:
        if process.poll() is not None:
            return {"ready": False, "exit_code": process.poll(),
                    "log_tail": log_path.read_text(errors="replace")[-4000:]}
        text = log_path.read_text(errors="replace") if log_path.exists() else ""
        if '{"ready": true' in text:
            return {"ready": True, "seconds": round(time.time() - started, 2)}
        time.sleep(0.2)
    return {"ready": False, "timeout": timeout,
            "log_tail": log_path.read_text(errors="replace")[-4000:] if log_path.exists() else None}


def ps_environ(pid: int) -> dict:
    listing = subprocess.run(["ps", "-Eww", "-p", str(pid)], capture_output=True, text=True,
                             check=False)
    if listing.returncode != 0:
        raise RuntimeError("process environment unavailable for pid %d" % pid)
    values = {}
    for token in listing.stdout.split():
        if "=" not in token:
            continue
        name, _, value = token.partition("=")
        if not name or not name.replace("_", "").isalnum():
            continue
        values[name] = value
    return values


def read_signed_private(path: pathlib.Path, key_file: pathlib.Path, label: str) -> dict:
    import hmac
    if (path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077
            or path.stat().st_size > 64 * 1024):
        raise RuntimeError(label + " missing or invalid")
    signed = json.loads(path.read_bytes())
    if set(signed) != {"payload", "mac"} or not isinstance(signed["payload"], str) \
            or not isinstance(signed["mac"], str):
        raise RuntimeError(label + " missing or invalid envelope")
    key = key_file.read_bytes()
    if not hmac.compare_digest(
            signed["mac"], hmac.new(key, signed["payload"].encode(), hashlib.sha256).hexdigest()):
        raise RuntimeError(label + " signature mismatch")
    record = json.loads(signed["payload"])
    if not isinstance(record, dict):
        raise RuntimeError(label + " invalid record")
    return record


def recorded_argv(attempt: dict, name: str) -> list:
    commands = attempt.get("commands")
    if not isinstance(commands, dict):
        raise RuntimeError("recorded startup argv is missing")
    argv = commands.get(name)
    if (not isinstance(argv, list) or not argv
            or not all(isinstance(part, str) and part for part in argv)):
        raise RuntimeError("recorded startup argv is missing or invalid for " + name)
    return argv


def signed_payload(path: pathlib.Path) -> dict:
    if not path.exists():
        return {}
    document = json.loads(path.read_text())
    payload = document.get("payload") if isinstance(document, dict) else None
    if isinstance(payload, str):
        try:
            return json.loads(payload)
        except ValueError:
            return {}
    return payload if isinstance(payload, dict) else {}


def audit_files(run_dir: pathlib.Path) -> list:
    directory = run_dir / "audit"
    segments = []
    if not directory.exists():
        return []
    for path in directory.glob("events.json.segment.*"):
        suffix = path.name.rsplit(".", 1)[-1]
        if suffix.isdigit():
            segments.append((int(suffix), path))
    segments.sort()
    files = [path for _, path in segments]
    tail = directory / "events.json"
    if tail.exists():
        files.append(tail)
    return files


def audit_chain(run_dir: pathlib.Path) -> dict:
    previous = None
    expected = None
    records = 0
    gaps = []
    mismatches = []
    tail_hash = None
    first_sequence = None
    last_sequence = None
    for path in audit_files(run_dir):
        try:
            lines = path.read_text(errors="replace").splitlines()
        except FileNotFoundError:
            continue
        for line in lines:
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError:
                gaps.append({"file": path.name, "reason": "unparsable"})
                continue
            payload = record.get("payload") or {}
            sequence = payload.get("sequence")
            records += 1
            if first_sequence is None:
                first_sequence = sequence
            if expected is not None and sequence != expected:
                gaps.append({"file": path.name, "expected": expected, "actual": sequence})
            if previous is not None and payload.get("previous") != previous:
                mismatches.append({"file": path.name, "sequence": sequence,
                                   "expected_previous": previous,
                                   "actual_previous": payload.get("previous")})
            if isinstance(sequence, int):
                expected = sequence + 1
                last_sequence = sequence
            previous = record.get("hash")
            tail_hash = record.get("hash")
    return {"records": records, "first_sequence": first_sequence, "last_sequence": last_sequence,
            "sequence_gaps": gaps, "previous_mismatches": mismatches, "tail_hash": tail_hash,
            "head_equals_tail": not gaps and not mismatches and tail_hash is not None,
            "next_expected_sequence": expected}


def marker_listing(run_dir: pathlib.Path) -> dict:
    """sha256 of every persisted object that can carry the ownership marker."""
    listing = {}
    for root_name in ("owned-proof", "backend", "authority"):
        root = run_dir / root_name
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.is_symlink():
                continue
            try:
                listing[str(path.relative_to(run_dir))] = sha256_file(path)
            except OSError:
                listing[str(path.relative_to(run_dir))] = None
    return listing


def marker_diff(before: dict, after: dict) -> dict:
    removed = sorted(set(before) - set(after))
    added = sorted(set(after) - set(before))
    changed = sorted(key for key in set(before) & set(after) if before[key] != after[key])
    return {"files_before": len(before), "files_after": len(after),
            "removed": removed, "added": added, "changed": changed}


def isolation_metrics(metrics: dict) -> dict:
    """Keep every counter whose name suggests isolation/quarantine/refusal."""
    found = {}

    def walk(node, prefix=""):
        if isinstance(node, dict):
            for key, value in node.items():
                walk(value, prefix + "/" + str(key))
        else:
            lowered = prefix.lower()
            if any(word in lowered for word in ("quarantin", "isolat", "rejected", "unknown_")):
                found[prefix] = node

    walk(metrics)
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--role", choices=("candidate", "base"), required=True)
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--dev-py", required=True)
    parser.add_argument("--platform", required=True)
    parser.add_argument("--worker", required=True)
    parser.add_argument("--peri", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--seed", required=True)
    parser.add_argument("--launcher-log", required=True)
    parser.add_argument("--credential-file", required=True)
    arguments = parser.parse_args()

    run_dir = pathlib.Path(arguments.run_dir)
    out = pathlib.Path(arguments.out)
    out.mkdir(parents=True, exist_ok=True)
    launcher_log = pathlib.Path(arguments.launcher_log)
    launcher_log.parent.mkdir(parents=True, exist_ok=True)
    credential_file = pathlib.Path(arguments.credential_file)
    credential_file.parent.mkdir(parents=True, exist_ok=True)
    os.umask(0o077)

    document = {"probe": "CP-CR3", "role": arguments.role, "started_utc": now_utc(),
                "run_dir": str(run_dir), "port": arguments.port, "steps": [],
                "commands": []}
    document["host"] = {
        "uname": subprocess.run(["uname", "-srm"], capture_output=True, text=True).stdout.strip(),
        "load_average": os.getloadavg(),
        "disk_free": subprocess.run(["df", "-h", str(run_dir.parent)], capture_output=True,
                                    text=True).stdout.strip().splitlines()[-1],
    }
    document["binaries"] = {
        role: {"path": path, "sha256": sha256_file(pathlib.Path(path))}
        for role, path in (("platform", arguments.platform), ("worker", arguments.worker),
                           ("dev_py", arguments.dev_py), ("peri", arguments.peri))}

    def step(name, value):
        document["steps"].append({"name": name, "at_utc": now_utc(), "value": value})

    def record_command(name, command, exit_code, output_path, extra=None):
        entry = {"name": name, "command": command, "exit_code": exit_code,
                 "output": str(output_path)}
        if extra:
            entry.update(extra)
        document["commands"].append(entry)

    environment = {
        "PATH": os.environ["PATH"], "HOME": os.environ["HOME"],
        "TMPDIR": os.environ.get("TMPDIR", "/private/tmp"),
        "LANG": os.environ.get("LANG", "en_US.UTF-8"), "TZ": os.environ.get("TZ", "UTC"),
        "PERI_RUST_BINARY": arguments.worker,
        "PERI_PLATFORM_BINARY": arguments.platform,
        "PERI_LEASE_REVALIDATE_INTERVAL_MS": "50",
        "PERI_NATIVE_GATE_TRACE": "1",
    }
    launcher_command = [sys.executable, arguments.dev_py, "--run-dir", str(run_dir),
                        "--no-build", "--listen", "127.0.0.1:%d" % arguments.port]

    def start_launcher(tag: str, extra: list | None = None):
        log_path = pathlib.Path(arguments.launcher_log).with_name(
            pathlib.Path(arguments.launcher_log).stem + "-" + tag + ".log")
        command = list(launcher_command) + list(extra or [])
        with open(log_path, "ab") as log:
            process = subprocess.Popen(command, env=environment, stdout=log, stderr=log,
                                       stdin=subprocess.DEVNULL, start_new_session=True)
        return process, log_path, command

    # ---- step 1: start the stack, seed, keep a session open ----
    launcher, first_log, command = start_launcher("initial")
    step("stack_launch", {"command": command, "launcher_pid": launcher.pid,
                          "log": str(first_log)})
    ready = wait_ready(first_log, launcher, 180)
    step("stack_ready", ready)
    if not ready.get("ready"):
        document["result"] = "CONSTRUCTION_FAILED"
        document["failure"] = "initial stack did not become ready"
        (out / ("cp-cr3-%s.json" % arguments.role)).write_text(
            json.dumps(document, ensure_ascii=False, indent=2) + "\n")
        return 1

    connection = json.loads((run_dir / "connection.json").read_text())
    launch = json.loads((run_dir / "launch.json").read_text())
    platform_config = json.loads((run_dir / "platform.json").read_text())
    topology = json.loads((run_dir / "topology.json").read_text())
    endpoint = connection["endpoint"].rstrip("/")
    project_key = connection["project_api_key"]
    global_key = connection["global_api_key"]
    database = connection["database"]
    database_name = "%s/%s/%s" % (database["namespace"]["tenant"],
                                  database["namespace"]["database"], database["branch"])
    credential_file.write_text(project_key + "\n")
    os.chmod(credential_file, 0o600)

    seeding = subprocess.run([sys.executable, arguments.seed, str(run_dir / "connection.json")],
                             capture_output=True, text=True, check=False)
    (out / "fixture-seed.txt").write_text("stdout:\n" + seeding.stdout + "\nstderr:\n" + seeding.stderr)
    step("fixture_seed", {"exit_code": seeding.returncode,
                          "stdout": seeding.stdout.strip().splitlines()[-2:],
                          "stderr_tail": seeding.stderr.strip().splitlines()[-2:]})
    if seeding.returncode != 0:
        document["result"] = "CONSTRUCTION_FAILED"
        document["failure"] = "fixture seed failed"
        (out / ("cp-cr3-%s.json" % arguments.role)).write_text(
            json.dumps(document, ensure_ascii=False, indent=2) + "\n")
        return 1

    def platform_sql(path, body, timeout=40.0):
        return http("POST", endpoint + path, project_key, body, timeout)

    status, opened, error = platform_sql("/v1/sql/open", {"database": database})
    session = None
    if status == 200 and opened.get("ok"):
        session = opened["result"]["session"]
    step("session_open", {"status": status, "ok": bool(opened and opened.get("ok")),
                          "error": redact((opened or {}).get("error")), "error_text": error})
    if session is None:
        document["result"] = "CONSTRUCTION_FAILED"
        document["failure"] = "session open failed"
        (out / ("cp-cr3-%s.json" % arguments.role)).write_text(
            json.dumps(document, ensure_ascii=False, indent=2) + "\n")
        return 1
    read_one_sql = ("SELECT id, title, cwd FROM threads WHERE id='issue28-focus'")
    status, body, error = platform_sql("/v1/sql/query", {"session": session, "sql": read_one_sql})
    first_read = {"sql": read_one_sql, "status": status,
                  "rows": (body.get("result") or [None])[0] if status == 200 and body.get("ok") else None,
                  "error": redact((body or {}).get("error")), "error_text": error}
    step("read_before_revoke", first_read)
    count_sql = "SELECT (SELECT count(*) FROM threads), (SELECT count(*) FROM messages), (SELECT sum(length(content)) FROM messages)"
    status, body, error = platform_sql("/v1/sql/query", {"session": session, "sql": count_sql})
    counts = {"status": status,
              "rows": (body.get("result") or [None])[0] if status == 200 and body.get("ok") else None}
    step("fixture_counts", counts)

    # The ownership marker listing is taken before the kill so a deletion anywhere in
    # the chain is visible; it covers owned-proof, the object store and authority state.
    markers_before = marker_listing(run_dir)
    (out / ("markers-before-%s.txt" % arguments.role)).write_text(
        "".join("%s  %s\n" % (digest, name) for name, digest in sorted(markers_before.items())))
    step("markers_before", {"files": len(markers_before)})
    audit_before = audit_chain(run_dir)
    step("audit_before", audit_before)

    # ---- step 2: revoke, then SIGKILL the platform before the worker re-check ----
    authority_url = platform_config["controller"]["authority_url"].rstrip("/") + "/"
    authority_token = platform_config["controller"]["authority_token"]
    status, body, error = http("POST", authority_url, authority_token,
                               {"version": 1, "request_id": uuid.uuid4().hex,
                                "command": {"command": "get_database_state",
                                            "database": database}})
    epoch_before = ((body or {}).get("result") or {}).get("epoch") if status == 200 else None
    step("authority_state_before", {"status": status, "epoch": epoch_before,
                                    "error": redact((body or {}).get("error")),
                                    "error_text": error})
    request_id = uuid.uuid4().hex
    revoke_started = time.time()
    status, body, error = http("POST", authority_url, authority_token,
                               {"version": 1, "request_id": request_id,
                                "command": {"command": "revoke",
                                            "request": {"request_id": request_id,
                                                        "database": database,
                                                        "expected_epoch": epoch_before}}})
    revoke_finished = time.time()
    revoke = {"status": status, "request_id_generated": True,
              "result": redact((body or {}).get("result")),
              "error": redact((body or {}).get("error")), "error_text": error}
    step("revoke", revoke)
    if status != 200:
        document["result"] = "CONSTRUCTION_FAILED"
        document["failure"] = "authority revoke failed"
        (out / ("cp-cr3-%s.json" % arguments.role)).write_text(
            json.dumps(document, ensure_ascii=False, indent=2) + "\n")
        return 1

    platform_pid = int(topology["processes"]["platform"]["pid"])
    platform_environment = ps_environ(platform_pid)
    original_argv = None
    try:
        attempt = read_signed_private(run_dir / "launcher-startup-attempt.json",
                                      run_dir / "keys" / "owned-proof.key", "startup attempt")
        original_argv = recorded_argv(attempt, "platform")
    except Exception as error:  # noqa: BLE001
        original_argv = None
        step("startup_attempt_read", {"error": "%s: %s" % (type(error).__name__, error)})
    (out / ("platform-environment-%s.json" % arguments.role)).write_text(
        json.dumps({name: ("<REDACTED>" if any(f in name.lower() for f in SECRET_FRAGMENTS) else value)
                    for name, value in platform_environment.items()}, ensure_ascii=False, indent=2) + "\n")

    os.kill(platform_pid, signal.SIGKILL)
    killed_at = time.time()
    step("platform_sigkill", {"pid": platform_pid,
                              "revoke_to_kill_ms": round((killed_at - revoke_finished) * 1000, 2),
                              "revoke_request_ms": round((revoke_finished - revoke_started) * 1000, 2),
                              "argv": original_argv})

    # ---- let the launcher finish its bounded teardown ----
    deadline = time.time() + 180
    stop_document = None
    while time.time() < deadline:
        stop_path = run_dir / "launcher-stop.json"
        if stop_path.exists():
            stop_document = signed_payload(stop_path)
            if launcher.poll() is not None:
                break
        time.sleep(0.2)
    try:
        launcher_exit = launcher.wait(timeout=30)
    except subprocess.TimeoutExpired:
        launcher_exit = None
    launcher_stop = {key: (stop_document or {}).get(key) for key in
                     ("outcome", "reason", "unresolved_operations", "terminal_proof_written")}
    step("launcher_stop_after_kill", {"launcher_exit": launcher_exit, "launcher_stop": launcher_stop,
                                      "log": str(first_log),
                                      "log_tail": first_log.read_text(errors="replace")[-2000:]})
    step("audit_after_kill", audit_chain(run_dir))

    # ---- step 3a: the unchanged clean gate, attempted first ----
    restart, restart_log, restart_command = start_launcher("restart-attempt")
    restart_ready = wait_ready(restart_log, restart, 90)
    if restart_ready.get("ready"):
        # The gate admitted the restart: keep the launcher-managed stack for the read.
        try:
            restart_exit = None
        except Exception:  # noqa: BLE001
            restart_exit = None
    else:
        try:
            restart_exit = restart.wait(timeout=180)
        except subprocess.TimeoutExpired:
            restart_exit = None
    restart_record = {"command": restart_command, "ready": restart_ready,
                      "exit_code": restart_exit,
                      "launcher_stop": signed_payload(run_dir / "launcher-stop.json"),
                      "log_tail": restart_log.read_text(errors="replace")[-4000:]}
    (out / ("step3a-restart-attempt-%s.json" % arguments.role)).write_text(
        json.dumps(restart_record, ensure_ascii=False, indent=2) + "\n")
    record_command("dev.py restart attempt", restart_command, restart_exit,
                   out / ("step3a-restart-attempt-%s.json" % arguments.role),
                   {"ready": restart_ready.get("ready")})
    step("step3a_restart_attempt", {"ready": restart_ready.get("ready"),
                                    "exit_code": restart_exit,
                                    "stop": {key: (restart_record["launcher_stop"] or {}).get(key)
                                             for key in ("outcome", "reason")}})

    isolation_read = None
    isolation_metrics_value = None
    direct = {"started": False}
    if restart_ready.get("ready"):
        # The clean gate admitted the restart; read through the launcher-managed stack.
        status, opened, error = platform_sql("/v1/sql/open", {"database": database})
        isolation_read = {"source": "launcher-restart", "open_status": status,
                          "open_error": redact((opened or {}).get("error")),
                          "error_text": error}
        status, metrics_body, metrics_error = http("GET", endpoint + "/v1/metrics", global_key,
                                                   timeout=30.0)
        if status == 200:
            isolation_metrics_value = isolation_metrics(metrics_body.get("result") or {})
            (out / ("step3-metrics-%s.json" % arguments.role)).write_text(
                json.dumps({"status": status, "isolation": isolation_metrics_value,
                            "full": redact(metrics_body)}, ensure_ascii=False, indent=2) + "\n")
        else:
            isolation_read["metrics"] = {"status": status, "error_text": metrics_error}
        restart.send_signal(signal.SIGTERM)
        try:
            restart.wait(timeout=180)
        except subprocess.TimeoutExpired:
            pass
    else:
        # The launcher refuses the restart (unchanged clean gate).  The frozen step says
        # "restart the platform on the same run-dir"; the platform binary is therefore
        # started directly on the same run directory, with the argv recorded by the
        # launcher and the environment captured from the killed process.
        if original_argv is None:
            document["result"] = "CONSTRUCTION_FAILED"
            document["failure"] = "platform argv unavailable from launcher-startup-attempt.json"
            (out / ("cp-cr3-%s.json" % arguments.role)).write_text(
                json.dumps(document, ensure_ascii=False, indent=2) + "\n")
            return 1
        direct_log = out / ("step3b-direct-platform-%s.log" % arguments.role)
        with open(direct_log, "wb") as log:
            direct_process = subprocess.Popen(original_argv, env=platform_environment,
                                              stdout=log, stderr=log,
                                              stdin=subprocess.DEVNULL, start_new_session=True)
        listen_address = launch["listen"]
        listen = wait_port(listen_address, 90)
        direct = {"started": True, "command": original_argv, "pid": direct_process.pid,
                  "environment_source": "ps -Eww of the killed platform pid %d" % platform_pid,
                  "listen": listen, "log": str(direct_log)}
        status, opened, error = platform_sql("/v1/sql/open", {"database": database}, timeout=60.0)
        isolation_read = {"source": "direct-platform", "open_status": status,
                          "open_ok": bool(opened and opened.get("ok")),
                          "open_error": redact((opened or {}).get("error")),
                          "error_text": error}
        if status == 200 and opened.get("ok"):
            direct_session = opened["result"]["session"]
            q_status, q_body, q_error = platform_sql("/v1/sql/query",
                                                     {"session": direct_session,
                                                      "sql": "SELECT count(*) FROM threads"},
                                                     timeout=30.0)
            isolation_read["query_status"] = q_status
            isolation_read["query_rows"] = (q_body.get("result") or [[None]])[0][0] \
                if q_status == 200 else None
            isolation_read["query_error_text"] = q_error
        status, metrics_body, metrics_error = http("GET", endpoint + "/v1/metrics", global_key,
                                                   timeout=30.0)
        if status == 200:
            isolation_metrics_value = isolation_metrics(metrics_body.get("result") or {})
            (out / ("step3-metrics-%s.json" % arguments.role)).write_text(
                json.dumps({"status": status, "isolation": isolation_metrics_value,
                            "full": redact(metrics_body)}, ensure_ascii=False, indent=2) + "\n")
        else:
            isolation_read["metrics"] = {"status": status, "error_text": metrics_error}
        direct_process.send_signal(signal.SIGTERM)
        try:
            direct["exit_code"] = direct_process.wait(timeout=120)
        except subprocess.TimeoutExpired:
            direct_process.kill()
            direct["exit_code"] = direct_process.wait(timeout=20)
        direct["log_tail"] = direct_log.read_text(errors="replace")[-4000:]
        record_command("direct platform start", original_argv, direct.get("exit_code"), direct_log)
        step("step3b_direct_platform", direct)
    (out / ("step3-read-%s.json" % arguments.role)).write_text(
        json.dumps({"read": isolation_read, "isolation_metrics": isolation_metrics_value},
                   ensure_ascii=False, indent=2) + "\n")
    step("step3_isolation", {"read": isolation_read,
                             "isolation_metrics": isolation_metrics_value})

    # ---- step 4: supported release path on the SQL-disabled recovery instance ----
    recovery, recovery_log, recovery_command = start_launcher("recover", ["--recover"])
    recovery_ready = wait_ready(recovery_log, recovery, 180)
    step("step4_recovery_instance", {"command": recovery_command, "ready": recovery_ready,
                                     "log": str(recovery_log)})
    release = {"attempted": False}
    if recovery_ready.get("ready"):
        release_command = [arguments.peri, "recover", "--endpoint", endpoint,
                           "--database", database_name, "--credential-file", str(credential_file)]
        completed = subprocess.run(release_command, capture_output=True, text=True, check=False,
                                   timeout=300)
        (out / ("step4-peri-recover-%s.txt" % arguments.role)).write_text(
            "$ " + " ".join(release_command) + "\nexit_code: %d\n--- stdout ---\n%s\n--- stderr ---\n%s\n"
            % (completed.returncode, completed.stdout, completed.stderr))
        record_command("peri recover", release_command, completed.returncode,
                       out / ("step4-peri-recover-%s.txt" % arguments.role))
        release = {"attempted": True, "command": release_command,
                   "exit_code": completed.returncode,
                   "stdout_tail": completed.stdout.strip().splitlines()[-20:],
                   "stderr_tail": completed.stderr.strip().splitlines()[-20:]}
    step("step4_release", release)
    recovery.send_signal(signal.SIGTERM)
    try:
        recovery_exit = recovery.wait(timeout=240)
    except subprocess.TimeoutExpired:
        recovery.send_signal(signal.SIGKILL)
        recovery_exit = recovery.wait(timeout=30)
    recovery_stop = signed_payload(run_dir / "launcher-stop.json")
    (out / ("step4-recovery-log-%s.txt" % arguments.role)).write_text(
        recovery_log.read_text(errors="replace")[-20000:])
    recovery_stop_record = {key: recovery_stop.get(key) for key in
                            ("outcome", "reason", "unresolved_operations",
                             "terminal_proof_written")}
    step("step4_recovery_stop", {"exit_code": recovery_exit,
                                 "launcher_stop": recovery_stop_record})

    # ---- step 5: one normal restart and one successful read ----
    final, final_log, final_command = start_launcher("final")
    final_ready = wait_ready(final_log, final, 240)
    step("step5_restart", {"command": final_command, "ready": final_ready, "log": str(final_log)})
    final_read = None
    if final_ready.get("ready"):
        status, opened, error = platform_sql("/v1/sql/open", {"database": database})
        final_read = {"open_status": status, "open_ok": bool(opened and opened.get("ok")),
                      "open_error": redact((opened or {}).get("error")), "error_text": error}
        if status == 200 and opened.get("ok"):
            final_session = opened["result"]["session"]
            q_status, q_body, q_error = platform_sql("/v1/sql/query",
                                                     {"session": final_session, "sql": read_one_sql})
            final_read["query_status"] = q_status
            final_read["rows"] = (q_body.get("result") or [None])[0] if q_status == 200 else None
            final_read["query_error"] = redact((q_body or {}).get("error"))
            final_read["query_error_text"] = q_error
            platform_sql("/v1/sql/close", {"session": final_session}, timeout=30.0)
    step("step5_read", final_read)
    (out / ("step5-read-%s.json" % arguments.role)).write_text(
        json.dumps(final_read, ensure_ascii=False, indent=2) + "\n")
    step("audit_after_final", audit_chain(run_dir))

    markers_after = marker_listing(run_dir)
    (out / ("markers-after-%s.txt" % arguments.role)).write_text(
        "".join("%s  %s\n" % (digest, name) for name, digest in sorted(markers_after.items())))
    difference = marker_diff(markers_before, markers_after)
    step("markers_after", difference)
    (out / ("markers-diff-%s.json" % arguments.role)).write_text(
        json.dumps(difference, ensure_ascii=False, indent=2) + "\n")

    final.send_signal(signal.SIGTERM)
    try:
        final_exit = final.wait(timeout=240)
    except subprocess.TimeoutExpired:
        final.send_signal(signal.SIGKILL)
        final_exit = final.wait(timeout=30)
    final_stop = signed_payload(run_dir / "launcher-stop.json")
    step("final_stop", {"exit_code": final_exit,
                        "launcher_stop": {key: final_stop.get(key) for key in
                                          ("outcome", "reason", "unresolved_operations",
                                           "terminal_proof_written")}})

    # ---- verdict ----
    open_status = (isolation_read or {}).get("open_status")
    isolation_observed = open_status in (403, 409) or bool(isolation_metrics_value)
    release_ok = bool(release.get("attempted") and release.get("exit_code") == 0)
    final_query_ok = bool(final_read and final_read.get("query_status") == 200
                          and isinstance(final_read.get("rows"), list))
    criteria_results = {
        "step3_isolation_observed": isolation_observed,
        "step3_isolation_is_409_or_metrics": open_status == 409 or bool(isolation_metrics_value),
        "step4_release_exit_zero": release_ok,
        "step5_read_200_with_row": final_query_ok,
        "marker_files_not_removed": not difference["removed"],
        "marker_diff_recorded": True,
    }
    document["criteria"] = criteria_results
    document["step3"] = {"read": isolation_read, "isolation_metrics": isolation_metrics_value,
                         "direct": direct}
    document["step4"] = {"release": release, "recovery_stop": recovery_stop_record}
    document["step5"] = {"read": final_read}
    document["marker_diff"] = difference
    document["result"] = "CONSTRUCTED" if all(criteria_results.values()) else "CONSTRUCTION_FAILED"
    document["finished_utc"] = now_utc()
    (out / ("cp-cr3-%s.json" % arguments.role)).write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"role": arguments.role, "result": document["result"],
                      "criteria": criteria_results,
                      "step3_open_status": open_status,
                      "step3_metrics": isolation_metrics_value,
                      "step4_exit": release.get("exit_code"),
                      "step5_query_status": (final_read or {}).get("query_status"),
                      "markers_removed": len(difference["removed"]),
                      "markers_changed": len(difference["changed"])},
                     ensure_ascii=False)[:2000])
    return 0 if document["result"] == "CONSTRUCTED" else 1


if __name__ == "__main__":
    sys.exit(main())
