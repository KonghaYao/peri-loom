# R83 Gate 0：机制核验（先于任何 A/B）

Gate 0 是**前置门**：8 项必须全部 `PASS` 才能开始性能腿。
**状态词表只有 `PASS` 与 `FAIL`**（`criteria.json` 的 FIX-6）。`PARTIAL` / `UNVERIFIED`
只允许出现在对抗与崩溃恢复项；Gate 0 里任何断言不可达，必须在冻结前改写或删除，
不得在执行时用第三值兜底。

**进入条件**：`criteria.json` 的 `correctness.construction_probe`（CP-CR2 / CP-CR3 / CP-CR4E）
必须先全部 `CONSTRUCTED`。任一项 `CONSTRUCTION_FAILED` 即停止本轮，**不得进入 Gate 0**
（`protocol.md` §13）。构造探针不是性能腿，不计入 `measurement_legs`。

---

## 0. 共同准备

### 0.1 仪器（只在 Gate 0 用；性能腿全程关闭）

| 开关 | 用途 |
|---|---|
| `PERI_NATIVE_GATE_TRACE=1` | worker stderr 的 `NATIVE_LEASE_REVALIDATE` 汇总行与逐库 `lease_revalidation` 行；**也是 `NATIVE_LEASE_EXPIRED`（本地到期）唯一的打印条件** |
| `PERI_DIAG_SLOW=1` + `PERI_DIAG_DIR=<私有目录>` + `PERI_DIAG_RPC_LINK=1` | 既有 authority_rpc_link sink（`event=authority_rpc_link` 且 `command` / `duration_ns` / `result` / `parent_id_status`；事件由 `#[serde(flatten)]` 展平，字段名是扁平的 `command`，**没有**嵌套 detail 对象；**不是新增计数** |

上述四个开关在**计时窗口内必须全关**（void 条件之一）。

### 0.2 trace 契约（逐字）

```
NATIVE_LEASE_REVALIDATE pass=<u64> interval_ms=<u64> polled=<u64> skipped=<u64> ok=<u64> revoked=<u64> mismatch=<u64> errors=<u64> elapsed_us=<u128>
```

出处：`src/ownership/runtime.rs:517-523`（候选提交 `e5607b14`），受 `PERI_NATIVE_GATE_TRACE=1` 控制。
逐库行：

- `level=warn event=lease_revalidation outcome=revoked database=<tenant>/<database> reason=<redeemed|superseded>`（`:503-506`）
- `level=warn event=lease_revalidation outcome=error database=<tenant>/<database> error=<...>`（`:550-555`）
- `level=info event=lease_revalidation outcome=recovered databases=<n>`（`:559-562`）
- `level=error event=lease_revalidation outcome=pass_failed reason=<...>`（`src/worker_rpc/server.rs:248-250`）
- `NATIVE_LEASE_EXPIRED pid=<pid> now_ms=<u64> deadline_ms=<u64> mode=<Mode> binding=<json>`（`src/ownership/context.rs:74`；本地租约 deadline 到期时打印，条件是 `PERI_NATIVE_GATE_TRACE=1` 且 `mode != Revoked`）

`reason` 的取值是 `redeemed` / `superseded`（`redeemed` 是代码原文）。**本 base 不存在
`reason=expired`**——本地到期只由 `NATIVE_LEASE_EXPIRED` 行标识（`criteria.json` 的 KG-6a）。

### 0.3 时间推导（G0-1 的计数区间）

`lease_revalidation_delay` 的乘数 ∈ `[0.800, 1.000]`（`permille = 800 + sample % 201`，
`src/ownership/runtime.rs:83-87`），且下一次 due 在本次 pass 结束后计算；watchdog 每轮
`sleep(100 ms)`（`src/worker_rpc/server.rs:294`），首个 pass 在 watchdog 启动时立即执行
（`revalidation_due = Instant::now()`，`server.rs:235`）。于是：

```
n_lo_theory  = floor(W / (I + tick))      # 每周期最长 = I + 一次 tick 越过
n_hi_theory  = 1 + floor(W / (0.8 × I))   # 每周期最短 = 0.8×I，+1 为首个立即 pass
断言区间      = [floor(0.8 × n_lo_theory), n_hi_theory]
```

代入 `W = 30000 ms`、`I = 1000 ms`、`tick = 100 ms` ⇒ `n_lo_theory = floor(30000/1100) = 27`、
`n_hi_theory = 1 + floor(30000/800) = 38` ⇒ 断言区间 **`[floor(0.8×27)=21, 38]`**。相邻间隔的上界是 `interval + min(interval, 500 ms) + 100 ms`
（`interval=1000` 时 1600 ms）。检测上界统一写 `≤ 2×interval = 2 s`（SC-13）。

**窗口规则**：窗口时长必须由 trace 首末行的时间代理算出实测 `W` 再代入公式，不得直接假设 30 s；
实测 `W < 10×I` 时该窗口不作为 G0-1 证据（延长时间重跑，不判候选 FAIL）。

### 0.4 时间戳代理

trace 行本身没有时间戳。需要时点时，用同一 pass 的 `get_database_state` 事件 `ts_unix_ms`
作代理（每个 pass 在 `polled=1` 时恰好一次），误差为微秒级；采样脚本必须记录配对关系。

---

## G0-1 周期真实存在且与 interval 一致

- 臂：F（`interval=1000`），单库，窗口 ≥ 10×interval（≥10 s；建议 30 s）。
- 断言（全部成立才 PASS）：
  1. 窗口内 `NATIVE_LEASE_REVALIDATE` 行数 ∈ `[floor(0.8 × n_lo_theory), n_hi_theory]`，
     公式与代入见 §0.3；`W=30 s`、`I=1000` ⇒ **`[21, 38]`**（不再写「≥8」这种与 0.8×理论值
     矛盾的散数）；
  2. `pass` 从 1 起严格连续 +1，无缺号、无重复；
  3. 相邻 pass 的时间代理间隔 ∈ `[775, 1600]` ms；
  4. 每行 `interval_ms=1000`；
  5. 每行含全部 9 个字段且字段名逐字匹配。
- FAIL 条件：出现 `pass_failed` 行；任何间隔 < 775 ms；行数落在断言区间之外（先用实测 `W`
  重算区间再判）。
- 数据来源：`gate0/raw/g0-1-trace.log` + 配对表；判定函数：逐行解析后按上述 5 条求 AND。

---

## G0-2 复核真的访问 authority，且请求路径零新增

- 断言（全部成立才 PASS）：
  1. 窗口内 `event="authority_rpc_link"` 且 `command=get_database_state` 的事件数 = 各行 `polled` 之和（±10%）。**计数前提**：只统计 `event == "authority_rpc_link"` 的行（同一 jsonl 里还有 `peri-slow-v1` 事件）；`rust-slow-<pid>.status.json` 必须 `dropped == 0` 且 `write_errors == 0`，否则该窗口作废；
  2. F 臂 `event="authority_rpc_link"` 且 `command=validate_session` 的事件数 = 0；
  3. `event="authority_rpc_link"` 且 `command=validate_lease` 的事件在**稳定窗口**内全部来自 acquire/renew 上下文：
     (a) 窗口内**不得发生数据库加载**——参与 burst 的库在窗口开始前已 acquire 并保持 resident，
     `RemoteAuthorityProvider::open_store` 不再被调用；(b) 每个 `validate_lease` 事件的
     `parent_id_status` 为 `absent`（控制面路径），或该事件的 parent 不在 burst 的 SQL
     request id 集合内；
  4. A 臂在同一 burst（20 条 F1）下 `validate_session ≈ 1.0/请求`（±10%）——仪器有效性对照；
  5. `get_database_state` 的 `duration_ns`：p50 ≤ 10 ms、p95 ≤ 50 ms、`result=ok` ≥ 99%；
  <!-- R83-CLAUSE:G02-DIFF BEGIN -->
  6. **候选 diff 的每一处生产代码改动都落在复核路径上**（任一不成立 ⇒ G0-2 FAIL）：
     (a1) `git diff --name-only 5f811433 e5607b14 -- prototypes/v1/src`（`LC_ALL=C sort`）恰好 6 项：
          `prototypes/v1/src/authority_rpc/provider.rs`、`prototypes/v1/src/ownership.rs`、
          `prototypes/v1/src/ownership/runtime.rs`、`prototypes/v1/src/ownership/runtime_tests.rs`、
          `prototypes/v1/src/ownership/tests/session_validation_adversarial.rs`、
          `prototypes/v1/src/worker_rpc/server.rs`；
     (a2) `-- prototypes/v1/tests` 恰好 3 项：`prototypes/v1/tests/lease_revalidation.rs`、
          `prototypes/v1/tests/p4_runtime_helpers/remote.rs`、`prototypes/v1/tests/statement_worker.rs`；
     (a3) `-- prototypes/v1/platform` 恰好 3 项：`prototypes/v1/platform/dev.py`、
          `prototypes/v1/platform/gateway_fenced_write_evidence_test.go`、
          `prototypes/v1/platform/test_dev_sql_observer.py`；
     (a4) 无 pathspec 的全仓 `git diff --name-only 5f811433 e5607b14` 恰好 12 项 = (a1)∪(a2)∪(a3)；
     (b) `git diff -U0 … -- prototypes/v1/src/authority_rpc/provider.rs` 只有两个 hunk：
          `@@ -4 +4,3 @@`（3+/1−，import 改写）与 `@@ -122,0 +125,25 @@`（25+/0−，覆盖 125–149；
          125 空行、126–131 doc、132 签名、149 闭合），合计 28 条 `+`、1 条 `-`；
          除 import 的 3 条外其余 `+` 行全在 125–149；
     (c) `git diff --stat … -- prototypes/v1/src/ownership/provider.rs prototypes/v1/src/ownership/context.rs prototypes/v1/src/session` 为空（必须用完整路径：相对路径从仓库根执行会因路径不存在而给出空输出，形成假通过）。
  <!-- R83-CLAUSE:G02-DIFF END -->
- **窗口性风险与处理**：`validate_lease` 有第二个调用点——`open_store`
  （`src/authority_rpc/provider.rs:163`[cand]；base `e7242ea0` 为 `:136`）也会调它，而 sink 的 parent 取自线程局部
  `CONTEXT.request_id`（`src/slow_diagnostics/rpc_link.rs:84-87`），所以加载期间发生的
  `validate_lease` 会带上 SQL 请求的 parent id。若窗口内出现 parent 落在 burst SQL request id
  上的 `validate_lease`，或从 worker 日志/指标看到期间发生过 DB 加载，则该窗口**作废**
  （延长预热后重跑），**不判候选 FAIL**。每条腿必须在 leg 记录里写出「窗口内是否发生加载」
  的判定依据（激活计数/加载日志），缺失即 PARTIAL。
- FAIL 条件：F 臂负载窗口出现任何 `validate_session`；事件数与 `polled` 之和不符；六条机械检查（a1/a2/a3/a4/b/c）任一不成立。
- 数据来源：sink JSONL（只统计 `event == "authority_rpc_link"` 的行）+ 六条 diff 检查的原始输出
  （写 `gate0/raw/g0-2-diff.txt`）：三条 pathspec 的 `git diff --name-only -- prototypes/v1/{src,tests,platform}`、
  无 pathspec 的全仓 `git diff --name-only`、`git diff -U0 … -- prototypes/v1/src/authority_rpc/provider.rs`、
  `git diff --stat … -- prototypes/v1/src/ownership/provider.rs prototypes/v1/src/ownership/context.rs prototypes/v1/src/session`。

---

## G0-3 撤销动作可见且粒度正确

- 构造：`interval=50`；authority 控制面 `revoke(expected_epoch=当前)`；
  同时以 **≤10 ms** 间隔轮询 `get_worker_state`（R82 的 60–85 ms 采样间隔是漏采的原因）。
- 断言（全部成立才 PASS）：
  1. revoke 后 ≤ `2×50 + 300 = 400 ms` 内出现
     `level=warn … outcome=revoked database=<tenant>/<database> reason=redeemed`；
  2. 下一个汇总行 `revoked=1`、`mismatch=0`；
  3. **3a 撤销不改 `epoch`（观测点 A）**：采样序列中存在一个点同时满足 `mode=revoked`、
     `remaining_ttl_ms=0`、且 **`epoch == revoke 前的 epoch`**。
     依据：`stop()` 只做 `generation += 1`、`deadline_ms = 0`、`mode = Revoked`，**不动
     `binding.epoch`**（`src/ownership/runtime.rs:923-948`，候选提交）；authority 的 `revoke`
     返回 `request.expected_epoch`（`src/authority/lease_commands.rs:211-240`）；
  4. **3b re-grant 才 +1（观测点 B）**：re-grant 之后的**另一次**采样满足
     `epoch == revoke 前的 epoch + 1`，且该点 `mode` 为 `acquiring` 或更高。
     依据：只有 re-grant 的 `acquire` 把 `state.binding` 设为新 lease 并把 `mode` 置
     `Acquiring`（`src/ownership/runtime.rs:799-801`）；
  5. 平台 `session_seats` 按文档语义判定（SC-17 / RL-3，**可达性修正**）：
     - G0-3 的构造**自带**一个显式会话——用 `/v1/sql/open` + `/v1/sql/query` 建一个会话
       （与 AM-1 无关，Gate 0 早于对抗项），revoke/re-grant 流程结束后 `POST /v1/sql/close` 关闭它；
     - 主判据：`seats_after_close == 0` 且在 ≤2 s 内观察到（采样间隔 ≤500 ms）；
     - 次判据（仅当执行者选择不 close）：必须跑显式空闲腿 `idle_leg`——从最后一个会话 open
       时刻起算，窗口 = 300 s + 30 s 宽限，采样间隔 ≤10 s，序列逐点落盘，末次采样为 0。
       **不得**只声明「等 5 分钟」而没有序列（平台语义见 `platform/gateway_native_idle.go:11`、
       `platform/hrana_http.go:38`；座位语义见 `platform/metrics.go:98`、`admission.go:342-348`）；
<!-- R83-CLAUSE:G03-BASE BEGIN -->
     - **不得**把 revoke 之前的读数当作基线；
<!-- R83-CLAUSE:G03-BASE END -->
  6. 粒度：多库场景下未被撤销的库 `ok` 计数不减、无其 `revoked` 行。
- **两点观测规则**：3a 与 3b 是**两次独立观测**，各自判定，**不得要求同一个 worker state 快照
  同时成立**。`gate0/gate0-results.json` 里 G0-3 的 `assertions[]` 必须把 3a 与 3b 拆成两行，
  各有 `observed` 与 `pass`；只写一行合并判定视为判据偏离，记入 `deviations.md`。
  R82 复验证据（`verification-recheck/evidence/g0-3-round2.json`）：revoke 前 `epoch=3`；
  `first_revoked_sample={t_ms:53.7, mode:"revoked", ttl:0, epoch:3}`；`t=74.9 ms` 才出现
  `mode:"acquiring", epoch:4`。
- FAIL 条件：撤销后同一会话仍返回旧行；撤销扩散到未撤销的库。
<!-- R83-CLAUSE:G03-VOID BEGIN -->
- **采样缺口处理**：若完整采样序列里一次都没采到 `mode=revoked`，或 3a/3b 任一条找不到对应
  采样点，必须把序列原样落盘并按「判据/采样缺陷」回到协调者，而不是直接判候选 FAIL。
<!-- R83-CLAUSE:G03-VOID END -->
- 数据来源：worker stderr、`gate0/raw/g0-3-polls.json`、平台 `/v1/metrics`。

---

## G0-4 误撤销为 0（守住续租窗口）

- 构造：`interval=50` 跑 F1 循环；同时让控制面正常续租
  （`controller/reconcile_grants.go:59` 的 `planRenew` → `:135` 的 `authorityCall`）。
- 断言（全部成立才 PASS）：
  1. 窗口内所有汇总行 `revoked=0` 且 `mismatch=0`；
  2. 同一会话的请求 100% 成功（无 4xx/5xx、无 `outcome_unknown`）；
  3. **authority `binding.renewal_sequence` 在窗口内增量 ≥10**（窗口前后各读一次）；
  4. **`validate_lease` 的 sink 事件 ≥1，且全部与 burst 的客户端 request id 无交集**。
     **窗口性风险按 G0-2 的 `void_on_db_load` 同一口径处理**：`open_store` 也会调 `validate_lease`
     （`src/authority_rpc/provider.rs:163`[cand]），其 parent 取自线程局部 `CONTEXT.request_id`
     （`src/slow_diagnostics/rpc_link.rs:84-87`）⇒ 若窗口内出现 parent 落在 burst SQL request id 上的
     `validate_lease`，或观察到期间发生过 DB 加载，该窗口**作废重跑，不判候选 FAIL**；
     每条腿必须写出「窗口内是否发生加载」的依据；
  5. Rust harness：authority 已 renew、worker 尚未收到 `renew_lease` 时 `revalidate_leases()`
     不产生 `stop()`（对应 AM-3；实时钟不可靠时用 `FakeClock`，`tests/p4_runtime_helpers/clock_gate.rs:216`）。
- 已删除的断言：`event="authority_rpc_link"` 且 `command=renew` 的事件数 ≥10 —— worker 侧无生产构造点
  （`AuthorityCommand::Renew` 7 处命中：`client.rs:215` / `server.rs:1279` /
  `slow_diagnostics/rpc_link.rs:199` + 4 处测试），结构性不可达（FIX-3、KG-3）。
- FAIL 条件：出现任何 `revoked`/`superseded` 行。
  **注意**：`renewal_sequence` 增量 <10 说明窗口不够长，此时该窗口不作为 G0-4 证据
  （换更长窗口或更多库），**不判候选 FAIL**。
- 数据来源：worker stderr、**authority 的 `AuthorityCommand::GetDatabaseState`**（`src/authority_rpc/protocol.rs:114`）
  返回的 `DatabaseOwnership.binding.renewal_sequence`（窗口前后各一次）、sink 的 `validate_lease`。
  **层级提醒**：`get_worker_state` 是 **worker** 的嵌套 ownership 命令（`OwnershipCommand::GetWorkerState`，
  `src/ownership/types.rs:202`），authority 侧没有这个命令；续租计数只能从 authority 的
  `get_database_state` 读（返回 `DatabaseOwnership`，其中 `binding: LeaseBinding` 含 `renewal_sequence`，
  `src/ownership/types.rs:42`、`:155-161`）。revision 1 把它写成「authority `get_worker_state`」是错的。

---

## G0-5 关掉即旧行为（精确性）

- 构造：`interval=0`；对照二进制 worker-base（含本地校验、不含复核）。
- 断言（全部成立才 PASS）：
  1. `interval=0`：trace 行 0、`get_database_state` 0、`pass_failed` 0；
  2. `interval=0` 与 worker-base 在同负载（20 条 F1）下的 `/v1/metrics` 增量相等：
     audit 记录数与 operation journal `appends` 数均 ±0；
  3. `interval=0` 时 `validate_session` 仍为 0/请求；
  4. 再设 `PERI_SESSION_VALIDATION_LOCAL=0` 后 `validate_session` 回到 ≈1/请求；
  5. 同会话缓存读在该臂仍可返回旧行（缺陷 B 原样复现）——对照，不是缺陷。
- FAIL 条件：`interval=0` 出现任何 trace 行或 `get_database_state`；增量与 worker-base 不等。

---

## G0-6 复核不写 durable

- 构造：C 臂（`interval=0`）与 F 臂（`interval=1000`）同负载（30 s F1），计时窗口外前后各取一次快照。
- 断言（全部成立才 PASS）：
  1. audit 记录数增量相等（±0）；
  2. operation journal `appends` 增量相等（±0）；
  3. 两臂各自审计链 `head == tail`、无缺号；
  4. worker 侧 state/audit 目录的文件数量与最大 mtime 只由原负载驱动，无新增写入点。
- FAIL 条件：任一计数差值非 0。
- 数据来源：`/v1/metrics` 的 `audit` 与 `state_operation_cost`、worker 目录快照。

---

## G0-7 非法 interval 必须在启动前失败

- 构造：单独启动 worker 进程（不建完整栈），注入下列值，观察退出码与 stderr。
- 断言（全部成立才 PASS）：
  1. `49` → 启动失败，stderr 含 `PERI_LEASE_REVALIDATE_INTERVAL_MS must be 0 (disabled) or within [50, 30000]`；
  2. `30001` → 同上；
  3. `0` → 启动成功且无 trace 行；
  4. `50` 与 `30000` → 启动成功（区间端点合法）；
  5. `abc` / `-1` / 空串 → 启动失败，stderr 含 `must be an integer number of milliseconds`；
  6. 故障注入后主栈仍可正常建立。
- FAIL 条件：越界值被静默接受；`0` 被当作错误。
- 数据来源：`gate0/raw/g0-7-injection.json`（exit code + stderr 摘要）。

---

## G0-8 无计数型指标（R82 D1 的负向核验）

- 断言（全部成立才 PASS）：
  1. `grep -rn revalidat prototypes/v1/src/metrics.rs prototypes/v1/src/work_metrics/` 为 0 命中；
  2. 平台 `GET /v1/metrics` 的 `result` 键集不含任何 lease/revalidat 键；
  3. worker `POST /control get_metrics` 的 `result` 键集不含任何 lease/revalidat 键；
  4. 候选 diff 未修改 `metrics.rs`、`work_metrics/`、`platform/metrics.go`。
- FAIL 条件：存在任何新的复核/撤销计数（此时应重写判据，不得就地放宽）。

---

## 结论格式

`gate0/gate0-results.json`：

```json
{"id": "G0-1", "status": "PASS|FAIL",
 "assertions": [{"text": "...", "observed": "...", "pass": true}],
 "evidence": ["gate0/raw/g0-1-trace.log"], "deviation": null}
```

并附 `gate0/summary.md`（人读表：ID / 状态 / 关键数字 / 偏离）。

- `status` **只允许 `PASS` 或 `FAIL`**。
- 任何一项 `FAIL` ⇒ 停止本轮 performance 阶段。若 FAIL 项本身来自判据缺陷
  （断言不可达、与平台文档语义冲突），回到协调者重写判据并**重新冻结**，不得就地放宽。
- **G0-3 必须有两行**：3a 与 3b 各占一条 `assertions[]` 记录（`text` 里写清是 3a 还是 3b），
  各自 `pass`；不允许把两点观测合并成一行的单一 `pass`。
- `summary.md` 必须单列每项的 `evidence` 相对路径；G0-3 额外附完整采样序列文件名。

---

## 与构造探针、性能阶段的关系

- 进入顺序：**construction probe（CP-CR2 → CP-CR3 → CP-CR4E）→ Gate 0 → 性能腿 → 对抗/崩溃恢复**。
  构造探针任一项 `CONSTRUCTION_FAILED` 即停在第一步，不进入 Gate 0（`protocol.md` §13）。
- Gate 0 不是性能测量：其绝对延迟与吞吐**不得**作为性能结论，也不计入 `measurement_legs`。
- Gate 0 **全 PASS** 后才允许起第一条 A/C/F 腿。
- 性能腿期间 §0.1 的四个开关必须全部关闭。
