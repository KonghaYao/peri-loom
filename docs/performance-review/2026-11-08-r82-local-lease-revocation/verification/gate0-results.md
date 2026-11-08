# R82 Gate 0 结果（逐项）

判据：`gate0.md` + `criteria.json` 的 `correctness.gate0.gates`（sha256
`51560e…` / `fc70e8…`，开跑前核对匹配）。结构化结果见 `gate0/gate0-results.json`，
人读表见 `gate0/summary.md`。

**结论：Gate 0 不是全绿。** 6 项 PASS、1 项 PARTIAL（G0-3）、1 项 UNVERIFIED（G0-4）。
按 `gate0.md:271` / `:282`，Gate 0 全绿之前不得开始性能阶段；本任务不含性能腿。

## 逐项

### G0-1 周期真实存在且与 interval 一致 — **PASS**

- 栈：`s1-f-1000b`，`interval=1000`，`worker-a`，idle 窗口 32.006 s。
- 读数：窗口内 33 行 trace；全日志 pass=1..281 连续（无缺号/重复）；`interval_ms` 全部 1000；
  9 个字段逐字匹配；`pass_failed` 0 行。
- 间隔（`gate0.md:86` 的 [775, 1600] ms）：32 个间隔 min **846** / 中位 **964** / max **1086** ms。
- 时间戳代理：每个 pass 在 `polled=1` 时恰好一次 `get_database_state`，用该 RPC 的
  `ts_unix_ms` 作 pass 时刻（trace 行本身无时间戳，见 `env.md` D7）。
- 证据：`gate0/evidence/g0-1-f-window.json`。
- 复算：`python3 -c "import json;d=json.load(open('gate0/evidence/g0-1-f-window.json'));t=d['sections']['idle']['trace'];print(len(t),sum(x['polled'] for x in t))"`

### G0-2 复核真的访问 authority，且请求路径零新增 — **PASS**

| 断言 | 期望 | 实测 |
|---|---|---|
| 1 | `get_database_state` 事件数 = `polled` 之和（±10%） | idle：**33 = 33**（0% 偏差） |
| 2 | F 臂 `validate_session` = 0 | idle **0**、burst **0** |
| 3 | `validate_lease` 只在 acquire/renew，与 burst 的 request id 交集空 | idle 2 次（父 id `4490dc63…`/`ceb736bc…`，控制面 open/acquire）；burst **0** 次；与 20 个客户端 X-Request-ID 交集 = ∅；与 parent_request_id 交集 = ∅ |
| 4 | A 臂 `validate_session ≈ 1.0/请求`（18–22） | `s5-a`：**20 / 20 = 1.0**，burst 全 200 |
| 5 | `get_database_state` p50 ≤10 ms、p95 ≤50 ms、ok ≥99% | p50 **6.92 ms**、p95 **7.61 ms**、p99 7.70 ms；ok **33/33 = 100%** |
| 6 | diff 不含 `execution.rs`、`ownership/provider.rs`、`ownership/context.rs` | 12 个文件清单命中 **0**（`gate0/evidence/g0-2-g0-8-static.txt`） |

- 证据：`gate0/evidence/g0-1-f-window.json`、`gate0/evidence/g0-2-a-burst.json`、`raw/s5-environ.json`。
- 复算：`python3 -c "import json;d=json.load(open('gate0/evidence/g0-2-a-burst.json'));print(d['sections']['burst']['sink_validate_session'])"`

### G0-3 撤销动作可见且粒度正确 — **PARTIAL**

| 断言 | 期望 | 实测 |
|---|---|---|
| 1 | ≤400 ms 出现 `outcome=revoked reason=redeemed` | **3 次尝试 1 次命中**：`s2b` 60.2 ms 命中；`s2c` / `s2d` 未命中（`errors=1`，worker 日志 `authority operation rejected`），客户端 85.3 / 90.9 ms 收到 409 `placement_unavailable` |
| 2 | 下一个汇总行 `revoked=1`、`mismatch=0` | `s2b` 命中：revoked 行之后紧接着 `pass=260 … ok=0 revoked=1 mismatch=0 errors=0`（pass 259 为 revoked=0）；未命中次为 `errors=1` 或 `skipped=1` |
| 3 | worker `mode=revoked`、`ttl=0`、`generation+1` | 未采集到 `mode=revoked`（控制面 ~85 ms 已处置）；`get_worker_state` 条目不导出 `generation`（键集 `{binding,database,epoch,mode,remaining_ttl_ms}`） |
| 4 | `session_seats` 1→0、`active_permits`→0 | `active_permits=0`；`session_seats` 在 **56.6 s** 采样内恒为 **1** |
| 5 | 粒度：未撤销库 ok 不减、无其 revoked 行 | `s2c`：`worker-b`（demo2）ok **256→379**、`revoked=0`、无 revoked 行；revoke 后 demo2 读 200/201 |

- 证据：`gate0/evidence/g0-3-revoke.json`（s2d）、`adversarial/AM-1/revoke.json`（s2c）、
  `raw/s2b-worker-a-revoked.txt`（s2b 命中行 + `pass=260` 上下文）。
- **未命中时的行为符合 AM-5/AM-6 的「失败不撤销」规则**（authority 报错 → 不撤销），
  不是复核实现缺陷；但字面断言 1 未能稳定达成，故不判 PASS。

### G0-4 误撤销为 0（守住续租窗口） — **UNVERIFIED**

- 栈：`s2-f-50`，`interval=50`，窗口 **165 s**（30 s 不足以出现 ≥10 次续租，见 `env.md` D4）。
- 读数：1467 行 trace，`revoked=0` / `mismatch=0` / `errors=0`；120/120 pipeline 200/ok；
  会话存活读 200/201。
- **续租确实发生**：authority `binding.renewal_sequence` **5 → 16（+11）**，
  `remaining_ttl_ms` 18783 → 29737。
- **`detail.command=renew` sink 事件 = 0**。机制：sink 的 command 名来自 worker 侧
  `AuthorityCommand`，而全仓没有客户端调用 `AuthorityCommand::Renew`
  （`grep -rn 'AuthorityCommand::Renew' prototypes/v1/src` 只命中 server 分支与 client 的
  request_id 匹配）；控制面续租走 Go reconcile，不经过 Rust sink。
- 判定：断言 1/2 达成、断言 3 在冻结论文下结构性不可满足 → **UNVERIFIED**（不是 PASS，
  也不是候选缺陷）。

### G0-5 关掉即旧行为（精确性） — **PASS**

| 断言 | 期望 | 实测 |
|---|---|---|
| 1 | `interval=0`：trace 0、`get_database_state` 0、`pass_failed` 0 | **0 / 0 / 0** |
| 2 | 与 `worker-base` 同负载（20 条 F1）增量 ±0 | cand(C)：audit **+60**、appends **+40**；base：audit **+60**、appends **+40** |
| 3 | `interval=0` 时 `validate_session` 0/请求 | **0** |
| 4 | 再设 `PERI_SESSION_VALIDATION_LOCAL=0` → ≈1/请求 | **20/20 = 1.0** |
| 5 | 同会话缓存读仍返回旧行 | AM-8：revoke 后连续 200/rows=201，783.3 ms 才 409 |

- 证据：`gate0/evidence/g0-5-c-burst.json`、`gate0/evidence/g0-5-base-burst.json`、
  `gate0/evidence/g0-2-a-burst.json`、`adversarial/AM-8/interval-zero.json`。

### G0-6 复核不写 durable — **PASS**

同负载 200 条 F1（15 s idle + 0.12–0.16 s 负载 + 15 s tail）：

| 臂 | load 段 audit | load 段 appends | tail 段 trace | tail 段 audit/appends | tail 段 cache / state digest |
|---|---|---|---|---|---|
| C（interval=0） | 517→1117（+600） | 922→1322（+400） | 0 | **不变** | **不变** |
| F（interval=1000） | 454→1054（+600） | 880→1280（+400） | 16 | **不变** | **不变** |

两臂审计链 head==tail、sequence_gaps=0、previous_mismatches=0。
证据：`gate0/evidence/g0-6-c-load.json`、`gate0/evidence/g0-6-f-load.json`。
复算：`python3 -c "import json;d=json.load(open('gate0/evidence/g0-6-f-load.json'));print([ (k, d['sections'][k]['capture']['audit_chain']['records'], d['sections'][k]['capture']['metrics']['state_operation_cost']['operation_journal_appends_total']) for k in ('load','tail')])"`

### G0-7 非法 interval 必须在启动前失败 — **PASS**

| 注入 | 期望 | 实测 |
|---|---|---|
| 49 / 30001 | 启动失败 + range 文本 | exit 1，`range_error=true` |
| abc / -1 / 空串 | 启动失败 + integer 文本 | exit 1，`interval_error=true` |
| 0 | 成功、无 trace 行 | 存活 2.5 s，trace 0 |
| 50 | 成功 | 存活，24 行 `interval_ms=50` |
| 30000 | 成功 | 存活，1 行 `interval_ms=30000` |

故障注入后 `s1-f-1000b` 栈仍正常建立并完成 G0-1。
证据：`gate0/evidence/g0-7-injection.json`。

### G0-8 无计数型指标（D1 负向核验） — **PASS**

- `grep -rn revalidat prototypes/v1/src/metrics.rs prototypes/v1/src/work_metrics/` → **0 命中**。
- 平台 `/v1/metrics`：**731** 个键路径，`lease`/`revalidat` 命中 **0**。
- worker `get_metrics`：**241** 个键路径，命中 **0**。
- 候选 diff 未修改 `src/metrics.rs`、`src/work_metrics/`、`platform/metrics.go`。
- 证据：`gate0/evidence/g0-8-key-sets.json`、`gate0/evidence/g0-2-g0-8-static.txt`。

## 阻断项

1. **G0-3 的撤销窗口是竞态**：3 次尝试仅 1 次命中；命中率受控制面 re-grant（~85 ms 把
   placement 置为不可用）与复核 pass 相位共同决定。需要更快的即时采样或控制面暂停开关。
2. **G0-4 的 `renew` sink 事件不可达**：判据把控制面续租写成了 worker sink 的 `renew` 事件，
   实测该事件源不存在（worker 不调 `AuthorityCommand::Renew`）。需要判据改写或控制面导出计数。
3. **`generation` 不导出**：G0-3.3 / AM-1 的 `generation+1` 无法用 `get_worker_state` 验证。
