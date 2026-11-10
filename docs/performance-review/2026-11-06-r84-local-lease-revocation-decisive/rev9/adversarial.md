# r84 revision 9 — 对抗与篡改用例（冻结件）

本文件列出 checker 必须能抓到的篡改形态。每条都在 `checks/check.py --mutation-matrix-v9`
（12 条 + 1 条折叠用例）或 `--self-test` / `--legacy-r83` 里有对应实现，冻结前逐条实测。

## A. 判据与身份类

| ID | 篡改 | 期望 | 由谁抓 |
|---|---|---|---|
| AD-01 | 改 `criteria.json` 任一个字节 | G1.1 FAIL | `criteria.json` sha pin |
| AD-02 | 改 `thresholds.json` 任一个阈值 | G1.2 / G1.7 / G1.8 FAIL | 文件 sha + 行字面量 + 值 + appendix 字面量 |
| AD-03 | 改 criteria 的阈值但保持行号、并同步改 thresholds（自证） | G1.8 FAIL（appendix 字面量是唯一来源） | 三方 pin |
| AD-04 | 改 `r84-criteria-rev9.md`（delta） | G1.10 FAIL | delta sha + block sha |
| AD-05 | 改 `freeze.json` 的 `frozen_at_utc` / `merged_criteria` | G1.11 FAIL | freeze pin |
| AD-06 | 改 `checks/check.py` | G1.9 FAIL | `frozen_files` pin |
| AD-07 | 把 `frozen_before_any_r84_leg` 改回 `true` 来假装从未跑过 | G1.5 FAIL（与其 `prior_epoch_legs` 矛盾） | 纪元断言 |

## B. 掩码与字节不变量（rev9 新增）

| ID | 篡改 | 期望 |
|---|---|---|
| M01 | 改一个**未被掩码**的字节（行值 1→2） | 掩码后 SHA 变化 ⇒ G5.7 FAIL |
| M02 | 只改 `query_duration_ms` | 掩码后 SHA 不变 ⇒ G5.7 仍 PASS |
| M03 | 响应体里把 `query_duration_ms` 放进字符串值（`"note":"query_duration_ms"`） | 不得被掩码（字符串感知） |
| M04 | 把 `baton` 塞进嵌套对象 | 必须被掩码且计入 span |
| M05 | `span_count` 与 `span_keys` 长度不符 | G5.7 FAIL |
| M06 | span 键落在闭集之外（多掩一个键） | G5.7 FAIL |
| M07 | `mask_spec_id` 与冻结值不同 | G5.7 FAIL |
| M08 | `payload_probe.byte_identity` = `false` | G5.7 FAIL |
| M09 | `payload_probe.byte_identity` = `null` 或 `comparisons < 2` | G5.7 `NOT_PROVEN(NP-BYTE)`（不是 PASS） |
| M10 | 同一 scenario 的两个样本掩码后 SHA 不同 | G5.7 FAIL（不是 void） |
| M11 | protobuf：重写 field 8 之外的固定宽度字段 | 掩码后 SHA 变化 ⇒ FAIL |
| M12 | protobuf：把 field 4 的 varint 改成长度不同的编码 | 掩码后 SHA 变化 ⇒ FAIL |

## C. entry 记账（rev9 新增）

| ID | 篡改 | 期望 |
|---|---|---|
| E01 | 删掉一条 execute entry（`total` 变少、`error=0`） | G5.8 FAIL（`fail_conditions[2]`） |
| E02 | 多加一条 execute entry | G5.8 FAIL |
| E03 | 一条 ok execute 被替换成 `type:"error"`、`code=quota_exceeded` | 该样本 `error=1` ⇒ B1 槽位 `NP-PLATFORM`；同时该腿命中 `void_conditions[1]` ⇒ VOID |
| E04 | 同上但 `raw.jsonl` 把 `response_error_entries` 写成 0 | G5.8 FAIL（未解释的记账不符） |
| E05 | `response_close_entries` = 0 | G5.8 FAIL |
| E06 | B1 样本只记 19 行 | G5.8 FAIL + 行数不符 |
| E07 | H1 的 `response_rows` = 8624 | H1 行数不变量 FAIL |

## D. 腿册与重跑账本（rev9 新增）

| ID | 篡改 | 期望 |
|---|---|---|
| G01 | 顶层出现 `<leg_id>-rerun1` 目录 | G2.13 FAIL |
| G02 | 腿目录数 ≠ 84 | G2.9 FAIL |
| G03 | 某 `(scenario, round, arm)` 单元腿数不符 | G2.12 FAIL |
| G04 | 把 B1 的 `legs_order` 改回 4 元素 | G2.3 / G2.4 FAIL |
| G05 | `void/attempt-0` + 接受根（合法布局） | G6.14 PASS（正向对照） |
| G06 | `void_attempts[0].raw_sha256` 与实测不符 | G6.14 FAIL |
| G07 | `void/` 下有未声明的 attempt 目录 | G6.14 FAIL |
| G08 | LEDGER 同一 `leg_id` 两行 | G6.8 FAIL |
| G09 | LEDGER `rerun_index` ≠ `meta.rerun_index` | G6.15 FAIL |
| G10 | 接受尝试的 `start_utc` 晚于下一槽位 | G6.9 FAIL |
| G11 | `r84-void:` 提交被算进 per-leg 窗口 | 不得发生（`r84-void:` 不匹配 `rule_8`） |

## E. 判决类

| ID | 篡改 | 期望 |
|---|---|---|
| V01 | 把某硬门从 `gates` 里删掉，或把状态改成 `REPORT_*` | G6.7 FAIL（事后降级） |
| V02 | 把 NOT_PROVEN 写成 PASS | G4 phase D 拒绝；`merge_allowed=false` |
| V03 | 用补跑重判一个性能未达阈值的腿 | 无路径：只有 `void_conditions` 可重跑 |
| V04 | `NP-PLATFORM` 折叠 | `NOT_PROVEN` 且 `MERGE_ALLOWED:false` |

## F. 冻结前实测

`--mutation-matrix-v9` 的 13 条（M01、M02、E01、E02、E03、E04、G04、G01、G05、G06、G08、
`r84-void:` 语法、V04）逐条实测结果记录在 `README.md` §5 与 `verify/` 下。
