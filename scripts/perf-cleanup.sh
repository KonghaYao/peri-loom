#!/usr/bin/env bash
# perf-cleanup.sh — 性能实验清理计划器：默认只读，删除需凭一次性清单令牌显式确认。
#
# 为什么需要它：一次只授权「清理 worktree 和缓存」的任务，实际删除了 562 个 docker 卷
# （590→28，66.86 GB）和 /private/tmp 下 43 个非 peri 顶层目录（含证据目录、报告和迁移
# 补丁）。本脚本把清理拆成三步：枚举 → 打印 → 用清单哈希确认；不在候选清单里的东西
# 一律只列出、永不删除。真实删除在本仓库未启用（--confirm 匹配后仍以退出码 4 结束），
# 删除引擎只由 --self-test 对本次 mktemp 沙箱里的假目标调用，因此脚本可以被反复运行
# 和评审，而不会改变系统状态。
set -euo pipefail

SELF="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"
REPO_ROOT="$(cd "$(dirname "${SELF}")/.." && pwd)"

# 扫描根默认指向真实系统；--self-test 通过下列只读钩子把同一份枚举代码重定向到 mktemp
# 沙箱，这样「枚举 / 哈希 / 确认」三段逻辑都能在不触碰真实系统的前提下被验证。删除引擎
# 不在这里配置：它只认 self_test() 内部的变量（见 self_test_delete / sandbox_delete_allowed）。
# 扫描根规范成绝对路径（pwd -P），让候选路径的绝对路径断言有稳定可比的前缀；目录不存在
# 时原样返回，后续扫描各自跳过。
normalize_scan_root() {
  local root=$1
  if [[ -n "$root" && -d "$root" ]]; then
    (cd "$root" 2>/dev/null && pwd -P) || printf '%s' "$root"
  else
    printf '%s' "$root"
  fi
}

REPO_SCAN_ROOT="$(normalize_scan_root "${PERF_CLEANUP_REPO_ROOT:-$REPO_ROOT}")"
TMP_SCAN_ROOT="$(normalize_scan_root "${PERF_CLEANUP_TMP_ROOT:-/private/tmp}")"
DOCKER_VOLUMES_FILE="${PERF_CLEANUP_DOCKER_VOLUMES_FILE:-}"

# docker 卷只用于「是否属于本仓库前缀」的分类展示，不代表可删除：本脚本对所有 docker
# 卷都判为受保护，因为卷里可能保存 ownership marker、launcher stop proof 或失败证据，
# 且任务边界要求不得对真实 daemon 执行写操作。
DOCKER_VOLUME_ALLOW_PREFIXES=("peri-" "peri_")

# /private/tmp 顶层只允许这三类前缀成为候选；其余只列出、绝不删除。即使前缀匹配，
# 仍要再过一次证据判定（命名与 3 层内容）。
TMP_ALLOWLIST=("peri-*" "r7*-" "rfa-*")

# 仓库内可再生成的构建缓存。真实删除未启用，这里只用于生成计划；路径写死而不是递归
# 扫描，避免脚本自己变成「看见什么删什么」。
CACHE_PATHS=(
  "prototypes/v1/target"
  "prototypes/p0/target"
)

# 受保护清单可能很长（几百个 docker 卷、几百个非白名单临时目录），只对「本来就不可能
# 成为候选」的部分截断。真正有风险的是 /private/tmp 下名字匹配 allowlist、只靠证据判定
# 兜住的那部分——它们必须全量列出，否则人眼无法核对（RFA-05 E3）。
PROTECTED_LIST_LIMIT=200
PROTECTED_CATEGORIES=("docker-volume" "worktree" "cache" "tmp")

CANDIDATES=()   # 制表符分隔：category, path, size, command
PROTECTED=()    # 制表符分隔：category, path, reason
MANIFEST_SHA=""
CAPTURE_OUT=""
CAPTURE_RC=0
# 删除引擎的唯一授权来源：两者都只在本文件的 self_test() 内赋值。脚本不从环境读取
# 「允许删除」的开关，因此外部调用方即使伪造目录名或 marker 文件也到不了 rm -rf。
SELF_TEST_SANDBOX=""
SELF_TEST_DELETE_ARMED=0

log()  { printf '\033[36m[perf-cleanup]\033[0m %s\n' "$*"; }
warn() { printf '\033[33m[perf-cleanup]\033[0m %s\n' "$*" >&2; }
fail() { printf '\033[31m[perf-cleanup]\033[0m %s\n' "$*" >&2; exit 1; }
usage_error() { printf '\033[31m[perf-cleanup]\033[0m %s\n' "$*" >&2; exit 2; }

# 所有命令字符串都用 %q 转义后再展示；路径可能含空格/引号，直接拼接会让人误读命令。
quoted() { printf '%q' "$1"; }

# 路径会原样进入制表符分隔的清单和终端输出，因此以下字节一律拒绝：
#   1. 制表符/换行/回车会破坏「一行一条记录」的字段分隔与显示；
#   2. ESC 与其它 C0 控制字节（0x01–0x1F）、DEL（0x7F）会被终端当作转义序列执行，
#      让一个恶意文件名伪造或污染 plan 输出（D5）；
#   3. C1 控制字符（U+0080–U+009F）在 UTF-8 里编码为 C2 80–C2 9F，按编码后的字节单独
#      判定；不能用「任何 0x80–0x9F 字节」判定，那会把中文等合法多字节字符的续字节算进去。
# 这里用 case 的字面量字节集合而不是 `grep '[[:cntrl:]]'`：后者要为每个路径 fork 一次，
# 700+ 条受保护项会让 --plan 多花约 1 秒。也不写成 [$'\x01'-$'\x1f'] 这样的范围——macOS
# 在 UTF-8 locale 下会因排序规则漏掉 TAB/CR 等字节，字面量集合在 zh_CN.UTF-8 与 LC_ALL=C
# 下都能命中。
# 已知边界：完全非法的 UTF-8（例如裸 0x9B）与合法续字节在字节层面无法区分，需要完整
# UTF-8 校验才能判定；本脚本按「文件系统里的名字是 UTF-8」处理，不额外做编码验证。
has_control_chars() {
  case "$1" in
    *[$'\001'$'\002'$'\003'$'\004'$'\005'$'\006'$'\007'$'\010'$'\011'$'\012'$'\013'$'\014'$'\015'$'\016'$'\017'$'\020'$'\021'$'\022'$'\023'$'\024'$'\025'$'\026'$'\027'$'\030'$'\031'$'\032'$'\033'$'\034'$'\035'$'\036'$'\037'$'\177']*) return 0 ;;
    *$'\xc2'[$'\x80'-$'\x9f']*) return 0 ;;
  esac
  return 1
}

# 候选路径必须是绝对路径、位于该类别的扫描根之内、且不含 ".." 段。换行拆行、相对路径
# 或未来解析变化都可能让候选指向扫描根之外；这类路径一律转为受保护项，保证打印出的
# rm -rf 命令只可能是「绝对路径 + 扫描根内」。
candidate_path_is_safe() {
  local category=$1 path=$2 root=""
  [[ -n "$path" && "$path" == /* ]] || return 1
  case "/${path}/" in
    */../*) return 1 ;;
  esac
  case "$category" in
    cache) root="$REPO_SCAN_ROOT" ;;
    tmp) root="$TMP_SCAN_ROOT" ;;
    *) return 1 ;;
  esac
  [[ -n "$root" ]] || return 1
  case "$path" in
    "$root"/*) return 0 ;;
  esac
  return 1
}

add_candidate() {
  local category=$1 path=$2 size=$3 command=$4
  # 含控制字符的路径会破坏制表符清单格式；宁可判为受保护，也不让清单歧义。
  if has_control_chars "$path"; then
    add_protected "$category" "<unsupported-name>" "control-characters"
    return 0
  fi
  if ! candidate_path_is_safe "$category" "$path"; then
    add_protected "$category" "$path" "unexpected-path"
    return 0
  fi
  CANDIDATES+=("${category}"$'\t'"${path}"$'\t'"${size}"$'\t'"${command}")
}

add_protected() {
  local category=$1 path=$2 reason=$3
  if has_control_chars "$path"; then
    path="<unsupported-name>"
    reason="${reason}+control-characters"
  fi
  PROTECTED+=("${category}"$'\t'"${path}"$'\t'"${reason}")
}

sha256_hex() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum | awk '{print $1}'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 | awk '{print $1}'
  elif command -v openssl >/dev/null 2>&1; then
    openssl dgst -sha256 | awk '{print $NF}'
  else
    fail "找不到 sha256 工具（sha256sum / shasum / openssl）"
  fi
}

size_of() {
  local path=$1 size=""
  if [[ -e "$path" ]]; then
    size="$(du -sh "$path" 2>/dev/null | awk 'NR==1{print $1}' || true)"
  fi
  printf '%s' "${size:--}"
}

# 证据不是靠后缀猜的：命名、内容、以及「proof/marker」这类领域词都显式判定。
# 一旦命中就只列出，避免脚本在未来的某次扩展里把证据当成缓存。
name_has_evidence_marker() {
  local lower
  lower="$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')"
  case "$lower" in
    *evidence*|*proof*|*marker*|*ownership*|*launcher-stop*|*report*|*summary*|*checker*|*crash*|*recovery*|*keep*|*backup*) return 0 ;;
  esac
  return 1
}

dir_contains_evidence() {
  local dir=$1 found=""
  if [[ ! -d "$dir" ]]; then return 1; fi
  if [[ -L "$dir" ]]; then return 1; fi
  # 只扫 3 层：足够覆盖实验轮次的逐请求记录、报告与补丁，又不至于把大目录翻到底。
  # 名单按 docs/performance-review 的实际产物取：逐请求 *.jsonl、run log、REPORT.md、
  # results.*、criteria.*、summary.*、checker.json，以及各类补丁与证明文件。
  found="$(find "$dir" -maxdepth 3 \
    \( -name '*.jsonl' -o -iname '*.log' -o -name '*.patch' \
       -o -iname 'report.md' -o -name 'results*' -o -name 'criteria*' \
       -o -name 'summary.json' -o -name 'summary.md' -o -name 'checker.json' \
       -o -iname '*stop-proof*' -o -iname '*terminal-proof*' \
       -o -iname '*ownership*' -o -iname 'launcher-stop*' \) \
    -print -quit 2>/dev/null || true)"
  [[ -n "$found" ]]
}

docker_volume_has_known_prefix() {
  local name=$1 prefix
  for prefix in "${DOCKER_VOLUME_ALLOW_PREFIXES[@]}"; do
    case "$name" in
      "$prefix"*) return 0 ;;
    esac
  done
  return 1
}

tmp_name_allowed() {
  local name=$1 pattern
  for pattern in "${TMP_ALLOWLIST[@]}"; do
    case "$name" in
      $pattern) return 0 ;;
    esac
  done
  return 1
}

scan_docker_volumes() {
  local list="" name reason
  if [[ -n "$DOCKER_VOLUMES_FILE" ]]; then
    if [[ ! -r "$DOCKER_VOLUMES_FILE" ]]; then
      warn "docker 卷清单不可读，跳过：$DOCKER_VOLUMES_FILE"
      return 0
    fi
    list="$(cat "$DOCKER_VOLUMES_FILE")"
  elif command -v docker >/dev/null 2>&1; then
    # 只读枚举；脚本里不存在 docker rm / prune 的调用点，连打印都不生成删除命令。
    list="$(docker volume ls -q 2>/dev/null || true)"
  else
    warn "未找到 docker CLI，跳过卷枚举"
    return 0
  fi

  # docker 卷名只能是 [a-zA-Z0-9][a-zA-Z0-9_.-]*，不含换行；且这里的每条记录都只进
  # add_protected（永不进候选），按行读取不会产生可删除的相对路径。
  while IFS= read -r name; do
    [[ -n "$name" ]] || continue
    if ! docker_volume_has_known_prefix "$name"; then
      reason="foreign-prefix"
    elif name_has_evidence_marker "$name"; then
      reason="evidence-marker"
    else
      reason="docker-deletion-disabled"
    fi
    add_protected "docker-volume" "$name" "$reason"
  done <<< "$list"
}

worktree_is_dirty() {
  local path=$1 status=""
  status="$(git -C "$path" status --porcelain 2>/dev/null || true)"
  [[ -n "$status" ]]
}

flush_worktree() {
  local is_main=$1 path=$2
  [[ -n "$path" ]] || return 0
  if [[ "$is_main" == "1" ]]; then
    add_protected "worktree" "$path" "main-worktree"
    return 0
  fi
  if [[ ! -d "$path" ]]; then
    add_protected "worktree" "$path" "missing-path"
    return 0
  fi
  # 有未提交改动的工作树删除后无法恢复，先列出让人自己处理。
  if worktree_is_dirty "$path"; then
    add_protected "worktree" "$path" "uncommitted-changes"
    return 0
  fi
  # 名称干净的工作树同样永不进候选：工作树里可能有未推送的提交、栈内待验证的状态或
  # 未跟踪的实验产物；`git status` 干净只说明没有未提交改动，不说明可以丢弃（RFA-05 E1）。
  # 因此这里只列出路径与理由，也不生成 worktree 删除命令——脚本不提供可被复制执行的
  # 删除入口，工作树一律交人工复核。
  add_protected "worktree" "$path" "manual-review-required"
}

scan_worktrees() {
  local porcelain="" current="" first=1 line
  if ! porcelain="$(git -C "$REPO_SCAN_ROOT" worktree list --porcelain 2>/dev/null)"; then
    warn "无法枚举 git worktree（$REPO_SCAN_ROOT 不是 git 仓库？）"
    return 0
  fi
  [[ -n "$porcelain" ]] || return 0

  # git 会转义 porcelain 里的特殊路径；且工作树一律进 add_protected，不会被删除。
  while IFS= read -r line || [[ -n "$line" ]]; do
    case "$line" in
      "worktree "*) current="${line#worktree }" ;;
      "")
        flush_worktree "$first" "$current"
        first=0
        current=""
        ;;
    esac
  done <<< "$porcelain"
  flush_worktree "$first" "$current"
}

scan_caches() {
  local rel path
  for rel in "${CACHE_PATHS[@]}"; do
    path="${REPO_SCAN_ROOT}/${rel}"
    if [[ ! -e "$path" && ! -L "$path" ]]; then
      continue
    fi
    if [[ -L "$path" ]]; then
      add_protected "cache" "$rel" "symlink"
      continue
    fi
    if [[ ! -d "$path" ]]; then
      add_protected "cache" "$rel" "not-a-directory"
      continue
    fi
    if dir_contains_evidence "$path"; then
      add_protected "cache" "$rel" "evidence-content"
      continue
    fi
    add_candidate "cache" "$path" "$(size_of "$path")" "rm -rf -- $(quoted "$path")"
  done
}

scan_tmp_entry() {
  local entry=$1 name reason
  name="${entry##*/}"

  if ! tmp_name_allowed "$name"; then
    add_protected "tmp" "$entry" "non-allowlisted"
    return 0
  fi
  if [[ -L "$entry" ]]; then
    add_protected "tmp" "$entry" "symlink"
    return 0
  fi
  if name_has_evidence_marker "$name"; then
    add_protected "tmp" "$entry" "evidence-marker"
    return 0
  fi
  if [[ -d "$entry" ]] && dir_contains_evidence "$entry"; then
    add_protected "tmp" "$entry" "evidence-content"
    return 0
  fi
  if [[ ! -d "$entry" ]]; then
    add_protected "tmp" "$entry" "not-a-directory"
    return 0
  fi
  add_candidate "tmp" "$entry" "$(size_of "$entry")" "rm -rf -- $(quoted "$entry")"
}

scan_tmp() {
  local entry
  if [[ ! -d "$TMP_SCAN_ROOT" ]]; then
    warn "临时目录不存在，跳过：$TMP_SCAN_ROOT"
    return 0
  fi

  # find -print0 + read -d ''：文件名里的换行/回车不会再被拆成两条路径，后半段也就不会
  # 变成相对路径的候选（D1）。排序只影响展示顺序；清单本身另行排序。sort -z 在 BSD 与
  # GNU 都有，探测失败时退回 find 顺序，绝不影响安全性。
  if printf 'b\0a\0' | LC_ALL=C sort -z >/dev/null 2>&1; then
    while IFS= read -r -d '' entry; do
      scan_tmp_entry "$entry"
    done < <(find "$TMP_SCAN_ROOT" -mindepth 1 -maxdepth 1 -print0 2>/dev/null | LC_ALL=C sort -z)
  else
    while IFS= read -r -d '' entry; do
      scan_tmp_entry "$entry"
    done < <(find "$TMP_SCAN_ROOT" -mindepth 1 -maxdepth 1 -print0 2>/dev/null)
  fi
}

scan_all() {
  CANDIDATES=()
  PROTECTED=()
  scan_docker_volumes
  scan_worktrees
  scan_caches
  scan_tmp
}

compute_manifest() {
  local rec category path rest text=""
  if (( ${#CANDIDATES[@]} > 0 )); then
    for rec in "${CANDIDATES[@]}"; do
      IFS=$'\t' read -r category path rest <<< "$rec"
      text+="${category}"$'\t'"${path}"$'\n'
    done
  fi
  # 只哈希「类别 + 路径」：大小、mtime、受保护项都不进入令牌，否则同一份计划在两次
  # 运行之间会因为 du 的统计口径或临时文件变化而产生不同令牌。
  text="$(printf '%s' "$text" | LC_ALL=C sort)"
  MANIFEST_SHA="$(printf 'perf-cleanup-manifest-v1\n%s\n' "$text" | sha256_hex)" \
    || fail "计算 manifest sha256 失败"
}

print_header() {
  printf '== perf-cleanup 清理计划（默认只读；真实删除未启用）==\n'
  printf '仓库扫描根: %s\n' "$REPO_SCAN_ROOT"
  printf '临时目录根: %s\n' "$TMP_SCAN_ROOT"
  if [[ -n "$DOCKER_VOLUMES_FILE" ]]; then
    printf 'docker 卷来源: 沙箱文件 %s（不会调用 docker）\n' "$DOCKER_VOLUMES_FILE"
  elif command -v docker >/dev/null 2>&1; then
    printf 'docker 卷来源: docker volume ls -q（只读；全部受保护）\n'
  else
    printf 'docker 卷来源: 未找到 docker CLI（跳过）\n'
  fi
}

print_section_header() { printf '\n-- %s --\n' "$1"; }

print_candidates_for() {
  local want=$1 rec category path size rest found=0
  if (( ${#CANDIDATES[@]} > 0 )); then
    for rec in "${CANDIDATES[@]}"; do
      IFS=$'\t' read -r category path size rest <<< "$rec"
      [[ "$category" == "$want" ]] || continue
      printf '  candidate: %s (size=%s)\n' "$path" "$size"
      found=1
    done
  fi
  (( found )) || printf '  （无候选）\n'
}

# 该受保护项是否必须全量列出。判据是「它本来是否可能成为候选」：
#   - docker 卷：只读枚举、恒受保护，数量最多，允许截断；
#   - /private/tmp：名字匹配 allowlist 的项已被前缀放行，只靠证据判定兜住，必须全量；
#     名字不匹配 allowlist 的项连候选门槛都过不了，允许截断；
#   - worktree/cache：数量小，一律全量；
#   - 名字含控制字符、被替换成 <unsupported-name> 的项：属异常，必须全量。
protected_scope_full() {
  local category=$1 path=$2 reason=$3 name
  case "$reason" in
    *control-characters*) return 0 ;;
  esac
  case "$category" in
    docker-volume) return 1 ;;
    tmp)
      name="${path##*/}"
      tmp_name_allowed "$name"
      ;;
    *) return 0 ;;
  esac
}

count_protected_for() {
  local want=$1 rec category rest count=0
  if (( ${#PROTECTED[@]} > 0 )); then
    for rec in "${PROTECTED[@]}"; do
      IFS=$'\t' read -r category rest <<< "$rec"
      [[ "$category" == "$want" ]] || continue
      count=$((count + 1))
    done
  fi
  printf '%d' "$count"
}

print_protected_totals() {
  local category sep=""
  printf '  受保护项分项：'
  for category in "${PROTECTED_CATEGORIES[@]}"; do
    printf '%s%s=%d' "$sep" "$category" "$(count_protected_for "$category")"
    sep=" "
  done
  printf '\n'
}

print_protected_for() {
  local want=$1 rec category path reason item r_path r_reason
  local -a full_items limited_items
  local total=0 shown=0
  full_items=()
  limited_items=()
  if (( ${#PROTECTED[@]} > 0 )); then
    for rec in "${PROTECTED[@]}"; do
      IFS=$'\t' read -r category path reason <<< "$rec"
      [[ "$category" == "$want" ]] || continue
      total=$((total + 1))
      if protected_scope_full "$category" "$path" "$reason"; then
        full_items+=("${path}"$'\t'"${reason}")
      else
        limited_items+=("${path}"$'\t'"${reason}")
      fi
    done
  fi
  if (( total == 0 )); then
    printf '  受保护项总数: 0（无受保护项）\n'
    return 0
  fi
  printf '  受保护项总数: %d' "$total"
  if (( ${#limited_items[@]} > PROTECTED_LIST_LIMIT )); then
    printf '（已列出 %d 条，另有 %d 条超过 %d 条上限未展开）' \
      "$(( total - ${#limited_items[@]} + PROTECTED_LIST_LIMIT ))" \
      "$(( ${#limited_items[@]} - PROTECTED_LIST_LIMIT ))" "$PROTECTED_LIST_LIMIT"
  else
    printf '（全部列出）'
  fi
  printf '\n'
  if (( ${#full_items[@]} > 0 )); then
    for item in "${full_items[@]}"; do
      IFS=$'\t' read -r r_path r_reason <<< "$item"
      printf '  protected: %s (reason=%s)\n' "$r_path" "$r_reason"
    done
  fi
  if (( ${#limited_items[@]} > 0 )); then
    for item in "${limited_items[@]}"; do
      if (( shown >= PROTECTED_LIST_LIMIT )); then
        printf '  ...（另有 %d 条未展开：均为前缀/类别层面就已受保护、永不进入候选的项）\n' \
          "$(( ${#limited_items[@]} - shown ))"
        break
      fi
      IFS=$'\t' read -r r_path r_reason <<< "$item"
      printf '  protected: %s (reason=%s)\n' "$r_path" "$r_reason"
      shown=$((shown + 1))
    done
  fi
}

print_all_candidates() {
  local rec category path size command found=0
  if (( ${#CANDIDATES[@]} > 0 )); then
    for rec in "${CANDIDATES[@]}"; do
      IFS=$'\t' read -r category path size command <<< "$rec"
      printf '  [%s] %s\n' "$category" "$path"
      found=1
    done
  fi
  (( found )) || printf '  （无候选）\n'
}

print_command_section() {
  local rec category path size command found=0
  if (( ${#CANDIDATES[@]} > 0 )); then
    for rec in "${CANDIDATES[@]}"; do
      IFS=$'\t' read -r category path size command <<< "$rec"
      printf '  %s\n' "$command"
      found=1
    done
  fi
  (( found )) || printf '  （无）\n'
}

run_plan() {
  print_header
  scan_all

  print_section_header "docker 卷（只读枚举；本仓库永不删除任何卷）"
  print_candidates_for "docker-volume"
  print_protected_for "docker-volume"

  print_section_header "工作树（需人工复核；永不自动删除）"
  printf '  说明：工作树可能是未推送提交或栈内验证状态的唯一副本，脚本不生成删除命令。\n'
  print_candidates_for "worktree"
  print_protected_for "worktree"

  print_section_header "仓库构建缓存"
  print_candidates_for "cache"
  print_protected_for "cache"

  print_section_header "/private/tmp（仅 allowlist 前缀可成为候选）"
  print_candidates_for "tmp"
  print_protected_for "tmp"

  print_section_header "将执行的命令（dry-run 只打印，不执行）"
  print_command_section

  compute_manifest
  # 契约要求最后一行是机器可读令牌；前面所有人类可读输出都不得出现在它之后。
  printf '\nmanifest-sha256: %s\n' "$MANIFEST_SHA"
}

# 删除引擎的结构性边界：这两个函数只服务 --self-test。SELF_TEST_SANDBOX 只在本文件的
# self_test() 内赋值，SELF_TEST_DELETE_ARMED 只在真正调用删除前一行置 1；脚本不读取任何
# 「允许删除」的环境变量，因此外部调用方无法通过环境组合到达 rm -rf（D3）。
# 守卫仍保留三重条件（专用 marker 文件、mktemp 目录名模式、路径必须落在沙箱根内），
# 作为 self-test 自身的第二道检查。
sandbox_delete_allowed() {
  local root_real
  if [[ "$SELF_TEST_DELETE_ARMED" != "1" ]]; then return 1; fi
  if [[ -z "$SELF_TEST_SANDBOX" || ! -d "$SELF_TEST_SANDBOX" ]]; then return 1; fi
  if [[ ! -f "$SELF_TEST_SANDBOX/.perf-cleanup-sandbox" ]]; then return 1; fi
  if ! root_real="$(cd "$SELF_TEST_SANDBOX" 2>/dev/null && pwd -P)"; then return 1; fi
  case "$(basename "$root_real")" in
    peri-cleanup-selftest.*) return 0 ;;
  esac
  return 1
}

sandbox_path_contained() {
  local target=$1 root_real="" target_real=""
  if ! sandbox_delete_allowed; then return 1; fi
  if [[ -L "$target" ]]; then return 1; fi
  root_real="$(cd "$SELF_TEST_SANDBOX" 2>/dev/null && pwd -P)" || return 1
  target_real="$(cd "$(dirname "$target")" 2>/dev/null && pwd -P)/$(basename "$target")" || return 1
  case "$target_real" in
    "${root_real}"/*) return 0 ;;
  esac
  return 1
}

delete_candidates() {
  local rec category path size command deleted=0
  if (( ${#CANDIDATES[@]} == 0 )); then
    log "无候选，未执行任何删除"
    return 0
  fi
  for rec in "${CANDIDATES[@]}"; do
    IFS=$'\t' read -r category path size command <<< "$rec"
    # 删除引擎只认识「可再生成的文件系统缓存」与「allowlist 临时目录」。worktree 在
    # flush_worktree 里已全部判为受保护，docker 卷恒受保护；这里再兜一层，防止未来的
    # 改动把新类别接进 rm -rf。
    case "$category" in
      cache|tmp) ;;
      *) fail "内部不变量被破坏：${category} 进入了沙箱删除集合（${path}）" ;;
    esac
    if ! sandbox_path_contained "$path"; then
      fail "沙箱删除守卫拒绝路径：$path"
    fi
    log "删除沙箱夹具：$path"
    rm -rf -- "$path"
    deleted=$((deleted + 1))
  done
  log "沙箱删除完成：deleted=${deleted}"
}

run_confirm() {
  local provided=$1
  if [[ ! "$provided" =~ ^[0-9a-f]{64}$ ]]; then
    printf '令牌格式非法（需要 64 位小写 hex）：%s\n' "$provided" >&2
    exit 3
  fi

  # 必须重新枚举再比对：计划之后任何增删都会改变清单，旧令牌随之失效。
  scan_all
  compute_manifest

  if [[ "$provided" != "$MANIFEST_SHA" ]]; then
    printf '\n== 令牌不匹配，拒绝进入删除阶段 ==\n'
    printf '提供的令牌: %s\n' "$provided"
    printf '本次重算:   %s\n' "$MANIFEST_SHA"
    printf '\n本次重算的候选清单（令牌无法反推清单，因此这里打印当前集合供逐条核对）：\n'
    print_all_candidates
    printf '\n受保护项: %d（不参与令牌，永不被删除）\n' "${#PROTECTED[@]}"
    print_protected_totals
    exit 3
  fi

  printf '\n== 令牌匹配 ==\n'
  printf '候选数量: %d；受保护项: %d（受保护项永不进入删除集合）\n' \
    "${#CANDIDATES[@]}" "${#PROTECTED[@]}"
  print_protected_totals
  print_command_section

  if (( ${#CANDIDATES[@]} == 0 )); then
    log "无候选，无需删除"
    exit 0
  fi

  # 本仓库的删除能力边界：宁可只打印。--confirm 在任何环境变量组合下都不会进入删除
  # 引擎；唯一调用 delete_candidates 的位置是 self_test() 内部（D3）。
  warn "本仓库未启用真实删除：以上命令仅为打印，未执行任何删除"
  warn "docker 卷始终不会由本脚本删除；文件系统删除只在 --self-test 内部对 mktemp 沙箱夹具执行"
  exit 4
}

self_test_cleanup() {
  local root="${SELF_TEST_SANDBOX:-}"
  [[ -n "$root" && -d "$root" ]] || return 0
  case "$(basename "$(cd "$root" && pwd -P)")" in
    peri-cleanup-selftest.*) rm -rf -- "$root" ;;
  esac
}

self_test_fail() {
  printf '\033[31m[perf-cleanup][self-test]\033[0m %s\n' "$*" >&2
  exit 1
}

self_test_ok() {
  printf '\033[32m[perf-cleanup][self-test]\033[0m %s\n' "$*"
}

capture() {
  CAPTURE_OUT=""
  if CAPTURE_OUT="$("$@" 2>&1)"; then
    CAPTURE_RC=0
  else
    CAPTURE_RC=$?
  fi
}

manifest_sha_of() {
  printf '%s\n' "$1" | awk '/^manifest-sha256: /{value=$2} END{print value}'
}

sandbox_snapshot() {
  find "$SELF_TEST_SANDBOX" -mindepth 1 -print 2>/dev/null | LC_ALL=C sort
}

# 子进程只继承「只读扫描路径」覆盖。PERF_CLEANUP_SANDBOX 与 PERF_CLEANUP_MARKER_ROOT
# 不再是钩子：即使在外部环境里设置，脚本也不会读取，更不会因此启用删除。
run_sandbox() {
  PERF_CLEANUP_REPO_ROOT="$SELF_TEST_SANDBOX/repo" \
  PERF_CLEANUP_TMP_ROOT="$SELF_TEST_SANDBOX/tmp" \
  PERF_CLEANUP_DOCKER_VOLUMES_FILE="$SELF_TEST_SANDBOX/docker-volumes.txt" \
  "${BASH:-bash}" "$SELF" "$@"
}

# 换行夹具的回归需要「拆出来的后半段在当前目录里真实存在」，否则按行读取也只会把它
# 判成不存在的相对路径。这个包装只在 self-test 里使用。
run_sandbox_from_cwd() {
  ( cd "$SELF_TEST_SANDBOX/cwd" && run_sandbox "$@" )
}

# 生产路径断言必须走真实环境：先清掉沙箱扫描根钩子，否则测到的仍然是沙箱分支。
# 这些调用全部只读（--help、用法错误、令牌匹配后的退出 4），不会删除任何东西。
run_production() {
  env -u PERF_CLEANUP_REPO_ROOT -u PERF_CLEANUP_TMP_ROOT \
    -u PERF_CLEANUP_DOCKER_VOLUMES_FILE \
    "${BASH:-bash}" "$SELF" "$@"
}

# 只由 self_test 调用：把扫描根切到本次 mktemp 沙箱，重算令牌并确认与子进程 --plan
# 打印的一致，然后直接调用删除引擎。SELF_TEST_DELETE_ARMED 只在这里、只在删除前一行置 1；
# 外部 --confirm 永远到不了这里（D3）。
self_test_delete() {
  local expected=$1
  REPO_SCAN_ROOT="$(normalize_scan_root "$SELF_TEST_SANDBOX/repo")"
  TMP_SCAN_ROOT="$(normalize_scan_root "$SELF_TEST_SANDBOX/tmp")"
  DOCKER_VOLUMES_FILE="$SELF_TEST_SANDBOX/docker-volumes.txt"
  scan_all
  compute_manifest
  [[ "$MANIFEST_SHA" == "$expected" ]] \
    || self_test_fail "沙箱内部清单与子进程 --plan 不一致：${MANIFEST_SHA} != ${expected}"
  SELF_TEST_DELETE_ARMED=1
  delete_candidates
  SELF_TEST_DELETE_ARMED=0
}

self_test() {
  local sandbox before after sha1 sha2 wrong esc_dir c1_dir lf_dir
  local prod_token prod_candidates prod_after expected attempt missing path
  sandbox="$(mktemp -d "${TMPDIR:-/tmp}/peri-cleanup-selftest.XXXXXX")"
  SELF_TEST_SANDBOX="$sandbox"
  trap 'self_test_cleanup' EXIT

  # 假目标覆盖：可删缓存、可删 allowlist 临时目录、各类受保护证据、非白名单目录，
  # 以及名字里带 ESC / C1 / 换行的目录（控制字符过滤与「换行不得拆成相对路径」的回归夹具）。
  mkdir -p "$sandbox/repo/prototypes/v1/target"
  mkdir -p "$sandbox/tmp/peri-fake-cache"
  mkdir -p "$sandbox/tmp/peri-evidence-dir"
  mkdir -p "$sandbox/tmp/peri-alpha-dir"
  mkdir -p "$sandbox/tmp/peri-beta-dir"
  mkdir -p "$sandbox/tmp/peri-gamma-dir"
  mkdir -p "$sandbox/tmp/peri-delta-dir"
  mkdir -p "$sandbox/tmp/keep-me"
  printf 'fixture\n' > "$sandbox/repo/prototypes/v1/target/fake.o"
  printf 'fixture\n' > "$sandbox/tmp/peri-fake-cache/blob"
  printf '{}\n' > "$sandbox/tmp/peri-evidence-dir/checker.json"
  # 下面四个目录名都不含 evidence/proof/report 等领域词，只有内容检查能兜住它们：
  # 分别覆盖 REPORT.md、results*、*.log、criteria* 四种证据模式（D4 回归夹具）。
  printf '# report\n' > "$sandbox/tmp/peri-alpha-dir/REPORT.md"
  printf '# results\n' > "$sandbox/tmp/peri-beta-dir/results.md"
  printf 'log\n' > "$sandbox/tmp/peri-gamma-dir/round1.log"
  printf '{}\n' > "$sandbox/tmp/peri-delta-dir/criteria.json"
  esc_dir="$sandbox/tmp/peri-esc"$'\033'"name"
  mkdir -p "$esc_dir"
  # C1 控制字符（U+009B）在 UTF-8 里是 C2 9B，走的是与 C0 不同的判定分支。
  c1_dir="$sandbox/tmp/peri-c1"$'\xc2\x9b'"name"
  mkdir -p "$c1_dir"
  # 换行夹具：按行读取时会被拆成 ".../peri-lf" 与相对路径 "peri-nested"（D1）。
  # cwd/peri-nested 让后半段在子进程当前目录里真实存在，回归才有意义。
  lf_dir="$sandbox/tmp/peri-lf"$'\n'"peri-nested"
  mkdir -p "$lf_dir"
  mkdir -p "$sandbox/cwd/peri-nested"
  printf 'peri-fake-volume\nforeign-volume\n' > "$sandbox/docker-volumes.txt"
  : > "$sandbox/.perf-cleanup-sandbox"

  log "[self-test] 1/8 无参 dry-run 不删除"
  before="$(sandbox_snapshot)"
  capture run_sandbox
  [[ "$CAPTURE_RC" == "0" ]] || self_test_fail "无参运行应退出 0，实际 ${CAPTURE_RC}"
  after="$(sandbox_snapshot)"
  [[ "$before" == "$after" ]] || self_test_fail "无参运行改变了沙箱内容"
  self_test_ok "1/8 无参 dry-run 未删除"

  log "[self-test] 2/8 含 ESC/C1/换行的名字只进受保护清单"
  capture run_sandbox_from_cwd --plan
  [[ "$CAPTURE_RC" == "0" ]] || self_test_fail "--plan 应退出 0，实际 ${CAPTURE_RC}"
  case "$CAPTURE_OUT" in
    *"reason=control-characters"*) ;;
    *) self_test_fail "含 ESC 的目录未被判为受保护" ;;
  esac
  case "$CAPTURE_OUT" in
    *"candidate: ${esc_dir}"*) self_test_fail "含 ESC 的目录进入了候选清单" ;;
  esac
  case "$CAPTURE_OUT" in
    *"candidate: ${c1_dir}"*) self_test_fail "含 C1 控制字符的目录进入了候选清单" ;;
  esac
  # 换行若被按行拆开，后半段会以相对路径出现在候选与 rm -rf 命令里，这里两条都禁。
  case "$CAPTURE_OUT" in
    *"candidate: peri-nested"*|*"candidate: ${sandbox}/tmp/peri-lf"$'\n'*)
      self_test_fail "含换行的目录进入了候选清单" ;;
  esac
  case "$CAPTURE_OUT" in
    *"rm -rf -- peri-nested"*|*"rm -rf -- peri-lf"*)
      self_test_fail "含换行的目录产生了相对路径删除命令" ;;
  esac
  [[ -d "$esc_dir" ]] || self_test_fail "控制字符夹具被删除"
  [[ -d "$c1_dir" ]] || self_test_fail "C1 控制字符夹具被删除"
  [[ -d "$lf_dir" ]] || self_test_fail "换行夹具被删除"
  [[ -d "$sandbox/cwd/peri-nested" ]] || self_test_fail "换行夹具的当前目录同名片被删除"
  self_test_ok "2/8 控制字符名字被隔离"

  log "[self-test] 3/8 两次清单 sha256 相同"
  sha1="$(manifest_sha_of "$CAPTURE_OUT")"
  capture run_sandbox --plan
  sha2="$(manifest_sha_of "$CAPTURE_OUT")"
  [[ "$sha1" =~ ^[0-9a-f]{64}$ ]] || self_test_fail "清单未输出合法 sha256：'${sha1}'"
  [[ "$sha1" == "$sha2" ]] || self_test_fail "两次清单 sha256 不一致：${sha1} != ${sha2}"
  self_test_ok "3/8 清单稳定：${sha1}"

  log "[self-test] 4/8 错误 sha256 中止且不删除"
  wrong="0000000000000000000000000000000000000000000000000000000000000000"
  capture run_sandbox --confirm "$wrong"
  [[ "$CAPTURE_RC" == "3" ]] || self_test_fail "错误令牌应退出 3，实际 ${CAPTURE_RC}"
  [[ -d "$sandbox/repo/prototypes/v1/target" ]] || self_test_fail "错误令牌删除了缓存夹具"
  [[ -d "$sandbox/tmp/peri-fake-cache" ]] || self_test_fail "错误令牌删除了临时夹具"
  self_test_ok "4/8 错误令牌被拒绝"

  log "[self-test] 5/8 令牌匹配：外部 --confirm 不删除，沙箱删除只在 self-test 内部"
  # 第一段：即使把扫描根指向沙箱、令牌也匹配，外部 --confirm 仍必须退出 4 且不删除。
  capture run_sandbox --confirm "$sha1"
  [[ "$CAPTURE_RC" == "4" ]] || self_test_fail "沙箱根下的 --confirm 也必须退出 4，实际 ${CAPTURE_RC}：${CAPTURE_OUT}"
  [[ -d "$sandbox/repo/prototypes/v1/target" ]] || self_test_fail "外部 --confirm 删除了缓存夹具"
  [[ -d "$sandbox/tmp/peri-fake-cache" ]] || self_test_fail "外部 --confirm 删除了临时夹具"
  case "$CAPTURE_OUT" in
    *"未启用真实删除"*) ;;
    *) self_test_fail "外部 --confirm 未声明真实删除未启用：${CAPTURE_OUT}" ;;
  esac
  # 第二段：删除引擎只能由 self-test 自己调用，删除范围限定为本次 mktemp 沙箱的候选。
  self_test_delete "$sha1"
  [[ ! -e "$sandbox/repo/prototypes/v1/target" ]] || self_test_fail "缓存夹具未被删除"
  [[ ! -e "$sandbox/tmp/peri-fake-cache" ]] || self_test_fail "allowlist 临时夹具未被删除"
  [[ -d "$sandbox/tmp/peri-evidence-dir" ]] || self_test_fail "受保护证据目录被删除"
  [[ -f "$sandbox/tmp/peri-evidence-dir/checker.json" ]] || self_test_fail "证据文件被删除"
  [[ -f "$sandbox/tmp/peri-alpha-dir/REPORT.md" ]] || self_test_fail "REPORT.md 证据目录被删除"
  [[ -f "$sandbox/tmp/peri-beta-dir/results.md" ]] || self_test_fail "results* 证据目录被删除"
  [[ -f "$sandbox/tmp/peri-gamma-dir/round1.log" ]] || self_test_fail "*.log 证据目录被删除"
  [[ -f "$sandbox/tmp/peri-delta-dir/criteria.json" ]] || self_test_fail "criteria* 证据目录被删除"
  [[ -d "$esc_dir" ]] || self_test_fail "控制字符夹具被删除"
  [[ -d "$c1_dir" ]] || self_test_fail "C1 控制字符夹具被删除"
  [[ -d "$lf_dir" ]] || self_test_fail "换行夹具被删除"
  [[ -d "$sandbox/cwd/peri-nested" ]] || self_test_fail "换行夹具的当前目录同名片被删除"
  [[ -d "$sandbox/tmp/keep-me" ]] || self_test_fail "非白名单目录被删除"
  [[ -f "$sandbox/docker-volumes.txt" ]] || self_test_fail "沙箱 docker 清单被改动"
  self_test_ok "5/8 外部 --confirm 不删除；self-test 内部只删除沙箱候选夹具"

  # 以下三条是生产路径断言：缺陷 1（C5）之所以没被自测发现，就是因为自测只走 sandbox
  # 分支。三条都不删除任何东西：--help 只打印；--bogus 在参数解析阶段就退出；
  # --confirm 匹配后也只打印并退出 4（真实删除未启用，与是否设置沙箱环境变量无关）。
  log "[self-test] 6/8 生产路径：--help 退出 0"
  capture run_production --help
  [[ "$CAPTURE_RC" == "0" ]] || self_test_fail "--help 应退出 0，实际 ${CAPTURE_RC}：${CAPTURE_OUT}"
  case "$CAPTURE_OUT" in
    *"用法"*) ;;
    *) self_test_fail "--help 没有输出用法" ;;
  esac
  self_test_ok "6/8 --help 退出 0"

  log "[self-test] 7/8 生产路径：未知参数退出 2（继承 locale ${LANG:-<unset>}）"
  capture run_production --bogus
  [[ "$CAPTURE_RC" == "2" ]] || self_test_fail "未知参数应退出 2，实际 ${CAPTURE_RC}：${CAPTURE_OUT}"
  case "$CAPTURE_OUT" in
    *"unbound variable"*) self_test_fail "未知参数在 ${LANG:-<unset>} locale 下触发 unbound variable（C5）" ;;
  esac
  case "$CAPTURE_OUT" in
    *"未知参数"*) ;;
    *) self_test_fail "未知参数没有给出用法错误提示：${CAPTURE_OUT}" ;;
  esac
  self_test_ok "7/8 未知参数退出 2"

  log "[self-test] 8/8 生产路径：匹配令牌仍不删除（只读扫描真实枚举根）"
  # 硬断言是「--confirm 之后没有任何候选消失」——这才是「没删除」的直接证据。
  # /private/tmp 是共享目录，其它进程随时可能新增 allowlist 匹配的目录，那会让清单令牌
  # 变化，但不构成本脚本删除的证据，因此令牌相等只作报告项。plan 与 confirm 之间若被
  # 外部改动，设计上必须拒绝（退出 3）；这里重取一次令牌，不掩盖任何删除。
  attempt=0
  while :; do
    capture run_production --plan
    [[ "$CAPTURE_RC" == "0" ]] || self_test_fail "生产 --plan 应退出 0，实际 ${CAPTURE_RC}：${CAPTURE_OUT}"
    prod_token="$(manifest_sha_of "$CAPTURE_OUT")"
    [[ "$prod_token" =~ ^[0-9a-f]{64}$ ]] || self_test_fail "生产 --plan 未输出合法 sha256：'${prod_token}'"
    prod_candidates="$(printf '%s\n' "$CAPTURE_OUT" | awk '
      /^  candidate: /{ line=$0; sub(/^  candidate: /,"",line); sub(/ \(size=.*\)$/,"",line); print line }')"
    capture run_production --confirm "$prod_token"
    if [[ "$CAPTURE_RC" == "3" && "$attempt" == "0" ]]; then
      attempt=1
      continue
    fi
    break
  done
  expected=4
  [[ -n "$prod_candidates" ]] || expected=0
  [[ "$CAPTURE_RC" == "$expected" ]] \
    || self_test_fail "生产 --confirm 应退出 ${expected}，实际 ${CAPTURE_RC}：${CAPTURE_OUT}"
  case "$CAPTURE_OUT" in
    *"unbound variable"*) self_test_fail "生产 --confirm 出现 unbound variable" ;;
  esac
  if [[ -n "$prod_candidates" ]]; then
    missing=""
    while IFS= read -r path; do
      [[ -n "$path" ]] || continue
      [[ -e "$path" ]] || missing="${missing} ${path}"
    done <<< "$prod_candidates"
    [[ -z "$missing" ]] || self_test_fail "生产 --confirm 后有候选消失：${missing}"
    case "$CAPTURE_OUT" in
      *"未启用真实删除"*) ;;
      *) self_test_fail "生产 --confirm 未声明真实删除未启用：${CAPTURE_OUT}" ;;
    esac
  fi
  capture run_production --plan
  [[ "$CAPTURE_RC" == "0" ]] || self_test_fail "生产复扫应退出 0，实际 ${CAPTURE_RC}"
  prod_after="$(manifest_sha_of "$CAPTURE_OUT")"
  if [[ "$prod_after" == "$prod_token" ]]; then
    self_test_ok "8/8 生产 --confirm 退出 ${expected}，候选全部仍在，令牌未变"
  else
    self_test_ok "8/8 生产 --confirm 退出 ${expected}，候选全部仍在；令牌因外部进程改动而变化（不构成本脚本的删除证据）"
  fi

  self_test_ok "PASS 8/8（未触碰真实系统）"
}

print_help() {
  cat <<'EOF'
perf-cleanup.sh — 性能实验清理计划器（默认只读）

默认只读：无参数与 --plan 等价，只枚举、打印清单和将执行的命令，不删除任何东西。
真实删除未启用：--confirm 令牌匹配后仍只打印命令并以退出码 4 结束（无候选时退出 0）。
本脚本唯一的删除代码只在 --self-test 内部对本次 mktemp 沙箱（目录名 peri-cleanup-selftest.*）
里的假目标执行；该授权来自脚本内部变量，不从环境变量读取任何授权开关，外部调用方无法把
这套删除扩展到 self-test 沙箱之外。
docker 写操作永不执行（含 system/volume prune 批量形式），也不碰进程/PID、不执行 git
add/commit/push。工作树永不进入候选：脚本不生成任何 worktree 删除命令，全部工作树只
列出、交人工复核。

用法：
  scripts/perf-cleanup.sh                  dry-run（等价 --plan）
  scripts/perf-cleanup.sh --plan           dry-run
  scripts/perf-cleanup.sh --confirm SHA    校验一次性清单令牌
  scripts/perf-cleanup.sh --self-test      沙箱自测，不触碰真实系统
  scripts/perf-cleanup.sh --help

令牌：SHA 必须等于本次重算的 manifest-sha256（只覆盖候选删除集的类别+路径，不含大小/
时间戳/受保护项）。不匹配时打印本次清单并以退出码 3 中止；令牌无法反推清单。

受保护类别（显式判定，只列出，永不进入候选与令牌）：
  ownership marker、launcher stop proof、失败证据（命名含 evidence/proof/marker/
  ownership/launcher-stop/report/summary/checker/crash/recovery/keep/backup，或目录
  3 层内含 *.jsonl、*.log、*.patch、REPORT.md、results*、criteria*、summary.json、
  summary.md、checker.json 等）；
  全部 git worktree（主工作树、有未提交改动的、名称干净的都算：删除会丢未推送提交与
  栈内验证状态，必须人工复核）；全部 docker 卷（本仓库不删除任何卷）；
  /private/tmp 顶层不匹配 allowlist 的项；符号链接。
  名字含控制字符（ESC 等 C0/C1、制表符、换行）的项同样受保护：路径在输出中替换为
  <unsupported-name>，不会成为候选，也不会出现在 rm -rf 命令里。

/private/tmp allowlist（脚本内可见）：peri-*  r7*-  rfa-*；不匹配项只列出。

受保护项展示：每类都打印总数；/private/tmp 下匹配 allowlist 的受保护项（真正可能变成
候选的那部分）全量列出，docker 卷与不匹配 allowlist 的临时项按 200 条截断。

退出码：0 dry-run/无候选/自测通过；1 内部错误；2 用法错误；3 令牌不匹配；4 真实删除未启用。

环境钩子（不设置就扫描真实系统；三者都只决定「扫哪里」，不授权删除）：
  PERF_CLEANUP_REPO_ROOT             仓库扫描根（默认脚本所在仓库）；--plan 与 --confirm 都生效
  PERF_CLEANUP_TMP_ROOT              临时目录扫描根（默认 /private/tmp）；--plan 与 --confirm 都生效
  PERF_CLEANUP_DOCKER_VOLUMES_FILE   用文件替代 docker volume ls -q（只读）；--plan 与 --confirm 都生效
历史变量 PERF_CLEANUP_SANDBOX 与 PERF_CLEANUP_MARKER_ROOT 自本版本起不再被读取：设置它们
不会启用删除，也不会改变上述三个扫描根。
EOF
}

main() {
  local arg="${1:-}"
  case "$arg" in
    ""|--plan)
      if (( $# > 1 )); then usage_error "--plan 不接受额外参数"; fi
      run_plan
      ;;
    --confirm)
      if (( $# != 2 )); then usage_error "--confirm 需要一个 sha256"; fi
      run_confirm "$2"
      ;;
    --self-test)
      if (( $# != 1 )); then usage_error "--self-test 不接受额外参数"; fi
      self_test
      ;;
    --help|-h)
      if (( $# != 1 )); then usage_error "--help 不接受额外参数"; fi
      print_help
      ;;
    *)
      # 变量后面紧跟全角括号时必须用 ${var}：bash 3.2 在 UTF-8 locale 下会把多字节
      # 字符的字节当成变量名的一部分，导致 `arg?: unbound variable` 并退出 1（C5）。
      usage_error "未知参数：${arg}（用 --help 查看用法）"
      ;;
  esac
}

main "$@"
