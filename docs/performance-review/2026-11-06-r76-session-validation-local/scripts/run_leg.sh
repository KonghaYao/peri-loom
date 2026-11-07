#!/usr/bin/env bash
# R76 independent verification: run one measurement leg.
#
# Usage: run_leg.sh <group> <leg> <port> <arm> [extra docker -e args ...]
#   group : main | reg | gate0
#   leg   : e.g. p1-a1, p1-b1, r1-a1, gate0-a
#   arm   : a  = baseline worker
#           b  = candidate worker
#           b0 = candidate worker with PERI_SESSION_VALIDATION_LOCAL=0
#           a0 = baseline worker with PERI_SESSION_VALIDATION_LOCAL=0 (unused arms)
#
# Every leg uses its own stack, its own fresh volume and a fresh fixture import.
# The platform binary is identical on both sides; the Rust dispatcher sends every
# role except owned-worker to the same baseline binary.
set -euo pipefail

group=${1:?group}
leg=${2:?leg}
port=${3:?port}
arm=${4:?arm}
shift 4
extra_env=("$@")

ROOT=/private/tmp/r76-verify
EVID=/Users/kk/code/peri-loom/docs/performance-review/2026-11-06-r76-session-validation-local
REPO=/Users/kk/code/peri-loom
IMAGE=ghcr.io/konghayao/peri-loom:v1.2.8
IMAGE_DIGEST=sha256:2efe4f813b43ac3b8146296eac206b862c4cd207cd00a73a864b3db96928fe9d
PLATFORM=$ROOT/bin/peri-platform-base
WORKER_A=$ROOT/bin/peri-loom-v1-base
WORKER_B=$ROOT/bin/peri-loom-v1-cand
DEV=$EVID/scripts/dev_r76.py
DISPATCH=$EVID/scripts/rust-dispatch.sh
SEED=$EVID/scripts/seed_fixture.py
WAIT=$EVID/scripts/wait_settled.py
SNAP=$EVID/scripts/snap_metrics.py
C8=$EVID/scripts/sustained_c8_driver.py
RUN_PY=$REPO/scripts/perf-reliability/issue28/run.py
VERIFY_AUDIT=$EVID/scripts/verify_audit.py
GATE0=$EVID/scripts/gate0_driver.py

container="peri-r76v-$group-$leg"
volume="peri-r76v-$group-$leg-data"
legdir="$EVID/legs/$group/$leg"

for needed in "$PLATFORM" "$WORKER_A" "$WORKER_B" "$DEV" "$DISPATCH" "$SEED" "$WAIT" "$SNAP" "$C8" "$RUN_PY" "$VERIFY_AUDIT" "$GATE0"; do
  [ -f "$needed" ] || { echo "missing input: $needed" >&2; exit 2; }
done
if [ -e "$legdir" ]; then echo "leg dir exists, refusing: $legdir" >&2; exit 2; fi
if docker container inspect "$container" >/dev/null 2>&1; then echo "container exists: $container" >&2; exit 2; fi
if docker volume inspect "$volume" >/dev/null 2>&1; then echo "volume exists: $volume" >&2; exit 2; fi
if (echo > /dev/tcp/127.0.0.1/"$port") >/dev/null 2>&1; then echo "port in use: $port" >&2; exit 2; fi

arm_env=()
case "$arm" in
  a)  side_worker=$WORKER_A ;;
  b)  side_worker=$WORKER_B ;;
  b0) side_worker=$WORKER_B; arm_env+=(-e PERI_SESSION_VALIDATION_LOCAL=0) ;;
  a0) side_worker=$WORKER_A; arm_env+=(-e PERI_SESSION_VALIDATION_LOCAL=0) ;;
  *) echo "bad arm: $arm" >&2; exit 2 ;;
esac

mkdir -p "$legdir"
platform_sha=$(shasum -a 256 "$PLATFORM" | awk '{print $1}')
worker_a_sha=$(shasum -a 256 "$WORKER_A" | awk '{print $1}')
worker_b_sha=$(shasum -a 256 "$WORKER_B" | awk '{print $1}')
side_sha=$(shasum -a 256 "$side_worker" | awk '{print $1}')
dev_sha=$(shasum -a 256 "$DEV" | awk '{print $1}')
dispatch_sha=$(shasum -a 256 "$DISPATCH" | awk '{print $1}')

cat > "$legdir/leg.txt" <<LEG
campaign=r76
group=$group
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
image=$IMAGE
image_digest=$IMAGE_DIGEST
quotas=platform defaults
observers=off except gate0 diag arms
LEG

docker volume create "$volume" >/dev/null
docker run -d --name "$container" --platform linux/arm64 --network host \
  --init --stop-timeout 60 --security-opt no-new-privileges:true --cap-drop ALL \
  -e PERI_HRANA_EXPERIMENTAL=1 \
  -e PERI_PLATFORM_BINARY=/usr/local/bin/peri-platform \
  -e PERI_RUST_BINARY=/usr/local/bin/rust-dispatch \
  ${arm_env[@]+"${arm_env[@]}"} ${extra_env[@]+"${extra_env[@]}"} \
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
          echo "worker pid=$pid exe=$first env=$(tr "\0" "\n" < /proc/$pid/environ 2>/dev/null | grep -E "^(PERI_SESSION_VALIDATION_LOCAL|PERI_DIAG_SLOW|PERI_DIAG_RPC_LINK)=" | tr "\n" " ")"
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

run_harness() {
  local scenario=$1 protocol=$2 samples=$3 name=$4
  set +e
  python3 "$RUN_PY" --connection-file "$conn" --out "$legdir/harness-$name" \
    --container "$container" --scenario "$scenario" --protocol "$protocol" \
    --rounds 1 --warmup 1 --samples "$samples" > "$legdir/driver-$name.txt" 2>&1
  local status=$?
  set -e
  printf '{"driver": %d}\n' "$status" > "$legdir/exit-code-$name.json"
  if [ "$status" -ne 0 ]; then echo "harness $name exited $status" >&2; return "$status"; fi
}

set +e
scenario_status=0
case "$group" in
  main)
    run_harness F1.select-1 json-pipeline 125 f1-json || scenario_status=1
    run_harness F1.select-1 protobuf-pipeline 125 f1-pb || scenario_status=1
    run_harness L1.list-20 json-pipeline 125 l1-json || scenario_status=1
    ;;
  reg)
    run_harness W1.insert json-pipeline 5 w1-json || scenario_status=1
    run_harness B1.batch-20 json-pipeline 5 b1-json || scenario_status=1
    run_harness B1.batch-20 protobuf-pipeline 5 b1-pb || scenario_status=1
    run_harness H1.content-20mb json-cursor 5 h1-json || scenario_status=1
    sleep 5
    set +e
    python3 "$RUN_PY" --connection-file "$conn" --out "$legdir/harness-x1" \
      --container "$container" --scenario X1 --protocol json-pipeline \
      --concurrency-requests 100 > "$legdir/driver-x1.txt" 2>&1
    x1_status=$?
    set -e
    printf '{"driver": %d}\n' "$x1_status" > "$legdir/exit-code-x1.json"
    [ "$x1_status" -eq 0 ] || scenario_status=1
    sleep 5
    set +e
    python3 "$C8" --connection-file "$conn" --out "$legdir/harness-c8" \
      --leg "$leg" --label sustained-c8 \
      --requests-per-client 500 --warmup-per-client 100 \
      --requests-per-block 200 --block-gap-seconds 1.2 \
      --initial-refill-seconds 1.5 > "$legdir/driver-c8.txt" 2>&1
    c8_status=$?
    set -e
    printf '{"driver": %d}\n' "$c8_status" > "$legdir/exit-code-c8.json"
    [ "$c8_status" -eq 0 ] || scenario_status=1
    ;;
  w1)
    run_harness W1.insert json-pipeline 5 w1-json || scenario_status=1
    ;;
  ks)
    run_harness F1.select-1 json-pipeline 125 f1-json || scenario_status=1
    ;;
  gate0)
    set +e
    python3 "$GATE0" "$conn" "$container" 20 "$legdir/gate0-run" > "$legdir/driver-gate0.txt" 2>&1
    g0_status=$?
    set -e
    printf '{"driver": %d}\n' "$g0_status" > "$legdir/exit-code-gate0.json"
    [ "$g0_status" -eq 0 ] || scenario_status=1
    ;;
  *)
    echo "unknown group: $group" >&2
    exit 2
    ;;
esac
scenario_status=$?
set -e

printf '{"group_driver": %d}\n' "$scenario_status" > "$legdir/exit-code.json"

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

echo "$group $leg arm=$arm port=$port driver=$scenario_status settle=$settle_status stop_exit=$(cat "$legdir/stop-exit.txt") stop_s=$(cat "$legdir/stop-seconds.txt") volume=$volume"

# The connection file carries private test credentials; it is deleted as soon as the
# leg is over so it can never be committed with the evidence tree.
rm -f "$conn"
printf '%s\n' "$leg" >> "$ROOT/deleted-connections.log"
