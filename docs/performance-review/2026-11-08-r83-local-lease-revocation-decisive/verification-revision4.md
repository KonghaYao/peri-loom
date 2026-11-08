# R83 revision 4 判据冻结件 —— 独立验证报告（verification-revision4）

- 验证对象：`docs/r83-rev4` @ `d981c0f370019d097a7095a1e4979c95237c28ca`（父链基于 `39c7fbca`）
- 冻结件 worktree：`/private/tmp/r83-rev4/main`
- 候选（本轮**不评测**）：`fix/r82-local-lease-revocation` @ `e5607b143ec2101628c7972a680a6362c9869965`
- 判据目录：`docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/`
- 对照基线：revision 3 独立验证 FAIL 报告（`/private/tmp/r83-u01/r83-verification-report.md.bak`，
  sha256 `51d1aa5a43acd7838ef4981dc9912dd4b8ec912e4605cf40fa87f069b851a57d`，450 行）——已逐字节核对，
  与仓库内 `verification-revision3.md` 完全相同
- 只读声明：除本文件外未创建/修改/删除任何文件；未 push/tag/reset/rebase/stash/clean；未切换任何 worktree 分支；
  变异测试只在 `/private/tmp/r83-mut/` 的本地硬链接克隆上做

---

## 1. 判决

**FAIL**

11 条声明阻断中 **10 条闭环**（R4-B1、B2、B5、B6、B7、B8、B9、B10、B11、N1），
**R4-B3 / R4-B4 未闭环**：`cr4e_construction.calibration.procedure[3]` 仍是 rev3 的「首增量 → 立即
SIGCONT」序列，与 `CP-CR4E.commands[4]`、`protocol.md §12.4`、`adversarial.md §3`、`freeze.txt R83-B4`、
`known_gaps.KG-6.fact` 的「保持 STOP 到汇总行 → SIGCONT」直接冲突；且同一段 `procedure[5]` 仍要求
`errors≥1` / `elapsed_us≥200000`，在该序列下不可达（立即 CONT ⇒ authority 立即回复 ⇒ `errors=0`、
`elapsed≈30ms`）。按该段字面执行必得 `CP-CR4E = CONSTRUCTION_FAILED` ⇒ `round = NOT_PROVEN(not_run)`，
性能永远开跑不了——与 revision 3 被独立验证判 FAIL 的第 3、4 条阻断同类。

另有 **1 条新发现的同类 fail-open**（非本轮 10 项阻断之一，rev3 已存在）：
`void_conditions[2]`（审计链不连续 ⇒ void）与 `retest_rule` / `gates.soak.pass_function` / `SC-28` /
`revision_4.numeric_authority.soak`（审计链断裂 ⇒ FAIL，不得补跑洗掉）互相矛盾。

机械检查体系 **36/36 PASS 可复现、rev3 负向对照 20 项变红与声称完全一致**，但在上述两处均**没有牙齿**：
8 组指定变异中有 3 组未按预期变红（细节见 §6）。

---

## 2. 冻结件身份与完整性

### Check 2.1：最小探针

**Command run:**
```
git -C /private/tmp/r83-rev4/main rev-parse HEAD
```
**Output observed:**
```
d981c0f370019d097a7095a1e4979c95237c28ca
```
**Result: PASS**

### Check 2.2：worktree 干净、13 条单亲链、无 merge、无 tag、无远端分支

**Command run:**
```
cd /private/tmp/r83-rev4/main
git rev-parse --abbrev-ref HEAD
git status --short
git log --oneline 39c7fbca..d981c0f3
for c in $(git rev-list --reverse 39c7fbca..d981c0f3); do
  echo "$(git rev-parse --short $c) parents=$(git cat-file -p $c | grep -c '^parent ')"; done
git rev-list --merges 39c7fbca..d981c0f3 | wc -l
git tag --points-at d981c0f3 ; git branch -r --contains d981c0f3
git merge-base --is-ancestor 39c7fbca d981c0f3 && echo ANCESTOR=TRUE
```
**Output observed:**
```
docs/r83-rev4
（git status --short 为空，零行）
d981c0f3 docs(r83)：补充文本后刷新 36 条检查输出
3af9c209 docs(r83)：把 CR-4e 的目标属性不变与传导链约束写入冻结文本
c9f5d381 docs(r83)：重新冻结后刷新 36 条检查的原始日志
487c0a5f docs(r83)：G0-2(c) 改用完整路径，避免相对路径空输出假通过
5a146338 docs(r83)：以干净输出目录重跑 revision 3 负向对照
5b94fb05 docs(r83)：以最终提交重跑 36 条检查并刷新转录
99f12bc3 docs(r83)：让 C31 的输出与运行顺序无关
7e28786d docs(r83)：以最终树重跑检查并更新原始日志
adb7faad docs(r83)：提交 36 条检查的原始日志并在转录中记录退出码
63b0bb04 docs(r83)：落盘 36 条检查的实跑输出与 revision 3 负向对照
3e9c15cb docs(r83)：修正检查器的布尔字面量、rev3 自比较与历史块白名单
6cf459ba docs(r83)：修订 revision 4 三处文本并修正检查器自身的误判
7b1f00db docs(r83)：判据 revision 4（11 项阻断闭环 + 可执行机械检查）
（13 行，逐条 parents=1；git rev-list --merges 输出 0）
（git tag --points-at 空；git branch -r --contains 空）
ANCESTOR=TRUE
```
**Result: PASS**

### Check 2.3：diff 范围与规模

**Command run:**
```
cd /private/tmp/r83-rev4/main
git diff --shortstat 39c7fbca..d981c0f3
git diff --name-only 39c7fbca..d981c0f3 | grep -v '^docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/'
git diff --name-only 39c7fbca..d981c0f3 -- prototypes/ scripts/
git diff --stat 39c7fbca..d981c0f3 -- docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/revision3-checks.txt
```
**Output observed:**
```
 48 files changed, 2589 insertions(+), 297 deletions(-)
（R83 目录之外的路径：零行）
（prototypes/ 与 scripts/ 改动：零行）
（revision3-checks.txt 的 diff：零行）
```
**判定**：48 文件、全落在 R83 目录内、`prototypes/` 与 `scripts/` 零改动、`revision3-checks.txt` 零 diff —— 全部符合。
**但 `+2589/−297` 与任务书声称的 `+2583/−297` 差 6 行**。逐提交累计 `git diff --shortstat 39c7fbca..<commit>` 定位到：
`adb7faad` 起到 `c9f5d381` 均为 `2583`，`3af9c209`（"把 CR-4e 的目标属性不变与传导链约束写入冻结文本"，2 文件 +8/−2）之后变成 `2589`。
即任务书的 `+2583` 是 `3af9c209` 之前的快照，**不是冻结件自身的不一致**；五个内容文件的 sha256 与声明完全一致（见 2.4）。
**Result: PASS（附带记录：任务书的 +2583 为过时数字）**

### Check 2.4：五个文件的 sha256 / 行数 / 字节数（自算 vs 声称）

**Command run:**
```
cd /private/tmp/r83-rev4/main
for f in criteria.json protocol.md gate0.md adversarial.md freeze.txt; do
  printf "%-16s " "$f"
  printf "sha="; git show d981c0f3:$D/$f | shasum -a 256 | cut -d' ' -f1 | tr -d '\n'
  printf "  lines="; git show d981c0f3:$D/$f | wc -l | tr -d ' \n'
  printf "  bytes="; git cat-file -s d981c0f3:$D/$f
done
```
**Output observed:**
```
criteria.json    sha=3a6c994a3e995c8a21b490efc6b4e6b8d598f3fc20ea703ec1f2375f3937e4ff  lines=2301  bytes=202759
protocol.md      sha=d39f2929b864403dc0af6d0bf1176921fd1ee7197f700a8d04bc46b6d16cb4f6  lines=286  bytes=20468
gate0.md         sha=c1e037bb626ef75eb81f80d82184ac58fbf3e46071805076d82907b4ac6b5010  lines=282  bytes=19536
adversarial.md   sha=4a1a1b74bc526fe7dfef6f496bff0bc354fe5eec7a90cc270ad7b37b947b0cc1  lines=441  bytes=35558
freeze.txt       sha=798528747e9c2fc1a31398c034e1cc9ac3af2c8d11d3a308354f6e0f067ef061  lines=614  bytes=47287
```
逐项与任务书声称的 15 个值（5 文件 × sha/lines/bytes）**完全一致**。
**Result: PASS**

### Check 2.5：supersedes 链与时间先后

**Command run:**
```
cd /private/tmp/r83-rev4/main
git show 39c7fbca:$D/freeze.txt | shasum -a 256
git show d981c0f3:$D/freeze.txt | sed -n '1,31p'
```
**Output observed:**
```
eead80bf6a5c630df5a1b086af9f8d68ecd7df47cf2ab522cb06b41a43bbe7db  -
...
revision=4
supersedes_freeze_sha256=eead80bf6a5c630df5a1b086af9f8d68ecd7df47cf2ab522cb06b41a43bbe7db
supersedes_frozen_at_utc=2026-11-08T09:25:17Z
supersedes_commit=39c7fbca912596f25e798d03413b39908e2040ab
revision_reason=independent verification of revision 3 FAIL (10 blockers + non-reproducible check system), before any measurement

frozen_at_utc=2026-11-08T10:25:44Z
frozen_by=执行（execution）agent，docs-only 提交

criteria.json    sha256=3a6c994a… lines=2301  bytes=202759
protocol.md      sha256=d39f2929… lines=286   bytes=20468
gate0.md         sha256=c1e037bb… lines=282   bytes=19536
adversarial.md   sha256=4a1a1b74… lines=441   bytes=35558
```
`supersedes_freeze_sha256` == 39c7fbca 的 freeze.txt 现算值（`eead80bf…`）；`supersedes_commit` == `39c7fbca…`，两者自洽；
`supersedes_frozen_at_utc=09:25:17Z` < `frozen_at_utc=10:25:44Z`，先后合理。
**Result: PASS**

### Check 2.6：四条零/假声明（自行核对，不采信「齐全」说法）

**Command run:**
```
cd /private/tmp/r83-rev4/main
git show d981c0f3:$D/freeze.txt | grep -n "measurement_legs_at_freeze\|performance_legs_started\|gate0_started\|construction_probe_started"
python3 -c "…打印 criteria.freeze_revision 与 criteria.freeze 的四个键…"
git ls-tree -r --name-only d981c0f3 -- $D/ | grep -vE "criteria.json|protocol.md|gate0.md|adversarial.md|freeze.txt|checks/|revision3-checks.txt|verification-revision3.md"
```
**Output observed:**
```
freeze.txt:27 measurement_legs_at_freeze=0
freeze.txt:28 performance_legs_started=false
freeze.txt:29 gate0_started=false
freeze.txt:30 construction_probe_started=false
freeze_revision: {'measurement_legs_at_freeze': 0, 'performance_legs_started': False, 'gate0_started': False, 'construction_probe_started': False}
freeze        : {'measurement_legs_at_freeze': 0, 'performance_legs_started': False, 'gate0_started': False, 'construction_probe_started': False}
（证据目录中除五个内容文件 + checks/ + revision3-checks.txt + verification-revision3.md 外：无任何其它文件）
```
四条声明在 `freeze.txt`、`criteria.freeze`、`criteria.freeze_revision` **三处全部为 0/false**；
证据树里**不存在** `legs/`、`gate0/`、`crash-recovery/`、`measurement/` 等测量产物 ⇒
「零测量腿、Gate 0 未开始、构造探针未开始」为**事实成立**，不是空声明。
**Result: PASS**

### Check 2.7：freeze.txt 是否自述「必须提交在 main 上」

**Command run:**
```
cd /private/tmp/r83-rev4/main
git show d981c0f3:$D/freeze.txt | grep -n "main 上\|提交在 main\|必须提交\|落盘 ref"
```
**Output observed:**
```
（无命中；仅 460/555 行出现与 commit/landing 无关的「分支」字样）
```
**判定**：freeze.txt **没有**「冻结件必须提交在 main 上」的明文要求。落盘 ref 为 `docs/r83-rev4`（本地 `main` 仍为
`39c7fbca`）**不违反任何书面规则**，但属**偏离**：冻结件不在此前所有轮次共用的 `main` 上，任何 `main` 上的
`git show main:…/criteria.json` 读到的仍是 revision 3。**影响**：本报告的 REV 必须显式写 `d981c0f3`；
执行者若在 `main` 上按目录名取判据，会误取 rev3。**该偏离不单独判 FAIL**，但必须由协调者在放行时显式确认。
**Result: 记录（非 FAIL，偏离需知会）**

---

## 3. 11 条阻断 + R4-N1 逐条闭环

### R4-B1 G0-2 pathspec 拆分 —— **PASS（已闭环）**

**Command run:**
```
cd /private/tmp/r83-rev4/main
git diff --name-only 5f811433 e5607b14 -- prototypes/v1/src   | wc -l
git diff --name-only 5f811433 e5607b14 -- prototypes/v1/tests | wc -l
git diff --name-only 5f811433 e5607b14 -- prototypes/v1/platform | wc -l
git diff --name-only 5f811433 e5607b14 | wc -l
python3 - <<'PY'  # 集合关系
src=…; tests=…; plat=…; whole=…
print((src|tests|plat)==whole, not(src&tests), not(src&plat), not(tests&plat), whole-(src|tests|plat))
PY
```
**Output observed:**
```
6
3
3
12
src 6 tests 3 plat 3 whole 12
union==whole: True
pairwise disjoint: True True True
outside union: set()
```
`G0-2.assert[5]` 的 (a1)(a2)(a3)(a4) 逐条列出与上述集合**完全一致**的完整路径，并明确要求
(a4) = (a1)∪(a2)∪(a3) 的 12 项、不存在第 13 项。
**Result: PASS**

### R4-B2 hunk 头 / 行区间 / import 豁免 —— **PASS（已闭环）**

**Command run:**
```
cd /private/tmp/r83-rev4/main
git diff -U0 5f811433 e5607b14 -- prototypes/v1/src/authority_rpc/provider.rs | grep -E '^@@'
git diff -U0 5f811433 e5607b14 -- prototypes/v1/src/authority_rpc/provider.rs | grep -c '^+'
git diff -U0 5f811433 e5607b14 -- prototypes/v1/src/authority_rpc/provider.rs | grep -c '^-[^-]'
git show e5607b14:prototypes/v1/src/authority_rpc/provider.rs | sed -n '120,155p' | nl -ba -v120
```
**Output observed:**
```
@@ -4 +4,3 @@ use crate::object_store::{ObjectStore, PutCondition, StoredObject};
@@ -122,0 +125,25 @@ impl RemoteAuthorityProvider {
29        ← grep '^+' 含 "+++" 文件头 1 行，故净 + 行 = 28
1
   125	                     ← 空行（新增）
   126	/// The authority's view of one database's lease…
   127	/// `get_database_state` command.
   128	///
   129	/// Deliberately uncached: …
   130	/// cache would push the detection bound out by the cache lifetime. …
   131	/// from that pass so one slow authority cannot hold the whole pass.
   132	pub(crate) fn database_state(
   …
   149	}
   150	}
```
- 两个 hunk 头**逐字**为 `@@ -4 +4,3 @@`（3+/1−）与 `@@ -122,0 +125,25 @@`（25+/0−），合计 **+28/−1**。
- `database_state` 覆盖 **125–149**（125 空行、126–131 doc、132 签名、149 函数闭合）；150 是 `impl` 的 `}`。
- 3 条 import 改写（`use crate::ownership::types::{` / 成员行 / `};`）确实不在 `database_state` 内，
  判据文本显式豁免这 3 条并要求「其余 25 条全部落在 125–149 内」，**豁免理由成立**。
- 附带更正：revision 3 验证报告的「27 条 `+`」是复算笔误（`grep -c '^+[^+]'` 漏掉新增的空行）；
  rev4 的 28 正确。本次独立复算 3+25=28。
**Result: PASS**

### R4-B3 标定动作 SIGCONT vs SIGKILL —— **FAIL（未闭环）**

**Command run:**
```
cd /private/tmp/r83-rev4/main
python3 -c "…打印 cr4e_construction.calibration.procedure[3] 与 [5]…"
git show d981c0f3:$D/protocol.md | sed -n '234,252p'
python3 -c "…打印 CP-CR4E.commands[4]…"
```
**Output observed:**
```
calibration.procedure[3] =
'4) 首次出现 `Qn > Q0` 即记一次命中（记录 Q0、Qn、触发时刻），随后 `kill -CONT <authority_pid>`
（若用方案 P 同时 `kill -CONT <platform_pid>`），收集被杀/被冻结前最后一条
`NATIVE_LEASE_REVALIDATE` 汇总行。'

calibration.procedure[5] =
'6) 逐次核对命中期间最后一条汇总行：`errors ≥ 1`、`revoked = 0`、`elapsed_us ≥ 200000`，
且全程无 `pass_failed` 行；结果写 crash-recovery/CR-4/CR-4e/calibration.json。'

protocol.md §12.4（第 236-238 行）=
'- 标定：`SIGSTOP` authority → 观察到首个 Recv-Q 增量 → **保持 STOP**（不 SIGCONT）直到该 pass 的
  汇总行出现（`errors≥1`、`elapsed_us ≥ 200000`）→ `SIGCONT`。标定阶段**不执行 `kill -9`**。'

CP-CR4E.commands[4] =
'… **保持 STOP，不 SIGCONT**，等待 worker stderr 出现新的汇总行（超时 3 s）：要求 `pass > P_prev`、
`polled == 1`、`errors ≥ 1`、`revoked == 0`、`elapsed_us ≥ 200000`；同时要求 sink 出现一条…'
```
同一冻结件里同时存在两套互斥的标定序列：
- **A（正确）**：CP-CR4E.commands[4] / protocol.md §12.4 / adversarial.md §3 / freeze.txt R83-B4 / KG-6.fact
  = 首增量 → 保持 STOP → 等 `errors≥1` 的汇总行 → SIGCONT。
- **B（残留）**：`cr4e_construction.calibration.procedure[3]` = 首增量 → **立即 SIGCONT** → 再去收集汇总行。

`calibration.procedure[5]` 要求「命中期间最后一条汇总行 `errors≥1`、`elapsed_us≥200000`」。按 B 执行时，
SIGCONT 后 authority 立即读取并回复，pass 成功返回 ⇒ `errors=0`、`elapsed≈30ms` ⇒ 步骤 6 必然不成立 ⇒
`CP-CR4E = CONSTRUCTION_FAILED` ⇒ `round = NOT_PROVEN(not_run)`。
这与 revision 3 被判 FAIL 的第 3、4 条阻断是**同一个缺陷**，rev4 只修了 CP-CR4E / protocol / adversarial /
freeze / KG-6，**漏改 `cr4e_construction.calibration.procedure`**。
`calibration` 字典只有 `procedure` 与 `success_criteria` 两个键，**没有任何优先级/废止声明**可以判定 A 覆盖 B。
**Result: FAIL** —— 与任务书「三份文件（criteria / protocol / adversarial）+ freeze 之间不得再有互相矛盾的字面要求」直接冲突。

### R4-B4 `errors≥1` + `elapsed_us≥200000` 归位 —— **FAIL（未闭环，与 B3 同源）**

**Command run:**
```
cd /private/tmp/r83-rev4/main
python3 - <<'PY'   # 遍历 criteria 全部字符串，列出含 elapsed_us / 200000 / errors≥1 的活路径
walk(criteria.json)
PY
python3 -c "…检查 formal.procedure / formal.assertions 是否含这些 token…"
```
**Output observed:**
```
formal 内：'errors≥1' absent / 'errors ≥ 1' absent / '200000' absent / 'elapsed_us' absent / 'sink' absent
criteria 活路径命中：
  correctness.construction_probe.items[2].goal
  correctness.construction_probe.items[2].commands[4]
  correctness.construction_probe.items[2].success_criteria[2..3]
  correctness.crash_recovery.items[4].cr4e_construction.calibration.procedure[5]
  correctness.crash_recovery.items[4].cr4e_construction.calibration.success_criteria[2..3]
  correctness.crash_recovery.items[4].cr4e_construction.budget_arithmetic_kept_only_as_sanity
  known_gaps[5].fact
  correctness.gate0.instrumentation_policy.trace_contract（仅 trace 字段名，非要求）
```
「`errors≥1`/`elapsed_us` 只出现在标定、formal 腿一个都不含」这一点 **成立**（formal 全 green）；
但 `calibration.procedure[5]` 的存在使这些阈值落在**一个不可达的标定序列**上（见 B3）。
因此 B4 的「归位」只在 formal 一侧闭环，标定一侧仍与 procedure 自相矛盾。
**Result: FAIL（未闭环）**

### R4-B5 `P_kill == P_inc ≥ 2` 与删除 sink 证据 —— **PASS（已闭环）**

**Command run:**
```
cd /private/tmp/r83-rev4/main
python3 -c "…打印 formal.procedure[2] 与 formal.assertions[3]…"
git show d981c0f3:$D/criteria.json | grep -c "有 pass N"
```
**Output observed:**
```
formal.procedure[2] = '…记录 `t_inc`、`Qn`、`P_inc`（同一次采样里的最大已打印 pass；要求 `P_inc ≥ 2`）；
**立即** `kill -9 <worker_pid>`…'
formal.assertions[3] = '被杀 worker 的 pass 计数不变量：P_inc ≥ 2、P_kill == P_inc、
pass = P_inc+1 的汇总行不存在（证明 worker 死在一次 pass 内）'
criteria.json 中 "有 pass N" 仅 2 处，均在 revision_log 的 B-5 issue 描述（否定语境）；freeze.txt 1 处同
```
正式腿不再要求被杀 pass 的汇总行或被杀 worker 的 sink 事件；`P_inc` / `P_kill` 在 procedure 中定义、
在 assertions 中断言相等且 ≥2。**Result: PASS**

### R4-B6 void/fail 分类 —— **PASS（按声明范围），但另有同类残留（见 §10-1）**

**Command run:**
```
cd /private/tmp/r83-rev4/main
python3 -c "…打印 performance.void_conditions / fail_conditions / verdict_rules.retest_rule…"
python3 -c "…打印 self_consistency.checked[SC-28].ruling 与 revision_4.numeric_authority.soak…"
```
**Output observed:**
```
void_conditions（共 10 项）：
  [0] 409 session_moved
  [1] 429 或任何配额拒绝（含 pipeline 内 quota_exceeded）
  [2] 审计链不连续（head != tail、缺号、重复）
  [3] launcher-stop 非 clean / unresolved_operations / docker stop 退出码非 0
  [4] fixture 不完整或 L1 row_count_mismatch
  [5] 响应字节不符
  [6] 二进制或 launcher sha256 不符
  [7] 卷或端口复用
  [8] 计时窗口内观测器开启
  [9] worker environ 与 arms 不符
fail_conditions（1 项）：
  [0] 任一腿出现 outcome_unknown / HTTP 502 / 503 / audit_unavailable（本场景不应出现时）⇒ FAIL，不是 void；
      不得按 void_procedure 重跑
retest_rule：'补跑只用于 void 条件（见 performance.void_conditions[1]；…）。5xx / outcome_unknown /
  审计链断裂是 FAIL，不是 void…'
SC-28.ruling：'…5xx/outcome_unknown/审计链断裂仍是 FAIL…；5xx/outcome_unknown 在 performance.fail_conditions'
numeric_authority.soak：void_on=[429, 配额拒绝]；fail_on=[5xx, outcome_unknown, 审计链不连续, session_moved]
```
任务书对 R4-B6 的四项要求：**恰 10 项 ✓**、**不含 5xx/unknown/502/503/audit_unavailable ✓**、**429 在 [1] ✓**、
`fail_conditions` 覆盖四类为 FAIL 而非 void ✓、`retest_rule` 与 `SC-28` 均引用 `void_conditions[1]` 一致 ✓。
**Result: PASS（附带 §10-1 的审计链残留）**

### R4-B7 CP-CR2 argv 信封 —— **PASS（已闭环）**

**Command run:**
```
cd /private/tmp/r83-rev4/main
python3 -c "…打印 revision_4.numeric_authority.cp_cr2.argv_source 与 CP-CR2.commands[1]…"
git show e5607b14:prototypes/v1/platform/dev.py | sed -n '1194,1209p'
git show e5607b14:prototypes/v1/platform/dev.py | grep -n "owned-proof.key"
git show e5607b14:prototypes/v1/platform/dev.py | sed -n '2140,2143p;546,554p;3054,3061p'
```
**Output observed:**
```
argv_source: '<run-dir>/launcher-startup-attempt.json 是 {payload, mac} 信封（dev.py:597-602 的
  signed_owned_identity；写入点 dev.py:2140-2143 的 write_startup_intent）。必须按 dev.py:1194-1209 的
  read_signed_private 等价流程读取：(1) 非符号链接、≤64 KiB、权限不含 0o077；(2) set(envelope)=={"payload","mac"}；
  (3) 用 <run-dir>/keys/owned-proof.key（32 字节、0600；dev.py:2941/2947）对 payload 做 HMAC-SHA256 并与 mac 比对；
  (4) json.loads(payload) 后取 ["commands"]["worker-a"]（dev.py:546-556 的 recorded_argv）。
  **直接 json.load(file)["commands"] 会 KeyError。**'

dev.py:1194  def read_signed_private(self, path, configuration, label):
dev.py:1195      if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077 or path.stat().st_size > 64*1024:
dev.py:1199          if set(signed) != {"payload", "mac"} or …
dev.py:1201          key = pathlib.Path(configuration["key_file"]).read_bytes()
dev.py:1202          if not hmac.compare_digest(signed["mac"], hmac.new(key, signed["payload"].encode(), hashlib.sha256).hexdigest()):
dev.py:1204          record = json.loads(signed["payload"], object_pairs_hook=unique_object)

dev.py:802   key_file = run_directory / "keys/owned-proof.key"
dev.py:2941  proof_key = self.directory / "keys/owned-proof.key"
dev.py:2947  self.config["owned_stop_proof"] = {… "key_file": str(proof_key) …}
dev.py:2142  atomic_private_json(self.directory / "launcher-startup-attempt.json",
dev.py:2143                      signed_owned_identity(configuration, self.startup_intent))
dev.py:546   def recorded_argv(attempt, name):  … commands.get(name)
dev.py:3056  commands = {**self.startup_intent.get("commands", {}), name: list(command)}
```
四要素（`payload` / `mac` / `owned-proof.key` / `read_signed_private`）在 `argv_source`、`CP-CR2.commands[1]`、
`KG-15.fact`、`adversarial.md §7` 四处齐全；`read_signed_private` 的四步（文件校验 → 信封键集 → HMAC → loads payload）
与判据文本**逐条等价**；`owned-proof.key` 路径、写入点、`recorded_argv`、`commands[name]` 赋值行号全部核对无误。
**Result: PASS**

### R4-B8 AM-12 fail_if / pass_function / how —— **PASS（已闭环）**

**Command run:**
```
cd /private/tmp/r83-rev4/main
python3 -c "…打印 AM-12.fail_if[3] / pass_function / binary_identity_note.how…"
```
**Output observed:**
```
fail_if[3] = 'base 与候选的平台二进制 sha256 不等，**且**未按 `binary_identity_note.fallback_if_still_unequal`
             判定等价（fallback 的三个条件：全部差异落在 __TEXT,__go_buildinfo、两侧 __TEXT,__text 段字节相同、
             两侧非测试 Go 生产源码 diff 为空）'
pass_function = '四条断言全部成立 ⇒ PASS（…断言 4 = 平台二进制逐字节相同，**或** sha256 不等但按
             `fallback_if_still_unequal` 判为等价且三项条件全部成立并落盘）'
binary_identity_note.how = '两侧都用**干净导出树**构建，不用工作区：`git archive <commit> | tar -x -C <out>/<side>`。
             **禁止** `git worktree add`（…不是干净导出树）。…'
```
`fail_if[3]` 是**合取式**（sha256 不等 **且** 未按 fallback 判等价）；`pass_function` 的 OR 分支与之一致；
`how` 只允许 `git archive`，并显式禁止 `git worktree add`。
**Result: PASS**

### R4-B9 `what_is_in_flight` 调用点 —— **PASS（已闭环，行号自核）**

**Command run:**
```
cd /private/tmp/r83-rev4/main
git grep -n "ValidateLease" e5607b14 -- prototypes/v1/src
git grep -n "validate_lease" e5607b14 -- prototypes/v1/src
git show e5607b14:prototypes/v1/src/ownership/runtime.rs | sed -n '440,470p;705,725p' | nl -ba
git show e5607b14:prototypes/v1/src/ownership/runtime.rs | sed -n '393,520p' | grep -n "provider\.\|database_state\|validate_lease"
```
**Output observed:**
```
prototypes/v1/src/authority_rpc/provider.rs:163:        self.validate_lease(&binding, role)?;
prototypes/v1/src/ownership/runtime.rs:716:        let fresh = self.provider.validate_lease(&lease.binding, role)?;
prototypes/v1/src/encryption/broker.rs:134:            .validate_lease(&lease.binding, lease.access_role)?;
prototypes/v1/src/import_cli.rs:69:    let lease = remote.validate_lease(&fixture.binding, role)?;
prototypes/v1/src/authority_rpc/server.rs:748/1352/1484   ← authority 服务端内部调用（非 worker 命令）

runtime.rs:449:            let remote = match self.provider.database_state(&identifier, deadline) {
runtime.rs:709-716:      fn fresh_deadline(...) { … let fresh = self.provider.validate_lease(...)?; }
revalidate_leases(393-520) 内的 provider 调用：仅 1 处 —— 57 行偏移处的 database_state（= 449 行）
```
判据文本列出的 4 个 worker 侧生产调用点（`provider.rs:163`=open_store、`runtime.rs:716`=fresh_deadline、
`broker.rs:134`、`import_cli.rs:69`）与 pass 的唯一调用点 `runtime.rs:449`，**与候选树逐行吻合**；
`revalidate_leases` 全程只发 `database_state`，从不发 `ValidateLease`；旧的「只由 open_store 发起」已被删除。
**Result: PASS**

### R4-B10 N-1…N-13 的 `issue` 与 `status` —— **PASS（已闭环）**

**Command run:**
```
cd /private/tmp/r83-rev4/main
python3 - <<'PY'
nb = criteria["revision_log"]["revision_3"]["non_blocking"]
for x in nb: print(x["id"], x.get("status"), bool(x.get("issue")), x.get("status_note"))
PY
```
**Output observed:**
```
count: 13
N-1: status='fixed' issue=yes status_note=-
N-2: status='fixed' issue=yes status_note=-
N-3: status='fixed' issue=yes status_note=-
N-4: status='fixed' issue=yes status_note=-
N-5: status='fixed' issue=yes status_note=-
N-6: status='fixed' issue=yes status_note=-
N-7: status='fixed' issue=yes status_note=-
N-8: status='fixed' issue=yes status_note=-
N-9: status='fixed' issue=yes status_note=-
N-10: status='fixed' issue=yes status_note=-
N-11: status='fixed' issue=yes status_note=-
N-12: status='fixed' issue=yes status_note=-
N-13: status='fixed' issue=yes status_note=yes
non-fixed: []
```
13 项全部具备 `issue` 与 `status`，status 一律 `fixed`，**无 `intentionally_retained` 之类的掩盖项**；
N-13 额外带 `status_note`（允许）。
**Result: PASS**

### R4-B11 `detail.command` / 扁平事件 —— **PASS（已闭环）**

**Command run:**
```
cd /private/tmp/r83-rev4/main
for f in criteria.json protocol.md gate0.md adversarial.md freeze.txt; do
  echo -n "$f: "; git show d981c0f3:$D/$f | grep -c "detail\.command"; done
for f in …; do git show d981c0f3:$D/$f | grep -n "detail\.command"; done
python3 -c "…检查 G0-2.assert[0..2] 的 event=/command=/dropped/write_errors…"
```
**Output observed:**
```
criteria.json: 4
protocol.md:   0
gate0.md:      0
adversarial.md:0
freeze.txt:    1

criteria.json:411  "issue": "sink 字段名 detail.command 不可寻址（事件是扁平的）"
criteria.json:722  "issue": "sink 字段名 detail.command 不可寻址（事件是扁平的）"
criteria.json:997  "detail.command field name"        ← 在 "removed" 数组内
criteria.json:1011 "no_such_field": "detail.command"  ← 否定式 schema 声明
freeze.txt:80      R4-B11 sink 字段名 `detail.command` 不可寻址（事件是扁平的）

assert[0]: event= yes | command= yes | dropped: yes | write_errors: yes
assert[1]: event= yes | command= yes
assert[2]: event= yes | command= yes
```
五处命中**全部**是「缺陷描述 / removed 列表 / no_such_field 否定声明」，**没有一处是操作性字段路径**；
`G0-2.assert[0..2]` 全部使用扁平 `event="authority_rpc_link"` + `command=<name>`，assert[0] 同时含
`dropped == 0` 与 `write_errors == 0`；`gate0.md`、`adversarial.md`、`protocol.md`、`FIX-3`、`KG-3` 均零命中，
`KG-3.fact` 已改为扁平口径。
**Result: PASS**（注：若按「全文一个字符都不许出现」的极端字面读法，5 处会命中；但它们都是否定语境，
删掉反而无法记录缺陷。按可执行语义判定为 PASS。）

### R4-N1 AM-5 措辞与判定式 —— **PASS（已闭环）**

**Command run:**
```
cd /private/tmp/r83-rev4/main
python3 -c "…打印 AM-5.expiry_marker_note.two_readings…"
git show d981c0f3:$D/adversarial.md | awk '/^### AM-5/{f=1} f{print} /^### AM-9/{f=0}'
for f in …; do git show d981c0f3:$D/$f | grep -c "互斥"; done
```
**Output observed:**
```
two_readings: '两个标记是**两个独立的判定项**，不是「两者都要出现」的合取，判定式固定为
  `count(NATIVE_LEASE_EXPIRED) ≥ 1 AND count(event=lease_revalidation outcome=revoked) = 0`。…
  **不得**写成「两者都必须出现」；两项互不为前提——…'

adversarial.md §AM-5 断言 5: '判定式是 **`count(NATIVE_LEASE_EXPIRED) ≥ 1` 且 `count(outcome=revoked) = 0`**：
  前者必须出现，后者必须不出现；两者不是同一份证据里的并列项，也不互为前提。**不得**要求两者同时出现，
  也不得把它们写成合取判定。`markers.json` 落盘两个行号数组。'

"互斥" 命中：criteria.json 6（全部在 revision_log / SC 说明的历史块）、freeze.txt 3（全部在历史修订记录）、
              protocol.md / gate0.md / adversarial.md 0
```
`two_readings` 与 `adversarial.md §AM-5` **都不含「互斥」**；判定式是 `≥1 AND ==0` 而不是要求两者都出现；
两处都显式写「互不为前提」，adversarial 还明写「不得要求两者同时出现」。剩余「互斥」命中全在历史记录块，
不影响活文本。
**Result: PASS**

---

## 4. `checks/` 是否真有牙齿

### Check 4.1：在 `d981c0f3` 上实跑 36 条检查

**Command run:**
```
D=/private/tmp/r83-rev4/main/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
OUT=/private/tmp/r83-rev4-verify-out ; rm -rf $OUT ; mkdir -p $OUT
cd /private/tmp/r83-rev4/main
REV=d981c0f370019d097a7095a1e4979c95237c28ca OUT=$OUT bash $D/checks/checks.sh
```
**Output observed:**
```
REV=d981c0f370019d097a7095a1e4979c95237c28ca
CHECK C01 PASS (rc=0)
… C02 … C35 全部 PASS (rc=0)
CHECK C36 PASS (rc=0)
CHECK-SUMMARY registered=36 emitted=36 fail=0
CHECK-EXIT exit_code=0
（进程退出码 0）
```
**Result: PASS**

### Check 4.2：与已提交 `checks/raw/` 逐字节比对

**Command run:**
```
diff -r /private/tmp/r83-rev4-verify-out $D/checks/raw
(cd /private/tmp/r83-rev4-verify-out && shasum -a 256 * | shasum -a 256)
(cd $D/checks/raw && shasum -a 256 * | shasum -a 256)
```
**Output observed:**
```
（diff -r 无输出）
BYTE-IDENTICAL
8e2e13628292cb34836811069e4ad980189dd4f472b0b03096909fcc7b3ec699  -
8e2e13628292cb34836811069e4ad980189dd4f472b0b03096909fcc7b3ec699  -
```
37 个文件（36 个 `C*.log` + `CHECK-SUMMARY`）逐字节相同。
**Result: PASS**

### Check 4.3：rev3 负向对照的实际红集

**Command run:**
```
OUT3=/private/tmp/r83-rev4-verify-rev3-clean ; rm -rf $OUT3 ; mkdir -p $OUT3
cd /private/tmp/r83-rev4/main
REV=39c7fbca912596f25e798d03413b39908e2040ab OUT=$OUT3 bash $D/checks/checks.sh > /private/tmp/r83-rev3-clean-stdout.txt
diff /private/tmp/r83-rev3-clean-stdout.txt $D/checks/output-rev3-control.txt
```
**Output observed:**
```
CHECK C01 PASS (rc=0)
CHECK C02 PASS (rc=0)
CHECK C03 FAIL (rc=1)
CHECK C04 PASS (rc=0)
CHECK C05 PASS (rc=0)
CHECK C06 PASS (rc=0)
CHECK C07 FAIL (rc=1)
CHECK C08 PASS (rc=0)
CHECK C09 PASS (rc=0)
CHECK C10 PASS (rc=0)
CHECK C11 FAIL (rc=1)
CHECK C12 PASS (rc=0)
CHECK C13 FAIL (rc=1)
CHECK C14 FAIL (rc=1)
CHECK C15 FAIL (rc=1)
CHECK C16 FAIL (rc=1)
CHECK C17 FAIL (rc=1)
CHECK C18 FAIL (rc=1)
CHECK C19 FAIL (rc=1)
CHECK C20 FAIL (rc=1)
CHECK C21 FAIL (rc=1)
CHECK C22 FAIL (rc=1)
CHECK C23 FAIL (rc=1)
CHECK C24 FAIL (rc=1)
CHECK C25 PASS (rc=0)
CHECK C26 PASS (rc=0)
CHECK C27 FAIL (rc=1)
CHECK C28 FAIL (rc=1)
CHECK C29 FAIL (rc=1)
CHECK C30 FAIL (rc=1)
CHECK C31 FAIL (rc=1)
CHECK C32 PASS (rc=0)
CHECK C33 PASS (rc=0)
CHECK C34 PASS (rc=0)
CHECK C35 PASS (rc=0)
CHECK C36 PASS (rc=0)
CHECK-SUMMARY registered=36 emitted=36 fail=1
CHECK-EXIT exit_code=1
diff 输出为空 → REV3-CONTROL-IDENTICAL-WITH-CLEAN-OUT
```
实际红集 **恰好 20 项**：
`C03 C07 C11 C13 C14 C15 C16 C17 C18 C19 C20 C21 C22 C23 C24 C27 C28 C29 C30 C31`
—— 与执行者声称**完全一致**。
C36 规定必须变红的 A 组 12 条（C07/C11/C13/C15/C16/C17/C18/C19/C20/C22/C23/C24）与 B 组 6 条
（C03/C27/C28/C29/C30/C31）**全部覆盖**（18/18 红）。C14、C21 不在 C36 清单内，但实测也红（依赖
`revision_4.numeric_authority`，rev3 无此块 ⇒ 异常 ⇒ FAIL）。
**Result: PASS**

### Check 4.4：check.py 是否有硬编码 PASS 表 / 自证 / 只验字符串

**Command run:**
```
cd /private/tmp/r83-rev4/main
grep -n "return True" $D/checks/check.py
grep -n "except" $D/checks/check.py
grep -n "output-rev4\|revision3-checks\|output-rev3" $D/checks/check.py
```
**Output observed:**
```
90:    return True, "json.loads(criteria.json) succeeded"     ← C01：JSON 解析成功
940:                return True                                  ← C35 的 permitted() 白名单判定
398/699/802/975:  except …                                    ← C28 寻址失败、C32 摘要缺失回退、run() 把异常转 FAIL
（output-rev4 / revision3-checks / output-rev3：0 命中）
```
逐条读完 C01…C36：
- **不存在** `CHECK <id> PASS` 硬编码表（C31 自己在扫这个，且 M10 证明它会红）。
- **不读取** `output-rev4.txt`、`revision3-checks.txt` 自证。
- 每条 `ok` 都由 `git show <REV>:<path>` 解析、`git diff` 计数、或 JSON 深比较产生；异常一律转 FAIL。
- **但以下三条是「只验字符串存在 / 换对象」的弱检查**（见 §6 变异证据）：
  - **C08、C09、C10 完全不读冻结文本**：只把 `git diff` 的真实结果与 `check.py` 里硬编码的
    `TESTS3` / `PLATFORM3` 比较。把 `G0-2.assert[5]` 的 (a2)(a3)(a4) 整段回退到 rev3 也不变红。
  - **C07 只做子串存在性**：只要求 6 条完整路径出现在 assert[5] 中，不校验 pathspec 写法、
    不校验「恰好 6 项」的声明语义。
  - **C18 的「保持 STOP」检查跨对象拼接**：`calib = CP-CR4E.commands + calibration.procedure`，
    只要 CP 段有「保持 STOP」就 PASS，**无法发现 calibration.procedure 自己写的是立即 SIGCONT**。
**Result: PASS（体系本身可执行、无假表）；附带 3 条弱检查，列为非阻断（§10-2）**

### Check 4.5：`checks/raw/` 是检查产出而非手写表

**Command run:**
```
cd /private/tmp/r83-rev4/main
git check-ignore -v --no-index $D/checks/raw/C01.log
git ls-files --error-unmatch $D/checks/raw/C01.log
cat $D/checks/raw/C01.log
```
**Output observed:**
```
.gitignore:8:raw/	…/checks/raw/C01.log
（TRACKED）
EXPECT: criteria.json parses as JSON (exit 0)
OBSERVED: json.loads(criteria.json) succeeded
RESULT: C01 PASS
```
`raw/` 与 `*.log` 都被 `.gitignore` 忽略，文件却已在索引中 ⇒ 确系 `git add -f` 提交；
内容为 `EXPECT/OBSERVED/RESULT` 三行，且**我在 `d981c0f3` 上重跑得到逐字节相同的结果**——
最强证据表明它们是程序产出而不是手写表。
**Result: PASS**

---

## 5. CR-4e 目标属性未弱化审计

### Check 5.1：目标属性是否仍是「缺陷 B + 陈旧窗上界 = 一个完整租约 TTL」

**Command run:**
```
cd /private/tmp/r83-rev4/main
for f in criteria.json protocol.md gate0.md adversarial.md freeze.txt; do
  echo -n "$f: "; git show d981c0f3:$D/$f | grep -c "缺陷 B"; done
git show d981c0f3:$D/adversarial.md | sed -n '271,272p'
git show d981c0f3:$D/freeze.txt | sed -n '242,243p'
```
**Output observed:**
```
criteria.json: 7 / protocol.md: 1 / gate0.md: 1 / adversarial.md: 4 / freeze.txt: 2
adversarial.md:271  - **目标属性不变（缺陷 B）**：本地租约失效窗口内平台不得返回陈旧读，
                      陈旧窗上界仍是一个完整租约 TTL。
freeze.txt:242     **目标属性不变（缺陷 B）：本地租约失效窗口内平台不得返回陈旧读，
                      陈旧窗上界仍是一个完整租约 TTL。**
```
属性未被换成更弱或更易满足的命题；CR-4e 仍是 CR-4 的 pass 条件子项。
**Result: PASS**

### Check 5.2：CONSTRUCTION_FAILED → UNVERIFIED 传导链

**Command run:**
```
cd /private/tmp/r83-rev4/main
for f in criteria.json protocol.md adversarial.md freeze.txt; do
  echo "--- $f ---"; git show d981c0f3:$D/$f | grep -n "CONSTRUCTION_FAILED" | head -12; done
```
**Output observed（关键行）:**
```
criteria.json:62   G-CONSTRUCTION：任一项 CONSTRUCTION_FAILED 即阻止进入 Gate 0，并按 round_rules 的
                   construction_failed 条给出 round 结论
criteria.json:531  round = NOT_PROVEN（reason = construction_failed）… 不得用「没跑」作为通过理由
criteria.json:1385 rule_on_failure：任一项 CONSTRUCTION_FAILED ⇒ 不得进入 Gate 0 … reason 双写
                   {construction_failed, not_run}
verdict.statuses.UNVERIFIED：'…(b) construction probe 阶段判 CONSTRUCTION_FAILED。
                   **UNVERIFIED 不是 PASS**：它会阻止 round = PASS…'
round_rules[7]（construction_failed）+ round_rules[8]（not_run）均在
protocol.md:13/221/255/270、adversarial.md:374、freeze.txt:267 同口径
```
「探针失败但目标项仍 PASS」被堵死：所有 CONSTRUCTION_FAILED 路径都落到 NOT_PROVEN，且 Gate 0 被阻断；
C25 的 4 条断言也覆盖这一点。
**Result: PASS**

### Check 5.3：是否新增「不验证平台正确性也能满足」的 pass 条件

**Command run:**
```
cd /private/tmp/r83-rev4/main
python3 -c "…对比 rev3↔rev4 的 cr4e_construction 键集与 formal 断言…"
```
**Output observed:**
```
rev3 cr4e keys: [… 'calibration'(str), 'procedure', 'assertions', 'retry', 'if_unreachable' …]
rev4 cr4e keys: [… 'calibration'(dict), 'retry', 'if_unreachable', … 'formal']
formal.assertions[0..4] 要求：CP-CR4E=CONSTRUCTED；触发条件 Q0==0 且 Qn≥request_bytes；
  (a)t_kill<t_cont (b)t_kill−t_inc≤60ms (c)采样 p95≤60ms⇒写入→击杀≤120ms<250ms (d)SIGSTOP 期间不可能写响应；
  P_inc≥2 且 P_kill==P_inc；重启后 CR-4a..d 全部成立
```
新增的只有「标定 / 正式腿」的**拆分**与 `formal` 块，formal 断言全部是可观测的平台正确性条件
（在途未完成、pass 计数不变量、重启后 a–d），没有任何「只要标定成立就算 PASS」的捷径；
`if_unreachable` 的两种情形都导向 NOT_PROVEN。**未新增弱化 pass 条件。**
**Result: PASS**

---

## 6. 变异测试

环境：`/private/tmp/r83-mut/repo`（`git clone --local` 的硬链接克隆，118 MB，基于 `d981c0f3`），
先在克隆上复跑基线 36/36 PASS 且与 `checks/raw/` 逐字节相同（`CLONE-BASELINE-IDENTICAL`）；
每个变异 `git commit` 成新 rev，再用 `REV=<mutant> python3 check.py <ID>` 跑指定 ID。
真实仓库与冻结件 worktree 未被修改。

| # | 注入内容 | 期望红 ID（任务书） | 实际红 ID | 退出码 |
|---|---|---|---|---|
| M1 | `G0-2.assert[5]` 逐字回退到 rev3（单条 pathspec + 9 项集合 + `132-150`） | C07 / C08 / C09 / C10 | **C07** | C07=1；C08/C09/C10=0 |
| M1b | 保留 6 条完整路径，但追加「`-- prototypes/v1/src` 恰好等于 9 项」 | （未指定） | **无** | C07=0 |
| M2 | `assert[5]` 的 `125–149` 改回 `132-150` | C11 | **C11** | 1 |
| M3 | `calibration.procedure[3]` 加回 `kill -9` | C18 / C19 | **C18** | C18=1；C19=0 |
| M4 | 把 5xx/unknown 项加回 `void_conditions` | C17 | **C17** | 1 |
| M5 | `G0-2.assert[0]` 的 `event=`/`command=` 改回 `detail.command` | C13 | **C13** | 1 |
| M6 | 删除 `N-5` 的 `status` | C24 | **C24** | 1 |
| M7 | `AM-12.fail_if[3]` 改回析取（去掉 fallback 例外） | C16 | **C16** | 1 |
| M8 | `non_inferiority_h1` 门槛 `1.10→1.15` | C05 / C06 | **C05** | C05=1；C06=0 |
| M9 | 仅从 `freeze_revision` 删除 `construction_probe_started` | （C04 从宽评估） | **无** | C04=0 |
| M9b | 同时从 `freeze_revision` 与 `criteria.freeze` 删除该键 | （同上） | **C04** | 1 |
| M10 | 在 `checks.sh` 末尾硬编码 `printf "CHECK C01 PASS"` | （C31 牙齿） | **C31** | 1 |
| M11 | 把 `C08` 改成无条件 `return True` | （自检上限） | — | C08=0（检查器被改自身无法自证，属固有限制） |

关键输出摘录：

```
M1  C07: rc=1  OBSERVED: observed=[6 条 src 路径…]  RESULT: C07 FAIL
    C08: rc=0  OBSERVED: observed=[3 条 tests 路径…] RESULT: C08 PASS
    C09: rc=0  RESULT: C09 PASS      C10: rc=0  RESULT: C10 PASS
M1b C07: rc=0  OBSERVED: … missing_in_text=[]   RESULT: C07 PASS
M2  C11: rc=1  bad=['text missing 125–149', 'text still says 132-150']  RESULT: C11 FAIL
M3  C18: rc=1  bad=['calibration mentions kill -9']  RESULT: C18 FAIL
    C19: rc=0  RESULT: C19 PASS
M4  C17: rc=1  bad=['void len=11', 'void item mentions outcome_unknown', '…502', '…503', '…audit_unavailable']
M5  C13: rc=1  bad=['G0-2.assert[0..2]', 'G0-2.assert[0] lacks the event filter']
M6  C24: rc=1  bad=['N-5 status=None']
M7  C16: rc=1  bad=['fail_if[3] lacks the fallback exception']
M8  C05: rc=1  changed=['performance.gates.non_inferiority_h1.rule']   C06: rc=0
M9  C04: rc=0  OBSERVED: freeze.txt 4/4; freeze 4/4; freeze_revision 3+ keys …  RESULT: C04 PASS
M9b C04: rc=1  bad: freeze.construction_probe_started=None             RESULT: C04 FAIL
M10 C31: rc=1  bad=['checks.sh hardcodes CHECK C01 PASS']              RESULT: C31 FAIL
```

**结论**：
- 8 组「必须变红」的变异里，**C11 / C17 / C13 / C24 / C16 / C05 的靶点全部命中**，C18 命中。
- **M1 只让 C07 变红，C08/C09/C10 全绿** —— 与任务书期望的「C07/C08/C09/C10」不一致。原因是这三条
  检查**不读冻结文本**（见 4.4），只校验候选 diff。**M1b 进一步证明**：即使把 rev3 那条「单条
  pathspec = 9 项」的错误断言原样加回去，只要 6 条完整路径仍出现在文本里，C07 依旧 PASS。
- **M3 只让 C18 变红，C19 全绿** —— 与任务书期望的「C18/C19」不一致；C19 只比较
  `CP-CR4E.success_criteria` 与 `calibration.success_criteria`，不读 procedure。
- **M8 只让 C05 变红，C06 全绿** —— C06 只管样本量，不管门槛，属预期行为。
- **M9 证明 C04 的从宽是真的**：单独删掉 `freeze_revision.construction_probe_started` 仍 PASS；
  **M9b 证明缺口是局部的**：同时删掉 `criteria.freeze` 的同名键就会红。因此「未来 revision 只缺
  `freeze_revision` 一个键」确实可以 PASS（详见 §10-3）。

---

## 7. 门槛 / 样本量 SAME 全表

**Command run:**
```
cd /private/tmp/r83-rev4/main
python3 - <<'PY'   # 逐路径比较 39c7fbca 与 d981c0f3 的 performance / verdict / numeric_authority
…（对 gates.*、retention.*、arms、sample_sizes、8 个 scenarios、round_rules、statuses.UNVERIFIED 逐项比对）
PY
```
**Output observed（逐项，非汇总）:**

| 项 | rev3 | rev4 | 判定 |
|---|---|---|---|
| `gates.non_inferiority_latency.rule` | `trimmed_mean(F)/trimmed_mean(C) ≤ 1.10 且 CI 上界 ≤ 1.20` | 同 | **SAME** |
| `gates.non_inferiority_latency.applies_to` / `.per_round` / `.pass_function` | — | — | **SAME** |
| `gates.non_inferiority_h1.rule` | `≤ 1.10 且 CI ≤ 1.25` | 同 | **SAME** |
| `gates.non_inferiority_h1.applies_to` / `.pass_function` | — | — | **SAME** |
| `gates.concurrency_x1.rule` | `p95 ≤1.10 / CI ≤1.35 ; qps ≥0.90 / CI 下界 ≥0.80 ; c1/c4/c16 只报告` | 同 | **SAME** |
| `gates.concurrency_x1.level` / `.note` / `.pass_function` | — | — | **SAME** |
| `gates.soak.rule` | — | — | **SAME** |
| `gates.soak.pass_function` | — | — | **SAME** |
| `gates.soak.driver` / `pacing_rule` | — | — | **SAME** |
| `gates.write_w1.rule` | `≤1.10 / CI ≤1.30 ; 总耗时 ≤1.15` | 同 | **SAME** |
| `gates.write_w1.note` / `.pass_function` | — | — | **SAME** |
| `retention.require` | `retained ≥ 0.90，且 F ≤ C + 0.10 × (A − C)` | 同 | **SAME** |
| `retention.absolute_caps_rule` | — | — | **SAME** |
| `retention.uninterpretable_values` | — | — | **SAME** |
| `performance.arms` | — | — | **SAME** |
| `sample_sizes.F1_timed_per_leg` | 125 | 125 | **SAME** |
| `sample_sizes.L1_timed_per_leg` | 125 | 125 | **SAME** |
| `sample_sizes.B1_timed_per_leg` | 20 | 20 | **SAME** |
| `sample_sizes.H1_timed_per_leg` | 20 | 20 | **SAME** |
| `sample_sizes.W1_timed_per_leg` | 20 | 20 | **SAME** |
| `sample_sizes.X1_requests_per_level` | 50 | 50 | **SAME** |
| `sample_sizes.SOAK_requests_per_leg` | 500 | 500 | **SAME** |
| `sample_sizes.SOAK_warmup_per_leg` | 100 | 100 | **SAME** |
| `sample_sizes.note` | 只允许上调；本表是唯一权威 | 同 | **SAME** |
| `scenarios[F1.select-1/json-pipeline].timed_samples_per_leg` | 125 | 125 | **SAME** |
| `scenarios[F1.select-1/protobuf-pipeline].timed_samples_per_leg` | 125 | 125 | **SAME** |
| `scenarios[L1.list-20/json-pipeline].timed_samples_per_leg` | 125 | 125 | **SAME** |
| `scenarios[B1.batch-20/json-pipeline].timed_samples_per_leg` | 20 | 20 | **SAME** |
| `scenarios[H1.content-20mb/json-cursor].timed_samples_per_leg` | 20 | 20 | **SAME** |
| `scenarios[W1.insert/json-pipeline].timed_samples_per_leg` | 20 | 20 | **SAME** |
| `scenarios[X1.concurrency].requests_per_level` | 50 | 50 | **SAME** |
| `scenarios[SOAK.c8].requests_per_leg / warmup_requests_per_client` | 500 / 100 | 500 / 100 | **SAME** |
| `verdict.round_rules[0..8]`（9 条） | — | — | **SAME ×9** |
| `verdict.statuses.UNVERIFIED` | — | — | **SAME** |

`performance` + `verdict` 的**全部**变化路径只有 5 处，且全是 R4-B6 的修复：
```
ADDED    performance.fail_conditions
VALUE    performance.verdict_rules.retest_rule（只加了 void_conditions[1] 的索引指向）
ADDED    performance.void_condition_index_note
LEN      performance.void_conditions  11 → 10
VALUE    performance.void_procedure（补一句「fail_conditions 命中不进入本流程」）
```
**没有任何 CHANGED 是放宽**（唯一长度变化是删掉 5xx void 项，属收紧）。
**全表结论：27 个被点名项 + 9 条 round_rules + statuses.UNVERIFIED 全部 SAME，0 个放宽。**

**KG-6 授权措辞核对：**
```
cd /private/tmp/r83-rev4/main
python3 -c "…打印 known_gaps[KG-6].consequence…"
→ '…**只有用户明确授权**才能把 CR-4e 移入 known-gap；当前未授权，因此不得以 KG 形式移除。'
```
**Result: SAME / 未放宽 / KG-6 未改**

---

## 8. 可复现性

### Check 8.1：`output-rev4.txt` 的 REV 与最终 HEAD

**Command run:**
```
head -1 $D/checks/output-rev4.txt ; git rev-parse d981c0f3
git diff --stat d981c0f3^..d981c0f3
```
**Output observed:**
```
REV=3af9c2094d6a1fd7795b46da71376c6da915639d
d981c0f370019d097a7095a1e4979c95237c28ca
 checks/output-rev4.txt      | 2 +-
 checks/raw/C02.log          | 2 +-
 2 files changed, 2 insertions(+), 2 deletions(-)
```
最终提交 `d981c0f3` 只改了两个证据文件（把 `REV=` 行从 487c0a5f 刷成 3af9c209，以及把 C02 的
`adversarial.md` 观测值刷成 441 行 / 35558 B 的新哈希）。**判据正文（五个内容文件）在 3af9c209 与
d981c0f3 之间零变化**，所以两者的检查产出必然相同。

### Check 8.2：在 `d981c0f3` 上重跑并与已提交 raw 比对

见 §4.1 / §4.2：`diff -r` 无输出、聚合 sha256 相同（`8e2e1362…`）。
**Result: PASS**（`REV=` 行是转录表头而不是 `raw/` 的一部分，不影响逐字节比对）

---

## 9. 未闭合项与非阻断发现

### 9-1（**阻断级新发现，同类 fail-open**）`void_conditions[2]` 的审计链分类仍与四处口径冲突

`void_conditions[2]` = 「审计链不连续（head != tail、缺号、重复）」⇒ 按 `void_procedure` 可作废重跑；
而 `retest_rule` / `gates.soak.pass_function` / `protocol.md:177` / `SC-28` / `revision_4.numeric_authority.soak.fail_on`
全部写明「审计链断裂 ⇒ **FAIL**，不是 void，不得补跑洗掉」。SC-28 自己的措辞还刻意把「审计链断裂」从
`fail_conditions` 的枚举里漏掉。
- **同类性**：这与 rev3 被判阻断的 B-9（5xx 同时是 void 与 FAIL）是**完全相同的缺陷类**，只是对象从
  5xx 换成了审计链。
- **为什么仍列为阻断级**：审计链是本轮全部证据链的载体；允许「审计链断了一腿 → 作废重跑」等于给
  证据缺失提供洗白路径，而 `retest_rule` 正是为堵住它而写的。
- **为什么 rev4 没修**：R4-B6 的声明范围只写「5xx/unknown/502/503/audit_unavailable」，登记表里也只改了这一项。
- **建议**：`void_conditions[2]` 改为「审计链不连续 ⇒ FAIL（不是 void）」，或在 `requirements` 里明确
  「这里的不连续指 windows 开始前的历史链检查，运行中出现不连续一律 FAIL」并给出可机械判定的区分。

### 9-2（非阻断）C08 / C09 / C10 不读冻结文本；C07 只验子串

见 §4.4 与 M1/M1b。冻结文本的 (a2)(a3)(a4) 与 C07 的「恰好 6 项」声明**没有机械守护**。
当前文本是正确的（我逐条手工核实），所以**不影响本轮放行**；但下一轮若改动这三段，检查会全绿。
**建议**：C08/C09/C10 至少把 `criteria.G0-2.assert[5]` 中对应子句的路径集合解析出来比对；
C07 增加「pathspec 字样 + 恰好 6 项」的字符串断言。

### 9-3（非阻断）C04 对 `freeze_revision.construction_probe_started` 从宽

M9 证明：单独删除 `freeze_revision.construction_probe_started` 仍 PASS（`freeze.txt` 与 `criteria.freeze`
仍守着）；M9b 证明同时删除 `criteria.freeze` 的同名键会红。**口子存在但局部**：未来 revision 若只缺
`freeze_revision` 一个键，零测量腿声明仍会被 `freeze.txt` + `criteria.freeze` 两处兜住。
**建议**：rev4 已经补齐该键，不必再为 rev3 兼容保留从宽分支；可在下一轮改为四键全检。

### 9-4（非阻断）C32 的摘要检查是自指的

C32 优先读 `$OUT/CHECK-SUMMARY`；该文件由 `checks.sh` 在**循环结束后**才写，因此首次运行总是回退到
已提交的 `raw/CHECK-SUMMARY`。我在 rev3 上**第二次**跑进同一个 OUT 时实测 C32 变红
（`CHECK C32 FAIL (rc=1)`，因为读到上一轮的 `fail=1`），换干净 OUT 后恢复 PASS。总退出码由实际 rc 汇总，
**不影响判决**，但 C32 不能作为「36 条都跑了」的独立证据。
**建议**：让 `checks.sh` 在循环前写一个 `registered=` 行，C32 只校验 registered 与实际 emitted。

### 9-5（非阻断）C19 不能发现标定 procedure 与 success_criteria 的冲突

C19 只断言 `CP-CR4E.success_criteria == calibration.success_criteria`（实测为 True），不读
`calibration.procedure`。这正是 R4-B3/B4 漏网的原因。

### 9-6（记录）任务书的 `+2583/−297` 已过时

实际为 `+2589/−297`；差额 6 行来自 `3af9c209`（CR-4e 目标属性文本）。五个内容文件哈希与声明一致，
**不是冻结件问题**。

### 9-7（记录）`frozen_at_utc` 早于最后一个提交 5 秒

`frozen_at_utc=2026-11-08T10:25:44Z`（= 18:25:44 +0800），而 `3af9c209` 提交于 18:25:46、`d981c0f3`
提交于 18:25:49。冻结时间戳早于承载它的提交，属「先写文件后提交」的正常顺序，**不影响判定**；
但严格说，「frozen_at」是文本完稿时间而不是入库时间。

---

## 10. 执行者偏离评估

| # | 偏离 | 裁决 |
|---|---|---|
| a | 冻结件落盘在 `docs/r83-rev4` 而非 `main`（`main` 仍为 `39c7fbca`） | **可接受，需协调者显式确认**。`freeze.txt` 无「必须提交在 main」的明文；但任何按 `main:目录` 取判据的流程会读到 rev3。放行时必须用 `d981c0f3` 作为 REV。 |
| b | 任务书声称 `+2583/−297`，实际 `+2589/−297` | **可接受**。差额 6 行来自最后一次文本提交；五个内容文件哈希全部与声明一致。 |
| c | `checks/raw/` 被 `.gitignore` 的 `raw/` 与 `*.log` 忽略后 `git add -f` 提交 | **可接受**。`git check-ignore --no-index` 证实 `.gitignore:8:raw/`；文件已 tracked；重跑逐字节相同，证明是程序产出。 |
| d | `output-rev4.txt` 记录 `REV=3af9c209` 而非最终 `d981c0f3` | **可接受**。`d981c0f3` 只改证据文件；我在 `d981c0f3` 上重跑与已提交 `raw/` 逐字节一致。 |
| e | C04 对 rev3 从宽（缺 `construction_probe_started` 仍 PASS） | **可接受但留口子**：见 §9-3，M9/M9b 已量化。rev4 自身不依赖该从宽。 |
| f | C08/C09/C10「换对象」、C07 只验子串 | **不可接受但非阻断**：见 §9-2。当前冻结文本正确，故不阻断放行；但检查体系对 G0-2 文本的保护不完整，必须在下一轮补。 |
| g | 8 组指定变异中 M1/M3/M8 的红集小于任务书期望 | **记录**：M1 是真实缺口（C08/C09/C10 不读文本）；M3 的 C19 与 M8 的 C06 属「任务书期望过宽」——C19 设计上不读 procedure，C06 设计上只查样本量。 |

---

## 11. 阻断清单（最终）

| # | 阻断 | 证据 | 影响 | 需要怎么改 |
|---|---|---|---|---|
| **1** | **R4-B3 / R4-B4 未闭环**：`cr4e_construction.calibration.procedure[3]` 仍是「首增量 → 立即 SIGCONT」，与 `CP-CR4E.commands[4]` / `protocol.md §12.4` / `adversarial.md §3` / `freeze.txt R83-B4` / `KG-6.fact` 的「保持 STOP 到汇总行 → SIGCONT」冲突；`procedure[5]` 的 `errors≥1`/`elapsed_us≥200000` 在该序列下不可达 | `criteria.json` → `correctness.crash_recovery.items[CR-4].cr4e_construction.calibration.procedure[3]` 与 `[5]`；对照 `correctness.construction_probe.items[CP-CR4E].commands[4]`、`protocol.md:236-238`、`freeze.txt:242-247` | 按该段字面执行 ⇒ `CP-CR4E = CONSTRUCTION_FAILED` ⇒ `round = NOT_PROVEN(not_run)`（与 rev3 阻断 3/4 同类）；执行者按不同段落会得到互斥结论 | 把 `calibration.procedure[3]` 改为「首增量 → 记录 Q0/Qn/t_inc/P_inc → **保持 STOP，不 SIGCONT** → 等 `pass>P_prev`、`errors≥1`、`revoked=0`、`elapsed_us≥200000` 的新汇总行 → `SIGCONT`」，并删除「收集被杀/被冻结前最后一条汇总行」里的「被杀」措辞；或整段删除 `calibration.procedure` / `success_criteria`，只保留指针「标定程序见 CP-CR4E」。修完后 C18/C19 需能检测 procedure 与 CP 段的一致性。 |
| **2** | **新发现（同类 fail-open）**：`void_conditions[2]`（审计链不连续 ⇒ void）与 `retest_rule` / `gates.soak.pass_function` / `protocol.md:177` / `SC-28` / `numeric_authority.soak.fail_on`（审计链断裂 ⇒ FAIL，不得补跑洗掉）冲突 | `performance.void_conditions[2]`；`performance.verdict_rules.retest_rule`；`gates.soak.pass_function`；`SC-28.ruling`；`revision_4.numeric_authority.soak` | 一条审计链断裂的腿可被作废重跑，正是 `retest_rule` 明令禁止的洗白路径；证据链完整性是本轮核心 | 把 `void_conditions[2]` 改为 FAIL 项（或明确限定为「窗口开始前的历史链检查」并给出可机械判定的区分），并把审计链不连续补进 `fail_conditions`。 |

> 第 1 条足以判 FAIL；第 2 条是同一缺陷类的残留，建议与第 1 条一并修复后重新冻结。

---

## 12. 未验证 / 限制

1. 本轮**不评测候选性能**，未构建 Rust/Go，未运行任何测量腿。
2. `read_signed_private` 的等价性通过逐行阅读 dev.py 比对，**未在真实 run-dir 上执行该读取流程**。
3. `G0-2` 的 12 项 allowlist 与 hunk 计数通过 `git diff` 实测；但这些断言在**真实 Gate 0 执行时**的输出
   （`gate0/raw/g0-2-diff.txt`、`gate0-results.json`）尚不存在，属后续阶段。
4. 变异测试使用 JSON 重排后的 mutant（值语义不变，格式变化），各靶点检查均基于解析后的值，
   不影响结论；未对 `criteria.json` 的**格式**做保真度要求。
5. C36 的负向对照只覆盖 18 个指定 ID；C14/C21 的红是实测附加事实，不在 C36 的保证范围内。
6. 未验证 `checks/check.py` 在除 macOS/BSD 工具链之外的环境（如 GNU coreutils、不同 `git` 版本）的行为。

---

## 13. 回传摘要

- 报告路径：`docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/verification-revision4.md`
- 结论：**FAIL**
- 阻断：
  1. R4-B3 / R4-B4 未闭环（`calibration.procedure[3]` 立即 SIGCONT vs 其余五处「保持 STOP」）
  2. 新发现同类 fail-open：`void_conditions[2]` 审计链 vs `retest_rule`/`SC-28` 的 FAIL 口径
- 变异测试实际红集：
  - M1 → C07（C08/C09/C10 绿，与期望不符）
  - M1b → 无（C07 绿）
  - M2 → C11
  - M3 → C18（C19 绿）
  - M4 → C17
  - M5 → C13
  - M6 → C24
  - M7 → C16
  - M8 → C05（C06 绿）
  - M9 → 无（C04 绿，从宽成立）
  - M9b → C04
  - M10 → C31
- 门槛 CHANGED 清单：**空**（27 个点名项 + 9 条 round_rules + `statuses.UNVERIFIED` 全部 SAME；
  `performance`/`verdict` 全部变化只有 5 处 R4-B6 修复，无放宽）
- rev3 负向对照实际红集（20 项，与声称一致）：
  `C03 C07 C11 C13 C14 C15 C16 C17 C18 C19 C20 C21 C22 C23 C24 C27 C28 C29 C30 C31`
