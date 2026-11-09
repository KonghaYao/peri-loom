#!/usr/bin/env bash
# r84 CP-CR2 构造探针（在 Gate 0 之前；不是性能腿）
#
# 判据：criteria.json 的 correctness.construction_probe.items[CP-CR2]
#       + protocol.md §13 + adversarial.md §7
# 脚本：本目录的 cp_cr2.py（逐字节取自 R83 f75ff67a 的 blob eaec85f8…，见 SOURCE.md）
#
# 可覆盖的环境变量（默认值 = 本轮实际使用值）：
#   R84_ARCHIVE     归档根（默认 /Users/kk/code/peri-loom/.peri/artifacts/r84-stageA）
#   R84_CP_SCRATCH  运行目录根（默认 /private/tmp/r84-stageA-exec/cp）
#   R84_CP_PORT     端口（默认 24200，落在构造探针端口段）
#   R84_CP_ATTEMPT  尝试序号（默认 1；>1 时输出到 attempt-<n>/、run 目录加后缀）
set -uo pipefail
WT=/private/tmp/r84-construction/wt
D="$WT/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
C="$D/crash-recovery/CONSTRUCTION"
A="${R84_ARCHIVE:-/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA}"
SCRATCH="${R84_CP_SCRATCH:-/private/tmp/r84-stageA-exec/cp}"
PORT="${R84_CP_PORT:-24200}"
ATTEMPT="${R84_CP_ATTEMPT:-1}"
SEED="$WT/docs/performance-review/2026-11-04-r56-cursor-page-pipeline/fixture/seed_fixture.py"

SUFFIX=""
if [ "$ATTEMPT" -gt 1 ]; then SUFFIX="-attempt$ATTEMPT"; fi
RUNDIR="$SCRATCH/CP-CR2$SUFFIX/run"
LOGDIR="$SCRATCH/CP-CR2$SUFFIX"
LAUNCHERLOG="$LOGDIR/launcher.log"
if [ "$ATTEMPT" -gt 1 ]; then
  OUT="$C/CP-CR2/attempt-$ATTEMPT"
else
  OUT="$C/CP-CR2"
fi
mkdir -p "$LOGDIR" "$OUT"

if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "PORT_BUSY $PORT" >&2
  exit 90
fi

argv_json="$OUT/argv.json"
started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
python3 -B - "$argv_json" "$started" <<PY
import json, sys, pathlib
pathlib.Path(sys.argv[1]).write_text(json.dumps({
  "probe": "CP-CR2", "attempt": $ATTEMPT, "started_utc": sys.argv[2],
  "wrapper": "run-cp-cr2.sh",
  "script": "$C/CP-CR2/scripts/cp_cr2.py",
  "run_dir": "$RUNDIR", "out": "$OUT", "port": $PORT,
  "dev_py": "$A/src/cand/prototypes/v1/platform/dev.py",
  "platform": "$A/bin/peri-platform-cand",
  "worker": "$A/bin/peri-loom-cand",
  "seed": "$SEED",
  "launcher_log": "$LAUNCHERLOG",
  "env": {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "50", "PERI_NATIVE_GATE_TRACE": "1"},
}, ensure_ascii=False, indent=2) + "\n")
PY

ulimit -n 92160
python3 -B "$C/CP-CR2/scripts/cp_cr2.py" \
  --run-dir "$RUNDIR" \
  --out "$OUT" \
  --dev-py "$A/src/cand/prototypes/v1/platform/dev.py" \
  --platform "$A/bin/peri-platform-cand" \
  --worker "$A/bin/peri-loom-cand" \
  --port "$PORT" \
  --seed "$SEED" \
  --launcher-log "$LAUNCHERLOG"
rc=$?

python3 -B - "$argv_json" "$rc" <<PY
import json, pathlib, sys, time
p = pathlib.Path(sys.argv[1])
doc = json.loads(p.read_text())
doc["exit_code"] = int(sys.argv[2])
doc["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
PY
echo "CP-CR2 attempt=$ATTEMPT exit=$rc out=$OUT"
exit "$rc"
