# R83 对抗与崩溃恢复矩阵（决策关键子集）

本文件只覆盖 R83 的 pass 条件所需子集：**AM-1 / AM-2 / AM-5 / AM-9 / AM-12** 与
**CR-1 / CR-1r / CR-2 / CR-3 / CR-4（含 CR-4e）**，外加 Gate 0（见 `gate0.md`）与
**构造探针**（§7，在 Gate 0 之前）。R82 的其它对抗项不重跑，原结论保持（见 §5）。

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
| 1 | `unknown worker session` | 502 | `upstream_rejected` | 代码层可达（`src/worker_rpc/sessions.rs:324`、`:443`），但 **R82 复验没有观测到它，R83 也不要求观测到**。revision 1 把它标成「R80 G0-3 / AM-1 实测形态」是**归因错误**：实际观测文本是 `worker session closing`（`verification-recheck/evidence/refusal-text.txt`）；`unknown worker session` 只由候选的代码测试覆盖——`tests/statement_worker.rs:2229-2236` 的断言允许 `local ownership revoked or detached` / `worker session closing` / `unknown worker session` 三者之一（swept 与 pass 在同一 tick 竞争，谁先赢是时序）。本行只作「若出现则按此期望判定」 |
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
  authority 控制面 `revoke(expected_epoch=当前)`；`get_worker_state` 以 ≤10 ms 间隔轮询；
  **最后一步必须显式 close 该会话**（AM-9 的 `seats==0` 主判据以此为前提）。
- 断言：
  1. ≤400 ms 内出现 `outcome=revoked reason=redeemed` 行；
  2. 下一条语句被拒；四元组落盘并按 §1 取期望；
  3. **3a 撤销不改 `epoch`**：采样序列中存在一个点同时满足 `mode=revoked`、
     `remaining_ttl_ms=0`、且 `epoch == revoke 前的 epoch`（`stop()` 不动 `binding.epoch`：
     `src/ownership/runtime.rs:923-948`；authority revoke 返回 `expected_epoch`：
     `src/authority/lease_commands.rs:211-240`）；
  4. **3b re-grant 才 +1**：re-grant 之后的**另一次**采样满足 `epoch == revoke 前的 epoch + 1`
     且 `mode` 为 `acquiring` 或更高（`src/ownership/runtime.rs:799-801`）。
     **3a 与 3b 是两个不同采样点**，不得要求同一快照同时成立；`adversarial-results.json` 里
     必须拆成两行；不要求 `generation`（`get_worker_state` 不导出该字段，KG-14）；
  5. 平台 `session_seats` 按 `gate0.md` G0-3 断言 5 归零：构造末步已 close ⇒ `seats == 0`
     且 ≤2 s 内观察到（采样间隔 ≤500 ms）；
  6. 不隔离、无 `outcome_unknown`、`may_have_committed=false`。
- FAIL：失效后仍返回旧行；出现隔离 / `outcome_unknown` / `may_have_committed=true`；
  状态码与文本在 §1 中不一致；3a 或 3b 找不到对应采样点（先按判据/采样缺陷处理）。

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

- 构造：`SIGSTOP` authority 进程（或让 worker 指向不可达地址）；**必须开
  `PERI_NATIVE_GATE_TRACE=1`**——否则 `NATIVE_LEASE_EXPIRED` 不打印，断言 5 无法判定，
  本条直接判 PARTIAL（reporting gap）。
- 断言：
  1. 复核 pass 全部报 `errors>0` 且 `revoked=0`；
  2. ledger 每库只打印一条 `outcome=error`，且不出现 `pass_failed` 行；
  3. 同一会话的读在本地 deadline 前继续成功；
  4. 本地 deadline 到期后的拒绝**按 §1 记录**：先记 worker 文本，再取期望
     （本 base 实际文本是 `worker session closing` → 502 `upstream_rejected`；
     503 只在窄窗口可达，不单独作为 pass 条件）；
  5. **必须能分别判定「本地到期」与「复核撤销」**：
     (i) 本地到期由 `NATIVE_LEASE_EXPIRED` 行标识（`src/ownership/context.rs:74`；
     条件是 `PERI_NATIVE_GATE_TRACE=1` 且 `mode != Revoked`），该行出现后 `mode` 变为 `Revoked`；
     (ii) 复核撤销由 `event=lease_revalidation outcome=revoked reason=<redeemed|superseded>`
     标识（`src/ownership/runtime.rs:479-506`）。**本条不得要求 `reason=expired`**——
     本 base 不存在该文本（`grep -rn "reason=expired" prototypes/v1/src prototypes/v1/platform`
     为 0 命中，KG-6a）。AM-5 的构造里只期望 (i) 出现；(ii) 出现即违反断言 1。
- FAIL：authority 不可达导致本地撤销（撤销风暴）；出现 `pass_failed`；
  **只记录平台固定文案而不记 worker 文本**；把 `reason=expired` 当成必须出现的文本。

### AM-9 会话回收与资源归零 — 层：E2E

- 构造：AM-1 之后等 ≤ `2×interval + 500 ms`（`interval=50` ⇒ ≤600 ms），采集平台与 worker 两侧。
  **时序前提**：AM-1 的构造末步已显式 close 会话，因此 `seats==0` 是本轮窗口内的主判据，
  **不需要等 5 分钟**。只有执行者选择不 close 时，才必须额外跑一条显式空闲腿
  `adversarial/AM-9/idle-leg.json`：从最后一个会话 open 时刻起算，窗口 = 300 s + 30 s 宽限，
  采样间隔 ≤10 s，序列逐点落盘，末次采样为 0。
  （座位语义 `platform/metrics.go:98`、`admission.go:342-348`；空闲超时
  `platform/gateway_native_idle.go:11`、`hrana_http.go:38`。）
- 必须采集到的信号：
  1. 平台 `/v1/metrics`：`active_permits`、`unknown_held_permits`、
     `deferred_session_close.{pending,pending_max,maximum,per_database_maximum,enqueued_total,inline_total,failed_total,retried_total,unresolved_total,flushed_total}`
     （键名见 `prototypes/v1/platform/session_close_deferred.go:403-413`）；
  2. 平台 `session_seats`：AM-1 已 close ⇒ **必须为 0**（≤2 s 内）；若未 close ⇒ 记录 open 数量
     **并落盘整条 idle-leg 序列**，按 `gate0.md` G0-3 断言 5 判定（不得只说「等 5 分钟」）；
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
  4. **平台二进制逐字节相同**：base `e7242ea0` 与候选 `e5607b14` 用同一命令各构建一次
     `GOOS=darwin GOARCH=arm64 CGO_ENABLED=1 go build -trimpath ./cmd/peri-platform`，
     两次产物的 sha256 必须**相等**（两个值写进 `adversarial/AM-12/binaries.json`）。
     这条在 revision 1 被放宽成「本轮 diff 不触及 Go 生产代码」，**verification 指出这是放宽，
     revision 2 已恢复为硬判据**；候选的 Go 改动只有 `dev.py`（launcher，不进二进制）与两个
     `_test.go`，因此二进制本就应逐字节相同。
- FAIL：写语句在撤销后仍被派发；窗口内的写落库；提交期未知结果的分类或隔离行为变化；
  base 与候选的平台二进制 sha256 不等（先按「构建不可复现」归因并回协调者，**不得**就地退回
  「diff 不触及 Go 生产代码」）。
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
  `dev.py:3587` 的帮助文本；**候选提交 `e5607b14` 行号**；base `e7242ea0` 为 `:3581`），
  随后做一次正常重启。
- 断言：
  1. 恢复命令退出码与输出原样落盘；
  2. 恢复实例报告 `sql: disabled`（记录事实，不要求它提供读）；
  3. **恢复后的正常重启（clean）能服务一次成功读**；
  4. ownership marker 目录中的文件**不得被删除**；若内容哈希变化，必须逐对象给出 diff 与归因
     （既有恢复规则允许的写入 vs 复核引入），无法归因即 FAIL。
     **这是证据驱动的放宽，不是为通过而放宽**：R82 实测 `--recover` 后有两个 backend 对象内容
     变化（`backend/c3d5c072….obj`、`backend/29a6dafa….obj`，
     `2026-11-08-r82-local-lease-revocation/verification/adversarial-results.md:170`；
     同结论见 `verification/report.md:40`），「哈希必须不变」在本 base 不可满足；
     **「文件不得删除」仍是硬约束**；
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
- **前置条件**：§7 的 `CP-CR2` 必须先 `CONSTRUCTED`（证明替代 worker 起得来、状态可判读）。
  `CP-CR2` 失败即 `CONSTRUCTION_FAILED`，本轮停在构造阶段，不进入 Gate 0。
- 不可达处理：两条路径都不可执行时，把阻断原因与已尝试命令原样落盘，CR-2 判 **UNVERIFIED**
  并登记 KG-15；correctness 因此为 UNVERIFIED，round = NOT_PROVEN（`correctness_unverified`）。
  **不得静默省略、不得改判报告项。**
- **不允许**用「由另一 worker 接管」替代重启（SC-19）：接管只能证明服务连续，不能证明本地缓存不复活。

### CR-3 revoke 之后、复核之前平台崩溃（会话保持打开）— 层：E2E

- 构造：**会话保持打开**（不 close）；authority revoke 之后、worker 复核之前 SIGKILL 平台进程。
- 断言：
  1. 重启后读被确定性拒绝，不得返回撤销前的行；
  2. **隔离确实发生**（HTTP 409 `database_isolated` 或 `/v1/metrics` 的隔离记录），且记录为既有规则的结果；
  3. 隔离只能经受支持路径释放：`operations/decision` → `operations/retire-local` → `isolation/release`，
     或 `peri recover`；释放后服务可用（**这一环是 CLAUDE.md 明写的未验证缺口**，见 §7 的 CP-CR3；
     走不通时 CR-3 记 UNVERIFIED，不记 PASS，也不记 FAIL）；
  4. 释放过程不删除 ownership marker；若内容哈希变化必须逐对象归因（与 CR-1r 同口径，
     「文件不得删除」仍是硬约束）；
  5. 不得出现 `outcome_unknown` 作为复核的后果（若出现，必须能归因到既有 pending-open 规则并单列）。
- 关键：**会话必须保持打开**——R82 的构造在崩溃前已关闭会话，因此没有触发既有隔离，
  使断言 2 无从成立；这不是候选缺陷。
- 不可达处理：受支持路径释放后仍无法正常重启（`CP-CR3` 的 `CONSTRUCTION_FAILED`，或正式腿在
  第 4–5 步失败）⇒ CR-3 = **UNVERIFIED**（KG-16）⇒ correctness = UNVERIFIED ⇒ round =
  NOT_PROVEN（`construction_failed` 或 `correctness_unverified`，按失败点取值）。
  **不得**通过清理 marker 或绕过 clean gate 让它变绿，也不得改判报告项。

### CR-4 复核 pass 期间的 worker 崩溃 — 层：E2E

- kill point（CR-4a..d）：`interval=50` 放大窗口后，在 revoke 之后、读之前 SIGKILL worker。
- kill point（CR-4e）：见下，用 SIGSTOP authority 制造「authority 调用在途」，再在预算窗口内 SIGKILL。
- 断言：
  - CR-4a：崩溃后服务仍可用（替代 worker 接管或重启成功），下一次 acquire 正常；
  - CR-4b：本地状态可丢弃——重启后不从本地缓存复活已撤销库的会话或行（未 re-grant 前 0 次 200）；
  - CR-4c：`launcher-stop.json` unclean 且 reason 含 `exited without a clean proof`；
  - CR-4d：审计链连续、已 ack 写恰好 1 份；
  - CR-4e：击杀点确实落在 `revalidate_leases` 的 authority 调用期间，且崩溃后的断言与 a–d 同口径。

#### CR-4e「复核 pass 在途」被杀（**pass 条件子项，不是 known-gap**）

- 为什么不是 known-gap：协调者的豁免只覆盖 AM-11 与 DEFECT-A-PRIME（SC-20）；CR-4e 在
  revision 1 被降级是**未获授权**的（B4）。revision 2 把它恢复为 CR-4 的子项。
- 为什么可达：revision 1 的理由是「没有可配置的单次调用延迟注入」。那只说明**不能改代码造延迟**；
  从外部 `SIGSTOP` authority 进程同样能让 `get_database_state` 悬停（TCP 已连、响应不来），
  不需要探针二进制、不需要新开关、不改生产代码。
- 预算算术（决定了击杀窗口）：
  - `LEASE_REVALIDATE_PASS_BUDGET = 500 ms`、`LEASE_REVALIDATE_CALL_BUDGET = 250 ms`
    （`src/ownership/runtime.rs:33-35`）；`call_budget = interval.min(250 ms)`、
    `pass_deadline = started + interval.min(500 ms)`（`:395-396`、`:448`）；
  - `interval=1000` ⇒ 单次调用最多阻塞 250 ms；**持有 ≥2 个库时同一 pass 的连续两次调用合计
    最多占用 500 ms**；
  - 下一次 pass 的开始时刻 = 汇总行时刻 `T_N` + `delay(pass_N)` + `q`，其中
    `delay(p) = 1000 × (800 + p % 201) / 1000` ms（`:83-87`），`q ∈ [0, Q]` 是 watchdog 的
    100 ms tick 量化 + 循环体开销（`src/worker_rpc/server.rs:294`）。
- 构造：起栈（`interval=1000`、`PERI_NATIVE_GATE_TRACE=1`、**≥2 个库** acquire 并 resident）
  → 跑 CP-CR4E 标定（见 §7）→ `SIGSTOP` authority → 读最后一条汇总行的 `pass` 与本地时刻 `T_N`
  → 在 `[T_N + delay + 250 ms, T_N + delay + 450 ms]` 内 `SIGKILL` worker
  → 检查被杀 worker 的 stderr **有 pass N 的汇总行、没有 pass N+1 的汇总行**
  → `SIGCONT` authority，按 a–d 口径验证重启后的行为。
- 断言：① CP-CR4E 标定成立（3/3 行 `errors≥1`、`elapsed_us≥200000`、`Q̂≤200 ms`）；
  ② 击杀偏移落在窗口内且原样记录；③ 被杀 trace 有 pass N、无 pass N+1；④ 重启后 a–d 成立。
- 不可达处理（两种情形，不得混写）：
  ① **标定不成立**（`elapsed_us` 达不到 200 ms、`Q̂ > 200 ms`、或读不到 pass 值）⇒ 这是
     `CP-CR4E` 的 `CONSTRUCTION_FAILED`，round = NOT_PROVEN（`construction_failed`）；
  ② **标定成立但击杀没打中**（偏移越界，或被杀 trace 出现 pass N+1）⇒ CR-4e = **UNVERIFIED**
     （`correctness_unverified` ⇒ round = NOT_PROVEN）；允许新栈新卷重试，上限 3 次尝试
     （与 `performance.verdict_rules.retest_rule` 同口径），3 次都打不中才落 UNVERIFIED。
  两种情形都登记 KG-6。**不得**改判报告项，**不得**新增延迟注入开关或探针二进制；
  **只有用户明确授权**才能把它移入 known-gap。
- 证据：`crash-recovery/CR-4/CR-4e/{calibration.json,kill.json,killed-worker.log,restart.json}`。

---

## 4. 不变量（任一被破即 FAIL）

- 复核过程零 durable 写入（G0-6 的 C/F 精确相等）。
- 任何崩溃后不得出现已 ack 写的丢失或重复应用。
- 隔离只允许由既有规则产生（写 Unknown / pending open 未结算），不得由复核判定引入。
- 受支持路径是唯一的隔离释放方式；不得用清理 marker 的方式强启。

---

## 5. 范围外与沿用项

- **相对 R82 的范围缩减**（`criteria.json` 的 `scope.scope_reduction_vs_r82`，显式记录、不是放宽）：
  - **不重跑**：AM-3、AM-4、AM-7、AM-8、AM-10（R82 已 PASS 且判据无缺陷）——只作
    `not_gating_but_must_be_reported`，跑到了就如实报告，不参与判定；
  - **沿用记录、不作 pass 条件**：AM-6（R82 PARTIAL，直证缺失，KG-4）——列在
    `carried_over_findings`；
  - 理由：这六项在 R82 已定型，重跑不改变 R83 的决策（缺陷 B 的性能代价 + 崩溃恢复 + 六处判据
    缺陷复核），却会把窗口翻倍并引入更多宿主噪声。报告必须写明「本轮未重跑」，不得写成 PASS。
- **明确排除**（来自**协调者授权**，不是范围缩减）：
  - AM-11 重复行（真实缺陷、与缺陷 B 正交，KG-13）；
  - 缺陷 A′（`worker session closing` 未入短语表，KG-1）。
  二者必须引用 R82 的记录；在本轮构造中被再次观测到时必须如实报告，但不得据此判 R83 FAIL（SC-20）。
- **CR-4e 没有被排除**：它在 revision 2 恢复为 CR-4 的 pass 条件子项（见 §3 CR-4e）。
- **T1–T4**：`session_validation_adversarial.rs` 只有 T1–T4（`:8`/`:10`/`:14`/`:17`），
  T5/T6 不存在，不虚构（KG-11、SC-15）。

---

## 6. 状态判定与汇总

- 对抗/崩溃恢复项允许 `PASS|PARTIAL|FAIL|UNVERIFIED`；Gate 0 只允许 `PASS|FAIL`。
- 汇总文件：`adversarial/adversarial-results.json` 与 `crash-recovery/cr-results.json`，
  每项含 `id`、`status`、`assertions[]`、`evidence[]`、`deviation`。
- 任一 `PARTIAL` / `UNVERIFIED` ⇒ correctness 不得为 PASS；任一 `FAIL`（安全不变量被破）⇒ round = FAIL。
- **round 合成**（`criteria.json` 的 `verdict.round_rules`）：correctness = **UNVERIFIED** 且
  performance = PASS ⇒ round = **NOT_PROVEN（reason = `correctness_unverified`）**，
  **不得合入**。这条覆盖「performance 已过但 correctness 没证到」的格子，避免出现无结论的空白。
- `UNVERIFIED` 的两个来源都要在结论里写明：① 对应 construction probe 项 `CONSTRUCTION_FAILED`；
  ② 该项声明的可达层在环境里执行不了（如 CR-2 的两条路径都失败）。
- **没跑不等于通过**：构造失败或 Gate 0 未全 PASS 时 performance 根本不会开跑，performance 记
  `NOT_PROVEN（not_run）`；round 由 `construction_failed`/`correctness_unverified` 与 `not_run`
  两个 reason 共同给出 NOT_PROVEN（correctness=FAIL 时则为 FAIL）。

---

## 7. 构造探针（construction probe，在 Gate 0 之前）

**不是性能腿**：不计入 `measurement_legs_at_freeze`（仍为 0），其数字不得作为性能结论。
顺序固定 `CP-CR2 → CP-CR3 → CP-CR4E`，每项独立 run-dir 与独立卷。
任一项 `CONSTRUCTION_FAILED` ⇒ **停止本轮，不得进入 Gate 0**（`protocol.md` §13），
round 按 `construction_failed` 记 NOT_PROVEN（performance=PASS 时）。

### CP-CR2（服务 CR-2）

- 目标：证明「`SIGSTOP` 控制面 + 直接用 launch.json 的 argv 起替代 worker」真的可执行。
- 命令：正常起栈（`interval=50`、trace 开）→ 读 `launch.json` 取该 worker 的六元组
  （`prototypes/v1/platform/dev.py:3302` 的 `[rust, "owned-worker", "http://"+authority, cache,
  identity, address]`；字段校验见 `:351`，均为候选提交行号）→ `SIGSTOP` 控制面 → `SIGKILL` worker
  → 用六元组直接起替代 worker（不过 launcher clean gate）→ 用同一 SQL token 做一次读与一次
  `get_worker_state`。
- 成功判据：替代 worker 在 ≤10 s 内监听其 address；`get_worker_state` 返回 200 且能列出目标库；
  那次读返回一个**确定的状态码**（本阶段只要求「能判读」，不要求是哪个码）；`SIGSTOP` 窗口内
  `renewal_sequence` 不再增长。
- 失败：`CONSTRUCTION_FAILED` ⇒ CR-2 = UNVERIFIED（KG-15）。**不允许**用「由另一 worker 接管」
  替代（SC-19）。

### CP-CR3（服务 CR-3）

- 目标：证明「会话保持打开 + SIGKILL 平台 ⇒ 启动恢复隔离 ⇒ 受支持路径释放 ⇒ 正常重启可服务」
  这条链在本 base 上走得通。
- 命令：起栈（`interval=50`）→ **保持会话打开**读一行 → 控制面 revoke → 复核之前 `SIGKILL` 平台
  → 直接重启平台并记录读的状态码与 `/v1/metrics` 隔离读数 → `operations/decision` →
  `operations/retire-local` → `isolation/release`（或 `peri recover`，帮助文本
  `dev.py:3587`，候选提交行号）→ 再正常重启并做一次成功读。
- 成功判据：观察到隔离（409 `database_isolated` 或 metrics 的隔离记录）且能归因到
  「pending open 未结算」（`prototypes/v1/platform/state.go:82-104`）；三条释放命令 exit 0 且输出留档；
  重启后一次成功读；marker 目录未被删除。
- 失败：`CONSTRUCTION_FAILED`。**这是已知可能结果**——CLAUDE.md 明写「隔离释放后正常重启」的
  端到端验证尚未跑通。此时 CR-3 = UNVERIFIED，round = NOT_PROVEN，并写入 known_gaps。
  **不得**为了通过而清理 marker 或绕过 clean gate。

### CP-CR4E（服务 CR-4e）

- 目标：标定「`SIGSTOP` authority 时，一个 pass 在 authority 调用里阻塞多久」，用于把击杀点放进
  调用窗口。
- 命令：起栈（`interval=1000`、trace 开、**≥2 个库** resident）→ `SIGSTOP` authority →
  收集连续 ≥3 条汇总行（记录 `pass`、`errors`、`revoked`、`elapsed_us` 与本地时刻）→
  计算 `delay(pass)` 与 `q = (T_{n+1} − T_n) − delay(pass_n) − elapsed_us(pass_n)` →
  `SIGCONT` authority。
- 成功判据：3/3 行 `errors ≥ 1`、`revoked = 0`、`elapsed_us ≥ 200000`；`Q̂ = max(q) ≤ 200 ms`；
  无 `pass_failed`。
- 失败：`CONSTRUCTION_FAILED` ⇒ CR-4e = UNVERIFIED。**不得**为此新增任何延迟注入开关或探针二进制。
