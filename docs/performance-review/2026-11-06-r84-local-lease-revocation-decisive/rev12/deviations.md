# rev12 偏差与未闭合项登记

本文件记录 rev12 冻结包相对设计（`design/r84-rev12-instrument-fix-design.md`，只读）与任务书的
**每一处偏离**，以及**没有被本包完成**的事项。判据（`criteria.json` / `thresholds.json`）逐字节
不变；本文件不改任何判据语义，也不削弱任何门。

> 状态（本轮）：设计 §11.3 的实现清单**已全部落地**并在 `checks/check.py`（`ed2c1aeb…`，9,021 行）
> 与四个生产者/自检脚本中可执行。下面的第一部分是**当前事实**；第二部分保留上一轮的 D-29…D-37，
> 第三部分是本轮（复验修复）新增的 D-38 起。

## 1. M-1（核验者 medium，仍有效）：runbook 的 V 覆盖是 V1–V25

设计 §9 / §11.3(A) / S13 三处把变更范围只写到 **V1–V16**，而 §9 的出口是「V1–V25 全通过」。
`protocol.md §9` 按核验意见覆盖 **V1–V25**，并写明执行位置：

- **V1–V16**：冻结后由独立复验会话立即执行；
- **V17–V18、V21–V25**：首次 84 腿 campaign **之前**；
- **V16、V19–V20**：campaign 判决**之后**（V16 需要 84 腿证据）。

这是**排期更正，不是判据改动**：没有删除任何检查项、没有降低任何门的严重度。
本轮把 **V18 做成可执行入口**（`checks/fixtures/v18/check_matrix.py`，25/25），并接进
`scripts/selfcheck.py` 的 S20。

## 2. M-2（核验者 medium，历史归因，仍然有效）

若引用「29,880 / 90 B」差异，必须用更正后的归因：**90 B 来自 `G6.10–G6.13` 因 legs 不在 git
worktree 内转 `NP-INSTRUMENT`**，不是「proto7 缺 `design/`、`gate0/` 旁文件」，也不是 `G1.*`。
本包的 `README.md` / `protocol.md` / `H-decisions.md` **没有**写入该数字；只有本文件在更正归因时
引用它，设计原文（只读）仍保留旧归因，rev12 不改其字节。

## 3. `checks/check.py` 的血缘与规模（实测）

- 基线：`../rev11/checks/check.py` = `05c1393634d060937a61a14e90a157a1bdec8db4fb75b4ad9518872db476d5f3`
  / 6,763 行。
- rev12：`ed2c1aeb1cb3b0f21ec038a6ac121839f4c9d9cc3cd46aec8ba626e7c609c8fa` / 9,021 行。
- 相对基线（`difflib` 按内容统计，不用 `grep '^-'`）：**109 hunk / +2,408 / −150**。
- 设计 §10.11(9) 的「prototype delta 3 hunk / +12 / −6」仍可在最终文件里逐条指认：
  1. `slot_layout_state` 的 **I-4 类型判据**：`slot_exhausted` 出现且非 `bool` ⇒ `third`；
     `rerun_index` 出现且非 `int`（`bool` 也拒绝）⇒ `third`；
  2. `_guard_rows` **不传 `reason`**（`reason=None`），由 `gate_mapping` 第 (5) 步按 `NP-INSTRUMENT` 计；
  3. `_x1s_soak_rounds` 的局部累加器为 **`soak_lines`**（不是 `soap_lines`），docstring 写
     **`semantically identical`**。
  实测：`grep -c soap_lines` = 0；`slot_layout_state` 的 16 形状对照见
  `checks/fixtures/v18/check_shapes.py`（9 accepted→third / 0 third→accepted / 5 不变 / 2 本就 third）。

## 4. `frozen_at_utc` 的取值

由 `scripts/make_rev12_freeze.py --stage finalize` 在 package commit 之后写入 `freeze.json` /
`freeze.txt`；约束链（S15 自检）：Gate 0 采集（真实件，本纪元）≤ 干跑 identity ≤ `frozen_at`
≤ content commit。该值是**声明性时间戳**，不是测量时刻。

## 5. 提交链（三段模型，H-2）

本轮按设计 §11.3 C.3 的顺序重建：

`content commit`（判据 + 检查器 + 生产者 + 文档）→ `--stage pins` → `--stage manifest` →
`--stage package`（`freeze.json.package_commit` 为 JSON `null`）→ `--stage finalize`（回写
package sha 并重算身份）→ `--stage check`。

两段 diff 各恰 3 路径（`{MANIFEST.sha256, freeze.json, freeze.txt}`）；具体 sha 由 finalize 记录在
`freeze.json` 与交付报告中，本文件不再副本化（上一轮把中间链写在这里，全部被取代，属陈旧信息）。

## 6. 已知未测量 / 未完成（本轮结束时的事实）

1. **未运行 84 腿 campaign**（任务书硬边界）；`measurement_legs_at_freeze = 0`。
2. **未做真实掉电/机器崩溃演练**；回归 oracle 与干跑都是确定性输入。
3. **V17 的 30 行逐行重放**由独立复验执行；本包只提供 `--frame replay` 与
   `replay-expectations.json`（预登记），不在构建期跑 campaign 证据。
4. **`G1.15(c)` 的「重采后改写 `source_epoch`」演练**未做（D-37）：解析路径未变，
   `parser_fingerprint` 4 键与 `second_impl.py` 一致。
5. **V18 的第 10 项与 §5.3.1 的 `PENDING_RERUN` 可达性**以自洽证据下的折叠结果为准（`G2.17`
   先拦），不构造「自相矛盾证据 + 其余全 PASS」的逃生口。
6. 单机、只读复算；**未做任何容量/性能结论**。
7. **已闭合**：上一轮自报的「干跑 `identity/freeze.json` 与 ROUND_DIR pins 需生成器同步重钉」
   ——`make_campaign_rev12.py` 现在同时重写两处 pins（复验 §5 E③ 已确认），本轮干跑的
   `G1.9`/`G1.11`/`G1.15`/`G6.17` 均 PASS。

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

---

# 第三部分：复验修复轮（2026-11-06，闭合阻断 B-1 与四项就绪缺口）

## D-38（更严，未削弱）：`legs/drivers.sha256` 是 21 条，设计 §2.5 计划 16 条

- 设计 §2.5 从 rev11 的 17 条推算：删 `arm_selfcheck.py`（N7）⇒ 16 条，并要求 campaign 前后
  `drivers-diff` 的 `entries_* == 16`。
- 本包实际是 **21 条**：16 条之上增加了 rev12 的新交付物——`aggregate_selfcheck.py`、
  `gate0_b1.py`、`gate0_x1.py`、`tests/test_producer.py`、`tests/fixtures/real-leg-schema.json`。
- **性质**：更严。每一个都是会被执行的脚本或它会读的 fixture；把它们钉进身份清单只会扩大
  漂移检测面，不改变任何门的判据。`selfcheck S1` 逐条校验（21 条 = 21 个 sha/lines/bytes）。
- **未改动**：`entries_* == 16` 的 campaign 期断言属于**运行期**产物（`campaign/drivers-diff.json`），
  本轮不跑 campaign；实现者需在 campaign 期把期望改成实测的 21（这是本轮唯一会与设计文字冲突的
  计数，且方向是「多钉了 5 个文件」）。

## D-39（冲突披露）：V18 的 A/B 轴在**最终 verdict** 上落 `NP-VOID`，不是 `NP-INSTRUMENT`

- 设计 §5.3 的 25 项表把第 1/2/4/5/7/13/14/16/17 项的「期望标签」写成
  `NOT_PROVEN(NP-INSTRUMENT)`。实测：这些项的**目标门**确实是 `NOT_PROVEN` 且原因是
  `NP-INSTRUMENT`（已逐项断言 `report["gates"][<gate>]["reasons"]` 含 `NP-INSTRUMENT`），
  但**最终 `VERDICT:` 行**是 `NOT_PROVEN(NP-VOID)`。
- 原因（可复现，不改判据）：A 轴「腿集缺失」与 B 轴「字段缺失」的同一注入也会让 `G2.8/G2.9/G2.12`
  （腿数/槽位）或 `G6.8/G6.20`（LEDGER）FAIL，`gate_mapping` 第 (2) 步先于第 (5) 步把
  `G1/G2/G6` 的 FAIL 折成 `NP-VOID`。设计 §5.3.2 只为 G5 讨论过这个次序问题，没有覆盖 G2/G6。
- **实现选择**：不发明新判据。断言按两层做——目标门的状态（含 `NP-INSTRUMENT` 原因）按设计表，
  退出码按设计表（5），最终标签只对 §5.3 明确写了 `NP-VOID` 的 D 轴与 v6 形状做断言。
  并集仍精确是 `{1,2,3,5}`，`6` 不出现。
- **需要协调者裁决的部分**：若要求最终标签也必须是 `NP-INSTRUMENT`，那就必须改 `gate_mapping`
  的优先级或让 G2/G6 对这些注入不判 FAIL——两者都是判据/严重度变更，本包不做。

## D-40（实现取舍）：`G1.14` 的 `gate0_b1` 拒绝计数断言读 raw，而不是读不存在的 metrics 快照

- 冻结判据原文：**「连续 3 条 B1 腿 rejected_requests_total 增量 = 0、rejection_reasons_total
  无 rate_limit、pipeline 内无 quota_exceeded；任一非零 ⇒ 不冻结、不得靠重跑洗掉」**。
- Gate 0-B1 采集器（`legs/scripts/gate0_b1.py`）**不写** `/v1/metrics` 快照（Gate 0-X1 才写
  `window-before/after.json`、`driver-summary.json`），所以三个 run 目录里没有
  `rejected_requests_total` 字段；且它的 `summary.calibration.failures` 是**硬编码 0**。
- 因此 `check.py::gate0_b1_rejections` 做两层读取：
  1. **计数器若存在就读**（`window-before/after.json` 求增量、`driver-summary.json` 读绝对值；
     `rejection_reasons_total` 的 `rate_limit` 必须为 0）——未来补采 metrics 时自动生效；
  2. **始终读 raw 行**：每行必须 `status == 200`、`outcome == "ok"`、`response_error_entries == 0`，
     且 `error_code/detail/mask_error/entry_count_error/operation/outcome` 里不得出现
     `rate_limit`/`quota_exceeded`；`summary.blocks[].failures` 必须为 0。
- 现状事实：3 个 run 各 60 行全部 `status=200`、`outcome=ok`、`response_error_entries=0`。
- 负向控制 `T49`（`--self-test`）注入一条 `429 / rate_limit` ⇒ `G1.14` FAIL，证明断言真的读取。

## D-41（实现取舍）：聚合器全函数化的落点

- 设计 §1.D2 第 2 条要求 `build_document` 是**全函数**、任何 `NotComputable`/`ValueError` 都转成
  NOT_PROVEN 块。实现分三处（`legs/scripts/aggregate.py`）：
  1. `_trimmed_or_none()`：空池返回 `None`，让 W1 的 `_ratio(None, …)` 语义生效（这是复验 B-1 的
     精确触发点：`:1315`/`:1317` 先求值 `trimmed_mean([])`）；
  2. W1 的比值判定**先于** bootstrap，`bootstrap_ratio_of_stat` 的空簇 `NotComputable` 也降级为
     NOT_PROVEN（不改变有样本时的任何数值）；
  3. `_total_block()` 包住 `gates_block` / `retention_block` / `gate0_instrument`，`_guarded()` 同时
     捕获 `ValueError`；兜底对象是 `_np_gate()`（七门齐全、每轮 NOT_PROVEN、`thresholds` 空）。
- **不削弱**：兜底只会让声明变 NOT_PROVEN（合入通道关闭），checker 仍独立重算并比对（G3.7）。
  真实 rev11 84 腿的 `perf-results.json` 与修复前**逐字节相同**（除 `statistics_module_sha256`
  这一自指字段），门向量逐项一致（`concurrency_x1=NOT_PROVEN, soak=FAIL, non_inferiority_latency=FAIL,
  non_inferiority_h1=NOT_PROVEN, write_w1=PASS, retention=FAIL, X1L=OBSERVATION_ONLY`）。
- 新增形状：`aggregate_selfcheck.py` 6 → **8**（`w1_zero_timed`、`w1_no_duration`）；
  `tests/test_producer.py` 9 → **10** 个用例（子进程断言「三份文档 + `write_w1=NOT_PROVEN` + 无
  traceback」）。

## D-42（证据刷新）：包内 `dry-run/` 由当前 checker 与当前生成器重跑

- 上一版包内 `dry-run/` 是 rev10 时代产物（`checker_sha256=249d832b…`、7,105 行、负向控制 17/17、
  `checker.json` 无 G1.13/G2.15/G6.20）。本轮用 `checks/fixtures/make_campaign_rev12.py` +
  `checks/check.py`（`ed2c1aeb…`）+ `inject_rev12.py` 重跑并覆盖五个文件：
  `acceptance.json`、`checker.json`、`dataset-manifest.txt`、`negative-controls.json`、
  `negative-controls.md`。
- 干跑的判据仍是「**仪器演练**」：合成常数时长、`identity_frame=dryrun`、不是性能证据。

## D-43（新入口）：V18 的 25 输入矩阵

- 新增 `checks/fixtures/v18/check_matrix.py`（30 个用例之外的独立入口，可 `--build` 自建
  §5.3.2 基树、`--only` 单项调试、`--json-out` 留证），并被 `scripts/selfcheck.py` 的 **S20** 调用。
- 基树是 `make_campaign_rev12.py` 的 84 腿演练树：先断言静息标签 `VERDICT: PASS` / 6 门全 PASS，
  再逐项注入（每项一份独立副本，用后即删）。
- 现有 16 个 `meta` 形状（`check_shapes.py`）与 `T48c` 三档**保持不变**，25 项不替换它们。
- 每项断言：四行各恰一条、无 traceback、`--json-out` 可解析（第 21 项按 §0.4 码 2 允许无）、
  `exit == EXIT_BY_SEMANTICS[exit_semantics]`、`merge_allowed=false`、目标门状态与原因、
  并集 `{1,2,3,5}` 且 `6 ∉ 并集`。
