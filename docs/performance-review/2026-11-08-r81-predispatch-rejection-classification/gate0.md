# R81 Gate 0：机制核验（先于任何对抗用例）

Gate 0 回答四个问题：

1. 这段改动真的把每个拒绝类从旧分支搬到新分支了吗？
2. 搬迁次数与发出的请求数**逐条相等**吗？
3. 关掉改动（旧二进制）真的回到旧行为吗？
4. 证据字段（worker 原始 JSON）真的变了吗？

**禁止**用「grep 日志里有几行 `upstream_rejected`」当分支计数：那既无法区分
「同一请求被记录两次」也无法区分「未分类但仍 502」与「分类错误」。计数必须发生在
分类决策点。

## 0. 共同准备

- 栈：`dev.py --run-dir` 指向 Gate 0 证据目录下的 `run`，单库，默认配额，全新卷。
- 三条栈：
  - **B 栈**：基线二进制（`git archive 21800e88` 构建的平台 + worker）。
  - **P 栈**：候选二进制 + **临时探针**（本节 §1 的计数器），只用于读数，不进最终候选。
  - **C 栈**：候选干净树重建（无探针），用于核对「探针没有改变分类」。
- 探针必须在 `git status` 清零后重建最终候选；记录 `vcs.modified=false`。

## 1. 分支计数器（P 栈）

在下列位置加原子计数（临时文件，测前移除；打包方式沿用 R46–R50 的 `probe-*.go` 做法）：

| 计数键 | 插入点 | 语义 |
|---|---|---|
| `cls`（按类名分键） | `sql_failure.go:127` 前（`classifySQLFailure` 的返回值 + 证据方向） | 分类器给出的类 |
| `branch.upstream_rejected` | `gateway_sessions.go:808-810` | 「已证明拒绝但未分类」分支 |
| `branch.upstream_unavailable` | `gateway_sessions.go:811` | 无证明且未分类 |
| `branch.unknown` | `gateway_sessions.go:759` | `gateway.unknown`（502 + 隔离） |
| `codec.has_completed` / `codec.completed` | `sql_upstream_codec.go:378`（`sqlWorkerFailureFromReply(hasCompleted, completed, …)` 调用点之前） | 平台解码到的证据 |

读数方式：进程退出时打印一行 JSON，或在 `/v1/metrics` 临时加一个 `r81_probe` 键。
**不得**写进 audit、不得写 durable。

## 2. 断言

### G0-1 分支搬迁（每个类 N 条）

| 类 | B 栈（基线） | C 栈（候选） |
|---|---|---|
| C1 | `branch.upstream_rejected` = N，`branch.unknown` = 0 | `cls.sqlFailureRefused` = N，`branch.upstream_rejected` = 0 |
| C2 | 同 C1 | 同 C1 |
| C3 | 基线已是 503：`cls.sqlFailureRefused` = N（对照臂，证明仪器有效） | 同基线 |
| C4 | `branch.unknown` = N，`codec.has_completed` = 0 | `cls.sqlFailureRefused` = N，`codec.has_completed` = N、`codec.completed` = 0 |
| N2 | `branch.upstream_rejected` = N | 同基线（不变） |
| CX-10（close） | `branch.unknown` = N，`codec.has_completed` = 0 | **同基线**（R9 语义不变；若这里变了判 FAIL） |

判据：**每条请求恰落入一个分支**（所有键之和 = 请求数），且 B→C 的迁移只发生在
C1/C2/C4 三类上。

### G0-2 worker 原始证据

在 worker 级用例（`tests/statement_worker.rs`）直接读 HTTP body：

- `FetchReadCursor`（无 cursor）在候选上必须含 `"execution_completed":false`；
  基线上该字段必须缺失（同一条用例，两个二进制，两种结论）。
- `Statement`（未知 session）在两版上都含 `"execution_completed":false`。
- `CloseSession`（未知 session）在两版上都**不含**该字段。
- 输出逐字节保存在 `gate0/worker-replies/` 下（按用例 id 命名）。

### G0-3 关掉改动（旧二进制对照）

- 同一 harness、同一 fixture、同一端口分配规则，B 栈跑一遍、C 栈跑一遍。
- 断言：C1/C2 从 `502 upstream_rejected` 变 `503 sql_unavailable`；C4 从
  `502 outcome_unknown + 隔离` 变 `503 + 不隔离`；N1/N2/CX-10 完全不变。
- 断言：B 栈在 C4 之后 `state.json` 出现 `state=quarantined`，C 栈不出现。
- 断言：B 栈在 C4 之后 `verify_no_unresolved_operations` 失败，C 栈通过。

### G0-4 变异对照（证明改动是承重的）

| 变异 | 期望 |
|---|---|
| 删除 `sql_failure.go` 新增的两条短语 | Go 用例 `TestSQLFailureClassification` 的 C1/C2 行变红；`TestGatewaySQLFailureMapping` 的 C1/C2 行变红 |
| 删除 `lane.rs::fetch_read_cursor` 的 evidence 映射 | Rust 用例（见 adversarial.md 的 R-C4）变红，且失败信息必须是「execution_completed 缺失」 |
| 把 `sqlWorkerFailure` 的证据门（`sql_failure.go:118-122`）暂时去掉 | N1/CX-7 必须变红（未证明的回复被降级），证明门是安全边界 |

每次变异后必须还原，并用 `git status --porcelain` + 文件 sha256 证明工作区回到 HEAD。

### G0-5 无新增 durable 写入

- 同一拒绝序列（5 × C4）：B 栈与 C 栈的 audit 记录条数相等；journal appends 相等。
- 若 C4 修复后 settlement 早退使 journal 记录减少，必须逐条给出 `state.json` 差异并解释
  （预期：修复前写一条 quarantined 记录，修复后不写）。
- 拒绝路径的 fsync 次数不得增加。

### G0-6 协议字段清单

见 `criteria.json` 的 `gate0.requirements.f_protocol_field_inventory`，落盘为
`gate0/field-inventory-native.json` 与 `gate0/field-inventory-hrana.json`。

## 3. 结论格式

`gate0-results.json`：`{ "item": "G0-1", "pass": true, "evidence": "…", "counts": {…}, "deviations": [] }`。
任何一项 pass=false ⇒ 不得进入对抗矩阵；先修或先按判据记 FAIL。

## 4. to_confirm（需运行时确认，冻结时无法闭合）

下列六项在冻结时**没有**运行时证据，无法靠代码阅读关闭。它们必须保持为 `to_confirm`：
不得静默删除、不得改写成「已确认」、不得作为任何 PASS 结论的前提被绕过。每项写清
「为什么静态不可闭合 / 怎么闭合 / 闭合不了怎么办」。

| # | 待确认项 | 为什么冻结时不可闭合 | 闭合方式 | 闭合不了时的处置 |
|---|---|---|---|---|
| 1 | C2 的 E2E 能否**确定性**产生 `worker session closing` | 该文本要求「会话已进入 closing，且同一 upstream id 上还有第二次调用」；`PERI_DEFERRED_SESSION_CLOSE=0` 只让 close 同步，不能保证在 close 期间插入第二个请求。窗口依赖 worker 侧 `Entry::begin`（`session_entry.rs:194`）与 `start_close` 的相对时序 | protocol.md §3 的 C2 行：连跑 5 次；命中即记 E2E，未命中即降级 | 降级为 worker 级用例（`SessionLane` 关闭后立刻 `Statement`），写进 `deviations.md`；worker 级必须抓到原始 JSON 的 `execution_completed=false` |
| 2 | C5 的 E2E 构造（`close_read_cursor` 前置拒绝） | 需要「会话在 worker 侧被撤销/quarantine，但平台仍持有它」的稳定窗口；R80 已记录该窗口存在竞态（语句路径常先被平台 sweep 变成 C1） | 若 R81 实现 C5：同 C4 的构造 + worker 侧撤销；否则按 CX-5 钉住现状 | 标 `UNVERIFIED`，只保留 worker 级用例，写进 `known_gaps`；不得把「构造不出」当作 PASS |
| 3 | `fetch_read_cursor` 中途是否还有**第三种**错误出口（既非 `Settled` 也非 `UnsettledSqlOutcome`） | 本轮只包住 step 之前的整段；step 中与 step 后的错误由 `lane.rs:496-503` 决定，而 `lane.rs:461` 的 `finish_call` 还可能返回未经 `deadline.evidence.failure` 的错误。是否存在「已 step 但既不能证明回滚也不能证明未决」的路径，静态上无法穷举 | 在 `src/session/evidence/tests.rs` 或 lane 内联测试里做「step 前失败 → NotExecuted；step 后失败 → Settled/Unsettled」对照，并在 Gate 0 记录实际观察到的事件类型 | 记录为未闭合的 `to_confirm`，写进 `known_gaps`；不得据此宣称「只读 cursor 页永不会隔离」 |
| 4 | 陈旧会话的 503 循环实际持续多久（idle 上限 / close 路径） | 需要真实计时观测：平台会话在 worker 已不认识它之后还能存活多久；宿主与配额不同则结果不同 | 在 CX-1 之后保持会话空闲，按 idle 上限计时，记录「最后一次 503 → 会话被回收」的墙钟与触发者 | 记 `known_gap`（见 `criteria.json` 的 `verdict.known_gap_boundary`）；不宣称自动回收 |
| 5 | C4 之后**立刻 SIGKILL 平台**再重启的门结论 | CR-1 只覆盖「C4 之后正常停机」。缺少 quarantined 记录后，重启门是否仍按 pending-open 规则判定，需要真实崩溃 | 跑 CX-4 的拒绝序列 → SIGKILL → 按同一配置重启 → 记录 `verify_no_unresolved_operations` 与 409/200 | 标 `UNVERIFIED`；不得用 CR-1 的结论代替 |
| 6 | 官方 Hrana 客户端对 `upstream_rejected` → `sql_unavailable` 的渲染行为 | 本轮不改 code 词表，但拒绝码的名字变了；官方 JS/Python 客户端如何渲染不认识的 code 需要真实客户端 | 用官方 JS 客户端跑 C1/C2/C4 的 Hrana 变体，记录客户端异常类型与 message | 记 `to_confirm` 未闭合；不得据此宣称 Hrana 兼容性变化（E1 known-gap 相邻） |

这六项**不阻塞** Gate 0 的分支计数与证据断言（G0-1…G0-6 可以在没有它们的情况下完成），但会
限制最终结论的强度：未闭合项必须在报告里逐条列出，且不得被写成 PASS 的一部分。
