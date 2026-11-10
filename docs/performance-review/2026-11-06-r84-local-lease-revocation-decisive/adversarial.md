# r84 对抗与崩溃恢复矩阵（决策关键子集）

本文件只覆盖 r84 的 pass 条件所需子集：**AM-1 / AM-2 / AM-5 / AM-9 / AM-12** 与
**CR-1 / CR-1r / CR-2 / CR-3 / CR-4（含 CR-4e）**，外加 Gate 0（见 `gate0.md`）与
**构造探针**（§7，在 Gate 0 之前）。R82 的其它对抗项不重跑，原结论保持（见 §5）。

---

## 0. 读法唯一性

- 每条断言只有一种通过读法；出现两种读法时以 `criteria.json` 为准，并在冻结前裁定
  （见 `criteria.json` 的 `self_consistency`）。
- **不得**把未达的字面期望改写成「报告项」；PARTIAL / UNVERIFIED 必须显式记录，且阻止
  correctness = PASS。
- **不得**用 R82 的判据给 r84 的测量判分；R82 的六处判据缺陷在本文件里已按可达性重写。

---

## 1. 错误分类映射（唯一函数）

本 base 不含 R81。撤销/失效后的拒绝状态码**由 worker 返回的文本唯一确定**；
必须先把 `(worker 文本, HTTP, code, audit outcome)` 四元组原样落盘，再按下表取期望。

| # | `worker_text_contains` | 期望 HTTP | 期望 code | 本 base 可达性 |
|---|---|---|---|---|
| 1 | `unknown worker session` | 502 | `upstream_rejected` | 代码层可达（`src/worker_rpc/sessions.rs:324`、`:443`），但 **R82 复验没有观测到它，r84 也不要求观测到**。revision 1 把它标成「R80 G0-3 / AM-1 实测形态」是**归因错误**：实际观测文本是 `worker session closing`（`verification-recheck/evidence/refusal-text.txt`）；`unknown worker session` 只由候选的代码测试覆盖——`tests/statement_worker.rs:2229-2236` 的断言允许 `local ownership revoked or detached` / `worker session closing` / `unknown worker session` 三者之一（swept 与 pass 在同一 tick 竞争，谁先赢是时序）。本行只作「若出现则按此期望判定」 |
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
因此该映射不是任何 r84 项的门槛（`criteria.json` 的 KG-1）。实测到 503 时按第 3 行记录，
但不得据此宣称 R81 已闭合。

<!-- r84-CLAUSE:RI-PIN BEGIN -->
既有钉子（不得改）：`gateway_fenced_write_evidence_test.go:63` 把
`local ownership revoked or detached` 钉为 503 `sql_unavailable`；`:64` 把
`authority operation rejected` 钉为 502 `upstream_rejected`。
<!-- r84-CLAUSE:RI-PIN END -->

---

## 2. 对抗项

### AM-1 authority revoke（撤销）— 层：E2E

<!-- r84-CLAUSE:AM-PROC-1 BEGIN -->
- 构造：候选 `dev.py` 栈 + `interval=50` + `PERI_NATIVE_GATE_TRACE=1`；**协议钉死为 native 显式会话 API**：
  `POST /v1/sql/open {database}` 取 session → `POST /v1/sql/query {session, sql}` 读一行（记录 rows）
  → authority 控制面 `revoke(expected_epoch=当前)` → `get_worker_state` 以 ≤10 ms 间隔轮询
  → 再发一次 `/v1/sql/query`（预期被拒）→ **最后一步 `POST /v1/sql/close {session}` 显式关闭**
  （AM-9 的 `seats==0` 主判据与 G0-3 断言 5 的时序前提）。**不得改用 Hrana pipeline/cursor**：
  Hrana 上只读会话的 close 是 deferred（`session_close_deferred.go:438-446` 的 `deferredCloseEligible`），
  AM-9 的 `deferred_session_close` 全零断言会恒不成立（`criteria.json` 的 SC-27）。
<!-- r84-CLAUSE:AM-PROC-1 END -->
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
  <!-- r84-CLAUSE:AM05-JDG BEGIN -->
  1. 复核 pass 全部报 `errors>0` 且 `revoked=0`；
  2. ledger 每库只打印一条 `outcome=error`，且不出现 `pass_failed` 行；
  3. 同一会话的读在本地 deadline 前继续成功；
  4. 本地 deadline 到期后的拒绝**按 §1 记录**：先记 worker 文本，再取期望
     （本 base 实际文本是 `worker session closing` → 502 `upstream_rejected`；
     503 只在窄窗口可达，不单独作为 pass 条件）；
  5. **必须能分别判定「本地到期」与「复核撤销」**：
     `NATIVE_LEASE_EXPIRED` 的两种形态都算命中：`check()` 版本（`src/ownership/context.rs:74`[cand]）
     与 `description()` 版本（`:118`[cand]，带 `observer=status` 前缀）。判定式是
     **`count(NATIVE_LEASE_EXPIRED) ≥ 1` 且 `count(outcome=revoked) = 0`**：前者必须出现，
     后者必须不出现；两者不是同一份证据里的并列项，也不互为前提。**不得**要求两者同时出现，
     也不得把它们写成合取判定。`markers.json` 落盘两个行号数组。
  <!-- r84-CLAUSE:AM05-JDG END -->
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
  **全零断言的可达性依据**：AM-1 已钉死 native `/v1/sql/*`，`/v1/sql/query` 置 `pristine=false`
  （`platform/gateway_sessions.go:738`）⇒ `deferredCloseEligible()` 为 false
  （`platform/session_close_deferred.go:438`）⇒ close 同步、账户不入账。若执行者改用 Hrana，
  本条不成立，属判据偏离，须写 `deviations.md` 并按 AM-9 判 PARTIAL（SC-27）。
- FAIL：任一计数非 0 且不能归因于未完成的既有 sweep 或未关闭会话；`ownership_failures` 非空。

### AM-12 撤销窗口内的写路径 — 层：前半 E2E；后半 Go 单元

<!-- r84-CLAUSE:AM-PROC-12 BEGIN -->
- 构造（前半，可达）：`CREATE TABLE` + 插入 baseline；revoke（epoch 当前）；
  以 **≤10 ms** 间隔轮询 `get_worker_state`，**一采到 `mode=revoked` 立即**发
  `INSERT INTO <table>(id,note) VALUES (2,'window')`。
<!-- r84-CLAUSE:AM-PROC-12 END -->
- 断言：
  1. INSERT 在派发前被拒：502 `upstream_rejected`（§1 第 2 行）、`execution_completed=false`、
     `may_have_committed=false`、journal `terminal/not_executed`、无 `outcome_unknown`；
  2. 读回只包含插入前的行（窗口内的写没有落库）；
  3. 后半（Go 单元）：`p6_verify_uncertain_test.go:95` 的「真实 native terminal 回复丢失 EOF」
     仍是 502 `outcome_unknown` + `execution_completed=false` + `may_have_committed=false`，
     且既有隔离规则不变；
  4. **平台二进制逐字节相同**：base `e7242ea0` 与候选 `e5607b14` 各在**干净导出树**里用同一条冻结
     命令行构建一次：`cd prototypes/v1/platform && GOOS=darwin GOARCH=arm64 CGO_ENABLED=1
     go build -trimpath -buildvcs=false -o <out>/peri-platform-<side> ./cmd/peri-platform`（go1.27.3），
     两次产物的 sha256 必须**相等**。前置断言：两次 `go version -m <bin>` 都**不得出现任何 `vcs.` 开头的行**
     （`-trimpath` 不关闭 VCS stamping，这是 revision 2 不可达的根因），且模块/依赖行两侧逐字相同。
     两个 sha256 与两份 `go version -m` 全文写进 `adversarial/AM-12/binaries.json`。
     这条在 revision 1 被放宽成「本轮 diff 不触及 Go 生产代码」，**verification 指出这是放宽，
     revision 2 已恢复为硬判据**；候选的 Go 改动只有 `dev.py`（launcher，不进二进制）与两个
     `_test.go`，因此二进制本就应逐字节相同。
     **段级 fallback**：若仍不等，先用 `cmp -l` 记录差异字节数、用 `otool -l` 把偏移映射到段名；
     **全部**差异落在 `__TEXT,__go_buildinfo` 段内时，改判等价断言 =「两侧 `__TEXT,__text` 段字节相同」
     且「两侧非测试 Go 生产源码 diff 为空」；差异越出 `__go_buildinfo` ⇒ 本条 **FAIL**（真实代码差异）。
     三种结果都要把段表与差异偏移落进 `binaries.json`。
<!-- r84-CLAUSE:AM12-FB BEGIN -->
- FAIL：写语句在撤销后仍被派发；窗口内的写落库；提交期未知结果的分类或隔离行为变化；
  base 与候选的平台二进制 sha256 不等**且未按上面的段级 fallback 判为等价**。
  sha256 不等时**必须**先按 fallback 归因（`cmp -l` + `otool -l` 段表 + 非测试 Go 源码 diff），
  只有「差异越出 `__go_buildinfo`」或「`__TEXT,__text` 段字节不同」或「三项条件任一不成立」才判 FAIL；
  归因工具失败（工具链不一致等）回协调者重新冻结，不得就地退回「diff 不触及 Go 生产代码」。
<!-- r84-CLAUSE:AM12-FB END -->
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
  2. **SIGSTOP authority**（阻止 re-grant；authority 是唯一的 grant 执行者，platform 内托管
     gateway/controller/broker，冻结它会连读一起冻结）；
  3. SIGKILL 持有该库的 worker；
  4. 用候选 worker 二进制 + 该 worker 的同一配置**直接重启一个替代 worker**
     （绕过 launcher 的 clean gate；该绕过只用于构造，必须原样记录命令与原因）；
  5. authority 仍暂停时执行读。
- 构造（路径 2，回退）：SIGKILL 两个 worker 后同法重启替代 worker，authority 保持暂停。
- 断言：
<!-- r84-CLAUSE:CR2-NO200 BEGIN -->
  1. 重启后、控制面 re-grant 之前：对该库的读**不得返回 200**，且不得返回任何撤销前的行；
<!-- r84-CLAUSE:CR2-NO200 END -->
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
  第 4–5 步失败）⇒ 必须先读 **CP-CR3 的 base 对照臂**：
  - **两臂都失败** ⇒ CR-3 = **UNVERIFIED**（KG-16，归因「既有缺口」）⇒ correctness = UNVERIFIED ⇒
    round = NOT_PROVEN（`construction_failed` 或 `correctness_unverified`，按失败点取值）；
  - **base 臂成功、候选臂失败** ⇒ CR-3 = **FAIL**（候选回归），round = FAIL；不得用 UNVERIFIED 包住。
  **不得**通过清理 marker 或绕过 clean gate 让它变绿，也不得改判报告项；不得沿用「端到端链路未验证」
  这种无法区分归因的表述（`criteria.json` 的 SC-30）。

### CR-4 复核 pass 期间的 worker 崩溃 — 层：E2E

- kill point（CR-4a..d）：`interval=50` 放大窗口后，在 revoke 之后、读之前 SIGKILL worker。
- kill point（CR-4e）：见下，用 SIGSTOP authority 制造「authority 调用在途」，再以 authority 侧
  Recv-Q 增量证明请求已发出，此刻 SIGKILL。
- 断言：
  - CR-4a：崩溃后服务仍可用（替代 worker 接管或重启成功），下一次 acquire 正常；
  - CR-4b：本地状态可丢弃——重启后不从本地缓存复活已撤销库的会话或行（未 re-grant 前 0 次 200）；
  - CR-4c：`launcher-stop.json` unclean 且 reason 含 `exited without a clean proof`；
<!-- r84-CLAUSE:CR4D-DEF BEGIN -->
  - CR-4d：审计链连续、已 ack 写恰好 1 份；
<!-- r84-CLAUSE:CR4D-DEF END -->
  - CR-4e：击杀点确实落在 `revalidate_leases` 的 authority 调用期间，且崩溃后的断言与 a–d 同口径。

#### CR-4e「复核 pass 在途」被杀（**pass 条件子项，不是 known-gap**）

<!-- r84-CLAUSE:CR4E-TARGET BEGIN -->
- **目标属性不变（缺陷 B）**：本地租约失效窗口内平台不得返回陈旧读，陈旧窗上界仍是一个完整租约 TTL。
<!-- r84-CLAUSE:CR4E-TARGET END -->
  证据取得方式的变化（标定与正式腿分离）不改变这条属性，也不新增任何「不验证平台正确性就能满足」的
  pass 条件。
- 为什么不是 known-gap：协调者的豁免只覆盖 AM-11 与 DEFECT-A-PRIME（SC-20）；CR-4e 在
  revision 1 被降级是**未获授权**的（B4）。revision 2 把它恢复为 CR-4 的子项。
- 为什么可达：revision 1 的理由是「没有可配置的单次调用延迟注入」。那只说明**不能改代码造延迟**；
  从外部 `SIGSTOP` authority 进程同样能让 `get_database_state` 悬停（TCP 已连、响应不来），
  不需要探针二进制、不需要新开关、不改生产代码。
- 不预测时间，改为观察在途请求：
  - 核心不变量：**SIGSTOP 的 authority 不可能写出任何响应** ⇒ 若在 SIGSTOP 之后观察到 worker 新发出
    一次 authority 请求，则该调用在击杀时刻一定在途、一定未完成；
  - 观测：`netstat -an -p tcp` 的 `Recv-Q`。t0 = `kill -STOP <authority_pid>` 之后立刻取基线 `Q0`
    （authority 侧 `127.0.0.1:<AUTH_PORT>` 全部 ESTABLISHED 连接的 `sum(Recv-Q)`），此后按标定第 1 项
    的采样周期（中位 ≤40 ms、p95 ≤60 ms、max ≤80 ms）重取 `Qn`；`Q0 == 0`；标定循环 1 首次 `Qn > 0`
    触发，循环 2–3 与正式腿要求 `Qn ≥ request_bytes`；
  <!-- r84-CLAUSE:CR4E-DNS BEGIN -->
  - 去噪**只允许方案 P**：t0 前 `kill -STOP <platform_pid>`（controller/broker 静默；worker 不受影响，
    击杀后立即 SIGCONT）。**禁止用 `lsof` 做归属或端口集合证据**（未 accept() 的连接会漏列、归属不稳定；revision 3 的方案 A 已删除）；
  <!-- r84-CLAUSE:CR4E-DNS END -->
  - 复核命令是 `get_database_state`（`src/authority_rpc/provider.rs:132-149` 的 `database_state`），
    **不是 `validate_lease`**（后者有 4 个 worker 侧生产调用点：`open_store`、`fresh_deadline`、
    key broker、import CLI；pass 从不发它）。
- 构造（**标定与正式腿分离**）：
  <!-- r84-CLAUSE:CR4E-CAL BEGIN -->
  - 标定：起栈（`interval=1000`、`PERI_NATIVE_GATE_TRACE=1`、**恰好 1 个库** resident 且保持一个 SQL 会话打开）
    → 采样保真（20 次）→ 静默普查（platform SIGSTOP 5 s，只允许 `get_database_state`）→ 每个循环
    `kill -STOP` authority → 取 `Q0 == 0` → 采样至触发（循环 1 `Qn > 0`，循环 2–3 `Qn ≥ request_bytes`）→ 记录 `P_inc` → **保持 STOP** 直到该 pass 汇总行出现
    （`pass > P_inc`、`polled == 1`、`errors >= 1`、`revoked == 0`、`elapsed_us >= 200000`）→ `kill -CONT` authority；3/3 命中；**标定阶段不执行 `kill -9`**。
  <!-- r84-CLAUSE:CR4E-CAL END -->
  <!-- r84-CLAUSE:CR4E-THR BEGIN -->
  - 标定阈值（唯一权威）：`polled == 1`、`errors >= 1`、`revoked == 0`、`elapsed_us >= 200000`；sink 事件 `command="get_database_state"`、`result ∈ {error_or_early_return, unwind}`、`duration_ns >= 200000000`。
  <!-- r84-CLAUSE:CR4E-THR END -->
  <!-- r84-CLAUSE:CR4E-FRM BEGIN -->
  - 正式腿：authority 控制面 `revoke(expected_epoch=当前)`（记录 `t_revoke_reply`）→ `kill -STOP` platform 与 authority（≤100 ms）→ 取 `Q0 == 0` → 采样至 `Qn >= request_bytes`
    → 记录 `t_inc` 与 `P_inc`（同一次采样里最大已打印 pass，要求 `P_inc ≥ 2`）→ **立即 `kill -9` worker**
    （记录 `t_kill_request`、`t_kill_done`）→ `kill -CONT` platform（保持 authority STOP）
    → 读被杀 worker stderr 的 `P_kill = max(pass)`，要求 `P_kill == P_inc`；且 `pass = P_inc + 1` 的汇总行不存在
    → 阶段 A：替代 worker `databases == []`、读确定性非 200、0 次 200 → `kill -CONT` authority → 阶段 B：re-grant 后 200 且无旧行
    → `kill.json` 完整落盘 → 按 a–d 口径验证重启后的行为；断言 `t_kill_request − t_inc ≤ 60 ms`。
  <!-- r84-CLAUSE:CR4E-FRM END -->
<!-- r84-CLAUSE:CR4E-FRM-I BEGIN -->
- 断言：① CP-CR4E = CONSTRUCTED（3/3，含采样保真、静默普查、阻塞证明三组；任何一组不成立是
  `CONSTRUCTION_FAILED`，不是重试）；② 正式腿触发是 `Q0 == 0` 且 `Qn ≥ request_bytes`，
  `kill.json` 含 Q0/Qn/request_bytes/t_inc/P_inc/t_kill_request/t_kill_done/t_revoke_reply/t_cont；
  ③「在途且未完成」：`t_kill_request < t_cont`、`t_kill_done < t_cont`、`t_kill_request − t_inc ≤ 60 ms`，
  且标定采样 p95 ≤60 ms ⇒ 写入到击杀 ≤120 ms < call budget 250 ms；④ `P_kill == P_inc ≥ 2`；
  ⑤ 重启后 a–d 成立。
- 正式腿**不得**要求 `errors≥1`，**不得**要求 `elapsed_us >= 200000`，**不得**要求被杀 pass 的汇总行或被杀 worker 的 sink 事件
  （被 SIGKILL 的进程不会写 Drop 事件）；正式腿不得引用 `errors` 与 `elapsed_us`（它们只属于标定）。
<!-- r84-CLAUSE:CR4E-FRM-I END -->
- 不可达处理（两种情形，不得混写）：
  ① **标定不成立**（采样保真 / 静默普查 / 阻塞证明 / request_bytes 一致性任一失败）⇒
     `CP-CR4E` 的 `CONSTRUCTION_FAILED` ⇒ round = NOT_PROVEN，reason 双写 `{construction_failed, not_run}`，
     不得进入 Gate 0；
  ② **标定成立但正式腿 3 次都没命中**（`Qn−Q0 < request_bytes` 超时、`P_kill != P_inc`、
     `t_kill ≥ t_cont`、`t_kill − t_inc > 60 ms`、`kill.json` 不完整）⇒ CR-4e = **UNVERIFIED**
     （`correctness_unverified` ⇒ round = NOT_PROVEN）；允许新栈新卷重试，上限 3 次尝试
     （与 `performance.verdict_rules.retest_rule` 同口径）。
  两种情形都登记 KG-6。**不得**改判报告项，**不得**新增延迟注入开关或探针二进制，**不得**回退到
  `delay(pass)`/`Q̂` 的时间预测；**只有用户明确授权**才能把它移入 known-gap。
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
  - 理由：这六项在 R82 已定型，重跑不改变 r84 的决策（缺陷 B 的性能代价 + 崩溃恢复 + 六处判据
    缺陷复核），却会把窗口翻倍并引入更多宿主噪声。报告必须写明「本轮未重跑」，不得写成 PASS。
- **明确排除**（来自**协调者授权**，不是范围缩减）：
  - AM-11 重复行（真实缺陷、与缺陷 B 正交，KG-13）；
  - 缺陷 A′（`worker session closing` 未入短语表，KG-1）。
  二者必须引用 R82 的记录；在本轮构造中被再次观测到时必须如实报告，但不得据此判 r84 FAIL（SC-20）。
- **CR-4e 没有被排除**：它在 revision 2 恢复为 CR-4 的 pass 条件子项（见 §3 CR-4e）。
- **T1–T4**：`session_validation_adversarial.rs` 只有 T1–T4（`:8`/`:10`/`:14`/`:17`），
  T5/T6 不存在，不虚构（KG-11、SC-15）。

---

## 6. 状态判定与汇总

- 对抗/崩溃恢复项允许 `PASS|PARTIAL|FAIL|UNVERIFIED`；Gate 0 只允许 `PASS|FAIL`。
- 汇总文件：`adversarial/adversarial-results.json` 与 `crash-recovery/cr-results.json`，
  每项含 `id`、`status`、`assertions[]`、`evidence[]`、`deviation`。
- 任一 `PARTIAL` / `UNVERIFIED` ⇒ correctness 不得为 PASS；任一 `FAIL`（安全不变量被破）⇒ round = FAIL。
<!-- r84-CLAUSE:UNV-CHAIN BEGIN -->
- **round 合成**（`criteria.json` 的 `verdict.round_rules`）：correctness = **UNVERIFIED** 且
  performance = PASS ⇒ round = **NOT_PROVEN（reason = `correctness_unverified`）**，
  **不得合入**。这条覆盖「performance 已过但 correctness 没证到」的格子，避免出现无结论的空白。
- `UNVERIFIED` 的两个来源都要在结论里写明：① 对应 construction probe 项 `CONSTRUCTION_FAILED`；
  ② 该项声明的可达层在环境里执行不了（如 CR-2 的两条路径都失败）。
- **没跑不等于通过**：构造失败或 Gate 0 未全 PASS 时 performance 根本不会开跑，performance 记
  `NOT_PROVEN（not_run）`；round 由 `construction_failed`/`correctness_unverified` 与 `not_run`
  两个 reason 共同给出 NOT_PROVEN（correctness=FAIL 时则为 FAIL）。
<!-- r84-CLAUSE:UNV-CHAIN END -->

---

## 7. 构造探针（construction probe，在 Gate 0 之前）

**不是性能腿**：不计入 `measurement_legs_at_freeze`（仍为 0），其数字不得作为性能结论。
顺序固定 `CP-CR2 → CP-CR3 → CP-CR4E`，每项独立 run-dir 与独立卷。
任一项 `CONSTRUCTION_FAILED` ⇒ **停止本轮，不得进入 Gate 0**（`protocol.md` §13），
round 记 NOT_PROVEN，reason 双写 `{construction_failed, not_run}`（此时 performance 从未开跑）。

### CP-CR2（服务 CR-2）

- 目标：证明「`SIGSTOP` authority + 用 launcher 记录的 argv 起替代 worker」真的可执行。
<!-- r84-CLAUSE:CPCR2-ARGV BEGIN -->
- 命令：正常起栈（`interval=50`、trace 开）→ 从 `<run-dir>/launcher-startup-attempt.json` 取该 worker 的
  六元组（`[<rust>, "owned-worker", "http://<authority>", <cache>, <worker-a>, <address>]`）。该文件是
  `{payload, mac}` **信封**（`dev.py:597-602` 的 `signed_owned_identity`、写入点 `:2140-2143`）：
  必须按 `dev.py:1194-1209` 的 `read_signed_private` 等价流程，用 `<run-dir>/keys/owned-proof.key`
  验 HMAC-SHA256 后取 `json.loads(payload)["commands"]["worker-a"]`（`dev.py:546-556` 的 `recorded_argv`；
  来源是 `dev.py:3047-3062` 记录、`:2140-2143` 落盘，**不是** `launch.json`——后者只有
  backend/storage_identity/listen/tls/authority/workers{…}，见 `:2898-2916`）→ 按 `criteria.json` 的 `revision_4.numeric_authority.cp_cr2.env` 逐键组装
  environ（token 取自 `launch.json` 的 `workers[<id>]`，`PERI_KMS_ENDPOINT` 取自
  `platform.json` 的 `broker_listen`；与原进程 `ps -Eww` 对照，差异落盘）→ `SIGSTOP` **authority**
  （不是 platform：platform 内托管 gateway/controller/broker）→ `SIGKILL` worker →
  用六元组直接起替代 worker（不过 launcher clean gate）→ 用 **control token** 调 `POST /control`
  取 `get_worker_state`（body 见 `criteria.json` 的 `cp_cr2.state_command`），同时对平台发一次
  `/v1/sql/open` + `/v1/sql/query` 观察读。
<!-- r84-CLAUSE:CPCR2-ARGV END -->
- 成功判据：**阶段 A**（authority 冻结、re-grant 之前）替代 worker 在 ≤10 s 内监听其 address；
  `get_worker_state` 返回 200 且 `databases == []`（替代 worker 没有 ownership context，
  `src/ownership/runtime.rs:184`、`:271-300`）；那次读返回一个**确定的非 200 状态码**
  （403/409/502/503 之一，本阶段只要求「能判读」）；authority 冻结期间 `get_database_state` 不可用。
  **阶段 B**（SIGCONT 后）`databases` 含目标库且 `epoch == revoke 前 + 1`，读返回 200。
- 失败：`CONSTRUCTION_FAILED` ⇒ CR-2 = UNVERIFIED（KG-15）。**不允许**用「由另一 worker 接管」
  替代（SC-19）。阶段 A 的空数组是**期望成立**的断言，不是失败条件（SC-29）。

### CP-CR3（服务 CR-3）

- 目标：证明「会话保持打开 + SIGKILL 平台 ⇒ 启动恢复隔离 ⇒ 受支持路径释放 ⇒ 正常重启可服务」
  这条链在本 base 上走得通。
- 命令：**第 0 步（base 对照臂，revision 3 新增）** 用 **base 二进制**（平台 base `e7242ea0` 构建、
  worker base `e7242ea0` 构建）在同一 fixture 上完整跑一遍第 1–5 步，产物写
  `crash-recovery/CONSTRUCTION/CP-CR3/base-control/`（只用于归因，不参与性能或安全判定）
<!-- r84-CLAUSE:CR3-PROC BEGIN -->
  → 起栈（`interval=50`）→ **保持会话打开**读一行 → 控制面 revoke → 复核之前 `SIGKILL` 平台
<!-- r84-CLAUSE:CR3-PROC END -->
  → 直接重启平台并记录读的状态码与 `/v1/metrics` 隔离读数 → `operations/decision` →
  `operations/retire-local` → `isolation/release`（或 `peri recover`，帮助文本
  `dev.py:3587`，候选提交行号）→ 再正常重启并做一次成功读
  → **第 6 步归因判定**：候选臂成功 ⇒ CP-CR3 CONSTRUCTED；候选失败而 base 成功 ⇒ CONSTRUCTED、
  CR-3 = FAIL；两臂都失败 ⇒ CONSTRUCTION_FAILED、CR-3 = UNVERIFIED（既有缺口）。
- 成功判据：观察到隔离（409 `database_isolated` 或 metrics 的隔离记录）且能归因到
  「pending open 未结算」（`prototypes/v1/platform/state.go:82-104`）；三条释放命令 exit 0 且输出留档；
  重启后一次成功读；marker 目录未被删除；两臂使用同一 run-dir 结构/同一组命令/同一 fixture，
  且 exit code、响应码、marker 全量 sha256 清单、隔离记录全部落盘供逐条比对。
- 失败：`CONSTRUCTION_FAILED`。**这是已知可能结果**——CLAUDE.md 明写「隔离释放后正常重启」的
  端到端验证尚未跑通。**但必须先读 base 对照臂**：两臂都失败 ⇒ CR-3 = UNVERIFIED（KG-16，
  既有缺口），round = NOT_PROVEN；base 成功而候选失败 ⇒ CR-3 = **FAIL**（候选回归），round = FAIL，
  不得用 UNVERIFIED 包住。
  **不得**为了通过而清理 marker 或绕过 clean gate。

### CP-CR4E（服务 CR-4e）

- 目标：标定「authority 被 SIGSTOP 后，authority 侧 `Recv-Q` 出现增量」这条观测链可用，并证明它观测到的
  确实是复核 pass 发出的 `get_database_state`（不是别的流量）。**本项只承载标定**；正式击杀见 §3 CR-4e。
- 命令：起栈（`interval=1000`、trace 开、**恰好 1 个库** resident 且被 acquire、保持一个 SQL 会话打开；
  用 `get_worker_state` 断言 `databases` 长度 == 1 且 `mode ∈ {writer, readonly}`）→ 采样保真 20 次
  （中位 ≤40 / p95 ≤60 / max ≤80 ms）→ 静默普查（`kill -STOP` platform 5 s，只允许
  `event="authority_rpc_link"` 且 `command=get_database_state` 的事件，`dropped==0`、`write_errors==0`）
  <!-- r84-CLAUSE:CR4E-CAL-7 BEGIN -->
  → 每个循环 `kill -STOP` authority → 取 `Q0 == 0` → 采样至触发（循环 1 `Qn > 0`，循环 2–3 `Qn ≥ request_bytes`）→ 记录 `P_inc` → **保持 STOP** 直到该 pass 汇总行出现
  （`pass > P_inc`、`polled == 1`、`errors >= 1`、`revoked == 0`、`elapsed_us >= 200000`）
  → 记录峰值 `Qn_peak` 并校验 `request_bytes` 三次相同 → `kill -CONT` authority → 10 s 内出现
  `errors==0` 的新汇总行且 `get_worker_state` 200 → 3/3 命中。**标定阶段不执行 `kill -9`。**
  <!-- r84-CLAUSE:CR4E-CAL-7 END -->
  <!-- r84-CLAUSE:CR4E-THR-7 BEGIN -->
  标定阈值（唯一权威）：`polled == 1`、`errors >= 1`、`revoked == 0`、`elapsed_us >= 200000`；sink 事件 `command="get_database_state"`、`result ∈ {error_or_early_return, unwind}`、`duration_ns >= 200000000`。
  <!-- r84-CLAUSE:CR4E-THR-7 END -->
- 成功判据：3/3 命中且每次 `Qn > 0`（循环 1）/ `Qn ≥ request_bytes`（循环 2–3）有记录；采样保真与静默普查
  全部成立；每次命中的汇总行满足上述字段；无 `pass_failed`；`request_bytes` 三次相同且 >0。
<!-- r84-CLAUSE:CR4E-CLS BEGIN -->
- 失败：`CONSTRUCTION_FAILED` ⇒ CR-4e 走情形 1（round = NOT_PROVEN，reason 双写
  `{construction_failed, not_run}`），不得进入 Gate 0；标定成立但正式腿 3 次都没命中 ⇒ CR-4e = `UNVERIFIED` ⇒
  round = NOT_PROVEN（`correctness_unverified`）。**不得**为此新增任何延迟注入开关或探针二进制，
  也不得回退到 `delay(pass)` 的时间预测。
<!-- r84-CLAUSE:CR4E-CLS END -->

---

## 8. r84 的正文继承关系（读法）

`criteria.json → correctness.adversarial` 在 r84 与 R83 之间**逐字节相同**（同一 `classification_matrix`、
同一 `items` 列表、同一 `status_function`）。本文件的 §0–§7 因此逐字继承自适应文本，只做了三类
非规范改名：标题、证据目录路径（`2026-11-06-r84-…`）、`<!-- r84-CLAUSE:… -->` 标记前缀。
`criteria.json → clauses.pinned` 里 6 条落在 `adversarial.md` 的句子在改名前后出现次数不变
（写入前用脚本逐条比对，0 处变化）。**规范含义以 `criteria.json` 为准**；
§9 与 §10 是 r84 追加的执行编排，不改任何断言。

## 9. 执行阶段归属（r84）

| 项 | 阶段 A（本目录已做） | 阶段 B / 验证阶段 |
|---|---|---|
| AM-1 / AM-2 / AM-5 / AM-9 / AM-12 | 只写清构造、断言、证据路径与脚本接口；**不实跑** | 按本文件 §2 逐项执行，写 `adversarial/<ID>/` |
| CR-1 / CR-1r / CR-2 / CR-3 / CR-4（含 CR-4e） | 只写清构造与判据；**不实跑** | 按 §3 执行，写 `crash-recovery/<ID>/`；其 `launcher-stop.json` **必须 unclean** 且 reason 含 `exited without a clean proof` |
| 构造探针 CP-CR2 / CP-CR3 / CP-CR4E | **未执行**（偏离，见 `gate0.md` 开头） | 必须在任何性能腿之前执行；任一项 `CONSTRUCTION_FAILED` ⇒ 本轮停止，`performance` 记 `NP-NOT-RUN` |
| checker 注入矩阵（§10） | 只列注入方式、期望反应与证据路径；准备脚本随 `adversarial/scripts/` 提交 | 在完整 campaign 证据上执行注入，逐项记录 CAUGHT/MISSED |

阶段 A 不产生任何 `adversarial-results.json`、`crash-recovery/*.json`；本文件里的断言不是实测值。

## 10. checker 注入矩阵（v7/v7b 已验证：4 项注入 + 2 个反向对照）

目的：证明 `checks/check.py` 对**被篡改的证据**给出确定的 FAIL，而**干净证据**不被误判。
注入全部作用在 campaign 证据的副本上（绝不改真实腿目录），每项必须先记录基线输出，再记录注入后
新增的非 PASS 行。v7 的实测清单与本轮要复跑的六项如下（`verify-v7/out/*.out` 是上一轮的执行留证）：

| # | 注入名 | 注入方式（对证据副本） | 期望 checker 反应 | 上一轮实测 | 证据路径 |
|---|---|---|---|---|---|
| 1 | `08a-502` | 在一条 H1 腿的 `raw.jsonl` 追加一条 `phase=warmup` 且 `status=502` 的记录（同步 LEDGER 的 `raw_sha256`，避免 G6.8 先抢答） | `FAIL G5.1 … HTTP 502`（`fail_conditions[0]`），**不是 void、不得重跑** | CAUGHT `G2.10,G5.1,G6.8` | `verify-v7/out/g5-502.out`、`g5b-502.out` |
| 2 | `08b-audit-chain` | 在一条 L1 腿的 `meta.json.audit_chain` 写 `{head_equals_tail:false, gaps:2}` | `FAIL G5.2 audit chain discontinuous`（`fail_conditions[1]`） | CAUGHT `G5.2` | `verify-v7/out/g5-chain.out`、`g5b-chain.out` |
| 3 | `08c-seats` | 两条腿的 `metrics.json.after.platform.session_seats` 改成 `3` | `FAIL G5.3 seats/permits not zero` | CAUGHT `G5.3` | `verify-v7/out/g5-seats.out` |
| 4 | `07b-perfresults-tm10` | 把 `legs/perf-results.json` 的 `F_over_C_tm10` 改成 `1.0`（声明值 ≠ 重算值） | `FAIL G3.7 declared/recomputed mismatches`，该门 `NP-EFFICACY` | CAUGHT `G3.7` | `verify-v7/out/ei.out`、`c6.out` |
| 5 | `x3-meta-arm`（反向对照） | 把一条腿 `meta.json.arm` 改成另一个臂（消息与目录名不一致） | `FAIL G2.13 … arm mismatch`；**干净证据下这一行必须为绿**，否则是误报 | CAUGHT `G2.13` | `verify-v7/out/c7.out`、`campA.out`/`campB.out` |
| 6 | `n3-arm-swap`（反向对照） | 交换两条腿的 `summary.json` 与 `raw.jsonl` 归属（臂/序号互换） | `FAIL G2.12,G6.8`；**干净证据下必须不触发** | CAUGHT `G2.12,G6.8` | `verify-v7/out/camp1.out`、`campfail.out` |

要求：

1. 六项的**注入后新增非 PASS 行**必须逐条落盘（`adversarial/scripts/inject_matrix.py` 的输出，
   阶段 B 提交）；不得只写「已捕获」。
2. 每项必须先跑一次**未注入基线**；基线已有的 FAIL/NOT_PROVEN 行不得算作注入命中
   （v7 第二轮就因 `mkcamp.py` 的冻结时刻过期而出现「注入被误判 MISSED」，见 `verify-v7/v7-audit.md`）。
3. `checks/check.py` 不在 `check-pins.json → frozen_files`（只有 7 项）：运行时必须记录
   `sha256(checks/check.py)` 并与 `freeze.json.checker.sha256` 比对；不符即本矩阵作废。
4. 第 1–3 项是 **FAIL**（不可重跑）；注入后若出现「六门全 PASS + 总判决 PASS」即证明 checker
   存在折叠缺陷，必须登记为阻断项，不得改判据。
5. 反向对照（第 5、6 项）的意义是同时观察**干净**证据：干净证据下这两行必须为绿；
   若为红，说明判据本身不可用，按判据缺陷回协调者。
6. 全部注入只在副本上进行；真实 `legs/` 目录与 `LEDGER.jsonl` 在注入前后 sha256 必须不变。
