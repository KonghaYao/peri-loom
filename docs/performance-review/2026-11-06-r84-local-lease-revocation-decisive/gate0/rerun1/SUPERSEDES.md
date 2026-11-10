# 取代关系（phase A → rerun1）

本文件说明 `gate0/` 下两代证据的关系、被取代文件的路径映射，以及**当前状态**（rerun1 未完成）。

## 1. 谁取代谁

| 代 | 内容 | 状态 |
|---|---|---|
| **phase A** | 阶段 A 执行的 Gate 0（8 项机制门 + Gate 0-X1），产物原本在 canonical 路径 | **superseded（非 operative）**，字节完整保存在 `gate0/superseded-phaseA/` 与 `legs/_gate0-x1-superseded-phaseA-run{1,2}/` |
| **rerun1** | 在构造探针 `CONSTRUCTED` 之后重跑的同一套 Gate 0，应占据 canonical 路径 | **未完成**：8 项机制门中 7 项 PASS、G0-7 FAIL（整秒时间戳子句，见 `FAILED.md` / `DIAGNOSIS.md`），**Gate 0-X1 未开跑**。canonical 路径目前**没有** `gate0-results.json` / `summary.md` |

结论：**目前没有任何 operative 的 Gate 0 artifact**。phase A 不再是 operative；rerun1 尚未产出可用结果。
在 rerun1 完成之前，本轮的 Gate 0 视为**未建立**，不得表述为 PASS。

## 2. 为什么取代

`criteria.json:53/62/215`、`protocol.md:18/341`、`adversarial.md:5/398` 规定顺序为
「构造探针 → Gate 0 → 性能腿」。阶段 A 先执行了 Gate 0，因此它的 Gate 0 不满足顺序要求（`deviations.md` D-01）。

## 3. 被取代文件的路径映射（sha256 不变）

| phase A 原路径 | 快照路径 | sha256 |
|---|---|---|
| `gate0/gate0-results.json` | `gate0/superseded-phaseA/gate0-results.json` | `5626d27e5cc102696128cc756c5a55daa5935e89974e0c11103fefcf94006d1c` |
| `gate0/summary.md` | `gate0/superseded-phaseA/summary.md` | `5073d4379ea2c8a855222e604a76b0b45266c61a196c93ad6364ae32d2de7d35` |
| `gate0/raw/<27 files>` | `gate0/superseded-phaseA/raw/<同名>` | 逐文件见 `gate0/superseded-phaseA/MANIFEST.sha256` |
| `gate0/scripts/`（打补丁前） | `gate0/superseded-phaseA/scripts/` | 逐文件见同一 MANIFEST |
| `legs/_gate0-x1-run1` | `legs/_gate0-x1-superseded-phaseA-run1` | 逐文件 blob sha 相同（见下） |
| `legs/_gate0-x1-run2` | `legs/_gate0-x1-superseded-phaseA-run2` | 同上 |

`legs/_gate0-x1-attempt1-404/` 与 `legs/_gate0-x1-attempt2-repeat-fail/` **未改名、未改动**。

迁移是 `mv`（不是 `rm`）：`gate0/` 的去向由 git 识别为 **29 个 R100 同 blob rename**
（`gate0-results.json` + `summary.md` + 27 个 raw 文件）；两个 X1 run 目录的 12 个文件在
`447d548f`（删除侧）与 `bebea21b`（新增侧）之间 blob sha 逐一相同。

## 4. `gate0.md` 的读数换算

冻结的 `gate0.md` 描述的是 phase A。读它时按 `gate0/superseded-phaseA/README.md` 的映射表换算；
其中的「9/9 PASS」是 phase A 的结论，**不是** operative 结论。

## 5. 若要恢复 operative

唯一合法路径是完成 rerun1：处理 G0-7 的失败原因（见 `DIAGNOSIS.md` 的选项），
再依次执行 `g0_7_post.py` → `eval_rest.py` → 开跑前筛查 → `g0_x1.py` → `build_results.py`。
**不得**把 phase A 的文件复制回 canonical 路径，也不得修改任何断言使其通过。
