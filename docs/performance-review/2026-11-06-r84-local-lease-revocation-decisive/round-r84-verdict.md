# R84 本轮终态判决（rev8）

- 判决时间（`date -u`）：`2026-11-09T06:27:55Z`（UTC 日期 **2026-11-09**）
- 分支：`round/r84-construction`；起点：`main@ea63e9f6`
- 本轮终态代码 HEAD：`782a43d8`（campaign 35 腿 + 归档提交；本判决文档随后单独提交）
- 性质：只读判决。本轮未改判据、未改驱动、未重跑任何腿、未产生新测量。

## 1. 判决

**rev8 不可合入。** 未 push、未 tag、未动 `main`；campaign 于 **35/84 腿**终止并保存终态，**不续跑**。

三条**独立充分**理由（任一成立即不可合入）：

1. **G5.7 是 checker 自行新增、判据未要求的约束** ⇒ 真实 F1/L1 数据必 FAIL，`gate_mapping` 第 (1) 步
   即判整轮 FAIL。`checks/check.py:1939-1956` 比较**未掩码**的 `response_bytes` 并要求跨腿恒定；
   真实 F1 json 的 `response_bytes` 为 309–325（6 个不同值）、L1 为 15,624–15,638（5 个不同值），
   差异精确等于 `query_duration_ms` 的文本长度差。`criteria.json` / `checks/README.md` /
   `r84-criteria-delta.md` 均无该要求；`check.py:3472-3479`（`gate_mapping` 第 (1) 步）把 G5 FAIL
   直接折成整轮 FAIL（已实测）。
2. **B1 门在冻结判据下只有 3/16 腿；三腿均触发 `void_conditions[1]` ⇒ 门级不可计算 ⇒ `NOT_PROVEN`。**
   冻结 `rule_b1` 要求 4 腿/臂/轮 × 2 轮 × 2 臂 = 16 腿（`legs/plan.txt` 的 16 条 B1 腿），实际只跑
   前 3 条。且经本轮更正（§3），这 3 条腿**本应全部 VOID**：`criteria.json:1972` 的
   `void_conditions[1]` 明写「含 pipeline 内 `quota_exceeded`」，`legs/scripts/legrun.py:536-538`
   已实现该检查，但 `scripts/perf-reliability/issue28/runner.py:538-541` 对 `kind=="batch"` 无条件
   覆盖 `error_code`，使该检查不可达。
3. **冻结判据下无合规重跑路径**（C1）：`criteria.json` 全文唯一 `rerun_index` 提法在 V12
   （`criteria.json:2338`，X1S 专用）；`void_procedure`（`criteria.json:1986`）只规定「把原始数据整体
   移入 `legs/<leg>/void/`」；驱动实现的唯一重跑布局（`legs/scripts/legrun.py:236-237` 的 `-rerunN`
   目录）与 checker 的 `G2.8/G2.9/G2.11/G2.12` 不相容；原地替换 + 移动 LEDGER 行属手改，被
   `stageB-fix/README.md:370-371` 禁止。

## 2. campaign 终态

| 项 | 实测 |
|---|---|
| 腿数 | **35 腿 = 34 OK + 1 VOID**（VOID：`b1-json-pipeline-c-r1-1`，`void_reasons=['http_429','quota_rejection']`） |
| 首腿 / 末腿（UTC） | `2026-11-09T05:14:18Z` / `2026-11-09T05:24:23Z` |
| 墙钟 | **605 s（10.1 min）** |
| 单腿时长 | min / 中位 / max = **12 / 14 / 16 s** |
| 序号 → 端口 | 腿 1–35 → 端口 **25000–25034**（递增 1，与 `legs/plan.txt` 前 35 行一一对应；计划端口范围 25000–25083） |
| LEDGER | 35 行，`start_utc` **严格单调**（35/35） |
| raw 完整性 | **35/35** 的 `raw_sha256` 与 `legs/<leg>/raw.jsonl` 实测 sha256 相等 |
| soak 字段 | `soak_raw_sha256` **全为 `null`**、`raw_equals_soak` 全为 `false`（前 35 腿无 X1S/soak 腿） |
| 收尾产物 | **未生成** `legs/perf-results.json` / `summary.md` / `retention.json`（`--closing` 未跑） |
| 提交 | **35 条 `r84-leg:`**（每条只含 `legs/LEDGER.jsonl`）+ **3 条文档提交**（`9c72284e` 预检与驱动 sha、`15e3027f` A 臂自证、`7171bc51` 停跑报告与 D-18）；随后 `782a43d8` 归档两份分析报告 |

腿级不变量（35/35，来自 `stageB-campaign/README.md` §9 与 `meta.json`）：`launcher-stop` clean +
`terminal_proof_written` + `unresolved_operations=false`；审计链 `head_equals_tail`；结束时
`session_seats=0`、`active_permits=0`、`unknown_held_permits=0`；`observer_check.clean=true`；
`audit.durability_source=audit_file_v1`。34 腿 `void_reasons=[] ∧ fail_reasons=[]`。

## 3. B1 三腿的正确分类（本轮更正）

详见 `stageB-fail-analysis/corrigendum-1.md` **COR-2**，并已登记为 `deviations.md` **D-19**。

| 腿 | 端口 | 计时内 pipeline 内拒绝 | 原分类 | 正确分类 |
|---|---:|---:|---|---|
| `b1-json-pipeline-c-r1-1` | 25032 | 21（另有 open 级整包 429 ×1） | **VOID** | **VOID**（两条路径都命中） |
| `b1-json-pipeline-f-r1-1` | 25033 | 20 | OK（`mismatch` ×19） | **VOID** |
| `b1-json-pipeline-f-r1-2` | 25034 | 22 | OK（`mismatch` ×19） | **VOID** |

判据语义正确（`criteria.json:1972`），缺陷在 harness 的分类顺序（`runner.py:538-541` 覆盖
`legrun.py:536-538` 需要读的 `error_code`）。**判据文本不改**；修复属 rev9 的仪器工作。
门级结论不变：B1 只有 3/16 腿 ⇒ `NOT_PROVEN`。

## 4. 「静默丢 entry」的更正

详见 `corrigendum-1.md` **COR-1**。原 C5 的定性「平台侧 wire 级静默丢整条 execute entry、无 error
entry」被更正为 **Branch B**：**平台按设计返回 per-step `quota_exceeded` error entry + campaign 采样与
冻结 500 rps 冲突 + harness 分类缺陷**，非候选专属。

- 代码路径：`hrana_http.go:498` / `:508` / `:512-514`（被拒 execute 追加 `type:"error"` entry）、
  `:893-897`（只有 `unknown` 才中止 pipeline）、`:995` / `:1081`（逐 entry 重新进入网关并派发）；
  `sqlcontract/contract.go:178`（`quota_exceeded` → `Capacity`）、`:445-456`（`Unknown(429)=false`）。
- 字节证据：单条 ok execute entry **243.5–243.7 B**；「替换为 77 B error entry」模型在六组给出
  242.4–243.4 B（极差 0.94 B）；「整条删除」模型留下 **k×68–75 B** 残差；整包 429 体重建 **211 B**
  与实测 **211 B** 逐字节相等。
- 归属证据：三臂 A/C/F 同平台 `a51b5725…` + 同 worker `b6952052…`；候选 diff 12 文件不含
  Hrana 组装/写出、准入、`sqlcontract`；C 臂（候选新特性关闭）同样复现。

## 5. 证据与更正链

```
b1-fail-verification.md（原报告，保留原样；C1/C3/C4 保留，C2/C5 被更正）
  → drop-entry-investigation.md（调查者主张；归档，非证据）
    → drop-entry-verification.md（独立验证，VERDICT: PASS；P1–P8）
      → corrigendum-1.md（本条更正：COR-1…COR-4 + NEW-1…NEW-3）
        → deviations.md D-19（追加登记；不修改 D-18 原句）
```

- 两份新归档与源文件 `cmp` 逐字节一致，sha256/行数/字节数见 `corrigendum-1.md` §0。
- 既有 `b1-fail-verification.md`（310 行 / 30,441 B / `1a5852ae…`）与 `b1-void-plan-decision.md`
  （181 行 / 25,484 B / `1a578d97…`）**未修改**。
- 未修改任何冻结件：`criteria.json`、`thresholds.json`、`plan.txt`、`LEDGER.jsonl`、`checks/`、
  `legs/`、`freeze.json`、`freeze.txt` 在本轮提交中字节不变。

## 6. 未闭合项

1. **无历史响应 body**：P4 的「entry 被替换」是**代码 + 字节算术**推断（`raw.jsonl` 的 26 个字段不含
   body；`payload_probe` 只存 `status`/`bytes`/`masked_sha256`，`legrun.py:159-160`）。补抓一条 19 行
   样本的 body 即可把间接证据变为直接证据。
2. **未逐行核验 `planGuardedBatch` 与准入拒斥的槽位消费语义**：B1 的连续 execute 会被合批（≤8 条），
   一个 entry 在准入处被拒时，批次槽位的消费/泄漏语义未逐行审计；它不改变「响应里出现 error entry」
   的结论，但可能是另一个潜在缺陷。
3. **真实栈未复现**：本轮禁止起服务，归属结论依赖静态代码 + 既有 35 腿数据 + 字节模型。
4. **其余 32 腿与 Gate 0 / 对抗 / 崩溃恢复产物未审计**：本判决只对 B1 三腿做了机制级复核；
   其余腿只按聚合口径使用。
5. **`worker_environ_observed` 仅覆盖两个变量**：不排除其它环境变量在两臂间不同（诊断开关
   `observer_check` 全 0）。
6. **D-18 的小错未修**：C 腿 429 的样本号写作「第 34 条」、实测 `sample_index=35`（1-based/0-based
   偏差）；按追加-only 纪律不改原句，已在 D-19 登记。

## 7. 下一步（rev9）

1. **判据包构建**：修 G5.7（改为掩码 `query_duration_ms` 后逐字节比较，或删除并同步
   `checks/README.md`）；保持 `void_conditions[1]` 语义不变，只修复其可达性（`runner.py` 的 batch
   分类顺序）。
2. **独立复验**：判据包 + checker 的独立验证（含篡改注入）。
3. **84 腿 campaign**：B1 补齐 16 腿，其余场景按冻结计划跑满。
4. **独立验证**：campaign 结果的独立复核。
5. **缺陷 B 合入判决**（含崩溃恢复 E2E）。
6. **发布级 A/B**：endpoint A/B（F1/L1/X1/c8/W1/H1）与不变量校验。
7. **bump / push / tag**。
