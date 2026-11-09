# Gate 0 rerun1 — 预注册（在首栈启动之前提交）

- 提交时机：本文件在 `rerun1` 的第一个栈启动之前提交；其 git committer time 必须严格早于
  `gate0/raw/g0-1-s1-arm-f.json.started_utc`。
- 目的：**只修复 D-01 的顺序偏离**（阶段 A 的 Gate 0 早于构造探针）。不改变任何数值判决、
  不新增豁免、不降低断言、不把任何失败改写成通过。
- 判据：五个内容文件的 sha256 在 `freeze.txt:37-41` 与 `deviations.md` §0 均为零改动
  （`a31caaac / 1613697c / 0ab3341f / c7f15b71 / 129d1e17`）。本次重跑执行的是**同一套判据**。

## 1. 范围与顺序（同一 epoch）

构造探针（已完成，见 `crash-recovery/CONSTRUCTION/ORDER.json`）→ 本 rerun1 的 9 项：

```
G0-1 → G0-2 → G0-3 → G0-4 → G0-5 → G0-6 → G0-7 → G0-8 → Gate 0-X1
```

9 项全部进入**同一个 epoch `rerun1`**，不做子集拼接；`gate0/gate0-results.json` 与
`gate0/summary.md` 由 `gate0/scripts/build_results.py` 从本轮 raw 重新生成，`gate0/raw/` 从空目录开始。
phase A 的字节完整保存在 `gate0/superseded-phaseA/` 与 `legs/_gate0-x1-superseded-phaseA-run{1,2}/`，
不删除、不改写。

## 2. 输入（只列指针，不复述判据）

| 项 | 值 |
|---|---|
| 平台（base=cand） | `a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560` |
| 候选 worker | `b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61` |
| 对照 worker（G0-5 B0） | `1330e3990042eb5d311fc481e841ba42f78c7777758af76bc8a9883edf467987` |
| launcher | 候选 `dev.py` `10c44c8a047f9c88c543fffd5e6fd5dd45817abe382a89fc3f1b4995b580c793` |
| `peri` CLI | `22f32d099e0499be177a16ee2ddcc3717039e91862b97339a887a9ea18cd3e26` |
| fixture seed | `092c2ad78024084cc9364de6b7710276e2fd04a03a552cc61dd1699f86626210` |
| 二进制来源 | `/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA`（`MANIFEST.sha256` 校验 7/7 OK；见 `crash-recovery/CONSTRUCTION/binaries.verify.txt`） |

运行注入（仅路径，不改变任何脚本语义）：

```sh
export R84_G0_WORK=/private/tmp/r84-stageA-exec/g0-rerun1
export R84_G0_RUNS=/private/tmp/r84-stageA-exec/runs-rerun1
export R84_G0_RAW="$D/gate0/raw"
export R84_G0_BIN=/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA/bin
export R84_G0_DEV_PY=/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA/src/cand/prototypes/v1/platform/dev.py
export R84_G0_X1_PORTS=25099,25084
```

端口：Gate 0 段 `25084–25099`（与 `protocol.md` 的分配一致），首栈启动前逐个 `lsof` 确认为空。

## 3. X1 重跑预算（最严口径）

- 本轮的 Gate 0-X1 计入**第 2/2 次**：attempt2-repeat-fail 记 1 次、`rerun1` 记 1 次。
- **不再有第 3 次**。`rerun1` 的 X1 若不为 `PASS`，即写 `gate0/rerun1/FAILED.md` 并按
  `gate0_x1_instrument.on_failure` 记 `NP-INSTRUMENT`：`concurrency_x1` 与 `soak` 同时 `NOT_PROVEN`，
  round 不得 PASS。**不得**用第三次运行去「救」。

## 4. 停止规则

- 任一 gate（G0-1…G0-8 或 Gate 0-X1）判 `FAIL` ⇒ 写 `gate0/rerun1/FAILED.md`，
  **不进入 performance 阶段**，不做第 3 次 Gate 0，不裁减测试集。
- `rerun1` 的 9 项必须全部 `PASS` 才允许阶段 B 开跑。

## 5. 卫生

本文件与 `gate0/rerun1/manifest.json` 不重述任何判据阈值、样本量或判定函数；
阈值以 `criteria.json` / `thresholds.json` 为唯一来源。
