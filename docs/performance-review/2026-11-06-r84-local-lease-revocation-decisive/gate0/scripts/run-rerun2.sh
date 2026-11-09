#!/usr/bin/env bash
# r84 Gate 0 rerun2 —— 固定顺序、单 epoch、任一失败即停。
#
# 目的：把 rerun1 因「驱动时序缺陷」中止的同一套判据完整重跑一次（epoch = rerun2）。
#   判据零改动：不碰 criteria.json / gate0.md / 任何断言表达式；不重新冻结。
#   唯一的行为差异是**运行器调度**：g07.py 结束与注入后主栈启动之间插入 >= 2 s 的真实间隔，
#   并在起栈前断言两者不在同一整秒（见 gate0/rerun2/SUPERSEDES.md 的裁定 1）。
# 前置：三项构造探针已 CONSTRUCTED（crash-recovery/CONSTRUCTION/ORDER.json，取自 attempt-1）。
# 预算：Gate 0-X1 沿用 rerun1 占用但未使用的第 2/2 个槽位；本轮只允许**一次** g0_x1.py，
#       失败即 NP-INSTRUMENT，不得跑第 2 次、更不得跑第 3 次。
#
# 用法：bash gate0/scripts/run-rerun2.sh       （输出 tee 到 gate0/rerun2/run.log）
set -uo pipefail

WT=/private/tmp/r84-construction/wt
D="$WT/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
A="${R84_ARCHIVE:-/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA}"
EPOCH="$D/gate0/rerun2"
export R84_G0_WORK="${R84_G0_WORK:-/private/tmp/r84-stageA-exec/g0-rerun2}"
export R84_G0_RUNS="${R84_G0_RUNS:-/private/tmp/r84-stageA-exec/runs-rerun2}"
export R84_G0_RAW="$EPOCH/raw"
export R84_G0_BIN="$A/bin"
export R84_G0_DEV_PY="$A/src/cand/prototypes/v1/platform/dev.py"
export R84_G0_X1_PORTS="${R84_G0_X1_PORTS:-25099,25084}"
export R84_G0_RERUN_DIR="$EPOCH"
export R84_G0_EVIDENCE_PREFIX="gate0/rerun2/raw"
export R84_G0_RESULTS_OUT="$EPOCH/gate0-results.json"
export R84_G0_SUMMARY_OUT="$EPOCH/summary.md"
export PYTHONDONTWRITEBYTECODE=1
S="$D/gate0/scripts"
LOG="$EPOCH/run.log"
FAILED="$EPOCH/FAILED.md"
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
    echo "# rerun2 FAILED — $name (exit=$rc)"
    echo
    echo "- 时间（UTC）：$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "- 失败步骤：\`$name\`（exit=$rc）"
    echo "- 处理：按 \`gate0/rerun2/PRECOMMIT.md\` 的停止规则，**不进入 performance 阶段**；"
    echo "  Gate 0-X1 若已用掉本轮唯一一次机会，则不再有下一次，\`concurrency_x1\` 与 \`soak\` 同时 \`NP-INSTRUMENT\`。"
    echo "- 原始输出：\`gate0/rerun2/run.log\`；raw 证据：\`gate0/rerun2/raw/\`。"
    echo "- rerun1 的证据（\`gate0/rerun1/\`、\`gate0/raw/\`）完整保留、未被覆盖。"
    echo "- 未清 marker、未强启、未删卷、未裁减测试集、未就地放宽任何断言。"
  } > "$FAILED"
  echo "RERUN2_FAILED $name rc=$rc" | tee -a "$LOG"
  exit "$rc"
}

# ---- 裁定 1：G0-7 的驱动时序间隔（只增加约束，不改任何断言）------------------
# g07.py 在文件末尾（g07.py:111）写 started_utc，g0_7_post.py 在开头（g0_7_post.py:25）写
# started_utc；build_results.py:339 用 `post.started_utc > g7.started_utc`（整秒字符串比较）
# 编码「注入后主栈建立」这一顺序谓词。rerun1 里两次事件落在同一整秒，导致假 FAIL。
# 这里在**运行器**（而不是脚本）里插入真实等待并断言间隔，使真实世界满足该谓词。
g07_timestamp_gap() {
  local inj="$R84_G0_RAW/g0-7-injection.json"
  [ -f "$inj" ] || { echo "g07_gap: missing $inj" | tee -a "$LOG"; return 1; }
  local g07_utc g07_epoch
  g07_utc=$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["started_utc"])' "$inj")
  g07_epoch=$(python3 -B -c 'import calendar,time,sys;print(calendar.timegm(time.strptime(sys.argv[1],"%Y-%m-%dT%H:%M:%SZ")))' "$g07_utc")
  echo "g07_gap: g07.started_utc=$g07_utc (epoch=$g07_epoch); sleeping 2 s before the post-injection stack" | tee -a "$LOG"
  sleep 2
  local now delta
  now=$(date -u +%s)
  delta=$((now - g07_epoch))
  echo "g07_gap: now=$(date -u +%Y-%m-%dT%H:%M:%SZ) delta=${delta}s (require >= 2 s; i.e. different whole second)" | tee -a "$LOG"
  [ "$delta" -ge 2 ] || { echo "g07_gap: FAILED delta=${delta}s" | tee -a "$LOG"; return 1; }
  return 0
}

g07_post_gap_check() {
  local inj="$R84_G0_RAW/g0-7-injection.json" post="$R84_G0_RAW/g0-7-post-injection.json"
  python3 -B - "$inj" "$post" <<'PY' 2>&1 | tee -a "$LOG"
import json, sys
inj = json.load(open(sys.argv[1]))
post = json.load(open(sys.argv[2]))
g7, p = inj["started_utc"], post["started_utc"]
print("g07_post_gap: g07.started_utc=%s post.started_utc=%s strict_gt=%s" % (g7, p, p > g7))
sys.exit(0 if p > g7 else 1)
PY
}

echo "=== rerun2 环境 ===" | tee -a "$LOG"
{
  echo "EPOCH=rerun2（rerun1 在 G0-7 中止；本 epoch 复用其未使用的 X1 第 2/2 槽位）"
  echo "R84_G0_WORK=$R84_G0_WORK"
  echo "R84_G0_RUNS=$R84_G0_RUNS"
  echo "R84_G0_RAW=$R84_G0_RAW"
  echo "R84_G0_BIN=$R84_G0_BIN"
  echo "R84_G0_DEV_PY=$R84_G0_DEV_PY"
  echo "R84_G0_X1_PORTS=$R84_G0_X1_PORTS"
  echo "R84_G0_RERUN_DIR=$R84_G0_RERUN_DIR"
  echo "R84_G0_EVIDENCE_PREFIX=$R84_G0_EVIDENCE_PREFIX"
  echo "R84_G0_RESULTS_OUT=$R84_G0_RESULTS_OUT"
  echo "R84_G0_SUMMARY_OUT=$R84_G0_SUMMARY_OUT"
  echo "started_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  shasum -a 256 "$R84_G0_BIN"/peri "$R84_G0_BIN"/peri-loom-base "$R84_G0_BIN"/peri-loom-cand \
    "$R84_G0_BIN"/peri-platform-base "$R84_G0_BIN"/peri-platform-cand "$R84_G0_DEV_PY"
} | tee -a "$LOG"

# ---- 开跑前筛查（端口/资源/二进制 sha），见 PRECOMMIT §5 ----
preflight() {
  local rc=0
  echo "--- port scan 25084-25099 ---" | tee -a "$LOG"
  local busy
  busy=$(lsof -nP -iTCP -sTCP:LISTEN 2>/dev/null | awk '{print $9}' \
         | grep -E ':(2508[4-9]|2509[0-9])$' || true)
  if [ -n "$busy" ]; then echo "PORTS_BUSY: $busy" | tee -a "$LOG"; rc=1; else echo "ports 25084-25099 free" | tee -a "$LOG"; fi
  echo "--- resource ---" | tee -a "$LOG"
  local prc
  python3 -B - <<'PY' 2>&1 | tee -a "$LOG"
import re, subprocess
vm = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
def val(key):
    m = re.search(r"%s:\s+([0-9.]+)" % re.escape(key), vm)
    return int(m.group(1).rstrip('.')) if m else 0
page = 16384
reclaimable = (val("Pages free") + val("Pages inactive") + val("Pages speculative")) * page / (1024**3)
free_gb = float(subprocess.run(["df", "-g", "/private/tmp"], capture_output=True, text=True)
                .stdout.splitlines()[1].split()[3])
print("reclaimable_gib_with_inactive=%.3f (>=3.0) disk_free_gb=%.3f (>=8.0)" % (reclaimable, free_gb))
raise SystemExit(0 if reclaimable >= 3.0 and free_gb >= 8.0 else 1)
PY
  prc=${PIPESTATUS[0]}
  [ "$prc" -eq 0 ] || rc=1
  echo "--- dev.py sha（候选 10c44c8a…；禁止用 base 版起栈）---" | tee -a "$LOG"
  local devsha
  devsha=$(shasum -a 256 "$R84_G0_DEV_PY" | awk '{print $1}')
  echo "R84_G0_DEV_PY sha256=$devsha" | tee -a "$LOG"
  [ "${devsha#10c44c8a}" != "$devsha" ] || { echo "DEV_PY_NOT_CANDIDATE" | tee -a "$LOG"; rc=1; }
  return $rc
}

step preflight preflight || fail preflight $?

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
  > "$R84_G0_RAW/g0-4-rust-harness.log" 2>&1
rh=$?
tail -20 "$R84_G0_RAW/g0-4-rust-harness.log" | tee -a "$LOG"
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] STEP g04_rust_harness exit=$rh" | tee -a "$LOG"
[ $rh -eq 0 ] || fail g04_rust_harness $rh
# ---- G0-6（C 臂）----
step g06_c python3 -B "$S/g06_c.py" || fail g06_c $?
# ---- G0-7（八次注入）----
step g07 python3 -B "$S/g07.py" || fail g07 $?
# ---- 裁定 1：g07 → 注入后主栈 之间插入真实间隔并断言不在同一整秒 ----
echo "==================================================================" | tee -a "$LOG"
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] STEP g07_timestamp_gap" | tee -a "$LOG"
g07_timestamp_gap || fail g07_timestamp_gap 1
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] STEP g07_timestamp_gap exit=0" | tee -a "$LOG"
step g0_7_post python3 -B "$S/g0_7_post.py" || fail g0_7_post $?
echo "==================================================================" | tee -a "$LOG"
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] STEP g07_post_gap_check" | tee -a "$LOG"
g07_post_gap_check || fail g07_post_gap_check 1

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

# ---- Gate 0-X1（本轮唯一一次；失败即 NP-INSTRUMENT，不重跑）----
step g0_x1 python3 -B "$S/g0_x1.py" || fail g0_x1 $?

# ---- canonical 产物（rerun2/）----
step build_results python3 -B "$S/build_results.py" || fail build_results $?

echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] RERUN2_DONE" | tee -a "$LOG"
python3 -B -c "
import json,sys
d=json.load(open(sys.argv[1]))
print('status:', d['status'])
print('gates:', [(g['id'], g['status']) for g in d['gates']])
" "$R84_G0_RESULTS_OUT" | tee -a "$LOG"
