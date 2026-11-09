# r84 rev13 判据修订包设计（六项修订）

- 性质：**设计文档，只读分析产物**。本轮未启动任何栈、未做任何测量、未修改仓库任何文件；
  唯一写入是本文件（`.peri/plans/`，被 `.gitignore` 忽略）。
- 对象：`docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/`（rev12 冻结包）
  与其后的 rev12 84 腿 campaign（`rev12-run/`）。
- 范围：**只设计 rev13 判据修订包**。rev12 的纪元判决 `close-with-FAIL` 不得追溯修改；本设计不重跑、
  不改判、不重读任何阈值。
- 输入全部为只读：`$D/rev12/**`、`$D/rev12-run/**`、
  `/private/tmp/r84-rev12-b1-dose-response/{report.md,analysis/*}`、
  `/private/tmp/r84-rev12-b1-dose-verify/report.md`、`/private/tmp/r84-rev12-b1-regime/report.md`。
  后三者为**诊断产物，不是证据**，不得复制进 `docs/`、不得提交、不得作为判据依据引用。

---

## §0 结论摘要

### 0.1 一句话结论

rev13 是**新包**（`rev13/`，由后续执行者创建），六项修订中：

| # | 项 | rev13 的处置 | 是否触及判决语义 |
|---|---|---|---|
| 1 | **G5.7** producer 掩码缺陷 | `legrun.py` 的 `payload_probe` 改为**复用 harness 的 wire 级掩码器**，产出与 `raw.jsonl` 同源的 `masked_sha256` / span 计数 / `mask_spec_id` / 三态 | 否（纯仪器） |
| 2 | **G6.17** 纪元键缺陷 | `split_epoch_commits` 改为 **`(criteria_sha16, freeze)` 联合键**，并新增**路径触达交叉推导**作独立第二判据 | 否（纯仪器，且只收紧） |
| 3 | **leg53 预测量中断** | 新增「预测量中断」条款：**不记 void、不消耗 void 预算、不写 `r84-void:`**；给出五项机器可判谓词 + 上限 + 反滥用 | 否（新增**非测量**类别，不进 void 闭集） |
| 4 | **B1 功效** | **样本量上调**（`b1_samples_per_leg` 60→480，腿数不变）+ **运行点记录**（`syncs/腿` 等，来自既有 `metrics.json`）+ **运行点入框判定**（产生 `NP-FRAME`，永不产生 PASS） | **是**（新增 `NP-FRAME` 出局类别，需协调者 ratify） |
| 5 | **soak 功效** | 腿数冻结 → 无免费功效；改为 **①控制臂归因规则**（仅 F 臂干净时的 C 臂越界 ⇒ `NO_PROVEN(NP-INSTRUMENT)`，不产生 PASS）+ **②预登记的重跑并池化**（用既有 void 预算，判决用两次尝试的并集）+ **③完整披露功效** | **是**（①改标签归属，②改判决所用的样本集合，需 ratify） |
| 6 | **执行者报告口径** | 新增「最小事实清单」：报告由 facts JSON 生成，所有数字必须可追溯到产物字段；checker 新增复核项；禁止手写数字 | 否（报告层） |

### 0.2 三条硬边界（本设计的自证）

1. **前缀零字节改动**：`rev13/criteria.json` 的前 424,455 字节 sha256 必须仍为
   `cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e`（本设计已独立复算）。
2. **40 条阈值字面量零字节改动**：`criteria.json` 第 2422–2461 行（含各行行尾 LF）sha256 必须仍为
   `9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff`（本设计已独立复算，见 §4.1）。
3. **`legs/plan.txt` 零字节改动**：84 腿、端口 25000–25083、`legs_order` 全部不变
   （sha256 `d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1`）。
   ⇒ **rev13 不能靠「加腿」换功效**；B1 只能加样本/腿，soak 只能靠重跑并池化与归因。

### 0.3 六项修订的关键数字（全部本设计独立复算，来源见 §1.3）

- **B1**：rev12 的 per-leg tm10 腿间标准差**已被腿内抽样噪声完全解释**
  （`var(residual)=0.3066 < mean(s_w²)=0.3925` ⇒ `sd_between≈0`），腿内 CV 16.8%（n=60，19 样本/腿时为 9.8% 的
  冻结估计偏低约 1.7×）。因此**加样本/腿（m）比加腿更省**，而 rev13 恰好只能加 m。
  `m=480` 时：真实零效应下单轮误判 FAIL ≈ **2.4%**（rev12 为 23.4%），两轮 ≈ **4.7%**；
  检出 1.20 倍回归的功效 ≈ **99%**；对 1.10 倍回归的功效**恒为 50%**（点估计判据的固有性质，见 §3.1）。
- **soak**：per-leg E1 标准差 **0.2322**，而腿内客户端抽样 SE 仅 **0.0135**（0.3%）⇒ 99.7% 方差是**腿间真实异质**，
  加样本/腿无效。冻结 `k=4` 时，真实零效应下**单轮任一门越界概率 0.44**、两轮 **0.68**；
  真实 10% 衰减（δ=0.90）时单轮检出仅 **0.71**。⇒ soak 门在当前 84 腿计划下**无法被修好**，只能被**如实披露**。
- **运行点**：B1 的 `journal_syncs/腿` 由**既有 `metrics.json` 的 before/after 差**直接可得，无需新仪器：
  rev12 的 8 条 C 腿 36–53（均值 46.0），8 条 F 腿 45–56（均值 51.4）；`appends` 恒 **128**；
  `audit fsync` C 35–39 / F 37–40；`head_checkpoint_attempts` C 31–33 / F 32–33 —— 唯一有系统差别的协变量是
  `journal_syncs`。诊断窗口 C 为 32.5（**未独立复核，只作记录**）。

### 0.4 需要协调者 ratify 的两处（本设计的诚实标记）

rev13 有两处**不只改仪器**，它们改变「判决如何被读出」，因此**必须**在冻结前由协调者明确 ratify，
否则本设计默认降级为「只记录、不门控」：

1. **`NP-FRAME`**（§2.4）：B1 的控制臂运行点出框 ⇒ 该轮不产生 PASS/FAIL，产生 `NP-FRAME`。
   方向上是**收紧**（只可能把 PASS 变成非 PASS），但它会让一个已测出的 FAIL 变成「未测出」，
   归属上对候选有利。
2. **soak 的控制臂归因 + 重跑并池化**（§2.5）：把「C 臂单腿越界」从 FAIL 改判为 `NP-INSTRUMENT`，
   并允许在同一槽位再测一次、用两次尝试的并集判决。

两处的共同理由：rev12 的 FAIL 中，soak 这一项**按判决自己的归因**是「基线臂自身衰减，不是候选回归」。
判据把一个与控制臂健康有关的量当成候选属性，属于**归因错误**而非阈值错误。修订只改归因与样本集合，
**不改任何阈值、不改任何估计量公式、不改任何腿数**。

---

## §1 输入与 rev12 现状

### 1.1 冻结身份（本设计独立复算，与 rev12 判决一致）

| 件 | sha256 | 行/字节 |
|---|---|---|
| `rev12/criteria.json` | `f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff` | 7,357 行 / 432,839 B |
| ↳ 前缀 `[0, 424455)` | `cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e` | 7,263 行 / 424,455 B |
| ↳ 40 条阈值行 2422–2461（含行尾 LF） | `9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff` | 40 行 / 1,240 B |
| `rev12/thresholds.json` = `checks/thresholds.json` | `bf17e9a532b780fc58fd63fb8596c5b2e47cf7b7730bd827dc29c5856df7655e` | 726 行 / 26,162 B |
| `checks/check.py` | `ed2c1aeb1cb3b0f21ec038a6ac121839f4c9d9cc3cd46aec8ba626e7c609c8fa` | 9,021 行 / 470,060 B |
| `checks/second_impl.py` | `591ff6443cf2fb839ba377efd410f3f6fd03da8d418558840410ec7c5d74e76f` | 482 行 / 17,846 B |
| `legs/plan.txt` | `d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1` | 86 行 / 3,663 B |
| `MANIFEST.sha256` | `4ef252559b326fce6474b9901dcfaac8a9976d786b72786a8872fe5c9da72dc8` | 73 行 |
| freeze | `freeze_commit=068b66e20100697aa5250fac876071bed7241121`、`frozen_at_utc=2026-11-09T16:57:00Z`、`freeze_tag_object=absent` | — |

**关键结构事实**（决定 rev13 怎么追加）：

- `criteria.json` 的**最后一个顶层键是 `revision_10`**（起始字节 424,457，1 基）；前缀恰好在 `revision_9` 的收尾
  `\n  }\n` 处截断，紧随其后的分隔符 `,` 在 0 基下标 424,455。⇒ **前缀覆盖到 `revision_9` 为止**；
  `revision_10` 本身就在「可追加尾段」内，但**不得改动**（改动会让 `revision_10` 的记录与 rev12 不再一致）。
  rev13 只能在 `revision_10` 之后**再追加** `revision_11`。
- `revision_10` 的序列化带有一个历史瑕疵：`"revision_10":   {`（冒号后**三个**空格）。rev13 追加时
  必须**逐字节保留** `revision_10` 的整段字节（含该三空格），在它的收尾 `}` 之后插入 `,\n  "revision_11": {`。
- `rev9/rev10/rev11/rev12` 的 criteria 关系：rev9 为 424,457 B（`b0ba4820…`），
  **rev10 / rev11 / rev12 三者字节完全相同**（`f0fa8cf8…`，432,839 B），前缀三者相同（`cf1eb46a…`）。
  这正是 G6.17 缺陷的成因，也是 §2.2 必须用多因子键的**实证依据**。

### 1.2 rev12 判决的 FAIL 构成（只读引用，不重判）

```text
concurrency_x1=PASS  non_inferiority_h1=PASS  non_inferiority_latency=FAIL
retention=PASS       soak=FAIL               write_w1=PASS
VERDICT: FAIL   MERGE_ALLOWED: false   EPOCH_DECISION: close-with-FAIL
FIX_REQUIRES_REFREEZE: yes （G5.7 producer；G6.17 checker）
```

四项 FAIL = 2 个真实性能门（`non_inferiority_latency`=B1、`soak`）+ 2 个仪器门（G5.7、G6.17）。
判决已明确：**排除两项仪器缺陷后判决仍为 FAIL**（B1 的 r1 `tm10=1.2413`、`p75=1.5241` 独立越界）。
本设计与该结论无关，也不依赖它。

### 1.3 本设计对 rev12 证据的独立复算（可复现，全部只读）

以下数字均由本设计从 `rev12/legs/**` 直接重算，**不引用诊断报告**（诊断报告只作方向参考）：

**(a) B1 逐腿统计与方差分解**（`b1-json-pipeline-{c,f}-r{1,2}-{1..4}/raw.jsonl`，`phase=="timed"`，每腿 60 条）

| 轮 | 臂 | 合并 tm10 | 逐腿 tm10 均值 | 逐腿 sd | 逐腿 CV |
|---|---|---:|---:|---:|---:|
| r1 | C | 3.0274 | 3.0637 | 0.7357 | 24.0% |
| r1 | F | 3.7579 | 3.8084 | 0.6377 | 16.8% |
| r2 | C | 3.3265 | 3.3482 | 0.4930 | 14.7% |
| r2 | F | 3.9161 | 3.9216 | 0.1876 | 4.8% |

- 腿内（n=60）tm10 的 bootstrap SE：**0.4193 / 0.6417 / 0.7912**（min/median/max），折算 CV 中位 **16.8%**。
- 二因子（臂 × 轮）残差方差 `0.3066` **小于**腿内抽样方差均值 `0.3925` ⇒ **`sd_between = 0`**
  （χ² 型检验：`Σresid²/mean(s_w²) ≈ 12.5`，df=12）。
  **结论：B1 的 tm10 噪声全部来自腿内抽样，加样本/腿有效、加腿低效。**
- 与冻结文本对照：`rule_b1.mde` 写「逐腿 CV 实测 9.808%（8 腿 × 20 样本）」，与本轮 n=60 实测 16.8% 不符
  —— 冻结 MDE 文本**低估**了真实噪声，这是 B1 变成硬币判据的直接原因（§3.1）。

**(b) 冻结 `rule_b1.mde` 的 p50/p75 CV 也低估约 10×**：本轮 per-leg p50 的腿间 CV ≈ 18.4%(C) / 15.6%(F)，
而冻结文本按 1.736%(n=20) / 3.4% 保守上界来算 MDE。⇒ 「p50 比 ≤1.10」这一条同样接近硬币。

**(c) B1 运行点（由 `metrics.json` 的 before/after 差直接算出，无新仪器）**

| leg | appends | journal syncs | coalesced | audit fsync | checkpoint attempts |
|---|---:|---:|---:|---:|---:|
| c-r1-{1..4} | 128 ×4 | 48 / 36 / 52 / 44 | 80/92/76/84 | 39/35/39/35 | 33/31/33/32 |
| c-r2-{1..4} | 128 ×4 | 44 / 51 / 53 / 40 | 84/77/75/88 | 38/38/37/36 | 33/33/33/31 |
| f-r1-{1..4} | 128 ×4 | 45 / 52 / 49 / 56 | 83/76/79/72 | 38/37/39/38 | 32/33/33/33 |
| f-r2-{1..4} | 128 ×4 | 54 / 52 / 50 / 53 | 74/76/78/75 | 38/40/39/38 | 33/33/32/33 |

- 轮内均值：C **45.0 / 47.0**、F **50.5 / 52.25**（F−C = +5.5 / +5.25，+11~12%）。
- `appends` **16/16 腿恒为 128**、`audit fsync` 与 `checkpoint attempts` 两臂几乎相同
  ⇒ **唯一的系统差别是「128 条追加被打成几批」**。
- 这是**可判据的量**：`journal_syncs/腿` = `after.platform.state_operation_cost.operation_journal_syncs_total`
  − `before.…`（同一 `metrics.json` 内），rev13 不需要新增任何计数器。

**(d) soak 的 E1/E2/E3/R_round（从 `raw.jsonl` + `soak/{summary.json,blocks.jsonl}` 重算）**

| 轮 | 臂 | E1 | E2 | E3 | R_round |
|---|---|---:|---:|---:|---:|
| r1 | C | 0.9971 | 1.0085 | 0.9267 | 1.0721 |
| r1 | F | 1.0942 | 1.1277 | 1.0727 | — |
| r2 | C | **0.8969** | 0.9641 | **0.8557** | 1.1612 |
| r2 | F | 1.0714 | 1.0983 | 1.0448 | — |

- 与 rev12 判决逐位一致（E3 必须用「跨 4 腿的前 3 / 后 3 块共 12 块、块等权」的池化口径；
  用「逐腿 E3 再取均值」会得到 0.9326/0.9039，**是错的口径**）。
- per-leg E1（8 条 C 腿）：`0.7468 1.2325 0.9882 1.0664 0.5378 0.9296 1.1052 1.2836`
  （8 条 F 腿）：`0.8731 1.0917 1.4854 1.0607 1.2065 0.9048 0.9028 1.3793`
- 16 腿 E1 的 **sd = 0.2322**；每腿 8 个客户端的 client-level E1 抽样 SE 中位 **0.0135**
  ⇒ **99.7% 的方差是腿间真实异质**（每腿是一个独立的宿主状态批次）。
- C 臂 r2 的 E1 由单腿 `x1s-json-pipeline-c-r2-1`（E1=0.5378）主导；其余三腿 0.9296/1.1052/1.2836
  —— 与判决的归因一致。

**(e) 审计动作集（决定「预测量中断」的机器谓词）**

| leg | 测量动作 | 固定前置动作 |
|---|---|---|
| `f1-json-pipeline-c-r1-1` | `statement` 129 | `query` 444、`open` 131、`close` 131 |
| `b1-json-pipeline-c-r1-1` | `statement` 1,280 | `query` 444、`open` 66、`close` 66 |
| `h1-json-cursor-c-r1-1` | `cursor_start` 24、`cursor_fetch` 792 | `query` 444、`open` 26、`close` 26 |
| `w1-json-pipeline-c-r1-1` | `statement` 73 | `query` 444、`open` 75、`close` 75 |
| **leg53 中断栈** | **0**（无 `statement`/`cursor_*`） | `query` 368、`open` 1、bootstrap `/v1/*` 8 |

⇒ 预登记的**测量动作闭集** `{statement, cursor_start, cursor_fetch}` 与**非测量动作**
`{query, open, close, /v1/reconcile, /v1/organizations/create, /v1/projects/create, /v1/keys/create, /v1/databases/create}`
可以干净分开：`query` 恒为 444（fixture 校验），leg53 为 368（fixture 校验未跑完）。

**(f) leg53 的三项证据（本设计已逐项核对）**

1. `rev12-run/interrupted/leg-dir-empty-h1-json-cursor-f-r2-1-20261109T180214Z/` **0 个文件**
   （`find -type f` = 0；该目录下唯一文件是同一父目录里的 `INTERRUPTION-leg53.json`）。
2. 中断栈 run dir `/private/tmp/r84-stageA-exec/runs-interrupted/perf-h1-json-cursor-f-r2-1-20261109T180214Z/`
   的 `launcher-stop.json`：`outcome=clean`、`reason=terminal_proof_written`、`unresolved_operations=false`、
   四个子进程 `exit_code=0`，带 `mac`；`keys/owned-proof.key` 为 32 字节**对称** HMAC 密钥。
3. `audit/events.json` 379 条：`query` 368 + `open` 1 + bootstrap 8 + 头锚 2 ⇒ **无任何测量动作**。

**(g) 12 处执行者报告与实测不符**：见 `round-r84-rev12-campaign-verify-report.md` §6，
其中 #4（`INTERRUPTION-leg53.json` 的 `started_utc`/`interrupted_utc` 与文件系统相差 ~42 s / ~63 s）
是唯一「中低」严重度项，其余 11 项为低。§2.6 的口径修订必须能覆盖全部 12 类。

### 1.4 rev12 判据中与本设计相关的原文（逐字引用，作为修订的锚）

- `performance.byte_invariant.protobuf`：`"algorithm": "wire 级 walker：按 tag/length 遍历 StmtResult，
  只改下列字段的**值字节**，tag 与长度字节原样保留"`；`masked_fields` = field 8（fixed64，`8 x 0x00`）、
  field 4（varint，`同字节长度的 varint 0`）。
- `performance.byte_invariant.gate_rule[1]`：`payload_probe.byte_identity.consistent 必须为 true 且
  comparisons >= 2；false ⇒ FAIL；null 或 comparisons < 2 ⇒ NOT_PROVEN(NP-BYTE)`。
- `performance.byte_invariant.span_accounting.check`：`span_count == len(span_keys)`；`span_keys` 只取闭集；
  duration 的 span 数必须等于 execute 数（cursor 为 step 数）。
- `performance.void_conditions`（9 条）+ `performance.void_conditions_v84`（V11、V12）= **11 条闭集**；
  `void_condition_index_note` 固定了索引。
- `performance.rerun_layout.budget`：`max_reruns_per_slot=2`、`max_attempts_per_slot=3`；
  `commit_prefix`：`r84-leg:` / `r84-void:` / `r84-campaign:`；
  **`r84-void:` 不匹配 `rule_8` 的 `r84-leg:` 语法，因此不参与 G6.10 的 per-leg 提交窗口**。
- `performance.preregistration_v84.rule_8_commit_message`：
  `^r84-leg: … criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40})$`
  ⇒ **每条腿提交已经强制携带 `criteria_sha16=` 与 `freeze=` 两个戳**，G6.17 的多因子键**不需要改语法**。
- `performance.statistics.primary_statistic`：10% trimmed mean；`rule_b1.statistics.tm10` 定义
  `k=floor(0.10n)`、取中间 `n-2k` 的均值。
- `performance.b1_pacing.schedule`：`blocks=3 / block_samples=20 / block_pause_seconds=2.0 / warmup=1`；
  `bucket_math`：每样本 22 次准入、每块 441 < 500 令牌；`must_not`：运行时调整块大小或停顿。
- `performance.gates.soak.noise_floor_disclosure`：8 腿 E1 均值 0.9190、腿级 sd 0.0847、4 腿 SE≈0.042，
  `P(单轮 E1<0.90) ≈ 33%–42%`、两轮 34%–45%（**本设计实测更高，见 §3.2**）。

---

## §2 六项修订

> 每条修订的格式：**现状缺陷** → **修订条款原文**（可直接抄进 rev13 的判据/设计文档） →
> **判据函数/伪代码** → **负例（必须转红）** → **风险**。
> 除 §2.4/§2.5 的两处 ratify 项外，所有条款都只改仪器与报告层，**不改任何阈值、不改任何估计量公式**。

### 2.1 G5.7 — producer 的 protobuf `payload_probe` 未按掩码规格执行

#### 2.1.1 现状缺陷（逐行定位）

`rev12/legs/scripts/legrun.py`：

```python
144  if protocol == "protobuf-pipeline":
145      mask = {"excluded": [], "covers": ["status", "body_len_prefix", "response_body"]}
...
191  if protocol == "protobuf-pipeline":
192      masked = len(body).to_bytes(8, "big") + body      # ← 整条 body 取哈希，未解析 wire
193  else:
194      masked = mask_duration(body)                       # ← JSON 走正则掩码
```

三重偏离：

1. **不解析 wire**：直接对整条 body 求 sha256，`query_duration_ms`（field 8，fixed64）每样本不同
   ⇒ 必然得到 3 个不同 sha。
2. **多加了 8 字节长度前缀**（`len(body).to_bytes(8,"big")`）：harness 的
   `runner.py:679 masked_sha = hashlib.sha256(masked)` **没有**长度前缀，因此 probe 的哈希
   与 `raw.jsonl.response_masked_sha256` **不可比**——即使把掩码补上，只要保留前缀就仍然对不上。
3. **`mask.excluded=[]` 与 `masked_fields` 自欺**：`document["masked_fields"] = mask["excluded"]` 会写出
   空列表，读报告的人会以为「本协议无需掩码」，而判据 `byte_invariant.protobuf` 明确要求掩两个字段。

实际数据层不变量是成立的（rev12 判决已核）：12 条 protobuf 腿、**1,500 个 timed 样本**的
`raw.jsonl.response_masked_sha256` **全部单值**、`response_masked_bytes` 全 **40 B**、
`mask_spec_id=r84-v9-mask-1`、span 键全 `field-8-fixed64`。
即 **harness 掩码正确、producer 探针错误**——这是实现偏离自己的规格，不是判据歧义。

#### 2.1.2 修订条款原文（rev13 判据 `revision_11.byte_probe_v13`，可直接抄用）

> **B13-1（单一掩码实现）**：`payload_probe` 的掩码**必须**调用与 harness 同一份实现
> （`legs/scripts/harness/issue28/hrana.py::mask_response`），不得在 producer 内另写一份、
> 不得用正则/子串替换、不得先解析成对象再重新序列化。
> 掩码后的字节**不得**附加任何长度前缀或其它绑定字节：`masked_sha256 := sha256(masked_bytes)`，
> 与 `raw.jsonl.response_masked_sha256` 的定义逐字相同。
>
> **B13-2（每样本必须记录六项）**：每次 probe 采样必须记录
> `status`、`bytes`（未掩码长度）、`masked_bytes`（掩码后长度）、`masked_sha256`、
> `mask_spec_id`、`span_count`、`span_keys`。缺任一项 ⇒ 该探针记录为 `incomplete`，
> `byte_identity` 不得为 `true`。
>
> **B13-3（span 计数必须与独立第二遍一致）**：`span_count == len(span_keys)`；
> `span_keys ⊆ 闭集`（JSON：`{query_duration_ms, last_insert_rowid, baton}`；
> protobuf：`{field-8-fixed64, field-4-varint}`）；
> 且 `span_count` 必须等于 **`checks/check.py` 的独立掩码器**（`mask_proto_body` 的 spans，
> 或对 probe 记录求值的 `_mask_occurrence_problems`）与 **`checks/second_impl.py::masked_sha256_proto`
> 返回的第二个元素（count）**，三者在同一响应字节上必须相等。
> 三者不等 ⇒ **FAIL**（不是 NOT_PROVEN）。
>
> **B13-4（三态，禁止把「没测」读成「通过」）**：
> `comparisons >= 2` 且 `len(distinct_masked) == 1` ⇒ `consistent=true`；
> `comparisons >= 2` 且 `len(distinct_masked) >= 2` ⇒ `consistent=false` ⇒ **FAIL**；
> `comparisons < 2` 或任一采样 `incomplete` ⇒ `consistent=null` ⇒ **NOT_PROVEN(NP-BYTE)**。
>
> **B13-5（按场景预登记期望 span 数）**：
> - `F1.select-1|protobuf-pipeline`：`1 × field-8-fixed64`（1 个 execute entry）；
> - `B1.batch-20|json-pipeline`：`20 × query_duration_ms`（20 个 execute entry）；
> - `W1.insert|json-pipeline`：`1 × query_duration_ms` + `1 × last_insert_rowid`；
> - `F1/L1|json-pipeline`：`1 × query_duration_ms`（`baton` 仅当值是**字符串**才计）；
> - `H1.content-20mb|json-cursor`：`query_duration_ms × step 数`（由 `response_step_count` 独立给出）。
> 实测 span 数 ≠ 期望值 ⇒ **FAIL**（能直接抓到丢 entry / 少 step）。
>
> **B13-6（负向控制必须在自检里活着）**：
> `--self-test` 必须包含四个用例，且每个都能被一次变异转红：
> (a) 两份只有 `query_duration_ms` 不同的 protobuf body ⇒ 掩码后 sha 相同；
> (b) 同上但 field 4 的 varint 长度不同 ⇒ 掩码后**长度不同、sha 不同**（证明掩码保留长度字节）；
> (c) 改动任一**未掩码**字节（行值/列名/状态位）⇒ sha 不同（证明检测能力仍在）；
> (d) 把 `payload_probe` 的掩码替换成 `len(body).to_bytes(8,"big") + body` ⇒ (a) 必须转红。

#### 2.1.3 判据函数

```python
# rev13/legs/scripts/legrun.py
from .harness.issue28 import hrana          # 与 harness 同一份实现

def payload_probe(scenario, protocol, target, fixture, client, samples=3):
    codec = "protobuf" if protocol == "protobuf-pipeline" else "json"
    spec_id = hrana.MASK_SPEC_ID            # "r84-v9-mask-1"
    samples_out = []
    for _ in range(samples):
        raw = <发出与 rev12 完全相同的请求>
        try:
            masked, spans, span_keys = hrana.mask_response(raw.body, codec)
        except hrana.WireShapeError as exc:          # fail-closed，不得吞掉
            samples_out.append({"status": raw.status, "error": f"{type(exc).__name__}: {exc}",
                                "incomplete": True})
            break
        samples_out.append({
            "status": raw.status,
            "bytes": len(raw.body),
            "masked_bytes": len(masked),
            "masked_sha256": sha256_bytes(masked),   # 无长度前缀
            "mask_spec_id": spec_id,
            "span_count": len(spans),
            "span_keys": list(span_keys),
        })
    groups = group_by_masked_sha(samples_out)
    comparisons = sum(len(g) for g in groups.values())
    incomplete = any(s.get("incomplete") for s in samples_out)
    if incomplete or comparisons < 2:
        consistent = None
    else:
        consistent = (len(groups) == 1)
    return {"samples": samples_out, "mask_spec_id": spec_id,
            "distinct_masked": sorted(groups), "comparisons": comparisons,
            "consistent": consistent,
            "expected_spans": expected_spans(scenario, protocol),   # B13-5
            "span_ok": all(s.get("span_count") == expected_spans(scenario, protocol)
                           for s in samples_out if not s.get("incomplete"))}
```

checker 侧（新增复核项 **G5.12**，与 G5.7 并列）：

```python
def g5_12_payload_probe(legs):
    bad = []
    for leg in legs:
        p = leg.meta.get("payload_probe") or {}
        if p.get("mask_spec_id") != "r84-v9-mask-1": bad.append(f"{leg.id}: mask_spec_id")
        if p.get("consistent") is not True:          bad.append(f"{leg.id}: consistent={p.get('consistent')}")
        if int(p.get("comparisons") or 0) < 2:       bad.append(f"{leg.id}: comparisons<2")
        if len(p.get("distinct_masked") or []) != 1: bad.append(f"{leg.id}: {len(p['distinct_masked'])} groups")
        if not p.get("span_ok"):                     bad.append(f"{leg.id}: span count != expected")
        for s in p.get("samples") or []:
            if s.get("incomplete"):                  bad.append(f"{leg.id}: incomplete sample")
            if s.get("span_count") != len(s.get("span_keys") or []):
                bad.append(f"{leg.id}: span_count != len(span_keys)")
    return bad   # 非空 ⇒ G5.12 FAIL
```

#### 2.1.4 负例（必须转红）

| 负例 | 构造 | 期望 |
|---|---|---|
| N1 | 把 `payload_probe` 的掩码还原成 `len(body).to_bytes(8,"big")+body` | `--self-test` 的 B13-6(d) 失败；campaign 的 F1-protobuf 腿 G5.12 至少 1 组 `distinct_masked>=3` ⇒ FAIL |
| N2 | 掩码正确但仍加 8 字节前缀 | `masked_bytes` 比 harness 多 8 ⇒ 与 `raw.jsonl.response_masked_bytes`（40）不符 ⇒ FAIL |
| N3 | 只掩 field 8、不掩 field 4（W1 场景） | W1 的 `span_count=1 != expected 2` ⇒ FAIL |
| N4 | 掩码器在 `ProtoShapeError` 时返回原 body | 采样 `incomplete=true` ⇒ `consistent=null` ⇒ **NP-BYTE**（不得 PASS） |
| N5 | 把 `samples` 从 3 降到 1 | `comparisons=1 < 2` ⇒ NP-BYTE（不得 PASS） |

#### 2.1.5 风险

- **R-2.1.a**：`mask_response` 在 `hrana.py` 里会 `raise` 未知 codec / wire 形状错误。producer 必须
  **fail-closed**（写成 `incomplete`），不能像 rev12 那样被 `except Exception` 之后 `break` 掉、
  让 `distinct_masked` 空着被读成 `true`。rev12 的 docstring 已经承认过这个历史（`NameError` 被吞）。
- **R-2.1.b**：`hrana.py` 在 MANIFEST 里（`legs/scripts/harness/issue28/hrana.py`
  `38a87200f1cbf4bd…`），且 selfcheck S8 要求 vendored 副本与源仓库逐字节相同。
  ⇒ rev13 **不得改 `hrana.py`**（否则 S8 需要新的源仓库 pin）。本修订只调用它，不改它。
- **R-2.1.c**：探针只发 3 个样本（`samples=3`），`comparisons=3 >= 2` 满足门槛，但**统计上不足以**
  发现低频差异（例如 1/20 的样本有 run-dependent 字段）。这不是本修订能解决的（属于 `gate_rule`
  的门槛设计），登记为未闭合项（§6）。

### 2.2 G6.17 — `split_epoch_commits` 的纪元键只有 `criteria_sha16`

#### 2.2.1 现状缺陷

`rev12/checks/check.py:4147-4174`：

```python
def epoch_identity(src):
    criteria = src.criteria_ident["sha256"][:16]
    freeze = (src.freeze_txt_fields.get("freeze_commit") or src.freeze.get("freeze_commit") or "")
    return criteria, freeze

def split_epoch_commits(src, commits):
    """...revision 11 and revision 12 share the same criteria bytes by invariant I1,
    so the criteria stamp alone is the epoch key..."""
    want_criteria, want_freeze = epoch_identity(src)
    for commit in commits:
        criteria, freeze = commit_stamps(commit["body"])
        if criteria == want_criteria:                      # ← 只看 criteria
            this.append(commit)
        elif freeze and want_freeze and freeze == want_freeze:
            conflict.append(...)
    return this, conflict
```

事实链（本设计独立验证）：

| 纪元 | `criteria_sha16` | `freeze` | `r84-leg:` 条数 |
|---|---|---|---:|
| rev8 | `a31caaac7ae7f9c0` | `0de49d9aa7ff5863ca2159becbd603f6364ea9fd` | 35 |
| rev9 | `b0ba48200f155296` | `bda9d3968d2d984eff762503ba2c8a882eaacd46` | 12 |
| rev10 | `f0fa8cf8f7cf3fa1` | （无腿） | 0 |
| rev11 | `f0fa8cf8f7cf3fa1` | `7f27eb95943efdfb8ec84ac9c1cb8b28a84a63d1` | 84 |
| rev12 | `f0fa8cf8f7cf3fa1` | `068b66e20100697aa5250fac876071bed7241121` | 84 |

- rev10/rev11/rev12 的 `criteria.json` **逐字节相同**，因此 `criteria_sha16` 相同。
- 现行实现把 rev11 的 84 条一并算进本纪元（本纪元 168 条 vs LEDGER 84 行），
  于是 `git show <rev11-sha>:rev12/legs/LEDGER.jsonl` 必然 "LEDGER absent at that commit"
  ⇒ `LEDGER history is not append-only` ⇒ G6.17 FAIL。
- 同一函数还被 **G6.14**（`r84-void:` 计数）与 **G6.10/rule_8 语法映射**复用，所以这是**一个函数、三处误判**。
- 该缺陷是**设计缺陷**（rev12 设计文档 §D4 只写了 `criteria_sha16`，并在 §4.1 第 17 行把它预登记为
  「criteria stamp 即纪元键」），不是实现偏离设计。**rev13 必须把这条预登记推翻并说明理由。**

#### 2.2.2 修订条款原文（`revision_11.epoch_key_v13`，可直接抄用）

> **E13-1（纪元键 = 联合键）**：一条 `r84-leg:` / `r84-void:` 提交属于**本纪元**，当且仅当
> 它同时声明了本纪元活判据的 `criteria_sha16` **与** 本纪元的 `freeze=`（40 位）。
> 只满足其一的提交**不属于**本纪元。
> 依据：`preregistration_v84.rule_8_commit_message` 已经**强制**每条腿提交携带这两个戳（锚定 `$`），
> 因此联合键**不需要改提交语法、不需要改 `legs_order`、不需要改任何阈值**。
>
> **E13-2（contradiction 仍是 conflict，且纯收紧）**：声明了本纪元 `freeze=` 但 `criteria_sha16` 不符 ⇒
> 记 `epoch_conflicts` ⇒ **FAIL**（与 rev12 相同，逐字保留）。
>
> **E13-3（被排除者必须被点名，不得静默丢弃）**：
> `criteria_sha16` 相等但 `freeze=` 不等的提交必须进入 `prior_epoch_same_criteria` 名单，
> 并在证据行里打印「`<sha8>` 属同一 criteria 的前一纪元（freeze=`<f12>`），已按联合键排除」。
> 该名单**为空或非空都不影响判定**，但**必须出现在 checker.json 里**。
>
> **E13-4（第二独立推导：路径触达交叉核对）**：除戳之外，checker 必须用**另一条完全独立的证据**
> 推导本纪元的腿提交集合：`git log --first-parent --reverse --format=%H -- <rel_ledger>`，
> 其中 `rel_ledger` 是本纪元 LEDGER 相对仓库根的路径（rev12 为 `rev12/legs/LEDGER.jsonl`，
> rev13 为 `rev13/legs/LEDGER.jsonl`）。断言：
> `set(路径触达提交) == set(本纪元 r84-leg: 提交)`。
> 不等 ⇒ **FAIL**，并打印对称差（前 4 个）。
> 这条判据**不依赖任何提交消息里的戳**，因此即使前一纪元的戳被伪造成与本纪元相同，
> 也不可能通过：它的 blob 在**另一个路径**上。
>
> **E13-5（身份缺失不得退化为旧键）**：若 `freeze_commit` 取不到（`freeze.txt`/`freeze.json` 都缺），
> G6.17 记 **NOT_PROVEN(NP-INSTRUMENT)**，**不得**回落到只用 `criteria_sha16` 的旧行为。
>
> **E13-6（一行一槽位与计数等式不变）**：`len(LEDGER lines) == len(本纪元 r84-leg: 提交)`；
> 第 k 个历史 blob 必须等于最终 LEDGER 的前 k 行；第 k 行的 `leg_id` 必须等于第 k 条提交里的 `leg_id`。
> 这三条（rev12 的 `check.py:4696-4718`）**逐字不动**。

#### 2.2.3 判据函数

```python
EPOCH = namedtuple("Epoch", "criteria_sha16 freeze ledger_rel")

def epoch_identity(src):
    criteria = src.criteria_ident["sha256"][:16]
    freeze = (src.freeze_txt_fields.get("freeze_commit") or src.freeze.get("freeze_commit") or "")
    return criteria, freeze

def split_epoch_commits(src, commits):
    """E13-1..E13-3: 联合键 + 点名排除 + contradiction 仍为 conflict。"""
    want_c, want_f = epoch_identity(src)
    this, conflicts, prior_same_criteria = [], [], []
    for c in commits:
        crit, fz = commit_stamps(c["body"])
        if crit == want_c and (not want_f or fz == want_f):
            this.append(c)
        elif crit == want_c and want_f and fz != want_f:
            prior_same_criteria.append({"sha": c["sha"], "freeze": fz})   # E13-3
        elif fz and want_f and fz == want_f and crit != want_c:
            conflicts.append(...)                                        # E13-2
    src.epoch_prior_same_criteria = prior_same_criteria                  # 写进 checker.json
    return this, conflicts

def g6_17_cross_check(src, repo, rel_ledger, leg_commits):
    """E13-4: 与提交消息完全独立的第二推导。"""
    rc, out, _ = _git(["log", "--first-parent", "--reverse", "--format=%H", "--", rel_ledger], repo)
    if rc != 0:
        return None, "git log -- <rel_ledger> failed => NP-INSTRUMENT"
    touched = [ln.strip() for ln in out.splitlines() if ln.strip()]
    a, b = set(c["sha"] for c in leg_commits), set(touched)
    if a != b:
        return (a ^ b), "path-touch set != stamped set (symmetric diff first 4)"
    return None, "%d commits, both derivations agree" % len(a)
```

`g6_ledger_and_git` 里的 G6.17 段落改为：

```python
epoch_commits, epoch_conflicts = split_epoch_commits(src, commits)
if epoch_conflicts: return [bad("G6.17", "epoch stamp contradiction: ...")]
leg_commits = [(c, m.group("leg")) for c in epoch_commits if (m := re.match(pats[0], c["body"]))]
diff, note = g6_17_cross_check(src, repo, rel_ledger, [c for c, _ in leg_commits])
if diff: return [bad("G6.17", "path-touch cross-check: %s" % note)]
... （以下 4696-4718 的三条断言逐字保留）
```

#### 2.2.4 负例（必须转红）

| 负例 | 构造 | 期望 |
|---|---|---|
| N6 | 造一个仓库：epoch-A 提交 `criteria_sha16=C1 freeze=F1` 并写 `epochs/A/ledger`；epoch-B 提交 `criteria_sha16=C1 freeze=F2` 并写 `epochs/B/ledger`；活判据 `C1/F2` | 只计 B 的提交；A 的进入 `prior_epoch_same_criteria`；G6.17 **PASS** |
| N7 | 同 N6，但把活判据改成 `C1/F1` | 只计 A；B 被排除并点名 |
| N8 | 某条提交 `criteria_sha16=C1 freeze=F1`（活判据 `C1/F2`），其余正确 | 该提交被排除 ⇒ `len(lines)=N` vs `len(leg_commits)=N-1` ⇒ **FAIL**，且 evidence 行明确写「联合键排除」而不是「LEDGER absent」 |
| N9 | 某条提交戳全对，但**不触达** `rel_ledger` | E13-4 对称差非空 ⇒ **FAIL** |
| N10 | 某条提交触达 `rel_ledger`，但消息里 `freeze=` 是上一纪元的 | 同上 ⇒ **FAIL** |
| N11 | 声明本纪元 `freeze=` 但 `criteria_sha16` 是别的值 | E13-2 conflict ⇒ **FAIL**（与 rev12 相同） |
| N12 | 删掉 `freeze.json` 与 `freeze.txt` 的 `freeze_commit` | **NP-INSTRUMENT**，不得 PASS |
| N13 | 把实现回退成 `if crit == want_c` 单独判定（即 rev12 行为），跑 N6 场景 | 168 vs 84 ⇒ **FAIL**（回归测试，用来证明缺陷确实存在过） |

#### 2.2.5 风险

- **R-2.2.a（最大的风险）**：联合键会让「戳写错但腿真跑了」的提交被排除，从而让 G6.17 从
  「计数不符」变成 FAIL——**这是正确的 fail-closed 行为**，但会让一次手误报废整轮。缓解：
  `r84_campaign.py` 的 `message()` 已从 `freeze_commit()` 读取，属于机械生成；
  rev13 必须在**第一条腿之前**做一次 `--dry-run` 并把 84 条消息的 `freeze=` 全部打印核对
  （rev12 的 `r84_campaign.py --dry-run` 已有该能力）。
- **R-2.2.b**：E13-4 依赖 `git log -- <path>`。若某条腿提交只改了 LEDGER 之外的文件
  （例如 `meta.json`），集合就不等。缓解：把断言写成「**集合相等**」并要求 producer 的
  「一腿一提交、一提交一行」不变（rev12 的 `append_ledger` + `commit_ledger` 已经是这个形状，
  且 `commit_ledger` 用 `git commit -- <LEDGER>` 只提交该文件）。
  **不得**把该断言放宽成「包含」。
- **R-2.2.c**：rev13 自己的 `criteria.json` sha256 会与 rev12 不同（因为追加了 `revision_11`），
  所以**即使不做联合键，rev13 也不会再与 rev11/rev12 撞键**。这是巧合，不是修复；
  E13-1 与 E13-4 必须在 rev13 里落地，否则 rev14 一旦按 I1 复用 rev13 的 criteria 字节，
  同样的缺陷会立刻复发（rev10/11/12 就是这样连撞三次的）。
- **R-2.2.d**：`prior_epoch_same_criteria` 是一个新字段，必须进 `checker.json` 的 schema 与
  `dryrun-expectations.json` 的验收项，否则会出现「字段写了但没人看」。

### 2.3 leg53 — 「预测量中断」条款（外部 kill 在计时样本开始前打断）

#### 2.3.1 现状缺陷

- `performance.void_conditions`（9 条）∪ `void_conditions_v84`（V11、V12）= **11 条闭集**，
  **外部 kill 不在其中**；`retest_rule` 也只授权 void 条件重跑。
- rev12 实例：`h1-json-cursor-f-r2-1`（端口 25052，plan 第 53 条）被宿主的后台任务超时杀死，
  legrun 已建目录但未写出任何证据文件；栈存活并继续监听。协调者裁定为「预测量中断」：
  不计槽位尝试、不消耗重跑预算、不产生 void 提交、终局腿证据有效。
- 该裁定**只活在判决正文里**，判据文本没有它 ⇒ 下一轮同一个形状出现时，执行者没有可引用的规则，
  只能再次请示；反过来，若执行者自行按 void 处理，会写出 `r84-void:` 并让
  `sum(rerun_index)` 与 void 提交数不一致（G6.14）——**两条路都不可接受**。
- 该情形的**本质**是：**不存在任何测量结果**。因此它既不是「测了但不可用」（void），
  也不是「测了且不达标」（FAIL），而是「没有发生测量」。判据必须用**无结果的证据**来定义它，
  而不是用「谁杀了进程」来定义。

#### 2.3.2 修订条款原文（`revision_11.premeasurement_interruption_v13`，可直接抄用）

> **I13-1（定义）**：「预测量中断」（pre-measurement interruption, PMI）指某槽位的某次尝试
> **在任何计时样本被记录之前**被本流程之外的信号终止。PMI **不是** void attempt、**不是** FAIL、
> **不消耗** `rerun_layout.budget`、**不写** `r84-void:` 提交、**不改变** 该槽位的 `rerun_index`。
> 该槽位允许在**同一 `rerun_index`** 下重跑，重跑使用 `plan.txt` 分配的同一端口。
>
> **I13-2（五项合取判据，缺一即不是 PMI）**：一次尝试被认定为 PMI，当且仅当下列五项**同时**成立，
> 且每项都必须是**机器可判**的：
>
> - **P1 无证据**：该尝试的腿目录（`legs/<slot>/`，不含 `void/` 与 `interrupted/`）在归档时刻
>   **文件数为 0**（`os.walk` 计数为 0），特别是**不存在 `raw.jsonl`、`meta.json`、`summary.json`**。
>   ⇒ 不可能存在任何计时样本。
> - **P2 无测量动作**：该尝试 run dir 的 `audit/events.json` 中，`payload.event.action` 落进
>   预登记的**测量动作闭集** `{statement, cursor_start, cursor_fetch}` 的记录数为 **0**。
>   （`query`/`open`/`close` 与 bootstrap 的 `/v1/*` 属 fixture 校验与预检，**不计入**；
>   rev12 实测：正常腿 `query` 恒 444、leg53 为 368。）
> - **P3 干净停止**：该 run dir 的 `launcher-stop.json` 满足
>   `outcome=="clean"`、`reason=="terminal_proof_written"`、`unresolved_operations==false`、
>   四个 stage 的 `exit_code` 全为 `0`、且带 `mac` 字段；
>   若能取到 `keys/owned-proof.key`（32 B 对称密钥），本流程**必须**重算 HMAC 并记录
>   `hmac="verified"`；取不到则记 `hmac="attested"`（并在报告里显式降级说明）。
>   **密钥文件本身绝不得复制进证据包**（对称密钥进包等于可以伪造）。
> - **P4 未占槽位**：该槽位的终局 `meta.json` 满足 `rerun_index == len(void_attempts)`，
>   且 `legs/<slot>/void/` 下**没有**该尝试对应的 attempt 目录，且 first-parent 链上**没有**
>   与该 slot 关联的 `r84-void:` 提交。
> - **P5 已声明且时间戳由产物派生**：`interruptions/<slot>/INTERRUPTION.json` 存在，含
>   `not_a_void_attempt=true`、`void_budget_consumed=0`、`slot`、`plan_ordinal`、`port`，
>   且 `started_utc` / `interrupted_utc` **由产物派生**（分别取 `launch.json` 的落盘时间与
>   `launcher-stop.json` 的落盘时间，四舍五入到秒），与 `evidence/` 中对应文件 mtime
>   相差 **≤ 5 s**。手写时间戳不满足本项。
>
> **I13-3（上限与升级）**：每个槽位**至多 1 次** PMI、每轮 campaign **至多 5 次**。
> 超过上限 ⇒ 该槽位/该场景记 **NOT_PROVEN(NP-INSTRUMENT)**，**不得**记 PASS，**不得**记 FAIL。
> PMI 的计数必须出现在 `checker.json` 的 `campaign.interruptions` 与报告首页。
>
> **I13-4（与 void 的关系）**：PMI 与 void 的分界线是**是否存在测量证据**：
> 有 `raw.jsonl` ⇒ 只能按 void 条件判定（11 条闭集）；没有 `raw.jsonl` 且 P2–P5 成立 ⇒ PMI。
> 二者互斥，同一尝试不得同时被记成 PMI 与 void。
>
> **I13-5（证据包必须自足）**：`interruptions/<slot>/` 必须包含
> `INTERRUPTION.json`、`empty-leg-dir/`（归档的空目录）、
> `evidence/{launch.json, launcher-stop.json, launcher-terminal.json, audit-events.jsonl, audit-head.json}`、
> `evidence/SHA256SUMS`（覆盖上述 5 个文件）、`key-sha256.txt`（记录 `owned-proof.key` 的 sha256 与
> 「未入包」声明）。**证据来自 `/tmp` 的中断 run dir 时必须整段复制进包**，
> 不得只写一个悬空路径（rev12 的 `/private/tmp/r84-stageA-exec/runs-interrupted/…` 现已存在，
> 但它不在包里，随时可能消失）。
>
> **I13-6（不得用于淘汰结果）**：PMI 只允许出现在**没有任何结果**的尝试上。
> 任何一次带 `raw.jsonl` 的尝试**永不**适用本条；把有结果的尝试登记成 PMI 属于证据伪造 ⇒ **FAIL**。

#### 2.3.3 判据函数

```python
MEASUREMENT_ACTIONS = {"statement", "cursor_start", "cursor_fetch"}

def classify_interruption(slot_dir, run_dir, ledger_row, void_commit_ids):
    """返回 (kind, reasons)。kind ∈ {"PMI","NOT_PMI"}。"""
    reasons = []

    # P1 无证据
    files = [p for p in Path(slot_dir).rglob("*")
             if p.is_file() and p.parent.name not in ("void", "interrupted")
             and "interrupted" not in p.parts]
    if files: reasons.append("P1: %d evidence file(s) exist" % len(files))

    # P2 无测量动作
    actions = Counter()
    for line in (run_dir / "audit/events.json").read_text().splitlines():
        rec = json.loads(line)
        actions[(rec.get("payload") or {}).get("event", {}).get("action")] += 1
    hits = {a: n for a, n in actions.items() if a in MEASUREMENT_ACTIONS}
    if hits: reasons.append("P2: measurement actions %r" % hits)

    # P3 干净停止
    stop = json.loads((run_dir / "launcher-stop.json").read_text())
    payload = json.loads(stop["payload"])
    if not (payload["outcome"] == "clean"
            and payload["reason"] == "terminal_proof_written"
            and payload["unresolved_operations"] is False
            and all(s["exit_code"] == 0 for s in payload["stages"])
            and stop.get("mac")):
        reasons.append("P3: launcher-stop not clean/proof-bearing")

    # P4 未占槽位
    meta = json.loads((slot_dir / "meta.json").read_text())
    if int(meta["rerun_index"]) != len(meta.get("void_attempts") or []):
        reasons.append("P4: rerun_index != len(void_attempts)")
    if list((slot_dir / "void").glob("attempt-*")) if (slot_dir / "void").is_dir() else []:
        reasons.append("P4: void attempt directory present")
    if void_commit_ids.get(slot_id): reasons.append("P4: r84-void: commit for slot")

    # P5 声明 + 派生时间戳
    decl = json.loads((PKG / "interruptions" / slot_id / "INTERRUPTION.json").read_text())
    for key, src in (("started_utc", "evidence/launch.json"),
                     ("interrupted_utc", "evidence/launcher-stop.json")):
        derived = mtime_utc(PKG / "interruptions" / slot_id / src)
        if abs(parse_utc(decl[key]) - derived) > timedelta(seconds=5):
            reasons.append("P5: %s differs from %s mtime" % (key, src))
    if not (decl.get("not_a_void_attempt") is True and int(decl.get("void_budget_consumed", -1)) == 0):
        reasons.append("P5: declaration flags")

    return ("PMI" if not reasons else "NOT_PMI"), reasons
```

checker 侧新增 **G6.21**（`_group_of("G6.21")=="G6"`，FAIL ⇒ NP-VOID，与其它 G6 项一致）：

```python
def g6_21_interruptions(legs_dir, legs):
    root = Path(legs_dir).parent / "interruptions"
    decls = sorted(root.glob("*/INTERRUPTION.json")) if root.is_dir() else []
    problems = []
    if len(decls) > 5: problems.append("more than 5 interruptions in this campaign")
    for d in decls:
        slot = json.loads(d.read_text())["slot"]
        kind, why = classify_interruption(Path(legs_dir) / slot,
                                          PKG / "interruptions" / slot / "evidence",
                                          ledger_row(slot), void_commits())
        if kind != "PMI": problems.append("%s: not a PMI (%s)" % (slot, why[:2]))
        if count_interruptions(slot) > 1: problems.append("%s: interrupted twice" % slot)
    return problems   # 非空 ⇒ G6.21 FAIL
```

#### 2.3.4 负例（必须转红）

| 负例 | 构造 | 期望 |
|---|---|---|
| N14 | 一次**有** `raw.jsonl` 的失败尝试被登记成 PMI | P1 失败 ⇒ **FAIL**（这是「把真实失败伪装成中断」的唯一入口，必须堵死） |
| N15 | 一次正常运行被 kill，但审计里有 `cursor_start` | P2 失败 ⇒ FAIL（说明它已经开始测量，应走 void 或 FAIL 通道） |
| N16 | PMI 声明里的 `started_utc` 手写成「开跑前 42 s」 | P5 失败 ⇒ FAIL（正是 rev12 复核 #4 的缺陷） |
| N17 | PMI 走了 `r84-void:` 提交 | P4 失败 ⇒ FAIL；同时 G6.14 的 `#void commits != sum(rerun_index)` 也会 FAIL |
| N18 | 同一槽位中断两次 | I13-3 ⇒ FAIL（不得无限重试） |
| N19 | 中断 run dir 已被 `/tmp` 清理，证据链为悬空路径 | I13-5 的 `SHA256SUMS` 缺失 ⇒ FAIL |
| N20 | 对照：完全合法的 leg53 形状（空目录 + 0 测量动作 + clean 栈 + 无 void + 派生时间戳） | **PASS**，且 `checker.json.campaign.interruptions = [{slot, plan_ordinal, port, hmac}]` |

#### 2.3.5 风险

- **R-2.3.a（最大滥用面）**：把 PMI 当「免费的槽位重试」。防护是 P1（无结果）——**没有结果就没有
  可挑选的结果**，所以滥用面等价于「重跑一个什么都没测到的槽位」，这恰是本条的正当用途。
  剩余滥用面是「故意把栈弄挂以换取更好的宿主窗口」——这在 P3 要求 `clean` 停止时已经很难，
  且 I13-3 的上限（1/槽位、5/轮）把它限制成一次性。
- **R-2.3.b**：`owned-proof.key` 是**对称**密钥（32 B）。入包即可伪造 ⇒ I13-5 明确禁止；
  校验降级为 `attested` 时必须写在报告首页，不能悄悄当成 `verified`。
- **R-2.3.c**：P2 依赖审计记录里 `action` 字段的名字。rev12 的四个实测 leg 已确认
  `statement`/`cursor_start`/`cursor_fetch` 是稳定命名；若未来平台改名，P2 会失效并**偏保守**
  （找不到动作 ⇒ 判 PMI），因此必须在 rev13 的 Gate 0 里对每个场景各跑一条腿，
  断言其 `action` 集合**包含** `MEASUREMENT_ACTIONS` 中的至少一个成员；否则 `NP-INSTRUMENT`。
- **R-2.3.d**：本条与 `deviations.md` 的关系：PMI 不是 deviation，是判据内的新类别；
  但**必须**在 `deviations.md` 里留一行指向 I13-1，否则复核者会以为它是事后发明的。

### 2.4 B1 统计功效与运行点

#### 2.4.1 现状缺陷（三件，互相独立）

1. **功效 ≈ 硬币**。rev12 的 B1 点估计判据（`tm10(F)/tm10(C) > 1.10 ⇒ FAIL`）在真实零效应下
   单轮误判率 **23.4%**（2 轮 41.3%），而真实 1.10 倍回归的检出率**恒为 50%**（数学性质，见 §3.1）。
   实测 Δ 只有 +6.7pp / +5.0pp（tail），`tm10` 比 1.2413 / 1.1772；R1 的 tm10 腿级 cluster bootstrap
   95% CI = **[0.938, 1.711]**、R2 = [1.037, 1.429] —— R1 的 CI 含 1.0，判决完全靠点估计越过阈值。
2. **冻结的 MDE 文本把噪声低估了 ~1.7×～10×**：`rule_b1.mde` 写「逐腿 CV 实测 9.808%」，
   本轮 n=60 实测 tm10 腿内 CV **16.8%**；p50 的腿间 CV 实测 15.6%–18.4%，而文本按 1.736%/3.4% 计。
   这解释了为什么「MDE 11.3pp」在实测 Δ 6.7pp 时仍然越界——真实 MDE 远大于 11.3pp。
3. **运行点完全没被记录**。`128 appends/腿` 恒定，但 `journal_syncs/腿` 在 rev12 是 36–53、
   在剂量诊断窗口是 32.5（**未独立复核**）。冻结判据里没有任何字段描述这个差异，于是
   「本轮到底在什么体制下测的」是不可回答的，跨轮/跨窗口可比性无从判断。

> 注：第 3 点的**机制解释**（屏障合并被打散 ⇒ 只在 fsync 主导态显形）只有一份**未独立复核**的
> 探索报告支撑，**不得**作为判据依据。本设计只用两件**已被本设计独立复算**的事实：
> (i) `appends` 恒 128、`audit fsync`/`checkpoint` 两臂相同、`journal_syncs` 两臂差 +11~12%；
> (ii) 诊断窗口的 `journal_syncs` 与 campaign 差 ~1.4×。**其余一律不引用**。

#### 2.4.2 修订条款原文（`revision_11.b1_power_v13`，可直接抄用）

> **S13-1（样本量只上调）**：B1 的**有效**每腿计时样本数从 60 上调到 **480**（`legs_order` 与
> 每臂每轮 4 条腿**不变**）。pacing 只改块数、不改块内结构与块间停顿：
> `blocks = 24`、`block_samples = 20`、`block_pause_seconds = 2.0`、`warmup_samples = 1`、
> `payload_probe` 置于最后一块之后并与上一块间隔 2.0 s。
> 令牌桶账：每样本 22 次准入 ⇒ 每块 441 < 500，**块内仍不触顶**；块间 2.0 s 补满。
> 冻结字面量（`criteria.json:2422-2461` 中的 60 与 4）**逐字保留**，
> 有效值由 `checks/effective_sizes.json` 声明（见 §4.3）；本项是**唯一**被上调的数字。
> **不得**下调任何样本量、腿数、块数或停顿。
>
> **S13-2（必须记录运行点，四个量 + 一个剖面）**：每条 B1 腿的 `meta.json` 必须新增
> `frame` 块，字段全部**由产物直算**（不得手写）：
> `journal_appends_per_leg`、`journal_syncs_per_leg`、`journal_coalesced_per_leg`
> （均取自同一 `metrics.json` 的 `after.platform.state_operation_cost.*` − `before.*`）、
> `audit_fsync_per_leg`、`head_checkpoint_attempts_per_leg`、`host_load_avg1`（起测前与收测后各一次），
> 以及 **`block_profile`**：按 `sample_index` 每 20 个样本一块，逐块给出 `slow_rate`（`>4.0 ms` 占比）
> 与块内 `tm10`。`block_profile` 是**报告项**，不参与任何门禁。
>
> **S13-3（运行点入框判定，产生 NP-FRAME，永不产生 PASS）**：
> 记 `s = frame.journal_syncs_per_leg`。**参考区间**由 rev12 冻结证据的 8 条 C 臂 B1 腿独立重算得到：
> `[36, 53]`（见 §1.3(c)）。**入框带** = `[floor(0.90×36), ceil(1.10×53)] = [32, 59]`。
> 判定只在**控制臂（C）**上做：
> - 每轮 4 条 C 腿的 `s` **全部**落在 `[32, 59]` ⇒ 该轮 `frame=IN`；
> - 任一条 C 腿出带 ⇒ 该轮 `frame=OUT`；
> - **F 臂的 `s` 只记录、永不参与入框判定**（F 的 `s` 是候选的属性，用它来判会掩盖真实回归）。
>
> `frame=OUT` 的轮次：该轮可以按 `rerun_layout` 的既有预算对**该轮的 8 个槽位**各重测一次
> （每个槽位至多 1 次，消耗既有 void/attempt 预算，重测尝试按 void 归档并写 `r84-void:`）；
> 重测后仍 `frame=OUT` ⇒ `non_inferiority_latency` 记为 **NOT_PROVEN(NP-FRAME)**。
> `frame=OUT` 的轮次**必须**仍然报告其 `tm10/p50/p75/tail` 比值与 CI（不得隐藏）。
> 出框判定的入框带、参考样本与派生公式必须在**第一条腿之前**冻结在
> `checks/frame_spec.json`，且该文件进 MANIFEST。
>
> **S13-4（阈值、估计量、判定量一律不变）**：`b1_tm10_ceiling=1.1`、`b1_ci_upper=1.2`、
> `b1_p50_ceiling=1.1`、`b1_p50_ci_upper=1.2`、`b1_p75_ceiling=1.1`、`b1_tail_delta_pp=5.0`、
> `b1_tail_alpha=0.05`、`b1_tail_absolute_ms=4.0` 全部**逐字不变**；
> `tm10` 的定义（`k=floor(0.10n)`、中间 `n-2k` 均值）不变；cluster bootstrap（腿级重采样、
> 2,000 次、seed 20261108、2.5/97.5 线性插值）不变；`p50/p75` 的线性插值公式不变。
> **B1 保留 tm10 作为主判定量**：删掉它属实质放宽（`why_keep_tm10` 的论证逐字保留）。
>
> **S13-5（功效必须写进判据，而不是只在报告里说）**：`revision_11` 必须内嵌一张
> 「零效应误判率 / 各真实比值的检出率」表（§3.1 的表），并写明：
> 「点估计判据对**恰好 1.10 倍**的真实回归，检出率恒为 **50%**，与样本量无关；
> 因此本门在边界的判决是**定义上的硬币**，不得据此宣称候选『满足 ≤1.10』或『不满足』；
> 能支撑结论的最小效应量见下表 `power=0.80` 的列」。报告首页必须打印该行。

#### 2.4.3 判据函数

```python
# ---- S13-2：运行点（由 metrics.json 直算，禁止手写） ----
JOURNAL_KEYS = ("operation_journal_appends_total",
                "operation_journal_syncs_total",
                "operation_journal_coalesced_total")

def frame_block(metrics):
    b, a = metrics["before"], metrics["after"]
    def delta(k):
        return a["platform"]["state_operation_cost"][k] - b["platform"]["state_operation_cost"][k]
    return {
        "journal_appends_per_leg": delta(JOURNAL_KEYS[0]),
        "journal_syncs_per_leg":   delta(JOURNAL_KEYS[1]),
        "journal_coalesced_per_leg": delta(JOURNAL_KEYS[2]),
        "audit_fsync_per_leg": a["platform"]["audit"]["fsync_count"] - b["platform"]["audit"]["fsync_count"],
        "head_checkpoint_attempts_per_leg":
            a["platform"]["audit"]["head_checkpoint_attempts_total"]
            - b["platform"]["audit"]["head_checkpoint_attempts_total"],
    }

# ---- S13-3：入框判定（只对控制臂） ----
def b1_round_frame(legs_of_round, spec):
    lo, hi = spec["band"]                                  # [32, 59]
    control = [l for l in legs_of_round if l.arm == "C"]
    out = [l.leg_id for l in control
           if not (lo <= l.meta["frame"]["journal_syncs_per_leg"] <= hi)]
    return {"frame": "OUT" if out else "IN", "out_of_band": out,
            "band": [lo, hi],
            "control_syncs": [l.meta["frame"]["journal_syncs_per_leg"] for l in control],
            "case_syncs":    [l.meta["frame"]["journal_syncs_per_leg"] for l in legs_of_round
                              if l.arm == "F"]}             # 只报告
```

`b1_round_verdict` 前面插入一层：

```python
def b1_round(rec, frame, thr):
    fails, unmet = b1_round_verdict(rec, thr)               # 逐字不变
    if frame["frame"] == "OUT" and not RETRIED_OK[round_key]:
        return [], {NP_FRAME}                               # 不产生 PASS，也不产生 FAIL
    return fails, unmet
```

并在 `gate_mapping` 之前把 `NP_FRAME` 加入 `statistics_v84.reason_priority` 的**最小元**序列
（与 `NP-VOID / NP-EFFICACY / NP-TAIL / NP-INSTRUMENT` 同级，按冻结序插入；
顺序本身不影响 `MERGE_ALLOWED`，因为任何 NP 都关闭合入通道）。

#### 2.4.4 负例（必须转红）

| 负例 | 构造 | 期望 |
|---|---|---|
| N21 | 把 `effective_sizes.json` 的 B1 样本量改成 30（下调） | checker 启动即 **FAIL**（「override 只允许上调」） |
| N22 | `meta.json` 缺 `frame` 块 | G2 新增项 FAIL，`frame=UNKNOWN` ⇒ `NP-FRAME`（不得 PASS） |
| N23 | C 臂某腿 `journal_syncs_per_leg=28`（出带低侧） | `frame=OUT` ⇒ 该轮 `NP-FRAME`；F 臂比值仍必须被打印 |
| N24 | F 臂 `journal_syncs_per_leg=70`（出带高侧），C 臂全在带内 | `frame=IN`（**不得**因 F 出带而作废——否则会掩盖回归） |
| N25 | 在 `frame=OUT` 的轮次上直接判 PASS | 断言失败：`NP-FRAME` 不得被改写成 PASS |
| N26 | 把 `tm10` 换成 median（改判定量） | `threshold_liveness` 的 L 系列失败（`b1_tm10_ceiling` 不再翻转任何判决） |
| N27 | 把块数改成 8、块内 60（块内 1,320 次准入 > 500 令牌） | Gate 0-B1 的 `rejected_requests_total` 增量非 0 ⇒ 不冻结、不得开跑 |

#### 2.4.5 风险

- **R-2.4.a（最高）**：`frame` 门控会被读成「挑窗口」。本设计的反证有三条，必须写进 `frame_spec.json`：
  (i) 带是**双侧**的，`[32, 59]` 同时拒绝过快与过慢；
  (ii) 带由 rev12 的 8 条 C 腿 ±10% 派生，**剂量诊断窗口的 32.5 落在带内**——即该带**并不能**把
  「F/C 无效应」的窗口排除掉，因此它不是为制造 FAIL 而选的；
  (iii) 判定只用**控制臂**，候选无法移动它。
  但残余风险仍在：若未来有人把带收窄到 `[40, 56]`，就会把快窗口排除——**这是明确禁止的**，
  因为 §4 的 `frame_spec.json` 差额检查会把「带比 rev12 派生值更窄」判为 FAIL。
- **R-2.4.b**：`m 60→480` 会改变**估计量的含义**：rev12 的 tm10 是「前 60 个样本（3 块）」的平均，
  rev13 是「前 480 个样本（24 块）」的平均。campaign 实测块剖面显示 slow 率在块 0 约
  10–20%、块 1–2 升到 20–55%（16/16 腿块 0 最低）。⇒ 新估计量偏向**稳态**。
  **两臂同等偏移，比值不受影响**，但绝对 ms 不可与 rev12 直接比较。必须在报告里写死这一点。
- **R-2.4.c**：块数 24 × 2 s = 46 s 停顿/腿，16 腿 ≈ +12 min。若宿主在长 leg 内漂移，
  同一轮内 C 与 F 的块时间跨度不同（C 先测、F 后测），可能引入时间趋势。缓解：
  每轮的腿序已由 `plan.txt` 固定为 C,F,F,C（r1）与 F,C,C,F（r2）等交错形状，
  且 S13-2 的 `block_profile` 可以让复核者看见趋势。**不得**为此改动腿序。

### 2.5 soak 统计功效

#### 2.5.1 现状缺陷（用本设计自己的数值，不用判据自述的乐观值）

- 冻结自述：`P(单轮 E1<0.90) ≈ 33%–42%`，两轮 34%–45%。
- **本设计实测（从 16 条 X1S 腿重采样，k=4/臂，E1/E2/E3 三口径 × 两臂 + R_round）**：
  单轮**任一口径越界**概率 **0.44**，两轮 **0.68**。
- 判别力：真实 δ=0.90 的全臂衰减，单轮检出仅 **0.71**（两轮 0.91）；
  δ=0.95 时单轮 **0.56**。⇒ 该门**几乎无法区分「无衰减」与「10% 衰减」**。
- 结构原因（本设计独立复算）：per-leg E1 的 sd **0.2322**，而腿内 8 个客户端的抽样 SE 只有
  **0.0135** ⇒ **99.7% 的方差是腿间真实异质**。因此：
  - **加样本/腿完全无效**（`x1s_timed_requests_per_leg=3200` 且 E1 只用每客户端首/尾 80 条，
    加长窗口不增加任何被用到的信息）；
  - **只能加腿**，而 `legs_order` 在 rev13 冻结 ⇒ 无免费功效。
- 单腿主导：C 臂 r2 的 E1 由 `x1s-json-pipeline-c-r2-1`（0.5378）主导。该腿 E1 的
  client-level sd 只有 0.0302（SE 0.0107），说明**这不是抽样噪声，而是该腿所在批次的宿主状态**。

#### 2.5.2 修订条款原文（`revision_11.soak_power_v13`，可直接抄用）

> **K13-1（估计量与阈值一律不变）**：E1/E2/E3 的定义、窗口（每客户端第 1–80 / 321–400 条计时请求）、
> `soak_decay_floor=0.90`、`soak_fc_floor=0.90`、两臂判定（R-7）、记录级分类先行、
> errors_clause、pacing（8 客户端 × 500 请求、100 预热 + 400 计时、块间 1.2 s）**全部逐字不变**。
> 本节**不引入任何新阈值**。
>
> **K13-2（必须报告逐腿分解与杠杆）**：每轮必须报告
> `per_leg[arm] = {E1, E2, E3, R_leg}`、`leave_one_out[arm][estimator]`（去掉该腿后的口径值）、
> `single_leg_driver`（布尔）与 `driver_leg`。判据：
> 存在恰好一条腿 ℓ，使得「去掉 ℓ 后该 (arm, estimator) 从 <0.90 变为 ≥0.90」，
> 且不存在其它腿具有同样效果 ⇒ `single_leg_driver=true`、`driver_leg=ℓ`。
> 该字段**不影响判定**，只进报告与 `checker.json`。
>
> **K13-3（控制臂归因规则：FAIL → NP-INSTRUMENT，永不 → PASS）**：
> 若某轮的**全部**越界单元都在 **C 臂**（即 `F` 臂的 E1/E2/E3 与 `R_round` 全部 ≥0.90），
> 则该轮记为 `instrument_limited`，`soak` 门取 **NOT_PROVEN(NP-INSTRUMENT)**，
> **不得**记 FAIL、**不得**记 PASS。
> 反向永不成立：只要 **F 臂**任一单元越界，一律按冻结规则判 **FAIL**，不受本条影响。
> 理由：C 臂与候选无关，它的衰减是对**测量环境**的陈述，不是对候选的陈述
> （rev12 判决 §2.2 的归因原文即「基线臂自身的衰减，不是候选回归」）。
>
> **K13-4（重跑并池化：不得用一次重测替换一次失败）**：
> 当 K13-3 的形态出现时，允许对该轮的 8 个槽位各再测一次（使用 `rerun_layout` 的既有预算；
> 每次都按 void 归档并写 `r84-void:`）。**判决必须使用该轮两次尝试的全部有效腿的并集**
> （4+4=8 条/臂），**不得**只用第二次尝试、**不得**丢弃第一次的腿。
> 池化后的估计量与 K13-1 完全相同，只是腿数从 4 变 8。
> 若两次尝试后仍越界 ⇒ 按 K13-3 记 NP-INSTRUMENT（C 臂）或 FAIL（F 臂）。
>
> **K13-5（功效必须被印刷）**：`revision_11` 必须内嵌 §3.2 的表，并写明
> 「在 `legs_order` 冻结、k=4 的前提下，本门在真实零效应下的两轮非 PASS 概率为 **0.68**（不池化）
> / **0.56**（K13-4 池化）；在真实 10% 衰减下检出率 0.91/0.90。
> ⇒ **soak 的 PASS 是强证据，soak 的 FAIL 不是**；任何 soak FAIL 必须在报告中被标注
> 为『低功效判据下的越界』，且只有当 **F 臂**越界时才可以被引用为候选回归。」

#### 2.5.3 判据函数

```python
def soak_round(decays, round_ratio, per_leg, thr):
    fails = soak_round_verdict(decays, round_ratio, thr)          # 逐字不变
    lev = single_leg_leverage(per_leg)                            # K13-2
    case_clean = (decays["F"]["E1"] >= thr["soak_decay_floor"]
                  and decays["F"]["E2"] >= thr["soak_decay_floor"]
                  and decays["F"]["E3"] >= thr["soak_decay_floor"]
                  and round_ratio >= thr["soak_fc_floor"])
    control_failed = any(decays["C"][k] < thr["soak_decay_floor"] for k in ("E1","E2","E3"))
    if fails and case_clean and control_failed:
        return {"label": NOT_PROVEN_NP_INSTRUMENT, "fails": fails, "leverage": lev,
                "action": "retry_round_and_pool"}                 # K13-3 + K13-4
    return {"label": "FAIL" if fails else "PASS", "fails": fails, "leverage": lev}

def pooled_round_estimators(all_attempts_legs):
    """K13-4：把该轮两次尝试的腿并起来重算 —— 公式与 K13-1 完全相同。"""
    legs = [l for l in all_attempts_legs if l.status != "FAIL" and l.status != "VOID"]
    return {"E1": decay_E1(legs), "E2": decay_E2(legs), "E3": decay_E3(legs)}
```

#### 2.5.4 负例（必须转红）

| 负例 | 构造 | 期望 |
|---|---|---|
| N28 | F 臂 E1=0.88、C 臂全过 | **FAIL**（K13-3 的反向永不成立） |
| N29 | 两臂都越界 | **FAIL**（不得归因为 instrument） |
| N30 | C 臂越界但 F 臂也越界一条 | **FAIL**（`case_clean` 不成立） |
| N31 | 重跑后只用第二次尝试的 4 条腿判决 | 断言失败：`pooled` 必须包含两次尝试的全部 8 条腿（用腿集合相等校验） |
| N32 | 重跑后丢弃第一次的腿（`void/attempt-0` 被删） | G6.14 的 `void_attempts[*].raw_sha256` 锚失败 ⇒ FAIL |
| N33 | 用 K13-3 把一次 C 臂越界直接改成 PASS | 断言失败：只能是 `NP-INSTRUMENT` |
| N34 | 连续 3 次重跑同一轮直到 PASS | 预算 `max_reruns_per_slot=2` ⇒ 第 3 次不可达；checker 断言「每槽位重测次数 ≤2」 |

#### 2.5.5 风险

- **R-2.5.a（最高）**：K13-3 是**标签层面的放宽**（FAIL → NP-INSTRUMENT）。它对
  `MERGE_ALLOWED` **没有影响**（`gate_mapping` 第 (5) 步：任何 NOT_PROVEN 都关闭合入通道，本设计已核对
  `check.py:6084-6140`），因此不会让任何候选被放行；但它会让报告不再写「FAIL」。
  ⇒ 必须在报告首页同时打印「越界值 + F 臂值 + 归因」，并且**禁止**在任何下游文档里把
  `NP-INSTRUMENT` 写成「通过」。
- **R-2.5.b**：K13-4 的池化假设两次尝试**可交换**。若第一次与第二次处于不同宿主状态，池化会
  混合两个体制。缓解：`frame`（§2.4 S13-2）必须对 X1S 腿也记录（同一套 `metrics.json` 差），
  并在池化时报告两次尝试的 `journal_syncs/腿` 差异；若差异 >20%，池化记为**不可交换**并降级为
  `NP-INSTRUMENT`（不判 PASS/FAIL）。
- **R-2.5.c**：本修订**没有**提高 soak 的检出功效（0.914→0.895，略降）。这是必须承认的代价：
  池化用「更多腿、更宽时间窗」换「更低的假 FAIL」。若协调者更看重检出，应选「不池化、
  只做 K13-3 归因」的变体（假 FAIL 0.68 不变，但标签更准）。
- **R-2.5.d**：`x1s_legs_per_arm_per_round=4` 是冻结字面量，**不得**改成 8；
  K13-4 的「8 条腿」是**两次尝试各 4 条**的并集，不是「一轮 8 条腿」。这两者在
  `legs_order`、LEDGER 行数（84）、`sum(rerun_index)` 上的表现完全不同，必须写清楚。

### 2.6 执行者报告口径 — 「最小事实清单」

#### 2.6.1 现状缺陷（12 类，来自独立复核 §6）

rev12 的 `rev12-run/campaign/campaign-report.md` 由 `make_report.py` 生成，但**正文里仍有大量手写段落**，
且 `INTERRUPTION-leg53.json` 是手写的。结果是 12 处「报告与实测不符」（全部低严重度，1 处中低）：

| # | 类别 | 错法 | 根因 |
|---|---|---|---|
| 1 | 闭集条数 | 「9 条 void_conditions」 | 从 `performance.void_conditions` 直接数，漏了 `_v84` 的 2 条 |
| 2 | 纪元普查 | rev8/rev9 的 35/12 写反 | 手抄 |
| 3 | 重跑术语 | 「0 重跑」 | 没区分 void 重跑与 PMI 重跑 |
| 4 | **时间戳** | `started_utc`/`interrupted_utc` 与文件系统差 42 s / 63 s | **手写时间** |
| 5 | 未跟踪文件归类 | 「48 条全在 rev9/legs 与新证据」 | 手数 |
| 6 | 未披露事件 | leg 1 的 preflight 失败 + 84 个 run 目录归档未写进报告 | 日志未进 facts |
| 7 | checker 披露文本过期 | U-1/U-2 说文件不存在 / 有个不存在的 sha | 披露文本与实现脱节 |
| 8 | 继承声明与实现不符 | INHERITANCE 说「解析路径未变」，实际 `_mask_occurrence_problems` 收紧了 | 手写「未变」 |
| 9 | soak 归因 | 「真实性能判决」未说失败在 C 臂 | 手写归因 |
| 10 | 展示层混淆 | 把 G5.7 的 note 追加进 performance evidence | 手工拼接 |
| 11 | freeze 声明漏列 | `rev12_changes` 漏了 `split_epoch_commits` 的作用域变更 | 手写变更清单 |
| 12 | 表述不完整 | 「判据真正要求的字段是 `response_masked_sha256`」 | 漏了 span/`mask_spec_id`/三态 |

**共性**：报告层允许「手写数字与手写因果」，而 checker 只校验结构化产物。
⇒ 只要报告是人工撰写的，这类缺陷会**每一轮复发**。

#### 2.6.2 修订条款原文（`revision_11.report_caliber_v13`，可直接抄用）

> **P13-1（报告必须 100% 由模板 + facts 生成）**：`campaign-report.md` **不得**手工编辑。
> 它必须由 `make_report.py --facts <facts.json> --template <template.md> --out <report.md>` 生成；
> `template.md` 只允许固定散文与占位符 `{{fact:path}}`，**不得**含任何字面数字
> （日期/路径/端口除外，且端口必须来自 `plan.txt`）。
> checker 必须**重跑生成器**到临时目录，并要求与包内 `campaign-report.md` **逐字节相等**；
> 不等 ⇒ **FAIL**（`G8.2`）。
>
> **P13-2（最小事实清单：以下 24 个字段必须存在且由产物直出）**：
>
> | 分类 | 字段 | 来源（不得手写） |
> |---|---|---|
> | 身份 | `identity.criteria_sha256/lines/bytes`、`identity.criteria_prefix_sha256` | 文件直算 |
> | 身份 | `identity.freeze_commit`、`frozen_at_utc`、`freeze_tag_object` | `freeze.txt` |
> | 身份 | `identity.package_commit`、`evidence_head` | `git rev-parse` |
> | 身份 | `identity.binaries.{platform,worker,launcher,fixture}_sha256` | 文件直算 |
> | 判据 | `criteria.void_conditions_count`（= `len(void_conditions) + len(void_conditions_v84)`） | criteria |
> | 判据 | `criteria.fail_conditions_count`、`criteria.not_proven_reason_set` | criteria |
> | 判据 | `criteria.threshold_literals_sha256` | `criteria.json:2422-2461` 直算 |
> | 纪元 | `epochs[].{name, criteria_sha16, freeze, leg_commits, legs_in_ledger}` | git + LEDGER |
> | 腿 | `legs[].{leg_id, scenario, arm, round, index, port, status, rerun_index, void_attempts, samples, p50_ms, p95_ms, rows, response_bytes, masked_sha_distinct, masked_bytes, entry_bad, audit_records, audit_ok, stop_clean, commit}` | `meta.json`/`raw.jsonl`/`summary.json`/`leg-verify.json` |
> | 重跑 | `reruns.{void_reruns, pmi_reruns, attempts_total, slots_exhausted}` | `reruns.json` + `interruptions/` |
> | 中断 | `interruptions[].{slot, plan_ordinal, port, started_utc, interrupted_utc, hmac, measurement_actions}` | `INTERRUPTION.json` + 派生产物 |
> | 门 | `gates.<6 门>.{label, evidence_lines, np_reasons}` | `checker.json` 原样 |
> | 判决 | `verdict.{label, merge_allowed, exit_semantics, relaxations_found}` | `checker.json` 原样 |
> | 不变量 | `invariants.{audit_chain_ok, seats_zero, permits_zero, no_429, no_5xx, no_outcome_unknown, fixture_complete, clean_stop}` | 逐腿聚合 |
> | 功效 | `power.b1.{sd_log, p_fail_null, power_at_1_10, power_at_1_20, achieved_ci_width}`、`power.soak.{p_nonpass_null, detection_at_0_95, detection_at_0_90}` | **由本设计 §3 的公式在冻结参数上重算**（不得引用本设计的字面表） |
> | 体制 | `frame.b1[].{round, control_syncs, case_syncs, band, frame}` | `metrics.json` 差 |
> | 归因 | `attribution.soak.{failing_cells, case_clean, single_leg_driver, driver_leg}` | K13-2/K13-3 |
> | 变更 | `changes.checker[]` / `changes.drivers[]`（文件 + 旧/新 sha + 一句话） | `git diff --name-only` + sha |
> | 披露 | `unimplemented[]` | checker 的 `UNIMPLEMENTED` 列表原样 |
> | 环境 | `host.{load_avg1_before, load_avg1_after, os, arch}` | 实测采样 |
> | 事件 | `events[].{utc, kind, detail}`（preflight 失败、目录归档、外部中断…） | `live.log` 解析 |
>
> **P13-3（哪些字段必须由 checker 复核，不得由 producer 自报）**：
> `criteria.*`、`epochs[*].leg_commits`、`gates.*`、`verdict.*`、`invariants.*`、`changes.checker[*].sha256`、
> `legs[*].{audit_ok, entry_bad, masked_sha_distinct, masked_bytes}` —— 这些都必须在 `checker.json` 里
> **独立计算**一份，`make_report.py` 只允许读 `checker.json`，不得从 `meta.json` 回填。
> 语料中「执行者自报 = 实测」的项（84/84 腿、审计链、seats/permits）本轮恰好一致，但这不能作为设计依赖。
>
> **P13-4（禁止手写的断言）**：以下句式**禁止**出现在模板散文里，必须由 facts 渲染：
> 「X 条 void 条件」「rev{8,9,10,11,12} 的 N 条腿」「0 重跑」「未改动 / 未变更」「真实性能 FAIL」
> 「无影响」「与上一轮相同」。渲染时必须带出来源字段名（例如
> `{{fact:criteria.void_conditions_count}} 条（9 base ∪ V11/V12）`）。
>
> **P13-5（归因必须与标签分离）**：报告首页必须分两行打印：
> `GATE non_inferiority_latency = FAIL`（来自 checker）与
> `ATTRIBUTION: <哪个臂、哪几个单元、是否 single_leg_driver>`（来自 facts 的 `attribution`）。
> 两者不得合并成一句。

#### 2.6.3 判据函数

```python
def g8_2_report_reproducible(pkg, facts_path, template_path, report_path):
    """P13-1：重跑生成器，逐字节比较。"""
    with tempfile.TemporaryDirectory(prefix="r84v13-report-") as tmp:
        out = Path(tmp) / "campaign-report.md"
        rc = subprocess.run([sys.executable, str(pkg / "legs/scripts/make_report.py"),
                             "--facts", str(facts_path), "--template", str(template_path),
                             "--out", str(out)], capture_output=True)
        if rc.returncode != 0:
            return ["G8.2: generator failed: %s" % rc.stderr.decode()[-200:]]
        if out.read_bytes() != Path(report_path).read_bytes():
            return ["G8.2: report is not byte-identical to the regenerated output"]
    return []

def g8_3_no_free_digits(template_text):
    """P13-1/P13-4：模板散文里不得出现裸数字（日期/路径/端口白名单）。"""
    allowed = re.compile(r"(20\d\d-\d\d-\d\dT[\d:]+Z|250\d\d|v\d\.\d\.\d|R\d+|G\d+\.\d+|rev\d+)")
    bad = []
    for line in template_text.splitlines():
        if line.strip().startswith("{{fact:") or line.strip().startswith("#"):
            continue
        for token in re.findall(r"\d+(?:\.\d+)?", allowed.sub("", line)):
            bad.append(token)
    return bad      # 非空 ⇒ G8.3 FAIL
```

#### 2.6.4 负例（必须转红）

| 负例 | 构造 | 期望 |
|---|---|---|
| N35 | 在 `campaign-report.md` 里手改一个数字 | G8.2 逐字节不等 ⇒ FAIL |
| N36 | 模板散文写死「9 条 void 条件」 | G8.3 抓到裸数字 ⇒ FAIL；且 `criteria.void_conditions_count` 实际为 11 |
| N37 | `INTERRUPTION.json` 的时间戳手写 | §2.3 的 P5 ⇒ FAIL（与本条互补） |
| N38 | `changes.checker[]` 漏列一个改了 sha 的文件 | `git diff --name-only` 与 facts 的集合不等 ⇒ FAIL |
| N39 | 把 soak 的 ATTRIBUTION 行省略 | P13-5 断言失败 |
| N40 | `unimplemented[]` 手写转述而非原样 | 与 checker 的 `UNIMPLEMENTED` 逐项比对不等 ⇒ FAIL |

#### 2.6.5 风险

- **R-2.6.a**：模板化会牺牲叙述自由度。缓解：模板允许任意散文，只禁止**裸数字**与
  P13-4 的六个句式；事实由占位符注入。
- **R-2.6.b**：G8.2 要求生成器确定性（无时间戳、无字典序随机）。生成器**不得**写入
  `generated_utc` 之类的字段到报告正文；若需要，必须来自 facts。
- **R-2.6.c**：`power.*` 字段要求「由公式重算」而不是抄本设计的表——这是为了在
  `m` 或 `k` 最终确定后自动得到正确数字，避免「表是 m=480 的、实际跑了 m=240」这类错配。

---

## §3 功效计算与样本量

> 本节所有数字都能从 rev12 的冻结证据**重算**（§1.3），或由下式在冻结参数上重算。
> 计算全部是纯 Python、无第三方库（与仓库的 `cluster_bootstrap_ratio` 一致）。

### 3.1 B1：模型、公式与表

#### 3.1.1 方差模型（由 §1.3(a) 的实测支撑）

- 腿内（n 个计时样本）tm10 的抽样 CV：`CV_leg(n) = CV_leg(60) · sqrt(60/n)`，实测 `CV_leg(60)=0.168`。
- 腿间真实方差：实测 `sd_between ≈ 0`（`var(residual)=0.3066 < mean(s_w²)=0.3925`）。
- 每臂每轮 k=4 腿的合并 tm10：`CV_arm = CV_leg(n)/sqrt(k)`。
- 两臂独立 ⇒ 比值的对数标准差：`sd_log = sqrt(2) · CV_arm`。
- 偏差项：bootstrap 只有 4 个 cluster，实际 `sd_log` 比理论高 10%–15%（实测 0.131 vs 0.119）。
  **下表一律用实测/放大后的值，保守。**

#### 3.1.2 判定概率（点估计判据）

```
P(FAIL | 真实比值 δ)   = 1 − Φ( (ln 1.10 − ln δ) / sd_log )
P(PASS | δ)            ≈ Φ( min( ln 1.10 , ln 1.20 − 1.96·sd_log ) / sd_log )     # 忽略 CI 宽度的随机性
P(NP-EFFICACY | δ)     = 1 − P(FAIL) − P(PASS)
```

**关键性质**：`δ = 1.10` 时 `ln 1.10 − ln 1.10 = 0` ⇒ **`P(FAIL) = 0.50`，与样本量无关**。
这不是 bug，是「点估计 + 固定边距」判据的**定义性后果**：在边界上判决是硬币。
⇒ rev13 **不能**通过加样本把这条门的边界判决变成确定判决；它能做的是（a）把**远离边界**的
判决变得可靠，（b）把零效应下的误判率降下来，（c）把这一点写进判据（S13-5）。

#### 3.1.3 表（k=4 固定，m 为每腿计时样本数）

| m | sd_log | **P(FAIL\|δ=1)** 单轮 | 两轮 | **P(PASS\|δ=1)** 单轮 | 两轮 | power@1.15 | power@1.20 | power@1.30 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **60（rev12）** | 0.131 [注] | **0.233** | **0.413** | 0.285 | 0.081 | 0.633 | 0.747 | 0.899 |
| 120 | 0.097 | 0.163 | 0.299 | 0.468 | 0.219 | 0.677 | 0.815 | 0.958 |
| **240（最低可接受）** | 0.068 | **0.081** | **0.155** | 0.765 | 0.585 | 0.744 | 0.900 | 0.993 |
| **480（推荐）** | 0.048 | **0.024** | **0.047** | 0.967 | 0.935 | 0.823 | 0.965 | 1.000 |

[注] `sd_log` 的实测值在两轮之间不同：R1 的 tm10 cluster-bootstrap CI 为 `[0.938, 1.711]`
⇒ `sd_log≈0.153`；R2 的 CI 为 `[1.037, 1.429]` ⇒ `sd_log≈0.082`。表里统一取
**0.131**（重采样 C 池的经验值，介于两者之间、偏保守）。⇒ 「m=60 下 B1 几乎不可 PASS」
这个结论在 `sd_log∈[0.082,0.153]` 全区间都成立：`exp(1.96×0.082)=1.175 ≤ 1.20` 只在最乐观端勉强可满足，
而 R1 端 `exp(1.96×0.153)=1.350` 完全不可满足。

读法（这三条必须进判据）：

1. **rev12 的真实零效应误判率是 23.3%/轮、41.3%/两轮** —— 与 soak 同级，只是没人算过。
2. **rev12 在真实零效应下只有 28.5% 的概率能拿到 PASS**（两轮 8.1%）：因为 4 腿时
   `exp(1.96×0.131)=1.293 > 1.20`，**CI 上界条款几乎必然触发** ⇒ `NP-EFFICACY`。
   =⇒ **在 m=60 下，B1 这道门实际上是不可通过的**。这是比「功效不足」更严重的缺陷。
3. `m=240` 是**最低可接受**：`exp(1.96×0.068)=1.143 ≤ 1.20`，CI 条款首次可满足；
   零效应 PASS 率 58.5%（两轮），误判 15.5%（两轮）。
   `m=480` 让 PASS 率到 93.5%、误判 4.7%，是本设计推荐值（成本见 §3.1.4）。

#### 3.1.4 尾率条款（`tail_rate(F) − tail_rate(C) ≥ +5pp 且单侧 Fisher p < 0.05`）

基线 `p_C = 0.269`（129/480，§1.3），每臂每轮 `n = 4m`：

```
MDE(80%) = (z_{0.95} + z_{0.80}) · sqrt(2 · p_C (1−p_C) / n) = 2.486 · sqrt(2·0.269·0.731 / n)
```

| m | n/臂/轮 | MDE(80%) | power @ +5pp | power @ +6.7pp（rev12 实测 Δ） |
|---:|---:|---:|---:|---:|
| 60 | 240 | 10.1pp | 0.341 | **0.492**（= 判决所说的「约 50% 功效」） |
| 240 | 960 | 5.0pp | 0.796 | 0.946 |
| 480 | 1,920 | 3.6pp | 0.968 | 0.998 |

⇒ `m=480` 把尾率条款从「几乎无效」变成「能测 3.6pp」。

#### 3.1.5 成本

每样本 = 20 条 pipeline 语句；rev12 的 60 样本 ≈ 1.5 s 计时 + 2×2.0 s 停顿 ≈ 5.5 s/腿。
`m=480` ⇒ 24 块 × 20 样本 ≈ 12 s 计时 + 23×2.0 s 停顿 ≈ 58 s/腿；16 条 B1 腿 **+14 min**。
`m=240` ⇒ 12 块 ≈ 6 s + 11×2.0 s ≈ 28 s/腿；**+6 min**。

**结论（写进判据）**：`m` 的**下限 240、推荐 480**；`k` 保持 4；**不得**下调任何数。
选择必须在冻结前确定并写入 `effective_sizes.json`，冻结后不得改。

### 3.2 soak：模型、公式与表

#### 3.2.1 为什么没有免费功效

由 §1.3(d)：

- per-leg E1 的 sd = `0.2322`；每腿 8 个 client 的抽样 SE 中位 = `0.0135`
  ⇒ **腿间真实异质占 99.7%**。
- ⇒ 加计时请求数（`x1s_timed_requests_per_leg`）**完全无效**（E1 只用每客户端首/尾 80 条）；
  加客户端数会改 pacing（冻结）；**唯一有效的是加腿**，而 `legs_order` 冻结。
- 每臂每轮 k=4 的 E1 抽样 sd ≈ `0.2322/2 = 0.116`；门槛 0.90 与零效应中心 1.0 只差 **0.86 个 sd**。

#### 3.2.2 蒙特卡洛（3000–6000 次，腿级重采样，seed 20261108，用 16 条真实腿作经验分布）

门 = `{C,F} × {E1,E2,E3} ≥ 0.90 ∧ R_round ≥ 0.90`（R_round 很少触发，可忽略）。

| 方案 | P(单轮非 PASS) | P(两轮非 PASS) | 检出 δ=0.95 | 检出 δ=0.90 | 检出 δ=0.85 |
|---|---:|---:|---:|---:|---:|
| **rev12（k=4，不池化）** | **0.439** | **0.686** | 0.560 | 0.707 | 0.826 |
| K13-4（控制臂越界 ⇒ 重测并池化到 8 腿） | **0.340** | **0.564** | 0.496 | 0.675 | 0.821 |
| （参考）k=8 直接加腿 | 0.323 | 0.542 | — | — | — |
| （参考）k=12 直接加腿 | 0.246 | 0.432 | — | — | — |

**读法**：

1. 冻结自述的「33%–42% 单轮」只覆盖 E1 一项；**三口径 × 两臂合取后的真实值是 0.44/轮、0.69/两轮**。
2. 该门**几乎不能区分「无衰减」与「10% 衰减」**（0.439 vs 0.707）——这是本设计能给出的最重要的
   负面结论，必须原样写进 rev13 判据。
3. K13-4 把非 PASS 率从 0.686 降到 0.564（−18% 相对），代价是 δ=0.90 的检出从 0.707 降到 0.675
   （−4.5% 相对）。这是**已披露的权衡**，不是免费的。
4. 即使 k=12 也只能到 0.432 —— **soak 的「两轮都过」在当前宿主噪声下从来不是可靠证据**。

#### 3.2.3 结论（写进判据）

- **不能**通过加样本/腿提高 soak 功效（已证明无效）。
- 在 `legs_order` 冻结的约束下，**soak 的 PASS 是强证据（0.56 的非 PASS 率意味着真 PASS 稀有）、
  FAIL 不是**。
- 因此 rev13 的处置只能是：K13-3（归因）+ K13-4（池化，−18% 非 PASS 率）+ K13-5（披露）。
- **建议协调者在 rev14 重新考虑 `x1s_legs_per_arm_per_round: 4 → 8`**（需要改冻结字面量，
  超出 rev13 授权），因为那是唯一能把非 PASS 率降到 0.54 的结构性手段。

### 3.3 两处「最小样本量」的最终取值

| 门 | 冻结值 | rev13 有效值 | 依据 |
|---|---|---|---|
| B1 每腿计时样本 | 60 | **480**（下限 240） | §3.1.3：m=60 时 CI 条款不可满足、零效应 PASS 率 28.5% |
| B1 每臂每轮腿数 | 4 | **4（不变）** | `legs_order` 冻结 |
| B1 每块样本 | 20 | **20（不变）** | 令牌桶：441 < 500 |
| B1 块间停顿 | 2.0 s | **2.0 s（不变）** | 同上 |
| X1S 每腿计时请求 | 3,200 | **3,200（不变）** | 加长窗口不被 E1 使用，无收益 |
| X1S 每臂每轮腿数 | 4 | **4（不变）**；K13-4 的重测是**第二次尝试的 4 条**，不是新腿 | `legs_order` 冻结 |

---

## §4 兼容性与冻结身份链影响

### 4.1 两条不可动的锚（本设计已独立复算）

```text
A1  criteria.json 前 424,455 字节（0 基区间 [0, 424455)）
    sha256 = cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e
    行     = 7,263 个完整行（每行都以 LF 结尾；前缀本身以 LF 结尾）
    末行   = "  }"（revision_9 的收尾）；其后的第 424,456 个字节（0 基下标 424,455）是分隔符 ","）
A2  criteria.json 第 2422–2461 行（含各行行尾 LF）共 1,240 字节
    sha256 = 9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff
```

验证方法（只读，不写任何文件）：

```bash
python3 - <<'PY'
import hashlib
b = open("rev13/criteria.json","rb").read()
assert hashlib.sha256(b[:424455]).hexdigest() == \
  "cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e"
lines = b.split(b"\n")
seg = b"\n".join(lines[2421:2461]) + b"\n"          # 1-based 2422..2461, 含行尾 LF
assert hashlib.sha256(seg).hexdigest() == \
  "9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff"
print("A1/A2 OK")
PY
```

> 注意 A2 的规范形式：**`"\n".join(40 行) + "\n"`**（即包含最后一行的行尾 LF）。
> 用 `"\n".join(40 行)` 不带尾 LF 会得到 `6d295a83…`，是**错的**（本设计踩过，记录于此以免复现）。

由于 A2 的全部字节都落在 A1 之内，**A1 成立即蕴含 A2**；A2 保留为**独立第二判据**，
用于在有人「只改前缀之外」时仍能单独核对阈值表（例如把 40 行搬到别处）。

### 4.2 `revision_11` 的追加规则（逐字节）

`criteria.json` 当前尾段（从字节 424,455 起，共 8,384 B）是：

```text
,\n  "revision_10":   {\n ... \n  }\n}\n
```

rev13 的追加**必须**满足：

1. `[0, 424455)` **零字节改动**。
2. `revision_10` 的整段字节（含 `"revision_10":   {` 的**三个空格**）**零字节改动**。
3. 在 `revision_10` 的收尾 `\n  }\n` 之后、根对象的 `}` 之前插入：
   `,\n  "revision_11": { ... }\n`，最终文件仍以 `\n}\n` 结尾、仍是 2 空格缩进的合法 JSON。
4. 追加后 `json.loads` 成功、顶层键顺序以 `revision_11` 结尾。
5. `revision_11` **不得**含任何阈值键作为 **JSON 键**或**被引号完整包裹的 token**
   （selfcheck S10 的 `literal_hits` 判据：`'"%s"' % name in json.dumps(block)`）。
   ⇒ **有效样本量不得写在 `revision_11` 里**，必须落在独立文件（§4.3）。
   在散文里以**不带引号**的形式提及阈值名是允许的（S10 只匹配带引号形式），
   但本设计建议连这种提及都避免，改用「第 30 / 31 项」的行号定位。
6. `revision_11` 必须自述：本修订**只上调**样本量、只增新类别（PMI / NP-FRAME）、只改仪器与报告层，
   并逐条给出「为什么不是放宽」的一句话（沿用 rev9/rev10 的写法）。

### 4.3 `checks/effective_sizes.json`（新文件，MANIFEST 覆盖）

因为 S10 禁止把有效值写进尾段，rev13 引入一个**独立的、可审计的**覆盖文件：

```json
{
  "schema": "r84-effective-sizes-v1",
  "epoch": "r84-rev13",
  "frozen_table_sha256": "9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff",
  "overrides": [
    {"name": "b1_samples_per_leg",
     "frozen_value": 60,
     "frozen_line": 2451,
     "frozen_line_sha256": "<该行含 LF 的 sha256>",
     "effective_value": 480,
     "direction": "increase",
     "power_evidence": {"sd_log_at_frozen": 0.131, "sd_log_at_effective": 0.048,
                        "p_fail_null_two_rounds": {"frozen": 0.413, "effective": 0.047},
                        "p_pass_null_two_rounds": {"frozen": 0.081, "effective": 0.935}},
     "why_not_a_relaxation": "样本量只上调；阈值、估计量、判定量、腿数、legs_order 全部不变"}
  ],
  "forbidden": "任何 direction != 'increase' 的条目，或任何非样本量/腿数类的键"
}
```

**checker 的强制规则（新增 G4.x，属「判定程序」组）**：

```python
SIZE_KEYS = {"b1_samples_per_leg", "b1_legs_per_arm_per_round", "x1s_legs_per_arm_per_round"}

def effective_sizes_guard(src, override):
    bad = []
    if override["frozen_table_sha256"] != src.threshold_literals_sha256:
        bad.append("frozen_table_sha256 mismatch")          # 必须指向当前的 40 行
    for o in override["overrides"]:
        if o["name"] not in SIZE_KEYS:            bad.append("%s: not a size key" % o["name"])
        if o["frozen_value"] != src.thr[o["name"]]: bad.append("%s: frozen_value drift" % o["name"])
        if not (isinstance(o["effective_value"], int)
                and o["effective_value"] > o["frozen_value"]):
            bad.append("%s: effective must be a strictly larger integer" % o["name"])
        if o["direction"] != "increase":          bad.append("%s: direction" % o["name"])
    return bad    # 非空 ⇒ 不冻结、不得开跑
```

`src.thr_effective = {**src.thr, **{o["name"]: o["effective_value"] for o in overrides}}`，
只被 **G2.3/G2.14 的样本计数**与 **`_b1_plan_ok`** 读取；`threshold_liveness` 仍用 `src.thr`（冻结字面量），
因此 L 系列（每个阈值必须翻转一次判决）**完全不受影响**。
`_b1_plan_ok` 必须拆成两半：
(i) **恒等性**：`src.thr[name] == rb["timed_samples_per_leg"]`（冻结 vs criteria 正文，仍是 60==60，不变）；
(ii) **有效性**：`src.thr_effective[name] == 实测每腿 timed 样本数`（480==480）。

### 4.4 `checks/frame_spec.json`（新文件，MANIFEST 覆盖；§2.4 S13-3）

```json
{
  "schema": "r84-frame-spec-v1",
  "applies_to": "B1.batch-20|json-pipeline",
  "metric": "journal_syncs_per_leg",
  "derivation": "rev12 的 8 条 C 臂 B1 腿，metrics.json 的 before/after 差；min=36, max=53",
  "reference": {"min": 36, "max": 53, "n_legs": 8,
                "source": "rev12/legs/b1-json-pipeline-c-r{1,2}-{1..4}/metrics.json"},
  "band": [32, 59],
  "band_rule": "floor(0.90*min)=32, ceil(1.10*max)=59",
  "scope": "control_arm_only",
  "narrower_band_is_forbidden": true,
  "cap": {"retests_per_round": 1, "affected_slots_per_retest": 8}
}
```

**强制规则（新增 G4.y）**：若 `band` 比 `band_rule` 派生的区间**更窄**，
或 `scope != "control_arm_only"`，或 `reference` 与 `rev12` 的 8 条 C 腿重算值不符 ⇒ **FAIL**。
这条规则的作用是把「事后挑窗口」变成**机器可测的违规**：任何人想把带收窄到 `[40,56]`
都会被 G4.y 打红。

### 4.5 判据前缀之外，rev13 需要重建的身份件

| 件 | rev13 的处置 | 说明 |
|---|---|---|
| `criteria.json` | 追加 `revision_11`，前缀不动 | A1 不变；整文件 sha 变化（这是 **`criteria_sha16` 与 rev12 不同**的唯一来源） |
| `thresholds.json` / `checks/thresholds.json` | **逐字节不变**（`bf17e9a5…`） | 保留 `criteria_line_text` 锚与 L 系列活性测试 |
| `checks/check-pins.json` | `revision: 13`、`epoch: r84-rev13`、`criteria.sha256` 更新、`criteria.prefix` 不变、新增 `effective_sizes` / `frame_spec` / `interruptions` 三项 pin、`frozen_files` 增补 | selfcheck S14 逐文件重算 |
| `checks/check.py` | 新 sha；`rev13_changes` 必须**由 `git diff --name-only` 生成**（不得手写，见 §2.6 #11） | MANIFEST + freeze.json 双重登记 |
| `checks/second_impl.py` | **不变**（`591ff644…`） | 本设计的修订不触碰 4 阶段/记录分类 |
| `checks/effective_sizes.json` | 新增 | §4.3 |
| `checks/frame_spec.json` | 新增 | §4.4 |
| `legs/scripts/legrun.py` | 改（G5.7） | MANIFEST 覆盖 |
| `legs/scripts/r84_campaign.py` | 改（PMI 记录、`frame` 块、block profile） | 同上 |
| `legs/scripts/aggregate.py` | 改（frame 汇总、soak 归因/杠杆、pooled 口径） | 同上 |
| `legs/scripts/harness/issue28/**` | **不改** | selfcheck S8 要求与源仓库逐字节相同 |
| `legs/plan.txt` | **不改**（`d8f35529…`） | `legs_order` 冻结 |
| `MANIFEST.sha256` | 重建（行数增加） | 覆盖新文件；`legs/LEDGER.jsonl` 与 `legs/<leg>/**` 仍不在 manifest（按设计） |
| `freeze.json` | 新建；`freeze_commit` 在**第一条腿之前**写入；`checker.rev13_changes` 必须完整 | §2.6 #11 |
| `freeze.txt` | 两段式；`frozen_at_utc <= min(leg start_utc)` | `rule_5_time_order` |
| `interruptions/**` | 新建（按 I13-5） | 必须进 MANIFEST |
| `design/r84-rev13-criteria-design.md` | 新建（本设计的实施版） | 进跟踪路径 |

### 4.6 明确「不得改动」清单（rev13 的禁改面）

- `performance.void_conditions`（9 条）、`void_conditions_v84`（V11/V12）、`void_condition_index_note`
- `performance.fail_conditions`、`not_proven_reasons` 的**成员集**（只允许**新增** `NP-FRAME` 一个成员）
- `performance.statistics`（主统计量、回落规则、percentile、bootstrap 参数）
- `performance.gates.*` 的任何 `*_ceiling` / `*_floor` / `*_alpha` / `*_delta_pp`
- `performance.rerun_layout`（预算 2/3、slot_layout、ledger.fields 12 项、commit_prefix 三种）
- `performance.b1_pacing` 的 `block_samples` / `block_pause_seconds` / `warmup_samples`
- `preregistration_v84.rule_1..rule_8`（含 `rule_8_commit_message` 的正则）
- `legs/plan.txt`、`legs/scripts/harness/**`
- `rev12/` 与 `rev12-run/` 的任何字节

### 4.7 G6.17 在 rev13 上的自洽性预检（必须在冻结前跑）

rev13 的 `criteria.json` sha 与 rev12 不同 ⇒ `criteria_sha16` 不同 ⇒ **即使不修 G6.17，rev13 也不会
误吸 rev12 的 84 条**。这会让缺陷「看起来修好了」。因此 rev13 的验收**必须**包含：

- 用 rev13 的 `check.py --self-test` 跑 §2.2.4 的 N6/N13；
- 用**人为构造的两纪元共用 criteria** 的 fixture 跑一次（不依赖真实仓库）；
- 在 `deviations.md` 里写明：「rev13 的 G6.17 PASS 在**未经 N6/N13 证明**时不得作为
  『纪元键已修好』的证据」。

---

## §5 验证标准（未来独立验证者按什么判 PASS/FAIL）

### 5.1 包级验收（P 系列）

| ID | 断言 | 判据 |
|---|---|---|
| P-1 | A1 成立 | 前 424,455 B 的 sha256 == `cf1eb46a…` |
| P-2 | A2 成立 | 第 2422–2461 行（含 LF）sha256 == `9411e6e1…` |
| P-3 | `revision_10` 字节未动 | 从字节 424,455 起到 `revision_10` 的收尾 `}` 的区间 sha256 == rev12 的同一区间 |
| P-4 | `revision_11` 是最后一个顶层键 | `list(json.load(...).keys())[-1] == "revision_11"` |
| P-5 | `revision_11` 无阈值键的引号形式 | selfcheck S10 的 `literal_hits == []`（期望值改为 `revision_11`） |
| P-6 | `thresholds.json` 未变 | sha256 == `bf17e9a5…`，且与 `checks/thresholds.json` 逐字节相同 |
| P-7 | `plan.txt` 未变 | sha256 == `d8f35529…` |
| P-8 | 有效样本量只上调 | G4.x（§4.3）零违规；`overrides` 每项 `direction=="increase"` 且整数严格变大 |
| P-9 | 入框带不被收窄 | G4.y（§4.4）零违规 |
| P-10 | `second_impl.py` 未变 | sha256 == `591ff644…` |
| P-11 | harness 未变 | selfcheck S8：6 个模块与源仓库逐字节相同 |
| P-12 | MANIFEST 覆盖全部新件 | S3 + 人工核对 §4.5 的表 |

### 5.2 仪器级验收（V 系列）

| ID | 断言 | 怎么验 |
|---|---|---|
| V-1 | G5.7 修复生效 | `--self-test` 的 B13-6(a)~(d) 全 PASS；把掩码换回 `len(body)+body` 后 (a) **转红** |
| V-2 | probe 与 harness 同源 | 用同一条 body 分别调 `payload_probe` 与 `runner.mask_response`，`masked_sha256` 与 `span_keys` **逐字节相同** |
| V-3 | span 期望值正确 | F1-protobuf 期望 1、B1-json 期望 20、W1 期望 2、H1 期望 = `response_step_count` |
| V-4 | G6.17 联合键生效 | N6/N7/N8 全 PASS（前一纪元被排除且被点名） |
| V-5 | G6.17 路径交叉推导生效 | N9/N10 全 FAIL（戳对但路径不对） |
| V-6 | G6.17 不回落到旧键 | N12（缺 `freeze_commit`）== NP-INSTRUMENT，**不得** PASS |
| V-7 | PMI 五谓词生效 | N14/N15/N16/N17/N18/N19 全 FAIL；N20 PASS |
| V-8 | PMI 不产生 void | 全 campaign 的 `sum(rerun_index) == #r84-void:`（G6.14），且 `interruptions` 的条数**不**进该等式 |
| V-9 | B1 运行点被记录 | 抽样 4 条 B1 腿，`meta.frame.journal_syncs_per_leg` 与独立重算的 `metrics.json` 差 **== 0** |
| V-10 | B1 入框判定只读控制臂 | 把某条 F 腿的 `syncs` 人为改成 70，`frame` 必须仍为 `IN` |
| V-11 | `NP-FRAME` 不可产生 PASS | 在 `frame=OUT` 的 fixture 上，`gate_mapping` 输出的 label 不是 `PASS` |
| V-12 | soak 归因规则方向正确 | N28/N29/N30 全 FAIL；N33 断言 `NP-INSTRUMENT ≠ PASS` |
| V-13 | soak 池化用并集 | N31/N32 |
| V-14 | 报告可复现 | 重跑生成器，与包内报告**逐字节相同**（G8.2） |
| V-15 | 报告无裸数字 | G8.3 零命中（模板层） |
| V-16 | 功效表可重算 | 用 §3 的公式与 `effective_sizes.json` 的值重算 §3.1.3 的行，与判据内嵌表**逐格相同** |

### 5.3 「无放宽」扫描（R 系列）

| ID | 断言 |
|---|---|
| R-1 | 40 条阈值字面量**逐字**不变（P-2）；`thresholds.json` 逐字节不变（P-6） |
| R-2 | 每个门/规则的 `FAIL_cond` 项**只增不减**；`PASS_cond` 项**不减** |
| R-3 | `NP` 原因集只增加 `NP-FRAME` 这一个成员；`reason_priority` 的最小元关系不改变谁关闭合入通道 |
| R-4 | `legs_order`、腿数、端口、每轮腿数全部不变 |
| R-5 | `rerun_layout.budget` 不变（2/3） |
| R-6 | 任何 `overrides` 条目都是 `direction=="increase"` 的整数严格变大 |
| R-7 | 报告中没有「FAIL 记为 PASS」「NP 视为通过」「槽位耗尽 PASS」「把 X 臂衰减写成候选回归」的句子 |
| R-8 | `rev12/`、`rev12-run/` 的**所有字节**与冻结值相同 |

### 5.4 独立验证者**必须自己重算**的六个数（不得引用执行者报告）

1. B1 的 `tm10/p50/p75/tail` 两轮比值（从 `raw.jsonl` 的 `phase=="timed"`）。
2. B1 的 `journal_syncs/腿`（从 `metrics.json` 的 before/after 差）。
3. soak 的 E1/E2/E3/R_round（E3 必须用「跨 4 腿 12 块池化」口径，见 §1.3(d) 的警告）。
4. `criteria.json` 前缀与 40 行的 sha256。
5. `sum(rerun_index)` 与 first-parent 上的 `r84-void:` 条数是否相等。
6. 每条 PMI 的五个谓词（P1–P5）。

### 5.5 rev13 包「可以开跑」的门槛（冻结前）

全部满足才允许冻结：

- P-1…P-12 全 PASS；
- V-1…V-16 全 PASS（`--self-test`、`--crosscheck`、`--self-check-mutation` 三件都跑）；
- Gate 0（B1/X1/byte）**重采**并记录 `--self-check-mutation` 的 L 系列零缺失；
- `--dry-run` 打印 84 条 `r84-leg:` 消息，逐条核对 `criteria_sha16` 与 `freeze=`；
- R-1…R-8 全 PASS；
- `frame_spec.json` 的 `reference` 与 rev12 的 8 条 C 腿重算值一致。

---

## §6 风险与未闭合项

### 6.1 最高风险 3 项（按「可能造成的错误结论」排序）

**H1 — B1 的 `m 60→480` 会改变估计量的含义，而绝对 ms 与 rev12 不可比。**
campaign 实测块剖面（§1.3，16/16 腿）显示 slow 率从块 0 的 10–20% 升到块 1–2 的 20–55%。
rev12 的 tm10 是「前 3 块」的平均，rev13 是「前 24 块」的平均 ⇒ 新估计量偏向稳态。
两臂同等偏移，**比值不受影响**，但任何「rev13 比 rev12 快了/慢了 X ms」的说法都是错的。
缓解：判据里写死「绝对 ms 不可跨纪元比较」，并要求报告同时打印 `block_profile`。

**H2 — `frame` 门控可能被读成（或被改成）「挑窗口」。**
本设计的反证（双侧带、±10% 派生、剂量窗口 32.5 落在带内、只看控制臂、G4.y 禁止收窄）
都在 §6.2 的自我审查里。但**残余风险仍在**：`frame=OUT` 会把 FAIL 改写成 `NP-FRAME`，
归属上对候选有利；且 `journal_syncs` 本身是「宿主 + 工作负载」的联合属性，不是纯宿主协变量。
缓解：必须 ratify；必须把出框轮的比值原样打印；必须在报告首页并列 `GATE` 与 `ATTRIBUTION` 两行。

**H3 — soak 在 rev13 里仍然不可靠，而任何「soak PASS」都会被过度解读。**
0.56 的两轮非 PASS 率意味着 PASS 稀有，但也意味着「一次 PASS」并不证明系统不衰减
（0.44 的单轮 PASS 概率在零效应下）。反过来，0.675 的检出率意味着**10% 衰减有 1/3 概率漏掉**。
⇒ 报告不得把 soak PASS 写成「无衰减」，也不得把 soak FAIL 写成「候选回归」（除非 F 臂越界）。
缓解：K13-5 的披露表必须内嵌进判据，而不是只写在报告里。

### 6.2 自我审查：运行点门控会不会变成「事后挑窗口」？

**攻击 1：入框带是从 rev12 的 C 腿拟合出来的，等于把「上一轮的体制」当成「唯一合法的体制」。**
回应：是，而且必须承认。但有三条防线的实测依据：
(i) 带是 `[0.90×min, 1.10×max]`，是**外扩**而不是内缩；
(ii) 它**照样把剂量诊断窗口（32.5）放进来**——若目的是制造 FAIL，这个带是失败的；
(iii) G4.y 把「比派生区间更窄」变成机器可测的 FAIL，任何人想把带收成 `[40,56]` 都会打红。
**残余**：`min/max` 本身来自 8 条腿，样本很小；若 rev12 的 C 腿恰好没覆盖某个体制，
带会遗漏。⇒ 这不是「挑窗口」，但是「用上一轮的窗口定义窗口」。

**攻击 2：执行者可以反复重测直到 `frame=IN` 且结果有利。**
回应：不成立的方向是——`frame=OUT` 只产生 `NP-FRAME`，**永不产生 PASS**；
重测上限是每轮 1 次（`cap.retests_per_round=1`）；且 `frame=IN` 之后仍然要按冻结规则判，
没有任何一条规则会因为重测而变松。真正可利用的是「重测换宿主状态」——这与 void 重跑的
既有语义相同，不是本修订引入的新面。

**攻击 3：`frame=OUT` 把一次真实的 FAIL 降级成「未测出」。**
回应：**这是真的**，也是本设计最需要 ratify 的一点。防线：
(i) `MERGE_ALLOWED` 不变（`gate_mapping` 第 (5) 步：任何 NP 都关闭合入通道，本设计已核对代码）；
(ii) 出框轮的比值/CI/尾率**必须**打印；
(iii) 出框只能在**控制臂**上触发，候选无法制造。
但「FAIL」与「NP-FRAME」对读者是两种不同的陈述，必须由协调者决定是否接受。

**攻击 4：`journal_syncs` 是候选相关的量（F 臂比 C 臂高 11–12%）。**
回应：因此判定**只在 C 臂上做**。F 臂的 `syncs` 只记录。若把 F 纳入，任何真实的
「屏障碎片化型回归」都会把 F 推出带从而被作废——那才是真正会掩盖回归的设计。

**攻击 5：如果 rev13 全程 `frame=IN`，这个门就什么也没做。**
回应：正确。它的价值是**在体制漂移时不产生错误结论**，而不是提高功效；
功效来自 `m 60→480`。若 rev13 全程 `frame=IN`，则该门零成本；若漂移，它防止把一个
在错误体制下的测量当成判决。

**结论（自我评分）**：该门是**必要的但危险的**。若协调者只愿意接受「零判决语义改动」，
则本设计给出**降级版**：`frame` 只记录、只在报告首页打印 `frame=IN/OUT` 与 `GATE`/`ATTRIBUTION`
两行，**不产生 `NP-FRAME`**；此时 B1 的功效仍由 `m` 提供，缺陷 3 只被记录而不被门控。
降级版与完整版的差异只在 §2.4 S13-3 的一段，其余条款不变。

### 6.3 未闭合项（rev13 不能声称解决）

| # | 项 | 状态 |
|---|---|---|
| U-1 | B1「只在 fsync 主导态显形」的机制 | **未独立复核**（只有探索报告 + 本设计对 `syncs` 的独立复算）。rev13 的 `frame` 是**描述性协变量**，不是机制主张；不得在判据里写「因为屏障合并被打散」 |
| U-2 | soak 的功效 | **不可在不改 `legs_order` / 冻结字面量的前提下修好**。rev13 只能披露 + 归因 + 池化（0.686→0.564）。**建议 rev14 重新考虑 `x1s_legs_per_arm_per_round: 4→8`**（需要改冻结字面量，超出 rev13 授权） |
| U-3 | PMI 的 HMAC 不可独立重算 | 对称密钥不能入包。取不到密钥时只能记 `hmac="attested"` 并在报告降级说明。这是**信任边界**，不是可修缺陷 |
| U-4 | `payload_probe` 只采 3 个样本 | 3 ≥ 2 满足 `gate_rule`，但不足以发现低频漂移。若要提高，需要改 `gate_rule` 的 `comparisons` 门槛（属判据变更），rev13 不做 |
| U-5 | 报告模板仍允许任意散文 | G8.3 只禁裸数字与六个句式。叙述性错误（例如把归因写反但用占位符）仍可能漏过 —— 只能靠 P13-5 的「GATE 与 ATTRIBUTION 分两行」缓解 |
| U-6 | `criteria.json` 前缀 pin 是**自施加的纪律** | 任何人用 `json.dump(..., indent=2)` 重排 `criteria.json`，A1 立刻失效。rev13 必须**只做文本追加**，且 selfcheck S4 必须在冻结前跑通。这是最容易犯的机械错误 |
| U-7 | `frame_spec` 的参考样本只有 8 条腿 | `[36,53]` 的端点由 8 个观测决定，±10% 外扩是缓解而非解决 |
| U-8 | 崩溃恢复 / 真实掉电 | 不在本轮范围（R37 已登记），rev13 无新证据 |
| U-9 | 容量 / SLA / 公平性 | rev13 仍是单机单窗口的受控对比，不构成容量或 SLA 证明 |

### 6.4 与既有判据的**冲突点**（必须显式记录，不得静默消解）

1. **`rule_b1.mde` 的 CV 数字（9.808%）与本轮实测（16.8%）冲突**。rev13 **不得**改冻结文本，
   只能在 `revision_11` 里追加一条「mde 段落的数值被本轮实测取代，见 §3.1.3」。
   否则报告会同时出现两个互相矛盾的 MDE。
2. **`soak.noise_floor_disclosure` 的 33%–42% 与本轮实测 0.44/轮冲突**。同上：不改原文，
   追加一条「实测值更高，见 §3.2.2」。
3. **`void_condition_index_note` 的 11 条闭集**在 rev13 之后仍然是 11 条（PMI 不在其中）——
   报告必须写「11 条闭集 + 1 类非测量中断（PMI）」而不是「12 条 void 条件」。
4. **`gates.soak.rule` 正文写 F 臂、`check.py` 按两臂（R-7）** 的冲突（rev9 已登记）。
   rev13 **保持两臂**（更严），不得顺势改回 F 臂。

---

## §7 实施顺序与最小改动面

### 7.1 顺序（每一步都有独立可验证的产物）

| 步 | 动作 | 产物 | 验证 |
|---|---|---|---|
| 1 | 把本设计落成 `rev13/design/r84-rev13-criteria-design.md`，并把 §0.4 的两处 ratify 写进 `H-decisions.md` | design 文档 | 与本文逐条对齐 |
| 2 | 建 `rev13/` 骨架：只复制 rev12 的冻结件（**不含** `legs/<leg>/**` 与 `rev12-run/**`），`criteria.json` 追加 `revision_11` | `criteria.json` | P-1…P-5 |
| 3 | 新建 `checks/effective_sizes.json`、`checks/frame_spec.json` | 两个 JSON | P-8、P-9、G4.x/G4.y |
| 4 | 改 `legs/scripts/legrun.py`（G5.7 / B13-1…B13-6） | producer | V-1、V-2 |
| 5 | 改 `legs/scripts/r84_campaign.py`（PMI 记录 I13-5、`frame` 块 S13-2、`block_profile`、`--dry-run` 打印两戳） | producer | V-7、V-9、V-10 |
| 6 | 改 `legs/scripts/aggregate.py`（frame 汇总、soak 归因/杠杆 K13-2、pooled 口径 K13-4、`power.*` 由公式重算） | producer | V-12、V-13、V-16 |
| 7 | 改 `checks/check.py`：`split_epoch_commits` 联合键 + E13-4 交叉推导（G6.17）；新增 G5.12、G6.21、G4.x、G4.y、G8.2、G8.3；`NP-FRAME`；soak K13-3/K13-4 | checker | V-4…V-6、V-8、V-11…V-15 |
| 8 | 补 `--self-test` 的 N1…N40 与 `--self-check-mutation` 的 L 系列活性 | checker | 5.2 全表 |
| 9 | 重采 Gate 0（B1 / X1 / byte），写 `gate0/**` | Gate 0 证据 | §5.5 |
| 10 | 跑 `r84_campaign.py --dry-run`，逐条核对 84 条消息的两个戳 | dry-run 日志 | R-4、§4.7 |
| 11 | 生成 `MANIFEST.sha256`、`freeze.txt`、`freeze.json`、`checks/check-pins.json`；**先提交冻结，再跑第一条腿** | 冻结提交 | P-12、`rule_5_time_order` |
| 12 | （超出本设计范围）84 腿 campaign | — | — |

### 7.2 最小改动面（按文件，逐项一句话）

| 文件 | 改动 | 行数量级 |
|---|---|---|
| `rev13/criteria.json` | 尾部追加 `revision_11`（前缀与 `revision_10` 零改动） | +80~140 行 |
| `rev13/checks/effective_sizes.json` | 新建 | ~40 行 |
| `rev13/checks/frame_spec.json` | 新建 | ~25 行 |
| `rev13/checks/check-pins.json` | revision/epoch/criteria.sha/新增 3 个 pin/frozen_files 增补 | 小 |
| `rev13/checks/check.py` | `split_epoch_commits`+`epoch_identity` 调用点；`g6_ledger_and_git` 的 G6.17 段；新增 5 个 check 函数；`b1_round` 的 frame 层；`soak_round` 的 K13 层；`--self-test` 新用例 | ~400~600 行 |
| `rev13/checks/second_impl.py` | **不改** | 0 |
| `rev13/legs/scripts/legrun.py` | `payload_probe` 重写（含 span/三态）+ `frame` 块 + `block_profile` | ~120 行 |
| `rev13/legs/scripts/r84_campaign.py` | PMI 声明与证据归档；`--dry-run` 打印两戳 | ~150 行 |
| `rev13/legs/scripts/aggregate.py` | frame 汇总；soak 归因/杠杆；pooled；`power.*` | ~200 行 |
| `rev13/legs/scripts/make_report.py` | 模板化 + facts 渲染 + 禁止裸数字 | ~250 行 |
| `rev13/legs/scripts/templates/campaign-report.template.md` | 新建（无裸数字） | ~150 行 |
| `rev13/legs/plan.txt` | **不改** | 0 |
| `rev13/legs/scripts/harness/**` | **不改** | 0 |
| `rev13/thresholds.json`、`rev13/checks/thresholds.json` | **不改** | 0 |

### 7.3 一句话交付判据

> rev13 只有在「P-1…P-12 ∧ V-1…V-16 ∧ R-1…R-8 全 PASS，且 Gate 0 重采通过、`--dry-run` 的两戳逐条核对通过」
> 之后才允许冻结；冻结之后**任何**对 `criteria.json` 前缀、40 行阈值、`thresholds.json`、
> `plan.txt`、`harness/**` 的改动都属于**新纪元**，不得在 rev13 内进行。

---

## 附录 A：六项修订的规范性格言（每条一段，可直接实现）

```text
A.1  G5.7
     payload_probe 的掩码必须调用 harness 的 mask_response 并以其 masked 字节直接取 sha256
     （不得加长度前缀、不得另写掩码）；每样本必须记录 status/bytes/masked_bytes/masked_sha256/
     mask_spec_id/span_count/span_keys 七项；span_count 必须等于 len(span_keys)、等于按场景预登记的
     期望值、并等于 check.py 与 second_impl.py 两个独立掩码器在同一字节上的 span 数；
     byte_identity 必须三态（true / false⇒FAIL / null⇒NP-BYTE），任何 incomplete 采样都不得读成 true；
     自检必须包含「漏掩码会转红」的变异用例。

A.2  G6.17
     一条 r84-leg:/r84-void: 提交属于本纪元当且仅当它同时声明本纪元活判据的 criteria_sha16 与本纪元的
     freeze=40 位；只满足其一者不属于本纪元（criteria 相同但 freeze 不同者必须被点名排除，
     freeze 相同但 criteria 不同者仍记 conflict⇒FAIL）；此外必须用 git log --first-parent -- <本纪元
     LEDGER 相对路径> 独立推导腿提交集合，并与戳推导的集合断言相等，不等即 FAIL；
     freeze_commit 缺失时记 NP-INSTRUMENT，不得回落到只用 criteria_sha16 的旧行为；
     一行一槽位、第 k 个 blob == 前 k 行、行内 leg_id == 提交 leg 三条断言逐字保留。

A.3  预测量中断（PMI）
     「预测量中断」指某槽位某次尝试在任何计时样本被记录之前被外部终止；它不是 void、不是 FAIL、
     不消耗 rerun 预算、不写 r84-void:、不改变 rerun_index，允许以同一 rerun_index 重跑。
     认定必须五项合取：腿目录文件数为 0（无 raw.jsonl）、该 run dir 的审计中测量动作
     {statement,cursor_start,cursor_fetch} 计数为 0、launcher-stop 为 clean+terminal_proof_written+
     unresolved_operations=false 且四个子进程退出码 0 并带 mac、该槽位 rerun_index==len(void_attempts)
     且无 void/attempt-* 且无 r84-void: 提交、interruptions/<slot>/ 的声明存在且 started_utc/
     interrupted_utc 由 launch.json 与 launcher-stop.json 的落盘时间派生（±5 s 内）。
     每槽位至多 1 次、每轮至多 5 次，超出记 NP-INSTRUMENT；带 raw.jsonl 的尝试永不适用本条。

A.4  B1 功效与运行点
     B1 每腿计时样本的有效值只上调（60→480；下限 240），块大小 20、块间 2.0 s、预热 1 不变，
     legs_order 与每臂每轮 4 腿不变；每条 B1 腿的 meta.json 必须记录由 metrics.json 直算的
     journal appends/syncs/coalesced、audit fsync、checkpoint attempts 与逐 20 样本的 block_profile；
     入框判定只在控制臂上做，带为 rev12 的 8 条 C 腿 min/max 的 [0.90×min, 1.10×max]=[32,59]，
     出框轮的比值仍须打印，重测至多 1 次，仍出框记 NP-FRAME（永不 PASS）；
     所有阈值、估计量（tm10 定义、cluster bootstrap 参数）、判定量一律不变，
     并必须把「点估计判据在 1.10 处检出率恒为 50%」与 §3.1.3 的表写进判据。

A.5  soak 功效
     E1/E2/E3 定义、窗口、0.90 门槛、两臂判定、pacing 一律不变；每轮必须报告逐腿 E1/E2/E3、
     leave-one-out 与 single_leg_driver/driver_leg；若某轮全部越界单元都在 C 臂且 F 臂全部达标，
     该轮记 NP-INSTRUMENT（永不 PASS），并允许该轮 8 个槽位各重测 1 次，
     判决必须使用两次尝试全部有效腿的并集（4+4=8/臂），不得只用第二次、不得丢弃第一次；
     F 臂任一单元越界一律按冻结规则 FAIL；判据必须内嵌 §3.2.2 的功效表并写明
     「soak PASS 是强证据、soak FAIL 不是」。

A.6  执行者报告口径
     campaign-report.md 必须由 make_report.py 以「模板 + facts」生成，checker 重跑生成器并要求逐字节
     相等（G8.2）；模板散文只允许固定文本与 {{fact:path}} 占位符、不得含裸数字（G8.3）；
     §2.6.2 的 24 个字段必须存在且由产物直出，其中 criteria/epochs/gates/verdict/invariants/
     changes.checker/legs 的 6 个派生字段必须由 checker 独立计算、报告只许读 checker.json；
     「X 条 void 条件」「rev8/rev9 的 N 条腿」「0 重跑」「未改动」「与上一轮相同」等句式禁止手写；
     GATE 与 ATTRIBUTION 必须分两行打印。
```

---

## 附录 B：未来执行者要改的文件（按改动先后）

1. `docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13/criteria.json`
   — 只追加 `revision_11`（前缀 424,455 B 与 `revision_10` 整段零字节改动）。
2. `…/rev13/legs/scripts/legrun.py`
   — `payload_probe` 改用 `harness.issue28.hrana.mask_response`，补 `mask_spec_id` / `masked_bytes` /
   `span_count` / `span_keys` / `span_ok` / 三态；新增 `meta.frame` 块与 `block_profile`。
3. `…/rev13/legs/scripts/r84_campaign.py`
   — PMI 的声明与证据归档（I13-5）、`--dry-run` 打印 `criteria_sha16`/`freeze=` 两戳。
4. `…/rev13/legs/scripts/aggregate.py`
   — frame 汇总、soak 的 `per_leg` / `leave_one_out` / `single_leg_driver`、pooled 口径、`power.*` 重算。
5. `…/rev13/checks/check.py`
   — `split_epoch_commits`（联合键）+ `g6_17_cross_check`（路径触达）；新增 G5.12 / G6.21 / G4.x / G4.y /
   G8.2 / G8.3；`NP-FRAME`；soak 的 K13-3/K13-4；`--self-test` 的 N1…N40。
6. `…/rev13/checks/check-pins.json`、`…/rev13/checks/effective_sizes.json`、`…/rev13/checks/frame_spec.json`
   — 新 pin 与新覆盖件。
7. `…/rev13/legs/scripts/make_report.py` + `…/rev13/legs/scripts/templates/campaign-report.template.md`
   — 模板化 + facts 渲染 + 禁裸数字。

**不得改动**：`rev13/thresholds.json`、`rev13/checks/thresholds.json`、`rev13/checks/second_impl.py`、
`rev13/legs/plan.txt`、`rev13/legs/scripts/harness/**`、以及 `rev12/`、`rev12-run/` 的任何字节。

---

## 附录 C：本设计的复算脚本清单（供复核者重跑，全部只读）

| 复算对象 | 输入 | 方法 |
|---|---|---|
| A1 / A2 | `rev12/criteria.json` | `sha256(b[:424455])`；`sha256("\n".join(lines[2421:2461])+"\n")` |
| B1 逐腿 tm10 / CV / 方差分解 | `rev12/legs/b1-json-pipeline-*/raw.jsonl` | `phase=="timed"`；`k=floor(0.10n)`；腿内 bootstrap（600 次）估 `s_w`；二因子残差 vs `mean(s_w²)` |
| B1 运行点 | 同腿 `metrics.json` | `after.platform.state_operation_cost.* − before.*`；`audit.fsync_count`、`audit.head_checkpoint_attempts_total` 同理 |
| B1 block profile | 同腿 `raw.jsonl` | 按 `sample_index` 每 20 个一块；`slow = duration_ms > 4.0` |
| soak E1/E2/E3 | `rev12/legs/x1s-*/raw.jsonl` + `soak/summary.json` | 每客户端按 `(block, offset)` 排序取首/尾 80；E3 用**跨 4 腿前 3/后 3 块共 12 块**池化 |
| soak 功效 | 16 条 X1S 腿的 `(num, den, e2, f3, l3)` | 腿级重采样 4/6/8/12，seed 20261108；门 = `{C,F}×{E1,E2,E3} ≥ 0.90` |
| 审计动作集 | `runs/perf-*/audit/events.json` 或 `runs-interrupted/…/audit/events.json` | `payload.event.action` 计数 |
| PMI 五项谓词 | 中断 run dir + 空 leg dir + LEDGER/meta | 见 §2.3.3 |

**这些数字已在本设计中记录，复核者应当得到相同结果；若不同，以复核者的重算为准，并记录差异。**
