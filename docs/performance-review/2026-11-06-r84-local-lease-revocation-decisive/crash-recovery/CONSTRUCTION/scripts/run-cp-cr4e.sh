#!/usr/bin/env bash
# r84 CP-CR4E 构造探针（标定；在 Gate 0 之前；不是性能腿）
#
# 判据：criteria.json 的 correctness.construction_probe.items[CP-CR4E]
#       （interval=1000、恰好 1 个库、保持 1 个 SQL 会话、3/3 循环、标定阶段不得 kill -9）
# 脚本：本目录的 cp_cr4e.py（逐字节取自 R83 f75ff67a 的 blob 19d829db…，见 SOURCE.md）
set -uo pipefail
WT=/private/tmp/r84-construction/wt
D="$WT/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
C="$D/crash-recovery/CONSTRUCTION"
A="${R84_ARCHIVE:-/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA}"
SCRATCH="${R84_CP_SCRATCH:-/private/tmp/r84-stageA-exec/cp}"
PORT="${R84_CP_PORT:-24212}"
ATTEMPT="${R84_CP_ATTEMPT:-1}"
SEED="$WT/docs/performance-review/2026-11-04-r56-cursor-page-pipeline/fixture/seed_fixture.py"

SUFFIX=""
if [ "$ATTEMPT" -gt 1 ]; then SUFFIX="-attempt$ATTEMPT"; fi
RUNDIR="$SCRATCH/CP-CR4E$SUFFIX/run"
LOGDIR="$SCRATCH/CP-CR4E$SUFFIX"
DIAG="$LOGDIR/diag"
LAUNCHERLOG="$LOGDIR/launcher.log"
CRED="$LOGDIR/credential.txt"
if [ "$ATTEMPT" -gt 1 ]; then
  OUT="$C/CP-CR4E/attempt-$ATTEMPT"
else
  OUT="$C/CP-CR4E"
fi
mkdir -p "$LOGDIR" "$OUT" "$DIAG"
chmod 700 "$LOGDIR" "$DIAG"

if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "PORT_BUSY $PORT" >&2
  exit 90
fi

argv_json="$OUT/argv.json"
started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
python3 -B - "$argv_json" "$started" <<PY
import json, sys, pathlib
pathlib.Path(sys.argv[1]).write_text(json.dumps({
  "probe": "CP-CR4E", "attempt": $ATTEMPT, "started_utc": sys.argv[2],
  "wrapper": "run-cp-cr4e.sh",
  "script": "$C/CP-CR4E/scripts/cp_cr4e.py",
  "run_dir": "$RUNDIR", "out": "$OUT", "port": $PORT,
  "diag_dir": "$DIAG",
  "dev_py": "$A/src/cand/prototypes/v1/platform/dev.py",
  "platform": "$A/bin/peri-platform-cand",
  "worker": "$A/bin/peri-loom-cand",
  "peri": "$A/bin/peri",
  "seed": "$SEED", "launcher_log": "$LAUNCHERLOG",
  "credential_file": "<scratch>/credential.txt (0600, not committed)",
  "env": {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "1000", "PERI_NATIVE_GATE_TRACE": "1",
          "PERI_DIAG_SLOW": "1", "PERI_DIAG_RPC_LINK": "1"},
  "interval_ms": 1000, "cycles": 3, "label": "calibration",
}, ensure_ascii=False, indent=2) + "\n")
PY

ulimit -n 92160
python3 -B "$C/CP-CR4E/scripts/cp_cr4e.py" \
  --run-dir "$RUNDIR" \
  --out "$OUT" \
  --dev-py "$A/src/cand/prototypes/v1/platform/dev.py" \
  --platform "$A/bin/peri-platform-cand" \
  --worker "$A/bin/peri-loom-cand" \
  --peri "$A/bin/peri" \
  --port "$PORT" \
  --seed "$SEED" \
  --launcher-log "$LAUNCHERLOG" \
  --diag-dir "$DIAG" \
  --credential-file "$CRED" \
  --interval-ms 1000 \
  --cycles 3 \
  --label calibration
rc=$?

python3 -B - "$argv_json" "$rc" <<PY
import json, pathlib, sys, time
p = pathlib.Path(sys.argv[1])
doc = json.loads(p.read_text())
doc["exit_code"] = int(sys.argv[2])
doc["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
PY
echo "CP-CR4E attempt=$ATTEMPT exit=$rc out=$OUT"
exit "$rc"
