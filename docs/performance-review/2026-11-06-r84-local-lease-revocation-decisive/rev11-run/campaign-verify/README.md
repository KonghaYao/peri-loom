# r84 rev11 — campaign 独立复核证据（归档）

- 归档时间（`date -u`）：`2026-11-09T11:15:00Z`
- 归档来源：`/private/tmp/r84-rev11-campaign-verify/`（复核者工作目录，只读引用，**未改动、未删除**）
- 归档位置：`rev11-run/campaign-verify/`（本目录）
- 性质：**campaign 复核证据，不是判决。** 判决与纪元处置见同级
  `../../round-r84-rev11-verdict.md`

## 1. 复核范围与边界

复核者独立于 campaign 执行者，只做**只读**核对：

- 读取 84 腿的 `rev11/legs/**`、`rev11-run/campaign/**`、冻结核查器 `rev11/checks/check.py`、
  判据 `rev11/criteria.json` 与 git 历史；在独立副本/克隆中重跑冻结检查器至**复现崩溃**为止。
- **未启动任何栈或容器**、**未绑定任何端口**、**未产生任何新测量**、**未修改任何证据字节**，
  也未修改 `rev11/` 冻结包的任何一个字节（`rev11/MANIFEST.sha256` 57/57 与
  `selfcheck.py` 12/12 在本归档前后均通过）。
- 本目录只归档复核者的**输出捕获**与**分析脚本**。复核者的独立克隆/副本
  （`wt-clone/`、`rev11-copy/`、`rev11-run-copy/`，可能上 GB）**不归档**；`__pycache__`、
  `.pyc`、`node_modules` 也不归档。归档总量 **42,943 B（< 1 MiB）**。

## 2. 复核者顶层结论（原样采信）

| 结论 | 值 | 含义 |
|---|---|---|
| `CAMPAIGN_EVIDENCE` | **PARTIAL** | 84/84 腿目录与身份完整，但只有 60 腿可作有效测量；8 条 H1 FAIL（无 `raw.jsonl`、0 计时样本）、16 条 B1 VOID（quota）⇒ 24/84 不可用 |
| `VERDICT_OBTAINABLE` | **no** | 冻结 checker 在 `check.py:4616 → :1423` 抛 `ValueError: no timed samples`，exit 1，无 `GATES:` / `VERDICT:` / `JSON` |
| `EPOCH_DECISION` | **terminate-without-verdict** | 纪元终止、无判决；不复用、不就地修包、不补跑、不洗判据 |
| `REV11_IDENTITY_FIX` | **WORKS** | `G6.13` / `G6.16` 在第 1 腿与最终 84 腿上均 PASS；`freeze_tag_object` 为裸 `absent`，不再复现 rev10 的 `absent（rule_3c` 截断缺陷 |

补充事实（独立复核，非执行者自报）：

- 84 腿可求值集合共 **97 行**：`PASS 90 / FAIL 6 / NOT_PROVEN 1`（`full_rows.out`）；
  其中 **7 条非 PASS** 为 `G2.10 / G3.7 / G5.3 / G5.7 / G6.7 / G6.8 / G6.17`。
- `gate_mapping` 第 (1) 步会因 **G5.3 + G5.7** 直接给 **FAIL**；即使只剩 G6.*，
  第 (2) 步也只能给 `NOT_PROVEN(NP-VOID)`。两条路径都 `MERGE_ALLOWED: false`。
- 审计链 84/84 `head==tail`、0 gap、0 previous-mismatch、合计 **270,754** 条；
  0 个 5xx / `outcome_unknown` / 503 / `audit_unavailable`；`warnings/fatal` 0/0；stop clean 84/84。
- 执行者的 9 处自报与实测不符，逐条列在判决文档第 5 节；**以独立复核为准**。

## 3. 证据清单与用途

| 文件 | 字节 | 用途 |
|---|---:|---|
| `orig-check.err` | 1,323 | 在真实证据目录上重跑冻结 checker 的崩溃栈（`ValueError: no timed samples`），证明判决不可得 |
| `check-run1.err` | 1,398 | 在独立克隆上重跑同一 checker 的崩溃栈，排除"证据路径/副本"偶发因素 |
| `diag_gates.out` | 5,828 | 冻结 checker 诊断输出的逐门行：7 条非 PASS、G6 全表、6 门取值、`merge_allowed` |
| `analyze_legs.out` | 11,542 | 84 腿结构核对：目录/plan/端口/LEDGER 一一对应、逐腿 raw 行数与状态、H1 MISSING、131 条 first-parent 提交 |
| `full_rows.out` | 1,037 | 97 行 gate item 的标签统计与 7 条非 PASS 原文；NP-INSTRUMENT 行清单 |
| `count_np.out` | 207 | 全量行中唯一真实 NP-INSTRUMENT 行（`G3.7`）与 H1 计时样本总数 0 |
| `verify_d1.out` | 48 | D-1 的 13 个 rev9 run 目录字节保全复核：64,507 文件 / 1,515,111,874 B，0 差异 |
| `g6_17.out` | 354 | G6.17 机制复现：仓库根 `legs/LEDGER.jsonl` 不存在、真实路径 84 行、仓库根路径 0 个提交、first-parent 按纪元 35/12/84 |
| `identity.out` | 83 | 身份修复保留成果：1 腿与 84 腿的 `G6.13/G6.16` 均 PASS |
| `d2.out` | 87 | D-2 的一致性：冻结生产者 `evidence_paths()` 561 与提交内 561 文件相等、RULE8 消息匹配 |
| `b1_stats.out` | 223 | B1 pacing 缺陷实测：`timed_seconds` 1.42/1.54/1.51 s、`quota_exceeded` 308、`masked_bytes_mismatch` 254、`PACING` 元组键 vs 字符串查询 |
| `compliance.out` | 1,043 | 执行者合规核对：48 项未跟踪基线、HEAD/main/tags、7 条受保护路径 `wt=0 / pre..HEAD=0`、reflog 无异常、无远端分支、pycache 计数 |
| `analyze_legs.py` | 7,126 | 复核者脚本：84 腿结构、raw 行数、状态、提交索引分析 |
| `count_np.py` | 1,146 | 复核者脚本：统计 NP-INSTRUMENT 行与 H1 timed 样本 |
| `diag_gates.py` | 2,267 | 复核者脚本：调用冻结 checker 的求值路径并输出逐门诊断（不手写判决） |
| `full_rows.py` | 1,226 | 复核者脚本：97 行 gate item 的标签统计与非 PASS 行提取 |
| `verify_d1.py` | 1,335 | 复核者脚本：D-1 目录 rename 的逐文件 sha256 保全复核 |
| `verify_manifest.py` | 849 | 复核者脚本：`rev11/MANIFEST.sha256` 的逐行重算与 selfcheck 调用 |

## 4. MANIFEST 与自检

`MANIFEST.sha256` 共 **19 行**（不含自身），列序与 `rev11-run/verify/MANIFEST.sha256`
一致：`sha256  bytes  path`。自检重算 19/19 全部 ok；归档总字节 **42,943 B**。

## 5. 边界声明

- 本目录**只证明复核者观察到了什么**，不构成判决，也不替代协调者裁决。
- 复核证据不修改执行者记录；执行者的 `rev11-run/campaign/**` 与 `rev11/**` 原字节保留。
- 任何引用本目录的结论，必须同时引用 `round-r84-rev11-verdict.md` 的十节裁定与
  `rev11-run/campaign/` 的原始证据。
