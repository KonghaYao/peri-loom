# R82 对抗与崩溃恢复矩阵

本文与 `criteria.json` 的 `correctness.adversarial_matrix` / `correctness.crash_recovery` 必须
逐条一致；若两者出现任何不一致，以 `criteria.json` 为准，并且**冻结后不得单方改动任一方**——
必须回到协调者重写判据并重新冻结。

每条用例都要给出：构造方式、精确动作、可达层、断言、期望的错误分类、证据文件。

---

## 0. 读法唯一性（R81 教训的直接应用）

R81 判 PARTIAL 的根因是 `adversarial.md` 与 `criteria.json` 对同一期望给出两种互斥读法
（「整包 `type=error` 帧」vs「流内 `step_error`」）。本轮在冻结前逐条消除同类风险：

| 可能被读出两种意思的地方 | 本轮的唯一读法 |
|---|---|
| 撤销后的 HTTP 状态码 | 由 worker 返回文本**唯一决定**（见 §1 的映射表）。不是「502 或 503 都算过」。 |
| Hrana pipeline 内的错误形态 | 必须是 `step_error`，且 `code` 由 §1 的映射表决定；HTTP 仍为 200。**整包 error 帧不计通过。** |
| mid-cursor 的终止形态 | HTTP 200 + **流内** error 帧 + 撤销后 0 新行。无 error 帧直接断流 → **FAIL**（`stream_terminated_without_error_frame`）。**不存在「整包 error 也算通过」的第二读法。** |
| AM-9 的状态 | 由**信号完整性**决定：全部命名信号采集到且为 0 → PASS；任一未采集 → PARTIAL（reporting gap）。不允许同一项在不同文件里一处 PASS 一处 PARTIAL。 |
| CR-1 的 launcher-stop | 必须 **unclean** 且 reason 含 `exited without a clean proof`（正面断言）。**不得**要求 clean。恢复能力由独立的 CR-1r 承担。 |
| CR-3 的隔离 | 必须**发生**隔离，且只能经受支持路径释放、marker 哈希不变。**CR-3 不再要求「不隔离」，也不再要求「clean start 允许」。** 作用域说明：AM-1/AM-2/AM-10/AM-11 的「不隔离」指撤销后那条语句被派发前拒绝、不得由复核判定引入隔离；CR-3 指崩溃后 pending open 触发既有启动隔离。两者作用域不同，不冲突，任何一处都不得混读。 |
| AM-4 的「无会话丢失」 | 只在 Rust harness 层判定；E2E 侧只保留「409 `session_moved` → void 该腿」。 |
| 降层是否为事后降级 | 不是。降层在冻结时写在本文与 `criteria.json` 里，逐条给了不可达原因；但**已 E2E 可达的项不得降层**。 |

---

## 1. 错误分类映射（唯一）

**先记录 worker 返回文本，再按下表取期望状态码。** 这是函数，不是集合。

| worker 文本包含 | 期望 HTTP | 期望 code | 出现时机 | 本 base 是否可达 |
|---|---|---|---|---|
| `unknown worker session` | **502** | `upstream_rejected` | 会话已被既有 sweep 回收后才到达语句 | 可达（R80 G0-3 / AM-1 实测形态） |
| `local ownership revoked or detached` | **503** | `sql_unavailable` | 语句在会话被回收前到达，由本地 generation/epoch 检查在派发前拒绝 | 可达（`sql_failure.go:76` → `sqlFailureRefused` → 503，`:138-139`） |

两种情形共同的证据不变量（全部必须成立）：

- `execution_completed=false`
- `may_have_committed=false`
- 不写隔离记录、不需要 `operations/decision`
- 不是 `outcome_unknown`、不是 `session_moved`、不是 `database_isolated`
- 审计记录为 `terminal / business_outcome=not_executed / execution_proven=false`
- Hrana pipeline 内为 `step_error`（code 同上表），HTTP 200

**明确不是通过条件**：把 `unknown worker session` 归为 503 需要 R81 的 Go 分类修复；R81 判
PARTIAL、未合入。因此该映射**不得**作为任何 AM 项的门槛（`known_gaps.KG-1`）。若某条腿实测到
503，按上表记录为 503，视为该文本的期望已满足，但**不得**据此宣称 R81 已闭合。

---

## 2. 三层与执行方式

| 层 | 位置 | 适用 |
|---|---|---|
| E2E | `dev.py` 栈 + 真实 authority/worker/平台 | 需要真实进程、真实 HTTP、真实控制面 reconcile 的项 |
| Rust harness | `prototypes/v1/tests/lease_revalidation.rs`（真实 `OwnershipAuthority` + 真实 loopback provider）、`tests/p4_remote_helpers/`（`FakeClock`、`Harness`、`wire.rs`） | E2E 因控制面竞态或恢复门不可构造的项 |
| Go 单元 | `prototypes/v1/platform/*_test.go` | 平台分类器行为与提交期证据 |

时间断言统一：`interval=50 ms` 时断言 `≤ 2×interval + 300 ms = 400 ms`（为慢 CI 留余量）。
环境变量一律一次性读取（`OnceLock`），因此**任何需要设环境变量的用例必须用子进程**
（沿用 `run_child` / `flag_child_probe` 的做法），否则会污染同一测试进程内的其它用例。

---

## 3. 对抗项（AM-1 … AM-12）

### AM-1 authority revoke — 层：E2E

- 构造：`dev.py` 栈 + `interval=50` + `PERI_NATIVE_GATE_TRACE=1`；建立会话读一行（N 行）；
  用 authority 控制面 `revoke{expected_epoch=当前}`。
- 动作：等 ≤ 400 ms。
- 断言：
  - 出现 `outcome=revoked database=<t>/<d> reason=redeemed`；
  - 下一个汇总行 `revoked=1`、`mismatch=0`；
  - worker `mode=revoked`、`remaining_ttl_ms=0`、`generation+1`；
  - 下一条语句被拒，四元组按 §1 判定；
  - 平台 `session_seats→0`、不隔离、无 `outcome_unknown`。
- 证据：`adversarial/AM-1/`（trace 片段、metrics 前后、HTTP 原文、worker state）。

### AM-2 epoch 取代 — 层：E2E

- 构造：同 AM-1，改 `grant(worker-b, epoch+1)`，不发 revoke/drain。
- 断言：`reason=superseded`；下一条语句四元组按 §1；旧会话在 fence 前提交的行对新 epoch
  不可见（`visible=0`，复用 R77T2 已通过的运行时断言）；旧 worker 不得再服务该库的缓存读。
- FAIL：`reason` 记为 `redeemed`（说明走了同一分支）；旧会话仍读到自己的旧行。

### AM-3 续租竞争 — 层：Rust harness（runtime 级）

- 构造：对 authority 调 `renew(sequence+1, ttl)`，**不**向 worker 下发 `renew_lease`；随后
  `revalidate_leases()`。
- 断言：无 `stop()`（`mode` 仍 `Writer`、`generation` 不变）；后续 200 次读全部成功；
  `revoked=0`、`mismatch=0`。
- 机制依据：`same_identity` 不比较 `renewal_sequence`（`src/ownership/runtime.rs:487-492`）。

### AM-4 续租风暴 — 层：Rust harness（`FakeClock`）

- **可达层说明**：E2E 不可达——控制面 `reconcileActive` 用整 `Binding` 结构体相等推进 epoch，
  out-of-band renew 会被判定为自身续租被 fence，随后以 epoch+1 re-grant，客户端只能看到
  409 `session_moved`。E2E 侧只保留一条观测：出现 409 `session_moved` 即按
  `performance.void_conditions` 作废该腿，**不作 AM-4 的判据**。
- 构造：`period=50 ms`；循环 20 次：authority renew → 立即 `revalidate_leases()`；用
  `FakeClock`（`tests/p4_runtime_helpers/clock_gate.rs:216`）控制本地 deadline。
- 断言：`revoked=0`、`mismatch=0`；无拒绝、无会话丢失（本层可断言）；每轮 `polled` 覆盖目标库。
- 记录方式：在 `adversarial/AM-4/e2e.txt` 写明「E2E 不可达原因 + 实测到的 `session_moved`
  次数」，在 `adversarial/AM-4/harness.log` 放本层证据。

### AM-5 authority 不可达 — 层：E2E

- 构造：`SIGSTOP` authority 进程（或让 worker 指向不可达地址）。
- 断言：所有 pass `errors>0` 且 `revoked=0`；ledger 每库只打一条 `outcome=error`；**无**
  `pass_failed` 行；同一会话的读在本地 deadline 前继续成功；deadline 到期后由既有 `check()`
  置 `Revoked`，出现的是 503 `sql_unavailable` 且**没有** revalidation revoked 行；必须能区分
  `reason=expired` 与 `outcome=revoked`。
- FAIL：authority 不可达导致本地撤销（撤销风暴）；出现 `pass_failed`（错误逃到 watchdog 的
  failure 路径，会让 worker 以 unclean 退出）。

### AM-6 authority 重启 / 接管四重门 — 层：Rust harness

- **可达层说明**：`dev.py` 栈不可行——裸重启被既有恢复门拒绝
  （`operator_required … dirty marker without a readiness record or stop proof`），
  `dev.py --recover` 以 SQL 关闭模式启动、无法执行该用例所需的读；dirty seal 不能被
  `--reconciled` 接管。
- 构造：同一目录上 `Harness::at()` 重启 authority，使 `authorized` 集合为空；对同一 binding 调
  `GetDatabaseState` 与 `ValidateLease`。
- 锚点：`prototypes/v1/tests/p4_remote_helpers/wire.rs:145`
  （`startup_exclusive_dirty_reconciliation_and_clean_restart`）、
  `prototypes/v1/tests/p4_remote_helpers/harness.rs:179-189`（`Harness::shutdown` / `Drop`）。
- 断言：重启后 `GetDatabaseState` 的 `binding` 为 null；`ValidateLease` 对旧 binding 报错；
  复核在该状态下 `revalidate_leases()` 返回 `Ok` 且无 `stop()`；恢复/接管仍由既有四重门决定
  （不引入新规则）。
- FAIL：复核把 `Unauthorized` 当作撤销；Harness 的 clean-restart 语义被改动。

### AM-7 quarantine（残余缺口，钉住现状）— 层：Rust harness

- 构造：对目标库调 `authority.quarantine_database(&id)` 后执行复核。
- 断言（钉住）：`get_database_state` 返回错误文本含 `UnknownOutcome namespace blocked`；
  `revalidate_leases()` 不撤销；同会话缓存读仍返回旧行。
- 要求：注释与记录写明「这是未闭合缺口；authority quarantine 不通知 worker，且按『失败不撤销』
  规则本轮不处理」。任何改变该行为的新轮次必须更新此用例，而不是删掉它。

### AM-8 kill switch 精确回退（`interval=0`）— 层：E2E + Rust harness

- 构造：子进程 `PERI_LEASE_REVALIDATE_INTERVAL_MS=0`，重复 AM-1。
- 断言：汇总行 0 条、`get_database_state` 调用 0 个；`mode` 仍 `Writer`、`generation` 不变；
  同会话 `SELECT` 仍返回 N 行（缺陷 B 原样复现，作为对照）；与 `worker-base` 行为一致（G0-5）。
- FAIL：任何复核动作在该臂可见。

### AM-9 会话回收与资源归零（含补采）— 层：E2E

- 构造：AM-1 之后等 ≤ `2×interval + 500 ms`。
- **必须采集**（缺任一即为 PARTIAL，不得写成 PASS）：
  - 平台 `/v1/metrics`：`session_seats`、`active_permits`、`unknown_held_permits`、
    `deferred_session_close.pending`（同批快照还需 `pending_max` / `maximum` /
    `per_database_maximum` / `enqueued_total` / `inline_total` / `failed_total` /
    `retried_total` / `unresolved_total` / `flushed_total`，键名见
    `session_close_deferred.go:403-413`）；
  - worker `get_metrics`：`retirement.available=true`、`retiring_databases=0`、
    `quarantined_databases=0`、`quarantine_tombstones=0`、`pending_statements=0`、`pending_io=0`、
    `retained_engines=0`、`retained_connections=0`、`native_instances` 与 `instances` 一致；
    `sessions=0`；
  - worker `ownership_failures` 为空数组（复核错误不得进入该字段）；
  - 平台 `deferred_durability.maximum=4096` 且 `inline_total` 不因复核增长。
- 采集脚本：扩展 `docs/performance-review/2026-11-08-r80-local-lease-revocation/verification/scripts/r80_api.py`
  的 `worker_state()` / `worker_metrics()` 解析（该脚本 `:165-182` 已调用两个接口但未解析
  `retirement` 与 `deferred_session_close.pending`）。**只读扩展，不改生产代码。**
- FAIL：任一计数在 `2×interval+500 ms` 之后仍非 0；`ownership_failures` 非空。

### AM-10 平台错误分类 — 层：E2E + Go 单元

- 构造：E2E 取 AM-1 的实测四元组；Go 单元用 `gateway_fenced_write_evidence_test.go` 的同形
  fixture 注入两种文本。
- 断言：文本 → 状态码按 §1 一致；两种情形都满足 §1 的共同不变量。
- 对照：`execution_completed` 字段缺失（无证据）仍是 502 `outcome_unknown` —— 钉住缺陷 A 的
  边界，本轮不改。
- 既有钉子（必须保持）：
  - `gateway_fenced_write_evidence_test.go:63`：`local ownership revoked or detached` → 503 `sql_unavailable`
  - `gateway_fenced_write_evidence_test.go:64`：`authority operation rejected` → 502 `upstream_rejected`

### AM-11 mid-cursor 失效 — 层：E2E

- 构造：cursor 首页正常返回（8,625 行）后 revoke + 等复核，再取下一页。
- 断言（**只有一种通过读法**）：
  1. 撤销后不再交付任何结果行（新增行数 = 0）；
  2. HTTP 流仍为 200（流已开始，不得中途改状态码）；
  3. 终止帧是**流内** error 帧，`code` 按 §1 与观测文本一致（`step_error` 形态）；
  4. cursor close 返回 200；不隔离；无 `outcome_unknown`。
- FAIL：交付任何撤销后的行；连接被切断而没有 error 帧
  （`reason=stream_terminated_without_error_frame`）。

### AM-12 写路径不变（回归钉住）— 层：前半 E2E（= AM-1 的检测半场）；后半 Go 单元

- 构造：前半——撤销 + 复核后执行 `INSERT`；后半——`p6_verify_uncertain_test.go:95` 的
  「真实 native terminal 回复丢失 EOF」用例 + `gateway_fenced_write_evidence_test.go:16-46` 的
  `fencedWorkerReply` 构造。
- 断言：
  - 前半：`INSERT` 在派发前被拒，`execution_completed=false`、`may_have_committed=false`，
    状态码按 §1；
  - 后半：提交期落定的未知结果仍是 502 `outcome_unknown` + `execution_completed=false` +
    `may_have_committed=false`，既有隔离规则不变；
  - 本轮 diff 不触及 Go 生产代码（`identity.platform_novcs_equivalence`：两侧平台去掉 VCS
    stamping 后逐字节相同）。
- **可达性缺口**：「失效恰好落在提交期」的 fence 半场在 E2E 不可构造——Go 侧没有 `append_wal`
  门，无法把失效卡在提交中间。因此后半降为 Go 单元层（冻结时已写明），并记为
  `known_gaps.KG-5`。

---

## 4. 崩溃恢复项（CR-1 … CR-4）

**通用前提**：SIGKILL 的 worker 没有 owned-stop proof，**unclean 是构造的必然结果**，不是缺陷。
因此所有崩溃栈的 `launcher-stop.json` 都断言「unclean 且 reason 含 `exited without a clean
proof`」；「能否恢复」由独立用例（CR-1r / CR-3）承担。不得用恢复用例的通过去改写 unclean 记录，
也不得用 unclean 去否定恢复用例。

### CR-1 已 ack 写跨 worker 崩溃不丢不重 — 层：E2E

- kill point：写一行并 ack 后 `SIGKILL` worker 进程。
- 断言：
  - 行仍可读且**恰好 1 份**（无丢失、无重复）；
  - 审计链连续、`head == tail`、无缺号；
  - `launcher-stop.json` **必须** unclean，reason 含 `exited without a clean proof`；
  - `verify_no_unresolved_operations` 的结论原样记录：会话已关闭 → pass；会话未关闭 → fail，
    且原因必须是「pending open 的 worker cleanup 未证明」，**不得**归因于复核。

### CR-1r `--recover` 受支持路径 — 层：E2E（独立用例）

- 构造：同一 run-dir 上执行 `dev.py --recover`（或 `peri recover`）。
- 断言：恢复命令退出码与输出原样落盘；恢复后服务可用（一次成功读）；若不执行
  `isolation/release`，ownership marker 哈希与崩溃前一致；审计链在恢复后仍连续。
- 与 CR-1 的关系：**独立判定**。CR-1 判 unclean，CR-1r 判可恢复；两者互不改写。

### CR-2 撤销后的本地状态不得跨 worker 重启复活 — 层：E2E

- kill point：撤销 + 本地失效（trace 出现 `outcome=revoked`）后 `SIGKILL` worker。
- 断言：重启后、控制面 re-grant 之前，对该库的读**不得**返回 200、不得返回任何旧行；re-grant
  后服务恢复且旧 session id 被确定性拒绝（403 `invalid_session` 或 409 `session_moved`，记录
  实际值）；审计链连续。
- FAIL：重启后读到撤销前的行。

### CR-3 revoke 之后、复核之前平台崩溃 — 层：E2E

- kill point：authority revoke 之后、worker 复核之前 `SIGKILL` 平台进程。
- **重定义**：隔离是既有 fail-closed 设计行为（pending open 未结算 ⇒ 启动恢复隔离命名空间）。
  本轮**不再要求「不隔离 / 允许 clean start」**（R80 的该期望与既有规则冲突，是判据缺陷）。
- 断言：
  1. 重启后读被确定性拒绝，不得返回撤销前的行；
  2. **隔离确实发生**（HTTP 409 `database_isolated` 或 `/v1/metrics` 的隔离记录），并记录为
     既有规则的结果；
  3. 隔离只能经受支持路径释放：`operations/decision` → `operations/retire-local` →
     `isolation/release`，或 `peri recover`；释放后服务可用；
  4. 释放过程不删除 ownership marker，且 marker 哈希保持不变；
  5. 不得出现由复核导致的 `outcome_unknown`（若出现，必须能归因到既有 pending-open 规则并单列）。
- FAIL：隔离无法经受支持路径释放（卷进入无路可走的状态）；marker 哈希变化；返回撤销前的旧行。

### CR-4 复核 pass 期间的 worker 崩溃 — 层：E2E

- kill point：`period=50` 放大窗口后 `SIGKILL` worker。
- 断言（四条）：
  - **CR-4a**：重启后 worker 能起来并服务，下一次 acquire 正常工作；
  - **CR-4b**：本地状态可丢弃——重启后不从本地缓存复活已撤销库的会话或行（未 re-grant 前
    0 次 200）；
  - **CR-4c**：`launcher-stop.json` 为 unclean 且 reason 含 `exited without a clean proof`
    （与 CR-1 同口径，**不要求 clean**）；
  - **CR-4d**：重启后审计链连续、已 ack 写恰好 1 份。
- **CR-4e（UNVERIFIED）**：「复核 pass 在途」被杀。原因：没有可用的慢 authority 注入开关——
  `src/slow_diagnostics/` 只记录事件不加延迟，`rpc_link.rs` 的 `AuthorityRpcLink::begin` 只有
  `ENABLED` 一个 `OnceLock`，无法把 pass 卡在 `get_database_state` 中途。不使用未合入的探针分支
  构造（会引入未经审批的生产代码路径）。
- 记录方式：CR-4a..d 判定 PASS/FAIL；CR-4e 在 `adversarial-results.json` 里 `status=UNVERIFIED`
  并写 `to_close`。

---

## 5. 沿用的 T 标记（T1–T4）

`src/ownership/tests/session_validation_adversarial.rs` 的模块级 T 标记沿用；**T5/T6 在本仓库
不存在**（`session_validation_adversarial.rs` 只有 T1–T4，T5/T6 全仓 0 命中），不虚构。

| ID | 主题 | 层 | 可达 | 锚点 |
|---|---|---|---|---|
| T1 | authority 故障对本地校验不可见、但对数据致命 | Rust harness | 是 | `session_validation_adversarial.rs:8` |
| T2 | 被撤销的租约/被取代的 epoch 仍通过本地校验 | Rust harness | 是 | `:10`（候选只改注释与消息，`rows:7` 断言保留） |
| T3 | 可确定性分类的拒绝被断言（fenced open） | Rust harness | 是 | `:14` |
| T4 | `PERI_SESSION_VALIDATION_LOCAL` 选择校验来源 | Rust harness（子进程） | 是 | `:17` |

---

## 6. 状态判定与汇总

单条状态（`criteria.json` 的 `adversarial_matrix.status_function`）：

- **PASS**：在该条**声明的可达层**上的全部字面断言都达到。
- **PARTIAL**：在声明层上部分断言未达，但安全不变量（不引入隔离、无 `outcome_unknown`、
  `may_have_committed=false`、无数据丢失）未破。
- **FAIL**：任一安全不变量被破。
- **UNVERIFIED**：该条在声明层也不可执行，必须写清阻断原因与需要什么才能执行。

汇总规则：

- 任一条为 PARTIAL / FAIL / UNVERIFIED → `correctness` **不得**为 PASS。
- 每条的 `{id, status, layer, assertions[], evidence[], reason}` 写入
  `adversarial/adversarial-results.json`，并在 `summary` 与 `items[].status` 两处保持**完全一致**
  （R80 的 AM-9 曾在两处写成不同状态，本轮禁止）。
- 原始输出落 `adversarial/<ID>/` 与 `crash-recovery/<ID>/`。
- 任何一项的失败原因必须能追到具体文件与行；不得用「机制已生效」解释字面期望未达。
