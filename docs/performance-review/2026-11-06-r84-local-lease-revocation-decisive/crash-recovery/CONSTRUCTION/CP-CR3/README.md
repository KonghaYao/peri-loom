# CP-CR3 — 构造探针（CONSTRUCTED，候选臂 + base 对照臂）

- 判据：`criteria.json` 的 `correctness.construction_probe.items[CP-CR3]`（commands 0–6、success_criteria 5 条、
  `on_failure`）+ `protocol.md` §13 + `adversarial.md` §7 / §3 CR-3
- 脚本：`scripts/cp_cr3.py`（逐字节取自 R83 `f75ff67a` 的 blob `2d9ab6ed…`，见 `../scripts/SOURCE.md`）
- 臂序：**先 base 对照臂（第 0 步）**，再候选臂；两臂同一 fixture、同一组命令、同一 run-dir 结构
- 结果：**两臂都 `CONSTRUCTED`**（各 6 个 `criteria` 键全部 `true`，尝试均为 1/1）

| 臂 | 角色 | run 目录 | 端口 | 窗口（UTC） | 结果文件 |
|---|---|---|---|---|---|
| base 对照 | 平台 base + worker base | `/private/tmp/r84-stageA-exec/cp/CP-CR3-base/run` | 24211 | `03:34:23Z → 03:34:41Z` | `base-control/cp-cr3-base.json` |
| 候选 | 平台 cand + worker cand | `/private/tmp/r84-stageA-exec/cp/CP-CR3-candidate/run` | 24210 | `03:35:16Z → 03:35:33Z` | `cp-cr3-candidate.json` |

两臂的二进制：平台 `a51b5725…`（base=cand 逐字节相同）；worker 候选 `b6952052…` / 对照 `1330e399…`；
launcher 两臂同为候选 `dev.py` `10c44c8a…`；`peri` CLI `22f32d09…`；fixture 同批 seed
（`verify threads=201 messages=8625 chars=20177069 focus=8625`）。

## success_criteria → 证据（两臂逐条成立）

| # | 判据（`criteria.json`） | base 对照 | 候选 | 证据文件 |
|---|---|---|---|---|
| 1 | 第 3 步观察到隔离确实发生（409 或 metrics 的隔离记录），且能归因到「pending open 未结算」 | `step3_open_status=409`、`/errors_total/database_isolated=1`、`/cleanup_ledger/isolated_records/count=1`、`/rejection_reasons_total/quarantine=1`、`unknown_recovery="operator_worker_terminal_proof_required_no_automatic_release"` | 同（`oldest_age_ms` 24 → 42） | `step3-read-<role>.json`、`step3-metrics-<role>.json` |
| 2 | 第 4 步的释放命令全部 exit 0 且输出完整保存 | `peri recover` exit 0 | `peri recover` exit 0 | `step4-peri-recover-<role>.txt`、`step4-recovery-log-<role>.txt` |
| 3 | 第 5 步的正常重启返回一次成功读（200 且行内容正确） | `query_status=200`、`rows=["issue28-focus","issue28 focus","/workspace/issue28"]` | 同 | `step5-read-<role>.json` |
| 4 | ownership marker 目录在整条链上没有被删除（允许内容变化，但须逐对象记录） | `removed=[]`、`files_before=4922 → files_after=4945` | `removed=[]`、`files_before=4925 → files_after=4948` | `markers-before/after-<role>.txt`、`markers-diff-<role>.json` |
| 5 | 两臂同 run-dir 结构、同命令、同 fixture；exit code、响应码、marker 全量 sha256、隔离记录全部落盘 | 见 `cp-cr3-base.json` 的 `steps[]`（24 步） | 见 `cp-cr3-candidate.json` 的 `steps[]`（24 步） | 两臂同结构文件集 |

## 归因（判据第 6 步）

**候选臂成功 ⇒ `CP-CR3 = CONSTRUCTED`。** 对照臂（base）同样成功，因此不存在「候选回归」路径，
也不需要把 CR-3 判 FAIL 或 UNVERIFIED——本探针只证明构造可执行；CR-3 的安全属性由后续阶段判定。

补充事实（不参与判定，只作健康度证据）：

- 两条链的审计文件都连续：`records=479`、`first_sequence=1`、`last_sequence=479`、
  `sequence_gaps=[]`、`previous_mismatches=[]`、`head_equals_tail=true`（两臂各自的 `tail_hash` 不同属正常）。
- 第 3 步的「重启尝试」按预期失败：`step3a_restart_attempt = {ready: false, exit_code: 1,
  stop.outcome: "unclean", reason: "platform exited without a clean proof"}`，即启动恢复把命名空间隔离并拒绝服务；
  这正是判据要观察的「隔离确实发生」。
- **第 3b 步与第 5 步的最终停止都是 clean**：`final_stop = {exit_code: 0, launcher_stop: {outcome: "clean",
  reason: "terminal_proof_written", unresolved_operations: false}}`；恢复实例的停止同样 clean。
- 未清 marker、未强启、未删卷；两臂的 run 目录与全部 `launcher-*.log` 原样保留在 scratch。

## 文件与入库口径

| 文件 | 说明 |
|---|---|
| `cp-cr3-candidate.json` / `base-control/cp-cr3-base.json` | 主记录（24 步、每步命令/退出码/原始输出、binaries、host） |
| `step3-read-*.json` / `step3-metrics-*.json` | 隔离读与 metrics 读数 |
| `step3a-restart-attempt-*.json` / `step3b-direct-platform-*.log` | 重启尝试与直接启动平台 |
| `step4-peri-recover-*.txt` / `step4-recovery-log-*.txt` | 受支持释放路径的完整输出 |
| `step5-read-*.json` | 释放后的成功读 |
| `markers-before-*.txt` / `markers-after-*.txt` / `markers-diff-*.json` | 逐对象 sha256 清单与差异 |
| `platform-environment-*.json` | 直接启动平台时使用的环境（敏感值已脱敏） |
| `fixture-seed.txt` | seed 的 stdout/stderr |

`step3b-direct-platform-<role>.log` 被 `.gitignore:7` 的 `*.log` 规则命中，按 D-11 用 `git add -f` 入库。
`credential.txt` 只在 scratch（0600），**不入 git**；run 目录（backend/、cache-*/、logs/、keys/、
`connection.json`）同样留在 scratch。
