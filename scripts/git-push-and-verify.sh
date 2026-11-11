#!/usr/bin/env bash
# 推送 + 独立校验：把「写操作」和「验证写操作」拆进两个互不影响的失败域。
#
# 为什么需要这个脚本：一次操作把 `git push` 和 `git rev-parse` 写在同一条 shell 命令里，
# push 其实成功了，但后面的 rev-parse 参数写错，最后一条命令返回 128；整条命令的退出码
# 被读成「推送失败」，后续判断与汇报全部建立在错误前提上。根因不是 push 不可靠，而是
# 同一个退出码同时承载了「写」和「验」，失败时无法判断是谁失败。
#
# 因此本脚本固定两段式：
#   阶段 1：只跑 git push，拿到退出码后立刻落定（之后任何动作都不再改写它）；
#   阶段 2：无论阶段 1 成败，都独立跑一次只读的 git ls-remote，并单独记录退出码；
#   最后用两个退出码的组合给出结论——不重试、不重推、不把「没验证到」报成「推送失败」。
#
# 边界（不要指望它做更多）：
#   - 只做「推送 + 校验」。不合并、不 rebase、不创建或切换分支、不动工作区。
#   - 不能替代独立验证；推送前该跑的测试、该看的 diff 仍然要跑。
#   - 校验失败时由人工介入；脚本不重试，也不带任何 force 语义。
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

# 自检要在一个一次性临时仓库里跑完整流程，不能碰当前工作区，所以留一个仓库定位覆盖口。
REPO_ROOT="${PERI_PUSH_VERIFY_REPO_ROOT:-${SCRIPT_REPO_ROOT}}"

# 校验阶段的墙钟上限：远端不可达时 ls-remote 会一直等，而「没等到」必须报未知，
# 不能被当成「远端没有这个引用」。
VERIFY_TIMEOUT="${PERI_PUSH_VERIFY_TIMEOUT:-30}"

GIT_OPTS=(
  -c http.lowSpeedLimit=1000
  -c http.lowSpeedTime=10
)

# 任何一个 git 调用都不允许停下来等终端输入；交互式凭证提示会让脚本在 CI 里挂死。
export GIT_TERMINAL_PROMPT=0
export GCM_INTERACTIVE=never
if [[ -z "${GIT_SSH_COMMAND:-}" ]]; then
  export GIT_SSH_COMMAND="ssh -o BatchMode=yes -o ConnectTimeout=10"
fi

WORK_DIR=""
RUN_OUT=""
RUN_RC_FILE=""
RUN_RC=0
PUSH_RC=-1
VERIFY_RC=-1
VERIFY_STATUS=""
VERIFY_REMOTE_SHA=""
BRANCH=""
REMOTE_ARG=""
REMOTE_DISPLAY=""
WANT_SHA=""

log() { printf '\033[36m[push-verify]\033[0m %s\n' "$*" >&2; }
fail() { printf '\033[31m[push-verify]\033[0m %s\n' "$*" >&2; exit 1; }

cleanup_work_dir() {
  if [[ -n "${WORK_DIR}" && -d "${WORK_DIR}" ]]; then
    rm -rf -- "${WORK_DIR}"
  fi
}
trap cleanup_work_dir EXIT

# 日志里出现的 URL 必须先过这一层：https 的 user:token@ 与裸 token@ 都要替换掉。
# 只做替换、不做判断——拿不准是不是凭据时宁可多替换。
redact() {
  sed -E \
    -e 's#(https?://)[^/@[:space:]]+:[^/@[:space:]]*@#\1<REDACTED>@#g' \
    -e 's#(https?://)[^/@[:space:]]+@#\1<REDACTED>@#g' \
    -e 's#([Bb][Ee][Aa][Rr][Ee][Rr])[[:space:]]+[^[:space:]]+#\1 <REDACTED>#g'
}

git_run() {
  git -C "${REPO_ROOT}" "${GIT_OPTS[@]}" "$@"
}

usage() {
  cat <<'USAGE'
用法：
  scripts/git-push-and-verify.sh <remote> <branch>
  scripts/git-push-and-verify.sh --self-test
  scripts/git-push-and-verify.sh --help

行为：
  阶段 1 执行 git push（不接受任何 force 参数），阶段 2 无条件执行只读的
  git ls-remote 校验；两个退出码分别保存，最后按组合给出结论。
  推送失败时不会重推，校验失败时也不会重推。

退出码：
  0  推送成功，且校验确认远端 refs/heads/<branch> 就是本地提交
  1  参数或前置条件错误（含拒绝 --force/--mirror/--delete 一类参数）；没有发起推送
  2  推送命令成功，但校验没能确认（远端不在该提交 / 校验命令失败 / 校验超时）
     —— 推送状态不确定：不要重推，先人工确认远端
  3  推送命令失败，但远端已在该提交（通常表示此前已推过或上一次部分成功后超时）
  4  推送命令失败，且远端不在该提交（远端是别的提交，或该分支不存在）
  5  推送命令失败，且校验也未能给出结论（超时/网络/认证）——远端状态未知

环境变量：
  PERI_PUSH_VERIFY_TIMEOUT     校验阶段墙钟上限（秒），默认 30
  PERI_PUSH_VERIFY_REPO_ROOT   覆盖被操作的仓库，默认是本脚本所在的仓库
USAGE
}

parse_args() {
  local arg
  local -a positional=()
  for arg in "$@"; do
    case "${arg}" in
      --force|--force=*|--force-with-lease|--force-with-lease=*|--force-if-includes|--force-if-includes=*|-f|--mirror|--mirror=*|--delete)
        fail "拒绝执行：本脚本不支持 ${arg}。推送只允许快进；确需强推请人工执行并自行承担后果"
        ;;
      -*)
        fail "未知参数：${arg}。用法：$0 <remote> <branch>（--help 查看说明）"
        ;;
      *)
        positional+=("${arg}")
        ;;
    esac
  done
  if [[ ${#positional[@]} -ne 2 ]]; then
    usage >&2
    fail "需要且只需要两个参数：<remote> <branch>（收到 ${#positional[@]} 个位置参数）"
  fi
  REMOTE_ARG="${positional[0]}"
  BRANCH="${positional[1]}"
}

preflight() {
  local url="" head_branch="" dirty=""

  command -v git >/dev/null 2>&1 || fail "找不到 git；先安装 git 并确认它在 PATH 中"
  [[ -d "${REPO_ROOT}" ]] || fail "仓库目录不存在：${REPO_ROOT}；检查脚本位置，或用 PERI_PUSH_VERIFY_REPO_ROOT 指定"
  git_run rev-parse --git-dir >/dev/null 2>&1 \
    || fail "${REPO_ROOT} 不是 git 仓库；用 PERI_PUSH_VERIFY_REPO_ROOT 指向正确的仓库"

  if [[ ! "${VERIFY_TIMEOUT}" =~ ^[0-9]+$ ]] || (( VERIFY_TIMEOUT <= 0 )); then
    fail "PERI_PUSH_VERIFY_TIMEOUT 必须是正整数秒（当前：${VERIFY_TIMEOUT}）"
  fi

  git_run check-ref-format --branch "${BRANCH}" >/dev/null 2>&1 \
    || fail "分支名不合法：${BRANCH}；用 git branch --list 确认分支名"
  git_run show-ref --verify --quiet "refs/heads/${BRANCH}" \
    || fail "本地没有分支 ${BRANCH}；先 git branch --list 查看已有分支，或先创建它"
  WANT_SHA="$(git_run rev-parse --verify --quiet "refs/heads/${BRANCH}^{commit}")" \
    || fail "无法解析 refs/heads/${BRANCH} 指向的提交"

  # 远端可以是已配置的名字，也可以是 URL/路径；解析不出来时给出可执行的下一步。
  if url="$(git_run remote get-url "${REMOTE_ARG}" 2>/dev/null)"; then
    :
  elif [[ "${REMOTE_ARG}" == *"://"* || "${REMOTE_ARG}" == */* || "${REMOTE_ARG}" == *:* ]]; then
    url="${REMOTE_ARG}"
  else
    fail "远端 ${REMOTE_ARG} 不存在；用 git remote -v 查看已配置的远端，或直接传 URL/路径"
  fi
  REMOTE_DISPLAY="$(redact <<< "${url}")"

  # 下面两条只提示、不拦截：推送的是提交，不是工作区，但它们正是「以为推了」的常见来源。
  head_branch="$(git_run rev-parse --abbrev-ref HEAD 2>/dev/null || echo "unknown")"
  if [[ "${head_branch}" != "${BRANCH}" ]]; then
    log "注意：当前检出 ${head_branch}，本次推送的是 refs/heads/${BRANCH}"
  fi
  dirty="$(git_run status --porcelain 2>/dev/null || true)"
  if [[ -n "${dirty}" ]]; then
    log "注意：工作区有未提交改动；本次只会推送已提交的 ${WANT_SHA:0:12}，未提交内容不会出现在远端"
  fi
}

# 结束子树：只 kill 直接子进程的话，git 的 ssh/curl 子进程会留在后台继续跑。
kill_process_tree() {
  local pid="$1" sig="$2" child
  if command -v pgrep >/dev/null 2>&1; then
    for child in $(pgrep -P "${pid}" 2>/dev/null || true); do
      kill_process_tree "${child}" "${sig}"
    done
  fi
  kill -"${sig}" "${pid}" 2>/dev/null || true
}

# 在墙钟上限内运行命令：stdout+stderr 落到 RUN_OUT，退出码落到 RUN_RC。
# 超时给 124，并把「超时」写进输出，调用方据此归入「未知」而不是「否定」。
# bash 3.2 没有 `wait -n`，这里用哨兵文件判断完成——`kill -0` 对已退出但未回收的
# 子进程仍返回成功，用它做循环条件会让每次调用都白等到超时。
run_with_timeout() {
  local limit_seconds="$1"
  shift
  local limit_ticks=$(( limit_seconds * 10 ))
  local ticks=0 pid=""

  : > "${RUN_OUT}"
  rm -f -- "${RUN_RC_FILE}"

  (
    rc=0
    "$@" >"${RUN_OUT}" 2>&1 || rc=$?
    printf '%s' "${rc}" > "${RUN_RC_FILE}"
  ) &
  pid=$!

  while [[ ! -s "${RUN_RC_FILE}" ]]; do
    if (( ticks >= limit_ticks )); then
      kill_process_tree "${pid}" TERM
      sleep 0.2
      kill_process_tree "${pid}" KILL
      wait "${pid}" 2>/dev/null || true
      printf '\n[push-verify] 超时：%s 秒内没有返回，不能据此判断远端内容\n' "${limit_seconds}" >> "${RUN_OUT}"
      RUN_RC=124
      return 0
    fi
    sleep 0.1
    ticks=$(( ticks + 1 ))
  done

  wait "${pid}" 2>/dev/null || true
  RUN_RC="$(cat "${RUN_RC_FILE}" 2>/dev/null || true)"
  [[ "${RUN_RC}" =~ ^[0-9]+$ ]] || RUN_RC=1
  return 0
}

# 阶段 1：推送。退出码在这里落定，之后任何步骤都不能覆盖它。
run_push() {
  local out="" rc=0
  log "阶段 1/2：git push ${REMOTE_DISPLAY} refs/heads/${BRANCH}（不带任何 force）"
  # 显式 refspec：避免同名 tag 之类的歧义，也把「推哪个 ref」固定在脚本里。
  if out="$(git_run push --porcelain "${REMOTE_ARG}" "refs/heads/${BRANCH}:refs/heads/${BRANCH}" 2>&1)"; then
    rc=0
  else
    rc=$?
  fi
  PUSH_RC="${rc}"
  if [[ -n "${out}" ]]; then
    printf '%s\n' "${out}" | redact >&2
  fi
  log "阶段 1/2 结束：git push 退出码 ${PUSH_RC}"

  # push 解析的是调用时刻的 ref，而校验用的是 preflight 解析的提交。分支在两者之间被移动时，
  # 结论会落进「不确定」而不是「失败」；这里把原因显式说出来，省掉一轮误判。
  local after=""
  after="$(git_run rev-parse --verify --quiet "refs/heads/${BRANCH}^{commit}" 2>/dev/null || true)"
  if [[ -n "${after}" && "${after}" != "${WANT_SHA}" ]]; then
    log "注意：本地 refs/heads/${BRANCH} 在推送期间从 ${WANT_SHA:0:12} 移动到 ${after:0:12}；校验以推送前解析的 ${WANT_SHA:0:12} 为准"
  fi
}

# 阶段 2：只读校验。无条件执行，这是本脚本存在的唯一理由。
run_verify() {
  local raw="" sha="" ref="" found=""

  log "阶段 2/2：git ls-remote --heads ${REMOTE_DISPLAY} refs/heads/${BRANCH}（上限 ${VERIFY_TIMEOUT}s）"
  run_with_timeout "${VERIFY_TIMEOUT}" git_run ls-remote --heads "${REMOTE_ARG}" "refs/heads/${BRANCH}"
  VERIFY_RC="${RUN_RC}"
  raw="$(cat "${RUN_OUT}" 2>/dev/null || true)"
  if [[ -n "${raw}" ]]; then
    printf '%s\n' "${raw}" | redact >&2
  fi

  VERIFY_STATUS="unknown"
  VERIFY_REMOTE_SHA=""

  # 校验命令自身失败（含超时）时一律归为 unknown：没有输出不等于「远端没有这个 ref」。
  if [[ "${VERIFY_RC}" -ne 0 ]]; then
    log "阶段 2/2 结束：校验命令自身失败（退出码 ${VERIFY_RC}），远端内容未知"
    return 0
  fi

  # ls-remote 的 pattern 会做尾部匹配，这里按第二列精确比对，避免 refs/heads/x/y 混进来。
  while IFS=$'\t' read -r sha ref; do
    if [[ -n "${sha}" && "${ref}" == "refs/heads/${BRANCH}" ]]; then
      found="${sha}"
    fi
  done <<< "${raw}"

  if [[ -z "${found}" ]]; then
    VERIFY_STATUS="absent"
  elif [[ "${found}" == "${WANT_SHA}" ]]; then
    VERIFY_STATUS="match"
    VERIFY_REMOTE_SHA="${found}"
  else
    VERIFY_STATUS="mismatch"
    VERIFY_REMOTE_SHA="${found}"
  fi
  log "阶段 2/2 结束：校验退出码 0，结果 ${VERIFY_STATUS}"
}

report() {
  local short_want="${WANT_SHA:0:12}"
  local short_remote=""
  if [[ -n "${VERIFY_REMOTE_SHA}" ]]; then
    short_remote="${VERIFY_REMOTE_SHA:0:12}"
  fi

  case "${PUSH_RC}:${VERIFY_STATUS}" in
    0:match)
      log "verdict=verified"
      log "结论：推送成功，独立校验确认 ${REMOTE_DISPLAY} 的 refs/heads/${BRANCH} 就是 ${short_want}。"
      return 0
      ;;
    0:*)
      log "verdict=push-ok-verify-failed"
      case "${VERIFY_STATUS}" in
        absent)
          log "校验结果：远端没有 refs/heads/${BRANCH}（本地是 ${short_want}）。"
          ;;
        mismatch)
          log "校验结果：远端 refs/heads/${BRANCH} 是 ${short_remote}，本地是 ${short_want}。"
          ;;
        *)
          log "校验结果：无法确认（校验命令失败或超时，退出码 ${VERIFY_RC}）。"
          ;;
      esac
      log "这是「推送状态不确定」，不等价于推送失败；脚本不会重推。先人工确认："
      log "  git ls-remote ${REMOTE_DISPLAY} refs/heads/${BRANCH}"
      log "  git fetch ${REMOTE_DISPLAY} && git log --oneline -1 FETCH_HEAD"
      return 2
      ;;
    *:match)
      log "verdict=push-failed-remote-at-commit"
      log "push 退出码 ${PUSH_RC}，但远端 refs/heads/${BRANCH} 已经是 ${short_want}。"
      log "通常表示此前已经推过，或上一次推送部分成功后超时；不需要重推，要确认重跑本脚本即可。"
      return 3
      ;;
    *:absent|*:mismatch)
      log "verdict=push-failed-remote-not-at-commit"
      if [[ "${VERIFY_STATUS}" == "absent" ]]; then
        log "push 退出码 ${PUSH_RC}，远端没有 refs/heads/${BRANCH}（本地是 ${short_want}）。"
      else
        log "push 退出码 ${PUSH_RC}，远端 refs/heads/${BRANCH} 是 ${short_remote}，本地是 ${short_want}。"
      fi
      log "推送确实没有到达目标提交。先看上面的 push 输出定位原因（权限/网络/非快进拒绝），再重跑；脚本自身不重试。"
      return 4
      ;;
    *:unknown)
      log "verdict=push-failed-verify-unknown"
      log "push 退出码 ${PUSH_RC}，校验也未能给出结论（退出码 ${VERIFY_RC}，超时/网络/认证）。"
      log "远端状态未知：既不能当成已推送，也不能当成没有推送。先手工确认："
      log "  git ls-remote ${REMOTE_DISPLAY} refs/heads/${BRANCH}"
      return 5
      ;;
  esac
  fail "内部错误：未覆盖的组合 push=${PUSH_RC} verify=${VERIFY_STATUS}"
}

main() {
  parse_args "$@"
  preflight

  WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/peri-push-verify.XXXXXX")" || fail "无法创建临时目录（TMPDIR=${TMPDIR:-/tmp}）"
  RUN_OUT="${WORK_DIR}/out"
  RUN_RC_FILE="${WORK_DIR}/rc"

  log "仓库：${REPO_ROOT}"
  log "目标远端：${REMOTE_DISPLAY}"
  log "待推送提交：refs/heads/${BRANCH} = ${WANT_SHA}"

  run_push
  run_verify
  report
}

# ---------------------------------------------------------------------------
# 自检：全部在 mktemp 目录里跑，远端是本地裸仓库，不触网、不写当前仓库。
# 用 PATH 前置的桩 git 让某个阶段失败，从而构造出两阶段的全部组合。
# ---------------------------------------------------------------------------

SELF_TEST_FAILURES=0
SELF_TEST_ASSERTIONS=0

st_pass() {
  SELF_TEST_ASSERTIONS=$(( SELF_TEST_ASSERTIONS + 1 ))
  printf '  PASS  %s\n' "$*"
}

st_fail() {
  SELF_TEST_ASSERTIONS=$(( SELF_TEST_ASSERTIONS + 1 ))
  SELF_TEST_FAILURES=$(( SELF_TEST_FAILURES + 1 ))
  printf '  FAIL  %s\n' "$*"
}

scenario() { printf '\n[scenario] %s\n' "$*"; }

# 桩 git：记录每次调用，并按环境开关让 push / ls-remote 失败或变慢，其余原样透传。
write_stub_git() {
  local path="$1"
  cat > "${path}" <<'STUB'
#!/usr/bin/env bash
set -u
printf '%s\n' "$*" >> "${STUB_LOG:?STUB_LOG 未设置}"

# 跳过 -C <path> / -c key=value 这类前置选项，定位真正的子命令。
argv=("$@")
i=0
while (( i < ${#argv[@]} )); do
  case "${argv[i]}" in
    -C|-c) i=$(( i + 2 )) ;;
    -c*|-C*) i=$(( i + 1 )) ;;
    *) break ;;
  esac
done
sub="${argv[i]:-}"

case "${sub}" in
  push)
    if [[ "${STUB_PUSH_FAIL:-0}" == "1" ]]; then
      printf 'stub git: simulated push failure\n' >&2
      exit 128
    fi
    ;;
  ls-remote)
    if [[ "${STUB_LS_REMOTE_SLEEP:-0}" != "0" ]]; then
      sleep "${STUB_LS_REMOTE_SLEEP}"
    fi
    if [[ "${STUB_LS_REMOTE_FAIL:-0}" == "1" ]]; then
      printf 'stub git: simulated ls-remote failure\n' >&2
      exit 128
    fi
    ;;
esac

exec "${REAL_GIT:?REAL_GIT 未设置}" "$@"
STUB
  chmod 755 "${path}"
}

self_test() {
  local tmp="" script="" real_git="" stub_dir="" src=""
  local remote_a="" remote_b="" remote_c="" remote_d="" remote_e=""
  local commit_one="" want="" flag=""

  SELF_TEST_FAILURES=0
  SELF_TEST_ASSERTIONS=0

  tmp="$(mktemp -d "${TMPDIR:-/tmp}/peri-push-verify-self-test.XXXXXX")" || {
    printf 'FAIL  无法创建自检临时目录\n' >&2
    return 1
  }
  trap "rm -rf -- '${tmp}'" EXIT

  script="${BASH_SOURCE[0]}"
  [[ "${script}" = /* ]] || script="$(pwd)/${script}"
  real_git="$(command -v git)" || { printf 'FAIL  自检需要 git\n' >&2; return 1; }

  stub_dir="${tmp}/stub"
  mkdir -p "${stub_dir}"
  write_stub_git "${stub_dir}/git"

  # ---- 夹具：一个源仓库 + 若干本地裸仓库当远端 ----
  src="${tmp}/src"
  mkdir -p "${src}"
  git -C "${src}" init -q
  git -C "${src}" checkout -q -b main
  git -C "${src}" -c user.name="push verify self test" \
    -c user.email="self-test@example.invalid" -c commit.gpgsign=false \
    commit -q --allow-empty -m "one"
  commit_one="$(git -C "${src}" rev-parse HEAD)"

  remote_a="${tmp}/remote-a.git"
  remote_b="${tmp}/remote-b.git"
  remote_c="${tmp}/remote-c.git"
  remote_d="${tmp}/remote-d.git"
  remote_e="${tmp}/remote-e.git"
  git init -q --bare "${remote_a}"
  git init -q --bare "${remote_b}"
  git init -q --bare "${remote_c}"
  git init -q --bare "${remote_d}"
  git init -q --bare "${remote_e}"

  # E 远端停在第一个提交，用来构造「远端在别的提交」。
  git -C "${src}" push -q "${remote_e}" refs/heads/main:refs/heads/main

  git -C "${src}" -c user.name="push verify self test" \
    -c user.email="self-test@example.invalid" -c commit.gpgsign=false \
    commit -q --allow-empty -m "two"
  want="$(git -C "${src}" rev-parse HEAD)"

  # C 远端已经在该提交，用来构造「push 失败但远端已在」。
  git -C "${src}" push -q "${remote_c}" refs/heads/main:refs/heads/main

  # 带凭据的远端名：只解析 get-url，两个阶段都被桩拦住，不会触网。
  git -C "${src}" remote add cred "https://alice:supersecret123@example.invalid/repo.git"

  run_sut() {
    local push_fail="$1" ls_fail="$2" ls_sleep="$3" timeout_s="$4"
    shift 4
    local rc=0
    SUT_LOG="${tmp}/stub.log"
    : > "${SUT_LOG}"
    SUT_OUT="$(
      PATH="${stub_dir}:${PATH}" \
      REAL_GIT="${real_git}" \
      STUB_LOG="${SUT_LOG}" \
      STUB_PUSH_FAIL="${push_fail}" \
      STUB_LS_REMOTE_FAIL="${ls_fail}" \
      STUB_LS_REMOTE_SLEEP="${ls_sleep}" \
      PERI_PUSH_VERIFY_REPO_ROOT="${src}" \
      PERI_PUSH_VERIFY_TIMEOUT="${timeout_s}" \
      bash "${script}" "$@" 2>&1
    )" || rc=$?
    SUT_RC="${rc}"
  }

  expect_rc() {
    local expected="$1" label="$2"
    if [[ "${SUT_RC}" -eq "${expected}" ]]; then
      st_pass "${label}：退出码 ${SUT_RC}"
    else
      st_fail "${label}：期望退出码 ${expected}，实际 ${SUT_RC}"
    fi
  }

  expect_contains() {
    local needle="$1" label="$2"
    if [[ "${SUT_OUT}" == *"${needle}"* ]]; then
      st_pass "${label}：输出包含「${needle}」"
    else
      st_fail "${label}：输出缺少「${needle}」"
    fi
  }

  expect_not_contains() {
    local needle="$1" label="$2"
    if [[ "${SUT_OUT}" != *"${needle}"* ]]; then
      st_pass "${label}：输出不含「${needle}」"
    else
      st_fail "${label}：输出泄露了「${needle}」"
    fi
  }

  expect_push_calls() {
    local expected="$1" label="$2" count=""
    count="$(grep -cE '(^| )push( |$)' "${SUT_LOG}" 2>/dev/null || true)"
    [[ -n "${count}" ]] || count=0
    if [[ "${count}" -eq "${expected}" ]]; then
      st_pass "${label}：push 调用 ${count} 次"
    else
      st_fail "${label}：push 调用 ${count} 次，期望 ${expected} 次"
    fi
  }

  expect_remote_at() {
    local remote="$1" expected="$2" label="$3" actual=""
    actual="$(git -C "${remote}" rev-parse --verify --quiet refs/heads/main 2>/dev/null || true)"
    if [[ "${actual}" == "${expected}" ]]; then
      st_pass "${label}：远端 refs/heads/main = ${expected:0:12}"
    else
      st_fail "${label}：远端 refs/heads/main = ${actual:-<不存在>}，期望 ${expected:0:12}"
    fi
  }

  scenario "1) push 成功 + 校验成功"
  run_sut 0 0 0 30 "${remote_a}" main
  expect_rc 0 "verified"
  expect_contains "verdict=verified" "verified"
  expect_push_calls 1 "verified"
  expect_remote_at "${remote_a}" "${want}" "verified"

  scenario "2) push 成功 + 校验失败（关键分支：不得重推）"
  run_sut 0 1 0 30 "${remote_b}" main
  expect_rc 2 "push-ok-verify-failed"
  expect_contains "verdict=push-ok-verify-failed" "push-ok-verify-failed"
  expect_contains "推送状态不确定" "push-ok-verify-failed"
  expect_contains "不会重推" "push-ok-verify-failed"
  expect_push_calls 1 "push-ok-verify-failed"
  expect_remote_at "${remote_b}" "${want}" "push-ok-verify-failed"

  scenario "3) push 失败 + 远端已在该提交"
  run_sut 1 0 0 30 "${remote_c}" main
  expect_rc 3 "push-failed-remote-at-commit"
  expect_contains "verdict=push-failed-remote-at-commit" "push-failed-remote-at-commit"
  expect_push_calls 1 "push-failed-remote-at-commit"

  scenario "4) push 失败 + 远端没有该分支"
  run_sut 1 0 0 30 "${remote_d}" main
  expect_rc 4 "push-failed-remote-not-at-commit"
  expect_contains "verdict=push-failed-remote-not-at-commit" "push-failed-remote-not-at-commit"
  expect_contains "远端没有 refs/heads/main" "push-failed-remote-not-at-commit"
  expect_push_calls 1 "push-failed-remote-not-at-commit"

  scenario "5) push 失败 + 远端在别的提交"
  run_sut 1 0 0 30 "${remote_e}" main
  expect_rc 4 "push-failed-remote-elsewhere"
  expect_contains "verdict=push-failed-remote-not-at-commit" "push-failed-remote-elsewhere"
  expect_contains "${commit_one:0:12}" "push-failed-remote-elsewhere"

  scenario "6) push 失败 + 校验无结论（不得判成「远端没有」）"
  run_sut 1 1 0 30 "${remote_d}" main
  expect_rc 5 "push-failed-verify-unknown"
  expect_contains "verdict=push-failed-verify-unknown" "push-failed-verify-unknown"
  expect_contains "远端状态未知" "push-failed-verify-unknown"

  scenario "7) 校验超时同样归入「未知」"
  run_sut 0 0 5 1 "${remote_b}" main
  expect_rc 2 "verify-timeout"
  expect_contains "verdict=push-ok-verify-failed" "verify-timeout"
  expect_contains "超时" "verify-timeout"
  expect_not_contains "远端没有 refs/heads/main" "verify-timeout"

  for flag in --force -f --force-with-lease --force-with-lease=refs/heads/main:0 --mirror --delete; do
    scenario "8) 拒绝禁用参数 ${flag}"
    run_sut 0 0 0 30 "${flag}" "${remote_a}" main
    expect_rc 1 "reject ${flag}"
    expect_contains "拒绝执行" "reject ${flag}"
    expect_push_calls 0 "reject ${flag}"
  done

  scenario "9) 参数个数不对"
  run_sut 0 0 0 30
  expect_rc 1 "no-args"
  expect_contains "需要且只需要两个参数" "no-args"
  run_sut 0 0 0 30 a b c
  expect_rc 1 "three-args"
  expect_contains "需要且只需要两个参数" "three-args"

  scenario "10) --help 退出 0"
  run_sut 0 0 0 30 --help
  expect_rc 0 "help"
  expect_contains "用法" "help"
  expect_contains "退出码" "help"

  scenario "11) 本地没有该分支时不发起推送"
  run_sut 0 0 0 30 "${remote_d}" no-such-branch
  expect_rc 1 "missing-branch"
  expect_contains "本地没有分支" "missing-branch"
  expect_push_calls 0 "missing-branch"

  scenario "12) 远端 URL 里的凭据不进入输出"
  run_sut 1 1 0 30 cred main
  expect_rc 5 "credential-redaction"
  expect_not_contains "supersecret123" "credential-redaction"
  expect_contains "<REDACTED>" "credential-redaction"

  printf '\n'
  if [[ "${SELF_TEST_FAILURES}" -eq 0 ]]; then
    printf '[push-verify] self-test: %d 个断言全部 PASS\n' "${SELF_TEST_ASSERTIONS}"
    rm -rf -- "${tmp}"
    trap - EXIT
    return 0
  fi
  printf '[push-verify] self-test: %d 个断言中有 %d 个 FAIL\n' \
    "${SELF_TEST_ASSERTIONS}" "${SELF_TEST_FAILURES}"
  return 1
}

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  usage
  exit 0
fi

if [[ "${1:-}" == "--self-test" ]]; then
  rc=0
  self_test || rc=$?
  exit "${rc}"
fi

rc=0
main "$@" || rc=$?
exit "${rc}"
