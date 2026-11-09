# r84 revision 9 — 执行轮披露记录（独立复验报告项 R1–R15）

- 角色：**执行（execution）**。本文件只记录「已知披露 → 操作影响 → 处置」，不作判决、不声明 campaign PASS。
- 依据：`/private/tmp/r84-rev9-verify/report.md`（900 行）与 `verdict.txt`
  `VERDICT: PARTIAL | READY_TO_MEASURE: yes | blockers=0 | items=15`。
- 采信方式：PARTIAL **原样采信**；0 阻断项允许开跑；15 项逐条落盘。**不推翻、不改写复验结论，
  不据此修改任何冻结文件或改判。**
- 冻结包：`$D/rev9/`（66/66 MANIFEST OK，本文件所在目录 `rev9-run/` 在冻结子树之外）。

## 0. 总则（对本轮所有条目的统一约束）

1. 判据、阈值、checker、`legs/plan.txt`、`legs/LEDGER.jsonl` 的**冻结字节一字不改**；任何文本
   修订都必须走「新冻结 + 新独立验证」，不在执行轮做。
2. 操作语义以冻结 `criteria.json` + 冻结 `checks/check.py` 为准；报告项与冻结文本冲突时，
   **按 checker 的实际判据执行**，并把冲突记录在案（R4、R14）。
3. 本轮不把任何 `NOT_PROVEN` 表述为 `PASS`；判决只认之后独立 verifier 的 `checks/check.py --legs` 输出。
4. `rev9/` 内 2 个 `.pyc`（R8）保持未跟踪、不入库；本轮所有 `git add` 只按显式路径，
   不使用 `git add -A`。

## 1. R1 — `deviations.md` D-24 与实际提交链不符

- **报告原文要点**（report.md:699-701、:859；deviations.md:634-647）：D-24 写「revision 9 的冻结记录在
  **三个提交**里定稿」「第 3 条是本 epoch 的冻结定稿提交；此后不再有任何改动触及 `rev9/` 的字节」。
  实际父链为 6 条提交（`be0dcbbb→a02e02b1→c4c0ecb3→36a0e365→bda9d396→79015b1a`），其中
  `bda9d396`（leglib 自定位 + freeze_commit 槽位）与 `79015b1a`（写回 `freeze_commit=bda9d396`）
  仍改动 `rev9/`（`leglib.py`、`freeze.json/txt`、`check-pins`、`drivers`、`MANIFEST`）。
- **对 campaign 的操作影响**：无。判据/阈值/checker/second_impl/plan 在 6 条提交之间 blob sha 恒定
  （report.md:804-822），冻结身份 `criteria_sha256=b0ba4820…`、`frozen_at_utc=06:48:58Z` 未变；
  `freeze_commit=bda9d396` 是 HEAD 祖先（G6.12 可满足）。
- **处置**：仅记录。**不修订 D-24、不改写 `deviations.md`**；执行轮以 `freeze.txt`/`freeze.json` 的
  实测值为身份来源。

## 2. R2 — 设计正文尺寸不符未登记

- **报告原文要点**（report.md:141-142、:860）：规划回传 233 行 / 33,083 B，实际归档
  `rev9/design/r84-rev9-criteria-design.md` 为 **232 行 / 31,452 B**；归档副本与 `.peri/plans` 原件
  `cmp` 逐字节相同、结构完整（A–G 七节 + §0 + §H 15 问 + Critical Files 5 条路径）；该尺寸差在
  `deviations.md` 与 rev9 文档中无任何记录。
- **对 campaign 的操作影响**：无（设计正文不是测量输入，`MANIFEST.sha256` 校验 66/66 OK）。
- **处置**：仅记录。不改设计归档、不补写偏差条目（那会改 `rev9/` 字节）。

## 3. R3 — `frozen_at_utc` 之后仍有定稿提交，无 refreeze 声明

- **报告原文要点**（report.md:628-631、:861）：`frozen_at_utc=2026-11-09T06:48:58Z`，而最终包在
  06:51–06:54 之间又被改了 5 次（drivers 重钉 ×3、MANIFEST、D-20…D-24、leglib、freeze_commit 写回）；
  没有任何 `refreeze` / `metadata_writeback` 声明，只有提交信息与 H-decisions 偏差 #4 的局部说明。
- **对 campaign 的操作影响**：时间序仍成立——`frozen_at_utc` 早于任何 rev9 测量腿（0 腿），
  G6.4 以 `frozen_at_utc` 比较第一条腿 `start_utc`（`checks/check.py:2573-2589`），本轮不会触发。
- **处置**：仅记录。不改时间戳、不改冻结记录。

## 4. R4 — `identity.fixture.rule` 与 `void_conditions[3]`/`retest_rule`/checker 冲突（**操作语义已定**）

- **报告原文要点**（report.md:440-443、:862）：`criteria.json:688` 的 `identity.fixture.rule` 仍写
  「L1 必须核对 row_count（40），出现 `row_count_mismatch` 即**作废该腿**」；而 rev9 的
  `void_conditions[3]` 已收窄为「fixture 不完整（`fixture.complete != true` 或 seed 行数/字节数不符）」，
  `retest_rule` 只认 `performance.void_conditions` 列表，checker 的 `classify_record` 把
  `row_count_mismatch` 归为 **fail**。三者互相冲突，存在被引用来 void 一条 L1 腿的空间。
- **操作语义（按复验结论执行）**：`row_count_mismatch` 在完整 fixture 下是 **FAIL**，不是 VOID；
  **不重跑、不洗掉**，原样保留并按 FAIL 计入该场景。理由：`criteria.json` 的 `void_conditions`
  列表是 `retest_rule` 的唯一依据，`identity.fixture.rule` 不在该列表内；修改已冻结文件会破坏
  `MANIFEST`/冻结绑定，任何文本修订必须走新冻结 + 新独立验证。
- **执行侧注意到的实现事实（只记录，不修改）**：冻结驱动 `legs/scripts/legrun.py:589-591` 仍会在
  L1 `rows != fixture.list_threads` 时把 `row_count_mismatch` 追加进 `void_reasons`，使该腿
  `meta.status=VOID`。这与上述操作语义不一致。本轮处置：**若该条件出现，立即停止 campaign、
  保留现场、按 FAIL 语义上报协调者**（不自行重跑、不手改 plan/LEDGER），由协调者裁定后续。
- **处置**：不手改冻结文件、不改判据、不把 FAIL 改写成报告项。

## 5. R5 — G2.13 id 碰撞

- **报告原文要点**（report.md:869）：rev9 新增的「禁止顶层 `-rerunN`」与 rev8 的身份一致性检查
  共用 `G2.13` 编号；两条都求值，但 checker 输出中不可区分（一次运行出现两行 `G2.13`）。
- **对 campaign 的操作影响**：无（都属门禁侧；本轮不新建任何 `-rerunN` 顶层目录）。
- **处置**：仅记录。

## 6. R6 — 两实现在非 Hrana 合法域分歧

- **报告原文要点**（report.md:537-541、:863）：在**非 Hrana 合法域**（数字/对象型 `baton`、
  字符串型 `query_duration_ms`、对象型 `last_insert_rowid`），`checks/check.py` 与
  `checks/second_impl.py` 行为不同（自写差分 400 例 40 mismatch）；`second_impl._maskable` 的
  docstring 声称「check.py applies the same rule」不成立。合法域（Hrana 形状）300/300 三方一致。
- **对 campaign 的操作影响**：无——平台在合法域只产生合法形状；畸形回复下 rule_6 的
  「两实现不一致」不会被自动发现，属**检测覆盖缺口**，不是放宽。
- **处置**：仅记录。

## 7. R7 — `second_impl.py --crosscheck` 是空操作

- **报告原文要点**（report.md:542-543、:871）：`second_impl.py` 无 `__main__`、无输出、rc=0；
  执行者此前报告的「`second_impl --crosscheck` rc=0」是空转。真正的对拍是
  `checks/check.py --crosscheck`（复验者已跑，X1–X7 PASS）。
- **对 campaign 的操作影响**：无。本轮不把 `second_impl --crosscheck` 当作证据引用。
- **处置**：仅记录。

## 8. R8 — `rev9/` 内有 2 个 gitignored `.pyc`

- **报告原文要点**（report.md:63、:872）：`rev9/legs/scripts/__pycache__/leglib.cpython-314.pyc` 与
  `rev9/scripts/__pycache__/make_rev9_freeze.cpython-314.pyc`，gitignored、未跟踪、未进 MANIFEST，
  mtime 14:54（早于复验会话）。
- **对 campaign 的操作影响**：无；但**绝不入库**。本轮所有提交只显式 `git add` 目标路径；
  `.pyc` 一律不加 `-f`。
- **处置**：保持原样（未跟踪），不删除、不提交。

## 9. R9 — 报告表中 4 个文件的行/字节数过期（sha256 一致）

- **报告原文要点**（report.md:791-800、:873）：`rev9/freeze.json` 声明 183/7020、实测 **184/7083**；
  `rev9/freeze.txt` 121/8500 → **122/8555**；`rev9/legs/drivers.sha256` 32/3451 → **31/3381**；
  `rev9/MANIFEST.sha256` 66/6145 → **66/6231**。四者 sha256 与冻结记录一致。
- **对 campaign 的操作影响**：无（`MANIFEST.sha256` 自校验 66/66 OK；`drivers.sha256` 27/27 sha 匹配）。
  本轮身份核对一律以 **sha256** 为准，不引用行/字节数。
- **处置**：仅记录。

## 10. R10 — `check.py` 含 1 处 `eval()`

- **报告原文要点**（report.md:577-580、:874）：`check.py:3238` 的 `eval_assertion`（附录 C 断言求值，
  `__builtins__={}`），rev8 已存在；A03 已证明该 eval 不能自证（root 变异会翻转判决）。
- **对 campaign 的操作影响**：无。执行轮不执行/不改写 checker 的求值路径。
- **处置**：仅记录。

## 11. R11 — 环境残留（非本轮、非 r84）

- **报告原文要点**（report.md:766、:875）：一个 r81 worker 进程常驻
  （`/private/tmp/r81v2/target-cand/release/peri-loom-v1 owned-worker … 127.0.0.1:60126/60128`），
  端口在测量段之外；`peri-r71-diag` 容器保持 Up（复验者未触碰）。
- **对 campaign 的操作影响**：r81 进程不监听 25000–25083，但会占用 CPU/内存；本轮测量期间
  **不停止、不重启**它（禁改既有现场），只在每腿 `meta.host.load_avg` 与预检里记录宿主状态。
- **处置**：仅记录；不触碰 `peri-r71-diag`、不重启 Docker daemon、不 prune。

## 12. R12 — Gate 0-BYTE 的字节样本是脚本合成的

- **报告原文要点**（report.md:506-507、:864）：`gate0/byte-spans/` 的样本是脚本按 rev8 字节反解的
  B1/F1 形状夹具（manifest 自述「不是新抓的 body」）；真实 F1/L1/B1 响应体的掩码尚未实证。
  G5.7 对未知差异 fail-closed。
- **对 campaign 的操作影响**：真实腿的 `response_masked_sha256` 由本轮的 `legrun.py`/harness 现场计算
  （`raw.jsonl` 每样本携带），G5.7 会在真实数据上独立复核；若真实响应形状超出闭集，门会 fail-closed，
  届时按 FAIL 保留、不补跑、不改判。
- **处置**：仅记录；本轮不重构 Gate 0 证据。

## 13. R13 — B1 pacing 是已披露的测量条件变更

- **报告原文要点**（report.md:201、:876）：B1 的 3 块 × 20 样本 + 块间 2.0 s 是**测量条件变更
  （pre-freeze）**，不是阈值/样本量/配额变化；`criteria.json performance.b1_pacing`、
  `protocol.md §5`、`legrun.py B1_PACING_*`、`thresholds.json derived_limits.b1_pacing` 四处一致；
  每块准入 ≈441 次 < 令牌桶 500。
- **对 campaign 的操作影响**：直接决定 B1 腿的运行方式——本轮**严格按冻结值执行**（3×20、块间 2.0 s、
  warmup 1、payload probe 置于最后一块之后并间隔 2.0 s），运行中**不得**调整块大小或停顿。
- **处置**：按冻结值执行，并在 campaign 记录中说明该口径与 R-7 类口径差异（B1 仍是每臂每轮 4 腿 × 60
  timed 样本，块内样本内容/顺序/统计口径不变）。

## 14. R14 — `void_reasons` 不校验闭集

- **报告原文要点**（report.md:414-415、:877）：checker 只要求 `void_reasons` 非空（`check.py:2765`），
  不校验其是否属于 `void_conditions` 闭集；把「性能不达」写成 void 的重跑无法被机器发现。
- **对 campaign 的操作影响**：这是**机器可被绕过的通道**，因此本轮给自己加一条执行纪律：
  **只在 `performance.void_conditions[0..8]` 列出的条件出现时才允许重跑**；任何 VOID 都**先停止并上报**，
  不自行补跑（见 R4 的同一纪律）。
- **处置**：仅记录 + 执行纪律，不改 checker。

## 15. R15 — H-decisions 偏差 #4 措辞与 `freeze.txt` 不一致

- **报告原文要点**（report.md:473、:878）：H-decisions 偏差 #4 说「`freeze.txt` 只记录内容文件身份，
  不记录自身与所在提交的哈希」，但 `freeze.txt:23` 实际记录 `freeze_commit=bda9d396…`。
- **对 campaign 的操作影响**：无。身份读取以 `freeze.txt` 的实际字段为准
  （`leglib.frozen_field` 读 `freeze_commit` / `freeze_tag_object`）。
- **处置**：仅记录。

## 16. 复验报告中与本轮执行直接相关、需要携带的已知缺口

以下不是新的报告项，而是 report.md §5「未验证项 / 残余风险」中会影响执行叙述的条目，执行轮**原样携带**：

1. 真实链路上的 G5.8 / G6.14 / G6.15 / G2.13 从未在真实 84 腿数据上跑过（复验时 0 腿）——本轮将是第一次。
2. Gate 0-BYTE 的字节样本是合成的（= R12），真实响应体掩码只能靠 G5.7 fail-closed 兜底。
3. 本轮不重跑 crash / 掉电 / SIGKILL 场景（那是崩溃恢复 CR 子集，不属于这 84 条性能腿）。
4. 两实现只在合法 Hrana 域一致（= R6）。
5. `void_reasons` 不校验闭集（= R14）。
6. R3 的冻结定稿时序若被协调者按硬要求裁定，会升级为阻断——本执行轮无权裁定，照冻结包执行并如实回传。
7. `payload_probe.byte_identity` 的三态依赖驱动写入，复验者未在真实数据上验证 `comparisons` 形态；
   本轮每腿都在 `meta.json.payload_probe` 留下实测值，供 verifier 复核。

## 17. 执行轮自加的、不改变判据的纪律

1. 逐腿检查 `meta.json.status`；**出现 `VOID` 立即停止**（同槽位不自行补跑），保留现场并上报
   触发的腿、`void_reasons`、`void_conditions` 对应项、证据路径。
2. 出现 `5xx` / `outcome_unknown` / `503` / `audit_unavailable` / 审计链不连续 ⇒ 按 FAIL 保留、
   **不补跑洗掉**，原样上报。
3. 不并行跑镜像构建、CI 或其他重负载；测量期间只做只读监控。
4. 不改 `rev9/` 冻结文件；`legs/LEDGER.jsonl` 只经 `legs/scripts/r84_campaign.py` 的协议路径追加。
5. 本文件不作为 campaign 判决；判决由之后的独立 verifier 给出。
