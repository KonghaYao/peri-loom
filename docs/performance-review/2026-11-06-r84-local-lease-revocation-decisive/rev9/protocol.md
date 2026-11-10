# r84 revision 9 — measurement protocol (冻结件)

- 版本：revision **9**；epoch **r84-rev9**；上一版 revision 8（`../freeze.txt`）
- 适用范围：`rev9/` 下的判据、驱动、checker 与本文件构成一个自包含的冻结包；
  revision 8 的冻结件、35 条腿证据与判决文档**逐字节不变**，不参与本 epoch
- 基线 `main@ea63e9f6`；候选 `e5607b14`（`fix/r82-local-lease-revocation`，merge-base `5f811433`）

## 1. 本 epoch 的对象

84 条性能腿，由 `legs/plan.txt`（86 行，sha256 `d8f35529…`，与 revision 8 逐字节相同）唯一确定：
F1 json 12 + F1 protobuf 12 + L1 8 + B1 16 + H1 8 + X1L 4 + W1 8 + X1S 16 = **84**。

腿数、每腿样本、臂定义、`legs_order` 语义、配额、阈值、统计口径全部沿用 revision 8，只有三处
判据/仪器修正（见 `README.md` §2）与一处测量条件变更（B1 分块 pacing，见 §5）。

## 2. 一条腿的定义

一条腿 = 一个 `(scenario, protocol, arm, round, index)` 组合。每条腿：

1. 全新 run 目录 + 全新卷 + 用冻结 fixture 脚本重新 seed（201 线程 / 8,625 消息 / 20,177,069 字符）；
2. 预热不计入计时窗口；
3. 计时窗口的样本数等于 `thresholds.derived_limits.timed_samples_per_leg`；
4. 前后各取一次 `/v1/metrics` 快照；
5. 以 SIGTERM 干净停止，`launcher-stop` 必须是 `clean` + `terminal_proof_written` +
   `unresolved_operations=false`；
6. 观测器/诊断开关全程为 0。

## 3. 逐腿产物

```
legs/<leg_id>/
  leg.txt        冻结戳（criteria_sha256 / criteria_commit / freeze_tree / protocol_sha256 /
                 freeze_tag_object / epoch / freeze_commit / start_utc / end_utc / 二进制 sha 起止）
  meta.json      leg_index / rerun_index / void_attempts[] / audit_chain / launcher_stop /
                 observer_check / metrics 前后快照
  raw.jsonl      每个样本一行（见 §4 的字段）
  summary.json   summary.md   metrics.json
  soak/…         X1S 专用
  void/attempt-<k>/   被作废尝试的完整证据（字节不变）
```

## 4. `raw.jsonl` 的字段（revision 9 新增 6 个）

沿用 revision 8 的字段集，另有：

| 字段 | 含义 |
|---|---|
| `mask_spec_id` | 固定 `r84-v9-mask-1` |
| `response_masked_sha256` | 闭集掩码后的响应体 SHA-256（门禁唯一依据） |
| `response_masked_bytes` | 掩码后的字节数（报告项） |
| `response_mask_span_count` | 被掩码的值 token 个数 |
| `response_mask_span_keys` | 每个被掩码的值 token 的键名（按文档顺序） |
| `response_step_count` | cursor 场景的 step 数（pipeline 场景为 `null`） |
| `request_entries` / `response_execute_entries` / `response_close_entries` / `response_error_entries` | pipeline entry 记账（G5.8） |

`response_bytes` **保留但只报告**，不参与任何门禁（`performance.byte_invariant`）。

## 5. B1 的到达节奏（rev9 唯一非判据变化）

`performance.b1_pacing`：3 块 × 20 样本，块间 2.0 s，warmup 1 样本，payload probe 置于最后一块之后
并间隔 2.0 s。块内仍然是背靠背 20 连发，不插入任何 sleep。

- 每块准入 ≈ 441 次 < 令牌桶 500；2.0 s 停顿按 500/s 补满，覆盖 warmup 与 probe 的余量。
- 每腿从约 1.5 s 变为约 5.5 s；16 条 B1 腿合计 **+64 s**。
- 门槛：连续 3 条 B1 腿 `rejected_requests_total` 增量 = 0、`rejection_reasons_total` 无
  `rate_limit`、pipeline 内无 `quota_exceeded`；任一非零 ⇒ 不冻结（本项已在冻结前核验，
  见 `gate0.md` §B1 与 `freeze.json.gate0_entry_byte`）。
- **不得**在运行中调整块大小或停顿；该值在冻结前定死。

## 6. 冻结戳与时间顺序

每条腿的 `leg.txt` 必须记录 `criteria_sha256`、`criteria_commit`、`freeze_tree`、`protocol_sha256`、
`freeze_tag_object`、`epoch=r84-rev9`、`freeze_commit`，且五个戳与冻结值逐字一致。

时间约束（checker G6.4/G6.9）：

- `freeze.json.frozen_at_utc` **早于**第一条腿的 `start_utc`；
- 腿目录内任何文件的 mtime 不得早于 `frozen_at_utc`（G6.5）；
- `LEDGER.jsonl` 的 `start_utc` 严格单调；
- 每条 `r84-leg:` 提交的 committer time 落在 `[该腿 end_utc, 下一腿 start_utc)` 窗口内。

## 7. 逐腿提交

- 每腿一条提交，消息前缀 `r84-leg:`，**只改 `legs/LEDGER.jsonl`**（腿证据随收尾提交入库）。
- 作废尝试的提交前缀是 `r84-void:`，不匹配 `rule_8` 的 `r84-leg:` 语法，因此不进 per-leg 窗口。
- 收尾提交前缀 `r84-campaign:`，其 committer time 是最后一腿时间窗的右端。

## 8. VOID、FAIL 与重跑边界

- **VOID**：只用于 `performance.void_conditions[0..8]`。一旦命中，**立即**在同一槽位重跑
  （`performance.rerun_layout`）：原证据移入 `legs/<leg_id>/void/attempt-<k>/`，接受尝试写回同一
  `legs/<leg_id>/` 根，`meta.rerun_index` 递增。最多 2 次重跑（3 次尝试），第 3 次仍 void ⇒
  `NOT_PROVEN(NP-VOID)`。
- **FAIL**：`performance.fail_conditions[0..2]`（5xx/outcome_unknown/503/audit_unavailable、
  审计链不连续、pipeline entry 记账不符）与性能阈值未达。FAIL **不重跑**，原样保留。
- 禁止：手改 `plan.txt` / `LEDGER.jsonl`；新建顶层 `-rerunN` 目录；用补跑洗掉 FAIL；把未达的字面
  期望改写成报告项。

## 9. Gate 0-ENTRY / Gate 0-BYTE

两者都是**冻结前**完成的仪器门，不是测量腿，不写 `legs/`、不写 `LEDGER.jsonl`、不消耗重跑预算：

- Gate 0-ENTRY：证明 rev9 的仪器能区分「entry 被替换为 error entry」与「entry 被删除」，并证明
  修订后的驱动不再覆盖 step 级 `error_code`（`gate0/entry-parity/`）。
- Gate 0-BYTE：证明掩码集合由差异发现得到，且掩码器的 span 与独立结构扫描逐项相等
  （`gate0/byte-spans/`）。

任一不成立 ⇒ 不得开跑。

## 10. 收尾

`legs/scripts/r84_campaign.py --closing` 生成 `legs/perf-results.json`、`retention.json`、`summary.md`
并产生 `r84-campaign:` 提交。判决只认 `checks/check.py --legs …` 的输出；生产者
（`declared_by=r84_campaign.py`）的任何门都不参与判决。

## 11. 禁止事项（违者整轮作废）

- 改阈值、样本量、统计口径、配额、腿序；运行中调 B1 块参数；
- 开观测器/诊断（`PERI_DIAG_*`、`PERI_NATIVE_GATE_TRACE`、`PERI_DURABILITY_OBSERVER`、
  `--sql-open-observer`）；
- 复用卷或端口；跳过重新 seed；
- 用 `bash legs/scripts/run_campaign.sh`（fail-closed `exit 2`）或 `bash checks/checks.sh`
  （R83 CLI）驱动本轮；
- 把 `NOT_PROVEN` 表述为 `PASS`，或以任何方式合入 `NOT_PROVEN`。
