#!/usr/bin/env bash
# r84 CP-CR3 构造探针 —— 候选臂（在 Gate 0 之前；不是性能腿）
#
# 判据：criteria.json 的 correctness.construction_probe.items[CP-CR3]（含 revision 3 的 base 对照臂）
# 脚本：本目录的 cp_cr3.py（逐字节取自 R83 f75ff67a 的 blob 2d9ab6ed…，见 SOURCE.md）
#
# 臂序：先跑 base 对照臂（run-cp-cr3-base.sh），再跑候选臂（本脚本）；两臂同 fixture、同命令、同 run-dir 结构。
set -uo pipefail
WT=/private/tmp/r84-construction/wt
D="$WT/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
C="$D/crash-recovery/CONSTRUCTION"
A="${R84_ARCHIVE:-/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA}"
SCRATCH="${R84_CP_SCRATCH:-/private/tmp/r84-stageA-exec/cp}"
PORT="${R84_CP_PORT:-24210}"
ATTEMPT="${R84_CP_ATTEMPT:-1}"
SEED="$WT/docs/performance-review/2026-11-04-r56-cursor-page-pipeline/fixture/seed_fixture.py"
ROLE="${R84_CR3_ROLE:-candidate}"

if [ "$ROLE" = "base" ]; then
  WORKER="$A/bin/peri-loom-base"
  PLATFORM="$A/bin/peri-platform-base"
  IDDIR="$C/CP-CR3/base-control"
else
  WORKER="$A/bin/peri-loom-cand"
  PLATFORM="$A/bin/peri-platform-cand"
  IDDIR="$C/CP-CR3"
fi

SUFFIX=""
if [ "$ATTEMPT" -gt 1 ]; then SUFFIX="-attempt$ATTEMPT"; fi
RUNDIR="$SCRATCH/CP-CR3-$ROLE$SUFFIX/run"
LOGDIR="$SCRATCH/CP-CR3-$ROLE$SUFFIX"
LAUNCHERLOG="$LOGDIR/launcher.log"
CRED="$LOGDIR/credential.txt"       # 私有目录内，600；绝不写入 $D 或 git
if [ "$ATTEMPT" -gt 1 ]; then
  OUT="$IDDIR/attempt-$ATTEMPT"
else
  OUT="$IDDIR"
fi
mkdir -p "$LOGDIR" "$OUT"
chmod 700 "$LOGDIR"

if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "PORT_BUSY $PORT" >&2
  exit 90
fi

argv_json="$OUT/argv-$ROLE.json"
started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
python3 -B - "$argv_json" "$started" "$ROLE" <<PY
import json, sys, pathlib
pathlib.Path(sys.argv[1]).write_text(json.dumps({
  "probe": "CP-CR3", "role": sys.argv[3], "attempt": $ATTEMPT, "started_utc": sys.argv[2],
  "wrapper": "run-cp-cr3.sh",
  "script": "$C/CP-CR3/scripts/cp_cr3.py",
  "run_dir": "$RUNDIR", "out": "$OUT", "port": $PORT,
  "dev_py": "$A/src/cand/prototypes/v1/platform/dev.py",
  "platform": "$PLATFORM", "worker": "$WORKER", "peri": "$A/bin/peri",
  "seed": "$SEED", "launcher_log": "$LAUNCHERLOG",
  "credential_file": "<scratch>/credential.txt (0600, not committed)",
  "env": {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "50"},
}, ensure_ascii=False, indent=2) + "\n")
PY

ulimit -n 92160
python3 -B "$C/CP-CR3/scripts/cp_cr3.py" \
  --role "$ROLE" \
  --run-dir "$RUNDIR" \
  --out "$OUT" \
  --dev-py "$A/src/cand/prototypes/v1/platform/dev.py" \
  --platform "$PLATFORM" \
  --worker "$WORKER" \
  --peri "$A/bin/peri" \
  --port "$PORT" \
  --seed "$SEED" \
  --launcher-log "$LAUNCHERLOG" \
  --credential-file "$CRED"
rc=$?

python3 -B - "$argv_json" "$rc" <<PY
import json, pathlib, sys, time
p = pathlib.Path(sys.argv[1])
doc = json.loads(p.read_text())
doc["exit_code"] = int(sys.argv[2])
doc["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
PY
echo "CP-CR3 role=$ROLE attempt=$ATTEMPT exit=$rc out=$OUT"
exit "$rc"
