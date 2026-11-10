# r84 rev13 判据修订包设计 —— 独立验证报告

- 验证对象：`/Users/kk/code/peri-loom/.peri/plans/r84-rev13-criteria-amendments-design.md`
  （1,694 行 / 116,073 B / sha256 `8dfeac6cf382e65615ecb606afee24f0ef7c1ae8b6e30cb5fcc4b4615cc307f4`）
- 验证现场：`/private/tmp/r84-construction/wt` @ `21259d91c4ca644ed5756185269dc66e9aa5d7bd`
- 性质：**只读静态核验 + 独立复算**。未启动栈、未跑性能、未改任何被检文件；scratch 只写
  `/private/tmp/r84-rev13-design-verify/`。
- 工具链：Python 3.14.7（`PYTHONDONTWRITEBYTECODE=1 python3 -B`，cwd 恒在 scratch）、`shasum -a 256`、
  纯 Python 统计（无 numpy/scipy/pytest）。

---

## 0. 判决摘要

```
DESIGN_VERDICT: FAIL
BLOCKERS: 5
ITEMS: 18
RELAXATIONS_FOUND: 2（均为设计自己标注、需 ratify 的语义放宽；未发现任何隐藏放宽）
READY_TO_IMPLEMENT: no
```

一句话：设计的**方向正确、边界意识强、七组复算大体可复现**（E1/E2/E3、B1 逐腿 tm10、运行点、审计动作集
全部逐位对上），但有五处**结构上不可实现或必然误判**的硬缺陷，其中三处会让新门在真实证据上直接判错
（X1L/X1S 共 20 条腿的期望 span 缺项、B1 全部 16 条腿的样本数/块数校验、G6.17 全部路径触达），
一处让新门无法在"不破坏 A1 锚"的前提下落地，一处让新门抓不到它自己声称要抓的 G5.7 缺陷。
这些都不是措辞问题。

---

## 1. BLOCKERS

### B-1 NP-FRAME 无法在不破坏 A1 前缀锚的前提下注册（严重度：高）

**证据**

1. 设计 §2.4.3 要求"把 `NP_FRAME` 加入 `statistics_v84.reason_priority` 的最小元序列"；
   §4.6 又写"`performance.fail_conditions`、`not_proven_reasons` 的成员集（只允许**新增**
   `NP-FRAME` 一个成员）"。
2. 这些字段**全部位于 A1 冻结前缀内**（`criteria.json` 前 424,455 B）：

```
$ python3 -B -c "... 统计各 token 在 criteria.json 中的字节偏移 ..."
"reason_priority"       count=1 offsets=[111645]   all_below_424455=True
"gate_reason_closure"   count=1 offsets=[111968]   all_below_424455=True
"not_proven_reasons"    count=5 offsets=[83910, 87144, 91649, 94304, 110894] all_below_424455=True
"statistics_v84"        count=1 offsets=[109065]   all_below_424455=True
```

3. 冻结 checker 对这套词表有**三条硬约束**，任何一条都足以让新门不可用：
   - `check.py:2794` `if ok_closure and priority == list(NP_IDS)` —— `reason_priority` 必须**逐项等于**
     `check.py` 的 `NP_IDS` 常量（`check.py:122`，8 个 id）。把 `NP-FRAME` 加进 `NP_IDS` 而不加进
     `reason_priority` ⇒ **G4.3 FAIL**；加进 `reason_priority` ⇒ **A1 破坏**。
   - `check.py:2788-2793` `derived == closure` 且每门 `gates[g]["not_proven_reasons"]` 排序后等于
     closure ⇒ 新增 id 必须同时出现在 `gate_reason_closure` 与门对象里，二者都在前缀内。
   - `check.py:5748-5755`
     `outside = [r for r in g["reasons"] if r not in closure]; if outside: raise CheckerError(...)`
     ⇒ 若 `b1_round` 真的返回 `NP-FRAME` 而 closure 未改，**整个 campaign 拿不到任何 label**。
4. 即使只改 `check.py`（不碰 criteria），`aggregate.py` 里有一份**独立复制**的同一套决策程序：
   `aggregate.py:506 reduce_reasons(reasons, priority)` 用 `priority.index(reason)`，
   `NP-FRAME` 不在 `priority` 中会抛 `ValueError`；`aggregate.py:1134 _np_gate()` 的兜底会把
   **全部 7 门置 NOT_PROVEN**（正是 rev12 包复验 ITEM-5 记录的级联）。而 `rule_6` 要求两份实现标签一致。
5. 设计 §4.3 的 `SIZE_KEYS` 守卫明确拒绝非样本量键（`if o["name"] not in SIZE_KEYS: bad.append(...)`），
   所以"用 override 文件声明新 reason"这条路在现有条款下也被自己堵死了。

**为什么阻断**：这不是"实现时顺手加一个分支"，而是**设计的两条硬边界互相矛盾**：
A1（前缀零字节）与 NP-FRAME（必须写进前缀里的词表）不能同时成立。设计全文没有描述任何
"revision_11 → effective view" 的加载层，也没有把这个矛盾登记为冲突或未闭合项。

**最小修复方向**
- 首选：`NP-FRAME` 不进入 reason 词表，`frame=OUT` 直接复用**已在 closure 内**的 `NP-INSTRUMENT`
  （`non_inferiority_latency` 的 closure 已含它，`reason_priority` 也已含它）——语义损失是
  "无法区分出框与仪器故障"，但零前缀改动、零 G4.3 风险、aggregate 自动一致。
- 备选：在 `check.py` + `aggregate.py` 引入显式的 `effective_view`（reason_priority/closure 由
  `revision_11` 合并），并把 G4.3 改为对 effective view 求值；同时必须在 §4.2 明文写"前缀不动、
  词表由 revision_11 扩展"，并给出与 frozen `NP_IDS` 的对照表。此方案需要额外说明"G4.3 的冻结文本
  是否允许这样读"，否则又是一次未披露的判据变更。

---

### B-2 B13-5 的期望 span 表缺 X1L/X1S 两类腿（20/84 必判 FAIL），H1 条目语义错误（严重度：高）

**证据**

1. 设计 B13-5 规定：`H1.content-20mb|json-cursor：query_duration_ms × step 数（由 response_step_count 独立给出）`，
   且"实测 span 数 ≠ 期望值 ⇒ **FAIL**"。
2. 真实 rev12 证据（20 条 H1 样本 × 8 腿）**没有任何 query_duration_ms span**：

```
h1-json-cursor-c-r1-1: response_step_count={1}
                       response_mask_span_count={1}
                       response_mask_span_keys={('baton',)}
```
   全部 84 腿按 (scenario, protocol) 汇总的唯一 span 形状：
```
('H1.content-20mb','json-cursor') -> [(1, ('baton',))]
('B1.batch-20','json-pipeline')   -> [(20, 20×query_duration_ms)]
('F1.select-1','json-pipeline')   -> [(1, ('query_duration_ms',))]
('F1.select-1','protobuf-pipeline')->[(1, ('field-8-fixed64',))]
('L1.list-20','json-pipeline')    -> [(1, ('query_duration_ms',))]
('W1.insert','json-pipeline')     -> [(2, ('last_insert_rowid','query_duration_ms'))]
('X1.concurrency','json-pipeline')-> [(1, ('query_duration_ms',))]
```
3. 冻结 checker 在 revision 10 就**显式修正过这个前提**：

```
check.py:3425-3432（注释原文）
# Cursor frames carry no query_duration_ms: the platform emits per-step metrics only
# for pipeline executes ... Gate 0-REAL measured it: 0 durations on a 8,625-row, 1-step
# cursor reply.  So the duration expectation for a cursor is "none" ...
```
   并据以把 cursor 的 span 规则实现为 `baton`-only（`check.py:6896` 的 `cursor_ok` 用例：
   `response_step_count=1, response_mask_span_keys=["baton"], response_mask_span_count=1`）。
4. **H1 条目语义错误，但目前靠数字巧合通过**：H1 的 `response_step_count` 实测恒为 **1**（一个 cursor
   step 返回 8,625 行），B13-5 的"`query_duration_ms × step 数`"=1，而实际 `span_count`=1（`baton`）。
   G5.12 只比较**计数**（`s["span_count"] == expected_spans(...)`），不比较键类别，所以 1==1 会**通过**；
   一旦 H1 出现多 step（step_count>1），期望值变成 >1 而实测仍是 1 ⇒ 误判 FAIL。它同时与 B13-3 的
   "三者在同一响应字节上相等"矛盾（checker/`second_impl` 对 cursor 只会报 1 个 `baton`，键类别不同）。
5. **真正的硬失败：两类腿有 `payload_probe` 却没有期望值条目**——`X1L.ladder`（4 腿）与
   `X1S.c8-sustained`（16 腿，probe 打的是 `SOAK.c8` 的 `SELECT 1` pipeline，实测
   `('X1.concurrency','json-pipeline') -> 1×query_duration_ms`）。G5.12 对**全部 84 条腿**循环
   （`for leg in legs: p = leg.meta.get("payload_probe") or {}` + `if not p.get("span_ok"): bad`），
   `expected_spans()` 对这两个 scenario 未定义 ⇒ `span_ok` 为假 ⇒ **20/84 条腿 G5.12 FAIL** ⇒
   G5 组 FAIL ⇒ `gate_mapping` 第 (1) 步（`check.py:6122-6130`）⇒ campaign FAIL。

**为什么阻断**：按设计实施，rev13 的 campaign 有一条**结构性不可通过**的腿集（20/84），除非实现者
临场给 B13-5 补条目——那等于绕过冻结条款。H1 部分目前只是潜在误判，但同一张表必须在冻结前改对。

**最小修复方向**：期望 span 表必须**逐 (scenario, protocol) 复制 `payload_probe` 实际打的请求形状**，
并与 `_mask_occurrence_problems` 的闭集一致：
`H1|json-cursor = baton ∈ {0,1}`（duration 期望 0）；`X1L.ladder` 与 `X1S.c8-sustained`（`SOAK.c8`
别名）的 probe 是单条 `SELECT 1` pipeline ⇒ `1 × query_duration_ms`；`W1 = 1×last_insert_rowid +
1×query_duration_ms`（顺序无关）。
同时把"criteria 的 `span_accounting.occurrence_rule.query_duration_ms.cursor = 每个 step 1 个"`
与 rev10 checker 修正之间的矛盾**登记为第 5 条判据冲突**（设计 §6.4 目前只列了 4 条）。

---

### B-3 `m 60→480` 会连带改掉冻结前缀里的 `b1_pacing.schedule.blocks`，而 override 面不覆盖它（严重度：高）

**证据**

1. 设计 S13-1 自己写了"pacing 只改块数……`blocks = 24`"，但同一句又断言
   "冻结字面量（`criteria.json:2422-2461` 中的 60 与 4）**逐字保留**，有效值由
   `checks/effective_sizes.json` 声明……本项是**唯一**被上调的数字"。
   `blocks` 不在 `criteria.json:2422-2461`（阈值行），而在 `performance.b1_pacing.schedule.blocks`，
   其实测字节偏移 `"b1_pacing"`=133,056、`"schedule"`=133,524、`"blocks": 3`=133,546
   —— 全部 < 424,455，即**落在 A1 冻结前缀内**。
2. 冻结 checker 有**三处**直接消费这个冻结值，设计把它们都漏了：
   - `check.py:1636` G2.3：`rule_b1["timed_samples_per_leg"] == 60 and samples_b1 == 60`（**字面 60**）；
   - `check.py:5083-5089` 每腿计时样本数：`want_n = src.derived["timed_samples_per_leg"][leg.key]["value"]`
     ——由 criteria 的 60 派生，480 条腿会**逐腿 FAIL**；
   - `check.py:1337-1352` Gate 0-B1：`want_blocks = int(schedule.get("blocks"))`，
     `if len(observed) != want_blocks - 1: problems.append(...)` ——24 块会产生 23 个停顿，而冻结
     值要求 2 个 ⇒ Gate 0-B1 FAIL；若 Gate 0 仍按 3 块重采，则 Gate 0 与 campaign 的 pacing 不再一致，
     设计没有解释为什么这仍是有效前置条件。
3. 设计 §4.3 写"`src.thr_effective` 只被 **G2.3/G2.14 的样本计数**与 **`_b1_plan_ok`** 读取"——
   上述三处里只有第一处勉强算 G2.3，另外两处都不在清单里；`SIZE_KEYS` 也不含 `blocks`。

**为什么阻断**：按设计实施，rev13 的 16 条 B1 腿会因"计时样本数 480 != 60"逐腿判红，Gate 0-B1 也过不了
（§5.5 把"Gate 0 重采通过"列为冻结前置）。设计"唯一被上调的数字"这句话与它自己的 S13-1 矛盾。

**最小修复方向**：把 `blocks`（或等价的 `timed_samples_per_leg` 派生式）纳入 override 面并写进
`SIZE_KEYS`（`direction=increase`，`frozen=3`、`effective=24`）；同时把 G2.3 的字面 60、每腿样本数
校验、Gate 0-B1 的块数校验全部改为读 effective view，并在 §3.3 的"最终取值"表里显式列出 `blocks`
一行（现在只有"每块样本/块间停顿"两行，`blocks` 缺失）。

---

### B-4 E13-4 的"路径触达集合 == 戳集合"在 rev12 自己的历史上就不成立（85 vs 84）（严重度：高）

**证据**

1. 设计 E13-4：`git log --first-parent --reverse --format=%H -- <rel_ledger>`，
   断言 `set(路径触达提交) == set(本纪元 r84-leg: 提交)`，不等 ⇒ **FAIL**。
2. 实测 rev12 的真实历史：

```
$ git log --first-parent --reverse --format=%H -- \
    docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/legs/LEDGER.jsonl | wc -l
85

$ git log --first-parent --reverse --format='%h %s' -- <同上路径> | awk '{print $1}' | sort | uniq -c
   1 feat(rev12)：落地 r84 rev12 内容包（判据逐字节等于 rev10，Gate 0-REAL 按字节继承 rev10）
  84 r84-leg:
```
   多出来的那一条是**内容包提交** `04ccf49c`，它创建的 `rev12/legs/LEDGER.jsonl` 是 **0 字节**：
```
$ git show 04ccf49c:<path> | wc -l   → 0
$ git show 04ccf49c:<path> | wc -c   → 0
$ git show 9f3576a7:<path> | wc -l   → 1     (第一条腿)
$ git show 4e29faf1:<path> | wc -l   → 2
...  最终 84
```
3. 这条"多余的"提交**不可能消失**：冻结前置 selfcheck 的 S9 要求
   `ledger.is_file()`（`scripts/selfcheck.py:262-263`，`legs/LEDGER.jsonl present` at freeze），
   即 LEDGER **必须在第一条腿之前就作为文件存在**，因此必然有一个非 `r84-leg:` 提交触达该路径。
   ⇒ E13-4 对**任何**遵守 S9 的纪元都恒为真失败。
4. 设计 §2.2.4 的负例 N9/N10 只覆盖"坏提交导致不等"，没有覆盖"合法的前置创建提交导致不等"。

**为什么阻断**：新 G6.17 会在 rev13 第一条腿之前就把整个 campaign 判死（或迫使实现者悄悄放宽成
"包含"——而设计 R-2.2.b 明确写了"**不得**把该断言放宽成「包含」"）。

**最小修复方向**（任选其一，必须在设计里写死）：
- 断言改为 `set(path-touch) \ set(leg_commits) ⊆ {freeze_commit 及其祖先中的内容包/冻结提交}`，
  即允许"LEGEDR 创建提交"这一类**已知非腿提交**，并打印该集合；
- 或断言 `set(leg_commits) ⊆ set(path-touch)` 且 `len(path-touch) - len(leg_commits) <= 1` 并**要求**
  多出的那条提交的 blob 是 0 行（机器可判），即"只允许创建空 LEDGER 的那一条"；
- 或改规则：LEDGER 由第一条腿提交创建（则 S9 必须同步改成"允许不存在"）。

---

### B-5 新 G5.7 门抓不到它自己声称要修的"8 字节长度前缀"缺陷；B13-3 在现有产物上不可判定（严重度：中高）

**证据**

1. 设计把 G5.7 的三重偏离列为要修的对象，其中第 2 条是"多加了 8 字节长度前缀"。负例 N2 断言
   "掩码正确但仍加 8 字节前缀 ⇒ `masked_bytes` 比 harness 多 8 ⇒ 与 `raw.jsonl.response_masked_bytes`（40）
   不符 ⇒ **FAIL**"。
2. 但新增断言集里**没有任何一条比较 probe 的 `masked_bytes`/`masked_sha256` 与 `raw.jsonl` 的同名字段**：
   - B13-2 只要求"记录"六项；
   - B13-4 的三态只看 probe **内部** 3 个样本是否同 sha；
   - G5.12 的代码（§2.1.3）只查 `mask_spec_id`、`consistent`、`comparisons`、`len(distinct_masked)`、
     `span_ok`、`span_count == len(span_keys)`。
3. 现实后果：当响应长度逐样本恒定（F1 protobuf 实测 `response_masked_bytes` 恒 40、`bytes` 恒 40），
   `len(body)` 前缀也恒定 ⇒ 3 个样本的 sha 仍然相同 ⇒ `consistent=True`、`distinct_masked=1` ⇒
   **N2 会 PASS，不会转红**。只有当响应长度随样本变化（如 B1 json 4,947–4,987）时前缀才变化从而被抓到。
4. B13-3 要求 `span_count` 等于 checker 的 `mask_proto_body` 与 `second_impl.masked_sha256_proto` 在
   "**同一响应字节**"上的计数，但 probe 记录里**不保存响应字节**（现有 `payload_probe` 样本只有
   `{status, bytes, masked_sha256}`，设计新增的也只是长度/计数/键），checker 无法对同一份字节重跑掩码器
   ⇒ 该条款没有可实现路径，G5.12 实际上只实现了 B13-5 的期望值检查。
5. 附带事实错误：B13-1/§2.1.3 写 `spec_id = hrana.MASK_SPEC_ID`，但 `MASK_SPEC_ID` 定义在
   `legs/scripts/harness/issue28/runner.py:855`，`hrana.py` 里没有该符号（`hrana.mask_response` 与
   `hrana.WireShapeError` 存在且签名与设计一致，见 `hrana.py:1072`、`:660`）。照抄会 `AttributeError`。

**为什么阻断**：这是"断言 A、负例 B"的错配，且正好落在设计声称要修的缺陷 #2 上——修完之后缺陷仍可存在。
按任务判据"新门无法机器判定"成立。

**最小修复方向**：新增一条**跨产物锚**：`payload_probe.masked_sha256` 必须等于同一 (scenario, protocol)
在 `raw.jsonl` 中出现的唯一 `response_masked_sha256`，且 `masked_bytes` 相等；
（等价地：把 probe 的原始 body 或其 sha256 落盘，让 checker 重跑掩码器以闭合 B13-3）。
另把 `MASK_SPEC_ID` 的导入源改成 `runner`（或 `hrana` 里新增常量——但那会碰 S8 的 harness 逐字节钉）。

---

## 2. ITEMS（非阻断）

> 编号 I-1…I-18。每条给出证据与影响；凡"会让某断言失效但方向 fail-closed / 不改判决"的均列此处。

| # | 标题 | 证据（文件:行 / 复算） | 影响与建议 |
|---|---|---|---|
| I-1 | §1.3(f)/§1.3(e) 的 bootstrap 计数错 | 中断栈 `audit/events.json` 379 条 = `query 368` + `open 1` + **bootstrap 10**（`/v1/reconcile`、`/v1/organizations/create`、`/v1/projects/create`、`/v1/keys/create`、`/v1/databases/create` 各 2）。设计写"bootstrap 8 + 头锚 2"；events.json 里没有"头锚"记录（头锚在独立的 `events.json.head`） | P2 只看测量动作，结论不变；但这是 §1.3"独立复算"里的一个事实性错误，且 §1.3(e) 表里写"bootstrap `/v1/*` 8"同样错。建议改成 10，删掉"头锚" |
| I-2 | `MANIFEST.sha256` 行数表述 | 设计 §1.1 写"73 行"；实际文件 81 行 = 8 行注释 + **73 条数据行**（`awk 'NF && !/^#/'` = 73）。rev12 包复验用同一简写 | 建议写"73 数据行 / 81 行文件"，避免复核者 `wc -l` 对不上 |
| I-3 | §1.3(d) 的 `R_round` 用了非冻结聚合口径 | 设计 1.0721 / 1.1612 = **逐腿 qps 先算再取均值**；冻结 `statistics_v84.ci_method` 是"Σ完成请求 / Σ计时块 wall" ⇒ 1.0820 / 1.1968，与独立 campaign 复核报告 §3.1 的 1.0820/1.1968 一致 | 两者都 ≥0.90，rev12 判决不变；但设计"与 rev12 判决逐位一致"对 R_round 不成立，且 §5.4 要求复核者重算 R_round 会与 checker 对不上。建议改用 Σ/Σ |
| I-4 | §1.3(a) 方差分解的口径 | 设计"var(residual)=0.3066 < mean(s_w²)=0.3925 ⇒ sd_between=0"：0.3066 是 SS/**16**；按它自己写的 df=12 是 0.411 > 0.377。我复算 SS=4.934、mean(s_w²)=0.377、χ²=13.08（df=12，E[χ²₁₂]=12） | χ² 检验支持"sd_between≈0"的结论；但"方差直接比大小"是错的口径。另外设计表里的"逐腿 sd"是**总体 sd**（ddof=0），我复算 sample sd 为 0.8495/0.7364/0.5693/0.2166（比值 √(3/4)=0.866）。建议注明 ddof=0 |
| I-5 | §0.3 "检出 1.20 倍回归的功效 ≈99%" 与自己的表矛盾 | §3.1.3 表 m=480 power@1.20 = **0.965**；用设计自己的公式复算 = 0.965（sd_log=0.048）；用实测 sd_log≈0.1176 折算 = 0.978 | 不改变方向（仍高功效），但摘要里的 99% 应改成 0.965/0.97 |
| I-6 | soak 蒙特卡洛数字不可唯一复现 | 我用"16 腿经验池、E1 pooled/E2 mean-over-legs/E3 12 块等权/R_round=Σ/Σ、δ 乘在 F 臂"的显式模型复算：k=4 δ=1 单轮 **0.489**/两轮 **0.754**（设计 0.439/0.686）；k=8 两轮 **0.593**（设计 0.564）；δ=0.90 检出 **0.724**（设计 0.707） | k=8 与检出率在 ±0.03 内；零效应 k=4 两轮超出容差 0.068，且我的值**更悲观**（保守）。原因是设计未给出足够精确的 MC 配方（池的构成、δ 施加方式、E3 是否块级重采样、R_round 是否模拟）。建议把配方写死并附可复现脚本 |
| I-7 | 引用已作废的诊断产物作论据 | §0.3/§2.4.1 注里"诊断窗口 C 为 32.5（未独立复核，只作记录）"；但 §2.4.5 R-2.4.a(ii) 与 §6.2 攻击 1(ii) 把它当作三条反证之一，并要求"必须写进 `frame_spec.json`" | 该 32.5 出自已被独立复核判 FAIL、降级为"不可复现"的 B1 剂量诊断。**不得作为证据**。建议删掉 (ii)，保留 (i) 双侧带与 (iii) 只看控制臂两条（它们可独立验证） |
| I-8 | "两臂同等偏移，比值不受影响"不成立 | 用 rev12 数据按块重算 F/C tm10 比：r1 `all3=1.2413 / blocks1-2=1.3004 / block0=0.9929`；r2 `1.1772 / 1.1694 / 1.1216` | m 改变的是**混合权重**，比值随之移动（r1 相对 +5.9%）。rev12 的候选在稳态下比值仍 >1.10（不会翻案），但"比值不受影响"是错的；对 1.10 边界附近的候选，m 变更可能改变判决方向。建议改写为"两臂混合方式相同，但比值的数值含义随窗口改变" |
| I-9 | PMI 的 P5 只能靠 mtime，git 不可复现 | 实测 `launch.json`/`launcher-startup-attempt.json`/`launcher-terminal.json`/`launcher-stop.json` **都不含墙钟时间戳**（只有 `deadline_ms`、`generation`、`mac` 等）；因此 P5 的"由产物派生"只能取文件 mtime。git 不保存 mtime，`git clone/checkout` 后 mtime = 检出时间 | 冻结时在工作树内可过；任何**从仓库克隆**的独立复核都会让 P5 失败（差数小时）。而 I13-5 的初衷正是"证据自足"。建议：让 rev13 launcher 把 `started_utc/interrupted_utc` 写进 `launch.json`/`launcher-stop.json` 的 payload（内容锚），或显式登记为"仅工作树内可验"的已知限制 |
| I-10 | 空目录无法进证据包 | I13-5 要求 `empty-leg-dir/`；git 不跟踪空目录，实测 `rev12-run/interrupted/leg-dir-empty-…/` 在磁盘上 0 文件、`git ls-files` 为空 | P1 的"文件数为 0"对"目录不存在"同样成立，无法区分"没跑过"与"跑了没写证据"。建议在 `INTERRUPTION.json` 里写 `leg_dir_file_count: 0` 并让 P1 校验该字段，或放一个 0 字节占位文件 |
| I-11 | PMI 超限的原因 id 与 G6 的映射不一致 | I13-3："超过上限 ⇒ 该槽位/该场景记 NOT_PROVEN(NP-INSTRUMENT)"；§2.3.3 又说 G6.21 属 G6、FAIL ⇒ NP-VOID（`gate_mapping` 第 (2) 步，`check.py:6131-6140`） | 二者都是 NP、都关闭合入，不改判决；但同一情形会给出两个不同 reason，违反"单一权威"。建议统一为 NP-INSTRUMENT（或明确 G6.21 不在 G6 组） |
| I-12 | `split_epoch_commits` 在缺 freeze 时静默退回旧键 | 设计 §2.2.3 代码 `if crit == want_c and (not want_f or fz == want_f)`：`want_f` 为空即退化为 rev12 行为；E13-5 要求 NP-INSTRUMENT，但代码里没有该分支 | V-6 若照抄代码会失败。建议在函数入口加 `if not want_f: return NP-INSTRUMENT`，并同步 §2.2.3 伪代码 |
| I-13 | E13-4 的 `rel_ledger` 示例路径不是仓库相对路径 | 设计写"rev12 为 `rev12/legs/LEDGER.jsonl`"；实测 `git log -- 'rev12/legs/LEDGER.jsonl'` = **0** 条，完整路径才是 85 条。checker 已有正确计算（`check.py:4641-4646` 用 `os.path.relpath(realpath(ledger), realpath(repo))`） | 实现必须复用已算出的 `rel_ledger`，不能照抄示例。建议把示例改成完整 docs 路径 |
| I-14 | 既有 `revision_10` 硬编码依赖未列入改动面 | `scripts/selfcheck.py:268` `block = document.get("revision_10")`、`:272` `last == "revision_10"`、`:326` `freeze["criteria_revision"] != criteria_doc["revision_10"]["revision"]`；`scripts/make_rev12_freeze.py:204`、`:235-242` 定位 `"revision_10":` 行与逗号 | 追加 `revision_11` 后 S10/S11 必红，冻结流程也找不到新块。§4.5/§7.2/附录 B 均未列 `scripts/selfcheck.py`、新的 freeze 构建脚本、`checks/dryrun-expectations.json`（R-2.2.d 自己要求新增验收项）、`checks/fixtures/**`。建议补齐"最小改动面"（至少 +4 个文件） |
| I-15 | `aggregate.py` 复制了整套决策程序，设计未提 | `aggregate.py:506 reduce_reasons`、`:513 phase_b`、`:1115 _gate_object`、`:1134 _np_gate`、`:1147 gates_block`（1,846 行） | 任何新 reason/新归因必须**双实现**并保持一致（rule_6）。§7.2 只写"frame 汇总、soak 归因/杠杆、pooled、power"，没写 reason 词表与 gate 映射的同步 |
| I-16 | rev12 包复验的 8 条非阻断项既未修也未声明 | 设计全文对 `D-44`、`reproduction`、`_total_block`、`check_matrix`、`V18`、`--frame dryrun`、`109 hunk` 的命中数均为 **0**（`grep -c`） | 其中 (a) `freeze.json.reproduction` 干跑命令按字面不可执行、README 第 4 步同错 —— rev13 要新建 freeze.json，照抄会把缺陷带进新纪元；(b) `_total_block` 的 `_np_gate()` 级联会与 B-1 的 aggregate 问题叠加；(c) V18 的 A/B 轴不钉最终 verdict，新增 NP-FRAME 后更容易漏检。建议在 §6.3 增加"rev12 遗留项处置表"（每条：修/不修/理由） |
| I-17 | `R-2.5.b` 的"差异 >20% ⇒ 降级 NP-INSTRUMENT"是藏在风险段的门规则 | §2.5.5 第 2 条 | 它会产生判决后果（把可判变不可判），却没有条款编号、没有负例、没有并入 §5 的 V 系列。建议升为 K13-6 并补负例，或删除 |
| I-18 | `pooled_round_estimators` 与 N31 不一致 | §2.5.3 代码 `legs = [l for l in all_attempts_legs if l.status != "FAIL" and l.status != "VOID"]`；N31 断言"pooled 必须包含两次尝试的**全部 8 条腿**" | 代码会丢掉 FAIL/VOID 腿，与断言不符。建议 N31 改为"包含两次尝试的全部**有效**腿（8 条中没有 FAIL/VOID 时）" |

补充两条极小的文字问题（不占编号）：§0.3 写"19 样本/腿时为 9.8%"，冻结文本是"8 腿 × **20** 样本"；
§2.6.2 写"24 个字段"，表实际是 **21 行**（含子字段），在一篇强调"数字必须可追溯"的章节里容易被抓。

---

## 3. RELAXATIONS_FOUND

**结论：未发现任何隐藏放宽**；两处**设计自己标注、需要协调者 ratify** 的判决语义变更确实构成放宽路径，
且设计给出了"不 ratify 则降级为只记录"的退路。逐条对照第二节要求：

| 检查项 | 结论 | 证据 |
|---|---|---|
| `criteria.json` 前 424,455 B 零字节改动 | ✅ 可做到（纯文本追加），但 B-1 显示**新 reason 需要写进前缀**，两者冲突 | `sha256(b[:424455]) = cf1eb46a…`；`b[424455]=','`；前缀末行 `  }` |
| 40 个阈值行（2422–2461）零字节改动 | ✅ | `sha256("\n".join(lines[2421:2461])+"\n") = 9411e6e1…`，与设计一致；不含 join 尾 LF 时得 `6d295a83…`（设计 §4.1 注已正确指出） |
| `thresholds.json` 不变 | ✅ 设计 P-6 要求逐字节 `bf17e9a5…` | 实测一致 |
| `plan.txt` / 84 腿 / 端口 25000–25083 / `legs_order` | ✅ 设计不改；P-7 | 实测 86 行 = 2 注释 + 84 腿，端口 25000–25083 |
| B1 `tm10` 定义、10%/1.10/1.20/1.30 阈值、`k=4` | ✅ 设计 S13-4 逐字保留 | 与 criteria 对照一致 |
| B1 每臂每轮 4 腿 | ✅ 不变 | `b1_legs_per_arm_per_round` 保留 |
| 每腿样本 60 | ⚠️ **上调 60→480**（只增不减，非放宽），但连带改 `blocks` 且 override 面漏项（B-3） | 见 B-3 |
| bootstrap/置换参数（2,000 次、seed 20261108、2.5/97.5、线性插值） | ✅ 不变 | S13-4 |
| `void` 预算（2/3）与 `rerun` 语义 | ✅ 预算不变；PMI 明确"不消耗预算、不写 `r84-void:`" | `rerun_layout.budget` 实测 2/3 |
| soak E1/E2/E3 定义、窗口、0.90 门槛 | ✅ K13-1 逐字不变 | 我的 E1/E2/E3 复算与设计/判决逐位一致 |
| soak 的**判决样本集合** | ⚠️ K13-4 允许"两次尝试 8 条腿并集"——这是**改样本集合**（设计自己承认） | 需 ratify；我的 MC 显示零效应非 PASS 率 0.754→0.593（我模型），设计 0.686→0.564，方向一致 |
| soak 的**标签归属** | ⚠️ K13-3 把"仅 C 臂越界"从 FAIL 改成 NP-INSTRUMENT——这是**改标签** | 需 ratify；rev12 的 soak FAIL 正好是这个形状（C r2 E1=0.8969、E3=0.8557，F 全 ≥0.90），改后 rev12 的 soak 会变成 NP-INSTRUMENT |
| B1 的 `frame=OUT ⇒ NP-FRAME` | ⚠️ 把已测出的 FAIL 改成"未测出"（设计 §6.2 攻击 3 自己写"**这是真的**"） | 需 ratify。rev12 的 C 臂 8 腿 syncs 36–53 全在 `[32,59]` 内（我复算），frame=IN，**不会**改变 rev12 的 B1 FAIL；但未来任何 OUT 轮次的真实 FAIL 都会被吞掉 |
| 入框带 `[32,59]` 是否由 8 条 C 腿算出 | ✅ `min=36, max=53 ⇒ [floor(32.4), ceil(58.3)] = [32,59]` | `rev12/legs/b1-*-c-r*-*/metrics.json` before/after 差：C 腿 syncs = 48/36/52/44/44/51/53/40 |
| 带外收窄/只对控制臂/两侧外扩三种滥用是否被 §6.2 覆盖 | ✅ 覆盖（攻击 1、攻击 4 + G4.y 的"更窄即 FAIL"） | §6.2 攻击 1–5 与 §4.4 G4.y |
| `frame=OUT → NP-FRAME` 与 R4"槽位耗尽永不 PASS"口径 | ✅ 一致（都不是 PASS，两路 `merge_allowed:false`），但**与 R4"硬 FAIL 优先"的读法有张力**：`b1_round` 在 `b1_round_verdict` 之后覆盖 FAIL | 见 B-1；另外 §2.4.3 的 `RETRIED_OK` 未定义，且"不重测直接 NP-FRAME"与 S13-3 的"重测后仍 OUT"读法不一致（不重测也能拿到 NP） |
| A.5 的 8 槽位重测 1 次 + 并集 | ✅ 预算内（每槽位 ≤2 rerun）；设计 N34 断言"每槽位重测次数 ≤2" | 但"F 臂任一单元越界一律 FAIL"确已写死（K13-3 反向、N28/N30/N33） ✅ |

附注（不单列）：§4.3 的 `SIZE_KEYS` 把 `x1s_legs_per_arm_per_round`（4）与 `b1_legs_per_arm_per_round`（4）
也放进了"允许上调"的集合，字面上允许 4→8。实际会被 `plan.txt` 的 sha 钉（P-7）、G2.2/G2.6 的腿数核对
拦住，所以不构成可走通的放宽；但它与"腿数/`legs_order` 一律不动"的表述不一致，建议把这两个键从
`SIZE_KEYS` 移出（只保留 `b1_samples_per_leg` 与新增的 `blocks`）。

**ratify 通过后的证据后果（任务明确要求给判断）**

1. B1：`frame=OUT` 的轮次把真实 FAIL 降级为 NP-FRAME。rev12 的 B1（frame=IN）**不受影响**，仍 FAIL；
   但如果 rev13 或未来轮次里 C 臂 syncs 落到带外（例如更快的宿主把 syncs 压到 30），候选的真实回归会
   变成"未测出"。因为 `MERGE_ALLOWED` 两路都是 false，**不会放行任何候选**，只会改变报告措辞与
   后续纪元的可比性。
2. soak：K13-3 会把 rev12 的 soak FAIL（唯一失败点是 C 臂 r2 的 E1/E3）变成 NP-INSTRUMENT。
   后果是：rev12 的两个"真实性能 FAIL"里，一个（B1）保留、一个（soak）在同样证据下会被读成
   "不可判"。这不是翻案（判决已冻结、不得追溯），但它会让**下一个纪元**的同类结果被报告为
   "没有真实性能 FAIL"，从而削弱"soak 暴露了基线衰减"这一历史结论的可比性。
3. K13-4 的池化把判决样本从 4 腿/臂扩到 8 腿/臂，实质上把 soak 的零效应非 PASS 率从 ~0.69 降到
   ~0.56（我的 MC：0.754→0.593），代价是 10% 衰减检出从 0.724 降到 0.709（更小）。方向是"降低假 FAIL"，
   属可接受权衡，但必须像设计说的那样在判据里披露。

---

## 4. 独立复算表（设计值 vs 我的值）

> 全部由 `/private/tmp/r84-rev13-design-verify/{recalc_b1.py,recalc_soak.py,mc_soak.py}` 与其内联命令从
> `rev12/legs/**` 原始 `raw.jsonl`/`metrics.json`/`soak/blocks.jsonl` 重算；未引用设计数字。

### 4.1 身份链（§1.1）

| 项 | 设计值 | 我的值 | 差异 | 结论 |
|---|---|---|---|---|
| criteria.json | `f0fa8cf8…`, 7357 行 / 432,839 B | 同 | 0 | ✅ |
| 前缀 `[0,424455)` | `cf1eb46a…`, 7263 行 / 424,455 B | 同（7263 个 LF，以 LF 结尾，末行 `  }`，`b[424455]=','`） | 0 | ✅ |
| 40 阈值行 2422–2461 | `9411e6e1…`, 40 行 / 1,240 B | 同（含尾 LF；不含尾 LF 为 `6d295a83…`） | 0 | ✅ |
| thresholds.json | `bf17e9a5…`, 726 / 26,162 | 同 | 0 | ✅ |
| check.py | `ed2c1aeb…`, 9,021 / 470,060 | 同 | 0 | ✅ |
| second_impl.py | `591ff644…`, 482 / 17,846 | 同 | 0 | ✅ |
| plan.txt | `d8f35529…`, 86 / 3,663 | 同 | 0 | ✅ |
| MANIFEST | `4ef25255…`, "73 行" | `4ef25255…`；**81 行文件 / 73 数据行** | 标签差 | ⚠️ I-2 |
| freeze identity | `068b66e2…`, `2026-11-09T16:57:00Z`, `absent` | 同（`freeze.txt`） | 0 | ✅ |
| rev9/10/11/12 criteria | rev9 424,457 / rev10=11=12 432,839 | 同（`b0ba4820…` / `f0fa8cf8…`×3） | 0 | ✅ |

### 4.2 B1 逐腿（§1.3(a)(b)(c)）

| 项 | 设计值 | 我的值 | 差异 | 结论 |
|---|---|---|---|---|
| 合并 tm10（C r1/F r1/C r2/F r2） | 3.0274 / 3.7579 / 3.3265 / 3.9161 | 同 | 0 | ✅ |
| F/C tm10 比 | r1 1.2413 / r2 1.1772 | 同 | 0 | ✅ |
| F/C p75 比 | r1 1.5241 / r2 1.2688 | 同 | 0 | ✅ |
| F/C p50 比 | r1 1.0348 / r2 1.1229 | 同 | 0 | ✅ |
| 逐腿 tm10 均值 | 3.0637 / 3.8084 / 3.3482 / 3.9216 | 同 | 0 | ✅ |
| 逐腿 tm10 sd（总体口径） | 0.7357 / 0.6377 / 0.4930 / 0.1876 | 同（sample sd 为 0.8495/0.7364/0.5693/0.2166） | 0（总体 sd） | ✅（口径 I-4） |
| 逐腿 CV | 24.0 / 16.8 / 14.7 / 4.8 % | 同 | 0 | ✅ |
| 腿内 bootstrap SE（600 次） | 0.4193 / 0.6417 / 0.7912 (min/med/max) | 0.4446 / 0.6264 / 0.7321 | RNG 不同 | ✅ 量级一致 |
| CV 中位 | 16.8% | 17.2% | 0.4pp | ✅ |
| 残差方差 / mean(s_w²) | 0.3066 / 0.3925 | 0.3084 / 0.3771 | bootstrap 抽样 | ✅ |
| χ²（df=12） | 12.5 | 13.08 | 0.6 | ✅ |
| p50 腿间 CV（8 腿） | 18.4%(C) / 15.6%(F) | 18.10% / 14.80% | 0.3–0.8pp | ✅（"约"） |
| tm10 cluster bootstrap CI | R1 [0.938,1.711] / R2 [1.037,1.429] | R1 [0.9381,1.7107] / R2 [1.0295,1.4016] | R2 下界 0.008 / 上界 0.027 | ✅ 方向一致（R1 含 1.0、R2 不含） |
| sd_log | 0.153 / 0.082 | 0.1535 / 0.0817 | 0.0005 | ✅ |
| appends 16/16 | 128 | 128 | 0 | ✅ |
| syncs 16 腿 | c 48/36/52/44、44/51/53/40；f 45/52/49/56、54/52/50/53 | 同（逐腿逐值一致） | 0 | ✅ |
| 轮均值 C/F | 45.0/47.0、50.5/52.25 | 同 | 0 | ✅ |
| C 腿 min/max → 带 | 36/53 → [32,59] | 36/53 → floor(32.4)=32, ceil(58.3)=59（源：逐腿 `metrics.json` before/after 差；`rev12-run/campaign/leg-verify.json` **不含** `operation_journal_syncs`，只能从 metrics.json 取） | 0 | ✅ |
| audit fsync / ckpt 范围 | C 35–39 / F 37–40；C 31–33 / F 32–33 | 同 | 0 | ✅ |
| tail 占比 | 25.0→31.7%、28.8→33.8% | 0.2500/0.3167、0.2875/0.3375 | 0 | ✅ |
| tail Δ | +6.7pp / +5.0pp | 6.67 / 5.00 | 0 | ✅ |
| 基线 tail 率 p_C | 0.269（129/480） | 129/480 = 0.2687 | 0 | ✅ |
| fast/slow 均值 | 1.90–1.98 / 10.0–10.8 ms | 1.880–1.976 / 10.041–10.760 | 低端 0.02 | ✅ |
| block profile "块 0 最低" | 16/16 | 16/16（块 0 慢率 0.10–0.21） | 0 | ✅ |
| block1–2 慢率 | 20–55% | 15–55%（3 条腿块 3 为 0.15） | 下界 | ⚠️ 措辞（应写 15–55%） |
| 每腿 timed 样本 | 60 | 60 | 0 | ✅ |

### 4.3 soak（§1.3(d)、§3.2）

| 项 | 设计值 | 我的值 | 差异 | 结论 |
|---|---|---|---|---|
| E1 r1 C/F、r2 C/F | 0.9971/1.0942、0.8969/1.0714 | 同 | 0 | ✅ |
| E2 r1 C/F、r2 C/F | 1.0085/1.1277、0.9641/1.0983 | 同（mean over legs of pooled ratio） | 0 | ✅ |
| E3 r1 C/F、r2 C/F | 0.9267/1.0727、0.8557/1.0448 | 0.9267/1.0728、0.8557/1.0448 | 0.0001 | ✅ |
| R_round r1/r2 | 1.0721 / 1.1612 | **1.0820 / 1.1968**（Σreq/Σwall，冻结口径）；逐腿 qps 均值才得 1.0721/1.1612 | +0.010 / +0.036 | ❌ I-3 |
| per-leg E1（C 8/F 8） | 0.7468 1.2325 0.9882 1.0664 0.5378 0.9296 1.1052 1.2836 / 0.8731 1.0917 1.4854 1.0607 1.2065 0.9048 0.9028 1.3793 | 同 | 0 | ✅ |
| per-leg E1 sd | 0.2322 | 0.2321（16 腿总体）/ 0.2322（8 条 C 腿） | 0.0001 | ✅ |
| client 级 SE 中位 | 0.0135 | 0.0145 | 0.001 | ✅ 量级 |
| 腿间方差占比 | 99.7% | 99.48% | 0.2pp | ✅ |
| 单腿杠杆（C r2） | 去掉 `c-r2-1` 后回到 ≥0.90 | 0.8969→1.1025；去其它三腿仍 <0.90 ⇒ `single_leg_driver=true` | 0 | ✅ |
| 单轮/两轮非 PASS（零效应） | 0.44 / 0.68 | 0.489 / 0.754（我的 MC 模型，更悲观） | +0.05 / +0.07 | ⚠️ I-6（容差外，但保守） |
| δ=0.90 检出 | 0.71 | 0.724 | +0.014 | ✅ |
| K13-4 池化后两轮非 PASS | 0.56 | 0.593 | +0.029 | ✅ |
| 冻结自述 33–42% | — | 我复算的 C/F 两臂三口径合取：0.489/轮 | — | ✅ 设计"自述偏低"成立 |
| 16 腿 E1 均值 | — | 1.0497 | — | （冻结自述的 0.9190 是 R83 的 8 腿，不是 rev12） |

### 4.4 审计动作集与 leg53（§1.3(e)(f)）

| 项 | 设计值 | 我的值 | 结论 |
|---|---|---|---|
| f1 c-r1-1 | statement 129 / query 444 / open 131 / close 131 | 同 | ✅ |
| b1 c-r1-1 | statement 1280 / query 444 / open 66 / close 66 | 同 | ✅ |
| h1 c-r1-1 | cursor_start 24 / cursor_fetch 792 / query 444 / open 26 / close 26 | 同 | ✅ |
| w1 c-r1-1 | statement 73 / query 444 / open 75 / close 75 | 同 | ✅ |
| leg53 | query 368 / open 1 / bootstrap 8 / 头锚 2 | query 368 / open 1 / **bootstrap 10**（无"头锚"记录） | ⚠️ I-1 |
| leg53 审计总条数 | 379 | 379 | ✅ |
| 空腿目录 | 0 文件 | 0 文件（且 git 不跟踪） | ✅ / I-10 |
| launcher-stop | clean / terminal_proof_written / unresolved=false / 4×exit 0 / 带 mac | 同（payload 是 JSON 字符串 + 顶层 `mac`） | ✅ |
| 时间戳偏差 | 42 s / 63 s | launch.json 17:59:42Z vs 声明 17:59:00Z = 42 s；launcher-stop 18:02:03Z vs 18:01:00Z = 63 s | ✅ |

### 4.5 纪元键（§2.2）

| 项 | 设计值 | 我的值 | 结论 |
|---|---|---|---|
| rev8 `criteria_sha16`/freeze/腿数 | `a31caaac7ae7f9c0` / `0de49d9a…` / 35 | 同 | ✅ |
| rev9 | `b0ba48200f155296` / `bda9d396…` / 12 | 同 | ✅ |
| rev10 | 无腿 / 0 | 同 | ✅ |
| rev11 | `f0fa8cf8f7cf3fa1` / `7f27eb95…` / 84 | 同 | ✅ |
| rev12 | `f0fa8cf8f7cf3fa1` / `068b66e2…` / 84 | 同 | ✅ |
| 合计被误吸 | 168 vs 84 | 168（`f0fa8cf8` 共 168 条） | ✅ 缺陷成立 |
| `git show <rev11-commit>:rev12/legs/LEDGER.jsonl` | "LEDGER absent" | `git cat-file -e c2f0b584:<path>` → ABSENT | ✅ |
| `r84-void:` / `r84-campaign:` | 0 / 2 | 0 / 2 | ✅ |

### 4.6 功效公式（§3.1）

用设计 §3.1.2 的公式与 §3.1.3 的 sd_log 逐格重算，**全部吻合**：
`m=60: P(FAIL|δ=1)=0.233, 两轮 0.413, P(PASS)=0.285, power@1.15/1.20/1.30=0.633/0.747/0.899`；
`m=240: 0.081/0.155/0.765/0.744/0.900/0.993`；`m=480: 0.024/0.047/0.967/0.823/0.965/1.000`。
尾率条款：`p_C=0.2687` ⇒ `MDE(80%)=10.1/5.0/3.6pp`（m=60/240/480）；
`power@+5pp=0.341/0.796/0.968`、`@+6.7pp=0.504/0.952/0.999` —— 与设计表一致（±0.01）。
**唯一不符**：§0.3 的"≈99%"应为 0.965（见 I-5）。

### 4.7 关于"i.i.d. 缩放"假设的独立检验（支持设计，但设计未给出）

设计用 `CV_leg(n)=CV_leg(60)·√(60/n)`，声称"由 §1.3(a) 的实测支撑"——§1.3(a) 只测了 n=60，没测缩放。
我用块级数据做了两个独立检验：

- 16 条腿的块 1 tm10 与块 2 tm10 的相关系数 = **0.078**（块 0–1 = 0.230，块 0–2 = 0.302）
  ⇒ 块间**没有**持续的腿级水平效应，额外块确实提供独立信息，1/√n 缩放方向成立；
- 块 tm10 的总体 sd：块 0 = 0.259（所有腿都 ~1.9 ms，几乎确定），块 1 = 1.233，块 2 = 1.337
  ⇒ 块级噪声 ≈1.28，i.i.d. 预测 `√3 × 0.63 = 1.09`，实测略高（1.23–1.34），属同一量级。

结论：**设计的方差模型有独立证据支持**（我最初怀疑"块间异质会让 m 无效"，被 corr=0.078 否证）。
但设计应把这条检验写进 §3.1.1（现在只写"由 §1.3(a) 支撑"，不准确），并注明块 0 的系统性快速
会把估计量均值从 ~3.5 ms 推到 ~4.3 ms（我复算：块 0 均值 1.885，块 1–2 均值 4.45/4.57）。

---

## 5. 与 rev12 证据/结论的一致性

| 项 | 结论 |
|---|---|
| §1.2 的判决块（`VERDICT: FAIL` / `MERGE_ALLOWED: false` / `CAMPAIGN_EVIDENCE: VALID` / `EPOCH_DECISION: close-with-FAIL` / `RELAXATIONS_FOUND: none` / `FIX_REQUIRES_REFREEZE: yes`） | ✅ 与 `round-r84-rev12-verdict.md:27-32` 逐字一致 |
| 七门取值（x1 PASS / h1 PASS / latency FAIL / retention PASS / soak FAIL / w1 PASS） | ✅ 与 checker.json `gates` 一致 |
| 4 项 FAIL 的构成（B1、soak 真实 + G5.7、G6.17 仪器） | ✅ 与判决 §2/§3 一致 |
| §1.4 的 9 条逐字引用 | ✅ 全部逐字命中（`byte_invariant.protobuf.algorithm`、`gate_rule[1]`、`span_accounting.check`、`void_conditions` 9 + `void_conditions_v84` 2 = 11、`rerun_layout.budget` 2/3 与 `commit_prefix` 原句、`rule_8_commit_message` 正则、`primary_statistic`、`b1_pacing.schedule/bucket_math/must_not`、`soak.noise_floor_disclosure`） |
| 12 条执行者报告口径不符 | ✅ `round-r84-rev12-campaign-verify-report.md` §6 恰为 12 条，#4 为时间戳（中低），其余 11 条为低；设计 §2.6.1 的 12 类与之一一对应 |
| 与已定结论冲突 | ❌ 未发现"重判 rev12"；设计明确"不重判、不追溯"。但 B-1/B-2 会让 rev13 自己判错，需修 |
| 引用已作废输入 | ⚠️ 仅 §2.4.5/§6.2 的 "32.5"（I-7） |

---

## 6. 兼容性与冻结身份链（§4）

- **A1/A2 锚**：设计 §4.1 的规范形式正确，我独立复算一致；"不含尾 LF 会得 `6d295a83…`"的提醒正确。
- **追加 `revision_11`**：`revision_10` 位于前缀之外（尾段），逐字节保留可行；`"revision_10":   {` 三空格
  实测存在；末行 `\n}\n` 可保持。**但**：新 reason 词表落在前缀内（B-1），`blocks` 也落在前缀内（B-3）。
- **既有 `check-pins` 假设**：`check-pins.json` 有 `criteria.prefix.{lines,bytes,sha256}` +
  `criteria.{sha256,lines,bytes}` + `frozen_files[*]` + `freeze_identity_expected.criteria_revision` +
  `merged_criteria`。追加后需更新的是：`criteria.sha256/lines/bytes`、`frozen_files["criteria.json"]`、
  `merged_criteria`、`freeze_identity_expected.criteria_revision`（10→11）。设计 §4.5 只写了
  "criteria.sha256 更新、prefix 不变、新增 3 个 pin、frozen_files 增补"，**漏了 `merged_criteria` 与
  `criteria_revision`**，且没提 S4（`pins["criteria"]["lines"]`）、S10、S11 的硬编码（I-14）。
- **新文件被 MANIFEST 覆盖吗**：`checks/effective_sizes.json`、`checks/frame_spec.json` 是**新增**，
  MANIFEST 需重建（设计 §4.5 已写"重建"✅）；`interruptions/**` 需进 MANIFEST（设计写了 ✅）。
  但 `checks/dryrun-expectations.json` 已在 MANIFEST（第 16 行），R-2.2.d 要求新增验收项 ⇒ 必须改它，
  §7.2 没列（I-14）。
- **`freeze.json.reproduction` 的命令集冲突**：设计未提；rev12 的 7 条命令里有 2 条按字面不可执行
  （verify3 ITEM-2/3）。rev13 新建 freeze.json 时若照抄，会把这个缺陷带进新纪元（I-16）。
- **§4.7 的 G6.17 自洽性预检**：方向正确（N6/N13 + 人造两纪元 fixture），但**不可执行到能发现 B-4**：
  它没有要求"在**真实** first-parent 历史上跑一次 E13-4"。我实测的结果是 85≠84，说明这个预检
  缺了最关键的一步。建议把"对 rev12 的 84 腿历史跑一次 E13-4，必须得到 84（或按修好的白名单得到
  84+1）"写成硬性验收项。
- **8 条 rev12 非阻断项**：设计**零命中**（`grep -c` 全 0），既未修也未声明 → I-16。

---

## 7. 实施可行性（§7）

**§7.1 的 12 步**：每步都有独立产物与验证 ✅（1 design / 2 criteria / 3 两个 JSON / 4 legrun / 5 campaign /
6 aggregate / 7 check.py / 8 self-test / 9 Gate 0 / 10 dry-run / 11 freeze / 12 campaign）。但第 11 步
"生成 MANIFEST/freeze.txt/freeze.json/check-pins" 缺少**生成工具**（rev12 是 `scripts/make_rev12_freeze.py`；
rev13 需要新 builder，设计与附录 B 均未列）。

**§7.2 的最小改动面**：14 行表格，与附录 B 一致（附录 B 只列 7 项，其余是"不改"）。**遗漏**（均需改）：

| 遗漏文件/面 | 为什么必须改 | 依据 |
|---|---|---|
| `rev13/scripts/selfcheck.py` | S10 `last=="revision_10"`、S11 `criteria_doc["revision_10"]["revision"]` 硬编码 | `selfcheck.py:268,272,326` |
| 新的 freeze 构建脚本 | 定位 `"revision_10":` 行与逗号、校验 `criteria["revision_10"]["revision"]` | `make_rev12_freeze.py:204,235-242` |
| `rev13/checks/dryrun-expectations.json` | R-2.2.d 自己要求新增 `prior_epoch_same_criteria` 验收项 | 已在 MANIFEST 第 16 行 |
| `rev13/checks/fixtures/**` | §4.7 要求"人造两纪元 fixture"；V18 矩阵含 25 项，新增门需要新形状 | `rev12/checks/fixtures/v18/*` |
| `rev13/legs/scripts/aggregate.py` 的 reason/gate 映射 | 复制了 `reduce_reasons/phase_b/gates_block/_np_gate` | `aggregate.py:506,513,1115,1134,1147` |
| Gate 0-B1 的块数校验 | `blocks` 3→24 | `check.py:1337-1352` |
| 每腿样本数校验 | `src.derived["timed_samples_per_leg"]`=60 | `check.py:5083-5089` |
| G2.3 的字面 60 | `== 60 and samples_b1 == 60` | `check.py:1636` |

**任务点名要核的四项**：`split_epoch_commits` ✅ 在 check.py（改动清单已含 check.py）；
`payload_probe` 调用链 ✅（`legrun.py:127` 定义、`r84_campaign.py` 调用，均列）；
`gate_mapping` ✅ 无需改（新 reason 走 `reason_priority`，但见 B-1）；
`aggregate.py` 入口 ✅ 列了，但只列了统计侧，未列 reason 侧（上表）。

---

## 8. 风险与未闭合项（§6）

- **§6.1 的三项最高风险**：H1（改 m 后绝对量不可比）✅、H2（NP-FRAME 归属偏候选）✅、H3（soak 不可靠）✅
  —— 三条都在，且措辞诚实（§6.2 攻击 3 直接承认"这是真的"）。**遗漏**：① B-1 的"新 reason 与 A1 冲突"
  是实施层最大风险，未列；② 冻结判据里 cursor span 规则与实际实现的冲突（B-2），未列。
- **§6.3 的 9 项**：U-1…U-9 基本诚实（尤其 U-6 指出"前缀 pin 是自施加纪律"、U-7 指出"带只有 8 条腿"）。
  但缺：rev12 包复验 8 项（I-16）、mtime 可复现性（I-9）、空目录不可入包（I-10）。
- **§6.4 的 4 处冲突**：全部真实（我核对了 `rule_b1.mde` 的 9.808%、`noise_floor_disclosure` 的 33–42%、
  `void_condition_index_note`、`soak.rule` 写 F 臂而 `soak_round_verdict` 判两臂）。**缺第 5 条**：
  `span_accounting.occurrence_rule.duration.cursor = 每个 step 1 个` 与 `check.py` rev10 的
  "cursor 无 duration span"（`check.py:3425-3432`）冲突 —— 这正是 B-2 的根。
- **§0.4 的两处 ratify**：判断如下（任务要求给判断）：
  1. **确实需要裁决**，不是实现细节。`NP-FRAME` 改变"判决标签"（FAIL→未测出），soak 归因+池化改变
     "判决所用的样本集合"（4 腿→8 腿）与标签（FAIL→NP-INSTRUMENT）。二者都不是设计者可以自行决定的
     实现选择，且都与已冻结的 `verdict_rules`/`reason_priority` 语义相交。
  2. **若 ratify 通过**：rev12 的 B1 FAIL 不受影响（frame=IN），soak FAIL 会在同一证据下变成
     NP-INSTRUMENT；未来轮次的"真实性能 FAIL"数量会系统性地比 rev12 少，报告需要同时打印
     `GATE` 与 `ATTRIBUTION` 两行（P13-5）才不至于误导。B-1 说明：**在当前实现结构下，ratify 也救不了
     NP-FRAME**——除非同时决定"改前缀"或"用 NP-INSTRUMENT"。

---

## 9. 逐条核验（第一、二节的断言集/负例/闭合性/冲突）

| 修订 | 机器可判断言 | 负例一一对应 | 闭合性（能否绕过） | 与既有判据冲突 |
|---|---|---|---|---|
| §2.1 G5.7 | ✅ B13-1…B13-6 + G5.12 可判 | ⚠️ N2 与断言错配（无跨产物 `masked_bytes` 比较） | ❌ 8 字节前缀在定长响应下测不出；B13-3 无同一字节可复算；B13-5 缺 X1L/X1S 期望值（20/84 腿必红） | ⚠️ `span_accounting` 的 cursor 规则与 rev10 实现冲突（B-2）；`MASK_SPEC_ID` 导入源错（并入 B-5 第 5 点） |
| §2.2 G6.17 | ✅ E13-1…E13-6 基本可判 | ✅ N6–N13 对应清楚 | ❌ E13-4 在合法历史上恒假（B-4）；E13-5 未在代码里落地（I-12） | ⚠️ 与 A1 兼容（不改前缀）✅；但与 S9 冲突（B-4） |
| §2.3 PMI | ✅ P1–P5 + G6.21 | ✅ N14–N20 对应 | ⚠️ P5 依赖 mtime（I-9）；P1 对空目录不可判（I-10） | ⚠️ I13-3 的 NP-INSTRUMENT 与 G6→NP-VOID 不一致（I-11） |
| §2.4 B1 | ✅ S13-2/S13-3 可判 | ✅ N21–N27 对应 | ⚠️ `RETRIED_OK` 未定义；不重测也能拿 NP-FRAME | ❌ NP-FRAME 无词表（B-1）；`blocks`/样本数消费点漏（B-3） |
| §2.5 soak | ✅ K13-2/K13-3/K13-4 可判 | ⚠️ N31 与代码过滤不一致（I-18）；R-2.5.b 无条款号（I-17） | ✅ F 臂越界一律 FAIL 已写死 | ✅ K13-1 不改阈值/估计量 |
| §2.6 报告口径 | ✅ G8.2/G8.3 可判（重跑生成器逐字节 + 禁裸数字） | ✅ N35–N40 对应 | ⚠️ 散文叙述错误仍可漏（设计 U-5 已承认） | ✅ |

---

## 10. 边界审计

| 项 | 开始 | 结束 |
|---|---|---|
| 设计文件 sha256 | `8dfeac6cf382e65615ecb606afee24f0ef7c1ae8b6e30cb5fcc4b4615cc307f4` | 同 |
| worktree HEAD | `21259d91c4ca644ed5756185269dc66e9aa5d7bd` | 同 |
| `git status --porcelain \| wc -l` | 48 | 48 |
| `git status --porcelain -- $D/rev12 \| wc -l` | 0 | 0 |
| `$D/rev12` 下 `__pycache__`/`.pyc` 计数 | 0 | 0 |
| `rev12/criteria.json` | `f0fa8cf8…` | 同（复算于结束） |
| `rev12/thresholds.json` | `bf17e9a5…` | 同 |
| `rev12/legs/plan.txt` | `d8f35529…` | 同 |
| `rev12/checks/check.py` | `ed2c1aeb…` | 同 |
| `rev12/MANIFEST.sha256` | `4ef25255…` | 同 |
| `rev12/checks/second_impl.py` | `591ff644…` | 同 |
| `round-r84-rev12-verdict.md` | `ca691592…` | 同（未改） |
| `round-r84-rev12-campaign-verify-report.md` | `92de212f…` | 同（未改） |

**写盘清单**：只写 `/private/tmp/r84-rev13-design-verify/`（`report.md`、`recalc_b1.py`、`recalc_soak.py`、
`mc_soak.py`）。未向 `/Users/kk/code/peri-loom`、`/private/tmp/r84-construction/wt` 或任何 `rev*` 目录写入。
未运行 `rev12/legs/scripts/plan.py`；未执行任何 git 写操作；未启动服务/容器/端口。

附注：`$D` 下另有 2 个 `__pycache__` 目录（`rev9/legs/scripts/`、`rev9/scripts/`，4 个 `.pyc`），
mtime 均为 **2026-11-09 14:54**，早于本会话，**不是**本次产生；`rev12/` 下仍为 0（任务要求的判据）。

**主要命令（可复现，全部只读）**

```bash
shasum -a 256 <design> ; git -C /private/tmp/r84-construction/wt rev-parse HEAD
git -C /private/tmp/r84-construction/wt status --porcelain | wc -l
find "$D/rev12" \( -name __pycache__ -o -name '*.pyc' \) | wc -l
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "sha256(criteria[:424455]); sha256(18.join(lines[2421:2461])+LF)"
PYTHONDONTWRITEBYTECODE=1 python3 -B /private/tmp/r84-rev13-design-verify/recalc_b1.py
PYTHONDONTWRITEBYTECODE=1 python3 -B /private/tmp/r84-rev13-design-verify/recalc_soak.py
PYTHONDONTWRITEBYTECODE=1 python3 -B /private/tmp/r84-rev13-design-verify/mc_soak.py
git -C /private/tmp/r84-construction/wt log --first-parent --reverse --format=%H -- <rev12 LEDGER 完整路径> | wc -l
git -C /private/tmp/r84-construction/wt show 04ccf49c:<rev12 LEDGER> | wc -l   # 0
git -C /private/tmp/r84-construction/wt cat-file -e c2f0b584:<rev12 LEDGER>   # ABSENT
grep -n 'def split_epoch_commits|def gate_mapping|NP_IDS|reason_priority|gate_reason_closure' $D/rev12/checks/check.py
grep -rn 'mask_response|MASK_SPEC_ID' $D/rev12/legs/scripts
sed -n '3425,3432p;5083,5089p;1631,1647p;1337,1352p' $D/rev12/checks/check.py
```

---

## 11. 我无法核验的项

1. **rev13 的实际实现**：只核验设计，未实现、未跑 self-test/mutation/Gate 0。
2. **`frame=OUT` 在真实宿主上的出现频率**：需要真实 campaign；我只能核 rev12 的 C 臂 8 腿落在带内。
3. **`m=480` 的实际功效**：我的 i.i.d. 检验用 3 块/腿的数据支持缩放方向（corr=0.078），但 24 块下的真实
   `sd_log` 只能由 rev13 自己测出。
4. **soak MC 的精确复现**：设计未给出足以唯一复现的配方（池的构成/δ 施加/E3 重采样/R_round 模拟），
   我给的是带显式模型的自算值，与设计的差已在 I-6 记录。
5. **`/private/tmp/r83-construction/wt` 是否存在**：`--crosscheck`/`--threshold-liveness`/V18 的
   `check_matrix.py` 依赖它（verify3 ITEM-6）；本轮未跑这些入口，也未检查该路径。
6. **真实掉电/机器崩溃下的 PMI 与延迟耐久**：不在本轮范围。
7. **rev12 包复验 8 条 ITEM 的现状**：我核对了条目文本与"设计零命中"，但没有逐条复跑它们的复现命令。

---

## 12. 结论与建议的最小行动顺序

1. **先解决 B-1**（NP-FRAME 词表 vs A1）——这是唯一会阻塞"能否冻结"的结构性矛盾。推荐改用
   `NP-INSTRUMENT`（零前缀改动、aggregate 自动一致），把"出框"作为报告项与 attribution 行。
2. **修 B-2 的 span 表**（按 §1.3 实测形状逐 scenario 填），并补第 5 条判据冲突。
3. **修 B-3 的 override 面**（`blocks` + 三处消费点 + §3.3 表）。
4. **修 B-4 的 E13-4**（允许"创建空 LEDGER 的那一条"或改成包含+白名单），并把"对真实 rev12 历史跑一次"
   写进 §4.7 预检。
5. **修 B-5 的跨产物锚**（probe sha == raw sha），否则 G5.7 的"长度前缀"缺陷修不掉。
6. 然后才是 I-1…I-18 的措辞/口径/清单补齐。
