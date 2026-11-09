#!/usr/bin/env python3
"""G0-3: revoke visibility, epoch semantics (3a/3b), multi-database granularity, seats.

Phase A runs with exactly one database so the controller's shared epoch counter cannot
advance between the revoke and the re-grant (controller/reconcile_grants.go:31-38 uses
`floor = max(metadata.Epoch, actual.Epoch, placement.Epoch)` — a second database created
before the re-grant would make the observed epoch `revoke + 2`, not `revoke + 1`).

Phase B then creates the second database and revokes *it*, checking that the untouched
database keeps its `ok` contribution and never gets a `revoked` line.
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import threading
import time
import uuid

sys.path.insert(0, '/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/gate0/scripts')
import g0lib as L  # noqa: E402

LABEL = "g03d"
RUN = pathlib.Path("/private/tmp/r84-stageA-exec/runs/g0-s3d")
PORT = 25087
DB1 = {"namespace": {"tenant": "local_default", "database": "demo"}, "branch": "main"}
DB2 = {"namespace": {"tenant": "local_default", "database": "second"}, "branch": "main"}

result = {"id": "G0-3", "started_utc": L.now_utc(), "run_dir": str(RUN), "port": PORT,
          "interval_ms": 50, "database_primary": DB1, "database_secondary": DB2}

stack = L.Stack(LABEL, RUN, PORT, pathlib.Path("/private/tmp/r84-stageA-exec/g0/diag-g03d"),
                L.BIN / "peri-loom-cand",
                {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "50",
                 "PERI_NATIVE_GATE_TRACE": "1", "PERI_HRANA_EXPERIMENTAL": "1"})
pathlib.Path("/private/tmp/r84-stageA-exec/g0/diag-g03d").mkdir(parents=True, exist_ok=True)
if not stack.launch():
    L.write_json(L.RAW / "g0-3-failure.json", {"launch": stack.document.get("launch")})
    print("STACK_FAILED")
    sys.exit(2)
result["stack"] = stack.document["stack"]
result["binaries"] = {"worker_sha256": stack.document["worker_sha256"],
                      "platform_sha256": stack.document["platform_sha256"]}

seed = stack.seed()
result["seed"] = seed
if seed["exit_code"] != 0:
    result["stop"] = stack.stop()
    L.write_json(L.RAW / "g0-3-failure.json", result)
    print("SEED_FAILED")
    sys.exit(2)

_, session1, open1, err1 = stack.open_session_id(DB1)
result["primary_open"] = {"status": open1, "session": bool(session1), "error": err1}
_, primary_read, _ = stack.query(session1, "SELECT count(*) FROM threads")
result["primary_read"] = primary_read

time.sleep(1.0)
_, authority_before, _ = stack.authority({"command": "get_database_state", "database": DB1})
epoch_before = ((authority_before or {}).get("result") or {}).get("epoch")
result["phase_a"] = {"authority_epoch_before": epoch_before, "authority_body": authority_before}

turns = {}


sample_file = open(L.RAW / "g0-3-samples.jsonl", "w")


def poll_worker(name: str, stop: threading.Event, sink: list):
    while not stop.is_set():
        _, body, error = stack.worker_state(name, timeout=5.0)
        entry = {"t_mono": time.monotonic(), "t_unix_ms": int(time.time() * 1000),
                 "worker": name, "error": error, "body": body}
        sink.append(entry)
        databases = []
        for item in (((body or {}).get("result") or {}).get("databases") or []):
            databases.append({"database": (item.get("database") or {}).get("namespace", {}).get("database"),
                              "mode": item.get("mode"), "remaining_ttl_ms": item.get("remaining_ttl_ms"),
                              "epoch": (item.get("binding") or {}).get("epoch")})
        sample_file.write(json.dumps({"t_mono": round(entry["t_mono"], 6),
                                      "t_unix_ms": entry["t_unix_ms"], "worker": name,
                                      "error": error, "databases": databases}) + "\n")
        if len(sink) > 200000:
            break


def collect_lines(tail, stop: threading.Event, sink: list):
    while not stop.is_set():
        for line in tail.new_lines():
            sink.append({"mono": time.monotonic(), "line": line})
        time.sleep(0.002)


lines_a, lines_b = [], []
tail_a = L.Tail(stack.logs["worker-a"])
tail_b = L.Tail(stack.logs["worker-b"])
tail_a.seek_end()
tail_b.seek_end()
stop_lines = threading.Event()
threading.Thread(target=collect_lines, args=(tail_a, stop_lines, lines_a), daemon=True).start()
threading.Thread(target=collect_lines, args=(tail_b, stop_lines, lines_b), daemon=True).start()

stop_poll = threading.Event()
samples = []
threading.Thread(target=poll_worker, args=("worker-a", stop_poll, samples), daemon=True).start()
time.sleep(0.3)

# ---------------------------------------------------------------- phase A: revoke demo
revoke_id = uuid.uuid4().hex
status, revoke_body, revoke_error = stack.authority(
    {"command": "revoke", "request": {"request_id": revoke_id, "database": DB1,
                                      "expected_epoch": epoch_before}}, request_id=revoke_id)
revoke_finished = time.monotonic()
result["phase_a"]["revoke"] = {"status": status, "body": revoke_body, "error": revoke_error,
                               "request_id": revoke_id}

deadline = time.monotonic() + 4.0
while time.monotonic() < deadline:
    if any("outcome=revoked" in item["line"] for item in lines_a):
        break
    time.sleep(0.002)
revoked_lines = [item for item in lines_a if "outcome=revoked" in item["line"]]
result["phase_a"]["revoked_line"] = {
    "count": len(revoked_lines), "first": revoked_lines[0] if revoked_lines else None,
    "latency_ms": round((revoked_lines[0]["mono"] - revoke_finished) * 1000, 2)
    if revoked_lines else None, "lines": revoked_lines[:5]}

summary_after = None
summary_deadline = time.monotonic() + 3.0
while time.monotonic() < summary_deadline and summary_after is None:
    for item in lines_a:
        parsed = L.parse_summary(item["line"])
        if parsed and parsed["revoked"] >= 1:
            summary_after = dict(parsed, mono=item["mono"])
            break
    time.sleep(0.002)
result["phase_a"]["summary_after_revoke"] = summary_after

# 3b: the request-driven re-grant
wake_started = time.monotonic()
wake_status, wake_body, wake_error = stack.open_session(DB1)
result["phase_a"]["wake_open"] = {"status": wake_status, "body": wake_body, "error": wake_error}
wake_session = ((wake_body or {}).get("result") or {}).get("session")

regrant = None
regrant_deadline = time.monotonic() + 15.0
while time.monotonic() < regrant_deadline and regrant is None:
    for sample in samples:
        for entry in (((sample.get("body") or {}).get("result") or {}).get("databases") or []):
            if (entry.get("database") or {}).get("namespace", {}).get("database") != "demo":
                continue
            if (entry.get("binding") or {}).get("epoch") == (epoch_before or 0) + 1:
                regrant = {"t_mono": sample["t_mono"], "entry": entry}
                break
    time.sleep(0.01)
result["phase_a"]["regrant"] = regrant
result["phase_a"]["regrant_seconds"] = round(time.monotonic() - wake_started, 3)

# 3a: a sample with mode=revoked, ttl=0 and the pre-revoke epoch
obs_3a = None
for sample in samples:
    for entry in (((sample.get("body") or {}).get("result") or {}).get("databases") or []):
        if (entry.get("database") or {}).get("namespace", {}).get("database") != "demo":
            continue
        if entry.get("mode") == "revoked" and entry.get("remaining_ttl_ms") == 0 \
                and (entry.get("binding") or {}).get("epoch") == epoch_before:
            obs_3a = {"t_mono": sample["t_mono"], "entry": entry}
            break
    if obs_3a:
        break
result["phase_a"]["observation_3a"] = obs_3a

# seats after close (phase A session + the wake session)
close1 = stack.close_session(session1) if session1 else None
if wake_session:
    stack.close_session(wake_session)
seat_samples = []
seat_deadline = time.monotonic() + 2.0
while time.monotonic() < seat_deadline:
    _, metrics, _ = stack.metrics()
    seats = ((metrics or {}).get("result") or {}).get("session_seats")
    seat_samples.append({"t_mono": time.monotonic(), "session_seats": seats})
    if seats == 0:
        break
    time.sleep(0.2)
result["phase_a"]["seat_samples"] = seat_samples
result["phase_a"]["close_status"] = close1[0] if close1 else None

# ---------------------------------------------------------------- phase B: multi database
stop_poll.set()
credential = L.WORK / "credential-g03d"
credential.write_text(stack.project_key + "\n")
credential.chmod(0o600)
create = subprocess.run([str(L.BIN / "peri"), "create", "--endpoint", stack.endpoint,
                         "--database", "local_default/second/main", "--credential-file",
                         str(credential), "--project", "default"],
                        capture_output=True, text=True, timeout=120)
result["phase_b"] = {"create": {"exit_code": create.returncode, "stdout": create.stdout[-600:],
                                "stderr": create.stderr[-600:]},
                     "lines_a_before": len(lines_a), "lines_b_before": len(lines_b)}
_, session2, open2, err2 = stack.open_session_id(DB2)
result["phase_b"]["secondary_open"] = {"status": open2, "session": bool(session2), "error": err2}
if session2:
    stack.query(session2, "CREATE TABLE IF NOT EXISTS probe(x INTEGER)")
    stack.query(session2, "INSERT INTO probe(x) VALUES (7)")

# which worker owns the second database, and at which epoch
owner, epoch2 = None, None
for name in ("worker-a", "worker-b"):
    _, body, _ = stack.worker_state(name)
    for entry in (((body or {}).get("result") or {}).get("databases") or []):
        if (entry.get("database") or {}).get("namespace", {}).get("database") == "second":
            owner, epoch2 = name, (entry.get("binding") or {}).get("epoch")
result["phase_b"]["secondary_owner"] = {"worker": owner, "epoch": epoch2}

# baseline: the untouched database's ok contribution on both workers
def ok_counts():
    counts = {}
    for name, sink in (("worker-a", lines_a), ("worker-b", lines_b)):
        summaries = [L.parse_summary(item["line"]) for item in sink]
        summaries = [item for item in summaries if item]
        counts[name] = {"summaries": len(summaries),
                        "last": summaries[-1] if summaries else None}
    return counts


result["phase_b"]["before_revoke"] = ok_counts()

revoke2_id = uuid.uuid4().hex
status2, body2, error2 = stack.authority(
    {"command": "revoke", "request": {"request_id": revoke2_id, "database": DB2,
                                      "expected_epoch": epoch2}}, request_id=revoke2_id)
revoke2_finished = time.monotonic()
result["phase_b"]["revoke"] = {"status": status2, "body": body2, "error": error2,
                               "request_id": revoke2_id, "epoch": epoch2}
time.sleep(1.0)
result["phase_b"]["after_revoke"] = ok_counts()
result["phase_b"]["revoked_lines_a"] = [item["line"] for item in lines_a
                                        if "outcome=revoked" in item["line"]]
result["phase_b"]["revoked_lines_b"] = [item["line"] for item in lines_b
                                        if "outcome=revoked" in item["line"]]

stop_lines.set()
sample_file.close()
time.sleep(0.2)
result["phase_a"]["samples"] = len(samples)
result["phase_a"]["cadence_ms"] = [round((b["t_mono"] - a["t_mono"]) * 1000, 3)
                                   for a, b in zip(samples, samples[1:])]
result["worker_a_all_summaries"] = [L.parse_summary(line)
                                    for line in stack.logs["worker-a"].read_text(errors="replace").splitlines()
                                    if L.parse_summary(line)]
result["worker_b_all_summaries"] = [L.parse_summary(line)
                                    for line in stack.logs["worker-b"].read_text(errors="replace").splitlines()
                                    if L.parse_summary(line)]
result["worker_a_lease_lines"] = [line for line in stack.logs["worker-a"].read_text(errors="replace").splitlines()
                                  if "lease_revalidation" in line and "NATIVE_LEASE_REVALIDATE" not in line]
result["worker_b_lease_lines"] = [line for line in stack.logs["worker-b"].read_text(errors="replace").splitlines()
                                  if "lease_revalidation" in line and "NATIVE_LEASE_REVALIDATE" not in line]
worker_states_after = {}
for name in ("worker-a", "worker-b"):
    _, body, _ = stack.worker_state(name)
    worker_states_after[name] = body
result["worker_states_after"] = worker_states_after
if session2:
    stack.close_session(session2)

result["stop"] = stack.stop()
result["launcher_stop"] = stack.launcher_stop_record()
result["finished_utc"] = L.now_utc()
L.write_json(L.RAW / "g0-3-polls.json", result)
print(json.dumps({"revoked_latency_ms": result["phase_a"]["revoked_line"]["latency_ms"],
                  "summary_after": result["phase_a"]["summary_after_revoke"],
                  "3a": bool(obs_3a), "regrant": bool(regrant),
                  "regrant_epoch": (regrant or {}).get("entry", {}).get("binding", {}).get("epoch"),
                  "seats_last": seat_samples[-1] if seat_samples else None,
                  "owner": owner, "samples": len(samples), "cadence_max_ms": max(result["phase_a"]["cadence_ms"]) if result["phase_a"]["cadence_ms"] else None,
                  "stop": result["stop"]}, ensure_ascii=False))
