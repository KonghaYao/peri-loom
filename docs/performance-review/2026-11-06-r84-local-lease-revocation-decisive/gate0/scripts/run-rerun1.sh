#!/usr/bin/env bash
# r84 Gate 0 rerun1 —— 固定顺序、单 epoch、任一失败即停。
#
# 目的：只修复 D-01 的顺序偏离。判据零改动；不重跑到通过。
# 前置：三项构造探针已 CONSTRUCTED（crash-recovery/CONSTRUCTION/ORDER.json）。
# 预算：Gate 0-X1 计为第 2/2 次；失败即 NP-INSTRUMENT，不再有第 3 次。
#
# 用法：bash gate0/scripts/run-rerun1.sh       （输出 tee 到 gate0/rerun1/run.log）
set -uo pipefail

WT=/private/tmp/r84-construction/wt
D="$WT/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
A="${R84_ARCHIVE:-/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA}"
export R84_G0_WORK="${R84_G0_WORK:-/private/tmp/r84-stageA-exec/g0-rerun1}"
export R84_G0_RUNS="${R84_G0_RUNS:-/private/tmp/r84-stageA-exec/runs-rerun1}"
export R84_G0_RAW="$D/gate0/raw"
export R84_G0_BIN="$A/bin"
export R84_G0_DEV_PY="$A/src/cand/prototypes/v1/platform/dev.py"
export R84_G0_X1_PORTS="${R84_G0_X1_PORTS:-25099,25084}"
export PYTHONDONTWRITEBYTECODE=1
S="$D/gate0/scripts"
LOG="$D/gate0/rerun1/run.log"
FAILED="$D/gate0/rerun1/FAILED.md"
CAND_TREE=/private/tmp/r84-stageA-exec/src/cand/prototypes/v1

mkdir -p "$R84_G0_WORK" "$R84_G0_RUNS" "$R84_G0_RAW" "$(dirname "$LOG")"
ulimit -n 92160

step() {
  local name="$1"; shift
  echo "==================================================================" | tee -a "$LOG"
  echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] STEP $name :: $*" | tee -a "$LOG"
  "$@" 2>&1 | tee -a "$LOG"
  local rc=${PIPESTATUS[0]}
  echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] STEP $name exit=$rc" | tee -a "$LOG"
  return $rc
}

fail() {
  local name="$1" rc="$2"
  {
    echo "# rerun1 FAILED — $name (exit=$rc)"
    echo
    echo "- 时间（UTC）：$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "- 失败步骤：\`$name\`（exit=$rc）"
    echo "- 处理：按 \`gate0/rerun1/PRECOMMIT.md\` 的停止规则，**不进入 performance 阶段**；"
    echo "  Gate 0-X1 若已用掉第 2/2 次，则不再有第 3 次，\`concurrency_x1\` 与 \`soak\` 同时 \`NP-INSTRUMENT\`。"
    echo "- 原始输出：\`gate0/rerun1/run.log\`；raw 证据：\`gate0/raw/\`。"
    echo "- 未清 marker、未强启、未删卷、未裁减测试集。"
  } > "$FAILED"
  echo "RERUN1_FAILED $name rc=$rc" | tee -a "$LOG"
  exit "$rc"
}

echo "=== rerun1 环境 ===" | tee -a "$LOG"
{
  echo "R84_G0_WORK=$R84_G0_WORK"
  echo "R84_G0_RUNS=$R84_G0_RUNS"
  echo "R84_G0_RAW=$R84_G0_RAW"
  echo "R84_G0_BIN=$R84_G0_BIN"
  echo "R84_G0_DEV_PY=$R84_G0_DEV_PY"
  echo "R84_G0_X1_PORTS=$R84_G0_X1_PORTS"
  echo "started_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  shasum -a 256 "$R84_G0_BIN"/peri "$R84_G0_BIN"/peri-loom-base "$R84_G0_BIN"/peri-loom-cand \
    "$R84_G0_BIN"/peri-platform-base "$R84_G0_BIN"/peri-platform-cand "$R84_G0_DEV_PY"
} | tee -a "$LOG"

# ---- G0-1 / G0-2 / G0-6(F) / G0-8 ----
step g01 python3 -B "$S/g01.py" || fail g01 $?
step g01_eval python3 -B "$S/g01_eval.py" || fail g01_eval $?
# ---- G0-5（A / C0 / B0 三臂）----
step g05_all python3 -B "$S/g05.py" all || fail g05_all $?
# ---- G0-3 ----
step g03 python3 -B "$S/g03.py" || fail g03 $?
# ---- G0-4 ----
step g04 python3 -B "$S/g04.py" || fail g04 $?
# ---- G0-4 的 Rust harness ----
echo "==================================================================" | tee -a "$LOG"
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] STEP g04_rust_harness" | tee -a "$LOG"
( cd "$CAND_TREE" && ulimit -n 92160 && cargo test --release --locked \
    --test lease_revalidation a_renewal_that_the_worker_has_not_seen_does_not_invalidate ) \
  > "$D/gate0/raw/g0-4-rust-harness.log" 2>&1
rh=$?
cat "$D/gate0/raw/g0-4-rust-harness.log" | tail -20 | tee -a "$LOG"
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] STEP g04_rust_harness exit=$rh" | tee -a "$LOG"
[ $rh -eq 0 ] || fail g04_rust_harness $rh
# ---- G0-6（C 臂）----
step g06_c python3 -B "$S/g06_c.py" || fail g06_c $?
# ---- G0-7（八次注入）+ 注入后主栈 ----
step g07 python3 -B "$S/g07.py" || fail g07 $?
step g0_7_post python3 -B "$S/g0_7_post.py" || fail g0_7_post $?

# ---- 派生 eval（G0-2 的 diff、G0-4/5/6/8 的 eval）----
# 说明：eval_rest.py 不依赖 X1 产物，因此在 X1 之前运行，用于执行「8 门全 PASS 才开跑 X1」的停止规则。
step eval_rest python3 -B "$S/eval_rest.py" || fail eval_rest $?

# ---- 开跑前筛查：只求值 G0-1…G0-8，写 scratch，不碰 canonical ----
echo "==================================================================" | tee -a "$LOG"
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] STEP gatecheck_8（R84_G0_SKIP_X1=1）" | tee -a "$LOG"
R84_G0_SKIP_X1=1 R84_G0_RESULTS_OUT="$R84_G0_WORK/gate0-results.partial.json" \
  python3 -B "$S/build_results.py" 2>&1 | tee -a "$LOG"
gc=${PIPESTATUS[0]}
[ $gc -eq 0 ] || fail gatecheck_8 $gc
partial_status=$(python3 -B -c "import json,sys;print(json.load(open(sys.argv[1]))['status'])" \
  "$R84_G0_WORK/gate0-results.partial.json")
echo "gatecheck_8 status=$partial_status" | tee -a "$LOG"
[ "$partial_status" = "PASS" ] || fail gatecheck_8_not_pass 1

# ---- Gate 0-X1（第 2/2 次；失败即 NP-INSTRUMENT，不重跑）----
step g0_x1 python3 -B "$S/g0_x1.py" || fail g0_x1 $?

# ---- canonical 产物 ----
step build_results python3 -B "$S/build_results.py" || fail build_results $?

echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] RERUN1_DONE" | tee -a "$LOG"
python3 -B -c "
import json,sys
d=json.load(open(sys.argv[1]))
print('status:', d['status'])
print('gates:', [(g['id'], g['status']) for g in d['gates']])
" "$D/gate0/gate0-results.json" | tee -a "$LOG"
