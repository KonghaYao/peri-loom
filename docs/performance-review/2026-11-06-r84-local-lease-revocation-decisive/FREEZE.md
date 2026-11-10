# r84 判据冻结（R83 criteria + r84 delta v7，26 op / 6 叶子 + v7 的 1 个叶子）

**冻结对象**：`docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/`
**判据版本**：`r84-v7`（`merge_version = "r84-v7"`，`statistics_v84.version = "r84-stats-v6"` —— v7 只改
`rule_8` 的臂字符类，统计口径未变，故统计版本号保持 v6）
**冻结时刻（UTC）**：`2026-11-09T01:23:26Z`

> **v7 修订说明（本文件据此更新）**：v7 只做一处语义改动 ——
> `performance.preregistration_v84.rule_8_commit_message` 的臂字符类 `[CF]` → `[ACF]`。原因是 v6 的正则
> 与自身臂表互斥：F1 json / F1 pb 的 `arms = ["A","C","F"]`，每协议每轮 2 条 A 腿 ⇒ 共 8 条 A 腿，
> 而 A 臂是必需臂；按 v6 字面忠实执行的 campaign 会让
> G6.10/G6.11 必然 FAIL ⇒ `NOT_PROVEN(NP-VOID)` / `merge_allowed=false`（见
> `verify-checker2/checker-audit-2.md` §6.1 的实测）。v7 **只**放宽这一个字符类；
> `scenario`/`round`/`index`/`criteria_sha16`/`freeze`/`legs=(?P<n>[0-9]+)` 与 24 条断言逐字不变。
> 逐条落点与影响面见 `v7-changelog.md`；`/private/tmp/r84-rulings/frozen-facts.md` 与
> `FO-rulings.md` **保留 v6 原文、本轮未修改**（它们是历史证据）。
>
> **本文件的叙述范围**：§1 输入指纹、§0 的「可复现」行、§3.1、§6.7 的 `rule_8` 字面、
> §10 的复现输出与 §10.5 的预期 sha256 已更新为 **v7 冻结现状**；§3.4（v5→v6 的 6 个叶子）、
> §5–§9（审计、阈值、legacy 钉、冻结时观察）与 §12（v6 冻结当时的声明）保留 **v6 冻结当时的
> 事实与措辞**，v7 没有重跑或重写它们；v6 的完整原文见 git 历史（提交 `8e660d8a` 及更早）。
> §3.5 新增 v6→v7 的 1 个叶子变更。
**首条 r84 腿之前**：是。本冻结完成时，仓库内**没有任何 r84 测量数据**；`legs/`、`gate0/`、
`freeze.txt` 等测量期产物均不存在。
**性质**：纯机械合并。只读 R83 `criteria.json` 与 v6 delta 文档，按 §0.4 文法应用 26 个 op；
不写 checker、不跑测量、不起容器、不改任何阈值/断言/§6.2 真值表/CC-6 哈希钉。

---

## 0. 结论

| 项 | 结果 |
|---|---|
| 合并 | **PASS**：26 op（13 replace / 13 add / 0 delete）全部按 §0.4 解析并应用；顺序应用与独立解析应用逐字节相同 |
| 输出风格 | **PASS**：R83 原文件可被 `json.dumps(indent=2, ensure_ascii=False) + "\n"` 逐字节还原（356,075 B / `9e88918e…`），因此输出沿用同一风格 |
| 可复现 | **PASS**：同一输入两次独立运行产出同一 sha256 `a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56`（v7；v6 为 `424aded1…`） |
| 与独立实现对照 | **PASS**（v6 阶段实测）：`verify-v6/scripts/v6merge.py` 的 canonical sha256 = `946d5e31…`，与本生成器一致；两边叶子映射逐项相等。v7 的 canonical sha256 见 §3.1 |
| 叶子统计 | R83 标量叶子 4,001 → 4,383；含 46 个空容器 4,047 → 4,429（v7 未变） |
| R83→r84 叶子 diff | changed=**23**、deleted=**6**、added=**388**（与审计 H7 一致；v7 未变） |
| v5→v6 叶子 diff | changed=**6**、added=**0**、deleted=**0**（恰为 6 个声明叶子，与审计 A1/A2 一致） |
| v6→v7 叶子 diff | changed=**1**、added=**0**、deleted=**0**（`performance.preregistration_v84.rule_8_commit_message`，见 §3.5） |
| 审计 | `OVERALL: PARTIAL` / `BLOCKING: 0` / 7 条非阻断报告项（R-A…R-G） |
| 审计硬门 | A1/A2 6/0/0、B1 28/28（v5 27/28）、H9 `b92cc3f7…` 全部 PASS |

**没有偏离判据语义**。本文件 §9 另记录 5 条**冻结时观察**（F-O1…F-O5），它们不属于审计的
7 条报告项，也不修改任何已冻结的值；其中 F-O1/F-O2 建议在首条腿之前由判据所有者裁决。

---

## 1. 输入指纹（冻结前后复核）

| 角色 | 路径 | 行 | 字节 | sha256 |
|---|---|---:|---:|---|
| R83 合并基底 | `/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json`（worktree @ `f75ff67a3fc3bf833403cf70f807e065f6c5eae2`） | 6,319 | 356,075 | `9e88918e137409861d82f34b76c44ce69abea7cec37741b813ff080fb5806af3` |
| v7 delta（判据正文；v6 原文 `/private/tmp/r84-spec/r84-criteria-delta-v6.md` 见 git 历史） | 本目录 `r84-criteria-delta.md` | 2,593 | 226,756 | `2f7098273bebd821a62dcb22f165a0a2780789b7ea35e35fc69cbb95160bf66b` |
| v6 changelog | `/private/tmp/r84-spec/v6-changelog.md` → 本目录 `v6-changelog.md` | 244 | 23,383 | `4a67b7e11e783135222210bc62da16bb00a40668662f06d858f27047b2bf8139` |
| v6 独立审计 | `/private/tmp/r84-spec/verify-v6/v6-audit.md` → 本目录 `verify-v6/v6-audit.md` | 259 | 25,615 | `ec55e7c865e9a9d6630184c24ba273ef8acb5bc9a617f6c76bf8617c0bf16c80` |

冻结前后核对：

- R83 `criteria.json` 的 sha256 仍为 `9e88918e…86af3`；v7 delta 为 `2f709827…bf66b`；
  changelog 仍为 `4a67b7e1…f8139`；审计仍为 `ec55e7c8…16c80`（后两者 v7 未触碰）。
- `/private/tmp/r84-spec/` 在本次冻结中**零写入**（只读、复制读取）；`verify-v6/` 的复制
  不含 `__pycache__` / `.pyc`（复制时 `--exclude '__pycache__'`，复制后 `find` 复核为 0）。
- 本冻结不触碰 `/private/tmp/r83-construction/wt` 的 index/工作区，不触碰
  `/private/tmp/r82/base-main`、`/private/tmp/r83-rev3/main`，不 push、不打 tag、不改 `main`。

---

## 2. 合并方法与可复现性

### 2.1 唯一执行语义（delta §0.4）

```
path     := segment ( "." segment )*
segment  := key | key "[" index "]" | "[" index "]"
key      := [A-Za-z_][A-Za-z0-9_]*
index    := "0" | [1-9][0-9]*
replace  : path 已存在 -> 替换该节点（允许类型变化；不得改变父容器类型）
add      : object 键不存在，或 array 且 index == len（追加）
delete   : r84 不使用（本清单计数 = 0）
```

任何 path 解析失败 ⇒ 整体合并失败，不跳过、不回退、不模糊匹配。

### 2.2 生成器

`make_r84_criteria.py`（282 行 / 11,025 B / sha256 `c03049d28ec970401920b9d8de21489c184995f38adaba44f871d9271a785547`）：

- 只读 `--base`（R83 criteria）与 `--delta`（delta 文档）；只写 `--out`。
- 从 delta 文档的 6 个 ` ```json ` 块中选出唯一 `"merge_target": "criteria.json"` 的块
  （block 5，文档 `:1696` 起）；断言 `op_kinds_allowed == ["add","replace"]`。
- 断言 op 计数为 `13 replace + 13 add`（本版本硬校验；与本冻结一致）。
- 同时执行「顺序应用」与「每条 path 对原始树独立解析」两种读法，断言 canonical JSON 相等。
- 在应用任何 op 之前，先验证 R83 文件能按 `json.dumps(indent=2, ensure_ascii=False) + "\n"`
  逐字节还原；否则拒绝输出（保证键序/缩进/结尾换行与 R83 一致）。
- 输出后打印 base/delta sha256、op 计数、merged sha256/行/字节、标量叶子/空容器/总叶子、
  changed/added/deleted。

### 2.3 两次运行与独立实现对照

```bash
cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
B=/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json
python3 make_r84_criteria.py --base "$B" --delta r84-criteria-delta.md --out criteria.json
python3 make_r84_criteria.py --base "$B" --delta r84-criteria-delta.md --out /private/tmp/r84-construction/gen2.json
shasum -a 256 criteria.json /private/tmp/r84-construction/gen2.json
# 两次均为 a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56
```

独立实现对照（审计者 `verify-v6/scripts/v6merge.py`，本冻结未修改它；下列一致性是 **v6 阶段**
的实测，v7 只改一个字符串值，不改变「两套实现同构」这一结论）：

- 两套实现均得到 26 op（13 replace / 13 add）；`apply_seq == apply_indep`。
- v6 阶段：本生成器的 merged canonical sha256 = `946d5e31a10487dca471df44c38c21088dc412de9b31c07fdb6e2009ca5ed80f`。
- v6 阶段：审计实现的 canonical sha256 = `946d5e31a10487dca471df44c38c21088dc412de9b31c07fdb6e2009ca5ed80f`。
- v7 阶段：同一 canonical 口径（`json.dumps(sort_keys=True, separators=(',',':'), ensure_ascii=False)`）
  在 v7 树上为 `c14d972fce7594a097ff9530f79bbb53d2cd9eadc18a0a810057e7db034e5427`。
- 两套实现的叶子映射（同一展平函数、同一 path 规则）逐项相等：`roots_equal = True`、
  `leaves_equal = True`；v5 merged 的 canonical sha256 也同为 `2f17c038…`。
- 因此两套实现产出的叶子集合与值**逐字节相同**（canonical JSON 相等 ⇒ 同一棵树 ⇒ 同一
  确定性缩进序列化）。

---

## 3. 合并结果统计与叶子变更

### 3.1 结果文件

| 项 | 值 |
|---|---|
| 路径 | `criteria.json` |
| sha256 | `a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56` |
| 行数 | 6,841 |
| 字节 | 397,692 |
| canonical sha256 | `c14d972fce7594a097ff9530f79bbb53d2cd9eadc18a0a810057e7db034e5427` |
| `round` | `"R84"`（R83 原值，未被 op 触及） |
| `performance.scenarios` | 9 个（原 8 + `X1S.c8-sustained`） |
| `performance.thresholds` | 40 项（新增） |

### 3.2 叶子计数（同一展平规则：标量为叶子；空容器单列为叶子）

| 口径 | R83 | r84 合并 | 变化 |
|---|---:|---:|---:|
| 标量叶子 | 4,001 | 4,383 | +382 |
| 空容器 | 46 | 46 | 0 |
| 合计（含空容器） | 4,047 | 4,429 | +382 |

与审计 A0 一致：`R83 base leaves=4047 / v5=4429 / v6=4429`（审计把空容器计为叶子；
标量口径即 4,001/4,383）。

### 3.3 R83 → r84 叶子 diff

- **changed = 23**
- **deleted = 6**
- **added = 388**

（`+388 − 6 = +382`，与标量叶子净增 382 一致。）

**23 个 changed 叶子**（全部由 26 op 显式替换，逐条可追）：

```
performance.gates.concurrency_x1.note
performance.gates.concurrency_x1.pass_function
performance.gates.concurrency_x1.rule
performance.gates.non_inferiority_latency.pass_function
performance.gates.non_inferiority_latency.per_round
performance.gates.non_inferiority_latency.rule
performance.gates.soak.pacing_rule
performance.gates.soak.rule
performance.scenario_sample_size_note
performance.scenarios[3].timed_samples_per_leg
performance.scenarios[5].id
performance.scenarios[5].primary
performance.statistics.primary_statistic
performance.statistics.sample_count_check
performance.verdict_rules.NOT_PROVEN
performance.verdict_rules.NOT_PROVEN_triggers[0]
performance.verdict_rules.NOT_PROVEN_triggers[1]
performance.verdict_rules.NOT_PROVEN_triggers[2]
performance.verdict_rules.NOT_PROVEN_triggers[3]
performance.verdict_rules.NOT_PROVEN_triggers[4]
revision_4.numeric_authority.sample_sizes.B1_timed_per_leg
revision_4.numeric_authority.sample_sizes.note
verdict.round_rules[6]
```

**6 个 deleted 叶子**（全部在 `performance.scenarios[5]` 的旧对象内）：

```
performance.scenarios[5].gated_level            (旧值 8)
performance.scenarios[5].legs_order_round1[2]   (旧值 "F")
performance.scenarios[5].legs_order_round1[3]   (旧值 "C")
performance.scenarios[5].legs_order_round2[2]   (旧值 "C")
performance.scenarios[5].legs_order_round2[3]   (旧值 "F")
performance.scenarios[5].levels_note            (旧值 "levels 含 1/4/8/16；只有 c8 进 gate …")
```

`performance.scenarios[5]` 被 op1 整块替换为 `X1L.ladder`：`primary` 由 `true` 改为 `false`，
新增 `report_only=true`、`gate_owner="X1S.c8-sustained"`、`report_only_note`、`records_per_leg=204`；
因此这 6 个旧叶子消失，但该场景**不再承担任何门**（门由 `X1S.c8-sustained` 承担，见 §6.2）。
这与审计 H7 的「deleted 6 全在 `performance.scenarios[5]`」一致。

**388 个 added 叶子的来源分解**（按 op 顺序；合计 388）：

| op | 路径 | added |
|---:|---|---:|
| 1 | `performance.scenarios[5]` | 4 |
| 2 | `performance.scenarios[8]` | 50 |
| 4 | `performance.gates.concurrency_x1` | 53 |
| 5 | `performance.gates.soak` | 29 |
| 6 | `performance.gates.non_inferiority_latency` | 38 |
| 7 | `performance.statistics.percentile` | 1 |
| 8 | `performance.statistics.bootstrap` | 4 |
| 11 | `performance.statistics.reported` | 4 |
| 12 | `revision_4.numeric_authority.sample_sizes` | 4 |
| 13 | `revision_3.numeric_authority.sample_sizes_superseded_by` | 1 |
| 14 | `performance.gate0_x1_instrument` | 18 |
| 15 | `performance.statistics_v84` | 50 |
| 16 | `performance.void_conditions_v84` | 10 |
| 17 | `performance.instrument_conditions_v84` | 7 |
| 18 | `performance.preregistration_v84` | 22 |
| 19 | `performance.thresholds` | 40 |
| 20 | `performance.conclusion_ceiling_display` | 35 |
| 22 | `performance.verdict_rules.NOT_PROVEN_triggers` | 3 |
| 23 | `performance.verdict_rules_addendum_v84` | 10 |
| 26 | `verdict.merge_policy_override_v84` | 5 |
| **合计** | | **388** |

### 3.4 v5 → v6 的 6 个叶子变更（审计 A1/A2 的声明清单）

changed=6 / added=0 / deleted=0；`not-declared = []`、`declared-but-unchanged = []`。
出处行号均为 `r84-criteria-delta.md`（=`r84-criteria-delta-v6.md`）的声明行；op 序号为 1-based。

| # | path | 声明 op | v6 文档行 | 变化摘要 |
|---:|---|---:|---:|---|
| 1 | `performance.gates.concurrency_x1.rule` | 4 | 1819 | slow_rate 带：`∈(1.20,1.50]` → `>1.20` 且无上界；灾难闸 `>1.50 且 p<0.01` 先判 FAIL |
| 2 | `performance.gates.concurrency_x1.slow_rate_clause.middle` | 4 | 1842 | 同上，clause 副本同步 |
| 3 | `performance.statistics.sample_count_check` | 9 | 2039 | 排版：`x` → `×`（4 处）；数值不变 |
| 4 | `performance.statistics_v84.not_proven_reasons.NP-TAIL` | 15 | 2153 | 同上，NP-TAIL 定义副本同步 |
| 5 | `performance.statistics_v84.version` | 15 | 2134 | `r84-stats-v5` → `r84-stats-v6`（版本自指） |
| 6 | `performance.verdict_rules.NOT_PROVEN_triggers[6]` | 22 | 2398 | 同上，触发器副本同步 |

**完整 v5 / v6 值**：

1. `performance.gates.concurrency_x1.rule`
   - v5：`主统计量 R_round = tp_arm(F)/tp_arm(C)（warmup=false 的计时块）；两轮都 >= 0.90；吞吐的 4 腿 cluster-bootstrap 95% CI 下界 >= 0.80（X1-P2，v5 报告项 E7 补回该字面）。p95 比 <= 1.10 且其 4 腿 cluster-bootstrap 95% CI 上界 <= 1.35；p95 比 > 1.10 无条件 FAIL。p50 比 <= 1.10 且 CI 上界 <= 1.20。slow_rate 比 <= 1.20 通过；(1.20,1.50] 记 NOT_PROVEN(NP-TAIL)；> 1.50 且单侧 Fisher p < 0.01 判 FAIL。c1/c4/c16 只报告（X1L.ladder）。`
   - v6：`主统计量 R_round = tp_arm(F)/tp_arm(C)（warmup=false 的计时块）；两轮都 >= 0.90；吞吐的 4 腿 cluster-bootstrap 95% CI 下界 >= 0.80（X1-P2，v5 报告项 E7 补回该字面）。p95 比 <= 1.10 且其 4 腿 cluster-bootstrap 95% CI 上界 <= 1.35；p95 比 > 1.10 无条件 FAIL。p50 比 <= 1.10 且 CI 上界 <= 1.20。slow_rate 比 <= 1.20 通过；> 1.50 且单侧 Fisher p < 0.01 判 FAIL（灾难闸，B4 先于归约）；其余 slow_rate 比 > 1.20（含 > 1.50 但单侧 Fisher p >= 0.01）一律记 NOT_PROVEN(NP-TAIL)，该带没有上界（v6 报告项 R1）。c1/c4/c16 只报告（X1L.ladder）。`
2. `performance.gates.concurrency_x1.slow_rate_clause.middle`
   - v5：`1.20 < 比 <= 1.50 => 记入 unmet 的 NP-TAIL；与 NP-EFFICACY 同时命中时按 4.0.4 序取 NP-TAIL`
   - v6：`比 > 1.20 且未触发灾难闸（> 1.50 且单侧 Fisher p < 0.01 判 FAIL，B4 先于 B6）=> 记入 unmet 的 NP-TAIL（该带无上界；含 > 1.50 但 p >= 0.01）；与 NP-EFFICACY 同时命中时按 4.0.4 序取 NP-TAIL`
3. `performance.statistics.sample_count_check`
   - v5：`F1 每臂 500 个 timed 样本（2 轮 x 2 leg x 125）。H1 每臂每轮 40 个（2 leg x 20，revision 3 由 5 上调到 20，见 revision_3.changes）。**B1 每臂每轮 4 leg x 60 = 240 个 timed 样本**（r84 由 20 上调到 60，见 revision_4.numeric_authority.sample_sizes.note）；**X1S 每腿 4,000 条记录、其中计时 3,200 条、16 个计时块**。R67 已证明 <5ms 场景不能用腿中位数做验收；主统计量用合并样本的 trimmed mean，CI 用 cluster bootstrap 反映 leg 的不确定度。「成本为 0」的证据由 Gate 0 的机制核验承担。`
   - v6：`F1 每臂 500 个 timed 样本（2 轮 × 2 leg × 125）。H1 每臂每轮 40 个（2 leg × 20，revision 3 由 5 上调到 20，见 revision_3.changes）。**B1 每臂每轮 4 leg × 60 = 240 个 timed 样本**（r84 由 20 上调到 60，见 revision_4.numeric_authority.sample_sizes.note）；**X1S 每腿 4,000 条记录、其中计时 3,200 条、16 个计时块**。R67 已证明 <5ms 场景不能用腿中位数做验收；主统计量用合并样本的 trimmed mean，CI 用 cluster bootstrap 反映 leg 的不确定度。「成本为 0」的证据由 Gate 0 的机制核验承担。`
4. `performance.statistics_v84.not_proven_reasons.NP-TAIL`
   - v5：`slow_rate 比 ∈(1.20,1.50]；B1 尾率差 >=+5pp 但 Fisher p >=0.05（B6）`
   - v6：`slow_rate 比 >1.20 且未触发灾难闸（>1.50 且单侧 Fisher p <0.01，由 X1-F5 在 B4 先判 FAIL；含 >1.50 但 p >=0.01）；B1 尾率差 >=+5pp 但 Fisher p >=0.05（B6）`
5. `performance.statistics_v84.version`
   - v5：`r84-stats-v5`
   - v6：`r84-stats-v6`
6. `performance.verdict_rules.NOT_PROVEN_triggers[6]`
   - v5：`slow_rate 比 ∈ (1.20,1.50] 或 B1 尾率差 >= +5pp 但 p >= 0.05 => NOT_PROVEN(NP-TAIL)`
   - v6：`slow_rate 比 > 1.20（含 > 1.50 但 p >= 0.01；> 1.50 且 p < 0.01 先由 X1-F5 判 FAIL）或 B1 尾率差 >= +5pp 但 p >= 0.05 => NOT_PROVEN(NP-TAIL)`

### 3.5 v6 → v7 的 1 个叶子变更（本轮唯一语义改动）

| # | path | 声明 op | v7 文档行 | 变化摘要 |
|---|---|---|---|---|
| 1 | `performance.preregistration_v84.rule_8_commit_message` | 18（`add performance.preregistration_v84`） | §0 顶部 v7 修订说明、附录 C op18 | 臂字符类 `[CF]` → `[ACF]` |

- 叶子口径不变：字符串值替换 ⇒ changed=1、added=0、deleted=0；标量叶子 4,383、空容器 46、总 4,429
  与 v6 完全相同（生成器实测）。
- 该叶子在 v6 的取值是「与本文件 §6.7 引用的正则相同」的那一条；v7 只把臂字符类从 `[CF]` 扩到 `[ACF]`，
  使 `performance.scenarios[0]/[1].arms = ["A","C","F"]` 的 A 腿能被同一正则接受。
- 其余 5 个 v5→v6 叶子、以及 R83→r84 的 23 个 changed 叶子集合均未变化。

---

## 4. 26 个 op 清单（按 operations 数组顺序）

文档行号为 `r84-criteria-delta.md` 中该 op 的 `"path"` 行（Appendix C 从 `:1696` 开始）。
「old→new 摘要」只描述结构/语义变化；完整值见 `criteria.json` 与 delta 文档。

| # | 类型 | 目标路径 | 文档行 | old→new 摘要 |
|---:|---|---|---:|---|
| 1 | replace | `performance.scenarios[5]` | 1709 | `X1.concurrency` → `X1L.ladder`；`primary` true→false；新增 `report_only=true` / `gate_owner=X1S.c8-sustained` / `records_per_leg=204`；删 6 个旧叶子 |
| 2 | add | `performance.scenarios[8]` | 1743 | 新增 `X1S.c8-sustained`：8 客户端 × 500 请求/腿（100 预热 + 400 计时），20 块（4 预热 + 16 计时），`records_per_leg=4000`，16 腿 |
| 3 | replace | `performance.scenarios[3].timed_samples_per_leg` | 1808 | B1 每腿 timed 样本 20 → 60 |
| 4 | replace | `performance.gates.concurrency_x1` | 1814 | 目标改 `X1S.c8-sustained`；rule 增 p95 CI 1.35、p50 ≤1.10/CI 1.20、slow_rate 带 >1.20 无上界（灾难闸 >1.50 且 p<0.01）；新增 gate/ci sample set、merged 一致性、MDE、`not_proven_reasons` |
| 5 | replace | `performance.gates.soak` | 1902 | 新增 E1/E2/E3 定义（客户端请求序窗口）；记录级分类先行；pacing 收紧（不得调块间隔）；F/C ≥0.90 |
| 6 | replace | `performance.gates.non_inferiority_latency` | 1952 | 改为 `rule_dispatch`：F1/L1 → `rule_f1_l1`（tm10 ≤1.10、CI ≤1.20）；B1 → `rule_b1`（tm10/p50/p75/tail，4 腿 ×60=240/臂） |
| 7 | add | `performance.statistics.percentile` | 2020 | 分位数唯一实现：线性插值 |
| 8 | add | `performance.statistics.bootstrap` | 2026 | cluster bootstrap：2,000 次、seed 20261108、按腿重采样、2.5/97.5 |
| 9 | replace | `performance.statistics.sample_count_check` | 2037 | `x`→`×`（4 处）；B1 4×60=240；数值不变 |
| 10 | replace | `performance.statistics.primary_statistic` | 2043 | 明确 tm10 回落规则的作用域（合并样本 <20 才用 median）；r84 门禁场景不触发 |
| 11 | replace | `performance.statistics.reported` | 2049 | 报告清单 8 → 12 项 |
| 12 | replace | `revision_4.numeric_authority.sample_sizes` | 2068 | B1 20→60；新增 X1S 四个样本量字段（4 腿/轮、3,200 timed、16 块、4,000 记录） |
| 13 | add | `revision_3.numeric_authority.sample_sizes_superseded_by` | 2088 | 历史记录指针：`revision_4…` 是 r84 唯一权威 |
| 14 | add | `performance.gate0_x1_instrument` | 2094 | Gate 0-X1 三项检查（repeat ≤0.10、stall ≤0.35、idle_gap ≤5.0s）+ removed `cold` |
| 15 | add | `performance.statistics_v84` | 2131 | 样本集规则、CI 方法、percentile、legacy_mode_note、6 个 NP 原因/优先级/闭集、per-round、shared leg group、MDE 披露 |
| 16 | add | `performance.void_conditions_v84` | 2204 | 新增 V11（X1S 8 字段 schema）/ V12（腿账本/二进制锚）两条 void |
| 17 | add | `performance.instrument_conditions_v84` | 2225 | 新增 V10（仪器不合格）；不是 void，不得据此重跑 |
| 18 | add | `performance.preregistration_v84` | 2241 | 6 个规范来源、rule_1…rule_8、freeze.txt 两段式、自哈希豁免 |
| 19 | add | `performance.thresholds` | 2272 | 40 项阈值表（附录 C 字面量） |
| 20 | add | `performance.conclusion_ceiling_display` | 2319 | CC-1…CC-6 文本、norm/拼接、block sha256 `0c35cbd9…`、1,335 B、首页 120 行、标记块、报告文件名 |
| 21 | replace | `performance.verdict_rules.NOT_PROVEN` | 2383 | r84 中 NOT_PROVEN 一律不得合入（取消 R83 协调者批准通道） |
| 22 | replace | `performance.verdict_rules.NOT_PROVEN_triggers` | 2389 | 5 → 8 条，逐条带 NP-ID |
| 23 | add | `performance.verdict_rules_addendum_v84` | 2404 | 5 条追加触发器、retest 并集、合并策略覆盖、carry-over 前置条件/披露、二进制身份协议 |
| 24 | replace | `performance.scenario_sample_size_note` | 2423 | 说明 X1 50/级是冻结前决定 + r84 的 X1S/B1 调整 |
| 25 | replace | `verdict.round_rules[6]` | 2429 | `UNVERIFIED + performance=PASS ⇒ round=NOT_PROVEN`；NOT_PROVEN 不得合入 |
| 26 | add | `verdict.merge_policy_override_v84` | 2435 | round 层覆盖：任何 NOT_PROVEN 一律不得合入；白名单 `superseded_paths` |

**op 计数**：26 = 13 replace + 13 add + 0 delete。所有 path 解析成功；无跳过、无回退。

---

## 5. 阈值表（40 项）与一致性结论

### 5.1 40 项阈值（合并后 `performance.thresholds`）

| # | 名称 | 值 |
|---:|---|---:|
| 1 | `x1_throughput_floor` | 0.9 |
| 2 | `x1_ci_lower` | 0.8 |
| 3 | `x1_p95_ceiling` | 1.1 |
| 4 | `x1_p95_ci_upper` | 1.35 |
| 5 | `x1_p95_hard_fail` | 1.3 |
| 6 | `x1_p50_ceiling` | 1.1 |
| 7 | `x1_p50_ci_upper` | 1.2 |
| 8 | `x1_slow_rate_ratio` | 1.2 |
| 9 | `x1_slow_rate_fail` | 1.5 |
| 10 | `x1_slow_rate_alpha` | 0.01 |
| 11 | `soak_decay_floor` | 0.9 |
| 12 | `soak_fc_floor` | 0.9 |
| 13 | `b1_tm10_ceiling` | 1.1 |
| 14 | `b1_ci_upper` | 1.2 |
| 15 | `b1_p50_ceiling` | 1.1 |
| 16 | `b1_p50_ci_upper` | 1.2 |
| 17 | `b1_p75_ceiling` | 1.1 |
| 18 | `b1_p50_hard_fail` | 1.3 |
| 19 | `b1_tail_delta_pp` | 5.0 |
| 20 | `b1_tail_alpha` | 0.05 |
| 21 | `b1_tail_absolute_ms` | 4.0 |
| 22 | `gate0_repeat` | 0.1 |
| 23 | `gate0_stall` | 0.35 |
| 24 | `gate0_idle_gap_max_seconds` | 5.0 |
| 25 | `x1s_clients` | 8 |
| 26 | `x1s_timed_requests_per_leg` | 3200 |
| 27 | `x1s_timed_blocks_per_leg` | 16 |
| 28 | `x1s_records_per_leg` | 4000 |
| 29 | `x1s_legs_per_arm_per_round` | 4 |
| 30 | `b1_samples_per_leg` | 60 |
| 31 | `b1_legs_per_arm_per_round` | 4 |
| 32 | `f1_l1_tm_ratio` | 1.1 |
| 33 | `f1_l1_ci_upper` | 1.2 |
| 34 | `h1_tm_ratio` | 1.1 |
| 35 | `h1_ci_upper` | 1.25 |
| 36 | `w1_platform_ratio` | 1.1 |
| 37 | `w1_platform_ci_upper` | 1.3 |
| 38 | `w1_total_ratio` | 1.15 |
| 39 | `retention_floor` | 0.9 |
| 40 | `retention_band` | 0.1 |

规范化 sha256（`json.dumps(sort_keys=True, separators=(',',':'))`）：
`bd1df483f805c4baa7c8cffd51b874e8a42d2ccafb23669b304ddd85a67555a3`。

### 5.2 与 R83 / 附录 C 的一致性（引用审计 H7）

1. **R83 没有 `performance.thresholds` 表**：40 项表由 op19 新加。因此不存在「r84 放宽了
   R83 的阈值表」的可能——没有 R83 阈值表可放宽。
2. **40/40 与附录 C 的 thresholds 块逐项相等**（审计 H7b：`40/40 values equal the appendix-C block: True`；
   本冻结的规范化 sha256 也由合并树独立算出，见 §5.1）。
3. **数值阈值变化：NONE**（审计 H7b：`numeric threshold changes: NONE (40/40 identical)`）。
   A03 的检查器契约明确禁止从合并后的 root 取值（否则退化为 `x == x` 恒真式）；
   合法来源只有附录 C 块或「R83 + 26 op 重放」。
4. **门级红线字面量未变**（审计 H7c）：
   - `concurrency_x1.rule`：`>= 0.90`、`>= 0.80`、`<= 1.10`、`<= 1.35` 四处全部保留；
   - `soak.rule`：`>= 0.90` 保留；
   - `soak.pacing_rule`：相对 R83 **收紧**（v5 报告项 E8；不允许为规避 429 调整块间隔），
     不是放宽；
   - `soak.pass_function`、`verdict_rules.retest_rule`、`fail_conditions`、`void_conditions`、
     `retention` 与 R83 **逐字相同**。
5. **网格核验**（审计 H7d）：对 `(slow_ratio, p)` 的 501,501 对格点逐一比较旧带与新带：
   - **放宽（old-true / new-false）= 0**；
   - **收紧（old-false / new-true）= 297,300**；
   - 两者皆触发 = 64,061。
   结论：v6 的 slow_rate 带**只收紧、不放宽**。
6. **deleted 6 全部在 `performance.scenarios[5]`**：旧 `X1.concurrency` 对象被整块替换为
   `X1L.ladder`；替换后的场景 `report_only=true`、`primary=false`、`gate_owner=X1S.c8-sustained`，
   **不承担任何门**。c8 的门由 `X1S.c8-sustained` 承担（见 §6.2）。
7. **B1 的 tm10 被保留**（`why_keep_tm10`）：删掉 tm10 只留 p50/p75/tail 会构成实质放宽，
   因此 tm10 ≤1.10 + CI ≤1.20 仍是硬条款；p50/p75/tail 是新增约束。

---

## 6. 性能计划快照（从合并后 `criteria.json` 的 `performance` 段摘出）

> 本节是 checker 与测量阶段的直接输入。所有 path 均相对 `criteria.json` 根。
> 若本节与 `criteria.json` 冲突，以 `criteria.json` 为准。

### 6.1 场景清单（`performance.scenarios`，9 个）

| # | id | protocol | arms | 腿序 R1 / R2（条数） | 每腿 timed 样本 | primary | 备注 |
|---:|---|---|---|---|---:|---|---|
| 0 | `F1.select-1` | json-pipeline | A,C,F | 6 / 6 | 125 | true | 主门 `non_inferiority_latency`（rule_f1_l1） |
| 1 | `F1.select-1` | protobuf-pipeline | A,C,F | 6 / 6 | 125 | true | 同上；另参与 retention（A/C/F） |
| 2 | `L1.list-20` | json-pipeline | C,F | 4 / 4 | 125 | true | 同上 |
| 3 | `B1.batch-20` | json-pipeline | C,F | 4 / 4 | 60 | true | 主门 `non_inferiority_latency`（rule_b1）；⚠ 见 F-O1 |
| 4 | `H1.content-20mb` | json-cursor | C,F | 4 / 4 | 20 | false | `primary=false` 只表示不承担主结论，仍受 `non_inferiority_h1` 门禁 |
| 5 | `X1L.ladder` | json-pipeline | C,F | 2 / 2 | —（levels 1/4/8/16 × 50 请求；`records_per_leg=204`） | false | **report_only=true**；`gate_owner=X1S.c8-sustained`；c1/c4/c16 只报告 |
| 6 | `W1.insert` | json-pipeline | C,F | 4 / 4 | 20 | true | 主门 `write_w1`（平台侧 `duration_ms − query_ms`） |
| 7 | `SOAK.c8` | json-pipeline | C,F | 4 / 4 | —（8 客户端 × 500 请求/腿；100 预热 + 400 计时） | true | **R83 遗留对象**；`gates.soak.scenario` 指向 `X1S.c8-sustained`；⚠ 见 F-O2 |
| 8 | `X1S.c8-sustained` | json-pipeline | C,F | 8 / 8 | —（见下） | true | 与 `concurrency_x1` + `soak` 共用 16 条腿 |

**每腿 warmup / 样本数**：

- `F1` / `L1` / `B1` / `H1` / `W1`：`performance.scenarios[*].timed_samples_per_leg` = 125 / 125 /
  60 / 20 / 20。这 5 个场景的 **warmup 数不在 `performance.scenarios` 中冻结**；R83 协议使用
  `--warmup 0` + 协议第 5 步单独预热（不计入样本）。r84 的 `protocol.md` 必须在首条腿之前
  把 warmup 口径写死；本冻结不擅自补值。
- `X1L.ladder`：`levels=[1,4,8,16]`，`requests_per_level=50`，`inter_level_seconds=2.0`，
  `records_per_leg=204`（4 个 level 的 50 请求 + 每级校准/收尾记录），`report_only=true`。
- `SOAK.c8`：`clients=8`，`requests_per_leg=500`，`warmup_requests_per_client=100`，
  `timed_requests_per_client=400`，`inter_block_seconds=1.2`。**该对象不是 r84 的门场景**
  （`gates.soak.scenario` 指向 `X1S.c8-sustained`）；若 campaign 仍遍历 9 个 scenario 并为其
  单独跑腿，会额外产生 8 条腿，必须在首条腿之前裁决（F-O2）。
- `X1S.c8-sustained`：`clients=8`，`requests_per_client=500`，
  `warmup_requests_per_client=100`，`timed_requests_per_client=400`，
  `per_client_block=25`，`requests_per_block=200`，`total_blocks=20`，
  `warmup_blocks=4`，`timed_blocks=16`，`inter_block_seconds=1.2`，
  `initial_refill_seconds=1.5`，`calibration_requests=8`，`records_per_leg=4000`，
  `requests_per_leg_timed=3200`，`legs_per_arm_per_round=4`，`legs_total=16`。
  `arms=["C","F"]`；R1 腿序 `[C,F,F,C,C,F,F,C]`，R2 腿序 `[F,C,C,F,F,C,C,F]`。
  `driver = docs/performance-review/2026-11-05-r72-deferred-close-default-ab/sustained_c8_driver.py`。

**腿数（按 `legs_order_round*`）**：F1 json 12、F1 pb 12、L1 8、B1 8、H1 8、X1L 4、W1 8、
SOAK 8、X1S 16，合计 **84**（若 SOAK.c8 不单独跑、且 B1 按 `legs_order` 只跑 8 条）。
delta §9 的「完整版 84」把 B1 记为 16 条（4 腿/臂/轮 × 2 臂 × 2 轮），与 `legs_order` 的
8 条冲突——这是 F-O1；「最小版 36」= X1S 16 + X1L 4 + B1 16，同样依赖 B1=16。
**在 F-O1 裁决前，不得宣称腿数已冻结为 36 或 84。**

### 6.2 门（`performance.gates`）

#### 6.2.1 `non_inferiority_latency`

- `applies_to`：`F1 json-pipeline`、`F1 protobuf-pipeline`、`L1.list-20`、`B1.batch-20 json`。
- `rule_dispatch`（键集必须与 `applies_to` 逐项相等）：
  - `F1 json-pipeline` / `F1 protobuf-pipeline` / `L1.list-20` → `rule_f1_l1`；
  - `B1.batch-20 json` → `rule_b1`。
- `rule_f1_l1`：`trimmed_mean(F)/trimmed_mean(C) <= 1.10` 且 cluster-bootstrap 95% CI 上界
  `<= 1.20`。
- `rule_b1`：
  - 样本集：该轮该臂 4 条腿 × 60 = **240** 条 `phase=="timed"` 的 `duration_ms`
    （⚠ 与场景 `legs_order` 的 2 腿/臂/轮冲突，见 F-O1）。
  - tm10：合并 240 个样本，去掉两端各 `floor(0.10×240)=24`，取中间 192 个的算术平均。
  - 同时满足：(a) `tm10(F)/tm10(C) <= 1.10` 且 4 腿 cluster-bootstrap 95% CI 上界 `<= 1.20`；
    (b) `p50` 比 `<= 1.10` 且 CI 上界 `<= 1.20`；(c) `p75` 比 `<= 1.10`；
    (d) 不满足「`tail_rate(F)-tail_rate(C) >= +5pp` 且单侧 Fisher `p < 0.05`」。
  - `tail_rate = #{duration_ms > 4.0} / n`；`report_only`：p95、p99、core_mean(≤4.0ms)、
    逐腿 tail_rate、逐腿 p50/p75/tm10。
  - FAIL 条款：B1-F1 tm10 >1.10；B1-F2 p50 >1.10；B1-F3 p75 >1.10；B1-F4 tail delta ≥+5pp 且
    p<0.05；B1-F5 p50 >1.30（显式冗余）。
- `per_round`：两轮的比值都必须满足各自规则的固定边距条款；两轮同向只作报告。

#### 6.2.2 `non_inferiority_h1`

- `applies_to`：`H1.content-20mb json-cursor`。
- `rule`：`trimmed_mean(F)/trimmed_mean(C) ≤ 1.10` 且 cluster-bootstrap 95% CI 上界 `≤ 1.25`
  （每腿 20 个 timed 样本、每臂每轮 2 腿共 40 个样本）。
- `pass_function`：两轮都满足才 PASS。

#### 6.2.3 `concurrency_x1`（c8，场景 `X1S.c8-sustained`）

- 主统计量：`R_round = tp_arm(F)/tp_arm(C)`，`tp_arm = Σ(block.requests) / Σ(block.wall_ms/1000)`，
  只用 `warmup=false` 的计时块。
- PASS 条件：两轮 `R_round >= 0.90`；吞吐的 4 腿 cluster-bootstrap 95% CI 下界 `>= 0.80`；
  `p95` 比 `<= 1.10` 且其 4 腿 CI 上界 `<= 1.35`；`p95` 比 `> 1.10` **无条件 FAIL**；
  `p50` 比 `<= 1.10` 且 CI 上界 `<= 1.20`；`slow_rate` 比 `<= 1.20` 通过；
  `> 1.50` 且单侧 Fisher `p < 0.01` 判 FAIL（灾难闸，B4 先于归约）；
  **其余 `slow_rate` 比 `> 1.20`（含 `> 1.50` 但 `p >= 0.01`）一律 `NOT_PROVEN(NP-TAIL)`，
  该带没有上界**。
- `slow_rate(leg) = #{duration_ns > 4*p50(leg)}/3200`；臂值 = `Σ计数 / 12800`；比 = F/C。
- `gate_sample_set`：该轮该臂 4 腿全部计时记录（12,800 条 `duration_ns`）与 64 个计时块；
  `ci_sample_set` 同集合（重采样单位 = 腿）；两轮 8 腿只用于 merged 一致性断言。
- `merged_statistic`：`R_merged = tp_arm(F,8)/tp_arm(C,8)`，
  恒等式 `R_merged = Σ w_i R_i / Σ w_i`，`w_i = tp_C,i*T_i > 0`。
- `not_proven_reasons`：`{NP-VOID, NP-INSTRUMENT, NP-NOT-RUN, NP-TAIL, NP-EFFICACY}`。
- c1/c4/c16 只报告（`X1L.ladder`）。
- 若某腿出现 429 或任何配额拒绝：该腿 void，按 `retest_rule` 重跑（`void_conditions[1]`）；
  Gate 0-X1 或 V10 判仪器不合格时本门与 soak 同时 `NOT_PROVEN(NP-INSTRUMENT)`。

#### 6.2.4 `soak`（场景 `X1S.c8-sustained`，与 `concurrency_x1` 共用 16 腿）

- `gate_sample_set`：该轮该臂 4 腿 × 8 客户端 × 400 条计时记录（`duration_ns`），按
  `(block, offset)` 的客户端请求序切窗。
- `window_definition`：`first_window` = 每客户端第 1–80 条计时请求（400×20%，精确整除）；
  `last_window` = 每客户端第 321–400 条；**禁止 floor/ceil 块数取整进入 E1/E2**；
  E3 按 R83 原口径使用每腿前 3 / 后 3 个计时块（该取整只用于 E3）。
- `estimators`：
  - `E1 = sum(全腿全客户端 first80.duration_ns) / sum(全腿全客户端 last80.duration_ns)`；
  - `E2 = mean over legs of (sum(first80.duration_ns)/sum(last80.duration_ns))`；
  - `E3 = mean(最后 3 个计时块 throughput_qps，跨 4 腿共 12 块，块等权) /
    mean(最前 3 个计时块 throughput_qps，跨 4 腿共 12 块，块等权)`。
  - 三者都是「越大越好」。
- PASS：两轮中每一轮的 `E1/E2/E3 >= 0.90`，且两轮每轮 `R_round(F/C) >= 0.90`；
  记录级分类先行（任一 fail 记录 ⇒ 该腿 FAIL 且不可重跑；任一 void 记录 ⇒ 该腿 void 并重跑）。
- `not_proven_reasons`：`{NP-VOID, NP-INSTRUMENT, NP-NOT-RUN}`（本门无 CI、无尾部门，
  不产生 NP-EFFICACY / NP-TAIL）。
- `pacing_rule`：**收紧**。冻结 pacing = 8 客户端 × 500 请求/腿、100 预热 + 400 计时、
  块间 1.2 s；样本量、并发数、轮次、块间隔四者一律不得调整；429 只能使该腿 void 并按
  `retest_rule` 用同参数重跑；反复 429 至上限 ⇒ `NP-VOID`。

#### 6.2.5 `write_w1`

- `rule`：平台侧耗时对比（`duration_ms − query_ms`）的 trimmed mean 比 `≤ 1.10` 且
  CI 上界 `≤ 1.30`；总耗时比 `≤ 1.15`（点估计）。
- `note`：W1 的 `query_ms` 会跨轮阶跃（R65 记录 9–11ms → 16–20ms），因此主判据用平台侧差值，
  总比只作点估计门槛。

#### 6.2.6 `retention`

- `formula`：`retained = (tm(A) − tm(F)) / (tm(A) − tm(C))`。
- `applies_to`：`F1 json-pipeline`、`F1 protobuf-pipeline`。
- `require`：`retained ≥ 0.90`，且 `F ≤ C + 0.10 × (A − C)`。
- 若 `(A − C) < 0.05 ms`：retention 不可评估 ⇒ 改判 `F ≤ C + 0.01 ms`，并写明 `(A − C)`。
- 若 `(A − C) < 0`：直接报告 `(A − C)` 与 `(F − C)` 的毫秒值，判该项 `NOT_PROVEN`
  （不得改写成通过）。

### 6.3 判决规则（`performance.verdict_rules`）

**三态**：

- `PASS`：所有硬门槛（`non_inferiority_latency` / `non_inferiority_h1` / `concurrency_x1` /
  `soak` / `write_w1` / `retention`）通过，且 correctness 也 PASS。
- `FAIL`：任一硬门槛未通过（含点估计超阈值、soak 退化、retention 未达、重跑后仍出现 void 条件）。
- `NOT_PROVEN`：点估计通过但 CI 上界超阈值（功效不足）；或 merged 一致性不成立；
  或尾部统计量落在无结论带；或仪器不合格/采集缺失；或从未开跑。
  **NOT_PROVEN 不得表述为 PASS，r84 中一律不得合入**（R83 的协调者批准通道不适用，
  由 `verdict.merge_policy_override_v84` 在 round 层一并封住）。

**`NOT_PROVEN_triggers`（8 条，逐字）**：

1. 任一硬门槛的 CI 上界超阈值而点估计通过 => `NOT_PROVEN(NP-EFFICACY)`；
2. 同一 `(scenario, arm, round)` 槽位作废达到重跑上限 2 次 => `NOT_PROVEN(NP-VOID)`；
3. retention 因 `(A − C) < 0` 不可评估 => `NOT_PROVEN(NP-EFFICACY)`（分母为负，retained 无定义）；
4. 关键指标采集缺失（W1 的 `query_ms`、SOAK 的分块吞吐、X1 的 qps、X1S 的 `duration_ns`）
   => `NOT_PROVEN(NP-INSTRUMENT)`；
5. performance 从未开跑（construction probe 失败或 R83 意义的 Gate 0 未全 PASS）
   => `NOT_PROVEN(NP-NOT-RUN)`，reason 双写 `{construction_failed, not_run}`；
6. Gate 0-X1 不合格或 V10 成立 => `NOT_PROVEN(NP-INSTRUMENT)`（X1 与 soak 同时）；
7. `slow_rate` 比 `> 1.20`（含 `> 1.50` 但 `p >= 0.01`；`> 1.50` 且 `p < 0.01` 先由 X1-F5 判 FAIL）
   或 B1 尾率差 `>= +5pp` 但 `p >= 0.05` => `NOT_PROVEN(NP-TAIL)`；
8. 报告首页不满足 `conclusion_ceiling_display` => `NOT_PROVEN(NP-REPORTING)`
   （不覆盖已成立的 FAIL）。

**NP-TAIL 带（v6 的实质变化）**：`slow_rate` 比 `<= 1.20` 通过；`> 1.50` 且单侧 Fisher
`p < 0.01` 判 FAIL；**其余 `> 1.20`（含 `> 1.50` 但 `p >= 0.01`）一律 NP-TAIL，没有上界**。
即：旧版的 `(1.20,1.50]` 上界被删除，改为「>1.20 全部 NP-TAIL，除非灾难闸触发」。
审计 H7d 的 501,501 对网格核验：放宽 0 / 收紧 297,300。

**`retest_rule`（逐字摘要）**：补跑**只**用于 `performance.void_conditions` 列出的条件
（`session_moved=[0]`；429/配额拒绝=`[1]`；launcher-stop=`[2]`；fixture=`[3]`；响应字节=`[4]`；
二进制/launcher sha=`[5]`；卷或端口=`[6]`；观测器误开=`[7]`；worker environ=`[8]`）。
**5xx / `outcome_unknown` / 503 / `audit_unavailable` 在 `performance.fail_conditions[0]`，
审计链不连续在 `performance.fail_conditions[1]`，两者都是 FAIL、不是 void**，不得靠补跑洗掉。
同一槽位最多 2 次重跑（共 3 次尝试）；第 3 次仍作废 → 该场景判 `NOT_PROVEN`（`void_exhausted`）。
补跑必须同参数、同顺序、新栈新卷；作废腿的原始数据全部保留。**性能数值不达阈值不得通过补跑重判**。

**r84 追加（`performance.verdict_rules_addendum_v84`）**：

- void 集合 = `performance.void_conditions`（R83 的 9 条，逐字不动）∪
  `performance.void_conditions_v84`（V11、V12）。V11/V12 可重跑，索引在各自数组内为 `[0]/[1]`。
- V10 在 `performance.instrument_conditions_v84`，**不是 void**，不得据此重跑；命中 V10 只产生
  `NOT_PROVEN(NP-INSTRUMENT)`。
- `merge_policy_override`：r84 中任何 `NOT_PROVEN` 一律不得合入（覆盖 R83 的协调者批准通道）。
- `carry_over_precondition`：`retention` / `write_w1` / `non_inferiority_h1` / F1 / L1 允许沿用
  R83 实测，但必须同时满足：平台 base/cand 与 worker base/cand 四个 sha256 与 R83 完全一致、
  fixture sha256 一致、宿主 uname 一致。任一不一致 ⇒ 该门必须在 r84 重测（完整版），不得沿用。
- `carry_over_disclosure`：沿用项必须写 `carried over from R83, criteria unchanged, binaries identical`
  并列出四个 sha256；不得与 r84 新测项混在同一张「本轮结果」表里。
- `binary_identity_protocol`：固定 `GOFLAGS=-trimpath`、`-buildvcs=false`、`CGO_ENABLED=0`、
  同一 Go 工具链；记录 `go version -m` 的 `path/main.version/vcs.revision/vcs.modified`；
  **四个 sha256 的比对是沿用的唯一开关**，`go version -m` 只作血缘披露。

### 6.4 统计与样本集（`performance.statistics` / `statistics_v84`）

- `primary_statistic`：10% trimmed mean（去掉最高/最低各 10% 后取均值）。回落规则只适用于
  「某（场景,臂,轮）的合并 timed 样本数 < 20」的格，改用 median 并在报告注明；r84 门禁场景
  都不触发（F1/L1=250、B1=240、W1=40、H1=40、X1S/soak=4×3,200、X1L=50/级）。
- `sample_count_check`（合并后的完整文本，逐字见 `criteria.json`）：
  `F1 每臂 500 个 timed 样本（2 轮 × 2 leg × 125）。H1 每臂每轮 40 个（2 leg × 20，revision 3
  由 5 上调到 20）。**B1 每臂每轮 4 leg × 60 = 240 个 timed 样本**（r84 由 20 上调到 60）；
  **X1S 每腿 4,000 条记录、其中计时 3,200 条、16 个计时块**。R67 已证明 <5ms 场景不能用腿中位数
  做验收；主统计量用合并样本的 trimmed mean，CI 用 cluster bootstrap 反映 leg 的不确定度。`
- `percentile` / `statistics_v84.percentile_definition`：线性插值
  `pos=(n-1)*q; lo=floor(pos); hi=min(lo+1,n-1); frac=pos-lo;
  result=sorted[lo]*(1-frac)+sorted[hi]*frac`。r84 的判定、报告与复算只允许这一实现。
- `bootstrap`：2,000 次、seed `20261108`、按腿有放回重采样、2.5/97.5 百分位；
  **禁止样本级重采样**。
- `statistics_v84.version`：`r84-stats-v6`。
- `sample_set_rule`：每个门禁统计量必须声明 `gate_sample_set`；点估计、CI、逐腿明细三者使用
  同一个 `gate_sample_set`；禁止跨并发级、跨轮池化（仅 `concurrency_x1` 的 merged 一致性断言
  允许）。字段名白名单 = `{gate_sample_set, ci_sample_set}`；出现 `sample_set` 或任何未列入
  白名单的变体 ⇒ checker 报错（不是判 NOT_PROVEN）。
- `ci_sample_set_rule`：每个 CI 必须带 `ci_sample_set`；与 `gate_sample_set` 不同且该门未明写
  允许合并时，该 CI 无效，只能用于披露，该门记 `NOT_PROVEN(NP-EFFICACY)`。
- `reason_priority`：`NP-REPORTING` → `NP-VOID` → `NP-INSTRUMENT` → `NP-NOT-RUN` →
  `NP-TAIL` → `NP-EFFICACY`；任何位置出现多个原因时取优先级最小元，禁止按条款枚举顺序或
  if/elif 顺序派发。
- `gate_reason_closure`：
  - `concurrency_x1` / `non_inferiority_latency`：`{NP-VOID, NP-INSTRUMENT, NP-NOT-RUN, NP-TAIL, NP-EFFICACY}`；
  - `soak`：`{NP-VOID, NP-INSTRUMENT, NP-NOT-RUN}`。
- `per_round`：两轮都必须 PASS 才允许该门 PASS；任一轮 FAIL 即该门 FAIL；任一轮待重跑即门
  待重跑；其余 NOT_PROVEN（原因按 `reason_reduction`）。
- `shared_leg_group`：`X1S.c8-sustained` 的 16 条腿同时服务 `concurrency_x1` 与 `soak`；
  两门各自独立计算 NOT_PROVEN；报告不得把同一批 0 错误当作两条独立证据；某腿 void 时两门
  同时损失该腿；若某轮 `instrument_limited`，两门同时记 `NP-INSTRUMENT`。
- `legacy_mode_note`：`nearest-rank` 只允许出现在 `performance.statistics_v84.legacy_mode_note`
  一处；checker 的 `--legacy-r83` 只读模式复刻 R83 harness 的 `nearest-rank(ceil)` 分位，
  仅用于 G7 回归钉，不进入 r84 判定路径，也不产生新阈值。

### 6.5 Gate 0-X1（`performance.gate0_x1_instrument`）

- `run`：C 臂、同一二进制、同一全新卷、连续 2 次 `X1S c8` 形状；目录
  `legs/_gate0-x1-run1|run2`；不计入门禁腿。
- `checks`：
  - `repeat`：`abs(ln(tp1/tp2)) <= 0.10`（`summary.blocks[warmup=false].{requests,wall_ms}`）；
  - `stall`：两次运行 `slow_rate` 都 `<= 0.35`（`raw.duration_ns`）；
  - `idle_gap`：`block_gap_seconds <= 5.0` 且 `initial_refill_seconds <= 5.0` 且
    `calibration.requests == concurrency` 且 `calibration.failures == 0`。
- `removed_checks: cold`（`connection_reused` 字段不存在于 sustained_c8_driver 与 R83 8 条 soak raw；
  仪器无法验证连接复用；`idle_gap` 只是必要条件）。
- `why_0.35`：0.35 = 2.13 × R83 8 腿 slow_rate 实测最大值 0.1641（范围 0.1369–0.1641）。
- `on_failure`：记 `NP-INSTRUMENT`，保留两次运行数据，报告写实测值；不得重跑到通过；
  重跑上限 2 次。
- `asymmetry_note`：三条 check 只作用于 C 臂，只会推向 NOT_PROVEN，且在阶段 B 的 B5 求值，
  不能覆盖已成立的 FAIL。

### 6.6 结论上限（`performance.conclusion_ceiling_display`）

- 6 项 CC-1…CC-6，`version="r84-cc-v4"`；`normalization` = 折叠连续空白 + strip + 末尾 LF；
  `concat` = 6 段 `norm(text)` 按顺序直接连接，无分隔符。
- `block_sha256 = 0c35cbd98c2d79cdfdbbacb9b6cda00e434a9ce4667b3abd1027c6f50071873d`，
  `block_bytes = 1335`（本冻结独立复算命中；6 个 `normalized_sha256` 也逐项命中）。
- `first_screen_max_lines = 120`；报告首页必须在前 120 行内包含
  `<!-- r84-conclusion-ceiling:begin -->` … `<!-- r84-conclusion-ceiling:end -->`，
  块内逐字为 6 项；缺失、次序错误或块哈希不符 ⇒ G8 + `NP-REPORTING`。

### 6.7 事前性（`performance.preregistration_v84`）

- `normative_sources`（六个规范文件）：`criteria.json`、`thresholds.json`、`protocol.md`、
  `gate0.md`、`adversarial.md`、`freeze.txt`。
- `rule_1`：阈值/样本量/统计量/判定函数的定义只允许出现在六个规范文件；
  `checks/thresholds.json` 是 `thresholds.json` 的逐字节副本（sha256 相等），只是加载入口，
  不是第七个规范来源。
- `rule_2a`：扫描全部文件；白名单仅六个规范文件 + `checks/thresholds.json`（字节相同）+
  `legs/*/raw.jsonl` + `legs/*/soak/raw.jsonl` + `legs/*/metrics.json` +
  `legs/*/summary.json` + `legs/*/soak/summary.json` + `legs/perf-results.json` +
  `legs/invariants.json` + `legs/environment.json`。
- `rule_2b`：`thresholds` 每个「名→值」全局唯一；任何文件为同名阈值给出不同数值 ⇒ FAIL。
- `rule_2c`：任何文件不得新定义阈值名或用散文重新解释既有阈值。
- `rule_3a`：每条腿开测时写入 `leg.txt` 与 `meta.json`：`criteria_sha256`、`criteria_commit`、
  `freeze_tree`、`protocol_sha256`、`freeze_tag_object`（或 `absent`）；五条恒定，不符 ⇒ V12。
- `rule_3b`：每条腿结束后、下一条腿开测前，向 `legs/LEDGER.jsonl` 追加一行并 commit
  （只改该文件）；该行必须含 `leg_id`、`start_utc`、`end_utc`、`raw_sha256`、
  `soak_raw_sha256`（若存在）；断言每 `leg_id` 唯一 commit、committer time 落在
  `[end_utc, next start_utc)`、ledger `start_utc` 严格单调、`raw_sha256` 与实测一致；
  禁止一次 commit 覆盖多条腿；最后一腿的时间窗右端取 campaign 收尾 commit 的 committer time。
- `rule_3c`：可选第三方锚（指向 `freeze_commit` 的 annotated tag 或远端 CI run id）；
  都不可得时 `freeze.txt` 写 `third_party_anchor=absent`，报告首页复述（披露，不判 FAIL）。
- `rule_4`：`git merge-base --is-ancestor <freeze_commit> <evidence_head>` 必须成立；
  追加证据 commit 不影响本断言。
- `rule_5`：`min(start_utc) >= freeze_commit committer time + 1 s`；
  `freeze.txt.frozen_at_utc <= min(start_utc)`；差值 < 5 s 时报告写出实际值。
- `rule_6`：两个独立实现：`checks/check.py`（主）与 `checks/second_impl.py`
  （冻结在 `freeze.txt` 的 sha256，只实现 4 阶段与记录分类）；有 CI 的门差异 > CI 宽度/10 ⇒
  `NP-EFFICACY`；无 CI 的门相对差 > 1e-6 或 Fisher p 落在 alpha 两侧不同侧 ⇒ `NP-EFFICACY`；
  两个实现的标签不一致 ⇒ checker 报错（不得择一采信）。
- `rule_7`：5 个内容文件（`criteria.json` / `thresholds.json` / `protocol.md` / `gate0.md` /
  `adversarial.md`）的 sha256 必须与 `freeze.txt` 一致；ancestry 必须成立；若 tag 存在其对象
  sha 必须恒定；任一不成立 ⇒ 该腿 void 且该轮不得 PASS。不得以远端分支 tip 变化作为 void 条件。
- `rule_8`：每腿 commit message 必须匹配冻结正则
  `^r84-leg: leg_id=(?P<leg>[a-z0-9-]+) scenario=(?P<sc>[A-Za-z0-9._-]+) arm=(?P<arm>[ACF]) round=(?P<r>[12]) index=(?P<i>[1-4]) criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40})$`；
  收尾 commit 必须匹配
  `^r84-campaign: criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40}) legs=(?P<n>[0-9]+)$`。
- `freeze_txt_two_sections`：`freeze.txt` 必须分「判据冻结」（5 个内容文件的 sha256/lines/bytes +
  `freeze_commit`）与「证据提交」（`evidence_head` 与逐腿 commit 链，允许冻结后追加）两段；
  `rule_7` 只对前一段求值。`freeze_txt_self_hash_exemption`：`freeze.txt` 不能包含自身 sha256。

### 6.8 资源、配额与二进制身份（`identity` / `revision_4.numeric_authority`）

| 项 | 冻结值 |
|---|---|
| 平台二进制 | `cd prototypes/v1/platform && GOOS=darwin GOARCH=arm64 CGO_ENABLED=1 go build -trimpath -buildvcs=false -o <out>/peri-platform-<side> ./cmd/peri-platform`；必须来自干净导出树（`git archive <commit>`），不得用 dirty worktree |
| worker 二进制 | `cargo build --release --locked --bin peri-loom-v1`（rustc 1.98.1；`ulimit -n 92160`） |
| worker 符号 | `NATIVE_LEASE_REVALIDATE` ≥1、`PERI_LEASE_REVALIDATE_INTERVAL_MS` ≥1、`lease_revalidation` ≥1 |
| 对照 worker | 只用于 G0-5，构建自 base `e7242ea0`；`strings` 必须输出 0 个 `lease_revalidation` / `PERI_LEASE_REVALIDATE_INTERVAL_MS` |
| 工具链 | Go `go1.27.3 darwin/arm64`；rustc `1.98.1`；宿主 macOS arm64 |
| launcher | `prototypes/v1/platform/dev.py`（候选提交 `e5607b14` 内版本）；必须用 `git show e5607b14:prototypes/v1/platform/dev.py` 导出的副本并记录 sha256 |
| fixture | `docs/performance-review/2026-11-04-r56-cursor-page-pipeline/fixture/seed_fixture.py`，sha256 `092c2ad78024084cc9364de6b7710276e2fd04a03a552cc61dd1699f86626210`；threads=201 / messages=8,625 / chars=20,177,069 / focus=8,625 / list_threads=40（39 普通 + focus） |
| 配额 | **平台默认值，不放宽**：`max_sessions=16`、`max_concurrent=100`、`requests_per_second=500`、`max_result_bytes=4,194,304`、`max_sql_bytes=65,536` |
| 耐久 | `audit_file_v1`（v1 耐久模式）；v2 `completion_journal` 的同一组测量不覆盖，记 `known_gap KG-12` |
| 硬不变量 | 每条腿开始/结束各核一次平台/worker 二进制 sha256；所有 cargo/launcher 调用 `ulimit -n 92160`；计时窗口内四个观测开关全关（`PERI_DIAG_SLOW`、`PERI_DIAG_RPC_LINK`、`PERI_DURABILITY_OBSERVER`、`--sql-open-observer`）；环境变量只由候选 `dev.py` 转发给 worker；不得用私改的 `dev.py` 副本 |

### 6.9 void / fail 条件

- `performance.void_conditions`（R83 的 9 条，逐字不动）：
  0 `session_moved`；1 429 / 任何配额拒绝（含 pipeline 内 `quota_exceeded`）；2 launcher-stop；
  3 fixture；4 响应字节；5 二进制/launcher sha；6 卷或端口；7 观测器误开；8 worker environ。
- `performance.void_conditions_v84`（新增 2 条）：
  - V11：X1S 8 字段记录 schema 不成立（`duration_ns/status/bytes/ok/error/worker/block/offset`）；
  - V12：腿账本 / 二进制锚 / `rule_3a` 五条恒定字段不成立。
- `performance.fail_conditions`（2 条，逐字）：
  - `[0]`：5xx / `outcome_unknown` / 503 / `audit_unavailable`；
  - `[1]`：审计链不连续。
  **两者都是 FAIL，不是 void，不得靠补跑洗掉。**
- `performance.instrument_conditions_v84`：V10（仪器不合格）⇒ `NP-INSTRUMENT`，不是 void。

### 6.10 腿数与沿用（必须在首条腿前裁决）

- 按 `legs_order_round*`：F1 json 12、F1 pb 12、L1 8、B1 8、H1 8、X1L 4、W1 8、SOAK 8、
  X1S 16 = **84**（若 SOAK 不单独跑）。
- delta §9：最小版 **36** = X1S 16 + X1L 4 + B1 16；完整版 **84** = 36 + F1 json 12 + F1 pb 12 +
  L1 8 + H1 8 + W1 8。两处都把 B1 记为 16 条（4 腿/臂/轮）。
- **冲突**：`performance.scenarios[3].legs_order_round1/2` 各只有 4 条（2 腿/臂/轮），
  与 `rule_b1.legs_per_arm_per_round=4`、`gate_sample_set` 的「4 腿×60=240」和 §9 的 B1=16 不一致。
  见 F-O1。裁决前不得宣称腿数已冻结为 36 或 84。
- 沿用条件：`retention` / `write_w1` / `non_inferiority_h1` / F1 / L1 只有在四个二进制 sha256 +
  fixture sha256 + 宿主 uname 全部与 R83 一致时才可沿用；否则走完整版重测。

---

## 7. R83 旧口径的 8 个数字（供 checker 的 `--legacy-r83` 复现）

**结论**：R83 目录里**有成组口径**。delta 文档 §10-G7 明确钉了 8 个数（另有第 9 个 B1 数），
它们都可以从 R83 的 `legs/**` 现算；本冻结已逐项复算命中。**注意两组数字使用不同的源字段**：

- X1 的 **qps** 用「档墙钟」`meta.json.x1_levels[level==8].harness_line.elapsed_ms`（整数 ms），
  不是逐请求 `duration_ms` 之和；
- X1 的 **p95** 用逐请求 `raw.jsonl` 的 `duration_ms` 合并后线性插值；
- soak 的 4 个数用 `soak/summary.json` 的 `blocks[].throughput_qps`（块等权）。

### 7.1 八个数字

| # | 数字 | 值 | 声明来源（R83 / v6） | 现算来源与算法 |
|---:|---|---:|---|---|
| 1 | soak k=3，C-r1 `last/first` | **0.8675** | `legs/perf-results.json:3130`；`legs/summary.md:115-116`；`round-r83-verdict.md:274` | `legs/soak-json-pipeline-C-r1-1/soak/summary.json` + `…C-r1-4/…`：每腿取 `warmup=false` 的 16 块；`mean(最后 3 块 throughput_qps，跨 2 腿 6 块) / mean(最前 3 块，同 6 块)` = 0.8675 |
| 2 | soak k=3，F-r1 `last/first` | **0.8913** | `legs/perf-results.json:3143`；`legs/summary.md:115`；`round-r83-verdict.md:274` | `legs/soak-json-pipeline-F-r1-2/soak/summary.json` + `…F-r1-3/…`：同上 = 0.8913（r1 `0.8913 < 0.90` ⇒ soak FAIL） |
| 3 | soak k=3，C-r2 `last/first` | **0.9124** | `legs/perf-results.json:3160`；`legs/summary.md:116`；`round-r83-verdict.md:274` | `legs/soak-json-pipeline-C-r2-2/…` + `…C-r2-3/…`：同上 = 0.9124 |
| 4 | soak k=3，F-r2 `last/first` | **0.9048** | `legs/perf-results.json:3173`；`legs/summary.md:116`；`round-r83-verdict.md:274` | `legs/soak-json-pipeline-F-r2-1/…` + `…F-r2-4/…`：同上 = 0.9048 |
| 5 | X1 c8 qps 比，r1 | **0.8302** | `legs/perf-results.json:3044`（`qps_ratio`）；`legs/summary.md:110`；`round-r83-verdict.md:185`；v6 G7 `r84-criteria-delta.md:1290` | `legs/x1-json-pipeline-C-r1-1|C-r1-4` 与 `F-r1-2|F-r1-3` 的 `meta.json`：`x1_levels[level==8].harness_line.elapsed_ms` 求和 = C 88.0 / F 106.0；`n=100`；qps=100/(sum_ms/1000) ⇒ C 1136.364 / F 943.396；比 = **0.8302** |
| 6 | X1 c8 qps 比，r2 | **1.5000** | `legs/perf-results.json:3109`（`qps_ratio: 1.5`）；`legs/summary.md:110`；`round-r83-verdict.md:187`；v6 G7 `:1290` | 同上：C 111.0 / F 74.0 ⇒ C 900.901 / F 1351.351；比 = **1.5000** |
| 7 | X1 c8 p95 比，r1 | **0.7573** | v6 G7 `r84-criteria-delta.md:1290`；审计 `out/i-stats.log` 复算 | `legs/x1-json-pipeline-{C,F}-r1-*/raw.jsonl`：`phase=="timed"` 且 `concurrency==8`，每臂两腿合并 n=100；线性插值 p95：C 39.6418 / F 30.0189；比 = **0.7573** |
| 8 | X1 c8 p95 比，r2 | **0.6877** | v6 G7 `:1290`；审计 `out/i-stats.log` 复算 | 同上：C 31.3381 / F 21.5522；比 = **0.6877** |

**关于 R83 自己声明的 p95**：`legs/perf-results.json:3037` / `:3102` 写的是 **0.7567 / 0.6872**，
来自 `summary.c8_p95`（`:2991,:3015,:3056,:3080`）；v6 G7 钉的是「c8 样本合并后线性插值」
**0.7573 / 0.6877**。两者差 0.0006 / 0.0005，是**分位实现差异**，不是数据变化。
`--legacy-r83` 必须按 G7 的线性插值读法，才能复现 0.7573 / 0.6877。

**关于 qps 的源字段（重要）**：G7 的 `qps = n_total / Σ(elapsed_ms/1000)` 中的 `elapsed_ms`
是**档墙钟**（`meta.json.x1_levels[level==8].harness_line.elapsed_ms`，整数 ms），不是逐请求
`duration_ms` 之和。若按逐请求时长求和，会得到 **0.8405 / 1.5844**（审计 `out/i-stats.log`
的复算），与 G7 钉的 0.8302 / 1.5000 不符。checker 的 legacy 模式必须用档墙钟读法；
本冻结把这一点记为 F-O4。

### 7.2 第 9 / 第 10 个数字（G7③，B1）

delta G7 原文说「上述 9 个数字」，第 9 个是 B1 r2 的 tm10：

- `B1 r2 tm10 = 1.0944`（点估计），`CI 上界 = 1.3255`（R83 自述 2,000 次、seed `20261108`）。
- 来源：`r84-criteria-delta.md:1290`（G7③）、`legs/perf-results.json` 的 B1 块、审计
  `verify-v6/out/i-stats.log`（点估计 1.094390；对原始 8 腿重采样得 CI `[0.5614, 1.9663]`，
  但两种读法的 CI 上界都 >1.20，故「B1 不得输出 PASS」的钉子可执行）。
- 本冻结的 8 数表**不含**这两个数；它们属于 G7③，单列于此，避免与 8 数口径混用。

### 7.3 复现命令（只读）

```bash
D=/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
# soak 4 个数：legs/soak-json-pipeline-{C,F}-r{1,2}-*/soak/summary.json
#   blocks[warmup=false] 前 3 / 后 3 的 throughput_qps，跨 2 腿 6 块等权
# X1 qps 2 个数：legs/x1-json-pipeline-{C,F}-r{1,2}-*/meta.json
#   x1_levels[level==8].harness_line.elapsed_ms 求和；n=100；qps=n/(sum_ms/1000)
# X1 p95 2 个数：legs/x1-json-pipeline-{C,F}-r{1,2}-*/raw.jsonl
#   phase=="timed" && concurrency==8；两腿合并 n=100；线性插值 p95
```

本冻结的复核结果：soak `0.8675 / 0.8913 / 0.9124 / 0.9048`；X1 qps `0.8302 / 1.5000`；
X1 p95 `0.7573 / 0.6877`（与 G7 逐位一致）。

---

## 8. 7 条报告项与非阻断结论

审计 `verify-v6/v6-audit.md` §3 的 7 条报告项全部为**非阻断**（`BLOCKING: 0`）。
逐条登记见 `v6-changelog-corrigendum.md`；本节只给索引与判断。

| ID | 主题 | 影响合并树叶子 | 影响阈值 | 影响断言表达式 | 依据位置 |
|---|---|---|---|---|---|
| R-A | changelog 把 op14 的副本称作「op01」 | 否 | 否 | 否 | `v6-changelog.md:24,32,206`；`r84-criteria-delta.md:2131,:2153` |
| R-B | changelog「增 62」vs 独立展平 388 | 否 | 否 | 否 | `v6-changelog.md:179`；`verify-v6/out/h7-redline.log` |
| R-C | 「R83 整段逐字节相同」措辞不精确 | 否 | 否 | 否 | `v6-changelog.md:69`；`verify-v6/out/e-r4-e3.log` |
| R-D | 「8 种顺序组合」实际 4 种 | 否 | 否 | 否 | `r84-criteria-delta.md:1149`；`verify-v6/out/c1-c2-a21.log` |
| R-E | 蒙特卡洛数字不可逐位复现 | 否 | 否 | 否 | `r84-criteria-delta.md:387-388,789,1896`；`out/i-mc.log`、`i-mc2.log`、`i-p95-se.log` |
| R-F | clause 101/22 计数约定未定义 | 否 | 否 | 否 | `r84-criteria-delta.md:155`；`out/h3-clauses.log` |
| R-G | 审计过程生成过两次 `__pycache__` | 否 | 否 | 否 | `v6-audit.md` §7；`out/snapshot-pre.txt` / `snapshot-post.txt` |

**非阻断结论**：

- 7 条全部落在 changelog / 自检台的表述、计数口径、蒙特卡洛模型披露与审计卫生；
  **没有一条**改变合并树的叶子值、40 项阈值表、§6.2 真值表或任何 `post_merge_assertions` 表达式。
- 三条硬门（A1/A2 6/0/0、B1 28/28、H9 `b92cc3f7…`）由审计独立复现，本冻结又用独立生成器
  复算了一遍（canonical `946d5e31…`、6 叶子、388/6/23）。
- 因此 `OVERALL: PARTIAL` 的原因是文档性，不是判据性；本冻结按 `PARTIAL / 0 blocking` 接受，
  并在 `v6-changelog-corrigendum.md` 中逐条留档。

---

## 9. 冻结时观察、偏离与风险

本节记录**不属于审计 7 条报告项**、也不改变任何已冻结值的事项。它们在首条腿之前需要判据
所有者裁决；本冻结不擅自修改 `criteria.json`。

### 9.1 F-O1：B1 的腿数与 `rule_b1` 的样本集冲突（建议首条腿前裁决）

**事实**：

- `performance.scenarios[3].legs_order_round1 = ["C","F","F","C"]`、`round2 = ["F","C","C","F"]`
  ⇒ 每轮 4 条腿（每臂 2 条），两轮共 8 条。
- `performance.gates.non_inferiority_latency.rule_b1.legs_per_arm_per_round = 4`；
  `gate_sample_set` 写「该轮该臂 4 条腿的全部计时样本（4 x 60 = 240 条）」；
  `statistics.sample_count_check` 写「B1 每臂每轮 4 leg × 60 = 240 个 timed 样本」。
- delta §9 的最小版 36 = X1S 16 + X1L 4 + **B1 16**；完整版 84 = 36 + …
  也把 B1 记为 16 条（4 腿/臂/轮 × 2 臂 × 2 轮）。

**影响**：若按 `legs_order` 跑 8 条 B1 腿，每臂每轮只有 2×60 = 120 个样本，
`rule_b1` 的 240 样本 gate_sample_set 不成立；checker 的 G2（腿清单/腿序/样本量）会失败，
或把该门判为 `NP-INSTRUMENT`。若按 `rule_b1` 跑 16 条腿，`legs_order` 只列了 8 条，
G2 同样失败。

**本冻结的处理**：不修改任何值。`criteria.json` 保持 v6 原样；`FREEZE.md` 与 `freeze.json`
的 `freeze_time_observations` 记录冲突。建议二选一（**属判据语义变更，需判据所有者批准**）：

1. 把 `performance.scenarios[3].legs_order_round1` 扩到 8 条、`round2` 扩到 8 条
   （每臂 4 条），与 `rule_b1` 和 §9 的 B1=16 对齐；或
2. 把 `rule_b1.legs_per_arm_per_round` 改为 2、`gate_sample_set` 改为 2×60=120，
   并相应下调 CI 功效声明；或
3. 在 `protocol.md` / `freeze.txt` 里显式声明「B1 只跑 8 条腿，`rule_b1` 的 240 样本条款
   按 120 解释」，并把该偏离登记为 deviations。

在裁决前，**不得**宣称 B1 的样本集已冻结，也不得据 `rule_b1` 的 240 样本做功效结论。

### 9.2 F-O2：`SOAK.c8` 遗留场景与 `gates.soak.scenario` 的关系

**事实**：

- `performance.scenarios[7] = SOAK.c8`（R83 遗留对象，`legs_order` 4/4，`clients=8`，
  `requests_per_leg=500`，`warmup=100`，`inter_block=1.2`）。
- `performance.gates.soak.scenario = "X1S.c8-sustained（与 concurrency_x1 共用 16 条腿）"`；
  `performance.statistics_v84.shared_leg_group` 明确说 X1S 的 16 条腿同时服务两门。
- delta §9 的 36/84 腿数**不含**单独的 `SOAK.c8` 腿集。

**影响**：若 campaign 按「遍历 `performance.scenarios`」执行，会额外跑 8 条 `SOAK.c8` 腿，
使完整版腿数从 84 变为 92；这些腿不服务任何门，且会消耗时间/配额。若 campaign 按
`gates.soak.scenario` 执行，`SOAK.c8` 只是遗留对象，不跑。

**本冻结的处理**：不删除 `SOAK.c8`（删除是判据语义变更）。建议在 `protocol.md` / `freeze.txt`
里显式写「r84 只跑 X1S.c8-sustained；`SOAK.c8` 不单独跑腿」，或在 `scenarios[7]` 上加
`superseded_by` 字段（需判据所有者批准）。在裁决前，腿数不得宣称已冻结为 84。

### 9.3 F-O3：目录名与冻结日期的差异

任务指定的目录名是 `2026-11-06-r84-local-lease-revocation-decisive`；实际冻结墙钟是
`2026-11-08T23:32:31Z`（与 R83 目录的 `2026-11-08` 前缀一致）。本冻结按任务指定名落盘。
若希望目录名与测量日期一致，应在首条腿之前重命名为
`2026-11-08-r84-local-lease-revocation-decisive`；重命名不影响任何 sha256，但会影响
`leg.txt` / `meta.json` 里的路径记录。**本冻结不自行重命名。**

### 9.4 F-O4：8 个 legacy 数字使用两个不同的源字段（checker 实现注意）

见 §7.1：X1 qps 必须用档墙钟 `meta.json.x1_levels[level==8].harness_line.elapsed_ms`
（整数 ms），X1 p95 必须用 `raw.jsonl` 的 `duration_ms` 合并后线性插值。审计的
`out/i-stats.log` 用逐请求时长求和算 qps，得到 0.8405 / 1.5844，与 G7 钉的 0.8302 / 1.5000
不符——这不是数字错误，而是源字段选择错误。`--legacy-r83` 的实现必须按 §7.1 的表。

### 9.5 F-O5：合并树仍带 R83 的 `round` / `title` / `kind`（元数据注意）

**事实**：合并后 `criteria.json` 的 `round = "R83"`、`title` / `kind` 也是 R83 原文；
26 个 op 没有任何一条修改它们。r84 的身份由 delta 的 `merge_version = "r84-v7"`（v6 时为 `r84-v6`）、
`performance.statistics_v84.version = "r84-stats-v6"` 与本冻结承担。

**影响**：若 campaign 的 `leg.txt` / `meta.json` 或报告直接读 `criteria.round`，会显示 R83；
这不会改变任何门禁统计量或判定，但会误导报告读者。若要求 `criteria.round == "R84"`，
那是 v6 未包含的**元数据变更**，需判据所有者批准；本冻结不擅自改。

**本冻结的处理**：不改。`freeze.json` 的 F-O5 记录该事实；`criteria.json` 保持 v6 原样。

### 9.6 其他风险与未测量项

1. **未写 checker**：本轮只冻结判据；`checks/check.py`、`checks/second_impl.py`、
   `checks/thresholds.json` 均未创建。按 `preregistration_v84.rule_1`，它们必须在测量前
   由执行阶段补齐，且 `checks/thresholds.json` 必须是 `thresholds.json` 的逐字节副本。
2. **未写 `thresholds.json` / `protocol.md` / `gate0.md` / `adversarial.md` / `freeze.txt`**：
   这五个内容文件是 `preregistration_v84.normative_sources` 的一部分；本冻结只提供
   `criteria.json` 与 delta 文档。它们的 sha256 必须在测量前写入 `freeze.txt`。
3. **未做 Gate 0**：本冻结不运行任何 Gate 0-X1、构造探针或对抗项。
4. **未验证 40 项阈值的 checker 加载路径**：`checks/thresholds.json` 尚不存在；
   A03 的「禁止从 root 取值」契约需在执行阶段由 checker 实现。
5. **未验证 F-O1 / F-O2 的裁决**：见 §9.1 / §9.2；这是首条腿之前的阻塞性前置项
   （对本冻结包本身不构成 FAIL，但对「腿数已冻结」的声明构成阻塞）。
6. **审计的 `OVERALL: PARTIAL`**：7 条报告项不阻断，但报告作者在引用
   `24.45%` / `15.19%` / `15.38%` / `11.03%` 时必须带「约」或改用可复现值
   （见 `v6-changelog-corrigendum.md` R-E）。

---

## 10. 复现命令与预期 sha256

### 10.1 从输入重建 `criteria.json`

```bash
cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
B=/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json
python3 make_r84_criteria.py --base "$B" --delta r84-criteria-delta.md --out criteria.json
```

预期输出（节选）：

```
base_sha256      9e88918e137409861d82f34b76c44ce69abea7cec37741b813ff080fb5806af3
delta_sha256     2f7098273bebd821a62dcb22f165a0a2780789b7ea35e35fc69cbb95160bf66b
json_blocks      6 (plan = block 5)
ops              26 {'replace': 13, 'add': 13}
merged_sha256    a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56
merged_lines     6841
merged_bytes     397692
scalar_leaves    R83=4001 merged=4383
empty_containers R83=46 merged=46
leaves_total     R83=4047 merged=4429
leaf_diff        changed=23 added=388 deleted=6
```

### 10.2 两次独立生成

```bash
python3 make_r84_criteria.py --base "$B" --delta r84-criteria-delta.md --out /tmp/r84-gen2.json
shasum -a 256 criteria.json /tmp/r84-gen2.json
# a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56  criteria.json
# a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56  /tmp/r84-gen2.json
```

### 10.3 JSON 可解析与叶子统计

```bash
python3 -c "import json;json.load(open('criteria.json'))" && echo "JSON OK"
```

叶子统计（与本文件 §3.2 一致）：

```bash
python3 - <<'PY'
import json
def flatten(o,p='',out=None):
    if out is None: out={}
    if isinstance(o,dict):
        if not o: out[p]=('empty','{}')
        for k,v in o.items(): flatten(v,(p+'.'+k) if p else k,out)
    elif isinstance(o,list):
        if not o: out[p]=('empty','[]')
        for i,v in enumerate(o): flatten(v,'%s[%d]'%(p,i),out)
    else: out[p]=repr(o)
    return out
base=json.load(open('/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json'))
m=json.load(open('criteria.json'))
a,b=flatten(base),flatten(m)
empty=lambda d: sum(1 for v in d.values() if v[0]=='empty')
print('scalar', len(a)-empty(a), len(b)-empty(b))
print('empty', empty(a), empty(b))
print('total', len(a), len(b))
print('changed', sum(1 for k in set(a)&set(b) if a[k]!=b[k]))
print('added', len(set(b)-set(a)), 'deleted', len(set(a)-set(b)))
PY
```

预期：`scalar 4001 4383`、`empty 46 46`、`total 4047 4429`、
`changed 23 added 388 deleted 6`。

### 10.4 与独立审计实现交叉核对

```bash
python3 - <<'PY'
import importlib.util, json, hashlib
spec=importlib.util.spec_from_file_location('v6merge','verify-v6/scripts/v6merge.py')
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
root,ops,plan,blocks=mod.build('r84-criteria-delta.md',
  '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json',
  verbose=False)
print('ops',len(ops))
print('canonical',hashlib.sha256(mod.canon(root).encode()).hexdigest())
mine=json.load(open('criteria.json'))
print('equal', mod.flatten(root)==mod.flatten(mine))
PY
```

预期：`ops 26`、`canonical c14d972fce7594a097ff9530f79bbb53d2cd9eadc18a0a810057e7db034e5427`、
`equal True`（v6 时为 `946d5e31…`）。

### 10.5 预期 sha256（冻结时实测）

| 文件 | 行 | 字节 | sha256 |
|---|---:|---:|---|
| `criteria.json` | 6,841 | 397,692 | `a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56` |
| `r84-criteria-delta.md` | 2,593 | 226,756 | `2f7098273bebd821a62dcb22f165a0a2780789b7ea35e35fc69cbb95160bf66b` |
| `v7-changelog.md` | 211 | 14,719 | `418bce547c04d787e6af88272e3110580aa0aafd774100c5c23fb75ed558da5e` |
| `v6-changelog.md` | 244 | 23,383 | `4a67b7e11e783135222210bc62da16bb00a40668662f06d858f27047b2bf8139` |
| `v6-changelog-corrigendum.md` | 182 | 10,869 | `a20145d94e224c3d879ff1f2d6f748fa9cd796d1be764e666ebe3fd6612e958d` |
| `freeze.json` | 409 | 20,750 | `0f838e4ccb60f6d68599cc453d9412ec312bd5811d9cddfb67dd6c80be4e7acb` |
| `make_r84_criteria.py` | 282 | 11,025 | `c03049d28ec970401920b9d8de21489c184995f38adaba44f871d9271a785547` |
| `verify-v6/v6-audit.md` | 259 | 25,615 | `ec55e7c865e9a9d6630184c24ba273ef8acb5bc9a617f6c76bf8617c0bf16c80` |
| `verify-v6/MANIFEST.sha256` | 50 | 4,372 | `992124c1faa5dac30113ff8445262946bcd74e9a8036a1234b908ef8b6138e49` |

`FREEZE.md` 自身不列入本表（自指会改变文件）；提交后用 `shasum -a 256 FREEZE.md` 取实际值。

### 10.6 审计原件清单

`verify-v6/MANIFEST.sha256` 逐文件列出 `v6-audit.md`、`scripts/*.py`（20 个脚本）、
`out/*.log|*.txt`（29 个输出）共 **50 个文件**的 sha256；可用：

```bash
cd verify-v6 && shasum -a 256 -c MANIFEST.sha256
```

（`MANIFEST.sha256` 里的路径为相对 `verify-v6/` 的 `./...` 形式。）

---

## 11. 证据绝对路径

| 用途 | 绝对路径 |
|---|---|
| R83 合并基底 | `/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json` |
| R83 全部证据（legacy 8 数用） | `/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/` |
| v6 delta（源，v7 之前的原文） | `/private/tmp/r84-spec/r84-criteria-delta-v6.md`（**只读、未修改**；本目录的 `r84-criteria-delta.md` 是它的 v7 修订副本） |
| v7 修订记录 | `…/2026-11-06-r84-local-lease-revocation-decisive/v7-changelog.md` |
| v6 changelog（源） | `/private/tmp/r84-spec/v6-changelog.md` |
| v6 独立审计（源） | `/private/tmp/r84-spec/verify-v6/` |
| 本冻结目录 | `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/` |
| 本冻结的两次生成对照 | `/private/tmp/r84-construction/gen2.json`、`/private/tmp/r84-construction/v5.json`、`/private/tmp/r84-construction/gen1.log`、`/private/tmp/r84-construction/gen2.log` |
| 生成器 | `…/2026-11-06-r84-local-lease-revocation-decisive/make_r84_criteria.py` |
| 审计原件副本 | `…/2026-11-06-r84-local-lease-revocation-decisive/verify-v6/` |

**未触碰**：`/private/tmp/peri-r75/`（含明文 token，未读）、任何容器/卷、
`verify-v5/`、`v4-selfcheck/`、`v5-selfcheck/`、`v6-selfcheck/`、`r83-construction/`、
`r83-g0/`、`r83-verify/`、`r83-rev*`、`main`、`/private/tmp/r82/base-main`、
`/private/tmp/r83-rev3/main`。

---

## 12. 声明

1. **本冻结完成时，仓库内没有任何 r84 测量数据**：没有 `legs/`、`gate0/`、`freeze.txt`、
   `thresholds.json`、`checks/`，也没有任何 r84 的容器/卷/日志。本目录只含判据、delta、
   changelog、审计原件、生成器、`freeze.json`、`FREEZE.md` 与本勘误文件。
2. **未写 checker**：`checks/check.py`、`checks/second_impl.py`、`checks/thresholds.json`
   均未创建；`--legacy-r83` 的 8 数口径已在 §7 给出，供执行阶段实现。
3. **未运行任何测量**：没有起容器、没有建卷、没有跑 Gate 0、没有跑任何性能腿。
4. **未修改判据语义**：没有改任何阈值、断言表达式、§6.2 真值表、CC-6 哈希钉、
   配额、耐久时点、审计链语义或隔离/fail-closed 规则。
5. **未修改输入**：R83 `criteria.json` 仍为 `9e88918e…`；`/private/tmp/r84-spec/` 的 v6 delta 源文件
   仍为 `b92cc3f7…`（v7 只改本目录的副本，未写回 spec 目录）；changelog 仍为 `4a67b7e1…`；
   审计仍为 `ec55e7c8…`；`/private/tmp/r84-spec/` 零写入。
   **v7 补记**：`/private/tmp/r84-rulings/frozen-facts.md` 与 `FO-rulings.md` 也**未修改**，
   它们记录的是 v6 文本；v6 与 v7 的唯一字面差异是 `rule_8` 的臂字符类。
6. **未 push / 未打 tag / 未 amend / 未 reset / 未 stash / 未删除 worktree**；
   只在新 worktree `round/r84-construction` 上新增文件并做一次提交（见提交信息）。
7. **偏离**：无判据语义偏离。5 条冻结时观察（F-O1…F-O5）见 §9；F-O1/F-O2 建议在首条腿
   之前由判据所有者裁决，F-O3 仅是目录命名建议，F-O4 是 checker 实现注意，F-O5 是元数据注意。
