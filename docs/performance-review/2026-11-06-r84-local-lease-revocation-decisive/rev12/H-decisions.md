# r84 revision 11 — H 裁决（仪器、证据钉法与身份）

本文件记录 rev11 的**裁决**：每条都给出「为什么这样定、代价是什么、谁受益」。
rev11 是身份/仪器修订轮：判据正文 `criteria.json` **逐字节等于 revision 10**（`f0fa8cf8…`），
`checks/check.py` 与 `checks/second_impl.py` 一个字节都没有改。`H-n` 承接 rev10 的 `H-1…H-16`
（见 §3b），`R1–R7` 是协调者对 rev10 轮的裁定（见 §2）。

## 1. rev10 自身的裁决

### H-1（缺陷 A/A′：entry 记账）——改 driver + checker，读 `results`，`request_entries` 来自请求

平台只写 `{baton, results}`（`hrana_http.go` 的 `hranaResponse`），而 rev9 的计数器读
`doc["pipeline"]["entries"]`。**裁决**：三实现（driver / checker / oracle）统一读 `results`；
`request_entries = len(请求 entries)`；未知形态抛 `PipelineShapeError`。
**代价**：一个无法读取的回复会让该腿 FAIL（`instrument_shape_error`），不再可能静默产出 `(0,0,0,0)`。
**为什么不选「兼容两种形态」**：兼容层会让同一份判据在两套 wire 语义下都"通过"，把包内矛盾藏起来。

### H-2（身份模型：content/package 双提交，无 tag）

rev9 的 `bda9d396`（内容冻结）与 `79015b1a`（写回 `freeze_commit`）造成「权威包字节是哪一份」的歧义
（V6 必须写两种口径）。**裁决**：`content_commit` = 除 `freeze.json`/`freeze.txt`/`MANIFEST.sha256`
之外的全部冻结件；`package_commit` = 只追加这三个文件；`freeze_tag_object=absent`（rule_3c 明确允许）。
自检：`git diff --name-only <content>..<package>` 必须**恰好**是这三个路径。
**代价（必须披露）**：`check-pins.json` 是内容文件、`freeze.json` 是包文件，所以 pin 只能单方向：
pins 钉住全部内容文件与「期望的 freeze 字段」，`freeze.json` 反过来钉住 pins 与 MANIFEST 的 sha，
G1.11 同时校验这两半。**不能**再像 rev9 那样让 pins 钉 `freeze.json` 的 sha——那在双提交模型下
是一个不动点方程，无解。

### H-3（缺陷 C：五戳）——`leg.txt` 为正本、`meta.stamp` 为副本，缺失/不等一律 FAIL

判据原文 `rule_3a_leg_stamp` 要求写进 `leg.txt` **与** `meta.json`，未规定 meta 内层级；
`protocol.md §6` 只把 `leg.txt` 定为强制位置；生产者（`legrun.py:326`、`r84_campaign.py:122`）自己读
`meta.stamp`。**裁决**：两处都必须存在且逐字相等；G6.6 由 NP 收紧为 FAIL；新增 G6.16 与冻结值逐条比对。
**代价**：若某条腿在崩溃时没写全戳，campaign 会 FAIL（正确行为），要求生产者开测前就写戳。

### H-4（缺陷 D：LEDGER）——移出 `frozen_files`，改用 G1.12 + G6.17

把可变证据钉成 0 字节，等于「一开跑就 FAIL」。**裁决**：`append_only_files`（baseline 0 字节）+ G1.12
（前缀 + 逐行可解析）+ G6.17（git 前缀重放）。**代价**：`baseline_bytes=0` 时前缀检查平凡，
所以 append-only 的证据责任移到 G6.17；本文件与 README 都显式写明这一点。

### H-5（缺陷 G + cursor 前提更正）——step 计数改为结构扫描，duration 期望值改为 0

Gate 0-REAL 实测：`/v3/cursor` 的帧只有 `step_begin` / `row` / `step_end`（`step_end` 只带
`affected_row_count` 与 `last_insert_rowid`），**没有任何 `query_duration_ms`**；H1 一条 8,625 行的回复
只有 1 个 step、0 个 duration span。rev9 的 `cursor 每个 step 1 个 duration` 在这条平台上**不可满足**，
而 rev9 的实现又用「掩码 key 数」当期望值，于是断言恒真。
**裁决**：cursor 的 duration span 期望值更正为 0，并把 step 完整性交给三条独立断言
（结构 step 数 == 请求 batch step 数 == 1；span keys ⊆ {baton, last_insert_rowid}；
`response_rows == 8625`）。**代价**：判据正文的 `occurrence_rule` 与实现不再逐字一致，差异以
`criteria.revision_10.cursor_span_premise_correction` 显式登记。**这是本轮唯一一处「按实测更正判据前提」**，
它让 PASS 集合严格缩小（旧断言恒真、新断言可翻红），不是放松。

### H-6（新增发现：`last_insert_rowid` 是字符串）

真实 W1 回复：`"last_insert_rowid":"6"`。rev9 的掩码会把字符串当值掩掉（替换成裸 `0`），
而「只掩数字」的严格实现会漏掩，使 W1 的掩码 sha 随每次插入变化。**裁决**：掩码按**值类型**判定，
接受数字或带引号的数字（整 token 替换为 `0`），`null`/对象/数组一律不动；三实现同规则。
**代价**：`masked_keys[].value_kind` 的措辞（integer）与平台编码（带引号）不完全一致，已在
`revision_10` 与本文登记。

### H-7（缺陷 E/F：protobuf）——三实现各自遍历，算法形态不同

真实 40 B 回复的字段层次是 `field3 → 1 → 2 → 1 → StmtResult{field4, field8}`；rev9 三个实现都只看顶层，
于是「掩码 span = 0」而 G5.7 的期望也是 0。**裁决**：driver 用单遍原地遍历、checker 用结构遍历、
oracle 用「先解码再掩码」两阶段；任何越界（wire 3/4/6/7、截断、ok+error 并存、StreamResponse 3..8）
都抛具名错误。**代价**：旧 worker 若省略 metrics（无 field 8），G5.7 会 FAIL——这是正确行为，
Gate 0-R2 已把「每个 execute 必有 field 8」变成冻结前必须断言的事实。

### H-8（R1：X1 的 entry 记账进门禁）

`response_entry_invariant.expected` 不能插入 X1（会移动 40 个 `criteria_line`）。**裁决**：在
`revision_10.extension_invariants` 新增一条扩展不变量 + checker **G5.9**，复用同一判定函数、无平台豁免。
**代价/边界**：X1S 的 sustained 记录（block/offset/worker/duration_ns/bytes/ok）没有 entry 字段，
G5.9 在其上不可求值——显式登记为覆盖边界；X1L 的 200 个 timed 样本逐条受检。

### H-9（R2：不建 tag）

无 `git tag`，因此 `freeze_tag_object=absent`。**代价**：不能靠 tag 名指向内容提交；替代物是
`freeze.json.content_commit` + `package_commit` 两字段与 `git diff --name-only` 自检。

### H-10（R3：源仓库同修 + 逐字节 vendor）

A/B/E/F/G 是 rev9 在**扩展副本**里新引入的（源仓库的 `hrana.py` 本来就按 `results`/嵌套 protobuf 解析）。
**裁决**：先在源仓库修（`iter_proto_fields`/`count_pipeline_entries`/`mask_response`/`count_cursor_steps`），
再加真实 body 契约测试，然后把 7 个 harness 模块**逐字节**复制进冻结包。
**代价**：源仓库的 `runner.py` 被提升为 rev9 的超集（多出 rev9 的字段与常量），必须通过源测试；
本轮已跑 `test_issue28_support.py`（46/46 PASS）。

### H-11（R4：端口）

Gate 0-REAL 用 **25100–25109**；`25000–25083` 是 84 腿专用；`25084–25099` 保留 rev8/rev9 的 Gate 0 证据；
`24600–24671` 禁用。**预检同时检查 25000–25083 与 25100–25109 两段必须为空**（Gate 0 manifest 记录两段）。

### H-12（R5：rev9 的 `legs-facts.tsv` 不原地改）

第 13 行的 `leg_commit=26c0a9f9…` 实为 rev8 同名腿的提交；rev9 第 13 条腿没有提交。
**裁决**：只在本文件与 `r84-criteria-rev10.md §7` 记录，rev9 证据一字节不动。

### H-13（R6：口径）

缺陷 B 的触发面 = **44 条顺序 JSON pipeline 腿**（F1 12 + L1 8 + B1 16 + W1 8）；**64** 是缺陷 A 影响的
JSON pipeline 腿总数（额外含 X1L 4 + X1S 16）。二者不得混写。

### H-14（R7：F/G 未独立验证）

F/G 是设计者报告，rev10 按设计实现并由 Gate 0-R2/负向控制 M13 证明检测力，但**尚未经独立 verifier 确认**；
本文件、delta 与执行回传都把 F/G 标为「待 rev10 独立验证确认」。

### H-15（Gate 0 必须真实、干跑必须 schema 精确）

rev9 的 Gate 0 用「由被测实现生成的夹具」，是闭环。**裁决**：Gate 0-REAL 用真实栈 + 真实响应体 +
5 次重复 + 旧实现对照片；干跑数据集逐字段对齐 `legrun.py`/`Measurement.as_record()`，并配一个真实 git
仓库（84 条 `r84-leg:` 提交 + 1 条 `r84-campaign:` 提交）。**代价**：两条流水线都要在冻结前跑完，
冻结时间更长；换来的是「仪器不会自己制造 NP/FAIL」这一可复现证据。

### H-16（不新增可合入的 NOT_PROVEN）

新增门只有更严的：G1.0/G1.12/G5.9/G6.16/G6.17 为新增，G5.8/G6.6/G6.12/G6.13 为收紧。
没有任何一条把原来的 FAIL 改成 NP，也没有把原来的必检项改成可选。

## 1b. rev11 自身的裁决（身份戳修复）

### H-17（身份戳格式：裸值 + 单 token 冻结块）

根因：rev10 的 `freeze.txt` 第 34 行把说明写在值后（`freeze_tag_object=absent（rule_3c…`，
`absent` 与全角 `（` 之间没有 ASCII 空格）；`leglib.py:70` 与 `check.py:587` 都用
`value.strip().split()[0]`，得到 `absent（rule_3c`；G6.13 把它当 tag sha 做 `git cat-file -t`，
G6.16 在 `check.py:3578-3581` 做同样的事，失败 → FAIL → `NOT_PROVEN(NP-VOID)`。
**裁决**：`freeze.txt` 的冻结块改为「每个 `name=value` 行单 token」；`freeze_tag_object` 写裸
`absent`；说明移到 `#` 行、`key: value` 行与本节。**代价**：冻结清单的行内可读性下降；换来的是
`split()[0]` 这一整类截断在格式层不可能发生。**为什么不选 `absent （…）`（加 ASCII 空格）**：
它只让这一行恰好可解析，保留「删掉空格就回归」的路径，且违反单 token 不变式；见 Q4。

### H-18（三层身份回环自检）

**裁决**：生成时（`make_rev11_freeze.py`）+ 包级（`selfcheck.py` S11/S12）+ 独立验证（V15）
三层都要求「五戳字面值 == 解析值 == 活文件/git 值」。V15 必须在真实包上正面断言
`G6.13=PASS` 且 `G6.16=PASS`，并用坏副本复现 rev10 缺陷作为负向对照。**代价**：冻结流程多两次
解析与一次合成腿；**收益**：rev10 的 V 覆盖缺口（fixture 硬编码 `absent`，从不调用
`leglib.frozen_identity()`）被永久闭合。

### H-19（epoch 与 criteria revision 分离）

rev11 是**身份/仪器修订**，不是判据修订。**裁决**：`epoch=r84-rev11`、包 `revision=11`、
`criteria_version=r84-v10`、`criteria_revision=10`；`criteria.json` **逐字节等于 rev10**
（`f0fa8cf8…`），**不追加** `revision_11`。`check.py` 只依赖 `revision_10`（appendix C 重放与
G5.9），从不比较 criteria 内部 revision 与 freeze epoch；S10 仍要求最后一个顶层键是
`revision_10`。**代价**：revision_10 块里的 epoch 文本是历史记录，读者需结合本文件与 README
理解「epoch 11 / criteria 10」。**收益**：`cmp rev10/criteria.json rev11/criteria.json` 为空，
这是「零判据放宽」的最强证据。

### H-20（rev10 纪元终止、无判决）

rev10 的 0 条测量腿、冻结包与复验证据全部保留，不删、不改、不回溯。rev10 **无判决**；
终止原因与复现证据登记在 `EPOCH-TERMINATION-rev10.md`。**裁决**：不新增
`_prior-epoch-r84-rev10/MANIFEST.sha256`（0 腿的 0 字节 manifest 会成为第二个 LEDGER 式陷阱）；
rev10 记在 `freeze.json.supersedes`（含 `finalize_commit=2d420fff…`、`measurement_legs=0`、
`verdict="NO_VERDICT"`）。prior-epoch census 仍为 47（rev8 35 + rev9 12）。

### H-21（drivers 入门禁，关闭 F-3/F-5）

rev10 的 `frozen_files` 只钉 `legs/drivers.sha256`，驱动脚本本身不在 `frozen_files`、
也不在 `MANIFEST`；独立验证已实测「改 `leglib.py` 后 checker 仍 PASS」。**裁决**：rev11 把
驱动覆盖补齐——`legs/plan.txt` 与 `legs/drivers.sha256` 已在原 19 项，新增 16 个
（`legs/scripts/*.py`、`run_campaign.sh`、7 个 harness 模块）加入 `frozen_files`；并把
`MANIFEST` 的覆盖过滤改为包含 `legs/scripts/**`；`legs/LEDGER.jsonl` 从
`MANIFEST` 移除（由 `append_only_files` + G1.12 + G6.17 承担）。G1.9 从 19 项变 37 项。
**代价**：campaign 期间任何驱动改动都会让 G1.9 FAIL（这是正确行为）；**收益**：事后可证明
「跑的是冻结的那份驱动」。这是收紧，不是放宽。

## 2. 协调者裁定（R1–R7）与落实位置

| # | 落实位置 |
|---|---|
| R1 | `criteria.revision_10.extension_invariants` + `checks/check.py::g5_safety`（G5.9） |
| R2 | `freeze.json.identity_model`、`freeze.txt` 的 `content_commit`/`package_commit`、H-2 |
| R3 | 源仓库 `scripts/perf-reliability/issue28/`、`legs/scripts/harness/issue28/`（7/7 逐字节）、`freeze.json.drivers.source.diff=[]` |
| R4 | `protocol.md §3` 保留段表、`scripts/gate0_real_bodies.py` 预检 |
| R5 | 本文件 H-12、`r84-criteria-rev10.md §7` |
| R6 | 本文件 H-13、`r84-criteria-rev10.md §3.2` |
| R7 | 本文件 H-14、`r84-criteria-rev10.md §0/§3.7`、回传 OPEN_ITEMS |

## 3. 与 rev9 的 `H-1…H-15` 的关系

rev9 的 H 裁决（单轮次、G5.7 重写、B1 腿序、纪元作用域、NP 词汇等）**全部继承、逐条不变**：
rev10 没有修改任何一条 rev9 裁决的对象（阈值、样本量、统计、腿序、NP 词汇）。
本轮新增的是 H-1…H-16 十六条关于**仪器与身份**的裁决；其中 H-1/H-3/H-4/H-7 与 rev9 的
`H-2`（G5.7 重写）、`H-7`（LEDGER）、`H-9`（stamp）指向同一批对象，但方向相反：rev9 把它们
写成了「检查器自增约束/空文件钉/顶层戳」，rev10 把它们改回判据原文。

## 3b. 与 rev10 的 H-1…H-16 的关系

rev10 的 H-1…H-16 **全部继承、逐条不变**：content/package 双提交（H-2）、五戳双位置（H-3）、
LEDGER append-only（H-4）、cursor 前提更正（H-5）、protobuf 遍历（H-7）、无 tag（H-9）、
端口保留段（H-11）等。rev11 只新增 H-17…H-21，其中 H-17 是 H-9 的实现修正（裸 `absent`），
H-21 是 H-4 的补强（驱动入门禁），不改变任何阈值/样本量/统计/腿序语义。

## 4. 必须随判决一起引用的限制

1. 干跑与 Gate 0 都**不是**测量证据；干跑时长是合成常数。
2. `baseline_bytes=0` 使 G1.12 的前缀检查平凡，append-only 的证据在 G6.17。
3. X1S 不进入 G5.9（schema 无 entry 字段），显式登记为覆盖边界。
4. F/G 待独立验证（R7）。
5. 单机 macOS + 本机卷，不构成容量/SLA 证明。

## 1c. rev12 自身的裁决（仪器最小修复轮）

rev12 不改判据（`criteria.json` 逐字节等于 revision 10），只修**判决可得性**与**槽位类型判据**；
H-1…H-21 逐字继承，编号不重排、不重用。

### H-22（重跑行语义，R2）——作废尝试只出 `r84-void:` 提交，LEDGER 行只在终局尝试写一次

一个槽位恰好一行 LEDGER；`rerun_index` 与 `void_attempts` 记在**终局行内**。被作废的尝试整体移入
`legs/<leg_id>/void/attempt-<k>/`（字节不变），只产生 `r84-void:` 提交，**不写 LEDGER 行**。
**每次作废尝试一条 `r84-void:` 提交**是**生产者的选择，不是判据强制**：判据只规定 `r84-void:` 不匹配
`rule_8` 的 `r84-leg:` 语法、因而不进入 G6.10 的 per-leg 窗口；更弱的相容变体（一次提交含多次尝试）
同样合法。选这个粒度的理由是让尝试次数与时序能从 git 历史独立核对
（`len(void_commits_this_epoch) == sum(rerun_index)`），不依赖生产者自报。

### H-23（两个 `commit` 字段）——LEDGER 行的 `commit` 必须为 `null`

`G6.17` 要求「第 k 个 `r84-leg:` 提交的 blob == 最终前 k 行」⇒ 行与提交同一提交，而提交无法包含自身 sha，
所以行内 `commit` 只能为 `null`，由 `G6.10` 既有的 rule_8 消息回退反查提交。
`void_attempts[*].commit` 是**另一个字段**：它写该次作废尝试的 `r84-void:` 提交 sha（写终局行时已存在，非 null）。

### H-24（`phase_b` 的 B4/B5 顺序）——保留「FAIL 优先」

`verdict_rules_addendum_v84.NOT_PROVEN_triggers_add[0]` 说 Gate 0-X1 `instrument_limited` 会让
`concurrency_x1` 与 `soak` 同时 `NP-INSTRUMENT`；`phase_b` 的 B4（fail 条件）先于 B5（instrument_limited）。
rev12 **保留现行顺序**（更严的读法）：已成立的 FAIL 不得被 instrument 限制降级为 NOT_PROVEN。拒绝对调。

### H-25（Gate 0-REAL 继承，R1）——按字节继承 rev10，声明 + 逐文件 sha

`gate0/real-bodies/**` 按字节继承 `r84-rev10` 的采集件：**不重采、不覆盖**。
`source_epoch: r84-rev10`；`source_package_commit: ed9695f4fc28f7824430f21f405dcbcb7bb852f7`；
7 个文件（`manifest.json` + `records/G0-R{1..6}.json`，1,357 行 / 100,641 B）的逐文件 sha256 冻结在
`gate0/real-bodies/INHERITANCE.json` 与 `MANIFEST.sha256`，并由 `checks/check-pins.json` 的
`frozen_files` 经 G1.9/G1.12 校验。
**理由（R1(c)）**：继承件是**解析器一致性输入**（golden wire vectors），其作用是证明同一批字节在
rev10/rev11 的解析路径下得到相同结论；rev12 的改动集合是门与证据钉法，**掩码、entry 记账、cursor span
三个解析函数族一行不改**（`INHERITANCE.json.parser_fingerprint` 记录该前提）。因此这些向量仍然有效，
重采只会引入新字节、破坏跨纪元可比性。若将来必须改解析路径，必须重采并把 `source_epoch` 改写。

### H-26（退出码契约 0–6）——`PENDING_RERUN` 在自洽证据下不可达

`EXIT_BY_SEMANTICS` 是**总函数**（7 个语义都有码）：PASS=0、FAIL=1、CHECKER_ERROR=2、NO_LEGS=3、
DRIFT=4、NOT_PROVEN=5、PENDING_RERUN=6。`VERDICT`/`MERGE_ALLOWED`/`EXIT_SEMANTICS` 与退出码从**同一个
report 对象**派生；0 是唯一可合入的码。`PENDING_RERUN` 只在「其余检查行全 PASS 且槽位状态判 `accepted`」
时才会透传，而自洽证据下 `G2.17` 会先折叠它；因此 rev12 **不声称 6 不可构造**，只声称它在自洽证据下
不可达，且任何 5/6 都 `merge_allowed: false`。

### N7（删除死脚本）

`legs/scripts/arm_selfcheck.py` 已从包与 `legs/drivers.sha256` 移除：它 `import g0lib`（`gate0/scripts/`
在包内不存在）、docstring 引用的「protocol.md §3 rule 3」在 rev11 的 protocol/H-decisions 中不存在，
且没有任何门读它。删除不使任何检查变松。

## 2c. 协调者裁定 R1–R4（逐字原文）

> **R1（Gate 0-REAL 继承）**：`gate0/real-bodies/**` 在 rev12 中**按字节继承 rev10 采集件**，不重采、不覆盖。但必须：(a) 在 rev12 的 `H-decisions.md` 与包内显式声明 `source_epoch: r84-rev10`；(b) 冻结 `manifest.json` 的逐文件 sha256，并由 checker 的门断言校验（无校验则新增，等价严格）；(c) 设计里写清「继承件是解析器一致性输入，rev12 不改解析路径」的理由。

> **R2（重跑行语义）**：**作废尝试只出 `r84-void:` 提交、不写 LEDGER 行**；LEDGER 行只在终局尝试写一次，`rerun_index`/`void_attempts` 记在行内。**每次作废尝试一条 `r84-void:` 提交**（即 v1 的变体），因为只有这个粒度能让尝试次数与时序从 git 历史独立核对。核验者指出「每次尝试一个 `r84-void:` 提交」并非判据强制、存在更弱的相容变体——这是**生产者的选择**，不是判据放宽，设计里要把这句说明白。

> **R3（G2.15 下界）**：只用停顿时间下界（由 `b1_pacing` 的 `(blocks-1)*block_pause_seconds` 现算），**不加入测量时间**。理由：rev9 已因「会惩罚更快的候选」删掉 wall 之和判据。

> **R4（槽位耗尽）**：槽位耗尽**永远不得记为 PASS 或 `accepted`**；受影响检查记 NOT_PROVEN（`NP-VOID`）；最终判决仍走**有序** `gate_mapping`：任何硬 FAIL 优先于 NP-VOID；两路都 `merge_allowed: false`。设计要求给出一个可验证的构造，使「耗尽槽位」在 `slot_layout` 里只能落到 `void`（如 `void: "slot_exhausted"`），并补一条合成用例证明「耗尽槽位不可能产出 accepted/PASS」。

## 2d. 继承声明（机器可读）

```text
source_epoch: r84-rev10
source_package_commit: ed9695f4fc28f7824430f21f405dcbcb7bb852f7
source_manifest_sha256: 7830c33e3cf6bcbafb8861eba97587d79d7a9bfb87dab6990d1e18adb54e5370
declared_in: H-decisions.md (this file) + gate0/real-bodies/INHERITANCE.json
rationale: inherited as parser-consistency input; rev12 does not change the parsing path
```

`gate0/real-bodies/**` 在 `rev12/` 内**逐字节等于** `rev10/gate0/real-bodies/**`（7/7 `cmp -s` 为 0），
本文件与 `INHERITANCE.json` 是**声明**，不是重新采集。
