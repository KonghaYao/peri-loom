# Gate 0 rerun2 — 预注册（在首栈启动之前提交）

- 提交时机：本文件在 `rerun2` 的第一个栈启动之前提交；其 git committer time 必须严格早于
  `gate0/rerun2/raw/g0-1-s1-arm-f.json.started_utc`（至少 2 s 余量）。
- 目的：把 `rerun1` 因**驱动时序缺陷**（D-13）中止的同一套判据**完整重跑一次**（epoch = `rerun2`）。
  **不改变任何数值判决、不新增豁免、不降低断言、不把任何失败改写成通过、不重新冻结。**
- 判据：五个内容文件的 sha256 在 `freeze.txt:37-41` 与 `deviations.md` §0 均为零改动
  （见 §3 末行的逐项列示）。本次执行的是**同一套判据**。

## 1. epoch 关系

| epoch | 状态 | 说明 |
|---|---|---|
| `phaseA` | **superseded（非 operative）** | 阶段 A 的 Gate 0 早于构造探针（D-01）。字节完整保存在 `gate0/superseded-phaseA/` 与 `legs/_gate0-x1-superseded-phaseA-run{1,2}/` |
| `rerun1` | **中止（failed_before_x1）** | 8 项机制门 7 PASS / **G0-7 FAIL**（整秒时间戳子句，D-13），Gate 0-X1 **未开跑**。全部证据保留在 `gate0/rerun1/`、`gate0/raw/` |
| **`rerun2`（本 epoch）** | **operative（进行中）** | 同一套判据的完整重跑：8 项机制门 + Gate 0-X1，全部进**同一个 epoch**，产物在 `gate0/rerun2/` |

`rerun1` 下的任何文件都不被读取后写回、不被覆盖、不被删除；`rerun2` 的 raw 写进
`gate0/rerun2/raw/`（`R84_G0_RAW`），因此 `gate0/raw/`（rerun1）保持原字节。

## 2. 范围与顺序（同一 epoch）

构造探针（已完成，取自 attempt-1，见 `crash-recovery/CONSTRUCTION/ORDER.json`；本轮**不重跑** CP）→
本 epoch 的 9 项：

```
G0-1 → G0-2 → G0-3 → G0-4 → G0-5 → G0-6 → G0-7（含 §4 的时序间隔）→ G0-8 → Gate 0-X1
```

9 项全部进入同一个 epoch `rerun2`，不做子集拼接。`gate0/rerun2/gate0-results.json` 与
`gate0/rerun2/summary.md` 由 `gate0/scripts/build_results.py` 从本 epoch 的 raw 重新生成。

## 3. 输入（只列指针，不复述判据）

| 项 | 值 |
|---|---|
| 平台（base=cand） | `a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560` |
| 候选 worker | `b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61` |
| 对照 worker（G0-5 B0） | `1330e3990042eb5d311fc481e841ba42f78c7777758af76bc8a9883edf467987` |
| launcher | 候选 `dev.py` `10c44c8a047f9c88c543fffd5e6fd5dd45817abe382a89fc3f1b4995b580c793`（**不是** base 版 `9ef52b88…`） |
| `peri` CLI | `22f32d099e0499be177a16ee2ddcc3717039e91862b97339a887a9ea18cd3e26` |
| fixture seed | `092c2ad78024084cc9364de6b7710276e2fd04a03a552cc61dd1699f86626210` |
| 二进制来源 | `/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA`（`MANIFEST.sha256` 校验 7/7 OK） |
| 判据（5 个内容文件） | `criteria.json a31caaac…`、`r84-criteria-delta.md 2f709827…`、`FREEZE.md 8c58a990…`、`thresholds.json 1613697c…`、`checks/second_impl.py 4160cd33…` |

运行注入（仅路径与调度，不改变任何脚本语义）：

```sh
export R84_G0_WORK=/private/tmp/r84-stageA-exec/g0-rerun2
export R84_G0_RUNS=/private/tmp/r84-stageA-exec/runs-rerun2
export R84_G0_RAW="$D/gate0/rerun2/raw"
export R84_G0_BIN=/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA/bin
export R84_G0_DEV_PY=/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA/src/cand/prototypes/v1/platform/dev.py
export R84_G0_X1_PORTS=25099,25084
export R84_G0_RERUN_DIR="$D/gate0/rerun2"
export R84_G0_EVIDENCE_PREFIX=gate0/rerun2/raw
export R84_G0_RESULTS_OUT="$D/gate0/rerun2/gate0-results.json"
export R84_G0_SUMMARY_OUT="$D/gate0/rerun2/summary.md"
```

端口：Gate 0 段 `25084–25099`（与 `protocol.md` 的分配一致）；首栈启动前由运行器的 `preflight`
逐个 `lsof` 确认为空。禁用段 `25000–25083`（84 腿）与 `24600–24671`（R83）。

## 4. 裁定 1：G0-7 的驱动时序修正（**不是判据变更**）

- 失败形态：`build_results.py:339` 的断言用 `post["started_utc"] > g7_started`（整秒字符串比较）
  编码「故障注入后主栈仍可正常建立」。`g07.py:111` 在脚本末尾写 `started_utc`，
  `g0_7_post.py:25` 在脚本开头写 `started_utc`；`rerun1` 里两次事件都落在 `03:47:14Z`，
  于是 `"…14Z" > "…14Z"` 为 `false`，产生**假 FAIL**。冻结文本没有整秒间隔要求。
- 修正方式（**只在运行器层**）：`gate0/scripts/run-rerun2.sh` 在 `g07.py` 之后插入
  `g07_timestamp_gap`——读取 `g07` 记录的时间戳、`sleep 2`、断言 `now − g07.started_utc ≥ 2 s`；
  并在 `g0_7_post.py` 之后用 `g07_post_gap_check` 断言 `post.started_utc > g07.started_utc`。
- **不改** `g07.py`、`g0_7_post.py`、`build_results.py` 的断言表达式；不改 `criteria.json` /
  `gate0.md` 的任何一个字节；不重新冻结。该修正只**增加**约束（一个真实的时间间隔与两条
  额外的运行器断言），**不删除**任何约束。

## 5. 停止规则

- 任一 gate（G0-1…G0-8 或 Gate 0-X1）判 `FAIL` ⇒ 写 `gate0/rerun2/FAILED.md`，
  **不进入 performance 阶段**，不做第 2 次 Gate 0-X1，不裁减测试集。
- `rerun2` 的 9 项必须全部 `PASS` 才允许阶段 B 开跑。
- 5 个内容文件 sha256 若发生变化 ⇒ 立即停止（说明有人动了冻结字节）。

## 6. X1 重跑预算（最严口径）与逐字原文

`criteria.json:2255`（`performance.gate0_x1_instrument.on_failure`）逐字：

```
"on_failure": "记 NP-INSTRUMENT，保留两次运行数据，报告写实测值；不得重跑到通过；重跑上限 2 次",
```

读法与承诺：

- 上限是**重跑 2 次**。`legs/_gate0-x1-attempt2-repeat-fail/` 记 1 次；`rerun1` 记 1 次但**从未开跑**。
  `rerun2` 复用 `rerun1` 占用而未使用的**第 2/2 个槽位**，因此本轮**不是第 3 次**。
- 本 epoch 只允许**一次** `g0_x1.py` 调用（它内部连续跑 `_gate0-x1-run1` 与 `_gate0-x1-run2` 两次形状）。
  失败即 `NP-INSTRUMENT`（`concurrency_x1` 与 `soak` 同时 `NOT_PROVEN`），**不得跑第 2 次、更不得跑第 3 次**。
- `attempt1-404` 因平台未设 `PERI_HRANA_EXPERIMENTAL=1` 全部 404、未构成测量，不计入重跑次数（D-02）。

## 7. 卫生

本文件与 `gate0/rerun2/SUPERSEDES.md` 不重述任何判据阈值、样本量或判定函数；
阈值以 `criteria.json` / `thresholds.json` 为唯一来源。
