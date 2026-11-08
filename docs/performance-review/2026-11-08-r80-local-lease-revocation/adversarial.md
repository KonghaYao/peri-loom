# R80 对抗矩阵

每条用例都要给出：构造方式、精确动作、断言、期望的错误分类、证据文件。Rust 用例分三层：
单元（`src/ownership/runtime_tests.rs`）、runtime 级（`src/ownership/tests/session_validation_adversarial.rs`，
复用真实 `Authority` + `OwnershipAuthority`）、worker 级（`tests/statement_worker.rs`，复用
`remote::Fixture` + `WorkerServer`）。平台分类臂在 Go 侧。

## 通用约定

- 时间断言统一用 `interval=100 ms`，断言 ≤ 500 ms（= 2×interval + 300 ms），避免慢 CI。
- 环境变量是一次性读取（`OnceLock` 风格），因此**任何需要设置环境变量的用例必须用子进程**
  （沿用 `run_child` / `flag_child_probe` 的做法），否则会污染同一测试进程内的其它用例。
- 真实时钟不可靠时用 `FakeClock`（`tests/p4_runtime_helpers/clock_gate.rs`）；需要让本地 deadline
  到期时推进 FakeClock。

## AM-1 撤销（authority revoke）

- 构造：`Fixture::new(Writer, 60_000)` → `acquire` → `open_session` 读一行（N 行）→ authority
  `Revoke{ expected_epoch }`。
- 动作：`runtime.revalidate_leases()`（runtime 级）或等 watchdog（worker 级）。
- 断言：
  - `status().databases[].mode == Revoked`，`remaining_ttl_ms == 0`；
  - 同会话下一条 `SELECT` 报错，文本含 `local ownership revoked or detached`，且带
    `SqlEvidence::NotExecuted`（`downcast_ref::<SqlEvidence>() == Some(NotExecuted)`）；
  - `store.get/put`、新的 `database.session()` 同时被拒；
  - 重新 `acquire`（epoch+1）后可读。
- 期望分类：平台 503 `sql_unavailable`、`execution_completed=false`、`may_have_committed=false`、不隔离。
- 证据：`adversarial/AM-1.log`（子进程 stdout，含每步 marker）。

## AM-2 epoch 取代

- 构造：同 AM-1，但用 `Fixture::grant_next(2)`（或 `FencedFixture::supersede()`）把 epoch 2 授予另一个
  worker，**不发** revoke/drain。
- 断言：同 AM-1；并复用 R77T2 的 `visible=0`（旧会话在 fence 前提交的行对新 epoch 不可见）。
- 期望分类：同 AM-1。

## AM-3 续租竞争（不误撤销）

- 构造：`renew(sequence+1, ttl)` 只作用在 authority；worker 的本地 binding 仍旧（不调用
  `OwnershipCommand::RenewLease`）。
- 动作：`revalidate_leases()`。
- 断言：没有 `stop()`（用 gate/计数器断言 `mode` 仍 `Writer`、`generation` 不变）；随后 200 次读全部成功。

## AM-4 续租风暴

- 构造：period=50 ms；循环 20 次：authority renew → 立刻 `revalidate_leases()`。
- 断言：`revoked` 计数 0；无拒绝；会话数不变。

## AM-5 authority 不可达（不撤销）

- 构造：`AuthorityClient::new("http://127.0.0.1:9/", token)`（`runtime_tests.rs:86-96` 既有同形）或让
  authority 进程被 SIGKILL。
- 动作：`revalidate_leases()`（多次）。
- 断言：返回 Ok（不向上抛错）；`mode` 仍 `Writer`；会话可继续读；错误进独立 ledger，只打印一条
  `outcome=error`。
- 附加：把 FakeClock 推到 `deadline_ms` 之后，本地 `check()` 置 `Revoked`——这是**过期**路径，
  不是复核路径；日志必须能区分（`reason=expired` vs `outcome=revoked`）。

## AM-6 authority 重启

- 构造：SIGKILL authority → 重启（同 run-dir）。`authorized` 集合为空。
- 断言：`get_database_state` 返回 `Unauthorized database; no grant issued to worker in this authority term`
  → **不撤销**；控制面 ≤3 pass 内 re-grant → worker `acquire` → `generation` bump → 旧会话失败
  （`session_moved` 或本地 generation revoked）；无数据丢失；审计链连续。
- 注：这条只能在集成环境跑，标记为 `integration`，失败不阻断单元门（但必须记录）。

## AM-7 quarantine（已知残余缺口，钉住现状）

- 构造（仅 Rust，不可 E2E 稳定构造）：真实 `Authority` + `OwnershipAuthority`，对某库调用
  `authority.quarantine_database(&id)`（等价于 `authority_rpc/server.rs:905-910`、`:1194-1205` 的路径）。
- 断言（钉住现状）：`get_database_state` 返回错误文本含 `UnknownOutcome namespace blocked`；
  `revalidate_leases()` **不**撤销；同会话缓存读仍返回旧行。
- 要求：注释写明「这是 R80 未闭合的残余缺口；authority quarantine 不通知 worker，且按『失败不撤销』
  的规则本轮不处理」。任何改变该行为的新轮次必须更新此用例，而不是删掉它。

## AM-8 kill switch = 0（对照）

- 构造：子进程 `PERI_LEASE_REVALIDATE_INTERVAL_MS=0`，重复 AM-1。
- 断言：`mode` 仍 `Writer`；同会话 `SELECT` 返回 N 行（缺陷 B 原样复现）；`get_database_state` 调用 0。

## AM-9 会话回收与资源归零

- 构造：worker 级（`WorkerServer` 在跑），AM-1 后等 ≤500 ms。
- 断言：`sessions=0`；`session_seats=0`、`active_permits=0`、pending close=0；`cleanup` 无失败；
  `retirement_health` 无 `unproven`。

## AM-10 平台错误分类（Go）

- 构造：`httptest` 假 worker 回复：`{"ok":false,"error":"SQL execution not entered: local ownership
  revoked or detached","execution_completed":false}`（形体与 R79 分类臂一致）。
- 断言：HTTP **503**、`code=sql_unavailable`、`execution_completed=false`、`may_have_committed=false`；
  **不**出现 `outcome_unknown`；不写隔离记录；不进入 `operations/decision` 需求。
- 对照：`execution_completed` 缺失（unproven）时仍是 `outcome_unknown`（钉住缺陷 A 的边界，本轮不改）。

## AM-11 mid-cursor

- 构造：cursor 首页正常返回后，撤销 + 复核，再取下一页。
- 断言：拒绝之后不再交付任何行；流以错误帧终止（不是静默截断）；记录实际分类（503 或 Hrana error）；
  不隔离。

## AM-12 写路径不变（回归钉住）

- 构造：撤销 + 复核后执行 `INSERT`。
- 断言：派发前拒绝，`execution_completed=false`、503。
- 另：让失效恰好落在提交期（gate 卡住 `append_wal` 后撤销，再放行）→ 必须与 R77T3 记录的行为**完全一致**
  （unsettled ⇒ 平台 `outcome_unknown` + 既有隔离规则）。本轮不得改变该路径；若断言变化，说明改错了地方。

## 通过标准

- AM-1/2/3/4/5/8/9/10/11/12 全绿（AM-6 集成、AM-7 钉住）。
- 每条用例的原始输出落 `adversarial/`，并在 `adversarial-results.json` 里给出 {id, pass, evidence}。
