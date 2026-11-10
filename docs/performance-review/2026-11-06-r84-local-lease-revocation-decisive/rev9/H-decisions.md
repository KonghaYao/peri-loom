# r84 revision 9 — H-1…H-15 裁决表（冻结件）

设计正文：`design/r84-rev9-criteria-design.md`（逐字节归档，sha256
`fa4a24d119f9c25b980340244beeec04276396d6a897f2f0e65059241e1add63`）。
下表逐项回答设计 §H 的 15 个开放问题。**H-1、H-2、H-3、H-4、H-7、H-8、H-10、H-12、H-13
是冻结前阻断项**，未闭合不得冻结。

| # | 问题 | 裁决 | 依据（文件:行号） | 落盘位置 | 冻结前阻断 |
|---|---|---|---|---|---|
| H-1 | B1 pacing 是否批准 | **批准 A1**：3 块 × 20 样本、块间 2.0 s，warmup 1，probe 置于最后一块之后并间隔 2.0 s。定性为**测量条件变更（pre-freeze）**，不是放宽 | `criteria.json:1223`（样本量只允许上调）、`:687`（配额不放宽）、`:1927`（X1S pacing 不得为规避 429 调整——rev9 以「pre-freeze 修正 + 准入账算」区分）、`:1695`（scenario_sample_size_note 的 R62 先例）；`admission.go:154/215-237/234-236` | `criteria.json performance.b1_pacing`；`protocol.md` §5；`legs/scripts/legrun.py` 的 `B1_PACING_*`；`thresholds.json derived_limits.b1_pacing` | **是（已闭合）** |
| H-2 | B1 n=60 是否保持不变 | **保持不变**。拒绝 A3（恢复 n=20）：那会违反「只允许上调」，MDE 退化到 19.4%–33.7% | `criteria.json:1213`、`:1223`、`:1766`（240→192 修剪规则） | `performance.sample_size_invariance_rev9`；`thresholds.json` 的 `b1_samples_per_leg=60` 未变 | **是（已闭合）** |
| H-3 | entry-loss 分支 | **Branch B，但按「error-entry 签名」限定**：只有当违规样本 `response_error_entries > 0` 时才映射 `NOT_PROVEN(NP-PLATFORM)`；`response_error_entries == 0` 的记账不符一律 **FAIL**（比设计的 Branch B 处置更严）。Branch A（候选专属）仍由 `fail_conditions[2]` 直接判 FAIL | `stageB-fail-analysis/corrigendum-1.md` COR-1/COR-2/NEW-2；`drop-entry-verification.md` P1–P8；`deviations.md` D-19；`criteria.json:1972`（void_conditions[1] 原文未改） | `criteria.json performance.response_entry_invariant`（`mode` / `mode_rule` / `mode_b_scenarios`）+ `known_gaps[17]`（KG-17）；`checks/check.py` 的 `entry_accounting_verdict` | **是（已闭合）** |
| H-4 | 是否全量重跑 84 腿 | **是**。rev9 不继承 rev8 任何腿数据（驱动新增掩码/entry 字段，rev8 的 raw 无法在 rev9 checker 下举证） | `criteria.json revision_9.revision_8_is_unchanged`；`round-r84-verdict.md:113-124` | `revision_9`；`protocol.md` §1；`freeze.json.prior_epoch_archive`（35 条只读清单，**不移动**目录） | **是（已闭合）** |
| H-5 | rerun 调度 | **立即同槽位重跑**（VOID 后停在该槽位、不前进），保 G6.9 单调 | 设计 §D:116；`criteria.json:1986`（void_procedure） | `performance.rerun_layout.immediate_rerun`；`protocol.md` §8 | 否 |
| H-6 | rerun 端口 | **复用槽位端口**（`plan.txt` 分配），preflight 必须 `port_listening_before=false` | `legs/plan.txt`；`legrun.py` preflight | `performance.rerun_layout.port` | 否 |
| H-7 | 结构 mismatch 由 void 收紧为 FAIL | **收紧**：`void_conditions[3]` 改为「fixture 不完整」；完整 fixture 下的行数/entry 不符走 `fail_conditions[2]` 或行数不变量 FAIL | `criteria.json:1974`（原 [3] 文本）、`:1972`；`checks/check.py` 的 `classify_record`（原判 fail，与文本不一致） | `criteria.json performance.void_conditions[3]`、`fail_conditions[2]`；`adversarial.md` E 段 | **是（已闭合）** |
| H-8 | 新 NP 词汇 | **新增 `NP-PLATFORM` 与 `NP-BYTE`**（8 个标签）。插入位置保持既有 6 个标签的相对次序 ⇒ 任何不含新标签的原因集合仍归约到与 rev8 相同的标签 | `criteria.json:2273-2289`（not_proven_reasons / reason_priority）、`:1751-1757`（rule_b1.NOT_PROVEN） | `performance.statistics_v84.*`、`gates.non_inferiority_latency.not_proven_reasons`、`checks/check.py` 的 `NP_IDS` | **是（已闭合）** |
| H-9 | harness 改动面 | **允许**：`sample_pause_every` / `sample_pause_seconds` 默认 0（向后兼容），只在 B1 传 20 / 2.0；harness 作为 rev9 自有副本落在 `legs/scripts/harness/issue28/` 并逐文件进 `legs/drivers.sha256` | 设计 §A:37；`legs/drivers.sha256` | `legs/scripts/harness/issue28/runner.py`；`drivers.sha256` | 否 |
| H-10 | `frozen_before_any_r84_leg` 语义 | **改为纪元作用域**：`frozen_before_any_leg_of_epoch=true`、`epoch=r84-rev9`、`frozen_before_any_r84_leg=false`，并要求 `prior_epoch_archive` 清单与 `prior_epoch_legs` 正数；G1.5/G1.11 同步 | `freeze.json` / `criteria.json:freeze`；`checks/check.py` G1.5（原硬编码 true）、G1.11 | `freeze.json`、`checks/check.py`、`criteria.json:freeze` | **是（已闭合）** |
| H-11 | G5.7 处置 | **按判据原文重写**（不是删除门槛）：闭集掩码 + span 独立扫描 + payload probe 三态；`response_bytes` 转报告项 | `criteria.json:1975`（原文）、`checks/check.py:1939-1956`（rev8 缺陷） | `checks/check.py` G5.7；`criteria.json performance.byte_invariant`；`adversarial.md` B 段 | 否（随 G5.7 一起冻结） |
| H-12 | Branch A 的候选修复时间窗 | **不需要**：归因为 Branch B（无候选专属缺陷），候选 `e5607b14` 不变、不改一个字节 | `corrigendum-1.md` NEW-2（三臂同二进制 + 候选 diff 不含 Hrana 组装/准入） | `revision_9`；`freeze.txt candidate_commit=` | **是（已闭合）** |
| H-13 | v8 的 35 条未跟踪腿目录如何归档 | **不移动、不提交、不改字节**：只在 `legs/_prior-epoch-r84-rev8/MANIFEST.sha256` 记录其 sha 清单，供 G1.5 与人工复核 | 任务书 §3「35 条未跟踪项必须保持未跟踪、内容不变」；与设计 §F 步骤 6 的 `git mv` 冲突时**以任务书为准**（已显式记录） | `legs/_prior-epoch-r84-rev8/MANIFEST.sha256`；`freeze.json.prior_epoch_archive` | **是（已闭合）** |
| H-14 | B1 块大小 20 vs 22 | **20**（441 次准入 < 500），块间 2.0 s。冻结前定死；运行中不得调整 | 设计 §H:221；`admission.go:154/215-237` | `performance.b1_pacing.schedule`（冻结值） | 否 |
| H-15 | 掩码是否覆盖所有场景 | **所有带字节不变量的场景都记录** `response_masked_sha256`（F1 json/pb、L1、B1、W1、H1）；门禁按 `byte_invariant.json/protobuf.scope` 强制同值 | 设计 §C/§H:222 | `performance.byte_invariant.*.scope`；`checks/check.py` G5.7 | 否 |

## 与设计正文的偏差（必须显式记录）

1. **H-3 更严**：设计 §E 的 Branch B 处置对「记账不符」整体映射 `NP-PLATFORM`；rev9 只在样本带
   error-entry 签名时才这样做，否则判 FAIL。理由：COR-1 已证明没有条目被删除，只有被替换；把
   无签名的记账不符也免责会掩盖一个真正未知的缺陷，属放宽。
2. **H-13 与设计 §F 步骤 6 冲突**：设计要求 `git mv` 成 `_superseded-v8/`；任务书要求 35 条未跟踪
   项保持未跟踪、内容不变。按任务书执行，改用只读清单归档。差异已在此记录，且不改变任何门的
   强度（G1.5 仍要求清单与计数一致）。
3. **B1 legs_order 表达**：设计 §B 要求改成 8 元素并以 `plan.py` 重新生成 `plan.txt` 验证逐字节不变。
   已执行，`plan.txt` 仍为 `d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1`。
4. **freeze 提交形态**：设计 §F 步骤 7 要求「冻结提交 A → 身份提交 B → 元数据提交 C」。为满足
   任务书「冻结提交必须是最后一个提交且包含全部已冻结件」，rev9 用**单个**冻结提交承载全部
   判据件，`freeze.txt` 只记录内容文件身份，不记录自身与所在提交的哈希；提交哈希由回传报告给出。
   `manifests` 段（`MANIFEST.sha256`）保证整包可校验。
