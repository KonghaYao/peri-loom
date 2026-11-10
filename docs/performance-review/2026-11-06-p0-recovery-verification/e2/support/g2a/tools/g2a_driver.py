#!/usr/bin/env python3
"""Independent N1/N6 observation driver for the P0 post-ready recovery matrix.

The scenario steps are taken from the repository driver
(prototypes/v1/platform/tests/recovery-post-ready.py) by importing it. This
script adds only read-only observation points:

  * live seal bytes before the kill, after the kill and while the recovery
    authority is ready;
  * immutable copies of backend/authority/platform state for offline
    cross-checks with `peri-loom-v1 authority-verify` and
    `peri-platform recovery-inspect`;
  * an independent root -> branch -> WAL-index derivation in Python.

It never prints launch.json or connection.json and never copies their bytes
into the observation report.
"""

import argparse
import base64
import hashlib
import importlib.util
import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import time
import traceback

REPO = pathlib.Path("/Users/kk/code/peri-loom")
DRIVER = REPO / "prototypes/v1/platform/tests/recovery-post-ready.py"

_spec = importlib.util.spec_from_file_location("g2a_repo_driver", DRIVER)
n1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n1)
dev = n1.dev

SEAL_KEY = dev.LOCAL_SEAL_KEY
TOOL_ENV_NAMES = ("PATH", "HOME", "TMPDIR", "LANG", "TZ")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_path(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def tool_environment():
    return {name: os.environ[name] for name in TOOL_ENV_NAMES if name in os.environ}


def read_object_envelopes(backend):
    objects = {}
    for path in sorted(pathlib.Path(backend).glob("*.obj")):
        raw = path.read_bytes()
        try:
            envelope = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(envelope, dict) or not isinstance(envelope.get("key"), str):
            continue
        objects[envelope["key"]] = {
            "file": path.name,
            "raw": raw,
            "envelope": envelope,
            "payload": base64.b64decode(envelope["bytes"]),
        }
    return objects


def seal_objects(run_directory):
    found = []
    for key, entry in read_object_envelopes(pathlib.Path(run_directory) / "backend").items():
        if key != SEAL_KEY:
            continue
        payload = entry["payload"]
        record = json.loads(payload)
        found.append({
            "file": entry["file"],
            "etag": entry["envelope"].get("etag"),
            "envelope_checksum": entry["envelope"].get("checksum"),
            "envelope_sha256": sha256_bytes(entry["raw"]),
            "payload_sha256": sha256_bytes(payload),
            "record": record,
        })
    return found


def single_seal(run_directory):
    seals = seal_objects(run_directory)
    if len(seals) != 1:
        return {"count": len(seals), "seals": seals}
    return seals[0]


def marker_bytes(run_directory):
    path = pathlib.Path(run_directory) / "authority/authority.lock"
    if not path.is_file():
        return None
    return path.read_bytes().decode("utf-8", "replace").strip()


def snapshot(run_directory, destination, parts=("backend", "authority", "platform", "audit")):
    destination = pathlib.Path(destination)
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(mode=0o700)
    copied = {}
    for name in parts:
        source = pathlib.Path(run_directory) / name
        if not source.exists():
            continue
        target = destination / name
        shutil.copytree(source, target, symlinks=True)
        copied[name] = str(target)
    return copied


def run_tool(arguments, out_path):
    if pathlib.Path(out_path).exists():
        pathlib.Path(out_path).unlink()
    completed = subprocess.run(arguments, capture_output=True, text=True, timeout=300,
                               env=tool_environment())
    report = None
    if pathlib.Path(out_path).is_file():
        report = json.loads(pathlib.Path(out_path).read_bytes())
    return {
        "argv": [str(item) for item in arguments],
        "exit_code": completed.returncode,
        "stderr_tail": (completed.stderr or "").strip()[-2000:],
        "report": report,
    }


def verify_store(rust_binary, work, label, backend, state_directory):
    out = pathlib.Path(work) / (label + "-verify.json")
    return run_tool([str(rust_binary), "authority-verify", "--store", str(backend),
                     "--state-dir", str(state_directory), "--out", str(out)], out)


def inspect_platform(platform_binary, work, label, state_directory):
    out = pathlib.Path(work) / (label + "-inspect.json")
    return run_tool([str(platform_binary), "recovery-inspect", "--state-dir", str(state_directory),
                     "--out", str(out)], out)


def wal_index_facts(backend):
    """Follow root -> branches.main.wal -> authority/blobs/<blob> and decode
    the index commit without using the Rust verifier."""
    objects = read_object_envelopes(backend)
    roots = [key for key in objects if key.endswith("/authority/root")]
    if len(roots) != 1:
        raise RuntimeError("expected exactly one authority root, found %r" % (roots,))
    root_key = roots[0]
    prefix = root_key[: -len("/authority/root")]
    root_envelope = json.loads(objects[root_key]["payload"])
    root = root_envelope["root"]
    branch = root["branches"]["main"]
    wal_entry = branch["wal"]
    blob_key = prefix + "/authority/blobs/" + wal_entry["blob"]
    if blob_key not in objects:
        raise RuntimeError("wal index blob %s is missing" % blob_key)
    index_bytes = objects[blob_key]["payload"]
    index = json.loads(index_bytes)
    commit = index.get("commit")
    return {
        "root_key": root_key,
        "root_revision": root["revision"],
        "root_checksum": root_envelope.get("checksum"),
        "wal_entry": wal_entry,
        "wal_index_key": blob_key,
        "wal_index_sha256": sha256_bytes(index_bytes),
        "commit": commit,
        "commit_lsn": commit["lsn"] if commit else 0,
        "frame_count": commit["position"]["frame_count"] if commit else 0,
        "entry_count": index.get("entry_count", len(index.get("entries", []))),
        "last_lsn": index.get("last_lsn"),
    }


def stop_configuration(run_directory):
    return json.loads((pathlib.Path(run_directory) / "platform.json").read_text())["owned_stop_proof"]


def read_stop_record(run_directory):
    configuration = stop_configuration(run_directory)
    return dev.read_signed_private_at(pathlib.Path(run_directory) / "launcher-stop.json",
                                      configuration, "launcher stop record")


def read_startup_intent(run_directory):
    configuration = stop_configuration(run_directory)
    return dev.read_signed_private_at(pathlib.Path(run_directory) / "launcher-startup-attempt.json",
                                      configuration, "startup attempt intent")


def process_argv(pid):
    completed = subprocess.run(["ps", "-ww", "-p", str(pid), "-o", "command="],
                               capture_output=True, text=True)
    if completed.returncode != 0:
        return None
    text = completed.stdout.strip()
    return text or None


def process_state(pid):
    completed = subprocess.run(["ps", "-p", str(pid), "-o", "stat="],
                               capture_output=True, text=True)
    if completed.returncode != 0:
        return None
    return completed.stdout.strip() or None


def process_alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def attempt_files(run_directory, number=None):
    root = pathlib.Path(run_directory) / "recovery"
    attempts = sorted(entry for entry in root.iterdir()
                      if entry.is_dir() and entry.name.startswith("attempt-"))
    if not attempts:
        return None
    chosen = attempts[-1] if number is None else root / ("attempt-%04d" % number)
    if not chosen.is_dir():
        return None
    result = {"directory": chosen.name}
    for name in ("attempt.json", "plan.json", "evidence.json", "storage.json", "platform.json"):
        path = chosen / name
        if path.is_file():
            result[name[:-5]] = json.loads(path.read_bytes())
    return result


def launcher_environment(rust_binary, platform_binary):
    return n1.launcher_environment(rust_binary, platform_binary)


def wait_terminal(platform_binary, run_directory, scratch):
    return n1.wait_for_terminal_operations(platform_binary, run_directory, scratch)


def launcher_ready_event(launcher):
    return dict(launcher.ready) if launcher.ready else None


def kill_authority_from_topology(run_directory):
    return n1.kill_authority(run_directory)


def finish_launcher(launcher, timeout=120):
    try:
        code = launcher.process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        launcher.process.kill()
        code = launcher.process.wait(timeout=30)
    stderr = ""
    if launcher.process.stderr is not None:
        try:
            stderr = launcher.process.stderr.read() or ""
        except Exception:
            stderr = ""
    launcher.close_pipes()
    return {"exit_code": code, "stderr_tail": stderr.strip()[-2000:]}


def compare_nested(expected, actual, prefix="", out=None):
    """Collect equal/unequal leaf comparisons for dict-heavy facts."""
    if out is None:
        out = []
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key in sorted(set(expected) | set(actual)):
            compare_nested(expected.get(key), actual.get(key), prefix + "/" + str(key), out)
    elif isinstance(expected, list) and isinstance(actual, list) and len(expected) == len(actual):
        for index, (left, right) in enumerate(zip(expected, actual)):
            compare_nested(left, right, prefix + "/%d" % index, out)
    else:
        out.append({"path": prefix, "expected": expected, "actual": actual,
                    "equal": expected == actual})
    return out


def collect_checks(observations, work):
    checks = {}

    def record(name, ok, detail):
        checks[name] = {"ok": bool(ok), "detail": detail}

    crash = observations.get("crash", {})
    ready = observations.get("ready", {})
    stopped = observations.get("stopped", {})
    attempt1 = observations.get("attempt1", {}) or {}
    attempt_record = attempt1.get("attempt", {})
    plan = attempt1.get("plan", {})
    storage = attempt1.get("storage", {})
    platform = attempt1.get("platform", {})
    evidence = attempt1.get("evidence", {})
    pre = attempt_record.get("pre") or {}
    post = attempt_record.get("post") or {}
    crash_seal = crash.get("seal") or {}
    crash_verify = (crash.get("verify") or {}).get("report") or {}
    crash_inspect = (crash.get("inspect") or {}).get("report") or {}
    ready_seal = ready.get("seal") or {}
    ready_verify = (ready.get("verify") or {}).get("report") or {}
    wal = crash.get("wal_index") or {}

    record("plan.decision", plan.get("decision") == "start_restricted", plan.get("decision"))
    record("plan.path", plan.get("path") == "post_ready_crash", plan.get("path"))
    record("plan.replay_policy", plan.get("replay_policy") == "never", plan.get("replay_policy"))
    record("plan.seal_verified", plan.get("seal_verified") is True, plan.get("seal_verified"))
    record("plan.decision_detail", (plan.get("decision_detail") or {}).get("decision") == "start_restricted",
           (plan.get("decision_detail") or {}).get("decision"))

    record("attempt1.kind", attempt_record.get("kind") == "launcher_recovery_attempt",
           attempt_record.get("kind"))
    record("attempt1.final_phase", attempt_record.get("phase") == "stopped", attempt_record.get("phase"))
    record("attempt1.final_result", (attempt_record.get("result") or {}).get("outcome") == "clean",
           attempt_record.get("result"))
    run_directory = pathlib.Path(observations.get("run_directory") or "")
    attempt_directory = run_directory / "recovery" / (attempt1.get("directory") or "attempt-0001")
    evidence_path = attempt_directory / "evidence.json"
    plan_path = attempt_directory / "plan.json"
    attempted_hashes = observations.get("recovery_stop_hashes") or {}
    record("attempt1.evidence_sha256_binding",
           evidence_path.is_file()
           and attempt_record.get("evidence_sha256") == sha256_path(evidence_path),
           attempt_record.get("evidence_sha256"))
    record("attempt1.plan_sha256_binding",
           plan_path.is_file()
           and attempt_record.get("plan_sha256") == sha256_path(plan_path),
           attempt_record.get("plan_sha256"))
    record("attempt1.terminal_sha256_binding",
           (attempt_record.get("result") or {}).get("terminal_sha256")
           == attempted_hashes.get("terminal_sha256"),
           [(attempt_record.get("result") or {}).get("terminal_sha256"),
            attempted_hashes.get("terminal_sha256")])
    record("attempt1.stop_sha256_binding",
           (attempt_record.get("result") or {}).get("stop_sha256")
           == attempted_hashes.get("stop_sha256"),
           [(attempt_record.get("result") or {}).get("stop_sha256"),
            attempted_hashes.get("stop_sha256")])
    record("evidence.previous_authority_equals_pre_seal",
           (evidence.get("previous_authority") or {}) == {
               "owner": pre.get("seal", {}).get("owner"),
               "etag": pre.get("seal", {}).get("etag")},
           [evidence.get("previous_authority"), pre.get("seal")])
    record("evidence.local_process_equals_pre_authority",
           (evidence.get("local_process") or {}) == (pre.get("authority") or {}),
           [evidence.get("local_process"), pre.get("authority")])
    record("evidence.operations_known_unknown",
           (evidence.get("operations") or {}).get("known") == pre.get("known")
           and (evidence.get("operations") or {}).get("unknown") == pre.get("unknown") == [],
           {"known_equal": (evidence.get("operations") or {}).get("known") == pre.get("known"),
            "unknown": (evidence.get("operations") or {}).get("unknown")})

    record("storage.failure_null", storage.get("failure") is None, storage.get("failure"))
    record("storage.wal.receipts_verified", (storage.get("wal") or {}).get("receipts_verified") is True,
           (storage.get("wal") or {}).get("receipts_verified"))
    record("storage.counts.objects", (storage.get("counts") or {}).get("objects_verified", 0) > 0,
           (storage.get("counts") or {}).get("objects_verified"))

    record("storage_digest.attempt_vs_evidence",
           pre.get("storage_digest") == evidence.get("storage_digest"),
           [pre.get("storage_digest"), evidence.get("storage_digest")])
    record("storage_digest.attempt_vs_storage",
           pre.get("storage_digest") == storage.get("storage_digest"),
           [pre.get("storage_digest"), storage.get("storage_digest")])
    record("storage_digest.independent_verify_vs_attempt",
           crash_verify.get("storage_digest") == storage.get("storage_digest"),
           [crash_verify.get("storage_digest"), storage.get("storage_digest")])
    record("storage_digest.self_binding",
           dev.canonical_sha256({key: value for key, value in crash_verify.items()
                                 if key not in ("storage_digest", "failure")})
           == crash_verify.get("storage_digest"),
           crash_verify.get("storage_digest"))

    record("wal.commit_lsn_index",
           (storage.get("wal") or {}).get("commit_lsn") == wal.get("commit_lsn"),
           [ (storage.get("wal") or {}).get("commit_lsn"), wal.get("commit_lsn")])
    record("wal.frame_count_index",
           (storage.get("wal") or {}).get("frame_count") == wal.get("frame_count"),
           [ (storage.get("wal") or {}).get("frame_count"), wal.get("frame_count")])
    record("wal.index_checksum_index",
           (storage.get("wal") or {}).get("index_checksum") == (wal.get("wal_entry") or {}).get("hash"),
           [ (storage.get("wal") or {}).get("index_checksum"), (wal.get("wal_entry") or {}).get("hash")])
    record("wal.commit_nonzero", (wal.get("commit_lsn") or 0) >= 1, wal.get("commit_lsn"))
    record("storage.root_revision_index",
           (storage.get("root") or {}).get("revision") == wal.get("root_revision"),
           [ (storage.get("root") or {}).get("revision"), wal.get("root_revision")])
    record("storage.root_checksum_index",
           (storage.get("root") or {}).get("checksum") == wal.get("root_checksum"),
           [ (storage.get("root") or {}).get("checksum"), wal.get("root_checksum")])

    record("platform.failure_null", platform.get("failure") is None, platform.get("failure"))
    record("platform.independent_vs_attempt",
           compare_nested(platform, crash_inspect, out=[]) and
           all(item["equal"] for item in compare_nested(platform, crash_inspect, out=[])),
           [item for item in compare_nested(platform, crash_inspect, out=[]) if not item["equal"]][:6])
    record("operations.known_vs_pre",
           (platform.get("operations") or {}).get("known") == pre.get("known"),
           [len((platform.get("operations") or {}).get("known") or []), len(pre.get("known") or [])])
    record("operations.unknown",
           (platform.get("operations") or {}).get("unknown") == [] == pre.get("unknown"),
           [(platform.get("operations") or {}).get("unknown"), pre.get("unknown")])
    record("operations.total_terminal",
           (platform.get("operations") or {}).get("total") == 5
           and (platform.get("operations") or {}).get("terminal") == 5
           and (platform.get("operations") or {}).get("pending") == 0,
           {key: (platform.get("operations") or {}).get(key) for key in ("total", "terminal", "pending")})
    record("operations.terminal_sha256_evidence",
           (platform.get("operations") or {}).get("terminal_sha256")
           == (evidence.get("operations") or {}).get("terminal_sha256"),
           [(platform.get("operations") or {}).get("terminal_sha256"),
            (evidence.get("operations") or {}).get("terminal_sha256")])
    post_inspect = (observations.get("post_recovery") or {}).get("inspect") or {}
    post_report = post_inspect.get("report") or {}
    record("operations.terminal_sha256_recovered_view",
           (post_report.get("operations") or {}).get("terminal_sha256")
           == (platform.get("operations") or {}).get("terminal_sha256"),
           [(post_report.get("operations") or {}).get("terminal_sha256"),
            (platform.get("operations") or {}).get("terminal_sha256")])

    record("seal.pre_etag_crash",
           pre.get("seal", {}).get("etag") == crash_seal.get("etag"),
           [pre.get("seal", {}).get("etag"), crash_seal.get("etag")])
    record("seal.pre_owner_crash",
           pre.get("seal", {}).get("owner") == (crash_seal.get("record") or {}).get("owner"),
           [pre.get("seal", {}).get("owner"), (crash_seal.get("record") or {}).get("owner")])
    record("seal.pre_sha256_crash",
           pre.get("seal", {}).get("sha256") == crash_seal.get("payload_sha256"),
           [pre.get("seal", {}).get("sha256"), crash_seal.get("payload_sha256")])
    record("seal.post_differs_from_pre",
           post.get("seal", {}).get("etag") != pre.get("seal", {}).get("etag"),
           [post.get("seal", {}).get("etag"), pre.get("seal", {}).get("etag")])
    record("seal.post_etag_ready_live",
           post.get("seal", {}).get("etag") == ready_seal.get("etag"),
           [post.get("seal", {}).get("etag"), ready_seal.get("etag")])
    record("seal.post_owner_ready_live",
           post.get("seal", {}).get("owner") == (ready_seal.get("record") or {}).get("owner"),
           [post.get("seal", {}).get("owner"), (ready_seal.get("record") or {}).get("owner")])
    record("seal.post_sha256_ready_live",
           post.get("seal", {}).get("sha256") == ready_seal.get("payload_sha256"),
           [post.get("seal", {}).get("sha256"), ready_seal.get("payload_sha256")])
    record("seal.post_root_ready_verify",
           post.get("root", {}).get("revision") == (ready_verify.get("root") or {}).get("revision")
           and post.get("root", {}).get("checksum") == (ready_verify.get("root") or {}).get("checksum")
           and post.get("seal", {}).get("owner") == (ready_verify.get("seal") or {}).get("owner")
           and post.get("seal", {}).get("etag") == (ready_verify.get("seal") or {}).get("etag")
           and post.get("seal", {}).get("sha256") == (ready_verify.get("seal") or {}).get("sha256"),
           {"attempt": {"seal": post.get("seal"), "root": post.get("root")},
            "independent": {"seal": ready_verify.get("seal"), "root": ready_verify.get("root")}})

    stop = observations.get("stop") or {}
    authority_stage = None
    for stage in stop.get("stages") or []:
        if stage.get("name") == "authority":
            authority_stage = stage
    record("stop.outcome_clean", stop.get("outcome") == "clean", stop.get("outcome"))
    record("stop.authority_joined", (authority_stage or {}).get("joined") is True,
           (authority_stage or {}).get("joined"))
    record("stop.authority_exit_zero", (authority_stage or {}).get("exit_code") == 0,
           (authority_stage or {}).get("exit_code"))

    lock = observations.get("locks") or {}
    record("lock.ready_dirty_before_kill", lock.get("ready_before_kill") == "dirty", lock.get("ready_before_kill"))
    record("lock.crash_dirty", lock.get("crash") == "dirty", lock.get("crash"))
    record("lock.recovery_ready_dirty", lock.get("recovery_ready") == "dirty", lock.get("recovery_ready"))
    record("lock.recovery_stopped_clean", lock.get("recovery_stopped") == "clean", lock.get("recovery_stopped"))
    record("lock.normal_ready_dirty", lock.get("normal_ready") == "dirty", lock.get("normal_ready"))
    record("lock.normal_stopped_clean", lock.get("normal_stopped") == "clean", lock.get("normal_stopped"))

    crash_audit = crash_inspect.get("audit") or {}
    post_audit = post_report.get("audit") or {}
    record("audit.crash_verified", crash_audit.get("verified") is True, crash_audit)
    record("audit.crash_records_positive", (crash_audit.get("records") or 0) > 0, crash_audit.get("records"))
    record("audit.recovery_verified", post_audit.get("verified") is True, post_audit)
    record("audit.recovery_records_not_shrunk",
           (post_audit.get("records") or 0) >= (crash_audit.get("records") or 0),
           [crash_audit.get("records"), post_audit.get("records")])

    rows = observations.get("rows")
    record("rows.read_back", rows == [[1, "ack-before-crash"], [2, "second-row"]], rows)
    return checks


def observe_n1(arguments):
    run_directory = pathlib.Path(arguments.run_dir)
    work = pathlib.Path(arguments.work)
    work.mkdir(parents=True, exist_ok=True)
    scratch = pathlib.Path(arguments.scratch)
    scratch.mkdir(parents=True, exist_ok=True)
    environment = launcher_environment(arguments.rust, arguments.platform)
    platform_binary = pathlib.Path(arguments.platform).resolve(strict=True)
    observations = {"mode": "n1", "run_directory": str(run_directory), "listen": arguments.listen,
                    "rust": str(pathlib.Path(arguments.rust).resolve(strict=True)),
                    "platform": str(platform_binary),
                    "rust_sha256": sha256_path(pathlib.Path(arguments.rust).resolve(strict=True)),
                    "platform_sha256": sha256_path(platform_binary),
                    "locks": {}}

    setup = n1.Launcher(run_directory, arguments.listen, environment)
    observations["initial_ready"] = launcher_ready_event(setup)
    observations["initial_seal_after_ready"] = single_seal(run_directory)
    connection = n1.read_connection(run_directory)
    n1.write_probe(connection)
    before = wait_terminal(platform_binary, run_directory, scratch)
    observations["operations_before"] = before.get("operations")
    observations["locks"]["ready_before_kill"] = marker_bytes(run_directory)
    observations["seal_before_kill"] = single_seal(run_directory)
    topology = json.loads((run_directory / "topology.json").read_text())
    killed_pid = topology["processes"]["authority"]["pid"]
    killed_argv = process_argv(killed_pid)
    kill_authority_from_topology(run_directory)
    setup_result = finish_launcher(setup)
    observations["kill"] = {"pid": killed_pid, "argv": killed_argv,
                            "alive_after_kill": process_alive(killed_pid),
                            "launcher": setup_result}
    observations["locks"]["crash"] = marker_bytes(run_directory)
    observations["seal_after_kill"] = single_seal(run_directory)
    snapshot(run_directory, work / "crash")
    crash = {
        "seal": single_seal(work / "crash"),
        "verify": verify_store(arguments.rust, work, "crash", work / "crash/backend",
                               work / "crash/authority"),
        "inspect": inspect_platform(platform_binary, work, "crash", work / "crash/platform"),
    }
    try:
        crash["wal_index"] = wal_index_facts(work / "crash/backend")
    except Exception as error:
        crash["wal_index_error"] = repr(error)
    observations["crash"] = crash

    recovery = n1.Launcher(run_directory, arguments.listen, environment, recover=True)
    observations["recovery_ready"] = launcher_ready_event(recovery)
    observations["locks"]["recovery_ready"] = marker_bytes(run_directory)
    observations["seal_recovery_ready"] = single_seal(run_directory)
    snapshot(run_directory, work / "ready", parts=("backend", "authority"))
    observations["ready"] = {
        "seal": single_seal(run_directory),
        "verify": verify_store(arguments.rust, work, "ready", work / "ready/backend",
                               work / "ready/authority"),
    }
    observations["attempt1_ready"] = attempt_files(run_directory, 1)
    observations["attempt1"] = attempt_files(run_directory, 1)
    recovery_code = recovery.terminate(timeout=90)
    recovery.close_pipes()
    observations["recovery_launcher_exit"] = recovery_code
    stop_file = run_directory / "launcher-stop.json"
    terminal_file = run_directory / "launcher-terminal.json"
    observations["recovery_stop_hashes"] = {
        "stop_sha256": sha256_path(stop_file) if stop_file.is_file() else None,
        "terminal_sha256": sha256_path(terminal_file) if terminal_file.is_file() else None,
    }
    observations["locks"]["recovery_stopped"] = marker_bytes(run_directory)
    observations["seal_recovery_stopped"] = single_seal(run_directory)
    observations["attempt1_final"] = attempt_files(run_directory, 1)
    try:
        observations["stop"] = read_stop_record(run_directory)
    except Exception as error:
        observations["stop_error"] = repr(error)
    snapshot(run_directory, work / "post-recovery")
    observations["post_recovery"] = {
        "seal": single_seal(work / "post-recovery"),
        "verify": verify_store(arguments.rust, work, "post-recovery",
                               work / "post-recovery/backend", work / "post-recovery/authority"),
        "inspect": inspect_platform(platform_binary, work, "post-recovery",
                                    work / "post-recovery/platform"),
    }

    normal = n1.Launcher(run_directory, arguments.listen, environment)
    observations["normal_ready"] = launcher_ready_event(normal)
    observations["locks"]["normal_ready"] = marker_bytes(run_directory)
    try:
        observations["rows"] = n1.read_probe(n1.read_connection(run_directory))
    finally:
        observations["normal_exit"] = normal.terminate(timeout=90)
        normal.close_pipes()
    observations["locks"]["normal_stopped"] = marker_bytes(run_directory)
    observations["seal_normal_stopped"] = single_seal(run_directory)
    attempt_n = attempt_files(run_directory, 1)
    if attempt_n:
        observations["attempt1"] = {**observations.get("attempt1", {}), **attempt_n}
    observations["checks"] = collect_checks(observations, work)
    return observations


def observe_n6(arguments):
    run_directory = pathlib.Path(arguments.run_dir)
    work = pathlib.Path(arguments.work)
    work.mkdir(parents=True, exist_ok=True)
    scratch = pathlib.Path(arguments.scratch)
    scratch.mkdir(parents=True, exist_ok=True)
    environment = launcher_environment(arguments.rust, arguments.platform)
    platform_binary = pathlib.Path(arguments.platform).resolve(strict=True)
    observations = {"mode": "n6", "run_directory": str(run_directory), "listen": arguments.listen,
                    "rust": str(pathlib.Path(arguments.rust).resolve(strict=True)),
                    "platform": str(platform_binary),
                    "rust_sha256": sha256_path(pathlib.Path(arguments.rust).resolve(strict=True)),
                    "platform_sha256": sha256_path(platform_binary),
                    "locks": {}}

    # Phase 1: build the post-ready crash volume exactly like N1.
    setup = n1.Launcher(run_directory, arguments.listen, environment)
    observations["initial_ready"] = launcher_ready_event(setup)
    connection = n1.read_connection(run_directory)
    n1.write_probe(connection)
    wait_terminal(platform_binary, run_directory, scratch)
    observations["locks"]["ready_before_kill"] = marker_bytes(run_directory)
    topology = json.loads((run_directory / "topology.json").read_text())
    killed_pid = topology["processes"]["authority"]["pid"]
    killed_argv = process_argv(killed_pid)
    kill_authority_from_topology(run_directory)
    setup_result = finish_launcher(setup)
    observations["kill_initial"] = {"pid": killed_pid, "argv": killed_argv,
                                    "alive_after_kill": process_alive(killed_pid),
                                    "launcher": setup_result}
    observations["locks"]["crash"] = marker_bytes(run_directory)
    snapshot(run_directory, work / "crash")
    crash_inspect = inspect_platform(platform_binary, work, "crash", work / "crash/platform")
    crash_verify = verify_store(arguments.rust, work, "crash", work / "crash/backend",
                                work / "crash/authority")
    observations["crash"] = {"seal": single_seal(work / "crash"), "inspect": crash_inspect,
                             "verify": crash_verify}

    # Phase 2: recovery attempt 1 reaches ready, then the authority is SIGKILLed.
    recovery1 = n1.Launcher(run_directory, arguments.listen, environment, recover=True)
    ready_event = launcher_ready_event(recovery1)
    observations["recovery1_ready"] = ready_event
    observations["locks"]["recovery1_ready"] = marker_bytes(run_directory)
    observations["seal_recovery1_ready"] = single_seal(run_directory)
    observations["attempt1_ready"] = attempt_files(run_directory, 1)
    snapshot(run_directory, work / "recovery1-ready", parts=("backend", "authority"))
    observations["recovery1_ready_verify"] = verify_store(
        arguments.rust, work, "recovery1-ready", work / "recovery1-ready/backend",
        work / "recovery1-ready/authority")

    intent = read_startup_intent(run_directory)
    authority_pid = (intent.get("pids") or {}).get("authority")
    authority_command = (intent.get("commands") or {}).get("authority")
    live_argv = process_argv(authority_pid) if isinstance(authority_pid, int) else None
    observations["recovery_authority"] = {
        "pid": authority_pid,
        "recorded_command": authority_command,
        "argv_sha256_expected": dev.argv_sha256(authority_command) if authority_command else None,
        "ps_argv": live_argv,
        "alive_before_kill": process_alive(authority_pid) if isinstance(authority_pid, int) else None,
        "ready_line_seen": bool(ready_event and ready_event.get("ready") is True),
        "killed_at_unix": time.time(),
    }
    if not isinstance(authority_pid, int) or not process_alive(authority_pid):
        raise RuntimeError("recovery authority pid is missing or already dead")
    os.kill(authority_pid, signal.SIGKILL)
    time.sleep(0.2)
    observations["recovery_authority"]["ps_state_after_kill"] = process_state(authority_pid)
    observations["recovery_authority"]["alive_after_kill"] = process_alive(authority_pid)
    recovery1_result = finish_launcher(recovery1)
    observations["recovery_authority"]["alive_after_join"] = process_alive(authority_pid)
    observations["recovery1_launcher"] = recovery1_result
    observations["locks"]["recovery1_failed"] = marker_bytes(run_directory)
    observations["seal_after_recovery1_kill"] = single_seal(run_directory)
    observations["attempt1_failed"] = attempt_files(run_directory, 1)
    try:
        observations["stop_after_recovery1"] = read_stop_record(run_directory)
    except Exception as error:
        observations["stop_after_recovery1_error"] = repr(error)
    snapshot(run_directory, work / "post-recovery1-kill")
    observations["post_recovery1"] = {
        "seal": single_seal(work / "post-recovery1-kill"),
        "inspect": inspect_platform(platform_binary, work, "post-recovery1",
                                    work / "post-recovery1-kill/platform"),
        "verify": verify_store(arguments.rust, work, "post-recovery1",
                               work / "post-recovery1-kill/backend",
                               work / "post-recovery1-kill/authority"),
    }

    # Phase 3: a new attempt must read the current live seal and start or refuse explicitly.
    seal_before_attempt2 = single_seal(run_directory)
    observations["seal_before_attempt2"] = seal_before_attempt2
    attempt2_error = None
    recovery2 = None
    try:
        recovery2 = n1.Launcher(run_directory, arguments.listen, environment, recover=True)
        observations["recovery2_ready"] = launcher_ready_event(recovery2)
        observations["locks"]["recovery2_ready"] = marker_bytes(run_directory)
        observations["seal_recovery2_ready"] = single_seal(run_directory)
        observations["attempt2"] = attempt_files(run_directory, 2)
        snapshot(run_directory, work / "recovery2-ready", parts=("backend", "authority", "platform", "audit"))
        observations["recovery2_ready_verify"] = verify_store(
            arguments.rust, work, "recovery2-ready", work / "recovery2-ready/backend",
            work / "recovery2-ready/authority")
        observations["recovery2_ready_inspect"] = inspect_platform(
            platform_binary, work, "recovery2-ready", work / "recovery2-ready/platform")
        observations["recovery2_exit"] = recovery2.terminate(timeout=90)
        recovery2.close_pipes()
        observations["locks"]["recovery2_stopped"] = marker_bytes(run_directory)
        observations["seal_recovery2_stopped"] = single_seal(run_directory)
        observations["attempt2_final"] = attempt_files(run_directory, 2)
        try:
            observations["stop_recovery2"] = read_stop_record(run_directory)
        except Exception as error:
            observations["stop_recovery2_error"] = repr(error)
    except Exception as error:
        attempt2_error = error
        observations["recovery2_error"] = {"type": type(error).__name__, "message": str(error)[:4000]}
        if recovery2 is not None:
            observations["recovery2_launcher"] = finish_launcher(recovery2)
        observations["attempt2"] = attempt_files(run_directory, 2)
        try:
            observations["stop_after_attempt2_failure"] = read_stop_record(run_directory)
        except Exception as stop_error:
            observations["stop_after_attempt2_failure_error"] = repr(stop_error)
    observations["recovery2_failed"] = attempt2_error is not None
    snapshot(run_directory, work / "post-attempt2")

    # Optional normal restart to confirm the volume is still readable after N6.
    if not observations["recovery2_failed"]:
        normal = n1.Launcher(run_directory, arguments.listen, environment)
        observations["normal_ready"] = launcher_ready_event(normal)
        try:
            observations["rows"] = n1.read_probe(n1.read_connection(run_directory))
        finally:
            observations["normal_exit"] = normal.terminate(timeout=90)
            normal.close_pipes()
        observations["locks"]["normal_stopped"] = marker_bytes(run_directory)

    observations["checks"] = collect_n6_checks(observations)
    return observations


def collect_n6_checks(observations):
    checks = {}

    def record(name, ok, detail):
        checks[name] = {"ok": bool(ok), "detail": detail}

    crash = observations.get("crash") or {}
    crash_inspect = (crash.get("inspect") or {}).get("report") or {}
    attempt1_ready = observations.get("attempt1_ready") or {}
    attempt1_record = attempt1_ready.get("attempt") or {}
    attempt1_failed = observations.get("attempt1_failed") or {}
    attempt1_failed_record = attempt1_failed.get("attempt") or {}
    ready_seal = observations.get("seal_recovery1_ready") or {}
    after_kill_seal = observations.get("seal_after_recovery1_kill") or {}
    before_attempt2_seal = observations.get("seal_before_attempt2") or {}
    recovery_authority = observations.get("recovery_authority") or {}
    stop_after = observations.get("stop_after_recovery1") or {}
    stage = None
    for item in stop_after.get("stages") or []:
        if item.get("name") == "authority":
            stage = item

    record("recovery1.ready_printed",
           bool((observations.get("recovery1_ready") or {}).get("ready") is True),
           observations.get("recovery1_ready"))
    record("recovery1.authority_pid", isinstance(recovery_authority.get("pid"), int),
           recovery_authority.get("pid"))
    record("recovery1.listens_argv_matches_intent",
           bool(recovery_authority.get("ps_argv") and recovery_authority.get("recorded_command")
                and all(part in recovery_authority["ps_argv"]
                        for part in recovery_authority["recorded_command"])),
           {"recorded": recovery_authority.get("recorded_command"),
            "ps": recovery_authority.get("ps_argv")})
    record("recovery1.alive_before_kill", recovery_authority.get("alive_before_kill") is True,
           recovery_authority.get("alive_before_kill"))
    record("recovery1.dead_after_join", recovery_authority.get("alive_after_join") is False,
           {"after_kill": recovery_authority.get("alive_after_kill"),
            "ps_state_after_kill": recovery_authority.get("ps_state_after_kill"),
            "after_join": recovery_authority.get("alive_after_join")})
    record("recovery1.stop_authority_signal_killed", (stage or {}).get("exit_code") == -9,
           (stage or {}).get("exit_code"))
    record("recovery1.stop_authority_joined", (stage or {}).get("joined") is True,
           (stage or {}).get("joined"))
    record("recovery1.stop_outcome_unclean", stop_after.get("outcome") == "unclean",
           stop_after.get("outcome"))
    record("recovery1.launcher_failed",
           (observations.get("recovery1_launcher") or {}).get("exit_code") not in (0, None),
           (observations.get("recovery1_launcher") or {}).get("exit_code"))
    record("recovery1.attempt_phase_failed", attempt1_failed_record.get("phase") == "failed",
           attempt1_failed_record.get("phase"))
    record("recovery1.attempt_result_failed",
           (attempt1_failed_record.get("result") or {}).get("outcome") == "failed",
           attempt1_failed_record.get("result"))
    record("recovery1.attempt_post_seal_present",
           isinstance((attempt1_failed_record.get("post") or {}).get("seal"), dict),
           (attempt1_failed_record.get("post") or {}).get("seal"))
    record("seal_after_kill_equals_recovery1_post",
           (attempt1_failed_record.get("post") or {}).get("seal", {}).get("etag") == after_kill_seal.get("etag")
           and after_kill_seal.get("etag") == before_attempt2_seal.get("etag"),
           {"attempt1_post": (attempt1_failed_record.get("post") or {}).get("seal"),
            "after_kill_live": after_kill_seal, "before_attempt2_live": before_attempt2_seal})
    record("seal_before_attempt2_is_dirty",
           (before_attempt2_seal.get("record") or {}).get("clean") is False,
           before_attempt2_seal.get("record"))
    record("lock.recovery1_failed_dirty",
           (observations.get("locks") or {}).get("recovery1_failed") == "dirty",
           (observations.get("locks") or {}).get("recovery1_failed"))

    attempt2 = observations.get("attempt2") or {}
    attempt2_record = attempt2.get("attempt") or {}
    attempt2_pre = attempt2_record.get("pre") or {}
    attempt2_evidence = attempt2.get("evidence") or {}
    record("attempt2.exists", bool(attempt2), attempt2.get("directory") if attempt2 else None)
    record("attempt2.pre_seal_current_etag",
           attempt2_pre.get("seal", {}).get("etag") == before_attempt2_seal.get("etag"),
           [attempt2_pre.get("seal", {}).get("etag"), before_attempt2_seal.get("etag")])
    record("attempt2.pre_seal_current_owner",
           attempt2_pre.get("seal", {}).get("owner") == (before_attempt2_seal.get("record") or {}).get("owner"),
           [attempt2_pre.get("seal", {}).get("owner"), (before_attempt2_seal.get("record") or {}).get("owner")])
    record("attempt2.pre_seal_current_sha256",
           attempt2_pre.get("seal", {}).get("sha256") == before_attempt2_seal.get("payload_sha256"),
           [attempt2_pre.get("seal", {}).get("sha256"), before_attempt2_seal.get("payload_sha256")])
    record("attempt2.evidence_previous_authority",
           (attempt2_evidence.get("previous_authority") or {}) == {
               "owner": attempt2_pre.get("seal", {}).get("owner"),
               "etag": attempt2_pre.get("seal", {}).get("etag")},
           [attempt2_evidence.get("previous_authority"), attempt2_pre.get("seal")])
    record("attempt2.local_process_is_killed_authority",
           (attempt2_evidence.get("local_process") or {}).get("pid") == recovery_authority.get("pid")
           and (attempt2_evidence.get("local_process") or {}).get("joined") is True,
           [attempt2_evidence.get("local_process"), recovery_authority.get("pid")])
    record("attempt2.success",
           attempt2_record.get("phase") in ("authority_ready", "stopped"),
           {"phase": attempt2_record.get("phase"), "result": attempt2_record.get("result")})
    record("attempt2.plan_path",
           (attempt2.get("plan") or {}).get("path") == "post_ready_crash",
           (attempt2.get("plan") or {}).get("path"))
    record("attempt2.plan_decision",
           (attempt2.get("plan") or {}).get("decision") == "start_restricted",
           (attempt2.get("plan") or {}).get("decision"))
    attempt2_final = observations.get("attempt2_final") or {}
    final2_record = attempt2_final.get("attempt") or {}
    record("attempt2.final_phase", final2_record.get("phase") == "stopped", final2_record.get("phase"))
    record("attempt2.final_outcome_clean",
           (final2_record.get("result") or {}).get("outcome") == "clean",
           final2_record.get("result"))
    attempt1_evidence = observations.get("attempt1_failed", {}).get("evidence") or {}
    record("attempt2.evidence_not_reused",
           bool(attempt2.get("evidence"))
           and attempt2.get("evidence") != attempt1_evidence
           and (attempt2.get("evidence") or {}).get("previous_authority")
           == {"owner": before_attempt2_seal.get("record", {}).get("owner"),
               "etag": before_attempt2_seal.get("etag")},
           {"attempt1_previous_authority": attempt1_evidence.get("previous_authority"),
            "attempt2_previous_authority": (attempt2.get("evidence") or {}).get("previous_authority")})
    stop2 = observations.get("stop_recovery2") or {}
    stage2 = None
    for item in stop2.get("stages") or []:
        if item.get("name") == "authority":
            stage2 = item
    record("attempt2.stop_outcome_clean", stop2.get("outcome") == "clean", stop2.get("outcome"))
    record("attempt2.stop_authority_joined", (stage2 or {}).get("joined") is True,
           (stage2 or {}).get("joined"))

    post1 = observations.get("post_recovery1") or {}
    post1_inspect = (post1.get("inspect") or {}).get("report") or {}
    crash_operations = crash_inspect.get("operations") or {}
    post1_operations = post1_inspect.get("operations") or {}
    record("state.crash_inspect_verified",
           (crash_inspect.get("journal") or {}).get("verified") is True
           and (crash_inspect.get("audit") or {}).get("verified") is True,
           {"journal": crash_inspect.get("journal"), "audit": crash_inspect.get("audit")})
    record("state.post_recovery1_inspect_verified",
           (post1_inspect.get("journal") or {}).get("verified") is True
           and (post1_inspect.get("audit") or {}).get("verified") is True,
           {"journal": post1_inspect.get("journal"), "audit": post1_inspect.get("audit")})
    record("operations.post_recovery1_not_reclassified",
           crash_operations.get("known") == post1_operations.get("known")
           and crash_operations.get("unknown") == post1_operations.get("unknown") == []
           and crash_operations.get("terminal_sha256") == post1_operations.get("terminal_sha256"),
           {"known_equal": crash_operations.get("known") == post1_operations.get("known"),
            "unknown": [crash_operations.get("unknown"), post1_operations.get("unknown")],
            "terminal_sha256": [crash_operations.get("terminal_sha256"),
                                post1_operations.get("terminal_sha256")]})
    record("state.audit_head_not_rewritten",
           (post1_inspect.get("audit") or {}).get("records", 0)
           >= (crash_inspect.get("audit") or {}).get("records", 0),
           [ (crash_inspect.get("audit") or {}).get("records"),
             (post1_inspect.get("audit") or {}).get("records")])
    observations["state_summary"] = {
        "crash": {key: crash_inspect.get(key) for key in ("state", "journal", "operations", "audit")},
        "post_recovery1": {key: post1_inspect.get(key)
                           for key in ("state", "journal", "operations", "audit")},
    }
    rows = observations.get("rows")
    record("rows.after_n6", rows is None or rows == [[1, "ack-before-crash"], [2, "second-row"]], rows)
    return checks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("n1", "n6"))
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--rust", required=True)
    parser.add_argument("--platform", required=True)
    parser.add_argument("--listen", required=True)
    parser.add_argument("--scratch", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--output", required=True)
    arguments = parser.parse_args()
    output = pathlib.Path(arguments.output)
    if output.exists():
        parser.error("refusing to overwrite " + str(output))
    observations = None
    error = None
    try:
        observations = observe_n1(arguments) if arguments.mode == "n1" else observe_n6(arguments)
    except Exception as captured:
        error = captured
        observations = {"mode": arguments.mode, "fatal": {"type": type(captured).__name__,
                                                          "message": str(captured)[:6000],
                                                          "traceback": traceback.format_exc()[-6000:]}}
    observations["error"] = None if error is None else {"type": type(error).__name__,
                                                        "message": str(error)[:4000]}
    temporary = pathlib.Path(str(output) + ".tmp")
    with open(temporary, "w") as stream:
        json.dump(observations, stream, indent=2, sort_keys=True)
        stream.write("\n")
    os.replace(temporary, output)
    if error is not None:
        print("driver failed: %s: %s" % (type(error).__name__, error), file=sys.stderr)
        return 1
    failed = [name for name, value in (observations.get("checks") or {}).items() if not value["ok"]]
    print(json.dumps({"mode": arguments.mode, "checks": len(observations.get("checks") or {}),
                      "failed": failed}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
