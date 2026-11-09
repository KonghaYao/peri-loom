# r84 criteria revision 10（仪器修订：A–G 七项缺陷 + R1–R7 裁定）

- revision：**10**；epoch：**r84-rev10**；上一版：revision 9（`criteria.json` sha256 `b0ba4820…`，
  `freeze.txt` sha256 `8fb3275f…`）
- 性质：**判据包修订**（不是复验报告、不是测量记录）。本文件与同目录的 `criteria.json`、
  `thresholds.json`、`checks/`、`protocol.md`、`gate0.md`、`adversarial.md` 一起冻结。
- 基线：`main@ea63e9f6`；候选：`e5607b14`（**未改动一个字节**）。
- 授权与裁定：用户授权原文见 rev9；本轮 R1–R7 七项由协调者裁定（见 §2），执行者不得自行改变。

## 0. 这一版为什么存在

revision 9 的 campaign 在 **12 条腿 + 1 条不完整腿**处终止，独立复核给出
`CONFIRMS_BLOCKER: yes | REV9_VIABLE: no | blockers=5`（`../rev9-run/verify/report.md`）：

| 阻断项 | 事实 | 后果 |
|---|---|---|
| **A** | 冻结驱动读 `doc["pipeline"]["entries"]`，平台真实 HTTP v3 回复是 `{baton, results}` | 恒返回 `(0,0,0,0)`；1,500/1,500 个样本被改写成 `entry_mismatch` |
| **A′** | `request_entries = total`（响应长度） | `execute == request - close` 自我满足：整条 execute 被删也成立 |
| **B** | 对 dataclass `Measurement` 调用 `.get()` | 顺序腿第 2 个样本即 `AttributeError`（第 13 条腿） |
| **C** | 五戳写在 `meta["stamp"]`，checker 读 `meta` 顶层 | 任何完整 84 腿都 NP/FAIL |
| **D** | `check-pins.json` 把 `legs/LEDGER.jsonl` 钉成 0 字节 | 第一次合法 append 即 G1.9 FAIL → NP-VOID |
| **E** | protobuf 没有 wire 级 entry 计数器 | 12 条 protobuf 腿在任何平台行为下都不可能通过 |
| **F** | 三个实现的 protobuf 掩码都只走顶层 | 真实 40 B 回复 `duration spans 0`，G5.7 必 FAIL |
| **G** | cursor `response_step_count` 由掩码 key 数反推 | G5.7 与自身比较，断言恒真、检测力为 0 |

F/G 是**设计者报告、本轮仍未独立验证**的项（见 §5 与回传的 OPEN_ITEMS）；本文件不把它们写成已证实事实，
只写「按设计实现，待 rev10 独立验证确认」。

## 1. 与 revision 9 的差异（唯一允许的文本改动）

`criteria.json` = **revision 9 的字节 + 文件末尾追加的 `revision_10` 对象**。

- 前缀：**7,263 行 / 424,455 字节 / sha256 `cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e`**，
  与 `rev9/criteria.json` 逐字节相同（`cmp <(head -n 7263 A) <(head -n 7263 B)`）。
- 唯一改变的一行是文件第 **7264** 行：根对象的收尾 `}` 变成 `,`，随后追加 `"revision_10": {…}` 与
  新的收尾 `}`。**没有移动任何既有行**，因此 `thresholds.json` 里 40 个 `criteria_line`（2422–2461）
  仍指向同一行、同一字面量（G1.7 逐行核对）。
- 合并后：**7,357 行 / 432,839 字节 / sha256 `f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff`**。
- 生成器：`scripts/make_rev10_criteria.py`（可重复运行，两次同 sha）。

`revision_10` 只包含：不变式声明、七项仪器修法、R1 的扩展不变量、cursor 前提更正、身份模型、
Gate 0/干跑要求。**不含任何阈值字面量、不含任何样本量「新值」**（避免第二份权威；S10 自检对此断言）。

## 2. 协调者裁定 R1–R7（逐条落实）

| # | 裁定 | 落实 |
|---|---|---|
| **R1** | X1 的 entry 记账必须受门禁；优先在 `revision_10` 里新增扩展不变量、不得移动既有行 | `revision_10.extension_invariants.response_entry_invariant_x1` + checker **G5.9**（复用同一 `entry_accounting_verdict`，无平台豁免）。`response_entry_invariant.expected` 字节不变。X1S 的记录 schema 无 entry 字段，覆盖边界显式登记（`coverage_note`） |
| **R2** | 不创建 git tag；content/package 双提交 | `freeze.json.content_commit` / `package_commit`；`git diff --name-only A..B` 必须恰好是 `freeze.json`/`freeze.txt`/`MANIFEST.sha256`；`freeze_tag_object=absent`（rule_3c 允许） |
| **R3** | 先修源仓库 harness，再逐字节 vendor | 源仓库 `scripts/perf-reliability/issue28/` 修 A/B/E/F/G + 真实 body 解析；7 个 harness 模块**逐字节**复制到 `legs/scripts/harness/issue28/`；`freeze.json.drivers.source.diff = []`；源侧与平台侧各有真实 body 契约测试 |
| **R4** | 端口段 25100–25109 登记进 protocol 的保留段表，预检同时查两段 | `protocol.md §3` 保留段表；`scripts/gate0_real_bodies.py` 预检 `25000–25083` 与 `25100–25109` 两段都必须为空（manifest 记录两段结果） |
| **R5** | rev9 的 `legs-facts.tsv` 第 13 行不得原地修改 | 只在 §7 记录：该行 `leg_commit=26c0a9f9…` 实为 **rev8 同名腿**的提交；rev9 文件一字节未动 |
| **R6** | 缺陷 B 的触发面是 44 条顺序 JSON pipeline 腿；64 是缺陷 A 的 JSON pipeline 腿总数 | §5 与 `H-decisions.md` 均按此口径表述 |
| **R7** | F/G 按设计实现，但属 planner 报告、未独立验证 | 本文件与回传把 F/G 标为「待 rev10 独立验证确认」 |

## 3. 七项仪器修法（A–G，三实现同规格）

### 3.1 A — JSON pipeline entry 记账

- 计数器严格读 `{"baton": …, "results": [...]}`；`pipeline` 形态直接 `PipelineShapeError`
  （消息：`legacy/websocket shape {'pipeline': {...}} is not accepted on HTTP v3`）。
- `request_entries = len(请求体条目)`（驱动器构造的 entries），**不是** `total`。
- 样本内不变量：`close==1 且 error==0 且 execute==request_entries-close 且 total==request_entries`。
- 未知形态：驱动器置 `instrument_fatal`，`legrun.py` 写 `fail_reasons=["instrument_shape_error"]`；
  checker 侧 `entry_count_error`/字段缺失仍报 FAIL。**任何路径都不会产出 `(0,0,0,0)`**。

### 3.2 B — `Measurement` 访问方式

`_prior_masked_sha_differs(self, spec, protocol, masked_sha)`：属性访问，谓词
`not in (None, masked_sha)` 逐字保留。**估计量只读 `phase=="timed"` 与
`duration_ms/query_ms/duration_ns`，不读 `outcome`**；`gate_sample_set` 由 (scenario, protocol,
arm, round) 与 phase 定义。因此该修复只可能把「本该 mismatch 的样本」标成 mismatch。
触发面：**44 条顺序 JSON pipeline 腿**（F1 12 + L1 8 + B1 16 + W1 8）；X1L/X1S 20 条与 H1 8 条不触发。

### 3.3 C — 五戳位置（C2 方案）

`Leg.stamps()`：`leg.txt` 为正本、`meta.json.stamp` 为副本，**两者都必须存在且逐字相等**；
G6.6 由 NP 收紧为 FAIL；G6.12/G6.13 改读同一来源；新增 **G6.16** 与冻结值逐条比对
（criteria sha、protocol sha、`criteria_commit == freeze.txt.freeze_commit` 且
`git cat-file -e`、`freeze_tree == git rev-parse <commit>^{tree}`、`freeze_tag_object == freeze.txt`）。
PASS 集合严格缩小。

### 3.4 D — LEDGER 的 append-only 钉法

`legs/LEDGER.jsonl` 从 `frozen_files` 移入 `append_only_files`（baseline 0 字节 / 0 行）；
G1.9 其余 18 项仍逐字节；新增 **G1.12**（前缀 sha + 逐行 JSON 可解析）与 **G6.17**
（git 历史前缀重放：第 k 个 `r84-leg:` 提交的 blob 必须等于最终 LEDGER 的前 k 行，
且该 blob 的行数必须**等于 k**——「一腿一提交一行」是**被校验**的不变量，不是假设；
批提交会在该行数断言上确定性失败）。

> 诚实说明：`baseline_bytes = 0` 时前缀检查本身平凡，它只证明「冻结时没有预置行」；
> append-only 由 G6.17 + G6.8/G6.9/G6.10/G6.11 共同承担。

### 3.5 E — protobuf wire 级 entry 计数

严格遍历 `PipelineResp.field3 → StreamResult(1 ok / 2 error) → StreamResponse(1..8，冻结 scope
只允许 1/2) → ExecuteStreamResp.result(1) → StmtResult`。越界（wire 3/4/6/7、截断、同时 ok+error、
StreamResponse 3..8、重复 singular 字段）一律 `ProtoShapeError`。真实 40 B body 作为 golden vector。

### 3.6 F — protobuf 掩码下钻

掩码沿同一路径下钻到 `StmtResult.field4`（varint）与 `field8`（fixed64），只改**值字节**；
tag 与长度原样。真实 40 B body 的 `duration spans` **必须为 1**（Gate 0-R2 实测）。
三个实现（driver / checker / oracle）各自实现同一规格，且算法形态不同（单遍原地 / 结构遍历 /
先解码再掩码）。

### 3.7 G — cursor step 计数改为结构扫描

`response_step_count` = 结构扫描的 `step_begin` 帧数（JSON：NDJSON 行的 `type=="step_begin"`；
protobuf：`CursorEntry.field1`）。**Gate 0-REAL 发现并更正了一条判据前提**：

- 原判据 `span_accounting.occurrence_rule.query_duration_ms.cursor = 每个 step 1 个`。
- 真实栈实测：cursor 帧（`/v3/cursor`、`/v3-protobuf/cursor`）**不含** `query_duration_ms`
  （平台只在 pipeline execute 的 StmtResult 输出该字段；`hrana_v3_json_cursor.go` 的 step_end
  只写 `affected_row_count`/`last_insert_rowid`）。H1 实测 8,625 行、**1 个 step、0 个 duration span**。
- 因此 cursor 的 duration span 期望值更正为 **0**，并**补偿性收紧**为四条独立断言
  （结构 step 数 == 请求 batch step 数 == 1；span keys ⊆ {baton, last_insert_rowid}；
  `last_insert_rowid` 计数为 0；`response_rows == 8625`）。PASS 集合严格缩小：
  丢 step / 重 step / 少行 / 改行都会翻红。
- 同一 Gate 0 还发现 `last_insert_rowid` 在 JSON 里是**字符串**（`"last_insert_rowid":"6"`），
  掩码必须接受「带引号的整数」，否则 W1 的掩码 sha 会随 rowid 变化。

两项发现都写在 `revision_10.cursor_span_premise_correction` 与 `H-decisions.md` H-5/H-6。

## 4. appendix C（revision 9 的 42 个 op，**逐字节**沿用）

下面的 fenced block 与 `rev9/r84-criteria-rev9.md` 的同名 block **逐字节相同**
（block sha256 `e2898895cf24058ca0a097b193646eb1901ccfe53c09020c0dbbba6344fe19b2`，42 ops / 28 assertions）。
它把 R83 树重放成 revision 9 的树；revision 10 的追加在重放之后由 G1.6 显式附加并比对。

```json
{
  "merge_target": "criteria.json",
  "merge_version": "r84-v9",
  "path_grammar": "segment := key | key \"[\" index \"]\" | \"[\" index \"]\"；index 只允许十进制非负整数；禁止 id 选择器（如 scenarios[id=...]）",
  "ordering": "按列表顺序应用；只有 add / replace。每个路径必须能在**原始 R83 树**上解析（apply_indep 的成立条件）。revision 8 的 26 个 op 中，op[5] / op[14] / op[21] 的三个取值已折叠进 revision 9 的扩展（gate rule_b1.NOT_PROVEN 文本、statistics_v84 的 NP 词汇与闭包、NOT_PROVEN_triggers 的两条新触发），因为 apply_indep 把每个路径解析到 R83，无法对 revision 8 自己新增的节点再追加。",
  "op_kinds_allowed": [
    "add",
    "replace"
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
          "NP-PLATFORM",
          "NP-BYTE",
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
          "NOT_PROVEN": "按 §4.0.1 的阶段 B：槽位耗尽 ⇒ NP-VOID；instrument ⇒ NP-INSTRUMENT；从未开跑 ⇒ NP-NOT-RUN；pipeline entry 记账不符且带 error-entry 签名 ⇒ NP-PLATFORM（整轮仍不可合入）；若同时存在「tm10 或 p50 的 CI 上界超阈」（NP-EFFICACY）与「尾率差 >= +5pp 但 Fisher p >= 0.05」（NP-TAIL），标签取 §4.0.4 序的最小元 **NP-TAIL**。本字段只列出可能成员，**不表示求值顺序**。",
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
          "NP-EFFICACY": "点估计通过但 CI 未达 PASS 要求；或 merged 一致性不成立（B6 / C4）",
          "NP-PLATFORM": "平台既有行为（pipeline entry 记账不符且样本带 error-entry 签名）使门不可评估，非候选因果；整轮仍不可合入",
          "NP-BYTE": "掩码字节不变量无法举证：Gate 0-BYTE 的差异发现不成立，或 payload_probe.byte_identity 为 null / comparisons < 2（B9）"
        },
        "reason_priority": [
          "NP-REPORTING",
          "NP-VOID",
          "NP-PLATFORM",
          "NP-BYTE",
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
            "NP-PLATFORM",
            "NP-BYTE",
            "NP-INSTRUMENT",
            "NP-NOT-RUN",
            "NP-TAIL",
            "NP-EFFICACY"
          ],
          "soak": [
            "NP-VOID",
            "NP-INSTRUMENT",
            "NP-NOT-RUN"
          ],
          "non_inferiority_h1": [
            "NP-VOID",
            "NP-BYTE",
            "NP-INSTRUMENT",
            "NP-NOT-RUN",
            "NP-TAIL",
            "NP-EFFICACY"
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
          "报告首页不合规": "NP-REPORTING",
          "掩码字节不变量不可举证（Gate 0-BYTE / payload probe）": "NP-BYTE",
          "平台 error-entry 替换使 entry 记账门不可评估": "NP-PLATFORM"
        },
        "not_proven_merge_policy": "r84 中 NOT_PROVEN 一律不得合入；R83 的协调者批准通道不适用（见 verdict.merge_policy_override_v84）。",
        "per_round": "两轮都必须 PASS 才允许该门 PASS；任一轮 FAIL 即该门 FAIL；任一轮待重跑即门待重跑；其余 NOT_PROVEN（原因按 reason_reduction）。",
        "shared_leg_group": "X1S.c8-sustained 的 16 条腿同时服务 concurrency_x1 与 soak。两门各自独立计算 NOT_PROVEN；报告不得把同一批 0 错误当作两条独立证据；某腿 void 时两门同时损失该腿，失败说明必须引用同一 leg_id；若某轮 instrument_limited，两门同时记 NOT_PROVEN(NP-INSTRUMENT)，且不得引用任一门的 PASS 作为合入依据。",
        "instrument_mde_disclosure": "每个门必须在冻结文本里写明 MDE/可检出性与推算依据；报告首页必须复述。未检出不得表述为已证明无退化。",
        "r84_rev9_note": "revision 9 只新增 NP-PLATFORM / NP-BYTE 两个标签并把它们插入 reason_priority 的固定位置；既有六个标签的相对次序不变，因此任何不含新标签的原因集合仍然归约到与 revision 8 相同的标签。gate_reason_closure 只增加成员，不删除成员。"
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
        "报告首页不满足 conclusion_ceiling_display => NOT_PROVEN(NP-REPORTING)（不覆盖已成立的 FAIL）",
        "pipeline entry 记账不符：样本带 error-entry 签名（response_error_entries > 0）且场景属 mode_b_scenarios => NOT_PROVEN(NP-PLATFORM)；不带签名 => FAIL（fail_conditions[2]）",
        "掩码字节不变量不可举证（Gate 0-BYTE 差异发现不成立，或 payload_probe.byte_identity 为 null/comparisons < 2）=> NOT_PROVEN(NP-BYTE)，不得开跑"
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
    },
    {
      "op": "replace",
      "path": "performance.scenarios[3].legs_order_round1",
      "value": [
        "C",
        "F",
        "F",
        "C",
        "C",
        "F",
        "F",
        "C"
      ]
    },
    {
      "op": "replace",
      "path": "performance.scenarios[3].legs_order_round2",
      "value": [
        "F",
        "C",
        "C",
        "F",
        "F",
        "C",
        "C",
        "F"
      ]
    },
    {
      "op": "replace",
      "path": "performance.void_conditions",
      "value": [
        "出现 409 session_moved：窗口内出现一次即作废该腿，新栈新卷重跑；不得静默丢弃",
        "出现 429 或任何配额拒绝（含 pipeline 内 quota_exceeded）",
        "launcher-stop 非 clean、unresolved_operations=true、docker stop 退出码非 0",
        "fixture 不完整（fixture.complete != true，或 seed 的行数/字节数与冻结值不符）",
        "响应字节与参考值不符（按 performance.byte_invariant 的闭集掩码后必须逐字节相同；未掩码的 response_bytes 只报告，不参与门禁）",
        "平台/worker 二进制 sha256、launcher sha256 与冻结记录不符",
        "卷或端口复用（每条腿必须全新卷 + 重新 seed + 先探测端口）",
        "计时窗口内观测器/诊断开启（PERI_DIAG_* / PERI_NATIVE_GATE_TRACE / PERI_DURABILITY_OBSERVER / --sql-open-observer 任一非 0）",
        "worker environ 中该臂的环境变量与 arms 定义不符（例如 C 臂出现 PERI_SESSION_VALIDATION_LOCAL）"
      ]
    },
    {
      "op": "replace",
      "path": "performance.fail_conditions",
      "value": [
        "任一腿出现 outcome_unknown / HTTP 502 / 503 / audit_unavailable（本场景不应出现时）⇒ **FAIL，不是 void**；不得按 void_procedure 重跑，见 gates.*.pass_function 与 verdict_rules.retest_rule",
        "任一腿的审计链不连续（head != tail、缺号、重复）⇒ **FAIL，不是 void**；不得按 void_procedure 重跑，也不得补跑覆盖。审计链是本轮全部证据的载体，断裂的腿必须原样保留并判该场景 FAIL，见 gates.soak.pass_function、verdict_rules.retest_rule、SC-28 与 revision_4.numeric_authority.soak.fail_on",
        "任一 timed 样本的 pipeline entry 记账不符（response_execute_entries != request_entries - response_close_entries，或 response_close_entries != 1，或 response_error_entries != 0）⇒ **FAIL，不是 void**；不得按 void_procedure 重跑。唯一例外：performance.response_entry_invariant.mode == \"platform_known_gap_error_entry_signature\" 且该样本 response_error_entries > 0 且场景属 mode_b_scenarios ⇒ 该门 NOT_PROVEN(NP-PLATFORM)，整轮仍不可合入；response_error_entries == 0 的记账不符无此例外"
      ]
    },
    {
      "op": "replace",
      "path": "performance.verdict_rules.retest_rule",
      "value": "补跑**只**用于 `performance.void_conditions` 列出的条件（session_moved=[0]；429/配额拒绝=[1]；launcher-stop=[2]；fixture=[3]；响应字节=[4]；二进制/launcher sha=[5]；卷或端口=[6]；观测器误开=[7]；worker environ=[8]）。**5xx / outcome_unknown / 503 / audit_unavailable 在 `performance.fail_conditions[0]`，审计链不连续在 `performance.fail_conditions[1]`，pipeline entry 记账不符在 `performance.fail_conditions[2]`，三者都是 FAIL、不是 void**，不得靠补跑洗掉。同一槽位最多 2 次重跑（共 3 次尝试）；第 3 次仍作废 → 该场景判 NOT_PROVEN（void_exhausted）。补跑必须同参数、同顺序、新栈新卷，并按 `performance.rerun_layout` 落在**同一** `legs/<leg_id>/` 槽位（作废尝试移入 `void/attempt-<k>/`，不新建顶层 `-rerunN` 目录，不死记第二行 LEDGER）；作废腿的原始数据全部保留。性能数值不达阈值**不得**通过补跑重判。"
    },
    {
      "op": "replace",
      "path": "performance.gates.non_inferiority_h1",
      "value": {
        "applies_to": [
          "H1.content-20mb json-cursor"
        ],
        "rule": "trimmed_mean(F)/trimmed_mean(C) ≤ 1.10 且 cluster-bootstrap 95% CI 上界 ≤ 1.25（每腿 20 个 timed 样本、每臂每轮 2 腿共 40 个样本；本轮 diff 不进入 cursor 页路径，故门槛不放宽也不收紧：点估计 1.10、CI 1.25 与 revision 2 相同）",
        "pass_function": "PASS iff 两轮的比值都 ≤1.10 且 CI 上界 ≤1.25。",
        "not_proven_reasons": [
          "NP-VOID",
          "NP-BYTE",
          "NP-INSTRUMENT",
          "NP-NOT-RUN",
          "NP-TAIL",
          "NP-EFFICACY"
        ]
      }
    },
    {
      "op": "add",
      "path": "performance.response_entry_invariant",
      "value": {
        "id": "r84-rev9-entry-invariant",
        "rule": "每个 pipeline timed 样本必须满足 response_execute_entries == request_entries - response_close_entries，且 response_close_entries == 1，且 response_error_entries == 0",
        "expected": {
          "B1.batch-20|json-pipeline": {
            "request_entries": 21,
            "execute": 20,
            "close": 1,
            "error": 0
          },
          "F1.select-1|json-pipeline": {
            "request_entries": 2,
            "execute": 1,
            "close": 1,
            "error": 0
          },
          "F1.select-1|protobuf-pipeline": {
            "request_entries": 2,
            "execute": 1,
            "close": 1,
            "error": 0
          },
          "L1.list-20|json-pipeline": {
            "request_entries": 2,
            "execute": 1,
            "close": 1,
            "error": 0
          },
          "W1.insert|json-pipeline": {
            "request_entries": 2,
            "execute": 1,
            "close": 1,
            "error": 0
          }
        },
        "h1_extra": "H1.content-20mb|json-cursor 另要求 response_rows == 8625（冻结 fixture 的消息数）",
        "field_source": "raw.jsonl 每条记录新增 request_entries / response_execute_entries / response_close_entries / response_error_entries；driver 见 legs/scripts/harness/issue28/runner.py 的 _pipeline_measurement",
        "mode": "platform_known_gap_error_entry_signature",
        "mode_semantics": "归因结论（stageB-fail-analysis/corrigendum-1.md COR-1、drop-entry-verification.md P1-P8）：revision 8 的 B1 三腿**没有丢条目**——每个被拒的顶层 execute 被平台按 Hrana 语义替换为一条 77 B 的 type=\"error\"、code=quota_exceeded step entry（HTTP 仍 200），随后被 runner 的 batch 分类覆盖成 row_count_mismatch，使 void_conditions[1] 不可达。",
        "mode_rule": "只有当违规样本的 response_error_entries > 0（即 Branch B 的 error-entry 签名成立）时才允许映射为 NOT_PROVEN(NP-PLATFORM)；response_error_entries == 0 的记账不符属**未解释**，一律 FAIL（比设计文档的 Branch B 处置更严）",
        "mode_b_scenarios": [
          "B1.batch-20|json-pipeline"
        ],
        "mode_change_control": "mode 与 mode_b_scenarios 在冻结时固定，运行中不得更改，也不得据实测结果切换分支",
        "void_interaction": "带 quota 类 error entry 的样本同时命中 void_conditions[1]（该腿 VOID、可按 retest_rule 重跑）；G5.8 只对**未被 void/fail 覆盖的 good 样本**求值，因此 VOID 腿不会被 G5.8 二次判 FAIL",
        "discovery_gate0": {
          "id": "Gate 0-ENTRY",
          "procedure": "用冻结的 entry 模板（ok execute ≈243.5-243.7 B、error entry 77 B、请求体 1413 B）生成 B1 形状的 pipeline 响应；对每种形态断言：quota 替换必须被识别为 error_entry>>0 且 classify_record 归 void；无替换必须 20/1/0；整条删除必须被判 FAIL",
          "failure": "任一断言不符 ⇒ NOT_PROVEN(NP-INSTRUMENT)，不得开跑",
          "evidence": "rev9/gate0/entry-parity/",
          "does_not_prove": "本 Gate 不重新测量平台（Branch 归因引用归档报告）；它证明的是 rev9 的仪器能区分「替换」与「删除」，以及修订后的 runner 不再覆盖 step 级 error_code"
        }
      }
    },
    {
      "op": "add",
      "path": "performance.byte_invariant",
      "value": {
        "id": "r84-rev9-byte-invariant",
        "implements": "performance.void_conditions[4] 的原文「响应字节与参考值不符（掩码 query_duration_ms 后必须逐字节相同）」；rev9 只把它实现成可执行规格，不新增门槛",
        "mask_spec_id": "r84-v9-mask-1",
        "replaces": "revision 8 的 checks/check.py G5.7 直接比较**未掩码**的 response_bytes 并要求跨腿恒定（checker 自增约束，criteria / checks/README.md / delta 均无该要求）；rev9 按本块重写，response_bytes 从此**只报告**，不参与任何门禁",
        "json": {
          "scope": [
            "F1.select-1|json-pipeline",
            "L1.list-20|json-pipeline",
            "B1.batch-20|json-pipeline",
            "H1.content-20mb|json-cursor",
            "W1.insert|json-pipeline"
          ],
          "algorithm": "字符串感知的单遍字节扫描：只有在字符串外、且处于对象键位置时才匹配下列键名；只替换值 token 的字节，其余字节原样拷贝，**不重新序列化**",
          "masked_keys": [
            {
              "key": "query_duration_ms",
              "value_kind": "number",
              "replacement_bytes": "0"
            },
            {
              "key": "last_insert_rowid",
              "value_kind": "integer",
              "replacement_bytes": "0"
            },
            {
              "key": "baton",
              "value_kind": "string",
              "replacement_bytes": "\"<MASKED>\""
            }
          ],
          "closed_set": "掩码键集合是闭集；不得在运行中扩充。任何其它键、任何行值、列名、状态位都必须原样进入 SHA-256",
          "forbidden": [
            "用会匹配字符串内容的朴素正则/子串替换",
            "把 JSON 解析成对象再重新序列化（会改变键序、转义与数字字面量）",
            "按样本挑选掩码集合"
          ]
        },
        "protobuf": {
          "scope": [
            "F1.select-1|protobuf-pipeline"
          ],
          "algorithm": "wire 级 walker：按 tag/length 遍历 StmtResult，只改下列字段的**值字节**，tag 与长度字节原样保留",
          "masked_fields": [
            {
              "field": 8,
              "name": "query_duration_ms",
              "wire_type": "fixed64",
              "replacement_bytes": "8 x 0x00"
            },
            {
              "field": 4,
              "name": "last_insert_rowid",
              "wire_type": "varint",
              "replacement_bytes": "同字节长度的 varint 0（值字节全 0x80、末字节 0x00）"
            }
          ],
          "forbidden": [
            "重排字段",
            "删除字段",
            "改写未知字段",
            "重新编码整条消息"
          ]
        },
        "span_accounting": {
          "fields": [
            "mask_spec_id",
            "response_masked_sha256",
            "response_masked_bytes",
            "response_mask_span_count",
            "response_mask_span_keys",
            "response_step_count"
          ],
          "occurrence_rule": {
            "query_duration_ms": {
              "per_execute_entry": 1,
              "cursor": "每个 step 1 个（response_step_count）",
              "protobuf": "field-8-fixed64，每个 execute 1 个"
            },
            "last_insert_rowid": {
              "exact": {
                "W1.insert|json-pipeline": 1
              },
              "otherwise": 0,
              "protobuf": "field-4-varint"
            },
            "baton": {
              "allowed": "0 / 1 / 每个 entry 1 个 / 每个 entry 1 个 + 顶层 1 个",
              "note": "只有字符串值的 baton 被掩码；\"baton\": null 不算，也不补造字节"
            }
          },
          "check": "span_count == len(span_keys)；span_keys 只能取闭集内的键；duration 的 span 数必须等于 execute 数（cursor 为 step 数），因此丢一个 execute 会直接把这条断言打红",
          "rule": "response_mask_span_count 必须等于**独立的第二遍结构扫描**在同一响应字节里找到的、上述闭集键的出现次数；两者相等才证明「该掩的恰都被掩、不该掩的一个没掩」",
          "independent_scan": "第二遍扫描不得复用掩码器的中间状态（实现见 checks/second_impl.py 与 checks/check.py 的独立实现）",
          "mismatch_effect": "FAIL；不得改掩码集合来迁就实现"
        },
        "gate_rule": [
          "同一 (scenario, protocol) 的全部 timed 样本（跨两臂、两轮、全部腿）的 response_masked_sha256 必须等于唯一参考值；出现两个及以上取值 ⇒ FAIL（不是 void）",
          "payload_probe.byte_identity.consistent 必须为 true 且 comparisons >= 2；false ⇒ FAIL；null 或 comparisons < 2 ⇒ NOT_PROVEN(NP-BYTE)",
          "掩码 span 计数与独立扫描不符 ⇒ FAIL（先于哈希比较；能直接抓到丢 entry / 少 step）",
          "负向控制：改动任一未被掩码的字节（行值 / 列名 / 状态位 / 分隔符）⇒ 必须 FAIL；只改 query_duration_ms ⇒ 必须 PASS",
          "response_bytes 只报告，不参与任何门禁"
        ],
        "discovery_gate0": {
          "id": "Gate 0-BYTE",
          "procedure": "同一请求连发 5 次，逐字节 diff；差异区间的并集必须**恰好等于**声明的掩码 span 集合（键集合与字节区间都要相等）",
          "failure": "任何未声明差异 ⇒ NOT_PROVEN(NP-BYTE)，不得开跑；不得事后扩掩码集合",
          "evidence": "rev9/gate0/byte-spans/",
          "note": "NEW-3：revision 8 的 raw.jsonl 不含响应 body，因此 Gate 0-BYTE 用「记录形状 + wire 语法」的合成夹具做发现式检查，并声明它不替代真实栈的再次发现（真实栈的 span 计数由 G5.7 的逐样本独立扫描在 campaign 期间持续核对）"
        },
        "why_this_does_not_hide_a_regression": [
          "被掩码的三个字段不参与任何门禁统计：延迟取 duration_ms，行数取解析后的 rows，entry 数取 response_execute_entries",
          "非掩码字节全部进入 SHA-256；掩码键集合是闭集且由 Gate 0-BYTE 的差异发现得到，不是假设",
          "两臂使用同一个 mask_spec_id 与同一套掩码实现（driver 内同一函数）",
          "负向控制证明检测能力仍在：改动非掩码字节必须 FAIL",
          "span 计数与独立结构扫描相等，堵住「多掩一个键来掩盖差异」的路径"
        ]
      }
    },
    {
      "op": "add",
      "path": "performance.rerun_layout",
      "value": {
        "id": "r84-rev9-rerun-layout",
        "scope": "只用于 performance.void_conditions 列出的条件；fail_conditions 与性能不达阈值都不得重跑",
        "budget": {
          "max_reruns_per_slot": 2,
          "max_attempts_per_slot": 3
        },
        "slot_layout": {
          "accepted": "legs/<leg_id>/ 只保留被接受的尝试（leg.txt / meta.json / raw.jsonl / summary.json / metrics.json 等）",
          "void": "每次作废尝试整体移入 legs/<leg_id>/void/attempt-<k>/（k 从 0 起），字节不变；不得删除",
          "forbidden": "禁止顶层 <leg_id>-rerunN 目录；顶层腿目录数恒为 84"
        },
        "meta_fields": [
          "rerun_index（0|1|2）",
          "void_attempts[]：k / raw_sha256 / void_reasons / start_utc / end_utc / commit"
        ],
        "ledger": {
          "rows": "每槽位恰好一行，共 84 行",
          "fields": [
            "leg_id",
            "scenario",
            "arm",
            "round",
            "index",
            "rerun_index",
            "raw_sha256",
            "soak_raw_sha256",
            "start_utc",
            "end_utc",
            "void_attempts[]",
            "commit"
          ],
          "no_duplicate": "同一个 leg_id 不得出现第二行（G6.8）"
        },
        "immediate_rerun": "一旦 VOID，必须在开始下一条槽位之前完成同一槽位的下一次尝试；这样 LEDGER 的 start_utc 仍严格单调（G6.9）",
        "port": "复用该槽位在 plan.txt 里分配的端口；preflight 必须 port_listening_before=false（上一栈已停）",
        "commit_prefix": {
          "accepted_attempt": "r84-leg:",
          "void_attempt": "r84-void:",
          "campaign_closing": "r84-campaign:",
          "rule": "r84-void: 不匹配 rule_8 的 r84-leg: 语法，因此 VOID 尝试的提交不参与 G6.10 的 per-leg 提交窗口；接受尝试的 r84-leg: 提交仍必须落在其窗口内"
        },
        "slot_exhausted": "第 3 次尝试仍 void ⇒ 该槽位耗尽 ⇒ 对应门 NOT_PROVEN(NP-VOID)",
        "ledger_anchors": {
          "G6.14": "void_attempts[*].raw_sha256 必须等于 void/attempt-k/raw.jsonl 的实测 sha256",
          "G6.15": "LEDGER 行的 rerun_index 必须等于接受尝试 meta.json 的 rerun_index"
        }
      }
    },
    {
      "op": "add",
      "path": "performance.b1_pacing",
      "value": {
        "id": "r84-rev9-b1-pacing",
        "classification": "测量条件变更（pre-freeze），**不是放宽**：阈值、样本量（60/腿）、统计口径、配额、腿数与 legs_order 全部不变",
        "approved_by": "协调者裁定 A1（2026-11-09）；授权原文见 revision_9.user_authorization_quote",
        "rejected_alternatives": {
          "A3_restore_n20": "拒绝：违反 revision_4.numeric_authority.sample_sizes『只允许上调』，属明确放宽，MDE 会退化到 19.4%-33.7%",
          "A4_raise_quota": "拒绝：违反 identity.quotas.mode『平台默认值，不放宽』，且会改变被测系统本身"
        },
        "schedule": {
          "blocks": 3,
          "block_samples": 20,
          "block_pause_seconds": 2.0,
          "warmup_samples": 1,
          "payload_probe": "置于最后一块之后，且与上一块间隔 2.0 s"
        },
        "bucket_math": {
          "admissions_per_sample": 22,
          "admissions_per_block": 441,
          "requests_per_second": 500,
          "initial_tokens": 500,
          "refill": "500/s（admission.go:215-237）",
          "verdict": "441 < 500，块内不触顶；2.0 s 停顿补满 500 令牌，覆盖 warmup 与 payload probe 的余量"
        },
        "wall_clock": "每腿约 1.5 s 计时 + 2 x 2.0 s 停顿 ≈ 5.5 s；16 条 B1 腿合计 +64 s",
        "gate0_b1": "连续 3 条 B1 腿 rejected_requests_total 增量 = 0、rejection_reasons_total 无 rate_limit、pipeline 内无 quota_exceeded；任一非零 ⇒ 不冻结、不得靠重跑洗掉",
        "must_not": [
          "运行时调整块大小或停顿（该值在冻结前定死）",
          "把 pacing 当作性能改善的证据"
        ],
        "semantics_unchanged": "每臂每轮 4 腿 x 60 timed；timed 样本仍是背靠背的 20 连发，块内不插入任何 sleep；跨块停顿只改变样本的到达节奏，不改变每个样本的内容、顺序或统计口径"
      }
    },
    {
      "op": "add",
      "path": "performance.gate0_entry_byte",
      "value": {
        "id": "r84-rev9-gate0-entry-byte",
        "is_a_measurement_leg": false,
        "consumes_rerun_budget": false,
        "must_not_write": [
          "legs/<任何腿目录>",
          "legs/LEDGER.jsonl"
        ],
        "entries": [
          {
            "id": "Gate 0-ENTRY",
            "evidence": "rev9/gate0/entry-parity/",
            "required": "PASS"
          },
          {
            "id": "Gate 0-BYTE",
            "evidence": "rev9/gate0/byte-spans/",
            "required": "PASS"
          }
        ],
        "timing": "必须在 rev9 freeze 之前完成；不成立则不得冻结",
        "status_recorded_in": "rev9/freeze.json 的 gate0_entry_byte 段"
      }
    },
    {
      "op": "add",
      "path": "performance.sample_size_invariance_rev9",
      "value": {
        "id": "r84-rev9-sample-size-invariance",
        "statement": "rev9 不改变任何样本量：F1/L1 125、B1 60、H1 20、W1 20、X1L 4x50、X1S 8x500（3200 timed / 4000 raw / 16 块 / 8 客户端）",
        "b1_60_floor": "revision_4.numeric_authority.sample_sizes 的『只允许上调』继续有效；rev9 的 60 不得下降",
        "statistic": "tm10 / 线性插值分位 / cluster bootstrap 2000 次 seed 20261108 / Fisher 单侧 / tail 4.0 ms 全部逐值不变",
        "what_changed": "只有 B1 的到达节奏（b1_pacing）与证据字段（byte_invariant / response_entry_invariant）；两者都不进入统计公式"
      }
    },
    {
      "op": "add",
      "path": "revision_9",
      "value": {
        "revision": 9,
        "epoch": "r84-rev9",
        "supersedes_revision": 8,
        "supersedes_freeze_sha256": "a6b30dbb9c5ca11b89523d1165953633bc31c79cb0bcea3a1d52288e7cd76acf",
        "supersedes_criteria_sha256": "a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56",
        "user_authorization_quote": "/perf-iteration 不用问我，你能自动执行，就自动执行，所有的能力都授权你执行",
        "why_revision_9": [
          "revision 8 的 campaign 在 35/84 腿处终止（round-r84-verdict.md），三条独立充分理由使 rev8 不可合入：G5.7 是 checker 自增约束、B1 三腿本应 VOID、无合规重跑路径",
          "revision 9 只做三件事：把 void_conditions[4] 实现成可执行的掩码规格（G5.7 重写）、把 void_conditions[1] 恢复可达并把 entry 记账变成硬不变量（runner.py + G5.8）、给出合规的同槽位重跑布局（G2/G6 扩展）",
          "revision 9 **不改任何阈值、样本量、统计口径、配额、腿数与 legs_order 语义**；唯一非判据变化是 B1 到达节奏（A1，测量条件变更，pre-freeze）"
        ],
        "relaxations": {
          "threshold_values_changed": 0,
          "sample_sizes_changed": 0,
          "statistics_changed": 0,
          "quota_changed": 0,
          "legs_order_semantics_changed": 0,
          "measurement_condition_changes": [
            {
              "id": "A1",
              "what": "B1 由 60 连发改为 3 块 x 20 + 块间 2.0 s",
              "classification": "测量条件变更（pre-freeze），不是放宽",
              "evidence": "performance.b1_pacing"
            }
          ]
        },
        "tightenings": [
          "G5.8（entry 记账）新增为硬不变量：revision 8 完全没有这条",
          "void_conditions[3] 从『fixture 不完整或 L1 row_count_mismatch』收窄为『fixture 不完整』；完整 fixture 下的行数/entry 不符一律 FAIL（checker 本来就判 fail，rev9 让判据文本与实现一致）",
          "G5.7 由『未掩码 response_bytes 跨腿恒定』改为『闭集掩码后逐字节相同 + span 计数与独立扫描相等 + payload probe 三态』：删除的是一条 checker 自增约束，新增的是两条更细的约束",
          "G6.14/G6.15 新增 void/rerun 账本锚",
          "重跑布局写入判据（revision 8 只有一句 void_procedure，驱动实现的 -rerunN 与 checker 不相容）"
        ],
        "revision_8_is_unchanged": {
          "statement": "revision 8 的冻结件、35 条腿证据、round-r84-verdict.md 与 corrigendum-1.md 逐字节不变；rev9 不回溯改判 revision 8 的 35 条腿，也不把它们并入 rev9 的 PASS/FAIL 集合",
          "rev8_legs_carry": "35（34 OK + 1 VOID）",
          "rev9_reuses_rev8_legs": false,
          "reason": "rev9 的 driver 新增掩码/entry 字段，rev8 的 raw 不含这些字段，无法在 rev9 checker 下举证；因此 rev9 必须跑自己的完整 84 腿"
        },
        "epoch_semantics": {
          "frozen_before_any_leg_of_epoch": true,
          "frozen_before_any_r84_leg": false,
          "why": "冻结时刻已有 revision 8 的 35 条腿；『r84 从未开跑』不再成立，但『r84-rev9 这条 epoch 一条腿都没有』必须成立",
          "guards": [
            "G1.5 检查 freeze.frozen_before_any_leg_of_epoch == true 且 epoch 声明存在",
            "G1.11 检查 legs/LEDGER.jsonl 在冻结时为空（0 行），且不存在任何 rev9 腿目录",
            "G6.4 检查 frozen_at_utc 早于第一条腿的 start_utc"
          ]
        },
        "criteria_defect_fixes": [
          {
            "id": "FIX-9.1",
            "what": "G5.7 判据化（闭集掩码 + span 独立扫描）",
            "why": "revision 8 的 checker 比较未掩码 response_bytes，与 void_conditions[4] 原文冲突，真实 F1/L1 必 FAIL"
          },
          {
            "id": "FIX-9.2",
            "what": "runner.py 的 batch 分类顺序",
            "why": "void_conditions[1] 的『含 pipeline 内 quota_exceeded』子句在 revision 8 的 harness 里不可达（D-19）"
          },
          {
            "id": "FIX-9.3",
            "what": "同槽位 rerun 布局 + G6.14/G6.15",
            "why": "revision 8 不存在被冻结文本允许且不需手改 LEDGER 的重跑路径（C1）"
          },
          {
            "id": "FIX-9.4",
            "what": "void_conditions[3] 收窄",
            "why": "revision 8 把 L1 row_count_mismatch 写进 void，但 checker 实际判 fail；rev9 让文本与实现一致，方向为收紧"
          }
        ],
        "known_instrument_defects_disposition": {
          "R-1": "延后（不改驱动）：aggregate.py 与 checker 的 bootstrap 抽样顺序相反，声明的 ci.R_round 与 checker 相差 <=7.5e-4；判决一律以 checker 自身 CI 为准，报告标注该差异。rev9 不重写统计实现（重写会动 second_impl 对拍面）",
          "R-2": "显式声明：「第二次 --closing 必失败」不成立（git 允许空提交被拒，但不保证报错形态）；rev9 的 closing 在空暂存时 SystemExit，行为不变",
          "R-3": "显式声明：checker 不校验声明的 CI 数值，只复核点估计与门判定；报告中的 CI 仅作披露（rev9 不新增该门，属报告项）",
          "R-4": "修复（收紧）：payload_probe.byte_identity=null 或 comparisons<2 由 PASS 改为 NOT_PROVEN(NP-BYTE)；false 仍 FAIL",
          "R-5": "显式声明：生产者 Gate 0 仪器门只覆盖 5 项判据中的 2 项；rev9 不以生产者门代替 checker 门",
          "R-6": "修复（收紧，仅在生产者侧披露）：生产者 latency/retention 门不计 A 臂 fail/void，比 checker 宽松；rev9 继续以 checker 为唯一判决，生产者输出标 declared_by=r84_campaign.py 且不参与判决",
          "R-7": "消解（按更严者固定）：冻结 checks 的 soak 门按**两臂**判定，而 criteria 文本写 F 臂；rev9 采用两臂（更严），并在 revision_9 显式记录该冲突与消解，不再静默继承",
          "R-8": "修复：freeze.txt 的 drivers_sha256 行必须是 rev9 实测值（rev9 的 freeze.txt 不留过期行；drivers 清单见 legs/drivers.sha256）"
        },
        "not_retroactive": "revision 9 只对 revision 9 冻结之后的测量腿生效；不重评 revision 8 的 35 条腿，不修改其任何字节，不把 rev8 的 NOT_PROVEN 当作 rev9 的起点"
      }
    },
    {
      "op": "add",
      "path": "known_gaps[17]",
      "value": {
        "id": "KG-17",
        "title": "B1 的 execute entry 记账在 revision 8 被配额拒绝与 harness 分类共同破坏（已在 rev9 闭合）",
        "fact": "revision 8 的三条 B1 腿各有 19 条 row_count_mismatch；经 drop-entry-verification.md P1-P8 与 corrigendum-1.md COR-1/COR-2 复核：平台没有丢条目，每个被 500 rps 令牌桶拒绝的顶层 execute 被替换为一条 77 B 的 type=\"error\"、code=quota_exceeded step entry（HTTP 仍 200），单条 ok execute entry 的字节数在六个分组反解为 242.4-243.7 B；runner.py:538-541 随后把 quota_exceeded 覆盖为 row_count_mismatch，使 void_conditions[1] 不可达",
        "consequence": "revision 8 的 B1 门不可计算（3/16 腿），且三条腿的分类错误",
        "closed_by": [
          "performance.b1_pacing：3 块 x 20 + 2.0 s，每块 441 次准入 < 500 令牌，消除拒绝来源",
          "legs/scripts/harness/issue28/runner.py 的分类顺序修复：step 级 error_code 不再被 batch 分类覆盖，void_conditions[1] 恢复可达",
          "performance.response_entry_invariant + G5.8：entry 记账成为硬不变量"
        ],
        "must_not": "不得把本项当作 rev9 的免责理由：rev9 中若出现 response_error_entries == 0 的记账不符，一律 FAIL；只有 error-entry 签名（error_entries > 0）才允许映射 NOT_PROVEN(NP-PLATFORM)"
      }
    },
    {
      "op": "replace",
      "path": "freeze_revision",
      "value": {
        "revision": 9,
        "supersedes_freeze_sha256": "a6b30dbb9c5ca11b89523d1165953633bc31c79cb0bcea3a1d52288e7cd76acf",
        "supersedes_commit": "0de49d9aa7ff5863ca2159becbd603f6364ea9fd",
        "supersedes_frozen_at_utc": "2026-11-09T01:23:26Z",
        "revision_reason": "revision 8 的 campaign 在 35/84 腿终止，三条独立充分理由判不可合入（round-r84-verdict.md）：G5.7 是 checker 自增约束、B1 三腿本应 VOID、无合规重跑路径。revision 9 修这三处（G5.7 判据化、runner 分类顺序、同槽位 rerun 布局）并要求重跑自己的完整 84 腿 epoch；不改任何阈值/样本量/统计口径/配额/腿序语义。",
        "measurement_legs_at_freeze": 0,
        "performance_legs_started": false,
        "gate0_started": true,
        "note": "revision 9 是一次 epoch 重置：不继承 revision 8 的任何腿数据，不回溯改判，不修改 revision 8 的任何字节。revision 8 的原始 note 保留在 revision_9.revision_8_is_unchanged 与 ../round-r84-verdict.md 中。",
        "change_control": "criteria.json / thresholds.json / checks/** / protocol.md / gate0.md / adversarial.md / 本文件在冻结后只读；执行期间任何偏离写入 deviations.md 并显式降级",
        "construction_probe_started": false,
        "epoch": "r84-rev9",
        "measurement_legs_at_freeze_prior_epochs": 35,
        "performance_legs_started_prior_epochs": true,
        "gate0_started_note": "Gate 0 / Gate 0-X1 已在 revision 8 完成；rev9 另做 Gate 0-ENTRY / Gate 0-BYTE（非测量腿，不写 legs/、不写 LEDGER）"
      }
    },
    {
      "op": "replace",
      "path": "freeze",
      "value": {
        "revision": 9,
        "supersedes_freeze_sha256": "a6b30dbb9c5ca11b89523d1165953633bc31c79cb0bcea3a1d52288e7cd76acf",
        "revision_reason": "revision 8 不可合入（35/84 腿 + 3 条独立理由）；revision 9 修判据/驱动缺陷并要求全量重跑自己的 84 腿 epoch",
        "frozen_before_measurement": true,
        "measurement_legs_at_freeze": 0,
        "performance_legs_started": false,
        "gate0_started": true,
        "construction_probe_started": false,
        "must_record_at_freeze": {
          "recorded_in": "freeze.txt",
          "note": "rev9 的内容文件（criteria.json、thresholds.json、checks/check.py、checks/second_impl.py、checks/check-pins.json、protocol.md、gate0.md、adversarial.md）的 sha256/行数/字节数记录于 rev9/freeze.txt；freeze.txt 自身 sha256 由协调者与验证者独立回查（文件不能包含自身哈希）。必须同时记录 revision=9、epoch=r84-rev9、supersedes_freeze_sha256 与 revision_reason。字节数必须现算，不得抄写。revision 8 的原始 note 保留在 revision_9.revision_8_is_unchanged 与本目录 ../freeze.txt 中。",
          "byte_count_source": "执行者必须用 `git show <rev>:<path> | wc -c` 现算，不得抄写；freeze.txt 自身不写自己的字节数（避免自指）",
          "construction_probe_is_not_a_measurement_leg": "construction probe 的产物只用于证明构造可执行，不计入 measurement_legs；它不是 performance 腿，其数字不得作为性能结论（protocol.md §13）。"
        },
        "must_record_at_measurement_start": {
          "recorded_in": "每条腿的 leg.txt（字段见 protocol.md §6）",
          "platform_binary_sha256": "每条腿开始与结束各核一次",
          "worker_binary_sha256": "每条腿开始与结束各核一次",
          "launcher_dev_py_sha256": "候选提交版本的 dev.py；必须与 `git show e5607b14:prototypes/v1/platform/dev.py` 的 sha256 一致",
          "fixture_seed_script_sha256": "092c2ad78024084cc9364de6b7710276e2fd04a03a552cc61dd1699f86626210",
          "image_digest": "本轮为宿主本地二进制栈 ⇒ 记为 native-local 并记录 uname -srm",
          "host": "uname -srm、load average、可用磁盘",
          "quotas": "平台默认值（见 identity.quotas），不放宽",
          "arm_environment": "该腿注入的两个开关值 + worker environ 中实际观察到的键值",
          "epoch_rule": "rev9 的 leg.txt 必须记录 epoch=r84-rev9 与 freeze_commit；freeze_commit 必须等于 freeze.txt 的冻结提交；revision 8 的 35 条腿不属本 epoch"
        },
        "immutability": "criteria.json 冻结后只读。Gate 0、A/B、对抗与崩溃恢复的结果分别写入 gate0/、legs/、adversarial/、crash-recovery/，不得回写本文件。任何偏离必须写进 deviations.md 并在结论里显式降级。",
        "epoch": "r84-rev9",
        "frozen_before_any_leg_of_epoch": true,
        "frozen_before_any_r84_leg": false,
        "measurement_legs_at_freeze_prior_epochs": 35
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
      "desc": "retest_rule 仍只允许 void 条件重跑、仍点名三个 FAIL 类、上限仍是 2，且指向同槽位布局",
      "check": "all(s in root['performance']['verdict_rules']['retest_rule'] for s in ('fail_conditions[0]', 'fail_conditions[1]', 'fail_conditions[2]', '同一槽位最多 2 次重跑', 'performance.rerun_layout')) and root['performance']['rerun_layout']['budget']['max_reruns_per_slot'] == 2 and root['performance']['rerun_layout']['budget']['max_attempts_per_slot'] == 3"
    },
    {
      "id": "A12",
      "desc": "fail_conditions[0..1] 与 void_conditions[0,1,2,5..8] 与 R83 逐字相同；只允许 void_conditions[3]/[4] 变更与 fail_conditions[2] 新增",
      "check": "root['performance']['fail_conditions'][0] == r83['performance']['fail_conditions'][0] and root['performance']['fail_conditions'][1] == r83['performance']['fail_conditions'][1] and len(root['performance']['fail_conditions']) == 3 and len(root['performance']['void_conditions']) == 9 and all(root['performance']['void_conditions'][i] == r83['performance']['void_conditions'][i] for i in (0, 1, 2, 5, 6, 7, 8))"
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
      "desc": "8 个 NP ID 齐全；revision 8 的 6 个 ID 相对次序不变；三门闭集等于 reason_priority 投影到自身集合的子序列；soak 闭集不含 REPORTING/TAIL/EFFICACY",
      "check": "root['performance']['statistics_v84']['reason_priority'][0:2] == ['NP-REPORTING', 'NP-VOID'] and [x for x in root['performance']['statistics_v84']['reason_priority'] if x in {'NP-REPORTING', 'NP-VOID', 'NP-INSTRUMENT', 'NP-NOT-RUN', 'NP-TAIL', 'NP-EFFICACY'}] == ['NP-REPORTING', 'NP-VOID', 'NP-INSTRUMENT', 'NP-NOT-RUN', 'NP-TAIL', 'NP-EFFICACY'] and 'NP-PLATFORM' in root['performance']['statistics_v84']['reason_priority'] and 'NP-BYTE' in root['performance']['statistics_v84']['reason_priority'] and len(root['performance']['statistics_v84']['reason_priority']) == 8 and all(root['performance']['statistics_v84']['gate_reason_closure'][g] == [x for x in root['performance']['statistics_v84']['reason_priority'] if x in set(root['performance']['statistics_v84']['gate_reason_closure'][g])] for g in ('concurrency_x1', 'soak', 'non_inferiority_latency')) and 'NP-REPORTING' not in root['performance']['statistics_v84']['gate_reason_closure']['soak']"
    },
    {
      "id": "A22",
      "desc": "三门（concurrency_x1 / soak / non_inferiority_latency）的门对象 not_proven_reasons 与 gate_reason_closure 逐项一致（同一闭集，无第二处定义冲突；v5 修 P1：v4 为恒真式且两门缺字段）",
      "check": "all(sorted(root['performance']['gates'][g]['not_proven_reasons']) == sorted(root['performance']['statistics_v84']['gate_reason_closure'][g]) for g in ('concurrency_x1','soak','non_inferiority_latency'))"
    },
    {
      "id": "A23",
      "desc": "op 清单只含 replace/add，计数 42（revision 8 的 26 + revision 9 的 16）",
      "check": "len(OPS) == 42 and all(o['op'] in ('replace', 'add') for o in OPS)"
    },
    {
      "id": "A24",
      "desc": "阈值清单 40 项，且 0.90/0.80/1.10/1.35/1.30/1.20/1.50 一个不改",
      "check": "root['performance']['thresholds']['x1_throughput_floor'] == 0.90 and root['performance']['thresholds']['x1_ci_lower'] == 0.80 and root['performance']['thresholds']['x1_p95_ceiling'] == 1.10 and root['performance']['thresholds']['x1_p95_ci_upper'] == 1.35 and root['performance']['thresholds']['x1_p95_hard_fail'] == 1.30 and root['performance']['thresholds']['x1_slow_rate_ratio'] == 1.20 and root['performance']['thresholds']['x1_slow_rate_fail'] == 1.50 and len(root['performance']['thresholds']) == 40"
    },
    {
      "id": "A25",
      "desc": "B1 的 legs_order_round1/2 必须是 8 元素，且逐项等于 X1S 的冻结序",
      "check": "root['performance']['scenarios'][3]['legs_order_round1'] == ['C','F','F','C','C','F','F','C'] and root['performance']['scenarios'][3]['legs_order_round2'] == ['F','C','C','F','F','C','C','F'] and root['performance']['scenarios'][3]['legs_order_round1'] == root['performance']['scenarios'][8]['legs_order_round1'] and root['performance']['scenarios'][3]['legs_order_round2'] == root['performance']['scenarios'][8]['legs_order_round2']"
    },
    {
      "id": "A26",
      "desc": "entry 不变量的期望值必须与 B1 的 20 连发 + 1 close 一致，且 fail_conditions 有 3 条",
      "check": "root['performance']['response_entry_invariant']['expected']['B1.batch-20|json-pipeline'] == {'request_entries': 21, 'execute': 20, 'close': 1, 'error': 0} and len(root['performance']['fail_conditions']) == 3"
    },
    {
      "id": "A27",
      "desc": "byte_invariant 的掩码键集合是闭集，且每个 gated 场景都有条目",
      "check": "sorted(k['key'] for k in root['performance']['byte_invariant']['json']['masked_keys']) == ['baton', 'last_insert_rowid', 'query_duration_ms'] and sorted(f['field'] for f in root['performance']['byte_invariant']['protobuf']['masked_fields']) == [4, 8] and len(root['performance']['byte_invariant']['json']['scope']) == 5"
    },
    {
      "id": "A28",
      "desc": "reason_priority 必须是全序且含全部 8 个 NP 标签；gate_reason_closure 必须落在其中",
      "check": "root['performance']['statistics_v84']['reason_priority'] == ['NP-REPORTING', 'NP-VOID', 'NP-PLATFORM', 'NP-BYTE', 'NP-INSTRUMENT', 'NP-NOT-RUN', 'NP-TAIL', 'NP-EFFICACY'] and sorted(root['performance']['statistics_v84']['not_proven_reasons'].keys()) == ['NP-BYTE', 'NP-EFFICACY', 'NP-INSTRUMENT', 'NP-NOT-RUN', 'NP-PLATFORM', 'NP-REPORTING', 'NP-TAIL', 'NP-VOID'] and all(set(v) <= set(root['performance']['statistics_v84']['reason_priority']) for v in root['performance']['statistics_v84']['gate_reason_closure'].values())"
    }
  ],
  "assertion_eval_contract": "每条 check 是一个 Python 表达式，在 globals={__builtins__:{}, json, hashlib, re, norm, root, r83, thr, THRESHOLDS_JSON, NOTFOUND, OPS, apply_seq, apply_indep, paths_with, resolve, safe_resolve, set, len, all, sorted, sum} 下求值，必须为 True；任何表达式抛异常（含 KeyError/NameError）一律按 False 处理。norm(t) = 折叠连续空白 + strip + 追加一个 LF（UTF-8）。THRESHOLDS_JSON 只有一个合法来源：随本文档一同冻结的字面量表——附录 C 的 thresholds 块（等价于 thresholds.json 的 'thresholds' 键，40 项）。**禁止从合并后的 root 取值**（例如 root['performance']['thresholds']）：那会让 A03 退化成 x == x 的恒真式。合法实现只有两种：加载文档时取附录 C 的块；或从 R83 criteria.json + 本清单的 26 个 op 重放（重放结果必须与该字面量表逐项相等，A01/A23 保证 op 序列不变）。任何从 root 取值或从合并树回填的实现都违反本契约，checker 必须报错；NOTFOUND = safe_resolve 的缺失哨兵；resolve(path)/safe_resolve(path) 绑定到合并后的 root（单参数，A17 的用法）。"
}
```

## 5. revision 9 十五个报告项（`rev9-run/DISCLOSURES.md` 的 R1–R15）逐项承接

三选一：**fixed**（本轮修好）/ **explicitly-refused-with-reason**（明确不改并给理由）/
**non-blocking disclosure**（保留为披露，不构成阻断）。

| rev9 项 | 内容 | 处置 | 理由 |
|---|---|---|---|
| R1 | `deviations.md` D-24 与提交链不符 | non-blocking disclosure | 历史文档，属 rev9 证据面；rev10 不改写 rev9 的任何字节，只在身份模型里用 content/package 双提交消除同类歧义 |
| R2 | 设计正文尺寸不符未登记 | non-blocking disclosure | 本次归档 `design/r84-rev10-criteria-design.md` 与 `.peri/plans` 原件 `cmp` 逐字节相同（963 行 / 67,679 B / `179d6944…`），尺寸差不再存在 |
| R3 | `frozen_at_utc` 之后仍有定稿提交 | fixed | rev10 用 content/package 双提交 + `git diff --name-only` 自检；`freeze.txt` 的 sha 一律**在全部编辑完成后**重算（R-8 的过期 `drivers_sha256` 也一并消除） |
| R4 | `identity.fixture.rule` 与 `void_conditions[3]`/`retest_rule`/checker 冲突 | explicitly-refused-with-reason | 属判据正文互文，改它要移动正文行号；rev10 的正文一字不动。执行语义以 `void_conditions` 列表为准已在 rev9 记录，rev10 沿用 |
| R5 | G2.13 编号碰撞 | non-blocking disclosure | 两条检查都求值、输出可区分（G2.13 只用于「禁止顶层 -rerunN」）；rev10 未新增同号检查 |
| R6 | 两实现在非 Hrana 合法域分歧（400 例 40 mismatch） | fixed | 掩码规则统一为「按声明的值类型」，`query_duration_ms`/`last_insert_rowid` 接受数字或带引号的数字，`null`/对象/数组一律不掩；`--crosscheck` 的 X5b 用 400 个非法域样本断言 0 分歧 |
| R7 | `second_impl.py --crosscheck` 是空操作 | non-blocking disclosure | 对拍入口一直是 `check.py --crosscheck`；rev10 不移除 `second_impl` 的可导入性，但证据只引用 `check.py --crosscheck` |
| R8 | `rev9/` 内有 2 个 gitignored `.pyc` | non-blocking disclosure | rev10 的提交只按显式路径 `git add`，`.pyc` 不入库（`selfcheck`/MANIFEST 生成器显式跳过） |
| R9 | 报告表中 4 个文件的行/字节数过期（sha 一致） | fixed | rev10 的 `freeze.txt`/`MANIFEST.sha256` 全部**现算**，`selfcheck.py` 逐行重算；行/字节数不再手抄 |
| R10 | `check.py` 含 1 处 `eval()`（附录 C 断言求值） | non-blocking disclosure | `eval_assertion` 带 `__builtins__={}`，rev8/rev9 已有；rev10 不改求值路径（A03 自证实验仍在 `--self-check-mutation` 里） |
| R11 | 环境残留（r81 worker、`peri-r71-diag`） | non-blocking disclosure | 本轮未触碰该进程与容器；Gate 0 只用 25100–25109 |
| R12 | Gate 0-BYTE 的字节样本是脚本合成的 | fixed | Gate 0-REAL：真实栈、真实响应体、5 次重复、旧实现对照片（`gate0/real-bodies/`，6 例 0 mismatch） |
| R13 | B1 pacing 是已披露的测量条件变更 | non-blocking disclosure | 冻结值（3×20、块间 2.0 s）未变；rev10 只改仪器，不改 pacing |
| R14 | `void_reasons` 不校验闭集 | explicitly-refused-with-reason | 属 checker 门强度变更，且 rev9 已用执行纪律兜住；rev10 不新增门（新增的只有更严的仪器） |
| R15 | H-decisions 偏差 #4 措辞与 `freeze.txt` 不一致 | fixed | rev10 的 `freeze.txt` 明确列出 `freeze_commit`/`package_commit`/`identity_model`，H-decisions H-2 与之逐字一致 |

## 6. 本轮新增/收紧的门（0 处放松）

| 门 | 变化 | 强度 |
|---|---|---|
| G1.0 | 新增：非默认 `--freeze` 必须声明 `identity_frame=dryrun` | 新增（防伪造） |
| G1.11 | 改为「freeze.json 钉 pins + manifest，pins 钉期望字段」 | 等效（双提交模型下唯一可达方向） |
| G1.12 | 新增：append-only 前缀 + 逐行可解析 | 新增（替代 0 字节钉） |
| G5.7 | cursor duration 期望值 0（前提更正）+ 结构 step/rows 断言 | 净收紧（旧断言恒真） |
| G5.8 | 追加 `total == request_entries` | 收紧 |
| G5.9 | 新增：X1 扩展 entry 不变量 | 新增 |
| G6.6 / G6.12 / G6.13 | 缺失/不等由 NP 改为 FAIL | 收紧 |
| G6.16 | 新增：五戳与冻结值逐条比对 | 新增 |
| G6.17 | 新增：LEDGER git 前缀重放 | 新增 |

**未变**：40 个阈值、样本量（F1/L1 125、B1 60、H1 20、W1 20、X1L 204、X1S 4000/3200/16）、
统计口径（tm10/线性分位/bootstrap 2000 seed 20261108/Fisher 单侧/tail 4.0ms）、`legs_order`、
`void_conditions`、`fail_conditions`、`response_entry_invariant.expected`、`byte_invariant`、
配额、NP 词汇（8 个）。

## 7. rev9 证据的处置（R5）

- `rev9/` 与 `rev9-run/` **一字节未动**（`git diff --stat` 为空）。
- rev9 的 12 条完整腿 + 1 条不完整腿（`f1-protobuf-pipeline-a-r1-1`，无 `raw.jsonl`）只作证据：
  不复用、不补跑、不并入 rev10 的判决集合；`legs/_prior-epoch-r84-rev9/MANIFEST.sha256` 记录其 sha 清单与
  `verdict=none`。
- **`legs-facts.tsv` 第 13 行的更正（只写在这里）**：该行 `leg_commit=26c0a9f9…` 实为 **rev8 同名腿**的提交
  （criteria `a31caaac` / freeze `0de49d9a`，05:18Z，早于 rev9 冻结）；rev9 第 13 条腿**没有提交**。
  按 R5，rev9 的证据文件不原地修改。

## 8. 复现

```bash
python3 -B rev10/scripts/make_rev10_criteria.py --rev9 rev9/criteria.json --out rev10/criteria.json
python3 -B rev10/checks/check.py --self-test --crosscheck --self-check-mutation \
        --threshold-liveness --mutation-matrix-rev10 --legacy-r83 --r83-root /private/tmp/r83-construction/wt
python3 -B rev10/scripts/gate0_real_bodies.py --out rev10/gate0/real-bodies --port 25100
python3 -B rev10/checks/fixtures/make_campaign_rev10.py /private/tmp/r84-rev10-dryrun --force
python3 -B rev10/checks/check.py --legs /private/tmp/r84-rev10-dryrun/legs --criteria rev10/criteria.json \
        --r83-root /private/tmp/r83-construction/wt \
        --freeze /private/tmp/r84-rev10-dryrun/identity/freeze.json \
        --freeze-txt /private/tmp/r84-rev10-dryrun/identity/freeze.txt \
        --json-out /private/tmp/r84-rev10-dryrun/checker.json
python3 -B rev10/scripts/dryrun_accept.py /private/tmp/r84-rev10-dryrun/checker.json
python3 -B rev10/checks/fixtures/inject_rev10.py /private/tmp/r84-rev10-dryrun
python3 -B rev10/scripts/selfcheck.py
```

## 9. 边界

- 候选 `e5607b14` 与两侧二进制**未改一个字节**；本轮无测量腿。
- 干跑数据的时长是**合成常数**（A=20.0、C=F=10.0 ms），只证明仪器可用，**不是性能证据**。
- 单机 macOS + 本机卷，不构成容量或 SLA 证明。

## 10. 字面量阈值表（与 revision 9 逐字节相同，唯一合法的 THRESHOLDS_JSON 来源）

本块的 `thresholds` 与 `checks/thresholds.json` 的 `thresholds` 键逐项相等（G1.8）；
**禁止从合并后的 `root['performance']['thresholds']` 取值**（那会让 A03 退化成 `x == x`）。

```json
{
  "thresholds": {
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
}
```
