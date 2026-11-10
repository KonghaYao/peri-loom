# r84 rev13 判据修订包设计 **v12**

```text
DESIGN_VERSION: v12
SUPERSEDES: v11
BASELINE_VERIFICATION: verify11 FAIL / BLOCKERS 1 / ITEMS 3 / RELAXATIONS_FOUND none / READY_TO_IMPLEMENT no — /private/tmp/r84-rev13-design-verify11/report.md，960 行 / 43,263 B / sha256 248dbfe259cef2bb25a717d50e953360fd4ca5b5eff3c6d2a9b06ef95fcc1eb4
SUPERSEDED_DESIGN: rev13-criteria-amendments-design-v11.md / sha256 036dcf891c11e8cf7327c15112951335e706ec40318d5562c0e3eacffa080ced / 5,116 行 / 468,604 B / commit e75215b58ae9db368cc8dac1a4bcedb949b76cab
```

- 性质：**只读分析产物（设计文档）**。本轮未启动栈/容器、未做任何测量、未改 `rev12/`、`rev12-run/`、
  `rev13-design/` 或任何既有证据的字节；唯一写入是本文件（`.peri/plans/`，被 `.gitignore` 忽略）。
  未运行 `rev12/legs/scripts/plan.py`（其末行会覆盖冻结的 `legs/plan.txt`）。
- 对象：`docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/`（rev12 冻结包）、
  其后的 rev12 84 腿 campaign（`rev12-run/`）、设计 v1/v2/v3/v4/v5/v6/v7/v8/v9/v10/v11、十一份独立核验报告（v1–v4 在
  `rev13-design/`，v5 在 `/private/tmp/r84-rev13-design-verify5/report.md`、1,048 行 / 60,139 B /
  sha256 `4276ad11e45a631c38cbdf2345805cbd5fb84bef16def97f0f48419644befe2d`，v6 在
  `/private/tmp/r84-rev13-design-verify6/report.md`、1,069 行 / 65,867 B /
  sha256 `fc4edb75988b77e90dc9d808281cf694dd13c7ade3f2824c875b005df347c22e`）；v7/v8/v9/v10/v11 五份核验报告的身份见 §1.1 的同一张表；三份协调者裁决。
- 范围：**只设计 rev13 判据修订包**。rev12 的纪元判决 `close-with-FAIL` 不重判、不追溯、不重跑。
- **本文件 supersedes v1、v2、v3、v4、v5、v6、v7、v8、v9、v10 与 v11**（v7 / v8 / v9 / v10 / v11 的身份行见 §1.1 的同一张表）：
  - v1：`rev13-design/rev13-criteria-amendments-design-v1.md`，sha256 `8dfeac6c…5cc307f4`，1,694 行 / 116,073 B。
  - v2：`rev13-design/rev13-criteria-amendments-design-v2.md`，sha256 `84941532…cbd651d`，1,805 行 / 142,964 B。
  - v3：`rev13-design/rev13-criteria-amendments-design-v3.md`，sha256
    `623b228976930cd94d23353a6600a8947c59fd95a142f42e0eaa8d405373c741`，2,355 行 / 182,115 B。
  - v4：`rev13-design/rev13-criteria-amendments-design-v4.md`，sha256
    `e71a4de1d8ef081b18f080179813fb6a11d85cc5153011f592aeb1e0fa14d6f6`，2,744 行 / 233,143 B。
  - **v5**：`rev13-design/rev13-criteria-amendments-design-v5.md`，sha256
    `b5148bdde11a34700a358fdf7201935b44f7a099bb4fdfed5a7cfa3c89870cb1`，3,002 行 / 256,941 B。
  - **v6**：`rev13-design/rev13-criteria-amendments-design-v6.md`，sha256
    `a472c4c31be4baf4c8d1cb80489dad92b41b89ef7444de5f7d60d800b8f7bdb7`，3,190 行 / 282,543 B，
    commit `a029d6a6f34cb7f6ab8f463d90d19645b878cc00`（**v7 轮的基座**；独立核验 = verify6）。
  - 与 v1/v2/v3/v4/v5/v6/v7/v8/v9/v10/v11 冲突时**以 v12 为准**；十一者中未被 v12 显式修改的条款继续有效，且已逐条重写入本文件
    （正文**不写「见 v1…v11」**：核验者可能只读 v12。唯一允许引用旧版本行号的地方是 **§11 差异清单**）。
- **v7 的唯一任务**：闭合 verify6 独立核验报告（`/private/tmp/r84-rev13-design-verify6/report.md`，
  `VERDICT: PASS / BLOCKERS: 0 / ITEMS: 12 / RELAXATIONS_FOUND: none`）的 **12 条 ITEM**，不做任何其它改动、不夹带；
  只允许**顺带修同类缺陷**（假的机检断言、内部数字/行号/编号矛盾、身份自指错误），逐条登记在 §11.8.3。
  逐条对照见 **§0.9 闭合表**与 **§11.8**。
- **v6 的历史任务（已完成，保留为记录）**：闭合 verify5 独立核验报告的
  **2 条 PARTIAL（ITEM-1、ITEM-3）与 7 条新发现（N-1…N-7）**。逐条对照见 **§0.8 闭合表**与 **§11.7**。
- **v5 的历史任务（已完成，保留为记录）**：闭合 v4 独立核验报告（`rev13-design/rev13-design-verify-report-v4-20261106.md`）的
  **3 条 BLOCKER、8 条 ITEM 与 1 项 RELAXATION 发现**；逐条对照见 **§0.7 闭合表**与 **§11.1–§11.5**。
- **自称约定（v7 修订；verify6-ITEM-12 的闭合）**：v7 的正文是 v6 的逐字副本加本文件 §11.8 登记的改动，因此正文中
  **历史性的** `v5`/`v6` 自称（例如「v5 撤回 v4 的 m=60 降级常量组」「v6 清除 §3.5 的 m=60 残留」）保持原样——
  它们描述**被本文件继承的 v5/v6 内容**或 **v5→v6 这一步本身**，不是自指；v7 对**自身**（本文件、本冻结、
  本设计的落点与行号）的表述一律写 `v7`。
- **自称判据（v7 轮的 11 条，历史层：右端 = v7 文件 3,605 行 / 331,541 B / sha256 `03b59130…9541`；v12 自身的身份判据见 §11.14.1；§0.3 的 11 条在 v7/v8/v9/v10/v11/v12 上的逐条定义与向量见 §11.14.6；只列 11 条，可机检；不承诺「全文再无 v5/v6」）**：① 头部 `DESIGN_VERSION: v7`；② `SUPERSEDES: v6`；
  ③ 标题行含 `**v7**`；④ §0.3 标题含 `v7 自证`；⑤ §2 标题 `判据条款 v7`；⑥ §6.1 标题 `v7 改动/不动的文件`；
  ⑦ 附录 A 标题 `规范性格言 v7`；⑧ 附录 D 标题 `不得随 v7 冻结`（§0.6 与 §0.4 的 A13-17 行同句）；
  ⑨ §0.4 的 A13-16 行含 `v7 由全新 verifier 核验`；⑩ §9.6 标题 `本版（v7）`；
  ⑪ §7.0 的「设计身份」与附录 C-9 都指向 `rev13-criteria-amendments-design-v7.md`（字段名 `design_v7_sha256`）。
  **为什么只列 11 条而不写「全文零命中」**：v9 文件实测 369 行含 `v5` 或 `v6`（含 `v5` 的 239 行、含 `v6` 的 212 行；按词边界口径 359 行；v9 实测，命令与读数见 §11.11.3；v10 的实测见 §11.12.2；v11 的实测见 §11.13.6；v12 的实测见 §11.14.6），其中绝大多数是历史步骤、锚点列与
  核验报告引用；把它们一并改成 `v7` 会制造与事实不符的断言（verify6-ITEM-12 指出的正是这种「条件自我实现」）。**适用范围（v10 更正；verify9-ITEM-8 的闭合；逐条定义与四向量见 §11.12.3）**：①–③ 是头部三行（`DESIGN_VERSION` / `SUPERSEDES` / 标题）；④–⑧ 是 5 处标题（§0.3 / §2 / §6.1 / 附录 A / 附录 D 的标题，均含 `v7`）；⑨ 是 §0.4 的 A13-16 行；⑩ 是 §9.6 标题（v7/v8 为 `本版（v7）`，v9 起改为 v9/v10，故 v9/v10 为假）；⑪ 是 §7.0 与附录 C-9 的自指（v7/v8 指向 v7 文件与 `design_v7_*`，v9/v10 已更正，故 v9/v10 为假）。④–⑨ 在 v7/v8/v9/v10 上均为真；历史层读数为 v7=`11111111111`、v8=`00011111111`、v9=`00011111100`、v10 见 §11.12.2、v11 见 §11.13.6。v12 的身份判据见 §11.14.1，不依赖本节。
  可核对性因此改为两步：**v5→v6 的改动面**由 §11.7 的 34 行逐 hunk 表登记，**v6→v7 的改动面**由 §11.8.4 的
  逐 hunk 表登记，而 `diff(v5, v7)` 的每个新增行必须落在两步登记的并集内（§11.9 的集合不变式，已执行）。

## §0 摘要

### 0.1 一句话

v7 保留 v6 的全部结构、全部裁决与 v6 对 v5 的闭合结果（2 PARTIAL + 7 新发现），并**只**闭合 verify6 的
**12 条 ITEM**（§0.9 逐条给出落点与机检）：N-3 的两处假计数（V7-1）、§11.7.0 的三套互斥读数（V7-2）、§8.2 的
§8.2 的旧命中数（V7-3）、F-2 的 45 行与缺 3 锚点（V7-4）、F-2 的 sha12 口径（V7-5）、§7.0/C-9 的 v5 自指（V7-6）、
V6-7 的零命中断言（V7-7）、V6-1 的「正文无」（V7-8）、§0.4 的悬空子节引用（V7-9）、三处检查编号/锚点错配
（V7-10）、§11.7.3 的不可执行判据（V7-11）、自称约定与 C-1 的 HEAD（V7-12）。v7 **不新增任何 `NP-*`**、
不改任何阈值/估计量/bootstrap 参数、不改 `legs_order`/腿数/端口，也不新增任何 `S26+`；`criteria.json`
前 424,455 B 与第 2422–2461 行保持逐字节不变。
v6 保留 v5 的全部结构、全部裁决与 v5 对 v4 的闭合结果（3 BLOCKER / 8 ITEM / 1 RELAXATION），并**只**闭合
verify5 的 **2 条 PARTIAL（ITEM-1、ITEM-3）与 7 条新发现（N-1…N-7）**：§3.5 的 m=60 残留（V6-1）、§0.2 的
三行陈述（V6-2）、§11.5 的可复现统计与 7 个补登记 hunk（V6-3/V6-4）、63 位值的出现次数（V6-5）、
`per_file_token_multiset` 与 `G2.3b` 的冲突（V6-6）、`STRING` 术语（V6-7）、§0.7 的两个锚点（V6-8）、
`GATE0_B1_PAUSE_FMT` 的新增登记（V6-9）。v6 **不新增任何 `NP-*`**、不改任何阈值/估计量/bootstrap 参数、
不改 `legs_order`/腿数/端口，也不新增任何 `S26+`；`criteria.json` 前 424,455 B 与第 2422–2461 行保持逐字节不变。
v5 保留 v4 的全部结构与全部裁决（A13-1…A13-17、R13-1…R13-10；`frame` 与 soak 归因只记录；
`m 60→480` 为前缀兼容实现），并**只**闭合 v4 独立核验报告的 3 条 BLOCKER、8 条 ITEM 与 1 项
RELAXATION 发现：把写坏的 A1 前缀 sha256 恢复成**本轮现算**的 64 位值（BLOCKER-1）、
逐字恢复 §9.3 被删的 R-7…R-12 六条「无放宽扫描」断言（BLOCKER-2 / RELAXATION）、
把 `literal_consumers` 的去重键定为**唯一**的 `(file, line)` 并使四处计数与四处断言一致（BLOCKER-3），
外加 8 处术语/计数/身份/完备性精度修正（§11 逐条）。
v5 **不新增任何 `NP-*` 原因码**、不改任何阈值/估计量/bootstrap 参数、不改 `legs_order`/腿数/端口，
也不新增任何 `S26+` 机检编号；`criteria.json` 前 424,455 B 与第 2422–2461 行保持逐字节不变（§10.2 已复算）。
**唯一被删除的机制**是 v4 自造的「m=60 降级常量组」——它同时违反 R13-7（执行 `m=480`）与
S21①/P-8（`effective_value==480`），v5 撤回它并把降级改写为「本设计作废」（§2.4.5，属**收紧**）。

### 0.2 v2 → v3 变更摘要（逐条，全部可追到 A13-*）

> 本表是**历史**，v6 未改动其中任何一条的实质。相对 v3 的这张表，v4/v5/v6 一共只动过**三行**：
> 第 **3** 行（`h1-json-cursor-f-r2-1` 的文件数 **7 → 6**，核验报告 v3-ITEM-9）；
> 第 **5** 行（「降级只允许 m=60」→「v3 曾把『降级只允许 m=60』写成 fallback，**v5 已撤回该通道**（§2.4.5）」——
> **这一行是 v5 自己改的、当时未登记**，verify5-ITEM-3）；
> 第 **15** 行的「不参与判定」措辞（核验报告 v3-ITEM-4）。v4 曾声称「唯一改动是第 15 行」——该句为假
> （v4 核验报告 ITEM-3）；v5 改成「两行」仍不完整（漏第 5 行）；v6 改为**三行全列**。
> 三处都在 §11 登记：第 3 行与第 15 行见 §11.2 的 ITEM-9 / ITEM-4，第 5 行见 **§11.7 的 V6-2**。

| # | 变更 | v2（缺陷） | v3（处置） | 依据 |
|---:|---|---|---|---|
| 1 | **三处双向披露** | 只有 S13-5′ 有概率；P13-6′③ 只有尺寸、H-decisions §8.0 只有「收紧」 | P13-6′③ 打印冻结行（§2.6 P13-6′③，逐字常量）；H-decisions §8.0 新增 R13-7 条目（含两组概率 + 冻结句）；S13-5′ 保留；三者由 **S23** 机检一致 | A13-1 |
| 2 | **Gate 0-B1 producer** | `legs/scripts/gate0_b1.py:38-41` 硬编码 3 块/60 样本，未进改动面 | 改为派生（`SAMPLES, BLOCKS = leglib.effective_b1()` ⇒ 480 / 24；另断言 `BLOCKS == SAMPLES // 20`）；在 §6.1、§8.2、§2.4.3（P1–P4）三处登记为 **Gate 0-B1 producer**；literal-consumer 审计扩到 `legs/scripts/*.py` 并 fail-closed | A13-2 |
| 3 | **PMI 的 P1** | P1 要求槽位包内文件数=0、`git ls-files` 为空、LEDGER 无行 ⇒ 与「终局 `meta.json`」互斥（rev12 的 `h1-json-cursor-f-r2-1` 为 6 文件 + `rerun_index=0`） | P1 收窄为**中断时刻快照**（`PROVENANCE.json` + 空 leg-dir 副本 + 无 `raw.jsonl` + 时间互证）；删三条；新增 **P1′** 终局判据；写死允许路径与机器后果；4 条合成用例 | A13-3 |
| 4 | **`supersedes_freeze_sha256`** | `2bdbda18…`（= rev12 自己指向 rev11 的值） | `a21a250b…`（rev12 `freeze.txt` 实际 sha256，本轮现算）；`freeze.json.supersedes` 同时写 `freeze_txt_sha256`/`freeze_json_sha256`；**S24** 机检 | A13-4 |
| 5 | **240 下限** | S13-1′「下限 240、上限 480」+ T-B3d「240 合法」+ §2.3.6「只允许 240 或 480」⇒ 与 `derived_blocks==24` 互斥 | 删除 240 下限与 `{240,480}`；三条断言 `effective_samples==480` / `derived_blocks==24` / `blocks==effective_samples//20`；v3 曾把「降级只允许 m=60」写成 fallback，**v5 已撤回该通道**（§2.4.5）；T-B3d 改为「240/60 必须被拒」 | A13-5 |
| 6 | **`sd_log` 外推披露** | §0.5 只写「双向」，未说明概率是外推 | §0.5 与 §7.0（= §8.0 等价章节）两处写明「基于 rev12 3 块窗口输入外推、未在 24 块形状下重测」；24 块实测 `sd_log` **不作冻结前置** | A13-6 |
| 7 | **T-B5b 回放口径** | 「回放 (a)(b)」不可执行（probe 无 `masked_bytes`） | 改为「回放 (a) + 锚键」并给出 20 红/64 绿；新增负向测试证明 (b) 因缺字段不可执行且 **fail-closed** | A13-7 |
| 8 | **§1.3(a) 单位** | 每腿 `distinct` 混入 key 级表 | 表头/脚注区分「按腿计 / 按 key 计」；F1pb 每腿 3、12 腿键级 36，其余每腿 1（键级合计 108） | A13-8 |
| 9 | **裁决件身份** | 「70 / 5,657」且无 sha | `69` 个换行 / `5,167` B / sha256 `2eff0acf…`；另补 d1-d5 与 v2verify 两件 | A13-9 |
| 10 | **Gate 0 报文** | 「23 pauses observed, expected 2」（写反） | 实际报文 `<run>: 2 pauses observed, expected 23`（格式 `"%s: %d pauses observed, expected %d"`）；**S21** 用脚本实际格式与 fixture 渲染对拍 | A13-10 |
| 11 | **`mask_declared`** | 「逐字等于 criteria」不可实现（对象数组 vs 字符串表、顺序不同） | `probe_spec.json` 定义**规范形**（键名集合 + 每键 `value_kind`/`replacement_bytes` 逐字节，忽略顺序）；机检按规范形，**禁止字符串直比** | A13-11 |
| 12 | **soak 归因行** | K13-5′ 只写「F 臂越界才可引用」，未规定并列行 | 报告必须并打 `GATE`/`ATTRIBUTION` 两行；`ATTRIBUTION` 写「唯一越界单元为 C 臂 E1 0.8969 / E3 0.8557」；不改判决、零新增 NP | A13-12 |
| 13 | **soak MC 配方** | 引用 0.686/0.754、0.707/0.724 未标注 | `revision_11` 内嵌处附「**配方未唯一化**」+ 两组区间 + 来源；不得宣称唯一可复现 | A13-13 |
| **14** | **（v3 新发现，属必要修正）selfcheck 的 S 编号冲突** | v2 反复要求「新增 S15」，但 rev12 的 `scripts/selfcheck.py` **已占用 S15–S20**（S15 身份 diff、S16 继承、S17 replay、S18 deliverables、S19 design tables、S20 V18 矩阵） | v3 的新增自检改用 **S21–S25**（未占用），并在 §9.4 逐条定义 | A13-2/A13-15（可实施性） |
| **15** | **（v3 新发现，属必要披露）冻结散文的 m=60 描述** | `rule_b1.gate_sample_set`「4 x 60 = 240」、`rule_b1.statistics.tm10`「floor(0.10*240)=24 … 中间 192」、`thresholds.derived_limits.tm10.note` 同义 | 新增 **S13-1′.c**：这些**只描述 m=60**，不是上限；`tm10` 的**公式**（`k=floor(0.10n)`，`check.py:445-452` 现算 n）是唯一的 B1 统计量判定式，这三处散文**不参与统计量求值**、但**被 `G3.5` 静态锚**（`check.py:2385-2391` 要求 `tm10_definition` 行含 `floor(0.10*240)=24` 与 `192`）；H-decisions 与 `deviations.md` 登记（§7 F-13） | A13-6 同类（披露）；R13-5 未授权改字面量 |

### 0.3 三条硬边界（v7 自证，本轮现算，命令见附录 C-1）

```text
A1  criteria.json 前 424,455 B（0 基 [0,424455)） sha256 = cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e
    7,263 个 LF；末行 "  }"；0 基下标 424,455 的字节是分隔符 ","
A2  criteria.json 第 2422–2461 行（40 行，含各行行尾 LF） sha256 = 9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff
    规范形式 "\n".join(40 行) + "\n"，实测 1,246 B（不带尾 LF 会得 6d295a83…，1,245 B —— 错）
    A2 的字节区间 = [150631,151877)，完全落在 A1 内 ⇒ A1 ⇒ A2
A3  legs/plan.txt sha256 = d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1
    86 行 = 2 注释 + 84 腿；端口 25000–25083（84 个互不相同）；rerun_index 全为 0
A4  NP_IDS（check.py:122）= 8 个，与 criteria.performance.statistics_v84.reason_priority 逐项相同：
    ['NP-REPORTING','NP-VOID','NP-PLATFORM','NP-BYTE','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-EFFICACY']
    gate_reason_closure 4 门：concurrency_x1 5 / non_inferiority_latency 7 / soak 3 / non_inferiority_h1 6
```

> **A1 的 BLOCKER-1 更正（v4 核验报告 §7）**：v4 在 5 处（§0.3 本块、§1.1 身份表、§6.4 `freeze.txt` 的
> `criteria_prefix_sha256`、§10.2「实测输出（本轮）」、附录 C-1 输出）把 A1 写成了 **63 位**十六进制
> （丢掉了 `…0e505894` 之后的那个 `5`），并且 §10.2 该块自称「本轮现算」。v5 已**只用**现算值：
>
> ```bash
> cd /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
> PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
> import hashlib
> b = open('rev12/criteria.json','rb').read()
> print(len(b), hashlib.sha256(b[:424455]).hexdigest(), len(hashlib.sha256(b[:424455]).hexdigest()))
> print(b[:424455].count(b'\n'), repr(b[424455:424456]))
> "
> ```
>
> ```text
> 432839 cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e 64
> 7263 b','
> ```
>
> 交叉核对：v3 设计（`…-design-v3.md` 行 48/134/1491/1883/2053）的 64 位值与上式**逐位相同**。
> v4 的 63 位值在 v7 中**不出现在任何身份行、输出块或判据字符串里**；它只作为「这是错值」的说明出现在
> **6 行**：§0.3 本块、§0.8 的 N-3 行、§11.1 的 (a) 格与 (d) 格、§11.1 的「为什么是 BLOCKER 级」格、
> §11.7 的 V6-5 行（verify6-ITEM-01 的更正：v6 写的「四处」与 1/3 两个计数都是假）。
> 复算入口（v7 实测；下面三条 `grep -cF` 命令即本节的完整口径，可逐条重跑——§11.9 只做 v5→v7n 的集合统计，不产出这三个数）：`grep -cF '5058940bc79'` == **6**；
> `grep -cF '50589450bc79'`（正确值的前缀片段）== **9**（该计数**含本行的命令串自身**，故比纯引用行多 1）；
> `grep -cF '<63 位完整值>'`（执行时把占位符替换为 §11.1 (a) 的整串）== **2**。


### 0.4 全量落实表（R13-1…R13-10 与 A13-1…A13-17 → 章节 → 一句话 → 机检方式）

> 本表是**唯一索引**；§10.1 给出冻结前置的可勾选清单。凡「机检」列写 `S2x` 的都指
> `rev13/scripts/selfcheck.py` 的新增自检；写 `T-*` 的指 `check.py --self-test` 的用例；
> 写 `G5.12` / `G6.17` / `C1…C7` 的指 campaign 期 checker。

| 编号 | 章节 | 一句话 | 机检方式 |
|---|---|---|---|
| **R13-1** | §2.4 F13-1…F13-5；§3.1；§6.1 | `NP-FRAME` 不批准；`frame` 只记录、不门控、不重测 | S22（`frame_spec` 带/范围/scope）；T-B1a/b/c；V-9…V-11 |
| **R13-2** | §2.5 K13-5′ 删除表；§3.10 | K13-4（池化 4→8）不批准，整条删除 | V-13（`pooled`/`retry_round_and_pool` grep 零命中）；R-9（soak 判决函数逐字未改）；**R-4**（每臂每轮 4 腿不变，v5 追加） |
| **R13-3** | §2.5 K13-1′/K13-2′；§2.6 P13-5′ | K13-3 不批准；`GATE`/`ATTRIBUTION` 两行并列 | T-S1；V-12；R-7 |
| **R13-4** | §2.3 I13-1′…I13-6′；§2.3.4 | PMI 接受（落盘字段、五项合取、≤1/槽、≤5/轮、披露） | T-PMI-1…4；S23?→**不**；`check.py` 的 `interruptions` 记账（§2.3.3） |
| **R13-5** | §2.4 S13-1′/.a/.b/.c；§6.2 | `m=480` 允许，两项冻结锚（A1/A2）不变 | S21；P-1/P-2/P-8；T-B3a/b |
| **R13-6** | §2.1–§2.6；§7.0 | A.1/A.2/A.6 接受；A.4 降为记录项；A.5 不变；裁决写入 H-decisions 并在 §0.4 引用 | P-15（H-decisions 逐字六段）；S25 |
| **R13-7** | §2.4 S13-5′/D13-1；§2.6 P13-6′③；§7.0 | `m=480` + 三处**双向**概率披露，缺一即 FAIL | **S23**（三处一致 + 概率可复算）；T-D1 |
| **R13-8** | §2.3 P5′；§1.3(e) | PMI 起点锚 = `created_at` + 首条审计 5 s 互证；终点不等值；禁 mtime | T-PMI-1/3；S?→`check.py` 的 P5′ 断言 |
| **R13-9** | §2.1 B13-5′ 表第 4 行；§2.1 B13-5′.a；§7 F-5 | H1 = 0 duration + 1 baton；登记冲突 5 | T-B2a/b/c/d；V-3 |
| **R13-10** | §2.4 F13-3/F13-4；§6.1 | 删除「出框重测」；`narrower_band_is_forbidden` 只在 S22 | S22（**冻结期** selfcheck：失败即阻止冻结，但不产生 campaign 期 `check.py` 的 `CheckerError`、不进入 G4/`gate_mapping`、不改变任何判决标签——R13-10 的「不产生 `CheckerError` 或任何判决后果」按此口径成立，见 §7.0 与 §9.4）；V-11；R-3 |
| **A13-1** | §2.4 D13-1；§2.6 P13-6′③；§7.0 | 三处双向披露 + 数值一致 + 零新增 NP | **S23**；T-D1 |
| **A13-2** | §2.4.3（P1–P4）；§6.1；§8.2；§2.4.4 | `gate0_b1.py` 派生 + 三处登记 + 审计扩展 + 24 块重采 + 合成用例 | **S21**；T-M1；T-B3e；V-20 |
| **A13-3** | §2.3.2 P1/P1′；§2.3.3 机器后果；§2.3.5 用例；§7.0 禁止条款 | P1 收窄为中断快照；删三条；P1′ 终局；允许路径不得 FAIL | T-PMI-1…4；V-21；R-11 |
| **A13-4** | §6.4 freeze.txt 块；§1.1 身份表 | `supersedes_freeze_sha256 = a21a250b…`（rev12 `freeze.txt` 现算） | **S24**；V-22 |
| **A13-5** | §2.4 S13-1′；§3.5；§7 F-9 删除 | 删除 240 下限；三条 `== 480 / == 24 / == 480//20` | **S21**；T-B3d |
| **A13-6** | §0.5；§7.0；§5.4 | 概率是外推值、未在 24 块形状下重测；不作冻结前置 | **S23**（输入/公式齐备）+ 文档断言（两处子串） |
| **A13-7** | §3.7；§9.2 T-B5b/T-B5g | 回放 (a) + 锚键；(b) 缺字段不可执行且 fail-closed | T-B5b（20 红/64 绿）；T-B5g（`ReplayNotAvailable`） |
| **A13-8** | §1.3(a) | 表头/脚注分单位；F1pb 每腿 3 / 键级 36 | 附录 C-5 复算输出 |
| **A13-9** | §1.1 | 裁决件 `69` 换行 / `5,167` B / `2eff0acf…` | 附录 C-1 复算输出 |
| **A13-10** | §2.4.4；§2.4.5 | 报文 `2 pauses observed, expected 23`；与脚本格式对拍 | **S21**（`GATE0_B1_PAUSE_FMT` 渲染）；T-M1 |
| **A13-11** | §2.1 B13-2′；§9.4 S25 | `mask_declared` 规范形（忽略顺序、逐键逐字节） | **S25**；G5.12（禁字符串直比） |
| **A13-12** | §2.5 K13-5′；§2.6 P13-5′ | soak 仍 FAIL；两行并列；`ATTRIBUTION` 指名 C 臂 0.8969/0.8557 | T-S1；V-12；R-7 |
| **A13-13** | §2.5 K13-5′；§5.5 | 内嵌「配方未唯一化」+ 区间与来源 | P-15（H-decisions 子串）；S23 附检 |
| **A13-14** | §0.5 | 确认唯一放宽项 `m 60→480` 属授权内收紧（双向披露） | R-3；S21 |
| **A13-15** | §10（含 §10.2 三项不变式） | 冻结前置总清单 + 三条不变式复算 | §10.1 清单逐项 |
| **A13-16** | §9.6 | v7 由全新 verifier 核验；五字段；逐条复算 A13-1…13 + 不变式 | §9.6 |
| **A13-17** | §0.6；附录 D | 只允许最小改动；超出项单列、不得冻结 | 附录 D 存在性检查 |

### 0.5 「零新增放宽」声明（含 A13-6 / A13-14 要求的披露）

**(1) 唯一的判决语义改动**（与 v2 相同，本处**补上 A13-6 要求的外推披露**）：

| # | 改动 | 方向 | 授权 |
|---:|---|---|---|
| 1 | B1 每腿计时样本有效值 60→480 | **双向**：`δ≥1.20` 收紧（power 0.747→0.970）；`δ≤1.10` **放宽**（零效应 PASS 0.286→0.977，合入通道由「几乎不可通行」变为可通行） | R13-5（「收紧」表述）+ R13-7（强制双向披露） |

**(2) 两组概率是外推值，不是实测值**（A13-6，逐字要求见 §7.0）：

> `zero-effect PASS 0.286→0.977` 与 `power@1.20 0.747→0.970` 是**基于 rev12 3 块窗口的输入外推得到的
> 推导值，未在 24 块形状下重测**。输入是 rev12 的 m=60 窗口（腿级 tm10 的合并腿内 `CV=0.168`、
> k=4 腿/臂、bootstrap 仅 4 cluster 的 ×1.10 放大），外推模型见 §5.1；由此得 m=480 的
> `sd_log=0.0462`（**该 0.0462 也是外推值，不是 24 块实测**）。若 24 块形状下真实 `sd_log` 不同，
> 实际功效会不同，但**本纪元的判决阈值不变**（`b1_tm10_ceiling=1.1` 等 40 行逐字节不变）。
> `Gate 0-B1` 的 24 块重采只用于**机制核验**（停顿数 23 与生产者派生正确），**不是功率输入**。

**(3) 除 (1) 外无任何放宽**：无新增 `NP-*`、无标签归属改动、无样本集合改动、无阈值/估计量/bootstrap 参数/
腿数/腿序/端口改动。§4 给出逐处自审表。A13-14 确认：核验者记录的**唯一**放宽项就是 (1)，
它已披露且由 R13-5/R13-7 授权，本裁决与 v7 均**未新增**任何放宽。

### 0.6 范围闸门（A13-17）

v7 只包含：落实 R13-1…R13-10 与 A13-1…A13-13 所必需的**最小**改动，以及为这些改动所必需的测试/机检，
外加 v4 核验报告 3 BLOCKER + 8 ITEM + 1 RELAXATION 的闭合（§0.7、§11）。
- 「最小」的判定标准：删掉该条后，A13-15 的某一项无法机检，或 v4 核验报告指出的某条缺陷仍然成立。
- 任何超出项一律进入**附录 D「范围外提案（未获授权、不得随 v7 冻结）」**，正文不得引用其结论。
- v3 相对 v2 新增的**非 A13 条目**只有两条（§0.2 第 14/15 行）：S 编号冲突修正与冻结散文过期披露。
  二者都不是新判据，属「让已授权条款可实施」的必要修正，理由与证据在 §0.2 与 §7 F-13。
- v4 相对 v3 的改动曾在 v4 的 §11 列过（2 BLOCKER + 12 ITEM）。v5 相对 v4 的改动**全部**列在 §11，
  共 **3 条 BLOCKER + 8 条 ITEM + 1 项 RELAXATION 的闭合**，加一条机械自称替换（`v4`→`v5`）与由此产生的
  必要连带（标题、supersedes、本表指向、附录 C-9/C-10 的文件名）。**无任何新增判据、无任何阈值/样本量/
  统计口径/判决标签/`legs_order` 的改动**；唯一被删除的**机制**是 v4 自造的「m=60 降级常量组」，
  删除方向是**收紧**（见 §2.4.5 与 §11.2 ITEM-1）。
- v6 相对 v5 的改动**全部**列在 §11.7（9 项语义 + M1…M10 机械连带，逐 hunk 表见 §11.7.3）；
  v7 相对 v6 的改动**全部**列在 §11.8（12 条 ITEM 的闭合 + M11…M18 机械连带，逐 hunk 表见 §11.8.4），
  并由 §11.9 的集合不变式兜底（`diff(v5, v7)` 的每个新增行都落在两步登记的并集内，**已执行**）。
  **v7 无任何新增判据、无任何阈值/样本量/统计口径/判决标签/`legs_order` 的改动。**

### 0.7 闭合表（verify4 的 3 BLOCKER + 8 ITEM + 1 RELAXATION → v5 落点 → 机检 → verifier 如何复算）

> 本表是 **v5 的验收索引**（v6 修两个锚点；v7 只把锚点数 45→48、补 3 行并修正 F-2 的 sha12 口径——
> verify6-ITEM-04/ITEM-05）。**列内 `L<n>` 一律指 v5 行号**，
> 复算方式：在 `rev13-criteria-amendments-design-v5.md` 上 `grep -nF '<该格引用的唯一片段>'`，命中行号必须等于 `n`；
> **48 个唯一行号**的逐条机检表见 **附录 F-2**（锚点 → v5 行号 → v7 行号）。v7 自身的行号见 F-2 的最后一列。
> 机检编号**只用既有 S21–S25**（不新增 S26+），`T-*` 指 `check.py --self-test` 用例。
> 「为什么不是夹带」一列见 §11 的逐条登记（v5 的 73 个 hunk 见 §11.5.1，v6 的改动见 §11.7）。

| 项 | 性质 | v5 落点（章节 + 行号） | 机检 | verifier 如何独立复算 |
|---|---|---|---|---|
| **BLOCKER-1** | A1 前缀 sha256 被写成 63 位（5 处） | §0.3 更正块（L84）；§1.1 身份表（L210）；§6.4 `criteria_prefix_sha256`（L1800）；§10.2 实测输出（L2263）；附录 C-1 输出（L2439） | **S24**（身份表一致性）+ **P-1** | 对 `rev12/criteria.json` 取前 424,455 B 现算 sha256，必须 == 64 位 `cf1eb46a…d81e`；63 位错值的 `grep -n` 命中只允许出现在「说明错值」的 **6 处**（§0.3 更正块 / §0.8 的 N-3 行 / §11.1(a) / §11.1(d) / §11.1 的「为什么」格 / §11.7 的 V6-5 行），不得出现在任何身份行或输出块 |
| **BLOCKER-2** | §9.3 的 R-7…R-12 被删除、8 处悬空引用、§9.7 不可满足 | §9.3 恢复六行（L2095 起）；§9.3 的两张表（表头 L2110 / L2127；首行 L2112 / L2129）；§9.7 措辞（L2214）；§11.3 逐条声明（L2889） | **R-1…R-12**（R 系列本身）+ §9.7 前置 | §9.3 **两张表各 12 行**（断言表 + 机检表）且逐行一一对应；§0.4/§6.1/§9.7/§10.1/附录 F 的 8 处引用逐一在解析表（L2129 起）里落到存在的 R 行 |
| **BLOCKER-3** | `literal_consumers` 去重键 `(file,line,token)` 与 30/34 计数不相容 | §2.4.3 指针对象（L806）；§3.2 扫描规则与 A/B/C 三表（L1202）+ 改动后推导表（L1213）；§9.1 P-18（L2055）；§9.4 S21②（L2146）；§11.1 BLK-3（L2864） | **S21②** + **P-18** | 用 §3.2 的 `tokenize` 规则在 rev12 树上复算：**41 hits / 34 pairs / 37 triples**；按 v5 的 5 处编辑得到 **37 hits / 30 pairs / 32 triples**；断言用 **pair** 键 ⇒ `len(sites)==30` 自洽 |
| **ITEM-1** | 降级三处互斥（override 删除 vs `{480,60}` vs `==480`） | §2.4.5 重写（L917）；§2.6 ③（L1042）；§6.2 常量载体（L1736）；§6.4（L1832）；§7.0（L1877）；§7.1 F-3/F-13（L1953）；§3.5（L1359）；§9.1 P-8/P-15/P-17（L2045/2052/2054）；§9.4 S21①/⑦ 与 S23①/③（L2146/L2148）；附录 A.4′（L2326）、B（L2388）、C-10（L2712） | **S21①** / **S21⑦** / **P-8** / **S23①③** | **面向产物**复算：`effective_sizes.json` 恰 1 个 override、`direction=="increase"`、`effective_value==480`；`power_disclosure.json` 的键集合不含任何 `*_DOWNGRADE` 键；把 `effective_value` 改成 60 或 240 ⇒ S21①/⑦ 与 S23 同时 `CheckerError`。降级不再是可测量配置（§2.4.5 的「设计作废」条款） |
| **ITEM-2** | S23③ 的散文式跨行、非连续字节 | §2.4.1 S13-5′.arrow 的「散文式的判定口径」（L735）；§9.4 S23③（L2148） | **S23③** | S13-5′ 必须含两个**连续**子串 `**0.286** 抬到 **0.977**` 与 `**0.747** 抬到 **0.970**`（后者在后），**不**要求跨行的「从 … 抬到 …」；实现者逐字复制 §2.4.1 即可满足 |
| **ITEM-3** | §0.2 的「唯一改动是第 15 行」为假 | §0.2 表前插注（L46） | 文档断言（§11.5 第 3 查） | 该注必须同时点名第 **3** 行与第 **15** 行；「唯一改动是第 15 行」只允许作为**被否定的旧说法**出现（§0.2 注 / §11.2 ITEM-3 / §11.4 反向测试），**不得**作为断言句 |
| **ITEM-4** | 附录 B 声称 v4 新增 `.empty-dir-marker` 正向断言（实无） | 附录 B 的 I13-2′ P1 行（L2372） | 文档断言 + **P1 第 2 条** | 该行必须写「v3 已有该断言、v4/v5 逐字保留、未新增」；「v4 补」只允许作为**被否定的旧说法**出现（§11.2 ITEM-4 / §11.4），**不得**出现在附录 B 的 P1 行；断言本体在 §2.3.2 P1 第 2 条（`len([p for p in os.listdir(...) if p != ".empty-dir-marker"]) == 0`） |
| **ITEM-5** | §11 完备性为假（§3 开头说明段被删未列） | §3 开头恢复两行（L1055）；§11.2 的 ITEM-5 行（L2882） | 文档断言 + `diff` 完备性自检（§11.5） | 恢复 v3 行 888–889 的两行说明；`diff` v4→v5 在该处必须只出现一次「新增两行」且被 §11 登记 |
| **ITEM-6** | C-1「本轮 HEAD `be77a1e7`」不可复现 | 附录 C-1 的 HEAD 行（L2424）；文末交付声明（L2981）；§11.3 G-12 行（L2923） | 文档断言 | HEAD 行必须标注「非判据、写稿时观测值」，不得再声称「本轮 HEAD」；复算只依赖 `rev12/` 的字节 |
| **ITEM-7** | `aggregate.py:72` 被称作 docstring | §3.2 C 表（L1202）；§3.5（L1361）；§6.1（L1699）；§8.1/§8.2（L1983）；§9.4 反向测试注（L2168）；§11.2 ITEM-7（L2884） | **S21⑥** | 术语必须写成「模块级 dict 字面量的**值字符串**」；S21⑥ 仍只断言 `aggregate.py` 全文不含 `4 x 60 = 240` |
| **ITEM-8** | 对 v3 报告「19 vs 18」的归因错误 | §3.2 复算差异注（L1150）；附录 C-6 的同一注（L2664） | 文档断言 | 必须写「v3 报告 §2 的枚举逐项相加本来就是 **18**（2+12+4）；`19` 是该报告标题里的算术笔误」，不得再写「各多记 1」 |
| **RELAXATION** | R-7…R-12 删除使验证面被削弱且未声明 | §9.3（表头 L2087；恢复的六行 L2095–L2100）；§11.3 RELAX-1 的六条逐条声明（L2889 起）；§11.6 无放宽自证（L2964） | **R-7…R-12** 全部恢复 | 与 BLOCKER-2 同一复算：六条逐字存在，且 §11.3 对每一条给「恢复 / 归位」的显式声明 |

---
### 0.8 v5 → v6 闭合表（verify5 的 2 PARTIAL + 7 新发现 → v6 落点 → 机检 → 反向测试）

> 本表是 **v6 步骤**的验收索引（**历史**；v7 只更正 N-3 的计数、N-4 的指针位置与 N-6 的反向测试——
> verify6-ITEM-01/04/10，不改变任何结论）。`v6 落点` 的行号是 **v6 文件**的行号（v7 的行号见 §0.9 与 §11.8.1；
> F-2 给出锚点 → v7 行号的机检表）；机检编号**只用既有
> S21–S25**，不新增 S26+；`T-*` 指 `check.py --self-test` 用例。逐条的四件套（v5 锚点 / 旧→新 / 机检 / 反向测试）见 **§11.7.1**。

| 项 | 性质 | v6 落点（章节 + v6 行号） | 机检方式 | 改回 v5 行为时的反向测试 |
|---|---|---|---|---|
| **ITEM-1** | PARTIAL：§3.5 残留「§2.4.5 的降级**只允许 m=60**」 | §3.5（L1377） | `grep -n '§2\.4\.5 的降级$'` **全文零命中**（v5 的缺陷形态是「§2.4.5 的降级」位于行尾、下一行以「**只允许 m=60**」开头）；§3.5 的处置段必须含「已整体撤回」；§2.4.5 的「触发即本设计作废」是全文唯一降级表述 | 改回「只允许 m=60」⇒ 与 §2.4.5、S21①/⑦ 的 `==480` 互斥 ⇒ 文档断言红 |
| **ITEM-3** | PARTIAL：§0.2 称「只动过两行」，实为三行（3 / 5 / 15） | §0.2 表前插注（L60） | 插注必须同时点名第 **3**、**5**、**15** 行，并说明第 5 行是 v5 自己改的；`grep -c '第 \*\*5\*\* 行'` ≥ 1 | 改回「两行」⇒ 与 v3→v5 实测三行矛盾 ⇒ §11.5 三查红 |
| **N-1** | §11.5 的「74 hunks / +491 / −267」不可复现 | §11.5 第 4 条（L3065） | §11.5 第 4 条内 `74 hunks` 零命中；按文内命令复算得 **73 / +546 / −287**（`diff -u`）与 **552 / 294**（numstat），与文中数字逐字相同 | 改回 74/491/267 ⇒ 复算不符 ⇒ N-1 红 |
| **N-2** | 7/73 hunk 未登记（hunk 2/22/37/53/71/72/73） | §11.0（L2942）、§11.5.1（L3081） | §11.5.1 的表必须逐行含这 7 个 hunk 索引；§11.7 的 19 条覆盖全部新增行 ⇒ **未覆盖 hunk = 0** | 删除任一行 ⇒ 未覆盖 hunk > 0 ⇒ 按 §11.5 的规则 `DESIGN_VERDICT = FAIL` |
| **N-3** | §11.1 称「63 位值全文零出现」为假 | §11.1 BLK-1 的「为什么是 BLOCKER 级」格（v6 L2957；v7 L3049） | 该格内 `零出现` 零命中且含「只作为唯一错值片段出现在 (a) 与本格的机检命令中（2 行）」；`grep -cF '<63 位完整值>'` == **2**（§11.1(a) 格 + 该格；执行时把占位符替换为整串）；`grep -cF '5058940bc79'` == **6**（§0.3 更正块、本行、§11.1(a)、§11.1(d)、§11.1 的「为什么」格、§11.7 的 V6-5 行） | 任一处改回 1 或 3、另一处不改 ⇒ 两处互斥 ⇒ 文档断言红 |
| **N-4** | `per_file_token_multiset` 钉 `check.py {60:14}`，而 `G2.3b` 必然新增一个 `60` | §2.4.3 的 `literal_consumers` 指针对象（v6 L844–L865：`dedup_key` / `hits: 37` / `per_file_token_multiset`；v6 曾误标为 L1248，那是 §3.2 的「M 类 = 1 站点」段——verify6-ITEM-10）、§3.2 的计数与推导表、S21②、附录 C-6 | `sites==30`、`hits==37`、`check.py {60:15, 240:5}`、`check.py` 16 站点 / 20 命中；`G2.3b` 必须追加在 `check.py:1636` 同一行 | 正确实现（+1 命中）⇒ 绿；漏写 `frozen == 60`（仍 14）⇒ 红；另起一行（31 站点）⇒ 红；写成 `240`（`240:6`）⇒ 红 |
| **N-5** | 「独立 `STRING`」与「`STRING`」定义不一致 | §3.2（L1169）、S21②、附录 C-6、§2.4.3 的 `rule` | §2.4.3 / §3.2 / S21② / 附录 C-6 四个落点**各含 1 次**逐字相同的定义句；「独立 STRING」（其中的 STRING 带反引号）在这四个落点内零命中（只允许作为被否定的旧说法出现在 §0.8 / §11.7） | 任一处改回「独立 `STRING`」⇒ 不再逐字相同 ⇒ N-5 红 |
| **N-6** | §0.7 的 `L2099` 指向 R-11 而非表首（同值 2 处） | §0.7（L199）+ 附录 F-2（L2867） | §0.7 表体内 `L2099` 零命中（改为 L2110 / L2127 / L2087）；F-2 的每行按「行号 + sha12」双查 | 改回 L2099 ⇒ §0.7 的锚点集合变成 49 个且含 2099 ⇒ F-2 的**集合相等断言**（F-2 检查 ④：48 个、与 §0.7 逐项相等）红 |
| **N-7** | `GATE0_B1_PAUSE_FMT` 在 rev12 不存在，但未登记为新增常量 | §6.1（L1735）、§8.2 第 8 行、§6.4 注 | §6.1 的 `check.py` 行必须含「**新增** `GATE0_B1_PAUSE_FMT` 常量」+ 值 + 消费者 + 缺失语义；§8.2 第 8 行同 | 删登记 ⇒ 按清单实现后 S21④ 因常量缺失而红 ⇒ 静态复算红 |

> **v6 不新增任何 `NP-*`**（`NP_IDS` 仍 8 个、`NP-FRAME` 仍不批准）、**不新增 `S26+`**、不改任何阈值 / 样本量 /
> 统计口径 / 判决标签 / `legs_order` / 门映射顺序；三项不变式（A1 前 424,455 B、A2 第 2422–2461 行、零新增 `NP-*`）不变。

### 0.9 v6 → v7 闭合表（verify6 的 12 条 ITEM → v7 落点 → 机检 → 反向测试）

> 本表是 **v7 的验收索引**。`v7 行号` 由 §11.8.0 的**索引脚本**在 v7 落盘后现算（脚本按「唯一片段」定位，且**排除两个引用块**
> ——脚本自身所在的 `V7-IDX` 块与 §11.8.4 的前缀列 `V7-HUNKS` 块——因此不会自指）；核验者重跑同一脚本即可复核。
> 机检编号**只用既有 S21–S25**，不新增 S26+；`T-*` 指 `check.py --self-test` 用例。逐条的四件套（v6 锚点 / 旧 → 新 /
> 机检 / 反向测试）见 **§11.8.1**。全部机检命令都**已在 v7 文件本身上执行**，真实输出见 §11.8.0、§11.8.4 与 §11.9。
> 本表**刻意不复写**被判为「应为零命中」的字符串（否则会自我证伪，v6 就栽在这里）；零命中断言一律写在本表的机检列里并**限定范围**。

| # | 缺陷（verify6 原文要点） | v7 落点（v7 行号） | 机检（在 v7 上实测） | 反向测试 |
|---|---|---|---|---|
| **ITEM-01** | N-3 两处计数为假（应为 2 行 / 6 行；v6 写 1 / 3）；§0.3 与 §0.7 的「四处」同假 | §0.3 更正块 L147；§0.7 的 BLOCKER-1 行 L241；§0.8 的 N-3 行 L268；§11.1 的「为什么」格 L3049；§11.7 的 V6-5 行 L3231 | `grep -cF` 完整值 == **2**、片段 == **6**（命令与 6 个位置在 §0.8 的 N-3 行与 §11.8.1 的 V7-1）；§0.3 的正确值前缀计数 == **9** | 任一处仍写 1 或 3、另一处不改 ⇒ 两处互斥 ⇒ 断言红 |
| **ITEM-02** | §11.7.0 的三套互斥读数（第二、三套均为假） | §11.7.0 的读数段 L3218 | 全文只剩一套：`diff -u` 34 / +264 / −76、`--numstat` 264 / 76、difflib 54 非 equal（48/6/0）、inserted 264 / deleted 76（v7 实测：用本节给出的三条命令复算；§11.9 是 v5→v7n 的集合统计，不产出本节数字）；本节不再出现第二、三套的任何一组数字 | 写回任一套假读数 ⇒ 与复算不符 ⇒ 红 |
| **ITEM-03** | §8.2 第 3 行仍写旧命中数（应为 37；v6 写 36） | §8.2 第 3 行 L2110 | 该行含 `30 站点 / 37 命中`；全文旧值（36 + 「命中」）零命中 | 改回旧值 ⇒ 与 S21②/§3.2/§6.1 的 37 互斥 ⇒ 红 |
| **ITEM-04** | F-2 只有 45 行（§0.7 实有 48 个唯一锚点）、缺 L2087/L2100/L2964；v6 的反向测试不成立 | §0.7 的说明 L235；F-2 表头 L2950；§0.8 的 N-6 行 L271；§11.7 的 V6-8 行 L3234 | F-2 有 **48 行**；`set(F-2 的锚点列) == set(§0.7 表体的唯一锚点)` 且都 == 48（已执行）；三行在表内 | 删任一行 ⇒ 集合相等红；把 §0.7 改回 2099 ⇒ 49 个且含 2099 ⇒ 红 |
| **ITEM-05** | F-2 的自检命令含行尾 LF，与表中 sha12 口径不同 | F-2 的自检说明 L2954 | 表头写明「不含行尾 LF」；命令为 `awk 'NR==<n>{printf "%s",$0}'`；按其复算 **48/48** 一致（已执行） | 改回含 LF 的命令 ⇒ 48/48 全不符 ⇒ 红 |
| **ITEM-06** | §7.0「设计身份」与 C-9 仍指 v5（会写出「文件名 v5 + 哈希 v6」的自相矛盾冻结记录） | §7.0 的「设计身份」段 L2048；附录 C-9 L2822 | 两处都指向 `rev13-criteria-amendments-design-v7.md`，字段名为 v7 的三项；这两处不含 v5 文件名与 v5 的字段名 | 改回 v5 ⇒「文件名 v5 + 哈希 v7」自相矛盾 ⇒ 红 |
| **ITEM-07** | V6-7 的「§0.1–§10 零命中」为假（§3.2 的 C 表另有一处同一术语的旧写法） | §3.2 的 C 表 L1312；§11.7 的 V6-7 行 L3233 | §0.1–§10 内该术语（带反引号）恰好 **1 行**，即 §0.8 的 N-5 行（N-5 明文允许的「被否定的旧说法」）；其余零命中（已执行） | 把 C 表改回旧写法 ⇒ 命中 2 行且第二行不在允许清单 ⇒ 红 |
| **ITEM-08** | V6-1 的「§0.1–§10 正文无该说法」不精确（4 处被否定的旧说法） | §11.7 的 V6-1 行 L3227 | §0.1–§10 内含该说法的每一行都同时含 `撤回`/`曾把`/`残留` 之一（4 行全部满足，已执行）；§0.8 ITEM-1 的 EOL 正则仍零命中 | 新增一条肯定式说法 ⇒ 不含三个否定标记 ⇒ 红 |
| **ITEM-09** | §0.4 引用了 §2.2 的两个不存在的子节号 | §0.4 的 R13-9 行 L171、A13-11 行 L183 | §0.1–§10 内不再出现这两个子节号（`grep -c` == 0）；它们只在 §11.8.1 的登记里作为被纠正值出现 | 改回子节号 ⇒ 悬空引用 ⇒ 红 |
| **ITEM-10** | 三处编号/锚点错配（身份表断言编号、S23④ 的子串清单、指针对象位置与 v5 190 的归属） | §3.9 L1529；§9.4 的 S23 行 L2262；§0.8 的 N-4 行 L269；§11.7 的 V6-6 行 L3232 | §3.9 的断言编号为 S24；S23④ 的子串清单与 §7.0 的 12 项逐项相同（含 `rule_b1.gate_sample_set`）；N-4 写 `v6 L844–L865`；V6-6 把 v5 190 归到 §0.7 | 任一处改回 ⇒ 与 §7.0/S24/§1.1 的实际断言不符 ⇒ 红 |
| **ITEM-11** | §11.7.3 的覆盖判据不可机械执行（v6 的「正负连续块」写法未定义） | §11.7.3 L3252；§11.8.4 的逐 hunk 表 L3496 | §11.7.3 的 **34** 行表与 v5→v6 的 34 个 hunk 逐行对齐（前缀 == 首条 `+` 行前 56 字符，已执行）；§11.8.4 的 **34** 行 == 归一化 v6→v7 的 hunk 数（§11.8.0 的读数同为归一化口径；未归一化 `diff -u v6 v7` 的 hunk 数也是 **34**，差别只在增删行数：归一化 +524/−145、未归一化 +560/−145，均已执行） | 删任一行 ⇒ 行数 ≠ hunk 数 ⇒ 未覆盖 hunk > 0 ⇒ `DESIGN_VERDICT = FAIL`（不放宽） |
| **ITEM-12** | 自称约定未贯彻（9 处仍写 v5）+ C-1 的 HEAD 仍是 v5 轮次的短 sha | 头部四行 L4；§0.3 标题 L112；§2 标题 L520；§6.1 标题 L1794；附录 A 标题 L2408；附录 D 标题 L2848；§9.6 标题 L2304；附录 C-1 的 HEAD L2541 | 自称约定的 **11 条**判据逐条成立（`SUPERSEDES: v6`、三处「不得随 v7 冻结」、`v7 由全新 verifier 核验`、`本版（v7）`、C-9/§7.0 的 v7 文件名）；C-1 的 HEAD == `a029d6a6…`（写稿时观测，**非判据**） | 任一处改回 v5/v6 ⇒ 该处判据红 |

> **v7 不新增任何 `NP-*`**（`NP_IDS` 仍 8 个、`NP-FRAME` 仍不批准）、**不新增 `S26+`**、不改任何阈值 / 样本量 /
> 统计口径 / 判决标签 / `legs_order` / 门映射顺序；三项不变式（A1 前 424,455 B、A2 第 2422–2461 行、零新增 `NP-*`）不变。
> 12 条 ITEM 全部属**非阻断**：verify6 判 `BLOCKERS: 0 / RELAXATIONS_FOUND: none`，因此本轮的闭合**不放宽任何冻结口径**，
> 只让本文件的自述断言与自己一致。

## §1 输入与只读复算

### 1.1 冻结身份（本轮现算；命令见附录 C-1）

| 件 | sha256 | 行 / 字节 |
|---|---|---|
| `rev12/criteria.json` | `f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff` | 7,357 / 432,839 |
| ↳ 前缀 `[0,424455)` | `cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e` | 7,263 LF / 424,455 |
| ↳ 40 条阈值行 2422–2461（含尾 LF） | `9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff` | 40 / **1,246** |
| `rev12/thresholds.json` = `checks/thresholds.json` | `bf17e9a532b780fc58fd63fb8596c5b2e47cf7b7730bd827dc29c5856df7655e` | 726 / 26,162 |
| `checks/check.py` | `ed2c1aeb1cb3b0f21ec038a6ac121839f4c9d9cc3cd46aec8ba626e7c609c8fa` | 9,021 / 470,060 |
| `checks/second_impl.py` | `591ff6443cf2fb839ba377efd410f3f6fd03da8d418558840410ec7c5d74e76f` | 482 / 17,846 |
| `checks/check-pins.json` | `b0e571323dd1f31d0fe0cb0cbee7142a97f783cf56153ebe46de83c640e45ccb` | 555 / 18,387 |
| `legs/plan.txt` | `d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1` | 86 / 3,663 |
| `legs/LEDGER.jsonl` | `d283172f017815647b4948e55d46bcd79deeb300322b5a9fc576d9da0f43e0b2` | 84 / 31,436 |
| `MANIFEST.sha256` | `4ef252559b326fce6474b9901dcfaac8a9976d786b72786a8872fe5c9da72dc8` | 81 行文件 / **73 数据行**（8 注释） |
| **`rev12/freeze.txt`** | **`a21a250b0ca0474f254d50e0df112911c15d3d1354b9a5649d5442d0ac2cf8c0`** | **140 / 11,706** |
| **`rev12/freeze.json`** | **`f70b59f4e2a2a48f5c752a43a93e74a34fe9b6f5ab681245cb91c31a5ea33e4e`** | **251 / 11,454** |
| `scripts/selfcheck.py` | `a9dc221566c0f937a5f8c2bf33fd09a10d6752c30043a1f74da0d37531de3515` | 569 / 27,291 |
| `legs/scripts/gate0_b1.py`（**Gate 0-B1 producer**） | `5cc1d3c7d230a48bf1bf5c7be7bd6aedb9452cbc6ac591cdb7cb1dc824980c1b` | 130 / 6,484 |
| `legs/scripts/legrun.py`（producer） | `71e843910f0c86a5c51b7b7247a8603b89b6b1b097724f9341c9e90e3f555015` | — |
| `legs/scripts/check_invariants.py`（producer） | `c5e9a4bba3c7aa2d1051286838fd0d13d9d8e043bae0794b33bec8bc53566036` | — |
| `legs/scripts/aggregate.py`（producer） | `4b80f37b10f2bf89f6c635743a53c1b01e9b330851cf722f606ae7b161195c5b` | — |
| `legs/scripts/leglib.py`（共享） | `36a8d679004ec1192c2439b07c88813a44e3025e7245ca511405dc155619532f` | — |
| `round-r84-rev12-verdict.md`（纪元判决，只读） | `ca69159251b0221ebec51294d685e8b7b2aedd61699fea841d238be0e70108b5` | 250 / 19,219 |
| `freeze_commit` / `frozen_at_utc` / `freeze_tag_object` | `068b66e20100697aa5250fac876071bed7241121` / `2026-11-09T16:57:00Z` / `absent` | — |

**三份裁决、各项设计与各份核验报告的身份（A13-9 要求逐项给 sha；本轮现算）**

| 件 | sha256 | 行 / 字节 |
|---|---|---|
| `round-r84-rev13-ruling.md`（R13-1…R13-6） | `2eff0acf4f5f73e189470231cb4b416116a5fd06d830b7b952e093254fa4b3fb` | **69 个换行 / 5,167 B**（文件**以 LF 结尾**，故 `wc -l` 也报 **69**；`b.count(b"\n")` = `len(b.splitlines())` = 69） |
| `round-r84-rev13-ruling-d1-d5.md`（R13-7…R13-10） | `4726b63d4e5fd6970b8a53347382567973f9fb119f7aab6735abc8b5c66dc511` | 52 / 4,561 |
| `round-r84-rev13-ruling-v2verify.md`（A13-1…A13-17） | `194ac35947e0ad71de9277bce3550b2f5ab228204c35dd4a888c3ab2af561dde` | 169 / 15,445 |
| 设计 v1 | `8dfeac6cf382e65615ecb606afee24f0ef7c1ae8b6e30cb5fcc4b4615cc307f4` | 1,694 / 116,073 |
| 设计 v2 | `84941532c6942e1b63c1aeb2af0980adcc7d5bc0ad63c49e787cde545cbd651d` | 1,805 / 142,964 |
| 设计 v3 | `623b228976930cd94d23353a6600a8947c59fd95a142f42e0eaa8d405373c741` | 2,355 / 182,115 |
| 设计 v4 | `e71a4de1d8ef081b18f080179813fb6a11d85cc5153011f592aeb1e0fa14d6f6` | 2,744 / 233,143 |
| 设计 v5 | `b5148bdde11a34700a358fdf7201935b44f7a099bb4fdfed5a7cfa3c89870cb1` | 3,002 / 256,941 |
| 设计 v6 | `a472c4c31be4baf4c8d1cb80489dad92b41b89ef7444de5f7d60d800b8f7bdb7` | 3,190 / 282,543 |
| 设计 v7 | `03b5913092de6aecc94f0c5d98f61a9ceecb6d222632f31b44cae89016ba9541` | 3,605 / 331,541 |
| 设计 v8 | `989013e1c0c6e162b6e0c821afb58c3dbaf903c9194ba3e2eb40e3fba069fe41` | 3,850 / 352,593 |
| 设计 v9 | `bbfc28d396c7e3bc603bbc89383e48e26b3034ef269d423f8e6634ef37781c8b` | 4,227 / 387,415 |
| 设计 v11（**本文件的基座 / 被取代设计**） | `036dcf891c11e8cf7327c15112951335e706ec40318d5562c0e3eacffa080ced` | 5,116 / 468,604 |
| 设计 v10 | `0b0a2bf8f8098d79c6b1ae5596e7fbe4c585fbde0e92c7a4d13a459d50a7eb59` | 4,643 / 426,014 |
| v1 核验报告 | `ed094c61d24ef4c37234cd5906ded28e8e665f504c6446d2c4c01b98e048d257` | 614 / 53,235 |
| v2 核验报告（`/private/tmp/r84-rev13-design-verify2/report.md`，**工作树外**） | `b7d942f70b724db184f39c53e71bbd0e37c4901c0d19f0d7cf8e72ed688d2a60` | 701 / 53,546 |
| v3 核验报告（`rev13-design/rev13-design-verify-report-v3-20261106.md`） | `6b11df1ce464ddc6efd4d3e2fe99d66ef9d902d7dbdfa647844ded0bcd3f8088` | 566 / 42,459 |
| v4 核验报告（`rev13-design/rev13-design-verify-report-v4-20261106.md`） | `2b3c5c071e42c010622f297e5325996466d4e25e04842914e20cc276ca911183` | 703 / 48,596 |
| v5 核验报告（`/private/tmp/r84-rev13-design-verify5/report.md`，**工作树外**） | `4276ad11e45a631c38cbdf2345805cbd5fb84bef16def97f0f48419644befe2d` | 1,048 / 60,139（`VERDICT: PASS / BLOCKERS: 0 / ITEMS: 9`）|
| v6 核验报告（`/private/tmp/r84-rev13-design-verify6/report.md`，**工作树外**） | `fc4edb75988b77e90dc9d808281cf694dd13c7ade3f2824c875b005df347c22e` | 1,069 / 65,867（`VERDICT: PASS / BLOCKERS: 0 / ITEMS: 12`）|
| v7 核验报告（`/private/tmp/r84-rev13-design-verify7/report.md`，**工作树外**） | `0337f3e99f87e1c4f87bba4d7df0535474bda7f9161b22880d92aff19bbd4fd0` | 650 / 43,791（`VERDICT: FAIL / BLOCKERS: 1 / ITEMS: 9`）|
| v8 核验报告（`/private/tmp/r84-rev13-design-verify8/report.md`，**工作树外**；正文 871 行 / 57,018 B / `10bad195…c61c`） | `ff1f16c7822417acd260659ebf6cbbe952a0e9acf511acd17f9154166e1dc4cc` | 893 / 58,113（`VERDICT: PASS / BLOCKERS: 0 / ITEMS: 6`）|
| v9 核验报告（`/private/tmp/r84-rev13-design-verify9/report.md`，**工作树外**） | `e188c853e11a5a9eaf29deefbc762da9e6010badfa93b9faffd4042bf8edc443` | 413 / 28,668（`VERDICT: PASS / BLOCKERS: 0 / ITEMS: 4`）|
| v10 核验报告（`/private/tmp/r84-rev13-design-verify10/report.md`，**工作树外**） | `20b8cc9d72e1bd8fa129cecebac1e81974169fb4e6ac0fdb731a0fbd50dfd20d` | 402 / 28,486（`VERDICT: PASS / BLOCKERS: 0 / ITEMS: 7`）|
| v11 核验报告（`/private/tmp/r84-rev13-design-verify11/report.md`，**工作树外**） | `248dbfe259cef2bb25a717d50e953360fd4ca5b5eff3c6d2a9b06ef95fcc1eb4` | 960 / 43,263（`VERDICT: FAIL / BLOCKERS: 1 / ITEMS: 3`）|

> **A13-9 更正（相对 v2）**：v2 §1.1 写「见 §0.4 的逐字引用（69 行） 70 / 5,657」。
> 本轮复算 `round-r84-rev13-ruling.md` = **5,167 B**、`b.count(b"\n")` = **69**、`b.endswith(b"\n")` = **True**；
> `5,657`（字节）与 `70`（换行/`wc -l`）都不成立。v3 曾把 `70` 解释为「末行无换行时的 `wc -l`」——
> 该解释与事实相反（文件以 LF 结尾，`wc -l` 就是 69），v4 已删除该解释（核验报告 ITEM-1）。
> v5 的身份行一律写「69 换行 / 5,167 B / sha256」；`70` 与 `5,657` **只在本段作为「被纠正的旧值」出现**，
> 不得出现在任何身份行、判据条款或机检字符串里（S24 的身份表一致性断言会比对 `lines`）。

**两处计数更正（不影响任何哈希，v2 已给出，v3 复核成立）**

1. **A2 是 1,246 B，不是 1,240 B**：`sha256("\n".join(lines[2421:2461])+"\n")` = `9411e6e1…` 且 `len == 1246`；
   不带尾 LF 得 `6d295a83…`（1,245 B）。rev13 只 pin sha256 与 `bytes=1246`。
2. `MANIFEST.sha256` 是 **81 行文件 / 73 数据行**（8 行 `#` 注释）。凡写「73 行」都指数据行。

### 1.2 rev12 判决（只读引用，不重判）

```text
concurrency_x1=PASS  non_inferiority_h1=PASS  non_inferiority_latency=FAIL
retention=PASS       soak=FAIL               write_w1=PASS
VERDICT: FAIL   MERGE_ALLOWED: false   CAMPAIGN_EVIDENCE: VALID   EPOCH_DECISION: close-with-FAIL
FIX_REQUIRES_REFREEZE: yes（G5.7 producer；G6.17 checker）
```

四项 FAIL = 2 个真实性能门（`non_inferiority_latency`=B1、`soak`）+ 2 个仪器门（G5.7、G6.17）。
本设计与该结论无关，也不依赖它。`rev12-run/campaign/checker.json` 的 `gates` 逐门标签与上表一致（本轮读取）。

### 1.3 本轮新增的独立复算（全部只读；命令与输出见附录 C）

**(a) `payload_probe` 的实际形状与「probe × raw」锚（B-5 的事实基础；A13-8 要求分单位）**

84 条腿全部带 `payload_probe`，每腿 3 个采样，`comparisons` 全为 3。逐 (scenario, protocol) 汇总：

| key | 腿数 | probe `mask.excluded` | `consistent` | probe 采样里 `masked_sha256` 的**每腿**去重个数 | **按 key 计**（= Σ 腿） | 与 `raw.jsonl.response_masked_sha256` 是否相交 |
|---|---:|---|---|---:|---:|---|
| B1.batch-20\|json-pipeline | 16 | 3 键 | true | 1 | 16 | **是** |
| F1.select-1\|json-pipeline | 12 | 3 键 | true | 1 | 12 | **是** |
| F1.select-1\|protobuf-pipeline | 12 | **`[]`** | **false** | **3** | **36** | **否** |
| H1.content-20mb\|json-cursor | 8 | 3 键 | true | 1 | 8 | **是** |
| L1.list-20\|json-pipeline | 8 | 3 键 | true | 1 | 8 | **是** |
| W1.insert\|json-pipeline | 8 | 3 键 | true | 1 | 8 | **否** |
| X1L.ladder\|json-pipeline | 4 | 3 键 | true | 1 | 4 | **是** |
| X1S.c8-sustained\|json-pipeline | 16 | 3 键 | true | 1 | 16 | 无 timed raw 行（probe 的 sha **等于** F1-json 的 raw 参考值） |

> **单位脚注（A13-8 的更正）**：「每腿去重个数」是**单腿内** 3 个采样里 `masked_sha256` 的不同值个数；
> 「按 key 计」是把该 key 的全部腿的每腿值**相加**（不是并集去重）。F1pb 每腿 3（因为 `mask.excluded=[]`，
> 掩码没盖住任何字段，3 个采样的 body 因 `query_duration_ms` 漂移而不同）、**12 腿键级 36**；
> 其余 key 每腿 1。全部 key 的键级合计 = **108**。**不得**把每腿值填进 key 级列（v2 的缺陷）。

⇒ **12 条 protobuf 腿 + 8 条 W1 腿 = 20/84 腿**的 probe 掩码字节与 harness 的掩码字节不同。
W1 的根因是 producer 的正则 `MASK_ROWID = rb'"last_insert_rowid":[-0-9]+'`（`legrun.py:101`）
不匹配平台实际发射的**带引号**数字（`hrana.py:999-1001` 有明确说明），所以 8 条 W1 腿的
`consistent=true` 只是「rowid 恰好恒为 1」的巧合。这正是「无跨产物锚 ⇒ 缺陷可长期存活」的实证。

**(b) 每 key 的 `raw.jsonl` 唯一参考值（跨全部 timed 行；v3 复核逐项一致）**

| key | `response_masked_bytes` | `response_mask_span_count` | `response_mask_span_keys`（多重集） | `response_execute_entries` / `request_entries` |
|---|---:|---:|---|---|
| B1.batch-20\|json-pipeline | 4,789 | 20 | 20 × `query_duration_ms` | 20 / 21 |
| F1.select-1\|json-pipeline | 305 | 1 | 1 × `query_duration_ms` | 1 / 2 |
| F1.select-1\|protobuf-pipeline | 40 | 1 | 1 × `field-8-fixed64` | 1 / 2 |
| H1.content-20mb\|json-cursor | 20,608,501 | 1 | 1 × `baton`（**0 个 duration**） | — / —（`response_step_count=1`、`rows=8625`） |
| L1.list-20\|json-pipeline | 15,620 | 1 | 1 × `query_duration_ms` | 1 / 2 |
| W1.insert\|json-pipeline | 242 | 2 | `last_insert_rowid` + `query_duration_ms` | 1 / 2 |
| X1L.ladder\|json-pipeline | 305 | 1 | 1 × `query_duration_ms` | 1 / 2 |
| X1S.c8-sustained\|json-pipeline | —（无 timed raw 行） | — | probe = 单条 `SELECT 1` pipeline，sha 等于 F1-json | — |

每 key 的三元组在**全部 timed 行上单值**（无一例外）⇒ B-5 锚可判定的前提成立。

**(c) probe 的原始字节长度 vs masked 长度**：B1 4,921–5,064 → 4,789；F1-json 309–324 → 305；
H1 20,608,525 → 20,608,501；W1 251–261 → 242。⇒ masked 长度与 raw 长度不同，**8 字节前缀**必然使
`masked_bytes` 与 raw 参考值差 8，**与响应长度是否逐样本恒定无关**。

**(d) E13-4 的真实历史（B-4 的事实基础）**

```text
git log --first-parent --reverse --format=%h -- <rev12 LEDGER 完整相对路径>  → 85 条
其中 1 条非腿提交：04ccf49c  feat(rev12)：落地 r84 rev12 内容包 …
       git cat-file -s 04ccf49c:<path> = 0 字节
其余 84 条全部以 "r84-leg:" 开头（第一条 9f3576a7 的 blob = 361 B）
04ccf49c 是 freeze_commit 068b66e2 的祖先；早于第一条腿
用仓库相对但不完整的路径 rev12/legs/LEDGER.jsonl 复算 ⇒ 0 条（必须判红，见 T-B4f）
```

**(e) PMI 可用的落盘字段（R13-4 约束 1 / R13-8 的事实基础）**

| 产物 | 是否含墙钟时间字段 | 实测 |
|---|---|---|
| `launch.json` | **否** | 键：`authority / backend / completion_journal / dev_sql_timeout_seconds / listen / local_object_pack / sql_max_duration_ms / sql_open_observer / storage_identity / tls / wal_replay_bytes / worker_max_request_bytes / workers / writer_admission` |
| `launcher-stop.json` | **否** | `payload` 键：`deadline_ms`（单调时钟）/ `generation` / `outcome` / `reason` / `stages` / `unresolved_operations` / `version` |
| `launcher-terminal.json` | **否** | `generation / launch_sha256 / platform_sha256 / proof_sha256 / state_sha256 / state_floor_sha256 / version` |
| `launcher-startup-attempt.json` | **是** | `payload.created_at = 2026-11-09T17:59:42.410941+00:00` |
| `audit/events.json` | **是** | 每条 `event.timestamp_ms`；首条 `1794247182604` = `2026-11-09T17:59:42.604Z`（与 `created_at` 差 **0.193 s**）；共 379 条（`query` 368 + `open` 1 + bootstrap 10） |
| `INTERRUPTION-leg53.json` | 手写 | `started_utc=2026-11-09T17:59:00Z`（**比落盘值早 42 s**）、`interrupted_utc=2026-11-10T02:01:00+08:00`；**无 `created_at`、无 `leg_dir_file_count`** |
| `leg-dir-empty-…/` | — | 目录存在且 **0 个文件**（本轮 `ls -la` 复核） |

⇒ R13-4(1) 的「若这两个产物不含可跨克隆复核的时间字段，则 PMI 必须改用其它已落盘字段」**被触发**：
`launch.json` 与 `launcher-stop.json` 都没有墙钟。v4/v5 依此改用 `launcher-startup-attempt.json:created_at`
+ `audit/events.json:timestamp_ms`（两者都落盘、都被内容哈希覆盖、都可跨克隆复核），并**删除**
`interrupted_utc` 的等值断言（无落盘对照物）——见 §2.3 P5′ 与 §7 F-4。

> **注意**：rev12 的 `INTERRUPTION-leg53.json` **不适用** rev13 的 I13-*（纪元判决不重判；它是 prior epoch
> 的证据）。rev13 自己的中断证据必须按 §2.3 的 I13-5′ 打包，且 `created_at`/`PROVENANCE.json` 是**新增必备**。

**(f) soak 的 E1/E2/E3 与腿间离散（A13-12 / A13-13 的数值基础；本轮用冻结估计量自算）**

用 `rev12/legs/x1s-*/raw.jsonl` 与 `x1s-*/soak/summary.json`，按 `check.py` 的冻结实现
（`x1s_windows` 每客户端首/尾 80 条；`x1s_e3` 取 `summary.blocks[*].throughput_qps` 前 3/后 3 块、
跨 4 腿池化）复算：

```text
r1 C: E1=0.9971 E2=1.0085 E3=0.9267    r1 F: E1=1.0942 E2=1.1277 E3=1.0728
r2 C: E1=0.8969 E2=0.9641 E3=0.8557    r2 F: E1=1.0714 E2=1.0983 E3=1.0448
R_round（Σreq/Σwall，冻结口径）: r1 = 1.0820、r2 = 1.1968
⇒ 唯一越界单元 = r2 的 C 臂 E1=0.8969、E3=0.8557（均 < soak_decay_floor=0.90）；F 臂四个估计量全 ≥0.90
⇒ soak 判 FAIL（与 rev12-run/campaign/checker.json 的 gates.soak=FAIL 一致）
```

**(g) 8 条 H1 腿的 cursor span 形状**：160/160 timed 样本 `response_step_count=1`、
`response_mask_span_count=1`、`span_keys=('baton',)`、`rows=8625`。与 `check.py:3425-3432` 的 rev10 修正一致。

**(h) Gate 0-B1 的现状（A13-2 / A13-10 的事实基础）**

```text
rev12/legs/_gate0-b1-run{1,2,3}/run.json 的 pacing:
  {"blocks": 3, "block_samples": 20, "block_pause_seconds": 2.0,
   "timed_seconds": 4.191/4.293/4.272, "pause_observed": [20@2.01, 40@2.007] …}
即每条 2 个停顿。gate0_b1.py:38-41 的 BLOCKS=3 / BLOCK_SAMPLES=20 / SAMPLES=BLOCKS*BLOCK_SAMPLES=60
是唯一来源；run.json.pacing 直接写 BLOCKS（:79）。
```

⇒ 若不改 producer 而只把 checker 的期望改成 `effective_blocks=24`，重采仍得 2 个停顿，
报文为 `2 pauses observed, expected 23` ⇒ Gate 0-B1 FAIL ⇒ **冻结不通过**（这正是 BLK-2）。

### 1.4 需要逐字引用的判据原文（修订锚，均在 A1 前缀内，rev13 不改）

- `performance.sample_size_invariance_rev9.b1_60_floor`：「revision_4.numeric_authority.sample_sizes 的
  『**只允许上调**』继续有效；rev9 的 60 不得下降」⇒ **m 上调由冻结文本本身授权**。
- `performance.b1_pacing.schedule`：`blocks=3 / block_samples=20 / block_pause_seconds=2.0 / warmup_samples=1`；
  `payload_probe`：「置于最后一块之后，且与上一块间隔 2.0 s」；`bucket_math.admissions_per_block=441 < 500`；
  `must_not`：「运行时调整块大小或停顿（该值在冻结前定死）」⇒ **块大小 20 与停顿 2.0 不动**；
  `blocks` 是 `样本数 / block_samples` 的**派生量**。
- `performance.b1_pacing.semantics_unchanged`：「每臂每轮 4 腿 x 60 timed；timed 样本仍是背靠背的 20 连发…」；
  `wall_clock`：「每腿约 1.5 s 计时 + 2 x 2.0 s 停顿 ≈ 5.5 s；16 条 B1 腿合计 +64 s」——**两句在 m=480 下过期**。
- **`performance.gates.non_inferiority_latency.rule_b1.gate_sample_set`**：「该轮该臂 4 条腿的全部计时样本
  （**4 x 60 = 240** 条 raw.jsonl 中 phase=='timed' 的 duration_ms）」；`rule_b1.statistics.tm10`：
  「…去掉两端各 **floor(0.10\*240)=24** 个，取中间 **192** 个的算术平均」；
  `thresholds.json.derived_limits.tm10.note`：「B1: floor(0.10\*240)=24 dropped each end, middle 192 averaged」
  ——**三处都只描述 m=60**，S13-1′.c 显式声明其失效范围（§0.2 第 15 行、§7 F-13）。
- `performance.byte_invariant.gate_rule[1]`：「`payload_probe.byte_identity.consistent` 必须为 true 且
  `comparisons >= 2`；false ⇒ FAIL；null 或 comparisons < 2 ⇒ NOT_PROVEN(NP-BYTE)」。
- `performance.byte_invariant.span_accounting.check`：「`span_count == len(span_keys)`；`span_keys` 只能取闭集；
  **duration 的 span 数必须等于 execute 数（cursor 为 step 数）**」——与 `check.py` rev10 的 cursor 修正冲突
  （**第 5 条判据冲突**，§2.1 与 §7 F-5）。
- `performance.byte_invariant.span_accounting.rule` / `independent_scan`：「`response_mask_span_count` 必须等于
  独立的第二遍结构扫描在同一响应字节里找到的次数」「第二遍扫描不得复用掩码器的中间状态」。
- `performance.statistics_v84.reason_priority`（8 个 id）/ `gate_reason_closure`（4 门）/ `reason_reduction`
  （`min(原因集合, key=priority.index)`）——**rev13 零改动**。
- `performance.rerun_layout`：`budget.max_reruns_per_slot=2` / `max_attempts_per_slot=3`；
  `slot_layout.accepted`：「legs/<leg_id>/ **只保留被接受的尝试**」；`slot_layout.forbidden`：「禁止顶层
  `<leg_id>-rerunN` 目录；顶层腿目录数恒为 84」；`meta_fields`：`rerun_index(0|1|2)`、
  `void_attempts[]: k / raw_sha256 / void_reasons / start_utc / end_utc / commit`；
  `ledger.rows`：「**每槽位恰好一行，共 84 行**」。
  ⇒ **`slot_layout.accepted` 正是 v2 的 P1「包内 `legs/<slot>/` 文件数=0」不可能成立的原因**（BLK-3）。
- `performance.preregistration_v84.rule_8_commit_message`：
  `^r84-leg: … criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40})$`（联合键**不需要改语法**）。
- `performance.void_conditions`（9 条）+ `void_conditions_v84`（V11/V12）= **11 条闭集**，PMI **不在其中**。

---

## §2 判据条款 v7（规范性正文）

> 本章是**可直接落入 `criteria.json` 的 `revision_11`、`checks/*.json`、`check.py` 与 producer** 的正文。
> 每块给出：条款原文 → 实现位置 → 机检 → 负例。冻结时 `revision_11` 顶层键顺序固定为：
> `revision / supersedes_revision / byte_probe_v13 / epoch_key_v13 / premeasurement_interruption_v13 /
> b1_power_v13 / soak_power_v13 / report_caliber_v13 / conflicts / H_decisions_ref / why_not_relaxation`。

### 2.1 `byte_probe_v13`（A.1 G5.7；B13-0…B13-8）

> **B13-0（producer 的 fail-closed 义务）**：`mask_response` 抛 `WireShapeError`（或任何异常）时，
> 该采样必须写成 `{"status": …, "incomplete": true, "error": "Type: msg"}` 并**终止该腿的 probe**；
> 不得被 `except Exception: break` 之后留空 `distinct_masked` 让 `consistent` 读成 `true`。
>
> **B13-1′（单一掩码实现 + 无绑定字节）**：`payload_probe` 的掩码**必须**调用
> `from issue28.hrana import mask_response`（与 harness 同一份实现；`hrana.py` 在 MANIFEST 内，
> selfcheck S8 要求与源仓库逐字节相同 ⇒ **不得改它**）；`MASK_SPEC_ID` **必须**从
> `issue28.runner` 导入（`runner.py:855`，实测**只有**这一处定义）。掩码字节**不得**附加长度前缀或任何
> 绑定字节：`masked_sha256 := sha256(masked_bytes)`，与 `raw.jsonl.response_masked_sha256` 的定义逐字相同。
>
> **B13-2′（每采样七个必备字段 + 一个规范形声明）**：每次采样必须记录
> `status`、`bytes`、`masked_bytes`、`masked_sha256`、`mask_spec_id`、`span_count`、`span_keys` 七项；
> `payload_probe` 顶层记录 `mask_declared`，其**规范形**定义如下（A13-11）：
>
> ```text
> JSON 侧   mask_declared.json      = [{key, value_kind, replacement_bytes}, …]   # 集合语义，忽略顺序
> protobuf  mask_declared.protobuf  = [{field, name, wire_type, replacement_bytes}, …]
> 比较规则  (i) 键名集合相等：{e.key}（protobuf 为 {e.field}）与冻结集合相等；
>           (ii) 对每个键/字段，value_kind 与 replacement_bytes **逐字节相等**（protobuf 另比 wire_type）；
>           (iii) **顺序不参与比较**；
>           (iv) **禁止**把 `mask_declared` 与 criteria 的 `masked_keys`/`masked_fields` 做字符串直比
>                （criteria 是对象数组、probe 现有形态是顺序不同的字符串表 ⇒ v2 的「逐字等于」不可实现）。
> ```
>
> 冻结集合（`criteria.performance.byte_invariant`，逐字节照抄）：
> JSON = `query_duration_ms(number, "0")`、`last_insert_rowid(integer, "0")`、`baton(string, "\"<MASKED>\"")`；
> protobuf = `field 8 query_duration_ms fixed64 "8 x 0x00"`、`field 4 last_insert_rowid varint "同字节长度的 varint 0（值字节全 0x80、末字节 0x00）"`。
> 缺任一字段 / `mask_declared` 缺失或规范形不等 / `incomplete` ⇒ `byte_identity` **不得**为 `true`。
>
> **B13-3′（跨产物锚）**：对每个 key，令 `ref` = `raw.jsonl` 在该 key 的**唯一**参考值
> （`response_masked_sha256` / `response_masked_bytes` / `response_mask_span_count` /
> `response_mask_span_keys` / `mask_spec_id`；G5.7 保证 per-key 唯一）。则**每个**采样必须满足：
> (a) `masked_sha256 == ref.sha`；(b) `masked_bytes == ref.bytes`；
> (c) `span_count == ref.span_count == len(span_keys) == Σ(expected_spans)`；
> (d) `multiset(span_keys) == multiset(ref.span_keys)`；(e) `mask_spec_id == ref.mask_spec_id == criteria.byte_invariant.mask_spec_id`。
> 对**没有 timed raw 行**的 key（`X1S.c8-sustained`），`anchor_key` 由 `probe_spec.json` 指向
> `F1.select-1|json-pipeline`（rev12 实测两者 probe sha **完全相同**）。`anchor_key` 必须**在冻结前**声明。
> 任一 (a)…(e) 不成立 ⇒ **FAIL**（不是 NOT_PROVEN）。
>
> **B13-4′（同一字节上的三方对拍，Gate 0 期）**：`Gate 0-BYTE` 必须对**每个 key** 取一份真实 body，
> 并在**同一份字节**上要求三个独立实现给出相同的 `masked_sha256` 与相同的 span 计数/键多重集：
> `hrana.mask_response`、`checks/check.py` 的 `mask_json_body`/`mask_proto_body`、
> `checks/second_impl.py` 的 `masked_sha256_json`/`masked_sha256_proto`。
> 证据：`gate0/byte/three-way.json`（三份 sha + 计数 + 键集合 + body 的 sha256）与
> `gate0/byte/bodies/<key>.body`（`len ≤ 1 MiB` 的 key 必须存档；H1 例外）。
> H1（约 20 MB）**不存档 body**，改存 `h1-witness.json`：三份 sha、`baton` span 的偏移与长度、
> body 的 sha256、前/后各 4 KiB 的 sha256。三者任一不等 ⇒ **不得冻结**。
>
> **B13-5′（按 (scenario, protocol) 预登记期望 span；八项覆盖全部 84 腿）**：每条腿的
> `payload_probe.samples[*]` 必须满足 `span_count == Σ(expected)` 且
> `multiset(span_keys) == multiset(expand(expected))`；期望值**只能**取自下表：

| # | key | 期望 `span_keys`（多重集） | `span_count` | `request_entries` / `response_execute_entries` | 来源（rev12 实测） |
|---:|---|---|---:|---|---|
| 1 | `B1.batch-20\|json-pipeline` | 20 × `query_duration_ms` | 20 | 21 / 20 | 960 timed 行，单值 |
| 2 | `F1.select-1\|json-pipeline` | 1 × `query_duration_ms` | 1 | 2 / 1 | 1,500 行，`masked_bytes=305` |
| 3 | `F1.select-1\|protobuf-pipeline` | 1 × `field-8-fixed64` | 1 | 2 / 1 | 1,500 行，`masked_bytes=40` |
| 4 | `H1.content-20mb\|json-cursor` | 1 × `baton`（**0 × duration**） | 1 | — / —（`step_count=1`、`rows=8625`） | 160 行，`masked_bytes=20,608,501` |
| 5 | `L1.list-20\|json-pipeline` | 1 × `query_duration_ms` | 1 | 2 / 1 | 1,000 行，`masked_bytes=15,620` |
| 6 | `W1.insert\|json-pipeline` | 1 × `query_duration_ms` + 1 × `last_insert_rowid` | 2 | 2 / 1 | 160 行，`masked_bytes=242` |
| 7 | `X1L.ladder\|json-pipeline` | 1 × `query_duration_ms` | 1 | 2 / 1 | probe 打的是单条 `SELECT 1`（`HARNESS_ALIAS`），sha 与 F1-json 相同 |
| 8 | `X1S.c8-sustained\|json-pipeline` | 1 × `query_duration_ms` | 1 | 2 / 1 | probe 打的是 `SOAK.c8` 的单条 `SELECT 1`；该 key 无 timed raw 行 ⇒ 锚到 #2 |

> **B13-5′.a**：cursor（`json-cursor`）的期望 `duration = 0`。平台不为 cursor 帧发 per-step duration
> （`hrana_http.go:1022`、`hrana_protobuf.go:761` 只对 pipeline execute 发），step 完整性改由
> `response_step_count` + `request_steps` + `rows` 三条断言承担（`check.py:3432-3446`）。
> **该处置是与 `span_accounting.occurrence_rule…cursor` 的显式冲突**，必须在
> `revision_11.conflicts[4]`、`deviations.md`、报告首页三处登记（§7 F-5）。
>
> **B13-5′.b**：probe 的请求形状必须与同 key 的测量请求形状一致；`probe_spec.json` 必须逐 key 记录
> `codec / anchor_key / expected_spans / request_entries / request_bytes`。任何形状变化必须在**冻结前**
> 重算并重新预登记；**运行中不得改期望表**。
>
> **B13-6′（自检必须活着：四类变异）**：(a) 只有 `query_duration_ms` 不同的两个 protobuf body ⇒ 掩码后 sha 相同；
> (b) field 4 的 varint 长度不同 ⇒ 掩码后**长度不同、sha 不同**；(c) 改动任一未掩码字节 ⇒ sha 不同；
> (d) 把掩码替换成 `len(body).to_bytes(8,"big") + body` ⇒ (a) **必须转红**。
>
> **B13-7′（`byte_invariant` 的 scope 增补）**：`byte_invariant.json.scope`（5 键）与 `protobuf.scope`（1 键）
> 是冻结的；`payload_probe` 覆盖 8 个 key。`revision_11.byte_probe_v13.scope_addendum` 必须列出
> `X1L.ladder|json-pipeline` 与 `X1S.c8-sustained|json-pipeline` 并声明它们的锚键。
>
> **B13-8（三态语义不变）**：`gate_rule[1]` 的 `true` / `false⇒FAIL` / `null⇒NP-BYTE` 逐字保留；
> v4/v5 只把「什么算 true」加上 B13-3′ 的五个等式。

**明确不改**：`byte_invariant.json.algorithm` / `masked_keys` / `closed_set` / `forbidden`、
`protobuf.algorithm` / `masked_fields` / `forbidden`、`span_accounting.fields` / `check` / `rule` /
`independent_scan` / `mismatch_effect`、`gate_rule[0..4]` 的**字节**（都在 A1 内）。

**唯一需要显式登记的冲突**：`occurrence_rule.query_duration_ms.cursor`（§2.1 B13-5′.a、§7 F-5）。

### 2.2 `epoch_key_v13`（A.2 G6.17；E13-1…E13-6′）

> **E13-1（纪元键 = 联合键）**：一条 `r84-leg:` / `r84-void:` 提交属于本纪元，当且仅当它**同时**声明
> 本纪元活判据的 `criteria_sha16` **与**本纪元的 `freeze=`（40 位）。只满足其一者不属于本纪元。
>
> **E13-2（contradiction 仍是 conflict，纯收紧）**：声明了本纪元 `freeze=` 但 `criteria_sha16` 不符 ⇒
> `epoch_conflicts` ⇒ **FAIL**（与 rev12 逐字相同）。
>
> **E13-3（被排除者必须被点名）**：`criteria_sha16` 相等但 `freeze=` 不等 ⇒ 进
> `prior_epoch_same_criteria`，在 evidence 行打印并写入 `checker.json.epoch.prior_same_criteria`。
> 名单空/非空都不影响判定。

> **E13-4′（第二独立推导：路径触达交叉核对，按 blob 是否为空过滤）**：令 `rel_ledger` 为本纪元 LEDGER
> 相对仓库根的路径（**必须**由 `os.path.relpath(os.path.realpath(ledger), os.path.realpath(repo_root))` 现算，
> 不得手写）。然后：
> 1. `touched = git log --first-parent --reverse --format=%H -- <rel_ledger>`（按时间序，全部提交）；
> 2. 对每条 `c ∈ touched` 取 `blob = git rev-parse <c>:<rel_ledger>`、`size = git cat-file -s <blob>`；
> 3. `empty = [c | size == 0]`、`material = [c | size > 0]`；
> 4. **断言 `set(material) == set(本纪元 r84-leg: 提交)`**（**集合相等，不是包含**）；
> 5. **断言 `len(empty) <= 1`**，且每个 `c ∈ empty` 必须：是 `freeze_commit` 的祖先、在 `touched` 中早于
>    `material[0]`、且消息**不匹配** `rule_8`；
> 6. 三条都通过 ⇒ PASS，并把 `empty`（`sha8` + `message[:60]`）与 `len(material)` 打印进 evidence 与
>    `checker.json.epoch.path_touch`；
> 7. 任一不通过 ⇒ **FAIL**，打印对称差（前 4 个）与 `empty` 名单。
>
> **为什么这不是「放宽成包含」**：它没有放宽「哪些提交算腿提交」——它把「触达路径」拆成「写入过真实
> LEDGER 行（非空 blob）」与「只创建了空文件」两类，并要求**前者与腿集合严格相等**。两个方向都堵死：
> 某条腿没写 LEDGER ⇒ `material` 少一条；一条非腿提交写了**任何**非空 LEDGER 内容 ⇒ `material` 多一条；
> 只有「0 字节创建」被允许，而它的存在由 `selfcheck.py:262-263`（S9）强制。
>
> **E13-4′.a**：`empty` 用 `git cat-file -s <blob>`（对象大小），不用 `git show | wc -c`；
> **不得**使用文件 mtime 或工作区状态。
>
> **E13-4′.b**：若 `git log -- <rel_ledger>` 返回非零 ⇒ `NP-INSTRUMENT`（不得 PASS）。
> **「0 条命中」不是 `NP-INSTRUMENT` 的适用场景**：路径写错必须红（T-B4f）。
>
> **E13-5′（身份缺失不得退化为旧键）**：`freeze_commit` 取不到 ⇒ **NP-INSTRUMENT**；实现里必须有
> **显式早退**：`if not want_freeze: return NP_INSTRUMENT`（v1 的伪代码 `if crit == want_c and (not want_f or fz == want_f)`
> 在 `want_f` 为空时会静默退化成 rev12 行为）。
>
> **E13-6（三条原断言逐字保留）**：`len(LEDGER lines) == len(本纪元 r84-leg: 提交)`；第 k 个历史 blob
> 等于最终 LEDGER 的前 k 行；第 k 行的 `leg_id` 等于第 k 条提交里的 `leg_id`（`check.py:4696-4718`）。

**新增（实施层）**：`prior_epoch_same_criteria` 与 `path_touch` 必须进 `checker.json` schema 与
`dryrun-expectations.json` 的验收项。

### 2.3 `premeasurement_interruption_v13`（A.3 PMI；**v4/v5 重写 P1 并新增 P1′**）

#### 2.3.1 定义与边界

> **I13-1′（定义）**：「预测量中断」（PMI）指某槽位某次尝试**在任何计时样本被记录之前**被本流程之外的
> 信号终止。PMI **不是** void attempt、**不是** FAIL、**不消耗** `rerun_layout.budget`、**不写**
> `r84-void:`、**不改变** `rerun_index`；允许在**同一 `rerun_index`** 下用 `plan.txt` 的同一端口重跑。
>
> **I13-4′（与 void 的分界）**：有 `raw.jsonl` ⇒ 只能按 11 条 void 闭集判；没有 `raw.jsonl` **且**
> P1–P5′ 成立 ⇒ PMI。二者互斥。
>
> **I13-6′（不得用于淘汰结果）**：任何带 `raw.jsonl` 的尝试永不适用本条；把**有结果**的尝试登记成 PMI
> 属证据伪造 ⇒ **FAIL**。
>
> **I13-6″（禁止性条款，A13-3(5)；必须逐字进 `H-decisions.md`）**：
> 「I13-6′ 只适用于**有 `raw.jsonl` 的尝试**。**不得**把「PMI 之后按 I13-1′ 在同槽位正常重跑并产出终局」
> 读成『证据伪造 ⇒ FAIL』；该序列是**允许路径**（§2.3.3）。」

#### 2.3.2 五项合取（P1 已重写为「中断时刻快照」；新增 P1′ 终局判据）

> **P1（中断尝试的快照，**只判落盘字段**；A13-3(1)）**：
> 1. `interruptions/<slot>/PROVENANCE.json` 存在且字段完整。必备字段（缺一即不完整）：
>    `schema="r84-pmi-provenance-v1"`、`slot`、`plan_ordinal`、`port`、`run_dir_name`、
>    `leg_dir_file_count`（整数）、`leg_dir_files`（数组）、`raw_jsonl_present`（布尔）、
>    `count_method`、`counted_at_utc`。
> 2. **中断时刻**的 `leg_dir_file_count == 0`，且**可重算**：`interruptions/<slot>/leg-dir/` 是中断时
>    那条空腿目录的**整目录副本**，判据是「**除 0 字节 marker 外 0 个文件**」
>    `len([p for p in os.listdir(...) if p != ".empty-dir-marker"]) == 0` 必须恒成立。
>    > 空目录无法进 MANIFEST；v4 规定：`interruptions/<slot>/leg-dir/` 允许包含**唯一**一个
>    > `.empty-dir-marker` 文件（0 字节，内容为空），`leg_dir_file_count` 必须等于「除 marker 外的文件数」= 0；
>    > marker 的存在与 0 字节由 MANIFEST 固定。除 marker 外出现任何文件 ⇒ 视为 `leg_dir_file_count != 0`。
> 3. 该中断尝试**不存在** `raw.jsonl`：`raw_jsonl_present == false`，且 `interruptions/<slot>/**` 下
>    **任何**名为 `raw.jsonl` 的文件都不存在。
> 4. `INTERRUPTION.json.created_at` 与 `interruptions/<slot>/evidence/audit-events.jsonl` 的**首条**
>    `payload.event.timestamp_ms` **相差 ≤ 5 s**（两个独立落盘源互证）。

> **P2（无测量动作）**：`interruptions/<slot>/evidence/audit-events.jsonl` **必须存在**、可解析，
> 其 `payload.event.action` 落在测量动作闭集 `{statement, cursor_start, cursor_fetch}` 的记录数为 **0**。
> 文件缺失/不可解析/链不完整 ⇒ **不是 PMI**（fail-closed：删证据不能换来 PMI）。
> `query` / `open` / `close` 与 bootstrap `/v1/*` 不计入（rev12 实测正常腿 `query` 恒 444、中断腿 368）。
>
> **P3（干净停止，落盘字段）**：`launcher-stop.json` 的 `outcome=="clean"`、`reason=="terminal_proof_written"`、
> `unresolved_operations==false`、四个 `stages[*].exit_code==0`、顶层带 `mac`；若能取到 `keys/owned-proof.key`
> （32 B 对称）则重算 HMAC 记 `hmac="verified"`，否则记 `hmac="attested"` 并在报告首页降级说明（**密钥绝不入包**）。
>
> **P4（未占槽位）**：终局 `meta.json` 的 `rerun_index == len(void_attempts)`；`legs/<slot>/void/` 下无该
> 尝试的 attempt 目录；first-parent 链上无与该 slot 关联的 `r84-void:` 提交。
>
> **P5′（声明 + 落盘时间；**删除 mtime**）**：`interruptions/<slot>/INTERRUPTION.json` 存在且含
> `not_a_void_attempt=true`、`void_budget_consumed=0`、`slot`、`plan_ordinal`、`port`、`created_at`、
> `time_evidence`（列出下面两个源）。其中 `created_at` 必须**逐字等于**
> `evidence/launcher-startup-attempt.json` 的 `payload.created_at`（ISO-8601 带微秒与偏移，原样字符串），
> 且 `started_utc` = `created_at` 截断到秒的 UTC `…Z` 形式（两者是**同一时刻**的两种写法，断言
> `started_utc == truncate_to_second(created_at)`，不引入第二个时间源）。时间判据只有两条：
> (a) 上述 `created_at` 与首条审计 `timestamp_ms` 相差 ≤ 5 s（P1 第 4 条，同一断言）；
> (b) `interrupted_utc` **不设等值断言**（无落盘墙钟），只要求 `interrupted_utc ≥ started_utc` 且
> `interrupted_utc ≥ 最后一条审计事件的 timestamp_ms`，并在报告首页打印
> `interrupted_utc=<declared>（无落盘墙钟）`。
> **禁止**用任何文件的 mtime 作为判据（R13-4 约束 1）。
>
> **P1′（终局判据；A13-3(3)，**取代 v2 的 P1 三条子句**）**：该 slot 的重跑终局必须满足：
> 1. LEDGER 对该 slot **恰好一行**（`rerun_layout.ledger.rows`：「每槽位恰好一行，共 84 行」），
>    且该行 `rerun_index == meta.json.rerun_index`；
> 2. `meta.json.rerun_index == len(meta.json.void_attempts)`（与 P4 同一条）；
> 3. `void_attempts` **不含 PMI 尝试**：对每个 `void_attempts[*]`，其 `end_utc ≤ INTERRUPTION.created_at`
>    （即中断之后没有任何 void attempt 被登记——把 PMI 改写成 void 会留下「中断之后、重跑之前」的
>    void 记录，正是本条要抓的形态）；**且终局 `meta.json.start_utc ≥ INTERRUPTION.created_at`**（重跑发生在中断之后；该后半句的主体是**终局记录**，`void_attempts[*]` 只受前半句 `end_utc ≤ created_at` 约束——与 §3.3 的第二句同义）。

#### 2.3.3 机器后果（必须写死；A13-3(4)）

| 情形 | 判定 | 后果 | 是否产生 `NP-*` |
|---|---|---|---|
| P1、P2、P3、P5′ 全过 且 P4、P1′ 全过 | **合法 PMI + 同槽位重跑** | 允许路径：不判 FAIL、不记 void、不消耗 rerun 预算、不改变 `rerun_index` | **否**（零新增、零触发） |
| `PROVENANCE.json` 缺失或字段不全 | 中断快照自相矛盾 | 记**既有** `NP-INSTRUMENT`（进 `checker.json.campaign.interruptions` 与报告首页） | 是（既有 id） |
| `leg_dir_file_count != 0` 或可重算的文件数 ≠ 0 | 同上 | 同上 | 是（既有 id） |
| 该中断尝试存在 `raw.jsonl` | 同上（且触发 I13-6′ 的伪造分支） | 同上；若 `raw.jsonl` 非空且被登记为 PMI ⇒ 按 I13-6′ 判 **FAIL** | 是 / FAIL |
| `created_at` 与首条审计相差 > 5 s | 中断快照自相矛盾 | 同上 | 是（既有 id） |
| 每槽位 > 1 次，或每轮 > 5 次 | 超出 R13-4 上限 | 同上 | 是（既有 id） |
| 中断之后登记了 void attempt（P1′ 第 3 条） | 把 PMI 改写成 void | 同上 | 是（既有 id） |

**`NP-INSTRUMENT` 的注入点（必须精确到函数，否则不可实现）**：`check.py` 的 `phase_d(...)` 增加一个
关键字参数 `instrument_reasons=()`，并在 `reporting_ok` 分支之后、`all(...PASS)` 分支**之前**插入
（rev12 的既有分支顺序是 `not_run` → `FAIL` → `PENDING_RERUN` → `NP-REPORTING` → `all(PASS)` → 原因归约；
插入点在最后两条之间 ⇒ 前四条既有分支全部优先）：

```python
if instrument_reasons:
    return "NOT_PROVEN", [reduce_reasons(list(instrument_reasons), priority)]
```

性质（三条都必须被 T-PMI-4 与 V-21 断言）：
1. **不改变任何门的标签**（`gate_results` 不被触碰）；
2. `not_run`/`FAIL`/`PENDING_RERUN`/`NP-REPORTING` 四条既有分支优先 ⇒ **不可能把 FAIL 变成 NP**；
3. 只有在「其余全 PASS」时把 campaign 的 `PASS` 降为 `NOT_PROVEN(NP-INSTRUMENT)` ⇒ `MERGE_ALLOWED=false`。
   与 R13-4(2) 的「超出记 NP-INSTRUMENT、不得 PASS、不得 FAIL」逐字一致。

#### 2.3.4 证据包（I13-5′）

> `interruptions/<slot>/` 必须含：`INTERRUPTION.json`、`PROVENANCE.json`、`leg-dir/`（见 P1 第 2 条的
> marker 规则）、`evidence/{launch.json, launcher-startup-attempt.json, launcher-stop.json,
> launcher-terminal.json, audit-events.jsonl, audit-head.json}`、`evidence/SHA256SUMS`（覆盖上述 6 个）、
> `key-sha256.txt`（`owned-proof.key` 的 sha256 + 「未入包」声明）、`sizes.json`。
> **不得**只写悬空路径；来自 `/tmp` 的中断 run dir 必须整段复制进包（rev12 的 99 MB 目录必须剪裁为
> 上述 6 个文件 + `sizes.json`）。空腿目录副本另加 `.empty-dir-marker`（0 字节）。

#### 2.3.5 四条合成用例（A13-3(6)，可执行构造）

| 用例 | 构造（在 `--self-test` 的临时树里） | 期望 |
|---|---|---|
| **T-PMI-1** 正常 PMI + 同槽位重跑 | `interruptions/<slot>/`（P1/P2/P3/P5′ 全过、`leg_dir_file_count=0`、`leg-dir/` 只有 marker、`created_at` 与首条审计差 0.193 s）+ 终局腿目录 **6 文件**（`leg.txt` / `meta.json` / `metrics.json` / `raw.jsonl` / `summary.json` / `summary.md`，与 `rev12/legs/h1-json-cursor-f-r2-1` 的实测文件数一致）+ `meta.rerun_index=0`、`void_attempts=[]` + LEDGER 一行 `rerun_index=0` | **全过**；`campaign.interruptions=1`；**无任何 `NP-*`；无 FAIL** |
| **T-PMI-2** `leg_dir_file_count != 0` | 同上，但 `PROVENANCE.leg_dir_file_count=1` 且 `leg-dir/` 多一个文件 | `NP-INSTRUMENT`（既有 id）；不 FAIL |
| **T-PMI-3** 删 `PROVENANCE.json` | 同上，删除该文件 | `NP-INSTRUMENT`；不 FAIL |
| **T-PMI-4** 中断快照与终局**并存** | 同 T-PMI-1（这正是 rev12 的真实形态：`h1-json-cursor-f-r2-1` **6 文件** + `rerun_index=0`） | **不得出现任何 FAIL**；`GATE` 标签与无中断时相同；`ATTRIBUTION` 不提 PMI |

### 2.4 `b1_power_v13`（A.4 B1；S13-1′…S13-5′ + F13-1…F13-5 + **新增 D13-1**）

#### 2.4.1 条款原文

> **S13-1′（有效样本量：只上调、只允许 480；冻结字面量与锚零改动）**：B1 每腿计时样本的**有效值**为
> **480**，且**只允许 480**（A13-5 删除了 v2 的「下限 240」与 `{240,480}`）。`legs_order`、每臂每轮 4 腿、
> `block_samples=20`、`block_pause_seconds=2.0`、`warmup_samples=1` 全部不变。**冻结字面量
> （`criteria.json` 第 2422–2461 行的第 30 项 `…: 60`）与 `thresholds.json` 逐字节不变**；有效值只由
> `checks/effective_sizes.json` 声明，且必须同时满足：
> - `frozen_threshold_block.sha256 == 9411e6e1…`（A2）且 `bytes == 1246`；
> - 每个 override 的 `frozen_value` 必须**同时**等于三处冻结来源（criteria 阈值行 /
>   `rule_b1.timed_samples_per_leg` / `thresholds.derived_limits.timed_samples_per_leg[B1.batch-20|json-pipeline].value`）
>   ——三处任一漂移 ⇒ 冻结期 FAIL；
> - `effective_value` 必须是**严格更大的整数**且 `direction == "increase"`；
> - **三条硬断言**：`effective_samples == 480`、`derived_blocks == 24`、`blocks == effective_samples // 20`；
> - `SIZE_KEYS = {"b1_samples_per_leg"}` **只此一个键**。
>
> **S13-1′.a（`blocks` 是派生量，不是可声明量）**：`effective_blocks = effective_samples // block_samples`
> （必须整除），且 `effective_blocks == 24`。冻结一致性 `frozen_blocks × block_samples == frozen_samples`
> （3×20=60）必须**照旧成立**；两组数不得混用：`meta.pacing.blocks` 必须等于 `effective_blocks`，
> `meta.pacing.block_samples` / `block_pause_seconds` 必须等于冻结值。**`blocks` 不得出现在
> `effective_sizes.overrides` 里**。
>
> **S13-1′.b（冻结前缀里两句话的效力）**：`sample_size_invariance_rev9.b1_60_floor` 明写「只允许上调」，
> 因此 m=480 由冻结文本授权；`b1_pacing.semantics_unchanged`（「4 腿 x 60 timed」）与 `wall_clock`
> （「+64 s」）**只描述 rev9 的取值，不是上限**，`revision_11` 必须逐字引用这两句并声明其失效范围，
> `deviations.md` 与报告首页同步（§7 F-3）。
>
> **S13-1′.c（冻结散文里的 240 描述；A13-5 要求逐处说明；措辞已按核验报告 ITEM-4 修正）**：
> `rule_b1.gate_sample_set`（「4 x 60 = 240」）、`rule_b1.statistics.tm10`（「floor(0.10\*240)=24 … 中间 192」）
> 与 `thresholds.derived_limits.tm10.note` 同义句**只描述 m=60 的取值，不是上限**。它们
> **不参与 B1 统计量求值**：B1 统计量的判定式是 `k = floor(trim_fraction × n)` 且 `n` **取实际计时样本数**
> （`check.py:445-452` 现算，m=480 时每臂每轮 n=1,920 ⇒ k=192、中间 1,536），实现不读这三个字面量。
> 但它们**确实参与一个仪器门的判定**：`G3.5`（`check.py:2385-2391`）对 `tm10_definition` 行做**静态锚**，
> 要求该行**仍包含** `floor(0.10*240)=24` 与 `192`；删改这三处散文会让 `G3.5` 转红。
> 因此准确表述是「**不参与统计量求值、但被 G3.5 静态锚定**」，**不得**简写为「不参与判定」。
> 三处字面量**逐字节不改**，其失效范围在 `revision_11`、`H-decisions`、`deviations.md` 三处披露（§7 F-13）。
>
> **S13-2′（运行点是 checker 自算的记录项）**：见 F13-2（producer 零改动）。
>
> **S13-3′（运行点入框判定：记录项，不门控）**：见 F13-3/F13-4。
>
> **S13-4′（阈值、估计量、判定量一律不变）**：`b1_tm10_ceiling=1.1`、`b1_ci_upper=1.2`、
> `b1_p50_ceiling=1.1`、`b1_p50_ci_upper=1.2`、`b1_p75_ceiling=1.1`、`b1_tail_delta_pp=5.0`、
> `b1_tail_alpha=0.05`、`b1_tail_absolute_ms=4.0` 逐字不变；`tm10` 定义（`k=floor(0.10n)`、中间 `n-2k` 均值）
> 不变；cluster bootstrap（腿级重采样、2,000 次、seed 20261108、2.5/97.5、线性插值）不变；
> `p50/p75` 的线性插值公式不变；`why_keep_tm10` 的论证逐字保留。
>
> **S13-5′（功效必须写进判据 + 双向披露）**：`revision_11` 内嵌 §5.2 的表，并写明
> 「点估计判据对**恰好 1.10 倍**的真实回归，检出率恒为 **50%**，与样本量无关；本门在边界的判决是定义上
> 的硬币；能支撑结论的最小效应量见 `power=0.80` 的列。另：m 从 60 到 480 会把零效应下的 PASS 概率从
> **0.286** 抬到 **0.977**（箭头记号 `0.286→0.977`），把 1.20 倍真实回归的检出率从 **0.747** 抬到 **0.970**
> （箭头记号 `0.747→0.970`）——前一项是**合入通道
> 从不可通行变为可通行**（放宽方向），后一项是检出方向的收紧，必须与『收紧』并列披露，不得只报后者。」
>
> **S13-5′.arrow（为什么判决条款里必须出现箭头记号；A13-1 BLOCKER 的闭合）**：D13-1 要求三处
> 「两组概率同时存在且数值一致」，而机器一致性只能靠**同一字面量**比对；若三处各写各的自然语言
> （「从 0.286 抬到 0.977」vs「0.286→0.977」），S23③ 无法在**不放宽**的前提下判定一致。
> 因此本条在自然语言之后**显式给出箭头记号**，使三处共用同一可 `grep` 的字面量；自然语言保留，
> 双向披露的语义不因加记号而改变。**不得**把 S23③ 退化成「四个数字各自出现即可」（那会弱化 A13-1 的
> 「三处一致」）。
>
> **散文式的判定口径（v4 核验报告 ITEM-2；v5 修正）**：S23③ 对自然语言的部分**不要求**跨行的
> 「从 … 抬到 …」长串——本条散文在排版上跨行（「…概率从」与「**0.286** 抬到…」分处两行），
> 按字节**不连续**，把它写成判据会让**正确实现**误红。S23③ 只要求两个**连续子串**
> `**0.286** 抬到 **0.977**` 与 `**0.747** 抬到 **0.970**` 按该顺序出现（两者在本条内各为连续字节），
> 加上同一组的两条**箭头记号**。实现者逐字复制本条即可满足；不得为了「好看」把这两个子串再拆行。
>
> **D13-1（三处双向披露的一致性；A13-1(1)(4)）**：以下三处的两组概率必须**同时存在且数值一致**：
> ① 本条 S13-5′；② 报告首页 P13-6′③ 的**冻结行**（§2.6，逐字常量，`sha256` 见 §6.2）；
> ③ `rev13/H-decisions.md` §8.0 的 R13-7 条目（§7.0）。**缺任一处或数值不一致 ⇒ `CheckerError`**
> （由 S23 在冻结期抛出，fail-closed）；**不产生任何 `NP-*` 原因码**。三处必须共用 §5.1 的模型输入与
> §5.2 的公式；S23 会用这些输入**重算**两组概率并逐位比对（舍入规则：四舍五入到 3 位小数）。

#### 2.4.2 `frame` 的五个条款（F13-1…F13-5）

> **F13-1（`frame` 是记录项，不是判据）**：`frame`（B1 控制臂运行点是否落在预登记带内）**只记录**，
> **不产生任何 `NOT_PROVEN` 原因、不改变任何门的标签、不参与任何门控**。rev13 **不得**新增任何
> `NP-*` 原因码；`statistics_v84.reason_priority`、`gate_reason_closure`、各门 `not_proven_reasons`
> 的**成员集与顺序逐字不变**（8 个 id）。
>
> **F13-2（`frame` 由 checker 自算，不经 producer 声明）**：`check.py` 从**既有产物**计算：
> `frame.journal_syncs_per_leg` = `metrics.json` 的
> `after.platform.state_operation_cost.operation_journal_syncs_total` − `before.…`（同理 appends / coalesced），
> `audit_fsync_per_leg` / `head_checkpoint_attempts_per_leg` 取 `platform.audit.*` 的差；
> `block_profile` 由 `raw.jsonl` 的 `sample_index` 每 20 个样本一块、`slow = duration_ms > 4.0` 直算。
> **producer 不新增任何字段**（先例：rev12 的 16 条 B1 腿实测 appends 恒 128、syncs 见下表）。
>
> **F13-3（带与参考值只做记录与冻结期校验）**：参考值 = rev12 的 8 条 C 臂 B1 腿的
> `journal_syncs_per_leg` = `{48,36,52,44,44,51,53,40}`（min 36 / max 53；`appends` 16/16 恒 128；
> F 臂 = `{45,52,49,56,54,52,50,53}`）；入框带 = `[floor(0.90×36), ceil(1.10×53)] = [32,59]`；
> **只在控制臂（C）上判定**，F 臂只打印。`checks/frame_spec.json` 必须逐字记录这 8 个值与派生式；
> **带比派生区间更窄 ⇒ 冻结期 S22 FAIL**（**不是** G4 项——G4 FAIL 会让 campaign 拿不到标签，
> 属判决后果，违反 R13-1 的「不产生判决后果」）。
>
> **F13-4（`frame=OUT` 的轮次照常判决，且比值必须打印）**：`frame=OUT` **不改变**该轮的判决流程：
> `b1_round_verdict` 照常输出 FAIL/PASS/NOT_PROVEN；报告首页必须打印 `frame=OUT`、出带腿的
> `journal_syncs`、以及该轮 `tm10/p50/p75/tail` 比值与 CI（原样，不得隐藏）。
> **出框不触发重测**：rev13 **不得**因 `frame=OUT` 消耗任何 rerun/void 预算或重测任何槽位。
>
> **F13-5（禁止把 `frame` 读成结论）**：报告与任何下游文档**不得**出现「frame=OUT 所以未测出 /
> 不可判 / 需重测」这类句式（P13-4′ 的禁写句式的扩展）。

#### 2.4.3 有效视图的实现与**消费点全清单**（含 A13-2 要求的 Gate 0-B1 producer）

`checks/effective_sizes.json`（新文件，MANIFEST + check-pins 覆盖）：

```json
{
  "schema": "r84-effective-sizes-v1",
  "epoch": "r84-rev13",
  "frozen_threshold_block": {"lines": "2422-2461", "bytes": 1246,
                             "sha256": "9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff"},
  "overrides": [{
    "name": "b1_samples_per_leg",
    "frozen_value": 60,
    "frozen_anchors": {
      "criteria_threshold_line": {"line": 2451, "text_sha256": "<第 2451 行含 LF 的 sha256，冻结时现算>"},
      "criteria_rule_b1": {"path": "performance.gates.non_inferiority_latency.rule_b1.timed_samples_per_leg", "value": 60},
      "thresholds_derived": {"path": "derived_limits.timed_samples_per_leg[B1.batch-20|json-pipeline].value", "value": 60},
      "thresholds_json_sha256": "bf17e9a532b780fc58fd63fb8596c5b2e47cf7b7730bd827dc29c5856df7655e"},
    "effective_value": 480,
    "direction": "increase",
    "derived_blocks": {"formula": "effective_value // block_samples", "block_samples": 20, "value": 24,
                       "frozen_counterpart": {"path": "performance.b1_pacing.schedule.blocks", "value": 3,
                                              "identity": "3 * 20 == 60"}},
    "assertions": ["effective_value == 480", "derived_blocks.value == 24", "derived_blocks.value == effective_value // 20"],
    "why_not_a_relaxation": "样本量只上调（冻结文本 b1_60_floor 明写『只允许上调』）；阈值/估计量/判定量/腿数/legs_order 全不变",
    "disclosed_side_effect": "零效应 PASS 0.286→0.977（合入通道由不可通行变为可通行），power@1.20 0.747→0.970；见 S13-5′/D13-1"
  }],
  "literal_consumers": {
    "path": "checks/literal_consumers.json",
    "schema": "r84-literal-consumers-v1",
    "dedup_key": "file:line",
    "pinned_on": "post-change tree (rev13 freeze candidate)",
    "sites": 30,
    "hits": 37,
    "baseline": {"sites": 34, "hits": 41, "source": "rev12 tree; §3.2 的 A 表 18/22 + B 表 16/19"},
    "must_disappear": {"sites": 4, "hits": 6,
      "entries": ["legs/scripts/check_invariants.py:30 [60]",
                  "legs/scripts/gate0_b1.py:41 [SAMPLES, BLOCKS, BLOCK_SAMPLES]",
                  "legs/scripts/legrun.py:53 [60]",
                  "legs/scripts/legrun.py:68 [B1_PACING_BLOCKS]"]},
    "per_file_token_multiset": {
      "checks/check.py":                   {"60": 15, "240": 5},
      "legs/scripts/gate0_b1.py":          {"SAMPLES": 2, "BLOCKS": 3, "BLOCK_SAMPLES": 5},
      "legs/scripts/check_invariants.py":  {"EXPECTED_SAMPLES": 2},
      "legs/scripts/legrun.py":            {"SAMPLES": 3},
      "legs/scripts/leglib.py":            {"60": 1},
      "legs/scripts/aggregate_selfcheck.py": {"60": 1}},
    "rule": "S21②：扫描器（tokenize；丢弃 `COMMENT` 与 `STRING`（docstring 与其它字符串常量）；目标 A/B/C）在**改动后的树**上产出的命中按 **(file, line) 去重**（`dedup_key`；token 只作该站点的命中明细，**不参与去重**）。判据四条：(1) `set(scanner_pairs) == set(sites)`，未登记命中 ⇒ FAIL（fail-closed），登记了但扫描不再产出 ⇒ FAIL（陈旧条目）；(2) `len(sites)==30`、`hits==Σtoken 出现次数==37`；(3) `per_file_token_multiset` 与扫描器逐文件逐 token 的计数**完全相等**（这条是行号漂移无关的**内容钉**，防止「把新命中加进清单自我豁免」）；(4) `must_disappear` 的 4 个条目在其所属文件里 token 计数必须为 0（`check_invariants.py` 的 `60`、`gate0_b1.py` 的旧三连赋值、`legrun.py` 的 `60` 与 `B1_PACING_BLOCKS`）。§3.2 的 A/B 表里处置为 **X** 的 4 个站点必须**不在** sites 里出现。(5) **`G2.3b` 的固定写法（verify5-N-4）**：`frozen == 60` 必须作为 `check.py:1636` 该行的 conjunct 追加（**同一物理行**），使 `check.py` 的 `60` 计数 14→15、`sites` 仍为 16；若另起一行 ⇒ `len(sites)==31 ≠ 30` ⇒ FAIL。新增的 `GATE0_B1_PAUSE_FMT` 常量不引入目标 A/B token。",
    "single_source_of_truth": "§3.2 的三张表是该文件的**唯一**规范枚举（A/B 表 = rev12 基线 34 站点 / 41 命中，逐行给 `file:line` + token + 处置；C 表 = 不由扫描器产生的散文要求；另给**改动后**的 30 站点推导表）；`effective_sizes.json` 只**引用**它，不复制条目。"
  }
}
```

**为什么键必须选 `(file, line)` 而不是 `(file, line, token)`（BLOCKER-3 的闭合）**

同一个 `file:line` 上可以有两个不同 token（`gate0_b1.py:41` 有 `SAMPLES`/`BLOCKS`/`BLOCK_SAMPLES` 三个，
`:71` 是同一个 token 出现两次，`:79` 是两个不同 token）。因此：

| 键 | rev12 基线 | 改动后 | 与「30 / 37」自洽？ |
|---|---:|---:|---|
| `(file, line)` **（v5 采用）** | **34** | **30** | **是**：`len(sites)==30`、`Σhits==37`、`must_disappear_sites==4`、`must_disappear_hits==6` |
| `(file, line, token)` | 37 | 32 | 否：与 v4 自己写的 `sites: 30` 冲突（v4 核验报告 BLOCKER-3） |

⇒ v5 的 `dedup_key` 只此一个值；`P-18`、`S21②`、`effective_sizes.json` 的 `rule`、§3.2 的四段计数
全部按 `(file, line)` 表述。**不得**在任何一处改写成三元组。

> **A13-2 BLOCKER 的闭合（唯一允许清单）**：v3 把同一个清单写成三套互不兼容的定义（扫描规则「每次出现」、
> §3.2 的 9 行允许表、本文件的 14 条数组，且 `P-18` 又写成「§3.2 表格的 14 行」）。
> v4/v5 收敛为**一套**：`checks/literal_consumers.json` 是唯一清单；§3.2 给出它的**全部**站点（rev12 基线）
> 与每条处置；`effective_sizes.json` 只引用路径与计数；`P-18` 断言「清单站点集合 == §3.2 表行集合」。
> `check.py` 的消费点**不进**这个清单（它们是「读冻结/有效值」，由 §2.4.3 的 C1–C7 表逐条给 `file:line` 与断言，
> 见下表）——这就消除了 v3「7 条 `check.py` 站点没有 `file:line`」的缺陷。

**check.py 的消费点（rev12 行号 → v5 处置）**

| # | rev12 位置 | 现在读什么 | v5 读什么 |
|---:|---|---|---|
| C1 | `check.py:1337-1352` Gate 0-B1 | `schedule["blocks"]`=3 ⇒ 期望 2 个停顿 | `effective_blocks`=24 ⇒ 期望 **23**；`after_sample == k*20`、`seconds ≥ 2.0`、`timed_seconds ≥ 23*2.0 = 46` |
| C2 | `check.py:1636` G2.3 | `rule_b1[...] == 60 and thr[...] == 60` | **不变**（冻结恒等）；另加 **G2.3b**：`effective==480` 且 `frozen==60` 且 `derived_blocks*20==480` |
| C3 | `check.py:1670-1685` G2.5 | `derived["timed_samples_per_leg"]` | **不变**（文档恒等 = 60） |
| C4 | `check.py:5083-5090` 每腿样本数 | `derived[...]`=60 | **effective**=480（`B1.batch-20\|json-pipeline` 之外仍读 derived） |
| C5 | `check.py:5189-5215` G2.15 | `schedule.blocks`=3 + `block_samples` + `pause` | `effective_blocks`=24 + 冻结的 20 / 2.0；`pause_observed` 长度 23 |
| C6 | `check.py:8283-8295`、`8477-8484` self-test fixture | 由 `schedule` 构造 3 块/2 停顿 | 由 effective 构造 24 块/23 停顿，并**同时**保留一个 3 块/2 停顿的「冻结恒等」用例 |
| C7 | `check.py:6360-6363` `_b1_plan_ok` | `thr[...] == rb[...]` | **不变**（60==60）；effective 断言由 G2.3b 承担 |

> `check.py` 在 v5 中**仍是** target A 的扫描对象（§3.2 表 B 的 16 个站点全部登记），但它们的处置是
> 「冻结恒等 / 自检形状 / 与尺寸无关的 `[:60]` 切片」——没有一条允许改成 `effective`，也没有一条需要改。

**producer 的消费点（P1–P4；A13-2 要求三处登记）**

| # | rev12 位置 | 现在 | v5 |
|---:|---|---|---|
| P1 | `legs/scripts/legrun.py:53` `SAMPLES` | `("B1.batch-20","json-pipeline"): 60` | `effective_b1()[0]`（480） |
| P2 | `legs/scripts/legrun.py:68` `B1_PACING_BLOCKS = 3` | 3（**死常量**，全文无引用） | **删除**（块数由 `samples // pause_every` 在 `legrun.py:554` 派生） |
| P3 | `legs/scripts/check_invariants.py:30` `EXPECTED_SAMPLES` | B1=60 | `effective_b1()[0]`（480） |
| **P4** | **`legs/scripts/gate0_b1.py:38-41`（Gate 0-B1 producer）** | **`BLOCKS=3` / `BLOCK_SAMPLES=20` / `SAMPLES=BLOCKS*BLOCK_SAMPLES`（=60）** | **`SAMPLES, BLOCKS = leglib.effective_b1()`（480, 24）**；`BLOCK_SAMPLES=20`、`BLOCK_PAUSE_SECONDS=2.0` 保留；`run.json.pacing` 与 `blocks[]` 循环随派生值 |
| P5 | `checks/fixtures/make_campaign_rev13.py`（由 rev12 派生） | 合成 3 块 / 60 样本（`make_campaign_rev12.py:177,316-321`） | 合成 24 块 / 480 样本，供 `--dry-run` 的 C4/C5 校验 |

**`leglib.effective_b1()` 的规范实现（唯一派生点；fail-closed）**

```python
EFFECTIVE_SIZES = D / "checks" / "effective_sizes.json"

def effective_b1():
    """(samples, blocks) from the frozen effective_sizes.json. Fail-closed."""
    if not EFFECTIVE_SIZES.is_file():
        raise SystemExit("checks/effective_sizes.json absent; refusing to guess the B1 size")
    doc = json.loads(EFFECTIVE_SIZES.read_text())
    ov = [o for o in (doc.get("overrides") or []) if o.get("name") == "b1_samples_per_leg"]
    if len(ov) != 1:
        raise SystemExit("effective_sizes must carry exactly one b1_samples_per_leg override")
    o = ov[0]
    if o.get("direction") != "increase":
        raise SystemExit("effective_sizes direction must be increase")
    samples = int(o["effective_value"])
    block_samples = int(o["derived_blocks"]["block_samples"])
    if block_samples <= 0 or samples % block_samples:
        raise SystemExit("effective samples not divisible by block_samples")
    blocks = samples // block_samples
    if blocks != int(o["derived_blocks"]["value"]):
        raise SystemExit("derived_blocks disagrees with effective_value // block_samples")
    return samples, blocks
```

> 说明：**不在这里硬编码 480/24**——派生只读冻结件，篡改由 `check-pins`/`MANIFEST`/S21 的 sha 与断言兜住。
> 这样 producer 只有一个真值来源，且 `gate0_b1.py` 不可能再与 campaign 分叉。

#### 2.4.4 失败模式（逐条给出检测点；**A13-10 的报文已纠正**）

| 失败模式 | 后果（实际报文） | 检测点 |
|---|---|---|
| 漏改 C4（每腿样本数） | 16 条 B1 腿全红 `480 timed != 60` | 第一条 B1 腿后的 G2 检查；`--dry-run` 合成树先红 |
| 漏改 C1/C5（Gate 0 / pacing） | Gate 0-B1 红 **`<run>: 2 pauses observed, expected 23`**；或 G2.15 红 **`<leg>: 2 pause(s) observed, expected 23`**（注意两处措辞不同：Gate 0 是 `pauses`，G2.15 是 `pause(s)`） | Gate 0 阶段（冻结前） |
| 漏改 **P4**（Gate 0-B1 producer） | 重采仍产 2 个停顿 ⇒ 同上 `2 pauses observed, expected 23` | Gate 0 重采；S21 的静态/动态断言 |
| 漏改 P1/P3（campaign producer） | 腿只跑 60 样本 ⇒ C4 红 16 腿 | 第一条 B1 腿；`--dry-run` |
| 漏改 P5（fixture） | `--dry-run` 的 C4/C5 红 | 冻结期 dry-run |
| 把 `blocks` 也写进 overrides | 出现独立旋钮 | S21（`blocks` 不在 `SIZE_KEYS`） |
| 事后把 480 改回 60 或改小 | 放宽样本量 | check-pins 的 `effective_sizes.sha256` + MANIFEST + `direction=="increase"` + S21（`==480`） |
| 分母不整除（例如 481） | 派生 blocks 与 pause 数不自洽 | `effective_value % block_samples == 0` 断言 |
| 把报文常量写成 `23 pauses observed, expected 2` | 文档与实现不一致（v2 的缺陷） | **S21**（`GATE0_B1_PAUSE_FMT` 渲染对拍） |

#### 2.4.5 降级路径（**v5 撤回 v4 的「m=60 降级常量组」；触发即「本设计作废」**）

> **触发条件（与 v3/v4 逐字相同，未改）**：若实现阶段发现 C1/C4/C5 中任一**无法**在不改前缀的前提下
> 改读有效视图，则按 R13-5 第 50 行与 R13-7 第 11 行的原文，fallback 是「保持 `m=60`，并在设计「未闭合项」
> 中记录功效限制」。

> **v5 的处置（v4 核验报告 ITEM-1；方向 = 收紧）**：**本设计不提供**把 rev13 冻结在 `m=60` 的机检通道。
> 具体三条：
> 1. **`effective_sizes.json` 的 `effective_value` 必须是 480**。`S21①`、`P-8`、`S21⑦` 与 `legs/scripts/leglib.py`
>    的 `effective_b1()` 都只接受 `480`；任何其它整数（含 **60** 与 240）⇒ `CheckerError`（fail-closed）。
> 因此「在 m=60 下测量并盖章」这条路径**在判定路径上不可达**。
> 2. **触发降级 = 本设计作废**：不得冻结、不得启动 campaign、不得出具报告。§7.1 记录功效限制，
>    由协调者决定重新出设计（新版本）还是终止本轮。**没有**「就地降级后继续盖章」的选项。
>    > **与 R13-5 的关系（不是重开裁决）**：R13-5 的 fallback 原文是「保持 `m=60`，并在设计「未闭合项」中
>    > 记录功效限制」。v5 保留后半句（§7.1 记录限制），但**不在本文件实现前半句的机检通道**——因为
>    > R13-7 要求本轮执行 `m=480`，而 `S21①`/`P-8` 把 `effective_value` 钉死为 480，两者在同一份
>    > `effective_sizes.json` 上不可同时成立（这正是 v4 核验报告 ITEM-1）。若 fallback 真的被触发，
>    > 「保持 m=60」必须由**下一版设计**重新决定并重新冻结，而不是在本文件里留一条可绕过的旁路。
> 3. **v4 的三个降级机制一并撤回**：`P13_6_LINE_DOWNGRADE` 常量、`R13-7-DOWNGRADE` 条目、
>    `S23` 的「按 `effective_value ∈ {480,60}` 选组」。撤回理由见下（**这是 v4 核验报告 ITEM-1 的根因**）：
>    v4 同时要求「降级时删除 override」（§2.4.5 原文）、「`S23` 按 `overrides[b1].effective_value` 选组、
>    取值 ∈ {480, 60}」（同节第 3 条）、以及「`S21①`/`P-8` 要求恰好 1 个 override 且 `== 480`」——
>    三者不能同时成立 ⇒ 降级按 v4 文本**无法真正盖章**（fail-closed 但把 fallback 变成死路）。
>    v5 用「删除该通道」取代「修好该通道」：既不违反 R13-5/R13-7（它们只要求 fallback 存在时记录限制，
>    不要求设计必须实现它），也不制造任何可测量 m=60 的旁路。

> **降级方向的双向代价（保留为**诊断披露**，不是配置；R13-5/R13-7 的双向披露义务不受影响）**：
> 若真的退回 `m=60`，零效应 PASS 会从 **0.977 降到 0.286**、`power@1.20` 从 **0.970 降到 0.747**，
> 且 CI 上界条款变成**不可满足**（`exp(1.96×0.1307)=1.2919 > 1.20`）⇒ 合格候选也几乎只能拿到
> `NP-EFFICACY`（两侧数字取自 §5.2 的 m=60 行，本轮复算）。**收益**是保住「不改冻结前缀」这条更硬的
> 约束。二者不得只报一面。**这段只是解释「为什么不走这条路」，不构成任何允许配置。**

> **主组（唯一形态）的披露义务不变**：§2.6 ③ 的冻结行、`H-decisions.md` 的 R13-7 条目、S13-5′ 三处
> 仍必须同时含两条箭头记号与同一组概率（`S23` 机检），数值固定为 `60→480` / `0.286→0.977` / `0.747→0.970`；
> 不存在第二组常量。

#### 2.4.6 负例（T-B3a…T-B3e）

| 测试 | 构造 | 期望 |
|---|---|---|
| **T-B3a** | 合成一条 B1 腿：480 timed 样本、`pacing={blocks:24, block_samples:20, pause:2.0}`、23 条停顿、`timed_seconds=48` | C1/C4/C5 全绿 |
| **T-B3b** | 同 key 但只有 60 样本 / 3 块 | **红**（480 期望）——证明没有回退通道 |
| **T-B3c** | 往 `check.py` 新增一处**被扫描的名字**（例：`SAMPLES`）的用法但不登记 | S21 的 literal-consumer 审计 FAIL（未登记命中，fail-closed） |
| **T-B3d** | 把 `effective_value` 改成 **240**，再改成 **60** | 两次都 **S21 FAIL**：240 ⇒ `effective_samples 240 != 480` 且 `derived_blocks 12 != 24`；60 ⇒ `effective_samples 60 != 480` 且 `direction=="increase"` 不成立（S23 先报 `effective_value != 480`）。**本用例不因「240/60 合法」而误红**（该分支已被 A13-5 与 v5 的 §2.4.5 双重删除） |
| **T-B3e** | 把 `gate0_b1.py` 的 `SAMPLES` 回退为字面 `60` | **至少一处转红**，三处独立：(i) S21 的 AST 断言「`SAMPLES`/`BLOCKS` 的右值必须是表达式、不得是整数字面量」；(ii) S21 的动态断言 `gate0_b1.SAMPLES == 480`（导入模块读取常量）；(iii) 若用回退后的 producer 重采 Gate 0-B1，C1 报 `2 pauses observed, expected 23` ⇒ Gate 0-B1 FAIL |

### 2.5 `soak_power_v13`（A.5 soak；K13-1′ / K13-2′ / K13-5′）

> **K13-1′（估计量与阈值一律不变）**：E1/E2/E3 定义、窗口（每客户端第 1–80 / 321–400 条计时请求）、
> `soak_decay_floor=0.90`、`soak_fc_floor=0.90`、两臂判定、记录级分类先行、`errors_clause`、
> pacing（8 客户端 × 500 请求、100 预热 + 400 计时、块间 1.2 s）**全部逐字不变**；不引入任何新阈值。
>
> **K13-2′（报告项：逐腿分解与杠杆；不影响判决）**：每轮必须报告
> `per_leg[arm] = {E1,E2,E3,R_leg}`、`leave_one_out[arm][estimator]`、`single_leg_driver` 与 `driver_leg`
> （定义：存在**恰好一条**腿 ℓ，使「去掉 ℓ 后该 (arm, estimator) 从 `<0.90` 变为 `≥0.90`」，且无其它腿
> 有同样效果）。这些字段只进 `checker.json.soak_attribution` 与报告，**不参与任何标签**。
>
> **K13-5′（功效必须被印刷；`ATTRIBUTION` 行必须指名；A13-12/A13-13）**：
> 1. `revision_11` 必须内嵌 §5.5 的表并写明：「在 `legs_order` 冻结、k=4、per-leg E1 sd≈0.23 的前提下，
>    本门在真实零效应下的**两轮非 PASS 概率 ≈0.69–0.75**（0.686 / 0.754）；真实 10% 衰减的检出
>    **≈0.71–0.72**（0.707 / 0.724）。⇒ **soak 的 PASS 是强证据（零效应下稀有），soak 的 FAIL 不是**。」
> 2. **配方未唯一化**：上述四个数字来自两套**未写死**的蒙特卡洛配方（v1 的 MC 与 v1 核验报告的独立 MC），
>    本节给出的是**区间**而非点值；**不得**宣称可唯一复现。原始配方缺失属客观缺口（§7 F-1）。
> 3. **任何 soak FAIL 必须在报告里标注『低功效判据下的越界』**，且只有当 **F 臂**越界时才可以被引用为
>    候选回归；该规则**只改证据权重**，**不改判决标签**。
> 4. **报告必须并列两行**（P13-5′）：`GATE <gate> = <label>` 与 `ATTRIBUTION: …`；
>    rev12 的实测形态下 `ATTRIBUTION` 必须写「**唯一越界单元为 C 臂 E1 0.8969 / E3 0.8557**」
>    （F 臂四个估计量全 ≥0.90；`single_leg_driver` 见 §1.3(f) 与 V-12）。
>    **该字面量是无条件的**（核验报告 ITEM-8：v3 曾在附录 E-3 把它改成「仅在计算出的归属等于 rev12 形态时
>    才逐字出现」的条件常量，属未请求的解释性细化，v4 已撤回）。若 rev13 自己的越界单元与 rev12 不同，
>    报告**另起一行**打印实际单元，**不改写**这一行（两行并列，`GATE` 不受影响）。
> 5. **归属不得改变判决**：`GATE soak = FAIL` 与 rev12 逐字相同；**零新增 `NP-*`**。

**删除的 v1 条款（逐条 + 裁决依据）**

| v1 条款 | v4 处置 | 依据 |
|---|---|---|
| **K13-3**（全部越界单元都在 C 臂 ⇒ 该轮 `NP-INSTRUMENT`） | **整条删除**；C 臂越界照冻结规则判 FAIL | R13-2/R13-3 |
| **K13-4**（8 槽位重测 + 两次尝试并集 4+4=8 腿/臂） | **整条删除**（连同 `retry_round_and_pool`、`pooled_round_estimators`、N31/N32/N33） | R13-2 |
| **R-2.5.b**（两次尝试 `journal_syncs` 差 >20% ⇒ 降级 `NP-INSTRUMENT`） | **整条删除**（v1 无条款号、无负例；核验 I-17 视为「藏在风险段的门规则」） | 无授权 |
| **K13-2**（逐腿/leave-one-out/single_leg_driver） | **保留**，明确为**报告项** | R13-3 保留清单 |
| **K13-5**（披露 0.68/0.56） | **重写为 K13-5′**：删除池化的 0.56，改为区间 + 「配方未唯一化」 | R13-2 / A13-13 |

**说明**：删掉 K13-3/K13-4 后，soak 的判决流程与 rev12 **完全一致**（零改动）；v4 只保留报告项与披露。

### 2.6 `report_caliber_v13`（A.6 报告口径；P13-1′…P13-6′）

> **P13-1′（报告 100% 由模板 + facts 生成）**：`campaign-report.md` 不得手工编辑；必须由
> `make_report.py --facts <facts.json> --template <template.md> --out <report.md>` 生成；模板只允许固定
> 散文与 `{{fact:path}}` 占位符，**不得含裸数字**（日期/路径/端口/vX.Y.Z/R#/G#/rev# 除外）。checker 必须
> **重跑生成器**到临时目录并要求与包内报告**逐字节相等**（G8.2）；不等 ⇒ FAIL。
>
> **P13-2′（最小事实清单）**：v1 §2.6.2 的字段表**整体保留**，并**新增**四组：
> `frame.b1[].{round, frame, band, control_syncs, case_syncs, ratios}`、
> `soak_attribution.{per_leg, leave_one_out, single_leg_driver, driver_leg}`、
> `effective_sizes.{b1_samples_per_leg.frozen, .effective, .blocks_frozen, .blocks_effective}`、
> `conflicts[].{id, criteria_quote, implementation, disposition}`（5 条）。
>
> **P13-3′（facts 不得就地计算）**：报告层禁止任何「就地计算」；`power.*` 必须由 §5.1 的公式在冻结参数上
> 重算，`frame.*` 必须原样读 `checker.json`，`conflicts[]` 必须原样读 `revision_11.conflicts`。
>
> **P13-4′（禁写句式）**：v1 的六个句式保留，另加三个：
> 「frame=OUT 所以未测出/不可判/需重测」、「soak 的 NP-INSTRUMENT」、「零效应下 PASS 概率很高」
> （后者必须写成双向披露，数值取自 D13-1）。
>
> **P13-5′（归因与标签分离）**：报告首页必须分两行打印
> `GATE <gate> = <label>`（来自 `checker.json`）与
> `ATTRIBUTION: <哪个臂、哪几个单元、single_leg_driver/driver_leg、以及 C 臂自身衰减的归因>`。
> 两行不得合并成一句；`ATTRIBUTION` 不得改变 `GATE`。rev12 形态下 `ATTRIBUTION` 的固定片断为
> 「唯一越界单元为 C 臂 E1 0.8969 / E3 0.8557」。
>
> **P13-6′（首页五要素）**：报告首页必须固定打印
> ① `GATE`/`ATTRIBUTION` 两行；② `frame=IN/OUT`（B1 每轮）；
> ③ **`EFFECTIVE SIZES` 行（A13-1 冻结格式，逐字）**：
>
> ```text
> EFFECTIVE SIZES: b1_samples_per_leg 60→480 (blocks 3→24); POWER two-way: zero-effect PASS 0.286→0.977; power@1.20 0.747→0.970
> ```
>
> 该行共 **125 个字符 / 133 B（UTF-8）**，sha256 = `caf293b4d1a73cd056dea86ea5af24a360f0b8245c7120ee285b0b9aef79b85b`
> （按字节计算、不含行尾 LF；本轮现算）。`A1`/`A2` 锚点不再塞进这一行（v2 的写法会把两个锚挤进同一条），
> 改由 ④ 之后的 `FROZEN ANCHORS: A1 cf1eb46a…; A2 9411e6e1…` 单独一行打印；
> ④ `INTERRUPTIONS: n（每槽位 ≤1、每轮 ≤5）` + 每条 PMI 的 `hmac=verified|attested` 与
> `interrupted_utc=<declared>（无落盘墙钟）`；⑤ `CONFLICTS: 5（含 cursor duration 解释）`。
>
> **③ 只有一种形态（v5；v4 核验报告 ITEM-1）**：上一条冻结行是**唯一**形态，不存在第二组常量。
> `effective_sizes.overrides[b1].effective_value` 必须是 `480`（`S21①`/`P-8`）；若触发 §2.4.5 的降级条件，
> 本设计**作废**（不冻结、不测量、不出报告），因此**不存在**「降级形态的 ③」。v4 的 `P13_6_LINE_DOWNGRADE`
> 与其选择逻辑已撤回（§2.4.5、§6.2、§7.0、§11.2 ITEM-1）。

> **为什么把锚点移出 ③**：A13-1 把 ③ 的格式**冻结为单行常量**（含两处概率）；若同时塞锚点，该行无法
> 在不改格式的前提下同时满足「逐字」与「锚点可核」。拆成 ③ + ③b 两行后，③ 是纯常量（可被 S23 逐字节
> 比对），③b 由 facts 填充。这是格式实现细节，不改变任何判定。

---

## §3 v2 → v3 逐条变更（A13-1…A13-13，含负例；v4/v5 在本章内做了核验报告要求的微调，逐处标注）

> 本节是**变更的可核验记录**：每条先摘 v2 原文（行号按 v2 的 1 基行号），再给处置与负例。
> 编号与裁决 A13-* 一一对应；A13-14…A13-17 的处置在 §3.14 与 §9.6、§0.6。
> （这两行在 v4 中被整段删除且未在 v4 的 §11 声明——v4 核验报告 ITEM-5；v5 已恢复，见 §11.2 ITEM-5。）

### 3.1 A13-1（BLK-1）：三处双向披露只落实一处

**v2 的事实（核验报告 §6 BLK-1，本轮复核）**

| 站点 | v2 位置 | v2 实际文本（摘） | 含双向概率？ |
|---|---|---|---|
| 判据 S13-5′ | 452–455、附录 A.4′ | 「另：m 从 60 到 480 会把零效应下的 PASS 概率从 0.286 抬到 0.977——这是合入通道从不可通行变为可通行…」 | **是** |
| 报告首页 P13-6′③ | 992–994 | `③ EFFECTIVE SIZES: b1_samples_per_leg 60→480（blocks 3→24），frozen anchors unchanged (A1 cf1eb46a…, A2 9411e6e1…)` | **否**（无 0.286/0.977/0.747/0.970） |
| `H-decisions.md` | 68–71、1343–1352 | 只有「提高样本量属收紧而非放宽」的逐字拷贝 + F-3/F-4/F-5 确认 | **否** |

**v4/v5 处置**

1. `P13-6′③` 改为打印**冻结行**（§2.6），逐字为：
   `EFFECTIVE SIZES: b1_samples_per_leg 60→480 (blocks 3→24); POWER two-way: zero-effect PASS 0.286→0.977; power@1.20 0.747→0.970`
   （125 字符 / 133 B，sha256 `caf293b4…79b85b`）。锚点移到 ③b 行，避免与冻结格式冲突。
2. `H-decisions.md` §8.0 新增 **R13-7 条目**（§7.0 给出逐字全文），含 `m: 60→480`、`blocks: 3→24`、
   `zero-effect PASS 0.286→0.977`（单轮）、`0.082→0.954`（两轮，补充）、`power@1.20 0.747→0.970`，
   并含逐字句：**「该变更同时提高样本量与判决统计功效；不得表述为『仅收紧』。」**
   （29 字符 / 87 B，sha256 `0b653426…99d15`）。
3. **S13-5′ 的文本按 §2.4.1 输出**（含双向披露的自然语言 + 两条箭头记号 `0.286→0.977` / `0.747→0.970`）。
   > **BLOCKER 1 的闭合（核验报告 A13-1）**：v3 的 `S23③` 要求「criteria 的 S13-5′ 文本含 `0.286→0.977`」，
   > 而 v3 给出的 S13-5′ 原文只有「从 **0.286** 抬到 **0.977**」、**不含箭头** ⇒ 按文本实现，冻结期必抛
   > `CheckerError`。v4 的修法是**加记号、不松机检**：S13-5′ 在自然语言之后显式写出两条箭头记号
   > （§2.4.1 S13-5′ 与 S13-5′.arrow），于是三处共用同一可 `grep` 字面量，`S23③` 保持最强形态。
   > **没有采用**「只比四个数字各自出现」的松法（那会弱化 A13-1 的「三处一致」）。
4. **新增机检 S23**（不是 V-19；理由见下）：断言三处存在且数值一致，缺一处或数值不一致 ⇒ `CheckerError`，
   **零新增 `NP-*`**。
5. 概率的输入/公式见 §5.1/§5.2；A13-6 的外推披露在 §0.5(2) 与 §7.0。

> **关于 V 编号**：A13-1 第 4 条说「V 编号按既有 V1–V25 空间分配，若编号已占用则顺延并在设计中标明」。
> 复查发现：**rev12 的 `scripts/selfcheck.py` 已占用 S15–S20**（S15 身份 diff、S16 继承、S17 replay、
> S18 deliverables、S19 design tables、S20 V18 矩阵），而 v2 反复把新自检叫「S15」——这是**编号冲突**，
> 会让 v2 的实现直接落到既有 S15 上。因此：
> - 新增自检一律用 **S21–S25**（rev12 未占用：`grep -nE 'add\("S2[1-9]' rev12/scripts/selfcheck.py` 无输出；
>   注意宽松写法 `add("S2` 会命中 S2 与 S20，不能用作判据）；
> - 新增验证项在 V 系列继续延到 **V-19…V-22**（V-19 三处披露、V-20 Gate 0-B1 producer、V-21 PMI 快照/终局分离、
>   V-22 supersedes 身份），均在 V1–V25 空间内且未占用（v1/v2 只用到 V-18）。

**负例**

| 测试 | 构造 | v2 | v4 |
|---|---|---|---|
| **T-D1a** | 从 `H-decisions.md` 删掉 R13-7 条目 | — | **S23 FAIL（CheckerError）**，campaign 无法启动 |
| **T-D1b** | 把 P13-6′③ 的 `0.977` 改成 `0.976` | — | S23 FAIL（三处不一致） |
| **T-D1c** | 把 S13-5′ 的 `0.747→0.970` 改成 `0.747→0.965`（该子串由 §2.4.1 的箭头记号提供，逐字存在） | — | S23 FAIL（③ 的箭头记号与 P13-6′③ 常量不一致） |
| **T-D1d** | 把 §5.1 的 `CV_leg(60)` 从 0.168 改成 0.150 | — | S23 FAIL（重算得 **0.990 / 0.983**，与常量 `0.977 / 0.970` 不符） |
| **T-D1e** | 把 S13-5′ 里的两条箭头记号删掉、只留自然语言 | — | S23③ FAIL（S13-5′ 不再含箭头字面量）——这正是 BLOCKER 1 的反向测试 |

> **T-D1d 的数字（核验报告 ITEM-6）**：v3 写「重算得 0.986/0.976」，**复算为 0.990/0.983**。
> 依据：`sd_log(480, CV=0.150) = √2·(0.150·√(60/480)/√4)·1.10 = 0.041250`；
> `P(PASS|δ=1) = Φ(min(ln1.10, ln1.20 − 1.96·sd)/sd) = Φ(ln1.10/0.041250) = 0.9896 → 0.990`；
> `power@1.20 = Φ((ln1.10 − ln1.20)/sd) = Φ(−2.1095) = 0.01746 → 1 − 0.017 = 0.983`。
> 测试结论（S23 FAIL）不受影响。复现命令见附录 C-3。

### 3.2 A13-2（BLK-2）：B-3 的消费点清单漏掉 Gate 0-B1 的 producer

**v2 的事实**：`legs/scripts/gate0_b1.py:38-41` 硬编码 `BLOCKS = 3` / `BLOCK_SAMPLES = 20` /
`SAMPLES = BLOCKS * BLOCK_SAMPLES`（=60），是 Gate 0-B1 的**唯一 collector**（输出
`legs/_gate0-b1-run{1,2,3}/{summary.json,raw.jsonl,run.json}` 与 `gate0/b1/manifest.json`），
`run.json.pacing` 直接写 `BLOCKS`（`:79`）。v2 的 §7.1 改动面、§9.2 的 22 行表、P1–P4 消费点表
**都没有列它**，而 §7.5 要求「按 24 块重采」⇒ 重采仍 2 个停顿 ⇒ `2 pauses observed, expected 23` ⇒ 冻结失败。

**v4/v5 处置**

1. `gate0_b1.py` 改为派生（§2.4.3 的 P4 与 `leglib.effective_b1()`）：`SAMPLES, BLOCKS = leglib.effective_b1()`；
   `BLOCK_SAMPLES = 20`、`BLOCK_PAUSE_SECONDS = 2.0` 保留（冻结值，S21 与 criteria `schedule.block_samples` 交叉核对）；
   `run.json.pacing` 与 `blocks[]` 循环（`range(BLOCKS)`）随派生值；`timed_seconds` 会自然变成 ≈58 s。
2. **三处登记**：§6.1（改动/不动文件表）标 **Gate 0-B1 producer**；
   §8.2（最小改动面表）单列一行；
   §2.4.3 的 P1–P4 表把它列为 **P4**。
3. **literal-consumer 审计扩到 `legs/scripts/*.py` + `check.py`**，逐条 `file:line` + 允许/禁止 +
   **唯一**允许清单 `checks/literal_consumers.json`，**fail-closed**：清单外的命中即 FAIL。扫描规则（可复现）：
   - 用 `tokenize` 分词，丢弃 `COMMENT` 与 `STRING`（docstring 与其它字符串常量）⇒ 只判代码；
   - 目标 A：整数常量 `60` 或 `240`（m=60 的残留）；
   - 目标 B：名字 `SAMPLES` / `BLOCKS` / `EXPECTED_SAMPLES` / `B1_PACING_BLOCKS` / `BLOCK_SAMPLES` /
     `block_samples` 的**每次出现**（读或写）；
   - 目标 C：`gate0_b1.py` 里 `SAMPLES`/`BLOCKS` 的赋值右值**不得是整数字面量**（AST 断言）。

   > **BLOCKER 2 的闭合（核验报告 A13-2）**：v3 把同一个清单写成三套互不兼容的定义（扫描规则「每次出现」
   > 实测 18 个名字命中 + 4 个字面量；§3.2 允许表 9 行；§2.4.3 数组 14 条，其中 7 条 `check.py` 站点无
   > `file:line`；`P-18` 又写成「§3.2 表格的 14 行」）。v4 的修法是**把清单补全并去重**：
   > 下表是 `checks/literal_consumers.json` 的**唯一**规范枚举（扫描器在 rev12 基线上的实测输出，
   > 逐站点给 `file:line` 与处置）；`check.py` 的消费点另行由 §2.4.3 的 C1–C7 表覆盖（带 `file:line`），
   > **不重复登记**。三处定义收敛为一处，`P-18` 断言「清单站点集合 == 本表行集合」。
   >
   > **去重键（v5 定案；v4 核验报告 BLOCKER-3）**：清单以 **`(file, line)`** 为唯一键（`dedup_key="file:line"`），
   > `hits` 另计 token 出现次数。理由：同一个 `file:line` 可以有多枚不同 token（`gate0_b1.py:41` 三枚、
   > `:79` 两枚、`:71` 同 token 两枚），按三元组去重会得到 37→32，与 30/34 的站点计数不相容；
   > 按二元组去重得到 34→30，与「30 / 37 + 4 / 6」自洽。**A/B 两表的行数（18+16=34）就是基线的
   > pair 数**；token 列只作该站点的命中明细。
   >
   > **复算与 v3 报告「19 vs 18」的差异（必须记明；v4 核验报告 ITEM-8）**：v3 核验报告 §2 的标题写
   > 「19 处名字命中」，但**它自己列出的枚举逐项相加就是 18**（`check_invariants.py` 2 条：26/49 +
   > `gate0_b1.py` 12 条：38/39/41×3/61/62/70/71×2/79×2 + `legrun.py` 4 条：49/68/265/267 = **18**）。
   > 所以 `19` 是**该报告标题里的算术笔误**，不是「`gate0_b1.py:71` 与 `:79` 各多记 1 处」——v4 的归因
   > 说法不准确，v5 已改。v4/v5 的 **18 处名字命中 + 4 处字面量**（`legs/scripts/*.py`）与报告枚举
   > **逐条相同**；另有 `check.py` 的 **19 处字面量命中 / 0 处名字命中**（v3 报告未把 `check.py` 计入）。
   > 依据：`tokenize` 逐 token 枚举（附录 C-6 的命令与完整输出；本轮独立复跑，41 hits / 34 pairs / 37 triples）。

   **A. `legs/scripts/*.py`（18 站点 / 22 命中）**

   | file:line | 命中（token） | 目标 | 处置 |
   |---|---|---|---|
   | `check_invariants.py:26` | `EXPECTED_SAMPLES` | B | **R** 定义点（保留） |
   | `check_invariants.py:30` | `60` | A | **X** B1 值改为 `effective_b1()[0]` ⇒ 该命中消失 |
   | `check_invariants.py:49` | `EXPECTED_SAMPLES` | B | **R** 读点 |
   | `gate0_b1.py:38` | `BLOCKS` | B | **M** 改成 `SAMPLES, BLOCKS = leglib.effective_b1()`（改动后本行 2 命中） |
   | `gate0_b1.py:39` | `BLOCK_SAMPLES` | B | **R** 冻结 20（S21 交叉核对 criteria `schedule.block_samples`） |
   | `gate0_b1.py:41` | `SAMPLES`、`BLOCKS`、`BLOCK_SAMPLES` | B | **X** 整行删除（并入 `:38`） |
   | `gate0_b1.py:61` | `SAMPLES` | B | **R** 读点（`Runner(samples=SAMPLES)`） |
   | `gate0_b1.py:62` | `BLOCK_SAMPLES` | B | **R** 读点（`sample_pause_every`） |
   | `gate0_b1.py:70` | `BLOCKS` | B | **R** 读点（`range(BLOCKS)`） |
   | `gate0_b1.py:71` | `BLOCK_SAMPLES` ×2 | B | **R** 读点（块切片两端） |
   | `gate0_b1.py:79` | `BLOCKS`、`BLOCK_SAMPLES` | B | **R** 读点（`run.json.pacing`） |
   | `legrun.py:49` | `SAMPLES` | B | **R** 定义点 |
   | `legrun.py:53` | `60` | A | **X** 改为 `effective_b1()[0]` ⇒ 该命中消失 |
   | `legrun.py:68` | `B1_PACING_BLOCKS` | B | **X** 死常量，删除 |
   | `legrun.py:265` | `SAMPLES` | B | **R** 读点（成员检查） |
   | `legrun.py:267` | `SAMPLES` | B | **R** 读点（取值） |
   | `leglib.py:372` | `60` | A | **R** `wait(timeout=60)`（SIGKILL 后的等待），与样本量无关 |
   | `aggregate_selfcheck.py:111` | `60` | A | **R** `_rows(60)` 合成形状（aggregate 不校验每腿 n） |

   **B. `checks/check.py`（16 站点 / 19 命中；全部为「不得改成 effective」的冻结/自检/无关项）**

   | file:line | 命中（token） | 目标 | 处置 |
   |---|---|---|---|
   | `check.py:926` | `60` | A | **R** `literal.strip()[:60]` 字符串截断 |
   | `check.py:1636` | `60`、`60` | A | **R** **冻结恒等**（G2.3 要求 `== 60`；C2 不读 effective） |
   | `check.py:2401` | `60`、`60` | A | **R** `[:60]` 截断 ×2 |
   | `check.py:4359` | `60` | A | **R** `[:60]` 截断 |
   | `check.py:4382` | `60` | A | **R** `[:60]` 截断 |
   | `check.py:4515` | `60` | A | **R** `[:60]` 截断 |
   | `check.py:4656` | `60` | A | **R** `[:60]` 截断 |
   | `check.py:6891` | `60` | A | **R** `[:60]` 截断 |
   | `check.py:7374` | `240` | A | **R** tm10 自检 `int(math.floor(0.10 * 240))` |
   | `check.py:7375` | `240` | A | **R** 自检 `len(mid_vals) == 240 - 24 - 24` |
   | `check.py:7589` | `60`、`60` | A | **R** `[:60]` 截断 ×2 |
   | `check.py:8525` | `240` | A | **R** V 系列自检形状 `(1, 2, 7, 40, 240, 1280)` |
   | `check.py:8548` | `240` | A | **R** 自检 `range(240)` |
   | `check.py:8552` | `240` | A | **R** 自检坏输入 `(240, a, b)` |
   | `check.py:8571` | `60` | A | **R** bootstrap 自检 `range(60)` |
   | `check.py:8572` | `60` | A | **R** bootstrap 自检 `range(60)` |

   **C. 散文要求（**不由扫描器产生**；单列，避免 v3 把字符串常量混进允许表；核验报告 v3-ITEM-11、v4-ITEM-7）**

   | file:line | 内容 | 为什么不在扫描结果里 | 判定方式 |
   |---|---|---|---|
   | `legs/scripts/aggregate.py:72` | `B1_BY_KEY` 字典的**值字符串**（不是 docstring；v4 核验报告 ITEM-7）：「… 4 x 60 = 240 条 raw.jsonl 中 phase=='timed' 的 …」 | 扫描规则**丢弃** `COMMENT` 与 `STRING`（含模块级 dict 字面量里的字符串值）⇒ 该行**不可能**成为命中 | **S21⑥** 的文本断言：`aggregate.py` 中不得出现子串 `4 x 60 = 240`（改写为「每腿计时样本见 `checks/effective_sizes.json`」） |

   **计数（可复算，附录 C-6）**：基线 = **34 站点 / 41 命中**（A 18/22 + B 16/19；站点 = `(file, line)` pair）；
   **X** 类 = 4 站点 / 6 命中（`check_invariants.py:30`、`gate0_b1.py:41`、`legrun.py:53`、`legrun.py:68`）；
   **M** 类 = 1 站点（`gate0_b1.py:38`，命中 1 → 2）；**G2.3b** = 0 站点 / +1 命中（`check.py:1636` 同一行追加
   `frozen == 60`，该行 `60` 计数 2 → 3）；⇒ **改动后 = 30 站点 / 37 命中 / 32 个三元组**。
   `checks/literal_consumers.json` 的 `sites`/`hits` 记的就是**改动后**值（30 / 37），`must_disappear_*` 记 4 / 6。

   **改动后（post-change）的 30 站点推导表**（把上表的 X/M 应用到 rev12 源文件后**逐行重算**；
   行号按「`gate0_b1.py` 的 38–41 四行并为三行 ⇒ 41 之后 **−1**」「`legrun.py` 删掉第 68 行 ⇒ 68 之后 **−1**」）：

   | file:line（改动后） | 命中（token） | 来自基线行 | 说明 |
   |---|---|---|---|
   | `checks/check.py:926, 1636, 2401, 4359, 4382, 4515, 4656, 6891, 7374, 7375, 7589, 8525, 8548, 8552, 8571, 8572` | `60`×15、`240`×5 | 同左（B 表 16 行）+ **G2.3b** | `check.py` 只加 G2.3b 的 `frozen == 60`（同一行 1636）⇒ 16 站点 / 20 命中 |
   | `legs/scripts/gate0_b1.py:38` | `SAMPLES`、`BLOCKS` | `:38` + `:41` 的两个名字 | **M**：`SAMPLES, BLOCKS = leglib.effective_b1()` |
   | `legs/scripts/gate0_b1.py:39` | `BLOCK_SAMPLES` | `:39` | **R** 冻结 20 |
   | `legs/scripts/gate0_b1.py:60` | `SAMPLES` | `:61`（−1） | **R** 读点 |
   | `legs/scripts/gate0_b1.py:61` | `BLOCK_SAMPLES` | `:62`（−1） | **R** 读点 |
   | `legs/scripts/gate0_b1.py:69` | `BLOCKS` | `:70`（−1） | **R** 读点 |
   | `legs/scripts/gate0_b1.py:70` | `BLOCK_SAMPLES`×2 | `:71`（−1） | **R** 读点 |
   | `legs/scripts/gate0_b1.py:78` | `BLOCKS`、`BLOCK_SAMPLES` | `:79`（−1） | **R** 读点 |
   | `legs/scripts/check_invariants.py:26, 49` | `EXPECTED_SAMPLES`×2 | 同左 | **R**（`:30` 的 `60` 已 **X**） |
   | `legs/scripts/legrun.py:49` | `SAMPLES` | 同左 | **R** 定义点 |
   | `legs/scripts/legrun.py:264` | `SAMPLES` | `:265`（−1） | **R** 成员检查 |
   | `legs/scripts/legrun.py:266` | `SAMPLES` | `:267`（−1） | **R** 取值 |
   | `legs/scripts/leglib.py:372` | `60` | 同左 | **R** `wait(timeout=60)` |
   | `legs/scripts/aggregate_selfcheck.py:111` | `60` | 同左 | **R** `_rows(60)` |

   **合计：7 + 2 + 3 + 1 + 1 + 16 = 30 站点；10 + 2 + 3 + 1 + 1 + 20 = 37 命中。**
   逐文件 token 多重集（即 `effective_sizes.json` 的 `per_file_token_multiset`，行号漂移无关的**内容钉**）：
   `check.py {60:15, 240:5}`、`gate0_b1.py {SAMPLES:2, BLOCKS:3, BLOCK_SAMPLES:5}`、
   `check_invariants.py {EXPECTED_SAMPLES:2}`、`legrun.py {SAMPLES:3}`、`leglib.py {60:1}`、
   `aggregate_selfcheck.py {60:1}`（合计 37）。

   > **为什么还要内容钉**：行号会随实现的行宽/空行漂移。`sites` 的行号是**冻结时由扫描器在冻结树上实测并 pin**；
   > 判定「有没有未登记的消费点」靠 `per_file_token_multiset`（逐文件逐 token 计数），它对行号不敏感，
   > 且无法通过「把新命中加进清单」自我豁免（加了就与设计的计数不符）。这是 v4 核验报告 F-14 的加固，
   > 不改变任何判据语义。
4. **冻结前置**：Gate 0-B1 必须在新形状（24 块 / 480 样本）下重采 3 条腿，`C1` 期望 **23** 次停顿；
   若实测为 `2 pauses observed, expected 23` ⇒ Gate 0-B1 FAIL ⇒ **冻结不得通过**。
5. **合成用例 T-B3e**（§2.4.6）：把 `SAMPLES` 回退为字面 60 时，**S21 的静态断言、S21 的动态断言、
   C1 的 Gate 0-B1 报文**三处中至少一处转红；三者都给出可执行构造。

**负例**

| 测试 | 构造 | 期望 |
|---|---|---|
| **T-B3e-1**（静态） | `gate0_b1.py` 改回 `SAMPLES = 60` | S21 报 `gate0_b1.SAMPLES is an integer literal` |
| **T-B3e-2**（动态） | 同上，`python3 -B -c "import gate0_b1; print(gate0_b1.SAMPLES)"` | 输出 `60` ≠ 480 ⇒ S21 FAIL |
| **T-B3e-3**（端到端） | 用回退后的 producer 重采 | `_gate0-b1-run1: 2 pauses observed, expected 23` ⇒ Gate 0-B1 FAIL |
| **T-B3e-4**（清单·未登记） | 在 `legrun.py` 新增一处 `240` | S21 报未登记的 `(file, line)` pair（fail-closed）；同时 `per_file_token_multiset` 的 `{"240": 1}` 会与设计的 `legrun.py {SAMPLES: 3}` 不符 |
| **T-B3e-5**（清单·陈旧条目） | 把 `legrun.py:68` 删除后仍在清单里保留该站点 | S21 报「登记了但扫描不再产出」⇒ FAIL（pair 键下该行已随删除消失） |

### 3.3 A13-3（BLK-3）：PMI 的 P1 与 P4 自相矛盾

**v2 的事实**：P1（872–875）要求 `INTERRUPTION.json.leg_dir_file_count == 0`、包内 `legs/<slot>/` 重算
文件数 = 0、`git ls-files legs/<slot>/**` 为空、LEDGER 无该 slot 行；P4（884–885）要求**终局**
`meta.json.rerun_index == len(void_attempts)`；I13-1′（866–868）又允许同 `rerun_index` 重跑。
rev12 实测 `rev12/legs/h1-json-cursor-f-r2-1/`：**6 文件**、`rerun_index=0`、`void_attempts=[]`、
LEDGER **有**该 slot 一行（`rerun_index=0`）、`git ls-files` 非空——这正是「PMI 后按 I13-1′ 重跑」的
正常终局 ⇒ P1 的三条与 P4 不可能同时为真。

> **ITEM-9 的更正**：v3 此处（以及 §2.3.5 的 T-PMI-1/T-PMI-4）写「7 文件」。
> 复算：`find rev12/legs/h1-json-cursor-f-r2-1 -mindepth 1 | wc -l` = **6**
> （`leg.txt` / `meta.json` / `metrics.json` / `raw.jsonl` / `summary.json` / `summary.md`）。
> v4 全部改为 **6**，并在 T-PMI-1 的合成构造里逐字列出这 6 个文件名（原来「多算一个」的构造会
> 让合成树与真实形态不一致）。

**v4/v5 处置**（§2.3.2 已给全文）

1. P1 收窄为**中断时刻快照**：`PROVENANCE.json` 字段完整、中断时刻 `leg_dir_file_count == 0`、
   `interruptions/<slot>/leg-dir/` 的**副本**可重算为 0（除 0 字节 marker）、该中断尝试无 `raw.jsonl`、
   `created_at` 与首条审计 5 s 内互证。
2. **删除**三条：包内 `legs/<slot>/` 文件数 = 0、`git ls-files legs/<slot>/**` 为空、LEDGER 无该 slot 行。
3. 新增 **P1′**：LEDGER 恰好一行且 `rerun_index == meta.rerun_index`；`meta.rerun_index == len(void_attempts)`；
   `void_attempts` 不含 PMI（`end_utc ≤ created_at` 且终局 `start_utc ≥ created_at`）。
4. **机器后果**（§2.3.3 表）：PMI → 同槽位重跑 → 终局 = **允许路径**，**不得判 FAIL、不得产生 `NP-*`**；
   只有「中断快照自相矛盾」才记**既有** `NP-INSTRUMENT`，并受 R13-4（五项合取、每槽位 ≤1、每轮 ≤5）约束。
5. **禁止条款**（I13-6″，§2.3.1 + §7.0）：不得把 PMI 后正常重跑读成「证据伪造 ⇒ FAIL」。
6. **4 条合成用例**（T-PMI-1…4，§2.3.5），其中 T-PMI-4 是**回归用例**：中断快照与终局并存时不得 FAIL。

**负例**

| 测试 | 构造 | 期望 |
|---|---|---|
| **T-PMI-1** | 正常 PMI + 同槽位重跑（rev12 的真实形态） | 全过、`interruptions=1`、**无 NP、无 FAIL** |
| **T-PMI-2** | `leg_dir_file_count=1` | `NP-INSTRUMENT`（既有 id） |
| **T-PMI-3** | 删 `PROVENANCE.json` | `NP-INSTRUMENT` |
| **T-PMI-4** | 中断快照 + 终局 6 文件 + `rerun_index=0` + LEDGER 一行 | **不得 FAIL**；`GATE` 不变；`ATTRIBUTION` 不提 PMI |
| **T-PMI-5**（追加） | 中断之后登记一条 void attempt（`void_attempts[0].end_utc > created_at`） | `NP-INSTRUMENT`（P1′ 第 3 条） |

### 3.4 A13-4（U-4 / ITEM-2）：`supersedes_freeze_sha256` 取值错误

**v2 的事实**：v2 §7.4 写 `supersedes_freeze_sha256=2bdbda18…`，但该值是 **rev12 自己**指向 rev11 的
`supersedes` 值（`rev12/freeze.txt:15` = `2bdbda18…`；本轮复算 `rev11/freeze.txt` 的 sha256 正是
`2bdbda18…`）⇒ 按 v2 冻结会让 rev13 的身份链**跳过 rev12**。

**v4 现算（A13-4 第 1 条，本轮实测）**

```text
rev12/freeze.txt   sha256 = a21a250b0ca0474f254d50e0df112911c15d3d1354b9a5649d5442d0ac2cf8c0   140 行 / 11,706 B
rev12/freeze.json  sha256 = f70b59f4e2a2a48f5c752a43a93e74a34fe9b6f5ab681245cb91c31a5ea33e4e   251 行 / 11,454 B
```

与核验者记录（`a21a250b…` / `f70b59f4…`）**逐字一致**，无差异。

**v4/v5 处置**

1. `freeze.txt`：`supersedes_freeze_sha256 = a21a250b0ca0474f254d50e0df112911c15d3d1354b9a5649d5442d0ac2cf8c0`
   （按模板既有语义：指向**上一纪元的同名冻结件** `freeze.txt`）。
2. `freeze.json.supersedes`：同时写 `freeze_txt_sha256 = a21a250b…` 与 `freeze_json_sha256 = f70b59f4…`
   （与 rev12 的结构同形）。
3. 保留 `supersedes_freeze_commit = 068b66e20100697aa5250fac876071bed7241121`、
   `supersedes_package_commit = e1cf61d9e1529d454544fa26335dc8063e3ad35e`
   （本轮复核：`git show --stat e1cf61d9` = 恰好 `MANIFEST.sha256` / `freeze.json` / `freeze.txt` 三个文件，
   与 `identity_model=content_commit+package_commit` 一致）。
4. **新增冻结期机检 S24**（§9.4）：`freeze.txt` 的该字段必须等于 `<repo>/…/rev12/freeze.txt` 的现算
   sha256，`freeze.json.supersedes.freeze_txt_sha256` / `freeze_json_sha256` 同理；任一不等或文件缺失 ⇒
   `CheckerError`（fail-closed，**不产生 NP**）。

**负例**

| 测试 | 构造 | 期望 |
|---|---|---|
| **T-SUP1** | 把字段改回 `2bdbda18…` | S24 FAIL（`supersedes_freeze_sha256 != sha256(rev12/freeze.txt)`） |
| **T-SUP2** | 把 `supersedes_freeze_commit` 改成一个不存在的 40-hex | S24 FAIL（commit 不可解析） |
| **T-SUP3** | 删掉 `rev12/freeze.txt` 的读取路径（模拟缺失） | S24 FAIL（不得静默跳过） |

### 3.5 A13-5（U-5 / ITEM-3）：S13-1′ 的「下限 240」与 S15 的 24 块矛盾

**v2 的事实**：§2.3.2「480（下限 240、上限 480）」；§7.6 第 7 项「`derived_blocks == effective//20 == 24`」；
§2.3.7 T-B3d「240 合法（≥下限）但 `derived_blocks=12` 必须一致」。240 与 `== 24` 不能同时成立。

**v4/v5/v6 处置**：删除 240 下限、不采用 `{240,480}`；S13-1′ 的三条断言为
`effective_samples == 480` / `derived_blocks == 24` / `blocks == effective_samples // 20`；§2.4.5 的降级通道
**已整体撤回**（触发即**本设计作废**，不提供把 rev13 冻结在 `m=60` 的机检通道；见 §2.4.5 与 S21①/⑦）；
T-B3d 改为「240 与 60 都必须被拒」。（verify5-ITEM-1：v5 此处残留「§2.4.5 的降级只允许 m=60」，
与本节后半、§2.4.5 及 S21①/⑦ 的 `==480` 互斥；v6 清除。）

**保留的 `240` 清单（A13-5 第 3 条要求逐处说明；**这是分类，不是处数**）**

> **ITEM-3 的更正**：v3 写「v3 共 5 处」与「除上表外，v3 不保留任何 `240` 字样」——两句按字面都为假
> （v3 全文含 `240` 的行有 **53 行**；`grep -c 240` 可复现，见附录 C-10）。
> v4 改为：下表是**类别**，不是计数；并给出可判定的强断言「**判据性取值 0 处**」
> （即：没有任何条款把 240 写成合法的样本量）＋机检 **S21⑦**（见 §9.4）。

| # | 位置 | 性质 | 理由 |
|---:|---|---|---|
| 1 | `criteria.performance.gates.non_inferiority_latency.rule_b1.gate_sample_set`（A1 前缀） | 冻结散文「4 x 60 = 240」 | **逐字节不改**（R13-5 禁止改前缀）；由 S13-1′.c 声明其只描述 m=60 |
| 2 | `rule_b1.statistics.tm10`（A1 前缀） | 冻结散文「floor(0.10\*240)=24 … 中间 192」 | 同上；公式 `k=floor(0.10n)` 才是统计量判定式（`check.py:445-452`），该散文同时被 `G3.5` 静态锚（`check.py:2385-2391`） |
| 3 | `thresholds.derived_limits.tm10.note` | 冻结散文（`thresholds.json` 逐字节不变） | 同上 |
| 4 | §5.2 的 m=240 行（**v4 的诊断行**） | 设计文档里的功率对照 | **明确标注**「诊断参考行，不是允许配置」；本纪元只允许 480；本设计不提供降级通道（§2.4.5） |
| 5 | §3.5 与 §0.2 对 v2「下限 240」的**历史引用** | 变更记录 | 说明「删除了什么」所必需；不构成对 240 的授权 |
| 6 | 附录 C-3 / C-9 的复算输出、§5.2 的诊断表、`240 = 4 × 60` 这类**数值表达式** | 复算与诊断 | 不是配置、不被任何断言读取；S21⑦ 只扫**配置产物**（`effective_sizes.json`） |

**完备性声明（可判定的那一半）**：v4 全文**没有任何条款**把 `240` 写成合法样本量或合法 `blocks`；
`checks/effective_sizes.json` 中不得出现整数 `240`，且 `overrides[*].effective_value == 480`
（**S21⑦**，见 §9.4；v4 曾写 `∈ {480, 60}`，与 §2.4.5「删除 override」及 S21① 的 `==480` 互斥 ——
v4 核验报告 ITEM-1，v5 改为**单值**）。`aggregate.py:72` 的**值字符串**改写见 §3.2 的 C 表。

### 3.6 A13-6（U-6）：24 块实测 `sd_log` **不作冻结前置**

**v4/v5 处置**（三处，全部为披露，不改任何门槛）

1. **不**把「Gate 0-B1 24 块实测 `sd_log`」列为冻结前置；**不**改任何功率门槛。
2. §0.5(2) 与 §7.0 **两处**逐字写明：两组概率是「基于 rev12 3 块窗口的输入外推的推导值，未在 24 块形状下
   重测；24 块真实 `sd_log` 不同则实际功效不同，但判决阈值不变」。
3. **报告不得**把推导值写成实测值：P13-4′ 增加禁写句式「`sd_log` 实测为 0.0462」（若写，必须写
   「外推值 0.0462」）；`revision_11.b1_power_v13.power_model.measured` 必须为 `false`，
   `extrapolated_from` 必须写 `"rev12 3-block window (m=60)"`。
4. Gate 0-B1 的 24 块重采仍是冻结前置（A13-2 第 4 条），但用途**只有**机制核验（停顿数 23 +
   producer 派生正确），**不是功率输入**。

**负例**

| 测试 | 构造 | 期望 |
|---|---|---|
| **T-A6a** | 把 `power_model.measured` 改成 `true` | S23 FAIL（与冻结常量不符） |
| **T-A6b** | 从 §7.0 删掉「未在 24 块形状下重测」 | S23 的文档子串断言 FAIL（该句是 H-decisions 的必备子串） |

### 3.7 A13-7（ITEM-1）：T-B5b「回放 (a)(b)」不可执行

**v2 的事实**：§2.5.4 T-B5b 写「回放 B13-3′ 的 **(a)(b)**，恰好 20 腿红」。rev12 的 probe 样本字段
**只有** `{status, bytes, masked_sha256}`（84/84 腿，本轮复核），**没有** `masked_bytes` /
`span_count` / `span_keys` / `mask_spec_id` ⇒ (b)(c)(d)(e) 在 rev12 产物上**不可回放**。

**v4/v5 处置**

1. T-B5b 的声明改为「**回放 (a) + 锚键**」：用 rev12 记录的 probe 样本与每 key 的 raw 参考值，
   只判 `masked_sha256 == ref.sha`（(a)）以及 `anchor_key` 可解析；复算结果 **20 腿红（12 protobuf + 8 W1）、
   64 腿绿**（本轮复核，附录 C-5）。
2. 说明 (b)(c)(d)(e) 所需字段在 rev12 产物中**不存在**，只能在 rev13 的新 probe 上判；
3. **新增负向测试 T-B5g**：把回放器配置成同时判 (a)(b)，在 rev12 产物上运行必须抛
   `ReplayNotAvailable("masked_bytes absent")`（或等价异常），并让调用方把该腿判为
   **不可判定 ⇒ 红**；**不得**因字段缺失而静默退化为 PASS。断言三条：
   (i) 异常类型/消息匹配；(ii) 该腿的判定为 `bad`（不是 `ok`）；(iii) 整体回放结果**不等于**全绿。

**负例**

| 测试 | 构造 | 期望 |
|---|---|---|
| **T-B5b** | rev12 的 84 腿 probe + raw 参考值，只判 (a) + 锚键 | 恰好 **20 红 / 64 绿** |
| **T-B5g** | 同上，但回放器启用 (b) | 抛 `ReplayNotAvailable`；该腿判红；整体非全绿 |

### 3.8 A13-8（ITEM-4）：§1.3(a) 去重个数把每腿值混入 key 级表

**v2 的事实**：v2 §1.3(a) 的表头是「probe 采样里 `masked_sha256` 的去重个数」，F1pb 填 **3**，
但同行其它 key 填 1，表被读成 key 级 ⇒ 与事实（12 腿键级 36）不符。

**v4/v5 处置**：§1.3(a) 的表拆成两列（「每腿」与「按 key 计」），脚注给出定义（每腿内去重 vs 跨腿相加）；
F1pb = 每腿 3、键级 36，其余每腿 1；合计 108。**不得**把每腿值填进键级列。机检：附录 C-5 的复算输出
（每腿 distinct 列表 + 键级 sum）。

### 3.9 A13-9（ITEM-5）：身份表未给裁决件 sha

**v4/v5 处置**：§1.1 的三裁决行给出 `69` 换行 / `5,167 B` / `2eff0acf…`（主裁决）、`52 / 4,561 / 4726b63d…`
（d1-d5）、`169 / 15,445 / 194ac359…`（v2verify）。本轮现算与记录一致（附录 C-1）。
机检：§9.4 的 S24 附带断言「身份表里出现的每个 sha256/行/字节都等于现算值」（对三份裁决 + rev12
的 7 个冻结件；任一处不符 ⇒ CheckerError）。

### 3.10 A13-10（ITEM-6）：§2.3.5 失败模式表的 Gate 0 报文写反

**v2 的事实**：v2 §2.3.5 写「Gate 0-B1 红「23 pauses observed, expected 2」」；实际 `check.py:1345-1346`
是

```python
problems.append("%s: %d pauses observed, expected %d"
                % (name, len(observed), want_blocks - 1))
```

⇒ 2 个停顿 / 期望 23 时的报文是 `<name>: 2 pauses observed, expected 23`。

**v4/v5 处置**

1. §2.4.4 的报文改为 `<run>: 2 pauses observed, expected 23`，并**逐字**给出格式串
   `"%s: %d pauses observed, expected %d"`（`check.py:1345-1346`）。
2. 同时标注 **G2.15 的报文不同**：`"%s: %d pause(s) observed, expected %d"`（`check.py:5219-5220`，
   带 `(s)`），避免实现者「统一」成一种而破坏既有输出。
3. **新增冻结检查（S21 的 `GATE0_B1_PAUSE_FMT`）**：设计中的期望报文常量必须等于**脚本实际格式**——
   不是对手写文本。实现方式（三条，任一失败即 S21 FAIL）：
   - (i) 用 fixture 构造 2 个停顿 + `effective_blocks=24` 的 Gate 0-B1 树，直接调用
     `gate0_frame_check(src, ev_dir, legs_dir, "b1")`，断言其 evidence 里出现的子串**逐字**等于
     `GATE0_B1_PAUSE_FMT % (name, 2, 23)`；
   - (ii) 断言 `legs/_gate0-b1-run{1,2,3}/run.json` 的 `pacing.pause_observed` 长度为
     `BLOCKS - 1 == 23`（**在证据侧**断言，不是在 `gate0_b1.py` 的源码侧；见下 §9.4 S21⑤ 的改写）；
   - (iii) 断言 `check.py` 源码里该格式串的出现次数为 1（防止出现第二份不一致的措辞）。
   > 「与 `gate0_b1.py` 的输出格式逐字一致」的实现口径：`gate0_b1.py` 自己**不打印**该报文，它打印
   > `{"runs":[…,"pauses": N,…]}`；真正产生报文的是 `check.py` 的 Gate 0 检查。S21 因此**同时**对拍
   > 「producer 侧的 `pauses` 计数」与「consumer 侧的格式串渲染」——这正是「不得只对手写文本」的要求。
   >
   > **ITEM-2 的更正**：v3 引用的行号全部偏移（`check.py:1340-1343` / `1341-1342` 实为 **1345-1346**；
   > `check.py:5212-5213` 实为 **5219-5220**）。复算：`grep -n 'pauses observed, expected'` →
   > `1345`；`grep -n 'pause(s) observed, expected'` → `5219`。S21 的设计以**渲染**为准、不依赖行号，
   > 故该偏差不阻断实现；v4 已改正全部三处引用。

**负例**：T-M1——把 `check.py` 的格式串改成 `"%d pauses observed, expected %d"`（去掉 `%s: `）
⇒ S21 的第 (i) 条渲染不符 ⇒ FAIL。

### 3.11 A13-11（ITEM-7）：`mask_declared`「逐字等于 criteria」不精确

**v2 的事实**：criteria 的 `masked_keys` 是**对象数组**（`{key, value_kind, replacement_bytes}`，
顺序 `query_duration_ms / last_insert_rowid / baton`）；probe 现有的 `masked_fields` 是**字符串列表**
且顺序不同（`query_duration_ms, baton, last_insert_rowid`，72 腿）或空（12 腿）⇒「逐字等于」不可实现。

**v4/v5 处置**：§2.1 B13-2′ 给出**规范形**与比较规则（键名集合相等 + 每键 `value_kind`/`replacement_bytes`
逐字节相等 + 忽略顺序 + **禁止字符串直比**）；probe 必须记录完整的规范形对象数组（不只是名字）。
机检：S25 断言 `probe_spec.mask_declared.<codec>` 的规范形等于 criteria 的冻结集合（按规则比较，不按字符串）；
G5.12 用同一函数比较每条腿的 `payload_probe.mask_declared`。

**负例**

| 测试 | 构造 | 期望 |
|---|---|---|
| **T-B5d** | `mask_declared=[]`（rev12 protobuf 的实际形态） | G5.12 红（键名集合不等） |
| **T-B5d2** | 键名集合相同但把 `baton` 的 `replacement_bytes` 改成 `"<M>"` | 红（逐字节不等） |
| **T-B5d3** | 顺序换成 `baton / last_insert_rowid / query_duration_ms`，其余相同 | **绿**（顺序不参与比较） |

### 3.12 A13-12（ITEM-8）：K13-5′ 是报告层证据权重规则

**v4/v5 处置**（§2.5 K13-5′ 已写死）

1. soak 标签仍 **FAIL**（与 rev12、`checker.json` 一致）；
2. 报告必须同时打印 `GATE` 与 `ATTRIBUTION` 两行（P13-5′），`ATTRIBUTION` 写「唯一越界单元为 C 臂
   E1 0.8969 / E3 0.8557」（本轮复算一致，§1.3(f)）；
3. **归属不得改变判决**（`GATE` 行来自 `checker.json`，`ATTRIBUTION` 只是渲染）；
4. **零新增 `NP-*`**（R-3）。
5. **该字面量是无条件的**：v3 的附录 E-3 曾把它改成「条件常量」（只在算出的归属等于 rev12 形态时才逐字
   出现），属未请求的解释性细化（核验报告 ITEM-8），v4 已撤回；实际单元不同时**另起一行**打印，不改写本行。

**负例**：T-S1——构造 C 臂 E1=0.88/E3=0.86、F 臂全 ≥0.90 的 fixture ⇒ `GATE soak = FAIL`、
`ATTRIBUTION` 指名 C 臂与 `single_leg_driver`，且 `label` **不是** `NOT_PROVEN`。

### 3.13 A13-13（ITEM-9）：soak MC 数字不可唯一复现

**v4/v5 处置**：`revision_11.soak_power_v13`（K13-5′ 第 2 条）与 §5.5 内嵌该表时**必须**附
「**配方未唯一化**」并给区间 `0.686/0.754`（零效应两轮非 PASS）与 `0.707/0.724`（δ=0.90 单轮检出），
来源写 `v1 §3.2.2 的 MC` / `v1 核验报告 §4.3 与 I-6 的独立 MC`；**不得**宣称唯一可复现。
报告若引用，必须写区间 + 「配方未唯一化」，不得写点值。

**负例**：T-A13a——把 K13-5′ 里的 `0.69–0.75` 改成 `0.686`（点值）⇒ S23 的文档子串断言 FAIL
（要求区间串存在，且不允许出现「唯一可复现」字样）。

### 3.14 A13-14…A13-17 的处置

| 编号 | 处置 |
|---|---|
| **A13-14** | 确认：核验者记录的**唯一**放宽项 `m 60→480` 已披露且由 R13-5/R13-7 授权，属授权内的收紧（双向披露见 §0.5）；v4 **未新增**任何放宽。见 §0.5(3) 与 §4。 |
| **A13-15** | §10 给出冻结前置总清单（逐项可机检）+ 三项不变式的本轮复算（§10.2）。 |
| **A13-16** | §9.6 规定由**全新独立 verifier** 核验；不得引用本裁决或 v2 报告作为通过前提；逐条复算 A13-1…A13-13 并单列未落实项；报告首部五字段；复算 §10.2 三项不变式。 |
| **A13-17** | §0.6 的范围闸门；超出项只能在**附录 D**，且标注「未获授权、不得随 v7 冻结」。 |

---

## §4 判决可达性自审表（每一处可能改变标签或合入路径的地方）

> 「合入路径」= `MERGE_ALLOWED`（只有 `("PASS", [])` 才为真）。
> 结论列：**不存在**（v4 删除）/ **存在·授权** / **存在·收紧** / **存在·需确认**。

| # | 位置 | 改动前的标签/路径 | v4 后 | 属授权范围？ |
|---:|---|---|---|---|
| 1 | v2 §2.4 S13-3 `NP-FRAME` | FAIL → `NOT_PROVEN(NP-FRAME)` | **不存在** | 删除（R13-1） |
| 2 | v2 §2.4 S13-3 出框重测 8 槽位 | 改变该轮样本集合 | **不存在** | 删除（R13-1/R13-10） |
| 3 | v2 §2.4.3「把 `NP_FRAME` 加入 reason_priority」 | 需改 A1 前缀 | **不存在** | 删除（B-1） |
| 4 | v2 §2.5 K13-3 | soak FAIL → `NP-INSTRUMENT` | **不存在**（标签仍 FAIL） | 删除（R13-3） |
| 5 | v2 §2.5 K13-4 | 判决样本 4→8 腿 | **不存在** | 删除（R13-2） |
| 6 | v2 §2.5.5 R-2.5.b | 交换性差 → `NP-INSTRUMENT` | **不存在** | 删除（无授权） |
| 7 | B1 有效样本 60→480 | 零效应 PASS 0.286→0.977；power@1.20 0.747→0.970；δ=1.10 恒 50% | **存在·双向** | R13-5/R13-7（双向披露见 §0.5/§5.3） |
| 8 | PMI 超限/自相矛盾 ⇒ `NP-INSTRUMENT` | 某槽位「没跑」→ NP 而非 VOID | **存在·授权** | R13-4(2)/A13-3(4)；只关闭合入、永不 PASS |
| 9 | PMI 合法路径（PMI→重跑→终局） | v2 的 P1 会把它判 FAIL 或伪造 | **存在·纠正** | A13-3：**允许路径，不得 FAIL、不得 NP** |
| 10 | 新 G5.12（新 G5 项） | 新增 FAIL 来源（G5 FAIL ⇒ campaign FAIL） | **存在·收紧** | A.1（R13-6 接受） |
| 11 | 期望 span 表修正 | 移除 20 腿的结构性假红 | **存在·修复** | 不是放宽：每项仍被 execute/step 数约束 |
| 12 | B13-5′.a H1 `duration=0` | 对 A1 的 cursor 条款做**解释** | **存在·需确认** | 继承 rev10 实现 + 160/160 实测（§7 F-5） |
| 13 | E13-4′ | 修掉「合法历史恒假」 | **存在·收紧**（按非空 blob 相等，两向都堵） | A.2 |
| 14 | E13-1 联合键 | rev11 的 84 条被误吸 → 被点名排除 | **存在·收紧** | A.2 |
| 15 | E13-5′ 缺 freeze ⇒ `NP-INSTRUMENT` | 阻止「退化为旧键」的假 PASS | **存在·收紧** | A.2 |
| 16 | G8.2/G8.3 | 报告不可复现/含裸数字 ⇒ `NP-REPORTING`（只在硬 FAIL 之后） | **存在·收紧** | A.6 |
| 17 | P5′ 删 `interrupted_utc` 等值 | 声明的约束变弱（只保留下界与顺序） | **存在·需确认** | R13-4(1)/R13-8；无落盘对照物（§7 F-4） |
| 18 | `SIZE_KEYS` 3→1 键 | 允许上调的面变窄 | **不存在**（收紧） | 核验附注 |
| 19 | `byte_invariant.*.scope` 增补 X1L/X1S | 20 腿从「无断言」变为「有断言」 | **存在·收紧** | A.1 |
| 20 | 锚等式 (a)…(e) | 新增 FAIL 来源 | **存在·收紧** | A.1 |
| 21 | T-B1c：OUT 轮不再「永不 PASS」 | OUT 轮的 PASS 从「不可能」变为「按冻结规则」 | **存在·授权** | R13-1 直接要求；v1 的「永不 PASS」是未获批变更 |
| 22 | **`gate0_b1.py` 改为派生** | 冻结期 Gate 0 从「必红」变为「可过」 | **存在·修复** | A13-2：不修则无法冻结；不改任何阈值 |
| 23 | **S13-1′.c 的散文失效声明** | 三处冻结散文不再被判为限制 | **存在·需确认**（披露类） | 只声明描述范围，字面量零改动（§7 F-13）；`G3.5` 静态锚仍绿 |
| 24 | **PMI 允许路径不再 FAIL** | 一次良性外部中断不再把 campaign 判 FAIL | **存在·纠正** | A13-3(4) 逐字要求 |

**结论**：v4 下**没有任何未经授权的新增放宽**。唯一在「合入方向」变宽的是第 7 行（m↑），由 R13-5/R13-7
授权并双向披露；第 8/9/17/21/22/23/24 行属裁决明确要求的仪器/记录层处置，均**不产生 PASS**、**不改阈值**；
第 12 行是对冻结文本的一处**解释**（继承 rev10 实现），必须在冻结前获协调者确认（§7 F-5），
否则只能按字面执行并接受 H1 8/8 结构性 FAIL——二者都**不放宽**任何断言。

## §5 功效与样本量

> 本节所有 B1 数字都是**本轮复算**（纯 Python `math.erf`，无第三方库；命令与输出见附录 C-3）。
> soak 的数字是**引用**（两套未唯一化的 MC），其前提（腿间异质占主导）由本轮用 16 条真实腿的 E1 复算（§1.3(f)）。

### 5.1 B1 的模型与**输入**（A13-1 第 5 条 / A13-6 要求给全输入）

```text
输入（全部写进 revision_11.b1_power_v13.power_model，S23 用它们重算）：
  CV_leg(60)      = 0.168           # rev12 三块窗口（m=60）腿级 tm10 的合并腿内 CV（设计输入；
                                    # 本轮独立复算的 pooled-within-arm 值为 0.1706，见 §5.4 敏感性）
  k               = 4               # 每臂每轮腿数（冻结）
  inflation       = 1.10            # bootstrap 只有 4 个 cluster ⇒ 实测 sd_log 比理论高 10–15%，取保守端
  alpha           = 0.05            # 两种用法，不可混：区间用双侧 ⇒ z = 1.96；
                                    # 尾率条款用**单侧** Fisher ⇒ z = 1.6449
  power_target    = 0.80            # ⇒ z = 0.8416（仅用于 MDE 与尾率 power 列）
  m_frozen        = 60              # rev12
  m_effective     = 480             # rev13（唯一允许值）
  gate            = b1_tm10_ceiling = 1.1（FAIL 线）、b1_ci_upper = 1.2（CI 上界条款）

派生：
  CV_leg(n)  = CV_leg(60) · sqrt(60/n)
  CV_arm(n)  = CV_leg(n) / sqrt(k)
  sd_log(n)  = sqrt(2) · CV_arm(n) · inflation
             ⇒ sd_log(60)  = 0.1307
             ⇒ sd_log(480) = 0.0462        # 外推值，不是 24 块实测（A13-6）

判定概率（点估计 + 固定边距）：
  P(FAIL | 真实比值 δ) = 1 − Φ( (ln 1.10 − ln δ) / sd_log )
  P(PASS | δ)          ≈ Φ( min( ln 1.10 , ln 1.20 − 1.96·sd_log ) / sd_log )
  P(NP-EFFICACY | δ)   = 1 − P(FAIL) − P(PASS)
  两轮（R1 与 R2 独立）——两条公式**不同**，不得混用：
    P(PASS 两轮) = P(PASS 单轮)^2                 # 两轮都 PASS 才算 PASS（交集）
    P(FAIL 两轮) = 1 − (1 − P(FAIL 单轮))^2       # 任一轮 FAIL 即 FAIL（并集）
    校验（m=60）：PASS 0.2861² = 0.0819；FAIL 1 − 0.7671² = 0.4115（与 §5.2 表逐位一致）
  舍入规则 = 四舍五入到 3 位小数
  （0.0819 → 0.082、0.9536 → 0.954；v1/v2 写 0.081 是截断，不是舍入）
  CI 条款可满足性：exp(1.96·sd_log) ≤ 1.20

尾率条款（与冻结的单侧 Fisher 一致；基线 p_C = 129/480 = 0.2687）：
  n_arm = m × k（每臂每轮计时样本数）
  se0 = sqrt(2·p0·(1−p0)/n_arm)                      # 零假设下的合并 se
  se1 = sqrt((p0(1−p0) + p1(1−p1))/n_arm)，p1 = p0 + d
  MDE(80%) = (z_{0.95} + z_{0.80}) · se0 = (1.6449 + 0.8416) · se0
  power(d) ≈ Φ( (d − z_{0.95}·se0) / se1 )
```

> **ITEM-5 的更正（两轮公式）**：v3 只写「两轮（R1 与 R2 独立）：P(单轮事件)^2」，与该文自己的 §5.2 表
> 矛盾——表里 `P(FAIL|δ=1)` 的两轮列是**并集**（`1-(1-p)²`，m=60 时 0.4115），只有 `P(PASS)` 的两轮列是
> 乘积（0.0819）。v4 显式写出两条不同的公式并给出 m=60 的数值校验；`S23②` 的「含两轮」因此**不再有歧义**
> （逐列按上表两条公式重算）。

**关键性质（必须进判据）**：`δ = 1.10` 时 `ln 1.10 − ln 1.10 = 0` ⇒ `P(FAIL) = 0.50`，**与样本量无关**。
这是「点估计 + 固定边距」判据的**定义性后果**，rev13 **不能**通过加样本把边界判决变确定。

### 5.2 表（本轮复算；m=240 与 m=120 是**诊断参考行，不是允许配置**）

| m | sd_log | **P(FAIL\|δ=1)** 单轮 / 两轮 | **P(PASS\|δ=1)** 单轮 / 两轮 | power@1.15 | power@1.20 | power@1.30 | `exp(1.96·sd_log)`（CI 条款，门槛 1.20） |
|---:|---:|---|---|---|---|---|---|---|
| **60（rev12）** | 0.1307 | **0.2329 / 0.4115** | **0.2861 / 0.0819** | 0.633 | 0.747 | 0.899 | **1.2919 ⇒ 不可满足** |
| 120（诊断行） | 0.0924 | 0.1512 / 0.2795 | 0.5053 / 0.2553 | 0.685 | 0.827 | 0.965 | 1.1985 ⇒ 临界 |
| 240（诊断行） | 0.0653 | 0.0723 / 0.1394 | 0.7969 / 0.6350 | 0.752 | 0.909 | 0.995 | 1.1366 |
| **480（v4 采用；唯一允许）** | 0.0462 | **0.0196 / 0.0387** | **0.9765 / 0.9536** | 0.832 | **0.970** | 1.000 | 1.0948 |

> **诊断行的用途**：只用于说明「为什么必须 480 而不是中间值」以及 F-9 的历史。**本纪元只允许 480**；
> 本设计不提供降级通道（§2.4.5；v5 撤回 v4 的降级常量组）。这两行只是**诊断**，**不得**读成可选配置（A13-5）。

尾率条款（`tail_rate(F) − tail_rate(C) ≥ +5pp` 且单侧 Fisher `p<0.05`；基线 `p_C=129/480=0.2687`）：

| m | n/臂/轮 | MDE(80%) | power @ +5pp | power @ +6.67pp（rev12 实测 Δ） |
|---:|---:|---:|---:|---:|
| 60 | 240 | 10.06pp | 0.345 | **0.501** |
| 240（诊断行） | 960 | 5.03pp | 0.790 | 0.945 |
| 480 | 1,920 | 3.56pp | 0.964 | 0.998 |

### 5.3 双向披露（S13-5′ / D13-1 的正文）

m 从 60 到 480 **不是单向收紧**：

- **收紧方向**：`δ=1.20` 的检出 0.747→0.970；零效应的误判 0.233→0.020（两轮 0.412→0.039）；
  尾率可测的最小效应 10.1pp→3.6pp。
- **变宽方向**：零效应下的 **PASS** 从 0.286 升到 0.977（两轮 0.082→0.954）——因为 m=60 时 CI 上界条款
  （`exp(1.96×0.1307)=1.292 > 1.20`）**几乎必然触发**，门在「合格候选」上也只能给 `NP-EFFICACY`；
  m=480 时该条款变成可满足（1.095 < 1.20），合入通道从「事实上不可通行」变为「可通行」。
- **因此唯一诚实的表述**：m=480 修的是**判据的可操作性**（原参数下 CI 条款不可满足），它同时降低误判、
  提高检出，并让 PASS 变得可达。裁决用「收紧」概括了前两项，第三项必须并列披露。
- **三处一致**（D13-1）：S13-5′（判据）、P13-6′③（报告首页，冻结行）、H-decisions §8.0（R13-7 条目）。

### 5.4 A13-6：外推性质与敏感性（不作冻结前置）

1. 上述 `sd_log(480)=0.0462` 与两组概率**都是外推推导值**：输入来自 rev12 的 **3 块窗口**（m=60），
   按 §5.1 的 `sqrt(60/n)` 模型放大到 480，并乘 1.10 的 bootstrap 放大因子。**未在 24 块形状下重测。**
2. **不作冻结前置**、**不改任何功率门槛**。Gate 0-B1 的 24 块重采只做机制核验（停顿数 23 +
   producer 派生），**不是功率输入**。
3. **敏感性（本轮现算，仅供披露；不改变冻结常量）**：

| CV 输入 | 来源 | sd_log(480) | 零效应 PASS | power@1.20 |
|---|---:|---:|---:|---:|
| **0.168**（采用） | v1 §3.1.1 记录的实测值（rev12 三块窗口） | 0.0462 | **0.9765** | **0.9702** |
| 0.1706 | 本轮用 rev12 raw 复算的 pooled-within-arm CV | 0.0469 | 0.9730 | 0.9682 |
| 0.1909 | 本轮复算的「全腿合并」CV（把两臂与两轮混在一起，**口径偏宽**） | 0.0525 | 0.9349 | 0.9513 |

⇒ 三种输入下「零效应 PASS ≈0.93–0.98、power@1.20 ≈0.95–0.97」的**方向与量级不变**；冻结字符串采用
0.168 是为了与 A13-1 的冻结格式逐位一致。若 24 块实测 `sd_log` 落在更宽的区间，**判决阈值仍不变**，
但报告必须按 §2.4.1 S13-5′ 的口径说明「实际功效会不同」。

### 5.5 soak（引用 + 前提复算；A13-12 / A13-13）

| 量 | 值 | 来源 |
|---|---|---|
| per-leg E1 sd | **0.2398**（16 腿，本轮聚合口径 `ddof=1`）；0.2321（总体 sd，`ddof=0`） | **本轮复算**（附录 C-4）；两者是同一分布的不同定义，均正确 |
| 腿内客户端抽样 SE 中位 | 0.0135 | 引用 v1 §1.3(d)（本轮未复算） |
| ⇒ 腿间真实异质占比 | ≈99.7% | 1 − 0.0135²/0.2398² ≈ 0.9968 |
| 零效应「两轮非 PASS」 | **0.686**（v1 MC）/ **0.754**（v1 核验的独立 MC） | 引用；**配方未唯一化**，披露为区间 **0.69–0.75** |
| δ=0.90 的单轮检出 | **0.707**（v1 MC）/ **0.724**（独立 MC） | 引用；区间 **0.71–0.72** |
| δ=0.95 的单轮检出 | 0.560（v1） | 引用 |
| rev12 的实测越界单元 | r2 C 臂 **E1=0.8969**、**E3=0.8557**；F 臂四估计量全 ≥0.90 | **本轮复算**（§1.3(f)） |
| R_round（Σreq/Σwall） | r1 **1.0820**、r2 **1.1968** | **本轮复算** |

⇒ **soak 加样本/腿无效**（E1 只用每客户端首/尾 80 条）；**加腿**是唯一结构性手段，而 `legs_order`
冻结 ⇒ rev13 只能披露（K13-5′），不能修（§7 F-1）。**「配方未唯一化」必须在 `revision_11` 内嵌处出现**
（A13-13），且报告不得宣称唯一可复现。

### 5.6 成本

- B1：`m=480` ⇒ 24 块 × 20 样本 ≈ 12 s 计时 + 23 × 2.0 s ≈ 46 s 停顿 ≈ **58 s/腿**；16 腿 **+14 min**
  （rev12 为 ≈5.5 s/腿：1.5 s 计时 + 2×2.0 s 停顿）。
- Gate 0-B1 重采 3 条腿 ≈ **3 min**（24 块）。
- soak：零新增（判决流程不变）。

## §6 冻结身份链（E）

### 6.1 v7 改动/不动的文件与字节区间（**含 A13-2 的三处登记之一**；v7 相对 v6 未改本表任何一行）

| 文件 | 动作 | 字节区间 / 说明 |
|---|---|---|
| `rev13/criteria.json` | **只在尾部追加** `revision_11` | `[0,424455)` **零字节改动**；`revision_10` 整段**零字节改动**；在 `revision_10` 的收尾 `\n  }\n` 之后、根 `}` 之前插入 `,\n  "revision_11": { … }\n`；文件仍以 `\n}\n` 结尾、2 空格缩进、`json.loads` 成功、最后一个顶层键是 `revision_11` |
| `rev13/thresholds.json` / `checks/thresholds.json` | **逐字节不变** | `bf17e9a5…` / 726 行 / 26,162 B |
| `rev13/legs/plan.txt` | **逐字节不变** | `d8f35529…` / 86 行 / 3,663 B；端口 25000–25083 |
| `rev13/checks/second_impl.py` | **逐字节不变** | `591ff644…` / 482 行 |
| `rev13/legs/scripts/harness/**` | **逐字节不变** | S8：7 个模块与源仓库逐字节相同（含 `hrana.py 38a87200…`、`runner.py 20ae53c5…`） |
| `rev13/checks/check.py` | 改 | G5.12、E13-4′、联合键、有效视图（C1…C7 + G2.3b）、**新增 `GATE0_B1_PAUSE_FMT` 常量**（值 `"%s: %d pauses observed, expected %d"`；消费者 `gate0_frame_check` 与 S21④；`freeze.txt` 只写它的 sha256；缺失/改名 ⇒ `CheckerError`（fail-closed））、`frame` 诊断、PMI 的 P1/P1′ 与 `phase_d(instrument_reasons)`、T-B*/T-S*/T-PMI*/T-M1/T-D1 自测 |
| `rev13/legs/scripts/legrun.py` | 改 | `payload_probe` 重写（B13-0…B13-3′）；`SAMPLES` 读 effective；删除死常量 `B1_PACING_BLOCKS` |
| **`rev13/legs/scripts/gate0_b1.py`** | 改（**Gate 0-B1 producer**） | `SAMPLES, BLOCKS = leglib.effective_b1()`；`BLOCK_SAMPLES=20`/`BLOCK_PAUSE_SECONDS=2.0` 保留；`run.json.pacing` 与 `blocks[]` 随派生；`range(BLOCKS)` = 24 |
| `rev13/legs/scripts/check_invariants.py` | 改 | `EXPECTED_SAMPLES` 的 B1 读 effective |
| `rev13/legs/scripts/leglib.py` | 改 | 新增 `effective_b1()`（唯一派生点，fail-closed） |
| `rev13/legs/scripts/aggregate.py` | 改（仅报告侧） | `byte_identity` 增 `masked_bytes`/`span` 透传；`soak_attribution`；`B1_BY_KEY` 的**值字符串**去掉「4 x 60 = 240」（S21⑥）；**不得**新增 reason/gate 映射 |
| `rev13/legs/scripts/make_report.py` + `templates/campaign-report.template.md` | 改/新建 | P13-1′…P13-6′；③ 为**唯一**的冻结行常量（无降级形态） |
| `rev13/checks/effective_sizes.json` | **新建** | §2.4.3 |
| `rev13/checks/literal_consumers.json` | **新建** | §3.2 的**唯一**允许清单（`dedup_key="file:line"`；基线 34 站点 / 41 命中；改动后 **30 站点 / 37 命中**；`per_file_token_multiset` 内容钉；fail-closed 审计的输入） |
| `rev13/checks/probe_spec.json` | **新建** | §2.1（8 项 + `mask_declared` 规范形 + `anchor_key` + `expected_spans`） |
| `rev13/checks/frame_spec.json` | **新建** | §2.4.2 F13-3 |
| `rev13/checks/power_disclosure.json` | **新建** | D13-1 的**唯一**常量载体（`P13_6_LINE`、两组概率、`power_model` 输入、`R13_7_SENTENCE`；**不含**任何降级常量） |
| `rev13/checks/dryrun-expectations.json` | 改 | 增 `G5.12`、`G2.3b`、`prior_epoch_same_criteria`、`path_touch`、`b1_effective_samples/blocks` |
| `rev13/checks/fixtures/make_campaign_rev13.py` | **新建**（由 rev12 派生） | 480 样本 / 24 块；G5.12 的 8 个 key 齐全 |
| `rev13/checks/fixtures/v18/**` | 新增用例 | G5.12 / G6.21（PMI）形状 |
| `rev13/scripts/selfcheck.py` | 改 | S10 → `revision_11`；S11 的 `criteria_revision` 10→11；**新增 S21–S25**（不占用 S15–S20） |
| `rev13/scripts/make_rev13_freeze.py` | **新建** | 由 `make_rev12_freeze.py` 派生：定位 `"revision_11":` 行、校验 `criteria["revision_11"]["revision"]`、重建 MANIFEST/check-pins/freeze.txt/freeze.json |
| `rev13/scripts/gate0_byte_three_way.py` | **新建** | B13-4′ 的三方对拍 + body 存档 |
| `rev13/interruptions/**` | 新建（按需） | I13-5′；进 MANIFEST（`.empty-dir-marker` 例外见 §2.3.2） |
| `rev13/H-decisions.md` | **新建** | 裁决逐字件（§7.0）+ PMI + R-2.4.b 更正 + 冲突 5 + **R13-7 双向概率条目** |
| `rev13/protocol.md`、`README.md`、`gate0.md`、`adversarial.md`、`deviations.md`、`MANIFEST.sha256`、`freeze.json`、`freeze.txt`、`checks/check-pins.json` | 新建/重建 | 见 §6.3、§6.4 |
| `rev12/**`、`rev12-run/**` | **零字节改动** | R-8 |

### 6.2 `criteria.json` 的追加策略与 `revision_11` 的自述要求

1. 顶层键顺序：`… revision_9, revision_10, revision_11`；`revision_11` 必须**最后一个**。
2. `revision_11.revision = 11`、`epoch = "r84-rev13"`、`supersedes_revision = 10`。
3. **不得**在 `revision_11` 里以**被引号完整包裹**的形式出现任何阈值键名（S10 的 `literal_hits`，
   判据为 `'"%s"' % name in json.dumps(block)`；`performance.thresholds` 的 40 个键全部在内，
   **包括 `b1_samples_per_leg`**）⇒ 有效样本量**只**写在 `checks/effective_sizes.json`；正文提及一律用
   「第 2422–2461 行 / 第 30 项」定位。（`"blocks"` 不是阈值键，可以出现在文本里。）
4. `revision_11` 必须自述：本修订**零新增 `NP-*`**、**零标签归属改动**、**零样本集合改动**、
   **唯一的上调是 B1 每腿有效样本（60→480，由 `b1_60_floor` 授权）**、**其余全是仪器/报告层**。
5. `revision_11.conflicts[]` 必须是 **5 条**（v1 的 4 条 + cursor duration），每条
   `{id, criteria_quote, implementation, disposition}`。
6. `revision_11.H_decisions_ref = "H-decisions.md"`。
7. `revision_11.b1_power_v13` 必须含 `power_model`（§5.1 的**全部输入**）、`two_way`（两组概率的
   三位小数字符串）、`power_disclosure_ref = "checks/power_disclosure.json"`、`measured: false`、
   `extrapolated_from: "rev12 3-block window (m=60)"`。
8. `revision_11.soak_power_v13` 必须含 K13-5′ 的**区间**与「**配方未唯一化**」字样，且不得出现
   「唯一可复现」。

> **S23 的常量载体（`checks/power_disclosure.json`）只含**一组**常量**（v5；v4 核验报告 ITEM-1 撤回了第二组）：
> - `P13_6_LINE`：§2.6 ③ 的**唯一**形态，逐字 `EFFECTIVE SIZES: b1_samples_per_leg 60→480 (blocks 3→24); POWER two-way: zero-effect PASS 0.286→0.977; power@1.20 0.747→0.970`，
>   125 字符 / 133 B / sha256 `caf293b4d1a73cd056dea86ea5af24a360f0b8245c7120ee285b0b9aef79b85b`（本轮现算）。
> - `R13_7_SENTENCE`：`该变更同时提高样本量与判决统计功效；不得表述为『仅收紧』。`（29 字符 / 87 B /
>   sha256 `0b6534263ca2dde0f94c5da1ccf96f3cb78b20b80a6a204a9f680ac768599d15`，本轮现算）。
> - **不存在第二组常量**：v4 的降级常量（123 字符 / 131 B / `d0e1ca6e…05fc5`）与其选择逻辑一并撤回。
>   机检是**面向产物**的：`power_disclosure.json` 的键集合不得含任何以 `_DOWNGRADE` 结尾的键
>   （`S23①` 断言），而不是对设计文本做 grep。

### 6.3 `check-pins.json` 的重绑清单

| pin | rev12 | v5 必须做的事 |
|---|---|---|
| `revision` | 12 | **13** |
| `epoch` | `r84-rev12` | **`r84-rev13`** |
| `criteria.sha256` / `.lines` / `.bytes` | rev12 值 | **重建后现算**（不得抄任何旧数字） |
| `criteria.prefix.{lines,bytes,sha256}` | `7263 / 424455 / cf1eb46a…` | **不变** |
| `thresholds` / `second_impl` / `legs.plan` | — | **不变** |
| `frozen_files["criteria.json"]` | rev12 值 | **更新** |
| **`freeze_identity_expected.merged_criteria`** | `f0fa8cf8… / 7357 / 432839` | **更新** |
| **`freeze_identity_expected.criteria_revision`** | `10` | **11** |
| `freeze_identity_expected.{epoch,revision,criteria_version}` | `r84-rev12 / 12 / r84-v10` | `r84-rev13 / 13 / r84-v11` |
| `freeze_identity_expected.prior_epoch_archives` | rev8/rev9 | 追加 rev12 的归档（若把 rev12 的 84 腿作为 prior epoch 引入，必须新建 `legs/_prior-epoch-r84-rev12/MANIFEST.sha256`；**若不做**，必须显式声明「rev12 的 84 腿不参与 rev13 的 epoch 普查」并给理由——**二选一，不得静默**） |
| 新增 pin：`effective_sizes` / `literal_consumers` / `probe_spec` / `frame_spec` / `power_disclosure` / `interruptions` / `gate0_byte_bodies` | — | 各 `{path, sha256, lines, bytes}` |
| `r83_criteria` pin | 存在 | **保留**（可用性见 §7 F-8） |

### 6.4 `freeze.txt` 的块格式（**A13-4 已纠正**）

```text
title: 本地租约撤销的决策关键子集（rev13：判据修订轮；三处双向披露 + Gate 0-B1 producer + PMI 重写）
kind: 判据修订轮（仪器修复 + NP 零新增 + B1 有效样本上调）
round=r84
epoch=r84-rev13
revision=13
criteria_revision=11
criteria_version=r84-v11
branch=<现算>
base_commit=<现算>
candidate_commit=<现算>
candidate_parent=<现算>
supersedes_revision=12
supersedes_freeze_sha256=a21a250b0ca0474f254d50e0df112911c15d3d1354b9a5649d5442d0ac2cf8c0
supersedes_freeze_commit=068b66e20100697aa5250fac876071bed7241121
supersedes_package_commit=e1cf61d9e1529d454544fa26335dc8063e3ad35e
supersedes_measurement_legs=0
# revision_reason: rev12 判 close-with-FAIL（B1/soak 真实 + G5.7/G6.17 仪器）；rev13 只修仪器与功效，重判据不重判历史。
frozen_at_utc=<现算，必须 <= 第一条腿的 start_utc>
freeze_commit=<现算>
package_commit=<第一条腿之前写入>
identity_model=content_commit+package_commit
freeze_tag_object=absent
criteria_sha256=<现算>
criteria_commit=<= freeze_commit>
freeze_tree=<现算>
protocol_sha256=<现算>
frozen_before_any_leg_of_epoch=true
frozen_before_any_r84_leg=false
measurement_legs_at_freeze=0
measurement_legs_at_freeze_prior_epochs=<现算；若 rev12 未归档则写 47 并注明「rev12 不计入」>
campaign_legs=84
criteria_lines=<现算>
criteria_bytes=<现算>
criteria_prefix_lines=7263
criteria_prefix_bytes=424455
criteria_prefix_sha256=cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e
criteria_threshold_lines=2422-2461
criteria_threshold_sha256=9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff
criteria_threshold_bytes=1246
np_reason_count=8
np_reason_set_unchanged=true
effective_sizes=checks/effective_sizes.json
effective_sizes_sha256=<现算>
effective_b1_samples_per_leg=480
effective_b1_blocks_per_leg=24
literal_consumers_sha256=<现算>
frame_spec=checks/frame_spec.json
frame_spec_sha256=<现算>
probe_spec=checks/probe_spec.json
probe_spec_sha256=<现算>
power_disclosure_sha256=<现算>
p13_6_line_sha256=caf293b4d1a73cd056dea86ea5af24a360f0b8245c7120ee285b0b9aef79b85b
h_decisions_sha256=<现算>
revision_10_unchanged=true
revision_11_is_last_key=true
ledger_append_only=true
legs_LEDGER_rows_at_freeze=0
gate0_b1_blocks=24
gate0_b1_expected_pauses=23
gate0_b1_pause_message_fmt_sha256=<该格式串的 sha256，单 token>
...（drivers/harness/gate0 与 rev12 同形的其余行）
<第二段：内容文件的 sha256/lines/bytes，一律现算>
```

> 注：`criteria_threshold_bytes=1246`（不是 1,240）。`freeze.txt` 的每个 `name=value` 必须是**单 token**
> （S11 断言 `value == value.split()[0]`）⇒ 含空格的格式串**不能**写进 `name=value` 行，只能写它的 sha256。
> 该格式串本身由 `check.py` 的**新增** `GATE0_B1_PAUSE_FMT` 常量承载（见 §6.1 的登记：值、消费者与缺失语义），S21 做渲染对拍。
> **没有降级形态的 `freeze.txt` 变体**（v4 核验报告 ITEM-1）：`effective_b1_samples_per_leg` 恒为 `480`、
> `effective_b1_blocks_per_leg` 恒为 `24`、`gate0_b1_blocks` 恒为 `24`、`gate0_b1_expected_pauses` 恒为 `23`；
> 触发 §2.4.5 即本设计作废，不存在「换一行 sha 继续冻结」的分支。

### 6.5 Gate 0 的继承与重采（冻结前置）

| Gate 0 | rev13 处置 | 理由 |
|---|---|---|
| **Gate 0-B1** | **必须用 §6.1 的派生 producer 重采 3 条腿（24 块 / 23 停顿）**；`C1` 期望 23；证据写 `gate0/b1/manifest.json` + `legs/_gate0-b1-run{1,2,3}/` | `blocks` 由 3→24；旧证据的停顿数=2 与新派生不符（§1.3(h)） |
| Gate 0-BYTE | **必须重采**，跑 B13-4′ 的三方对拍 + body 存档 + H1 witness | 新门 G5.12 的锚与三态都以它为前置 |
| Gate 0-X1 | **可继承 rev12**，但必须写 `INHERITANCE.json`（源 epoch / 源 package_commit / 字节相同证明） | X1 判据与仪器零改动 |
| Gate 0-REAL bodies | **可继承**（criteria 的 `byte_invariant` 字节未变），同样写 `INHERITANCE.json` | 同上 |

### 6.6 冻结后的自检项（全部必须在冻结提交里跑并留证）

1. **A1/A2/A3**：`sha256(criteria[:424455]) == cf1eb46a…`、`sha256(join(lines[2421:2461])+LF) == 9411e6e1…`
   且 `len == 1246`、`sha256(plan.txt) == d8f35529…`。
2. **P-3**（`revision_10` 未动）：从字节 424,455 到 `revision_10` 收尾 `}` 的区间 sha256 == rev12 同一区间。
3. **P-4/P-5**：`list(json.load())[-1] == "revision_11"`；S10 的 `literal_hits == []`。
4. **check-pins 重绑**：§6.3 的全部行更新；S4/S10/S11/S12 全绿。
5. **身份回环**（S11）：`freeze.txt` 的 `criteria_sha256` / `criteria_commit` / `freeze_tree` /
   `protocol_sha256` / `freeze_tag_object` 与 `freeze.json` / `check-pins.json` / 活内容现算值逐项相等；
   `freeze_commit == criteria_commit`；`freeze_tag_object == "absent"`（三处）。
6. **MANIFEST 覆盖**（S12）：数据行集合 == 包内应覆盖的文件集合（行数现算，不得抄 73）；
   `legs/LEDGER.jsonl` 与 `legs/<leg>/**` 仍不入 manifest；`interruptions/**/leg-dir/.empty-dir-marker` 入 manifest。
7. **S21–S25**（§9.4）全绿。
8. **`--dry-run` 的两戳**：84 条 `r84-leg:` 消息逐条打印 `criteria_sha16` 与 `freeze=`。
9. **`reproduction` 命令可执行性**：`freeze.json.reproduction[]` 的每条命令必须**现跑一次**并把
   `{cmd, exit_code, stdout_sha256}` 写进 `freeze.json.reproduction_runs[]`；依赖不存在路径
   （例如 `/private/tmp/r83-construction/wt`）的命令必须替换或标注 `skipped_with_reason`（§7 F-8(a)）。
10. **冻结后不可变**：`criteria.json` 前缀、40 行阈值、`thresholds.json`、`plan.txt`、`harness/**`、
    `second_impl.py` 的任何改动都属于**新纪元**，不得在 rev13 内进行。

---

## §7 H-decisions 的内容清单（= v2 §8.0 的等价章节）与未闭合项

### 7.0 `rev13/H-decisions.md` 必须包含的全部条目（冻结前置）

> **R13-6 的「写入 `H-decisions.md` 或设计 §8.0，并在设计 §0.4 引用」在本文件中的落点就是本节**
> （§0.4 已引用）。文件第一节标题固定为 `## R13（逐字，来自 round-r84-rev13-ruling.md）`，正文是
> 裁决 §2 的 R13-1…R13-6 六段**逐字拷贝**（含「不批准」「不产生 `NP-FRAME`」「保留部分」这些词）；
> 之后追加下列条目（顺序固定，便于 S23/S25 的子串断言）：

```text
## R13-7（双向披露；来自 round-r84-rev13-ruling-d1-d5.md 与 A13-1）
- m: 60→480
- blocks: 3→24（= effective_samples // block_samples = 480 // 20）
- zero-effect PASS: 0.286→0.977（单轮）、0.082→0.954（两轮）
- power@1.20: 0.747→0.970
- 模型与输入：CV_leg(60)=0.168、k=4、bootstrap ×1.10、α=0.05 双侧（z=1.96）、m=60/480；公式见设计 §5.1
- 该变更同时提高样本量与判决统计功效；不得表述为『仅收紧』。
- 外推披露：上述两组概率是基于 rev12 3 块窗口的输入外推的推导值，未在 24 块形状下重测；
  若 24 块的真实 sd_log 不同，实际功效会不同，但本纪元的判决阈值不变。

## R13-8（PMI 的落盘时间锚）
- started_utc 必须逐字等于 launcher-startup-attempt.created_at 截断到秒，并与首条审计 timestamp_ms 相差 ≤5 s
- interrupted_utc 无落盘对照物，只记录下界与先后顺序，不要求终点等值
- 五项合取、每槽位至多 1 次、每轮至多 5 次；超出记既有 NP-INSTRUMENT，不得新增原因码
- 禁止用任何文件的 mtime 作为判据

## R13-9（H1 的 span 期望）
- H1 = 0 个 duration span + 1 个 baton span（160/160 timed 样本）
- 冲突 5 已登记（span_accounting.occurrence_rule.query_duration_ms.cursor 与 check.py:3425-3432 的张力）

## R13-10（frame 的落点）
- frame 只记录、只在报告首页打印 frame=IN/OUT；不产生 NP-FRAME、不参与任何门控
- narrower_band_is_forbidden 只在冻结期 S22 检查（S22 是冻结期 selfcheck：失败阻止冻结，但不产生 campaign 期 check.py 的 CheckerError、不写入 checker.json、不进入 G4/gate_mapping、不改变任何 campaign 判决标签——R13-10 的「不产生 CheckerError 或任何判决后果」在 campaign 期成立；冻结期按更严的 fail-closed 处理，是收紧不是放宽；见 §0.4 的 R13-10 行与 §9.4）
- 删除「出框重测」

## A13-3（PMI 的允许路径与禁止条款）
- PMI → 同槽位重跑 → 终局是允许路径：不得判 FAIL、不得产生任何 NP-*
- I13-6′ 只适用于有 raw.jsonl 的尝试；不得把 PMI 之后按 I13-1′ 正常重跑读成「证据伪造 ⇒ FAIL」
- 只有中断快照自相矛盾（PROVENANCE.json 缺失或字段不全 / leg_dir_file_count != 0 /
  该中断尝试存在 raw.jsonl / 时间戳互证失败 / 中断后登记 void / 超上限）才记既有 NP-INSTRUMENT

## A13-12（soak 的两行与归因）
- GATE soak = FAIL（与 rev12 逐字相同；标签不因归因改变）
- ATTRIBUTION: 唯一越界单元为 C 臂 E1 0.8969 / E3 0.8557；single_leg_driver 见 checker.json.soak_attribution
- 该归因只改证据权重，不改判决，不新增 NP-*

## A13-13（soak 的 MC 配方）
- 配方未唯一化：零效应两轮非 PASS 0.686 / 0.754；δ=0.90 单轮检出 0.707 / 0.724（区间 0.69–0.75 / 0.71–0.72）
- 来源：v1 §3.2.2 的 MC、v1 核验报告 §4.3 与 I-6 的独立 MC；不得宣称唯一可复现

## A13-6（外推性质）
- zero-effect PASS 0.286→0.977 与 power@1.20 0.747→0.970 是外推推导值，未在 24 块形状下重测
- Gate 0-B1 的 24 块重采只做机制核验（停顿数 23），不是功率输入；本纪元判决阈值不变

## F-3 / F-4 / F-5 / F-13 的确认记录
- F-3：b1_pacing.semantics_unchanged 与 wall_clock 只描述 rev9 取值、不是上限（确认人/时间/原文）
- F-4：interrupted_utc 无落盘墙钟，接受「只保留下界与顺序」（确认人/时间/原文）
- F-5：cursor 的 duration 期望为 0，与 rev10 实现和 160/160 实测一致（确认人/时间/原文）
- F-13：rule_b1.gate_sample_set / statistics.tm10 / derived_limits.tm10.note 的 240 描述只描述 m=60，
  B1 统计量的判定式是 k=floor(0.10n) 且 n 取实际样本数；这三处散文同时被 G3.5（check.py:2385-2391）
  静态锚定，删改会让 G3.5 转红（确认人/时间/原文）

## R-2.4.b 的更正
- m 改变的是「块加权」⇒ 比值随窗口移动（rev12 同一数据：r1 全 3 块 1.2413 / 块 1–2 1.3004 / 块 0 0.9929）；
  rev13 的 B1 比值不可与 rev12 比较，1.10 边界附近方向不可预测

## 冲突 5
- span_accounting.occurrence_rule.query_duration_ms.cursor（「每 step 1 个」）vs check.py:3425-3432（duration 期望 none）
- disposition：按实现与实测（0 duration + 1 baton），在 revision_11.conflicts[4]、deviations.md、报告首页三处登记
## 设计身份
- **语义判定（verify6-ITEM-06）**：本条目是**本设计自身（= 最终冻结的设计文件）**的身份，**不是**被取代设计的身份。
  被取代设计 v11 的身份写在文件头的 `SUPERSEDED_DESIGN` 行与 §11.14.1（含 sha256 / 行 / 字节 / commit）。
- 本文件所依据的设计（= 冻结本体）= rev13-criteria-amendments-design-v12.md；
  sha256 / 行数 / 字节 = **由附录 C-9 的现算命令在冻结时写入**（本文件不内嵌自身哈希；v6 曾把此处写成 `…v5.md`，
  同时又用 v6 的回执填哈希；v8 曾沿用 `…-v7.md` 与 `design_v7_*`（verify8-ITEM-1），两者都会产出「文件名 vX + 哈希 vY」的自相矛盾冻结记录，v9 已一并更正，v10 / v11 / v12 沿用该约定）。
- 冻结回执的字段名 = `design_v12_sha256` / `design_v12_lines` / `design_v12_bytes`（**不得**再用 `design_v11_*` / `design_v10_*`）。
```

**S23 对 H-decisions 的机器断言（缺一即 `CheckerError`）**：
`0.286→0.977`、`0.747→0.970`、`0.082→0.954`、逐字句「该变更同时提高样本量与判决统计功效；不得表述为『仅收紧』。」、
`0.8969`、`0.8557`、`配方未唯一化`、`0.69–0.75`、`0.71–0.72`、`未在 24 块形状下重测`、
`不得把 PMI 之后按 I13-1′ 正常重跑读成`、`rule_b1.gate_sample_set`。**断言的是子串存在性，不是语义相似**。
> **没有第二组**（v4 核验报告 ITEM-1）：v4 曾要求「降级组替换为 `0.286→0.286` / `0.747→0.747` 以及
> `R13-7-DOWNGRADE` 条目」；v5 撤回，H-decisions 只允许**一组**条目，S23 只校验这一组。

### 7.1 未闭合项（F）——单列，不埋正文

| # | 项 | 事实 | 影响 | 需要谁 | 若裁决为「否」的后果 |
|---:|---|---|---|---|---|
| **F-1** | soak 的功效不可修 | per-leg E1 sd≈0.2398、腿内 SE 0.0135 ⇒ 99.7% 方差在腿间；k=4 冻结 ⇒ 零效应两轮非 PASS 0.69–0.75，δ=0.90 检出 0.71–0.72；**MC 配方未唯一化** | soak 的 FAIL 不构成「候选回归」的证据（除非 F 臂越界）；PASS 稀有 | 建议 **rev14** 重新考虑 `x1s_legs_per_arm_per_round: 4→8`（需改冻结字面量，超出 rev13 授权） | rev13 只能披露，不得声称已修好 soak |
| **F-2** | `δ=1.10` 的判决恒为 50% | 点估计 + 固定边距判据的定义性后果 | 边界候选的判决等价于掷硬币 | 需在判据文本里承认（S13-5′ 已写） | 若要求「边界可判」必须换判据（超出 rev13） |
| **F-3** | `m` 改变 B1 比值的**窗口含义** | 同一份 rev12 数据 r1 全 3 块 1.2413 / 块 1–2 1.3004 / 块 0 0.9929（块 0 系统性最快） | rev13 的 B1 比值**不可与 rev12 比较**；`semantics_unchanged`/`wall_clock` 两句在 m=480 下过期 | 协调者确认这两句只描述 rev9 取值、不是上限 | 若不确认，只能**作废本设计**（§2.4.5，不提供 m=60 通道） |
| **F-4** | PMI 的 `interrupted_utc` 无落盘墙钟 | 三个 launcher 产物都不含墙钟；rev12 手写 `started_utc` 比落盘值早 **42 s** | P5′ 的 `started_utc` 可严格判定；`interrupted_utc` 只能「声明 + 下界」 | 协调者确认 R13-4(1) 的「改用其它已落盘字段」成立 | 若要求等值断言 ⇒ PMI 条款作废（原文允许） |
| **F-5** | cursor duration span 的冻结文本冲突 | `occurrence_rule…cursor`＝「每 step 1 个」；实测 8 腿 × 20 样本 **0 duration、1 baton**；`check.py:3425-3432`（rev10）已改成「duration 期望 none」 | 若按字面执行 B13-5′，H1 **8/8 结构性 FAIL**（对一个非缺陷） | 协调者**确认该解释**并在 H-decisions/deviations 登记 | 若否认，H1 门恒红、campaign 不可能 PASS |
| **F-6** | `payload_probe` 只采 3 个样本 | `comparisons=3 >= 2` 满足 `gate_rule[1]`，但不足以发现低频漂移 | 极低频漂移可能漏检 | 若要提高必须改 `comparisons` 门槛（判据变更） | 登记为已知限制 |
| **F-7** | H1 的 20 MB body 不入包 | 只能存 `h1-witness.json` | 未来离线重跑三方对拍会缺 body | 可接受（campaign 期由 B13-3′(a)(b)(c)(d) 逐腿覆盖） | 若要求存档，包体 +≈165 MB |
| **F-8** | rev12 包复验的 8 条非阻断项 | 其中 4 条可在 rev12 定位：(a) `freeze.json.reproduction` 有命令依赖 `/private/tmp/r83-construction/wt`；(b) `aggregate.py:1613 _total_block` 的 `_np_gate()` 兜底会级联 7 门 NP；(c) `checks/fixtures/v18` 的 `check_matrix` 依赖 r83 工作树；(d) `--frame dryrun` 的 A/B 轴不钉最终 verdict | 若照抄进 rev13，缺陷会带入新纪元 | 实现者必须在 §8 的冻结前置清单里给每条一个处置（修 / 不修 + 理由），并进 `deviations.md` | v4 **不声称**已修；只要求「不得零命中」 |
| ~~F-9~~ | ~~`m=120` 的 CI 条款只在临界点可满足 ⇒ 降级只允许 240 或 480~~ | **已删除**（A13-5：240 不再合法；v5 起本设计不提供任何降级通道，§2.4.5） | — | — | — |
| **F-10** | 容量 / SLA / 公平性 | rev13 仍是单机单窗口受控对比 | 不构成容量或 SLA 证明 | — | 报告不得引用 rev13 作容量结论 |
| **F-11** | 崩溃恢复 / 真实掉电 | 不在本轮范围（R37 已登记） | — | — | — |
| **F-12** | rev12 的 84 腿是否进 rev13 的 epoch 普查 | 二选一：新建 `legs/_prior-epoch-r84-rev12/MANIFEST.sha256`，或显式声明「不计入」 | 影响 `measurement_legs_at_freeze_prior_epochs` 与 `prior_epoch_archives` | 实现者在 §8 步 2 决定并留证 | 不得静默（S11/S12 会因 pin 与事实不符而红） |
| **F-13** | **冻结散文的 m=60 描述** | `rule_b1.gate_sample_set`「4 x 60 = 240」、`rule_b1.statistics.tm10`「floor(0.10\*240)=24 … 中间 192」、`thresholds.derived_limits.tm10.note` 同义 | 三处字面量在 m=480 下与运行事实不符；若被读成「上限」会误判；同时它们**被 `G3.5` 静态锚定**（`check.py:2385-2391`），删改会让仪器门转红 | 协调者确认 S13-1′.c 的「只描述 m=60、统计量公式权威、G3.5 静态锚仍绿」解释；必须进 H-decisions 与 `deviations.md` | 若不确认，冻结期会出现「文档说 240、运行是 1920」的不一致，只能**作废本设计**（§2.4.5） |
| **F-14** | **`literal_consumers.json` 自身可漂移** | 允许清单是新件，若实现者把新命中加进清单就等于自我豁免 | fail-closed 审计被「加白」绕过 | 缓解：清单的 sha256 进 check-pins + freeze.txt；**集合双向相等**（未登记命中 ⇒ FAIL；陈旧条目 ⇒ FAIL）；清单的**增行**必须伴随 §3.2 表格的更新与独立核验者的复核 | 若清单被无据扩充，S21 仍会通过 ⇒ 记为残余风险 |
| **F-15** | **PMI 的 `created_at` 与终局 `start_utc` 依赖同一宿主时钟** | 两个时间都来自同一台机器；跨主机时钟漂移不可证 | P1′ 第 3 条的时序断言在「时钟回拨」下可能误判 | 记录为已知限制；不引入第二个时间源（R13-4(1) 禁止 mtime） | 若要求跨源时钟，须新增落盘字段（新纪元） |

---

## §8 实施顺序与最小改动面

### 8.1 顺序（每步都有独立可验证的产物）

| 步 | 动作 | 产物 | 验证 |
|---:|---|---|---|
| 1 | 建 `rev13/` 骨架（只复制 rev12 的冻结件，**不含** `legs/<leg>/**` 与 `rev12-run/**`）；写 `H-decisions.md`（§7.0 全部条目） | 包骨架 + H-decisions | S23/S25 的文档断言；§10.1 |
| 2 | 决定 F-12（rev12 归档 vs 声明不计入）并留证 | `checks/check-pins.json` 的 `prior_epoch_archives` 或 `deviations.md` | S11/S12 |
| 3 | 追加 `revision_11`（只做文本追加） | `criteria.json` | P-1…P-5、S10 |
| 4 | 新建 `effective_sizes.json` / `literal_consumers.json` / `probe_spec.json` / `frame_spec.json` / `power_disclosure.json` | 五个 JSON | S21/S22/S23/S25 |
| 5 | 改 `leglib.py`（`effective_b1()`）与 `legrun.py`（probe 重写、SAMPLES、删死常量） | producer | T-B5a…g、T-B3a |
| 6 | 改 `check_invariants.py`（B1=480） | producer 自检 | S21 的目标 B |
| 7 | **改 `gate0_b1.py`（Gate 0-B1 producer 派生）** | producer | S21 的目标 C + `gate0_b1_blocks==24` |
| 8 | 改 `check.py`（G5.12、E13-4′、联合键、有效视图 C1…C7 + G2.3b、**新增 `GATE0_B1_PAUSE_FMT` 常量**（值 `"%s: %d pauses observed, expected %d"`；消费者 `gate0_frame_check` 与 S21④；缺失 ⇒ `CheckerError`）、`frame` 诊断、PMI 的 P1/P1′/`phase_d`） | checker | T-B1…T-B5、T-PMI-1…5、T-M1 |
| 9 | 改 `aggregate.py`（`byte_identity` 透传、`soak_attribution`、power/frame 由公式重算、`B1_BY_KEY` 值字符串去 240） | producer | 声明-复算一致（G3.7） |
| 10 | 改 `make_report.py` + 模板（P13-1′…P13-6′；③ 为**唯一**的冻结行） | 报告层 | G8.2/G8.3、P13-5′、T-D1 |
| 11 | 补 `--self-test` / `--self-check-mutation` / `--mutation-matrix` 的新用例 | checker 自测 | §9.2 |
| 12 | **重采 Gate 0-B1（24 块 / 23 停顿）+ Gate 0-BYTE（三方对拍 + body）**；写 `gate0/**` 与 `INHERITANCE.json` | Gate 0 证据 | §6.5 |
| 13 | `--dry-run`（84 条消息两戳逐条核对）+ `reproduction` 逐条现跑 | dry-run 日志 + `reproduction_runs` | §6.6-8/9 |
| 14 | 生成 MANIFEST / freeze.txt / freeze.json / check-pins；**先提交冻结，再跑第一条腿** | 冻结提交 | §6.6 全表 + §10.1 |

### 8.2 最小改动面（**25 行**；含 A13-2 要求单列的 Gate 0-B1 producer）

| # | 文件 | 动作 | 规模 |
|---:|---|---|---|
| 1 | `criteria.json` | 追加 `revision_11`（~10 个块） | +120…170 行 |
| 2 | `checks/effective_sizes.json` | 新建 | ~55 行 |
| 3 | `checks/literal_consumers.json` | 新建（§3.2 的唯一清单；`dedup_key="file:line"`；基线 34 站点 / 41 命中，改动后 **30 站点 / 37 命中** + 内容钉） | ~120 行 |
| 4 | `checks/probe_spec.json` | 新建（8 项 + `mask_declared` 规范形 + 锚） | ~70 行 |
| 5 | `checks/frame_spec.json` | 新建 | ~25 行 |
| 6 | `checks/power_disclosure.json` | 新建（D13-1 常量 + 输入；**只有一组**） | ~45 行 |
| 7 | `checks/check.py` | G5.12 / E13-4′ / 联合键 / 有效视图 / frame / PMI / 自测 | ~750…950 行 |
| 8 | `checks/second_impl.py` | **不改**（`591ff644…`） | 0 |
| 9 | `checks/dryrun-expectations.json` | 5 组验收项 | ~12 行 |
| 10 | `checks/fixtures/make_campaign_rev13.py` | 新建（480/24 + 8 key） | ~900 行（派生） |
| 11 | `checks/fixtures/v18/**` | 新增 G5.12 / G6.21（PMI）形状 | 小 |
| 12 | `legs/scripts/leglib.py` | `effective_b1()` | ~20 行 |
| 13 | `legs/scripts/legrun.py` | probe 重写 + `SAMPLES` 读 effective + 删 `B1_PACING_BLOCKS` | ~130 行 |
| 14 | `legs/scripts/check_invariants.py` | `EXPECTED_SAMPLES` 读 effective | ~4 行 |
| 15 | **`legs/scripts/gate0_b1.py`（Gate 0-B1 producer）** | `SAMPLES, BLOCKS = leglib.effective_b1()`；`run.json.pacing`/`blocks[]` 随派生 | ~10 行 |
| 16 | `legs/scripts/aggregate.py` | byte_identity / soak_attribution / power / frame / `B1_BY_KEY` 值字符串 | ~210 行 |
| 17 | `legs/scripts/r84_campaign.py` | PMI 声明与证据归档（I13-5′）、`--dry-run` 两戳 | ~170 行 |
| 18 | `legs/scripts/make_report.py` + `templates/campaign-report.template.md` | 模板化 + ③ 的**唯一**冻结行 | ~260 + ~160 行 |
| 19 | `scripts/selfcheck.py` | S10/S11 改 revision_11；**新增 S21–S25** | ~110 行 |
| 20 | `scripts/make_rev13_freeze.py` | 新建（由 `make_rev12_freeze.py` 派生） | ~800 行（派生） |
| 21 | `scripts/gate0_byte_three_way.py` | 新建（B13-4′） | ~150 行 |
| 22 | `checks/check-pins.json` | 11 项重绑 + 7 个新 pin | 小 |
| 23 | `MANIFEST.sha256` / `freeze.json` / `freeze.txt` | 重建（含 A13-4 的纠正值；`freeze.txt` 只有一组 `p13_6_line_sha256`） | 中 |
| 24 | `H-decisions.md` | 新建（§7.0 全部条目） | ~150 行 |
| 25 | `protocol.md` / `README.md` / `gate0.md` / `adversarial.md` / `deviations.md` | 新建 | 中 |
| — | `legs/plan.txt` / `thresholds.json` / `checks/thresholds.json` / `legs/scripts/harness/**` | **不改** | 0 |

### 8.3 四条「不得静默」的实施规则

1. **literal-consumer 审计**（§3.2）：`check.py` 与 `legs/scripts/*.py` 里任何冻结样本量/块数的字面量
   新出现必须登记，否则冻结期红（S21）；**登记了却不再出现也必须红**（陈旧条目，防止「加白」）。
2. **`probe_spec` 的 key 集合必须 = plan.txt 的 key 集合**（8 个）且腿数 84；否则冻结期红（S25）。
3. **`reproduction_runs` 必须逐条有 exit_code**；`skipped_with_reason` 不得超过 1 条（F-8(a)）。
4. **PMI 的允许路径不得静默变成 FAIL**：只要 `interruptions/<slot>/` 存在，实现必须显式走
   §2.3.3 的判定表，禁止用「槽位目录非空」这类间接条件代替（T-PMI-4）。

---

## §9 验证标准（未来独立验证者按此判 PASS/FAIL）

### 9.1 包级（P 系列）

| ID | 断言 |
|---|---|
| P-1 | `sha256(criteria[:424455]) == cf1eb46a…` |
| P-2 | `sha256(join(lines[2421:2461])+LF) == 9411e6e1…` **且 `len == 1246`** |
| P-3 | 字节 424,455→`revision_10` 收尾 `}` 的区间 sha256 == rev12 的同一区间 |
| P-4 | 最后一个顶层键 == `revision_11`；`revision==11`、`supersedes_revision==10` |
| P-5 | S10 的 `literal_hits == []`（指针为 `revision_11`） |
| P-6 | `thresholds.json`（= `checks/thresholds.json`）逐字节 `bf17e9a5…` |
| P-7 | `plan.txt` 逐字节 `d8f35529…`；86 行；端口 25000–25083；84 腿；`rerun_index` 全 0 |
| P-8 | `effective_sizes`：只 1 个 override、`increase`、**`effective_value==480`**（唯一允许值；60/240 一律 `CheckerError`）、**`derived_blocks==24`**、`blocks==effective//20`、三处冻结来源一致、`%20==0` |
| P-9 | `frame_spec.band` ⊇ `[32,59]`、`scope=="control_arm_only"`、8 个参考值一致、`narrower_band_is_forbidden==true` |
| P-10 | `second_impl.py` 逐字节 `591ff644…` |
| P-11 | S8：harness 7 个模块与源仓库逐字节相同 |
| P-12 | MANIFEST 覆盖全部新件（S12）；行数现算，不得抄旧值 |
| P-13 | `np_reason_count == 8` 且集合与 rev12 逐字相同；`criteria` 的 rev12→rev13 新增字节不含新 `NP-*` |
| P-14 | `probe_spec` 的 key 集合 == plan.txt 的 8 个 key；腿数 84；`mask_declared` 规范形齐全 |
| P-15 | `H-decisions.md` 含 §7.0 的**全部**条目（R13-1…R13-10 + A13-3/6/12/13 + F-3/4/5/13 + R-2.4.b + 冲突 5 + 设计身份）；**只有一组** R13-7 条目（v5 撤回 v4 的降级替换条目） |
| P-16 | `freeze.json.reproduction_runs[]` 长度 == `reproduction[]` 长度，每条有 `exit_code`，`skipped_with_reason ≤ 1` |
| **P-17** | `checks/power_disclosure.json` 存在，其 `P13_6_LINE` 的字节 sha256 == `caf293b4…79b85b`（125 字符 / 133 B），`R13_7_SENTENCE` == `0b653426…99d15`（29 字符 / 87 B）；**键集合不含任何 `*_DOWNGRADE`** |
| **P-18** | `checks/literal_consumers.json` 存在，`dedup_key == "file:line"`，且 **`set(sites)`（30 个 `file:line`，**改动后的树**）== 扫描器在同一棵树上的 pair 输出**；`hits == 37`；`baseline == {sites:34, hits:41}` 且该 34 与 §3.2 **A 表 + B 表**的行数逐一相等（A 18 + B 16）；`must_disappear == {sites:4, hits:6}` 且 4 个条目逐字等于 §3.2 的 X 类；`per_file_token_multiset` 等于 §3.2 的改动后逐文件计数。**v4 的错法**：把去重键写成 `(file,line,token)` 却仍要求 `len(sites)==30`（triple 下是 32）——v4 核验报告 BLOCKER-3；v5 固定为 pair，三处（本节、S21②、`effective_sizes.json` 的 `rule`）逐字一致 |
| **P-19** | `freeze.txt` 的 `supersedes_freeze_sha256 == a21a250b…` 且 `supersedes_freeze_commit / package_commit` == 本文 §6.4 的值 |

### 9.2 仪器级（V 系列；v5 沿用 V-19…V-22）

| ID | 断言 | 怎么验 |
|---|---|---|
| V-1 | G5.7 修复生效 | B13-6′ (a)–(d) 全 PASS；(d) 回退后 (a) 转红 |
| V-2 | probe 与 harness 同源 | 同一 body 上 `payload_probe` 与 `runner` 的 `masked_sha256` 逐字节相同 |
| V-3 | 期望 span 表正确 | T-B2a（84/84）、T-B2b（多 step）、T-B2d（缺 key 冻结期红） |
| V-4 | G6.17 联合键 | E13-1/E13-2/E13-3 的负例全 PASS（前一纪元被排除且被点名；声明 freeze 但 criteria 不符 ⇒ FAIL） |
| V-5 | E13-4′ | T-B4a（真实历史 84+1）PASS；T-B4b…f 全 FAIL |
| V-6 | 不回退旧键 | 缺 `freeze_commit` ⇒ `NP-INSTRUMENT`，不得 PASS |
| V-7 | PMI 五谓词 | T-PMI-1…5；用 rev12 的 `17:59:00 vs 17:59:42` 作「手写时间」负例 |
| V-8 | PMI 不产生 void | `sum(rerun_index) == #r84-void:`（G6.14），interruptions 不计入 |
| V-9 | 运行点由 checker 自算 | 抽样 4 条 B1 腿，`checker.json.frame.*.journal_syncs_per_leg` 与独立重算差 **== 0** |
| V-10 | 入框判定只读 C 臂 | 把某条 F 腿的 syncs 改成 70，`frame` 仍为 `IN` |
| V-11 | 出框不改变判决 | 同一条腿在带内/带外两种 syncs 下，`gate_mapping` 的 label **相同**；且 `frame=="OUT"` 被记录 |
| V-12 | soak 归因不改变标签 | C 臂越界 + F 臂全过 ⇒ label `FAIL`；`ATTRIBUTION` 指名 C 臂与 `single_leg_driver` |
| V-13 | 无池化 | `checker.json` 与 `perf-results.json` 里不存在 `pooled`/`retry_round_and_pool`（grep 零命中） |
| V-14 | 报告可复现 | 重跑生成器逐字节相等（G8.2） |
| V-15 | 无裸数字 | G8.3 零命中 |
| V-16 | 功效可重算 | 用 §5.1 的公式与 `effective_sizes` 重算 §5.2 的行，与判据内嵌表逐格相等（±0.01）；**两轮列按 §5.1 的两条不同公式**（PASS 平方、FAIL 并集） |
| V-17 | literal-consumer 审计 | 新增一处消费未登记 ⇒ 冻结期 FAIL；删除已登记的一处 ⇒ 冻结期 FAIL（陈旧条目） |
| V-18 | 三方对拍 | Gate 0-BYTE 的 `three-way.json`：8 个 key 三份 sha/计数全相等；H1 witness 齐全 |
| **V-19** | **三处双向披露一致** | S23 通过；并且分别删除三处中的任一处都能让 S23 转红（三个独立负例）；**再删掉 S13-5′ 的两条箭头记号**也必须转红（T-D1e） |
| **V-20** | **Gate 0-B1 producer 派生** | `gate0_b1.SAMPLES == 480`、`gate0_b1.BLOCKS == 24`；重采证据的 `pause_observed` 长度 23；`run.json.pacing.blocks == 24` |
| **V-21** | **PMI 中断快照与终局分离** | T-PMI-1（允许路径全过、零 NP）、T-PMI-4（并存不 FAIL）、T-PMI-2/3/5（各自 NP-INSTRUMENT） |
| **V-22** | **supersedes 身份链** | S24 通过；把值改回 `2bdbda18…` 会让 S24 转红 |

### 9.3 「无放宽」扫描（R 系列；**12 条，v5 恢复 R-7…R-12**）

| ID | 断言 |
|---|---|
| R-1 | 40 条阈值字面量逐字不变（P-2）；`thresholds.json` 逐字节不变（P-6） |
| R-2 | 每个门/规则的 `FAIL_cond` 只增不减；`PASS_cond` 不减 |
| R-3 | **`NP-*` 集合零新增**（8 个）；`reason_priority` / `gate_reason_closure` / 门对象逐字不变 |
| R-4 | `legs_order`、腿数（84）、端口（25000–25083）、每臂每轮腿数（B1 4 / X1S 4）全部不变 |
| R-5 | `rerun_layout.budget`（2/3）与 `commit_prefix` 三种不变 |
| R-6 | 任何 override 都是 `increase` 且整数严格变大；`SIZE_KEYS` 只含 `b1_samples_per_leg`；**唯一允许值 480** |
| R-7 | 报告中没有「FAIL 记为 PASS」「NP 视为通过」「槽位耗尽 PASS」「把 X 臂衰减写成候选回归」「frame=OUT 所以未测出」「soak 的 NP-INSTRUMENT」 |
| R-8 | `rev12/`、`rev12-run/` 的所有字节与冻结值相同 |
| R-9 | soak 的判决函数逐字未改（`soak_round_verdict` 与 rev12 逐字节相同） |
| R-10 | B1 的阈值表与 `tm10` 定义逐字未改；改的只有「有效样本量」 |
| **R-11** | **PMI 的允许路径永不产生 FAIL**（T-PMI-1/4 的 label 相同） |
| **R-12** | **身份链不跳纪元**：`supersedes_freeze_sha256` 指向 rev12 的 `freeze.txt`（S24） |

> **R-7…R-12 的恢复（v4 核验报告 BLOCKER-2 / RELAXATION；v5）**：v4 把上面六行整段删除、未在 v4 的 §11
> 声明，同时留下 8 处悬空引用，并使 §9.7 的「R-1…R-12 全 PASS」不可满足。v5 **逐字恢复**这六行
> （文本取自 v3 设计行 1781–1786，逐字节相同），并在 §11.3 逐条声明「恢复」。**没有一条**在当前裁决下
> 失效：R-7/R-12 支撑 A13-12 与 A13-4；R-8 支撑 §6.1 的「rev12 零字节改动」；R-9 支撑 R13-2（K13-4 删除后
> soak 判决函数逐字不变）；R-10 支撑 A13-5（只改有效样本量）；R-11 支撑 A13-3（PMI 允许路径不得 FAIL）。

**每条 R 的机检方式（可执行口径；v5 新增，回应「R 系列是否可机检」）**

| R | 机检方式 | 失败语义 |
|---|---|---|
| R-1 | `P-2`（40 行 sha256 + `bytes==1246`）+ `P-6`（`thresholds.json` 逐字节 `bf17e9a5…`） | `CheckerError` |
| R-2 | 对 `revision_11` 与 rev12 的每个门对象做 `FAIL_cond`/`PASS_cond` 的集合包含检查（只增不减） | `CheckerError` |
| R-3 | `P-13`：`np_reason_count==8` + 集合逐字相同；`rev12→rev13` 的新增字节里不得出现新 `NP-*` token | `CheckerError` |
| R-4 | `P-7`（`plan.txt` 逐字节 + 86 行 + 端口 25000–25083 + 84 腿）+ `S22` 的 X1S 腿数 | `CheckerError` |
| R-5 | `rerun_layout.budget` / `commit_prefix` 的逐字比对（3 个前缀串） | `CheckerError` |
| R-6 | `S21①`（1 override / `increase` / `==480`）+ `S21⑦`（JSON 内无整数 240） | `CheckerError` |
| R-7 | 报告文本扫描：`P13-4′` 的六个禁写句式 + 三个新增句式，逐条 `grep` 零命中（`G8.3` 的同一检查器） | `NP-REPORTING`（仅在硬 FAIL 之后） |
| R-8 | `sha256` 逐件比对 `rev12/` 与 `rev12-run/` 的冻结清单（`MANIFEST.sha256` + `check-pins`） | `CheckerError` |
| R-9 | `soak_round_verdict` 的源码字节与 rev12 逐字节相同（函数体抽出的 sha256 比对） | `CheckerError` |
| R-10 | `P-2` 已覆盖 `tm10` 定义；阈值表的 40 键由 `P-1`/`P-2` 覆盖 | `CheckerError` |
| R-11 | `T-PMI-1`/`T-PMI-4` 的 label 相同且都不产生 `NP-*`（`V-21`） | `CheckerError`（构造不符） |
| R-12 | `S24` 的 `supersedes_freeze_sha256 == a21a250b…` 且 `freeze.json.supersedes.freeze_txt_sha256` 同值 | `CheckerError` |

**§0.4 / §6.1 / §9.7 / §10.1 / 附录 F 的 8 处 R 引用（v5 逐处解析）**

| # | 引用位置 | 引用的 R | 该 R 是否覆盖该主张 | 处置 |
|---:|---|---|---|---|
| 1 | §0.4 R13-2 行 | R-9 | 是：K13-4（池化 4→8）删除后，soak 的判决函数与 rev12 逐字节相同 | 保留（并**追加 R-4**：每臂每轮 4 腿不变，因为 K13-4 的形态正是 4+4=8） |
| 2 | §0.4 R13-3 行 | R-7 | 是：K13-3 删除后，报告不得把 C 臂越界写成 `NP-INSTRUMENT`（R-7 的「soak 的 NP-INSTRUMENT」） | 保留 |
| 3 | §0.4 A13-3 行 | R-11 | 是：PMI 允许路径不得 FAIL | 保留 |
| 4 | §0.4 A13-12 行 | R-7 | 是：不得把 X 臂衰减写成候选回归 | 保留 |
| 5 | §6.1 末行（`rev12/**`、`rev12-run/**` 零字节） | R-8 | 是 | 保留 |
| 6 | §9.7 冻结前置 | R-1…R-12 | 是（12 条全部存在，机检见上表） | 措辞改为「R-1…R-12 全 PASS（逐条机检见 §9.3 的两张表）」 |
| 7 | §10.1 第 3 行（A13-3） | R-11 | 是 | 保留 |
| 8 | 附录 F 的「为什么这就够用」 | R-1…R-12 | 是（标识符唯一可 grep） | 保留 |

### 9.4 新增自检（S21–S25；**rev12 未占用**）

> 编号依据：`rev12/scripts/selfcheck.py` 已用 S1…S20（S15 身份 diff、S16 继承、S17 replay、S18 deliverables、
> S19 design tables、S20 V18 矩阵）。v5 一律从 **S21** 起编号，且**只**用 S21–S25 这五个。
> 每条 FAIL 都是**冻结期** `CheckerError`（fail-closed，阻止冻结），**不产生任何 `NP-*`**，也不产生任何 campaign 判决后果（不写入 `checker.json`、不进入 `gate_mapping`）；R13-10 的「不产生 `CheckerError`」按此口径读（见 §0.4 与 §7.0）。

| ID | 断言（逐条可机检） |
|---|---|
| **S21** | ① `effective_sizes.json`：1 个 override、`direction=="increase"`、`effective_value==480`、`derived_blocks.value==24`、`24 == 480//20`、`480 % 20 == 0`、三处冻结来源一致、`frozen_threshold_block.sha256/bytes` 正确；② **literal-consumer 审计（pair 键，集合双向相等 + 内容钉）**：`tokenize` 扫描 `check.py` + `legs/scripts/*.py`（丢弃 `COMMENT` 与 `STRING`（docstring 与其它字符串常量）；目标 A/B/C），按 **`(file, line)`** 去重（`dedup_key="file:line"`；token 只作命中明细）产出 `scanner_pairs`；判据四条：(a) `set(scanner_pairs) == set(sites)`（未登记 ⇒ FAIL；陈旧 ⇒ FAIL）；(b) `len(sites)==30`、`Σtoken 出现次数==37`；(c) `per_file_token_multiset` 与扫描器逐文件逐 token 计数**完全相等**；(d) `must_disappear_sites==4` / `must_disappear_hits==6` 的 4 个条目计数为 0；且 §3.2 的 34→30 推导可复算（`check.py` 的 16 站点必须逐条在册且处置为 `R`；`check.py` 的 `60` 计数必须 == **15**、`sites` == 16——G2.3b 的 `frozen == 60` 追加在 `check.py:1636` 同一行，另起一行 ⇒ 31 站点 ⇒ FAIL）；③ `gate0_b1.py` 的 `SAMPLES`/`BLOCKS` 右值非整数字面量（AST）+ 导入后 `== (480,24)`；④ `GATE0_B1_PAUSE_FMT % (name,2,23)` 与 `gate0_frame_check` 的实测渲染逐字相等，且该格式串在 `check.py` 出现 1 次；⑤ **证据侧**：`legs/_gate0-b1-run{1,2,3}/run.json` 的 `pacing.pause_observed` 长度 == `pacing.blocks - 1 == 23`（**不在 `gate0_b1.py` 的源码上断言**；`V-20` 在包级覆盖同一事实）；⑥ `legs/scripts/aggregate.py` 的全文不得含子串 `4 x 60 = 240`（散文改写已生效）；⑦ `checks/effective_sizes.json` 的 JSON 里不存在整数 `240`，且 `overrides[*].effective_value == 480`（**唯一允许值**；60 与 240 都 ⇒ `CheckerError`）；⑧ **三处冻结散文不变（支撑 ITEM-4）**：`criteria.performance.gates.non_inferiority_latency.rule_b1.gate_sample_set`、`rule_b1.statistics.tm10`、`thresholds.derived_limits.tm10.note` 的**字节 sha256 必须等于冻结值**（`revision_11` 只引用、不复制），因此 `G3.5`（`check.py:2385-2391`）继续绿——这正是「不参与统计量求值、但被 G3.5 静态锚定」的机器化；⑨ **文件数一致（支撑 ITEM-9）**：`revision_11` 与 `H-decisions.md` 中凡出现 `h1-json-cursor-f-r2-1` 的文件数处，必须写 `6`，且 `find rev12/legs/h1-json-cursor-f-r2-1 -mindepth 1 | wc -l` 的现算值必须等于 6（不符 ⇒ `CheckerError`） |
| **S22** | `frame_spec.band == [32,59]` 且 ⊇ `[floor(0.9*36), ceil(1.1*53)]`；`scope=="control_arm_only"`；`reference == [48,36,52,44,44,51,53,40]`；`narrower_band_is_forbidden==true`；`F` 臂 8 值只作记录；**不进入 G4/gate_mapping**（**冻结期**检查：失败阻止冻结，但不产生 campaign 期 `check.py` 的 `CheckerError`，不改任何判决标签） |
| **S23** | ① `power_disclosure` 的 `P13_6_LINE` 字节 sha256 == `caf293b4…79b85b`（125 字符 / 133 B），`R13_7_SENTENCE` == `0b653426…99d15`，且**键集合不含任何 `*_DOWNGRADE`**；② 从 `power_model` 的输入重算 `zero_effect_pass`/`power_at_1_20`（**单轮与两轮**：PASS 取平方、FAIL 取并集，按 §5.1 的两条公式）并按 3 位小数比对；③ **三处一致 + 箭头记号 + 连续散文**：`criteria` 的 S13-5′ 文本、`power_disclosure.P13_6_LINE`、`H-decisions.md` 的 R13-7 条目**都**必须含**同一组**的两条箭头记号 `0.286→0.977` 与 `0.747→0.970`；且 S13-5′ 还必须**同时**含两个**连续**子串 `**0.286** 抬到 **0.977**` 与 `**0.747** 抬到 **0.970**`（后者在**前者**之后出现；**不要求**跨行的「从 … 抬到 …」长串，v4 核验报告 ITEM-2）；`effective_sizes.overrides[b1].effective_value != 480` ⇒ `CheckerError`（**不再选组**，v4 核验报告 ITEM-1）；④ `H-decisions.md` 含 §7.0 的**全部**子串（含逐字句、`0.8969`、`0.8557`、`配方未唯一化`、`0.69–0.75`、`0.71–0.72`、`未在 24 块形状下重测`、`rule_b1.gate_sample_set`）；⑤ `power_model.measured == false` 且 `extrapolated_from == "rev12 3-block window (m=60)"`；⑥ 若 `revision_11` 出现「唯一可复现」⇒ FAIL |
| **S24** | `freeze.txt` 的 `supersedes_freeze_sha256 == sha256(<repo>/…/rev12/freeze.txt) == a21a250b…`；`freeze.json.supersedes.freeze_txt_sha256` 同值；`freeze_json_sha256 == f70b59f4…`；`supersedes_freeze_commit`/`package_commit` 可解析且等于 §6.4 的值；三份裁决与 rev12 的 7 个冻结件的 sha/行/字节 == §1.1 的现算值（身份表一致性） |
| **S25** | `probe_spec.mask_declared.<codec>` 的**规范形**等于 criteria 的冻结集合（键名集合 + 每键 `value_kind`/`replacement_bytes` 逐字节；protobuf 另比 `wire_type`；**顺序不计**）；`probe_spec` 的 key 集合 == `plan.txt` 的 8 个 key 且腿数 84；**禁止**用 `json.dumps` 字符串直比（实现须调用 `canonical_mask_declared()`） |

> **S21② 与 S23③ 的反向测试（核验报告要求「四件套」的 (d)）**
> - **S21②（BLOCKER 2；v5 按 pair 键重述）**：把 `legrun.py:53` 从 `effective_b1()[0]` 改回字面 `60`
>   ⇒ 扫描产出多一个未登记的 `(file, line)` pair（该站点在 `must_disappear`、不在 `sites` 里）
>   ⇒ `CheckerError`。反向：保留 `gate0_b1.py:41` 的旧赋值（`SAMPLES = BLOCKS * BLOCK_SAMPLES`）
>   ⇒ 多出一个未登记 pair（该行已删除，不在 `sites` 里）且 `gate0_b1.py` 的 token 计数多 3 ⇒ `CheckerError`。
>   第三个方向：删掉 `legrun.py:68` 的 `B1_PACING_BLOCKS` 后仍在 `sites` 里保留该站点
>   ⇒ 「陈旧条目」⇒ `CheckerError`。第四个方向：把某站的 token 改掉但保持行号（如 `check.py:1636`
>   的 `== 60` 改 `== 480`）⇒ pair 还在但 `per_file_token_multiset` 的 `{"60":14}` 变 `{"60":13, "480":1}` ⇒ `CheckerError`。
> - **S23③（BLOCKER 1）**：把 §2.4.1 S13-5′ 里的两条箭头记号删掉、只留自然语言
>   ⇒ S13-5′ 不含箭头字面量 ⇒ `CheckerError`（T-D1e）。反向：把 S13-5′ 的 `0.747→0.970` 改成
>   `0.747→0.965` ⇒ 与 `P13_6_LINE` 的箭头串不一致 ⇒ `CheckerError`（T-D1c）。
> - **S23③（ITEM-2；v5 新增）**：把 S13-5′ 的 `**0.286** 抬到 **0.977**` 从中间拆行（例如把
>   「抬到」移到下一行）⇒ 该**连续**子串消失 ⇒ `CheckerError`；把两个连续子串的**顺序**对调 ⇒ 同样红。
>   注意：这条负例**不**惩罚「整段自然语言被重新折行但不拆上述两个子串」的实现——那是对的。
> - **S21⑤（ITEM-10）**：把重采证据的 `run.json.pacing.blocks` 手工改成 3 而 `pause_observed` 仍是 23
>   ⇒ `23 != 3-1` ⇒ `CheckerError`；反向把 `pause_observed` 截成 2 而 `blocks=24` ⇒ 同样 `CheckerError`。
> - **S21⑥（v3-ITEM-11 / v4-ITEM-7）**：把 `aggregate.py` 的 `B1_BY_KEY` **值字符串**改回含 `4 x 60 = 240` ⇒ `CheckerError`。
> - **S21⑦（ITEM-3）**：把 `effective_value` 改成 240 ⇒ 断言 ① 已先红；把 `derived_blocks.block_samples`
>   改成 240 ⇒ ⑦ 红（JSON 里出现整数 240）。
> - **S21①/⑦ + S23③（v4-ITEM-1；v5 新增）**：把 `effective_value` 改成 **60** ⇒ `S21①` 的 `==480` 先红、
>   `S23③` 的 `effective_value != 480` 再红（**不存在**「降级选组」分支）；把 `power_disclosure.json`
>   加一个 `P13_6_LINE_DOWNGRADE` 键 ⇒ `P-17`/`S23①` 的「键集合不含 `*_DOWNGRADE`」红。

### 9.5 独立验证者必须自己重算的数（不得引用执行者报告）

1. B1 的 `tm10/p50/p75/tail` 两轮比值（`raw.jsonl` 的 `phase=="timed"`，n=1,920/臂/轮）。
2. B1 的 `journal_syncs/腿`（`metrics.json` 的 before/after 差）与**出框判定**。
3. soak 的 E1/E2/E3/R_round（E3 必须用「跨 4 腿前 3 / 后 3 块共 12 块」`throughput_qps` 池化口径）。
4. `criteria.json` 前缀（424,455 B）与 40 行（1,246 B）的 sha256。
5. `sum(rerun_index)` 与 first-parent 上的 `r84-void:` 条数。
6. 每条 PMI 的五个谓词 + P1′ 三条，特别是 `created_at` 的逐字相等与 5 s 互证。
7. **probe × raw 锚**：每腿 probe 的 `masked_sha256`/`masked_bytes` 与锚键 raw 的参考值（20 红 / 64 绿）。
8. **E13-4′** 的 `material`（84）与 `empty`（1，`04ccf49c`，0 字节）。
9. **两组概率**：用 §5.1 的输入与公式独立重算 `0.2861/0.9765/0.7473/0.9702`；**两轮列按两条不同公式**
   （PASS 平方、FAIL 并集），并核对 `0.0819` 与 `0.4115`。
10. **rev12 冻结件**：`freeze.txt a21a250b…`、`freeze.json f70b59f4…`（A13-4）。
11. **与 v11 的差异**：只允许 §11.14 登记的 **1 条 BLOCKER + 3 条 ITEM**（替换行 + 插入块，形状与结构证明见 §11.14.2）与版本落盘连带；v10→v11 的 7 条 ITEM 见 §11.13、v9→v10 的 4 条 ITEM 见 §11.12、v8→v9 的 6 条 ITEM 见 §11.11、v7→v8 的 1 BLOCKER + 9 ITEM 见 §11.10、v6→v7 的 12 项（V7-1…V7-12）与 M11…M18 见 §11.8、v5→v6 的 9 项（V6-1…V6-9 + M1…M10）见 §11.7、v4→v5 的 12 项见 §11.1–§11.3 与 §11.5.1；任何其它字节差异都算夹带。**并须复核 §11.9 的集合不变式**（`diff(v5, v7)` 的新增行 ⊆ 两步登记并集）。

### 9.6 A13-16：本版（v12）的核验要求

1. **必须由全新的独立 verifier 核验**；不得引用 A13 裁决或 v2/v3 核验报告作为**通过前提**（可以引用为
   「待核验主张」，但每条结论必须独立复算）。
2. **逐条复算 A13-1…A13-13**，并单列「未落实项」（逐条：编号 / v4 章节 / 缺什么 / 影响）。
3. 报告首部必须给出五字段：`DESIGN_VERDICT`（PASS/FAIL）、`BLOCKERS`（整数）、`ITEMS`（整数）、
   `RELAXATIONS_FOUND`（整数 + 逐条）、`READY_TO_IMPLEMENT`（yes/no）。
4. 必须复算 §10.2 的三项不变式（含 `NP_IDS` 零新增），并给出命令与输出。
5. 必须复核 `P-1…P-19` 与 `S21…S25` 的**可实施性**（在 rev12 的代码上能否落地），
   不得只核验文档自洽。
6. 若发现 v4 未落实某条 A13-*，**不得**用「设计已在 §0.2 声称落实」代替复算——必须给落点是哪一行、
   机检是哪一条、能否在 rev12 代码上执行。
7. **必须逐条复核 §11.8 的 12 项**（V7-1…V7-12）与 §11.8.2 的机械连带（M11…M18）：每行的 v6 锚点是否真实存在、
   旧文本/新文本是否与 v7 一致、是否另有未声明的改动；并复核 §11.8.4 的逐 hunk 表（行数 == `grep -c '^@@'`）与
   §11.9 的集合不变式。§11.7 的 9 项（V6-1…V6-9）与 §11.5.1 的 7 个 v4→v5 补登记同样逐条复核。**v10 追加**：必须逐条复核 §11.10 的 1 BLOCKER + 9 ITEM、§11.11 的 6 条 ITEM 与 §11.12 的 4 条 ITEM（逐条给落点行号、机检命令与读数），并复核 §11.12.2 登记的形状与结构证明；**v11 追加**：必须逐条复核 §11.13 的 7 条 ITEM（逐条给落点行号、机检命令与读数），并复核 §11.13.2 登记的形状、结构证明与三种 insert 口径。 **v12 追加**：必须逐条复核 §11.14 的 1 BLOCKER + 3 ITEM（逐条给落点行号、机检命令与读数），并复核 §11.14.2 登记的形状与结构证明、§11.14.3 的正向/负向对照（BLOCKER-1 的整文件检出能力：v12=0 / v11=3 / v10=1）。
8. **必须复核 §9.3 的 12 条 R**：六条被 v4 删除的 R-7…R-12 是否**逐字**恢复、8 处引用是否都能解析到存在的 R 行
   （§9.3 的两张表给了解析与机检口径）。

### 9.7 「可以开跑」的冻结前置（全部满足）

- P-1…P-19 全 PASS；
- V-1…V-22 全 PASS（`--self-test`、`--crosscheck`、`--self-check-mutation` 三件都跑）；
- **Gate 0-B1 用新的派生 producer 重采（24 块 / 23 停顿）**；Gate 0-BYTE 重采（三方对拍 + body）；
  Gate 0-X1/REAL 的 `INHERITANCE.json`；
- `--dry-run` 的 84 条消息两戳逐条核对；
- `R-1…R-12` **全 PASS**（12 条；逐条的机检方式见 §9.3 的两张表，v5 恢复 R-7…R-12）；`S21…S25` 全 PASS；
- `frame_spec.reference` 与 rev12 的 8 条 C 腿重算值一致；
- `H-decisions.md` 的 F-3/F-4/F-5/F-13 确认记录齐全；
- §10.1 的清单逐项勾选。

---

## §10 A13-15：冻结前置总清单与三项不变式

### 10.1 总清单（逐项给出可机检判据）

| # | 项 | v4 落点 | 可机检判据 |
|---:|---|---|---|
| 1 | A13-1 三处双向披露 | §2.4.1 S13-5′ / §2.6 P13-6′③ / §7.0 R13-7 | **S23** 六条断言（P-17 附带） |
| 2 | A13-2 producer 派生 + 三处登记 + 审计扩展 + 24 块重采 + 合成用例 | §2.4.3 P4 / §6.1 / §8.2 / §3.2 / §2.4.6 T-B3e | **S21**（①–⑨）+ Gate 0-B1 重采证据 + T-B3e 三处红 |
| 3 | A13-3 P1 重写 / 三条删除 / P1′ / 机器后果 / 禁止条款 / 4 用例 | §2.3.2 / §2.3.3 / §2.3.1 I13-6″ / §2.3.5 | T-PMI-1…5；V-21；R-11 |
| 4 | A13-4 纠正 + 机检 | §6.4 / §1.1 | **S24**（P-19 附带） |
| 5 | A13-5 删 240 | §2.4.1 S13-1′ / §2.4.5 / §3.5 的 5 条保留清单 | **S21** ① + S21⑦ + T-B3d |
| 6 | A13-6 两处披露 | §0.5(2) / §7.0 | **S23** ④⑤ + T-A6a/b |
| 7 | A13-7…A13-13 九条 | §3.7…§3.13 | 各自的 T-* + S25（A13-11） |
| 8 | 三项不变式 | §10.2 | 下列命令与结果 |
| 9 | A13-14 确认 | §0.5(3) / §4 | R-3 + S21 ① |
| 10 | A13-16 核验要求 | §9.6 | 独立 verifier 的五字段报告 |
| 11 | A13-17 范围闸门 | §0.6 / 附录 D | 附录 D 存在性检查 |
| 12 | **S 编号不冲突** | §9.4 | `grep -nE 'add\("S2[1-9]' rev12/scripts/selfcheck.py` **无输出**（S1–S20 已占用：S2 与 S20 都会命中宽松写法 `add("S2`） |
| 13 | **冻结散文披露（S13-1′.c）** | §2.4.1 / §7 F-13 / §7.0 | S23 ④ 的 `rule_b1.gate_sample_set` 子串 + `G3.5` 静态锚仍绿 |
| 14 | **v5 新增：3 BLOCKER + 8 ITEM + 1 RELAXATION 的闭合** | §0.7 闭合表 + §11（全部 12 项） | 逐行「v4 锚点存在 / 旧→新文本一致 / 无未声明改动」三查 |
| 15 | **v6 新增：verify5 的 2 PARTIAL + 7 新发现的闭合** | §0.8 闭合表 + §11.7（V6-1…V6-9 + M1…M10） | 逐行三查 + §11.7.3 的 34 行 hunk 表（行数 == `grep -c '^@@'`） |
| 16 | **v7 新增：verify6 的 12 条 ITEM 的闭合** | §0.9 闭合表 + §11.8（V7-1…V7-12 + M11…M18） | 逐行三查 + §11.8.4 的逐 hunk 表 + §11.9 的集合不变式（两者均已在 v7 上执行） |
| 17 | **v8 新增：verify7 的 1 BLOCKER + 9 ITEM 的闭合** | §11.10（10 项 + §11.10.3 聚合） | §11.10.3 的聚合检查（`rows 34 bad [] sum 524`；归一化/未归一化 hunk 数 34 / 34）+ 32 行改动面的结构比对 |
| 18 | **v9 新增：verify8 的 6 条 ITEM 的闭合** | §11.11（§11.11.1 的 6 项 + §11.11.6 改动面） | §11.11.3 的机检：附录 F-1 全行、§0.3 的 11 条逐条读数、§10.1 的版本行、`design_v9_*` 与自指串的零残留检查 + diff 形状（替换行数 / 插入块） |
| 19 | **v10 新增：verify9 的 4 条 ITEM 的闭合** | §11.12（§11.12.3 的 4 项 + §11.12.2 结构证明） | §11.12.3 的逐条 ITEM 机检（读数与结构证明见 §11.12.2）：附录 F-1 全行、§0.3 的 11 条逐条读数、V7-IDX 39 锚点、§10.1 的版本行、`design_v10_*` 与自指串、A13-15 三项不变式 + diff 形状（替换行数 / 插入块） |
| 20 | **v11 新增：verify10 的 7 条 ITEM 的闭合** | §11.13（§11.13.3 的 7 项 + §11.13.2 结构证明） | §11.13.3 的逐条 ITEM 机检（读数与结构证明见 §11.13.2）：附录 F-1 全行、§0.3 的 11 条逐条读数、V7-IDX 39 锚点、§10.1 的版本行、`design_v11_*` 与自指串、A13-15 三项不变式 + diff 形状（替换行数 / 插入块 / 三种 insert 口径） |
| 21 | **v12 新增：verify11 的 1 BLOCKER + 3 ITEM 的闭合** | §11.14（§11.14.3 的 4 项 + §11.14.2 结构证明） | §11.14.3 的逐条机检（读数与结构证明见 §11.14.2）：附录 F-1 全行、§0.3 的 11 条逐条读数、V7-IDX 39 锚点、§10.1 的版本行、`design_v12_*` 与自指串、A13-15 三项不变式 + diff 形状（替换行数 / 插入块 / 三种 insert 口径） |

### 10.2 三项不变式（本轮现算；命令与输出）

```bash
cd /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import hashlib, json
b = open('rev12/criteria.json','rb').read()
print(len(b), hashlib.sha256(b).hexdigest())
print(hashlib.sha256(b[:424455]).hexdigest(), b[:424455].count(b'\n'), repr(b[424455:424456]))
lines = b.split(b'\n'); seg = b'\n'.join(lines[2421:2461]) + b'\n'
print(hashlib.sha256(seg).hexdigest(), len(seg))
c = json.load(open('rev12/criteria.json'))
print(c['performance']['statistics_v84']['reason_priority'], len(c['performance']['statistics_v84']['reason_priority']))
print(list(c['performance']['statistics_v84']['gate_reason_closure'].keys()))
"
```

**实测输出（本轮）**

```text
432839 f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff
cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e 7263 b','
9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff 1246
['NP-REPORTING','NP-VOID','NP-PLATFORM','NP-BYTE','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-EFFICACY'] 8
['concurrency_x1','non_inferiority_latency','soak','non_inferiority_h1']
```

| 不变式 | 结果 |
|---|---|
| ① `criteria.json` 前 424,455 B 的 sha256 仍为 `cf1eb46a…d81e` | **成立**（本轮现算） |
| ② 第 2422–2461 行（40 行，含尾 LF）sha256 仍为 `9411e6e1…b5ff`，**1,246 B** | **成立**（本轮现算） |
| ③ **零新增 `NP-*`**：`NP_IDS`（`check.py:122`，8 个）与 `reason_priority` 逐项相同；`gate_reason_closure` 4 门不变 | **成立**（本轮现算） |

> 复算命令的 `check.py` 侧（第 ③ 项的第二半）：

```bash
grep -n 'NP_IDS = (' -A2 rev12/checks/check.py      # 122-123：8 个常量，无新增
grep -c 'NP-[A-Z][A-Z-]*' rev13/criteria.json       # 只允许既有 8 个 token（S23 里做集合相等，不做计数）
```

### 10.3 冻结前的最后一道人工确认（不可机检，必须留证）

1. F-3 / F-4 / F-5 / F-13 四条确认记录（谁、何时、原文）。
2. F-12 的二选一决定（rev12 归档 / 声明不计入）。
3. F-8 的 4 条非阻断项处置（修 / 不修 + 理由）。
4. §11 的差异清单：12 项（v4→v5）+ 9 项（v5→v6，§11.7）+ 12 项（v6→v7，§11.8）（谁复核、何时、逐行结论）。

---

## 附录 A：规范性格言 v7（每条一段，可直接实现）

```text
A.1′ G5.7（掩码与探针）
     payload_probe 的掩码必须调用 harness 的 hrana.mask_response 并以 masked 字节直接取 sha256
     （不得加长度前缀、不得另写掩码）；MASK_SPEC_ID 从 issue28.runner 导入；每采样必须记录
     status/bytes/masked_bytes/masked_sha256/mask_spec_id/span_count/span_keys 七项；顶层
     mask_declared 以规范形声明（键名集合相等 + 每键 value_kind/replacement_bytes 逐字节相等 + 忽略顺序,
     protobuf 另比 wire_type），禁止字符串直比；每个采样必须与锚键 raw.jsonl 的唯一参考值满足五个等式
     （sha / masked_bytes / span_count / span_keys 多重集 / mask_spec_id），无 raw 行的 key 由
     probe_spec.anchor_key 指向同形状的锚键；span 期望按 (scenario,protocol) 预登记八项，
     cursor 期望 duration=0、baton=1；同一份落盘 body 上 hrana / check.py / second_impl 三方必须给出
     相同的 sha 与 span 计数；任何 incomplete 采样不得读成 true；自检必须让「加 8 字节前缀」转红。

A.2′ G6.17（纪元键）
     一条 r84-leg:/r84-void: 提交属于本纪元当且仅当它同时声明本纪元 criteria_sha16 与 freeze=40 位；
     criteria 相同 freeze 不同者必须被点名排除，freeze 相同 criteria 不同者仍记 conflict⇒FAIL；
     路径触达交叉核对必须按 blob 是否为空分两类，要求「写入过真实行」的集合与本纪元腿提交集合严格相等，
     空 blob 创建至多 1 条且必须是冻结提交的祖先并早于第一条腿；freeze_commit 缺失时显式早退
     NP-INSTRUMENT，不得退化为只用 criteria_sha16；三条原断言逐字保留；路径写错必须红。

A.3′ PMI（预测量中断）
     指某槽位某次尝试在任何计时样本被记录前被外部终止；不是 void、不是 FAIL、不消耗重跑预算、
     不写 r84-void:、不改变 rerun_index。五项合取：① 中断快照（PROVENANCE.json 字段完整、
     中断时刻 leg_dir_file_count=0 且中断腿目录副本可重算为 0（除 0 字节 marker）、该尝试无 raw.jsonl、
     created_at 与首条审计相差≤5 s）；② 审计存在且测量动作 {statement,cursor_start,cursor_fetch} 计数 0；
     ③ launcher-stop 为 clean+terminal_proof_written+unresolved_operations=false+四子进程退出码 0+带 mac；
     ④ rerun_index==len(void_attempts) 且无 void 目录且无 r84-void: 提交；
     ⑤ 声明文件存在、created_at 逐字等于 launcher-startup-attempt.created_at、started_utc 是其秒截断、
     interrupted_utc 只要求不早于任何已记录动作并标注「无落盘墙钟」。禁止 mtime。
     P1′ 终局：LEDGER 恰好一行且 rerun_index==meta.rerun_index；void_attempts 不含 PMI
     （end_utc ≤ created_at 且终局 start_utc ≥ created_at）。
     每槽位≤1、每轮≤5；只有中断快照自相矛盾或超限才记既有 NP-INSTRUMENT（不改变门标签、不产生 FAIL）。
     PMI → 同槽位重跑 → 终局是允许路径，不得判 FAIL、不得产生任何 NP-*；不得把它读成证据伪造。

A.4′ B1（功效与运行点）
     B1 每腿计时样本的有效值只允许 480（60 是冻结字面量、**不是**允许值；本设计不提供降级通道）；块大小 20、块间 2.0 s、
     预热 1 不变；legs_order 与每臂每轮 4 腿不变；blocks 是 effective_samples//block_samples 的派生量（24），
     不得作为独立 override；冻结字面量与三类冻结来源必须交叉一致；三条断言
     effective_samples==480 / derived_blocks==24 / blocks==effective_samples//20；
     rule_b1.gate_sample_set / statistics.tm10 / derived_limits.tm10.note 的 240 描述只描述 m=60，
     B1 统计量的判定式是 k=floor(0.10n) 且 n 取实际样本数；这三处散文**不参与统计量求值、但被
     G3.5（check.py:2385-2391）静态锚定**，删改会让仪器门转红；运行点与 block_profile 由 checker 从
     metrics.json 与 raw.jsonl 自算并只写入 checker.json.frame，不参与任何门控；入框带 [32,59] 只在控制臂
     判定、不得收窄、出框轮照常判决并原样打印比值、不得重测；阈值/估计量/判定量全不变；
     必须内嵌功效表并同时披露「零效应 PASS 0.286→0.977、power@1.20 0.747→0.970」，且在条款里显式写出
     这两条**箭头记号**（自然语言保留）；三处（S13-5′/报告首页 ③/H-decisions R13-7）必须含同一组箭头记号
     且数值一致，缺一即 CheckerError、零新增 NP-*；**只有一组常量**（不存在降级组；§2.4.5）。

A.5′ soak（功效与归因）
     E1/E2/E3 定义、窗口、0.90 门槛、两臂判定、pacing 一律不变；每轮必须报告逐腿 E1/E2/E3、
     leave-one-out 与 single_leg_driver/driver_leg（报告项，不影响判决）；不得有任何
     「C 臂越界 ⇒ NP」「重测并池化」「交换性差 ⇒ NP」条款；判据必须内嵌功效披露并写明
     「soak PASS 是强证据、soak FAIL 不是（除非 F 臂越界）」；必须标注「配方未唯一化」并给区间；
     报告首页必须并列 GATE 与 ATTRIBUTION，ATTRIBUTION 无条件逐字写「唯一越界单元为 C 臂 E1 0.8969 /
     E3 0.8557」（实际单元不同则另起一行），且不改标签。

A.6′ 报告口径
     campaign-report.md 必须由 make_report.py 以「模板+facts」生成，checker 重跑生成器要求逐字节相等；
     模板只允许固定散文与 {{fact:path}}、不得含裸数字；facts 必须含 frame/soak_attribution/
     effective_sizes/conflicts 四组；首页固定打印 GATE、ATTRIBUTION、frame、EFFECTIVE SIZES（冻结行）、
     FROZEN ANCHORS、INTERRUPTIONS、CONFLICTS；禁止把 ATTRIBUTION 合并进 GATE。
```

---

## 附录 B：v2 → v3 条款索引（v4/v5 保留；逐行标注连带改动）

| v2 条款 | v3 条款 | 位置 | 差异 |
|---|---|---|---|
| B13-0 | B13-0 | §2.1 | 保留 |
| B13-1′ | B13-1′ | §2.1 | 保留（导入源已修正为 `runner.py:855`） |
| B13-2′ | B13-2′ | §2.1 | **改为规范形**（A13-11） |
| B13-3′ | B13-3′ | §2.1 | 保留（五等式） |
| B13-4′ | B13-4′ | §2.1 | 保留（三方对拍） |
| B13-5′ | B13-5′ | §2.1 | 保留（八项表 + cursor=0 duration） |
| B13-6′ | B13-6′ | §2.1 | 保留（四类变异） |
| B13-7′ | B13-7′ | §2.1 | 保留（scope 增补） |
| B13-8 | B13-8 | §2.1 | 保留（三态不变） |
| E13-1…E13-6′ | 逐字 | §2.2 | 保留 |
| I13-1′…I13-6′ | 逐字 | §2.3.1 | 保留；**新增 I13-6″**（禁止条款，A13-3(5)） |
| I13-2′ 的 P1 | **P1（重写）** | §2.3.2 | **中断快照**（A13-3(1)）；`.empty-dir-marker` 的正向断言是 **v3 已写、v4/v5 逐字保留**的（不是 v4 新增；v4 曾如此声称——v4 核验报告 ITEM-4，v5 已改为本句） |
| I13-2′ 的 P2/P3/P4/P5′ | 逐字 | §2.3.2 | 保留 |
| （无） | **P1′（新增）** | §2.3.2 | 终局判据（A13-3(3)） |
| I13-3′ | 逐字 + **机器后果表** | §2.3.3 | 新增注入点与三条性质（A13-3(4)） |
| I13-5′ | 逐字 + `.empty-dir-marker` | §2.3.4 | 空目录可入 MANIFEST |
| S13-1′（下限 240） | **S13-1′（只允许 480）** | §2.4.1 | **删 240**（A13-5） |
| S13-1′.a | 逐字 | §2.4.1 | 保留 |
| S13-1′.b | 逐字 | §2.4.1 | 保留 |
| （无） | **S13-1′.c（新增）** | §2.4.1 | 冻结散文的 m=60 描述（§0.2 第 15 行）；**v4 加「被 G3.5 静态锚」的准确表述**（ITEM-4） |
| S13-2′/S13-3′/S13-4′ | 逐字 | §2.4.1 | 保留 |
| S13-5′ | **S13-5′ + S13-5′.arrow + D13-1** | §2.4.1 | **补双向概率 + 箭头记号 + 三处一致性**（A13-1；v4 闭合 BLOCKER 1） |
| F13-1…F13-5 | 逐字 | §2.4.2 | 保留 |
| K13-1′/K13-2′ | 逐字 | §2.5 | 保留 |
| K13-5′ | **K13-5′（五点）** | §2.5 | **加 ATTRIBUTION 指名 + 配方未唯一化**（A13-12/A13-13）；**v4 撤回 E-3 的条件化**（ITEM-8） |
| K13-3/K13-4/R-2.5.b | 删除 | §2.5 删除表 | 不变 |
| P13-1′…P13-5′ | 逐字 | §2.6 | 保留 |
| P13-6′③（尺寸+锚） | **P13-6′③（唯一冻结行）+ ③b（锚）** | §2.6 | **A13-1**；v4 曾加「降级形态」，**v5 撤回**（v4 核验报告 ITEM-1） |
| T-B5b「回放 (a)(b)」 | **T-B5b「回放 (a)+锚键」+ T-B5g** | §3.7 | **A13-7** |
| 新增自检「S15」 | **S21–S25** | §9.4 | **编号冲突修正**（§0.2 第 14 行） |
| `supersedes_freeze_sha256=2bdbda18…` | **`a21a250b…`** | §6.4 | **A13-4** |
| §2.3.6 降级「240 或 480」 | **不提供降级通道（只允许 480）** | §2.4.5 | **A13-5**；v4 曾补「降级披露的三处改写」，**v5 撤回**（v4 核验报告 ITEM-1） |
| T-B3d「240 合法」 | **T-B3d「240/60 必须被拒」** | §2.4.6 | **A13-5** |

## 附录 C：本轮实际执行的复算命令与输出摘要

> 全部只读；python 一律 `PYTHONDONTWRITEBYTECODE=1 python3 -B`；cwd 不在任何 `rev*` 目录内；
> `rev12/` 下 `__pycache__`/`.pyc` 计数保持 0（C-8）。本轮**未**运行 `plan.py`。
> **v5 对 C-1…C-10 的改动只有三类**：把 C-1 的 HEAD 行改成**非判据的参考记录**（v4 核验报告 ITEM-6：
> HEAD 会随仓库前进，不能作「本轮」断言）；修正 C-6 的「19 vs 18」归因（v4-ITEM-8）；把文件名改成 v5。
> **复算本身不依赖 git HEAD**：所有输入都是 `rev12/` 的字节，任何时候重跑都应得到同一输出。

### C-1 身份、A1/A2、三份裁决、rev12 冻结件

```bash
cd /private/tmp/r84-construction/wt && git rev-parse HEAD && git status --porcelain | wc -l
cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
wc -lc rev12/freeze.txt rev12/freeze.json rev12/criteria.json
shasum -a 256 rev12/freeze.txt rev12/freeze.json round-r84-rev13-ruling*.md rev11/freeze.txt
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import hashlib
b=open('rev12/criteria.json','rb').read()
print(len(b), hashlib.sha256(b).hexdigest())
print(hashlib.sha256(b[:424455]).hexdigest(), b[:424455].count(b'\n'), repr(b[424455:424456]))
lines=b.split(b'\n'); seg=b'\n'.join(lines[2421:2461])+b'\n'
print(hashlib.sha256(seg).hexdigest(), len(seg))
print(hashlib.sha256(b'\n'.join(lines[2421:2461])).hexdigest(), len(b'\n'.join(lines[2421:2461])))
"
```

输出（本轮）：

```text
HEAD(写稿时观测；**非判据**，复算不依赖它)=a029d6a6f34cb7f6ab8f463d90d19645b878cc00   branch=round/r84-construction   porcelain=48（全为 `??`，无 tracked 改动；其中 `rev12/**` 与 `rev12-run/**` 计数 = 0）
rev12-run / rev12 的 porcelain 计数 = 0

   140   11706 rev12/freeze.txt
   251   11454 rev12/freeze.json
  7357  432839 rev12/criteria.json

a21a250b0ca0474f254d50e0df112911c15d3d1354b9a5649d5442d0ac2cf8c0  rev12/freeze.txt
f70b59f4e2a2a48f5c752a43a93e74a34fe9b6f5ab681245cb91c31a5ea33e4e  rev12/freeze.json
2eff0acf4f5f73e189470231cb4b416116a5fd06d830b7b952e093254fa4b3fb  round-r84-rev13-ruling.md        (69 换行 / 5167 B)
4726b63d4e5fd6970b8a53347382567973f9fb119f7aab6735abc8b5c66dc511  round-r84-rev13-ruling-d1-d5.md  (52 / 4561)
194ac35947e0ad71de9277bce3550b2f5ab228204c35dd4a888c3ab2af561dde  round-r84-rev13-ruling-v2verify.md (169 / 15445)
2bdbda18c3e4a83fee3ffbc7e91af06db24478053164a35f223c917adf9966ef  rev11/freeze.txt

432839 f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff
cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e 7263 b','
9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff 1246
6d295a836f87fa9df9132cfd7e0f7eee87d46bfce151fa77f22898adafb5978f 1245
```

`rev12/freeze.txt:15` 的 `supersedes_freeze_sha256=2bdbda18…` 与 `rev11/freeze.txt` 的 sha256 **相同**
（本轮实测 `2bdbda18c3e4a83fee3ffbc7e91af06db24478053164a35f223c917adf9966ef  rev11/freeze.txt`）
⇒ 该字段语义 = 上一纪元同名冻结件（A13-4 的依据）。
**`wc -l` 与 `b.count(b"\n")` 对三份裁决全部相等**（三件都以 LF 结尾）：69 / 52 / 169。

### C-2 NP 词表与闭包

```bash
sed -n '112,124p' rev12/checks/check.py
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import json; c=json.load(open('rev12/criteria.json'))
s=c['performance']['statistics_v84']
print(s['reason_priority'], len(s['reason_priority']))
print(list(s['gate_reason_closure'].items()))
"
```

输出：

```text
NP_REPORTING/NP_VOID/NP_PLATFORM/NP_BYTE/NP_INSTRUMENT/NP_NOT_RUN/NP_TAIL/NP_EFFICACY
NP_IDS = (…8 个…)
['NP-REPORTING','NP-VOID','NP-PLATFORM','NP-BYTE','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-EFFICACY'] 8
concurrency_x1: 5 项 / non_inferiority_latency: 7 项 / soak: 3 项 / non_inferiority_h1: 6 项
```

### C-3 B1 功效（§5.2）

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import math
Phi=lambda z:0.5*(1+math.erf(z/math.sqrt(2)))
CV60=0.168; K=4.0; INFL=1.10
def sd(m): return math.sqrt(2)*(CV60*math.sqrt(60.0/m)/math.sqrt(K))*INFL
for m in (60,120,240,480):
    s=sd(m)
    print(m, round(s,4),
      round(1-Phi(math.log(1.10)/s),4), round(1-(1-(1-Phi(math.log(1.10)/s)))**2,4),
      round(Phi(min(math.log(1.10), math.log(1.20)-1.96*s)/s),4),
      round(Phi(min(math.log(1.10), math.log(1.20)-1.96*s)/s)**2,4),
      [round(1-Phi((math.log(1.10)-math.log(d))/s),3) for d in (1.15,1.20,1.30)],
      round(math.exp(1.96*s),4))
"
```

输出：

```text
60  0.1307 0.2329 0.4115 0.2861 0.0819 [0.633, 0.747, 0.899] 1.2919
120 0.0924 0.1512 0.2795 0.5053 0.2553 [0.685, 0.827, 0.965] 1.1985
240 0.0653 0.0723 0.1394 0.7969 0.6350 [0.752, 0.909, 0.995] 1.1366
480 0.0462 0.0196 0.0387 0.9765 0.9536 [0.832, 0.970, 1.000] 1.0948
```

⇒ A13-1 冻结格式里的 `zero-effect PASS 0.286→0.977` 与 `power@1.20 0.747→0.970` **逐位复现**
（0.2861→0.286、0.9765→0.977、0.7473→0.747、0.9702→0.970）；两轮值 0.0819→**0.082**、0.9536→**0.954**。
**两轮列的两条公式**：第 4 列是 `1-(1-p)²`（并集），第 5 列是 `p²`（交集）——见 §5.1 的 ITEM-5 更正。

**T-D1d 的反向复算（CV=0.150）**：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import math
Phi=lambda z:0.5*(1+math.erf(z/math.sqrt(2)))
s=math.sqrt(2)*(0.150*math.sqrt(60.0/480)/2.0)*1.10
print(round(s,6), round(Phi(min(math.log(1.10), math.log(1.20)-1.96*s)/s),4), round(1-Phi((math.log(1.10)-math.log(1.20))/s),4))
"
```

→ `0.041250 0.9896 0.9826` ⇒ 三位小数 **0.990 / 0.983**（v3 写 0.986/0.976，见 §3.1 的 ITEM-6 更正）。

尾率（同一脚本的第二段）：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import math
Phi=lambda z:0.5*(1+math.erf(z/math.sqrt(2)))
z95=1.6448536269514722; z80=0.8416212335729143; p0=129.0/480
for m in (60,240,480):
    n=m*4; se0=math.sqrt(2*p0*(1-p0)/n); mde=(z95+z80)*se0
    out=[]
    for d in (0.05,0.0667):
        p1=p0+d; se1=math.sqrt((p0*(1-p0)+p1*(1-p1))/n)
        out.append(Phi((d-z95*se0)/se1))
    print(m, n, round(mde*100,2), round(out[0],4), round(out[1],4))
"
```

输出：

```text
60  240  10.06 0.3450 0.5013
240 960  5.03  0.7897 0.9451
480 1920 3.56  0.9643 0.9983
```

敏感性（§5.4）：`CV=0.1706` ⇒ `0.2789→0.9730 / 0.7440→0.9682`；`CV=0.1909` ⇒ `0.2320→0.9349 / 0.7211→0.9513`。

### C-4 soak（§1.3(f)、§5.5）

```bash
# E1/E2：每腿按 (worker, block, offset) 排序，取每客户端首 80 / 尾 80 的 duration_ns；
#       E1 = Σfirst/Σlast（跨客户端、跨腿），E2 = mean(per-leg first/last)
# E3  ：x1s-*/soak/summary.json 的 blocks[*].throughput_qps，去掉 warmup，前 3 / 后 3，跨 4 腿池化
# R   ：Σrequests / Σ(wall_ms/1000)（F 臂 / C 臂）
```

输出：

```text
r1 C: E1=0.9971 E2=1.0085 E3=0.9267   r1 F: E1=1.0942 E2=1.1277 E3=1.0728
r2 C: E1=0.8969 E2=0.9641 E3=0.8557   r2 F: E1=1.0714 E2=1.0983 E3=1.0448
R_round: r1=1.0820  r2=1.1968
⇒ 唯一越界单元 = r2 C 的 E1 与 E3
```

> 用「每块 qps 的算术均值」替代「Σreq/Σwall」会得 E3 = 0.8840（r2 C）——**不是**冻结口径；
> 必须用 `summary.blocks[*].throughput_qps`（`check.py:x1s_e3`）。本轮两种口径都算过，冻结口径给 0.8557。

### C-5 probe 形状与跨产物锚（§1.3(a)(b)）

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import json,glob,os,collections
fs=collections.Counter(); per=collections.defaultdict(list)
for ld in sorted(glob.glob('rev12/legs/*')):
    mp=os.path.join(ld,'meta.json')
    if not os.path.exists(mp): continue
    m=json.load(open(mp)); p=m.get('payload_probe') or {}
    fs[tuple(sorted((p.get('samples') or [{}])[0].keys()))]+=1
    shas=[s.get('masked_sha256') for s in (p.get('samples') or [])]
    per[(m['scenario'],m['protocol'])].append(len(set(shas)))
print(dict(fs))
for k,v in sorted(per.items(), key=lambda x: str(x[0])): print(k, len(v), v, sum(v))
"
```

输出：

```text
{('bytes','masked_sha256','status'): 84}                      ← 84/84 腿都只有这三个字段
B1.batch-20|json-pipeline      16 腿  每腿 [1]×16            键级 16
F1.select-1|json-pipeline      12 腿  每腿 [1]×12            键级 12
F1.select-1|protobuf-pipeline  12 腿  每腿 [3]×12            键级 36
H1.content-20mb|json-cursor     8 腿  每腿 [1]×8             键级 8
L1.list-20|json-pipeline        8 腿  每腿 [1]×8             键级 8
W1.insert|json-pipeline         8 腿  每腿 [1]×8             键级 8
X1L.ladder|json-pipeline        4 腿  每腿 [1]×4             键级 4
X1S.c8-sustained|json-pipeline 16 腿  每腿 [1]×16            键级 16
键级合计 = 108
```

每 key 的 `(response_masked_bytes, span_count, span_keys)` 单值：见 §1.3(b) 的表（B1 4789/20/20×dur、
F1j 305/1/dur、F1pb 40/1/field-8、H1 20608501/1/baton、L1 15620/1/dur、W1 242/2/rowid+dur、X1L 305/1/dur）。

**B13-3′(a) 的回放（A13-7 的 20 红 / 64 绿，本轮实测）**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'
# 每 key 的 raw 唯一参考值 (sha, bytes, span_count, span_keys)；
# 每条腿：全部 probe 采样的 masked_sha256 都必须等于锚键参考 sha（X1S 锚到 F1j）
PY
```

输出：

```text
red 20 green 64
red by key: {('F1.select-1','protobuf-pipeline'): 12, ('W1.insert','json-pipeline'): 8}
```

### C-6 literal-consumer 枚举（§3.2；**v4/v5 用全量逐 token 枚举，含 `check.py`**）

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import tokenize, io, glob, os
NAMES={"SAMPLES","BLOCKS","EXPECTED_SAMPLES","B1_PACING_BLOCKS","BLOCK_SAMPLES","block_samples"}
for path in sorted(glob.glob('rev12/legs/scripts/*.py')) + ['rev12/checks/check.py']:
    src=open(path,encoding='utf-8').read()
    name=[]; lit=[]
    for t in tokenize.generate_tokens(io.StringIO(src).readline):
        if t.type in (tokenize.COMMENT, tokenize.STRING): continue
        if t.type==tokenize.NAME and t.string in NAMES: name.append((t.start[0], t.string))
        if t.type==tokenize.NUMBER and t.string in {'60','240'}: lit.append((t.start[0], t.string))
    print(os.path.basename(path), 'NAME', len(name), name)
    print(os.path.basename(path), 'LIT ', len(lit),  lit)
EOF
```
> **扫描规则（与 §2.4.3 的 `rule` / §3.2 / S21② 逐字相同）**：`tokenize` 分词后丢弃 `COMMENT` 与 `STRING`（docstring 与其它字符串常量）；
> 目标 A = 整数 `60` / `240`，目标 B = 六个尺寸名，目标 C = `gate0_b1.py` 的 AST 断言。下表是 **rev12 基线**输出（基线不随 v6 改动）。

输出（本轮实测；只列有命中的文件）：

```text
check_invariants.py NAME 2 [(26,'EXPECTED_SAMPLES'), (49,'EXPECTED_SAMPLES')]   LIT 1 [(30,'60')]
gate0_b1.py         NAME 12 [(38,'BLOCKS'),(39,'BLOCK_SAMPLES'),(41,'SAMPLES'),(41,'BLOCKS'),
                             (41,'BLOCK_SAMPLES'),(61,'SAMPLES'),(62,'BLOCK_SAMPLES'),(70,'BLOCKS'),
                             (71,'BLOCK_SAMPLES'),(71,'BLOCK_SAMPLES'),(79,'BLOCKS'),(79,'BLOCK_SAMPLES')]
                    LIT 0
legrun.py           NAME 4 [(49,'SAMPLES'),(68,'B1_PACING_BLOCKS'),(265,'SAMPLES'),(267,'SAMPLES')]
                    LIT 1 [(53,'60')]
leglib.py           NAME 0                                                      LIT 1 [(372,'60')]
aggregate_selfcheck.py NAME 0                                                   LIT 1 [(111,'60')]
aggregate.py        NAME 0                                                      LIT 0
plan.py / gate0_x1.py / r84_campaign.py / resource_check.py  NAME 0             LIT 0
check.py            NAME 0                                                      LIT 19 [
   926,'60' 1636,'60' 1636,'60' 2401,'60' 2401,'60' 4359,'60' 4382,'60' 4515,'60' 4656,'60'
   6891,'60' 7374,'240' 7375,'240' 7589,'60' 7589,'60' 8525,'240' 8548,'240' 8552,'240'
   8571,'60' 8572,'60']
```

**汇总（与 §3.2 的表逐行一致）**

```text
legs/scripts/*.py : 18 站点 / 22 命中   （名字 18 + 字面量 4）
check.py          : 16 站点 / 19 命中   （名字 0  + 字面量 19）
合计（基线）      : 34 站点 / 41 命中
must_disappear    :  4 站点 /  6 命中   （check_invariants.py:30、gate0_b1.py:41、legrun.py:53、legrun.py:68）
modified          :  1 站点  (+1 命中)  （gate0_b1.py:38：1 → 2）
改动后            : 30 站点 / 37 命中
G2.3b delta       :  0 站点 / +1 命中   （check.py:1636 追加 frozen == 60；该行 60 计数 2→3）
```

> **复算与 v3 报告「19 vs 18」的差异（必须记明；v4 核验报告 ITEM-8）**：v3 核验报告的标题写「19 处名字命中」，
> 但**它自己列出的枚举逐项相加就是 18**（`check_invariants.py` 2 + `gate0_b1.py` 12 + `legrun.py` 4 = 18）。
> ⇒ `19` 是**该报告标题里的算术笔误**，**不是**「`gate0_b1.py:71` 与 `:79` 各多记 1 处」（v4 的这个归因是错的，
> v5 已改）。v5 复算为 **18 处名字命中 + 4 处字面量**（`legs/scripts/*.py`）＋ `check.py` 的
> **19 处字面量命中 / 0 处名字命中**；报告未把 `check.py` 计入总数，这一点成立。
> v3 的 C-6 脚本本身也不完整（名字集漏了 `BLOCK_SAMPLES`/`block_samples`，且没有扫 `check.py`）——
> 这正是 BLOCKER 2 的一部分。依据：上表的逐 token 枚举（本轮独立复跑：41 hits / 34 pairs / 37 triples）。

### C-7 PMI 的落盘字段（§1.3(e)）

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import json,collections,datetime as dt
run='<rev12 的中断 run dir>'   # /private/tmp/r84-stageA-exec/runs-interrupted/perf-h1-json-cursor-f-r2-1-20261109T180214Z
pl=json.loads(json.load(open(run+'/launcher-startup-attempt.json'))['payload']); print(pl['created_at'])
ev=[json.loads(l)['payload']['event'] for l in open(run+'/audit/events.json')]
print(len(ev), collections.Counter(e.get('action') for e in ev), ev[0]['timestamp_ms'], ev[-1]['timestamp_ms'])
"
```

输出：`created_at=2026-11-09T17:59:42.410941+00:00`；`379` 条；`query 368 / open 1 / bootstrap 10`；
首条 `1794247182604`（差 **0.193 s**）；末条 `1794247193337`；
`INTERRUPTION-leg53.json` 的 `started_utc=17:59:00Z` 比落盘值早 **42 s**。

### C-8 Gate 0-B1 现状与卫生

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import json,glob
for p in sorted(glob.glob('rev12/legs/_gate0-b1-run*/run.json')):
    print(p, json.load(open(p))['pacing'])
"
find rev12 rev12-run -name '__pycache__' -o -name '*.pyc' | wc -l
```

输出：三条 `blocks=3 / block_samples=20 / timed_seconds≈4.2 / pause_observed 2 条`；
`__pycache__`/`*.pyc` 计数 **0**。本轮未启动栈、未测量、未做任何 git 写操作。

### C-9 本文件自身的身份（写完后现算；**不写回本文件**）

```bash
# 本文件 = v12（冻结本体）；被取代设计 v11 的身份见 §11.14.1
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive; V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"
shasum -a 256 "$V12"
wc -lc "$V12"
```

结果**不回填本文件**（文件无法包含自身的 sha256）：由冻结脚本把 `design_v12_sha256` / `design_v12_lines` /
`design_v12_bytes` 写进 `rev13/H-decisions.md` 的 `## 设计身份` 段与 `freeze.txt` 第二段（§6.4）。
交付回执里给出同一组值。**字段名不得再用 `design_v11_*` / `design_v10_*`**（前者是 v11 的自指字段、后者是 v10 的自指字段；
沿用任何一个都会产出「文件名 v12 + 哈希 v11/v10」的自相矛盾冻结记录；旧字段 `design_v7_*` 填入的是 v7 的 sha，`design_v9_*` 填入的是 v9 的 sha）。**不引入 `design_v8_` 字段**：v8 从未被用作自指字段，v8 的自指误用是 `design_v7_*`（§11.10.1 的 ITEM-1）。

### C-10 `240` 的行级计数（§3.5 的 ITEM-3 依据）

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive; cd "$D"
grep -c '240' rev13-design/rev13-criteria-amendments-design-v3.md
```

v3 实测 **53 行**——因此 v3 的两句（「v3 共 5 处」「除上表外不保留任何 `240` 字样」）按字面都不成立。
v5 **不**为自己的 `240` 行数设断言（本节的文字本身会改变该计数，属自指）；可判定的部分是
**S21⑦**（`effective_sizes.json` 不含整数 `240`，`effective_value == 480`）与 §3.5 的
「**判据性取值 0 处**」这一可人工复核的分类声明。

---

## 附录 D：范围外提案（**未获授权、不得随 v7 冻结**）

> A13-17 要求：任何超出「R13-1…R13-10 + A13-1…A13-13 的最小改动」的项必须单列在本附录，
> 且**不得**被正文引用为结论。以下提案**全部未获授权**，v4 不实施、不依赖、不把它们写进任何判据。

| # | 提案 | 为什么诱人 | 为什么越界 |
|---:|---|---|---|
| D-1 | 把 `x1s_legs_per_arm_per_round` 4→8 | soak 的零效应非 PASS 可从 0.69–0.75 降到约 0.5 | 改冻结字面量 ⇒ 改样本集合/统计口径（R13-2 已明确不批准同方向） |
| D-2 | 给 `payload_probe` 提高 `comparisons`（3→10） | 更易发现低频漂移 | 改 `gate_rule[1]` 的判据（新收紧，但没有裁决授权） |
| D-3 | 用实测 24 块 `sd_log` 反向重定功率表 | 更准确 | A13-6 明确禁止「先实测再定阈值」的事后调参空间 |
| D-4 | 让 `frame` 参与门控（`NP-FRAME` 或 G4 项） | 运行点漂移会被看见 | R13-1 明确不批准；会改判决标签 |
| D-5 | 把 PMI 的 `interrupted_utc` 改为读 mtime | 有落盘对照 | R13-4(1)/R13-8 明确禁止 mtime |
| D-6 | 把 Gate 0-B1 的 `BLOCK_SAMPLES` 也改为可配置 | 「统一派生」 | 冻结 `must_not`：「运行时调整块大小或停顿」；R13-5 未授权 |
| D-7 | 把 `b1_samples_per_leg` 的冻结字面量从 60 改成 480 | 最干净 | 会破坏 A1 前缀（R13-5 的硬约束）——v4 采用**有效视图**正是为了避开它 |
| D-8 | 为 rev12 的 84 腿补一次 PMI 判定（追认） | 统一口径 | 纪元判决不重判、不追溯（本轮的总则） |

---

## 附录 E：裁决冲突 / 不可行项（若有则逐条给证据与最小替代）

**结论：无「技术上不可实现」或「自相矛盾」的裁决项。** 下面两条是**表述精度问题**，v4 已按最小、
不改判决的方式落实；列在此处供协调者复核（**不需要**额外授权，但需要知道我的读法）。

| # | 裁决原文 | 事实 | v4 的读法与处置 | 是否改判决 |
|---:|---|---|---|---|
| E-1 | A13-10：「与 `gate0_b1.py` 的输出格式**逐字一致**」 | `gate0_b1.py` **不打印**该失败报文；它打印 `{"runs":[… "pauses": N …]}`；产生报文的是 `check.py` 的 `gate0_frame_check`（`"%s: %d pauses observed, expected %d"`） | 同时核验**两侧**：producer 的 `len(pause_observed)==23`（**在重采证据 `run.json` 上**，S21⑤）与 consumer 的格式串渲染（S21④）。这样「与脚本实际格式一致」的意图被完整覆盖 | 否 |
| E-2 | A13-1 第 4 条：「V 编号按既有 V1–V25 空间分配」 | 机检必须落在 `scripts/selfcheck.py`，而该文件用的是 **S 编号**（且 S15–S20 已被占用） | 机检 = **S23**；验证项 = **V-19**。两者都未占用，且在设计中标明（§3.1 的说明块） | 否 |
| ~~E-3~~ | ~~A13-12：`ATTRIBUTION` 行写「唯一越界单元为 C 臂 E1 0.8969 / E3 0.8557」~~ | 这两个数是 **rev12 的**实测值 | **v4 撤回 v3 的条件化**（核验报告 ITEM-8）：该串**无条件逐字出现**（§2.5 K13-5′ 第 4 条 / §2.6 P13-5′ / §7.0 A13-12 条目）；若 rev13 自己的越界单元不同，**另起一行**打印实际单元，**不改写**这一行，`GATE` 不受影响 | 否 |

> 另有一处**范围说明**（不是冲突）：A13-3 的 P1 要求 `INTERRUPTION.json.created_at`，而 rev12 的
> `INTERRUPTION-leg53.json` 没有该字段。v4 的处理是：**rev12 的中断证据不适用 rev13 的 I13-***
> （纪元判决不重判；它是 prior epoch 证据，见 §1.3(e) 的注）。若协调者要求对它追认，则它会在 P1 上
> 失败（缺 `created_at` 与 `PROVENANCE.json`）——这是**追溯**，超出本纪元范围，v4 不做。

---

## 附录 F：本文件的**可机检锚点索引**（供「逐条落实位置」核对；**v5 改为锚点式；v6 增 F-2 的锚点 → 行号表**）

> **ITEM-12 的更正**：v3 的附录 F 绝大多数行写「见 `grep -n …`」而无实际行号，作为「逐条落实位置」
> 的索引**不可机检**。行号会随任何一次编辑漂移，且本文件的行号无法在写完后回填（自指）。
> v4 改为**锚点式**：每行给「唯一子串」与「期望命中行数」，用 `grep -nF` 即可机检；命中数不符
> ⇒ 锚点漂移（必须更新本表，而不是改判）。

| 定位 | 唯一子串（`grep -nF`） | 期望命中行数 |
|---|---|---:|
| 头部标记 | `DESIGN_VERSION: v12` | 5 |
| 头部 supersedes | `本文件 supersedes v1、v2、v3、v4、v5、v6、v7、v8、v9、v10 与 v11` | 2 |
| §0.1 | `### 0.1 一句话` | 2 |
| §0.2 | `### 0.2 v2 → v3 变更摘要` | 2 |
| §0.3 | `### 0.3 三条硬边界` | 4 |
| §0.4 | `### 0.4 全量落实表` | 2 |
| §0.5 | `### 0.5 「零新增放宽」声明` | 2 |
| §0.6 | `### 0.6 范围闸门` | 2 |
| §0.7 闭合表 | `### 0.7 闭合表` | 2 |
| §0.8 v6 闭合表 | `### 0.8 v5 → v6 闭合表` | 3 |
| §1.1 | `### 1.1 冻结身份` | 2 |
| §1.2 | `### 1.2 rev12 判决` | 2 |
| §1.3 | `### 1.3 本轮新增的独立复算` | 2 |
| §1.4 | `### 1.4 需要逐字引用的判据原文` | 2 |
| §2.1 | `### 2.1 `byte_probe_v13` | 2 |
| §2.2 | `### 2.2 `epoch_key_v13` | 2 |
| §2.3 | `### 2.3 `premeasurement_interruption_v13` | 2 |
| §2.4 | `### 2.4 `b1_power_v13` | 2 |
| §2.5 | `### 2.5 `soak_power_v13` | 2 |
| §2.6 | `### 2.6 `report_caliber_v13` | 2 |
| §3 | `## §3 v2 → v3 逐条变更` | 2 |
| §4 | `## §4 判决可达性自审表` | 2 |
| §5 | `## §5 功效与样本量` | 2 |
| §6 | `## §6 冻结身份链` | 2 |
| §7 | `## §7 H-decisions 的内容清单` | 2 |
| §8 | `## §8 实施顺序与最小改动面` | 2 |
| §9 | `## §9 验证标准` | 2 |
| §10 | `## §10 A13-15：冻结前置总清单` | 2 |
| §11 | `## §11 差异清单` | 5 |
| §11.7 v5 → v6 清单 | `### 11.7 v5 → v6 差异清单` | 4 |
| 附录 A | `## 附录 A：规范性格言` | 3 |
| 附录 B | `## 附录 B：v2 → v3 条款索引` | 2 |
| 附录 C | `## 附录 C：本轮实际执行的复算命令` | 2 |
| 附录 D | `## 附录 D：范围外提案` | 4 |
| 附录 E | `## 附录 E：裁决冲突` | 2 |
| 附录 F | `## 附录 F：本文件的**可机检锚点索引**` | 3 |
| 附录 F-2 锚点表 | `### F-2 §0.7 的文本锚点机检表` | 3 |
| S13-5′ 的箭头条款 | `S13-5′.arrow` | 6 |
| S23 的连续散文断言 | `三处一致 + 箭头记号 + 连续散文` | 2 |
| literal-consumer 唯一清单 | `checks/literal_consumers.json` | 14 |
| 两轮 FAIL 公式 | `P(FAIL 两轮) = 1 − (1 − P(FAIL 单轮))^2` | 2 |
| 去重键（pair） | `dedup_key` | 15 |
| R-7 的六句式 | `FAIL 记为 PASS` | 2 |
| R-12 的身份链 | `身份链不跳纪元` | 2 |
| 逐文件内容钉 | `per_file_token_multiset` | 19 |
| §9.3 的两张表 | `每条 R 的机检方式` | 4 |
| RELAX-1 恢复声明 | `RELAX-1：R-7…R-12 的逐条恢复` | 2 |
| BLOCKER-1 的更正块 | `A1 的 BLOCKER-1 更正` | 3 |
| 改动后的 30 站点表 | `改动后的 30 站点推导表` | 3 |
| §0.9 v7 闭合表 | `### 0.9 v6 → v7 闭合表` | 3 |
| §11.8 v6 → v7 清单 | `### 11.8 v6 → v7 差异清单` | 2 |
| §11.8.4 逐 hunk 表 | `#### 11.8.4 逐 hunk 覆盖表` | 3 |
| §11.9 覆盖的传递性 | `### 11.9 覆盖的传递性` | 2 |
| §11.10 v7 → v8 清单 | `### 11.10 v8 修复清单` | 2 |
| §11.11 v8 → v9 清单 | `### 11.11 v9 修复清单` | 2 |
| §11.12 v9 → v10 清单 | `### 11.12 v10 修复清单` | 2 |
| §11.13 v10 → v11 清单 | `### 11.13 v11 修复清单` | 2 |
| §11.14 v11 → v12 清单 | `### 11.14 v12 修复清单` | 2 |
> **计数口径（必须读）**：上表的「期望命中行数」**包含本表与 F-2 的自指**（同一子串在 F-1 行、F-2 行各出现一次时都计入）——
> 例如每个章节标题在正文出现 1 次、在 F-1 出现 1 次，若 F-2 也引用它则为 3 次。因此：
> ① 这些数字是**本文件写成时**的实测值（`grep -cF` 口径）；② 任何改动（包括改本表或 F-2）都可能改变计数，改动者必须同步更新；
> ③ 判定不许「就近取整」：`grep -cF` 的结果必须**逐字相等**；④ F-2 的「v6 行号」列由同一份文本现算，改行即须重算。
### F-2 §0.7 的文本锚点机检表（锚点 → v5 行号 → **v7 行号**；行号 + 行 sha12 双查）

> 本表把 **§0.7 的 48 个唯一 `L<n>` 锚点**逐条变成可机检的五元组（v5 行号 / v5 行 sha256 前 12 位 / v7 行号 /
> v7 行 sha256 前 12 位 / 该行在全文的同文处数）。**48 与 §0.7 表体的唯一锚点数逐项相等**（见检查 ④）。
> **自检方式（逐行、可脚本化，不依赖子串唯一性；sha12 一律为「**不含行尾 LF**」口径——v6 曾把含 LF 的
> `awk 'NR==<n>'` 与不含 LF 的表值混用，导致 45/45 行全不符，verify6-ITEM-05）**：
> ① `awk 'NR==<v5 行号>{printf "%s",$0}' rev13-criteria-amendments-design-v5.md | shasum -a 256 | cut -c1-12`
>   必须等于表中 v5 的 sha12（**不要**用 `awk 'NR==<n>'`——那会带上行尾 LF）；
> ② 对「v7 行号」列的每个数字 m：`awk 'NR==m{printf "%s",$0}' <v7> | shasum -a 256 | cut -c1-12` 必须等于表中 v7 的 sha12；
> ③ 「同文处数」列 = 该行内容在全文的**逐字相同行数**（`grep -cxF` 口径，精确整行）；> 1 的条目（A1 输出同时在 §10.2 与附录 C-1）
>   只校验 ① ② 的相等性，另用它复核处数；
> ④ **集合相等**：`set(本表「锚点」列) == set(§0.7 表体的全部唯一 L<n>)`，且 `len == 48`（v6 只有 45 行、缺
>   L2087 / L2100 / L2964，并因此使 N-6 的反向测试「改回 L2099 ⇒ F-2 红」不成立——verify6-ITEM-04）。
> 任一行不符 ⇒ **锚点漂移**，必须更新本表（不得改判）。
| 锚点 | v5 行号 | v5 行 sha256（前 12） | v7 行号 | v7 行 sha256（前 12） | 同文处数 |
|---|---:|---|---:|---|---:|
| L46 | 46 | `b9408afe3d3c` | 86 | `975509bfdf97` | 1 |
| L84 | 84 | `8e08e2dea41d` | 127 | `8e08e2dea41d` | 1 |
| L210 | 210 | `20a566f18349` | 312 | `20a566f18349` | 1 |
| L735 | 735 | `6f0e03c3c23c` | 841 | `6f0e03c3c23c` | 1 |
| L806 | 806 | `a40689369a43` | 912 | `a40689369a43` | 1 |
| L917 | 917 | `85f09a57aea9` | 1023 | `85f09a57aea9` | 1 |
| L1042 | 1042 | `4128ba4a8687` | 1148 | `4128ba4a8687` | 1 |
| L1055 | 1055 | `fa0b08987dc0` | 1161 | `fa0b08987dc0` | 1 |
| L1150 | 1150 | `70f1c68917fb` | 1256 | `70f1c68917fb` | 1 |
| L1202 | 1202 | `d8f03dae66d0` | 1308 | `d8f03dae66d0` | 1 |
| L1213 | 1213 | `ed42491ec4b7` | 1320 | `ed42491ec4b7` | 1 |
| L1359 | 1359 | `d9669bf9ef7e` | 1468 | `d9669bf9ef7e` | 1 |
| L1361 | 1361 | `21f4728649f0` | 1470 | `21f4728649f0` | 1 |
| L1699 | 1699 | `f64f506f8236` | 1808 | `f64f506f8236` | 1 |
| L1736 | 1736 | `3190169debc9` | 1845 | `3190169debc9` | 1 |
| L1800 | 1800 | `01cf144a1f76` | 1909 | `01cf144a1f76` | 1 |
| L1832 | 1832 | `95484bb5e1bc` | 1941 | `95484bb5e1bc` | 1 |
| L1877 | 1877 | `65a5ea38637e` | 1986 | `65a5ea38637e` | 1 |
| L1953 | 1953 | `2ce6b9c706e0` | 2067 | `2ce6b9c706e0` | 1 |
| L1983 | 1983 | `3cf2d2523e7e` | 2097 | `3cf2d2523e7e` | 1 |
| L2045 | 2045 | `612f1ea0ed42` | 2159 | `612f1ea0ed42` | 1 |
| L2055 | 2055 | `a750bf07067f` | 2169 | `6d7aa89d6966` | 1 |
| L2087 | 2087 | `8b9865e63c96` | 2150、2201 | `8b9865e63c96` | 2 |
| L2095 | 2095 | `9efe4b322d53` | 2209 | `9efe4b322d53` | 1 |
| L2100 | 2100 | `1f9cb7095f2b` | 2214 | `1f9cb7095f2b` | 1 |
| L2110 | 2110 | `c17a5eb44ac7` | 2224 | `c17a5eb44ac7` | 1 |
| L2112 | 2112 | `261c3eae4197` | 2226 | `261c3eae4197` | 1 |
| L2127 | 2127 | `b87007c2d335` | 2241 | `b87007c2d335` | 1 |
| L2129 | 2129 | `b5f43853e7da` | 2243 | `b5f43853e7da` | 1 |
| L2146 | 2146 | `4254812ed1bc` | 2260 | `0ee296bc05f2` | 1 |
| L2148 | 2148 | `aceea12e1068` | 2262 | `b0ae8961d961` | 1 |
| L2168 | 2168 | `c2284476f849` | 2282 | `c2284476f849` | 1 |
| L2214 | 2214 | `c699e50d8c9f` | 2329 | `c699e50d8c9f` | 1 |
| L2263 | 2263 | `3fc6c498b38b` | 2380、2556 | `3fc6c498b38b` | 2 |
| L2326 | 2326 | `3207479edefe` | 2443 | `3207479edefe` | 1 |
| L2372 | 2372 | `a19c25d39c4e` | 2489 | `a19c25d39c4e` | 1 |
| L2388 | 2388 | `5e546a3b5d86` | 2505 | `5e546a3b5d86` | 1 |
| L2424 | 2424 | `df5644e718de` | 2541 | `73a4022059cc` | 1 |
| L2439 | 2439 | `3fc6c498b38b` | 2380、2556 | `3fc6c498b38b` | 2 |
| L2664 | 2664 | `fc44fa80f898` | 2784 | `fc44fa80f898` | 1 |
| L2712 | 2712 | `2203ba7f6f19` | 2835 | `2203ba7f6f19` | 1 |
| L2864 | 2864 | `65d4ce6533ac` | 3061 | `65d4ce6533ac` | 1 |
| L2882 | 2882 | `713104c56b15` | 3079 | `713104c56b15` | 1 |
| L2884 | 2884 | `2164bb61ca08` | 3081 | `2164bb61ca08` | 1 |
| L2889 | 2889 | `d6b3c39d44db` | 3086 | `d6b3c39d44db` | 1 |
| L2923 | 2923 | `d955d2e00b98` | 3120 | `d955d2e00b98` | 1 |
| L2964 | 2964 | `97dd0d709b84` | 3191 | `97dd0d709b84` | 1 |
| L2981 | 2981 | `d8dea73638a9` | 3580 | `051de8e3b2c0` | 1 |

> **为什么 v5 行号仍是判据**：§0.7 是 **v5 的验收索引**（列头即写「v5 落点」），它的 `L<n>` 指 v5；v6 的行号由本表的第四列承担。


> **为什么这就够用**：所有「逐条落实位置」的语义锚（B13-*/E13-*/I13-*/P1′/S13-*/D13-1/F13-*/K13-*/
> P13-*/S21–S25/P-1…P-19/V-1…V-22/R-1…R-12/T-*）都是**唯一可 grep 的标识符**，核验者用
> `grep -nF '<ID>'` 即可定位；章节标题表只用于快速跳到章。

---

## §11 差异清单（§11.1–§11.6：v4 → v5；§11.7：v5 → v6（历史）；§11.8：v6 → v7；§11.9：覆盖的传递性）

### 11.0 本清单怎么用

- **编号口径**：本节编号 = **v4 核验报告**（`rev13-design/rev13-design-verify-report-v4-20261106.md`）的编号
  （**BLOCKER-1…3** / **ITEM-1…8** / **RELAXATION**），与 v4 自己的 §11 编号（那是针对 v3 报告的 2 BLOCKER +
  12 ITEM）**无关**。两者不要混读。
- **完备性主张**：v5 与 v4 的**全部**语义差异都在 §11.1（3 BLOCKER）、§11.2（8 ITEM）与
  §11.3（RELAXATION 的六条恢复声明 + 机械替换/必要连带）。**没有第四类**——verify5-N-2 复算后：73 个 hunk 中
  **66 个**由 §11.1–§11.3 与 G-0…G-14 覆盖，**7 个**（hunk 2/22/37/53/71/72/73）由 **§11.5.1** 补登记，合计
  **73/73、未覆盖 0**。§11.5 给出机械核对方法与**可复现**统计。**v6 的改动见 §11.7**（9 项 + 机械连带，逐 hunk 表
  在 §11.7.3）；**v7 自身的改动见 §11.8**（12 项 + 机械连带，逐 hunk 表在 §11.8.4）；两步的并集由 §11.9 兜底。
- **每条的四件套**：(a) v4 锚点（章节 + v4 行号 + 唯一片段）；(b) 旧 → 新（新文本在 v5 逐字存在）；
  (c) 支撑机检（S21–S25 / P-* / R-* 之一，含输入/期望/失败语义）；(d) 反向测试（改回 v4 行为时哪条断言转红）。

### 11.1 三条 BLOCKER

#### BLK-1（verify4 BLOCKER-1）：A1 前缀 sha256 被写成 63 位（5 处）

| 项 | 内容 |
|---|---|
| **(a) v4 锚点** | §0.3 A1 块（v4 **57**）；§1.1 前缀行（v4 **146**）；§6.4 `criteria_prefix_sha256`（v4 **1649**）；§10.2「实测输出（本轮）」（v4 **2073**）；附录 C-1 输出（v4 **2249**）。唯一错值片段 `cf1eb46ad4cffa8b0e5058940bc79e62e7d8269a0542c53684adf304218d81e`（63 hex） |
| **(b) 旧文本 → 新文本** | 5 处的错值 `cf1eb46ad4cffa8b0e505894**0**bc79e62e7d8269a0542c53684adf304218d81e`（63 hex）→ 正确值 `cf1eb46ad4cffa8b0e505894**5**0bc79e62e7d8269a0542c53684adf304218d81e`（64 hex；差异就是 `505894` 与 `0bc79` 之间的那一个 `5`）；并在 §0.3 之后新增「A1 的 BLOCKER-1 更正」块（含复算命令、现算输出、与 v3 的交叉核对、以及 `grep -c` 的复核入口） |
| **(c) 机检** | **P-1**（`sha256(criteria[:424455]) ==` 64 hex 全串）+ **S24**（身份表一致性：§1.1 / §6.4 / §10.2 / 附录 C-1 四处必须同值） |
| **(d) 反向测试** | 把任一处的 `50589450bc79` 改回 `5058940bc79`（63 hex）⇒ P-1 红（长度与值都不对）；把 §10.2 的输出块改成另一个 64 hex ⇒ S24 的身份表比对红 |
| **为什么是 BLOCKER 级** | 它是 `freeze.txt` / `H-decisions` / `P-1` / `P-19` / `S24` 的判定基准；错值会让冻结期全线转红，且**不会** fail-open。v5 只用本轮现算值（命令与输出见 §0.3、附录 C-1），并使 v4 的 63 位值**只作为唯一错值片段出现在 (a) 与本格的机检命令中（2 行）**——属「这是错值」的说明（verify5-N-3）。机检口径（v7 实测）：`grep -cF 'cf1eb46ad4cffa8b0e5058940bc79e62e7d8269a0542c53684adf304218d81e'` == **2**（本表 (a) 格 L3045 + 本格的命令串）；片段 `5058940bc79` == **6** 行（§0.3 的 L150、§0.8 的 N-3 行 L268、本表 (a) L3045、本表 (d) L3048、本格 L3049、§11.7 的 V6-5 行 L3231） |

#### BLK-2（verify4 BLOCKER-2）：§9.3 的 R-7…R-12 被整段删除、8 处悬空引用、§9.7 不可满足

| 项 | 内容 |
|---|---|
| **(a) v4 锚点** | §9.3（v4 **1948–1955**，只剩 R-1…R-6）；悬空引用在 v4 **78 / 79 / 89 / 98 / 1564 / 2024 / 2039 / 2624**；§9.7 前置「R-1…R-12 全 PASS」（v4 **2024**） |
| **(b) 旧文本 → 新文本** | §9.3 从 6 行扩到 **12 行**：逐字恢复 v3 设计行 1781–1786 的 R-7…R-12（含 `R-7` 的六个禁写句式、`R-8` 的 `rev12/`+`rev12-run/` 零字节、`R-9` 的 `soak_round_verdict` 逐字节、`R-10` 的阈值/tm10 逐字、`R-11` 的 PMI 允许路径、`R-12` 的 `supersedes_freeze_sha256` 指向 rev12）；新增两张表：**(i) 每条 R 的机检方式**、**(ii) 8 处引用的逐处解析**（引用 → R 行 → 为什么覆盖 → 处置）；§9.7 改为「`R-1…R-12` **全 PASS**（12 条；逐条的机检方式见 §9.3 的两张表）」；§9.6 第 7 条改为「12 项」并新增第 8 条（复核 12 条 R） |
| **(c) 机检** | **R-1…R-12** 本身（R-7 的报告文本扫描、R-8 的字节比对、R-9 的函数体 sha256、R-11 的 T-PMI-1/4）＋ 结构断言：§9.3 的**两张表各 12 行**（断言表 + 机检表），且两表的 R 编号逐行一一对应 |
| **(d) 反向测试** | 删掉 R-7…R-12 任一行 ⇒ §9.3 的 12 行计数不符（且 §9.7 的前置不可满足）；把 §0.4 的 R13-2 行改回只引 `R-9` ⇒ 解析表第 1 行与实际不符 |
| **为什么是 BLOCKER 级 / 为什么进 RELAXATION** | 删的是 6 条「无放宽扫描」断言（含「报告不得把 FAIL 记成 PASS / NP 视为通过 / 槽位耗尽 PASS」「rev12 零字节改动」「soak 判决函数逐字未改」）——**验证面被实质削弱且未声明**。§11.3 逐条声明恢复 |

#### BLK-3（verify4 BLOCKER-3）：`literal_consumers` 的去重键与 30/34 计数不相容

| 项 | 内容 |
|---|---|
| **(a) v4 锚点** | §2.4.3 的指针对象 `rule`（v4 **738**，唯一片段 `(file, line, token) 去重`）；§9.1 `P-18`（v4 **1916**）；§9.4 `S21②`（v4 **1965**）；§11 的 BLK-2 行（v4 **2659**） |
| **(b) 旧文本 → 新文本** | 去重键：`(file, line, token)` → **`(file, line)`**（`dedup_key="file:line"`）。指针对象新增 `dedup_key` / `pinned_on` / `baseline{sites:34,hits:41}` / `must_disappear{entries:[4 条]}` / `per_file_token_multiset`（逐文件逐 token）；`rule` 改为四条判据（pair 集合相等 / 30+37 / 内容钉相等 / 4 个 must-disappear 计数为 0）。§3.2 新增「去重键」段与「改动后的 30 站点推导表」；`P-18` 与 `S21②` 全部改按 pair 表述；§6.1/§8.2 的清单描述同步 |
| **(c) 机检** | **S21②**（`set(scanner_pairs) == set(sites)`；`len(sites)==30`；`Σhits==37`；`per_file_token_multiset` 相等；4 个 must-disappear 计数为 0）+ **P-18** |
| **(d) 反向测试** | 把某站 token 改掉但保留行号（`check.py:1636` 的 `==60`→`==480`）⇒ pair 仍在但内容钉变 ⇒ S21② 红；把 `effective_sizes.json` 的 `dedup_key` 改成 `file:line:token` ⇒ 与 30 不相容 ⇒ P-18 红 |
| **复算依据** | 本轮独立扫描 rev12：**41 hits / 34 pairs / 37 triples**；把 4 个 X 站点删除（6 hits）、`gate0_b1.py:38` 的 M 类 +1 hit 后：**37 hits / 30 pairs / 32 triples**（其中 +1 命中来自 G2.3b）。只有 **pair** 使 `len(sites)==30` 自洽（§3.2 的推导表逐行给出 `file:line` 与 token） |

### 11.2 八条 ITEM

| # | (a) v4 锚点（章节 + 行号 + 唯一片段） | (b) 旧 → 新（新文本在 v5 逐字存在） | (c) 机检 | (d) 反向测试 |
|---|---|---|---|---|
| **ITEM-1** | §2.4.5 第 1 条「删除 `effective_sizes.json` 的 override」（v4 **822**）；同节第 3 条「`480 ⇒ 主组`、`60 ⇒ 降级组`」（v4 **836–838**）；`S21①`/`P-8` 的 `==480`（v4 **1965 / 1906**）；`S21⑦` 的 `∈ {480, 60}`（v4 **1965**） | **撤回 v4 的整条降级机制**：§2.4.5 改为「触发条件不变，但**本设计不提供** m=60 的机检通道；`effective_value` 必须 480；触发降级 = **本设计作废**（不冻结/不测量/不盖章）；v4 的三个机制（降级常量 / `R13-7-DOWNGRADE` / S23 选组）一并撤回」，并保留**双向代价**披露（0.977→0.286、0.970→0.747、CI 上限 `1.2919>1.20` 不可满足）作为**诊断**；§2.6 ③ 改为「只有一种形态」；§6.2 常量载体只留一组；§6.4 删 `p13_6_line_downgrade_sha256` 与降级注；§7.0 删 `R13-7-DOWNGRADE` 块与降级组注；§7.1 F-3/F-9/F-13 的「降级 m=60」改「作废本设计」；§3.5 与 §9.4 S21⑦ 改 `==480`；P-8/P-15/P-17 同步；附录 A.4′、B、C-10、§8.1/§8.2 同步 | **S21①**（1 override / `increase` / `==480`）+ **S21⑦**（无整数 240、`==480`）+ **P-8** + **P-15**/**P-17**（`*_DOWNGRADE` **键**不存在）+ **S23①③**（不选组） | 把 `effective_value` 改成 60 ⇒ S21①/P-8 红、S23③ 红；给 `power_disclosure.json` 加 `*_DOWNGRADE` 键 ⇒ P-17/S23① 红；把 §2.4.5 改回「删除 override 后继续」⇒ 与 S21① 的「1 个 override」互斥（评审可判） |
| **ITEM-2** | §9.4 `S23③` 的「S13-5′ 还必须**同时**含散文式「从 **0.286** 抬到 **0.977**」」（v4 **1967**）；对应正文 §2.4.1（v4 **657–658**，散文跨行） | S23③ 改为：三处含**同一组箭头记号**，且 S13-5′ 另含两个**连续**子串 `**0.286** 抬到 **0.977**` 与 `**0.747** 抬到 **0.970**` 且后者在前者之后；**明确不要求**跨行的「从 … 抬到 …」长串（v4 的写法会让**正确实现**误红）；§2.4.1 的 S13-5′.arrow 增「散文式的判定口径」段说明该口径 | **S23③** | 把 `**0.286** 抬到 **0.977**` 从中间拆行 ⇒ 该连续子串消失 ⇒ S23③ 红；把两个子串顺序对调 ⇒ 红；**不拆这两个子串的重新折行** ⇒ 绿（这是正确行为） |
| **ITEM-3** | §0.2 表前插注「v4 对该表的**唯一**改动是第 15 行」（v4 **33–34**） | 改为「相对 v3 的这张表，v4/v5/v6 一共只动过**三行**：第 **3** 行（7→6 文件，v3-ITEM-9）、第 **5** 行（「降级只允许 m=60」→「v3 曾把…写成 fallback，**v5 已撤回该通道**（§2.4.5）」，**v5 自己改的、当时未登记**）、第 **15** 行（措辞，v3-ITEM-4）；第 5 行的实质改动登记在 **§11.7 的 V6-2**；v4 曾声称『唯一改动是第 15 行』——该句为假」 | 文档断言（§11.5 的三查之一） | 把该注改回「两行」或「唯一改动是第 15 行」⇒ 与 v3→v5 的实测三行矛盾 ⇒ 三查红 |
| **ITEM-4** | 附录 B 的 I13-2′ P1 行「v4 补 `.empty-dir-marker` 的正向断言」（v4 **2183**） | 改为「`.empty-dir-marker` 的正向断言是 **v3 已写、v4/v5 逐字保留**的（不是 v4 新增）」；**不新增** S21⑩（避免无谓扩大冻结面），断言本体仍在 §2.3.2 P1 第 2 条（`len([p for p in os.listdir(...) if p != ".empty-dir-marker"]) == 0`）与 MANIFEST | 文档断言 + **P1 第 2 条**（§2.3.2） | 把该行写回「v4 补」⇒ 与 §2.3.2 的正文（与 v3 逐字相同）矛盾 ⇒ 三查红 |
| **ITEM-5** | §3 开头说明段在 v4 被删（v3 **888–889** → v4 **946**），§11 未列 | **恢复**两行说明（「本节是**变更的可核验记录**…」「编号与裁决 A13-* 一一对应…」），并加一句注明「这两行在 v4 中被整段删除且未在 v4 的 §11 声明——v4 核验报告 ITEM-5；v5 已恢复」 | 文档断言 + `diff` 完备性自检（§11.5） | 再删掉这两行 ⇒ `diff` 出现未登记 hunk ⇒ §11.5 红 |
| **ITEM-6** | 附录 C-1「HEAD=be77a1e7…」（v4 **2234**）与文末「本轮 git HEAD `be77a1e7…`」（v4 **2742**） | 改为 **非判据的参考记录**：`HEAD(写稿时观测；**非判据**，复算不依赖它)=56baacdc…`；附录 C 的引言加「复算本身不依赖 git HEAD：所有输入都是 `rev12/` 的字节，任何时候重跑都应得到同一输出」；文末同样标注「非判据」并注明 v4 曾把它写成「本轮 HEAD」被判不可复现 | 文档断言（C-1 与文末不得以「本轮 git HEAD」形式断言；该串只允许作为被否定的旧说法出现） | 把该行改回「本轮 git HEAD <某个 sha>」⇒ 与「非判据」声明矛盾 ⇒ 三查红 |
| **ITEM-7** | §3.2 C 表把 `aggregate.py:72` 称作 **docstring**（v4 **1087**），§3.5/§6.1/§8.1/§8.2/§9.4/§11 沿用 | 术语改为「**模块级 dict 字面量（`B1_BY_KEY`）的值字符串**，不是 docstring」；S21⑥ 的断言不变（`aggregate.py` 全文不含 `4 x 60 = 240`） | **S21⑥** | 把术语改回 docstring ⇒ 与 `aggregate.py:71-73` 的实际结构不符 ⇒ 三查红（结论不变：仍不可能成为扫描命中） |
| **ITEM-8** | §3.2 的「差异原因：报告把 `gate0_b1.py:71` 与 `:79` 的命中数各多记 1」（v4 **1033–1037**）与附录 C-6 同一段（v4 **2474–2479**） | 改为「v3 报告 §2 的枚举**逐项相加本来就是 18**（`check_invariants.py` 2 + `gate0_b1.py` 12 + `legrun.py` 4）；`19` 是**该报告标题里的算术笔误**，不是『各多记 1 处』；v4 的归因说法不准确」 | 文档断言 + 附录 C-6 的可复算枚举（本轮独立复跑：41 hits / 34 pairs / 37 triples） | 把归因改回「各多记 1」⇒ 与 v3 报告的枚举逐条相加 = 18 矛盾 ⇒ 三查红 |

### 11.3 RELAXATION 的六条恢复声明与机械替换

#### RELAX-1：R-7…R-12 的逐条恢复（verify4 的 `RELAXATIONS_FOUND: 1`）

> 这是 v4 唯一的验证面削弱：把 §9.3 的 6 条「无放宽扫描」断言整段删除且未声明。v5 **逐字恢复**，
> 并**逐条**在本表登记。恢复方向 = **收紧**（把被删掉的验证面加回来），不涉及任何数值放宽。

| R | v4 状态 | v5 处置 | 被哪些章节引用 | 恢复后的机检 |
|---|---|---|---|---|
| **R-7** | 被删除 | **逐字恢复**（v3 行 1781） | §0.4 的 R13-3 与 A13-12 两行；§9.7 | 报告文本扫描（`P13-4′` 的九条禁写句式，零命中） |
| **R-8** | 被删除 | **逐字恢复**（v3 行 1782） | §6.1 末行 | `rev12/`+`rev12-run/` 的逐件 sha256 比对 |
| **R-9** | 被删除 | **逐字恢复**（v3 行 1783） | §0.4 的 R13-2 行 | `soak_round_verdict` 函数体 sha256 与 rev12 相同 |
| **R-10** | 被删除 | **逐字恢复**（v3 行 1784） | §9.7（B1 只改有效样本量） | `P-2`（40 行阈值）+ `tm10` 定义逐字 |
| **R-11** | 被删除 | **逐字恢复**（v3 行 1785） | §0.4 的 A13-3 行；§10.1 第 3 行 | `T-PMI-1`/`T-PMI-4` 的 label 相同、零 `NP-*` |
| **R-12** | 被删除 | **逐字恢复**（v3 行 1786） | §9.7；§6.4 | `S24`（`supersedes_freeze_sha256 == a21a250b…`） |

> **声明**：除上述六条**恢复**外，v5 **没有**删除或弱化任何其它验证项；v5 相对 v4 的机检集合是
> **严格超集**（新增 S21② 的内容钉、S23① 的 `*_DOWNGRADE` 键断言、S23③ 的连续子串断言，均为收紧）。
> v5 **没有**新增 `S26+` 编号；`NP_IDS` 仍是既有的 **8** 个（`NP-FRAME` **不在** `NP_IDS` 中、不批准、不恢复）。

#### 机械替换与必要连带（G-0…G-14）

| ID | 改动 | 范围 | 指回 |
|---|---|---|---|
| **G-0** | **自称机械替换**：凡指代「本文件」的 `v4` 一律写 `v5`（标题、`DESIGN_VERSION/SUPERSEDES` 块、§0.1、§0.3/§0.6 标题、§2/§6.1/§9.2/§9.6 标题、附录 A/B/F 标题、附录 C 引言与 C-9/C-10、「v4 处置」→「v4/v5 处置」13 处、其它单点） | 全文 | 无（自身一致性；**不改变任何语义**） |
| **G-1** | 头部新增 `DESIGN_VERSION: v5` / `SUPERSEDES: v4` / `BASELINE_VERIFICATION: verify4 FAIL/3/8` 三行；supersedes 列表加 v4 的身份行 | 头部 | BLK-1…3 + 全部 ITEM |
| **G-2** | §1.1 身份表新增两行：**设计 v4**（`e71a4de1…d6f6` / 2,744 / 233,143）与 **v4 核验报告**（`2b3c5c07…1183` / 703 / 48,596）；v3 行去掉「本文件的基座」标注 | §1.1 | 身份链（S24 的比对基准） |
| **G-3** | 新增 **§0.7 闭合表**（3 BLOCKER + 8 ITEM + 1 RELAXATION → 落点 → 机检 → verifier 复算） | §0.7 | 全部 |
| **G-4** | §9.3 新增两张表（每条 R 的机检方式；8 处引用的解析） | §9.3 | BLK-2 |
| **G-5** | §9.4 的反向测试块新增 3 条（pair 内容钉、ITEM-2 的拆行、ITEM-1 的 60/`*_DOWNGRADE`） | §9.4 | BLK-3/ITEM-1/ITEM-2 |
| **G-6** | §10.1 第 14 行改为「3 BLOCKER + 8 ITEM + 1 RELAXATION」；§10.3 第 4 条改为「12 项」 | §10.1、§10.3 | 全部 |
| **G-7** | §0.4 的 R13-2 行追加 **R-4**；A13-16 行的「v4」→「v5」 | §0.4 | BLK-2（8 处引用之一） |
| **G-8** | §9.6 第 7 条改为「12 项」并新增第 8 条（复核 12 条 R） | §9.6 | BLK-2 |
| **G-9** | §2.4.5 的标题与正文整体重写（撤回降级通道） | §2.4.5 | ITEM-1 |
| **G-10** | §2.4.3 的 `literal_consumers` 指针对象扩写 + 新增「为什么键必须选 `(file, line)`」表 | §2.4.3 | BLK-3 |
| **G-11** | §3.2 新增「去重键」段、「改动后的 30 站点推导表」与 per-file 多重集；T-B3e-4/-5 按 pair 重述 | §3.2 | BLK-3 |
| **G-12** | 附录 C-1 的 HEAD 行改为非判据参考值；附录 C 引言说明「复算不依赖 HEAD」；C-9 文件名改 v5；C-10 的 `v4`→`v5`、`∈{480,60}`→`==480` | 附录 C | ITEM-6/ITEM-1 |
| **G-13** | 附录 B 的三行（I13-2′ P1、P13-6′③、§2.3.6 降级）改述 | 附录 B | ITEM-4/ITEM-1 |
| **G-14** | 文末交付声明：路径改 v5、HEAD 标注「非判据」、`design_v5_sha256` | 文末 | ITEM-6 |

### 11.4 反向测试总表（把 v5 改回 v4 行为时哪条断言转红）

| 改回的动作 | 转红的断言 | 用例名 |
|---|---|---|
| 把 A1 改回 63 hex（5 处任一） | P-1（长度与值）+ S24（四处不一致） | — |
| 删掉 R-7…R-12 任一行 | §9.3 的 12 行结构断言 + §9.7 前置 | — |
| 把 `dedup_key` 改回 `file:line:token` | P-18（30 不相容）+ S21② | — |
| 把 `check.py:1636` 的 `== 60` 改 `== 480` | S21②（内容钉变）+ G2.3 红 | — |
| 把 `effective_value` 改成 60 | S21①/P-8 红、S23③ 红 | T-B3d 变体 |
| 给 `power_disclosure.json` 加 `*_DOWNGRADE` | P-17 + S23① 红 | — |
| 把 `**0.286** 抬到 **0.977**` 拆行 | S23③ 红 | — |
| 把 §0.2 注改回「唯一改动是第 15 行」 | 三查（§11.5）红 | — |
| 把附录 B 写回「v4 补 `.empty-dir-marker`」 | 三查红 | — |
| 删掉 §3 开头的两行说明 | `diff` 出现未登记 hunk ⇒ §11.5 红 | — |
| 把 C-1 的 HEAD 改回「本轮 git HEAD」 | 三查红 | — |
| 把 `aggregate.py:72` 写回 docstring | 三查红（结论不变） | — |
| 把「19 vs 18」归因改回「各多记 1」 | 三查红（枚举相加 = 18） | — |
| 把两轮 FAIL 列改成 `p²` | S23② | — |
| 把 `ATTRIBUTION` 条件化 | P-15 子串断言 | T-S1 变体 |
| 合成树改 7 文件 | V-21 | T-PMI-1 |
| `aggregate.py` 的值字符串改回 `4 x 60 = 240` | S21⑥ | — |
| `effective_sizes.json` 出现整数 240 | S21⑦ | — |
| 把三处冻结散文任一处改字 | S21⑧（sha 变）+ G3.5 红 | — |
| 把 `h1-json-cursor-f-r2-1` 的文件数写成 7 | S21⑨（`find` 现算 = 6） | — |
| 把 `pause_observed` 断言写回源码侧 | S21⑤（证据侧缺失） | — |

### 11.5 差异清单的完备性自检（核验者怎么做；含本轮实测）

1. `diff -u <v4> <v5>`；把每个 hunk 的首行上下文与 §11.1/§11.2/§11.3 的锚点比对。
2. 只**是** `v4`→`v5` 的机械替换（G-0）予以放行；其它 hunk 必须能在 §11.1/§11.2/§11.3 找到一行。
3. 三查（本清单的三条硬断言，逐条可机检）：(a) `§0.2` 的插注必须同时点名第 **3**、**5**、**15** 行，并标注第 5 行是「v5 自己改的、当时未登记」；
   (b) 附录 B 的 I13-2′ P1 行不得含「v4 补」；(c) 附录 C-1 与文末不得含「本轮 git HEAD」句式
   （必须写「非判据」）。
4. **v4 → v5 的实测统计（唯一规范命令，逐字可复现；verify5-N-1）**：
   ```bash
   cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design
   diff -u rev13-criteria-amendments-design-v4.md rev13-criteria-amendments-design-v5.md > /tmp/v4-to-v5.diff
   grep -c '^@@' /tmp/v4-to-v5.diff                      # 73
   grep '^+' /tmp/v4-to-v5.diff | grep -vc '^+++'       # 546
   grep '^-' /tmp/v4-to-v5.diff | grep -vc '^---'       # 287
   git diff --no-index --numstat rev13-criteria-amendments-design-v4.md rev13-criteria-amendments-design-v5.md  # 552 / 294
   ```
   读数：**73 hunks / +546 / −287**（`diff -u` 口径）。两个计数陷阱必须写明：① `grep '^-' | grep -vc '^---'`
   会连**内容行 `---`** 一起丢掉 ⇒ 删除内容行实为 **288**（difflib 的 `SequenceMatcher` 给出 inserted 546 /
   deleted 288，opcodes 153 = replace 138 / insert 13 / delete 2）；② `git --no-index --numstat` 报 **552 / 294**，
   因为它把空行与上下文对齐口径算得不同。**任何读法都不得写成「74 / +491 / −267」**——那三个数无法用上述任何
   标准口径复现（v5 的缺陷）。覆盖判定：66 个 hunk 由 §11.1–§11.3 与 G-0…G-14 覆盖，7 个由 **§11.5.1** 补登记
   （hunk 2/22/37/53/71/72/73）⇒ **未覆盖 hunk = 0**。若「未被覆盖的 hunk」> 0 ⇒ **DESIGN_VERDICT = FAIL**（夹带），
   并在报告里给该 hunk 的行号与内容（**此规则不放宽：不得改成报告项**）。
#### 11.5.1 v4 → v5 的 7 个补登记 hunk（verify5-N-2 的闭合）

> v5 的 §11 声称「全部语义差异都在 §11.1–§11.3，没有第四类」。独立复算 73 个 hunk 后，**66 个**可归入
> §11.1–§11.3 或 G-0…G-14，**7 个**当时没有逐块登记。v6 逐块补登记如下（hunk 索引 = `diff -u` 按文件顺序
> 输出的第 n 个 `@@`，1 基）。**这 7 行不改变任何判据**，只补登记面。

| hunk | v5 位置（v5 行号） | 改动 | 性质 | 影响判据？ | 现在登记在哪 |
|---:|---|---|---|---|---|
| **2** | §0.2 第 5 行（v5:57） | 行尾追加「v3 曾把『降级只允许 m=60』写成 fallback，**v5 已撤回该通道**（§2.4.5）」 | 语义 / 披露（方向收紧） | **否**（措辞；无任何断言读它） | **§11.7 的 V6-2**（ITEM-3 的三行陈述） |
| **22** | §3.2 扫描规则（v5:1131） | 「丢弃 `COMMENT` 与**独立** `STRING`（docstring）」→「丢弃 `COMMENT` 与 `STRING`（docstring 与其它字符串常量）」 | 机检措辞 | **否**（`STRING` token 从不产生目标 A/B 的子 token；命中集合不变） | **§11.7 的 V6-7**（N-5 的统一术语） |
| **37** | §5.2 的降级注（v5:1618） | 「降级只允许 60（§2.4.5）」→「本设计不提供降级通道（§2.4.5；v5 撤回 v4 的降级常量组）」 | 语义（收紧） | **否**（诊断行，不是配置） | **§11.7 的 V6-1**（ITEM-1） |
| **53** | §9.5 第 11 条 + §9.6 标题（v5:2188 / v5:2190） | 「与 v3 的差异…14 项」→「与 v4 的差异…12 项」；`9.6` 标题 `v4`→`v5` | 索引 / 计数 | **否** | **§11.7 的 V6-4**（完备性口径的版本指向） |
| **71** | 附录 F 首段（v5:2767–2791） | 锚点表新增「头部标记 / §0.7 闭合表」行、改 supersedes 子串 | 索引 | **否** | **§11.7 的 M7** + 本节 |
| **72** | 附录 F 次段（v5:2794–2818） | §11 行改 `v3 → v4` 为 `v4 → v5`；新增 S23 / literal-consumer / 两轮 FAIL 等行 | 索引 | **否** | **§11.7 的 M7** + 本节 |
| **73** | §11 整章（v5:2825–3002） | v4 的 §11 整章删除、v5 的 §11 整章新增 | 结构性（登记面本身） | **否** | **§11.7 的 M9** + 本节 |

> **结论**：73/73 hunk 有登记，**未覆盖 hunk = 0**。（§11.5 的原规则「未覆盖 > 0 ⇒ FAIL」保持不变，不放宽。）

### 11.6 无放宽自证（A13-14 / R13-1…R13-10 的复核）

- **数值维度零变化**：阈值 40 行、样本量（除已授权的 `m 60→480`）、统计口径、`legs_order`/腿数/端口、
  判决标签、bootstrap 参数（2,000 / seed 20261108 / 2.5–97.5 / 线性插值）**全部逐字不变**（P-1/P-2/P-6/P-7/R-4/R-5）。
- **验证面只增不减**：恢复 R-7…R-12（6 条）；新增 S21② 的内容钉、S23① 的 `*_DOWNGRADE` 键断言、
  S23③ 的连续子串断言与顺序断言、§3.2 的 30 站点推导表；**没有**删除任何既有断言。
- **`NP-*` 零新增**：仍是 `NP_IDS` 的既有的 **8** 个成员（`NP-FRAME` 不在其中、不批准、不恢复）。
- **唯一被删除的机制**是 v4 自造的 m=60 降级常量组，方向 = **收紧**（少了一条可盖章旁路）。
- **结论**：v5 相对 v4 **没有任何数值放宽、没有验证面削弱**；verify4 的 `RELAXATIONS_FOUND: 1`
  由 RELAX-1 的逐条恢复消解。
### 11.7 v5 → v6 差异清单（**历史：v6 步骤**；9 项闭合 + 机械连带；核验者用它确认**无夹带**）

> **本节的行号一律指 v6 文件**（3,190 行 / `a472c4c3…`）；v7 的位置见 §0.9 与 §11.8.1。v7 **未回退**本节任何结论，
> 只按 verify6 的 ITEM-01/02/04/07/08/10/11 更正其内部读数与判据语言（逐条见 §11.8.1）。

#### 11.7.0 统计与可复现命令（唯一口径）

```bash
cd /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design
V6=/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v6.md
diff -u rev13-criteria-amendments-design-v5.md "$V6" > /tmp/v5-to-v6.diff
grep -c '^@@' /tmp/v5-to-v6.diff
grep '^+' /tmp/v5-to-v6.diff | grep -vc '^+++'
grep '^-' /tmp/v5-to-v6.diff | grep -vc '^---'
git diff --no-index --numstat rev13-criteria-amendments-design-v5.md "$V6"
```

读数（与 §11.5 第 4 条同一口径与同一计数陷阱）：**`diff -u` = 34 hunks / +264 / −76；`git --no-index --numstat` = 264 / 76；difflib `SequenceMatcher` = 108 个 opcode，其中非 equal **54**（replace 48 / insert 6 / delete 0），inserted 264 / deleted 76。**
**这是本节唯一允许的读数**（verify6-ITEM-02）：v6 曾在此同时写出第二套（hunks 少记 1、增删各多记 1）与第三套
（非 equal 少记 1、replace/insert 各错 1），三套互斥且后两套无法用任何标准口径复现。**不得**再写第二、第三套的
任何一组数字；判据是：本节出现的 hunks/增/删 三个数必须与上面命令的实测输出逐字相等（本节的两个文件都是冻结件，任何人重跑都得同一结果；§11.9 给的是 v6→v7 的对应统计，不是本节）。

#### 11.7.1 九项语义改动（V6-1…V6-9）

| ID | 项 | v5 锚点（章节 + v5 行号 + 唯一片段） | 旧 → 新 | v6 落点 | 机检 | 反向测试 |
|---|---|---|---|---|---|---|
| **V6-1** | ITEM-1（§3.5 的 m=60 残留） | §3.5「v4/v5 处置」段（v5 **1338–1340**，唯一片段 `§2.4.5 的降级`） | `；§2.4.5 的降级 **只允许 m=60**；T-B3d 改为「240 与 60 都必须被拒」` → `；§2.4.5 的降级通道 **已整体撤回**（触发即**本设计作废**…）；T-B3d 不变` | L1377 | §0.1–§10 内**无肯定式生效条款**写「只允许 m=60」：每一条含该串的行都必须同时含 `撤回` / `曾把` / `残留` 之一（即被否定的旧说法；v7 实测 4 行全部满足）；§2.4.5 的「触发即作废」是唯一降级表述；S21①/⑦ 仍为 `==480`；§0.8 ITEM-1 的 EOL 正则 `§2\.4\.5 的降级$` 仍零命中 | 改回 ⇒ 与 §2.4.5 及 S21①/⑦ 互斥 ⇒ 文档断言红 |
| **V6-2** | ITEM-3（§0.2 的三行陈述） | §0.2 表前插注（v5 **46–49**）；§11.2 的 ITEM-3 行（v5 **2880**）；§11.5 第 3 条 (a)（v5 **2957**） | 「两行（第 3 与第 15）」→「**三行**（第 3、5、15）」；写出第 5 行的旧值与新值、标注「v5 自己改的、当时未登记」；该行在 §11 的登记指向本节 | L60 | 插注同时含第 3/5/15 行；`grep -c '第 \*\*5\*\* 行'` ≥ 1；§11.2 ITEM-3 行给出登记位置 | 改回「两行」⇒ 与 v3→v5 实测三行矛盾 ⇒ 三查红 |
| **V6-3** | N-1（§11.5 的统计不可复现） | §11.5 第 4 条（v5 **2960–2962**，唯一片段 `74 hunks / +491 行 / −267 行`） | `74 hunks / +491 / −267` → **73 hunks / +546 / −287**（`diff -u`）+ 唯一规范命令 + `--numstat` 552/294 + difflib 153 opcodes（546/288） | L3065 | 按文内命令复算，六个数字逐字相等；`grep -c '74 hunks'` == 0 | 写回 74/491/267 ⇒ 复算不符 ⇒ N-1 红 |
| **V6-4** | N-2（7 个未登记 hunk） | §11.0 完备性主张（v5 **2835–2838**）；§9.5 第 11 条（v5 **2188**）；§9.6 第 7 条（v5 **2202**） | 「没有第四类」→「66/73 显式 + 7/73 补登记（§11.5.1），合计 73/73、未覆盖 0」；新增 §11.5.1；版本指向改 v5→v6 | L2942 | §11.5.1 的 7 行索引逐字为 2/22/37/53/71/72/73 | 删任一行 ⇒ 未覆盖 hunk > 0 ⇒ §11.5 规则 FAIL |
| **V6-5** | N-3（「63 位值零出现」为假） | §11.1 BLK-1 的「为什么是 BLOCKER 级」格（v5 **2852**，唯一片段 `零出现`） | 「全文**零出现**」→「只出现 **1 次**（本表 (a) 的『唯一错值片段』）」+ 机检口径（完整值 1 次、片段 3 次） | L2957（v7 L3049） | `grep -cF '<63 位完整值>'` == **2**；`grep -cF '5058940bc79'` == **6**（两处都是 verify6-ITEM-01 更正后的值） | 写回「零出现」⇒ 与 (a) 格矛盾；只改 (a) 不改本格 ⇒ 两处互斥 |
| **V6-6** | N-4（`per_file_token_multiset` vs `G2.3b`） | §2.4.3 的 `literal_consumers`（v5 **809 / 817 / 823**）；§0.7 的 BLOCKER-3 行（v5 **190**，v6 曾误归到 §3.2）；§3.2（v5 **834 / 836 / 1147 / 1210–1211 / 1218 / 1233 / 1235 / 1237**）；§6.1（v5 **1702**）；P-18（v5 **2055**）；S21②（v5 **2146**）；C-6（v5 **2661**）；§11.1 BLK-3（v5 **2869–2872**）；文末（v5 **2996**） | `hits 36→37`、`check.py {60:14}→{60:15}`、`16 站点/19 命中→16 站点/20 命中`、`Σhits==36→37`；新增**唯一**写法约束：`frozen == 60` 必须作为 `check.py:1636` 的 conjunct 在**同一物理行**追加（+1 命中、0 新站点） | L844（指针对象的 `dedup_key`；`hits: 37` 在 L847）+ §3.2 的计数表 | 上列各处一致：`sites==30`、`hits==37`、`check.py {60:15,240:5}`；合成用例见 §0.8 的 N-4 行 | 正确实现 ⇒ 绿；漏写 ⇒ 14 ⇒ 红；另起一行 ⇒ 31 站点 ⇒ 红；写成 240 ⇒ `240:6` ⇒ 红 |
| **V6-7** | N-5（`STRING` 术语） | §2.4.3 的 `rule`（v5 **823**）；§3.2（v5 **1131**）；S21②（v5 **2146**）；C-6（v5 **2631** 之后新增） | 「独立 `STRING`」/「**丢弃** `COMMENT` 与 `STRING`」→ 四处逐字相同的定义句 `丢弃 \`COMMENT\` 与 \`STRING\`（docstring 与其它字符串常量）` | L1169 | 四个落点各含该句（`grep -cF` 该整句 == 5：四个落点各 1 次 + §11.5.1 的历史引用 1 次）；「独立 `STRING`」（带反引号）在 §0.1–§10 **恰好 1 行**，即 §0.8 的 N-5 行（N-5 明文允许的「被否定的旧说法」）；其余位置零命中 | 任一处改回 ⇒ 不逐字相同 ⇒ N-5 红；把 §3.2 的 C 表改回「独立 `STRING`」⇒ §0.1–§10 命中变 2 行且第二行不在允许清单 ⇒ 红 |
| **V6-8** | N-6（§0.7 的 L2099） | §0.7 的说明（v5 **182–184**）；BLOCKER-2 行（v5 **189**，`L2129 / L2099 起`）；RELAXATION 行（v5 **199**，`L2099`） | `L2099`（2 处）→ `表头 L2110 / L2127；首行 L2112 / L2129` 与 `表头 L2087；恢复的六行 L2095–L2100`；新增 **F-2**（**48 行**锚点表：§0.7 的 48 个唯一 `L<n>` 全覆盖，含 v6 的 N-6 修复新引入的 L2087 / L2100 / L2964） | L199 | §0.7 表体无 `L2099`；F-2 的 48 行按「行号 + 行 sha12（不含 LF）」双查，且 **`set(F-2 的锚点) == set(§0.7 表体的唯一 L<n>)`、`len == 48`** | 改回 L2099 ⇒ 锚点集合变 49 个且含 2099 ⇒ F-2 的集合相等断言红（v6 这里写的「该行是 R-11 ⇒ F-2 自检红」不成立——F-2 没有 L2099 行，verify6-ITEM-04） |
| **V6-9** | N-7（`GATE0_B1_PAUSE_FMT` 未登记） | §6.1 的 `check.py` 行（v5 **1694**）；§8.2 第 8 行（v5 **1982**）；§6.4 注（v5 **1831**） | 三处都标「**新增** `GATE0_B1_PAUSE_FMT` 常量」，并写值 `"%s: %d pauses observed, expected %d"`、消费者（`gate0_frame_check` 与 S21④）与缺失语义（`CheckerError`/fail-closed） | L1735 | 三处含「新增 `GATE0_B1_PAUSE_FMT`」；S21④ 的渲染对拍 | 删登记 ⇒ 按清单实现后 S21④ 红 |

#### 11.7.2 机械与结构性连带（M1…M10）

| ID | 改动 | v6 落点 | 为什么必须 | 反向测试 |
|---|---|---|---|---|
| **M1** | 头部版本块（标题 / `DESIGN_VERSION` / `SUPERSEDES` / `BASELINE_VERIFICATION`） | L1 | 版本身份链必须指向 v6 与 verify5 判决 | 改回 verify4 判决 ⇒ 与 §0.8 矛盾 |
| **M2** | supersedes 列表加 v5 身份行；冲突条款改「以 v6 为准」；v6/v5 任务两分 | L16 | 历史链与任务边界 | 删 v5 身份行 ⇒ 身份链断 |
| **M3** | §0.1 前置 v6 摘要段（只列 9 项） | L41 | 一句话结论 | 删该段 ⇒ §0.8 无导语 |
| **M4** | 新增 §0.8 闭合表 | L221 | 交付物（9 项落点与机检） | 删表 ⇒ 9 项无落点 |
| **M5** | 自称约定改写（v6 不自称 v5） | L32 | 使 diff = 改动面 | 改回「一律写 v5」⇒ 与 v6 身份矛盾 |
| **M6** | §9.5 第 11 条 / §9.6 标题 / §9.6 第 7 条的版本指向 | L2229 | 完备性口径指向 §11.7 | 保留 12 项指向 ⇒ 与 §11.7 不符 |
| **M7** | 附录 F 的 F-1 行与计数 + 新增 F-2 | L2867 | 锚点表自指维护 + N-6 落点 | F-1 计数不符 ⇒ 锚点漂移 |
| **M8** | 文末身份与交付声明 | L3167 | 交付物 | 路径写 v5 ⇒ 回执与产物不符 |
| **M9** | §11 标题 / §11.0 完备性 / 本节自身 | L3109 | 登记面 | 标题不含 §11.7 ⇒ 指向失败 |
| **M10** | 新增 §11.5.1（7 hunk 补登记） | L3081 | N-2 的落点 | 删节 ⇒ 7 hunk 无登记 |

#### 11.7.3 完备性（逐 hunk 的显式映射表；原规则「未覆盖 > 0 ⇒ FAIL」不放宽）

> **为什么改写法（verify6-ITEM-11）**：v6 这里写的是「某一 hunk 的新增行要落在该条落点的**正负连续块**内」——
> 但「正负连续块」从未定义，且 hunk 1、23–27、33 的范围内没有任何 V6 条目的单行锚点（它们靠 M 条目的描述覆盖）。
> 按字面执行会把这些 hunk 判成「未覆盖」，按描述执行又无法机检。v7 换成**逐 hunk 的显式映射表**：一个 hunk 一行，
> 给出「v6 侧起始行 / 新增行数 / 首条新增行前缀 / 归属 ID」，四条判据全部可脚本执行；v6 的那种措辞**全部删除**。

**判据（机械，四查；输入是 `diff -u v5 v6`，两个文件都是冻结件，因此本表永久可复算）**

1. **行数**：本表的数据行数 == `grep -c '^@@' /tmp/v5-to-v6.diff` = **34**。
2. **顺序与内容**：第 n 行的「首条新增行前缀」== 第 n 个 hunk 的第一条 `+` 行的**前 56 个字符**（先截断、
   再把 `|` 转义为 `\|` 写进表格；比较时把 `\|` 还原为 `|`）。
3. **归属**：第 n 行的 ID 必须出现在 §11.7.1（V6-1…V6-9）或 §11.7.2（M1…M10）的 ID 列（`+` 表示一个 hunk 由多条共同造成）。
4. **无遗漏**：未覆盖 hunk = **0**（行数相等 + 顺序一一对应即已保证）。若「未被覆盖的 hunk」> 0 ⇒ `DESIGN_VERDICT = FAIL`
   （夹带），并在报告里给该 hunk 的首行、新侧行号与内容（**此规则不放宽：不得改成报告项**）。

| hunk | v6 侧起始行 | 新增行数 | 首条新增行前缀（前 56 字符） | 归属 ID |
|---:|---:|---:|---|---|
| 1 | 1 | 26 | `# r84 rev13 判据修订包设计 **v6**` | M1 + M2 + M3 + M5 |
| 2 | 57 | 7 | `> 本表是**历史**，v6 未改动其中任何一条的实质。相对 v3 的这张表，v4/v5/v6 一共只动过**三` | V6-2 |
| 3 | 196 | 6 | `> 本表是 **v5 的验收索引**（v6 未改其结论，只修两个锚点；verify5-N-6）。**列内 `L<` | V6-8 |
| 4 | 215 | 20 | `\| **RELAXATION** \| R-7…R-12 删除使验证面被削弱且未声明 \| §9.3（表头 L208` | V6-8 |
| 5 | 844 | 1 | `    "hits": 37,` | V6-6 |
| 6 | 852 | 2 | `      "checks/check.py":                   {"60": 15, "2` | V6-6 |
| 7 | 869 | 2 | `\| 键 \| rev12 基线 \| 改动后 \| 与「30 / 37」自洽？ \|` | V6-6 |
| 8 | 1166 | 1 | `   - 用 `tokenize` 分词，丢弃 `COMMENT` 与 `STRING`（docstring 与` | V6-7 |
| 9 | 1182 | 1 | `   > 按二元组去重得到 34→30，与「30 / 37 + 4 / 6」自洽。**A/B 两表的行数（18+` | V6-6 |
| 10 | 1245 | 4 | `   **M** 类 = 1 站点（`gate0_b1.py:38`，命中 1 → 2）；**G2.3b** =` | V6-6 |
| 11 | 1269 | 3 | `   **合计：7 + 2 + 3 + 1 + 1 + 16 = 30 站点；10 + 2 + 3 + 1 + ` | V6-6 |
| 12 | 1374 | 5 | `**v4/v5/v6 处置**：删除 240 下限、不采用 `{240,480}`；S13-1′ 的三条断言为` | V6-1 |
| 13 | 1732 | 1 | `\| `rev13/checks/check.py` \| 改 \| G5.12、E13-4′、联合键、有效视图（C1` | V6-9 |
| 14 | 1740 | 1 | `\| `rev13/checks/literal_consumers.json` \| **新建** \| §3.2 ` | V6-6 |
| 15 | 1869 | 1 | `> 该格式串本身由 `check.py` 的**新增** `GATE0_B1_PAUSE_FMT` 常量承载（见` | V6-9 |
| 16 | 2020 | 1 | `\| 8 \| 改 `check.py`（G5.12、E13-4′、联合键、有效视图 C1…C7 + G2.3b、*` | V6-9 |
| 17 | 2093 | 1 | `\| **P-18** \| `checks/literal_consumers.json` 存在，`dedup_k` | V6-6 |
| 18 | 2184 | 1 | `\| **S21** \| ① `effective_sizes.json`：1 个 override、`direc` | V6-6 |
| 19 | 2226 | 2 | `11. **与 v5 的差异**：只允许 §11.7 列出的 **9 项**（V6-1…V6-9）与 §11.7` | V6-4 |
| 20 | 2240 | 2 | `7. **必须逐条复核 §11.7 的 9 项**（V6-1…V6-9）与 §11.7.2 的机械连带：每行的 ` | V6-4 |
| 21 | 2670 | 2 | `> **扫描规则（与 §2.4.3 的 `rule` / §3.2 / S21② 逐字相同）**：`tokeni` | V6-7 |
| 22 | 2701 | 2 | `改动后            : 30 站点 / 37 命中` | V6-6 |
| 23 | 2802 | 1 | `## 附录 F：本文件的**可机检锚点索引**（供「逐条落实位置」核对；**v5 改为锚点式；v6 增 F-2 ` | M7 |
| 24 | 2811 | 2 | `\| 头部标记 \| `DESIGN_VERSION: v6` \| 2 \|` | M7 |
| 25 | 2820 | 1 | `\| §0.8 v6 闭合表 \| `### 0.8 v5 → v6 闭合表` \| 2 \|` | M7 |
| 26 | 2839 | 3 | `\| §11 \| `## §11 差异清单` \| 2 \|` | M7 |
| 27 | 2855 | 64 | `\| 逐文件内容钉 \| `per_file_token_multiset` \| 16 \|` | M4 + M7 |
| 28 | 2938 | 3 | `  §11.3（RELAXATION 的六条恢复声明 + 机械替换/必要连带）。**没有第四类**——verif` | M9 |
| 29 | 2954 | 1 | `\| **为什么是 BLOCKER 级** \| 它是 `freeze.txt` / `H-decisions` /` | V6-5 |
| 30 | 2971 | 3 | `\| **(b) 旧文本 → 新文本** \| 去重键：`(file, line, token)` → **`(fi` | V6-6 |
| 31 | 2982 | 1 | `\| **ITEM-3** \| §0.2 表前插注「v4 对该表的**唯一**改动是第 15 行」（v4 **33` | V6-2 |
| 32 | 3059 | 34 | `3. 三查（本清单的三条硬断言，逐条可机检）：(a) `§0.2` 的插注必须同时点名第 **3**、**5**` | V6-3 + M10 |
| 33 | 3106 | 58 | `### 11.7 v5 → v6 差异清单（9 项闭合 + 机械连带；核验者用它确认**无夹带**）` | M9 |
| 34 | 3181 | 1 | `  （基线 34/41、改动后 30/37、`must_disappear` 4/6、`per_file_tok` | M8 + V6-6 |
> **说明**：§11.7 自身也是被登记对象（hunk 33 就是整节），因此「登记表自身」不构成第四类——这与 v6 的处置一致，
> 只是现在**逐 hunk 列出**，不再依赖 v6 那种从未定义的措辞。v6→v7 的同类表见 **§11.8.4**。

### 11.8 v6 → v7 差异清单（12 条 ITEM 的闭合 + 机械连带；核验者用它确认**无夹带**）

> 本节是 v7 相对**被取代设计 v6** 的全部改动。四件套与 §11.1–§11.3 同构：(a) v6 锚点（章节 + **v6 行号** + 唯一片段）；
> (b) 旧 → 新；(c) 支撑机检；(d) 反向测试。**v6 行号一律指 v6 文件**（3,190 行 / `a472c4c3…`）；v7 的位置见 §11.8.1 的
> 「v7 落点」列与 §0.9。

#### 11.8.0 统计与可复现命令（唯一口径；已在 v7 上执行）

> **为什么统计跑在「归一化文件」上**：§11.8.4 的表是**按 hunk 数生成**的，它的行数会改变 `diff -u v6 v7` 的增删行数——
> 于是「统计」会随「生成式表格自身的行数」变化，形成自指（v6 就栽在这类自指上）。因此本节与 §11.9 的一切读数都在
> `v7n` 上计算：`v7n` = v7 删掉 `<!-- V7-HUNKS:BEGIN -->` 与 `<!-- V7-HUNKS:END -->` 之间（含两行哨兵）的表块后的文本；
> 该表块自身由 **V7-11** 登记（「登记表自身不构成第四类」，与 §11.7.3 的 note 同一惯例）。

```bash
cd /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design
V6=rev13-criteria-amendments-design-v6.md
V7=/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v7.md
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
lines=open('$V7',encoding='utf-8').read().split('\n')
b=lines.index('<!-- V7-HUNKS:BEGIN -->'); e=lines.index('<!-- V7-HUNKS:END -->')
open('/tmp/v7n.md','w',encoding='utf-8').write('\n'.join(lines[:b]+lines[e+1:]))
"
diff -u "$V6" /tmp/v7n.md > /tmp/v6-to-v7n.diff
grep -c '^@@' /tmp/v6-to-v7n.diff                     # 34
grep '^+' /tmp/v6-to-v7n.diff | grep -vc '^+++'        # 524
grep '^-' /tmp/v6-to-v7n.diff | grep -vc '^---'        # 145
git diff --no-index --numstat "$V6" /tmp/v7n.md        # 525 / 146
```

difflib 口径（`SequenceMatcher(autojunk=False)`，按行）在同一份 `v7n` 上：**opcode 总数 136，非 equal 68
（replace 62 / insert 6 / delete 0），inserted 524 / deleted 145**。
与 §11.7.0 同一计数陷阱：`grep '^-' | grep -vc '^---'` 会连内容行 `---` 一起丢；`--numstat` 的空行对齐口径不同。
**本节只允许这一套读数**；任何与 `grep -c '^@@'` 不符的写法都算假（verify6-ITEM-02 的同类）。

```text
s03corr    1 [147]
s07blk1    1 [241]
s08n3      1 [268]
blk1why    1 [3049]
v65        1 [3231]
s1170read  1 [3218]
s82row3    1 [2110]
s07note    1 [235]
f2head     1 [2950]
n6         1 [271]
v68        1 [3234]
f2check    1 [2954]
s70ident   1 [2048]
c9         1 [2822]
s32c       1 [1312]
v67        1 [3233]
v61        1 [3227]
r139       1 [171]
a1311      1 [183]
s39        1 [1529]
s23d       1 [2262]
n4         1 [269]
v66        1 [3232]
hdr        1 [4]
s03t       1 [112]
s2t        1 [520]
s61t       1 [1794]
apA        1 [2408]
apD        1 [2848]
s96t       1 [2304]
c1head     1 [2541]
s1173      1 [3252]
s1184      1 [3496]
s09        1 [277]
m13        1 [42]
m14        1 [60]
s11        1 [332]
m17        1 [225]
m18        1 [3579]
```

<!-- V7-IDX:BEGIN -->
```python
# 索引脚本：排除两个「引用块」（本块 V7-IDX 与 §11.8.4 的前缀列 V7-HUNKS），逐条打印行号；期望每条恰好 1 行
V7='/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v7.md'
lines=open(V7,encoding='utf-8').read().split('\n')
b=lines.index('<!-- V7-IDX:BEGIN -->'); e=lines.index('<!-- V7-IDX:END -->')
hb=lines.index('<!-- V7-HUNKS:BEGIN -->'); he=lines.index('<!-- V7-HUNKS:END -->')
ANCHORS={
    's03corr': '> v4 的 63 位值在 v7 中**不出现在任何身份行',
    's07blk1': '| **BLOCKER-1** | A1 前缀 sha256 被写成 63 位（5 处）',
    's08n3': '| **N-3** | §11.1 称「63 位值全文零出现」为假 | §11.1 BLK-1',
    'blk1why': '它是 `freeze.txt` / `H-decisions` / `P-1` / `P-19` / `S24` 的判定基准',
    'v65': '| **V6-5** | N-3（「63 位值零出现」为假） | §11.1 BLK-1',
    's1170read': '读数（与 §11.5 第 4 条同一口径与同一计数陷阱）：**`diff -u` = 34 hunks',
    's82row3': '| 3 | `checks/literal_consumers.json` | 新建（§3.2 的唯一清单',
    's07note': '> **48 个唯一行号**的逐条机检表见',
    'f2head': '### F-2 §0.7 的文本锚点机检表（锚点 → v5 行号 → **v7 行号**',
    'n6': '| **N-6** | §0.7 的 `L2099` 指向 R-11 而非表首（同值 2 处）',
    'v68': '| **V6-8** | N-6（§0.7 的 L2099） | §0.7 的说明',
    'f2check': '> **自检方式（逐行、可脚本化，不依赖子串唯一性；sha12 一律为',
    's70ident': '- 本文件所依据的设计（= 冻结本体）= rev13-criteria-amendments-design-v7.md',
    'c9': '### C-9 本文件自身的身份（写完后现算；**不写回本文件**）',
    's32c': '| `legs/scripts/aggregate.py:72` | `B1_BY_KEY` 字典的**值字符串**',
    'v67': '| **V6-7** | N-5（`STRING` 术语） | §2.4.3 的 `rule`',
    'v61': '| **V6-1** | ITEM-1（§3.5 的 m=60 残留） | §3.5「v4/v5 处置」段',
    'r139': '| **R13-9** | §2.1 B13-5′ 表第 4 行；§2.1 B13-5′.a；§7 F-5 |',
    'a1311': '| **A13-11** | §2.1 B13-2′；§9.4 S25 | `mask_declared`',
    's39': '机检：§9.4 的 S24 附带断言「身份表里出现的每个',
    's23d': '④ `H-decisions.md` 含 §7.0 的**全部**子串（含逐字句、`0.8969`',
    'n4': '| **N-4** | `per_file_token_multiset` 钉 `check.py {60:14}`',
    'v66': '| **V6-6** | N-4（`per_file_token_multiset` vs `G2.3b`） | §2.4.3',
    'hdr': '=DESIGN_VERSION: v7',
    's03t': '### 0.3 三条硬边界（v7 自证，本轮现算，命令见附录 C-1）',
    's2t': '## §2 判据条款 v7（规范性正文）',
    's61t': '### 6.1 v7 改动/不动的文件与字节区间',
    'apA': '## 附录 A：规范性格言 v7（每条一段，可直接实现）',
    'apD': '## 附录 D：范围外提案（**未获授权、不得随 v7 冻结**）',
    's96t': '### 9.6 A13-16：本版（v7）的核验要求',
    'c1head': 'HEAD(写稿时观测；**非判据**，复算不依赖它)=a029d6a6f34cb7f6ab8f463d90d19645b878cc00   branch=round/r84-construction',
    's1173': '#### 11.7.3 完备性（逐 hunk 的显式映射表；原规则「未覆盖 > 0 ⇒ FAIL」不放宽）',
    's1184': '#### 11.8.4 逐 hunk 覆盖表（v6 → v7；判据同 §11.7.3）',
    's09': '### 0.9 v6 → v7 闭合表（verify6 的 12 条 ITEM → v7 落点 → 机检 → 反向测试）',
    'm13': '- **自称约定（v7 修订；verify6-ITEM-12 的闭合）**：v7 的正文是 v6 的逐字副本',
    'm14': 'v7 保留 v6 的全部结构、全部裁决与 v6 对 v5 的闭合结果（2 PARTIAL + 7 新发现）',
    's11': '**三份裁决、各项设计与各份核验报告的身份（A13-9 要求逐项给 sha；本轮现算）**',
    'm17': '- v6 相对 v5 的改动**全部**列在 §11.7（9 项语义 + M1…M10 机械连带',
    'm18': '交付回执同时记录：写入路径 `/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v7.md`、',
}
for k in ANCHORS:
    a=ANCHORS[k]; ex=a.startswith('='); a=a.lstrip('=')
    hits=[i+1 for i,l in enumerate(lines) if (l==a if ex else a in l) and not (b<=i<=e or hb<=i<=he)]
    print('%-10s %d %s' % (k, len(hits), hits))
```
<!-- V7-IDX:END -->

#### 11.8.1 十二项语义改动（V7-1…V7-12）

> 「旧 → 新」列的字符串是**描述**，不复写被判为「应为零命中」的整串（v6 的教训：把待清零的字符串写进登记表，会让
> 自己的零命中断言当场证伪）。v6 行号一律指 v6 文件（3,190 行 / `a472c4c3…`）。

| ID | 项（verify6） | v6 锚点（v6 行号 + 唯一片段） | 旧 → 新 | v7 落点 | 机检 | 反向测试 |
|---|---|---|---|---|---|---|
| **V7-1** | ITEM-01：N-3 两处计数为假 | §0.8 的 N-3 行（v6 **232**，N-3 的断言列）；§11.1 的「为什么」格（v6 **2957**，`只出现 **1 次**`）；§0.3 的更正块（v6 **121–123**，`必须**全部**落在上述四处`）；§0.7 的 BLOCKER-1 行（v6 **207**，`「说明错值」的四处`）；V6-5 的机检列（v6 **3135**） | 完整值计数 `1 → 2`；片段计数 `3 → 6`（并列出 6 个位置）；「只出现 1 次」→「只作为唯一错值片段出现在 (a) 与本格的机检命令中（2 行）」；两处「四处」→「6 处」 | L147 / L241 / L268 / L3049 / L3231 | `grep -cF` 完整值 == 2、片段 == 6，6 个位置逐一对上；正确值前缀计数 == 9（§11.9 已执行） | 任一处仍写 1/3 且另一处不改 ⇒ 两处互斥 ⇒ 红 |
| **V7-2** | ITEM-02：§11.7.0 的三套互斥读数 | §11.7.0 的读数段（v6 **3123–3125**） | 删掉第二、第三套读数，只留 **34 / +264 / −76、264 / 76、54（48/6/0）、inserted 264 / deleted 76** | L3218 | 按文内命令复算，六个数字逐字相等；本节不再出现第二、三套的任何一组（§11.9） | 写回任一假读法 ⇒ 复算不符 ⇒ 红 |
| **V7-3** | ITEM-03：§8.2 第 3 行的旧命中数 | §8.2 第 3 行（v6 **2037**，该行的旧命中数） | 旧值 → `30 站点 / 37 命中`（与 §3.2 / §6.1 / S21② 一致） | L2110 | 该行含 37；全文旧值零命中（§11.9） | 改回旧值 ⇒ 与 37 互斥 ⇒ 红 |
| **V7-4** | ITEM-04：F-2 只 45 行、缺 3 锚点、反向测试不成立 | §0.7 的说明（v6 **199–201**，`45 个唯一行号`）；F-2 表头（v6 **2869**）；§0.8 的 N-6 行（v6 **235**）；V6-8 行（v6 **3138**，`新增 **F-2**（45 行锚点表）`） | `45 → 48`；F-2 补 **L2087 / L2100 / L2964**；N-6 与 V6-8 的反向测试改为「§0.7 锚点集合相等（48 个）」 | L235 / L2950 / L271 / L3234 | F-2 有 48 行；集合相等断言通过；三行在表内（§11.9） | 删任一行，或把 §0.7 改回 2099 ⇒ 集合不相等（49 / 含 2099）⇒ 红 |
| **V7-5** | ITEM-05：F-2 自检命令与表中 sha12 不同口径 | F-2 的自检说明（v6 **2870–2874**，`**自检方式（逐行、可脚本化，不依赖子串唯一性）**`） | 命令改为 `awk 'NR==<n>{printf "%s",$0}'`（**不含**行尾 LF），并在表头写明口径 | L2954 | 按新命令复算 48/48 一致；旧口径 48/48 全不符（§11.9） | 改回旧口径 ⇒ 全不符 ⇒ 红 |
| **V7-6** | ITEM-06：§7.0「设计身份」与 C-9 仍指 v5 | §7.0 的「设计身份」段（v6 **1977–1978**，`本文件所依据的设计 = rev13-criteria-amendments-design-v5.md`）；C-9（v6 **2746–2755**，`design_v5_sha256`） | 判定语义 = **本设计自身**；两处指向 v7 文件名；字段名改为 v7 的三项；被取代设计 v6 的身份移到 `SUPERSEDED_DESIGN` 与 §11.8.2 | L2048 / L2822 | 两处 v5 文件名与 v5 字段名零命中；v7 字段名与 §6.4 的 `freeze.txt` 段落一致（§11.9） | 改回 v5 ⇒「文件名 v5 + 哈希 v7」自相矛盾 ⇒ 红 |
| **V7-7** | ITEM-07：V6-7 的零命中断言为假（§3.2 的 C 表另有一处旧写法） | §3.2 的 C 表（v6 **1244**）；V6-7 的机检列（v6 **3137**） | C 表去掉术语前的限定词（与 N-5 的统一术语一致）；V6-7 的断言收窄为「§0.1–§10 内恰好 1 行，即 §0.8 的 N-5 行」 | L1312 / L3233 | §0.1–§10 内该术语恰好 1 行且是 N-5 行（§11.9） | 把 C 表改回旧写法 ⇒ 命中 2 行且第二行不在允许清单 ⇒ 红 |
| **V7-8** | ITEM-08：V6-1 的「正文无该说法」不精确 | V6-1 的机检列（v6 **3131**） | 改为「无**肯定式生效条款**」+ 可复现判据（每一命中行必须同时含 `撤回`/`曾把`/`残留` 之一） | L3227 | 4 行命中全部满足；EOL 正则仍零命中（§11.9） | 新增一条肯定式 ⇒ 不含三个否定标记 ⇒ 红 |
| **V7-9** | ITEM-09：§0.4 引用不存在的 §2.2 子节 | §0.4 的 R13-9 行（v6 **142**）、A13-11 行（v6 **154**） | 两个子节号 → `§2.1 B13-5′.a` 与 `§9.4 S25` | L171 / L183 | §0.1–§10 内两个子节号零命中（§11.9） | 改回 ⇒ 悬空引用 ⇒ 红 |
| **V7-10** | ITEM-10：三处编号/锚点错配 | §3.9（v6 **1461**）；S23 行（v6 **2189**）；§0.8 的 N-4 行（v6 **233**）；V6-6 行（v6 **3136**） | 断言编号 S25 → **S24**；S23④ 的子串清单补 `rule_b1.gate_sample_set`（与 §7.0 的 12 项一致）；指针位置改为 `v6 L844–L865`；v5 **190** 归到 §0.7、V6-6 的落点改 `L844` | L1529 / L2262 / L269 / L3232 | §3.9 的编号为 S24；S23④ 与 §7.0 的清单逐项相同；归属正确（§11.9） | 任一处改回 ⇒ 与 §7.0/S24/§1.1 的实际断言不符 ⇒ 红 |
| **V7-11** | ITEM-11：§11.7.3 的判据不可机械执行 | §11.7.3（v6 **3156–3160**） | 整节重写为**逐 hunk 的显式映射表**（34 行）+ 四条可脚本判据；新增 §11.8.4（v6→v7 的同类表）与 §11.9（传递性） | L3252 / L3496 | 表行数 == 34（= v5→v6 hunk 数）；前缀与 ID 全部对得上；§11.8.4 的 34 行 == 归一化 hunk 数（§11.8.0；右端 = v7 文件） | 删任一行 ⇒ 行数 ≠ hunk 数 ⇒ 未覆盖 hunk > 0 ⇒ `DESIGN_VERDICT = FAIL`（不放宽） |
| **V7-12** | ITEM-12：自称约定未贯彻（9 处）+ C-1 的 HEAD | 头部 1–7、§0.3（v6 **86**）、§2（v6 **452**）、§6.1（v6 **1726**）、附录 A（v6 **2332**）、附录 D（v6 **2769**）、§0.6（v6 **188**）、A13-17（v6 **1553**）、A13-16（v6 **159**）、§9.6（v6 **2231**）、C-1 的 HEAD 行 | 9 处自称 `v5` → `v7`；C-1 的 HEAD → `a029d6a6…`（写稿时观测、非判据）；自称约定改写为 **11 条可机检判据**并说明为何不再声称「全文零命中」 | L4 / L112 / L520 / L1794 / L2408 / L2848 / L2304 / L2541 | 11 条判据逐条成立（§11.9） | 任一处改回 v5/v6 ⇒ 该处判据红 |

#### 11.8.2 机械与结构性连带（M11…M18）与被取代设计 v6 的身份

| ID | 改动 | v7 落点 | 为什么必须 | 反向测试 |
|---|---|---|---|---|
| **M11** | 头部身份块（标题 / `DESIGN_VERSION` / `SUPERSEDES` / `BASELINE_VERIFICATION` / 新增 `SUPERSEDED_DESIGN`） | L4 | 身份链必须指向 v7 与 verify6 判决，并**写全**被取代设计 v6 的四项身份 | 改回 `DESIGN_VERSION: v6` ⇒ 与 §0.9、§11.8 矛盾 |
| **M12** | supersedes 列表加 v6 身份行；冲突条款改「以 v7 为准」；v6/v7 任务两分；对象清单补 verify5/verify6 报告 | L16–L36 | 历史链与任务边界 | 删 v6 身份行 ⇒ 身份链断 |
| **M13** | 自称约定改写（11 条判据 + 为什么不再声称「全文零命中」） | L42 | verify6-ITEM-12 的根因是「条件自我实现」；把主张改成可核对的有限集 | 删任一条判据 ⇒ §0.9 的 ITEM-12 行无落点 |
| **M14** | §0.1 前置 v7 摘要段（12 项 + 三项不变式） | L60 | 一句话结论 | 删该段 ⇒ §0.9 无导语 |
| **M15** | 新增 §0.9 闭合表（12 行，v7 行号现算） | L277 | 交付物（12 项落点与机检） | 删表 ⇒ 12 项无落点 |
| **M16** | §1.1 的身份表：标题改「三份裁决、各项设计与各份核验报告」；`设计 v4（本文件的基座）` 去掉括注；补 `设计 v5` / `设计 v6（本文件的基座 / 被取代设计）` / `v5 核验报告` / `v6 核验报告` 四行 | L332（§1.1 身份表标题；V7-IDX 的 `s11 1 [332]` 同值） | 原表把 v4 标成「本文件的基座」且缺 v5/v6 与两份报告（本轮新发现 N-16） | 保留「v4 是本文件的基座」⇒ 与 M11/M12 矛盾 |
| **M17** | §0.6 的步骤账（v6 / v7 两段）、§9.5 第 11 条、§9.6 第 7 条、§10.1 第 15/16 行、§10.3 第 4 条、附录 F-1 的锚点行与计数 | L225 等 | 完备性口径必须指向 §11.8/§11.9；F-1 的子串与计数随版本行变化 | 保留「与 v5 的差异 / §11.7 的 9 项」⇒ 与 §11.8 不符 |
| **M18** | 文末身份与交付声明（路径 v7、第八/九条声明） | L3574 / L3579（节标题 / 交付声明正文；V7-IDX 的 `m18 1 [3579]` 同值） | 交付物 | 路径写 v6 ⇒ 回执与产物不符 |

**被取代设计 v6 的身份（逐字复核用；v7 必须写全这四项 + 核验报告）**

| 项 | 值 |
|---|---|
| 文件名 | `rev13-design/rev13-criteria-amendments-design-v6.md` |
| sha256 | `a472c4c31be4baf4c8d1cb80489dad92b41b89ef7444de5f7d60d800b8f7bdb7` |
| 行 / 字节 | **3,190 行 / 282,543 B**（LF 行尾：3,190 个 LF、0 个 CRLF、以 LF 结尾） |
| commit | `a029d6a6f34cb7f6ab8f463d90d19645b878cc00`（分支 `round/r84-construction`；单文件新增 3,190 行） |
| 独立核验 | verify6：`/private/tmp/r84-rev13-design-verify6/report.md`，1,069 行 / 65,867 B / sha256 `fc4edb75988b77e90dc9d808281cf694dd13c7ade3f2824c875b005df347c22e`，`VERDICT: PASS / BLOCKERS: 0 / ITEMS: 12 / RELAXATIONS_FOUND: none / READY_TO_IMPLEMENT: no` |

#### 11.8.3 本轮新发现的同类缺陷（已一并修，逐条给位置与修法）

> 判据：只修「会让下一轮核验再次 FAIL」的同类缺陷（假的机检断言、内部数字/行号/编号矛盾、身份自指错误），
> 不新增判据、不改阈值/样本量/统计口径/判决标签/`legs_order`。

| # | 位置（v6） | 问题 | 修法 | 是否已修 |
|---|---|---|---|---|
| **N-16** | §1.1（约 L268–L279） | 身份表把 `设计 v4` 标成「（本文件的基座）」，而 v6 的基座是 v5；且表内缺 `设计 v5` / `设计 v6` / `v5 核验报告` / `v6 核验报告` 四行，标题却写「两份设计/核验」 | 见 M16：改标题、去括注、补四行（v5/v6 设计行与两份报告行，含 sha256 与行/字节） | **是** |
| **N-17** | §0.3 的更正块（v6 L121–L123） | 「命中行号必须**全部**落在上述四处」为假（实际 6 处）；`grep -c '50589450bc79'` 必须 ≥5 也与其自身输出不符（v6 实测 8 行） | 见 V7-1：改为 6 处 + 6 个标签 + 三个精确计数（6 / 9 / 2；8 是 v6 的旧计数，v7 实测为 9） | **是** |
| **N-18** | §0.7 的 BLOCKER-1 行（v6 L207） | 「`grep -n` 命中只允许出现在……四处（§0.3 / §0.7 / §11.1(a) / §11.1(d)）」——既数错、又列错（§0.7 本身不含该串） | 见 V7-1：改为 6 处并列出真实位置 | **是** |
| **N-19** | §9.5 第 11 条（v6 L2229）与 §9.6 第 7 条（v6 L2243–2244） | 在 v7 语境下仍写「与 v5 的差异 / §11.7 的 9 项」，会让核验者按 v6 的改动面核对 v7 | 见 M17：改为「与 v6 的差异 / §11.8 的 12 项」，并保留 v5→v6 的角度作为历史 | **是** |
| **N-20** | §0.8 的表头（v6 L223） | 「`v6 落点` 的行号是写完后现算的」在 v7 中会被读成 v7 行号（实际是 v6 行号） | 见 §0.8 表头注入：明确「v6 落点的行号是 **v6 文件**的行号；v7 的行号见 §0.9 与 §11.8.1」 | **是** |
| **N-21** | 附录 F-1（v6 L2809–L2865） | 两行子串随版本变化（`DESIGN_VERSION: v6`、`本文件 supersedes v1、v2、v3、v4 与 v5`），且缺 §0.9 / §11.8 / §11.8.4 / §11.9 的锚点行 | 见 M17：换子串、补四行、并**逐行重算** `grep -cF` 计数（重算结果见 F-1 表内的数字） | **是** |
| **N-22** | §11.7.1 的 V6-6「v6 落点 L1248」与 §0.8 的 N-4「（L1248）」 | 两处把 §3.2 的「M 类 = 1 站点」段当作 `literal_consumers` 指针对象；指针对象实际在 v6 L844–L865 | 见 V7-10 | **是** |

#### 11.8.4 逐 hunk 覆盖表（v6 → v7；判据同 §11.7.3）

> **归一化约定（必须读）**：本表描述的是 **v6 → v7 这一步**（右端 = v7 文件本身：3,605 行 / 331,541 B / sha256 `03b59130…9541`；v8 自身的改动面见 §11.10，v9 自身的改动面见 §11.11），即 `diff -u v6 v7`
> 在「去掉本表所在块」之后的 hunk 集。去掉方式：把 `<!-- V7-HUNKS:BEGIN -->` 与 `<!-- V7-HUNKS:END -->` 之间的行（含两端的哨兵行）从 v7 文件删除，
> 得到 `v7n`，再 `diff -u v6 v7n`。**理由**：本表的行数由它自己描述的对象决定（自指），归一化让「被描述的对象」
> 与「描述的文本」解耦；本表所在块自身由 **V7-11** 登记，属「登记表自身不构成第四类」的同一惯例（§11.7.3 的 note）。
> 判据四查：① 本表数据行数 == **归一化后** `diff -u v6 v7n` 的 hunk 数（**34 == 34**）；② 第 n 行的「首条新增行前缀」== 第 n 个 hunk
> 的第一条 `+` 行的前 56 个字符（先截断、再把 `|` 转义为 `\|`）；③ 每行 ID 列按 `+` 分隔后的**每个** token ∈ {V7-1…V7-12} ∪ {M11…M18}（第 34 行因此只写 `V7-11`）；④ 未覆盖 hunk = 0，否则 `DESIGN_VERDICT = FAIL`（不放宽）。
> **两种口径的读数都按同一右端（v7 文件）固定，v7 实测**：归一化 `diff -u v6 v7n` = **34 hunks / +524 / −145**（`git diff --no-index --numstat` 525 / 146；difflib `SequenceMatcher(autojunk=False)` 136 个 opcode、非 equal 68（replace 62 / insert 6 / delete 0）、inserted 524 / deleted 145 —— 见 §11.8.0）；
> 未归一化 `diff -u v6 v7` = **34 hunks / +560 / −145**（numstat 561 / 146；difflib 同为 136 / 68（62/6/0）、inserted 560 / deleted 145）。**两口径的 hunk 数相同（34 == 34）**，差别只在新增/删除行数——本表的行数对应**归一化**值。
>
> 行号列（`新侧起始`）按 **`v7n`** 计；本表与 §11.9 之后是 §11.10（v8 修复清单）、§11.11（v9 修复清单）、「本文件身份与交付声明」与 `Critical Files`（v7 时只有后两者；v8 追加 §11.10，v9 追加 §11.11）。

<!-- V7-HUNKS:BEGIN -->
| 1 | 1 | 11 | `# r84 rev13 判据修订包设计 **v7**` | M11 + M12 |
| 2 | 26 | 31 | `  - **v6**：`rev13-design/rev13-criteria-amendments-desig` | M12 |
| 3 | 109 | 1 | `### 0.3 三条硬边界（v7 自证，本轮现算，命令见附录 C-1）` | V7-12 |
| 4 | 144 | 6 | `> v4 的 63 位值在 v7 中**不出现在任何身份行、输出块或判据字符串里**；它只作为「这是错值」的说明` | V7-1 |
| 5 | 168 | 1 | `\| **R13-9** \| §2.1 B13-5′ 表第 4 行；§2.1 B13-5′.a；§7 F-5 \| ` | V7-9 |
| 6 | 180 | 2 | `\| **A13-11** \| §2.1 B13-2′；§9.4 S25 \| `mask_declared` 规范` | V7-9 + V7-12 |
| 7 | 207 | 3 | `它已披露且由 R13-5/R13-7 授权，本裁决与 v7 均**未新增**任何放宽。` | V7-12 |
| 8 | 222 | 8 | `- v6 相对 v5 的改动**全部**列在 §11.7（9 项语义 + M1…M10 机械连带，逐 hunk ` | M17 |
| 9 | 254 | 3 | `> 本表是 **v6 步骤**的验收索引（**历史**；v7 只更正 N-3 的计数、N-4 的指针位置与 N-` | V7-1 + V7-4 + V7-10 |
| 10 | 265 | 31 | `\| **N-3** \| §11.1 称「63 位值全文零出现」为假 \| §11.1 BLK-1 的「为什么是 B` | V7-1 + V7-4 + V7-10 |
| 11 | 329 | 1 | `**三份裁决、各项设计与各份核验报告的身份（A13-9 要求逐项给 sha；本轮现算）**` | M16 |
| 12 | 339 | 5 | `\| 设计 v4 \| `e71a4de1d8ef081b18f080179813fb6a11d85cc515301` | M16 |
| 13 | 517 | 1 | `## §2 判据条款 v7（规范性正文）` | V7-12 |
| 14 | 1309 | 1 | `   \| `legs/scripts/aggregate.py:72` \| `B1_BY_KEY` 字典的**值` | V7-7 |
| 15 | 1526 | 1 | `机检：§9.4 的 S24 附带断言「身份表里出现的每个 sha256/行/字节都等于现算值」（对三份裁决 + ` | V7-10 |
| 16 | 1618 | 1 | `\| **A13-17** \| §0.6 的范围闸门；超出项只能在**附录 D**，且标注「未获授权、不得随 v7` | V7-12 |
| 17 | 1791 | 1 | `### 6.1 v7 改动/不动的文件与字节区间（**含 A13-2 的三处登记之一**；v7 相对 v6 未改` | V7-12 |
| 18 | 2043 | 6 | `- **语义判定（verify6-ITEM-06）**：本条目是**本设计自身（= 最终冻结的设计文件）**的身` | V7-6 |
| 19 | 2107 | 1 | `\| 3 \| `checks/literal_consumers.json` \| 新建（§3.2 的唯一清单；`d` | V7-3 |
| 20 | 2259 | 1 | `\| **S23** \| ① `power_disclosure` 的 `P13_6_LINE` 字节 sha25` | V7-10 |
| 21 | 2299 | 2 | `11. **与 v6 的差异**：只允许 §11.8 列出的 **12 项**（V7-1…V7-12）与 §11` | M17 |
| 22 | 2313 | 3 | `7. **必须逐条复核 §11.8 的 12 项**（V7-1…V7-12）与 §11.8.2 的机械连带（M1` | M17 |
| 23 | 2353 | 2 | `\| 15 \| **v6 新增：verify5 的 2 PARTIAL + 7 新发现的闭合** \| §0.8 闭` | M17 |
| 24 | 2401 | 2 | `4. §11 的差异清单：12 项（v4→v5）+ 9 项（v5→v6，§11.7）+ 12 项（v6→v7，§` | M17 |
| 25 | 2538 | 1 | `HEAD(写稿时观测；**非判据**，复算不依赖它)=a029d6a6f34cb7f6ab8f463d90d19` | V7-12 |
| 26 | 2822 | 7 | `# 本文件 = v7（冻结本体）；被取代设计 v6 的身份见 §11.8.2` | V7-6 |
| 27 | 2845 | 1 | `## 附录 D：范围外提案（**未获授权、不得随 v7 冻结**）` | V7-12 |
| 28 | 2890 | 10 | `\| 头部标记 \| `DESIGN_VERSION: v7` \| 5 \|` | M17 |
| 29 | 2918 | 75 | `\| §11 \| `## §11 差异清单` \| 5 \|` | M17 + V7-4 + V7-5 |
| 30 | 3021 | 1 | `## §11 差异清单（§11.1–§11.6：v4 → v5；§11.7：v5 → v6（历史）；§11.8：` | M17 |
| 31 | 3031 | 2 | `  **73/73、未覆盖 0**。§11.5 给出机械核对方法与**可复现**统计。**v6 的改动见 §11` | M17 |
| 32 | 3198 | 4 | `### 11.7 v5 → v6 差异清单（**历史：v6 步骤**；9 项闭合 + 机械连带；核验者用它确认*` | V7-11 + M17 |
| 33 | 3215 | 9 | `读数（与 §11.5 第 4 条同一口径与同一计数陷阱）：**`diff -u` = 34 hunks / +2` | V7-2 |
| 34 | 3249 | 289 | `#### 11.7.3 完备性（逐 hunk 的显式映射表；原规则「未覆盖 > 0 ⇒ FAIL」不放宽）` | V7-11 |
<!-- V7-HUNKS:END -->

### 11.9 覆盖的传递性（v5 → v7n；计数证据，已在 v7 上执行）

> §11.7.3 独立证明了 **v5 → v6** 的 34 个 hunk 全部有归属（两个文件都冻结，永久可复算）；§11.8.4 独立证明了
> **v6 → v7n** 的 hunk 全部有归属。两步的并集覆盖 `v5 → v7n` 的**全部**新增行——这不是新判据，而是前两表的推论：
> 一行若相对 v5 是新增，则它要么已存在于 v6（⇒ 属 §11.7.3 的登记），要么是 v7 新引入的（⇒ 属 §11.8.4 的登记）。
> 与 §11.8.0 同一归一化口径（`v7n` = 去掉 §11.8.4 的表块），因此下面五个计数**不随表块行数变化**。

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import difflib
V5='rev13-criteria-amendments-design-v5.md'; V6='rev13-criteria-amendments-design-v6.md'
V7N='/tmp/v7n.md'
def added(p,q):
    a=open(p,encoding='utf-8').read().split('\n'); b=open(q,encoding='utf-8').read().split('\n')
    out=set()
    for tag,i1,i2,j1,j2 in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if tag!='equal':
            for j in range(j1,j2): out.add(b[j])
    return out
A=added(V5,V7N); B=added(V5,V6); C=added(V6,V7N)
print('|A|',len(A),'|B|',len(B),'|C|',len(C),'|A-(B|C)|',len(A-(B|C)),'|(B|C)-A|',len((B|C)-A))
"
```

**实测**：`|A|` = **620**、`|B|` = **246**、`|C|` = **484**、`|A − (B ∪ C)|` = **0**、`|(B ∪ C) − A|` = **103**。
⇒ `A − (B ∪ C)` 为空（**0 行未登记**），即 `diff(v5, v7n)` 的每个新增行都能落到 §11.7.3 或 §11.8.4 的某一条。
`(B ∪ C) − A` 非 0 的部分是「先删后加、内容回到 v5 原样」的行（去重集合口径），不影响覆盖结论。

---
### 11.10 v8 修复清单（1 BLOCKER + 9 ITEM；v7 → v8 的唯一改动面）

> **身份**：v8 = v7 的逐字副本 + 本节登记的 **1 BLOCKER + 9 ITEM** + 本节本身。被取代设计 v7 与本次基线核验
> （verify7）的身份见首部 `SUPERSEDED_DESIGN` 与 `BASELINE_VERIFICATION` 两行。**首部五字段** = 标题行（L1）+
> `DESIGN_VERSION` / `SUPERSEDES` / `BASELINE_VERIFICATION` / `SUPERSEDED_DESIGN`（L4–L7）：字段名与顺序与 v7
> 逐字相同，只更新取值。
> **不放宽**：10 处修复全部是「删除假断言 / 收紧表述 / 补齐披露 / 修正自述与计数」；阈值、样本量、统计口径、
> `legs_order`、判决标签、`NP-*` 注册条件、门控条件**零改动**（A13-17）；`criteria.json` 前 424,455 B 与第
> 2422–2461 行的 sha256 不变（A13-15）；零新增 `NP-*`（A13-1）。
> **改动面（可复核）**：v8 相对 v7 只做**逐行替换**（替换不改变行数）+ 本节插入。被替换的 v7 行共 **32** 行：
> L1、L4–L7、L51、L53、L150、L172、L288、L297、L731、L2008、L2256、L2261、L3049、L3449、L3455、L3467、L3469、
> L3489、L3498–L3499、L3502–L3505、L3507、L3530、L3535、L3538、L3543（L729 / L730 / L3500 / L3501 逐字未变）；
> 其余正文逐字未变。
> **行号约定**：本节插在 §11.9 之后、`## 本文件身份与交付声明` 之前 ⇒ **本节之前的一切 v7 行号在 v8 中同号**
> （「v7 行号」列可直接 `sed -n '<n>p'` 复核）；v7 的交付声明与 `Critical Files` 顺延「本节行数」行
> （v8 实测：交付声明标题在 **3819** 行，v7 为 3574）。
> **历史层（必须按此读）**：§0.1 / §0.3 / §0.6 / §0.9 / §11.7 / §11.8 / §11.9 中一切以 `v7` 指代「本文件」的
> 句子（含 §0.3 的 11 条自称判据、§9.6 的「本版（v7）」、§11.8.2 的 M 表）、`v7 落点` 的行号，以及
> §11.8.0 / §11.9 的统计，都是 **v7 轮**的自述与在 **v7 文件**上的实测（右端 = v7 文件：3,605 行 / 331,541 B /
> sha256 `03b59130…9541`）；v8 **不改写其数值**，只在此声明端点。可机检的非缺陷推论：把 §11.8.0 的 V7-IDX
> 脚本改指向 v8 时，判 `DESIGN_VERSION` 的那条锚点会由 1 命中变为 0——这是版本升级的预期结果。

#### 11.10.1 逐条修复（ID / v7 行号 / 问题 / v8 位置 / 片段 / 机检与期望）

> 统一前缀（本节命令只读两个文件；下文所有命令假定 `V6` / `V7` / `V8` 已在当前 shell 中按下面两行赋值，`V6` 取同目录的 `rev13-criteria-amendments-design-v6.md`）：
> `V7=/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v7.md`
> `V8=/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v8.md`

**(1) BLOCKER-1（N-23）PMI 的 P1′ 第 3 条：两个互斥时序条件写在同一个合取里**

- v7 行号：**L729–L731**（v8 同号；仍为 3 行，不增删行）。
- 问题：要求**每个** `void_attempts[*]` 同时满足 `end_utc ≤ created_at` 与 `start_utc ≥ created_at`；对非空 void
  列表在算术上不可满足（`start_utc ≤ end_utc`），会把 A13-3(4) 明文允许的「PMI → 同槽位重跑 → 终局」判成
  `NP-INSTRUMENT`；与 §3.3 的 L1387（「终局 `start_utc ≥ created_at`」）也矛盾。
- v8 修复：`void_attempts[*]` 只受 `end_utc ≤ created_at` 约束；`start_utc ≥ created_at` 的主语改为**终局**
  `meta.json`（与 L1387 同义），并写明两者分工；不把任何「必须满足」降级为「可选」。
- 修复后片段：且终局 `meta.json.start_utc ≥ INTERRUPTION.created_at`（判据命令里的 grep 串逐字含其前面的反引号）
- 机检与期望：
```bash
sed -n '729,731p' "$V8" | tr -d '\n' | grep -cF '对每个 `void_attempts[*]`，其 `end_utc ≤ INTERRUPTION.created_at`'   # 1
sed -n '729,731p' "$V8" | tr -d '\n' | grep -cF '且终局 `meta.json.start_utc ≥ INTERRUPTION.created_at`'                # 1
sed -n '729,731p' "$V8" | tr -d '\n' | grep -cF '形态），且 `start_utc'                                              # 0
sed -n '1387p' "$V8" | grep -cF '`end_utc ≤ created_at` 且终局 `start_utc ≥ created_at`'                            # 1
```

**(2) ITEM-01（决定性）§11.1 的「为什么是 BLOCKER 级」格仍是旧计数**

- v7 行号：**L3049**。
- 问题：该格仍写「只出现 **1 次**」、`grep -c` == **1**、片段 == **3**；实测完整值 2 行、片段 6 行，且 verify6
  要求替换成的句子不在该格 ⇒ §0.8 的 N-3 机检（该格含该句）在本文件上为假，§0.8 N-3 / §0.9 ITEM-01 /
  §11.7.1 V6-5 / §11.8.1 V7-1 的「已修」自报在目标行上不成立。
- v8 修复：整格改写为「只作为唯一错值片段出现在 (a) 与本格的机检命令中（2 行）」，计数写 **2** / **6**，并列出
  6 个位置（L150 / L268 / L3045 / L3048 / L3049 / L3231）。
- 修复后片段：只作为唯一错值片段出现在 (a) 与本格的机检命令中（2 行）
- 机检与期望（同一 shell；`H`/`F` 需与后面的 `grep` 同进程）：
```bash
sed -n '3049p' "$V8" | grep -cF '只出现 **1 次**'                                                # 0
sed -n '3049p' "$V8" | grep -cF '只作为唯一错值片段出现在 (a) 与本格的机检命令中（2 行）'          # 1
H=$(sed -n '3045p' "$V8" | grep -oE 'cf1eb46a[0-9a-f]{55}' | head -1); printf '%s' "$H" | wc -c   # 63
grep -cF "$H" "$V8"                                                                                              # 2
F=$(printf '%s' "$H" | cut -c19-29); grep -cF "$F" "$V8"                                                 # 6
```

**(3) ITEM-02 §0.9 / §11.8.1 / §11.8.4 的 hunk 计数自相矛盾（33 vs 34；raw/norm 标签错）**

- v7 行号：**L297**、**L3455**、**L3498–L3505**（§11.8.4 的 note；右端口径一并改写）。
- 问题：三处称「§11.8.4 有 **33** 行 == 归一化 hunk 数」「§11.8.0 的未归一化值比归一化多 1」；实测表 **34** 行、
  归一化 `diff -u v6 v7n` **34** hunks、未归一化 `diff -u v6 v7` 也是 **34** hunks（差别在增删行数：归一化
  +524/−145、未归一化 +560/−145）。且 §11.8.0 的命令就跑在 `v7n` 上，把它称作「未归一化」是标签错。
- v8 修复：33 → **34**；删除「多 1」；两种口径分开各给一套读数；把右端固定为 **v7 文件**（v6→v7 是历史步骤）。
- 修复后片段：§11.8.4 的 **34** 行
- 机检与期望：
```bash
sed -n '297p' "$V8" | grep -cF '§11.8.4 的 **34** 行'                       # 1
sed -n '3455p' "$V8" | grep -cF '§11.8.4 的 34 行 == 归一化 hunk 数'         # 1
sed -n '3498,3505p' "$V8" | grep -cF '33 行'                               # 0
sed -n '3504,3505p' "$V8" | grep -cF '多 1'                                 # 0
sed -n '3505p' "$V8" | grep -cF '34 == 34'                                  # 1
```

**(4) ITEM-03 §11.8.4 有四行的「新增行数」与实测不符**

- v7 行号：表行 **21 / 26 / 29 / 34** = **L3530 / L3535 / L3538 / L3543**。
- 问题：claimed 3 / 9 / 76 / 290（合计 529），实测 **2 / 7 / 75 / 289**（合计 524）；起始行与前缀都对，只有计数列错。
- v8 修复：计数改为 2 / 7 / 75 / 289。
- 机检与期望：
```bash
sed -n '3530p;3535p;3538p;3543p' "$V8" | awk -F'|' '{gsub(/ /,"",$2);gsub(/ /,"",$3);gsub(/ /,"",$4);print $2, $3, $4}'
# 21 2299 2 / 26 2822 7 / 29 2918 75 / 34 3249 289
sed -n '3510,3543p' "$V8" | awk -F'|' '{gsub(/ /,"",$4); s+=$4} END{print s}'   # 524
```

**(5) ITEM-04 §11.8.4 第 34 行的 ID 列不合该表判据③**

- v7 行号：**L3543**（判据③在 **L3503**）。
- 问题：第 34 行的 ID 列含「§11.8 全节（…）」「§11.9」「§11.8.3 的 N-16…N-22」，不在 {V7-1…V7-12} ∪ {M11…M18} 内。
- v8 修复：第 34 行 ID 列收敛为单个合法 ID **`V7-11`**（该 hunk 的成因就是 §11.7.3 的重写与 §11.8.4/§11.9 的插入；
  §11.8.1/§11.8.2 每行登记各自的改动见该行自身的落点）；判据③同时明确为「按 `+` 分隔的**每个** token 必须 ∈ 集合」。
- 机检与期望：见 §11.10.3 的聚合检查（`rows 34 bad [] sum 524`）。

**(6) ITEM-05 §11.8.2 的 M16 / M18 落点行号错**

- v7 行号：**L3467**（M16，原写 L331）、**L3469**（M18，原写 L3492）。
- 问题：L331 是空行（§1.1 身份表标题在 **L332**）；L3492 是 §11.8.3 的 N-20 行（交付声明标题在 **L3574**、正文在
  **L3579**）。§11.8.0 的 V7-IDX 输出即为 `s11 1 [332]` / `m18 1 [3579]`。
- v8 修复：M16 → **L332**；M18 → **L3574 / L3579**（均为 **v7 文件**行号，与「v7 落点」列的定义一致）。
- 机检与期望：
```bash
sed -n '3467p' "$V8" | grep -cF '| L332'                                  # 1
sed -n '3469p' "$V8" | grep -cF '| L3574 / L3579'                         # 1
sed -n '332p'  "$V7" | grep -cF '三份裁决、各项设计与各份核验报告的身份'    # 1
sed -n '3574p' "$V7" | grep -cF '## 本文件身份与交付声明'                  # 1
sed -n '3579p' "$V7" | grep -cF '交付回执同时记录'                         # 1
```

**(7) ITEM-06 §11.8.3 的 N-17 计数错（8 → 9）**

- v7 行号：**L3489**。
- 问题：「三个精确计数（6 / 8 / 2）」；`8` 是 **v6** 的旧计数（v6 实测 8 行），v7 的对应值是 **9**。
- v8 修复：改为「（6 / 9 / 2；8 是 v6 的旧计数，v7 实测为 9）」。
- 机检与期望：
```bash
sed -n '3489p' "$V8" | grep -cF '（6 / 9 / 2'   # 1
sed -n '3489p' "$V8" | grep -cF '（6 / 8 / 2'   # 0
```

**(8) ITEM-07 L51 的「189 行」为假**

- v7 行号：**L51**。
- 问题：实测（v7）含 `v5`/`v6` 的行 **330**（子串口径）/ **320**（词边界）、含 `v5` **224** / 含 `v6` **180**；
  没有任何自然口径得到 189。
- v8 修复：改写为 v8 实测值（同一口径、同一命令）：**348 行**含 `v5` 或 `v6`（`v5` **233** / `v6` **192**；
  按词边界 **338**）。
- 机检与期望：
```bash
python3 -B -c "ls=open('$V8',encoding='utf-8').read().split('\n');print(sum(1 for l in ls if 'v5' in l or 'v6' in l), sum(1 for l in ls if 'v5' in l), sum(1 for l in ls if 'v6' in l))"
# 348 233 192
python3 -B -c "import re;ls=open('$V8',encoding='utf-8').read().split('\n');wb=re.compile(r'(?<![0-9A-Za-z_])v[56](?![0-9A-Za-z_])');print(sum(1 for l in ls if wb.search(l)))"
# 338
```

**(9) ITEM-08 四处交叉引用/归属错误（小）**

- v7 行号：**L53**、**L150**、**L288**、**L3449**。
- 问题与修复：
  - L53：逐 hunk 表是 **§11.8.4**（§11.8.3 是新缺陷登记表）⇒ `§11.8.3` → `§11.8.4`。
  - L150：「三个数字都由 §11.9 的脚本现算」为假（§11.9 只做 v5→v7n 的集合统计）⇒ 改为「三条 `grep -cF` 命令即
    本节的完整口径」，并注明 §11.9 不产出这三个数。
  - L288：「（§11.9 复算）」同上 ⇒ 改为「v7 实测：用本节给出的三条命令复算；§11.9 是 v5→v7n 的集合统计，
    不产出本节数字」。（verify7 记 L287；实测该串在 **L288**，见 §11.10.4。）
  - L3449：v6 锚点 `2872–2874` → **`2870–2874`**（「自检方式」段首在 v6 **L2870**）。
- 机检与期望：
```bash
sed -n '53p'   "$V8" | grep -cF '§11.8.4 的'                     # 1
sed -n '53p'   "$V8" | grep -cF '§11.8.3 的'                     # 0
sed -n '150p'  "$V8" | grep -cF '§11.9 的脚本现算'               # 0
sed -n '150p'  "$V8" | grep -cF '§11.9 只做 v5→v7n 的集合统计'    # 1
sed -n '288p'  "$V8" | grep -cF '§11.9 复算'                     # 0
sed -n '3449p' "$V8" | grep -cF 'v6 **2870–2874**'               # 1
sed -n '2870p' "$V6" | grep -cF '**自检方式（逐行、可脚本化，不依赖子串唯一性）**'   # 1
```

**(10) ITEM-09 S22 的 `narrower_band_is_forbidden` 与 R13-10 的措辞张力**

- v7 行号：**L172**（§0.4 的 R13-10 行）、**L2008**（§7.0 的 R13-10 条目）、**L2256**（§9.4 导语）、**L2261**（S22 行）。
- 问题：R13-10 原文「不产生 `CheckerError` 或任何判决后果」，而 §9.4 声称每条 FAIL 都是 `CheckerError`；
  S22 承载 `narrower_band_is_forbidden` 即为字面反例。
- v8 修复：四处统一为「**冻结期** selfcheck：失败阻止冻结（fail-closed，方向比裁决更严，不是放宽），但不产生
  campaign 期 `check.py` 的 `CheckerError`、不写入 `checker.json`、不进入 G4/`gate_mapping`、不改变任何 campaign
  判决标签」。
- 机检与期望：
```bash
sed -n '172p'  "$V8" | grep -cF '不产生 campaign 期'                          # 1
sed -n '2008p' "$V8" | grep -cF '不产生 campaign 期 check.py 的 CheckerError'   # 1
sed -n '2256p' "$V8" | grep -cF '冻结期'                                      # 1
sed -n '2261p' "$V8" | grep -cF '冻结期'                                      # 1
```

#### 11.10.2 v8 的身份判据（5 条 + 3 条身份串，可机检）

> v8 **不**重新实例化 §0.3 的 11 条**v7** 自称判据。**理由（v10 更正，verify9-ITEM-8；verify8-ITEM-5）**：①–③ 是**头部三行**（`DESIGN_VERSION` / `SUPERSEDES` / 标题），
> 任何版本落盘都必然改变它们，与「6 处标题」无关；④–⑧ 是 5 处标题、⑨ 是 §0.4 的 A13-16 行，这 6 项在 v7/v8/v9/v10 上均为真；⑩ 是 §9.6 标题（v9 起改为 v9/v10，故 v9/v10 为假）；⑪ 是 §7.0/C-9 自指（v7/v8 为真，v9/v10 已更正故为假）。**下列 8 条身份判据以 v8 为右端，对 v9 / v10 运行全部返回 0（版本落盘预期）；v10 自身的身份判据见 §11.12.1。**

```bash
sed -n '4p' "$V8" | grep -cE '^DESIGN_VERSION: v8$'                                              # 1
sed -n '5p' "$V8" | grep -cE '^SUPERSEDES: v7$'                                                   # 1
sed -n '1p' "$V8" | grep -cF '**v8**'                                                             # 1
sed -n '7p' "$V8" | grep -cF '03b5913092de6aecc94f0c5d98f61a9ceecb6d222632f31b44cae89016ba9541'    # 1
sed -n '7p' "$V8" | grep -cF '3,605 行 / 331,541 B'                                               # 1
sed -n '7p' "$V8" | grep -cF '3c514e2360e14e4f0fd88df25d5aae219753e092'                           # 1
sed -n '6p' "$V8" | grep -cF '0337f3e99f87e1c4f87bba4d7df0535474bda7f9161b22880d92aff19bbd4fd0'    # 1
sed -n '6p' "$V8" | grep -cF '650 行 / 43,791 B'                                                  # 1
```

#### 11.10.3 聚合机检（§11.8.4 表与 hunk 数；只读）

```bash
# A. §11.8.4 的表：34 行；ID 集合法；计数合计 524
python3 -B -c "ls=open('$V8',encoding='utf-8').read().split('\n');b=ls.index('<!-- V7-HUNKS:BEGIN -->');e=ls.index('<!-- V7-HUNKS:END -->');rows=[r for r in ls[b+1:e] if r.startswith('|')];ok={'V7-%d'%i for i in range(1,13)}|{'M%d'%i for i in range(11,19)};bad=[];tot=0
for r in rows:
    c=r.strip().strip('|').split('|');tot+=int(c[2].strip())
    for t in c[-1].split('+'):
        t=t.strip()
        if t not in ok: bad.append((c[0].strip(),t))
print('rows',len(rows),'bad',bad,'sum',tot)"
# 期望：rows 34 bad [] sum 524

# B. hunk 数（右端 = v7 文件；不落盘）
diff -u "$V6" <(python3 -B -c "import sys;ls=open(sys.argv[1],encoding='utf-8').read().split('\n');b=ls.index('<!-- V7-HUNKS:BEGIN -->');e=ls.index('<!-- V7-HUNKS:END -->');sys.stdout.write('\n'.join(ls[:b]+ls[e+1:]))" "$V7") | grep -c '^@@'   # 34
diff -u "$V6" "$V7" | grep -c '^@@'                             # 34
diff -u "$V6" <(python3 -B -c "import sys;ls=open(sys.argv[1],encoding='utf-8').read().split('\n');b=ls.index('<!-- V7-HUNKS:BEGIN -->');e=ls.index('<!-- V7-HUNKS:END -->');sys.stdout.write('\n'.join(ls[:b]+ls[e+1:]))" "$V7") | grep '^+' | grep -vc '^+++'   # 524
diff -u "$V6" "$V7" | grep '^+' | grep -vc '^+++'       # 560
```
（`V6` = 同目录的 `rev13-criteria-amendments-design-v6.md`；`V7` / `V8` 见 §11.10.1 的前缀。）

#### 11.10.4 verify7 报告的偏差（如实登记）

1. ITEM-08 的第 3 处：verify7 写「v7 **L287**（§0.9 的 ITEM-02 行）」；实测该串（`§11.9 复算`）在 **L288**（L287 是
   ITEM-01 行），修在 L288。该项判断本身成立（该指针确实是假的），只有行号差 1。
2. 其余九项（BLOCKER-1、ITEM-01、ITEM-02、ITEM-03、ITEM-04、ITEM-05、ITEM-06、ITEM-07、ITEM-09）的位置与读数
   经复算成立：完整值 2 行（L3045 / L3049）、片段 6 行（L150 / L268 / L3045 / L3048 / L3049 / L3231）、正确值前缀
   9 行；§11.8.4 表 34 行、四行计数 3/9/76/290 → 2/7/75/289（合计 529 → 524）；M16/M18 的正确行号为 332 /
   3574、3579；v6 的正确值前缀计数为 8（v7 为 9）。
3. 除上述 1 处行号差 1 外，本轮未发现 verify7 的其它判断错误。

#### 11.10.5 范围外登记（**未获授权、不得随冻结**）

1. §11.8.1 的 V7-1 机检列仍写「正确值前缀计数 == 9（§11.9 已执行）」，而 §11.9 只做 v5→v7n 的集合统计、不计算
   该计数——与 ITEM-08 同类，但 verify7 未列入本轮清单；**未获授权、不得随冻结**，本轮不改。
2. §0.1、§0.6、§11.8.2 中仍以 `v7` 指代「本文件」（**v9 已修复 §7.0 / C-9 / 交付路径**，见 §11.11.1 的 ITEM-1 与 ITEM-2）；v8 按「其余内容逐字
   不变」保留为历史层（见 §11.10 导语）；其余「全文自指零残留」须另开一轮并单独取授权，**未获授权、不得随冻结**。
3. §11.8.0 的 V7-IDX 脚本把路径硬编码为 v7 文件；v8 不重跑、不改写其输出块（其数值是 v7 实测）。
   **未获授权、不得随冻结**。
4. 本轮**无任何实现类提案**：不含 `check.py` / `selfcheck.py` / `rev12/legs/scripts/*` / 判据包的任何实现建议。

#### 11.10.6 v8 交付声明

- 写入路径：`/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v8.md`（`.peri/plans/`，被 `.gitignore` 忽略）。
- 本轮回执给出本文件的 `sha256` / 行数 / 字节数；本文件**不内嵌自身哈希**（同 v7 的约定）。
- 声明：**未起栈 / 未测量 / 未构建**；**未改 `rev12/`、`rev12-run/`、`rev13-design/` 或任何既有证据的字节**；
  **未写 `__pycache__` / `*.pyc`**（所有 Python 均 `PYTHONDONTWRITEBYTECODE=1 python3 -B`）；**未做任何 git 写操作**；
  **未运行 `rev12/legs/scripts/plan.py`**、未跑 Gate 0、未跑 campaign；**未读 `/private/tmp/peri-r75/`**；
  **除本文件外未修改任何文件**。

---

### 11.11 v9 修复清单（verify8 的 6 条 ITEM；v8 → v9 的唯一改动面）

> **身份**：v9 = v8 的逐字副本 + 本节登记的 **6 条 ITEM**（全部落在「版本自述 / 索引 / 计数」层）+ 本节本身。
> 被取代设计 v8 与本次基线核验（verify8）的身份见首部 `SUPERSEDED_DESIGN` 与 `BASELINE_VERIFICATION` 两行；
> **首部五字段** = 标题行（L1）+ `DESIGN_VERSION` / `SUPERSEDES` / `BASELINE_VERIFICATION` / `SUPERSEDED_DESIGN`（L4–L7），
> 字段名与顺序与 v8 逐字相同，只更新取值。
> **不放宽**：6 项修复全部是「修正自指 / 补身份行 / 指向本轮 / 修自检期望 / 明确历史层适用范围 / 补冻结前置行」；
> 阈值、样本量、统计口径、`legs_order`、判决标签、`NP-*` 注册条件、门控条件**零改动**（A13-17）；
> `criteria.json` 前 424,455 B 与第 2422–2461 行的 sha256 不变（A13-15）；零新增 `NP-*`（A13-1）。全部读数见 §11.11.3。
> **改动面（可复核）**：v9 相对 v8 只做**逐行替换**（替换不改变行数）+ **四个插入块**（v8 L344 之后 +2、L350 之后 +2、
> L2357 之后 +2、附录 F-1 末行之后 +2）+ **本节**（插在 `## 本文件身份与交付声明` 之前，+369 行）。
> 被替换的 v8 行共 **38** 行，逐行归属见 §11.11.6；`diff` 形状与比对命令同见 §11.11.6。其余正文逐字未变。
> **行号约定**：第一个插入点（v8 L344 之后）之前的 v8 行号在 v9 中同号；之后的 v8 行号按 §11.11.6 的偏移表换算。
> **历史层（必须按此读）**：文首前言（v7/v6/v5 的任务段与「自称约定（v7 修订）」段）、§0.1 / §0.3（其 11 条自称判据已加注「v7 轮口径」）/ §0.6 / §0.9 / §11.7 / §11.8 / §11.9 / §11.10
> 中一切以 `v7` 或 `v8` 指代「本文件」的句子、`v7 落点` / `v8 位置` 的行号，以及 §11.8.0 / §11.9 / §11.10.3 的统计，
> 都是**前轮**的自述与在**前轮文件**上的实测（右端分别为 v7 / v8 文件）；v9 只对自身（本文件、本冻结、本设计的落点与行号）写 `v9`。
> 可机检的非缺陷推论：把 §11.8.0 的 V7-IDX 改指向 v9 时，四条版本落盘锚点（`hdr` / `s70ident` / `s96t` / `m18`）由 1 命中变为 0
> ——这是版本升级的预期结果；v9 的等价索引（12 条整行精确检查，每条期望 1）见 §11.11.2。

#### 11.11.1 逐条修复（ID / v8 行号 / 问题 / v9 位置 / 片段 / 机检与期望）

> 统一前缀（本节命令只读 v8、v9 与 v10 三个文件；其中 v7 报告行检查按 ITEM-7 改为对 v10 运行，其余仍对 v8/v9；下文假定 `V8` / `V9` 已按下面两行赋值）：
> `V8=/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v8.md`
> `V9=/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v9.md`
> **机检纪律**：除显式标注的正则（`grep -cE`）外，一律 `grep -cFx` = **整行精确**匹配，因此**检查命令自身所在的行不构成命中**，期望值就是命中行数。

**(1) verify8-ITEM-1（最高优先级）§7.0 / C-9 的设计身份仍指 v7**

- v8 行号：**L2045–L2051**（§7.0 的「设计身份」）、**L2825–L2831**（附录 C-9）。verify8 报告 **L786–L798**。
- 问题：§7.0 自己写明「本条目是**本设计自身（= 最终冻结的设计文件）**的身份，**不是**被取代设计的身份」，而 v8 仍写
  `…-v7.md` 与 `design_v7_*`；按此冻结会产出「文件名 v8 + 字段名 v7」的自相矛盾记录。§11.10.5 的四条范围外登记
  **没有**覆盖这两处（verify8 原话：「**§7.0 与 C-9 都不在任何一份清单里。**」）。
- v9 修复：L2047 → 被取代设计 **v8** 的身份写在 `SUPERSEDED_DESIGN` 行与 **§11.11.2**；L2048 → `…-v9.md`；
  L2049–L2050 补记 v8 复发；L2051 → `design_v9_*`，「不得再用」的旧名改为 `design_v7_*`；C-9 的注释、两条命令路径、
  三项字段名与「不得再用」的旧名同步更新。
- 修复后片段：`design_v9_sha256` / `design_v9_lines` / `design_v9_bytes`（**不得**再用 `design_v7_*`）
- 机检与期望：
```bash
grep -cFx -- '- 冻结回执的字段名 = `design_v9_sha256` / `design_v9_lines` / `design_v9_bytes`（**不得**再用 `design_v7_*`）。' "$V9"   # 1
grep -cFx -- '# 本文件 = v9（冻结本体）；被取代设计 v8 的身份见 §11.11.2' "$V9"   # 1
grep -cFx -- 'shasum -a 256 /Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v9.md' "$V9"   # 1
grep -cFx -- 'wc -lc /Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v9.md' "$V9"   # 1
grep -cFx -- '- 本文件所依据的设计（= 冻结本体）= rev13-criteria-amendments-design-v9.md；' "$V9"   # 1
grep -cE 'design_v7_(sha256|lines|bytes)' "$V9"   # 1（仅 §0.3 ⑪ 的 v7 历史条目；该正则在检查行上不自匹配）
```

**(2) verify8-ITEM-2 §1.1 身份表仍把 `设计 v6` 标成基座，且缺 v7 / v8 两行**

- v8 行号：**L344**（整表 L334–L350）。verify8 报告 **L800–L810**。
- 问题：v8 的被取代设计是 v7，但表内仍把 `设计 v6` 标成「本文件的基座 / 被取代设计」，且缺 `设计 v7`、`设计 v8`、
  `v7 核验报告`、`v8 核验报告` 四行（与 verify6-ITEM-04 的 N-16 同类：v7 当时已把括注从 v4 行移走）；表标题还写着
  「本轮现算」，内容却停在一版之前。
- v9 修复：L344 去掉括注；其后插入 `设计 v7` 与 `设计 v8（**本文件的基座 / 被取代设计**）` 两行；v6 核验报告行之后插入
  v7 / v8 两份报告行（v8 报告附正文口径 871 行 / 57,018 B / `10bad195…c61c`）。表内全部数字由 §11.11.3 的 C-1 现算。
- 机检与期望：
```bash
grep -cFx '| 设计 v6 | `a472c4c31be4baf4c8d1cb80489dad92b41b89ef7444de5f7d60d800b8f7bdb7` | 3,190 / 282,543 |' "$V9"                                   # 1
grep -cFx '| 设计 v7 | `03b5913092de6aecc94f0c5d98f61a9ceecb6d222632f31b44cae89016ba9541` | 3,605 / 331,541 |' "$V9"                                   # 1
grep -cFx '| 设计 v8（**本文件的基座 / 被取代设计**） | `989013e1c0c6e162b6e0c821afb58c3dbaf903c9194ba3e2eb40e3fba069fe41` | 3,850 / 352,593 |' "$V9"   # 1
grep -cFx '| v7 核验报告（`/private/tmp/r84-rev13-design-verify7/report.md`，**工作树外**） | `0337f3e99f87e1c4f87bba4d7df0535474bda7f9161b22880d92aff19bbd4fd0` | 650 / 43,791（`VERDICT: FAIL / BLOCKERS: 1 / ITEMS: 9`）|' /Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v10.md   # 1
grep -cFx '| v8 核验报告（`/private/tmp/r84-rev13-design-verify8/report.md`，**工作树外**；正文 871 行 / 57,018 B / `10bad195…c61c`） | `ff1f16c7822417acd260659ebf6cbbe952a0e9acf511acd17f9154166e1dc4cc` | 893 / 58,113（`VERDICT: PASS / BLOCKERS: 0 / ITEMS: 6`）|' "$V9"   # 1
```

**(3) verify8-ITEM-3 §9.5 第 11 条仍规定「与 v6 的差异 … 12 项」（同类：§9.6 的标题与第 7 条）**

- v8 行号：**L2302**；同类 **L2304**（§9.6 标题）、**L2318**（§9.6 第 7 条）。verify8 报告 **L812–L817**。
- 问题：这是独立验证者的「改动面」判据；按现文本执行「会让验证者把 v8 的改动面按 v7 的范围核对」。§9.6 的
  「本版（v7）」与第 7 条同样只指向 v7 的 12 项，不含 §11.10 与 §11.11。
- v9 修复：第 11 条改为「与 v8 的差异：只允许 §11.11 登记的 6 条 ITEM 与版本落盘连带」，并保留 §11.10 / §11.8 / §11.7 /
  §11.5.1 的历史指引与 §11.9 的集合不变式；§9.6 标题改 `本版（v9）`，第 7 条追加 §11.10 的 1 BLOCKER + 9 ITEM 与
  §11.11 的 6 条 ITEM 的逐条复核。
- 机检与期望：
```bash
grep -cFx -- '11. **与 v8 的差异**：只允许 §11.11 登记的 **6 条 ITEM**（替换行 + 插入块，形状见 §11.11.6）与版本落盘的机械连带；v7→v8 的 1 BLOCKER + 9 ITEM 见 §11.10、v6→v7 的 12 项（V7-1…V7-12）与 M11…M18 见 §11.8、v5→v6 的 9 项（V6-1…V6-9 + M1…M10）见 §11.7、v4→v5 的 12 项见 §11.1–§11.3 与 §11.5.1；任何其它字节差异都算夹带。**并须复核 §11.9 的集合不变式**（`diff(v5, v7)` 的新增行 ⊆ 两步登记并集）。' "$V9"   # 1
grep -cFx -- '### 9.6 A13-16：本版（v9）的核验要求' "$V9"   # 1
grep -cE '^### 9\.6 A13-16：本版（v[7]）的核验要求$' "$V9"   # 0（字符类，避免本检查行自身命中 §11.8.0 的 s96t 锚点）
grep -cFx -- '   §11.9 的集合不变式。§11.7 的 9 项（V6-1…V6-9）与 §11.5.1 的 7 个 v4→v5 补登记同样逐条复核。**v9 追加**：必须逐条复核 §11.10 的 1 BLOCKER + 9 ITEM 与 §11.11 的 6 条 ITEM（逐条给落点行号、机检命令与读数），并复核 §11.11.6 登记的改动面形状。' "$V9"   # 1
```
> 说明：第 1 条与第 4 条用 `grep -cFx`（整行精确），检查行带 `grep …` 前缀、不可能与目标行逐字相等；第 3 条用字符类正则
> `v[7]`，避免本检查行自身被 V7-IDX 的 substring 口径计入 `s96t` 锚点（那会把该锚点的 v9 命中数从 0 抬到 2）。

**(4) verify8-ITEM-4 附录 F-1 第 1 行的期望命中数在 v8 上失效（5 → 4）**

- v8 行号：**L2893**（`| 头部标记 |`DESIGN_VERSION: v7` | 5 |`）；失效原因是 v8 的 L4 已改为 v8（verify8 §6.9，报告 **L749–L763**；
  §7 的 **L819–L825**）。F-1 自己的注 ② 写明「任何改动……**改动者必须同步更新**」，故这是**在自己的文件上跑不通的自检行**。
- v9 修复：第 1 行改为 v9 并写 v9 实测期望 **2**（= v9 全文中该串的命中行数：**L4 与本行两条**，全文再无第三处）；
  第 2 行（supersedes）同步为新串，期望 **2**（= **L20 与本行两条**）。两行都由 §11.11.3 的 C-2 脚本复算。
- 机检与期望：
```bash
# C-2 的脚本对 55 行逐条复算；期望输出恰为：F-1 rows 55 bad []
# 第 1/2 行的期望值即上文的 2 / 2（两行都由「正文 1 处 + 本表自指 1 处」构成）
```

**(5) verify8-ITEM-5 §0.3 的 11 条自称判据中 ①②③ 在 v8 上为假；§11.10.2 的理由不覆盖这三条**

- v8 行号：**L46–L50**（11 条判据）、**L42–L45**（自称约定）、**L3755–L3756**（§11.10.2 的理由）。verify8 报告 **L827–L838**。
- 问题：①②③ 是**头部三行**，任何版本落盘都会改变它们；而 §11.10.2 的理由只写「要改 6 处标题」，**不覆盖这三条头部行**
  （verify8 原话：「而 ①②③ **不是标题**，是 3 行头部」）。另：v9 修 §7.0 / C-9 之后，⑪ 也会失效。
- v9 修复（原样，右端 = v9 文件）：L46 把 11 条标注为「**v7 轮的 11 条，历史层**：右端 = v7 文件 3,605 行 / 331,541 B / sha256 `03b59130…9541`；
  v9 自身的身份判据见 §11.11.2」；L52 追加「**适用范围（v9 明示；verify8-ITEM-5 的闭合）**」：①–③ 是头部三行、⑪ 是 §7.0 与附录 C-9 的自指，「任何版本落盘都必然改变它们，这四项只在 **v7 文件**上为真」；④–⑩（6 处标题与 §0.4 的 A13-16 行）按 §11.11.5 保留为历史层；
  L3755–L3756 更正 §11.10.2 的理由并声明「下列 8 条身份判据以 v8 为右端，对 v9 运行全部返回 0」。**v10 更正（verify9-ITEM-8）**：L52 的适用范围改写为「①–③ 是头部三行；④–⑧ 是 5 处标题；⑨ 是 §0.4 的 A13-16 行；⑩ 是 §9.6 标题；⑪ 是 §7.0 与 C-9 的自指」，
  并把 ⑩ / ⑪ 明确为「随版本落盘改为 v9/v10 后为假」（v9 读数 00011111100，见 §11.12.3）；本节对 `$V9` 的四条机检断言的正是上面逐字引用的 v9 原文。
- 机检与期望：
```bash
grep -cFx -- '- **自称判据（v7 轮的 11 条，历史层：右端 = v7 文件 3,605 行 / 331,541 B / sha256 `03b59130…9541`；v9 自身的身份判据见 §11.11.2；只列 11 条，可机检；不承诺「全文再无 v5/v6」）**：① 头部 `DESIGN_VERSION: v7`；② `SUPERSEDES: v6`；' "$V9"   # 1
grep -cFx -- '  核验报告引用；把它们一并改成 `v7` 会制造与事实不符的断言（verify6-ITEM-12 指出的正是这种「条件自我实现」）。**适用范围（v9 明示；verify8-ITEM-5 的闭合）**：①–③ 是头部三行（`DESIGN_VERSION` / `SUPERSEDES` / 标题）、⑪ 是 §7.0 与附录 C-9 的自指，**任何版本落盘都必然改变它们**，这四项只在 **v7 文件**上为真（在 v9 上为假，见 §11.11.3 的逐条读数）；④–⑩（6 处标题与 §0.4 的 A13-16 行）按 §11.11.5 保留为历史层。v9 的身份判据见 §11.11.2，不依赖本节。' "$V9"   # 1
grep -cFx -- '> v8 **不**重新实例化 §0.3 的 11 条**v7** 自称判据。**理由（v9 更正，verify8-ITEM-5）**：①–③ 是**头部三行**（`DESIGN_VERSION` / `SUPERSEDES` / 标题），' "$V9"   # 1
grep -cFx -- '> 任何版本落盘都必然改变它们，与「6 处标题」无关；④–⑩ 的 6 处标题与 §0.4 的 A13-16 行按 §11.11.5 保留为历史层。**下列 8 条身份判据以 v8 为右端，对 v9 运行全部返回 0（版本落盘预期）；v9 自身的身份判据见 §11.11.2。**' "$V9"   # 1
```
> 说明：五条都是 `grep -cFx` **整行精确**匹配——检查行带 `grep …` 前缀，不可能与目标行逐字相等，因此不存在自指命中；目标行即上列模式本身。

**(6) verify8-ITEM-6 §10.1 冻结前置总清单没有本轮（v8）的行**

- v8 行号：**L2340–L2357**（§10.1 的表；第 14/15/16 行分别对应 v5/v6/v7 轮）。verify8 报告 **L840–L844**。
- 问题：v5/v6/v7 每轮都在该清单里有一行，v8 的 10 项闭合与 §11.10.3 的聚合检查**不在**清单里，「冻结前置」因此不覆盖本轮
  修复（verify8 原话：「导致「冻结前置」不覆盖本轮修复」）。
- v9 修复：新增 **第 17 行**（v8：verify7 的 1 BLOCKER + 9 ITEM 的闭合）与 **第 18 行**（v9：verify8 的 6 条 ITEM 的闭合，
  机检列指向 §11.11.3 的全表检查与 diff 形状）。
- 机检与期望：
```bash
grep -cFx -- '| 17 | **v8 新增：verify7 的 1 BLOCKER + 9 ITEM 的闭合** | §11.10（10 项 + §11.10.3 聚合） | §11.10.3 的聚合检查（`rows 34 bad [] sum 524`；归一化/未归一化 hunk 数 34 / 34）+ 32 行改动面的结构比对 |' "$V9"   # 1
grep -cFx -- '| 18 | **v9 新增：verify8 的 6 条 ITEM 的闭合** | §11.11（§11.11.1 的 6 项 + §11.11.6 改动面） | §11.11.3 的机检：附录 F-1 全行、§0.3 的 11 条逐条读数、§10.1 的版本行、`design_v9_*` 与自指串的零残留检查 + diff 形状（替换行数 / 插入块） |' "$V9"   # 1
```

#### 11.11.2 v9 的身份判据（12 条整行精确检查）

> 与 §11.10.2 同一形式：逐行**精确**匹配，每条期望 **1**。`V9` 见 §11.11.1 的前缀。
> **对 §11.10.2 的关系**：那 8 条以 **v8** 为右端；对 v9 运行时会全部返回 0（`DESIGN_VERSION: v8` / `SUPERSEDES: v7` /
> 标题 `**v8**` / v7 的 sha 与行字节 / v7 的 commit / verify7 的 sha 与行字节），这是版本落盘的预期结果，不是缺陷。

```bash
grep -cFx -- '# r84 rev13 判据修订包设计 **v9**' "$V9"   # 1
grep -cE '^DESIGN_VERSION: v[9]$' "$V9"   # 1（字符类，避免本检查行自身成为 F-1 第 1 行的额外命中）
grep -cFx -- 'SUPERSEDES: v8' "$V9"   # 1
grep -cFx -- 'BASELINE_VERIFICATION: verify8 PASS / BLOCKERS 0 / ITEMS 6 / RELAXATIONS_FOUND none / READY_TO_IMPLEMENT no — /private/tmp/r84-rev13-design-verify8/report.md，893 行 / 58,113 B / sha256 ff1f16c7822417acd260659ebf6cbbe952a0e9acf511acd17f9154166e1dc4cc' "$V9"   # 1
grep -cFx -- 'SUPERSEDED_DESIGN: rev13-criteria-amendments-design-v8.md / sha256 989013e1c0c6e162b6e0c821afb58c3dbaf903c9194ba3e2eb40e3fba069fe41 / 3,850 行 / 352,593 B / commit 72fbdaa3b912405fceaf63241bea02a0a2bb4c34' "$V9"   # 1
grep -cFx -- '- 本文件所依据的设计（= 冻结本体）= rev13-criteria-amendments-design-v9.md；' "$V9"   # 1
grep -cFx -- '# 本文件 = v9（冻结本体）；被取代设计 v8 的身份见 §11.11.2' "$V9"   # 1
grep -cFx -- '- 冻结回执的字段名 = `design_v9_sha256` / `design_v9_lines` / `design_v9_bytes`（**不得**再用 `design_v7_*`）。' "$V9"   # 1
grep -cFx -- '### 9.6 A13-16：本版（v9）的核验要求' "$V9"   # 1
grep -cFx -- '交付回执同时记录：写入路径 `/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v9.md`、' "$V9"   # 1
grep -cFx -- '| 设计 v8（**本文件的基座 / 被取代设计**） | `989013e1c0c6e162b6e0c821afb58c3dbaf903c9194ba3e2eb40e3fba069fe41` | 3,850 / 352,593 |' "$V9"   # 1
grep -cFx -- '| 设计 v7 | `03b5913092de6aecc94f0c5d98f61a9ceecb6d222632f31b44cae89016ba9541` | 3,605 / 331,541 |' "$V9"   # 1
```
> 第 2 条用 `v[9]` 字符类而非字面 `v9`：这样这条检查行自身不会成为 F-1 第 1 行的「额外命中」（F-1 的期望值是 **2**，
> 由 L4 与本表自指构成）。

#### 11.11.3 全表机检读数（本文件上现算）

**C-1 身份（只读；`shasum -a 256` / `wc -lc`）**

```bash
cd /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
for v in 1 2 3 4 5 6 7 8; do f=rev13-design/rev13-criteria-amendments-design-v$v.md; printf 'v%s %s %s ' "$v" "$(wc -l < "$f")" "$(wc -c < "$f")"; shasum -a 256 "$f" | cut -d' ' -f1; done
for f in rev13-design/rev13-design-verify-report-20261106.md rev13-design/rev13-design-verify-report-v2-20261106.md rev13-design/rev13-design-verify-report-v3-20261106.md rev13-design/rev13-design-verify-report-v4-20261106.md; do printf '%s ' "$f"; wc -l < "$f" | tr -d '\n'; printf ' %s ' "$(wc -c < "$f")"; shasum -a 256 "$f" | cut -d' ' -f1; done
for f in /private/tmp/r84-rev13-design-verify5/report.md /private/tmp/r84-rev13-design-verify6/report.md /private/tmp/r84-rev13-design-verify7/report.md /private/tmp/r84-rev13-design-verify8/report.md; do printf '%s ' "$f"; wc -l < "$f" | tr -d '\n'; printf ' %s ' "$(wc -c < "$f")"; shasum -a 256 "$f" | cut -d' ' -f1; done
```
读数（v9 本轮回执据此写 §1.1 的四条新行；v1–v6 行与旧报告行逐值复现，未变）：
`v7 3605 331541 03b59130…9541`、`v8 3850 352593 989013e1…fe41`、
`verify7 650 43791 0337f3e9…4fd0`、`verify8 893 58113 ff1f16c7…c4cc`（正文 871 行 / 57,018 B / `10bad195…c61c`）。

**C-2 附录 F-1 全表（55 行；判定口径 = 子串命中行数）**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import sys
L=open(sys.argv[1],encoding='utf-8').read().split('\n')
s=[i for i,l in enumerate(L) if l.startswith('| 定位 | 唯一子串')][0]
e=[i for i,l in enumerate(L) if i>s and l.startswith('> **计数口径')][0]
rows=[]
for l in L[s+2:e]:
    if not l.startswith('|'): continue
    p=[x.strip() for x in l.strip().strip('|').split('|')]
    rows.append((p[0],p[1][1:-1],int(p[2])))
bad=[(a,x,sum(1 for l in L if a in l)) for _,a,x in rows if sum(1 for l in L if a in l)!=x]
print('F-1 rows',len(rows),'bad',bad)
" "$V9"
# 期望：F-1 rows 55 bad []
```

**C-3 §0.3 的 11 条在 v9 上的逐条读数（v7 轮口径；非 v9 的自述断言）**

| 条 | 判据（§0.3 原文） | 机检（对 `$V9`，整行/整串） | v7 | v8 | v9 |
|---|---|---|---:|---:|---:|
| ① | 头部 `DESIGN_VERSION: v7` | `sed -n '4p'` + `grep -cF` | 1 | 0 | **0** |
| ② | `SUPERSEDES: v6` | `sed -n '5p'` + `grep -cF` | 1 | 0 | **0** |
| ③ | 标题行含 `**v7**` | `sed -n '1p'` + `grep -cF` | 1 | 0 | **0** |
| ④ | §0.3 标题含 `v7 自证` | 整行精确（§0.3 标题） | 1 | 1 | 1 |
| ⑤ | §2 标题 `判据条款 v7` | 整行精确 | 1 | 1 | 1 |
| ⑥ | §6.1 标题 `v7 改动/不动的文件` | 整行前缀 | 1 | 1 | 1 |
| ⑦ | 附录 A 标题 `规范性格言 v7` | 整行前缀 | 1 | 1 | 1 |
| ⑧ | 附录 D 标题 `不得随 v7 冻结`（§0.6 / §0.4 同句） | 整行前缀 | 1 | 1 | 1 |
| ⑨ | §0.4 的 A13-16 行含 `v7 由全新 verifier 核验` | 整行前缀 | 1 | 1 | 1 |
| ⑩ | §9.6 标题 `本版（v7）` | `grep -cE '^### 9\.6 A13-16：本版（v[7]）的核验要求$'` | 1 | 1 | **0** |
| ⑪ | §7.0 冻结本体行指 `…-v7.md` + C-9 字段 `design_v7_*` | `grep -cFx`（v7 冻结本体行）= 0 且（v9 行）= 1 | 1 | 1 | **0** |

结论（v9）：**④–⑨ = 6 条为真；①–③、⑩、⑪ = 5 条为假**——全部是「头部三行 + §9.6 标题 + §7.0/C-9 自指」，已由 §0.3 的
「v7 轮口径」标注与 §11.11.5 覆盖，**不是 v9 的自述断言**。

**C-4 V7-IDX 39 个锚点在 v9 上（右端 = v7 文件时 39/39；对 v9 跑时有 4 个 0，均为版本落盘锚点）**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import ast,re,sys
P=sys.argv[1]; L=open(P,encoding='utf-8').read().split('\n')
b=L.index('<!-- V7-IDX:BEGIN -->'); e=L.index('<!-- V7-IDX:END -->')
blk='\n'.join(L[b:e+1]); A=ast.literal_eval('{'+re.search(r'ANCHORS=\{(.*?)\n\}',blk,re.S).group(1)+'\n}')
hb=L.index('<!-- V7-HUNKS:BEGIN -->'); he=L.index('<!-- V7-HUNKS:END -->')
bad=[]
for k,a in A.items():
    ex=a.startswith('='); t=a.lstrip('=')
    h=[i+1 for i,l in enumerate(L) if (l==t if ex else t in l) and not (b<=i<=e or hb<=i<=he)]
    if len(h)!=1: bad.append((k,len(h),h))
print('anchor count:',len(A)); print('non-1-hit:',bad)
" "$V9"
# 期望：anchor count: 39 / non-1-hit: [('s70ident', 0, []), ('hdr', 0, []), ('s96t', 0, []), ('m18', 0, [])]
# （四项都是版本落盘锚点：§7.0 冻结本体行、头部 DESIGN_VERSION、§9.6 标题、文末交付路径；在 v7 文件上该 39 条全为 1）
```
v9 的等价索引见 §11.11.2（12 条，全部 1）。

**C-5 聚合：§11.10.3 的两套读数在 v9 上仍成立**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
ls=open('$V9',encoding='utf-8').read().split('\n');b=ls.index('<!-- V7-HUNKS:BEGIN -->');e=ls.index('<!-- V7-HUNKS:END -->')
rows=[r for r in ls[b+1:e] if r.startswith('|')];ok={'V7-%d'%i for i in range(1,13)}|{'M%d'%i for i in range(11,19)};bad=[];tot=0
for r in rows:
    c=r.strip().strip('|').split('|');tot+=int(c[2].strip())
    for t in c[-1].split('+'):
        t=t.strip()
        if t not in ok: bad.append((c[0].strip(),t))
print('rows',len(rows),'bad',bad,'sum',tot)
"
# 期望：rows 34 bad [] sum 524（V7-HUNKS 块与 v8 逐字相同，故在 v9 上同值）
# 归一化 / 未归一化 hunk 数（右端 = v7 文件）：34 / 34；新增行（归一化 / 未归一化）：524 / 560
```
（这两组是 v6→v7 的历史读数，右端固定为 v6 / v7 文件；v9 只复核其文本与我插入的本节不改变该块。）

**C-6 不放宽的三项不变式（对 `rev12/` 现算）**

```bash
C=rev12/criteria.json
wc -l < "$C"; wc -c < "$C"; shasum -a 256 "$C"
head -c 424455 "$C" | shasum -a 256
sed -n '2422,2461p' "$C" | wc -l; sed -n '2422,2461p' "$C" | wc -c; sed -n '2422,2461p' "$C" | shasum -a 256
for v in 7 8 9; do grep -oE 'NP-[A-Z][A-Z0-9_-]*' "rev13-design/rev13-criteria-amendments-design-v$v.md" | sort -u | tr '\n' ' '; echo; done
```
读数：`7357 / 432,839 / f0fa8cf8…`；前缀 `cf1eb46a…`；第 2422–2461 行 `40 / 1,246 / 9411e6e1…`；
`NP-*` 三版集合完全相同（`NP-BYTE NP-EFFICACY NP-FRAME NP-INSTRUMENT NP-NOT-RUN NP-PLATFORM NP-REPORTING NP-TAIL NP-VOID`，9 个，差集空）。

**C-7 §0.3 的自指计数（L51）与 §11.11.6 的改动面**

```bash
python3 -B -c "import re,sys;ls=open(sys.argv[1],encoding='utf-8').read().split('\n');wb=re.compile(r'(?<![0-9A-Za-z_])v[56](?![0-9A-Za-z_])');print(sum(1 for l in ls if 'v5' in l or 'v6' in l), sum(1 for l in ls if 'v5' in l), sum(1 for l in ls if 'v6' in l), sum(1 for l in ls if wb.search(l)))" "$V9"
# 期望：369 239 212 359（与 L51 的四个数字逐字相等）
```

#### 11.11.4 verify8 报告的偏差（planner 自报，不推翻任何结论）

1. **Check 6.9 的编号笔误**：该节末尾写「Result: FAIL（1 行）→ **记为 ITEM-3**」（verify8 报告 **L763**），但 §7 里
   附录 F-1 那条是 **ITEM-4**（**L819**），ITEM-3 是 §9.5（**L812**）。纯编号笔误，不影响结论；本节按 §7 的编号引用。
2. 其余我复算过的读数（`893 / 58,113 / ff1f16c7…`、正文 `871 / 57,018 / 10bad195…`、
   `rows 34 bad [] sum 524`、`34 / 34` 与 `+524 / +560`、`16 hunks`、`|A| 620 / |B| 246 / |C| 484 / 0 / 103`、v8 的 `348 / 233 / 192 / 338`；
   NP-* 三版相同、A13-15 两项 sha、V7-IDX 在 v7 上 39/39 与在 v8 上 38+`hdr 0`、F-1 53 行 1 失败于 L2893）**逐项复现**，
   未发现第二处不符。

#### 11.11.5 范围外登记（**未获授权、不得随冻结**）

1. **文首前言与 §0.1 / §0.6 的历史叙述**仍以 `v7` 作「本文件」的主语（v7/v6/v5 的任务段、自称约定、摘要与范围闸门）。改写摘要与范围闸门需重写整段，
   超出 6 条 ITEM 的范围；v10 只更正前言的对象清单与报告份数（版本落盘连带，§11.12.4），其余按 §11.11 导语作为历史层保留。**未获授权、不得随冻结**。
2. **5 处章节标题仍含 `v7`**：§0.3（`v7 自证`）、§2（`判据条款 v7`）、§6.1（`v7 改动/不动的文件`）、
   附录 A（`规范性格言 v7`）、附录 D（`不得随 v7 冻结`）。前四处是 v7 轮条款集与附录的名字；附录 D 的那句是范围闸门标签，
   v9 的范围闸门由本节承担。改写它们要连带改 §0.3 ④–⑧、§0.6、§0.4 的引用，超出本轮范围。**未获授权、不得随冻结**。
3. **§11.7 / §11.8 的 `v7` 落点与 M11…M18**：v5→v6 与 v6→v7 两步的记录，右端固定为当时的文件；不改写。**未获授权、不得随冻结**。
4. **§11.8.0 的 V7-IDX 脚本硬编码 v7 路径**：v9 不重跑、不改写其输出块（其数值是 v7 实测）；v9 的等价索引是 §11.11.2。
   **未获授权、不得随冻结**。
5. **§11.10.6 的 v8 交付声明**（写入路径指向 v8）：v8 轮的事实记录，保留；v9 的交付声明在文末与 §11.11.6，v10 的在文末与 §11.12.6。**未获授权、不得随冻结**。
6. 本轮**无任何实现类提案**：不含 `check.py` / `selfcheck.py` / `rev12/legs/scripts/*` / 判据包的任何实现建议。

#### 11.11.6 改动面（逐行归属）与 v9 交付声明

**形状**：相对 v8 —— **38 行原地替换**（行号不变）+ **四个插入块（+8 行）** + **本节（+369 行）** ⇒
v9 行数 = 3,850 + 377 = **4227**。`diff -u` 形状：`^@@` 块数 **17**、`^-` 行（除 `---` 头）**38**、
`^+` 行（除 `+++` 头）**415**（= 38 替换 + 377 插入）。

```bash
diff -u "$V8" "$V9" > /private/tmp/r84-v9-build/v8-v9.diff
grep -c '^@@' /private/tmp/r84-v9-build/v8-v9.diff
grep '^-' /private/tmp/r84-v9-build/v8-v9.diff | grep -vc '^---'
grep '^+' /private/tmp/r84-v9-build/v8-v9.diff | grep -vc '^+++'
# 结构比对（除声明改动外逐字未变）：把 v9 的 8 行插入块（4 处 × 2）与本节删掉、并按 §11.11.6 的 38 行归属表还原后，应与 v8 逐行相同
```
读数：`17 / 38 / 415`；结构比对 `differing lines outside declared change set: []`（命令与原始输出见交付回执）。

**v8 → v9 行号偏移（按插入点累计；把「v8 行号」换算成 v9 行号用）**

| v8 行区间 | 插入点 | 累计偏移 |
|---|---|---:|
| L1–L344 | —（L344 是原地替换） | 0 |
| L345–L350 | L344 之后 +2 | +2 |
| L351–L2357 | L350 之后 +2 | +4 |
| L2358–L2945 | L2357 之后 +2 | +6 |
| L2946–L3818 | L2945 之后 +2 | +8 |
| L3819–L3850 | L3818 与 L3819 之间 +369（本节） | +377 |

**逐行归属（38 行）**

| # | v8 行 | 改了什么（摘要） | 归属 |
|---:|---|---|---|
| 1 | L1 | 标题 `**v8**` → `**v9**` | 版本落盘 |
| 2 | L4 | `DESIGN_VERSION` v8 → v9 | 版本落盘 |
| 3 | L5 | `SUPERSEDES` v7 → v8 | 版本落盘 |
| 4 | L6 | `BASELINE_VERIFICATION` verify7 → verify8（893 / 58,113 / `ff1f16c7…c4cc` / PASS / 0 / 6 / none / no） | 版本落盘 |
| 5 | L7 | `SUPERSEDED_DESIGN` v7 → v8（3,850 / 352,593 / `989013e1…fe41` / `72fbdaa3…`） | 版本落盘 |
| 6 | L20 | supersedes 列表加 v7、v8（身份行指向 §1.1） | ITEM-2 同类（前言身份链） |
| 7 | L31 | v6 的「本轮的被取代设计」→「v7 轮的基座」 | ITEM-2 同类 |
| 8 | L32 | 冲突权威 `以 v7 为准` / `六者` → `以 v9 为准` / `八者` | 版本落盘 |
| 9 | L33 | 「核验者可能只读 v7」→ v9；「见 v1…v6」→ `见 v1…v8` | 版本落盘 |
| 10 | L46 | §0.3 的 11 条加注「v7 轮口径 + 右端 = v7 文件 + v9 的身份见 §11.11.2」 | ITEM-5 |
| 11 | L51 | `348 / 233 / 192 / 338`（v8 实测）→ v9 实测；命令位置改 §11.11.3 | ITEM-5 连带（自指计数） |
| 12 | L52 | 追加「适用范围」：①–③ 头部三行与 ⑪ 自指随版本落盘改变；④–⑩ 历史层 | ITEM-5 |
| 13 | L344 | v6 行去掉「本文件的基座 / 被取代设计」括注 | ITEM-2 |
| 14 | L2047 | 被取代设计 v6 / §11.8.2 → v8 / §11.11.2 | ITEM-1 |
| 15 | L2048 | 冻结本体 `…-v7.md` → `…-v9.md` | ITEM-1 |
| 16 | L2049 | 内嵌哈希说明补 v8 复发（前半） | ITEM-1 |
| 17 | L2050 | 同上（后半，含「文件名 vX + 哈希 vY」） | ITEM-1 |
| 18 | L2051 | `design_v7_*` → `design_v9_*`；「不得再用」的旧名 → `design_v7_*` | ITEM-1 |
| 19 | L2302 | §9.5 第 11 条：与 v6 的 12 项 → 与 v8 的差异（§11.11 的 6 条 ITEM + 历史指引） | ITEM-3 |
| 20 | L2304 | §9.6 标题 `本版（v7）` → `本版（v9）` | ITEM-3 同类 |
| 21 | L2318 | §9.6 第 7 条追加 §11.10 / §11.11 的逐条复核 | ITEM-3 同类 |
| 22 | L2825 | C-9 注释 v7 / v6 / §11.8.2 → v9 / v8 / §11.11.2 | ITEM-1 |
| 23 | L2826 | C-9 命令路径 `…-v7.md` → `…-v9.md` | ITEM-1 |
| 24 | L2827 | 同上（`wc -lc`） | ITEM-1 |
| 25 | L2830 | 字段名 `design_v7_*` → `design_v9_*`（前两项） | ITEM-1 |
| 26 | L2831 | 字段名第三项 | ITEM-1 |
| 27 | L2832 | 「不得再用 `design_v5_*`」→ `design_v7_*`，理由改 verify8-ITEM-1 | ITEM-1 |
| 28 | L2893 | 附录 F-1 第 1 行：v7 → v9 + 期望值 | ITEM-4 |
| 29 | L2894 | 附录 F-1 第 2 行：supersedes 串与期望值 | ITEM-4 连带 |
| 30 | L3498 | §11.8.4 的 note 追加「v9 自身的改动面见 §11.11」 | 导航（本节接入） |
| 31 | L3507 | 「§11.10 之后是…」补 §11.11 | 导航（本节接入） |
| 32 | L3755 | §11.10.2 理由更正（①–③ 是头部三行） | ITEM-5 |
| 33 | L3756 | 同上，并声明 8 条身份判据对 v9 返回 0 | ITEM-5 |
| 34 | L3804 | §11.10.5 第 2 条：登记 v9 已修 §7.0 / C-9 / 交付路径 | ITEM-1 / ITEM-2（登记同步） |
| 35 | L3805 | 同上（后半） | ITEM-1 / ITEM-2 |
| 36 | L3824 | 交付路径 `…-v7.md` → `…-v9.md` | ITEM-2 同类（交付声明） |
| 37 | L3830 | 「被取代设计 v6」→ v8；「四份往次核验报告」→ 八份 | 版本落盘 |
| 38 | L3832 | 临时目录 `r84-v7-staging` → `r84-v9-build`；同句的「交付前删除」改为「工作树与证据目录写入 0」 | 版本落盘 |

**插入块（四处 + 本节）**

| 块 | 插入点（v8 行号 / 锚点） | 行数 | 内容 |
|---|---|---:|---|
| I-1 | L344（`设计 v6` 行）之后 | 2 | `设计 v7`、`设计 v8（基座 / 被取代设计）` |
| I-2 | L350（v6 核验报告行）之后 | 2 | `v7 核验报告`、`v8 核验报告`（含正文口径） |
| I-3 | L2357（§10.1 第 16 行）之后 | 2 | §10.1 第 17 行（v8）、第 18 行（v9） |
| I-4 | 附录 F-1 末行（`§11.9 覆盖的传递性`）之后 | 2 | §11.10 / §11.11 两条索引行 |
| I-5 | `## 本文件身份与交付声明` 之前 | 369 | 本节（§11.11） |

**v9 交付声明**

- 写入路径：`/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v9.md`（`.peri/plans/`，被 `.gitignore` 忽略）。
- 本轮回执给出本文件的 `sha256` / 行数 / 字节数；本文件**不内嵌自身哈希**（同 v7 / v8 的约定）。
- 声明：**未起栈 / 未测量 / 未构建**；**未改 `rev12/`、`rev12-run/`、`rev13-design/` 或任何既有证据的字节**；
  **未写 `__pycache__` / `*.pyc`**（所有 Python 均 `PYTHONDONTWRITEBYTECODE=1 python3 -B`）；**未做任何 git 写操作**；
  **未运行 `rev12/legs/scripts/plan.py`**、未跑 Gate 0、未跑 campaign；**未读 `/private/tmp/peri-r75/`**；
  **除本文件外未修改任何文件**。

### 11.12 v10 修复清单（verify9 的 4 条 ITEM；v9 → v10 的唯一改动面）

> **身份**：v10 = v9 的逐字副本 + 本节登记的 **4 条 ITEM**（全部落在「身份记录 / 表述 / 计数」层）+ **版本落盘连带** + 本节本身。
> 被取代设计 v9 与本次基线核验（verify9）的身份见首部 `SUPERSEDED_DESIGN` 与 `BASELINE_VERIFICATION` 两行。
> **首部五字段** = 标题行（L1）+ `DESIGN_VERSION` / `SUPERSEDES` / `BASELINE_VERIFICATION` / `SUPERSEDED_DESIGN`（L4–L7），
> 字段名与顺序与 v9 逐字相同，只更新取值。
> **不放宽**：4 项修复全部是「更正事实错误 / 精确化表述 / 修正自指说明 / 登记自报计数」；
> 阈值、样本量、统计口径、`legs_order`、判决标签、`NP-*` 注册条件、门控条件**零改动**（A13-17）；
> `criteria.json` 前 424,455 B 与第 2422–2461 行的 sha256 不变（A13-15）；零新增 `NP-*`（A13-1）。全部读数见 §11.12.2。
> **改动面（可复核）**：v10 相对 v9 只做**逐行替换**（替换不改变行数）+ **四个插入点（+4 行）** + **本节**（插在 `## 本文件身份与交付声明` 之前，+412 行）。
> 被替换的 v9 行共 **43** 行，逐行归属见 §11.12.6；`diff` 形状与结构证明同见 §11.12.2。其余正文逐字未变。
> **行号约定**：第一个插入点（v9 L346 之后）之前的 v9 行号在 v10 中同号；之后的 v9 行号按 §11.12.2 的偏移表换算。
> **历史层（必须按此读）**：§0.3 的 11 条自称判据是 **v7 轮口径**（v10 的逐条定义与四向量见 §11.12.3）；
> §11.7 / §11.8 / §11.9 / §11.10 / §11.11 的统计与落点是前轮记录，右端分别为 v6/v7/v8/v9 文件；v10 只对自身写 `v10`。

#### 11.12.1 v10 的身份判据（13 条整行精确检查）

> 统一前缀：`V10=/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v10.md`；`V9=/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v9.md`。
> 机检纪律同 §11.11.1：除显式 `grep -cE` 外一律 `grep -cFx` 整行精确，检查命令自身不构成命中，期望值即命中行数。
> **为什么需要 13 条**：§11.10.2 的 8 条以 v8 为右端、§11.11.2 的 12 条以 v9 为右端；版本落盘后它们对 v10 **不再全部返回 0**：8 条实测 **8/8 = 0**、12 条实测 **11/12 = 0**（第 12 条 `| 设计 v7 | … |` 返回 **1**——该 §1.1 表行与版本无关），
> 因此它们不能再用作 v10 的自指判据。下列 13 条以 v10 为右端，且只用 `design_v10_*` 作为期望字段名。

```bash
grep -cFx -- '# r84 rev13 判据修订包设计 **v10**' "$V10"   # 1
grep -cE '^DESIGN_VERSION: v[1][0]$' "$V10"   # 1（字符类，避免本检查行成为 F-1 第 1 行的额外命中）
grep -cFx -- 'SUPERSEDES: v9' "$V10"   # 1
grep -cFx -- 'BASELINE_VERIFICATION: verify9 PASS / BLOCKERS 0 / ITEMS 4 / RELAXATIONS_FOUND none / READY_TO_IMPLEMENT no — /private/tmp/r84-rev13-design-verify9/report.md，413 行 / 28,668 B / sha256 e188c853e11a5a9eaf29deefbc762da9e6010badfa93b9faffd4042bf8edc443' "$V10"   # 1
grep -cFx -- 'SUPERSEDED_DESIGN: rev13-criteria-amendments-design-v9.md / sha256 bbfc28d396c7e3bc603bbc89383e48e26b3034ef269d423f8e6634ef37781c8b / 4,227 行 / 387,415 B / commit 38e9924e86fc8319a21aa7c158a7502664137b45' "$V10"   # 1
grep -cFx -- '- 本文件所依据的设计（= 冻结本体）= rev13-criteria-amendments-design-v10.md；' "$V10"   # 1
grep -cFx -- '# 本文件 = v10（冻结本体）；被取代设计 v9 的身份见 §11.12.1' "$V10"   # 1
grep -cFx -- '- 冻结回执的字段名 = `design_v10_sha256` / `design_v10_lines` / `design_v10_bytes`（**不得**再用 `design_v9_*` / `design_v7_*`）。' "$V10"   # 1
grep -cFx -- '### 9.6 A13-16：本版（v10）的核验要求' "$V10"   # 1
grep -cFx -- '交付回执同时记录：写入路径 `/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v10.md`、' "$V10"   # 1
grep -cFx -- '| 设计 v9（**本文件的基座 / 被取代设计**） | `bbfc28d396c7e3bc603bbc89383e48e26b3034ef269d423f8e6634ef37781c8b` | 4,227 / 387,415 |' "$V10"   # 1
grep -cFx -- '| v9 核验报告（`/private/tmp/r84-rev13-design-verify9/report.md`，**工作树外**） | `e188c853e11a5a9eaf29deefbc762da9e6010badfa93b9faffd4042bf8edc443` | 413 / 28,668（`VERDICT: PASS / BLOCKERS: 0 / ITEMS: 4`）|' "$V10"   # 1
grep -cFx -- '| v7 核验报告（`/private/tmp/r84-rev13-design-verify7/report.md`，**工作树外**） | `0337f3e99f87e1c4f87bba4d7df0535474bda7f9161b22880d92aff19bbd4fd0` | 650 / 43,791（`VERDICT: FAIL / BLOCKERS: 1 / ITEMS: 9`）|' "$V10"   # 1
```

**自指字段的唯一性**：v10 的期望字段名只有 `design_v10_sha256` / `design_v10_lines` / `design_v10_bytes`。
`design_v9_*` 与 `design_v7_*` 在 v10 中只作历史/负向说明（§0.3 ⑪ 的历史条目、§7.0 的「不得再用」、C-9 的更正说明、§11.11 的 v9 文件检查行、§11.12.3/§11.12.6 的归属表），
不得被当作 v10 的期望串。**不引入 `design_v8_`**：v8 从未被用作自指字段；v8 的自指误用是 `design_v7_*`（v8 的 §7.0 指向 v7 文件与 v7 字段，见 §11.10.1 的 ITEM-1）。

#### 11.12.2 形状、结构证明与全表机检读数（本文件上现算）

**形状**：相对 v9 —— **43 行原地替换**（行号不变）+ **四个插入点（+4 行）** + **本节（+412 行）** ⇒
v10 行数 = 4,227 + 4 + 412 = **4643**（`wc -l`；`split('\n')` 长度为 4644）。`diff -u` 形状：
`^@@` 块数 **17**、`^-` 行（除 `---` 头）**43**、`^+` 行（除 `+++` 头）**459**（= 43 替换 + 416 插入）。

```bash
cd /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design
diff -u rev13-criteria-amendments-design-v9.md /Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v10.md > /private/tmp/r84-v10-build/v9-v10.diff
grep -c '^@@' /private/tmp/r84-v10-build/v9-v10.diff
grep '^-' /private/tmp/r84-v10-build/v9-v10.diff | grep -vc '^---'
grep '^+' /private/tmp/r84-v10-build/v9-v10.diff | grep -vc '^+++'
```
读数：`17 / 43 / 459`。

**结构证明（独立于 `diff` 的 hunk 分组；两套算法交叉验证）**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'
V9='/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v9.md'
V10='/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v10.md'
L9=open(V9,encoding='utf-8').read().split('\n')
L10=open(V10,encoding='utf-8').read().split('\n')
def one(pred):
    h=[i for i,l in enumerate(L10) if pred(l)]
    assert len(h)==1,(len(h),h[:3])
    return h[0]
ins=[one(lambda l: l.startswith('| 设计 v9（**本文件的基座 / 被取代设计**）')),
     one(lambda l: l.startswith('| v9 核验报告（`/private/tmp/r84-rev13-design-verify9/report.md`')),
     one(lambda l: l.startswith('| 19 | **v10 新增：')),
     one(lambda l: l.startswith('| §11.12 v9 → v10 清单 |'))]
b=one(lambda l: l.startswith('### 11.12 v10 修复' + '清单'))
e=one(lambda l: l.startswith('## 本文件身份与交付声明'))
sec=list(range(b,e))
drop=set(ins)|set(sec)
red=[l for i,l in enumerate(L10) if i not in drop]
mis=[i+1 for i,(a,c) in enumerate(zip(L9,red)) if a!=c]
print('lens',len(L9),len(L10),'reduced',len(red),'inserted',len(ins)+len(sec))
print('mismatch',len(mis),mis)
import difflib
ops=[o for o in difflib.SequenceMatcher(None,L9,red,autojunk=False).get_opcodes() if o[0]!='equal']
print('reduced opcodes',ops)
ops2=[o for o in difflib.SequenceMatcher(None,L9,L10,autojunk=False).get_opcodes() if o[0]!='equal']
print('full opcodes',ops2)
PY
```
读数：`lens 4228 4644 reduced 4228 inserted 416`；`mismatch 43 [1, 4, 5, 6, 7, 14, 18, 20, 32, 33, 46, 51, 52, 346, 353, 2051, 2052, 2054, 2055, 2306, 2308, 2322, 2831, 2832, 2833, 2836, 2837, 2838, 2839, 2899, 2900, 3763, 3764, 3850, 3888, 3928, 3929, 4097, 4098, 4105, 4201, 4207, 4209]`；
`reduced opcodes` 恰为若干 `replace`（合计 43 行），无 `insert`/`delete`；`full opcodes` 的 `insert` 块为 **4 块**、长度集合 `{1,1,1,412}`（合计 415 行）；另有 1 个 1→2 的 `replace` 块（v9 L346 → v10 L346–L347），其第 2 行即 I-1，故「声明插入点」合计 **416** 行（= 4 个声明插入行 + 本节 412 行 = 净增 4,643 − 4,227）。

**行号偏移表（v9 → v10；按插入点累计）**

| v9 行区间 | 插入点 | 累计偏移 |
|---|---|---:|
| L1–L346 | —（L346 是原地替换） | 0 |
| L347–L354 | L346 之后 +1 | +1 |
| L355–L2363 | L354 之后 +1 | +2 |
| L2364–L2953 | L2363 之后 +1 | +3 |
| L2954–L4195 | L2953 之后 +1 | +4 |
| L4196–L4227 | L4195 与 L4196 之间 +412（本节） | +412 |

**C-1 身份与尺寸（只读；sha256 / 字节数由交付回执给出，不内嵌）**

```bash
V10=/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v10.md
wc -l -c "$V10"
shasum -a 256 "$V10"
grep -c $'\r' "$V10"
head -c 3 "$V10" | xxd
tail -c 8 "$V10" | xxd
```
读数：`4643 行`；字节数与 sha256 由交付回执给出（本文件不内嵌自身哈希）；`CR=0`、无 BOM、末字节为单 LF。

**C-2 附录 F-1 全表（56 行；判定口径 = 子串命中行数）**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import sys
L=open(sys.argv[1],encoding='utf-8').read().split('\n')
s=[i for i,l in enumerate(L) if l.startswith('| 定位 | 唯一子串')][0]
e=[i for i,l in enumerate(L) if i>s and l.startswith('> **计数口径')][0]
rows=[]
for l in L[s+2:e]:
    if not l.startswith('|'): continue
    p=[x.strip() for x in l.strip().strip('|').split('|')]
    rows.append((p[0],p[1][1:-1],int(p[2])))
bad=[(a,x,sum(1 for l in L if a in l)) for _,a,x in rows if sum(1 for l in L if a in l)!=x]
print('F-1 rows',len(rows),'bad',bad)
" "$V10"
```
读数：`F-1 rows 56 bad []`；第 1 行 `DESIGN_VERSION: v10` = `3`（L4、F-1 行与本读数行三处），第 2 行 supersedes = `2`（L20 与 F-1 行两处），新增的 §11.12 行 = `2`（标题与 F-1 行两处）。

**C-3 §0.3 的 11 条在 v7 / v8 / v9 / v10 上的真假向量**

| # | 判据（§0.3 原文，v7 轮口径） | 复算方法（对任意 `$F`；精确口径） | v7 | v8 | v9 | v10 |
|---|---|---|---:|---:|---:|---:|
| ① | 头部 `DESIGN_VERSION: v7` | `sed -n '4p'` 逐字等于 `DESIGN_VERSION: v7` | 1 | 0 | 0 | 0 |
| ② | `SUPERSEDES: v6` | `sed -n '5p'` 逐字等于 `SUPERSEDES: v6` | 1 | 0 | 0 | 0 |
| ③ | 标题行含 `**v7**` | `sed -n '1p'` 含子串 `**v7**` | 1 | 0 | 0 | 0 |
| ④ | §0.3 标题含 `v7 自证` | 取 §0.3 标题行，检查含 `v7 自证`（不是全文子串计数） | 1 | 1 | 1 | 1 |
| ⑤ | §2 标题 `判据条款 v7` | 取 §2 标题行，检查含 `判据条款 v7` 且含 `（规范性正文）` | 1 | 1 | 1 | 1 |
| ⑥ | §6.1 标题 `v7 改动/不动的文件` | 取 §6.1 标题行，检查含 `v7 改动/不动的文件` | 1 | 1 | 1 | 1 |
| ⑦ | 附录 A 标题 `规范性格言 v7` | 取附录 A 标题行，检查含 `规范性格言 v7` | 1 | 1 | 1 | 1 |
| ⑧ | 附录 D 标题 `不得随 v7 冻结` | 取附录 D 标题行，检查含 `不得随 v7 冻结` | 1 | 1 | 1 | 1 |
| ⑨ | §0.4 的 A13-16 行含 `v7 由全新 verifier 核验` | 存在以 `| **A13-16** |` 开头且含该子串的行 | 1 | 1 | 1 | 1 |
| ⑩ | §9.6 标题 `本版（v7）` | 存在一行逐字等于 `### 9.6 A13-16：本版（v7）` + `的核验要求` | 1 | 1 | 0 | 0 |
| ⑪ | §7.0 冻结本体行指 `…-v7.md` 且 C-9 字段 `design_v7_*` | 两条整行精确同时存在（§7.0 的 v7 冻结本体行 + C-9 的 `design_v7_sha256` / `design_v7_lines` / `design_v7_bytes` 字段行） | 1 | 1 | 0 | 0 |

**向量**（本轮回执的外部脚本在四份文件上实测；脚本不入正文，避免脚本字面量污染 F-1 / V7-IDX 的自指计数）：
v7=`11111111111`、v8=`00011111111`、v9=`00011111100`、v10=`00011111100`。
**④–⑨ 是 6 个不随版本落盘改变的锚**（5 处标题 + §0.4 的 A13-16 行）；**①–③、⑩、⑪ 是 5 个版本锚**：
v7 全为真；v8 的 ①–③ 为假、⑩/⑪ 仍为真；v9/v10 的 ①–③、⑩、⑪ 全为假。上表的 ④–⑪ 用「行首/整行」口径，
因此 §11.12.3 的说明行与 §11.11 的历史表行不会改变向量。

**C-4 V7-IDX 39 个锚点（对 v7：39/39；对 v10：按实测）**

```bash
for P in /Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v7.md /Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v10.md; do PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import ast,re,sys
P=sys.argv[1]; L=open(P,encoding='utf-8').read().split('\n')
b=L.index('<!-- V7-IDX:BEGIN -->'); e=L.index('<!-- V7-IDX:END -->')
blk='\n'.join(L[b:e+1]); A=ast.literal_eval('{'+re.search(r'ANCHORS=\{(.*?)\n\}',blk,re.S).group(1)+'\n}')
hb=L.index('<!-- V7-HUNKS:BEGIN -->'); he=L.index('<!-- V7-HUNKS:END -->')
bad=[]
for k,a in A.items():
    ex=a.startswith('='); t=a.lstrip('=')
    h=[i+1 for i,l in enumerate(L) if (l==t if ex else t in l) and not (b<=i<=e or hb<=i<=he)]
    if len(h)!=1: bad.append((k,len(h),h))
print('anchor count:',len(A)); print('non-1-hit:',bad)
" "$P"
done
```
读数：v7 `anchor count: 39 / non-1-hit: []`；v10 `anchor count: 39 / non-1-hit: [['s70ident', 0, []], ['hdr', 0, []], ['s96t', 0, []], ['m18', 0, []]]`。

**C-5 34 行聚合（右侧固定为 v6 / v7 文件；本节插入不改变该块）**

```bash
python3 -B -c "ls=open('$V10',encoding='utf-8').read().split('\n');b=ls.index('<!-- V7-HUNKS:BEGIN -->');e=ls.index('<!-- V7-HUNKS:END -->');rows=[r for r in ls[b+1:e] if r.startswith('|')];ok={'V7-%d'%i for i in range(1,13)}|{'M%d'%i for i in range(11,19)};bad=[];tot=0
for r in rows:
    c=r.strip().strip('|').split('|');tot+=int(c[2].strip())
    for t in c[-1].split('+'):
        t=t.strip()
        if t not in ok: bad.append((c[0].strip(),t))
print('rows',len(rows),'bad',bad,'sum',tot)"
```
读数：`rows 34 bad [] sum 524`；四条判据 34/34：表 34 行、`diff(v6,v7)` hunks 34、归一化 hunks 34、ID 集合 34 项全部合法；新增行 524（归一化）/ 560（未归一化）。

**C-6 §10.1 第 18 / 19 行（整行精确）**

```bash
grep -cFx -- '| 18 | **v9 新增：verify8 的 6 条 ITEM 的闭合** | §11.11（§11.11.1 的 6 项 + §11.11.6 改动面） | §11.11.3 的机检：附录 F-1 全行、§0.3 的 11 条逐条读数、§10.1 的版本行、`design_v9_*` 与自指串的零残留检查 + diff 形状（替换行数 / 插入块） |' "$V10"   # 1
grep -cFx -- '| 19 | **v10 新增：verify9 的 4 条 ITEM 的闭合** | §11.12（§11.12.3 的 4 项 + §11.12.2 结构证明） | §11.12.3 的逐条 ITEM 机检（读数与结构证明见 §11.12.2）：附录 F-1 全行、§0.3 的 11 条逐条读数、V7-IDX 39 锚点、§10.1 的版本行、`design_v10_*` 与自指串、A13-15 三项不变式 + diff 形状（替换行数 / 插入块） |' "$V10"   # 1
```
读数：第 18 行 **1**、第 19 行 **1**（各 1，符合冻结前置要求）。

**C-7 `NP-*` 集合（v9 / v10 双向差集）**

```bash
for v in 9 10; do grep -oE 'NP-[A-Z][A-Z0-9_-]*' "/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v${v}.md" | sort -u | tr '\n' ' '; echo; done
```
读数：v9 `NP-BYTE NP-EFFICACY NP-FRAME NP-INSTRUMENT NP-NOT-RUN NP-PLATFORM NP-REPORTING NP-TAIL NP-VOID`；v10 `NP-BYTE NP-EFFICACY NP-FRAME NP-INSTRUMENT NP-NOT-RUN NP-PLATFORM NP-REPORTING NP-TAIL NP-VOID`；双向差集 `set() / set()`（零新增/零删除）。

**C-8 A13-15 三项不变式（对 `rev12/` 现算）**

```bash
cd /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
wc -l -c rev12/criteria.json; shasum -a 256 rev12/criteria.json
head -c 424455 rev12/criteria.json | shasum -a 256
sed -n '2422,2461p' rev12/criteria.json | wc -l; sed -n '2422,2461p' rev12/criteria.json | wc -c; sed -n '2422,2461p' rev12/criteria.json | shasum -a 256
```
读数：全文 `7,357 / 432,839 / f0fa8cf8…`；前缀 424,455 B = `cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e`；第 2422–2461 行 40 行 / 1246 B / `9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff`；`NP_IDS` 8 个，零新增。

**C-9 自指计数与出现位置（区分历史/负向说明与期望串）**

```bash
V10=/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v10.md
for f in design_v7_ design_v9_ design_v10_ design_v8_; do printf '%s ' "$f"; grep -o "$f" "$V10" | wc -l; grep -c "$f" "$V10"; done
python3 -B -c "import re,sys;ls=open(sys.argv[1],encoding='utf-8').read().split('\n');wb=re.compile(r'(?<![0-9A-Za-z_])v[56](?![0-9A-Za-z_])');print(sum(1 for l in ls if 'v5' in l or 'v6' in l), sum(1 for l in ls if 'v5' in l), sum(1 for l in ls if 'v6' in l), sum(1 for l in ls if wb.search(l)))" "$V10"
```
读数：`design_v7_` 41 处 / 36 行；`design_v9_` 35 处 / 27 行；`design_v10_` 30 处 / 21 行；`design_v8_` 10 处（全部是负向说明与本节检查命令，不是字段名）。
v5/v6 行计数：`377 / 242 / 220 / 367`。分类：`design_v10_*` 是唯一期望串；`design_v7_*` / `design_v9_*` 的出现全部是历史条目、负向说明、历史节（§11.11）对 v9 文件的检查行或归属表，不作为 v10 的期望串。

#### 11.12.3 逐条 ITEM 修复点（ITEM-7…ITEM-10）

**(1) verify9-ITEM-7（最高优先级）§1.1 的 v7 核验报告行把 `VERDICT` 写成 PASS，实际报告是 FAIL**

- v9 行号：**L353**（§1.1 身份表）与 **L3888**（§11.11.1 (2) 的机检期望串）→ v10 行号：**L354**、**L3892**。其中 L3888 的检查目标同时从 `$V9` 改为 v10 路径（v9 文件保留历史 PASS 行；若仍对 `$V9` 运行，FAIL 期望串会返回 0），并同步更新 §11.11.1 的统一前缀（只读 v8/v9 → v8/v9/v10）。
- 原文：``…（`VERDICT: PASS` / `BLOCKERS: 1` / `ITEMS: 9`）``；修后：``…（`VERDICT: FAIL` / `BLOCKERS: 1` / `ITEMS: 9`）``。
- 九份报告首部五字段实测（逐份读取；`DESIGN_VERDICT` 与 `VERDICT` 的字段名差异按原文保留）：

| 报告 | 文件（行 / 字节 / sha256） | 首部五字段 |
|---|---|---|
| verify1 | `/private/tmp/r84-rev13-design-verify/report.md`（614 / 53,235 / `ed094c61…d257`） | `DESIGN_VERDICT: FAIL` / `BLOCKERS: 5` / `ITEMS: 18` / `RELAXATIONS_FOUND: 2` / `READY_TO_IMPLEMENT: no` |
| verify2 | `/private/tmp/r84-rev13-design-verify2/report.md`（701 / 53,546 / `b7d942f7…d2a60`） | `DESIGN_VERDICT: FAIL` / `BLOCKERS: 3` / `ITEMS: 9` / `RELAXATIONS_FOUND: 1` / `READY_TO_IMPLEMENT: no` |
| verify3 | `/private/tmp/r84-rev13-design-verify3/report.md`（566 / 42,459 / `6b11df1c…f8088`） | `DESIGN_VERDICT: FAIL` / `BLOCKERS: 2` / `ITEMS: 12` / `RELAXATIONS_FOUND: none` / `READY_TO_IMPLEMENT: no` |
| verify4 | `/private/tmp/r84-rev13-design-verify4/report.md`（703 / 48,596 / `2b3c5c07…11183`） | `DESIGN_VERDICT: FAIL` / `BLOCKERS: 3` / `ITEMS: 8` / `RELAXATIONS_FOUND: 1` / `READY_TO_IMPLEMENT: no` |
| verify5 | `/private/tmp/r84-rev13-design-verify5/report.md`（1,048 / 60,139 / `4276ad11…fe2d`） | `VERDICT: PASS` / `BLOCKERS: 0` / `ITEMS: 9` / `RELAXATIONS_FOUND: none` / `READY_TO_IMPLEMENT: no` |
| verify6 | `/private/tmp/r84-rev13-design-verify6/report.md`（1,069 / 65,867 / `fc4edb75…47c22e`） | `VERDICT: PASS` / `BLOCKERS: 0` / `ITEMS: 12` / `RELAXATIONS_FOUND: none` / `READY_TO_IMPLEMENT: no` |
| verify7 | `/private/tmp/r84-rev13-design-verify7/report.md`（650 / 43,791 / `0337f3e9…4fd0`） | `VERDICT: FAIL` / `BLOCKERS: 1` / `ITEMS: 9` / `RELAXATIONS_FOUND: none` / `READY_TO_IMPLEMENT: no` |
| verify8 | `/private/tmp/r84-rev13-design-verify8/report.md`（893 / 58,113 / `ff1f16c7…c4cc`） | `VERDICT: PASS` / `BLOCKERS: 0` / `ITEMS: 6` / `RELAXATIONS_FOUND: none` / `READY_TO_IMPLEMENT: no` |
| verify9 | `/private/tmp/r84-rev13-design-verify9/report.md`（413 / 28,668 / `e188c853…c443`） | `VERDICT: PASS` / `BLOCKERS: 0` / `ITEMS: 4` / `RELAXATIONS_FOUND: none` / `READY_TO_IMPLEMENT: no` |

- 一致性：v8 首部的 `BASELINE_VERIFICATION: verify7 FAIL / BLOCKERS 1 / ITEMS 9`、v9 §11.10 的「1 BLOCKER + 9 ITEM」与本处一致；
  v10 不再存在把 verify7 写成 `PASS` 的断言（v9 L353 / L3888；v10 L354 / L3892 两处都已改为 `FAIL`）。
- 机检与期望：
```bash
grep -cFx -- '| v7 核验报告（`/private/tmp/r84-rev13-design-verify7/report.md`，**工作树外**） | `0337f3e99f87e1c4f87bba4d7df0535474bda7f9161b22880d92aff19bbd4fd0` | 650 / 43,791（`VERDICT: FAIL / BLOCKERS: 1 / ITEMS: 9`）|' "$V10"   # 1
grep -cE 'VERDICT: PASS / BLOCKERS: [1]' "$V10"   # 0（字符类避免检查行自匹配；v10 不含该断言）
grep -cFx -- 'BASELINE_VERIFICATION: verify9 PASS / BLOCKERS 0 / ITEMS 4 / RELAXATIONS_FOUND none / READY_TO_IMPLEMENT no — /private/tmp/r84-rev13-design-verify9/report.md，413 行 / 28,668 B / sha256 e188c853e11a5a9eaf29deefbc762da9e6010badfa93b9faffd4042bf8edc443' "$V10"   # 1
```
> 子串口径说明：`VERDICT: FAIL / BLOCKERS: 1 / ITEMS: 9` 在 v10 中出现在 L354 身份行、§11.11.1 的历史期望串、§11.12.1 与 §11.12.3 的两条检查命令、以及本说明行（共 5 行）；整行精确口径只命中 L354（1 行）。
> 这正是「检查命令自身不构成整行命中」的机检纪律；不得把子串计数写成 2 当作身份行数。

**(2) verify9-ITEM-8 §0.3 的适用范围与 C-3 读数不一致**

- v9 行号：**L52**、**L3764**、**L3928–L3929** → v10 行号：**L52**、**L3768**、**L3932–L3933**。
- 原文：把 ⑩ 也列入「历史层」，并称 ①–③/⑪ 只在 v7 文件上为真。
- 实测：⑩ 在 v9 = 0（§9.6 标题已改为 v9），v9 读数为 `00011111100`；④–⑧ 实际只有 5 处标题；⑪ 在 v8 上仍为 1（v8 的 §7.0 与 C-9 仍指 v7）。
- 修后表述（三处一致）：**①–③ 是头部三行；④–⑧ 是 5 处标题；⑨ 是 §0.4 的 A13-16 行；⑩ 是 §9.6 标题；⑪ 是 §7.0 与 C-9 的自指。**
  ④–⑨ 在 v7/v8/v9/v10 上均为真；①–③ 在 v7 为真、v8/v9/v10 为假；⑩/⑪ 在 v7/v8 为真、v9/v10 为假。
  四向量：v7=`11111111111`、v8=`00011111111`、v9=`00011111100`、v10=`00011111100`（逐条定义与复算方法见 §11.12.2 的 C-3 表）。
- 机检与期望：
```bash
grep -cFx -- '  核验报告引用；把它们一并改成 `v7` 会制造与事实不符的断言（verify6-ITEM-12 指出的正是这种「条件自我实现」）。**适用范围（v10 更正；verify9-ITEM-8 的闭合；逐条定义与四向量见 §11.12.3）**：①–③ 是头部三行（`DESIGN_VERSION` / `SUPERSEDES` / 标题）；④–⑧ 是 5 处标题（§0.3 / §2 / §6.1 / 附录 A / 附录 D 的标题，均含 `v7`）；⑨ 是 §0.4 的 A13-16 行；⑩ 是 §9.6 标题（v7/v8 为 `本版（v7）`，v9 起改为 v9/v10，故 v9/v10 为假）；⑪ 是 §7.0 与附录 C-9 的自指（v7/v8 指向 v7 文件与 `design_v7_*`，v9/v10 已更正，故 v9/v10 为假）。④–⑨ 在 v7/v8/v9/v10 上均为真；历史层读数为 v7=`11111111111`、v8=`00011111111`、v9=`00011111100`、v10 见 §11.12.2。v10 的身份判据见 §11.12.1，不依赖本节。' "$V10"   # 1
grep -cE '④–⑩（6 处标[题]' "$V10"   # 1（仅 §11.11.1 (5) 的第一条历史检查串，对 v9 文件；v10 新表述不含该区间）
```
> 三处（L52 / §11.10.2 / §11.11.1(5)）的旧表述互不相同，分别用上表的三个行号与 §11.12.6 的归属表核对；不再使用该区间表述。

**(3) verify9-ITEM-9 C-9 的「文件名 v9 + 哈希 v8」应为「文件名 v9 + 哈希 v7」**

- v9 行号：**L2838–L2839** → v10 行号：**L2841–L2842**。
- 原文：``那会产出「文件名 v9 + 哈希 v8」的自相矛盾冻结记录``。
- 实测：旧字段 `design_v7_*` 填入的是 **v7** 的 sha（`03b59130…9541`）；「哈希 v8」对应 `design_v8_*`，而 v7/v8/v9 全文 `design_v8_` 均为 0。
- 修后：v10 的期望字段是 `design_v10_*`；`design_v9_*` / `design_v7_*` 只作历史/负向说明；若沿用会产出「文件名 v10 + 哈希 v9/v7」。
  **不引入 `design_v8_`**：v8 从未被用作自指字段；v8 的自指误用是 `design_v7_*`。
- 机检与期望：
```bash
grep -cFx -- '- 冻结回执的字段名 = `design_v10_sha256` / `design_v10_lines` / `design_v10_bytes`（**不得**再用 `design_v9_*` / `design_v7_*`）。' "$V10"   # 1
V12=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v12.md
grep -cE '文件名 v1[0] [+] 哈希 v8' "$V12"   # 0（v12 整文件无该字面短语；负向：v11 得 3、v10 得 1 = 旧检查行自匹配）
grep -cF 'design_v8_' "$V10"   # 9 行 / 10 处（含本检查行自身 1 行 / 1 处；L4473 一行含 2 处）
```
> `design_v7_*` 的实际填值是 v7 的 sha（`03b59130…9541`），`design_v9_*` 的实际填值是 v9 的 sha（`bbfc28d3…81c8b`）；两者都不是 v8 的 sha。

**(4) verify9-ITEM-10 自报计数 `design_v7_*` 16 处，实测 15 处 / 14 行**

- v9 自报：`design_v7_*` 现存 **16 处**；verify9 实测 **15 处 / 14 行**（L50、L2054、L2055、L2838、L3859、L3862、L3864、L3867、L3872、L3967、L4023、L4155×2、L4162、L4164）。
- v9 设计文本本身没有写「16 处」这句话；这是交付自报与实测的计数不符，按「任何一处与声明不符」登记为 ITEM。
- v10 实测：`design_v7_` **41 处 / 36 行**；`design_v9_` **35 处 / 27 行**；`design_v10_` **30 处 / 21 行**（出现行号与分类见 §11.12.2 的 C-9）。
- 结论：v10 **不再重复「16 处」这一自报数字**；本节给出的是本文件上的实测值。`design_v10_*` 是唯一期望串；`design_v7_*` / `design_v9_*` 的出现全部是历史/负向说明、§11.11 对 v9 文件的检查行或归属表，不作为 v10 的期望串。

#### 11.12.4 版本落盘连带清单（每处一句话）

1. **首部标题**（L1）：`**v9**` → `**v10**`。
2. **`DESIGN_VERSION`**（L4）：`v9` → `v10`。
3. **`SUPERSEDES`**（L5）：`v8` → `v9`。
4. **`BASELINE_VERIFICATION`**（L6）：verify8 → verify9（`PASS / 0 / 4 / none / no`，413 / 28,668 / `e188c853…c443`）。
5. **`SUPERSEDED_DESIGN`**（L7）：v8 → v9（4,227 / 387,415 / `bbfc28d3…81c8b` / `38e9924e…`）。
6. **前言对象清单**（L14）：加 v7/v8/v9；报告份数「六份」→「九份」。
7. **前言报告身份指向**（L18）：补 v7/v8/v9 三份核验报告的身份见 §1.1。
8. **supersedes 列表**（L20）：加 v9，身份行指向 v7/v8/v9。
9. **冲突权威**（L32）：`以 v9 为准` / `八者` → `以 v10 为准` / `九者`。
10. **正文旧版本引用**（L33）：`见 v1…v8` → `见 v1…v9`；`只读 v9` → `只读 v10`。
11. **§0.3 的 11 条指针**（L46）：v10 身份判据指向 §11.12.1；逐条定义指向 §11.12.3。
12. **§0.3 的自指计数**（L51）：v9 文件实测值保留；v10 读数指向 §11.12.2。
13. **§1.1 的 v8 行**（L346）：去掉「本文件的基座 / 被取代设计」括注。
14. **§1.1 新增 v9 设计行**（L346 之后 +1）：标为「本文件的基座 / 被取代设计」。
15. **§1.1 新增 v9 核验报告行**（L354 之后 +1）：413 / 28,668 / `e188c853…c443`。
16. **§1.1 的 v7 报告标签**（L353）：`VERDICT: PASS` → `FAIL`（ITEM-7）。
17. **§7.0 被取代设计**（L2051）：v8 / §11.11.2 → v9 / §11.12.1。
18. **§7.0 冻结本体**（L2052）：`…-v9.md` → `…-v10.md`。
19. **§7.0 历史说明**（L2054）：补「v10 沿用该约定」。
20. **§7.0 字段名**（L2055）：`design_v9_*` → `design_v10_*`；旧名改 `design_v9_*` / `design_v7_*`。
21. **§9.5 第 11 条**（L2306）：与 v8 的 6 条 ITEM → 与 v9 的 4 条 ITEM（§11.12）。
22. **§9.6 标题**（L2308）：`本版（v9）` → `本版（v10）`。
23. **§9.6 第 7 条**（L2322）：追加 §11.12 的 4 条 ITEM 复核。
24. **C-9 注释/路径**（L2831–L2833）：v9 / v8 / §11.11.2 → v10 / v9 / §11.12.1。
25. **C-9 字段名**（L2836–L2837）：`design_v9_*` → `design_v10_*`。
26. **C-9 的 ITEM-9 说明**（L2838–L2839）：改为「文件名 v10 + 哈希 v9/v7」；补不引入 `design_v8_` 的理由。
27. **附录 F-1 第 1/2 行**（L2899–L2900）：v10 / 新 supersedes 串 + 实测期望。
28. **§10.1 新增第 19 行**（L2363 之后 +1）：v10 的 4 条 ITEM + §11.12.2 结构证明。
29. **附录 F-1 新增 §11.12 行**（L2953 之后 +1）：F-1 的 §11.12 行（期望 2）。
30. **§11.10.2 的理由**（L3763–L3764）：旧的 6 处标题区间 → ④–⑧（5 处）+ ⑨ + ⑩ + ⑪ 的逐条读法（ITEM-8）。
31. **§11.11.1 (2) 的期望串**（L3888）：v7 报告 `PASS` → `FAIL`（ITEM-7）。
32. **§11.11.1 (5) 的说明**（L3928–L3929）：同步 ④–⑧（5 处）+ ⑨ + ⑩ + ⑪ 与 v9 读数（ITEM-8）。
33. **§11.11.5 第 1 / 5 条**（L4097–L4098、L4105）：说明 v10 只改前言对象清单与报告份数；补 v10 交付声明位置。
34. **文末交付路径**（L4201）：v9 → v10。
35. **文末交付声明**（L4207）：被取代设计 v8 → v9；「八份」→「九份」。
36. **临时目录**（L4209）：`r84-v9-build` → `r84-v10-build`。
37. **本节 §11.12**（L4195 与 L4196 之间 +412）：4 条 ITEM 的修复点、形状/结构证明、身份判据、范围外登记、逐行归属。

#### 11.12.5 范围外登记（**未获授权、不得随冻结**）

1. **§0.3 ④–⑧ 的 5 处标题仍含 `v7`**（§0.3 / §2 / §6.1 / 附录 A / 附录 D）：这是 v7 轮条款集与附录的名字；改名要连带改 §0.6、§0.4 的引用，超出 4 条 ITEM 的范围。**未获授权、不得随冻结**。
2. **§11.7 / §11.8 / §11.9 / §11.10 / §11.11 的历史统计与落点**：右端分别固定为 v6/v7/v8/v9 文件，不改写（本版只改 ITEM-8 要求的三处表述）。**未获授权、不得随冻结**。
3. **§11.8.0 的 V7-IDX 脚本硬编码 v7 路径**：v10 不重跑、不改写其输出块；v10 的等价索引是 §11.12.1，锚点读数见 §11.12.2。**未获授权、不得随冻结**。
4. **§11.11.6 的 v9 交付声明**（写入路径指向 v9）：v9 轮的事实记录，保留；v10 的交付声明在文末与本节。**未获授权、不得随冻结**。
5. **§10.1 第 18 行的「零残留检查」措辞**：该行是 v9 的历史行，v10 不改写；第 19 行已用「`design_v10_*` 与自指串」的精确措辞。**未获授权、不得随冻结**。
6. 本轮**无任何实现类提案**：不含 `check.py` / `selfcheck.py` / `rev12/legs/scripts/*` / 判据包的任何实现建议。

#### 11.12.6 改动面（逐行归属）与 v10 交付声明

**形状**：相对 v9 —— **43 行原地替换**（行号不变）+ **四个插入点（+4 行）** + **本节（+412 行）** ⇒
v10 行数 = 4,227 + 4 + 412 = **4643**。`diff -u` 形状：`^@@` **17**、`^-` **43**、`^+` **459**。

**逐行归属（43 行）**

| # | v9 行 | v10 行 | 改了什么（摘要） | 归属 |
|---:|---:|---:|---|---|
| 1 | L1 | L1 | 标题 `**v9**` → `**v10**` | 版本落盘 |
| 2 | L4 | L4 | `DESIGN_VERSION` v9 → v10 | 版本落盘 |
| 3 | L5 | L5 | `SUPERSEDES` v8 → v9 | 版本落盘 |
| 4 | L6 | L6 | `BASELINE_VERIFICATION` verify8 → verify9（413 / 28,668 / `e188c853…c443` / PASS / 0 / 4 / none / no） | 版本落盘 |
| 5 | L7 | L7 | `SUPERSEDED_DESIGN` v8 → v9（4,227 / 387,415 / `bbfc28d3…81c8b` / `38e9924e…`） | 版本落盘 |
| 6 | L14 | L14 | 前言对象清单加 v7/v8/v9；报告份数「六份」→「九份」 | 版本落盘（前言身份链） |
| 7 | L18 | L18 | 补 v7/v8/v9 三份核验报告的身份指向 §1.1 | 版本落盘（前言身份链） |
| 8 | L20 | L20 | supersedes 列表加 v9；身份行指向 v7/v8/v9 | 版本落盘 |
| 9 | L32 | L32 | 冲突权威「以 v9 为准」/「八者」→「以 v10 为准」/「九者」 | 版本落盘 |
| 10 | L33 | L33 | 「见 v1…v8」→「见 v1…v9」；「只读 v9」→「只读 v10」 | 版本落盘 |
| 11 | L46 | L46 | §0.3 的 11 条：v10 身份判据指向 §11.12.1；逐条定义指向 §11.12.3 | 版本落盘 |
| 12 | L51 | L51 | v5/v6 行计数改标为 v9 文件实测，v10 读数指向 §11.12.2 | 版本落盘（自指计数） |
| 13 | L52 | L52 | §0.3 适用范围改为 ④–⑧（5 处标题）+ ⑨ + ⑩ + ⑪ 的逐条读法 | ITEM-8 |
| 14 | L346 | L346 | §1.1 的 v8 行去掉「本文件的基座 / 被取代设计」括注 | 版本落盘（§1.1） |
| 15 | L353 | L354 | §1.1 的 v7 核验报告行 `VERDICT: PASS` → `FAIL` | ITEM-7 |
| 16 | L2051 | L2053 | §7.0 被取代设计 v8 / §11.11.2 → v9 / §11.12.1 | 版本落盘（§7.0） |
| 17 | L2052 | L2054 | §7.0 冻结本体 `…-v9.md` → `…-v10.md` | 版本落盘（§7.0） |
| 18 | L2054 | L2056 | §7.0 历史说明补「v10 沿用该约定」 | 版本落盘（§7.0） |
| 19 | L2055 | L2057 | §7.0 字段名 `design_v9_*` → `design_v10_*`；旧名改 `design_v9_*` / `design_v7_*` | 版本落盘（§7.0） |
| 20 | L2306 | L2308 | §9.5 第 11 条：与 v8 的 6 条 ITEM → 与 v9 的 4 条 ITEM（§11.12） | 版本落盘（§9.5） |
| 21 | L2308 | L2310 | §9.6 标题 `本版（v9）` → `本版（v10）` | 版本落盘（§9.6） |
| 22 | L2322 | L2324 | §9.6 第 7 条追加 §11.12 的 4 条 ITEM 复核 | 版本落盘（§9.6） |
| 23 | L2831 | L2834 | C-9 注释 v9 / v8 / §11.11.2 → v10 / v9 / §11.12.1 | 版本落盘（C-9） |
| 24 | L2832 | L2835 | C-9 `shasum` 路径 v9 → v10 | 版本落盘（C-9） |
| 25 | L2833 | L2836 | C-9 `wc -lc` 路径 v9 → v10 | 版本落盘（C-9） |
| 26 | L2836 | L2839 | C-9 字段名 `design_v9_*` → `design_v10_*`（前两项） | 版本落盘（C-9） |
| 27 | L2837 | L2840 | C-9 字段名第三项 → `design_v10_bytes` | 版本落盘（C-9） |
| 28 | L2838 | L2841 | C-9「不得再用」字段改为 `design_v9_*` / `design_v7_*`；说明「文件名 v10 + 哈希 v9/v7」 | ITEM-9 |
| 29 | L2839 | L2842 | C-9 补「不引入 `design_v8_`」的理由（v8 从未用作自指字段） | ITEM-9 |
| 30 | L2899 | L2902 | 附录 F-1 第 1 行：v9 → v10 + 期望值 | 版本落盘（F-1） |
| 31 | L2900 | L2903 | 附录 F-1 第 2 行：supersedes 串与期望值 | 版本落盘（F-1） |
| 32 | L3763 | L3767 | §11.10.2 理由的更正标签改为 v10 / verify9-ITEM-8 | ITEM-8 |
| 33 | L3764 | L3768 | §11.10.2 的旧区间（6 处标题）改为 ④–⑧（5 处）+ ⑨ + ⑩ + ⑪ 的逐条读法 | ITEM-8 |
| 34 | L3850 | L3854 | §11.11.1 的统一前缀：由「只读 v8/v9」改为「v8/v9/v10」，说明 v7 报告行检查对 v10 运行 | ITEM-7 |
| 35 | L3888 | L3892 | §11.11.1 (2) 的 v7 报告期望串 `VERDICT: PASS` → `FAIL` | ITEM-7 |
| 36 | L3928 | L3932 | §11.11.1 (5) 的 v9 修复说明改为 ④–⑧（5 处）+ ⑨ + ⑩ + ⑪ | ITEM-8 |
| 37 | L3929 | L3933 | §11.11.1 (5) 同步 v9 读数 00011111100 | ITEM-8 |
| 38 | L4097 | L4101 | §11.11.5 第 1 条：说明 v10 只改前言对象清单与报告份数 | 版本落盘（范围登记同步） |
| 39 | L4098 | L4102 | §11.11.5 第 1 条：其余历史层保留不变 | 版本落盘（范围登记同步） |
| 40 | L4105 | L4109 | §11.11.5 第 5 条：补 v10 交付声明位置 §11.12.6 | 版本落盘（范围登记同步） |
| 41 | L4201 | L4617 | 文末交付路径 v9 → v10 | 版本落盘（交付声明） |
| 42 | L4207 | L4623 | 交付声明：被取代设计 v8 → v9；「八份」→「九份」 | 版本落盘（交付声明） |
| 43 | L4209 | L4625 | 临时目录 `r84-v9-build` → `r84-v10-build` | 版本落盘（交付声明） |

**插入块（四处 + 本节）**

| 块 | 插入点（v9 行号 / 锚点） | 行数 | 内容 |
|---|---|---:|---|
| I-1 | L346（`设计 v8` 行）之后 | 1 | `设计 v9（**本文件的基座 / 被取代设计**）` |
| I-2 | L354（`v8 核验报告` 行）之后 | 1 | `v9 核验报告`（413 / 28,668 / `e188c853…c443`） |
| I-3 | L2363（§10.1 第 18 行）之后 | 1 | §10.1 第 19 行（v10） |
| I-4 | L2953（F-1 的 `§11.11` 行）之后 | 1 | F-1 的 `§11.12` 行 |
| I-5 | L4195 与 L4196 之间（`## 本文件身份与交付声明` 之前） | 412 | 本节（§11.12） |

**v10 交付声明**

- 写入路径：`/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v10.md`（`.peri/plans/`，被 `.gitignore` 忽略）。
- 本轮回执给出本文件的 `sha256` / 行数 / 字节数；本文件**不内嵌自身哈希**（同 v7 / v8 / v9 的约定）。
- 声明：**未起栈 / 未测量 / 未构建**；**未改 `rev12/`、`rev12-run/`、`rev13-design/` 或任何既有证据的字节**；
  **未写 `__pycache__` / `*.pyc`**（所有 Python 均 `PYTHONDONTWRITEBYTECODE=1 python3 -B`）；**未做任何 git 写操作**；
  **未运行 `rev12/legs/scripts/plan.py`**、未跑 Gate 0、未跑 campaign；**未读 `/private/tmp/peri-r75/`**；
  **除本文件外未修改任何文件**。临时脚本只写 `/private/tmp/r84-v10-build/`。

### 11.13 v11 修复清单（verify10 的 7 条 ITEM；v10 → v11 的唯一改动面）

> **身份**：v11 = v10 的逐字副本 + 本节登记的 **7 条 ITEM**（全部落在「设计自证读数 / 机检命令 / 历史叙述 / 标注」层）+ **版本落盘连带** + **1 处同类修正**（§11.12 之外的 C-10 占位符代码块，ITEM-2 的「不可执行代码块」同类；登记见 §11.13.4 第 29 行）+ 本节本身。
> 被取代设计 v10 与本次基线核验（verify10）的身份见首部 `SUPERSEDED_DESIGN` 与 `BASELINE_VERIFICATION` 两行。
> **首部五字段** = 标题行（L1）+ `DESIGN_VERSION` / `SUPERSEDES` / `BASELINE_VERIFICATION` / `SUPERSEDED_DESIGN`（L4–L7），
> 字段名与顺序与 v10 逐字相同，只更新取值。
> **不放宽**：7 项修复全部是「更正自证读数 / 修正机检命令 / 更正事实概括 / 恢复历史叙述 / 补逐条标注」；
> 阈值、样本量、统计口径、`legs_order`、判决标签、`NP-*` 注册条件、门控条件**零改动**（A13-17）；
> `criteria.json` 前 424,455 B 与第 2422–2461 行的 sha256 不变（A13-15）；零新增 `NP-*`（A13-1）。全部读数见 §11.13.2。
> **改动面（可复核）**：v11 相对 v10 只做**逐行替换**（替换不改变行数）+ **四个插入点（+4 行）** + **本节**（插在 `## 本文件身份与交付声明` 之前，+469 行）。
> 被替换的 v10 行共 **51** 行，逐行归属见 §11.13.4；`diff` 形状与结构证明同见 §11.13.2。其余正文逐字未变。
> **行号约定**：第一个插入点（v10 L347 之后）之前的 v10 行号在 v11 中同号；之后的 v10 行号按 §11.13.2 的偏移表换算。
> **历史层（必须按此读）**：§0.3 的 11 条自称判据是 **v7 轮口径**（v11 的逐条定义与四向量见 §11.13.6）；
> §11.7 / §11.8 / §11.9 / §11.10 / §11.11 / §11.12 的统计与落点是前轮记录，右端分别为 v6/v7/v8/v9/v10 文件；v11 只对自身写 `v11`。
> **三种 insert 口径（ITEM-1 的教训；v10→v11 各自给数，不得互相替代）**：
> ① 纯 difflib `insert` 块行数 = **472**；② 设计定义的 `inserted` = **473**（4 个单行插入点 + 本节 469 行 = 净增 473）；③ `insert` 块长度集合 = **{1,1,1,469}**。

#### 11.13.1 v11 的身份判据（13 条整行精确检查）

> 统一前缀（**v12 修订；verify11-ITEM-1 的闭合**）：本节所有命令**从仓库根执行**；`V11=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v11.md`；`V10=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v10.md`。这些路径都在已跟踪的 `rev13-design/` 下（干净检出可解析）；完整变量表见 §11.14.1。
> 机检纪律同 §11.12.1：除显式 `grep -cE` 外一律 `grep -cFx` 整行精确，检查命令自身不构成命中，期望值即命中行数。
> **为什么需要 13 条**：§11.10.2 的 8 条以 v8 为右端、§11.11.2 的 12 条以 v9 为右端、§11.12.1 的 13 条以 v10 为右端；
> 版本落盘后 §11.12.1 的 13 条对 v11 只有 **2 条仍为 1**（§1.1 的两条核验报告身份行），其余 **11 条返回 0**，不能再用作 v11 的自指判据。
> 下列 13 条以 v11 为右端，且只用 `design_v11_*` 作为期望字段名。

```bash
grep -cFx -- '# r84 rev13 判据修订包设计 **v11**' "$V11"   # 1
grep -cE '^DESIGN_VERSION: v[1][1]$' "$V11"   # 1（字符类，避免本检查行成为 F-1 第 1 行的额外命中）
grep -cFx -- 'SUPERSEDES: v10' "$V11"   # 1
grep -cFx -- 'BASELINE_VERIFICATION: verify10 PASS / BLOCKERS 0 / ITEMS 7 / RELAXATIONS_FOUND none / READY_TO_IMPLEMENT no — /private/tmp/r84-rev13-design-verify10/report.md，402 行 / 28,486 B / sha256 20b8cc9d72e1bd8fa129cecebac1e81974169fb4e6ac0fdb731a0fbd50dfd20d' "$V11"   # 1
grep -cFx -- 'SUPERSEDED_DESIGN: rev13-criteria-amendments-design-v10.md / sha256 0b0a2bf8f8098d79c6b1ae5596e7fbe4c585fbde0e92c7a4d13a459d50a7eb59 / 4,643 行 / 426,014 B / commit bfdbf03b53f297a6306955e286a5a2bb04067234' "$V11"   # 1
grep -cFx -- '- 本文件所依据的设计（= 冻结本体）= rev13-criteria-amendments-design-v11.md；' "$V11"   # 1
grep -cFx -- '# 本文件 = v11（冻结本体）；被取代设计 v10 的身份见 §11.13.1' "$V11"   # 1
grep -cFx -- '- 冻结回执的字段名 = `design_v11_sha256` / `design_v11_lines` / `design_v11_bytes`（**不得**再用 `design_v10_*` / `design_v9_*`）。' "$V11"   # 1
grep -cFx -- '### 9.6 A13-16：本版（v11）的核验要求' "$V11"   # 1
grep -cFx -- '交付回执同时记录：写入路径 `/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v11.md`、' "$V11"   # 1
grep -cFx -- '| 设计 v10（**本文件的基座 / 被取代设计**） | `0b0a2bf8f8098d79c6b1ae5596e7fbe4c585fbde0e92c7a4d13a459d50a7eb59` | 4,643 / 426,014 |' "$V11"   # 1
grep -cFx -- '| v10 核验报告（`/private/tmp/r84-rev13-design-verify10/report.md`，**工作树外**） | `20b8cc9d72e1bd8fa129cecebac1e81974169fb4e6ac0fdb731a0fbd50dfd20d` | 402 / 28,486（`VERDICT: PASS / BLOCKERS: 0 / ITEMS: 7`）|' "$V11"   # 1
grep -cFx -- '| 设计 v9 | `bbfc28d396c7e3bc603bbc89383e48e26b3034ef269d423f8e6634ef37781c8b` | 4,227 / 387,415 |' "$V11"   # 1（括注已移到 v10 行）
```

**自指字段的唯一性**：v11 的期望字段名只有 `design_v11_sha256` / `design_v11_lines` / `design_v11_bytes`。
`design_v10_*` / `design_v9_*` / `design_v7_*` 在 v11 中只作历史/负向说明（§0.3 ⑪ 的历史条目、§7.0 的「不得再用」、C-9 的更正说明、§11.11 / §11.12 的检查行与归属表），
不得被当作 v11 的期望串。**不引入 `design_v8_`**：v8 从未被用作自指字段。

**实测读数**（13 条逐条执行）：1 1 1 1 1 1 1 1 1 1 1 1 1（13/13）。

#### 11.13.2 形状、结构证明与全表机检读数（本文件上现算）

**形状**：相对 v10 —— **51 行原地替换**（行号不变）+ **四个插入点（+4 行）** + **本节（+469 行）** ⇒
v11 行数 = 4,643 + 4 + 469 = **5116**（`wc -l`；`split('\n')` 长度为 5117）。`diff -u` 形状：
`^@@` 块数 **20**、`^-` 行（除 `---` 头）**51**、`^+` 行（除 `+++` 头）**524**（= 51 替换 + 473 插入）。

```bash
cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design
diff -u rev13-criteria-amendments-design-v10.md rev13-criteria-amendments-design-v11.md | grep -c '^@@'
diff -u rev13-criteria-amendments-design-v10.md rev13-criteria-amendments-design-v11.md | grep '^-' | grep -vc '^---'
diff -u rev13-criteria-amendments-design-v10.md rev13-criteria-amendments-design-v11.md | grep '^+' | grep -vc '^+++'
git diff --no-index --numstat rev13-criteria-amendments-design-v10.md rev13-criteria-amendments-design-v11.md || true
```
读数：`20 / 51 / 524`。

**结构证明（独立于 `diff` 的 hunk 分组；两套算法交叉验证）**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'
V10='docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v10.md'
V11='docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v11.md'
L10=open(V10,encoding='utf-8').read().split('\n')
L11=open(V11,encoding='utf-8').read().split('\n')
def one(pred):
    h=[i for i,l in enumerate(L11) if pred(l)]
    assert len(h)==1,(len(h),h[:3])
    return h[0]
ins=[one(lambda l: l.startswith('| 设计 v10（**本文件的基座 / 被取代设计**）')),
     one(lambda l: l.startswith('| v10 核验报告（`/private/tmp/r84-rev13-design-verify10/report.md`')),
     one(lambda l: l.startswith('| 20 | **v11 新增：')),
     one(lambda l: l.startswith('| §11.13 v10 → v11 清单 |'))]
b=one(lambda l: l.startswith('### 11.13 v11 修复' + '清单'))
e=one(lambda l: l.startswith('## 本文件身份与交付声明'))
sec=list(range(b,e))
drop=set(ins)|set(sec)
red=[l for i,l in enumerate(L11) if i not in drop]
mis=[i+1 for i,(a,c) in enumerate(zip(L10,red)) if a!=c]
print('lens',len(L10),len(L11),'reduced',len(red),'inserted',len(ins)+len(sec))
print('mismatch',len(mis),mis)
import difflib
ops=[o for o in difflib.SequenceMatcher(None,L10,red,autojunk=False).get_opcodes() if o[0]!='equal']
print('reduced opcodes',ops)
ops2=[o for o in difflib.SequenceMatcher(None,L10,L11,autojunk=False).get_opcodes() if o[0]!='equal']
print('full opcodes',ops2)
PY
```
读数：`lens 4644 5117 reduced 4644 inserted 473`；`mismatch 51 [1, 4, 5, 6, 7, 14, 18, 20, 32, 33, 46, 51, 52, 347, 2053, 2054, 2056, 2057, 2308, 2310, 2324, 2834, 2835, 2836, 2839, 2840, 2841, 2842, 2847, 2902, 2903, 3931, 3932, 3933, 3934, 4219, 4220, 4289, 4358, 4370, 4371, 4479, 4480, 4533, 4534, 4535, 4536, 4537, 4617, 4623, 4625]`；
`reduced opcodes` 恰为若干 `replace`（合计 51 行），无 `insert`/`delete`；`full opcodes` 的 `insert` 块为 **4 块**、长度集合 `{1,1,1,469}`（合计 472 行）；另有 1 个 1→2 的 `replace` 块（v10 L347 → v11 L347–L348），其第 2 行即 I-1，故「声明插入点」合计 473 行（= 4 个声明插入行 + 本节 469 行 = 净增 473）。

**行号偏移表（v10 → v11；按插入点累计）**

| v10 行区间 | 插入点 | 累计偏移 |
|---|---|---:|
| L1–L347 | —（L347 是原地替换） | 0 |
| L348–L356 | L347 之后 +1 | +1 |
| L357–L2366 | L356 之后 +1 | +2 |
| L2367–L2957 | L2366 之后 +1 | +3 |
| L2958–L4611 | L2957 之后 +1 | +4 |
| L4612–L4643 | L4611 与 L4612 之间 +469（本节） | +469 |

**C-1 身份与尺寸（只读；sha256 / 字节数由交付回执给出，不内嵌）**

```bash
V11=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v11.md
wc -l -c "$V11"
shasum -a 256 "$V11"
grep -c $'\r' "$V11"
head -c 3 "$V11" | xxd
tail -c 8 "$V11" | xxd
```
读数：`5116 行`；字节数与 sha256 由交付回执给出（本文件不内嵌自身哈希）；`CR=0`、无 BOM、末字节为单 LF。

**C-2 附录 F-1 全表（57 行；判定口径 = 子串命中行数）**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import sys
L=open(sys.argv[1],encoding='utf-8').read().split('\n')
s=[i for i,l in enumerate(L) if l.startswith('| 定位 | 唯一子串')][0]
e=[i for i,l in enumerate(L) if i>s and l.startswith('> **计数口径')][0]
rows=[]
for l in L[s+2:e]:
    if not l.startswith('|'): continue
    p=[x.strip() for x in l.strip().strip('|').split('|')]
    rows.append((p[0],p[1][1:-1],int(p[2])))
bad=[(a,x,sum(1 for l in L if a in l)) for _,a,x in rows if sum(1 for l in L if a in l)!=x]
print('F-1 rows',len(rows),'bad',bad)
" "$V11"
```
读数：`F-1 rows 57 bad []`；第 1 行 `DESIGN_VERSION: v11` = `3`（L4、F-1 行与本读数行三处），第 2 行 supersedes = `2`（L20 与 F-1 行两处），新增的 §11.13 行 = `2`（标题与 F-1 行两处）。

**C-3 §0.3 的 11 条在 v7 / v8 / v9 / v10 / v11 上的真假向量**

| # | 判据（§0.3 原文，v7 轮口径） | 复算方法（对任意 `$F`；精确口径） | v7 | v8 | v9 | v10 | v11 |
|---|---|---|---:|---:|---:|---:|---:|
| ① | 头部 `DESIGN_VERSION: v7` | `sed -n '4p'` 逐字等于 `DESIGN_VERSION: v7` | 1 | 0 | 0 | 0 | 0 |
| ② | `SUPERSEDES: v6` | `sed -n '5p'` 逐字等于 `SUPERSEDES: v6` | 1 | 0 | 0 | 0 | 0 |
| ③ | 标题行含 `**v7**` | `sed -n '1p'` 含子串 `**v7**` | 1 | 0 | 0 | 0 | 0 |
| ④ | §0.3 标题含 `v7 自证` | 取 §0.3 标题行，检查含 `v7 自证`（不是全文子串计数） | 1 | 1 | 1 | 1 | 1 |
| ⑤ | §2 标题 `判据条款 v7` | 取 §2 标题行，检查含 `判据条款 v7` 且含 `（规范性正文）` | 1 | 1 | 1 | 1 | 1 |
| ⑥ | §6.1 标题 `v7 改动/不动的文件` | 取 §6.1 标题行，检查含 `v7 改动/不动的文件` | 1 | 1 | 1 | 1 | 1 |
| ⑦ | 附录 A 标题 `规范性格言 v7` | 取附录 A 标题行，检查含 `规范性格言 v7` | 1 | 1 | 1 | 1 | 1 |
| ⑧ | 附录 D 标题 `不得随 v7 冻结` | 取附录 D 标题行，检查含 `不得随 v7 冻结` | 1 | 1 | 1 | 1 | 1 |
| ⑨ | §0.4 的 A13-16 行含 `v7 由全新 verifier 核验` | 存在以 `| **A13-16** |` 开头且含该子串的行 | 1 | 1 | 1 | 1 | 1 |
| ⑩ | §9.6 标题 `本版（v7）` | 存在一行逐字等于 `### 9.6 A13-16：本版（v7）` + `的核验要求` | 1 | 1 | 0 | 0 | 0 |
| ⑪ | §7.0 冻结本体行指 `…-v7.md` 且 C-9 字段 `design_v7_*` | 两条整行精确同时存在（§7.0 的 v7 冻结本体行 + C-9 的 `design_v7_sha256` / `design_v7_lines` / `design_v7_bytes` 字段行） | 1 | 1 | 0 | 0 | 0 |

**向量**（本轮回执的外部脚本在五份文件上实测；脚本不入正文，避免脚本字面量污染 F-1 / V7-IDX 的自指计数）：
v7=`11111111111`、v8=`00011111111`、v9=`00011111100`、v10=`00011111100`、v11=`00011111100`。

**C-4 V7-IDX 39 个锚点（对 v7：39/39；对 v11：按实测）**

```bash
for P in docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v7.md docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v11.md; do PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import ast,re,sys
P=sys.argv[1]; L=open(P,encoding='utf-8').read().split('\n')
b=L.index('<!-- V7-IDX:BEGIN -->'); e=L.index('<!-- V7-IDX:END -->')
blk='\n'.join(L[b:e+1]); A=ast.literal_eval('{'+re.search(r'ANCHORS=\{(.*?)\n\}',blk,re.S).group(1)+'\n}')
hb=L.index('<!-- V7-HUNKS:BEGIN -->'); he=L.index('<!-- V7-HUNKS:END -->')
bad=[]
for k,a in A.items():
    ex=a.startswith('='); t=a.lstrip('=')
    h=[i+1 for i,l in enumerate(L) if (l==t if ex else t in l) and not (b<=i<=e or hb<=i<=he)]
    if len(h)!=1: bad.append((k,len(h),h))
print('anchor count:',len(A)); print('non-1-hit:',bad)
" "$P"; done
```
读数：v7 `anchor count: 39 / non-1-hit: []`；v11 `anchor count: 39 / non-1-hit: [('s70ident', 0, []), ('hdr', 0, []), ('s96t', 0, []), ('m18', 0, [])]`。

**C-5 34 行聚合（右侧固定为 v6 / v7 文件；本节插入不改变该块）**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
ls=open('docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v11.md',encoding='utf-8').read().split('\n');b=ls.index('<!-- V7-HUNKS:BEGIN -->');e=ls.index('<!-- V7-HUNKS:END -->')
rows=[r for r in ls[b+1:e] if r.startswith('|')];ok={'V7-%d'%i for i in range(1,13)}|{'M%d'%i for i in range(11,19)};bad=[];tot=0
for r in rows:
    c=r.strip().strip('|').split('|');tot+=int(c[2].strip())
    for t in c[-1].split('+'):
        t=t.strip()
        if t not in ok: bad.append((c[0].strip(),t))
print('rows',len(rows),'bad',bad,'sum',tot)"
```
读数：`rows 34 bad [] sum 524`；新增行 524（归一化）/ 560（未归一化），右端固定为 v6 / v7 文件，v11 的插入不改变该块。

**C-6 §10.1 第 18 / 19 / 20 行（整行精确）**

```bash
grep -cFx -- '| 18 | **v9 新增：verify8 的 6 条 ITEM 的闭合** | §11.11（§11.11.1 的 6 项 + §11.11.6 改动面） | §11.11.3 的机检：附录 F-1 全行、§0.3 的 11 条逐条读数、§10.1 的版本行、`design_v9_*` 与自指串的零残留检查 + diff 形状（替换行数 / 插入块） |' "$V11"   # 1
grep -cFx -- '| 19 | **v10 新增：verify9 的 4 条 ITEM 的闭合** | §11.12（§11.12.3 的 4 项 + §11.12.2 结构证明） | §11.12.3 的逐条 ITEM 机检（读数与结构证明见 §11.12.2）：附录 F-1 全行、§0.3 的 11 条逐条读数、V7-IDX 39 锚点、§10.1 的版本行、`design_v10_*` 与自指串、A13-15 三项不变式 + diff 形状（替换行数 / 插入块） |' "$V11"   # 1
grep -cFx -- '| 20 | **v11 新增：verify10 的 7 条 ITEM 的闭合** | §11.13（§11.13.3 的 7 项 + §11.13.2 结构证明） | §11.13.3 的逐条 ITEM 机检（读数与结构证明见 §11.13.2）：附录 F-1 全行、§0.3 的 11 条逐条读数、V7-IDX 39 锚点、§10.1 的版本行、`design_v11_*` 与自指串、A13-15 三项不变式 + diff 形状（替换行数 / 插入块 / 三种 insert 口径） |' "$V11"   # 1
```
读数：第 18 行 **1**、第 19 行 **1**、第 20 行 **1**（各 1，符合冻结前置要求）。

**C-7 `NP-*` 集合（v10 / v11 双向差集）**

```bash
for v in 10 11; do grep -oE 'NP-[A-Z][A-Z0-9_-]*' "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v${v}.md" | sort -u | tr '\n' ' '; echo; done
```
读数：v10 与 v11 的集合逐项相同（9 个），双向差集 `set() / set()`（零新增/零删除）。

**C-8 A13-15 三项不变式（对 `rev12/` 现算）**

```bash
cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
wc -l -c rev12/criteria.json; shasum -a 256 rev12/criteria.json
head -c 424455 rev12/criteria.json | shasum -a 256
sed -n '2422,2461p' rev12/criteria.json | wc -l; sed -n '2422,2461p' rev12/criteria.json | wc -c; sed -n '2422,2461p' rev12/criteria.json | shasum -a 256
```
读数：全文 `7357 / 432839 / f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff`；前缀 424,455 B = `cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e`；第 2422–2461 行 40 行 / 1246 B / `9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff`；`NP_IDS` 8 个，零新增。

**C-9 自指计数与出现位置（区分历史/负向说明与期望串）**

```bash
V11=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v11.md
for f in design_v7_ design_v8_ design_v9_ design_v10_ design_v11_; do printf '%s ' "$f"; grep -o "$f" "$V11" | wc -l; grep -c "$f" "$V11"; done
python3 -B -c "import re,sys;ls=open(sys.argv[1],encoding='utf-8').read().split('\n');wb=re.compile(r'(?<![0-9A-Za-z_])v[56](?![0-9A-Za-z_])');print(sum(1 for l in ls if 'v5' in l or 'v6' in l), sum(1 for l in ls if 'v5' in l), sum(1 for l in ls if 'v6' in l), sum(1 for l in ls if wb.search(l)))" "$V11"
```
读数：`design_v7_` 48 处 / 40 行；`design_v8_` 21 处 / 19 行；`design_v9_` 47 处 / 37 行；`design_v10_` 37 处 / 30 行；`design_v11_` 23 处 / 16 行。
分类：`design_v11_*` 是唯一期望串；`design_v10_*` / `design_v9_*` / `design_v7_*` 的出现全部是历史条目、负向说明、历史节（§11.11 / §11.12）对旧文件的检查行或归属表，不作为 v11 的期望串。
v5/v6 行计数：385 245 228 375。

#### 11.13.3 逐条 ITEM 修复点（ITEM-1…ITEM-7）与闭合表

> 下表每行 = `ITEM-N | v11 落点（行号 + 章节）| 修复动作一句话 | 复算命令 | 实际输出`。命令均以 §11.13.1 的 `V11` 为前提，可逐条照抄；完整上下文与逐字片段见下面 (1)…(7)。

| ITEM | v11 落点 | 修复动作 | 复算命令 | 实际输出 |
|---|---|---|---|---|
| ITEM-1 | L4293（§11.12.2） | `full opcodes` 的 insert 块长度集合由 `{1,1,1,1,412}` 更正为 `{1,1,1,412}`（4 块 / 415 行），并注明 1→2 replace 与「声明插入点 416」 | `python3 -B -c "import sys;l=open(sys.argv[1],encoding='utf-8').read().split('\n')[4293-1];print(l.count('{1,1,1,412}'),l.count('{1,1,1,'+'1,412}'))" "$V11"` | 1 0 |
| ITEM-2 | L4362–L4375（§11.12.2 的 C-4） | 把含悬空引号的 C-4 代码块改成 `for P in …; do … done`，可执行且保留 v7/v10 两侧读数 | `sed -n '4362,4375p' "$V11" > /private/tmp/r84-v11-build/c4-block.sh; bash -n /private/tmp/r84-v11-build/c4-block.sh; echo rc=$?` | rc=0 |
| ITEM-3 | L4483（§11.12.3(3)） | `文件名 v1[0] + 哈希 v8` 的检查由 `grep -cF`（期望 0，自匹配返回 1）改为 `grep -cE` 字符类写法（期望 0） | `python3 -B -c "import sys;l=open(sys.argv[1],encoding='utf-8').read().split('\n')[4483-1];print(l.count('文件名 v1[0]'),l.count('文件名 v10'))" "$V11"` | 1 0 |
| ITEM-4 | L4484（§11.12.3(3)） | `design_v8_` 的期望值由 10 改为「9 行 / 10 处」，并注明自匹配行与一行两处 | `grep -cF 'design_v8_' "$V10"` | 9 |
| ITEM-5 | L4223–L4224（§11.12.1 前言） | 「对 v10 全部返回 0」改为「8 条 8/8 = 0、12 条 11/12 = 0（第 12 条返回 1，表行与版本无关）」 | `grep -cE '12 条实测 \*\*11/12 = [0]\*\*' "$V11"` | 1 |
| ITEM-6 | L3935–L3938（§11.11.1(5)） | 把被 v10 文本覆盖的「v9 修复」段拆成「v9 修复（原样）」+「v10 更正」，与同节对 `$V9` 的四条机检一致 | `grep -cE '^- v9 修复（原样，右端 = v9 文[件]）' "$V11"` | 1 |
| ITEM-7 | L4537–L4541（§11.12.5） | 给 §11.12.5 的 items 1–5 逐条补「**未获授权、不得随冻结**」（节内 `未获授权` 由 1 处变 6 处） | `python3 -B -c "L=open('$V11',encoding='utf-8').read().split('\n');i=L.index('#### 11.12.5 范围外登记（**未获授权、不得随冻结**）');j=L.index('#### 11.12.6 改动面（逐行归属）与 v10 交付声明');print(sum('未获授权' in x for x in L[i:j]))"` | 6 |

**(1) verify10-ITEM-1 §11.12.2 把 `full opcodes` 的 insert 块长度集合写成 `{1,1,1,1,412}`**

- v10 落点：**L4289** → v11 落点：**L4293**。
- 原文：``…`full opcodes` 的 `insert` 块长度集合为 `{1,1,1,1,412}`。``
- 实测（v9→v10，用 §11.12.2 自己的脚本）：`full opcodes` 的 `insert` 块为 **4 块**，长度 `{1,1,1,412}`（合计 415 行）；多出的一个 `1` 来自 v9 L346 的 **1→2 `replace` 块**（v9 L346 → v10 L346–L347），不是 insert 块。
- 三种定义（口径必须分开读）：① 纯 difflib insert 块行数 = **415**；② 设计定义的 `inserted` = **416**（4 个声明插入行 + 本节 412 行 = 净增 4,643 − 4,227）；③ insert 块长度集合 = **`{1,1,1,412}`**。verify10 已裁决：415 与 416 是两种定义，设计自身方法可同时复现 `inserted 416` 与 `mismatch 43`，唯一错的是块集合写成 `{1,1,1,1,412}`。
- 修后（v11 该行）：`full opcodes` 的 `insert` 块为 4 块、长度集合 `{1,1,1,412}`（合计 415 行）；另有 1 个 1→2 的 `replace` 块（v9 L346 → v10 L346–L347），其第 2 行即 I-1，故「声明插入点」合计 416 行（= 4 个声明插入行 + 本节 412 行 = 净增 4,643 − 4,227）。
- 机检与期望：
```bash
V11=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v11.md
sed -n '4293p' "$V11" | grep -cF '{1,1,1,1,412}'   # 0（修后行不含旧串）
sed -n '4293p' "$V11" | grep -cF '{1,1,1,412}'      # 1（修后行含 4 块集合）
sed -n '4293p' "$V11" | grep -cF '（合计 415 行）'    # 1（修后行标注 4 块 = 415 行）
```
> 说明：三条都用 `sed -n '<行>p' | grep` 把**被测文本限定为修后那一行**，因此检查命令自身永远不进入被测输入（ITEM-3 的自匹配教训）。旧串 `{1,1,1,1,412}` 只在 §11.13 的「原文」引述里出现，不在修后行里。

**(2) verify10-ITEM-2 §11.12.2 的 C-4 命令块有未闭合引号，`bash -n` 失败**

- v10 落点：**L4358–L4371**（代码围栏 L4357 / L4372）→ v11 落点：**L4362–L4375**。
- 问题：末两行 `" …v7.md` / `" …v10.md`，第二行以 `"` 开头且无闭合；`bash -n` 报 `unexpected EOF`（rc=2）。
- 修后：首行改为 `for P in …v7.md …v10.md; do PYTHONDONTWRITEBYTECODE=1 python3 -B -c "`，末两行改为 `" "$P"` + `done`；脚本体 11 行逐字不变（仍只读 `sys.argv[1]`），行数与改前相同（14 行换 14 行，仅 3 行改动）。
- 读数：`bash -n` rc=**0**；执行输出 v7 `anchor count: 39 / non-1-hit: []`、v11 见 C-4 的 [('s70ident', 0, []), ('hdr', 0, []), ('s96t', 0, []), ('m18', 0, [])]。
- 机检与期望：
```bash
V11=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v11.md
bash -n <(sed -n '4362,4375p' "$V11"); echo "rc=$?"
sed -n '4362,4375p' "$V11" | wc -l   # 14（C-4 块行数；替代原落盘文件的等价检查）
grep -cF 'rev13-design-v10.md; do PYTHONDONTWRITEBYTECODE=1 python3 -B -c "' "$V11"   # 1
```

**(3) verify10-ITEM-3 §11.12.3(3) 的 `文件名 v1[0] + 哈希 v8` 期望 0、实跑 1**

- v10 落点：**L4479** → v11 落点：**L4483**。
- 原因：`grep -cF` 是子串计数，检查行自身含该子串，必然返回 1；违反本节「一律 `grep -cFx` 整行精确」的纪律。
- 修后（**v12 更正，verify11-BLOCKER-1**）：目标改为 `$V11` **整文件**、用 `grep -cE '文件名 v1[0] [+] 哈希 v8'`（对 v11 的整文件返回 **3**：§11.13 自身有 3 处字面短语；对 v12 返回 0，见 §11.14.3(1)）；对 `$V10` 跑同一正则得 1——旧检查行自匹配与本节自指文本这两种成因都能被同一命令检出。
- 机检与期望（对 v10 与 v11 各跑一次）：
```bash
V11=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v11.md
V10=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v10.md
grep -cE '文件名 v1[0] [+] 哈希 v8' "$V11"   # 3（v11 整文件：§11.13 自身 3 处字面短语；verify11 的实测）
grep -cE '文件名 v1[0] [+] 哈希 v8' "$V10"   # 1（v10 的旧检查行自匹配——ITEM-3 的原始成因）
grep -cE '文件名 v10 [+] 哈希 v8' "$V11"       # 3（字面串的独立确认：L4852 / L4888 / L5022）
```

**(4) verify10-ITEM-4 §11.12.3(3) 的 `design_v8_` 期望 10、实跑 9**

- v10 落点：**L4480** → v11 落点：**L4484**。
- 原因：`grep -c` 计**行**；v10 全文 `design_v8_` 为 **10 处 / 9 行**（L4473 一行含 2 处）。
- 修后：期望值改为「9 行 / 10 处」，并注明本检查行自身占 1 行 / 1 处。
- 机检与期望（对 v10）：
```bash
V10=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v10.md
grep -cF 'design_v8_' "$V10"   # 9 行（含本检查行自身 1 行）
grep -o 'design_v8_' "$V10" | wc -l   # 10 处
```

**(5) verify10-ITEM-5 §11.12.1 前言称 §11.11.2 的 12 条对 v10「全部返回 0」**

- v10 落点：**L4219–L4220** → v11 落点：**L4223–L4224**。
- 实测：§11.10.2 的 8 条对 v10 **8/8 = 0**；§11.11.2 的 12 条对 v10 **11/12 = 0**——第 12 条 `grep -cFx '| 设计 v7 | … | 3,605 / 331,541 |' "$V9"` 在 v10 上返回 **1**（该 §1.1 表行与版本无关，v10 仍在）。
- 修后：前言改为「8 条实测 8/8 = 0、12 条实测 11/12 = 0（第 12 条返回 1，该表行与版本无关，仍留在 v10 的 §1.1）」。
- 机检与期望（对 v10；逐条复跑 20 条检查并计数）：
```bash
V10=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v10.md
V9=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v9.md
python3 -B -c "
import subprocess,sys
V10,V9=sys.argv[1],sys.argv[2]
pats=[
 '# r84 rev13 判据修订包设计 **v9**','SUPERSEDES: v8',
 'BASELINE_VERIFICATION: verify8 PASS / BLOCKERS 0 / ITEMS 6 / RELAXATIONS_FOUND none / READY_TO_IMPLEMENT no — /private/tmp/r84-rev13-design-verify8/report.md，893 行 / 58,113 B / sha256 ff1f16c7822417acd260659ebf6cbbe952a0e9acf511acd17f9154166e1dc4cc',
 'SUPERSEDED_DESIGN: rev13-criteria-amendments-design-v8.md / sha256 989013e1c0c6e162b6e0c821afb58c3dbaf903c9194ba3e2eb40e3fba069fe41 / 3,850 行 / 352,593 B / commit 72fbdaa3b912405fceaf63241bea02a0a2bb4c34',
 '- 本文件所依据的设计（= 冻结本体）= rev13-criteria-amendments-design-v9.md；',
 '# 本文件 = v9（冻结本体）；被取代设计 v8 的身份见 §11.11.2',
 '- 冻结回执的字段名 = \`design_v9_sha256\` / \`design_v9_lines\` / \`design_v9_bytes\`（**不得**再用 \`design_v7_*\`）。',
 '### 9.6 A13-16：本版（v9）的核验要求',
 '交付回执同时记录：写入路径 \`/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v9.md\`、',
 '| 设计 v8（**本文件的基座 / 被取代设计**） | \`989013e1c0c6e162b6e0c821afb58c3dbaf903c9194ba3e2eb40e3fba069fe41\` | 3,850 / 352,593 |',
 '| 设计 v7 | \`03b5913092de6aecc94f0c5d98f61a9ceecb6d222632f31b44cae89016ba9541\` | 3,605 / 331,541 |']
out=[]
for p in pats:
  r=subprocess.run(['grep','-cFx','--',p,V10],capture_output=True,text=True)
  out.append(int(r.stdout.strip() or 0))
r=subprocess.run(['grep','-cE','^DESIGN_VERSION: v[9]$',V10],capture_output=True,text=True)
out.insert(1,int(r.stdout.strip() or 0))
print('per-pattern:',out)
print('zeros',sum(1 for x in out if x==0),'of',len(out))
" "$V10" "$V9"
```
读数：`per-pattern: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1]`（12 条中前 11 条为 0；第 12 条为 1）；`zeros 11 of 12`。§11.10.2 的 8 条对 v10 另跑为 8/8 = 0。

**(6) verify10-ITEM-6 §11.11.4 的「v9 修复」段被 v10 的更正文本覆盖**

- v10 落点：**L3931–L3934** → v11 落点：**L3935–L3938**。
- 问题：该段以 `v9 修复：…` 起头，却写入 v10 的新表述（「①–③ 是头部三行、④–⑧ 是 5 处标题、⑨ 是 §0.4 的 A13-16 行、⑩ 是 §9.6 标题、⑪ 是 §7.0 与 C-9 的自指」），与同节对 `$V9` 的四条 `grep -cFx`（期望 1，断言 v9 原文）自相矛盾。
- 修后：拆成两段——「v9 修复（原样，右端 = v9 文件）」逐字引 v9 的 L46 / L52 原文（①–③ 是头部三行、⑪ 是 §7.0 与 C-9 的自指；④–⑩（6 处标题与 §0.4 的 A13-16 行）按 §11.11.5 保留为历史层），再以「v10 更正（verify9-ITEM-8）」记录新表述与 `v9 读数 00011111100`。行数不变（4 行换 4 行）。
- 机检与期望（对 `$V9`，四条的实跑均为 1；对 `$V11` 两段标签各 1）：
```bash
V11=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v11.md
V9=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v9.md
grep -cE '^- v9 修复（原样，右端 = v9 文[件]）' "$V11"   # 1（行首锚定）
grep -cE '^  L3755–L3756 更正 §11\.10\.2 的理由并声明' "$V11"   # 1（行首锚定）
grep -cFx -- '  核验报告引用；把它们一并改成 `v7` 会制造与事实不符的断言（verify6-ITEM-12 指出的正是这种「条件自我实现」）。**适用范围（v9 明示；verify8-ITEM-5 的闭合）**：①–③ 是头部三行（`DESIGN_VERSION` / `SUPERSEDES` / 标题）、⑪ 是 §7.0 与附录 C-9 的自指，**任何版本落盘都必然改变它们**，这四项只在 **v7 文件**上为真（在 v9 上为假，见 §11.11.3 的逐条读数）；④–⑩（6 处标题与 §0.4 的 A13-16 行）按 §11.11.5 保留为历史层。v9 的身份判据见 §11.11.2，不依赖本节。' "$V9"   # 1（v9 原文字面存在）
```

**(7) verify10-ITEM-7 §11.12.5 的 5 个范围外条目未逐条标注**

- v10 落点：**L4533–L4537**（节标题 L4531 带标注）→ v11 落点：**L4537–L4541**。
- 实测（v10）：§11.12.5 全节 `未获授权` = **1**（仅标题）；对照 §11.11.5 = **6**（标题 + 5 个条目）。
- 修后：items 1–5 各补一句「**未获授权、不得随冻结**」，节内计数 1 → 6。
- 机检与期望：
```bash
V11=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v11.md
python3 -B -c "L=open('$V11',encoding='utf-8').read().split('\n');i=L.index('#### 11.12.5 范围外登记（**未获授权、不得随冻结**）');j=L.index('#### 11.12.6 改动面（逐行归属）与 v10 交付声明');print(sum('未获授权' in x for x in L[i:j]))"
# 6
```

#### 11.13.4 版本落盘连带与逐行归属（v10 → v11）

**逐行归属（51 行原地替换）**

| # | v10 行 | v11 行 | 改了什么（摘要） | 归属 |
|---:|---:|---:|---|---|
| 1 | L1 | L1 | 标题 `**v10**` → `**v11**` | 版本落盘 |
| 2 | L4 | L4 | `DESIGN_VERSION` v10 → v11 | 版本落盘 |
| 3 | L5 | L5 | `SUPERSEDES` v9 → v10 | 版本落盘 |
| 4 | L6 | L6 | `BASELINE_VERIFICATION` verify9 → verify10（402 / 28,486 / `20b8cc9d…d20d` / PASS / 0 / 7 / none / no） | 版本落盘 |
| 5 | L7 | L7 | `SUPERSEDED_DESIGN` v9 → v10（4,643 / 426,014 / `0b0a2bf8…eb59` / `bfdbf03b…`） | 版本落盘 |
| 6 | L14 | L14 | 前言对象清单加 v10；报告份数「九份」→「十份」 | 版本落盘（前言身份链） |
| 7 | L18 | L18 | 补 v10 核验报告的身份指向 §1.1 | 版本落盘（前言身份链） |
| 8 | L20 | L20 | supersedes 列表加 v10；身份行指向 v7/v8/v9/v10 | 版本落盘 |
| 9 | L32 | L32 | 冲突权威「以 v10 为准」/「九者」→「以 v11 为准」/「十者」 | 版本落盘 |
| 10 | L33 | L33 | 「见 v1…v9」→「见 v1…v10」；「只读 v10」→「只读 v11」 | 版本落盘 |
| 11 | L46 | L46 | §0.3 的 11 条：v11 身份判据指向 §11.13.1；逐条定义指向 §11.13.6 | 版本落盘 |
| 12 | L51 | L51 | v5/v6 行计数补 v11 的实测指针 §11.13.6 | 版本落盘（自指计数） |
| 13 | L52 | L52 | §0.3 适用范围补「v11 见 §11.13.6」与 v11 身份判据指针 | 版本落盘 |
| 14 | L347 | L347 | §1.1 的 v9 行去掉「本文件的基座 / 被取代设计」括注 | 版本落盘（§1.1） |
| 15 | L2053 | L2055 | §7.0 被取代设计 v9 / §11.12.1 → v10 / §11.13.1 | 版本落盘（§7.0） |
| 16 | L2054 | L2056 | §7.0 冻结本体 `…-v10.md` → `…-v11.md` | 版本落盘（§7.0） |
| 17 | L2056 | L2058 | §7.0 历史说明「v10 沿用该约定」→「v10 / v11 沿用该约定」 | 版本落盘（§7.0） |
| 18 | L2057 | L2059 | §7.0 字段名 `design_v10_*` → `design_v11_*`；旧名改 `design_v10_*` / `design_v9_*` | 版本落盘（§7.0） |
| 19 | L2308 | L2310 | §9.5 第 11 条：与 v9 的 4 条 ITEM → 与 v10 的 7 条 ITEM（§11.13） | 版本落盘（§9.5） |
| 20 | L2310 | L2312 | §9.6 标题 `本版（v10）` → `本版（v11）` | 版本落盘（§9.6） |
| 21 | L2324 | L2326 | §9.6 第 7 条追加 §11.13 的 7 条 ITEM 复核 | 版本落盘（§9.6） |
| 22 | L2834 | L2837 | C-9 注释 v10 / v9 / §11.12.1 → v11 / v10 / §11.13.1 | 版本落盘（C-9） |
| 23 | L2835 | L2838 | C-9 `shasum` 路径 v10 → v11 | 版本落盘（C-9） |
| 24 | L2836 | L2839 | C-9 `wc -lc` 路径 v10 → v11 | 版本落盘（C-9） |
| 25 | L2839 | L2842 | C-9 字段名 `design_v10_*` → `design_v11_*`（前两项） | 版本落盘（C-9） |
| 26 | L2840 | L2843 | C-9 字段名第三项 → `design_v11_bytes` | 版本落盘（C-9） |
| 27 | L2841 | L2844 | C-9「不得再用」字段改为 `design_v10_*` / `design_v9_*` | 版本落盘（C-9） |
| 28 | L2842 | L2845 | C-9 说明改为「文件名 v11 + 哈希 v10/v9」 | 版本落盘（C-9） |
| 29 | L2847 | L2850 | C-10 的占位符代码块 `<v3 设计文件>` 改为真实路径（`grep -c '240'` 输出 53，与正文一致） | 同类修正（ITEM-2 的「不可执行代码块」类） |
| 30 | L2902 | L2905 | 附录 F-1 第 1 行：v10 → v11 + 期望值 | 版本落盘（F-1） |
| 31 | L2903 | L2906 | 附录 F-1 第 2 行：supersedes 串与期望值 | 版本落盘（F-1） |
| 32 | L3931 | L3935 | §11.11.1(5) 拆为「v9 修复（原样，右端 = v9 文件）」 | ITEM-6 |
| 33 | L3932 | L3936 | §11.11.1(5) 逐字引 v9 L52 的 ①–③ / ④–⑩ 表述 | ITEM-6 |
| 34 | L3933 | L3937 | §11.11.1(5) 引 v9 的 L3755–L3756 声明 + 「v10 更正」标签与 v10 新表述 | ITEM-6 |
| 35 | L3934 | L3938 | §11.11.1(5) ⑩ / ⑪ 随版本落盘为假 + v9 读数 00011111100 + 机检一致性说明 | ITEM-6 |
| 36 | L4219 | L4223 | §11.12.1 前言：改为 8/8 = 0、11/12 = 0（第 12 条 = 1） | ITEM-5 |
| 37 | L4220 | L4224 | §11.12.1 前言：保留「13 条以 v10 为右端」的结论 | ITEM-5 |
| 38 | L4289 | L4293 | `full opcodes` 的 insert 块改为 4 块 / `{1,1,1,412}` / 415 行 + 1→2 replace + 声明 416 | ITEM-1 |
| 39 | L4358 | L4362 | C-4 代码块首行改为 `for P in …v7.md …v10.md; do PYTHONDONTWRITEBYTECODE=1 python3 -B -c "` | ITEM-2 |
| 40 | L4370 | L4374 | C-4 代码块倒数第二行改为 `" "$P"` | ITEM-2 |
| 41 | L4371 | L4375 | C-4 代码块末行改为 `done` | ITEM-2 |
| 42 | L4479 | L4483 | `文件名 v1[0] + 哈希 v8` 改为 `-cE` 字符类写法（期望 0） | ITEM-3 |
| 43 | L4480 | L4484 | `design_v8_` 期望改为「9 行 / 10 处」 | ITEM-4 |
| 44 | L4533 | L4537 | §11.12.5 第 1 条补「未获授权、不得随冻结」 | ITEM-7 |
| 45 | L4534 | L4538 | §11.12.5 第 2 条补「未获授权、不得随冻结」 | ITEM-7 |
| 46 | L4535 | L4539 | §11.12.5 第 3 条补「未获授权、不得随冻结」 | ITEM-7 |
| 47 | L4536 | L4540 | §11.12.5 第 4 条补「未获授权、不得随冻结」 | ITEM-7 |
| 48 | L4537 | L4541 | §11.12.5 第 5 条补「未获授权、不得随冻结」 | ITEM-7 |
| 49 | L4617 | L5090 | 文末交付路径 v10 → v11 | 版本落盘（交付声明） |
| 50 | L4623 | L5096 | 交付声明：被取代设计 v9 → v10；「九份」→「十份」 | 版本落盘（交付声明） |
| 51 | L4625 | L5098 | 临时目录 `r84-v10-build` → `r84-v11-build` | 版本落盘（交付声明） |

**插入块（四处 + 本节）**

| 块 | 插入点（v10 行号 / 锚点） | 行数 | 内容 |
|---|---|---:|---|
| I-1 | L347（`设计 v9` 行）之后 | 1 | `设计 v10（**本文件的基座 / 被取代设计**）` |
| I-2 | L356（`v9 核验报告` 行）之后 | 1 | `v10 核验报告`（402 / 28,486 / `20b8cc9d…d20d`） |
| I-3 | L2366（§10.1 第 19 行）之后 | 1 | §10.1 第 20 行（v11） |
| I-4 | L2957（F-1 的 `§11.12` 行）之后 | 1 | F-1 的 `§11.13` 行 |
| I-5 | L4611 与 L4612 之间（`## 本文件身份与交付声明` 之前） | 469 | 本节（§11.13） |

#### 11.13.5 范围外登记（**未获授权、不得随冻结**）

1. **§0.3 ④–⑧ 的 5 处标题仍含 `v7`**（§0.3 / §2 / §6.1 / 附录 A / 附录 D）：这是 v7 轮条款集与附录的名字；改名要连带改 §0.6、§0.4 的引用，超出 7 条 ITEM 的范围。**未获授权、不得随冻结**。
2. **§11.7 / §11.8 / §11.9 / §11.10 / §11.11 / §11.12 的历史统计与落点**：右端分别固定为 v6/v7/v8/v9/v10 文件，不改写。**未获授权、不得随冻结**。
3. **§11.8.0 的 V7-IDX 脚本硬编码 v7 路径**：v11 不重跑、不改写其输出块；v11 的等价索引是 §11.13.1，锚点读数见 §11.13.2。**未获授权、不得随冻结**。
4. **§11.12.6 的 v10 交付声明**（写入路径指向 v10）：v10 轮的事实记录，保留；v11 的交付声明在文末与 §11.13.8。**未获授权、不得随冻结**。
5. **§10.1 第 19 行的措辞**：该行是 v10 的历史行，v11 不改写；第 20 行已用「`design_v11_*` 与自指串」的精确措辞。**未获授权、不得随冻结**。
6. 本轮**无任何实现类提案**：不含 `check.py` / `selfcheck.py` / `rev12/legs/scripts/*` / 判据包的任何实现建议。

#### 11.13.6 四向量与计数（v8 / v9 / v10 / v11）

**§0.3 的 11 条真假向量**（逐条定义见 §11.13.2 的 C-3）：v8=`00011111111`、v9=`00011111100`、v10=`00011111100`、v11=`00011111100`。
其中 ①–③（头部三行）在 v8/v9/v10/v11 全为 0；④–⑨（5 处标题 + §0.4 的 A13-16 行）全为 1；⑩（§9.6 标题）与 ⑪（§7.0 / C-9 的自指）在 v8 为 1、v9 起为 0。

**自指字段的出现处数 / 行数**（口径 = `grep -o | wc -l` 计「处」、`grep -c` 计「行」；含检查行自身）：

| 字段 | 处 | 行 |
|---|---:|---:|
| `design_v8_` | 21 | 19 |
| `design_v9_` | 47 | 37 |
| `design_v10_` | 37 | 30 |
| `design_v11_` | 23 | 16 |

方法教训（ITEM-4）：`grep -c` 计**行**、`grep -o … | wc -l` 计**处**；一行可含多处时两者不等，设计里必须写明用的是哪一种。

#### 11.13.7 v11 未闭合 / 未测量项

1. **无 PARTIAL**：verify10 的 7 条 ITEM 在 v11 上全部 CLOSED（复算命令与实际输出见 §11.13.3 的闭合表与 (1)…(7)）。（**v12 更正**：该声明对 v11 **不成立**——verify11-ITEM-3 实测修后检查对 v11 整文件返回 3；v11 的 ITEM-3 由 v12 的字符类改写与整文件检查闭合，见 §11.14.3(1) 与 §11.14.7 第 1 条。）
2. **未做实现级核验**（同 v10 的边界）：未运行 `rev12/` 的 `check.py`、`selfcheck.py`、Gate 0、任何 leg / campaign / 测量；「v11 的设计意图在实现后是否成立」不在本轮范围。
3. **未重新测量任何性能数字**：本轮无新测量，所有阈值、样本量、统计口径、`legs_order`、判决标签与 `NP-*` 条件逐字未动。
4. **自身哈希不内嵌**：`sha256` / 行数 / 字节数由交付回执给出；冻结时写入 `H-decisions.md` 与 `freeze.txt`（§7.0 / §6.4）。
5. **`/private/tmp/peri-r75/` 全程未读**（含明文密钥）。

#### 11.13.8 v11 交付声明

- 写入路径：`/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v11.md`（`.peri/plans/`，被 `.gitignore` 忽略）。
- 本轮回执给出本文件的 `sha256` / 行数 / 字节数；本文件**不内嵌自身哈希**（同 v7 / v8 / v9 / v10 的约定）。
- 声明：**未起栈 / 未测量 / 未构建**；**未改 `rev12/`、`rev12-run/`、`rev13-design/` 或任何既有证据的字节**；
  **未写 `__pycache__` / `*.pyc`**（所有 Python 均 `PYTHONDONTWRITEBYTECODE=1 python3 -B`）；**未做任何 git 写操作**；
  **未运行 `rev12/legs/scripts/plan.py`**、未跑 Gate 0、未跑 campaign；**未读 `/private/tmp/peri-r75/`**；
  **除本文件外未修改任何文件**。临时脚本只写 `/private/tmp/r84-v11-build/`。

### 11.14 v12 修复清单（verify11 的 1 BLOCKER + 3 ITEM；v11 → v12 的唯一改动面）

> **身份**：v12 = v11 的逐字副本 + 本节登记的 **1 条 BLOCKER + 3 条 ITEM**（全部落在「机检命令 / 路径可解析性 / 自证前缀」层）+ **版本落盘连带** + **本节本身**。
> 被取代设计 v11 与本次基线核验（verify11）的身份见首部 `SUPERSEDED_DESIGN` 与 `BASELINE_VERIFICATION` 两行。
> **首部五字段** = 标题行（L1）+ `DESIGN_VERSION` / `SUPERSEDES` / `BASELINE_VERIFICATION` / `SUPERSEDED_DESIGN`（L4–L7），字段名与顺序与 v11 逐字相同，只更新取值。
> **不放宽**：4 项修复只做「让检查在整文件上成立 / 让路径在干净检出里可解析 / 让占位符可执行」；阈值、样本量、统计口径、`legs_order`、判决标签、`NP-*` 注册条件、门控条件**零改动**（A13-17）；`criteria.json` 前 424,455 B 与第 2422–2461 行的 sha256 不变（A13-15）；零新增 `NP-*`（A13-1）。全部读数见 §11.14.2。
> **改动面（可复核）**：v12 相对 v11 只做**逐行替换**（替换不改变行数）+ **7 个单行插入点（+7 行）** + **本节**（插在 `## 本文件身份与交付声明` 之前，+478 行）。
> 被替换的 v11 行共 **69** 行，逐行归属见 §11.14.4；`diff` 形状与结构证明同见 §11.14.2。其余正文逐字未变。
> **行号约定**：第一个插入点（v11 L348 之前）之前的 v11 行号在 v12 中同号；之后的 v11 行号按 §11.14.2 的偏移表换算。
> **历史层（必须按此读）**：§0.3 的 11 条自称判据是 **v7 轮口径**（v12 的逐条定义与四向量见 §11.14.6）；§11.7–§11.13 的统计与落点是前轮记录，右端分别为 v6/v7/v8/v9/v10/v11 文件；v12 只对自身写 `v12`。
> **三种 insert 口径（ITEM-1 的教训；v11→v12 各自给数，不得互相替代）**：
> ① 纯 difflib `insert` 块行数 = **482**；② 设计定义的 `inserted` = **485**（7 个插入点 + 本节 478 行 = 净增 485）；③ `insert` 块长度集合 = **{1,1,1,1,478}**。

#### 11.14.1 v12 的身份判据（13 条整行精确检查）

> 统一前缀（**v12 修订；verify11-ITEM-1 的闭合**）：本节与 §11.13 的全部命令**从仓库根执行**；
> `D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`；
> `V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"`、`V11="$D/rev13-design/rev13-criteria-amendments-design-v11.md"`、
> `V10="$D/rev13-design/rev13-criteria-amendments-design-v10.md"`、`V9="$D/rev13-design/rev13-criteria-amendments-design-v9.md"`、`V7="$D/rev13-design/rev13-criteria-amendments-design-v7.md"`。
> 这些路径都在**已跟踪**的 `rev13-design/` 下（v1–v11 已提交；v12 随本轮交付提交），干净检出可解析。
> 机检纪律同 §11.12.1：除显式 `grep -cE` 外一律 `grep -cFx` 整行精确，检查命令自身不构成命中，期望值即命中行数。

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive; V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"
grep -cFx -- '# r84 rev13 判据修订包设计 **v12**' "$V12"   # 1
grep -cE '^DESIGN_VERSION: v[1][2]$' "$V12"   # 1（字符类，避免本检查行成为 F-1 第 1 行的额外命中）
grep -cFx -- 'SUPERSEDES: v11' "$V12"   # 1
grep -cFx -- 'BASELINE_VERIFICATION: verify11 FAIL / BLOCKERS 1 / ITEMS 3 / RELAXATIONS_FOUND none / READY_TO_IMPLEMENT no — /private/tmp/r84-rev13-design-verify11/report.md，960 行 / 43,263 B / sha256 248dbfe259cef2bb25a717d50e953360fd4ca5b5eff3c6d2a9b06ef95fcc1eb4' "$V12"   # 1
grep -cFx -- 'SUPERSEDED_DESIGN: rev13-criteria-amendments-design-v11.md / sha256 036dcf891c11e8cf7327c15112951335e706ec40318d5562c0e3eacffa080ced / 5,116 行 / 468,604 B / commit e75215b58ae9db368cc8dac1a4bcedb949b76cab' "$V12"   # 1
grep -cFx -- '- 本文件所依据的设计（= 冻结本体）= rev13-criteria-amendments-design-v12.md；' "$V12"   # 1
grep -cFx -- '# 本文件 = v12（冻结本体）；被取代设计 v11 的身份见 §11.14.1' "$V12"   # 1
grep -cFx -- '- 冻结回执的字段名 = `design_v12_sha256` / `design_v12_lines` / `design_v12_bytes`（**不得**再用 `design_v11_*` / `design_v10_*`）。' "$V12"   # 1
grep -cFx -- '### 9.6 A13-16：本版（v12）的核验要求' "$V12"   # 1
grep -cFx -- '交付回执同时记录：写入路径 `$D/rev13-design/rev13-criteria-amendments-design-v12.md`、' "$V12"   # 1
grep -cFx -- '| 设计 v11（**本文件的基座 / 被取代设计**） | `036dcf891c11e8cf7327c15112951335e706ec40318d5562c0e3eacffa080ced` | 5,116 / 468,604 |' "$V12"   # 1
grep -cFx -- '| v11 核验报告（`/private/tmp/r84-rev13-design-verify11/report.md`，**工作树外**） | `248dbfe259cef2bb25a717d50e953360fd4ca5b5eff3c6d2a9b06ef95fcc1eb4` | 960 / 43,263（`VERDICT: FAIL / BLOCKERS: 1 / ITEMS: 3`）|' "$V12"   # 1
grep -cFx -- '| 设计 v10 | `0b0a2bf8f8098d79c6b1ae5596e7fbe4c585fbde0e92c7a4d13a459d50a7eb59` | 4,643 / 426,014 |' "$V12"   # 1（括注已移到 v11 行）
```

**实测读数**（13 条逐条执行）：1 1 1 1 1 1 1 1 1 1 1 1 1（13/13）。

#### 11.14.2 形状、结构证明与全表机检读数（本文件上现算）

**形状**：相对 v11 —— **69 行原地替换**（行号不变）+ **7 个单行插入点（+7 行）** + **本节（+478 行）** ⇒
v12 行数 = 5,116 + 7 + 478 = **5601**（`wc -l`；`split('\n')` 长度为 5602）。`diff -u` 形状：
`^@@` 块数 **32**、`^-` 行（除 `---` 头）**69**、`^+` 行（除 `+++` 头）**554**（= 69 替换 + 485 插入）。

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
V11="$D/rev13-design/rev13-criteria-amendments-design-v11.md"; V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"
diff -u "$V11" "$V12" | grep -c '^@@'
diff -u "$V11" "$V12" | grep '^-' | grep -vc '^---'
diff -u "$V11" "$V12" | grep '^+' | grep -vc '^+++'
git diff --no-index --numstat "$V11" "$V12" || true
```
读数：`32 / 69 / 554`；`git --no-index --numstat` = `554 69`。

**结构证明（独立于 `diff` 的 hunk 分组；`difflib.SequenceMatcher(autojunk=False)`）**

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
V11="$D/rev13-design/rev13-criteria-amendments-design-v11.md"; V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"
PYTHONDONTWRITEBYTECODE=1 python3 -B - "$V11" "$V12" <<'PY'
import sys,difflib
L11=open(sys.argv[1],encoding='utf-8').read().split('\n')
L12=open(sys.argv[2],encoding='utf-8').read().split('\n')
ops=difflib.SequenceMatcher(None,L11,L12,autojunk=False).get_opcodes()
ins=[o for o in ops if o[0]=='insert']; rep=[o for o in ops if o[0]=='replace']; dele=[o for o in ops if o[0]=='delete']
print('lens',len(L11),len(L12))
print('insert',len(ins),'lens',[o[4]-o[3] for o in ins],'sum',sum(o[4]-o[3] for o in ins))
print('replace',len(rep),'old',sum(o[2]-o[1] for o in rep),'new',sum(o[4]-o[3] for o in rep))
print('delete',len(dele),'lines',sum(o[2]-o[1] for o in dele))
print('net',len(L12)-len(L11))
PY
```
读数：`lens 5117 5602`；`insert 5 lens [1, 1, 1, 1, 478] sum 482`；`replace 43 old 69 new 72`；`delete 0 lines 0`；`net 485`。
口径：**`autojunk=False`**。7 个单行插入点中有 3 个被 difflib 与相邻替换合并进 `replace` 块（使 replace 的 new 比 old 多 3 行），因此纯 `insert` 块只有 **5 个**（4 个 1 行 + 本节 478 行）；设计定义的 `inserted` = **485**（7 + 478），与 `net 485` 相等。

**行号偏移表（v11 → v12；按插入点累计）**

| v11 行区间 | 插入点 | 累计偏移 |
|---|---|---:|
| L1–L347 | — | 0 |
| L348–L357 | L348 之前 +1（§1.1 的 v11 行） | +1 |
| L358–L2369 | L358 之后 +1（v11 核验报告行） | +2 |
| L2370–L2837 | L2369 之后 +1（§10.1 第 21 行） | +3 |
| L2838–L2849 | L2837 之后 +1（C-9 的 `D` / `V12` 前缀） | +4 |
| L2850–L2961 | L2849 之后 +1（C-10 的 `D` / `cd` 前缀） | +5 |
| L2962–L4482 | L2961 之后 +1（F-1 的 §11.14 行） | +6 |
| L4483–L5084 | L4482 之后 +1（§11.12.3(3) 的 `V12` 前缀） | +7 |
| L5085–L5116 | L5084 之后 +478（本节） | +478+7 |

**C-1 身份与尺寸（只读；sha256 / 字节数由交付回执给出，不内嵌）**

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive; V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"
wc -l -c "$V12"
shasum -a 256 "$V12"
grep -c $'\r' "$V12"
head -c 3 "$V12" | xxd
tail -c 8 "$V12" | xxd
```
读数：`5601 行`；字节数与 sha256 由交付回执给出（本文件不内嵌自身哈希）；`CR=0`、无 BOM、末字节为单 LF。

**C-2 附录 F-1 全表（58 行；判定口径 = 子串命中行数）**

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive; V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import sys
L=open(sys.argv[1],encoding='utf-8').read().split('\n')
s=[i for i,l in enumerate(L) if l.startswith('| 定位 | 唯一子串')][0]
e=[i for i,l in enumerate(L) if i>s and l.startswith('> **计数口径')][0]
rows=[]
for l in L[s+2:e]:
    if not l.startswith('|'): continue
    p=[x.strip() for x in l.strip().strip('|').split('|')]
    rows.append((p[0],p[1][1:-1],int(p[2])))
bad=[(a,x,sum(1 for l in L if a in l)) for _,a,x in rows if sum(1 for l in L if a in l)!=x]
print('F-1 rows',len(rows),'bad',bad)
" "$V12"
```
读数：`F-1 rows 58 bad []`；第 1 行 `DESIGN_VERSION: v12` = 5（L4、F-1 行、本读数行、C-9 的命令行与读数行五处），第 2 行 supersedes = 2（L20 与 F-1 行两处），新增的 §11.14 行 = 2（标题与 F-1 行两处）。

**C-3 §0.3 的 11 条在 v7 / v8 / v9 / v10 / v11 / v12 上的真假向量**

| # | 判据（§0.3 原文，v7 轮口径） | v7 | v8 | v9 | v10 | v11 | v12 |
|---|---|---|---:|---:|---:|---:|---:|
| ① | 头部 `DESIGN_VERSION: v7` | 1 | 0 | 0 | 0 | 0 | 0 |
| ② | `SUPERSEDES: v6` | 1 | 0 | 0 | 0 | 0 | 0 |
| ③ | 标题行含 `**v7**` | 1 | 0 | 0 | 0 | 0 | 0 |
| ④ | §0.3 标题含 `v7 自证` | 1 | 1 | 1 | 1 | 1 | 1 |
| ⑤ | §2 标题 `判据条款 v7` | 1 | 1 | 1 | 1 | 1 | 1 |
| ⑥ | §6.1 标题 `v7 改动/不动的文件` | 1 | 1 | 1 | 1 | 1 | 1 |
| ⑦ | 附录 A 标题 `规范性格言 v7` | 1 | 1 | 1 | 1 | 1 | 1 |
| ⑧ | 附录 D 标题 `不得随 v7 冻结` | 1 | 1 | 1 | 1 | 1 | 1 |
| ⑨ | §0.4 的 A13-16 行含 `v7 由全新 verifier 核验` | 1 | 1 | 1 | 1 | 1 | 1 |
| ⑩ | §9.6 标题 `本版（v7）` | 1 | 1 | 0 | 0 | 0 | 0 |
| ⑪ | §7.0 与 C-9 的自指指向 v7 | 1 | 1 | 0 | 0 | 0 | 0 |

向量：v7=`11111111111`、v8=`00011111111`、v9=`00011111100`、v10=`00011111100`、v11=`00011111100`、v12=`00011111100`（§11.13.2 的四向量 + 本行；逐条定义见 §11.13.2 的 C-3）。

**C-4 V7-IDX 39 个锚点（对 v7：39/39；对 v12：按实测）**

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
V7="$D/rev13-design/rev13-criteria-amendments-design-v7.md"; V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"
for P in "$V7" "$V12"; do PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import ast,re,sys
P=sys.argv[1]; L=open(P,encoding='utf-8').read().split('\n')
b=L.index('<!-- V7-IDX:BEGIN -->'); e=L.index('<!-- V7-IDX:END -->')
blk='\n'.join(L[b:e+1]); A=ast.literal_eval('{'+re.search(r'ANCHORS=\{(.*?)\n\}',blk,re.S).group(1)+'\n}')
hb=L.index('<!-- V7-HUNKS:BEGIN -->'); he=L.index('<!-- V7-HUNKS:END -->')
bad=[]
for k,a in A.items():
    ex=a.startswith('='); t=a.lstrip('=')
    h=[i+1 for i,l in enumerate(L) if (l==t if ex else t in l) and not (b<=i<=e or hb<=i<=he)]
    if len(h)!=1: bad.append((k,len(h),h))
print('anchor count:',len(A)); print('non-1-hit:',bad)
" "$P"; done
```
读数：v7 `anchor count: 39 / non-1-hit: []`；v12 `anchor count: 39 / non-1-hit: [('s70ident', 0, []), ('hdr', 0, []), ('s96t', 0, []), ('m18', 0, [])]`。

**C-5 34 行聚合（右侧固定为 v6 / v7 文件；本节插入不改变该块）**

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive; V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import sys
ls=open(sys.argv[1],encoding='utf-8').read().split('\n');b=ls.index('<!-- V7-HUNKS:BEGIN -->');e=ls.index('<!-- V7-HUNKS:END -->')
rows=[r for r in ls[b+1:e] if r.startswith('|')];ok={'V7-%d'%i for i in range(1,13)}|{'M%d'%i for i in range(11,19)};bad=[];tot=0
for r in rows:
    c=r.strip().strip('|').split('|');tot+=int(c[2].strip())
    for t in c[-1].split('+'):
        t=t.strip()
        if t not in ok: bad.append((c[0].strip(),t))
print('rows',len(rows),'bad',bad,'sum',tot)" "$V12"
```
读数：`rows 34 bad [] sum 524`（右端固定为 v6 / v7 文件，v12 的插入不改变该块）。

**C-6 §10.1 第 18 / 19 / 20 / 21 行（整行精确）**

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive; V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"
grep -cFx -- '| 18 | **v9 新增：verify8 的 6 条 ITEM 的闭合** | §11.11（§11.11.1 的 6 项 + §11.11.6 改动面） | §11.11.3 的机检：附录 F-1 全行、§0.3 的 11 条逐条读数、§10.1 的版本行、`design_v9_*` 与自指串的零残留检查 + diff 形状（替换行数 / 插入块） |' "$V12"   # 1
grep -cFx -- '| 19 | **v10 新增：verify9 的 4 条 ITEM 的闭合** | §11.12（§11.12.3 的 4 项 + §11.12.2 结构证明） | §11.12.3 的逐条 ITEM 机检（读数与结构证明见 §11.12.2）：附录 F-1 全行、§0.3 的 11 条逐条读数、V7-IDX 39 锚点、§10.1 的版本行、`design_v10_*` 与自指串、A13-15 三项不变式 + diff 形状（替换行数 / 插入块） |' "$V12"   # 1
grep -cFx -- '| 20 | **v11 新增：verify10 的 7 条 ITEM 的闭合** | §11.13（§11.13.3 的 7 项 + §11.13.2 结构证明） | §11.13.3 的逐条 ITEM 机检（读数与结构证明见 §11.13.2）：附录 F-1 全行、§0.3 的 11 条逐条读数、V7-IDX 39 锚点、§10.1 的版本行、`design_v11_*` 与自指串、A13-15 三项不变式 + diff 形状（替换行数 / 插入块 / 三种 insert 口径） |' "$V12"   # 1
grep -cFx -- '| 21 | **v12 新增：verify11 的 1 BLOCKER + 3 ITEM 的闭合** | §11.14（§11.14.3 的 4 项 + §11.14.2 结构证明） | §11.14.3 的逐条机检（读数与结构证明见 §11.14.2）：附录 F-1 全行、§0.3 的 11 条逐条读数、V7-IDX 39 锚点、§10.1 的版本行、`design_v12_*` 与自指串、A13-15 三项不变式 + diff 形状（替换行数 / 插入块 / 三种 insert 口径） |' "$V12"   # 1
```
读数：第 18 行 **1**、第 19 行 **1**、第 20 行 **1**、第 21 行 **1**。

**C-7 `NP-*` 集合（v11 / v12 双向差集）**

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
for v in 11 12; do grep -oE 'NP-[A-Z][A-Z0-9_-]*' "$D/rev13-design/rev13-criteria-amendments-design-v${v}.md" | sort -u | tr '\n' ' '; echo; done
```
读数：v11 与 v12 的集合逐项相同（9 个），双向差集 `set() / set()`（零新增/零删除）。冻结件侧 `NP_IDS` 仍是 8 个（`NP-FRAME` 不批准，口径分离同 §11.13.2 的 C-7）。

**C-8 A13-15 三项不变式（对 `rev12/` 现算）**

```bash
cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
wc -l -c rev12/criteria.json; shasum -a 256 rev12/criteria.json
head -c 424455 rev12/criteria.json | shasum -a 256
sed -n '2422,2461p' rev12/criteria.json | wc -l; sed -n '2422,2461p' rev12/criteria.json | wc -c; sed -n '2422,2461p' rev12/criteria.json | shasum -a 256
```
读数：全文 `7357 / 432839 / f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff`；前缀 424,455 B = `cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e`；第 2422–2461 行 40 行 / 1246 B / `9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff`。

**C-9 自指计数与出现位置（区分历史/负向说明与期望串）**

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive; V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"
for f in design_v7_ design_v8_ design_v9_ design_v10_ design_v11_ design_v12_; do printf '%s ' "$f"; grep -o "$f" "$V12" | wc -l; grep -c "$f" "$V12"; done
grep -c 'DESIGN_VERSION: v12' "$V12"
```
读数：六个字段的处/行数见 §11.14.6 的表；`DESIGN_VERSION: v12` = 5。

**C-10 BLOCKER-1 的检出能力（正向 + 两个负向；整文件语义）**

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"; V11="$D/rev13-design/rev13-criteria-amendments-design-v11.md"; V10="$D/rev13-design/rev13-criteria-amendments-design-v10.md"
grep -cE '文件名 v1[0] [+] 哈希 v8' "$V12"   # 0（正向：v12 整文件无该字面短语）
grep -cE '文件名 v1[0] [+] 哈希 v8' "$V11"   # 3（负向之一：v11 的 3 处字面短语被检出）
grep -cE '文件名 v1[0] [+] 哈希 v8' "$V10"   # 1（负向之二：v10 的旧检查行自匹配被检出）
```
读数：`0 / 3 / 1`。负向对照落在真实存在的历史文件上（v11 / v10），不依赖临时注入；同一命令在 v11/v10 上分别为 3/1，证明模式仍有检出能力。

**C-11 历史判据对 v12 的读数（§11.10.2 的 8 条 / §11.11.2 的 12 条 / §11.12.1 的 13 条）**

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive; V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"
PYTHONDONTWRITEBYTECODE=1 python3 -B - "$V12" <<'PY'
import sys,subprocess
P=sys.argv[1]; L=open(P,encoding='utf-8').read().split('\n')
def g(args):
    r=subprocess.run(['grep']+args+[P],capture_output=True,text=True)
    return int(r.stdout.strip() or 0)
def gs(n,args):
    r=subprocess.run(['sed','-n','%dp'%n,P],capture_output=True,text=True)
    r2=subprocess.run(['grep']+args,input=r.stdout,capture_output=True,text=True)
    return int(r2.stdout.strip() or 0)
chk8=[gs(4,['-cE','^DESIGN_VERSION: v8$']),gs(5,['-cE','^SUPERSEDES: v7$']),gs(1,['-cF','**v8**']),
      gs(7,['-cF','03b5913092de6aecc94f0c5d98f61a9ceecb6d222632f31b44cae89016ba9541']),
      gs(7,['-cF','3,605 行 / 331,541 B']),gs(7,['-cF','3c514e2360e14e4f0fd88df25d5aae219753e092']),
      gs(6,['-cF','0337f3e99f87e1c4f87bba4d7df0535474bda7f9161b22880d92aff19bbd4fd0']),gs(6,['-cF','650 行 / 43,791 B'])]
p9=['# r84 rev13 判据修订包设计 **v9**','SUPERSEDES: v8',
 'BASELINE_VERIFICATION: verify8 PASS / BLOCKERS 0 / ITEMS 6 / RELAXATIONS_FOUND none / READY_TO_IMPLEMENT no — /private/tmp/r84-rev13-design-verify8/report.md，893 行 / 58,113 B / sha256 ff1f16c7822417acd260659ebf6cbbe952a0e9acf511acd17f9154166e1dc4cc',
 'SUPERSEDED_DESIGN: rev13-criteria-amendments-design-v8.md / sha256 989013e1c0c6e162b6e0c821afb58c3dbaf903c9194ba3e2eb40e3fba069fe41 / 3,850 行 / 352,593 B / commit 72fbdaa3b912405fceaf63241bea02a0a2bb4c34',
 '- 本文件所依据的设计（= 冻结本体）= rev13-criteria-amendments-design-v9.md；',
 '# 本文件 = v9（冻结本体）；被取代设计 v8 的身份见 §11.11.2',
 '- 冻结回执的字段名 = `design_v9_sha256` / `design_v9_lines` / `design_v9_bytes`（**不得**再用 `design_v7_*`）。',
 '### 9.6 A13-16：本版（v9）的核验要求',
 '交付回执同时记录：写入路径 `/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v9.md`、',
 '| 设计 v8（**本文件的基座 / 被取代设计**） | `989013e1c0c6e162b6e0c821afb58c3dbaf903c9194ba3e2eb40e3fba069fe41` | 3,850 / 352,593 |',
 '| 设计 v7 | `03b5913092de6aecc94f0c5d98f61a9ceecb6d222632f31b44cae89016ba9541` | 3,605 / 331,541 |']
chk9=[g(['-cFx','--',p]) for p in p9]; chk9.insert(1,g(['-cE','^DESIGN_VERSION: v[9]$']))
p10=['# r84 rev13 判据修订包设计 **v10**','SUPERSEDES: v9',
 'BASELINE_VERIFICATION: verify9 PASS / BLOCKERS 0 / ITEMS 4 / RELAXATIONS_FOUND none / READY_TO_IMPLEMENT no — /private/tmp/r84-rev13-design-verify9/report.md，413 行 / 28,668 B / sha256 e188c853e11a5a9eaf29deefbc762da9e6010badfa93b9faffd4042bf8edc443',
 'SUPERSEDED_DESIGN: rev13-criteria-amendments-design-v9.md / sha256 bbfc28d396c7e3bc603bbc89383e48e26b3034ef269d423f8e6634ef37781c8b / 4,227 行 / 387,415 B / commit 38e9924e86fc8319a21aa7c158a7502664137b45',
 '- 本文件所依据的设计（= 冻结本体）= rev13-criteria-amendments-design-v10.md；',
 '# 本文件 = v10（冻结本体）；被取代设计 v9 的身份见 §11.12.1',
 '- 冻结回执的字段名 = `design_v10_sha256` / `design_v10_lines` / `design_v10_bytes`（**不得**再用 `design_v9_*` / `design_v7_*`）。',
 '### 9.6 A13-16：本版（v10）的核验要求',
 '交付回执同时记录：写入路径 `/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v10.md`、',
 '| 设计 v9（**本文件的基座 / 被取代设计**） | `bbfc28d396c7e3bc603bbc89383e48e26b3034ef269d423f8e6634ef37781c8b` | 4,227 / 387,415 |',
 '| v9 核验报告（`/private/tmp/r84-rev13-design-verify9/report.md`，**工作树外**） | `e188c853e11a5a9eaf29deefbc762da9e6010badfa93b9faffd4042bf8edc443` | 413 / 28,668（`VERDICT: PASS / BLOCKERS: 0 / ITEMS: 4`）|',
 '| v7 核验报告（`/private/tmp/r84-rev13-design-verify7/report.md`，**工作树外**） | `0337f3e99f87e1c4f87bba4d7df0535474bda7f9161b22880d92aff19bbd4fd0` | 650 / 43,791（`VERDICT: FAIL / BLOCKERS: 1 / ITEMS: 9`）|']
chk10=[g(['-cFx','--',p]) for p in p10]; chk10.insert(1,g(['-cE','^DESIGN_VERSION: v[1][0]$']))
print('8:',chk8,'zeros',sum(1 for x in chk8 if x==0),'of',len(chk8))
print('12:',chk9,'zeros',sum(1 for x in chk9 if x==0),'of',len(chk9))
print('13:',chk10,'zeros',sum(1 for x in chk10 if x==0),'ones',sum(1 for x in chk10 if x==1),'of',len(chk10))
PY
```
读数：§11.10.2 的 8 条对 v12 = **8/8 = 0**；§11.11.2 的 12 条对 v12 = **11/12 = 0**（第 12 条是 §1.1 的 v7 设计行，返回 1）；§11.12.1 的 13 条对 v12 = **11×0 + 2×1**（两个 1 是 §1.1 的 v9 核验报告行与 v7 核验报告行）。

#### 11.14.3 逐条修复点（BLOCKER-1、ITEM-1、ITEM-2、ITEM-3）与闭合表

> 下表每行 = `项 | v12 落点（行号 + 章节）| 修复动作一句话 | 复算命令 | 实际输出`。命令均以 §11.14.1 的 `$D` / `$V12` / `$V11` / `$V10` 为前提，可逐条照抄；完整上下文与逐字片段见下面 (1)…(4)。

| 项 | v12 落点 | 修复动作 | 复算命令 | 实际输出 |
|---|---|---|---|---|
| BLOCKER-1 | L4490（§11.12.3(3)）+ L4899/L4904–4906（§11.13.3(3)）+ L4859/L4895/L5029 | §11.13 自身 3 处字面短语改字符类；检查改回整文件并换 `[+]` | `grep -cE '文件名 v1[0] [+] 哈希 v8' "$V12"; grep -cE '文件名 v1[0] [+] 哈希 v8' "$V11"; grep -cE '文件名 v1[0] [+] 哈希 v8' "$V10"` | `0 / 3 / 1` |
| ITEM-1 | L4642（§11.13.1）+ §11.13/§11.14 各前缀行 | `V11`/`V10`/`V9`/`V7` 改仓库内相对路径；去掉工作树外副本与硬编码构建目录依赖 | 见 (2)：§11.13 作用域扫描 | `users 3 build 0 tmpout 0` |
| ITEM-2 | L2855（C-10） | 给裸相对路径加 `D=…; cd "$D"` 前置；从仓库根可直接执行 | `bash -c 'D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive; cd "$D"; grep -c "240" rev13-design/rev13-criteria-amendments-design-v3.md'` | `53` |
| ITEM-3 | L3181（§11.7） | `cd .../rev13-design` 占位符改为仓库内真实路径；块可执行 | `bash -n <(sed -n '3180–3187p' "$V12")` + 等价读数 | `rc=0; 73/546/287/1551/552 294` |

**(1) verify11-BLOCKER-1 §11.13 自身引入 3 处字面短语，使「对 v11 返回 0」为假**

- v11 落点：**L4483**（§11.12.3(3) 的检查行）、**L4852 / L4888 / L5022**（§11.13 自己对本 ITEM 的描述：闭合表行、小节标题、归属表行）。
- verify11 实测（对 v11 整文件）：`grep -cE '文件名 v1[0] [+] 哈希 v8' "$V11"` = **3**；字面确认 `grep -cF` 同为 **3**（L4852 / L4888 / L5022）；对 v10 同一正则 = **1**（旧检查行自匹配）。设计原先的「机检与期望」用 `sed -n '4483p'` 把被测文本缩到该行自身，得 0/0 —— 那是**另一个且空洞的**检查。
- 修法（verify11 的 (b) 方向）：① 把 §11.13 的 3 处描述改成字符类写法（`v1[0]` + 字面 `+`，仍逐字指向同一 ITEM，语义不变）；② 把 §11.12.3(3) 的检查行改回**整文件**语义、模式中的加号用 ERE 的 `[+]`（不依赖 POSIX 未定义的 `\+`）；③ 把 §11.13.3(3) 的机检改为「对 v11 如实给 3 + 对 v10 给 1」的缺陷记录，并在本节给 v12 的 0。
- 机检与期望（正向 + 两个负向）：见 §11.14.2 的 C-10（`0 / 3 / 1`）。
- **为什么非空洞且仍有检出能力**：被测对象是**整文件**（不是检查行自身）；两个负向对照落在**真实存在的历史文件**上（不依赖临时注入），且同一命令在 v11/v10 上分别返回 3/1 —— 若将来有人在任意位置写回该字面短语，计数必然 > 0，检查会失败。`[+]` 在 BSD grep / GNU grep / Python `re` 三处语义一致（匹配字面 `+`），不再依赖 `\+` 的未定义行为。
- **不再使用 `sed -n '4483p'`**：§11.13.3(3) 的机检块已改为整文件检查 + 负向对照；§11.12.3(3) 的检查行改为 `$V12` 整文件。

**(2) verify11-ITEM-1 `$V11` 前缀指向工作树外副本**

- 问题：v11 §11.13.1 的统一前缀 `V11=/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v11.md` 位于工作树外且被 `.gitignore` 忽略；干净检出（只有 tracked 的 `rev13-design/`）照抄会全部失败。
- 修法：§11.13.1 与 §11.14.1 的统一前缀改为**仓库内相对路径**（从仓库根执行）：`V11="$D/rev13-design/rev13-criteria-amendments-design-v11.md"` 等；§11.13.2/§11.13.3 的每个块内前缀同步替换；硬编码构建目录 `/private/tmp/r84-construction/wt/...` 改为 `docs/.../rev13-design`；落盘 diff 改为管道（不再依赖构建期临时目录）；`bash -n` 改为进程替换。
- 机检与期望（**§11.13 节作用域**：从 `### 11.13` 到 `### 11.14` 之间的行）：
```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive; V12="$D/rev13-design/rev13-criteria-amendments-design-v12.md"
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import sys
L=open(sys.argv[1],encoding='utf-8').read().split('\n')
a=[i for i,l in enumerate(L) if l.startswith('### 11.13 v11 修复')][0]
b=[i for i,l in enumerate(L) if l.startswith('### 11.14 v12 修复')][0]
seg='\n'.join(L[a:b])
print('users',seg.count('/Users/kk/code/peri-loom'),'build',seg.count('/private/tmp/r84-construction'),'tmpout',seg.count('\u003e/private/tmp/r84-v11-build'))
" "$V12"
```
读数：`users 3 build 0 tmpout 0`。
- **为什么 users 是 3 而不是 0**：§11.13 节内仍有三处 `/Users/kk/code/peri-loom`，全部是**匹配历史文件内容的 pattern 或历史声明**，不是可执行路径依赖：① §11.13.1 第 10 条的 pattern（匹配 v11 文件的写入路径行）；② §11.13.3(5) 的 p9 列表（匹配 v9 文件的写入路径行）；③ §11.13.8 的 v11 交付声明（历史事实）。三处都**不能**改成仓库内路径，否则检查失去对象或改写历史（§11.14.5 第 1/2 条）。
- **作用域说明**：v12 的自证命令（§11.13 + §11.14）内不再有工作树外副本或构建期临时目录的**可执行路径依赖**：`V11=`/`V10=`/`V9=`/`V7=` 的定义全部是仓库内相对路径，diff 走管道，`bash -n` 走进程替换。§11.7–§11.12 的历史节保留原路径（§11.13.5 第 2/3 条已声明不改写）。

**(3) verify11-ITEM-2 C-10 的裸相对路径无 `cd`**

- v11 落点：**L2850**（C-10 的代码块）。原文 `grep -c '240' rev13-design/rev13-criteria-amendments-design-v3.md` 是全文唯一一处裸相对路径且无 `cd` 前缀；从仓库根执行报 `No such file or directory`（rc=2），只有 cwd = 证据目录时才得 53。
- 修法：块首加 `D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive; cd "$D"`（1 行插入），路径仍为 `rev13-design/…-v3.md`；读数不变（53）。
- 机检与期望：
```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive; cd "$D"
grep -c '240' rev13-design/rev13-criteria-amendments-design-v3.md
```
读数 `53`（与 v11 正文「v3 实测 **53 行**」一致；语义未变）。
- 登记：该改动与 v11 对 C-10 的处理同属「不可执行代码块」类，已在 §11.14.4 归属表逐行登记。

**(4) verify11-ITEM-3 §11.7 的省略号路径**

- v11 落点：**L3175**（缩进在有序列表项内的 bash 块首行）`cd .../rev13-design`；`bash -n` 通过但实际 `cd` 失败（rc=1），与同段「唯一规范命令，逐字可复现」不符。
- 修法：改为 `cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design`（仓库内相对路径，从仓库根执行）。
- 机检与期望（`cd` 成功 + 块内 5 条命令的等价复算；落盘 `> /tmp/v4-to-v5.diff` 改为管道，读数不变）：
```bash
cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design; echo "cd_rc=$?"
diff -u rev13-criteria-amendments-design-v4.md rev13-criteria-amendments-design-v5.md | grep -c '^@@'
diff -u rev13-criteria-amendments-design-v4.md rev13-criteria-amendments-design-v5.md | grep '^+' | grep -vc '^+++'
diff -u rev13-criteria-amendments-design-v4.md rev13-criteria-amendments-design-v5.md | grep '^-' | grep -vc '^---'
diff -u rev13-criteria-amendments-design-v4.md rev13-criteria-amendments-design-v5.md | wc -l
git diff --no-index --numstat rev13-criteria-amendments-design-v4.md rev13-criteria-amendments-design-v5.md || true
```
读数：`cd_rc=0`；`73 / 546 / 287 / 1551 / 552 294` —— 与 v11 §11.7 正文的「73 hunks / +546 / −287（git 552 / 294）」逐项一致。
- **为什么不再是占位符**：首行是仓库内真实路径，`cd` 返回 0；块内每条命令都可从仓库根逐字执行（diff 走管道，不落盘到 `/tmp`，因此也不依赖非持久目录）。

#### 11.14.4 版本落盘连带与逐行归属（v11 → v12）

**逐行归属（69 行原地替换）**

| # | v11 行 | v12 行 | 改了什么（摘要） | 归属 |
|---:|---:|---:|---|---|
| 1 | L1 | L1 | 标题 `**v11**` → `**v12**` | 版本落盘 |
| 2 | L4 | L4 | `DESIGN_VERSION` 取值 → v12 | 版本落盘 |
| 3 | L5 | L5 | `SUPERSEDES` → v11 | 版本落盘 |
| 4 | L6 | L6 | `BASELINE_VERIFICATION` → verify11（FAIL / 1 / 3 / none / no；960 / 43,263 / `248dbfe2…`） | 版本落盘 |
| 5 | L7 | L7 | `SUPERSEDED_DESIGN` → v11（5,116 / 468,604 / `036dcf89…` / `e75215b5…`） | 版本落盘 |
| 6 | L14 | L14 | 前言对象清单加 v11；「十份」→「十一份」 | 版本落盘 |
| 7 | L18 | L18 | 「v7/v8/v9/v10 四份」→「…/v11 五份」 | 版本落盘 |
| 8 | L20 | L20 | supersedes 列表加 v11；身份行指向 v7–v11 | 版本落盘 |
| 9 | L32 | L32 | 冲突权威「以 v12 为准」/「十一者」 | 版本落盘 |
| 10 | L33 | L33 | 「见 v1…v11」/「只读 v12」 | 版本落盘 |
| 11 | L46 | L46 | §0.3 的自称判据指针 → §11.14.1 / §11.14.6 | 版本落盘 |
| 12 | L51 | L51 | v5/v6 行计数补 v12 的实测指针 | 版本落盘 |
| 13 | L52 | L52 | §0.3 适用范围补 v12 指针 | 版本落盘 |
| 14 | L348 | L349 | §1.1 的 v10 行去掉「基座 / 被取代设计」括注 | 版本落盘 |
| 15 | L2055 | L2057 | §7.0 被取代设计 → v11；指针 → §11.14.1 | 版本落盘 |
| 16 | L2056 | L2058 | §7.0 冻结本体 → v12 文件名 | 版本落盘 |
| 17 | L2058 | L2060 | §7.0「v10 / v11 / v12 沿用该约定」 | 版本落盘 |
| 18 | L2059 | L2061 | §7.0 字段名 → v12 自指字段（旧名 v11 / v10） | 版本落盘 |
| 19 | L2310 | L2312 | §9.5 第 11 条 → 与 v11 的 1 BLOCKER + 3 ITEM | 版本落盘 |
| 20 | L2312 | L2314 | §9.6 标题「本版（v12）」 | 版本落盘 |
| 21 | L2326 | L2328 | §9.6 第 7 条追加 v12 复核要求 | 版本落盘 |
| 22 | L2837 | L2840 | C-9 注释 → v12；指针 → §11.14.1 | 版本落盘 |
| 23 | L2838 | L2842 | C-9 `shasum` → `"$V12"`（ITEM-1） | ITEM-1 |
| 24 | L2839 | L2843 | C-9 `wc` → `"$V12"`（ITEM-1） | ITEM-1 |
| 25 | L2842 | L2846 | C-9 自指字段 → v12（sha256 / lines） | 版本落盘 |
| 26 | L2843 | L2847 | C-9 自指字段 → v12（bytes） | 版本落盘 |
| 27 | L2844 | L2848 | C-9「不得再用」→ v11 / v10 | 版本落盘 |
| 28 | L2845 | L2849 | C-9「文件名 v12 + 哈希 v11/v10」 | 版本落盘 |
| 29 | L2905 | L2910 | F-1 第 1 行 → v12；期望 5 | 版本落盘 |
| 30 | L2906 | L2911 | F-1 第 2 行 supersedes 串 → v11 | 版本落盘 |
| 31 | L3175 | L3181 | §11.7 块首 `cd` → 仓库内路径 | ITEM-3 |
| 32 | L4483 | L4490 | §11.12.3(3) 检查 → 整文件 `[+]`，对象 `$V12` | BLOCKER-1 |
| 33 | L4635 | L4642 | §11.13.1 统一前缀 → 仓库内相对路径 | ITEM-1 |
| 34 | L4670 | L4677 | §11.13.2 `cd` → 仓库内 | ITEM-1 |
| 35 | L4671 | L4678 | diff 落盘 → `diff | grep -c '^@@'` | ITEM-1 |
| 36 | L4672 | L4679 | diff 落盘 → `diff | grep '^-'` | ITEM-1 |
| 37 | L4673 | L4680 | diff 落盘 → `diff | grep '^+'` | ITEM-1 |
| 38 | L4674 | L4681 | 第四行 → `git --no-index --numstat` | ITEM-1 |
| 39 | L4682 | L4689 | C-4 `V10` → 仓库内 | ITEM-1 |
| 40 | L4683 | L4690 | C-4 `V11` → 仓库内 | ITEM-1 |
| 41 | L4726 | L4733 | C-1 `V11` → 仓库内 | ITEM-1 |
| 42 | L4776 | L4783 | C-4 `for P in` → 仓库内 | ITEM-1 |
| 43 | L4796 | L4803 | C-5 `open` 路径 → 仓库内 | ITEM-1 |
| 44 | L4819 | L4826 | C-7 `for v` 路径 → 仓库内 | ITEM-1 |
| 45 | L4826 | L4833 | C-8 `cd` → 仓库内 | ITEM-1 |
| 46 | L4836 | L4843 | C-9 `V11` → 仓库内 | ITEM-1 |
| 47 | L4852 | L4859 | §11.13 闭合表 ITEM-3 行 → 字符类 | BLOCKER-1 |
| 48 | L4867 | L4874 | §11.13.3(1) `V11` → 仓库内 | ITEM-1 |
| 49 | L4882 | L4889 | §11.13.3(2) `V11` → 仓库内 | ITEM-1 |
| 50 | L4883 | L4890 | 落盘 + `bash -n` → 进程替换 | ITEM-1 |
| 51 | L4884 | L4891 | `bash -n` 落盘文件 → 块行数等价检查 | ITEM-1 |
| 52 | L4888 | L4895 | §11.13.3(3) 标题 → 字符类 | BLOCKER-1 |
| 53 | L4892 | L4899 | §11.13.3(3) 正文 → 整文件 / 负向 | BLOCKER-1 |
| 54 | L4895 | L4902 | §11.13.3(3) `V11` → 仓库内 | ITEM-1 |
| 55 | L4896 | L4903 | §11.13.3(3) `V10` → 仓库内 | ITEM-1 |
| 56 | L4897 | L4904 | `sed -n 4483p` → 整文件正向 | BLOCKER-1 |
| 57 | L4898 | L4905 | `sed -n 4483p` → 整文件负向 | BLOCKER-1 |
| 58 | L4899 | L4906 | 第三行 → `[+]` 字面确认 | BLOCKER-1 |
| 59 | L4909 | L4916 | §11.13.3(4) `V10` → 仓库内 | ITEM-1 |
| 60 | L4921 | L4928 | §11.13.3(5) `V10` → 仓库内 | ITEM-1 |
| 61 | L4922 | L4929 | §11.13.3(5) `V9` → 仓库内 | ITEM-1 |
| 62 | L4956 | L4963 | §11.13.3(6) `V11` → 仓库内 | ITEM-1 |
| 63 | L4957 | L4964 | §11.13.3(6) `V9` → 仓库内 | ITEM-1 |
| 64 | L4970 | L4977 | §11.13.3(7) `V11` → 仓库内 | ITEM-1 |
| 65 | L5022 | L5029 | §11.13.4 归属表第 42 行 → 字符类 | BLOCKER-1 |
| 66 | L5070 | L5077 | §11.13.7 第 1 条加 v12 更正 | BLOCKER-1 |
| 67 | L5090 | L5575 | 文末交付路径 → `$D/…v12.md` | 版本落盘 |
| 68 | L5096 | L5581 | 交付声明：被取代 v11；「十一份」 | 版本落盘 |
| 69 | L5098 | L5583 | 临时目录 → r84-v12-build | 版本落盘 |

**插入块（八处 + 本节）**

| 块 | 插入点（v11 行号 / 锚点） | 行数 | 内容 |
|---|---|---|---:|
| I-1 | L348 之前 | 1 | §1.1 的 `设计 v11（**本文件的基座 / 被取代设计**）` 行 |
| I-2 | L358 之后 | 1 | §1.1 的 `v11 核验报告` 行 |
| I-3 | L2369 之后 | 1 | §10.1 第 21 行（v12） |
| I-4 | L2837 之后（C-9 块内） | 1 | `D` / `V12` 前缀 |
| I-5 | L2849 之后（C-10 块内） | 1 | `D` / `cd "$D"` 前缀 |
| I-6 | L2961 之后 | 1 | F-1 的 `§11.14` 行 |
| I-7 | L4482 之后（§11.12.3(3) 块内） | 1 | `V12` 前缀 |
| I-8 | L5084 之后（`## 本文件身份与交付声明` 之前） | 478 | 本节（§11.14） |

#### 11.14.5 范围外登记（**未获授权、不得随冻结**）

1. **§11.7–§11.12 历史节里的工作树外副本与 `/private/tmp` 路径**：右端分别为 v6/v7/v8/v9/v10 文件，改写会与已核验的历史记录冲突。**未获授权、不得随冻结**。
2. **§11.13.1 第 10 条与 §11.13.3(5) 的 pattern 串**：它们匹配 v11/v9 文件的既有内容（`写入路径 \`…v11.md\`` / `…v9.md\``），改成仓库内路径会让检查失去对象。**未获授权、不得随冻结**。
3. **文件开头的「唯一写入是本文件（`.peri/plans/`）」性质声明**：本轮构建期事实；正式交付提交后文件位于 `rev13-design/`，但该声明描述的是构建期写入路径，不构成命令依赖。**未获授权、不得随冻结**。
4. **把 §11.10.2 / §11.11.2 / §11.12.1 的旧判据整体重写为 v12 口径**：v11 的 §11.13 已把「历史判据对当前文件的读数」单列为 §11.14.2 的 C-11；重写会删除历史层。**未获授权、不得随冻结**。
5. **把 `/private/tmp/r84-rev13-design-verify*/report.md` 报告身份行改成仓库内路径**：报告确实在工作树外，身份行是事实记录；改路径会与 §1.1 的历史表不一致。**未获授权、不得随冻结**。
6. 本轮**无任何实现类提案**：不含 `check.py` / `selfcheck.py` / `rev12/legs/scripts/*` / 判据包的任何实现建议。

#### 11.14.6 四向量与计数（v8 / v9 / v10 / v11 / v12）

**§0.3 的 11 条真假向量**（逐条定义见 §11.13.2 的 C-3）：v8=`00011111111`、v9=`00011111100`、v10=`00011111100`、v11=`00011111100`、v12=`00011111100`。
其中 ①–③（头部三行）在 v8–v12 全为 0；④–⑨（5 处标题 + §0.4 的 A13-16 行）全为 1；⑩（§9.6 标题）与 ⑪（§7.0 / C-9 的自指）在 v8 为 1、v9 起为 0。

**自指字段的出现处数 / 行数**（口径 = `grep -o | wc -l` 计「处」、`grep -c` 计「行」；含检查行自身）：

| 字段 | 处 | 行 |
|---|---:|---:|
| `design_v8_` | 23 | 21 |
| `design_v9_` | 52 | 40 |
| `design_v10_` | 44 | 35 |
| `design_v11_` | 23 | 19 |
| `design_v12_` | 13 | 8 |

方法教训（ITEM-4）：`grep -c` 计**行**、`grep -o … | wc -l` 计**处**；一行可含多处时两者不等，设计里必须写明用的是哪一种。

#### 11.14.7 v12 未闭合 / 未测量项

1. **verify11 的 1 BLOCKER + 3 ITEM 在 v12 上全部 CLOSED**（复算命令与实际输出见 §11.14.3 的闭合表与 (1)…(4)）。**历史层的更正**：§11.13.7 第 1 条声称「verify10 的 7 条 ITEM 在 v11 上全部 CLOSED」——该声明对 v11 **不成立**（verify11-ITEM-3 实测修后检查对 v11 整文件返回 3），v12 保留原句并在此更正；v11 的 ITEM-3 由 v12 的字符类改写与整文件检查闭合（§11.14.3(1)）。
2. **未做实现级核验**（同 v10 / v11 的边界）：未运行 `rev12/` 的 `check.py`、`selfcheck.py`、Gate 0、任何 leg / campaign / 测量；「v12 的设计意图在实现后是否成立」不在本轮范围。
3. **未重新测量任何性能数字**：本轮无新测量，所有阈值、样本量、统计口径、`legs_order`、判决标签与 `NP-*` 条件逐字未动。
4. **自身哈希不内嵌**：`sha256` / 行数 / 字节数由交付回执给出；冻结时写入 `H-decisions.md` 与 `freeze.txt`（§7.0 / §6.4）。
5. **`/private/tmp/peri-r75/` 全程未读**（含明文密钥）。
6. **构建期验证口径**：本轮唯一写入是工作树外的临时副本（被 `.gitignore` 忽略）；全部机检在该副本上实跑，内容与本文件逐字节相同。交付提交后同一内容位于 `$D/rev13-design/rev13-criteria-amendments-design-v12.md`，§11.14.1 的前缀即指向该路径。

#### 11.14.8 v12 交付声明

- 写入路径：`$D/rev13-design/rev13-criteria-amendments-design-v12.md`（仓库内；构建期临时副本在工作树外、被 `.gitignore` 忽略）。
- 本轮回执给出本文件的 `sha256` / 行数 / 字节数；本文件**不内嵌自身哈希**（同 v7 / v8 / v9 / v10 / v11 的约定）。
- 声明：**未起栈 / 未测量 / 未构建**；**未改 `rev12/`、`rev12-run/`、`rev13-design/`（v1–v11）或任何既有证据的字节**；
  **未写 `__pycache__` / `*.pyc`**（所有 Python 均 `PYTHONDONTWRITEBYTECODE=1 python3 -B`）；**未做任何 git 写操作**；
  **未运行 `rev12/legs/scripts/plan.py`**、未跑 Gate 0、未跑 campaign；**未读 `/private/tmp/peri-r75/`**；
  **除本文件外未修改任何文件**。

## 本文件身份与交付声明

**为避免自指，本节不内嵌自身哈希**：交付回执给出本文件的 `sha256` / 行数 / 字节数；
冻结时把回执里的值写入 `H-decisions.md` 的「设计身份」条目（§7.0 的最后一项）与 `freeze.txt` 的第二段。

交付回执同时记录：写入路径 `$D/rev13-design/rev13-criteria-amendments-design-v12.md`、
**HEAD 只作参考记录（写稿时观测值见交付回执；非判据，复算不依赖它；
v4 曾把它写成「本轮 HEAD」并被 v4 核验报告 ITEM-6 判为不可复现）**，以及五项声明：
**未起栈 / 未测量 / 未改 `rev12` 与 `rev12-run` / 未写 `__pycache__` / 未构建**；
另加第六条：**未做任何 git 写操作**（无 commit / checkout / reset / stash）；
第七条：**未运行 `rev12/legs/scripts/plan.py`**（不覆盖冻结的 `legs/plan.txt`）、未跑 Gate 0、未跑 campaign；
第八条：**未修改被取代设计 v11 或任何既有文件**（v11、v10、v1–v9、十一份往次核验报告、`rev12/`、`rev12-run/` 的字节全部未动；
唯一的写操作是新建本文件）；第九条：**未读 `/private/tmp/peri-r75/`**（含明文密钥），临时文件只写
`/private/tmp/r84-v12-build/`（工作树与证据目录写入 **0**）。

---

### Critical Files for Implementation

> 路径相对 `docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/`；`rev13/` 由 rev12 派生。

- `rev13/checks/check.py`：有效视图 C1–C7 + G2.3b、G5.12、E13-4′、联合键、`frame` 诊断、PMI 的 P1/P1′、
  以及 T-B*/T-S*/T-PMI*/T-M1/T-D1 自测；BLOCKER-1/2/3 与 ITEM-1…8 的机检最终都落在这里。
- `rev13/checks/effective_sizes.json` 与 `rev13/checks/literal_consumers.json`：前者是 `m=480` 的唯一声明
  （1 个 override、`==480`、`derived_blocks==24`），后者是 `dedup_key="file:line"` 的唯一允许清单
  （基线 34/41、改动后 30/37、`must_disappear` 4/6、`per_file_token_multiset` 内容钉）。
- `rev13/legs/scripts/leglib.py` 与 `rev13/legs/scripts/gate0_b1.py`：`effective_b1()` 的唯一派生点（fail-closed）
  与 Gate 0-B1 producer（`SAMPLES, BLOCKS = leglib.effective_b1()`，24 块 / 23 停顿）。
- `rev13/scripts/selfcheck.py`：S21–S25（含 S21② 的 pair 集合相等 + 内容钉、S23③ 的连续子串与单一常量组、
  S24 的身份表一致性）。
- `rev13/criteria.json` 与 `rev13/H-decisions.md`：`revision_11` 的尾部追加（前 424,455 B 与 2422–2461 行零改动）
  与 §7.0 的全部条目（R13-1…R13-10 + A13-* + 双向披露）。
