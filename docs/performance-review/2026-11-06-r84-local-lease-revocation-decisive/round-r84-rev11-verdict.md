# R84 rev11 纪元终止裁定（scope-FAIL，无判决）

- 归档时间（`date -u`）：`2026-11-09T11:15:00Z`（UTC 日期 **2026-11-09**）
- 分支：`round/r84-construction`；分支起点：`main@ea63e9f6`（**未改动**）
- 裁定落盘前 HEAD：`200d9b2f516ce908631973394a1c18a3faaf6700`；本文档随归档提交落盘
- 冻结身份：`criteria_sha256=f0fa8cf8f7cf3fa1…`（`f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff`）、
  `criteria_commit=7f27eb95943e`、`freeze_tree=bdf5ed1a5905…`、`freeze_tag_object=absent`、
  `protocol_sha256=4d7f524a043a…`
- 候选：`e5607b143ec2101628c7972a680a6362c9869965`（父 `5f811433…`，12 文件 +1,511/−12；**本裁定不对候选做任何性能评价**）
- 性质：**只读归档与裁定**。本轮未改判据、未改驱动、未改 checker、未重跑任何腿、未产生新测量、
  未启动任何栈或容器、未绑定任何端口、未修改 `rev11/` 冻结包任何一个字节。

## 1. 顶层判决

**`VERDICT: FAIL`**

这是 **scope-FAIL**：**campaign 无法产出合法判决**。它**不是**候选性能 FAIL，不能据此判定
候选 `e5607b14` 更快或更慢，也不能据此拒绝候选。

采信的复核原话（逐字，不得改写）：

```text
CAMPAIGN_EVIDENCE: PARTIAL
VERDICT_OBTAINABLE: no
EPOCH_DECISION: terminate-without-verdict
REV11_IDENTITY_FIX: WORKS
```

依据（不可分割的三件事）：

1. 冻结 checker 在完整 84 腿证据上**崩溃**，没有 `GATES:`、没有 `VERDICT:`、没有 `MERGE_ALLOWED:`、
   没有 JSON（`rev11-run/campaign-verify/orig-check.err`、`check-run1.err`）。
2. 把 H1 排除出性能求值后可求值集合仍出现 **7 条非 PASS**，`gate_mapping` 第 (1) 步直接给 **FAIL**
   （`rev11-run/campaign-verify/diag_gates.out`：`final label after gate_mapping: ('FAIL', [], ['G5 safety invariant broken (-> FAIL): G5.3,G5.7'])`）。
3. 即使修好 H1/B1 证据，仅剩 `G6.17` 时也只会退到 `NOT_PROVEN(NP-VOID)`，仍 `MERGE_ALLOWED: false`。

**协调者不得推翻、不得降级、不得事后改判据。** 本裁定是纪元级终止记录，不是可由后续讨论改写的
候选评价；任何「按现有证据算作 PASS / 算作可合入」的表述都与冻结判据和冻结 checker 的行为冲突。

## 2. 84 腿证据真实性

结构性证据**完整**，可用性**不完整**（PARTIAL）。

| 项 | 观测 | 证据 |
|---|---|---|
| 腿目录 | **84/84** 存在；plan 84 行；目录名与 plan 的 leg_id 集合完全一致 | `campaign-verify/analyze_legs.out`（`leg dirs: 84 plan: 84`、`expected ids: 84 match dirs: True`） |
| rev11 提交 | **84/84** 腿各有 1 条 `r84-leg:` 提交（`criteria_sha16=f0fa8cf8f7cf3fa1`）；`G6.11 PASS` | `campaign-verify/g6_17.out`（按 `criteria_sha16` 计数 35/12/**84**）；`diag_gates.out` G6.11 |
| LEDGER | **84 行**、84 个唯一 leg_id、与目录集合相等；`start_utc` 严格单调（G6.9 PASS） | `campaign-verify/analyze_legs.out`；`diag_gates.out` G6.9 |
| 端口 | **84** 个唯一端口，**25000–25083**，与 `plan.txt` 一一对应 | `rev11-run/campaign/invariants-summary.json`（`ports.count=84, unique=84, matches_plan=true`） |
| 二进制身份 | **84/84** 腿 `preflight.platform_sha256 == platform_sha256_frozen`、`worker_sha256 == worker_sha256_frozen`、`fixture_sha256 == fixture_sha256_frozen` | 逐腿 `rev11/legs/*/meta.json` 复核；`G6.16 PASS` |
| 审计链 | **84/84** `head==tail`，**0** sequence gap，**0** previous-mismatch，合计 **270,754** 条记录 | `invariants-summary.json` `audit_chain` |
| 失败面 | **0** 个 5xx、**0** 个 `outcome_unknown`、**0** 个 503、**0** 个 `audit_unavailable` | `invariants-summary.json` |
| harness | `warnings` / `fatal` **0 / 0**（84/84） | `invariants-summary.json` |
| 停止 | **84/84** clean（`reason=terminal_proof_written`、`unresolved_operations=false`、docker stop exit 0） | `invariants-summary.json` `stop_clean=84` |
| fixture | **84/84** `complete=true`（201 threads / 8,625 messages / 20,177,069 chars / list_threads 40） | `invariants-summary.json` |

**可用性：PARTIAL。**

| 状态 | 腿数 | 事实 |
|---|---:|---|
| `OK` | **60** | F1 json 12、F1 protobuf 12、L1 8、W1 8、X1L 4、X1S 16 |
| `FAIL` | **8** | H1 json-cursor 全部：`harness_exception`（`TypeError`），**无 `raw.jsonl`、无计时样本** |
| `VOID` | **16** | B1 json-pipeline 全部：`http_429` / `quota_rejection`（308 个 `quota_exceeded` 样本） |

⇒ **24/84 腿不可用作有效测量**（8 H1 + 16 B1）。这 24 条腿的目录、`meta.json`、`metrics.json`
（H1 只有这三个文件）与 B1 的 `raw.jsonl` 全部原样保留，未删除、未回填、未重算。

## 3. 阻断缺陷表

级别定义：**P0** = 单独即可让纪元无法产出合法判决；**P1** = 使某个门不可求值或门值不可信；
**P2** = 证据缺失但非判决决定项（非阻断）。

| ID | 位置 | 机制 | 级别 |
|---|---|---|---|
| **D-F3** | `rev11/legs/scripts/harness/issue28/runner.py:740` 写 `cextra["response_cursor_rows"]`；`Measurement` 字段表 `:34-73` 无该字段 | H1 cursor 腿构造 `Measurement` 时抛 `TypeError: unexpected keyword argument 'response_cursor_rows'` ⇒ 8 条 H1 腿 FAIL、无 `raw.jsonl`、`samples_timed=null` | **P0（根因）** |
| **D-F4** | `rev11/legs/scripts/aggregate.py:555`（`raise NotComputable("no timed samples")`）、`:622`（H1 调用点）；`rev11/legs/scripts/r84_campaign.py:closing()`（`:248` 首先 `aggregate_results()`） | H1 零样本 ⇒ `--closing` 在聚合阶段崩溃，冻结生产者**写不出** `perf-results.json` / `retention.json` / `summary.md`，也走不到 `r84-campaign:` 提交 | **P0** |
| **D-F5** | `rev11/checks/check.py:4616`（`arm_latency_metrics(arms["C"], …)`）→ `:1423`（`raise ValueError("no timed samples")`）；模块级 `:6757-6763` 只捕获 `CheckerError` | 同一零样本条件让 checker 以未捕获 `ValueError` 退出码 1：无 `GATES` / `VERDICT` / JSON，**判决不可得** | **P0** |
| **D-F6.17** | `check.py:3641` 以**仓库根**解释 `legs/LEDGER.jsonl`；`:3619-3636` 把 first-parent 上 **131** 条 `r84-leg:` 全量索引；`:3670-3672` 罚 `84 != 131` | 真实 LEDGER 在 `docs/performance-review/…/rev11/legs/LEDGER.jsonl`，仓库根路径在全部历史中 **0** 个提交；且 131 条含前置纪元（rev8 35 + rev9 12 = 47）。即使 H1 修好，G6.17 也必然 FAIL ⇒ `NP-VOID` | **P1** |
| **D-F6.8** | `check.py:3241-3245` 对空 `raw_sha256` 判 FAIL | 冻结生产者给无 `raw.jsonl` 的腿写 `raw_sha256=null`（8 条 H1），G6.8 直接 FAIL；根因是 D-F3 | **P1（根因 D-F3）** |
| **D-F6.7** | `perf-results.json` 缺失 ⇒ 声明值不可得 | G6.7 报 missing gates（`non_inferiority_latency` / `non_inferiority_h1` / `concurrency_x1` / `soak` / `write_w1` / `retention`）与 missing `applies_to`；根因是 D-F4 | **P1（根因 D-F4）** |
| **D-F5.3** | 8 条 H1 `metrics.after` 为空 | `session_seats` / `active_permits` / `unknown_held_permits` **absent**（24 个缺失字段 = 8×3），G5.3 FAIL；「84/84 全为 0」不成立 | **P1** |
| **D-F5.7** | B1 16 腿产生 **56** 个不同 `response_masked_sha256`；`response_masked_sha256` / `payload_probe` 字段 absent | G5.7 FAIL：同一场景内掩码字节不一致（quota 错误回复改变了掩码字节），且 8 处 span/accounting 缺失 + `payload_probe.byte_identity=absent` | **P1** |
| **D-F2.10** | 8 条 H1 `0 timed != 20` | G2.10 FAIL：样本数不符；根因是 D-F3 | **P1** |
| **D-F3.7** | `perf-results.json` 缺失 | G3.7 `NOT_PROVEN`（`NP-INSTRUMENT: collection missing`），是 97 行中**唯一真实 NP-INSTRUMENT 行**；非阻断 | **P2（非阻断）** |
| **D-B1-PACING** | `rev11/legs/scripts/legrun.py:64-66` 用**元组**键 `("B1.batch-20","json-pipeline")` 建 `PACING`；`:507` 用**字符串** `PACING.get(scenario, …)` 查询 | 恒取 `(0, 0.0)` ⇒ 判据 `performance.b1_pacing` 的「3 块 × 20 样本 + 2.0 s 停顿」从未生效；实测 `timed_seconds` **1.42–1.54 s**（应有 ≥5.4 s），60 样本 × 20 次 execute 连续打满 500 rps 桶 ⇒ **16 腿全 VOID** | **P1（门值不可信）** |
| **D-GATE0X1** | `rev11/legs/` 缺 `_gate0-x1-run1` / `_gate0-x1-run2`；`check.py:4412-4416` 判 missing | `concurrency_x1` 与 `soak` 在任何真实 campaign 上**先天** `NP-INSTRUMENT`（冻结件里没有 Gate 0-X1 运行） | **P1** |
| **D-RERUN-UNIMPL** | 冻结生产者无 `r84-void:` 提交路径、无同槽位重试实现 | `criteria.performance.rerun_layout.immediate_rerun` 要求 VOID 后同槽位立即重试，但 **16 条 B1 VOID 未重跑**；`plan.txt` 的 `rerun_index` 全为 0，手工重跑会追加第二行同 `leg_id`（违反 G6.8） | **P1** |
| **D-H1-UNCLASSIFIED** | `harness_exception` 既不在 `fail_conditions`（3 条）也不在 `void_conditions`（9 条） | H1 的 `TypeError` **没有合法 FAIL 归类，也没有合法重跑依据**；执行者「H1 属 `fail_conditions` 故不能重跑」的说法不成立 | **P1** |

**非阻断项（必须记录，不影响上述阻断判定）：**

| ID | 事实 |
|---|---|
| **D-ADDENDUM-PRECEDENCE** | `performance.verdict_rules_addendum_v84` 声明 Gate 0-X1 缺失时 `concurrency_x1` 与 `soak` **同时** `NP-INSTRUMENT`；但 `phase_b` 的 B4（soak）先于 B5 求值，实测 `soak r2 = FAIL`。分类口径不一致，**非阻断**（两条路径都关闭合入） |
| **D-DRYRUN-NONREP** | 干跑在独立工作区 `/private/tmp/r84-rev10-dryrun`（独立 `.git`）执行，其 `legs/` 在**仓库根**、且含**合成**的 `_gate0-x1-run1|2`。因此 G6.17 的「真实路径 + 131 条索引」与 Gate 0-X1 缺失都不会在干跑中暴露；干跑 `PASS/84 腿/6 门全 PASS` 不具代表性 |
| **LEDGER schema 不一致** | 实际 LEDGER 行字段为 `arm/end_utc/index/leg_id/raw_equals_soak/raw_sha256/soak_raw_sha256/start_utc/round/scenario`，缺 `criteria.performance.rerun_layout.ledger.fields` 要求的 `rerun_index` / `void_attempts` / `commit` |
| **X1L 的 4 条 `concurrency_metrics`** | 每腿 204 行 = 200 条 `record_type=concurrency` + 4 条 `record_type=concurrency_metrics`；经核验为**合法结构记录**，不是污染 |

## 4. 7 条非 PASS 行

在**保留全部 H1 证据目录**、把 H1 排除出性能求值后的可求值集合（诊断，不是判决）共 **97 行**：

**`PASS 90 / FAIL 6 / NOT_PROVEN 1`**（`campaign-verify/full_rows.out`）。

| # | 行 | 标签 | 摘要 |
|---|---|---|---|
| 1 | `G2.10` | **FAIL** | 8 腿样本数错误：`h1-…: 0 timed != 20` |
| 2 | `G3.7` | **NOT_PROVEN** | `perf-results.json` absent ⇒ `NP-INSTRUMENT: collection missing`（唯一真实 NP-INSTRUMENT 行） |
| 3 | `G5.3` | **FAIL** | 8 条 H1 的 `session_seats` / `active_permits` / `unknown_held_permits` absent（24 个缺失字段） |
| 4 | `G5.7` | **FAIL** | B1 内部 56 个不同 `response_masked_sha256`；8 处 span/accounting 缺失；`payload_probe.byte_identity=absent` |
| 5 | `G6.7` | **FAIL** | 缺失 6 个 gate 与 4 个 `applies_to`（`perf-results.json` 缺失的后效） |
| 6 | `G6.8` | **FAIL** | LEDGER 内容锚点不一致：4+ 条 H1 `raw_sha256 missing` |
| 7 | `G6.17` | **FAIL** | LEDGER 历史非 append-only：前置纪元提交在仓库根路径下 `LEDGER absent` |

`gate_mapping`（`check.py:4778`）的两条路径都关闭合入：

- **第 (1) 步**：performance FAIL 或 **G5 FAIL ⇒ FAIL**（永不改写）。当前证据下 `G5.3` + `G5.7`
  直接命中，最终标签是 **FAIL**，evidence 原文
  `G5 safety invariant broken (-> FAIL): G5.3,G5.7`。
- **第 (2) 步**：非 G3/G4/G5/G8 的 FAIL 一律折成 **`NOT_PROVEN(NP-VOID)`**；若只剩 `G6.*`，
  标签就是 `NP-VOID`。

两条路径都 `MERGE_ALLOWED: false`。因此「本纪元只能停在 NP-VOID」**不精确**：
**当前证据下是 FAIL**；只有在**同时修好 H1 与 B1 证据、仅剩 `G6.17`** 时，才会是 `NP-VOID`。

## 5. 执行者报告与实测不符的 9 条

执行者的自报被独立复核覆盖；**以下以复核为准**。

1. **「Gate 0 通过、NP-INSTRUMENT=0」不成立。** Gate 0 的 `checker.json` 实为
   **PASS 87 / FAIL 7 / NOT_PROVEN 3**（66 条 static PASS + 31 条 data：21 PASS / 7 FAIL /
   3 NOT_PROVEN），**6/6 门 `NP-INSTRUMENT`**（`concurrency_x1`、`non_inferiority_h1`、
   `non_inferiority_latency`、`retention`、`soak`、`write_w1` 全为 `NOT_PROVEN` + `NP-INSTRUMENT`）。
   84 腿求值集合中还出现 `G3.7` 一行。执行者只统计了**行级** reason/evidence，漏掉了
   **门级** `reasons: ['NP-INSTRUMENT']` 的 6 个门，因此「NP-INSTRUMENT=0」不成立。
2. **「seats/permits 84/84 全为 0」不成立。** 只有 **76/84** 可确认归零；8 条 H1 的
   `metrics.after.platform` 三个字段全部 **absent**（24 个缺失），不能当作 0。
3. **「H1 属 `fail_conditions` 故不能重跑」不成立。** `harness_exception` **既不在**
   `fail_conditions`（3 条）**也不在** `void_conditions`（9 条），属**未分类**；
   因此既没有合法 FAIL 归类，也没有合法重跑依据（D-H1-UNCLASSIFIED）。
4. **「两条独立 G6 FAIL」不完整。** 实为**三条**：`G6.7`、`G6.8`、`G6.17`。
5. **前置纪元归属更正。** `8ea57180` 属 **rev8**（`criteria_sha16=a31caaac7ae7f9c0`），
   不是 rev11 的首腿；前置构成是 **rev8 35 + rev9 12 = 47**（`campaign-verify/g6_17.out`）。
6. **「`__pycache__` 为 0」全局不成立。** `$D/rev9` 下有 **4 个既有条目**（campaign 之前的
   未跟踪文件）；`rev11/`、`rev11-run/` 下确为 **0**（`campaign-verify/compliance.out`：
   `pycache anywhere 4`、`pycache under rev11/rev11-run 0`）。
7. **「修好 F3/F4/F5 后判决只能是 NP-VOID」不精确。** 见第 4 节：B1 的 quota 污染仍让
   `G5.7` FAIL ⇒ 第 (1) 步 **FAIL**；只有 H1 与 B1 证据都修好、仅剩 `G6.17` 时才是 `NP-VOID`。
8. **absent/missing 被当成 0 的统计口径错误。** 与第 1、2 条同源：把「字段不存在」计为
   「已归零 / 无异常」，从而把 8 条 H1 的 G5.3 失败藏进「84/84 全 0」。
9. **执行者 D-3 诊断低估阻断项。** 该诊断删除了 8 个 H1 目录、并在 git 仓库之外运行，
   因此**漏掉** `G2.10` / `G5.3` / `G6.8`，并把 `G6.10–G6.13` 退化为 `NP-INSTRUMENT`；
   它报告的「`VERDICT: FAIL`、`MERGE_ALLOWED: false`」方向正确，但**不完整**。

## 6. 执行者合规

**未发现隐瞒性违规。**

| 核对项 | 观测 | 证据 |
|---|---|---|
| 7 条受保护路径 | `rev10`、`rev10-run`、`rev9`、`rev9-run`、`deviations.md`、`round-r84-verdict.md`、`round-r84-rev9-verdict.md`：**`git diff --quiet` 全 exit 0**；`wt=0`、`pre..HEAD=0` | `campaign-verify/compliance.out` |
| tag | **41** 个，无 `r84` tag | `compliance.out` |
| `main` | `ea63e9f6…`，**未移动** | `compliance.out` |
| reflog | campaign 窗口内**只有 `commit:`**，无 reset/rebase/amend 类操作 | `compliance.out` |
| 远端 | 无远端分支 | `compliance.out`（`remote branch 0`） |
| 残留 | 复核未发现容器/卷/端口残留：84/84 stop clean、84 腿 preflight `port_listening_before=false`、端口 25000–25083 与 plan 一一对应 | `campaign-verify/compliance.out` + `invariants-summary.json` |
| pycache | `rev11/`、`rev11-run/` 下 **0** | `compliance.out` |

**已披露的 4 项协议偏离（全部如实登记，不影响判决）：**

1. **16 条 B1 VOID 未按 `immediate_rerun` 重跑。** 冻结生产者无 `r84-void:` / 同槽位重试实现，
   手工重跑会追加第二行同 `leg_id`（违反 G6.8）；B1 原因是确定性速率配额，不换条件重跑只会复现
   （`rev11-run/campaign/deviations.md` D-5、`rev11-run/campaign-verify/b1_stats.out`）。
2. **`--closing` 跳过 `aggregate_results()`，改走冻结生产者的 `evidence_paths()` /
   `stage_evidence()` / `commit_evidence()`。** 因为 D-F4 使聚合必然崩溃；**未伪造**
   `perf-results.json` / `retention.json` / `summary.md`（`deviations.md` D-2；
   `campaign-verify/d2.out`：561 == 561、RULE8 match）。
3. **D-1 把 13 个 rev9 `perf-*` run 目录改名为 `runs-prior-epoch-r84-rev9/`。** 纯 rename，
   逐文件 sha256 一致：**64,507 文件 / 1,515,111,874 B，0 差异**；副作用是 rev9 `leg.txt` 的
   `run_dir:` 旧路径悬空，`rev9/` 树零改动（`campaign-verify/verify_d1.out`）。
4. **16 个 `soak-driver.log` 以 `git add -f` 入库。** 这是冻结生产者 `stage_evidence()` 对
   `.gitignore:7`（`*.log`）的既定行为，已在 D-4 登记；执行者自己产生的日志一律以 `.txt` 入库。

（另有 D-3「H1 排除诊断运行」也已在 `deviations.md` 披露，但其证据口径缺陷见第 5 节第 9 条。）

## 7. 保留成果：rev11 的身份仪器修复成立

- `G6.13 PASS` 与 `G6.16 PASS` 在**第 1 腿**与**最终 84 腿**上均**独立复现**
  （`campaign-verify/identity.out`：`1-leg {'G6.13': 'PASS', 'G6.16': 'PASS'}`、
  `84-leg {'G6.13': 'PASS', 'G6.16': 'PASS'}`）。
- `freeze_tag_object` 为**裸 `absent`**；不再复现 rev10 的 `absent（rule_3c` 截断缺陷
  （`diag_gates.out` G6.13：`freeze_tag_object = 'absent' on every leg (rule_3c allows it;
  disclosed, not a failure)`）。
- 84 腿的五戳（`criteria_sha256` / `criteria_commit` / `freeze_tree` / `protocol_sha256` /
  `freeze_tag_object`）与冻结身份逐条相同（G6.16 PASS）。

**但身份修复不足以让本纪元产出判决**：它修的是「身份戳怎么读/怎么钉」，不修 D-F3 以后的
证据生产与求值链。

## 8. 纪元处置

- **rev11 终止、无判决、不复用、不就地修包。**
- `$D/rev11/` 与 `$D/rev11-run/`（除本次新增 `campaign-verify/`）**保持原样**：不修改、不删除、
  不回填、不重算。
- **不补跑任何腿**、**不洗判据**、**不事后改判据/阈值/样本量/统计口径**、**不重新采集 Gate 0 冻结件**。
- **V16 随纪元作废**：campaign 没有判决，V16 的「84 腿证据完整性 + GATES/VERDICT/MERGE_ALLOWED」
  验收对象不存在。独立复核已单独完成，证据归档在 `rev11-run/campaign-verify/`；
  它是**复核证据，不是判决**。
- 本裁定不产生新的可合入结论，也不改变候选 `e5607b14` 的任何字节或身份。

## 9. rev12 必须修复的最小集合（只列，不设计）

**阻断项：**

1. `D-F3` — H1 cursor `Measurement` 字段缺失（根因）。
2. `D-F4` — H1 零样本导致聚合与 `perf-results.json` 不可得。
3. `D-F5` — checker 未捕获 `ValueError`，判决不可得。
4. `D-F6.17` — LEDGER 历史重放的仓库根路径 + 前置纪元索引。
5. `D-F6.8` — 空 `raw_sha256` 判 FAIL（根因 `D-F3`）。
6. `D-F6.7` — `perf-results.json` 缺失 ⇒ missing gates / `applies_to`（根因 `D-F4`）。
7. `D-F5.3` — H1 `metrics.after` 空 ⇒ seats/permits absent。
8. `D-F5.7` — B1 掩码字节不一致与 span/accounting 缺失。
9. `D-F2.10` — H1 样本数 0 ≠ 20。
10. `D-B1-PACING` — `PACING` 元组键 vs 字符串查询，2.0 s 停顿从未生效。
11. `D-GATE0X1` — `_gate0-x1-run1|2` 不在冻结包内，`concurrency_x1` / `soak` 先天 NP-INSTRUMENT。
12. `D-RERUN-UNIMPL` — 无 `r84-void:` / 同槽位重试实现。
13. `D-H1-UNCLASSIFIED` — `harness_exception` 未分类（既非 FAIL 也非 void）。

**另加两项：**

14. **干跑代表性（`D-DRYRUN-NONREP`）** — 干跑必须在与真实 campaign 同形的路径与索引上执行
    （`legs/` 的相对位置、前置纪元提交、Gate 0-X1 的真实可得性），否则 G6.17 与 Gate 0-X1
    类缺陷不可见。
15. **LEDGER schema 对齐** — 实际行字段与 `criteria.performance.rerun_layout.ledger.fields`
    一致（补 `rerun_index` / `void_attempts` / `commit`，或修正判据文本，二者择一但要一致）。

## 10. 未测量项

本纪元**没有**以下任何结论，后续不得引用本裁定或本 campaign 推断它们：

- **H1 延迟**：8 条 H1 腿无计时样本（`0 timed`），H1 的 p50/p95/CI 全部不可得。
- **B1 有效延迟**：16 条 B1 腿全部 VOID（quota），60 个样本/腿都带 `quota_exceeded` 或
  `masked_bytes_mismatch`，不能作为有效测量。
- **任何容量 / SLA / 公平性结论**：本轮是功能与仪器验收，不是容量实验；即使 60 条 OK 腿
  也只覆盖单机、单窗口的受控对比，不构成容量或 SLA 证明。
- **候选性能评价**：本裁定是 scope-FAIL，不是候选 FAIL；不得据此宣称候选更快、更慢或不可合入。
