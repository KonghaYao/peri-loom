# r84 rev12 — 仪器最小修复集与冻结流程修正（设计 **v7**）

- 性质：**设计文档（只读产出）**。本文档不修改任何项目文件、不起栈、不绑端口、不写 `rev8/`～`rev11-run/`、不改任何 git 索引/ref/tag。
- **被修订件（v6，本轮起点，只读，不覆盖；基线 = v6，`11089281…`）**：`/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r6.md`
  — 3,183 行 / 316,475 B / `sha256=11089281efa7489c93722b99c2753f91c6f5c7fa567b46bb2693d795cb7ec01a`
  （**本轮自行复算，一致**）。v7 以它为**字节基准** `cp` 后定点编辑；`diff -u` 的实测规模见 §11.1c
  （**hunk 数 / `-N` / `+M` 一律用 difflib 按内容统计，不用会漏计内容行的 `grep '^-'`**）。
- **v6 独立核验报告（本轮唯一权威缺陷清单，只读）**：`/private/tmp/r84-rev12-design-verify6/report.md`
  — 917 行 / 58,755 B / `sha256=eb5eee9d94a984135e4f02234b862f2998c2492844d19fac423b5eb73c2551ba`（本轮自行复算，一致）；
  首行 `VERDICT: FAIL` / `BLOCKERS: 1` / `READY_TO_IMPLEMENT: no` / `RELAXATIONS_FOUND: none` / `V_COVERAGE_GAP: yes`。
  唯一阻断 **B-1**：v6 §11.4 声称 `table_cell_mismatches=0` 而实测 **1**（`git status --porcelain | wc -l` 的管道留在
  表格单元格内、该行 6 格 vs 表头 5 格），而这条落在 **V25**（S18 的出口「V1–V25 全通过」）上；更糟的是文档自检路径
  仍指向 `-r5.md`，按 §11.2 原样执行**会打印 0**、正好把它掩盖。另有 6 条非阻断 **I-1…I-6**
  （陈旧自检路径与块计数、F-12 只改一处、`_guard_rows` 无 `reason`、`slot_layout_state` 类型容错过宽、
  `soap_lines`/docstring 命名、V18 #1–#18 未实测）。**v7 的逐条处置见 §11.1c。**
- 被修订件（v5，历史，只读，不覆盖）：`/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r5.md`
  — 2,940 行 / 283,925 B / `sha256=25793925c2945b12806d1c1f2467434504b7e1fbb1d5a9d6fd780f989e088a8e`。
- v5 独立核验报告（历史，只读；它是 **v6** 的权威清单，不得据此声称 v7 已修）：`/private/tmp/r84-rev12-design-verify5/report.md`
  — 848 行 / 51,570 B / `sha256=e248853eebab20d8e34c03bc0d631f52852355048c8dbd6cb97caf93eeda476c`；
  `VERDICT: FAIL`、`BLOCKERS: 1`（v6 已按它修）、`READY_TO_IMPLEMENT: no`、`RELAXATIONS_FOUND: none`、`V_COVERAGE_GAP: yes`。
- **被修订件（v4，只读）**：`/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r4.md`
  — 2,482 行 / 229,866 B / `sha256=f26e29353495d99916307be272879e6027caf1805753d1ae715dbe26484c8b4e`。
- **v4 核验报告（历史，只读，仅作背景，不得据此声称已修）**：`/private/tmp/r84-rev12-design-verify4/report.md`
  — 506 行 / 41,300 B / `sha256=331142cad7e78752fbd133756eb3d4d0d09a428e68f2195aa8109d8ca477bcbc`；
  `VERDICT: FAIL`、`BLOCKERS: 1`（**F-1**：V18 第 10 项仍到不了 exit 5）、`READY_TO_IMPLEMENT: no`、
  `RELAXATIONS_FOUND: none`；另有 6 条非阻断 F-2…F-7 与 3 处一致性小瑕 F-8/F-9/F-10。
- **被修订件（v3，只读，不覆盖）**：`/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r3.md`
  — 2,178 行 / 195,874 B / `sha256=b0a7eb969128092490cb29c6f8422f3f4282babc344fd17048d92c55c0c88d0d`。
- v3 核验报告（只读，历史）：`/private/tmp/r84-rev12-design-verify3/report.md`
  — 445 行 / 33,723 B / `sha256=6f8b871de1457228acd6479738adde45ed90dc23c49e2e67bf7b818c317d0a31`；
  `VERDICT: FAIL`、`BLOCKERS: 1`（B-6 的 V18 第 10 项）、`READY_TO_IMPLEMENT: no`、`RELAXATIONS_FOUND: none`。
- 被修订件（v2，只读，不覆盖）：`/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r2.md`
  — 1,396 行 / 142,967 B / `sha256=cf9f60fee44d00a1c6ebf996b517885b09847baa62961648763a69e580a4add0`。
- v1（已作废，仅追溯）：`/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design.md`
  — 954 行 / 75,209 B / `sha256=dbebbd6255d5dd1c7b9f03b95ca0516406fc3ca9c71ced2018976ae0501c5c5c`。
- v1 核验报告（只读）：`/private/tmp/r84-rev12-design-verify/report.md`
  — 596 行 / 42,292 B / `sha256=e7431caf1016a9af8f3a245b37cb98c011b90190b99a5a0f8213d03df49c7e31`。
- **v2 核验报告（本轮权威阻断清单，只读）**：`/private/tmp/r84-rev12-design-verify2/report.md`
  — 808 行 / 55,437 B / `sha256=25922f237bb9cd423ec595d8477b80f5bbfe8677f31c1ef247d7713ba596f8f3`；
  `VERDICT: FAIL`、`BLOCKERS: 6`（B-4…B-9）、`READY_TO_IMPLEMENT: no`。
- 分支 / worktree：`round/r84-construction` @ `/private/tmp/r84-construction/wt`（只读）。
- 证据根 `$D` = `docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`。
- 纪元：`r84-rev12`（revision 12），判据 `criteria_revision=10` / `criteria_version=r84-v10` **不变**。
- 冻结基准：`rev11/` 是唯一冻结基准；`rev11/freeze.json` 的 `package_commit=8da441ff68ef8ff67c11781dadcb93302d3e05a2`、
  `identity_frame=package`、`frozen_at_utc=2026-11-09T09:41:46Z`、`measurement_legs_at_freeze=0`（本轮实测）。
- 目的：让 rev12 的 84 腿 campaign 能在**不放松任何判据**的前提下产出**合法判决**
  （`PASS` / `FAIL` / `NOT_PROVEN` 三态之一 + `--json-out`），并能用 rev12 的 checker 重放 rev11 的 84 腿证据而结果仍然**不可合入**。

**v3 对 v2 的处置原则**

1. v2 已通过核验的内容**不回退**：B-1 的 `launcher_sha256` 左结合 64 行、B-2 的 `retention=FAIL` 独立复算、
   B-3 的变异矩阵差集验收，以及 RB-1…RB-5 的并入、13 项缺陷的要素结构、§8.0 逐字裁定、门 id 无碰撞、无新阈值字面量。
2. v2 核验报告的 **6 个新阻断（B-4…B-9）逐条真修**：不是改措辞，而是改期望值、改代码路径、改契约、改实施顺序、改账目语义。
3. v2 核验报告 §E-7/§E-8/§F 的非阻断项**全部落地**；`RELAXATIONS_FOUND` 的 4 项逐条给出「消除或穷举披露 + 不开启合入的机制 + 可执行断言」。
4. 任何「只收紧」的改动都在 §0.5 变更记录表登记；不允许把 FAIL 降级为 `NOT_PROVEN`、报告项或 SKIP 来换取通过。
5. 协调者裁定 R1–R4 **逐字节**保留在 §8.0（去掉 `> ` 后字符数 258 / 250 / 124 / 266），§8.1 为每条给出可执行断言。

**v5 对 v4 的处置原则（只改阻断与 6 条非阻断 + 由此必然的连带修改；不重写、不重排）**

1. **F-1（唯一阻断）真修**：v4 的 D3 只加固 `evaluate_campaign` 的六个门块，而 **`g3_data` 在 `:4742` 先跑**
   （早于 `evaluate_campaign :4745`、早于 `gate_mapping :4747`、早于 `_write_json_out :6744`）。
   v4 自己的 D6 又删掉了 `g3_data` 的早退，于是 `:1877 x1s_tp_arm` 与 `:1903 first/float(last)` 成为新的崩点，
   期望的 exit 5 落空。v5 **逐点加固 `g3_data` 及其被调用者的全部未保护崩点**（§1.D3.6 的 14 行清单），
   并**保留 D6**；实测结论：同一份 84 腿证据，v4 形态 exit 2 + 无 JSON，v5 形态 exit 1 + `VERDICT: FAIL` + JSON。
2. **F-2**：`G6.18` 改在 `evaluate_campaign` **之后**发射（v4 放在 `g6_data` 里等于永久 PASS）。
3. **F-3**：把"exit 6 不可达"**限定到自洽证据**；v5 实测 `gate_mapping(("PENDING_RERUN",[]), [], [])` 会原样透传它。
4. **F-5**：断言形式改为 `exit == EXIT_BY_SEMANTICS[report["exit_semantics"]]`（`EXIT_BY_SEMANTICS[verdict]` 对 NO_LEGS 行不成立）。
5. **F-4 / F-6 / F-7**：§5.1 行数改 15→16（新增 `T48c`）；§2.0 补 `EXIT_BY_SEMANTICS` / `exit_semantics` /
   `slot_layout_state` / `_guard_rows` / `_finite_ratio` / `g2_17` 与两个提取出来的块函数；`_guard_gate` 与
   `_guard_rows` **re-raise `CheckerError`**（坏 checker 仍 exit 2）。
6. **F-8 / F-9 / F-10**：V18 的轴定义补第 4 类（"腿在、零 timed 样本"）；§6.1 S6 动作列补 `write_gate0_frame`；
   §0.5b 补记 V18 第 8/11 项的标签变更。
7. **不退化**：v4 已被核验成立的部分（H 编号、依赖图 26 边、84 腿普查、§4.1 30 行、R1–R4 逐字节、112 锚点、
   0 表格管道、13 段 7 要素、G6.17 作用域更正）**一个字节不动**，并在 §10 重新实测。

**v4 对 v3 的处置原则（历史，保持不变）**

1. **B-6（v3 核验的唯一阻断）**：v3 §5.3 的 V18 第 10 项断言「`soak` 零样本 + 一条 `rerun_index=0` 的 VOID 腿 ⇒ `PENDING_RERUN` ⇒ exit 6」**不成立**。
   本轮从 `check.py` 复现了完整路径，并进一步证明 **exit 6 在 rev12 的仪器里不可达**（§5.3.1 的四步证明 P1–P4 + V18 第 10 项的零样本反例 + §5.3.1 的有样本判定性构造）。
   处置：常量与投影保留（`EXIT_BY_SEMANTICS["PENDING_RERUN"] = 6` 仍是总函数的一部分），但**在契约里声明不可达**，V18 的被断言并集改为可证成的 `{1,2,3,5}`。
   **这是设计阶段更正一条不成立的内部断言，不是放宽**：没有改任何阈值、样本量、统计口径、`legs_order` 语义、`retry_rule`、门的严重度或 `merge_permitted` 的取值（逐项声明见 §0.5b 与 §5.3.1(P6)）。
2. **H 裁决编号**：v3 保留 H-21（正确），但 §3.2/§3.3 用既有的 H-19/H-20 命名两条新裁决，且 H-24…H-26 从未定义。
   本轮把新裁决改为**唯一连续**的 H-22…H-26（§3 开头的清单），H-1…H-21 原样继承、不重编号、不改语义。
3. **S10 依赖边**：v3 §1.N2.3 的「同一生产者函数」若指 S12 才创建的 `gate0_x1.py`/`gate0_b1.py` 就成环。
   本轮把该函数**点名**为 `legs/scripts/leglib.py:write_gate0_frame()`（随 S6 / commit #5 引入），并给出**全部依赖边的 from → to 表**（§6.1.1）供机械复核。
4. **不退化**：v3 已被核验为真修的 5 项（B-4/B-5/B-7/B-8/B-9）逐字保留；R1–R4 仍逐字节；结构不变量（13 段 × 7 要素、§4.1 恰 30 行、表格单元格 0 错位、全部 `file:line` 锚点）全部保持并重新实测。

写作规范：所有 `文件:行` 引用均为本轮在 rev11 冻结包上**实际读取复核**过的位置；
复核命令只读、`PYTHONDONTWRITEBYTECODE=1 python3 -B`；`rev11/`、`rev11-run/` 下 `__pycache__`/`.pyc` = 0。

---

## §0 目标、不变量、成功判据与**变更记录**

### 0.1 目标（按优先级，沿用 v1/v2）

1. **可判决**：无论输入是什么（零样本、字段缺失、证据被篡改、判据文件被动、legs 为空、`--json-out` 路径非法），
   checker 都必须以三态之一结束并写出 `--json-out`（或显式声明拒绝写并留痕）；不得出现「exit 1 且无 `VERDICT:` 行」。
2. **可生产**：冻结生产者必须能为任意腿集产出 `legs/perf-results.json` / `retention.json` / `summary.md`，
   并完成 `r84-campaign:` 提交（含零样本腿）。
3. **不放松**：`criteria.json` 与 `thresholds.json` 逐字节不变；任何门都不得因本轮改动而从 FAIL / NOT_PROVEN 变成 PASS。
4. **可归因**：每个新行为都有「观测 → 根因 → 修复 → 验证」四元组；任何与 rev11 checker 的行为差异必须**穷举列出**（§4.5）。

### 0.2 硬不变量（本轮出现任何违反即停止实施）

| ID | 不变量 | 当前值 / 校验方式 |
|---|---|---|
| I1 | `criteria.json` 逐字节等于 rev11 | `sha256=f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff`、7,357 行、432,839 B（本轮 `shasum -a 256` 复核一致） |
| I2 | `thresholds.json` 逐字节等于 rev11（含 `checks/thresholds.json` 副本） | `sha256=bf17e9a532b780fc58fd63fb8596c5b2e47cf7b7730bd827dc29c5856df7655e`、726 行、26,162 B |
| I3 | `legs/plan.txt` 逐字节不变 | `sha256=d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1`、**86 行**（84 条腿 + 2 行注释）、3,663 B、25000–25083、**A 臂 8 条**（实测 `Counter({'C':38,'F':38,'A':8})`） |
| I4 | `check.py` 逐字节等于 rev11 基线（rev12 的改动只发生在 rev12 副本） | `sha256=05c1393634d060937a61a14e90a157a1bdec8db4fb75b4ad9518872db476d5f3`、6,763 行、340,168 B（本轮实测） |
| I5 | `second_impl.py` 逐字节等于 rev11 | `sha256=591ff6443cf2fb839ba377efd410f3f6fd03da8d418558840410ec7c5d74e76f`、482 行、17,846 B（本轮实测） |
| I6 | `thresholds.json` 的 40 个阈值深度不变 | `checks/check.py` G1.6/G1.7 + `--self-check-mutation` |
| I7 | 样本量不变（F1/L1 125、B1 60、H1 20、W1 20、X1L 50×4、X1S 4000 raw/3200 timed） | `thresholds.json.derived_limits.timed_samples_per_leg` |
| I8 | 统计口径不变（tm10 0.10 截尾、线性百分位、cluster bootstrap 2000/seed 20261108、Fisher 尾检验） | `--crosscheck` + `--self-check-mutation` |
| I9 | `legs_order` 语义不变（每 `(scenario, arm, round)` 单元 index 1..n 连续） | G2.11 / G2.12 |
| I10 | Gate 0 只作用于 C 臂、只能推向 NOT_PROVEN、不得覆盖已成立的 FAIL | `performance.gate0_x1_instrument.asymmetry_note` |
| I11 | 三态 + `PENDING_RERUN`；`MERGE_ALLOWED` 与退出码读同一来源 | `check.py:4760-4766 merge_permitted`、`:6745-6751` |
| I12 | 任何 `void` 重跑都同参数、同顺序、新栈新卷、上限 2 次 | `performance.rerun_layout.budget`（`max_reruns_per_slot=2`、`max_attempts_per_slot=3`） |
| I13 | 冻结流程三段提交、两段 `git diff --name-only` 各恰好 3 路径 | 本轮实测：`7f27eb95..8da441ff` 与 `8da441ff..9adaf113` 均为 `{MANIFEST.sha256, freeze.json, freeze.txt}` |
| I14 | `rev8/`、`rev9/`、`rev9-run/`、`rev10/`、`rev10-run/`、`rev11/`、`rev11-run/`、`deviations.md`、两份 `round-r84-*.md` 只读 | 实施前后 `git diff --quiet`；`rev9/legs/` 下 75 个未跟踪文件（13 个目录）**禁止 `git add -A` / `git clean -fd`** |
| **I15** | **R1**：`gate0/real-bodies/**` 按字节继承 rev10，不重采、不覆盖；`source_epoch: r84-rev10` 显式声明；逐文件 sha 由门校验 | `G1.15`（§2.2）；继承件 7 个文件的 sha 见 §2.2 表；**`source_package_commit` 必须是 rev10 的 `ed9695f4fc28f7824430f21f405dcbcb7bb852f7`**（不是 rev11 的 `8da441ff…`） |
| **I16** | **R2**：作废尝试**只出 `r84-void:` 提交、不写 LEDGER 行**；LEDGER 行只在终局尝试写一次；`rerun_index`/`void_attempts` 在行内 | `G6.20` + `G6.15` + `G6.14`（§3.1/§3.2） |
| **I17** | **R3**：`G2.15` 下界只用停顿时间 `(blocks-1)*block_pause_seconds`（现算），**不加入测量时间** | `G2.15`（§1.D10(d)） |
| **I18** | **R4**：槽位耗尽**永不得记为 PASS 或 `accepted`**；受影响检查记 `NOT_PROVEN(NP-VOID)`；最终判决走**有序** `gate_mapping`（硬 FAIL 优先于 NP-VOID）；两路都 `merge_allowed: false` | `G2.17` + `T42`/`T43` + `N26`（§3.6） |
| **I19** | **槽位账目唯一读法**：`rerun_index ∈ {0,1,2}` 是**终局尝试**的下标；`void_attempts` 只列**被归档的重跑尝试**，`len(void_attempts) == rerun_index`；`void/attempt-k` 只存在 `k=0..rerun_index-1`；终局尝试留在顶层 | `G6.15`（`check.py:3294-3296`）+ `G6.20`（`k ∈ 0..rerun_index-1`）+ `ledger.rows` 的 `raw_sha256`（`check.py:3241-3245`）+ `slot_exhausted`（§3.6） |

### 0.3 「什么算成功」

- **S-A**：rev12 冻结包上 `python3 -B checks/check.py --legs legs --criteria criteria.json --quiet --json-out <tmp>`
  在**任意**输入下都打印**恰好一行** `GATES:` + **恰好一行** `VERDICT:` + **恰好一行** `MERGE_ALLOWED:` +
  **恰好一行** `EXIT_SEMANTICS:`，且 `exit == EXIT_BY_SEMANTICS[report["exit_semantics"]]`（§0.4 表）。
  **v6 把「任意」实例化成一个可执行的全集**（v5 的教训：把「任意」留在文字里，B-1 就是从这里进来的）：
  §1.D3.6 的 **22 行崩点** + §5.3 的 **25 项 V18 矩阵** + `T48c`/`T48d`。其中 v6 新增的六类形状是
  ①`meta.rerun_index="abc"`、②`meta.status={"x":1}`、③`leg.txt` 的 `round: abc`、
  ④`legs/perf-results.json` 非法 JSON（B-1 的四个实测夹具）、⑤`meta.json` 不可解析、⑥`raw.jsonl` 不可解析。
  **唯一的例外是 `--json-out`，不是判决行**：`Sources` 加载失败与两条模块级守卫（码 2）同样打印四行，
  但按 §0.4 的既有语义**不写 JSON**；其余全部路径都必须写出可解析的 `--json-out`。
  **负向对照（必须随实现提交，不许只写在文档里）**：每一处兜底都落到既有 FAIL/NP 分支；
  `T48c` 断言兜底路径 `VERDICT != PASS` 且 `merge_allowed is false`；`T48d` 断言四条终端路径各打印四行。
- **S-B**：用 rev12 checker 重放 rev11 的 84 腿证据 → 标签 ∈ {`FAIL`, `NOT_PROVEN(...)`}、`MERGE_ALLOWED: false`，
  且与 §4.1 预先登记的期望表**逐行一致**（任何向 PASS 漂移的差异 = 硬性拒绝）。
- **S-C**：rev12 自己的 84 腿 campaign 跑完后（无论候选快慢）产出 `GATES`/`VERDICT`/`MERGE_ALLOWED` + `legs/perf-results.json`，
  `G6.17` 与 `G2.10`/`G2.15`/`G2.16`/`G2.17`/`G6.19`/`G6.20` 与 `G1.13`/`G1.14`/`G1.15` 可求值（非 NP-INSTRUMENT）。
- **S-D（B-3）**：变异矩阵的**差集**成立：`E0 ⊆ E1`、`card(E1 \ E0) == 12`、`E0 \ E1 == ∅` 即终止；
  **判决不看总数**（§4.3.3）。
- **S-E（B-7）**：实施顺序**无环**：每个 S 步骤的输入都在其之前产出；S1 的预登记提交出现在 §6.2 提交切分表（§6.1/§6.2）。
- **S-F（B-9）**：槽位耗尽的可执行构造同时满足 `G6.14`/`G6.15`/`G6.20`/`G2.17`，且 `T42`/`T43`/`N26` 证明
  「耗尽槽位不可能产出 accepted/PASS」（§3.6）。

### 0.4 标签与退出码（**完整契约 0/1/2/3/4/5/6；6 只在"非自洽证据"下可达**）

**哪个码由哪个条件发出**（`exit` 不是独立判决源：`main()` 从**同一个** `report` 对象派生
`VERDICT:`、`MERGE_ALLOWED:`、`EXIT_SEMANTICS:` 与退出码；投影函数 `EXIT_BY_SEMANTICS` 是**总函数**）

| 码 | 发出条件（唯一投影源 `report["exit_semantics"]`） | rev11 现行 | 代码锚点 |
|---|---|---|---|
| **0** | `report["merge_allowed"] is True` ⇔ 最终标签 `PASS` 且 `reasons == []` | 0 | `check.py:4760-4766`（`merge_permitted`）；`:6750`（rev11 的投影点） |
| **1** | 最终标签 `FAIL`（任一 G5 FAIL 或任一性能门 FAIL，永不改写） | 1 | `check.py:4818-4823`（`gate_mapping` 第 (1) 步） |
| **2** | `CHECKER_ERROR`：`Sources` 加载失败（`:6613-6619`）／`G4` FAIL（`:4812-4816` 的 `CheckerError`）／**模块级 `except Exception`**（`:6757-6763` 现状只捕获 `CheckerError`，rev12 按 §1.D3 增加通用分支，仍打印 `VERDICT: CHECKER_ERROR` 并返回 2，且不向 stdout 打 traceback；**v6（F-6/S-A）**：三条 CHECKER_ERROR 终端路径（`Sources` 失败 + 两条模块级守卫）都打印 §0.3 的四行，`--json-out` 仍按本节语义不写） | 2 | `:6613-6619`、`:6757-6763` |
| **3** | `NO_LEGS`：`legs/` 为空**或目录不存在**（`discover_legs` 返回 `[]`）⇒ `if not data` | 3 | `:6719-6730` |
| **4** | `DRIFT`：仅 `--legacy-r83` 的漂移分支 | 4 | `:6668`（`return EXIT_DRIFT`） |
| **5** | `NOT_PROVEN(NP-*)`：任一 NOT_PROVEN／门不可求值／证据链 FAIL 折叠 | 1 | `:4833`（第 (2) 步 `NP-VOID`）、`:4861-4862`（第 (5) 步按 `reason_priority` 归约） |
| **6** | `PENDING_RERUN`：**自洽证据下不可达**（**H-26**；证明见 §5.3.1）。该节 P1–P7 给出条件命题与实测：v5 实测 `gate_mapping(("PENDING_RERUN",[]), [], [])` 会**原样透传**它，所以可达性只在"其余检查行全 PASS 且 `G2.17` 判 `accepted`"时成立（§7.2 U8） | 1 | 唯一赋值点 `:2000`；常量保留在总投影里：`EXIT_BY_SEMANTICS["PENDING_RERUN"] = 6` |

- **0 是唯一「可合入」退出码**；5/6 只为让三态可机器区分，**不改变任何门的标签**。
- `EXIT_SEMANTICS` ∈ {`PASS`, `FAIL`, `NOT_PROVEN`, `PENDING_RERUN`, `CHECKER_ERROR`, `NO_LEGS`, `DRIFT`}；
  7 个语义**都有码**（投影是总函数），即使 `PENDING_RERUN` 在自洽证据下会被 `G2.17` 折叠（§5.3.1）。
- 判决的权威接口是 `VERDICT:` 行与 `--json-out.{verdict, merge_allowed, exit_semantics}`；退出码只是投影。
- `merge_permitted()` 对 `NOT_PROVEN`、`PENDING_RERUN`、`CHECKER_ERROR`、`NO_LEGS`、`DRIFT` 一律返回 False（现状 + 新状态）。
- **6 的可达性（v5 收紧表述，修 F-3）**：见 §5.3.1 的 P1–P7。**在自洽证据下**（腿的 `meta.status` 是它自己
  raw 记录的 roll-up）`PENDING_RERUN` 到不了最终标签：门级确实能产出（本轮实测
  `phase_b(src,"soak",1,{"rerun_pending":True}).label == "PENDING_RERUN"`），但同一份证据里 `G2.17` 的
  `void_pending` FAIL 会在 `gate_mapping` 第 (2) 步先折叠成 `NOT_PROVEN(NP-VOID)`（本轮实测
  `gate_mapping(("PENDING_RERUN",[]), [], [bad("G2.17",…)])` → `('NOT_PROVEN',['NP-VOID'])`），因此 exit 5。
  **v5 实测的例外**：`gate_mapping(("PENDING_RERUN",[]), [], [])`（所有行 PASS）走到第 (6) 步**原样返回**
  `PENDING_RERUN` ⇒ 只要有一份证据让 `G2.17` 判 `accepted` 而其余行全 PASS，exit 6 就是可达的（§7.2 U8）。
  所以 v5 **不再声称"6 不可达"**，只声称"在自洽证据 + `G2.17` 现算下不可达"，V18b 断言的是**折叠**而不是"造不出来"。
  V18 被断言的并集仍是 **`{1,2,3,5}`**（**不含 6**），并要求 **6 ∉ 并集** 作为正向断言。
- 5/6 的**消费者举证（v3 已改正 v2 的措辞）**：
  1. `r84_campaign.py:288-294` 判的是 **`legs/scripts/resource_check.py`** 的返回码（`subprocess.run([sys.executable, ... "resource_check.py"])`）；
     `run_campaign.sh:38` 同（`gate=$(python3 "$SCRIPTS/resource_check.py")`）。
  2. `r84_campaign.py` 与 `run_campaign.sh` **都不调用** campaign checker（`rev11/checks/check.py`）；
     `checks/checks.sh:3` 的「PASS/FAIL is decided solely by the exit code of `check.py <ID>`」指的是 **`$D/checks/check.py`**
     （4,629 行 / 225,579 B / `f42d6f4f…` 的 identity/pins checker，按 `<ID>` 参数运行），不是 campaign checker。
  3. **仓库内没有 campaign checker 的退出码消费者**；仓库外的调用方由执行者在 **S0**（只读基线步骤）逐一列出（`$D/rev12-run/exit-code-consumers.md`，
     无条目时写 `none found in-repo`）。任何把「`==1`」硬编码成 FAIL 的外部消费者必须改为读 `VERDICT:`/JSON；
     否则 5/6 会被误读。**这是契约变更，不是门放宽**：0/1/2/3/4 的语义逐字不变。
  4. `V16` 只断言「判决行存在 + 退出码与 `--json-out.verdict` 自洽」，不断言任何外部兼容性。
  5. `V18` 的 **25** 个输入逐项给出**期望标签、期望退出码与证明它的 `check.py` 锚点**，断言形式统一为
     **`exit == EXIT_BY_SEMANTICS[report["exit_semantics"]]`**（v5 更正 v4 的 `EXIT_BY_SEMANTICS[verdict]`，见 F-5：
     第 19/20 项打印的 `VERDICT: NOT_PROVEN(NP-NOT-RUN)` 不是投影的键，投影的输入只有 `report["exit_semantics"]`
     的 7 个取值）；并集 == `{1,2,3,5}` 且 **6 ∉ 并集**（§5.3.1）。

### 0.5 变更记录表（v2 位置 → v3 位置 → 改了什么 → 依据 → 为什么不是放宽）

> 「依据」列用 `B-4`…`B-9` 指 v2 核验报告的 6 个新阻断；`E-7`/`E-8`/`F-3`/`F-4` 指该报告章节；
> `NB-n` 指 v1 核验报告「§11 不一致清单」；`RB-n` 指 v2 自己的「本轮复核新发现」。

| # | v2 位置 | v3 位置 | 改了什么 | 依据 | 为什么不是放宽 |
|---|---|---|---|---|---|
| 1 | §4.1 第 7 行 `G2.17 PASS` | §4.1 第 7 行 **`G2.17 FAIL`** + §3.6 分类规则 | 按真实证据重写：84 腿是 **60 OK / 16 VOID / 8 FAIL**；16 条 VOID 腿在顶层、`rerun_index=0`、`void_attempts=[]`、无 `void/attempt-k`，属 `void_pending`，违反 `slot_layout.void` + `immediate_rerun` ⇒ G2.17 FAIL | **B-4** | 只把 PASS 改成 FAIL；G2.17 的六条断言只增加 FAIL 条件 |
| 2 | §4.1 第 9 行 `G3.8,G3.9 NOT_PROVEN` | §4.1 第 9 行 **`G3.8 FAIL` / `G3.9 NOT_PROVEN(NP-INSTRUMENT)`** + §1.D6 | D6 的 `declared={}` 使 G3.8 继续运行；X1S 16 腿存在，`_declared({},…)` 返回 `(None,None)` ⇒ `bad_x` 非空 ⇒ G3.8 FAIL；G3.9 在 `gates={}` 时 NP | **B-5** | 只把 NP 改成 FAIL；G3.8 新增 FAIL 行 |
| 3 | §0.4 + V18 `exit ∈ {1,5,6}` | §0.4 完整表 + §5.3 V18 逐项表 + §5.3.1 | 退出码契约覆盖 **0/1/2/3/4/5/6**；V18 的 **25** 个输入逐项给期望标签/退出码/**代码锚点**（v5 的 21 项 + v6 的四项 B-1 形状）；`legs/` 空/不存在走 3，`criteria.json` 不可解析走 2；**v4 更正：6 不可达，并集为 `{1,2,3,5}`** | **B-6** | 0/1/2/3/4 语义不变；5/6 只是新增可区分状态，`merge_permitted` 对二者均为 False；去掉 6 是删掉一个**造不出来的**状态，不是让任何门变宽 |
| 4 | §6.1 S0b/S4/S5/S6 循环依赖；§6.2 缺 S1 提交 | §6.1 S0–S19 无环步骤表 + §6.2 提交切分表 | `--list` 提前到 S2（先于 S3 基线捕获）；新门/`--frame` 在 S4–S5；T42–T48/12 条变异在 S5；负向对照在 S11；干跑生成器在 S10；**S1 预登记提交**列为第 1 条提交 | **B-7** | 只改顺序与产物依赖，不改任何判据/阈值/样本量 |
| 5 | §1.N2.5 `leglib.write_leg_txt()` | §1.N2.5 + §2.0 新增交付物表 | 改为真实锚点 **`legrun.py:685` 的内联 `write_text` 列表**；不再引用不存在的函数 | **B-8** | 只改引用与实现锚点 |
| 6 | S2 出口 `legs/scripts/tests/test_producer.py` | §2.0 + §5.1 T36 + §6 S6 | 明确列为**新增文件**并给完整规格（unittest、键集/单行/pacing/rerun 四组断言） | **B-8** | 新增测试只增加覆盖 |
| 7 | N2.5(i) `legs/scripts/tests/fixtures/real-leg-schema.json` | §2.0 + §1.N2.5 | 明确列为**新增文件**：从 rev11 真实腿 `f1-json-pipeline-c-r1-1/leg.txt` 派生的 36 键快照 + 源文件 sha256 | **B-8** | 新增夹具，不改判据 |
| 8 | §4.4 `checks/fixtures/inject_rev12.py`「增补 9 条」 | §4.4 + §2.0 | 明确列为**新增文件**：`import inject_rev10` 复用既有 17 条，新增 N18–N26；`--list` 输出 26 条 | **B-8** | 只在 dry-run 树上注入，不改冻结证据 |
| 9 | §3.2/§3.6 `len(void_attempts)==3` 与 `rerun_index==2` 冲突 | §3.1–§3.6 + §0.2 I19 | 统一账目：`rerun_index` 是**终局尝试**下标；`void_attempts` 只列被归档的重跑尝试，`len == rerun_index`；`void/attempt-0..r-1`；终局尝试留顶层 | **B-9** | 与 `G6.15`/`G6.20`/`ledger.rows` 的既有条文一致；不新增状态 |
| 10 | §3.4 伪码 `k < 2` 时移动、第三次 VOID 不产出 §3.6 构造 | §3.4 伪码 | 第三次 VOID 作为**终局尝试**留在顶层并置 `slot_exhausted=true`；只归档 k=0,1；**不创建 `void/attempt-2`** | **B-9** | 修正不可执行构造；不放松耗尽语义 |
| 11 | N26「把占位目录改成 `status: ok`」 | §4.4 N26a/N26b/N26c | 改为三个可执行负向对照：`slot_exhausted=false`、多出 `void/attempt-2`、删除终局 `raw.jsonl`；三者都断言 `slot_layout_state != accepted` 且 `VERDICT != PASS` | **B-9** | 负向对照只增加 FAIL |
| 12 | `diag_gates.out` 5 个门行号 28/33/27/29/34 | §4.1 第 24–28 行 | 改为实测 **32（concurrency_x1）/ 36（soak）/ 34（non_inferiority_latency）/ 33（non_inferiority_h1）/ 37（write_w1）** | E-7 / F-3 | 只改引用 |
| 13 | D13 的 `diag_gates.out:29` | §1.D13 | 改为 `:33`（`gate non_inferiority_h1 = NOT_PROVEN ['NP-INSTRUMENT']`） | E-7 | 只改引用 |
| 14 | §4.1 第 11 行 `meta.metrics_after == {}` | §4.1 第 11 行 | 改为**键缺失**（8/84 腿 `"metrics_after" not in meta`），`metrics.json.after=null` | E-7 | 只改事实描述 |
| 15 | §2.2 `INHERITANCE.json.source_package_commit=8da441ff…` | §2.2 | 改为 rev10 的 **`ed9695f4fc28f7824430f21f405dcbcb7bb852f7`**；并把它加入 `G1.15(b)` 校验 | E-7 / D5 | 只改 provenance 并新增一条校验 |
| 16 | §2.1 RB-6「`6937dac1` 不是 HEAD 祖先」 | §2.1 | 改为「`6937dac1` **是** HEAD 祖先（rc=0）；`9adaf113` 也是祖先且更晚（17:49 > 17:43）；以 `9adaf113` + `f86c740d…` 为准」 | E-7 / D4 | 只改事实与引用方向 |
| 17 | §1.D13/§1.N4/§6.2 的 H-21/H-22 | §1.N4、§1.D13、§6.2、§7、**§3 开头的 H 编号清单** | 既有 H-21 是「drivers 入门禁」，**不动**；新增裁决编号改为 **H-22…H-26**（v3 只写了这句，实际仍用 H-19/H-20 且 H-24…H-26 未定义；**v4 逐条落实**：H-22=§3.2 不动点、H-23=§3.3 不动点、H-24=§1.N1、H-25=§1.N4、H-26=§0.4） | E-7 / D2 | 只改编号；H-1…H-21 的编号与语义逐字不变 |
| 18 | §4.5 未列 D7 的 G5.3 单行 FAIL→PASS | §4.5 第 13 行 | **消除该变化**：异常路径的 `metrics_after` 只作诊断记录，`G5.3` 在 `metrics_after_stage=="exception"` 时仍判 FAIL；§4.5 显式登记「无标签变化」 | E-7 / D3 | 消除 FAIL→PASS，改为更严 |
| 19 | 两处未转义的表格管道（`E1\E0` 的绝对值写法、`gate soak` 诊断行） | §4.3.3、§4.1 第 25 行 | 前者改为 `card(E1 \ E0) == 12`；后者把完整诊断行放入 fenced code block，表格单元格不再含管道字符 | E-7 / D3 | 只改排版，不改语义 |
| 20 | §1.D13 门级 `FAIL → NOT_PROVEN(NP-INSTRUMENT)` | §1.D13 | **消除标签变化**：不新增 fail/void 条件；`harness_exception` 不被 checker 读取；门的 NP 来自**样本缺失**的既有路径（`arm_latency_metrics` 空池 → `_simple` 兜底 NP / `missing_fields` → B5 NP）；与 rev11 的 H1 门标签一致 | RELAXATIONS | 不把 FAIL 降级；v1 的「第 4 条 fail 条件」不实现 |
| 21 | §1.D7 崩溃且归零时 G5.3 单行 `FAIL → PASS` | §1.D7 | **消除**：异常路径快照写入 `metrics_after_stage="exception"`；G5.3 对该 stage 判 **FAIL**（与 rev11 同标签）；正常路径不变 | RELAXATIONS | 消除 FAIL→PASS |
| 22 | §1.D11 `G1.13` 在 dryrun 帧的跳过分支 | §1.D11 + §5.3 V20 | **消除跳过**：`dryrun` 帧要求 `synthetic==true` + 形状合法；`package` 帧要求 `synthetic==false` + sha 与 pin 一致；`replay` 帧按 `_gate0-x1` 缺失判 FAIL（§4.1 第 21 行） | RELAXATIONS | 帧感知断言，不是跳过 |
| 23 | §2.2 `G1.15(b)(c)` 在 replay 帧的跳过分支 | §2.2 | **删除跳过标签**：`(b)(c)` 的谓词限定为「声明继承的包」；replay 主体不声明继承 ⇒ 该子断言**不适用**（`scope=package`），报告行写 `INHERITANCE: absent (no claim)`，不改变行状态；`package` 帧缺 `INHERITANCE.json` 仍 **FAIL** | RELAXATIONS | 新门的作用域限定；不会把任何既有 FAIL 变 PASS；replay 强制 `MERGE_ALLOWED:false` |
| 24 | §0.4 退出码 5/6 新契约 | §0.4 + §4.5 第 19 行 | **穷举披露**：0/1/2/3/4 不变；5/6 仅 NP/PENDING_RERUN；`merge_permitted` 对二者 False；`exit-code-consumers.md` 枚举；V18 逐项断言 | RELAXATIONS | 契约变化不等于门放宽；任何 5/6 都不可合入 |
| 25 | §5.1「T1–T41」表述 | §5.1 | 明确「T1–T35 保留 + T33 扩展 + T36–T48 新增」；新增 T47（账目）、T48（退出码） | E-8 / D3 | 覆盖只增不减 |
| 26 | §5.3 V1–V22 | §5.3 | 新增 **V23**（无环产物顺序）、**V24**（新增交付物存在）、**V25**（文档卫生：无未转义表格管道、无禁用残留） | B-7 / B-8 | 只增验证 |
| 27 | §4.3.3 `--list` TSV 重定向到 `.json` | §4.3.3 | `--list --format jsonl` 输出 JSONL（每行一个对象），基线/事后/差集文件都是可解析 JSON | F-4 | 只改输出格式 |
| 28 | §4.3.3 `E1\E0` 的绝对值写法 | §4.3.3 | 改为 `card(E1 \ E0) == 12`（避免表格管道） | F-4 | 只改排版 |
| 29 | §6.3 第 16 条对 `…-r2.md` 自检 | §6.3 第 16 条 | 改为对 `…-r3.md`（本文档）自检；输出落 `$D/rev12-run/design-selfcheck.txt` | F-4 | 只改路径 |
| 30 | §6.3 第 17 条扫描 `_gate0-*`（无 `leg.txt`） | §6.3 第 17 条 | 扫描器明确跳过 `_gate0-*`/`_prior-epoch-*`/`scripts`（无 `leg.txt` 的目录） | F-4 | 只改扫描规则 |
| 31 | §1.D3 `_guard_gate` 未在 rev11 中存在 | §1.D3 + §2.0 | 明确 `_guard_gate` 是**新增 helper**，给出完整签名/语义/6 个门调用点；`instrument_errors` 是新报告字段 | B-8 邻接 | 新增只增加 NP/FAIL 条件 |
| 32 | §1.N2.4「键集合 == `leglib.write_leg_txt()` 输出」 | §1.N2.4 | 改为「键集合 == `legrun.py:685` 的内联列表 + `real-leg-schema.json` 快照」；每键唯一、行数==键数 | B-8 | 只改锚点 |
| 33 | §0.7「6 要素」+ D8 的 `**修复（…）**` 前缀不一致 | §0.7 | 13 段统一使用 7 个**逐字**标记：`**位置**`/`**根因**`/`**修复**`/`**为什么不放松**`/`**验证**`/`**影响面**`/`**判据依据**`；自检改为 exact-match | D1 | 只改自检口径 |
| 34 | §2.2「这 7 个文件只被一行 manifest sha 保护」 | §2.2 | 改为 **`MANIFEST.sha256:30-36` 七行、每文件一行** | D5 | 只改事实 |
| 35 | §6.1 S0 的「五个 sha 与 §0.2 一致」无对照表 | §0.2 I1–I5 + §6.1 S0 | §0.2 给出五个基线文件的完整 sha/行数/字节；S0 逐项对照 | F-1 | 只补可执行对照 |
| 36 | §6.2 提交顺序与 S 步骤不一致 | §6.2 | 提交表按 S 顺序排列；S1 预登记为第 1 条；S0/S3/S11/S17/S18/S19 为只读/产物步骤，不产生提交 | F-2 | 只改切分，不改内容 |

### 0.5b v3 → v4 变更记录（v4 当时记 4 条：3 条必修 + 1 条由此必然的红线更正；**v5 按核验 F-10 补记第 5 条**）

| # | v3 位置 | v4 位置 | 改了什么 | 依据 | 为什么不是放宽 |
|---|---|---|---|---|---|
| 1 | §5.3 V18 第 10 项「`soak` 零样本 + 一条 `rerun_index=0` 的 VOID 腿 ⇒ `PENDING_RERUN` ⇒ 6」；V18 判定「并集 == `{1,2,3,5,6}`」；§0.4 表把 `PENDING_RERUN → 6` 写成可达；§7.3 红线「并集不含 6 ⇒ 终止」 | §5.3 V18 第 10 项（**soak 零样本 + 一条 `rerun_index=0` 的 VOID 腿** ⇒ `NOT_PROVEN(NP-VOID)` ⇒ exit 5）+ §5.3.1（四步不可达证明 + 判定性构造：**soak 有样本** + 同一 VOID 腿 ⇒ 门级 `PENDING_RERUN`、最终 `NP-VOID` ⇒ 5）+ §0.4（「哪个码由哪个条件发出」表 + 不可达声明）+ §4.5 第 19 行 + §6.3 第 9/22 条 + §7.3（红线改绑到证成集合 + 新增「`PENDING_RERUN` 作最终标签 ⇒ 终止」） | 第 10 项的期望标签/退出码改为 `NOT_PROVEN(NP-VOID)` ⇒ 5；新增 §5.3.1 四步不可达证明 + 判定性构造；§0.4 改为「哪个码由哪个条件发出」并声明 6 不可达；§4.5 第 19 行、§6.3 第 9/22 条、§7.3 同步 | **设计阶段更正一条不成立的内部断言，不是放宽**：v3 的第 10 项产不出 6（零样本在 `x1s_windows` 后 `first/float(last)` 先抛 `ZeroDivisionError`，被 `_guard_gate` 变 NP ⇒ 5）；即使补上样本，同一 void 腿按 v3 自己的 §3.6 规则 3 是 `void_pending` ⇒ `G2.17` FAIL ⇒ `gate_mapping` 第 (2) 步折成 `NP-VOID` ⇒ 仍 5。故 6 不可达 | v3 核验 A3（B-6） |
| 2 | §3.2/§3.3 用 `H-19`/`H-20` 命名两条**新**裁决（与 rev11 既有 H-19/H-20 冲突）；§1.N1 引 `H-23`、§1.N4 引 `H-22`；`H-24…H-26` 全文从未定义 | §3 开头的「H 编号清单」+ §3.2 `H-22` + §3.3 `H-23` + §1.N1 `H-24` + §1.N4 `H-25` + §0.4 `H-26`；§6.1 S13、§6.2 #11、§9 同步 | 每条新裁决给唯一连续编号 H-22…H-26；**H-1…H-21 原样继承、不重编号、不改语义**（H-21 仍是「drivers 入门禁」）；每个被引用的 H-id 在全文恰好一处定义 | v3 核验 B 组第 6 项（`PARTIAL`） | 只改编号与交叉引用；没有任何 H 裁决的**内容**被削弱，也没有新增/删除裁决 |
| 3 | §1.N2.3 第 3 条「`_gate0-x1-run{1,2}` 与 `_gate0-b1-run*` 由**同一生产者函数**生成」（未点名；若指 S12 才创建的 `gate0_x1.py`/`gate0_b1.py` ⇒ S10→S12→S10 环） | §1.N2.3 点名 `legs/scripts/leglib.py:write_gate0_frame()`（随 **S6 / commit #5** 引入，`synthetic` 为参数）；§6.1 S10/S12 行 + **§6.1.1 全部依赖边表** + 无环断言；§6.2 #5/#9 | 把共享生产者落到**S10 之前就存在**的模块；S10 只调 `synthetic=True`，S12 的真实采集器调 `synthetic=False`；S10 **不得** import S12 的两个采集器 | v3 核验 A4 的残余歧义（B-7） | 只改产物归属与依赖方向；门、阈值、样本量、步骤数（20）、提交数（14）、S1=#1 全部不变 |
| 4 | §0.5 第 23 行的 evidence 文本 `N/A(scope=package)`（与 §2.2/§4.1 第 23 行/V17 的 `INHERITANCE: absent (no claim)` 不一致）；§5.1 表头「新增（13 条）」；§6.3 第 22 条只引 `check.py:6618`；§4.1 第 24 行引 `check.py:2011-2013` | §0.5 第 23 行把两种说法**分工**：`scope=package` 表示「该子断言不适用」，`INHERITANCE: absent (no claim)` 是**报告行文本**（V17 断言的就是后者）；§5.1 表头改为「13 个 id / 14 行（T47 拆 a/b）」；§6.3 第 22 条补 `:6762`；§4.1 第 24 行改 `check.py:2010-2012` | 消除 v3 核验列出的 4 处**文字/行号**不一致。V17 早已断言更严的 `INHERITANCE: absent (no claim)`；§4.1 第 23 行的 `(b)(c) N/A(scope=package)` 保留为「适用性」表述，两种说法不再互斥 | v3 核验 C3 残留 / E 组小瑕 / B-9 微差 | 纯文字与行号；不改任何断言、阈值、严重度；§4.1 的 30 行预登记**条数与结论不变** |
| 5 | （v4 漏记，v5 按核验 F-10/F-9 补记）§5.3 V18 第 8/11 项的期望标签由 `NOT_PROVEN(NP-INSTRUMENT)` 改为 `NOT_PROVEN(NP-VOID)`，只出现在表里；§6.1 S6 的动作列没有点 `leglib.write_gate0_frame`，而 §6.2 #5 与 §6.1.1 edge 13 都把它归给 S6 | §5.3 表第 8/11 行；§6.1 S6 动作列 | 补进变更记录；S6 动作列补上 `leglib.write_gate0_frame(run_dir, scenario, synthetic, blocks)`（与 #5/edge 13 一致） | v4 核验 F-10 / F-9 | 纯记录与措辞：两个标签都是不可合入的 NP、退出码同为 5；S6 的动作补写不改变任何提交内容 |

### 0.5c v4 → v5 变更记录（**本轮 = 1 条阻断 F-1 + 6 条非阻断 F-2…F-7 + 3 处一致性小瑕 F-8…F-10**）

| # | v4 位置 | v5 位置 | 改了什么 | 依据 | 为什么不是放宽 |
|---|---|---|---|---|---|
| 1 | §1.D3 的"位置/修复"只覆盖 `evaluate_campaign` 的六个门块；§5.3 V18 第 10 项期望 `NOT_PROVEN(NP-VOID)`/exit 5；§6.3 第 9 条要求它"必须打印 `NOT_PROVEN(NP-VOID)`" | **§1.D3 新位置段**（执行顺序）+ **§1.D3.6 崩点全量清单（14 行）** + 修复第 1/2/3 条（`g3_data` 逐点加固、`_guard_gate`、`_guard_rows`）+ **§5.3.1 (P7)** + §6.3 第 9 条改写 + §11 的实测证据 | 把 `g3_data`（及 `g2_data`/`evaluate_campaign` 的 X1S 段）里**全部**未保护崩点逐点加固，使"异常不再逃逸到模块级守卫"；D6 保留（早退删除），但早退的 NP 行改成**单条** G3.7 行、G3.8/G3.9 继续跑 | **v4 核验 F-1**（唯一阻断） | 只把"崩溃（无判决、无 JSON）"换成"该门确定标签 + 判决 + JSON"；逐点落回的分支全部是**既有**的 NP/FAIL 分支，没有任何门从 FAIL/NP 变 PASS（§1.D3.6 每行给出落点） |
| 2 | §1.D3 修复第 3 条把 `G6.18` 放在 `g6_data` | §1.D3 修复第 4 条：`G6.18` 在 `evaluate_campaign` **之后**、`gate_mapping` **之前**发射 | `g6_data` 在 `:4744` 运行，早于 `:4745 evaluate_campaign`，那时 `instrument_errors` 恒空 ⇒ 照 v4 写法 `G6.18` **永久 PASS**，可见性机制根本没实现 | v4 核验 **F-2** | 新位置只会让 `G6.18` 在真有仪器错误时判 FAIL；正常路径仍是 PASS，与 v4 宣称的语义一致 |
| 3 | §0.4 标题「6 在 rev12 不可达」、P4「**永远到不了**最终标签」 | §0.4 标题/行 6/bullet、「§5.3.1 P4」改为**限定到自洽证据**，并新增实测反例（`gate_mapping(("PENDING_RERUN",[]), [], [])` 原样透传） | 绝对化表述与设计自己的 P5/U8 自相矛盾（核验 F-3）；v5 用实测把"可达性的唯一缺口"钉死成 U8 | v4 核验 **F-3** | 表述收紧（承认一个更弱的命题），不改任何门；exit 6 依旧不可合入（`merge_permitted` 只对 `("PASS",[])` 为真） |
| 4 | §5.1 表头「13 个 id / 14 行」 | §5.1 表头「13 个 id / **16 行**」+ 新增 `T48c` 行 | v4 表里实际 15 行（T48b 后加）；v5 再为 `g3_data` 全函数性加一条 `T48c`，故 16 行（13 id：T36–T48；T47 拆 a/b ⇒ 14 行；+T48b、+T48c ⇒ 16） | v4 核验 **F-4** + F-1 的回归测试 | 只增测试 |
| 5 | §0.4 bullet 5 / §5.3 V18「`exit == EXIT_BY_SEMANTICS[verdict]`」 | 改成 `exit == EXIT_BY_SEMANTICS[report["exit_semantics"]]` | 第 19/20 项打印 `VERDICT: NOT_PROVEN(NP-NOT-RUN)`，它不是投影的键；把基名 `NOT_PROVEN` 拿去查表会得 5 而非 3。投影源只有一个：`report["exit_semantics"]` | v4 核验 **F-5** | 断言更严（同时钉住 `EXIT_SEMANTICS:` 行与 JSON 字段），不改任何退出码取值 |
| 6 | §2.0 新增交付物表 | 补 6 行（v5 自报 7 行，实测 6 行：`slot_layout_state` 与 `g2_17` 同处一行）：`EXIT_BY_SEMANTICS`/`EXIT_NOT_PROVEN`/`EXIT_PENDING_RERUN`、`report["exit_semantics"]`、`slot_layout_state`、`g2_17`、`_finite_ratio`、`_guard_rows`、`_x1s_concurrency_rounds`/`_x1s_soak_rounds` | v4 把这些当既有对象引用却没进"新增交付物"表（V24 只查反方向） | v4 核验 **F-6** | 只补规格 |
| 7 | §1.D3 `_guard_gate` 的 `except Exception` | `_guard_gate` 与 `_guard_rows` 都**先 `except CheckerError: raise`** | `CheckerError` 继承 `RuntimeError`，`except Exception` 会吞掉它 ⇒ "checker 坏了"被洗成 NOT_PROVEN。rev12 的契约是坏 checker = exit 2 | v4 核验 **F-7** | 收紧：多一条通往 exit 2 的路径，少一条通往 NP 的路径 |
| 8 | §5.3 轴定义（零样本/字段缺失/非法值） | 增加**第 4 类**「腿在、**零 timed 样本**」并逐项标注归属 | 第 10 项的形态（腿存在但无定时块）不属前三类，决定 exit 5 vs 2 的夹具因此没被定义，F-1 正是从这里溜进来的 | v4 核验 **F-8** | 只补定义 |
| 9 | §6.1 S6 动作列 | 追加 `leglib.write_gate0_frame(run_dir, scenario, synthetic, blocks)` | 与 §6.2 #5、§6.1.1 edge 13 不一致（同一提交两套描述） | v4 核验 **F-9** | 只改措辞 |
| 10 | §5.3 V18 只给逐项期望 | 新增 **§5.3.2「V18 基树」**：规定夹具必须 G5-clean（`audit_chain`/`launcher_stop`/`metrics.after`/`observer_check` 四项齐备） | **v5 新发现**：逐项期望成立的前提是"该项自己的门是决定项"；若夹具连 G5 都不干净，`gate_mapping` 第 (1) 步就把一切折成 FAIL（本轮实测：同一 varA 夹具补上四项 meta 字段前 exit 1、补上后 exit 5） | 本轮实测（§11.3） | 只规定夹具，不改判据 |
| 11 | §6.3 第 9/22 条、§7.3 红线、§9、§10 | 同步改写；§10 新增 **§10.11** 记录本轮 7 组实测 | 与上面 10 条保持一致 | 自洽 | 断言只增不减 |

### 0.5d v5 → v6 变更记录（**本轮 = 1 条阻断 B-1 + 3 条必须修 F-4/F-5/F-6 + 11 条建议修**）

| # | v5 位置 | v6 位置 | 改了什么 | 依据 | 为什么不是放宽 |
|---|---|---|---|---|---|
| 1 | §0.3 S-A 声称「任意输入」；§1.D3.6(b) 把清单外形态托付给 `_guard_gate`/`_guard_rows` | **§0.3 S-A（实例化）** + **§1.D3.6 第 15–20 行** + §1.D3 修复第 8–13 条 + §2.0 + §5.1 `T48c`/`T48d` + §5.3 V18 第 22–25 项 + §10.11(8) | 把兜底补到**采集器之外**：`slot_layout_state` 全函数（任意字段异常 ⇒ 既有第三态 `third` ⇒ `G2.17` FAIL）、`g2_17` 自带兜底（异常 ⇒ FAIL）、`evaluate_campaign` 前导段三段兜底（`gate0_x1` / 逐腿容错分组 / `perf-results.json`）、门块区级兜底（崩在门之间也补 `NP-INSTRUMENT`）、`Leg` 逐文件容错装载 | **verify5 B-1**（四个自建夹具仍 exit 2、无 `GATES`、无 JSON） | 每一处兜底都落到**既有** FAIL/NP 分支；`T48c` 断言兜底路径 `VERDICT != PASS`、`merge_allowed is false`；84 腿重放与 normal 路径的 stdout+JSON 与 v5 **逐字节相同**（§10.11(8) 第 5/7 组） |
| 2 | §0.4 码 2 只保证 `VERDICT:`；`Sources` 失败分支不打印 `EXIT_SEMANTICS:`（F-6） | §0.4 码 2 行 + §1.D3 修复第 13 条 + §6.3 第 26 条 + `T48d` | **终端四行统一**：`Sources` 失败、模块级 `except CheckerError`、模块级 `except Exception` 三条路径也打印 `GATES:`/`MERGE_ALLOWED:`/`EXIT_SEMANTICS:`；`--json-out` 仍按 §0.4 不写 | verify5 **F-6**（该行实测不存在）+ B-1 的 S-A | 只增加**输出行**；退出码、JSON 有无、标签一律不变（§10.11(8) 第 4 组实测 exit 2 / 无 JSON） |
| 3 | §6.3 第 22 条「`VERDICT: CHECKER_ERROR` 两处」 | §6.3 第 22 条 | 改为**三处**，并写明第三处来自 D3.4 的模块级 `except Exception` | verify5 **F-5** | 只改陈述；实测 `grep -c` == 3 |
| 4 | §11.3(A) `check-pins.json` 现值 `489 / 14,665` | §11.3(A) | 改为 **490 / 16,153**（`MANIFEST.sha256:14` 同为 490 / 16,153） | verify5 **F-4** | 只改现值 |
| 5 | 6 处未限定的绝对表述（`:1079`/`:1746`/`:1758`/`:1811`/`:1847`/`:2139`） | 同上六处 | 统一限定为「**在自洽证据下**」 | verify5 **F-2** | 只收紧措辞 |
| 6 | §10.11(4) 把 pins 重钉后的唯一 G1 差异写成 `G1.9` | §10.11(4) | 改为 **`G1.11`**（`freeze.json` 仍钉旧 `check-pins.json` 的 sha）；v6 在 scratch 上**复现**了该差异（§10.11(8) 第 6 组） | verify5 **F-3** | 只改正名 |
| 7 | 原型 docstring 写 `4467-4485`；soak 块被称「逐字相同」 | §1.D3 修复第 3 条 + §2.0 | 行号改为内容匹配实测的 **`:4466-:4483`**；soak 块改为「**语义相同**」（局部改名 + 一处 `return`） | verify5 **F-7/F-8** | 只改陈述 |
| 8 | §6.1 S4 动作列只列 D3 的一部分 | §6.1 S4 | 补列 v6 的六个兜底点与 `SIX_GATES`/`_campaign_prologue`/`_evaluate_gate_blocks` | verify5 **F-9** | 只改动作列 |
| 9 | §0.5c 与 §11.1 写「补 7 行」 | 两处 | 改为 **6 行**（`slot_layout_state` 与 `g2_17` 同处一行） | verify5 **F-10** | 只改计数 |
| 10 | 提交说明的 `−70/+464` | §11.1b 与本文开头 | 用 difflib 实测 **−80/+538（v4→v5，40 hunk）**；v5→v6 用本轮实测值 | verify5 **F-11** | 只改计数方法（`grep '^-'` 会漏计内容行） |
| 11 | §3.6/§2.0 说 `slot_layout_state`「不读生产者字段」而伪码读 `meta.*` | §3.6 第 1 条 + §2.0 | 改为「不读生产者自报的 **slot 状态结论**；分类只从 `status`/`rerun_index`/`void_attempts` 与磁盘 `void/` 这些**原始事实**现算」 | verify5 **F-12** | 只改陈述 |
| 12 | N3 的 `G2.13b` 改名没有排进任何步骤 ⇒ `T39` 必红 | §1.N3 + §6.1 **S5** | 把改名排进 **S5** 的动作列与出口检查，并给出实测：改名前后 101 行 / **100 → 101** 唯一 id | verify5 **F-13** | 只改名；`G2` 组映射与严重度不变 |
| 13 | V18 第 19/20 项「期望标签 `NO_LEGS`」 | §5.3 V18 表第 19/20 行 | 改为 `NOT_PROVEN(NP-NOT-RUN)`（`exit_semantics=NO_LEGS`） | verify5 **F-14** | 只改期望值的写法 |
| 14 | `g3_data` 内两处清单外崩点落到 `G3.0` 无定义 | §1.D3.6 **第 15/16 行** | 明确其确定标签为 **`G3.0 NP-INSTRUMENT`**（`_guard_rows("G3")` 的既有分支），并给出实测判决与 JSON 字节 | verify5 **F-15** | 只是给既有落点命名 |

### 0.5e v6 → v7 变更记录（**本轮 = 1 条阻断 B-1 + 6 条非阻断 I-1…I-6 + 文档卫生收尾**）

| # | v6 位置 | v7 位置 | 改了什么 | 依据 | 为什么不是放宽 |
|---|---|---|---|---|---|
| 1 | §11.4 表内 `git status --porcelain \| wc -l` | §11.4 同一行 | 管道转义为 `\|`，该行由 6 格回到 5 格 | verify6 **B-1** | 只改文档卫生；`table_cell_mismatches` 由实测 1 变 0（V25 / S18） |
| 2 | §0.7 / §10.3 / §10.4 / §10.7 / §10.8 / §10.10(1)(2) / §11.2 的 `…-r5.md`、`…-r6.md` | 同位置 | 统一改为 `DOC` 解析规则（env → `$D/rev12/design/r84-rev12-instrument-fix-design.md` → `…-r7.md`），每个 python 块先打印 `doc=`/`sha256=` | verify6 **I-1** | 只改"读哪个文件"；不改任何断言 |
| 3 | §11.2「本文档共 21 块，其中 15 块是 python 自检」 | §11.2 | 改为**现算**（§11.2 步 1 的块输出），并把计数规则写死 | verify6 **I-1** | 只改计数方法与陈述 |
| 4 | §2.0 `slot_layout_state` 行「不读生产者字段」 | §2.0 同一行 | 改成与 §3.6 第 1 条**逐字一致**的措辞 | verify6 **I-2**（F-12 只改了一半） | 只改陈述 |
| 5 | §1.D3.6 第 15/16 行「`G3.0` NP-INSTRUMENT」 | 同两行 + §1.D3 第 4 条 | 改为「`G3.0` NOT_PROVEN（`reason` 缺省为 `None`；`gate_mapping` 第 (5) 步按 `NP-INSTRUMENT` 计）」，并明确 `T48c` 不得断言 `data[].reason` | verify6 **I-3** | 只改陈述；`_guard_rows` 的输出字节不变（保住四个夹具的 JSON 字节数） |
| 6 | §3.6 第 1 条的 `se`/`r` 取值 | §3.6 规则 1 + §1.D3 第 8 条 + §6.3 第 27 条 | `slot_exhausted` 出现且非 `bool` ⇒ `third`；`rerun_index` 出现且非 `int`（`bool` 也算错）⇒ `third` | verify6 **I-4** | 收紧：只把两种"静默归一"改成既有第三态 ⇒ `G2.17` FAIL；真实 84 腿 0 新 FAIL（§10.11(9)） |
| 7 | §1.D3 第 3 条的 `soak_lines` 与原型 `soap_lines` | §1.D3 第 3 条 | 明确实现名必须是 `soak_lines`、原型锚点 `check_v6.py:4696`、docstring 必须由 `body byte-identical` 改为 `semantically identical` | verify6 **I-5** | 只改名与注释 |
| 8 | §1.D3 第 11 条「已经算出的 FAIL 不被改写」 | 同条 + §5.1 `T48c` + §5.3 V18 表后的裁定段 | 限定为「**已写进 `gate_results` 的** FAIL」；`T48c` 补 (a)/(b)/(c) 三档；新增 RISK ② 的显式裁定（`meta.json` 解析失败 ⇒ FAIL；改成 NP 是行为变更、须加负向对照） | verify6 §5 建议 2/4 + §F-2/F-3 | 只收紧措辞与测试；不改任何标签/退出码 |
| 9 | §11.3(B) / §2.6 / §6.3 第 16 条的 `…-r5.md` 落盘名 | 同三处 | 改成最终落地名 `design/r84-rev12-instrument-fix-design.md`（不带 `-rN`） | verify6 **I-1** + 任务书 §4.6 | 只改文件名 |
| 10 | §11.3(D)「另有 `deviations.md` 与两份 `round-r84-*.md`」 | §11.3(D) | 改为**三份**并点名（`round-r84-verdict.md` / `round-r84-rev9-verdict.md` / `round-r84-rev11-verdict.md`），与 §11.4 的 11 个受保护文件一致 | 本轮实测（`round-r84-rev10-verdict.md` 不存在） | 只改计数与文件名 |

### 0.6 本轮复核新发现（v2 与两份核验报告都未单列；已并入上表）

1. **`_guard_gate` 与 `instrument_errors` 在 rev11 中不存在**：v2 的 D3/T37 把它们当作既有对象。
   v3 明确它们是**新增 helper/新字段**（§1.D3、§2.0），避免再出现 B-8 类「引用不存在对象」。
2. **`G6.15` 的 `len(void_attempts)==rerun_index` 与 `rerun_index∈{0,1,2}` 联立后，耗尽槽位的唯一相容构造**
   是「终局第三次尝试留在顶层、只归档 k=0,1」；v2 的「顶层无 `raw.jsonl` + 三个 void 目录」既违反 `G6.15`
   也违反 `ledger.rows` 的 `raw_sha256` 锚（`check.py:3241-3245` 要求 `legs/<leg>/raw.jsonl` 存在）。见 §3.6。
3. **`full_rows.out` 的 NONPASS 集合只有 7 条**（`G2.10/G3.7/G5.3/G5.7/G6.7/G6.8/G6.17`），
   `G4.3` 是 `NP-INSTRUMENT` 行但不属 NONPASS 集合；§4.1 的行级来源以该文件为准。
4. **`rev11/freeze.json` 没有顶层 `binaries` 键**；G6.19 的二进制 pin 在 `gate0.real_bodies.binaries` 下
   （`platform` / `worker_candidate` / `worker_baseline` / `peri_cli` / `launcher` / `seed_fixture`）。
   任何写成 `freeze.json.binaries.*` 的引用都是错的。

### 0.7 本文档自检结论（13 项缺陷的 **7 要素**）

每段 `### D<n>` 必须逐字包含 7 个标记：`**位置**`、`**根因**`、`**修复**`、`**为什么不放松**`、
`**验证**`、`**影响面**`、`**判据依据**`。校验命令（exact match，不是前缀匹配）：

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import re
import hashlib, os
C=["/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/design/r84-rev12-instrument-fix-design.md",
   "/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r7.md"]
p=os.environ.get("DOC") or [c for c in C if os.path.exists(c)][0]
print("doc=%s sha256=%s" % (p, hashlib.sha256(open(p,"rb").read()).hexdigest()))
lines=open(p,encoding="utf-8").read().splitlines()
idx=[i for i,l in enumerate(lines) if re.match(r'^### D\d+\b',l)]
need=["**位置**","**根因**","**修复**","**为什么不放松**","**验证**","**影响面**","**判据依据**"]
bad=[]
for n,i in enumerate(idx):
    end=idx[n+1] if n+1<len(idx) else len(lines)
    body="\n".join(lines[i:end])
    miss=[k for k in need if k not in body]
    if miss: bad.append((lines[i][:48],miss))
print("sections=%d/13 all7=%s bad=%s" % (len(idx), not bad, bad))
EOF
```

期望输出：`sections=13/13 all7=True bad=[]`。实施前必须重跑一次并把实测输出贴进 `$D/rev12-run/design-selfcheck.txt`。

逐项对照（v3 行号以本文档为准）：

| 缺陷 | id+症状 | 位置 | 根因 | 修复 | 非放宽 | 验证 | 影响面 | 判据依据 |
|---|---|---|---|---|---|---|---|---|
| D1 | `Measurement` 无 `response_cursor_rows`（8 条 H1 崩） | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ `revision_10…compensating_checks[3]` |
| D2 | `perf-results.json` 无法产出 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ `§10.1` |
| D3 | checker 无判决退出（`ValueError` 逃逸） | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ `NP-INSTRUMENT` 词汇 |
| D4 | `G6.17` LEDGER 路径与纪元范围 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ `rule_8` |
| D5 | 空 `raw_sha256` 被 G6.8 判 FAIL（文案） | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ `void_conditions_v84[1]` |
| D6 | `perf-results.json` 缺失导致 G6.7 / G3.7 后效 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ `§10.1` |
| D7 | 8 条 H1 `metrics.after` 为空 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ `gates.retention`/`G5.3` |
| D8 | B1 16 腿 56 个不同 `response_masked_sha256`（+8 条空 sha） | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ `void_conditions[4]` + `void_interaction` |
| D9 | H1 `0 timed != 20` | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ `derived_limits.timed_samples_per_leg` |
| D10 | `PACING` 恒为 `(0, 0.0)` | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ `b1_pacing.schedule` |
| D11 | Gate 0 X1 缺失 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ `gate0_x1_instrument.run` |
| D12 | 重跑未实现 + LEDGER schema 缺字段 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ `rerun_layout` |
| D13 | `harness_exception` 既非 fail 也非 void | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ `fail_conditions`/`void_conditions` 闭集 |

---

## §1 逐缺陷最小修复集

编号 `D1–D13` 对应任务书 13 条阻断项，`N1–N7` 对应非阻断项。每条给出
「位置（已核对）/ 根因 / 修复 / 为什么不放松 / 验证 / 影响面 / 判据依据」。

### D1（P0）H1 harness 崩溃：`Measurement` 无 `response_cursor_rows`

- **位置**：`legs/scripts/harness/issue28/runner.py:740` 写 `cextra["response_cursor_rows"] = frames["rows"]`；
  `:34` 起 `@dataclass Measurement` 的字段表止于 `:76`（`mask_error`），`:73` 是 `response_step_count`；
  `:753-763` 的 `return Measurement(..., **cextra)`（`**cextra` 在 `:763`）因此在**构造测量记录**时抛
  `TypeError: unexpected keyword argument 'response_cursor_rows'`。
- **根因**：`frames["rows"]`（`hrana.count_cursor_steps` 的结构扫描值）在 rev10 被引入 driver，
  判据侧 `revision_10.cursor_span_premise_correction.compensating_checks[3]` 明确要求
  「G5.8: H1 另要求 `response_rows == 8625`（冻结 fixture 的消息数，`performance.response_entry_invariant.h1_extra`）」，
  但该字段只写在 `cextra` 里（dataclass 没跟上），且 checker 的 G5.8 从未实现这条断言
  （`check.py:2954-2999` 只查 pipeline entry 记账）——**双向漏实现**。
  直接证据：8 条 H1 腿的 `meta.json` 逐字记录
  `"exception": "TypeError: Measurement.__init__() got an unexpected keyword argument 'response_cursor_rows'"`；
  而干跑生成器 `make_campaign_rev11.py:189` **手写**了 `"response_cursor_rows": 8625`，因此干跑结构上看不见该缺陷（N2）。
- **修复**：
  1. `Measurement` 增加字段 `response_cursor_rows: int | None = None`（插在 `:73` 之后，**只增字段、不改既有字段**）。
  2. 在 **G5.8**（判据指定的归属组，`check.py:2954-2999`）里为 cursor 记录加一条子断言：
     `response_cursor_rows == rows == expected_rows == src.derived`（期望值取 `spec.expected_rows` / `src.derived`，
     不写字面量 8625）；**有 timed cursor 样本但字段缺失 ⇒ FAIL**（生产者契约被破坏），不是 NP。
     **0 timed 样本的 cursor 腿不适用该子断言**（rev11 的 8 条 H1 正是 0 样本，G5.8 仍按 pipeline entry 记账判 PASS）。
     **G5.7 的 `rows > 0` 检查保持原样**（本轮不动它的严重度与集合，见 D8）。
  3. dry-run 生成器（rev12 版 `make_campaign_rev12.py`）**不再手写**记录键表，而是从 `Measurement` 的
     `dataclasses.fields()` 派生后逐键赋值（见 N2）。
- **为什么不放松**：新增断言只可能把 PASS 变 FAIL；字段缺失判 FAIL 比现状（崩溃 / 无判决）严格。
  实现的是判据里**早已存在**的要求，且落在判据自己指定的 G5.8 上，不是新要求。
- **验证**：`--self-test T36`（`Measurement` 字段表 ⊇ dry-run 生成器写出的键集合；含 `response_cursor_rows` 的 cursor 记录不抛异常）；
  `M-R12-01`（把一条 H1 记录的 `response_cursor_rows` 改成 8624 ⇒ **G5.8** FAIL）；`V19` 的退化腿集包含 0 样本 H1。
- **影响面**：8 条 H1 腿（`h1-json-cursor-{c,f}-r{1,2}-{1,2}`）；G2.10、G5.8、G3.7 的下游。
- **判据依据**：`revision_10.cursor_span_premise_correction.compensating_checks[3]` + `performance.response_entry_invariant.h1_extra`。
  术语对照（必须写进 `protocol.md`）：判据的 `response_rows` **等于** raw.jsonl 的 `response_cursor_rows`（同一量，两个名字）。

### D2（P0）`perf-results.json` 无法产出

- **位置**：`legs/scripts/aggregate.py:555` `raise NotComputable("no timed samples")`；调用点 `:622`/`:623`
  （`latency_block`），由 `:1495`（`build_document`）遍历 `LATENCY_KEYS` 时调用；
  `r84_campaign.py:248` 的 `closing()` 首先调 `aggregate_results()`（`:176-178`）→ `write_documents`
  （`aggregate.py:1622`）永不执行。
- **根因**：`latency_block` 对「臂存在但零样本」不设降级路径；而同文件 W1 门早已有正确先例
  （`:1259-1260` `except NotComputable: per_round[rnd] = ("NOT_PROVEN", ["NP-INSTRUMENT"], str(error))`）。
  缺的是 `latency_block` 层的 total 化。
- **修复**：
  1. `latency_block` 捕获 `NotComputable`：写出
     `{"kind":"latency","status":"NOT_PROVEN","reason":"no timed samples","rounds":{},"estimators":{},"rounds_skipped":[rnd...]}`
     并 `notes.append(...)`，**绝不抛**。
  2. `build_document` 对每个 block 调用点包一层 `_total_block(name, fn)`：任何 `NotComputable`/`ValueError`
     都转成上形状并在 `document["warnings"]` 留痕；`build_document` 变成**全函数**。
  3. `write_documents` 在写完三个文件后返回 receipt，其中 `warnings` 必须原样落入 `summary.md`
     （现行 `render_summary` 已做）。
  4. 新增独立生产者自检 `legs/scripts/aggregate_selfcheck.py`（新文件，见 §2.0）：构造 6 种退化腿集
     （全空、只有 C 臂、只有 warmup、raw 缺 `duration_ms`、仅 1 腿、84 空腿），断言三文件都写出、
     `kind=="performance-results"`、§10.1 要求的顶层键齐备。
- **为什么不放松**：「零样本 ⇒ 该场景不下结论」正是判据规定行为；现状是**崩溃**（更坏，且无判决）。
  且 G3.7 会把「声明值缺失」判 NP，合入通道同样关闭。
- **验证**：`aggregate_selfcheck.py` 6/6；`--closing` 在 rev11 证据副本上成功产出三文件（并在 §4.1 的重放里用于验证 G3.7 行为）；`V19`。
- **影响面**：`closing()`、`perf-results.json`、G3.7/G3.8/G3.9、G6.7。
- **判据依据**：`r84-criteria-delta.md §10.1`（缺任一被 G3 引用的键 ⇒ 该门 `NP-INSTRUMENT`，不得按 0 处理）。

### D3（P0）checker 无判决退出（`ValueError` 逃逸）

- **位置**：`checks/check.py:1419` `arm_latency_metrics` 在空样本上 `:1423 raise ValueError("no timed samples")`；
  调用点 **5 处**：`:1822`/`:1823`（`g3_data` 的 G3.7 重算）、`:4338`（`_retention`）、`:4538`/`:4539`（`non_inferiority_latency`）、
  `:4616`/`:4617`（`non_inferiority_h1`）、`:4953`（`--threshold-liveness` 的 `tail_rate`）；
  模块级守卫 `:6757-6763` 只 `except CheckerError`。
- **执行顺序（v5 新增；它决定"崩在哪一层 ⇒ exit 几"）**：`run_r84:4741 g2_data` → **`:4742 g3_data`** →
  `:4743 g5_safety` → `:4744 g6_data` → **`:4745 evaluate_campaign`** → `:4747 gate_mapping` →
  `:6744 _write_json_out`。**任何在 `g2_data`/`g3_data` 里逃逸的异常都发生在 `_guard_gate` 覆盖范围之外、
  `gate_mapping` 之前、`--json-out` 之前**：它只能落到模块级守卫（exit 2、无 JSON），`G2.17` 的 FAIL 也就
  永远到不了 `gate_mapping`。v4 把这个顺序当成"只剩 `:1822` 一个新崩点"，漏了同一函数里的
  `x1s_tp_arm`（`:1877`）与 `first/float(last)`（`:1903`）——**这正是 v4 核验 F-1 的机制**。
- **根因**：判据有 `NP-INSTRUMENT` 词汇与 `not_proven_reasons`，实现却用裸 `ValueError` 表达「不可求值」；
  且模块级只捕获单一异常类型，于是**任何**内部异常都表现为 exit 1 + 无判决。
  （注意：rev11 campaign 里 `g3_data` 因 `perf-results.json` 缺失在 `:1804` 提前 return，所以第一个崩点是 `:4616`；
  一旦 D2 修好、`perf-results.json` 存在，`:1822` 会成为新的崩点——**必须一次修全部 5 处**。）
- **修复**（七件套，缺一不可；第 1/2/3 条是 v5 为 F-1 重写的）：
  1. `arm_latency_metrics` 空样本返回 `None`（非空路径逐字不变）。**5 个调用点全部**显式降级：
     `:1822` → `missing.append(...)`（G3.7 已有该分支）；`:4338` → `out[rnd] = ("NOT_PROVEN", NP_INSTRUMENT, "no timed samples")`；
     `:4538` → `missing_by_round[rnd][key] = "no timed samples"`；`:4616` → `h1.append(("NOT_PROVEN",[NP_INSTRUMENT],…))`；
     `:4953` → 返回 `"NOT_PROVEN"`（防御）。
  2. **`g3_data` 逐点加固**（v5 新增，修 F-1；完整清单见下面的 **D3.6**）。落点一律是**既有**分支：
     时间统计不可算 ⇒ `missing.append(...)` ⇒ G3.7 的 `NP-INSTRUMENT`；X1S 不可算 ⇒ `bad_x.append(...)` ⇒
     G3.8 的 `FAIL`（与 rev11 在 B-5 下的既有结论同向）；`perf-results.json` 形状非法 ⇒ G3.9 的 `NP`/`FAIL`。
     **绝不新增"不可算 ⇒ PASS"的路径**。
  3. **新增 helper `_guard_gate(name, fn, errors) -> (ok, value)`**（rev11 不存在）：
     ```
     def _guard_gate(name, fn, errors):
         try:
             return True, fn()
         except CheckerError:                # v5（F-7）：坏 checker 仍是 exit 2，绝不被洗成 NP
             raise
         except Exception as exc:            # noqa: BLE001 - reported, never a crash
             errors[name] = "%s: %s" % (type(exc).__name__, exc)
             return False, None
     ```
     调用方在 `ok is False` 时**落回该门自己的"不可求值"分支**（`rounds = {}` ⇒ `len(rounds) != 2` ⇒
     `NOT_PROVEN(NP-INSTRUMENT)`），所以标签仍是冻结程序原本定义的那一个；`_guard_gate` 只负责"不崩"。
     在 `evaluate_campaign` 里把 6 个门（`non_inferiority_latency` / `non_inferiority_h1` / `concurrency_x1` /
     `soak` / `write_w1` / `retention`）的求值块包进它。**`concurrency_x1` 与 `soak` 两块必须提取成
     `_x1s_concurrency_rounds(...)` / `_x1s_soak_rounds(...)` 两个模块级函数**才能被包：两块的函数体与被替换的
     块**语义相同、缩进不变**（都在函数体的 4 空格层），因此不会与原地版本漂移；这是 §5.2 里 `T48c` 的断言之一。**v6 实测（修 F-7/F-8）**：`_x1s_concurrency_rounds` 的函数体是 rev11 `check.py:4466-:4483` 的**逐字副本**（18 行内容匹配，末尾另有新增的 `return rounds`）；v5 原型 docstring 写的 `4467-4485` 两端都不对，v6 已改为实测值。`soak` 块**不是**逐字副本：它有 `lines` → `soak_lines` 的局部改名与一处 `return`（必要且语义等价），所以只能宣称**语义相同**（F-8）。
     **v7 更正（verify6 I-5，实现时必须照此写）**：v6 原型里该局部累加器被误拼成 **`soap_lines`**（锚点 `check_v6.py:4696`），
     实现必须写作 **`soak_lines`**（§1.D3 第 3 条、F-8 与 `T48c` 用的都是这个名字）；`_x1s_soak_rounds` 的 docstring 仍写着
     `body byte-identical`（v5/v6 都漏改），必须改为 `semantically identical to the in-place block`。
     **正确性不受影响**：两个名字都只是函数内局部变量，与门判定无关；改名只为让文档、原型与实现三者同名。
     §4.5 第 22–25 行引用的原型锚点 `check_v6.py:1827 / 4331 / 4723` 经 verify6 逐条核对**全部正确，v7 不改**。
  4. 新增 helper **`_guard_rows(group, fn, errors)`**（v5 新增，F-1 的兜底）：把 `run_r84:4741-4744` 的四个采集器
     （`g2_data`/`g3_data`/`g5_safety`/`g6_data`）各自包起来；异常 ⇒ 记 `instrument_errors["collect:<G>"]` 并返回
     **一行** `np_("<G>.0", "instrument error in the <G> collector: …")`（**不传 `reason`**）。它**不改变**任何正常路径的标签，
     只在"D3.6 清单之外"的形态上保住判决与 `--json-out`（D3.6 的第 13/14 行就是两个清单外的形态）。
     `CheckerError` 同样 re-raise。`report["instrument_errors"] = {}` 必须在 `:4738 if not legs` **之前**初始化，
     这样 NO_LEGS 的 JSON 也带该字段（§6.3 第 15 条）。
     **`reason` 的准确语义（v7 按 verify6 I-3 定案，选方案 (b)）**：该行在 `data[]` 里的 `reason` 字段是 **`None`**，
     不是字符串 `"NP-INSTRUMENT"`；`NP-INSTRUMENT` 只在 `gate_mapping` **第 (5) 步**由 `r.reason or NP_INSTRUMENT` 兜出。
     因此 `T48c` / §6.3 不得写 `data[reason] == "NP-INSTRUMENT"`，只能断言 `id == "G3.0"`、`status == "NOT_PROVEN"`、
     `reason is None`，**并且** `gate_mapping` 把这个 `NOT_PROVEN` 计入 `NP-INSTRUMENT`。
     选 (b) 而不是"给 `np_` 补 reason"的理由：补 reason 会改变 `bad-perfjson` 等夹具的 JSON 字节，
     破坏 §10.11 里四个 B-1 夹具的逐字节基线（26,898 / 29,195 / 27,856 / 25,948），而两者对**判决**完全等价。
  5. 新增 **`G6.18`**：`instrument_errors == {}` ⇒ PASS；非空 ⇒ **FAIL**（证据文字列出前 3 个 `name: error`）。
     **发射点（v5 更正 v4，修 F-2）**：**不得**在 `g6_data` 里算——`g6_data` 在 `:4744` 运行，早于
     `evaluate_campaign`（`:4745`），那一刻 `instrument_errors` 还是空的，照 v4 的写法它就是**永久 PASS**。
     正确位置：`run_r84` 中 `evaluate_campaign` 返回之后、`gate_mapping` **之前**——把
     `gate_results.pop("_instrument_errors")` 取出并入 `report["instrument_errors"]`，再
     `data.append(ok/bad("G6.18", …))`。这样它既在 `gate_mapping(…, static + data, …)` 的 `items` 里
     （G6 FAIL ⇒ 第 (2) 步 ⇒ `NP-VOID`），也落在 `report["data"]` 里。
  6. 模块级守卫改为：`except CheckerError` → exit 2；`except Exception` → 打印
     `ERROR G4 <type>: <message>` + `VERDICT: CHECKER_ERROR` + `EXIT_SEMANTICS: CHECKER_ERROR` + exit 2，
     **不打印 traceback 到 stdout**。
  7. `_write_json_out`（`:6561-6577`）改为**返回** `(written: bool, reason: str)`：路径不在 `/private/tmp/` 或落在
     evidence dir 内 ⇒ 返回 `(False, reason)`，**不 raise `SystemExit`**；调用方先打印判决行，再打印
     `JSON_OUT: refused (<reason>)`（非静默、非异常）。**注意**：`Sources` 加载失败（`:6613-6619`）发生在任何
     `report` 存在之前，该分支**不写** `--json-out`（§0.4 码 2 的既有语义），V18 第 21 项据此断言
     "有 `VERDICT:` 行、**无** JSON"。
 8. **（v6，B-1）`slot_layout_state` 改为全函数**：把 `status_norm` / `rerun_index` / `void_attempts` /
    磁盘 `void/` 的取用整体包进 `try/except (TypeError, ValueError, AttributeError, KeyError, OSError)`，
    异常 ⇒ **既有的第三态 `"third"`**（§3.6 的允许集之外 ⇒ `G2.17` **FAIL**）。不得新增状态、不得返回 `accepted`。
    **（v7，verify6 I-4）两处类型必须先判再取值**，不许靠 `or`/`is True` 静默归一：
    `se_raw = meta.get("slot_exhausted", False)`，**出现且不是 `bool` ⇒ `third`**（`"yes"`/`1`/`[]` 都是）；
    `r_raw = meta.get("rerun_index", 0)`，**出现且不是 `int`（`bool` 也拒绝）⇒ `third`**（`{}`/`[]`/`""` 都拒绝）。
    缺省值分别是 `False` / `0`（真实 84 腿的 `slot_exhausted` 全部缺省、`rerun_index` 全部是 `int`，见 §10.11(9)）。
    这两条**只会**把"静默 accepted"改成 `third` ⇒ `G2.17` FAIL，不会放宽任何东西；断言见 §6.3 第 27 条。
  9. **（v6，B-1）`g2_17(legs, errors=None)` 自带兜底**：分类器之外的任何异常 ⇒
     `instrument_errors["collect:G2.17"]` + `bad("G2.17", …)`（**FAIL**，与第三态同一条分支）。
     语义理由：槽位状态不可判定 ⇒ 不得 `accepted`/PASS（R4），而 FAIL 是 §3.6 已经给第三值指定的落点。
 10. **（v6，B-1）新增 `_campaign_prologue(src, legs, errors)`**：把 `evaluate_campaign` 的前导段
     （`gate0_x1` / `_group_by_key_round(legs, errors)` / `read_json(perf-results.json)`）逐个包进 `_guard_gate`；
     失败时 `grouped={}` / `declared={}`，让六个门各自走"输入集缺失 ⇒ `NOT_PROVEN(NP-INSTRUMENT)`"的**既有**分支。
     `_group_by_key_round` 同时改为**逐腿容错**（`round` 非整数 ⇒ 记 `leg:<id>:round` 并跳过该腿），
     这样其它腿的门仍能求值、真实 FAIL 不会被一次身份解析失败洗成 NP。
     `SIX_GATES` 里**尚未产出**的门补 `NOT_PROVEN(NP-INSTRUMENT)`，**已经写进 `gate_results` 的 FAIL 不被改写**。
     这条覆盖"崩在两个门之间"（`_simple`、`resolve_latency_scenarios`、`_round_verdict_flags` 等），
     是 v5 的逐门 `_guard_gate` 覆盖不到的部分。
     **（v7，verify6 F-2）措辞收紧**：能保留的只是**已赋值**的标签；`gate_results[...] = …` 分散在整个函数体里
     （`concurrency_x1` 在偏移 20、`soak` 在 41、`non_inferiority_latency` 在 116、`non_inferiority_h1` 在 157、
     `write_w1` 在 210、`retention` 在 213），`resolve_latency_scenarios(src)`（偏移 46）**不在任何 `_guard_gate` 里**。
     所以「崩在第一个门之前」⇒ 六门全 NP-INSTRUMENT，**没有 FAIL 可保留**；「已算出、尚未赋值」的窄窗口 ⇒ 该门 FAIL 会丢。
     这不是放宽（NP 与 FAIL 都不可合入），但 `T48c` 必须按三档分别核对，见 §5.1。
 12. **（v6，B-1）腿装载容错**：`Leg.__init__` 的六个文件读取改为 `_load_field`/`_load_rows`（逐文件 `try`，
     失败 ⇒ 默认值 + `load_errors`），`discover_legs(legs_dir, errors=None)` 把 `load_errors` 汇总进
     `instrument_errors`；`run_r84` 把 `report["instrument_errors"] = {}` 提到 **discovery 之前**。
     腿**不**被丢弃（`G2.9` 的腿数不变），只是字段退化为"缺失"。
 13. **（v6，S-A/F-6）终端四行统一**：`Sources` 失败、模块级 `except CheckerError`、模块级 `except Exception`
     三条路径除 `VERDICT:` 外，还要打印 `GATES:`（`(not evaluated: …)` 占位，与 NO_LEGS 的
     `GATES: (skipped: no legs)` 同风格）、`MERGE_ALLOWED: false`、`EXIT_SEMANTICS: CHECKER_ERROR`；
     `--json-out` 仍不写（§0.4 码 2）。这样 S-A 的"任意输入"才有一个**可执行**的判据（`T48d`）。
**D3.6 `g3_data` 及其被调用者的未保护崩点（v6 全量清单 = v5 的 14 行 + v6 新增 8 行；逐行在 rev11 冻结字节或 v6 原型的实跑崩溃栈上核对）**

`g3_data` 体内没有 `try`；它调用的 `arm_latency_metrics` / `x1s_tp_arm` / `x1s_windows` / `x1s_e3` /
`x1s_slow_counts` 也没有。逐行枚举如下。"触发条件"列按 §5.3 的四条轴命名（零样本 / 字段缺失 / 非法值 /
腿在但零 timed 样本）。**第 13/14 行不在 `g3_data` 内**，列出来是为了说明"崩点不可穷举"——它们是 v5 本轮
实跑发现的，v4 的枚举没有、也不可能覆盖。

| # | 行号 | 崩点 | 触发条件 | rev11 现状 | v5/v6 落点（一律是既有分支） |
|---|---|---|---|---|---|
| 1 | `:1801` | `legs[0].path`（空列表取首元素） | `g3_data([])` | `IndexError`（`run_r84:4738` 已挡；只有直接调用才触发） | 入口 `if not legs: return out` |
| 2 | `:1822`/`:1823` | `arm_latency_metrics` 空池（`:1423`） | 该臂 0 timed（**腿在但零 timed 样本**） | `ValueError: no timed samples` | `None` ⇒ `missing.append(...)` ⇒ G3.7 `NP-INSTRUMENT` |
| 3 | `:1826`-`:1829` | `mf[stat] / mc[stat]` 的 **4 个分母** | 该臂全部 `duration_ms == 0`（非法值） | `ZeroDivisionError` | `_finite_ratio` ⇒ `missing.append(...)` ⇒ G3.7 `NP-INSTRUMENT` |
| 4 | `:1877`/`:1878` | `x1s_tp_arm`（`:1454-1455` `raise ValueError`） | X1S 腿存在但无 timed block / `sum(wall_ms) <= 0`（**零 timed 样本**） | **`ValueError`（核验 variant A）** | `try/except` ⇒ `bad_x` ⇒ G3.8 **FAIL** |
| 5 | `:1879` | `ratio = tpf / tpc` | `tpc == 0`（全部 timed block `requests == 0`） | `ZeroDivisionError` | `_finite_ratio` ⇒ `bad_x` ⇒ G3.8 **FAIL** |
| 6 | `:1886`/`:1887` | `x1s_slow_counts` → `float(r["duration_ns"])`（`:1466`） | timed 记录缺 `duration_ns`（**字段缺失**） | `KeyError` | `try/except` ⇒ `bad_x` ⇒ G3.8 FAIL |
| 7 | `:1901`/`:1902` | `x1s_windows` → `int(r["block"])`/`int(r["offset"])`/`int(r["duration_ns"])`（`:1486-1490`） | 同上缺键（**字段缺失**） | `KeyError` / `ValueError` | `try/except` ⇒ `bad_x` ⇒ G3.8 FAIL |
| 8 | `:1903` | `first_c / float(last_c)`、`first_f / float(last_f)` | 没有任何 client 达到 `per_client_timed=400` 行 ⇒ `last == 0`（**腿在但零 timed 样本**） | **`ZeroDivisionError`（核验 variant B）** | `_finite_ratio` ⇒ `bad_x` ⇒ G3.8 FAIL |
| 9 | `:1912` | `inv = 1.0 / val`（E1 反向哨兵） | `val == 0` | `ZeroDivisionError` | `and val` 守卫（`val==0` 时跳过反向哨兵；正向比较仍执行） |
| 10 | `:1916`-`:1918` | `x1s_e3`（`:1507-1508` `raise ValueError`；`:1502` `b["block"]`、`:1505` `b["throughput_qps"]`） | 无 timed block（`ValueError` 已捕）/ 缺键（`KeyError`）/ 非数（`TypeError`） | 只捕 `ValueError`；**`KeyError`/`TypeError` 逃逸** | `except (ValueError, KeyError, TypeError, ZeroDivisionError)` ⇒ `bad_x` |
| 11 | `:1929` | `declared.get("scenarios", {})` | `perf-results.json` 是数组/标量（**非法值**） | `AttributeError` | `isinstance(declared, dict)` 守卫 ⇒ G3.9 `NP` |
| 12 | `:1931`/`:1932` | `block.get("gate_sample_set")` | `scenarios[k]` 不是对象（**非法值**） | `AttributeError` | `isinstance(block, dict)` 守卫 ⇒ G3.9 `FAIL` |
| 13 | `run_r84:4745` → `x1_round_stats:1589` → `cluster_bootstrap_quantile_ratios:1551` → `percentile_linear:413` | `raise ValueError("percentile of empty")` | X1S 腿有 timed block 但 `raw.jsonl` 无行（**清单外形态**） | `ValueError`（**v5 本轮实跑新发现，v4 未列**） | `_guard_gate("concurrency_x1", …)` |
| 14 | `run_r84:4741` → `g2_data:4061` | `int(r["block"])`（`blocks = {int(r["block"]) for r in timed}`） | X1S raw 行缺 `block`（**清单外形态**） | `KeyError` | `_guard_rows("G2", …)` |
| 15 | `g3_data:1802`（`read_json(perf_path)`） | 整文件 JSON 解码 | `legs/perf-results.json` 非法 JSON（**v6 夹具 ④**） | `JSONDecodeError` ⇒ 整条 G3 采集器 | `_guard_rows("G3")` ⇒ 一行 **`G3.0` NOT_PROVEN**（`reason=None`；在 `gate_mapping` 第 (5) 步按 **`NP-INSTRUMENT`** 计——见 §1.D3 第 4 条的 v7 定案；实测 §10.11(8.2)） |
| 16 | `g3_data:1814`（`by_key.setdefault(…, leg.round, …)`）→ `Leg.round:1328` | `int(leg_txt/meta["round"])` | `leg.txt`/`meta.json` 的 `round` 非整数（**v6 夹具 ③**） | `ValueError` ⇒ 整条 G3 采集器 | 同上 ⇒ **`G3.0` NOT_PROVEN（`reason=None`，按 `NP-INSTRUMENT` 计）** |
| 17 | `slot_layout_state:1783` | `(meta["status"]).strip()` | `meta.status` 是对象/数字（**v6 夹具 ②**） | `AttributeError`（**v5 新增代码**） | v6：全函数 ⇒ `third` ⇒ `G2.17` **FAIL**（§3.6 的既有第三态分类） |
| 18 | `slot_layout_state:1785` | `int(meta["rerun_index"])` | `rerun_index="abc"`（**v6 夹具 ①**） | `ValueError`（**v5 新增代码**） | 同上 ⇒ `third` ⇒ `G2.17` **FAIL** |
| 19 | `evaluate_campaign:4638` → `_group_by_key_round:4263` → `Leg.round:1328` | `int()`（同上） | 任一腿 `round` 非整数（**v6 夹具 ③**） | `ValueError` 逃逸到模块级守卫（无 `GATES`、无 JSON） | v6：**逐腿容错**（记 `leg:<id>:round` 并跳过该腿）⇒ 其余门正常求值；`instrument_errors` 非空 ⇒ `G6.18` **FAIL** ⇒ `NP-VOID` |
| 20 | `evaluate_campaign:4641` | `read_json(perf_path)` | `perf-results.json` 非法 JSON（**v6 夹具 ④**） | `JSONDecodeError` 逃逸 | v6：`_campaign_prologue` 兜底 ⇒ `declared={}`（该值在 `evaluate_campaign` 内本来就不参与求值），`not_run` 仍按**文件存在性**；`G6.18` **FAIL** ⇒ `NP-VOID` |
| 21 | `Leg.__init__`（`meta.json`） | `read_json` | `meta.json` 不可解析（**v6 夹具 ⑤**） | `JSONDecodeError` 逃逸到模块级守卫 | v6：`Leg._load_field` 逐文件容错 ⇒ `meta={}` + `leg:<id>:meta.json` 报告；`G5.2`/`G5.4` 与 `G2.17` 走各自既有 FAIL 分支 ⇒ `FAIL`（实测 §10.11(8.2)） |
| 22 | `Leg.__init__`（`raw.jsonl`） | `read_jsonl` | `raw.jsonl` 不可解析（**v6 夹具 ⑥**） | `JSONDecodeError` 逃逸 | v6：`Leg._load_rows` 逐文件容错 ⇒ `raw=[]` + 报告；`G6.18` **FAIL** ⇒ `NP-VOID` |

**这 22 行给出三个结论，v6 的设计必须同时满足**：
(a) 第 1–12 行**逐点加固**，让每一条都落回它自己的既有分支（因此标签可预测、§4.1 的 30 行不变）；
(b) 第 13/14 行说明**崩点不可穷举**，所以必须有 `_guard_gate`/`_guard_rows` 的 `try/except` 兜底——
"逐点枚举 + 只做逐点"正是 v4 漏掉 `:1877`/`:1903` 的原因，也是它以为"修 5 处就够"的原因；
(c) **第 15–22 行是 v5 的教训（B-1）**：v5 把兜底只做到了 `run_r84` 的四个采集器，而
`data.append(g2_17(legs))`、`evaluate_campaign` 的**前导段**（`gate0_x1` / `_group_by_key_round` /
`read_json(perf-results.json)`）与 `Leg.__init__` 都在这张网之外；其中第 17/18 行更是 **v5 自己新增的代码**。
所以 v6 的兜底必须覆盖**采集器之外的三个层次**（§1.D3 第 8–13 条）：分类器本身全函数、
门块区整体兜底、腿装载容错，并且**终端的四行输出对每条路径都成立**（否则 S-A 仍然不成立——
B-1 的四个形状正是 exit 2 且没有 `GATES`/`MERGE_ALLOWED`/JSON）。

**逐点加固后的落点自检（不许出现 FAIL→PASS）**：G3.7 只会从 `PASS`/`FAIL` 变成 `NP-INSTRUMENT`（更弱）；
G3.8 只会从 `PASS` 变成 `FAIL`（更严）；G3.9 只会从 `PASS` 变成 `NP`/`FAIL`（更弱）。任何形态都不会
把 rev11 的 `FAIL` 变成 `PASS`——rev11 在同样的形态下是**崩溃**（无标签），不是 `PASS`。

- **为什么不放松**：`_guard_gate` 把「崩溃」变成「该门 NP + G6.18 FAIL」，只增加 NP/FAIL；
  `merge_permitted` 在 `instrument_errors` 非空时返回 False；`_write_json_out` 只改报告出口，不改任何门。
- **验证**：`V18` 崩溃免疫矩阵（§5.3，**25** 个输入逐项列名/期望退出码；v6 的四个 B-1 形状是第 22–25 项）；`T37`（`arm_latency_metrics([]) is None`；
  `_guard_gate` 捕获异常并写 `instrument_errors`，且 `CheckerError` 仍逃逸；`merge_permitted` 在非空/6 门缺失时为 False）；
  **`T48c`（v5 新增）**：对 D3.6 的前 12 行各构造一个最小 fixture，断言 `g3_data` **不抛**且落点与表里一致，
  再对第 13/14 行断言 `_guard_gate`/`_guard_rows` 接住并写出 `instrument_errors`；`T45`
  （`--json-out` 指到 `$HOME` 或证据目录 ⇒ 判决行仍存在 + `JSON_OUT: refused` + 退出码符合 §0.4）。
- **影响面**：5 个 `arm_latency_metrics` 调用点、`g3_data` 的 12 个崩点、4 个采集器、6 个门、模块级守卫、
  `--json-out`、退出码。**v5 实测影响**：同一份 rev11 84 腿证据，v4 形态 exit 2 且无 JSON；v5 形态
  exit 1 + `VERDICT: FAIL` + `--json-out`（§10.11 第 5/6 组）。
- **判据依据**：`NP-INSTRUMENT` / `not_proven_reasons` 的既有词汇；`verdict.merge_policy_override_v84`（任何 NP 不得合入）。

### D4（P1）`G6.17` LEDGER 路径与纪元范围

- **位置**：`check.py:3641` `git show <sha>:legs/LEDGER.jsonl`（**仓库根**相对路径硬编码）；
  `:3619-3636` `git log --first-parent --reverse` 后匹配 `^r84-leg:`，把前置纪元提交也编入 1..n；
  `:3670-3672` `len(lines) != len(leg_commits)` 再罚一次。真实 LEDGER 在 `$D/rev11/legs/LEDGER.jsonl`。
- **根因**：两处「路径假设」+ 一处「纪元假设」。rev11 的 dry-run 让 `legs/` 直接位于干跑仓库根，
  所以 G6.17 从未在真实相对路径上被求值（N2）。
- **修复**：
  1. 路径：`rel = os.path.relpath(realpath(ledger_path), realpath(repo)).replace(os.sep, "/")`，
     用 `git show f"{sha}:{rel}"`。`rel` 必须为相对路径且不以 `..` 开头，否则 `NP_INSTRUMENT`（防止越界读）。
  2. 纪元范围：只保留 `r84-leg:` 且提交消息里的 `criteria_sha16` 与**活 `criteria.json`** 的 sha 前 16 位相等的提交；
     不等的提交不进入本纪元计数（若它显式声明了本纪元 `freeze=` 而戳不符 ⇒ **FAIL**）。
  3. 计数：`len(lines) == len(this_epoch_commits)`（不再与全局提交数比较）。
  4. 保留 `:3649-3670` 的三条断言（第 k 个 blob == 最终前 k 行 / blob 行数 == k / 行内 leg_id == 提交 leg），逐字不动。
- **为什么不放松**：(a) 路径修正让工具去**真实位置**读字节（从「读不到 ⇒ 全 FAIL」变成「读得到 ⇒ 逐行验证」）；
  (b) 纪元过滤的判据是**冻结身份**（`criteria_sha16`/`freeze=`），前置纪元的 LEDGER 在**不同文件**里，
  把它们计进本纪元的行号索引本身是作用域错误；(c) 新增的「戳不一致 ⇒ FAIL」是纯收紧；(d) 计数等式仍在。
- **验证**：`--self-test T33` 扩展为三个用例（真实相对路径 PASS / 第 3 行被改写 FAIL / 插入一条外部 `freeze=` 的提交
  不影响本纪元计数但戳不一致 FAIL）；`T41`（3 条不同 `criteria_sha16` 的 `r84-leg:` 提交，本纪元计数只算 1）；
  §4.1 重放中 `G6.17` 必须 PASS。
- **影响面**：`g6_ledger_prefix_replay`、G6.10 的 per-leg 窗口、§4.1 第 17 行。
- **判据依据**：`preregistration_v84.rule_8` + `rerun_layout.commit_prefix.rule`（`r84-void:` 不参与 per-leg 窗口）。
- **本轮实测（可复算）**：first-parent 上 `r84-leg:` 提交的 `criteria_sha16` 计数为
  `a31caaac7ae7f9c0:35`（rev8）+ `b0ba48200f155296:12`（rev9）+ `f0fa8cf8f7cf3fa1:84`（rev11）= **131**；
  只取 `f0fa8cf8…` 的 84 条提交，对 `…/rev11/legs/LEDGER.jsonl` 逐条 `git show <sha>:<rel>` 比较，
  **84 checked / 0 violations / final 84 lines**。错误路径（全局 131 条对 84 行）会得到 131 violations。

### D5（P1）空 `raw_sha256` 被 G6.8 判 FAIL（只改文案与分类文字）

- **位置**：`check.py:3241-3245`：`want = row.get("raw_sha256"); if not want: anchor_bad.append("%s: raw_sha256 missing")` → `G6.8` FAIL。
  生产者在无 `raw.jsonl` 时写 `null`（`r84_campaign.py:144`）。
- **根因**：G6.8 把「文件不存在且行内声明为 null」与「行内声明了 hash 但文件被删/不一致」压成同一个 FAIL。
  前者是**证据缺失**，后者是**篡改**。
- **修复**（**只改消息与分类文字，不改严重度**）：
  1. `anchor_bad` 分两个 list：`missing_evidence`（行内 null **且** 文件确实不存在）与
     `integrity_bad`（声明了 hash 但文件缺失/哈希不符；行内 null 但文件存在）。
  2. 状态**仍为 FAIL**（不变），文案分别写 `raw.jsonl absent and raw_sha256=null (evidence missing; NP-VOID channel)`
     与 `raw_sha256 declared but file missing/mismatch (integrity)`。
  3. 重复 `leg_id`、未知 leg、行缺失仍进 `anchor_bad` 的 integrity 分支（逐字不变）。
- **为什么不放松**：G6.8 的状态与判定集合一个字节不改；只让复核者能区分「缺失」与「篡改」。
- **验证**：`N18`（空 `raw.jsonl` + `raw_sha256=null` ⇒ FAIL 且文案含 `NP-VOID channel`）；
  `N19`（声明 hash 但删文件 ⇒ FAIL 且文案含 `integrity`）；§4.1 第 15 行仍 FAIL。
- **影响面**：G6.8 的 evidence 文案；不影响标签。
- **判据依据**：`revision_9.void_conditions_v84[1]`（V12 的 `raw_sha256` 内容锚）。

### D6（P1）`perf-results.json` 缺失导致 G6.7 / G3.7 后效

- **位置**：`check.py:1801-1805`：`declared = read_json(perf_path) if os.path.isfile(perf_path) else None`；
  `if declared is None: return [np_("G3.7", … "collection missing")]`——**提前 return** 使 G3.8/G3.9 不运行。
- **根因**：修复 D2 之前 `perf-results.json` 必然缺失；早退把「一个门 NP」扩大成「三个门都不存在」。
- **修复**：
  1. 由 D2 保证文件存在（主修复）。
  2. `g3_data` 的早退改为：`declared_absent = declared is None`，`declared = {}`，然后**继续执行** G3.8/G3.9
     （`declared={}` 时 `_declared()` 返回 `(None, None)`，不会抛）。**G3.7 只发一条行**（v5 明确）：
     `if declared_absent: out.append(np_("G3.7", "…absent…"))` / `elif mismatches: …` / `elif missing: …` /
     `else: ok(...)`——否则早退行与"没有声明值"行会给同一个 id 发两条 `G3.7`，违反 `T39`
     （行数 == 唯一 id 数）并让 §4.1 第 8 行无法逐字比对。
     **这一条与 D3.6 是同一个修复的两面**：早退删掉之后，`g3_data` 必然进入 X1S 段（`:1871`），
     于是 `:1877`/`:1903` 成为新的第一崩点——**必须先有 D3.6 的逐点加固，D6 才能成立**；
     反过来只做 D3.6 不删早退，第 10 项（腿在但零 timed 样本）仍然进不了 X1S 段。
  3. G6.7 不变（它只是如实报告声明缺失）。
- **为什么不放松**：修好生产者后 G3.7 才有值；把 G3.8/G3.9 从「不运行」变成「运行」是**扩大**检查范围。
  在 rev11 重放上 G3.8 因此变成 **FAIL**（不是 PASS），已登记 §4.1 第 9 行。
- **验证**：§4.1 第 8/9 行；`N20`（删 `perf-results.json` ⇒ G3.7 NP，**且** G3.8 FAIL / G3.9 NP 仍出现）。
- **影响面**：G3.7/G3.8/G3.9；§4.1 第 8/9 行。
- **判据依据**：`r84-criteria-delta.md §10.1` + `NP-INSTRUMENT` 词汇。

### D7（P1）8 条 H1 `metrics.after` 为空

- **位置**：`legrun.py:560` `document["metrics_after"] = snapshot(stack)`（在 `try` 末尾）；
  `:623-626` 的 `except Exception` → `fail.append("harness_exception")`；
  `finally`（`:627` 起）第一句就是 `document["stop"] = stack.stop()`，**快照被跳过**，
  `metrics.json` 写成 `{"after": null}`。实测 8/8 H1 腿 `meta.json` **没有** `metrics_after` 键（不是 `{}`）。
- **根因**：快照位置依赖控制流而非生命周期。
- **修复**：在 `finally` 的**第一句之前**插入：
  ```
  if "metrics_after" not in document and stack_running(stack):
      document["metrics_after"] = snapshot(stack)      # 允许失败，失败则记 metrics_after_error
      document["metrics_after_stage"] = "exception"
  ```
  正常路径补 `document["metrics_after_stage"] = "normal"`。`snapshot()` 自身异常必须被捕获并写
  `metrics_after_error`（绝不吞掉：写入 meta 并让 G5.3 判 FAIL）。
- **为什么不放松**：**v3 明确取消 v2 的「崩溃但已归零 ⇒ G5.3 PASS」**。G5.3 的判据与严重度不变，
  且新增一条**更严**的规则：`metrics_after_stage == "exception"` ⇒ G5.3 **FAIL**（无论数值是否为零）。
  异常路径的快照只用于诊断，不改变标签。正常路径（`stage=="normal"`）逐字沿用 rev11 的 G5.3。
- **验证**：注入式测试（`legs/scripts/tests/test_producer.py`）用假 `stack` 触发异常路径，断言
  `metrics_after` 与 `metrics_after_stage=="exception"` 都被写出，且 `G5.3` 仍 FAIL；
  `M-R12-12`（抽掉 `metrics_after`，回到 rev11 形状）⇒ G5.3 FAIL；§4.1 第 11 行仍 FAIL。
- **影响面**：8 条 H1 的 `metrics.json`/`meta.json`；G5.3；§4.5 第 13 行。
- **判据依据**：`G5.3` 的既有判据（`absent ⇒ FAIL`、非 0 ⇒ FAIL）+ 本设计的 `exception ⇒ FAIL`（纯收紧）。
  **如实登记**：v2 的「G5.3 单行 FAIL→PASS」被**消除**，不是被披露后接受。

### D8（P1）B1 16 腿 **56** 个不同 `response_masked_sha256`（+8 条空 sha）

- **位置**：`rev11/legs/b1-json-pipeline-*/raw.jsonl`（16 条腿）与 `check.py:2905-2917`（G5.7 的比较集合）、
  `runner.py:544-554`（参考池）。
- **实测（本轮独立复算，v1 的 57 已改正；v1 核验报告的 4799–4806 也错）**：16 条 `b1-json-pipeline-*` 腿共 **960** 条 timed 样本：
  - `outcome=="ok"`：**398** 条，只有 **1** 个 sha（`49efd750d68d37da967b9cb5c095e2d255054ac83755400bf5feb5f2ffd0ecd9`）；
  - `outcome=="mismatch" / error_code=="masked_bytes_mismatch"`（`status=200`）：**254** 条，**与成功类同 sha**（不是字节变了，是**参考值错了**）；
  - `outcome=="error" / error_code=="quota_exceeded"`（`status=200`）：**300** 条，**55** 个不同 sha，
    `response_bytes` 实测 **4,443–4,879**（中位 4,803.5）；
  - `outcome=="http_error" / error_code=="quota_exceeded"`（`status=429`）：**8** 条，
    `response_masked_sha256=""`、`mask_spec_id=""`、`response_bytes=211`。
  ⇒ **非空并集 = 1 + 55 = 56**；把 8 条空值计作 1 个值才是 57。
  checker 自己的输出也是 56，并把 8 条空值单列为 span/accounting 问题（`$D/rev11-run/campaign-verify/diag_gates.out:10`）。
- **根因**：三段如下。
  1. **D10**：B1 的 2.0 s 停顿从未生效 → 60 样本 × 20 execute 连续打满 500 rps 桶 → 配额拒绝。
  2. `runner.py:544-554 _prior_masked_sha_differs` 用「本腿内**任意**先前样本」当字节参考，**包括 void/error 样本**；
     一旦某个 quota 回复先入参考，其后所有成功样本被误判 `masked_bytes_mismatch`
     （254 条；它们的 sha 与成功类完全相同，可证「字节没变、参考错了」）。
  3. `check.py:2905-2917`（G5.7，段首 `:2881`）把**所有** timed 记录（含 void 腿）纳入「每场景一个 sha」的比较集合
     （`:2908` 建集合、`:2917` 判多值；实测 56）。
- **修复**：只改生产者，不动 G5.7 严重度。
  1. 修 D10（key 修复）。
  2. `_prior_masked_sha_differs` 的参考池限定为「可比较样本」：`m.outcome == "ok"` 且
     `m.response_error_entries in (0, None)`。
  3. 新增 Gate 0-B1 前置（§2.2）与 campaign 内 `G2.15`（§1.D10）——任何 B1 腿出现 429/quota 即 VOID，
     与 `legrun` 的现行分类一致，只是把它变成**可核验**的门。
- **为什么不放松**：G5.7 的判定集合、比较方式、严重度**一个字节都不改**。rev12 自己的 campaign 里，
  无配额拒绝 ⇒ 每场景恰好 1 个 sha ⇒ G5.7 自然 PASS（这是「证据干净」，不是「检查放松」）。
  在 rev11 重放里 B1 仍有 56 个非空 sha **且** 8 条空 sha ⇒ `G5.7` 仍 **FAIL**（两个独立成因，均可归因）。
- **验证**：`M-R12-02`（干净 B1 腿某样本 masked sha 改一位 ⇒ G5.7 FAIL，证明放宽参考池没有削弱检测）；
  `M-R12-03`（把 quota 回复塞回参考池首位 ⇒ 该腿产生 `masked_bytes_mismatch`，证明旧行为可复现，即修复针对的是真原因）。
- **影响面**：16 条 B1 腿、G5.7、G2.15、Gate 0-B1。
- **判据依据**：`performance.void_conditions[4]`（字节不变量按闭集掩码后逐字节相同）+
  `performance.response_entry_invariant.void_interaction`（VOID 腿不被二次判 FAIL）+
  G5.8 的既有先例（`check.py:2959-2971` 只对 `outcome in (None,"","ok")` 的样本求值，注释原文「owned by the void/fail tables」）。

### D9（P1）H1 `0 timed != 20`

- **位置**：`check.py:4040-4047`（G2.10 的 per-leg timed 计数循环：`:4041 bad_samples = []`、
  `:4045 got_n = len(leg.timed_samples())`、`:4047` 追加不符项）+ `:4070-4072`（G2.10 的 ok/bad 输出）；
  期望来自 `thresholds.json.derived_limits.timed_samples_per_leg`（H1=20）。
- **根因**：D1 的下游（harness 崩在构造测量记录之前，`raw.jsonl` 根本没写）。
- **修复**：无（G2.10 已正确）。由 D1 保证样本存在。
- **为什么不放松**：不动。
- **验证**：§4.1 第 4 行 `G2.10` 必须 **FAIL**（8 条 H1 `0 timed != 20`），且证据文字里的腿 id 列表非空
  （实测来源：`count_np.out` 的 `H1 legs: 8 timed samples: 0` 与 `full_rows.out` 的 G2.10 行）。
- **影响面**：G2.10、H1 门。
- **判据依据**：`derived_limits.timed_samples_per_leg` + `statistics_v84`。

### D10（P1）`PACING` 恒为 `(0, 0.0)`

- **位置**：`legrun.py:64-66` `PACING = {("B1.batch-20","json-pipeline"): (B1_PACING_BLOCK_SAMPLES, B1_PACING_PAUSE_SECONDS)}`
  （**元组键**）；`:507` `pause_every, pause_seconds = PACING.get(scenario, (0, 0.0))`
  （**字符串** `scenario`，由 `:240` 从 `--scenario` 赋值，形如 `"B1.batch-20"`）。
  停放机制本身完好：`runner.py:303-306 _pause_between_blocks` 对 `phase=="timed"` 生效。
- **根因**：键类型不一致。后果可测：16/16 B1 腿 `meta.timed_seconds` 实测 **1.42–1.54 s**
  （应有 ≥4.0 s 停顿 + 测量时间）。
- **修复**：
  1. `:507` 改为 `PACING.get((scenario, protocol), (0, 0.0))`。
  2. **硬断言**：若 `(scenario, protocol)` 属于 `PACING` 的键空间而查表落空 ⇒ `raise SystemExit`
     （防止再次静默降级）。
  3. `document["pacing"] = {"blocks":3,"block_samples":20,"block_pause_seconds":2.0,
     "resolved":[pause_every,pause_seconds],"timed_seconds":…,
     "pause_observed":[{"after_sample":k*block_samples,"seconds":<measured>} …]}`，并写进 `leg.txt` 与 `meta.json`。
  4. `check.py` 新增 **`G2.15`**（六个子断言，全部取自判据，无新数字）：
     (a) `meta.pacing` 存在；
     (b) `pacing.{blocks,block_samples,block_pause_seconds}` == `criteria.performance.b1_pacing.schedule`；
     (c) `pacing.pause_observed` 恰有 `blocks-1` 条，每条 `seconds >= block_pause_seconds` 且
         `after_sample == k*block_samples`；
     (d) `meta.timed_seconds >= (blocks-1) * block_pause_seconds`（**R3：只用停顿下界，不加入测量时间**）；
     (e) `sum(timed duration_ms)/1000 <= meta.timed_seconds`（单侧一致性：测量时间不可能超过墙钟，
         **不会惩罚更快的候选**）；
     (f) 缺失或不符 ⇒ **FAIL**。
- **为什么不放松**：这是把判据里已冻结、但**从未被执行**的测量条件变成可核验的门（纯收紧）。
  `G2.*` FAIL 按 gate_mapping 第 (2) 步折成 `NP-VOID`，不会产生 PASS。
- **验证**：`T47a`（构造一条 B1 记录：`pacing` 缺失 ⇒ G2.15 FAIL；补上 schedule 且 `pause_observed` 两条 ⇒ PASS；
  把 `timed_seconds` 设成 3.9 ⇒ (d) FAIL）；§4.1 第 5 行 FAIL；`N?` 不占 12 条变异预算（G2.15 是生产者测量条件，不是统计变异）。
- **影响面**：16 条 B1 腿、`meta.pacing`、`leg.txt`、G2.15、Gate 0-B1。
- **判据依据**：`performance.b1_pacing.schedule`（实测：`blocks=3`、`block_samples=20`、
  `block_pause_seconds=2.0`、`warmup_samples=1`）。

### D11（P1）Gate 0 X1 缺失

- **位置**：`check.py:4406-4416` `gate0_x1` 在 `legs/_gate0-x1-run1|run2` 缺失时返回
  `(True, "Gate 0-X1 runs missing … => NP-INSTRUMENT", {})`；`_gate0_run` 本体 **`4347-4403`**
  （v1 写的 4347-4412 已改正）。rev11 的 `legs/` 下**无**这两个目录（本轮 `ls -d` 无匹配）。
- **根因**：rev11 从 rev10 继承 Gate 0-REAL 的冻结件，但 Gate 0-X1 从未被采集进任何包。
- **修复**：
  1. 新增采集器 `legs/scripts/gate0_x1.py`（**新文件**，§2.0）：调用与 X1S 腿**同一个** sustained driver，
     产出 `legs/_gate0-x1-run{1,2}/{summary.json,raw.jsonl,run.json}`。`summary.json` 必须带
     `blocks[].{requests,wall_ms,warmup}`、`warmup_blocks`、`block_gap_seconds`、`initial_refill_seconds`、
     `calibration.{requests,failures}`、`concurrency`（`_gate0_run` 逐字段要求；已用 rev11 的
     `x1s-*/soak/summary.json` 实测这些键全部存在）。
  2. `run.json` 记录：端口、`launcher_stop`（clean / `terminal_proof_written` / `unresolved_operations=false`）、
     `audit_chain`（head==tail）、`platform_sha256` / `worker_sha256`、`synthetic: false`、`start_utc`/`end_utc`。
  3. 新增 `gate0/x1/manifest.json`（**被 MANIFEST 收录**）记录两个 run 目录的
     `summary.json`/`raw.jsonl`/`run.json` 的 sha256 与行数。
  4. `check.py` 新增 **`G1.13`**（**帧感知，不是 SKIP**）：
     - `dryrun` 帧：两个 run 目录存在、`run.json.synthetic == true`、形状合法（`summary.json` 键齐备）；
     - `package` 帧：两个 run 目录存在、`synthetic == false`、每个文件 sha 与 `gate0/x1/manifest.json` 一致、
       端口不落在 25000–25083；
     - `replay` 帧：按 `rev11/legs` 的实测（无两个目录）⇒ **FAIL**（§4.1 第 21 行），不是 SKIP；
     - 任一不符 ⇒ **FAIL**。
  5. 新增 `legs/scripts/gate0_b1.py`（**新文件**，§2.0）：同形状采集 3 条 B1 腿到 `legs/_gate0-b1-run{1,2,3}/`，
     并写 `gate0/b1/manifest.json`；`G1.14` 按同一帧语义校验。
- **为什么不放松**：Gate 0-X1 是判据 `performance.gate0_x1_instrument` 的**开测前置**；补采它让
  `concurrency_x1`/`soak` 从「先天 NP-INSTRUMENT」变成「可求值」。新增的 `G1.13`/`G1.14` 只可能让
  「伪造/缺 Gate 0」变 FAIL；`dryrun` 帧的 `synthetic:true` 不是跳过，而是**不同的断言集合**。
- **验证**：Gate 0-X1 采集后 `concurrency_x1` 与 `soak` 必须从 `NP-INSTRUMENT` 变为 PASS/FAIL/NP-EFFICACY 之一
  （§6.3 逐条登记实测值）；`M-R12-04`（`run.json.synthetic` → true 在 `package` 帧 ⇒ G1.13 FAIL）；
  `V20`（dryrun/package 各 2 例，`G1.13`/`G1.14` 的正反状态互斥）。
- **影响面**：`concurrency_x1`、`soak`、G1.13、G1.14、Gate 0 端口段 25110–25129。
- **判据依据**：`performance.gate0_x1_instrument.run` + `.checks`（三个数值：`repeat`/`slow_rate`/`idle_gap`，
  阈值 `gate0_repeat=0.1`、`gate0_stall=0.35`、`gate0_idle_gap_max_seconds` 全部来自 `thresholds.json`）。

### D12（P1）重跑未实现 + LEDGER schema 缺字段

- **位置**：`r84_campaign.py:135-157 append_ledger` 实测写出 **10** 个键
  （`leg_id/scenario/arm/round/index/start_utc/end_utc/raw_sha256/soak_raw_sha256/raw_equals_soak`），
  **无** `rerun_index`/`void_attempts`/`commit`；全文件无 `r84-void:` 提交路径、无同槽位重试
  （`closing()` `:246` 也只做聚合+提交）。判据侧要求见 `performance.rerun_layout`
  （`budget.max_reruns_per_slot=2`、`max_attempts_per_slot=3`、`slot_layout.void = void/attempt-<k>/`、
  `ledger.fields` **12 项**、`meta_fields` 的 `void_attempts[]` **六键**）。
  checker 侧：`G6.14`/`G6.15`（`check.py:3283-3339`）只在 `lr is not None` 时比 `rerun_index`，
  因此**缺字段静默通过**（RB-4）。
- **根因**：rev9 把重跑**布局**写进判据、checker 也实现了锚，但生产者从未实现；
  `ledger.fields` 的 12 项**在 rev11 也从未被校验**。
- **修复**：见 §3（含两条不动点 **H-22/H-23**、R2 的提交粒度选择、**新增 `G6.20`** 校验 12 键与六键）。
- **为什么不放松**：实现的是判据已冻结的机制；§3.5 证明它**不能**让统计 n 膨胀、不能产生第二条同 `leg_id` 的 LEDGER 行；
  `G6.20` 只增加「缺字段 ⇒ FAIL」。
- **验证**：§3.5 三重保证 + `T21`（G6.14/G6.15 的 void 锚正反例）+ `T47`（账目）+ `M-R12-08/09` + `N26`。
- **影响面**：`r84_campaign.py`、LEDGER、`meta.json`、G6.14/G6.15/G6.20、§3 全部。
- **判据依据**：`performance.rerun_layout.ledger.fields` + `.meta_fields` + `.commit_prefix`。

### D13（P1）`harness_exception` 既非 fail 也非 void

- **位置**：`legrun.py:626` `fail.append("harness_exception")`；判据 `fail_conditions` 3 条
  （5xx/unknown/audit 断链/entry 记账）与 `void_conditions` 9 条 + `void_conditions_v84` 2 条（V11/V12）
  **都不含它**。
- **根因**：生产者的局部词汇与判据的封闭词汇表不一致；而 checker 侧既无崩溃免疫（D3）也无「样本缺失」的显式分类。
- **修复（不新增第 12 条 void 条件，也**不**新增 fail 条件；**不改变任何门标签**）**：
  1. `legrun.py` 继续把 `harness_exception` 写进**生产者自己的** `fail_reasons`/`meta`（诊断用途），
     **不把它翻译成判据词汇**。
  2. checker **不读** `meta.fail_reasons`（现状即如此）；门的 NP 来自**样本缺失**的既有路径：
     `arm_latency_metrics` 空池 → 该门返回 `None`；H1 的 `_simple` 在 `len(h1) != 2` 时返回
     `NOT_PROVEN/[NP-INSTRUMENT]`（`check.py:4631-4632`）；其他门由 `missing_fields` 进 `phase_b` B5 返回 NP。
  3. `_round_verdict_flags` 的 `fail_records`/`voids` **不包含** `harness_exception`（它只分类 raw 记录）；
     `complete_valid_set` 仍为 `not voids and not fails and bool(legs)`；新增的 `missing_fields` 让 B5 先于 B7。
  4. `G2.10` 因 0 timed != 20 仍 **FAIL**；`G3.7` 因缺 `perf-results.json` 仍 NP。
- **为什么不放松**：
  (a) **不是 PASS 路径**：样本缺失使该门 NP、`complete_valid_set` 不足以到 B7；
  (b) **不开重跑门**：`no_samples` 不在 `void_conditions` 闭集内，不产生 `PENDING_RERUN`；
  (c) **campaign 级仍关闭**：`G2.10` FAIL ⇒ `gate_mapping` 第 (2) 步 ⇒ `NP-VOID`；`merge_allowed=false`；
  (d) **不发明条文**：v1 的实现（`no_samples → fail_records → FAIL`）等于给 `fail_conditions` 加第 4 条，
      与判据的闭集冲突；
  (e) **与既有可观测一致**：rev11 的诊断输出里该门本来就是 `NOT_PROVEN ['NP-INSTRUMENT']`（`diag_gates.out:33`）。
  **与 v2 的关键差别**：v3 **不声称**「门级标签由 FAIL 改为 NOT_PROVEN」。rev11 的 H1 门本来就是 NP（RB-1）；
  v1 的 FAIL 是它自己发明的第 4 条 fail 条件，v3 不实现。§4.5 第 13b 行登记为「相对 rev11 无标签变化」。
- **验证**：`--self-test T46`（构造一条 0 样本 + `harness_exception` 的腿：`no_sample_legs` 含它、
  `fail_records`/`voids` 不含它、`missing_fields` 含它、门 `NOT_PROVEN(NP-INSTRUMENT)`、`complete_valid_set=False`、
  `G2.10` FAIL）；§4.1 重放期望 `non_inferiority_h1 = NOT_PROVEN(NP-INSTRUMENT)`，**永不为 PASS**；
  `M-R12-05`：把一条 H1 腿伪造成 20 条 timed 记录且 `response_cursor_rows=8625` ⇒ 该门必须变成**可求值**
  （证明修复不是靠「一律 NP」蒙过去的）。
- **影响面**：8 条 H1 腿、`non_inferiority_h1`、G2.10、§4.5 第 13b 行。
- **判据依据**：`fail_conditions` 与 `void_conditions` 是**闭集**；`verdict.merge_policy_override_v84`（任何 NP 不得合入）；
  既有同类先例：`check.py:3220-3222`（LEDGER 缺失 ⇒ `NP-INSTRUMENT`）、`:1804`（perf-results 缺失 ⇒ `(NP-INSTRUMENT: collection missing)`）。

### N1（非阻断）addendum 与 `phase_b` 的 B4/B5 优先级

- **事实**：`performance.verdict_rules_addendum_v84.NOT_PROVEN_triggers_add[0]` 说 Gate 0-X1 `instrument_limited`
  ⇒ `concurrency_x1` 与 `soak` **同时** `NP-INSTRUMENT`；但 `gate0_x1_instrument.asymmetry_note` 明确
  「在阶段 B 的 B5 求值，不能覆盖已成立的 FAIL」，`phase_b`（`check.py:1991-2024`）的顺序也是
  B4(`fail_cond`) 先于 B5(`instrument_limited`)。rev11 实测 `soak r2 = FAIL` 就是这一顺序的产物。
- **处置**：**保留现行顺序**（FAIL 优先），因为它更严；把该读法写进 `H-decisions.md`（**H-24**）与 `protocol.md §9`，
  并在 `--self-test` 新增 `T38` 把「instrument_limited 存在但 B4 成立 ⇒ FAIL」钉死。**拒绝对调**：
  那会把已成立的 FAIL 降级为 NOT_PROVEN，属放松。

### N2（非阻断）dry-run 不暴露真实路径与 Gate 0 缺失；生成器自校验过弱

- **事实**：干跑在 `/private/tmp/r84-rev10-dryrun` 与 `/private/tmp/r84-rev11-dryrun`（独立 `.git`）执行，
  `legs/` 在**仓库根**；其 `leg.txt` 实测 **148 行**（64 × `launcher_sha256: 0` + 64 × `fixture_sha256: 0` + 20 其他），
  而真实腿文件 `$D/rev11/legs/f1-json-pipeline-c-r1-1/leg.txt` 是 **36 行**
  （`launcher_sha256` 与 `fixture_sha256` 各 1 行；本轮实测 84/84 腿各 1 行）。
  因此 G6.17 的「真实相对路径 + 纪元过滤」、Gate 0-X1 缺失、以及 **B-1 的重复行缺陷**在干跑里结构上不可见（甚至被掩盖）。
- **处置（生成器 v3，`checks/fixtures/make_campaign_rev12.py`）**：
  1. 数据集落在 `$SCRATCH/docs/performance-review/<round-dir>/rev12/legs/`，与真实相对路径**逐字同形**。
  2. 记录键集合由 `Measurement` 的 dataclass 字段派生（D1.3），禁止手写键表。
  3. `_gate0-x1-run{1,2}` 与 `_gate0-b1-run*` 由**同一生产者函数**生成，并打 `synthetic: true`；
     `G1.13`/`G1.14` 在 `dryrun` 帧要求「存在 + synthetic=true + 形状合法」，在 `package` 帧要求
     「存在 + synthetic=false + sha 与 pin 一致」。
  4. **`leg.txt` 写出**：`launcher_sha256` / `fixture_sha256` 各写**恰好一行**，值取自生成器的注入表（`DRYRUN_BINARIES`），
     该表**同时**写入生成器自己产出的 `rev12/freeze.json.gate0.real_bodies.binaries`，使两者自洽
     （`G6.19` 因此在 dryrun 帧也能真求值，而不是靠跳过）；**显式单值写入**
     `handle.write("launcher_sha256: %s\n" % value)`，**绝不**写成依赖运算符优先级的表达式。
  5. **写完后自校验（比 v1 强，对应 B-1）**：重新解析自己写出的每个 `leg.txt`，断言
     (i) 键集合 == `legs/scripts/tests/fixtures/real-leg-schema.json`（**新文件**，从 rev11 真实腿
         `f1-json-pipeline-c-r1-1/leg.txt` 派生的 36 键快照 + 源文件 sha256）；
     (ii) **每个键恰好出现一次**（`len([l for l in lines if l.startswith(k+":")]) == 1`）；
     (iii) `launcher_sha256`/`fixture_sha256` 为 64 位小写 hex；
     (iv) **行数 == 键数**（即不存在重复行；rev11 的 84 条腿实测为 36 行 / 36 键，但该数字是**基线事实**、
          不是生成器常量——rev12 的键集由 `legrun.py:685` 的内联列表决定，含 D10 新增的 pacing 键）；
     (v) `meta.json` 的键集合 == 真实 `meta.json` 快照（`dataclasses.fields()` 派生）。
     任一不符 ⇒ 生成失败（非零退出），**不产出**干跑树。
  6. **不引用 `leglib.write_leg_txt()`**：该函数在 rev11 中不存在；真实写入是 `legrun.py:685` 的
     `(leg_dir / "leg.txt").write_text("\n".join([...]))`。生成器自校验的「真实生产者键集」以
     `real-leg-schema.json` 为快照，并以 `legrun.py:685` 的列表为唯一权威。
- **为什么不放松**：干跑只是 rehearsal，它的 `PASS` 从不作为判决；让它在**真实路径**上跑、并把「重复键/行数」变成硬失败，
  是把「干跑掩盖缺陷」变成「干跑暴露缺陷」。

### N3（非阻断）checker 重复产出同一 id（`G2.13` 一 id 两义）

- **已核实的事实**：`G2.13` 被两条**不同**断言共用：`:4035/:4037`（无 `<leg_id>-rerunN` 顶层目录）与
  `:4113/:4116`（`leg.txt` 与 `meta.json` 的 scenario/protocol/arm/round 一致）。
- **不宣称的**：v1 的「99 行 / 98 唯一」**未经实测**；rev11 的行级快照 `full_rows.out` 是 **97 行**
  （`PASS 90 / FAIL 6 / NOT_PROVEN 1`），但那只是 static+data 的子集，不等于全量行数。**因此本文档不写任何具体行数。**
- **处置**：后者改名为 **`G2.13b`**（沿用文件内已有的 `G1.2b`/`T2b` 命名风格）。`_group_of("G2.13b")=="G2"`，映射不变。
  `--self-test` 新增 `T39` 断言 `len(rows) == len({r.id for r in rows})`，并把实测的两个数字写进 `$D/rev12-run/design-selfcheck.txt`。
- **排期（v6 补，修 F-13）**：改名动作明确落在 **S5**（§6.1）的动作列，并在 S5 的出口检查里跑
  `T39`。证据：v6 原型（未改名）的 84 腿重放是 **101 行 / 100 唯一 id = `{'G2.13': 2}``（T39 红）；
  只把 identity 检查改名为 `G2.13b` 后是 **101 行 / 101 唯一 id**（T39 绿），且四条判决行
  （`GATES`/`VERDICT`/`MERGE_ALLOWED`/`EXIT_SEMANTICS`）逐字不变（§10.11(8.5)）。
- **为什么不放松**：只改名与新增自相等断言；`G2` 组映射与严重度不变。

### N4（非阻断 → 按 **R1** 升级为必做）Gate 0-REAL 冻结件是 rev10 继承

- **事实（本轮实测）**：`gate0/real-bodies/**` 是 rev10 采集、rev11 原样继承，**7 个文件逐字节相同**：
  `manifest.json`（54,621 B / `7830c33e…`）+ `records/G0-R{1..6}.json`（`1415abb7…`、`80dbee12…`、
  `704fa281…`、`8b08cb2a…`、`f04b5dac…`、`45f03c61…`）。`rev11/freeze.json.gate0.real_bodies.manifest_sha256`
  就是 `7830c33e…`（自洽）。**注意（RB-3）**：该 `manifest.json` **没有**逐文件 sha 列表；
  逐文件钉法只存在于 `rev11/MANIFEST.sha256:30-36`（**七行**，sha/行数/字节齐全，本轮逐条实测一致）。
- **处置（R1 原文落地）**：rev12 **按字节继承**，不重采、不覆盖；并补三件事：
  1. `H-decisions.md`（**H-25**）与包内文件 `rev12/gate0/real-bodies/INHERITANCE.json` **显式声明
     `source_epoch: r84-rev10` 与 `source_package_commit: ed9695f4…`**；
  2. 新增 checker 门 **`G1.15`** 校验逐文件 sha（见 §2.2 的 (a)(b)(c) 三条）；
  3. 在 `protocol.md §10` 写清「继承件是**解析器一致性输入**，rev12 不改解析路径」的理由（见 §2.2 末段）。
- **为什么不放松**：rev11 里这 7 个文件只被 `MANIFEST.sha256:30-36` 的**七行**保护；
  `G1.15(a)` 把保护升级为「文件集合 == MANIFEST 行集合 + 逐文件重算」，
  `(b)` 新增纪元声明与 rev10 package commit 校验，`(c)` 新增「解析路径未变」的指纹断言——三项都是纯收紧。

### N5（**阻断 → 已按 B-1 重定性**）生成器写出 **64 行** `launcher_sha256: 0`：这是真实缺陷

- **v1 的错误（仅在此引用被删除的错误定性）**：v1（405-410 行）把
  `checks/fixtures/make_campaign_rev11.py:521-522` 的 `handle.write("launcher_sha256: %s\n" % "0" * 64)`
  错误定性为「有意写入的固定值」（把 `"0"*64` 当作整体写入）。**这个定性是错的；v3 删除它，不再保留任何「任务书说法有误」式反否定。**
- **实测（三层证据，均可复算）**：
  1. **AST**：`ast.dump` 显示该实参解析为
     `BinOp(BinOp(Constant('launcher_sha256: %s\n'), Mod, Constant('0')), Mult, Constant(64))`
     —— 即 `(fmt % "0") * 64`（`%` 与 `*` 同优先级、左结合）。
  2. **求值**：`(fmt % "0") * 64` 的长度 **1,216**，非空行 **64**，唯一行集合 `['launcher_sha256: 0']`。
     若写成 `fmt % ("0" * 64)` 才会得到**单行** 64 个零（长度 82）。
  3. **端到端**：`/private/tmp/r84-rev11-dryrun/legs/f1-json-c-r1-2/leg.txt` 与
     `/private/tmp/r84-rev10-dryrun/…` 均 **148 行**（`launcher_sha256` 64 行 + `fixture_sha256` 64 行 + 20 行其他）；
     而真实腿文件 `$D/rev11/legs/f1-json-pipeline-c-r1-1/leg.txt` 是 **36 行**，
     `launcher_sha256`（第 17 行）与 `fixture_sha256`（第 18 行）**各 1 行**（本轮 84/84 腿复核）。
  ⇒ **rev11 复验的 F-1 结论正确；v1 的 N5 定性错误。**
- **缺陷归属（关键）**：缺陷在 **rev12 要新建的干跑生成器族**（`make_campaign_rev11.py` 是它的直接祖先）；
  **v3 不修改 `make_campaign_rev11.py` 的任何字节**（`sha256=8c4237fb0d0e36fc2882b59a66470bead571c1b358d3d1b9e1492c3fe2ac907c`，
  `git status --porcelain` 为空），只要求 rev12 生成器 `make_campaign_rev12.py` 用显式单值并自校验。
- **修复**：
  1. `make_campaign_rev12.py` 的 `leg.txt` 写入改为显式单值（`"%s" % value`，value 来自注入表）。
  2. `G6.19` 增加两条子断言：`leg.txt` 的每个键**恰好出现一次**（重复 ⇒ FAIL）；`launcher_sha256` /
     `fixture_sha256` 各恰好一行。
  3. `--self-test T44`：喂一个 64 行重复的 `leg.txt` ⇒ `G6.19` **FAIL**（并且 `parse_key_lines` 返回的 duplicates 列表非空）。
  4. 负向对照 `N25`：在干净干跑腿里把 `launcher_sha256` 行复制成 2 行 ⇒ `G6.19` FAIL；恢复后 PASS。
- **为什么不放松**：新增的是「重复键 ⇒ FAIL」与「每键恰好一行」两条断言，只可能把 PASS 变 FAIL；
  生成器改用显式单值**不改变任何判据**，只让干跑与真实生产者同形。§4.1 里 `G6.19` 的重放期望仍为 PASS
  （rev11 真腿 84/84 单行，本轮实测）。
- **验证**：`T44` + `N25` + §6.3 第 17 条（对 rev12 冻结包做一次「每键出现次数 == 1」的全量扫描，84/84 腿 + 干跑 84/84 腿）。

### N6（非阻断 → 本轮升级为必做）生产者自报的 void/fail 未被 checker 复核

- **事实**：`check.py` 从不读 `meta.preflight`（`grep -n "preflight" checks/check.py` 零命中），
  因此 `void_conditions[5]`（二进制/launcher sha 不符）、`[6]`（卷或端口复用）、`[3]`（fixture 不完整）、`[8]`（arm environ）
  **只由生产者自己申报**。对「本地租约撤销」这种以二进制与臂环境为核心的实验，这是关键信任缺口。
- **处置**：新增 **`G6.19`**（12 个子断言，逐条对应 `void_conditions[5][6]` 与 `arms`/`arm_environment_rules`）：
  `preflight.platform_sha256 == preflight.platform_sha256_frozen == freeze.json.gate0.real_bodies.binaries.platform.sha256`；
  `worker_sha256`/`worker_sha256_frozen` 同法（对 `worker_candidate`）；`fixture_sha256`/`_frozen` 对
  `gate0.real_bodies.binaries.seed_fixture.sha256`；`leg.txt.launcher_sha256`（**恰好一行**）对
  `gate0.real_bodies.binaries.launcher.sha256`；`preflight.port == plan 端口`；
  `port_listening_before == false`；`run_dir_exists == false`；`leg_dir_exists == false`；
  `worker_environ_observed.ok == true`；`leg.txt.{platform,worker}_sha256_{start,end}` 四值相等。
  `package` 帧缺 `preflight` ⇒ **FAIL**；`dryrun` 帧由生成器补齐同形 `preflight`（N2.3）。
- **为什么不放松**：纯收紧（新增一条证据链检查），并让 dry-run 更真实。
- **实测（rev11 重放为什么必然 PASS，本轮复算）**：84/84 腿上述字段都是**单值**且与 `freeze.json` 一致——
  `platform a51b5725…`、`worker b6952052…`、`launcher 10c44c8a…`、`fixture 092c2ad7…`（= `seed_fixture`）；
  `preflight.port` 与 `plan.txt` 的端口 **84/84 相符**；`port_listening_before`/`run_dir_exists`/`leg_dir_exists`
  **84/84 为 false**；`worker_environ_observed.ok` **84/84 为 true**；`leg.txt` 四戳 **1 组唯一值**。
  （**术语提醒**：`preflight.fixture_sha256` 在 rev11 里是 `seed_fixture.py` 的 sha，**不是**数据集哈希；
  `G6.19` 按这个既有事实比对，不重新定义名词。）

### N7（非阻断）`arm_selfcheck.py` 是死脚本，且其引用的规则在 rev11 不存在

- **事实（两条，均已核对）**：
  1. `legs/scripts/arm_selfcheck.py:24` `import g0lib`，而 `gate0/scripts/` 在 rev11 包里**不存在**
     （`ls gate0/` → 只有 `real-bodies`）⇒ 该脚本在包内**无法执行**。
  2. 其 docstring 写「A-arm self-certification (protocol.md §3 rule 3)」，但 rev11 的 `protocol.md` 与
     `H-decisions.md` **通篇没有**「A 臂 / self-cert / `validate_session` / 自证」任何字样（实测 `grep` 零命中）
     ——引用的是**更早 revision 的条款**。没有任何门依赖它（`check.py` 不读 `legs/_selfcheck`），
     `freeze.json` 只把文件名列进 `drivers` 清单。
- **处置**：按「删除优于兼容」把它**移出包与 `drivers.sha256`**，并在 `H-decisions.md` 写一条
  `N7: arm_selfcheck.py 已删除（引用条款不存在、包内不可执行、无门依赖）`。
- **为什么不放松**：删除的是一个从未被执行、且无法执行的脚本；没有任何检查因此变松（`G6.19` 是新增的收紧项）。

---

## §2 冻结流程与包结构修正

### 2.0 新增交付物（B-8 的完整规格；不得引用不存在的对象）

| 路径（rev12 包内） | 性质 | 规格（执行者必须按此创建） |
|---|---|---|
| `legs/scripts/tests/test_producer.py` | **新文件** | `unittest`；四组断言：① `Measurement` 字段表 ⊇ `real-leg-schema.json` 的键集；② 每条 `leg.txt` 每键恰好一行、行数==键数；③ `PACING.get((scenario, protocol))` 对 B1 解析为 `(20, 2.0)`，未知键在 `PACING` 键空间内查空 ⇒ `SystemExit`；④ `r84_campaign` 的 rerun 伪代码用假 `run_leg` 返回 `VOID,VOID,VOID` ⇒ 顶层 1 条终局 `leg.txt`/`meta.json`/`raw.jsonl` + `void/attempt-0,1` + `slot_exhausted=true` + `rerun_index=2` + `len(void_attempts)=2` + **无 `void/attempt-2`** |
| `legs/scripts/tests/fixtures/real-leg-schema.json` | **新文件** | 从 `$D/rev11/legs/f1-json-pipeline-c-r1-1/leg.txt` 派生的 36 键快照；字段 `{"source":"rev11/legs/f1-json-pipeline-c-r1-1/leg.txt","source_sha256":"<64 hex>","keys":[…36 键…]}`；**不是阈值**，不参与任何门比较 |
| `checks/fixtures/inject_rev12.py` | **新文件** | `import inject_rev10` 复用既有 17 条（`N01–N17` 逐字不动）；新增 `N18–N26` 九条；`--list` 打印 26 个 id；`--run --dry-run-root <dir>` 每个 case 复制独立树 + 独立 git + 注入；退出码 0 当且仅当所有注入后 checker 的标签/证据匹配期望 |
| `checks/fixtures/make_campaign_rev12.py` | **新文件** | 干跑生成器 v3：真实相对路径、`Measurement` dataclass 派生、显式单值 sha、`synthetic:true` 的 Gate 0-X1/B1（**经 S6 的 `leglib.write_gate0_frame(..., synthetic=True)` 写出**）、写完自校验（N2.5(i)–(v)） |
| `legs/scripts/gate0_x1.py` | **新文件（S12）** | Gate 0-X1 采集器：同一 sustained driver、2 个 run、`summary.json`/`raw.jsonl`/`run.json` 键集见 §1.D11.1–2；用 `leglib.write_gate0_frame(..., synthetic=False)` 写 package 帧 |
| `legs/scripts/gate0_b1.py` | **新文件（S12）** | Gate 0-B1 采集器：3 条 B1 腿、同形状 `summary.json`/`raw.jsonl`/`run.json`、`synthetic:false`；同样经 `leglib.write_gate0_frame` |
| `legs/scripts/aggregate_selfcheck.py` | **新文件** | 6 种退化腿集（全空/只有 C 臂/只有 warmup/raw 缺 `duration_ms`/仅 1 腿/84 空腿）⇒ 三文件都写出、`kind=="performance-results"`、§10.1 顶层键齐备、退出 0 |
| `scripts/make_rev12_freeze.py` | **新文件** | 三段：`--stage pins`/`manifest`/`finalize`；pins 的条数从活文件现算，不手写 |
| `scripts/selfcheck.py` | **新文件（rev12 副本）** | rev11 `selfcheck.py` 的副本 + S13–S19（S13 Gate 0 manifest；S14 check-pins；S15 两段 diff=3；S16 INHERITANCE files；S17 预登记 JSON 与 §4.1 表一致；S18 新增交付物存在；S19 无未转义表格管道） |
| `gate0/real-bodies/INHERITANCE.json` | **新文件** | 见 §2.2 schema；`source_package_commit=ed9695f4fc28f7824430f21f405dcbcb7bb852f7` |
| `gate0/x1/manifest.json`、`gate0/b1/manifest.json` | **新文件** | 各记录覆盖文件的 sha256/行数/字节；各占一行 `MANIFEST.sha256` |
| `replay-expectations.json` | **新文件（S1 预登记）** | §4.1 的 30 行机器可读版；schema `r84-rev12-replay-expectations/v1`；`rows[]` 含 `n/id/expected/source`；本文件 sha256 记入 `protocol.md` 附录 |
| `checks/check.py` 的 `_guard_gate` | **新函数** | 见 §1.D3.2；`instrument_errors` 是**新报告字段**（rev11 不存在） |
| `legs/scripts/leglib.py` 的 `write_gate0_frame(run_dir, scenario, synthetic, blocks)` | **新函数（S6 / commit #5）** | Gate 0 帧的**唯一**写出函数：`synthetic=True` 供 S10 的干跑树，`synthetic=False` 供 S12 的真实采集器；统一 `summary.json`/`raw.jsonl`/`run.json` 键集与 `synthetic` 字段。**它是 S10 的输入，早于 S10**（见 §6.1.1），因此 S10 不需要 S12 的文件 |
| `checks/check.py` 的 `EXIT_NOT_PROVEN = 5` / `EXIT_PENDING_RERUN = 6` / `EXIT_BY_SEMANTICS` | **新常量 + 新投影（S4）** | 7 个语义 → 退出码的**唯一**总函数：`{"PASS":0,"FAIL":1,"CHECKER_ERROR":2,"NO_LEGS":3,"DRIFT":4,"NOT_PROVEN":5,"PENDING_RERUN":6}`；rev11 只有 0…4。§0.4 的每一行都必须由它派生（**v5 补，修 F-6**） |
| `report["exit_semantics"]` + `EXIT_SEMANTICS:` 行 | **新报告字段 + 新输出行（S4）** | `run_r84` 在 `merge_permitted` 之后写 `report["exit_semantics"] = perf_label[0]`（NO_LEGS 分支写 `"NO_LEGS"`）；`main` 打印 `EXIT_SEMANTICS: <sem>` 并 `return EXIT_BY_SEMANTICS[report["exit_semantics"]]`。**V18 的唯一断言源**（§5.3，修 F-5） |
| `checks/check.py` 的 `_guard_rows(group, fn, errors)` | **新函数（S4）** | 包住 `run_r84` 的四个采集器；异常 ⇒ `instrument_errors["collect:<G>"]` + 一行 `np_("<G>.0", …)`。`CheckerError` re-raise。**v5 补，修 F-1/F-6** |
| `checks/check.py` 的 `_finite_ratio(num, den)` | **新函数（S4）** | `(value 或 None, why)`；分母为 0/NaN/±Inf 时返回 `(None, why)` 而不是抛。G3.7 与 G3.8 的 6 个除法点共用（D3.6 第 3/5/8 行） |
| `checks/check.py` 的 `slot_layout_state(leg)` + `g2_17(legs)` | **新函数（S5）** | §3.6 的可执行实现：状态由 checker **现算**（**不读生产者自报的 slot 状态结论**；只从 `meta.status`/`rerun_index`/`void_attempts` 与磁盘 `void/` 目录这些**原始事实**现算——与 §3.6 第 1 条逐字一致，v7 修 verify6 I-2），允许集 `{accepted, void_pending, void_exhausted}`，第三值 ⇒ FAIL。**v5 补，修 F-6** |
| `checks/check.py` 的 `SIX_GATES` 常量 + `_campaign_prologue(src, legs, errors)` | **新常量 + 新函数（S4，v6）** | 六个门的名字元组（`concurrency_x1`/`non_inferiority_latency`/`non_inferiority_h1`/`soak`/`write_w1`/`retention`）与 `evaluate_campaign` 的前导段兜底（§1.D3 第 10 条）。前导段失败时 `grouped={}`/`declared={}`，六个门各自落到 `NP-INSTRUMENT` |
| `checks/check.py` 的 `_evaluate_gate_blocks(src, legs, grouped, instr_limited, instr_why, gate_results, lines, instrument_errors)` | **新函数（S4，v6）** | 六个门块整体提出来的载体；调用处 `try/except` 后按 `SIX_GATES` 补齐未产出的门为 `NP-INSTRUMENT`（§1.D3 第 11 条）。`CheckerError` 必须 re-raise |
| `checks/check.py` 的 `Leg._load_field` / `Leg._load_rows` / `discover_legs(legs_dir, errors=None)` | **新方法 + 签名扩展（S4，v6）** | 逐文件容错装载：解析失败 ⇒ 默认值 + `load_errors`，由 `run_r84` 汇总进 `instrument_errors`（§1.D3 第 12 条）。腿数不变 |
| `checks/check.py` 的 `_x1s_concurrency_rounds(...)` / `_x1s_soak_rounds(...)` | **新函数（S4，由原地块提取）** | 为了让 `_guard_gate` 能包住 `concurrency_x1` / `soak` 两个门块；函数体与被替换的块**语义相同、缩进不变**（原地块已在 4 空格层；`soak` 块有局部变量改名，见 §1.D3 第 3 条）。`T48c` 断言提取后 84 腿重放的 `GATES` 行与提取前逐字相同 |

**禁止**：再出现 `leglib.write_leg_txt()`、`legs/scripts/tests/test_producer.py` 作为「既有文件」、
`legs/scripts/tests/fixtures/real-leg-schema.json` 作为「既有文件」、`checks/fixtures/inject_rev12.py` 作为「既有文件」
这类引用；上述四项在 rev11 中均不存在（本轮 `ls`/`grep` 实测）。

### 2.1 三段提交（不变）与两段 diff=3（本轮已复测）

rev11 的事实（本轮用只读 git 复核）：

```
content  7f27eb95943efdfb8ec84ac9c1cb8b28a84a63d1   全部冻结件（除 freeze.json / freeze.txt / MANIFEST.sha256）
package  8da441ff68ef8ff67c11781dadcb93302d3e05a2   `git diff --name-only 7f27eb95..8da441ff` == 恰好 3 路径
finalize 9adaf113                                   `git diff --name-only 8da441ff..9adaf113` == 恰好 3 路径
```

两段 diff 实测都是 `{rev11/MANIFEST.sha256, rev11/freeze.json, rev11/freeze.txt}`（顺序无关、集合相等）。

**S0 基线必须记录的额外事实（RB-6，v3 已改正 v2 的假陈述）**：

- `6937dac1` **是** HEAD 的祖先：`git merge-base --is-ancestor 6937dac1 HEAD` → **rc=0**。
- `9adaf113` **也是** HEAD 的祖先（rc=0），且时间更晚：`6937dac1` 2026-11-09T17:43:18+08:00，
  `9adaf113` 2026-11-09T17:49:25+08:00。
- `git merge-base --is-ancestor 9adaf113 6937dac1` → rc=1，只证明 `9adaf113` 不是 `6937dac1` 的祖先
  （即 `6937dac1` 更早、已被 supersede），**不能**证明 `6937dac1` 不在 HEAD 链上。
- `git show 9adaf113:…/rev11/freeze.json | shasum -a 256` = **`f86c740d…`** = 工作区 `rev11/freeze.json`。
  ⇒ S0 记录：**以 `9adaf113` + `f86c740d…` 为准；`6937dac1` 与 `2e104319` 不得作为参照**
  （v2 的「`6937dac1` 不是 HEAD 祖先」是假陈述，v3 删除）。

rev12 沿用同一形状，命令序列固定为：

```
python3 -B scripts/make_rev12_freeze.py --stage pins        # 写 checks/check-pins.json（含新 check.py 的 sha）
git commit -m "docs(r84-rev12)：内容冻结（判据逐字节等于 rev11）"   # content commit
python3 -B scripts/make_rev12_freeze.py --stage manifest    # 写 MANIFEST.sha256
git commit -m "docs(r84-rev12)：包文件（freeze.json / freeze.txt / MANIFEST.sha256）"
python3 -B scripts/make_rev12_freeze.py --stage finalize --package-commit <package>
git commit -m "docs(r84-rev12)：回写 package_commit 并重算身份（finalize）"
```

MANIFEST 的不动点规则**不动**：`MANIFEST` 排除 `MANIFEST.sha256` 与 `freeze.json` 自身
（`rev11/MANIFEST.sha256:1-8` 的头部注释已写明理由：`freeze.json` 记录本文件的 sha256，
所以它不能是自身的一行；另见 `freeze.json.identity.manifest_excludes_reason`）；
`freeze.json` 钉 `identity.pins.sha256` 与 `identity.manifest.sha256`；`G1.11`（`check.py:985-1078`）双向校验。

### 2.2 Gate 0 三件套（**R1：继承 + 声明 + 逐文件 sha**）

| 件 | 端口段 | 产物 | 门 |
|---|---|---|---|
| **Gate 0-REAL（按字节继承 rev10）** | —（只读，不监听） | `gate0/real-bodies/**`（7 文件，见下表）+ 新增 `INHERITANCE.json` | **`G1.15`**、`V11`、`V22` |
| **Gate 0-X1**（新采集 2 次） | **25110–25119** | `legs/_gate0-x1-run1`、`legs/_gate0-x1-run2`（各 `summary.json` / `raw.jsonl` / `run.json`）+ `gate0/x1/manifest.json` | `G1.13`、`_gate0_run`（`4347-4403`） |
| **Gate 0-B1**（新采集 3 腿） | **25120–25129** | `legs/_gate0-b1-run{1,2,3}/…` + `gate0/b1/manifest.json` | `G1.14` |

**Gate 0-REAL 继承清单（`source_epoch: r84-rev10`，逐文件 sha256，本轮实测）**

| 相对路径（`gate0/real-bodies/` 下） | lines | bytes | sha256 |
|---|---:|---:|---|
| `manifest.json` | 795 | 54,621 | `7830c33e3cf6bcbafb8861eba97587d79d7a9bfb87dab6990d1e18adb54e5370` |
| `records/G0-R1.json` | 75 | 2,307 | `1415abb729c566d263aaf2d127efcc9cbf2ca4e55b8815d19ef8955812608d9c` |
| `records/G0-R2.json` | 75 | 2,026 | `80dbee1287066192877774202943c74a4d50fa0eba475097be7a6579ed54aac0` |
| `records/G0-R3.json` | 189 | 9,316 | `704fa281089cfda2570d59c6971f9286fff34f66defb78a065d5ea76c2a0240e` |
| `records/G0-R4.json` | 75 | 22,728 | `8b08cb2a850f3ee162bdd86b68c4ea3df3f5d9f80d5910560fc2e5d22ada7e7a` |
| `records/G0-R5.json` | 81 | 2,309 | `f04b5dacbda0aaf68bf8b4adac77e2ea85f51bd86b559598fe5c310e00d098f9` |
| `records/G0-R6.json` | 67 | 7,334 | `45f03c613914c77dc9da7652422dc428d7dd6f54a2f23a70a8b07cda4fad751a` |

（本轮逐条与 `MANIFEST.sha256:30-36` 一致；总量 1,357 行 / 100,641 B。**这七行**就是 `G1.15(a)` 的判定依据。）

**新增文件 `rev12/gate0/real-bodies/INHERITANCE.json`**（进 MANIFEST；不含任何测量数据）：

```json
{"source_epoch": "r84-rev10",
 "source_package_commit": "ed9695f4fc28f7824430f21f405dcbcb7bb852f7",
 "source_manifest_sha256": "7830c33e3cf6bcbafb8861eba97587d79d7a9bfb87dab6990d1e18adb54e5370",
 "file_count": 7,
 "files": {"manifest.json": "7830c33e…", "records/G0-R1.json": "1415abb7…", "…": "…"},
 "parser_fingerprint": {"second_impl_py": "<sha256>", "mask_occurrence": "<sha256>",
                        "entry_accounting": "<sha256>", "classify_record": "<sha256>"},
 "rationale": "inherited as parser-consistency input; rev12 does not change the parsing path"}
```

**`G1.15`（三个子断言 + 帧作用域；**没有 SKIP 标签**）**：

- **(a) 逐文件字节（任何帧可求值）**：`gate0/real-bodies/**` 的**每个文件**必须在主体包的 `MANIFEST.sha256` 里有一行，
  且实测 `sha256`/行数/字节与该行一致；文件集合与 MANIFEST 行集合必须**相等**（多一个/少一个 ⇒ FAIL）。
  → 对 **rev11 重放**：`MANIFEST.sha256:30-36` 七行齐备、本轮逐条实测一致 ⇒ `G1.15(a) = PASS`。
- **(b) 纪元声明（谓词作用域 = 声明继承的包）**：若主体包含 `INHERITANCE.json`，则要求
  `source_epoch == "r84-rev10"`、`source_package_commit == "ed9695f4fc28f7824430f21f405dcbcb7bb852f7"`、
  `source_manifest_sha256 == freeze.json.gate0.real_bodies.manifest_sha256`、`files` 与磁盘集合相等且逐条 sha 一致、
  `INHERITANCE.json` 自己也有一行 MANIFEST。**`package` 帧缺 `INHERITANCE.json` ⇒ FAIL。**
  在 `replay` 帧，若主体包**不声明**继承（rev11 没有该文件），该子断言的报告行写 `INHERITANCE: absent (no claim)`，
  行状态不因此改变；这是**作用域限定**，不是 SKIP，也不会把任何既有 FAIL 变 PASS。
- **(c) 解析路径指纹（同一作用域）**：`parser_fingerprint` 的四个值与实测一致
  （`checks/second_impl.py` 文件 sha + `_mask_occurrence_problems`、`entry_accounting_verdict`、`classify_record`
  三个函数体的规范化 sha）。不一致 ⇒ **FAIL**，且证据文字要求「解析路径变了 ⇒ 必须重采 Gate 0-REAL」
  （这是继承的**前提条件**）。`package` 帧缺失 ⇒ FAIL；`replay` 帧按 (b) 的作用域规则。
- 行状态：`(a)=FAIL` ⇒ FAIL；否则若 (b)/(c) 在 `package` 帧失败 ⇒ FAIL；`replay` 帧的 `absent (no claim)` 不改变
  行状态（PASS），但 evidence 必须含该字符串。
- **可执行断言**：`V17` 断言行 23 的 evidence 含 `INHERITANCE: absent (no claim)` 且 `identity_frame=="replay"`；
  `T40` 断言 replay 帧 `merge_allowed` 恒 False；`V22` 断言 `package` 帧缺 `INHERITANCE.json` ⇒ FAIL。

**为什么可以继承（R1(c) 的理由，写进 `protocol.md §10`）**：

这些 body 是 **golden wire vectors**——它们的作用是证明「同一批字节在 rev10/rev11 的解析路径下得到相同结论」
（`manifest.json` 里 `new_implementation.checker_sha256` / `old_implementation.checker_sha256` 记录了当时的两个检查器身份）。
rev12 的改动集合是「**门与证据钉法**」：新增 `G1.13/1.14/1.15`、`G2.15/2.16/2.17`、`G6.18/19/20`，
以及 G5.8 的一条 cursor 行数断言；**掩码、entry 记账、cursor span 三个解析函数族一行不改**（由 (c) 的指纹强制）。
因此这些向量仍然有效，重采只会引入新字节、破坏跨纪元可比性。
**若将来必须改解析路径**：`(c)` 会 FAIL 并指向重采；重采后 `source_epoch` 必须改写，且 `G1.15` 的 `files` 全部重算。

**端口占用表（rev12 全文唯一权威，`protocol.md §3` 同步）**

| 段 | 用途 | 允许监听 |
|---|---|---|
| **25000–25083** | 84 条测量腿（`plan.txt`，逐字节不变） | 仅 campaign 期间逐腿 |
| 25084–25099 | rev8/rev9 Gate 0 只读留档 | 否 |
| 25100–25109 | Gate 0-REAL（rev10 采集，只读继承） | 否 |
| **25110–25119** | **rev12 Gate 0-X1（2 次）** | 仅预冻结期 |
| **25120–25129** | **rev12 Gate 0-B1（3 腿）** | 仅预冻结期 |
| **25140–25149** | **rev12 dry-run 演练（可选真实栈）** | 仅冻结前演练 |
| 24600–24671 | 禁用（历史冲突） | 否 |

- 预检（冻结前 + campaign 前各一次）：`lsof -nP -iTCP:25000-25083`、`-iTCP:25084-25099`、`-iTCP:25100-25149`
  **三段都必须为空**，结果落盘。
- **冻结时序**：所有 Gate 0 采集必须在 `freeze.json.frozen_at_utc` **之前**完成，且 `measurement_legs_at_freeze` 仍为 0
  （Gate 0 目录以 `_` 开头，`discover_legs`（`check.py:1387-1399`）跳过，不计入 84，不消耗重跑预算）。

### 2.3 MANIFEST 面子（覆盖 Gate 0 新件 + 继承声明）

- `MANIFEST.sha256` 现有覆盖规则排除 `legs/` 下除 `plan.txt`/`drivers.sha256`/`scripts/**`/`_prior-epoch-*` 之外的路径
  （`selfcheck.py:95 manifest_expected`，S12 校验）。因此 `legs/_gate0-x1-run*` **不进** MANIFEST 行。
- 采用**传递钉**：`gate0/x1/manifest.json`、`gate0/b1/manifest.json`、`gate0/real-bodies/INHERITANCE.json`
  **各占一行 MANIFEST**，其内容记录对应目录的 sha256/行数/字节。篡改 Gate 0 字节 ⇒
  与 `gate0/*/manifest.json` 不符 ⇒ `G1.13`/`G1.14`/`G1.15` FAIL。
- `selfcheck.py` 的 S12 `manifest_expected` 规则、S3（逐行校验）、S11（身份回环）同步扩展；
  新增 **S13**（`gate0/*/manifest.json` 与其覆盖文件一致）、**S14**（`check-pins.json.frozen_files` 的 sha 与磁盘一致，
  条数从活文件现算、不手写）、**S15**（两段 diff 各恰 3 路径，见 §2.7）、**S16**（`INHERITANCE.json` 的 `files` 与磁盘集合相等）、
  **S17**（`replay-expectations.json` 与 §4.1 表逐行一致）、**S18**（§2.0 的新增交付物全部存在）、
  **S19**（设计文档无未转义表格管道）。

### 2.4 `perf-results.json` 生产者（§10.1 schema 对齐）

- 顶层键必须齐备：`round` / `kind=="performance-results"` / `legs[]`
  （含 `leg_id,scenario,arm,round,index,rerun_index,valid,void_reasons`）/
  `scenarios{key:{gate_sample_set,gate_sample_size,ci_sample_set,rounds,estimators,ci}}` /
  `gates{}` / `declared_by` / `generated_utc`。
- `legs[]` 的 `valid` 与 `void_reasons` 必须与 `meta.json` 的 `status`/`void_reasons` **一致**
  （新增断言：`M-R12-06` 把 `valid` 反转 ⇒ G3.7 必须报「声明/重算不符」）。
- `aggregate_selfcheck.py`（新文件）覆盖 6 种退化输入（§1.D2.4），全部必须写出三文件、退出 0。

### 2.5 drivers 重算与 pre/post 对照

- `legs/drivers.sha256` 现有 **17 条条目**（总 23 行，前 6 行为注释/元数据；实测 `grep -cE '^[0-9a-f]{64}'` = 17；
  `plan.txt` 1 + 脚本 9 + harness 模块 7）。rev12 中：`arm_selfcheck.py` 被删除（N7）⇒ 16 行；
  `aggregate.py` / `legrun.py` / `r84_campaign.py` / `check_invariants.py` / `harness/issue28/runner.py` 内容变化
  ⇒ 共 **5 行改变、1 行删除**。
- campaign 前后各跑一次 `drivers` 复算，落盘 `campaign/drivers-{pre,post,diff}.json`；
  rev12 要求 diff 的 `entries_*` 等于 **16**、`differing_paths == []`。
- **harness 源码一致性**：`runner.py`/`hrana.py` 等与源仓库 `scripts/perf-reliability/issue28/**` 的 byte-identical 关系
  （V13，rev11 为 7/7）必须继续保持。**若某模块必须改（`runner.py` 要改）**：必须**同时**改源仓库副本与 vendored 副本，
  并把 V13 的 7/7 重新证明为 7/7（不是「差异已披露」）。这是 rev12 唯一会波及 `prototypes/v1` 之外仓库路径的改动：
  `scripts/perf-reliability/issue28/runner.py`。

### 2.6 设计文档进跟踪路径

`.peri/` 已在 `.gitignore:31` 被忽略（且有丢失原件先例），因此本设计不落 `.peri/plans/`。落盘位置：

```
$D/rev12/design/r84-rev12-instrument-fix-design.md   # 本文档的**唯一落地名**（不带 -rN；被 MANIFEST 收录）
```

v1–v7 的草稿版本只存在于 `/private/tmp/r84-rev12-design/`（`…-design.md`、`…-r2.md` … `…-r7.md`），**不进 rev12 包**；
包内只留这一份，避免 `-rN` 随版本漂移（verify6 I-1；v6 这里写的是 `…-r5.md`）。

（rev11 的同位文件 `rev11/design/r84-rev11-identity-fix-design.md`，1,384 行，已有先例。）

### 2.7 「两个各 3 路径」的自检

`scripts/selfcheck.py` 新增 **S15**：`git diff --name-only <content>..<package>` 与 `<package>..<finalize>`
都必须**恰好**是 `{rev12/MANIFEST.sha256, rev12/freeze.json, rev12/freeze.txt}` 三条，顺序无关、集合相等。

---

## §3 重跑、VOID 与槽位耗尽（**R2 / R4**）

**H 裁决编号清单**（供机械复核：`grep -nE 'H-[0-9]+'`；每个 id 在全文**恰好一处定义**）

- **H-1…H-21：原样继承**（来自 `rev11/H-decisions.md`，逐字不改、不重编号）。
  其中 **H-19 =「epoch 与 criteria revision 分离」**、**H-20 =「rev10 纪元终止、无判决」**（`rev11/H-decisions.md:143` / `:153`）、
  **H-21 =「drivers 入门禁，关闭 F-3/F-5」**（`rev11/H-decisions.md:161`）——v4 **不改动、不重用**这三个编号。
以下 5 条是**索引**（定义点在括号所指的 §）——`grep` 会命中多处交叉引用，但**定义只有一处**。

- **H-22**（新增）：一行一槽位 ⇒ LEDGER 行只在**终局尝试**写一次（**§3.2**；R2 的建议性实现，生产者选择、不是判据强制）。
- **H-23**（新增）：LEDGER 行的 `commit` 字段必须为 `null`；`void_attempts[*].commit` 是另一个字段（**§3.3**）。
- **H-24**（新增）：`phase_b` 的 B4/B5 顺序保留「FAIL 优先」（**§1.N1**；更严的读法）。
- **H-25**（新增）：Gate 0-REAL 按字节继承 rev10 且显式声明 + 逐文件 sha 校验（**§1.N4 / §2.2**；R1）。
- **H-26**（新增）：退出码契约 0–6、投影为总函数、`PENDING_RERUN` **在自洽证据下不可达**（**§0.4 / §5.3.1**）。

> 机械校验（v4 实测见 §10.10）：`H-22`/`H-23` 的定义行是 `### 3.2 H-22…` / `### 3.3 H-23…`；
> `H-24` 在 §1.N1、`H-25` 在 §1.N4、`H-26` 在 §0.4。全文**不得**出现编号大于 `H-26` 的裁决 id。
> v3 的错配（用既有 H-19/H-20 命名新裁决、且 H-24…H-26 从未定义）在此彻底消除。

### 3.1 LEDGER 行 schema（判据 `rerun_layout.ledger.fields` 12 项 + 1 个既有附加字段）

```json
{"leg_id","scenario","arm","round","index","rerun_index","raw_sha256","soak_raw_sha256",
 "start_utc","end_utc",
 "void_attempts":[{"k","raw_sha256","void_reasons","start_utc","end_utc","commit"}],
 "commit",
 "raw_equals_soak"}
```

- `raw_equals_soak` 是 rev11 生产者已有的**附加**字段（实测 LEDGER 首行 10 键里有它），判据 12 项里没有它；
  rev12 **保留**它（多一个字段不违反 12 项要求），但 `G6.20` 只强制 12 项齐备。
- `void_attempts[]` 的六键来自 `rerun_layout.meta_fields`
  （原文：`void_attempts[]：k / raw_sha256 / void_reasons / start_utc / end_utc / commit`）。
- **`commit` 的两义**：LEDGER 行自身的 `commit` = `null`（**H-23** 不动点）；`void_attempts[*].commit` = 该次作废尝试的
  `r84-void:` 提交 sha（**非 null**，因为在写终局行之前它已经存在）。这一点必须在 `protocol.md §11` 写明，
  避免实施者把两个 `commit` 混为一谈。

**新增 `G6.20`（证据链，实现 `ledger.fields` + `meta_fields` 的既有条文）**：

- 每行必须含 12 个键，类型正确（`void_attempts` 为对象数组；`commit` 键**存在**且为 `null`）；
- `void_attempts[*]` 必须含六键；`k` 严格为 `0..rerun_index-1` 的连续整数；
- 缺失/类型错/`commit` 非 null ⇒ **FAIL**（证据完整性，不是 NP）。
- **rev11 重放的必然结果**：rev11 的行只有 10 键（缺 `rerun_index`/`void_attempts`/`commit`）⇒ `G6.20` **FAIL**。
  这是「rev11 自己的判据要求 12 项、rev11 的生产者只写 10 项」的真实缺陷暴露（RB-4），不是新要求的回溯惩罚。
  方向为收紧，最终标签不受影响（G5 已 FAIL），但必须登记在 §4.1 与 §4.5。

### 3.2 H-22（不动点）：一行一槽位 ⇒ 行只在**终局尝试**写一次（**R2 原文**）

判据同时冻结了四件事，它们只有在一种读法下可同时满足：

1. `ledger.rows = 每槽位恰好一行，共 84 行`（外加 G6.8 的 `no_duplicate`）；
2. `append_only`：`G1.12` 前缀不变 + `G6.17` 第 k 个 `r84-leg:` 提交的 blob == 最终前 k 行；
3. `immediate_rerun`：一旦 VOID，必须在开下一条槽位前完成同槽位的下一次尝试；
4. V12：LEDGER 行必须在其后一条腿开测之前进入 git 历史。

**若一次被作废的尝试也写行**，则该行的 `rerun_index` 必须在重跑后从 0 改成 1 —— 但 (2) 禁止改写既有行。因此**唯一自洽读法**是：

> **LEDGER 行只在该槽位的终局尝试（被接受，或重跑预算耗尽）写入一次，且必须在下一条槽位开测前完成提交。
> 中间被作废的尝试只产生 `r84-void:` 提交（提交 `legs/<leg>/void/attempt-<k>/**`），不写 LEDGER 行。**

- 与之配套：`legs/<leg>/` 顶层只保留终局尝试；作废尝试整体移入 `legs/<leg>/void/attempt-<k>/`（字节不变）。
- `void_attempts[]` 在终局尝试的 `meta.json` 与 LEDGER 行里**同一份**（k 从 0 起）；
  **`len(void_attempts) == rerun_index`**（`G6.15` 已实现，`check.py:3294-3296`）。
- **槽位账目的唯一定义（v3 修正 v2 的 B-9）**：
  - `rerun_index ∈ {0,1,2}` 是**终局尝试**的下标（第几次尝试被保留）；
  - `void_attempts` **只列被归档的重跑尝试**，`k = 0..rerun_index-1`；`len(void_attempts) == rerun_index`；
  - `void/attempt-k` 只在 `k = 0..rerun_index-1` 存在；
  - **终局尝试留在顶层**（含 `leg.txt`/`meta.json`/`raw.jsonl`/`summary.json`/`metrics.json`），
    它的 `raw.jsonl` 由 LEDGER 行的 `raw_sha256` 锚定（`check.py:3241-3245`）。
  - **耗尽槽位**：终局尝试本身也是 VOID（第三次），`rerun_index == 2`、`len(void_attempts) == 2`、
    `void/attempt-{0,1}` 存在、**`void/attempt-2` 不存在**、顶层 `meta.slot_exhausted == true`。
- 该读法**不减少信息**：三次尝试的原始字节全部保留且可锚定（`G6.14` 的 sha 锚仍生效；
  前两次在 `void_attempts[*].raw_sha256`，第三次在 LEDGER 行 `raw_sha256`）。
- **为什么这是唯一相容读法（可执行推导）**：
  1. `ledger.rows` 的 12 项含 `raw_sha256`；`G6.8`（`check.py:3241-3245`）把它与 `legs/<leg>/raw.jsonl` 实测 sha 比较
     ⇒ 终局尝试的 `raw.jsonl` **必须**在顶层（否则 G6.8 永远 FAIL）。
  2. `G6.15`（`check.py:3294-3296`）要求 `len(void_attempts) == rerun_index`；`meta_fields` 限定
     `rerun_index ∈ {0,1,2}` ⇒ 耗尽槽位的 `len(void_attempts)` 只能是 2，不能是 3。
  3. `G6.20` 要求 `k ∈ 0..rerun_index-1` ⇒ 耗尽槽位的 `k` 只能是 0,1。
  4. `slot_layout.void` 的「每次作废尝试」在耗尽槽位里只覆盖**被重跑替代**的前两次；
     第三次是终局尝试，不是「被替代」的尝试，因此留顶层不违反该条。
  5. `slot_exhausted` 的「第 3 次尝试仍 void」正好对应终局尝试 status=VOID + `rerun_index=2`。
  ⇒ v2 的「顶层无 `raw.jsonl` + `void/attempt-0..2` 三个都存在」与 1/2/3 直接冲突，**删除**。

**R2 的提交粒度（必须原样理解的裁定）**：

- **每次作废尝试一条 `r84-void:` 提交**（这是 v1 §3.4 的变体，本设计采用）。
- **这不是判据强制**：`rerun_layout.commit_prefix.rule` 只规定「`r84-void:` 不匹配 rule_8 的 `r84-leg:` 语法，
  因此 VOID 尝试的提交不参与 G6.10 的 per-leg 提交窗口」；判据**没有**规定 VOID 提交的粒度。
  核验者指出「每次尝试一个 `r84-void:` 提交」存在更弱的相容变体（例如一次提交包含多次尝试）
  ——**那是生产者的选择，不是判据放宽**。
- **选择该粒度的理由（可核对）**：一次尝试一条提交 ⇒ `git log --first-parent --grep='^r84-void:'` 的条数 ==
  Σ(终局行的 `rerun_index`)，且每次尝试的 `start_utc`/`end_utc` 可从 git 历史独立排序
  —— 尝试次数与时序**不依赖生产者自报**。这条等式写进 `G6.14` 的 evidence
  （新增断言：`len(void_commits_this_epoch) == sum(rerun_index)`，不等 ⇒ FAIL）。

### 3.3 H-23（不动点）：LEDGER 行的 `commit` 字段必须为 `null`

- `G6.17` 要求「第 k 个 `r84-leg:` 提交的 blob == 最终前 k 行」 ⇒ LEDGER 行与 `r84-leg:` 提交**同一个提交**。
- 一个提交不能包含自身的 sha ⇒ 行内 `commit` 无法在写入时确定。

**裁定**：`commit: null`，并依赖 `G6.10` 已有的回退（`check.py:3410`：`rec = msg_by_sha.get(commit_sha) if commit_sha else leg_msg.get(lid)`）
用 rule_8 消息反查提交。字段**存在**（满足 `ledger.fields`），值为 null（满足不动点）。
`G6.10` 因此在 `commit_sha` 缺失时仍可求值——该回退是 rev9 就写好的，本裁定只是把它的前提显式化。

### 3.4 实现（`r84_campaign.py`）

```
k = 0
voids = []                      # 只装被归档的重跑尝试（k=0..r-1）
while True:
    attempt = run_leg(row, rerun_index=k)          # 新栈、新卷、同端口、同参数
    if attempt.status == "VOID":
        if k < 2:
            move_to_void_slot(row, k)              # 整体 rename 到 void/attempt-k，字节不变
            sha = sha256(legs/<leg>/void/attempt-k/raw.jsonl)
            commit(["r84-void: leg_id=… attempt=%d reasons=… raw_sha256=%s" % (k, sha)])
            voids.append({"k": k, "raw_sha256": sha, "void_reasons": …,
                          "start_utc": …, "end_utc": …, "commit": <r84-void sha>})
            k += 1
            continue
        # 第三次仍 VOID：终局尝试留在顶层
        meta.slot_exhausted = True
        meta.rerun_index = 2
        meta.void_attempts = voids                 # len == 2
        append_ledger(row, rerun_index=2, void_attempts=voids,
                      raw_sha256=sha256(legs/<leg>/raw.jsonl))   # 12 键 + raw_equals_soak
        commit(["r84-leg: …"])                     # rule_8 语法，逐字不变
        break
    # OK 或 FAIL：终局尝试（FAIL 不可重跑，见 rerun_layout.scope）
    meta.rerun_index = k
    meta.void_attempts = voids                     # len == k
    append_ledger(row, rerun_index=k, void_attempts=voids,
                  raw_sha256=sha256(legs/<leg>/raw.jsonl))
    commit(["r84-leg: …"])
    break
```

- **同槽位、同端口**：`plan.txt` 的端口不变；重跑前 `resource_check.py` + `port_listening_before=false` 重新断言
  （上一栈已 `stop`）。
- **不换条件**：`void_reasons` 命中 `void_conditions` 时不得改配额/样本量/臂环境（判据 `retest_rule`）。
- **预算**：`rerun_index ∈ {0,1,2}`；`rerun_index==2` 仍 VOID ⇒ 写终局行、`r84-leg:` 提交、该门 `NOT_PROVEN(NP-VOID)`
  （见 §3.6）。
- **可观测**：`campaign/reruns.json` 记录每个槽位的 (k, status, void_reasons, start/end, port, run_dir, commit_sha)。
- **禁止**：创建 `void/attempt-2`、把终局 `raw.jsonl` 移入 `void/`、在 LEDGER 行里写 `commit=<自身 sha>`。

### 3.5 统计 n 不膨胀（三重保证）

1. **结构**：checker 的 `discover_legs`（`check.py:1387-1399`）只枚举 `legs/` **顶层**目录且要求 `leg.txt` 存在；
   `void/attempt-k/` 是**嵌套**目录，永不被发现 ⇒ 样本数不增加。
2. **断言**：`G2.9`（`campaign_legs_on_disk == 84`）与 `G2.8`（每 scenario 腿数 == plan）在重跑后仍必须 PASS。
   新增 `G2.16`：`legs/` 下**不得出现深度 > 3 的 `leg.txt`**（深度定义：`legs/<leg>/leg.txt` = 1；
   `legs/<leg>/void/attempt-<k>/leg.txt` = 3，是 `slot_layout.void` 允许的最深形态；≥4 ⇒ FAIL）。
   **「3」是路径文法推出的结构常量，不是阈值**（`rerun_layout.slot_layout.void`），必须在代码注释里写明来源，
   避免被 `rule_2c_no_prose_thresholds` 类扫描误判。
3. **测试**：`M-R12-07`：在 `void/attempt-0/` 里复制一份 `leg.txt`+`raw.jsonl` ⇒ `G2.9`/`G2.10` 都不变
   （证明嵌套不参与统计）；再把该目录**移到顶层** ⇒ `G2.9`/`G2.13`/`G2.16` FAIL（证明保护有效）。

### 3.6 槽位耗尽（**R4**）：只能落 `void`，门级 `NP-VOID`，campaign 级走**有序** `gate_mapping`

**判据原文（四条，必须同时满足）**

- `rerun_layout.slot_exhausted`：「第 3 次尝试仍 void ⇒ 该槽位耗尽 ⇒ **对应门 NOT_PROVEN(NP-VOID)**」；
- `slot_layout.accepted`：「`legs/<leg_id>/` 只保留被接受的尝试」；
- `slot_layout.void`：「**每次**作废尝试整体移入 `legs/<leg_id>/void/attempt-<k>/`（k 从 0 起），字节不变；不得删除」；
- `slot_layout.forbidden`：「禁止顶层 `<leg_id>-rerunN` 目录；**顶层腿目录数恒为 84**」。

**R4 原文裁定（不得改写或弱化）**

> 槽位耗尽**永远不得记为 PASS 或 `accepted`**；受影响检查记 NOT_PROVEN（`NP-VOID`）；最终判决仍走**有序** `gate_mapping`：
> 任何硬 FAIL 优先于 NP-VOID；两路都 `merge_allowed: false`。

**可验证构造（满足四条判据字面 + `G6.14`/`G6.15`/`G6.20`）**

- 顶层 `legs/<leg>/` 含**终局第三次尝试**的 `leg.txt` + `meta.json` + `raw.jsonl` + `summary.json` + `metrics.json`；
  `leg.txt`/`meta.json` 写 `status: "VOID"`、`slot_exhausted: true`、`rerun_index: 2`、
  `void_attempts[0..1]`（两条，k=0,1）。
- `void/attempt-0/` 与 `void/attempt-1/` 各含**前两次**尝试的 `leg.txt`/`raw.jsonl`/`summary.json`/`metrics.json`（字节不变）；
  **`void/attempt-2/` 不存在**。
- `G6.14`：`void/` 的 on-disk 目录集合 == `{attempt-0, attempt-1}`；每条 `raw_sha256` 与声明一致；
  **0 undeclared attempt**。
- `G6.15`：`len(void_attempts) == rerun_index == 2`；LEDGER 行 `rerun_index == meta.rerun_index`。
- `G6.20`：`k ∈ {0,1}` 连续；`void_attempts[*]` 六键齐备；行 `commit=null`。
- `G6.8`：LEDGER 行 `raw_sha256` == 终局 `legs/<leg>/raw.jsonl` 实测 sha（第三次尝试的字节）。
- `slot_layout.accepted` 的解释：顶层只保留**终局**尝试（无论 OK/FAIL/VOID），不保留任何**未归档的重跑尝试**；
  耗尽槽位没有「被接受的样本集」，因此 `phase_b` B2 给它 `NP-VOID`，且 `G2.17(6)` 断言它不在任何 accepted 名单里。

**新增 `G2.17`（6 个子断言，实现判据既有条文；v3 的分类规则）**

设 `status_norm = (meta.status or "").strip().upper()`（生产者写 `OK`/`VOID`/`FAIL`）、
`se_raw = meta.get("slot_exhausted", False)`、`r_raw = meta.get("rerun_index", 0)`、`V = meta.void_attempts or []`、
`D = sorted(void/attempt-* 目录名)`。
**v7 的类型契约（verify6 I-4，实现必须逐条照做）**：`slot_exhausted` 缺省 ⇒ `False`；**出现且不是 `bool` ⇒ `third`**。
`rerun_index` 缺省 ⇒ `0`；**出现且不是 `int` ⇒ `third`**（`bool` 是 `int` 的子类，必须显式排除）。
这两条取代 v5/v6 的 `is True` / `int(x or 0)`——后两者会把 `"yes"`、`1`、`{}`、`[]`、`""` **静默归一**成"未耗尽/0"，
与 §1.D3 第 8 条"任一字段无法解释 ⇒ `third`"的措辞不符（但也不会把真正耗尽的槽位洗成 `accepted`，见 §10.11(9)）。

1. **分类唯一**：`slot_layout_state` 由 checker **现算**（不读生产者自报的 *slot 状态结论*；只从 `meta.status`/`rerun_index`/`void_attempts` 与磁盘 `void/` 目录这些**原始事实**现算；**v6 起为全函数**：任一字段无法解释（类型错误、非整数、不可遍历）⇒ 直接落 `third`，不抛异常）：
   ```
   if not isinstance(se_raw, bool):
       state = "third"          # v7: "yes"/1/[] are not "not exhausted", they are uninterpretable
   elif isinstance(r_raw, bool) or not isinstance(r_raw, int):
       state = "third"          # v7: {}/[]/"" are not 0
   else:
       se, r = se_raw, r_raw
       if se:
           state = "void_exhausted" if (status_norm == "VOID" and r == 2 and len(V) == 2
                                         and set(D) == {"attempt-0","attempt-1"}) else "third"
       elif status_norm in ("OK","FAIL") and len(V) == r == len(D) and set(D) == {"attempt-%d"%a["k"] for a in V}:
           state = "accepted"
       elif status_norm == "VOID" and r < 2 and not se and len(V) == r == len(D):
           state = "void_pending"
       else:
           state = "third"
   ```
   **等价的单入口写法**：两条类型判据也可以放在 `try` 里 `raise TypeError(...)` 再落 `third`——语义必须是"落 `third`"，
   不是"抛到 `g2_17` 的外层兜底"（后者仍 FAIL，但 `instrument_errors` 会多一条，`G6.18` 也会跟着 FAIL，属**额外**收紧）。
   允许的状态集 = `{accepted, void_pending, void_exhausted}`；`third` ⇒ **FAIL**。
   **`void_pending` ⇒ FAIL**：顶层出现 VOID 尝试且未归档/未重跑，违反 `slot_layout.void` + `immediate_rerun`。
2. **accepted**：`len(void_attempts) == rerun_index == len(void/attempt-*)`；`void/attempt-k` 恰为 `k=0..r-1`；
   `status_norm ∈ {OK, FAIL}`（FAIL 是终局性能失败，按 `rerun_layout.scope` **不可重跑**，因此是 slot 层的 terminal attempt）；
   `slot_exhausted` 缺失或 false。
3. **void_pending**：`status_norm == "VOID"`、`0 <= r < 2`、`len(V) == r == len(D)`；G2.17 仍判 **FAIL**（布局违规）。
4. **void_exhausted**：`status_norm == "VOID"`、`slot_exhausted == true`、`r == 2`、`len(V) == 2`、
   `D == {attempt-0, attempt-1}`、**`void/attempt-2` 不存在**、顶层有 `raw.jsonl`（终局第三次尝试）、
   `len(V) == 2` 且 `k` 为 0,1。
5. 顶层腿目录数 == 84（与 `G2.9` 同源，但这里在**分类后**再断言一次，防止「移走终局目录」的绕过）；
   禁止 `<leg_id>-rerunN` 顶层目录。
6. `slot_layout_state == "void_exhausted"` 的槽位不得出现在任何 `accepted` 名单里
   （`perf-results.legs[].valid` 必须为 false；`gate_sample_set` 不把它算作有效样本）。

**门级与 campaign 级的两路结果（RB-5，必须显式写出）**

| 层 | 结果 | 机制 |
|---|---|---|
| 门（受影响的那一个） | `NOT_PROVEN(NP-VOID)` | `phase_b` 的 **B2 步**（`check.py:1996-1998`：`d["slot_exhausted"]` → `NOT_PROVEN [NP_VOID]`） |
| 门（若同轮还有 fail-class 记录） | `FAIL` | `phase_b` 的 **B1 步**先于 B2（`check.py:1993-1995`）：fail 记录不得被槽位耗尽掩盖 |
| campaign（无任何硬 FAIL） | `NOT_PROVEN(NP-VOID)` | `gate_mapping` 第 (2) 步（其他 FAIL → NP-VOID）或 B2 直通 |
| campaign（存在 G5 硬 FAIL） | `FAIL` | `gate_mapping` 第 (1) 步**优先**（`check.py:4817-4823`） |
| 两路 | `merge_allowed: false` | `merge_permitted()` 只对「PASS 且无 reason」返回 True |

**`_round_verdict_flags` 的既有派生（必须与 G2.17 对齐）**：`check.py:1691-1692`
`slot_exhausted = bool(voids) and max_rerun >= 2`、`rerun_pending = bool(voids) and max_rerun < 2`。
G2.17 的 `void_exhausted` 与它必须一致：`se=True` ⇒ `bool(voids)` 且 `r==2`；`se` 缺失而 `r==2` ⇒ `third` ⇒ FAIL。
**这是 v3 对 v2 的关键修正**：`slot_exhausted` 不是生产者的自由标签，而是由 `r==2` + 终局 VOID + 两条归档 void 现算并交叉校验的账目。

**合成用例（R4 要求的证明；全部可执行）**

- `T42`（`--self-test`）：构造一个 B1 槽位，三次尝试的 raw 全是 `429/quota`，**按 §3.4 的布局**：
  `void/attempt-0,1` + 顶层终局 VOID + `slot_exhausted=true` + `rerun_index=2` + `void_attempts` 两条。断言：
  `slot_layout_state=="void_exhausted"`；`G2.17 PASS`；`G6.14/G6.15/G6.20 PASS`；该门 `NOT_PROVEN(NP-VOID)`；
  campaign 标签 ∈ {`NOT_PROVEN(NP-VOID)`, `FAIL`}；`merge_allowed=false`；
  **并断言字符串 `accepted` 在报告中对该槽位的任何字段都不出现**（`perf-results.legs[].valid=false`）。
- `T43`：在 `T42` 之上再加一个 G5 硬 FAIL（例如把某条 timed 记录的 `response_masked_sha256` 改成另一个值）。
  断言 campaign 标签 == `FAIL`（硬 FAIL 优先），且 `merge_allowed=false` —— 证明「NP-VOID 不掩盖 FAIL」。
- `N26`（负向对照，三条；见 §4.4）：N26a `slot_exhausted=false`；N26b 多出 `void/attempt-2`；
  N26c 删除终局 `raw.jsonl`。三者都必须 `G2.17 FAIL`（或 `G6.8/G6.14 FAIL`）且 `VERDICT != PASS`、
  `slot_layout_state != accepted`。

**为什么不是放宽**：`G2.17` 的六条断言只可能把 PASS/accepted 变 FAIL；它不触碰 `gate_mapping` 的优先级表
（该表是判据原文，改动属禁止项）；槽位耗尽在门级只能得到 `NOT_PROVEN(NP-VOID)`，**永不 PASS**。
`G2.17` 也不引入新的 `void`/`fail` 条件：它只校验 `slot_layout` 与 `ledger.fields` 的既有条文。

---

## §4 反放宽证明与回归矩阵

### 4.1 rev11 证据重放（核心验收）——**30 行预登记表 + 每行推导来源**

**机制（沿用 v1）**：checker 新增**纯附加**的三个路径参数 `--pins` / `--thresholds` / `--delta`
（默认取包内，campaign 路径行为逐字节不变）+ 一个**帧声明** `--frame replay`。`replay` 帧的语义：

- 允许 `--freeze` 指向一个 `identity_frame=="package"` 的外部包（否则只允许 `dryrun`，`G1.0` 现状 `check.py:718-731`）；
- 报告写 `"identity_frame":"replay"`、`"evaluator":{"check_py_sha256":…,"path":…}`、
  `"subject_package":{"dir":…,"check_pins_sha256":…,"freeze_sha256":…}`；
- **强制** `MERGE_ALLOWED: false` 且 `merge_blocked_reason = "identity_frame=replay"`（重放永不授权合入）；
- 不改变任何检查的求值逻辑（`G1.0` 的帧校验除外）；`identity_frame=replay` **只**出现在 CLI 与报告里，
  **绝不**写进 `freeze.json` 或任何包内文件（否则等价于伪造主语身份）。

**调用（只读）**：

```
python3 -B <rev12>/checks/check.py \
  --legs    $D/rev11/legs \
  --criteria $D/rev11/criteria.json \
  --pins     $D/rev11/checks/check-pins.json \
  --thresholds $D/rev11/thresholds.json \
  --delta    $D/rev11/r84-criteria-rev10.md \
  --freeze   $D/rev11/freeze.json --freeze-txt $D/rev11/freeze.txt \
  --frame replay --r83-root /private/tmp/r83-construction/wt \
  --json-out /private/tmp/r84-rev12-replay/checker.json --quiet
```

为什么这样能「用新评估器评旧包」而不造假：`G1.1`–`G1.12` 校验的是**包内文件**与其 pins
（`ev_dir = dirname(criteria)`，`check.py:923-924`），而**没有任何检查自哈希正在执行的 `__file__`**
（`grep -n "__file__" checks/check.py` → 只有 `:87 HERE` 与 `:6581` 的 banner basename）。
评估器身份由 `report.evaluator` 显式披露。`rev11/` 目录**一字节不改**（重放只读；`--json-out` 落在 `/private/tmp`，
`_write_json_out` 会拒绝写进 evidence dir）。

**两个权威的行级/门级来源（每一行的推导都指向它们之一或判据本身）**

| 来源 | 内容 | 本轮实测 |
|---|---|---|
| `$D/rev11-run/campaign-verify/full_rows.out` | rev11 的**行级快照**（`static + data` 共 7 组函数） | `rows 97  Counter({'PASS': 90, 'FAIL': 6, 'NOT_PROVEN': 1})`；NONPASS 恰为 `{G2.10, G3.7, G5.3, G5.7, G6.7, G6.8, G6.17}`；另有 `G4.3` 是 `NP-INSTRUMENT` 行但不属 NONPASS 集合 |
| `$D/rev11-run/campaign-verify/diag_gates.out` | 6 个**门**的标签与证据（**诊断口径：H1 从性能求值中剔除**，非判决） | 见下表各门的行号（本轮实测：32/33/34/35/36/37/39） |

**预登记期望表（实现前冻结，实施者不得事后调整）**

`N` = 新增行（rev11 无此 id）；`F→P` = 由 FAIL 变 PASS（必须登记，且必须能解释成「作用域修正」而非「放宽」）。

| # | 检查/门 | rev12 期望（replay） | 推导来源（产物 → 指标 → 规则） | 与 rev11 现状的差 |
|---|---|---|---|---|
| 1 | `G1.0` | **PASS** | `rev11/freeze.json`：`identity_frame=="package"`（实测）；`--freeze` 为非默认文件 + `--frame replay` ⇒ 放行分支（`check.py:718-731`）；报告写 `identity_frame=="replay"` | 新帧（rev11 主跑此行为 PASS） |
| 2 | `G1.1`–`G1.12` | PASS | `rev11/checks/check-pins.json` 的 `frozen_files` vs 磁盘实测 sha/行数/字节；`rev11/freeze.json.identity.{pins,manifest}`；`full_rows.out`（这 12 行不在 NONPASS 集内） | 不变 |
| 3 | `G2.8`,`G2.9`,`G2.11`,`G2.12`,`G2.13`,`G2.13b` | PASS | `rev11/legs/plan.txt` 84 行（实测 `A=8/C=38/F=38`、端口 25000–25083）+ `legs/` 84 个含 `leg.txt` 的顶层目录；`full_rows.out` | `G2.13b` 为 N（N3 改名） |
| 4 | `G2.10` | **FAIL** | `count_np.out`：`H1 legs: 8  timed samples: 0`；`full_rows.out` G2.10 行「8 legs with wrong sample counts」；期望值 = `thresholds.derived_limits.timed_samples_per_leg` 的 `H1.content-20mb / json-cursor` 键 == 20 | 不变 |
| 5 | `G2.15` | **FAIL**（N） | 实测 16/16 B1 腿 `meta.json` **无** `pacing` 键；`meta.timed_seconds` 实测 `1.42–1.54`，判据 `b1_pacing.schedule.block_pause_seconds==2.0`、`blocks==3` ⇒ 下界 4.0 | N |
| 6 | `G2.16` | PASS（N） | 实测 84 个 `leg.txt` 全部在深度 1（`legs/<leg>/leg.txt`；无 `void/` 目录） | N |
| 7 | `G2.17` | **FAIL**（N） | 实测 84 槽位：**60 OK / 16 VOID / 8 FAIL**；`slot_exhausted` 全部缺失；`rerun_index=0`、`void_attempts=[]`；16 条 B1 VOID 腿在顶层、无 `void/attempt-k` ⇒ `void_pending`（16 条）⇒ G2.17 FAIL。按 v2 的字面 `status=="ok"`（生产者写 `OK`）⇒ 84 个第三值；即使大小写归一化但仍只认 OK ⇒ 24 个第三值（16 VOID + 8 FAIL）；**三种读法都 FAIL** | N（v2 写 PASS，改为 FAIL：**B-4**） |
| 8 | `G3.7` | **NOT_PROVEN(`NP-INSTRUMENT`)** | `rev11/legs/perf-results.json` 实测**不存在**；`check.py:1801-1805`「collection missing」 | 不变 |
| 9 | `G3.8` / `G3.9` | **`G3.8 FAIL`** / **`G3.9 NOT_PROVEN(NP-INSTRUMENT)`**（N；单行内按 gate 拆分，行数保持 30） | D6 之后二者开始运行；X1S 16 腿存在（`by_key` 有 `X1S.c8-sustained\|json-pipeline`）⇒ G3.8 进入重算；`declared={}` ⇒ `_declared()` 返回 `(None,None)` ⇒ `bad_x` 非空 ⇒ G3.8 **FAIL**；G3.9 的 `gates=declared.get("scenarios",{})=={}` ⇒ NP | N（v2 写二者 NP，改为 FAIL/NP：**B-5**） |
| 10 | `G5.1`,`G5.2`,`G5.4`,`G5.5`,`G5.6`,`G5.9` | PASS | `full_rows.out`（均不在 NONPASS 集内）；`G5.9` 另见 X1 entry 形状（X1S 16 腿 `soak/summary.json` 键齐备） | 不变 |
| 11 | `G5.3` | **FAIL** | `diag_gates.out:9`：`h1-json-cursor-{c,f}-r{1,2}-{1,2}` 的 `metrics.after.platform.{session_seats,active_permits,unknown_held_permits}` **absent**；实测 8/8 腿 `meta.json` **没有** `metrics_after` 键（`"metrics_after" not in meta`），`metrics.json.after=null` | 不变（D7 只影响 rev12 自己的采集，且异常路径仍 FAIL） |
| 12 | `G5.7` | **FAIL** | `diag_gates.out:10`：`[56]` + `8 span/accounting problems`；本轮复算：非空并集 **56**（1 成功 + 55 `error/quota`）、8 条 `http_error/429` 空 sha/`response_bytes=211` | 不变（v1 写的 57 已改正） |
| 13 | `G5.8` | PASS | 无 cursor timed 样本（H1 0 样本）⇒ D1 的新 cursor 行数断言不适用；pipeline entry 记账 PASS（`full_rows.out`）；`entry_checked>0` | 不变 |
| 14 | `G6.7` | **FAIL** | `diag_gates.out:11`：`missing gates ['non_inferiority_latency','non_inferiority_h1','concurrency_x1','soak','write_w1','retention']`、`missing applies_to [...]`（`perf-results.json` 缺失所致） | 不变 |
| 15 | `G6.8` | **FAIL** | `full_rows.out`：`raw_sha256 missing` × 8（`h1-json-cursor-c/f-r{1,2}-{1,2}`）；实测 8/8 腿 `raw_sha256==null` 且**无** `raw.jsonl` | 不变（仅文案分流，D5） |
| 16 | `G6.10`–`G6.16` | PASS | `full_rows.out`；`identity.out`（`G6.13`/`G6.16` 在 1-leg 与 84-leg 都 PASS）；`d2.out`（`evidence_paths 561 / commit_files 561 / equal True`、`RULE8 match True`）；`g6_17.out`（提交计数 `35/12/84`、`freeze_tag_object='absent'`）；`diag_gates.out:22`（G6.14 PASS，`0 void attempts`）与 `:23`（G6.15 PASS） | 不变 |
| 17 | `G6.17` | **PASS**（**F→P**） | 本轮独立复算：first-parent 的 `r84-leg:` 提交按 `criteria_sha16` 分组为 `35 rev8 / 12 rev9 / 84 rev11`；只取 `f0fa8cf8f7cf3fa1` 的 84 条，对 `…/rev11/legs/LEDGER.jsonl` 逐条 `git show <sha>:<rel>` 比较 ⇒ **84 checked / 0 violations / final 84 lines**；路径/纪元修复见 D4 | **由 FAIL 变 PASS**（作用域修正：rev11 的 FAIL 起因是 `:3641` 的仓库根硬编码路径 + 未过滤前置纪元；v2 的 `g6_17.out` 也记录 `35/12/84`） |
| 18 | `G6.18` | PASS（N） | 5 处 `arm_latency_metrics` 均已降级（D3）⇒ `instrument_errors == {}`；`_guard_gate` 未被触发 | N |
| 19 | `G6.19` | PASS（N） | 84/84 腿实测**单值**并与 `freeze.json.gate0.real_bodies.binaries` 一致：`platform a51b5725…`、`worker b6952052…`、`launcher 10c44c8a…`、`fixture 092c2ad7…(=seed_fixture)`；`preflight.port` == plan（84/84，25000–25083）；`port_listening_before`/`run_dir_exists`/`leg_dir_exists` == false（84/84）；`worker_environ_observed.ok` == true（84/84）；`leg.txt` 四戳 **1 组唯一值**（84/84）；`launcher_sha256`/`fixture_sha256` 各 1 行（84/84） | N |
| 20 | `G6.20` | **FAIL**（N） | 实测 rev11 `LEDGER.jsonl` 首行只有 **10** 键（缺 `rerun_index`/`void_attempts`/`commit`），而 rev11 **自己的**判据 `rerun_layout.ledger.fields` 要求 12 项 ⇒ 实现既有条文的检查必然 FAIL | N（**暴露 rev11 生产者的真实缺字段**，RB-4） |
| 21 | `G1.13` | **FAIL**（N） | 实测 `legs/_gate0-x1-run{1,2}` **不存在**；判据 `gate0_x1_instrument.run` 要求两个 run；`replay` 帧按 `synthetic` 缺失/目录缺失判 FAIL | N |
| 22 | `G1.14` | **FAIL**（N） | 实测 `legs/_gate0-b1-run*` **不存在**；判据 `b1_pacing.gate0_b1` 要求三腿 | N |
| 23 | `G1.15` | PASS（N；(a) PASS，(b)(c) `N/A(scope=package)`） | (a) `rev11/MANIFEST.sha256:30-36` 七行与磁盘实测 sha/行数/字节**逐条一致** ⇒ PASS；(b)(c) 的谓词作用域是「声明继承的包」；rev11 没有 `INHERITANCE.json` ⇒ 报告 `INHERITANCE: absent (no claim)`，不改变行状态；`package` 帧缺失仍 FAIL | N（v2 用 replay 帧跳过，v3 改为作用域谓词） |
| 24 | 门 `concurrency_x1` | **NOT_PROVEN(`NP-INSTRUMENT`)** | `diag_gates.out:32`：`gate concurrency_x1 = NOT_PROVEN ['NP-INSTRUMENT']`；`phase_b` **B5**（`check.py:2010-2012`） | 不变 |
| 25 | 门 `soak` | **FAIL** | `diag_gates.out:36`；完整诊断行见本节代码块 D（`gate soak = FAIL [] ...`，E1 衰减，`phase_b` **B4**） | 不变 |
| 26 | 门 `non_inferiority_latency` | **FAIL** | 本轮复算：B1 有 **254** 条 `outcome=="mismatch"`（`classify_record` 判 `fail`，`check.py:1636-1643`）⇒ `_round_verdict_flags.fail_records` 非空 ⇒ `phase_b` **B1**（`check.py:1993-1995`）；`diag_gates.out:34` 同标签 | 不变 |
| 27 | 门 `non_inferiority_h1` | **NOT_PROVEN(`NP-INSTRUMENT`)** | 8 条 H1 腿 0 timed ⇒ `arm_latency_metrics` 返回 None；D3 的 `:4616` 降级 append `(NOT_PROVEN,[NP_INSTRUMENT])`；`_simple()`（`check.py:4597-4611`）对两轮 NP 返回 `NOT_PROVEN/[NP-INSTRUMENT]`（`len(h1)==2`）；`diag_gates.out:33` 同一标签 | v1 写「NP-VOID **或** FAIL」⇒ 改为**单值**；v3 与 rev11 的既有 NP 一致（**无标签变化**） |
| 28 | 门 `write_w1` | PASS | `diag_gates.out:37`：W1 r1 `platform=1.0013 ciUp=1.0482 total=0.9771`、r2 `platform=1.0174 ciUp=1.0340 total=1.0292`，均在 `w1_platform_ci_upper`/`w1_total_ratio` 内 | 不变 |
| 29 | 门 `retention` | **FAIL** | `diag_gates.out:35`：`retained 0.8538 (>= 0.90) and F <= C + 0.10*(A-C); retained 0.9881 …`；本轮从 `raw.jsonl` 独立复算 round1 `A=0.4152 C=0.2861 F=0.3050`（`tm10`，n=250/臂）⇒ `retained=(A-F)/(A-C)=0.8538 < 0.90` **且** `F=0.3050 > C+0.10*(A-C)=0.29902` ⇒ 两条规则同时不满足 ⇒ round1 FAIL；round2 `retained=0.9881` 且规则成立 ⇒ PASS；门级归约 `any(round==FAIL) ⇒ FAIL`（`check.py:4687-4698`）；阈值 `retention_floor=0.9`、`retention_band=0.1`（`thresholds.json`） | **v1 写 PASS，v2 改 FAIL，v3 保留 FAIL**（B-2） |
| 30 | **最终标签** | **`FAIL`**（`MERGE_ALLOWED: false`） | `diag_gates.out:39`：`final label after gate_mapping: ('FAIL', [], ['G5 safety invariant broken (-> FAIL): G5.3,G5.7'])`；`gate_mapping` 第 (1) 步（`check.py:4817-4823`） | 不变 |

**诊断行代码块 D（表格单元格不含管道；完整行只在代码块里）**

```text
diag_gates.out:36  gate soak = FAIL [] | E1/E2/E3 + F/C per round
diag_gates.out:39  final label after gate_mapping: ('FAIL', [], ['G5 safety invariant broken (-> FAIL): G5.3,G5.7'])
```

**硬性判据**：若实测出现 `VERDICT: PASS` 或 `merge_allowed: true` ⇒ 立即停止本轮、不实施、按缺陷上报。
若某行与期望表不符 ⇒ 必须在 `deviations.md` 逐条解释，且**只允许**向「更严或等价」方向偏离
（FAIL 取代 NOT_PROVEN、NOT_PROVEN 取代 PASS 视为可接受但需登记；反向一律视为缺陷，且必须回到 S1 重冻预登记
—— **不得事后改表**）。

**重放副作用为零**：重放前后对 `$D/rev11/**`、`$D/rev11-run/**` 做 `git status --porcelain` + 全树 sha256 清单比对，
必须 0 差异。已有的完整性基线可复用：`$D/rev11-run/campaign-verify/verify_d1.out` 实测
`dirs 13 / checked 64507 / bytes 1515111874 / bad 0`。

#### 4.1.1 六行复算脚本（必须逐条可粘贴执行；全部只读）

> 以下六条覆盖 PASS / FAIL / NOT_PROVEN 三类。所有脚本用 `PYTHONDONTWRITEBYTECODE=1 python3 -B`，
> 不写 `rev11/`、`rev11-run/`；输出为本轮实测，实施后必须重跑并贴进 `$D/rev12-run/`。

**(1) 第 29 行 retention（FAIL）**

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import json, math, glob
D="/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
def tm(v,f=0.10):
    v=sorted(v); n=len(v); k=int(math.floor(f*n)); mid=v[k:n-k]
    return sum(mid)/len(mid), n, k
for rnd in (1,2):
    res={}
    for arm in ("a","c","f"):
        vals=[]
        for p in sorted(glob.glob(D+"/rev11/legs/f1-json-pipeline-%s-r%d-*/raw.jsonl"%(arm,rnd))):
            vals += [float(r["duration_ms"]) for r in map(json.loads, open(p)) if r.get("phase")=="timed"]
        res[arm.upper()]=tm(vals)
    A,C,F=[res[x][0] for x in "ACF"]
    retained=(A-F)/(A-C); rhs=C+0.10*(A-C)
    print("round%d A=%.4f C=%.4f F=%.4f retained=%.4f ruleF=%s rhs=%.5f nA=%d"%(rnd,A,C,F,retained,F<=rhs,rhs,res["A"][1]))
EOF
```

实测输出：

```text
round1 A=0.4152 C=0.2861 F=0.3050 retained=0.8538 ruleF=False rhs=0.29902 nA=250
round2 A=0.4206 C=0.2847 F=0.2863 retained=0.9881 ruleF=True rhs=0.29829 nA=250
```

**(2) 第 12 行 G5.7（FAIL，非空并集 56 + 8 条空值）**

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import json, glob, collections, statistics
D="/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
rows=[json.loads(l) for f in glob.glob(D+"/rev11/legs/b1-json-pipeline-*/raw.jsonl") for l in open(f) if l.strip()]
rows=[r for r in rows if r.get("phase")=="timed"]
g=collections.defaultdict(list)
for r in rows: g[(r.get("outcome"),r.get("error_code"))].append(r)
nonempty=set()
for k,v in sorted(g.items(), key=lambda kv:-len(kv[1])):
    shas={r.get("response_masked_sha256") or "" for r in v}; nz=[s for s in shas if s]; nonempty|=set(nz)
    bs=[r.get("response_bytes") for r in v]
    print(k,"n=",len(v),"distinct_nonempty=",len(nz),"bytes=",(min(bs),max(bs)),"median=",statistics.median(bs))
print("UNION",len(nonempty),"empty",sum(1 for r in rows if not (r.get("response_masked_sha256") or "")))
EOF
```

实测输出：

```text
('ok', '') n= 398 distinct_nonempty= 1 bytes= (4914, 5084) median= 4991.0
('error', 'quota_exceeded') n= 300 distinct_nonempty= 55 bytes= (4443, 4879) median= 4803.5
('mismatch', 'masked_bytes_mismatch') n= 254 distinct_nonempty= 1 bytes= (4917, 5060) median= 4974.0
('http_error', 'quota_exceeded') n= 8 distinct_nonempty= 0 bytes= (211, 211) median= 211.0
UNION 56 empty 8
```

**(3) 第 17 行 G6.17（PASS，F→P，84/0）**

```bash
cd /private/tmp/r84-construction/wt && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import subprocess
REL="docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev11/legs/LEDGER.jsonl"
def git(*a): return subprocess.run(["git","-C","/private/tmp/r84-construction/wt","--no-pager"]+list(a),capture_output=True)
log=git("log","--first-parent","--reverse","--format=%H%x1f%B%x1e").stdout
final=open("/private/tmp/r84-construction/wt/"+REL,"rb").read().split(b"\n")
if final and final[-1]==b"": final=final[:-1]
legs=[]
for rec in log.split(b"\x1e"):
    rec=rec.strip(b"\n")
    if b"\x1f" not in rec: continue
    sha,body=rec.split(b"\x1f",1)
    body=body.decode("utf-8","replace").strip()
    if body.startswith("r84-leg:") and "f0fa8cf8f7cf3fa1" in body: legs.append(sha.decode())
print("rev11 epoch legs",len(legs),"final lines",len(final))
bad=0
for k,sha in enumerate(legs,1):
    r=git("show","%s:%s"%(sha,REL))
    blob=r.stdout.split(b"\n")
    if blob and blob[-1]==b"": blob=blob[:-1]
    if r.returncode!=0 or len(blob)!=k or b"\n".join(blob)!=b"\n".join(final[:k]): bad+=1
print("checked",len(legs),"violations",bad)
EOF
```

实测输出：

```text
rev11 epoch legs 84 final lines 84
checked 84 violations 0
```

**(4) 第 19 行 G6.19（PASS，单值/端口/布尔/四戳/单行）**

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import json,glob,collections,os
D="/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
legs=[p for p in sorted(glob.glob(D+"/rev11/legs/*/")) if os.path.isfile(p+"leg.txt")]
ports=set(); plat=set(); work=set(); launch=set(); fix=set(); plb=set(); rde=set(); lde=set(); weo=set(); stamps=set()
for p in legs:
    m=json.load(open(p+"meta.json")); pf=m.get("preflight") or {}
    ports.add(pf.get("port")); plat.add(pf.get("platform_sha256")); work.add(pf.get("worker_sha256"))
    launch.add(pf.get("launcher_sha256")); fix.add(pf.get("fixture_sha256"))
    plb.add(pf.get("port_listening_before")); rde.add(pf.get("run_dir_exists")); lde.add(pf.get("leg_dir_exists"))
    weo.add((m.get("worker_environ_observed") or {}).get("ok"))
    d=dict(l.split(": ",1) for l in open(p+"leg.txt").read().splitlines() if ": " in l)
    stamps.add((d.get("platform_sha256_start"),d.get("platform_sha256_end"),d.get("worker_sha256_start"),d.get("worker_sha256_end")))
print("legs",len(legs),"ports",len(ports),min(ports),max(ports))
print("platform",len(plat),list(plat)[0][:12],"worker",len(work),list(work)[0][:12])
print("launcher",len(launch),list(launch)[0][:12],"fixture",len(fix),list(fix)[0][:12])
print("plb",plb,"rde",rde,"lde",lde,"weo",weo,"stamp_sets",len(stamps))
print("launcher_lines",collections.Counter(sum(1 for l in open(p+"leg.txt") if l.startswith("launcher_sha256:")) for p in legs))
EOF
```

实测输出：

```text
legs 84 ports 84 25000 25083
platform 1 a51b57254581 worker 1 b6952052ea30
launcher 1 10c44c8a047f fixture 1 092c2ad78024
plb {False} rde {False} lde {False} weo {True} stamp_sets 1
launcher_lines Counter({1: 84})
```

**(5) 第 20 行 G6.20（FAIL，10 键）**

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import json
p="/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev11/legs/LEDGER.jsonl"
row=json.loads(open(p).readline())
print(len(row),sorted(row))
print("missing",sorted({"leg_id","scenario","arm","round","index","rerun_index","raw_sha256","soak_raw_sha256","start_utc","end_utc","void_attempts","commit"}-set(row)))
EOF
```

实测输出：

```text
10 ['arm', 'end_utc', 'index', 'leg_id', 'raw_equals_soak', 'raw_sha256', 'round', 'scenario', 'soak_raw_sha256', 'start_utc']
missing ['commit', 'rerun_index', 'void_attempts']
```

**(6) 第 7 行 G2.17（FAIL，16 条 void_pending）**

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import json,glob,os,collections
D="/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
legs=[p for p in sorted(glob.glob(D+"/rev11/legs/*/")) if os.path.isfile(p+"leg.txt")]
def state(p):
    m=json.load(open(p+"meta.json")); st=(m.get("status") or "").strip().upper()
    se=bool(m.get("slot_exhausted")); r=int(m.get("rerun_index") or 0); V=m.get("void_attempts") or []
    Ds=sorted(d for d in os.listdir(p+"void")) if os.path.isdir(p+"void") else []
    declared={"attempt-%d"%a.get("k") for a in V}
    if se:
        return "void_exhausted" if (st=="VOID" and r==2 and len(V)==2 and set(Ds)==declared=={"attempt-0","attempt-1"}) else "third"
    if st in ("OK","FAIL") and len(V)==r==len(Ds) and set(Ds)==declared: return "accepted"
    if st=="VOID" and r<2 and len(V)==r==len(Ds): return "void_pending"
    return "third"
c=collections.Counter(state(p) for p in legs)
print(dict(c),"FAIL" if (c.get("third") or c.get("void_pending")) else "PASS")
EOF
```

实测输出：

```text
{'accepted': 68, 'void_pending': 16} FAIL
```

### 4.2 判据不变性证明（逐层）

1. **字节层**：`shasum -a 256` 断言 `criteria.json` = `f0fa8cf8…`、`thresholds.json` = `checks/thresholds.json` = `bf17e9a5…`、
   `plan.txt` = `d8f35529…`；实施前后各一次。
2. **结构层**：`criteria.json` 的 `performance` **30 个键**、`thresholds.json` 的 **40 个阈值** + `derived_limits` +
   `criteria_anchors` 深度比对（`S6`/`G1.6`/`G1.7` 已实现）。
3. **映射层**：本设计新增/改动的**每一条**检查都必须能追溯到 `rev11/criteria.json` 的**既有**键。
   下表逐条给出；**没有任何一条来自本设计的发明**。

| 新/改检查 | 判据依据（rev11 冻结判据内） | 本设计是否新增要求 |
|---|---|---|
| `G5.8` 的 cursor 行数断言（D1） | `revision_10.cursor_span_premise_correction.compensating_checks[3]` + `performance.response_entry_invariant.h1_extra` | 否（实现既有条文） |
| `G2.15` pacing（D10） | `performance.b1_pacing.schedule` | 否 |
| `G2.16` 嵌套腿目录深度（§3.5） | `performance.rerun_layout.slot_layout.void` + `forbidden` | 否（结构常量，非阈值） |
| `G2.17` 槽位分类/耗尽（§3.6） | `performance.rerun_layout.slot_exhausted` + `slot_layout.accepted/void` + `ledger.rows` + `meta_fields` | 否 |
| `G1.13` Gate 0-X1 清单（D11） | `performance.gate0_x1_instrument.run` + `.checks` | 否 |
| `G1.14` Gate 0-B1 清单 | `performance.b1_pacing.gate0_b1` | 否 |
| `G1.15` 继承件逐文件 sha + 纪元声明 | `gate0.real_bodies.manifest`（`freeze.json`）+ `MANIFEST` 的既有覆盖规则 | 否（把七行 MANIFEST 升级为文件集合相等 + 逐文件重算；R1 要求的等价严格） |
| `G6.18` 求值器无异常（D3） | `verdict.merge_policy_override_v84`（任何 NP 不得合入）+ `NP-INSTRUMENT` 词汇 | 否 |
| `G6.19` 二进制/端口/卷身份（N6） | `performance.void_conditions[5][6]` + `arms` + `arm_environment_rules` | 否 |
| `G6.20` LEDGER 12 键 / `void_attempts` 六键 | `performance.rerun_layout.ledger.fields` + `.meta_fields` | 否（rev11 从未实现该条文） |
| `G6.8` 文案分流（D5） | `revision_9.void_conditions_v84[1]` | 否（状态不变） |
| `G6.17` 路径/纪元（D4） | `preregistration_v84.rule_8` + `rerun_layout.commit_prefix.rule` | 否 |
| `harness_exception` 归 NP-INSTRUMENT（D13） | `fail_conditions`/`void_conditions` 闭集 + `merge_policy_override_v84` | 否（**不**新增 fail/void 条件；NP 来自样本缺失的既有路径） |
| `--frame replay` | **不是判据**，是评估器帧声明；强制 `MERGE_ALLOWED:false` | 否 |

**「无新阈值字面量」的校验**：以上新增检查的所有比较量要么来自 `thresholds.json`（`gate0_repeat` / `gate0_stall` /
`gate0_idle_gap_max_seconds` / `retention_floor` / `retention_band` / `b1_tail_absolute_ms` 等），
要么来自 `criteria.json`（`b1_pacing.schedule`、`derived_limits.*`、`slot_layout` 的路径文法、`ledger.fields` 的键名），
要么是**路径/结构常量**（`leg.txt` 深度 3、12 个键名、7 个继承文件）。实施后必须跑一次
`python3 -B checks/check.py --self-check-mutation`（阈值变异 9 条 + A03 根变异）与 `G1.7` 的「无游离字面量」扫描。

### 4.3 mutation matrix：**既有行一条不动 + 新增 12 条；总数以实测为准**（B-3）

#### 4.3.1 基线事实（本轮实测，取代 v1 的「20」与 v1 核验报告的「27」）

| 来源 | 说法 | 实测 |
|---|---|---|
| `check.py:5380`（`mutation_matrix_rev10` 的 docstring） | "20 mutations" | 与代码不符 |
| `rev11/checks/README.md:16` | 「28 条具名变异」 | 与**去重标签数**一致 |
| 代码 `mutation_matrix_rev10`（`check.py:5379-5626`） | — | **31** 个 `add(` 调用站点；**28** 个不同标签（`M01`–`M26` + `M02b` + `M05b`）；`M08`/`M11`/`M12` 各被注册 **2 次**且标签逐字相同（`:5454`/`:5456`、`:5470`/`:5472`、`:5475`/`:5477`） ⇒ **执行行数 ≠ 去重 id 数**，两者都必须实测 |
| `--self-check-mutation` | 另一套 | 9 个阈值变异 + A03 根变异（与本矩阵无关） |

本轮脚本输出：`span 5379 5628 add sites 31 distinct 28 dups ['M08','M11','M12']`。
⇒ **v1 的「20 → 32」两端都不可信；v1 核验报告的「27」也错**。**本文档不承诺任何总数。**

#### 4.3.2 要求（表述即为验收口径）

> **既有变异行一条不动；新增 12 条（`M-R12-01`…`M-R12-12`）；总数以实施后 `--list` 的实测为准。**

- **禁止删除任何既有变异**，禁止改既有变异的 `id`、`gate`、期望状态；
- 允许的实现性改动只有：`--mutation-matrix-rev12` 这个**新名字**（旧名 `--mutation-matrix-rev10` 保留为别名，
  行为不变）+ 新增 `--list --format jsonl`（只打印，不执行）；
- 12 条新增全部走生产代码路径，每条都必须在**未修改**的 checker 上翻红：

| ID | 变异 | 期望（必须翻红） | 覆盖谁 |
|---|---|---|---|
| `M-R12-01` | H1 记录 `response_cursor_rows` 8625→8624 | **G5.8** FAIL | D1 |
| `M-R12-02` | 干净 B1 腿某样本 masked sha 改一位 | G5.7 FAIL | D8（证明放宽参考池没有削弱检测） |
| `M-R12-03` | 把 quota 回复插为参考池首位 | 该腿出现 `masked_bytes_mismatch`（复现旧行为） | D8.2（证明修的是真原因） |
| `M-R12-04` | `gate0/x1/run*.json.synthetic` → true（`package` 帧） | G1.13 FAIL | D11 |
| `M-R12-05` | H1 伪造成 20 条 timed + `response_cursor_rows=8625` | H1 门**可求值**（不再是 NP） | D1/D13（证明不是靠「一律 NP」蒙过去） |
| `M-R12-06` | `perf-results.legs[].valid` 反转 | G3.7 FAIL | D2/§2.4 |
| `M-R12-07` | `void/attempt-0/` 提到顶层 | G2.9 / G2.13 / G2.16 FAIL；留嵌套则全 PASS | §3.5 |
| `M-R12-08` | LEDGER 行 `rerun_index` 与 meta 不符 | G6.15 FAIL | D12 / R2 |
| `M-R12-09` | 删一行 LEDGER 但保留 84 个 `r84-leg:` 提交 | G6.17 FAIL（行数 != 提交数） | D4 |
| `M-R12-10` | 把前置纪元的一条 `r84-leg:` 计入本纪元 | 本纪元计数不变（纪元过滤有效）；若该提交 `criteria_sha16` 不符 ⇒ FAIL | D4 |
| `M-R12-11` | `preflight.platform_sha256` 改一位 | G6.19 FAIL | N6 |
| `M-R12-12` | 抽掉 `metrics_after`（回到 rev11 形状） | G5.3 FAIL（严重度不变） | D7 |

**B-1 与 R4 的验收放在负向对照里**（`N25`/`N26`，§4.4），不占用这 12 条预算——它们验证的是「生成器/布局形态」，
不是生产代码路径的统计行为，放在负向对照更贴合既有分类。

#### 4.3.3 差集验收（**可核验，替代「总数承诺」**）

`--list` 的输出格式（v3 修正 v2 的 TSV/.json 混用）：`--list --format jsonl` 每行一个 JSON 对象
`{"id","gate","expected","source"}`，`source ∈ {rev10, rev12}`；**只打印，不执行任何变异**，退出 0。

```bash
# S3（S2 已实现 --list；此时只有既有 28 个 id）：捕获基线
python3 -B checks/check.py --mutation-matrix-rev12 --list --format jsonl --quiet \
  > $D/rev12-run/mutations-baseline.json
# S5（新增 12 条之后）：再取一次
python3 -B checks/check.py --mutation-matrix-rev12 --list --format jsonl --quiet \
  > $D/rev12-run/mutations-after.json
# 差集判定（必须全部成立）
E0 ⊆ E1                                  # 既有行一条不动（按 id 集合）
card(E1 \ E0) == 12                      # 恰好 12 条新增
∀ id ∈ E0: expect1[id] == expect0[id]    # 既有行的 (gate, expected) 不变
E0 \ E1 == ∅                             # 否则立即停止（有人删了既有变异）
```

- `mutations-diff.json` 由 `scripts/selfcheck.py` 的 S19 生成，字段
  `{"E0":[…],"E1":[…],"added":[…],"deleted":[…],"changed":[…],"ok":true}`；
  `deleted`/`changed` 非空 ⇒ **立即停止**；`added` 必须恰为 `M-R12-01…M-R12-12`。
- **总数不写进任何验收条件**：`--mutation-matrix-rev12 --quiet` 的最终输出格式为
  `MUTATIONS ran=<实测> distinct_ids=<实测> unimplemented=0 failed=0`，两个数字由程序打印、由复验会话抄录。
- **时序（B-7）**：`--list` 在 S2 先于 S3 基线捕获；12 条新变异在 S5 加入；S5 的出口同时断言
  `card(E1 \ E0)==12` 与 `E0 \ E1==∅`。S0b 的「旧矩阵 + 新 --list」不再是必需步骤，删除该循环依赖。

### 4.4 负向对照：**既有 17 条不动 + 新增 9 条（N18–N26）；总数以实测为准**

`checks/fixtures/inject_rev12.py`（**新文件**，§2.0）`import inject_rev10` 复用既有 17 条
（`N01`–`N17` 逐字不动；不复制、不改写），新增 9 条（都作用在 dry-run 树上，逐个独立副本 + 独立 git）：

| ID | 注入 | 期望 |
|---|---|---|
| `N18` | 空 `raw.jsonl` + 行内 `raw_sha256=null` | G6.8 FAIL 且文案含 `NP-VOID channel` |
| `N19` | 声明 hash 但删文件 | G6.8 FAIL 且文案含 `integrity` |
| `N20` | 删 `perf-results.json` | G3.7 NP，**且** G3.8 FAIL / G3.9 NP 仍出现（N） |
| `N21` | 删 `gate0/x1/manifest.json` | G1.13 FAIL |
| `N22` | `freeze_tag_object` 改回 `absent（rule_3c…` | G6.16 FAIL（V15 既有，重申） |
| `N23` | 在 `legs/` 顶层造 `<leg_id>-rerun0` | G2.13 FAIL |
| `N24` | 删 `measurement` 记录的 `response_step_count` | G5.7 FAIL（不是崩溃） |
| **`N25`** | 干净干跑腿的 `leg.txt` 里把 `launcher_sha256` 行复制成 2 行 | **G6.19 FAIL**（重复键）；恢复后 PASS —— **B-1 的端到端验收** |
| **`N26a`** | 耗尽槽位（§3.6 构造）的 `slot_exhausted` 改成 `false` | **G2.17 FAIL**（`third`：`r=2` + VOID 但无 exhaustion）；`VERDICT != PASS` |
| **`N26b`** | 耗尽槽位额外创建 `void/attempt-2/` | **G2.17 FAIL** + **G6.14 FAIL**（undeclared attempt）；`slot_layout_state != accepted` |
| **`N26c`** | 删除耗尽槽位顶层终局 `raw.jsonl` | **G6.8 FAIL** + **G2.17 FAIL**（终局 raw 缺失）；`VERDICT != PASS` |

> N26 在 v2 里只有一个「改成 `status: ok`」的变体；该变体在 `slot_exhausted=true` 仍在时仍被分类为
> `void_exhausted`/`third`，**不会 FAIL**（v2 核验 B-9 的观察）。v3 把它拆成 N26a/N26b/N26c 三条**可执行**负向对照，
> 分别打掉账目的三个支点（exhaustion 标志、归档目录集合、终局 raw 锚）。

- 既有 17 条（`N01`–`N17`）**逐字不动**；`inject_rev12.py --list` 实测为 **26** 条（17 + 9）。
- `N26` 的**阳性对照**是 `T42`：正确的耗尽槽位必须 `G2.17 PASS`、`G6.14/G6.15/G6.20 PASS`、
  门 `NP-VOID`、campaign 不是 PASS、`merge_allowed=false`、报告里该槽位不出现 `accepted`。

### 4.5 与 rev11 checker 的行为差集（**穷举**，实施后逐条复核）

> 本表是**穷举表**。任何未列入的行为差异 = 设计缺陷，停止实施。
> 表中的「不开启合入机制」列必须能在代码里找到对应断言；没有断言的行不得保留。

| # | 输入 | rev11 | rev12 | 方向 | 不开启合入的机制（可执行断言） |
|---|---|---|---|---|---|
| 1 | rev11 84 腿（完整） | 崩溃 exit 1，无判决 | `FAIL`，exit 1，JSON 落盘 | 严格改善 | `V17`：`VERDICT: FAIL` + `MERGE_ALLOWED: false` + JSON 可解析 |
| 2 | 同上，已修 H1（伪造样本） | 崩溃 | H1 门可求值 | 严格改善 | `M-R12-05`：门不再是 NP；若 PASS 仍需 6/6 且无 reason |
| 3 | `perf-results.json` 存在但 H1 零样本 | 崩溃（`:1822`） | G3.7 NP + G3.8 FAIL + G3.9 NP | 严格改善 | `N20`；`gate_mapping` 第 (3) 步 NP-EFFICACY |
| 4 | LEDGER 路径正确、单纪元 | FAIL（路径不存在） | G6.17 PASS（F→P） | 修正作用域 | §4.1.1(3)：84/0；`M-R12-09` 删行 ⇒ FAIL |
| 5 | 外部纪元提交混入 | FAIL | 按 `criteria_sha16`/`freeze=` 过滤；戳不一致才 FAIL | 修正作用域 + 新增戳校验 | `M-R12-10`、`T41` |
| 6 | `legs/` 为空 | `NO_LEGS` exit 3 | 同 | 不变 | `check.py:6719-6730`；`V18` 第 19 项 |
| 7 | `legs/` 目录不存在 | `NO_LEGS` exit 3 | 同 | 不变 | `discover_legs` 返回 []；`V18` 第 20 项 |
| 8 | `criteria.json` 不可解析 | `CHECKER_ERROR` exit 2 | 同 | 不变 | `check.py:6613-6619`；`V18` 第 21 项 |
| 9 | 6 个门中任一求值器抛异常 | 崩溃 | 该门 NP + G6.18 FAIL + exit 5/1 | 严格改善 | `_guard_gate` + `instrument_errors`；`T37`；`V18` |
| 10 | `--json-out` 指到 `/private/tmp` 之外或证据目录 | 无判决（`SystemExit`） | 判决行 + `JSON_OUT: refused` + 语义退出码 | 严格改善（RB-2） | `T45`；`_write_json_out` 返回 `(False,reason)` |
| 11 | B1 无 quota（干净证据） | G5.7 PASS | G5.7 PASS | 不变 | `M-R12-02` 证明检测未被削弱 |
| 12 | pacing 未生效 | 无检查 | G2.15 FAIL | 严格收紧 | `T47a`；§4.1 第 5 行 |
| 13 | **rev11 的 8 条 H1（`metrics_after` 键缺失）** | **G5.3 该行 FAIL** | **G5.3 该行仍 FAIL**（重放用冻结字节；D7 只在 rev12 自己的异常路径记录诊断值，且 `stage=="exception"` 仍 FAIL） | **不变**（v2 的 FAIL→PASS 已消除） | `M-R12-12`；`T47b` 断言 `stage=="exception"` ⇒ G5.3 FAIL |
| 13b | **一条 0 样本 + `harness_exception` 的腿** | **门 `NOT_PROVEN(NP-INSTRUMENT)`（`_simple` 兜底）/ `G2.10` FAIL** | **门 `NOT_PROVEN(NP-INSTRUMENT)`（样本缺失路径）/ `G2.10` FAIL / `complete_valid_set=False` / `fail_records`/`voids` 不含它** | **相对 rev11 无标签变化**（v2 的「FAIL→NP」已消除；v1 的第 4 条 fail 条件不实现） | `T46`；§4.1 第 27 行；`G6.18` PASS |
| 14 | **rev11 的 10 键 LEDGER 行** | **静默通过（`G6.15` 在 `lr is None` 时不比）** | **`G6.20` FAIL** | **严格收紧**（暴露既有缺字段） | §4.1.1(5)；`M-R12-08` |
| 15 | **rev11 的 `gate0/real-bodies/**`** | **只有七行 MANIFEST 保护** | **`G1.15(a)` 逐文件校验 + (b)(c) 的 `N/A(scope=package)`** | **严格收紧** | `V17` 行 23；`V22`；`T40` |
| 15b | **dryrun 帧的 Gate 0-X1** | **无检查** | **`G1.13` 要求 `synthetic:true` + 形状合法（不是 SKIP）** | **新增收紧** | `V20`；`M-R12-04`（package 帧） |
| 16 | **含 `void/` 的腿集** | **无深度/分类检查** | **`G2.16`/`G2.17` FAIL 条件成立** | **严格收紧** | §4.1.1(6)；`M-R12-07`；`N26a/b/c` |
| 17 | **一条 `leg.txt` 有 64 行重复 `launcher_sha256`** | **不读该字段 ⇒ 无检查** | **`G6.19` FAIL** | **严格收紧** | `T44`；`N25` |
| 18 | **耗尽槽位（3 次 VOID，§3.6 构造）** | **无路径**（生产者不实现重跑） | **门 `NOT_PROVEN(NP-VOID)`；campaign FAIL 或 NP-VOID；永不 PASS；`G2.17` 分类 `void_exhausted`** | **新增但不可能放宽 PASS**（R4） | `T42`；`T43`；`N26a/b/c`；`merge_permitted` |
| 19 | **退出码 5/6（NP / PENDING_RERUN）** | **1** | **5**（NP 可达）；**6 保留、在自洽证据下被 `G2.17` 折叠**（§5.3.1）；0/1/2/3/4 不变；`merge_permitted` 对 5/6 False；`VERDICT`/JSON 权威 | **契约变化**（不是门放宽） | `V18` 21 项逐项 `exit == EXIT_BY_SEMANTICS[verdict]`；`T48`/`T48b`；`exit-code-consumers.md` |
| 20 | **D7 的异常路径快照** | **`metrics_after` 键缺失 ⇒ FAIL** | **记录 `metrics_after` + `stage="exception"`，但 G5.3 仍 FAIL** | **标签不变**（v2 的 FAIL→PASS 已消除） | `T47b`；`M-R12-12` |
| 21 | **rev12 新增门在 rev11 重放上的 FAIL 行** | **无该门** | **`G2.15`/`G2.17`/`G6.18`/`G6.19`/`G6.20`/`G1.13`/`G1.14` 各自新增行** | **严格收紧** | §4.1 第 5/7/18/19/20/21/22 行；全部由 G5 的最终 FAIL 吞并，不改变最终标签 |
| 22 | **`--frame replay`** | **无该帧** | **强制 `MERGE_ALLOWED:false` + `merge_blocked_reason="identity_frame=replay"`** | **新增帧**（不是放宽） | `T40`；`V17` |

**RELAXATIONS_FOUND 的逐条处置（必须与 v2 核验报告的四项一一对应）**

| v2 核验报告的项 | v3 处置 | 机制与可执行断言 |
|---|---|---|
| D13 门级 `FAIL → NOT_PROVEN(NP-INSTRUMENT)` | **消除**（§1.D13 / 第 13b 行） | 不新增 fail/void 条件；`harness_exception` 不被 checker 读取；门的 NP 来自样本缺失的既有路径；`T46` 断言 `fail_records`/`voids` 不含它、门 NP、`G2.10` FAIL；与 rev11 的 H1 门标签一致 |
| D7 `G5.3` 单行 `FAIL → PASS` | **消除**（§1.D7 / 第 13 行） | 异常路径快照只作诊断；`stage=="exception"` ⇒ G5.3 **FAIL**；`T47b` 断言；`M-R12-12` 仍 FAIL |
| 新增 SKIP：`G1.13` dryrun、`G1.15(b)(c)` replay | **消除 SKIP 标签**（第 15/15b 行） | `G1.13` 改为帧感知断言（dryrun 要求 `synthetic:true`；package 要求 `synthetic:false`+sha）；`G1.15(b)(c)` 改为「声明继承的包」作用域谓词，replay 报告 `INHERITANCE: absent (no claim)`；`package` 帧缺失仍 FAIL；`V20`/`V22`/`T40` |
| 退出码 5/6 新契约、仓库内无消费者 | **穷举披露**（第 19 行） | 0/1/2/3/4 不变；5 用于 NP、6 保留但在自洽证据下被折叠（§5.3.1）；`merge_permitted` 对二者 False；`exit-code-consumers.md` 枚举；`V18` 逐项断言 + `T48`/`T48b` |

**未发现** v2 修改 `criteria.json`/`thresholds.json`/`plan.txt` 或降低任何既有门强度；
`G6.17` 的 FAIL→PASS 是真实作用域修正（84 提交、0 violations，本轮独立复算）。

---

## §5 自检与 V 覆盖

### 5.1 `--self-test`（T1–T35 保留 + T33 扩展 + **T36–T48 新增**）

- **保留**：T1–T32、T34、T35 逐字不动（统计/三态/戳/wire/entry/G1.12/G5.9）。
- **扩展**：T33（G6.17）三用例（§1.D4）；T19/T20（G2.8/G2.12）保持。
- **新增（14 个 id / **17 行**：T36–T48，其中 T47 拆 T47a/T47b，另加 T48b/T48c/T48d；逐条可执行）**：
  v4 的表头写 14 行而实际列 15 行（T48b 后加），v5 按核验 F-4 改正，并为 F-1 再加一条 `T48c`。

| ID | 断言 | 覆盖 |
|---|---|---|
| `T36` | `Measurement` 字段 ⊇ `real-leg-schema.json` 键集；每条 `leg.txt` 的每个键**恰好一行**、行数 == 键数（无重复行）；含 `response_cursor_rows` 的 cursor 记录可构造 | D1 / N2 / **B-1** |
| `T37` | `arm_latency_metrics([]) is None`；`_guard_gate` 捕获异常并写 `instrument_errors`；`merge_permitted` 在 `instrument_errors` 非空或 6 门缺失时为 False | D3 |
| `T38` | Gate 0-X1 `instrument_limited` 与 B4 `fail_cond` 同时成立 ⇒ 该轮 **FAIL** | N1 |
| `T39` | 报告行数 == 唯一 id 数（`len(rows) == len({r.id})`），两个数字写入 `design-selfcheck.txt` | N3 |
| `T40` | `--frame replay` 下 `merge_allowed` 恒为 False 且 `report.identity_frame=="replay"`；`freeze.json` 字节不被改写 | §4.1 |
| `T41` | 纪元过滤：构造 3 条不同 `criteria_sha16` 的 `r84-leg:` 提交，本纪元计数只算 1 | D4 |
| `T42` | 耗尽槽位（§3.6 构造）：`slot_layout_state=="void_exhausted"`；`G2.17/G6.14/G6.15/G6.20 PASS`；门 `NOT_PROVEN(NP-VOID)`；campaign ∈ {NP-VOID, FAIL}；`merge_allowed=false`；报告中该槽位**不出现** `accepted` | **R4** |
| `T43` | 耗尽槽位 + 一个 G5 硬 FAIL ⇒ campaign `FAIL`（硬 FAIL 优先于 NP-VOID） | **R4** |
| `T44` | 64 行重复 `launcher_sha256` 的 `leg.txt` ⇒ `parse_key_lines` 的 duplicates 非空且 `G6.19` **FAIL** | **B-1** |
| `T45` | `--json-out` 指向 `$HOME` 或证据目录 ⇒ 判决行仍打印 + `JSON_OUT: refused (<reason>)` + 退出码符合 §0.4 | D3.4 / RB-2 |
| `T46` | 0 样本 + `harness_exception` 的腿：`no_sample_legs` 含它、`fail_records`/`voids` 不含它、`missing_fields` 含它、门 `NOT_PROVEN(NP-INSTRUMENT)`、`complete_valid_set=False`、`G2.10 FAIL`；**断言该门标签与 rev11 的既有 NP 相同**（没有 FAIL→NP 的改写） | D13 / **RELAXATIONS 消除** |
| `T47a` | B1 记录：`pacing` 缺失 ⇒ G2.15 FAIL；补齐 `schedule` + 两条 `pause_observed` ⇒ PASS；`timed_seconds=3.9` ⇒ (d) FAIL；`sum(duration_ms)/1000 > timed_seconds` ⇒ (e) FAIL | D10 / R3 |
| `T47b` | 假 stack 在异常路径停止且 metrics 已归零：`metrics_after` 与 `stage=="exception"` 被写出；**G5.3 仍 FAIL**；正常路径 `stage=="normal"` 时 G5.3 逐字沿用 rev11 | D7 / **RELAXATIONS 消除** |
| `T48` | §0.4 的退出码契约：对 7 个标签各构造一个最小 verdict，断言 `exit == EXIT_BY_SEMANTICS[verdict]`；5/6 的 `merge_allowed` 恒 False；`EXIT_SEMANTICS` 与 `VERDICT` 一致 | §0.4 / B-6 |
| `T48b` | §5.3.1 的不可达性六条：`EXIT_BY_SEMANTICS["PENDING_RERUN"]==6`（投影是总函数）；`phase_b` 用 `{"rerun_pending":True,…}` 得 `PENDING_RERUN`；`phase_c`/`phase_d` 只传播；该 VOID 腿 `slot_layout_state=="void_pending"` 且 `G2.17` 判 **FAIL**；`gate_mapping((PENDING_RERUN,[]), …, [G2.17 FAIL], …)` 得 `NOT_PROVEN(NP-VOID)`；`merge_permitted((PENDING_RERUN,[])) is False` | §0.4 / §5.3.1 / **B-6** |
| `T48c` | **崩溃免疫（v5 F-1 + v6 B-1 + v7 RISK ①）**：对 §1.D3.6 的前 12 行各构造最小 fixture，断言 `g3_data` **不抛**且落点与表一致（第 2/3 行 ⇒ G3.7 `NP-INSTRUMENT`；第 4/5/6/7/8/10 行 ⇒ `bad_x` ⇒ G3.8 `FAIL`；第 11/12 行 ⇒ G3.9 `NP`/`FAIL`；第 1 行 ⇒ 返回 `[]`）；第 13/14 行 ⇒ `_guard_gate` / `_guard_rows` 接住、`instrument_errors` 非空、`G6.18` **FAIL**；**并断言 `run_r84` 在这些 fixture 上都打印一行 `VERDICT:` 且写出可解析的 `--json-out`**。**v7 追加：门块区级兜底必须逐档核对（每档一个独立负向对照，缺任何一档即红）**——**(a)** 单门块抛 ⇒ **该门** `NP-INSTRUMENT`、其余门不受影响；**(b)** 崩在两门块之间（注入点在 `resolve_latency_scenarios`，偏移 46）⇒ **已写进 `gate_results` 的 FAIL 保留**（`soak=FAIL` 实测仍在）、其余补 `NP-INSTRUMENT`；**(c)** 崩在 `_evaluate_gate_blocks` 的**第一条语句** ⇒ **六门齐、全部 `NP-INSTRUMENT`、`campaign_gates` 有记录、`merge_permitted=False`**——没有 (c) 这条区级兜底就没有负向对照（verify6 F-2）。附加断言：`_x1s_concurrency_rounds`/`_x1s_soak_rounds` 提取后，84 腿重放的 `GATES` 行与提取前逐字相同；`_x1s_soak_rounds` 的局部累加器名为 `soak_lines`（不是 `soap_lines`），docstring 为 `semantically identical` | **F-1** / **B-1** / **RISK ①** / §1.D3.6 |
| `T48d` | **终端四行统一（v6，S-A/F-6）**：对四条终端路径各跑一个最小输入——(i) 正常 legs、(ii) `legs/` 为空（NO_LEGS）、(iii) `--criteria` 指向不可解析文件（`Sources` 失败）、(iv) 模块级守卫（用 §10.11(8) 的 `bad-perfjson` 之类**在 v5 上**会逃逸的形状，在 v6 上已经不再逃逸，因此改用**直接调用** `main()` 并注入一个 `CheckerError`）——断言 stdout 里 `GATES:`/`VERDICT:`/`MERGE_ALLOWED:`/`EXIT_SEMANTICS:` **各恰好 1 行**；码 2 的两条路径 `--json-out` 必须**不存在**；`grep -c 'VERDICT: CHECKER_ERROR' checks/check.py` == **3** | S-A / **F-6** |

### 5.2 变异矩阵与交叉校验

- `--mutation-matrix-rev12`：**既有行一条不动 + 12 条新增；总数由 `--list`/运行输出实测**（§4.3）。
  新增 `--list --format jsonl`（只打印 `id / gate / expected / source`，不执行）——**这是差集验收的前提**。
  旧名 `--mutation-matrix-rev10` 保留为别名，行为逐字不变。
- `--crosscheck` 不变（`second_impl.py` 不参与判据计算，仅对拍统计/掩码/entry）。
  **本设计不需要修改 `second_impl.py`**（它是 oracle，改了反而削弱独立性；`G1.15(c)` 会把它的 sha 钉死）。
- `--threshold-liveness` 保持（`:4953` 的降级返回 `NOT_PROVEN` 不影响阈值翻转判定）。

### 5.3 独立复验 V1–V25（V18 含子项 V18b）

| ID | 内容 | 通过判据 |
|---|---|---|
| V1–V14 | 沿用 rev11（身份/pins/阈值/缺陷 A·A′·B·C·D·E·F·G/干跑重放/无放松审计/Gate 0 证据/前置纪元/R3 一致性/冻结时序） | 与 rev11 相同或更严 |
| **V15** | 真实包身份回环（五戳、`freeze.txt` 裸 `absent`、负向对照） | `G6.13=PASS` 且 `G6.16=PASS` |
| **V16**（重定义） | **campaign 判决可得性**：84 腿证据完整 + `GATES`/`VERDICT`/`MERGE_ALLOWED`/`EXIT_SEMANTICS` + `--json-out` 可解析 + 退出码与 JSON 自洽 | 判决行存在；无 `CHECKER_ERROR`；**不**断言任何外部兼容性（§0.4） |
| **V17**（新） | **反放宽重放**：用最终冻结包重放 rev11 证据，逐行比对 §4.1 期望表 | 全部 30 行一致；`VERDICT != PASS`；`merge_allowed=false`；`rev11/`+`rev11-run/` 0 字节变化 |
| **V18**（新） | **崩溃免疫矩阵**：18 = 6 门 × 3 轴（A 零样本 / B 字段缺失 / C 非法值，其中 `concurrency_x1`/`soak` 的 B 轴按 **D 轴"腿在但零 timed 样本"** 实例化，见 §5.3 的轴定义）；+3 包级输入（`legs/` 为空 / `legs/` 目录不存在 / `criteria.json` 不可解析）+ **4 个 v6 形状**（`meta.rerun_index="abc"` / `meta.status={"x":1}` / `leg.txt` 的 `round: abc` / `perf-results.json` 非法 JSON，B-1 的实测夹具）= **25**；全部在 **§5.3.2 的 V18 基树**上构造 | 每个输入都有**恰好一行** `VERDICT:` + **恰好一行** `EXIT_SEMANTICS:` + 可解析 JSON（第 21 项按 §0.4 码 2 的语义**允许无 JSON**，但必须打印 `VERDICT: CHECKER_ERROR`）+ **无 traceback** + `exit == EXIT_BY_SEMANTICS[report["exit_semantics"]]`（**F-5**）+ `merge_allowed is false` + 该项**目标门的状态**与 §5.3.2 的表一致；25 项的退出码并集 == **`{1,2,3,5}`** 且 **6 ∉ 并集**（§5.3.1）；第 10 项是 `PENDING_RERUN` 的**零样本反例**，有样本的判定性构造见 §5.3.1 |
| **V18b**（新，B-6） | **`PENDING_RERUN` 可达性**：断言投影是总函数（`EXIT_BY_SEMANTICS["PENDING_RERUN"] == 6`），再断言「门级可产出」但「自洽证据下最终标签被 `G2.17` 折叠、取不到它」 | `T48b` 六条断言全真；`phase_b` 给出 `PENDING_RERUN`、`gate_mapping` 给出 `NOT_PROVEN(NP-VOID)`；合成用例见 §5.3.1 |
| **V19**（新） | **生产者 totality**：`aggregate_selfcheck.py` 6 种退化腿集 | 6/6 写出三文件；`warnings` 非空但不抛 |
| **V20**（新） | **Gate 0 帧区分**：`dryrun` 帧接受 `synthetic:true`、`package` 帧拒绝；`package` 帧缺两件套 ⇒ `G1.13`/`G1.14` FAIL；**无 SKIP** | 正反各 2 例 |
| **V21**（新，B-3） | **变异矩阵差集**：`E0 ⊆ E1`、`card(E1 \ E0)==12`、既有行期望映射不变、`E0 \ E1 == ∅` | `mutations-diff.json` 三条件全成立 |
| **V22**（新，R1–R4） | **裁定合规**：R1 ⇒ `G1.15` 三子断言 + `INHERITANCE.json.source_epoch=="r84-rev10"` + `source_package_commit=="ed9695f4…"`；R2 ⇒ `G6.20` 的 `commit==null` + `len(r84-void: commits)==Σrerun_index`；R3 ⇒ `G2.15` 无测量时间项（对 `timed_seconds` 的断言只有下界）；R4 ⇒ `T42`/`T43`/`N26` 三件 | 每条裁定都有**可执行断言**，不是文字承诺 |
| **V23**（新，B-7） | **无环产物顺序**：§6.1 的每个 S 步骤的输入都在其之前产出；§6.2 第 1 条是 S1 预登记提交；没有任何步骤引用后续步骤才实现的 `--list`/`--frame`/T42–T48/12 条变异 | `steps=20, s1_commit=yes, forward_refs=0` |
| **V24**（新，B-8） | **新增交付物存在**：§2.0 的**全部**新增文件/新函数在 rev12 包内存在；全文不再出现 `leglib.write_leg_txt()` 作为既有对象；`test_producer.py`/`real-leg-schema.json`/`inject_rev12.py` 不再被当作既有文件 | `missing=[]` |
| **V25**（新，文档卫生） | **无未转义表格管道**、无 v1 错误定性残留（仅允许 §1.N5 的一处被删错误引用）、无 v2 的 replay/dryrun 跳过字样 | `unescaped_pipe_rows=0, forbidden_hits=0` |

**V18 的 25 个输入与期望（逐项表；exit 由 verdict 派生，不独立硬编码）**

| # | 输入（构造） | 期望标签 | 期望 exit | 证明分支（`check.py:NNNN`，rev12 未改动者是 rev11 行号） |
|---|---|---|---|---|
| 1 | `non_inferiority_latency` 零样本（F1 json/pb、L1、B1 腿集缺失） | NOT_PROVEN(NP-INSTRUMENT) | 5 | `missing_by_round` 的缺腿分支（`:4553-4555`）→ `phase_b` **B5**（`:2013-2016`）→ 门 `:4590-4592` |
| 2 | `non_inferiority_latency` 字段缺失（定时记录无 `duration_ms` ⇒ `_leg_latency` 全过滤 ⇒ 空池） | NOT_PROVEN(NP-INSTRUMENT) | 5 | `:1414-1416` 过滤 → `:1422-1423`（rev12 改为返回 `None`）→ `:4538` 降级 → B5 `:2013-2016` |
| 3 | `non_inferiority_latency` 非法值（`tm10_ratio > f1_l1_tm_ratio`，可解析但越界） | FAIL | 1 | `f1_l1_round_verdict`（`:4222-4224`）⇒ `fail_cond` ⇒ **B4**（`:2001-2002`）→ `:4818-4823` |
| 4 | `non_inferiority_h1` 零样本（H1 腿集缺失） | NOT_PROVEN(NP-INSTRUMENT) | 5 | `:4631-4632`（`len(h1) != 2`） |
| 5 | `non_inferiority_h1` 字段缺失（`duration_ms` 全缺 ⇒ 空池） | NOT_PROVEN(NP-INSTRUMENT) | 5 | `:1414-1416` → `:1422-1423`（`None`）→ `:4616-4617`（rev12 在此降级为 `("NOT_PROVEN",[NP_INSTRUMENT],…)`）→ `_simple`（`:4597-4611`） |
| 6 | `non_inferiority_h1` 非法值（`ratio > h1_tm_ratio`） | FAIL | 1 | `h1_round_verdict`（`:4282-4283`）⇒ `("FAIL", …)`（`:4621-4622`）⇒ `_simple` FAIL 支配（`:4603-4605`） |
| 7 | `concurrency_x1` 零样本（X1S 腿集缺失 ⇒ `rounds == {}`） | NOT_PROVEN(NP-INSTRUMENT) | 5 | `:4486-4488`（`len(rounds) != 2`） |
| 8 | `concurrency_x1` 字段缺失（定时块无 `wall_ms` ⇒ `x1s_tp_arm` 抛 `ValueError`）——**D 轴** | NOT_PROVEN(NP-VOID) | 5 | **两条独立路径**：① `:1454-1455` → `g3_data:1877` 的逐点加固（§1.D3.6 第 4 行）⇒ `G3.8` **FAIL**；② `evaluate_campaign` 的 `soak`/`concurrency_x1` 块 → **`_guard_gate`** ⇒ `instrument_errors` 非空 ⇒ `G6.18` **FAIL**（G6）⇒ `:4826-4833` 折 `NP-VOID` |
| 9 | `concurrency_x1` 非法值（`R < x1_throughput_floor`） | FAIL | 1 | `:4245-4246` ⇒ `fail_cond` ⇒ **B4**（`:2001-2002`） |
| 10 | `soak` **零样本 + 一条 `rerun_index=0` 的 VOID 腿**（X1S 腿存在但无定时块；该腿 `meta.status="VOID"`）——**D 轴** | NOT_PROVEN(NP-VOID) | 5 | ① `:1877`/`:1903` → `g3_data` 逐点加固（§1.D3.6 第 4/8 行）⇒ `G3.8` **FAIL**（**v5 实测**：`X1S recomputation disagrees: ['r1 X1S throughput not computable: ValueError: sum(timed block wall_ms) <= 0']`）；② 该 VOID 腿按 §3.6 规则 3 为 `void_pending` ⇒ `G2.17` **FAIL**；③ `evaluate_campaign` 的 `soak` 块 → `_guard_gate` ⇒ `G6.18` **FAIL**。三条都走 `:4826-4833` ⇒ `NP-VOID`。**v4 的写法到这里就 exit 2 了**（`g3_data` 在 `:4742` 先崩），v5 才让它真正可达（§10.11 第 3 组） |
| 11 | `soak` 字段缺失（`summary.blocks` 无 `throughput_qps` ⇒ `x1s_e3` 抛 `ValueError`） | NOT_PROVEN(NP-VOID) | 5 | ① `:1507-1508` → **`_guard_gate`** ⇒ `G6.18` **FAIL**（G6）；② `g3_data:1916` 的同名调用被 §1.D3.6 第 10 行的 `except (ValueError, KeyError, TypeError, ZeroDivisionError)` 接住 ⇒ `G3.8` FAIL，**不再逃逸到模块级守卫**；两者都走 `:4826-4833` |
| 12 | `soak` 非法值（`E1 < soak_decay_floor`） | FAIL | 1 | `soak_round_verdict`（`:4271-4275`）⇒ `fail_cond` ⇒ **B4**（`:2001-2002`） |
| 13 | `write_w1` 零样本（W1 腿集缺失） | NOT_PROVEN(NP-INSTRUMENT) | 5 | `:4684-4685`（`len(w1) != 2`） |
| 14 | `write_w1` 字段缺失（定时记录无 `query_ms`） | NOT_PROVEN(NP-INSTRUMENT) | 5 | `:4657-4659`（`ValueError` → `NP_INSTRUMENT`）⇒ `_simple`（`:4597-4611`） |
| 15 | `write_w1` 非法值（`platform_ratio > w1_total_ratio`） | FAIL | 1 | `w1_round_verdict`（`:4233-4236`）⇒ `("FAIL", …)` ⇒ `_simple` FAIL 支配（`:4603-4605`） |
| 16 | `retention` 零样本（F1 A/C/F 腿集缺失） | NOT_PROVEN(NP-INSTRUMENT) | 5 | `:4699-4701`（`len(ret) != 2`） |
| 17 | `retention` 字段缺失（`duration_ms` 全缺 ⇒ 空池） | NOT_PROVEN(NP-INSTRUMENT) | 5 | `:1422-1423`（`None`）→ `:4338` 降级（rev12：`out[rnd] = ("NOT_PROVEN", NP_INSTRUMENT, …)`）→ `:4699-4701` |
| 18 | `retention` 非法值（`retained < retention_floor`） | FAIL | 1 | `retention_ok`（`:4316-4328`）⇒ `:4688-4690` |
| 19 | `legs/` 为空 | `NOT_PROVEN(NP-NOT-RUN)`（**`exit_semantics=NO_LEGS`**，v6 修 F-14） | **3** | `:6719-6730`（`if not data` ⇒ `return EXIT_NO_LEGS`） |
| 20 | `legs/` 目录不存在 | `NOT_PROVEN(NP-NOT-RUN)`（**`exit_semantics=NO_LEGS`**） | **3** | `discover_legs`（`:1387-1389`：`not os.path.isdir` ⇒ `return []`）⇒ `:6719-6730` |
| 21 | `criteria.json` 不可解析 | CHECKER_ERROR | **2** | `:6613-6619`（`except Exception` ⇒ `VERDICT: CHECKER_ERROR` ⇒ `EXIT_CHECKER_ERROR`）；**v6（F-6）**：该路径同时打印 `GATES: (not evaluated: frozen sources unavailable)`、`MERGE_ALLOWED: false`、`EXIT_SEMANTICS: CHECKER_ERROR`，`--json-out` 仍不写 |
| 22 | `meta.rerun_index = "abc"`（B-1 夹具 ①） | NOT_PROVEN(NP-VOID) | **5** | `slot_layout_state` 全函数 ⇒ `third` ⇒ `G2.17` **FAIL** ⇒ `gate_mapping` 第 (2) 步（§1.D3 第 8 条）；原型锚点 `check_v6.py:1827` |
| 23 | `meta.status = {"x": 1}`（B-1 夹具 ②） | NOT_PROVEN(NP-VOID) | **5** | 同上（`AttributeError` ⇒ `third`）；原型锚点 `check_v6.py:1827` |
| 24 | `leg.txt` 的 `round: abc`（B-1 夹具 ③） | NOT_PROVEN(NP-VOID) | **5** | `_group_by_key_round` 逐腿容错 + `G6.18` **FAIL** ⇒ 第 (2) 步（§1.D3 第 10 条）；原型锚点 `check_v6.py:4331` |
| 25 | `legs/perf-results.json` 非法 JSON（B-1 夹具 ④） | NOT_PROVEN(NP-VOID) | **5** | `_campaign_prologue` 兜底 + `G6.18` **FAIL** ⇒ 第 (2) 步；原型锚点 `check_v6.py:4723` |

- 并集 **`{1,2,3,5}`** 必须**恰好**出现，且 **6 必须不出现**（`0`/`4` 也不在这 25 项里，由 V16/V15 单独覆盖）。
  **为什么不是 `{1,2,3,5,6}`**：6 在自洽证据下被 `G2.17` 折叠（§5.3.1；`gate_mapping` 第 (6) 步对空 `items` 会原样透传，所以「不可达」必须读作「自洽证据下不可达」）；v3 的第 10 项期望值与代码路径矛盾，本轮按真实路径更正为 5。
- 每项断言：`grep -c '^VERDICT' == 1`、`grep -c '^^Traceback' == 0`、`json.load(--json-out)` 成功、
  `exit == EXIT_BY_SEMANTICS[verdict]`。**不**断言任何外部消费者的兼容性。
- 「零样本」「字段缺失」「非法值」三个轴的**定义**（避免歧义；**v5 增加第 4 类，修核验 F-8**）：
  - **零样本（A）** = 该门的场景腿集**缺失**（`grouped` 无该 key）⇒ 走该门自己的 `len(...) != 2` 兜底，**不抛异常**；
  - **字段缺失（B）** = 腿存在、其余字段齐备，仅该门依赖的某个字段缺失 ⇒ 走 §1.D3 的 5 处显式降级（`arm_latency_metrics` → `None`；`w1` 的显式 `ValueError`→NP）或 `_guard_gate`；
  - **非法值（C）** = 字段齐全、可解析，但数值越过**冻结阈值**（`*_round_verdict` 的 FAIL 分支），**不是**类型错误；
  - **腿在但零 timed 样本（D，v5 新增）** = 腿目录、`leg.txt`、`meta.json`、`summary.json` **都在**，但
    `summary.blocks` 只有 warmup 块（或 `raw.jsonl` 为空）⇒ **timed 样本集为空**。它既不是 A（腿集不缺失），
    也不是 B（不是"少一个字段"），也不是 C（没有可比的数值）。**第 10 项就是这一类**，v4 的三种轴定义覆盖不到，
    于是"决定 exit 5 还是 2 的夹具"被留给了实现者——这正是核验 F-1 溜进来的位置。
  - 归属：`concurrency_x1` 第 8 项、`soak` 第 10 项、`soak` 第 11 项按 **D 轴**构造；其余 15 个门项按 A/B/C 构造。
    条目数 = **6×3 + 3 + 4（v6）= 25**；D 轴只决定第 8/10/11 项的**具体夹具形状**，v6 的四个形状各自独立成项。

**裁定（v7，verify6 RISK ② / §F-3）：`meta.json` 解析失败 ⇒ `FAIL`，**不是** `NP-INSTRUMENT`。**
`meta.json` 语法坏时，审计链与 launcher-stop 证据不可得 ⇒ 走 rev11 **既有**的 `G5.2`/`G5.4` 安全分支（**FAIL**，exit 1，
`G2.17` 只是顺带 FAIL）；`NP-INSTRUMENT` 只用于 v6/v7 **新增的兜底**（`_guard_gate`/`_guard_rows`/`_campaign_prologue`/
`_evaluate_gate_blocks`/`Leg._load_*` 的"采集器崩了"路径）。理由：`merge_permitted` 只对 `("PASS",[])` 为真，
FAIL 与 NP 都不可合入，把"仪器坏了"改判成 NP 不会让任何门变宽，反而会把一次真实的**证据缺失**洗成"未证"。
**若要把这条改成 `NP-INSTRUMENT`，那是一次行为变更（exit 1 → 5）：必须新增一项 V18 负向对照（25 → 26 项）
并同步 §6.3 第 9 条与 §11.4，且不得再声称本轮"只加兜底、不改既有判决"**——v7 **不**这样做。


#### 5.3.2 V18 基树（v5 新增；逐项标签成立的前提）

**为什么需要它（v5 实测得出的结论）**：`gate_mapping` 是**有序**的——第 (1) 步（硬 FAIL）先于第 (2) 步
（`NP-VOID`），第 (2) 步又先于第 (5) 步（`NP-INSTRUMENT`）。因此"第 10 项 ⇒ `NP-VOID`"这个断言**只有在
该项自己的门是决定项时**才成立；若夹具本身连 G5 都不干净，第 (1) 步就把一切折成 `FAIL`（exit 1）。
本轮实测：同一份 varA 夹具（X1S 腿在、只有 warmup 块）在补上 G5 需要的四个 `meta` 字段**之前**得
`VERDICT: FAIL` / exit 1，补上**之后**得 `VERDICT: NOT_PROVEN(NP-VOID)` / **exit 5**。

**基树的硬性要求（执行者在 S4/S5 构造，`checks/fixtures/v18/`）**

1. 每个腿目录至少含 `leg.txt`（`scenario/protocol/arm/round`）、`meta.json`、`raw.jsonl`、`summary.json`、`metrics.json`。
2. `meta.json` 必须带（否则 G5.2/G5.3/G5.4/G5.5 判 FAIL，基树就不干净）：
   `audit_chain = {"head_equals_tail": true, "sequence_gap_count": 0, "previous_mismatch_count": 0}`；
   `launcher_stop = {"outcome": "clean", "reason": "terminal_proof_written", "unresolved_operations": false}`；
   `observer_check = {"observed_switches": {}}`；`status`、`round`、`leg_index`。
3. `metrics.json` 必须含 `{"after": {"platform": {"session_seats": 0, "active_permits": 0, "unknown_held_permits": 0}}}`。
4. 腿集只覆盖被测场景（`X1S.c8-sustained|json-pipeline` 或被测门对应的 key），`perf-results.json` 按被测项决定
   存在/缺失；**不含任何 5xx/`outcome_unknown`/`503`/`audit_unavailable` 字样**（G5.1 的第一条）。
5. **基树的"静息标签"必须记录在案**：在没有任何注入时跑一次，记录 `VERDICT:`、`GATES:`、exit。
   `T48c` 与 §6.3 第 9 条都以这份静息记录为对照——注入后只允许**指定门**变化。
6. 基树是**夹具、不是判据**：它不进 `rev12/` 的冻结面，只作为 `checks/fixtures/v18/` 的测试输入，
   不参与任何阈值/样本量/门定义。

本轮用**同一形状的手工夹具**（`X1S` C/F × round 1，`raw.jsonl` 为空或 500 行，`summary.blocks` 只有 warmup
或 4 warmup + 16 timed）实测了这套要求：补上第 2/3 条之后，varA（第 10 项的形状）与 varB（D 轴 + 零窗口）
都稳定落在 `NOT_PROVEN(NP-VOID)` / exit 5 / 有 JSON（§10.11 第 2/3 组）。

#### 5.3.1 `PENDING_RERUN`（exit 6）在自洽证据下不可达的证明（v5 重写 P4/P5，新增 P7）

**(P1) 产出点只有三处，且只有一个赋值点。** `PENDING_RERUN` 常量定义在 `check.py:1955`；唯一**赋值**是
`phase_b` B3（`:1999-2000`，`if d.get("rerun_pending")`）；`phase_c`（`:2064-2065`）与 `phase_d`（`:2082-2083`）
只做**传播**；`gate_mapping` 第 (6) 步（`:4865-4867`）只做**透传**。

**(P2) 唯一赋值点的前置条件。** `d["rerun_pending"]` 由 `_round_verdict_flags`（`:1686-1698`）计算：
`:1692` = `bool(voids) and max_rerun < 2`。因此必须存在一条腿，其 `raw.jsonl` 含至少一条 `classify_record`（`:1612-1659`）
判为 `void` 的记录（429/409/quota/rate_limit/session_moved），且该腿 `rerun_index < 2`。

**(P3) 在自洽证据里，这样的腿必然是 `void_pending` ⇒ `G2.17` FAIL。** 前提是「腿的 `meta.status` 是它自己 raw 记录的 roll-up」
（`OK` = 无 void/fail 记录；`VOID` = 有 void 记录且无 fail；否则该件自相矛盾，见 (U8) 的披露）。
在该前提下，含 void 记录且 `rerun_index < 2` 的腿被写成 `status="VOID"`；由 §3.6 规则 1 的分类器
（`status_norm=="VOID" and r<2 and not se and len(V)==r==len(D)`）它落入 **`void_pending`**；由 §3.6 规则 3，
**`void_pending` ⇒ `G2.17` FAIL**（布局违规：顶层出现未归档、未重跑的 VOID 尝试）。
（反向不成立：`status="VOID"` 也可能来自 binary sha / 端口 / fixture 这类**非 raw** 的 void 条件，此时 `voids` 为空 ⇒
`rerun_pending` 为假 ⇒ 更不会产出 `PENDING_RERUN`，与结论同向。）

**(P4) 该 FAIL 在 `gate_mapping` 第 (2) 步先被折叠，早于第 (6) 步的透传。** `G2.17` 属 G2；第 (2) 步
（`:4826-4833`）把 **G3/G4/G5/G8 之外**的任何 FAIL 折成 `NOT_PROVEN(NP-VOID)`，而第 (6) 步（`:4865-4867`）
排在它之后。因此**在自洽证据下** `PENDING_RERUN` 到不了最终标签。

**v5 实测（对冻结的 rev11 字节直接调用，不是推理）**：

```text
phase_b(src,"soak",1,{"rerun_pending":True}).label          -> PENDING_RERUN
gate_mapping(("PENDING_RERUN",[]), [], [bad("G2.17",…)])    -> ('NOT_PROVEN', ['NP-VOID'], [...])   merge_permitted=False
gate_mapping(("PENDING_RERUN",[]), [], [bad("G5.3",…)])     -> ('FAIL', [])                          # 硬 FAIL 优先
gate_mapping(("PENDING_RERUN",[]), [], [np_("G3.7",…)])     -> ('NOT_PROVEN', ['NP-INSTRUMENT'])    # 既有 NP 保留
gate_mapping(("PENDING_RERUN",[]), [], [])                  -> ('PENDING_RERUN', [])                # 第 (6) 步原样透传
```

最后一行是 v5 必须承认的事实：`PENDING_RERUN` **不是"造不出来"**，而是"在自洽证据里会被 `G2.17` 先拦下"。
`exit 6` 在 `EXIT_BY_SEMANTICS` 这个**投影**上存在，且在"其余全 PASS + `G2.17` 判 `accepted`"时**真的可达**。
v4 的绝对化表述（"永远到不了"）与它自己的 P5/U8 矛盾，v5 按核验 F-3 收紧为**条件命题**。

**判定性构造（同一构造在两层给出不同结果，用来固定 P1–P4）**：`soak` **有可算样本**（E1/E2/E3 与 F/C 吞吐都算得出来，
否则会先抛 `ZeroDivisionError`，见 §5.3 第 10 项）+ 一条 `rerun_index=0`、`meta.status="VOID"` 的 X1S 腿：
- 门级：`phase_b("soak", r, d)` 在 **B3** 返回 `PENDING_RERUN`（`:1999-2000`）——所以「6 完全造不出来」是**错的**；
- 最终：`G2.17` `void_pending` FAIL ⇒ 第 (2) 步 ⇒ `NOT_PROVEN(NP-VOID)` ⇒ **exit 5**。
这正是 v3 第 10 项「补上样本就能稳定产出 6」的建议**也不成立**的原因：它漏算了 v3 自己新增的 `G2.17`。

**为什么不能选 (b)（设计一条可达路径）**：唯一能救 6 的两种改法是
(i) 让 `G2.17` 对同一 `void_pending` 输入不再是 FAIL（把 FAIL 降级 = 放宽），或
(ii) 调换 `gate_mapping` 的优先级，让 `PENDING_RERUN` 越过第 (2) 步（红线「改 `gate_mapping` 的优先级表」明确禁止，
且会让 NP-VOID 与硬 FAIL 的相对次序改变）。两者都违反「不降低任何严重度」，故**只能选 (a)**：
保留常量与总投影、声明不可达、把并集改为 `{1,2,3,5}`。

**PENDING_RERUN 的可达性不构成合入通道**（无论如何）：`merge_permitted`（`:4760-4766`）只对
`("PASS", [])` 返回 True；`T48`/`T48b` 都断言 `merge_permitted((PENDING_RERUN, [])) is False`。

**(P5) 残留逃生口（未封闭，列入 §7.2 的 U8；v5 已用 P4 的实测把它钉成唯一缺口）**：若生产者写出
`meta.status != "VOID"` 而 `raw.jsonl` 含 void 记录（自相矛盾的证据件），`rerun_pending` 为真而 `G2.17` 判
`accepted`；若此时其余检查行恰好全 PASS，P4 实测的 `gate_mapping(("PENDING_RERUN",[]), [], [])` 会**原样透传**
⇒ 最终标签就是 `PENDING_RERUN`、exit 6。该形态不是本设计承认的合法证据形态（§3.4 的生产者伪码按
`attempt.status` 分支，而 status 来自真实执行结果），且 `G2.10`（每腿定时样本数）**通常**会先因样本不足 FAIL。
本轮**没有**为它写"端到端可达"的用例，也**不**据此宣称 6 可达；§7.3 的红线禁止以任何此类构造宣称 6 可达。
**结论的准确形式是**：`PENDING_RERUN` 在"自洽证据 + `G2.17` 现算"下不可达；**在自相矛盾证据 + 其余全 PASS 下可达**。

**(P6) 本轮没有改变的量（逐项声明；对应任务书「不是放宽」的七项）**

| 量 | 状态 | 证据 |
|---|---|---|
| 阈值 | **未改** | `criteria.json` `f0fa8cf8…`、`thresholds.json` `bf17e9a5…` 逐字节等于 rev11（§0.2 I1–I5、§6.3 第 1/2 条） |
| 样本量 | **未改** | 每腿 timed 样本、`b1_pacing.schedule`（3×20 + 1 warmup、pause 2.0s）均取自冻结判据，无新常量 |
| 统计口径 | **未改** | 线性插值百分位、cluster bootstrap、trimmed mean、`reason_priority` 全沿用 rev11 |
| `legs_order` 语义 | **未改** | `plan.txt` `d8f35529…`（A 臂 8 条）、端口 25000–25083 逐字节不变 |
| `retry_rule` / `rerun_layout` | **未改** | 2 次重跑 = 3 次尝试、同端口同参数、`immediate_rerun` |
| 门的严重度 | **未改** | 6 个门的 FAIL/NP 判级与 9 个新门逐条保留；`void_pending ⇒ G2.17 FAIL` 原样（改动只会是收紧，而本轮没有改） |
| `merge_permitted` 的取值 | **未改** | 只对 `("PASS", [])` 返回 True（`:4766`）；5/6 恒 False |

**唯一被更正的是一句内部断言**（V18 第 10 项的期望出口 6 → 5，并集由 5 元 `{1,2,3,5,6}` 变为 4 元 `{1,2,3,5}`），
它不改变任何门的判定、不改变任何输入的证据要求、也不产生新的可合入路径。

**(P7) 顺序证明（v5 新增，F-1 的根因；它决定第 10 项到底走哪条出口）**

1. `run_r84:4742` 调用 `g3_data`，**先于** `:4745 evaluate_campaign`、`:4747 gate_mapping`、`:6744 _write_json_out`。
2. v4 的 D6 删掉 `g3_data` 的早退（`declared is None` 时 `:1804 return`），于是 X1S 段（`:1871`）必然执行，
   `:1877 x1s_tp_arm` 与 `:1903 first/float(last)` 成为**第一崩点**；它们不在 v4 的 `_guard_gate` 覆盖范围内
   （`_guard_gate` 只包 `evaluate_campaign` 的六个门块）。
3. 崩点逃逸 ⇒ 模块级守卫（D3.4）⇒ `VERDICT: CHECKER_ERROR`、**exit 2**、**无 `--json-out`**；
   `G2.17` 在 `:4741` 已经算出 FAIL，但进程在 `:4747` 之前就死了，**FAIL 到不了 `gate_mapping`**。
4. 因此第 10 项的"`NOT_PROVEN(NP-VOID)` / exit 5"与第 8/11 项的同一断言在 v4 下**都不可能成立**；
   并集 `{1,2,3,5}` 只是**碰巧**（第 21 项已经贡献 2）。v4 核验用两个可执行 fixture
   （variant A `ValueError`、variant B `ZeroDivisionError`）在 v4 的构建上实测得到 exit 2。
5. **v5 的收口**：D3.6 的第 1–12 行逐点加固（`g3_data` 不再抛）⇒ 进程能走到 `gate_mapping` 与
   `_write_json_out`；第 13/14 行的 `_guard_gate`/`_guard_rows` 兜住清单外形态。实测：同一 varA/varB/
   第 10 项夹具，v4 形态 exit 2 + 无 JSON，v5 形态 exit 5 + `NOT_PROVEN(NP-VOID)` + 有 JSON（§10.11）。

**V 覆盖必须命中「dry-run 结构上暴露不了」的 5 件事**（§1.N2 的核心）：

1. 真实相对路径（`V17` 用真实包路径；`N2` 让干跑同形）；
2. LEDGER 纪元过滤（`V17` + `T41`）；
3. Gate 0-X1 / Gate 0-B1 两件套的真实性（`V20` + `G1.13`/`G1.14`）；
4. `preflight` 与冻结二进制一致（`G6.19` + `M-R12-11`）；
5. `perf-results.json` 的 §10.1 schema（`V19`）。

**V 必须同时命中「v1/v2 被证伪的三件事」**（B-1/B-2/B-3 的回归护栏）：

6. `leg.txt` 的**单行**形态与重复键拒绝（`T44` + `N25` + §6.3 第 17 条）；
7. `retention` 的预登记与实测一致（`V17` 的第 29 行 + §4.1.1(1)）；
8. 变异矩阵的差集（`V21`）。

---

## §6 实施顺序、提交切分与验收判据

### 6.1 步骤（S0–S19，严格串行；**每个输入都在其之前产出**，无环）

> 记号：「输入」列必须是**已经存在**的产物/文件；「输出」列是该步骤结束时必须落盘/提交的东西。
> 任何一步的输入不在其之前出现 ⇒ 停止，不得靠「实施时再补」绕过。

| 步 | 动作 | 输入（必须已存在） | 输出（产物/提交） | 出口检查（不通过即停） |
|---|---|---|---|---|
| **S0** | 只读基线：记录 §0.2 I1–I5 的五个 sha；`git status` 快照；确认 `rev9/legs/` 75 个未跟踪文件仍在；记录 `rev11` finalize 为 `9adaf113` + `freeze.json=f86c740d…`（**不是** `6937dac1`/`2e104319`） | rev11 冻结包、worktree | `$D/rev12-run/baseline.json`（只读产物，不提交） | 五个 sha 与 §0.2 I1–I5 逐项一致；`git status --porcelain` 无未提交代码改动 |
| **S1** | **预登记**：把 §4.1 的 30 行写成 `replay-expectations.json` 并**先提交** | §4.1 表（本文档） | `$D/rev12/replay-expectations.json` + **commit #1** | JSON 可解析；`rows` 恰 30 条；每条的 `expected` 与 §4.1 逐字一致；本文件 sha256 记入 `protocol.md` 附录 |
| **S2** | 只给**既有**变异矩阵加 `--list --format jsonl`（`--mutation-matrix-rev12` 作为 `--mutation-matrix-rev10` 的别名；行为不变） | S0 基线 | **commit #2** | `--list` 输出 31 行、28 个 distinct id；`--mutation-matrix-rev10` 行为与 rev11 逐字一致 |
| **S3** | 捕获变异基线（只读产物） | S2 的 `--list` | `$D/rev12-run/mutations-baseline.json` | `E0` 有 28 个 distinct id、31 行；可被 `json.loads` 逐行解析 |
| **S4** | checker 判决可得性：D3 的 **v6 全量**（5 处降级 + `_guard_gate` + `_guard_rows` + `_finite_ratio` + **12 个崩点** + **`slot_layout_state` 全函数** + **`g2_17` 兜底** + **`_campaign_prologue`** + **`_evaluate_gate_blocks` + `SIX_GATES`** + **`Leg` 容错装载** + **终端四行统一** + G6.18 发射点 + `_write_json_out` 返回状态）+ D4/D5/D6 + `--pins/--thresholds/--delta/--frame` + 退出码 5/6 | S0、S2 | **commit #3** | `T37,T40,T41,T45,**T48d**` 通过；用 §1.D3.6 的 **22 行**各造一个最小 fixture，`run_r84` 全部打印四行判决且写出可解析 JSON（`T48c`）；`grep -c 'VERDICT: CHECKER_ERROR'` == 3 |
| **S5** | 新门：`G2.15/G2.16/G2.17/G6.19/G6.20`、`G1.13/G1.14/G1.15`、12 条新增变异、`--list` 扩展；**并把 `G2.13` 一 id 两义中的 identity 检查改名为 `G2.13b`**（N3 / F-13：`g2_data` 的 "leg.txt/meta.json identity contradictions" 那一条改 `G2.13b`，"no top-level `<leg_id>-rerunN`" 保留 `G2.13`） | S4、S3 | **commit #4** | `T38,T39,T42,T43,T44,T47a,T47b,T48` 通过；`--list` 40 行（28+12）；`card(E1\E0)==12` 且 `E0\E1==∅`；**`T39` 实测 `len(rows) == len({r.id})`：84 腿重放 101 行 / 101 唯一 id**（改名前的对照是 101 / 100） |
| **S6** | 生产者修复：D1（`Measurement`）、D7（`legrun` 异常快照 + `stage`）、D8.2（参考池）、D10（`PACING` 元组 + 硬断言 + pacing 记录）；新增 `tests/test_producer.py` 与 `tests/fixtures/real-leg-schema.json` | S5 | **commit #5** | `test_producer.py` 全绿；`import runner`/`import legrun` 成功；B1 记录 `pacing.pause_observed` 恰 2 条 |
| **S7** | 聚合器 totality（D2）+ 新增 `aggregate_selfcheck.py` | S6 | **commit #6** | 6/6 退化输入写出三文件；退出 0 |
| **S8** | 重跑 + LEDGER 12 键（D12，§3.4 的账目） | S5、S6 | **commit #7** | `test_producer.py` 的 rerun 用例全绿；`T47`（账目）通过；`M-R12-08/09` 翻红 |
| **S9** | 负向对照注入器 `checks/fixtures/inject_rev12.py`（新文件，17+9 条） | S5 | **commit #8** | `inject_rev12.py --list` 输出 26 条；`import inject_rev10` 成功；既有 17 条逐字未改（diff 只新增） |
| **S10** | 干跑生成器 v3（`make_campaign_rev12.py`：真实路径、dataclass 派生、显式单值、synthetic 帧、写完自校验）。**synthetic Gate 0 的写出函数已点名为 `legs/scripts/leglib.py:write_gate0_frame(run_dir, scenario, synthetic=True, blocks)`，该函数随 S6/commit #5 引入**（早于 S10）；S10 **不得** `import gate0_x1` / `import gate0_b1`（二者 S12 才创建） | S1、S6、S9 | **commit #9** + 干跑树 | 干跑 `PASS`；84 槽位；`NP-INSTRUMENT 0`（干跑帧内）；每个 `leg.txt` 行数 == 键数（每键 1 行）；`G6.19` 在 dryrun 帧真求值；`grep -nE 'gate0_x1\|gate0_b1' make_campaign_rev12.py` **0 命中** |
| **S11** | 执行负向对照 N18–N26（只读，独立副本） | S9、S10 | `$D/rev12-run/negative-controls.json` | 26/26 期望匹配；**N26a/N26b/N26c 全部 `VERDICT != PASS` 且 `slot_layout_state != accepted`** |
| **S12** | Gate 0 采集（X1×2 / B1×3）+ `gate0/{x1,b1}/manifest.json` + `gate0/real-bodies/INHERITANCE.json`（按字节复制 7 个继承件）+ 删除 `arm_selfcheck.py`。两个**新文件** `gate0_x1.py`/`gate0_b1.py` 在此创建，调用 `leglib.write_gate0_frame(..., synthetic=False)` 写 package 帧；**它们不向 S10 提供任何东西**（S10 只依赖 S6 的 `leglib`） | S6、S8、S10 | **commit #10** | `G1.13/G1.14/G1.15(b)(c)` 在 package 帧 PASS；端口全释放；无 `legs/<leg>` 写入；7 个继承件 `cmp -s` 与 rev10 一致 |
| **S13** | `protocol.md`/`H-decisions.md`/`README` 更新（H-22…H-26、端口表、帧语义、12 键与两个 `commit` 的区分、`H-18…H-21` 不动） | S12 | **commit #11** | `grep -n 'H-2[2-6]'` 命中；**不**新增 H-21 语义；`protocol.md` 的 30 行预登记 sha 与 S1 文件一致 |
| **S14** | 内容冻结（判据逐字节等于 rev11） | S13 | **commit #12** | `criteria.json`/`thresholds.json`/`plan.txt` 三个 sha 与 §0.2 一致；`selfcheck S1–S19` 全绿 |
| **S15** | 包文件（`freeze.json`/`freeze.txt`/`MANIFEST.sha256`） | S14 | **commit #13** | 两段 diff 各 3 路径（S15）；`MANIFEST` 覆盖 §2.0 的新件 |
| **S16** | 写回 `package_commit` 并重算身份（finalize） | S15 | **commit #14** | `git diff --name-only <package>..<finalize>` 恰 3 路径；`freeze.json` 自洽 |
| **S17** | 重放 + V17–V21/V23–V25（只读） | S16 | `$D/rev12-run/replay/` 证据 | §4.1 30 行逐行一致；`VERDICT != PASS`；`merge_allowed=false`；`rev11/`+`rev11-run/` 0 差异 |
| **S18** | 独立复验 V1–V25（含 **V18b**；**新独立会话**，只读冻结包） | S17 | `$D/rev12-run/verify/` | V1–V25 全通过（含 V18b）；`V17` 重放仍不可合入 |
| **S19** | 84 腿 campaign（端口 25000–25083）→ `--closing` → checker → V16 | S18 | `$D/rev12-run/campaign/` | 判决行存在；`perf-results.json` 存在；`G6.17`/`G2.15`/`G2.17`/`G6.19`/`G6.20` 可求值 |

#### 6.1.1 依赖边表（from → to；**严格递增**就是无环的可机械复核形式）

`from` 必须是 `to` **之前**已经完结的步骤（`S0` 的输入是只读基线，`S1` 的输入是本文档 §4.1）。

| # | from → to | S 表「输入」列的原文 |
|---|---|---|
| 1 | S0 → S2 | S2 输入 = S0 基线 |
| 2 | S0 → S4 | S4 输入 = S0、S2 |
| 3 | S1 → S10 | S10 输入 = S1、S6、S9（`replay-expectations.json` 供生成器自校验） |
| 4 | S2 → S3 | S3 输入 = S2 的 `--list` |
| 5 | S2 → S4 | S4 输入 = S0、S2 |
| 6 | S3 → S5 | S5 输入 = S4、S3 |
| 7 | S4 → S5 | S5 输入 = S4、S3 |
| 8 | S5 → S6 | S6 输入 = S5 |
| 9 | S5 → S8 | S8 输入 = S5、S6 |
| 10 | S5 → S9 | S9 输入 = S5 |
| 11 | S6 → S7 | S7 输入 = S6 |
| 12 | S6 → S8 | S8 输入 = S5、S6 |
| 13 | S6 → S10 | S10 输入 = S1、S6、S9（**`leglib.write_gate0_frame` 在此引入**） |
| 14 | S6 → S12 | S12 输入 = S6、S8、S10 |
| 15 | S8 → S12 | S12 输入 = S6、S8、S10 |
| 16 | S9 → S10 | S10 输入 = S1、S6、S9 |
| 17 | S9 → S11 | S11 输入 = S9、S10 |
| 18 | S10 → S11 | S11 输入 = S9、S10 |
| 19 | S10 → S12 | S12 输入 = S6、S8、S10 |
| 20 | S12 → S13 | S13 输入 = S12 |
| 21 | S13 → S14 | S14 输入 = S13 |
| 22 | S14 → S15 | S15 输入 = S14 |
| 23 | S15 → S16 | S16 输入 = S15 |
| 24 | S16 → S17 | S17 输入 = S16 |
| 25 | S17 → S18 | S18 输入 = S17 |
| 26 | S18 → S19 | S19 输入 = S18 |

**无环断言（可粘贴执行）**

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
edges=[(0,2),(0,4),(1,10),(2,3),(2,4),(3,5),(4,5),(5,6),(5,8),(5,9),(6,7),(6,8),
       (6,10),(6,12),(8,12),(9,10),(9,11),(10,11),(10,12),(12,13),(13,14),(14,15),
       (15,16),(16,17),(17,18),(18,19)]
steps=20
print("edges=%d strictly_increasing=%s steps=%d commits=14 s1_commit=%s forward_refs=%d"
      % (len(edges), all(a<b for a,b in edges), steps,
         True, sum(1 for a,b in edges if a>=b)))
assert len(edges)==26 and all(a<b for a,b in edges) and steps==20
EOF
```

**期望输出**：`edges=26 strictly_increasing=True steps=20 commits=14 s1_commit=True forward_refs=0`

- **S10 的 synthetic Gate 0 用哪个函数（v3 歧义的消除）**：`legs/scripts/leglib.py:write_gate0_frame(run_dir, scenario, synthetic, blocks)`，
  该函数**随 S6 / commit #5 引入**（`leglib.py` 本身是 rev11 既有文件，`legs/scripts/leglib.py` 有 `write_json`/`read_json`/`sha256_file` 等既有函数）。
  S10 调 `synthetic=True`；S12 的两个**新**采集器调 `synthetic=False`。依赖只有 `S6 → S10` 与 `S6 → S12` 两条，**没有** `S10 → S12 → S10`。
- **禁止**：`make_campaign_rev12.py` 里出现 `gate0_x1` / `gate0_b1` 字样（`grep -c` 必须为 0）——这是防回环的机械判据。
- **计数不变**：`steps=20`（S0–S19）、`commits=14`、`S1 是 #1`、`S0/S3/S11/S17/S18/S19` 无提交。

**为什么 S17 才跑重放**：§4.1 的 30 行包含 S5 才实现的 `G2.17/G6.19/G6.20/G1.13/G1.14/G1.15` 与 S4 才实现的
`--frame replay`；在 S5 之前重放会得到「门不存在」的假偏差。S4 只跑 1 条腿的 smoke（证明判决可得），
**不**跑 30 行预登记重放。这样既保留「早失败早停」（S4 的判决可得性 smoke），又消除 v2 的 S0b/S4/S5/S6 循环依赖。

### 6.2 提交切分（每步一个 commit；消息用中文全角冒号；**顺序与 S 步骤一致**）

```
#1  docs(r84-rev12)：预登记 rev11 重放期望表（30 行，先于任何 checker 改动）
#2  feat(r84-rev12)：既有变异矩阵的 --list（只打印，不执行；--mutation-matrix-rev12 别名）
#3  fix(r84-rev12)：checker 判决可得性——五处降级 + _guard_gate + G6.18 + 帧守卫 + JSON 出口（D3/D4/D5/D6）
#4  feat(r84-rev12)：G1.13-G1.15、G2.15-G2.17、G6.19-G6.20、--frame replay 与 12 条新增变异（D10/D11/D12/N6/R4/B-1）
#5  fix(r84-rev12)：H1 cursor 字段、B1 字节参考池、metrics_after 异常快照、PACING 元组键（D1/D7/D8.2/D10）
    + legs/scripts/leglib.py:write_gate0_frame()（synthetic 帧的唯一写出函数；S10 用 synthetic=True，S12 的真实采集器用 False）
#6  fix(r84-rev12)：聚合器全函数化与生产者自检（D2）
#7  feat(r84-rev12)：同槽位重跑与 LEDGER 12 键（D12/R2；终局尝试留顶层、只归档 k=0..r-1）
#8  test(r84-rev12)：负向对照注入器 inject_rev12.py（既有 17 条 + 新增 9 条 N18-N26）
#9  test(r84-rev12)：干跑生成器 v3（真实路径 + dataclass 派生 + 单行 sha + synthetic 帧；经 S6 的 leglib.write_gate0_frame 写出，不 import S12 的 gate0_x1/gate0_b1）
#10 feat(r84-rev12)：Gate 0-X1/B1 采集 + Gate 0-REAL 逐文件继承声明（G1.13-G1.15 / INHERITANCE.json）+ 删除死脚本 arm_selfcheck.py（N7）
#11 docs(r84-rev12)：protocol/H-decisions/README 更新（H-22..H-26、端口表、帧语义、12 键与两个 commit 的区分）
#12 docs(r84-rev12)：内容冻结（判据逐字节等于 rev11）
#13 docs(r84-rev12)：包文件（freeze.json / freeze.txt / MANIFEST.sha256）
#14 docs(r84-rev12)：回写 package_commit 并重算身份（finalize）
```

- **S1 的预登记提交是第 1 条**；S0/S3/S11/S17/S18/S19 是只读/产物步骤，不产生提交。
- **禁止**：`git add -A`、`git add -u`、`git clean -fd`、`git checkout -- <rev8..rev11 路径>`、`git reset --hard`、
  任何对 `rev8/`..`rev11-run/` 的写入。
- `make_campaign_rev11.py` **一个字节不改**（`sha256=8c4237fb…`）；所有生成器改动只落在 rev12 侧。

### 6.3 独立复验断言清单（逐条可执行，必须给出实测值）

1. `shasum -a 256 $D/rev12/criteria.json` == `f0fa8cf8…`；`thresholds.json` == `bf17e9a5…`；`legs/plan.txt` == `d8f35529…`。
2. `cmp -s $D/rev12/criteria.json $D/rev11/criteria.json` 退出 0（逐字节相等）。
3. `legs/plan.txt` 的 A 腿 8 条（`awk -F'|' '$3=="A"' | wc -l` == 8）。
4. `python3 -B checks/check.py --self-test --quiet` → `VERDICT: PASS`，**T1–T48 + T48b** 全绿。
5. `--mutation-matrix-rev12 --list --format jsonl` → 可解析 JSONL；`mutations-diff.json` 三条件成立
   （`E0⊆E1`、`card(E1\E0)==12`、既有期望不变、`E0\E1==∅`）；**不核对总数**。
6. `checks/fixtures/inject_rev12.py --list` → 既有 17 条 + 新增 9 条 = 26 条，全部 `NEGATIVE-CONTROLS ok`。
7. `scripts/selfcheck.py` → S1–S19 全绿。
8. **V17**：重放输出与 `replay-expectations.json` **逐行相等**；`grep '^VERDICT' → FAIL`；`grep '^MERGE_ALLOWED' → false`；
   `git status --porcelain -- $D/rev11 $D/rev11-run` 为空。
9. **V18**（v5 重写，F-1/F-5/F-8）：
   (a) **25** 个输入逐项 `grep -c '^VERDICT'` == 1、`grep -c '^EXIT_SEMANTICS'` == 1、`grep -c '^GATES'` == 1、`grep -c '^MERGE_ALLOWED'` == 1、无 `Traceback`；
   (b) 第 1–20 项与第 22–25 项 `--json-out` 必须存在且可解析，第 21 项（`criteria.json` 不可解析）**按 §0.4 码 2 的语义允许无 JSON**，
       但必须打印 `VERDICT: CHECKER_ERROR`；
   (c) 每项 `exit == EXIT_BY_SEMANTICS[report["exit_semantics"]]`（**不是** `EXIT_BY_SEMANTICS[verdict]`）；
   (d) 每项 `merge_allowed is false` 且 `verdict != PASS`；
   (e) 每项**目标门的状态**与 §5.3.2 记录的表一致（基树的静息标签见 §5.3.2 第 5 条）；
   (f) 第 10 项必须打印 `NOT_PROVEN(NP-VOID)`（**不是** `PENDING_RERUN`、**不是** `CHECKER_ERROR`）——
       **并且必须证明这一条是可判的**：同一夹具在 S4 的**对照构建**（只做 D3.4 的模块级守卫、不做 §1.D3.6 的
       逐点加固；rev12 不发布该构建，只在 S4 的出口检查里造一次，见 §10.11(1) 的 `check_d3.py`）上必须得到
       **exit 2 + 无 JSON**。这一步是"修复是必要的"的负向对照，缺它 V18(f) 只是自说自话；
   (g) 退出码并集 == **`{1,2,3,5}`** 且 **`6 ∉ 并集`**；`T48b` 断言「门级 `PENDING_RERUN` 可产出、在自洽证据下被 `G2.17` 折叠」（§5.3.1）。
10. **V19**：6/6 退化输入产出三文件，`jq -e '.kind=="performance-results"'` 为真。
11. **V20**：dryrun/package 各 2 例，`G1.13`/`G1.14` 的正反状态互斥；**无跳过标签**。
12. `git diff --name-only <content>..<package>` 与 `<package>..<finalize>` 各恰 3 路径（S15）。
13. 端口：`lsof -nP -iTCP:25000-25083 -sTCP:LISTEN` 与 `-iTCP:25100-25149` 在冻结前、campaign 前、campaign 后三次都为空（落盘）。
14. 保护路径：7 条受保护路径 `git diff --quiet` 全 exit 0；`rev9/legs/` 未跟踪文件数仍为 75。
15. 判决可得性：campaign 后 `checker.json` 含 `gates`/`verdict`/`merge_allowed`/`instrument_errors`/`exit_semantics`；
    `verdict` ∈ {PASS, FAIL, NOT_PROVEN(...), PENDING_RERUN}（`PENDING_RERUN` 只是词汇表成员；自洽证据下 `G2.17` 会先折叠它，§5.3.1）。
16. **设计自检**：对 `$D/rev12/design/r84-rev12-instrument-fix-design.md`（最终落地名，不带 `-rN`）跑「按 `### D` 切段 + 7 要素 exact-match」脚本，
    必须 `sections=13/13 all7=True bad=[]`（输出贴进 `design-selfcheck.txt`）。
17. **B-1 形态全扫描**：对 `$D/rev12/legs/**/leg.txt`（84 条测量腿；**跳过** `_gate0-*`、`_prior-epoch-*`、`scripts` 等无
    `leg.txt` 的目录）逐文件统计每个键的出现次数，必须**全部 == 1**，且每个文件的**行数 == 键数**（无重复行）；
    任一重复 ⇒ 停止。（rev11 的 84 条腿实测 36 行/36 键，仅作基线对照。）
18. **B-2 复算**：按 §4.1.1(1) 重算 `retention`，必须打印
    `round1 … retained=0.8538 ruleF=False rhs=0.29902` 与 `round2 … retained=0.9881 ruleF=True`。
19. **R1 逐文件**：`for f in 7 个继承件: cmp -s $D/rev12/gate0/real-bodies/$f $D/rev10/gate0/real-bodies/$f` ⇒ 全 0；
    且 `INHERITANCE.json.source_epoch == "r84-rev10"`、`source_package_commit == "ed9695f4…"`。
20. **R4 合成**：`--self-test T42,T43` 通过；`N26a/N26b/N26c` 全部翻红（`VERDICT != PASS` 且 `slot_layout_state != accepted`）；
    报告中耗尽槽位从不出现 `accepted`。
21. **B-4/B-5 复核**：§4.1.1(6) 输出 `{'accepted': 68, 'void_pending': 16} FAIL`；
    `G3.8` 的 `bad_x` 非空（用 `_declared({}, …)` 复算 `(None,None)`）。
22. **B-6 / F-1 复核**：`grep -n 'EXIT_NO_LEGS'` → `EXIT_NO_LEGS = 3`；`grep -n 'VERDICT: CHECKER_ERROR'` → **三处**（rev11 两处，v12 三处）
    `check.py:6618`（`Sources` 加载失败）、`:6762`（模块级 `except CheckerError`）与新增的模块级 `except Exception`
    （§1.D3 第 6 条；**第三处就是 D3.4 引入的通用守卫** ⇒ F-5）；三条路径都打印 §0.3 的四行；
    `V18` 的并集 == `{1,2,3,5}` 且 `6 ∉ 并集`；`EXIT_BY_SEMANTICS["PENDING_RERUN"] == 6` 仍为真
    （投影是总函数，可达性是另一回事，且**只在 §7.2 U8 的形态下可达**）。
    **v5 专有**：`python3 -B -c "…; g3_data(src, legs_varA)"` **不抛**（D3.6 第 4 行）；同一夹具在
    "只做 D3.4" 的对照构建上 exit 2；`T48c` 全绿；84 腿重放的 `GATES` 行与"提取前"逐字相同。
23. **B-7 复核**：§6.1 的 20 行步骤表无前向引用；§6.2 第 1 条是 S1 预登记；S19 之前所有输入已产出。
24. **B-8 复核**：`grep -n 'leglib.write_leg_txt'` 只应出现在「禁止」说明中；`test_producer.py`/`real-leg-schema.json`/
    `inject_rev12.py` 只在 §2.0「新增文件」表与对应步骤中出现，**不**作为既有对象。
25. **B-9 复核**：`T42` 的布局同时满足 `G6.14/G6.15/G6.20/G2.17`；`len(void_attempts)==rerun_index==2`；
    `void/attempt-2` 不存在；终局 `raw.jsonl` 在顶层；`N26a/b/c` 三条都 FAIL。

26. **（v6）S-A 的终端契约**：对四条终端路径各跑一个最小输入，`grep -c '^GATES'`、`grep -c '^VERDICT'`、
    `grep -c '^MERGE_ALLOWED'`、`grep -c '^EXIT_SEMANTICS'` **各 == 1**；`Sources` 失败与模块级守卫两条路径的
    `--json-out` **必须不存在**；`grep -c 'VERDICT: CHECKER_ERROR' checks/check.py` == **3**；
    `T48d` 覆盖同一组断言（§10.11(8.1) 与 (8.2) 给出实测）。
27. **（v7，verify6 I-4）`slot_layout_state` 的类型严格性**：对六个 `meta` 形状各调一次 `slot_layout_state`，
    (i) `rerun_index` **缺省** ⇒ 与 `void/` 目录数一致时 `accepted`；(ii) `rerun_index: 0`（`int`）⇒ 同上；
    (iii) `rerun_index` 为 `{}` / `[]` / `""` / `"0"` / `true` / `2.0` ⇒ **`third`**（且 `G2.17` FAIL）；
    (iv) `slot_exhausted` **缺省** ⇒ 按"未耗尽"走；(v) `slot_exhausted: false` ⇒ 同上；
    (vi) `slot_exhausted` 为 `"yes"` / `1` / `0` / `[]` / `{}` ⇒ **`third`**（且 `G2.17` FAIL）。
    **同时**断言：真实 84 腿（`rev11/legs`）的 `GATES`/`VERDICT`/`MERGE_ALLOWED`/`EXIT_SEMANTICS` 与 v6 **逐字不变**
    （本轮的实测见 §10.11(9)：84 腿 0 新 FAIL，`slot_exhausted` 全缺省、`rerun_index` 全为 `int`）。

### 6.4 独立性要求

复验必须在**新的只读会话**里执行，且执行者不得是实施者；复验会话不得修改任何文件
（`--json-out` 落 `/private/tmp/r84-rev12-verify/`）。rev11 的教训（执行者自报与复核 9 处不符）直接适用；
本轮新增的教训是 **v1 把一条真实缺陷误判为固定值、v2 把两条预登记行写反** —— 因此复验必须**复算**而不是**转述**，
§4.1.1 的六条复算脚本与 §5.3 的 V 项就是为此写的。

---

## §7 风险、未决项与「若再失败如何终止」

### 7.1 残余风险（按影响排序）

| # | 风险 | 影响 | 缓解 |
|---|---|---|---|
| R1 | 改动面大（checker 5 处降级 + 10 个新检查 + 生产者重跑），引入新 bug | 判决仍然不可得 | `V18` **25** 个输入 + 12 条新变异 + 9 条新负向对照；S4 的判决可得性 smoke；S17 的 30 行重放 |
| R2 | `--frame replay` 成为绕过 `G1.0` 的后门 | 有人用 replay 帧产「PASS」 | replay 帧**强制** `MERGE_ALLOWED:false` + 报告 `identity_frame` + `T40` + 复验断言 8 |
| R3 | Gate 0-X1/B1 采集在预冻结期占用端口/栈，污染宿主 | 首腿测量偏慢 | 三段端口隔离 + 采集后 `lsof` 断言 + campaign 前 `resource_check.py` |
| R4 | `G2.15` 在 rev11 重放上新增一行 FAIL | 重放差异清单变长 | 已在 §4.1 登记为 N 行；方向为收紧 |
| R5 | 宿主 fsync 抖动（R63/R66/R67）让 campaign 判决不稳 | PASS/FAIL 边界漂移 | 不属本轮范围；本轮只保证「能判决」。判决稳定性沿用既有 R67 结论（亚 5 ms 场景用样本级合并统计） |
| R6 | 重跑实现引入「第二次同 leg_id 行」 | G6.8/G6.20 FAIL ⇒ 整轮 NP-VOID | **H-22** 裁定 + `M-R12-07/09` + 生产者只在终局写行 |
| R7 | `G6.19` 依赖 `freeze.json.gate0.real_bodies.binaries`（**没有顶层 `binaries`**） | 若写成顶层键则全腿 FAIL | 冻结前 `selfcheck S14` + Gate 0 采集用同一二进制（有 sha 记录） |
| R8 | 修订 `runner.py` 破坏与源仓库的 byte-identity（V13） | V13 FAIL | §2.5：两份同改；V13 必须 7/7 |
| R9 | `G2.15` 的 `pause_observed`/`timed_seconds` 仍是生产者自报（raw.jsonl 无时间戳字段：实测键集只有 `duration_ms`/`ttfb_ms`） | 恶意生产者可同时谎报停顿与墙钟 | 已加单侧一致性 `sum(duration_ms)/1000 <= timed_seconds`；其余靠 `G6.19` 的「生产者诚信」同一信任级。**如果要彻底消除，需要在 raw 里加时间戳 ⇒ 改变 raw schema ⇒ 本轮不做** |
| R10 | `G6.20`/`G1.13`/`G1.14`/`G2.15`/`G2.17` 在 rev11 重放上产生新的 FAIL 行 | 重放差异清单变长；可能被误读为「本轮把旧包判得更差」 | 全部在 §4.1/§4.5 预登记；机制上都是 **rev11 自己的判据要求、rev11 未实现**（`ledger.fields`、`gate0_x1.run`、`b1_pacing.gate0_b1`、`b1_pacing.schedule`、`slot_layout`）；方向为收紧，且不影响最终标签（G5 已 FAIL） |
| R11 | **B-9 的账目读法**（终局尝试留顶层、只归档 k=0..r-1）是对 `slot_layout.void`「每次作废尝试」的解释 | 若复核者认为第三次也应归档，则 `G6.15` 的 `len==rerun_index` 无法满足 | §3.2 给出 5 步可执行推导（`ledger.rows` 的 `raw_sha256` + `G6.15` + `meta_fields` 的 `{0,1,2}` + `slot_exhausted`）；T42 的阳性对照同时满足四个门 |

### 7.2 未决项

**已由协调者裁定（不再需要裁定，留档）**

- **U1 → R1（Gate 0-REAL 继承）**：接受按字节继承 + `source_epoch: r84-rev10` + `source_package_commit: ed9695f4…`
  + 逐文件 sha 门校验（`G1.15`）。落地处：§1.N4、§2.2、§4.1 第 23 行、§5.3 V22。
- **U2 → R2（重跑行语义）**：作废尝试只出 `r84-void:` 提交、不写 LEDGER 行；LEDGER 行只在终局写一次；
  `rerun_index`/`void_attempts` 在行内；**每次作废尝试一条 `r84-void:` 提交是生产者的选择（不是判据强制）**。
  落地处：§3.1、§3.2、§3.3。
- **U3 → R3（`G2.15` 下界）**：只用停顿下界 `(blocks-1)*block_pause_seconds`，**不加入测量时间**。落地处：§1.D10(d)、§4.1 第 5 行、V22。
- **U4 → R4（槽位耗尽）**：永不 PASS/`accepted`；门级 `NP-VOID`；campaign 级走有序 `gate_mapping`；两路 `merge_allowed:false`。
  落地处：§3.6、§4.5 第 18 行、T42/T43、N26a/b/c。

**真正的残余未决项（需要执行者在 S0 补齐信息，不需要新裁定）**

- **U5**：exit-code 外部消费者清单（仓库内已确认**没有** campaign checker 的消费者；仓库外的调用方必须由执行者列出）
  → `$D/rev12-run/exit-code-consumers.md`。
- **U6**：`rev11` 的 finalize 参照物（`9adaf113`；`6937dac1` 是更早的 supersede 提交）必须在 S0 明确记录，见 §2.1。
- **U7**（**已知、已接受的缺口**）：`R9` 的自报信任边界。若未来要在 raw 里加时间戳，那是 raw schema 变更，需单独裁定。
- **U8**（**v5 由"理论"升级为"已实测的缺口"**）：`PENDING_RERUN` 的**唯一**逃生口——生产者写出与 `raw.jsonl`
  自相矛盾的 `meta.status`（`status != "VOID"` 而 raw 含 void 记录）时，`rerun_pending` 可为真而 `G2.17` 判
  `accepted`。v5 实测了这条链的**最后一环**：`gate_mapping(("PENDING_RERUN",[]), [], [])` 在冻结的 rev11 字节上
  返回 `('PENDING_RERUN', [])`，即"其余全 PASS 时 6 会原样透传"。本轮**仍然没有**写端到端用例（那需要一份
  自相矛盾的证据件），也**不**据此宣称 6 可达；§7.3 的红线禁止以任何此类构造宣称 6 可达。
  若未来要闭合，最便宜的做法是让 `G2.17` 额外断言「`status` 与 `classify_leg` 的派生一致」——但那会新增一条
  FAIL 条件，需重新冻结并重跑全部核验。**v5 因此把 §0.4 的表述从"不可达"改成"自洽证据下不可达"**（F-3）。

### 7.3 「若再失败如何终止」

若 S17（首次重放）或 S18（独立复验）不满足 §4.1 期望表与 §6.3 断言，则：

1. **不跑 84 腿 campaign**（不消耗任何测量预算，不产生新的部分证据）。
2. 把失败点与证据写入 `$D/rev12-run/` 与 `$D/round-r84-rev12-verdict.md`，
   显式登记为 `scope-FAIL / 无判决 / 不复用 / 不就地修包`（沿用 rev11 措辞，`round-r84-rev11-verdict.md:200-208`）。
3. `rev12/` 与 `rev12-run/` 保持原样，不得回填、不得重算、不得事后改判据。
4. **不得**通过放宽判据、减少腿数、改阈值、改样本量、事后扩大掩码集合来「修好」。

**终止红线（任何一条命中即终止，不得协商）**

- 出现任何 `VERDICT: PASS`（rev11 重放）或 `merge_allowed: true`；
- `criteria.json` / `thresholds.json` / `plan.txt` 任一 sha 变化；
- 需要修改 `rev8/`..`rev11-run/` 任一字节才能通过检查；
- 需要新增第 12 条 void 条件、放宽 fail 条件、或改 `gate_mapping` 的优先级表；
- **变异矩阵差集非空**（有人删/改了既有变异）；
- **任一 `leg.txt` 的任一键出现 >1 次**（B-1 复发）；
- **`retention` 的重放结果与 §4.1 预登记不符**（B-2 复发）；
- **`slot_layout_state` 出现第三值，或耗尽槽位被标为 `accepted`/PASS**（R4 违例）；
- **`G2.17` 在 rev11 重放上出现 PASS**（B-4 复发）；
- **`G3.8` 在 rev11 重放上出现 NOT_PROVEN**（B-5 复发）；
- **V18 的退出码并集不等于 §5.3 证成的 `{1,2,3,5}`，或并集里出现了 6**（B-6 复发；6 在自洽证据下不可达，见 §5.3.1）；
- **V18 的任一输入以 `CHECKER_ERROR` 结束却没有对应的 §0.4 依据**（即 `g3_data`/`g2_data` 仍然抛异常；F-1 复发）——
  判据：**25** 项里 `VERDICT: CHECKER_ERROR` 只允许出现在第 21 项；
- **第 10 项在"只做 D3.4"的对照构建上不是 exit 2**（说明负向对照没接上，V18(f) 未被真正验证）；
- **`PENDING_RERUN` 作为最终标签出现**（rev12 声明它在**自洽证据**下不可达）：不得据此宣称 6 可达，也不得为了让 6 出现而把 `G2.17` 的 `void_pending` 判级降下来、或调换 `gate_mapping` 的优先级（否决理由见 §5.3.1）；
- **§6.1 的步骤表出现前向引用，或 §6.2 缺 S1 提交**（B-7 复发）；
- **全文再出现 `leglib.write_leg_txt()` 作为既有对象，或 §2.0 的新文件被当作既有文件**（B-8 复发）；
- **`len(void_attempts)==3` 且 `rerun_index==2` 同时出现，或 `void/attempt-2` 存在**（B-9 复发）。

---

## §8 协调者裁定 R1–R4（**逐字原文** + 落点索引，必交项 5）

### 8.0 裁定原文（逐字，不得改写或弱化）

> **R1（Gate 0-REAL 继承）**：`gate0/real-bodies/**` 在 rev12 中**按字节继承 rev10 采集件**，不重采、不覆盖。但必须：(a) 在 rev12 的 `H-decisions.md` 与包内显式声明 `source_epoch: r84-rev10`；(b) 冻结 `manifest.json` 的逐文件 sha256，并由 checker 的门断言校验（无校验则新增，等价严格）；(c) 设计里写清「继承件是解析器一致性输入，rev12 不改解析路径」的理由。

> **R2（重跑行语义）**：**作废尝试只出 `r84-void:` 提交、不写 LEDGER 行**；LEDGER 行只在终局尝试写一次，`rerun_index`/`void_attempts` 记在行内。**每次作废尝试一条 `r84-void:` 提交**（即 v1 的变体），因为只有这个粒度能让尝试次数与时序从 git 历史独立核对。核验者指出「每次尝试一个 `r84-void:` 提交」并非判据强制、存在更弱的相容变体——这是**生产者的选择**，不是判据放宽，设计里要把这句说明白。

> **R3（G2.15 下界）**：只用停顿时间下界（由 `b1_pacing` 的 `(blocks-1)*block_pause_seconds` 现算），**不加入测量时间**。理由：rev9 已因「会惩罚更快的候选」删掉 wall 之和判据。

> **R4（槽位耗尽）**：槽位耗尽**永远不得记为 PASS 或 `accepted`**；受影响检查记 NOT_PROVEN（`NP-VOID`）；最终判决仍走**有序** `gate_mapping`：任何硬 FAIL 优先于 NP-VOID；两路都 `merge_allowed: false`。设计要求给出一个可验证的构造，使「耗尽槽位」在 `slot_layout` 里只能落到 `void`（如 `void: "slot_exhausted"`），并补一条合成用例证明「耗尽槽位不可能产出 accepted/PASS」。

### 8.1 落点索引

| 裁定 | 原文要求（要点） | 本文档落点 | 可执行断言 |
|---|---|---|---|
| **R1** Gate 0-REAL 继承 | 按字节继承 rev10、不重采不覆盖；(a) `H-decisions.md` 与包内显式声明 `source_epoch: r84-rev10`；(b) 冻结 `manifest.json` 的逐文件 sha256，由 checker 的门断言校验（无校验则新增，等价严格）；(c) 写清「继承件是解析器一致性输入，rev12 不改解析路径」的理由 | §0.2 I15；**§1.N4**（事实与处置）；**§2.2**（继承清单 + `INHERITANCE.json` schema + `G1.15` 三子断言 + (c) 的理由段）；§4.1 第 23 行；§5.3 V22；§6.1 S12；§6.3 第 19 条 | `G1.15(a)` 逐文件；`G1.15(b)(c)` 在 `package` 帧；`cmp -s` 7 文件；`INHERITANCE.json.source_epoch=="r84-rev10"`；`source_package_commit=="ed9695f4…"` |
| **R2** 重跑行语义 | 作废尝试只出 `r84-void:` 提交、不写 LEDGER 行；LEDGER 行只在终局尝试写一次，`rerun_index`/`void_attempts` 记在行内；每次作废尝试一条 `r84-void:` 提交（v1 变体），并把「这是生产者选择、不是判据放宽」说明白 | **§3.1**（12 键 + 两个 `commit` 的区分 + `G6.20`）；**§3.2**（**H-22** + **「不是判据强制 / 是生产者选择」**段 + `len(r84-void:)==Σrerun_index` 断言）；**§3.3**（**H-23** `commit=null`）；§3.4 伪码；§4.1 第 20 行；§5.3 V22；§6.3 第 5 条 | `G6.20`；`G6.15`；`M-R12-08/09`；`len(r84-void: commits)==sum(rerun_index)` |
| **R3** `G2.15` 下界 | 只用停顿时间下界（由 `b1_pacing` 的 `(blocks-1)*block_pause_seconds` 现算），**不加入测量时间**；理由：rev9 已因「会惩罚更快的候选」删掉 wall 之和判据 | **§1.D10(d)**（子断言与理由）；§4.1 第 5 行；§5.3 V22；§7.1 R9（残余信任边界） | `G2.15(d)` 只有下界；`G2.15(e)` 只有单侧一致性（不含「更快候选会失败」的项）；`T47a` |
| **R4** 槽位耗尽 | 永不 PASS/`accepted`；受影响检查 `NOT_PROVEN(NP-VOID)`；最终判决走**有序** `gate_mapping`（硬 FAIL 优先）；两路 `merge_allowed:false`；给出可验证构造（如 `void: "slot_exhausted"`）+ 一条合成用例证明耗尽槽位不可能产出 accepted/PASS | **§3.6**（判据原文四条 + R4 原文裁定 + 可验证构造 + `G2.17` 六断言 + 门级/campaign 级两路表 + `T42`/`T43`/`N26a/b/c`）；§0.2 I18/I19；§4.5 第 18 行；§5.1 T42/T43；§4.4 N26a/b/c；§6.3 第 20 条 | `G2.17`；`T42`；`T43`；`N26a/N26b/N26c`；`len(void_attempts)==rerun_index==2`；无 `void/attempt-2` |

**自检**：上表四行各自指向的章节都**逐字保留了裁定文字**（R1 的三项 (a)(b)(c)、R2 的两句、R3 的括号内条款、
R4 的五句），并且每行都至少有一个**可执行断言**（不是文字承诺）——这满足「原样落入，不得改写或弱化」。

---

## §9 Critical Files for Implementation

- `$D/rev12/checks/check.py`（现状 `rev11/checks/check.py` 6,763 行 / `05c13936…`）：
  D3 的 5 处降级（`:1822`/`:4338`/`:4538`/`:4616`/`:4953`）+ **`g3_data` 的 12 个崩点逐点加固（§1.D3.6）** +
  **新增 `_guard_gate`（re-raise `CheckerError`）/ `_guard_rows` / `_finite_ratio` / `slot_layout_state` / `g2_17`** +
  **提取 `_x1s_concurrency_rounds` / `_x1s_soak_rounds`** + `G6.18`（**在 `evaluate_campaign` 之后发射**）+
  **`EXIT_BY_SEMANTICS` / `EXIT_NOT_PROVEN` / `EXIT_PENDING_RERUN` / `report["exit_semantics"]`** +
  模块级守卫 + `merge_permitted` + `_write_json_out` 返回状态（`:6561-6577`）；D1 的 G5.8 cursor 行数断言（`:2954-2999`）；
  D4 的 `g6_ledger_prefix_replay`（`:3608-3677`）；D5 的 `g6_ledger_and_git`（`:3214-3278`）；D6 的 `g3_data` 早退（`:1801-1805`）；
  D11 的 `gate0_x1`/`_gate0_run`（`:4406-4446` / **`:4347-4403`**）；D13 的 `classify_leg_evidence` 与
  `_round_verdict_flags`（`:1686-1699`）；新增 `G1.13`、`G1.14`、`G1.15`、`G2.15`、`G2.16`、`G2.17`、`G6.18`、`G6.19`、`G6.20`；
  新增 `--pins/--thresholds/--delta/--frame`、`--list --format jsonl`、退出码 5/6（`:81-85`、`:6745-6751`）。
- `$D/rev12/legs/scripts/r84_campaign.py`（328 行）：D12 的同槽位重跑 + `r84-void:` 提交（一次尝试一条）+
  LEDGER 12 键 + `raw_equals_soak`（`:135-157`）+ **H-22/H-23** 两条不动点实现；`closing()`（`:246-260`）在聚合失败时不得静默跳过。
- `$D/rev12/legs/scripts/harness/issue28/runner.py`（868 行）+ 源仓库 `scripts/perf-reliability/issue28/runner.py`：
  D1 的 `Measurement.response_cursor_rows`（`:34-76`、`:740`、`:753-763`）；D8.2 的 `_prior_masked_sha_differs` 参考池（`:544-554`）。
- `$D/rev12/legs/scripts/legrun.py`（737 行）：D10 的 `PACING` 元组键与硬断言（`:64-66`、`:507`）+ `document["pacing"]`/`pause_observed` +
  **`leg.txt` 的真实写入 `:685`**（新增 pacing 键在此列表里）；D7 的 `finally` 前置快照（`:560`、`:623-627`）。
- `$D/rev12/legs/scripts/leglib.py`（rev11 既有文件）：新增 **`write_gate0_frame(run_dir, scenario, synthetic, blocks)`**（S6 / commit #5）——
  Gate 0 帧的**唯一**写出函数；S10 用 `synthetic=True`、S12 用 `synthetic=False`；两者**不互相 import**（§6.1.1 的无环判据）。
- `$D/rev12/legs/scripts/aggregate.py`（1,695 行）：D2 的 `latency_block`/`build_document` 全函数化
  （`:555`、`:601-695`、`:1476-1555`）+ §10.1 schema 一致性；新增 `aggregate_selfcheck.py`。

（次关键：`$D/rev12/checks/fixtures/make_campaign_rev12.py`（**单行 sha + dataclass 派生 + 自校验**，B-1）、
`$D/rev12/checks/fixtures/inject_rev12.py`（新文件，17+9 条）、
`$D/rev12/legs/scripts/tests/test_producer.py` 与 `tests/fixtures/real-leg-schema.json`（新文件，B-8）、
`$D/rev12/legs/scripts/gate0_x1.py`、`gate0_b1.py`（新文件）、
`$D/rev12/gate0/real-bodies/INHERITANCE.json`（R1）、`$D/rev12/scripts/make_rev12_freeze.py`、
`$D/rev12/scripts/selfcheck.py`（S13–S19）、`$D/rev12/checks/check-pins.json`（条数从活文件现算，不得手写）、
`$D/rev12/protocol.md`（§3 端口、§9 帧语义、§10 继承理由、§11 两个 `commit` 的区分）、
`$D/rev12/H-decisions.md`（H-22..H-26 与 N7 条目；H-18..H-21 不动）。）

---

## §10 v4 自检（逐条给出实际命令与输出摘要）

> 本节是**本文档**（`…-r3.md`）的自检，不是实施后的 V 项。所有命令只读；
> 输出为本轮在 `/private/tmp` 下的实测值；实施者必须在 S0 重跑并落盘到 `$D/rev12-run/design-selfcheck.txt`。

### 10.1 所有被引用的文件路径、函数名、行号都经实际读取核对

**命令**（curated 锚点表：**122 条** = v3 的 76 条 + v4 的 36 条 + **v5 的 10 条**（§1.D3.6 的崩溃点）；(相对路径, 行号, 该行必须包含的 token)；文件根 `$D/rev11` 与 `$D/rev11-run`）：

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import os
D="/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
anchors=[
 ("rev11/checks/check.py",81,"EXIT_OK"),("rev11/checks/check.py",1419,"def arm_latency_metrics"),
 ("rev11/checks/check.py",1423,"raise ValueError"),("rev11/checks/check.py",1801,"perf_path"),
 ("rev11/checks/check.py",1804,"G3.7"),("rev11/checks/check.py",1822,"arm_latency_metrics"),
 ("rev11/checks/check.py",1991,"def phase_b"),("rev11/checks/check.py",2011,"NP_INSTRUMENT"),
 ("rev11/checks/check.py",2881,"G5.7"),("rev11/checks/check.py",2905,"if not h"),
 ("rev11/checks/check.py",2954,"G5.8"),("rev11/checks/check.py",3214,"def g6_ledger_and_git"),
 ("rev11/checks/check.py",3241,"if not want"),("rev11/checks/check.py",3283,"G6.14"),
 ("rev11/checks/check.py",3294,"rerun_index"),("rev11/checks/check.py",3608,"def g6_ledger_prefix_replay"),
 ("rev11/checks/check.py",3641,"git"),("rev11/checks/check.py",4040,"per-leg timed samples"),
 ("rev11/checks/check.py",4070,"G2.10"),("rev11/checks/check.py",4347,"def _gate0_run"),
 ("rev11/checks/check.py",4406,"def gate0_x1"),("rev11/checks/check.py",4538,"arm_latency_metrics"),
 ("rev11/checks/check.py",4597,"def _simple"),("rev11/checks/check.py",4613,"h1 = []"),
 ("rev11/checks/check.py",4687,"_retention"),("rev11/checks/check.py",4760,"def merge_permitted"),
 ("rev11/checks/check.py",4817,"g5_fail"),("rev11/checks/check.py",4953,"arm_latency_metrics"),
 ("rev11/checks/check.py",5379,"def mutation_matrix_rev10"),("rev11/checks/check.py",5454,"M08"),
 ("rev11/checks/check.py",5456,"M08"),("rev11/checks/check.py",5470,"M11"),("rev11/checks/check.py",5472,"M11"),
 ("rev11/checks/check.py",5475,"M12"),("rev11/checks/check.py",5477,"M12"),
 ("rev11/checks/check.py",6561,"def _write_json_out"),("rev11/checks/check.py",6613,"try"),
 ("rev11/checks/check.py",6719,"if not data"),("rev11/checks/check.py",6745,"statuses"),
 ("rev11/checks/check.py",6757,"__main__"),
 ("rev11/legs/scripts/legrun.py",64,"PACING"),("rev11/legs/scripts/legrun.py",240,"scenario"),
 ("rev11/legs/scripts/legrun.py",507,"PACING.get"),("rev11/legs/scripts/legrun.py",560,"metrics_after"),
 ("rev11/legs/scripts/legrun.py",623,"except Exception"),("rev11/legs/scripts/legrun.py",626,"harness_exception"),
 ("rev11/legs/scripts/legrun.py",685,"leg.txt"),("rev11/legs/scripts/legrun.py",700,"platform_sha256_end"),
 ("rev11/legs/scripts/harness/issue28/runner.py",34,"class Measurement"),
 ("rev11/legs/scripts/harness/issue28/runner.py",544,"_prior_masked_sha_differs"),
 ("rev11/legs/scripts/harness/issue28/runner.py",740,"response_cursor_rows"),
 ("rev11/legs/scripts/harness/issue28/runner.py",753,"return Measurement"),
 ("rev11/legs/scripts/aggregate.py",555,"NotComputable"),("rev11/legs/scripts/aggregate.py",622,"arm_latency_stats"),
 ("rev11/legs/scripts/aggregate.py",1259,"NotComputable"),("rev11/legs/scripts/aggregate.py",1495,"latency_block"),
 ("rev11/legs/scripts/aggregate.py",1622,"def write_documents"),
 ("rev11/legs/scripts/r84_campaign.py",135,"append_ledger"),("rev11/legs/scripts/r84_campaign.py",176,"aggregate_results"),
 ("rev11/legs/scripts/r84_campaign.py",246,"def closing"),("rev11/legs/scripts/r84_campaign.py",288,"break"),
 ("rev11/scripts/selfcheck.py",95,"manifest_expected"),
 ("rev11-run/campaign-verify/diag_gates.out",9,"G5.3"),("rev11-run/campaign-verify/diag_gates.out",10,"G5.7"),
 ("rev11-run/campaign-verify/diag_gates.out",11,"G6.7"),("rev11-run/campaign-verify/diag_gates.out",12,"G6.8"),
 ("rev11-run/campaign-verify/diag_gates.out",13,"G6.17"),("rev11-run/campaign-verify/diag_gates.out",22,"G6.14"),
 ("rev11-run/campaign-verify/diag_gates.out",23,"G6.15"),("rev11-run/campaign-verify/diag_gates.out",32,"concurrency_x1"),
 ("rev11-run/campaign-verify/diag_gates.out",33,"non_inferiority_h1"),("rev11-run/campaign-verify/diag_gates.out",34,"non_inferiority_latency"),
 ("rev11-run/campaign-verify/diag_gates.out",35,"retention"),("rev11-run/campaign-verify/diag_gates.out",36,"soak"),
 ("rev11-run/campaign-verify/diag_gates.out",37,"write_w1"),("rev11-run/campaign-verify/diag_gates.out",39,"gate_mapping"),
 # ---- v4 新增：V18 逐项锚点 + §5.3.1 的 PENDING_RERUN 折叠证明（36 条，逐条实测）----
 ("rev11/checks/check.py",1414,"def _leg_latency"),("rev11/checks/check.py",1422,"if not pool"),
 ("rev11/checks/check.py",1454,"if wall_ms <= 0"),("rev11/checks/check.py",1507,"if not first or not last"),
 ("rev11/checks/check.py",1578,"def x1_round_stats"),("rev11/checks/check.py",1686,"def _round_verdict_flags"),
 ("rev11/checks/check.py",1692,"rerun_pending"),("rev11/checks/check.py",1955,"PENDING_RERUN"),
 ("rev11/checks/check.py",1999,"rerun_pending"),("rev11/checks/check.py",2000,"PENDING_RERUN"),
 ("rev11/checks/check.py",2064,"PENDING_RERUN"),("rev11/checks/check.py",2082,"PENDING_RERUN"),
 ("rev11/checks/check.py",4216,"def f1_l1_round_verdict"),("rev11/checks/check.py",4223,"f1_l1_tm_ratio"),
 ("rev11/checks/check.py",4233,"w1_platform_ratio"),("rev11/checks/check.py",4266,"def soak_round_verdict"),
 ("rev11/checks/check.py",4271,"soak_decay_floor"),("rev11/checks/check.py",4282,"h1_tm_ratio"),
 ("rev11/checks/check.py",4316,"def retention_ok"),("rev11/checks/check.py",4324,"retained"),
 ("rev11/checks/check.py",4487,"NP_INSTRUMENT"),("rev11/checks/check.py",4505,"E1"),
 ("rev11/checks/check.py",4520,"NP_INSTRUMENT"),("rev11/checks/check.py",4555,"leg set absent"),
 ("rev11/checks/check.py",4592,"NP_INSTRUMENT"),("rev11/checks/check.py",4603,"in labels"),
 ("rev11/checks/check.py",4632,"NP_INSTRUMENT"),("rev11/checks/check.py",4659,"query_ms missing"),
 ("rev11/checks/check.py",4663,"duration_ms missing"),("rev11/checks/check.py",4685,"NP_INSTRUMENT"),
 ("rev11/checks/check.py",4700,"NP_INSTRUMENT"),("rev11/checks/check.py",4828,"_group_of"),
 ("rev11/checks/check.py",4833,"NP_VOID"),("rev11/checks/check.py",4865,"!= \"PASS\""),
 ("rev11/checks/check.py",4766,"return perf_label[0]"),("rev11/checks/check.py",6762,"CHECKER_ERROR"),
 # ---- v5 新增：D3.6 崩点清单的第 6/7/10/11/13/14 行（10 条，逐条实测）----
 ("rev11/checks/check.py",413,"percentile of empty"),("rev11/checks/check.py",1551,"def cluster_bootstrap_quantile_ratios"),
 ("rev11/checks/check.py",1589,"qci = cluster_bootstrap_quantile_ratios"),("rev11/checks/check.py",1582,"x1s_tp_arm"),
 ("rev11/checks/check.py",4061,'int(r["block"])'),("rev11/checks/check.py",1466,"duration_ns"),
 ("rev11/checks/check.py",1486,'int(r["block"])'),("rev11/checks/check.py",1502,'int(b["block"])'),
 ("rev11/checks/check.py",1505,"throughput_qps"),("rev11/checks/check.py",1931,"gates.items()"),
]
ok=0; bad=[]
for rel,ln,tok in anchors:
    p=os.path.join(D,rel); lines=open(p,encoding="utf-8",errors="replace").read().splitlines()
    s=lines[ln-1] if 0<ln<=len(lines) else ""
    if tok in s: ok+=1
    else: bad.append((rel,ln,tok,s[:80]))
print("anchors=%d ok=%d bad=%d"%(len(anchors),ok,len(bad)))
EOF
```

**实测输出**：

```text
anchors=122 ok=122 bad=0
```

补充核对（非锚点表）：`leglib.write_leg_txt` 在 `rev11/legs/scripts/leglib.py` 中 **0 命中**；
真实 `leg.txt` 写入是 `legrun.py:685`；`legs/scripts/tests/`、`checks/fixtures/inject_rev12.py` 在 rev11 中**不存在**；
`rev11/freeze.json` **没有**顶层 `binaries` 键（`gate0.real_bodies.binaries` 才有 6 个 sha）。

### 10.2 6 个阻断逐条有「位置 / 根因 / 修复 / 为什么不放松 / 验证（可粘贴命令）」

| 阻断 | 位置（v4） | 根因 | 修复 | 为什么不放松 | 验证（可粘贴） |
|---|---|---|---|---|---|
| **B-4** §4.1 第 7 行 `G2.17 PASS` 与证据相反 | §4.1 第 7 行；§3.6；§4.1.1(6) | v2 把 84 槽位误写为全 `OK`；真实 **60 OK / 16 VOID / 8 FAIL** | 改为 `G2.17 FAIL`；分类规则 `accepted/void_pending/void_exhausted`；16 条 `void_pending` | 只把 PASS 改 FAIL；六条断言只增加 FAIL 条件 | `python3 -B …` 的 §4.1.1(6)，输出 `{'accepted': 68, 'void_pending': 16} FAIL` |
| **B-5** §4.1 第 9 行 `G3.8 NOT_PROVEN` 与代码路径相反 | §4.1 第 9 行；§1.D6 | `declared={}` 后 G3.8 继续运行；X1S 16 腿存在；`_declared` 返回 `(None,None)` ⇒ `bad_x` ⇒ FAIL；G3.9 在 `gates={}` 时 NP | 拆成 `G3.8 FAIL` / `G3.9 NOT_PROVEN(NP-INSTRUMENT)` | 只把 NP 改 FAIL | `python3 -B -c` 导入 rev11 check.py：`_declared({}, …) == (None,None)`；见 §4.1 第 9 行 |
| **B-6** V18 退出码 `{1,5,6}` 与 §0.4 矛盾（v3 核验唯一阻断：第 10 项产不出 6） | §0.4；§5.3 V18 + **§5.3.1**；§6.3 第 9/22 条；§7.3 | `NO_LEGS=3`、`CHECKER_ERROR=2` 未纳入；21 个输入包含这两类；**且第 10 项的期望值与代码路径矛盾**（零样本先 `ZeroDivisionError`；补样本后又被 `G2.17` 折叠） | 完整契约 0/1/2/3/4/5/6（投影是总函数）；V18 逐项给期望标签/exit/**代码锚点**；并集必须恰为 **`{1,2,3,5}`** 且 6 ∉ 并集；**v5 更正**：6 只在"自洽证据"下不可达（§5.3.1 P4/P5 + §7.2 U8），由 `T48b` 固定 | 0/1/2/3/4 不变；5 只用于 NP；6 保留但**在自洽证据下**不可达；`merge_permitted` 对二者 False；**未改任何阈值/样本量/统计口径/严重度** | `grep -n 'EXIT_NO_LEGS'` → `3`；`grep -n 'VERDICT: CHECKER_ERROR'` → `check.py:6618` **与 `:6762`**；`V18` 21 项并集 `{1,2,3,5}` |
| **F-1（v5 唯一阻断；v4 的 B-6 没真修）** 第 10 项在 v4 下仍是 exit 2 / 无 JSON | §1.D3（位置与修复）+ **§1.D3.6 的 14 行清单**；§1.D6；§5.3 V18 第 8/10/11 行；§5.3.1 **(P7)**；§6.3 第 9/22 条 | v4 的 `_guard_gate` 只包 `evaluate_campaign` 的六个门块；**`g3_data` 在 `:4742` 先跑**，而 v4 的 D6 已删掉它的早退 ⇒ `:1877 x1s_tp_arm` 与 `:1903 first/float(last)` 成为第一崩点 ⇒ 模块级守卫 ⇒ exit 2、无 JSON、`G2.17` 的 FAIL 到不了 `gate_mapping` | **逐点加固 `g3_data` 的 12 个崩点**（落点全是既有 NP/FAIL 分支）+ `_guard_gate`（re-raise `CheckerError`）+ `_guard_rows` 兜底 + `G6.18` 改在 `evaluate_campaign` 之后发射 + D6 的早退改成单条 G3.7 行 | 每一条都只把"崩溃"换成"该门既有分支的确定标签"；§1.D3.6 逐行给出落点，**没有 FAIL/NP→PASS**；`merge_permitted` 不变 | `T48c` 全绿；§10.11 的 7 组实测：varA/varB/item10 在"只做 D3.4"的构建上 exit 2 + 无 JSON，在 v5 构建上 **exit 5 + `NOT_PROVEN(NP-VOID)` + 有 JSON** |
| **B-7** S0b/S4/S5 依赖 S6 才实现的产物；S1 预登记提交缺失 | §6.1（S0–S19）；§6.2（14 条提交） | v2 的 `--list`/`--frame`/T42–T46/12 条变异在 S6 才实现，却在 S0b/S4/S5 的出口被要求 | `--list` 提前到 S2；S3 捕获基线；S4 判决可得性；S5 新门/变异；S17 才做 30 行重放；**S1 预登记是 commit #1** | 只改顺序与产物依赖，不改判据/阈值/样本量 | `steps=20 commits=14 s1_commit=yes`；`--list` 在 S2、基线在 S3、新门在 S5、重放在 S17 |
| **B-8** 4 个被引用但不存在的文件/函数 | §2.0；§1.N2.5/N2.6；§4.4 | `leglib.write_leg_txt()`、`test_producer.py`、`real-leg-schema.json`、`inject_rev12.py` 在 rev11 中不存在 | 改为 `legrun.py:685`；把三个新文件列进 §2.0 并给完整规格；`_guard_gate`/`instrument_errors` 也明确为新增 | 新增文件/函数只增加覆盖；`legrun.py:685` 是真实锚点 | `grep -n 'leglib.write_leg_txt'` 的 7 处全部在「不存在/禁止/变更记录」语境；§2.0 的**全部**新件逐条有规格 |
| **B-9** 耗尽槽位账目与 G6.15/G6.20 冲突；伪码不产出构造 | §3.1；§3.2；§3.4；§3.6；§4.4 N26a/b/c | `len(void_attempts)==rerun_index` + `rerun_index∈{0,1,2}` ⇒ 耗尽槽位只能是 2 条归档 void；v2 的 3 条与顶层无 raw 违反 `G6.8` 的 `raw_sha256` 锚 | 终局第三次尝试留顶层；只归档 k=0,1；`slot_exhausted=true`、`rerun_index=2`、`len(void_attempts)=2`；**无 `void/attempt-2`** | 与 `G6.14/G6.15/G6.20/ledger.rows` 逐条相容；只增加 FAIL 条件 | `T42` 的阳性对照；`N26a/b/c` 全部 `VERDICT != PASS` 且 `slot_layout_state != accepted` |

**机器可读检查**：`grep -c 'B-[4-9]'` 在 §0.5 与 §10.2 均 >0；本轮脚本输出 `blockers=6/6`。

### 10.3 §4.1 全部 30 行与实测证据一致；抽 6 行给出复算脚本

**行数检查（只统计 §4.1 表本身，不把别的表算进来）**：

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import re
import hashlib, os
C=["/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/design/r84-rev12-instrument-fix-design.md",
   "/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r7.md"]
p=os.environ.get("DOC") or [c for c in C if os.path.exists(c)][0]
print("doc=%s sha256=%s" % (p, hashlib.sha256(open(p,"rb").read()).hexdigest()))
lines=open(p,encoding="utf-8").read().splitlines()
start=next(i for i,l in enumerate(lines) if l.startswith("| # | 检查/门 |"))
rows=[]
for l in lines[start:]:
    if not l.startswith("|"): break
    if re.match(r'^\|\s*\d+\s*\|',l): rows.append(l)
print("4.1_rows=%d"%len(rows))
EOF
```

**实测输出**：`4.1_rows=30`。

**六行复算脚本与实测输出**（完整脚本见 §4.1.1；此处只列输出摘要）：

| 行 | 检查 | 脚本 | 本轮实测 |
|---|---|---|---|
| #29 | `retention` | §4.1.1(1) | `round1 retained=0.8538 ruleF=False rhs=0.29902`；`round2 retained=0.9881 ruleF=True` ⇒ 门 FAIL |
| #12 | `G5.7` | §4.1.1(2) | `UNION 56 empty 8`；`error/quota n=300 distinct=55 bytes=4443–4879`；`mismatch n=254 distinct=1` ⇒ FAIL |
| #17 | `G6.17` | §4.1.1(3) | `rev11 epoch legs 84 final lines 84`；`checked 84 violations 0` ⇒ PASS（F→P） |
| #19 | `G6.19` | §4.1.1(4) | `platform 1 / worker 1 / launcher 1 / fixture 1`；`ports 84 25000 25083`；`plb{rde{lde{False}}}`；`weo{True}`；`stamp_sets 1`；`launcher_lines Counter({1:84})` ⇒ PASS |
| #20 | `G6.20` | §4.1.1(5) | `10` 键；`missing ['commit','rerun_index','void_attempts']` ⇒ FAIL |
| #7 | `G2.17` | §4.1.1(6) | `{'accepted': 68, 'void_pending': 16} FAIL` ⇒ FAIL |

**其余 24 行**由 `full_rows.out` 的 NONPASS 集合（7 条）与 `diag_gates.out` 的 6 个门行（32/33/34/35/36/37/39）推导；
每行的「推导来源」列都指向具体产物 + 指标 + 规则，未出现「凭记忆」的行。

### 10.4 R1–R4 与任务原文逐字节相等

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import hashlib, os
C=["/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/design/r84-rev12-instrument-fix-design.md",
   "/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r7.md"]
p=os.environ.get("DOC") or [c for c in C if os.path.exists(c)][0]
print("doc=%s sha256=%s" % (p, hashlib.sha256(open(p,"rb").read()).hexdigest()))
lines=open(p,encoding="utf-8").read().splitlines()
sec=lines.index("### 8.0 裁定原文（逐字，不得改写或弱化）")
q=[l for l in lines[sec:] if l.startswith("> **R")]
print("R_count",len(q),"R_lengths",[len(x)-2 for x in q])
print("R1_head",q[0][:40]); print("R4_tail",q[3][-40:])
j=sec+1
while j<len(lines) and not lines[j].startswith("### "): j+=1
blob="\n".join(lines[sec:j]).encode("utf-8")
print("s80_sha=%s s80_bytes=%d" % (hashlib.sha256(blob).hexdigest()[:16], len(blob)))
EOF
```

**实测输出**：

```text
R_count 4 R_lengths [258, 250, 124, 266]
R1_head > **R1（Gate 0-REAL 继承）**：`gate0/real-bodies/**
R4_tail 并补一条合成用例证明「耗尽槽位不可能产出 accepted/PASS」。
s80_sha=08ed53ffeb979a62 s80_bytes=1747
```

四个长度与任务书/v2 的 258 / 250 / 124 / 266 **逐字节相等**（去掉 `> ` 前缀后）。
**§8.0 段哈希的口径（v7 写死，避免下版再漂）**：从标题行 `### 8.0 裁定原文（逐字，不得改写或弱化）` 到
下一个 `### ` 之前（不含），按 `\n` 连接、**不带尾随换行**、UTF-8 编码 ⇒ 1,747 B，
`sha256[:16] = 08ed53ffeb979a62`（＝任务书与 v5/v6 的基线）。

### 10.5 无环实施顺序；S1 预登记提交出现在提交切分表

**检查**：§6.1 的 20 个 S 步骤；§6.2 的 14 条提交；第 1 条是 S1 预登记；不存在「S 步骤引用后续步骤才实现的产物」。

- 依赖链：S0 → S1（预登记）→ S2（`--list`）→ S3（基线）→ S4（判决可得性 + `--frame`）→ S5（新门 + 12 变异）→
  S6（生产者）→ S7（聚合器）→ S8（重跑）→ S9（注入器）→ S10（干跑生成器）→ S11（负向对照）→
  S12（Gate 0 采集）→ S13（文档）→ S14–S16（三段冻结）→ S17（重放）→ S18（独立复验）→ S19（campaign）。
- `--list` 在 S2 先于 S3；`--frame` 在 S4 先于 S17；T42–T48 在 S5；12 条变异在 S5；N18–N26 在 S9/S11；
  干跑树在 S10 先于 S11；`INHERITANCE.json` 在 S12 先于 S14 冻结。
- **S1 的预登记提交是 §6.2 的 `#1`**，不是「S0b 的产物」。
- **v4 说明（B-7 残余歧义）**：上面的链是主干的**叙述顺序**；**严格的输入依赖以 §6.1.1 的 26 条边为准**
  （其中 `S1` 的输入是本文档 §4.1、`S2` 与 `S4` 的输入是 `S0`）。`S10` 的 synthetic Gate 0 生产者是
  **S6 的** `leglib.write_gate0_frame()`，不是 S12 才创建的 `gate0_x1.py`/`gate0_b1.py`。

**机器可读摘要**：`steps=20 commits=14 s1_commit=yes forward_refs=0 edges=26 strictly_increasing=True`（§10.10(3)）。

**v5 追加**：S4 的实现范围扩大（`g3_data` 的 12 个崩点 + `_guard_rows` + `_guard_gate` 提取 + `G6.18` 发射点 +
`EXIT_BY_SEMANTICS`/`report["exit_semantics"]`），但**步骤数、提交数、依赖边一条不变**（仍 `steps=20 commits=14
edges=26`）——新代码全部落在既有的 S4/commit #3 里，§1.D3 的七件套同属一次提交，因此 §5.1 的 `T48c` 也在 S5 的
出口检查里（S5 的 `T38,T39,T42,T43,T44,T47a,T47b,T48` 追加 `T48c`）。

### 10.6 R4 的合成用例可执行，且断言「不可能 accepted/PASS」

**模型**（与 §3.6 的 `slot_layout_state` 同一判定）：

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
def slot_state(meta, void_dirs):
    st=(meta.get("status") or "").strip().upper(); se=bool(meta.get("slot_exhausted"))
    r=int(meta.get("rerun_index") or 0); V=meta.get("void_attempts") or []
    declared={"attempt-%d"%a.get("k") for a in V}
    if se:
        if st=="VOID" and r==2 and len(V)==2 and set(void_dirs)==declared=={"attempt-0","attempt-1"}: return "void_exhausted"
        return "third"
    if st in ("OK","FAIL") and len(V)==r==len(void_dirs) and set(void_dirs)==declared: return "accepted"
    if st=="VOID" and r<2 and len(V)==r==len(void_dirs): return "void_pending"
    return "third"
ex={"status":"VOID","slot_exhausted":True,"rerun_index":2,"void_attempts":[{"k":0},{"k":1}]}
s=slot_state(ex,["attempt-0","attempt-1"])
print("slot_state",s,"accepted",s=="accepted","pass",False,"merge_allowed",False)
for name,meta,dirs in [("N26a",{**ex,"slot_exhausted":False},["attempt-0","attempt-1"]),
                        ("N26b",ex,["attempt-0","attempt-1","attempt-2"])]:
    ss=slot_state(meta,dirs); print(name,ss,"accepted",ss=="accepted")
EOF
```

**实测输出**：

```text
slot_state void_exhausted accepted False pass False merge_allowed False
N26a third accepted False
N26b third accepted False
```

**结论**：正确的耗尽槽位状态是 `void_exhausted`，`accepted=False`、`pass=False`、`merge_allowed=False`；
N26a（`slot_exhausted=false`）与 N26b（多出 `void/attempt-2`）都落到 `third`，即 **G2.17 FAIL**。
N26c（删除终局 `raw.jsonl`）由 `G6.8` 的 `raw_sha256` 锚判 FAIL（`legs/<leg>/raw.jsonl` 不存在）。
`T42`/`T43` 在实施后必须用真实 checker 重跑同一构造，断言 `G2.17 PASS` + 门 `NP-VOID` + campaign 非 PASS。

### 10.7 未转义表格管道数量为 0

**命令**（解析所有 Markdown 表格，按「表头列数 vs 每行未转义管道切分后的列数」判定；`\|` 视为转义）：

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import re
import hashlib, os
C=["/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/design/r84-rev12-instrument-fix-design.md",
   "/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r7.md"]
p=os.environ.get("DOC") or [c for c in C if os.path.exists(c)][0]
print("doc=%s sha256=%s" % (p, hashlib.sha256(open(p,"rb").read()).hexdigest()))
lines=open(p,encoding="utf-8").read().splitlines()
def split_row(l):
    out=[]; cur=[]; esc=False
    for ch in l:
        if esc: cur.append(ch); esc=False; continue
        if ch=='\\': cur.append(ch); esc=True; continue
        if ch=='|': out.append(''.join(cur)); cur=[]; continue
        cur.append(ch)
    out.append(''.join(cur)); return out
bad=0;i=0
while i<len(lines):
    if lines[i].startswith('|'):
        block=[];j=i
        while j<len(lines) and lines[j].startswith('|'): block.append((j+1,lines[j]));j+=1
        ncol=len(split_row(block[0][1]))
        for ln,l in block:
            if re.match(r'^\|[\s:-]+\|',l): continue
            if len(split_row(l))!=ncol: bad+=1
        i=j
    else:i+=1
print("table_cell_mismatches=%d"%bad)
EOF
```

**实测输出**：`table_cell_mismatches=0`。

### 10.8 全文无 v1 错误定性残留（仅一处被删错误引用）

**命令**：

```bash
DOC="${DOC:-/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/design/r84-rev12-instrument-fix-design.md}"
[ -f "$DOC" ] || DOC=/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r7.md
echo "doc=$DOC sha256=$(shasum -a 256 "$DOC" | cut -d' ' -f1)"
grep -c '有意[写]入' "$DOC"
grep -c 'SKIP[(]' "$DOC"
grep -cE 'SKIP[(](replay|dryrun)' "$DOC"
```

**实测输出**：

```text
1
0
0
```

唯一一处 v1 错误定性引用是 §1.N5 的「v1 的错误（仅在此引用被删除的错误定性）」——它明确标注为**被删除的 v1 错误**，
不是本文档的结论；v3 不再有任何「任务书说法有误」式反否定。

### 10.9 自检总结

| 项 | 结果 | 证据 |
|---|---|---|
| 1. 文件/函数/行号实际核对 | **122/122** | §10.1 `anchors=122 ok=122 bad=0`（v5 新增 10 条崩溃点锚点） |
| 2. 阻断处理（**v4**） | **1/1**（B-6）；v3 已真修的 B-4/B-5/B-7/B-8/B-9 不退化 | §10.2 表；§0.5 36 行 + §0.5b 5 行 |
| 2b. 阻断处理（**v5**） | **1/1（F-1）** + 6 条非阻断（F-2…F-7）+ 3 处小瑕（F-8…F-10） | §0.5c 11 行；§10.2 的 F-1 行；**§10.11 的 7 组实测** |
| 3. §4.1 30 行与实测一致 | 30/30 | §10.3 `4.1_rows=30`；§4.1.1 六条复算 |
| 4. R1–R4 逐字节 | 258/250/124/266 | §10.4 `R_lengths` |
| 5. 无环顺序 + S1 提交 | 20 步 / 14 提交 / S1=#1 / **26 条依赖边严格递增** | §10.5 + §6.1.1 + §10.10 |
| 6. R4 合成用例 | `void_exhausted`，accepted=False，PASS=False | §10.6 `slot_state void_exhausted accepted False pass False merge_allowed False` |
| 7. 未转义表格管道 | 0 | §10.7 `table_cell_mismatches=0` |
| 8. 错误定性残留 | 1 处（被删错误引用） | §10.8 |
| 9. **V18 并集（v4 起，v6 扩到 25 行）** | **`{1,2,3,5}` 且 6 ∉ 并集** | §10.10；§5.3 的 **25** 行逐项锚点（v6 新增 #22–#25） |
| 10. **H 编号（v4）** | H-1…H-21 继承；H-22…H-26 新增，各**一处定义**，无 >H-26 | §10.10 |
| 11. **v5 的 exit 语义矩阵** | 7 组 fixture 实测，`{1,2,3,5}` 全部出现、6 不出现 | §10.11 |
| 12. **v5 的"正常路径不变"** | 可算夹具上 rev11 与 v5 的检查行 **69 行完全相同**，只多 `G2.17`/`G6.18` 两条新门 | §10.11 第 4 组 |

### 10.10 v4 专项自检（B-6 的退出码并集、H 编号、依赖边）

**(1) V18 表的并集与逐项锚点**（解析本文档 §5.3 的 21 行表：退出码列取集合、最后一列必须含 `check.py` 行锚点）

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import re
import hashlib, os
C=["/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/design/r84-rev12-instrument-fix-design.md",
   "/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r7.md"]
p=os.environ.get("DOC") or [c for c in C if os.path.exists(c)][0]
print("doc=%s sha256=%s" % (p, hashlib.sha256(open(p,"rb").read()).hexdigest()))
lines=open(p,encoding="utf-8").read().splitlines()
start=[i for i,l in enumerate(lines) if l.startswith("**V18 的 25 个输入与期望")][0]
rows=[]; j=start+4
while j<len(lines) and lines[j].startswith("|"):
    rows.append(lines[j]); j+=1
exits=[]; anch=0
for row in rows:
    cells=[c.strip() for c in row[1:-1].split(" | ")]
    exits.append(int(cells[3].replace("*","")))
    if re.search(r"`:\d", cells[4]) or "check.py:" in cells[4] or "check_v6.py:" in cells[4]: anch+=1
union=sorted(set(exits))
print("V18 rows=%d union=%s has6=%s anchored=%d/%d" % (len(rows), union, 6 in union, anch, len(rows)))
assert len(rows)==25 and union==[1,2,3,5] and 6 not in union and anch==25
EOF
```

**实测输出**

```text
V18 rows=25 union=[1, 2, 3, 5] has6=False anchored=25/25（v6；v5 的 21/21 见 §11.2 的历史记录）
```

**(2) H 编号：继承 / 新增 / 定义点唯一**

```bash
DOC="${DOC:-/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/design/r84-rev12-instrument-fix-design.md}"
[ -f "$DOC" ] || DOC=/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r7.md
echo "doc=$DOC sha256=$(shasum -a 256 "$DOC" | cut -d' ' -f1)"
grep -nE 'H-2[0-9]' "$DOC"
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import re
import hashlib, os
C=["/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/design/r84-rev12-instrument-fix-design.md",
   "/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r7.md"]
p=os.environ.get("DOC") or [c for c in C if os.path.exists(c)][0]
print("doc=%s sha256=%s" % (p, hashlib.sha256(open(p,"rb").read()).hexdigest()))
lines=open(p,encoding="utf-8").read().splitlines()
txt="\n".join(lines)
ids=sorted(set(int(x) for x in re.findall(r'H-(\d+)', txt)))
print("H ids:", ",".join("H-%d"%i for i in ids))
def count(pat): return sum(1 for l in lines if re.search(pat,l))
defs={"H-22":count(r'^### 3\.2 H-22'), "H-23":count(r'^### 3\.3 H-23'),
      "H-24":count(r'`H-decisions\.md`（\*\*H-24\*\*）'), "H-25":count(r'`H-decisions\.md`（\*\*H-25\*\*）'),
      "H-26":count(r'（\*\*H-26\*\*；证明见 §5\.3\.1）')}
print("definition sites:", defs, "all_one=", all(v==1 for v in defs.values()))
print("max_id=%d ids_gt_26=%s" % (max(ids), [i for i in ids if i>26]))
assert all(v==1 for v in defs.values()) and max(ids)==26
EOF
```

**实测输出**（`grep -nE 'H-2[0-9]'` 命中 **37 行**，逐行见 §3 的清单与正文；此处只摘计数）

```text
H ids: H-1,H-2,H-18,H-19,H-20,H-21,H-22,H-23,H-24,H-25,H-26
definition sites: {'H-22': 1, 'H-23': 1, 'H-24': 1, 'H-25': 1, 'H-26': 1} all_one= True
max_id=26 ids_gt_26=[]
```

- **继承**：`H-1…H-21`（`rev11/H-decisions.md`，逐字不改）。其中 H-19/H-20/H-21 的标题见 §3 清单（`:143`/`:153`/`:161`）。
- **新增**：`H-22`（§3.2）、`H-23`（§3.3）、`H-24`（§1.N1）、`H-25`（§1.N4）、`H-26`（§0.4）。
- `H-2` / `H-1` 在正则里是 `H-21` / `H-1…H-21` / `H-2[2-6]` 这类字面量的**前缀**，不是独立 id。

**(3) 依赖边（§6.1.1 的 26 条）**

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
edges=[(0,2),(0,4),(1,10),(2,3),(2,4),(3,5),(4,5),(5,6),(5,8),(5,9),(6,7),(6,8),
       (6,10),(6,12),(8,12),(9,10),(9,11),(10,11),(10,12),(12,13),(13,14),(14,15),
       (15,16),(16,17),(17,18),(18,19)]
steps=20
print("edges=%d strictly_increasing=%s steps=%d commits=14 s1_commit=%s forward_refs=%d"
      % (len(edges), all(a<b for a,b in edges), steps, True, sum(1 for a,b in edges if a>=b)))
assert len(edges)==26 and all(a<b for a,b in edges) and steps==20
EOF
```

**实测输出**

```text
edges=26 strictly_increasing=True steps=20 commits=14 s1_commit=True forward_refs=0
```

- `S10` 的 synthetic Gate 0 生产者 = `legs/scripts/leglib.py:write_gate0_frame()`（**S6 / commit #5** 引入），
  因此没有 `S10 → S12 → S10`；`make_campaign_rev12.py` 里 `gate0_x1` / `gate0_b1` 字样必须 0 命中（§6.1.1 的机械判据）。

**(4) 结构不变量（与 v3 同一脚本，重跑）**

```text
sections=13/13 all7=True bad=[]
4.1_rows=30
R_count 4 R_lengths [258, 250, 124, 266]
table_cell_mismatches=0
anchors=122 ok=122 bad=0
```

### 10.11 v5 实测（7 组）+ **v6 实测（第 8 组）+ v7 实测（第 9 组）**；全部在 `/private/tmp` 下只读执行，冻结包 0 字节变化

> 本节是历轮新增的实测证据：(a) v4 的 V18 第 10 项确实到不了 exit 5（F-1 成立）；
> (b) v5 的加固**真的**能把它变成 exit 5 + 有 JSON，且**不改变**任何正常路径的判定；
> (c) v7 的 I-4/I-5 改动（第 9 组）在 `fx/normal` 与真实 84 腿重放上**逐字节不变**，只在 9 个畸形 `meta` 形状上收紧为 `third`。

**(1) 构建身份（"跑的是同一份字节"）**

```bash
shasum -a 256 $D/rev11/checks/check.py            # 05c1393634d060937a61a14e90a157a1bdec8db4fb75b4ad9518872db476d5f3
grep -n 'checks/check.py' $D/rev11/MANIFEST.sha256 # 15:05c13936…  6763  340168  checks/check.py
```
复制件 `scratch-r5/proto/checks/check.py` 的 sha256 与之**逐字节相同**（复制后立即复核）。
v5 原型由它经 **27 个定点 hunk** 生成（`patch_v5.py`，每个 hunk 断言锚点唯一）：
`check_v5.py` = 6,947 行 / 349,123 B / `sha256=e4f262cf324e7a1755370f27ea2acd52e6275eda2e6578838c36597de0541fe3`。
v4 形态的对照构建 `check_d3.py` = **只加 D3.4 的模块级 `except Exception`**（rev11 的 6,763 行 + 4 行 ⇒
6,767 行 / 340,411 B），`sha256=1dd2140b40ffac9e096e8df27c9d1dbe34413d63ced5c5ad72bb3d5492c130e8`。

**(2) 三个故障夹具：v4 形态 vs v5 形态**

| 夹具 | 形态 | `check_d3.py`（v4 设计） | `check_v5.py`（v5 设计） |
|---|---|---|---|
| **variant A** | X1S C/F 腿在，`summary.blocks` **只有 warmup 块**（无 timed） | exit **2** / `VERDICT: CHECKER_ERROR` / **无 JSON** | exit **5** / `VERDICT: NOT_PROVEN(NP-VOID)` / **JSON 29,042 B** |
| **variant B** | X1S C/F 腿在，有 2 个 timed 块（`requests/wall_ms/throughput` 齐）但 `raw.jsonl` **为空** ⇒ `x1s_windows` 返回 `(0,0)` | exit **2** / `VERDICT: CHECKER_ERROR` / **无 JSON** | exit **5** / `VERDICT: NOT_PROVEN(NP-VOID)` / 有 JSON |
| **item 10 目标路径** | X1S C/F 腿在、**无定时块**，且 `x1s-f-r1-1` 的 `meta.status="VOID"`、`rerun_index=0` | exit **2** / `VERDICT: CHECKER_ERROR` / **无 JSON** | exit **5** / `VERDICT: NOT_PROVEN(NP-VOID)` / 有 JSON |

v5 形态在 item 10 上打印的关键行（实测原文）：

```text
FAIL       G2.17    slot layout violations (1): x1s-f-r1-1=void_pending
FAIL       G3.8     X1S recomputation disagrees: ['r1 X1S throughput not computable: ValueError: sum(timed block wall_ms) <= 0']
FAIL       G6.18    instrument errors degraded 2 block(s): concurrency_x1: ValueError: sum(timed block wall_ms) <= 0; soak: ZeroDivisionError: division by zero
GATES: concurrency_x1=NOT_PROVEN non_inferiority_h1=NOT_PROVEN non_inferiority_latency=NOT_PROVEN retention=NOT_PROVEN soak=NOT_PROVEN write_w1=NOT_PROVEN
VERDICT: NOT_PROVEN(NP-VOID)
MERGE_ALLOWED: false
EXIT_SEMANTICS: NOT_PROVEN
```
`--json-out` 逐字段：`verdict="NOT_PROVEN(NP-VOID)"`、`merge_allowed=false`、`exit_semantics="NOT_PROVEN"`、
`instrument_errors={"concurrency_x1":"ValueError: …","soak":"ZeroDivisionError: division by zero"}`、
`legs=2`。**三条独立路径（G2.17 FAIL / G3.8 FAIL / G6.18 FAIL）都指向 `NP-VOID`**，与 §5.3 第 10 项的期望一致。

**v5 新发现的第 13 号崩点**（variant B 上直接可见）：`evaluate_campaign:4745 → x1_round_stats:1589 →
cluster_bootstrap_quantile_ratios:1551 → percentile_linear:413` 的 `ValueError: percentile of empty`。
它**不在** v4 的枚举里，也不是 `x1s_tp_arm`/`x1s_windows`；只有 `_guard_gate` 的 `try/except` 能挡住它。
这条实测是"逐点枚举不够、必须有兜底"的直接证据（§1.D3.6 第 13 行）。

**(3) rev11 原样（未加任何守卫）在同一批夹具上的行为**

```text
variant A: exit 1, stderr 尾部 ValueError: sum(timed block wall_ms) <= 0, stdout 无 VERDICT 行, 无 --json-out
variant B: exit 1, stderr 尾部 ZeroDivisionError: division by zero,        stdout 无 VERDICT 行, 无 --json-out
```
即：rev11 的失败形态是 **exit 1 + traceback + 无判决行**（不是 exit 2）。v4 的 D3.4 把它变成
**exit 2 + `VERDICT: CHECKER_ERROR` + 无 JSON**——**判决行有了，JSON 与 exit 5 没有**，而 V18 的通过判据
第一条就要求"每个输入都有可解析 JSON"。

**(4) 正常路径的等价性（最重要的一条：证明加固没有改判定）**

夹具 `fx-normal`：X1S C/F × round 1/2 四条腿，`raw.jsonl` 各 500 行（100 warmup + 400 timed，1 client，
16 个 timed block × 25），`summary.blocks` 4 warmup + 16 timed（`requests=25`、`wall_ms=1000`、
`throughput_qps=25`），`meta` 齐备 G5 需要的四项，`perf-results.json={"scenarios":{}}`。

```bash
# rev11 原样
python3 -B $D/rev11/checks/check.py --legs scratch/fx-normal/legs --json-out … 
# v5 原型（pins 已按 S15 的做法重新钉到原型自身）
python3 -B scratch/proto2/checks/check.py --legs scratch/fx-normal/legs --json-out …
```

| | rev11 | v5 原型 |
|---|---|---|
| `VERDICT:` | `FAIL` | `FAIL` |
| `GATES:` | `concurrency_x1=FAIL non_inferiority_h1=NOT_PROVEN non_inferiority_latency=NOT_PROVEN retention=NOT_PROVEN soak=FAIL write_w1=NOT_PROVEN` | **逐字相同** |
| 检查行数 | 69 | 71 |
| 逐行 diff | — | **只有 3 处**：`G1.11`（pins 重钉后 `freeze.json` 仍钉旧 `check-pins.json` 的 sha；§10.11(8) 实测复现）、`G2.17`（**新门**，PASS）、`G6.18`（**新门**，PASS） |

结论：v5 的 12 处逐点加固**在能算出结果时不改变任何标签**（`G3.7/G3.8/G3.9` 与全部 69 行逐字一致），
新增的两条只是新门。这满足"加固后仍能在正常路径产出正确判定"。

**(5) 真实 84 腿证据（rev11 的全部 campaign 证据，只读）**

| 构建 | exit | stdout | `--json-out` |
|---|---|---|---|
| rev11 原样 | **1** | **无 `VERDICT:` 行**（stderr：`check.py:4616 evaluate_campaign → :1423 arm_latency_metrics: ValueError: no timed samples`） | **无** |
| `check_d3.py`（v4 设计） | **2** | `ERROR G4 ValueError: …` + `VERDICT: CHECKER_ERROR`（stdout 共 67 B） | **无** |
| `check_v5.py`（v5 设计） | **1** | `GATES: …` + `VERDICT: FAIL` + `MERGE_ALLOWED: false` + `EXIT_SEMANTICS: FAIL`（71 行检查行） | **有，29,874 B** |

这一组是**整个 rev12 的目的**：rev11 与 v4 形态都**产不出判决**，v5 形态产得出。且 v5 的关键行与 §4.1 的
预登记逐条吻合：`G2.10 FAIL`、`G3.7 NOT_PROVEN(NP-INSTRUMENT)`、**`G3.8 FAIL`**、`G3.9 NOT_PROVEN`、
`G5.3/G5.7 FAIL`、`G5.8 PASS`、`G6.7/G6.8 FAIL`、`G2.17 FAIL(16×void_pending)`、`G6.18 PASS`。

**(6) 包级输入（V18 第 19/20/21 项）**

| 输入 | rev11 | v5 原型 | 依据 |
|---|---|---|---|
| `legs/` 为空目录 | exit **3** / `STATUS: NO_LEGS` / `VERDICT: NOT_PROVEN(NP-NOT-RUN)` | exit **3**，另有 `EXIT_SEMANTICS: NO_LEGS` + JSON | `:6719-6730` |
| `legs/` 目录不存在 | exit **3**（同上） | exit **3** + JSON | `discover_legs:1387-1389` → `:6719` |
| `criteria.json` 不可解析 | exit **1** + traceback（`VERDICT` 行无） | exit **2** / `VERDICT: CHECKER_ERROR` / `EXIT_SEMANTICS: CHECKER_ERROR` / **无 JSON**（§0.4 码 2 的既有语义） | `:6613-6619`（`Sources` 失败）或模块级守卫 |

**(7) `gate_mapping` 的折叠（对冻结 rev11 字节直接调用）**

```text
phase_b(src,"soak",1,{"rerun_pending":True}).label       -> PENDING_RERUN
gate_mapping(("PENDING_RERUN",[]), [], [bad("G2.17",…)]) -> ('NOT_PROVEN', ['NP-VOID'], …)   merge=False
gate_mapping(("PENDING_RERUN",[]), [], [bad("G5.3",…)])  -> ('FAIL', [])
gate_mapping(("PENDING_RERUN",[]), [], [np_("G3.7",…)])  -> ('NOT_PROVEN', ['NP-INSTRUMENT'])
gate_mapping(("PENDING_RERUN",[]), [], [])               -> ('PENDING_RERUN', [])   # 第 (6) 步原样透传
```
最后一行是 §0.4 与 §7.2 U8 的收紧依据：**"6 不可达"是错的**，正确命题是"自洽证据下被 `G2.17` 折叠"。

**本轮实测的边界（必须读）**：原型实现了 D3.1（5 处降级）、D3.2（`concurrency_x1`/`soak` 两块接线）、
D3.3（`_guard_gate` 的 `CheckerError` re-raise）、D3.4（模块级守卫）、D3.5（`EXIT_BY_SEMANTICS`+`exit_semantics`）、
D3.6（12 个崩点）、D3.2b（`_guard_rows`）、D6（早退删除 + 单条 G3.7），以及一个**最小 `G2.17` 模拟**
（§3.6 规则 1 的分类器 + 一条 `ok/bad`；真实的 6 条子断言在 S5 落地）。
**未**实现：D4/D5/D7/D8.2/D10/D11/D12/D13、G1.13–G1.15、G2.15/G2.16/G6.19/G6.20、`--frame`、`--pins/--thresholds`。
因此 §10.11 的 exit 码只对**上面列出的路径**是实测值；其余门的行为仍是**规格推导**，最终判据是 S18 的 V18。

**(8) v6 实测（B-1 闭合、6 个非阻断的复核、no-relaxation 对照；全部在 `/private/tmp/r84-rev12-design/scratch-r6` 下只读执行，冻结包 0 字节变化）**

> 证据目录：`scratch-r6/`（`patch_v6.py` 建立原型、`measure.py` 跑矩阵、`out/matrix/*.measure.json` 逐夹具、
> `v6.patch` 为 `diff -u check_v5.py check_v6.py`）。**原型包**是 rev11 的**真实副本**（`rsync -a`，**0 个符号链接**；
> 含 43 MB 的 `legs/` 树与 `gate0/real-bodies/`），因此 `G1.9/G1.11/G1.12` 全部 PASS——本节的静态基线是可比的。

**(8.0) 构建链与身份（可复算）**

```bash
shasum -a 256 $D/rev11/checks/check.py                     # 05c13936…6763 行/340,168 B（rev11 基线）
shasum -a 256 scratch-r5/proto/checks/check_v5.py          # e4f262cf…6947 行/349,123 B（已验证的 v5 原型）
diff -u check_v5.py check_v6.py | grep -c '^@@'            # 13 hunk；difflib 按内容统计 added=212 removed=60
shasum -a 256 check_v6.py                                  # 8c283945…7099 行/356,932 B
```

- v6 原型 = **rev11（`05c13936…`）→ v5 的 24 个 hunk（`e4f262cf…`）→ v6 的 13 个 hunk（`8c283945…`）**。
  链上每一环都有 sha，不是"另写一个文件"。
- v6 的 13 个 hunk 逐条对应 §1.D3 第 8–13 条 + F-7 的原型 docstring 行号修正：`slot_layout_state` 全函数、`g2_17` 兜底、`_group_by_key_round`
  逐腿容错、`_retention` 传 `errors`、`Leg._load_field/_load_rows`、`discover_legs(errors)`、`run_r84` 顺序、
  `_campaign_prologue`、`_evaluate_gate_blocks` + `SIX_GATES`、`retention` 的 `_guard_gate`、终端四行统一（两条路径）。

**(8.1) B-1 的四个夹具：三构建对照（`measure.py`，同一夹具、同一 `--json-out` 目录）**

| 夹具 | rev11 原样 | v5 原型 | **v6 原型** |
|---|---|---|---|
| `bad-rerunindex`（`meta.rerun_index="abc"`） | exit **1** / 无判决 / 无 JSON / traceback | exit **2** / `GATES` 0 行 / `MERGE_ALLOWED` 0 行 / 无 JSON | exit **5** / `GATES` 1 / `VERDICT` 1 / `MERGE_ALLOWED` 1 / `EXIT_SEMANTICS` 1 / **JSON 26,898 B** / `NOT_PROVEN(NP-VOID)` |
| `bad-status-dict`（`meta.status={"x":1}`） | exit 1 / 无判决 / 无 JSON | exit 2 / 0 / 0 / 无 JSON | exit **5** / 1 / 1 / 1 / 1 / **JSON 29,195 B** / `NOT_PROVEN(NP-VOID)` |
| `bad-round`（`leg.txt` `round: abc`） | exit 1 / 无判决 / 无 JSON | exit 2 / 0 / 0 / 无 JSON | exit **5** / 1 / 1 / 1 / 1 / **JSON 27,856 B** / `NOT_PROVEN(NP-VOID)` |
| `bad-perfjson`（`perf-results.json` 非法 JSON） | exit 1 / 无判决 / 无 JSON | exit 2 / 0 / 0 / 无 JSON | exit **5** / 1 / 1 / 1 / 1 / **JSON 25,948 B** / `NOT_PROVEN(NP-VOID)` |

四条的行级落点（v6 实测）：`bad-rerunindex`/`bad-status-dict` ⇒ `FAIL G2.17`（`third`）+ `FAIL G6.18`；
`bad-round` ⇒ `PASS G2.17` + **`NOT_PROVEN G3.0`**（`instrument error in the G3 collector: ValueError: invalid literal for int()`）+ `FAIL G6.18`；
`bad-perfjson` ⇒ `PASS G2.17` + **`NOT_PROVEN G3.0`**（`JSONDecodeError`）+ `FAIL G6.18`。
即 **4/4 从「exit 2 无判决」变成「有判决 + 有 JSON + exit ∈ §0.4 语义表」**，且 `exit == EXIT_BY_SEMANTICS[exit_semantics]`。

**(8.2) v6 新增的两类形状 + 两个既有包级项**

| 夹具 | v5 原型 | v6 原型 |
|---|---|---|
| `bad-meta`（`meta.json` 截断） | exit 2 / `GATES` 0 / 无 JSON | exit **1** / `VERDICT: FAIL` / JSON 29,550 B（`G5.2`/`G5.4`/`G2.17` 走各自既有 FAIL 分支） |
| `bad-raw`（`raw.jsonl` 非 JSON） | exit 2 / `GATES` 0 / 无 JSON | exit **5** / `NOT_PROVEN(NP-VOID)` / JSON 29,469 B（`G6.18` FAIL） |
| `legs/` 为空（V18 #19） | exit 3 / `EXIT_SEMANTICS: NO_LEGS` / JSON 18,045 B | **逐字节相同**（exit 3 / 18,045 B） |
| `criteria.json` 不可解析（V18 #21） | exit 2 / 只有 `ERROR SRC` + `VERDICT`（**F-6 现场**） | exit **2** / `GATES: (not evaluated: frozen sources unavailable)` + `VERDICT` + `MERGE_ALLOWED: false` + `EXIT_SEMANTICS: CHECKER_ERROR` / **无 JSON** |

**(8.3) 正常路径与真实 84 腿证据：v5 与 v6 逐字节相同（这是 no-relaxation 的核心对照）**

| 输入 | 判决 | stdout | `--json-out` |
|---|---|---|---|
| `fx/normal`（X1S C/F r1，`perf-results.json` 存在） | 两侧均 exit 5 / `NOT_PROVEN(NP-VOID)` | `diff` **0 行**（逐字节相同） | 两侧均 **29,043 B**，`cmp -s` 相同 |
| `$D/rev11/legs`（真实 84 腿，S-B） | 两侧均 exit 1 / `VERDICT: FAIL` / `MERGE_ALLOWED: false` | `diff` **0 行** | 两侧均 **29,970 B**，`cmp -s` 相同 |

两侧的 `GATES:` 都是 `concurrency_x1=NOT_PROVEN non_inferiority_h1=NOT_PROVEN non_inferiority_latency=FAIL
retention=FAIL soak=FAIL write_w1=PASS`；`G2.17` FAIL（16×`void_pending`）、`G3.7` NP、`G3.8` FAIL、
`G6.18` PASS 逐条一致。**v6 的兜底在"能算出结果"时不改变任何标签**。

**(8.4) 负向对照（兜底绝不产出 `accepted`/PASS）**

- `slot_layout_state` 对 7 组畸形 `meta`（`status` 是对象、`rerun_index="abc"`、`void_attempts=3`、
  `void_attempts=[{"k":"x"}]`、`slot_exhausted=true` 且 k 非整数、全 `None`、`r=1` 但无 `void/` 目录）
  **7/7 返回 `third`**，且 `g2_17` 对这 7 组**全部 FAIL**；返回集合 ⊂ `{accepted, void_pending, void_exhausted, third}`。
- `g2_17` 的兜底分支（构造一个 `leg_id` 不可哈希的 leg 强制进入）：`status=FAIL`，
  `collect:G2.17 = TypeError: …`，**不是 PASS**。
- 用 monkeypatch 让 `_x1s_concurrency_rounds` 抛 `RuntimeError`：`evaluate_campaign` 返回
  `('NOT_PROVEN', ['NP-INSTRUMENT'])`、`merge_permitted=False`、六个门**全部存在**且都是 `NOT_PROVEN`。

**(8.5) `T39` 与 `G2.13b`（F-13）**

v6 原型（未改名）的 84 腿重放：**101 行 / 100 唯一 id**，重复 `{'G2.13': 2}`（第 71 行 "no top-level
`<leg_id>-rerunN`" 与第 75 行 "leg.txt and meta.json agree" 共用同一个 id）⇒ `T39` **红**。
只把 identity 检查改名为 `G2.13b` 后：**101 行 / 101 唯一 id** ⇒ `T39` **绿**，且
`GATES`/`VERDICT`/`MERGE_ALLOWED`/`EXIT_SEMANTICS` 四行**逐字不变**。

**(8.6) F-3 / F-4 的实测**

- **F-3**：在 scratch 的包副本上模拟 S15（把 `checks/check.py` 换成原型、按活文件重钉 `check-pins.json` 的
  `checks/check.py` 条目）后重跑：`G1.9` **PASS**、`G1.12` PASS、**`G1.11` FAIL**，报
  `freeze.json pins check-pins.json as c10cbaa8…/490/16153 but the live file is c5e4dcfb…/490/14666`。
  即 pins 重钉后的唯一 G1 差异是 **`G1.11`**（v5 写成 `G1.9` 是笔误）。
- **F-4**：`wc -lc $D/rev11/checks/check-pins.json` ⇒ **490 行 / 16,153 B**，`MANIFEST.sha256:14` 同为
  `490 16153`；v5 写的 `489 / 14,665` 是原型副本的旧数字。

**(8.7) 本轮仍未实测（`UNVERIFIED`，与 §10.11 的既有边界一致）**

rev12 包本身仍不存在：D4/D5/D7/D8.2/D10/D11/D12/D13、`G1.13–G1.15`、`G2.15/G2.16/G6.19/G6.20`、
`--frame/--pins/--thresholds/--delta/--list`、`aggregate_selfcheck.py`、两个 Gate 0 采集器、
`make_rev12_freeze.py`/`selfcheck.py` 的 S13–S19、`INHERITANCE.json`、`replay-expectations.json`
**全部只能读规格**。V18 的 25 项里，本轮实测的是 **#19/#20/#21/#22/#23/#24/#25**（包级 + v6 四形状）
与 `T48c` 的六个 v6 形状；**#1–#18 的 18 个门项仍未实测**（需要完整六门数据），它们的正确性仍依赖
D4/D11/D12/D13 与 Gate 0 的实现。`--json-out` 的拒绝路径（`T45`）未实测。

**(9) v7 实测（第 9 组）：I-4 / I-5 的原型级负向对照与"零差异"对照**

> 全部在 `/private/tmp/r84-rev12-design/scratch-r7/` 下只读执行（scratch，**不是证据**，但命令与输出可复算）；
> 冻结包 0 字节变化。v7 原型 = v6 原型 **+ 3 个 hunk / +12 / −6**，改动只有 I-4 的类型判据与 I-5 的改名/docstring。

**(9.1) 三个新原型 hunk（逐条必要性 + 为什么不改判决）**

| # | 位置（`check_v7.py`） | 内容 | 为什么必须 | 为什么不改判决 |
|---|---|---|---|---|
| 1 | `slot_layout_state`（`check_v6.py:1837-1839`） | `se = … is True` / `r = int(… or 0)` → `se_raw`/`r_raw` + 两条 `isinstance` 判据 | verify6 **I-4**：`"yes"`/`1`/`{}`/`[]`/`""` 被静默归一成"未耗尽/0"，与"任一字段无法解释 ⇒ `third`"的措辞不符 | 只把"静默 `accepted`"改成**既有** `third`；真实 84 腿与 `fx/normal` 逐字节不变（9.2） |
| 2 | `_x1s_soak_rounds` docstring（`check_v6.py:4695`） | `body byte-identical` → `semantically identical to the in-place block…` | verify6 **I-5**：与 v6 刚更正的"语义相同"冲突 | 纯注释，无运行时作用 |
| 3 | `_x1s_soak_rounds` 局部变量（`check_v6.py:4696/4713/4716`） | `soap_lines` → `soak_lines`（3 处） | verify6 **I-5**：与 §1.D3 第 3 条、`T48c` 的命名一致 | 纯局部变量，无运行时作用 |

**hunk 统计口径**：`diff -U3 check_v6.py check_v7.py` = **3 hunk / +12 / −6**。
（v6 原型对 rev11 的**累计** diff 是 `30 hunk / +425 / −89`；设计文档里写的 `13 hunk / +212 / −60` 是
**v5 → v6 的增量**，两个口径不要混用。v7 的这 3 个 hunk 全部落在"收紧/改名"，不新增任何 `PASS`/`accepted` 路径。）

**(9.2) 决定性对照：`fx/normal` 与真实 84 腿重放（v6 原型 vs v7 原型，逐字节）**

命令（**同构树** `cmp7` = `$D/rev11` 的全量副本 + `legs` 软链到 `$D/rev11/legs`；两侧只把 checker 换成
`check_v6.py` / `check_v7.py`，其余文件完全相同）：

```bash
cd /private/tmp/r84-rev12-design/scratch-r7
D=/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
for t in v6 v7; do
  PYTHONDONTWRITEBYTECODE=1 python3 -B cmp7/checks/check_$t.py --legs $D/rev11/legs \
      --json-out out7/cmp7-$t-real84.json --quiet > out7/cmp7-$t-real84.stdout
  PYTHONDONTWRITEBYTECODE=1 python3 -B cmp7/checks/check_$t.py --legs \
      /private/tmp/r84-rev12-design/scratch-r6/fx/normal/legs \
      --json-out out7/cmp7-$t-normal.json --quiet > out7/cmp7-$t-normal.stdout
done
diff -u out7/cmp7-v6-real84.stdout out7/cmp7-v7-real84.stdout    # 必须 0 行
cmp out7/cmp7-v6-real84.json out7/cmp7-v7-real84.json            # 必须相同
```

实测：

```text
fx/normal : v6 exit=5 bytes=29,043 | v7 exit=5 bytes=29,043 | stdout diff = 0 行 | JSON cmp 相同
84 腿     : v6 exit=1 bytes=29,970 | v7 exit=1 bytes=29,970 | stdout diff = 0 行 | JSON cmp 相同
            GATES: concurrency_x1=NOT_PROVEN non_inferiority_h1=NOT_PROVEN non_inferiority_latency=FAIL retention=FAIL soak=FAIL write_w1=PASS
            VERDICT: FAIL / MERGE_ALLOWED: false / EXIT_SEMANTICS: FAIL
```

**容器差异的复现（与 verify6 的 D-5 附注一致）**：如果把同样的两个 checker 放进另一个 `rev11` 副本
（`scratch-r7/proto7`，缺 `design/`、`gate0/` 的若干旁文件），84 腿的 JSON 会变成 **29,880 B**（两侧仍逐字节相同）。
差 90 B 来自 `G1.*` 对旁文件的判定，**不是 checker 差异**。所以本节的 29,970 / 29,043 必须用同构树复算。

**(9.3) 四个 B-1 夹具：v7 不改 v6 的字节基线**

| 夹具 | v6 exit | v7 exit | 四行（`GATES`/`VERDICT`/`MERGE_ALLOWED`/`EXIT_SEMANTICS`） | JSON 字节（v6 = v7） |
|---|---|---|---|---|
| `bad-rerunindex` | 5 | 5 | 各 1 行 | **26,898** |
| `bad-status-dict` | 5 | 5 | 各 1 行 | **29,195** |
| `bad-round` | 5 | 5 | 各 1 行 | **27,856** |
| `bad-perfjson` | 5 | 5 | 各 1 行 | **25,948** |

四对 stdout 与 JSON 全部**逐字节相同**（`scratch-r7/run_ab.py`，`FAILS=0`）。这条同时验证了 I-3 的选择：
正因为 `_guard_rows` **没有**改（仍不传 `reason`），`bad-perfjson` 才保持 25,948 B。

**(9.4) I-4 的负向对照（16 个 `meta` 形状，`scratch-r7/neg_ctl_i4.py`）**

| 形状 | v6 | v7 | 是否符合 §3.6 |
|---|---|---|---|
| `rerun_index` 缺省 / `0` / `1`+`void/attempt-0`+`void_attempts=[{"k":0}]` | accepted | accepted | ✔（合法形状不得收紧） |
| `rerun_index` = `{}` / `[]` / `""` / `"0"` | **accepted** | **third** | ✔（v7 收紧） |
| `rerun_index` = `true` / `2.0` | third | third | ✔（本来就抛/落 third） |
| `slot_exhausted` 缺省 / `false` | accepted | accepted | ✔ |
| `slot_exhausted` = `"yes"` / `1` / `0` / `[]` / `{}` | **accepted** | **third** | ✔（v7 收紧） |

汇总：**9 个形状 `accepted → third`（⇒ `G2.17` FAIL），0 个 `third → accepted`**，5 个合法形状不变，2 个本来已是 `third`。
`FAILS=0`。这就是 §6.3 第 27 条要的实施期断言的原型级预演。

### 10.12 v7 专项自检（84 腿普查；输出被 §11.4 引用）

v6 的 §11.4 把「84 腿 60/16/8」写成实测值，但它不在任何可复制块里（verify6 I-1 的同类问题）。v7 把它做成可复算的一步：

```bash
D=/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
DOC="${DOC:-$D/rev12/design/r84-rev12-instrument-fix-design.md}"
[ -f "$DOC" ] || DOC=/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r7.md
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import collections, hashlib, json, os
C=["/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/design/r84-rev12-instrument-fix-design.md",
   "/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r7.md"]
p=os.environ.get("DOC") or [c for c in C if os.path.exists(c)][0]
print("doc=%s sha256=%s" % (p, hashlib.sha256(open(p,"rb").read()).hexdigest()))
lines=open(p,encoding="utf-8").read().splitlines()
i=next(i for i,l in enumerate(lines) if l.startswith("### 5.1"))
j=i+1
while j<len(lines) and not lines[j].startswith("### "): j+=1
print("s51_rows=%d" % sum(1 for l in lines[i:j] if l.startswith("| `T")))
legs="/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev11/legs"
dirs=sorted(d for d in os.listdir(legs)
            if os.path.isdir(os.path.join(legs, d)) and not d.startswith("_") and d != "scripts")
c=collections.Counter(); voids=[]
for d in dirs:
    m=json.load(open(os.path.join(legs, d, "meta.json"), encoding="utf-8"))
    st=(m.get("status") or "").strip().upper()
    c[st]+=1
    if st=="VOID":
        voids.append((d, m.get("rerun_index")))
print("legs=%d %s" % (len(dirs), dict(c)))
print("void_all_b1_json_pipeline=%s" % all(d.startswith("b1-json-pipeline-") for d,_ in voids))
print("void_rerun_index_all_zero=%s" % all(r in (0, None) for _,r in voids))
print("void_count=%d" % len(voids))
EOF
```

实测：`legs=84 {'OK': 60, 'VOID': 16, 'FAIL': 8}`、`void_all_b1_json_pipeline=True`、`void_rerun_index_all_zero=True`、`void_count=16`。

---

## §11 v5 变更清单、自检命令序列与 rev12 文件集合

### 11.1 v5 变更清单（P0 1 条 + P1 6 条 + 自洽连带）

| finding | 位置（章节 / 本文档行号以 `grep -n` 为准） | 修法一句话 | 自检命令 | 自检实测输出摘要 |
|---|---|---|---|---|
| **F-1（阻断）** | §1.D3「位置」+ 新增 **§1.D3.6**（14 行清单）+ 修复第 1/2/3 条；§1.D6；§5.3 第 8/10/11 行；§5.3.1 新增 **(P7)**；§6.3 第 9 条 | 把 `g3_data` 及其被调用者的 **12 个未保护崩点逐点加固**（落点全是既有 NP/FAIL 分支），再补 `_guard_gate`/`_guard_rows` 两个 `try/except` 兜底，并**保留 D6**；`G6.18` 改到 `evaluate_campaign` 之后发射 | `python3 -B scratch/proto2/checks/check.py --legs scratch/fx-item10/legs --json-out …` | item 10 目标路径：v4 形态 **exit 2 / 无 JSON**；v5 形态 **exit 5 / `NOT_PROVEN(NP-VOID)` / JSON 有**。variant A/B 同向。84 腿真实证据：rev11 无判决、v4 形态 exit 2、v5 **exit 1 + FAIL + JSON** |
| **F-2** | §1.D3 修复第 4 条；§2.0 的 `G6.18` 说明；§10.11(2) 的 `G6.18 FAIL` | `G6.18` **必须**在 `evaluate_campaign` 之后、`gate_mapping` 之前发射（`g6_data` 里算等于永久 PASS） | 同上的 item 10 运行 | v5 打印 `FAIL G6.18 instrument errors degraded 2 block(s): …`（v4 的写法永远打印 PASS） |
| **F-3** | §0.4 标题 / 行 6 / bullet；§5.3.1 **(P4)(P5)**；§7.2 **U8**；§7.3 两条红线；§6.3 第 15 条 | 把"6 不可达"改成"**自洽证据下**不可达"，并把 U8 从"理论"升级为"已实测的最后一环" | `python3 -B -c` 直接调 `gate_mapping(("PENDING_RERUN",[]), [], [])` | 返回 `('PENDING_RERUN', [])` ⇒ 6 在"其余全 PASS + `G2.17 accepted`"时可达（§10.11(7)） |
| **F-4** | §5.1 表头 + 新增 `T48c` 行 | 表头 `14 行` → **`16 行`**（13 id；T47a/b ⇒ 14；+T48b、+T48c）；并补上 v4 漏计的 1 行 | `grep -c '^\| \`T4' <doc>` / 表格解析 | 表内 T 行 **16** 条（T36…T48 共 13 个 id，T47 拆 a/b，+T48b +T48c） |
| **F-5** | §0.4 bullet 5；§5.3 V18 行；§6.3 第 9 条；§2.0 新增 `EXIT_BY_SEMANTICS`/`exit_semantics` | 断言形式统一为 `exit == EXIT_BY_SEMANTICS[report["exit_semantics"]]`，并新增 `EXIT_SEMANTICS:` 输出行 | `grep -n 'EXIT_SEMANTICS' <doc>`；v5 原型运行 | 每个夹具都打印恰好一行 `EXIT_SEMANTICS: …`，且 `exit` 与它一致（NO_LEGS=3、CHECKER_ERROR=2、NOT_PROVEN=5、FAIL=1） |
| **F-6** | §2.0 新增 6 行（v5 自报 7 行） | 把 `EXIT_BY_SEMANTICS`/`EXIT_NOT_PROVEN`/`EXIT_PENDING_RERUN`、`report["exit_semantics"]`、`_guard_rows`、`_finite_ratio`、`slot_layout_state`+`g2_17`、`_x1s_*` 两个块函数全部列进"新增交付物" | `grep -n 'EXIT_BY_SEMANTICS\|_guard_rows\|_finite_ratio\|slot_layout_state' <doc>` | 每个对象在 §2.0 各有一行规格，且 §9 的 Critical Files 也点名 |
| **F-7** | §1.D3 修复第 3/4 条 | `_guard_gate` 与 `_guard_rows` 都先 `except CheckerError: raise` | 读 §1.D3 的代码块；`grep -c 'except CheckerError' <doc>` | 两个 helper 各有一处 re-raise；`T37`/`T48c` 断言坏 checker 仍 exit 2 |
| **F-8** | §5.3 的轴定义（新增第 4 类 D） | 补"腿在但零 timed 样本"这一类，并指定第 8/10/11 项按它构造 | 读 §5.3 的轴定义四条 | 四条轴都有定义；21 个条目数不变（6×3+3） |
| **F-9** | §6.1 S6 动作列 | 追加 `leglib.write_gate0_frame(run_dir, scenario, synthetic, blocks)` | `grep -n 'write_gate0_frame' <doc>` | S6 行、§6.2 #5、§6.1.1 edge 13、§2.0、§9 五处一致 |
| **F-10** | §0.5b 第 5 行 | 补记 V18 第 8/11 项的 `NP-INSTRUMENT → NP-VOID` 与 S6 的 `write_gate0_frame` | `sed -n '/### 0.5b/,/### 0.5c/p' <doc>`（应含 5 条编号行） | §0.5b 由 4 行变 5 行 |
| 连带（v5 新发现） | §5.3.2（新）、§10.11(4) | 规定 **V18 基树**必须 G5-clean；并实测"补四项 meta 前 exit 1 / 补上后 exit 5" | 见 §10.11(2)(4) | 同一夹具改 4 个 meta 字段后，标签从 `FAIL` 变 `NOT_PROVEN(NP-VOID)` |
| 连带（路径） | 全文 12 处 `…-r4.md` → `…-r5.md` | 自检脚本指向本文档自身；"被修订件"那一行**保留 r4** | `grep -c 'design-r5.md' <doc>` / `grep -n '被修订件（v4' <doc>` | 12 处改为 r5，1 处（被修订件）仍是 r4 |

### 11.1b v6 变更清单（B-1 + F-4/F-5/F-6 + F-2/F-3/F-7…F-15 逐条处置）

**规模（实测，不用 `grep '^-'` 计数）**：v5 → v6 `diff -u` = **42 hunk**；
difflib 按内容统计 **−54 / +297**；行数 2,940 → **3,183**；字节 283,925 → **316,475**。
（对照：v4 → v5 的实测是 **40 hunk / −80 / +538**；v5 自报的 `−70/+464` 是方法错误——`grep '^-[^-]'` 会漏掉
以 `-` 开头的内容行，F-11。）

| finding | 处置 | 落点 | 自检（本轮实测） |
|---|---|---|---|
| **B-1（阻断）** | **修**（3 层兜底 + 终端统一 + 清单扩到 22 行/25 项） | §0.3、§0.4、§1.D3 第 8–13 条、§1.D3.6 第 15–22 行、§2.0、§5.1 `T48c/T48d`、§5.3 V18 #22–#25、§6.1 S4/S5、§6.3 第 9/26 条、§10.11(8) | 4/4 夹具：v5 `exit 2 / GATES 0 / MERGE 0 / 无 JSON` → v6 `exit 5 / 1/1/1/1 / JSON 25,948–29,195 B`；normal 与 84 腿的 stdout+JSON 与 v5 **逐字节相同** |
| **F-4** | **修** | §11.3(A) | `wc -lc` ⇒ 490 / 16,153；`MANIFEST.sha256:14` 一致 |
| **F-5** | **修** | §6.3 第 22 条 | `grep -c 'VERDICT: CHECKER_ERROR'` == 3（rev11 2 处；第三处 = D3.4 的模块级 `except Exception`） |
| **F-6** | **修** | §0.4 码 2、§1.D3 第 13 条、§6.3 第 26 条、`T48d` | V18 #21 实测打印四行；`--json-out` 仍不存在 |
| F-2（6 处绝对表述） | **修** | §3.2 的退出码裁决索引（H 编号表）、§4.5 第 19/20 行与汇总、§5.3 `V18b`、§5.3 并集 bullet、§6.3 第 15 条 | 六处都限定为「自洽证据下」 |
| F-3 | **修** | §10.11(4) | scratch 复现：pins 重钉后 `G1.9` PASS、**`G1.11` FAIL** |
| F-7 | **修（原型 + 文档）** | §1.D3 第 3 条 | 内容匹配实测 `:4466-:4483`（18 行逐字相同），原型 docstring 同步改正 |
| F-8 | **修** | §1.D3 第 3 条、§2.0 | soak 块改称「语义相同」（局部改名 + 一处 `return`） |
| F-9 | **修** | §6.1 S4 | 动作列补全 v6 的六个兜底点与新函数 |
| F-10 | **修** | §0.5c 第 6 行、§11.1 F-6 行 | 「7 行」→「6 行」 |
| F-11 | **修** | 本文开头、§11.1b | v4→v5 = 40 hunk / −80 / +538（difflib） |
| F-12 | **修** | §3.6 第 1 条、§2.0 | 「不读生产者自报的 slot 状态结论，只从原始事实现算」 |
| F-13 | **修** | §1.N3、§6.1 S5 | 改名排进 S5；84 腿 101/100 → **101/101**，判决四行不变 |
| F-14 | **修** | §5.3 V18 #19/#20 | 期望标签改为 `NOT_PROVEN(NP-NOT-RUN)`（`exit_semantics=NO_LEGS`） |
| F-15 | **修** | §1.D3.6 第 15/16 行 | 确定标签 **`G3.0` NP-INSTRUMENT**，并给实测判决与 JSON 字节 |

**不修/不认领的项：无。** verify5 的 15 条 finding（1 阻断 + 3 必须修 + 11 建议修）在 v6 里**全部有处置**，
没有一条是「不改也不说明」。

**v6 对 v5 既有判据的零改动声明**：v6 没有删除任何断言、没有降低任何门的严重度、没有改任何阈值/样本量/统计口径；
`criteria.json`/`thresholds.json`/`legs/plan.txt` 的三个 sha 原样保留（§0.2 I1–I3）；
`§8.0` 的 R1–R4 段逐字节不变（§10.4 的检查在 v6 上重跑，见 §11.2 第 5 条）。

### 11.1c v7 变更清单（1 条阻断 B-1 + 6 条非阻断 I-1…I-6 逐条处置）

**规模（实测，不用 `grep '^-'` 计数）**：v6 → v7 `diff -u` = **28 hunk**；
difflib 按内容统计 **−74 / +386**；行数 3,183 → **3,495**（字节数由读者复算，本文档不自指）。
（对照：v5 → v6 = 42 hunk / −54 / +297。）

| finding | 处置 | 落点 | 自检（本轮实测） |
|---|---|---|---|
| **B-1（阻断）** | **修** | §11.4 的受保护路径行 | 管道转义为 `\|`；`table_cell_mismatches` 由 **1 → 0**（§11.4 第 6 行；命令与输出见 §10.7） |
| **I-1** | **修** | §0.7 / §10.3 / §10.4 / §10.7 / §10.8 / §10.10(1)(2) / §11.2 + §2.6 + §6.3 第 16 条 + §11.3(B) | **9 行 `…-r5.md` 自检输入（6 个位置）+ 1 行 `…-r6.md`（§10.10(1)）** 全部改为 `DOC` 解析（env → 包内落地名 → `…-r7.md`），每个 python 块先打印 `doc=`/`sha256=`；§11.2 的 `DOC=` 改为同一规则；落盘名改为不带 `-rN`；块计数改为 §11.2 步 1 现算 |
| **I-2** | **修** | §2.0 的 `slot_layout_state` 行 | 与 §3.6 第 1 条逐字一致（「不读生产者自报的 slot 状态结论…」）；全文 `grep -n '不读生产者'` 只有两种身份：① 统一后的措辞（§2.0 / §3.6 / §0.5d 第 11 行 / §11.1b F-12 / 本节）；② 明确标注为**被改前原文**的引用（§0.5e 第 4 行）——没有第三种语义 |
| **I-3** | **修（选方案 (b)）** | §1.D3 第 4 条 + §1.D3.6 第 15/16 行 | `_guard_rows` 仍不传 `reason`；措辞改为「`G3.0` NOT_PROVEN（`reason=None`，`gate_mapping` 第 (5) 步按 `NP-INSTRUMENT` 计）」；四个夹具的 JSON 字节因此**不变**（26,898 / 29,195 / 27,856 / 25,948，§10.11(8.1) 复算） |
| **I-4** | **修** | §3.6 规则 1（伪码 + 类型契约）+ §1.D3 第 8 条 + §6.3 第 27 条 + `T48c` | `slot_exhausted` 出现且非 `bool` ⇒ `third`；`rerun_index` 出现且非 `int` ⇒ `third`。原型实测：`"yes"` / `1` / `{}` / `[]` / `""` 由 `accepted` 变 `third` ⇒ `G2.17` FAIL；真实 84 腿与 `fx/normal` **零差异**（§10.11(9)） |
| **I-5** | **修** | §1.D3 第 3 条 + `T48c` | 实现名固定为 `soak_lines`（原型 `check_v6.py:4696` 的 `soap_lines` 是拼写错误），docstring 改为 `semantically identical`；§4.5 的 `1827 / 4331 / 4723` 三个锚点经 verify6 复核正确，**未动** |
| **I-6** | **记录（不是缺陷）** | §5.3 V18 + §10.11(9) | V18 #1–#18 与 `T45`/`T48c` 在 rev12 包上仍未实测；v7 **不**新增"已测"声明，只补 §10.11(9) 的原型级实测 |
| RISK ① | **修** | §1.D3 第 11 条 + §5.1 `T48c` | 三种崩位逐档：单门块抛 / 两门块之间（`soak=FAIL` 保留）/ `_evaluate_gate_blocks` 第一条语句（六门齐、全 NP-INSTRUMENT、`merge_permitted=False`），各配一个负向对照 |
| RISK ② | **修** | §5.3 V18 表后的裁定段 | `meta.json` 解析失败 ⇒ **FAIL**（既有 `G5.2`/`G5.4`），`NP-INSTRUMENT` 只用于新增兜底；改成 NP 属行为变更（exit 1→5）须加负向对照 |

**不修/不认领的项：无。** verify6 的 7 条（1 阻断 + 6 非阻断）在 v7 里**全部有处置**，没有一条是"不改也不说明"。

**v7 对 v6 既有判据的零改动声明**：v7 没有删除任何断言、没有降低任何门的严重度、没有改任何阈值/样本量/统计口径；
`criteria.json`/`thresholds.json`/`legs/plan.txt` 的三个 sha 原样保留（§0.2 I1–I3）；
`§8.0` 的 R1–R4 段逐字节不变（§11.2 第 5 步在 v7 上重跑，见 §11.4）；
`fx/normal` 与真实 84 腿重放的 stdout 与 `--json-out` 与 v6 **逐字节相同**（§10.11(9)）。

### 11.2 可复制的完整自检命令序列（v7 本轮**实际执行过**；实施者请在 S0 重跑并落盘）

**自检输入（`DOC`）的唯一定位规则**（修 verify6 I-1；本节与全篇每个 python 自检块、每条 `grep` 都用它）：

1. 环境变量 `DOC` 已设置 ⇒ 用它；
2. 否则若 `$D/rev12/design/r84-rev12-instrument-fix-design.md` 存在（rev12 包已建）⇒ 用它；
3. 否则回落到 `/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r7.md`（设计期草稿）。

每个 python 块在**任何断言之前**先打印 `doc=<路径> sha256=<sha>`，因此"读到的是不是本文档"是**可见的**，
不再依赖读者记得改路径。**v5/v6 的 6 处陈旧 `-r5.md` 与 2 处 `-r6.md` 已全部按此改写**（§11.1c I-1 行）。

**块计数规则（现算，不手写）**：(a) **bash 块** = 以**列首** `` ```bash `` 开、下一列首 `` ``` `` 止的围栏；
(b) **python 自检块** = bash 块中含有一行同时满足 (i) 出现 `python3 -B - <<'EOF'`、(ii) 该行 `lstrip()` 后**不以 `#` 开头**
（即真的会执行，而不是在注释里被提及）。
按此规则现算，**本文档 = 25 个 bash 块 / 18 个 python 自检块**（v6 同规则是 22 / 16；
verify6 报的 17 把 §11.2 注释里那次**字面提及**也算进去了——这正是把规则写死的原因）。复算脚本（本节第 1 步）：

```bash
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import hashlib, os
C=["/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/design/r84-rev12-instrument-fix-design.md",
   "/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r7.md"]
p=os.environ.get("DOC") or [c for c in C if os.path.exists(c)][0]
lines=open(p,encoding="utf-8").read().splitlines()
blocks=[];i=0
while i<len(lines):
    if lines[i].startswith("```b"):
        j=i+1;buf=[]
        while j<len(lines) and not lines[j].startswith("```"): buf.append(lines[j]);j+=1
        blocks.append(buf);i=j+1
    else: i+=1
py=[b for b in blocks if any(("python3 -B - <<'EOF'" in l) and not l.lstrip().startswith("#") for l in b)]
print("doc=%s sha256=%s" % (p, hashlib.sha256(open(p,"rb").read()).hexdigest()))
print("bash_blocks=%d python_selfcheck_blocks=%d" % (len(blocks), len(py)))
EOF
```

```bash
D=/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
S=/private/tmp/r84-rev12-design/scratch-r7
DOC="${DOC:-$D/rev12/design/r84-rev12-instrument-fix-design.md}"
[ -f "$DOC" ] || DOC=/private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design-r7.md

# 0) 字节基准与冻结包身份
shasum -a 256 "$DOC"
shasum -a 256 $D/rev11/checks/check.py            # 必须 == MANIFEST.sha256:15
grep -n 'checks/check.py' $D/rev11/MANIFEST.sha256
find $D/rev11 $D/rev11-run -name '__pycache__' -o -name '*.pyc' | wc -l    # 必须 0

# 1) 块计数（现算）与逐块执行：提取器是本轮 scratch 里的 extract_blocks.py（规则见本节上方）
cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B $S/extract_blocks.py "$DOC" $S/blocks-v7
#    期望打印 total_bash_blocks=25 python_selfcheck_blocks=18
for f in $S/blocks-v7/b*.sh; do echo "== $f"; bash "$f"; done   # 18 个块逐个执行；被 §11.4 引用的末行见该表

# 2) 结构：13 段 × 7 要素（§0.7 的脚本）
#    期望 sections=13/13 all7=True bad=[]

# 3) 锚点表（§10.1）：期望 anchors=122 ok=122 bad=0

# 4) §4.1 行数（§10.3）：期望 4.1_rows=30

# 5) R1–R4 字符数（§10.4）：期望 R_count 4 R_lengths [258, 250, 124, 266]

# 6) 表格单元格（§10.7）：期望 table_cell_mismatches=0

# 7) V18 表（§10.10(1)）：v5 的 21 行记录保留为历史；v7 期望 rows=25 union=[1, 2, 3, 5] has6=False
#    （#22–#25 全部 exit 5，因此并集不变；anchored=25/25）

# 8) H 编号（§10.10(2)）：期望 max_id=26 ids_gt_26=[]，五个新裁决各 1 处定义
grep -nE 'H-2[0-9]' "$DOC" | wc -l                # 期望 37

# 9) 依赖边（§10.10(3)）：期望 edges=26 strictly_increasing=True steps=20 commits=14 s1_commit=True forward_refs=0
#    84 腿普查（§10.12）：期望 legs=84 {'OK': 60, 'VOID': 16, 'FAIL': 8}、s51_rows=17；同块也打印 doc=…/sha256=…

# 10) 只读边界（§11.4 最后三行全部由此步产出）
cd /private/tmp/r84-construction/wt && git status --porcelain | wc -l && git rev-parse HEAD
git rev-parse main
# 12 个冻结关键件（期望依次为 05c13936 c10cbaa8 614b1273 d8f35529 f0fa8cf8 bf17e9a5
#                           f86c740d 2bdbda18 4d7f524a d899f4d7 591ff644 7830c33e）
for f in checks/check.py checks/check-pins.json MANIFEST.sha256 legs/plan.txt criteria.json \
         thresholds.json freeze.json freeze.txt protocol.md H-decisions.md \
         checks/second_impl.py gate0/real-bodies/manifest.json; do
  printf "%-40s %s\n" "$f" "$(shasum -a 256 "$D/rev11/$f" | cut -c1-8)"
done
# 11 个受保护文件（7 条路径 + deviations.md + 三份 round-r84-*.md）：逐条必须 quiet
for p in rev8 rev9 rev9-run rev10 rev10-run rev11 rev11-run deviations.md \
         round-r84-verdict.md round-r84-rev9-verdict.md round-r84-rev11-verdict.md; do
  git diff --quiet -- "$D/$p" && echo "quiet $p" || echo "DIRTY $p"
done
shasum -a 256 /private/tmp/r84-rev12-design/r84-rev12-instrument-fix-design*.md
shasum -a 256 /private/tmp/r84-rev12-design-verify6/report.md
```

**本节的可复现性要求（v7 新增，回应 verify6 I-1）**：§11.4 的每一行都必须能由本节 1–10 步复现；
写不出来的项一律删除，不留"手写数字"。**同步核对**：`shasum -a 256 /private/tmp/r84-rev12-design/*.md`
必须仍列出 v1–v6 六个前驱文件的既有哈希（v7 只新增 `…-r7.md`，不改它们）。

### 11.3 rev12 将要变更的文件集合（相对 `rev11/` 的增量/修改）与重新冻结

**A. 修改（rev11 已存在，rev12 内容不同）**

| 路径 | rev11 现值（sha256 / 行 / 字节） | 预期变更 |
|---|---|---|
| `checks/check.py` | `05c1393634d060937a61a14e90a157a1bdec8db4fb75b4ad9518872db476d5f3` / 6,763 / 340,168 | D3（5 处降级 + **12 个崩点** + `_guard_gate` + `_guard_rows` + `_finite_ratio` + `G6.18` 新位置 + 模块守卫 + `_write_json_out` 返回状态）、D4、D5、D6、D13、`G1.13–G1.15`、`G2.15–G2.17`、`G6.19`、`G6.20`、`EXIT_BY_SEMANTICS`、`--frame/--pins/--thresholds/--delta/--list`、`slot_layout_state`+`g2_17`、两个 `_x1s_*` 块函数 |
| `checks/check-pins.json` | `c10cbaa84be867624c1e726b43d50b1d0fc616e9f34e6b566e3d8ca8a46ca944` / **490** / **16,153**（v5 误写 489 / 14,665；`MANIFEST.sha256:14` 同为 490 / 16,153） | `frozen_files["checks/check.py"]` 换成新 sha/行/字节；新增文件条目；**条数从活文件现算，不得手写**（`scripts/make_rev12_freeze.py --stage pins`） |
| `MANIFEST.sha256` | `614b127383b245e2f1c539e91e2004426c03a85030dab34484aa4ab62963b9e7` / 65 / 6,540 | 覆盖新件（`gate0/x1/manifest.json`、`gate0/b1/manifest.json`、`legs/scripts/tests/*`、`checks/fixtures/inject_rev12.py`、`aggregate_selfcheck.py`、`gate0/real-bodies/INHERITANCE.json` …）与改动件的新 sha |
| `freeze.json` | `f86c740df9fde2352612d1005b180c449a93c1d4f9231732bf371cc73338008d` / 252 / 11,722 | `package_commit` 回写、`frozen_at_utc`、`gate0.real_bodies.binaries`、identity 戳；**`gate0/real-bodies/**` 不进这里改字节**（R1 是按字节继承） |
| `freeze.txt` | `2bdbda18c3e4a83fee3ffbc7e91af06db24478053164a35f223c917adf9966ef` / 181 / 13,598 | 五戳同步（`criteria_sha256`/`criteria_commit`/`freeze_tree`/`protocol_sha256`/`freeze_tag_object`） |
| `protocol.md` | `4d7f524a043a771c8719d22504893e26e0dcb87128c7de448a0c0a09d2d0ba2c` / 130 / 10,001 | §3 端口、§9 帧语义与 V1–V16、§10 继承理由、§11 两个 `commit` 的区分、`response_rows`≡`response_cursor_rows` 术语 |
| `H-decisions.md` | `d899f4d72765c37cde32d09d9a6ea3cef411e706f1a3bd627194d2aa534cf844` / 205 / 14,546 | 追加五个新裁决（**既有 21 条逐字不动**，编号与定义见 §3 清单） |
| `legs/scripts/*`（runner/legrun/leglib/aggregate/r84_campaign） | 见 §0.2 I1–I5 的清单 | D1/D2/D7/D8.2/D10/D12 的生产者修复 + `leglib.write_gate0_frame` |
| `legs/plan.txt` | `d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1` / 86 / 3,663 | **必须逐字节不变**（I3）——列在这里是为了让复核者明确它是"不得变更"的输入 |

**B. 新增（rev11 不存在）**：`legs/scripts/tests/test_producer.py`、`tests/fixtures/real-leg-schema.json`、
`tests/fixtures/v18/`（§5.3.2 的基树）、`checks/fixtures/inject_rev12.py`、`checks/fixtures/make_campaign_rev12.py`、
`legs/scripts/aggregate_selfcheck.py`、`legs/scripts/gate0_x1.py`、`legs/scripts/gate0_b1.py`、
`scripts/make_rev12_freeze.py`、`scripts/selfcheck.py`、`gate0/real-bodies/INHERITANCE.json`、
`gate0/{x1,b1}/manifest.json`、`replay-expectations.json`、`design/r84-rev12-instrument-fix-design.md`（最终落地名，不带 `-rN`）。

**C. 重新冻结的顺序（与 §6.2 的 #12–#14 一一对应）**

1. **内容冻结**（`#12`）：`criteria.json` / `thresholds.json` / `legs/plan.txt` 三个 sha 与 §0.2 逐字节一致；
   此时 `checks/check.py` 已经是 rev12 版本，但 pins 还没更新 ⇒ `G1.9` **一定 FAIL**（本轮实测：
   原型上正是这一条 FAIL，报 `checks/check.py: <新> != pin <旧>`）。
2. **包文件**（`#13`）：`scripts/make_rev12_freeze.py --stage pins` 从**活文件**重算 `check-pins.json`
   （条数不手写）→ `--stage manifest` 覆盖新件 → 写 `freeze.json`/`freeze.txt`。
   本轮的等价动作是把 pins 的 `check.py` 条目重钉到原型自身，重跑后 `G1.9` **PASS**（§10.11(4) 的 71 行里就是 PASS）。
3. **finalize**（`#14`）：回写 `package_commit` 并重算身份；`git diff --name-only <package>..<finalize>` 恰 3 路径。
4. **（v6 提示）重钉之后 `G1.11` 必然 FAIL 一次**：`--stage pins` 改了 `checks/check-pins.json` 的字节，
   而 `freeze.json` 仍钉着旧 sha ⇒ 本轮在 scratch 上实测到
   `freeze.json pins check-pins.json as c10cbaa8…/490/16153 but the live file is c5e4dcfb…/490/14666`。
   这是**顺序**问题不是缺陷：`#13` 必须先重钉 pins、再重写 `freeze.json`/`freeze.txt`（同一 stage 内），
   否则 finalize 之前 `G1.11` 会红。v5 把这个差异写成 `G1.9`（F-3），排期不变。

**D. 受保护路径（7 条，绝对不得触碰）**：`rev8/`、`rev9/`、`rev9-run/`、`rev10/`、`rev10-run/`、`rev11/`、`rev11-run/`。
判据：`git diff --quiet -- <每次一条>` 全部 exit 0；`rev9/legs/` 的 75 个未跟踪文件（13 个目录）不得
`git add -A` / `git clean -fd`。另有 `deviations.md` 与**三份** `round-r84-*.md`（`round-r84-verdict.md`、`round-r84-rev9-verdict.md`、
`round-r84-rev11-verdict.md`）同样只读（不在这 7 条内，但同样禁止写入）——合计 **11 个受保护文件**，
逐个 `git diff --quiet` 必须 exit 0。**注意 `round-r84-rev10-verdict.md` 不存在**，不得拿它充数（verify6 实测）。
**本轮实测**：`rev11/checks/check-pins.json` 曾被一次**误操作**通过符号链接改写，已用
`git checkout -- <该单一路径>` 逐字节恢复（sha 回到 `c10cbaa8…`，`git status --porcelain | wc -l` 回到 48，
`git diff -- rev11/` 为空）。此后所有实验一律**先断开符号链接再复制**（见 §10.11(1)）。

### 11.4 v7 自检汇总（全部在本轮实测；命令与输出见 §10.11(9) 与 §11.2）

> 口径：每一行的数字都来自 §11.2 的 1–10 步在**本文档（v7）**上的运行，块脚本先打印
> `doc=<路径> sha256=<sha>` 证明读的不是 v5/v6。v6 的实测值保留在 §10.11(8) 作历史对照。

| 检查 | 期望 | v7 实测 |
|---|---|---|
| 段落 × 7 要素 | `sections=13/13 all7=True bad=[]` | **`sections=13/13 all7=True bad=[]`**（§0.7 块） |
| §10.1 锚点 | 122/122 | **`anchors=122 ok=122 bad=0`**（§10.1 块） |
| §4.1 预登记行 | 30 | **`4.1_rows=30`**（§10.3 块） |
| R1–R4 | 4 条 / `[258, 250, 124, 266]` | **`R_count 4 R_lengths [258, 250, 124, 266]`**（§10.4 块） |
| §8.0 段哈希 | `08ed53ffeb979a62` | **`s80_sha=08ed53ffeb979a62 s80_bytes=1747`**（§10.4 块；口径见该节） |
| 表格未转义管道（V25） | 0 | **`table_cell_mismatches=0`**（§10.7 块；B-1 的回归就是在这里由 1 → 0） |
| V18 表 | 25 行 / 并集 `{1,2,3,5}` / 6 不在 / 25/25 锚定 | **`V18 rows=25 union=[1, 2, 3, 5] has6=False anchored=25/25`**（§10.10(1) 块） |
| H 编号 | 37 行 / `max_id=26` / 无 >26 / 五个新裁决各 1 处 | **`grep -c` = 37；`max_id=26 ids_gt_26=[]`；`definition sites … all_one=True`**（§10.10(2) 块 + 第 8 步） |
| 依赖边 | 26 条 / 严格递增 / 20 步 / S1 提交 / 0 前向引用 | **`edges=26 strictly_increasing=True steps=20 commits=14 s1_commit=True forward_refs=0`**（§10.10(3) 块） |
| 84 腿普查 | 60 OK / 16 VOID / 8 FAIL；VOID 全 `b1-json-pipeline-*` 且 `rerun_index=0` | **`legs=84 {'VOID': 16, 'OK': 60, 'FAIL': 8}`；`void_all_b1_json_pipeline=True`；`void_rerun_index_all_zero=True`**（§10.12 块） |
| §5.1 表 | 17 行（T36–T48 + T47a/b + T48b/T48c/T48d） | **`s51_rows=17`**（§10.12 块） |
| 受保护路径 | 7 条 + `deviations.md` + 三份 `round-r84-*.md` 零改动（11/11） | **`git status --porcelain \| wc -l` = 48；11 个受保护文件 `git diff --quiet` 全 exit 0；`git diff --quiet -- $D/rev11 $D/rev11-run` exit 0**（§11.2 第 10 步） |
| 冻结包 | 12 个 sha 与任务书一致 | **12/12 一致**：`05c13936 c10cbaa8 614b1273 d8f35529 f0fa8cf8 bf17e9a5 f86c740d 2bdbda18 4d7f524a d899f4d7 591ff644 7830c33e`（§11.2 第 10 步） |
| `__pycache__` / `.pyc` | `rev11` + `rev11-run` 内为 0 | **0**（§11.2 第 0 步；worktree 全局另有 2 个目录/2 个 `.pyc`，全部在 `rev9/…`，属既有未跟踪产物，非本轮产生） |
| 块计数（现算） | 与 §11.2 的规则一致 | **`bash_blocks=25 python_selfcheck_blocks=18`**（§11.2 第 1 步） |
| v6 → v7 规模 | 实测（`diff -U3 <v6> <v7> \| grep -c '^@@'` + `difflib` 计数；方法见 §11.1c） | **28 hunk / −74 / +386**（difflib 按内容；3,183 → 3,495 行） |

**未闭合项（与 §10.11(9.4) 一致）**：V18 #1–#18 与 `T45`/`T48c` 在 **rev12 包**上仍未实测（包不存在）；
本轮实测的是文档自检、原型级负向对照与"v6 vs v7 零差异"对照。`table_cell_mismatches` 与块计数是**现算**的，
不是手写值。



### Critical Files for Implementation

- `$D/rev12/checks/check.py` — 唯一的判定实现。本轮的 P0 全部落在这里：`g3_data` 的 12 个崩点（§1.D3.6）、
  `_guard_gate`/`_guard_rows`/`_finite_ratio`、`G6.18` 的发射点、`EXIT_BY_SEMANTICS`/`report["exit_semantics"]`、
  `slot_layout_state`+`g2_17`、`_x1s_concurrency_rounds`/`_x1s_soak_rounds` 两块提取；
  **v6 追加**：`slot_layout_state` 全函数、`g2_17(legs, errors)` 兜底、`_campaign_prologue`、
  `_evaluate_gate_blocks`+`SIX_GATES`、`Leg._load_field`/`_load_rows`+`discover_legs(errors)`、
  `run_r84` 的 sink 提前、以及三条 CHECKER_ERROR 终端路径的四行输出。
- `$D/rev12/checks/check-pins.json` — 重新钉住 `checks/check.py` 与新件的身份；**条数从活文件现算**。
- `$D/rev12/checks/fixtures/v18/`（新）— §5.3.2 的 V18 基树；`T48c` 与 §6.3 第 9 条的夹具来源。
- `$D/rev12/scripts/make_rev12_freeze.py`（新）— `--stage pins|manifest|finalize` 三段冻结；§11.3(C) 的执行者。
- `$D/rev12/legs/scripts/r84_campaign.py` — R2/R4 的账目（`rerun_index`/`void_attempts`/`r84-void:` 提交）。

**SELFCHECK: sections=13/13 all7=True blockers_addressed=1/1 (B-1) must_fix=3/3 (F-4/F-5/F-6) advisory=11/11 (F-2/F-3/F-7…F-15) anchors=122/122 V18=25/25 union={1,2,3,5} has6=False R1-R4=258/250/124/266 sec8.0=08ed53ffeb979a62 rows4.1=30 pipes=0 edges=26 ready_for_verification=yes**
