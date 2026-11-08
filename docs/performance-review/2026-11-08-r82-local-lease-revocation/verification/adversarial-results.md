# R82 对抗与崩溃恢复结果（逐项）

判据：`adversarial.md` + `criteria.json` 的 `correctness.adversarial_matrix` /
`correctness.crash_recovery`。每项写「期望（引自判据）/ 实测 / 判定 / 证据」。

结构化结果：`adversarial-results.json`。

## 汇总

| ID | 状态 | 一句话 |
|---|---|---|
| AM-1 | PARTIAL | 3 次尝试 1 次命中（60.2 ms，reason=redeemed，下一行 `revoked=1`）；命中时四元组与审计不变量全部成立；未命中时 409 `placement_unavailable` |
| AM-2 | PARTIAL | reason=superseded（96.1 ms）、旧会话不再服务；但 fence 前已 ack 的行在新 epoch 下 visible=1（判据写 0） |
| AM-3 | **PASS** | `a_renewal_that_the_worker_has_not_seen_does_not_invalidate` ok |
| AM-4 | **PASS** | `a_renewal_storm_does_not_invalidate` ok；E2E 观测到 0 次 409 session_moved |
| AM-5 | PARTIAL | 25 pass errors=25 / revoked=0 / pass_failed=0、deadline 前读 200；deadline 后 **502**（判据写 503） |
| AM-6 | PARTIAL | Unauthorized 不撤销有 E2E 证据（`authority operation rejected` → 无 revoked 行）；clean-restart 锚点测试通过；「重启后 binding=null + revalidate 无 stop」未直证 |
| AM-7 | **PASS** | `an_authority_quarantine_is_not_invalidated_and_is_recorded_as_an_open_gap` ok |
| AM-8 | **PASS** | trace 0 / gds 0 / mode=writer / 同会话 revoke 后仍 200/201 至 783 ms |
| AM-9 | PARTIAL | 全部命名信号已采集；`session_seats=1` 在 56.6 s 内未归零 |
| AM-10 | **PASS** | Go 单元两条文本映射与无证据 502 均通过（见下）；E2E 502 四元组一致 |
| AM-11 | PARTIAL | 首页 200/8625 行；revoke 后第二页 200 + 8625 行 + 0 error（re-grant 后新 cursor） |
| AM-12 | PARTIAL | Go 单元（提交期未知/隔离）通过；前半「撤销窗口内 INSERT」未构造 |
| CR-1 | **PASS** | 行恰好 1 份、链 454→464 连续、launcher unclean、verify pass |
| CR-1r | PARTIAL | recover exit 0；SQL disabled（无成功读）；2 个 backend 对象哈希变化 |
| CR-2 | UNVERIFIED | 未执行（时间），且 worker 不被 launcher 自动重启 |
| CR-3 | PARTIAL | unclean ✓；正常重启被门禁拒；recover 后重启成功但**无隔离** |
| CR-4 | PARTIAL | c/d ✓；a 由 worker-b 接管；b 未构造 revoke 前置；**CR-4e UNVERIFIED** |
| T1–T4 | **PASS** | 5 passed / 0 failed / 2 ignored（子进程探针） |

## AM-1 authority revoke — PARTIAL

- 期望：≤400 ms `outcome=revoked reason=redeemed`；下一条语句按 `classification_matrix`；
  worker `mode=revoked`/`ttl=0`/`generation+1`；`session_seats→0`、不隔离、无 `outcome_unknown`。
- 实测（s2b 命中）：60.2 ms 出现
  `level=warn event=lease_revalidation outcome=revoked database=local_default/demo reason=redeemed`；
  下一条语句 **502 `upstream_rejected`**、`execution_completed=false`、`may_have_committed=false`；
  journal 记录 `terminal / business_outcome=not_executed / execution_proven=false`；无隔离。
  下一个汇总行：`NATIVE_LEASE_REVALIDATE pass=260 interval_ms=50 polled=1 skipped=0 ok=0 revoked=1 mismatch=0 errors=0`。
  平台返回的 message 是固定文案 `worker rejected the statement before execution`
  （`sql_failure.go:152` 的默认分支），与 `unknown worker session` 行一致（KG-1）。
- 未命中（s2c/s2d）：worker 日志 `level=warn event=lease_revalidation outcome=error database=local_default/demo error=authority operation rejected`，
  复核按「失败不撤销」不撤销；客户端 85.3 / 90.9 ms 收到 409 `placement_unavailable`。
- 判定：字面断言 1/4 未稳定达成 → **PARTIAL**；安全不变量（不隔离、无 outcome_unknown、
  may_have_committed=false）全部成立。
- 证据：`adversarial/AM-1/revoke.json`、`gate0/evidence/g0-3-revoke.json`、`raw/s2b-worker-a-revoked.txt`。

## AM-2 epoch 取代 — PARTIAL

- 期望：`reason=superseded`；四元组按表；fence 前提交的行 `visible=0`；旧 worker 不再服务。
- 实测：`grant(worker-b, epoch 4, expected 3)` 后 **96.1 ms** 出现 `reason=superseded`；
  trace 行 `polled=1 ok=0 revoked=0 mismatch=1 errors=0`；下一条语句 502 `upstream_rejected`；
  在 epoch 5 提交并 ack 的行 `r82-am2-fence` 在 epoch 7 读回 **rows=1**（总数 202）⇒ `visible=1`。
- 判定：`reason` 与「旧会话不再服务」达成；`visible=0` 未达（且与「已 ack 写不丢」冲突）→ **PARTIAL**。
- 证据：`adversarial/AM-2/grant-supersede.json`、`adversarial/AM-2/visible.json`。

## AM-3 续租竞争 — PASS

- `cargo test --test lease_revalidation` → **10 passed / 0 failed**；
  `a_renewal_that_the_worker_has_not_seen_does_not_invalidate ... ok`。
- 证据：`adversarial/AM-3/lease-revalidation-tests.txt`。

## AM-4 续租风暴 — PASS

- 同一二进制：`a_renewal_storm_does_not_invalidate ... ok`。
- E2E 观测：本轮全部栈 409 `session_moved` = **0**（未命中该 void 条件）。
- 证据：`adversarial/AM-4/harness.txt`。

## AM-5 authority 不可达 — PARTIAL

- 期望：pass `errors>0` 且 `revoked=0`、每库一条 `outcome=error`、无 `pass_failed`；
  deadline 前读成功；deadline 到期后 **503 `sql_unavailable`** 且不是复核 revoked。
- 实测（SIGSTOP authority 4 s）：**25** 个 pass、`errors` 合计 **25**、`revoked=0`、
  `pass_failed=0`；ledger 打出 `outcome=error`；deadline 前读 **200/201**；
  33 s 后读 **502 `upstream_rejected`**（不是 503），全程 **0** 条 revalidation revoked 行。
- 判定：状态码期望（503）未达，其余达成且无撤销风暴 → **PARTIAL**。
- 证据：`adversarial/AM-5/authority-unreachable.json`。

## AM-6 authority 重启 / 接管四重门 — PARTIAL

- 期望：重启后 `GetDatabaseState` binding=null；`ValidateLease` 对旧 binding 报错；
  `revalidate_leases()` 返回 Ok 且无 `stop()`；clean-restart 语义未改。
- 实测：
  - clean-restart 锚点：`cargo test --test p4_remote startup_exclusive_dirty_reconciliation_and_clean_restart`
    → **1 passed**（`adversarial/AM-6/clean-restart-anchor.txt`）。
  - Unauthorized 不撤销：E2E 两次 revoke 后 `get_database_state` 返回
    `authority operation rejected`，复核不撤销（`errors=1`，无 revoked 行）。
  - 「重启 authority → binding=null → 复核无 stop」未直接构造（需新写 harness 用例，时间用尽）。
- 判定：**PARTIAL**（FAIL 条件均未触发，但直证缺失）。
- 证据：`adversarial/AM-6/`。

## AM-7 quarantine — PASS

- `cargo test --test lease_revalidation`：`an_authority_quarantine_is_not_invalidated_and_is_recorded_as_an_open_gap ... ok`。
- 证据：`adversarial/AM-3/lease-revalidation-tests.txt`（同一 target，同一 run）。

## AM-8 kill switch 精确回退 — PASS

- 期望：trace 0、`get_database_state` 0；mode 仍 Writer；同会话 SELECT 仍返回 N 行；与 base 一致。
- 实测（`interval=0`）：trace **0**、`get_database_state` **0**、`validate_lease` 5、revoked 行 **0**；
  revoke 后同会话连续 200/rows=201（37.0/60.5/88.3/119.2 ms…），**783.3 ms** 才 409
  `placement_unavailable`；worker mode 始终 `writer`（epoch 2→3 由控制面 re-grant）；
  与 worker-base 的 G0-5 对照（audit +60/60、appends +40/40、trace 0/0）一致。
- 证据：`adversarial/AM-8/interval-zero.json`。

## AM-9 会话回收与资源归零 — PARTIAL

| 信号 | 实测 |
|---|---|
| 平台 `session_seats` | **1**（600 ms 与 5 s 采样；s2d 的 56.6 s 轮询仍为 1） |
| 平台 `active_permits` / `unknown_held_permits` | 0 / 0 |
| `deferred_session_close` | pending 0、pending_max 0、maximum 256、per_database_maximum 4、enqueued/inline/failed/retried/unresolved/flushed 全 0 |
| `deferred_durability` | maximum **4096**、pending 0、pending_max 5、enqueued_total 20、inline_total **0** |
| worker `sessions` | 0 |
| worker `retirement` | available=true、retiring/quarantined/quarantine_tombstones/pending_statements/pending_io/retained_engines/retained_connections 全 0；native_instances=1、instances 长度 1（一致） |
| worker `ownership_failures` | 空数组 |

- 判定：全部信号已采集（没有 reporting gap），但 `session_seats=1` 在 2×interval+500 ms 之后仍非 0
  （且 56.6 s 内未归零）→ **PARTIAL**（`status_rule` 要求「全部为 0/空」才 PASS）。
- 注意：该次运行的 revoke 未命中撤销行，「AM-1 之后」的前置不严格成立。
- 证据：`adversarial/AM-1/revoke.json`、`gate0/evidence/g0-3-revoke.json`。

## AM-10 平台错误分类 — PASS（Go 单元 + E2E 四元组）

- E2E：`unknown worker session` 形态 → **502 `upstream_rejected`**，`execution_completed=false`、
  `may_have_committed=false`，journal `terminal/not_executed/execution_proven=false`。
- Go 单元：`gateway_fenced_write_evidence_test.go:63/64` 的两条钉子通过
  （`local ownership revoked or detached` → 503 `sql_unavailable`；
  `authority operation rejected` → 502 `upstream_rejected`），无 `execution_completed` 的回复
  仍是 502 `outcome_unknown`（`p6_verify_uncertain_test.go:95`）。
- 证据：`adversarial/AM-10/go-unit.txt`、`adversarial/AM-10/pins.txt`。

## AM-11 mid-cursor 失效 — PARTIAL

- 期望（唯一读法）：0 新行 + HTTP 200 + 流内 error 帧 + close 200 + 不隔离。
- 实测：首页 **200 / 8625 行 / 8628 帧 / baton**；revoke 成功；`invalidation_seen=true`；
  第二页 **200 / 8625 行 / 8628 帧 / errors=[]**（body 以新 baton 开头 → 平台重新执行了 cursor）；
  cursor close **200**；`open_after` 200；无隔离、无 `outcome_unknown`。
- 原因：第二页请求落在控制面 re-grant 之后（demo2 epoch 2→6），是合法的新查询，
  不是撤销前的缓存行，也不是静默截断。
- 判定：部分字面断言未达、安全不变量未破 → **PARTIAL**。
- 证据：`adversarial/AM-11/cursor.json`。

## AM-12 写路径不变 — PARTIAL

- 前半（E2E）：撤销窗口只有 60–85 ms，未能在窗口内发 INSERT；s2b 在 600 ms 后用旧 session
  发 INSERT 得到 **409 `session_moved`**（re-grant 已发生，不属于 classification_matrix 的两种形态）。
- 后半（Go 单元）：`TestP6VerifyActualNativeReplyLostEOFHoldsPermit` 与
  `TestGatewayUnsettledFenceReplyStaysUnknownAndIsolates` 通过（502 `outcome_unknown` +
  既有隔离规则不变）。
- diff 不触及 Go 生产代码：`identity.platform_novcs_equivalence`（两侧平台去 VCS stamping 后
  逐字节相同）。
- 判定：**PARTIAL**。
- 证据：`adversarial/AM-12/`、`adversarial/AM-10/go-unit.txt`。

## CR-1 已 ack 写跨 worker 崩溃 — PASS

- 构造：`INSERT r82-cr1` → 200/ok、读回 1；close 200/ok；`SIGKILL worker-a`。
- 实测：崩溃后读 **200 / rows=1**（控制面 re-grant 到 worker-b，服务未中断）；
  审计链 **454→464**、sequence 连续、`head_equals_tail=true`；
  `launcher-stop.json` = **unclean / `worker-a exited without a clean proof`**；
  `verify_no_unresolved_operations` = **pass**（会话已关闭，256 条 operations 全 terminal）；
  `recovery-inspect` exit 0、journal 888 条 verified。
- 证据：`crash-recovery/CR-1/kill.json`、`launcher-stop.json`、`verify-unresolved.json`。

## CR-1r `--recover` 受支持路径 — PARTIAL

- 实测：`dev.py --recover` **exit 0**、ready 0.51 s；服务为 recovery 模式（`sql: disabled`），
  读返回 503 `sql_unavailable`（`recovery: true`）；launcher-stop **clean**；
  审计链连续；**2 个 backend 对象哈希变化**（`backend/c3d5c072….obj`、`backend/29a6dafa….obj`），
  无文件被删除。
- 判定：exit/stop/链 ✓；「一次成功读」不可达（SQL 关闭是设计）；marker 哈希不变未达 → **PARTIAL**。
- 证据：`crash-recovery/CR-1r/recover.json`。

## CR-2 撤销后的本地状态不得跨 worker 重启复活 — UNVERIFIED

- 未执行（时间用尽）。且 worker SIGKILL 后 launcher 不自动重启 worker（CR-1/CR-4 实测由另一
  worker 接管），正常重启被 dirty 门禁拒绝（CR-3 实测），因此「重启后、re-grant 之前」的窗口
  需要额外设计。
- 证据：`crash-recovery/CR-2/`（空）。

## CR-3 revoke 之后、复核之前平台崩溃 — PARTIAL

- 构造：revoke 后 20 ms `SIGKILL platform`。
- 实测：launcher-stop **unclean / `platform exited without a clean proof`**；
  正常重启被拒（`interrupted startup may have changed state; operator recovery required … run --recover`）；
  `--recover` exit 0（SQL disabled）；recover 后正常重启 **成功**（ready 1.63 s），
  读 **200 / 201 行**、**无隔离**；marker 两个对象哈希变化。
- 判定：**PARTIAL** —— 构造未留下 pending open，因此没有触发启动隔离；
  判据 redefinition 的前提未被本构造满足。
- 证据：`crash-recovery/CR-3/platform-kill.json`、`restart-attempts.json`、`recover.json`、`restart2.json`。

## CR-4 复核 pass 期间的 worker 崩溃 — PARTIAL

- 构造：`period=50` 窗口内 `SIGKILL worker-a`。
- 实测：崩溃后读 200/201（worker-b 接管）；launcher-stop **unclean /
  `platform exited without a clean proof; worker-a exited without a clean proof`**；
  审计链 454→462 连续、head==tail。
- 判定：CR-4c/4d ✓；CR-4a 的字面「重启后 worker 能起来」未发生（是另一 worker 接管）；
  CR-4b 未构造 revoke 前置；**CR-4e UNVERIFIED**（无慢 authority 注入开关，判据
  `adversarial.md:267-270` 已写明）→ **PARTIAL**。
- 证据：`crash-recovery/CR-4/kill.json`、`launcher-stop.json`。

## T1–T4（沿用）— PASS

```
cargo test --lib session_validation_adversarial
test result: ok. 5 passed; 0 failed; 2 ignored
  authority_outage_is_invisible_to_local_checks_and_fatal_to_data_operations ... ok   (T1)
  a_revoked_lease_is_advisory_and_the_first_data_operations_are_fenced ... ok         (T2)
  a_superseded_epoch_is_advisory_and_the_first_data_operations_are_fenced ... ok      (T2)
  a_predispatch_local_revocation_refuses_the_native_execute_as_not_executed ... ok     (T3)
  flag_selects_local_or_authority_validation_for_session_open_and_readonly_probe ... ok (T4)
```
证据：`adversarial/T1-T4/session-validation-adversarial.txt`。

## 回归钉（RI）

| ID | 状态 | 证据 |
|---|---|---|
| RI-1 | PASS | `gateway_fenced_write_evidence_test.go:63`（503 `sql_unavailable`）Go 单元通过 |
| RI-2 | PASS | 同文件 `:64`（502 `upstream_rejected`）Go 单元通过 |
| RI-3 | PASS | `p6_verify_uncertain_test.go:95` 通过（502 `outcome_unknown`、不释放 permit） |
| RI-4 | PASS | `sql_failure.go:76` 短语映射未改（Go 生产代码零 diff） |
| RI-5 | 见 `report.md` | `cargo --lib` 全量与 `go test -count=1 .` 全包结果 |
