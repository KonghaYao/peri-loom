# r84 判据增量修订版 v7

> **v7 修订（唯一一次语义改动）**：`performance.preregistration_v84.rule_8_commit_message`
> 的臂字符类 `[CF]` → `[ACF]`（即 `arm` 分组只允许 C 或 F 改为允许 A、C 或 F）。v6 的正则**与自身臂表互斥**：
> `performance.scenarios[0]`（F1 json）与 `[1]`（F1 pb）的 `arms = ["A","C","F"]`，
> `legs_order_round1/2` 各 6 条 ⇒ 每协议每轮 2 条 A 腿、两轮两协议共 **8 条 A 腿（84 腿的 9.52%）**，
> 而 A 臂是**必需臂**（`legs_order` 要求；`performance.arm_environment_rules` 第 3 条要求把
> `PERI_SESSION_VALIDATION_LOCAL=0` 实际观察并写入 `leg.txt`，`void_conditions` 反向要求 C/F 臂
> 不得出现该变量；Gate 0 用 A 臂证明 `validate_session ≈ 1.0/请求`）。
> 按 v6 字面，忠实执行的 campaign 会让 G6.11/G6.10 对这 8 条腿必然 FAIL，进而
> `NOT_PROVEN(NP-VOID)` / `merge_allowed=false`。本修订**只**放宽臂的字符类，`scenario`、`round`、
> `index`、`criteria_sha16`、`freeze`、锚点与 `legs=(?P<n>[0-9]+)` 全部逐字不变；`index` 仍是
> `[1-4]`，对每个场景的每臂每轮腿数都够用（F1 2、L1 2、B1 4、H1 2、X1L 1、W1 2、SOAK 0、X1S 4 ⇒
> 最大 4 = `[1-4]` 的上界）。
> **v6 原文保留**：`/private/tmp/r84-rulings/frozen-facts.md` 与 `/private/tmp/r84-rulings/FO-rulings.md`
> 是历史证据、记录的是 v6 文本，本轮**未修改**；它们的 v6 正文字面与 v7 的唯一差异就是本条字符类。
> 逐条落点与影响面见同批 `v7-changelog.md`。
>
> 状态：设计草案（只读产出）。本文件不冻结任何东西、不改写 R83 的任何判决、不触碰仓库、不起栈。
>
> 修订基线（v6）：v5 `/private/tmp/r84-spec/r84-criteria-delta-v5.md`（2,525 行 / 215,541 B /
> sha256 `260f49b8c14e12d3f3d7f6b880a37cb44c0f73edc71e659d1b7225e09aba083a`）。
> **v6 只修 v5-audit 的 6 条报告项 R1–R6**（0 阻断）。其中 R1 是判据仪器的实质缺陷：
> NP-TAIL 的「带」写成 `∈(1.20,1.50]`，与 §6.2 真值表第 6 行（`slow=1.60, p=0.02` ⇒ NP-TAIL）
> 冲突——按字面实现会给 +60% 的 slow_rate 恶化判 **PASS**。v6 只让散文向真值表对齐：
> 不改任何阈值（1.20/1.50/0.01 保持原值）、不改样本量/腿数/口径、不改 §6.2 真值表、
> 不回退 v4/v5 的任何成果、不新增也不复活任何批准通道。逐条落点见 §0.1.2 与同批的
> `v6-changelog.md`；证据在 `v6-selfcheck/out/`。
>
> 修订基线：v4 `/private/tmp/r84-spec/r84-criteria-delta-v4.md`（2,394 行 / 199,251 B /
> sha256 `c0543626c403c51631e74e558e1531a0bb0d41628403f42255975fdfebd10c78`）。
> v5 **只做两件事**：(a) 修 v4-audit 的唯一阻断 **P1**（A22 恒真 + `soak`/`non_inferiority_latency`
> 两个门对象缺 `not_proven_reasons`）；(b) 逐条处置 v4-audit 的 **10 条报告项**
> （E2/E3/E4/E5/E6/E7/E8/A6/G2/样本集字段名白名单）。**不回退 v4 已验证为真的成果、不放宽任何阈值、
> 不新增任何批准通道。** 逐条落点见 §0.1.1、§11.4 与同批的 `v5-changelog.md`。
>
> 上游审计（v5 的直接依据，全部对 v4）：
> - V4 `/private/tmp/r84-spec/verify-v4/v4-audit.md`（349 行 / 30,130 B / `96c0e18d…`，**PARTIAL**，
>   1 阻断 P1 + 10 报告项；P1 的变异证据见其 §6 E1）
>
> 上游审计（对 v3；v4 已处置，v5 不回退）：
> - V-A `/private/tmp/r84-spec/verify-vA/vA-audit.md`（297 行 / `85b6be7d…`，PARTIAL，5 阻断）
> - V-B `/private/tmp/r84-spec/verify-vB/vB-recompute.md`（408 行 / `bfbadaa7…`，PARTIAL，1 阻断 + 13 报告项）
> - V-C `/private/tmp/r84-spec/verify-vC/vC-audit.md`（372 行 / `bc7cf9e2…`，**FAIL**，10 阻断 + 18 报告项（其审计报告的 R1–R18）+ 4 无法判定）
> - V-D `/private/tmp/r84-spec/verify-vD/vD-recompute.md`（427 行 / `93e30cb4…`，PARTIAL，2 阻断 + 16 报告项）
>
> 本轮只读：未起栈、未构建、未测量、未改仓库。全部数值是对 `$D/legs/**` 的纯 python3 重算
> （`$D = /private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive`，
> worktree HEAD `f75ff67a`；**性能腿不在判据冻结提交 `ea63e9f6` 内**，见 §1.1），复现命令见附录 A。
>
> **数值政策（v5）**：v4 的全部数值原样保留（v4-audit 逐位复现了 60 余个数字；v5 自检台
> `v5-selfcheck/keynumbers.py` 对同一批数字逐字检查）。v5 只改两处**被 v4-audit 证明不可复现/不精确**
> 的数值文本：① `8.13%` → `7.27%`（报告项 E5；加性模型 df=5 复算：SSE=0.026416，
> `sqrt(SSE/5)=7.2685%`，见 `v5-selfcheck/out/sigma-additive.log`）；② R-10 的 `62.5%` 单点 →
> `62.8%–64.1%`（报告项 A6；精确超几何 64.12% @F=2074，F=2072/2073 → 62.83%/63.48%，
> 见 `v5-selfcheck/out/fisher.log`）。其余数字一律不动。
>
> **篇幅说明**：无硬上限。v5 相对 v4 只新增 §0.1.1、§11.4、§13.14 与少量行内说明；附录 C 仍是
> 26 个 op + 24 条断言，且由 v5 自身的 JSON 块承载，两处不可能漂移。§4 的其余对象仍以
> 「四元组表 + 机读对象见附录 C」处理。

---

## 0. 判决摘要与阅读顺序

### 0.1 相对 v3，这版改了什么（一表）

| 项 | v3 | v4 | 性质 |
|---|---|---|---|
| NP 原因标签 | 门级**求值顺序**决定标签；参考实现先 CI 后 tail，§4.0.4 序相反 | **收集全部未满足原因 → 取 §4.0.4 序的最小元**（`reduce_reasons`）；参考实现同构 | 唯一性（V-C B1） |
| NP 原因闭集 | 5 个 ID，但触发器里出现 `not_run` 与「采集缺失」 | **6 个 ID**（新增 `NP-NOT-RUN`）；「采集缺失」→ `NP-INSTRUMENT`；每条 R83 触发器都有映射 | 唯一性（V-C B2） |
| V10 | 同时在 `void_conditions` 数组里、又被声明「不是 void」 | **移出 void**：`performance.instrument_conditions_v84` 单列；`void_conditions` 保持 R83 的 9 条不动 | 唯一性（V-C B3） |
| 附录 C 的路径 | 3 个 path 在 R83 树中不存在；9 个冻结 path 合并后悬空；B1 样本量四处矛盾 | **26 个 op，全部 path 在 R83 树中实测存在**；替换对象保留 `rule`/`note`/`pass_function`/`driver`/`pacing_rule`；补丁同步 `scenarios[3]`/`sample_count_check`/`sample_sizes` | 可执行性（V-C B4/B5） |
| 合入通道 | 声称「NOT_PROVEN 一律不得合入」，但 `verdict.round_rules[6]` 未改 | 新增 op 覆盖 `verdict.round_rules[6]` + `verdict.merge_policy_override_v84` 声明优先级；`self_consistency.checked[18].ruling`（id=`SC-21`）的同一措辞由其覆盖 | 红线（V-C B6） |
| `post_merge_assertion` | 断言 #5 不可满足（两份 percentile 文本不等） | percentile 只留**一份规范文本**（两处逐字相同）；断言全部改为可 `eval` 的表达式，**24 条全部实测为真**（v5：A22 已由恒真式改为三门闭集比对，并做 3 次非法值 + 3 次删字段变异；24/24 的逐条实跑与 6 次变异证据见 `v5-selfcheck/out/assertions.log`） | 可执行性（V-C B7；v5 修 P1） |
| 步 0 vs 步 8 | CC 缺失时「全门 PASS」与「NP-REPORTING」同时命中，前者可合入 | 决策过程改为 **4 阶段**（全局前置 / 每门每轮 / 门级聚合 / performance 聚合）；`reporting_ok=false` 在聚合阶段**先于 PASS** 且**不覆盖 FAIL** | 唯一性（V-C B8） |
| soak 的 429 | 同时落 `pass_rule`（键集 ⊆ {'200'}）与 `void_rule` | **记录级分类先行**：任一 void 类记录 ⇒ 该腿 void、不进入任何统计量求值；腿级 summary 只对无 void/fail 记录的腿做交叉核对 | 唯一性（V-C B9） |
| B1 记录分类 | §4.0.3 只认 `status/ok/error`，B1 raw 是 `status/outcome/error_code` | 新增 §1.3：B1 与 X1L 的分类映射（实测字段），并声明 `record_type=="concurrency_metrics"` 的记录不参与分类 | 可执行性（V-C B10） |
| G5 的 launcher 检查 | 引 `launcher-stop.json`（`legs/` 下不存在）与同名布尔（72/72 为 `null`） | 改为 `meta.launcher_stop.{outcome,reason,unresolved_operations}` 的实际取值，明写「`terminal_proof_written` 是 `null`，不得读作布尔」 | 可执行性（V-D B-1） |
| §6.2 唯一性论证 | 「4 要求**无**有效腿集」与步 4 正文相反 | 改为「4 要求**存在**完整有效腿集」；并给 4 阶段的互斥性证明 | 自洽（V-D B-2） |
| slow_rate 闸的功效 | 「真实比 ≥1.08 时 Fisher p<0.01 概率 >99%」 | 改为**实测** 62.5%（n=12,800/臂、基线 0.15、单侧 α=0.01）；`>99%` 需比值 ≈1.14–1.15（v5 按 v4-audit A6 更正为 62.8%–64.1%，见 §0.1.1） | 数值错误（V-D R-10；v5 报告项 A6） |
| 路径文法 | v3 用 `scenarios[id=X1.concurrency]` 这类非标准 path | 新增 §0.4：`key[index]` 文法 + 解析/写入语义；全部 op 只用**数字下标**与普通键 | 可执行性 |
| `freeze.txt` 自哈希 | G1 要求 6 个文件（含 freeze.txt）比对 freeze.txt 自身哈希 | G1 只比对 **5 个内容文件**；`freeze.txt` 显式豁免自哈希（其完整性由 `freeze_commit` + tag 对象承担） | 可执行性（V-C R2） |

### 0.1.1 相对 v4，这版改了什么（v5；1 条阻断 + 10 条报告项）

**只做修复，不改门槛。** 下表每行的「证据」都是 `v5-selfcheck/` 中可执行脚本的输出文件；本节的任何
「已校验/实测」都不允许只停留在散文（v4 的 P1 就是这样漏过一轮审计的）。

| # | v4 位置 | v4 的问题 | v5 处置 | 证据（v5-selfcheck/out/） |
|---|---|---|---|---|
| **P1** | 附录 C `post_merge_assertions[21]`（A22） | 表达式尾部 `… if False else True` ⇒ **恒真**；且 `soak` / `non_inferiority_latency` 门对象根本没有 `not_proven_reasons` 字段，正确写法会 KeyError | op4（soak）补 3 元闭集、op5（non_inferiority_latency）补 5 元闭集；A22 改为三门逐个 `all(sorted(gate) == sorted(closure))`；自检台对三门各注入 `["BOGUS"]` 与「删字段」共 6 次变异 | `assertions.log` |
| E2 | 附录 C 块外散文（`语义` 段） | 「每条的 path 都指向原始树，互不引用」与块内 `ordering`「相对上一条应用后的树」字面矛盾 | 散文改为与 `ordering`/§0.4 同义，并写明「无 delete、无同父数组先增后删 ⇒ 两种读法逐字节等价；A01 双序验证」 | `merge.log`（`A01` 与双序哈希） |
| E3 | 附录 C 块外散文 | 「只允许 replace/add/delete」与 `op_kinds_allowed=["replace","add"]` 不一致 | 散文改为「只允许 replace/add；delete 语义见 §0.4 但本清单不使用（计数 0）」 | `merge.log`（kinds 13/13/0） |
| E4 | `verdict.merge_policy_override_v84`（op25） | 字符串 + 散文优先级；SC-21 靠自指豁免，checker 无法机械推出 | 改为对象：`priority` / `policy` / `superseded_paths`（唯一白名单）/ `whitelist_rule` / `checker_consumers`；A19 断言残留措辞路径集合 **等于** 白名单 | `merge.log`、`assertions.log`（A18/A19） |
| E5 | §2.4、§11.3 R-3 | 「加性模型（df=5）会得到 8.13%」无法复现 | 改为 **7.27%**，附 SSE=0.026416、`sqrt(SSE/5)=7.2685%` 与复算脚本 | `sigma-additive.log` |
| E6 | op26 `scenario_sample_size_note` | R83 的 `→`/`×` 被 ASCII 化为 `->`/`x` 且未声明 | 恢复 `100 → 50`、`13×429`、`8×500`、`2 腿 × 20`、`4 腿 × 60`（只改排版，数字与语义不变） | `merge.log`（该字段逐字比对） |
| E7 | op4 `concurrency_x1.rule` | 丢失 `CI 下界 ≥ 0.80` 字面（值仍在 `X1-P2`/`thresholds`） | `rule` 补回「吞吐 cluster-bootstrap 95% CI 下界 >= 0.80（X1-P2）」 | `thresholds.log` |
| E8 | §4.2 `pacing_rule`、§9 | pacing 从「允许调块间隔」收紧为「不允许调整」，但 §9 的 22/36 min 预留未说明 | §9 加「pacing 收紧后的预留」段；新增 §13.14；§4.2 加容量后果说明 | 文档 §9/§13.14；`merge.log` |
| A6 | §0.1、§11.3 R-10 与 ⑤、§13.6 | `62.5%` 单点表述 | 改为 `62.8%–64.1%`（精确 64.12% @F=2074；F=2072/2073 → 62.83%/63.48%）；`62.5%` 只作为 v4 历史值出现（仅用于标明被更正的旧值，不作为 r84 的功效值） | `fisher.log` |
| G2 | §10 G2 | 要求 `summary.blocks` warmup/timed == 4/16，但 B1 腿没有 `summary.blocks`（X1L 也没有） | 限定为 **仅 X1S 腿**（`soak/summary.json`）；X1L/B1 只有 `summary.json`，不适用 | `legs-shape.log` |
| 白名单 | `statistics_v84.gate_sample_set_declaration` | 只说「用 `sample_set` 即无效」，未给合法字段名清单；Gate 0 的 check 块用 `inputs`/`rule` | 新增 `sample_set_field_whitelist=["gate_sample_set","ci_sample_set"]`；声明非门禁对象用 `inputs`/`rule`/`statistic`；自检台对合并树做递归键扫描 | `sample-set.log` |
| 自检补充 | 附录 C `assertion_eval_contract` | 表达式实际用到 `THRESHOLDS_JSON`（A03）与 `NOTFOUND`（A17），但契约的 globals 未列 ⇒ 按字面实现会 NameError | 契约补这两个名字（只补契约，不改断言语义） | `assertions.log`（globals 清单） |

其余 v3 已真修的 4 条**不回退**：X1S 记录 schema（§1.2）、内容寻址锚（§4.4）、CC 机检（§0.2 + op）、
删除并替换 `cold` 检查（§4.1.3）。三处正确收紧原样保留：内容寻址锚、void 条件不含分支 tip、`anchor_must_not_block_evidence`。

### 0.1.2 相对 v5，这版改了什么（v6；0 阻断 + v5-audit 的 6 条报告项）

**只修报告项，不改门槛，不动 §6.2 真值表。** v5 的独立审计是
`/private/tmp/r84-spec/verify-v5/v5-audit.md`（266 行 / 25,148 B / `c42c3794…`）：**0 阻断、6 条报告项**。
v6 逐条处置这 6 条，没有任何其它语义改动；每条都落成可执行检查（证据在 `v6-selfcheck/out/`）。

| # | 位置（v5 行） | 问题 | v6 处置 | 证据（v6-selfcheck/out/） |
|---|---|---|---|---|
| R1 | §4.0.4 / §4.1（581/615/669/1772/1795；op 值 2106/2351） | `NP-TAIL` 的带写成 `∈(1.20,1.50]`，与 §6.2 第 6 行（`slow=1.60, p=0.02` ⇒ `NP-TAIL`）冲突；按字面实现会给 +60% 的 slow_rate 恶化判 **PASS** | 改成「`slow > 1.20` 且**未触发**灾难闸（`slow > 1.50` 且 `p < 0.01`，由 `X1-F5` 在 B4 先判 FAIL）」；阈值 1.20/1.50/0.01 **一个不改**；§6.2 真值表**一字未动** | `r1-nptail.log`（v6 字面实现 28/28；v5 原文实现 27/28，唯一差第 6 行） |
| R2 | 断言 A21（2504/2505） | `desc` 说「优先序唯一」，但 `check` 是集合相等 + 长度，对顺序不敏感（对调 `NP-TAIL`/`NP-EFFICACY` 仍 True） | 改为**有序字面列表**相等；三门闭集改成 `reason_priority` 的过滤子序列（顺序与 B6 的 `priority.index` 同源，不出现第二处定义） | `r2-priority.log`（仅换序 ⇒ False；正确值 ⇒ True；全树无第二处排序定义） |
| R3 | op08 `sample_count_check`（1992） | `×` 被 ASCII 化成 `x`（E6 只修了 P48） | 恢复 `×`（4 处），数字与语义不变 | `r3-typography.log`（`×` 计数与 R83 一致；manifest 59/59 零悬空） |
| R4 | §1.2 的 E3 注释（250） | 写「跨 4 腿 12 块」，但 R83 每格只有 **2 腿 6 块**；4 腿读法复现不出 §2.1 的四个值 | 改为 `2 腿 × 3 块`，并写明数据源（哪 8 条腿、哪些块）与 r84 的 4 腿/12 块的区别 | `r4-e3.log`（0.8675/0.8913/0.9124/0.9048 逐位命中；4 腿读法得 0.8902/0.8977） |
| R5 | 断言 A03 + `assertion_eval_contract`（2414/2415/2523） | 若 `THRESHOLDS_JSON` 取成合并树里的阈值，A03 退化成 `x == x` | A03 改成与**内联的 40 项字面量表**比较（再与 `THRESHOLDS_JSON` 比较）；契约把来源钉死为「随文档冻结的字面量表 / R83+op 重放」，并**禁止从 `root` 取值** | `r5-threshold-source.log`（改坏任一阈值 ⇒ False；即使把 `THRESHOLDS_JSON` 绑成 `root` 也 ⇒ False） |
| R6 | §9（1188/1205） | 「1,415 s」没写数据来源；`meta.*_utc` 整秒戳给 1,409.0 s | 写明来源 = `legs/campaign.log` 腿边界，并标注与 `meta.*_utc` 的 6.0 s 差异及原因（72 腿中 66 条相等、6 条一端差 1 s，整秒截断累计） | `r6-cost.log`（1,415.0 s / 26.100 min / 2.517 min / 71 间隔中位 2.00 s；meta 1,409.0 s） |

**不变量（v6 未触碰）**：`0.90 / 0.80 / 1.10 / 1.35 / 1.30 / 1.20 / 1.50` 与 40 项 `thresholds` 逐项不变；
B1 20→60、2→4 腿不变；X1 p50/slow、B1 p50/p75/tail 三闸不变；`soak.pacing_rule` 不变；
两条 NOT_PROVEN 批准通道仍为「已删除」状态（未复活、未新增）；`retest_rule` / `void_conditions` /
`fail_conditions` / `retention` / `round_rules[0..5,7,8]` / H1 / W1 逐字不变；§6.2 的 28 行真值表
与 §4.0.1 的四阶段（A→B→C→D）**一字未动**（R1 只让散文向真值表对齐）。

**证据指针**：正文里形如 `v5-selfcheck/…` 的引用保留为 **v5** 的证据出处（历史）；v6 的同名检查与
全部新证据在 `v6-selfcheck/out/`，脚本一一对应，逐条映射见 `v6-changelog.md` 第 1 节与第 4 节。

### 0.2 r84 的结论上限（**规范性**；CC-1..CC-6）

以下 6 项是 `performance.conclusion_ceiling_display` 的**权威文本**。
报告首页必须在**前 120 行内**包含标记块 `<!-- r84-conclusion-ceiling:begin -->` …
`<!-- r84-conclusion-ceiling:end -->`，块内逐字为这 6 项；规范化方式与 sha256 见同名字段。
缺失、次序错误或块哈希不符 ⇒ 见 §10 的 `G8` 与 §4.0.4 的 `NP-REPORTING`。

1. **CC-1** 能证明：当 X1 判 PASS 时，可断言「不存在 ≥13.3% 的吞吐退化」（误判概率 ≤5%）。13.3% 是线性近似；精确蒙特卡洛边界为 12.94%，对外只用更保守的 13.3%。
2. **CC-2** 不能证明：不存在 ≥10% 的吞吐退化。真实 10% 退化仍有 25.0% 概率被判 PASS（参数化蒙特卡洛 24.45%，非参数腿级 bootstrap 25.00%）；10%–13.3% 是判据的分辨盲区。
3. **CC-3** 不能证明：不存在 10%–17.6% 的尾延迟（p95）退化；不能证明 p99 级尾部无回归（p99 只报告）。p95 的 PASS≤5% 边界为 15.2%–15.4%。
4. **CC-4** 不能证明：任何容量、SLA、并发扩展性结论。c1/c4/c16 全部只报告，且本仪器在 500 rps 配额下的计时占空比为 7.8%–10.2%（含预热 10.6%–12.4%；16 个 84–397 ms 的突发，块间 1.2 s），不是连续窗口。
5. **CC-5** 若 Gate 0-X1 或 V10 判仪器不合格，X1 与 soak 只能判 NOT_PROVEN(instrument)，本轮不产生任何 X1/soak 结论；此时不得引用任一门的 PASS 作为合入依据。
6. **CC-6** 不能证明：系统整体不衰减。soak 只对 F 臂的绝对衰减 ≥0.90 作断言（三个口径都必须满足），且该门在 R83 观测值附近本身约有 55%–66% 概率因窗口噪声判 FAIL；B1 的 PASS 不能排除 11.03% 的延迟退化；slow_rate 比落在 (1.20,1.50] 时无结论。

机器可读形态（权威）：见附录 C 的 op O19（`performance.conclusion_ceiling_display`）。

**规范化与拼接规则（唯一）**：对每条 `text` 做「把连续空白（含换行）折叠为单个空格 → strip → 末尾追加
一个 LF」得到 `norm(text)`（UTF-8）；`normalized_sha256 = sha256(norm(text))`；**块 = 6 段 `norm(text)`
按 CC-1…CC-6 顺序直接连接，不加任何分隔符**；`block_sha256 = sha256(块)`。
块 = `0c35cbd98c2d79cdfdbbacb9b6cda00e434a9ce4667b3abd1027c6f50071873d`（**1,335 B**，V-C 已独立复现）。
6 项 `normalized_sha256` 见 op O19 与 §0.2 的各条（v5 逐项复现见 `v5-selfcheck/out/cc.log`；v4 时为 `v4-selfcheck/cc.py`）。

**三条口径澄清（不改变 CC 文本，只约束解释；V-D R-5、V-C R11）**：

1. CC-4 的「16 个 84–397 ms 的突发」是**每腿**的计时块数；全批是 **128 = 8 腿 × 16**。
2. CC-6 的「约有 55%–66% 概率判 FAIL」是**下界**（三口径合取只增不减），引用时必须写「至少」。
3. CC-6 的「11.03% 的延迟退化」隐含**均匀倍数退化**（整条分布同乘一个因子）的假设；
   非均匀退化（只有部分请求变慢）不在该数字覆盖范围内。
4. CC-1/CC-2/CC-3 的概率是**参数化/非参数蒙特卡洛**给出的近似；报告引用时必须带「约」。所有「能证明 /
   不能证明」都受 CC-4 的仪器边界约束（不是连续窗口，且本仪器不在饱和区）。

### 0.3 本文件的边界

- 不改写 R83 的 `FAIL / PARTIAL` 判决。r84 若开跑，是**新目录 + 新 freeze + 新腿集**。
- 用 R83 的 8 条持续腿按 v3 公式重算**只作可行性/Gate 0 依据**，不构成对 R83 的重判。
- 不触碰耐久时点、审计链语义、隔离/fail-closed、配额、协议帧。
- 本版**不新增任何门槛放宽**；凡「看起来该放宽」的位置一律改为收紧或如实披露（§13 列出
  无法在不放宽前提下闭合的项）。

### 0.4 路径文法与 op 执行语义（**规范性**；附录 C 的唯一执行语义）

「纯机械执行器」指：不做语义推断、不按名称猜目标、任何 path 解析失败即整体合并失败。语义如下。

**文法**（只允许这一种；v3 的 `scenarios[id=X1.concurrency]` 选择器形式在 v4 中被禁止）：

```
path     := segment ( "." segment )*
segment  := key | key "[" index "]" | "[" index "]"
key      := [A-Za-z_][A-Za-z0-9_]*
index    := "0" | [1-9][0-9]*
```

**解析**：从 `criteria.json` 的根开始；`key` 段要求当前值是 object 且键存在；`[i]` 段要求当前值是 array
且 `i < len`。任一步不满足 ⇒ 该 op 失败 ⇒ **整个合并失败**（不得跳过、不得回退到模糊匹配）。

**写入**：

| op | 前置 | 语义 |
|---|---|---|
| `replace` | path 已存在 | 用 `value` 替换该节点，允许类型变化；不得改变父容器的类型 |
| `add` | object 键**不存在**，或 array 且 `index == len` | 新增键；或向 array **追加**（`index > len` 视为错误） |
| `delete` | path 已存在 | **r84 不使用**（会移动数组下标、使后续 op 的 path 失效）。本清单 delete 计数 = 0 |

**顺序**：按 `operations` 数组顺序逐条应用；每条 path 都相对**上一条应用后的树**解析（等价于相对 R83
原始树 + 前序 op 的影响）。因为本版不含 delete 且不对同一父数组做「先增后删」，两种读法结果相同；
`post_merge_assertions` 会同时用「顺序应用」和「每条都对原始树解析」两种方式验证并断言结果一致。

**不变量**：合并只使用 `replace`/`add`，因此 **R83 已有的键只会在被显式 `replace` 时改变**；
未被 op 触及的键逐字节保持 R83 原值。`post_merge_assertions` 用哈希钉住四个必须逐字不变的键
（`soak.pass_function`、`verdict_rules.retest_rule`、`fail_conditions`、`void_conditions`）。

**与 R83 `clauses` 体系的相容性（新增检查）**：R83 的 `clauses.items[*].mirrors[*]`（`criteria.json`
部分）与 `clauses.pinned[*]` 在合并后必须仍然成立。`v5-selfcheck/merge.py` 逐条验证（v4 时为 `v4-selfcheck/clauses_check.py`）：
**101 条镜像 token 全部命中、22 条哈希钉的句子全部仍在该 path 上**（0 失败）。
这条检查是 B5 的机制保证——它证明「整块替换三个门」没有打断 R83 自己的 clause 契约。

### 0.5 v3 章节 → v4 章节映射（供 diff）

| v3 | v4 | 说明 |
|---|---|---|
| §0.1 / §0.2 / §0.3 | §0.1 / §0.2 / §0.3 | §0.1 换成「相对 v3」；§0.2 文本不动，只补拼接规则与正确交叉引用 |
| — | §0.4 / §0.5 | 新增路径文法（规范性）与本映射 |
| §1.1 / §1.2 | §1.1 / §1.2 | §1.1 补「性能腿不在冻结提交内」；新增 §1.3（B1/X1L 记录 schema） |
| §2.1–§2.6 | §2.1–§2.6 | 数值全保留；8 处标注修正（V-D R-3/R-4/R-5/R-6/R-8/R-9/R-11/R-12） |
| §3 | §3 | 不变 |
| §4.0–§4.5 | §4.0–§4.5 | §4.0.1 改 4 阶段；§4.0.3 增 B1 映射；§4.0.4 改 6 ID + 归约函数；§4.0.5 增优先级 |
| §5 / §6 / §7 / §8 / §9 | §5 / §6 / §7 / §8 / §9 | §6.2 唯一性论证重写、真值表 22 → 28 组；§9 补成本推导 |
| §10 | §10 | G1 豁免自哈希、G2 用 `leg_index`、G4 的 6 ID、G5 的实际字段、G7 的腿数与数据源、G8 命名规则；新增「G1–G7 失败的判决映射」 |
| §11 | §11 | 换成「vC/vD 42 项处置表」 |
| §12 | §12 | 新增「X1 仪器换装」一行并修正 §12 的判定措辞 |
| §13 | §13 | 更新未闭合项（含新增 4 条） |
| 附录 A/B/C | 附录 A/B/C | C 改为 26 个可执行 op + 24 条 `post_merge_assertions` |

v4 → v5 的映射：**不新增/不删除章节号**；只在 §0.1 之后插入 §0.1.1、在 §11.3 之后插入 §11.4、
在 §13.13 之后插入 §13.14，其余章节的编号与表格结构不变（v5 的改动逐条见 §0.1.1）。

---

## 1. 复核方法（只读、可复现）

### 1.1 数据来源

| 用途 | 文件 | 实测形状 |
|---|---|---|
| X1S / soak 原始样本 | `$D/legs/soak-json-pipeline-{C,F}-r{1,2}-{1..4}/soak/raw.jsonl` | 8 腿 × 4,000 行；键集 `{block,bytes,duration_ns,error,offset,ok,status,worker}` |
| 块墙钟与吞吐 | 同腿 `soak/summary.json` → `blocks[]` | 20 块 × 200 请求；`blocks[i] = {block,warmup,requests,failures,first_failure,wall_ms,throughput_qps}` |
| 连接/校准 | 同腿 `soak/summary.json` → `calibration`、`block_gap_seconds`、`initial_refill_seconds`、`concurrency` | `{requests:8,failures:0}`、`1.2`、`1.5`、`8` |
| 腿级计数 | 同腿 `meta.json` → `status_counts`、`outcome_counts`、`timed_seconds`、`scenario`、`kind` | `{"200":3200}`、`{}`、`29.79–30.42`、`SOAK.c8`、`performance-leg` |
| 错误统计 | 同腿 `soak/summary.json` → `timed.{status_counts,error_codes,failures,requests}` | `{"200":3200}`、`{}`、`0`、`3200` |
| 旧仪器 X1 | `$D/legs/x1-json-pipeline-*/raw.jsonl` + `meta.json.x1_levels[].harness_line` | 4 级 × 50 请求/腿；raw 每腿 **204 行** = 200 请求记录 + 4 条 `record_type=="concurrency_metrics"` |
| B1 | `$D/legs/b1-json-pipeline-*/raw.jsonl`（`phase=="timed"`，`duration_ms`） | 8 腿 × 20 样本（共 **160** 条 timed）；字段集见 §1.3 |
| 冻结原文 | `$D/criteria.json:1649-1734`、`:1200-1210`、`:745` | 逐字比对 |

**证据链事实（V-D R-1，必须写进 r84 的 `freeze.txt`）**：`ea63e9f6` 是 **criteria 冻结提交**，只含 83 个文件、
**不含 `legs/`**；性能腿由后续提交 `fe971a0f` 引入，worktree HEAD 为 `f75ff67a`（`ea63e9f6` 的后代，
工作区干净）。因此：

- `criteria.json` 的行号引用对冻结件成立（worktree 版 sha256 `9e88918e…06af3` / 356,075 B / 6,319 行，
  与 `freeze.txt` 自声明一致）；
- **但「腿也在冻结提交里」是错的**。r84 的 `freeze.txt` 必须分两段写：「判据冻结」（5 个内容文件的
  sha256/lines/bytes + 提交 sha）与「证据提交」（`evidence_head` 与逐腿 commit 链，允许在冻结后追加）。
  `rule_7` 只对前者求值（§4.4）。

### 1.2 「持续窗口腿记录」schema（**全篇唯一合法 schema**）

X1S 与 soak 共用 `sustained_c8_driver.py`，其记录由 `run_request()`（driver `:65-95`）产生，
worker 线程补三个字段（driver `:152-155`），逐行写入 `legs/<leg_id>/soak/raw.jsonl`：

| 字段 | 类型 | 单位 | 来源 | 语义 |
|---|---|---|---|---|
| `duration_ns` | int | 纳秒 | `time.perf_counter_ns()` 差值 | 单条 pipeline 请求的端到端墙钟 |
| `status` | int | — | HTTP 状态码（`0` = 传输异常） | 200 表示 HTTP 层成功 |
| `bytes` | int | 字节 | `len(raw.body)` | 响应体长度 |
| `ok` | bool | — | driver 判定 | HTTP 200 且 1 条 execute 且 `rows==1` 且无 pipeline 级拒绝 |
| `error` | str | — | driver | `""` 或 `TypeName` / `http_<code>` / `decode` / `row_count` / pipeline `error_code` / `rejected` |
| `worker` | int | — | 线程号 | `0..7`（客户端 id） |
| `block` | int | — | 块序号 | `0..19`；`0..3` 为预热块，`4..19` 为计时块 |
| `offset` | int | — | 块内序号 | `0..24` |

**不存在**的字段：`duration_ms`、`phase`、`outcome`、`connection_reused`、`p50(leg)`（需现算）。
任何公式**只允许**引用上表字段、`summary.json` 的 `blocks[]/calibration/block_gap_seconds/
initial_refill_seconds/concurrency/timed/error`、`meta.json` 的 `status_counts/outcome_counts/
timed_seconds/scenario/kind/leg_id`，以及由它们算出的派生量。

派生量（全篇共用；分位一律线性插值，见 §4.0.5 `percentile_definition`）：

```python
def pct(xs, q):                      # 判据内唯一允许的分位实现
    ys = sorted(xs); n = len(ys); pos = (n-1)*q
    lo = int(pos); hi = min(lo+1, n-1); f = pos - lo
    return ys[lo]*(1-f) + ys[hi]*f

def slow(rs_leg):                    # rs_leg = 该腿 3,200 条计时记录的 duration_ns
    p50 = pct(rs_leg, 0.5)
    return sum(1 for d in rs_leg if d > 4*p50) / len(rs_leg)

def decay_E1(legs):                  # E1：请求池化；返回时长比 first/last = 吞吐 last/first
    F = L = 0
    for leg in legs:
        for w in range(8):
            rs = sorted([r for r in rows(leg) if r["block"] >= 4 and r["worker"] == w],
                        key=lambda r: (r["block"], r["offset"]))
            assert len(rs) == 400
            F += sum(r["duration_ns"] for r in rs[:80])     # 第 1-80 条
            L += sum(r["duration_ns"] for r in rs[320:])    # 第 321-400 条
    return F / L
# E2 = mean over legs of decay_E1([leg])
# E3 = mean(最后 3 个计时块 throughput_qps，跨 2 腿 6 块) / mean(最前 3 个，同 6 块)
#      口径（v6 报告项 R4）：R83 每个 (arm, round) 格只有 2 腿 —— C-r1 = 腿 1,4、F-r1 = 2,3、
#      C-r2 = 2,3、F-r2 = 1,4；计时块 = block 4..19，前 3 块 = 4,5,6、后 3 块 = 17,18,19，故每格 6 块。
#      数据源 = legs/soak-json-pipeline-<arm>-r<round>-<idx>/soak/summary.json 的 blocks[].throughput_qps。
#      按这 2 腿 × 3 块口径复算得到 §2.1 的 0.8675 / 0.8913 / 0.9124 / 0.9048（v6-selfcheck/r4_e3.py）；
#      若误读成「4 腿 12 块」（那是 r84 的设计，§4.2 estimators.E3），R83 数据会得到 0.8902 / 0.8977，复现不出。
```

> **方向钉死（V-B #11）**：`decay_*` 是**时长比** `Σfirst_ns / Σlast_ns`，数值上等价于
> **吞吐 last/first**；`≥ 0.90` 为通过。块级表 ①② 引用的是 `throughput_qps` 的 last/first，
> 与 E1/E2 同向。实现者若写成 `first_throughput/last_throughput` 会得到 `1/0.8913 = 1.1219`
> 这类反向值 —— §4.2 的公式给出分子/分母，G3 逐位重算会捕获反向实现。
> 与 R83 `criteria.json:1675`（「最后 20% 的每秒吞吐 ≥ 0.90 × 最前 20%」）**同一个统计量**，
> v3 只把「20%」的取整方式写死并增加两个附加口径，未改变量的定义。
> 注意：R83 的 harness 用 nearest-rank(ceil) 取分位；r84 判定一律用上面的线性插值。
> nearest-rank 只在 checker 的 `--legacy-r83` 只读模式里复刻，且该说明只允许出现在
> `performance.statistics_v84.legacy_mode_note` 一处（G3 与 post-merge 断言 A12 都会检查）。

### 1.3 B1 与 X1L 的记录 schema（**V-C B10 的闭合**）

X1S/soak 用 §1.2 的 8 字段 schema；**B1 与 X1L 不用它**。二者的 raw 记录实测字段为
`{status, outcome, error_code, detail, duration_ms, phase, sample_index, round_index, rows, rows_read,
rows_written, affected_row_count, query_ms, ttfb_ms, request_bytes, response_bytes, connection_reused,
baton_reused, baton_out, cleanup_error, cleanup_ms, concurrency, kind, operation, protocol, request_id,
scenario, level, record_type}`（B1 实测 160 条全为 `phase=="timed"`、`status==200`、`outcome=="ok"`、
`error_code==""`；X1L 每腿 204 行 = 200 请求 + 4 条 `record_type=="concurrency_metrics"`）。

**分类映射（取代 §4.0.3 的 `ok`/`error` 列，仅对 B1/X1L）**：

| 条件 | 分类 |
|---|---|
| `record_type == "concurrency_metrics"` | **不参与分类**（每级一条的连接器度量记录；G2 只把它计入 204 行） |
| `status == 200` 且 `outcome == "ok"` 且 `error_code == ""` | good |
| `status == 429`，或 `outcome`/`error_code` 含 `quota` / `rate_limit` | **void**（`void_conditions[1]`） |
| `status == 409`，或 `outcome`/`error_code` 含 `session_moved` | **void**（`void_conditions[0]`） |
| `status` 缺失且 `record_type != "concurrency_metrics"` | checker 报错（证据不完整） |
| 其余（非 200、`outcome != "ok"`、或 `error_code != ""`） | **fail**（`fail_conditions[0]`） |

`duration_ms` 与 `phase` **只对 B1/X1L 合法**；X1S/soak 用 `duration_ns`（§1.2）。B1 的
`phase=="timed"` 过滤是 `gate_sample_set` 的一部分（op O05 的 `rule_b1`）。

---

## 2. 数值复核（R83 8 条持续腿 + 8 条 B1 腿）

### 2.1 soak 三个口径（8 条腿，逐位复算）

| 臂-轮 | 腿 | E1 请求池化 | E2 逐腿比值均值 | E3 k=3 块等权 | 逐腿 decay（E1） |
|---|---|---:|---:|---:|---|
| C-r1 | 1,4 | 0.8491 | 0.8490 | 0.8675 | 0.8249 / 0.8731 |
| F-r1 | 2,3 | **0.9076** | **0.9087** | **0.8913** | 1.0011 / 0.8164 |
| C-r2 | 2,3 | 1.0021 | 1.0022 | 0.9124 | 1.0010 / 1.0033 |
| F-r2 | 1,4 | **0.9105** | **0.9163** | **0.9048** | 0.9800 / 0.8526 |
| F 合并 | 4 | 0.9091 | — | — | — |
| C 合并 | 4 | 0.9220 | — | — | — |

- 8 条腿 E1 值 `0.8249/0.8731/1.0010/1.0033/1.0011/0.8164/0.9800/0.8526`，mean **0.9190**、
  样本 sd **0.0847**（V-A/V-B 均已逐位复现）。
- **R83 的 0.8913 已在本轮复现**（E3，F-r1 = 0.891293）。因此按 v3 的「三口径同时 ≥0.90」，
  R83 的 F-r1 判 **FAIL**（E3 0.8913 < 0.90），与 R83 的 soak FAIL **一致**。
- 归因比（只报告）：r1 `0.9076/0.8491 = 1.0689`、r2 `0.9105/1.0021 = 0.9086`、合并 `0.9860`。
- 口径敏感性（同一批 4 条 F 腿，只报告）：池化 0.9076/0.9105；逐腿均值 0.9087/0.9163；
  逐（腿,客户端）比值均值 0.9093/0.9176；逐（腿,客户端）比值中位 **0.8898/0.8822**。
  **这正是 v3 要求三口径同时满足的原因**：任一单口径都能被 0.9% 的口径差翻转。

### 2.2 X1 新仪器（块墙钟口径）

| 轮 | C qps | F qps | 吞吐 F/C | p95 F/C | p99 F/C | slow_rate 比 |
|---|---:|---:|---:|---:|---:|---:|
| r1 | 1,176.06 | 1,300.34 | **1.1057** | **0.8872** | 0.9199 | 0.9036 |
| r2 | 1,164.44 | 1,108.49 | **0.9519** | **1.0269** | 1.0536 | 1.0357 |

- `tp_arm = Σ(block.requests)/Σ(block.wall_ms/1000)`，只取 `warmup=false`（V-B 已证明：若把
  4 个预热块计入，r1 的 1.1057 会掉到 1.0053 —— 该过滤必须写死）。
- **合并 8 腿（V-B #2 更正）**：`Σrequests/Σwall` 口径 = **1.02269**；「逐腿 tp 算术均值之比」
  = **1.03210**。v2 正文写 1.0321 却声明池化公式，属定义不一致。v3 只用池化口径 **1.0227**，
  并给出等价恒等式：`R_merged = Σ_i w_i R_i / Σ_i w_i`，`w_i = tp_C,i · T_i > 0`
  （即两轮比值的凸组合，故两轮都 ≥0.90 ⇒ 合并必 ≥0.90）。
- **逐级吞吐口径（V-D R-4）**：`1531/1050/1149/1134` 是 **8 腿 `meta.x1_levels[].harness_line.qps`
  的算术平均**（每腿每级 50 请求），**不是** `Σreq/Σelapsed` 池化值。两种口径都得出「c1→c16 不随
  并发增长」；报告引用该串时必须带「算术平均」限定。
- slow_rate 8 腿实值 0.1369–0.1641；比 0.9036 / 1.0357。

### 2.3 占空比与块墙钟（V-B #6 / #7 更正）

| 量 | 值 | 口径 |
|---|---:|---|
| Σ 计时块墙钟 | 2.353 – 3.088 s | `summary.blocks[warmup=false].wall_ms` 之和 |
| 加 4 个预热块 | 3.161 – 3.763 s | 全部 20 块 |
| `meta.timed_seconds` | 29.79 – 30.42 s | 腿内计时总时长 |
| 占空比（只计时） | **7.82% – 10.15%** | **逐腿配对** `Σtimed_wall(leg) / timed_seconds(leg)` |
| 占空比（含预热） | **10.61% – 12.37%** | 同上，分子换成 20 块 |
| 单块墙钟（128 块） | 中位 **163.0 ms**，p10–p90 **121.3–223.6 ms**（线性插值），极值 84.1–396.7 | 128 = 8 腿 × 16 计时块 |
| 计时块数 | 16 / 腿 | 块间 1.2 s，初始 refill 1.5 s |

- v2 的算式 `2.353/30.42 … 3.088/29.79` 是跨腿混搭（会得到 7.73%–10.37%），已按逐腿配对更正。
- p90 = 225 ms 是 nearest-rank（224.7）；v3 统一线性插值 **223.6 ms**。

### 2.4 方差与 MDE（含 V-B #4/#5/#10/#12 更正）

| 量 | 值 | 方法/出处 |
|---|---:|---|
| X1 腿级 σ（log，arm×round **cell 残差（组内）**，df=4） | **6.20%** | 8 腿 block-wall tp 取对数，`sqrt(SSE/4)`。**标签按 V-D R-3 更正**：它是 cell-mean 残差；若拟合无交互的加性模型（df=5）会得到 **7.27%**（v5 复算：SSE=0.026416，`sqrt(SSE/5)=7.2685%`，见 `v5-selfcheck/out/sigma-additive.log`；v4 的 8.13% 无法复现，已按 v4-audit E5 更正），两种读法必须写清，r84 只用 cell 残差 |
| X1 4 腿 SE(比值) / MDE(2.8×SE) | **4.38% / 12.3%** | `σ·√(2/4)` |
| X1 PASS≤5% 所需真实退化 | **12.94%（精确 MC）**；13.3%（线性近似，对外口径） | 参数化 MC θ*=0.8706 |
| X1 `P(PASS｜真值 0.90)` | **24.45%**（参数化 MC）/ **25.00%**（非参数腿级 bootstrap）/ 25.0%（解析 p²） | 三者一致 |
| X1 合并 8 腿 SE / MDE | 3.10% / 8.7%（仅披露） | — |
| 逐腿 p95 CV | C **5.44%** / F **11.34%** | 每腿 3,200 样本的 p95 |
| X1 p95 SE / MDE | **6.29% / 17.6%** | v2 的 17.5% 来自取整后的 5.4/11.3 |
| p95 PASS≤5% 边界 | **15.19%（MC）/ 15.38%（解析）** | 线性近似 14.8% 偏乐观 0.4–0.6pp |
| 8 腿 decay mean / sd | 0.9190 / **0.0847** | 腿级样本 sd |
| 8 腿 r(tp, decay) | **−0.0936**，percentile bootstrap 95% CI **[−0.800, 0.835]**（n=8，seed 20261108，20k） | V-B 给 0.83–0.836；v3 取自身复算的 0.8353。**V-D R-8：该上界第 3 位依赖腿序（0.8351/0.8310 两种枚举），报告只能引用 2 位 [−0.80, 0.84]，或引用本值并注明「腿序敏感」** |
| B1 逐腿 p50 CV | **1.736%**（mean 1.3761，sd 0.0239） | 8 腿 × 20 样本 |
| B1 逐腿 p75 CV | **3.122%**（mean 1.4642，sd 0.0457） | 本轮新算 |
| B1 逐腿 tm10 CV | **9.808%**（mean 1.7610，sd 0.1727） | **本轮新算；V-B #12 的前提需要修正，见下** |
| B1 尾率（>4.0 ms） | 逐腿 **10%–20%**（n=20），池化 **15.0%** | V-B #8 |

**V-B #12 的处置（n=60 后 MDE 是否偏保守）**：v2 的 1.74% 是**逐腿 p50** 的 CV。r84 把每腿
样本从 20 提到 60，腿内抽样噪声按 `1/√3` 下降，因此 **p50 / p75 的 MDE 估计偏保守**这一点成立。
但 **tm10 不是**：本轮实测其逐腿 CV = 9.81%，是 p50 的 5.6 倍；若这 9.81% 全部来自腿内抽样
噪声，n=60 时降到 5.66%（SE 4.0%、MDE 11.2%）；若全部来自腿间真实差异，则 n=60 不下降
（SE 6.94%、MDE 19.4%）。真实值在两者之间。故 v3 写明：

- B1 的 **p50/p75** 条款 MDE ≈ 3.4% / 6.1%（**这两个数是 n=20 的保守上界，不是 n=60 的值**；
  V-D R-6：同一 1/√3 缩减下 n=60 为 1.98% / 3.57%）。保留 3.4%/6.1% 作对外口径是因为
  **更大的 MDE 更保守**（不夸大功效），且与 tm10 的处理方式一致；报告必须写「n=20 上界」。
  v3 原文的「n=60 后」标签是错的，本条即其更正。
- B1 的 **tm10** 条款 MDE ∈ **[11.2%, 19.4%]**，**不得**用 1.74% 推导其功效；
- 因此 tm10 条款在 5%–15% 的真实退化上主要表现为 NOT_PROVEN(efficacy)，而不是 FAIL。
  这是保留 R83 原统计量的代价，必须在报告首页的 CC-6 相邻处复述。

### 2.5 V-B 13 条报告项逐条落点

| # | v2 的问题 | v3 的处理 | 落点 |
|---|---|---|---|
| 1 | 「R83 已跑完 16 条持续腿」 | 更正为 **8 条**；16 是 r84 的设计腿数（4×2×2） | §2.1、§9 |
| 2 | 合并 8 腿 1.0321 与 `Σreq/Σwall` 不符 | 池化口径 **1.0227** 为唯一口径；1.0321 标注为「逐腿均值变体」并给出凸组合恒等式 | §2.2、§4.1 |
| 3 | `PASS_cond_merged` 声称「更严」 | 保留为**一致性断言**，并显式写明：数学上被两轮蕴含、不改变判决集合、不降低 25.0% 假 PASS 率 | §4.1 |
| 4 | 「PASS≤5% 所需退化」是线性近似 | 三个门全部给精确值（12.94% / 15.19–15.38% / 11.03%），线性值只作对外保守口径 | §2.4、CC-1、CC-3、CC-6 |
| 5 | p95 MDE 17.5% | 改为 **17.6%**（CV 5.44/11.34） | §2.4、CC-3 |
| 6 | 占空比算式跨腿混搭 | 改为逐腿配对 7.82–10.15% / 10.61–12.37% | §2.3 |
| 7 | 单块墙钟 p90=225 与线性插值口径不一致 | 统一线性插值 **223.6**，nearest-rank 224.7 只作脚注 | §2.3 |
| 8 | B1「基线 13–15%」 | 改为逐腿 **10%–20%**、池化 15.0% | §2.4、§4.3 |
| 9 | 「前 8 块 1.013 vs 后 8 块 1.027」 | 1.0126（池化）/ 1.0168±0.0965（腿均值）保留；**1.027 删除并标为不可复现** | §2.1 注、§13.3 |
| 10 | r(tp,decay) CI 上界 0.816 | 改为 **[−0.800, 0.835]**，并注明 n=8 时 CI 本身不稳 | §2.4 |
| 11 | `decay_tp` 方向未钉死 | 给出分子/分母与等价的吞吐写法，并与 R83 `:1675` 对齐 | §1.2、§4.2 |
| 12 | B1 MDE 与 n=60 的关系未说明 | 见上方专段；tm10 的 MDE 单独给区间 | §2.4、§4.3 |
| 13 | 单位/命名混用（`duration_ms` vs `duration_ns`；`outcome_unknown`） | 统一 schema（§1.2）；`errors_clause` 改为可求值的状态/错误码判据，并披露代理关系 | §1.2、§4.2 `errors_clause` |

### 2.6 本轮新增的独立复算（V-A 不确定项 ④、⑤ 的一半）

**G7③（B1 r2 trimmed mean 与 CI）——独立重算，结论：R83 记录可复现。**

| 量 | R83 记录 | 本轮重算 | 一致 |
|---|---:|---:|---|
| r2 `trimmed_mean(F)/trimmed_mean(C)`（10%） | 1.0944 | **1.0944**（C 1.6369 / F 1.7914，n=40/臂） | ✓ |
| r2 cluster-bootstrap 95% CI 上界 | 1.3255 | **1.3255**（leg 重采样 2,000 次，seed 20261108，percentile [50]/[1949]） | ✓ |
| r1 上同 | — | 0.9183，CI [0.8509, 0.9941] | 新增 |

因此 G7③ 的钉子「B1 至少不得输出 PASS」**可执行**：r2 点估计 1.0944 ≤ 1.10 但 CI 上界
1.3255 > 1.20 ⇒ NOT_PROVEN(efficacy)（不是 PASS，也不是 FAIL）。该结论与 R83 验证记录一致。

**其余本轮独立复算**：E2 0.9087/0.9163（v2 表逐位一致）；E3 0.8913/0.9048/0.8675/0.9124
（v2 表逐位一致）；逐腿 p75 CV 3.12%、tm10 CV 9.81%（新增）；r(tp,decay) CI [−0.800, 0.835]。


---

## 3. bg-D 10 条必改项的状态（v2 已落实，v3/v4 只在其上追加）

| # | 必改项 | v2 | v3 追加 |
|---|---|---|---|
| 1 | p95 保留为非劣门 | 已落实 | FAIL 边界恢复为「点估计 >1.10 即 FAIL」；1.30 保留为冗余 |
| 2 | soak 保持 0.90、只修取整 | 已落实 | 三口径同时 ≥0.90；恢复 F/C 要件 |
| 3 | PASS_cond 写明「无法排除 20% 退化」 | 已落实 | 结论上限升级为规范字段 + G8 机检 |
| 4 | 统一 gate/ci_sample_set | 有命名瑕疵 | merged 块改名；两条规则合并为一条 |
| 5 | rule_2 豁免 checks/** 与报告 | 部分落实 | 阈值落到 `thresholds.json`；名集补全；rule_2c 覆盖全部文件；新增 G7b |
| 6 | MDE 表按实测 σ 重写 | 已落实 | 三个「PASS≤5%」改精确值；新增 tm10/p75 CV |
| 7 | B1 增腿数而非删 CI | 已落实 | tm10 保留为门（否则相对 R83 是放宽）+ p50/p75/tail |
| 8 | X1S 措辞 + 单腿 45 s | 已落实 | 占空比逐腿配对；V11 去掉惩罚速度的 2.0 s 下界 |
| 9 | 9 处数值转述更正 | 已落实 | 再修 13 处（§2.5） |
| 10 | 事前性：逐腿提交 + 第三方锚 + 禁 amend/rebase | 部分落实 | 锚改为内容寻址、术语与检查全部可执行（§4.4）；第三方锚仍可缺席（§13.4，已知缺口） |

---

## 4. 判据正文 v4

> 约定：本节未被改写的条款（`arms`、`arm_environment_rules`、`void_conditions[0..8]`、
> `fail_conditions[0..1]`、`retest_rule`、`destructive_actions_window`、`retention`、
> `write_w1`、`non_inferiority_h1`）**逐字沿用 R83**。本节替换 `gates.concurrency_x1`、
> `gates.soak`、`gates.non_inferiority_latency`（整块），新增 `scenarios` 的 X1S/X1L、
> `statistics_v84`、`preregistration_v84`、`gate0_x1_instrument`、`thresholds`，
> 并**新增** `void_conditions_v84`（V11/V12）与 `instrument_conditions_v84`（V10）——**R83 的
> `void_conditions` 9 条一字不动**，V10 不在 void 集合内（见 §4.1.3 的分表）。

### 4.0 公共定义（优先级高于各门）

#### 4.0.1 单一决策算法（**唯一**判定入口；四阶段）

**为什么是四阶段而不是「9 步」**（V-C 5.2(f)/R15）：v3 把「每门每轮」「门级」「全局」三种作用域混在
一张 9 行表里，读者无法判断步 3/4/8 在轮循环内是否有意义。v4 按**作用域**拆成 4 个阶段，每个阶段只
引用本阶段有定义的量。**顺序即实现顺序；不得并行求值后再取优先级。**

##### 阶段 A：全局前置（只求值一次，不产生标签）

| 步 | 求值 | 结果存放 |
|---|---|---|
| A1 | `reporting_ok` = G8 的 CC 块检查通过（6 项逐字、次序、逐项 sha、块 sha） | 布尔；**不立即产生标签** |
| A2 | `not_run` = performance 从未开跑（construction probe 失败，或 R83 意义的 **Gate 0**（G0-0…G0-4）未全 PASS；**不是** Gate 0-X1） | 布尔 |
| A3 | `not_run == true` ⇒ **`performance = NOT_PROVEN(NP-NOT-RUN)`，阶段 B/C 全部跳过**（无腿可求值） | 终局 |
| A4 | `required_fields(gate, round)`：该门该轮判据要求的字段/文件是否齐备（§1.2/§1.3/§10.1 的键集） | 布尔；**在 B5 求值**，缺失 ⇒ `NP-INSTRUMENT`（采集缺失） |

##### 阶段 B：每门 × 每轮（8 步，第一个命中即该轮标签）

前置：`gate` ∈ {`concurrency_x1`, `soak`, `non_inferiority_latency`}；`round` ∈ {1,2}。
`complete_valid_set(gate,round)` = 该门该轮所需腿全部存在、无 void、无 fail 记录，且 `raw.jsonl`
形状通过 V11 的计数检查。

| 步 | 条件（只用本门本轮的字段） | 结果 |
|---:|---|---|
| B1 | **任一腿**（含 void 腿）存在 `fail` 类记录（§4.0.3 / §1.3），或 `fail_conditions[1]`（审计链不连续） | **FAIL**（`fail_conditions[0]/[1]`），本相位结束 |
| B2 | `slot_exhausted`：该 (scenario,arm,round) 槽位 `rerun_index == 2`（共 3 次尝试）且 `complete_valid_set == false` | `NOT_PROVEN(NP-VOID)`，本相位结束 |
| B3 | `rerun_pending`：存在 void 腿 **且** `rerun_index < 2` | `PENDING_RERUN`（**不是判决**；按 `retest_rule` 重跑） |
| B4 | `complete_valid_set == true` 且该轮 `FAIL_cond` 任一项成立 | **FAIL**，本相位结束 |
| B5 | `instrument_limited(round)`（Gate 0-X1 不合格，或 `instrument_conditions_v84` 的 V10 成立）**或** A4 的 `required_fields` 缺失 | `NOT_PROVEN(NP-INSTRUMENT)`。**作用域**：`instrument_limited` 只作用于**共享 X1S 腿**的 `concurrency_x1` 与 `soak`（两者同时），**不影响** `non_inferiority_latency`（B1 不共享那批腿）；`required_fields` 缺失只作用于缺字段的那个门 |
| B6 | 收集 `unmet = collect_unmet_pass_reasons(gate, round)`（定义见 §4.0.4） | 若 `unmet` 非空 ⇒ `NOT_PROVEN(min(unmet, key=priority))` |
| B7 | `unmet == ∅`（该轮全部 `PASS` 要求成立，正面证明） | `PASS` |
| B8 | 兜底：B1–B5 均未命中，且 B6（`unmet` 非空）与 B7（`unmet == ∅`）的条件都不成立 | **checker 报错**（不得输出标签） |

**B2 与 B3 互斥（构造性）**：`slot_exhausted` 要求 `rerun_index == 2`，`rerun_pending` 要求
`rerun_index < 2`，两者不可能同时为真。**B1 与 B2/B3 的关系**：`fail` 类记录是可观察事实，不要求
腿集完整（R83 `fail_conditions` 不豁免 void 腿），因此 B1 必须在 B2/B3 之前。
**B4 与 B2/B3 的关系**：`FAIL_cond` 需要完整 `gate_sample_set`，B2/B3 命中时它无定义。
**B6 与 B7 的关系**：PASS 必须由正面证明取得，不是默认值。

##### 阶段 C：门级聚合（每门一次）

| 步 | 条件 | 结果 |
|---:|---|---|
| C1 | 任一轮 **FAIL** | 门 **FAIL** |
| C2 | 任一轮 `PENDING_RERUN`（且无 FAIL） | `PENDING_RERUN`（门未判定；checker 必须拒绝输出结论） |
| C3 | 两轮都 `PASS` 且该门 `merged` 一致性成立（仅 `concurrency_x1` 有 merged 条款） | 门 **PASS** |
| C4 | 两轮都 `PASS` 但 merged 一致性不成立 | `NOT_PROVEN(NP-EFFICACY)`（聚合实现错误，见 `rule_6`） |
| C5 | 其余（至少一轮 `NOT_PROVEN`） | 门 `NOT_PROVEN(min(两轮原因, key=priority))` |

##### 阶段 D：performance 聚合（**标签在此唯一产生**）

| 步 | 条件 | `performance` |
|---:|---|---|
| D1 | 任一门 **FAIL** | **FAIL**（报告缺陷不得把 FAIL 降级） |
| D2 | 任一门 `PENDING_RERUN` | `PENDING_RERUN`（不是判决） |
| D3 | **`reporting_ok == false`** | `NOT_PROVEN(NP-REPORTING)` |
| D4 | 全部门 **PASS** | **PASS** |
| D5 | 其余 | `NOT_PROVEN(min(各门原因, key=priority))` |

**D1/D3/D4 的次序就是 V-C 5.2(d) 的闭合**：「所有门 PASS + CC 缺失」只可能命中 D3（因为 D3 在 D4 之前），
不可能得到可合入的 PASS；「有 FAIL + CC 缺失」只可能命中 D1，不可能把 FAIL 降级为 NOT_PROVEN。
`NP-REPORTING` 因此不是「门级标签」，而是**聚合期的一次性覆盖**（它也不再出现在任何门的
`not_proven_reasons` 闭集里）。

**门聚合规则（一句话版）**：`FAIL → 待重跑 → merged → 其它 NOT_PROVEN → PASS`。

##### 阶段 B 的 `collect_unmet_pass_reasons`（**唯一归约函数**）

```
def collect_unmet_pass_reasons(gate, rnd):
    rs = set()
    if gate == "concurrency_x1":
        if rnd.R_ci_lo   < thr.x1_ci_lower:       rs.add("NP-EFFICACY")   # X1-P2
        if rnd.p95_ci_up > thr.x1_p95_ci_upper:   rs.add("NP-EFFICACY")   # X1-P4
        if rnd.p50_ci_up > thr.x1_p50_ci_upper:   rs.add("NP-EFFICACY")   # X1-P6
        if rnd.slow_ratio > thr.x1_slow_rate_ratio: rs.add("NP-TAIL")     # X1-P7
    elif gate == "non_inferiority_latency":                                # 仅 B1 分支
        if rnd.tm10_ci_up > thr.b1_ci_upper:      rs.add("NP-EFFICACY")   # (a)
        if rnd.p50_ci_up  > thr.b1_p50_ci_upper:  rs.add("NP-EFFICACY")   # (b)
        if rnd.tail_pp >= thr.b1_tail_delta_pp:   rs.add("NP-TAIL")       # (d) 且未 FAIL
    elif gate == "soak":
        pass                                                               # 本门无 CI
    return rs          # 标签 = min(rs, key=priority)   ← V-C 5.2(a) 的闭合
```

**这是 v4 对 V-C 阻断 B1 的唯一修法**：v3 让「门级派发」以 `if/elif` 顺序解释（参考实现先 CI 后 tail），
与 §4.0.4 的优先序（TAIL > EFFICACY）相反。v4 把两条路径合成一个 **集合 + 归约**：
`rs` 可以同时含 `NP-TAIL` 与 `NP-EFFICACY`，标签永远取 §4.0.4 序的最小元（`NP-TAIL`）。
`retest_rule`/`statistics_v84.reason_reduction` 里不再出现任何「枚举顺序即优先级」的写法。

**`soak` 的空集合**：本门所有 `PASS` 要求都是固定阈值，任一不成立即 B4 的 FAIL；因此
`unmet == ∅` 与「全部 PASS 要求成立」等价。若实现得到 `unmet == ∅` 但 `PASS` 要求未全成立，
按 B8 **报错**，不得输出 `NOT_PROVEN`。

#### 4.0.2 三态与「已判定不可覆盖」

已判定为 PASS 或 FAIL 的门不得被任何后续条款覆盖。`instrument_limited` 是**轮级前置**，
不是门的第三种状态：它在阶段 B 的 B5 才被求值（B1–B4 之后），因此**永远不能把一个 FAIL
洗成 NOT_PROVEN**。`NP-REPORTING` 同理：它是**阶段 D 的一次性覆盖**（D3，在 D4 的 PASS 之前、
在 D1 的 FAIL 之后），不是门级状态，也不得回写任何门的标签。

#### 4.0.3 记录分类（由 §1.2 / §1.3 schema 唯一决定）

**X1S / soak 记录**（§1.2 的 8 字段）：

| `status` | `ok` | `error` | 分类 |
|---|---|---|---|
| 200 | true | `""` | good |
| 200 | false | 含 `quota` / `rate_limit`（含 pipeline 内配额拒绝） | **void**（`void_conditions[1]`） |
| 200 | false | 含 `session_moved` | **void**（`void_conditions[0]`） |
| 200 | false | 其他非空（`decode` / `row_count` / `rejected` / 其他 error_code） | **fail**（`fail_conditions[0]`） |
| 429 | any | 任意 | **void**（`void_conditions[1]`） |
| 409 | any | 任意 | **void**（`void_conditions[0]`） |
| 0（传输异常） | false | `TypeName` | **fail**（`fail_conditions[0]`） |
| 其他非 200 | false | 任意 | **fail**（`fail_conditions[0]`） |

**B1 / X1L 记录**：用 §1.3 的映射（字段是 `status/outcome/error_code`，没有 `ok`/`error`）；
`record_type == "concurrency_metrics"` 的记录不参与分类。

> 「0 outcome_unknown」的**代理关系**（V-B #13）：X1S/soak 仪器没有 `outcome` 字段。平台把
> `outcome_unknown` 表达为 **HTTP 502 + 错误码**，落进上表最后两行 ⇒ 被判 **fail**。
> 因此 `errors_clause` 是「禁止任何非 200、禁止任何非空 error」的**超集**，
> 严格强于 R83 的「0 错误、0 outcome_unknown」，不是替代或弱化。

**分类与统计量的关系（V-C 5.2(e) 的闭合）**：分类是**逐记录**的，且发生在任何统计量之前。

- 任一 `fail` 类记录 ⇒ 该腿 FAIL（`fail_conditions[0]`），**不可重跑**；
- 任一 `void` 类记录 ⇒ 该腿 **void**（不判 FAIL），按 `retest_rule` 重跑；**该腿不进入任何统计量求值**
  （包括 `status_counts` 的键集检查、`E1/E2/E3`、p95/p50/slow_rate）；
- 因此「某腿出现 1 条 429」的处置是 **void + 重跑**，不是「pass_rule 不成立 ⇒ FAIL」；
- 腿级 summary 的交叉核对**只对无 void、无 fail 记录的腿**执行（§4.2 `leg_summary_cross_check`）。

#### 4.0.4 NOT_PROVEN 原因词表（**闭合，6 个 ID，无其它取值**）

| ID | 含义 | 唯一触发者 |
|---|---|---|
| `NP-REPORTING` | 报告首页未满足 CC 披露契约 | 阶段 D 的 D3（由 G8 求值） |
| `NP-VOID` | 某门所需腿槽位作废耗尽 | 阶段 B 的 B2 |
| `NP-INSTRUMENT` | Gate 0-X1 不合格；V10 成立；**或判据要求的字段/文件不可得（采集缺失）** | B5 / 阶段 A 的字段可得性检查 |
| `NP-NOT-RUN` | performance 从未开跑（construction probe 失败，或 R83 意义的 Gate 0 未全 PASS） | 阶段 A 的 A3 |
| `NP-TAIL` | 尾部统计量落在无结论带（`slow_rate` 比 **> 1.20** 且**未触发**灾难闸「> 1.50 且单侧 Fisher p < 0.01」——该闸由 `X1-F5` 在 B4 先判 FAIL；B1 尾率差 ≥+5pp 但 Fisher p ≥0.05） | B6 的归约 |
| `NP-EFFICACY` | 点估计通过但 CI 未达 PASS 要求（功效不足）；或 merged 一致性不成立 | B6 / C4 |

**全局优先序（唯一，实现为 `priority` 列表）**：
`NP-REPORTING` > `NP-VOID` > `NP-INSTRUMENT` > `NP-NOT-RUN` > `NP-TAIL` > `NP-EFFICACY`。

**归约规则（唯一）**：任何位置出现多个原因时，标签 = `min(原因集合, key=priority.index)`。
**不存在**「按条款枚举顺序决定标签」的写法——这是 V-C 5.2(a) 的闭合。

**门的原因闭集**（`not_proven_reasons`，checker 必须校验标签 ∈ 本门闭集）：

| 门 | 闭集 | 说明 |
|---|---|---|
| `concurrency_x1` | `{NP-VOID, NP-INSTRUMENT, NP-NOT-RUN, NP-TAIL, NP-EFFICACY}` | 有 CI 与尾部门，故有 TAIL/EFFICACY |
| `non_inferiority_latency`（B1） | 同上 | 同上 |
| `soak` | `{NP-VOID, NP-INSTRUMENT, NP-NOT-RUN}` | 无 CI、无尾部门；`NP-REPORTING` 由 D3 在聚合期施加，不属于任何门的闭集 |

**门对象内的同一闭集（v5，P1 的闭合）**：`performance.gates.concurrency_x1`、`.soak`、
`.non_inferiority_latency` 各自带一个 `not_proven_reasons` 数组，内容必须与
`statistics_v84.gate_reason_closure[gate]` **逐项相同**。A22 对三门逐个比对（`sorted(门对象) ==
sorted(闭集)`）；任一门缺字段、含重复项或与闭集不等 ⇒ 断言失败（缺字段在 `eval` 中抛异常也按失败处理）。
闭集是**唯一**原因来源，门对象里的数组只是它的镜像，不构成第二处定义。v4 的 A22 是恒真式且两个门缺字段，
v5 起该断言必须能被 `["BOGUS"]` 与「删字段」两种变异证伪（见 `v5-selfcheck/out/assertions.log` 的变异段）。

**R83 触发器的映射（**每条都必须有 ID**；V-C 阻断 B2 的闭合）**：

| R83 `performance.verdict_rules.NOT_PROVEN_triggers` 原文 | r84 的 ID |
|---|---|
| 任一硬门槛的 CI 上界超阈值而点估计通过 | `NP-EFFICACY` |
| 同一 (scenario, arm, round) 槽位作废达到重跑上限 2 次 | `NP-VOID` |
| retention 因 (A − C) < 0 不可评估 | `NP-EFFICACY`（分母为负 ⇒ `retained` 无定义 ⇒ 非劣性不可建立；仍不得改写为通过） |
| 关键指标采集缺失（W1 的 `query_ms`、SOAK 的分块吞吐、X1 的 qps、X1S 的 `duration_ns`） | **`NP-INSTRUMENT`** |
| performance 从未开跑（construction probe 失败或 Gate 0 未全 PASS）⇒ `NOT_PROVEN(not_run)` | **`NP-NOT-RUN`**（reason 字段仍双写 `{construction_failed, not_run}`） |
| Gate 0-X1 不合格或 V10 成立 | `NP-INSTRUMENT` |
| `slow_rate` 比 > 1.20（含 > 1.50 但 Fisher p ≥ 0.01；> 1.50 且 p < 0.01 由 `X1-F5` 判 FAIL，先于归约）或 B1 尾率差 ≥+5pp 但 p ≥0.05 | `NP-TAIL` |
| 报告首页不满足 `conclusion_ceiling_display` | `NP-REPORTING` |

`verdict.round_rules[7]` 的 `NOT_PROVEN（not_run）` 在 r84 一律记 `NOT_PROVEN(NP-NOT-RUN)`；
`reason` 字段的 `construction_failed` / `not_run` 双写保留，两者不冲突（一个是 ID、一个是 reason）。
`NP-NOT-RUN` 与 FAIL 互斥：未开跑不产生 `fail` 类记录。

#### 4.0.5 **合入政策（相对 R83 收紧；含优先级声明）**

**r84 中任何 `NOT_PROVEN` 一律不得合入**；R83 的两处「仅协调者显式批准才可合入」措辞
（`performance.verdict_rules.NOT_PROVEN` 与 `verdict.round_rules[6]`）在 r84 都被覆盖。
此条使 FAIL↔NOT_PROVEN 的标签差异不再影响合入结果（两者都不可合入），因此「恢复 R83 p95 FAIL 边界」
与「新增 NP 分支」之间不存在任何合入层面的松弛。

**覆盖的落点（V-C 阻断 B6 的闭合）**：v3 只改了 `performance.verdict_rules`，`verdict.round_rules[6]`
（`$R83/criteria.json:724`）逐字保留「**round = NOT_PROVEN 不得合入**（与 performance.verdict_rules.NOT_PROVEN
同一口径：只有协调者显式批准才可合入，且批准必须落在记录里）」，且没有任何 op 触及它 —— 合并产物里
round 层的 NOT_PROVEN 仍可经批准合入。v4 用三个 op 一起闭合：

| op | path | 作用 |
|---|---|---|
| O20 | `performance.verdict_rules.NOT_PROVEN` | 删去「仅协调者显式批准」；写明 r84 一律不得合入 |
| O24 | `verdict.round_rules[6]` | 保留 `correctness_unverified` / `UNVERIFIED` / `不得` 等被 clause 镜像要求的 token，把「只有协调者显式批准才可合入」替换为「r84 一律不得合入」 |
| O25 | `verdict.merge_policy_override_v84`（新增） | 对象形态（v5，报告项 E4）：`priority` / `policy` / `superseded_paths`（**唯一白名单**）/ `whitelist_rule` / `checker_consumers`；明写 `self_consistency.checked[18].ruling`（id=`SC-21`）的同一措辞**只就合入通道**被本条取代，其余内容不变 |

**优先级（唯一）**：`verdict.merge_policy_override_v84` > `verdict.round_rules[*]` >
`performance.verdict_rules.*` > 其它字段 > 报告散文。**任何一处残留的「协调者批准即可合入」读法
都必须按本优先级被覆盖**。`verdict.merge_policy_override_v84.superseded_paths` 是**唯一白名单**：
checker 必须逐路径读取它（不得在源码中硬编码路径），A19 断言「`只有协调者显式批准`」的残留路径集合
与该白名单**逐项相等**；白名单之外的任何「NOT_PROVEN … 可合入」肯定表述 ⇒ 按 `NP-REPORTING` 处理
（报告不合规），并同时报 checker 错误。

```json
{
  "statistics_v84": {
    "version": "r84-stats-v6",
    "sample_set_rule": "每个门禁统计量必须声明 gate_sample_set；点估计、CI、逐腿明细三者使用同一个 gate_sample_set。禁止跨并发级、跨轮池化，除非该门条款明写允许（仅 concurrency_x1 的 merged 一致性断言允许）。",
    "gate_sample_set_declaration": "字段名统一为 gate_sample_set；任何使用 sample_set（或任何未列入 sample_set_field_whitelist 的变体）的块视为无效声明，checker 必须报错（不是判 NOT_PROVEN）。合法字段名白名单 = {gate_sample_set, ci_sample_set}；非门禁对象（performance.gate0_x1_instrument.checks、window_definition、estimators、rule_* 文本）不声明样本集，只允许使用 inputs/rule/statistic 这类公式字段，不得被读成 gate_sample_set 的替代。",
    "sample_set_field_whitelist": [
      "gate_sample_set",
      "ci_sample_set"
    ],
    "ci_sample_set_rule": "每个 CI 必须带 ci_sample_set。ci_sample_set 与 gate_sample_set 不同且该门未明写允许合并时，该 CI 无效，只能用于披露，该门记 NOT_PROVEN(NP-EFFICACY)。",
    "ci_method": "对 leg 做 cluster bootstrap：在每臂内按腿有放回重采样，按该门聚合规则重算，2,000 次，取 2.5%/97.5% 百分位。禁止样本级重采样。吞吐类聚合 = Σ完成请求 / Σ计时块 wall；分位类 = 重采样腿的全部样本合并后按 percentile_definition 取分位；trimmed mean 类 = 重采样腿样本合并后取 10% trimmed mean。",
    "percentile_definition": "线性插值：pos=(n-1)*q；lo=floor(pos)；hi=min(lo+1, n-1)；frac=pos-lo；result=sorted[lo]*(1-frac)+sorted[hi]*frac。r84 的判定、报告与复算只允许这一实现。",
    "legacy_mode_note": "checker 的 --legacy-r83 只读模式必须复刻 R83 harness 的 nearest-rank(ceil) 分位，仅用于 G7 回归钉；该模式不进入 r84 判定路径，也不产生新阈值。",
    "ratio_direction": "延迟类一律 F/C，>1 表示候选更慢；吞吐类 F/C，<1 表示候选更慢；slow_rate 比 = slow_rate(F)/slow_rate(C)。",
    "decay_direction": "decay_tp = Σ duration_ns(first 窗口) / Σ duration_ns(last 窗口)，是时长比，数值等于吞吐 last/first；>= 0.90 为通过。禁止写成 throughput first/last。",
    "decision_procedure": "见 4.0.1 的四阶段：A 全局前置（reporting_ok / not_run）；B 每门每轮 8 步（B1 fail 记录 -> B2 槽位耗尽 -> B3 待重跑 -> B4 FAIL_cond -> B5 instrument -> B6 归约 -> B7 PASS -> B8 兜底报错）；C 门级聚合（C1..C5）；D performance 聚合（D1..D5）。实现必须逐字复刻阶段与步序，不得并行求值后再取优先级。",
    "not_proven_reasons": {
      "NP-REPORTING": "报告首页未满足 conclusion_ceiling_display 的披露契约（阶段 D 的 D3）",
      "NP-VOID": "某门所需腿槽位作废耗尽（B2）",
      "NP-INSTRUMENT": "Gate 0-X1 不合格、V10 成立，或判据要求的字段/文件不可得（采集缺失）（B5）",
      "NP-NOT-RUN": "performance 从未开跑（construction probe 失败或 R83 意义的 Gate 0 未全 PASS）（A3）",
      "NP-TAIL": "slow_rate 比 >1.20 且未触发灾难闸（>1.50 且单侧 Fisher p <0.01，由 X1-F5 在 B4 先判 FAIL；含 >1.50 但 p >=0.01）；B1 尾率差 >=+5pp 但 Fisher p >=0.05（B6）",
      "NP-EFFICACY": "点估计通过但 CI 未达 PASS 要求；或 merged 一致性不成立（B6 / C4）"
    },
    "reason_priority": ["NP-REPORTING", "NP-VOID", "NP-INSTRUMENT", "NP-NOT-RUN", "NP-TAIL", "NP-EFFICACY"],
    "reason_reduction": "任何位置出现多个原因时，标签 = min(原因集合, key=reason_priority.index)。禁止按条款枚举顺序决定标签；禁止 if/elif 顺序派发。",
    "gate_reason_closure": {
      "concurrency_x1": ["NP-VOID", "NP-INSTRUMENT", "NP-NOT-RUN", "NP-TAIL", "NP-EFFICACY"],
      "non_inferiority_latency": ["NP-VOID", "NP-INSTRUMENT", "NP-NOT-RUN", "NP-TAIL", "NP-EFFICACY"],
      "soak": ["NP-VOID", "NP-INSTRUMENT", "NP-NOT-RUN"]
    },
    "reason_mapping_from_r83": {
      "CI 上界超阈而点估计通过": "NP-EFFICACY",
      "槽位作废达重跑上限 2 次": "NP-VOID",
      "retention 因 (A - C) < 0 不可评估": "NP-EFFICACY",
      "关键指标采集缺失": "NP-INSTRUMENT",
      "performance 从未开跑（not_run）": "NP-NOT-RUN",
      "Gate 0-X1 不合格或 V10": "NP-INSTRUMENT",
      "slow_rate 带内或 B1 尾率差未显著": "NP-TAIL",
      "报告首页不合规": "NP-REPORTING"
    },
    "not_proven_merge_policy": "r84 中 NOT_PROVEN 一律不得合入；R83 的协调者批准通道不适用（见 verdict.merge_policy_override_v84）。",
    "per_round": "两轮都必须 PASS 才允许该门 PASS；任一轮 FAIL 即该门 FAIL；任一轮待重跑即门待重跑；其余 NOT_PROVEN（原因按 reason_reduction）。",
    "shared_leg_group": "X1S.c8-sustained 的 16 条腿同时服务 concurrency_x1 与 soak。两门各自独立计算 NOT_PROVEN；报告不得把同一批 0 错误当作两条独立证据；某腿 void 时两门同时损失该腿，失败说明必须引用同一 leg_id；若某轮 instrument_limited，两门同时记 NOT_PROVEN(NP-INSTRUMENT)，且不得引用任一门的 PASS 作为合入依据。",
    "instrument_mde_disclosure": "每个门必须在冻结文本里写明 MDE/可检出性与推算依据；报告首页必须复述。未检出不得表述为已证明无退化。"
  }
}
```

### 4.1 X1（`concurrency_x1`）

**设计选择**

1. 仪器 = 8 客户端 × 500 请求/腿（100 预热 + 400 计时，16 个计时块）。理由不是占空比，
   而是腿级方差：6.20%（log 残差）vs 旧仪器 29%–33% 的逐腿 CV。
2. 主统计量 `R = tp_arm(F)/tp_arm(C)`，`tp_arm = Σ计时块请求数 / Σ计时块 wall`（只取
   `warmup=false`）；阈值一个不改（0.90 / 0.80 / 1.10 / 1.35）。
3. 点估计硬门保留：任一轮 `R < 0.90` 直接 FAIL。
4. p95 恢复 R83 读法：`p95>1.10` **无条件 FAIL**（不再要求 CI 下界 >1.00）；
   `p95 比 ≤1.10 但 CI 上界 >1.35` ⇒ `NP-EFFICACY`。
5. **恢复 v1 的 `p50_clause`**（v2 静默删除）：`p50 比 ≤1.10`，CI 上界 ≤1.20。
   相对 R83 是**新增**约束（R83 只把 p50 绝对值列为 report_only），因此不可能放宽。
6. `slow_rate` 三段梯保留，但阈值判据（V10）改为**只看 C 臂**，见 4.1.3。

**场景规格（X1S.c8-sustained；机读对象见附录 C 的 op O02，二者必须一致）**

| 项 | 值 |
|---|---|
| protocol / kind | `json-pipeline` / `sustained_c8` |
| driver | `sustained_c8_driver.py`（与 R83 soak 同一 driver） |
| 客户端 × 请求 | 8 × 500（100 预热 + 400 计时） |
| 块形状 | 每客户端 25 条/块、每块 200 条、共 20 块（4 预热 + 16 计时） |
| 间隔 | 块间 1.2 s、初始 refill 1.5 s、校准每客户端 1 条（共 8 条） |
| 记录 | 每腿 4,000 行；计时 3,200 行；schema 见 §1.2（8 字段） |
| 腿 | 每臂每轮 4 腿、共 16 腿；顺序 r1 `C F F C C F F C`、r2 `F C C F F C C F` |
| `meta.scenario` | 由包装器 `r84_campaign.py` 写 `X1S.c8-sustained`（driver 只写 label/leg） |
| `legs_note` | 2 腿/臂时每臂只有 3 种不同的重采样结果（{1,1}/{1,2}/{2,2}），跨臂 2×2 共 4 种；v1 的「3」指单臂、v2 的「4」指跨臂组合；该计数不作任何计算依据 |

**门条款（四元组：输入 → 计算 → 阈值 → 判决；机读对象见附录 C 的 op O03）**

| 条款 | 输入（字段/路径） | 计算 | 阈值 | 判决 |
|---|---|---|---|---|
| `X1-P1` / `X1-F1` 吞吐 | `summary.blocks[warmup=false].{requests,wall_ms}` | `tp_arm=Σreq/Σ(wall_ms/1000)`；`R=tp_F/tp_C` | `≥0.90` | `<0.90` ⇒ **FAIL**；`≥0.90` 且 CI 达标 ⇒ 继续 |
| `X1-P2` 吞吐 CI | 同上，leg 重采样 | cluster bootstrap 2,000 次，2.5% 分位 | `≥0.80` | 点估计过但下界 `<0.80` ⇒ 加入 `unmet` 的 `NP-EFFICACY` |
| `X1-P3/P4` / `X1-F2` p95 | `raw.duration_ns`（该轮该臂 12,800 条） | 线性插值 95 分位，比 F/C | `≤1.10`；CI 上界 `≤1.35` | 比 `>1.10` ⇒ **FAIL**（无条件）；比 `≤1.10` 但 CI 上界 `>1.35` ⇒ `NP-EFFICACY` |
| `X1-F3` p95 冗余闸 | 同上 | 同 | `>1.30` | **FAIL**（已被 `X1-F2` 蕴含） |
| `X1-P5/P6` / `X1-F4` p50 | `raw.duration_ns` | 线性插值 50 分位，比 F/C | `≤1.10`；CI 上界 `≤1.20` | 比 `>1.10` ⇒ **FAIL**；CI 超阈 ⇒ `NP-EFFICACY` |
| `X1-P7` / `X1-F5` slow_rate | `raw.duration_ns` | `#{d>4×p50(腿)}/3200`，按臂池化，比 F/C；2×2 Fisher | 比 `≤1.20` 通过；`>1.50` 且 `p<0.01` 失败 | 比 `>1.20` ⇒ 加入 `unmet` 的 `NP-TAIL`；**若同时有 efficacy 项，标签取 `NP-TAIL`**（§4.0.1 的归约函数） |
| `X1-M1..M3` merged | 两轮 8 腿 | 同 `tp_arm` 池化 | 同 | 一致性断言（数学上被两轮蕴含，不改变判决集合）；不成立 ⇒ `NP-EFFICACY`（C4） |
| `X1-F6/F7` 错误 | 见 §4.0.3（X1S 8 字段） | 记录分类 | 任一 fail 类 / 审计链断 / 腿级 summary 交叉核对不符 | **FAIL**（`fail_conditions[0]/[1]`） |
| 仪器 | Gate 0-X1、C 臂 slow_rate | 见 §4.1.3 | 见 §4.1.3 | `NP-INSTRUMENT`（两门同时） |
| 腿作废 | 见 `void_conditions_v84` 的 V11/V12 | 记录数/块数/stamp/`raw_sha256` | 见 §4.1.3 的分表 | void → 重跑 → 耗尽则 `NP-VOID` |

> **四个红线字面（v5，报告项 E7）**：门对象 `rule` 必须同时含 `>= 0.90`、`>= 0.80`、`<= 1.10`、
> `<= 1.35`。v4 的 `rule` 漏了「CI 下界 >= 0.80」字面（值仍在 `X1-P2` 与 `thresholds.x1_ci_lower`），
> v5 补回并由 `v5-selfcheck/thresholds.py` 逐字检查（见 `out/thresholds.log`）。

**断言与披露（必须逐字进入 report 的该门小节）**

- `assertion`：本门 PASS 的实际内容是「两轮点估计都 ≥0.90 且各 CI 条款成立」；4 腿时 CI 下界
  几乎没有约束力（SE=4.38% 时下界 ≈ 点估计 −8.6%，点估计 ≥0.90 必然 ≥0.81）。它**无法排除
  最多 20% 的吞吐退化**。
- `false_pass_disclosure`：真实 10% 退化仍有 **25.0%** 概率判 PASS（参数化 MC 24.45%，
  非参数腿级 bootstrap 25.00%）；真实 5% 退化约 79.5%；PASS≤5% 需真实退化 **≥12.94%**
  （线性近似 13.3%，对外只用 13.3%）。
- `mde`：σ_leg=6.20% → 4 腿 SE=4.38%、MDE=12.3%；合并 8 腿 SE=3.10%、MDE=8.7%（仅披露）；
  p95 逐腿 CV 5.44%(C)/11.34%(F) → SE=6.29%、MDE=**17.6%**、PASS≤5% 边界 15.19%–15.38%。
- `instrument_is_not_capacity`：c1→c16 吞吐不随并发增长（1531/1050/1149/1134 qps），本测量
  不在饱和区，不得据此给容量结论。

#### 4.1.3 Gate 0-X1（仪器前置）

| 检查 | 输入（字段路径） | 计算 | 阈值 | 缺失/失败时 |
|---|---|---|---|---|
| `repeat` | `summary.blocks[warmup=false].{requests,wall_ms}` | `tp = Σreq/Σ(wall_ms/1000)`；`|ln(tp₁/tp₂)|` | `<= 0.10` | `NP-INSTRUMENT` |
| `stall` | `raw.duration_ns` | `slow_rate`（同 §4.1） | 两次运行都 `<= 0.35`（0.35 = 2.13×R83 8 腿实测最大值 0.1641） | `NP-INSTRUMENT` |
| `idle_gap` | `summary.{block_gap_seconds,initial_refill_seconds,calibration.requests,calibration.failures,concurrency}` | 四个标量直接比较 | `block_gap_seconds<=5.0` 且 `initial_refill_seconds<=5.0` 且 `calibration.requests==concurrency` 且 `calibration.failures==0` | `NP-INSTRUMENT` |

**`idle_gap` 的依据**：driver 的 `HranaClient` 在空闲 > 5.0 s 时主动丢弃 keep-alive
（`scripts/perf-reliability/issue28/hrana.py:483-492`）。1.2 s 块间隔 + 1.5 s 初始 refill 均低于
该阈值，且每客户端在 block 0 之前已完成 1 次校准请求（共 8 条），因此计时窗口内不存在
「首请求携带建连」的结构性入口。

**`cold` 检查已删除（V-B 阻断 1）**：v2 引用 `connection_reused`，但 `run_request()` 只产出
`duration_ns/status/bytes/ok/error`（driver:65-95），worker 线程补 `worker/block/offset`
（driver:152-155）；R83 的 8 条 soak `raw.jsonl` 键集实测为 8 字段，`summary.json` 与
`meta.json` 都没有连接复用统计。**披露**：仪器无法验证「计时窗口内每条请求都复用同一条
keep-alive 连接」；`idle_gap` 只是必要条件。服务端若在窗口内关闭空闲连接，会表现为传输异常，
按 §4.0.3 判 **fail**（不是静默通过）。报告不得声称「实测连接复用率 100%」。
可选诊断（只报告、不参与判决、不得触发 NOT_PROVEN）：
`cold_proxy(leg) = wall_ms(block 4) / median(wall_ms(blocks 4..19))`。

**运行与失败处置**：C 臂、同一二进制、同一全新卷、连续 2 次 X1S c8 形状，目录
`legs/_gate0-x1-run1|run2`，不计入门禁腿、不占腿序槽位。失败记 `NP-INSTRUMENT`，两次运行
数据原样保留，报告写明三条 check 的实测值；不得重跑到通过，重跑上限 2 次（共 3 次尝试）。

**非对称性**：三条 check 只作用于 C 臂，只会把结果推向 NOT_PROVEN，且在任何门级求值之前运行，
不能覆盖已成立的 FAIL。

**V10 / V11 / V12（**分表**；机读对象见附录 C 的 op O15/O16）**

**为什么必须分表（V-C 阻断 B3）**：v3 把 V10 作为对象放进 `performance.void_conditions` 数组，又在
`retest_rule` 写「V10 是 instrument 不是 void」，两句话互斥，checker 按字面会对 V10 触发补跑。
v4 把两类条件**物理分开**：

- `performance.void_conditions` **保持 R83 的 9 条不动**（索引 [0]..[8] 与 `void_condition_index_note`
  完全一致，`clauses.items[5].list_lengths` 的 `n=9` 继续成立）；
- 新增 `performance.void_conditions_v84`（V11、V12 两条，本数组内索引 [0]/[1]）；
- 新增 `performance.instrument_conditions_v84`（V10 一条）。
- **void 集合 = `void_conditions` ∪ `void_conditions_v84`**；`instrument_conditions_v84` **不属于** void，
  不得据此补跑。该并集由 `performance.verdict_rules_addendum_v84.retest_rule_addendum` 显式声明。

| 编号 | 所在数组 | 条件（可执行） | 效果 |
|---|---|---|---|
| V10 | `instrument_conditions_v84[0]` | 某轮 **C 臂** `slow_rate > 0.35` | 该轮 `instrument_limited`；`concurrency_x1` 与 `soak` 同时 `NP-INSTRUMENT`。**只有 F 臂超阈不触发**（那只能由 slow_rate 三段梯判 FAIL 或 NP-TAIL）；在 B4 之后求值（B5） |
| V11 | `void_conditions_v84[0]` | 任一条 X1S 腿：`raw.jsonl` 行数 ≠ 4000；计时记录数 ≠ 3200；计时块数 ≠ 16；每客户端计时记录数 ≠ 400；`Σ(计时块 wall_ms) <= 0` | 该腿 void，按 `retest_rule` 重跑。**删除** v2 的「计时块 wall 之和 < 2.0 s」（会惩罚更快的候选）；占空比只报告 |
| V12 | `void_conditions_v84[1]` | 某腿 LEDGER 行未在其后一条腿开测前进入 git 历史，或五条 stamp 与冻结值不一致，或 LEDGER 行的 `raw_sha256` 与该腿 `raw.jsonl` 实测 sha256 不符 | 该腿 void，按 `retest_rule` 重跑（新 `rerun_index`）；旧腿原样保留；两门同时损失该腿。**删除** v2 的「该轮不得判 PASS」（与 retest_rule 冲突） |

**V12 的 `raw_sha256`（V-C R8 的闭合）**：v3 的 ledger 提交「只改 `legs/LEDGER.jsonl`」，因此
`raw.jsonl` 本身不受任何内容锚保护（可在提交后改写而不被发现）。v4 要求 LEDGER 每行**内含**
`legs/<leg_id>/raw.jsonl` 的 sha256；ledger 行随 commit 上链，于是 raw 的内容被间接锚住。
`rule_3b` 与 G6 都检查该字段；缺字段 ⇒ V12。

### 4.2 soak

**设计选择**

1. 与 X1 共用 `X1S.c8-sustained` 的 16 条腿（同一 driver、同一形状、同一记录 schema）。
2. 窗口改到**请求粒度**：每客户端 400 条计时请求，前 20% = 80 条、后 20% = 80 条，精确整除。
3. **绝对门 0.90 原样保留**，两轮都要满足；**删除**归因豁免与 0.75 灾变底线；**删除**
   「本征衰减」前提（R83 的块序列无衰减趋势：8 腿归一化池化 last8/first8 = **1.0126**，
   逐腿均值 **1.0168**、sd **0.0965**；v2 的 1.027 无法用任何归一化变体复现，已删除）。
4. **三个口径同时满足**才通过（E1 请求池化 / E2 逐腿比值均值 / E3 = R83 的 k=3 块等权）。
   理由：四种同样合理的加权在 R83 数据上跨越 0.8822–0.9176，任一单口径都能被 0.9% 的口径差
   翻转判决；要求全部 ≥0.90 使判据对口径选择不敏感，且**严格强于** R83 的任一读法
   （R83 冻结文本只写「最后 20%」，未冻结块数）。
5. **恢复 R83 的 `F/C 吞吐比 ≥ 0.90` 到本门 rules 内**（v2 把它迁到 X1 后 soak 不再承担，
   导致整体慢 30% 的候选仍可拿 soak=PASS）。该统计量与 X1 的 `R_round` 同腿同公式，冗余
   但消除「要素迁移」。

```json
{
  "gates_soak": {
    "scenario": "X1S.c8-sustained（与 concurrency_x1 共用 16 条腿）",
    "gate_sample_set": "该轮该臂 4 条腿 x 8 客户端 x 400 条计时记录（duration_ns），按 (block, offset) 的客户端请求序切窗。",
    "window_definition": {
      "unit": "客户端 x 请求序（不是块）",
      "first_window": "每个客户端第 1-80 条计时请求（400 x 20% = 80，精确整除）",
      "last_window": "每个客户端第 321-400 条计时请求",
      "no_rounding": "禁止任何 floor/ceil 的块数取整进入 E1/E2；E3 按 R83 原口径使用每腿前 3 / 后 3 个计时块，该取整只用于 E3。"
    },
    "estimators": {
      "E1": "decay_E1 = sum(全腿全客户端 first80.duration_ns) / sum(全腿全客户端 last80.duration_ns)",
      "E2": "decay_E2 = mean over legs of (sum(first80.duration_ns) / sum(last80.duration_ns))",
      "E3": "decay_E3 = mean(最后 3 个计时块的 throughput_qps，跨 4 腿共 12 块，块等权) / mean(最前 3 个计时块的 throughput_qps，跨 4 腿共 12 块，块等权)",
      "direction": "三者都是『越大越好』；等价写法：E1/E2 是时长比 first/last（= 吞吐 last/first），E3 直接是吞吐 last/first。"
    },
    "rule": "记录级分类先行（§4.0.3）：任一 fail 类记录 ⇒ 该腿 FAIL 且不可重跑；任一 void 类记录（429 / 任意配额拒绝 / session_moved）⇒ 该腿 void、不进入任何统计量求值、按 retest_rule 重跑。仅对无 void、无 fail 记录的腿：对 E1、E2、E3 各求 F 臂的 decay 值，两轮中每一轮的 E1、E2、E3 都必须 >= 0.90；并且两轮每轮的 F/C 吞吐比（同 4.1 的 R_round）都必须 >= 0.90。无归因豁免。",
    "fc_clause": "R_round(F/C) >= 0.90（与 concurrency_x1 的 X1-P1 同腿同公式；冗余但显式保留，防『soak 只看衰减』的语义漂移）",
    "errors_clause": {
      "order": "1) 逐记录分类（§4.0.3，X1S 8 字段 schema）→ 2) 剔除 void 腿 → 3) 只对有效腿做腿级 summary 交叉核对。禁止先看 summary 再判记录。",
      "record_rule": "任一 fail 类记录 ⇒ 该腿 FAIL（fail_conditions[0]），不可重跑；任一 void 类记录 ⇒ 该腿 void（不判 FAIL），按 retest_rule 重跑，该腿不进入任何统计量。",
      "leg_summary_cross_check": "仅对无 void、无 fail 记录的腿：summary.timed.status_counts 的键集 ⊆ {'200'} 且 timed.error_codes == {} 且 timed.failures == 0；meta.status_counts 的键集 ⊆ {'200'} 且 meta.outcome_counts == {}；summary.worker_errors == []。任一不成立 ⇒ 该腿 fail（fail_conditions[0]），不可重跑。",
      "consistency_rule": "腿级 summary 必须与逐记录分类一致：summary 声明 200/0 但 raw 里存在 void 或 fail 记录 ⇒ 证据不一致 ⇒ 该轮 instrument_limited（NP-INSTRUMENT），不得按 PASS 处理。",
      "outcome_unknown_proxy": "本仪器无 outcome 字段。平台把 outcome_unknown 表达为 HTTP 502 + 错误码，落在 fail 记录内，因此本条款严格强于 R83 的『0 outcome_unknown』。"
    },
    "not_proven_reasons": [
      "NP-VOID",
      "NP-INSTRUMENT",
      "NP-NOT-RUN"
    ],
    "PASS_cond_round": "该轮 (E1 >= 0.90) 且 (E2 >= 0.90) 且 (E3 >= 0.90) 且 (R_round >= 0.90) 且 errors_clause 成立。",
    "PASS_cond_merged": "两轮都满足 PASS_cond_round（本门不引入合并估计量；合并不产生新统计量）。",
    "FAIL_cond": "任一轮满足任一：E1 < 0.90；E2 < 0.90；E3 < 0.90；R_round < 0.90；fail_conditions[0]；fail_conditions[1]。",
    "NOT_PROVEN": "原因闭集仅 {NP-VOID, NP-INSTRUMENT, NP-NOT-RUN}：槽位作废耗尽 ⇒ NP-VOID；Gate 0-X1 或 V10 判 instrument_limited ⇒ NP-INSTRUMENT；从未开跑 ⇒ NP-NOT-RUN。本门无 CI、无尾部门，不产生 NP-EFFICACY / NP-TAIL；NP-REPORTING 由阶段 D 的 D3 在聚合期施加，不属于本门闭集。",
    "report_only": ["E1/E2/E3 的 C 臂值", "归因比 E1(F)/E1(C)", "逐腿 E1", "16 个计时块的归一化吞吐序列"],
    "noise_floor_disclosure": "8 腿 E1 均值 0.9190、腿级 sd 0.0847；4 腿时 SE≈0.042。在观测值附近 P(单轮 E1 < 0.90) 约 33%-42%，两轮都过约 34%-45%。加入 E2/E3 后该门的假 FAIL 率只会更高：在 R83 的 8 条腿上，E3 对 F 臂只做块级重采样的粗略蒙特卡洛给出 P(E3 < 0.90) ≈ 14.9%（20,000 次，腿不重采样，故为下界）。V-D 用同型 MC 复算得 17.95%-18.6%（seed 20261108；单腿 27.7%），本值不可逐位复现；两者都是下界，结论（合取后假 FAIL 只会更高）不受影响。精确值未评估，登记为 §13.1。",
    "mde": "本门是固定阈值判据，不用 MDE 表述。可检出性：真值 E1=0.85 时单轮 FAIL 概率约 88%；真值 0.95 时约 12%（z=(0.90-theta)/0.042）。三口径合取后 FAIL 概率只会更高。",
    "pacing_rule": "r84 **收紧**（相对 R83）。冻结 pacing = 8 客户端 x 500 请求/腿、100 预热 + 400 计时、块间 1.2 s（driver 见 docs/performance-review/2026-11-05-r72-deferred-close-default-ab/sustained_c8_driver.py）。**r84 不允许为规避 429 而调整块间隔**：样本量、并发数、轮次、块间隔四者一律不得调整；429 只能使该腿 void 并按 retest_rule 用同参数重跑。若重跑仍反复触发 429，则该槽位作废至上限 ⇒ NP-VOID（不得通过放宽 pacing 换取有效腿）。",
    "pass_function": "PASS iff 两轮都满足 rule。**429/配额拒绝 ⇒ 该腿 void 并重跑，不判 FAIL**；出现 5xx / outcome_unknown / 审计链不连续（`fail_conditions[1]`） / session_moved ⇒ FAIL。同一槽位作废满 2 次重跑仍未取得有效腿 ⇒ 该场景 NOT_PROVEN（void_exhausted），不得记 PASS。",
    "driver": "docs/performance-review/2026-11-05-r72-deferred-close-default-ab/sustained_c8_driver.py（8 客户端 × 500 请求/腿，100 预热 + 400 计时；块间 1.2 s）"
  }
}
```

> **三个 R83 键原样保留（V-C 阻断 B5 的闭合）**：`pass_function` 与 `driver` 在本块中**逐字等于
> R83 `performance.gates.soak.{pass_function,driver}`**（`post_merge_assertion` A09/A10 用 sha256 钉住），
> 因为 `clauses.pinned[8]`（SOAK-PF）与 `clauses.items[5].mirrors[3]` 都以 `performance.gates.soak.pass_function`
> 为镜像目标；`rule` 被重写但保留 `void` 这个词（`clauses.items[5].mirrors[8]` 的正则要求）。
> `pacing_rule` 被**收紧**（禁止调块间隔），因此相对 R83 与 v3 都更严。

> **pacing 收紧的容量后果（v5，报告项 E8）**：v4 把 `pacing_rule` 从「允许只调块间隔 1.2→2.0 s」
> 收紧为「样本量、并发数、轮次、块间隔四者一律不得调整」，429 不能再靠放宽间隔消化，只能同参数重跑；
> 同槽位重跑 2 次仍触发 429 ⇒ 该槽位作废、门记 `NP-VOID`。§9 的 22/36 min 是**规划值**，其中
> 1.8/1.5 min 的取整/重跑预留与 Gate 0-X1 的至多 4.5 min 已覆盖「最多 2 次重跑」的时间；
> pacing 收紧**不增加**该预留，只在耗尽时把结果推向 `NP-VOID`（详见 §13.14）。这不会放宽任何门槛，
> 但会降低有效腿的期望数量。

### 4.3 B1（`non_inferiority_latency` 的**整块替换**）

**为什么必须整块替换（V-A B4）**：R83 的 `non_inferiority_latency` 是单一 `rule` +
`applies_to` 四个字符串（`criteria.json:1650-1659`），没有「格」的概念。v2 只新增
`B1_clause` 子键（并把 `applies_to` 写成 `"B1.batch-20 json-pipeline"`），结果是
**旧 trimmed-mean 规则仍然作用于 B1**，同时可能匹配不到新子句 ⇒ 双规则或规则缺失。
v3 做**删除-插入**：整个对象被替换成「`applies_to` 逐项映射到唯一规则」的形态，
`applies_to` 的四个字符串保持 R83 原文（含 `"B1.batch-20 json"`），映射表写死。

**R83 自身 `:1659` 与 `:1706/:1708` 的矛盾**：`:1659`「PASS iff …；否则 FAIL」把
「CI 上界超阈」也判 FAIL，而 `:1706`/`:1708` 明确把「点估计通过但 CI 上界超阈」列为
NOT_PROVEN。v3 采用 **`:1706`/`:1708`** 读法，理由：(a) 它是 `verdict_rules` 章节的
全局权威，`:1659` 只是单个门的 `pass_function`，只应定义 PASS 的充分条件；
(b) `NOT_PROVEN_triggers[0]` 逐字描述了该情形。**是否更严**：在 R83 原文下这一格有两种
读法，v3 选的那一种把部分 FAIL 变成 NOT_PROVEN（只影响标签，不影响合入集合），为此 v3 在 4.0.5 里
**取消 NOT_PROVEN 的合入通道**——两种标签都不可合入，故合入集合不变。

```json
{
  "rule_b1": {
    "scenario_key": "B1.batch-20 json",
    "scenario_id": "B1.batch-20",
    "protocol": "json-pipeline",
    "gate_sample_set": "该轮该臂 4 条腿的全部计时样本（4 x 60 = 240 条 raw.jsonl 中 phase=='timed' 的 duration_ms）。点估计、CI、尾率都用这一组。",
    "timed_samples_per_leg": 60,
    "legs_per_arm_per_round": 4,
    "statistics": {
      "tm10": "10% trimmed mean：合并该臂 240 个样本后排序，去掉两端各 floor(0.10*240)=24 个，取中间 192 个的算术平均（与 R83 statistics.primary_statistic 同定义）",
      "p50": "线性插值 50 分位",
      "p75": "线性插值 75 分位",
      "tail_rate": "#{duration_ms > 4.0} / n（绝对阈值 4.0 ms，与 R83 尾率条款同值）"
    },
    "rule": "同时满足：(a) tm10(F)/tm10(C) <= 1.10 且其 4 腿 cluster-bootstrap 95% CI 上界 <= 1.20；(b) p50 比 <= 1.10 且其 CI 上界 <= 1.20；(c) p75 比 <= 1.10；(d) 不满足『tail_rate(F)-tail_rate(C) >= +5pp 且单侧 Fisher p < 0.05』。",
    "report_only": ["p95", "p99", "core_mean(duration<=4.0ms)", "逐腿 tail_rate", "逐腿 p50/p75/tm10"],
    "PASS_cond_round": "满足 rule。",
    "FAIL_cond": {
      "items": {
        "B1-F1": "任一轮 tm10 比 > 1.10",
        "B1-F2": "任一轮 p50 比 > 1.10",
        "B1-F3": "任一轮 p75 比 > 1.10",
        "B1-F4": "任一轮 tail_rate(F)-tail_rate(C) >= +5pp 且单侧 Fisher p < 0.05",
        "B1-F5": "任一轮 p50 比 > 1.30（显式冗余，已被 B1-F2 蕴含）"
      }
    },
    "NOT_PROVEN": "按 §4.0.1 的阶段 B：槽位耗尽 ⇒ NP-VOID；instrument ⇒ NP-INSTRUMENT；从未开跑 ⇒ NP-NOT-RUN；若同时存在「tm10 或 p50 的 CI 上界超阈」（NP-EFFICACY）与「尾率差 >= +5pp 但 Fisher p >= 0.05」（NP-TAIL），标签取 §4.0.4 序的最小元 **NP-TAIL**。本字段只列出可能成员，**不表示求值顺序**。",
    "why_keep_tm10": "tm10 是 R83 的 primary_statistic。若删掉它只留 p50/p75/tail，则存在输入：tm10=1.15 而 p50=1.00、p75=1.00、尾率差 <5pp（例如 15% 的请求慢 2 倍但仍在 4 ms 内）——R83 判 FAIL、删掉 tm10 的版本判 PASS。这是实质放宽，故 tm10 必须保留。",
    "why_4_legs": "2 腿时每臂只有 3 种重采样结果，CI 宽度由两条腿的巧合决定（R83 r2 的 tm10 CI = [0.8834, 1.3255]，宽 44%）。4 腿把重采样结果提到 35 种组合（4 腿取 4 的多重集数 C(7,4)=35），并保留固定边距（<=1.20）作为第二道约束。",
    "mde": "tm10 的逐腿 CV 实测 9.808%（8 腿 x 20 样本）；n=60 时该 CV 落在 [5.66%, 9.81%]（下界=全部为腿内抽样噪声、按 1/sqrt(3) 缩减；上界=全部为腿间真实差异）。4 腿 SE ∈ [4.00%, 6.94%]，MDE(2.8xSE) ∈ [11.2%, 19.4%]。p50 的逐腿 CV 1.736%、p75 3.122%；下表两值是 **n=20 的保守上界**（V-D R-6）：n=60 按 1/sqrt(3) 缩减为 1.98% / 3.57%，本字段一律用更保守的 3.4% / 6.1%。三者在 5%-15% 的真实退化上主要表现为 NOT_PROVEN(NP-EFFICACY)。",
    "tail_power": "n=240/臂、基线尾率 15%（R83 池化值；逐腿 10%-20%）。检出 15%->30% 的把握约 98.9%（2x2 单侧 alpha=0.05；V-D R-11 复算；v3 的 90% 是低估，更保守方向见本条）；检出 +5pp（15%->20%）的把握仍 <50%，故尾率条款只作灾难闸。"
  }
}
```

> **门级闭集（v5，P1 的闭合）**：`performance.gates.non_inferiority_latency.not_proven_reasons` 为
> 5 元闭集 `["NP-VOID","NP-INSTRUMENT","NP-NOT-RUN","NP-TAIL","NP-EFFICACY"]`，必须与
> `statistics_v84.gate_reason_closure.non_inferiority_latency` 逐项相同（A22 的第二个门）。
> 本节 JSON 块只展示 `rule_b1` 子对象；门级数组由附录 C 的 op O05 写入。`rule_b1.NOT_PROVEN`
> 文本只列可能成员，不定义闭集，也不表示求值顺序。

### 4.4 事前性（`preregistration_v84`）

**锚的设计（V-A B2）**：v2 以「远端分支 tip」（未绑定的占位符）作为锚，有两个缺陷：占位符未绑定，
且当证据提交被推送到同一分支时 ref tip 必然前进，`rule_7` 会把每条腿判 void。v3 改为
**内容寻址 + 不前进对象**：

- 主锚 = `criteria_sha256`（冻结 `criteria.json` 的字节哈希）+ `freeze_commit` + `freeze_tree`。
  三者写进 `criteria.json` 自身与 `freeze.txt`；
- 可选第三方锚 = 指向 `freeze_commit` 的 **annotated tag** 对象 sha（`refs/tags/r84-freeze-anchor`）。
  判据只比对 **tag 对象 sha**，永不比对分支 tip；
- **显式规定：向工作分支提交/推送证据（每腿一个 commit）不得使任何锚失效。** 只有改写
  `freeze_commit`（amend / rebase / force-push）才会改变 `criteria_sha256` 或破坏 ancestry，
  而那正是要检出的行为。

**规则表（机读对象见附录 C 的 op O17；两处必须一致）**

| 规则 | 内容（可执行） |
|---|---|
| `normative_sources` | `criteria.json`、`thresholds.json`、`protocol.md`、`gate0.md`、`adversarial.md`、`freeze.txt`（六件；`freeze.txt` 记录 **5 个内容文件**的 sha256/lines/bytes，checker 用 `git cat-file -p` 现算） |
| `rule_1` 单一来源 | 阈值/样本量/统计量/判定函数的**定义**只允许出现在上述六件。**唯一的镜像例外**：`checks/thresholds.json` 必须是 `thresholds.json` 的**逐字节副本**（sha256 相等），它只是加载入口、不是第七个规范来源（V-C R7 的闭合）。任何「值与 `thresholds.json` 不同」的副本 ⇒ FAIL；任何在副本之外新增的定义 ⇒ FAIL |
| `rule_2a` 扫描范围 | 全部文件；白名单仅六件 + `checks/thresholds.json`（字节相同）+ `legs/*/raw.jsonl`、`legs/*/soak/raw.jsonl`、`legs/*/metrics.json`、`legs/*/summary.json`、`legs/*/soak/summary.json`、`legs/perf-results.json`、`legs/invariants.json`、`legs/environment.json`（可含任意数字，但不得含阈值名） |
| `rule_2b` 结构化唯一性 | 对 `thresholds` 每个「名→值」全局唯一；任何文件（含 `checks/**` 与报告类）给出不同数值 ⇒ FAIL |
| `rule_2c` 散文禁新增阈值 | 无白名单例外；扫描「阈值/门槛/上限/下限 + 数字」与 `^[a-z0-9_]+_(floor\|ceiling\|upper\|lower\|alpha\|ratio\|max\|min\|pp)$ = 数字` |
| `rule_3a` 腿 stamp（5 条） | `criteria_sha256`、`criteria_commit`、`freeze_tree`、`protocol_sha256`、`freeze_tag_object`（或 `absent`）；写入 `leg.txt` 与 `meta.json`，全战役恒定；不符 ⇒ V12 |
| `rule_3b` 逐腿 ledger | 每腿结束、下一腿开测前，向 `legs/LEDGER.jsonl` 追加一行并 commit（只改该文件）；**该行必须含 `leg_id`、`start_utc`、`end_utc`、`raw_sha256`（该腿 `raw.jsonl` 的 sha256）与 `soak_raw_sha256`（若该腿有 `soak/raw.jsonl`）**。断言：每 `leg_id` 唯一 commit、`committer_time ∈ [该腿 end_utc, 下一腿 start_utc)`、ledger `start_utc` 严格单调、`raw_sha256` 与实测一致；**禁止一次 commit 覆盖多条腿**；最后一腿的时间窗右端取 campaign 收尾 commit 的 committer time |
| `rule_3b_feasibility` | R83 实测腿间隔中位 2.0 s；单文件 append+commit 远低于该窗口；commit 失败 ⇒ V12 重跑，不得事后补提交；包装器在 commit 返回后才记下一腿 `start_utc` |
| `rule_3c` 第三方锚 | 可选：指向 `freeze_commit` 的 annotated tag（比对 tag 对象 sha）或远端 CI run id；都不可得 ⇒ `third_party_anchor=absent`，首页复述（披露，不判 FAIL） |
| `rule_4` ancestry | `git merge-base --is-ancestor <freeze_commit> <evidence_head>`；追加证据 commit 不影响 |
| `rule_5` 时间序 | `min(start_utc) >= freeze_commit committer time + 1 s`（严格大于，避免秒级时间戳下的 <1 s 假通过）；`freeze.txt.frozen_at_utc <= min(start_utc)`；差值 <5 s 时报告写出实际值 |
| `rule_6` 双实现 | 必须有两个**独立**实现：`checks/check.py`（主）与 `checks/second_impl.py`（冻结在 `freeze.txt` 的 sha256），后者只实现 §4.0.1 的 4 阶段与 §4.0.3 的分类。有 CI 的门：两者差异 > CI 宽度/10 ⇒ `NP-EFFICACY`；无 CI 的门：相对差 >1e-6 或 Fisher p 落在 α 两侧不同侧 ⇒ `NP-EFFICACY`。两个实现的**标签不一致** ⇒ checker 报错（不得择一采信） |
| `rule_7` 锚不可变 | **5 个内容文件**的 sha256 与 `freeze.txt` 一致（`freeze.txt` 自身豁免自哈希，其完整性由 `freeze_commit` 与 tag 对象 sha 承担）；ancestry 成立；tag 对象 sha 恒定；任一不成立 ⇒ 该腿 void 且该轮不得 PASS。**不得**以远端分支 tip 变化作为 void 条件 |
| `rule_8` commit message | 每腿 `^r84-leg: leg_id=(?P<leg>[a-z0-9-]+) scenario=(?P<sc>[A-Za-z0-9._-]+) arm=(?P<arm>[ACF]) round=(?P<r>[12]) index=(?P<i>[1-4]) criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40})$`；收尾 `^r84-campaign: criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40}) legs=(?P<n>[0-9]+)$` |
| `anchor_must_not_block_evidence` | 向工作分支追加/推送每腿证据 commit **不得**使任何锚失效；锚只认内容哈希与不可前进的 tag 对象 |
| `freeze_txt_self_hash_exemption` | `freeze.txt` **不能**包含自身 sha256（文件不能哈希自己）。r84 规定：G1 只比对 5 个内容文件；`freeze.txt` 的完整性由 `freeze_commit` 的 blob sha（`git rev-parse <freeze_commit>:freeze.txt`）与可选的 annotated tag 对象 sha 共同承担。R83 的 `freeze.txt:65-67` 已有同类说明，r84 逐字沿用该做法（V-C R2 的闭合） |

### 4.5 与其它门的衔接

```json
{
  "verdict_rules_addendum": {
    "NOT_PROVEN_triggers_add": [
      "X1S 的 Gate 0-X1 判 instrument_limited 或 V10 成立 ⇒ concurrency_x1 与 soak 同时记 NOT_PROVEN(NP-INSTRUMENT)",
      "X1S 任一条腿槽位作废耗尽 ⇒ 该门 NOT_PROVEN(NP-VOID)（V11/V12 走 retest_rule）",
      "performance 从未开跑（construction probe 失败或 R83 意义的 Gate 0 未全 PASS）⇒ NOT_PROVEN(NP-NOT-RUN)，reason 双写 {construction_failed, not_run}",
      "判据要求的字段/文件不可得（采集缺失）⇒ NOT_PROVEN(NP-INSTRUMENT)",
      "报告首页缺少 conclusion_ceiling_display 的 6 项或块哈希不符 ⇒ 整份报告 NOT_PROVEN(NP-REPORTING)；若计算判决为 FAIL 则仍记 FAIL"
    ],
    "retest_rule_addendum": "r84 的 void 条件集合 = performance.void_conditions（R83 的 9 条，逐字不动）∪ performance.void_conditions_v84（V11、V12）。retest_rule 原文的『补跑只用于 performance.void_conditions 列出的条件』按本并集解释：V11/V12 可重跑，索引在各自数组内为 [0]/[1]。V10 在 performance.instrument_conditions_v84，**不是 void**，不得据此重跑；命中 V10 只产生 NOT_PROVEN(NP-INSTRUMENT)。补跑必须同参数、同顺序、新栈新卷；作废腿原始数据全部保留。",
    "merge_policy_override": "r84 中任何 NOT_PROVEN 一律不得合入（覆盖 R83 verdict_rules.NOT_PROVEN 与 verdict.round_rules[6] 的协调者批准通道；细则见 verdict.merge_policy_override_v84）。",
    "carry_over_precondition": "retention / write_w1 / non_inferiority_h1 / F1 / L1 允许沿用 R83 实测，但必须同时满足：平台 base/cand 与 worker base/cand 四个 sha256 与 R83 完全一致、fixture sha256 一致、宿主 uname 一致。任一不一致 ⇒ 该门必须在 r84 重测（完整版），不得沿用。",
    "carry_over_disclosure": "沿用项在报告里必须写 carried over from R83, criteria unchanged, binaries identical，并列出四个 sha256；不得与 r84 新测项混在同一张『本轮结果』表里。",
    "binary_identity_protocol": "构建时固定 GOFLAGS=-trimpath、-buildvcs=false、CGO_ENABLED=0、同一 go 工具链版本，并记录 go version -m <binary> 的 path/main.version/vcs.revision/vcs.modified。四个 sha256 的比对是沿用的唯一开关；go version -m 只作血缘披露，**不得**用它替代 sha256 相等。若重建后 sha256 不同（Go 二进制嵌入构建路径与 VCS 元数据，跨目录重建通常不同），处置唯一：走完整版重测，不得以『源码相同』为由沿用。"
  }
}
```

```json
{
  "thresholds": {
    "x1_throughput_floor": 0.90,
    "x1_ci_lower": 0.80,
    "x1_p95_ceiling": 1.10,
    "x1_p95_ci_upper": 1.35,
    "x1_p95_hard_fail": 1.30,
    "x1_p50_ceiling": 1.10,
    "x1_p50_ci_upper": 1.20,
    "x1_slow_rate_ratio": 1.20,
    "x1_slow_rate_fail": 1.50,
    "x1_slow_rate_alpha": 0.01,
    "soak_decay_floor": 0.90,
    "soak_fc_floor": 0.90,
    "b1_tm10_ceiling": 1.10,
    "b1_ci_upper": 1.20,
    "b1_p50_ceiling": 1.10,
    "b1_p50_ci_upper": 1.20,
    "b1_p75_ceiling": 1.10,
    "b1_p50_hard_fail": 1.30,
    "b1_tail_delta_pp": 5.0,
    "b1_tail_alpha": 0.05,
    "b1_tail_absolute_ms": 4.0,
    "gate0_repeat": 0.10,
    "gate0_stall": 0.35,
    "gate0_idle_gap_max_seconds": 5.0,
    "x1s_clients": 8,
    "x1s_timed_requests_per_leg": 3200,
    "x1s_timed_blocks_per_leg": 16,
    "x1s_records_per_leg": 4000,
    "x1s_legs_per_arm_per_round": 4,
    "b1_samples_per_leg": 60,
    "b1_legs_per_arm_per_round": 4,
    "f1_l1_tm_ratio": 1.10,
    "f1_l1_ci_upper": 1.20,
    "h1_tm_ratio": 1.10,
    "h1_ci_upper": 1.25,
    "w1_platform_ratio": 1.10,
    "w1_platform_ci_upper": 1.30,
    "w1_total_ratio": 1.15,
    "retention_floor": 0.90,
    "retention_band": 0.10
  }
}
```

> `thresholds.json` 是 `thresholds` 对象的落地文件（冻结件之一），checker 必须**加载**它而
> 非硬编码（G7b）。上表 40 项覆盖了 v2 遗漏的全部阈值名（1.30 硬 FAIL、p75、尾率 +5pp 与
> α、Gate0 0.10/0.35/5.0、V11 的 3200/16/4000、样本量与腿数）。

---

## 5. 判断 A：X1 的门槛形态

**裁决：保留点估计硬门 `R >= 0.90` 两轮都要满足（与 R83 `:1670`/`:1672` 一致）；
p95 恢复「点估计超阈即 FAIL」；新增 p50 与 slow_rate 两个附加约束。**

理由：

1. **方向**。v2 的 `R<0.90 且 CI 上界<1.00` 式 FAIL 在 4 腿（SE=4.38%）下近乎空转，
   但文本会被读成「引入更宽容的三态」。v3 直接写「点估计超阈即 FAIL」。
2. **可比性**。R83 的 X1 就是被 0.90 点估计判 FAIL 的（r1 0.8302）。要说明「上一轮 FAIL
   是仪器问题」，唯一有说服力的写法是**阈值不动、只换仪器**。
3. **p95 的 FAIL 边界**必须与 R83 `:1705`「含点估计超阈值」一致。v2 的 1.10–1.13 带宽
   相对 R83 是形式放宽（同一数据 R83 判 FAIL、v2 判 NOT_PROVEN），已删除。
4. **CI 下界 0.80 的处置**：保留为 PASS 的一部分，但在冻结文本里写清它几乎不约束任何东西
   （4 腿时 CI 下界 ≈ 点估计 −8.6%，点估计 ≥0.90 必然 ≥0.81），其作用只是「CI 因簇数少而
   变宽时把门推向 NOT_PROVEN」以及作为「无法排除最多 20% 退化」这句话的出处。
5. **不采用 `CI 下界 >= 0.90`（真非劣检验）**：它会把 10% 退化的 PASS 概率压到 ≈1%，但代价是
   几乎全部候选落 NOT_PROVEN（真非劣候选也需 `R̂ >= 1.02`）。这是语义选择，需用户裁决，
   列入 §8 备查。

---

## 6. 决策表与真值表（可执行）

### 6.1 单门决策表（阶段 B → C；与 §4.0.1 逐行等价）

| 优先 | 阶段 | 输入条件 | 判决 | 备注 |
|---:|---|---|---|---|
| 1 | B1 | 任一腿（含 void 腿）存在 fail 类记录（§4.0.3 / §1.3），或审计链不连续 | **FAIL** | 终局，不可被后续覆盖 |
| 2 | B2 | `rerun_index == 2` 且无完整有效腿集 | `NOT_PROVEN(NP-VOID)` | 此时无数据可判 FAIL |
| 3 | B3 | 存在 void 腿 **且** `rerun_index < 2` | `PENDING_RERUN` | 不是判决；checker 必须拒绝输出结论 |
| 4 | B4 | 完整有效腿集上任一 `FAIL_cond` 项成立 | **FAIL** | X1-F1..F7 / B1-F1..F5 / soak 五项 |
| 5 | B5 | `instrument_limited`（Gate 0-X1 或 V10） | `NOT_PROVEN(NP-INSTRUMENT)` | X1 与 soak 同时 |
| 6 | B6 | 未满足的 PASS 要求非空 | `NOT_PROVEN(min(原因集合))` | 归约见 §4.0.1 的 `collect_unmet_pass_reasons` |
| 7 | B7 | 全部 PASS 要求成立 | **PASS** | 正面证明 |
| 8 | B8 | 以上皆非 | **checker 报错** | 不得输出标签 |
| — | C1–C5 | 门级聚合：FAIL → 待重跑 → merged → 其它 NP → PASS | — | 见 §4.0.1 |
| — | D1–D5 | performance 聚合：FAIL → 待重跑 → **NP-REPORTING** → PASS → 其它 NP | — | 见 §4.0.1 |

**B2 与 B3 的顺序无关**（互斥）：`rerun_index == 2` 与 `rerun_index < 2` 不能同时成立，所以把
「待重跑」写在「耗尽」之前还是之后都不改变任何输入的标签。v3 在这里被指出「表里 2 在 3 之前、
参考实现 3 在 2 之前」（V-C 5.2(f)），根因是这两行**当时并不互斥**（v3 的 B3 只要求「存在 void 腿」）；
v4 把互斥条件写进定义后，顺序不再可观察。`v5-selfcheck/truth_table.py` 对 8 种顺序组合各跑一遍 28 组输入（v4 时为 `v4-selfcheck/refimpl.py` 的两种），
断言 28/28 标签相同（`--order-swap` 检查）。

### 6.2 真值表（28 组边界输入，全部经参考实现验证，判决唯一）

「其余输入」一律取 PASS 值：`R=1.00 / R_CI=[0.93,1.04] / p95=1.00 / p95_CI=[0.92,1.10] /
p50=1.00 / p50_CI=[0.95,1.08] / slow=1.00(p=1.0) / E1=E2=E3=1.00 / R_FC=1.00 /
tm10=1.00 / tm10_CI=[0.92,1.10] / p50_B1=1.00 / p75=1.00 / tail=0pp(p=1.0) / 无 void / 无 fail 记录 /
报告 CC 齐全 / 有完整有效腿集 / `rerun_index=0` / 无采集缺失 / 已开跑`。
参考实现 28/28 命中（`v5-selfcheck/out/truth-table.log`；v4 时为 `v4-selfcheck/refimpl.py`）。

| # | 关键输入 | 判决 | 决定性规则 | 说明 |
|---:|---|---|---|---|
| 1 | 全部取默认 PASS 值 | **PASS** | B7 | 基线 |
| 2 | `p95=1.12, CI=[0.99,1.26]`（r1） | **FAIL** | X1-F2 | **v2 在此判 NOT_PROVEN，是错的**：R83 `:1705` 的 FAIL 含「点估计超阈」 |
| 3 | `p95=1.08, CI=[0.99,1.40]` | `NOT_PROVEN(NP-EFFICACY)` | X1-P4 | 点估计过、CI 上界 1.40>1.35 |
| 4 | `slow_rate 比=1.35` | `NOT_PROVEN(NP-TAIL)` | B6 归约 | 落在 (1.20,1.50] |
| 5 | `slow_rate 比=1.60, p=0.005` | **FAIL** | X1-F5 | 灾难闸 |
| 6 | `slow_rate 比=1.60, p=0.02` | `NOT_PROVEN(NP-TAIL)` | B6 归约 | 点估计超 1.50 但 Fisher 不显著 |
| 7 | `R1=0.895` | **FAIL** | X1-F1 | 吞吐点估计硬门 |
| 8 | `R=0.905 两轮, CI 下界=0.78` | `NOT_PROVEN(NP-EFFICACY)` | X1-P2 | 功效不足 |
| 9 | `soak E1(r1)=0.895` | **FAIL** | soak E1<0.90 | 绝对门 |
| 10 | `soak E1(r1)=0.930, E3(r1)=0.885` | **FAIL** | soak E3<0.90 | 三口径合取 |
| 11 | `instrument_limited(r1)`，其余全 PASS | `NOT_PROVEN(NP-INSTRUMENT)` | B5 | X1 与 soak 同时 |
| 12 | `instrument_limited(r1)` + `R1=0.88` | **FAIL** | B4 / X1-F1 | **FAIL 先于 instrument** |
| 13 | 某腿槽位作废达 2 次重跑（无 fail 记录） | `NOT_PROVEN(NP-VOID)` | B2 | 该门无有效腿集 |
| 14 | `B1 tm10=1.05, CI 上界=1.25` | `NOT_PROVEN(NP-EFFICACY)` | B1-(a) CI | 点估计过、CI 超 1.20 |
| 15 | `B1 p75=1.15`（tm10=1.02） | **FAIL** | B1-F3 | 新增共主统计量 |
| 16 | 报告首页缺 CC-3（其余全 PASS） | `NOT_PROVEN(NP-REPORTING)` | **D3** | **D3 在 D4 之前**：不可能得到 PASS |
| 17 | `B1 尾率差=+6pp, p=0.20` | `NOT_PROVEN(NP-TAIL)` | B6 归约 | 方向对但未显著 |
| 18 | `p95=1.29` | **FAIL** | X1-F2 | 1.30 冗余闸永远达不到 |
| 19 | `F slow=0.40 / C slow=0.10`（比 4.00, p<0.01） | **FAIL** | X1-F5 | **不得洗成 instrument**（C 臂 0.10 ≤0.35，V10 不成立） |
| 20 | 两臂 slow 均为 0.40（比 1.00） | `NOT_PROVEN(NP-INSTRUMENT)` | V10 / B5 | 宿主级尾部失控 |
| 21 | `X1 p50=1.15` | **FAIL** | X1-F4 | 新增 |
| 22 | `B1 p50=1.20`（tm10=1.08, CI=1.15） | **FAIL** | B1-F2 | 新增 |
| 23 | **`not_run`**：construction probe 失败（无任何腿） | `NOT_PROVEN(NP-NOT-RUN)` | A3 | 阶段 B/C 跳过；reason 双写 `{construction_failed, not_run}` |
| 24 | **采集缺失**：X1S 的 `duration_ns` 字段不存在 | `NOT_PROVEN(NP-INSTRUMENT)` | B5 / 字段可得性 | 不得当成 PASS，也不得当成 not_run |
| 25 | **同时命中 CI 超阈与慢率带内**（`p95_CI=1.40` 且 `slow=1.30`，单轮） | `NOT_PROVEN(NP-TAIL)` | B6 归约 | **V-C 5.2(a) 的构造用例**：v3 的参考实现给 `NP-EFFICACY`，v4 必须给 `NP-TAIL` |
| 26 | **B1 同时命中 CI 超阈与尾率 +6pp（p=0.20）** | `NOT_PROVEN(NP-TAIL)` | B6 归约 | 同上，B1 分支 |
| 27 | **soak 某腿出现 1 条 429**（`rerun_index=0`） | `PENDING_RERUN` | B3 | 该腿 void、不进入统计量；不是 FAIL（V-C 5.2(e)） |
| 28 | **soak 同腿 429 且 `rerun_index=2`** | `NOT_PROVEN(NP-VOID)` | B2 | 耗尽 |

**唯一性论证（V-D 阻断 B-2 的闭合）**：判决函数是 **4 阶段、8+5+5 分支**的顺序函数，其互斥性逐条为：

1. 阶段 A 的 A3（`not_run`）独占：命中即终止，且「未开跑」与「有 fail 记录」互斥（未开跑没有记录）。
2. 阶段 B 的 **B1 是终局**（FAIL 不可被任何后续覆盖）；B1 不要求腿集完整。
3. **B2 与 B3 由 `rerun_index` 的取值构造性互斥**（`==2` vs `<2`）。
4. **B4 要求 `complete_valid_set == true`**（即 B2/B3 都不命中，见谓词定义），因此「4 要求**存在**
   完整有效腿集」。v3 §6.2 写的「4 要求**无**有效腿集」是**反向错误**（V-D B-2），v4 已改；
   若按 v3 的写法实现，`FAIL_cond` 永远无定义、全部 FAIL 会落空。
5. **B5 与 B6/B7 由 `instrument_limited` 的取值互斥**（命中 B5 即返回）。
6. **B6 与 B7 由 `unmet == ∅` 与 `unmet != ∅` 分割**；B8 只捕获「两者皆非」的实现错误。
7. 阶段 C 的 C1–C5 由阶段 B 的标签唯一决定（FAIL / PENDING / 双 PASS+merged / 双 PASS 无 merged /
   其余）；**C4 只可能在「两轮都 PASS 但 merged 不成立」时命中**，而 merged 是纯函数。
8. 阶段 D 的 D1–D5 由各门标签与 `reporting_ok` 唯一决定，且 **D1 先于 D3 先于 D4**：
   「FAIL + CC 缺失」⇒ FAIL（不降级），「全 PASS + CC 缺失」⇒ `NP-REPORTING`（不可能 PASS）。

因此给定同一组输入不可能出现两个标签。`PENDING_RERUN` 不是判决，checker 在它出现时必须拒绝输出结论。
**28 组输入的完整判定见 `v5-selfcheck/truth_table.py`；它在 8 种 B2/B3 × B6/B7 顺序组合下各跑一遍，
断言 28/28 标签不变**（顺序无关性的机器证明）。

---

## 7. 结论上限的解释（供报告作者）

1. **「能证明无 ≥13.3% 退化」是有条件的**：只在 X1 判 PASS 时成立。X1 判 NOT_PROVEN 时
   连这句话都不能说（CC-1 是条件句）。
2. **「不能证明无 ≥10% 退化」是数学事实**：`P(PASS | 真值 0.90) = 24.45%~25.00%`。
   任何「X1 PASS 说明没有 10% 退化」的表述都是过度声称。
3. **不要用 soak PASS 去补 X1 的缺口**：soak 测的是窗口内前 20% 与后 20% 的比值，对
   「整体慢 10% 但不衰减」的一阶导数为 0。两门共享腿组，但结论不可互替。

---

## 8. 授权边界清单

**本设计不含任何门槛放宽，无需额外授权。** 下列各项是「若要做，必须由用户裁决」的可选增强，
不进入 v4 默认设计：

| # | 项 | 需授权的原因 | 不做的后果 |
|---|---|---|---|
| A1 | X1 的 PASS 改为 `CI 下界 >= 0.90`（真非劣检验） | 语义选择：几乎全部候选落 NOT_PROVEN | 保留 25.0% 的 10% 退化误判 |
| A2 | 连续窗口（`--block-gap-seconds 0` + 配额 ≥2,500 rps） | 改的是**被测环境的准入参数** | 占空比 7.8%–12.4%，低频停顿可能一次都不命中 |
| A3 | 非 Python 闭环客户端（Rust/Go） | 新增测量设施 | 结论上限停在 13.3% |
| A4 | 第三方时间锚用远端 CI run / 签名 tag | 需远端写权限 | `third_party_anchor=absent`（§13.4） |
| A5 | 允许 NOT_PROVEN 在协调者批准后合入 | 放宽合入通道 | 无（v4 有意取消该通道，且用 `verdict.merge_policy_override_v84` 把 round 层也一并封住） |

---

## 9. 成本与腿数

单腿耗时取自 R83 `legs/campaign.log` 的 `leg#N <scenario>` 与 `leg#N rc=0` 两行时间戳
（72 腿全部配平：腿内合计 1,415 s = 23.58 min，首腿到末腿墙钟 26.10 min）。

**数据来源与口径（v6，报告项 R6）**：上面三个数字**只**从 `legs/campaign.log` 的腿边界复现——
逐腿 `leg#N <scenario>` 行到同号 `leg#N rc=0` 行的时间差求和 = **1,415.0 s**；首腿起点
`2026-11-08T19:22:45Z` 到末腿终点 `2026-11-08T19:48:51Z` = **1,566.0 s = 26.100 min**；差值
**151.0 s = 2.517 min**（≈ 表中 2.52 min）即 71 个腿间间隔（中位 2.00 s，实测区间 2–3 s，合计 151.0 s）。
**不得改用 `legs/*/meta.json` 的 `start_utc`/`end_utc`**：两者都是**整秒**戳（无小数秒）。逐腿对照
72 条腿：**66 条完全相等，6 条在某一端相差 1 s**（4 条起点、2 条终点），逐腿求和得 **1,409.0 s**，
与腿边界口径差 **6.0 s**——这是整秒截断在 72 条腿上的累计，不是测量误差，也不能把两个口径混用。
v6 与 `v6-selfcheck/r6_cost.py` 一律以 `campaign.log` 腿边界为准。

| 场景 | R83 单腿中位 | r84 单腿 | 腿数（最小版） |
|---|---:|---:|---:|
| X1S.c8-sustained | 45 s（43–46） | 45 s | 16 |
| X1L.ladder | 21 s（20–22） | 21 s | 4 |
| B1.batch-20 | 15 s（14–16） | 15 s | 16 |
| F1 / L1 / H1 / W1 | 16 / 15.5 / 15 / 17 s | 沿用 | 0（沿用）或 40（重测） |

| 版本 | 触发条件 | 腿数 | 墙钟 |
|---|---|---:|---|
| 最小版 | 四个二进制 sha256 + fixture sha + uname 与 R83 完全一致（§4.5 `carry_over_precondition`） | **36** | ≈22 min（推导见下） |
| 完整版 | 上述任一不一致 | **84**（+F1 json 12、F1 pb 12、L1 8、H1 8、W1 8，含 retention） | ≈36 min（推导见下） |

**墙钟推导（V-D R-7 的闭合；v3 只给了结果，未给算式）**：
腿内合计 = `16×45 + 4×21 + 16×15 = 1,044 s = 17.4 min`（最小版）；完整版再加
`12×16 + 12×16 + 8×15.5 + 8×15 + 8×17 = 764 s`，合计 `1,808 s = 30.1 min`。
固定开销按 R83 的实测结构外推：R83 是 72 腿、腿内 1,415 s（23.58 min）、首腿到末腿墙钟 26.10 min（三者都是 `legs/campaign.log` 腿边界口径，见本节首段；`meta.*_utc` 的整秒戳逐腿求和为 1,409.0 s，差 6 s），
**总开销 2.52 min**，其中 71 个腿间间隔（实测中位 2.0 s）约 2.37 min，campaign 收尾约 0.15 min。

- 最小版：`17.4 + 35×2.0/60 (1.17) + Gate 0-X1 两次 45 s (1.50) + 0.15 = 20.2 min`；
- 完整版：`30.1 + 83×2.0/60 (2.77) + 1.50 + 0.15 = 34.5 min`。

两个数与表中 22 / 36 min 相差 1.8 / 1.5 min，是**冻结时预留的取整与重跑余量**（Gate 0-X1 允许
3 次尝试时各再加至多 1.5 min）。v4 保留 22 / 36 作为**规划值**，并在 `freeze.txt` 里同时记录
推导值与预留量；不得把 22/36 当作实测下界引用。

**pacing 收紧后的预留（v5，报告项 E8）**：v4 起 `soak.pacing_rule` 禁止调整块间隔（相对 R83 的
「允许只调 1.2→2.0 s」是收紧）。上表的 22/36 min 已含「最多 2 次同参数重跑」的 1.8/1.5 min 预留
与 Gate 0-X1 的至多 4.5 min；pacing 收紧**不改变**这两个数字，只把「反复 429」从「放宽间隔换取
有效腿」改为「槽位作废 ⇒ `NP-VOID`」。因此该收紧不会增加墙钟预算，但会降低有效腿的期望数量；
不得据此把 22/36 min 当作实测下界，也不得为规避 429 而临时加时间或加配额（见 §13.14）。

> 二进制身份的处置写死在 §4.5 `binary_identity_protocol`：**sha256 相等是沿用的唯一开关**。
> Go 二进制含构建路径与 VCS 元数据，跨目录重建通常不等；此时只能走完整版，不得以「源码相同」
> 或 `go version -m` 的 `vcs.revision` 相同为由沿用。该判定必须在冻结时做一次（记录在
> `freeze.txt`），不得在测量后改判。

---

## 10. checker 方案

`check.py`（R83，3,744 行）无法原样复用：C47 的闭集、rev5/rev6 prose 比对与 REV 链意味着
「参数化」等于重写契约检查。v3 采用**新写 performance-only checker**（约 600–800 行），
最小覆盖面 8 组 + 2 条回归钉：

| 组 | 检查内容 | 机检对象 |
|---|---|---|
| G1 冻结钉 | **5 个内容文件**（`criteria.json`、`thresholds.json`、`protocol.md`、`gate0.md`、`adversarial.md`）的 `git cat-file -p <freeze_commit>:<path>` 逐字节 vs `freeze.txt` 的 sha256/lines/bytes；`frozen_at_utc` <= 首腿 `start_utc`；`criteria_sha256` == 冻结值。**`freeze.txt` 自身豁免自哈希**（`rule_7` 的 `freeze_txt_self_hash_exemption`：其完整性由 `git rev-parse <freeze_commit>:freeze.txt` 的 blob sha 与可选 tag 对象 sha 承担；V-C R2） | `freeze.txt` + 5 文件 |
| G2 腿清单/腿序/样本量 | `legs_order_round*` 与实际腿的 `(scenario, arm, round, index)` 逐项比对；**`index` 取 `meta.leg_index`**（`leg.txt` 没有 `index:` 行，V-D R-15），`scenario`/`arm`/`round` 取 `leg.txt` 与 `meta.json` 的对应行并要求两者一致；`meta.json.scenario == scenarios[].id`（X1S 腿必须是 `X1S.c8-sustained`，由包装器写入）且 `meta.kind == "performance-leg"`；`raw.jsonl` 行数 == 4000（X1S）/ == 204（X1L，含 4 条 `record_type=="concurrency_metrics"`）/ == **60 且全部 `phase=="timed"`**（B1 每腿；B1 的 raw 不含预热记录，见 §1.3）；B1 每臂每轮的 `gate_sample_set` = 4 腿 × 60 = **240**；**仅 X1S 腿**（`soak/summary.json`）的 `summary.blocks` warmup/timed 计数 == 4/16；X1L 与 B1 只有 `summary.json`（无 `blocks` 键），不适用该计数（v5 更正，v4-audit G2） | `legs/*/{leg.txt,meta.json,raw.jsonl,soak/summary.json}` |
| G3 公式重算 | 用冻结公式重算 R、p95、p50、slow_rate、E1/E2/E3、F/C、B1 的 tm10/p50/p75/tail，与 `legs/perf-results.json` 的声明值逐位比对（容差 1e-9）；**并断言点估计/CI/逐腿明细用同一个 `gate_sample_set`**；**样本集字段名只允许 `statistics_v84.sample_set_field_whitelist` 列出的 `gate_sample_set` / `ci_sample_set`，出现名为 `sample_set` 的键 ⇒ checker 报错**（v5，v4-audit 字段名白名单）；**并断言 `decay_*` 的方向**（重算 `Σfirst/Σlast` 与声明的 throughput last/first 一致）；**并断言 `percentile` 只有一个实现**（`nearest-rank` 只允许在 `statistics_v84.legacy_mode_note` 出现 1 次）。r84 的 `perf-results.json` 必须新增 E1/E2/E3/slow_rate/p50 的声明值（R83 的该文件只有 `last_over_first`(=`E3`)/`c8_p95`/`c8_qps`/`p95_ratio`/`qps_ratio`，V-D R-16）；生产者 = `r84_campaign.py`，schema 见 §10.1 | `legs/perf-results.json` |
| G4 三态判定 | 按 §4.0.1 的**四阶段**求值（A→B→C→D，checker 必须实现该顺序而非集合求交）；每门一个权威定义；`PASS_cond_round` 与 `PASS_cond_merged` 同时成立；NOT_PROVEN 原因 ∈ **6 个 ID** `{NP-REPORTING, NP-VOID, NP-INSTRUMENT, NP-NOT-RUN, NP-TAIL, NP-EFFICACY}`，且该门的原因 ∈ `statistics_v84.gate_reason_closure[gate]`（`NP-REPORTING` 只允许出现在阶段 D）；**三门 gate 对象的 `not_proven_reasons` 必须与闭集逐项相同（A22，v5 起为真检查）**；**`verdict.merge_policy_override_v84.superseded_paths` 是「残留批准措辞」的唯一白名单，checker 必须读它、不得硬编码路径（v5，E4）** | 同上 |
| G5 安全不变量 | 每腿审计链连续；`metrics["after"]["platform"]["session_seats|active_permits|unknown_held_permits"]` 均为 0（**顶层没有这三个键**，V-D R-14）；**`meta.launcher_stop.outcome == "clean"` 且 `meta.launcher_stop.reason == "terminal_proof_written"` 且 `meta.launcher_stop.unresolved_operations == false`**（`legs/` 下**不存在** `launcher-stop.json`；同名布尔 `meta.launcher_stop.terminal_proof_written` 实测 72/72 为 `null`，**不得**读作布尔值，V-D B-1）；无 `outcome_unknown`/502/503/`audit_unavailable`；观测器开关全 0；平台/worker sha256 起止一致 | `legs/*/meta.json`、`legs/invariants.json`、`legs/*/metrics.json` |
| G6 事前性 | ancestry；`min(start_utc) >= freeze committer time + 1 s`；五条 stamp 恒定；逐腿 ledger commit 时间 ∈ [该腿 end_utc, 下一腿 start_utc)；ledger start_utc 严格单调；**ledger 行的 `raw_sha256`/`soak_raw_sha256` 与该腿 raw 实测 sha256 相同**；commit message 匹配 rule_8 正则；tag 对象 sha 恒定（若存在） | `legs/LEDGER.jsonl`、`legs/*/leg.txt`、git 对象 |
| **G7b 阈值清单钉** | `checks/thresholds.json` 与冻结的 `thresholds.json` 逐字节相同（sha256）；checker 从该文件**加载**阈值（源码中不得出现清单内的数值字面量，扫描时剥离注释与 docstring）；`--self-check-mutation` 跑 8 组变异（例如 `x1_p95_ceiling` 1.10→1.12 时，一个 p95=1.11 的固定输入必须由 FAIL 翻成 NOT_PROVEN/PASS），任一变异未翻转 ⇒ checker 不合格 | `thresholds.json`、`checks/thresholds.json` |
| G7 **回归钉（legacy 模式）** | `--legacy-r83` 对 `$D`（只读）复现旧口径并输出 FAIL：① soak k=3 块等权 = `C-r1 0.8675 / C-r2 0.9124 / F-r1 0.8913 / F-r2 0.9048`，r1 `0.8913<0.90` ⇒ `soak=FAIL`；**该口径每轮每臂只有 2 腿 6 块，12 块 = 两轮合计**（V-C R4：按字面硬编码「4 腿 12 块」会复现不出 0.8913）；② X1 ladder c8 池化（`qps = n_total / Σ(elapsed_ms/1000)`；p95 = c8 样本合并后线性插值）= qps `0.8302 / 1.5000`、p95 `0.7573 / 0.6877`，r1 `0.8302<0.90` ⇒ `concurrency_x1=FAIL`；③ `non_inferiority_latency` 对 B1 不得输出 PASS（r2 tm10=1.0944、CI 上界 1.3255>1.20 ⇒ NOT_PROVEN；本轮已独立复算，见 §2.6）。**数据源披露**：`$D/legs/**` **不在** `ea63e9f6` 内（§1.1），legacy 模式必须先把 worktree 的 `legs/**` 复制进 run 目录并在报告里记 `legacy_data_source = <commit>:<path>`；复制件缺失 ⇒ G7 判「不可执行」，不得判通过 | `$D/legs/**`（worktree，只读） |
| **G8 报告首页** | 解析报告首页（前 120 行）内的 `<!-- r84-conclusion-ceiling:begin -->`…`end` 块：按 §0.2 的规范化与**无分隔符连接**规则逐项比对 6 条（顺序必须为 CC-1..CC-6，逐项 sha256 与块 sha256 都要匹配）；并检查每个门的 verdict 小节含一行 `ceiling_refs: <逗号分隔的 CC 编号>` 且与冻结映射一致（`concurrency_x1→CC-1,CC-2,CC-4,CC-5`；`soak→CC-5,CC-6`；`non_inferiority_latency→CC-3,CC-6`）。**报告文件名与落点**：`<evidence_dir>/round-<round>-verdict.md`，唯一允许的 `round` 取值 = `r84`（即 `round-r84-verdict.md`）；同一文件必须同时被 `G8` 与人类阅读使用；文件名不符 ⇒ 该检查视为「首页缺失」。缺失或不符 ⇒ `NP-REPORTING`（阶段 D 的 D3）；若计算判决为 FAIL 则仍记 FAIL | `round-r84-verdict.md` |

**G1–G7 失败时的判决映射（v3 缺失，V-C R5；本表为新增，只收紧不放宽）**

| 组 | 失败含义 | 映射 |
|---|---|---|
| G1 / G6 / G7b | 冻结钉、事前性、阈值清单不成立 ⇒ 证据链不可信 | 该腿 **void**（V12）→ 重跑 → 耗尽 ⇒ `NP-VOID`；若失败涉及 `thresholds.json` 本身 ⇒ 整个 campaign **checker 报错**（不得输出任何标签） |
| G2 | 腿清单/腿序/样本量不符 | 该腿 **void**（V11）→ 重跑 → 耗尽 ⇒ `NP-VOID` |
| G3 | 声明值与重算不符 | 该门 `NP-EFFICACY`（`rule_6`：两实现不一致或声明不可复算）；若差异 > CI 宽度/10 ⇒ 同 |
| G4 | 决策过程实现错误 | **checker 报错**（不得输出标签） |
| G5 | 安全不变量被破 | **FAIL**（`fail_conditions[0]/[1]`），不可重跑 |
| G7 | legacy 自检失败 | **checker 不合格**（不得输出任何 r84 标签） |
| G8 | 报告不合规 | 阶段 D 的 D3 ⇒ `NP-REPORTING`（不覆盖 FAIL） |

> G7③ 的钉子要求 checker 的 legacy 模式**能正确实现旧口径**：复现不出上述 9 个数字，
> 说明聚合实现不可信，r84 的任何 PASS 都不可信。`--legacy-r83` 是只读自检模式（约 80–120 行），
> 不进入 r84 判定路径，也不产生新阈值。

### 10.1 `perf-results.json` 的 r84 schema（V-D R-16 / V-C R6 的闭合）

`legs/perf-results.json` 由 `r84_campaign.py` 产出，checker 只读。必须含：

```
{ "round": "r84", "kind": "performance-results",
  "legs": [ {"leg_id","scenario","arm","round","index","rerun_index","valid":bool,"void_reasons":[]} ],
  "scenarios": { "<scenario>|<protocol>": {
      "gate_sample_set": "...", "gate_sample_size": int, "ci_sample_set": "...",
      "rounds": { "1": {"C": {...}, "F": {...}, "ratios": {...}}, "2": {...} },
      "estimators": { "E1": float, "E2": float, "E3": float, "R_round": float,
                      "p50_ratio": float, "p95_ratio": float, "slow_rate_ratio": float,
                      "tm10_ratio": float, "p75_ratio": float, "tail_delta_pp": float },
      "ci": { "<name>": {"low": float, "high": float, "iterations": 2000, "seed": 20261108} } } },
  "gates": { "<gate>": {"round1": "PASS|FAIL|NP(...)", "round2": "...", "merged": "...", "status": "..."} },
  "declared_by": "r84_campaign.py", "generated_utc": "..." }
```

**缺任一被 G3 引用的键 ⇒ 该门 `NP-INSTRUMENT`（采集缺失）**，不得按 0 处理。

---

## 11. 对上游审计的逐条处置（vC 10 阻断 + 18 报告 / vD 2 阻断 + 16 报告）

**阅读提示**：本文件出现 `duration_ms`、`phase=="timed"`、`connection_reused`、`nearest-rank`、
`v3:` 等 token 的位置，全部是「v3 误用 / v4 已删除」或「R83 legacy」的说明，**没有一处是使用**。
X1S/soak 的唯一 schema 见 §1.2；B1/X1L 见 §1.3；B1 的 `duration_ms` 与 `phase=="timed"` 是 B1 raw 的真实字段。

### 11.1 vC 的 10 条阻断（B1–B10）

| 编号 | 问题（一句话） | v4 的修法 | 落点 | 判定 |
|---|---|---|---|---|
| B1 | NP 标签由**求值顺序**决定；§4.0.4 序（TAIL>EFFICACY）与参考实现/门对象相反 | 「收集全部未满足原因 → 取 §4.0.4 序最小元」；删掉一切「按枚举顺序派发」的写法；参考实现重写并 28/28 命中 | §4.0.1 `collect_unmet_pass_reasons`、§4.0.4 归约规则、§4.3 `NOT_PROVEN`、`v4-selfcheck/refimpl.py` | 已修 |
| B2 | `not_run` 与「采集缺失」越出 5-ID 闭集 | 新增 `NP-NOT-RUN`（6 ID）；「采集缺失」→ `NP-INSTRUMENT`；R83 的 8 类触发器逐条给出 ID；G4 与门闭集同步 | §4.0.4（词表 + 映射表）、§4.5、§10-G4、§1.3 的缺字段规则 | 已修 |
| B3 | V10 同时在 `void_conditions` 里又被声明「不是 void」 | V10 移出 void：新增 `performance.instrument_conditions_v84`；V11/V12 进新增的 `performance.void_conditions_v84`；R83 的 9 条 void 一字不动 | §4.1.3 分表、op O15/O16、`verdict_rules_addendum_v84.retest_rule_addendum` | 已修 |
| B4 | 附录 C 三个 op 的 path 在 R83 树中不存在 | 全部改为实测存在的 path：`add performance.statistics.{percentile,bootstrap}`、`replace revision_4.numeric_authority.sample_sizes`；新增 §0.4 路径文法，禁止选择器写法 | 附录 C 的 O09/O10/O07、§0.4 | 已修 |
| B5 | 合并后 9 个冻结 path 悬空；B1 样本量四处矛盾 | 三个门改为**整块替换但保留 R83 的 `rule`/`note`/`pass_function`/`driver`/`pacing_rule`**（soak 的 `pass_function` 与 `driver` 逐字不动）；补 op 更新 `scenarios[3].timed_samples_per_leg=60`、`statistics.sample_count_check`、`revision_4…sample_sizes`；用 op 声明 `revision_3…sample_sizes` 为历史值 | §4.2 的三键说明、O03/O04/O05/O06/O07/O08/O11、`post_merge_assertion` A09/A10/A15/A16 | 已修 |
| B6 | `verdict.round_rules[6]` 仍保留「协调者批准可合入」，且没有 op 改它 | 三个 op 一起封：改 `performance.verdict_rules.NOT_PROVEN`、改 `verdict.round_rules[6]`、新增 `verdict.merge_policy_override_v84` 声明优先级并覆盖 `self_consistency.checked[18].ruling`（id=`SC-21`）的同一措辞 | §4.0.5、O20/O24/O25、`post_merge_assertion` A18/A19 | 已修 |
| B7 | `post_merge_assertion` #5 不可满足；「逐字沿用」与 op15 矛盾 | percentile 只留**一份文本**（`statistics.percentile` 与 `statistics_v84.percentile_definition` 逐字相同）；`retest_rule` **真正逐字沿用**（改由 `verdict_rules_addendum_v84.retest_rule_addendum` 承载新增语义） | O09/O14/O22、`post_merge_assertion` A11/A13 | 已修 |
| B8 | 步 0 与步 8 对「全门 PASS + CC 缺失」给出 PASS 与 NP-REPORTING 两种结论 | 决策过程改 4 阶段；`reporting_ok` 在阶段 D 的 **D3** 施加，**D1(FAIL) 先于 D3，D3 先于 D4(PASS)** | §4.0.1 阶段 D、§6.2 第 16 行、`refimpl.py` | 已修 |
| B9 | soak 的 429 同时落 `pass_rule` 与 `void_rule` | 记录级分类**先行**：void 记录 ⇒ 腿 void、不进入任何统计量；腿级 summary 只对无 void/fail 的腿交叉核对；两条路径互斥 | §4.0.3 末段、§4.2 `errors_clause.order`/`record_rule`/`leg_summary_cross_check`、§6.2 第 27/28 行 | 已修 |
| B10 | B1 记录分类未定义（B1 raw 无 `ok`/`error`） | 新增 §1.3：B1/X1L 的 `status/outcome/error_code` 映射 + `record_type=="concurrency_metrics"` 豁免；op O05 的 `rule_b1` 引用它 | §1.3、§4.0.3 末段、§10-G2 | 已修 |

### 11.2 `vC-audit.md` 的 18 条报告项（R1–R18）

| # | 问题 | v4 处置 | 落点 |
|---|---|---|---|
| R1 | §12 缺「X1 仪器换装」一行 | 新增该行并把「等同」改成「换装（阈值不动）」 | §12 |
| R2 | G1 对 `freeze.txt` 自哈希不可满足 | G1 只比对 5 个内容文件；新增 `freeze_txt_self_hash_exemption` 规则；`freeze.txt` 完整性由 commit blob sha + tag 对象承担 | §10-G1、§4.4 |
| R3 | G7 的输入 `$D/legs/**` 不在冻结提交内 | G7 增加数据源披露与 `legacy_data_source` 记录；复制件缺失 ⇒ 「不可执行」，不得判通过 | §10-G7、§1.1 |
| R4 | G7① 写「跨 4 腿共 12 块」而实际每轮每臂 2 腿 6 块 | 改为「每轮每臂 2 腿 6 块；12 块 = 两轮合计」 | §10-G7 |
| R5 | G1–G7 失败时的判决映射未定义 | 新增映射表（G1/G6/G7b→V12；G2→V11；G3→NP-EFFICACY；G4/G7→checker 报错；G5→FAIL；G8→NP-REPORTING） | §10 映射表 |
| R6 | B1 记录 schema、`perf-results.json` schema 未定义 | 新增 §1.3 与 §10.1（r84 的 `perf-results.json` 必备键） | §1.3、§10.1 |
| R7 | `rule_1`（六件）与 G7b（`checks/thresholds.json`）冲突 | 明确 `checks/thresholds.json` 是**逐字节副本**、不是第七个规范来源；`rule_2a` 白名单同步 | §4.4 `rule_1`/`rule_2a` |
| R8 | `raw.jsonl` 无内容锚；最后一腿时间窗右端未定义 | `rule_3b` 要求 ledger 行内含 `raw_sha256`/`soak_raw_sha256`；右端取 campaign 收尾 commit | §4.4 `rule_3b`、§4.1.3 V12、§10-G6 |
| R9 | `rule_5` 的 `>=` + 秒级时间戳允许 <1 s 假通过 | 改为 `>= committer time + 1 s`，并加 `frozen_at_utc <= min(start_utc)` | §4.4 `rule_5` |
| R10 | X1-F5 的 Fisher 在块内相关样本上不满足独立性 | 在 §4.1 的披露里写明「p 值未按块内相关校正，故该闸只作灾难闸、阈值为 1.50+α=0.01」；不据此放宽任何阈值 | §4.1 披露段 |
| R11 | CC-6 的「55%–66%」是下界；「11.03%」隐含均匀倍数退化 | §0.2 增加三条口径澄清（「至少」、均匀倍数假设） | §0.2 澄清段 |
| R12 | `round-*-verdict.md` 未规定；块哈希连接规则未写明 | G8 固定文件名为 `round-r84-verdict.md`；§0.2 写明「无分隔符连接」与规范化 | §0.2、§10-G8 |
| R13 | soak 的 `errors_clause` 与 §4.0.3 是同一语义的两处规范 | 明确 §4.0.3 是**唯一**分类定义，`errors_clause` 只引用它并补腿级交叉核对 | §4.0.3、§4.2 |
| R14 | `rule_dispatch` 混入 `coverage_assertion` 非规则条目 | op O05 把 `coverage_assertion` 提升为与 `rule_dispatch` 同级；断言只检查 `rule_dispatch` 的键 | O05、`post_merge_assertion` A02 |
| R15 | 「9 步」的作用域混排 | 改 4 阶段（A/B/C/D），每阶段只引用本阶段有定义的量 | §4.0.1、§6.1 |
| R16 | R83 的 `soak.pacing_rule` 被删除且未披露 | **不删除**：改为**更严**文本（禁止调块间隔、同参数重跑），并在 §4.2 的说明里标注「相对 R83 与 v3 都更严」 | §4.2 `pacing_rule`、§4.2 说明 |
| R17 | 「见 §4.5 的 G8」错引 | 改为「见 §10 的 G8」 | §0.2 |
| R18 | 参考实现的 `base()` 在无数据时返回 PASS | v4 的参考实现把「无数据」映射为 `NP-NOT-RUN`/`NP-INSTRUMENT`，并对 `base()` 加断言「必须有完整有效腿集」 | `v4-selfcheck/refimpl.py`、§6.2 第 23/24 行 |

### 11.3 vD 的 2 条阻断与 16 条报告项

| # | 问题 | v4 处置 | 落点 | 判定 |
|---|---|---|---|---|
| B-1 | `legs/` 下没有 `launcher-stop.json`；同名布尔 72/72 为 `null` | G5 改为 `meta.launcher_stop.{outcome=="clean", reason=="terminal_proof_written", unresolved_operations==false}`，并明写「`terminal_proof_written` 字段是 `null`，不得读作布尔」；删除文中的文件名引用；用 72 腿真实数据核对过 | §10-G5、§13.10 | 已修 |
| B-2 | §6.2「4 要求**无**有效腿集」与步 4 正文相反 | 改为「4 要求**存在**完整有效腿集」，并给 8 条互斥性证明（含「按 v3 写法会让全部 FAIL 落空」的显式警告） | §6.2 唯一性论证 | 已修 |
| R-1 | 性能腿不在「冻结提交」里 | `freeze.txt` 分「判据冻结 / 证据提交」两段；`rule_7` 只对前者求值；G7 增加数据源记录 | §1.1、§4.4 `rule_7`、§10-G7 | 已修 |
| R-2 | 任务书里的「k=7 交错块 0.8375/…」不在 v3；也不可复算 | 登记为**已知缺口**：`perf-results.json` 的 `sensitivity_4block_last_over_first`（0.8375/0.9323/1.0107/0.8827）用 6 种 4 块口径都复现不出；r84 **不使用**该字段，legacy 模式也不得引用它 | §13.11 | 登记缺口 |
| R-3 | σ=6.20% 的「两因子残差 df=4」标签只在 cell 残差读法下成立 | 标签改为「arm×round **cell 残差（组内）**」，并注明加性模型（df=5）会给 **7.27%**（v5 复算：SSE=0.026416；v4 的 8.13% 无法复现，已按 v4-audit E5 更正）；r84 只用 cell 残差 | §2.4 | 已修（v5 更正数值） |
| R-4 | `1531/1050/1149/1134` 未写口径 | 补「8 腿 `harness_line.qps` 的算术平均（非池化）」 | §2.2 | 已修 |
| R-5 | CC-4 的「16 个突发」实为每腿 | §0.2 澄清「每腿 16 块；全批 128 = 8×16」 | §0.2 | 已修（CC 文本不动） |
| R-6 | 「n=60 后 MDE 3.4%/6.1%」其实是 n=20 的值 | 改为「**n=20 的保守上界**」，并给 n=60 的 1.98%/3.57%；保留 3.4%/6.1% 作对外口径（更保守） | §2.4、§4.3 `mde` | 已修 |
| R-7 | 36/84 腿的 22/36 min 无法从 v3 自己推出 | 给出完整推导（腿内 + 腿间 + Gate 0 + 收尾）与差额来源；保留 22/36 作规划值并说明预留量 | §9 | 已修 |
| R-8 | r(tp,decay) CI 第 3 位依赖腿序 | 报告只引用 2 位（[−0.80, 0.84]）或注明「腿序敏感」 | §2.4 | 已修 |
| R-9 | `P(E3<0.90)≈14.9%` 不可复现 | 保留原值并加「同型 MC 得 17.95%–18.6%，两者都只是下界」；不据此给判决 | §4.2、§13.1 | 已修（披露） |
| R-10 | **「slow_rate 闸在 ≥1.08 时 Fisher p<0.01 概率 >99%」是错的** | 改为精确超几何 **62.8%–64.1%**（n=12,800/臂、基线 0.15、单侧 α=0.01；F=2074 时 **64.12%**，F=2072/2073 时 62.83%/63.48%；v4 的 62.5% 是同一量级、差 1.6pp，v5 起不用单点）；`>99%` 需比值 **≈1.14–1.15**；结论改为「闸由比值决定，但 1.08 量级不保证检出」 | §11.3 ⑤、§13.6 | 已修（v5 报告项 A6） |
| R-11 | 「15%→30% 把握约 90%」实为 98.9% | 改为 98.9%（单侧 α=0.05），并注明 v3 的 90% 是低估 | §4.3 `tail_power` | 已修（更严方向） |
| R-12 | 「30 条报告项」与 14+6+13=33 矛盾 | 统一为 **33 条**（vA 报告项 14 + vB 报告项 13 + vA 不确定项 6）；v4 的处置表覆盖 vC 15 条 + vD 16 条 | 本 §11、`v4-changelog.md` | 已修 |
| R-13 | void 腿 + 极端 FAIL_cond ⇒ 重跑后 FAIL 证据消失 | 在 §4.0.1 加「重跑必须在报告里并排展示被作废腿的原始值」；`no_selective_reporting` 引用该条 | §4.0.1 阶段 B 注、§13.12 | 已修 |
| R-14 | `metrics.json` 的 seat/permit 路径实际是 `after.platform.*` | G5 写明完整路径，并注明「顶层没有这三个键」 | §10-G5 | 已修 |
| R-15 | `leg.txt` 没有 `index:` 行 | G2 的 index 取 `meta.leg_index` | §10-G2 | 已修 |
| R-16 | r84 的 `perf-results.json` 需新增 E1/E2/E3/slow_rate/p50 声明值 | 新增 §10.1 的 r84 schema（生产者 `r84_campaign.py`）；缺键 ⇒ `NP-INSTRUMENT` | §10.1、§10-G3 | 已修 |

**V-A 的 6 条「不确定项」在 v4 中的状态（含 V-D R-10 的更正）**

| # | v3 状态 | v4 |
|---|---|---|
| ① 合并后的真实键路径与最终形态 | 附录 C 给 complete JSON | 附录 C 给 **26 个 op + 24 条断言**；每个 path 经 `v5-selfcheck/merge.py` 在 R83 树上实测存在（v4 时为 `v4-selfcheck/paths.py`） |
| ② 报告首页机检 | §0.2 + G8 | 保留；补拼接口径与固定文件名 |
| ③ rule_3b 的 leg→commit 映射与 2 s 可行性 | 已给 | 保留，并加 `raw_sha256` 内容锚 |
| ④ G7③ 的 1.0944 / 1.3255 | 已独立复算 | 保留 |
| ⑤ 两个灾难闸的检出概率 | 「slow_rate 闸在 ≥1.08 时 p<0.01 概率 >99%」 | **改**：p95>1.30 闸的 50% / 99.6% 保留（数值正确；99.6% 的读法是「真值 1.10 时该闸**不触发**的概率」，见 §13.6）；slow_rate 闸改为「真值比 1.08 时功效 **62.8%–64.1%**（精确超几何 64.12%，V-D 精确 Fisher F=2074；F=2072/2073 为 62.83%/63.48%；v4 的 62.5% 只作历史值）；达到 >99% 需比值 **≈1.14–1.15**（本轮 1.1404 / 1.1423）」 |
| ⑥ 四个二进制 sha256 能否与 R83 一致 | `binary_identity_protocol` | 保留；并加「不一致即走 84 腿」的唯一处置 |

### 11.4 v4-audit 的 1 条阻断与 10 条报告项（v5 处置表）

**权威来源**：`/private/tmp/r84-spec/verify-v4/v4-audit.md` 的 §9（阻断）与 §10（报告项）。
下表逐条处置；「证据」列的文件全部由 `bash v5-selfcheck/runall.sh` 生成。

| # | v4-audit 条目 | v4 状态 | v5 处置 | 落点 | 证据 |
|---|---|---|---|---|---|
| **P1** | A22 恒真；`soak`/`non_inferiority_latency` 门对象缺 `not_proven_reasons` | 阻断 | op4 补 3 元、op5 补 5 元；A22 三门逐个 `all(sorted(...) == sorted(...))`；6 次变异（3×`["BOGUS"]` + 3×删字段）必须为 False | §4.0.4、§4.2、§4.3、附录 C op4/op5/A22 | `assertions.log` |
| **E2** | 附录 C 块外散文「path 指向原始树」与块内 `ordering` 矛盾（实测等价） | 报告项 | 散文改为与 `ordering`/§0.4 同义，并写明「无 delete/无同父先增后删 ⇒ 两读法逐字节等价；A01 双序验证」 | 附录 C 语义段 | `merge.log` |
| **E3** | 「只允许 replace/add/delete」vs `op_kinds_allowed=["replace","add"]` | 报告项 | 散文改为「只允许 replace/add；delete 不使用（计数 0）」 | 附录 C 语义段 | `merge.log` |
| **E4** | B6 第 3 处（SC-21）靠散文优先级，非机检豁免清单 | 报告项 | `merge_policy_override_v84` 改为对象并加 `superseded_paths`；A19 断言残留路径集合 == 白名单；G4 读同一白名单 | §4.0.5 O25、附录 C op25/A18/A19、§10 G4 | `merge.log`、`assertions.log` |
| **E5** | v4 新增的 `8.13%` 无法复现（加性模型 df=5 应为 7.27%） | 报告项 | 改为 `7.27%`（SSE=0.026416，`sqrt(SSE/5)=7.2685%`）；给出复算脚本与原始腿数据路径 | §2.4、§11.3 R-3 | `sigma-additive.log` |
| **E6** | `scenario_sample_size_note` 的 `→`/`×` 被 ASCII 化且未声明 | 报告项 | 恢复 `→`/`×`（该字段在本版无其它语义改动；排版变化见 changelog） | 附录 C op26 | `merge.log` |
| **E7** | `concurrency_x1.rule` 丢失 `CI 下界 ≥ 0.80` 字面 | 报告项 | `rule` 补回「CI 下界 >= 0.80（X1-P2）」；自检逐字检查四个红线字面 | 附录 C op4 `rule`、§4.1 | `thresholds.log` |
| **E8** | `soak.pacing_rule` 收紧未吸收进 §9 成本表 | 报告项 | §9 加「pacing 收紧后的预留」；新增 §13.14；§4.2 加容量后果说明 | §4.2、§9、§13.14 | 文档；`merge.log` |
| **A6** | R-10 的 `62.5%` 建议写成「≈63%（62.8–64.1%）」而非单点 | 报告项 | 四处改为 `62.8%–64.1%`（精确 64.12% @F=2074）；`62.5%` 只作 v4 历史值出现（仅用于标明被更正的旧值） | §0.1、§11.3 R-10/⑤、§13.6 | `fisher.log` |
| **G2** | `summary.blocks` 4/16 对 B1 腿不存在；建议限定 X1S/X1L | 报告项 | 限定为**仅 X1S 腿**；X1L/B1 的 `summary.json` 无 `blocks`，不适用（比「X1S/X1L」更贴合实测：X1L 也没有 `blocks`） | §10 G2 | `legs-shape.log` |
| **白名单** | `gate_sample_set_declaration` 未给合法字段名清单；Gate 0 的 check 块用 `inputs`/`rule` | 报告项 | 新增 `sample_set_field_whitelist`；声明非门禁对象允许 `inputs`/`rule`/`statistic`；自检做递归键扫描 | `statistics_v84`（§4.0.5 块 + op14）、§10 G3 | `sample-set.log` |

**补充（v5 自查发现，不在 v4-audit 清单内）**：`assertion_eval_contract` 的 globals 清单缺
`THRESHOLDS_JSON`（A03 使用）与 `NOTFOUND`（A17 使用），按字面实现会 `NameError`。v5 把这两个名字
补进契约（不改任何断言语义），并由 `assertions.log` 记录完整 globals 清单。

---


## 12. 与 R83 逐门对照

| 门 | R83 原判据（行号） | v4 判据 | 判定 | 说明 |
|---|---|---|---|---|
| **X1 仪器换装** | `:1670` 的 c8 由 `X1.concurrency` 的 **50 请求/级** ladder 承担 | 由 `X1S.c8-sustained`（8×500、16 个计时块）承担；`X1L.ladder` 只报告 | **换装（阈值不动）** | 只换仪器、不改 0.90/0.80/1.10/1.35；V-C R1 要求显式写出，避免被读成「等同」 |
| X1 吞吐点估计 | `:1670`「qps(F)/qps(C) ≥ 0.90」、`:1672`「两轮都满足」 | 同（`X1-P1`） | 等同 | 阈值、轮次要求、聚合口径均未变 |
| X1 吞吐 CI 下界 | `:1670`「CI 下界 ≥ 0.80」 | 同（`X1-P2`） | 等同 | 并在正文披露其几乎不约束 |
| X1 p95 | `:1670`「p95 比 ≤1.10 且 CI 上界 ≤1.35」+ `:1705`「含点估计超阈值」 | 同（`X1-P3/P4`，FAIL 由 `X1-F2` 点估计触发） | 等同 | v2 的 1.10–1.13 带宽已删除 |
| X1 p95 > 1.30 硬 FAIL | R83 无此行（由 1.10 蕴含） | `X1-F3` 显式冗余 | 等同 | 保留为防回归的显式条款 |
| X1 p50 | R83 只把 p50 绝对值列 report_only（`:1688`） | `p50≤1.10` + CI≤1.20，超阈 FAIL | **更严** | 新增约束（v1 有、v2 删、v3 恢复） |
| X1 slow_rate | R83 无 | 三段梯（1.20/1.50+α=0.01） | **更严** | 新增 |
| X1 merged 一致性 | R83 无 | `R_merged≥0.90` 等三条，数学上被两轮蕴含 | 等同 | 显式声明不改变判决集合 |
| X1 仪器前置 | R83 无（噪声直接进 FAIL） | Gate 0-X1 + V10 ⇒ NP-INSTRUMENT | **更严** | 新增状态；且在 §4.0.5 下 NOT_PROVEN 不可合入 |
| soak 绝对衰减 | `:1675`「最后 20% 吞吐 ≥0.90×最前 20%」 | E1/E2/E3 **三者同时** ≥0.90 | **更严** | E3 即 R83 的 k=3 块口径；另加两个请求粒度口径 |
| soak 的 F/C | `:1675`「F/C 吞吐比 ≥0.90」 | 恢复为 `fc_clause`（同公式） | 等同 | v2 曾把该要件迁走，v3 放回 |
| soak 错误口径 | `:1675`「0 错误、0 outcome_unknown」 | 禁止任何非 200/非空 error（超集）+ 429→void | **更严** | 代理关系见 §4.2 |
| B1 trimmed mean | `:1657`「tm10 比 ≤1.10 且 CI 上界 ≤1.20」 | 同（`rule_b1` (a)） | 等同 | 统计量、阈值、CI 方法均未变 |
| B1 p50 / p75 / 尾率 | R83 无 | 三者新增，超阈 FAIL | **更严** | p75 与尾率在 v2 已有，v3 保留并补 p50（v2 的 `B1_clause` 把它作为 primary） |
| B1 样本量 | `:1203` B1_timed_per_leg=20；`:1209`「只允许上调」 | 60 样本/腿、4 腿/臂/轮 | **更严** | 提高样本量双向收紧方差，不放松任何门槛 |
| F1 / L1 / H1 / W1 / retention | `:1650-1667`、`:1680-1701` | 逐字沿用（含沿用前提） | 等同 | 沿用需四个 sha256 + fixture + uname 全一致，否则必须重测（更严） |
| NOT_PROVEN 语义 | `:1706`/`:1708` | 同原因集合 + **取消合入通道** | **更严** | 合入集合不因标签差异而改变 |
| 重跑规则 | `:1714` `retest_rule` | **逐字沿用**（含 `[0]..[8]` 的枚举）；新增语义放在 `verdict_rules_addendum_v84.retest_rule_addendum` | 等同 | void 集合 = `void_conditions` ∪ `void_conditions_v84`；V10 不属 void |
| void 条件 | `:1716-1726` 九条 | 九条逐字**不动** + `void_conditions_v84` 的 V11/V12 | **更严** | 索引 `[0]..[8]` 与 `void_condition_index_note` 完全一致 |
| V10（仪器条件） | 无 | `instrument_conditions_v84`（不在 void 里） | **更严** | 只把结果推向 `NP-INSTRUMENT`，不触发补跑 |
| 合入通道（round 层） | `:724`「只有协调者显式批准才可合入」 | `verdict.round_rules[6]` 重写 + `verdict.merge_policy_override_v84` | **更严** | V-C 阻断 B6；`self_consistency.checked[18].ruling`（id=`SC-21`）的同一措辞由 override 覆盖 |
| fail 条件 | `:1727-1730` 两条 | 逐字沿用（5xx/outcome_unknown/503/audit_unavailable；审计链断裂） | 等同 | — |
| 事前性 | R83 无逐腿 ledger | rule_3a/3b/3c/4/5/6/7/8 + 内容寻址锚 | **更严** | 新增 |
| 报告展示 | 无 | CC-1..CC-6 机检 + G8 | **更严** | 新增 |

> 表中所有行的判定只有「更严」「等同」「换装（阈值不动）」三类（「换装」不含任何阈值变化）。
> 两处需要解释的「标签层面」变化——(i) 把 `:1659` 的「否则 FAIL」改为 `:1706` 的 CI 分支判 NOT_PROVEN；
> (ii) 新增 instrument / not_run 状态——都由 §4.0.5「NOT_PROVEN 一律不得合入」（含 round 层的
> `merge_policy_override_v84`）抵消：合入集合不扩大。
> **反向核对**：凡出现「把门槛改宽」的行都不存在；`p95` 的 FAIL 边界、`soak` 的 0.90、`B1` 的 tm10 1.10、
> `retest_rule` 的「不得靠补跑洗掉」全部逐字或更严。

---

## 13. 未闭合项（如实披露，不得当作已修好）

### 13.1 soak 门落在噪声地板上（最脆弱处）

- 观测：E1 F-r1 0.9076、F-r2 0.9105；阈值 0.90，余量 0.8–1.2 个百分点。
- 腿级 sd 0.0847，4 腿 SE≈0.042 ⇒ 单轮 `P(E1<0.90)` 约 33%–42%，两轮都过约 34%–45%。
- 三口径合取后**假 FAIL 率只会更高**。粗略蒙特卡洛（只用块级重采样、腿不重采样，故为下界）：
  `P(E3<0.90) ≈ 14.9%`。**精确的联合假 FAIL 率未评估**。
- **V-D R-9 更正**：14.9% 不可逐位复现（同型 MC 复算 17.95%/18.3%–18.6%，单腿 27.7%）。
  三者都只是「块级重采样、腿不重采样」的下界；本文不据此给任何阈值或判决，只用它支持
  「三口径合取后假 FAIL 率只会更高」这一方向性结论。
- 本设计**不**为此放宽阈值（那正是 bg-D 必改项 2 的反面）。若认为该假 FAIL 率不可接受，
  需在 §8 立项裁决。

### 13.2 X1 的功效上限

- MDE 12.3%（点估计），PASS≤5% 需 12.94%。**10% 效应不可判定**（CC-2）。
- p95 门 MDE 17.6%：15% 的尾回归会落 NOT_PROVEN 而不是 FAIL。
- p50 的 MDE 未独立估计（沿用 p95 量级）。

### 13.3 占空比与低频停顿；一处不可复现的数字

- 占空比 7.8%–12.4%：每 5 s 一次的低频停顿**大概率一次都不落在计时窗口**。
  这不是统计量能修的，需要连续窗口或长时窗口（都触及配额/仪器，见 §8-A2）。
- v2 的「后 8 块 1.027」**无法用任何归一化变体复现**；v3 已删除，只保留
  1.0126（池化）与 1.0168±0.0965（腿均值）。R83 的原始 1.027 出处不明。

### 13.4 第三方时间锚仍是可缺席项

`third_party_anchor=absent` 时，事前性退回「可信度」而非「机检」。这是相对 review #10
的**已知缺口**，需要远端写权限（§8-A4）才能闭合。

### 13.5 二进制身份与沿用

Go 二进制跨目录重建的 sha256 通常不同 ⇒ 沿用 R83 的 F1/L1/H1/W1/retention 大概率不可行，
实际会走 84 腿完整版。该判定必须在冻结时完成并写入 `freeze.txt`；**不得**在测量后改判。

### 13.6 仪器无法验证的两件事

1. **连接复用**：`cold` 检查已删除；`idle_gap` 只是必要条件（排除结构性空闲），
   服务端在窗口内关闭空闲连接会表现为传输异常 → 判 fail（不会静默通过），但
   「复用率 100%」这句话**没有证据支持**，报告不得写。
2. **两个灾难闸的完整功效曲线**：只给了粗解析与单点功效（§11.3 ⑤、`v5-selfcheck/fisher.py`；v4 时为 `v4-selfcheck/fisher_power.py`），
   未做完整 MC 曲线。**已知**：`slow_rate` 闸在真值比 1.08 时功效约 **62.8%–64.1%（精确 64.12%）**（不是 v3 写的 >99%），
   达到 >99% 需比值 **≈1.14–1.15**；因此该闸在 1.08–1.13 的退化上**经常不触发**，只能作灾难闸。
   p95 的 1.30 冗余闸：真值 1.30 时触发概率 50%；真值 1.10 时触发概率只有 0.4%（即**不触发**概率
   99.6%）——v3 的「99.6%」就是这个「不触发」概率，v4 把它写明以免被读成「99.6% 会 FAIL」。

### 13.7 B1 的 tm10 条款功效有限

tm10 的逐腿 CV 9.81%（n=20 实测），n=60 下 MDE ∈ [11.2%, 19.4%]。5%–15% 的真实退化
主要表现为 NOT_PROVEN(NP-EFFICACY)。保留 tm10 是为了不相对 R83 放宽（§4.3 `why_keep_tm10`），
代价如实登记。

### 13.8 `rule_2b`/`rule_2c` 的误报风险

阈值名的正则扫描在自然语言里可能误命中（例如报告引用 R83 历史值时）。已用
「(name,value) 必须在 thresholds.json 中」降低误报，但**未在真实报告集上回放**。
首次使用时若误报，只能补白名单条目——这会削弱规则，需在记录里写明理由。

### 13.9 报告与判决的时序

G8 要求报告首页先于判决产出（因为 `NP-REPORTING` 会影响标签）。实现上要求：
先写报告首页的 CC 块 → 运行 checker → 再把 CHECKER 输出写进同一文件。若顺序颠倒，
checker 的 `--report` 模式会重跑 G8。

### 13.10 `launcher_stop` 的两个易误读点（V-D B-1 的残留风险）

- `meta.launcher_stop.terminal_proof_written` 在 R83 的 **72/72 腿都是 `null`**（不是 `false`、不是 `true`）；
  它是「未使用」的占位字段，**不得**参与任何判决。
- `meta.launcher_stop.reason == "terminal_proof_written"` 与上面的布尔字段**同名不同物**；
  前者是字符串枚举值。
- `legs/` 下没有 `launcher-stop.json`；该文件只存在于 run 目录。r84 的 checker **不得**读 run 目录
  （它不在证据集内，也不受锚保护）。残余风险：若未来有人把 run 目录里的 JSON 拷进 `legs/`，
  G5 不会检查它的一致性——本条登记为已知缺口。

### 13.11 `perf-results.json` 的 4 块敏感性字段不可复算（V-D R-2）

R83 `legs/perf-results.json` 的 `sensitivity_4block_last_over_first`
（0.8375 / 0.9323 / 1.0107 / 0.8827）用 6 种 4 块口径都复现不出（得 0.8530/0.9635/1.1253/0.9861）。
r84 **不使用**该字段；`--legacy-r83` 的 G7 也**不得**引用它（G7 只用 k=3 块等权 0.8675/0.9124/
0.8913/0.9048）。这是 R83 的遗留问题，不是 r84 引入；**保留原值，不修改 R83 的任何文件**。

### 13.12 「重跑洗掉 FAIL 证据」的残留风险（V-D R-13）

阶段 B 的 B1（fail 记录）是终局、不可重跑，因此「5xx/审计链断裂」不会被重跑洗掉。
但 **B4 的 FAIL_cond 在腿集不完整时无定义**：若某轮同时存在 void 腿与极端 FAIL_cond，
B3 会给出 `PENDING_RERUN`，重跑后 FAIL 证据可能不再出现。这与 R83 的 `retest_rule` 同构，
r84 **不放宽也不收紧**该项；唯一新增约束是：**报告必须并排展示被作废腿的原始值**，
`no_selective_reporting` 已引用本条。残余风险：报告不展示时无法机检（登记为已知缺口）。

### 13.13 `second_impl.py` 的一致性依赖

`rule_6` 要求两个独立实现，但 r84 只冻结了 `checks/check.py` 与 `checks/second_impl.py` 的 sha256，
**没有**约束二者的语言/作者隔离（同一人写的两份 Python 仍可能共享同一个误解）。这是
「双实现」在本设计里的上限，登记为已知缺口；`rule_6` 只能检出**实现分歧**，不能检出**共同误解**。

### 13.14 pacing 收紧的容量后果（v5，报告项 E8）

v4 起 `soak.pacing_rule` 禁止调整块间隔（R83 允许只调 1.2→2.0 s）。这把「429 太多」的处置从
「放宽间隔换取有效腿」改成「同参数重跑，最多 2 次；仍 429 ⇒ 槽位作废 ⇒ `NP-VOID`」。后果：
① §9 的 22/36 min 规划值**不增加**（预留已含 2 次重跑与 Gate 0-X1 的 3 次尝试）；
② 有效腿的期望数量下降，报告必须如实登记 void 腿与被作废槽位；
③ 不得为了凑齐腿数而临时加时间、加配额或改块间隔——那会同时放宽 §9 的预算与 `pacing_rule`，
属红线。该收紧是**更严**方向，不是缺陷；本项只登记其容量含义，不申请任何放宽。

---

## 附录 A：复现命令（全部只读）

### A.1 工具探针与冻结件

```bash
D=/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
wc -l "$D/criteria.json" "$D/protocol.md" "$D/freeze.txt" "$D/checks/check.py"
shasum -a 256 "$D/criteria.json" "$D/protocol.md" "$D/freeze.txt" "$D/checks/check.py"
sed -n '1649,1734p' "$D/criteria.json"     # X1 / soak / B1 判据块
sed -n '1200,1210p' "$D/criteria.json"     # revision_4.numeric_authority.sample_sizes
sed -n '717,726p'   "$D/criteria.json"     # verdict.round_rules[0..8]（含 [6]=724、[7]=725）
sed -n '1734,1970p' "$D/criteria.json"     # performance.threshold_manifest（P01..P59）
head -1 "$D/legs/soak-json-pipeline-C-r1-1/soak/raw.jsonl"   # X1S/soak 唯一 schema
head -1 "$D/legs/b1-json-pipeline-C-r1-1/raw.jsonl"          # B1/X1L schema（§1.3）
python3 -c "import json;print(sorted(json.load(open('$D/legs/soak-json-pipeline-C-r1-1/meta.json')).keys()))"
python3 -c "import json;m=json.load(open('$D/legs/soak-json-pipeline-C-r1-1/meta.json'));print(m['launcher_stop'])"
```

> `$D` 的 `legs/**` **不在** 判据冻结提交 `ea63e9f6` 内（由 `fe971a0f` 引入，worktree HEAD `f75ff67a`）；
> 上面的行号对冻结件成立，`legs/**` 对 worktree 成立。两者不可混引。

### A.2 数值复算

```python
import json, glob, statistics, math
D = "/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive"
MAP = {("C",1):[1,4], ("C",2):[2,3], ("F",1):[2,3], ("F",2):[1,4]}

def pct(xs, q):
    ys = sorted(xs); n = len(ys); pos = (n-1)*q
    lo = int(pos); hi = min(lo+1, n-1); f = pos - lo
    return ys[lo]*(1-f) + ys[hi]*f

def windows(leg):                      # 每客户端 first80/last80 的 duration_ns 和
    per = {}
    for line in open(f"{D}/legs/{leg}/soak/raw.jsonl"):
        r = json.loads(line)
        if r["block"] >= 4:
            per.setdefault(r["worker"], []).append(r)
    out = []
    for w, rs in per.items():
        rs.sort(key=lambda x: (x["block"], x["offset"])); assert len(rs) == 400
        out.append((sum(x["duration_ns"] for x in rs[:80]), sum(x["duration_ns"] for x in rs[320:])))
    return out

def E1(legs): f=l=0; [ (f := f+a, l := l+b) for lg in legs for a,b in windows(lg) ]; return f/l
def E2(legs): return statistics.mean(E1([lg]) for lg in legs)
def E3(legs):
    first, last = [], []
    for lg in legs:
        q = [b["throughput_qps"] for b in json.load(open(f"{D}/legs/{lg}/soak/summary.json"))["blocks"] if not b["warmup"]]
        first += q[:3]; last += q[-3:]
    return statistics.mean(last)/statistics.mean(first)

for r in (1,2):
    for arm in ("C","F"):
        legs=[f"soak-json-pipeline-{arm}-r{r}-{i}" for i in MAP[(arm,r)]]
        print(arm, r, "E1=%.4f E2=%.4f E3=%.4f" % (E1(legs), E2(legs), E3(legs)))
```

### A.3 决策函数与真值表

参考实现（**28 例**，全部命中）落盘在 `/private/tmp/r84-spec/v5-selfcheck/truth_table.py`（v4 的参考实现留档在 `v4-selfcheck/refimpl.py`；其 A22 空转已由 v5 修正）。
它只实现 §4.0.1 的 4 阶段与 §4.0.3 的分类，`python3 refimpl.py` 的末行输出 `ALL MATCH`；
`python3 refimpl.py --order-swap`（把 B2/B3 互换）也必须输出 `ALL MATCH`（顺序无关的机器证明）。
v3 的旧参考实现（在 `v3-changelog.md` 附录 S）**已被取代**：它的 `x1_gate`/`b1_gate` 用 if/elif
顺序派发，会在「CI 超阈 + 慢率带内」时给出 `NP-EFFICACY`，与 §4.0.4 的优先序相反（V-C 阻断 B1）。

### A.4 JSON 片段自检

```python
import re, json
s = open('/private/tmp/r84-spec/r84-criteria-delta-v4.md', encoding='utf-8').read()
blocks = re.findall(r'```json\n(.*?)```', s, re.S)
for i, b in enumerate(blocks, 1):
    json.loads(b)
print("json blocks:", len(blocks), "all parse OK")
```

---

## 附录 B：引用索引

| 引用 | 位置 | 用途 |
|---|---|---|
| X1 冻结规则 | `$D/criteria.json:1670`、`:1672` | 0.90 / 0.80 / 1.10 / 1.35 与「两轮」的出处 |
| soak 冻结规则 | `$D/criteria.json:1675` | 「最后 20%」无块数定义；F/C 要件；0 错误 |
| B1 冻结规则 | `$D/criteria.json:1650-1659` | trimmed mean + CI 的出处与 `:1659` 的「否则 FAIL」 |
| verdict_rules | `$D/criteria.json:1703-1714` | `:1705` FAIL 含点估计超阈；`:1706`/`:1708` NOT_PROVEN；`:1714` retest_rule |
| void / fail | `$D/criteria.json:1716-1731` | 九条 void + 两条 fail |
| 样本量权威表 | `$D/criteria.json:1200-1210`（`revision_4.numeric_authority.sample_sizes`） | B1=20、X1=50、「只允许上调」；r84 改为 B1=60 并补 X1S 三项 |
| round 层合入通道 | `$D/criteria.json:724`（`verdict.round_rules[6]`） | 「只有协调者显式批准才可合入」的出处；r84 用 op O24 + O25 覆盖 |
| 未开跑口径 | `$D/criteria.json:725`（`verdict.round_rules[7]`） | `NOT_PROVEN（not_run）` 的出处；r84 映射到 `NP-NOT-RUN` |
| round_rules 全文 | `$D/criteria.json:717-726` | 9 条 round 规则的边界（含 `[7]` 的 `construction_failed` 双写） |
| 阈值清单 | `$D/criteria.json:1734-1970`（`performance.threshold_manifest`，P01..P59） | 59 个冻结结构化路径；r84 合并后零悬空（`v5-selfcheck/merge.py`） |
| clause 钉（soak） | `$D/criteria.json` → `clauses.pinned[8]`（SOAK-PF，`path=performance.gates.soak.pass_function`） | 要求 `pass_function` 逐字不变（op O04 保留原文） |
| clause 镜像（VOID-FAIL） | `clauses.items[5].mirrors[3]`（`soak.pass_function`）、`mirrors[8]`（`soak.rule`，要求 token `void`） | 说明为何 soak 的 `pass_function` 不能改写、`rule` 必须保留 `void` |
| 禁止事后降级 | `$D/criteria.json:745` | `no_post_hoc_downgrade` |
| 持续驱动 | `docs/performance-review/2026-11-05-r72-deferred-close-default-ab/sustained_c8_driver.py:65-95,152-155,196-235` | 记录 schema、块墙钟、校准 |
| keep-alive 5 s | `scripts/perf-reliability/issue28/hrana.py:483-492` | `idle_gap` 阈值的出处 |
| 旧 X1 驱动 | `scripts/perf-reliability/issue28/runner.py:305-330` | X1L.ladder 的逐级 ThreadPoolExecutor |
| 回归钉数据 | `$D/legs/soak-*`、`$D/legs/x1-json-pipeline-*`、`$D/legs/b1-json-pipeline-*`（**worktree**；不在冻结提交内） | G7 的 9 个数字 |
| 证据链两段式 | `$D/freeze.txt` 的 `criteria.json sha256=… lines=… bytes=…` 段 | 判据冻结段（5 文件）与证据提交段的划分依据 |

---

## 附录 C：合并后对象的完整 JSON（可直接执行的合并清单）

**语义**：`operations` 按数组顺序应用到 **R83 原始 `criteria.json`**。每条 `path` 相对**上一条应用后的树**
解析（§0.4）；因为本清单只含 `replace`/`add`、不含 `delete`，也不对同一父数组「先增后删」，所以
「相对上一条应用后的树」与「每条都对原始树解析」**逐字节等价**——A01 用两种方式各跑一遍并断言
两棵树完全相同（v5 报告项 E2：散文与块内 `ordering` 现已同义）。`op` 只允许 `replace` / `add`
（`delete` 的语义见 §0.4，但本清单不使用，计数 = 0；v5 报告项 E3）。执行后必须通过 `json.loads`
与 G1/G3/G4 的全部断言；任何 `path` 解析失败即合并失败（不得跳过）。

**v7 与 v6 的唯一差异**：本块的 `merge_version` 为 `r84-v7`，且 op18（`add
performance.preregistration_v84`）里 `rule_8_commit_message` 的臂字符类是 `arm=(?P<arm>[ACF])`
（v6 为 `[CF]`）。26 个 op 的 path/顺序、24 条断言、以及块内的 `thresholds` 字面全部不变；
`performance.statistics_v84.version` 仍是 `r84-stats-v6`（统计口径未变，它也不是本轮获得授权的改动对象）。

```json
{
  "merge_target": "criteria.json",
  "merge_version": "r84-v7",
  "path_grammar": "segment := key | key \"[\" index \"]\" | \"[\" index \"]\"；index 只允许十进制非负整数；禁止 id 选择器（如 scenarios[id=...]）",
  "ordering": "按 operations 数组顺序应用；每条 path 相对上一条应用后的树解析。执行器必须实现 §0.4 的解析/写入语义；任何 path 解析失败即整体合并失败（不得跳过）。",
  "op_kinds_allowed": [
    "replace",
    "add"
  ],
  "operations": [
    {
      "op": "replace",
      "path": "performance.scenarios[5]",
      "note": "原 X1.concurrency 改名为 X1L.ladder 并降为 report_only；requests_per_level=50 不变（threshold_manifest P24 仍解析）",
      "value": {
        "id": "X1L.ladder",
        "protocol": "json-pipeline",
        "arms": [
          "C",
          "F"
        ],
        "levels": [
          1,
          4,
          8,
          16
        ],
        "requests_per_level": 50,
        "inter_level_seconds": 2.0,
        "records_per_leg": 204,
        "primary": false,
        "report_only": true,
        "report_only_note": "整场景只报告，不承担任何门。c8 的门由 X1S.c8-sustained 承担（gate_owner）。",
        "gate_owner": "X1S.c8-sustained",
        "legs_order_round1": [
          "C",
          "F"
        ],
        "legs_order_round2": [
          "F",
          "C"
        ]
      }
    },
    {
      "op": "add",
      "path": "performance.scenarios[8]",
      "note": "追加 X1S.c8-sustained（数组追加，index==len）；records_per_leg=4000 与 V11 一致",
      "value": {
        "id": "X1S.c8-sustained",
        "protocol": "json-pipeline",
        "kind": "sustained_c8",
        "driver": "docs/performance-review/2026-11-05-r72-deferred-close-default-ab/sustained_c8_driver.py",
        "clients": 8,
        "requests_per_client": 500,
        "warmup_requests_per_client": 100,
        "timed_requests_per_client": 400,
        "per_client_block": 25,
        "requests_per_block": 200,
        "total_blocks": 20,
        "warmup_blocks": 4,
        "timed_blocks": 16,
        "inter_block_seconds": 1.2,
        "initial_refill_seconds": 1.5,
        "calibration_requests": 8,
        "records_per_leg": 4000,
        "requests_per_leg_timed": 3200,
        "legs_per_arm_per_round": 4,
        "legs_total": 16,
        "arms": [
          "C",
          "F"
        ],
        "legs_order_round1": [
          "C",
          "F",
          "F",
          "C",
          "C",
          "F",
          "F",
          "C"
        ],
        "legs_order_round2": [
          "F",
          "C",
          "C",
          "F",
          "F",
          "C",
          "C",
          "F"
        ],
        "meta_scenario_writer": "r84_campaign.py 写 meta.json.scenario = X1S.c8-sustained；leg.txt 的 scenario 行同值",
        "primary": true,
        "record_schema": [
          "duration_ns",
          "status",
          "bytes",
          "ok",
          "error",
          "worker",
          "block",
          "offset"
        ],
        "why": "16 个计时突发、块墙钟中位 163.0 ms（线性 p10-p90 121.3-223.6）、块间 1.2 s；逐腿配对占空比 7.82%-10.15%（含预热 10.61%-12.37%）；计时暴露 2.353-3.088 s。腿级 sigma 6.20%，比 50 请求形状低 5 倍。",
        "duty_cycle_disclosure": "报告必须写两个口径（7.82%-10.15% / 10.61%-12.37%）、16 个突发、中位 163.0 ms，且必须写『逐腿配对』；不得表述为连续窗口。"
      }
    },
    {
      "op": "replace",
      "path": "performance.scenarios[3].timed_samples_per_leg",
      "note": "B1 样本量 20→60（R83 :1209『只允许上调』自授权）；同步 threshold_manifest P21",
      "value": 60
    },
    {
      "op": "replace",
      "path": "performance.gates.concurrency_x1",
      "note": "整块替换，但保留 R83 的 level/rule/note/pass_function 四个键（threshold_manifest P34..P37 继续解析）；新增 scenario/gate_sample_set/CI/三条款/merged/FAIL/NP/MDE 等",
      "value": {
        "level": "c8",
        "scenario": "X1S.c8-sustained",
        "rule": "主统计量 R_round = tp_arm(F)/tp_arm(C)（warmup=false 的计时块）；两轮都 >= 0.90；吞吐的 4 腿 cluster-bootstrap 95% CI 下界 >= 0.80（X1-P2，v5 报告项 E7 补回该字面）。p95 比 <= 1.10 且其 4 腿 cluster-bootstrap 95% CI 上界 <= 1.35；p95 比 > 1.10 无条件 FAIL。p50 比 <= 1.10 且 CI 上界 <= 1.20。slow_rate 比 <= 1.20 通过；> 1.50 且单侧 Fisher p < 0.01 判 FAIL（灾难闸，B4 先于归约）；其余 slow_rate 比 > 1.20（含 > 1.50 但单侧 Fisher p >= 0.01）一律记 NOT_PROVEN(NP-TAIL)，该带没有上界（v6 报告项 R1）。c1/c4/c16 只报告（X1L.ladder）。",
        "note": "每腿 = X1S.c8-sustained（8 客户端 x 500 请求，100 预热 + 400 计时，16 个计时块，块间 1.2 s）。若某腿出现 429 或任何配额拒绝，该腿作废并按 retest_rule 重跑（void_conditions[1]）；Gate 0-X1 或 V10 判仪器不合格时本门与 soak 同时 NOT_PROVEN(NP-INSTRUMENT)。",
        "pass_function": "PASS iff 两轮都满足 rule（含各 CI 条款与 slow_rate 条款），且 merged 一致性断言成立；未满足不等于 PASS：按 4.0.1 的阶段 B 判 FAIL 或 NOT_PROVEN。",
        "gate_sample_set": "该轮该臂 4 腿的全部计时记录（12,800 条 duration_ns）与 64 个计时块；点估计/CI/逐腿明细同集合",
        "ci_sample_set": "同 gate_sample_set（重采样单位 = 腿）；两轮 8 腿只用于 merged 一致性断言",
        "primary_statistic": "tp_arm = sum(block.requests)/sum(block.wall_ms/1000)（warmup=false）；R_round = tp_arm(F)/tp_arm(C)",
        "merged_statistic": "R_merged = tp_arm(F,8)/tp_arm(C,8)；恒等式 R_merged = sum_i w_i R_i / sum_i w_i，w_i = tp_C,i*T_i > 0",
        "p95_clause": {
          "statistic": "12,800 条 duration_ns 合并后的 95 分位（线性插值）",
          "pass_rule": "p95(F)/p95(C) <= 1.10 且 4 腿 cluster-bootstrap 95% CI 上界 <= 1.35",
          "fail_rule": "p95(F)/p95(C) > 1.10（点估计硬失败，无条件）",
          "hard_fail_redundant": "> 1.30 亦 FAIL，但被 1.10 蕴含，保留为显式冗余"
        },
        "p50_clause": {
          "statistic": "12,800 条 duration_ns 合并后的 50 分位（线性插值）",
          "pass_rule": "p50(F)/p50(C) <= 1.10 且 4 腿 cluster-bootstrap 95% CI 上界 <= 1.20",
          "fail_rule": "p50(F)/p50(C) > 1.10",
          "provenance": "v1 有、v2 删、v3 恢复；相对 R83 为新增约束"
        },
        "slow_rate_clause": {
          "statistic": "slow_rate(leg)=#{duration_ns > 4*p50(leg)}/3200；臂值 = sum(计数)/12800；比 = F/C",
          "rule_pass": "比 <= 1.20",
          "rule_fail": "比 > 1.50 且单侧 Fisher p < 0.01（2x2：F/C x slow/总）",
          "middle": "比 > 1.20 且未触发灾难闸（> 1.50 且单侧 Fisher p < 0.01 判 FAIL，B4 先于 B6）=> 记入 unmet 的 NP-TAIL（该带无上界；含 > 1.50 但 p >= 0.01）；与 NP-EFFICACY 同时命中时按 4.0.4 序取 NP-TAIL",
          "independence_disclosure": "12,800 条同腿样本在块内相关，Fisher p 未按相关结构校正；因此本闸只作灾难闸，阈值 1.50 + alpha=0.01 不放宽也不收紧"
        },
        "merged_consistency_clause": {
          "gate_sample_set": "两轮合并 8 腿/臂（25,600 记录）",
          "all_of": {
            "X1-M1": "R_merged >= 0.90",
            "X1-M2": "CI 下界(R_merged) >= 0.80",
            "X1-M3": "p95 比 <= 1.10 且 CI 上界 <= 1.35"
          },
          "note": "一致性断言：由凸组合恒等式 X1-M1 被 X1-P1 两轮蕴含；X1-M2/M3 在 8 腿下不绑定。不改变判决集合、不降低假 PASS 率，只用于暴露聚合实现错误；不成立 => NP-EFFICACY（阶段 C 的 C4）。"
        },
        "PASS_cond_round": {
          "gate_sample_set": "该轮该臂 4 腿（12,800 记录 + 64 块）",
          "all_of": {
            "X1-P1": "R_round >= 0.90",
            "X1-P2": "CI 下界(R_round) >= 0.80",
            "X1-P3": "p95 比 <= 1.10",
            "X1-P4": "p95 比的 CI 上界 <= 1.35",
            "X1-P5": "p50 比 <= 1.10",
            "X1-P6": "p50 比的 CI 上界 <= 1.20",
            "X1-P7": "slow_rate 比 <= 1.20"
          },
          "assertion": "两轮点估计都 >=0.90 且各 CI 条款成立。4 腿时 CI 下界几乎无约束力；本门无法排除最多 20% 的吞吐退化。",
          "false_pass_disclosure": "真实 10% 退化（真值 0.90）仍有 25.0% 概率判 PASS（参数化 MC 24.45%，非参数 bootstrap 25.00%）；PASS<=5% 需真实退化 >=12.94%（线性 13.3%）。"
        },
        "PASS_cond_merged": {
          "gate_sample_set": "两轮合并 8 腿/臂（25,600 记录）",
          "all_of": {
            "X1-M1": "R_merged >= 0.90",
            "X1-M2": "CI 下界(R_merged) >= 0.80",
            "X1-M3": "p95 比 <= 1.10 且 CI 上界 <= 1.35"
          },
          "note": "一致性断言（见 merged_consistency_clause）；不改变判决集合。"
        },
        "FAIL_cond": {
          "evaluated_before_instrument": true,
          "items": {
            "X1-F1": "任一轮 R_round < 0.90",
            "X1-F2": "任一轮 p95 比 > 1.10",
            "X1-F3": "任一轮 p95 比 > 1.30（冗余）",
            "X1-F4": "任一轮 p50 比 > 1.10",
            "X1-F5": "任一轮 slow_rate 比 > 1.50 且单侧 Fisher p < 0.01",
            "X1-F6": "任一轮出现 fail 类记录",
            "X1-F7": "任一轮审计链不连续或腿级 summary 交叉核对不符"
          }
        },
        "not_proven_reasons": [
          "NP-VOID",
          "NP-INSTRUMENT",
          "NP-NOT-RUN",
          "NP-TAIL",
          "NP-EFFICACY"
        ],
        "mde": "sigma_leg=6.20%（arm x round cell 残差，df=4）；SE(4 腿)=4.38%；MDE=12.3%；PASS<=5% 需 12.94%；10% 退化的 PASS 概率 24.45%-25.00%；p95 CV 5.44%/11.34%、SE 6.29%、MDE 17.6%、边界 15.19%-15.38%",
        "instrument_is_not_capacity": "c1->c16 吞吐不随并发增长（1531/1050/1149/1134 qps，8 腿 harness_line.qps 的算术平均）；本测量不在饱和区。"
      }
    },
    {
      "op": "replace",
      "path": "performance.gates.soak",
      "note": "整块替换，但 pass_function 与 driver 逐字等于 R83（clauses.pinned[8] SOAK-PF 与 items[5].mirrors[3] 以 pass_function 为镜像目标）；rule 保留 void 语义（mirrors[8] 要求 token `void`）；pacing_rule 收紧为禁止调块间隔",
      "value": {
        "scenario": "X1S.c8-sustained（与 concurrency_x1 共用 16 条腿）",
        "gate_sample_set": "该轮该臂 4 条腿 x 8 客户端 x 400 条计时记录（duration_ns），按 (block, offset) 的客户端请求序切窗。",
        "window_definition": {
          "unit": "客户端 x 请求序（不是块）",
          "first_window": "每个客户端第 1-80 条计时请求（400 x 20% = 80，精确整除）",
          "last_window": "每个客户端第 321-400 条计时请求",
          "no_rounding": "禁止任何 floor/ceil 的块数取整进入 E1/E2；E3 按 R83 原口径使用每腿前 3 / 后 3 个计时块，该取整只用于 E3。"
        },
        "estimators": {
          "E1": "decay_E1 = sum(全腿全客户端 first80.duration_ns) / sum(全腿全客户端 last80.duration_ns)",
          "E2": "decay_E2 = mean over legs of (sum(first80.duration_ns) / sum(last80.duration_ns))",
          "E3": "decay_E3 = mean(最后 3 个计时块的 throughput_qps，跨 4 腿共 12 块，块等权) / mean(最前 3 个计时块的 throughput_qps，跨 4 腿共 12 块，块等权)",
          "direction": "三者都是『越大越好』；等价写法：E1/E2 是时长比 first/last（= 吞吐 last/first），E3 直接是吞吐 last/first。"
        },
        "rule": "记录级分类先行（§4.0.3）：任一 fail 类记录 ⇒ 该腿 FAIL 且不可重跑；任一 void 类记录（429 / 任意配额拒绝 / session_moved）⇒ 该腿 void、不进入任何统计量求值、按 retest_rule 重跑。仅对无 void、无 fail 记录的腿：对 E1、E2、E3 各求 F 臂的 decay 值，两轮中每一轮的 E1、E2、E3 都必须 >= 0.90；并且两轮每轮的 F/C 吞吐比（同 4.1 的 R_round）都必须 >= 0.90。无归因豁免。",
        "fc_clause": "R_round(F/C) >= 0.90（与 concurrency_x1 的 X1-P1 同腿同公式；冗余但显式保留，防『soak 只看衰减』的语义漂移）",
        "errors_clause": {
          "order": "1) 逐记录分类（§4.0.3，X1S 8 字段 schema）→ 2) 剔除 void 腿 → 3) 只对有效腿做腿级 summary 交叉核对。禁止先看 summary 再判记录。",
          "record_rule": "任一 fail 类记录 ⇒ 该腿 FAIL（fail_conditions[0]），不可重跑；任一 void 类记录 ⇒ 该腿 void（不判 FAIL），按 retest_rule 重跑，该腿不进入任何统计量。",
          "leg_summary_cross_check": "仅对无 void、无 fail 记录的腿：summary.timed.status_counts 的键集 ⊆ {'200'} 且 timed.error_codes == {} 且 timed.failures == 0；meta.status_counts 的键集 ⊆ {'200'} 且 meta.outcome_counts == {}；summary.worker_errors == []。任一不成立 ⇒ 该腿 fail（fail_conditions[0]），不可重跑。",
          "consistency_rule": "腿级 summary 必须与逐记录分类一致：summary 声明 200/0 但 raw 里存在 void 或 fail 记录 ⇒ 证据不一致 ⇒ 该轮 instrument_limited（NP-INSTRUMENT），不得按 PASS 处理。",
          "outcome_unknown_proxy": "本仪器无 outcome 字段。平台把 outcome_unknown 表达为 HTTP 502 + 错误码，落在 fail 记录内，因此本条款严格强于 R83 的『0 outcome_unknown』。"
        },
        "not_proven_reasons": [
          "NP-VOID",
          "NP-INSTRUMENT",
          "NP-NOT-RUN"
        ],
        "PASS_cond_round": "该轮 (E1 >= 0.90) 且 (E2 >= 0.90) 且 (E3 >= 0.90) 且 (R_round >= 0.90) 且 errors_clause 成立。",
        "PASS_cond_merged": "两轮都满足 PASS_cond_round（本门不引入合并估计量；合并不产生新统计量）。",
        "FAIL_cond": "任一轮满足任一：E1 < 0.90；E2 < 0.90；E3 < 0.90；R_round < 0.90；fail_conditions[0]；fail_conditions[1]。",
        "NOT_PROVEN": "原因闭集仅 {NP-VOID, NP-INSTRUMENT, NP-NOT-RUN}：槽位作废耗尽 ⇒ NP-VOID；Gate 0-X1 或 V10 判 instrument_limited ⇒ NP-INSTRUMENT；从未开跑 ⇒ NP-NOT-RUN。本门无 CI、无尾部门，不产生 NP-EFFICACY / NP-TAIL；NP-REPORTING 由阶段 D 的 D3 在聚合期施加，不属于本门闭集。",
        "report_only": [
          "E1/E2/E3 的 C 臂值",
          "归因比 E1(F)/E1(C)",
          "逐腿 E1",
          "16 个计时块的归一化吞吐序列"
        ],
        "noise_floor_disclosure": "8 腿 E1 均值 0.9190、腿级 sd 0.0847；4 腿时 SE≈0.042。在观测值附近 P(单轮 E1 < 0.90) 约 33%-42%，两轮都过约 34%-45%。加入 E2/E3 后该门的假 FAIL 率只会更高：在 R83 的 8 条腿上，E3 对 F 臂只做块级重采样的粗略蒙特卡洛给出 P(E3 < 0.90) ≈ 14.9%（20,000 次，腿不重采样，故为下界）。V-D 用同型 MC 复算得 17.95%-18.6%（seed 20261108；单腿 27.7%），本值不可逐位复现；两者都是下界，结论（合取后假 FAIL 只会更高）不受影响。精确值未评估，登记为 §13.1。",
        "mde": "本门是固定阈值判据，不用 MDE 表述。可检出性：真值 E1=0.85 时单轮 FAIL 概率约 88%；真值 0.95 时约 12%（z=(0.90-theta)/0.042）。三口径合取后 FAIL 概率只会更高。",
        "pacing_rule": "r84 **收紧**（相对 R83）。冻结 pacing = 8 客户端 x 500 请求/腿、100 预热 + 400 计时、块间 1.2 s（driver 见 docs/performance-review/2026-11-05-r72-deferred-close-default-ab/sustained_c8_driver.py）。**r84 不允许为规避 429 而调整块间隔**：样本量、并发数、轮次、块间隔四者一律不得调整；429 只能使该腿 void 并按 retest_rule 用同参数重跑。若重跑仍反复触发 429，则该槽位作废至上限 ⇒ NP-VOID（不得通过放宽 pacing 换取有效腿）。",
        "pass_function": "PASS iff 两轮都满足 rule。**429/配额拒绝 ⇒ 该腿 void 并重跑，不判 FAIL**；出现 5xx / outcome_unknown / 审计链不连续（`fail_conditions[1]`） / session_moved ⇒ FAIL。同一槽位作废满 2 次重跑仍未取得有效腿 ⇒ 该场景 NOT_PROVEN（void_exhausted），不得记 PASS。",
        "driver": "docs/performance-review/2026-11-05-r72-deferred-close-default-ab/sustained_c8_driver.py（8 客户端 × 500 请求/腿，100 预热 + 400 计时；块间 1.2 s）"
      }
    },
    {
      "op": "replace",
      "path": "performance.gates.non_inferiority_latency",
      "note": "整块替换，但保留 R83 的 applies_to（逐字）、rule、per_round、pass_function 四个键（P27..P30 继续解析）；coverage_assertion 与 rule_dispatch 同级（V-C R14）",
      "value": {
        "applies_to": [
          "F1 json-pipeline",
          "F1 protobuf-pipeline",
          "L1.list-20",
          "B1.batch-20 json"
        ],
        "rule": "按 rule_dispatch 把 applies_to 的每个字符串映射到唯一规则：F1 json-pipeline / F1 protobuf-pipeline / L1.list-20 -> rule_f1_l1；B1.batch-20 json -> rule_b1。逐轮逐场景都必须满足映射到的规则。",
        "per_round": "两轮的比值都必须满足各自规则的固定边距条款；两轮同向只作报告。",
        "pass_function": "PASS iff 每一轮每一个 applies_to 场景都满足其映射规则。未满足不等于 PASS：按 4.0.1 的阶段 B 判 FAIL 或 NOT_PROVEN（采用 :1706/:1708 读法）。",
        "rule_dispatch": {
          "F1 json-pipeline": "rule_f1_l1",
          "F1 protobuf-pipeline": "rule_f1_l1",
          "L1.list-20": "rule_f1_l1",
          "B1.batch-20 json": "rule_b1"
        },
        "coverage_assertion": "rule_dispatch 的键集必须与 applies_to 逐项相等；每个字符串映射到恰好一条规则；未映射或重复映射 => checker 报错（不是判定）。本字段不是规则名，不得被当作 rule_dispatch 的条目。",
        "rule_f1_l1": "trimmed_mean(F)/trimmed_mean(C) <= 1.10 且 cluster-bootstrap 95% CI 上界 <= 1.20（与 R83 :1650-1659 的统计量与阈值相同）",
        "not_proven_reasons": [
          "NP-VOID",
          "NP-INSTRUMENT",
          "NP-NOT-RUN",
          "NP-TAIL",
          "NP-EFFICACY"
        ],
        "rule_b1": {
          "scenario_key": "B1.batch-20 json",
          "scenario_id": "B1.batch-20",
          "protocol": "json-pipeline",
          "gate_sample_set": "该轮该臂 4 条腿的全部计时样本（4 x 60 = 240 条 raw.jsonl 中 phase=='timed' 的 duration_ms）。点估计、CI、尾率都用这一组。",
          "timed_samples_per_leg": 60,
          "legs_per_arm_per_round": 4,
          "statistics": {
            "tm10": "10% trimmed mean：合并该臂 240 个样本后排序，去掉两端各 floor(0.10*240)=24 个，取中间 192 个的算术平均（与 R83 statistics.primary_statistic 同定义）",
            "p50": "线性插值 50 分位",
            "p75": "线性插值 75 分位",
            "tail_rate": "#{duration_ms > 4.0} / n（绝对阈值 4.0 ms，与 R83 尾率条款同值）"
          },
          "rule": "同时满足：(a) tm10(F)/tm10(C) <= 1.10 且其 4 腿 cluster-bootstrap 95% CI 上界 <= 1.20；(b) p50 比 <= 1.10 且其 CI 上界 <= 1.20；(c) p75 比 <= 1.10；(d) 不满足『tail_rate(F)-tail_rate(C) >= +5pp 且单侧 Fisher p < 0.05』。",
          "report_only": [
            "p95",
            "p99",
            "core_mean(duration<=4.0ms)",
            "逐腿 tail_rate",
            "逐腿 p50/p75/tm10"
          ],
          "PASS_cond_round": "满足 rule。",
          "FAIL_cond": {
            "items": {
              "B1-F1": "任一轮 tm10 比 > 1.10",
              "B1-F2": "任一轮 p50 比 > 1.10",
              "B1-F3": "任一轮 p75 比 > 1.10",
              "B1-F4": "任一轮 tail_rate(F)-tail_rate(C) >= +5pp 且单侧 Fisher p < 0.05",
              "B1-F5": "任一轮 p50 比 > 1.30（显式冗余，已被 B1-F2 蕴含）"
            }
          },
          "NOT_PROVEN": "按 §4.0.1 的阶段 B：槽位耗尽 ⇒ NP-VOID；instrument ⇒ NP-INSTRUMENT；从未开跑 ⇒ NP-NOT-RUN；若同时存在「tm10 或 p50 的 CI 上界超阈」（NP-EFFICACY）与「尾率差 >= +5pp 但 Fisher p >= 0.05」（NP-TAIL），标签取 §4.0.4 序的最小元 **NP-TAIL**。本字段只列出可能成员，**不表示求值顺序**。",
          "why_keep_tm10": "tm10 是 R83 的 primary_statistic。若删掉它只留 p50/p75/tail，则存在输入：tm10=1.15 而 p50=1.00、p75=1.00、尾率差 <5pp（例如 15% 的请求慢 2 倍但仍在 4 ms 内）——R83 判 FAIL、删掉 tm10 的版本判 PASS。这是实质放宽，故 tm10 必须保留。",
          "why_4_legs": "2 腿时每臂只有 3 种重采样结果，CI 宽度由两条腿的巧合决定（R83 r2 的 tm10 CI = [0.8834, 1.3255]，宽 44%）。4 腿把重采样结果提到 35 种组合（4 腿取 4 的多重集数 C(7,4)=35），并保留固定边距（<=1.20）作为第二道约束。",
          "mde": "tm10 的逐腿 CV 实测 9.808%（8 腿 x 20 样本）；n=60 时该 CV 落在 [5.66%, 9.81%]（下界=全部为腿内抽样噪声、按 1/sqrt(3) 缩减；上界=全部为腿间真实差异）。4 腿 SE ∈ [4.00%, 6.94%]，MDE(2.8xSE) ∈ [11.2%, 19.4%]。p50 的逐腿 CV 1.736%、p75 3.122%；下表两值是 **n=20 的保守上界**（V-D R-6）：n=60 按 1/sqrt(3) 缩减为 1.98% / 3.57%，本字段一律用更保守的 3.4% / 6.1%。三者在 5%-15% 的真实退化上主要表现为 NOT_PROVEN(NP-EFFICACY)。",
          "tail_power": "n=240/臂、基线尾率 15%（R83 池化值；逐腿 10%-20%）。检出 15%->30% 的把握约 98.9%（2x2 单侧 alpha=0.05；V-D R-11 复算；v3 的 90% 是低估，更保守方向见本条）；检出 +5pp（15%->20%）的把握仍 <50%，故尾率条款只作灾难闸。"
        }
      }
    },
    {
      "op": "add",
      "path": "performance.statistics.percentile",
      "note": "新增 percentile 定义（R83 的 performance.statistics 无此键；B4 的最小修法）。文本与 statistics_v84.percentile_definition 逐字相同",
      "value": "线性插值：pos=(n-1)*q；lo=floor(pos)；hi=min(lo+1, n-1)；frac=pos-lo；result=sorted[lo]*(1-frac)+sorted[hi]*frac。r84 的判定、报告与复算只允许这一实现。"
    },
    {
      "op": "add",
      "path": "performance.statistics.bootstrap",
      "note": "新增 bootstrap 定义（R83 的 performance.statistics 无此键）",
      "value": {
        "iterations": 2000,
        "seed": 20261108,
        "cluster": "legs resampled with replacement",
        "percentile": "2.5/97.5"
      }
    },
    {
      "op": "replace",
      "path": "performance.statistics.sample_count_check",
      "note": "同步 B1=60/4 腿与 X1S 的样本量（V-C B5；P47 继续解析）",
      "value": "F1 每臂 500 个 timed 样本（2 轮 × 2 leg × 125）。H1 每臂每轮 40 个（2 leg × 20，revision 3 由 5 上调到 20，见 revision_3.changes）。**B1 每臂每轮 4 leg × 60 = 240 个 timed 样本**（r84 由 20 上调到 60，见 revision_4.numeric_authority.sample_sizes.note）；**X1S 每腿 4,000 条记录、其中计时 3,200 条、16 个计时块**。R67 已证明 <5ms 场景不能用腿中位数做验收；主统计量用合并样本的 trimmed mean，CI 用 cluster bootstrap 反映 leg 的不确定度。「成本为 0」的证据由 Gate 0 的机制核验承担。"
    },
    {
      "op": "replace",
      "path": "performance.statistics.primary_statistic",
      "note": "更正 B1 的样本算术（20->60、2 腿->4 腿）",
      "value": "10% trimmed mean（去掉最高/最低各 10% 后取均值）。**回落规则的作用域（revision 3 明确）**：仅当某个（场景, 臂, 轮）的**合并 timed 样本数 < 20** 时，该格改用 median 并在报告里注明；其余格一律 trimmed mean。r84 的门禁场景都不触发回落（每（场景,臂,轮）合并样本：F1/L1 = 2x125=250、**B1 = 4x60=240**、W1 = 2x20=40、H1 = 2x20=40、X1S/soak = 4 腿 x 3,200、X1L = 50/级）。"
    },
    {
      "op": "replace",
      "path": "performance.statistics.reported",
      "note": "把 r84 新增的报告项显式列入（只增加报告义务，不改变任何阈值）",
      "value": [
        "p50",
        "p95",
        "mean",
        "per-leg trimmed mean",
        "per-leg median",
        "response bytes",
        "rows",
        "per-leg qps（X1/SOAK）",
        "slow_rate（逐腿与逐臂）",
        "E1/E2/E3（逐轮逐臂）",
        "B1 的 p75 与 tail_rate",
        "X1L 的 c1/c4/c16"
      ]
    },
    {
      "op": "replace",
      "path": "revision_4.numeric_authority.sample_sizes",
      "note": "样本量权威表（B4 指出它在 revision_4.numeric_authority 下，不是 performance.sample_sizes）；补 B1=60 与 X1S 三项",
      "value": {
        "F1_timed_per_leg": 125,
        "L1_timed_per_leg": 125,
        "B1_timed_per_leg": 60,
        "H1_timed_per_leg": 20,
        "W1_timed_per_leg": 20,
        "X1_requests_per_level": 50,
        "SOAK_requests_per_leg": 500,
        "SOAK_warmup_per_leg": 100,
        "X1S_legs_per_arm_per_round": 4,
        "X1S_timed_requests_per_leg": 3200,
        "X1S_timed_blocks_per_leg": 16,
        "X1S_records_per_leg": 4000,
        "note": "只允许上调；本表是唯一权威。B1 由 20 上调到 60（R83 note 自授权）；X1S 为新场景。r84 中 revision_3.numeric_authority.sample_sizes 只作历史记录，不再是权威（见 sample_sizes_superseded_by）。"
      }
    },
    {
      "op": "add",
      "path": "revision_3.numeric_authority.sample_sizes_superseded_by",
      "note": "历史值仍留在 revision_3（不改写历史），但显式声明它不是权威（消除『两个 sample_sizes』的二义）",
      "value": "revision_4.numeric_authority.sample_sizes（r84 的唯一权威）；本对象是 R83 的历史记录，其 B1_timed_per_leg=20 不得作为 r84 的样本量依据"
    },
    {
      "op": "add",
      "path": "performance.gate0_x1_instrument",
      "note": "新增 Gate 0-X1 仪器前置（含删除 cold 的披露）",
      "value": {
        "purpose": "开测前判定持续窗口是否把宿主停顿摊销到可接受水平；不合格 => X1 与 soak 同时 NOT_PROVEN(NP-INSTRUMENT)",
        "run": "C 臂、同一二进制、同一全新卷、连续 2 次 X1S c8 形状；目录 legs/_gate0-x1-run1|run2；不计入门禁腿",
        "checks": {
          "repeat": {
            "inputs": "summary.blocks[warmup=false].{requests,wall_ms}",
            "rule": "abs(ln(tp1/tp2)) <= 0.10",
            "on_missing_field": "NP-INSTRUMENT"
          },
          "stall": {
            "inputs": "raw.duration_ns",
            "rule": "两次运行 slow_rate 都 <= 0.35",
            "on_missing_field": "NP-INSTRUMENT"
          },
          "idle_gap": {
            "inputs": "summary.{block_gap_seconds,initial_refill_seconds,calibration.requests,calibration.failures,concurrency}",
            "rule": "block_gap_seconds <= 5.0 且 initial_refill_seconds <= 5.0 且 calibration.requests == concurrency 且 calibration.failures == 0",
            "rationale": "客户端在空闲 > 5.0 s 时丢弃 keep-alive（hrana.py:483-492）；1.2 s 块间隔与 1.5 s refill 均低于该阈值，且每客户端在 block 0 前已完成 1 次校准请求",
            "on_missing_field": "NP-INSTRUMENT"
          }
        },
        "removed_checks": [
          {
            "id": "cold",
            "reason": "connection_reused 字段不存在于 sustained_c8_driver 与 R83 8 条 soak raw",
            "disclosure": "仪器无法验证连接复用；idle_gap 只是必要条件；服务端关闭空闲连接会表现为传输异常并判 fail，不会静默通过"
          }
        ],
        "why_0.35": "0.35 = 2.13 x R83 8 腿 slow_rate 实测最大值 0.1641（范围 0.1369-0.1641）",
        "on_failure": "记 NP-INSTRUMENT，保留两次运行数据，报告写实测值；不得重跑到通过；重跑上限 2 次",
        "asymmetry_note": "三条 check 只作用于 C 臂，只会推向 NOT_PROVEN，且在阶段 B 的 B5 求值，不能覆盖已成立的 FAIL"
      }
    },
    {
      "op": "add",
      "path": "performance.statistics_v84",
      "note": "新增 statistics_v84（6 个 NP ID + 归约函数 + 门闭集 + R83 触发器映射）；本对象与 §4.0.5 的 JSON 块逐字相同",
      "value": {
        "version": "r84-stats-v6",
        "sample_set_rule": "每个门禁统计量必须声明 gate_sample_set；点估计、CI、逐腿明细三者使用同一个 gate_sample_set。禁止跨并发级、跨轮池化，除非该门条款明写允许（仅 concurrency_x1 的 merged 一致性断言允许）。",
        "gate_sample_set_declaration": "字段名统一为 gate_sample_set；任何使用 sample_set（或任何未列入 sample_set_field_whitelist 的变体）的块视为无效声明，checker 必须报错（不是判 NOT_PROVEN）。合法字段名白名单 = {gate_sample_set, ci_sample_set}；非门禁对象（performance.gate0_x1_instrument.checks、window_definition、estimators、rule_* 文本）不声明样本集，只允许使用 inputs/rule/statistic 这类公式字段，不得被读成 gate_sample_set 的替代。",
    "sample_set_field_whitelist": [
      "gate_sample_set",
      "ci_sample_set"
    ],
        "ci_sample_set_rule": "每个 CI 必须带 ci_sample_set。ci_sample_set 与 gate_sample_set 不同且该门未明写允许合并时，该 CI 无效，只能用于披露，该门记 NOT_PROVEN(NP-EFFICACY)。",
        "ci_method": "对 leg 做 cluster bootstrap：在每臂内按腿有放回重采样，按该门聚合规则重算，2,000 次，取 2.5%/97.5% 百分位。禁止样本级重采样。吞吐类聚合 = Σ完成请求 / Σ计时块 wall；分位类 = 重采样腿的全部样本合并后按 percentile_definition 取分位；trimmed mean 类 = 重采样腿样本合并后取 10% trimmed mean。",
        "percentile_definition": "线性插值：pos=(n-1)*q；lo=floor(pos)；hi=min(lo+1, n-1)；frac=pos-lo；result=sorted[lo]*(1-frac)+sorted[hi]*frac。r84 的判定、报告与复算只允许这一实现。",
        "legacy_mode_note": "checker 的 --legacy-r83 只读模式必须复刻 R83 harness 的 nearest-rank(ceil) 分位，仅用于 G7 回归钉；该模式不进入 r84 判定路径，也不产生新阈值。",
        "ratio_direction": "延迟类一律 F/C，>1 表示候选更慢；吞吐类 F/C，<1 表示候选更慢；slow_rate 比 = slow_rate(F)/slow_rate(C)。",
        "decay_direction": "decay_tp = Σ duration_ns(first 窗口) / Σ duration_ns(last 窗口)，是时长比，数值等于吞吐 last/first；>= 0.90 为通过。禁止写成 throughput first/last。",
        "decision_procedure": "见 4.0.1 的四阶段：A 全局前置（reporting_ok / not_run）；B 每门每轮 8 步（B1 fail 记录 -> B2 槽位耗尽 -> B3 待重跑 -> B4 FAIL_cond -> B5 instrument -> B6 归约 -> B7 PASS -> B8 兜底报错）；C 门级聚合（C1..C5）；D performance 聚合（D1..D5）。实现必须逐字复刻阶段与步序，不得并行求值后再取优先级。",
        "not_proven_reasons": {
          "NP-REPORTING": "报告首页未满足 conclusion_ceiling_display 的披露契约（阶段 D 的 D3）",
          "NP-VOID": "某门所需腿槽位作废耗尽（B2）",
          "NP-INSTRUMENT": "Gate 0-X1 不合格、V10 成立，或判据要求的字段/文件不可得（采集缺失）（B5）",
          "NP-NOT-RUN": "performance 从未开跑（construction probe 失败或 R83 意义的 Gate 0 未全 PASS）（A3）",
          "NP-TAIL": "slow_rate 比 >1.20 且未触发灾难闸（>1.50 且单侧 Fisher p <0.01，由 X1-F5 在 B4 先判 FAIL；含 >1.50 但 p >=0.01）；B1 尾率差 >=+5pp 但 Fisher p >=0.05（B6）",
          "NP-EFFICACY": "点估计通过但 CI 未达 PASS 要求；或 merged 一致性不成立（B6 / C4）"
        },
        "reason_priority": [
          "NP-REPORTING",
          "NP-VOID",
          "NP-INSTRUMENT",
          "NP-NOT-RUN",
          "NP-TAIL",
          "NP-EFFICACY"
        ],
        "reason_reduction": "任何位置出现多个原因时，标签 = min(原因集合, key=reason_priority.index)。禁止按条款枚举顺序决定标签；禁止 if/elif 顺序派发。",
        "gate_reason_closure": {
          "concurrency_x1": [
            "NP-VOID",
            "NP-INSTRUMENT",
            "NP-NOT-RUN",
            "NP-TAIL",
            "NP-EFFICACY"
          ],
          "non_inferiority_latency": [
            "NP-VOID",
            "NP-INSTRUMENT",
            "NP-NOT-RUN",
            "NP-TAIL",
            "NP-EFFICACY"
          ],
          "soak": [
            "NP-VOID",
            "NP-INSTRUMENT",
            "NP-NOT-RUN"
          ]
        },
        "reason_mapping_from_r83": {
          "CI 上界超阈而点估计通过": "NP-EFFICACY",
          "槽位作废达重跑上限 2 次": "NP-VOID",
          "retention 因 (A - C) < 0 不可评估": "NP-EFFICACY",
          "关键指标采集缺失": "NP-INSTRUMENT",
          "performance 从未开跑（not_run）": "NP-NOT-RUN",
          "Gate 0-X1 不合格或 V10": "NP-INSTRUMENT",
          "slow_rate 带内或 B1 尾率差未显著": "NP-TAIL",
          "报告首页不合规": "NP-REPORTING"
        },
        "not_proven_merge_policy": "r84 中 NOT_PROVEN 一律不得合入；R83 的协调者批准通道不适用（见 verdict.merge_policy_override_v84）。",
        "per_round": "两轮都必须 PASS 才允许该门 PASS；任一轮 FAIL 即该门 FAIL；任一轮待重跑即门待重跑；其余 NOT_PROVEN（原因按 reason_reduction）。",
        "shared_leg_group": "X1S.c8-sustained 的 16 条腿同时服务 concurrency_x1 与 soak。两门各自独立计算 NOT_PROVEN；报告不得把同一批 0 错误当作两条独立证据；某腿 void 时两门同时损失该腿，失败说明必须引用同一 leg_id；若某轮 instrument_limited，两门同时记 NOT_PROVEN(NP-INSTRUMENT)，且不得引用任一门的 PASS 作为合入依据。",
        "instrument_mde_disclosure": "每个门必须在冻结文本里写明 MDE/可检出性与推算依据；报告首页必须复述。未检出不得表述为已证明无退化。"
      }
    },
    {
      "op": "add",
      "path": "performance.void_conditions_v84",
      "note": "新增 void_conditions_v84（V11/V12）；R83 的 void_conditions 保持 9 条不动（list_lengths n=9 继续成立）",
      "value": [
        {
          "id": "V11",
          "kind": "void",
          "condition": "任一条 X1S 腿：raw.jsonl 行数 != 4000；计时记录数 != 3200；计时块数 != 16；每客户端计时记录数 != 400；sum(计时块 wall_ms) <= 0",
          "effect": "该腿 void，按 retest_rule 重跑",
          "removed_from_prior": "删除『计时块 wall 之和 < 2.0 s』（会惩罚更快的候选）；占空比只报告"
        },
        {
          "id": "V12",
          "kind": "void",
          "condition": "某腿的 LEDGER 行未在其后一条腿开测之前进入 git 历史，或五条 stamp 与冻结值不一致，或 LEDGER 行的 raw_sha256 与该腿 raw.jsonl 实测 sha256 不符",
          "effect": "该腿 void，按 retest_rule 重跑（新 rerun_index）；旧腿原样保留；两门同时损失该腿",
          "removed_from_prior": "删除『且该轮不得判 PASS』（与 retest_rule 冲突）；新增 raw_sha256 内容锚"
        }
      ]
    },
    {
      "op": "add",
      "path": "performance.instrument_conditions_v84",
      "note": "新增 instrument_conditions_v84（V10）；V10 不在 void 集合内（V-C 阻断 B3 的闭合）",
      "value": [
        {
          "id": "V10",
          "kind": "instrument",
          "condition": "某轮 C 臂 slow_rate > 0.35",
          "effect": "该轮 instrument_limited；concurrency_x1 与 soak 同时 NOT_PROVEN(NP-INSTRUMENT)",
          "not_triggered_by": "仅 F 臂 > 0.35 而 C 臂 <= 0.35 时不触发，只能由 slow_rate 三段梯判 FAIL 或 NP-TAIL",
          "ordering": "在阶段 B 的 B4 之后求值（B5）",
          "not_void": "本条件不是 void，不得据此重跑"
        }
      ]
    },
    {
      "op": "add",
      "path": "performance.preregistration_v84",
      "note": "新增 preregistration_v84（内容寻址锚 + 逐腿 ledger + 自哈希豁免 + 双实现）",
      "value": {
        "normative_sources": [
          "criteria.json",
          "thresholds.json",
          "protocol.md",
          "gate0.md",
          "adversarial.md",
          "freeze.txt"
        ],
        "rule_1_single_source": "阈值/样本量/统计量/判定函数的定义只允许出现在六个规范文件；checks/thresholds.json 是 thresholds.json 的逐字节副本（sha256 相等），只是加载入口、不是第七个规范来源",
        "rule_2a_scope": "扫描全部文件；白名单仅六个规范文件 + checks/thresholds.json（字节相同）+ legs/*/raw.jsonl + legs/*/soak/raw.jsonl + legs/*/metrics.json + legs/*/summary.json + legs/*/soak/summary.json + legs/perf-results.json + legs/invariants.json + legs/environment.json",
        "rule_2b_structural": "对 thresholds 里每个『名 -> 值』做全局唯一性检查；任何文件（含 checks/** 与报告类）为同名阈值给出不同数值 => FAIL",
        "rule_2c_no_prose_thresholds": "任何文件（无白名单例外）不得新定义阈值名或用散文重新解释既有阈值；扫描『阈值/门槛/上限/下限 + 数字』与『^[a-z0-9_]+_(floor|ceiling|upper|lower|alpha|ratio|max|min|pp)$ = 数字』两种模式",
        "rule_3a_leg_stamp": "每条腿开测时写入 leg.txt 与 meta.json：criteria_sha256、criteria_commit、freeze_tree、protocol_sha256、freeze_tag_object（或 absent）；五条恒定，不符 => V12",
        "rule_3b_leg_ledger": "每条腿结束后、下一条腿开测前，向 legs/LEDGER.jsonl 追加一行并 commit（只改该文件，message 匹配 rule_8）。该行必须含 leg_id、start_utc、end_utc、raw_sha256（该腿 raw.jsonl 的 sha256）与 soak_raw_sha256（若存在）。断言：每 leg_id 唯一 commit、committer_time ∈ [该腿 end_utc, 下一腿 start_utc)、ledger start_utc 严格单调、raw_sha256 与实测一致；禁止一次 commit 覆盖多条腿；最后一腿的时间窗右端取 campaign 收尾 commit 的 committer time",
        "rule_3b_feasibility": "R83 实测腿间隔中位 2.0 s；单文件 append + commit 远低于该窗口；commit 失败 => V12 重跑，不得事后补提交；包装器必须在 commit 返回后才开始下一腿的 start_utc",
        "rule_3c_third_party_anchor": "可选：指向 freeze_commit 的 annotated tag（比对 tag 对象 sha）或远端 CI run id；都不可得时 freeze.txt 写 third_party_anchor=absent，报告首页复述（披露，不判 FAIL）",
        "rule_4_ancestry": "git merge-base --is-ancestor <freeze_commit> <evidence_head> 必须成立；追加证据 commit 不影响本断言",
        "rule_5_time_order": "min(start_utc) >= freeze_commit committer time + 1 s（严格大于，避免秒级时间戳下的 <1 s 假通过）；freeze.txt.frozen_at_utc <= min(start_utc)；差值 < 5 s 时报告写出实际值",
        "rule_6_analysis": "两个独立实现：checks/check.py（主）与 checks/second_impl.py（冻结在 freeze.txt 的 sha256，只实现 4 阶段与记录分类）。有 CI 的门差异 > CI 宽度/10 => NP-EFFICACY；无 CI 的门相对差 > 1e-6 或 Fisher p 落在 alpha 两侧不同侧 => NP-EFFICACY；两个实现的标签不一致 => checker 报错（不得择一采信）",
        "rule_7_anchor_immutability": "5 个内容文件（criteria.json/thresholds.json/protocol.md/gate0.md/adversarial.md）的 sha256 必须与 freeze.txt 一致；ancestry 必须成立；若 tag 存在其对象 sha 必须恒定；任一不成立 => 该腿 void 且该轮不得 PASS。不得以远端分支 tip 变化作为 void 条件",
        "rule_8_commit_message": "每腿：^r84-leg: leg_id=(?P<leg>[a-z0-9-]+) scenario=(?P<sc>[A-Za-z0-9._-]+) arm=(?P<arm>[ACF]) round=(?P<r>[12]) index=(?P<i>[1-4]) criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40})$；收尾：^r84-campaign: criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40}) legs=(?P<n>[0-9]+)$",
        "anchor_must_not_block_evidence": "向 r84 工作分支追加/推送每腿证据 commit 不得使任何锚失效；锚只认内容哈希与不可前进的 tag 对象",
        "freeze_txt_self_hash_exemption": "freeze.txt 不能包含自身 sha256。G1 只比对 5 个内容文件；freeze.txt 的完整性由 git rev-parse <freeze_commit>:freeze.txt 的 blob sha 与可选 annotated tag 对象 sha 共同承担",
        "freeze_txt_two_sections": "freeze.txt 必须分两段：『判据冻结』（5 个内容文件的 sha256/lines/bytes + freeze_commit）与『证据提交』（evidence_head 与逐腿 commit 链，允许在冻结后追加）。rule_7 只对前一段求值"
      }
    },
    {
      "op": "add",
      "path": "performance.thresholds",
      "note": "新增 performance.thresholds（40 项）；checks/thresholds.json 必须是本对象的逐字节副本",
      "value": {
        "x1_throughput_floor": 0.9,
        "x1_ci_lower": 0.8,
        "x1_p95_ceiling": 1.1,
        "x1_p95_ci_upper": 1.35,
        "x1_p95_hard_fail": 1.3,
        "x1_p50_ceiling": 1.1,
        "x1_p50_ci_upper": 1.2,
        "x1_slow_rate_ratio": 1.2,
        "x1_slow_rate_fail": 1.5,
        "x1_slow_rate_alpha": 0.01,
        "soak_decay_floor": 0.9,
        "soak_fc_floor": 0.9,
        "b1_tm10_ceiling": 1.1,
        "b1_ci_upper": 1.2,
        "b1_p50_ceiling": 1.1,
        "b1_p50_ci_upper": 1.2,
        "b1_p75_ceiling": 1.1,
        "b1_p50_hard_fail": 1.3,
        "b1_tail_delta_pp": 5.0,
        "b1_tail_alpha": 0.05,
        "b1_tail_absolute_ms": 4.0,
        "gate0_repeat": 0.1,
        "gate0_stall": 0.35,
        "gate0_idle_gap_max_seconds": 5.0,
        "x1s_clients": 8,
        "x1s_timed_requests_per_leg": 3200,
        "x1s_timed_blocks_per_leg": 16,
        "x1s_records_per_leg": 4000,
        "x1s_legs_per_arm_per_round": 4,
        "b1_samples_per_leg": 60,
        "b1_legs_per_arm_per_round": 4,
        "f1_l1_tm_ratio": 1.1,
        "f1_l1_ci_upper": 1.2,
        "h1_tm_ratio": 1.1,
        "h1_ci_upper": 1.25,
        "w1_platform_ratio": 1.1,
        "w1_platform_ci_upper": 1.3,
        "w1_total_ratio": 1.15,
        "retention_floor": 0.9,
        "retention_band": 0.1
      }
    },
    {
      "op": "add",
      "path": "performance.conclusion_ceiling_display",
      "note": "新增 conclusion_ceiling_display（6 条 CC + 规范化 + 无分隔符拼接 + 块哈希 1,335 B + 固定报告文件名）",
      "value": {
        "version": "r84-cc-v4",
        "normalization": "把连续空白（含换行）折叠为单个空格 -> strip -> 末尾追加一个 LF；UTF-8",
        "concat": "6 段 norm(text) 按 CC-1..CC-6 顺序直接连接，不加任何分隔符",
        "block_sha256": "0c35cbd98c2d79cdfdbbacb9b6cda00e434a9ce4667b3abd1027c6f50071873d",
        "block_bytes": 1335,
        "first_screen_max_lines": 120,
        "begin_marker": "<!-- r84-conclusion-ceiling:begin -->",
        "end_marker": "<!-- r84-conclusion-ceiling:end -->",
        "report_filename": "<evidence_dir>/round-r84-verdict.md",
        "gate_ceiling_refs": {
          "concurrency_x1": [
            "CC-1",
            "CC-2",
            "CC-4",
            "CC-5"
          ],
          "soak": [
            "CC-5",
            "CC-6"
          ],
          "non_inferiority_latency": [
            "CC-3",
            "CC-6"
          ]
        },
        "items": [
          {
            "id": "CC-1",
            "text": "能证明：当 X1 判 PASS 时，可断言「不存在 ≥13.3% 的吞吐退化」（误判概率 ≤5%）。13.3% 是线性近似；精确蒙特卡洛边界为 12.94%，对外只用更保守的 13.3%。",
            "normalized_sha256": "1d3601f40af995d70344deb56d51e15d7156dab70144e27937e150c771a2f0d3"
          },
          {
            "id": "CC-2",
            "text": "不能证明：不存在 ≥10% 的吞吐退化。真实 10% 退化仍有 25.0% 概率被判 PASS（参数化蒙特卡洛 24.45%，非参数腿级 bootstrap 25.00%）；10%–13.3% 是判据的分辨盲区。",
            "normalized_sha256": "07320b41de1ba67aea91ee0dc927cec5f7e071db057c0f0e4310d04aa125ecbc"
          },
          {
            "id": "CC-3",
            "text": "不能证明：不存在 10%–17.6% 的尾延迟（p95）退化；不能证明 p99 级尾部无回归（p99 只报告）。p95 的 PASS≤5% 边界为 15.2%–15.4%。",
            "normalized_sha256": "633523f7227e6f03377372348bec37c24f33f87a1151bd902843c84808f69395"
          },
          {
            "id": "CC-4",
            "text": "不能证明：任何容量、SLA、并发扩展性结论。c1/c4/c16 全部只报告，且本仪器在 500 rps 配额下的计时占空比为 7.8%–10.2%（含预热 10.6%–12.4%；16 个 84–397 ms 的突发，块间 1.2 s），不是连续窗口。",
            "normalized_sha256": "72511052eafa05b64a8667aa2eabe8fddd5a578b40bfaf78b1b178000477288a"
          },
          {
            "id": "CC-5",
            "text": "若 Gate 0-X1 或 V10 判仪器不合格，X1 与 soak 只能判 NOT_PROVEN(instrument)，本轮不产生任何 X1/soak 结论；此时不得引用任一门的 PASS 作为合入依据。",
            "normalized_sha256": "d524095cfac9e52162fcad5eebf33087792d0a30ff882ab3a79385ccf446f3f0"
          },
          {
            "id": "CC-6",
            "text": "不能证明：系统整体不衰减。soak 只对 F 臂的绝对衰减 ≥0.90 作断言（三个口径都必须满足），且该门在 R83 观测值附近本身约有 55%–66% 概率因窗口噪声判 FAIL；B1 的 PASS 不能排除 11.03% 的延迟退化；slow_rate 比落在 (1.20,1.50] 时无结论。",
            "normalized_sha256": "519afc88c06c64666fa5293e9aaf6026a568c4e5b834474386ce54bf3aa88e91"
          }
        ]
      }
    },
    {
      "op": "replace",
      "path": "performance.verdict_rules.NOT_PROVEN",
      "note": "删去 R83 的协调者批准通道（V-C 阻断 B6 的第一处）",
      "value": "点估计通过但 CI 上界超阈值（功效不足）；或 merged 一致性不成立；或尾部统计量落在无结论带；或仪器不合格/采集缺失；或从未开跑。NOT_PROVEN 不得表述为 PASS，**r84 中一律不得合入**（R83 的『仅协调者显式批准才可合入』通道在 r84 不适用，且由 verdict.merge_policy_override_v84 在 round 层一并封住）。"
    },
    {
      "op": "replace",
      "path": "performance.verdict_rules.NOT_PROVEN_triggers",
      "note": "把 8 类触发器逐条绑定到 6 个 ID（V-C 阻断 B2）；删掉裸 not_run",
      "value": [
        "任一硬门槛的 CI 上界超阈值而点估计通过 => NOT_PROVEN(NP-EFFICACY)",
        "同一 (scenario, arm, round) 槽位作废达到重跑上限 2 次 => NOT_PROVEN(NP-VOID)",
        "retention 因 (A - C) < 0 不可评估 => NOT_PROVEN(NP-EFFICACY)（分母为负，retained 无定义）",
        "关键指标采集缺失（W1 的 query_ms、SOAK 的分块吞吐、X1 的 qps、X1S 的 duration_ns）=> NOT_PROVEN(NP-INSTRUMENT)",
        "performance 从未开跑（construction probe 失败或 R83 意义的 Gate 0 未全 PASS）=> NOT_PROVEN(NP-NOT-RUN)，reason 双写 {construction_failed, not_run}",
        "Gate 0-X1 不合格或 V10 成立 => NOT_PROVEN(NP-INSTRUMENT)（X1 与 soak 同时）",
        "slow_rate 比 > 1.20（含 > 1.50 但 p >= 0.01；> 1.50 且 p < 0.01 先由 X1-F5 判 FAIL）或 B1 尾率差 >= +5pp 但 p >= 0.05 => NOT_PROVEN(NP-TAIL)",
        "报告首页不满足 conclusion_ceiling_display => NOT_PROVEN(NP-REPORTING)（不覆盖已成立的 FAIL）"
      ]
    },
    {
      "op": "add",
      "path": "performance.verdict_rules_addendum_v84",
      "note": "新增 addendum（void 并集声明 + 合入覆盖说明 + carry-over 前提）；本对象与 §4.5 的 JSON 块逐字相同",
      "value": {
        "NOT_PROVEN_triggers_add": [
          "X1S 的 Gate 0-X1 判 instrument_limited 或 V10 成立 ⇒ concurrency_x1 与 soak 同时记 NOT_PROVEN(NP-INSTRUMENT)",
          "X1S 任一条腿槽位作废耗尽 ⇒ 该门 NOT_PROVEN(NP-VOID)（V11/V12 走 retest_rule）",
          "performance 从未开跑（construction probe 失败或 R83 意义的 Gate 0 未全 PASS）⇒ NOT_PROVEN(NP-NOT-RUN)，reason 双写 {construction_failed, not_run}",
          "判据要求的字段/文件不可得（采集缺失）⇒ NOT_PROVEN(NP-INSTRUMENT)",
          "报告首页缺少 conclusion_ceiling_display 的 6 项或块哈希不符 ⇒ 整份报告 NOT_PROVEN(NP-REPORTING)；若计算判决为 FAIL 则仍记 FAIL"
        ],
        "retest_rule_addendum": "r84 的 void 条件集合 = performance.void_conditions（R83 的 9 条，逐字不动）∪ performance.void_conditions_v84（V11、V12）。retest_rule 原文的『补跑只用于 performance.void_conditions 列出的条件』按本并集解释：V11/V12 可重跑，索引在各自数组内为 [0]/[1]。V10 在 performance.instrument_conditions_v84，**不是 void**，不得据此重跑；命中 V10 只产生 NOT_PROVEN(NP-INSTRUMENT)。补跑必须同参数、同顺序、新栈新卷；作废腿原始数据全部保留。",
        "merge_policy_override": "r84 中任何 NOT_PROVEN 一律不得合入（覆盖 R83 verdict_rules.NOT_PROVEN 与 verdict.round_rules[6] 的协调者批准通道；细则见 verdict.merge_policy_override_v84）。",
        "carry_over_precondition": "retention / write_w1 / non_inferiority_h1 / F1 / L1 允许沿用 R83 实测，但必须同时满足：平台 base/cand 与 worker base/cand 四个 sha256 与 R83 完全一致、fixture sha256 一致、宿主 uname 一致。任一不一致 ⇒ 该门必须在 r84 重测（完整版），不得沿用。",
        "carry_over_disclosure": "沿用项在报告里必须写 carried over from R83, criteria unchanged, binaries identical，并列出四个 sha256；不得与 r84 新测项混在同一张『本轮结果』表里。",
        "binary_identity_protocol": "构建时固定 GOFLAGS=-trimpath、-buildvcs=false、CGO_ENABLED=0、同一 go 工具链版本，并记录 go version -m <binary> 的 path/main.version/vcs.revision/vcs.modified。四个 sha256 的比对是沿用的唯一开关；go version -m 只作血缘披露，**不得**用它替代 sha256 相等。若重建后 sha256 不同（Go 二进制嵌入构建路径与 VCS 元数据，跨目录重建通常不同），处置唯一：走完整版重测，不得以『源码相同』为由沿用。"
      }
    },
    {
      "op": "replace",
      "path": "performance.scenario_sample_size_note",
      "note": "补 r84 的样本量说明（P48 继续解析）",
      "value": "本轮样本量在冻结时写死（R82 的同一组数字从未执行，故 R83 对 X1 每级请求数做了冻结前修正：100 → 50）。理由：R59/R62 记录 100 请求/级在候选更快时耗尽默认 500 rps 令牌桶（R62 Gate 0 见 13×429 + 3×quota_exceeded），会让该档失去可比性；50/级是 R64/R65 已验证可用的取值。这是**冻结前的本地决定**，不是测量后调整。r84 追加：X1 的门由 X1S.c8-sustained 承担（8×500、16 个计时块），X1L.ladder 只报告；B1 由 2 腿 × 20 上调到 4 腿 × 60（阈值不变，只收紧方差）。"
    },
    {
      "op": "replace",
      "path": "verdict.round_rules[6]",
      "note": "删去 round 层的协调者批准通道（V-C 阻断 B6 的第二处；P07 继续解析，且 clause 镜像要求的 token 保留）",
      "value": "**round = NOT_PROVEN（reason = correctness_unverified）当 correctness = UNVERIFIED 且 performance = PASS**。这条与第 3 条并列覆盖「performance 已过但 correctness 未证」的格子；两者的区别只在 reason 字段（`performance_not_proven` vs `correctness_unverified`）。**round = NOT_PROVEN 不得合入**：r84 中**不存在任何批准通道**（R83 原文里关于「协调者批准」的措辞由 `verdict.merge_policy_override_v84` 覆盖），且任何 NOT_PROVEN 一律不得汇总为 PASS。"
    },
    {
      "op": "add",
      "path": "verdict.merge_policy_override_v84",
      "note": "新增 round 层覆盖与优先级声明（V-C 阻断 B6 的第三处；v5 报告项 E4 改为对象 + superseded_paths 白名单）。不改动 clauses.pinned[25]（G03B-SC17）所钉的 self_consistency.checked 条目，以免破坏 R83 的哈希钉；被覆盖的是 id=SC-21 的 ruling，由本字段在合入通道上取代",
      "value": {
        "priority": "本字段 > verdict.round_rules[*] > performance.verdict_rules.* > 其它字段 > 报告散文。",
        "policy": "r84 中任何 NOT_PROVEN 一律不得合入；任何残留的『协调者批准即可合入』读法都被本条覆盖。",
        "superseded_paths": [
          "self_consistency.checked[18].ruling"
        ],
        "whitelist_rule": "superseded_paths 是唯一白名单：checker 必须逐路径读取它（不得在源码中硬编码路径）。criteria.json 中任何『NOT_PROVEN ... 可合入』的肯定表述若落在白名单之外 => NP-REPORTING（报告不合规）+ checker 错误。白名单内的条目只就合入通道被本条取代，其余内容（含 reason 双写与落点）不变。",
        "checker_consumers": "G4 与报告检查必须读本对象的 superseded_paths；A19 断言残留措辞的路径集合与白名单逐项相等。"
      }
    }
  ],
  "post_merge_assertions": [
    {
      "id": "A01",
      "desc": "合并结果可 json 往返，且顺序应用 == 独立解析应用",
      "check": "json.loads(json.dumps(root, ensure_ascii=False)) == root and apply_seq(r83, OPS) == apply_indep(r83, OPS)"
    },
    {
      "id": "A02",
      "desc": "applies_to 每项在 rule_dispatch 中恰有一条映射，且规则名属于已定义集合",
      "check": "set(root['performance']['gates']['non_inferiority_latency']['rule_dispatch']) == set(root['performance']['gates']['non_inferiority_latency']['applies_to']) and set(root['performance']['gates']['non_inferiority_latency']['rule_dispatch'].values()) == {'rule_f1_l1','rule_b1'}"
    },
    {
      "id": "A03",
      "desc": "performance.thresholds 与冻结的字面量表（附录 C 的 thresholds 块 = thresholds.json）逐项相等；比较对象是内联字面量，不得从合并树回填（v6 报告项 R5）",
      "check": "root['performance']['thresholds'] == {'x1_throughput_floor': 0.9, 'x1_ci_lower': 0.8, 'x1_p95_ceiling': 1.1, 'x1_p95_ci_upper': 1.35, 'x1_p95_hard_fail': 1.3, 'x1_p50_ceiling': 1.1, 'x1_p50_ci_upper': 1.2, 'x1_slow_rate_ratio': 1.2, 'x1_slow_rate_fail': 1.5, 'x1_slow_rate_alpha': 0.01, 'soak_decay_floor': 0.9, 'soak_fc_floor': 0.9, 'b1_tm10_ceiling': 1.1, 'b1_ci_upper': 1.2, 'b1_p50_ceiling': 1.1, 'b1_p50_ci_upper': 1.2, 'b1_p75_ceiling': 1.1, 'b1_p50_hard_fail': 1.3, 'b1_tail_delta_pp': 5.0, 'b1_tail_alpha': 0.05, 'b1_tail_absolute_ms': 4.0, 'gate0_repeat': 0.1, 'gate0_stall': 0.35, 'gate0_idle_gap_max_seconds': 5.0, 'x1s_clients': 8, 'x1s_timed_requests_per_leg': 3200, 'x1s_timed_blocks_per_leg': 16, 'x1s_records_per_leg': 4000, 'x1s_legs_per_arm_per_round': 4, 'b1_samples_per_leg': 60, 'b1_legs_per_arm_per_round': 4, 'f1_l1_tm_ratio': 1.1, 'f1_l1_ci_upper': 1.2, 'h1_tm_ratio': 1.1, 'h1_ci_upper': 1.25, 'w1_platform_ratio': 1.1, 'w1_platform_ci_upper': 1.3, 'w1_total_ratio': 1.15, 'retention_floor': 0.9, 'retention_band': 0.1} and root['performance']['thresholds'] == THRESHOLDS_JSON"
    },
    {
      "id": "A04",
      "desc": "CC 块：6 段 norm 无分隔符连接 = 1,335 B 且 sha256 = block_sha256；逐项 normalized_sha256 匹配",
      "check": "len(b''.join(norm(i['text']) for i in root['performance']['conclusion_ceiling_display']['items'])) == root['performance']['conclusion_ceiling_display']['block_bytes'] == 1335 and hashlib.sha256(b''.join(norm(i['text']) for i in root['performance']['conclusion_ceiling_display']['items'])).hexdigest() == root['performance']['conclusion_ceiling_display']['block_sha256'] and all(hashlib.sha256(norm(i['text'])).hexdigest() == i['normalized_sha256'] for i in root['performance']['conclusion_ceiling_display']['items'])"
    },
    {
      "id": "A05",
      "desc": "percentile 只有一份文本（statistics 与 statistics_v84 逐字相同）",
      "check": "root['performance']['statistics']['percentile'] == root['performance']['statistics_v84']['percentile_definition']"
    },
    {
      "id": "A06",
      "desc": "nearest-rank 只出现 1 次，且位于 statistics_v84.legacy_mode_note",
      "check": "json.dumps(root, ensure_ascii=False).count('nearest-rank') == 1 and paths_with(root, 'nearest-rank') == ['performance.statistics_v84.legacy_mode_note']"
    },
    {
      "id": "A07",
      "desc": "三组条件的长度：void 9 / void_v84 2 / instrument 1",
      "check": "len(root['performance']['void_conditions']) == 9 and len(root['performance']['void_conditions_v84']) == 2 and len(root['performance']['instrument_conditions_v84']) == 1"
    },
    {
      "id": "A08",
      "desc": "V11/V12 与 V10 的 id 不相交，且 V10 带 kind=instrument、不在 void 里",
      "check": "not ({d['id'] for d in root['performance']['void_conditions_v84']} & {d['id'] for d in root['performance']['instrument_conditions_v84']}) and root['performance']['instrument_conditions_v84'][0]['kind'] == 'instrument' and root['performance']['instrument_conditions_v84'][0]['id'] == 'V10'"
    },
    {
      "id": "A09",
      "desc": "soak.pass_function 与 R83 逐字相同（clauses.pinned[8] 的哈希钉）",
      "check": "hashlib.sha256(root['performance']['gates']['soak']['pass_function'].encode()).hexdigest() == hashlib.sha256(r83['performance']['gates']['soak']['pass_function'].encode()).hexdigest()"
    },
    {
      "id": "A10",
      "desc": "soak.driver 与 R83 逐字相同",
      "check": "root['performance']['gates']['soak']['driver'] == r83['performance']['gates']['soak']['driver']"
    },
    {
      "id": "A11",
      "desc": "verdict_rules.retest_rule 与 R83 逐字相同",
      "check": "root['performance']['verdict_rules']['retest_rule'] == r83['performance']['verdict_rules']['retest_rule']"
    },
    {
      "id": "A12",
      "desc": "fail_conditions 与 void_conditions 与 R83 逐字相同",
      "check": "root['performance']['fail_conditions'] == r83['performance']['fail_conditions'] and root['performance']['void_conditions'] == r83['performance']['void_conditions']"
    },
    {
      "id": "A13",
      "desc": "addendum 声明 void 并集、V10 非 void、可重跑语义",
      "check": "'void_conditions_v84' in root['performance']['verdict_rules_addendum_v84']['retest_rule_addendum'] and '不是 void' in root['performance']['verdict_rules_addendum_v84']['retest_rule_addendum'] and 'V10' in root['performance']['verdict_rules_addendum_v84']['retest_rule_addendum']"
    },
    {
      "id": "A14",
      "desc": "round_rules[6] 已删批准通道，且保留 clause 镜像要求的 token",
      "check": "'只有协调者显式批准' not in root['verdict']['round_rules'][6] and '不得合入' in root['verdict']['round_rules'][6] and 'correctness_unverified' in root['verdict']['round_rules'][6] and 'UNVERIFIED' in root['verdict']['round_rules'][6]"
    },
    {
      "id": "A15",
      "desc": "B1 样本量在三处一致：scenarios[3]=60、sample_sizes.B1=60、sample_count_check 提到 60",
      "check": "root['performance']['scenarios'][3]['timed_samples_per_leg'] == 60 and root['revision_4']['numeric_authority']['sample_sizes']['B1_timed_per_leg'] == 60 and '60' in root['performance']['statistics']['sample_count_check']"
    },
    {
      "id": "A16",
      "desc": "revision_3 的 sample_sizes 被显式声明为历史值（唯一权威 = revision_4）",
      "check": "root['revision_3']['numeric_authority']['sample_sizes_superseded_by'].startswith('revision_4')"
    },
    {
      "id": "A17",
      "desc": "threshold_manifest 的 59 条 path 全部可解析（零悬空）",
      "check": "len(root['performance']['threshold_manifest']) == 59 and all(safe_resolve(e['path']) is not NOTFOUND for e in root['performance']['threshold_manifest'])"
    },
    {
      "id": "A18",
      "desc": "merge_policy_override_v84 是对象形态、声明优先级、且 superseded_paths 恰为 SC-21 的 ruling 路径（v5，报告项 E4）",
      "check": "root['verdict']['merge_policy_override_v84']['priority'].startswith('本字段 > verdict.round_rules') and root['verdict']['merge_policy_override_v84']['superseded_paths'] == ['self_consistency.checked[18].ruling']"
    },
    {
      "id": "A19",
      "desc": "'只有协调者显式批准' 在合并产物中的残留路径集合与 superseded_paths 白名单逐项相等（机检豁免清单，v5 报告项 E4）",
      "check": "paths_with(root, '只有协调者显式批准') == root['verdict']['merge_policy_override_v84']['superseded_paths']"
    },
    {
      "id": "A20",
      "desc": "三个门都保留 R83 的键（P27..P41 不再悬空）",
      "check": "all(k in root['performance']['gates']['concurrency_x1'] for k in ('level','rule','note','pass_function')) and all(k in root['performance']['gates']['soak'] for k in ('rule','driver','pass_function','pacing_rule')) and all(k in root['performance']['gates']['non_inferiority_latency'] for k in ('applies_to','rule','per_round','pass_function'))"
    },
    {
      "id": "A21",
      "desc": "6 个 NP ID 齐全、优先序唯一（有序列表逐项相等，顺序敏感），三门闭集与 reason_priority 的过滤子序列同源，且 soak 闭集不含 NP-REPORTING/NP-TAIL/NP-EFFICACY",
      "check": "root['performance']['statistics_v84']['reason_priority'] == ['NP-REPORTING','NP-VOID','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-EFFICACY'] and root['performance']['statistics_v84']['gate_reason_closure']['concurrency_x1'] == [x for x in root['performance']['statistics_v84']['reason_priority'] if x in {'NP-VOID','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-EFFICACY'}] and root['performance']['statistics_v84']['gate_reason_closure']['non_inferiority_latency'] == [x for x in root['performance']['statistics_v84']['reason_priority'] if x in {'NP-VOID','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-EFFICACY'}] and root['performance']['statistics_v84']['gate_reason_closure']['soak'] == [x for x in root['performance']['statistics_v84']['reason_priority'] if x in {'NP-VOID','NP-INSTRUMENT','NP-NOT-RUN'}]"
    },
    {
      "id": "A22",
      "desc": "三门（concurrency_x1 / soak / non_inferiority_latency）的门对象 not_proven_reasons 与 gate_reason_closure 逐项一致（同一闭集，无第二处定义冲突；v5 修 P1：v4 为恒真式且两门缺字段）",
      "check": "all(sorted(root['performance']['gates'][g]['not_proven_reasons']) == sorted(root['performance']['statistics_v84']['gate_reason_closure'][g]) for g in ('concurrency_x1','soak','non_inferiority_latency'))"
    },
    {
      "id": "A23",
      "desc": "op 清单只含 replace/add，计数 26",
      "check": "len(OPS) == 26 and all(o['op'] in ('replace','add') for o in OPS)"
    },
    {
      "id": "A24",
      "desc": "阈值清单 40 项，且 0.90/0.80/1.10/1.35/1.30/1.20/1.50 一个不改",
      "check": "root['performance']['thresholds']['x1_throughput_floor'] == 0.90 and root['performance']['thresholds']['x1_ci_lower'] == 0.80 and root['performance']['thresholds']['x1_p95_ceiling'] == 1.10 and root['performance']['thresholds']['x1_p95_ci_upper'] == 1.35 and root['performance']['thresholds']['x1_p95_hard_fail'] == 1.30 and root['performance']['thresholds']['x1_slow_rate_ratio'] == 1.20 and root['performance']['thresholds']['x1_slow_rate_fail'] == 1.50 and len(root['performance']['thresholds']) == 40"
    }
  ],
  "assertion_eval_contract": "每条 check 是一个 Python 表达式，在 globals={__builtins__:{}, json, hashlib, re, norm, root, r83, thr, THRESHOLDS_JSON, NOTFOUND, OPS, apply_seq, apply_indep, paths_with, resolve, safe_resolve, set, len, all, sorted, sum} 下求值，必须为 True；任何表达式抛异常（含 KeyError/NameError）一律按 False 处理。norm(t) = 折叠连续空白 + strip + 追加一个 LF（UTF-8）。THRESHOLDS_JSON 只有一个合法来源：随本文档一同冻结的字面量表——附录 C 的 thresholds 块（等价于 thresholds.json 的 'thresholds' 键，40 项）。**禁止从合并后的 root 取值**（例如 root['performance']['thresholds']）：那会让 A03 退化成 x == x 的恒真式。合法实现只有两种：加载文档时取附录 C 的块；或从 R83 criteria.json + 本清单的 26 个 op 重放（重放结果必须与该字面量表逐项相等，A01/A23 保证 op 序列不变）。任何从 root 取值或从合并树回填的实现都违反本契约，checker 必须报错；NOTFOUND = safe_resolve 的缺失哨兵；resolve(path)/safe_resolve(path) 绑定到合并后的 root（单参数，A17 的用法）。"
}
```
