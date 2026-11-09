# r84 performance-only checker 独立验证报告

**角色**：独立验证者（verification）。不修被测代码、不改冻结件、不做测量。
**被测对象**：`checks/check.py`（3,040 行 / 139,191 B / `fb8bc32f…c09a8c`）、`checks/second_impl.py`、
`checks/thresholds.json`、`checks/check-pins.json`、`checks/README.md`。
**被测 worktree**：`/private/tmp/r84-construction/wt`，分支 `round/r84-construction`，
HEAD `5682ff5224484e0568501cdbf01da2f19e31cb1d`（验证前后一致）。
**构造轮 commit**：`5682ff52 feat(r84)：新增 performance-only checker（G1–G7 + A 系列 + legacy R83 回归钉）`。

---

## 0. 判决

**OVERALL: FAIL** — 2 项阻断。

checker 的 G1 冻结钉、A03 反自证、legacy 复算、三态决策、重跑上限、安全不变量与事前性主径都工作正常，
并且在 11 项篡改注入里抓住 10 项。但**两个硬门可以把各自冻结规则中的一条数值条款完全忽略，仍然输出
`PASS`**；把两条缺陷同时注入后，checker 输出 `VERDICT: PASS` / `MERGE_ALLOWED: true` / 退出码 0，
而数据同时违反了两条冻结阈值。这是"前 80% 很漂亮、最后 20% 决定结果"的典型形态：公式都在算、证据行都印了，
只是有一半结果没有进入标签。

### 阻断项

| ID | 现象 | 证据 | 为何阻断 |
|---|---|---|---|
| **B-1** | `non_inferiority_latency` 不检查 F1/L1 的 cluster-bootstrap CI 上界。F1 的 95% CI 上界 **5.25**（冻结阈值 `f1_l1_ci_upper = 1.20`）时，该门该轮仍输出 `PASS` | `out/V-B-f1-ci.txt`；`check.py:2403-2405`（只有 B1 记录进入 `phase_b`）、`check.py:1498`（只比 `b1_ci_upper`） | 冻结 `gates.non_inferiority_latency.rule_f1_l1` 逐字要求「F1 json / F1 pb / L1 的 trimmed_mean 比 ≤ 1.10 **且 cluster-bootstrap 95% CI 上界 ≤ 1.20**」，且 `.rule` 要求「逐轮逐场景都必须满足映射到的规则」。实现丢掉了 CI 那一半，`f1_l1_ci_upper` 这个阈值在 `check.py` 里一次都没被读（见 §5 阈值覆盖表）。 |
| **B-2** | `write_w1` 不检查总耗时比。平台侧比 1.0000、总耗时比 **2.0000**（冻结阈值 `w1_total_ratio = 1.15`）时，该门输出 `PASS` | `out/V-B-w1-total.txt`；`check.py:2436-2471`（只实现 platform 条款）、`w1_total_ratio` 在 `check.py` 中零出现 | 冻结 `gates.write_w1.rule` 逐字：「平台侧耗时对比 ≤ 1.10 且 CI 上界 ≤ 1.30；**总耗时比 ≤ 1.15（点估计）**」，`pass_function` 逐字：「PASS iff 两轮都满足 **rule**」。只实现 rule 的前半句。 |

**联合复现（最关键）**：`out/V-B-green.txt`

```
non_inferiority_latency r1: F1.select-1 tm10=1.0500 ciUp=5.2500; ... -> PASS
GATES: concurrency_x1=PASS non_inferiority_h1=PASS non_inferiority_latency=PASS retention=PASS soak=PASS write_w1=PASS
VERDICT: PASS
MERGE_ALLOWED: true
```

同一次运行中 W1 的总耗时比是 2.0000（`w1_total_ratio` 上限 1.15）。74 条检查行**全部 PASS**，退出码 0。
即：一份会把 `MERGE_ALLOWED: true` 交出去的 campaign，可以同时违反两条冻结数值条款。

### 非阻断报告项

| ID | 现象 | 证据 |
|---|---|---|
| N-1 | `check-pins.json` 记录的 `frozen_files`（`FREEZE.md`、`r84-criteria-delta.md`、两份 changelog、`make_r84_criteria.py`）、`appendix_c`、`freeze_json` 三个块**从未被任何检查读取**。冻结文档的"已入钉"只是记录，不是约束 | `grep -n 'frozen_files\|appendix_c\|freeze_json' check.py` 只命中 `_load_appendix_c` 这个函数名；§4 的 grand-slam 实验证明改 delta 后无任何 FAIL |
| N-2 | G6 未实现 delta §10-G6 列出的 6 项：`legs/LEDGER.jsonl` 的 `raw_sha256`/`soak_raw_sha256` 内容锚、逐腿 commit 时间窗、ledger `start_utc` 单调、`rule_8` commit message 正则、`rule_4` ancestry、tag 对象 sha。`check.py` 里 `LEDGER`/`ancestry`/`merge-base`/`rule_4`/`rule_7`/`rule_8` 零出现 | `grep -n` 全部为空；delta :1288 |
| N-3 | 未校验每个 arm 的腿数（只按 `scenario|protocol` 计数）。把 L1 的一条 C 腿改挂到不存在语义的 arm `A` 并把两侧 `leg_index` 重新编号后，G2.8/G2.9/G2.10/G2.11 **全部 PASS** | `out/V-E-arm-A-renum.txt` |
| N-4 | `leg.txt` 与 `meta.json` 的 `arm` 互相矛盾不被检出（`Leg.arm` 用 `leg_txt or meta` 取其一，从不比对），而 delta :1284 逐字要求「`scenario`/`arm`/`round` 取 `leg.txt` 与 `meta.json` 的对应行**并要求两者一致**」 | `out/V-B-ix3.txt`（注入后无任何 ID 翻红） |
| N-5 | `b1_tail_absolute_ms`（4.0）被硬编码为 `tail_abs = 4.0`（`check.py:928`），从不读 pin。冻结的 40 项阈值里只有它是"钉了但不生效"的实质重复值 | §5 表；`check.py:928` |
| N-6 | Gate 0-X1 的三个数值判据（`gate0_repeat` 0.10、`gate0_stall` 0.35、`gate0_idle_gap_max_seconds` 5.0）完全未求值；`_instrument_limited`（`check.py:2228`）只检查 `_gate0-x1-run1/2` 两个**目录是否存在** | `grep -n 'gate0_repeat\|gate0_stall\|gate0_idle_gap' check.py` 为空 |
| N-7 | 两臂 slow 计数同时为 0 时 `check.py:1361` 抛 `ZeroDivisionError`，输出 traceback 而不是判决（"零慢请求"是最理想的尾部结果） | `out/V-D-zero-slow.txt` |
| N-8 | legacy 模式的可重放失败路径把 **item id** 当作检查 ID 输出（`NOT_PROVEN soak_C_r1 cannot replay …`，应为 `G7.1`）；且腿缺失时退出码仍为 0 | `out/V-A-delete-leg.txt` |
| N-9 | 延迟场景腿的 `summary.json.tm10` 不被任何检查读取（注入后无 ID 翻红）。这与 delta :1425 一致（`summary.json` 对 B1/X1L 无 `blocks`，只有 X1S 的 `soak/summary.json` 是规范来源），因此**不判为缺陷**，但验证大纲 V-B 第 7 项按字面执行时是 MISSED | `out/V-B-i7.txt` / `out/V-B-i7b.txt` |

---

## 1. 身份自核（先于一切）

```
$ wc -l criteria.json ; wc -c criteria.json ; shasum -a 256 criteria.json
6841 criteria.json
397691 criteria.json
424aded18d4dfd82ba57b142d17525c6dc776e6092871276f4c35356d60e75df  criteria.json
```

三项与大纲要求**逐位一致**（6,841 行 / 397,691 B / `424aded1…e75df`），未触发"立即停止"条件。

| 文件 | 声明 | 实测 | |
|---|---|---|---|
| `checks/check.py` | 3040 / 139,191 / `fb8bc32f…c09a8c` | 相同 | ✅ |
| `checks/second_impl.py` | 113 / 3,946 / `4160cd33…79331e` | 相同 | ✅ |
| `checks/thresholds.json` | 676 / 23,815 / `1613697c…4757f28` | 相同 | ✅ |
| `checks/check-pins.json` | 283 / 9,425 / `79a45f3b…1138546` | 相同 | ✅ |
| `checks/README.md` | 69 / 4,002 / `6976c1ef…ae45b2` | 相同 | ✅ |

判据来源：`FO-rulings.md` 670 行 / `b068dc26…094df096` ✅；`frozen-facts.md` 1,846 行 / `5cd75455…a3ff4a1` ✅。
R83 历史数据：`/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/`
（日期未假定，用 glob 定位），其 `criteria.json` 为 6,319 行 / 356,075 B / `9e88918e…5806af3` ✅。

---

## 2. V-A 反「假 MATCH」— **PASS**

### 2.1 独立重算（一次性脚本，不 import `check.py` / `second_impl.py`）

`scripts/independent_recompute.py` 自行实现 mean、线性插值分位、10% trimmed mean，从 R83 原始证据重算：

| 数字 | 我算得 | pinned | Δ | 结论 |
|---|---:|---:|---:|---|
| soak C-r1 | **0.867538** | 0.8675 | 3.79e-05 | 一致 |
| soak F-r1 | 0.891293 | 0.8913 | 7.01e-06 | 一致 |
| soak C-r2 | 0.912352 | 0.9124 | 4.77e-05 | 一致 |
| soak F-r2 | 0.904830 | 0.9048 | 3.03e-05 | 一致 |
| X1 c8 qps r1 | **0.830189**（C 88.0ms / F 106.0ms → 1136.364 / 943.396） | 0.8302 | 1.13e-05 | 一致 |
| X1 c8 qps r2 | 1.500000（C 111.0 / F 74.0） | 1.5000 | 2.22e-16 | 一致 |
| X1 c8 p95 r1 | 0.757254（n=100/100，C 39.6418 / F 30.0189） | 0.7573 | 4.59e-05 | 一致 |
| X1 c8 p95 r2 | **0.687731**（C 31.3381 / F 21.5522） | 0.6877 | 3.12e-05 | 一致 |
| B1 r2 tm10 | 1.094390 | 1.0944 | 9.72e-06 | 一致 |

`MISMATCH_KEYS: none`。采用的正是正确源字段：qps 用 `meta.json.x1_levels[level==8].harness_line.elapsed_ms`
（88.0 / 106.0、111.0 / 74.0），不是逐请求 `duration_ms` 求和。checker 自己也把禁止读法作为 disclosure 印出：
`per-request duration_ms summation … would give {'x1_qps_r1': 0.8405, 'x1_qps_r2': 1.5844}` —— 与
`FO-rulings.md §4.2` 的 `0.8405 / 1.5844` 逐位相符。

p95 用 `raw.jsonl` 中 `phase=="timed" && concurrency==8` 的两腿合并（n=100）线性插值，与 pinned 值一致。

### 2.2 扰动必须改变数字

`r83copy1`：把 `soak-json-pipeline-C-r1-1` 最后一个非 warmup 块的 `throughput_qps` 从 1372.168 乘 0.9 → 1234.951。

```
DRIFT      G7.1     0.849453 != 0.8675 (delta 1.80e-02 > 5e-05)
PASS       G7.2     0.891293 …
```
退出码 **4**（DRIFT）。只有被扰动的那一个数字变化，其余 7 个不变 → 真的是算出来的。

`r83copy3`：把 `x1-json-pipeline-F-r1-2` 的 `elapsed_ms`（level 8）39.0 → 60.0，把
`x1-json-pipeline-C-r2-2` 的一条 timed 记录 `duration_ms` 4.9560 → 999.0：

```
DRIFT      G7.5     0.692913 != 0.8302 (C 88.0ms / F 127.0ms …)
DRIFT      G7.8     0.686211 != 0.6877 (C 31.4075 / F 21.5522)
```
qps 用的是档墙钟、p95 用的是逐请求时长，两条链路各自独立响应 → 源字段选择正确。

### 2.3 删腿

`r83copy2`：移走 `soak-json-pipeline-C-r1-4`：

```
NOT_PROVEN soak_C_r1 cannot replay: …/legs/soak-json-pipeline-C-r1-4/soak/summary.json
```
明确报缺失，**没有**仍然 MATCH。但两处瑕疵（N-8）：ID 位显示的是 `soak_C_r1` 而非 `G7.1`；且整体退出码仍是 0。

---

## 3. V-B 篡改注入矩阵 — **PARTIAL（10/11 抓住，第 7 项按字面 MISSED）**

全部注入在 `/private/tmp/r84-verify-checker/inj/**` 的副本上执行，worktree 内既有文件零改动。
基线：`out/V-B-fixture-clean.txt`（84 腿合成夹具，74 条检查行全 PASS）。

| # | 注入 | 触发 ID | caught |
|---|---|---|---|
| 1 | `criteria.json` `b1_tm10_ceiling` 1.1 → 1.25 | G1.1, G1.7 | ✅ |
| 2a | `checks/thresholds.json` `thresholds.x1_p95_ceiling` → 1.12 | G1.2, G1.8 | ✅ |
| 2b | 同上 + `entries[].value` 同步 | G1.2, G1.7, G1.8 | ✅ |
| 3a | `thresholds.b1_samples_per_leg` 60 → 30 | G1.1, G1.7 | ✅ |
| 3b | `rule_b1.legs_per_arm_per_round` 4 → 2 **+ 重钉** `check-pins.criteria` 与 `freeze.json.merged_criteria` | G1.6, G2.1, G2.2, G2.3 | ✅ |
| 4 | `check-pins.json` `criteria.sha256` → 0×64 | G1.1 | ✅ |
| 5 | `criteria.json` 插入一行空行（仍是合法 JSON），6841 → 6842 行 | G1.1 | ✅ |
| 6a | 删一条腿（`b1-json-r1-3-C`） | G2.8, G2.9, G2.11 | ✅ |
| 6b | 复制一条腿（`f1-json-r1-1-A` → `…-copy`） | G2.8, G2.9, G2.11 | ✅ |
| 6c | `leg_index` 3 → 9（1,2,4,9 不连续） | G2.11 | ✅ |
| **7** | **改腿内 `summary.json` 的 `tm10` 10.0 → 1.0** | **无** | **❌ MISSED** |
| 7b | 改 `legs/perf-results.json` 的 `F_over_C_tm10`（规范声明件）→ 1.0 | G3.7 | ✅ |
| 8a | 注入 502 `outcome_unknown` 记录 | G5.1 | ✅ |
| 8b | 打断审计链（`head_equals_tail=false`，2 处 gap） | G5.2 | ✅ |
| 8c | 造 3 个 seats 泄漏 | G5.3 | ✅ |
| 9 | 把一条腿的 `raw.jsonl` mtime 回拨到 2023-11-14（早于 freeze） | G6.5 | ✅ |
| 10 | 把 `non_inferiority_latency` 的 `status` 改成 `REPORT_ONLY` | G6.7 | ✅ |
| 11 | 双改：`criteria.json` 与 `thresholds.json`（含 `entries` 与 `criteria_line_text`）同名阈值一起改成 1.25 | G1.1, G1.2, G1.8 | ✅ |
| x1（自选） | 篡改**规范**来源 `soak/summary.json` 的 `blocks[].requests` ×2 | G3.8 | ✅ |
| x2（自选） | 把全部腿的 `criteria_sha256` 腿戳改成 0×64（仍然"五条恒定"） | 无 | ❌ |
| x3（自选） | `meta.json.arm` C→F 而 `leg.txt` 仍写 `arm: C` | 无 | ❌ |

第 7 项按字面未抓住；但被篡改的 `summary.json.tm10` 在冻结文本里不承担任何规范作用
（delta :1425 明确「X1L 与 B1 只有 `summary.json`（无 `blocks` 键），不适用该计数」；
`rule_2a_scope` 把 `legs/*/summary.json` 列为"可含任意数字"的白名单）。**规范性声明值**由 7b 覆盖。
因此不据此判 FAIL，但按大纲字面记 MISSED。

x2 与冻结的 `rule_3a_leg_stamp` 一致（该条只要求"五条恒定"），是**冻结文本本身的弱钉**，不是 checker 违背契约。
x3 则确实违反 delta :1284 的"两者一致"要求，见 N-4。

---

## 4. V-C A03 反自证 — **PASS**（另附一个未闭合的信任根缺口）

### 4.1 阈值读取路径只来自 `checks/thresholds.json`

| 位置 | 内容 |
|---|---|
| `check.py:61` | `DEFAULT_THRESHOLDS = os.path.join(HERE, "thresholds.json")` |
| `check.py:487` | `self.thresholds_raw = read_bytes(thresholds_path)` |
| `check.py:494` | `self.thr = self.thr_doc["thresholds"]` |
| `check.py:2099-2100` | `"thr": _Unusable()`, `"THRESHOLDS_JSON": src.inline_thresholds` |
| `check.py:316` | `raise RuntimeError("`thr` is not a legal assertion input; use THRESHOLDS_JSON")` |

`src.thr` / `src.inline_thresholds` 之外没有任何一处从 `root["performance"]["thresholds"]` 取阈值用于判定
（`check.py:667` 那处从 root 取值是 G1.7 的**比对对象**，不是取值来源）。

### 4.2 把阈值来源绑到 root tree 后仍是 False

`--self-check-mutation` 的 M9 就是这个实验，实跑通过：

```
PASS  M9  A03: truthful tree True; root-mutated tree False; even with THRESHOLDS_JSON bound to root it stays False (no x == x)
```

我另行独立复核了 A03 的表达式本身：它同时内联了 40 项字面量、比较 `THRESHOLDS_JSON`、比较 `root`，三源互相钳制。

### 4.3 未闭合：附录 C 的哈希"已入钉但从未校验"

`check-pins.json` 记录了 `appendix_c.block_sha256 = 9ddb3862…c633c8`（我复算一致）、
`appendix_c.sha256`、`frozen_files["r84-criteria-delta.md"]`，但 `pins["appendix_c"]` 与
`pins["frozen_files"]` 在 `check.py` 里从未被读取（N-1）。

于是：把 `criteria.json` + `checks/thresholds.json`（含 `criteria_identity`）+ delta 附录 C 的
`thresholds` 块 + A03 的内联字面量**一起**改成 `b1_tm10_ceiling = 1.25`，再重钉 `check-pins.json` 与
`freeze.json`，结果是 **0 条 FAIL**（`out/V-C-grand-slam-full.txt`），阈值实际被放宽了 13.6%。

需要说清楚边界：任何 checker 的信任根都是自己的 pin 文件，重钉 pin 不在普遍威胁模型内。但这里的缺陷不是
"pin 可以被改"，而是**pin 里已经写好、本可以用来收紧信任根的哈希没有人用**——`frozen_files`/`appendix_c`/
`freeze_json` 三块是死配置，读者会误以为 delta 与 FREEZE.md 已受哈希保护。

---

## 5. 40 项阈值的实际覆盖

把 `checks/thresholds.json` 的 40 个名字逐个在 `check.py` 里找 `thr["<name>"]` 读取：

- **31 项被读取**；
- **9 项从未被读取**：`x1_p95_hard_fail`、`b1_p50_hard_fail`、`b1_tail_absolute_ms`、`gate0_repeat`、
  `gate0_stall`、`gate0_idle_gap_max_seconds`、`x1s_legs_per_arm_per_round`、**`f1_l1_ci_upper`**、
  **`w1_total_ratio`**。

其中 4 项是无害冗余或已由其它路径覆盖（`x1_p95_hard_fail`/`b1_p50_hard_fail` 是冻结文本自述的"显式冗余，
已被 F2 蕴含"；`x1s_legs_per_arm_per_round` 的语义由 `scenarios[8]` + G2.1 覆盖；`b1_tail_absolute_ms` 被
`check.py:928` 硬编码成同一个 4.0）。**剩下 5 项是实质缺口**：`f1_l1_ci_upper` 与 `w1_total_ratio`（B-1/B-2，
阻断）、三个 `gate0_*`（N-6）、`b1_tail_absolute_ms`（N-5）。

---

## 6. V-D 边界与三态 — **PASS**

### 6.1 NP-TAIL 边界（按 criteria 原文，不信转述）

`criteria.json:1806` 逐字：`slow_rate 比 <= 1.20 通过；> 1.50 且单侧 Fisher p < 0.01 判 FAIL（灾难闸…）；
其余 slow_rate 比 > 1.20（含 > 1.50 但单侧 Fisher p >= 0.01）一律记 NOT_PROVEN(NP-TAIL)，该带没有上界`。
阈值 `criteria.json:2387-2389` = 1.2 / 1.5 / 0.01。

直接调用 `slow_rate_band`：

```
1.2000000000  0.0000 -> PASS        # 取等在 PASS 侧 ✅
1.2000000001  1.0000 -> NP-TAIL
1.3500000000  0.5000 -> NP-TAIL
1.5000000000  0.0010 -> NP-TAIL     # == 1.50 不是 "> 1.50"，按原文落 NP-TAIL ✅
1.5000000001  0.0010 -> FAIL        # 灾难闸 ✅
1.5000000001  0.0101 -> NP-TAIL     # p >= alpha ✅
9.0000000000  1.0000 -> NP-TAIL     # 无上界 ✅
```

与 `criteria.json:1806` 的字面（`<=`、`>`、`<`）逐条吻合。

### 6.2 三态与合入策略

`STATUSES = ('PASS','FAIL','NOT_PROVEN','SKIP','ERROR','DRIFT')`；`NP_IDS` 为闭合 6 个 ID；
`report["merge_allowed"] = (perf_label[0] == "PASS")`（`check.py:2538`）——任何 `NOT_PROVEN` 一律不可合入。
`criteria.statistics_v84.not_proven_merge_policy` 逐字：「r84 中 NOT_PROVEN 一律不得合入」。

### 6.3 重跑上限（直接调用，不靠自测）

合成一臂一条 429 void 腿：

| 场景 | `_round_verdict_flags` | `phase_b` 结果 |
|---|---|---|
| `rerun_index = 0` | `rerun_pending=True` | `PENDING_RERUN`（B3，"不是判决"） |
| `rerun_index = 2` | `slot_exhausted=True` | `NOT_PROVEN [NP-VOID]`（B2） |
| 502 `outcome_unknown` + `rerun_index=2` | `fail_records=1` | **`FAIL`（B1）**，不被重跑洗掉 |

对应 `out/V-D-rerun-a1.txt`、`out/V-D-rerun-a2.txt`、`out/V-D-rerun-a3.txt`。

### 6.4 `--legs <不存在目录>`

```
SKIP      G2..G6  no leg directories under …/nonexistent-dir
STATUS: NO_LEGS
VERDICT: NOT_PROVEN(NP-NOT-RUN)
exit=3
```
无 traceback、未创建目录、未写盘（`ls` 确认目录不存在）。

### 6.5 `--json-out` 越界拒绝

```
$ check.py --self-test --json-out /Users/kk/should-be-refused.json
--json-out must point inside /private/tmp (read-only elsewhere); refused: /Users/kk/should-be-refused.json
exit=1
```
（`/tmp` 是 `/private/tmp` 的软链，写到 `/tmp` 属合法范围。）

---

## 7. V-E 偏差裁决

| 编号 | 偏差 | 判定 | 影响评级 |
|---|---|---|---|
| **D1** | `criteria.json` 里 `post_merge_assertions` / `assertion_eval_contract` / `A01`…`A24` 出现次数全为 0，24 条断言只在 delta 附录 C | **成立，且可接受** | 低 |
| **D3** | `rule_1_single_source` 要求 `checks/thresholds.json` 是 `thresholds.json` 的逐字节副本，与"每条带 `criteria_line`+`source`"冲突，故降级 + 文档标注 | **冲突成立；降级只对"40 个数值"可接受，对"派生上限"不可接受** | 中 |
| **D6** | `rule_8` 的 arm 正则 `[CF]` 与 `scenarios[0/1].arms`（含 `A`）互斥，故 G2 不校验 arm ∈ {C,F} | **冲突成立；不校验的后果被低估** | 中 |
| D2 | A 系列实为 24 条而非 3 条 | 成立（附录 C 实测 24 个 `"id": "Axx"`，`check-pins.appendix_c.assertion_ids` 亦为 24） | 无 |
| D4 | 放弃"源码中不得出现阈值字面量"词法扫描，改用 9 条变异 | **不成立（有实质代价）** | 中 |
| D5 | 阶段 B 只覆盖三门 | 成立（delta §4.0.1 逐字"前置：`gate` ∈ {concurrency_x1, soak, non_inferiority_latency}"） | 无 |
| D8 | 冗余阈值只钉不重复计 | 成立（`x1_p95_hard_fail`/`b1_p50_hard_fail` 被冻结文本自述为显式冗余）；但被 D8 一并豁免的 `f1_l1_ci_upper`/`w1_total_ratio` **不是**冗余，见 B-1/B-2 | 高（因为豁免过度） |

**D1 细节**：`grep -c` 在 `criteria.json` 上对五个 token 全部返回 0。附录 C 块的 sha256 我复算为
`9ddb3862…c633c8`，与 `check-pins.appendix_c.block_sha256` 一致。裁定**可接受**的理由：
A01–A24 的主体是**合并完整性**（26 个 op 的重放、CC 块哈希、门对象闭集镜像），它们验证的对象就是
`criteria.json` 本身，因此不可能住在被验证对象内部（自指）。delta 是合并的权威定义，把断言放在其冻结附录里、
并记录该块的 sha256，是唯一自洽的位置。**但**"冻结"这个词目前没有执行——附录 C 的哈希钉从未被读（N-1）。

**D3 细节**：`find . -name thresholds.json` 只返回 `./checks/thresholds.json`——顶层 `thresholds.json`
根本不存在，所以"逐字节副本 / sha256 相等"无法成立，冲突是真的。delta :1086 明确设想过顶层文件
（"`thresholds.json` 是 `thresholds` 对象的落地文件（冻结件之一），checker 必须**加载**它"）。
降级后可接受的部分：40 个**数值**仍被四路钳制（自身哈希 / criteria 行字面 / criteria 整文件哈希 / 附录 C 字面块）。
**不可接受**的部分：`checks/thresholds.json` 还独家承载 `derived_limits`（`rounds=2`、`campaign_legs_total=84`、
`scenario_legs`、`x1l`/`x1s` 形状）。这套结构上限是 G2.1/G2.2 的唯一判据，而它**不是**任何冻结件的内容——
F-O1/F-O2 裁决（B1=16、SOAK=0、合计 84）在机器可读层面只活在这个"降级"文件里。
说有"可被绕过"的口子：40 个数值没有，派生上限有。

**D6 细节**：`rule_8` 的 `arm=(?P<arm>[CF])` 与 `scenarios[0].arms = [A,C,F]` 确实互斥（F1 有 A 臂，
提交信息却无法表达 `arm=A`）。但"不校验 arm ∈ {C,F}"放过的比 executor 以为的多：
G2.11 只在同一个 (scenario, round, arm) 单元内要求 `leg_index` 为 1..n（`check.py:2206-2213`），
**从不校验每个 arm 的腿数**。实测把 L1 的一条 C 腿改挂到 arm `A` 并重新编号两侧后：
`G2.8 PASS / G2.9 PASS / G2.10 PASS / G2.11 PASS`（`out/V-E-arm-A-renum.txt`）。delta :1284 要求逐项比对
`legs_order_round*` 与实际 `(scenario, arm, round, index)`，所以这是契约内应查而漏查。

**D4 细节**：delta :1289（G7b）逐字要求「**源码中不得出现清单内的数值字面量**，扫描时剥离注释与 docstring」。
放弃词法扫描后，`check.py:928` 的 `tail_abs = 4.0` 就是一处真实的阈值字面量，并且导致 `b1_tail_absolute_ms`
变成"钉了但不生效"（N-5）。9 条变异（M1–M8 + M9）证明的是"经由 `src.thr` 的阈值都会翻面"，
它**结构上无法**发现"根本没从 `src.thr` 取的阈值"——这正是 B-1/B-2 能长期存活的原因。D4 的替换不等价。

---

## 8. V-F 交付卫生 — **PASS**

```
$ find /private/tmp/r84-construction/wt -name '__pycache__' -o -name '*.pyc' | wc -l
0
$ cd /private/tmp/r84-construction/wt && git status --porcelain
（只有本次新增的 verify-checker/，见 §10）
```

冻结件在全部验证前后各算一次，57 个文件**逐行相同**（`diff` 无输出）：

```
criteria.json                    424aded18d4dfd82ba57b142d17525c6dc776e6092871276f4c35356d60e75df
freeze.json                      67dc75c4e3ea5eeea723b302bef13af2f194a79a3a8feb54c2359aafe239e12a
FREEZE.md                        0538a89175bdb7947ff999acad26d888a0899d67858c4e439029b11d3b737be4
r84-criteria-delta.md            b92cc3f7d5948e2f9062ffa3cbb5b14ad39d0b75d6f69911481f9b0e6c5c0bec
v6-changelog.md                  4a67b7e11e783135222210bc62da16bb00a40668662f06d858f27047b2bf8139
v6-changelog-corrigendum.md      a20145d94e224c3d879ff1f2d6f748fa9cd796d1be764e666ebe3fd6612e958d
verify-v6/**（51 个文件）          见 out/frozen-before.sha256 / out/frozen-after.sha256
```

`checks/` 五个文件验证后哈希亦未变。全部注入都在 `/private/tmp/r84-verify-checker/` 的副本上完成。

---

## 9. V-G 复跑 executor 自测 — **PASS**

| 模式 | 退出码 | PASS 数 | 失败 |
|---|---:|---:|---|
| `--self-test` | 0 | 13（T1, T2, T2b, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12） | 0 |
| `--crosscheck` | 0 | 4（X1, X2, X3, X4） | 0 |
| `--self-check-mutation` | 0 | 9（M1–M8, M9） | 0 |

三组均可复现。`--legacy-r83` 退出码 0、`VERDICT: FAIL`（R83 自身判决被正确复现：
soak `soak_F_r1`=0.8913 < 0.90、concurrency_x1 `x1_qps_r1`=0.8302 < 0.90、B1 r2 tm10 1.0944 点估计过、
CI 上界 1.3255 > 1.20 → NOT_PROVEN）。

---

## 10. 复现方式

```bash
# 基线副本（不动 worktree）
mkdir -p /private/tmp/r84-verify-checker && cp -a <evidence-dir>/{checks,criteria.json,freeze.json,\
  FREEZE.md,r84-criteria-delta.md,v6-changelog*.md,make_r84_criteria.py} /private/tmp/r84-verify-checker/base/

PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/independent_recompute.py <r83-evidence-dir>
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_fixture.py /private/tmp/r84-verify-checker/fix/base
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/inject_matrix.py all
```

所有命令一律 `PYTHONDONTWRITEBYTECODE=1 python3 -B`。

`out/V-B-matrix.json` 是上面 22 次注入的机器可读汇总（`tag` / `injection` / `exit` / `picked` 翻红项 /
`changed` 全量差异 / `stderr_tail`）。逐次原始输出见 `out/V-B-i*.txt`、`out/V-B-ix*.txt`。
`out/frozen-before.sha256` 与 `out/frozen-after.sha256` 内容相同（同一份 57 个冻结文件的清单，
验证前后各生成一次），这正是"冻结件未变"的证据。

---

## 11. 未闭合项

1. B-1 / B-2 我证明的是"门前置的数值条款未实现"，没有遍历全部 6 个硬门的每一条子条款去比对
   （`concurrency_x1`、`non_inferiority_h1`、`soak`、`retention` 逐条核对过并判为完整或等价）。
2. G6 缺的 6 项（N-2）我按 delta :1288 的字面清单判定"未实现"，没有构造 LEDGER.jsonl 夹具去验证
   "若实现应当抓住什么"。
3. 合成夹具的时长都是常量，只用于让各检查 ID 有 PASS 基线并隔离单点注入；它**不是**性能证据，
   也不代表真实腿的形状（真实腿的 raw 行数、`response_bytes`、`query_ms` 都更复杂）。
4. `ix2`（伪造腿戳）与冻结 `rule_3a` 的"五条恒定"一致，属冻结文本的弱钉；是否要把腿戳绑到真实
   criteria sha 属于判据变更，不在本轮范围。
5. 未对 `second_impl.py`（113 行）做独立的功能审计，只在 `--crosscheck` 的 4 项里看它被调用并通过。
