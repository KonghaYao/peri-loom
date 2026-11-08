# R83 对抗与崩溃恢复矩阵（决策关键子集）

本文件只覆盖 R83 的 pass 条件所需子集：**AM-1 / AM-2 / AM-5 / AM-9 / AM-12** 与
**CR-1 / CR-1r / CR-2 / CR-3 / CR-4**，外加 Gate 0（见 `gate0.md`）。
R82 的其它对抗项不重跑，原结论保持（见 §5）。

---

## 0. 读法唯一性

- 每条断言只有一种通过读法；出现两种读法时以 `criteria.json` 为准，并在冻结前裁定
  （见 `criteria.json` 的 `self_consistency`）。
- **不得**把未达的字面期望改写成「报告项」；PARTIAL / UNVERIFIED 必须显式记录，且阻止
  correctness = PASS。
- **不得**用 R82 的判据给 R83 的测量判分；R82 的六处判据缺陷在本文件里已按可达性重写。

---

## 1. 错误分类映射（唯一函数）

本 base 不含 R81。撤销/失效后的拒绝状态码**由 worker 返回的文本唯一确定**；
必须先把 `(worker 文本, HTTP, code, audit outcome)` 四元组原样落盘，再按下表取期望。

| # | `worker_text_contains` | 期望 HTTP | 期望 code | 本 base 可达性 |
|---|---|---|---|---|
| 1 | `unknown worker session` | 502 | `upstream_rejected` | 可达（会话已被既有 sweep 回收后再到达语句） |
| 2 | `worker session closing` | 502 | `upstream_rejected` | **可达，是本轮撤销后的实际形态**：`src/worker_rpc/session_entry.rs:194` → 短语表无该文本 → `sql_failure.go:152` 默认分支 |
| 3 | `local ownership revoked or detached` | 503 | `sql_unavailable` | 可达但窄：语句在会话进入 closing 之前到达；`sql_failure.go:76` → `sqlFailureRefused` → `:138-139` |

三行共同的证据不变量：

- `execution_completed=false`；
- `may_have_committed=false`；
- 不写隔离记录、不需要 `operations/decision`；
- code 不是 `outcome_unknown`、不是 `session_moved`、不是 `database_isolated`；
- 审计记录为 `terminal` / `business_outcome=not_executed` / `execution_proven=false`；
- Hrana pipeline 内表现为 `step_error`（code 同上表），HTTP 仍为 200。

**明确不作为 pass 条件**：把第 1/2 行归为 503 需要 R81 的 Go 分类修复；R81 未合入，
因此该映射不是任何 R83 项的门槛（`criteria.json` 的 KG-1）。实测到 503 时按第 3 行记录，
但不得据此宣称 R81 已闭合。

既有钉子（不得改）：`gateway_fenced_write_evidence_test.go:63` 把
`local ownership revoked or detached` 钉为 503 `sql_unavailable`；`:64` 把
`authority operation rejected` 钉为 502 `upstream_rejected`。

---

## 2. 对抗项

### AM-1 authority revoke（撤销）— 层：E2E

- 构造：候选 `dev.py` 栈 + `interval=50` + `PERI_NATIVE_GATE_TRACE=1`；建立会话读一行（N 行）；
  authority 控制面 `revoke(expected_epoch=当前)`；`get_worker_state` 以 ≤10 ms 间隔轮询。
- 断言：
  1. ≤400 ms 内出现 `outcome=revoked reason=redeemed` 行；
  2. 下一条语句被拒；四元组落盘并按 §1 取期望；
  3. worker `mode=revoked`、`remaining_ttl_ms=0`、`epoch` +1（不要求 `generation`，KG-14）；
  4. 平台 `session_seats` 按 `gate0.md` G0-3 断言 4 的语义归零；
  5. 不隔离、无 `outcome_unknown`、`may_have_committed=false`。
- FAIL：失效后仍返回旧行；出现隔离 / `outcome_unknown` / `may_have_committed=true`；
  状态码与文本在 §1 中不一致。

### AM-2 epoch 取代（同一库 grant epoch+1 给另一 worker）— 层：E2E + Rust harness

- 构造：同 AM-1，改用 `grant(worker-b, epoch+1)`，不发 revoke/drain。
- 断言：
  1. ≤400 ms 内出现 `outcome=revoked reason=superseded` 行；
  2. 下一条语句被拒，四元组按 §1 判定；
  3. 旧 worker 不得再服务该库的缓存读；
  4. **被 fence 拒绝的 INSERT 对新 epoch 不可见**（`visible=0`），由已通过的 R77T2 运行时用例覆盖
     （`src/ownership/tests/session_validation_adversarial.rs:576-585`；失败消息
     `the fence-refused insert became visible to the superseding lease`；子进程 INSERT `:761`、
     `next_epoch_count` `:784`，定义 `:524`）；
  5. **已提交并 ack 的行在新 epoch 可见（`visible=1`）属安全侧**，不得计为违规
     （那是 CR-1 的「已 ack 写不丢」）。
- 禁止：把「fence 前已提交的行不可见」当作断言（R82 的判据缺陷，FIX-1）；`reason` 记为 `redeemed`。

### AM-5 authority 不可达（不撤销）— 层：E2E

- 构造：SIGSTOP authority 进程（或让 worker 指向不可达地址）。
- 断言：
  1. 复核 pass 全部报 `errors>0` 且 `revoked=0`；
  2. ledger 每库只打印一条 `outcome=error`，且不出现 `pass_failed` 行；
  3. 同一会话的读在本地 deadline 前继续成功；
  4. 本地 deadline 到期后的拒绝**按 §1 记录**：先记 worker 文本，再取期望
     （本 base 实际文本是 `worker session closing` → 502 `upstream_rejected`；
     503 只在窄窗口可达，不单独作为 pass 条件）；
  5. 必须能区分 `reason=expired` 与 `outcome=revoked`。
- FAIL：authority 不可达导致本地撤销（撤销风暴）；出现 `pass_failed`；
  **只记录平台固定文案而不记 worker 文本**。

### AM-9 会话回收与资源归零 — 层：E2E

- 构造：AM-1 之后等 ≤ `2×interval + 500 ms`，采集平台与 worker 两侧。
- 必须采集到的信号：
  1. 平台 `/v1/metrics`：`active_permits`、`unknown_held_permits`、
     `deferred_session_close.{pending,pending_max,maximum,per_database_maximum,enqueued_total,inline_total,failed_total,retried_total,unresolved_total,flushed_total}`
     （键名见 `prototypes/v1/platform/session_close_deferred.go:403-413`）；
  2. 平台 `session_seats`：已 close 的会话必须为 0（≤2 s 内）；未 close 的会话记录 open 数量并按
     `gate0.md` G0-3 断言 4 判定（5 分钟空闲超时，`gateway_native_idle.go:11`、`hrana_http.go:38`）；
  3. worker `get_metrics`：`retirement.available=true`、`retiring_databases=0`、
     `quarantined_databases=0`、`quarantine_tombstones=0`、`pending_statements=0`、`pending_io=0`、
     `retained_engines=0`、`retained_connections=0`、`native_instances` 与 `instances` 一致、`sessions=0`；
  4. worker `ownership_failures` 为空数组（复核失败不得进入该字段）；
  5. 平台 `deferred_durability.maximum=4096` 且 `inline_total` 不因复核增长。
- 判定：信号未采集 ⇒ PARTIAL（reporting gap）；1/3/4/5 全为 0/空且 `session_seats` 满足第 2 条 ⇒ PASS。
- FAIL：任一计数非 0 且不能归因于未完成的既有 sweep 或未关闭会话；`ownership_failures` 非空。

### AM-12 撤销窗口内的写路径 — 层：前半 E2E；后半 Go 单元

- 构造（前半，可达）：`CREATE TABLE` + 插入 baseline；revoke（epoch 当前）；
  以 **≤10 ms** 间隔轮询 `get_worker_state`，**一采到 `mode=revoked` 立即**发
  `INSERT INTO <table>(id,note) VALUES (2,'window')`。
- 断言：
  1. INSERT 在派发前被拒：502 `upstream_rejected`（§1 第 2 行）、`execution_completed=false`、
     `may_have_committed=false`、journal `terminal/not_executed`、无 `outcome_unknown`；
  2. 读回只包含插入前的行（窗口内的写没有落库）；
  3. 后半（Go 单元）：`p6_verify_uncertain_test.go:95` 的「真实 native terminal 回复丢失 EOF」
     仍是 502 `outcome_unknown` + `execution_completed=false` + `may_have_committed=false`，
     且既有隔离规则不变；
  4. 本轮 diff 不触及 Go 生产代码。
- FAIL：写语句在撤销后仍被派发；窗口内的写落库；提交期未知结果的分类或隔离行为变化。
- 可达性限制：**「失效恰好落在提交期」的 fence 半场在 E2E 不可构造**（Go 侧无 `append_wal` 门），
  故降为 Go 单元层（KG-5）；这是构造限制，不是实现缺陷。

---

## 3. 崩溃恢复项

> 作用域：本节的 `launcher-stop.json` **必须 unclean** 且 reason 含 `exited without a clean proof`
> ——SIGKILL 的 worker 没有 owned-stop proof。性能腿的正常关闭要求 clean（`protocol.md` §4.8），
> 两者作用域不同，不构成矛盾（SC-6）。

### CR-1 已 ack 写跨 worker 崩溃不丢不重 — 层：E2E

- kill point：写一行并 ack（**会话已 close**）后 SIGKILL worker。
- 断言：
  1. 行仍可读且恰好 1 份；
  2. 审计链连续、`head == tail`、无缺号；
  3. `launcher-stop.json` **unclean** 且 reason 含 `exited without a clean proof`（正面断言）；
  4. `verify_no_unresolved_operations` 的结论原样记录：会话已关闭 ⇒ pass；未关闭 ⇒ fail 且原因必须是
     「pending open 的 worker cleanup 未证明」，不得归因于复核。

### CR-1r `--recover` 受支持路径（独立用例）— 层：E2E

- 构造：在同一 run-dir 上执行 `dev.py --recover`（该模式以 **SQL disabled** 启动，见
  `dev.py:3581` 的帮助文本），随后做一次正常重启。
- 断言：
  1. 恢复命令退出码与输出原样落盘；
  2. 恢复实例报告 `sql: disabled`（记录事实，不要求它提供读）；
  3. **恢复后的正常重启（clean）能服务一次成功读**；
  4. ownership marker 目录中的文件不得被删除；若内容哈希变化，必须逐对象给出 diff 与归因
     （既有恢复规则允许的写入 vs 复核引入），无法归因即 FAIL；
  5. 审计链在恢复后仍连续。
- 独立性：CR-1r 与 CR-1 的 unclean 断言互不改写。

### CR-2 撤销后的本地状态不得跨 worker 重启复活 — 层：E2E（**必做**）

- 为什么必做：这是 R82 的实质覆盖缺口。缺陷 B 的修复必须证明本地缓存不会在重启后复活。
- 构造（路径 1，首选）：
  1. revoke + `interval=50`，等 trace 出现 `outcome=revoked`；
  2. **SIGSTOP 控制面**（阻止 re-grant）；
  3. SIGKILL 持有该库的 worker；
  4. 用候选 worker 二进制 + 该 worker 的同一配置**直接重启一个替代 worker**
     （绕过 launcher 的 clean gate；该绕过只用于构造，必须原样记录命令与原因）；
  5. 控制面仍暂停时执行读。
- 构造（路径 2，回退）：SIGKILL 两个 worker 后同法重启替代 worker，控制面保持暂停。
- 断言：
  1. 重启后、控制面 re-grant 之前：对该库的读**不得返回 200**，且不得返回任何撤销前的行；
  2. SIGCONT 控制面、re-grant 之后：服务恢复，且旧 session id 被确定性拒绝
     （403 `invalid_session` 或 409 `session_moved`，记录实际值）；
  3. 审计链连续。
- FAIL：重启后读到撤销前的行；重启后、re-grant 前返回 200。
- 不可达处理：两条路径都不可执行时，把阻断原因与已尝试命令原样落盘，CR-2 判 **UNVERIFIED**
  并登记 KG-15；此时 round 不得为 PASS。**不得静默省略、不得改判报告项。**
- **不允许**用「由另一 worker 接管」替代重启（SC-19）：接管只能证明服务连续，不能证明本地缓存不复活。

### CR-3 revoke 之后、复核之前平台崩溃（会话保持打开）— 层：E2E

- 构造：**会话保持打开**（不 close）；authority revoke 之后、worker 复核之前 SIGKILL 平台进程。
- 断言：
  1. 重启后读被确定性拒绝，不得返回撤销前的行；
  2. **隔离确实发生**（HTTP 409 `database_isolated` 或 `/v1/metrics` 的隔离记录），且记录为既有规则的结果；
  3. 隔离只能经受支持路径释放：`operations/decision` → `operations/retire-local` → `isolation/release`，
     或 `peri recover`；释放后服务可用；
  4. 释放过程不删除 ownership marker，且 marker 哈希保持不变；
  5. 不得出现 `outcome_unknown` 作为复核的后果（若出现，必须能归因到既有 pending-open 规则并单列）。
- 关键：**会话必须保持打开**——R82 的构造在崩溃前已关闭会话，因此没有触发既有隔离，
  使断言 2 无从成立；这不是候选缺陷。

### CR-4 复核 pass 期间的 worker 崩溃 — 层：E2E

- kill point：`interval=50` 放大窗口后，在 revoke 之后、读之前 SIGKILL worker。
- 断言：
  - CR-4a：崩溃后服务仍可用（替代 worker 接管或重启成功），下一次 acquire 正常；
  - CR-4b：本地状态可丢弃——重启后不从本地缓存复活已撤销库的会话或行（未 re-grant 前 0 次 200）；
  - CR-4c：`launcher-stop.json` unclean 且 reason 含 `exited without a clean proof`；
  - CR-4d：审计链连续、已 ack 写恰好 1 份。
- 不作 pass 条件（known-gap）：**CR-4e「复核 pass 在途」被杀**——没有可配置的 authority 单次调用
  延迟注入（`src/slow_diagnostics/` 只记录不加延迟，`rpc_link.rs` 的 `AuthorityRpcLink::begin`
  只有 `ENABLED` 一个 `OnceLock`）。修复需要新增测试/诊断用延迟开关，属另开轮次（KG-6）。

---

## 4. 不变量（任一被破即 FAIL）

- 复核过程零 durable 写入（G0-6 的 C/F 精确相等）。
- 任何崩溃后不得出现已 ack 写的丢失或重复应用。
- 隔离只允许由既有规则产生（写 Unknown / pending open 未结算），不得由复核判定引入。
- 受支持路径是唯一的隔离释放方式；不得用清理 marker 的方式强启。

---

## 5. 范围外与沿用项

- **不重跑**：AM-3、AM-4、AM-7、AM-8、AM-10（R82 已 PASS 且判据无缺陷）。
- **沿用记录、不作 pass 条件**：AM-6（R82 PARTIAL，直证缺失，KG-4）。
- **明确排除**：
  - AM-11 重复行（真实缺陷、与缺陷 B 正交，KG-13）；
  - 缺陷 A′（`worker session closing` 未入短语表，KG-1）。
  二者必须引用 R82 的记录；在本轮构造中被再次观测到时必须如实报告，但不得据此判 R83 FAIL（SC-20）。
- **T1–T4**：`session_validation_adversarial.rs` 只有 T1–T4（`:8`/`:10`/`:14`/`:17`），
  T5/T6 不存在，不虚构（KG-11、SC-15）。

---

## 6. 状态判定与汇总

- 对抗/崩溃恢复项允许 `PASS|PARTIAL|FAIL|UNVERIFIED`；Gate 0 只允许 `PASS|FAIL`。
- 汇总文件：`adversarial/adversarial-results.json` 与 `crash-recovery/cr-results.json`，
  每项含 `id`、`status`、`assertions[]`、`evidence[]`、`deviation`。
- 任一 `PARTIAL` / `UNVERIFIED` ⇒ correctness 不得为 PASS；任一 `FAIL`（安全不变量被破）⇒ round = FAIL。
