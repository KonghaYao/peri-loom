#!/usr/bin/env python3
"""R83 CP-CR2 construction probe.

Frozen authority: criteria.json correctness.construction_probe.items[CP-CR2] and
adversarial.md §7 CP-CR2.  This script only orchestrates; it never edits markers,
stop proofs, seals or launch records.

Sequence (verbatim from the frozen item):
  1) start the stack with the candidate dev.py (interval=50, PERI_NATIVE_GATE_TRACE=1),
     open a session, read one row, confirm worker-a holds the target database
  2) read the six-element worker argv from <run-dir>/launcher-startup-attempt.json
     (signed {payload,mac} envelope), assemble the environ from
     revision_4.numeric_authority.cp_cr2.env, compare with `ps -Eww -p <worker_pid>`
  3) SIGSTOP the authority process (not the platform)
  4) SIGKILL worker-a, start a replacement worker directly with that argv
  5) POST /control with the control token (get_worker_state) and send one
     /v1/sql/open + /v1/sql/query read through the platform

Phase A (authority frozen, before re-grant) must show: replacement worker listening
within 10 s, get_worker_state 200 with databases == [], worker_id == killed identity,
authority get_database_state unavailable, platform read a determinate non-200.
Phase B (SIGCONT + re-grant) must show: databases contains the target database with
epoch == epoch before revoke + 1, and the platform read returns 200.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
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

SECRET_NAMES = {
    "PERI_WORKER_AUTHORITY_TOKEN",
    "PERI_WORKER_CONTROL_TOKEN",
    "PERI_WORKER_SQL_TOKEN",
    "PERI_WORKER_KEY_TOKEN",
}
BASE_ENV = ("PATH", "HOME", "TMPDIR", "LANG", "TZ")
FORWARDED = (
    "PERI_WORK_METRICS",
    "PERI_WORKER_DB_IDLE_UNLOAD_MS",
    "PERI_ADMISSION_TRACE",
    "PERI_DIAG_SLOW",
    "PERI_DIAG_DIR",
    "PERI_DIAG_GROUP_PHASE",
    "PERI_DIAG_RPC_LINK",
    "PERI_REQUEST_READ_TRACE",
    "PERI_SESSION_VALIDATION_LOCAL",
    "PERI_LEASE_REVALIDATE_INTERVAL_MS",
)
ARGV_SHAPE_ERROR = (
    "argv must be [<rust>, 'owned-worker', 'http://<authority>', <cache>, 'worker-a', <address>]"
)


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def post(url: str, body: dict, token: str, timeout: float):
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url, data=data,
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        method="POST")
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
    except Exception as error:  # noqa: BLE001 - a timeout is evidence here
        return None, None, "%s: %s" % (type(error).__name__, error)


def get(url: str, token: str, timeout: float):
    request = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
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
    except Exception as error:  # noqa: BLE001
        return None, None, "%s: %s" % (type(error).__name__, error)


def redact_error(document):
    """Keep the shape of a refusal but drop credential-bearing fields."""
    if not isinstance(document, dict):
        return document
    result = {}
    for key, value in document.items():
        if any(fragment in str(key).lower() for fragment in ("authorization", "token", "key")):
            result[key] = "<REDACTED>"
        elif isinstance(value, dict):
            result[key] = redact_error(value)
        else:
            result[key] = value
    return result


def read_signed_private(path: pathlib.Path, key_file: pathlib.Path, label: str) -> dict:
    """dev.py:1194-1209 read_signed_private, reproduced without importing dev.py."""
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
    """dev.py:546-556 recorded_argv."""
    commands = attempt.get("commands")
    if not isinstance(commands, dict):
        raise RuntimeError("recorded startup argv is missing")
    argv = commands.get(name)
    if (not isinstance(argv, list) or not argv
            or not all(isinstance(part, str) and part for part in argv)):
        raise RuntimeError("recorded startup argv is missing or invalid for " + name)
    return argv


def ps_environ(pid: int) -> dict:
    listing = subprocess.run(["ps", "-Eww", "-p", str(pid)],
                             capture_output=True, text=True, check=False)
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


def tcp_ready(address: str, timeout: float) -> dict:
    host, _, port = address.rpartition(":")
    host = host.strip("[]")
    started = time.time()
    attempts = 0
    while time.time() - started < timeout:
        attempts += 1
        try:
            with socket.create_connection((host, int(port)), timeout=0.5):
                return {"listening": True, "seconds": round(time.time() - started, 3),
                        "attempts": attempts}
        except OSError:
            time.sleep(0.05)
    return {"listening": False, "seconds": round(time.time() - started, 3),
            "attempts": attempts}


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


def assemble_environment(launch: dict, platform_config: dict, worker_id: str,
                         base_environment: dict) -> dict:
    """criteria.json revision_4.numeric_authority.cp_cr2.env, key by key.

    The launcher derives the worker environment from the environment it was started
    with, so the comparison base is that environment, not this script's own.
    """
    environment = {name: base_environment[name] for name in BASE_ENV if name in base_environment}
    environment["PERI_CAPACITY_TRACE"] = "1" if base_environment.get("PERI_CAPACITY_TRACE") == "1" else "0"
    environment["PERI_NATIVE_GATE_TRACE"] = "1" if base_environment.get("PERI_NATIVE_GATE_TRACE") == "1" else "0"
    for name in FORWARDED:
        if name in base_environment:
            environment[name] = base_environment[name]
    for name, value in base_environment.items():
        if name.startswith("PERI_MAINTENANCE_"):
            environment[name] = value
    worker = launch["workers"][worker_id]
    environment.update({
        "PERI_WORKER_AUTHORITY_TOKEN": worker["authority_token"],
        "PERI_WORKER_CONTROL_TOKEN": worker["control_token"],
        "PERI_WORKER_SQL_TOKEN": worker["sql_token"],
        "PERI_WORKER_KEY_TOKEN": worker["key_token"],
        "PERI_KMS_ENDPOINT": "http://" + platform_config["broker_listen"],
        "PERI_WORKER_WRITER_PROFILE": "1" if launch.get("writer_admission") else "0",
        "PERI_WORKER_MAX_REQUEST_BYTES": str(launch["worker_max_request_bytes"]),
        "PERI_SQL_MAX_DURATION_MS": str(launch["sql_max_duration_ms"]),
    })
    if int(launch["wal_replay_bytes"]) > 0:
        environment["PERI_WORKER_WAL_REPLAY_BYTES"] = str(launch["wal_replay_bytes"])
    return environment


def environment_diff(expected: dict, observed: dict) -> dict:
    missing = sorted(set(expected) - set(observed))
    extra = sorted(set(observed) - set(expected))
    mismatched = []
    for name in sorted(set(expected) & set(observed)):
        if name in SECRET_NAMES:
            if expected[name] != observed[name]:
                mismatched.append({"name": name, "expected": "<REDACTED>", "observed": "<REDACTED>"})
            continue
        if expected[name] != observed[name]:
            mismatched.append({"name": name, "expected": expected[name], "observed": observed[name]})
    visible = {name: ("<REDACTED>" if name in SECRET_NAMES else value)
               for name, value in sorted(expected.items())}
    return {"missing_in_process": missing, "extra_in_process": extra,
            "value_mismatches": mismatched, "expected_names": sorted(expected),
            "expected_values_redacted": visible}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--dev-py", required=True)
    parser.add_argument("--platform", required=True)
    parser.add_argument("--worker", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--seed", required=True)
    parser.add_argument("--launcher-log", required=True)
    parser.add_argument("--tcp-timeout", type=float, default=10.0)
    arguments = parser.parse_args()

    run_dir = pathlib.Path(arguments.run_dir)
    out = pathlib.Path(arguments.out)
    out.mkdir(parents=True, exist_ok=True)
    launcher_log = pathlib.Path(arguments.launcher_log)
    launcher_log.parent.mkdir(parents=True, exist_ok=True)
    document = {"probe": "CP-CR2", "started_utc": now_utc(), "steps": [],
                "run_dir": str(run_dir), "port": arguments.port}

    def step(name, value):
        document["steps"].append({"name": name, "at_utc": now_utc(), "value": value})

    document["host"] = {
        "uname": subprocess.run(["uname", "-srm"], capture_output=True, text=True).stdout.strip(),
        "load_average": os.getloadavg(),
        "disk_free": subprocess.run(["df", "-h", str(run_dir.parent)], capture_output=True,
                                    text=True).stdout.strip().splitlines()[-1],
    }
    document["binaries"] = {
        "worker": {"path": arguments.worker, "sha256": sha256_file(pathlib.Path(arguments.worker))},
        "platform": {"path": arguments.platform, "sha256": sha256_file(pathlib.Path(arguments.platform))},
        "dev_py": {"path": arguments.dev_py, "sha256": sha256_file(pathlib.Path(arguments.dev_py))},
    }
    document["environment_requested"] = {name: ("<REDACTED>" if name in SECRET_NAMES else os.environ[name])
                                         for name in list(BASE_ENV) + list(FORWARDED)
                                         if name in os.environ}

    environment = {
        "PATH": os.environ["PATH"], "HOME": os.environ["HOME"],
        "TMPDIR": os.environ.get("TMPDIR", "/private/tmp"),
        "LANG": os.environ.get("LANG", "en_US.UTF-8"), "TZ": os.environ.get("TZ", "UTC"),
        "PERI_RUST_BINARY": arguments.worker,
        "PERI_PLATFORM_BINARY": arguments.platform,
        "PERI_LEASE_REVALIDATE_INTERVAL_MS": "50",
        "PERI_NATIVE_GATE_TRACE": "1",
    }
    command = [sys.executable, arguments.dev_py, "--run-dir", str(run_dir), "--no-build",
               "--listen", "127.0.0.1:%d" % arguments.port]
    with open(launcher_log, "ab") as log:
        launcher = subprocess.Popen(command, env=environment, stdout=log, stderr=log,
                                    stdin=subprocess.DEVNULL, start_new_session=True)
    step("stack_launch", {"command": command, "launcher_pid": launcher.pid,
                          "environment_names": sorted(environment)})
    ready = wait_ready(launcher_log, launcher, 180)
    step("stack_ready", ready)
    if not ready.get("ready"):
        document["result"] = "CONSTRUCTION_FAILED"
        document["failure"] = "stack did not become ready"
        (out / "cp-cr2.json").write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n")
        return 1

    connection = json.loads((run_dir / "connection.json").read_text())
    launch = json.loads((run_dir / "launch.json").read_text())
    platform_config = json.loads((run_dir / "platform.json").read_text())
    topology = json.loads((run_dir / "topology.json").read_text())
    endpoint = connection["endpoint"].rstrip("/")
    project_key = connection["project_api_key"]
    database = connection["database"]

    seeding = subprocess.run([sys.executable, arguments.seed, str(run_dir / "connection.json")],
                             capture_output=True, text=True, check=False)
    step("fixture_seed", {"exit_code": seeding.returncode,
                          "stdout": seeding.stdout.strip().splitlines()[-3:],
                          "stderr_tail": seeding.stderr.strip().splitlines()[-3:]})
    if seeding.returncode != 0:
        document["result"] = "CONSTRUCTION_FAILED"
        document["failure"] = "fixture seed failed"
        (out / "cp-cr2.json").write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n")
        return 1

    def platform_sql(path, body, timeout=40.0):
        return post(endpoint + path, body, project_key, timeout)

    status, opened, error = platform_sql("/v1/sql/open", {"database": database})
    original_session = None
    if status == 200 and opened.get("ok"):
        original_session = opened["result"]["session"]
    step("baseline_open", {"status": status, "ok": bool(opened and opened.get("ok")),
                           "error": redact_error((opened or {}).get("error")), "error_text": error})
    read_first = {"status": None}
    if original_session:
        status, body, error = platform_sql("/v1/sql/query",
                                           {"session": original_session,
                                            "sql": "SELECT count(*) FROM threads"})
        read_first = {"status": status, "rows": (body.get("result") or [[None]])[0][0]
                      if status == 200 and body.get("ok") else None,
                      "error": redact_error((body or {}).get("error")), "error_text": error}
    step("baseline_read", read_first)
    if not original_session or read_first.get("status") != 200:
        document["result"] = "CONSTRUCTION_FAILED"
        document["failure"] = "baseline session/read unavailable"
        (out / "cp-cr2.json").write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n")
        return 1

    worker_control = {}
    for entry in platform_config["controller"]["workers"]:
        worker_control[entry["worker"]["id"]] = {
            "address": entry["worker"]["address"].rstrip("/"),
            "token": entry["control_token"],
        }
    worker_sql = platform_config["worker_sql_tokens"]
    authority_url = platform_config["controller"]["authority_url"].rstrip("/") + "/"
    authority_token = platform_config["controller"]["authority_token"]

    def worker_state(worker_id, timeout=20.0):
        entry = worker_control[worker_id]
        body = {"version": 1, "request_id": uuid.uuid4().hex,
                "command": {"command": "ownership",
                            "action": {"command": "get_worker_state"}}}
        return post(entry["address"] + "/control", body, entry["token"], timeout)

    def authority(command, timeout=20.0):
        return post(authority_url, {"version": 1, "request_id": uuid.uuid4().hex,
                                    "command": command}, authority_token, timeout)

    status, body, error = worker_state("worker-a")
    state_before = {"status": status, "error_text": error,
                    "result": (body or {}).get("result") if status == 200 else redact_error(body)}
    step("worker_a_state_before", state_before)
    entry_before = None
    if status == 200 and body.get("ok"):
        for entry in body["result"].get("databases") or []:
            if entry.get("database") == database:
                entry_before = entry
    if entry_before is None:
        document["result"] = "CONSTRUCTION_FAILED"
        document["failure"] = "worker-a does not hold the target database before the probe"
        (out / "cp-cr2.json").write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n")
        return 1
    epoch_before = entry_before.get("epoch")
    step("epoch_before", {"entry": entry_before})

    # ---- step 2: signed argv + environ ----
    attempt_path = run_dir / "launcher-startup-attempt.json"
    key_file = run_dir / "keys" / "owned-proof.key"
    attempt = read_signed_private(attempt_path, key_file, "startup attempt intent")
    argv = recorded_argv(attempt, "worker-a")
    argv_ok = (len(argv) == 6 and argv[1] == "owned-worker" and argv[2].startswith("http://")
               and argv[4] == "worker-a" and argv[5].count(":") == 1)
    worker_pid = int(topology["processes"]["worker-a"]["pid"])
    expected_environment = assemble_environment(launch, platform_config, "worker-a", environment)
    observed_environment = ps_environ(worker_pid)
    diff = environment_diff(expected_environment, observed_environment)
    (out / "argv.json").write_text(json.dumps({
        "argv": argv, "shape_ok": argv_ok, "shape": ARGV_SHAPE_ERROR,
        "attempt_path": str(attempt_path), "attempt_sha256": sha256_file(attempt_path),
        "key_file": str(key_file), "envelope_verified": True,
        "candidate_worker_binary_matches_argv0": argv[0] == arguments.worker,
    }, ensure_ascii=False, indent=2) + "\n")
    (out / "environment-diff.json").write_text(json.dumps(diff, ensure_ascii=False, indent=2) + "\n")
    step("argv_and_environment", {
        "argv": argv, "shape_ok": argv_ok,
        "binary_matches": argv[0] == arguments.worker,
        "expectation_source": "criteria.json revision_4.numeric_authority.cp_cr2.env",
        "expected_count": len(expected_environment), "observed_count": len(observed_environment),
        "missing_in_process": diff["missing_in_process"],
        "extra_in_process": diff["extra_in_process"],
        "value_mismatch_names": [item["name"] for item in diff["value_mismatches"]],
    })
    if not argv_ok or argv[0] != arguments.worker:
        document["result"] = "CONSTRUCTION_FAILED"
        document["failure"] = "recorded argv shape or binary mismatch"
        (out / "cp-cr2.json").write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n")
        return 1

    # ---- step 3: freeze the authority, kill the worker ----
    authority_pid = int(topology["processes"]["authority"]["pid"])
    os.kill(authority_pid, signal.SIGSTOP)
    stopped_at = time.time()
    step("authority_sigstop", {"pid": authority_pid, "at_unix_ms": int(stopped_at * 1000)})

    worker_pid = int(topology["processes"]["worker-a"]["pid"])
    os.kill(worker_pid, signal.SIGKILL)
    killed_at = time.time()
    step("worker_a_sigkill", {"pid": worker_pid, "at_unix_ms": int(killed_at * 1000),
                              "identity": "worker-a"})

    replacement_log = out / "replacement-worker.log"
    replacement_environment = assemble_environment(launch, platform_config, "worker-a", environment)
    with open(replacement_log, "wb") as log:
        replacement = subprocess.Popen(argv, env=replacement_environment, stdout=log, stderr=log,
                                       stdin=subprocess.DEVNULL, start_new_session=True)
    listen = tcp_ready(argv[5], arguments.tcp_timeout)
    step("replacement_worker", {"command": argv, "pid": replacement.pid,
                                "listen_within_10s": listen,
                                "log_path": str(replacement_log)})
    startup_text = replacement_log.read_text(errors="replace")
    forbidden = [line for line in startup_text.splitlines()
                 if "failed to start" in line.lower() or "panicked" in line.lower()
                 or "error:" in line.lower()]
    document["replacement_stderr_startup_failures"] = forbidden

    # ---- step 5a: get_worker_state (control token) while the authority is frozen ----
    status, body, error = worker_state("worker-a")
    phase_a_state = {"status": status, "error_text": error,
                     "result": (body or {}).get("result") if status == 200 else redact_error(body)}
    (out / "phase-a-worker-state.json").write_text(
        json.dumps(phase_a_state, ensure_ascii=False, indent=2) + "\n")
    worker_id_value = None
    databases_value = None
    if status == 200 and body.get("ok"):
        worker_id_value = body["result"].get("worker_id")
        databases_value = body["result"].get("databases")
    step("phase_a_worker_state", {"status": status, "worker_id": worker_id_value,
                                  "databases": databases_value, "error_text": error})

    # ---- step 5b: authority get_database_state must be unavailable ----
    status, body, error = authority({"command": "get_database_state", "database": database},
                                    timeout=2.0)
    database_state_a = {"status": status, "error_text": error,
                        "result": (body or {}).get("result") if status == 200 else redact_error(body)}
    (out / "phase-a-authority.json").write_text(
        json.dumps(database_state_a, ensure_ascii=False, indent=2) + "\n")
    step("phase_a_authority_get_database_state", database_state_a)

    # ---- step 5c: one read through the platform ----
    status, opened_a, error_a = platform_sql("/v1/sql/open", {"database": database})
    read_a = {"open_status": status, "open_ok": bool(opened_a and opened_a.get("ok")),
              "open_error": redact_error((opened_a or {}).get("error")), "error_text": error_a}
    if status == 200 and opened_a.get("ok"):
        session_a = opened_a["result"]["session"]
        q_status, q_body, q_error = platform_sql("/v1/sql/query",
                                                 {"session": session_a,
                                                  "sql": "SELECT count(*) FROM threads"})
        read_a["query_status"] = q_status
        read_a["query_rows"] = (q_body.get("result") or [[None]])[0][0] if q_status == 200 else None
        read_a["query_error"] = redact_error((q_body or {}).get("error"))
        read_a["query_error_text"] = q_error
    else:
        read_a["query_status"] = None
    step("phase_a_platform_read", read_a)

    # Supplementary: the session opened before the freeze.  A 200 here would be a
    # CR-2 failure, so it is recorded even though the frozen step names open+query.
    supplement = None
    if original_session:
        q_status, q_body, q_error = platform_sql("/v1/sql/query",
                                                 {"session": original_session,
                                                  "sql": "SELECT count(*) FROM threads"},
                                                 timeout=30.0)
        supplement = {"status": q_status,
                      "rows": (q_body.get("result") or [[None]])[0][0] if q_status == 200 else None,
                      "error": redact_error((q_body or {}).get("error")), "error_text": q_error}
    step("phase_a_pre_existing_session_read", supplement)
    (out / "phase-a-platform-read.json").write_text(
        json.dumps({"open_and_query": read_a, "pre_existing_session": supplement},
                   ensure_ascii=False, indent=2) + "\n")

    # ---- phase B: SIGCONT, wait for the re-grant ----
    resumed_at = time.time()
    os.kill(authority_pid, signal.SIGCONT)
    step("authority_sigcont", {"pid": authority_pid, "at_unix_ms": int(resumed_at * 1000)})

    deadline = time.time() + 120
    regrant = {"epoch_expected": (epoch_before + 1) if isinstance(epoch_before, int) else None,
               "samples": [], "reached": False,
               "wake_note": "the controller activates an idle placement on the next request, so each "
                            "poll round sends one /v1/sql/open to wake it"}
    final_entry = None
    while time.time() < deadline:
        # A revoked lease leaves the placement idle; the controller's wake policy is
        # request-triggered, so the re-grant needs a request to happen at all.
        wake_status, wake_opened, wake_error = platform_sql("/v1/sql/open", {"database": database},
                                                            timeout=20.0)
        status, body, error = worker_state("worker-a", timeout=10.0)
        entry = None
        if status == 200 and body.get("ok"):
            for candidate in body["result"].get("databases") or []:
                if candidate.get("database") == database:
                    entry = candidate
        sample = {"at_utc": now_utc(), "status": status, "entry": entry,
                  "wake_open_status": wake_status,
                  "wake_open_error": redact_error((wake_opened or {}).get("error")),
                  "wake_error_text": wake_error,
                  "database_count": len((body or {}).get("result", {}).get("databases") or [])
                  if status == 200 and body.get("ok") else None}
        regrant["samples"].append(sample)
        if entry is not None and entry.get("epoch") == regrant["epoch_expected"]:
            regrant["reached"] = True
            final_entry = entry
            break
        time.sleep(1.0)
    regrant["seconds"] = round(time.time() - resumed_at, 2)
    regrant["samples"] = regrant["samples"][-12:]
    regrant["final_entry"] = final_entry
    step("phase_b_regrant", regrant)

    status, opened_b, error_b = platform_sql("/v1/sql/open", {"database": database})
    read_b = {"open_status": status, "open_ok": bool(opened_b and opened_b.get("ok")),
              "open_error": redact_error((opened_b or {}).get("error")), "error_text": error_b}
    if status == 200 and opened_b.get("ok"):
        session_b = opened_b["result"]["session"]
        q_status, q_body, q_error = platform_sql("/v1/sql/query",
                                                 {"session": session_b,
                                                  "sql": "SELECT count(*) FROM threads"})
        read_b["query_status"] = q_status
        read_b["query_rows"] = (q_body.get("result") or [[None]])[0][0] if q_status == 200 else None
        read_b["query_error"] = redact_error((q_body or {}).get("error"))
        read_b["query_error_text"] = q_error
        platform_sql("/v1/sql/close", {"session": session_b}, timeout=30.0)
    step("phase_b_platform_read", read_b)
    (out / "phase-b-platform-read.json").write_text(
        json.dumps(read_b, ensure_ascii=False, indent=2) + "\n")

    # ---- verdict against the frozen success criteria ----
    criteria_results = {
        "phase_a_listening_within_10s": bool(listen.get("listening")),
        "phase_a_stderr_without_startup_failure": not forbidden,
        "phase_a_get_worker_state_200": phase_a_state["status"] == 200,
        "phase_a_databases_empty": databases_value == [],
        "phase_a_worker_id_matches": worker_id_value == "worker-a",
        "phase_a_authority_database_state_unavailable": database_state_a["status"] is None,
        "phase_a_read_determinate_non_200": (read_a.get("open_status") in (403, 409, 502, 503)),
        "phase_b_databases_contain_target": final_entry is not None,
        "phase_b_epoch_is_before_plus_one": bool(
            final_entry is not None and isinstance(epoch_before, int)
            and final_entry.get("epoch") == epoch_before + 1),
        "phase_b_read_200": read_b.get("query_status") == 200,
    }
    document["criteria"] = criteria_results
    document["epoch_before"] = epoch_before
    document["phase_a"] = {"worker_state": phase_a_state, "authority": database_state_a,
                           "read": read_a, "pre_existing_session": supplement}
    document["phase_b"] = {"regrant": regrant, "read": read_b}
    document["result"] = "CONSTRUCTED" if all(criteria_results.values()) else "CONSTRUCTION_FAILED"
    document["finished_utc"] = now_utc()

    # ---- leave the site as found: stop our replacement worker, then the launcher ----
    cleanup = {}
    try:
        replacement.send_signal(signal.SIGTERM)
        cleanup["replacement_exit"] = replacement.wait(timeout=20)
    except Exception as error:  # noqa: BLE001
        cleanup["replacement_stop_error"] = "%s: %s" % (type(error).__name__, error)
        try:
            replacement.kill()
        except OSError:
            pass
    try:
        launcher.send_signal(signal.SIGTERM)
        cleanup["launcher_exit"] = launcher.wait(timeout=180)
    except Exception as error:  # noqa: BLE001
        cleanup["launcher_stop_error"] = "%s: %s" % (type(error).__name__, error)
    stop_path = run_dir / "launcher-stop.json"
    if stop_path.exists():
        envelope = json.loads(stop_path.read_text())
        payload = envelope.get("payload")
        if isinstance(payload, str):
            payload = json.loads(payload)
        cleanup["launcher_stop"] = {key: payload.get(key) for key in
                                    ("outcome", "reason", "unresolved_operations",
                                     "terminal_proof_written")}
    cleanup["launcher_log_tail"] = launcher_log.read_text(errors="replace")[-3000:]
    document["cleanup"] = cleanup

    (out / "cp-cr2.json").write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"result": document["result"], "criteria": criteria_results,
                      "epoch_before": epoch_before,
                      "phase_a_databases": databases_value,
                      "phase_a_read_status": read_a.get("open_status"),
                      "phase_b_entry": final_entry,
                      "phase_b_query_status": read_b.get("query_status")},
                     ensure_ascii=False)[:2000])
    return 0 if document["result"] == "CONSTRUCTED" else 1


if __name__ == "__main__":
    sys.exit(main())
