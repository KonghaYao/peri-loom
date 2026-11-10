# r84 判据 delta v6 —— 独立审计（verification）

**被审对象**：`/private/tmp/r84-spec/r84-criteria-delta-v6.md`
（2,572 行 / 224,750 B / sha256 `b92cc3f7d5948e2f9062ffa3cbb5b14ad39d0b75d6f69911481f9b0e6c5c0bec`）
**基线**：v5（2,525 行 / 215,541 B / `260f49b8…`）；**上游审计**：`verify-v5/v5-audit.md`（0 阻断 + R1–R6）
**合并基底**：`/private/tmp/r83-construction/wt` @ `f75ff67a` 的 `criteria.json`
（6,319 行 / 356,075 B / `9e88918e13740986…06af3`）

本审计只做验证：未修改任何项目文件、未修复缺陷、未重新设计判据、未执行任何 git 写操作。
**所有结论来自本次审计自写脚本的原始输出**（`verify-v6/scripts/` → `verify-v6/out/`）。
`v6-selfcheck/` 只被当作「待复现的主张」读取，未作为任何结论的依据。

---

## 1. OVERALL

```
OVERALL:  PARTIAL
BLOCKING: 0
REPORT ITEMS: 7  (R-A … R-G，全部非阻断)
A–J 检查项: 9 PASS / 1 PARTIAL（J，见 §7 卫生事件）/ 0 FAIL
独立复算数字: 36 组 / 约 87 个独立数值；除 3 个蒙特卡洛派生值外全部逐位复现
```

**判 PARTIAL 而非 PASS 的唯一理由**：七条报告项（文档措辞/计数口径/未定义模型），
**不影响**「这 6 条是否真修好」与「其余是否未动」。三条硬门（A1/A2、B1 的 28/28、
H9 的生成可复现）**全部通过**。

---

## 2. 阻断项

**无。**

三条硬门的实测结果（详见 §4）：

| 硬门 | 要求 | 实测 | 结论 |
|---|---|---|---|
| A1 叶子 diff | 恰 6 changed / 0 added / 0 deleted，且等于声明清单 | 6 / 0 / 0，逐个对上 | PASS |
| A2 行级 diff | 全部 hunk 可归入 6+4 或版本自指 | 20 hunk / 22 替换单元，**0 个无法归类** | PASS |
| B1 真值表 | v6 字面实现 28/28 | **28/28**（v5 27/28，唯一差第 6 行且 v5 给 PASS） | PASS |
| H9 生成可复现 | v6 == v5 + 22 处声明替换（逐字节） | 两条独立路径均得 `b92cc3f7…` / 224,750 B | PASS |

---

## 3. 报告项（编号 R-A…R-G；**均非阻断**）

| # | 位置 | 问题 | 影响 | 建议 |
|---|---|---|---|---|
| **R-A** | `v6-changelog.md:24,32,206`；`v6-selfcheck/make_v6.py` 的 edit key `r1-op01-duplicate` | 把 v5:2106 称作「**op01** 的 `value`」。实测 v5:2106 落在 **op[14] `performance.statistics_v84`**（op14 起于 v5:2084，op15 起于 v5:2157）；`performance.scenarios[5]`（真正的第 1 个 op）与此无关。**实质正确**（它确实是 §4.0.5 块的文档内副本），只有 op 编号错 | 文档可读性；不影响任何检查 | 改为「op14 / 第 1 个 JSON 块（block01）的副本」 |
| **R-B** | `v6-changelog.md:179`（`改 23 / 增 62 / 删 6`）、`v6-selfcheck/out/redline.log:2` | 「增 62」与我独立展平的 **388** 不符（v5 审计对 R83→v5 也记 388）。两侧 `deleted=6`、`changed=23` 完全一致；差异在「新增」的计数口径（自检台未公布规则，疑似「整棵新子树记 1」） | 计数口径不可复算，易被误引 | 在 changelog 里写明新增的计数单位，或直接引用 388 |
| **R-C** | `v6-changelog.md:69`（R3 证据）、任务书 D2 | 「R83 到 `R67 已证明` **整段**与 R83 原文逐字节相同」在字面上**不成立**：v6 在该段内插入了 r84 自己的 `**B1 … 4 leg × 60 …**；**X1S …**。`。**成立的是更强的实用命题**：R83 贡献的 108 字符前缀与 `R67` 之后的后缀都逐字节保留，删掉该插入即可还原 R83 全文（`out/e-r4-e3.log`） | 措辞不精确，无实质后果 | 改为「R83 原文的每个字符（含 3 个 `×`）在 v6 中保留；r84 新增子句插在其间」 |
| **R-D** | `r84-criteria-delta-v6.md:1149`（「8 种 B2/B3 × B6/B7 顺序组合」） | 该两个轴只能给出 **4** 种组合。我另加第三轴试了三种：`C1/C2`（FAIL 先于 PENDING）**不是顺序无关的**——20,000 随机输入下有 2,151 条标签改变；`D1/D3`、`B1` 位置同理。文档本身**正确地钉死**了这些顺序（§4.0.1），所以不是语义缺陷，只是「8 种」没有可定义的第三轴 | 证据计数不可复算 | 改为「4 种（B2/B3 × B6/B7），28/28 各一遍标签相同」 |
| **R-E** | `r84-criteria-delta-v6.md:387-388,789,1896` | **蒙特卡洛族数字不可逐位复现**：`P(PASS｜0.90)=24.45%`（参数化 MC）、`12.94%`（精确 MC）、p95 边界 `15.19%/15.38%`、B1 边界 `11.03%`。文档**未给模型、未给种子**。我用自述模型（对数正态腿、σ=6.1995%、4 腿/臂/轮、比值合并估计、两轮皆需 `R≥0.90` 且 CI 下界 `≥0.80`）得 **25.13%**（含 CI-bootstrap 变体 25.40%）；**但 5% 边界 θ\*=0.8706 → 12.94% 退化在 4 万次 MC 下逐位复现（0.8706 时 5.09%）**。任务书列的 **24.35%** 在 v6 全文 **0 次出现** | 结论「≈25% 假 PASS」「边界 ≈12.9%」成立；四位有效数字不可复算 | 给出模型与种子，或把 24.45% 降级为「≈24%–25%（模型相关）」 |
| **R-F** | `r84-criteria-delta-v6.md:155`（「101 条镜像 token / 22 条哈希钉」） | 我用自实现契约得 **mirrors=90、clause-required 178/181、mirror-required 172/172、forbidden 209/209、pins 33/35（其中带 path 的 21/22）**；**R83 原树与 v5/v6 合并树四组结果逐项完全相同**（即 0 回归）。3 个 clause-required 与 2 个 pin-sha 的「失败」在**原始 R83 树**上同样出现（我的否定窗口/归一化近似所致），不是合并引入的缺陷。101/22 的计数约定文档未定义 | 绝对计数不可复算；**相对结论（0 clause 回归）成立** | 公布 clause checker 的计数单位 |
| **R-G** | 本例审计过程 | 我用 `importlib` 加载 `v6-selfcheck/make_v6.py` 时，Python 在该目录下先后两次生成 `__pycache__/make_v6.cpython-314.pyc`（07:20、07:25）。**两次都已删除**（属我的副产物，非证据），并已给 `scripts/h9_repro.py` 加 `sys.dont_write_bytecode = True`，末次复跑未再生成。残留：`v6-selfcheck/` **目录** mtime 变化（文件内容 0 改动，`find -newer` 现为 **0 个文件**） | 仅目录 mtime；无文件内容改动 | 已在脚本层修复；后续验证者可用 `python3 -B` |

---

## 4. A–J 逐项结果

| 项 | 内容 | 结果 | 证据 |
|---|---|---|---|
| **A0** | 合并器语义独立审读 | **PASS** | 自实现 §0.4 文法（`key`/`key[i]`/`[i]`，禁 id 选择器、任一解析失败即整体失败）：26 op（13 replace / 13 add / **0 delete**），`apply_seq == apply_indep` 逐字节相同（canonical sha256 `2f17c038…`(v5) / `946d5e31…`(v6)）；叶子枚举两侧同一函数（标量 4,001→4,383；含 46 个空容器共 4,047→4,429，两侧均为 46） |
| **A1** | v5→v6 叶子 diff 恰 6 处 | **PASS** | `out/a0-a1-leafdiff.log`：`changed=6 added=0 deleted=0`，`not-declared=[]`，`declared-but-unchanged=[]` |
| **A2** | 行级 hunk 全归类 | **PASS** | `out/a2-hunks.log`：20 hunk / 19 行删 / 66 行增 = 22 个替换单元，**0 个越界** |
| **B1** | 字面实现 28/28；v5 27/28 | **PASS** | `out/b1-truth-table.log` |
| **B2** | §6.2 真值表未动 | **PASS** | §6.2 段 2,861 B，sha256 前 32 位 `d734152d8a6451e806fedf8c2202a7b6`，v5 == v6 **逐字节相同**；`1.20/1.50/0.01` 计数 3/2/1 两侧相同 |
| **B3** | 7 处副本改新语义；旧带仅剩 CC-6 | **PASS** | `out/b3-b4-scan.log`：v6 合并树含旧带文本的叶子 **1 个** = `performance.conclusion_ceiling_display.items[5].text`（CC-6）；v5 为 5 个。文档内 7 处（v6:619/653/707/1819/1842/2153/2398）全部为新文 |
| **B4** | CC-6 哈希钉未动 | **PASS** | `block_bytes=1335`、`block_sha256=0c35cbd9…71873d` **独立重算命中**；6 个 `normalized_sha256` 全命中；CC 块 v5==v6 |
| **C1** | A21 有序；三门闭集=过滤子序列；7 个 NP-ID 列表 0 例外 | **PASS** | `out/c1-c2-a21.log`：6 个闭集列表全部等于 `[x for x in reason_priority if x in …]`，`exceptions: 0`；全树仅 2 处文本提到 ordering（`reason_reduction` 指向 `priority.index`；`merge_policy_override.priority` 是合并策略，无关） |
| **C2** | 换序变异 v6 6/6 False、v5 仍 True | **PASS（v5 为 6/6 True，强于预期 4/6）** | 同上：6 个纯换序输入 v6 **6/6 False**、v5 **6/6 True**；扩到含集合破坏的 10 个变异时 v5 才翻（3 个） |
| **D1** | `×` 计数 | **PASS** | `out/e-r4-e3.log`：R83 `×`=3、v5 `×`=0 且 `" x "`=4、v6 `×`=4 且 `" x "`=0；v5→v6 该字段恰 4 个字符差异，全为 `x`→`×` |
| **D2** | R83 前缀逐字节 | **PASS（措辞不精确，见 R-C）** | R83 的 108 字符前段与 `R67` 后缀在 v6 中原样出现；删掉 r84 插入子句即还原 R83 全文 |
| **D3** | manifest 59/59、0 悬空、shape `{id,path}` | **PASS** | 三棵树均 59 条、`{('id','path')}` 单一 shape、dangling=0、P47→`performance.statistics.sample_count_check` |
| **E1** | 2 腿 × 3 块复现四格 | **PASS** | `out/e-r4-e3.log`：0.867538 / 0.891293 / 0.912352 / 0.904830（读法从 v6 文本解析，非硬编码） |
| **E2** | 4 腿读法得 0.8902/0.8977 且对不上 §2.1 | **PASS** | 得 C=0.890237、F=0.897677；这两个值在 §2.1 表中**不出现** |
| **F1** | 阈值来源钉死 + 禁止从 root 取值 + A03 内联 40 项 | **PASS** | `out/f-r5-thresholds.log`：契约含「禁止从合并后的 root 取值」「从合并树回填…checker 必须报错」，合法来源两条（附录 C 块 / R83+26op 重放）；A03 内联字面量 40 项 == 附录 C 块 == 合并树 |
| **F2** | 6 个阈值变异：honest 6/6 False；vacuous 下 v6 6/6 False、v5 6/6 True | **PASS** | 同上，逐条列出 |
| **G1** | 1,415.0 s / 1,566.0 s / 151.0 s / 71 间隔 | **PASS** | `out/i-fisher-cost.log`：1415.0 s = 23.583 min；1566.0 s = 26.100 min；151.0 s = 2.517 min；gaps n=71 median=2.00 min=2 max=3 sum=151.0 |
| **G2** | 6.0 s 差、66 相等 / 6 一端差 1 s、文档已写明来源 | **PASS** | `out/i-cost-meta.log`：`diff histogram {0.0: 66, 1.0: 6}`，meta 1,409.0 s，差 6.0 s；4 条起点偏移（leg#16/38/44/47）、2 条终点偏移（leg#31/55）。v6:1228 段落写明来源与解释 |
| **H1** | 26/26 op、0 FAIL、24/24 断言 | **PASS** | `out/a0-a1-leafdiff.log`（26 op、seq==indep）、`out/c1-c2-a21.log`（24/24 True） |
| **H2** | manifest 59/59 | **PASS** | 同 D3 |
| **H3** | clause 101/101 + 22/22（R83 与 merged） | **PASS（相对口径）** | `out/h3-clauses.log`：四组（v5-R83 / v5-merged / v6-R83 / v6-merged）**逐项结果完全相同** ⇒ 合并零回归；绝对计数与 101/22 不可对齐（R-F） |
| **H4** | 28/28 × 8 顺序，0 变化 | **PASS（8 的第 3 轴不可定义，见 R-D）** | `out/h4-h5-orders.log`：B2/B3 × B6/B7 × C1/C2 共 8 组，每组 28/28 命中 |
| **H5** | fuzz 20,000 × 2，0 冲突 | **PASS** | 同文件：seed 20261108 / 20261109 各 20,000，`order-conflicts=0`，`reporting_ok=false-but-PASS=0` |
| **H6** | 51/51 FLIPPED、覆盖 24/24、A22 6/6 | **PASS（更强：57/57）** | `out/h6-mutations.log`：**FLIPPED 57/57**、coverage **24/24**、A22 **6/6**（3 BOGUS + 3 DEL） |
| **H7** | changed 23 可解释、deleted 6 全 `scenarios[5]`、0 放宽 | **PASS（放宽检查用更强网格）** | `out/h7-redline.log` + `out/h7-grid.log`：changed=23、deleted=6 全部 `performance.scenarios[5]`（`gated_level`/`levels_note`/`legs_order_*[2..3]`）；40 项阈值 v5==v6；`(slow,p)` 网格 **501,501 对：放宽 0、收紧 297,300** |
| **H8** | 72/72 launcher_stop 三字段 + `terminal_proof_written` 全 None | **PASS** | `out/h8-legs.log`：72/72 `(clean, terminal_proof_written, false)`、`terminal_proof_written=None` 72/72、`launcher-stop.json` 0 个、seats/permits/unknown 各 72/72 归零 |
| **H9** | v6 == v5 + 22 处声明替换 | **PASS** | `out/h9-repro.log`（声明清单：22 条、family 计数 R1=7/R2=2/R3=1/R4=1/R5=3/R6=2/version=6、每条在原始 v5 中恰 1 次、应用后 `b92cc3f7…`）+ `out/h9b-repro.log`（**只用我自己的 difflib opcode 重建**，同样 `b92cc3f7…`） |
| **I** | 数字抽验 ≥25 | **PASS（36 组 / 约 87 个数值复现；3 个 MC 派生值不可复现，见 R-E / §5）** | `out/i-*.log` |
| **J** | 卫生与边界 | **PARTIAL（见 §7，唯一偏差是我自己产生的 `__pycache__`，已清除）** | `out/snapshot-pre.txt` / `out/snapshot-post.txt` |

### A1：6 个叶子的原文对照（v5 → v6）

| 叶子 | v5 值 | v6 值 |
|---|---|---|
| `performance.gates.concurrency_x1.rule` | `… slow_rate 比 <= 1.20 通过；(1.20,1.50] 记 NOT_PROVEN(NP-TAIL)；> 1.50 且单侧 Fisher p < 0.01 判 FAIL。 …` | `… slow_rate 比 <= 1.20 通过；> 1.50 且单侧 Fisher p < 0.01 判 FAIL（灾难闸，B4 先于归约）；其余 slow_rate 比 > 1.20（含 > 1.50 但单侧 Fisher p >= 0.01）一律记 NOT_PROVEN(NP-TAIL)，该带没有上界（v6 报告项 R1）。 …` |
| `performance.gates.concurrency_x1.slow_rate_clause.middle` | `1.20 < 比 <= 1.50 => 记入 unmet 的 NP-TAIL；与 NP-EFFICACY 同时命中时按 4.0.4 序取 NP-TAIL` | `比 > 1.20 且未触发灾难闸（> 1.50 且单侧 Fisher p < 0.01 判 FAIL，B4 先于 B6）=> 记入 unmet 的 NP-TAIL（该带无上界；含 > 1.50 但 p >= 0.01）；与 NP-EFFICACY 同时命中时按 4.0.4 序取 NP-TAIL` |
| `performance.statistics_v84.not_proven_reasons.NP-TAIL` | `slow_rate 比 ∈(1.20,1.50]；B1 尾率差 >=+5pp 但 Fisher p >=0.05（B6）` | `slow_rate 比 >1.20 且未触发灾难闸（>1.50 且单侧 Fisher p <0.01，由 X1-F5 在 B4 先判 FAIL；含 >1.50 但 p >=0.01）；B1 尾率差 >=+5pp 但 Fisher p >=0.05（B6）` |
| `performance.verdict_rules.NOT_PROVEN_triggers[6]` | `slow_rate 比 ∈ (1.20,1.50] 或 B1 尾率差 >= +5pp 但 p >= 0.05 => NOT_PROVEN(NP-TAIL)` | `slow_rate 比 > 1.20（含 > 1.50 但 p >= 0.01；> 1.50 且 p < 0.01 先由 X1-F5 判 FAIL）或 B1 尾率差 >= +5pp 但 p >= 0.05 => NOT_PROVEN(NP-TAIL)` |
| `performance.statistics.sample_count_check` | `… （2 轮 x 2 leg x 125）…（2 leg x 20，…）… 4 leg x 60 = 240 …` | `… （2 轮 × 2 leg × 125）…（2 leg × 20，…）… 4 leg × 60 = 240 …`（**仅 4 个 `x`→`×`**） |
| `performance.statistics_v84.version` | `r84-stats-v5` | `r84-stats-v6` |

### A2：20 个 hunk 的归类（`out/a2-hunks.log`）

| hunk | 位置（v5 行 → v6 行） | 内容 | 归类 |
|---:|---|---|---|
| 1 | 1 → 1 | 标题 `v5`→`v6` | 版本自指 |
| 2 | 4 → 4..12 | 新增 v6 修订基线 blockquote（9 行，保留 v4/v5 旧块） | 版本自指（§0 前言） |
| 3 | 82 → 91..114 | 新增 §0.1.2（24 行） | 版本自指（§0.1.2） |
| 4 | 250 → 283..288 | §1.2 E3 注释 `4 腿 12 块`→`2 腿 6 块`+5 行口径 | **R4** |
| 5 | 581 → 619 | §4.0.4 `NP-TAIL` 词表 | **R1** |
| 6 | 615 → 653 | §4.0.4 触发器映射表 | **R1** |
| 7 | 650 → 688 | `"version": "r84-stats-v5"→v6`（block01） | 版本自指 |
| 8 | 669 → 707 | block01 `not_proven_reasons.NP-TAIL` | **R1** |
| 9 | 1190 → 1228..1236 | §9 新增「数据来源与口径」9 行 | **R6** |
| 10 | 1205 → 1252 | §9 复用处的行内注明 | **R6** |
| 11 | 1652 → 1699 | `merge_version: r84-v5→r84-v6` | 版本自指 |
| 12 | 1772 → 1819 | op03 `concurrency_x1.rule` | **R1** |
| 13 | 1795 → 1842 | op03 `slow_rate_clause.middle` | **R1** |
| 14 | 1992 → 2039 | op08 `sample_count_check`（4 个 `×`） | **R3** |
| 15 | 2087 → 2134 | op14 `statistics_v84.version` | 版本自指 |
| 16 | 2106 → 2153 | op14 `not_proven_reasons.NP-TAIL` | **R1** |
| 17 | 2351 → 2398 | op21 `NOT_PROVEN_triggers[6]` | **R1** |
| 18 | 2414-2415 → 2461-2462 | A03 `desc` + `check`（内联 40 项） | **R5**（2 单元） |
| 19 | 2504-2505 → 2551-2552 | A21 `desc` + `check`（有序 + 过滤子序列） | **R2**（2 单元） |
| 20 | 2523 → 2570 | `assertion_eval_contract` | **R5**（第 3 单元） |

计数校验：R1 **7** + R2 **2** + R3 **1** + R4 **1** + R5 **3** + R6 **2** + 版本自指 **6** = **22** 个替换单元 = 20 个 hunk（hunk 18/19 各含 2 个单元）。**无未声明 hunk。**

---

## 5. 数字复现表（36 组 / 约 87 个独立数值；脚本 `scripts/i_*.py`，日志 `out/i-*.log`）

| # | 文档值 | 复算值 | 判定 |
|---:|---|---|---|
| 1–4 | soak E1 `0.849086 / 0.907609 / 1.002099 / 0.910518` | 逐位相同（6 位小数） | ✓ |
| 5–8 | E3 `0.867538 / 0.891293 / 0.912352 / 0.904830` | 逐位相同 | ✓ |
| 9–10 | 合并 `C 0.922040 / F 0.909134`（表 0.9220 / 0.9091） | 0.922040 / 0.909134 | ✓ |
| 11–13 | 归因 `1.0689 / 0.9086 / 0.9860` | 1.068926 / 0.908611 / 0.986003 | ✓ |
| 14–15 | 8 腿 mean `0.919044` / sd `0.084667` | 0.919044 / 0.084667 | ✓ |
| 16–17 | 8 腿逐腿 E1 `0.8249/0.8731/1.0010/1.0033/1.0011/0.8164/0.9800/0.8526` | 逐位相同 | ✓ |
| 18–19 | E2 `0.8490 / 0.9087 / 1.0022 / 0.9163` | 0.848981/0.908744/1.002161/0.916292 | ✓ |
| 20–23 | X1 各轮 tp `1176.06 / 1300.34 / 1164.44 / 1108.49` | 逐位相同 | ✓ |
| 24–25 | `1.1057 / 0.9519` | 1.1057 / 0.9519 | ✓ |
| 26 | 合并池化 `1.022693` | 1.022693 | ✓ |
| 27 | 逐腿均值比 `1.032099` | 1.032099 | ✓ |
| 28–29 | p95 `0.8872 / 1.0269` | 0.8872 / 1.0269 | ✓ |
| 30–31 | p99 `0.9199 / 1.0536` | 0.9199 / 1.0536 | ✓ |
| 32 | σ_leg `6.1995%`（cell 残差 df=4） | 0.061995 | ✓ |
| 33 | SE `4.3837%` | 0.043837 | ✓ |
| 34 | MDE `12.274%` | 0.122743 | ✓ |
| 35 | 加性 `SSE=0.026416`、`sqrt(SSE/5)=7.2685%` | 0.02641566 / 0.072685 | ✓ |
| 36–37 | p95 CV `5.44% / 11.34%` | 5.4441% / 11.3414% | ✓ |
| 38–39 | p95 SE `6.29%` / MDE `17.6%` | 6.2902% / 17.6125% | ✓ |
| 40–42 | B1 CV `1.7361% / 3.1215% / 9.8082%` | 逐位相同（mean 1.3761/1.4642/1.7610） | ✓ |
| 43 | r2 tm10 `1.094390` | 1.094390 | ✓ |
| 44 | r2 tm10 CI `[0.8834, 1.3255]`（2,000 次、seed 20261108） | [0.8834, 1.3255] | ✓ |
| 45 | r1 tm10 `0.9183` | 0.9183 | ✓ |
| 46 | `r(tp,decay) = −0.0936`、CI `[−0.800, 0.835]` | −0.093645 / [−0.8002, 0.8351] | ✓ |
| 47 | 成本 72 腿 `1,415.0 s = 23.583 min`、`26.100 min`、`2.517 min`、71 间隔中位 2.00 | 逐位相同 | ✓ |
| 48 | meta 口径 `1,409.0 s`、差 `6.0 s`、66 相等 / 6 一端差 1 s | 逐位相同（4 起点 / 2 终点） | ✓ |
| 49 | 占空比 `7.823–10.150% / 10.612–12.370%` | 7.823–10.150% / 10.612–12.370% | ✓ |
| 50 | 逐级 qps `1531/1050/1149/1134` | 1531.34 / 1050.12 / 1148.77 / 1134.22 | ✓ |
| 51–52 | G7 legacy `qps 0.8302 / 1.5000`、`p95 0.7573 / 0.6877` | 逐位相同 | ✓ |
| 53–56 | R-10：null size@1987 `0.009953`、F=2074 `64.12%`、2073 `63.48%`、2072 `62.83%` | 0.00995266 / 64.1210% / 63.4767% / 62.8285% | ✓ |
| 57 | `>99%` 需比值 `1.1404` | 二分搜索得 1.1404 | ✓ |
| 58 | 通道 36 腿 `20.2 min` / 84 腿 `34.5 min`（22/36 为含预留的规划值） | 算式 17.4+1.167+1.5+0.15 = 20.22；30.1+2.767+1.5+0.15 = 34.52 | ✓ |
| 59 | A6 null size @1987 = `0.009953` | 同 #53 | ✓ |
| 60 | `P(PASS｜0.90)` 参数化 MC `24.45%` | 自述模型 25.13%（CI-bootstrap 变体 25.40%）；**文档值不可复现** | ⚠ R-E |
| 61 | 5% 边界 `θ*=0.8706 → 12.94%` | 4 万次 MC：θ=0.8706 → **5.09%**；θ=0.875 → 6.9%；θ=0.880 → 9.5% | ✓ |
| 62 | p95 边界 `15.19/15.38%`、B1 边界 `11.03%` | **未独立复现**（MC/定义未给；线性近似 p95 = 14.78%，与文档自述的「14.8% 线性近似」一致） | ⚠ R-E |

**任务书列出的 `24.35%` 在 v6 全文出现 0 次**（`grep -c 24.35` = 0；文档写 24.45%，共 7 处）。

---

## 6. 未独立复现清单及原因

| 项 | 原因 |
|---|---|
| `P(PASS｜0.90)=24.45%`（参数化 MC） | 文档未给模型与种子。我的等价模型给 25.1–25.4%。结论「≈25%」成立，四位有效数字不可复算 |
| p95 的 5% 边界 `15.19%/15.38%`、B1 的 `11.03%` | 同上（精确 MC 定义未公布）；线性近似可复现（p95 14.78%） |
| clause 的 `101/101` 与 `22/22` 计数 | 契约的计数单位未定义；我用自实现得到 90 mirrors / 178+172+209 assertions / 35 pins，且**四组结果完全一致**（0 回归） |
| R83→v6 的「增 62」 | 自检台的「新增」计数单位未公布；我的展平给 388（与 v5 审计一致） |
| 「8 种顺序」 | 报告项 R-D：B2/B3 × B6/B7 只有 4 种；第 3 轴（C1/C2 等）语义上必须固定 |

---

## 7. 卫生快照（审计前 / 审计后）

```
文件                                      sha256(前=后)                                                   行/字节
r84-criteria-delta-v6.md                  b92cc3f7d5948e2f9062ffa3cbb5b14ad39d0b75d6f69911481f9b0e6c5c0bec  2572 / 224750
v6-changelog.md                           4a67b7e11e783135222210bc62da16bb00a40668662f06d858f27047b2bf8139   244 / 23383
r84-criteria-delta-v5.md                  260f49b8c14e12d3f3d7f6b880a37cb44c0f73edc71e659d1b7225e09aba083a  2525 / 215541
v5-changelog.md                           f8dac8cfb493c3915d5107e8b1f8318818ab4faeefa7d25be17ae2b250a40f69   287 / 25645
r84-criteria-delta-v4.md                  c0543626c403c51631e74e558e1531a0bb0d41628403f42255975fdfebd10c78  2394 / 199251
verify-v5/v5-audit.md                     c42c3794bfc116c47ad68afc104f9dd977a67f1897475175233376f27dcc6a53   266 / 25148
R83 criteria.json                         9e88918e137409861d82f34b76c44ce69abea7cec37741b813ff080fb5806af3  6319 / 356075
```

- **审计前后 6 个受监视文件 + R83 criteria.json 的 sha256/行/字节完全相同**（`diff` 无输出）。
- **`find /private/tmp/r84-spec -type f -newer <我的起始标记> ! -path '*/verify-v6/*'` = 0 个文件**。
- **仓库** `/Users/kk/code/peri-loom`：`HEAD = e5607b143ec2101628c7972a680a6362c9869965`（未变）；
  `git status --porcelain` 只有 3 个既有未跟踪证据目录
  （`2026-11-06-p0-recovery-verification/`、`2026-11-08-r82-local-lease-revocation/`、
  `2026-11-08-r83-local-lease-revocation-decisive/`）。**未执行任何 git 写操作。**
- **R83 worktree** `/private/tmp/r83-construction/wt`：`HEAD = f75ff67a3fc3bf833403cf70f807e065f6c5eae2`（未变），
  `criteria.json` sha256 未变。
- **未触碰**：`/private/tmp/peri-r75/`（未读）、任何容器/卷、`verify-v5/`、`v4-selfcheck/`、`v5-selfcheck/`。
- **卫生事件（唯一偏差，已修复两次）**：`importlib` 加载 `v6-selfcheck/make_v6.py` 时在该目录下生成
  `__pycache__/make_v6.cpython-314.pyc`（07:20 与 07:25 各一次，第二次由 H9 复跑触发）。两次均已删除；
  已在 `scripts/h9_repro.py` 顶部设 `sys.dont_write_bytecode = True` 并在末次复跑确认不再生成。
  现在 `find -newer` = **0 个文件**。**残留仅 `v6-selfcheck/` 目录的 mtime**（无任何文件内容改动）。

---

## 8. 复现命令

```bash
cd /private/tmp/r84-spec/verify-v6

python3 scripts/a0_a1_leafdiff.py      > out/a0-a1-leafdiff.log   # A0/A1
python3 scripts/a2_hunks.py            > out/a2-hunks.log         # A2（20 hunk）
python3 scripts/b1_truth_table.py      > out/b1-truth-table.log   # B1/B2（28/28 vs 27/28）
python3 scripts/b3_band_scan.py        > out/b3-b4-scan.log       # B3/B4（旧带仅 CC-6；CC 钉复算）
python3 scripts/c1_c2_a21.py           > out/c1-c2-a21.log        # C1/C2 + H1(24/24)
python3 scripts/e_r4_e3.py             > out/e-r4-e3.log          # D1/D2/D3 + E1/E2
python3 scripts/f_r5_thresholds.py     > out/f-r5-thresholds.log  # F1/F2
python3 scripts/h3_clauses.py          > out/h3-clauses.log       # H3
python3 scripts/h4_h5_orders.py        > out/h4-h5-orders.log     # H4/H5
python3 scripts/h6_mutations.py        > out/h6-mutations.log     # H6（57/57）
python3 scripts/h7_redline.py          > out/h7-redline.log       # H7
python3 scripts/h8_legs.py             > out/h8-legs.log          # H8
python3 scripts/h9_repro.py            > out/h9-repro.log         # H9（声明清单）
python3 scripts/h9b_repro.py           > out/h9b-repro.log        # H9（纯 opcode 重建，独立路径）
python3 scripts/i_soak.py              > out/i-soak.log           # §2.1
python3 scripts/i_x1.py                > out/i-x1.log             # §2.2/§2.3
python3 scripts/i_stats.py             > out/i-stats.log          # §2.4/§2.6
python3 scripts/i_fisher_cost.py       > out/i-fisher-cost.log    # R-10 / §9
python3 scripts/i_mc.py                > out/i-mc.log             # R-E 的 MC
python3 scripts/h7_grid.py             > out/h7-grid.log          # H7 的 (slow,p) 放宽网格
bash    scripts/snapshot.sh            > out/snapshot-post.txt    # J1
```

依赖：Python 3.14（标准库即可；无 numpy/scipy）。`scripts/` 内 `v6merge.py` 是我自写的 §0.4 合并器，
`asrt.py` 是按 `assertion_eval_contract`（`__builtins__={}`）自写的求值器。

---

## 9. 一句话结论

v6 的 6 条报告项**逐条真修**：R1 的带改成无上界的「>1.20 且未触发灾难闸」，从文本字面实现即
28/28 命中它自己的真值表（v5 只有 27/28，且在第 6 行把 +60% 恶化判 PASS）；R2/R3/R4/R5/R6 都能
用我自己的脚本给出机检证据。**除声明的 22 处替换外没有任何语义移动**——v5→v6 合并树叶子 diff
恰为 6 个声明叶子（0 增 0 删），行级 20 个 hunk 全部可归类，且 v6 可由「v5 + 22 处替换」逐字节重建。
七条报告项都是措辞/计数口径/未定义模型的精度问题，不改变「这 6 条是否修好、其余是否未动」的答案。
