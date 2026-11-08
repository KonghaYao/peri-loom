#!/usr/bin/env bash
# R80 verification stack control. Never prints credentials.
#   stack.sh start <run-dir> <port> <interval:|-> <local:|-> <diag-dir|->
#   stack.sh stop <run-dir>
set -euo pipefail
REPO=/Users/kk/code/peri-loom
WORKER=${R80_WORKER_BINARY:-$REPO/prototypes/v1/target/release/peri-loom-v1}
PLATFORM=/private/tmp/r80v/bin/peri-platform
action=$1
shift
case "$action" in
  start)
    run=$1; port=$2; interval=$3; local=$4; diag=$5
    shift 5
    # The launcher starts the authority with this shell's fd limit. The default
    # soft limit (256) is below what several concurrent stacks need: one probe run
    # hit EMFILE in the authority, which quarantined the namespace.
    ulimit -n 92160 || true
    export PERI_RUST_BINARY="$WORKER"
    export PERI_PLATFORM_BINARY="$PLATFORM"
    export PERI_HRANA_EXPERIMENTAL=1
    if [ "$interval" != "-" ]; then export PERI_LEASE_REVALIDATE_INTERVAL_MS="$interval"; fi
    if [ "$local" != "-" ]; then export PERI_SESSION_VALIDATION_LOCAL="$local"; fi
    if [ "$diag" != "-" ]; then
      export PERI_DIAG_SLOW=1
      export PERI_DIAG_DIR="$diag"
      export PERI_DIAG_RPC_LINK=1
      export PERI_NATIVE_GATE_TRACE=1
    fi
    exec python3 "$REPO/prototypes/v1/platform/dev.py" --run-dir "$run" --no-build --listen "127.0.0.1:$port" "$@"
    ;;
  stop)
    run=$1
    pid=$(pgrep -f "dev.py --run-dir $run --no-build" | head -1)
    if [ -z "$pid" ]; then echo "no launcher for $run" >&2; exit 1; fi
    kill -TERM "$pid"
    for _ in $(seq 1 90); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
    if kill -0 "$pid" 2>/dev/null; then echo "launcher still alive: $pid" >&2; exit 1; fi
    python3 - "$run" <<'PY'
import json, pathlib, sys
run = pathlib.Path(sys.argv[1])
record = json.loads((run / "launcher-stop.json").read_text())
payload = record.get("payload")
if isinstance(payload, str):
    payload = json.loads(payload)
print(json.dumps({key: payload.get(key) for key in
                  ("outcome", "reason", "unresolved_operations")}, sort_keys=True))
PY
    ;;
  *) echo "usage: stack.sh start|stop" >&2; exit 2 ;;
esac
