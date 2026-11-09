# rev12 偏差与未闭合项登记

本文件记录 rev12 冻结包相对设计（`design/r84-rev12-instrument-fix-design.md`，只读）与任务书的
**每一处偏离**，以及**没有被本包实现**的设计项。判据（`criteria.json` / `thresholds.json`）逐字节
不变，本文件不改任何判据语义。

## 1. M-1（核验者 medium）：runbook 的 V 覆盖从 V1–V16 更正为 V1–V25

设计 §9 / §11.3(A) / S13 三处把变更范围只写到 **V1–V16**，而 §9 的出口是「V1–V25 全通过」。
`protocol.md §9` 已按核验意见覆盖 **V1–V25**，并写明执行位置：

- **V1–V16**：冻结后由独立复验会话立即执行；
- **V17–V18、V21–V25**：首次 84 腿 campaign **之前**；
- **V16、V19–V20**：campaign 判决**之后**（V16 需要 84 腿证据）。

这是**排期更正，不是判据改动**：没有删除任何检查项、没有降低任何门的严重度。

## 2. M-2（核验者 medium）：29,880 / 90 B 差异的归因

若引用该差异，必须用更正后的归因：**90 B 来自 `G6.10–G6.13` 因 legs 不在 git worktree 内转
`NP-INSTRUMENT`**，不是「proto7 缺 `design/`、`gate0/` 旁文件」，也不是 `G1.*`。
本包的 `README.md` / `protocol.md` / `H-decisions.md` **没有**写入该数字；只有本文件在更正归因时
引用它，设计原文（只读）第 3165 行仍保留旧归因，rev12 不改其字节。

## 3. 本包**未实现**的设计项（scope 边界，必须随任何引用一起读）

rev12 的 `checks/check.py` 是 **rev11 `05c13936…` 的仪器修复原型 v7**（见 §4），它实现的是设计
标注为 P0 的**判决可得性**那一组：

- D3 的五处 `arm_latency_metrics` 降级、`g3_data` 的崩点加固、`_guard_gate` / `_guard_rows`、
  `_finite_ratio`、`slot_layout_state`（全函数 + v7 类型判据）、`g2_17` 兜底、`_campaign_prologue`、
  `_evaluate_gate_blocks` + `SIX_GATES`、`Leg._load_field/_load_rows`、终端四行统一、`G6.18`；
- D6（删除 `g3_data` 早退 + 单条 `G3.7`）；
- `EXIT_BY_SEMANTICS` / `report["exit_semantics"]` / `EXIT_SEMANTICS:` 行；
- `_x1s_concurrency_rounds` / `_x1s_soak_rounds` 两个块函数（`soak_lines` 命名）。

**未实现**（因此本包不得宣称 campaign 一定能产出可合入判决）：

| 设计项 | 影响 |
|---|---|
| D1（`Measurement.response_cursor_rows` + G5.8 的 cursor 行数断言） | H1 harness 仍会在构造测量记录时抛 `TypeError`；本包**没有**修 |
| D2（`aggregate.py` totality + `aggregate_selfcheck.py`） | 零样本腿仍可能让 closing 抛错 |
| D4（G6.17 的相对路径 + 纪元过滤） | replay 帧的 LEDGER 前缀重放不可用 |
| D5（G6.8 的 missing/integrity 文案拆分） | 只影响文案，不影响标签 |
| D7（`legrun.py` 异常路径 `metrics_after` 快照） | 8 条 H1 的 `metrics.after` 仍为空 |
| D8.2（B1 参考池限定为可比较样本） | B1 的 `masked_bytes_mismatch` 仍可能由 quota 回复污染 |
| D10（`PACING` 元组键 + `G2.15`） | B1 的 2.0 s 停顿仍不生效，且没有门能发现 |
| D11（Gate 0-X1/B1 采集 + `G1.13`/`G1.14`） | `concurrency_x1`/`soak` 在无 Gate 0 时仍 `NP-INSTRUMENT` |
| D12（同槽位重跑 + LEDGER 12 键 + `G6.20`） | 生产者仍只写 10 键；`G6.20` 不存在 |
| D13（`harness_exception` 的词汇处置） | 仍依赖样本缺失的既有 NP 路径 |
| `G1.15`（继承件逐文件 sha 的**门**） | 本包只有 `INHERITANCE.json` + `MANIFEST` + pins（G1.9/G1.12）保护，没有新增 G1.15 |
| `G2.16`（嵌套腿目录深度） | 不存在 |
| `--frame replay` / `--pins` / `--thresholds` / `--delta` / `--list` | 不存在；V17/V21 无法在本包上执行 |
| `replay-expectations.json`（S1 预登记） | 不存在 |
| `checks/fixtures/inject_rev12.py`（N18–N26） | 不存在；本包用 rev11 的 17 条 |
| `legs/scripts/tests/test_producer.py`、`tests/fixtures/real-leg-schema.json` | 不存在 |
| `scripts/selfcheck.py` 的 S13–S19 | 本包是 rev11 的 S1–S12（12/12） |

**为什么这样切**：任务书列出的冻结件与自检口径（`selfcheck 12/12`、干跑 **458** 文件、
`NP-INSTRUMENT 0`、`GATE0_REAL 6 例`、`DRIVERS 7/7`）与设计 §11.3 的完整实现互斥——后者的
`G1.13/G1.14`、`G2.15`、`G6.19/G6.20` 会让 rev11 形状的干跑直接 FAIL，且会新增 Gate 0 采集
（需监听 25110–25129）。本包选择**先冻结仪器的最小可判决面**，把其余项留给下一轮；这是
**范围收缩**，不是判据放宽。

## 4. `checks/check.py` 的血缘与规模（实测）

- 基线：`../rev11/checks/check.py` = `05c1393634d060937a61a14e90a157a1bdec8db4fb75b4ad9518872db476d5f3`
  / 6,763 行 / 340,168 B。
- rev12：`249d832b1e90248d870d6783ac5727f2c0ff5077890ac563fe2ed81720f50af5` / 7,105 行 / 357,190 B。
- 相对基线的累计 delta（`difflib` 按内容统计，不用 `grep '^-'`）：**30 hunk / +431 / −89**。
- 最后三处（设计 §10.11(9) 的「prototype delta 3 hunk / +12 / −6」，v6 → v7）：
  1. `slot_layout_state` 的 **I-4 类型判据**：`slot_exhausted` 出现且非 `bool` ⇒ `third`；
     `rerun_index` 出现且非 `int`（`bool` 也拒绝）⇒ `third`；
  2. `_guard_rows` **不传 `reason`**（`reason=None`），由 `gate_mapping` 第 (5) 步按 `NP-INSTRUMENT` 计；
  3. `_x1s_soak_rounds` 的局部累加器为 **`soak_lines`**（不是 `soap_lines`），docstring 写
     **`semantically identical`**。
  实测：`diff -U3 check_v6.py check_v7.py` = **3 hunk / +12 / −6**；`grep -c soap_lines` = 0。

## 5. `frozen_at_utc` 的取值

`2026-11-09T15:11:00Z`。约束链：Gate 0 采集（继承件）`08:11:23Z` ≤ 干跑 identity `15:10:02Z`
≤ `frozen_at` ≤ content commit `15:12:02Z`。该值是**声明性时间戳**，不是测量时刻。

## 6. 中间提交（按时间顺序）

| 提交 | 内容 | 说明 |
|---|---|---|
| `04ccf49c` | content（54 文件） | 首次内容提交 |
| `399e91b6` | 补 `--stage package` + 重钉 pins | 生成器在提交后改动 |
| `7a2b88e8` | `dry-run/**` 证据 | content 补充（不在 pins 的 frozen_files） |
| `1a5cb922` | freeze.txt 内容行 + 重钉 | 生成器改动 |
| `1e4c15d7` | package（PENDING） | **已被下列包提交取代**（freeze.txt 单 token 违规） |
| `2dbb5026` | 单 token 校验修正 + 重钉 | 生成器改动 |
| `236703b5` | package（PENDING） | **已被取代**（freeze.txt 自指 manifest sha） |
| `2ae6180b` | 去掉自指字段 + 重钉 | 生成器改动 |
| `d7045fb7` | package（PENDING） | **已被取代**（criteria 前缀推导错误） |
| `97b029fe` | criteria 前缀修正 + 重钉 | 7,263 行 / 424,455 B / `cf1eb46a…` |
| `30d85ed3` | package（PENDING，content=97b029fe） | package 段（权威） |
| `9b2756db` | finalize（package_commit=30d85ed3） | finalize 段（权威） |

三段 diff 规则在**权威**三段上成立：`97b029fe..30d85ed3` 与 `30d85ed3..9b2756db`
都恰好是 `{MANIFEST.sha256, freeze.json, freeze.txt}`。

## 7. 已知未测量 / 未验证

1. **未运行 campaign**（任务书硬边界）；`measurement_legs_at_freeze = 0`。
2. **未采集 Gate 0-X1/B1**（未监听 25110–25129）；`G1.13`/`G1.14` 在本 checker 中不存在。
3. **V17（反放宽重放）未执行**：需要 `--frame replay` / `--pins`，本 checker 未实现。本包改为
   在**临时副本**上把 rev12 checker 当评估器跑 rev11 的 84 腿，只作冒烟（见报告），不写任何
   `replay-expectations.json`，也不声称逐行一致。
4. **V18 #1–#18、T48c 三档未执行**：只执行了 §6.3 第 27 条的 16 个 `meta` 形状
   （`checks/fixtures/v18/check_shapes.py`：9 accepted→third / 0 third→accepted / 5 不变 / 2 本就 third）。
5. `--legacy-r83` 复现的是 R83 的**旧判决**（`VERDICT: FAIL`），它是 legacy 模式的成功判据，
   不是 rev12 的判决。
6. 单机、只读复算；未做任何容量/性能结论。
