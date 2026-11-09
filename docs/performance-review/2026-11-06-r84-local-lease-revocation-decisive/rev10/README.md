# r84 revision 10 — 入口与文件清单

**这一版是仪器修订版**：40 个阈值、样本量、统计口径、腿序、配额全部逐字节沿用 revision 9；
改的是「读证据的机器」——A/B/C/D/E/F/G 七项结构缺陷，外加协调者裁定 R1–R7。

- 判据：`criteria.json` = revision 9 字节 + 文件末尾追加的 `revision_10`
  （前缀 7,263 行 / 424,455 B / `cf1eb46a…`；合并后 7,357 行 / 432,839 B / `f0fa8cf8…`）
- 冻结身份：`freeze.json` / `freeze.txt` / `MANIFEST.sha256`（content_commit + package_commit，无 tag）
- 上一版：`../rev9/`（12 条完整腿 + 1 条不完整腿，**无判决**）；再上一版：`../legs/`（rev8 的 35 条腿）

## 一句话结论（冻结时的状态）

Gate 0-REAL 6/6 PASS（真实响应体、旧实现同字节失败）、84 腿全链路干跑 `VERDICT: PASS` /
`MERGE_ALLOWED: true` / 6 门全 PASS / 零 `NP-INSTRUMENT`、17/17 负向控制翻红、`--self-test` 35 项、
变异矩阵 26/26、`--crosscheck` X1–X7b 全 PASS。**没有任何测量腿**——measurement_legs_at_freeze = 0。

## 文件清单

| 文件 | 作用 |
|---|---|
| `criteria.json` | 判据（rev9 字节 + `revision_10`） |
| `thresholds.json` / `checks/thresholds.json` | 40 个阈值的静态钉（两份逐字节相同，`bf17e9a5…`） |
| `checks/check.py` | checker（G1–G7 + A 系列）：A/C/D/E/F/G 修法、G1.0/G1.12/G5.9/G6.16/G6.17、`--mutation-matrix-rev10` |
| `checks/second_impl.py` | 独立第二实现（统计 + JSON/protobuf 掩码 + entry 计数） |
| `checks/check-pins.json` | 冻结件 sha/lines/bytes + `append_only_files` + `appendix_c` + 期望 freeze 字段 |
| `checks/README.md` | 检查器索引与新增门说明 |
| `r84-criteria-rev10.md` | delta：变更说明、A–G 修法、R1–R7、rev9 十五项承接表、appendix C（42 ops，逐字节） |
| `H-decisions.md` | H-1…H-16 裁决（含 rev9 H 的继承关系与全部代价披露） |
| `protocol.md` | 端口保留段（含 25100–25109）、Gate 0-REAL、干跑、验证顺序 V1–V15 |
| `gate0.md` | Gate 0-REAL 的流程与证据索引 |
| `adversarial.md` | 17 条负向控制与判定 |
| `legs/plan.txt` | 84 腿计划（与 rev9 逐字节相同，`d8f35529…`） |
| `legs/drivers.sha256` | 驱动清单（不含 LEDGER；LEDGER 是 append-only 证据） |
| `legs/scripts/**` | 驱动与 harness（7 个 harness 模块与源仓库逐字节相同） |
| `legs/_prior-epoch-r84-rev8/MANIFEST.sha256` | rev8 35 条腿的只读普查 |
| `legs/_prior-epoch-r84-rev9/MANIFEST.sha256` | rev9 12 条完整腿 + 1 条不完整腿的只读普查（`verdict=none`） |
| `legs/LEDGER.jsonl` | append-only 证据，冻结时 0 字节 |
| `gate0/real-bodies/` | Gate 0-REAL 的 manifest + 6 个 case 记录 |
| `dry-run/` | 干跑验收、负向控制报告、数据集清单 |
| `design/r84-rev10-criteria-design.md` | 设计正文归档（与 `.peri/plans` 原件逐字节相同，`179d6944…`） |
| `scripts/` | 生成器、Gate 0、干跑验收、自检 |
| `freeze.json` / `freeze.txt` / `MANIFEST.sha256` | 冻结身份（package commit 才加入） |

## 复现（全部只读；不需要 Docker）

```bash
cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10

# 1) 判据：rev9 字节 + 追加 revision_10（两次同 sha）
python3 -B scripts/make_rev10_criteria.py --rev9 ../rev9/criteria.json --out criteria.json

# 2) 检查器自身的所有模式
python3 -B checks/check.py --self-test --crosscheck --self-check-mutation --threshold-liveness \
        --mutation-matrix-rev10 --legacy-r83 --r83-root /private/tmp/r83-construction/wt

# 3) Gate 0-REAL（真实栈；25100–25109）
python3 -B scripts/gate0_real_bodies.py --out gate0/real-bodies --port 25100

# 4) 84 腿全链路干跑 + 验收 + 17 条负向控制
python3 -B checks/fixtures/make_campaign_rev10.py /private/tmp/r84-rev10-dryrun --force
python3 -B checks/check.py --legs /private/tmp/r84-rev10-dryrun/legs --criteria criteria.json \
        --r83-root /private/tmp/r83-construction/wt \
        --freeze /private/tmp/r84-rev10-dryrun/identity/freeze.json \
        --freeze-txt /private/tmp/r84-rev10-dryrun/identity/freeze.txt \
        --json-out /private/tmp/r84-rev10-dryrun/checker.json
python3 -B scripts/dryrun_accept.py /private/tmp/r84-rev10-dryrun/checker.json
python3 -B checks/fixtures/inject_rev10.py /private/tmp/r84-rev10-dryrun

# 5) 身份自检（drivers / pins / MANIFEST / 前缀 / 阈值 / 前置纪元 / vendored harness）
python3 -B scripts/selfcheck.py
```

## 必须随结论一起引用的限制

1. **F/G 仍待 rev10 独立验证确认**（设计者报告项，本轮只按设计实现并用 Gate 0/负向控制证明检测力）。
2. 干跑与 Gate 0 **不是**性能证据；干跑时长是合成常数（A=20.0、C=F=10.0 ms）。
3. `legs/LEDGER.jsonl` 的 `baseline_bytes=0` 使 G1.12 的前缀检查平凡；append-only 的证据在 G6.17。
4. X1S 的 sustained 记录不含 entry 字段，G5.9 只覆盖 X1L（显式覆盖边界）。
5. 单机 macOS + 本机卷，不构成容量或 SLA 证明。
6. 候选 `e5607b14` 与两侧二进制未改一个字节；本轮没有测量腿，**不产出任何性能判决**。
