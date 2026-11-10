# v6 changelog 勘误登记（corrigendum）

**登记对象**：`v6-changelog.md`（244 行 / 23,383 B / sha256 `4a67b7e11e783135222210bc62da16bb00a40668662f06d858f27047b2bf8139`）
与 `r84-criteria-delta.md`（=`/private/tmp/r84-spec/r84-criteria-delta-v6.md` 的逐字节副本，
2,572 行 / 224,750 B / sha256 `b92cc3f7d5948e2f9062ffa3cbb5b14ad39d0b75d6f69911481f9b0e6c5c0bec`）
在独立审计 `verify-v6/v6-audit.md`（259 行 / 25,615 B / sha256 `ec55e7c865e9a9d6630184c24ba273ef8acb5bc9a617f6c76bf8617c0bf16c80`）中得到的 7 条报告项。

**登记原则**：只登记、不修改。本文件**没有**修改 `v6-changelog.md`、`r84-criteria-delta.md`
或合并后的 `criteria.json`；7 条报告项全部为非阻断（`BLOCKING: 0`），不改变任何判据语义。
每条给出「是否影响合并树叶子 / 阈值 / 断言表达式」的判断与依据位置。

**结论摘要**：

| ID | 主题 | 影响合并树叶子 | 影响阈值 | 影响断言表达式 | 性质 |
|---|---|---|---|---|---|
| R-A | changelog 把 op14 的副本称作「op01」 | 否 | 否 | 否 | 文档编号 |
| R-B | changelog「增 62」与独立展平 388 的计数口径差异 | 否 | 否 | 否 | 计数口径 |
| R-C | 「R83 整段逐字节相同」措辞不精确 | 否 | 否 | 否 | 文档措辞 |
| R-D | 「8 种顺序组合」实际只有 4 种 | 否 | 否 | 否 | 证据计数 |
| R-E | 蒙特卡洛派生数字不可逐位复现 | 否 | 否 | 否 | 模型/种子披露 |
| R-F | clause 101/22 计数约定未定义 | 否 | 否 | 否 | 计数口径 |
| R-G | 审计过程生成过两次 `__pycache__` | 否 | 否 | 否 | 审计卫生 |

---

## R-A：changelog 的 op 编号错误

**审计位置**：`v6-changelog.md:24,32,206`；`v6-selfcheck/make_v6.py` 的 edit key `r1-op01-duplicate`。

**原文**：把 v5:2106 称作「**op01** 的 `value`」。实测 v5:2106 落在 **op[14] `performance.statistics_v84`**
（op14 起于 v5:2084，op15 起于 v5:2157）；`performance.scenarios[5]`（真正的第 1 个 op）与此无关。
**实质正确**（它确实是 §4.0.5 块的文档内副本），只有 op 编号错。

**判断与依据**：

- 影响合并树叶子：**否**。该段文本在合并树中的落点是
  `performance.statistics_v84.not_proven_reasons.NP-TAIL`（v6 文档声明行 `:2153`，属 op15），
  不在 `performance.scenarios[5]`。合并树的 6 个 v5→v6 变更叶子见 `FREEZE.md`，不含任何
  「因 op 编号认错而改错位置」的项；`freeze.json` 的 `leaf_diff_v5_to_v6.changes` 逐条给出。
- 影响阈值：**否**。不涉及 `performance.thresholds` 的 40 项。
- 影响断言表达式：**否**。不涉及任何 `post_merge_assertions[*].check` 或 `assertion_eval_contract`。
- 依据命令：`grep -n '"path": "performance.scenarios\[5\]"' r84-criteria-delta.md`（`:1709`）、
  `grep -n '"path": "performance.statistics_v84"' r84-criteria-delta.md`（`:2131`）。

---

## R-B：changelog 的「增 62」与独立展平的 388

**审计位置**：`v6-changelog.md:179`（`改 23 / 增 62 / 删 6`）、`v6-selfcheck/out/redline.log:2`。

**原文**：「增 62」与独立展平的 **388** 不符（v5 审计对 R83→v5 也记 388）。两侧 `deleted=6`、
`changed=23` 完全一致；差异在「新增」的计数口径（自检台未公布规则，疑似「整棵新子树记 1」）。

**判断与依据**：

- 影响合并树叶子：**否**。这是对同一棵树的计数口径差异，不是树内容差异。
  `verify-v6/out/h7-redline.log` 的 H7a 给出 `changed=23 added=388 deleted=6`；
  本冻结的 `make_r84_criteria.py` 独立重算同样得到 `changed=23 added=388 deleted=6`
  （`FREEZE.md` §4），且按 op 分解的增量合计恰为 388（`FREEZE.md` §4.3）。
- 影响阈值：**否**。
- 影响断言表达式：**否**。
- 备注：388 是「标量叶子 + 空容器」的展平单位；若只数标量叶子，R83→r84 的净增仍是
  4,383−4,001 = 382，与 changed/deleted 的抵减一致（+388 −6 = +382）。两种口径都已记录，
  `FREEZE.md` 明确采用 388。

---

## R-C：「R83 整段逐字节相同」措辞不精确

**审计位置**：`v6-changelog.md:69`（R3 证据）、任务书 D2。

**原文**：「R83 到 `R67 已证明` **整段**与 R83 原文逐字节相同」在字面上**不成立**：
v6 在该段内插入了 r84 自己的 `**B1 … 4 leg × 60 …**；**X1S …**。`。**成立的是更强的实用命题**：
R83 贡献的 108 字符前缀与 `R67` 之后的后缀都逐字节保留，删掉该插入即可还原 R83 全文
（`out/e-r4-e3.log`）。

**判断与依据**：

- 影响合并树叶子：**否**。该段对应
  `performance.statistics.sample_count_check`，其 v5→v6 变更属于 R3 排版（`x`→`×`，4 处），
  另有 B1/X1S 的 r84 子句；叶子 diff 只有这 1 个 path（见 `freeze.json` 的 6 叶子表）。
- 影响阈值：**否**。`sample_count_check` 是样本量说明，不是 40 项阈值表。
- 影响断言表达式：**否**。
- 依据：`verify-v6/out/e-r4-e3.log` 的 R3 段；本冻结的 6 叶子表把该 path 的 v5/v6 全文列出。

---

## R-D：「8 种顺序组合」实际只有 4 种

**审计位置**：`r84-criteria-delta-v6.md:1149`（「8 种 B2/B3 × B6/B7 顺序组合」）。

**原文**：该两个轴只能给出 **4** 种组合。另加第三轴试了三种：`C1/C2`（FAIL 先于 PENDING）
**不是顺序无关的**——20,000 随机输入下有 2,151 条标签改变；`D1/D3`、`B1` 位置同理。
文档本身**正确地钉死**了这些顺序（§4.0.1），所以不是语义缺陷，只是「8 种」没有可定义的第三轴。
建议改为「4 种（B2/B3 × B6/B7），28/28 各一遍标签相同」。

**判断与依据**：

- 影响合并树叶子：**否**。该句是散文，不在 `criteria.json` 的任何 path 上。
- 影响阈值：**否**。
- 影响断言表达式：**否**。§6.2 真值表 28/28 的输入与期望未变；审计 B1 硬门实测 v6 **28/28**、
  v5 **27/28**，且 `out/b1-truth-table.log` 显示 §6.2 段 v5 与 v6 逐字节相同。
- 依据：`verify-v6/out/c1-c2-a21.log`、`verify-v6/out/b1-truth-table.log`。

---

## R-E：蒙特卡洛派生数字不可逐位复现

**审计位置**：`r84-criteria-delta-v6.md:387-388,789,1896`。

**原文**：`P(PASS｜0.90)=24.45%`（参数化 MC）、`12.94%`（精确 MC）、p95 边界 `15.19%/15.38%`、
B1 边界 `11.03%`。文档**未给模型、未给种子**。审计用自述模型（对数正态腿、σ=6.1995%、
4 腿/臂/轮、比值合并估计、两轮皆需 `R≥0.90` 且 CI 下界 `≥0.80`）得 **25.13%**
（含 CI-bootstrap 变体 25.40%）；但 5% 边界 θ\*=0.8706 → 12.94% 退化在 4 万次 MC 下逐位复现
（0.8706 时 5.09%）。任务书列的 **24.35%** 在 v6 全文 **0 次出现**（`grep -c 24.35` = 0）。

**判断与依据**：

- 影响合并树叶子：**否**。这些数字只出现在散文/说明中，不是 `criteria.json` 的叶子值；
  合并树的 `conclusion_ceiling_display.items[*].text` 仍以 CC-1…CC-6 的权威文本为准，
  且块哈希 `0c35cbd9…` / 1,335 B 已独立复算命中（见 `FREEZE.md` §5.5）。
- 影响阈值：**否**。`performance.thresholds` 的 40 项数值（0.90 / 0.80 / 1.10 / 1.35 / 0.50 等）
  未因此改变；`x1_slow_rate_alpha=0.01` 等也未改。审计 H7 明示「numeric threshold changes: NONE」。
- 影响断言表达式：**否**。不涉及 `post_merge_assertions[*].check`。
- 依据：`verify-v6/out/i-mc.log`、`i-mc2.log`、`i-p95-se.log`；审计 §5 #60–#62 与 §6。
- 处置：按审计建议，报告引用时必须带「约」；24.45% 应读作「≈24%–25%（模型相关）」，
  12.94% 可逐位复现。**本冻结不修改文档文本**。

---

## R-F：clause 的 101/22 计数约定未定义

**审计位置**：`r84-criteria-delta-v6.md:155`（「101 条镜像 token / 22 条哈希钉」）。

**原文**：审计用自实现契约得 **mirrors=90、clause-required 178/181、mirror-required 172/172、
forbidden 209/209、pins 33/35（其中带 path 的 21/22）**；**R83 原树与 v5/v6 合并树四组结果
逐项完全相同**（即 0 回归）。3 个 clause-required 与 2 个 pin-sha 的「失败」在**原始 R83 树**上
同样出现（审计的否定窗口/归一化近似所致），不是合并引入的缺陷。101/22 的计数约定文档未定义。

**判断与依据**：

- 影响合并树叶子：**否**。这是对 R83 `clauses` 体系的校验计数，不是合并操作；
  合并树的 26 个 op 不触碰 `clauses`，`changed=23` 的列表里也没有 `clauses.*`。
- 影响阈值：**否**。
- 影响断言表达式：**否**。`post_merge_assertions` 中没有 clause 断言（clause 校验是审计/自检的
  附加检查，不是合并器断言）。
- 依据：`verify-v6/out/h3-clauses.log`；审计 §3 R-F 与 §6。
- 处置：相对结论「0 clause 回归」成立，可引用；绝对计数 101/22 不作为冻结钉。

---

## R-G：审计过程的 `__pycache__` 卫生事件

**审计位置**：审计 §7（卫生快照）。

**原文**：审计用 `importlib` 加载 `v6-selfcheck/make_v6.py` 时，Python 在该目录下先后两次生成
`__pycache__/make_v6.cpython-314.pyc`（07:20、07:25）。**两次都已删除**（属审计副产物，非证据），
并已给 `scripts/h9_repro.py` 加 `sys.dont_write_bytecode = True`，末次复跑未再生成。
残留：`v6-selfcheck/` **目录** mtime 变化（文件内容 0 改动，`find -newer` 现为 **0 个文件**）。

**判断与依据**：

- 影响合并树叶子：**否**。`v6-selfcheck/` 不是合并输入；合并只读 R83 `criteria.json` 与
  v6 delta 文档。
- 影响阈值：**否**。
- 影响断言表达式：**否**。
- 依据：审计 §7 与 `verify-v6/out/snapshot-pre.txt` / `snapshot-post.txt`；本冻结复制的
  `verify-v6/` **不含任何 `__pycache__` 或 `.pyc`**（复制时以 `--exclude '__pycache__'` 完成，
  并用 `find` 复核为 0 个）。
- 备注：审计前后 6 个受监视文件 + R83 criteria.json 的 sha256/行/字节完全相同，
  这正是本冻结所依赖的输入稳定性。

---

## 登记边界

1. 本文件**不**修改 `v6-changelog.md` 或 `r84-criteria-delta.md`；两者的 sha256 仍为
   `4a67b7e1…` 与 `b92cc3f7…`（`FREEZE.md` §1 复核）。
2. 本文件**不**修改合并后的 `criteria.json`；其 sha256 仍为 `424aded1…`（`FREEZE.md` §1）。
3. 7 条报告项之外，本冻结另记录了两条**冻结时观察**（不属于审计的 7 条，也不改变判据）：
   B1 腿数与 `rule_b1.legs_per_arm_per_round` 的冲突、`SOAK.c8` 遗留场景与
   `gates.soak.scenario=X1S.c8-sustained` 的关系。详见 `FREEZE.md` §9（偏离与风险）。
