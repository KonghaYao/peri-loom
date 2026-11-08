# r84 判据 delta v6 —— 变更记录（v5 → v6）

**基线**：`r84-criteria-delta-v5.md`（2,525 行 / 215,541 B /
`260f49b8c14e12d3f3d7f6b880a37cb44c0f73edc71e659d1b7225e09aba083a`，冻结件，本轮只读）。
**上游审计**：`verify-v5/v5-audit.md`（266 行 / 25,148 B / `c42c3794…`）：**0 阻断 + 6 条报告项 R1–R6**。
**本轮只做一件事**：修这 6 条，不改任何阈值 / 样本量 / 口径 / 真值表 / 批准通道。
**产出**：`r84-criteria-delta-v6.md`（2,572 行 / 224,750 B /
`b92cc3f7d5948e2f9062ffa3cbb5b14ad39d0b75d6f69911481f9b0e6c5c0bec`）+ 本文件 +
`v6-selfcheck/`（22 项检查，22/22 PASS，见 `v6-selfcheck/out/SUMMARY.md`）。

**v6 的生成方式是可执行的**：`v6-selfcheck/make_v6.py` 把 v6 表达成「v5 的 22 处精确文本替换」
（R1 七处、R2 两处、R3 一处、R4 一处、R5 三处、R6 两处、版本号自指六处），
并要求**重新生成的字节与交付的 v6 逐字节相同**。任何绕开该清单的手改都会让
`out/make_v6.log` 判 FAIL。这是「只改这 6 条」的机器证明（而不是散文承诺）。

---

## 1. 逐条处置（R1–R6）

### R1（阻断前必须修）NP-TAIL 的「带」与 §6.2 真值表第 6 行冲突

| 项 | 内容 |
|---|---|
| v5 位置 | §4.0.4 词表 **v5:581**；§4.0.4 触发器映射表 **v5:615**；`statistics_v84.not_proven_reasons.NP-TAIL` **v5:669**；op01 的同一对象（`value` 内）**v5:2106**；`concurrency_x1.rule` **v5:1772**；`slow_rate_clause.middle` **v5:1795**；`performance.verdict_rules.NOT_PROVEN_triggers[6]` **v5:2351** |
| v5 原文 | 581：`尾部统计量落在无结论带（slow_rate 比 ∈(1.20,1.50]；…）`；615：`slow_rate 比 ∈ (1.20,1.50] 或 …`；669/2106：`slow_rate 比 ∈(1.20,1.50]；…`；1772：`slow_rate 比 <= 1.20 通过；(1.20,1.50] 记 NOT_PROVEN(NP-TAIL)；> 1.50 且单侧 Fisher p < 0.01 判 FAIL`；1795：`1.20 < 比 <= 1.50 => 记入 unmet 的 NP-TAIL`；2351：`slow_rate 比 ∈ (1.20,1.50] 或 … => NOT_PROVEN(NP-TAIL)` |
| 问题 | 与 **§6.2 第 6 行**（`slow=1.60, p=0.02 → NOT_PROVEN(NP-TAIL)`）冲突。按上面任何一句的**字面**实现，`slow=1.60 ∧ p=0.02` 既非「通过」、不落 `(1.20,1.50]`、也不满足 FAIL 的 `p<0.01` ⇒ `unmet=∅` ⇒ **PASS**。即 **+60% 的 slow_rate 恶化会被判通过**。 |
| v6 位置 | **v6:619 / 653 / 707 / 2153 / 1819 / 1842 / 2398** |
| v6 新文 | 一律改成「`slow_rate` 比 **> 1.20** 且**未触发**灾难闸（`> 1.50` 且单侧 `Fisher p < 0.01`，由 `X1-F5` 在 **B4 先判 FAIL**）⇒ `NP-TAIL`；该带**没有上界**」。例：v6:1819 的 `rule` 现为「…比 <= 1.20 通过；> 1.50 且单侧 Fisher p < 0.01 判 FAIL（灾难闸，B4 先于归约）；其余 slow_rate 比 > 1.20（含 > 1.50 但单侧 Fisher p >= 0.01）一律记 NOT_PROVEN(NP-TAIL)，该带没有上界（v6 报告项 R1）。」 |
| 约束遵守 | **阈值 1.20 / 1.50 / 0.01 一个不改**；§6.2 的 28 行真值表**一字未动**（真值表是权威，文本向它对齐）；§4.0.1 的 `collect_unmet_pass_reasons` 伪码**本来就写着 `slow_ratio > 1.20 ⇒ NP-TAIL`**，本轮只改与之矛盾的散文。 |
| 证据 | `out/r1-nptail.log:39`（v6 字面实现 **28/28**）；`out/r1-nptail.log:70-71`（**v5 原文 27/28，唯一差第 6 行，v5 给出 PASS**）；`out/r1-nptail.log:5`（带被从文本解析出来：`pass>1.2, catastrophe=(>1.5 and p<0.01)`）；`out/r1-nptail.log:86-93`（**6 处文本副本逐一对齐**：`> 1.20` 在、`1.50/0.01` 在、灾难闸在、无闭区间）；`out/redline.log:50`（`old-true / new-false (relaxations): 0`，同一段还有 `old-false / new-true (tightenings): 6600` ⇒ **只收紧、不放松**）；`out/mutations.log:40`（断言层面再钉一次） |

**为什么是 7 处而不是审计点名的 5 处**：v5:2106 是 op01 的 `value`，文档自己要求
「本对象与 §4.0.5 的 JSON 块逐字相同」（`out/merge.log` 的 in-document block 比对），
只改 669 会让内部一致性直接失败；v5:2351 是 `performance.verdict_rules.NOT_PROVEN_triggers[6]`，
它是**合并树里的可执行叶子**，不改则冻结后的判据仍写着旧的带。两处都不是新增语义，
而是同一处定义的副本，属 R1 的必需范围。

**未改而仍然写着旧带的 3 处（已披露）**：① `conclusion_ceiling_display` 的 CC-6 文本
（§0.2 散文 + op19 的 `value`）——它是**哈希钉**（`block_bytes=1335`、`block_sha256=0c35cbd9…`、
逐项 `normalized_sha256`，见 `out/cc.log`），改它就必须改哈希链；且该句是**披露**
（「比落在 (1.20,1.50] 时无结论」在新区间下仍然为真，只是不完整），不是判决规则；
② §6.2 真值表第 4 行的注释「落在 (1.20,1.50]」——真值表**整体不动**是硬约束，该注释对
`slow=1.35` 仍然成立；③ 本文件与 v6 §0.1.2/§0 的**变更说明本身**（描述旧值）。
`out/r1-nptail.log` 的 `operational-subtree sweep` 证明：**合并树里只剩 1 个路径**含旧带，
即被哈希钉住的 CC-6；`performance.gates.*` / `performance.statistics_v84.*` /
`performance.verdict_rules.*` 全部为 0。

### R2 A21 对「优先序」不敏感

| 项 | 内容 |
|---|---|
| v5 位置 | **v5:2504**（`desc`）/ **v5:2505**（`check`） |
| v5 原文 | `check`：`set(...reason_priority) == {'NP-REPORTING',…} and len(...) == 6 and ...gate_reason_closure['soak'] == [...]` |
| 问题 | `desc` 声称「优先序唯一」，但集合相等 + 长度对**顺序**不敏感。把 `NP-TAIL` 与 `NP-EFFICACY` 对调 → A21 仍 True；而 §4.0.1 B6 的 `min(rs, key=priority.index)` 与 `reason_reduction`（v5:673）的标签会变。判决关键量没有任何断言钉住。 |
| v6 位置 | **v6:2551**（`desc`）/ **v6:2552**（`check`） |
| v6 新文 | `check` 改为**有序字面列表**相等：`root[...]['reason_priority'] == ['NP-REPORTING','NP-VOID','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-EFFICACY']`；三门闭集不再与字面量比，而是与 **`reason_priority` 的过滤子序列**比（`[x for x in reason_priority if x in {…}]`）——顺序**只能**来自 `reason_priority`，不存在第二处定义。`desc` 同步改为「有序列表逐项相等，顺序敏感」+「与 reason_priority 的过滤子序列同源」。 |
| 实现约束 | 没有引入 `list(...)`（契约 globals 里没有 `list`，用了会 NameError ⇒ 按契约判 False）；列表推导式不需要 builtins。`out/r2-priority.log` 末尾专门断言 `A21 uses list(...) : False`。 |
| 证据 | `out/r2-priority.log:11`（**仅换序 → v6 False，v5 仍 True**）；`:17`（**v6 6/6 变异翻 False；v5 对同样的输入仍有 4/6 为 True**）；`out/r2-priority.log` 的 ordering-source sweep（**全树 7 个 NP-ID 列表全部等于 priority 过滤子序列，0 例外**）；`out/mutations.log:40` |

### R3 `sample_count_check`（P47）的 `×` 仍被 ASCII 化

| 项 | 内容 |
|---|---|
| v5 位置 | **v5:1992**（op08 的 `value`） |
| v5 原文 | `F1 每臂 500 个 timed 样本（2 轮 x 2 leg x 125）。H1 每臂每轮 40 个（2 leg x 20，…）。**B1 每臂每轮 4 leg x 60 = 240 个 timed 样本**…` |
| 问题 | R83 原文用 `×`；v5 的 E6 只修了 P48（`scenario_sample_size_note`）。`threshold_manifest` 条目只有 `{id, path}`，**不钉内容**，因此没有任何机检会发现它。 |
| v6 位置 | **v6:2039** |
| v6 新文 | 恢复 4 处 `×`：`2 轮 × 2 leg × 125`、`2 leg × 20`、`4 leg × 60`。数字与语义不变。 |
| 证据 | `out/r3-typography.log:5`（`R83 ×=3 / v6 ×=4 / v6 " x "=0`；v5 为 `×=0 / " x "=4`）；`:7`（**R83 到 `R67 已证明` 之前的整段在 v6 中逐字节出现** ⇒ R83 写 `×` 的位置 v6 也是 `×`）；`:18`（**manifest 59/59、shape 恒为 `{id,path}`、0 悬空**，且 P47 指向该字段）；同文件 `v5 -> v6 typography path-set diff` 证明 `×`/` x ` 的路径集差**只**在这一处 |

### R4 §1.2 的 E3 注释把腿数写错

| 项 | 内容 |
|---|---|
| v5 位置 | **v5:250**（§1.2 的 python 代码块注释） |
| v5 原文 | `# E3 = mean(最后 3 个计时块 throughput_qps，跨 4 腿 12 块) / mean(最前 3 个，同 12 块)` |
| 问题 | R83 每个 (arm, round) 格只有 **2 腿**。按 4 腿读法复现不出 §2.1 的四个 E3。数值本身是对的，错的是口径描述。 |
| v6 位置 | **v6:283–288** |
| v6 新文 | `# E3 = mean(最后 3 个计时块 throughput_qps，跨 2 腿 6 块) / mean(最前 3 个，同 6 块)`，并补 5 行注释：数据源 = `legs/soak-json-pipeline-<arm>-r<round>-<idx>/soak/summary.json` 的 `blocks[].throughput_qps`；每格的 2 条腿（C-r1 = 1,4；F-r1 = 2,3；C-r2 = 2,3；F-r2 = 1,4）；前 3 块 = 4,5,6、后 3 块 = 17,18,19；2×3 得 §2.1 的四值，4 腿/12 块（r84 设计，§4.2 `estimators.E3`）得 0.8902/0.8977 复现不出。 |
| 证据 | `out/r4-e3.log:17-20`（**0.8675 / 0.8913 / 0.9124 / 0.9048 逐位命中**，并同时复算 E1/E2）；同行文件 `4-leg misreading` 段（**0.8902 / 0.8977 逐位复现**，证明 4 腿读法确实对不上 §2.1）；`out/r4-e3.log` 首行从**文本**解析出 `2 腿 6 块`（不是硬编码） |

### R5 A03 的 `THRESHOLDS_JSON` 有退化成 `x == x` 的风险

| 项 | 内容 |
|---|---|
| v5 位置 | **v5:2414**（A03 `desc`）/ **v5:2415**（A03 `check`）/ **v5:2523**（`assertion_eval_contract`） |
| v5 原文 | `check`：`root['performance']['thresholds'] == THRESHOLDS_JSON`；契约：`THRESHOLDS_JSON = json.load('thresholds.json')['thresholds']（自检时取附录 C 的 thresholds 块）` |
| 问题 | 若实现者把 `THRESHOLDS_JSON` 绑成 `root['performance']['thresholds']`，A03 就是 `x == x` 恒真。文档写了来源，但没有任何东西**强制**。 |
| v6 位置 | **v6:2461 / 2462 / 2570** |
| v6 新文 | ① A03 先与**内联的 40 项字面量表**比较，再与 `THRESHOLDS_JSON` 比较；② 契约把来源钉死为「随本文档一同冻结的字面量表（附录 C 的 thresholds 块，40 项）」或「R83 `criteria.json` + 26 个 op 重放（结果必须与该字面量表逐项相等）」，并明写「**禁止从合并后的 root 取值**……任何从 root 取值或从合并树回填的实现都违反本契约，checker 必须报错」。 |
| 证据 | `out/r5-threshold-source.log:21` 起 6 个阈值变异（`x1_ci_lower`/`x1_throughput_floor`/`x1_p95_ci_upper`/`b1_p50_hard_fail`/`retention_band`/`soak_decay_floor`）：**honest 6/6 False、把 `THRESHOLDS_JSON` 绑成 root 的「真空绑定」也 6/6 False**；`:27` 同时给出 v5 的旧式 A03 在真空绑定下 **6/6 仍为 True** 的对照；同文件末尾 24/24 断言在正确树上仍为 True |

### R6 「1,415 s」的数据来源未写

| 项 | 内容 |
|---|---|
| v5 位置 | **v5:1188** / **v5:1205** |
| v5 原文 | `（72 腿全部配平：腿内合计 1,415 s = 23.58 min，首腿到末腿墙钟 26.10 min）。` / `固定开销按 R83 的实测结构外推：R83 是 72 腿、腿内 1,415 s（23.58 min）、首腿到末腿墙钟 26.10 min，` |
| 问题 | 三个数字只能从 `legs/campaign.log` 的腿边界复现；`meta.start_utc/end_utc` 的整秒戳给 1,409.0 s。文档没写来源，读的人无法判断该用哪个口径。 |
| v6 位置 | **v6:1228**（§9 首段新增「数据来源与口径」）/ **v6:1252**（复用处的行内注明） |
| v6 新文 | 写明：逐腿 `leg#N <scenario>` → `leg#N rc=0` 求和 = **1,415.0 s**；首腿起点 `2026-11-08T19:22:45Z` 到末腿终点 `19:48:51Z` = **1,566.0 s = 26.100 min**；差值 **151.0 s = 2.517 min** = 71 个间隔（中位 2.00 s，区间 2–3 s）；**不得改用 `meta.*_utc`**：两者都是整秒戳，逐腿对照 72 腿中 **66 条完全相等、6 条某一端差 1 s**（4 条起点、2 条终点），合计 **1,409.0 s**，与腿边界差 **6.0 s**，是整秒截断的累计。 |
| 证据 | `out/r6-cost.log:4`（`1415.0 s = 23.583 min`）；`:5-6`（`1566.0 s = 26.100 min`、`151.0 s = 2.517 min`）；`:7`（`n=71 median=2.00 min=2 max=3 sum=151.0`）；`:9`（`meta 1409.0 s; per-leg diff {0.0: 66, 1.0: 6}`）；`:11`（`start-1s legs=4, end+1s legs=2`） |

---

## 2. 叶子级语义 diff（「v6 到底改了什么」的权威口径）

口径：把 v5 的 26 个 op 合并成树、把 v6 的 26 个 op 合并成树，**逐叶子递归 diff**
（`v6-selfcheck/redline.py`，输出 `out/redline.log`）。

```
v5 -> v6: changed=6 added=0 deleted=0
  performance.gates.concurrency_x1.rule                      R1 band
  performance.gates.concurrency_x1.slow_rate_clause.middle   R1 band
  performance.statistics.sample_count_check                  R3 typography
  performance.statistics_v84.not_proven_reasons.NP-TAIL      R1 band
  performance.statistics_v84.version                         version self-reference
  performance.verdict_rules.NOT_PROVEN_triggers[6]           R1 band
changed=6, not-allowed=[], expected-but-absent=[]
```

**恰好 6 个叶子：R1 四处 + R3 一处 + 版本号自指一处；0 增 0 删。**
R2 / R4 / R5 / R6 **不在合并树里**——它们改的是（a）`post_merge_assertions` 的两条表达式与
（b）`assertion_eval_contract`（这两者属附录 C 的合并清单本体，不是被合并的对象）、
（c）§1.2 的 python 注释、（d）§9 的散文。因此它们不出现在叶子 diff 中，但都各自有
可执行证据（见 §1 与 `out/r2-priority.log` / `out/r5-threshold-source.log`）。

| v6 改动 | 是否在合并树 | 叶子/位置 |
|---|---|---|
| R1 | 是 | 4 个叶子（上表） |
| R2 | 否 | `post_merge_assertions[A21].{desc,check}`（附录 C，`v6:2551-2552`） |
| R3 | 是 | `performance.statistics.sample_count_check` |
| R4 | 否 | §1.2 python 注释（`v6:283-288`） |
| R5 | 否 | `post_merge_assertions[A03].{desc,check}` + `assertion_eval_contract`（`v6:2461-2462, 2570`） |
| R6 | 否 | §9 散文（`v6:1228`, `v6:1252`） |
| 版本自指 | 是 | `performance.statistics_v84.version` = `r84-stats-v6`；另有 `merge_version` = `r84-v6`（附录 C 元数据，不在合并树）与标题/§0 前言/§0.1.2 |

**R83 → v6 的 23 个 changed 叶子全部是 r84（v4/v5）已有的意图变更**，本轮一个都没碰：
`out/redline.log` 的 `changed leaves explained by INTENTIONAL_CHANGES: 23/23`；
其中与 v6 有关的只有 `performance.statistics.sample_count_check`（R3 让它多了一个 `×`）。

---

## 3. 不变量（v6 未触碰，逐项有证据）

| 不变量 | 证据 |
|---|---|
| 40 项 `thresholds` 逐项不变（`0.90/0.80/1.10/1.35/1.30/1.20/1.50/0.01`…） | `out/thresholds.log`（`merged=40 equal=True`）；`out/r5-threshold-source.log`（字面量 40 项 == 附录 C 块） |
| B1 20→60、2→4 腿不变 | `out/thresholds.log`（`B1 20->60: True`） |
| X1 p50/slow、B1 p50/p75/tail 三闸不变 | `out/thresholds.log`（`literal … merged=True`）；`out/redline.log`（`>= 0.90/>= 0.80/<= 1.10/<= 1.35` 全在） |
| `soak.pacing_rule` 不变 | `out/redline.log`（`performance.gates.soak.pacing_rule identical=True`） |
| `retest_rule` / `void_conditions`(9) / `fail_conditions` / `retention` / `round_rules[0..5,7,8]` / H1 / W1 逐字不变 | `out/redline.log` 的 frozen paths 段（全部 `identical=True`，frozen subtree 内 changed/deleted = 0） |
| 两条 NOT_PROVEN 批准通道仍是「已删除」，未复活/新增 | `out/redline.log`（残留路径恰为 `self_consistency.checked[18].ruling`，与 `superseded_paths` 逐项相等；`round_rules[6]` 无通道） |
| §6.2 的 28 行真值表与 §4.0.1 四阶段一字未动 | 真值表文本未进入任何 op；两套独立实现（数值 `out/r1-nptail.log` 28/28、抽象 `out/truth-table.log` 28/28 × 8 顺序）都对齐它 |
| 26 个 op / 24 条断言 / 6 个 JSON 块 / 101 mirror / 22 pin / manifest 59 | `out/merge.log`、`out/blocks.log`、`out/r3-typography.log` |

---

## 4. 自检台（`v6-selfcheck/`）与证据索引

`bash v6-selfcheck/runall.sh` → `out/status.tsv` + `out/SUMMARY.md` + `out/files.txt`。
**22 项检查，22/22 PASS**；`out/` 下无 `__pycache__`/`*.pyc`。

| 检查 | 作用 | 对应任务要求 |
|---|---|---|
| `make_v6` | v6 == v5 + 22 处声明替换（逐字节） | 「只改这 6 条」 |
| `blocks` | 6 个 JSON 块 / 26 op / 24 断言 / `r84-v6` / `r84-stats-v6` | 结构完整 |
| `merge` | 26 op 双序逐字节等价、manifest 59/59、101 mirror + 22 pin、块 == 合并子树、9 条 v3 悬空复活 | 全量回归 |
| `assertions` | 24/24 True + A22 六变异（3 BOGUS + 3 DEL） | 断言可执行 |
| `mutations` | **51 个变异覆盖 A01–A24，51/51 FLIPPED，0 STILL_TRUE**（含 v5 的 48 个 FLIPPED 等价项 + R2/R5 新增） | 断言可证伪 |
| `truth-table` | 28 行 × 8 种 B2/B3 × B6/B7 顺序，28/28 且顺序无关 | 判决唯一 |
| `fuzz` | 20,000 随机输入 × 8 顺序：0 冲突、5 条不变量 0 违反 | 全域一致 |
| **`r1-nptail`** | 从**文本**解析 NP-TAIL 带 → **v6 28/28**；v5 原文 **27/28**，唯一差第 6 行且 v5 给 PASS | **R1** |
| **`r2-priority`** | 仅换序 ⇒ A21 False（v5 True）；6/6 变异翻 False；全树无第二处排序定义 | **R2** |
| **`r3-typography`** | `×` 计数、R83 前缀逐字节、manifest 59/59、typography 路径集差仅此一处 | **R3** |
| **`r4-e3`** | `2 腿 × 3 块` 从文本解析；四格逐位命中；4 腿读法逐位得到 0.8902/0.8977 | **R4** |
| **`r5-threshold-source`** | 内联 40 项字面量；6 个阈值变异在 honest/vacuous 两种绑定下都 False；v5 旧式在 vacuous 下 6/6 True | **R5** |
| **`r6-cost`** | 1,415.0 / 1,566.0 / 151.0 / 71 间隔 / meta 1,409.0 / 差值 6.0 与逐腿分布 | **R6** |
| `redline` | R83→v6 全叶子 diff（改 23 / 增 62 / 删 6，删的 6 条全是 X1L report-only）；v5→v6 **恰 6 个叶子**；`old ⇒ new` 网格 0 放宽 | 红线 0 放宽 |
| `numbers` | 从 `legs/**` 独立复算 **41 个数字**（逐腿 E1 8、cell E1/E2/E3 12、F/C 合并 2、E1 mean/sd 2、B1 tm10/p50/p75/tail 与 CV 15） | 数字抽验 |
| `fisher` | 精确超几何：k=1987、null 0.00995266、功效 64.12%/62.83%/63.48%、比值 1.1404/1.1482 | R-10 复算 |
| `sigma-additive` | cell 残差 6.1995%（df=4）、加性 7.2685%/SSE 0.026416（df=5） | E5 复算 |
| `thresholds` | 40 项阈值、样本量（仅 B1 上调）、7 个红线字面、op 路径外 0 改动、`round_rules[6]` 批准通道已删 | 不放宽 |
| `legs-shape` | 72 条真实腿：`launcher_stop` 三字段 72/72、`terminal_proof_written` 72/72 为 `None`、`launcher-stop.json` 0 个、seats/permits/unknown 全 0 | V-D B-1 / G2 |
| `sample-set` | 字段名白名单、全树无 `sample_set`、Gate 0 三个 check 的键集 | 既有修复不回退 |
| `cc` | CC 6 段 1,335 B / `0c35cbd9…` / 逐项 hash；与 v5 完全相同 | 哈希钉不回退 |
| `keynumbers` | 85 个保留 token + 8 个更正 token 全在 | v4/v5 成果不回退 |

---

## 5. 指纹（本文件写成时的权威值）

| 文件 | 行数 | 字节 | sha256 |
|---|---:|---:|---|
| `r84-criteria-delta-v5.md`（基线，只读） | 2,525 | 215,541 | `260f49b8c14e12d3f3d7f6b880a37cb44c0f73edc71e659d1b7225e09aba083a` |
| **`r84-criteria-delta-v6.md`（本轮产出）** | 2,572 | 224,750 | `b92cc3f7d5948e2f9062ffa3cbb5b14ad39d0b75d6f69911481f9b0e6c5c0bec` |
| `v5-changelog.md`（基线，只读） | 287 | 25,645 | `f8dac8cfb493c3915d5107e8b1f8318818ab4faeefa7d25be17ae2b250a40f69` |
| **`v6-changelog.md`（本文件）** | 见文件末行 | 见文件末行 | 见文件末行（覆盖除末行以外的全部字节） |

v6 的自检脚本自身的指纹见 `v6-selfcheck/out/files.txt`（22 个脚本 + 4 个文档 + 合并树产物）。

---

## 6. 偏离声明（DEVIATIONS）

1. **R1 修了 7 处文本，而非审计点名的 5 处**。多出的是 v5:2106（op01 的 `value`，与 §4.0.5
   的块**必须逐字相同**，否则 `merge` 的内部一致性失败）与 v5:2351
   （`performance.verdict_rules.NOT_PROVEN_triggers[6]`，合并树里的可执行叶子）。
   两者都是同一处定义的副本，属 R1 的必要范围，不构成新语义。见 §1 R1 的说明。
2. **R3 不止恢复 R83 的两处 `×`**：同一字段里 r84 新加的 `4 leg x 60` 也一并写成 `×`（4 处而非 3 处）。
   这是同一个字段内的排版一致性，数字与语义不变；`out/r3-typography.log` 的
   `R83 ×=3 / v6 ×=4` 记录了这一点。
3. **§0 新增了 §0.1.2（v6 变更说明）与标题/前言里的版本自指**。这是任务允许的「版本号自指引用」，
   不进入合并树（`out/redline.log` 的 v5→v6 叶子 diff 为 6，不含任何 §0 内容）。
4. **没有改 §6.2 真值表**，即使 §6.2 第 4 行的注释仍写着旧的 `(1.20,1.50]`——真值表是权威，
   且任务禁止改它。

---

## 7. 残余风险（仍可能被判 FAIL 的地方，逐条）

1. **CC-6 仍写着旧带**（哈希钉，改不动）。若下游只读 `conclusion_ceiling_display` 的文本而
   不读 §4.0.4/§4.1，仍可能读到 `(1.20,1.50]`。v6 的 §0.1.2 与 R1 的 5 处定义都指向
   §4.0.4/§4.1 为操作口径；`out/r1-nptail.log` 的合并树扫描证明只剩这一个路径。
   若审计要求 CC-6 也同步，则必须重算 `block_bytes`/`block_sha256`/6 个 `normalized_sha256`，
   那是另一个改动（会改 A04 的常量），本轮未做。
2. **§6.2 第 4 行注释**仍写「落在 (1.20,1.50]」。它解释的是 `slow=1.35`（落在两个定义的交集内，
   陈述仍为真），且真值表整体未动。若审计要求注释也改成无上界表述，需要动 §6.2——与
   「真值表是权威、不改」冲突，本轮选择不改。
3. **R2 的「同源」是行为等价而非单一实现**：`gate_reason_closure` 仍是独立数组，只是**顺序**
   被要求等于 `reason_priority` 的过滤子序列。若有人把闭集内容也改成别的集合，A21 会翻 False
   （已由变异证明），但「集合内容」的语义仍由 `gate_reason_closure` 承载——这是 v5 的结构，
   本轮不改结构。
4. **A03 的内联字面量是复制品**：它把 40 项阈值抄进断言表达式。若未来改阈值，必须同时改
   `thresholds.json`、附录 C 的 thresholds 块和 A03 的内联字面量（三处），否则 A03 会 FAIL。
   这是有意的「三处一致」约束，但也意味着维护成本；`out/r5-threshold-source.log` 的
   `inlined literal == appendix C block: True` 是当前的护栏。
5. **R6 的 6.0 s 只在 R83 这份 `campaign.log` 上验证过**：66/72 完全相等、6 条一端差 1 s。
   换一批腿，具体分布会变，但「整秒戳 → 逐腿求和与腿边界有 ±1 s/腿 的截断差」这一性质不变。
6. **未做独立验证**：本角色只写文档与自检脚本，不承担独立审计；上述所有 PASS 均来自
   自检台，仍需外部 verifier 复核。自检脚本读的是同一份 v6 与同一份 R83 数据，
   共享假设（如 `LEGS_DIR` 的内容未被篡改）不在自检覆盖范围内。

V6-CHANGELOG-SHA256: e0fa26bd9f13ea54138d2b2d3f14d27a1c7482a797f533f2407222ac1955391d 23236 B * 243 lines (hash covers every byte above this line)
