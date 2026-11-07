#!/usr/bin/env bash
# R76 fencing smoke: acked write survives a SIGKILLed platform process.
#
# The launcher is SIGSTOPped first (so it cannot tear the stack down), the
# platform is SIGKILLed, and a fresh platform process is started directly on the
# same run directory and volume. The row is then read through the normal HTTP
# API and the audit chain is verified. This is the same method R37/R71 used: a
# launcher-managed clean restart is impossible after a real platform kill because
# the launcher correctly fails closed on the missing stop proof.
set -euo pipefail

ROOT=/private/tmp/r76-verify
EVID=/Users/kk/code/peri-loom/docs/performance-review/2026-11-06-r76-session-validation-local
IMAGE=ghcr.io/konghayao/peri-loom:v1.2.8
PLATFORM=$ROOT/bin/peri-platform-base
WORKER_A=$ROOT/bin/peri-loom-v1-base
WORKER_B=$ROOT/bin/peri-loom-v1-cand
DEV=$EVID/scripts/dev_r76.py
DISPATCH=$EVID/scripts/rust-dispatch.sh
SEED=$EVID/scripts/seed_fixture.py
WAIT=$EVID/scripts/wait_settled.py
SNAP=$EVID/scripts/snap_metrics.py
VERIFY_AUDIT=$EVID/scripts/verify_audit.py
DRIVER=$EVID/scripts/fence_driver.py
OUT=$EVID/fencing

container=peri-r76v-fence-kill
volume=peri-r76v-fence-kill-data
port=22710
legdir=$OUT/kill-restart
[ -e "$legdir" ] && { echo "leg dir exists: $legdir" >&2; exit 2; }
docker container inspect "$container" >/dev/null 2>&1 && { echo "container exists" >&2; exit 2; }
docker volume inspect "$volume" >/dev/null 2>&1 && { echo "volume exists" >&2; exit 2; }
(echo > /dev/tcp/127.0.0.1/"$port") >/dev/null 2>&1 && { echo "port in use" >&2; exit 2; }
mkdir -p "$legdir"

docker volume create "$volume" >/dev/null
docker run -d --name "$container" --platform linux/arm64 --network host \
  --init --stop-timeout 60 --security-opt no-new-privileges:true --cap-drop ALL \
  -e PERI_HRANA_EXPERIMENTAL=1 \
  -e PERI_PLATFORM_BINARY=/usr/local/bin/peri-platform \
  -e PERI_RUST_BINARY=/usr/local/bin/rust-dispatch \
  -v "$volume":/data/peri \
  -v "$PLATFORM":/usr/local/bin/peri-platform:ro \
  -v "$WORKER_A":/usr/local/bin/peri-loom-v1-base:ro \
  -v "$WORKER_B":/usr/local/bin/peri-loom-v1-side:ro \
  -v "$DISPATCH":/usr/local/bin/rust-dispatch:ro \
  -v "$DEV":/app/prototypes/v1/platform/dev.py:ro \
  "$IMAGE" --run-dir /data/peri --backend local --listen 127.0.0.1:"$port" --no-build >/dev/null

conn=$legdir/connection.json
for _ in $(seq 1 180); do
  docker exec "$container" test -f /data/peri/connection.json 2>/dev/null && break
  sleep 1
done
docker exec "$container" test -f /data/peri/connection.json
docker cp "$container":/data/peri/connection.json "$conn" >/dev/null
chmod 600 "$conn"
python3 "$SEED" "$conn" > "$legdir/seed.txt" 2>&1

# topology before the kill
docker exec "$container" sh -c '
  for cmd in /proc/[0-9]*/cmdline; do
    first=$(tr "\0" "\n" < "$cmd" 2>/dev/null | head -1)
    case "$first" in
      python3|*/python3) echo "python3 pid=${cmd#/proc/}" ;;
      */peri-platform) echo "platform pid=${cmd#/proc/}" ;;
      */peri-loom-v1-base) echo "worker-base pid=${cmd#/proc/}" ;;
      */peri-loom-v1-side) echo "worker-side pid=${cmd#/proc/}" ;;
    esac
  done' > "$legdir/topology-before.txt" 2>&1
python3 - "$conn" "$legdir/write.json" <<'PY'
import json, sys, urllib.request
connection, out = sys.argv[1], sys.argv[2]
document = json.load(open(connection))
endpoint = document["endpoint"].rstrip("/")
key = document["project_api_key"]
def call(path, body):
    request = urllib.request.Request(endpoint + path,
        data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["result"]
opened = call("/v1/sql/open", {"database": document["database"]})
session = opened["session"]
try:
    call("/v1/sql/query", {"session": session, "sql": "CREATE TABLE IF NOT EXISTS r76_rows(id INTEGER PRIMARY KEY, value TEXT)"})
    result = call("/v1/sql/query", {"session": session, "sql": "INSERT INTO r76_rows(value) VALUES ('r76-acked')"})
finally:
    call("/v1/sql/close", {"session": session})
json.dump({"insert": result}, open(out, "w"), indent=2)
print(json.dumps({"insert": result}))
PY
python3 "$WAIT" "$conn" "$legdir/metrics-before-kill.json" "$legdir/settle-before-kill.json" --timeout 40 > "$legdir/settle-before-kill.txt" 2>&1

dev_pid=$(awk -F'pid=' '/python3 pid=/{split($2,a,"/"); print a[1]; exit}' "$legdir/topology-before.txt")
platform_pid=$(awk -F'pid=' '/platform pid=/{split($2,a,"/"); print a[1]; exit}' "$legdir/topology-before.txt")
echo "dev_pid=$dev_pid platform_pid=$platform_pid" | tee "$legdir/pids.txt"
[ -n "$dev_pid" ] && [ -n "$platform_pid" ]

docker exec "$container" python3 -c "import os,signal; os.kill($dev_pid, signal.SIGSTOP)"
docker exec "$container" python3 -c "import os,signal; os.kill($platform_pid, signal.SIGKILL)"
sleep 2
# A killed child whose parent is SIGSTOPped stays a zombie until it is reaped;
# that is death, not liveness. Anything other than gone/Z means the kill failed.
docker exec "$container" sh -c "
if [ -e /proc/$platform_pid/stat ]; then
  state=\$(awk '{print \$3}' /proc/$platform_pid/stat)
  echo \"platform_state=\$state\"
else
  echo platform_state=gone
fi" > "$legdir/kill.txt" 2>&1
if ! grep -qE 'platform_state=(gone|Z)' "$legdir/kill.txt"; then
  echo "platform survived SIGKILL: $(cat "$legdir/kill.txt")" >&2
  exit 1
fi

# direct platform restart on the same run directory
docker exec -d -u 10001:10001 -e PERI_HRANA_EXPERIMENTAL=1 "$container" \
  /usr/local/bin/peri-platform -config /data/peri/platform.json
ready=0
for _ in $(seq 1 120); do
  if python3 "$SNAP" "$conn" "$legdir/metrics-after-restart.json" >/dev/null 2>&1; then ready=1; break; fi
  sleep 1
done
[ "$ready" = 1 ] || { echo "direct platform restart did not become ready" >&2; exit 1; }

python3 - "$conn" "$legdir/read-after-restart.json" <<'PY'
import json, sys, urllib.request
connection, out = sys.argv[1], sys.argv[2]
document = json.load(open(connection))
endpoint = document["endpoint"].rstrip("/")
key = document["project_api_key"]
def call(path, body):
    request = urllib.request.Request(endpoint + path,
        data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["result"]
session = call("/v1/sql/open", {"database": document["database"]})["session"]
try:
    rows = call("/v1/sql/query", {"session": session, "sql": "SELECT value FROM r76_rows ORDER BY id"})
finally:
    call("/v1/sql/close", {"session": session})
json.dump({"rows": rows}, open(out, "w"), indent=2)
print(json.dumps({"rows": rows}))
PY

python3 "$WAIT" "$conn" "$legdir/metrics-final.json" "$legdir/settle-final.json" --timeout 40 > "$legdir/settle-final.txt" 2>&1
docker exec "$container" sh -c 'cat /data/peri/audit/events.json /data/peri/audit/events.json.segment.* 2>/dev/null | wc -l' | tr -d ' ' > "$legdir/audit-count.txt"

# graceful SIGTERM to the direct platform process
new_pid=$(docker exec "$container" sh -c '
  for cmd in /proc/[0-9]*/cmdline; do
    first=$(tr "\0" "\n" < "$cmd" 2>/dev/null | head -1)
    case "$first" in */peri-platform) echo "${cmd#/proc/}";; esac
  done' | head -1 | sed 's#/cmdline##')
echo "restarted_platform_pid=$new_pid" >> "$legdir/pids.txt"
docker exec "$container" python3 -c "import os,signal; os.kill($new_pid, signal.SIGTERM)" || true
sleep 3
docker cp "$container":/data/peri/audit "$legdir/audit" >/dev/null 2>&1 || true
docker cp "$container":/data/peri/logs "$legdir/logs" >/dev/null 2>&1 || true
docker logs "$container" > "$legdir/container.txt" 2>&1 || true
docker stop -t 15 "$container" >/dev/null 2>&1 || true
docker inspect "$container" --format '{{.State.ExitCode}}' > "$legdir/stop-exit.txt" 2>/dev/null || true
docker rm "$container" >/dev/null 2>&1 || true
[ -d "$legdir/audit" ] && python3 "$VERIFY_AUDIT" "$legdir/audit" > "$legdir/audit-verify.json" 2> "$legdir/audit-verify.err" || true
echo "kill-restart smoke done"

rm -f "$conn"
printf '%s\n' "fence-kill" >> "$ROOT/deleted-connections.log"
