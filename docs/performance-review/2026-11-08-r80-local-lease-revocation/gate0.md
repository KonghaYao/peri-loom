# R80 Gate 0：机制核验（先于任何 A/B）

Gate 0 回答一个问题：**这段改动真的在后台按周期跑了、真的没有进请求路径、真的不会误撤销、
关掉时真的精确回到旧行为**。任何 A/B 必须在 Gate 0 全绿之后开始。

## 0. 共同准备

- 栈：`dev.py --run-dir <gate0dir>/run --tls=false`，单 worker、单库（默认 fixture 一个 database）。
- 仪器（只在本 Gate 用，A/B 全程关闭）：
  `PERI_DIAG_SLOW=1 PERI_DIAG_DIR=<private dir> PERI_DIAG_RPC_LINK=1 PERI_NATIVE_GATE_TRACE=1`。
  注意：`PERI_DIAG_RPC_LINK` 只有在 `PERI_DIAG_SLOW=1` 且给了 `PERI_DIAG_DIR` 时才生效
  （`src/slow_diagnostics.rs:28-51`），单独设置无效——这是最容易踩的坑。
- 事件读取：sink 里的 `event=authority_rpc_link` JSON 行，字段 `detail.command`（`get_database_state`
  / `validate_session` / `validate_lease` / `renew` / `grant` / `revoke`）、`duration_ns`、`result`。
- 复核自身：`NATIVE_LEASE_REVALIDATE` 行（复用 `PERI_NATIVE_GATE_TRACE=1`），每 pass 一行：
  `pass=<n> interval_ms=<i> polled=<k> skipped=<s> ok=<a> revoked=<b> mismatch=<c> errors=<d> elapsed_us=<e>`

## G0-1 调用按周期出现

| 项 | 预期 |
|---|---|
| 运行 30 s，period=1000 | `NATIVE_LEASE_REVALIDATE` 行数 25–32（±20%） |
| `get_database_state` rpc_link 事件数 | 与 `polled` 之和一致，容差 ±20% |
| 相邻事件间隔 | 均落在 [700 ms, 1300 ms]（抖动只向下，故不得出现 >1300） |
| `duration_ns` | p50 ≤ 10 ms、p95 ≤ 50 ms、`result=ok` ≥ 99% |
| `polled` | 只有 1 个库（handles>0）；关闭所有会话并空闲卸载后，`polled` 可降为 0（若 resident 仍为真则保持 1，记录实测） |

## G0-2 请求路径零新增

同一窗口内跑 20 条 `[execute SELECT 1, close]` pipeline：

| 项 | 预期 |
|---|---|
| `validate_session` 事件（F 臂） | **0** |
| `validate_lease` 事件 | 0（只在 acquire/renew） |
| 同一 harness、A 臂（`PERI_SESSION_VALIDATION_LOCAL=0`） | `validate_session` ≈ 1/请求（±10%），证明仪器有效 |
| 请求延迟 | 不作为 Gate 0 的数值结论（仪器会放大延迟） |

## G0-3 撤销动作可见

1. 建立会话并读一行（行数 N）。
2. authority 侧 `revoke`（expected_epoch=当前）。
3. 在 ≤ 2×period 内轮询 worker 日志：出现 `level=warn event=lease_revalidation outcome=revoked database=<ns>/<db> reason=<redeemed|superseded>`。
4. 之后该库 `status().databases[].mode = revoked`；`sessions=0`（既有 sweep，≤100 ms 后）。

**对照（关掉改动）**：同一场景在 `PERI_LEASE_REVALIDATE_INTERVAL_MS=0` 下运行，必须：
`outcome=revoked` 行 **0 条**、`get_database_state` 事件 **0 个**、`mode` 保持 `writer`、
同会话 `SELECT` 仍返回 N 行。这条对照同时是 AM-8 的证据。

## G0-4 误撤销为 0（守续租窗口）

| 步骤 | 断言 |
|---|---|
| 以 period=50 ms 跑 200 次 F1，同时让控制面正常续租（或直接调用 authority `renew` 抬高 `renewal_sequence`） | `outcome=revoked|mismatch` 计数 = 0；200 次全部成功；会话不丢 |
| authority `renew` 之后、`renew_lease` 下发之前（用假 authority/单元测试精确构造） | `revalidate_leases()` 不调用 `stop()`（unit 断言，见 adversarial AM-3） |
| 300 s soak（或让控制面在窗口内至少 renew 20 次） | `detail.command=renew` 事件 ≥ 20，`revoked` = 0 |

后两条是专门守 `live_binding()` **不比较 `renewal_sequence`** 这一性质
（`src/authority/ownership.rs:533-563`）：任何把身份比较改成 `same_lease` 的"优化"都会让 G0-4 变红。

## G0-5 关掉即旧行为（精确性）

`interval=0` 时还必须逐条核对：

- `validate_session` = 0/请求（本地校验仍生效）；
- 审计记录数、operation journal appends 数与修复前二进制相同（±0）；
- 会话不被额外关闭（`sessions` 计数轨迹相同）；
- 没有新线程：`ps -L` 或 `/proc/<pid>/task` 计数与修复前一致。

## G0-6 复核不写 durable

同一负载下（30 s F1）比较 C 臂与 F 臂：

| 计数 | 预期 |
|---|---|
| audit 记录数 | 相等 |
| `operation_journal_appends_total` | 相等 |
| `state`/`audit` 文件 inode mtime 变化次数 | 只由原有写入驱动，无新增 |

## Gate 0 结论格式

`gate0-results.json`：每项 {id, expected, observed, pass}。任何一项 fail → **停止**，不进入 A/B；
把失败原因写进 `README.md` 并保留分支。
