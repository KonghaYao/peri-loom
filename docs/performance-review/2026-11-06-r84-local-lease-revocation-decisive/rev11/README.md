# r84 revision 11 — 入口与文件清单

**这一版是身份/仪器修订版**：判据正文 `criteria.json` **逐字节等于 revision 10**（`f0fa8cf8…`），
`checks/check.py`、`checks/second_impl.py`、两份 `thresholds.json`、`legs/plan.txt` 都没有改动。
改的只有「身份戳的写法与钉法」：`freeze.txt` 冻结块格式 v2（每个 `name=value` 行单 token、
`freeze_tag_object` 为裸 `absent`）、三层身份回环自检（生成时 + selfcheck S11/S12 + V15），
以及把 16 个驱动、rev11 设计文档与 `EPOCH-TERMINATION-rev10.md` 纳入 `frozen_files`（G1.9 从
19 项变 37 项）。

- 判据：`criteria.json` = revision 10 的逐字节副本（前缀 7,263 行 / 424,455 B / `cf1eb46a…`；
  全文件 7,357 行 / 432,839 B / `f0fa8cf8…`；`revision_10` 仍是最后一个顶层键，**不追加**
  `revision_11`）
- 冻结身份：`freeze.json` / `freeze.txt` / `MANIFEST.sha256`（content_commit + package_commit，
  无 tag；`freeze_tag_object=absent` 为**裸值**，注解只在 `#` 行）
- 上一版：`../rev10/`（**因包级仪器缺陷 INSTRUMENT-DEFECT-01 终止、无判决、0 条测量腿**，
  见 `EPOCH-TERMINATION-rev10.md`）；再上一版：`../rev9/`（12 条完整腿 + 1 条不完整腿，无判决）；
  再上一版：`../legs/`（rev8 的 35 条腿）

## 一句话结论（冻结时的状态）

Gate 0-REAL 冻结证据 6/6 PASS 且新鲜度复核语义一致（6 例、mismatches=[]）、84 腿全链路干跑
`VERDICT: PASS` / `MERGE_ALLOWED: true` / 6 门全 PASS / 零 `NP-INSTRUMENT`、17/17 负向控制翻红、
`--self-test` 37 项、变异矩阵 28/28、`--crosscheck` X1–X7b 全 PASS、V15 真实包身份回环
`G6.13=PASS` 且 `G6.16=PASS` 且负向对照能复现 rev10 缺陷。**没有任何测量腿**——
`measurement_legs_at_freeze = 0`。

## 文件清单

| 文件 | 作用 |
|---|---|
| `criteria.json` | 判据（revision 10 的逐字节副本，`f0fa8cf8…`） |
| `thresholds.json` / `checks/thresholds.json` | 40 个阈值的静态钉（两份逐字节相同，`bf17e9a5…`） |
| `checks/check.py` | checker（与 revision 10 逐字节相同，`05c13936…`） |
| `checks/second_impl.py` | 独立第二实现（与 revision 10 逐字节相同，`591ff644…`） |
| `checks/check-pins.json` | 本 epoch 的冻结件 sha/lines/bytes + `append_only_files` + `appendix_c` + 期望 freeze 字段（37 个 frozen files） |
| `checks/README.md` | 检查器索引（与 revision 10 逐字节相同） |
| `r84-criteria-rev10.md` | delta 与 appendix C（文件名与字节都保留，`check.py:94` 依赖它） |
| `H-decisions.md` | H-1…H-16 继承 + H-17…H-21（身份戳格式、三层回环、epoch 分离、rev10 终止、drivers 入门禁） |
| `protocol.md` | 端口保留段（沿用 25000–25083）、Gate 0-REAL、干跑、验证顺序 V1–V16 |
| `gate0.md` | Gate 0-REAL 的流程与证据索引 |
| `adversarial.md` | 17 条负向控制与判定 |
| `EPOCH-TERMINATION-rev10.md` | rev10 纪元终止登记（根因链、复现命令、未改动声明、授权范围） |
| `legs/plan.txt` | 84 腿计划（与 rev9/rev10 逐字节相同，`d8f35529…`；端口 25000–25083） |
| `legs/drivers.sha256` | 17 个驱动的身份清单（含 harness 7 个模块；不含 LEDGER） |
| `legs/scripts/**` | 驱动与 harness（7 个 harness 模块与源仓库逐字节相同；全部进入 `frozen_files`） |
| `legs/_prior-epoch-r84-rev8/MANIFEST.sha256` | rev8 35 条腿的只读普查 |
| `legs/_prior-epoch-r84-rev9/MANIFEST.sha256` | rev9 12 条完整腿 + 1 条不完整腿的只读普查（`verdict=none`） |
| `legs/LEDGER.jsonl` | append-only 证据，冻结时 0 字节（不是 MANIFEST 行，也不是 frozen file） |
| `gate0/real-bodies/` | Gate 0-REAL 的 manifest + 6 个 case 记录（rev10 的冻结证据，本 epoch 只做新鲜度复核） |
| `dry-run/` | 本 epoch 重跑的干跑验收、负向控制报告、数据集清单 |
| `design/r84-rev10-criteria-design.md` | rev10 设计正文（历史，逐字节保留） |
| `design/r84-rev11-identity-fix-design.md` | rev11 设计正文归档（与 `.peri/plans` 原件逐字节相同） |
| `scripts/` | 生成器、Gate 0、干跑验收、自检、身份回环验证（`make_rev11_freeze.py` / `verify_identity_roundtrip.py`） |
| `freeze.json` / `freeze.txt` / `MANIFEST.sha256` | 冻结身份（package commit 才加入） |

## rev11 与 rev10 的关系

rev10 因**包级仪器缺陷**终止，**没有判决、没有测量腿**：其 `freeze.txt` 第 34 行把注解写在值后
（`freeze_tag_object=absent（rule_3c…`，`absent` 与全角 `（` 之间没有 ASCII 空格），
`leglib.py:70` 与 `check.py:587` 的 `value.strip().split()[0]` 都解析成 `absent（rule_3c`，
G6.13/G6.16 将其当作 git 对象名执行 `git cat-file -t`，失败 → `NOT_PROVEN(NP-VOID)`，
`MERGE_ALLOWED: false`。根因链与复现证据登记在 `EPOCH-TERMINATION-rev10.md`。

rev11 **不继承 rev10 的任何腿数据**（rev10 的 `measurement_legs_at_freeze=0`），也不新增
`_prior-epoch-r84-rev10/MANIFEST.sha256`（0 腿的 0 字节 manifest 会成为第二个 LEDGER 式陷阱）；
prior-epoch census 仍为 **47**（rev8 35 + rev9 12）。`rev10/`、`rev10-run/`、`rev9/`、`rev9-run/`、
`deviations.md`、`round-r84-verdict.md`、`round-r84-rev9-verdict.md` 在 rev11 工作期间
**零字节改动**（由 `rev11-run/verify/rev10-tree.sha256` 的开工前/完工后两次清单证明）。

## 复现（全部只读；不需要 Docker）

```bash
cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev11

# 1) 判据：与 rev10 逐字节相同（两次 cmp 为空）
cmp ../rev10/criteria.json criteria.json
cmp ../rev10/checks/check.py checks/check.py
cmp ../rev10/checks/second_impl.py checks/second_impl.py
cmp ../rev10/thresholds.json thresholds.json
cmp ../rev10/legs/plan.txt legs/plan.txt

# 2) 检查器自身的所有模式
python3 -B checks/check.py --self-test --crosscheck --self-check-mutation --threshold-liveness \
        --mutation-matrix-rev10 --legacy-r83 --r83-root /private/tmp/r83-construction/wt

# 3) Gate 0-REAL（真实栈；25100–25109；本 epoch 只做新鲜度复核，不覆盖冻结证据）
python3 -B scripts/gate0_real_bodies.py --out /private/tmp/r84-rev11-gate0/real-bodies --port 25100

# 4) 84 腿全链路干跑 + 验收 + 17 条负向控制
python3 -B checks/fixtures/make_campaign_rev11.py /private/tmp/r84-rev11-dryrun --force
python3 -B checks/check.py --legs /private/tmp/r84-rev11-dryrun/legs --criteria criteria.json \
        --r83-root /private/tmp/r83-construction/wt \
        --freeze /private/tmp/r84-rev11-dryrun/identity/freeze.json \
        --freeze-txt /private/tmp/r84-rev11-dryrun/identity/freeze.txt \
        --json-out /private/tmp/r84-rev11-dryrun/checker.json
python3 -B scripts/dryrun_accept.py /private/tmp/r84-rev11-dryrun/checker.json
python3 -B checks/fixtures/inject_rev10.py /private/tmp/r84-rev11-dryrun \
        --out /private/tmp/r84-rev11-neg --report /private/tmp/r84-rev11-neg-report

# 5) 身份自检（drivers / pins / MANIFEST / 前缀 / 阈值 / 前置纪元 / vendored harness / 回环 / 覆盖）
python3 -B scripts/selfcheck.py

# 6) V15 真实包身份回环（合成腿 + 未改动 checker + 负向对照）
python3 -B scripts/verify_identity_roundtrip.py --root . \
        --repo /private/tmp/r84-construction/wt \
        --r83-root /private/tmp/r83-construction/wt \
        --scratch /private/tmp/r84-rev11-v15 --json-out /private/tmp/r84-rev11-v15/v15.json
```

## 必须随结论一起引用的限制

1. **rev11 是身份/仪器修订轮**：`criteria.json` 与 `checks/check.py` 逐字节等于 revision 10；
   本轮不产出任何性能判决。
2. 干跑与 Gate 0 **不是**性能证据；干跑时长是合成常数（A=20.0、C=F=10.0 ms）。
3. `legs/LEDGER.jsonl` 的 `baseline_bytes=0` 使 G1.12 的前缀检查平凡；append-only 的证据在 G6.17。
4. X1S 的 sustained 记录不含 entry 字段，G5.9 只覆盖 X1L（显式覆盖边界，继承 rev10）。
5. 单机 macOS + 本机卷，不构成容量或 SLA 证明。
6. 候选 `e5607b14` 与两侧二进制未改一个字节；rev10 无判决，rev11 不回溯改判、不删除证据。
