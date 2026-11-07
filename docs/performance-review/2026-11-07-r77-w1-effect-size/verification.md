# R77 W1 效应量战役 — 独立验证报告

- 验证者角色：独立复核（只读，不改仓库、不跑性能腿、不启停容器）
- 被验证对象：分支 `perf/r77-w1-effect-size`，HEAD `1ee118e582ed2b1daa7fe9a37462bba66c17a205`
- 证据树：`docs/performance-review/2026-11-07-r77-w1-effect-size/`
- 复核工作目录：`/private/tmp/peri-r77-verify/`（`check_legs.py`、`boot.py`、`legs_summary.json`；全部结论可由这些脚本从原始 `legs/**/raw.jsonl` 重算）
- 验证时间：2026-11-06（会话日期），仓库实际记录时间为 2026-11-07

---

## 一、总判定

**PASS**

冻结判据下 `R = 1.00386263 ≤ 1.10` 且 `R0 = 1.01845680 ∈ [0.90, 1.10]`，二者均由我从 120 条腿的原始逐样本时延独立重算得到，与执行者数值一致到报出精度（差异 < 1e-5）。120 条腿的有效性由我按冻结 `leg_validity.invalid_if_any` 逐条重判，0 条违规；块序由冻结生成器与端口序列双向独立确认；产品代码零改动。

同时记录 8 项非阻断偏离（Gate 0 预期值口径缺陷、冻结后支持脚本修复、报告中的一处序号错误等），以及 4 项无法从证据判断的声明。其中 Gate 0 的偏离我判「偏离但可接受」，理由见 §2.2 —— 这是本报告唯一需要独立裁断、且协调者裁决不能替代的项。

---

## 二、逐项结果

### 1. Git 与范围完整性 — 结论：通过

**命令与实际输出**

```
$ git status --short --branch
## perf/r77-w1-effect-size
?? docs/performance-review/2026-11-06-p0-recovery-verification/     ← 11-06 19:45 的既有未跟踪目录，早于 R77，非本轮产物

$ git log -1 --format='%H %cI %s'
1ee118e582ed2b1daa7fe9a37462bba66c17a205 2026-11-07T23:57:48+08:00 perf(r77)：W1 120 腿战役结果与判定（PASS）

$ git log --oneline --reverse 82e3954..HEAD | wc -l
18        （dfbbe5b … 1ee118e，全部为 docs/performance-review/2026-11-07-r77-w1-effect-size/ 内文件或脚本）

$ git diff --stat 82e3954..HEAD -- prototypes scripts
（空）

$ git diff --name-only 82e3954..HEAD | grep -v "docs/performance-review/2026-11-07-r77-w1-effect-size/"
（空）
$ git diff --name-only 82e3954..HEAD | wc -l
4538      （全部在 R77 证据目录内）

$ git diff --stat dfbbe5b..HEAD -- <criteria.json> <protocol.md> <r77-block-order.json>
（空）

$ shasum -a 256 criteria.json protocol.md r77-block-order.json
f2cbf7419aa7bb44263baa0d5840a74a201890f2e2e2898ac927641a25fc2ae0  criteria.json
b631e6d5891256d7c7419c62c8bf3a404c5708497ee0316bae95822e74828929  protocol.md
d1bdb3826bcb5085f69fbdb084309d2c28a759281d0fb0134569fa5bd251719f  r77-block-order.json
```

- 三份冻结文件 SHA-256 与任务书/`freeze.txt`/`verdict.json` 完全一致；冻结提交之后零改动。
- `git reflog show perf/r77-w1-effect-size`：18 条，全部为 `commit:`，从 `82e3954 branch: Created from main` 起，**无 `commit --amend`、无 `reset`**。
- `git tag --contains HEAD` 与 `git tag --contains 82e3954` 均为空 → 未动任何 tag。
- `git branch -r | grep -i 'r77\|r75-session'` 为空 → 本轮分支与候选分支都未 push（`origin/main` 落后于本地 `main` 是既有状态，与本轮无关）。
- 越界改动检查：4538 个路径全部在证据目录内，**产品代码（`prototypes/`）与仓库脚本（`scripts/`）零改动**。

**证据路径**：`git` 输出；`docs/performance-review/2026-11-07-r77-w1-effect-size/{criteria.json,protocol.md,r77-block-order.json,freeze.txt,freeze-addendum.txt,verdict.json}`

**Result: PASS**

---

### 2. 冻结时序与 Gate 0 裁决（独立判断项） — 结论：时序成立；Gate 0 判「偏离但可接受」

**2.1 时序（从原始时间戳独立核对，不采信文件文本）**

| 事件 | 时间（UTC） | 来源（原始证据） |
|---|---|---|
| 冻结提交 `dfbbe5b` | 14:32:23 | `git log -1 --format=%cI dfbbe5b` = `2026-11-07T22:32:23+08:00` |
| `leg_check.py` 修订 `ada0d53` | 14:33:40 | 同上 |
| Gate 0 三臂记录 `5b2f9e4` | 14:40:23 | 同上 |
| **裁决提交 `8933221`** | **14:43:27** | 同上 |
| 冻结 SHA 复核 `47fe4de` | 14:43:31 | 同上 |
| 支持脚本修复 `07feb44`/`71954df`/`c7daa1f` | 14:45:13 / 14:45:46 / 14:46:07 | 同上 |
| **首条 W1 腿开始** | **14:46:07**（块日志行）/ 14:46:22.996（harness `started_utc`） | `/private/tmp/r77/campaign-block01.log` 第 1 行；`legs/w1b01/w1b01-l1/harness-w1-json/summary.json` |
| 战役结束 | 15:21:39 | `campaign-blocks02-20.log` 末行；`legs/progress.json.updated_at_utc` |

裁决早于首条腿 **2 分 40 秒**；冻结提交早于首条腿 13 分 44 秒；`criteria.json` 的 `legs_at_freeze: 0` 与「冻结提交内不含 `legs/`」（`git show --stat dfbbe5b | grep -c legs/` = 0）一致。裁决文件 `gate0/coordinator-decision.md` 存在且完整（含「当时 W1 测量腿数：0」、三份冻结 SHA、事实、裁决、边界、以及裁决后首腿前的 SHA 复核段落）。

**2.2 Gate 0 判据符合性（我的独立判断）**

冻结文本：

```
gate0.shape = "W1 写语句形态：每条请求一个 json-pipeline [execute(INSERT INTO "w1_gate0" ...), close]，连发 20 个请求"
gate0.expected_validate_session = {"a": 20, "b": 0, "b0": 20}
gate0.failure_rule = "任一臂计数不符 => 停下并如实记录、解释；不得修改本判据、不得跳过 Gate 0 进入 A/B。"
```

实测（`gate0/{a,b,b0}/gate0-run/gate0.json`，我逐个读取）：`a.validate_session = 40`、`b = 0`（键缺失）、`b0 = 40`；三臂 `append_wal = 20`、`validate_lease = 1`、`status_counts {"200": 20}`、`rows_written_outcomes {"1/ok": 20}`、`dropped_events = 0`。

**结论：偏离（40/0/40 vs 冻结 20/0/20），但可接受，非阻断。** 理由：

1. **矛盾出在判据自身，不在执行**。`gate0.shape` 明写 W1 写形态；写语句路径在会话打开与提交/派发各做一次会话校验 → 20 请求 = 40 次是机制上的必然。冻结的 `expected_validate_session` 是 F1 读形态（每请求 1 次）的数字，被粘贴进了 W1 形态的 Gate 0。这是判据模板缺陷。
2. **`failure_rule` 要求的动作是「停下并如实记录、解释」**，硬性禁止只有两条：「不得修改本判据」「不得跳过 Gate 0 进入 A/B」。实际执行：Gate 0 完整跑完（未跳过）、判据三文件 SHA 全程未变（我复核过 `dfbbe5b..HEAD` 空 diff）、事实与解释写进 `gate0/README.md` 与裁决文件。
3. **实测形态比预期更强地支持机制**：若改动未生效，b 臂应为 40；实测 b=0，且同二进制加 `PERI_SESSION_VALIDATION_LOCAL=0` 精确回落到 40（= a）。不存在「机制失败但被解释掩盖」的读法。
4. **风险点如实记录**：裁决由协调者（与执行者同侧）在首腿前 2 分 40 秒作出，当时没有独立验证者签字；若采用「停下 = 本轮作废」的严格读法，120 腿将全部作废。我不采用该读法，理由是 §2.2 第 1 条（判据内部矛盾）与第 3 条（方向性检验通过且更严格），但我把它列为「需协调者确认口径」的遗留项（§四 D1）。

**Result: PASS（时序）；偏离但可接受（Gate 0）**

---

### 3. 块序与腿完整性 — 结论：通过（双向独立确认）

```
$ python3 scripts/r77_block_order.py --check r77-block-order.json
OK: legs=120 a=40 b=40 b0=40 sha256=d1bdb3826bcb5085f69fbdb084309d2c28a759281d0fb0134569fa5bd251719f
exit=0

# 我另做的两项独立核对（不依赖执行者的 --check）：
generator == frozen file: True
leg.txt arm/order vs 冻结 order 的差异: []     （逐条读 120 个 leg.txt）
ports strictly follow block/order: True         （实际端口序列 == 19600..19719 严格递增）
```

- 20 块 × 6 腿 = 120；每块恰为 `a/a/b/b/b0/b0` 各 2 条（我对 `r77-block-order.json` 逐块断言）。
- **端口单调性是一项独立证据**：`run_campaign_w1.sh` 按冻结文件顺序逐腿分配 `port = start_port + index - 1`，而磁盘上 120 条腿的实际端口严格等于 19600…19719，说明执行顺序与冻结块序一致，不是事后重排。
- `legs/progress.json`：`blocks_total=20`、`legs_valid=120`、`first_incomplete_block=null`、`retries=[]`、`void_attempts=[]`、20 块全部 `status=complete`；磁盘上 `legs/w1b01..w1b20` 共 120 个腿目录，与 `valid_legs` 一一对应。
- W1 主战役 **0 作废 0 重跑**；`leg-void-*` / `leg-retry-*` 只出现在回归门（`legs/reg/leg-void-reg-r1-a1-attempt1`、`legs/reg/leg-void-reg-r2-b1-attempt1` 各 1 条），与执行者陈述一致。

**Result: PASS**

---

### 4. 腿有效性（我从原始数据重判，不复用 `leg_check` 结论） — 结论：通过

我写的 `check_legs.py` 按冻结 `invalid_if_any` 十条逐条重判 120 条腿，**problems = 0**：

```
arms: {'a': 40, 'b': 40, 'b0': 40}
timed 样本全为 20: True    warmup 全为 1: True
scenario: {'W1.insert'}    protocol: {'json-pipeline'}
seats/permits/unknown 非零腿: []
stop_exit 非零: []
审计链 chain_ok 且 head==tail: 120/120
每腿审计记录数: 647（集合只有 {647}）
harness warnings 非空腿: 0
summary.metadata: 120/120 为 rounds=1 / warmup=1 / samples=20
```

逐条复核的关键字段：

| 检查项 | 结果 | 我用的证据 |
|---|---|---|
| timed = 20、`sample_index` 恰为 1..20 无重复/缺号 | 120/120 | 各腿 `harness-w1-json/raw.jsonl` |
| `status=200` 且 `outcome=ok` 且 `rows_written=1` | 2400/2400 timed | 同上 |
| `response_bytes ∈ [240,280]` | 实际取值 {249,250,251,252,253,260,261} | 同上 |
| 无 429/502/503/`outcome_unknown`/`session_moved`/`audit_unavailable` | 全 0（样本级、metrics 级、容器日志级三重核对） | `metrics-after.json` 的 `rejection_reasons_total`（120 腿全空）、`errors_total`（全空）、`container.txt` 关键词扫描（0 命中） |
| fixture `complete=true` 且 4 项检查全 OK | 120/120 | `harness-w1-json/summary.json` |
| 结束 `session_seats=0`、`active_permits=0`、`unknown_held_permits=0` | 120/120 | `metrics-after.json` |
| 审计链 `chain_ok=true`、`head==tail`、`errors=[]`、`head==last` | 120/120（647 条/腿） | `audit-verify.json`（我逐文件读 hash 与 sequence） |
| `launcher-stop` = clean / terminal_proof_written / unresolved_operations=false | 120/120 | `launcher-stop.json`（**是带 `mac` 的签名信封，我解析的是 `payload` 字段**，不是文件顶层） |
| 观测器三项全 0 | 120/120（360 行全 `=0`） | `binaries.txt` 的 `platform observer ...` 3 行 |
| 二进制 SHA 与臂定义匹配 | 120/120 | `leg.txt.side_worker_sha256` + 容器内 `sha256sum` 输出 + 进程 exe 路径 |
| `docker stop` 退出码 = 0 | 120/120 | `stop-exit.txt` |
| `audit.dropped_total` = 0 | 120/120 | `metrics-after.json.audit.dropped_total` |

**b0 / b 臂的环境证据（逐腿，不是抽样）**：容器内 `/proc/<pid>/environ` 由 `run_leg_w1.sh` 直接写入 `binaries.txt`。我的解析结果：

- 40 条 `b0` 腿：所有 `peri-loom-v1-side` 进程的 env 恰为 `PERI_SESSION_VALIDATION_LOCAL=0`；
- 40 条 `b` 腿：side 进程 env 为空（变量未设置）；
- 40 条 `a` 腿：side 进程 env 为空，且 side 挂载的是 baseline 二进制（`00f642d3…`）。
- 每腿 2 个 `peri-loom-v1-side` 进程（data plane）+ 1 个 `peri-loom-v1-base` 进程（authority verifier，走 `rust-dispatch.sh` 的 `*)` 分支）；`owned-worker` 分支才走 SIDE —— 我在 `prototypes/v1/platform/*_test.go` 中确认平台确实以 `"owned-worker"` 作为首参启动数据面 worker，因此 SIDE = 被测 worker 的映射成立。Gate 0 的 b=0 也独立佐证了这一点（若映射错误，b 臂会读到 base 二进制并给出 40）。

**Result: PASS**

---

### 5. 独立重算 R、R0、CI（核心） — 结论：通过，数值可精确复现

我只用 `phase=timed` 且 `concurrency=0` 的 2400 个样本（每腿 20 个，`sample_index` 对齐）重算：

```
R  = exp( mean_{j=1..20} [ mean_B ln t_j − mean_A ln t_j ] ) = 1.00386263
R0 = exp( mean_{j=1..20} [ mean_B0 ln t_j − mean_A ln t_j ] ) = 1.01845680

（设计是平衡的：每臂 40 腿 × 20 个同序号样本，因此按序号分层与不分层的池化对数比恒等：
 naive pooled B/A = 1.00386263、B0/A = 1.01845680，与分层值逐位相同。）
```

| 量 | 我算出的值 | 执行者值 | 差异 |
|---|---:|---:|---|
| `R` | **1.00386263** | 1.00386 / 1.0038626290699573 | 0（仅报出位数） |
| `R0` | **1.01845680** | 1.01846 / 1.0184568006388361 | 0 |
| `R` bootstrap 95% CI | **[0.95784993, 1.05373002]** | [0.95785, 1.05373] | 0 |
| `R0` bootstrap 95% CI | **[0.97293215, 1.06682385]** | [0.97293, 1.06682] | 0 |
| MW 双侧 p（B vs A） | **0.919404** | 0.9194 | 0 |
| MW 双侧 p（B0 vs A） | **0.064836** | 0.0648 | 0 |
| 腿数 / 样本数 | 40/40/40，800/800/800 | 同 | 0 |

**CI 可精确复现**：执行者用 `random.Random(20261106)` + `rng.choice(腿)`（Python 标准库，非 numpy），按腿有放回、两臂独立，10,000 次，取 `values[250]` 与 `values[9749]`。我用同一算法独立实现（`/private/tmp/peri-r77-verify/boot.py`）得到逐位相同的两个区间。bootstrap 标准差 0.02456（B）/ 0.02398（B0），与 `exp(±1.96σ)` 自洽。

**腿级分布（每腿 20 个 timed 样本的中位）**：完全复现 `results.md §4` 的表

| 臂 | 中位 | 均值 | sd | min | max | sd(ln) |
|---|---:|---:|---:|---:|---:|---:|
| a | 17.311 | 17.330 | 1.677 | 15.059 | 22.258 | 0.0937 |
| b | 16.981 | 17.222 | 1.906 | 12.753 | 20.781 | 0.1115 |
| b0 | 17.676 | 17.591 | 1.845 | 13.549 | 21.539 | 0.1055 |

**序号剖面（每臂 40 条腿在同一位次上的中位/均值，ms）** —— 与 `results.md §5` 逐格比对：**160 个数值 + 40 个比值，0 处不符**。

| j | A 中位 | A 均值 | B 中位 | B 均值 | B0 中位 | B0 均值 | B/A 均值 | B0/A 均值 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 22.82 | 25.37 | 22.69 | 23.55 | 22.28 | 22.77 | 0.928 | 0.898 |
| 2 | 20.16 | 22.09 | 19.96 | 21.06 | 20.80 | 21.41 | 0.953 | 0.969 |
| 3 | 18.02 | 18.53 | 17.98 | 18.25 | 17.96 | 18.13 | 0.985 | 0.978 |
| 4 | 33.58 | 35.52 | 37.61 | 37.95 | 34.72 | 36.29 | 1.068 | 1.022 |
| 5 | 16.63 | 17.09 | 16.67 | 16.93 | 17.38 | 17.33 | 0.991 | 1.014 |
| 6 | 15.62 | 15.20 | 16.86 | 16.67 | 16.49 | 17.14 | 1.096 | 1.127 |
| 7 | 16.78 | 16.79 | 16.55 | 16.50 | 16.99 | 17.17 | 0.983 | 1.023 |
| 8 | 16.75 | 16.93 | 16.49 | 16.56 | 16.58 | 17.19 | 0.978 | 1.015 |
| 9 | 17.46 | 18.15 | 18.04 | 18.53 | 18.34 | 18.35 | 1.021 | 1.011 |
| 10 | 17.48 | 17.65 | 18.03 | 17.78 | 17.26 | 18.22 | 1.007 | 1.032 |
| 11 | 15.58 | 15.93 | 16.40 | 17.89 | 16.96 | 17.40 | 1.123 | 1.092 |
| 12 | 16.67 | 16.76 | 16.41 | 16.65 | 17.06 | 16.89 | 0.993 | 1.008 |
| 13 | 16.53 | 16.53 | 15.83 | 16.11 | 16.83 | 16.98 | 0.975 | 1.027 |
| 14 | 17.46 | 17.47 | 16.77 | 16.59 | 17.13 | 16.99 | 0.950 | 0.973 |
| 15 | 17.09 | 16.92 | 17.11 | 17.17 | 17.39 | 16.96 | 1.015 | 1.002 |
| 16 | 16.77 | 17.01 | 16.42 | 16.62 | 16.53 | 17.09 | 0.977 | 1.005 |
| 17 | 16.80 | 16.60 | 16.11 | 15.70 | 17.49 | 17.13 | 0.946 | 1.032 |
| 18 | 16.66 | 16.38 | 16.14 | **21.26** | 17.04 | 16.86 | **1.298** | 1.029 |
| 19 | 16.44 | 16.40 | 17.74 | 17.02 | 17.20 | 16.97 | 1.037 | 1.035 |
| 20 | 14.09 | 15.97 | 15.15 | 15.87 | 16.50 | 16.81 | 0.993 | 1.052 |

剖面里只有 **j=18 的 B 均值**是三臂中唯一明显偏离（1.298），其来源见下一条的单点离群；中位数口径下 j=18 三臂分别是 16.66 / 16.14 / 17.04，完全一致。

- **「第 1 个样本偏慢」成立**：三臂 j=1 均值 25.4/23.6/22.8 ms，而全臂几何均值 17.7 ms。
- **「第 4 个样本三臂共有停顿」成立**：j=4 的 40 腿中分别有 36/39/37 条 > 25 ms，中位 33.6/37.6/34.7 ms，三臂同形。
- **j=18 的 B 臂异常**：B 的 j=18 均值被一条腿的 **221.392 ms** 单点拉高（该腿 `w1b13-l5` 其余 19 个样本 12–37 ms）。该样本仍是合法的 200/ok/rows_written=1，按冻结规则计入；但它是点估计的主要来源：
  - 去掉该**单个样本**：`R = 1.000555`
  - 去掉该**整条腿**：`R = 1.000539`
  - 即 `R = 1.00386` 中有约 **+0.33 个百分点**来自这一个点。真实效应更接近 1.000。这不改变判决（阈值 1.10），但应作为解读写出（见 §七）。

**分层估计量是否合理**：三臂的序号剖面同形（j=1 与 j=4 三臂共有），因此按 j 配对能消掉这段与候选无关的共有成分；实测 `R` 的 CI 宽（±4.9%）确实小于腿级比值的离散（块内比值 min 0.834 / max 1.201）。

**Result: PASS**

---

### 6. `verdict.json` / `results.md` / `analysis.json` 一致性 — 结论：一致，无静默放宽

| 字段 | verdict.json | results.md | analysis.json | 一致 |
|---|---|---|---|---|
| R | 1.0038626290699573 | 1.00386 | 1.0038626290699573 | ✓ |
| R0 | 1.0184568006388361 | 1.01846 | 1.0184568006388361 | ✓ |
| R CI | [0.957850, 1.053730] | [0.95785, 1.05373] | 同 | ✓ |
| R0 CI | [0.972932, 1.066824] | [0.97293, 1.06682] | 同 | ✓ |
| 门槛 | `w1_gate_max: 1.1`；`control_band: [0.9,1.1]` | `R<=1.10`；`R0∈[0.90,1.10]` | 不设门槛字段（纯统计） | ✓ |
| w1_gate | `"PASS"` | PASS | — | ✓ |
| failed_items | `[]` | 无失败项 | — | ✓ |
| evidence_paths | 8 条，全部存在 | — | — | ✓ |

- **门槛未被放宽**：我 grep 了 `criteria.json` / `verdict.json` / `analysis.json` / `results.md` / `scripts/analyze_reg_r77.py`，W1 门恒为 1.10、对照带恒为 [0.90,1.10]；唯一的「1.15」出现在 `criteria.json.threshold_choice_note` 里，是「对 1.15 真实回归的检出率 ≈0.96」的功效说明，不是门槛。
- `verdict.json` 的不变量字段与我从原始数据算出的值一致：`audit_records_total = 77640 = 647×120`、`response_bytes_range [249,261]`、`auditor chain 120`、`non_200_samples 0`、`non_ok_outcomes 0`、三类残留非零腿数均 0。
- 措辞层面 `results.md` 的结论是「W1 无 ≥10% 回归的证据充分」，没有宣称「候选更快」，与 `R=1.0039`（点估计略高于 1）相符，无夸大。

**Result: PASS**

---

### 7. 回归门（参照项，非 R77 判决依据） — 结论：数值全部复现；三项「未复现/不可确认」的归类基本成立，但 B1 protobuf 最弱

我按 `analyze_reg_r77.py` 的口径（腿统计量 = 5 个 timed 样本中位；轮比值 = 该轮 2 条 B 腿均值 / 2 条 A 腿均值；合并 = 4 腿中位之比）**独立重算**，逐项与 `invariants/reg-results.json` 完全一致：

| 场景 | 方向 | r1 | r2 | 合并 | 与执行者 |
|---|---|---:|---:|---:|---|
| B1 json | ≤1.10 | 0.7987 | 1.3193 | 1.0205 | 一致 |
| B1 protobuf | ≤1.10 | 0.8553 | 1.3143 | **1.1078** | 一致 |
| F1 json | ≤1.10 | 1.0879 | 0.9756 | 0.9430 | 一致 |
| F1 protobuf | ≤1.10 | 0.4398 | 3.9507 | **1.9250** | 一致 |
| H1 json-cursor | ≤1.10 | 0.8775 | 0.9264 | 0.8962 | 一致 |
| L1 json | ≤1.10 | 0.8703 | 2.2175 | **1.2450** | 一致 |
| X1 c8 qps | ≥0.90 | 1.2120 | 1.3354 | 1.2377 | 一致 |
| sustained c8 qps | ≥0.90 | 0.9797 | 0.9979 | 0.9945 | 一致 |

补充复测（`reg2-*`，8 腿）也逐项复现：B1 pb 1.1940、F1 pb 0.6437、L1 0.8895、B1 json 0.8506、F1 json 0.5473、H1 0.8803、X1 0.9779、sustained 0.9713；合并 16 腿的中位比值 1.0831 / 0.8475 / 0.9939，均值比值 1.0447 / 1.0276 / 1.2462 —— 与 `results.md §6.1` 的 1.083/0.847/0.994 与 1.045/1.028/1.246 完全相同。

**归类判断（我的意见）**

- **F1 protobuf**：主门两轮 0.440 vs 3.951（同一对二进制、同一轮内摆动 9 倍），补充复测 0.644，合并 16 腿中位 0.847。「未复现（方向翻转）」成立。第 2 轮 A/B/B/A 里两条 B 腿居于中间（4.275/3.489 ms），两侧 A 腿 1.137/0.828 ms，形态与「窗口中段瞬态」一致。
- **L1**：主门 0.870 vs 2.217，补充 0.889，合并 16 腿中位 0.994（均值 1.246 被两条 B 离群腿 4.19/3.13 ms 拉动）。「未复现」成立。
- **B1 protobuf**：主门 1.108（0.855/1.314 方向相反），但补充复测两轮 1.027、1.053 **都 >1**，合并 16 腿中位 **1.083**（低于 1.10）、均值 1.045、4 个轮比值几何平均 1.050。归为「不可确认」在冻结口径上成立（合并中位 <1.10 且主门两轮反向），但**这是三项里最弱的一项**：数据不能排除 B1 protobuf 存在 ≤10% 量级的慢化。它不进入 R77 判决（见 §六），但合入讨论应带着这个保留。

**机制核对（我独立计算 `query_ms`）**：B1 的 worker 原生时间（每腿 5 个 timed 的 `query_ms` 中位，再取 4 腿中位）

```
reg  : A = 0.6887 ms   B = 0.2128 ms   (比值 0.31)
reg2 : A = 0.6842 ms   B = 0.1990 ms   (比值 0.29)
F1 pb: A 0.035 / B 0.034 ; L1: A 0.133 / B 0.197（绝对差 0.06 ms）
```

候选在 worker 计时窗口内比基线**快 3 倍以上**，方向上不可能解释端到端 3–5 ms 场景的慢化；端到端差异只能来自平台审计/屏障与宿主瞬态。「位置/时间效应而非臂效应」的论断有数据支撑，但**不是直接证明**——慢值确实集中在「连续的 B 腿」上，这一点在 A/B/B/A 交替设计下与「该时间窗内的宿主暂停」不可区分。

**Result: PASS（数值复现）；归类「可接受但非证明」**

---

### 8. 崩溃恢复 E2E — 结论：证据链完整；覆盖范围有明确缺口

我逐个读取 `invariants/crash-recovery/`：

| 环节 | 证据 | 我核到的值 |
|---|---|---|
| 写入并 ACK | `write.json` | `{"insert": []}`（HTTP 200；行内容由重启后读回证明） |
| 杀死 platform | `kill.txt`、`pids.txt` | `platform_state=Z`；原 `platform_pid=16`（父 launcher `dev_pid=6` 被 SIGSTOP） |
| 同卷重启 | `pids.txt`、`metrics-after-restart.json` | 新 `restarted_platform_pid=1812`，metrics 可用 |
| 读回已 ACK 行 | `read-after-restart.json` | `[["r77-acked"]]` |
| 审计链 | `audit-verify.json`、`audit-count.txt` | 459 条、`chain_ok=true`、`head==tail`、`errors=[]`、`first_previous` 全 0 |
| 结算 | `metrics-final.json` | seats/permits/unknown 全 0 |
| 容器终止 | `stop-exit.txt` | 137（launcher 被 SIGSTOP 后由 `docker stop` 强杀，预期） |

`settle-before-kill.txt` / `settle-final.txt` 均为 `settled after 1 polls`。

**覆盖了什么**：已 ACK 写在 platform 进程被 SIGKILL（父 launcher 冻住、不执行 clean gate）后仍在同一持久卷上可读，且审计链可连续重放。这对「候选改动没有破坏写路径的持久性」是一个有效的最小检查。

**没有覆盖什么**（必须写明）：

1. **被删掉的校验本身**：候选把会话打开/只读探测的 authority `validate_session`/`validate_transaction` 换成本地校验。本 E2E 没有构造「authority 不可达 / 租约被撤销 / placement 迁移期间旧 session 继续读写」的场景，因此**不能**用它证明本地校验的语义等价性。
2. **Unknown 分类的变化**：原先 `validate_session` 失败会产生一类错误；改动后该错误源消失，失败分类与 `outcome_unknown` 的映射未被本轮测试覆盖。
3. **存储 fencing 的真实对抗**：真正兜底的是 `FencedStore::check_binding`（每次数据访问仍到 authority）。R77 只做一次 SIGKILL 重启，没有做「旧 epoch 写被拒绝」的演练，该部分按源码/二进制同一性**沿用 R76**。我确认 R76 的 `fencing/`（`code-path.txt`、`kill-restart/`、`killswitch-latency.json`、`quality/`）存在，但**本轮未重跑、我也未复核其内容质量**。
4. **真实掉电/机器崩溃**：未测（与 R37/R71/R72 同类限制）。

**Result: PASS（就其覆盖范围而言）；范围缺口列入 §五/§六**

---

### 9. 不变量汇总 — 结论：全部成立，且与 R76 二进制逐字节相同

我从 120 条腿重算（不读 `w1-invariants.json` 的结论，只用于对照）：

| 不变量 | 我的结果 | `w1-invariants.json` |
|---|---|---|
| 审计链 chain_ok 且 head==tail | 120/120 | 120 |
| `audit.dropped_total` | 120 条全 0 | `{"0": 120}` |
| seats/permits/unknown 非零腿 | 0 | 0 |
| 样本状态 | 2520/2520 `200`、`ok`（含 warmup） | 同 |
| `response_bytes` | {249,250,251,252,253,260,261} | 同 |
| `docker stop` 退出码 | 120 条全 `0` | `{"0": 120}` |
| 观测器 | 360 行全 `=0` | 三项各 120 |
| 二进制组合 | 只有一种（platform / base / cand） | 只有一种 |

**三份 SHA 与 R76 `binaries.txt` 逐项比对**：

| 二进制 | R77 实测 | R76 记录 | 结论 |
|---|---|---|---|
| platform | `c4d227c73e3fdaa570d653942c3a69aa33aef42f19b5784d031c5934204c518d` | `c4d227c7…` | 逐字节相同 |
| baseline worker | `00f642d3b46accf615bf10a8933f23b87fab18ad3dfc298091157d9e5ff7fd6d` | `00f642d3…` | 逐字节相同 |
| candidate worker | `1282a2e75ec27e9649a6c29452ab9474c9fa5e14761d72af19b898fc8b5e0b49` | `1282a2e7…` | 逐字节相同 |

`binaries.txt` 另记录本轮**强制重编译**（删除 package artifact 后重建），并给出候选源码字节与 `a655fa8` git blob 的一致性，因此「SHA 相同」不是复制自 R76 的记录值。镜像 digest `sha256:2efe4f81…` 在 138 条 `leg.txt` 中唯一。

**Result: PASS**

---

### 10. 新观察与证据卫生 — 结论：观察已如实记录；敏感内容扫描干净；两处记录失真

**10.1 「配额压力下 HTTP 200 + 空结果」**

`results.md §9.4` 有记录。我从原始数据核对：

```
legs/reg/leg-void-reg-r2-b1-attempt1/harness-x1/raw.jsonl, concurrency=8:
  response_bytes 分布 {312:62, 324:23, 310:6, 311:4, 309:1, 147:4}
  4 条 147 字节记录：status=200, rows=0, query_ms=None, outcome=mismatch,
                     error_code=row_count_mismatch, duration 25.57–26.14 ms
```

- **报告失真 1**：`results.md §9.4` 写的是「序号 **95/97/98/99**」，实际是 **96/98/99/100**。
- **报告失真 2**：报告称「同时段 metrics 的 `rejection_reasons.rate_limit=4`」。保存下来的只有 `metrics-after.json`（整腿累计 `rate_limit: 91`），`harness-x1` 目录下没有逐档的 window 快照，**该 4 次对应关系无法从证据复算**。
- **这是平台既有行为、与臂无关**：我扫描全部 18 条 reg 腿（含 2 条作废）的 `harness-x1/raw.jsonl`，147 字节记录共 **319** 条，按臂 **a=175 / b=144**，按并发 **c16=315 / c8=4**，18 条腿每条都有（6–25 条不等）。即：c16 档在**每一条腿**都出现该形态（与 429 混杂），c8 档只在作废的那条腿出现 4 条。候选与基线两侧都有，不指向候选。
- **对 W1 的污染评估：零**。120 条 W1 腿共 2520 个样本，`response_bytes` 全在 [249,261]，无 147 字节记录；`metrics-after` 的 `rejection_reasons_total` 与 `errors_total` 全空；容器日志 0 命中 `outcome_unknown`/`session_moved`/`audit_unavailable`/502/503/ERROR/panic。W1 是 c1、20 请求、且 fixture 后固定 `sleep 2`，结构上不会触发 500 rps 桶。
- **性质判断**：这正是应当在报告里记录的平台行为缺陷（拒绝时返回 200 + 空结果而不是显式错误），执行者的记录方向正确，只是细节有两处不精确。

**10.2 敏感内容扫描**

```
$ find . -name "connection*" -type f | wc -l
0
$ grep -ril "Bearer " .        → 6 个脚本 + protocol.md；逐行查看全部是
   headers={"Authorization": "Bearer " + document["global_api_key"]} 之类的代码，
   或 protocol.md 的 "Bearer <REDACTED>"
$ 长 token 扫描（≥36 字符、排除纯 hex/路径/标识符）
  → 11 个不同命中，全部为 leg 名、日期、分隔线、脚本符号名；无凭据形态
$ git ls-files <证据目录> | grep -c __pycache__
0        （scripts/__pycache__/*.pyc 存在于工作区，但被 .gitignore 第 39 行忽略，未入库）
```

未发现 `connection.json`、API Key、launch token 或 Authorization 头值。**我没有读取** `/private/tmp/peri-r75/run-a/launch.json`。

**Result: PASS（记录存在且方向正确）；附 2 处非阻断失真**

---

### 11. 完整性 — 结论：齐全；脚本 SHA 与运行记录逐一对上

```
$ ls
analysis.json  attribution/  bin/  binaries.txt  criteria.json  freeze-addendum.txt  freeze.txt
gate0/  invariants/  legs/  preflight.txt  protocol.md  r76-doc-gaps.md  results.md
r77-block-order.json  scripts/  verdict.json
```

- `results.md`（33.7 KB）、`verdict.json`、`analysis.json`（51.9 KB）、`legs/`（20 块 + reg）、`invariants/`（含 crash-recovery）、`scripts/`（24 个文件）、`gate0/`（三臂 + 裁决）齐全；`git ls-files` 共 4538 个文件，全部已提交。
- **脚本 SHA 与运行记录一致**（我从 `leg.txt` 提取 138 条记录中的 SHA 集合，与磁盘现算比对）：

| 文件 | 记录值（唯一） | 磁盘现算 |
|---|---|---|
| `dev_r77.py` | `bf98a64e…` | 一致 |
| `rust-dispatch.sh` | `b06e9250…` | 一致 |
| `run_leg_w1.sh` | `d46579e0…`（120 条腿全部） | 一致 |
| `leg_check.py` | `f01f4a71…`（120 条腿全部） | 一致 |

`run_campaign_w1.sh` / `run_all_blocks_r77.sh` 未被 leg 记录（它们是循环驱动，不写入 leg.txt）；其当前 SHA 与 `freeze.txt` 中的冻结值不同，但是由 `07feb44`/`71954df`/`c7daa1f` 三个单独 commit 明确取代的，diff 各为 1 行（见 §四 D3）。

- **三处脚本修复的时间与影响**：

| 提交 | 时间（UTC） | 改动 | 是否早于首腿 | 是否改测量参数 |
|---|---|---|---|---|
| `ada0d53` `leg_check.py` | 14:33:40 | `warnings` 非空不再作废腿（对齐冻结判据） | 是 | 否（判据本来就不含 warnings；且 120 腿 warnings 全空，实际影响为 0） |
| `71954df` `run_campaign_w1.sh` | 14:45:46 | `block["block"][2:]` → `[3:]` | 是 | 否（唯一一行是块号解析） |
| `07feb44` `run_all_blocks_r77.sh` | 14:45:13 | `"$CAMPAIGN"` → `bash "$CAMPAIGN"` | 是 | 否 |
| `c7daa1f` `run_campaign_w1.sh` | **14:46:07** | `"$RUN"` → `bash "$RUN"` | 与首腿同一秒（块日志首行也是 14:46:07） | 否 |

`run_leg_w1.sh` 的权限是 `-rw-r--r--`（无执行位），所以 `bash` 调用是必需的工作区修正，不是测量改动。我确认 `run_leg_w1.sh` 内固定 `--rounds 1 --warmup 1 --samples 20`，且 120 条腿的 `summary.metadata` 全部为 `rounds=1 / warmup=1 / samples=20` —— **样本数、warmup、门槛、块序均未被修改**。

**Result: PASS（附 §四 D3 的同一秒级时序保留）**

---

## 三、我独立重算的值（汇总）

| 量 | 我算出 | 执行者 | 差异 |
|---|---:|---:|---|
| `R` | **1.00386263** | 1.00386 | < 1e-5（报出位数） |
| `R0` | **1.01845680** | 1.01846 | < 1e-5 |
| `R` 95% CI（leg bootstrap, 10k, seed 20261106） | **[0.95784993, 1.05373002]** | [0.95785, 1.05373] | 0 |
| `R0` 95% CI | **[0.97293215, 1.06682385]** | [0.97293, 1.06682] | 0 |
| Mann-Whitney p（B vs A，800×800） | **0.919404** | 0.9194 | 0 |
| Mann-Whitney p（B0 vs A） | **0.064836** | 0.0648 | 0 |
| 腿数 / timed 样本数 | 120 / 2400（+120 warmup） | 120 / 2400 | 0 |
| 剔除 j=18 那个 221.392 ms 单点后的 `R` | **1.000555** | 未报告 | — |
| 剔除整条 `w1b13-l5` 后的 `R` | **1.000539** | 未报告 | — |
| `b/b0` 相对效应（= R/R0） | **0.98567** | 未报告 | — |

判决复核：`R = 1.00386263 ≤ 1.10` → PASS；`R0 = 1.01845680 ∈ [0.90,1.10]` → 对照有效；未触发 INVALID，未使用重跑条款。

---

## 四、偏离清单

| # | 偏离 | 性质 | 我的判断 |
|---|---|---|---|
| **D1** | Gate 0 实测 `{a:40,b:0,b0:40}` vs 冻结 `{a:20,b:0,b0:20}`；协调者在首腿前 2m40s 裁决「预期值口径错误，继续」。 | 判据内部矛盾（`gate0.shape` 是 W1 写形态，`expected` 是 F1 读形态的数字） | **非阻断**。偏离但可接受：方向性检验（b=0、a=b0=40）比预期更强，硬性两条禁令（不改判据、不跳过 Gate 0）均被遵守。若协调者坚持「停下=本轮作废」的严格读法，则 120 腿失效 —— 请明确口径。 |
| **D2** | `leg_check.py` 在冻结后被修订（`ada0d53`，`warnings` 非空不再作废）。 | 冻结支持脚本变更 | **非阻断**。修订是把校验器对齐冻结 `invalid_if_any`（其中确实没有 warnings）；且 120 条腿的 `warnings` 全为空数组，实测影响为 0。 |
| **D3** | `run_campaign_w1.sh` / `run_all_blocks_r77.sh` 在冻结后被修订 3 次（块号解析、两处 `bash` 调用）。最后一次 `c7daa1f` 的提交时间与战役首行日志同为 14:46:07Z。 | 执行脚本变更 | **非阻断**。三处 diff 各 1 行，均在块 1 之前完成；无执行位 + 直接调用必然失败，修正为必需。但「严格早于首腿」在秒级不可分辨，记为保留。 |
| **D4** | `reg_check.py` 在回归门中途放宽（`f67770f`）：允许 `x1`/`group` 驱动非零退出（改为「失败档必须只含 rate_limit」）、观测器正则接受 `PERI_X=0`、文件名改为 `exit-code.json`/`settle-exit-code.json`。 | 回归门有效性规则的事后调整 | **对 R77 判决非阻断**（冻结判据明示回归门只是参照，判决对象只有 W1 的 R/R0）；**对回归门结论有实质影响**，属需要在合入讨论中声明的口径变化。补充事实：放宽后 **16/16** 条 reg 腿都是 `group=1 / x1=1`（仅 c16 档 429），并非选择性救某一条腿。 |
| **D5** | `results.md §9.4` 两处记录失真：样本序号写 95/97/98/99（实为 96/98/99/100）；「同时段 rate_limit=4」无逐档快照可复算。 | 报告精度 | **非阻断**。不影响 W1（该类样本 0 命中）。 |
| **D6** | `freeze-addendum.txt` 声明 `Date (UTC): 2026-11-07T14:36:00Z`，但该文件所在提交 `ada0d53` 的 `%cI` 是 14:33:40Z。 | 记录时间戳自相矛盾（文件日期晚于其提交） | **非阻断**。不影响冻结内容（三份判据文件 SHA 全程未变）。 |
| **D7** | `criteria.open_risks` 规定「若实测腿间 sd > 0.105，必要时升到 56 腿/臂」，实测 B 的 `sd(ln 腿中位) = 0.1115` > 0.105，未升级。 | 设计条款未触发 | **非阻断**。条款要求「必须在看结果之前决定」，事后升级反而违规；不升级是保守选择。代价是实际 SE 比设计值大约 6%，CI 宽度已反映。 |
| **D8** | `analysis.json` 的 `input` 记为 `"."`（相对路径），且文件内**没有生成时间戳**。 | 证据卫生 | **非阻断**。生成时间只能靠 mtime（23:22，晚于战役结束 23:21:39）与「只在末次提交入库」佐证。 |

---

## 五、未证实项

1. **`no_interim_peeking` 无法证实也无法证伪**。可以确认的：18 个提交中只有末次 `1ee118e` 含 `analysis.json`/`verdict.json`/`legs/`/`results.md`（`git log --diff-filter=A` 逐文件确认）；战役窗口 14:46:07–15:21:39Z 内的提交（`cd9cd03`/`49ee55a`/`5c9527f`/`a4e1929`）只新增回归门/崩溃/不变量脚本，不触碰 W1 参数；`analysis.json` 的 mtime 晚于末腿。无法确认的：`legs/progress.json` 由战役脚本**每块写一次**（mtime 23:21），执行者过程上完全可以看到中间结果；仓库里没有任何「中间计算」的痕迹，但也没有能排除它的证据。任务书给的 `analysis.json` 生成时间与战役窗口的先后关系**在文件内部不可读**，只能靠 mtime。
2. **147 字节异常与「同档 4 次 rate_limit」的对应关系**：无逐档 metrics 快照，不可复算（见 §2.10）。
3. **宿主的实际干扰幅度**：`preflight.txt` 显示同一台机器上有 30+ 个无关容器在跑（fenix-*、ragflow-*、coze-*、forgejo 等），本轮没有隔离/限速宿主；噪声存在是事实，噪声量级未被本轮单独测量。三臂交替 + 40 腿的设计是对策，但「R0=1.0185 是宿主效应还是二进制布局效应」无法分开。
4. **R76 的 fencing / kill-switch 证据本身的质量**：我确认 `2026-11-06-r76-session-validation-local/fencing/` 下有四类文件存在，未复核其内容；R77 是按其「源码同一 + 二进制逐字节相同」沿用，不是重跑。

---

## 六、对「R77 PASS、候选可合入 main」的独立意见

**有条件可以。**

可以的部分：

- W1 的问题被真正回答了。R77 用 40 腿/臂 × 20 样本 × 3 臂、冻结置换块序，得到 `R = 1.0039`（95% CI [0.958, 1.054]）；对照臂 `R0 = 1.0185` 在带内，说明测量没有被腿级/宿主状态污染到无法判断。R76 的 `1.1429` 在 20 样本/臂、MW p=0.2853、归因给的 24 腿经验零分布（同设计 P(≥1.10)=0.29、P(≥1.1429)=0.22）下，是判据功效不足导致的伪 FAIL —— 这一结论现在有独立可复算的实证支持。
- 我按冻结判据重判 `R ≤ 1.10` 成立，且余量很大（阈值 1.10 vs 点估计 1.004），不存在「擦线通过」。
- 产品代码零改动、候选 commit 与 R75/R76 完全相同、三份二进制与 R76 逐字节相同 —— 本轮没有引入新的变量。

条件（合入前应落实到记录里）：

1. **W1 的诚实表述是「R ≈ 1.00」，不是「1.0039」**。点估计里有 +0.33pp 来自单条腿的一个 221 ms 离群样本；剔除后 `R = 1.0006`。CI 上界 1.0537 意味着**不能排除 W1 存在最多约 5% 的慢化**，只能说「≥10% 的回归没有证据」。这与冻结判据的口径一致，但任何「候选更快」的措辞都不成立（`b/b0 = 0.9857` 只能说明关掉改动不比打开更快）。
2. **回归门的三项 >1.10 是「未复现/不可确认」，不是「通过」**。其中 **B1 protobuf** 最弱（主门 1.108、补充 1.194，合并 16 腿中位 1.083）。R77 的冻结判据把回归门降级为参照项、判决只看 W1 —— 这是本轮判据的自我限定，我核实它被如实执行了；但合入讨论不能把「R77 PASS」读成「回归门全绿」。
3. **安全语义的沿用需要显式声明**：R77 对 fencing / kill-switch 是「按源码与二进制同一性沿用 R76」，崩溃 E2E 只覆盖「已 ACK 写不丢」。候选删掉的是会话打开与只读探测上的 authority 校验，建议合入前补一个针对性对抗测试：authority 不可达时的会话打开/只读行为、租约撤销或迁移后旧 session 的读写结果、以及这些路径失败时的错误分类（不得变成 `outcome_unknown`）。
4. **Gate 0 判据模板要修**：`expected_validate_session` 必须由 `gate0.shape` 推导，而不是从上一轮粘贴。本轮是靠协调者裁决过的，下一轮不应重复依赖人工裁决。

不建议因 R77 而改写 R76：`criteria.json` 已明示「R76 的 FAIL 有效，不被改写」，`results.md`/`verdict.json` 也都守住了这一点，我认可。

---

## 七、需协调者注意的风险

1. **CI 上界不是「无回归」的证明**：`R` 的 95% CI 上界 1.0537。若把 W1 的验收目标写成「无 ≥5% 慢化」，本轮**不通过**。本轮通过的只是冻结的 10% 非劣门。
2. **点估计对单点敏感**：`w1b13-l5` 的 j=18 样本 221.392 ms 一项贡献 +0.33pp。任何后续引用都应写成「R ≈ 1.0006–1.0039」。
3. **`R0` 的点估计 1.0185（B0 比 A 慢约 1.8%，CI [0.973, 1.067]）**：虽然落在冻结带内，但它意味着「同一份候选源码重建出的二进制」在 W1 上可能本身就有 ~2% 量级的差异（构建布局/代码生成）。这不会影响本轮的判决方向（`b` 比 `b0` 快 1.4%），但会污染任何小于 2% 的效应量讨论。
4. **Gate 0 预期值口径缺陷是模板级问题**：`shape` 与 `expected` 互相矛盾，下一轮若不修，会重复触发「计数不符 → 需要裁决」的流程风险；而且这次裁决发生在首腿前 2m40s、没有独立签字，属流程弱点。
5. **回归门的有效性规则被事后放宽过一次**（`reg_check.py`），且放宽后 16/16 条腿都依赖它（每条腿的 c16 都超 500 rps 桶）。这不是造假 —— 冻结门的指标本来就是 c8 —— 但「X1 的 c16 永远无法通过」说明回归门的 X1 设计需要在下一轮改成能通过的形式（降低每档请求数或加大配额），否则每次都靠「记录项不否决」过关。
6. **`B1 protobuf` 的弱信号**：合并 16 腿中位 1.083、补充复测两轮均 >1。如果后续发布级 A/B 再次看到 B1 pb 抬升，应优先怀疑候选与平台审计交互，而不是继续归为噪声。
7. **观测器全程关闭但宿主机共享**：preflight 记录同机 30+ 个无关容器。本轮靠 3 臂 × 20 块交替抵消，但若下一轮改成单臂顺序测量，噪声会直接变成结论。
8. **证据体量**：4538 个文件、120 份完整 audit 副本入库。这轮可接受（可复算性优先），但持续累积会推高仓库体积，建议后续轮次只保留聚合与抽样明细。

---

## 附：我执行的主要命令（可复现）

```bash
# 范围与时序
git log --format='%H %cI %s' --reverse 82e3954..HEAD
git diff --stat 82e3954..HEAD -- prototypes scripts
git diff --stat dfbbe5b..HEAD -- docs/performance-review/2026-11-07-r77-w1-effect-size/{criteria.json,protocol.md,r77-block-order.json}
git reflog show perf/r77-w1-effect-size
shasum -a 256 docs/performance-review/2026-11-07-r77-w1-effect-size/{criteria.json,protocol.md,r77-block-order.json}

# 块序（生成器 + 端口单调性双向核对）
python3 docs/performance-review/2026-11-07-r77-w1-effect-size/scripts/r77_block_order.py --check r77-block-order.json

# 120 腿逐条重判 + R/R0/CI（我的脚本，只读 raw.jsonl）
python3 /private/tmp/peri-r77-verify/check_legs.py      # problems: 0
python3 /private/tmp/peri-r77-verify/boot.py            # CI 精确复现

# 回归门独立重算
python3 - <<'PY'  # 见本报告 §2.7，逐 leg 读 harness-*/raw.jsonl 计算 8 个比值
PY

# 敏感内容
find . -name "connection*" -type f | wc -l
grep -ril "Bearer " .
```
