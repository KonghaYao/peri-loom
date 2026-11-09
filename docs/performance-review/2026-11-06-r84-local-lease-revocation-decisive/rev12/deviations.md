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

---

# 第二部分：rev12 复验修复轮（2026-11-06，实现到「设计 §11.3 全量 + 权威包重建」）

**授权原文**（用户对 `/perf-iteration` 的明确授权，本部分所有涉及耐久时点/审计写入时点/校验语义/
槽位耗尽裁决/H 编号/S10 路径的处置均引用此句，不再逐条写「协调者批准」）：

> `/perf-iteration 不用问我，你能自动执行，就自动执行，所有的能力都授权你执行`

## D-29（阻断 B6 的证据掩盖）：干跑改到真实相对路径 + 键集从 `Measurement` 派生

- **原文/事实**：`checks/fixtures/make_campaign_rev12.py` 把 `legs/` 放在干跑仓库根
  （`legs_dir = out / "legs"`），并**手写** `"response_cursor_rows": 8625` 与
  `legs/perf-results.json`。于是 `G6.17` 的 `git show <sha>:legs/LEDGER.jsonl` 恰好能解析、
  H1 的字段缺陷恰好被手写值掩盖、D2 的聚合缺陷根本不在路径上。
- **更正**：干跑树改为 `out/docs/performance-review/2026-11-06-…/rev12/legs`（与包内真实相对
  路径一致）；每条 `raw.jsonl` 记录一律经
  `harness.issue28.runner.Measurement(**fields).as_record()` 构造（写错字段名 ⇒ `TypeError`，
  即真实生产者会犯的错直接暴露）；`perf-results.json`/`retention.json`/`summary.md` 由
  **真实生产者** `aggregate.write_documents()` 产出；Gate 0-X1/B1 帧经
  `leglib.write_gate0_frame(..., synthetic=True)` 写出；`legs/plan.txt` 随腿复制。
- **原因**：设计的 §1.N2 要求干跑暴露缺陷而不是掩盖缺陷。干跑生成器随后**自校验**
  （84 腿 / 每 scenario 腿数 / ≥480 文件 / H1 每腿 20 timed / 三份产物齐备 / `leg.txt` 无重复键），
  不符即非零退出。

## D-30（设计更正 L-1）：`G6.19` 的「四戳相等」只能是「每个二进制各自一对相等」

- **原文**（设计 §1.N6 / §4.1 第 19 行）：「`leg.txt.{platform,worker}_sha256_{start,end}` 四值相等」。
- **更正**：实现为 `platform_sha256_start == platform_sha256_end`、`worker_sha256_start ==
  worker_sha256_end`，且两对分别等于 `freeze.json` 的 `binaries.platform` / `binaries.worker_candidate`，
  并额外要求两对**不相等**（平台与 worker 是不同文件）。
- **原因**：字面「四值全等」在真实数据上不可满足（平台与 worker 二进制必然不同 sha）——这是一个
  不可执行的字面；按「更严格且可实现」读法实现：两对内部一致 + 各自对冻结值 + 两对不同。

## D-31（设计更正 L-2）：`G1.15(c)` 的 `parser_fingerprint` 键名以实测为准

- **原文**（设计 §2.2）：`parser_fingerprint` 含 `second_impl_py` / `mask_occurrence` /
  `entry_accounting` / `classify_record` 四个值。
- **更正**：`gate0/real-bodies/INHERITANCE.json` 用**这四个键**重新生成（旧文件里是
  `method`/`_mask_occurrence_problems` 等另一套键名，与 checker 计算不出交集）；checker 现在
  额外要求**键集合相等**，多一个键或少一个键都 FAIL。
- **原因**：指纹只有在键可对得上时才起作用；要求集合相等是纯收紧。

## D-32（设计更正 L-3）：`response_cursor_rows` 的期望行数从冻结判据文本解析，不写字面量

- **原文**（设计 §1.D1.2）：「`response_cursor_rows == rows == expected_rows == src.derived`」。
- **更正**：`src.derived`（`thresholds.json.derived_limits`）里**没有** 8625；该数字只出现在
  `criteria.performance.response_entry_invariant.h1_extra` 的文本里。实现改为从该文本用
  `response_rows\s*==\s*(\d+)` 解析，缺失则整条子断言不适用（仍由 `rows > 0` 与
  `response_cursor_rows == rows` 兜底）。
- **原因**：既不引入新字面量，也不假装 `derived` 里有这个值。

## D-33（设计更正 I-1）：`legs/scripts/tests/fixtures/real-leg-schema.json` 的两个键集分开命名

- **原文**（设计 §2.0 / T36）：「`Measurement` 字段表 ⊇ `real-leg-schema.json` 的键集；每条
  `leg.txt` 的每个键恰好一行」。而同一段又说该快照「从 `f1-…/leg.txt` 派生的 36 键」。
- **更正**：快照同时记录 `leg_txt_keys`（rev11 `leg.txt` 的 36 键）与 `measurement_keys`
  （rev11 `raw.jsonl` 的 41 键）。T36 断言 `Measurement` 字段 ⊇ `measurement_keys`，并单独断言
  `leg_txt_keys` 在真实腿里每键恰好一次。`test_producer.py` 第三组断言 `PACING` 解析与重复键形状。
- **原因**：`leg.txt` 的键（`uname_srm` 等）不可能出现在 `Measurement` 里；把两个键集混成一句是
  设计里的笔误，分开命名后两条断言都可执行且更严格。

## D-34（设计更正 I-2）：`G3.8` 的 E1「方向反转」诊断只在两方向真不同时成立

- **原文**（`check.py` 既有实现）：`abs(gv - 1/val) < 1e-9` ⇒ 记「declared as throughput first/last」。
- **更正**：当 `val == 1.0` 时 `1/val == val`，同一行会同时命中「相等」与「反向」两条，产生假
  FAIL（干跑与真实平坦数据都会命中）。实现加 `abs(val - 1.0) > 1e-12` 前置条件。
- **原因**：这是诊断文案的适用域修正，不改变任何相等比较（`abs(gv - val) > 1e-9` 仍先判 FAIL）。

## D-35（新实现）：`G6.20` 与 `perf-results.legs[].valid` 的对齐

- 生产者 `aggregate._leg_declaration` 的 `valid` 原为 `leg.status == "OK"`（大小写敏感），
  与 checker 的 `slot_layout_state == accepted and status.upper() == "OK"` 不一致。
- **实现**：生产者统一 `str(status).strip().upper() == "OK"`；checker 在 `G3.7` 里把
  `perf-results.legs[].valid` 与自身现算值逐腿比较，不一致 ⇒ `G3.7` FAIL（`M-R12-06`）。
- **原因**：`perf-results.legs[].valid` 是 §3.6(6) 要求的「accepted 名单」，必须是可重算值。

## D-36（新实现）：Gate 0-X1/B1 的真实采集与端口

- **采集**：2026-11-06 用一次性隔离栈真实采集。Gate 0-X1 两次（端口 **25110/25111**、各 4,000 raw
  行、16 blocks、`synthetic=false`）；Gate 0-B1 三次（端口 **25112/25113/25114**、各 60 timed
  样本、3 blocks、**每次两条实测停顿 2.001–2.010 s**、`timed_seconds` 4.191/4.293/4.272）。
  二进制 sha256 与 `freeze.json.gate0.real_bodies.binaries` 相同（platform `a51b5725…`、
  worker_candidate `b6952052…`、launcher `10c44c8a…`、fixture `092c2ad7…`）；配额为默认；每次
  采集使用独立 run 目录（`/private/tmp/r84-stageA-exec/runs/gate0-*`）与卷，采集后容器已停止。
- **端口偏差**：设计 §2.2 把 Gate 0-B1 放在 **25120–25129**；本轮任务书只允许 **25110–25119**，
  因此三次 B1 采集落在 25112–25114。`G1.13/G1.14` 只拒绝 25000–25083（测量腿端口），两段都可接受。
- **原因**：不采集则 `concurrency_x1`/`soak` 先天 `NP-INSTRUMENT`（设计 §0.3 S-C 不允许）。

## D-37（未闭合）：`G1.15(b)(c)` 在 `replay` 帧的作用域

- rev11 包没有 `INHERITANCE.json`，按设计 §2.2 的「作用域谓词」，`replay` 帧报告
  `INHERITANCE: absent (no claim)` 且不改变行状态；`package` 帧缺失则 FAIL。
- **未闭合**：`parser_fingerprint` 的 `second_impl_py` 依赖 `checks/second_impl.py` 的**绝对**字节；
  若将来只把该文件换成本地变体而不改继承件，`G1.15(c)` 会 FAIL 并指向重采——这是设计意图，
  但本轮未做「重采后 `source_epoch` 改写」的演练。
