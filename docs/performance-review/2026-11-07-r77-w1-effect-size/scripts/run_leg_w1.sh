#!/usr/bin/env bash
# R77: run one W1.insert measurement leg on its own isolated stack.
#
# Usage:
#   run_leg_w1.sh --arm a|b|b0 --leg-id w1b01-l1 --port 19600
#                 [--block w1b01] [--order 1]
#
# One leg = one container + one fresh volume + a fresh fixture import, then exactly
# one W1.insert campaign: 1 warmup + 20 timed json-pipeline samples. The platform
# binary is identical for every arm; only the owned-worker binary (and, for b0,
# PERI_SESSION_VALIDATION_LOCAL=0) differs.
#
# Inputs that must already exist (built by the execution/measurement agent):
#   /private/tmp/r77/bin/peri-platform
#   /private/tmp/r77/bin/peri-loom-v1-base
#   /private/tmp/r77/bin/peri-loom-v1-cand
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
LEG_CHECK=$EVID/scripts/leg_check.py
RUN_PY=/Users/kk/code/peri-loom/scripts/perf-reliability/issue28/run.py

arm=""; leg=""; port=""; block=""; order=""
while [ $# -gt 0 ]; do
  case "$1" in
    --arm) arm=${2:?}; shift 2 ;;
    --leg-id) leg=${2:?}; shift 2 ;;
    --port) port=${2:?}; shift 2 ;;
    --block) block=${2:?}; shift 2 ;;
    --order) order=${2:?}; shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
[ -n "$arm" ] && [ -n "$leg" ] && [ -n "$port" ] || { echo "usage: --arm --leg-id --port [--block --order]" >&2; exit 2; }
[ -n "$block" ] || block=${leg%%-*}
[ -n "$order" ] || order=${leg##*-l}

for needed in "$PLATFORM" "$WORKER_A" "$WORKER_B" "$DEV" "$DISPATCH" "$SEED" "$WAIT" "$SNAP" "$VERIFY_AUDIT" "$LEG_CHECK" "$RUN_PY"; do
  [ -f "$needed" ] || { echo "missing input: $needed" >&2; exit 2; }
done

container="peri-r77-$leg"
volume="peri-r77-$leg-data"
legdir="$EVID/legs/$block/$leg"

if [ -e "$legdir" ]; then echo "leg dir exists, refusing: $legdir" >&2; exit 2; fi
if docker container inspect "$container" >/dev/null 2>&1; then echo "container exists: $container" >&2; exit 2; fi
if docker volume inspect "$volume" >/dev/null 2>&1; then echo "volume exists: $volume" >&2; exit 2; fi
if (echo > /dev/tcp/127.0.0.1/"$port") >/dev/null 2>&1; then echo "port in use: $port" >&2; exit 2; fi

arm_env=()
case "$arm" in
  a)  side_worker=$WORKER_A ;;
  b)  side_worker=$WORKER_B ;;
  b0) side_worker=$WORKER_B; arm_env+=(-e PERI_SESSION_VALIDATION_LOCAL=0) ;;
  *) echo "bad arm: $arm" >&2; exit 2 ;;
esac

mkdir -p "$legdir"
platform_sha=$(shasum -a 256 "$PLATFORM" | awk '{print $1}')
worker_a_sha=$(shasum -a 256 "$WORKER_A" | awk '{print $1}')
worker_b_sha=$(shasum -a 256 "$WORKER_B" | awk '{print $1}')
side_sha=$(shasum -a 256 "$side_worker" | awk '{print $1}')
dev_sha=$(shasum -a 256 "$DEV" | awk '{print $1}')
dispatch_sha=$(shasum -a 256 "$DISPATCH" | awk '{print $1}')
run_sha=$(shasum -a 256 "$0" | awk '{print $1}')
check_sha=$(shasum -a 256 "$LEG_CHECK" | awk '{print $1}')

cat > "$legdir/leg.txt" <<LEG
campaign=r77
group=w1
leg=$leg
block=$block
order_in_block=$order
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
driver_script=$0
driver_sha256=$run_sha
leg_check_sha256=$check_sha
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
  docker image inspect "$IMAGE" --format 'repo digest: {{index .RepoDigests 0}}'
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
          echo "worker pid=$pid exe=$first env=$(tr "\0" "\n" < /proc/$pid/environ 2>/dev/null | grep -E "^(PERI_SESSION_VALIDATION_LOCAL)=" | tr "\n" " ")"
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

# Let the fixed 500 rps token bucket refill after the fixture import; this is idle
# time before measurement, not a change to any per-request measurement protocol.
sleep 2
python3 "$SNAP" "$conn" "$legdir/metrics-before.json"
docker exec "$container" sh -c 'cat /data/peri/audit/events.json /data/peri/audit/events.json.segment.* 2>/dev/null | wc -l' | tr -d ' ' > "$legdir/audit-count-before.txt"

set +e
python3 "$RUN_PY" --connection-file "$conn" --out "$legdir/harness-w1-json" \
  --container "$container" --scenario W1.insert --protocol json-pipeline \
  --rounds 1 --warmup 1 --samples 20 > "$legdir/driver-w1.txt" 2>&1
driver_status=$?
set -e
printf '{"driver": %d}\n' "$driver_status" > "$legdir/exit-code-w1.json"

set +e
python3 "$WAIT" "$conn" "$legdir/metrics-after.json" "$legdir/settle.json" --timeout 40 \
  > "$legdir/settle.txt" 2>&1
settle_status=$?
set -e
printf '{"settle": %d}\n' "$settle_status" > "$legdir/settle-exit-code.json"

docker exec "$container" sh -c 'cat /data/peri/audit/events.json /data/peri/audit/events.json.segment.* 2>/dev/null | wc -l' | tr -d ' ' > "$legdir/audit-count-after.txt"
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

python3 "$LEG_CHECK" "$legdir" > "$legdir/leg-validity.json" 2> "$legdir/leg-validity.err" || true

echo "$leg arm=$arm port=$port driver=$driver_status settle=$settle_status stop_exit=$(cat "$legdir/stop-exit.txt") stop_s=$(cat "$legdir/stop-seconds.txt")"

# The connection file carries private test credentials; it is deleted as soon as the
# leg is over so it can never be committed with the evidence tree.
rm -f "$conn"
printf '%s\n' "$leg" >> "$ROOT/deleted-connections.log"

# The volume is disposable: the audit directory has already been copied into the leg.
docker volume rm "$volume" >/dev/null 2>&1 || echo "volume rm failed: $volume" >> "$legdir/volume-rm.txt"
