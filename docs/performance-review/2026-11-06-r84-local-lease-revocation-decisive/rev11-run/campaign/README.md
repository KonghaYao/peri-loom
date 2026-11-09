# r84 rev11 — 84 腿 campaign 执行记录（执行者：campaign executor）

**结论先说**：84 条扫描腿全部跑完、LEDGER 84 行、84 条 `r84-leg:` 提交 + 1 条 `r84-campaign:` 提交
都已落盘；但**冻结 checker 无法给出判决**——它在性能决策阶段抛 `ValueError: no timed samples`
（`checks/check.py:1423`，调用点 `4616`），进程退出码 1，没有 `GATES:` / `VERDICT:` 行，也没有
`--json-out`。因此本纪元**没有 CHECKER_VERDICT**（不是 PASS，也不是可引用的 FAIL/NOT_PROVEN）。

根因链（全部是**冻结仪器缺陷**，与候选 `e5607b14` 无关，逐条见 `instrument-findings.md`）：

1. **F3**：`legs/scripts/harness/issue28/runner.py:740` 往 `Measurement` 传
   `response_cursor_rows`，而 `Measurement`（`runner.py:34-73`）没有这个字段 →
   8 条 H1 cursor 腿全部 `TypeError: Measurement.__init__() got an unexpected keyword argument
   'response_cursor_rows'`，状态 FAIL，没有 `raw.jsonl`、没有 `samples_timed`。
2. **F4**：H1 因此零计时样本 → `--closing` 的 `aggregate.py:622` 抛
   `NotComputable: no timed samples`，冻结生产者**写不出** `perf-results.json`/`retention.json`/
   `summary.md`，也走不到 `r84-campaign:` 提交。
3. **F5**：同一条件让冻结 checker 在 `arm_latency_metrics` 抛 `ValueError("no timed samples")`，
   且模块级只捕获 `CheckerError`（`check.py:6760`）→ 判决不可得。
4. **F-G6.17**：`check.py:3641` 用仓库根相对路径 `git show <sha>:legs/LEDGER.jsonl` 重放历史，
   而真实 LEDGER 在 `docs/performance-review/.../rev11/legs/LEDGER.jsonl`；且 `3619-3636`
   把 first-parent 上 **47 条前置纪元 `r84-leg:` 提交**一起计入索引。即使 H1 修好，G6.17 也
   必然 FAIL → `NOT_PROVEN(NP-VOID)`。
5. **F-B1-PACING**：`legs/scripts/legrun.py:507` 用字符串 `PACING.get(scenario, …)` 查一个按
   **元组** `("B1.batch-20","json-pipeline")` 建的字典（`legrun.py:64-66`）→ 永远取到 `(0, 0.0)`，
   冻结判据 `performance.b1_pacing` 要求的「3 块 × 20 样本 + 2.0 s 停顿」从未生效。
   实测 `timed_seconds` 1.46–1.52 s（有停顿应 ≥5.4 s）。60 个样本 × 20 次 execute 连续打满
   500 令牌/秒的项目桶 → 16 条 B1 腿全部 `quota_exceeded`（308 个样本）→ VOID。
6. **F-GATE0X1**：`check.py:4412` 要求 `<legs>/_gate0-x1-run1|2`，这两个目录只存在于
   `rev11/legs` 之前的 `legs/`（rev8 纪元），rev11 冻结包里没有 → `concurrency_x1` 与 `soak`
   在任何真实 campaign 上都先判 NP-INSTRUMENT。
7. **F6**：冻结生产者给没有 `raw.jsonl` 的腿写 `raw_sha256: null`（本次 8 条 H1），而
   `check.py:3241-3245` 把空锚点直接判 `G6.8 FAIL` → G6 组再 FAIL 一次（与 F-G6.17 并列）。

即：**即使修好 F3/F4/F5，G6.8 + G6.17 两项也足以让本纪元的判决停在 `NOT_PROVEN(NP-VOID)`**。

## 1. 跑了什么

| 项 | 值 |
|---|---|
| 入口 | `python3 -B legs/scripts/r84_campaign.py`（leg 1 单独跑 → 停下做 Gate 0 → `--first 2 --last 84`） |
| 腿数 | 84（`legs/plan.txt` 逐字节冻结，端口 25000–25083 一一对应，实测 unique=84 且与 plan 完全一致） |
| 顺序 | plan.txt 顺序，未换序、未换端口、未重跑任何已判定腿 |
| 状态 | **OK 60**、**VOID 16**（B1 全部，quota）、**FAIL 8**（H1 全部，仪器 TypeError） |
| LEDGER | 84 行 / 26,320 B，`git add` 由冻结生产者逐腿执行 |
| 提交 | 84 × `r84-leg:` + 1 × `r84-campaign:`（见 §5，提交方式有一处偏离 D-2） |
| 观测器 | 全程关闭（84/84 `observer_check.clean=true`） |
| 资源 | 起栈前 `reclaimable_gib_with_inactive=9.27–9.34 GiB` ≥ 3.0、`disk_free_gb=143.11–143.12` ≥ 8.0 |

## 2. 每场景腿数与状态

| 场景 | 协议 | 腿 | 状态 | 计时样本/腿 |
|---|---|---|---|---|
| F1.select-1 | json-pipeline | 12 | OK 12 | 125 |
| F1.select-1 | protobuf-pipeline | 12 | OK 12 | 125 |
| L1.list-20 | json-pipeline | 8 | OK 8 | 125 |
| B1.batch-20 | json-pipeline | 16 | **VOID 16**（`quota_rejection`/`http_429`） | 60 |
| H1.content-20mb | json-cursor | 8 | **FAIL 8**（`harness_exception`） | 无 |
| X1L.ladder | json-pipeline | 4 | OK 4 | 200 |
| W1.insert | json-pipeline | 8 | OK 8 | 20 |
| X1S.c8-sustained | json-pipeline | 16 | OK 16 | 3,200 |

逐腿明细：`legs.tsv`（机读）/ `legs-table.md`（人读）。

## 3. 不变量（84 腿合计，`invariants-summary.json`）

| 项 | 结果 |
|---|---|
| 审计链连续 | **84/84** `head==tail`，0 sequence gap，0 previous-mismatch，合计 **270,754** 条记录 |
| `audit fsync / 请求`（Δfsync/Δadmitted） | 全部 76 条有快照的腿：min 0.0130 / median 0.0340 / max 0.9952；按场景中位 F1 json 0.0182、F1 pb 0.0156、L1 0.0313、B1 0.0903、X1L 0.0483、X1S 0.0342、W1 0.9952（写语句同步 intent/terminal） |
| `durability_source` | `audit_file_v1` 76/76（8 条 H1 因仪器异常没有 after 快照 → null） |
| seats / permits / unknown permits | 每腿结束后全为 0（0 个例外，84/84） |
| `outcome_unknown` | **0** |
| HTTP 5xx | **0** |
| HTTP 503 | **0** |
| `audit_unavailable` | **0** |
| HTTP 429 | **8**（全部来自 B1，与 quota 缺陷同源） |
| `quota_exceeded` 样本 | **308**（全部 B1） |
| `masked_bytes_mismatch` 样本 | **254**（全部 B1，quota 错误回复改变了掩码字节） |
| harness `warnings` / `fatal` | **0 / 0**（84/84） |
| `stop_clean` / `hmac_verified` | 84/84 clean（`reason=terminal_proof_written`、`unresolved_operations=false`） |
| fixture 完整 | 84/84 `complete=true`（threads 201 / messages 8,625 / chars 20,177,069 / list_threads 40） |

**wire 字节**（每场景首样本：`response_bytes`，probe 为窗口外 3 次抓取）：

| 场景 | 协议 | 响应字节 | 行数 |
|---|---|---|---|
| F1.select-1 | json-pipeline | 312 | 1 |
| F1.select-1 | protobuf-pipeline | 40 | 1 |
| L1.list-20 | json-pipeline | 15,627 | 40 |
| B1.batch-20 | json-pipeline | 4,948–4,977（quota 样本 4,603–4,871，entry 18/19） | 20 |
| W1.insert | json-pipeline | 252 | 1 |
| X1S.c8-sustained | json-pipeline | 308–312（probe 309–324） | 1 |
| H1.content-20mb | json-cursor | **不可得**（F3） | — |

## 4. Gate 0（第 1 条腿之后，真实腿证据，冻结 checker）

- `G6.13 = PASS`（`freeze_tag_object = 'absent'` on every leg）
- `G6.16 = PASS`（五戳与冻结身份逐条相同）
- `NP-INSTRUMENT` 计数 = **0**（97 个 gate item：PASS 87 / FAIL 7 / NOT_PROVEN 3，其余因 83 腿缺失）
- 证据：`gate0-real-leg1/gate0.json`、`checker.json`、`checker-stdout.txt`
- 同一次运行里 `G6.17 = FAIL`（前置纪元提交 + 仓库根相对路径，见 F-G6.17）。

## 5. 判决

**没有判决。** 冻结 checker 在 84 腿证据上崩溃：

```text
File "checks/check.py", line 4616, in evaluate_campaign
    mc = arm_latency_metrics(arms["C"], src.thr)
File "checks/check.py", line 1423, in arm_latency_metrics
    raise ValueError("no timed samples")
ValueError: no timed samples
```

exit=1，无 `GATES:`、无 `VERDICT:`、无 `MERGE_ALLOWED:`、无 JSON（`checker-verdict-attempt.txt`）。
**本执行者没有手写判决，也没有改写判据、样本量、统计口径或腿序。**

诊断运行（**不是判决**，见 §6 / D-3）：把 8 条 H1 腿从**副本**里移走后，冻结 checker 能跑完，
输出 `non_inferiority_latency=FAIL retention=FAIL soak=FAIL write_w1=PASS concurrency_x1=NOT_PROVEN
non_inferiority_h1=NOT_PROVEN`、`VERDICT: FAIL`、`MERGE_ALLOWED: false`、`G5.7 FAIL`。该结果**不可**
当作本纪元判决：legs 集合被改过、`perf-results.json` 缺失（G3.7 NP）、身份门因证据不在 git 仓库内
全部退化为 NP-INSTRUMENT。

其中唯一有候选含义的信号是 **soak r2 FAIL**（F 臂持续吞吐衰减 E2=1.1098、E3=1.1147 > 1.1，r1 为
1.0381/1.0323 属 NP）；`non_inferiority_latency FAIL` 完全由 B1 的 `p50 CI 上界 1.4157/1.1723 >
1.20` 驱动，而 B1 被 quota 缺陷污染，不能读成候选回归。

## 6. 偏离与未测量

见 `deviations.md`（D-1 移动前置纪元 run 目录；D-2 campaign 提交用了冻结生产者的
`stage_evidence`/`commit_evidence` 但跳过崩溃的 `aggregate_results()`；D-3 诊断运行）。

未测量：H1（8 条腿的 cursor 数据完全缺失）、B1 的有效延迟（16 条腿作废）、任何健康检查点/
容量结论。剩余风险：H1/B1 的缺陷都属于冻结仪器，修复必须由协调者改冻结包并重开纪元
（``legs`` 已消耗 84/84，不能在本纪元内替换）。

## 7. 复现

```bash
cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev11
PYTHONDONTWRITEBYTECODE=1 python3 -B legs/scripts/r84_campaign.py --dry-run   # 84 腿 + rule_8 文案
PYTHONDONTWRITEBYTECODE=1 python3 -B legs/scripts/resource_check.py           # 资源门
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --legs legs --criteria criteria.json \
        --r83-root /private/tmp/r83-construction/wt                          # 复现 F5 崩溃
PYTHONDONTWRITEBYTECODE=1 python3 -B legs/scripts/check_invariants.py         # §3 数字
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/selfcheck.py                     # 12/12 PASS
```

## 8. 崩溃前四阶段的 gate 提取（`gates-precrash.*`，**不是判决**）

冻结 `run_r84()` 的语句顺序是：`g1_frozen_pins + g2_static + g3_static + g4_static + g6_static +
evaluate_assertions` → `g2_data + g3_data + g5_safety + g6_data` → `evaluate_campaign`（崩溃点）。
为了拿到崩溃前两段的真实结果，用**未改动的冻结函数**按同样顺序调用一次（只读、不写判据、不改任何代码）：

```text
histogram: {"FAIL": 6, "NOT_PROVEN": 1, "PASS": 90}   legs_discovered: 84
PASS  G1.9 / G1.11 / G1.12 / G5.1 / G5.2 / G5.4 / G5.5 / G5.6 / G5.8 / G5.9
PASS  G6.9 / G6.10 / G6.11 / G6.13 / G6.15 / G6.16 / A01–A28
FAIL  G2.10 8 腿样本数 0 != 20（H1，F3）
FAIL  G5.3  H1 腿 metrics.after 缺失（F3）
FAIL  G5.7  B1 掩码字节差异 56 + 8 条 response_masked_sha256 absent（F-B1-PACING）
FAIL  G6.8  8 条 H1 腿 raw_sha256 missing（F6）
FAIL  G6.17 前置纪元提交 + 仓库根相对路径（F-G6.17）
FAIL  G6.7  「missing gates」——**本提取只跑了崩溃前两段**，campaign 门未计算，故是本提取的伪影，
            不是独立缺陷；真实运行在跑到 G6.7 之前就已崩溃
N-P   G3.7   perf-results.json 缺失（F4）
```

**最终身份门（84 腿真实证据）**：`G6.13 = PASS`、`G6.16 = PASS`、`G6.15 = PASS`、`G6.10 = PASS`、
`G6.11 = PASS`（含 `r84-campaign:` 提交）；`NP-INSTRUMENT` 计数 = **1**（只有 G3.7，来自 F4），
其余 NP 均为 0。`G6.8`/`G6.17` 是两条与身份无关、但会各自把判决压到 `NOT_PROVEN(NP-VOID)` 的
确定性 FAIL。
