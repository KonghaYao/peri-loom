#!/usr/bin/env bash
# Restart one worker from a launcher run directory without dev.py.
#
# The R80 crash-recovery cases kill a worker and must start it again from the same
# run directory. dev.py refuses an unclean run directory by design, so this starts
# the same argv/environment dev.py used (both are fully recoverable from
# launch.json/platform.json) and writes the child's output to the given log.
#
# usage: restart_worker.sh <run-dir> <identity> <log-file>
set -euo pipefail
run=$1; identity=$2; log=$3
python3 - "$run" "$identity" "$log" <<'PY'
import json, os, pathlib, subprocess, sys
run = pathlib.Path(sys.argv[1]); identity = sys.argv[2]; log = sys.argv[3]
launch = json.loads((run / "launch.json").read_text())
platform = json.loads((run / "platform.json").read_text())
worker = launch["workers"][identity]
environment = {
    "PATH": os.environ["PATH"],
    "HOME": os.environ.get("HOME", "/tmp"),
    "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
    "LANG": os.environ.get("LANG", "en_US.UTF-8"),
    "PERI_WORKER_AUTHORITY_TOKEN": worker["authority_token"],
    "PERI_WORKER_CONTROL_TOKEN": worker["control_token"],
    "PERI_WORKER_SQL_TOKEN": worker["sql_token"],
    "PERI_WORKER_KEY_TOKEN": worker["key_token"],
    "PERI_KMS_ENDPOINT": "http://" + platform["broker_listen"],
    "PERI_WORKER_WRITER_PROFILE": "1" if launch.get("writer_admission") else "0",
    "PERI_WORKER_MAX_REQUEST_BYTES": str(launch.get("worker_max_request_bytes", 512 * 1024)),
    "PERI_SQL_MAX_DURATION_MS": str(launch.get("sql_max_duration_ms", 5000)),
    "PERI_NATIVE_GATE_TRACE": os.environ.get("PERI_NATIVE_GATE_TRACE", "0"),
}
if launch.get("wal_replay_bytes", 0) > 0:
    environment["PERI_WORKER_WAL_REPLAY_BYTES"] = str(launch["wal_replay_bytes"])
for name in ("PERI_SESSION_VALIDATION_LOCAL", "PERI_LEASE_REVALIDATE_INTERVAL_MS",
             "PERI_DIAG_SLOW", "PERI_DIAG_DIR", "PERI_DIAG_RPC_LINK"):
    if name in os.environ:
        environment[name] = os.environ[name]
argv = [str(pathlib.Path("/Users/kk/code/peri-loom/prototypes/v1/target/release/peri-loom-v1")),
        "owned-worker", "http://" + launch["authority"], worker["cache"], identity, worker["address"]]
if os.environ.get("R80_WORKER_BINARY"):
    argv[0] = os.environ["R80_WORKER_BINARY"]
with open(log, "ab") as output:
    child = subprocess.Popen(argv, env=environment, stdout=output, stderr=output,
                             start_new_session=True)
print(json.dumps({"identity": identity, "pid": child.pid, "argv": argv,
                  "address": worker["address"]}))
PY
