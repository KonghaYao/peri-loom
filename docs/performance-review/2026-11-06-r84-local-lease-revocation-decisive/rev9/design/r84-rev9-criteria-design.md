# r84 criteria revision 9 修订设计（只读规划）

- 规划者：planning（只读；未构建、未测量、未改项目文件；唯一写入本文件）
- 工作树 `WT`：`/private/tmp/r84-construction/wt`（分支 `round/r84-construction`，HEAD 观测为 `7171bc51`；未切分支）
- 证据根 `D`：`/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`
- 基线 `main@ea63e9f6`；候选 `e5607b14`；当前冻结 `freeze.txt:1-3`（revision 8，`criteria.json` 6841 行 / 397692 B）
- 本文只设计 **rev9 判据冻结包**；不实现、不跑 campaign、不重新论证 rev8 能否续跑（已裁定不能）。

## 0. 继承事实与本设计的边界

1. v7/v8 已不可能产出可合入判决：B1 三条已跑腿各 19 条 `row_count_mismatch`（`stageB-campaign/README.md:192`、`:177-179`），门级 `non_inferiority_latency` = FAIL；且冻结 checker 的 G5.7 是判据未要求的自增约束（`checks/check.py:1939-1956`；`criteria.json` 中 `response_bytes` 0 命中、`checks/README.md` 中 G5.7 0 命中、R83 checker 0 命中）。G5.7 比较**未掩码** `response_bytes`，与判据自身的「掩码后逐字节相同」冲突（`criteria.json:1975`）。
2. 无合规重跑路径：`void_procedure` 只把原始数据移入 `legs/<leg>/void/`（`criteria.json:1986`）；`legrun.py --rerun-index` 生成 `-rerunN` 目录（`legs/scripts/legrun.py:236-237`），与 G2.8/G2.9/G2.11/G2.12 的 84 腿/连续 index 不相容（`checks/check.py:2676-2753`、`:1101-1112`）；LEDGER 追加同 id 行会触发 G6.8/G6.9（`checks/check.py:2110-2177`）。不得手改 `plan.txt`/`LEDGER.jsonl`（`stageB-fix/README.md:370-371`）。
3. B1 采样 × 配额结构性冲突：`criteria.json:1519` = 60 样本、`:1764` = 4 腿/臂/轮、`:691` = `requests_per_second=500`；`admission.go:154` 初始 500、`:215-237` 补充 500/s、`:234-236` 拒绝。B1 每样本约 22 次准入（20 execute + open + close；`hrana_http.go:1001-1004` 每条 entry 内部一次 HTTP hop），60×22 = 1,320（`stageB-campaign/README.md:216-237`）。R83 的 n=20 恰在桶边缘。
4. `legs_order` 内部不一致：`criteria.json:1521-1532` 的 B1 数组各 4 项，`rule_b1`（`:1764`）要求 4 腿/臂/轮，靠 `thresholds.json:513-534` 展开成 16 条腿。rev9 **不能就地改**；必须在新版本把 B1 数组写成 8 元素（§B）。
5. 平台缺陷（B1 静默少 1–2 条 execute entry，19/18 of 20）机制未定，必须参数化（§E）。不可放宽的不变量：阈值、统计口径、`legs_order` 语义、`no_post_hoc_downgrade`（`criteria.json:745`）、NOT_PROVEN 不得合入（`:746-753`）、5xx/unknown/503/audit_unavailable/审计链不连续 = FAIL 不补跑（`:1968`、`:1981-1985`）。
6. 版本链：v7 397,692 B / 6,841 行，唯一叶子 `rule_8`；R83→r84 叶子 changed 23 / deleted 6 / added 388（`freeze.json:48-64`）。rev9 必须给出新的确定性生成、叶子 diff 与独立复验。
7. 已有功效数字只作设计输入：B1 tm10 逐腿 CV 9.808%，n=60 时 4 腿 SE 4.00–6.94%、MDE 11.2–19.4%（`protocol.md:257`）；p50/p75 CV 1.736%/3.122%（`criteria.json:1792`）；不得当作 rev9 实测。

---

## A. B1 采样 × 配额：候选修法与推荐

**约束**：`revision_4.numeric_authority.sample_sizes.note` 明写「只允许上调」（`criteria.json:1223`），B1=60（`:1213`）；`identity.quotas.mode` 明写「平台默认值，不放宽」（`:687`）。因此任何降样本或升配额都是**放宽**，需协调者/用户裁决。

| 方案 | 做法 | 功效/MDE | 墙钟成本 | 腿数/legs_order | 红线判定 |
|---|---|---|---|---|---|
| **A1 分块 pacing（推荐）** | 3 块 × 20 样本，块间 2.0 s；warmup 1 样本；payload probe 置于块后并间隔 2.0 s | n 保持 60，4×60=240/臂/轮；名义 SE/MDE 不变；pacing 可能降低 CV（Gate 0 复测后披露） | 每腿约 1.5 s + 4.0 s = 5.5 s；16 腿 **+64 s** | 不变（16 B1 腿；8 元素序） | 非阈值/统计口径变更；是测量条件变更，**需协调者批准**（pre-freeze，非 post-hoc） |
| A2 均匀间隔 | 每样本后 sleep ≥60 ms（22/0.06 = 367 准入/s） | n 不变；名义 MDE 不变；改变每个样本的前序状态 | 每腿 +2.1 s；16 腿 **+34 s** | 不变 | 同上；比 A1 更偏离原「背靠背 20 连发」语义 |
| A3 恢复 n=20 | 按 R83 的 20 样本 | 4×20=80/臂/轮；tm10 两端各去 8；SE ×√3 ≈ 6.93–12.02%，MDE(2.8×SE) ≈ **19.4–33.7%**（显著降功效） | 每腿约 −1 s | 不变（16 腿） | **明确放宽**：违反 `:1223`「只允许上调」，需用户显式授权；不推荐 |
| A4 提高 B1 配额 | 仅对 B1 放大 500 rps | 不变 | 0 | 不变 | **禁止**：违反 `:687`「不放宽」；改变被测系统本身 |
| A5 拆成 2×10 execute | 改 B1 语义 | 不同 benchmark | — | 不变 | **禁止**：改场景定义，不是修配额 |

**推荐 A1**：每块 20 样本 × 22 = 440 准入 < 桶容量 500；2.0 s 停顿可补满 500（补充 500/s，`admission.go:215-237`），留出 warmup/probe 的 88 次准入余量。3×20 恰好是 R83 B1 的三次 20 样本运行，语义可解释。必须加 Gate 0-B1 校准：连续 3 条 B1 腿 `rejected_requests_total` 增量 = 0、`rejection_reasons_total` 无 `rate_limit`、pipeline 内无 `quota_exceeded`；任一非零 ⇒ 不冻结（不得靠重跑洗）。

**A3 的量化代价（若协调者坚持）**：B1 的 tm10 点估计在 80 样本下两端各去 8（`criteria.json:1766` 的 240→192 规则按比例），4 腿 cluster bootstrap 的 SE 约 6.93–12.02%，MDE 19.4–33.7%；且与 `scenario_sample_size_note`（`:1695`）的「只收紧方差」相反。必须在 `revision_9.relaxations` 显式登记为 relaxation，并由用户裁决，不能由执行者自行采用。

**实现位置**：`legs/scripts/legrun.py:42-52`（SAMPLES 表）不改 60；新增 `B1_BLOCKS=3`、`B1_BLOCK_SAMPLES=20`、`B1_BLOCK_PAUSE_SECONDS=2.0`；`legrun.py:470-476` 的 `Runner(... samples=samples ...)` 拆成 3 次同 client 连续调用，或在 `scripts/perf-reliability/issue28/runner.py:144-169` 增加可选 `sample_pause_every/sample_pause_seconds`（默认 0，向后兼容），并在 `run.py` 增加同名 CLI；后者的改动必须进 `legs/drivers.sha256` 与 `freeze.txt`。不得改 `checks/` 之外的阈值。

---

## B. `legs_order` 与腿数：rev9 的显式表达

**决定**：B1 的 `legs_order_round1/2` 写成 8 元素，作为唯一权威：
- round1：`["C","F","F","C","C","F","F","C"]`
- round2：`["F","C","C","F","F","C","C","F"]`

这与 `thresholds.json:513-534` 的 `b1_expanded_leg_order` 逐项相同，也与 X1S 的 8 元素序相同（`criteria.json:1659-1669`）。`rule_b1.legs_per_arm_per_round=4`（`:1764`）与 `timed_samples_per_leg=60`（`:1763`）**不变**。

**逐场景腿数（不变，总计仍 84）**：

| 场景 | 协议 | 轮内腿数 | 总腿数 | 每腿样本 |
|---|---|---:|---:|---:|
| F1.select-1 | json-pipeline | 6（A/C/F 各 2） | 12 | 125 |
| F1.select-1 | protobuf-pipeline | 6 | 12 | 125 |
| L1.list-20 | json-pipeline | 4 | 8 | 125 |
| B1.batch-20 | json-pipeline | 8（C/F 各 4） | 16 | 60 |
| H1.content-20mb | json-cursor | 4 | 8 | 20 |
| X1L.ladder | json-pipeline | 2 | 4 | 4×50 请求 |
| W1.insert | json-pipeline | 4 | 8 | 20 |
| SOAK.c8 | json-pipeline | 0 | 0 | — |
| X1S.c8-sustained | json-pipeline | 8 | 16 | 8×500 |
| **合计** | | | **84** | |

**若 Branch B 选择删除 B1（scope reduction）**：总腿数 **68**（84−16），分项为 F1 json 12 + F1 pb 12 + L1 8 + H1 8 + X1L 4 + W1 8 + X1S 16。这是 pre-freeze 的 scope 变更，必须由协调者/用户批准并写入 `scope.scope_reduction_vs_v8`，不得在测量后做。

**改动点**：
- `criteria.json:1521-1532`：4 元素 → 8 元素（rev9 新版本；旧 v8 文件不改）。
- `checks/check.py:898-932`：`expected_legs_per_scenario` 对 B1 改为 `len(order1)//len(arms)`，并断言 `== rule_b1.legs_per_arm_per_round == 4`；删除「4 元素是 leg count 之外的交错模式」注释。
- `checks/check.py:956-971`（G2.3）：`order_len == 8`；`:973-985`（G2.4/G2.4b）：由「周期展开」改为「8 元素恒等」，并仍与 X1S 序逐项相等。
- `legs/scripts/plan.py:41-44`：删除 `expanded = {"B1.batch-20": limits["b1_expanded_leg_order"]}`，直接读 criteria 的 8 元素；`:68-86` 的 `observed != total` 断言保留；`:88-95` 的 84 总数断言保留。
- `legs/plan.txt`：重新生成；预期**逐字节不变**（当前 sha256 `d8f35529…`，86 行 / 3663 B，见 `legs/drivers.sha256` 当前值行）。这是「表达改变、语义不变」的最强证据。
- `thresholds.json:39-41` 值不变；`:503-535` 把 `must_not_use_as_leg_count` 改为 `b1_leg_order_source`，保留 `b1_expanded_leg_order` 作为等值 pin；新增 `b1_pacing` 块；更新 `criteria_identity` 与 `scenario_legs[*].source` 的旧行号（当前 `:468/:472/:480/:500` 指向的 v7 行号已漂移）。
- `checks/README.md:140-151` 同步 G2.3/G2.4/G2.12 文字。

---

## C. G5.7 / 字节不变量：精确规格

**判据原文**：`void_conditions[4]`「响应字节与参考值不符（掩码 `query_duration_ms` 后必须逐字节相同）」（`criteria.json:1975`）。rev9 只把这个原文实现成可执行规格，不新增门槛。

**掩码规格（`byte_invariant`，新增 criteria 块，checker 逐字读取）**：
- **JSON**（F1 json / L1 / B1 / W1 / H1 cursor）：字符串感知的字节扫描器，只在对象键位于字符串外时匹配：
  - 键 `query_duration_ms`：值 token（数字）→ `0`；
  - 键 `last_insert_rowid`：值 token（整数）→ `0`；
  - 键 `baton`：值 token（字符串）→ `"<MASKED>"`。
  其余字节**原样拷贝**，不重新序列化；不得用会匹配字符串内容的朴素正则。
- **protobuf**（F1 pb）：wire 级 walker 定位每个 `StmtResult` 的 field 8（`query_duration_ms`，fixed64）→ 8 个 `0x00`；field 4（`last_insert_rowid`，varint）→ 同长度 varint 0（值字节全 `0x80`、末字节 `0x00`）。保留 tag 与长度字节。
- **发现式 Gate 0**：同一请求连发 5 次，逐字节 diff；差异区间集合必须**恰好等于**声明的掩码 span 集合。任何未声明差异 ⇒ `NP-INSTRUMENT`，不得开跑。这证明掩码不是事后挑的。

**证据字段**：每条 timed `raw.jsonl` 增加 `mask_spec_id`、`response_masked_sha256`、`response_masked_bytes`、`request_entries`、`response_execute_entries`、`response_close_entries`、`response_error_entries`。`response_bytes` 保留但**只报告**，不再参与任何门禁。当前 `runner.py:551` 只写 `response_bytes`，必须扩展（见 §F）。

**门禁规则（重写 G5.7）**：
1. 同一 `(scenario, protocol)` 的全部 timed 样本（跨两臂、两轮、全部腿）的 `response_masked_sha256` 必须等于唯一参考值；出现两个及以上 mode ⇒ **FAIL**（不是 void）。
2. `payload_probe.byte_identity.consistent` 必须为 `true` 且 `comparisons >= 2`；`false` ⇒ FAIL；`null`/不足 2 次 ⇒ `NP-INSTRUMENT`。
3. 掩码 span 数必须等于 schema 期望（B1：20 个 execute result 的 duration span；F1/L1/W1：1 个；W1 另 1 个 rowid；H1：每步 1 个）；span 数不符 ⇒ FAIL（先于哈希比较，能直接抓到丢 entry）。
4. 负向控制：改动一个未被掩码的行值/列名/状态 ⇒ checker 必须 FAIL；只改 `query_duration_ms` ⇒ 必须 PASS；在 Gate 0 fixture 上证明。
5. **不掩盖真实回归的论证**：掩码字段不参与任何门禁统计（延迟来自 `duration_ms`；行数来自解析后的 `rows`；entry 数来自 `response_execute_entries`）；非掩码字节全部进入 SHA-256；掩码集合由 Gate 0 的差异发现得到，不是假设；两臂使用同一 `mask_spec_id`；负向控制证明检测能力。

**checker 同步**：`checks/check.py:1939-1956` 的 G5.7 重写；新增 `G5.8`（entry 数，见 §E）；`checks/second_impl.py` 增加独立的掩码哈希/ span 计数实现（用 fixture 与主实现逐字节对拍）；`checks/check-pins.json`、`freeze.json:397-403` 的 `checker`、`freeze.txt` 的 `checker_main=` 同步新 sha；新增 `verify-v9/v9-audit.md` 独立复验。

---

## D. rerun-aware 布局与账本

**布局（槽位不增）**：

```
legs/<leg_id>/                  # 与 plan.txt 一一对应，仍是 84 个顶层目录
  leg.txt  meta.json  raw.jsonl  summary.json  summary.md
  void/attempt-0/               # 首次作废的完整证据（原样移动，字节不变）
  void/attempt-1/               # 第 2 次作废（如有）
```

- 接受的重跑写回**同一** `<leg_id>` 根（不新建 `-rerunN` 顶层目录）；`meta.json.rerun_index = 0|1|2`，`meta.void_attempts[]` 列出每次 `void/attempt-k` 的 `raw_sha256`、`void_reasons`、`start_utc`、`end_utc`、`commit`。
- 端口：每个槽位保留 `plan.txt` 分配的 25000–25083；重跑复用同一端口，前提是上一栈已停、`port_listening_before=false`（`legrun.py:256-273` 的 preflight 已检查）。不新增端口段。
- **立即重跑**：一旦 VOID，在开始下一条槽位之前完成同一槽位的下一次尝试；这样 LEDGER 的一条槽位行 `start_utc` 仍严格单调，且 G6.10 的 `[end_utc, next start_utc)` 窗口成立。

**LEDGER 行语义（每槽位恰好一行，84 行）**：`leg_id`、`scenario`、`arm`、`round`、`index`、`rerun_index`、`raw_sha256`（接受尝试的根 `raw.jsonl`）、`soak_raw_sha256`、`start_utc`/`end_utc`（接受尝试）、`void_attempts[]`（每次作废的锚）、`commit`。不追加同 `leg_id` 的第二行。

**G2/G6 规则**：
- **接受**：84 个顶层腿目录、每槽位一个 `leg.txt`、`rerun_index<=2`、`void/attempt-*` 子目录、接受尝试的样本数等于冻结值；立即重跑造成的单槽位多次尝试不改变 84。
- **拒绝**：顶层 `-rerunN` 目录；>84 腿目录；同一槽位两个接受尝试；`rerun_index>2`；声明的 `void/attempt-k` 缺失或 sha 不符；接受尝试的 `start_utc` 晚于下一槽位的 `start_utc`（G6.9）；LEDGER 同 `leg_id` 重复行（G6.8）；`r84-leg:` 消息的 `leg_id` 带 `-rerunN`（rule_8 语法，`r84_campaign.py:56-59`）。
- **新增 G6.14**：`void_attempts[*].raw_sha256` 必须等于 `void/attempt-k/raw.jsonl` 实测 sha；**G6.15**：LEDGER `rerun_index` 必须等于 `meta.json.rerun_index`。
- **VOID 尝试的提交**：用 `r84-void:` 前缀（不匹配 rule_8 的 `r84-leg:`），不参与 G6.10 的 per-leg commit 窗口；接受尝试的 `r84-leg:` 提交仍在其窗口内。
- **最多 2 次重跑**（3 次尝试），沿用 `retest_rule`（`criteria.json:1968`）与 `rerun_index` 解析（`checks/check.py:1073`、`:1362-1382`）；第 3 次仍 void ⇒ `slot_exhausted` ⇒ 该门 `NOT_PROVEN(NP-VOID)`。
- **不得补跑洗掉**：`fail_conditions[0]`（5xx/outcome_unknown/503/audit_unavailable）、`fail_conditions[1]`（审计链不连续）、新增 `fail_conditions[2]`（entry 数/掩码后字节/结构不符，Branch A）、性能阈值未达、以及任何 `r84-leg:` 提交后的结果；只有 `void_conditions[0..8]` + V11/V12 可重跑。

---

## E. 静默丢 entry 缺陷：两分支处置

**新增腿级不变量**：每个 pipeline 样本 `response_execute_entries == request_entries - close_entries`，`response_close_entries == 1`，`response_error_entries == 0`；B1 期望 20 execute + 1 close（`criteria.json:1762` 的 20 连发；`hrana_http.go:1001-1004` 的 per-entry hop）。H1 另要求 `response_rows == 8625`。

**三层落点**：
- **driver**：`runner._pipeline_measurement` 记录 `execute_entries`、`close_entries`、`error_entries`、`request_entries`；数量不符时写 `outcome="entry_mismatch"`、`error_code="execute_entry_count_mismatch"`（当前只写 `row_count_mismatch`，`runner.py:535-541`）。
- **checker**：新增 `G5.8` 读上述字段并逐样本比较；任何不符 ⇒ FAIL（Branch A）或 `NP-PLATFORM`（Branch B，见下）；G5 组 FAIL 折叠为 round FAIL（`checks/check.py:3434-3480`）。
- **criteria**：新增 `performance.response_entry_invariant` 块 + `fail_conditions[2]`；`known_gaps[KG-17]` 记录 Branch B 的归因；`void_conditions[3]` 收窄为「fixture 不完整」；完整 fixture 下的 L1/B1 行数不符一律 FAIL（当前 `criteria.json:1974` 把 L1 `row_count_mismatch` 当 void，而 `classify_record` 实际返回 fail，`checks/check.py:1326-1354`，这是 checker/判据的既存不一致，rev9 必须对齐；收紧方向）。

**两分支（必须在冻结前由独立调查者给出结论，不得假定）**：

| 分支 | 判定条件 | rev9 处置 | 对判决的影响 |
|---|---|---|---|
| **A 候选专属** | 候选 worker/platform 的 B1 丢 entry；base+candidate 四格中 base 格 0 丢、候选格 >0，或候选显著高于 base（Fisher p<0.05） | **阻断冻结**：候选需修复并重新出二进制；Gate 0-ENTRY 复测 0 丢；rev9 的 `fail_conditions[2]` 为 FAIL-class | 不修复则 rev9 不得冻结；修复后按新候选 commit 重钉 |
| **B 平台既有** | base 与候选在相同 B1 形状下都丢，丢率差异不显著；复现于 base worker/platform | `known_gaps[KG-17]` + `entry_invariant.mode="platform_known_gap"`；`G5.8` 映射 `NP-PLATFORM`；B1 门 `NOT_PROVEN(NP-PLATFORM)`；r84 无 NOT_PROVEN 合入通道（`criteria.json:746-753`） | 整轮不可合入；唯一出路是 pre-freeze 修平台（新 base/新轮）或经用户授权把 B1 从 scope 删除（68 腿） |

**归因实验（Gate 0-ENTRY，非测量腿）**：4 格 × 200 个 B1 样本 × 3 次重复（base platform+base worker / base platform+candidate worker / candidate platform+base worker / candidate platform+candidate worker），记录每样本 entry 数、rows、status、request/response 字节、`request_id`；产物 `gate0/entry-parity/`（manifest + raw，不进 84 腿）。判据：base 格 0 丢是 Branch A 的必要条件；base 格 >0 且候选格差异不显著是 Branch B 的必要条件；其余为 `NP-INSTRUMENT`（归因不清，不得开跑）。

**NP-ID**：推荐新增 `NP-PLATFORM`（语义：平台既有缺陷使门不可评估，非候选因果），插入 `statistics_v84.not_proven_reasons` / `reason_priority`（`criteria.json:2273-2289`）与 `rule_b1.not_proven_reasons`（`:1751-1757`）；若协调者拒绝扩展 NP 词汇，则用 `NP-INSTRUMENT` + `cause="platform_entry_loss"`，并在 `deviations.md` 登记语义折衷。必须二选一，不得静默用 `NP-VOID`。

---

## F. 完整改动清单与冻结程序

**相对 v8 的改动项**：

| 文件 | rev9 改动 | 必须重新冻结 | 独立复验 |
|---|---|---|---|
| `criteria.json` | B1 `legs_order` 8 元素（`:1521-1532`）；`response_entry_invariant`；`fail_conditions[2]`；`void_conditions[3]` 收窄；`byte_invariant`；`rerun_layout`；`B1 pacing`；`revision_9` 块；`known_gaps[KG-17]`；`freeze_revision.revision=9`；更新 `revision_4.numeric_authority` 的引用行号 | 是 | 是（确定性生成 + 叶子 diff） |
| `r84-criteria-delta.md` | 新增 `revision_9` 操作块与 post-merge assertions | 是 | 是 |
| `thresholds.json` + `checks/thresholds.json` | **40 个阈值值全部不变**；新增 `b1_pacing`、`b1_leg_order` pin；更新 `criteria_identity` 与漂移的 source 行号；两份逐字节相同 | 是 | 是（逐值 diff） |
| `checks/check.py` | 重写 G5.7；新增 G5.8/G6.14/G6.15；G2.3/G2.4/G2.8-G2.12 的 8 元素与 rerun 槽位；`classify_record` 加 scenario 上下文；新 mutation 用例 | 是 | 是（自测/crosscheck/mutation/liveness） |
| `checks/second_impl.py` | 独立掩码哈希/span 计数/entry 计数实现 | 是 | 是（对拍） |
| `checks/check-pins.json` | 新 criteria/thresholds/freeze/checker/second_impl sha | 是 | 是 |
| `checks/README.md` | 记录 G5.7/G5.8/G6.14/G6.15 与新的折叠映射 | 是 | 是 |
| `protocol.md` | §5 B1 8 元素 + 3×20 块；§8 rerun 布局与 FAIL/void 边界 | 是 | 是 |
| `gate0.md` | 新增 Gate 0-ENTRY（4 格归因）与 Gate 0-BYTE（span 发现） | 是 | 是 |
| `adversarial.md` | 新增 entry-loss 对抗用例（drop/duplicate/negative control） | 是 | 是 |
| `FREEZE.md` / `freeze.json` / `freeze.txt` | revision 9；`checker` 新 sha；`frozen_before_any_leg_of_epoch=true`、`frozen_before_any_r84_leg=false`；`epoch=r84-rev9`；v8 腿归档 manifest | 是 | 是 |
| `legs/scripts/plan.py` / `legrun.py` / `r84_campaign.py` / `leglib.py` / `aggregate.py` / `check_invariants.py` / `run_campaign.sh` | 8 元素读法；B1 分块；rerun 槽位；掩码/entry 字段；x1s 不变 | 是（`drivers.sha256` 追加新行） | 是（逐文件 sha + dry-run） |
| `scripts/perf-reliability/issue28/runner.py` / `run.py` | 可选 `sample_pause_every/sample_pause_seconds`（默认 0）；记录掩码 sha/entry 数 | 是（进 drivers 与 freeze.txt） | 是（其它 campaign 回归 smoke） |
| `legs/plan.txt` | 重新生成；预期逐字节不变 | 是（登记 sha） | 是（sha 对比） |
| `legs/LEDGER.jsonl` | rev9 epoch 新文件；v8 的 35 行归档 | 是（空文件 + 归档 manifest） | 是 |
| `verify-v9/v9-audit.md` + `MANIFEST.sha256` | 新独立复验报告 | 是 | 是（由独立验证者写） |

**冻结程序（严格顺序）**：
1. 完成 Branch A/B 归因与 Gate 0-ENTRY / Gate 0-BYTE；把结果、二进制 sha、命令、原始输出落入 `gate0/entry-parity/`、`gate0/byte-spans/`；未完成不得进入第 2 步。
2. 写 `r84-criteria-delta.md` rev9 操作块；`python3 -B make_r84_criteria.py --base v8 --delta rev9 --out /tmp/gen1.json` 连跑两次，sha 必须相同；与 v8 做叶子 diff。
3. 更新 `thresholds.json`（值不变）与 `checks/thresholds.json` 副本，二者逐字节相同；更新 `criteria_identity`。
4. 写新 `checks/check.py`、`second_impl.py`、`check-pins.json`、`checks/README.md`；跑 `--self-test`、`--crosscheck`、`--self-check-mutation`、`--threshold-liveness`、`--legacy-r83`。
5. 更新 drivers 与可选 harness 参数；跑 `plan.py` 生成 `plan.txt`，与 v8 的 sha 对比；跑 `r84_campaign.py --dry-run`（84 行）。
6. 归档 v8 的 35 腿与 LEDGER 到 `legs/_superseded-v8/`（`git mv`，附 `MANIFEST.sha256`；`discover_legs` 已忽略 `_` 前缀，`checks/check.py:1101-1112`）；提交归档；记录 v8 判决不变。
7. 冻结提交 A（五个内容文件 + `freeze.txt` 初版）→ 身份提交 B（写 `freeze_commit`/`freeze_tree`/blob）→ 元数据提交 C；`freeze.txt` 记录 revision 9、supersedes sha、`frozen_before_any_leg_of_epoch=true`、epoch、84 腿、v8 归档 manifest、checker/driver sha。
8. `legs/drivers.sha256` 追加 rev9 当前值行；`freeze.txt` 第二段追加 `drivers_sha256=` 与 `checker_main=` 最终值；提交（这一步必须在独立复验之前完成，复验者才能钉住驱动字节）。
9. 独立验证者复跑第 2–5 步与第 8 步的全部命令，写 `verify-v9/v9-audit.md`；任何一项 FAIL ⇒ 不得开跑。
10. 只有第 8/9 步全 PASS 后，才允许第一条 rev9 性能腿；`min(start_utc) >= freeze_commit committer time + 1 s`（`criteria.json:2371` 的 rule_5）。

**不得事后改判声明**：rev9 只对 rev9 冻结之后的测量腿生效；v8 的 35 条腿保留 v8 判决，不因 rev9 的 checker/字节/entry 规则重新评分、不因 rev9 的冻结而改判；rev9 冻结后不得把未达的字面期望改写为报告项（`criteria.json:745`），不得改阈值/样本量/腿序/统计口径；任何 NOT_PROVEN 不得合入（`:746-753`）。

---

## G. 验证与举证计划（证明 rev9 未放宽）

**逐条 diff 证明**：
1. **阈值**：比较 v8 与 v9 的 `thresholds.json` 40 个 `(name, value)` 对，输出差集必须为空；`criteria_line_text` 只允许因插入导致行号漂移，值必须逐字相同。命令：`python3 -B` 读取两份 `thresholds.json` 的 `entries[*].name/value` 与 `criteria_line_text`，排序后 diff。
2. **样本量**：F1/L1 125、B1 60、H1 20、W1 20、X1L 50、X1S 500/3200/4000/16 全部不变；B1 的 60 不得下降（`criteria.json:1223`）。
3. **统计口径**：`performance.statistics`、`statistics_v84`（tm10、线性分位、bootstrap 2000/seed 20261108、Fisher、tail 4.0 ms、slow 带、reason_priority）逐字段 diff；除新增 `NP-PLATFORM` 外不得有值变化；若新增 NP，必须给出 `reason_priority` 的新全序与所有 `gate_reason_closure` 的闭包更新。
4. **腿序/腿数**：`plan.py` 在 v9 上生成 84 行，与 v8 的 `plan.txt` 逐字节相同（预期 sha `d8f35529…`）；逐场景分项表（§B）相等。
5. **PASS 集合包含关系**：对同一 raw 数据，v9 的 PASS 集合 ⊆ v8 的 PASS 集合，因为 v9 只新增约束（entry 数、掩码字节、rerun 槽位、结构 mismatch 由 void 收紧为 FAIL），未删除/放宽任何既有约束；唯一例外是 B1 pacing 改变输入分布，它不是判决规则，必须在 `revision_9.relaxations` 以「测量条件变更，非阈值变更」单独披露并由协调者批准。
6. **checker 独立性**：`second_impl.py` 对同一 fixture 独立复算掩码哈希、entry 计数、tm10/CI/Fisher，主实现与第二实现的差异必须为 0；`--crosscheck` 覆盖。
7. **新检查的变异矩阵**（至少 12 条）：改一个非掩码字节 ⇒ FAIL；只改 duration ⇒ PASS；删 1 个 execute entry ⇒ FAIL；加 1 个 ⇒ FAIL；B1 19/20 行 ⇒ FAIL；顶层 `-rerun1` 目录 ⇒ FAIL；槽位内 `void/attempt-0` + 接受根 ⇒ PASS；LEDGER 重复 id ⇒ FAIL；接受行 start 晚于下一槽位 ⇒ FAIL；`r84-void:` 提交不触发 rule_8 ⇒ PASS；`void/attempt-k` sha 不符 ⇒ FAIL；Branch B 的 `NP-PLATFORM` 折叠 ⇒ NOT_PROVEN 且 `MERGE_ALLOWED:false`。
8. **冻结顺序举证**：把第 2–8 步的命令、退出码、sha256 写入 `verify-v9/v9-audit.md` 的 A①–A⑨；每条腿的 `leg.txt` 记录 `criteria_sha256`、`freeze_commit`、`freeze_tree`、`protocol_sha256`、`freeze_tag_object`（`rule_3a`）。
9. **独立复验**：验证者必须在冻结目录的**副本**上跑 mutation，不得改 `D` 的字节；复验前后 7 个核心文件 sha 不变；报告给出 `OVERALL: PASS/FAIL` 与阻断项。

---

## H. 风险与需协调者裁决的开放问题

1. **B1 pacing 是否批准**：A1（3×20 + 2.0 s）是测量条件变更，不是阈值放宽；但 `X1S.pacing_rule`（`criteria.json:1927`）明写「不得为规避 429 调整块间隔」，rev9 必须以「pre-freeze 修正、非事后」论证，并引用 `scenario_sample_size_note`（`:1695`）的 R62 先例。需协调者/用户裁决。
2. **B1 n=60 是否保持不变**：`revision_4.numeric_authority.sample_sizes.note` 明写「只允许上调」（`:1223`）；若协调者选择 A3（n=20），必须作为 relaxation 由用户授权，并重述 MDE 19.4–33.7% 的代价。建议保持 60。
3. **Entry-loss 分支**：Branch A（候选专属）⇒ 阻断冻结、候选修复后重钉；Branch B（平台既有）⇒ `known_gaps[KG-17]` + `NP-PLATFORM`（或 `NP-INSTRUMENT` + cause）⇒ B1 门 NOT_PROVEN、整轮不可合入。需协调者在看到归因实验后裁决，且不得在归因未定时冻结。
4. **是否全量重跑 84 腿**：rev9 的 driver 新增掩码/entry 字段，v8 的 35 腿 raw 不含这些字段，无法在 rev9 checker 下举证；建议全量重跑并把 v8 35 腿归档为 `_superseded-v8`。替代方案（只重跑 B1、F1/L1 沿用）无法满足 §C 的逐样本掩码举证，不建议。需协调者批准 epoch 重置与归档。
5. **rerun 调度**：立即同槽位重跑（保 G6.9 单调）vs 收尾后补跑（会破坏单调）；建议立即。需确认是否接受「VOID 后停在该槽位、不前进」的执行纪律。
6. **rerun 端口**：复用槽位端口 vs 新端口段；建议复用（前提是上一栈已停、preflight 端口空闲），避免改 `plan.txt` 与 84 槽位映射。需确认。
7. **结构 mismatch 的 void→FAIL 收紧**：`void_conditions[3]` 当前把 L1 `row_count_mismatch` 当 void（`:1974`），而 checker 实际判 fail（`check.py:1326-1354`）；rev9 建议收窄为「fixture 不完整 ⇒ void；完整 fixture 下的行数/entry 数不符 ⇒ FAIL」。这是收紧，不是放宽，但会减少可重跑情形；需确认。
8. **新 NP 词汇**：新增 `NP-PLATFORM` 会改动 `not_proven_reasons` / `reason_priority` / `gate_reason_closure` / checker 常量，必须由独立验证者复验；若协调者拒绝，需接受 `NP-INSTRUMENT` + cause 的语义折衷。需裁决。
9. **harness 改动面**：`scripts/perf-reliability/issue28/runner.py` 是共享文件；建议只加默认关闭的可选参数（`sample_pause_every`、`sample_pause_seconds`、`record_masked_sha`），并把 sha 进 `drivers.sha256` 与 `freeze.txt`。是否允许改共享 harness，需确认。
10. **`frozen_before_any_r84_leg` 语义**：rev9 冻结时已有 35 条 v8 腿，不能写 `true`；建议新增 `frozen_before_any_leg_of_epoch=true`、`epoch=r84-rev9`、`frozen_before_any_r84_leg=false`，并更新 G1.5（`check.py:728-730`）与 G1.11（`:808-836`）。这是对冻结语义的修改，需批准。
11. **G5.7 的处置**：删除未掩码 `response_bytes` 等值检查是「让 checker 对齐判据原文」，不是删除门槛；但必须把它记录为 checker defect fix（`deviations.md`），并由独立验证者确认新 G5.7 仍然 FAIL-class。需确认措辞。
12. **Branch A 的候选修复时间**：若候选需改代码，`e5607b14` 不再是候选，rev9 的 `candidate`/`freeze.txt`/`plan` 必须重钉新 commit；在修复与复测完成前不得冻结。需协调者给出时间窗。
13. **v8 35 腿的未提交目录**：当前工作树中 35 个腿目录为 untracked（`git status` 观测），归档前必须先提交或 `git mv` 到 `_superseded-v8`，否则 `freeze.json.r84_measurement_data_in_repo` 与 G6 锚点不一致；需确认归档提交由谁执行。
14. **B1 块大小 20 vs 22**：22×22=484 < 500，但 warmup/probe 会抢占额度；20 留 60 次余量。若 Gate 0 仍见 rate_limit，可把块大小降到 18 或把停顿加到 2.5 s；该值必须在冻结前定死，不得运行中调整。
15. **掩码是否覆盖所有场景**：建议所有场景都记录 `response_masked_sha256`（统一证据），但门禁只对 gated scenarios 强制同值；若只为 B1 记录，F1/L1 的字节不变量仍无逐样本证据，不建议。

---

### Critical Files for Implementation

- /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/criteria.json
- /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/checks/check.py
- /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/thresholds.json
- /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/legs/scripts/legrun.py
- /private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/legs/scripts/plan.py
