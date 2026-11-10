# r84 阶段 B：更正 1（追加式）

## 0. 性质声明

- 本文件是**追加式更正**。它**不修改、不删除、不重写**任何既有报告：`b1-fail-verification.md`、
  `b1-void-plan-decision.md`、`README.md` 与 `stageB-campaign/README.md` 全部保持原样。
- 本文件**只**更正下面点名的具体主张（COR-1…COR-4）。未被点名的段落、数字与结论保持原样。
- **rev8 的总体判决（不可合入）不变**：更正后三条独立充分理由仍全部成立，其中第 (2) 条的方向被加强
  （B1 三腿本应全部 VOID），不是减弱。
- 本文件不改判据、不改驱动、不重跑任何腿、不产生新的测量；全部事实来自冻结代码、既有 raw/meta、
  以及下方两份归档报告的实测记录。
- 被引用的既有报告（原样保留，sha256 与行数照抄归档登记）：

| 文件 | 行数 | 字节数 | sha256 |
|---|---:|---:|---|
| `b1-fail-verification.md` | 310 | 30,441 | `1a5852aeb0f5871af5ce13217efcc1fd75717b8a254753a76c4f21e8ab12fc61` |
| `b1-void-plan-decision.md` | 181 | 25,484 | `1a578d97bc8fdf63024b5ec5ba4fee886fd89d359c34f7412497ee5c940ebbbb` |

- 本文件引用的两份新归档（逐字节复制，`cmp` 一致；性质见 §1）：

| 归档文件 | 源路径 | 行数 | 字节数 | sha256 |
|---|---|---:|---:|---|
| `drop-entry-investigation.md` | `/private/tmp/r84-drop-investigate/findings.md` | 284 | 21,592 | `01289731e65e6a2a5c91ec349fca62c85602111ecc39260e19876580120bef6d` |
| `drop-entry-verification.md` | `/private/tmp/r84-drop-verify/report.md` | 353 | 27,335 | `19b488a3893f6f70a4c46ccfbd06d39674febabb00c5ad1bded63b3ccbdcd8a7` |

## 1. 触发

独立验证 `drop-entry-verification.md`（`VERDICT: PASS`）逐条复核了调查主张，并自取证据重判：

| 编号 | 标题 | 判定 |
|---|---|---|
| P1 | 三臂平台/worker 二进制同一性 | CONFIRMED（三臂同二进制）/ REFUTED（「A 臂用 base worker」子命题） |
| P2 | harness 分类覆盖 | PASS（CONFIRMED） |
| P3 | 平台语义：per-step 准入 → error entry，HTTP 仍 200 | PASS（CONFIRMED） |
| P4 | 字节算术：替换，而非删除 | PASS（CONFIRMED，间接但闭合） |
| P5 | 计数对齐 | PASS（CONFIRMED） |
| P6 | 候选 diff 范围 | PASS（CONFIRMED） |
| P7 | 偏差记录冲突 | PASS（CONFIRMED 调查者；`deviations.md` 该句 REFUTED） |
| P8 | 仪器缺口 | PASS（CONFIRMED） |

**三方归属结论**（该报告自取证据得出）：`Branch B`——平台既有行为按设计（per-step `quota_exceeded`
error entry）+ campaign 采样与冻结 500 rps 冲突 + harness 分类缺陷；`Branch A`（候选专属缺陷）由
三条彼此独立的否证排除（同二进制、C 臂复现、diff 范围）。

本条更正链的效力排序：`b1-fail-verification.md` 的 C1/C3/C4 保留（§3）；其 C5 与 C2 的腿级分类被本
文件更正（§2）；`drop-entry-investigation.md` 是调查者主张，`drop-entry-verification.md` 是独立验证，
两者都不改写既有报告，只在其后追加本文件与 `deviations.md` 的 D-19。

## 2. 更正项

### COR-1（C5 的机制与措辞）

**原文引用**（`b1-fail-verification.md:245`）：

> **定性：平台侧在 wire 上静默丢 execute entry（HTTP 200、有效 JSON、无 error entry），
> 不是 harness 期望不符，也不是 harness 解析问题**

同段并写：

> 因此丢 entry 发生在本次未定位的更低/共享层（worker batch 回复消费或其它路径），
> 这一点是推断而非实跑证明。

**实测证据**：

1. 平台对每条顶层 execute 独立走一次准入；被令牌桶拒绝时**不丢条目**，而是按 Hrana 语义追加一条
   `{"type":"error","error":{"code":"quota_exceeded","message":"quota_exceeded"}}`，pipeline 继续，
   外层 HTTP 仍为 200。代码路径：`prototypes/v1/platform/hrana_http.go:498`（`case "execute"`）、
   `:508`（`reply.unknown` 才中止）、`:512-514`（追加 error entry）；
   语义依据 `hrana_http.go:893-897` 的注释（「a failure the platform proved — settled or rejected —
   stays a step error and the pipeline continues」）；派发入口 `hrana_http.go:995`、
   `/v1/sql/statement` 在 `:1081`；错误分类 `sqlcontract/contract.go:178`（`quota_exceeded` → `Capacity`）、
   `contract.go:445-456`（`Unknown(429)=false`）。
2. **逐字节可复算**（`drop-entry-verification.md` P4）：
   - k=0 组（20 行、无拒绝）直接反解单条 ok execute entry = **243.5–243.7 B**；
   - 「一条 ok entry 被 77 B error entry 替换」模型在六个分组（C k=1/2、F1 k=1/2、F2 k=1/2）给出隐含
     X_ok = **242.4–243.4 B（极差 0.94 B）**；
   - 「整条删除、无 error entry」模型要求 X_ok 从 246.8 单调升到 251.9（极差 5.11 B），并留下
     **k×68–75 B** 的结构性残差（k=1：+59.7/+60.3/+75.1 B；k=2：+141.0/+148.3/+135.4 B）；
   - 用同一重建器计算整包 429 体 = **211 B**，与 raw 记录的 C 腿 429 样本 `response_bytes=211`
     **逐字节相等**，证明该重建器的字段集与换行规则准确。
3. harness 侧：`scripts/perf-reliability/issue28/hrana.py:292-299` 对 `type=="error"` 正确产出
   `ok=False` 且保留 `error.code`；缺陷在 `runner.py:538-541` 对 `kind=="batch"` 的后置覆盖（见 COR-2）。

**更正后表述**：

> HTTP 200 的 mismatch 样本并非平台丢条。每个被拒的顶层 execute 在 pipeline 响应体内被替换为一条
> 77 B 的 `type:"error"`、`code=quota_exceeded` entry（ok entry ≈243 B 被替换），因此响应体短
> ~166–184 B/条。`runner.py:538-541` 的 batch 分类随后把 `quota_exceeded` 覆盖为
> `row_count_mismatch`，使冻结的 `void_conditions[1]` 失效。**解析无问题、分类有缺陷**。

**哪些部分保留**：

- 「请求确为 20 条 execute」保留：`request_bytes=1413` 在 ok 与 mismatch 样本中恒等。
- 「解析器不丢条目」保留：`hrana.py` 逐条 append，解析失败会记 `decode_error` 而非 `mismatch`。
- 「`status=429` 与 `mismatch` 不在同一样本」「首异常都在第 25 样本」保留（`drop-entry-verification.md`
  P5 与 P7 复核）。
- **撤回**：整条 entry 缺失、「150–190 B 的 entry 大小」、「更低/共享层（worker batch 回复消费）」
  的推断、以及「不是 harness 问题」这一半措辞（改为「解析无问题、分类有缺陷」）。

### COR-2（C2 的腿级分类）

**原文引用**（`b1-fail-verification.md:67`、`:106`）：

> 三条 B1 腿各有 19 条 `outcome=mismatch` / `error_code=row_count_mismatch`；冻结 delta 兜底行把
> 「`outcome != ok` 或 `error_code != ''`」判 fail，`check.py:1326-1355` 逐字实现；用冻结 checker
> 分类得到 `fail=19`，`phase_b` 判 FAIL。

> Result：CONFIRMED。冻结 checker 对三条腿的分类恰为 `fail=19/19/19`、`void=0/0/1`（第 33 腿的 429 记 void）

**实测证据**：

1. 冻结判据明写 `criteria.json:1972`（`performance.void_conditions[1]`）：
   「出现 429 或任何配额拒绝（**含 pipeline 内 quota_exceeded**）」。
2. 冻结驱动**已实现**该检查：`legs/scripts/legrun.py:536-538`——
   `if any(item.error_code in ("quota_exceeded", "session_limit", "concurrency_limit") for item in timed): void.append("quota_rejection")`。
   另有 `legrun.py:532-533` 对顶层 `status == 429` 记 `void.append("http_429")`。
3. 但该检查**永远看不到** `quota_exceeded`：`runner.py:527-532` 先由 `failures[0]` 写
   `error_code` 与 `outcome="error"`，随后 `runner.py:538-541` 对 `kind=="batch"` 无条件覆盖为
   `outcome="mismatch"` / `error_code="row_count_mismatch"`。
4. 因此三腿的实测分类应为：C 腿（顶层 429 + 21 条 pipeline 内拒绝）、F1（20 条）、F2（22 条）
   **全部命中 `void_conditions[1]` ⇒ 三条腿都应 VOID**；实际只有 C 腿被判 VOID，且是因为
   open 级整包 429（`legrun.py:532-533`），不是 pipeline 内拒绝。

**更正后表述**：

> B1 三条腿**全部**触发冻结 `void_conditions[1]`；按判据应全部 VOID。当前只有 C 腿因 open 级整包
> 429 被标 VOID，F1/F2 因 `runner.py:538-541` 覆盖 `error_code` 而逃过 void 检查，被误记为
> `mismatch`（进而被 checker 计为 fail-class）。

**哪些部分保留（不变）**：

- **B1 门仍 `NOT_PROVEN`，rev8 仍不可合入**。冻结 `rule_b1` 要求每臂每轮 4 条腿 × 2 轮 × 2 臂 =
  **16 条腿**；当前只有 3 条（`legs/plan.txt` 的 16 条 B1 腿里只跑了前 3 条）。三条腿即使全部 VOID，
  门级仍是「不可计算」，不是「通过」。
- 「只重跑第 33 腿不能把 B1 门变为可通过」保留：F1/F2 现有记录按判据也是 void-class，
  且第 2 轮完全缺失。
- C 腿的 429 属 void（`criteria.json:1972` 的第一分句）这一点保留。

### COR-3（D-18 第 489 行的事实表述）

**原文引用**（`deviations.md:489`，D-18 正文）：

> 同批 F 臂两条 B1 腿同样有 22 / 25 次 `rate_limit` 拒绝（它们恰好没有落进计时样本）。

**实测证据**（`drop-entry-verification.md` P7，本轮复核 raw）：

- `b1-json-pipeline-f-r1-1`：19 条 mismatch（18 条 `rows=19`、1 条 `rows=18`）⇒ **计时内拒绝 20 条**，
  首个异常在第 25 个样本；
- `b1-json-pipeline-f-r1-2`：19 条 mismatch（16 条 `rows=19`、3 条 `rows=18`）⇒ **计时内拒绝 22 条**，
  首个异常同样在第 25 个样本；
- 两腿各另有 payload probe 拒绝 2 / 3 条；F 臂无顶层 429。

**更正后表述**：

> F 臂两条 B1 腿的拒绝**确实落进了计时样本**（20 / 22 条），只是以 step 级 `quota_exceeded` error
> entry 的形式存在，被 harness 覆盖成 `row_count_mismatch`，因而没有触发顶层 429 的 void 记录。

**处置**：按追加-only 纪律，**不修改 `deviations.md:489` 原句**；改为在文件末尾追加 D-19 记录本条
更正（见 `deviations.md` D-19）。

**附加小错（不影响任何判定，仅登记）**：D-18 写 C 腿 429 在「第 34 条计时样本」，raw 实为
`sample_index=35`（`duration_ms=149.70` 一致），属 1-based/0-based 表述偏差。

### COR-4（协调者任务书的转述错误；不归因任何报告）

**原文引用**（任务书，非仓库文件）：

> A 臂用 base worker `1330e399…`

**实测证据**：

1. 35 个 `meta.json` 与三腿 `leg.txt`：A（8 腿）/C（13 腿）/F（14 腿）三臂的
   `platform_sha256_start/end` 全为 `a51b5725…`，`worker_sha256_start/end` 全为 `b6952052…`。
2. `legs/scripts/leglib.py:40` 定义 `WORKER_BASE = BIN / "peri-loom-base"`、`:45` 定义
   `SHA_WORKER_BASE = "1330e399…"`；在 `legs/scripts/` 全目录 `grep` 只命中这两处**定义**，
   **没有任何使用点**。
3. `legs/scripts/legrun.py:274` 硬校验
   `worker_sha_start != leglib.SHA_WORKER_CAND` ⇒ 任何 A/C/F 腿都不可能用 base worker 启动。
4. `criteria.json` 的 `identity.binaries.worker_baseline_crosscheck_only.role`：
   「只用于 G0-5 的「关掉即旧行为」对照；**不得**出现在任何 A/C/F 腿」。
5. `findings.md` **本身没有主张 worker 差异**：全文 0 次提及 `1330e399`，其 §Q1 与摘要第 4 条明确写
   「A/C/F 同一对二进制」。

**更正后表述**：

> 三臂 A/C/F 使用同一平台二进制（`a51b5725…`）与同一 worker 二进制（`b6952052…`），唯一差别是
> 两个环境变量（`PERI_SESSION_VALIDATION_LOCAL`、`PERI_LEASE_REVALIDATE_INTERVAL_MS`）。
> 「A 臂用 base worker」是任务书转述错误，**不得据此指责 `findings.md`**。

## 3. 保留不变的结论

下列既有结论在本轮复核后**原样保留**，本更正不触碰：

- **C1（无合规重跑路径）**：`criteria.json` 全文唯一 `rerun_index` 提法在 V12（X1S 专用，
  `criteria.json:2338`）；`void_procedure`（`criteria.json:1986`）只规定「把原始数据整体移入
  `legs/<leg>/void/`」；驱动实现的唯一重跑布局（`legrun.py:236-237` 的 `-rerunN` 目录）与 checker 的
  `G2.8/G2.9/G2.11/G2.12` 不相容；原地替换 + 移动 LEDGER 行属手改，被
  `stageB-fix/README.md:370-371` 禁止。结论：**不存在被冻结文本允许且不需手改 LEDGER 的重跑路径**。
- **C3（B1 采样 × 冻结配额的边界型冲突）**：60 样本 × ≈22 次准入在无样本间隔的冻结流程下结构性贴近
  `requests_per_second=500`（`admission.go:154` 初始 tokens = 500；`:229` 回填上限 = 500/s）；
  实测 timed 窗口 1.47–1.52 s、三腿首个异常都在第 25 样本。本轮补充闭合证据：
  `admitted + rejected` 三腿分别为 1365 / 1386 / 1386，其中 1386 = **63 个 pipeline × 22 次准入**
  （60 timed + 3 probe；close 持许可但不耗令牌，`admission.go:190-199`），C 腿少 21 是 open 级 429
  中止了该请求（actions 同步少 20 statement + 1 close）；三腿 `rejection_reasons_total` **100% 为
  `rate_limit`**，与租约/会话无关。
- **C4（G5.7 是 checker 实现缺陷，判据未要求）**：`checks/check.py:1939-1956` 比较**未掩码**的
  `response_bytes` 并要求跨腿恒定；真实 F1 json（309–325，6 个不同值）与 L1（15,624–15,638，5 个不同值）
  的差异精确等于 `query_duration_ms` 的文本长度差；`criteria.json` / `checks/README.md` /
  `r84-criteria-delta.md` 均无该恒定要求；`gate_mapping` 第 (1) 步（`check.py:3472-3479`）把 G5 FAIL
  直接折成整轮 FAIL。

## 4. 新增结论

- **NEW-1（仪器缺陷）**：冻结 `void_conditions[1]` 的「pipeline 内 `quota_exceeded`」子句在共享 harness 中
  **不可达**——`runner.py:538-541` 在 `kind=="batch"` 时覆盖 step 级 `error_code`。判据语义本身正确，
  缺陷在 harness 的分类顺序。修复属 rev9 的仪器工作，**不修改判据文本**。
- **NEW-2（Branch A 排除的结构性证据）**：三臂同二进制（`a51b5725…` / `b6952052…`）+ 候选 diff 12 文件
  （`git diff 5f811433 e5607b14`，+1511/−12）**不含** `hrana_http.go`、`admission.go`、
  `hrana_encoded_execute.go`、`gateway_http.go`、`sqlcontract/` ⇒ 候选在机制上无法决定 Hrana entry 的
  组装/写出或准入判定。加上 C 臂（候选新特性关闭）同样复现，**Branch A 排除**。
- **NEW-3（证据形态缺口）**：`legs/<leg>/raw.jsonl` 的 26 个字段不含响应 body；`meta.json` 的
  `payload_probe` 只保存 `status`/`bytes`/`masked_sha256`（`legrun.py:159-160`），body 在算完长度与
  掩码哈希后立即丢弃。因此「有 error entry」这一结论由**代码路径 + 字节算术**闭合，不是 body 直接观测。

## 5. 影响

- **rev8 判决不变**：仍为不可合入、不重跑。更正只把「B1 三腿被误判为 fail」改为「三腿本应全部 VOID」，
  这使门级状态从「FAIL（3 条腿的 fail-class）」变为「NOT_PROVEN（腿集不完整 + 三腿作废）」，
  **两种状态下都不可合入**。
- **rev9 的 E 段（缺陷 B 的处置）改为「仪器修复 + entry 记账」**：修复 `runner.py` 的 batch 分类顺序，
  使 `void_conditions[1]` 恢复可达；并在报告中显式记账「失败/作废的 entry 是 `type:"error"` entry，
  不是缺失条目」。判据文本（`void_conditions[1]`）**保持不变**，只修复其可达性，不改语义。
- **不重跑、不改判、不改冻结件**：本更正不消耗任何重跑预算，不改变 35 腿证据，不改变
  `criteria.json`/`thresholds.json`/`checks/`/`legs/`/`plan.txt`/`LEDGER.jsonl` 的任何字节。
