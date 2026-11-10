#!/usr/bin/env python3
"""Independent verifier driver for P0 local recovery (g2b).

Reads connection.json only in-process to authenticate SQL against the local
stack; it never prints, logs or copies the credential. All artifacts land in
/private/tmp/peri-g2b-evidence/<volume>/.
"""

import argparse
import hashlib
import importlib.util
import json
import os
import pathlib
import queue
import shutil
import signal
import subprocess
import sys
import threading
import time

REPO = pathlib.Path("/Users/kk/code/peri-loom")
SOURCE = REPO / "prototypes/v1/platform/dev.py"
RUST = pathlib.Path("/private/tmp/peri-g2b-bin/peri-loom-v1")
GO = pathlib.Path("/private/tmp/peri-g2b-bin/peri-platform")
EVIDENCE_ROOT = pathlib.Path("/private/tmp/peri-g2b-evidence")

SPEC = importlib.util.spec_from_file_location("peri_recovery_dev", SOURCE)
dev = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = dev
SPEC.loader.exec_module(dev)

DDL = "CREATE TABLE IF NOT EXISTS recovery_probe (id INTEGER PRIMARY KEY, body TEXT)"
ROWS = ((1, "ack-before-crash"), (2, "second-row"))
SEAL_KEY = "authority-control/single-authority-seal"


class Failure(RuntimeError):
    pass


def require(condition, message):
    if not condition:
        raise Failure(message)


def sha256_bytes(payload):
    return hashlib.sha256(payload).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with pathlib.Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def tree_hashes(root, relative_paths):
    return {name: sha256_file(pathlib.Path(root) / name) for name in relative_paths}


def environment():
    env = {name: os.environ[name] for name in ("PATH", "HOME", "TMPDIR", "LANG", "TZ")
           if name in os.environ}
    env["PERI_RUST_BINARY"] = str(RUST)
    env["PERI_PLATFORM_BINARY"] = str(GO)
    env["PERI_DEFERRED_SESSION_CLOSE"] = "0"
    return env


def process_table():
    completed = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True)
    rows = []
    for line in completed.stdout.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        fields = stripped.split(None, 1)
        if len(fields) != 2 or not fields[0].isdigit():
            continue
        rows.append((int(fields[0]), fields[1]))
    return rows


def authority_pid(run_directory):
    needle = str(run_directory) + "/authority"
    for pid, command in process_table():
        if needle in command and " authority " in command and "--recovery-evidence" not in command:
            return pid
    return None


def find_pid(substring):
    for pid, command in process_table():
        if substring in command:
            return pid
    return None


class Launcher:
    """dev.py launcher with a background stdout reader."""

    def __init__(self, run_directory, listen, recover=False):
        argv = [sys.executable, str(SOURCE), "--run-dir", str(run_directory),
                "--no-build", "--listen", listen, "--shutdown-budget-seconds", "40"]
        if recover:
            argv.append("--recover")
        self.run_directory = pathlib.Path(run_directory)
        self.events = queue.Queue()
        self.lines = []
        self.process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        text=True, env=environment(), start_new_session=True)
        self.stderr_lines = []
        threading.Thread(target=self._read_stdout, daemon=True).start()
        threading.Thread(target=self._read_stderr, daemon=True).start()

    def _read_stdout(self):
        for line in self.process.stdout:
            self.lines.append(line)
            try:
                self.events.put(json.loads(line))
            except ValueError:
                pass
        self.events.put({"eof": True})

    def _read_stderr(self):
        for line in self.process.stderr:
            self.stderr_lines.append(line)

    def await_ready(self, timeout=180):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            remaining = max(0.01, deadline - time.monotonic())
            try:
                event = self.events.get(timeout=min(0.5, remaining))
            except queue.Empty:
                continue
            if event.get("eof"):
                break
            if event.get("ready") is True:
                return event
            if self.process.poll() is not None:
                break
        stderr = "".join(self.stderr_lines)[-2048:]
        raise Failure("launcher did not become ready (exit=%r): %s"
                      % (self.process.poll(), stderr.replace("\n", " ")))

    def await_exit(self, timeout=180):
        try:
            return self.process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.process.kill()
            raise Failure("launcher did not exit in %ss" % timeout)

    def terminate(self, timeout=120):
        if self.process.poll() is not None:
            return self.process.returncode
        self.process.send_signal(signal.SIGTERM)
        try:
            return self.process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.process.kill()
            raise Failure("launcher did not join after SIGTERM")

    def stderr_tail(self, limit=2048):
        return "".join(self.stderr_lines)[-limit:]


def read_connection(run_directory):
    # In-process only: never printed, never persisted.
    return json.loads((pathlib.Path(run_directory) / "connection.json").read_text())


def sql_open(connection):
    return dev.request(connection["endpoint"], connection["project_api_key"], "/v1/sql/open",
                       {"database": connection["database"]}, connection.get("ca_file"))


def sql_execute(connection, session, statement):
    return dev.request(connection["endpoint"], connection["project_api_key"], "/v1/sql/execute",
                       {"session": session, "sql": statement}, connection.get("ca_file"))


def sql_query(connection, session, statement):
    return dev.request(connection["endpoint"], connection["project_api_key"], "/v1/sql/query",
                       {"session": session, "sql": statement}, connection.get("ca_file"))


def sql_close(connection, session):
    return dev.request(connection["endpoint"], connection["project_api_key"], "/v1/sql/close",
                       {"session": session}, connection.get("ca_file"))


def write_probe(connection):
    session = sql_open(connection)["session"]
    sql_execute(connection, session, DDL)
    for identifier, body in ROWS:
        sql_execute(connection, session,
                    "INSERT INTO recovery_probe(id, body) VALUES({}, '{}')".format(identifier, body))
    sql_close(connection, session)


def read_probe(connection):
    session = sql_open(connection)["session"]
    try:
        rows = sql_query(connection, session,
                         "SELECT id, body FROM recovery_probe ORDER BY id")
    finally:
        sql_close(connection, session)
    return [[int(row[0]), str(row[1])] for row in rows]


def platform_inspect(run_directory, out_path):
    completed = subprocess.run([str(GO), "recovery-inspect",
                                "--state-dir", str(pathlib.Path(run_directory) / "platform"),
                                "--out", str(out_path)], capture_output=True, text=True, timeout=120)
    report = None
    if pathlib.Path(out_path).is_file():
        report = json.loads(pathlib.Path(out_path).read_bytes())
    return completed.returncode, completed.stderr, report


def wait_terminal_operations(run_directory, out_path, timeout=90, expected=5):
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        code, error, report = platform_inspect(run_directory, out_path)
        if code == 0 and isinstance(report, dict):
            operations = report.get("operations", {})
            last = {key: operations.get(key) for key in ("total", "terminal", "pending")}
            if (operations.get("total") == expected and operations.get("terminal") == expected
                    and operations.get("pending") == 0 and operations.get("unknown") == []):
                return last
        time.sleep(0.1)
    raise Failure("operation view did not become terminal: %r" % (last,))


def seal_state(run_directory):
    """Envelope scan for observation only (never used as post-fact evidence)."""
    backend = pathlib.Path(run_directory) / "backend"
    matches = []
    for candidate in sorted(backend.glob("*.obj")):
        try:
            raw = candidate.read_bytes()
            envelope = json.loads(raw)
        except (OSError, ValueError):
            continue
        if not isinstance(envelope, dict) or envelope.get("key") != SEAL_KEY:
            continue
        payload = dev.decode_local_envelope(envelope, SEAL_KEY)
        if payload is None:
            continue
        matches.append({"path": str(candidate), "name": candidate.name,
                        "sha256": sha256_file(candidate),
                        "payload_sha256": sha256_bytes(payload),
                        "etag": envelope.get("etag"),
                        "payload": payload.decode("utf-8", "replace")})
    if len(matches) != 1:
        return {"matches": matches}
    record = json.loads(matches[0]["payload"])
    return {"path": matches[0]["path"], "name": matches[0]["name"], "sha256": matches[0]["sha256"],
            "payload_sha256": matches[0]["payload_sha256"],
            "etag": matches[0]["etag"], "owner": record.get("owner"),
            "clean": record.get("clean"), "record": record, "matches": len(matches)}


def marker_state(run_directory):
    path = pathlib.Path(run_directory) / "authority/authority.lock"
    if not path.is_file():
        return {"present": False}
    return {"present": True, "bytes": path.read_bytes().decode("utf-8", "replace"),
            "sha256": sha256_file(path)}


def backend_hashes(run_directory):
    backend = pathlib.Path(run_directory) / "backend"
    return {path.name: sha256_file(path) for path in sorted(backend.glob("*.obj"))}


def latest_attempt(run_directory):
    root = pathlib.Path(run_directory) / "recovery"
    if not root.is_dir():
        return None
    attempts = sorted((entry for entry in root.iterdir()
                       if entry.is_dir() and entry.name.startswith("attempt-")),
                      key=lambda entry: entry.name)
    return attempts[-1] if attempts else None


def attempt_record(attempt_dir):
    return json.loads((pathlib.Path(attempt_dir) / "attempt.json").read_text())


def attempt_files(attempt_dir):
    root = pathlib.Path(attempt_dir)
    return {str(path.relative_to(root)): sha256_file(path)
            for path in sorted(root.rglob("*")) if path.is_file()}


def poll_until(predicate, timeout, interval=0.002, label="condition"):
    deadline = time.monotonic() + timeout
    samples = 0
    while time.monotonic() < deadline:
        value = predicate()
        samples += 1
        if value:
            return value, samples
        time.sleep(interval)
    raise Failure("timed out waiting for " + label)


def save(out_dir, name, value):
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / name
    path.write_text(json.dumps(value, indent=2, sort_keys=True))
    return str(path)


def volume_evidence(volume):
    directory = EVIDENCE_ROOT / volume
    directory.mkdir(parents=True, exist_ok=True)
    return directory


# --------------------------------------------------------------------------
# Scenario steps
# --------------------------------------------------------------------------

def setup_crash(run_directory, listen, evidence_dir, kill_point="authority"):
    run_directory = pathlib.Path(run_directory)
    launcher = Launcher(run_directory, listen)
    ready = launcher.await_ready()
    connection = read_connection(run_directory)
    write_probe(connection)
    terminal = wait_terminal_operations(run_directory, pathlib.Path(evidence_dir) / "platform-before.json")
    rows_before = read_probe(connection)
    if kill_point == "authority":
        pid = find_pid(str(run_directory) + "/authority")
        require(pid is not None, "authority pid not found")
        os.kill(pid, signal.SIGKILL)
    else:
        raise Failure("unsupported kill point")
    code = launcher.await_exit(timeout=180)
    result = {"ready": ready, "terminal": terminal, "rows_before": rows_before,
              "launcher_exit": code, "killed_pid": pid,
              "seal_after_crash": seal_state(run_directory),
              "marker_after_crash": marker_state(run_directory)}
    save(evidence_dir, "setup-crash.json", result)
    return result


def run_n5(volume, run_directory, listen):
    run_directory = pathlib.Path(run_directory)
    evidence_dir = volume_evidence(volume)
    crash = setup_crash(run_directory, listen, evidence_dir)
    require(crash["rows_before"] == [[1, "ack-before-crash"], [2, "second-row"]],
            "probe rows are not the frozen fixture")

    # ---- attempt-1: kill the recovery authority after seal takeover, before ready.
    launcher = Launcher(run_directory, listen, recover=True)
    attempt_phase = {}
    seal_before = seal_state(run_directory)

    def awaiting_pid():
        pid = find_pid(str(run_directory) + "/authority")
        if pid is None:
            return None
        attempt = latest_attempt(run_directory)
        if attempt is None:
            return None
        try:
            record = attempt_record(attempt)
        except (OSError, ValueError):
            return None
        attempt_phase.clear()
        attempt_phase.update(record)
        if record.get("phase") != "authority_starting":
            return None
        return {"pid": pid, "attempt": attempt.name}

    started, samples = poll_until(awaiting_pid, 120, 0.002, "recovery authority spawn")
    os.kill(launcher.process.pid, signal.SIGSTOP)
    pid = started["pid"]
    takeover = {}
    try:
        def seal_changed():
            current = seal_state(run_directory)
            if current.get("matches") == 1 and current.get("etag") != seal_before.get("etag"):
                return current
            return None

        takeover, seal_samples = poll_until(seal_changed, 60, 0.0005, "seal takeover")
        killed_at = time.monotonic()
        os.kill(pid, signal.SIGKILL)
        killed_delta = time.monotonic() - killed_at
    finally:
        os.kill(launcher.process.pid, signal.SIGCONT)
    code = launcher.await_exit(timeout=180)
    attempt_dir = latest_attempt(run_directory)
    record1 = attempt_record(attempt_dir)
    plan_path = attempt_dir / "plan.json"
    plan1 = json.loads(plan_path.read_text()) if plan_path.is_file() else None
    attempt1_files = attempt_files(attempt_dir)
    result1 = {"attempt_directory": attempt_dir.name, "launcher_exit": code,
               "phase": record1.get("phase"), "result": record1.get("result"),
               "post": record1.get("post"), "ready": record1.get("readiness"),
               "seal_before": seal_before, "seal_at_kill": takeover,
               "plan_seal_verified_at_kill": None if plan1 is None else plan1.get("seal_verified"),
               "plan_present": plan1 is not None,
               "stderr_tail": launcher.stderr_tail()[-600:]}
    save(evidence_dir, "n5-attempt1.json", result1)
    require(code != 0, "launcher unexpectedly survived the recovery authority SIGKILL")
    require(record1.get("phase") == "failed", "attempt-1 phase is not failed")
    require(isinstance(record1.get("post"), dict) and isinstance(record1["post"].get("seal"), dict),
            "attempt-1 has no post seal after the crash")
    require(record1["post"].get("ready") is False, "attempt-1 post.ready is not false")
    require(record1["post"]["seal"]["etag"] == takeover["etag"],
            "attempt-1 post seal is not the killed live seal")
    require(plan1 is None or plan1.get("seal_verified") is not True,
            "final recovery plan exists: the authority may already have announced readiness")

    # ---- attempt-2: reads the new seal.
    launcher2 = Launcher(run_directory, listen, recover=True)
    ready2 = launcher2.await_ready(timeout=180)
    attempt2_dir = latest_attempt(run_directory)
    record2 = attempt_record(attempt2_dir)
    evidence1 = json.loads((attempt_dir / "evidence.json").read_text())
    evidence2 = json.loads((attempt2_dir / "evidence.json").read_text())
    attempt2_files = attempt_files(attempt2_dir)
    result2 = {"attempt_directory": attempt2_dir.name, "ready": ready2,
               "phase": record2.get("phase"), "pre": record2.get("pre"),
               "post": record2.get("post"), "result": record2.get("result"),
               "evidence_sha256": sha256_file(attempt2_dir / "evidence.json"),
               "evidence1_sha256": sha256_file(attempt_dir / "evidence.json"),
               "plan": json.loads((attempt2_dir / "plan.json").read_text())
               if (attempt2_dir / "plan.json").is_file() else None}
    save(evidence_dir, "n5-attempt2.json", result2)

    pre_seal = record2["pre"]["seal"]
    post1 = record1["post"]["seal"]
    comparisons = {name: {"attempt2_pre": pre_seal.get(name), "attempt1_post": post1.get(name),
                          "equal": pre_seal.get(name) == post1.get(name)}
                   for name in ("owner", "etag", "sha256")}
    immutability = {name: {"before": digest, "after": sha256_file(attempt_dir / name),
                           "unchanged": digest == sha256_file(attempt_dir / name)}
                    for name, digest in attempt1_files.items()}
    terminal_path = run_directory / "launcher-terminal.json"
    evidence1_sha = sha256_file(attempt_dir / "evidence.json")
    evidence2_sha = sha256_file(attempt2_dir / "evidence.json")
    assertions = {
        "comparisons": comparisons,
        "evidence_reused": evidence1_sha == evidence2_sha,
        "evidence1_sha256": evidence1_sha,
        "evidence2_sha256": evidence2_sha,
        "attempt1_immutable": immutability,
        "launcher_terminal_present_after_attempt1": terminal_path.is_file(),
        "attempt1_seal_matches_live_at_kill":
            record1["post"]["seal"]["sha256"] == takeover["payload_sha256"],
    }
    save(evidence_dir, "n5-assertions.json", assertions)
    require(all(item["equal"] for item in comparisons.values()),
            "attempt-2 pre seal does not equal attempt-1 post seal")
    require(not assertions["evidence_reused"], "attempt-2 reused attempt-1 evidence")
    require(all(item["unchanged"] for item in immutability.values()),
            "attempt-1 files changed during attempt-2")
    stop = launcher2.terminate(timeout=180)
    result2["clean_stop_exit"] = stop
    save(evidence_dir, "n5-attempt2.json", result2)
    require(stop == 0, "attempt-2 did not stop cleanly")
    return {"attempt1": result1, "attempt2": result2, "assertions": assertions}


def run_n12(volume, run_directory, listen):
    run_directory = pathlib.Path(run_directory)
    evidence_dir = volume_evidence(volume)
    crash = setup_crash(run_directory, listen, evidence_dir)
    launcher = Launcher(run_directory, listen, recover=True)
    ready = launcher.await_ready(timeout=180)
    attempt_dir = latest_attempt(run_directory)
    record = attempt_record(attempt_dir)
    plan = json.loads((attempt_dir / "plan.json").read_text())
    evidence = json.loads((attempt_dir / "evidence.json").read_text())
    seal_live = seal_state(run_directory)
    require(record.get("phase") == "authority_ready", "recovery attempt is not authority_ready")
    require(plan.get("decision") == "start_restricted", "recovery plan is not start_restricted")
    require(seal_live.get("clean") is False, "recovery seal is not dirty")

    # (1) old argv authority must fail on the state-directory flock.
    authority_endpoint = json.loads((run_directory / "topology.json").read_text())["authority"]
    port = authority_endpoint.rsplit(":", 1)[1]
    workers_file = pathlib.Path(evidence_dir) / "probe-workers.json"
    workers_file.write_text(json.dumps({"probe-worker": "9" * 64}))
    os.chmod(workers_file, 0o600)
    env = dict(os.environ)
    env["PERI_AUTHORITY_CONTROL_TOKEN"] = "8" * 64
    env["PERI_AUTHORITY_WORKERS_FILE"] = str(workers_file)
    env["PERI_LOCAL_OBJECT_PACK"] = "0"
    old_argv = [str(RUST), "authority", str(run_directory / "backend"), "127.0.0.1:" + port,
                str(run_directory / "authority")]
    duplicate = subprocess.run(old_argv, capture_output=True, text=True, env=env, timeout=120)
    flock_result = {"argv": old_argv, "returncode": duplicate.returncode,
                    "stderr": duplicate.stderr.strip()[-600:],
                    "live_seal_after": seal_state(run_directory)}
    save(evidence_dir, "n12-old-argv.json", flock_result)
    require(duplicate.returncode != 0, "old argv authority unexpectedly started")
    require("exclusively locked" in duplicate.stderr or "state director" in duplicate.stderr,
            "old argv authority did not fail on the state-directory lock")
    require(flock_result["live_seal_after"]["sha256"] == seal_live["sha256"],
            "old argv authority changed the live seal")

    # (2) old etag evidence on an isolated copy must be refused by the seal CAS gate.
    copy_root = pathlib.Path("/private/tmp/peri-g2b-copies") / volume
    if copy_root.exists():
        raise Failure("copy directory already exists: " + str(copy_root))
    copy_root.mkdir(parents=True)
    subprocess.run(["cp", "-R", str(run_directory / "backend"), str(copy_root / "backend")], check=True)
    subprocess.run(["cp", "-R", str(run_directory / "authority"), str(copy_root / "authority")], check=True)
    copy_state = copy_root / "authority"
    os.chmod(copy_state, 0o700)
    os.chmod(copy_state / "authority.lock", 0o600)
    copy_backend = copy_root / "backend"
    verify_out = copy_root / "current-storage.json"
    verify = subprocess.run([str(RUST), "authority-verify", "--store", str(copy_backend),
                             "--state-dir", str(copy_state), "--out", str(verify_out)],
                            capture_output=True, text=True, timeout=300)
    current = json.loads(verify_out.read_text()) if verify_out.is_file() else None
    require(verify.returncode == 0 and isinstance(current, dict) and current.get("failure") is None,
            "copy storage verification failed: " + (verify.stderr or "")[-400:])
    sealed_evidence = dict(evidence)
    sealed_evidence["storage_digest"] = current["storage_digest"]
    sealed_evidence["previous_authority"] = {"owner": evidence["previous_authority"]["owner"],
                                             "etag": evidence["previous_authority"]["etag"]}
    evidence_copy = copy_root / "old-etag-evidence.json"
    evidence_copy.write_text(json.dumps(sealed_evidence, sort_keys=True))
    os.chmod(evidence_copy, 0o600)
    copy_plan = copy_root / "plan.json"
    seal_before = {"sha256": sha256_file(copy_backend / seal_live["name"]),
                   "bytes": (copy_backend / seal_live["name"]).read_bytes()}
    marker_before = {"sha256": sha256_file(copy_state / "authority.lock"),
                     "bytes": (copy_state / "authority.lock").read_bytes()}
    stale = subprocess.run([str(RUST), "authority", str(copy_backend), "127.0.0.1:" + str(PORT_OLD_ETAG),
                            str(copy_state), "--recovery-evidence", str(evidence_copy),
                            "--recovery-plan-out", str(copy_plan)],
                           capture_output=True, text=True, env=env, timeout=300)
    seal_after = {"sha256": sha256_file(copy_backend / seal_live["name"])}
    marker_after = {"bytes": (copy_state / "authority.lock").read_bytes().decode("utf-8", "replace"),
                    "sha256": sha256_file(copy_state / "authority.lock")}
    plan_copy = json.loads(copy_plan.read_text()) if copy_plan.is_file() else None
    old_etag_result = {
        "evidence_previous_authority": sealed_evidence["previous_authority"],
        "live_seal_owner": current["seal"]["owner"], "live_seal_etag": current["seal"]["etag"],
        "evidence_storage_digest_matches": sealed_evidence["storage_digest"] == current["storage_digest"],
        "returncode": stale.returncode, "stderr": stale.stderr.strip()[-800:],
        "seal_unchanged": seal_before["sha256"] == seal_after["sha256"],
        "marker_bytes": marker_after["bytes"], "marker_sha256_unchanged": marker_before["sha256"] == marker_after["sha256"],
        "plan": plan_copy}
    save(evidence_dir, "n12-old-etag.json", old_etag_result)
    require(stale.returncode != 0, "old etag authority unexpectedly started")
    require("owner/etag changed" in stale.stderr,
            "old etag authority was not refused by the seal expectation check")
    require(old_etag_result["seal_unchanged"], "old etag attempt rewrote the seal")
    require(marker_after["bytes"] == "dirty\n", "marker is not dirty after the refused attempt")

    # (3) storage must reject an old epoch: no supported injection without real worker credentials.
    old_epoch = {"status": "UNVERIFIED",
                 "reason": "no supported injection without real worker credentials; "
                           "worker credential files were not read or reused"}

    # Live seal and marker again after both probes.
    live_after = {"seal": seal_state(run_directory), "marker": marker_state(run_directory)}
    save(evidence_dir, "n12-live-after.json", live_after)
    require(live_after["seal"]["etag"] == seal_live["etag"], "live seal changed during N12 probes")
    result = {"crash": crash, "recovery": {"ready": ready, "attempt": record, "plan": plan},
              "old_argv": flock_result, "old_etag": old_etag_result, "old_epoch": old_epoch,
              "live_after": live_after, "attempt_directory": attempt_dir.name}
    save(evidence_dir, "n12-summary.json", result)
    stop = launcher.terminate(timeout=180)
    result["clean_stop_exit"] = stop
    save(evidence_dir, "n12-summary.json", result)
    require(stop == 0, "recovery launcher did not stop cleanly")
    return result


PORT_OLD_ETAG = 23318


def read_signed_payload(path):
    try:
        envelope = json.loads(pathlib.Path(path).read_text())
        return json.loads(envelope["payload"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def run_n2(volume, run_directory, listen):
    run_directory = pathlib.Path(run_directory)
    evidence_dir = volume_evidence(volume)
    launcher = Launcher(run_directory, listen)
    intent_path = run_directory / "launcher-startup-attempt.json"

    def authority_spawned():
        intent = read_signed_payload(intent_path)
        if not isinstance(intent, dict):
            return None
        pid = (intent.get("pids") or {}).get("authority")
        if not isinstance(pid, int):
            return None
        return {"pid": pid, "ready": intent.get("ready"), "starting": intent.get("starting"),
                "services": intent.get("services_started")}

    spotted, samples = poll_until(authority_spawned, 120, 0.0002, "authority spawn intent")
    killed_at = time.monotonic()
    os.kill(spotted["pid"], signal.SIGKILL)
    kill_delta = time.monotonic() - killed_at
    intent_at_kill = spotted
    code = launcher.await_exit(timeout=180)
    require(code != 0, "launcher survived the pre-ready SIGKILL")
    require(intent_at_kill.get("ready") is not True, "readiness was already announced at the kill")
    intent = read_signed_payload(intent_path)
    before = {"seal": seal_state(run_directory), "marker": marker_state(run_directory),
              "backend": backend_hashes(run_directory)}
    inspect_code, inspect_error, inspect = platform_inspect(
        run_directory, evidence_dir / "n2-before-platform.json")
    operations = None
    if inspect_code == 0 and isinstance(inspect, dict):
        operations = {key: inspect.get("operations", {}).get(key)
                      for key in ("total", "terminal", "pending")}
    save(evidence_dir, "n2-before-recover.json",
         {"launcher_exit": code, "startup_intent_ready": None if intent is None else intent.get("ready"),
          "startup_intent_at_kill": intent_at_kill, "kill_signal_delta_ms": round(kill_delta * 1000, 3),
          "platform_inspect_exit": inspect_code, "platform_operations": operations,
          "stderr_tail": launcher.stderr_tail()[-800:], "state": before})
    require(intent is not None and intent.get("ready") is False,
            "startup intent does not record ready=false")

    recovery = Launcher(run_directory, listen, recover=True)
    exit_code = recovery.await_exit(timeout=180)
    after = {"seal": seal_state(run_directory), "marker": marker_state(run_directory),
             "backend": backend_hashes(run_directory)}
    attempt_dir = latest_attempt(run_directory)
    record = attempt_record(attempt_dir) if attempt_dir is not None else None
    result = {"refusal_exit": exit_code, "stderr_tail": recovery.stderr_tail()[-1200:],
              "attempt": record, "attempt_directory": None if attempt_dir is None else attempt_dir.name,
              "state_before": before, "state_after": after,
              "seal_unchanged": before["seal"].get("sha256") == after["seal"].get("sha256"),
              "marker_unchanged": before["marker"].get("sha256") == after["marker"].get("sha256"),
              "backend_unchanged": before["backend"] == after["backend"]}
    save(evidence_dir, "n2-recover-refusal.json", result)
    require(exit_code != 0, "recovery unexpectedly succeeded on a not-announced crash")
    require("refused" in recovery.stderr_tail(), "refusal is not recorded in stderr")
    require(record is not None, "recovery attempt was not recorded")
    require(record.get("readiness", {}).get("value") == "not_announced",
            "attempt readiness is not not_announced")
    require(record.get("phase") == "failed" and record.get("result", {}).get("outcome") == "refused",
            "attempt does not record a refusal")
    require(result["seal_unchanged"], "seal changed across the refused recovery")
    require(result["marker_unchanged"], "marker changed across the refused recovery")
    require(result["backend_unchanged"], "business bytes changed across the refused recovery")
    return result


def run_n4(volume, run_directory, listen):
    run_directory = pathlib.Path(run_directory)
    evidence_dir = volume_evidence(volume)
    crash = setup_crash(run_directory, listen, evidence_dir)
    seal_before = seal_state(run_directory)
    marker_before = marker_state(run_directory)
    backend_before = backend_hashes(run_directory)
    launcher = Launcher(run_directory, listen, recover=True)

    def evidence_ready():
        attempt = latest_attempt(run_directory)
        if attempt is None:
            return None
        try:
            record = attempt_record(attempt)
        except (OSError, ValueError):
            return None
        if record.get("phase") == "evidence_ready" and (attempt / "evidence.json").is_file():
            return {"attempt": attempt, "record": record}
        return None

    spotted, samples = poll_until(evidence_ready, 120, 0.001, "recovery evidence ready")
    attempt_dir = spotted["attempt"]
    os.kill(launcher.process.pid, signal.SIGSTOP)
    evidence_path = attempt_dir / "evidence.json"
    original = json.loads(evidence_path.read_text())
    corrupted = dict(original)
    digest = corrupted["storage_digest"]
    corrupted["storage_digest"] = ("0" if digest[0] != "0" else "1") + digest[1:]
    try:
        evidence_path.write_text(json.dumps(corrupted, indent=2, sort_keys=True))
        evidence_path.chmod(0o600)
    finally:
        os.kill(launcher.process.pid, signal.SIGCONT)
    exit_code = launcher.await_exit(timeout=300)
    after = {"seal": seal_state(run_directory), "marker": marker_state(run_directory),
             "backend": backend_hashes(run_directory)}
    record = attempt_record(attempt_dir)
    plan = json.loads((attempt_dir / "plan.json").read_text()) if (attempt_dir / "plan.json").is_file() else None
    result = {"corrupted_digest": corrupted["storage_digest"], "original_digest": digest,
              "launcher_exit": exit_code, "stderr_tail": launcher.stderr_tail()[-1600:],
              "attempt": record, "plan": plan,
              "seal_before": seal_before, "seal_after": after["seal"],
              "seal_unchanged": seal_before.get("sha256") == after["seal"].get("sha256"),
              "marker_before": marker_before["bytes"] if marker_before.get("present") else None,
              "marker_after": after["marker"].get("bytes"),
              "backend_unchanged": backend_before == after["backend"]}
    save(evidence_dir, "n4-result.json", result)
    require(exit_code != 0, "launcher unexpectedly succeeded with corrupted evidence")
    require(plan is not None, "recovery plan was not written")
    require(plan.get("decision") == "operator_required", "plan decision is not operator_required")
    failed = [step for step in plan.get("steps", []) if step.get("id") == "storage_evidence_match"]
    require(failed and failed[0].get("outcome") == "failed", "plan does not record the failed storage step")
    require(record.get("phase") == "failed", "attempt is not failed")
    require(result["seal_unchanged"], "seal changed across the failed recovery")
    require(result["backend_unchanged"], "business bytes changed across the failed recovery")
    return result


def run_n11(volume, run_directory, listen, plant_attempts=False):
    run_directory = pathlib.Path(run_directory)
    evidence_dir = volume_evidence(volume)
    first = Launcher(run_directory, listen)
    ready1 = first.await_ready()
    connection = read_connection(run_directory)
    write_probe(connection)
    rows1 = read_probe(connection)
    stop1 = first.terminate(timeout=180)
    require(stop1 == 0, "first clean stop failed")
    terminal1 = sha256_file(run_directory / "launcher-terminal.json")
    stop_record1 = sha256_file(run_directory / "launcher-stop.json")
    planted = None
    if plant_attempts:
        source = pathlib.Path("/private/tmp/peri-g2b-runs/n5-1/recovery")
        destination = run_directory / "recovery"
        destination.mkdir()
        planted = []
        for name in ("attempt-0001", "attempt-0002"):
            shutil.copytree(source / name, destination / name)
            planted.append(name)
    second = Launcher(run_directory, listen)  # normal restart, no --recover
    ready2 = second.await_ready()
    connection2 = read_connection(run_directory)
    rows2 = read_probe(connection2)
    recovery_dir = run_directory / "recovery"
    attempts_during_restart = sorted(entry.name for entry in recovery_dir.iterdir()) if recovery_dir.is_dir() else []
    attempt_hashes = {}
    if planted:
        for name in planted:
            attempt_hashes[name] = attempt_files(recovery_dir / name)
    stop2 = second.terminate(timeout=180)
    terminal2 = sha256_file(run_directory / "launcher-terminal.json")
    planted_unchanged = None
    if planted:
        planted_unchanged = all(attempt_files(recovery_dir / name) == attempt_hashes[name]
                                for name in planted)
    result = {"ready1": ready1, "ready2": ready2, "rows1": rows1, "rows2": rows2,
              "stop1": stop1, "stop2": stop2, "terminal1": terminal1, "terminal2": terminal2,
              "stop_record1": stop_record1, "attempts_during_restart": attempts_during_restart,
              "planted_attempts": planted, "planted_unchanged": planted_unchanged,
              "restart_failure_present": (run_directory / "launcher-restart-failure.json").exists(),
              "stop_after_restart": json.loads(
                  json.loads((run_directory / "launcher-stop.json").read_text())["payload"]),
              "marker": marker_state(run_directory)}
    save(evidence_dir, "n11-result.json", result)
    require(ready2.get("recovery") is not True, "restart took the recovery path")
    require(rows2 == [[1, "ack-before-crash"], [2, "second-row"]], "rows did not survive the restart")
    require(stop2 == 0, "second clean stop failed")
    require(not result["restart_failure_present"], "restart failure record present")
    require(result["stop_after_restart"].get("outcome") == "clean", "final stop is not clean")
    if planted:
        require(planted_unchanged, "planted recovery attempts were rewritten by the clean restart")
    return result


def run_recover_ready(volume, run_directory, listen):
    run_directory = pathlib.Path(run_directory)
    evidence_dir = volume_evidence(volume)
    launcher = Launcher(run_directory, listen, recover=True)
    ready = launcher.await_ready(timeout=180)
    attempt_dir = latest_attempt(run_directory)
    record = attempt_record(attempt_dir)
    plan = json.loads((attempt_dir / "plan.json").read_text())
    result = {"ready": ready, "attempt_directory": attempt_dir.name, "attempt": record,
              "plan": plan, "seal": seal_state(run_directory),
              "marker": marker_state(run_directory)}
    save(evidence_dir, "recover-ready.json", result)
    stop = launcher.terminate(timeout=180)
    result["clean_stop_exit"] = stop
    save(evidence_dir, "recover-ready.json", result)
    require(stop == 0, "recovery launcher did not stop cleanly")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=("setup-crash", "n5", "n12", "n2", "n4", "n11", "n11-plant", "recover-ready"))
    parser.add_argument("volume")
    parser.add_argument("run_directory")
    parser.add_argument("listen")
    arguments = parser.parse_args()
    run_directory = pathlib.Path(arguments.run_directory).resolve()
    evidence_dir = volume_evidence(arguments.volume)
    if arguments.scenario == "setup-crash":
        result = setup_crash(run_directory, arguments.listen, evidence_dir)
    elif arguments.scenario == "n5":
        result = run_n5(arguments.volume, run_directory, arguments.listen)
    elif arguments.scenario == "n12":
        result = run_n12(arguments.volume, run_directory, arguments.listen)
    elif arguments.scenario == "n2":
        result = run_n2(arguments.volume, run_directory, arguments.listen)
    elif arguments.scenario == "n4":
        result = run_n4(arguments.volume, run_directory, arguments.listen)
    elif arguments.scenario == "n11":
        result = run_n11(arguments.volume, run_directory, arguments.listen)
    elif arguments.scenario == "n11-plant":
        result = run_n11(arguments.volume, run_directory, arguments.listen, plant_attempts=True)
    elif arguments.scenario == "recover-ready":
        result = run_recover_ready(arguments.volume, run_directory, arguments.listen)
    else:
        raise Failure("recovery-ready is not a standalone scenario")
    print(json.dumps({"scenario": arguments.scenario, "volume": arguments.volume,
                      "result": result}, default=str)[:4000])


def cleanup_run(run_directory):
    """Terminate any process this driver left behind for a run directory."""
    needle = str(run_directory)
    for pid, command in process_table():
        if needle in command and ("/dev.py" in command or "peri-loom-v1" in command
                                  or "peri-platform" in command):
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass
    time.sleep(2)
    for pid, command in process_table():
        if needle in command and ("/dev.py" in command or "peri-loom-v1" in command
                                  or "peri-platform" in command):
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass


if __name__ == "__main__":
    try:
        main()
    except Failure as error:
        print("G2B_FAILURE: " + str(error), file=sys.stderr)
        try:
            cleanup_run(pathlib.Path(sys.argv[3]).resolve())
        except (IndexError, OSError):
            pass
        sys.exit(3)
