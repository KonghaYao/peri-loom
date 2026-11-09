# r84 revision 9 — 判据冻结包（README）

- revision **9**；epoch **r84-rev9**；上一版 revision 8（`../freeze.txt`，sha256 `a6b30dbb…`）
- 基线 `main@ea63e9f6`；候选 `e5607b14`（`fix/r82-local-lease-revocation`，merge-base `5f811433`，
  12 文件 / +1511 −12）。**候选代码在 rev9 中未改动一个字节。**
- 用户授权原文：`/perf-iteration 不用问我，你能自动执行，就自动执行，所有的能力都授权你执行`
- 本目录自包含：判据、阈值、checker、驱动、harness 副本、Gate 0-ENTRY/BYTE 证据、冻结记录。
  revision 8 的冻结件与 35 条腿**逐字节不变**，不参与本 epoch。

## 1. 目录

```
rev9/
  README.md                 本文件
  H-decisions.md            H-1…H-15 裁决表（9 个冻结前阻断项的闭合证据）
  protocol.md               测量协议（含 B1 pacing 与 rerun 布局）
  gate0.md                  Gate 0 / Gate 0-X1（继承）+ Gate 0-ENTRY / Gate 0-BYTE（新增）
  adversarial.md            对抗与篡改用例清单
  criteria.json             rev9 判据（7264 行 / 424457 B，sha256 b0ba4820…）
  thresholds.json           40 个阈值（逐值不变）+ 新增键
  r84-criteria-rev9.md      rev9 delta：appendix C（41 ops / 28 断言）+ 字面量阈值块
  design/r84-rev9-criteria-design.md   设计正文逐字节归档
  checks/                   checker / second_impl / pins / thresholds 副本 / fixtures
  legs/                     plan.txt / LEDGER.jsonl（冻结时 0 行）/ 驱动 / harness 副本 / drivers.sha256
  legs/_prior-epoch-r84-rev8/MANIFEST.sha256   35 条 rev8 腿的只读 sha 清单（不移动目录）
  gate0/entry-parity/       Gate 0-ENTRY 证据
  gate0/byte-spans/         Gate 0-BYTE 证据
  scripts/                  生成器与一次性构建脚本（全部登记）
  freeze.json  freeze.txt  MANIFEST.sha256
```

## 2. 与 revision 8 的差异（只有这六项）

| # | 项 | 方向 |
|---|---|---|
| 1 | **G5.7 按判据原文重写**：闭集掩码（`query_duration_ms` / `last_insert_rowid` / `baton`）+ span 与独立结构扫描相等 + payload probe 三态；`response_bytes` 转报告项 | 修 checker 自增约束（rev8 的 G5.7 与 `criteria.json` 原文冲突，真实 F1/L1 必 FAIL） |
| 2 | **`runner.py` 的 batch 分类顺序**：step 级 `error_code` 不再被 `row_count_mismatch` 覆盖 | 恢复 `void_conditions[1]` 原文的可达性（判据文本一字未改） |
| 3 | **G5.8 新增**：pipeline entry 记账（`execute == request_entries − close`、`close == 1`、`error == 0`） | 新增（收紧） |
| 4 | **合规重跑布局**：`performance.rerun_layout` + G6.14/G6.15 + G2.13（禁止顶层 `-rerunN`） | 新增（rev8 无合规重跑路径） |
| 5 | **`void_conditions[3]` 收窄**：「fixture 不完整」；完整 fixture 下的结构不符走 FAIL | 收紧（让文本与 checker 实现一致） |
| 6 | **B1 到达节奏**：3 块 × 20 + 块间 2.0 s | 测量条件变更（pre-freeze），**不是**阈值/样本量/统计口径减小 |

阈值、样本量、统计口径、配额、腿数与 `legs_order` **全部不变**（逐值举证见 §4）。

## 3. 冻结产物身份

以 `freeze.txt` 与 `MANIFEST.sha256` 为准（`shasum -a 256 -c MANIFEST.sha256` 在本目录内全 OK）。
`freeze.json` 记录：`epoch=r84-rev9`、`frozen_before_any_leg_of_epoch=true`、
`frozen_before_any_r84_leg=false`（35 条 rev8 腿存在）、`measurement_legs_at_freeze=0`、
`prior_epoch_archive`、`merged_criteria`、`ops`、叶子 diff、`checker`、`gate0_entry_byte`。

## 4. 未放宽的举证（冻结前实测，命令与输出见 `verify/`）

1. **40 个阈值逐值 diff 为空**：`thresholds.entries[*].(name,value)` 与 revision 8 完全相同；
   只有 `criteria_line` 因插入而漂移，`criteria_line_text` 逐字不变。
2. **样本量逐字段不变**：F1/L1 125、B1 60、H1 20、W1 20、X1L 4×50、X1S 8×500 / 3200 timed /
   4000 raw / 16 块 / 8 客户端。
3. **统计口径逐字段不变**：tm10、线性插值分位、bootstrap 2000/seed 20261108、Fisher 单侧、
   tail 4.0 ms、slow 带、`np_tail_band`。
4. **`plan.txt` 逐字节相同**：`d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1`
   （86 行 / 3663 B），与 revision 8 相同 ⇒ 84 腿、端口 25000–25083、腿序全部不变。
5. **PASS 集合包含关系**：rev9 只新增约束（entry、掩码 span、rerun 账本）或把 void 收紧为 FAIL，
   未删除或放宽任何既有约束。唯一非判据变化是 B1 pacing，已在 `revision_9.relaxations` 单独披露。
6. **新变异矩阵**：`checks/check.py --mutation-matrix-v9` 13 条全 PASS（逐条见 `verify/mutation.txt`）。
7. **独立对拍**：`--crosscheck` 的 X1–X7 全 PASS（含掩码、span、entry 计数、protobuf wire）。
8. **既有回归**：`--self-test` 全 PASS；`--legacy-r83` 重放 R83 的 8 个钉住数字，0 DRIFT。
9. **check-pins**：`checks/check-pins.json` 覆盖 criteria / thresholds / second_impl / freeze.json /
   appendix C / 全部 frozen_files，G1.1–G1.11 全 PASS（在空 legs 目录上运行，见 §5）。

## 5. 冻结时的空证据状态

`legs/LEDGER.jsonl` 为 0 字节、`legs/` 下无任何腿目录 ⇒ `checks/check.py --legs rev9/legs`
必须输出 `STATUS: NO_LEGS` 并返回 exit 3（这是「冻结早于任何 rev9 腿」的可执行证明）。
G1–G3 的静态部分仍会求值；G2.8–G2.13、G3 的数据部分、G5、G6 的数据部分按各自规则给出
`NOT_PROVEN(NP-NOT-RUN)` / 计数为 0 的说明——**这不影响冻结**，冻结看的是判据身份与静态门。

## 6. Gate 0-ENTRY / Gate 0-BYTE

| 门 | 结论 | 证据 |
|---|---|---|
| Gate 0-ENTRY | **PASS**（14 cases / 0 mismatch） | `gate0/entry-parity/manifest.json` + `records/` |
| Gate 0-BYTE | **PASS**（8 cases / 0 mismatch） | `gate0/byte-spans/manifest.json` + `records/` |

两者都是仪器门、不是测量腿，不写 `legs/`、不写 `LEDGER.jsonl`、不消耗重跑预算。
它们**不**重新测量平台：Branch 归因引用 `../stageB-fail-analysis/` 的归档报告（NEW-3 已说明
rev8 未保存响应体，故用记录形状 + wire 语法做发现式检查）。

## 7. 非回溯

revision 8 的 35 条腿保留 rev8 判决，不因 rev9 的 checker / 字节 / entry 规则重新评分；
rev9 不把 `NOT_PROVEN` 当作可合入状态，也不把 rev8 的任何结果并入 rev9 的判决集合。

## 8. 下一步（不在本任务范围）

跑 rev9 自己的 84 腿 → 独立验证 → 缺陷 B 的合入判决（含崩溃恢复 E2E）→ 发布级 A/B →
bump / push / tag。**本冻结包不包含任何测量腿。**
