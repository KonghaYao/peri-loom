# CP-CR2 — 构造探针（CONSTRUCTED）

- 判据：`criteria.json` 的 `correctness.construction_probe.items[CP-CR2]`（commands 1–5、success_criteria 5 条、
  `on_failure`）+ `protocol.md` §13 + `adversarial.md` §7
- 脚本：`scripts/cp_cr2.py`（逐字节取自 R83 `f75ff67a` 的 blob `eaec85f8…`，见 `../scripts/SOURCE.md`）
- 运行：`2026-11-09T03:33:21Z` → `2026-11-09T03:33:39Z`；端口 `24200`；
  run 目录 `/private/tmp/r84-stageA-exec/cp/CP-CR2/run`；尝试 **1/1 成功**（无重试）
- 结果：**`CONSTRUCTED`**（`cp-cr2.json.result`，10 个 `criteria` 键全部 `true`）

## 身份

| 项 | 值 |
|---|---|
| 候选 worker | `b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61` |
| 平台（base=cand） | `a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560` |
| launcher `dev.py`（候选） | `10c44c8a047f9c88c543fffd5e6fd5dd45817abe382a89fc3f1b4995b580c793` |
| fixture | `verify threads=201 messages=8625 chars=20177069 focus=8625`（seed 退出码 0） |
| worker 环境注入 | `PERI_LEASE_REVALIDATE_INTERVAL_MS=50`、`PERI_NATIVE_GATE_TRACE=1` |

## success_criteria → 证据

| # | 判据（`criteria.json`） | 本项实测 | 证据文件 |
|---|---|---|---|
| 1 | 阶段 A（authority 冻结、re-grant 之前）：替代 worker 在 ≤10 s 内监听其 address（TCP 可连），stderr 不含启动失败文本 | `listen_within_10s = {listening: true, seconds: 0.06, attempts: 2}`；`replacement_stderr_startup_failures = []` | `cp-cr2.json` 的 `steps[replacement_worker]` 与 `replacement_stderr_startup_failures`、`replacement-worker.log` |
| 2 | 阶段 A：`get_worker_state` 返回 **200** 且 `databases` **为空数组**；`worker_id` 等于被杀的 identity | `status=200`、`databases=[]`、`worker_id="worker-a"` | `phase-a-worker-state.json` |
| 3 | 阶段 A：对目标库的那次读返回一个确定的非 200 状态码，响应体原样保存 | `open_status=502`、`open_error.code=upstream_rejected`、`may_have_committed=false`、`execution_completed=false` | `phase-a-platform-read.json`、`cp-cr2.json.steps[phase_a_pre_existing_session_read]` |
| 4 | 阶段 A：authority 处于 SIGSTOP 时 `get_database_state` 不可用（直连超时/连接不上） | `status=null`、`error_text="TimeoutError: timed out"` | `phase-a-authority.json` |
| 5 | 阶段 B（SIGCONT 之后）：re-grant 完成后 `get_worker_state` 的 `databases` 出现目标库且 `epoch == revoke 前 + 1`；对目标库的读返回 200 | `epoch_before=1` → `phase_b_entry.epoch=2`；`phase-b-platform-read.json` 的 `open_status=200`、`query_status=200`、`query_rows=201` | `cp-cr2.json.phase_b`、`phase-b-platform-read.json` |

## experiments/步骤记录

`cp-cr2.json` 的 `steps[]`（按时间序）覆盖判据要求的全部 5 条命令：
`stack_launch → stack_ready → fixture_seed → baseline_open → baseline_read → worker_a_state_before →
epoch_before → argv_and_environment → authority_sigstop → worker_a_sigkill → replacement_worker →
phase_a_worker_state → phase_a_authority_get_database_state → phase_a_platform_read →
phase_a_pre_existing_session_read → authority_sigcont → phase_b_regrant → phase_b_platform_read`。

- **argv 与 environ（command 2）**：从 `<run-dir>/launcher-startup-attempt.json` 的签名信封读出六元 argv，
  形状 `[<rust>, "owned-worker", "http://<authority>", <cache>, "worker-a", <address>]`（`shape_ok=true`），
  二进制与被杀进程一致（`binary_matches=true`）；按 `criteria.json` 的 `revision_4.numeric_authority.cp_cr2.env`
  逐键组装 16 个环境变量，与 `ps -Eww -p <pid>` 对照：`missing/extra/value_mismatch` 全为空
  （`environment-diff.json`，敏感值已 `<REDACTED>`）。
- **SIGSTOP 的是 authority（不是 platform）**：`authority_sigstop` 步骤记录了 pid 与信号；platform 在此期间仍能
  应答 `/v1/sql/open`（返回 502），证明被冻结的确实是 grant 执行者。

## 清理状态（如实记录）

`cleanup.launcher_stop = {outcome: "unclean", reason: "platform exited without a clean proof; worker-a exited
without a clean proof", unresolved_operations: "not_verified", terminal_proof_written: null}`。
这是本探针的**预期形状**：判据要求 SIGKILL worker-a 并用直接 argv 启动替代 worker，launcher 因此拿不到
worker-a 的 clean proof。CP 探针不是性能腿，`launcher-stop` 的 clean 判据不适用于本项
（R83 的同一探针有相同的 `unclean` 形状，见 `f75ff67a` 的同名文件——只作形状对照，不复用其数字）。
未清 marker、未强启、未删卷：run 目录与 `launcher-stop.json` 原样保留。

## 未入库的文件

`replacement-worker.log` 已入库（4,766 B）。run 目录（含 backend/、cache-a/、logs/、keys/、`credential.json`）
与 launcher 日志留在 scratch `/private/tmp/r84-stageA-exec/cp/CP-CR2/`，不入 git。
