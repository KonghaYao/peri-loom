# R83 revision 3 判据文档 —— 独立复验报告

- 验证对象：`main` @ `39c7fbca`（docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/）
- 候选：`fix/r82-local-lease-revocation` @ `e5607b14`（父 `5f811433`，12 文件）
- 验证时间：2026-11-06
- 只读声明见文末

---

## 1. 判决

**FAIL** —— 冻结机械完整性（A 组）全部成立，但 10 项阻断中有 **3 项按冻结字面仍不可执行/自相矛盾**（B-3 G0-2 文件清单、B-5 CR-4e 构造、B-9 SOAK 5xx 分类），另 **2 项需修**（B-7 argv 来源路径、B-4 段级 fallback 与 fail_if 冲突）；且执行者提交的 `revision3-checks.txt` 中**至少 1 组检查的自身输出已否证其 PASS 结论（§2 2a-exec 打印 `1`）**、1 组是纯硬编码汇总表（§18）。

---

## 2. A 组：冻结完整性（5 项）

### Check A1：5 个文件的 sha256 / 行数 / 字节数（三方比对）

**Command run:**
```
cd /Users/kk/code/peri-loom && D=docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
for f in criteria.json protocol.md gate0.md adversarial.md freeze.txt; do
  printf "%-22s " "$f"; git show 39c7fbca:$D/$f | shasum -a 256 | cut -d" " -f1 | tr -d '\n'
  printf "  lines="; git show 39c7fbca:$D/$f | wc -l | tr -d ' \n'
  printf "  bytes="; git cat-file -s 39c7fbca:$D/$f; done
```
**Output observed:**
```
criteria.json          c5da0cbf1e2ca158bd83f42164e27fb509e65a9882147c72282199c056af1db8  lines=1814  bytes=170309
protocol.md            de43028464f9e14c70dd61394a4d0aae39148e03b24e6dbb90869f9d2a1631bb  lines=275  bytes=18449
gate0.md               714f1b3f88cbbf89bd757676b426b121788b5be6ee54eefdf428e2c2ad797fcd  lines=277  bytes=18313
adversarial.md         6c6eedca8d8f2a4bce34d6aa7761295c259a2f2ead9db3cfcb0a88f39f2076d2  lines=416  bytes=32618
freeze.txt             eead80bf6a5c630df5a1b086af9f8d68ecd7df47cf2ab522cb06b41a43bbe7db  lines=572  bytes=44044
```
三方差值完全一致：现算值 == 执行者自报 == `freeze.txt:19-23` 头部记录（criteria/protocol/gate0/adversarial 四行）。
**Result: PASS**

### Check A2：revision 2 的 freeze.txt sha256 与三处 supersedes 记录

**Command run:**
```
git show 11a61a4a:$D/freeze.txt | shasum -a 256
python3 -c "...print(freeze_revision.supersedes_freeze_sha256, revision_3.supersedes_freeze_sha256, freeze.supersedes_freeze_sha256)"
```
**Output observed:**
```
f78c96b73586656bab1c16cade368c0c348a9fd58a33a50222aef4585c31e319  -
freeze_revision.supersedes_freeze_sha256      = f78c96b7…
revision_3.supersedes_freeze_sha256           = f78c96b7…
freeze.supersedes_freeze_sha256               = f78c96b7…
freeze.txt:14 supersedes_freeze_sha256=f78c96b7…   freeze.txt:56 正文亦为 f78c96b7…
freeze.txt:16 supersedes_commit=11a61a4af25de7ae1eba9e31b7f367ff8a4cecd8 ✓
```
**Result: PASS**（附带事实：`22c58bb1` 与 `10d2e30e` 的 freeze.txt 哈希不同（`d4f1b61f…` / `4705d355…`），说明 rev2 冻结件在 rev2 窗口内被改过两次；本次 supersedes 指向 rev2 的最终态 `11a61a4a`，逻辑自洽。）

### Check A3：revision=3 与四条零/假声明

**Command run:**
```
grep -n "measurement_legs_at_freeze\|performance_legs_started\|gate0_started\|construction_probe_started\|^revision=" freeze.txt
python3 -c "print(freeze_revision, revision_3, freeze)"
```
**Output observed:**
```
freeze.txt:13 revision=3
freeze.txt:27 measurement_legs_at_freeze=0
freeze.txt:28 performance_legs_started=false
freeze.txt:29 gate0_started=false
freeze.txt:30 construction_probe_started=false
criteria.freeze_revision: measurement_legs_at_freeze=0, performance_legs_started=false, gate0_started=false
criteria.freeze:          frozen_before_measurement=true, measurement_legs_at_freeze=0, 三个 false
```
`construction_probe_started` 只在 freeze.txt 里出现（criteria 的 `freeze` 块无该键 —— 仅覆盖不足，不是写错值）。
**Result: PASS**

### Check A4：三个提交、无 amend、主 worktree 状态

**Command run:**
```
git log --oneline 11a61a4a..39c7fbca
for c in 3c0eb1da a17c7e30 39c7fbca; do git cat-file -p $c | head -5; done
git status --porcelain ; git rev-parse HEAD
```
**Output observed:**
```
39c7fbca docs(perf)：落盘 R83 revision 3 的 19 组机械检查记录（34 PASS / 0 FAIL）
a17c7e30 docs(perf)：R83 revision 3 自查修正两处措辞并重算 criteria sha256
3c0eb1da docs(perf)：R83 判据修订到 revision 3（10 项阻断 + 13 项非阻断，零测量腿）

3c0eb1da parent 11a61a4af25d…   a17c7e30 parent 3c0eb1da7625…   39c7fbca parent a17c7e3028f0…
（父链严格线性，author/committer 时间单调递增 1794129923 → 1794130007 → 1794130050，无 amend 痕迹）

?? docs/performance-review/2026-11-06-p0-recovery-verification/
?? docs/performance-review/2026-11-08-r82-local-lease-revocation/
e5607b143ec2101628c7972a680a6362c9869965   (fix/r82-local-lease-revocation)
```
**Result: PASS**

### Check A5：未 push / 未打 tag

**Command run:**
```
git log --oneline origin/main..main | head -3 ; git rev-list --count origin/main..main
git tag --points-at 39c7fbca ; git branch -r --contains 39c7fbca
```
**Output observed:**
```
39c7fbca …（共 67 个提交在 origin/main 之后）
count=67
（tags at 39c7fbca 为空；branch -r --contains 为空）
```
**Result: PASS**

---

## 3. B 组：10 个阻断项逐项

### B-1 AM-5 `two_readings` —— **PASS（含一处措辞瑕疵）**

**Command run:**
```
python3 -c "…print(AM-5.expiry_marker_note.two_readings)"
grep -rn "两者都必须\|两条都要出现\|必须同时出现" criteria.json protocol.md gate0.md adversarial.md freeze.txt
```
**Output observed（关键引文）：**
- `criteria.json:1261`：「判定式固定为 `count(NATIVE_LEASE_EXPIRED) ≥ 1 AND count(event=lease_revalidation outcome=revoked) = 0`」；(i)「**必须出现 ≥1 次**」；(ii)「**必须出现 0 次**」；「`adversarial/AM-5/markers.json` 记录 `{native_lease_expired:[行号...], lease_revalidation_revoked:[行号...]}` 两个数组；数组长度即判定输入」。
- `adversarial.md:100-107`：「判定式是 **`count(NATIVE_LEASE_EXPIRED) ≥ 1` 且 `count(outcome=revoked) = 0`**：前者必须出现，后者必须不出现；两者不是同一份证据里的并列项，也不互为前提。」
- 旧合取表述「两者都必须出现 / 两条都要出现」仅剩 `criteria.json:314`（B-1 的**修订说明**，否定语境）。

**判断依据**：判据正文只保留互斥判定式，落点（markers.json 两个数组 + 文件名）唯一且明确。
**需修（非阻断）**：同一字段开头写「两个标记…是**互斥关系**、不是合取」，而同段末尾又写「**不得**写成「(ii) 一旦出现就说明 (i) 没发生」」。两句在语义上互斥自相矛盾（若真互斥，则 (ii) 出现必然蕴含 (i) 未发生）。`adversarial.md` 的对应段落没有这个毛病。建议改为「不得要求两者同时出现；两者互不为前提」，并删掉「互斥关系」这一措辞。
**D-b 裁决**：改写后**语义正确**（禁止的是「两条都要出现」），但「写成合取」这一说法与它自己的 `A ≥ 1 AND B == 0` 字面冲突，属措辞层面的可读性缺陷，不改判 FAIL。

### B-2 G0-1 38/39 —— **PASS**

**Command run:**
```
grep -rn "ceil\|向上取整" criteria.json protocol.md gate0.md adversarial.md freeze.txt
python3 -c "W,I,t=30000,1000,100; n_lo=W//(I+t); n_hi=1+(W//(0.8*I)); print(n_lo,n_hi,int(0.8*n_lo))"
```
**Output observed:**
```
27 38 21
criteria.json:993  n_hi_theory = "1 + floor(W / (0.8 × I))——…+1 是 t0 时刻的立即 pass"
criteria.json:995  substituted: "W=30000、I=1000、tick=100 ⇒ n_lo_theory=27、n_hi_theory=38 ⇒ [floor(0.8×27)=21, 38]"
gate0.md:52-57    n_hi_theory = 1 + floor(W/(0.8×I)) = 38 ⇒ 断言区间 [floor(0.8×27)=21, 38]
freeze.txt:54-55  n_lo=floor(W/(I+tick))、n_hi=1+floor(W/(0.8I))，代入 ⇒ [21, 38]
ceil( 命中：criteria.json:315（B-2 修订说明）、freeze.txt:55/528（删除说明 + 自查行），无操作位置
```
`[21,38]` 只此一种写法，无任何 `ceil(...)` 或 `+1` 变体（`1 + floor(...)` 是公式自身定义）。我的独立复算 n_lo_theory=27、n_hi_theory=38、区间下界 21，与文档一致。
**Result: PASS**

### B-3 G0-2 文件清单 —— **FAIL**

**Command run:**
```
git diff --name-only 5f811433 e5607b14                      # → 12 项
git diff --name-only 5f811433 e5607b14 -- prototypes/v1/src # → 6 项
git diff -U0 5f811433 e5607b14 -- prototypes/v1/src/authority_rpc/provider.rs
git diff --stat 5f811433 e5607b14 -- prototypes/v1/src/ownership/provider.rs prototypes/v1/src/ownership/context.rs prototypes/v1/src/session
```
**Output observed:**
```
12 项实际 diff：dev.py, gateway_fenced_write_evidence_test.go, test_dev_sql_observer.py,
authority_rpc/provider.rs, ownership.rs, ownership/runtime.rs, ownership/runtime_tests.rs,
ownership/tests/session_validation_adversarial.rs, worker_rpc/server.rs,
tests/lease_revalidation.rs, tests/p4_runtime_helpers/remote.rs, tests/statement_worker.rs
→ 与 allowlist 的 src(4) + src_tests(5) + platform(3) = 12 项**逐条相等** ✓

-- prototypes/v1/src 只有 6 项（不含 prototypes/v1/tests/ 的 3 项）
diff -U0 provider.rs：`+` 行 27 条、`-` 行 1 条
  @@ -4 +4,3 @@      ← import 改写：`+` 3 条（use crate::ownership::types::{ / 成员行 / }）
  @@ -122,0 +125,25 @@ ← database_state：`+` 24 条（125–149）
must_be_empty 三处：0 项变更 ✓
```
**判定依据（两处不可执行，与"永 FAIL"同类）**：
1. `criteria.json:1016` / `gate0.md:101` 的 **(a)** 写的是 `git diff --name-only 5f811433 e5607b14 -- prototypes/v1/src` 的输出集合**必须恰好等于** 9 项集合（其中 3 项在 `prototypes/v1/tests/` 下）。前者的 pathspec 限定了 `prototypes/v1/src`，永远只能返回 6 项 ⇒ **该断言无论候选如何都不可能成立**。
2. 同条 **(b)**（`criteria.json:1016`、`gate0.md:107-108`）要求「每一条 `+` 行都落在新增的 `fn database_state`（`provider.rs:132-150`）内，唯一的 `-` 行是 import 行的改写」。实测 27 条 `+` 行里有 **3 条是 import 改写**，不在 `database_state` 内；且引用的行号区间 **132–150** 也不正确：`database_state` 的签名在 **132**、函数体闭合在 **149**，`150` 是 `impl RemoteAuthorityProvider` 的收尾 `}`；`+` 行实际分布在 **125–149**（125 空行、126–131 doc 注释、132–149 函数）。
3. 执行者的 §9 检查把这条偷偷改成了 `git diff --name-only 5f811433 e5607b14`（**不带 pathspec**）+ 自定义前缀规则，于是拿到 MATCH；它证明的是意图，**不是冻结文本**。冻结文本仍然不可执行。
**需要怎么改**：(a) 把 pathspec 改为 `git diff --name-only 5f811433 e5607b14`（全仓）或拆成 `-- prototypes/v1/src` 与 `-- prototypes/v1/tests` 两条分别比对；(b) 改为「除 import 改写产生的 3 条 `+` 行外，其余 `+` 行都落在 `database_state` 内」，行号区间改为 `125–149`（或 `132–149` 且显式豁免 125–131 的注释块）。

### B-4 AM-12 二进制可比性 —— **PASS（主路径成立）＋ fail_if 与 fallback 冲突（需修）**

**Command run:**
```
grep -rn "go build" criteria.json protocol.md gate0.md adversarial.md freeze.txt
git diff --name-only e7242ea0 e5607b14 -- 'prototypes/v1/platform/**/*.go' 'prototypes/v1/controller/**/*.go' | grep -v _test.go
git diff --stat e7242ea0 e5607b14 -- prototypes/v1/platform/web/
grep -rn "go:embed" prototypes/v1/platform ; grep -rln 'import "C"' prototypes/v1/platform
```
**Output observed:**
```
4 处真正的 go build 全部含 `-trimpath -buildvcs=false`（criteria:350/515/1310、protocol:29、adversarial:153）
非测试 Go 源码 diff：空
web/（admin.go 的 //go:embed web/*）diff：空
cgo：prototypes/v1/platform/broker_clock_darwin.go 有 import "C"（CGO_ENABLED=1 必要）
go version -m 无 vcs.* 行的前置断言：存在（criteria.json:1310 / adversarial.md:154）
```
**判断依据**：
- `-trimpath -buildvcs=false` 对本仓库**足够**：编译进平台二进制的输入（非测试 `.go` + `web/*` 嵌入资源）在 base 与候选之间逐字节相同，工具链同为 go1.27.3；两个工作树路径差异由 `-trimpath` 消除，VCS 元数据由 `-buildvcs=false` 消除。
- 残余反例机制（不能先验排除，故 fallback 有必要）：`broker_clock_darwin.go` 走 cgo，C 侧对象由宿主编译器生成，若 clang 把构建工作目录或 SDK 绝对路径写进 `__DWARF`，两棵树仍可能不等。这一项只能由**首次真实构建**判定，属测量期事实。
- **需修（表述矛盾）**：`adversarial.md:160-163`（以及 `criteria.json:1315`）说「全部差异落在 `__TEXT,__go_buildinfo` ⇒ **改判等价断言**」，但同一节的 FAIL 条件 `adversarial.md:164-166` 与 `criteria.json` 的 `AM-12.fail_if[3]` 又写「base 与候选的平台二进制 sha256 不等」即 **FAIL**；`pass_function` 也要求「四条断言全部成立（断言 4 = 逐字节相同）」。按字面执行时 fallback 永远用不上。应把 fail_if 改为「sha256 不等且未按 `fallback_if_still_unequal` 判定等价」。fallback 本身**没有**把「不等」直接判等价（要求差异全部落在 `__go_buildinfo` + `__TEXT,__text` 相同 + 非测试 Go 源码 diff 为空），这一点符合要求。

### B-5 CR-4e `delay` 公式与构造 —— **FAIL**

**Command run:**
```
grep -c 'delay(pass) =\|delay(p) =\|Q̂ ≤\|Q̂ <=\|+ 450 ms\|kill_window' criteria.json      # → 1
grep -rn "delay(p)\|Q̂\|Q ≤ 200" criteria.json protocol.md adversarial.md freeze.txt
python3 -c "print(cr4e_construction / CP-CR4E)"
```
**Output observed（逐条核对命中是否真在否定语境）：**
```
criteria.json:318  B-5 修订说明「整块删除 delay(pass)/Q̂/[T_N+delay+250, T_N+delay+450]」      否定 ✓
criteria.json:479  revision_3.changes「删除 delay(pass) 与 Q̂」                              否定 ✓
criteria.json:558  cr4e.removed 列表                                                        否定 ✓
criteria.json:991  G0-1 interval_math 的 permille=800+sample%201（jitter 区间事实，非击杀窗口） 事实 ✓
criteria.json:1434 why_this_route：解释 revision 2 为何不可计算（含 `delay(pass) = I × …`）     否定 ✓
criteria.json:1460 cr4e.removed 字符串                                                      否定 ✓
criteria.json:1562 why_revision_1_was_wrong                                                 否定 ✓
criteria.json:1762 SC-26 ruling「全部删除」                                                  否定 ✓
protocol.md:241   「**不得**使用 delay(pass)、Q̂…」                                           禁止 ✓
adversarial.md:302「不得回退到 delay(pass)/Q̂ 的时间预测」                                       禁止 ✓
freeze.txt:70/173/174/303/467/468/534                                                       否定 ✓
```
`cr4e_construction` 本体已是纯 Recv-Q 观测，`budget_arithmetic_kept_only_as_sanity` 明确「不再用于计算击杀时刻」——**delay/Q̂ 作为击杀窗口依据已删除，这点成立**。

**但 B-5 的替代构造自相矛盾且按字面不可执行（阻断）**：

| 位置 | 原文 | 冲突 |
|---|---|---|
| `criteria.json:952` CP-CR4E.commands 第 4 步 | 「首次出现 `Qn > Q0` 即记一次命中…**随后 `kill -CONT <authority_pid>`**…收集…最后一条 `NATIVE_LEASE_REVALIDATE` 汇总行」 | 命中后立刻 CONT |
| `criteria.json:957` CP-CR4E.success_criteria[0] | 「连续 3/3 命中「先出现 Recv-Q 增量、**再恢复 authority**」」 | 与上一行一致 |
| `criteria.json:958` CP-CR4E.success_criteria[1] | 「每次命中期间的最后一条汇总行满足 **`errors ≥ 1`**、`revoked = 0`、**`elapsed_us ≥ 200000`**」 | 与上一行**冲突** |
| `criteria.json:1450` cr4e_construction.assertions[0] | 「CP-CR4E 标定 3/3 命中（每次都是「先出现 Recv-Q 增量、**再 SIGKILL**」，且**被杀前**最后一条汇总行满足 errors≥1…）」 | 与 952/957 **直接冲突** |
| `criteria.json:1444` procedure 第 4 步 | 「首次 `Qn > Q0` 时立即 `kill -9 <worker_pid>`」 | 与 952/957 冲突 |
| `criteria.json:1446` procedure 第 6 步 | 「**有 pass N 的汇总行**、没有 pass N+1 的汇总行」 | 与 1444 冲突 |
| `protocol.md:273` | 「连续 3/3 命中「…Recv-Q 出现增量、**再 SIGCONT**」；每次命中期间最后一条汇总行 `errors≥1`、…`elapsed_us ≥ 200000`」 | 同 958 |
| `freeze.txt:172-176` | 「首次出现增量即说明 worker 已发出 get_database_state…此刻 kill -9 worker」+「标定期望 elapsed_us ≥ 200000」 | 同 1444/1449 |

**为什么阻断（机制，非阅读推断）**：`src/ownership/runtime.rs:449-458` 只有在 `provider.database_state(...)` **返回 Err** 时才 `errors += 1`；`elapsed_us` 是整趟 pass 的耗时。authority 被 SIGSTOP 期间内核仍 ACK 并缓存请求（这正是不变量的前提），所以**在首次 Recv-Q 增量出现后立刻 SIGCONT，authority 会立即读并回复，调用在 250 ms call budget 内成功返回 ⇒ `errors = 0`、`ok = 1`、`elapsed ≈ 30 ms`**。要拿到 `errors ≥ 1` 且 `elapsed_us ≥ 200000`，authority 必须**继续冻结到 250 ms call budget 超时**（甚至更久），而不是「随后立刻 CONT」。两种序列互斥，判据同时要求它们。
同理，`1444` 的「首次增量立即 kill -9」会让在途 pass 当场死亡，**不可能打印它自己的汇总行**；`1446` 要求的「有 pass N 的汇总行」只可能由 STOP 之前完成的那趟 pass 提供，而那一趟 `errors = 0`，与 `1450` 的「被杀前最后一条汇总行 errors≥1」冲突。唯一自洽的读法是「首次增量后**不**恢复，等该 pass 超时并打印汇总（errors=1）后，再在下一次 increment 上击杀」——判据没有这样写。
**需要怎么改**：把标定与正式腿的时间线写成一条无歧义的序列，例如：`SIGSTOP → 轮询至首次 Qn>Q0 → 保持 STOP 直到该 pass 汇总行出现（errors≥1、elapsed≥200ms）→ SIGCONT → 下一轮重复`；正式腿则在**第二个** Q 增量（或退出 STOP 前的最后一次增量）上 `kill -9`，并把 `cr4e_construction.assertions[0]` 的「再 SIGKILL」统一为与 CP-CR4E 相同的动作。

### B-6 CP-CR2 `databases[]` —— **PASS**

**Command run:**
```
python3 -c "print(CP-CR2)"
git show e5607b14:prototypes/v1/src/ownership/runtime.rs | sed -n '178,192p;265,305p;750,775p'
git grep -n "fn acquire\|acquire(" e5607b14 -- prototypes/v1/src/ownership/runtime.rs
```
**Output observed:**
```
CP-CR2.success_criteria[1]: 阶段 A「`get_worker_state` 返回 200，且 `databases` **恰好为空数组**（…见 src/ownership/runtime.rs:184 与 :271-300）」
CP-CR2.success_criteria[4]: 阶段 B「`databases` 出现目标库条目且 `epoch == revoke 前的 epoch + 1`；读返回 200」
CP-CR2.commands[2]: 「**SIGSTOP authority 进程**（不是 platform）：…dev.py 只 start authority / platform / worker-a / worker-b 四个进程」
runtime.rs:184  let contexts = Arc::new(Mutex::new(BTreeMap::new()));     ← 全新进程的 registry 为空
runtime.rs:271-300 report_with_memory 从 contexts 生成 databases → 空
runtime.rs:762 contexts.entry(identifier.clone()) …                     ← acquire 路径
acquire 仅在 runtime.rs:207（open_store 内）被调用 ⇒ 启动时不预取
```
**判断依据**：阶段 A 的空数组在替代 worker 上真实可达（全新 registry + 懒 acquire）；阶段 B 的 `epoch+1` 与 SIGSTOP 对象均为 authority，锚点与代码相符。
**Result: PASS**

### B-7 CP-CR2 argv / token / env —— **PARTIAL（需修）**

**Command run:**
```
python3 -c "print(cp_cr2.env)"
git grep -n "launcher-startup-attempt" e5607b14 -- prototypes/v1/platform/dev.py
git show e5607b14:prototypes/v1/platform/dev.py | sed -n '597,602p;546,560p;1194,1209p;2135,2145p;3047,3062p;3286,3303p'
git show e5607b14:prototypes/v1/src/service_cli.rs | sed -n '265,350p'
```
**Output observed：**
```
base  env 7 项  = PATH/HOME/TMPDIR/LANG/TZ + PERI_CAPACITY_TRACE + PERI_NATIVE_GATE_TRACE
forwarded 11 项 = dev.py:1019-1022 名单逐项相同（含 PERI_MAINTENANCE_* 前缀）
explicit 9 项   = dev.py:3294-3301 逐项相同（含 PERI_KMS_ENDPOINT = "http://" + broker_listen、
                  writer_admission、worker_max_request_bytes、sql_max_duration_ms、
                  wal_replay_bytes 仅在 >0 时）                         ✔ 与 launcher 完全一致
argv            = dev.py:3302 self.start(identity, [rust, "owned-worker", "http://"+authority, cache, identity, address], …) 6 元 ✔
control token   = CP-CR2.commands[4]「用 **control token** 调 POST /control」+ server.rs:454 校验 control_token ✔
launcher-startup-attempt.json 写入点 = dev.py:2142 atomic_private_json(..., signed_owned_identity(...))
signed_owned_identity  = {"payload": json.dumps(identity…), "mac": hmac…}      ← 文件是**信封**
read_signed_private    = 校验 set(signed)=={"payload","mac"}、用 configuration["key_file"] 验 MAC、再 json.loads(payload)
key_file               = <run-dir>/keys/owned-proof.key（dev.py:802/2947）
recorded_argv(attempt) = attempt["commands"][name]  —— 这里的 attempt 是**已解信封的 payload**
```
**判断依据**：env 与 token 全部正确；argv 的**语义来源**（dev.py:3056 `commands[name] = list(command)` → :2142 落盘）正确。
**问题（需修）**：判据写的路径是 `<run-dir>/launcher-startup-attempt.json#commands["worker-a"]`（`criteria.json:533/908/1621`），但该文件的顶层键是 `{"payload","mac"}`，`commands` 在 **`payload` 解码之后**，且必须用 `<run-dir>/keys/owned-proof.key` 验 MAC 才能读到（`read_signed_private`）。按字面直接 `json.load(...)["commands"]` 会 `KeyError`。这不难绕过（读 dev.py 就知道），但这是上一轮 B-7 同一个「argv 来源写错」的位置，rev3 仍写成不可直接寻址的形式。
**需要怎么改**：在 CP-CR2 第 2 步补一句：「该文件是 `{payload, mac}` 信封；用 `<run-dir>/keys/owned-proof.key` 验 MAC 后 `json.loads(payload)["commands"]["worker-a"]`（等价 dev.py:1194-1209 的 `read_signed_private`）」。

### B-8 H1 统计量 —— **PASS**

**Command run:**
```
python3 -c "…print each scenario.timed_samples_per_leg; print(statistics)"
```
**Output observed：**
```
H1.content-20mb json-cursor  timed_samples_per_leg = 20   （rev2 为 5，只升不降）
statistics.primary_statistic: 「…**仅当某个（场景, 臂, 轮）的**合并 timed 样本数 < 20 时，该格改用 median…本轮所有门禁场景都不触发回落（F1/L1 = 2×125=250、B1/W1 = 2×20=40、H1 = 2×20=40、X1 = 50/级、SOAK = 500/腿）」
gates.non_inferiority_h1.rule: 1.10 / CI 1.25（与 rev2 相同）
```
**判断依据**：回落规则限定在「(场景,臂,轮) 合并样本 < 20」这一格，且逐场景枚举证明本轮不触发。
**Result: PASS**

### B-9 SOAK 429 —— **FAIL（残留 5xx 分类矛盾）**

**Command run:**
```
python3 -c "print(gates.soak, verdict_rules.retest_rule, performance.void_conditions, numeric_authority.soak)"
grep -rn "5xx" criteria.json protocol.md gate0.md adversarial.md freeze.txt
```
**Output observed：**
```
gates.soak.rule          : 「…**429 或任何配额拒绝…不属于判据**：命中即该腿 void…」                 ✔
gates.soak.pass_function : 「**429/配额拒绝 ⇒ 该腿 void 并重跑，不判 FAIL**；出现 5xx / outcome_unknown /
                            审计链断裂 / session_moved ⇒ FAIL」                                     ✔
verdict_rules.retest_rule: 「补跑**只**用于 void 条件（429 / 配额拒绝 / …）。5xx / outcome_unknown /
                            审计链断裂是 **FAIL，不是 void**，不得靠补跑洗掉」                        ✔
numeric_authority.soak   : void_on=[429, 配额拒绝]；fail_on=[5xx, outcome_unknown, 审计链不连续, session_moved] ✔
performance.void_conditions[0] (criteria.json:878):
    「任一腿出现 outcome_unknown / HTTP 502 / 503 / audit_unavailable（本场景不应出现时）」      ✘ 把 5xx 列成 void
performance.void_conditions[2]:
    「出现 429 或任何配额拒绝（含 pipeline 内 quota_exceeded）」                                  ✔
```
**判断依据**：「429 = void」这一半在 rule / pass_function / retest_rule / void_conditions[2] 四处一致；但任务要求的另一半「5xx / `outcome_unknown` 才是 FAIL」被 `void_conditions[0]` **反向推翻**——`void_conditions` 正是四处的其中之一。同一事件（5xx）在冻结件里同时被定义为 void 与 FAIL，执行者可以据 `void_conditions[0]` 把一条 5xx 腿作废重跑，正是 `retest_rule` 明令禁止的「靠补跑洗掉」。
**为什么阻断**：这是判定语义的分叉（不是文字瑕疵），且提供了 fail-open 路径。
**需要怎么改**：把 `void_conditions[0]` 改为「出现 5xx / outcome_unknown / audit_unavailable ⇒ **FAIL（不是 void，不得重跑洗掉）**，见 `gates.*.pass_function` 与 `verdict_rules.retest_rule`」。

### B-10 CR-4e 失败分类 —— **PASS**

**Command run:**
```
grep -rn "CONSTRUCTION_FAILED\|correctness_unverified" criteria.json protocol.md adversarial.md freeze.txt
```
**Output observed（四处口径）：**
```
criteria.json:1456  cr4e_construction.if_unreachable:「(1) **标定不成立**（…`elapsed_us < 200000`、或 `errors` 恒 0、…）
                    ⇒ 这是 CP-CR4E 的 CONSTRUCTION_FAILED，round 按 construction_failed 判 NOT_PROVEN；
                    (2) **标定成立但击杀没打中**（3 次尝试后…）⇒ CR-4e 记 UNVERIFIED（reason = correctness_unverified ⇒ round = NOT_PROVEN）」
criteria.json:555-556 numeric_authority.cr4e.failure_classes:
                    calibration_failed → {CP-CR4E, CONSTRUCTION_FAILED, NOT_PROVEN, [construction_failed, not_run]}
                    kill_missed        → {CR-4e,  UNVERIFIED,          NOT_PROVEN, [correctness_unverified]}
protocol.md:242-246 「**情形 1** 标定不成立…⇒ CONSTRUCTION_FAILED ⇒ round = NOT_PROVEN，reason 双写 {construction_failed, not_run}；
                    **情形 2** 标定成立但 3 次击杀都未命中 ⇒ CR-4e = UNVERIFIED ⇒ round = NOT_PROVEN（correctness_unverified）」
adversarial.md:294-302 「① 标定不成立…⇒ CP-CR4E 的 CONSTRUCTION_FAILED ⇒ round = NOT_PROVEN，reason 双写 {construction_failed, not_run}；
                    ② 标定成立但 3 次击杀都没打中…⇒ CR-4e = UNVERIFIED（correctness_unverified ⇒ round = NOT_PROVEN）」
freeze.txt:106-109 同两情形、同 reason
```
**判断依据**：四种失败被压成两种、两个情形**分开写**（未合并成一句），status/reason 逐字对应。严格说四处是「语义逐字一致、句式不同」，判据自称的「逐字一致」略夸大，但不影响可执行性。
**Result: PASS**

---

## 4. C 组：不得放松

| 项 | 结论 | 证据 |
|---|---|---|
| CR-4e 的 pass 条件子项完整保留 | **PASS** | `CR-4.assertions[4]`「CR-4e 是 CR-4 的 **pass 条件子项**，不是 known-gap」；`cr4e_construction.assertions[0..3]`、`retry`、`if_unreachable` 全在 pass 条件内；`G-CRASH` 含 CR-4e；`known_gaps` 无 CR-4e 项 |
| KG-6 仍写「只有用户明确授权才能降级；当前未授权」 | **PASS** | `known_gaps[KG-6].consequence`：「**只有用户明确授权**才能把 CR-4e 移入 known-gap；**当前未授权**，因此不得以 KG 形式移除。」 |
| `scope.what_is_not_reduced` 明确列出未排除项 | **PASS** | 4 条：AM-1/2/5/9/12 + Gate 0 八项、CR-1/1r/2/3/4（含 CR-4e）、AM-11 与 DEFECT-A-PRIME 属协调者授权（非范围缩减）、CR-4e 未被排除 |
| 门槛值 1.10/1.20/1.25/1.30/1.35/0.90/0.80 与 rev2 一致 | **PASS** | 程序化 diff rev2↔rev3：`non_inferiority_latency` / `concurrency_x1` / `write_w1` 的 rule 完全 SAME；`non_inferiority_h1` 仅样本量说明变化（1.10 / 1.25 不变）；`retention` 字典全等；`arms` 全等；8 个场景双方各 8 个 |
| 样本量只升不降 | **PASS** | rev2→rev3 唯一变化 H1 5 → 20；X1 50/级在 rev2 已是 50（rev1→rev2 就改过，且 rev2 的 `scenario_sample_size_note` 已记录） |
| `reason=expired` 只在否定语境 | **PASS** | 全部命中落在「不得要求 / 本 base 不存在 / 0 命中 / 不得当成必须出现」；`gate0.md:40-41`「**本 base 不存在 `reason=expired`**——本地到期只由 `NATIVE_LEASE_EXPIRED` 行标识」 |
| N-1…N-13 是否已修 | **PASS（落点存在）／记录不完整（需修）** | 13 条全部有 `change` + `landing`，我逐条核对落点均已在文件里落地（N-1 `byte_count_source`、N-2 `provider.rs:163`、N-4 `SC-27`、N-7 `X1.gated_level`、N-10 `worker_baseline_crosscheck_only.build/commit/absence_check`、N-11 `G0-4.assert[3]`、N-12 `AM-12.how` 等）。**但 13 条都缺 `issue`（缺陷原文）与 `status`（已修 / 按规格优先保留）字段**，独立验证者无法在不回看上一份报告的前提下判断「修得对不对」，也无法判断「哪一条被有意保留」。任务要求的「若按规格优先保留原状必须有说明」因此不可核。 |

---

## 5. D 组：七项偏离的裁决

| # | 内容 | 裁决 | 理由 |
|---|---|---|---|
| a | `main` 被两个 worktree 检出；`/private/tmp/r82/base-main` 索引相对新 HEAD 呈 7 项差异 | **可接受，需加防护** | 实测 `git -C /private/tmp/r82/base-main status --porcelain` = 7 项（`M CLAUDE.md`、`M` 四份判据、`D revision3-checks.txt`），而 `git rev-parse HEAD` = `39c7fbca`；`/private/tmp/r83-rev3/main` 干净。**这不是测量正确性风险**，因为判据要求所有二进制来自 `git archive <commit> \| tar -x` 干净导出树（`criteria.json:350/515/1310`、`protocol.md:29`、`AM-12.how`），而实测 base↔候选的非测试 Go 源码与 `web/*` 嵌入资源 diff 均为空。**但**：① 谁若 `cd` 进该 worktree 直接 `go build`，会编到旧内容；② `identity.binaries.worker_candidate.build` 只写 `cargo build …`（`criteria.json:355`），未要求干净导出树。建议：给 worker 候选也加上「干净导出树」措辞，并在每条腿的 leg.txt 里记录 `git archive <commit> \| shasum -a 256` 指纹（`AM-12.how` 已有此做法，推广即可）。 |
| b | AM-5 / CR-4e 两处「规格文本与规格自带检查矛盾」的最小改写 | **AM-5 可接受（措辞再修）；CR-4e 需修** | AM-5：见 B-1，改写后**语义正确**（禁止的是「两者都要出现」），只是「写成合取」与自身 `A≥1 AND B==0` 字面冲突，建议换词。CR-4e：改写目标「不是打开存储时的那条租约校验命令——`ValidateLease` 只由 `open_store` 发起」**事实错误**：`git grep` 显示客户端 `ValidateLease` 还有 `runtime.rs:716`（`fresh_deadline`，被 810/822/899 调用，属 acquire/renew 路径）、`encryption/broker.rs:134`（key broker）、`import_cli.rs:69`。而且这与 G0-2 断言 3 自己的前提（「validate_lease 有第二个调用点：open_store」⇒ 另一路在 acquire/renew）互相矛盾。**结论句仍成立**（复核 pass 只发 `get_database_state`，`runtime.rs:449`），但论据要改成「pass 只调 `provider.database_state`；`ValidateLease` 只在 `open_store` 与 acquire/renew 的 `fresh_deadline`、以及 key broker/CLI 出现，pass 从不发它」。 |
| c | SC-27 与 SC-26 编号冲突，采用 SC-26 | **可接受** | `SC-25`=G0-1 区间、`SC-26`=CR-4e 击杀时刻、`SC-27`=AM-1 协议，三者内容互不相同、无冲突。引用一致性核对：B-2→SC-25、B-5→SC-26、B-10→SC-26、B-9→SC-28、N-4→SC-27、`adversarial.md:59/136`→SC-27、`adversarial.md:252`→SC-30，全部指向正确条目。 |
| d | `consistency-checks.md` 检查器两处缺陷（`tests/` 前缀、`sort` locale）修正后得 MATCH | **可接受，未掩盖真实差异** | 我独立跑 `git diff --name-only 5f811433 e5607b14` 得到 12 项，与 allowlist 的 4+5+3 逐条相等；`tests/lease_revalidation.rs` 等三项真实路径确为 `prototypes/v1/tests/…`（spec 的统一前缀写法会拼出不存在的 `src/tests/…`）；`LC_ALL=C` 只是消除 BSD sort 的`.`/`_` 排序差异。集合内容未被改动。**注意**：这个「修正」恰好说明冻结文本 (a) 的 pathspec 写错了（见 B-3）——检查器绕过了真问题，而不是解决它。 |
| e | `git grep 'delay(p)\|Q̂'` 非空 | **可接受（逐条核对通过），但执行者的「计数=0」检查结论不可信** | 我逐条核对了 12 处命中：全部在 `removed` / `why_this_route` / `why_revision_1_was_wrong` / `不得使用` / `废止` / `SC-26 ruling` 等否定语境；`cr4e_construction` 本体不含任何 delay 可执行式。**没有**可被判读者误当规则使用的残留。**但**执行者 §2 的「2a-exec」命令用自己的正则实测命中 **1**（`criteria.json:1434` 的 `delay(pass) = I × (800 + sample % 201)/1000`），却在同一行判 PASS（见 H 组）。 |
| f | 三处一致性同步（CR-2.construction 的 SIGSTOP 对象、`protocol.md §2.1` 四进程、criteria 的 `freeze_revision` 与末尾 `freeze` 块） | **可接受，未引入新矛盾** | ① `CR-2.construction` 路径 1 已写「先 **SIGSTOP authority 进程**」并给出理由（authority 是唯一 grant 执行者）；② `CP-CR2.commands[2]` 与 `protocol.md §13` 表都写 dev.py 只起 authority/platform/worker-a/worker-b 四进程，与 `dev.py:3214/3227/3302` 一致；③ `freeze_revision` 与 `freeze` 两块的 revision=3、supersedes、四个零/假声明全部一致（见我 A2/A3）。 |
| g | 三个 construction probe 只有 `on_failure` / `if_unreachable`，且该补充核验未入库；传导逻辑 | **可接受（传导逻辑在判据里已定义）** | 判据可自证：`CP-CR2.on_failure`→「CR-2 记 UNVERIFIED…round 按 construction_failed 判 NOT_PROVEN」；`CP-CR3.commands 第 6 步`→「两臂都失败 ⇒ CP-CR3 CONSTRUCTION_FAILED、CR-3 = UNVERIFIED；候选臂失败而对照臂成功 ⇒ CP-CR3 CONSTRUCTED、**CR-3 = FAIL**」；`CP-CR4E.on_failure`→CONSTRUCTION_FAILED；`construction_probe.rule_on_failure`→「任一项 CONSTRUCTION_FAILED ⇒ 不得进入 Gate 0」；`verdict.statuses.UNVERIFIED`→「来源包括其对应 probe 项 CONSTRUCTION_FAILED（CP-CR2→CR-2、CP-CR3→CR-3、CP-CR4E→CR-4e）。UNVERIFIED 阻止 correctness = PASS」；`round_rules[8]`→NOT_PROVEN(construction_failed + not_run)。因此「探针失败但目标项仍 PASS」的漏洞在文本上被堵住。**未入库的补充核验不影响这条传导**（判据自身成立），但作为可审计材料确实缺失，建议追加入库。 |

---

## 6. H 组：抽查执行者的 `revision3-checks.txt`（34 VERDICT / 34 PASS / 0 FAIL）

**Command run:**
```
grep -c "^VERDICT" revision3-checks.txt ; grep -c "^VERDICT: PASS" … ; grep -c "^VERDICT: FAIL" …
sed -n '71,150p;151,300p;345,360p;415,430p;544,572p;643,765p;865,946p;975,997p' revision3-checks.txt
```
**Output observed：** `34 / 34 / 0` —— 计数与自述一致。逐组抽查结论：

| 组 | 声称 | 实际强度 | 结论 |
|---|---|---|---|
| §1 G0-1 区间唯一 | PASS | 有机械复算 `python3 … print(27 38 21)` ✔；但 `g freeze.txt \| grep -c 'ceil(W\|n_hi=.*39'` **打印 1** 仍判 PASS（命中来自 `freeze.txt:528` 的自查自指行） | 部分成立（性质成立，检查本身自指） |
| §2 CR-4e 无 delay | PASS | **2a-exec 的 `grep -c 'delay(pass) =\|…'` 打印 `1`，紧接着判 PASS「无可执行 delay/Q̂/450ms 判定式」** —— 检查自己的判据是「必须是 0」 | **检查结论与自身输出矛盾**（虽然性质本身成立：唯一命中在 `why_this_route` 的解释文字里） |
| §4 AM-5 互斥 | PASS | 只做三条子串存在性（`必须出现 ≥1` / `count(...) = 0` / `都必须出现` 不存在）；**不会**发现「互斥关系」这一自相矛盾的措辞 | 弱检查，性质成立 |
| §5 SOAK 429 | PASS | 检查 `soak.rule` / `pass_function` / `retest_rule` / `void_conditions[2]` 四处 = void ✔；**未检查 `void_conditions[0]` 的 5xx 分类** | **漏检**（见 B-9） |
| §9 G0-2 diff allowlist | PASS | 用 `git diff --name-only 5f811433 e5607b14`（**不带 pathspec**）+ 自定义前缀拼接，diff 得 MATCH ✔；只覆盖 (a)(c)，**没有 (b)** | **证明的是意图，不是冻结文本**（见 B-3） |
| §12 失败分类四处一致 | PASS | 字符串匹配；`print('OK' if A and B and C or D else 'CHECK')` 有 `and`/`or` 优先级问题（等价于 `(A and B and C) or D`） | 弱检查，性质成立 |
| §15 CP-CR2 argv/token | PASS | 只打印 `argv_source` 字符串 == 目标字符串；**没有验证该 JSON 路径可寻址**（实际是 `{payload,mac}` 信封） | **检查通过但性质未证明**（见 B-7） |
| §17 冻结自查 | PASS | 现算 5 个 sha256/lines/bytes 并与 freeze 记录比对 ✔；`supersedes` 与 `git show 11a61a4a` 现算一致 ✔ | 真实检查 |
| §18 逐条阻断闭环 | PASS | **纯硬编码表**（`B-1 … PASS` 逐行手写，`18-summary: pass=22 fail=0` 也是静态文本），没有任何命令或断言 | **不是检查**；却把 B-3、B-5、B-7、B-9 全部标成 PASS |
| §19 CP-CR3 两臂 | PASS | 三条子串存在性（`对照臂` / `FAIL` / `既有缺口`）；底层判据内容我另行核对为真 | 弱检查，性质成立 |

**总结**：34 个 PASS 里有 **1 个与自身输出直接矛盾（§2）**、**1 个不是检查（§18）**、**3 个是「性质存在但路径/口径未被验证」的弱字符串检查（§9、§15、§17 的允许项）**、**2 个漏检真问题（§5 的 5xx、§4 的措辞）**。因此「34 PASS / 0 FAIL」不能作为「10 项阻断已闭环」的证据。

---

## 7. 阻断清单

| # | 问题 | 证据位置 | 为什么阻断 | 需要怎么改 |
|---|---|---|---|---|
| 1 | **G0-2 断言 6(a) 的 pathspec 与要求的集合不匹配**：`git diff --name-only … -- prototypes/v1/src` 只能返回 6 项，却被要求「恰好等于」含 3 个 `prototypes/v1/tests/` 文件的 9 项集合 | `criteria.json:1016`、`gate0.md:101` | 无论候选如何，G0-2 必 FAIL → 进不了 Gate 0 → 整轮不可测（与上一轮 B-3 同类的「永 FAIL」） | 去掉 `-- prototypes/v1/src` 或拆成 `-- prototypes/v1/src` 与 `-- prototypes/v1/tests` 两条分别比对 |
| 2 | **G0-2 断言 6(b) 的 `+` 行落点与行号区间都不对**：27 条 `+` 行中 3 条是 import 改写；`database_state` 实为 `125–149`（签名 132、闭合 149），判据写 `132-150` | `criteria.json:1016`、`gate0.md:107-108` | 同上，字面执行必 FAIL | 显式豁免 import 的 3 条 `+` 行，行号改为 `125–149`（或 `132–149`） |
| 3 | **CR-4e 标定序列自相矛盾**：命中的动作在 `criteria.json:952/957`、`protocol.md:273` 是 **SIGCONT**，在 `criteria.json:1444/1450`、`freeze.txt:172-176`、`adversarial` 的构造里是 **SIGKILL** | `criteria.json:952,957,958,1444,1450`；`protocol.md:273`；`freeze.txt:172-176` | CP-CR4E 的「3/3 命中」到底是 CONT 还是 KILL 无法确定；执行者按任一读法都会与另一处冲突 | 统一为一个动作，并删掉另一处 |
| 4 | **CR-4e 的成功判据在其自身程序下不可达**：`errors ≥ 1` + `elapsed_us ≥ 200000` 要求冻结超过 250 ms call budget，而程序是「首次增量后立刻 CONT」 | `criteria.json:952 vs 958` | 按字面执行 → CP-CR4E 恒 CONSTRUCTION_FAILED → round = NOT_PROVEN(not_run)，性能永远开跑不了 | 改成「保持 STOP 直到该 pass 汇总行出现（errors≥1、elapsed≥200ms），再 CONT」，或去掉 `errors ≥ 1` 这一子项并给出替代证据 |
| 5 | **CR-4e 正式腿的「有 pass N 的汇总行」与被杀时机冲突**：在首个增量上 `kill -9` 会让该 pass 来不及打印任何汇总行 | `criteria.json:1444 vs 1446/1450` | 「击杀在调用内」与「无 pass N+1、有 pass N」无法同时成立，击杀不可证明 | 明确 N 的定义（最后一个完成的 pass），并改为在**第二次**增量上击杀 |
| 6 | **SOAK 的 5xx 分类分叉**：`void_conditions[0]` 把 `outcome_unknown/502/503/audit_unavailable` 列为 void，而 `gates.soak.pass_function` 与 `retest_rule` 明写「5xx/outcome_unknown 是 FAIL，不得靠补跑洗掉」 | `criteria.json:878` vs `838`、`875` | 提供 fail-open 路径：一条 5xx 腿可以按 void 重跑，正是 `retest_rule` 禁止的行为 | 把 `void_conditions[0]` 改为 FAIL 项，或删掉并指向 `retest_rule` |
| 7 | **CP-CR2 的 argv 来源路径不可直接寻址**：文件是 `{payload, mac}` 信封，`commands` 在 `payload` 里，需 `<run-dir>/keys/owned-proof.key` 验 MAC | `criteria.json:533/908/1621` vs `dev.py:597-602/1194-1209/2142` | CP-CR2 第 2 步按字面 `json["commands"]` 会 `KeyError`；这是上一轮 B-7 的同一位置 | 补一句「信封 + 验 MAC + `json.loads(payload)["commands"]`」，并给出 `read_signed_private` 的等价读法 |
| 8 | **AM-12 的 `fail_if` 与段级 fallback 冲突** | `criteria.json:1310/1315` 与 `AM-12.fail_if[3]`；`adversarial.md:160-163` vs `164-166` | 字面执行时 fallback 永远用不到，任何字节差异一律 FAIL（哪怕只差 `__go_buildinfo`） | fail_if 改为「sha256 不等**且**未按 fallback 判等价」 |
| 9 | **CR-4e `what_is_in_flight` 的事实论据错误**：「`ValidateLease` 只由 `open_store` 发起」 | `criteria.json:1436` vs `authority_rpc/provider.rs:163`、`ownership/runtime.rs:716`（`fresh_deadline`）、`encryption/broker.rs:134`、`import_cli.rs:69`；且与 `G0-2.assert[2]` 的「第二个调用点」前提矛盾 | 结论（pass 只发 `get_database_state`）虽成立，但被引用的依据是错的，会误导构造时的观测口径 | 改为「pass 只调 `provider.database_state`；`ValidateLease` 出现在 `open_store`、acquire/renew 的 `fresh_deadline`、key broker 与 CLI，pass 从不发它」 |
| 10 | **N-1…N-13 缺 `issue` 与 `status`**：13 条只有 `change` + `landing` | `criteria.json` 的 `revision_log.revision_3.non_blocking` | 无法独立判断「修得对不对」与「哪条按规格优先保留原状」，任务要求的说明不可核 | 补 `issue`（缺陷原文）与 `status`（已修 / 有意保留 + 理由） |

> 第 1–6 条属「阻断项仍存在」；第 7–8 条属「阻断项表述矛盾但可一行修正」；第 9–10 条属「与代码冲突 / 记录不可核」。按判定规则，只要有任一条即 FAIL。

---

## 8. 未验证项（必须由后续阶段标定，不得当 PASS）

1. **`launcher-startup-attempt.json` 的真实字段形状与 MAC 可读性** —— 我只读了 `dev.py` 的写入/读取代码（`signed_owned_identity`、`read_signed_private`、`recorded_argv`）与键文件路径（`<run-dir>/keys/owned-proof.key`），**未建栈、未产出该文件**。「`payload` 里确有 `commands`」属代码级推断，必须由 **CP-CR2 构造探针**在真实 run-dir 上标定。
2. **Recv-Q 行为**（SIGSTOP 后内核仍 ACK 并把请求体放进接收缓冲、`netstat` 能在 authority 侧 ESTABLISHED 连接上观察到增量）—— 必须由 **CP-CR4E 构造探针**实测。这也决定 B-5 第 4 条改法是否可行。
3. **`-trimpath -buildvcs=false` 下 base 与候选平台二进制是否真逐字节相同** —— 我只能证明「编译输入完全相同」（非测试 Go 源码与 `go:embed web/*` 资源 diff 为空），cgo（`broker_clock_darwin.go`）的 C 侧可复现性必须由**首次真实构建**给出；若不等，才能判断段级 fallback 是否够用。
4. **`get_worker_state` 在替代 worker 上返回 `databases == []`** —— 代码上可达（`runtime.rs:184` 空 registry + 懒 acquire），但必须由 CP-CR2 阶段 A 实测。
5. **CP-CR3 的 base 对照臂**（隔离释放后正常重启）—— CLAUDE.md 已写明该端到端链路尚未跑通，必须由 CP-CR3 实测；本报告不对其可达性表态。
6. **AM-12 后半（Go 单元层）与 CR-1/CR-2/CR-3 的行为断言** —— 全部属测量/对抗阶段，本轮不涉及。

---

## 9. 声明

- 未修改仓库内任何文件：`git status --porcelain` 在验证前后一致（仅两个既有未跟踪目录 `docs/performance-review/2026-11-06-p0-recovery-verification/`、`docs/performance-review/2026-11-08-r82-local-lease-revocation/`），`find . -newermt '-40 minutes' -type f` 在仓库内（排除 `.git`）无输出。
- 未创建 worktree、未 `git worktree add`、未 checkout、未切换主 worktree HEAD（仍是 `e5607b14`）。
- 未建栈、未跑 Gate 0、未跑构造探针、未跑任何测量腿或性能测试。
- 未 push / tag / merge / amend / reset；未做任何 git 写操作（只用 `show`/`diff`/`log`/`cat-file`/`rev-parse`/`status`/`ls-tree`/`grep`/`tag --points-at`/`branch -r --contains`）。
- 未读取 `/private/tmp/peri-r75/`；报告中不含任何 token、`Authorization` 头值或 `connection.json` 内容。
- 所有中间产物只落在 `/tmp/r83v/`；本报告是唯一写入，落点 `.peri/plans/verification-report.md`。
