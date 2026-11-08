# R82 Gate 0：机制核验（先于任何 A/B）

Gate 0 回答四个问题：**复核真的在后台按周期跑了 / 请求路径真的零新增 / 关掉与非法值都精确 /
复核真的不写耐久记录**。任何性能腿必须在 Gate 0 全绿之后开始。

前置：`criteria.json` 已冻结、`freeze.txt` 已记录「测量腿 = 0」。

---

## 0. 共同准备

### 0.1 栈

```bash
python3 prototypes/v1/platform/dev.py --run-dir <gate0dir>/run --tls=false
```

单 worker、单库（默认 fixture 一个 database）。端口按 `protocol.md` §2.1 从 `22000` 以上分配并
先探测。

### 0.2 仪器（只在 Gate 0 用；性能腿全程关闭）

```bash
export PERI_NATIVE_GATE_TRACE=1        # 复核 trace（本 Gate 的主证据）
export PERI_DIAG_SLOW=1                # 既有诊断 sink 的总开关
export PERI_DIAG_DIR=<private dir>     # sink 输出目录
export PERI_DIAG_RPC_LINK=1            # 既有 authority RPC 事件（第二条腿）
```

**最容易踩的坑**：`PERI_DIAG_RPC_LINK` 只在 `PERI_DIAG_SLOW=1` 且给了 `PERI_DIAG_DIR` 时才
生效（`src/slow_diagnostics.rs`），单独设置无效。开启后必须先确认 sink 里出现了
`event=authority_rpc_link` 行，否则整组 Gate 0 的「零调用」类断言全部无效。

### 0.3 三条证据腿

| 腿 | 来源 | 用途 |
|---|---|---|
| L1 | worker stderr 的 `NATIVE_LEASE_REVALIDATE …` 行 | 复核自身的 pass/polled/ok/revoked/mismatch/errors |
| L2 | sink 的 `event=authority_rpc_link` 行（`detail.command` / `duration_ns` / `result`） | 调用次数与时点（既有诊断，不是新增计数） |
| L3 | 行为观测：worker `get_worker_state`/`get_metrics`、平台 `/v1/metrics`、HTTP 返回码 | 独立于日志的第二条腿 |

**判据不要求任何新的计数导出**（D1）。若某项只能靠新增计数证明，判据必须改写成上述三条腿之一，
而不是去改生产代码。

### 0.4 trace 契约（逐字）

```
NATIVE_LEASE_REVALIDATE pass=<u64> interval_ms=<u64> polled=<u64> skipped=<u64> ok=<u64> revoked=<u64> mismatch=<u64> errors=<u64> elapsed_us=<u128>
```

- 出处：`src/ownership/runtime.rs:517-523`（候选 `e5607b14`）；只在 `PERI_NATIVE_GATE_TRACE=1` 时打印。
- 字段语义见 `criteria.json` 的 `correctness.gate0.trace_contract`。
- 同 pass 的逐库行先于汇总行出现：
  - `level=warn event=lease_revalidation outcome=revoked database=<tenant>/<database> reason=<redeemed|superseded>`（`:503-506`）
  - `level=warn event=lease_revalidation outcome=error database=<tenant>/<database> error=<...>`（`:550-555`，每库首次一条）
  - `level=info event=lease_revalidation outcome=recovered databases=<n>`（`:559-562`）
  - `level=error event=lease_revalidation outcome=pass_failed reason=<...>`（`src/worker_rpc/server.rs:247-251`；出现即 FAIL）
- 解析器必须**按时间顺序**匹配，不得只按行内容匹配。

### 0.5 时间推导（G0-1 的区间从这里来）

`src/worker_rpc/server.rs:233-256`：本次 pass 结束后才计算
`revalidation_due = now() + delay`，`delay ∈ [0.80×interval, 1.00×interval]`（只向下抖动）。
因此相邻两行汇总行的时间差 = `pass_duration + delay`，其中 `pass_duration ≤ min(interval, 500 ms)`。

```
gap ∈ [0.80×interval − 25 ms, interval + min(interval, 500 ms) + 100 ms]
```

`interval = 1000` 时：`[775, 1600] ms`；`interval = 50` 时：`[15, 200] ms`。

---

## G0-1 周期真实存在且与 interval 一致

| 项 | 值 |
|---|---|
| 臂 | F（`PERI_LEASE_REVALIDATE_INTERVAL_MS=1000`） |
| 窗口 | ≥ 10 × interval（30 s 起） |
| 命令 | 起栈 → 保持一个会话读一行 → 让栈空闲到窗口结束 → `grep -c '^NATIVE_LEASE_REVALIDATE ' <worker.log>` |

断言：

1. 汇总行数 ≥ 8（30 s / 1000 ms 的理论值 25–32，按 0.8× 取整为下限，容忍启动边界与抖动）。
2. `pass` 从 1 起严格 `+1`，无缺号、无重复。
3. 相邻汇总行间隔 ∈ `[775, 1600] ms`（按 §0.5 推导；实测值逐条落盘）。
4. 每行 `interval_ms=1000`。
5. 每行都含全部 9 个字段且字段名逐字匹配（后续所有解析依赖这一点）。

**FAIL 条件**：出现 `pass_failed` 行；任何间隔短于 `0.80×interval − 25 ms`。

判定：PASS / FAIL，差值逐条写入 `gate0/gate0-results.json`。

---

## G0-2 复核真的访问 authority，且请求路径零新增

| 项 | 值 |
|---|---|
| 臂 | 先 F，再同一 harness 的 A 作仪器自证 |
| 命令 | 起栈（带 §0.2 全部仪器）→ 30 s 空闲窗口 → 20 条 `[execute SELECT 1, close]` pipeline burst → 落盘 L1/L2 |

断言：

1. 窗口内 `detail.command=get_database_state` 的事件数 = 窗口内所有汇总行 `polled` 之和（±10%，
   容忍窗口边界截断）。
2. F 臂 `detail.command=validate_session` 事件数 = **0**。
3. `detail.command=validate_lease` 只出现在 acquire/renew 上下文；与 burst 的 20 个 request id
   交集为空（记录交集集合）。
4. **仪器自证**：同一 burst 在 A 臂（`PERI_SESSION_VALIDATION_LOCAL=0`）下
   `validate_session ≈ 1.0/请求`（±10%，即 18–22 次）。不成立 → 仪器或 dev.py 转发失效，
   整组 Gate 0 作废重跑。
5. `get_database_state` 的 `duration_ns`：p50 ≤ 10 ms、p95 ≤ 50 ms、`result=ok` ≥ 99%。
6. `git show e5607b14 --name-only` 的文件清单不含
   `src/execution.rs`、`src/ownership/provider.rs`、`src/ownership/context.rs`（请求路径零改动
   的结构性证据）。

**FAIL 条件**：F 臂在负载窗口出现任何 `validate_session`；`get_database_state` 数与该窗口
`polled` 之和不符。

---

## G0-3 撤销动作可见且粒度正确

| 项 | 值 |
|---|---|
| 臂 | F，`PERI_LEASE_REVALIDATE_INTERVAL_MS=50`（放大窗口，让复核赢下与控制面的竞态） |
| 构造 | 建立会话读一行（N 行）→ authority 控制面 `revoke{expected_epoch=当前}` → 轮询 worker 日志 |

断言：

1. revoke 后 ≤ `2×50 + 300 = 400 ms` 内出现
   `outcome=revoked database=<tenant>/<database> reason=redeemed`。
2. 下一个汇总行 `revoked=1`、`mismatch=0`。
3. worker `get_worker_state`：该库 `mode=revoked`、`remaining_ttl_ms=0`、`generation` 较 revoke 前 `+1`。
4. 平台 `/v1/metrics`：`session_seats` 从 1 归 0（既有 sweep），`active_permits` 最终归 0。
5. **粒度**：多库场景下未撤销的库 `ok` 计数不减、无其 revoked 行。

**对照（不可省）**：同一场景在 `PERI_LEASE_REVALIDATE_INTERVAL_MS=0` 下必须
`outcome=revoked` 行 0 条、`get_database_state` 事件 0 个、`mode` 保持 `writer`、同会话 `SELECT`
仍返回 N 行。这条对照同时是 AM-8 与 G0-5 的证据。

**注意（不是本轮缺陷）**：`interval=1000` 时控制面通常先在 ~587 ms 以 409 拒绝，复核行不出现
（R80 实测）。因此 G0-3 的**周期必须用 50 ms**；判断「复核是否生效」不能用 1000 ms 臂。
本 Gate 只断言「复核动作可见且粒度正确」，不断言「客户端分类」（那在 AM-1/AM-10，按
`classification_matrix` 判定）。

---

## G0-4 误撤销为 0（守住续租窗口）

| 项 | 值 |
|---|---|
| 臂 | F，`interval=50` |
| 构造 | 跑 F1 循环；同时让控制面正常续租（或直接调 authority `renew` 抬高 `renewal_sequence`） |

断言：

1. 窗口内**所有**汇总行 `revoked=0` 且 `mismatch=0`。
2. 同一会话的请求 100% 成功（无 4xx/5xx、无 `outcome_unknown`）。
3. `detail.command=renew` 事件数 ≥ 10（证明窗口内确实发生了续租；否则该窗口不算 G0-4 证据）。
4. Rust harness 层：authority 已 renew、worker 尚未收到 `renew_lease` 时 `revalidate_leases()`
   不产生任何 `stop()`（对应 AM-3；实时钟不可靠时用 `FakeClock`，
   `tests/p4_runtime_helpers/clock_gate.rs:216`）。

机制依据：`same_identity` **刻意不比较 `renewal_sequence`**（`src/ownership/runtime.rs:487-492`）。
任何把它改成「比较全部字段」的"优化"都会让 G0-4 变红。

**FAIL 条件**：出现任何 `revoked`/`superseded` 行；`renew` 事件 < 10。

---

## G0-5 关掉即旧行为（精确性）

| 项 | 值 |
|---|---|
| 臂 | C（`interval=0`）+ 对照二进制 `worker-base`（含本地校验、不含复核） |
| 命令 | 两栈各跑同一负载（20 条 F1），读 `/v1/metrics` 前后快照 |

断言：

1. `interval=0`：汇总行 0 条、`get_database_state` 事件 0 个、`pass_failed` 行 0 条。
2. 与 `worker-base` 在同一负载下 `/v1/metrics` 增量相等：audit 记录数与 operation journal
   appends 数均 **±0**。
3. `interval=0` 时 `validate_session` 仍为 0/请求（本地校验未被复核开关影响）。
4. 再设 `PERI_SESSION_VALIDATION_LOCAL=0` 后 `validate_session` 回到 ≈1/请求（两个开关互相独立）。
5. 同会话缓存读在该臂仍返回旧行（缺陷 B 原样复现，作为对照，不是缺陷）。

**FAIL 条件**：`interval=0` 出现任何 trace 行或 `get_database_state` 调用；audit/journal 增量与
`worker-base` 不等。

---

## G0-6 复核不写 durable

| 项 | 值 |
|---|---|
| 臂 | C（0 个 pass）与 F（≥ 10 个 pass）同负载（30 s F1） |

断言：

1. audit 记录数增量相等（**±0**）。
2. `operation_journal_appends` 增量相等（**±0**）。
3. 两臂审计链各自 `head == tail`、无缺号。
4. worker 侧 state/audit 目录的文件数量与最大 mtime 只由原负载驱动，无新增写入点。

**FAIL 条件**：任一计数差值非 0（说明复核写入了耐久记录）。

---

## G0-7 非法 interval 必须在启动前失败

| 项 | 值 |
|---|---|
| 构造 | 单独启动 worker 进程（不建完整栈），逐值注入 |

| 注入值 | 期望 |
|---|---|
| `49` | 启动失败；stderr 含 `must be 0 (disabled) or within [50, 30000]` |
| `30001` | 同上 |
| `abc` | 启动失败；stderr 含 `must be an integer number of milliseconds` |
| `-1` | 启动失败（同一整数解析错误） |
| 空串 | 启动失败（同一整数解析错误） |
| `0` | 启动**成功**，且无汇总行（合法关闭，不是错误） |
| `50` | 启动成功（区间下端点） |
| `30000` | 启动成功（区间上端点） |

故障注入后主栈必须仍可正常建立（证明失败只影响该进程，不污染环境）。

出处：`src/ownership/runtime.rs:39-63`（解析）、`:65-79`（`OnceLock` 只读一次）、
`src/worker_rpc/server.rs:190-192`（watchdog 启动前解析）。

**FAIL 条件**：越界值被静默接受（会悄悄放大检测上界）；`0` 被当作错误（会破坏 A/C 臂）。

---

## G0-8 无计数型指标（D1 的负向核验）

| 项 | 值 |
|---|---|
| 构造 | 代码检索 + 两端 metrics 键集 |

断言：

1. `grep -rn 'revalidat' prototypes/v1/src/metrics.rs prototypes/v1/src/work_metrics/` → **0 命中**。
2. 平台 `GET /v1/metrics` 的 `result` 键集不含任何 `lease` / `revalidat` 键（把键集整体落盘）。
3. worker `POST /control {"command":{"command":"get_metrics"}}` 的 `result` 键集同样不含。
4. 候选 diff 未修改 `src/metrics.rs`、`src/work_metrics/`、`platform/metrics.go`。

**FAIL 条件**：存在任何新的复核/撤销计数 → D1 被违反，判据必须**重写**而不是就地放宽，
并回到协调者。

---

## Gate 0 结论格式

`gate0/gate0-results.json`：

```json
{
  "frozen": {"criteria_sha256": "...", "freeze_txt_sha256": "..."},
  "instrumentation": {"native_gate_trace": true, "diag_rpc_link_verified": true},
  "items": [
    {"id": "G0-1", "status": "PASS", "assertions": [{"text": "...", "observed": "...", "pass": true}],
     "evidence": ["gate0/raw/g0-1-trace.log"], "deviation": null}
  ],
  "verdict": "PASS"
}
```

任何一项 `FAIL` → 停止本轮 performance 阶段，`round = FAIL`（除非 FAIL 项本身来自判据缺陷，
此时回到协调者重写判据并重新冻结，不得就地放宽）。

同时输出 `gate0/summary.md`（人读表：ID / 状态 / 关键数字 / 偏离）。

---

## Gate 0 与性能阶段的关系

- Gate 0 不是性能测量，其绝对延迟与吞吐**不得**作为性能结论，也不计入
  `measurement_legs`（该项在冻结时恒为 0）。
- Gate 0 全绿后才允许起第一条 A/C/F 腿。
- 性能腿期间 §0.2 的四个环境变量必须全部关闭（`criteria.json` 的 void 条件之一）。
