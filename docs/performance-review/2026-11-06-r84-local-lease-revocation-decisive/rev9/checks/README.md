# `rev9/checks/` — checker, second implementation, pins, fixtures

本目录是 revision 9 的**判决实现**。它只*读*冻结件，从不写回；唯一的写路径是
`--json-out`（只允许落在 `/private/tmp` 内）与 `--mutation-matrix-v9` 的临时目录。

## 文件

| 文件 | 作用 |
|---|---|
| `check.py` | 主 checker。`--legs DIR` 判判决；`--self-test` / `--crosscheck` / `--self-check-mutation` / `--threshold-liveness` / `--legacy-r83` / `--mutation-matrix-v9` 是自检模式 |
| `second_impl.py` | 独立第二实现：分位/tm10/bootstrap/Fisher（**逐字沿用 revision 8**）+ rev9 新增的 JSON/protobuf 掩码、span 扫描、entry 计数 |
| `check-pins.json` | 所有冻结件的 sha256/行数/字节数 + appendix C 的块哈希 + `freeze.json` 的身份 |
| `thresholds.json` | `../thresholds.json` 的逐字节副本（G1.2 用同一份文件做静态 pin） |
| `fixtures/` | 夹具生成器（`make_campaign.py`、`make_campaign_git.py`、`inject_arm_swap.py`），供 G2/G6 的自测构造 84 腿仓库 |

`checks.sh`（revision 8 的 R83 CLI 包装，已用错协议）**未随 revision 9 发行**：本 epoch 只用
`check.py`。用 R83 的 CLI 驱动 r84 判据会得到 `unrecognized arguments`。

## 与 revision 8 的差异（只有这几处，全部为新增或收紧）

| 门 | revision 8 | revision 9 |
|---|---|---|
| G5.7 | 比较**未掩码** `response_bytes`，要求每场景恒定（checker 自增约束） | 闭集掩码后的 sha256 每 (scenario, protocol) 唯一；span 与独立结构扫描一致；`payload_probe.byte_identity` 三态（`false` ⇒ FAIL，`null`/`<2` ⇒ `NP-BYTE`）；`response_bytes` 只报告 |
| G5.8 | — | 新增：`response_execute_entries == request_entries − close`、`close == 1`、`error == 0`；未解释的记账不符 ⇒ FAIL，error-entry 签名 ⇒ `NP-PLATFORM`（B1 槽位） |
| G6.14 | — | 新增：`void_attempts[*].raw_sha256` == `void/attempt-k/raw.jsonl` 实测 sha；`void/` 下不得有未声明的 attempt |
| G6.15 | — | 新增：LEDGER `rerun_index` == `meta.json.rerun_index`，且 `len(void_attempts) == rerun_index` |
| G2.13 | — | 新增：禁止顶层 `<leg_id>-rerunN` 目录 |
| G2.3 / G2.4 | 4 元素「臂交错模式」+ 周期展开 | B1 的 `legs_order_round*` 就是 8 元素腿序本身，必须逐项等于 X1S 序 |
| G1.5 / G1.11 | `frozen_before_any_r84_leg` 硬编码 `true` | 纪元作用域：`frozen_before_any_leg_of_epoch` + `epoch` + `prior_epoch_archive`（清单与计数必须一致） |
| G3.5 / G6.2 | 硬编码 criteria 行号 1766 / 745 | 按语义名查锚点（`criteria_anchor_names`），回退到旧行号 |
| G4.2 | 8 条 NOT_PROVEN 触发 | 10 条（新增 platform / byte 两条） |
| NP 词汇 | 6 个 | 8 个（`NP-PLATFORM`、`NP-BYTE`），既有 6 个的相对次序不变 |

以上没有删除任何一条既有门；`--self-test` 的 T1–T29 与 revision 8 的语义一一对应，
`--legacy-r83` 仍重放 R83 的 8 个钉住数字。

## 判决顺序（phase A→D，未改）

1. **A**：Gate 0 / construction / not_run 的静态前提；
2. **B**：8 步 + B4b（rev9）——`fail_records` → `slot_exhausted` → `rerun_pending` →
   **B4 性能 FAIL** → **B4b `NP-PLATFORM`** → `instrument_limited` / 缺字段 → 未达 PASS 条件 →
   PASS。B4 在 B4b 之前是刻意的：平台签名不得掩盖一个真实的候选回归；
3. **C**：两轮合并一致性；
4. **D**：`FAIL > PENDING_RERUN > NOT_PROVEN > PASS`；`NOT_PROVEN` 一律不可合入。

## 运行

```bash
python3 -B checks/check.py --legs legs --r83-root <worktree-with-R83-evidence>
python3 -B checks/check.py --self-test --quiet
python3 -B checks/check.py --crosscheck --r83-root <...> --quiet
python3 -B checks/check.py --legacy-r83 --r83-root <...> --quiet
python3 -B checks/check.py --mutation-matrix-v9 --quiet
```

空 `legs/` 目录必须得到 `STATUS: NO_LEGS`、`VERDICT: NOT_PROVEN(NP-NOT-RUN)`、退出码 3。
