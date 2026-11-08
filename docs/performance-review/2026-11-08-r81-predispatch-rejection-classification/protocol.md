# R81 测量协议：分类修复的确定性验证（无性能主指标）

本协议与 `criteria.json` 同次提交、先于任何一条用例执行。任何偏离写进 `deviations.md`
并在结论里显式降级；不得事后调整样本量、构造方式或把判据降级为报告项。

## 1. 性质与范围

- 本轮**没有性能主指标**。不跑 F1/L1/B1/H1/X1/W1/SOAK，不算 trimmed mean，不出 retention。
- 本轮的唯一度量是**分类矩阵的字面一致性**：每个拒绝类的 HTTP 状态、code、证据字段、
  审计 outcome、耐久记录、隔离与资源归零。
- 一切「快/慢」都不作结论。Gate 0 若开诊断，绝对数字不得外引。

## 2. 环境与身份

| 项 | 值 |
|---|---|
| 宿主 | macOS arm64（记录 `uname -srm`、`load average`、可用磁盘） |
| 运行镜像 | `ghcr.io/konghayao/peri-loom:v1.2.8`（或冻结时的最新 tag），记录 `docker image inspect --format '{{.Id}}'` |
| 平台二进制 | 基线 = `git archive 21800e88` 构建；候选 = 分支 HEAD 干净树构建。两侧都 `CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -trimpath ./cmd/peri-platform`，记录 sha256 与 `go version -m` 的 `vcs.revision`/`vcs.modified`（`vcs.modified=false` 是硬要求） |
| worker 二进制 | 基线 = `git archive 21800e88` + `rust:1.98-bookworm` `cargo build --release --locked`；候选同法从分支构建。记录 sha256 |
| launcher | 仓库内 `prototypes/v1/platform/dev.py`，**本轮不改**；记录 sha256 并断言等于 `base_commit` 的版本 |
| fixture | 沿用 `092c2ad7…`（201 threads / 8,625 messages / 20,177,069 chars）；只用于 cursor 与写路径用例，其余用例不需要数据 |
| 配额 | 平台默认值，不放宽：`max_sessions=16`、`max_concurrent=100`、`requests_per_second=500`、`max_result_bytes=4MiB`、`max_sql_bytes=65536` |
| TLS | 关闭（127.0.0.1 本地栈，与 R73/R74/R80 一致） |
| 观测器 | **全关**：`PERI_DIAG_*`、`PERI_NATIVE_GATE_TRACE`、`PERI_DURABILITY_OBSERVER`、`--sql-open-observer` 一律不设。Gate 0 例外，且只在 Gate 0 栈开启 |
| 端口/卷 | 每条用例独立 run dir + 全新卷 + 独占端口；禁止复用（R80 用 21800–21815，本轮建议 21900–21919 并记录实际值） |

同一平台的**两侧二进制不同**是硬要求（本轮对照靠二进制，不靠开关）。每条用例的
`leg.txt` 必须记录两侧 sha256 并断言与冻结记录一致。

## 3. 拒绝类的确定性构造与样本数

「确定性」= 不靠竞态、不靠计时窗口。除非表格明确写「竞态」，每条用例连跑 5 次都必须同结果。

| 类 | 构造 | 每轮样本数 | 备注 |
|---|---|---|---|
| C1 `unknown worker session`（E2E） | 平台会话建立后**重启该 worker 进程**（复用 R80 `verification/scripts/restart_worker.sh` 的 argv 复现方式，复制到本轮证据目录，不改 R80 文件），平台仍持有已失效的 upstream session id，下一条 `statement` 命中 `unknown worker session` | 5 | 直接重启的 worker 没有 owned-stop proof，`launcher-stop` 会 unclean（R80 deviations §2 已记录）；本条**不**用 clean stop 作判据，改用分类 + 不隔离 + 资源归零 |
| C1（Go 层） | `httptest` 假 worker 返回 `{"ok":false,"error":"SQL execution not entered: unknown worker session","execution_completed":false}` | 1 个表驱动用例 | 与 E2E 同一断言集，两层一致才算过 |
| C2 `worker session closing` | 平台侧先发 close（deferred close 关闭，`PERI_DEFERRED_SESSION_CLOSE=0` 使 close 同步），随后用同一 upstream id 发 statement（R80 记录的 sweep/退役窗口）。若 5 次都不出现该文本，**降级为 worker 级用例**并记录「E2E 不可确定性构造」 | 5 或 worker 级 1 | 允许的降级必须写进 deviations，且 worker 级必须抓到原始 JSON 的 `execution_completed=false` |
| C3 `local ownership revoked or detached` | ①`/v1/sql/open` 对一个已被 authority revoke 的库（复用 R80 的 revoke 调用方式，period 与本轮无关，因为我们只测 open 路径）；②Rust 层 `tests/statement_worker.rs` 的 fenced 会话打开用例 | 5 / 1 | open 路径是 C3 的主要可观测面 |
| C4 `read cursor not open`（E2E） | 开一个正常会话（不 open cursor），直接 `POST /v1/sql/cursor/fetch` `{"session":…,"max_rows":256,"write_cursor":false}` | 5 | 这是 R80 非计划发现的原样复现 |
| C4（Hrana） | `HranaClient` 发一个 `open_cursor` 后立刻 `close`（或压根不 open），再发 `fetch`，观测 `step_error` 的 code | 5 | 断言 code=sql_unavailable 且流不 abort |
| C5 `close_read_cursor` 前置拒绝 | 会话被 worker 侧 quarantine/撤销后发 `cursor/close`（若构造不出，标 UNVERIFIED 并只保留 worker 级） | 5 | 若 R81 不实现 C5，本条改为「钉住现状」 |
| N2 未分类拒绝 | `httptest` 返回 `SQL execution not entered: private unclassified refusal` | 1 | 必须仍是 502 upstream_rejected |
| N1 真正的未知（E2E） | 语句在途时 SIGKILL worker（或用 `PERI_DEFERRED_SESSION_CLOSE=0` 下的一次写 + 连接中断），使平台拿到缺失 `execution_completed` 的回复 | 3 | 若 E2E 不稳定，允许改用 Go 层未证明回复 + R79 的 `TestGatewayUnsettledFenceReplyStaysUnknownAndIsolates` 作主证据，E2E 记 UNVERIFIED |
| CX-10 关闭未知会话 | `POST /v1/sql/close` 一个 platform 认为存活、worker 从未签发的会话（重启 worker 后立即 close） | 3 | 断言 502 outcome_unknown + 无 execution_completed + 隔离（R9 语义不得变） |

每条用例必须给出 `request_id`（固定、可枚举），以便在审计与平台日志里逐条对齐，
**不允许**用「日志里有几行」代替「第 N 条请求落到哪个分支」。

## 4. 证据采集口径

每条用例落盘以下文件，字段名与生产实现一一对应：

1. `response.json`：原始 HTTP status + body（**不脱敏 error.message**，平台 message 是合同文本；
   若 body 含 token 则按 CLAUDE.md 规则替换为 `Bearer <REDACTED>`）。
   逐条记录 `error.code`、`error.execution_completed`（是否出现 + 值）、
   `error.may_have_committed`（出现 + 值）、`error.possible_commit`（出现 + 值）、
   `error.operation_id`/`stage`（是否出现）、`error.rpc_observation`（是否出现）。
2. `platform.log`：本次请求对应的
   `SQL worker failure: code=… status=… executed=… rejected=… worker_error=…`（`gateway_sessions.go:815`）
   与（若为 unknown）`SQL outcome unknown: request_id=… action=… stage=… rpc=… observation=…`
   （`gateway_sessions.go:796`）。**502 upstream_rejected 分支当前不打日志**，这一点必须在
   deviations 里写明；Gate 0 用临时探针补计数（见 §3 gate0.md），E2E 以 HTTP 响应为准。
3. `audit.jsonl`（从 run dir 的审计段抽取本次 request_id 的行）：断言 `action` 与 `outcome`。
   期望 `outcome` = `sql_unavailable`（C1–C5）或 `upstream_rejected`（N2）或 `outcome_unknown`（N1/CX-10）。
4. `metrics-before.json` / `metrics-after.json`：`/v1/metrics` 前后快照，取
   `active_permits`、`unknown_held_permits`、`session_seats`、`rejected_requests_total`、
   `rejection_reasons_total`。注意语义：`rejection_reasons_total` 只统计命名了拒绝层的拒绝
   （`admission.go:44-45`、`metrics.go:52-54`），`sql_unavailable` 走 `rejectionNone`，
   因此**不得**用它当 503 的计数来源；503 的计数以 HTTP 响应逐条为准。
5. `state.json` 摘要：`operations[*]` 中与本轮 request_id 相关的记录，断言
   `state`/`business_outcome`/`may_have_committed`/`execution_proven`/`ambiguous`。
6. `launcher-stop.json`：`outcome`、`stages[].exit_code`、`unresolved_operations`；
   并单独跑 `dev.py` 的 `verify_no_unresolved_operations`（`dev.py:756`）记录其结论。
7. `worker.json`（可选）：worker 侧 `/control` 的 sessions/cleanup 计数，用于 C2/C4 的
   「worker 会话归零」断言。

## 5. 顺序与停止条件

- 顺序：Gate 0 → 对抗矩阵（先正向 C1/C2/C3/C4/C5，再反向 CX-6/CX-7/CX-8/CX-10）→ 重启一致性（CR-1..CR-3）。
- 每条用例之间留 ≥2 s（配额桶回填、宿主回写落定），全部串行。
- 停止条件：任一字面期望不达即停该组并记录 PARTIAL/FAIL 判词；**不得**通过重跑或换构造把
  不达改写成报告项（见 `criteria.json` 的 `verdict`）。
- 允许的一次补跑：仅当因 void 条件（429、观测器误开、二进制 sha 不符、卷复用）导致某条用例作废时，
  使用同参数、同顺序补跑一次；作废样本全部保留。

## 6. 反作弊条款

- 不得修改 fixture、配额、`dev.py` 白名单或容器来「让用例通过」；不得用 `git stash`/`reset`/`checkout`
  在测量中途切换二进制（每条用例独立 run dir，二进制 sha256 在开始与结束时各核一次）。
- 不得把已知缺口（C5 未实现、写 cursor 无 cursor、`worker session RPC already active`）写成「本轮 PASS」，
  它们只能出现在 `known_gaps`；`docs/performance-review/2026-11-06-p0-recovery-verification/` 是他人未跟踪
  证据树，**禁 add / 改 / 删**（R79 记录第 5 条）。

## 7. 协调者裁决与轮次边界

本节是冻结件的一部分：裁决在首条用例之前给出，之后不得以「范围解释」为名放宽或收紧。
草案 §8 的开放问题在这里逐条落定，编号沿用（Q1–Q5）。

### 7.1 §8-Q1 陈旧会话的 503 循环 —— 接受，记为 known_gap

`unknown worker session` 归 503 后，平台会话仍存活并持续返回 503，直到客户端 close 或 idle 过期。
本轮**接受**该行为，作为 `known_gap` 记录；**不**把会话标记为不可用（不改 `session.unusable` /
`session_moved`），**不**改会话生命周期，**不**新增 403 `invalid_session` 的触发条件。
依据：会话生命周期变更属另一条语义边界（CLAUDE.md 的会话绑定 placement 约定），且本轮判据
只覆盖分类；把可用性风险写进 known_gap 比顺带改生命周期更可审计。

### 7.2 §8-Q2 非提交动作的未知仍隔离 —— 本轮范围外，单列后续轮次，记 known_gap

`cursor_fetch`(read)、`describe`、`session_state` 都 provably 不能提交，但它们的 `outcome_unknown`
目前仍 `may_have_committed=true` 并隔离（`gateway_operations.go:321`），与 `open` 的豁免
（`:316-319`、`dev.py:775-784`）不一致。修它需要把 `result.committing` 的赋值
（`gateway_http.go:248`）提前到 settlement 之前，或给 `applyOperationOutcome` 加参数——属隔离状态机
的结构改动。**本轮不做**，单列后续轮次，并记 `known_gap`。
本轮 C4 的修复只覆盖「step 之前被拒」，因此不依赖这条豁免：它走的是「已证明未执行」，
不是「未决但不可能提交」。

### 7.3 §8-Q3 写游标无 cursor 仍 502 + 隔离 —— 并入 R82

`fetch_write_cursor` 无 cursor（`src/session/lane.rs:591`）与 `close_write_cursor`
（`lane.rs:660-686`，锁失败即 `UnsettledSqlOutcome`）在无 cursor 或锁失败时仍 502 + 隔离，与只读侧
同形但属写语义。**并入 R82，与 E1（HTTP v3 写 cursor abort 无可确认回滚证明）一起评审**；
本轮不做，记 `known_gap`。

注意边界：本节只涉及**写游标**。只读游标的 `close_read_cursor` 前置拒绝是 C5，仍在本轮范围内
（若实现，见 criteria.json 的 C5 与 adversarial.md 的 CX-5），两者不得混淆。

### 7.4 §8-Q4 轮次边界 —— R81 = 纯分类修复；R80 的 A/C/F 与 retention 顺延 R82

- R81 的唯一内容是分类修复：`performance`/`retention` 在 `criteria.json` 中 `applicable=false`，
  不跑 F1/L1/B1/H1/X1/W1/SOAK，不出 retention 公式，不做 A/B，不设性能回归门。
- R80 未跑的 A/C/F 三臂与 retention **顺延到 R82**，不在本轮补跑。
- 理由：同轮混入 Go 分类改动与 R80 候选重评会破坏归因——分类改动会改变失败路径的状态码与
  隔离副产物，而 A/C/F 关心的是成功路径的延迟与吞吐；两者混在同一轮里时，任何差异都无法
  归给分类改动还是 R80 候选，违反「轮次之间不混算」。
- `CLAUDE.md:4035-4038` 的 R81 指令包含「含 R80 未跑的性能 A/C/F 与 retention」；本次任务定义
  把 R81 限定为纯分类修复，因此该子句按本节顺延处理。若要同轮补跑，必须由用户重新裁决并
  重设判据（属范围扩张）。

### 7.5 §8-Q5 `worker session RPC already active` —— 维持 502 `upstream_rejected`

并发拒绝文本 `worker session RPC already active`（`session_entry.rs:195`）无证据、未分类，
**维持 502 `upstream_rejected`**，记 `known_gap`；**不**映射 409 `session_busy`。
理由：该文本的语义是「暂时忙」而不是「会话不存在」，归 503 会把并发冲突伪装成容量不足；
归 409 则需要新的证据路径与客户端语义。两者都超出纯分类修复，且会改变 SDK 的重试判断。

### 7.6 用户授权与耐久语义

- 本轮**无耐久语义变更**：不改耐久提交时点、审计链写入时点与顺序、隔离规则、配额与会话上限。
  分类修复只影响「已证明拒绝」的 status/code 与只读 cursor 页的证据字段。
- 会话级授权原文：

  > /perf-iteration 不用问我，你能自动执行，就自动执行，所有的能力都授权你执行

- 该授权覆盖执行与记录，**不**覆盖 7.1–7.5 的越界项（会话生命周期、隔离状态机、写游标语义、
  协议语义）；这些仍按各自裁决处理，不得借授权扩张范围。
