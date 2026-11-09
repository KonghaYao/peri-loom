# R84 rev12 纪元判决（close-with-FAIL）

- 归档时间（`date -u`）：`2026-11-09T18:51:46Z`（UTC 日期 **2026-11-09**）
- 分支：`round/r84-construction`；分支起点：`main@ea63e9f6`（**未改动**）
- 判决落盘前 HEAD：`936a773c19bc06adbc8a2154bc31b3a292a70303`；本文档随归档提交落盘
- campaign 提交：`dfa2d6849635a9ff736d153187100e051f1fa42f`
  （`r84-campaign: criteria_sha16=f0fa8cf8f7cf3fa1 freeze=068b66e20100697aa5250fac876071bed7241121 legs=84`；
  84 腿证据 + `rev12/legs/perf-results.json` / `retention.json` / `summary.md` 等，**587 个文件**）
- 冻结身份：`criteria.json` `f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff`
  （7,357 行 / 432,839 B）、`checks/thresholds.json` `bf17e9a532b780fc58fd63fb8596c5b2e47cf7b7730bd827dc29c5856df7655e`（726 行）、
  `legs/plan.txt` `d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1`、
  `checks/check.py` `ed2c1aeb1cb3b0f21ec038a6ac121839f4c9d9cc3cd46aec8ba626e7c609c8fa`（**9,021 行**）、
  `MANIFEST.sha256` `4ef252559b326fce6474b9901dcfaac8a9976d786b72786a8872fe5c9da72dc8`（73 行）；
  `freeze_commit=068b66e20100697aa5250fac876071bed7241121`、`frozen_at_utc=2026-11-09T16:57:00Z`、
  `freeze_tag_object=absent`
- LEDGER：**84 行 / 31,436 B**，`sha256=d283172f017815647b4948e55d46bcd79deeb300322b5a9fc576d9da0f43e0b2`
- 独立复核报告：`round-r84-rev12-campaign-verify-report.md`（613 行 / 39,647 B /
  `sha256=92de212fc82807671fe6d75ceeb9633f5a1c1a0d809788030c924430f8ea869c`）
- 候选：`e5607b143ec2101628c7972a680a6362c9869965`（分支 `fix/r82-local-lease-revocation`，父 `5f811433…`；
  lease revocation 修复，含 watchdog 本地失效方案 ③）。**本纪元不合入 `main`**（见 §4）。
- 性质：**只读判决**。本轮未改判据、未改 `checks/check.py`、未改驱动与 producer、未重跑任何腿、
  未重采 Gate 0、未产生新测量、未启动任何栈；`rev12/` 与 `rev12-run/` 既有证据**零字节改动**。

## 1. 顶层判决

```text
VERDICT: FAIL
MERGE_ALLOWED: false
CAMPAIGN_EVIDENCE: VALID        （84/84 腿测量证据完整可信；仅仪器层另有 PARTIAL）
EPOCH_DECISION: close-with-FAIL
RELAXATIONS_FOUND: none
FIX_REQUIRES_REFREEZE: yes      （G5.7 producer；G6.17 checker）
```

七门取值（原样抄自 `rev12-run/campaign/checker.json` 的 `gates`，六个门键、两处 FAIL）：

```text
concurrency_x1=PASS  non_inferiority_h1=PASS  non_inferiority_latency=FAIL
retention=PASS       soak=FAIL               write_w1=PASS
```

`exit_semantics: FAIL`、`identity_frame: package`、`instrument_errors: {}`；
`performance.label: FAIL`（`campaign_reasons: []`）。

**FAIL 的构成：2 个真实性能门 + 2 个仪器层门。** 性能门是
`non_inferiority_latency`（B1）与 `soak`（R-7 两臂口径下 C 臂 round2 越界）；
仪器层门是 `G5.7`（producer 缺陷）与 `G6.17`（checker 缺陷）。四者中任何一项都不能被改判为
PASS，也不能通过排除另一项被抵消（见 §2.5）。

## 2. 4 项 FAIL 的定性与归因

### 2.1 `non_inferiority_latency` = 真实性能 FAIL

判据阈值：`b1_tm10_ceiling=1.1`、`b1_p75_ceiling=1.1`、`b1_p50_ceiling=1.1`
（`criteria.json` 附录 C 的 40 行字面量，v7 未改动）。B1.batch-20 的 F/C 比值越界：

| 轮 | tm10 | p50 | p75 | 判定 |
|---|---:|---:|---:|---|
| round1 | **1.2413** | 1.0348 | **1.5241** | FAIL |
| round2 | **1.1772** | **1.1229** | **1.2688** | FAIL |

- 两轮 `tm10` 与 `p75` 都越界，round2 的 `p50` 也越界；按冻结规则以**点估计**判 FAIL。
- F1.select-1（json 0.9162 / 0.9098；protobuf 1.0016 / 0.9966）与 L1.list-20（0.9357 / 1.0766）
  两轮均 ≤1.10，不构成 FAIL。
- 原始证据：`rev12-run/campaign/checker-stdout.txt` 的
  `non_inferiority_latency r1/r2` 两行；复核者从 `rev12/legs/b1-json-pipeline-*/raw.jsonl`
  独立重算得到同一组比值（`round-r84-rev12-campaign-verify-report.md` §3.2）；本判决另做了一次
  独立复算（240 样本/臂、10% trimmed mean、`pos=(n-1)q` 分位），三项比值逐位相同。

### 2.2 `soak` = 真实性能 FAIL，但归因为 C（基线）臂自身衰减，不是候选回归

判据阈值：`soak_decay_floor=0.90`（E1/E2/E3）与 `soak_fc_floor=0.90`（`R_round` F/C 吞吐比）。
round1 PASS，round2 FAIL，合并由 round2 支配：

| 轮 | 臂 | E1 | E2 | E3 | 结果 |
|---|---|---:|---:|---:|---|
| r1 | C | 0.9971 | 1.0085 | 0.9267 | PASS |
| r1 | F | 1.0942 | 1.1277 | 1.0728 | PASS |
| r2 | **C** | **0.8969** | 0.9641 | **0.8557** | **FAIL** |
| r2 | F | 1.0714 | 1.0983 | 1.0448 | — |

- 失败项在 **C 臂**：`C E1=0.8969 < 0.90`、`C E3=0.8557 < 0.90`；F 臂两轮 E1/E2/E3 均在
  **1.04–1.13**，健康。C 臂即当前 `main` 行为（`PERI_SESSION_VALIDATION_LOCAL` 未注入、
  `PERI_LEASE_REVALIDATE_INTERVAL_MS=0`）；F 臂是候选行为（interval=1000）。
  逐腿臂环境见 `rev12/legs/*/meta.json` 的 `arm_env_injected` / `worker_environ_observed`。
- 规则依据：`revision_9.known_instrument_defects_disposition.R-7` 明确「冻结 checks 的 soak 门按
  **两臂**判定，而 criteria 正文写 F 臂；rev9 采用两臂（更严），并在 revision_9 显式记录该冲突与
  消解」。`checks/check.py` 的 `soak_round_verdict` 对 `("C","F")` 两臂逐项比较
  `soak_decay_floor`，因此 C 臂衰减是**合法的门禁输入**，不是 checker 自增约束。
- 复算：C r2 的 E1/E2/E3 由本判决从 `rev12/legs/x1s-json-pipeline-c-r2-*/raw.jsonl` 与
  `soak/blocks.jsonl` 独立重算得到 0.8969 / 0.9641 / 0.8557，与 checker 与复核报告一致。
- **归因**：这是**基线臂自身的衰减**，不是候选回归。C 臂 r2 的 E1 由单腿
  `x1s-json-pipeline-c-r2-1`（E1=0.5378）主导；其余三腿 0.9296 / 1.1052 / 1.2836。按冻结规则
  FAIL 成立，但**不应**把它读成「候选导致系统衰减」。
- 本判决**不改写**该门的 FAIL：纪元按冻结判据收束。

### 2.3 `G5.7` = producer 仪器缺陷（`legs/scripts/legrun.py`）

- 判据要求：`performance.byte_invariant.protobuf` 规定 wire 级 walker，按 tag/length 遍历
  StmtResult，只改**值字节**——`field 8 = query_duration_ms (fixed64) → 8×0x00`、
  `field 4 = last_insert_rowid (varint) → 同字节长度 varint 0`；`gate_rule` 要求同一
  (scenario, protocol) 的 timed 样本 `response_masked_sha256` 唯一，且
  `payload_probe.byte_identity.consistent == true` 且 `comparisons >= 2`。
- 实际实现：`rev12/legs/scripts/legrun.py` 的 `payload_probe` 对 `protobuf-pipeline` 用
  `mask = {"excluded": [], ...}`，并直接
  `masked = len(body).to_bytes(8, "big") + body` 对**整条 body** 取哈希，**不解析 wire、不掩码
  field 8 / field 4**。3 个样本的 `query_duration_ms` 各不相同，必然得到 3 个不同 sha ⇒
  `payload_probe.byte_identity: ['F1.select-1|protobuf-pipeline:false']`。
- 数据层不变量成立：12 条 protobuf 腿的 **1,500 个 timed 样本** `raw.jsonl.response_masked_sha256`
  全部等于同一值（1,500/1,500），`response_masked_bytes` 全部 = **40 B**，`mask_spec_id=r84-v9-mask-1`，
  span 键 = `field-8-fixed64`。本判决直接核对 `rev12/legs/f1-protobuf-pipeline-*/raw.jsonl` 亦为
  单值 40 B；`meta.json.payload_probe` 则是 3 个不同 `masked_sha256`。
- 定性：**producer 的实现违反了自己的 mask 规格**，不是判据歧义，也不是候选真实不满足。
  冻结 `gate_rule` 又明确要求该探针为 true，所以 checker 判 FAIL 是「按冻结仪器正确执行」。
- 修复点：`rev12/legs/scripts/legrun.py`（MANIFEST 覆盖）⇒ **`FIX_REQUIRES_REFREEZE: yes`**。

### 2.4 `G6.17` = checker 仪器缺陷（`split_epoch_commits` 的纪元键）

- 实现：`rev12/checks/check.py:4155` 的 `split_epoch_commits` 只用 `criteria_sha16` 作纪元键
  （docstring 自述「revision 11 and revision 12 share the same criteria bytes by invariant I1,
  so the criteria stamp alone is the epoch key」）。
- 事实：rev11 与 rev12 的 `criteria.json` **逐字节相同**（`f0fa8cf8…`）。first-parent 链上共
  **215** 条 `r84-leg:`：rev12 **84**（freeze `068b66e2`）、rev11 **84**（freeze `7f27eb95`）、
  rev9 **12**（`b0ba4820…`）、rev8 **35**（`a31caaac…`）；后两者 criteria 不同、被正确排除。
- 后果：rev11 的 84 条 `r84-leg:` 被算进本纪元（**168 条**对 **84 行** LEDGER）；rev11 提交里不含
  `rev12/legs/LEDGER.jsonl`，于是报
  `LEDGER history is not append-only: ['7be6a78d (…): LEDGER absent at that commit', …]`。
- `check.py` 在本次 campaign 前后**逐字节未变**（`git rev-parse` 3e1ce0ca 与 936a773c 均为
  `0b93772a…`，`git diff --name-only` 为空）；这是 checker 的**设计缺陷**（设计文档 §D4 只写了
  `criteria_sha16`，未覆盖「同一 criteria 的前一纪元仍在 first-parent 链上」），不是实现偏离设计。
- 修复点：`rev12/checks/check.py`（freeze.json 钉 sha）⇒ **`FIX_REQUIRES_REFREEZE: yes`**；
  纪元键必须改用可区分 rev11/rev12 的键（例如提交带 `freeze=` 时优先用它，或
  `(criteria_sha16, freeze)` 联合键）。

### 2.5 排除 G5.7 / G6.17 后，判决仍是 FAIL

**排除这两项仪器缺陷后，2 个性能门仍 FAIL，`MERGE_ALLOWED` 仍为 false。**

1. `gate_mapping` 第 (1) 步：performance FAIL 或任一 G5 FAIL ⇒ **FAIL**（永不改写）。当前
   performance 已经是 FAIL（B1 + soak），G5.7 与 G6.17 是否被排除都不改变这一步。
2. 两项性能门的输入**不依赖** G5.7/G6.17 的任何产物：复核者用只读 `raw.jsonl` / `soak/` 的独立
   脚本重算，未读取 `payload_probe` 或 LEDGER 历史，得到与 checker 相同的 B1 与 soak 数值
   （复核报告 §3.4）；本判决另行复算的两组数字亦相同。
3. **即使把 soak 按 criteria 正文的「F 臂」读法改判 PASS，B1 单独仍使 `non_inferiority_latency`
   FAIL**（r1 tm10 1.2413、p75 1.5241；r2 tm10 1.1772、p50 1.1229、p75 1.2688，均 >1.10）。
   真实性能 FAIL 足以独立支撑本纪元的 FAIL 判决。
4. 反向不成立：若没有性能 FAIL、只剩 G5.7/G6.17，G5.7 会单独触发 G5 硬 FAIL、G6.17 会落到
   `NOT_PROVEN(NP-VOID)`；但 G5.7 是仪器缺陷，**不应**作为「候选不合格」的理由。本判决不依赖它。

## 3. leg53 裁决：预测量中断，不记 void、不消耗 void 预算

协调者 ratify 的裁定（`h1-json-cursor-f-r2-1`，端口 **25052**）：

| 项 | 值 |
|---|---|
| 性质 | **预测量中断**（pre-measurement interruption），**不是** VOID attempt |
| `void_budget_consumed` | **0**；不产生 `r84-void:` 提交（`r84-void:` 总数 **0**） |
| 终局腿 | 同槽位以 `rerun_index=0` 重跑成功；`void_attempts=[]`、`len(void_attempts)==rerun_index` |
| 证据 1 | `rev12-run/interrupted/INTERRUPTION-leg53.json`（`not_a_void_attempt=true`、`void_budget_consumed=0`） |
| 证据 2 | `rev12-run/interrupted/leg-dir-empty-h1-json-cursor-f-r2-1-20261109T180214Z/` 为**空目录**（`find -type f` = **0** 个文件） |
| 证据 3 | 中断栈 `launcher-stop.json`：`outcome=clean`、`reason=terminal_proof_written`、`unresolved_operations=false`，platform / worker-a / worker-b / authority 退出码全 **0**；HMAC 校验 `mac` 存在且复核者用 `keys/owned-proof.key` 独立重算通过 |
| 证据 4 | 中断栈审计事件：**368 个 `query` + 1 个 `open`**，其余为 bootstrap/管理事件；**没有 `cursor_start` / `cursor_fetch`** ⇒ 停在 fixture 校验/准备阶段，**没有产生 H1 计时样本** |
| 证据 5 | 终局腿 LEDGER 行唯一（`h1-json-cursor-f-r2-1`），时间窗 18:02:23–18:02:52Z，无对应 `r84-void:` 提交 |

**这是判据缺口**：`performance.void_conditions`（9 条）∪ `void_conditions_v84`（V11、V12）=
**11 条闭集**，**外部 kill 不在其中**；`retest_rule` 也只授权 void 条件重跑。因此「同槽位重跑」
在严格文本上属未定义情形，必须由协调者裁定——本判决 ratify 为「预测量中断」：不计槽位尝试、
不消耗重跑预算、不产生 void 提交，终局腿证据有效（H1 门 PASS 不受影响）。

**rev13 必须补「预测量中断」条款**：给出显式判定条件（无任何计时样本、leg 目录未写出证据、
栈干净停止、审计无 `cursor_start`/`cursor_fetch`），并明确它既不记 VOID、也不消耗重跑预算。

## 4. 候选与缺陷 B 的处置

- **候选不合入。** `fix/r82-local-lease-revocation` 的 lease revocation 修复（含 watchdog 本地失效
  方案 ③，`e5607b14…`）**随本纪元不合入 `main`**。本纪元的判决是 FAIL，不产生任何合入授权；
  `main` 保持 `ea63e9f6…`。
- **缺陷 B 仍为 known-gap。** 缺陷 B（本地租约失效窗口内的陈旧读；目标属性：窗口内平台不得返回
  陈旧读、陈旧窗上界仍是一个完整租约 TTL）在 `main` 上**未被修复**，候选修复也未被合入。
  其现状是：正确性缺陷**未修**，等待 rev13 在解决 **B1 性能回归**与**两项仪器缺陷**之后重新评估。
  **不得**声称缺陷 B 已修复、已合入、或已被本纪元闭环。
- 本轮不评价候选：判决只覆盖「本轮 84 腿证据 + 冻结判据」的可合入性；候选的「更快/更慢/可接受」
  不在本判决范围内（B1 的 F/C 回归是待归因项，见 §6）。

## 5. 证据身份与真实性（84/84）

| 项 | 观测 | 证据 |
|---|---|---|
| 腿目录 | **84/84** 存在，与 `plan.txt` 的 leg_id 集合完全一致 | 复核报告 §2.1；`rev12/legs/` |
| 唯一端口 | **84** 个，**25000–25083**，与 plan 一一对应 | 复核报告 §2.1 |
| 二进制身份 | **84/84** 五戳（criteria / criteria_commit / freeze_tree / protocol / freeze_tag_object）与冻结值相同；platform `a51b5725…`、worker `b6952052…`、launcher `10c44c8a…`、fixture `092c2ad7…` | `checker.json` G6.16 / G6.19 PASS |
| 样本量 | F1/L1 125、B1 60、H1 20、W1 20、X1L 200 timed、X1S 3,200 timed（4,000 raw / 16 块）；G2.10 PASS | `checker.json` G2.5 / G2.10 |
| 审计链 | **84/84** `head==tail`、0 gap、0 previous-mismatch，合计 **277,588** 条 | 复核报告 §2.1；G5.2 PASS |
| 失败面 | **0** 个 429 / 5xx / `outcome_unknown` / 503 / `audit_unavailable`；`rejection_reasons_total={}` | G5.1 PASS；复核报告 §2.1 |
| 停止 | **84/84** clean（`terminal_proof_written`、`unresolved_operations=false`、docker stop exit 0、HMAC `true`） | G5.4 PASS |
| 结束态 | **84/84** `session_seats=0` / `active_permits=0` / `unknown_held_permits=0` | G5.3 PASS |
| fixture | **84/84** `complete=true`（201 threads / 8,625 messages / 20,177,069 chars / list_threads 40） | 复核报告 §2.1 |
| void | **0** 个 `r84-void:` 提交；`sum(rerun_index)=0`；`void_attempts` 全空 | G6.14 / G6.15 PASS |
| 工作树 | `rev12` tracked **689**、dirty **0**、tree `f553c4a975f8a5fa82e2a62ed81910f61b82c56f`、`__pycache__`/`.pyc` **0** | `rev12-run/campaign/post-campaign-identity.json` |
| 包外改动 | campaign 只动 `rev12-run/**` 与 `rev12/**`，无 `prototypes/**` 代码改动 | 复核报告 §1.5 |
| 未 push / 未 tag | 无 upstream；`post-campaign-identity.json` 的 `push_detected=false`、`r84_tag_count=0`、`main_sha=ea63e9f6…` | 复核报告 §1.2 |

`RELAXATIONS_FOUND: none` 的核对：冻结路径 diff = **0 字节**（`criteria.json` / `checks/` /
`protocol.md` / `legs/scripts/` 等）；40 个阈值行逐字不变；Gate 0 diff **0** 且未重采；
checker 只产出 `G5.7` 与 `G6.17` 两条 data FAIL、69 条 static 全 PASS；报告中没有
「FAIL 记为 PASS」「NOT_PROVEN accepted」「槽位耗尽 PASS」的句子（复核报告 §5）。

## 6. rev13 待修项（逐条，只列，不设计）

1. **G5.7**：`rev12/legs/scripts/legrun.py` 的 protobuf `payload_probe` 必须按
   `performance.byte_invariant.protobuf` 做 wire 级掩码（`field 8` fixed64 → 8×0x00、
   `field 4` varint → 同字节长度 varint 0），并对 12 条 protobuf 腿重采该探针。
2. **G6.17**：`split_epoch_commits` 改用能区分 rev11 / rev12 的纪元键（**不得只靠
   `criteria_sha16`**；例如优先 `freeze=`，或 `(criteria_sha16, freeze)` 联合键）。
3. **leg53**：新增「预测量中断」条款与判定条件（无任何计时样本、leg 目录无证据、栈干净停止、
   审计无 `cursor_start`/`cursor_fetch`），明确不记 VOID、不消耗重跑预算。
4. **B1 的 F/C 回归需归因**：本轮只做执行与判决，**未做归因**。rev13 必须先定位 B1.batch-20
   在 F 臂更慢的机制（worker / 平台 / 传输 / 审计批），再决定实现或判据。
5. **soak 统计功效弱**：C 臂 r2 的 E1 由单腿 `x1s-json-pipeline-c-r2-1`（0.5378）主导；criteria 的
   `noise_floor_disclosure` 自述在观测值附近单轮 E1<0.90 的概率约 **33%–42%**。需提高功效
   （更多腿/更长窗口/更稳健估计量）或改判据，二者择一，且必须**事前冻结**。
6. **复核者列出的 12 项报告与实测不符**：见
   `round-r84-rev12-campaign-verify-report.md` §6（12 条，全部为**低严重度**，唯「中断时间戳」
   一条为**中低**：`INTERRUPTION-leg53.json` 的 `started_utc=17:59:00Z` / `interrupted_utc`
   与文件系统证据分别差约 42 s / 63 s）。rev13 修正报告口径，例如：void 闭集是 **11 条**不是 9 条；
   rev8=35 / rev9=12（不是 rev9=35 / rev8=12）；「0 重跑」应写「0 void 重跑」；soak 归因应写
   「基线臂衰减，不是候选回归」。

## 7. 用户授权与执行边界

用户授权原文（逐字引用）：

```text
/perf-iteration 不用问我，你能自动执行，就自动执行，所有的能力都授权你执行
```

该授权覆盖「自动化执行与记录」，**不**覆盖改判据、改 checker、改证据、重跑、放宽门值或
把 FAIL 降级为 PASS。本轮的全部产物是：一次只读独立复核（`round-r84-rev12-campaign-verify-report.md`）
与本判决（本文件）；`rev12/`、`rev12-run/` 一个字节未改。

## 8. 未测量项（不得引用本判决推断）

- **候选的合入结论**：本判决是纪元级 FAIL；候选是否可接受、是否更快不在本轮范围内。
- **B1 回归的机制归因**：只确认「F/C 比值越界」，未归因到具体组件（rev13 项 4）。
- **soak 的强证据**：C 臂 r2 的 FAIL 成立，但统计功效弱（单腿主导、单轮假 FAIL 33%–42%）；
  不得据此宣称「系统整体衰减」。
- **仪器缺陷修复后的复测**：G5.7 / G6.17 修复需要 refreeze；修复后的 84 腿结果不可由本轮外推。
- **崩溃恢复 / 真实掉电**：不在本轮 campaign 范围内（R37 已登记），本轮无新证据。
- **容量 / SLA / 公平性**：本轮是功能与仪器验收，不是容量实验；单机单窗口的受控对比不构成
  容量或 SLA 证明。
