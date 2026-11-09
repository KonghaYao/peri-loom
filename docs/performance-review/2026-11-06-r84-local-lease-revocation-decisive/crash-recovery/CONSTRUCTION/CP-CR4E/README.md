# CP-CR4E — 构造探针（CONSTRUCTED，标定阶段）

- 判据：`criteria.json` 的 `correctness.construction_probe.items[CP-CR4E]`（commands 1–6、success_criteria 6 条、
  `on_failure`）+ `protocol.md` §13 + `adversarial.md` §7 / §3 CR-4e
- 脚本：`scripts/cp_cr4e.py`（逐字节取自 R83 `f75ff67a` 的 blob `19d829db…`，见 `../scripts/SOURCE.md`）
- 运行：`2026-11-09T03:36:42Z` → `2026-11-09T03:37:08Z`；端口 `24212`；
  run 目录 `/private/tmp/r84-stageA-exec/cp/CP-CR4E/run`；诊断目录 0700；**尝试 1/1 成功**
- 结果：**`CONSTRUCTED`**（6 个 criteria 全部 `PASS`）；`kill9_count = 0`（标定阶段未杀任何进程）
- 配置：`interval_ms=1000`（默认值）、`cycles=3`、恰好 1 个 resident 且被 acquire 的库、保持 1 个 SQL 会话
  （`resident_database_ok = true`，`get_worker_state.databases` 长度 1）；worker-b 无已 acquire 的库

## success_criteria → 证据

| # | 判据（`criteria.json`） | 本项实测 | 证据文件 |
|---|---|---|---|
| 1 | 采样保真：连续 20 次采样的周期中位 / p95 / max 满足判据 | `median=3.694 ms`、`p95=4.415 ms`、`max=5.519 ms`（20 个周期全部落盘） | `calibration.json.criteria.c1_sampling_fidelity`、`netstat-samples.jsonl` |
| 2 | 静默普查：platform SIGSTOP 5 s 内 worker-a 的 `authority_rpc_link` 事件全部是 `command=get_database_state`，worker-b 无新增，`dropped==0`、`write_errors==0` | `worker_a_link_events=5`、`worker_a_commands=["get_database_state"]`、`worker_b_new_bytes=0`、`dropped_events=0`、`write_errors=0` | `calibration.json.criteria.c2_quiet_census`、`sink-events.jsonl` |
| 3 | 3/3 循环命中「首增量 → 保持 STOP → 出现 `errors≥1` 的汇总行 → SIGCONT」；标定阶段没有任何 `kill -9` | `completed=3/3`、`kill9_count=0` | `calibration.json.criteria.c3_three_cycles`、`calibration.json.cycles[]` |
| 4 | 每次命中的汇总行满足 `polled==1`、`errors≥1`、`revoked==0`、`elapsed_us≥200000`；sink 同时出现 `command=get_database_state`、`result∈{error_or_early_return, unwind}`、`duration_ns≥200000000` | 循环 1 `pass=20 errors=1 revoked=0 elapsed_us=253236`、sink `duration_ns=253188750 result=error_or_early_return`；循环 2 `pass=23 elapsed_us=252321`；循环 3 同型 | `calibration.json.criteria.c4_summary_and_sink`、`worker-a-summary-lines.txt`、`sink-events.jsonl` |
| 5 | 3 个循环的 `request_bytes`（STOP 窗口内 Recv-Q 峰值增量）相同且 >0 | `request_bytes=386`，`per_cycle=[386,386,386]` | `calibration.json.criteria.c5_request_bytes_equal`、`netstat-samples.jsonl` |
| 6 | 每个循环结束后 10 s 内出现 `errors==0` 的新汇总行且 `get_worker_state` 200（环境可恢复） | 循环 1：新汇总行 `pass=21 ok=1 errors=0 elapsed_us=8079` 在 `0.862 s` 内出现、`get_worker_state=200`、`databases=1`、`Recv-Q` 回落 0；循环 2/3 同型 | `calibration.json.criteria.c6_recovery` |

## 观测链与去噪

- 去噪方式：`kill -STOP <platform_pid>`（判据允许的唯一方式），保持 5 s；随后 SIGCONT。
- 标定循环只发 `STOP` / `CONT` 两种信号；`calibration.json.kill9_count = 0` 且 `notes/deviations` 均为空。
- 采样集合：`netstat-samples.jsonl`（每行一次采样：单调时钟、authority 侧 ESTABLISHED 行的 Recv-Q 之和、
  同一时刻读到的最大已打印 pass）；`sink-events.jsonl` 与 `worker-a-summary-lines.txt` 分别是诊断 sink 与
  worker stderr 的原始行。
- 启动身份：`stack_verification.signed_startup_attempt_hmac_verified=true`，
  worker-a 的六元 argv 形状正确（`worker_a_argv_shape_ok=true`）。

## 清理状态

`launcher_stop = {exit_code: 0, record: {outcome: "clean", reason: "terminal_proof_written",
unresolved_operations: false, hmac_verified: true}}`。未清 marker、未强启、未删卷；
run 目录与 launcher 日志原样保留在 scratch `/private/tmp/r84-stageA-exec/cp/CP-CR4E/`。

## 文件与入库口径

| 文件 | 说明 |
|---|---|
| `calibration.json` | 主记录（criteria、cycles、samples、stack、launcher_stop 等） |
| `netstat-samples.jsonl` | 逐次采样的 Recv-Q 读数 |
| `sink-events.jsonl` | 诊断 sink 事件 |
| `worker-a-summary-lines.txt` | worker stderr 的 `NATIVE_LEASE_REVALIDATE` 汇总行 |
| `fixture-seed.txt` | seed 的 stdout/stderr |
| `argv.json` | 运行包装器记录的 argv / 环境 / 退出码 |

`credential.txt` 只在 scratch（0600），不入 git；`connection.json` 与 run 目录同样留在 scratch。
