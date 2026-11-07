#!/usr/bin/env bash
# R77 Gate 0: W1-shaped mechanism check for one arm (a | b | b0).
#
# Usage: run_gate0_w1.sh --arm a|b|b0 [--port 19690]
#
# Same stack shape as a measurement leg, but with the worker slow/RPC diagnostic
# sink enabled (PERI_DIAG_SLOW=1, PERI_DIAG_RPC_LINK=1). These numbers never enter
# a performance conclusion.
set -euo pipefail

EVID=$(cd "$(dirname "$0")/.." && pwd)
ROOT=/private/tmp/r77
BIN=$ROOT/bin
IMAGE=ghcr.io/konghayao/peri-loom:v1.2.8
PLATFORM=$BIN/peri-platform
WORKER_A=$BIN/peri-loom-v1-base
WORKER_B=$BIN/peri-loom-v1-cand
DEV=$EVID/scripts/dev_r77.py
DISPATCH=$EVID/scripts/rust-dispatch.sh
SEED=$EVID/scripts/seed_fixture.py
VERIFY_AUDIT=$EVID/scripts/verify_audit.py
GATE0=$EVID/scripts/gate0_w1_driver.py
DIAG_DIR=/data/peri/diag

arm=""; port=19690
while [ $# -gt 0 ]; do
  case "$1" in
    --arm) arm=${2:?}; shift 2 ;;
    --port) port=${2:?}; shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
[ -n "$arm" ] || { echo "usage: --arm a|b|b0 [--port N]" >&2; exit 2; }

container="peri-r77-gate0-$arm"
volume="peri-r77-gate0-$arm-data"
legdir="$EVID/gate0/$arm"

for needed in "$PLATFORM" "$WORKER_A" "$WORKER_B" "$DEV" "$DISPATCH" "$SEED" "$VERIFY_AUDIT" "$GATE0"; do
  [ -f "$needed" ] || { echo "missing input: $needed" >&2; exit 2; }
done
if [ -e "$legdir" ]; then echo "gate0 dir exists, refusing: $legdir" >&2; exit 2; fi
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
driver_sha=$(shasum -a 256 "$GATE0" | awk '{print $1}')
script_sha=$(shasum -a 256 "$0" | awk '{print $1}')

cat > "$legdir/leg.txt" <<LEG
campaign=r77
group=gate0
leg=g0-$arm
arm=$arm
port=$port
container=$container
volume=$volume
platform_sha256=$platform_sha
worker_base_sha256=$worker_a_sha
worker_cand_sha256=$worker_b_sha
side_worker_sha256=$side_sha
launcher_sha256=$dev_sha
gate0_driver_sha256=$driver_sha
gate0_script_sha256=$script_sha
image=$IMAGE
observers=diag only (PERI_DIAG_SLOW=1, PERI_DIAG_RPC_LINK=1)
LEG

docker volume create "$volume" >/dev/null
docker run -d --name "$container" --platform linux/arm64 --network host \
  --init --stop-timeout 60 --security-opt no-new-privileges:true --cap-drop ALL \
  -e PERI_HRANA_EXPERIMENTAL=1 \
  -e PERI_PLATFORM_BINARY=/usr/local/bin/peri-platform \
  -e PERI_RUST_BINARY=/usr/local/bin/rust-dispatch \
  -e PERI_DIAG_SLOW=1 \
  -e PERI_DIAG_RPC_LINK=1 \
  -e PERI_DIAG_DIR="$DIAG_DIR" \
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
  echo "image: $IMAGE"
  docker image inspect "$IMAGE" --format 'image id: {{.Id}}'
  docker image inspect "$IMAGE" --format 'repo digest: {{index .RepoDigests 0}}'
  echo "platform sha256=$platform_sha"
  echo "worker base sha256=$worker_a_sha"
  echo "worker cand sha256=$worker_b_sha"
  echo "side worker sha256=$side_sha"
  echo "launcher sha256=$dev_sha"
  docker exec "$container" sha256sum /usr/local/bin/peri-platform /usr/local/bin/peri-loom-v1-base /usr/local/bin/peri-loom-v1-side /app/prototypes/v1/platform/dev.py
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
  '
} > "$legdir/binaries.txt" 2>&1

python3 "$SEED" "$conn" > "$legdir/seed.txt" 2>&1
if ! grep -q 'verify threads=201 messages=8625 chars=20177069 focus=8625' "$legdir/seed.txt"; then
  echo "fixture seed/verify failed" >&2
  docker logs --tail 100 "$container" > "$legdir/seed-failure.txt" 2>&1 || true
  exit 1
fi
sleep 2

set +e
python3 "$GATE0" "$conn" "$container" 20 "$legdir/gate0-run" > "$legdir/driver-gate0.txt" 2>&1
gate0_status=$?
set -e
printf '{"driver": %d}\n' "$gate0_status" > "$legdir/exit-code-gate0.json"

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

echo "gate0 arm=$arm driver=$gate0_status stop_exit=$(cat "$legdir/stop-exit.txt") stop_s=$(cat "$legdir/stop-seconds.txt")"

rm -f "$conn"
printf '%s\n' "gate0-$arm" >> "$ROOT/deleted-connections.log"
docker volume rm "$volume" >/dev/null 2>&1 || echo "volume rm failed: $volume" >> "$legdir/volume-rm.txt"
