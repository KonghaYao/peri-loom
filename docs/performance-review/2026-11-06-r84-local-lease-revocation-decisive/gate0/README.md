# r84 Gate 0 — 三代 epoch 导航

本目录含**三代** Gate 0 证据。**先读这一页，再读任何数字。**

| epoch | 位置 | 状态 | 说明 |
|---|---|---|---|
| **phaseA** | `superseded-phaseA/`（`gate0-results.json`、`summary.md`、`raw/`、`scripts/`）与 `../legs/_gate0-x1-superseded-phaseA-run{1,2}/` | **superseded，非 operative** | 阶段 A 先跑 Gate 0、后补构造探针，违反 `criteria.json:53/62/215`、`protocol.md:18/341`、`adversarial.md:5/398` 的固定顺序。字节完整保留、未改一个字节 |
| **rerun1** | `rerun1/` 与 `raw/`（24 个文件，**未被覆盖**） | **中止（failed_before_x1）** | 在构造探针 `CONSTRUCTED` 之后重跑同一套判据。8 项机制门 7 PASS / **G0-7 FAIL**（整秒时间戳子句，D-13），Gate 0-X1 未开跑。见 `rerun1/FAILED.md`、`rerun1/DIAGNOSIS.md` |
| **rerun2（operative）** | `rerun2/`（`gate0-results.json`、`summary.md`、`raw/`、`run.log`、`PRECOMMIT.md`、`SUPERSEDES.md`、`manifest.json`、`x1_history.json`）与 `../legs/_gate0-x1-run{1,2}/` | **operative，9/9 PASS** | 同一套判据的完整重跑。**判据零改动**；唯一差异是运行器在 `g07.py` 与注入后主栈之间插入 >= 2 s 的真实间隔（`rerun2/SUPERSEDES.md` 裁定 1）。`generated_utc = 2026-11-09T04:09:51Z` |

## 当前 operative 状态

**operative 的 Gate 0 artifact 是 `rerun2/`：**

- `gate0/rerun2/gate0-results.json` —— `status = PASS`，9 项（G0-1…G0-8 + Gate 0-X1）全部 `PASS`；
- `gate0/rerun2/summary.md` —— 同一次生成的人读摘要；
- `gate0/rerun2/raw/` —— 本 epoch 的逐门原始记录（`R84_G0_RAW` 指向这里）；
- `legs/_gate0-x1-run1` 与 `legs/_gate0-x1-run2` —— `rerun2` 的 X1 采纳对（canonical 名，`check.py:3069` 依赖）。

读旧代时的红线：

- **不得**把 `superseded-phaseA/gate0-results.json` 的 `9/9 PASS` 当作本轮的 Gate 0 结论；
- **不得**把 `rerun1` 的 7 PASS 当作已有 operative 结论（G0-7 在中止前是 FAIL）；
- **不得**把 `gate0.md`（冻结）里的「实际观测」当作 operative 数字——那是 phase A，见 `superseded-phaseA/README.md` 的映射表。

## 目录

| 路径 | 内容 |
|---|---|
| `rerun2/` | **operative**：`gate0-results.json`、`summary.md`、`raw/`、`run.log`、`PRECOMMIT.md`、`SUPERSEDES.md`、`manifest.json`、`x1_history.json` |
| `raw/` | `rerun1` 的逐门原始记录（24 个文件，mtime 2026-11-09T03:42–03:47Z；**保持原字节**） |
| `rerun1/` | `rerun1` 的 `PRECOMMIT.md`、`FAILED.md`、`DIAGNOSIS.md`、`SUPERSEDES.md`、`manifest.json`、`x1_history.json`、`run.log`、`attempt-1/`（raw 的完整副本） |
| `scripts/` | 现役脚本（只加了 `R84_G0_*` 的默认值覆盖；不设 env 时行为与 phase A 相同） |
| `scripts/run-rerun1.sh` | rerun1 的固定顺序运行器（任一失败即写 `rerun1/FAILED.md` 并停止） |
| `scripts/run-rerun2.sh` | **rerun2 的运行器**：在 `g07.py` 与注入后主栈之间插入 >= 2 s 间隔并断言两次事件不落同一整秒（D-13 裁定 1） |
| `superseded-phaseA/` | phase A 的完整快照（`MANIFEST.sha256` 43 个文件；`pre-move-sha256.txt` 是迁移前清单） |

## 端口与 run 目录（rerun2）

- 端口：Gate 0 段 `25084–25099`（G0-7 的 8 个注入用 25086/25089/25091/25094–25098；X1 用 25099 + 25084）。
- run 目录：`/private/tmp/r84-stageA-exec/runs-rerun2/g0-*`（8 个栈，全部保留）；
  work/诊断：`/private/tmp/r84-stageA-exec/g0-rerun2/`。
- 所有栈以 SIGTERM 干净停止；G0-7 注入后主栈与两次 X1 的 `launcher_stop.outcome` 均为 `clean`。

## 未入库

`rerun2/run.log`、`raw/*.log`、`raw/` 目录本身被 `.gitignore:7`（`*.log`）与 `.gitignore:8`（`raw/`）命中，
按 D-11 用 `git add -f` 入库；`legs/_gate0-x1-run{1,2}/driver.log` 沿用阶段 A 口径未入库，
逐条记在 `rerun2/manifest.json` 的 `not_committed[]`。

## 三代的取代链

```
phaseA  ──(D-01 顺序违规)──▶  rerun1  ──(D-13 G0-7 驱动时序缺陷)──▶  rerun2（operative）
```

`rerun1` 与 `phaseA` 的证据字节全部保留：`rerun2` 的 `R84_G0_RAW` 指向 `rerun2/raw/`，
因此 `raw/`（rerun1）从未被写入或覆盖。

## 复验记录：阶段 A 修复（verify3）

- 结论：`VERDICT: PASS`（0 阻断；裁定 1「G0-7 属驱动时序执行缺陷、只新增真实等待与更严断言」成立；裁定 2「X1 重跑预算按重跑次数计，rerun2 为第 2 次、未超限」成立）
- 报告：`gate0/verify3-stageA-report.md`（逐字节入库，sha256 见提交正文）
- 范围：只读复验，未重跑 Gate 0 / Gate 0-X1，未修改任何证据文件
