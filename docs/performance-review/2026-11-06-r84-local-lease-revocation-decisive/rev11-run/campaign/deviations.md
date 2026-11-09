# r84 rev11 campaign — 偏离项（D）

本文件只记录**执行者**在授权内做出的、与「照字面跑 protocol.md」不同的动作，以及理由、证据与影响。
冻结包 `rev11/` 的字节未被修改（`MANIFEST` 57 行不变、`selfcheck` 12/12 前后都 PASS）。

---

## D-1：把 13 个前置纪元（r84-rev9）run 目录改名让位

**必须做**：`legs/scripts/leglib.py:37` 把 `RUNS` 钉死为 `/private/tmp/r84-stageA-exec/runs`，
`legs/scripts/legrun.py:307-309` 在 `run_dir_exists` 时**中止**该腿 preflight。该目录里留着 rev9 的
13 个 `perf-*` 目录，它们的 slug 与 rev11 的 plan **完全重合**（F1 json A/C/F × r1/r2 + F1 protobuf A r1-1）：

```text
perf-f1-json-pipeline-{a,c,f}-r{1,2}-{1,2}   (12)
perf-f1-protobuf-pipeline-a-r1-1             (1)
```

**做了什么**：`mv` 到 `/private/tmp/r84-stageA-exec/runs-prior-epoch-r84-rev9/`（同一文件系统，
纯 rename，无复制、无删除、无改写）。写入 `README.txt` 说明原因与新路径。

**字节保全证明**：
- 移动前逐文件 sha256 清单：`stale-rundirs-before.json`（13 目录 / 64,507 文件 / 1,515,111,874 B
  的逐目录 tree sha256）。
- 移动后重新计算并逐行比对：`stale-rundirs-move.json`，`all_identical=true`、
  `per-dir identical=true`、`file-rows identical=true`。
- 全量逐文件清单（含 13×4972 行）留在 `/private/tmp/r84-rev11-campaign/stale-rundirs-before.json`
  （14 MB，未入库以免把证据目录撑大；摘要与结论已入库）。

**先例**：`/private/tmp/r84-stageA-exec/runs-prior-epoch-r84-rev8` 就是 rev9 操作者留下的同款处置。

**影响**：rev9 的 `legs/<leg>/leg.txt` 里 `run_dir:` 记录的旧路径现在指向不存在的目录；字节证据
（`rev9/` 全树）零改动，`git diff --quiet` 退出码 0。

---

## D-2：`r84-campaign:` 提交由冻结生产者的 stage/commit 函数完成，`aggregate_results()` 被跳过

**为什么**：`r84_campaign.py --closing` 的第一步 `aggregate_results()` 在 F3→F4 链条上崩溃
（`aggregate.NotComputable: no timed samples`），因此**冻结生产者写不出 `r84-campaign:` 提交**，
也写不出 `perf-results.json` / `retention.json` / `summary.md`。

**做了什么**：直接 `import r84_campaign`，用**它自己的**函数完成剩余两步：

```python
text = "r84-campaign: criteria_sha16=%s freeze=%s legs=%d" % (
        C.criteria_sha16(), C.freeze_commit(), len(C.read_plan()))   # C.RULE8_CAMPAIGN 断言通过
paths  = C.evidence_paths()          # 冻结生产者的证据清单（561 个文件）
staged = C.stage_evidence(paths)     # 冻结生产者的 `git add`（含 `-f` 语义）
result = C.commit_evidence(text, paths)  # 冻结生产者的「索引只含本次 stage 的路径」校验 + 提交
```

- 提交：`c2f0b5845fa53b52921707befca60f8eb5487ddf`，561 个文件、825,029 行插入。
- 消息与冻结 `RULE8_CAMPAIGN` 正则逐字匹配（断言通过），`legs=84` 与 plan 一致。
- **没有**伪造 `perf-results.json` / `retention.json` / `summary.md`；checker 的 `G3.7` 因此仍为
  `NOT_PROVEN`（这是诚实状态，不是被掩盖的失败）。

**影响**：G6.10（提交窗口右边界）与 G6.11（campaign 消息）因此可被求值；但 checker 仍因 F5 崩溃，
判决不受影响。若后续有人修好 F3/F4 后重跑 `--closing`，`aggregate_results()` 会新写三个聚合文件，
`commit_evidence` 仍有非空索引，会再产生一条 `r84-campaign:` 提交——不影响证据，只是多一条。

---

## D-3：H1 排除的**诊断**运行（明确不是判决）

**为什么**：冻结 checker 在完整证据上崩溃，`non_inferiority_latency / retention / soak /
write_w1 / concurrency_x1` 的门值完全不可见。为了让协调者知道「除 H1 之外其余门读什么」，
在 `/private/tmp/r84-rev11-diag/legs` 做了一份**副本**（43 MB `cp -R`），删掉 8 个 `h1-*` 目录，
再跑一次**未改动**的 checker。

**必须随这些数字一起读的限制**（否则会被误读成判决）：
1. 证据集合被改过（76 腿而非 84），**不能**当作 campaign 判决；
2. 证据在 `/private/tmp` 下、不在 git 仓库内 → G6.10/G6.11/G6.12/G6.13 退化为 NP-INSTRUMENT；
3. `perf-results.json` 缺失 → `G3.7 = NOT_PROVEN`；
4. `_gate0-x1-run1|2` 缺失 → `concurrency_x1`/`soak` 仪器不合格（F-GATE0X1）；
5. B1 腿仍带 quota 污染（F-B1-PACING）。

**结果**（`checker-diag-no-h1.txt` / `.json`）：
`GATES: concurrency_x1=NOT_PROVEN non_inferiority_h1=NOT_PROVEN non_inferiority_latency=FAIL
retention=FAIL soak=FAIL write_w1=PASS`、`VERDICT: FAIL`、`MERGE_ALLOWED: false`、`G5.7 FAIL`。
可解释的部分：`non_inferiority_latency` 的 FAIL 只来自 B1 的 p50 CI 上界（1.4157 / 1.1723 > 1.20），
`G5.7` 的 FAIL 只来自 B1 的掩码字节差异（254 个 `masked_bytes_mismatch`）——两者都是 quota 污染；
`retention` r1 = 0.8538 < 0.90（F1 亚毫秒量级，r2 为 0.9881）；`soak` r2 E2/E3 = 1.1098/1.1147 > 1.1
是唯一可能有候选含义的信号。

---

## D-4（记录，非偏离）：`soak-driver.log` 以 `git add -f` 入库

`LEG_EVIDENCE`（`r84_campaign.py:51-53`）包含 `soak-driver.log`；仓库 `.gitignore` 忽略 `*.log`，
冻结生产者的 `stage_evidence()` 对被忽略路径自动 `git add -f`。因此 16 个
`legs/x1s-*/soak-driver.log` 进入 `r84-campaign:` 提交。这是冻结驱动的既定行为，
与本任务书「证据原件 `.log` 不入库」的一般约定冲突；按「以 protocol 为准」处理，并在此登记。
本执行者自己产生的日志一律以 `.txt` 入库（`campaign-legs.txt`）。

---

## D-5（记录）：未执行任何重跑

16 条 B1 VOID 与 8 条 H1 FAIL 都保留原样。理由：
- `rerun_layout.scope` 只允许 `void_conditions` 命中的条件重跑，**fail_conditions 不得重跑**
  （H1 是 `harness_exception` → FAIL，按规矩本就不能重跑）；
- `immediate_rerun` 在冻结生产者里没有实现（无 `r84-void:` 提交路径、无同槽位重试），
  `plan.txt` 的 84 行 `rerun_index` 全是 0；手工 `legrun.py --rerun-index 1` 会让
  `append_ledger` 追加**第二行同 `leg_id`**（违反 G6.8「每槽位恰好一行」）。
- B1 的原因是确定性的速率配额（同一批 20 次 execute、同一 500 rps 桶），不换条件重跑只会复现。

---

## 与本任务书的其它冲突（按 protocol 为准）

| 任务书 | protocol / 冻结包 | 处置 |
|---|---|---|
| 端口 25000–25083（Q10）| 一致（`plan.txt`） | 照 protocol |
| 「证据提交只 stage `rev11-run/campaign/` + LEDGER」 | protocol §6.3 要求 `--closing` 提交 leg 证据与 `r84-campaign:` | 先做 `r84-campaign:`（D-2），再做本任务书要求的 `rev11-run/campaign/` 独立提交 |
| 「`.log` 不入库」 | `LEG_EVIDENCE` 含 `soak-driver.log` | 见 D-4 |
| 「Gate 0 = G6.13 + G6.16 + NP-INSTRUMENT=0」 | 一致；但 `G6.17` 也在同一次运行里 FAIL | 已报告（F-G6.17），Gate 0 三项本身 PASS |
