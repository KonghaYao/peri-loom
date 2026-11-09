# r84 rev11 — campaign 期发现的冻结仪器缺陷（6 条）

全部为**只读发现**：冻结包 `rev11/` 的字节一个都没有改（`MANIFEST` 57 行、G1.9 37 个钉子、
`selfcheck` 12/12 在 campaign 前后都 PASS）。每条给出「观测 → 代码位置 → 为什么是仪器而非候选」。

---

## F3（阻断判决，最高优先级）：`Measurement` 没有 `response_cursor_rows` 字段

**观测**：8 条 H1 cursor 腿全部 `status=FAIL`、`fail_reasons=['harness_exception']`、
`samples_timed=null`、没有 `raw.jsonl` / `summary.json`：

```text
TypeError: Measurement.__init__() got an unexpected keyword argument 'response_cursor_rows'
```

**代码**：
- `legs/scripts/harness/issue28/runner.py:740`：`cextra["response_cursor_rows"] = frames["rows"]`
- `runner.py:34-73`：`@dataclass Measurement` 的字段表里只有 `response_step_count`、`request_steps`，
  **没有** `response_cursor_rows`
- `runner.py:750-755`：`return Measurement(..., **cextra)` → 任何 cursor 样本必然 TypeError

**为什么是仪器**：异常发生在**构造测量记录**这一步，HTTP 请求与响应本身已经拿到
（同腿 `audit_chain.records=494`、`launcher_stop=clean`）。与候选代码、与臂都无关：
C 与 F 两种臂的 8 条腿报同一个错。该 `runner.py` 与源仓库
`scripts/perf-reliability/issue28/runner.py` **逐字节相同**（`cmp` 无输出），即缺陷在共享 harness 里，
不是冻结包复制时引入。

**后果**：H1 场景零样本 → F4、F5。

---

## F4：`--closing` 的聚合器在零样本场景上崩溃（F3 的下游）

**观测**（`python3 -B legs/scripts/r84_campaign.py --closing`）：

```text
File "legs/scripts/aggregate.py", line 1495, in build_document
    blocks[key] = latency_block(key, grouped[key], thr, boot, notes)
File "legs/scripts/aggregate.py", line 622, in latency_block
    stats_c = arm_latency_stats(clusters_c, thr)
File "legs/scripts/aggregate.py", line 555, in arm_latency_stats
    raise NotComputable("no timed samples")
aggregate.NotComputable: no timed samples
```

**后果**：`legs/perf-results.json`、`legs/retention.json`、`legs/summary.md` 都写不出来，
`r84_campaign.closing()` 在 `aggregate_results()` 处终止，**冻结生产者无法生成 `r84-campaign:` 提交**。
checker 侧对应 `G3.7 = NOT_PROVEN`（`perf-results.json absent`）。

---

## F5（阻断判决）：冻结 checker 在零样本场景上崩溃，不给判决

**观测**（`checks/check.py --legs legs --criteria criteria.json --r83-root …`，exit=1）：

```text
File "checks/check.py", line 6716, in main
    static, data, report, perf_label, gate_results = run_r84(src, args.legs, args.r83_root)
File "checks/check.py", line 4745, in run_r84
    gate_results, perf_label, lines = evaluate_campaign(src, legs)
File "checks/check.py", line 4616, in evaluate_campaign
    mc = arm_latency_metrics(arms["C"], src.thr)
File "checks/check.py", line 1423, in arm_latency_metrics
    raise ValueError("no timed samples")
```

**代码**：`arm_latency_metrics`（`check.py:1418-1423`）对空样本抛 `ValueError`；模块级
（`check.py:6758-6762`）只捕获 `CheckerError`，`ValueError` 直接逃逸。`evaluate_campaign` 的
H1 分支（`4613-4633`）只判 `if "C" in arms and "F" in arms`，没有「臂存在但零样本」的降级路径。

**为什么是仪器**：判据本身有 `NP-INSTRUMENT` 词汇与 `not_proven_reasons`，零样本本应映射到
`NOT_PROVEN(NP-INSTRUMENT)`；实现却抛异常。**本执行者没有手写判决**——判决必须由未改动 checker
现算，而它现算不出来。

---

## F-G6.17：LEDGER 历史重放用的是仓库根相对路径，且把前置纪元提交计入索引

**观测**（Gate 0 的 1 腿运行，`gate0-real-leg1/checker.json`）：

```text
G6.17 FAIL — LEDGER history is not append-only:
['8ea57180 (f1-json-pipeline-a-r1-1): LEDGER absent at that commit',
 '52f4da3b (f1-json-pipeline-c-r1-1): LEDGER absent at that commit',
 '2072e194 (f1-json-pipeline-f-r1-1): LEDGER absent at that commit']
```

`8ea57180` / `52f4da3b` / `2072e194` 是 **rev9 纪元**的 `r84-leg:` 提交（2026-11-09T13:14–13:15），
不是本次 campaign 的提交。

**代码与静态事实**：
- `check.py:3641`：`git show <sha>:legs/LEDGER.jsonl`（**仓库根**相对路径），而真实 LEDGER 在
  `docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev11/legs/LEDGER.jsonl`；
  `git log --all -- legs/LEDGER.jsonl` = **0 个提交**（任何提交都没有这个路径的文件）。
- `check.py:3619-3636`：`git log --first-parent --reverse` 后匹配 `^r84-leg:`，把 first-parent 上
  **全部 47 条前置纪元 `r84-leg:` 提交**（rev8 35 + rev9 12）按 1..47 编号；第 48 条才是本纪元第 1 腿。
- `check.py:3670-3672`：`len(lines) != len(leg_commits)` 再罚一次（最终 84 行 vs 131 条提交）。

**后果**：即使 F3/F4/F5 全部修好，G6.17 仍必然 FAIL → G6 组 FAIL → `NOT_PROVEN(NP-VOID)`、
`MERGE_ALLOWED: false`。这是 rev10 引入的 G6.17 首次在**真实 campaign 布局**上被求值
（干跑布局里仓库根就是 dryrun 目录、`legs/` 直接在根下，所以干跑永远看不到这个问题）。

---

## F-B1-PACING：冻结判据要求的 B1 停顿从未生效，16 条 B1 腿全部因配额作废

**观测**：16/16 B1 腿 `status=VOID`、`void_reasons` 含 `quota_rejection`（6 条还含 `http_429`）；
300 个 `error` 样本 + 8 个 `http_error` 样本全部是 `quota_exceeded`；`timed_seconds`
**1.42–1.54 s（中位 1.505 s）**。

**代码**：
- `legs/scripts/legrun.py:64-66`：`PACING = {("B1.batch-20", "json-pipeline"): (20, 2.0)}`（**元组键**）
- `legs/scripts/legrun.py:507`：`pause_every, pause_seconds = PACING.get(scenario, (0, 0.0))`
  ——用**字符串** `scenario` 查元组键，永远落到默认 `(0, 0.0)`
- 运行期实测：`PACING.get("B1.batch-20", (0,0.0)) == (0, 0.0)`，而
  `PACING.get(("B1.batch-20","json-pipeline")) == (20, 2.0)`
- 停顿机制本身是好的：`Runner._pause_between_blocks("timed", 21)` 实测 2.01 s
  （`sample_pause_every=20` 时），所以缺的是**传参**，不是实现。

**判据侧的前提**：`criteria.json.performance.b1_pacing.bucket_math` 写着
`admissions_per_block=441 < 500`、`"2.0 s 停顿补满 500 令牌"`；`requests_per_second=500`、
桶容量 500、按请求计费（`admission.go:171-241`，control/close 不计费）。

**机制**：没有停顿 → 60 个样本 × 20 次 execute 连续打满 500 令牌/秒的桶（每样本 ~20 令牌），
第 ~25 个样本起开始 `quota_exceeded`，此后时快时慢（quota 样本 `duration_ms` 22–363 ms），
`masked_bytes_mismatch` 254 个（错误回复改变了掩码字节），`G5.7` 因此翻红。
**同一签名在 rev8 纪元已经出现**（`legs/b1-json-pipeline-c-r1-1` 为 VOID、`timed_seconds=1.47`），
但当时 2/3 腿侥幸 OK，所以没有暴露。

**为什么是仪器**：B1 的 C 臂与 F 臂同样作废（`c-r1-1`…`f-r2-4` 16/16），且失败点是项目的
速率配额，不是被测延迟差异。**本执行者没有为拿到数据而改配额、改样本量或重跑**：`rerun_layout`
要求的 `immediate_rerun` 在冻结生产者里没有实现（`r84_campaign.py` 只有 `append_ledger`，
没有 `r84-void:` 提交路径与同槽位重试），强行重跑会产生第二条同 `leg_id` 的 LEDGER 行（违反 G6.8）。

---

## F-GATE0X1：`_gate0-x1-run1|2` 不在 rev11 冻结包里

**观测**（H1-排除诊断运行）：`Gate 0-X1: Gate 0-X1 runs missing (_gate0-x1-run1, _gate0-x1-run2)
=> NP-INSTRUMENT` → `concurrency_x1` 与 `soak` 同时被判仪器不合格。

**代码/事实**：`check.py:4412` 读取 `<legs>/_gate0-x1-run1|2`；rev11 的 `legs/` 只有
`plan.txt`、`drivers.sha256`、`scripts/`、`LEDGER.jsonl` 与两个 `_prior-epoch-*` 目录；
这两个 Gate 0-X1 目录实际存在于 `../legs/`（rev8 纪元）。`MANIFEST` 的覆盖规则
（`selfcheck.manifest_expected`）本来就把 `legs/` 下非 `plan.txt`/`drivers.sha256`/`scripts/**`/
`_prior-epoch-*` 的路径排除，所以即使补进来也不会破坏 MANIFEST——但补文件属于改冻结包，本执行者不做。

**后果**：任何真实 campaign 的 `concurrency_x1` 与 `soak` 都先天 NP-INSTRUMENT（soak 在
r2 之所以能判 FAIL，是因为该门对 FAIL 有更强的优先权，见诊断输出）。

---

## F6：`raw_sha256` 为 null 的腿让 G6.8 必然 FAIL（F3 的第三个下游）

**观测/代码**：
- 冻结生产者 `r84_campaign.append_ledger()` 对没有 `raw.jsonl` 的腿写 `raw_sha256: null`
  （本次 8 条 H1 腿，见 `commit-info.txt` 的 `ledger_raw_sha_null_rows`）。
- 冻结 checker `check.py:3241-3245`：`want = row.get("raw_sha256"); if not want:
  anchor_bad.append("%s: raw_sha256 missing")` → G6.8 判 FAIL。

**后果**：G6 组再 FAIL 一次（与 F-G6.17 并列）→ `NOT_PROVEN(NP-VOID)`。生产者与 checker 对
「FAIL 腿没有 raw」这一情形的契约不一致；与候选无关。

## 补充（非阻断）：`rerun_layout.ledger.fields` 与生产者的行结构不一致

`criteria.json.performance.rerun_layout.ledger.fields` 要求 LEDGER 行含
`rerun_index` / `void_attempts[]` / `commit`，而冻结生产者 `append_ledger()` 只写
`leg_id / scenario / arm / round / index / start_utc / end_utc / raw_sha256 / soak_raw_sha256 /
raw_equals_soak`。checker 对缺失的 `rerun_index` 宽容（`check.py:3322-3325` 只在**存在**时比较），
本次 84 行的 `rerun_index` 全为缺失、`meta.json` 全为 0，G6.15 不受影响——记录以备后续纪元对齐。
