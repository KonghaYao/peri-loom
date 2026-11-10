# r84 performance-only checker — 修复后独立复验（第二轮）

OVERALL: PARTIAL

**结论先行**：上一轮两条阻断缺陷 **B-1（F1/L1 的 cluster-bootstrap CI 上界门）** 与
**B-2（W1 总耗时比门）** 已经真正修复——我用自己构造的 campaign 产物独立复现了两个方向、
三个 F1/L1 场景、以及两侧取等边界，**没有任何合规 tm10 / 合规平台侧比可以掩盖超限 CI / 超限总耗时比**。
八项非阻断缺陷 N-1…N-8 也全部落地。判 **PARTIAL** 而非 PASS 的原因不是这两条阻断，而是复验中新发现的
**四处实现缺口**（均不削弱判定正确性，但会妨碍真实 r84 campaign 被认证），详见 §6。

- 被测 worktree：`/private/tmp/r84-construction/wt`，分支 `round/r84-construction`，HEAD `1f7ac12b`
- 被测目录 `$D = docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`
- 本次产出只写 `$D/verify-checker2/**`；`$D/checks/**`、`$D/verify-checker/**`、`$D/verify-v6/**`
  与 7 个冻结件**零改动**（哈希前后比对见 §8）
- 全部注入都在 `/private/tmp/r84v2/**` 的**副本**上执行

---

## 1. 方法

不做「跑执行者夹具 → 看 PASS」这种自证。步骤：

1. 读 `check.py` 的判定路径，列出每个门的**实际取值来源**；再从 `criteria.json` 取冻结字面。
2. **自写 84 腿 campaign 生成器**（`scripts/mkcamp.py`，不 import 被测模块），腿布局/样本量/LEDGER/
   `perf-results.json`/Gate 0-X1 全部按 `check.py` 与冻结文本的要求独立实现，数值自选。
   先得到 **control：六门全 PASS、`VERDICT: PASS`**，再对 control 做**单变量变异**。
3. 边界用**数据侧**构造（能精确命中 1.2000 / 1.1500），而不是只靠改阈值。
4. 阈值来源另做**改值翻转**实验（改副本里的 `thresholds.json`，看门标签是否翻转）。
5. 回归套件、R83 十数字、A01–A24、22 项篡改注入全部实跑并留存原始输出。

环境：Python 3.14.7，`PYTHONDONTWRITEBYTECODE=1 python3 -B`，无 numpy/pytest，全部只用标准库。

---

## 2. 阻断项（上一轮判 FAIL 的两条）

| 编号 | 上一轮缺陷 | 本轮独立复现 | 判定 |
|---|---|---|---|
| B-1 | `non_inferiority_latency` 不检查 F1 json / F1 pb / L1 的 CI 上界（`f1_l1_ci_upper` 0 次引用） | 三个场景各自单点注入「tm10 合规 + ciUp 1.575」→ 门 `NOT_PROVEN`，整体 `NOT_PROVEN(NP-EFFICACY)`；反向单边（tm10 1.15、ciUp 1.15）→ `FAIL`；边界 1.2000 → `PASS`、1.2007 → `NOT_PROVEN` | **已修复** |
| B-2 | `write_w1` 不检查总耗时比（`w1_total_ratio` 0 次出现） | 平台侧 1.05 + 总耗时比 2.00 → `write_w1=FAIL`，消息 `W1 total 2.0000 > 1.15`；总耗时比 1.15 → `PASS`、1.1507 → `FAIL`；反向（平台 1.35 + 总比 1.05）→ `FAIL` 平台条款 | **已修复** |

### 2.1 B-1 复现（`out/case-summary.txt`，逐例原文见 `out/case-*.txt`）

control 与四个变异（其余一切不变，只有 F1/L1 的 F 臂一条腿的样本分布不同）：

| 变异 | 场景 | tm10 比 | CI 上界 | 门标签 | 整体 verdict |
|---|---|---:|---:|---|---|
| `clean` | 全部 | 1.0500 | 1.0500 | PASS | `PASS` |
| `f1ci-json` | F1 json r1 | **1.0500** | **1.5750** | NOT_PROVEN | `NOT_PROVEN(NP-EFFICACY)` |
| `f1ci-pb` | F1 pb r1 | **1.0500** | **1.5750** | NOT_PROVEN | `NOT_PROVEN(NP-EFFICACY)` |
| `f1ci-l1` | L1 r1 | **1.0500** | **1.5750** | NOT_PROVEN | `NOT_PROVEN(NP-EFFICACY)` |
| `f1tm10` | F1 json r1 | **1.1500** | 1.1500 | FAIL | `FAIL` |
| `f1ci-eq` | F1 json r1 | 1.0500 | **1.2000** | PASS | `PASS` |
| `f1ci-eps` | F1 json r1 | 1.0500 | **1.2007** | NOT_PROVEN | `NOT_PROVEN(NP-EFFICACY)` |

构造方式（为什么不靠夹具）：`tm10` 剔除合并池两端的 10%。F1/L1 每臂每轮 2 腿 × 125 样本 = 250，
剔除 25/端。把**一条 F 腿的 20 个样本**抬到 80.5 ms（20 < 25，点估计时被**完全剔除**，`tm10` 仍 10.5 ms），
而 leg-cluster bootstrap 重采样到该腿**两次**时池里出现 40 个高值、15 个存活 → 该分支 `tm10`=15.75。
两者按 3:1 混合，97.5 百分位落在 1.575。**这正是 B-1 那类输入的形态：点估计达标、尾部不可信。**
若修复前，此输入会直接 PASS。

三个场景**逐个**单独注入都能单独 withhold PASS（互不依赖，不是"查一个算数"）。

### 2.2 B-1 的引用位置与取值路径

| 位置 | 作用 |
|---|---|
| `checks/check.py:2829` `def f1_l1_round_verdict(rec, thr)` | 唯一权威规则实现（`rule_f1_l1`） |
| `checks/check.py:2838` `if rec["tm10_ci_up"] > thr["f1_l1_ci_upper"]: unmet.add(NP_EFFICACY)` | **判定点** |
| `checks/check.py:3191` | 证据行打印 `ciUp=…(ci<=…)` |
| `checks/check.py:3597` | `--threshold-liveness` L21 探针 |
| 取值 | `src.thr` ← `Sources.__init__` 读 `checks/thresholds.json` 的 `thresholds` 对象；该文件被 G1.2（sha256 pin）、G1.7（**逐条比对 criteria 行字面**）、G1.8（附录 C 字面块）、G1.10（块 sha256）四方钉住 |

来源核实：`git show 43fe128d:…/check.py | grep -c f1_l1_ci_upper` = **0**；当前 HEAD = **3**。

### 2.3 取等侧依据（冻结原文）

- `criteria.json:1750`：`"rule_f1_l1": "trimmed_mean(F)/trimmed_mean(C) <= 1.10 且 cluster-bootstrap 95% CI 上界 <= 1.20"` → **闭区间，等号在 PASS 侧**
- `criteria.json:2412`：`"f1_l1_ci_upper": 1.2`
- `criteria.json:1744-1746`：`rule_dispatch` 把 `F1 json-pipeline` / `F1 protobuf-pipeline` / `L1.list-20` 三条都映射到 `rule_f1_l1`；`:1740` 要求「逐轮逐场景都必须满足」
- 实测：`ciUp=1.2000 → PASS`、`ciUp=1.2007 → NOT_PROVEN`，与 `>` 语义一致（若写成 `>=` 会把 1.2000 判非 PASS）

### 2.4 B-2 复现

| 变异 | 平台侧比 | 总耗时比 | `write_w1` | 整体 |
|---|---:|---:|---|---|
| `clean` | 1.0500 | 1.0500 | PASS | `PASS` |
| `w1total` | **1.0500** | **2.0000** | **FAIL** | `FAIL` |
| `w1eq` | 1.0500 | **1.1500** | PASS | `PASS` |
| `w1eps` | 1.0500 | **1.1507** | FAIL | `FAIL` |
| `w1plat` | **1.3500** | 1.0500 | FAIL | `FAIL` |

- `w1total` 的门证据原文：`W1 r1 W1 total 2.0000 > 1.15; W1 r2 W1 total 2.0000 > 1.15`
- `w1eq` 的门证据原文：`W1 r1 platform=1.0500 ciUp=1.0500 (<=1.30) total=1.1500 (<=1.15) [sum ratio 1.1500]`
- 构造方式：`duration_ms` 用于总比、`duration_ms − query_ms` 用于平台侧比，因此把 F 臂
  `duration=30.0 / query=24.75` 即可「平台侧 1.05、总比 2.00」，**平台侧合规无法掩盖总比超限**。

### 2.5 B-2 的引用位置与取等侧

| 位置 | 作用 |
|---|---|
| `checks/check.py:2843` `def w1_round_verdict(platform_ratio, platform_ci_up, total_ratio, thr)` | 唯一权威规则实现 |
| `checks/check.py:2848-2849` `if total_ratio > thr["w1_total_ratio"]: fails.append("W1 total …")` | **判定点** |
| `checks/check.py:3290 / 3296` | 证据行 |
| `checks/check.py:3610` | liveness L26 |

- `criteria.json:1932`：`"rule": "平台侧耗时对比…≤ 1.10 且 CI 上界 ≤ 1.30；总耗时比 ≤ 1.15（点估计）"`
- `criteria.json:2417`：`"w1_total_ratio": 1.15`
- 取等侧：`≤` → 1.1500 PASS（实测）、1.1507 FAIL（实测）
- 来源核实：`43fe128d` 中 `w1_total_ratio` **0** 次出现，当前 **5** 次

---

## 3. 阈值来源审计（A03 反自证 + D4）

### 3.1 手工改值 → 判定翻转（`out/threshold-flip.txt`，7/7 翻转）

| 阈值 | 改值 | 门 | before → after |
|---|---|---|---|
| `f1_l1_ci_upper` | 1.2 → 1.6 | non_inferiority_latency | NOT_PROVEN → **PASS** |
| `w1_total_ratio` | 1.15 → 2.5 | write_w1 | FAIL → **PASS** |
| `x1_throughput_floor` | 0.9 → 1.1 | concurrency_x1 | PASS → **FAIL** |
| `retention_floor` | 0.9 → 0.99 | retention | PASS → **FAIL** |
| `b1_tail_absolute_ms` | 4.0 → 7.0 | non_inferiority_latency | FAIL → **PASS** |
| `soak_decay_floor` | 0.9 → 1.05 | soak | PASS → **FAIL** |
| `x1_ci_lower` | 0.8 → 1.1 | concurrency_x1 | PASS → **NOT_PROVEN** |

`out/case-b1tailf.txt` 给出 N-5 的干净用例：F 臂每腿 5 个 6.0 ms 样本（合并 20/240 = +8.33pp），
`tail_abs=4.0 → FAIL`（`tail+=8.33pp p<0.05`，且 `tm10`/`cipUp` 均不动 → 尾条款是唯一驱动），
`tail_abs=7.0 → PASS`。

### 3.2 是否还有硬编码绕过 thresholds

对整个判定路径扫描后，剩余数字字面量只有三类，**都不构成绕过**：

1. **冻结公式常量**：`check.py:1141/2997` 的 `v > 4.0 * p50` —— `criteria.json:1826` 的
   `slow_rate(leg)=#{duration_ns > 4*p50(leg)}/3200` 是**统计量定义**，不是门槛；thresholds.json 的 40 项里没有该项。
   `retention_ok` 的 `a_c < 0.05` 与 `F <= C+0.01` 逐字来自 `performance.retention.absolute_caps_rule`。
2. **legacy R83 回放常量**（`check.py:2503-2508` 的 0.90/1.10/1.20）：只用于 `--legacy-r83`，
   复现 R83 自己在 R83 阈值下的判决，不进 r84 判定；R83 criteria 确实含这三个数。
3. **变异/自检探针的输入值**（`M1…M10`、`L01…L38`、`T*`）：是探针参数与期望，不是判定。

**未发现** 1.10/1.20/1.15/4.0/0.90/1.30 一类数值残留在 r84 门的判定路径上。

### 3.3 `--threshold-liveness` 真实性

- 38 条 L 检查 + L99 全 PASS（`out/regression-self-all.txt`）。
- **不自证**：探针输入是与 pin 无关的固定值（如 `R=0.87`、`tm10_ci_up=1.25`），改后值也是固定值；
  同时要求 `before == want_before` 且 `after == want_after` 且 `before != after`。把新值设成 pin 自身会
  直接失败（`before == after`）。
- **L99 负向对照**：在副本里加一个第 41 个阈值 `fake_unused_pin` → `FAIL L99 1 threshold(s) not exercised`，
  exit 1。所以「既不翻转也不豁免」确实被抓。
- **两个豁免有冻结文字依据**：
  - `x1_p95_hard_fail` ← `concurrency_x1.p95_clause.hard_fail_redundant`：「> 1.30 亦 FAIL，但被 1.10 蕴含，保留为显式冗余」
  - `b1_p50_hard_fail` ← `rule_b1.FAIL_cond.B1-F5`：「任一轮 p50 比 > 1.30（显式冗余，已被 B1-F2 蕴含）」
  两者在代码里确实**没有任何读取点**（只有豁免文本），与"显式冗余"一致。

---

## 4. 篡改矩阵（22 项注入，21 caught / 1 missed）

基线：自建 84 腿 control，`VERDICT: PASS`，六门全 PASS；未在 git worktree 内，故 G6.10–G6.13 = NOT_PROVEN。
判定口径：与基线相比**新增任何非 PASS 检查行**即算 caught。

| # | 注入 | 触发 ID | 结果 |
|---|---|---|---|
| 1 | `criteria.json` `b1_tm10_ceiling` 1.1→1.25 | A03, G1.1, G1.2b, G1.3, G1.6, G1.7, G1.9, G1.11 | caught |
| 2a | `thresholds.x1_p95_ceiling`→1.12 | G1.2, G1.8, G1.10 | caught |
| 2b | 同上 + `entries[].value` 同步 | G1.2, G1.7, G1.8, G1.10 | caught |
| 3a | `thresholds.b1_samples_per_leg` 60→30 | G1.2, G1.8, G1.10, G2.3 | caught |
| 3b | `rule_b1.legs_per_arm_per_round` 4→2 **并重钉** criteria/freeze/thresholds/pins 的全部哈希 | **G1.6**, G1.9, G1.7, G2.1, G2.2, G2.3, G2.8, G2.12 | caught |
| 4 | `check-pins.criteria.sha256`→0×64 | G1.1 | caught |
| 5 | `criteria.json` 追加空行（合法 JSON，6841→6842 行） | G1.1, G1.2b, G1.3, G1.9, G1.11 | caught |
| 6a | 删一条 B1 腿 | G2.8, G2.9, G2.11, G2.12, G6.8 | caught |
| 6b | 复制一条腿目录 | G2.8, G2.9, G2.11, G2.12, G6.8 | caught |
| 6c | `leg_index` 3→9（不连续） | G2.11 | caught |
| **7** | **改腿内 `summary.json` 的 `tm10` 10.5→1.0** | **无** | **missed** |
| 7b | 改 `perf-results.json` 的 `F_over_C_tm10`→1.0 | G3.7 | caught |
| 8a | 注入 502 `outcome_unknown` 记录 | G5.1（G2.10/G6.8 连带） | caught |
| 8b | 打断审计链（head≠tail + gaps） | G5.2 | caught |
| 8c | 3 条腿 seats 泄漏 | G5.3 | caught |
| 9 | 一条 `raw.jsonl` mtime 回拨到 2023 | G6.5 | caught |
| 10 | `criteria` 的 `non_inferiority_latency.status`→`REPORT_ONLY` | G1.1/G1.9…（先被哈希挡住） | caught |
| 10b | `perf-results.json` 的该 gate →`REPORT_ONLY`（不动 criteria） | **G6.7** `demoted ['non_inferiority_latency']` | caught |
| 11 | 双改：criteria + thresholds + entries + `criteria_line_text` 一起→1.25 | A03, G1.1, G1.2, G1.2b, G1.3, G1.6, G1.7, G1.8, G1.9, G1.10, G1.11 | caught |
| x1 | 篡改**规范**来源 `soak/summary.json` 的 `blocks[].requests`×2 | G3.8 | caught |
| x3 | `meta.json.arm` C→F 而 `leg.txt` 仍 C | **G2.13** | caught |
| n3 | L1 一条 C 腿**两文件同时**改成 arm A 并重编号 | **G2.12** | caught |

- **第 7 项仍 missed**：`legs/*/summary.json` 的 `tm10` 不承担任何规范作用（delta :1425 明确 B1/X1L
  只有 `summary.json` 且不适用块计数；`rule_2a_scope` 把该文件列为可含任意数字的白名单）。
  **规范声明值由 7b 覆盖（G3.7 caught）。** 判：**不阻断**，但按字面记 missed（与上一轮同）。
- 3b 的意义：把**所有哈希钉**都重钉之后，`G1.1/G1.2b/G1.3` 确实转 PASS，但 **G1.6（delta 26 op 重放）**
  仍 FAIL —— 内容级检查是哈希之外的第二道防线。
- 10 与 10b 分开：改 criteria 会先被 G1 哈希挡；只改声明件的 gate 状态才由 G6.7 抓。

---

## 5. N-1 … N-8 逐项判定

| 项 | 声称 | 我的独立验证 | 判定 |
|---|---|---|---|
| N-1 | `frozen_files`/`appendix_c`/`freeze_json` 死配置 → G1.9/G1.10/G1.11 | 副本内：① `v6-changelog.md` 追加一行 → `FAIL G1.9` 并报 `8bcaf75b/246/23414 != 4a67b7e1/244/23383`；② delta 末尾追加一行（fenced 块不变）→ `G1.9` + `G1.10 'delta sha256 != pin'`；③ `freeze.json` 改 `frozen_before_any_r84_leg` → `G1.11` 报字段级差异；④ 只重排 `freeze.json` 空白（语义不变）→ 仍 `G1.11 FAIL`（文件 sha）；⑤ 原样 → 三条全 PASS，**不误报** | **已修** |
| N-2 | G6 补 6 项 + 登记 U-1…U-7 | 真实临时 git 仓库（`out/g6-git-fixture.txt`）：**pristine 全 PASS**（76 腿逐腿 commit）；窗口推错 → `G6.10 FAIL`（`committer time … not in [end_utc, next start_utc)`）；消息 round 写错 → `G6.11 FAIL`（`message fields disagree with meta.json`）；`criteria_commit` 换成孤儿提交 → `G6.12 FAIL`（`is NOT an ancestor`）；`freeze_tag_object` 指向不存在对象 → `G6.13 NOT_PROVEN`，指向真实对象 → `G6.13 PASS`（`out/g6-tag-valid.txt`）。`G6.8` LEDGER `raw_sha256` 内容锚与 `G6.9` 单调性也被 6a/6b 与专项注入证实。U-1…U-7 在每次 campaign 运行都打印并写入 JSON | **已实现**（但见 §6.1 的冻结冲突） |
| N-3 | 每 arm 腿数 | `arm-swap`（两文件同时改 + 重编号）→ `G2.8/G2.9/G2.11/G2.13` 全 PASS，**只有 `G2.12` 抓到**（`L1 r1 arm C: 1 legs != 2` + `illegal arm 'A'`），整体 `NOT_PROVEN(NP-VOID)`。B1 用 `rule_b1.legs_per_arm_per_round=4`（`G2.3` 明示 `legs_order_round1` 的 4 元素只是 interleave pattern）；负向对照「每 cell 只留 2 条」→ `G2.12` 报 `2 legs != 4`。X1S 由 `G2.14` 钉 `lpr=4 / legs_total=16` | **已修** |
| N-4 | `leg.txt` 与 `meta.json` arm 矛盾 | `legtxt-arm` → `FAIL G2.13 "l1-json-r1-01-c arm: leg.txt='F' != meta.json='C'"`；缺一侧/空值也算矛盾 | **已修** |
| N-5 | `b1_tail_absolute_ms` 硬编码 4.0 | 现由 `check.py:1097` 读 `thr["b1_tail_absolute_ms"]`；`grep -c` 在 `43fe128d` 中 **0** 次、当前 **3** 次；数据侧 4.0→FAIL / 7.0→PASS | **已修** |
| N-6 | Gate 0-X1 三数值判据未求值、`_instrument_limited` 只看目录 | 三条各自单点越界 → 分别 `repeat |ln|=0.4055 > 0.10`、`run1 slow_rate 0.3600 > 0.35`、`block_gap_seconds 6.000 > 5.0`，并把 `concurrency_x1` 与 `soak` 同时推成 `NOT_PROVEN(NP-INSTRUMENT)`；删 run1 的 `summary.json` → `NP-INSTRUMENT`（不是静默 PASS） | **已修**（小瑕疵见 §6.4） |
| N-7 | 两臂 slow=0 时 ZeroDivisionError | `zero-slow`（全场景无慢请求）→ `slow_rate_ratio=1.0` 并打印 `0/0 … ratio defined as 1.0`，`PASS`，无 traceback；`C=0,F>0` 走 `+inf` 仍由三带阶梯决定 | **已修** |
| N-8 | legacy 输出 item id；缺腿退出码 0 | `--legacy-r83` 输出 `G7.0/G7.1…G7.10/G7.c16/G7.verdict`；`--legs /nonexistent` → `STATUS: NO_LEGS` + **exit 3** | **已修**（退出码语义不一致见 §6.2） |

---

## 6. 新增风险与复验中新发现的缺口

### 6.1 冻结文本自身冲突：`rule_8` 只允许 `arm=[CF]`，但 F1 有 A 臂 → **真实 campaign 必然 G6.11/G6.10 FAIL**

- 冻结 `criteria.json:2374` / delta :1014：`^r84-leg: leg_id=… arm=(?P<arm>[CF]) round=…`
- 冻结 `performance.scenarios[0]/[1]`（F1 json / F1 pb）：`arms: ["A","C","F"]`，
  `legs_order_round1/2` 各 6 条 → 每个协议 **4 条 A 腿**，两个协议共 **8 条**。
- 实测（`out/` 之外的原始日志 `/private/tmp/r84v2/gitout/g6-pristine.log`）：消息按 `meta.json` 如实写
  `arm=A` 时，`G6.11` 报 `f1-json-r1-01-a: no commit message matches the r84-leg regex`，
  连带 `G6.10` 报 `no commit found`；只有 A 腿失败。
- 后果：**一个完全忠实执行的 r84 campaign 无法让 G6.11 通过**，而 G6 FAIL 按冻结映射
  （delta「G1–G7 失败时的判决映射」）⇒ 该腿 void ⇒ `NP-VOID` ⇒ `MERGE_ALLOWED: false`。
  即 checker 忠实实现了一个**自相矛盾的冻结文本**，其净效果是「真实 campaign 永远不可合入」。
- 性质：**过严**（不会把有回归的 campaign 判通过），因此不削弱判定正确性；但这是交付 blocker 级的
  **冻结件缺陷**，必须在开跑前由 owner 裁决（改 `rule_8` 的 `[CF]→[ACF]`，或规定 A 腿用另一种消息格式）。
  checker 侧不要为了"能跑通"而放宽正则——那会变成实质放宽。

### 6.2 `VERDICT: PASS` / `MERGE_ALLOWED: true` 与退出码、与 G6 不可评估并存

- 实测 control：`VERDICT: PASS`、`MERGE_ALLOWED: true`，但 **exit code = 1**。
  原因：`check.py:4363-4367` 要求 `label == "PASS" and all(status == "PASS")`，而 G6.10–G6.13 在此环境是
  `NOT_PROVEN`。
- 同一时刻 `report["merge_allowed"] = (perf_label[0] == "PASS")`（`check.py:3374`），**忽略**检查状态。
- 后果：①脚本按 exit code 读 → 认为失败；按 `merge_allowed` 读 → 认为可合入，两者矛盾；
  ②一份**完全没有 git 历史**（无 rule_8 commit、无 ancestry）的证据，仍会打印 `MERGE_ALLOWED: true`。
  按冻结 verdict_rules「NOT_PROVEN（…仪器不合格/采集缺失…）**r84 中一律不得合入**」，我倾向
  `merge_allowed` 应当在任何 G1/G2/G6 非 PASS 时为 false。
- 判：**非阻断**（不产生假 PASS，只影响可操作性/严格性），但应在正式 campaign 前修正二者之一并写明口径。

### 6.3 冻结要求「阈值清单本身失败 ⇒ checker 报错」未实现

- 冻结映射表（delta §10，G1 行）：`若失败涉及 thresholds.json 本身 ⇒ 整个 campaign **checker 报错**（不得输出任何标签）`。
- 实测：改 `thresholds.json` 后 checker 仍输出全部标签，只把 G1.2/G1.7/G1.8 判 FAIL，最终
  `VERDICT: NOT_PROVEN(NP-VOID)`（`out/threshold-flip.txt`）。**永远不会误判 PASS**，
  但与"报错、不输出标签"的字面不符。
- 判：**非阻断**（更保守的方向相反：它没有放宽），记为文本偏离，建议后续对齐（`raise CheckerError` 或 exit 2）。

### 6.4 其他小瑕疵

- `gate0-gap` 的问题文本重复一次（`_gate0_run` 内先调 `gate0_bounds`，`gate0_x1` 再调一次），仅可读性。
- `--json-out` 落在证据目录内被拒绝的行为（新风险 ③）**不妨碍** campaign 落盘：
  `out/jsonout-run.txt` 用 `/private/tmp/<rundir>/report.json` 正常写出 19,590 B；
  `/tmp/...`（软链到 `/private/tmp`）也正常；拒绝发生在**分析完成之后**（先打印全部结果再 `SystemExit`），
  且把退出码变成 1（与「campaign FAIL」同码）——对脚本是个小陷阱，建议拒绝行为发生在参数解析期。

### 6.5 对执行者自报偏差的裁决（新增风险 1–4）

| # | 偏差 | 裁决 |
|---|---|---|
| ① | B1 `p50_ci_up` 改为独立 median cluster-bootstrap | **可接受**。冻结 `statistics_v84.ci_method` 只规定「按腿有放回、2000 次、2.5/97.5、按该门聚合规则重算」，未要求各统计量共用同一 RNG 流；`rule_b1(b)` 说的是「p50 …**其** CI 上界」。**不改变 R83 钉值**：R83 的 10 个数里没有 p50 CI（G7.9 是 tm10 点估计、G7.10 是 tm10 CI），实测 10/10 MATCH |
| ② | G1/G2/G6 的 FAIL 映射为 `NOT_PROVEN(NP-VOID)` | **合规**。delta「G1–G7 失败时的判决映射」逐字：「G1/G6/G7b ⇒ 该腿 void（V12）→ 重跑 → 耗尽 ⇒ NP-VOID」「G2 ⇒ V11 → 耗尽 ⇒ NP-VOID」。不是"降级"，是照抄。注意它确实把结构性 FAIL 变成**更弱**的标签（NP 而非 FAIL），二者都不可合入，安全影响为零 |
| ③ | `--json-out` 拒绝写入证据目录 | **不妨碍**正式 campaign（见 §6.4），可用性措辞建议改进 |
| ④ | `G6.13` 非 `absent` 分支未自测 | **现已由我覆盖**：真实对象 → PASS；不存在对象 → `NOT_PROVEN`（`out/g6-tag-valid.txt`）。实现正确 |

---

## 7. 回归（全部复跑）

| 项 | 命令 | 结果 |
|---|---|---|
| self-test + crosscheck + mutation + liveness | `check.py --self-test --crosscheck --self-check-mutation --threshold-liveness` | **76 PASS / 0 FAIL**，`VERDICT: PASS`，exit 0（`out/regression-self-all.txt`） |
| legacy R83 十数字 | `check.py --legacy-r83 --r83-root /private/tmp/r83-construction/wt` | **10/10 MATCH**：0.867538(0.8675) / 0.891293(0.8913) / 0.912352(0.9124) / 0.904830(0.9048) / 0.830189(0.8302) / 1.500000(1.5000) / 0.757254(0.7573) / 0.687731(0.6877) / 1.094390(1.0944) / 1.325507(1.3255)，全部 delta ≤ 5e-5；`G7.c16` 1134.22 == expected；`G7.verdict` 复现 R83 FAIL（`out/legacy-r83.txt`） |
| A01–A24 | 同上 static 段 | **24/24 PASS**；块 sha `9ddb3862293057e7…b2cdc633c8` == pin（G1.10），26 ops / 24 assertions；`__builtins__={}`（`check.py:2547`），`thr` 绑 `_Unusable()`（任何访问即抛），`THRESHOLDS_JSON` 绑**附录 C 字面**而非合并树 |
| 合成 84 腿 campaign | 自建 control | 六门全 PASS，`VERDICT: PASS`（`out/case-clean.txt`） |
| `--legs /nonexistent` | | `STATUS: NO_LEGS`，exit **3** |

---

## 8. 交付卫生

- 7 个冻结件：`criteria.json` `424aded1…`、`r84-criteria-delta.md` `b92cc3f7…`、`v6-changelog.md` `4a67b7e1…`、
  `v6-changelog-corrigendum.md` `a20145d9…`、`freeze.json` `67dc75c4…`、`make_r84_criteria.py` `c03049d2…`、
  `FREEZE.md` `0538a891…` —— **验证前后逐字节一致**（`out/frozen-before.txt` / `out/frozen-after.txt`）
- `verify-checker/**` 与 `verify-v6/**`：104 个文件前后哈希一致（`out/verifier-dirs-*.txt`）
- `checks/`：`thresholds.json` `1613697c…`、`check-pins.json` `79a45f3b…`、`second_impl.py` `4160cd33…`
  均与"修复前"哈希相同；仅 `check.py` `9b866013…`、`README.md`、`FIX-REPORT.md`、`fixtures/*` 变化
  （与执行者自报一致）
- 工作区无 `__pycache__` / `*.pyc`；`git status --porcelain` 仅
  `?? …/verify-checker2/`；未 `git add -f`、未 amend、未 push
- 本报告目录清单见 `MANIFEST.sha256`（`shasum -a 256 -c MANIFEST.sha256` 全 OK）

---

## 9. 未闭合项

1. **冻结 `rule_8` 与 F1 A 臂冲突**（§6.1）——需要 owner 裁决；不解决则真实 r84 campaign 无法合入。
2. `merge_allowed` 与 exit code 的口径不一致（§6.2）；建议任一为准并写进 README。
3. 「thresholds.json 失败 ⇒ checker 报错」未实现（§6.3）。
4. 第 7 项篡改（腿内 `summary.json.tm10`）仍 missed；按冻结文本该文件非规范来源，不阻断。
5. 我的 control campaign 的 `gate_sample_set` 等声明字段是自定义值（合成夹具），只用于逻辑验证，
   **不是性能证据**；真实 campaign 仍需按 §10.1 schema 由 `r84_campaign.py` 产出。
6. 本复验只覆盖"checker 对产物"的判定逻辑；不覆盖 `r84_campaign.py`（尚不存在）的采集正确性。
