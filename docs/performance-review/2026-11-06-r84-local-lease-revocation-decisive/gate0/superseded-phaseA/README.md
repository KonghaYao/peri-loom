# phase A 的 Gate 0 证据（superseded，非 operative）

**本目录是 r84 阶段 A 的 Gate 0 证据快照。它的 `status` 仍是 `PASS`，但语义是「phase A 的 PASS，非 operative」。**
operative 的 Gate 0 是 `gate0/rerun1` 产生的 canonical 路径（`gate0/gate0-results.json`、`gate0/summary.md`、`gate0/raw/`）。
取代关系与原因见 `gate0/rerun1/SUPERSEDES.md` 与 `deviations.md` 的 D-01 / D-09。

**为什么被取代**：`criteria.json:53/62/215`、`protocol.md:18/341`、`adversarial.md:5/398` 规定的顺序是
「构造探针（CP-CR2 / CP-CR3 / CP-CR4E）→ Gate 0 → 性能腿」。阶段 A 先执行了 Gate 0，
之后才补构造探针，因此 phase A 的 Gate 0 不能作为「按冻结顺序完成的 Gate 0」。
本目录的字节**一个都没有改动**，只是从 `gate0/` 与 `legs/_gate0-x1-run*` 整体迁移到这里。

## 内容与 sha256

| 文件 | sha256 | 说明 |
|---|---|---|
| `gate0-results.json` | `5626d27e5cc102696128cc756c5a55daa5935e89974e0c11103fefcf94006d1c` | phase A 的权威机器结果（9 项） |
| `summary.md` | `5073d4379ea2c8a855222e604a76b0b45266c61a196c93ad6364ae32d2de7d35` | phase A 的人读表 |
| `raw/` | 27 个文件，逐文件 sha256 见 `MANIFEST.sha256` | 逐门原始记录 |
| `scripts/` | 12 个脚本，逐文件 sha256 见 `MANIFEST.sha256` | **打补丁前**的脚本副本（现役脚本在 `gate0/scripts/`） |

两份主产物的字节与冻结提交逐字节相同：

```sh
git show 0de49d9a:docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/gate0/gate0-results.json \
  | cmp - gate0/superseded-phaseA/gate0-results.json      # IDENTICAL
git show 0de49d9a:docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/gate0/summary.md \
  | cmp - gate0/superseded-phaseA/summary.md              # IDENTICAL
```

## 路径映射（`gate0.md` 的行号 → 本快照的路径）

冻结的 `gate0.md` 不可改写，它里面的「实际观测」与证据路径都指向 phase A。读它时按下表换算：

| `gate0.md` 位置 | 原文指向 | 本快照路径 |
|---|---|---|
| `:9-10` | `gate0/gate0-results.json`、`gate0/summary.md` | `gate0/superseded-phaseA/gate0-results.json`、`gate0/superseded-phaseA/summary.md` |
| `:12-15` | 「执行顺序说明（偏离披露）」 | 由本 README 与 `deviations.md` D-01 承接 |
| 各门的「证据」行 | `gate0/raw/<file>` | `gate0/superseded-phaseA/raw/<file>` |
| `:157`（G0-6 偏离） | `gate0/raw/g0-6-s6-arm-c.json` 等 | `gate0/superseded-phaseA/raw/g0-6-s6-arm-c.json` 等 |
| `:211-216`（Gate 0-X1 偏离） | `gate0/raw/g0-x1-eval.json`、`legs/_gate0-x1-run{1,2}/…`、`legs/_gate0-x1-attempt2-repeat-fail/…` | `gate0/superseded-phaseA/raw/g0-x1-eval.json`、`legs/_gate0-x1-superseded-phaseA-run{1,2}/…`；两次未采用尝试仍在原路径（未改名） |
| `:233` | 「本目录的 Gate 0 结果：9/9 PASS」 | 这是 **phase A** 的结论；operative 结论见 `gate0/gate0-results.json`（rerun1） |

`legs/_gate0-x1-attempt1-404/` 与 `legs/_gate0-x1-attempt2-repeat-fail/` **原样未动**：
它们不属于「采纳对」，一直是历史证据。

## 未入库的文件

phase A 的 `legs/_gate0-x1-run{1,2}/driver.log` 被 `.gitignore:7` 的 `*.log` 规则挡在仓库外，
本轮沿用阶段 A 的口径（见 `deviations.md` D-11）；改名后的对应文件同样未入库，
在 `gate0/rerun1/manifest.json` 的 `not_committed[]` 里逐条登记。
