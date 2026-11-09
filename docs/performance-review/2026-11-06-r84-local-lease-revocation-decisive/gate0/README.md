# r84 Gate 0 — 双 epoch 导航

本目录含**两代** Gate 0 证据。**先读这一页，再读任何数字。**

| epoch | 位置 | 状态 | 说明 |
|---|---|---|---|
| **phase A** | `superseded-phaseA/`（`gate0-results.json`、`summary.md`、`raw/`、`scripts/`）与 `../legs/_gate0-x1-superseded-phaseA-run{1,2}/` | **superseded，非 operative** | 阶段 A 先跑 Gate 0、后补构造探针，违反 `criteria.json:53/62/215`、`protocol.md:18/341`、`adversarial.md:5/398` 的固定顺序。字节完整保留、未改一个字节 |
| **rerun1** | `rerun1/` | **未完成（failed_before_x1）** | 在构造探针 `CONSTRUCTED` 之后重跑同一套判据。8 项机制门 7 PASS / **G0-7 FAIL**，Gate 0-X1 未开跑。见 `rerun1/FAILED.md`、`rerun1/DIAGNOSIS.md` |

## 当前 operative 状态

**没有 operative 的 Gate 0 artifact。** canonical 路径 `gate0/gate0-results.json` 与 `gate0/summary.md`
在 rerun1 产出结果之前**不存在**（phase A 的文件已按计划整体迁出，不复制回来）。
`raw/` 是 rerun1 本轮写入的 24 个文件（phase A 的 27 个在 `superseded-phaseA/raw/`）。

因此：

- **不得**把 `superseded-phaseA/gate0-results.json` 的 `9/9 PASS` 当作本轮的 Gate 0 结论；
- **不得**把 `gate0.md`（冻结）里的「实际观测」当作 operative 数字——那是 phase A；
- 本轮 Gate 0 目前只能表述为「rerun1 未完成，G0-7 失败，X1 未开跑」。

## 目录

| 路径 | 内容 |
|---|---|
| `raw/` | rerun1 的逐门原始记录（24 个文件；本轮写入，mtime 2026-11-09T03:42–03:47Z） |
| `scripts/` | 现役脚本（只加了 `R84_G0_*` 的默认值覆盖；不设 env 时行为与 phase A 相同） |
| `scripts/run-rerun1.sh` | rerun1 的固定顺序运行器（任一失败即写 `rerun1/FAILED.md` 并停止） |
| `rerun1/PRECOMMIT.md` | 首栈启动前提交的预注册：停止规则与 X1 2/2 预算承诺 |
| `rerun1/FAILED.md` | 本轮失败记录（含逐门状态） |
| `rerun1/DIAGNOSIS.md` | G0-7 失败的完整诊断与可选处置 |
| `rerun1/SUPERSEDES.md` | phase A → rerun1 的取代关系与路径映射 |
| `rerun1/manifest.json` | 输入/脚本/run 目录/端口/sha/时间线/未入库清单/x1 预算 |
| `rerun1/attempt-1/` | 本轮 raw 的完整副本（未来若重执行，上一轮证据仍可复核） |
| `rerun1/run.log` | 逐条命令与 stdout/stderr（含时间戳） |
| `superseded-phaseA/` | phase A 的完整快照（`MANIFEST.sha256` 43 个文件；`pre-move-sha256.txt` 是迁移前清单） |

## 端口与 run 目录（rerun1）

- 端口：Gate 0 段 `25084–25099`（G0-7 的 8 个注入用 25086/25089/25091/25094–25098）。
- run 目录：`/private/tmp/r84-stageA-exec/runs-rerun1/g0-*`（8 个栈，全部保留）；
  work/诊断：`/private/tmp/r84-stageA-exec/g0-rerun1/`。
- 所有栈以 SIGTERM 干净停止；G0-7 注入后主栈 `launcher_stop.outcome=clean`。

## 未入库

`rerun1/run.log`、`raw/*.log`、`attempt-1/*.log` 被 `.gitignore:7`（`*.log`）命中，按 D-11 用
`git add -f` 入库；`legs/_gate0-x1-superseded-phaseA-run{1,2}/driver.log` 未入库（阶段 A 口径），
逐条记在 `rerun1/manifest.json` 的 `not_committed[]`。
