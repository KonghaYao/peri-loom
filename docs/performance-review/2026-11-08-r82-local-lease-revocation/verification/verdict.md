# R82 判决（协调者落盘）

- **轮次**：R82「本地租约撤销候选在新 main 上的重评：correctness 可达性修正 + 补跑 R80 从未执行的性能三臂」
  （`criteria.json:2-3`）。
- **候选**：分支 `fix/r82-local-lease-revocation` @ `e5607b143ec2101628c7972a680a6362c9869965`，
  父 `5f811433645010a352444c1101f255721a873c5e`，**12 文件 / +1511 / −12**；
  `patch-id` = `5d3d37c9ebe1c80dd79cdd6786f54063703635b5`，与 R80 的 `d8f6e20a` **相同** ⇒ 纯 rebase 重放
  （`criteria.json:7-24`）。本判决复核 `git merge-base --is-ancestor e5607b14 main` = 否 ⇒ **未合入 `main`**。
- **判据**：`main` @ `d3888e88`（本目录五文件，冻结后未改；执行者开跑前核对 5/5 匹配，
  sha256 见 `env.md:9-13`）。
- **阶段一执行**：`40ca45c2`「R82 Gate 0 与对抗矩阵测量结果」——67 文件 / +60,038 / −0，
  全部位于 `verification/` 下（`git show --numstat` 复核）。
- **独立复验**：`62bf2286`「R82 阶段一测量结果的独立复验」——14 文件 / +1,360 / −0，
  全部位于 `verification-recheck/` 下。
- **判决落盘时间**：`2026-11-08T08:04:51Z`。

> 本文件只做判决与归因，不新增测量。所有数字来自上述两个提交内的证据文件；
> 凡不能从已提交证据复算的读数，在 §8 单列。

---

## 1. 总体判决

**R82 = NOT PASS / 不合入。**

一句话理由：候选的**安全侧**在复验范围内没有被破，但冻结判据下的 Gate 0 与对抗矩阵都没有闭合，
性能三臂与 retention **从未开跑**，因此不存在任何可支持合入的正确性或性能证据。

支撑（四条，逐条给锚点）：

1. **Gate 0 未全绿**：执行者记录 8 项中 6 PASS、**G0-3 PARTIAL**、**G0-4 UNVERIFIED**
   （`gate0-results.md:7`）；按 `criteria.json:293` 的冻结词表只有 `PASS|FAIL`，
   这两项都只能落到 FAIL/阻断（本判决统一表述为「不予 PASS」，见 §2.1）。
   按 `gate0.md:271-272` 与 `:282`，Gate 0 未全绿即不得开始性能阶段，
   且「FAIL 项本身来自判据缺陷」时只能回协调者改写并**重新冻结**，不得就地放宽。
2. **对抗矩阵未闭合**：执行者原判 **10 项 PARTIAL + 2 项 UNVERIFIED**
   （PARTIAL：AM-1/2/5/6/9/11/12、CR-1r/CR-3/CR-4；UNVERIFIED：CR-2、CR-4e）。
   即使采信复验者对 AM-2 与 AM-12 前半的 PASS（§3.1、§3.2），仍有 **8 项 PARTIAL + 2 项 UNVERIFIED**；
   按 `criteria.json:304`（任何一条 PARTIAL/FAIL/UNVERIFIED ⇒ correctness 不得为 PASS）与
   `criteria.json:101-108`（round 规则），两种口径下 correctness 都不是 PASS。
3. **性能三臂与 retention 从未开跑**：`report.md:4` 明写「本轮**不执行**性能三臂（A/C/F）、retention」，
   提交内不存在 `legs/`、`verdict.json`、`retention.json` 任何产物。缺陷 B 至今**一条性能数字都没有**。
4. **判据缺陷只能在 R83 修，不得追溯放行 R82**：G0-3 的 `generation` 不可观测、G0-4 的 `renew` sink
   结构性不可达、`classification_matrix` 缺第三种实际文本——这些是**判据**缺陷（§4.1），
   按 `gate0.md:271-272` 应回协调者重写并重新冻结；重写后的判据**不适用于**本轮的测量与判决。
   同理，验证者给出的 FAIL/PARTIAL 不得由协调者单方推翻或降级为报告项
   （`criteria.json:109`「verifier_authority」、`:110`「no_post_hoc_downgrade」）。
   本判决只做「采信哪一侧的事实」与「归因」，不改写任何一项的字面达成状态。

---

## 2. 判定依据表

列定义：
**执行者**＝`verification/` 的结论；**复验者**＝`verification-recheck/` 的结论；
**协调者采信**＝本次落盘采信的事实与状态；**定性**＝候选缺陷 / 判据缺陷 / 覆盖缺口 / 执行者误判 / —
（「—」表示无争议）；**锚点**＝判据文件与行号（行号已逐条打开文件核对）。

### 2.1 Gate 0（`criteria.json:117-294`、`gate0.md`）

| 项 | 执行者 | 复验者 | 协调者采信 | 定性 | 锚点 |
|---|---|---|---|---|---|
| G0-1 周期真实存在 | PASS（33 行 / 间隔 846–1086 ms） | 未独立复跑，抽查无矛盾 | PASS（未复跑，不追认新证据） | — | `criteria.json:168-183`、`gate0.md:74-95` |
| G0-2 复核访问 authority、请求路径零新增 | PASS（33=33、F 臂 `validate_session`=0、A 臂 1.0/请求、diff 三项 0 命中） | 部分复核：断言 6 独立核对成立，其余未复跑 | PASS（同上口径） | — | `criteria.json:184-200`、`gate0.md:96-122` |
| G0-3 撤销动作可见且粒度正确 | PARTIAL（3 次 1 命中；`generation` 不导出；`session_seats` 56.6 s 未归零） | **FAIL（判据缺陷 + 竞态）**：2/2 命中、53.7 ms 采到 `mode=revoked`/`ttl=0`；`generation` 不导出；座位不是泄漏 | **不予 PASS**（按冻结判据的字面未达成；归因为判据缺陷 + 采样竞态，不是候选缺陷） | 判据缺陷（断言 3/4）+ 执行者采样问题 | `criteria.json:201-215`（`:207` 断言 3、`:208` 断言 4）、`gate0.md:123-149`（断言 1 在 `:132`） |
| G0-4 误撤销为 0 | UNVERIFIED（`renew` sink 事件 0 / 结构性不可达） | 判据不可达（任何窗口拿不到 ≥10 次） | **不予 PASS**（判据不可达，非候选缺陷） | 判据缺陷 | `criteria.json:217-230`（断言 3 在 `:223`）、`gate0.md:150-169`（`:161`、`:169`） |
| G0-5 关掉即旧行为 | PASS（trace 0 / gds 0、audit +60/60、appends +40/40、`local=0` 后 1.0/请求） | 未独立复跑 | PASS（同上口径） | — | `criteria.json:232-247`、`gate0.md:173-193` |
| G0-6 复核不写 durable | PASS（两臂 audit +600/+600、appends +400/+400；tail 不变；head==tail） | 抽查一致（重算 C/F 两臂） | PASS | — | `criteria.json:248-261`、`gate0.md:194-210` |
| G0-7 非法 interval 启动前失败 | PASS（49/30001 → range；abc/-1/空 → integer；0/50/30000 成功） | 抽查一致（8 个注入值） | PASS | — | `criteria.json:262-278`、`gate0.md:211-236` |
| G0-8 无计数型指标 | PASS（grep 0、平台 731 键 / worker 241 键命中 0） | 未独立复跑 | PASS（同上口径） | — | `criteria.json:279-291`、`gate0.md:237-254` |

### 2.2 对抗矩阵与崩溃恢复（`criteria.json:296-556`、`adversarial.md`）

| 项 | 执行者 | 复验者 | 协调者采信 | 定性 | 锚点 |
|---|---|---|---|---|---|
| AM-1 authority revoke | PARTIAL（1/3 命中；命中次四元组与审计不变量成立） | PARTIAL（安全不变量全部成立；实际文本是 `worker session closing`、不在冻结表内；`generation` 不可观测） | **PARTIAL**；文本缺口见 §4.1(5) | 判据缺陷（缺第三行）+ 竞态 | `criteria.json:335-353`、`adversarial.md:69-81`、`:309-321` |
| AM-2 epoch 取代 | PARTIAL（判 `visible=1` ≠ 判据 `visible=0`） | **PASS**（判据把主语写反；`visible=1` 才是安全侧） | **PASS**（采信复验，见 §3.1） | 执行者误判（判据缺陷：主语） | `criteria.json:366`、`adversarial.md:86` |
| AM-3 续租竞争 | PASS（`a_renewal_that_the_worker_has_not_seen_does_not_invalidate` ok） | 未独立复跑 | PASS（同上口径） | — | `criteria.json:373-389`、`adversarial.md:89-96` |
| AM-4 续租风暴 | PASS（rust 用例 ok；E2E 409 `session_moved`=0） | 未独立复跑 | PASS（同上口径；E2E 分层已在 `known_gaps.KG-3` 声明） | — | `criteria.json:390-406`、`adversarial.md:97-108` |
| AM-5 authority 不可达 | PARTIAL（deadline 后 502，判据写 503） | PARTIAL：**503 不可达**；执行者未按 `:306` 先记 worker 文本 | **PARTIAL**；503 记 known-gap，不作候选缺陷 | 判据缺陷 + 执行者未记文本 | `criteria.json:407-423`（503 断言在 `:416`）、`:306`、`adversarial.md:109-118` |
| AM-6 authority 重启/四重门 | PARTIAL（clean-restart 锚点通过；直证缺失） | 未独立复跑 | **PARTIAL**（不得记 PASS） | 覆盖缺口（直证缺失） | `criteria.json:425-443`、`adversarial.md:119-134` |
| AM-7 quarantine | PASS（钉住现状用例 ok） | 未独立复跑 | PASS（同上口径） | — | `criteria.json:444-460`、`adversarial.md:135-142` |
| AM-8 kill switch 精确回退 | PASS（trace 0 / gds 0 / mode=writer / 缺陷 B 原样复现） | 未独立复跑 | PASS（同上口径） | — | `criteria.json:461-477`、`adversarial.md:143-149` |
| AM-9 会话回收与资源归零 | PARTIAL（`session_seats=1` 未归零） | PARTIAL（按 `status_rule` 字面 seats≠0），**但无座位泄漏**：seats＝未关闭会话数，5 分钟空闲超时归零 | **PARTIAL**；**驳回「座位泄漏」结论**（§3.3） | 执行者误判 + 判据缺陷（回收窗口写错） | `criteria.json:478-496`（信号表 `:484`、`status_rule` `:490`）、`adversarial.md:150-169` |
| AM-10 平台错误分类 | PASS（Go 单元 4 例 + E2E 四元组） | 抽查一致 | PASS；但分类表缺第三行（§4.1(5)） | 判据缺陷（表不全） | `criteria.json:498-518`、`adversarial.md:170-180` |
| AM-11 mid-cursor 失效 | PARTIAL（第二页 200 + 8,625 行） | PARTIAL（**新 baton `0ee67536…` ⇒ 平台重执行**，交付新鲜行） | **PARTIAL**；**真实缺陷（重复行），与缺陷 B 正交**（§4.2） | 真实缺陷（非候选引入） | `criteria.json:519-536`（唯一读法 `:530`）、`adversarial.md:181-191` |
| AM-12 写路径不变 | PARTIAL（前半称未构造；后半 Go 单元通过） | **PASS（前半）**：t=84.8 ms 构造成功、502 + `not_executed` + 无副作用 | **PASS（前半采信复验；后半 Go 单元）** | 执行者误判 | `criteria.json:538-554`（前半 `:544`）、`adversarial.md:192-209` |
| CR-1 已 ack 写跨 worker 崩溃 | PASS（行 1 份、链 454→464、unclean 正面断言、verify pass） | 未独立复跑 | PASS（同上口径） | — | `criteria.json:563-588`（`:570` unclean、`:571` verify） |
| CR-1r `--recover` 受支持路径 | PARTIAL（SQL disabled ⇒ 无成功读；2 个 backend 对象哈希变化） | 未独立复跑 | **PARTIAL**（不得记 PASS） | 判据缺陷（「一次成功读」与 recovery 模式冲突）+ 待复核项 | `criteria.json:573-582`（assert 在 `:577-580`）、`adversarial.md:227-233` |
| CR-2 撤销后本地状态不得跨重启复活 | UNVERIFIED（未执行） | 未独立复跑 | **UNVERIFIED**（**实质覆盖缺口**，R83 必补） | 覆盖缺口 | `criteria.json:590-603`（`:595`）、`adversarial.md:234-241` |
| CR-3 revoke 后、复核前平台崩溃 | PARTIAL（构造未留 pending open ⇒ 无隔离；recover 后读 200/201） | 未独立复跑 | **PARTIAL**（crash-restart 语义已有 R79 知识，本轮未复做） | 构造/判据不匹配 | `criteria.json:605-623`（`:612` 隔离、`:614` marker）、`adversarial.md:242-256` |
| CR-4 复核 pass 期间 worker 崩溃 | PARTIAL（c/d ✓；a 由 worker-b 接管；b 未构造） | 未独立复跑 | **PARTIAL** | 覆盖缺口 | `criteria.json:625-634`、`adversarial.md:257-273` |
| CR-4e「复核 pass 在途」被杀 | UNVERIFIED（无慢 authority 注入开关） | 未独立复跑 | **UNVERIFIED（判据不可达）** | 判据缺陷 | `criteria.json:635-641`、`adversarial.md:267-270` |
| T1–T4 沿用 | PASS（5 passed / 0 failed / 2 ignored） | 未独立复跑 | PASS（同上口径） | — | `criteria.json:688-691`、`adversarial.md:276-289` |
| RI-1…RI-5 回归钉 | PASS（RI-5 见 report 全量测试） | RI-1/2/3 抽查一致 | PASS（RI-5 以执行者全量测试记录为准，未复跑） | — | `criteria.json:657-683` |

> 计数口径：执行者原判 **10 PARTIAL + 2 UNVERIFIED**；采信复验对 AM-2、AM-12 前半的 PASS 后为
> **8 PARTIAL（AM-1/5/6/9/11、CR-1r/CR-3/CR-4） + 2 UNVERIFIED（CR-2、CR-4e）**。
> 两种口径都阻止 correctness=PASS（`criteria.json:304`）。

---

## 3. 驳回执行者的 4 项误判

### 3.1 AM-2 的 `visible=0`：判据把主语写反，`visible=1` 是安全侧

- **判据原文**（`criteria.json:366`、`adversarial.md:86`）：旧会话「在 fence 前**提交**的行对新 epoch 不可见
  （`visible=0`，复用 R77T2 已通过的运行时断言）」。
- **R77T2 的真实断言**：`prototypes/v1/src/ownership/tests/session_validation_adversarial.rs:576-585`（候选提交
  `e5607b14`）——取子进程标记 `R77T2 visible=`（`:581`）并断言等于 `"0"`（`:582-583`），失败消息原文
  `"the fence-refused insert became visible to the superseding lease"`（`:584`）；
  子进程对**旧会话**执行 `INSERT INTO items VALUES (1)`（`:761`），再用 `next_epoch_count`
  （`:524` 定义、`:784` 打印）在新 epoch 上 `SELECT count(*)`。
- **结论**：`visible=0` 说的是「**被 fence 拒绝的 INSERT** 不得对后继 epoch 可见」。
  执行者 E2E 读的是**已提交并 ack** 的行在新 epoch 可见（`rows=1`）——这正是 CR-1
  「已 ack 写不丢」（`criteria.json:568`）要求的行为；若真按「已提交行不可见」实现，反而是数据丢失。
- **裁决**：AM-2 = **PASS**（E2E 层四元组 + `reason=superseded` 达成；Rust 层 `visible=0` 由已通过的
  R77T2 用例覆盖，证据 `verification/adversarial/T1-T4/session-validation-adversarial.txt`）。
  这是**判据缺陷**，不改写为候选缺陷。

### 3.2 AM-12 前半「撤销窗口内 INSERT」可构造

- 执行者称「窗口只有 60–85 ms，未能在窗口内发 INSERT」（`adversarial-results.md:146-147`），
  并把它记为 PARTIAL。
- 复验者独立构造成功（`verification-recheck/recheck-report.md:294-303`，
  原始证据 `verification-recheck/evidence/am12-window-insert.json`）：
  撤到 `mode=revoked` 后 **t=84.8 ms**（`t_after_revoke_ms=84.8`）发
  `INSERT INTO r82recheck(id,note) VALUES (2,'window')`，得到 **502 `upstream_rejected`**、
  `execution_completed=false`、`may_have_committed=false`，平台日志
  `worker_error=SQL execution not entered: worker session closing`，**无 `outcome_unknown`**；
  随后读回只有 `[[1,"baseline"]]` ⇒ 窗口内的写没有落库。
- **裁决**：AM-12 前半 = **PASS**；执行者的 PARTIAL 建立在「未构造」，属构造失败而非不可达。
  状态码按实际文本是 502，该文本不在冻结表内——这是 §4.1(5) 的同一处判据缺口。

### 3.3 AM-9 / G0-3.4 的 `session_seats=1` **不是座位泄漏**

- 平台自带语义：`session_seats` = 未关闭的会话座位，
  `session_seats_semantics = "occupied_session_seats_not_concurrency_permits_an_open_keeps_its_seat_until_close_or_idle_expiry"`
  （`prototypes/v1/platform/metrics.go:98`；实现注释 `platform/admission.go:342-348`）。
- 空闲超时 **5 分钟**：`platform/gateway_native_idle.go:11`（`nativeSessionIdleTimeout`）、
  `platform/hrana_http.go:38`（`hranaIdleTimeout`）。
- 复验者时间线（`verification-recheck/evidence/am9-seat-timeline.json`）：2 个未关闭会话 → seats 2；
  close 一个 → 1；两个都无人关闭时 **15:50:49 seats=1 → 15:54:22 seats=0**（5 分钟空闲超时）。
- 执行者的 `metrics_before.session_seats=1` 是 **revoke 之前**的读数
  （`verification/gate0/evidence/g0-3-revoke.json`，`metrics_before.session_seats = 1`，同一文件
  `invalidation_ms_after_revoke = null`、`lease_revalidation_lines = []`——即该文件是**未命中**的 s2d 样本）。
- **裁决**：不存在座位泄漏；`criteria.json:208`（G0-3 断言 4「`session_seats` 从 1 归 0」）与
  `criteria.json:493`（AM-9 的 `fail_if`：「任一计数非 0 且不能归因于尚未完成的既有 sweep
  （超过 `2×interval+500 ms` 仍非 0）」；同一回收窗口也写在 `:482` 的 `construction`）与平台
  文档化的 5 分钟空闲语义冲突 ⇒ **判据缺陷**。
  （订正：原文引的 `:490` 是 AM-9 的 `status_rule`，正文里没有 `2×interval+500 ms`；
  `:490` 讲的是「信号未采集 ⇒ PARTIAL」，与本条冲突无关。）
  AM-9 仍按字面记 PARTIAL，但不得解读为「修复会破坏会话配额」。

### 3.4 G0-4 的 `detail.command=renew` sink **结构性不可达**

- `AuthorityCommand::Renew` 在候选提交上共 **7 处**（`git grep -n 'AuthorityCommand::Renew' e5607b14`）：
  `src/authority_rpc/client.rs:215`（只做 `request_id` 匹配）、
  `src/authority_rpc/server.rs:1279`（authority 侧处理分支）、
  `src/slow_diagnostics/rpc_link.rs:199`（诊断名映射 `"renew"`），以及 4 处测试
  （`tests/lease_revalidation.rs:214`、`tests/p4_remote.rs:168`、
  `tests/p4_runtime_helpers/remote.rs:222`、`tests/p4_verify/process.rs:422`）。
  **`src/` 下没有任何生产构造点**。
- worker 的续租入口是 `OwnershipCommand::RenewLease`（`src/ownership/runtime.rs:210`，候选提交），
  由控制面下发；控制面续租走 Go：`controller/reconcile_grants.go:59` 的 `planRenew`
  组 `authorityAction{Command:"challenge", Intent:{Kind:"renew"}}`，并在 `:135` 直接
  `controller.authorityCall(...)`——不经过 worker 的 `AuthorityRpcLink`。
- 原始证据（`verification/gate0/evidence/g0-4-renew-window.json`）：`authority_before.renewal_sequence=5`
  → `authority_after.renewal_sequence=16`（**+11，续租确实发生**），而
  `sink_commands = {"get_database_state": 1467, "validate_lease": 11}`、`sink_renew_results = {}`。
- **裁决**：`criteria.json:223` 的「`renew` 事件数 ≥ 10」在任何窗口长度、任何库数下都不可能达成，
  `fail_if` 的补救（「改换更长窗口或更多库」，`criteria.json:228`）不存在 ⇒ **判据缺陷**。
  （订正：原文把该补救引成 `gate0.md:169`，但 `:169` 只是「`renew` 事件 < 10」这条 FAIL 条件本身，
  不含补救措辞；补救只出现在判据的 `fail_if`。）
  G0-4 记 UNVERIFIED（按 `criteria.json:293` 的冻结词表只能落到 FAIL/阻断），归因为判据缺陷。

---

## 4. 性质拆分

### 4.1 判据缺陷（R82 判据自身的问题，只能在 R83 修）

| # | 缺陷 | 事实锚点 | R83 修复方向 |
|---|---|---|---|
| 1 | AM-2 主语写反 | `criteria.json:366`、`adversarial.md:86` vs `session_validation_adversarial.rs:576-585`（`:584` 失败消息） | 断言改为「**被 fence 拒绝的 INSERT** 不可见」；已 ack 行在新 epoch 可见**不计为违规** |
| 2 | AM-12 前半被判「不可构造」 | `criteria.json:544`；复验构造 `verification-recheck/evidence/am12-window-insert.json`（t=84.8 ms） | 按可达构造写死：采到 `mode=revoked` 后立即发 INSERT，期望 502 + `execution_completed=false` + `may_have_committed=false` + `not_executed` + 无 `outcome_unknown` + 读回行不变 |
| 3 | G0-4 `renew` sink 不可达 | `criteria.json:223`、`gate0.md:161`/`:169`；`src/` 无生产构造点（§3.4） | 换成可达信号（如 `renewal_sequence` 递增 + `validate_lease` sink 计数），或整项删除并写明理由 |
| 4 | AM-5 要求 503，但本 base 上 503 不可达 | `criteria.json:416`；503 需 `local ownership revoked or detached`（`sql_failure.go:76` → `sqlFailureRefused` → `:138-139`）。**AM-5 的因果链与 revoke 不同**（见下方订正）：authority 不可达 ⇒ 每个 pass 的 `database_state` 超时只记 `errors`、`revoked=0`（`src/ownership/runtime.rs:449-458`，候选提交 `e5607b14`）⇒ 等**本地租约 deadline** 到期后 `context.check()` 打印 `NATIVE_LEASE_EXPIRED` 并把 `mode` 置为 `Revoked`（`src/ownership/context.rs:69-82`，标记在 `:74`）⇒ worker watchdog 的同一 tick 把该库放进 `revoked` 列表并调 `sessions.sweep(&revoked)`（`src/worker_rpc/server.rs:259-275`）⇒ `sessions.rs:565-566` 的 `start_close` 让会话进入 closing ⇒ 语句得到 `worker session closing`（`src/worker_rpc/session_entry.rs:194`）→ 502 | pass 条件改为**可达分类**（`worker session closing` → 502）；503 若要保留只能是 `explicitly_not_a_pass_condition` 的 known-gap |
| 5 | `classification_matrix` 缺第三行 | `criteria.json:307-321` 只列两行；实际文本 `worker session closing`（`src/worker_rpc/session_entry.rs:194`）不在表内，落 `sql_failure.go:152` 默认分支 → 502 | 补第三行：`worker session closing` → 502 `upstream_rejected`，与本 base 实际可达文本一致 |
| 6 | Gate 0 状态词表与执行者用法不一致 | `criteria.json:293` 只允许 `status(PASS\|FAIL)`；执行者用了 PARTIAL/UNVERIFIED 并自认偏离（`env.md:110` D12） | Gate 0 统一 `PASS\|FAIL`；`PARTIAL`/`UNVERIFIED` **只允许用于对抗项** |

**共同约束**：以上六条都是判据问题，**不得**反推为候选缺陷，**也不得**用 R83 的修改去给 R82 补判。
R82 的判决以本文件为准（NOT PASS），R83 是**新的一轮**。

**订正说明（AM-5 的因果链）**：本文件早先的表述用 revoke 的
`stop()` → `finish_detach` → `worker.close`（`src/ownership/runtime.rs:923-999`，候选提交的
`:951` `finish_detach`、`:974-975` `worker.close`）来解释 AM-5 的 502。**这是错的**：那条路径只在
控制面 revoke / supersede 时走；AM-5 的构造是 **authority 不可达（SIGSTOP）**，控制面没有发
revoke，`stop()` 根本不会被复核调用（`revalidate_leases` 在 authority 出错时只累加 `errors`，
不撤销，`runtime.rs:449-458`）。AM-5 的真实链条是：provider 调用超时 ⇒ 本地租约 deadline 到期
⇒ `context.check()` 置 `mode=Revoked`（`context.rs:69-82`）⇒ watchdog tick 的
`sessions.sweep(&revoked)`（`server.rs:259-275`、`sessions.rs:565-566`）⇒ `worker session closing`。
结论（502，不是 503）由观测支持，与因果链的订正无关。

**行号口径**：本文件与本目录其它文档若引用 `dev.py:NNNN`，必须标注是哪个提交——
base `e7242ea0` 的 `--tls` 在 `:3571`、`--recover` 在 `:3581`；候选 `e5607b14` 因新增 6 行而分别
是 `:3577` 与 `:3587`。本文件正文不引用 `dev.py` 的行号，只引用 `env.md` 的原始记录。

**本次行号复核范围**：本文件全部 `criteria.json:NNN` / `gate0.md:NNN` / `adversarial.md:NNN` /
`env.md:NNN` / `report.md:NNN` / `gate0-results.md:NNN` / `adversarial-results.md:NNN` /
`recheck-report.md:NNN` / `summary.md:NNN` 引用已逐条打开对端文件核对（含 §2.1、§2.2 的八项
Gate 0、十八项对抗/崩溃恢复、§3.1–§3.4、§4、§5、§6、§8 与 §9）。修正的两处是
§3.3 的 `criteria.json:490 → :493` 与 §3.4 的 `gate0.md:169 → criteria.json:228`；其余引用对得上。

### 4.2 真实缺陷但与本轮候选正交

- **AM-11 重复行**：re-grant 后旧 cursor 的「下一页」被平台**重执行**——第二页 `body_head` 是新 baton
  `0ee67536c19e5f1935c07bf9b2eb96ba` + 8,625 行；首页已给满 8,625 行，若是续页应为 0 行
  （`verification-recheck/recheck-report.md:272-283`；执行者原始证据
  `verification/adversarial/AM-11/cursor.json`）。只读、不破坏数据、不静默截断
  （`errors=[]`、HTTP 200），但客户端会拿到**重复的 8,625 行**。
  这是**真实缺陷**，且与缺陷 B（陈旧读）正交；**不是 R82 引入**，不进入 R82/R83 的 pass 条件，
  在 R83 记为 `excluded_from_pass_conditions`。

### 4.3 独立缺陷 / known-gap

- **缺陷 A′（新发现）**：`worker session closing`（`src/worker_rpc/session_entry.rs:194`）
  不在平台短语表（短语表结束于 `prototypes/v1/platform/sql_failure.go:88`，表内无该文本），被
  `sql_failure.go:152` 的默认分支归为 **502 `upstream_rejected`**（文案
  `worker rejected the statement before execution`）。
  它让「确定性派发前拒绝」在客户端看来与「上游拒绝」同类，属**平台分类缺口**；
  R81 的目标（把这类文本归 503）本轮 base 不含（`criteria.json:20-21`、`known_gaps.KG-1`），
  因此**不是 R82 引入**，记为独立缺陷/known-gap。

### 4.4 覆盖缺口

- **CR-2 未执行**（`adversarial-results.md:175-180`）：撤销 + 本地失效后 SIGKILL worker，
  「重启后、re-grant 之前不得 200/不得返回旧行」。这是对「收窄陈旧读窗口」改动的**实质覆盖缺口**，
  必须在 R83 补上（`criteria.json:590-603` 原文保留，不得删项）。
- **CR-1 / CR-1r / CR-2 / CR-3 / CR-4 未被独立复验**（`verification-recheck/summary.md:26-28`、
  `recheck-report.md:366-380` 明确不在复验范围）。
- **G0-3 断言 5（多库粒度）未独立复做**：复验者只复核了执行者的 `s2c` 原始读数
  （`recheck-report.md:91-92`）。
- **AM-6 的「重启后 binding=null + revalidate 无 stop」直证缺失**（`adversarial-results.md:88`）。
- **CR-4a/4b**：a 由 worker-b 接管、b 未构造 revoke 前置（`adversarial-results.md:196-201`）。

---

## 5. 性能结论缺失声明

> **R82 的性能三臂（A / C / F）与 retention 从未开跑；缺陷 B 没有任何性能数字。
> 不得对外提供任何 R82 或 R80 的性能结论。**

- A/C/F 的定义见 `criteria.json` 的 `performance.arms`；本轮**没有**任何 leg 目录、`verdict.json`
  或 `retention.json` 产物（`report.md:4`；`gate0-results.md:8` 明确「Gate 0 全绿之前不得开始性能阶段」）。
- Gate 0 期间的任何绝对数值（trace 间隔、`get_database_state` 的 p50/p95、audit/journal 增量）
  是**机制证据**，不是性能结论（`gate0.md:280-282`）。
- R80 同样没有性能测量（CLAUDE.md R80 小节原文），因此「缺陷 B 的代价」至今没有任何测量支撑；
  R82 未改变这一点。
- 唯一可对外说的是安全侧事实：本轮复验范围内**没有安全不变量被破**（§7）。它不是性能结论。

---

## 6. 判据缺陷只在 R83 修

- §4.1 的六条**全部**进 R83 的判据起草，逐条给「判据形式 / 数据来源 / 判定函数 / 代码锚点」；
  R83 判据须先冻结（`freeze.txt` 记录 sha256 与 `frozen_at_utc`、`measurement_legs_at_freeze=0`）
  再测量。
- **不得追溯放行 R82**：R83 的判据、阈值、可达性裁定都**不适用于**R82 已完成的测量；
  R82 的 G0-3/G0-4 与 8 项 PARTIAL/2 项 UNVERIFIED 保持原状。
- 沿用 R82 已裁定的两处冲突：
  - **SC-1 状态码映射是函数**（`criteria.json:958-961`）：本 base 不含 R81 ⇒ 撤销后的确定性拒绝是
    **502 `upstream_rejected`**；503 记 **KG-1**、不列入 pass 条件；
    `gateway_fenced_write_evidence_test.go:64` 把 `authority operation rejected` 钉为 502
    （`:63` 把 `local ownership revoked or detached` 钉为 503，两行均在候选提交上复核未变）。
  - **SC-15 不虚构 T5/T6**：`session_validation_adversarial.rs` 只有 T1–T4
    （`criteria.json` 的 `known_gaps.KG-11`；`adversarial.md:276-289`）。

---

## 7. 安全不变量（复验范围内未被破）

复验者独立确认（`verification-recheck/summary.md:67-68`、`recheck-report.md:378-380`）；
逐项给证据：

| # | 不变量 | 证据 |
|---|---|---|
| 1 | 不引入隔离 | 本轮所有拒绝路径均无 `database_isolated` / 隔离记录；`recheck-report.md:378` |
| 2 | 无 `outcome_unknown` | 撤销后语句是 502 `upstream_rejected`（文本 `worker session closing`），不是 502 `outcome_unknown`；`evidence/g0-3-round1.json` |
| 3 | `may_have_committed=false` | 命中/构造样本均为 `false`；`evidence/g0-3-round1.json`、`evidence/am12-window-insert.json` |
| 4 | 窗口内的写无副作用 | AM-12 构造后读回只有 `[[1,"baseline"]]`；`evidence/am12-window-insert.json` |
| 5 | 审计链 / 操作日志连续 | `head_equals_tail=true`、`sequence_gaps=[]`（G0-6 两臂、`g0-3-revoke.json` 的 699 条链） |
| 6 | 已 ack 写不丢（不重） | CR-1：行恰好 1 份、链 454→464 连续（`adversarial-results.md:156-164`） |
| 7 | 无座位泄漏 | `session_seats` 按 open/close 与 5 分钟空闲超时正常流转（§3.3） |

> 七项中第 6 项来自执行者证据（复验者未复跑 CR 系列），其余由复验者独立观测或复核。
> 「没有破」不等于「全部证到」：CR-2/CR-4e 与 G0-3 断言 5 仍未闭合（§4.4）。

---

## 8. 未闭合项与限制（必须与判决一起读）

1. **CR-2 未执行**（实质覆盖缺口，R83 必补）。
2. **CR-1 / CR-1r / CR-2 / CR-3 / CR-4 未被独立复验**。
3. **G0-3 断言 5（多库粒度）未独立复做**。
4. **60.2 ms 的命中时点不可复算**：该数字只出现在报告文本（`gate0-results.md:41`、
   `adversarial-results.md:35`）；命中的样本只留下 trace 行上下文
   （`verification/evidence/s2b-worker-a-revoked.txt`，`revoked_line_indexes=[262]`、
   `pass=260 … revoked=1`，trace 行**无时间戳**），而落盘的 `gate0/evidence/g0-3-revoke.json`
   是**未命中**的 s2d 样本（`invalidation_ms_after_revoke=null`、`lease_revalidation_lines=[]`）。
5. **本轮 `durability_source=audit_file_v1`**（`env.md:74`）；v2 `completion_journal` **未测**。
6. **复验栈是单库**（`recheck-report.md` 的栈说明），多库粒度未复做。
7. **AM-2 的 E2E supersede 四元组采信执行者 raw**（复验者未起第二条库，
   `recheck-report.md:202-203`）。
8. **执行环境偏离**：`dev.py` 用候选提交内文件（`env.md:99` D1，判据 `protocol.md` 要求候选版本；
   仓库文件未改）；Gate 0 栈物理上两个 worker（`env.md:101` D3）；G0-4 用 165 s 窗口（`env.md:102` D4）；
   s2b/s2d 曾漏停后补停（`env.md:108` D10）。
9. **单机 macOS arm64 + 127.0.0.1 + 无 TLS + 默认配额**：不构成容量或 SLA 结论（`known_gaps.KG-10`），
   也不构成掉电安全结论（`KG-9`）。

---

## 9. 证据索引（复算入口）

| 内容 | 路径 |
|---|---|
| 阶段一执行报告 | `verification/report.md`、`verification/gate0-results.md`、`verification/adversarial-results.md` |
| 阶段一结构化结果 | `verification/gate0/gate0-results.json`、`verification/adversarial-results.json` |
| 阶段一原始证据 | `verification/gate0/evidence/`、`verification/adversarial/`、`verification/crash-recovery/`、`verification/evidence/` |
| 环境与偏离 | `verification/env.md` |
| 独立复验 | `verification-recheck/recheck-report.md`、`verification-recheck/summary.md` |
| 复验原始证据 | `verification-recheck/evidence/`（`g0-3-round1.json`、`g0-3-round2.json`、`am9-signals.json`、`am9-seat-timeline.json`、`am12-window-insert.json`、`refusal-text.txt`、`g0-4-renew-sink.txt`、`repo-state.txt`、`secret-scan.txt`、`spot-checks.txt`） |
| 判据（冻结、只读） | `criteria.json`、`protocol.md`、`gate0.md`、`adversarial.md`、`freeze.txt` |

**完整性核查（采信复验者，`recheck-report.md:313-362`）**：`40ca45c2` = 67 文件 / +60,038 / −0，
无产品代码、测试、`dev.py`、`.gitignore` 改动；`main` 相对 `d3888e88` 仅 1 个提交；
分支 `e5607b14` / `d8f6e20a` / `33fc646c` 与 `origin/main d79b7f4b` 未动；
密钥扫描 0 个真实凭据；抽查三份原始证据与报告逐项一致；无残留进程。
