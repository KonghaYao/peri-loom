# R83 Gate 0：机制核验（先于任何 A/B）

Gate 0 是**前置门**：8 项必须全部 `PASS` 才能开始性能腿。
**状态词表只有 `PASS` 与 `FAIL`**（`criteria.json` 的 FIX-6）。`PARTIAL` / `UNVERIFIED`
只允许出现在对抗与崩溃恢复项；Gate 0 里任何断言不可达，必须在冻结前改写或删除，
不得在执行时用第三值兜底。

---

## 0. 共同准备

### 0.1 仪器（只在 Gate 0 用；性能腿全程关闭）

| 开关 | 用途 |
|---|---|
| `PERI_NATIVE_GATE_TRACE=1` | worker stderr 的 `NATIVE_LEASE_REVALIDATE` 汇总行与逐库 `lease_revalidation` 行 |
| `PERI_DIAG_SLOW=1` + `PERI_DIAG_DIR=<私有目录>` + `PERI_DIAG_RPC_LINK=1` | 既有 authority_rpc_link sink（`detail.command` / `duration_ns` / `result`）；**不是新增计数** |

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

`reason` 的取值是 `redeemed` / `superseded`（`redeemed` 是代码原文）。

### 0.3 时间推导（G0-1 的区间）

抖动只向下（`[0.80, 1.00]`），且下一次 due 在本次 pass 结束后计算 ⇒ 相邻间隔上界为
`interval + min(interval, 500 ms)`。`interval=1000` 时合法区间 **`[775, 1600] ms`**。
检测上界统一写 `≤ 2×interval = 2 s`（SC-13）。

### 0.4 时间戳代理

trace 行本身没有时间戳。需要时点时，用同一 pass 的 `get_database_state` 事件 `ts_unix_ms`
作代理（每个 pass 在 `polled=1` 时恰好一次），误差为微秒级；采样脚本必须记录配对关系。

---

## G0-1 周期真实存在且与 interval 一致

- 臂：F（`interval=1000`），单库，窗口 ≥ 10×interval（≥10 s；建议 30 s）。
- 断言（全部成立才 PASS）：
  1. 窗口内 `NATIVE_LEASE_REVALIDATE` 行数 ≥ 8（0.8×理论值 25–32）；
  2. `pass` 从 1 起严格连续 +1，无缺号、无重复；
  3. 相邻 pass 的时间代理间隔 ∈ `[775, 1600]` ms；
  4. 每行 `interval_ms=1000`；
  5. 每行含全部 9 个字段且字段名逐字匹配。
- FAIL 条件：出现 `pass_failed` 行；任何间隔 < 775 ms。
- 数据来源：`gate0/raw/g0-1-trace.log` + 配对表；判定函数：逐行解析后按上述 5 条求 AND。

---

## G0-2 复核真的访问 authority，且请求路径零新增

- 断言（全部成立才 PASS）：
  1. 窗口内 `detail.command=get_database_state` 事件数 = 各行 `polled` 之和（±10%）；
  2. F 臂 `detail.command=validate_session` 事件数 = 0；
  3. `detail.command=validate_lease` 只出现在 acquire/renew 上下文，且与 SQL 请求 request id 交集为空；
  4. A 臂在同一 burst（20 条 F1）下 `validate_session ≈ 1.0/请求`（±10%）——仪器有效性对照；
  5. `get_database_state` 的 `duration_ns`：p50 ≤ 10 ms、p95 ≤ 50 ms、`result=ok` ≥ 99%；
  6. 候选 diff 的文件清单不含 `execution.rs`、`ownership/provider.rs`、`ownership/context.rs`
     的 `validate_local` 与 `lease_window`。
- FAIL 条件：F 臂负载窗口出现任何 `validate_session`；事件数与 `polled` 之和不符。
- 数据来源：sink JSONL + `git diff --name-only 5f811433 e5607b14`。

---

## G0-3 撤销动作可见且粒度正确

- 构造：`interval=50`；authority 控制面 `revoke(expected_epoch=当前)`；
  同时以 **≤10 ms** 间隔轮询 `get_worker_state`（R82 的 60–85 ms 采样间隔是漏采的原因）。
- 断言（全部成立才 PASS）：
  1. revoke 后 ≤ `2×50 + 300 = 400 ms` 内出现
     `level=warn … outcome=revoked database=<tenant>/<database> reason=redeemed`；
  2. 下一个汇总行 `revoked=1`、`mismatch=0`；
  3. worker `get_worker_state`：该库 `mode=revoked`、`remaining_ttl_ms=0`、**`epoch` 较 revoke 前 +1**
     （**不要求 `generation`**：该接口不导出该字段，KG-14）；
  4. 平台 `session_seats` 按文档语义判定（SC-17）：
     - 已 close 的会话：`seats_after_close == 0` 且在 ≤2 s 内观察到；
     - 未 close 的会话：`seats_after_close == open_sessions`，并在 **5 分钟**空闲超时后归零
       （`platform/gateway_native_idle.go:11`、`platform/hrana_http.go:38`）。
     **不得**把 revoke 之前的读数当作基线；
  5. 粒度：多库场景下未被撤销的库 `ok` 计数不减、无其 `revoked` 行。
- FAIL 条件：撤销后同一会话仍返回旧行；撤销扩散到未撤销的库。
- **采样缺口处理**：若完整采样序列里一次都没采到 `mode=revoked`，必须把序列原样落盘并
  按「判据/采样缺陷」回到协调者，而不是直接判候选 FAIL。
- 数据来源：worker stderr、`gate0/raw/g0-3-polls.json`、平台 `/v1/metrics`。

---

## G0-4 误撤销为 0（守住续租窗口）

- 构造：`interval=50` 跑 F1 循环；同时让控制面正常续租
  （`controller/reconcile_grants.go:59` 的 `planRenew` → `:135` 的 `authorityCall`）。
- 断言（全部成立才 PASS）：
  1. 窗口内所有汇总行 `revoked=0` 且 `mismatch=0`；
  2. 同一会话的请求 100% 成功（无 4xx/5xx、无 `outcome_unknown`）；
  3. **authority `binding.renewal_sequence` 在窗口内增量 ≥10**（窗口前后各读一次）；
  4. **`validate_lease` 的 sink 事件 ≥1，且全部与 burst 的客户端 request id 无交集**；
  5. Rust harness：authority 已 renew、worker 尚未收到 `renew_lease` 时 `revalidate_leases()`
     不产生 `stop()`（对应 AM-3；实时钟不可靠时用 `FakeClock`，`tests/p4_runtime_helpers/clock_gate.rs:216`）。
- 已删除的断言：`detail.command=renew` 事件数 ≥10 —— worker 侧无生产构造点
  （`AuthorityCommand::Renew` 7 处命中：`client.rs:215` / `server.rs:1279` /
  `slow_diagnostics/rpc_link.rs:199` + 4 处测试），结构性不可达（FIX-3、KG-3）。
- FAIL 条件：出现任何 `revoked`/`superseded` 行。
  **注意**：`renewal_sequence` 增量 <10 说明窗口不够长，此时该窗口不作为 G0-4 证据
  （换更长窗口或更多库），**不判候选 FAIL**。
- 数据来源：worker stderr、authority `get_worker_state` 的 `binding.renewal_sequence`、sink 的 `validate_lease`。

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

---

## 与性能阶段的关系

- Gate 0 不是性能测量：其绝对延迟与吞吐**不得**作为性能结论，也不计入 `measurement_legs`。
- Gate 0 **全 PASS** 后才允许起第一条 A/C/F 腿。
- 性能腿期间 §0.1 的四个开关必须全部关闭。
