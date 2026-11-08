#!/usr/bin/env bash
# Restart a whole launcher stack from its run directory without dev.py.
#
# dev.py refuses an unclean run directory by design; the R80 CR-3 case kills the
# platform and must still observe the next start's first read. Every argv/secret is
# recoverable from launch.json/platform.json, so this reproduces exactly what the
# launcher started and records the deviation in the report.
#
# usage: restart_stack.sh <run-dir> [arm-env ...]
set -euo pipefail
run=$1; shift
ulimit -n 92160 || true
python3 - "$run" "$@" <<'PY'
import json, os, pathlib, subprocess, sys, time
run = pathlib.Path(sys.argv[1]); extra = dict(pair.split("=", 1) for pair in sys.argv[2:])
launch = json.loads((run / "launch.json").read_text())
config = json.loads((run / "platform.json").read_text())
root = pathlib.Path("/Users/kk/code/peri-loom/prototypes/v1")
worker_bin = os.environ.get("R80_WORKER_BINARY", str(root / "target/release/peri-loom-v1"))
platform_bin = "/private/tmp/r80v/bin/peri-platform"
base = {name: os.environ[name] for name in ("PATH", "HOME", "TMPDIR", "LANG", "TZ") if name in os.environ}
base["PERI_NATIVE_GATE_TRACE"] = "0"

def spawn(name, argv, environment, log):
    with open(log, "ab") as output:
        child = subprocess.Popen(argv, env=environment, stdout=output, stderr=output,
                                 start_new_session=True)
    print(json.dumps({"service": name, "pid": child.pid}))
    return child

authority = dict(base)
authority.update({
    "PERI_AUTHORITY_CONTROL_TOKEN": config["controller"]["authority_token"],
    "PERI_AUTHORITY_WORKERS_FILE": str(run / "authority-workers.json"),
    "PERI_LOCAL_OBJECT_PACK": "1" if launch.get("local_object_pack") else "0",
})
spawn("authority", [worker_bin, "authority", str(run / "backend"), launch["authority"],
                    str(run / "authority")], authority, str(run / "logs/authority-restart.log"))
time.sleep(1.0)

platform = dict(base)
platform.update({
    "PERI_HRANA_EXPERIMENTAL": "1",
    "PERI_SHUTDOWN_STAGE_CAP_MS": "15000",
    "PERI_SHUTDOWN_OUTER_GRACE_MS": "60000",
})
platform.update(extra)
spawn("platform", [platform_bin, "-config", str(run / "platform.json")], platform,
      str(run / "logs/platform-restart.log"))

for identity, worker in launch["workers"].items():
    environment = dict(base)
    environment.update({
        "PERI_WORKER_AUTHORITY_TOKEN": worker["authority_token"],
        "PERI_WORKER_CONTROL_TOKEN": worker["control_token"],
        "PERI_WORKER_SQL_TOKEN": worker["sql_token"],
        "PERI_WORKER_KEY_TOKEN": worker["key_token"],
        "PERI_KMS_ENDPOINT": "http://" + config["broker_listen"],
        "PERI_WORKER_WRITER_PROFILE": "1" if launch.get("writer_admission") else "0",
        "PERI_WORKER_MAX_REQUEST_BYTES": str(launch.get("worker_max_request_bytes", 512 * 1024)),
        "PERI_SQL_MAX_DURATION_MS": str(launch.get("sql_max_duration_ms", 5000)),
    })
    if launch.get("wal_replay_bytes", 0) > 0:
        environment["PERI_WORKER_WAL_REPLAY_BYTES"] = str(launch["wal_replay_bytes"])
    environment.update(extra)
    spawn(identity, [worker_bin, "owned-worker", "http://" + launch["authority"],
                     worker["cache"], identity, worker["address"]], environment,
          str(run / ("logs/%s-restart.log" % identity)))
PY
