# R84 rev13 设计 v2 核验裁决

- 裁决人：协调者（主 agent）
- 日期：2026-11-06
- 输入报告：`/private/tmp/r84-rev13-design-verify2/report.md`（701 行 / 53,546 B）
  首部五字段：`DESIGN_VERDICT: FAIL`、`BLOCKERS: 3`、`ITEMS: 9`、`RELAXATIONS_FOUND: 1`、`READY_TO_IMPLEMENT: no`
- 被核验对象：`docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v2.md`
  （1,805 行 / 142,964 B / sha256 `84941532c6942e1b63c1aeb2af0980adcc7d5bc0ad63c49e787cde545cbd651d`）
- 上游裁决：`round-r84-rev13-ruling.md`（R13-1…R13-6）、`round-r84-rev13-ruling-d1-d5.md`（R13-7…R13-10）
- 用户授权原文：「/perf-iteration 不用问我，你能自动执行，就自动执行，所有的能力都授权你执行」
- 裁决边界：**三条 BLOCKER 全部维持原判（FAIL），不推翻、不降级、不改写为报告项。** 本裁决只使用三类动作——**删除**、**收紧**、**补齐披露**；不放宽任何阈值、样本量、统计口径、`legs_order`、判决标签。与 v2 文本冲突时，以 R13-* 与本裁决为准。

## 0. 判决总表

| 编号 | 对应核验项 | 判决 | 动作类型 |
|---|---|---|---|
| A13-1 | BLK-1 / U-1 | 成立，须修 | 补齐披露 + 收紧（机检） |
| A13-2 | BLK-2 / U-2 | 成立，须修 | 收紧（生产者纳入改动面 + 审计范围扩展） |
| A13-3 | BLK-3 / U-3 | 成立，须修 | 纠正逻辑矛盾 + 补齐机器后果 |
| A13-4 | U-4 / ITEM-2 | 错误，须改 | 纠正 |
| A13-5 | U-5 / ITEM-3 | 须删 | 收紧 |
| A13-6 | U-6 | 不作冻结前置 | 补齐披露 |
| A13-7 | ITEM-1 | 须改 | 纠正口径 |
| A13-8 | ITEM-4 | 须改 | 纠正（分单位） |
| A13-9 | ITEM-5 | 须补 | 补齐披露 |
| A13-10 | ITEM-6 | 须改 | 纠正 |
| A13-11 | ITEM-7 | 须改 | 规范化 + 机检 |
| A13-12 | ITEM-8 | 维持（报告层规则） | 收紧表述 |
| A13-13 | ITEM-9 | 须补 | 补齐披露 |
| A13-14 | RELAXATIONS 1 | 确认属授权收紧 | 无动作 |
| A13-15 | 冻结前置总清单 | — | 收紧 |
| A13-16 | v3 独立核验要求 | — | 收紧 |
| A13-17 | v3 改动范围闸门 | — | 收紧 |

---

## A13-1（BLK-1 / U-1）：R13-7 三处双向披露只落实一处 —— 成立，须修

**认定**：R13-7 要求的三处双向概率披露中，只有 S13-5′（行 452–455、附录 A.4′）落实；`P13-6′③`（行 992–993）只有 `EFFECTIVE SIZES` 单向描述；`H-decisions.md`（行 68–71、1343–1352）的 §8.0 追加清单不含概率，且逐字拷贝的 R13-5 原文「提高样本量属收紧而非放宽」正好落入裁决禁止的「只写收紧」。v2 自身附录 D-1 行 1736 要求三处双向披露，与条款文本不一致。

**处置（补齐披露 + 收紧，不放宽）**：

1. `P13-6′③` 必须同时打印两个方向，格式冻结为（数值以设计 v3 复算为准，v3 若复算不同须用复算值并在 §8.0 记录差异来源）：
   `EFFECTIVE SIZES: b1_samples_per_leg 60→480 (blocks 3→24); POWER two-way: zero-effect PASS 0.286→0.977; power@1.20 0.747→0.970`
2. `H-decisions.md` §8.0 必须新增一条 R13-7 条目，含：`m: 60→480`、`blocks: 3→24`、`zero-effect PASS 0.286→0.977`、`power@1.20 0.747→0.970`，并附一句明确表述：**「该变更同时提高样本量与判决统计功效；不得表述为『仅收紧』。」**
3. S13-5′ 现有文本保留。
4. **新增机检（收紧）**：断言上述两向数字在 S13-5′、`P13-6′③` 模板、§8.0 文本三处同时出现且数值一致；缺一处即 `CheckerError`（fail-closed），**不产生任何新的 `NP-*` 原因码**。V 编号按既有 `V1–V25` 空间分配，若编号已占用则顺延并在设计中标明。
5. 概率数字必须可复算：须给出输入（`sd_log`、腿数、α、power 目标、`m`）与公式，并标注 `sd_log` 来源（见 A13-6）。

## A13-2（BLK-2 / U-2）：B-3 消费点清单漏掉 Gate 0-B1 的 producer —— 成立，须修

**认定**：`legs/scripts/gate0_b1.py:38-41` 硬编码 `BLOCKS = 3`、`BLOCK_SAMPLES = 20`、`SAMPLES = BLOCKS * BLOCK_SAMPLES`（=60），是 Gate 0-B1 的唯一 collector（产 `legs/_gate0-b1-run{1,2,3}/` 与 `gate0/b1/manifest.json`，`run.json.pacing` 直接写 `BLOCKS`）。v2 的 §7.1 改动面、§9.2 行表、P1–P4 消费点表均未列它，而 §7.5 要求按 24 块重采；按现状重采仍只有 2 次停顿，`C1` 期望 23 ⇒ `2 pauses observed, expected 23` ⇒ Gate 0-B1 FAIL ⇒ 冻结前置失败。v2 新增的 `literal-consumer` 审计只接收 `check_py_source`，不覆盖 producer，故自查发现不了。

**处置（收紧）**：

1. `legs/scripts/gate0_b1.py` 的 `SAMPLES` / `BLOCKS` 改为从冻结配置派生（`effective_sizes.json` 或等价冻结件）：`SAMPLES = effective_samples`（480）、`BLOCKS = SAMPLES // BLOCK_SAMPLES`（24）；`run.json.pacing` 随派生值写出。`BLOCK_SAMPLES = 20` 不变。
2. §7.1 改动面、§9.2 行表、P1–P4 消费点表三处都必须列入 `legs/scripts/gate0_b1.py`，并标注其为 **Gate 0-B1 producer**。
3. `literal-consumer` 静态审计扫描范围从 `check.py` 扩展到 `legs/scripts/*.py`（含 producer）；审计输出必须逐条给出 `file:line` + 用途 + 允许/禁止判定，**fail-closed**：出现未登记的字面量使用点即报错，不得静默通过。审计须区分「作为有效样本量/块数使用的字面量」与「无关字面量」，并给出允许清单。
4. **冻结前置**：Gate 0-B1 必须在新形状（24 块 / 480 样本）下重采，`C1` 期望 23 次停顿；若实测为 `2 pauses observed, expected 23`，Gate 0-B1 判 FAIL，冻结不得通过。
5. **合成用例（收紧）**：把 `gate0_b1.py` 回退为字面 60 时，`literal-consumer` 静态审计与 `C1` 期望至少一处必须转红；用例须在设计中给出可执行构造。

## A13-3（BLK-3 / U-3）：PMI 的 P1 与 P4 自相矛盾 —— 成立，须修

**认定**：P1（行 872–873）要求 `INTERRUPTION.json.leg_dir_file_count == 0`、包内 `legs/<slot>/` 文件数重算 = 0、`git ls-files legs/<slot>/**` 为空、LEDGER 无该 slot 行；P4（行 884–885）要求**终局** `meta.json` 的 `rerun_index == len(void_attempts)`；I13-1′（行 866–868）又允许在同一 `rerun_index` 重跑。rev12 实测 `rev12/legs/h1-json-cursor-f-r2-1/`：7 文件、`rerun_index=0`、`void_attempts=[]`、LEDGER 有行、`git ls-files` 非空——正是 PMI 后按 I13-1′ 重跑的正常终局，故 P1 的三条与 P4 不可能同时为真。设计未定义「INTERRUPTION 存在但 P1 失败」的机器后果，可能被 I13-6′ 读成「证据伪造 ⇒ FAIL」。

**处置（纠正矛盾 + 补齐机器后果；不新增 `NP-*`）**：

1. **P1 限定为中断尝试的快照**，判据只用落盘字段：`interruptions/<slot>/PROVENANCE.json` 存在且字段完整；该快照记录的中断时刻 `leg_dir_file_count == 0`；该中断尝试**不存在** `raw.jsonl`；`INTERRUPTION.json.created_at` 与首条审计 `timestamp_ms` 在 5 s 内互证（R13-8）。
2. **删除** P1 现有的三条：包内 `legs/<slot>/` 文件数重算 = 0、`git ls-files legs/<slot>/**` 为空、LEDGER 无该 slot 行。
3. **新增 P1′（终局判据）**：该 slot 的 LEDGER 终局行 `rerun_index` 等于 PMI 之后那次尝试的序号，且 `meta.json.rerun_index` 与之一致；`void_attempts` 不含 PMI 尝试。
4. **机器后果（必须写死）**：「PMI → 同槽位重跑 → 终局」是**允许路径**，不得判 FAIL、不得产生任何 `NP-*`。只有「中断快照自相矛盾」（`PROVENANCE.json` 缺失或字段不全 / `leg_dir_file_count != 0` / 该中断尝试存在 `raw.jsonl` / 时间戳互证失败）才记**既有** `NP-INSTRUMENT`，并仍受 R13-4 约束：五项合取、每槽位 ≤1、每轮 ≤5，超出记 `NP-INSTRUMENT`。
5. **禁止性条款（写入 §8.0）**：I13-6′ 不得把「PMI 后正常重跑」读成「证据伪造 ⇒ FAIL」。
6. **合成用例（4 条，须在设计中给出可执行构造）**：① 正常 PMI + 重跑终局 → PASS；② `leg_dir_file_count != 0` → `NP-INSTRUMENT`；③ 删除 `PROVENANCE.json` → `NP-INSTRUMENT`；④ 正常 PMI 与正常终局并存时，不得出现任何 FAIL。

## A13-4（U-4 / ITEM-2）：`supersedes_freeze_sha256` 取值错误 —— 判为错误，须改

**认定**：freeze.txt 模板的 `supersedes_freeze_sha256=2bdbda18…` 指向 rev11，而该值其实是 rev12 `freeze.txt` 自己的 `supersedes` 值；rev12 实际冻结件 sha256 为 `freeze.txt a21a250b…` / `freeze.json f70b59f4…`。同块 `supersedes_freeze_commit=068b66e2`、`supersedes_package_commit=e1cf61d9` 正确，保留。

**处置（纠正 + 机检）**：

1. v3 必须**自行复算** rev12 冻结件的实际 sha256（核验者记录：`freeze.txt = a21a250b…`、`freeze.json = f70b59f4…`）；若复算与核验者记录不一致，**以复算为准**并在 §8.0 记录差异。
2. 按模板该字段的既有语义（指向上一纪元**同名**冻结件）写死正确值。
3. **新增冻结期机检（收紧）**：`supersedes_freeze_sha256` 必须等于被引用文件的实际 sha256，否则 `CheckerError`（fail-closed）。

## A13-5（U-5 / ITEM-3）：S13-1′ 的「下限 240」与 S15 的 24 块矛盾 —— 须删除

**认定**：S13-1′ 的「下限 240」与 S15 `derived_blocks == 24` 互斥，`T-B3d` 会误红；且 240 从未被 R13-7 授权（R13-7 只授权 `m=480`）。

**处置（收紧）**：

1. **删除 240 下限**，不采用 `{240,480}` 集合（那会重新开放未测配置）。
2. S13-1′ 断言：`effective_samples == 480`、`derived_blocks == 24`、`blocks == effective_samples // 20`；`T-B3d` 按此复算，不得因 240 误红。
3. v3 若在任何位置保留 `240` 字样（历史引用除外），须逐处说明理由。

## A13-6（U-6）：Gate 0-B1 24 块实测 `sd_log` 是否作冻结前置 —— 不作前置

**理由**：功率数字是设计期推导量；把它变成「先实测再定阈值」会给事后调阈值留下空间。R13-7 未对数字作承诺。

**处置（补齐披露，不放宽）**：

1. **不**把「Gate 0-B1 24 块实测 `sd_log`」列为冻结前置条件，**不**改任何功率门槛。
2. v3 必须在 §0.5 与 §8.0 两处明确写：`zero-effect PASS 0.286→0.977` 与 `power@1.20 0.747→0.970` 是**基于 rev12 3 块窗口测得的 `sd_log`（0.0462）外推的推导值，未在 24 块形状下重测**；若 24 块 `sd_log` 不同，实际功效会不同，但本纪元判决阈值不变。
3. 任何报告不得把该推导值写成实测值。
4. Gate 0-B1 仍必须在新形状下重采（见 A13-2 第 4 条），但那是**机制核验**（停顿数 23），不是功率输入。

## A13-7（ITEM-1）：B-5 的 T-B5b「回放 (a)(b)」不可执行 —— 须改口径

rev12 probe 样本只有 `{status, bytes, masked_sha256}`，无 `masked_bytes` / `span_count` / `span_keys` / `mask_spec_id`；用 (a) 复算恰好得到 20 红 / 64 绿。

**处置**：把声明改为「回放 (a) + 锚键」；说明 (b) 所需字段不存在；**新增负向测试**证明 (b) 回放会因缺字段而不可执行且 fail-closed（不得静默退化为 PASS）。

## A13-8（ITEM-4）：§1.3(a) 去重个数把每腿值混入 key 级表 —— 须分单位

**处置**：表头与脚注必须明确「distinct 按腿计 / 按 key 计」两种口径；更正为 F1pb 每腿 distinct=3、12 腿键级 36，其余每腿 1；不得把每腿值填进 key 级表。

## A13-9（ITEM-5）：身份表未给裁决件 sha —— 须补

**处置**：裁决件行补「69 换行 / 5,167 B / sha256 `2eff0acf…`」（v3 须自行复算确认）；若身份表参与机检，一并纳入。

## A13-10（ITEM-6）：§2.3.5 失败模式表的 Gate 0 报文写反 —— 须改

**处置**：改为实际报文 `2 pauses observed, expected 23`，并与 `gate0_b1.py` 的输出格式逐字一致；新增一条冻结检查，断言设计中的期望报文常量等于脚本实际输出格式（用脚本内常量或 fixture 字符串比较，不得只比对手写文本）。

## A13-11（ITEM-7）：`mask_declared`「逐字等于 criteria」不精确 —— 须规范化 + 机检

**认定**：`criteria.masked_keys` 是含 `value_kind` / `replacement_bytes` 的对象数组，probe `masked_fields` 是顺序不同的字符串列表。

**处置**：在 `probe_spec.json` 定义规范形（键名集合相等 + 每键 `value_kind` 与 `replacement_bytes` 逐字节相等，忽略顺序）；机检按规范形比较，**不得**用字符串直比。

## A13-12（ITEM-8）：K13-5′ 是报告层证据权重规则 —— 维持并收紧表述

**处置**：soak 标签仍为 **FAIL**（与 rev12 一致）；报告必须同时打印 `GATE` 与 `ATTRIBUTION` 两行；`ATTRIBUTION` 行须写「唯一越界单元为 C 臂 E1 0.8969 / E3 0.8557」；归属**不得**改变判决；不新增 `NP-*`。

## A13-13（ITEM-9）：soak MC 数字不可唯一复现 —— 须补披露

**处置**：在嵌入 `revision_11` 内容处附「**配方未唯一化**」说明，给出区间 0.686/0.754、0.707/0.724 及其来源；不得宣称唯一可复现。

## A13-14（RELAXATIONS_FOUND: 1）：确认属授权收紧

核验者记录的唯一放宽项为 `m 60→480`，已披露且由 R13-5 / R13-7 授权，属**收紧**。确认其成立，不作放宽处置。协调者在本裁决中**未新增任何放宽**。

## A13-15：v3 冻结前置总清单（全部满足才可冻结）

1. A13-1 的三处双向披露 + 新增机检；
2. A13-2 的 producer 派生改动 + 三处清单登记 + 审计范围扩展 + 24 块重采期望 + 合成用例；
3. A13-3 的 P1 重写、三条删除、P1′ 新增、机器后果、禁止性条款、4 条合成用例；
4. A13-4 的 `supersedes_freeze_sha256` 纠正 + 机检；
5. A13-5 的 240 下限删除；
6. A13-6 的推导披露（两处）；
7. A13-7…A13-13 的九条 ITEM 处置；
8. 三条不变式：
   - `criteria.json` 前 424,455 B 的 sha256 必须仍为 `cf1eb46ad4cffa8b0e5058940bc79e62e7d8269a0542c53684adf304218d81e`；
   - `criteria.json` 第 2422–2461 行（40 行阈值，含尾 LF）sha256 必须仍为 `9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff`（1,246 B）；
   - **零新增 `NP-*` 原因码**（`NP_IDS` 与 closure 镜像均不变）。

## A13-16：v3 独立核验要求

1. v3 必须由**全新的**独立 verifier 核验；不得引用本裁决或 v2 核验报告作为通过前提。
2. 核验必须**逐条复算 A13-1…A13-13**，并单列「未落实项」。
3. 报告首部必须给出五字段：`DESIGN_VERDICT` / `BLOCKERS` / `ITEMS` / `RELAXATIONS_FOUND` / `READY_TO_IMPLEMENT`。
4. 核验者必须复算 A13-15 第 8 条的三项不变式（含 `NP_IDS` 零新增）。

## A13-17：v3 改动范围闸门

v3 只允许包含：落实 R13-1…R13-10 与本裁决 A13-1…A13-13 所必需的**最小**改动 + 为这些改动所必需的测试/机检。任何超出项必须单列成「范围外提案」并标注「未获授权、不得随 v3 冻结」。

---

**本裁决不改变 R13-1…R13-10 的任何结论。** 三条 BLOCKER 原样采信，`READY_TO_IMPLEMENT` 保持 `no`，直到 v3 经新的独立核验给出 `yes`。
