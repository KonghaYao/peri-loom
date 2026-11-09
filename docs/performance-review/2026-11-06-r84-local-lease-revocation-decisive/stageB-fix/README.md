# 阶段 B 生产端修复（BLK-1 / BLK-2 / BLK-3 / BLK-8）

- 角色：**执行者（execution）**。本文件只交执行结果，**不宣布 PASS、不做独立验证、不合入 `main`、不 push、不打 tag**。
- 时间：2026-11-09（UTC）。现场：worktree `/private/tmp/r84-construction/wt`，分支 `round/r84-construction`，
  起始 HEAD `fd2eb0131b58445c23f5eab79269925454acae94`。
- 输入：阶段 B 就绪侦察 `/private/tmp/r84-stageB-recon/readiness.md`（416 行）、
  `r84-criteria-delta.md` §1.2/§4.0.5/§4.1/§4.2/§4.3/§10.1、`checks/check.py`（**只读规格**）。
- 阶段 A（Gate 0 / Gate 0-X1 / verify3）证据**只读未改**；`$D/legs/` 中**没有**产生任何性能腿，
  `legs/LEDGER.jsonl` 仍为 0 字节（A8/A9）。

---

## 1. 改了哪些文件（sha256 前后对照）

所有改动都在 `$D/legs/scripts/` 与 `$D/legs/drivers.sha256`、`$D/deviations.md`（仅追加）。
产品代码（`prototypes/**`）、二进制、镜像、配额、阈值、判据、checker：**零改动**。

| 文件 | 修改前（HEAD `fd2eb013` 的 blob） | 修改后（工作区实测） | 行/字节 |
|---|---|---|---|
| `legs/scripts/legrun.py` | `2f1ee0c2ad1722af48272aae43838ba306dc73d0ec4265d6371517a6d85c4b1a` 611/30594 | `446ceb7a3cc77a38ce777b82434fa8e24dfb347055d5dcd09ac36459b3fe8cf7` 690/35205 | +79 / +4611 |
| `legs/scripts/r84_campaign.py` | `6260d5a2ab768d89b4b0c8722f25bd21ed095c3cb97b1ae372b05134f358c34c` 207/9690 | `6f3c386bb2ef6e08d510ddf28516b756267c50887a7b3ae641ba454b6e8e734c` 327/16778 | +120 / +7088 |
| `legs/scripts/aggregate.py` | `040e4223ae3d302ad8c5b78a61d0dc80c554677caf0005c4b07941556c617dea` 740/35564 | `f4ff2195c483fa33f23a8b0db146d44d37cc88aae9e72e85e1a0182363e907a1` 1695/81715 | +955 / +46151 |
| `legs/scripts/check_invariants.py` | `7128a5b6c19c5230c11feb18fa6fc9855eacb240ee3b6dd0fb9ae37cdec545f7` 98/4665 | `c5e9a4bba3c7aa2d1051286838fd0d13d9d8e043bae0794b33bec8bc53566036` 106/5450 | +8 / +785 |
| `legs/scripts/run_campaign.sh` | `f308bf6682222098b72837cbfc5ec5a44da9110bd8d39af398a4f1db661b63c1` 50/1921 | `e7bfd2911590083a864c5d28ba58fd6a9fa45984014b74af4e215b4b7ec5aa6f` 56/2339 | +6 / +418 |
| `legs/drivers.sha256` | `9bf70f8bb4a7ba95a3f7401f12d7df61bfac0b751a8ef419439583bd655ac8d5` 33/2864 | `c1859e99e89c565c…` 45/4898 | +12 / +2034 |
| `deviations.md` | `75f123080eca7ac0dbc03a62106fd6bf470b78883cd5895bd7832a16a0731218` 397/31130 | `5413144338dabe4a…` 475/38690 | **+78 / 0（纯追加）** |

`drivers.sha256` 的修订方式（与既有条目同构，A6 已逐行复核）：

- 「当前值」段更新 4 行（`legrun.py`、`r84_campaign.py`、`aggregate.py`、`check_invariants.py`），
  新增 1 行（`run_campaign.sh`，此前**未登记**），其余行（`plan.py`、`leglib.py`、`arm_selfcheck.py`、
  `resource_check.py`、`plan.txt`、`gate0/scripts/run-rerun2.sh`）一字未改；
- 新增 `# ---- 阶段 B 生产端修复轮（2026-11-09；BLK-1/2/3/8）修订历史 ----` 段，逐文件给出
  **修改前 sha256 / lines / bytes / `at=fd2eb013` / `date=2026-11-09` / `reason`**。

---

## 2. BLK-1：`perf-results.json` 的 r84 生产者

### 2.1 checker 对「生产者身份」的精确要求（先确认，再实现）

`checks/check.py` **从不读取 `declared_by`**（`grep -rn "declared_by" checks/` 零命中）。对生产者的机器要求只有三条：

1. 文件必须存在：`os.path.join(os.path.dirname(legs[0].path), "perf-results.json")`（`:1487`），
   缺失即 `G3.7 = NOT_PROVEN(NP-INSTRUMENT)`（`:1490`）；
2. 每个被重算的数字必须能在里面按固定路径找到并 **在 1e-9 内相等**（`_declared` `:1387-1406`；
   `g3_data` `:1480-1631`）；
3. `gates` 必须含 6 个硬门且**没有** `status` 以 `REPORT` 开头的门（`G6.7` `:2062-2076`），
   `scenarios` 的每个块必须带 `gate_sample_set`（`G3.9` `:1614-1631`）；`byte_identity` 里任何
   `consistent: false` 直接判 `G5.7` 失败（`:1940-1962`）。

**因此实现选择**：`declared_by = "r84_campaign.py"`（照 §10.1 的文字），并让 `r84_campaign.py`
**真的**成为入口（完整跑完与 `--closing` 都调用聚合、写出该文件）；统计实现放在
`legs/scripts/aggregate.py` 并被它 `import`。统计模块**不 import `checks/**`**（`rule_6` 的独立性；
`grep` 证据：`legs/scripts/` 中对 `check`/`second_impl` 的引用只出现在两处说明性文本里）。

### 2.2 实现的 r84 口径（缺一不可，逐条对到冻结文本）

| 口径 | 实现 | 冻结依据 |
|---|---|---|
| 分位 | 线性插值 `pos=(n-1)q`（**不是** nearest-rank；`nearest-rank` 在 `legs/scripts/` 中零出现） | delta §4.0.5 / `check.py:370-385` |
| 主统计量 | 10% trimmed mean，两端各去 `floor(0.10n)` | `check.py:398-406`；`thresholds.json → derived_limits.tm10` |
| 比值方向 | 一律 **F/C**（候选/对照） | delta §4.1/§4.3 |
| CI | cluster bootstrap **2,000 次、95% 百分位（2.5/97.5）、纯 Python、seed 20261108**，重采样单位 = 腿 | `thresholds.json → derived_limits.bootstrap`（代码里不写死数字） |
| Fisher | 单侧精确检验（`[[慢F, 不慢F], [慢C, 不慢C]]`，a/row-1 方向） | `check.py:472-490` |
| slow_rate 带 | `slow_rate(F)/slow_rate(C)`；`0/0 → 1.0`、`C=0<F → +inf` | `check.py:414-431` |
| E1/E2/E3 | E1 = 全腿全客户端 first80/last80 时长比；E2 = 逐腿比值均值；E3 = 逐腿前 3/后 3 计时块 `throughput_qps` 的块等权比 | delta §4.2 / `check.py:1187-1223` |
| `R_round` | `tp(F)/tp(C)`，`tp = Σrequests / Σ(timed block wall_ms/1000)` | `check.py:1158-1170` |

### 2.3 产出的字段（对齐侦察 §1.3 的缺失清单与 delta §10.1）

顶层：`round`、`kind`、`schema`、`generated_utc`、`declared_by`、`producer`（含统计模块 sha256）、
`sources`（thresholds/criteria sha256 + `checks/thresholds.json` 逐字节一致断言）、`bootstrap`、
`percentile`、`tm10`、`legs[]`（`leg_id/scenario/protocol/arm/round/index/rerun_index/valid/status/
void_reasons/fail_reasons/raw_sha256/soak_raw_sha256/raw_sources_identical/records`）、`leg_count`、
`scenarios{}`、`gates{}`、`retention`、`byte_identity{}`、`instrument`（Gate 0-X1 复算 + 观测器开关）、
`warnings[]`。

每个 latency 场景块（`F1.select-1|json-pipeline`、`F1.select-1|protobuf-pipeline`、
`L1.list-20|json-pipeline`、`B1.batch-20|json-pipeline`、`H1.content-20mb|json-cursor`、`W1.insert|json-pipeline`）：
`gate_sample_set` / `ci_sample_set`（同一字符串）/ `gate_sample_size(_detail)` /
`rounds[r].{C,F}`（各含 `tm10`、`trimmed_mean`、`p50`、`p75`、`p95`、`p99`、`mean`、`tail_rate`）/
`rounds[r].F_over_C_{tm10,p50,p75,p95,p99}` / `ratios` / `per_leg` / `tail`（`tail_delta_pp` + Fisher）/
`ci.{tm10,p50}` / `estimators`（两轮池化的描述值 + `not_applicable` 标注）。

`X1S.c8-sustained|json-pipeline` 块：`rounds[r].{R_round, F_over_C_p50, F_over_C_p95, E1, E2, E3,
slow_rate_ratio, slow_counts, fisher_p_F_slower, C{}, F{}, ci.{R_round,p50,p95}, gate_defects,
response_bytes_seen, arm_legs}`、`partial_arms`（只跑了一臂的轮次）、`estimators`（两轮池化 + 8 腿
`R_round`）。`X1L.ladder|json-pipeline` 块：`role=report_only` + 四级 `levels`。

`gates{}`：`non_inferiority_latency`、`non_inferiority_h1`、`concurrency_x1`、`soak`、`write_w1`、
`retention`（6 个硬门，`thresholds.json → derived_limits.hard_gates`）各带
`{round1, round2, merged, status, reasons, evidence, thresholds}`；外加 `X1L`
（`role=report_only`、`status=OBSERVATION_ONLY` —— 见 `deviations.md` D-17：G6.7 把任何
`status` 以 `REPORT` 开头的门读成「事后降级」，所以状态字不能叫 `REPORT_ONLY`）。
门的算法与 `check.py` 的 `phase_b`/`phase_c` 同构（B1 fail 记录 → B2 槽位耗尽 → B3 待重跑 →
B4 规则 FAIL → B5 instrument/缺字段 → B6 unmet → B7 PASS）。

---

## 3. A1：在 Gate 0 X1 夹具上复现真值（全精度）

夹具：`/private/tmp/r84-stageB-fix/align/legs/`（由 `make_align_fixture.py` 从
`legs/_gate0-x1-run1` = **F 臂**、`_gate0-x1-run2` = **C 臂** 生成，根 `raw.jsonl` 与
`soak/{raw.jsonl,summary.json}` 均为原字节复制；**不是**性能腿，不在 `$D/legs/` 下）。
命令：

```bash
python3 -B $D/legs/scripts/aggregate.py --legs /private/tmp/r84-stageB-fix/align/legs --d-root $D
```

| 量 | 本实现（Python `repr` 全精度） | 独立复验 #3 真值 | 绝对差 |
|---|---|---|---|
| `tp` F 臂（= run1） | `1130.7772773776182` | `1130.7772773776185` | **2.274e-13** |
| `tp` C 臂（= run2） | `1098.6421581500786` | `1098.6421581500783` | **2.274e-13** |
| `R_round = tp(F)/tp(C)` | `1.0292498508173487` | `1.029249850817349` | **4.441e-16** |
| `slow_rate` F 臂 | `0.160625` | `0.160625` | 0 |
| `slow_rate` C 臂 | `0.1784375` | `0.1784375` | 0 |
| `p50` F 臂 | `2.4276875 ms` | `2.4277 ms`（= 2.4276875 四舍五入） | 0 |
| `p50` C 臂 | `2.7260415 ms` | `2.7260 ms`（= 2.7260415 四舍五入） | 0 |

差额全部落在「浮点求和顺序」量级（≤2.3e-13），与独立复验 #3 自己复算得到的
`1130.7772773776182 / 1098.6421581500786 / 1.0292498508173487` 一致。

同一夹具上的派生量（供后续复验比对，非真值）：`slow_rate_ratio = 0.9001751313485113`、
`p50_ratio = 0.8905541239926099`、`p95_ratio = 1.0492160063547378`、`E1(F) = 0.9666380299954926`、
`E2(F) = 0.9666380299954926`、`E3(F) = 0.9045814888844307`、`E1(C) = 1.4645822586186916`、
`fisher_p = 0.973349832136014`；`gate_defects = []`（4,000 行 / 3,200 计时 / 16 块全中）。

---

## 4. A2：checker 侧 G3.7 / G3.8 / G3.9

命令与输出（同一夹具，checker 用**独立实现**从 raw 重算并与声明值比对）：

```bash
$ python3 -B $D/checks/check.py --legs /private/tmp/r84-stageB-fix/align/legs --quiet
PASS  G3.7  12 latency statistics recomputed from raw.jsonl == declared (tol 1e-9)
PASS  G3.8  X1S R_round / slow_rate_ratio / E1 recomputed from soak/summary.json and raw.jsonl agree with the declared artefact
PASS  G3.9  every declared scenario carries gate_sample_set and (where present) an identical ci_sample_set
```

- `G3.7` 的 12 项 = F1 json 的 4 个 `F_over_C_*` + C/F 各 4 个逐臂 `tm10/p50/p75/p95`；
- `G3.8` 覆盖 X1S 的 `R_round`、`slow_rate_ratio`、`E1`（F 臂 first/last，且包含「反向实现」检测）；
- **活性反证（防止空跑）=** 把 `F_over_C_p75` +1e-6、`C.tm10` ×(1+2e-9) 后重跑：

```
FAIL  G3.7  2 declared/recomputed mismatches (tol 1e-9):
            ['F1.select-1|json-pipeline r1 p75 declared 1.020048081 recomputed 1.020047081',
             'F1.select-1|json-pipeline r1 C tm10 declared 0.527828526 recomputed 0.527828525']
```

  还原文件后 `G3.7` 回到 PASS ⇒ 这条链不是恒真。

**到哪一层、以及没有 84 腿时会发生什么**（如实说明）：该夹具只有 4 条合成腿（X1S C/F + F1 C/F，
round 1），所以 `--legs` 的整体判决仍然是 `VERDICT: FAIL`（rc=1），失败项全部来自**腿清单/安全/事前性**
在夹具上不可满足，与本轮改动无关，逐条列出：

- `G2.8/G2.9/G2.12`：腿上只有 2 条 X1S + 2 条 F1，不是 84 条冻结腿序；
- `G5.2/G5.3/G5.4`：夹具 meta 没有 `audit_chain` / `metrics.after` / 真实 `launcher_stop`；
- `G6.6/G6.8…G6.12`：夹具的 5 个 stamp 是占位符、没有 `LEDGER.jsonl`、不在 git 仓库内；
- `G6.7`：`applies_to` 里的 `L1.list-20`、`B1.batch-20` 在该夹具里没有腿（真轮次会有）。

`G3.7/G3.8/G3.9` 是**数据依赖项里唯一能在这个夹具上闭合的三项**，且它们已从
「`NP-INSTRUMENT`（无生产者）/ FAIL」变为 PASS。`gates` 里 `concurrency_x1.r1` 也按规则算出 `PASS`
（`R=1.0292 p95=1.0492 p50=0.8906 slow=0.9002 p=0.9733`），`r2` 因无腿为 `NOT_PROVEN`。

---

## 5. A3：X1S 冒烟腿的根 `raw.jsonl`

真实栈冒烟（`dev.py` 原生本地栈，端口 **25084**，全新 run dir，无容器），一条 **X1S C 臂**腿：
`/private/tmp/r84-stageB-fix/smoke/work/scratch/x1s-json-pipeline-c-r1-1`（`--scratch` + 模块常量
重定向到 `/private/tmp/r84-stageB-fix`，因此 `$D/legs/` 里没有任何腿目录）。

```
{"leg": "x1s-json-pipeline-c-r1-1", "status": "OK", "samples_timed": 3200, "void": [], "fail": [], "stop_clean": true}

$ shasum -a 256 raw.jsonl soak/raw.jsonl
e7ce5f196e082178eb59ef62c86b3977dc7bdad66c343c566d0e14a100dd8481  raw.jsonl
e7ce5f196e082178eb59ef62c86b3977dc7bdad66c343c566d0e14a100dd8481  soak/raw.jsonl
$ wc -l raw.jsonl soak/raw.jsonl
    4000 raw.jsonl
    4000 soak/raw.jsonl
```

`meta.json`：`raw_sha256 = soak_raw_sha256 = e7ce5f19…8481`、`raw_sources_identical = true`、
`status = OK`、`samples_timed = 3200`、`void_reasons = []`、`fail_reasons = []`、`stop_clean = true`。
（`r84_campaign.py::append_ledger` 会再算一次两个 sha 并与 meta 比对，不一致就拒绝写 LEDGER 行。）

该腿单独送进聚合器时：`partial_arms = {"1": {"C": {"legs": [...], "tp": 1303.8923497381404,
"timed_rows": 3200}}}`，`records = {raw_rows: 4000, good: 4000, void: 0, fail: 0}`，
`warnings = ["… arm C/F incomplete; round skipped in the declaration"]`（只有一臂，按设计不产出 F/C 统计量）。

---

## 6. A4：`payload_probe` 真正计算 `byte_identity`

**单元级（负向对照 + 正向 + 漂移）**，`/private/tmp/r84-stageB-fix/test_payload_probe.py`：

```
== negative control: pre-fix implementation from git HEAD ==
RAISED NameError: name 'harness_scenario' is not defined
-> legrun.main() wraps this call in try/except, so meta.payload_probe becomes {"error": "NameError: ..."}:
   no samples, no comparisons, byte_identity vacuously consistent

== current implementation, identical samples ==
{"consistent": true, "comparisons": 3, "bytes": [41, 42, 43],
 "masked_fields": ["query_duration_ms", "baton", "last_insert_rowid"],
 "compared_fields": ["status", "response_body_after_masking"],
 "distinct_masked": ["9f1e0c0a…cd91"], "statuses": [200]}

== current implementation, one drifted sample ==
{"consistent": false, "comparisons": 3, "bytes": [41, 42, 47],
 "distinct_masked": ["37c14503…f733", "9f1e0c0a…cd91"]}
groups: [{"masked_sha256_prefix": "37c14503b159f09a", "count": 1, "bytes": [47]},
         {"masked_sha256_prefix": "9f1e0c0a1221db99", "count": 2, "bytes": [41, 42]}]
```

**真实栈级**（同一 X1S 冒烟腿，`meta.json → payload_probe`）：

```
consistent        True
comparisons       3
masked_fields     ['query_duration_ms', 'baton', 'last_insert_rowid']
compared_fields   ['status', 'response_body_after_masking']
distinct_masked   ['f6d31683…eee5']            ← 3 个样本同哈希
bytes             [310, 312, 324]              ← 长度不同（被 mask 的字段位数不同），哈希相同
statuses          [200]
```

聚合器把它汇总为 `byte_identity["X1S.c8-sustained|json-pipeline"].{status: "consistent",
consistent: true, comparisons: 3, masked_fields: [...], compared_fields: [...],
distinct_masked: [...], bytes: [...]}`，并额外给出 `cross_leg_consistent`（只报告）。
`consistent` 是三态：样本 <2 时是 `null` + `status: "insufficient_samples"`，
**不会**再出现「异常即 true」的写法。

---

## 7. BLK-8：`--closing` 非空提交

`closing()` = 聚合 → 逐文件 `git add`（先 `git check-ignore -q` 判定，命中才加 `-f`）→
只提交本次暂存的文件 → 校验「提交文件列表 == 暂存列表且非空」。暂存范围是
`legs/<leg_id>/{leg.txt,meta.json,raw.jsonl,summary.json,summary.md,metrics.json,soak-driver.log,
soak/{raw.jsonl,summary.json,blocks.jsonl,calibration.json,window-before.json,window-after.json}}`
与 `legs/{perf-results.json,retention.json,summary.md,invariants.json}`，
**没有** `git add -A`。

一次性测试仓库 `/private/tmp/r84-stageB-fix/gittest`（`test_closing_gittest.py`，把 `leglib` 的
`WT/D/LEGS/FREEZE_TXT` 重绑到该仓库）实测：

```
legacy ledger commit rc=0
legacy closing-on-unchanged-ledger rc=1            ← BLK-8 的复现（nothing to commit）
{"stage": {"added": 9, "forced": 2, "failed": []}}  ← 2 个 *.log 靠 -f（.gitignore:7）
{"commit": {"ok": true, "staged": 5, "committed": 5, "head": "e12f16be…", …}}
commit: e12f16be…  r84-campaign: criteria_sha16=a31caaac7ae7f9c0 freeze=0de49d9a… legs=84
committed files: [legs/f1-json-pipeline-c-r1-1/soak-driver.log, legs/f1-json-pipeline-f-r1-2/soak-driver.log,
                  legs/perf-results.json, legs/retention.json, legs/summary.md]   ← 非空
git status after closing: ''                        ← 收尾干净
--- second closing run (expect explicit failure) ---
{"commit": {"ok": false, "staged": 0, "reason": "nothing to commit: every evidence file of this run is
 already in git. The frozen protocol needs the r84-campaign commit (it is the right edge of the last
 leg's time window, G6.10), so this run fails instead of silently skipping it. …"}}
second closing exit=1                               ← 显式失败，不静默跳过
```

（第二条 `r84-campaign:` 只在测试仓库内；`$D` 与真实 worktree 未被 `--closing` 触碰。）

---

## 8. A5–A9 自测结果

| 项 | 命令 | 关键输出 | 结果 |
|---|---|---|---|
| **A1** | `aggregate.py --legs …/align/legs --d-root $D` | 见 §3：`R_round` 差 4.4e-16、`tp` 差 2.3e-13、`slow_rate`/`p50` 零差 | 通过 |
| **A2** | `check.py --legs …/align/legs` | `G3.7` 12 项 PASS、`G3.8` PASS、`G3.9` PASS；注入 1e-6/2e-9 变异后 G3.7 FAIL，还原后 PASS | 通过（整体判决仍 FAIL，原因是夹具只有 4 条合成腿，逐条已列出） |
| **A3** | X1S 冒烟腿 + `shasum`/`wc -l` | 根 raw 与 soak raw 同 sha `e7ce5f19…`、均 4,000 行；meta 两个锚相同 | 通过 |
| **A4** | `test_payload_probe.py` + 真实腿 meta | `consistent=true, comparisons=3`；漂移样本 → `consistent=false` 且保留两侧字节/前缀；pre-fix 版 `NameError` | 通过 |
| **A5** | `r84_campaign.py --dry-run` | 84 行 `r84-leg:`，84/84 匹配 rule_8 正则、84 个唯一；`# legs=84 ports=25000-25083`；`--closing` 见 §7 | 通过 |
| **A6** | `drivers.sha256` 逐行复核 | 当前值行 **11/11 OK、0 BAD**（含 `absent` 行跳过） | 通过 |
| **A7** | 冻结文件 HEAD blob vs 工作区 sha256 | 25 个受保护文件/证据文件 **0 differing**（见 §9） | 通过 |
| **A8** | 5 个 checker 入口 | `--legs`: `STATUS: NO_LEGS` / `VERDICT: NOT_PROVEN(NP-NOT-RUN)` / `MERGE_ALLOWED: false` / rc=3；`--self-test` 31 PASS rc=0；`--crosscheck` 4 PASS rc=0；`--legacy-r83` 13 PASS、10 个数字全中、`VERDICT: FAIL` rc=0；`--self-check-mutation` 10 PASS rc=0。与改动前**逐字节相同**（唯一差异是我在基线文件里额外追加的 `rc=` 行） | 通过 |
| **A9** | `git status --porcelain` / `git log` | 收尾为空；新增提交的消息不以 `r84-leg:` / `r84-campaign:` 开头（见 §11） | 通过 |

`A8` 的 10 个 legacy 数字（全部命中）：`0.867538 / 0.891293 / 0.912352 / 0.904830`（soak C-r1/F-r1/C-r2/F-r2）、
`0.830189 / 1.500000`（X1 qps r1/r2）、`0.757254 / 0.687731`（X1 p95 r1/r2）、`1.094390 / 1.325507`（B1 r2 tm10 点估计/CI 上界）。

---

## 9. 未修改冻结文件（sha256 前后对照）

「修改前」取 `git show HEAD:<path>` 的 blob 实测，「修改后」取工作区实测。下表 25 项 **0 differing**：

| 文件 | 修改前 | 修改后 |
|---|---|---|
| `criteria.json` | `a31caaac7ae7f9c0…` | `a31caaac7ae7f9c0…` |
| `thresholds.json` | `1613697c2fe602e2…` | `1613697c2fe602e2…` |
| `protocol.md` | `0ab3341f43f77acf…` | `0ab3341f43f77acf…` |
| `gate0.md` | `c7f15b7140b37eb3…` | `c7f15b7140b37eb3…` |
| `adversarial.md` | `129d1e1781281ed8…` | `129d1e1781281ed8…` |
| `freeze.txt` | `a6b30dbb9c5ca11b…` | `a6b30dbb9c5ca11b…` |
| `freeze.json` | `39a5969941ba4099…` | `39a5969941ba4099…` |
| `r84-criteria-delta.md` | `2f7098273bebd821…` | `2f7098273bebd821…` |
| `FREEZE.md` | `8c58a990e5f2a86c…` | `8c58a990e5f2a86c…` |
| `make_r84_criteria.py` | `c03049d28ec97040…` | `c03049d28ec97040…` |
| `v6-changelog.md` | `4a67b7e11e783135…` | `4a67b7e11e783135…` |
| `v6-changelog-corrigendum.md` | `a20145d94e224c3d…` | `a20145d94e224c3d…` |
| `v7-changelog.md` | `9a4249e4e6e56b72…` | `9a4249e4e6e56b72…` |
| `checks/check.py` | `f42d6f4ff05acf8b…` | `f42d6f4ff05acf8b…` |
| `checks/second_impl.py` | `4160cd33a5c15de6…` | `4160cd33a5c15de6…` |
| `checks/checks.sh` | `a648b9bdc188000a…` | `a648b9bdc188000a…` |
| `checks/check-pins.json` | `6e4e77d785ea4883…` | `6e4e77d785ea4883…` |
| `checks/thresholds.json` | `1613697c2fe602e2…` | `1613697c2fe602e2…` |
| `legs/plan.txt` | `d8f35529361e361b…` | `d8f35529361e361b…` |
| `legs/LEDGER.jsonl` | `e3b0c44298fc1c14…`（空文件） | `e3b0c44298fc1c14…`（仍 0 字节） |
| `gate0/README.md` | `900646c5cbcb6001…` | `900646c5cbcb6001…` |
| `gate0/verify3-stageA-report.md` | `8b7e3d033714992d…` | `8b7e3d033714992d…` |
| `gate0/rerun2/gate0-results.json` | `f9c7631899ce7186…` | `f9c7631899ce7186…` |
| `crash-recovery/CONSTRUCTION/ORDER.json` | `61275d01d2523543…` | `61275d01d2523543…` |

`deviations.md` 是唯一被改动的既有证据文件，方式为**纯追加**（`git diff --numstat` = `78 0`）：
新增 D-15/D-16/D-17 与 N-06 及一条变更历史行，既有 D-01…D-14、N-01…N-05 一字未改。

`make_campaign.py` 与 `inject_arm_swap.py` 在本证据目录中**不存在**（`ls` 报 No such file），
所以「禁改清单」里的这两项无可改。

---

## 10. BLK-1…BLK-12 闭合状态表

| 编号 | 严重度 | 状态 | 说明 / 证据 |
|---|---|---|---|
| BLK-1 | 致命 | **已闭合** | `aggregate.py` 重写为 r84 口径 + `r84_campaign.py` 成为生产者入口；A1（真值复现）、A2（G3.7/8/9 PASS + 变异反证） |
| BLK-2 | 致命 | **已闭合** | `legrun.py` X1S 分支复制根 raw + meta 双锚；A3（同 sha、4,000 行） |
| BLK-3 | 高 | **已闭合** | `payload_probe` 解析 `harness_scenario` 别名、spec 按 harness key 查、三态 `consistent` + `groups`；A4（单元负向对照 + 真实腿 3 次比较） |
| BLK-4 | 中 | **已闭合（低优先项，顺带做）** | `check_invariants.py` 样本量表改 r84（B1=60、X1L=200、X1S=3200，删掉 R83 键），并新增 `root_raw_present` / `raw_anchor_consistent` 两条检查；sha 已重算 |
| BLK-5 | 中 | **已闭合** | `run_campaign.sh` 首部 `exit 2` + 明确提示指向 `r84_campaign.py`；并**首次登记**进 `drivers.sha256` |
| BLK-6 | 中 | **未闭合（有意）** | 未加任何重跑自动化（`plan.py` 会覆盖 `plan.txt`，加行无意义）。执行要求写在 §12：出现 VOID 必须停下报告协调者，不得自行改 plan/LEDGER |
| BLK-7 | 中 | **不可闭合（禁改）** | `checks/checks.sh` 属冻结 `checks/` 目录，一字未改；`deviations.md` N-06 与 §12 明写「不得使用」 |
| BLK-8 | 中 | **已闭合** | `closing()` = 聚合 + 逐文件暂存（`check-ignore` 判定后 `-f`）+ 非空提交校验；空提交显式 `SystemExit`；A5/§7 实测 |
| BLK-9 | 低 | **未闭合（有意）** | 资源门公式仍是 `free`+`inactive`+`speculative`（不含 `purgeable`），口径更**严**，不放过资源不足；改 `leglib.memory_facts()` 会动 5 个已登记 sha 且收益为零。已在 `deviations.md` D-15 的上下文里以「未登记偏差仍存在」披露（既有 D-03 已覆盖 Gate 0 侧）；本轮**不改** |
| BLK-10 | 低 | **未闭合（有意）** | `legrun.py` 仍只记录 fixture sha 与 `prototypes/` diff、不拦截。加两条 `raise` 属行为变更，且阶段 B 的预检清单（readiness §6 第 2 步）已要求人工核对；本轮不改 |
| BLK-11 | 提示 | **未闭合（阶段 B 执行时做）** | A 臂自证需真实栈（端口 24699），本轮不跑 Gate 0/A 臂自证；作业卡见 §12 |
| BLK-12 | 提示 | **未闭合（披露项）** | checker 的 U-1…U-7 未实现项原样存在（`--legs` 输出可见），复验报告必须披露 |

---

## 11. 提交

见回传消息的提交列表（本文件随第二个提交入库）。要点：

- 提交在 worktree 分支 `round/r84-construction` 上，**未 push、未打 tag、未合入 `main`**；
- 提交消息不以 `r84-leg:` / `r84-campaign:` 开头（那两种前缀只属于阶段 B 的腿提交与收尾提交，
  提前占用会让 G6.11 的 `msg_by_sha` 认错对象）；
- `git status --porcelain` 收尾为空。

---

## 12. 交给阶段 B 执行者的作业卡（本轮**未**做、也**不应**由本轮做）

1. **开跑前**：`python3 -B legs/scripts/r84_campaign.py --dry-run`（必须 84 行）；
   `legs/scripts/resource_check.py`（rc=0）；`lsof -nP -iTCP:25000-25083 -sTCP:LISTEN` 为空；
   5 个二进制 sha 与 `freeze.txt` 一致；`legs/scripts/arm_selfcheck.py`（端口 24699，A 臂比例 ∈[0.9,1.1]）。
2. **驱动 sha**：本轮结束后 `legs/drivers.sha256` 的当前值行就是开跑时应记录的值
   （A6 已 11/11 复核）；开跑前**再算一次**并把最终值写进 campaign 报告首段（该文件头部语义要求）。
3. **逐腿**：只用 `python3 legs/scripts/r84_campaign.py [--first N --last M]`。
   **禁止** `bash legs/scripts/run_campaign.sh`（现已 `exit 2`）与 **禁止** `bash checks/checks.sh`
   （R83 CLI，r84 checker 会报 `unrecognized arguments`）。
4. **VOID 处置**：某腿 `meta.status == VOID` 时**停下来报告协调者**；不要自行改 `legs/plan.txt`
   （`plan.py` 会覆盖）或 `LEDGER.jsonl`；重跑键是 `legrun.py --rerun-index 1` 同参数（BLK-6 未自动化）。
5. **收尾**：`python3 legs/scripts/r84_campaign.py --closing`
   （= 生成 `legs/perf-results.json` + `retention.json` + `summary.md` → 暂存 84 个腿目录的既有证据 →
   一条 `r84-campaign:` 提交，其 committer time 是最后一腿时间窗的右端）。
   若它报 `nothing to commit`，说明腿证据早已入库，需人工确认后再决定收尾提交的形式 —— 脚本会**报错**
   而不是静默跳过。
6. **判据侧自检**（复验方）：`check.py --legs … --r83-root /private/tmp/r83-construction/wt`、
   `--self-test`、`--crosscheck`、`--self-check-mutation`、`--legacy-r83`。
7. **已知缺口（不得宣称已解决）**：BLK-6/9/10/11/12 如上；`freeze.txt:135` 的 `drivers_sha256=` 行
   现在指向上一版（`deviations.md` D-15）。

---

## 13. 本轮**没有**做的事（声明）

- 没有跑任何性能腿（`$D/legs/` 无腿目录、`LEDGER.jsonl` 仍 0 字节），没有写任何 LEDGER 行；
- 没有改 `criteria.json` / `r84-criteria-delta.md` / `FREEZE.md` / `thresholds.json` / `checks/**` /
  `freeze.txt` / `freeze.json` / `legs/plan.txt` / `legs/LEDGER.jsonl`（§9 逐文件 sha 对照）；
- 没有改 `prototypes/**` 产品代码，没有重建二进制或镜像，没有改配额/阈值/任何门；
- 没有触碰 `/private/tmp/peri-r75/`，没有动 `peri-r71-diag`、`peri-rust-build2`、
  `peri-rust-build-r76-*` 等既有容器，没有起/停/删任何容器或卷（X1S 冒烟用的是 `dev.py`
  原生本地栈，跑完由 `leglib.Stack.stop()` 以 SIGTERM 正常停止，`stop_clean: true`）；
- 没有在腿端口 25000–25083 或禁用段 24600–24671 上监听/探测（冒烟只用 **25084**，
  跑前 `lsof` 为空、跑后已无监听）；
- 没有 push / 打 tag / 合入 `main`；没有 `git reset` / `rebase` / `commit --amend` / `git add -A`；
- 没有宣布 PASS；本文件不含任何「阶段 B 可以通过」的结论。

## 14. A2 的黑盒比对脚本说明（如实披露）

`A2` 用 `checks/check.py` 作为**黑盒**跑夹具（`--legs /private/tmp/r84-stageB-fix/align/legs`），
这属于**测试**行为，不是生产依赖：`legs/scripts/aggregate.py` 与 `r84_campaign.py` 里没有任何
`import checks...`；`grep -rn "import check\\|second_impl" legs/scripts/` 只命中两处说明性文本。
对齐/自测脚本全部放在 `/private/tmp/r84-stageB-fix/`（`make_align_fixture.py`、`test_payload_probe.py`、
`test_closing_gittest.py`、`smoke_x1s.py`、`proto.py`，以及 `baseline/`、`after/`、`align/`、
`realx1s/`、`gittest/`、`smoke/` 输出目录），**没有**放进 `$D`。
