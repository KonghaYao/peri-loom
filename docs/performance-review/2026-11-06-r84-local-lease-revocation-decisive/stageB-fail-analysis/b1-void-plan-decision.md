# r84 B1 VOID 决策简报

> 只读分析（2026-11-06）。未跑性能腿、未起停容器、未做 git 写操作、未改任何冻结件/证据。
> 路径缩写：`$D` = `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`。
> 行号均为当前工作区实测；`check.py` 的函数级结论用 `PYTHONDONTWRITEBYTECODE=1 python3 -B` 直接调用冻结代码得到（只读）。

## 0. 结论摘要（直答）

1. **现在不能“合规重跑”**。三条独立阻断：(a) 冻结文本没有定义重跑布局/端口/LEDGER/提交形态，唯一字面布局与 checker 的 G2.8/G2.9/G2.11/G2.12 冲突（§2.2），且驱动未实现（§3.1–3.3）；(b) 第 33/34/35 腿在冻结分类下**三条都含 fail 记录**（各 19 条 `row_count_mismatch`），B1 门当前机械结果是 **FAIL**，不是 VOID（§2.6）；只重跑第 33 腿不改变结论。
2. **“34/35 两条腿 OK”不成立**：它们计时样本里没有 429，但各有 19 条 `outcome=mismatch / error_code=row_count_mismatch`；冻结 §1.3 的兜底行把“其余（outcome!=ok 或 error_code!=''）”判 **fail**（`r84-criteria-delta.md:335`），`check.py:1326-1355` 逐字实现。report 里的 22/25 次 `rate_limit` 是平台计数器，不是计时样本状态（§3.4）。
3. **根因是判据层，不是驱动层**：B1 从 R83 的 2 腿×20 上调到 4 腿×60（`criteria.json:1695`），但每腿 60 样本 × ≈22 次准入 ≈ 1,320 次，远超 500-token 桶（`criteria.json:691`；`admission.go:154/216-229`）。R83 的 20 样本 × ≈25 = 506 恰好落在 500 + 0.06 s refill 边缘（R83 leg meta：admitted 506 / rejected 0），60 样本必然越界；第 25 个样本起出现异常，与桶耗尽点精确吻合（§3.5）。
4. **另有一个与 B1 无关的硬阻断**：冻结 checker 的 G5.7 要求每个 scenario 的 raw `response_bytes` 恒定；真实 F1 json（309–325）、L1（15,624–15,638）天然随 `query_duration_ms` 位数变化，当前 35 腿直接判 **G5 FAIL → 整轮 FAIL**（§2.7）。因此**任何 84 腿 campaign 在当前 checker 下都无法 PASS**，revision 9 不可避免。

## 1. 冻结文本（逐条引用）

**1.1 `void_conditions`（9 条，`criteria.json:1970-1979`）**
- [0] `出现 409 session_moved…`（:1971）
- [1] **`出现 429 或任何配额拒绝（含 pipeline 内 quota_exceeded）`**（:1972）← 本次事件；是 void，不是 FAIL
- [2] launcher-stop 非 clean / unresolved / docker stop 非 0（:1973）
- [3] fixture 不完整或 L1 row_count_mismatch（:1974）
- [4] 响应字节与参考值不符（掩码 query_duration_ms 后逐字节相同）（:1975）
- [5] 二进制/launcher sha 不符（:1976）；[6] 卷或端口复用（:1977）；[7] 观测器误开（:1978）；[8] worker environ 不符（:1979）
- 索引说明见 `:1985`：429 仍为 `[1]`；revision 5 已把“审计链不连续”移入 fail。

**1.2 `retest_rule`（`criteria.json:1968`，逐字）**
> “补跑**只**用于 `performance.void_conditions` 列出的条件（…429 = `void_conditions[1]`）。…同一槽位最多 2 次重跑（共 3 次尝试）；第 3 次仍作废 → 该场景判 NOT_PROVEN（void_exhausted）。**补跑必须同参数、同顺序、新栈新卷**；作废腿的原始数据全部保留。性能数值不达阈值**不得**通过补跑重判。”
- 补充：`void_conditions_v84` 增加 V11/V12（`criteria.json:2326-2341`）；`retest_rule_addendum` 把并集解释为可重跑（`:2488`），并明确 **V10 不是 void、不得重跑**。

**1.3 `void_procedure`（`criteria.json:1986`，逐字）**
> “每条腿开始前检查全部前置条件；运行中一旦命中 void 条件，立即标记该腿为 void，把原始数据整体移入 `legs/<leg>/void/` 保留，然后在报告里列作废原因与重跑序号。**fail_conditions 命中不进入本流程**：它是 FAIL，原样保留并判该场景 FAIL。”
- 它**只**规定了“原始数据移入 `<leg>/void/`”与“报告列重跑序号”。**没有**规定：重跑目录名、重跑端口、`rerun_index` 之外的 meta 字段、LEDGER 行形态（新增/替换/移动）、`r84-leg:` 提交消息形态。V12 只说“新 rerun_index；旧腿原样保留”（`:2338`）。
- 全文检索 `rerun`：`criteria.json` 无第二处定义重跑布局；`plan.py:72` 硬编码 `rerun_index=0`、`:81-90` 每次重生成覆盖 `plan.txt`。

**1.4 判决/合入（`criteria.json`）**
- `NOT_PROVEN` 不得表述为 PASS，**r84 中一律不得合入**（`:1957`）；`merge_policy_override_v84`（`:746-755`）优先级高于 `verdict.round_rules`，`merge_permitted()` 只对 `("PASS", [])` 返回 true（`check.py:3416/3522-3523`）。
- `NOT_PROVEN_triggers`：同一槽位作废达重跑上限 2 次 ⇒ `NP-VOID`（`:1960`）；原因闭集见 `statistics_v84.not_proven_reasons`（`:2273-2281`，NP-VOID :2275）。

**1.5 B1 定义与门（`criteria.json`）**
- scenario：`id=B1.batch-20`、`protocol=json-pipeline`、`arms=[C,F]`、`timed_samples_per_leg=60`、`legs_order_round1=[C,F,F,C]`（`:1513-1527`）。
- `gates.non_inferiority_latency.rule_b1`：`gate_sample_set` = 该轮该臂 4 条腿 × 60 = 240 条 timed（`:1762`）、`timed_samples_per_leg=60`（:1763）、`legs_per_arm_per_round=4`（:1764）；门规则 tm10/p50/p75/尾率（:1766-1771）。
- B1 只在 `non_inferiority_latency` 这道门里被消费（`rule_dispatch` `:1747`）；`performance.scenarios` 不要求 refill/间隔/pacing，**没有**任何 B1 pacing 条款。
- 配额：`quotas.mode=平台默认值，不放宽`，`requests_per_second=500`（`:684-693`，rps :691）；`protocol.md:43` 重复同一组值。

**1.6 提交/腿账本（`criteria.json`）**
- `rule_8_commit_message`：`^r84-leg: leg_id=(?P<leg>[a-z0-9-]+) scenario=… index=(?P<i>[1-4]) criteria_sha16=… freeze=…$`（`:2374`）。`-rerun1` 可匹配 leg_id，但 `index` 仍只能 1–4。
- `preregistration_v84.rule_3b_feasibility`：包装器必须在 commit 返回后才开始下一腿（`:2368`）。

## 2. checker 的腿计数与 verdict 机械后果

**2.1 腿发现是按目录，不是按 plan 槽位**
- `discover_legs` 只扫 `legs/` 一层、跳过 `_` 前缀、要求目录内有 `leg.txt`（`check.py:1101-1120`）；`void/` 子目录不会被扫到。`Leg.rerun_index` 读 `meta.rerun_index`，缺省 0（`:1073-1076`）。checker 不读 `plan.txt`、不读 LEDGER 的 status。

**2.2 G2.8–G2.12（`check.py:2676-2752`；规范见 `checks/README.md:142-148`）**
- G2.8：每 scenario 总腿数 == `rounds × arms × legs_per_arm_per_round`（:2683-2691）。
- G2.9：`len(discover_legs) == derived.campaign_legs_total`（84）（:2693-2695）。
- G2.10：每腿 `phase=="timed"` 样本数 == 冻结值（B1=60）（:2697-2729）。
- G2.11：每个 `(scenario,arm,round)` 内 `leg_index` 排序后必须等于 `1..n`（:2731-2740）。
- G2.12：每个 `(scenario,round,arm)` 腿数 == `per_arm_per_round`（B1=4）（`:2649-2674`、`:2742-2752`）。
- **额外重跑目录 + 额外 LEDGER 行 + 额外提交**：腿数 85、B1 9、cell 5、indices `[1,1,2,2,2]` ⇒ **G2.8/G2.9/G2.11/G2.12 全 FAIL**；G2.10 仍 PASS（新腿 60 样本）。G2 FAIL 在 `gate_mapping` 步骤 (2) 折叠为 `NOT_PROVEN(NP-VOID)`（`:3484-3493`）——但前提是 performance 不是 FAIL（本事件已是 FAIL，见 §2.6）。
- **按 1.3 字面原地重跑**（同一 `<leg>` 目录、旧数据进 `<leg>/void/`、新 raw 在根）：G2 全 PASS。这是唯一与 checker 兼容的布局。

**2.3 G6.8–G6.13（`check.py:2110-2345`）**
- G6.8：LEDGER 每行必须对应一个已发现腿，且 `raw_sha256` 等于实测；**duplicate leg_id 直接 FAIL**（`:2121-2123`、`:2155-2159`）。所以不能“旧行保留 + 新行同 leg_id”。
- G6.9：`start_utc` 严格单调（`:2161-2177`）。原地重跑若保留第 33 行位置，会把新时间插到 34/35 之前 ⇒ FAIL；必须把该行移到 35 之后。
- G6.10：每行提交的 committer time 必须落在 `[end_utc, 下一腿 start_utc)`（`:2180-2281`）；移动行会改变相邻窗口，可行但需逐条核对。
- G6.11：消息语法 + `scenario/arm/round/index` 与 meta 一致（`:2283-2306`）；不比对 `criteria_sha16/freeze` 字面值。
- G6.12：所有腿的 `criteria_commit` 必须是**单一值**且是 HEAD 祖先（`:2308-2326`）⇒ 新冻结会使旧 35 腿与新腿的 criteria_commit 不同，直接 `NP-INSTRUMENT`（不是 FAIL，但阻止 PASS）。
- G6.13：`freeze_tag_object`（`:2328-2341`），不受影响。
- **额外腿的 G6 结论**：若额外腿使用新 leg_id、LEDGER 行 `raw_sha256` 正确、行按 `start_utc` 追加、`r84-leg:` 提交落在 `[end_utc, 下一腿 start_utc)` 且消息字段与 meta 一致，则 G6.8/G6.9/G6.10/G6.11/G6.12/G6.13 **可 PASS**（G2 仍 FAIL，见 §2.2）；若复用同一 leg_id 则 G6.8 duplicate 直接 FAIL，漏行则 G6.8 missing 直接 FAIL。

**2.4 checker 没有“取最后一次重跑”的语义**
- `_void_and_fail` 对腿集合**逐腿全量**分类，`_round_verdict_flags` 只看 `max_rerun` 与是否存在 void（`check.py:1362-1383`）。保留旧 void 腿 + 新增干净重跑腿 ⇒ `voids` 非空、`max_rerun=1` ⇒ `rerun_pending=True` ⇒ **永远 PENDING_RERUN**；若 `rerun_index=2` ⇒ `slot_exhausted=True` ⇒ **NP-VOID**。checker 不会“选最后一次”。

**2.5 phase B/C/D（`check.py:1677-1697`、`:1740-1751`、`:1754-1768`）**
- 第 1 步 `fail_records` ⇒ **FAIL**；第 2 步 `slot_exhausted` ⇒ NP-VOID；第 3 步 `rerun_pending` ⇒ **PENDING_RERUN（不是判决）**。
- 门级：任一轮 FAIL ⇒ FAIL；任一轮 PENDING ⇒ PENDING；PENDING 在 `phase_d` 继续传播，`gate_mapping` 只在 `("PASS",[])` 时允许合入（`:3522-3523`）。
- 所以“接受 VOID 不重跑”的机械结果不是 `NOT_PROVEN(NP-VOID)`，而是 **PENDING_RERUN（无判决、不可合入）**；只有“重跑两次仍 void（rerun_index=2）”才是 NP-VOID。

**2.6 当前 35 腿的实跑结论（冻结代码）**
```
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "import check as C; ..."
classify_leg('b1-json-pipeline-c-r1-1') = {'good':40,'void':1,'fail':19}
classify_leg('b1-json-pipeline-f-r1-1') = {'good':41,'void':0,'fail':19}
classify_leg('b1-json-pipeline-f-r1-2') = {'good':41,'void':0,'fail':19}
_r1 latency 全集 _round_verdict_flags(...) = {'fail_records':[...c-r1-1:19, f-r1-1:19, f-r1-2:19], 'rerun_pending':True, 'complete_valid_set':False}
phase_b('non_inferiority_latency', r1) -> FAIL  |  evidence="B1 fail-class record: [...]"
```
⇒ 第 33 腿的 1 条 void 被它自己的 19 条 fail 和另两腿的 38 条 fail 完全盖过；**重跑第 33 腿（哪怕是完美的一次）也不会改变 B1 门的 FAIL**，因为 34/35 的 fail 记录不是 void、`retest_rule` 明确不允许 fail 补跑（`:1968`、`:1982-1983`）。

**2.7 G5.7：与 B1 无关的独立阻断（`check.py:1938-1957`）**
- 代码要求“每个 scenario 的所有 raw `response_bytes` 去重后只能有 1 个值”，否则 G5 FAIL；G5 FAIL 在 `gate_mapping` 第 (1) 步 ⇒ **整轮 FAIL**（`:3474-3482`）。
- 直接对现有 35 腿调用 `g5_safety`：`G5.7 FAIL`；实测每 scenario 的去重值：
  `B1.batch-20|json-pipeline` 112 个（211…5085）；`F1.select-1|json-pipeline` 6 个（309,310,311,312,324,325）；`L1.list-20` 5 个（15624…15638）；protobuf 1 个（40）。
- F1/L1 的变化主要来自 `query_duration_ms` 的位数（F1 的 324/325 对应 0.010166 等更长数字），冻结文本的本意是**掩码后**比较（`void_conditions[4]` `:1975`；`protocol.md:279`）。G5.7 没有做掩码，且该要求不在 criteria / `checks/README.md` 中；R83 的 checker 没有这条检查。⇒ 这是 r84 checker 的实现缺陷，必须新冻结修。

## 3. 驱动/harness 实际行为与缺陷定位

**3.1 B1 采样循环没有间隔（`legrun.py` + `runner.py`）**
- B1 的样本量常量：`SAMPLES[("B1.batch-20","json-pipeline")] = 60`（`legrun.py:49`）。
- 计时入口：`Runner(..., samples=samples, concurrency_requests=50)`（`legrun.py:469-472`），无 sleep、无 pacing。
- harness 的 `_run_standard` 只是 `for sample_index in range(1, count+1): _request_once(...)`（`scripts/perf-reliability/issue28/runner.py:141-163`），**没有任何样本间隔**；`_pipeline_requests` 对 batch 场景生成 `batch_size` 条 execute + 1 条 close（`runner.py:629-648`），B1 的 `batch_size=20`、`expected_rows=20`（`contract.py:143-153`）。
- 冻结 protocol 的逐腿流程（`protocol.md:114-142`）只规定 harness 命令行与“腿之间 ≥2 s”，**没有** B1 样本间隔；`criteria.json` 的 B1 scenario 与 `rule_b1` 也没有 pacing。⇒ 驱动是**忠实实现**了冻结 protocol；缺陷在判据层（60 样本 vs 500 rps），不在驱动。

**3.2 `legrun.py` 的每腿合法性检查漏了 B1 mismatch**
- 只检查：timed 中 `status==429`、`outcome=="expected_limit"`、`error_code in (quota_exceeded,session_limit,concurrency_limit)`、`status>=500/outcome in (...http_error...)`、`session_moved/409`（`legrun.py:532-547`）；**只有 L1** 检查 `item.rows != fixture.list_threads`（`:548-549`）。
- ⇒ B1 的 19 条 `row_count_mismatch` 不进入 `void`/`fail` 列表，`meta.status=OK`（`:626-632`），与冻结 §1.3 的 fail 分类矛盾。

**3.3 campaign 不检查 legrun 退出码**
- `r84_campaign.py:293-300` `subprocess.run(... check=False)` 后只做 `check_scenario_stamp` 与 `append_ledger`，**不读 `run.returncode`、不读 `meta.status`**；第 33 腿 VOID 后继续跑 34/35。`append_ledger` 也不拒绝 VOID 腿。

**3.4 第 34/35 腿的 raw 证据**
- `b1-json-pipeline-f-r1-1/raw.jsonl`：60 条全 `phase=timed`；`status` 全 200；`outcome` = ok 41 / **mismatch 19**；`error_code` 19 条 `row_count_mismatch`。
- `b1-json-pipeline-f-r1-2`：同形（ok 41 / mismatch 19）；`b1-json-pipeline-c-r1-1`：ok 40 / mismatch 19 / **status=429 一条**（sample_index 35，`quota_exceeded`，duration 149.7 ms）。
- 平台计数差分（`meta.metrics_before/after`）：三条腿 `rejected_requests_total` 分别 +24/+22/+25，全部 `{"rate_limit":…}`；但这些拒绝**没有**以 429 形式落在 34/35 的 timed 样本里。
- ⇒ 按冻结 §1.3，34/35 是 **fail 腿**；“OK”只是 `legrun.py` 的粗判据（§3.2）。`check.py` 的 G5.1–G5.6 不检查 row mismatch，所以它不会被 G5 抓到；它由 B1 门的 phase_b 第 1 步抓到（§2.6）。

**3.5 配额与速率的可复算估算**
- 令牌桶：每个 project 初始 `tokens = RequestsPerSecond = 500`，refill `elapsed × 500/s`，上限 `max(accrued, rate)`（`prototypes/v1/platform/admission.go:154`、`:216-229`；`criteria.json:691`、`protocol.md:43`）。
- 每样本准入：1 open + 20 statement + 1 close ≈ **22**。leg 33 metrics：open +63 / statement +1,240 / close +62；其中 payload probe 3 条 pipeline（每条 20 execute+close，约 66 次准入）在计时 pass 之后，计时 pass ≈ 1,275–1,320 次。
- leg 33：`timed_seconds=1.47`、`admitted +1,341`、`rejected +24` ⇒ 平均 ≈ **912 次/s**，约为 refill 的 1.8 倍。前 24 个样本 × ≈22 ≈ 528 次，正好耗尽 500 桶 + 前 40 ms 的 refill；**第 25 个样本是第一条异常样本**（三条腿皆同）。
- R83 对照：20 样本 × ≈25 = **506** 次、`timed_seconds=0.06`、`rejected=0`（`/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/legs/b1-json-pipeline-C-r1-1/meta.json`）⇒ 20 样本恰在桶 + 30 token 的边缘。
- 若要“同参数、不拒绝”，采样间隔需 ≥ 22/500 = **44 ms**（工程上取 50 ms），60 样本的计时窗 ≥ **2.6–3.0 s**；不改变样本量/阈值/统计量。

**3.6 19/18 行响应的形态（机制未定）**
- 19 行样本：HTTP 200、`rows=19`、`response_bytes≈4822`（20 行为 5027）；18 行样本同理。raw 中没有 `outcome=="error"` 或 `error_code=="quota_exceeded"` 的条目 ⇒ 平台返回的是**缺少 1–2 个 execute entry 的正常 200 响应，且没有 error entry**。
- 缺失行数与平台拒绝数近似（leg 33：19 条 mismatch 样本共缺 17×1 + 2×2 = 21 行，另 1 条整请求 429 样本缺全部 20 行，而平台拒绝 24 次；34/35：20/22 与 22/25），且首次出现在桶耗尽样本 ⇒ 与配额拒绝强相关。
- **但具体代码路径未定位**：statement 级拒绝本应返回 `hranaReply{status:429, code:"quota_exceeded"}`（`hrana_gateway_response.go:143-160`、`hrana_http.go:956-985`、`hrana_http.go:1082-1095`），pipeline 会追加 `type:"error"` entry（`hrana_http.go:509-516`），harness 会记为 `outcome=error` ⇒ void。实际没有。必须先在低配额下用单条 20-execute pipeline 复现，确认是平台静默丢 entry（候选缺陷）还是 adapter 组装缺陷；**在复现前不应以“重跑”掩盖**。

**3.7 缺陷归属**
- **判据层**：B1 60 样本/500 rps 的冲突（`criteria.json:1695/691`）；`void_procedure` 未定义重跑布局；G5.7 过严；§1.3 把 harness 的 `expected_rows` 结果直接映射为 fail，但 `expected_rows=20` 只写在 repo harness（`contract.py:151`），不在 criteria。
- **驱动层**（可修、不触碰冻结件，但不能解决根因）：`legrun` 不检查 B1 row mismatch；`r84_campaign` 不检查 legrun 退出码/meta.status；无 rerun 自动化（BLK-6 明示）；`plan.py` 只产 `rerun_index=0`。

## 4. 路径比较

| 路径 | 改冻结件？ | 重跑范围 | 预计墙钟 | 主要风险 | 能否得到可合入判决 |
|---|---|---|---|---|---|
| **P1 字面原地重跑**（旧数据→`<leg>/void/`，同 leg_id/index，`rerun_index=1`，新 run dir/端口，改写并移动 LEDGER 行） | 否（驱动+手工+deviation；端口需协调者分配） | 仅第 33 腿（1 次；最多 3 次尝试） | ≈1 分钟 | 34/35 仍有 38 条 fail ⇒ B1 门仍 **FAIL**；重跑仍受 500 桶约束（重掷骰子）；必须手改 LEDGER（作业卡 §12.4 禁止） | **不能** |
| **P2 重跑 + B1 pacing**（每样本 ≥44–50 ms 或恢复 n=20） | **是**（protocol/criteria 新冻结） | 全部 16 条 B1 腿 | ≈5 分钟（+复验） | pacing 改变计时窗；n=20 削弱 B1 功效（MDE 按 n=60 披露）；G5.7 仍在 ⇒ 整轮 FAIL | **不能**（除非与 P3 合并） |
| **P3 revision 9（判据+checker 修正）** | **是**（criteria/protocol/check.py，新冻结+独立复验） | 至少 16 条 B1；若 G6.12 要求单一 criteria_commit 则 84 腿 | 测量 ≈25 分钟（35 腿/605 s ⇒ 17.3 s/腿，84 腿 ≈24 min）；冻结+复验数小时–数天 | 事后改判据观感；必须预注册、无测量后调阈值；G6.12 的 carry-over 需新规则 | **唯一可行** |
| **P4 接受 VOID 继续 36–84** | 否 | 剩余 49 腿（84−35） | ≈14 分钟 | 机械结果 **FAIL**（34/35 的 38 条 fail + G5.7），不是 NP-VOID；后续 13 条 B1 腿大概率再添 fail；无合入通道 | **不能** |
| **P5 额外 rerun 目录 + 让 checker 取最后一次** | **是**（checker 补丁；否则 G2.8/9/11/12 FAIL） | 同 P2 | 同 P2 | 额外腿使 `gate_sample_set` 变成 300 而非 240（统计量变化）；需重定义 G2/G6 | **不能（现状）** |
| **P6 只改配额/样本量**（500→更高，或 60→20） | **是**（quota 在 criteria:691，样本量在 :1695/:1762-1764） | 同 P2 | 同 P2 | 提高配额改变“生产默认”语义；降样本量削弱功效；**高成本**，且仍不能单独解决 G5.7 | **不能（除非与 P3 合并）** |

补充：P1/P2/P4 都不触碰 `check.py`，而 G5.7 在 F1/L1 上已 FAIL ⇒ 无论 B1 怎么处理，**当前冻结下都拿不到 PASS**。所以任何“只处理 B1”的方案都只是局部修补；P3 是唯一能闭合整轮的路径（B1 + rerun-aware + G5.7 一并处理）。

**事后改判据风险**：P1/P4 = 无（不改判据）；P2/P6 = 中（改测量程序/数量，必须在第一条新腿之前预注册并披露旧数据不可复用）；P3 = 高（改 checker 语义与重跑账本），必须以“新冻结在任何新测量腿之前完成 + 独立复验 + 不引用旧测量的选择性结果”约束；任何“先看数据再改判据”的路径都不可接受。

## 5. 推荐路径与理由

**推荐 P3（revision 9，先停跑）**。理由：(a) 34/35 的 fail 记录使 B1 门已 FAIL，P1 的 VOID 重跑在数学上不可能修复；(b) G5.7 已使当前 checker 无法通过任何真实 campaign，revision 9 不可避免；(c) 只有新冻结能合法地同时修 B1 pacing/样本量、rerun 账本、G5.7，并给出可复验的判决。注意：B1 pacing/样本量的两种选择（P2/P6）都是**判据层修正**，不是为了放宽判决，而是为了让 60 样本在冻结的 500 rps 下可测；它们必须在任何新腿之前冻结，并重述 MDE/功效。

**最小实现边界（不改阈值、不改统计量）**
1. **先复现**（非性能腿）：在低配额（如 20 rps）下发一条 20-execute pipeline，确认 429 时平台返回的是 error entry 还是“缺 entry 的 200”。若确为静默丢 entry ⇒ 它是候选缺陷，必须先修产品代码并走 correctness/回归，不是测量问题。
2. **B1 测量程序**：在 protocol §4.6 只对 B1 增加“样本间隔 ≥50 ms”（保持 60 样本、4 腿/臂/轮、阈值/CI/统计量不变），或在 revision 9 里恢复 R83 的 n=20 并同步更新 `rule_b1.gate_sample_set` 与 MDE 披露；二选一，冻结前定死。**不推荐提高 `requests_per_second`**：它改变“生产默认、不放宽”的冻结语义（criteria:687-693、protocol.md:43），属 P6 的高成本路径。
3. **checker**：G5.7 改为“掩码 `query_duration_ms` 后逐 scenario 恒定”（与 `void_conditions[4]`/`protocol.md:279` 一致）；G2.8/G2.9/G2.11/G2.12 与 `_void_and_fail` 明确 rerun 语义：重跑腿替换同槽位（或显式忽略 `void/` 与旧 rerun_index），并同步 `checks/README.md`。
4. **账本/提交**：为 revision 9 预注册“重跑腿 = 同 `<leg>` 路径 + 旧数据 `<leg>/void/` + 新 `rerun_index` + LEDGER 行按 start_utc 重排 + 新端口块（如 25100+）”；不修改既有 LEDGER 历史行，只追加/替换规则需在冻结文本里写死。
5. **compat**：`G6.12` 要求 `criteria_commit` 单一；若允许 35 条旧腿沿用旧 criteria_commit，必须在新冻结里显式写“legacy criteria_commit 白名单”，否则只能全量重跑 84 腿。

**验收标准**
- 新冻结在第一条新腿之前完成并推送；独立复验通过（checker self-test / crosscheck / mutation）。
- B1 16 腿：0 次 429、0 条 `row_count_mismatch`、每腿 60 timed、`session_seats/active_permits=0`、审计链连续、launcher-stop clean。
- checker：G2.8–G2.14、G5.1–G5.7、G6.8–G6.13 全 PASS；`--self-test`/`--crosscheck`/`--legacy-r83` PASS。
- 报告首页满足 `conclusion_ceiling_display`；不把任何 NOT_PROVEN/PENDING 写成 PASS。

**为什么不选 P1/P2/P4**：P1 无法清除 34/35 的 fail；P2 单独仍被 G5.7 阻断；P4 是已知 FAIL 的 14 分钟浪费，且会让后续 B1 腿继续产生 fail 记录。

## 6. 仍不确定的事实（未验证，不得用推测填补）

1. **19/18 行响应的精确代码路径**：平台为何在 HTTP 200 下少返回 1–2 个 execute entry 且不带 error entry；是配额拒绝被静默丢弃、adapter 组装丢 entry，还是 fused/guarded batch 的边界行为。未复现、未定位。
2. 缺失行数与平台拒绝数**不完全相等**（leg 33：21 条 mismatch 缺失 vs 24 次拒绝；34：20 vs 22；35：22 vs 25）；差额是否来自 payload probe（3 条 pipeline，约 66 次准入）或 open/close 拒绝，未证明。
3. harness 的 `expected_rows=20` 是否属于冻结合同：它在 repo `contract.py:151`，不在 criteria；但它的 `outcome=mismatch` 经 §1.3 被映射为 fail。该耦合是否为本意，未在冻结文本中找到说明。
4. G5.7 是否为有意新增的不变量：criteria / `checks/README.md` / R83 checker 均无此要求；R84 的独立复验样本使用常量 `BYTES`，未覆盖真实 `query_duration_ms` 位数变化。需协调者确认是“修 checker”还是“改 harness 掩码”。
5. revision 9 能否让 32 条已完成的 F1/L1 腿沿用（G6.12 的 `criteria_commit` 单一性）；若不能，全量 84 腿重跑的确切成本未测。
6. 重跑端口块（25084–25099 曾是 Gate 0；25100+ 未分配）与 LEDGER 行的“替换/移动”是否被协调者授权；冻结文本未定义，作业卡 §12.4 禁止执行者自行决定。

### Critical Files for Implementation
- /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/criteria.json
- /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/checks/check.py
- /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/protocol.md
- /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/legs/scripts/legrun.py
- /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/legs/scripts/r84_campaign.py
