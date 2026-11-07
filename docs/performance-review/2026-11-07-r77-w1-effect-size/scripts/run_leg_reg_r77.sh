#!/usr/bin/env bash
# R77: run one regression-gate leg (8 legs = 2 rounds x A/B/B/A).
#
# Usage:
#   run_leg_reg_r77.sh --arm a|b --leg-id reg-r1-a1 --port 19720
#
# Scenario set follows the regression_gate list in criteria.json (reused from
# R76) and the R75 reg leg design: B1 json/pb, H1 json-cursor, F1 json/pb,
# L1 json-pipeline, X1.concurrency (c8 extracted from the level table) and the
# sustained c8 driver. Each harness scenario is 1 warmup + 5 timed samples.
#
# The platform binary is identical on both arms; only the owned worker differs.
set -euo pipefail

EVID=$(cd "$(dirname "$0")/.." && pwd)
ROOT=/private/tmp/r77
BIN=$ROOT/bin
IMAGE=ghcr.io/konghayao/peri-loom:v1.2.8
IMAGE_DIGEST=sha256:2efe4f813b43ac3b8146296eac206b862c4cd207cd00a73a864b3db96928fe9d
PLATFORM=$BIN/peri-platform
WORKER_A=$BIN/peri-loom-v1-base
WORKER_B=$BIN/peri-loom-v1-cand
DEV=$EVID/scripts/dev_r77.py
DISPATCH=$EVID/scripts/rust-dispatch.sh
SEED=$EVID/scripts/seed_fixture.py
WAIT=$EVID/scripts/wait_settled.py
SNAP=$EVID/scripts/snap_metrics.py
VERIFY_AUDIT=$EVID/scripts/verify_audit.py
C8=$EVID/scripts/sustained_c8_driver.py
CHECK=$EVID/scripts/reg_check.py
RUN_PY=/Users/kk/code/peri-loom/scripts/perf-reliability/issue28/run.py

arm=""; leg=""; port=""
while [ $# -gt 0 ]; do
  case "$1" in
    --arm) arm=${2:?}; shift 2 ;;
    --leg-id) leg=${2:?}; shift 2 ;;
    --port) port=${2:?}; shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
[ -n "$arm" ] && [ -n "$leg" ] && [ -n "$port" ] || { echo "usage: --arm --leg-id --port" >&2; exit 2; }

for needed in "$PLATFORM" "$WORKER_A" "$WORKER_B" "$DEV" "$DISPATCH" "$SEED" "$WAIT" "$SNAP" "$VERIFY_AUDIT" "$C8" "$CHECK" "$RUN_PY"; do
  [ -f "$needed" ] || { echo "missing input: $needed" >&2; exit 2; }
done

container="peri-r77reg-$leg"
volume="peri-r77reg-$leg-data"
legdir="$EVID/legs/reg/$leg"

if [ -e "$legdir" ]; then echo "leg dir exists, refusing: $legdir" >&2; exit 2; fi
if docker container inspect "$container" >/dev/null 2>&1; then echo "container exists: $container" >&2; exit 2; fi
if docker volume inspect "$volume" >/dev/null 2>&1; then echo "volume exists: $volume" >&2; exit 2; fi
if (echo > /dev/tcp/127.0.0.1/"$port") >/dev/null 2>&1; then echo "port in use: $port" >&2; exit 2; fi

arm_env=()
case "$arm" in
  a)  side_worker=$WORKER_A ;;
  b)  side_worker=$WORKER_B ;;
  *) echo "bad arm: $arm (reg legs use a|b only)" >&2; exit 2 ;;
esac

mkdir -p "$legdir"
platform_sha=$(shasum -a 256 "$PLATFORM" | awk '{print $1}')
worker_a_sha=$(shasum -a 256 "$WORKER_A" | awk '{print $1}')
worker_b_sha=$(shasum -a 256 "$WORKER_B" | awk '{print $1}')
side_sha=$(shasum -a 256 "$side_worker" | awk '{print $1}')
dev_sha=$(shasum -a 256 "$DEV" | awk '{print $1}')
dispatch_sha=$(shasum -a 256 "$DISPATCH" | awk '{print $1}')
c8_sha=$(shasum -a 256 "$C8" | awk '{print $1}')

cat > "$legdir/leg.txt" <<LEG
campaign=r77
group=reg
leg=$leg
arm=$arm
port=$port
container=$container
volume=$volume
platform_host=$PLATFORM
platform_sha256=$platform_sha
worker_base_host=$WORKER_A
worker_base_sha256=$worker_a_sha
worker_cand_host=$WORKER_B
worker_cand_sha256=$worker_b_sha
side_worker_host=$side_worker
side_worker_sha256=$side_sha
launcher=$DEV
launcher_sha256=$dev_sha
dispatcher=$DISPATCH
dispatcher_sha256=$dispatch_sha
c8_driver=$C8
c8_driver_sha256=$c8_sha
image=$IMAGE
image_digest=$IMAGE_DIGEST
fixture=threads=201 messages=8625 chars=20177069 focus=8625
quotas=platform defaults
observers=off
LEG

docker volume create "$volume" >/dev/null
docker run -d --name "$container" --platform linux/arm64 --network host \
  --init --stop-timeout 60 --security-opt no-new-privileges:true --cap-drop ALL \
  -e PERI_HRANA_EXPERIMENTAL=1 \
  -e PERI_PLATFORM_BINARY=/usr/local/bin/peri-platform \
  -e PERI_RUST_BINARY=/usr/local/bin/rust-dispatch \
  ${arm_env[@]+"${arm_env[@]}"} \
  -v "$volume":/data/peri \
  -v "$PLATFORM":/usr/local/bin/peri-platform:ro \
  -v "$WORKER_A":/usr/local/bin/peri-loom-v1-base:ro \
  -v "$side_worker":/usr/local/bin/peri-loom-v1-side:ro \
  -v "$DISPATCH":/usr/local/bin/rust-dispatch:ro \
  -v "$DEV":/app/prototypes/v1/platform/dev.py:ro \
  "$IMAGE" --run-dir /data/peri --backend local --listen 127.0.0.1:"$port" --no-build >/dev/null

conn="$legdir/connection.json"
ready=0
for _ in $(seq 1 180); do
  if docker exec "$container" test -f /data/peri/connection.json 2>/dev/null; then ready=1; break; fi
  if [ "$(docker inspect "$container" --format '{{.State.Running}}' 2>/dev/null || echo false)" != "true" ]; then break; fi
  sleep 1
done
if [ "$ready" != 1 ]; then
  echo "stack failed to start: $container" >&2
  docker logs --tail 200 "$container" > "$legdir/startup-failure.txt" 2>&1 || true
  docker inspect "$container" --format '{{.State.Status}} exit={{.State.ExitCode}}' > "$legdir/startup-state.txt" 2>&1 || true
  exit 1
fi
docker cp "$container":/data/peri/connection.json "$conn" >/dev/null
chmod 600 "$conn"

{
  echo "host: $(uname -srm)"
  echo "image: $IMAGE"
  docker image inspect "$IMAGE" --format 'image id: {{.Id}}'
  echo "platform host sha256=$platform_sha"
  echo "worker base sha256=$worker_a_sha"
  echo "worker cand sha256=$worker_b_sha"
  echo "side worker sha256=$side_sha ($side_worker)"
  echo "launcher sha256=$dev_sha"
  echo "dispatcher sha256=$dispatch_sha"
  docker exec "$container" sha256sum /usr/local/bin/peri-platform /usr/local/bin/peri-loom-v1-base /usr/local/bin/peri-loom-v1-side /usr/local/bin/rust-dispatch /app/prototypes/v1/platform/dev.py
  docker exec "$container" sh -c '
    for cmd in /proc/[0-9]*/cmdline; do
      first=$(tr "\0" "\n" < "$cmd" 2>/dev/null | head -1)
      case "$first" in
        */peri-loom-v1-base|*/peri-loom-v1-side)
          pid=${cmd#/proc/}; pid=${pid%/cmdline}
          echo "worker pid=$pid exe=$first env=$(tr "\0" "\n" < /proc/$pid/environ 2>/dev/null | grep -E "^PERI_SESSION_VALIDATION_LOCAL=" | tr "\n" " ")"
          ;;
      esac
    done
    for name in PERI_DURABILITY_OBSERVER PERI_SQL_OPEN_OBSERVER PERI_COMPLETION_JOURNAL; do
      found=unset
      for cmd in /proc/[0-9]*/cmdline; do
        first=$(tr "\0" "\n" < "$cmd" 2>/dev/null | head -1)
        case "$first" in
          */peri-platform)
            pid=${cmd#/proc/}; pid=${pid%/cmdline}
            line=$(tr "\0" "\n" < "/proc/$pid/environ" 2>/dev/null | grep "^${name}=" || true)
            if [ -n "$line" ]; then found=$line; fi
            ;;
        esac
      done
      echo "platform observer $name: $found"
    done
  '
} > "$legdir/binaries.txt" 2>&1

python3 "$SEED" "$conn" > "$legdir/seed.txt" 2>&1
if ! grep -q 'verify threads=201 messages=8625 chars=20177069 focus=8625' "$legdir/seed.txt"; then
  echo "fixture seed/verify failed" >&2
  docker logs --tail 100 "$container" > "$legdir/seed-failure.txt" 2>&1 || true
  exit 1
fi

sleep 2
python3 "$SNAP" "$conn" "$legdir/metrics-before.json"

run_harness() {
  local scenario=$1 protocol=$2 samples=$3 name=$4
  set +e
  python3 "$RUN_PY" --connection-file "$conn" --out "$legdir/harness-$name" \
    --container "$container" --scenario "$scenario" --protocol "$protocol" \
    --rounds 1 --warmup 1 --samples "$samples" > "$legdir/driver-$name.txt" 2>&1
  local status=$?
  set -e
  printf '{"driver": %d}\n' "$status" > "$legdir/exit-code-$name.json"
  return 0
}

set +e
scenario_status=0
run_harness B1.batch-20 json-pipeline 5 b1-json; [ "$(python3 -c "import json;print(json.load(open('$legdir/exit-code-b1-json.json'))['driver'])")" = 0 ] || scenario_status=1
run_harness B1.batch-20 protobuf-pipeline 5 b1-pb; [ "$(python3 -c "import json;print(json.load(open('$legdir/exit-code-b1-pb.json'))['driver'])")" = 0 ] || scenario_status=1
run_harness H1.content-20mb json-cursor 5 h1-json; [ "$(python3 -c "import json;print(json.load(open('$legdir/exit-code-h1-json.json'))['driver'])")" = 0 ] || scenario_status=1
run_harness F1.select-1 json-pipeline 5 f1-json; [ "$(python3 -c "import json;print(json.load(open('$legdir/exit-code-f1-json.json'))['driver'])")" = 0 ] || scenario_status=1
run_harness F1.select-1 protobuf-pipeline 5 f1-pb; [ "$(python3 -c "import json;print(json.load(open('$legdir/exit-code-f1-pb.json'))['driver'])")" = 0 ] || scenario_status=1
run_harness L1.list-20 json-pipeline 5 l1-json; [ "$(python3 -c "import json;print(json.load(open('$legdir/exit-code-l1-json.json'))['driver'])")" = 0 ] || scenario_status=1

sleep 5
python3 "$RUN_PY" --connection-file "$conn" --out "$legdir/harness-x1" \
  --container "$container" --scenario X1 --protocol json-pipeline \
  --concurrency-requests 100 > "$legdir/driver-x1.txt" 2>&1
x1_status=$?
printf '{"driver": %d}\n' "$x1_status" > "$legdir/exit-code-x1.json"
[ "$x1_status" -eq 0 ] || scenario_status=1

sleep 5
python3 "$C8" --connection-file "$conn" --out "$legdir/harness-c8" \
  --leg "$leg" --label sustained-c8 \
  --requests-per-client 500 --warmup-per-client 100 \
  --requests-per-block 200 --block-gap-seconds 1.2 \
  --initial-refill-seconds 1.5 > "$legdir/driver-c8.txt" 2>&1
c8_status=$?
printf '{"driver": %d}\n' "$c8_status" > "$legdir/exit-code-c8.json"
[ "$c8_status" -eq 0 ] || scenario_status=1

printf '{"group_driver": %d}\n' "$scenario_status" > "$legdir/exit-code.json"
set -e

set +e
python3 "$WAIT" "$conn" "$legdir/metrics-after.json" "$legdir/settle.json" --timeout 40 \
  > "$legdir/settle.txt" 2>&1
settle_status=$?
set -e
printf '{"settle": %d}\n' "$settle_status" > "$legdir/settle-exit-code.json"

docker logs "$container" > "$legdir/container.txt" 2>&1 || true

stop_start=$(python3 -c 'import time;print(time.time())')
docker stop -t 60 "$container" >/dev/null 2>&1 || true
stop_end=$(python3 -c 'import time;print(time.time())')
python3 -c "print(round(($stop_end)-($stop_start),3))" > "$legdir/stop-seconds.txt"
docker inspect "$container" --format '{{.State.ExitCode}}' > "$legdir/stop-exit.txt" 2>/dev/null || echo missing > "$legdir/stop-exit.txt"
docker cp "$container":/data/peri/launcher-stop.json "$legdir/launcher-stop.json" 2>/dev/null || echo "launcher-stop.json missing" > "$legdir/launcher-stop.missing.txt"
docker cp "$container":/data/peri/audit "$legdir/audit" 2>/dev/null || echo "audit directory missing" > "$legdir/audit.missing.txt"
docker rm "$container" >/dev/null 2>&1 || true

if [ -d "$legdir/audit" ]; then
  python3 "$VERIFY_AUDIT" "$legdir/audit" > "$legdir/audit-verify.json" 2> "$legdir/audit-verify.err" || true
fi

python3 "$CHECK" "$legdir" > "$legdir/leg-validity.json" 2> "$legdir/leg-validity.err" || true

echo "$leg arm=$arm port=$port group_driver=$scenario_status settle=$settle_status stop_exit=$(cat "$legdir/stop-exit.txt") stop_s=$(cat "$legdir/stop-seconds.txt")"

rm -f "$conn"
printf '%s\n' "$leg" >> "$ROOT/deleted-connections.log"
docker volume rm "$volume" >/dev/null 2>&1 || echo "volume rm failed: $volume" >> "$legdir/volume-rm.txt"
