#!/usr/bin/env python3
"""N1 post-ready crash scenario for the P0 local recovery path.

The frozen fixture is:

    CREATE TABLE IF NOT EXISTS recovery_probe (id INTEGER PRIMARY KEY, body TEXT)
    (1, 'ack-before-crash')
    (2, 'second-row')

This harness starts a fresh run, writes both rows, waits until every operation
is terminal, SIGKILLs the authority, and then drives `dev.py --recover` through
the evidence attempt protocol. It never runs against an existing volume and it
never prints a credential: the connection file stays in memory.

It is a scenario driver, not an acceptance substitute. The independent verifier
owns the N1 verdict; this script only produces the artifacts and a sanitized
summary.
"""

import argparse
import hashlib
import importlib.util
import json
import os
import pathlib
import signal
import subprocess
import sys
import time

SOURCE = pathlib.Path(__file__).resolve().parents[1] / "dev.py"
SPEC = importlib.util.spec_from_file_location("peri_recovery_dev", SOURCE)
dev = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = dev
SPEC.loader.exec_module(dev)

RECOVERY_PROBE_DDL = "CREATE TABLE IF NOT EXISTS recovery_probe (id INTEGER PRIMARY KEY, body TEXT)"
RECOVERY_PROBE_ROWS = ((1, "ack-before-crash"), (2, "second-row"))


class ScenarioError(RuntimeError):
    pass


def require(condition, message):
    if not condition:
        raise ScenarioError(message)


def launcher_environment(rust_binary, platform_binary):
    environment = {name: os.environ[name] for name in ("PATH", "HOME", "TMPDIR", "LANG", "TZ")
                   if name in os.environ}
    environment["PERI_RUST_BINARY"] = str(pathlib.Path(rust_binary).resolve(strict=True))
    environment["PERI_PLATFORM_BINARY"] = str(pathlib.Path(platform_binary).resolve(strict=True))
    return environment


class Launcher:
    def __init__(self, run_directory, listen, environment, recover=False):
        argv = [sys.executable, str(SOURCE), "--run-dir", str(run_directory),
                "--no-build", "--listen", listen]
        if recover:
            argv.append("--recover")
        self.process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        text=True, env=environment, start_new_session=True)
        self.run_directory = pathlib.Path(run_directory)
        self.ready = self.await_ready()

    def await_ready(self, timeout=90):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            line = self.process.stdout.readline()
            if not line:
                if self.process.poll() is not None:
                    stderr = (self.process.stderr.read() or "").strip()
                    raise ScenarioError("launcher exited before readiness: " + stderr[-2048:])
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("ready") is True:
                return event
        raise ScenarioError("launcher did not become ready")

    def terminate(self, timeout=60):
        if self.process.poll() is not None:
            return self.process.returncode
        self.process.send_signal(signal.SIGTERM)
        try:
            self.process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.process.kill()
            raise ScenarioError("launcher did not join after SIGTERM")
        return self.process.returncode

    def close_pipes(self):
        for stream in (self.process.stdout, self.process.stderr):
            if stream is not None:
                stream.close()


def read_connection(run_directory):
    path = pathlib.Path(run_directory) / "connection.json"
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if path.is_file():
            return json.loads(path.read_text())
        time.sleep(0.05)
    raise ScenarioError("connection file is missing")


def sql_open(connection):
    return dev.request(connection["endpoint"], connection["project_api_key"],
                       "/v1/sql/open", {"database": connection["database"]},
                       connection.get("ca_file"))


def sql_execute(connection, session, statement):
    return dev.request(connection["endpoint"], connection["project_api_key"],
                       "/v1/sql/execute", {"session": session, "sql": statement},
                       connection.get("ca_file"))


def sql_query(connection, session, statement):
    return dev.request(connection["endpoint"], connection["project_api_key"],
                       "/v1/sql/query", {"session": session, "sql": statement},
                       connection.get("ca_file"))


def write_probe(connection):
    session = sql_open(connection)["session"]
    sql_execute(connection, session, RECOVERY_PROBE_DDL)
    for identifier, body in RECOVERY_PROBE_ROWS:
        sql_execute(connection, session,
                    "INSERT INTO recovery_probe(id, body) VALUES({}, '{}')".format(identifier, body))
    dev.request(connection["endpoint"], connection["project_api_key"], "/v1/sql/close",
                {"session": session}, connection.get("ca_file"))


def read_probe(connection):
    session = sql_open(connection)["session"]
    try:
        rows = sql_query(connection, session,
                         "SELECT id, body FROM recovery_probe ORDER BY id")
    finally:
        dev.request(connection["endpoint"], connection["project_api_key"], "/v1/sql/close",
                    {"session": session}, connection.get("ca_file"))
    return [[int(row[0]), str(row[1])] for row in rows]


def inspect_platform(platform_binary, run_directory, output):
    completed = subprocess.run([str(platform_binary), "recovery-inspect",
                                "--state-dir", str(pathlib.Path(run_directory) / "platform"),
                                "--out", str(output)],
                               capture_output=True, text=True, timeout=120)
    if completed.returncode != 0:
        raise ScenarioError("platform inspection failed: " + (completed.stderr or "")[-2048:])
    return json.loads(pathlib.Path(output).read_bytes())


def wait_for_terminal_operations(platform_binary, run_directory, scratch, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        report = inspect_platform(platform_binary, run_directory, scratch / "platform-before.json")
        operations = report.get("operations", {})
        if (operations.get("total") == 5 and operations.get("terminal") == 5
                and operations.get("pending") == 0 and operations.get("unknown") == []):
            return report
        time.sleep(0.1)
    raise ScenarioError("operation view did not become fully terminal")


def kill_authority(run_directory):
    topology = json.loads((pathlib.Path(run_directory) / "topology.json").read_text())
    pid = topology["processes"]["authority"]["pid"]
    os.kill(pid, signal.SIGKILL)
    return pid


def latest_attempt(run_directory):
    root = pathlib.Path(run_directory) / "recovery"
    attempts = sorted(entry for entry in root.iterdir()
                      if entry.is_dir() and entry.name.startswith("attempt-"))
    require(bool(attempts), "recovery attempt directory is missing")
    return attempts[-1]


def recovery_artifacts(run_directory):
    attempt = latest_attempt(run_directory)
    attempt_record = json.loads((attempt / "attempt.json").read_text())
    plan = json.loads((attempt / "plan.json").read_text())
    evidence = json.loads((attempt / "evidence.json").read_text())
    storage = json.loads((attempt / "storage.json").read_text())
    platform = json.loads((attempt / "platform.json").read_text())
    return {"attempt_directory": attempt.name, "attempt": attempt_record,
            "plan": plan, "evidence": evidence, "storage": storage, "platform": platform}


def sha256_file(path):
    digest = hashlib.sha256()
    with pathlib.Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_artifacts(artifacts):
    plan = artifacts["plan"]
    attempt = artifacts["attempt"]
    evidence = artifacts["evidence"]
    storage = artifacts["storage"]
    platform = artifacts["platform"]
    require(plan.get("decision") == "start_restricted", "plan decision is not start_restricted")
    require(plan.get("path") == "post_ready_crash", "plan path is not post_ready_crash")
    require(plan.get("replay_policy") == "never", "plan replay policy is not never")
    require(plan.get("seal_verified") is True, "plan did not record seal verification")
    require(plan.get("decision_detail", {}).get("decision") == "start_restricted",
            "plan decision_detail does not agree with the top-level decision")
    require(attempt.get("kind") == "launcher_recovery_attempt", "attempt kind is invalid")
    require(attempt.get("phase") == "authority_ready", "attempt is not authority_ready")
    require(attempt.get("readiness", {}).get("value") == "announced", "readiness is not announced")
    require(evidence.get("version") == 2, "evidence version is not 2")
    require(evidence.get("backend") == "local", "evidence backend is not local")
    require(evidence.get("readiness") == "announced", "evidence readiness is not announced")
    require(evidence.get("operations", {}).get("readback_verified") is False,
            "local evidence must not claim row read-back")
    require(evidence.get("operations", {}).get("durable_prefix_replayed") is True,
            "evidence did not prove the WAL committed prefix")
    require(storage.get("failure") is None, "storage verification retained a failure")
    require(platform.get("failure") is None, "platform inspection retained a failure")
    require(storage.get("counts", {}).get("objects_verified", 0) > 0, "no objects were verified")
    require(storage.get("wal", {}).get("receipts_verified") is True, "WAL receipts were not verified")
    require(storage.get("wal", {}).get("commit_lsn", 0) >= 1, "WAL has no committed prefix")
    require(attempt["pre"]["seal"]["etag"] == storage["seal"]["etag"],
            "attempt pre-seal does not match storage verification")
    require(attempt["pre"]["seal"]["owner"] == evidence["previous_authority"]["owner"],
            "attempt pre-seal owner does not match evidence")
    require(attempt["pre"]["storage_digest"] == storage["storage_digest"],
            "attempt storage digest does not match storage verification")
    require(attempt["pre"]["known"] == platform["operations"]["known"],
            "attempt known operations do not match inspection")
    require(attempt["pre"]["unknown"] == platform["operations"]["unknown"],
            "attempt unknown operations do not match inspection")
    require(attempt["post"]["seal"]["etag"] != attempt["pre"]["seal"]["etag"],
            "seal etag did not change")
    return artifacts


def verify_attempt_digests(attempt_directory, attempt):
    evidence = pathlib.Path(attempt_directory) / "evidence.json"
    plan = pathlib.Path(attempt_directory) / "plan.json"
    require(attempt.get("evidence_sha256") == sha256_file(evidence),
            "attempt evidence_sha256 does not bind evidence.json")
    require(attempt.get("plan_sha256") == sha256_file(plan),
            "attempt plan_sha256 does not bind plan.json")


def run_scenario(arguments):
    run_directory = pathlib.Path(arguments.run_dir).absolute()
    require(not run_directory.is_symlink(), "run directory must not be a symlink")
    require(run_directory.is_dir() and not any(run_directory.iterdir()),
            "scenario requires a fresh empty run directory")
    environment = launcher_environment(arguments.rust, arguments.platform)
    platform_binary = pathlib.Path(arguments.platform).resolve(strict=True)
    scratch = pathlib.Path(arguments.scratch).absolute()
    scratch.mkdir(parents=True, exist_ok=True)

    setup = Launcher(run_directory, arguments.listen, environment)
    try:
        connection = read_connection(run_directory)
        write_probe(connection)
        before = wait_for_terminal_operations(platform_binary, run_directory, scratch)
        killed_pid = kill_authority(run_directory)
    finally:
        if setup.process.poll() is None:
            setup.process.wait(timeout=60)
        setup.close_pipes()
    require(setup.process.returncode != 0, "launcher unexpectedly survived the authority SIGKILL")

    recovery = Launcher(run_directory, arguments.listen, environment, recover=True)
    try:
        artifacts = recovery_artifacts(run_directory)
        verify_artifacts(artifacts)
        attempt_directory = pathlib.Path(run_directory) / "recovery" / artifacts["attempt_directory"]
        verify_attempt_digests(attempt_directory, artifacts["attempt"])
        plan = artifacts["plan"]
        attempt = artifacts["attempt"]
        pre_seal = attempt["pre"]["seal"]
        post_seal = attempt["post"]["seal"]
    finally:
        returncode = recovery.terminate()
        recovery.close_pipes()
    require(returncode == 0, "recovery launcher did not stop cleanly")
    # launcher-stop.json is a signed envelope; reading its payload through the
    # launcher's verifier keeps the signature check instead of trusting the raw
    # file shape.
    configuration = json.loads((run_directory / "platform.json").read_text())["owned_stop_proof"]
    stop = dev.read_signed_private_at(run_directory / "launcher-stop.json", configuration,
                                      "launcher stop record")
    require(stop.get("outcome") == "clean", "recovery stop is not clean")
    authority_stage = next(stage for stage in stop["stages"] if stage.get("name") == "authority")
    require(authority_stage.get("joined") is True, "authority stage did not join")

    normal = Launcher(run_directory, arguments.listen, environment)
    try:
        connection = read_connection(run_directory)
        rows = read_probe(connection)
    finally:
        normal.terminate()
        normal.close_pipes()
    require(rows == [[identifier, body] for identifier, body in RECOVERY_PROBE_ROWS],
            "recovered rows do not match the acknowledged fixture")

    attempt_record = json.loads((latest_attempt(run_directory) / "attempt.json").read_text())
    result = {
        "version": 1,
        "fixture": {"ddl": RECOVERY_PROBE_DDL,
                    "rows": [[identifier, body] for identifier, body in RECOVERY_PROBE_ROWS]},
        "authority_pid_killed": killed_pid,
        "operations_before": before.get("operations"),
        "plan": {"decision": plan.get("decision"), "path": plan.get("path"),
                 "replay_policy": plan.get("replay_policy"),
                 "seal_verified": plan.get("seal_verified")},
        "attempt": {"number": attempt_record.get("attempt"),
                    "phase": attempt_record.get("phase"),
                    "readiness": attempt_record.get("readiness"),
                    "pre_seal_etag": pre_seal["etag"],
                    "post_seal_etag": post_seal["etag"],
                    "result": attempt_record.get("result")},
        "stop": {"outcome": stop.get("outcome"),
                 "authority_joined": authority_stage.get("joined")},
        "rows": rows,
        "passed": True,
    }
    descriptor = os.open(arguments.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    return result


def main():
    parser = argparse.ArgumentParser(description="Fresh N1 post-ready crash and --recover scenario")
    parser.add_argument("--run-dir", required=True, help="fresh empty real directory under /private/tmp")
    parser.add_argument("--rust", required=True, help="built peri-loom-v1 binary")
    parser.add_argument("--platform", required=True, help="built peri-platform binary")
    parser.add_argument("--listen", default="127.0.0.1:19443")
    parser.add_argument("--scratch", required=True, help="private directory for inspection scratch files")
    parser.add_argument("--output", required=True, help="new result JSON path")
    arguments = parser.parse_args()
    output = pathlib.Path(arguments.output).absolute()
    if output.exists() or output.is_symlink():
        parser.error("new output path required; refusing overwrite")
    try:
        result = run_scenario(arguments)
    except ScenarioError as error:
        print("scenario failed: " + str(error), file=sys.stderr)
        return 1
    print(json.dumps({"passed": result["passed"], "attempt": result["attempt"]["number"],
                      "decision": result["plan"]["decision"], "rows": result["rows"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
