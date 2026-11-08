# R81 分类矩阵对抗用例

每条用例给出：注入方式（确定性）、期望 HTTP 状态、期望证据字段、期望审计 outcome、
期望**不隔离**、期望资源归零、以及「若失败如何判定」。

分层：
- **Go 层**（`prototypes/v1/platform/*_test.go`）：用 `httptest` 假 worker 精确控制回复体，
  断言分类与持久记录；这是分类规则的权威回归。
- **Rust 层**（`prototypes/v1/tests/statement_worker.rs`）：断言 worker 原始 JSON 的证据字段。
- **E2E**（真实栈）：断言客户端可见契约 + 审计 + state.json + clean stop。

三层必须给出同一结论；若不一致，以「客户端可见契约」为准并记为 FAIL。

> 六项「需运行时确认」统一列在 `gate0.md` §4 的 `to_confirm` 表里（C2/C5 的 E2E 可构造性、
> `fetch_read_cursor` 的第三出口、陈旧会话 503 循环时长、C4 后 SIGKILL 重启门、官方 Hrana
> 客户端渲染）。它们不得被静默删除，也不得被改写成「已确认」。

## 通用断言块（每个正向用例都套用）

> 记 `R` = 响应体，`S` = run dir 的 `platform/state.json`。

- 状态：`R.status == 503`，`R.error.code == "sql_unavailable"`。
- 证据：`R.error.execution_completed == false`；`R.error.may_have_committed == false`。
- 字段集：`keys(R.error) == {code,message,execution_completed,may_have_committed}`
  （不得出现 `possible_commit`、`operation_id`、`stage`、`rpc_observation`）。
- 审计：该 `request_id` 的审计行 `outcome == "sql_unavailable"`，`action` 与用例一致。
- 记录：`S` 中该 `request_id` 相关记录为 `terminal` + `business_outcome == "not_executed"`
  （或 C4/C5 的「无记录」），`may_have_committed == false`。
- 不隔离：`S` 中不存在 `state == "quarantined"` 且与本库相关的记录；
  `/v1/metrics` 的 `unknown_held_permits == 0`、`rejection_reasons_total.quarantine` 增量为 0。
- 会话：会话未被 `poisoned`（同会话下一条成功请求返回 200，且不触发 `database_isolated`）。
- 资源：`active_permits == 0`；`session_seats` 在客户端 close 后归零；worker 侧 sessions 归零。
- 重启：`verify_no_unresolved_operations` 通过；正常 stop 的 `launcher-stop.json` 为 clean
  （C1 的 worker 重启构造除外，见 CX-1 备注）。
- Hrana 变体：`step_error.code == "sql_unavailable"`、`outcome_unknown == false`、
  `partial_execution_possible == false`、`possible_commit == false`、`execution_proven == false`、
  `retry_allowed == false`；整包不得出现 `type == "error"`。

## CX-1 `unknown worker session`（语句路径，E2E + Go 层）

- 注入：见 protocol.md §3。Go 层注入回复体
  `{"ok":false,"error":"SQL execution not entered: unknown worker session","execution_completed":false}`。
- 期望：见通用断言块。
- 若失败：
  - 仍是 502 `upstream_rejected` ⇒ 短语未进表或位置被更早短语吃掉（检查 `sql_failure.go:35-88` 顺序）；
  - 变成 502 `outcome_unknown` ⇒ 证据丢了（检查 `sql_upstream_codec.go:347-379`）；
  - 出现隔离 ⇒ `upstreamFailure` 走了 `gateway.unknown`，说明 `failure.Ambiguous` 为真。
- 备注：E2E 用「重启 worker」构造时 `launcher-stop` 会 unclean（无 owned-stop proof），
  该条只断言分类、不隔离与资源归零，**不**断言 clean stop；这必须在记录里写明。

## CX-2 `worker session closing` / `worker session already closed`

- 注入：优先 E2E（close 后进行中的第二个请求）；构造不出则 worker 级：
  `SessionLane` 关闭后立刻 `Statement`，或直接对已 close 的 entry 发 `Statement`。
- 期望：同 CX-1；另断言 worker 侧 `sessions == 0`，`session_seats` 归零。
- 若失败：文本不在表内 ⇒ 仍 502 `upstream_rejected`；证据缺失 ⇒ 变成 502 `outcome_unknown` + 隔离。
- E2E 可构造性见 `gate0.md` §4 `to_confirm` 第 1 项。

## CX-3 `local ownership revoked or detached`（open 路径，钉住已有正确行为）

- 注入：对已 revoke 的库 `/v1/sql/open`。
- 期望：503 `sql_unavailable` + `execution_completed=false` + `may_have_committed=false` + 不隔离。
- 若失败：从 503 变 502 ⇒ 短语表被改坏或证据路径变化（open 的证据来自 `runtime.rs:157-168`）。

## CX-4 只读 cursor 页请求无 cursor（本轮主缺陷）

- 注入：正常 open 会话（无 cursor）→ `POST /v1/sql/cursor/fetch {"session":…,"max_rows":256,"write_cursor":false}`。
  连跑 5 次，5 次都必须 503。
- 期望：通用断言块；额外：
  - `S` 中**没有**该请求的 operation 记录（`nonCommittingOperation` 已知结局早退）；
  - `verify_no_unresolved_operations` 通过（基线二进制同序列必须失败）；
  - 随后同会话 `/v1/sql/statement` 返回 200（会话未被 poison）。
- 若失败：
  - 仍 502 `outcome_unknown` + `possible_commit=true` ⇒ worker 证据没补上（查 `lane.rs:442-462`）；
  - 变 503 但仍有 `quarantined` 记录 ⇒ 记录写入路径未走早退；
  - 变 503 但会话被 poison ⇒ `gateway.unknown` 仍被调用。
- Hrana 变体：`open_cursor` → `close` → `fetch`，断言 `step_error.code=sql_unavailable` 且流不 abort。

## CX-5 只读 cursor close 的前置拒绝（次级，若实现）

- 注入：worker 侧会话被撤销/quarantine 后 `POST /v1/sql/cursor/close`。
- 期望：同 CX-4。
- 若实现不含 `close_read_cursor`：本条改为「钉住现状」，期望 502 `outcome_unknown` + 隔离，
  并在 `known_gaps` 写明原因（本轮未覆盖的同族缺口）。
- 构造可失败，处置见 `gate0.md` §4 `to_confirm` 第 2 项。

## CX-6 （反向）真正可能已提交的未知

- 注入：语句在途 SIGKILL worker（或 Go 层注入 `testRPCError(false,false,SQLRPCError{Ambiguous:true})`）。
- 期望：**必须** 502 `outcome_unknown`；`error.execution_completed` **缺失**；
  `error.may_have_committed == true`；`error.possible_commit == true`；
  `error.operation_id` 与 `stage` 出现；`S` 中记录 `state=quarantined`、`may_have_committed=true`；
  后续 `/v1/sql/open` 返回 409 `database_isolated`；`unknown_held_permits == 1`。
- 若失败：任何一项变成「确定拒绝」（503 / `execution_completed=false` / `may_have_committed=false`）
  ⇒ **判 FAIL 且不得合入**：这是把可能已提交的写报成可安全重试。

## CX-7 （反向）`Fenced lease unavailable` 证据缺失

- 注入：Go 层注入 `{"ok":false,"error":"SQL execution not entered: Fenced lease unavailable"}`
  **不带** `execution_completed`（即 R78 缺陷 A 的形态）。
- 期望：仍 502 `outcome_unknown` + 隔离。该文本**在**短语表内（`sql_failure.go:79`），
  但因为无证据，`sqlWorkerFailure` 必须返回 found=false。
- 若失败：变 503 ⇒ 证据门被绕过，判 FAIL（这是本轮最重要的安全回归）。

## CX-8 （反向）未分类的已证明拒绝

- 注入：`{"ok":false,"error":"SQL execution not entered: private unclassified refusal","execution_completed":false}`。
- 期望：502 `upstream_rejected` + `execution_completed=false` + `may_have_committed=false` + 不隔离。
  Hrana：step_error `upstream_rejected`、`outcome_unknown=false`。
- 若失败：变 503 或变 unknown ⇒ 保守回退被破坏。

## CX-9 只读 cursor 页请求在 worker 不认识会话时

- 注入：worker 重启后（平台会话仍在）发 `cursor/fetch`。
- 期望：503（走 C1 短语），断言同 CX-1；顺带证明 C4 与 C1 在同一路径上一致。

## CX-10 （R9 回归）关闭一个 worker 从未签发的会话

- 注入：worker 重启后立刻 `POST /v1/sql/close`。
- 期望：**502 `outcome_unknown`**，`error.execution_completed` **缺失**，隔离成立
  （close 失败仍是未知，R9 明确保留）。
- 若失败：变 503 ⇒ 新增短语把 close 一起降级了。判 FAIL：`CloseSession` 不在
  `server.rs:515-557` 的 `prepared` 分支内（该 match 以 `_ => {}` 收尾），失败发生在 dispatch，
  因此不带 `execution_completed`；`server.rs:568` 只在 Cleanup lane 选择处按 `sessions.known`
  判断。如果 close 变成 503，说明 `NotExecuted` 包装层被错误扩大。

## Rust 层用例清单（与上面一一对应）

| id | 位置 | 断言 |
|---|---|---|
| R-C1 | `tests/statement_worker.rs` | `Statement` 用未签发 session → `ok=false`、`execution_completed==false`、error 含 `unknown worker session` |
| R-C2 | `tests/statement_worker.rs` | 已 close 的 session 再 `Statement` → `execution_completed==false`，文本命中 closing/already closed 之一 |
| R-C4 | `tests/statement_worker.rs` | `FetchReadCursor` 无 cursor → `execution_completed==false`、error 含 `read cursor not open` |
| R-CX10 | `tests/statement_worker.rs` | `CloseSession` 未签发 session → **无** `execution_completed`（R9 既有用例必须保持绿） |
| R-N1 | `src/worker_rpc/dispatch.rs` 既有单测 | `an_unsettled_outcome_keeps_its_ambiguity_after_the_wrapper` 保持绿 |
| R-mut | 同上 | 删掉 `lane.rs` 的 evidence 映射后 R-C4 必须红 |

## 通过标准

- CX-1 … CX-5（实现范围内）全绿，CX-6/CX-7/CX-8/CX-10 的反向断言全绿，CX-9 绿。
- 每条用例的原始输出落 `adversarial/` 下按用例 id 建的子目录，并在 `adversarial-results.json`
  里给出 `{id, pass, evidence, counts}`。
- 任一字面期望未达 ⇒ 该条 PARTIAL/FAIL，**不得**事后降级为报告项（见 `criteria.json` 的
  `verdict`）；验证者的 FAIL 不得由协调者单方推翻。
