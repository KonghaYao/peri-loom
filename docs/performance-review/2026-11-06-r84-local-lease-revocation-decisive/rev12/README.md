# r84 revision 12 — 入口与文件清单

**这一版是仪器修订版**：判据正文 `criteria.json` **逐字节等于 revision 10**（`f0fa8cf8…`），
`thresholds.json`（两份）、`second_impl.py`、`legs/plan.txt` 都没有改动。改的是 **checker 的判决可得性与证据钉法**（rev11 基线 `05c13936…`/6,763 行 → rev12
`ed2c1aeb…`/9,021 行，109 hunk / +2,408 / −150），加上生产者的四处字段/节奏修复、聚合器全函数化，
以及 epoch 绑定的文档与身份文件。

- 判据：`criteria.json` = revision 10 的逐字节副本（7,357 行 / 432,839 B / `f0fa8cf8…`；
  `revision_10` 仍是最后一个顶层键，**不追加** `revision_12`）
- 阈值：`thresholds.json` == `checks/thresholds.json`（726 行 / 26,162 B / `bf17e9a5…`）
- 计划：`legs/plan.txt` 逐字节不变（86 行 / 3,663 B / `d8f35529…`；端口 **25000–25083**）
- 冻结身份：`freeze.json` / `freeze.txt` / `MANIFEST.sha256`（content_commit + package_commit，
  无 tag；`freeze_tag_object=absent` 为**裸值**）
- 上一版：`../rev11/`（84 腿 campaign 未产出可合入判决；`round-r84-rev11-verdict.md`）

## 一句话结论（冻结时的状态）

Gate 0-REAL 冻结证据 **7/7 逐字节继承 rev10**（6 例、`mismatches=[]`、
`INHERITANCE.json.source_epoch="r84-rev10"`）、Gate 0-X1/B1 **真实采集**（2 + 3 次运行，端口
25110–25114）、84 腿全链路干跑 `VERDICT: PASS` / `MERGE_ALLOWED: true` / 6 门全 PASS /
零 `NP-INSTRUMENT`、负向控制 **17 + 11** 条逐条翻红、V18 **25/25** 崩溃免疫矩阵通过。
**没有任何测量腿**——`measurement_legs_at_freeze = 0`；本包**不运行 campaign**。

## 文件清单

| 文件 | 作用 |
|---|---|
| `criteria.json` | 判据（revision 10 的逐字节副本，`f0fa8cf8…`） |
| `thresholds.json` / `checks/thresholds.json` | 40 个阈值的静态钉（两份逐字节相同，`bf17e9a5…`） |
| `checks/check.py` | checker（9,021 行 / `ed2c1aeb…`；rev12 全量仪器修复：降级、`_guard_*`、G1.13–G1.15、G2.15–G2.17、G6.19/G6.20、`--frame`、T1–T49） |
| `checks/second_impl.py` | 独立第二实现（与 revision 10 逐字节相同，`591ff644…`） |
| `checks/check-pins.json` | 本 epoch 的冻结件 sha/lines/bytes + `append_only_files` + `appendix_c` + 期望 freeze 字段 |
| `checks/README.md` | 检查器索引（与 revision 10 逐字节相同） |
| `checks/fixtures/make_campaign_rev12.py` | 干跑生成器（真实路径、84 腿、`identity_frame=dryrun`） |
| `checks/fixtures/inject_rev10.py` | 17 条负向控制（与 revision 11 逐字节相同） |
| `checks/fixtures/v18/` | V18 夹具：16 个 `meta` 形状（`check_shapes.py`）**与 25 输入矩阵**（`check_matrix.py`，6 门 × 3 轴 + 3 包级 + 4 形状） |
| `r84-criteria-rev10.md` | delta 与 appendix C（`check.py` 依赖它） |
| `H-decisions.md` | H-1…H-21 继承 + H-22…H-26 + R1–R4 逐字 + `source_epoch: r84-rev10` |
| `protocol.md` | 端口保留段（25000–25083）、Gate 0-REAL 继承、干跑、验证顺序 **V1–V25** |
| `gate0.md` / `adversarial.md` | Gate 0 流程与 17 条负向控制（继承文档） |
| `EPOCH-TERMINATION-rev10.md` | rev10 纪元终止登记（继承） |
| `legs/plan.txt` | 84 腿计划（`d8f35529…`） |
| `legs/drivers.sha256` | **21** 个驱动的身份清单（设计 §2.5 的 16 条 + 5 个 rev12 新交付物，D-38） |
| `legs/scripts/**` | 驱动与 harness（7 个 harness 模块与源仓库逐字节相同） |
| `legs/_prior-epoch-*/MANIFEST.sha256` | rev8/rev9 的只读普查 |
| `legs/LEDGER.jsonl` | append-only 证据，冻结时 **0 字节**（不是 MANIFEST 行，也不是 frozen file） |
| `gate0/real-bodies/**` | Gate 0-REAL 的 manifest + 6 个 case 记录（**rev10 采集，按字节继承**） |
| `gate0/real-bodies/INHERITANCE.json` | 继承声明：`source_epoch`、7 文件逐条 sha、解析器指纹 |
| `dry-run/` | 本 epoch 重跑的干跑验收、负向控制报告、数据集清单 |
| `design/` | rev10/rev11 设计正文（逐字节保留）+ rev12 设计正文 |
| `scripts/` | `make_rev12_freeze.py` / `selfcheck.py` / `dryrun_accept.py` / `gate0_real_bodies.py` / `make_rev10_criteria.py` |
| `freeze.json` / `freeze.txt` / `MANIFEST.sha256` | 冻结身份（package commit 才加入） |

## 仪器边界（必须随任何引用一起读）

`criteria.json` 与 `thresholds.json` 逐字节不变，**阈值、样本量、统计口径、腿序、`gate_mapping`、
`merge_permitted`、`phase_b` 一处未动**；rev12 修的是仪器（判决可得性、证据钉法、生产者字段）。
设计 §11.3 的实现清单已全部落地，逐项位置见 `protocol.md §12`；实现偏差与其不削弱性见
`deviations.md`（D-29…D-42）。仪器通过不等于判决通过：**本包仍不得宣称 84 腿 campaign 一定可合入**。

## 复现（全部只读；不需要 Docker）

```bash
cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12

# 1) 判据：与 rev10 逐字节相同
cmp ../rev10/criteria.json criteria.json
cmp ../rev10/checks/second_impl.py checks/second_impl.py
cmp ../rev10/thresholds.json thresholds.json
cmp ../rev10/legs/plan.txt legs/plan.txt

# 2) Gate 0-REAL：7/7 逐字节等于 rev10
for f in manifest.json records/G0-R1.json records/G0-R2.json records/G0-R3.json \
         records/G0-R4.json records/G0-R5.json records/G0-R6.json; do
  cmp -s gate0/real-bodies/$f ../rev10/gate0/real-bodies/$f || echo "DRIFT $f"
done

# 3) 自检（S1–S20；S20 是 V18 矩阵，约 100 s）与身份重算
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/selfcheck.py            # 20/20
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_rev12_freeze.py --stage check

# 4) 干跑（写到 /private/tmp，不碰 rev12/legs）
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/make_campaign_rev12.py \
    /private/tmp/r84-rev12-dryrun --force
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py \
    --legs /private/tmp/r84-rev12-dryrun/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/legs \
    --criteria criteria.json \
    --frame dryrun --r83-root /private/tmp/r83-construction/wt \
    --freeze /private/tmp/r84-rev12-dryrun/identity/freeze.json \
    --freeze-txt /private/tmp/r84-rev12-dryrun/identity/freeze.txt \
    --json-out /private/tmp/r84-rev12-dryrun/checker.json
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/dryrun_accept.py \
    /private/tmp/r84-rev12-dryrun/checker.json
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/inject_rev12.py \
    --run --dry-run-root /private/tmp/r84-rev12-dryrun

# 5) V18 25 输入崩溃免疫矩阵
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/v18/check_matrix.py --build
```
