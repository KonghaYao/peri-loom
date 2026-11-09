# r84-rev11 身份戳修复设计（planning-only，供执行者照做）

- 角色：planning（只读）。本文件是唯一产出；不实现、不提交、不改判据。
- 事实基线（已由独立验证者用命令证实，本文件只引用、不重新怀疑）：
  - `WT=/private/tmp/r84-construction/wt`，分支 `round/r84-construction`，HEAD `1dd9c089c29d9d7e61d34c657233f3237eb43803`。
  - `$D=$WT/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`。
  - rev10 权威链：`e634bccf`（content）→ `ed9695f4`（package）→ `2d420fff`（finalize）→ `1dd9c089`（复验证据归档，当前 HEAD）。
  - `git diff --name-only e634bccf..ed9695f4` 与 `ed9695f4..2d420fff` 都恰好 3 路径：`rev10/{MANIFEST.sha256, freeze.json, freeze.txt}`。
  - `main=ea63e9f6`，`origin/main=d79b7f4b`（未 push）；仓库共 41 个既有 tag，**无任何 r84 tag**。
  - rev10 关键 sha256：`criteria.json` `f0fa8cf8…`（7,357 行 / 432,839 B）、`thresholds.json` 与 `checks/thresholds.json` 均 `bf17e9a5…`（726 行 / 26,162 B）、`checks/check.py` `05c13936…`（6,763 行 / 340,168 B）、`checks/second_impl.py` `591ff644…`、`checks/check-pins.json` `297bfa95…`（399 行 / 13,011 B）、`legs/plan.txt` `d8f35529…`（86 行 / 3,663 B，84 个端口 25000–25083）、`freeze.json` `a354db39…`、`freeze.txt` `e97d5df6…`、`MANIFEST.sha256` `78c6b539…`（46 行 / 40 数据行）、`gate0/real-bodies/manifest.json` `7830c33e…`、`design/r84-rev10-criteria-design.md` `179d6944…`。
  - rev10 `freeze.json` 关键字段：`epoch=r84-rev10`、`frozen_at_utc=2026-11-09T08:29:07Z`、`content_commit=e634bccf…`、`package_commit=ed9695f4…`、`measurement_legs_at_freeze=0`、prior epochs 47（rev8 35 + rev9 12）、`freeze_tag_object=absent`（在 `identity_model` 下，**无顶层**）、`drivers.source.diff=[]`、`supersedes.criteria_sha256=b0ba4820…`（rev9）。
  - 已确认阻断缺陷：`$D/rev10/scripts/make_rev10_freeze.py:458` 生成 `freeze_tag_object=absent（rule_3c 允许；...）`（`absent` 与全角 `（` 之间无 ASCII 空格）；`leglib.py:70` 与 `check.py:587` 的 `split()[0]` 把值截成 `absent（rule_3c`；G6.16（`check.py:3578-3581`）把它当 git 对象做 `git cat-file -t`，失败 → FAIL；判决映射（`check.py:4816-4833`）→ `NOT_PROVEN(NP-VOID)`、`MERGE_ALLOWED:false`。独立重放已确认 `git cat-file -t 'absent（rule_3c'` exit 128。
- 只读边界：本文件写作期间不修改 `$D/rev10/`、`$D/rev10-run/`、`$D/rev9/`、`$D/rev9-run/`、`$D/deviations.md` 任何字节；不 `git commit/tag/reset/checkout/stash/clean/add`；python 一律 `PYTHONDONTWRITEBYTECODE=1 python3 -B`；不触碰 `/private/tmp/peri-r75/`、容器 `peri-r71-diag`、PID 10309、端口段 `24600–24671`。

---

## Q1 身份耦合面

### 结论

1. `rev10/criteria.json` **不是字面意义上的 identity-free**：它含 3 处 `r84-rev10`（`revision_10.epoch` 1 处 + 两个 extension id）与 12 处 `r84-rev9`（历史 revision 块）。但它 **不含 rev10 的任何提交哈希**（`e634bccf`/`ed9695f4`/`2d420fff` 均 0 次），**也不含 rev10 的 `frozen_at_utc`**（`2026-11-09T08:29:07Z` 0 次）。
2. 因此 rev11 可以让 `criteria.json` **逐字节等于 rev10**（`f0fa8cf8…`）。这是比「追加 `revision_11` 块」更强的「无判据放宽」证据：同一份判据文本、同一组 40 阈值、同一组样本量、同一套统计口径。
3. 必须随 epoch 改变的身份面只有：`freeze.json`、`freeze.txt`、`MANIFEST.sha256`、`checks/check-pins.json`（G1.11 强制它携带 epoch/revision/criteria_version）、`protocol.md`/`README.md`/`H-decisions.md` 的 epoch 文本、`legs/scripts/legrun.py:321` 的 epoch 字面量、以及新增的 V15/自检脚本。`checks/check.py`、`checks/second_impl.py`、`thresholds.json`×2、`legs/plan.txt`、`gate0/real-bodies/**`、`r84-criteria-rev10.md`、`legs/_prior-epoch-*`、`legs/scripts/harness/issue28/**` 必须逐字节不变。

### 证据（命令 + 观测）

**E1.1 每个文件的身份字符串计数**（在 `$D/rev10` 下执行）：

```bash
for f in criteria.json thresholds.json checks/thresholds.json checks/check.py \
         checks/second_impl.py checks/check-pins.json checks/README.md r84-criteria-rev10.md \
         protocol.md gate0.md adversarial.md README.md H-decisions.md legs/plan.txt \
         legs/drivers.sha256 gate0/real-bodies/manifest.json \
         design/r84-rev10-criteria-design.md scripts/make_rev10_criteria.py \
         scripts/make_rev10_freeze.py scripts/selfcheck.py \
         checks/fixtures/inject_rev10.py checks/fixtures/make_campaign_rev10.py \
         legs/scripts/legrun.py; do
  a=$(grep -c 'r84-rev10' "$f"); b=$(grep -c 'r84-v10' "$f")
  c=$(grep -c '2026-11-09T08:29:07Z' "$f")
  d=$(grep -c -E 'e634bccf|ed9695f4|2d420fff' "$f")
  e=$(grep -c '2026-11-09' "$f")
  printf '%-46s rev10=%-4s v10=%-4s freeze_ts=%-3s commits=%-3s any_1109=%s\n' "$f" "$a" "$b" "$c" "$d" "$e"
done
```

实测（与设计输入一致）：

```text
criteria.json                                  rev10=3    v10=0    freeze_ts=0   commits=0   any_1109=2
thresholds.json                                rev10=0    v10=0    freeze_ts=0   commits=0   any_1109=0
checks/thresholds.json                         rev10=0    v10=0    freeze_ts=0   commits=0   any_1109=0
checks/check.py                                rev10=1    v10=0    freeze_ts=0   commits=0   any_1109=12
checks/second_impl.py                          rev10=0    v10=0    freeze_ts=0   commits=0   any_1109=0
checks/check-pins.json                         rev10=3    v10=1    freeze_ts=0   commits=0   any_1109=0
checks/README.md                               rev10=0    v10=0    freeze_ts=0   commits=0   any_1109=0
r84-criteria-rev10.md                          rev10=9    v10=0    freeze_ts=0   commits=0   any_1109=2
protocol.md                                    rev10=8    v10=0    freeze_ts=0   commits=0   any_1109=0
gate0.md                                       rev10=0    v10=0    freeze_ts=0   commits=0   any_1109=0
adversarial.md                                 rev10=1    v10=0    freeze_ts=0   commits=0   any_1109=2
README.md                                      rev10=8    v10=0    freeze_ts=0   commits=0   any_1109=0
H-decisions.md                                 rev10=0    v10=0    freeze_ts=0   commits=0   any_1109=0
legs/plan.txt                                  rev10=0    v10=0    freeze_ts=0   commits=0   any_1109=0
legs/drivers.sha256                            rev10=0    v10=0    freeze_ts=0   commits=0   any_1109=0
gate0/real-bodies/manifest.json                rev10=2    v10=0    freeze_ts=0   commits=0   any_1109=1
design/r84-rev10-criteria-design.md            rev10=14   v10=1    freeze_ts=0   commits=0   any_1109=0
scripts/make_rev10_criteria.py                 rev10=3    v10=0    freeze_ts=0   commits=0   any_1109=0
scripts/make_rev10_freeze.py                   rev10=11   v10=3    freeze_ts=0   commits=0   any_1109=0
scripts/selfcheck.py                           rev10=0    v10=0    freeze_ts=0   commits=0   any_1109=0
checks/fixtures/inject_rev10.py                rev10=1    v10=0    freeze_ts=0   commits=0   any_1109=0
checks/fixtures/make_campaign_rev10.py         rev10=4    v10=1    freeze_ts=0   commits=0   any_1109=0
legs/scripts/legrun.py                         rev10=1    v10=0    freeze_ts=0   commits=0   any_1109=0
```

**E1.2 criteria.json 的 3 处 `r84-rev10` 是历史标签，不是当前身份**：

```bash
grep -n 'r84-rev10' rev10/criteria.json
# 7267:    "epoch": "r84-rev10",
# 7294:        "id": "r84-rev10-entry-invariant-x1",
# 7323:      "id": "r84-rev10-cursor-span-premise",
grep -c -E 'e634bccf|ed9695f4|2d420fff' rev10/criteria.json          # 0
grep -c '2026-11-09T08:29:07Z' rev10/criteria.json                   # 0
python3 -B -c 'import json;d=json.load(open("rev10/criteria.json"));print(list(d.keys())[-1]);print(list(d["revision_10"].keys()))'
# revision_10
# ['revision','epoch','supersedes','reason','instrument_only','invariants',
#  'instrument_fixes','extension_invariants','cursor_span_premise_correction',
#  'request_entries_source','protobuf_traversal','rev9_disposition','mask_spec_id_note',
#  'identity_model','gate0_real_bodies','dry_run']
```

`revision_10.identity_model` 里的 `content_commit`/`package_commit` 是**模型描述**（"rev10/ 下除…之外的全部冻结件"），不含任何哈希；`revision_10.epoch` 是历史修订标签。rev11 保留它，等于保留「revision 10 当时改了什么」的完整记录。

**E1.3 真正被 gate 读取的身份字段**：

- `check.py:1019-1027`（G1.11）把 `freeze.json` 的 `epoch`、`criteria_version`、`revision`、`frozen_before_any_*`、`measurement_legs_at_freeze` 与 `check-pins.json.freeze_identity_expected` 逐项比较。
- `check.py:3528-3594`（G6.16）只从 `freeze.txt` 读 `freeze_commit` 与 `freeze_tag_object`；`criteria_sha256`/`protocol_sha256` 从**活文件**现算；`freeze_tree` 从 `git rev-parse <freeze_commit>^{tree}` 现算。
- `check.py:3497-3516`（G6.13）只看腿戳的 `freeze_tag_object` 是否 `["absent"]`。
- `check.py` 对 `criteria.json` 内部的 `revision_10` 有硬依赖（`check.py:872`、`:3005`、`:6294`），但**从不**比较 `criteria.json` 的 epoch/revision 与 `freeze.json` 的 epoch/revision。
- `check.py:94` 把 delta 文件名硬编码为 `r84-criteria-rev10.md`；rev11 必须保留该文件名与字节。

### 执行者要做的具体动作

1. `criteria.json`、`thresholds.json`、`checks/thresholds.json`、`checks/check.py`、`checks/second_impl.py`、`r84-criteria-rev10.md`、`legs/plan.txt`、`legs/_prior-epoch-*`、`gate0/real-bodies/**` 一律 `cp` 后**只读**，不编辑；用 sha256 逐一核对（见 Q2）。
2. 不追加 `revision_11`；不改 `criteria.json` 的任何字节；不把 `revision_10` 改名或删除（`check.py` 需要它）。
3. 把「epoch 11 / 包 revision 11 / 判据文本 revision 10」的分层写进 `freeze.json`（`criteria_revision=10`）、`H-decisions.md`（H-19）、`README.md`（§「rev11 与 rev10 的关系」）。
4. 新增的 V15 只读 `criteria.json`，不做任何写入。

---

## Q2 拷贝与改动清单

### 结论

**先纠正一个前提**：`checks/check-pins.json` **不可能**逐字节等于 rev10。证据：`check.py:1019-1020` 要求 `freeze.json.epoch == pins.freeze_identity_expected.epoch`；rev11 的 epoch 是 `r84-rev11`，所以 pins 必须改成 `r84-rev11`。这**不会**让 G1.9 变红：G1.9 只遍历 `pins.frozen_files`（`check.py:1086-1104`），而 `checks/check-pins.json` **不在** `frozen_files` 里（19 项清单见 Q5 证据）。会红 G1.9 的是「改了 `frozen_files` 中的某个成员却不更新它的 pin」——尤其 `checks/check.py`、`criteria.json`、`legs/plan.txt`、`protocol.md`。因此判据不变的核心是：**`checks/check.py`、`checks/second_impl.py`、`thresholds.json`×2、`criteria.json`、`legs/plan.txt` 逐字节不变**；pins 作为每 epoch 的身份文件必须重写。

**A. 必须逐字节不变（硬核心，36 个路径）**：

| 路径 | rev10 sha256 | 说明 |
|---|---|---|
| `criteria.json` | `f0fa8cf8…` | 判据正文；rev11 不追加 revision |
| `thresholds.json` | `bf17e9a5…` | 40 阈值静态钉 |
| `checks/thresholds.json` | `bf17e9a5…` | 与上逐字节相同 |
| `checks/check.py` | `05c13936…` | checker；改一个字节就失去「判据未变」的最强证据 |
| `checks/second_impl.py` | `591ff644…` | 独立第二实现 |
| `checks/README.md` | `8a9b3dab…` | 描述的是未变的 rev10 checker，保留原文 |
| `r84-criteria-rev10.md` | `f7fdf3ef…` | delta + appendix C；`check.py:94` 的默认文件名 |
| `gate0.md` | `ca81f794…` | 描述的是被复用的 Gate 0-REAL 证据 |
| `adversarial.md` | `340ba037…` | 17 条负向控制，未改 |
| `legs/plan.txt` | `d8f35529…` | 84 腿 / 25000–25083；G1.9 逐字节钉 |
| `legs/_prior-epoch-r84-rev8/MANIFEST.sha256` | `f3d35c58…` | rev8 普查 |
| `legs/_prior-epoch-r84-rev9/MANIFEST.sha256` | `a94e580f…` | rev9 普查 |
| `gate0/real-bodies/manifest.json` | `7830c33e…` | 真实 body 证据；rev11 只做新鲜度复核，不覆盖 |
| `gate0/real-bodies/records/G0-R1..R6.json` | `1415abb7/80dbee12/704fa281/8b08cb2a/f04b5dac/45f03c61` | 6 个真实 body 记录 |
| `design/r84-rev10-criteria-design.md` | `179d6944…` | rev10 设计正文（历史） |
| `scripts/make_rev10_criteria.py` | `e6f3c3fd…` | 从 rev9 复现 criteria 的历史工具 |
| `legs/scripts/aggregate.py` | `f4ff2195…` | 驱动；建议加入 frozen_files（见 Q9-H-21） |
| `legs/scripts/arm_selfcheck.py` | `07720dff…` | 同上 |
| `legs/scripts/check_invariants.py` | `c5e9a4bb…` | 同上 |
| `legs/scripts/leglib.py` | `da4d8378…` | **不改**；`split()[0]` 保持与 checker 同语义，修复放在生产者与回环自检 |
| `legs/scripts/plan.py` | `d02bd655…` | 同上 |
| `legs/scripts/r84_campaign.py` | `4ddfd149…` | 同上；`:128-129` 的非空检查在裸 `absent` 下正确工作 |
| `legs/scripts/resource_check.py` | `af2f9f16…` | 同上 |
| `legs/scripts/run_campaign.sh` | `e7bfd291…` | 同上 |
| `legs/scripts/harness/issue28/__init__.py` | `e3b0c44…`（0 B） | 与源仓库逐字节 |
| `legs/scripts/harness/issue28/contract.py` | `1e9c0669…` | 同上 |
| `legs/scripts/harness/issue28/fixture.py` | `e67f5531…` | 同上 |
| `legs/scripts/harness/issue28/hrana.py` | `38a87200…` | 同上 |
| `legs/scripts/harness/issue28/report.py` | `773d06d1…` | 同上 |
| `legs/scripts/harness/issue28/run.py` | `499ad87f…` | 同上 |
| `legs/scripts/harness/issue28/runner.py` | `67a2a366…` | 同上 |
（`legs/LEDGER.jsonl` 是 append-only 证据，冻结时 0 字节；它不是 frozen file，见 Q9-H-20。）

**B. 必须改动（12 个路径）**：

| 路径 | 改什么 | 为什么 | 对 gate 的影响 |
|---|---|---|---|
| `checks/check-pins.json` | `revision: 10→11`；`epoch: r84-rev10→r84-rev11`；`freeze_identity_expected` 的 epoch/revision 同步；`criteria_version` 保持 `r84-v10`；新增 `criteria_revision:10`；`frozen_files` 增 18 项（16 个新驱动 + 新设计文档 + EPOCH 登记；`legs/plan.txt` 与 `legs/drivers.sha256` 已在原 19 项内），更新 protocol/README/H-decisions 的 hash；`criteria`/`thresholds`/`second_impl`/`r83_criteria`/`appendix_c`/`legacy_expectations`/`append_only_files` **逐字段不变** | G1.11 强制 epoch/revision 与 freeze 一致；pins 是每 epoch 的身份文件 | G1.9 会检查 37 个 `frozen_files`；pins 自身不在其中 |
| `freeze.json` | 全新身份（epoch/revision/criteria_version/criteria_revision/frozen_at/commits/supersedes/prior archives/merged_criteria/thresholds_lineage/checker.rev11_changes/gate0/reproduction） | 包身份 | G1.3/G1.5/G1.11/G6.16 |
| `freeze.txt` | 全新格式 v2：每个 `name=value` 行都是单 token；五戳字面量齐全；`freeze_tag_object=absent` **裸值** | 根因修复 | G6.13/G6.16 |
| `MANIFEST.sha256` | 新文件清单：覆盖 17 个驱动；移除 0 字节 `legs/LEDGER.jsonl` 行；新增 5 个新文件；更新表头 | 关闭 F-5（覆盖不全 + 0 字节行） | selfcheck S3/S12；G1.11 的 manifest sha |
| `protocol.md` | §2/§3 增加「rev11 沿用 25000–25083，25200–25299 无效」；§7 增加「五戳值必须单 token、`freeze_tag_object` 裸 `absent`」；§9 插入 V15、原 V15 改 V16 | 执行契约 + 新验证项 | 无 gate（文档），但被 G1.9 钉 |
| `H-decisions.md` | 新增 H-17（身份戳格式）、H-18（回环自检）、H-19（epoch 与 criteria revision 分离）、H-20（rev10 终止登记）、H-21（drivers 入门禁）；§3 说明继承 H-1…H-16 | 记录决策与代价 | 被 G1.9 钉 |
| `README.md` | 改为 rev11 入口；新增「rev11 与 rev10 的关系」；更新文件清单/复现命令/限制 | 人读入口 | 被 G1.9 钉 |
| `legs/drivers.sha256` | 重新计算 17 行；表头改 `revision 11`；`legrun.py` 行更新 | `legrun.py:321` 改了 epoch | selfcheck S1；被 G1.9 钉 |
| `legs/scripts/legrun.py` | 只改 `:321` `"epoch": "r84-rev10"` → `"epoch": leglib.frozen_field("epoch") or "r84-rev11"` | 腿证据必须携带本 epoch | 无 gate 读取 meta.epoch，但证据必须正确 |
| `scripts/selfcheck.py` | 新增 S11（身份回环）、S12（MANIFEST 覆盖集合）；S1–S10 保留 | 包级防护 | selfcheck 非门禁，但 V1 必跑 |
| `checks/fixtures/inject_rev10.py` | 只改 `:279` 默认 `--report` → `/private/tmp/r84-rev11-neg-report` | 关闭 F-1（默认覆盖冻结件） | 无 |
| `dry-run/{acceptance.json,checker.json,dataset-manifest.txt,negative-controls.json,negative-controls.md}` | 用 rev11 pins 重新生成 | V9 重放必须针对最终包 | 不在 pins；MANIFEST 覆盖 |

**C. 必须新增（5 个路径）**：

| 路径 | 内容 |
|---|---|
| `scripts/make_rev11_freeze.py` | rev10 生产者的 rev11 版：身份常量、格式 v2、生成时回环断言、MANIFEST 覆盖过滤、两段式 package/finalize 校验 |
| `scripts/verify_identity_roundtrip.py` | V15 的独立执行器：真实包五戳回环 + 合成腿 + 未改动 checker 的 G6.13/G6.16 正面断言 + 负向对照 |
| `checks/fixtures/make_campaign_rev11.py` | 干跑生成器：epoch/version/revision/prior archives 从 `checks/check-pins.json.freeze_identity_expected` 读取，不再硬编码 `r84-rev10` |
| `design/r84-rev11-identity-fix-design.md` | 本设计文档的逐字节副本（`.peri/plans` 原件 gitignored） |
| `EPOCH-TERMINATION-rev10.md` | rev10 纪元终止登记（Q11） |

**D. 从 rev11 拷贝中删除（5 个路径，rev10/ 里保留）**：

- `scripts/make_rev10_freeze.py`（被 `make_rev11_freeze.py` 取代）
- `checks/fixtures/make_campaign_rev10.py`（被 `make_campaign_rev11.py` 取代）
- `freeze.json`、`freeze.txt`、`MANIFEST.sha256`（rev10 的身份文件，必须在 content commit 前删除；由 rev11 生产者重写）

### 证据（命令 + 观测）

**E2.1 硬核心 sha256 核对**（`$D/rev10` 下）：

```bash
shasum -a 256 criteria.json thresholds.json checks/thresholds.json checks/check.py \
  checks/second_impl.py checks/check-pins.json checks/README.md r84-criteria-rev10.md \
  protocol.md gate0.md adversarial.md README.md H-decisions.md legs/plan.txt \
  legs/drivers.sha256 gate0/real-bodies/manifest.json \
  design/r84-rev10-criteria-design.md scripts/make_rev10_criteria.py
# 输出与 Q2-A 表的 sha256 逐项一致（已在本次探测中核对）
```

**E2.2 G1.9 只遍历 `frozen_files`**（`check.py:1086-1104`）：

```text
1090    bad, good = [], []
1091    for name, want in sorted((pins.get("frozen_files") or {}).items()):
1092        path = os.path.join(base_dir, name)
...
1102            good.append(name)
```

`checks/check-pins.json` 不在 `frozen_files` 的 19 项里；改它不会触发 G1.9。改 `checks/check.py` 会（它是 `frozen_files["checks/check.py"]`）。

**E2.3 `plan.txt` 的端口证据**：

```bash
awk -F'|' 'NR>2{print $6}' rev10/legs/plan.txt | sort -n | awk 'NR==1{min=$1}{max=$1}END{print min,max,NR}'
# 25000 25083 84
grep -n -w 'port' rev10/checks/check.py | wc -l        # 0
grep -n -E '25000|25083|25100' rev10/checks/check.py | wc -l   # 0
grep -n 'plan.txt' rev10/checks/check.py | wc -l        # 0
```

### 执行者要做的具体动作

```bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
D=/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
cd "$D"
cp -R rev10 rev11
rm -f rev11/freeze.json rev11/freeze.txt rev11/MANIFEST.sha256
rm -f rev11/scripts/make_rev10_freeze.py rev11/checks/fixtures/make_campaign_rev10.py
# 硬核心逐字节核对
for f in criteria.json thresholds.json checks/thresholds.json checks/check.py \
         checks/second_impl.py checks/README.md r84-criteria-rev10.md gate0.md \
         adversarial.md legs/plan.txt legs/_prior-epoch-r84-rev8/MANIFEST.sha256 \
         legs/_prior-epoch-r84-rev9/MANIFEST.sha256 gate0/real-bodies/manifest.json \
         design/r84-rev10-criteria-design.md scripts/make_rev10_criteria.py; do
  cmp -s "rev10/$f" "rev11/$f" || { echo "DRIFT $f"; exit 1; }
done
for f in legs/scripts/aggregate.py legs/scripts/arm_selfcheck.py legs/scripts/check_invariants.py \
         legs/scripts/leglib.py legs/scripts/plan.py legs/scripts/r84_campaign.py \
         legs/scripts/resource_check.py legs/scripts/run_campaign.sh; do
  cmp -s "rev10/$f" "rev11/$f" || { echo "DRIFT $f"; exit 1; }
done
for f in legs/scripts/harness/issue28/*.py; do
  cmp -s "rev10/$f" "rev11/$f" || { echo "DRIFT $f"; exit 1; }
done
```

验证点：上面所有 `cmp` 退出 0；`find rev11 -name __pycache__ -o -name '*.pyc'` 为空；`git status --porcelain -- rev11` 只出现预期文件。

---

## Q3 epoch 命名

### 结论

采用 **`rev11/` + `epoch=r84-rev11` + 包 `revision=11` + `criteria_version=r84-v10` + `criteria_revision=10`**。

- `epoch` 是测量纪元；`revision` 是包身份；`criteria_version`/`criteria_revision` 是判据文本版本（不变，仍为 10）。三者分离，写进 `freeze.json`、`checks/check-pins.json.freeze_identity_expected`、`H-decisions.md` H-19。
- **不**在 `criteria.json` 追加 `revision_11` 块。理由见下。
- `supersedes`：`revision=10`、`epoch=r84-rev10`、`criteria_sha256=f0fa8cf8…`（与 rev11 的 criteria 相同）、`freeze_txt_sha256=e97d5df6…`、`freeze_commit=e634bccf…`、`package_commit=ed9695f4…`、`finalize_commit=2d420fff…`、`measurement_legs=0`、`verdict="NO_VERDICT"`、`verdict_document="EPOCH-TERMINATION-rev10.md"`。
- `thresholds_lineage.superseded_criteria_identities` **不加入** `f0fa8cf8`。它是 thresholds.json 的前身列表（当前 recorded = `b0ba4820…`，即 rev9；`f0fa8cf8` 是 live，不是 predecessor）。rev10 的 criteria 记在 `supersedes.criteria_sha256`。
- prior-epoch census：`measurement_legs_at_freeze_prior_epochs=47` **不变**；`prior_epoch_archives` 仍是 rev8（35）+ rev9（12）。**不新增** `_prior-epoch-r84-rev10/MANIFEST.sha256`（rev10 贡献 0 腿；0 字节 manifest 会成为第二个 LEDGER 式陷阱；rev10 的终止记在 `supersedes` + `EPOCH-TERMINATION-rev10.md`）。
- `frozen_before_any_leg_of_epoch=true`；`frozen_before_any_r84_leg=false`（47 条历史腿存在）；`measurement_legs_at_freeze=0`。

### 证据（命令 + 观测）

**E3.1 `check.py` 只要求 `revision_10`，不要求 `revision_11`**：

```bash
grep -n 'revision_10' rev10/checks/check.py
# 872:            live_appendix = src.criteria.get("revision_10")
# 873:            appended_here = "revision_10" in seq
# 877:                seq["revision_10"] = live_appendix
# 883:                                 "; revision_10 appended after the replay" ...
# 3005:    extension = ((src.criteria.get("revision_10") or {}).get("extension_invariants") or {})
# 6294:    ext = (((src.criteria.get("revision_10") or {}).get("extension_invariants") or {})
grep -c 'revision_11' rev10/checks/check.py   # 0
```

**E3.2 selfcheck S10 要求最后一个顶层键是 `revision_10`**（`scripts/selfcheck.py:198-209`）：追加 `revision_11` 会让 S10 FAIL，除非改 selfcheck；而 `criteria.json` 一改，Q1 的「逐字节等于 rev10」证据消失。

**E3.3 G1.11 只比较 freeze 与 pins，不比较 criteria 内部 revision**（`check.py:1019-1027`）。

**E3.4 `criteria.json` 的 sha256 与 rev10 相同**：`f0fa8cf8…`；`checks/check-pins.json.criteria` 块可**逐字段不变**（包含 prefix 7263 行 / 424,455 B / `cf1eb46a…`）。

### 执行者要做的具体动作

1. `freeze.json` 顶层写：`"epoch": "r84-rev11"`、`"revision": 11`、`"criteria_revision": 10`、`"criteria_version": "r84-v10"`。
2. `checks/check-pins.json` 写：`"revision": 11`、`"epoch": "r84-rev11"`；`freeze_identity_expected` 同步；新增 `"criteria_revision": 10`（`check.py` 忽略未知键，S11/V15 会断言）。
3. `freeze.txt` 写 `epoch=r84-rev11`、`revision=11`、`criteria_revision=10`、`criteria_version=r84-v10`，各一行，单 token。
4. 不新增 `_prior-epoch-r84-rev10/`；不把 `f0fa8cf8` 放进 `thresholds_lineage.superseded_criteria_identities`。
5. 在 `H-decisions.md` H-19 与 `README.md` 写明「epoch ≠ criteria revision」。

---

## Q4 修复形式

### 结论

**唯一推荐：`freeze_tag_object=absent`（裸值）+ 冻结块格式 v2（每个 `name=value` 行都是单 token；注释只允许 `#` 行或 `key: value` 行）**。

不选 `absent （…）`（加一个 ASCII 空格）作为最终形式，尽管它在 `split()[0]` 下能得到 `absent`。理由：

1. **它只修一个实例，不修一类**。缺陷类是「值里出现全角/空格/注释，被 `split()[0]` 截断」。给 `freeze_tag_object` 加一个 ASCII 空格，只是让这一行恰好可解析；下一个把注释写回 `freeze_commit`、`criteria_sha256`、`protocol_sha256` 的人会再次踩坑。
2. **它依赖不可见字符**。`absent （` 与 `absent（` 在终端里几乎一样；编辑者删掉空格、复制 rev10 原文、或把全角空格当分隔符，都会静默回归。裸值没有这个自由度。
3. **它与「单 token 不变式」冲突**。rev11 要引入的生成时/包级/V15 三层断言要求「每个被 `_freeze_txt_fields` 解析的 `name=value` 行，`value.strip() == value.strip().split()[0]`」。`absent （…）` 的值含空格，直接违反该不变式；要么为它开例外（例外就是下一次回归的入口），要么不写注释。裸值让断言保持一条线。
4. 人类可读性不靠行内注释：注释移到 `#` 行（解析器显式跳过以 `#` 开头的行，`check.py:581`）或 `key: value` 行（无 `=`，解析器不认），以及 `H-decisions.md` H-17。

逐条评估：

| 形式 | `split()[0]` | `r84_campaign.py:128-129` 非空 | G6.13 `["absent"]` | 人类可读性 | 再次踩坑概率 |
|---|---|---|---|---|---|
| `freeze_tag_object=absent`（裸） | `absent` ✅ | 通过 ✅ | 通过 ✅ | 需看 H-17/相邻 `#` 行 | 极低（无注释可粘） |
| `freeze_tag_object=absent （rule_3c…）` | `absent` ✅ | 通过 ✅ | 通过 ✅ | 行内可读 ✅ | 中（删空格/全角空格即回归） |
| rev10 现状 `absent（rule_3c…）` | `absent（rule_3c` ❌ | 通过（非空）⚠️ | NOT_PROVEN ❌ | 高 | 已发生 |

### 证据（命令 + 观测）

```bash
grep -n 'freeze_tag_object' rev10/freeze.txt
# 34:freeze_tag_object=absent（rule_3c 允许；content/package 双提交见 H-decisions H-2）

PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import sys; sys.path.insert(0,'rev10/checks'); import check
f=check._freeze_txt_fields(open('rev10/freeze.txt',encoding='utf-8').read())
print(repr(f['freeze_tag_object']))"
# 'absent（rule_3c'

PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import sys; sys.path.insert(0,'rev10/legs/scripts'); import leglib
print(repr(leglib.frozen_field('freeze_tag_object')))
print(repr(leglib.frozen_identity()['freeze_tag_object']))"
# 'absent（rule_3c'
# 'absent（rule_3c'

git -C /private/tmp/r84-construction/wt cat-file -t 'absent（rule_3c'; echo "exit=$?"
# exit=128
```

`check.py:581` 明确跳过 `#` 行；`check.py:587` 与 `leglib.py:70` 都是 `value.strip().split()[0]`。`r84_campaign.py:128-129` 只判 `fields.get("freeze_tag_object") in (None, "")`——**它不会发现截断**，所以必须在生产者侧拦截。

### 执行者要做的具体动作

1. `freeze.txt` 的冻结块写成：

```text
freeze_tag_object=absent
# freeze_tag_object=absent：rule_3c 允许；content/package 双提交见 H-decisions H-2/H-17。
# 本文件所有 name=value 行的值都是单 token；注释不得写在同一行。
```

2. **`freeze.txt` v2 机器块模板（执行者照抄；`<...>` 由生产者现算）**：

```text
r84 判据冻结清单（epoch r84-rev11；criteria revision 10）
# 机器块：每个 name=value 行一个 token；注释只用 # 行或 key: value 行。
round=r84
epoch=r84-rev11
revision=11
criteria_revision=10
criteria_version=r84-v10
branch=round/r84-construction
base_commit=ea63e9f69ba07458cdf150b1dc1c967faf1c61de
candidate_commit=e5607b143ec2101628c7972a680a6362c9869965
candidate_parent=5f811433645010a352444c1101f255721a873c5e
supersedes_revision=10
supersedes_freeze_sha256=e97d5df6a843772116c497c518ca448b76c2f830383c77b80a90d6f2520edfa3
supersedes_freeze_commit=e634bccf94949e0f65b79f0e2639ee07bb92c03c
supersedes_package_commit=ed9695f4fc28f7824430f21f405dcbcb7bb852f7
supersedes_finalize_commit=2d420fffbd3121aeea980b38f370f69582d62fd5
supersedes_measurement_legs=0
# revision_reason: rev10 因 freeze_tag_object 被 split()[0] 截断为 `absent（rule_3c` 而无判决；rev11 只修身份仪器。
frozen_at_utc=<T>
freeze_commit=<C>
package_commit=<P 或 PENDING>
identity_model=content_commit+package_commit
freeze_tag_object=absent
criteria_sha256=<f0fa8cf8…>
criteria_commit=<C>
freeze_tree=<tree(C)>
protocol_sha256=<sha(protocol.md)>
frozen_before_any_leg_of_epoch=true
frozen_before_any_r84_leg=false
measurement_legs_at_freeze=0
measurement_legs_at_freeze_prior_epochs=47
campaign_legs=84
criteria_lines=7357
criteria_bytes=432839
criteria_prefix_lines=7263
criteria_prefix_bytes=424455
criteria_prefix_sha256=cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e
prior_epoch_manifest_rev8=legs/_prior-epoch-r84-rev8/MANIFEST.sha256
prior_epoch_manifest_rev8_sha256=f3d35c58af0ca962898bf0edcce98460c1e452cb406abdf236a2e72aec06ecdb
prior_epoch_manifest_rev8_legs=35
prior_epoch_manifest_rev9=legs/_prior-epoch-r84-rev9/MANIFEST.sha256
prior_epoch_manifest_rev9_sha256=a94e580f556f154e0f90c4bb50545099c6e64cbde7839544495de4679d7e6475
prior_epoch_manifest_rev9_legs=12
prior_epoch_manifest_rev9_incomplete=1
legs_LEDGER_rows_at_freeze=0
ledger_append_only=true
drivers_path=legs/drivers.sha256
drivers_sha256=<...>
drivers_lines=<...>
drivers_bytes=<...>
harness_path=legs/scripts/harness/issue28/
harness_identical=7/7
candidate_changed=false
gate0_real_bodies=PASS
gate0_cases=6
gate0_manifest_sha256=7830c33e3cf6bcbafb8861eba97587d79d7a9bfb87dab6990d1e18adb54e5370
gate0_dryrun=PASS
gate0_dryrun_verdict=PASS
gate0_dryrun_merge_allowed=true
gate0_dryrun_legs=84
gate0_dryrun_gates=6/6
gate0_dryrun_np_instrument=0
gate0_is_measurement_leg=false
revision_8_unchanged=true
revision_9_unchanged=true
revision_10_unchanged=true
revision_10_measurement_legs=0
revision_9_reuses_its_own_legs=false
revision_10_reuses_revision_9_legs=false
```

其后保留 rev10 的三段非解析区（`--- 内容文件 ---`、`--- 40 个阈值 ---`、`--- 驱动与二进制 ---`）：
它们要么 `name` 含空格、要么以 `#` 开头，`_freeze_txt_fields` 不会把它们解析成身份字段。

3. 生产者的 `render_freeze_txt` 在拼接后、写盘前调用 `assert_single_token_block(text)`（Q5）；失败即 `SystemExit(1)`。
4. 不在任何被解析的 `name=value` 行写行内注释；`title`/`kind`/`revision_reason`/`identity_model` 的说明改成 `#` 行或 `key: value` 行。

---

## Q5 缺陷类防护（修复一类问题，而不只是一个实例）

### 结论

设计一个**三层身份解析回环自检**。三层都不改任何被 `check-pins.frozen_files` 钉住的判据文件：

1. **生成时（生产者）**：`rev11/scripts/make_rev11_freeze.py` 在写 `freeze.txt` 之前，用与 checker **同一份** `_freeze_txt_fields` 解析刚渲染的文本，逐一断言五戳与生成时字面值相等；并断言每个 `name=value` 行都是单 token。
2. **包级（selfcheck）**：`rev11/scripts/selfcheck.py` 新增 **S11**（身份回环）与 **S12**（MANIFEST 覆盖集合）。S11 重新读盘上的 `freeze.txt`/`freeze.json`/`check-pins.json`/`MANIFEST.sha256`，重复生成时的断言；S12 断言 MANIFEST 行集合 == 盘上「应覆盖」集合。
3. **独立验证（V15）**：`rev11/scripts/verify_identity_roundtrip.py` 在**真实包**上用 `checks/check.py::_freeze_txt_fields` 与 `legs/scripts/leglib.py::frozen_identity()` 求值，产出合成腿并跑**未改动** checker，**正面断言 G6.13=PASS 且 G6.16=PASS**；再用一份坏副本复现 rev10 缺陷（G6.16=FAIL、G6.13≠PASS），证明该验证有牙。

**放置位置的影响分析（逐项）**：

| 方案 | 改哪些字节 | `MANIFEST.sha256` | `check-pins.json` | G1.9 | selfcheck S1–S10 | 结论 |
|---|---|---|---|---|---|---|
| 生产者内置断言 | 新文件 `scripts/make_rev11_freeze.py` | 新增 1 行 | 不加（非 frozen file） | 不变（不在 frozen_files） | 不变 | **采用** |
| selfcheck 新增 S11/S12 | `scripts/selfcheck.py` | 该行 hash 更新 | 不加 | 不变（selfcheck 不在 frozen_files） | S1–S10 保留，新增两项 | **采用** |
| 新文件 `verify_identity_roundtrip.py` | 新文件 | 新增 1 行 | 不加 | 不变 | 不变 | **采用** |
| 改 `checks/check.py` | 判据文件 | hash 更新 | 必须更新 `frozen_files["checks/check.py"]` | 若不同步更新 → **G1.9 FAIL**；同步更新则等于改 checker，破坏「判据未变」证据 | 可能变 | **排除** |
| 改 `checks/second_impl.py` / `thresholds.json` | 判据文件 | 同上 | 同上 | 同上 | 可能变 | **排除** |
| 只改 `checks/check-pins.json` | 身份文件 | 该行 hash 更新 | 自身 | **不会红**（pins 不在 `frozen_files`）；但必须同步 `freeze.json.identity.pins.sha256`，否则 **G1.11 FAIL** | S2 项数变 | **必须做**（epoch 强制） |
| 改 `checks/README.md` | 文档 | 该行 hash 更新 | 必须更新 `frozen_files["checks/README.md"]` | 不同步 → G1.9 FAIL；同步 → PASS | 项数不变 | 可不改；**保持逐字节不变**以缩小 diff |

**纠正一个常见误解**：不是「任何 `check-pins.json` 或 `checks/**` 变更都会让 G1.9 变红」。G1.9 只遍历 `pins.frozen_files`（`check.py:1086-1104`）；`check-pins.json` 自己不在其中，`checks/fixtures/**` 也不在。真正会红的是「改了 `frozen_files` 成员但不更新它的 pin」。因此 rev11 的硬约束是：**`checks/check.py` 与 `checks/second_impl.py` 一个字节都不改**；`checks/check-pins.json` 必须改（否则 G1.11 的 epoch 比较失败）。

### 证据（命令 + 观测）

**E5.1 解析器的截断类是普遍的**：对 rev10 `freeze.txt` 跑 checker 的解析器，37 个被解析的 `name=value` 行中有 18 个的 `token != 全值`：

```bash
cd "$D/rev10"
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import sys; sys.path.insert(0,'checks'); import check
text=open('freeze.txt',encoding='utf-8').read(); f=check._freeze_txt_fields(text)
for k,v in f.items():
    raw=next((s.partition('=')[2].strip() for s in text.splitlines()
              if s.strip().startswith(k) and '=' in s
              and s.strip().partition('=')[0].strip()==k), None)
    if raw is not None and raw.split()[0]!=raw:
        print('TRUNC %-42s %r' % (k, v))
"
# 输出包含：title / kind / revision_reason / identity_model /
# frozen_before_any_r84_leg / prior_epoch_manifest / legs_LEDGER_rows_at_freeze /
# criteria_prefix_lines / criteria_identity / drivers_sha256 / harness /
# candidate_changed / gate0_real_bodies / gate0_dryrun /
# revision_8_unchanged / revision_9_unchanged / revision_9_reuses_its_own_legs /
# freeze_tag_object
```

只有 `freeze_tag_object` 的截断值被当成戳消费；其余目前只是文档，但同一类缺陷。这正是「修一类」的理由。

**E5.2 `_freeze_txt_fields` 的跳过规则**（`check.py:578-588`）：以 `#` 开头的行跳过；`name` 含空格的行跳过；值取 `split()[0]`。因此格式 v2 可以用 `#` 注释、`key: value` 散文、单 token 机器行，三者互不冲突。

**E5.3 `leglib.py:70` 与 `check.py:587` 是同一语义**：

```text
leglib.py:70   return value.strip().split()[0] if value.strip() else None
check.py:587   fields.setdefault(name, value.strip().split()[0] if value.strip() else "")
```

两层解析必然一致；所以「用 checker 的解析器断言」等价于「用 leglib 的解析器断言」。

### 执行者要做的具体动作

#### Q5-A 生产者内置断言（`scripts/make_rev11_freeze.py`）

在 `render_freeze_txt()` 返回后、写盘前执行（伪代码即实现规格）：

```python
import re
sys.path.insert(0, os.path.join(ROOT, "checks"))
import check as checker

STAMP_NAMES = ("criteria_sha256", "criteria_commit", "freeze_tree",
               "protocol_sha256", "freeze_tag_object")

def assert_freeze_txt_v2(text, intended):
    # 1) 单 token：所有被解析的 name=value 行，值内不得有空白
    seen = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        name, _, value = s.partition("=")
        if " " in name.strip():
            continue                      # 文件清单/阈值表的 "path sha256=..." 行
        name = name.strip()
        assert name not in seen, "duplicate name=%s" % name
        seen[name] = value.strip()
        assert value.strip() == value.strip().split()[0], \
            "value of %s carries a comment/space: %r" % (name, value)
    # 2) 与 checker 的解析器逐名相等（同一份代码）
    fields = checker._freeze_txt_fields(text)
    assert set(fields) == set(seen), (set(fields) ^ set(seen))
    for name in STAMP_NAMES:
        assert name in fields, "missing stamp %s" % name
        assert fields[name] == intended[name], (name, fields[name], intended[name])
    assert fields["criteria_commit"] == fields["freeze_commit"] == intended["criteria_commit"]
    assert fields["freeze_tag_object"] == "absent"
    # 3) git 对象类型
    types = {"criteria_sha256": "blob", "protocol_sha256": "blob",
             "criteria_commit": "commit", "freeze_tree": "tree"}
    for name in ("criteria_sha256", "criteria_commit", "freeze_tree", "protocol_sha256"):
        value = intended[name]
        assert re.fullmatch(r"[0-9a-f]{40}", value), name
        rc, typ, _ = git("cat-file", "-t", value)
        assert rc == 0 and typ.strip() == types[name], (name, rc, typ)
    assert intended["freeze_tag_object"] == "absent"
```

`intended` 在 `stage_package` 里构造：

```python
intended = {
    "criteria_sha256": sha256(ROOT/"criteria.json"),
    "criteria_commit": args.content_commit,
    "freeze_tree": git("rev-parse", args.content_commit + "^{tree}")[1],
    "protocol_sha256": sha256(ROOT/"protocol.md"),
    "freeze_tag_object": "absent",
}
```

写盘后（`stage package`/`stage check`）再跑一次**生产函数的真实求值**：

```python
stamp = json.loads(subprocess.check_output(
    [sys.executable, "-B", "-c",
     "import json,leglib;print(json.dumps(leglib.frozen_identity()))"],
    cwd=os.path.join(ROOT, "legs", "scripts"), text=True,
    env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}))
for name in STAMP_NAMES:
    assert stamp[name] == intended[name], (name, stamp[name], intended[name])
```

这一步是「生成时回环」：`leglib` 走它自己的 `frozen_field`（`split()[0]`），与 checker 的解析器独立；两者都等于字面值才算通过。

#### Q5-B selfcheck S11/S12（`scripts/selfcheck.py`）

S11（身份回环，读盘）：

```python
# S11: freeze.txt / freeze.json / pins / MANIFEST 的身份回环
text = (root / "freeze.txt").read_text(encoding="utf-8")
fields = parse_freeze_txt_like_checker(text)          # 与 check.py:578-588 同语义
freeze = json.loads((root / "freeze.json").read_text(encoding="utf-8"))
pins = json.loads((root / "checks" / "check-pins.json").read_text(encoding="utf-8"))
intended = {
    "criteria_sha256": ident(root / "criteria.json")["sha256"],
    "criteria_commit": freeze["freeze_commit"],
    "freeze_tree": git(root, "rev-parse", freeze["freeze_commit"] + "^{tree}"),
    "protocol_sha256": ident(root / "protocol.md")["sha256"],
    "freeze_tag_object": "absent",
}
assert fields["criteria_commit"] == freeze["freeze_commit"] == intended["criteria_commit"]
assert fields["freeze_tree"] == intended["freeze_tree"]
assert fields["criteria_sha256"] == intended["criteria_sha256"]
assert fields["protocol_sha256"] == intended["protocol_sha256"]
assert fields["freeze_tag_object"] == freeze["identity_model"]["freeze_tag_object"] == "absent"
assert freeze["epoch"] == pins["freeze_identity_expected"]["epoch"]
assert freeze["revision"] == pins["freeze_identity_expected"]["revision"]
assert freeze["criteria_version"] == pins["freeze_identity_expected"]["criteria_version"]
assert freeze["criteria_revision"] == json.loads((root/"criteria.json").read_text())["revision_10"]["revision"]
assert freeze["identity"]["pins"]["sha256"] == ident(root/"checks"/"check-pins.json")["sha256"]
assert freeze["identity"]["manifest"]["sha256"] == ident(root/"MANIFEST.sha256")["sha256"]
# 每个被解析行单 token、无重复
for name, value in parsed_raw.items():
    assert value == value.split()[0]
```

S12（MANIFEST 覆盖集合）：

```python
# S12: MANIFEST 行集合 == 盘上应覆盖集合
listed = {row.path for row in manifest_rows}
expected = set()
for rel in walk(root):
    if rel in ("MANIFEST.sha256", "freeze.json"):
        continue
    if rel.startswith("legs/") and not (
            rel in ("legs/plan.txt", "legs/drivers.sha256")
            or rel.startswith("legs/scripts/")
            or rel.startswith("legs/_prior-epoch-")):
        continue                                  # 腿证据、LEDGER、closing 产物
    if rel.endswith(".pyc") or "__pycache__" in rel:
        continue
    expected.add(rel)
assert listed == expected, (sorted(listed - expected)[:5], sorted(expected - listed)[:5])
```

S1–S10 不改；S10 仍检查 `criteria.json` 最后一个顶层键是 `revision_10`（rev11 不追加，继续 PASS）。

#### Q5-C V15 独立执行器（`scripts/verify_identity_roundtrip.py`）

见 Q6；它复用同一组断言，但用**真实包**与**未改动 checker**，并额外做合成腿与负向对照。

#### Q5-D 明确排除

- 不把断言写进 `checks/check.py`（改判据文件 → G1.9 或「判据未变」证据破裂）。
- 不把断言写进 `checks/check-pins.json`（它是数据，不能执行；且它必须因 epoch 改变，不能承担「防回归」职责）。
- 不把断言写进 `checks/thresholds.json`（静态阈值钉）。
- 不改 `leglib.py` 的 `split()[0]`（保持与 checker 同语义；修复在生产者/验证层）。如果未来要改 leglib，必须是另一个 epoch 的显式决定，不能夹在 rev11 里。

---

## Q6 新 V 项（闭合 V_COVERAGE_GAP）

### 结论

新增 **V15「真实包身份回环」**，放在「新独立验证」阶段（V1–V15），原 campaign 后的 V15 顺延为 **V16**。V15 必须：

1. 在**真实 `rev11/` 包**（不是 fixture）上求值 `leglib.frozen_identity()` 与 `check._freeze_txt_fields(freeze.txt)`，断言五戳两两相等，且每个值 `absent` 或可被 `git cat-file -t` 解析为预期类型。
2. 用冻结生产者代码路径（`leglib.frozen_identity()`）产出至少 1 条合成腿，跑**未改动** checker，**正面断言 `G6.13=PASS` 且 `G6.16=PASS`**（不是只断言「不红」）。
3. 断言 `freeze.json` 的 `identity_model.freeze_tag_object` 与 `freeze.txt` 的 `freeze_tag_object` 一致（rev10 的隐患：文本 `absent（rule_3c` vs JSON `absent`）；并断言 `freeze_commit`、`merged_criteria.sha256`、`identity.pins.sha256`、`identity.manifest.sha256` 与活文件一致。
4. 附带**负向对照**：在 `/private/tmp` 的副本里把 `freeze_tag_object=absent` 改回 rev10 的 `absent（rule_3c…`，重新用 `leglib.frozen_identity()` 生成腿戳，跑同一未改动 checker，断言 `G6.16=FAIL` 且 `G6.13!=PASS`。这证明 V15 能捕获 rev10 的真实缺陷。

**为什么这是加严而不是放宽**：

- 它新增的是**正面 PASS 断言**（G6.13/G6.16），rev10 的 V9/V14 只看「整体 VERDICT」与结构，从未在真实包上要求这两门正面 PASS。
- 它新增了 `freeze.json` 与 `freeze.txt` 的**跨表示一致性**断言；rev10 两者不一致（JSON `absent` vs 文本 `absent（rule_3c`）却无人发现。
- 它不删除、不弱化任何现有门、阈值、样本量、统计口径、NP 映射、`void/fail` 条件或 `expected` 值；判决映射保持 `check.py:4816-4833` 原样。
- 它把「驱动脚本未入门禁」（F-3）也一并收紧：`frozen_files` 新增 16 个驱动（`plan.txt`/`drivers.sha256` 已在原 19 项内；H-21），G1.9 从 19 项变 37 项，是**更多**文件被逐字节钉住。

### 证据（命令 + 观测）

**E6.1 rev10 的 V 覆盖缺口**：

```bash
grep -n 'freeze_tag_object' rev10/checks/fixtures/make_campaign_rev10.py
# 369:    stamp = {
# 374:        "freeze_tag_object": "absent",      # 硬编码
grep -n 'frozen_identity' rev10/checks/fixtures/make_campaign_rev10.py
# （无输出：干跑从不调用 leglib.frozen_identity）
grep -n 'measurement_legs_at_freeze' rev10/freeze.json
# 13:  "measurement_legs_at_freeze": 0,
```

干跑身份帧由 fixture 自己合成（`identity/freeze.txt` 里 `freeze_tag_object=absent` 裸值），所以 V1–V14 全部漏掉「真实 freeze.txt → leglib 解析」这条路径。

**E6.2 未改动 checker 在合成腿上的现状**：rev10 的 `dry-run/checker.json` 确实有 `G6.13 PASS` 与 `G6.16 PASS`（`dry-run/checker.json:297`、`:302`），但那是 fixture 的干净 `absent`，不是真实 `freeze.txt`。这正是缺口：**门是好的，输入是假的**。

**E6.3 rev10 的真实包若直接跑**：用 rev10 的生产者代码路径产出 1 条合成腿（stamp 来自 `leglib.frozen_identity()` 读真实 `freeze.txt`），跑未改动 checker → `G6.16 FAIL` → 判决映射 `NOT_PROVEN(NP-VOID)`、`MERGE_ALLOWED:false`；`git cat-file -t 'absent（rule_3c'` exit 128。独立重放已证实。

### 执行者要做的具体动作

#### Q6-A `protocol.md §9` 的精确插入文本

现有 §9（`rev10/protocol.md:100-122`）开头是：

```text
## 9. 验证顺序（给新独立 verifier）

**固定顺序：新冻结 → 新独立验证（V1–V14）→ 全新 84 腿 → campaign 独立验证（V15）。**
```

替换为：

```text
## 9. 验证顺序（给新独立 verifier）

**固定顺序：新冻结 → 新独立验证（V1–V15）→ 全新 84 腿 → campaign 独立验证（V16）。**
```

在 V14 行之后、campaign 段之前插入：

```markdown
| V15 | **真实包身份回环**：在 `rev11/` 真实包（不是 fixture）上求值 `legs/scripts/leglib.py::frozen_identity()` 与 `checks/check.py::_freeze_txt_fields(freeze.txt)`；五戳（`criteria_sha256`、`criteria_commit`、`freeze_tree`、`protocol_sha256`、`freeze_tag_object`）两两相等，各自 `absent` 或可被 `git cat-file -t` 解析为预期类型（blob/commit/tree）；断言 `freeze.json.identity_model.freeze_tag_object == freeze.txt` 的 `freeze_tag_object`，且 `freeze_commit`/`merged_criteria.sha256`/`identity.pins.sha256`/`identity.manifest.sha256` 与活文件一致；用冻结生产者代码路径产出至少 1 条合成腿，跑**未改动** checker | `G6.13=PASS` **且** `G6.16=PASS`（正面断言，不是"不红"）；五戳逐字段相等；`freeze.json` 与 `freeze.txt` 0 mismatch；负向对照（把 `freeze_tag_object` 改回 `absent（rule_3c…`）使 `G6.16=FAIL`、`G6.13≠PASS` |
```

把 §9 末尾的：

```text
campaign 结束后再做 V15：84 腿证据完整性、`GATES`/`VERDICT`/`MERGE_ALLOWED`、LEDGER 84 行、
G6.17 前缀重放、`perf-results.json` 与判据 schema 一致。
```

改为：

```text
campaign 结束后再做 V16：84 腿证据完整性、`GATES`/`VERDICT`/`MERGE_ALLOWED`、LEDGER 84 行、
G6.17 前缀重放、`perf-results.json` 与判据 schema 一致。
```

并在 §7「五戳的正本/副本」追加：

```markdown
- **格式约束（rev11）**：`freeze.txt` 中每个被解析的 `name=value` 行，值必须是**单 token**
  （无空格、无行内注释）；`freeze_tag_object` 必须写成裸 `absent`。注释只能放在以 `#` 开头的行
  或 `key: value` 行。违反者由生成时断言、selfcheck S11、V15 三层拦截（H-17）。
```

#### Q6-B `H-decisions.md` 的精确插入文本

在 `H-decisions.md` 的 `## 1. rev10 自身的裁决` 之后新增一节（编号接着 H-16）：

```markdown
## 1b. rev11 自身的裁决（身份戳修复）

### H-17（身份戳格式：裸值 + 单 token 冻结块）

根因：rev10 的 `freeze.txt` 第 34 行把说明写在值后（`freeze_tag_object=absent（rule_3c…`，
`absent` 与全角 `（` 之间没有 ASCII 空格）；`leglib.py:70` 与 `check.py:587` 都用
`value.strip().split()[0]`，得到 `absent（rule_3c`；G6.13 把它当 tag sha 做 `git cat-file -t`，
G6.16 在 `check.py:3578-3581` 做同样的事，失败 → FAIL → `NOT_PROVEN(NP-VOID)`。
**裁决**：`freeze.txt` 的冻结块改为「每个 `name=value` 行单 token」；`freeze_tag_object` 写裸
`absent`；说明移到 `#` 行、`key: value` 行与本节。**代价**：冻结清单的行内可读性下降；换来的是
`split()[0]` 这一整类截断在格式层不可能发生。**为什么不选 `absent （…）`（加 ASCII 空格）**：
它只让这一行恰好可解析，保留「删掉空格就回归」的路径，且违反单 token 不变式；见 Q4。

### H-18（三层身份回环自检）

**裁决**：生成时（`make_rev11_freeze.py`）+ 包级（`selfcheck.py` S11/S12）+ 独立验证（V15）
三层都要求「五戳字面值 == 解析值 == 活文件/git 值」。V15 必须在真实包上正面断言
`G6.13=PASS` 且 `G6.16=PASS`，并用坏副本复现 rev10 缺陷作为负向对照。**代价**：冻结流程多两次
解析与一次合成腿；**收益**：rev10 的 V 覆盖缺口（fixture 硬编码 `absent`，从不调用
`leglib.frozen_identity()`）被永久闭合。

### H-19（epoch 与 criteria revision 分离）

rev11 是**身份/仪器修订**，不是判据修订。**裁决**：`epoch=r84-rev11`、包 `revision=11`、
`criteria_version=r84-v10`、`criteria_revision=10`；`criteria.json` **逐字节等于 rev10**
（`f0fa8cf8…`），**不追加** `revision_11`。`check.py` 只依赖 `revision_10`（appendix C 重放与
G5.9），从不比较 criteria 内部 revision 与 freeze epoch；S10 仍要求最后一个顶层键是
`revision_10`。**代价**：revision_10 块里的 epoch 文本是历史记录，读者需结合本文件与 README
理解「epoch 11 / criteria 10」。**收益**：`cmp rev10/criteria.json rev11/criteria.json` 为空，
这是「零判据放宽」的最强证据。

### H-20（rev10 纪元终止、无判决）

rev10 的 0 条测量腿、冻结包与复验证据全部保留，不删、不改、不回溯。rev10 **无判决**；
终止原因与复现证据登记在 `EPOCH-TERMINATION-rev10.md`。**裁决**：不新增
`_prior-epoch-r84-rev10/MANIFEST.sha256`（0 腿的 0 字节 manifest 会成为第二个 LEDGER 式陷阱）；
rev10 记在 `freeze.json.supersedes`（含 `finalize_commit=2d420fff…`、`measurement_legs=0`、
`verdict="NO_VERDICT"`）。prior-epoch census 仍为 47（rev8 35 + rev9 12）。

### H-21（drivers 入门禁，关闭 F-3/F-5）

rev10 的 `frozen_files` 只钉 `legs/drivers.sha256`，驱动脚本本身不在 `frozen_files`、
也不在 `MANIFEST`；独立验证已实测「改 `leglib.py` 后 checker 仍 PASS」。**裁决**：rev11 把
驱动覆盖补齐——`legs/plan.txt` 与 `legs/drivers.sha256` 已在原 19 项，新增 16 个
（`legs/scripts/*.py`、`run_campaign.sh`、7 个 harness 模块）加入 `frozen_files`；并把
`MANIFEST` 的覆盖过滤改为包含 `legs/scripts/**`；`legs/LEDGER.jsonl` 从
`MANIFEST` 移除（由 `append_only_files` + G1.12 + G6.17 承担）。G1.9 从 19 项变 37 项。
**代价**：campaign 期间任何驱动改动都会让 G1.9 FAIL（这是正确行为）；**收益**：事后可证明
「跑的是冻结的那份驱动」。这是收紧，不是放宽。
```

并在 `## 3. 与 rev9 的 H-1…H-15 的关系` 之后追加：

```markdown
## 3b. 与 rev10 的 H-1…H-16 的关系

rev10 的 H-1…H-16 **全部继承、逐条不变**：content/package 双提交（H-2）、五戳双位置（H-3）、
LEDGER append-only（H-4）、cursor 前提更正（H-5）、protobuf 遍历（H-7）、无 tag（H-9）、
端口保留段（H-11）等。rev11 只新增 H-17…H-21，其中 H-17 是 H-9 的实现修正（裸 `absent`），
H-21 是 H-4 的补强（驱动入门禁），不改变任何阈值/样本量/统计/腿序语义。
```

#### Q6-C V15 执行器的精确流程（`scripts/verify_identity_roundtrip.py`）

```text
输入：--root rev11 --repo <WT> --r83-root /private/tmp/r83-construction/wt
      --scratch /private/tmp/r84-rev11-v15 --json-out /private/tmp/r84-rev11-v15/v15.json

1) 读 rev11/freeze.txt、freeze.json、checks/check-pins.json、MANIFEST.sha256。
2) sys.path.insert(0, rev11/checks); import check; fields = check._freeze_txt_fields(text)。
3) subprocess 在 rev11/legs/scripts 下跑 `import leglib; json.dumps(leglib.frozen_identity())`，
   得 stamp。
4) 断言 stamp 与 fields 的五个戳逐字段相等；criteria_commit == freeze_commit。
5) 断言每个非 absent 值 `git -C <WT> cat-file -t` 退出 0，类型分别为
   criteria_sha256=blob、protocol_sha256=blob、criteria_commit=commit、freeze_tree=tree。
6) 断言 freeze.json：identity_model.freeze_tag_object == "absent"；freeze_commit == fields；
   merged_criteria.sha256 == sha256(criteria.json)；identity.pins.sha256 == sha256(check-pins.json)；
   identity.manifest.sha256 == sha256(MANIFEST.sha256)；epoch/revision/criteria_version 与 pins 相等。
7) 复制一份可写的 clone 到 scratch（`git clone --shared --no-checkout <WT> <scratch>/repo`，
   `git -C <scratch>/repo checkout <finalize_commit>`；只写 /private/tmp）：
   - 在 clone 的 rev11/legs/ 下创建 `v15-identity-probe/`，按 `legrun.py:685-727` 的字段写
     `leg.txt` 与 `meta.json`（stamp 用步骤 3 的返回值；scenario/protocol/arm/round/leg_index
     取一个合法组合；`raw.jsonl` 写一行合法 timed 记录：
     `{"phase":"timed","status":200,"outcome":"ok","duration_ms":1.0,"response_bytes":300,
       "request_entries":2,"response_execute_entries":1,"response_close_entries":1,
       "response_error_entries":0}`，避免原始解析报错）。
   - 跑 `<scratch>/repo/rev11/checks/check.py --legs <scratch>/repo/rev11/legs
     --criteria <scratch>/repo/rev11/criteria.json --r83-root <r83>
     --json-out <scratch>/v15-checker.json --quiet`。
   - 解析 JSON，断言 G6.6/G6.12/G6.13/G6.16 四条 status 均为 "PASS"**（正面断言）。
8) 负向对照：`cp -R <scratch>/repo <scratch>/repo-bad`；把 repo-bad 的 rev11/freeze.txt 的
   `freeze_tag_object=absent` 改成 `freeze_tag_object=absent（rule_3c`（无 ASCII 空格）；
   用 repo-bad 的 leglib 重新生成腿戳并重写 leg.txt/meta.json；跑同一未改动 checker；
   断言 G6.16.status == "FAIL" 且 G6.13.status != "PASS"。
9) 输出 JSON：五戳、git 类型、json/text 一致性、g613/g616、negative_control。
```

注意：步骤 7 的 clone 只写 `/private/tmp`；不得用 `git worktree add`（会写源仓库的 `.git/worktrees`），不得在真实 `rev11/legs/` 下留任何文件。

---

## Q7 三段提交编排

### 结论

沿用 rev10 的 **content → package → finalize** 三段，并保持两个不变量：

```text
git diff --name-only <content>..<package>   == 恰好 3 路径
git diff --name-only <package>..<finalize>  == 恰好 3 路径
# 三条路径永远是 rev11/{MANIFEST.sha256, freeze.json, freeze.txt}
```

`freeze.json` 含自身 package commit 的不动点，沿用 rev10 的做法：**MANIFEST 排除 `freeze.json` 与自身**；package 阶段把 `package_commit` 写成 `PENDING`；finalize 阶段回写真实 package commit 并重算 MANIFEST/freeze.txt。最终权威字节是 finalize 提交（它的 sha 只能记在提交消息与 `rev11-run/verify/commits.txt` 里）。

**设计文档与证据归档的位置**：

- 本设计文档：`.peri/plans/` 原件被 `.gitignore` 的 `.peri/` 忽略；执行者把它**逐字节复制**到 `rev11/design/r84-rev11-identity-fix-design.md`，**放进 content commit**。理由：rev10 的 `design/r84-rev10-criteria-design.md` 就是被 pin 的内容文件；放进 content commit 不影响 3 路径不变量（它只让 content commit 多一个文件）。若放在 package/finalize 之间，会立刻变成第 4 条路径 → 违反不变量；**禁止**。
- 复验证据：放在 `$D/rev11-run/verify/`（包外），在 finalize **之后**单独提交（`docs(r84-rev11)：归档…`）。它只触及 `rev11-run/`，不进入 content..package 或 package..finalize 的任何 diff；若把它塞进 rev11 包内，会改变 MANIFEST/pins，并使 content..package 不再是 3 路径。
- 每次 campaign 腿的 `r84-leg:` 提交发生在 finalize/证据之后；每个提交只追加一行 `rev11/legs/LEDGER.jsonl`（protocol §7）。它们不在同一个 diff 区间内，不影响不变量。

### 证据（命令 + 观测）

**E7.1 rev10 的两段 diff**：

```bash
git -C /private/tmp/r84-construction/wt diff --name-only e634bccf..ed9695f4
# .../rev10/MANIFEST.sha256
# .../rev10/freeze.json
# .../rev10/freeze.txt
git -C /private/tmp/r84-construction/wt diff --name-only ed9695f4..2d420fff
# 同上 3 条
```

**E7.2 package 树里的 `package_commit` 占位**（rev10 独立验证 §3.5）：`git cat-file -p ed9695f4:…/freeze.json` 有两处 `"PENDING"`；finalize 才写回 `ed9695f4`。

**E7.3 `MANIFEST` 排除 `freeze.json` 与自身**：`rev10/MANIFEST.sha256:2-4` 明确写「covers every frozen file except MANIFEST.sha256 itself and freeze.json ... freeze.json records this file's sha256, so it cannot be one of its own rows」。rev11 沿用，并把 `legs/LEDGER.jsonl` 也移出（Q9-H-20）。

### 执行者要做的具体动作

#### 步骤 0：预检（只读）

```bash
cd /private/tmp/r84-construction/wt
git rev-parse HEAD                       # 必须是 1dd9c089...
git status --porcelain -- "$D/rev10"     # 0 行
git status --porcelain -- "$D/rev10-run" # 0 行
git tag | grep -i r84 | wc -l            # 0
test ! -e "$D/rev11"                     # rev11 不存在
```

#### 步骤 1：构造 content（全部在 rev11 内）

1. `cp -R rev10 rev11`；删除 rev10 的三个身份文件与两个被取代的脚本（Q2-D）。
2. 按 Q2/Q4/Q5/Q6 修改/新增文件。
3. 重新生成 `legs/drivers.sha256`（17 行）：

```bash
cd "$D/rev11/legs"
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'
import hashlib, pathlib
root = pathlib.Path(".")
files = ["plan.txt"] + ["scripts/" + n for n in (
    "aggregate.py","arm_selfcheck.py","check_invariants.py","leglib.py","legrun.py",
    "plan.py","r84_campaign.py","resource_check.py","run_campaign.sh")] + [
    "scripts/harness/issue28/" + n for n in (
    "__init__.py","contract.py","fixture.py","hrana.py","report.py","run.py","runner.py")]
lines = ["# r84 revision 11 driver + harness manifest",
         "# every file the campaign actually executes, plus the one-shot scripts",
         "# verify with rev11/scripts/selfcheck.py, or recompute sha256 of each listed path",
         "# legs/LEDGER.jsonl is append-only evidence, not a driver; see check-pins.json",
         "# append_only_files",
         ""]
for rel in files:
    payload = (root/rel).read_bytes()
    lines.append("%s  %s  lines=%d bytes=%d" % (
        hashlib.sha256(payload).hexdigest(), rel,
        len(payload.decode("utf-8","surrogateescape").splitlines()), len(payload)))
(root/"drivers.sha256").write_text("\n".join(lines) + "\n")
PY
```

验证：`PYTHONDONTWRITEBYTECODE=1 python3 -B ../scripts/selfcheck.py --skip-manifest` 的 S1 为 17/17。

4. 写 `EPOCH-TERMINATION-rev10.md`（Q11）。
5. 把本设计文档复制到 `design/r84-rev11-identity-fix-design.md`，`cmp` 原件。
6. 断言行数/字节：`criteria.json` 7,357/432,839、`check.py` 6,763/340,168、`plan.txt` 86/3,663。

#### 步骤 2：stage pins（写 `check-pins.json`）

```bash
cd "$D/rev11"
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_rev11_freeze.py --stage pins \
  --prefix-lines 7263 --prefix-bytes 424455 \
  --prefix-sha256 cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e
```

预期：`pins written: 37 frozen files, 1 append-only`；`grep -c '"epoch": "r84-rev11"' checks/check-pins.json` = 2（顶层 + `freeze_identity_expected`）。

#### 步骤 3：Gate 0-REAL 新鲜度复核（不覆盖冻结件）

```bash
cd "$D/rev11"
mkdir -p /private/tmp/r84-rev11-gate0
lsof -nP -iTCP:25000-25083 -sTCP:LISTEN   # 必须为空
lsof -nP -iTCP:25100-25109 -sTCP:LISTEN   # 必须为空
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/gate0_real_bodies.py \
  --out /private/tmp/r84-rev11-gate0/real-bodies --port 25100
```

然后与冻结的 `gate0/real-bodies/manifest.json` 做语义比较（Q8-V11）；**不要**写回 `rev11/gate0/`。

#### 步骤 4：干跑（生成到 /private/tmp，再复制 5 个产物进包）

```bash
cd "$D/rev11"
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/make_campaign_rev11.py \
  /private/tmp/r84-rev11-dryrun --force
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py \
  --legs /private/tmp/r84-rev11-dryrun/legs --criteria criteria.json \
  --r83-root /private/tmp/r83-construction/wt \
  --freeze /private/tmp/r84-rev11-dryrun/identity/freeze.json \
  --freeze-txt /private/tmp/r84-rev11-dryrun/identity/freeze.txt \
  --json-out /private/tmp/r84-rev11-dryrun/checker.json
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/dryrun_accept.py \
  /private/tmp/r84-rev11-dryrun/checker.json
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/inject_rev10.py \
  /private/tmp/r84-rev11-dryrun \
  --out /private/tmp/r84-rev11-neg --report /private/tmp/r84-rev11-neg-report
```

预期：`84 legs, 458 files`；`VERDICT: PASS`、`MERGE_ALLOWED: true`、6/6 gates、`G6.13 PASS`、`G6.16 PASS`；`DRYRUN-ACCEPT PASS`；`NEGATIVE-CONTROLS 17/17`。然后把 `acceptance.json`、`checker.json`、`dataset-manifest.txt`、`negative-controls.json`、`negative-controls.md` 复制进 `rev11/dry-run/`（按 rev10 的文件名）。**不要**让 `inject_rev10.py` 的默认 `--report` 指向包内（F-1）。

#### 步骤 5：时间戳与 content commit

```bash
cd "$D/rev11"
# 先从 dry-run/checker.json 的 G6.4 读出 dryrun_frozen_at；从 gate0/real-bodies/manifest.json 读 captured_at
DRYRUN_AT=$(PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import json,re
d=json.load(open('dry-run/checker.json')); 
ev=[i['evidence'] for i in d['static']+d['data'] if i['id']=='G6.4'][0]
m=re.search(r'freeze \((\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\)',ev); print(m.group(1))")
GATE0_AT=$(PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import json;print(json.load(open('gate0/real-bodies/manifest.json'))['captured_at_utc'])")
# frozen_at 必须晚于两者，且早于 content commit
FROZEN_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)
# ISO-8601 UTC Z 字符串可直接按字典序比较
if [[ "$GATE0_AT" > "$DRYRUN_AT" || "$DRYRUN_AT" > "$FROZEN_AT" ]]; then
  echo "time order violated: gate0=$GATE0_AT dryrun=$DRYRUN_AT frozen=$FROZEN_AT"; exit 1
fi
mkdir -p "$D/rev11-run/verify"
printf '%s\n' "$FROZEN_AT" > "$D/rev11-run/verify/frozen_at.txt"
printf '%s\n%s\n' "$DRYRUN_AT" "$GATE0_AT" >> "$D/rev11-run/verify/frozen_at.txt"
cd /private/tmp/r84-construction/wt
REL=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev11
git add "$D/rev11"
git status --porcelain -- "$D/rev11" | grep -E '__pycache__|\.pyc' && exit 1 || true
git commit -m "fix(r84-rev11)：修复 freeze.txt 身份戳截断并新增真实包身份回环（V15）"
C=$(git rev-parse HEAD)
printf 'content=%s\n' "$C" > "$D/rev11-run/verify/commits.txt"
# 断言 frozen_at <= content commit committer time
test "$(date -u -j -f '%Y-%m-%dT%H:%M:%SZ' "$FROZEN_AT" +%s)" -le "$(git log -1 --format=%ct "$C")" || exit 1
git show --name-only --format='' "$C" | grep -v "^$REL/" && exit 1 || true
```

后续每一步都从 `$D/rev11-run/verify/{frozen_at.txt,commits.txt}` 读回 `FROZEN_AT`/`C`/`PKG`/`FIN`，不要依赖上一个 shell 的变量。

验证：content commit 只含 `rev11/` 下的路径；`freeze.json`/`freeze.txt`/`MANIFEST.sha256` 不在其中。

#### 步骤 6：package commit（两段式 MANIFEST 不动点）

```bash
cd "$D/rev11"
Z=$(printf '0%.0s' {1..64})
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_rev11_freeze.py --stage package \
  --content-commit "$C" --package-commit PENDING --frozen-at "$FROZEN_AT" --manifest-sha256 "$Z"
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_rev11_freeze.py --stage manifest
M1=$(shasum -a 256 MANIFEST.sha256 | cut -d' ' -f1)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_rev11_freeze.py --stage package \
  --content-commit "$C" --package-commit PENDING --frozen-at "$FROZEN_AT" --manifest-sha256 "$M1"
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_rev11_freeze.py --stage manifest
M2=$(shasum -a 256 MANIFEST.sha256 | cut -d' ' -f1)
test "$M1" = "$M2" || { echo "manifest not stable"; exit 1; }
# 只提交三个身份文件
cd /private/tmp/r84-construction/wt
git add "$D/rev11/MANIFEST.sha256" "$D/rev11/freeze.json" "$D/rev11/freeze.txt"
git diff --cached --name-only | wc -l   # 必须 3
git commit -m "docs(r84-rev11)：冻结身份（content=${C:0:8}，package 占位）"
PKG=$(git rev-parse HEAD)
test "$(git diff --name-only "$C".."$PKG" | wc -l)" -eq 3
```

#### 步骤 7：finalize commit（回写 package commit）

```bash
cd "$D/rev11"
Z=$(printf '0%.0s' {1..64})
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_rev11_freeze.py --stage package \
  --content-commit "$C" --package-commit "$PKG" --frozen-at "$FROZEN_AT" --manifest-sha256 "$Z"
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_rev11_freeze.py --stage manifest
M3=$(shasum -a 256 MANIFEST.sha256 | cut -d' ' -f1)
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_rev11_freeze.py --stage package \
  --content-commit "$C" --package-commit "$PKG" --frozen-at "$FROZEN_AT" --manifest-sha256 "$M3"
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_rev11_freeze.py --stage manifest
M4=$(shasum -a 256 MANIFEST.sha256 | cut -d' ' -f1)
test "$M3" = "$M4" || { echo "manifest not stable"; exit 1; }
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/make_rev11_freeze.py --stage check
cd /private/tmp/r84-construction/wt
git add "$D/rev11/MANIFEST.sha256" "$D/rev11/freeze.json" "$D/rev11/freeze.txt"
git diff --cached --name-only | wc -l   # 必须 3
git commit -m "docs(r84-rev11)：回写 package_commit=${PKG:0:8} 并重算身份（finalize）"
FIN=$(git rev-parse HEAD)
test "$(git diff --name-only "$PKG".."$FIN" | wc -l)" -eq 3
printf 'content=%s\npackage=%s\nfinalize=%s\n' "$C" "$PKG" "$FIN" > "$D/rev11-run/verify/commits.txt"
```

验证：`stage check` 输出 `SELFCHECK PASS`；两次 diff 都是 3 路径；`freeze.json.package_commit == PKG`；`freeze.json.identity.manifest.sha256 == M4`；`freeze.json.identity.pins.sha256 == shasum checks/check-pins.json`。

#### 步骤 8：V1–V15 与证据归档

见 Q8。证据归档提交在 finalize 之后：

```bash
cd /private/tmp/r84-construction/wt
git add "$D/rev11-run"
git commit -m "docs(r84-rev11)：归档 rev11 冻结包独立复验结论与身份回环证据"
```

#### 步骤 9：campaign

`python3 -B legs/scripts/r84_campaign.py`（逐腿 `r84-leg:` 提交）→ `--closing`（`r84-campaign:` 提交）。端口按 Q10 的 25000–25083。

### 提交信息汇总（中文全角冒号）

| 提交 | 信息 |
|---|---|
| content | `fix(r84-rev11)：修复 freeze.txt 身份戳截断并新增真实包身份回环（V15）` |
| package | `docs(r84-rev11)：冻结身份（content=<C8>，package 占位）` |
| finalize | `docs(r84-rev11)：回写 package_commit=<PKG8> 并重算身份（finalize）` |
| evidence | `docs(r84-rev11)：归档 rev11 冻结包独立复验结论与身份回环证据` |

**文档准确性修正**：rev10 的 `freeze.json.checker.rev10_changes` 写的是
`--mutation-matrix-rev10 (20 mutations)`，但实际矩阵是 **28** 条（`M01…M26 + M02b + M05b`）。
rev11 的 `freeze.json.checker.rev11_changes` 必须写 `--mutation-matrix-rev10 (28 mutations)`，
并新增 `mutation_matrix_cases: 28`；不要复制旧数字。
| 每条腿 | `r84-leg: leg_id=... scenario=... arm=... round=... index=... criteria_sha16=... freeze=<C40>`（`r84_campaign.py` 生成，rule_8 校验） |
| closing | `r84-campaign: criteria_sha16=... freeze=<C40> legs=84` |

---

## Q8 重新验证矩阵

### 结论

rev11 的验证分三组：

- **A 组（必须现场重跑，不能复用 rev10 结论）**：任何读取 `freeze.txt`/`freeze.json`/`MANIFEST.sha256`/`check-pins.json` 的项——V1、V9、V14、V15、selfcheck S1–S12、checker 全部模式（banner 会读 pins）、负向控制、干跑重放。
- **B 组（必须重跑命令，但输入可复用）**：V2–V8、V10–V13。输入是未变的真实 body、rev9 证据、冻结 delta；命令必须针对 rev11 包重新执行并留新日志。
- **C 组（不可复用其结论）**：rev10 的 `checker.json`、`verdict.txt`、`selfcheck.log`、`MANIFEST.sha256`、`dry-run/*` 一律不能作为 rev11 的证据；只能作为对照/期望值。

### 证据（命令 + 观测）

rev10 的验证配方在 `$D/rev10-run/verify/report.md`（V1–V14 逐项命令）与 `$D/rev10/README.md:44-71`。rev11 必须**逐条重跑**；以下给出可直接执行的命令（`cd "$D/rev11"`，`export PYTHONDONTWRITEBYTECODE=1`）。

| 项 | 命令（真实、从 rev10 记录抄写/等价替换路径） | 期望 | 产物 | 复用 |
|---|---|---|---|---|
| 预检 | `git -C /private/tmp/r84-construction/wt status --porcelain -- "$D/rev10" "$D/rev10-run"` | 0 行 | — | 不可复用 |
| V1 身份/pins | 见下方 V1 命令块 | 0 mismatch；S1 17/17、S2 37、S3 全部、S4 prefix `cf1eb46a`、S5 `d8f35529`、S6 `bf17e9a5`、S7 47、S8 7/7、S9 0 B、S10 `revision_10`、S11/S12 PASS | `rev11-run/verify/v1.log` | 不可复用 |
| V2 缺陷 A | `PYTHONPATH=../rev9/legs/scripts python3 -B -c 'from harness.issue28 import runner as R9; ... R9.count_pipeline_entries(b1)'` 与 rev11 三实现 | 旧 `(0,0,0,0)`、新 `(2,1,1,0,2)` | `v2.log` | 输入可复用 |
| V3 A′ 删除检测 | `PYTHONPATH=checks python3 -B -c 'import check; check.entry_accounting_verdict(rec, exp, key)'`（`rec` 来自 G0-R1 删一条 execute） | G5.8 FAIL | `v3.log` | 输入可复用 |
| V4 缺陷 B | `PYTHONPATH=legs/scripts python3 -B - <<'EOF'`（10,000 随机例，旧字典谓词 vs 新属性谓词；见 report.md:140-158） | 0 差异、0 异常 | `v4.log` | 可复用生成器 |
| V5 缺陷 C | `python3 -B -c '...performance.preregistration_v84.rule_3a_leg_stamp...'` + `python3 -B checks/fixtures/inject_rev10.py /private/tmp/r84-rev11-dryrun --out /private/tmp/r84-rev11-neg --report /private/tmp/r84-rev11-neg-report` | N05/N06/N07 全 FAIL | `v5.log` | 不可复用 |
| V6 缺陷 D | `python3 -B checks/check.py --legs /private/tmp/r84-rev11-dryrun/legs --criteria criteria.json --r83-root /private/tmp/r83-construction/wt --freeze /private/tmp/r84-rev11-dryrun/identity/freeze.json --freeze-txt /private/tmp/r84-rev11-dryrun/identity/freeze.txt`；空 LEDGER → G1.12/G6.17 PASS；append 1 行 → PASS；改写第 3 行 → G6.17 FAIL | 通过 | `v6.log` | 需新 dry-run |
| V7 缺陷 E/F | 真实 40 B body 三实现；`PYTHONPATH=legs/scripts python3 -B -c '...driver/checker/oracle...'` | `(2,1,1,0,2)`、`["field-8-fixed64"]` | `v7.log` | 输入可复用 |
| V8 缺陷 G | 解码 G0-R6 的 head/tail；`PYTHONPATH=checks python3 -B -c 'import check; check._mask_occurrence_problems(rec, None)'` | steps/rows 正确；删帧后 G5.7 FAIL | `v8.log` | 输入可复用 |
| V9 干跑重放 | 见步骤 4 的四条命令 + `inject_rev10.py` | `PASS / MERGE_ALLOWED / 84 legs / 6 gates / NP-INSTRUMENT 0 / 17/17` | `rev11-run/verify/dryrun/` | 不可复用 |
| V10 无放松 | `cmp ../rev10/criteria.json criteria.json`；`cmp ../rev10/checks/check.py checks/check.py`；`cmp ../rev10/thresholds.json thresholds.json`；`cmp ../rev10/checks/second_impl.py checks/second_impl.py`；`cmp ../rev10/legs/plan.txt legs/plan.txt`；以及 `check-pins` 的 JSON 指针 diff（只允许 `revision`/`epoch`/`criteria_revision`/`frozen_files` 的 3 个文档 hash + 18 个新项） | 全部 cmp 为空；0 处阈值/样本量/统计/腿序/void/fail/NP/expected 放宽 | `v10.log` | 不可复用（但靠字节同一性） |
| V11 Gate 0 | 步骤 3 的新鲜度运行 + 比较 `status/case_ids/entry_counts/expected_counts/masked_sha256/mask_span_keys/mismatches/binaries.*.sha256` | 6 例语义字段全等；两段端口前后为空；`launcher_stop clean` | `v11.log`、`gate0-fresh/` | 不可复用（新鲜度） |
| V12 rev9 处置 | `PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'`（按 `_prior-epoch-r84-rev9/MANIFEST.sha256` 逐行核 sha/bytes；见 report.md:427-455） | 13 个目录/12 完整 + 1 incomplete 全等；rev11/legs 无测量腿 | `v12.log` | 只读 rev9 可复用 |
| V13 harness | `for f in legs/scripts/harness/issue28/*.py; do cmp "$f" "/private/tmp/r84-construction/wt/scripts/perf-reliability/issue28/$(basename $f)"; done` | 7/7 相同 | `v13.log` | 源仓库可复用 |
| V14 时序/提交 | `git diff --name-only $C..$PKG`；`$PKG..$FIN`；`git log --format='%h %ci %s' $C~1..$FIN`；`find rev11/legs -maxdepth 1 -mindepth 1 -type d | grep -v _prior-epoch` | 两个 diff 均 3 路径；`gate0_at <= dryrun_at <= frozen_at <= C.committer_time`；无腿目录 | `v14.log` | 不可复用 |
| V15 身份回环 | `PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/verify_identity_roundtrip.py --root . --repo /private/tmp/r84-construction/wt --r83-root /private/tmp/r83-construction/wt --scratch /private/tmp/r84-rev11-v15 --json-out /private/tmp/r84-rev11-v15/v15.json` | 五戳全等；`G6.13=PASS`、`G6.16=PASS`；负向对照 `G6.16=FAIL`、`G6.13≠PASS` | `rev11-run/verify/v15/` | 不可复用 |
| selfcheck | `PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/selfcheck.py` | `SELFCHECK PASS (12/12)`（S1–S12） | `selfcheck.log` | 不可复用 |
| self-test | `PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --self-test --quiet --r83-root /private/tmp/r83-construction/wt` | 37 PASS（T1–T35 + T2b + T14b）、`VERDICT: PASS` | `selftest.log` | 必须重跑 |
| crosscheck | `PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --crosscheck --r83-root /private/tmp/r83-construction/wt --quiet` | X1/X2/X3/X5/X6/X5b/X7/X7b/X4 全 PASS、`VERDICT: PASS` | `crosscheck.log` | 必须重跑 |
| self-check-mutation | `PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --self-check-mutation --quiet` | M1–M10 全 PASS（9 阈值 + A03 根突变） | `self-check-mutation.log` | 必须重跑 |
| threshold-liveness | `PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --threshold-liveness --quiet` | 39 PASS、无 `NO FLIP`、`VERDICT: PASS` | `threshold-liveness.log` | 必须重跑 |
| mutation matrix | `PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --mutation-matrix-rev10 --quiet` | `MUTATION-MATRIX-REV10: 28 case(s), 0 mismatch(es)`、`VERDICT: PASS` | `mutation-matrix.log` | 必须重跑 |
| legacy R83 | `PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --legacy-r83 --r83-root /private/tmp/r83-construction/wt --quiet` | 13 PASS；`GATES: concurrency_x1=FAIL non_inferiority_latency_B1=NOT_PROVEN soak=FAIL`；`VERDICT: FAIL`（预期） | `legacy-r83.log` | 必须重跑 |
| 负向控制 | `PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/inject_rev10.py /private/tmp/r84-rev11-dryrun --out /private/tmp/r84-rev11-neg --report /private/tmp/r84-rev11-neg-report` | `NEGATIVE-CONTROLS 17/17`；N01–N17 全 `satisfied: true` | `negative-controls.log` | 不可复用 |
| DRIVERS | `PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/selfcheck.py` S1 + 逐行重算 | 17/17 | `drivers.log` | 不可复用 |
| V16 campaign | 84 腿后：`PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --legs legs --criteria criteria.json --r83-root /private/tmp/r83-construction/wt --json-out /private/tmp/r84-rev11-campaign.json` | `VERDICT`/`MERGE_ALLOWED`、84 腿、LEDGER 84 行、G6.17 PASS、`perf-results.json` schema | `rev11-run/verify/campaign/` | 新测量 |

**V1 命令块**（抄自 `rev10-run/verify/report.md:43-96`，路径换成 rev11）：

```bash
cd "$D/rev11"
grep -vE '^\s*(#|$)' MANIFEST.sha256 | while read -r sha lines bytes path; do
  actual_sha=$(shasum -a 256 "$path" | cut -d' ' -f1)
  actual_bytes=$(stat -f%z "$path"); actual_lines=$(wc -l < "$path" | tr -d ' ')
  [ "$sha" = "$actual_sha" ] && [ "$bytes" = "$actual_bytes" ] && [ "$lines" = "$actual_lines" ] \
    && echo "OK   $path" || echo "MISMATCH $path"
done | sort | uniq -c
head -n 7263 criteria.json | shasum -a 256
diff <(head -n 7263 criteria.json) ../rev9/criteria.json
sed -n '2420,2463p' ../rev9/criteria.json | shasum -a 256
sed -n '2420,2463p' criteria.json | shasum -a 256
shasum -a 256 legs/plan.txt ../rev9/legs/plan.txt
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/selfcheck.py
```

预期：MANIFEST 行全部 `OK`；prefix `cf1eb46a…`；`diff` 只有最后一行 `}` 的差异；40 阈值行 sha `3a14982a…` 两侧相同；`plan.txt` `d8f35529…` 两侧相同；`SELFCHECK PASS (12/12)`。

**V10 的 JSON 指针 diff**（新增的、只读命令）：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'
import json
a=json.load(open('../rev10/checks/check-pins.json')); b=json.load(open('checks/check-pins.json'))
def walk(x,y,path=""):
    if type(x)!=type(y): print("TYPE",path); return
    if isinstance(x,dict):
        for k in sorted(set(x)|set(y)):
            walk(x.get(k),y.get(k),path+"/"+k)
    elif isinstance(x,list):
        if x!=y: print("LIST",path)
    elif x!=y:
        print("DIFF",path)
walk(a,b)
PY
# 允许出现的 DIFF 只有：/revision、/epoch、/freeze_identity_expected/{epoch,revision}、
# /freeze_identity_expected/criteria_revision（新增）、/frozen_files/{protocol.md,README.md,H-decisions.md}
# 以及新增的 19 个 frozen_files 路径。其余（criteria/thresholds/second_impl/r83_criteria/
# appendix_c/legacy_expectations/append_only_files）必须 0 DIFF。
```

### 执行者要做的具体动作

1. 按上表逐项执行，每项把 stdout/stderr 落到 `$D/rev11-run/verify/<name>.log`。
2. 任何一项 FAIL：停止，不 commit、不跑 campaign；在 `rev11-run/verify/blockers.md` 记录命令与首行错误。
3. 全部 PASS 后生成 `rev11-run/verify/MANIFEST.sha256`（605 行级别的逐文件 sha），再提交证据。
4. **不要**把 rev10 的 `checker.json`/`verdict.txt`/`selfcheck.log` 复制进 rev11 证据目录当结果；只能作为对照输入。

---

## Q9 风险登记

### 结论

rev11 的失败面分四类：**身份/时序**（容易在冻结后才发现）、**覆盖/钉法**（F-5 类）、**外部依赖**（r83 worktree、二进制）、**执行环境**（`__pycache__`、未跟踪腿目录、端口）。下面每项给触发条件、影响、缓解命令与验收点。

### 证据（每项的触发证据与缓解命令见下表）

| # | 风险 | 触发条件 | 影响 | 缓解（可执行） | 验收点 |
|---|---|---|---|---|---|
| R1 | `frozen_at_utc` 漂移/顺序错（F-8） | 先定时间戳、后跑 Gate 0/干跑；或 package/finalize 两次传不同 `--frozen-at` | G6.4/rule_5 假通过或包内时间倒序；rev10 已出现干跑 08:30:45 > frozen 08:29:07 | 先跑 Gate 0 与干跑；`FROZEN_AT=$(date -u …)` 取在两者之后、content commit 之前；生产者 `stage_package` 若已有 `freeze.json` 则强制 `--frozen-at` 等于旧值；`stage_check` 断言 `gate0_at <= dryrun_at <= frozen_at <= C.committer_time` | V14 打印四个时间且不等式成立 |
| R2 | MANIFEST 覆盖不全（F-5） | 沿用 rev10 的过滤：跳过 `legs/scripts/**`；保留 0 字节 LEDGER 行 | 15 个驱动只靠 selfcheck S1，不被 G1.9 钉；campaign 后 S3 必红 | rev11 生产者把 `legs/scripts/**`、`legs/_prior-epoch-*/**` 纳入 MANIFEST；移除 `legs/LEDGER.jsonl` 行；selfcheck S12 做集合相等 | S1 17/17、S3 行全部匹配、S12 PASS；`grep -c 'legs/LEDGER.jsonl' MANIFEST.sha256` = 0 |
| R3 | `check-pins.r83_criteria` 指向仓库外 `/private/tmp/r83-construction/wt` | `/private/tmp` 被清理/换机 | G1.4/G1.6/`--legacy-r83` 变 `NP-INSTRUMENT`；合入通道关闭（fail-closed） | 冻结前断言 r83 文件存在且 `sha256/lines/bytes` = `9e88918e/6319/356075`；在 `freeze.json.inputs.r83_criteria` 记录绝对路径 + sha；README 明写「离线重放需要外部 r83 worktree」；**不 vendor**（356 KB，且会改变 G1.4 的 glob 语义） | V1/V9 中 G1.4 PASS；`ls -l` 与 `shasum` 记录进 `v1.log` |
| R4 | 干跑 170/458 行含时间戳，无法逐字节复现 | 试图 `diff -r` 冻结干跑与重放 | 误判「干跑不可复现」 | 只做**结构复现**：断言 458 条路径集合相同、99 条 check 全 PASS、6 gates、`G6.13/G6.16 PASS`、`NP-INSTRUMENT` result 0；逐字节只对 `dataset-manifest.txt` 之外的文件做「存在 + 路径」比较 | V9 的 `STRUCTURAL-REPLAY PASS`；差异仅 `leg.txt/meta.json/LEDGER/perf-results` 的时间/commit 字段 |
| R5 | 打包干跑身份冻结时刻晚于 `frozen_at_utc`（F-8 的 rev10 实例） | 干跑在冻结时间之后重跑 | protocol §4「干跑必须在冻结前完成」被违反 | 与 R1 同一时序；生产者从 `dry-run/checker.json` 的 G6.4 evidence 解析 `freeze (...)`，断言 `<= frozen_at` | `stage check` 与 V14 打印该不等式 |
| R6 | `__pycache__`/`.pyc` 污染 | 未加 `-B` 或未设 `PYTHONDONTWRITEBYTECODE=1` | 未跟踪文件被 `git add -A` 带进 content commit；MANIFEST 覆盖集合不一致 | 全程 `PYTHONDONTWRITEBYTECODE=1 python3 -B`；`find rev11 -name '__pycache__' -o -name '*.pyc'` 必须为空；`git add rev11` 后 `git status --porcelain -- rev11 | grep -E '__pycache__|\.pyc'` 必须 0 行；生产者 walk 跳过 `.pyc`/`__pycache__` | 提交前两条断言 |
| R7 | `check-pins` 的 epoch/revision 与 freeze 不一致（G1.11） | 只改 freeze、不改 pins；或只改 pins 的顶层、不改 `freeze_identity_expected` | G1.11 FAIL → `NP-VOID` | 生产者从同一组常量同时写 freeze 与 pins；`stage_check` 逐字段比较；S11 再比较 | `stage check` PASS；V1 的 G1.11 PASS |
| R8 | `freeze.txt` 再次出现行内注释/截断 | 手改 `freeze_tag_object=absent（…）`；或把说明写回 `freeze_commit` 行 | G6.13/G6.16 FAIL（rev10 重演） | 格式 v2 + 生产者断言 + S11 + V15 四层；`freeze.txt` 用 `#` 行放说明 | V15 的负向对照证明「写回 `absent（rule_3c` → G6.16 FAIL」 |
| R9 | content commit 误带未跟踪的 rev8/rev9 腿目录 | 用 `git add -A` 或 `git commit -a` | content commit 含 `$D/legs/`、`$D/rev9/legs/` 的 48 个未跟踪目录；包树被污染；3 路径不变量仍成立但证据混乱 | 只用 `git add "$D/rev11"`；提交后 `git show --name-only --format='' "$C" | grep -v "^$D/rev11/"` 必须为空 | 该命令 0 行 |
| R10 | `freeze.json` 与 `MANIFEST` 的不动点 | 未做两段式；`--manifest-sha256` 用了旧值 | `stage check` 报 manifest sha 不一致；G1.11 FAIL | 严格按 Q7 步骤 6/7 的 P0–P3/F0–F3；两次 `stage manifest` 的 sha 必须相等 | `SELFCHECK PASS`；`freeze.identity.manifest.sha256 == shasum MANIFEST.sha256` |
| R11 | V15/V16 编号冲突 | 只在 §9 插入 V15，未把原 V15 改 V16 | 验证顺序歧义；verifier 可能跳过 campaign 验证 | 按 Q6-A 同时改标题行与末尾句；`grep -n 'V15\\|V16' protocol.md` 只剩一处 V15（身份回环）与一处 V16（campaign） | `grep -c 'V15'` = 2（表格行 + 标题行）；`grep -c 'V16'` = 2 |
| R12 | `check.py:94` 的 `DEFAULT_DELTA` 文件名被改 | 把 `r84-criteria-rev10.md` 重命名为 `r84-criteria-rev11.md` | checker 启动即报 delta 缺失；G1.6/G1.10 全崩 | 保留 `r84-criteria-rev10.md` 文件名与字节；`cmp rev10/r84-criteria-rev10.md rev11/r84-criteria-rev10.md` | cmp 为空；`grep -n 'r84-criteria-rev10.md' checks/check.py` = 1 |
| R13 | `legs/LEDGER.jsonl` 冻结时非 0 字节 | 干跑/脚本误写包内 ledger | S9 FAIL；G1.12 的 baseline 仍 0 但包证据被污染 | 所有干跑/负向控制只写 `/private/tmp`；冻结前 `wc -c rev11/legs/LEDGER.jsonl` = 0；`stage check` 断言 | `wc -c` = 0；S9 PASS |
| R14 | Gate 0 manifest 非确定性（`captured_at`/`elapsed`/`run_dir`） | 试图重跑后逐字节覆盖 `gate0/real-bodies/**` | MANIFEST/pins 变化，且丢失 rev10 原始证据 | **不覆盖**；新鲜度运行写 `/private/tmp/r84-rev11-gate0`；只比较语义字段（status/case_ids/entry_counts/expected_counts/masked_sha256/mask_span_keys/mismatches/binaries.*.sha256） | V11 的 `GATE0-SEMANTIC PASS` |
| R15 | 外部二进制缺失/漂移 | `/private/tmp/r84-stageA-exec/bin/*` 被清理或替换 | Gate 0 无法重跑；campaign 的 `leglib` 预检 `binary sha mismatch` | 冻结前断言四个二进制存在且 sha = `a51b5725/b6952052/1330e399/22f32d09`；记录在 `freeze.json.gate0.real_bodies.binaries`；缺失则停止，不替换 | `shasum` 四行匹配；leglib 预检通过 |
| R16 | 宿主/端口冲突 | 25000–25083 或 25100–25109 被占用 | protocol §2/§3 预检失败；如果擅自换段则证据不合规 | 开跑前 `lsof -nP -iTCP:25000-25083 -sTCP:LISTEN` 与 `25100-25109` 两段必须为空；被占用则停止并报告，**不改 plan.txt** | 两段 `lsof` 无输出 |
| R17 | macOS 工具差异 | 用 GNU `timeout`/`grep -P`/`/tmp` 直写 | 命令失败或写错目录 | 用 `/private/tmp`；用 `grep -E`；不使用 `timeout`；`python3 -B` | 脚本 review |
| R18 | 时钟/时区 | `date` 本地时区；`git log %ci` 是本地时区 | 时间不等式误判 | 统一用 `date -u +%Y-%m-%dT%H:%M:%SZ` 与 `git log --format=%ct`（epoch 秒）比较 | V14 打印 UTC 与 epoch 秒 |
| R19 | 分支/远端状态变化 | 执行期间有人在 `round/r84-construction` 上提交；或 `main` 从 `ea63e9f6` 移动 | content/package/finalize 的父提交与 diff 假设失效；`base_commit` 说明失真 | 冻结前记录 `git rev-parse HEAD`、`git rev-parse main`、`git status --porcelain`；如 HEAD 变化，重新开始 content 构造（不 amend）；`main` 若移动，保持 `base_commit=ea63e9f6`（判据基准不变），但在 `freeze.json.drivers.source.main_checkout_untouched` 记录实测 main 与「base 仍是 ea63e9f6」的说明 | `commits.txt` 记录 C/P/F 与父提交；`git rev-parse main` 记录进 `v14.log` |
| R20 | tag 被误建 | 有人为 rev11 建 tag | 违反「41 个既有 tag，不增删」；G6.13 的 `absent` 语义被改变 | **不建 tag**；冻结后 `git tag | wc -l` 仍 41；`git tag | grep -i r84` 仍 0 | 两条命令 |

### 执行者要做的具体动作

1. 把上表复制成 `rev11-run/verify/risk-checklist.md`，每完成一项打勾并贴命令输出。
2. R1/R5/R10/R19 是冻结前必须闭合的；任何一项未闭合，不进入 content commit。
3. R2/R6/R9/R13 在 content commit 前检查；R7/R8/R11/R12 在 package/finalize 前检查；R14/R15/R16 在 Gate 0/campaign 前检查。

---

## Q10 campaign 端口裁定输入

### 结论

**续跑必须遵循冻结 `protocol.md` 的 25000–25083；25200–25299 不可用。**

两个维度分开说：

1. **gate 维度**：checker 对端口 **0 引用**——`grep -n -w 'port' checks/check.py` = 0，`grep -n -E '25000|25083|25100' checks/check.py` = 0，`grep -n 'plan.txt' checks/check.py` = 0。端口不进入任何 G 门；唯一约束是 `legs/plan.txt` 被 `check-pins.frozen_files` 逐字节钉住（G1.9）。所以「用 25200–25299 跑、不改 plan.txt」**不会**被 checker 直接抓到（leg.txt 的 `port:` 字段没有与 plan.txt 的数值比较），但它会让证据与冻结协议不一致。
2. **协议文本维度**：`protocol.md §2` 明确「每条腿一个端口，`legs/plan.txt` 已写死（25000–25083）。**不得**改端口或复用同一端口跑两条腿」；§3 把 25000–25083 列为 84 条测量腿专用、25084–25099 为 rev8/rev9 Gate 0 证据、25100–25109 为 Gate 0-REAL、24600–24671 禁用。用 25200–25299 违反 §2，即使 gate 不响，也属于**不合规证据**，verifier 可以据此判 NOT_PROVEN。
3. **改 plan.txt 的代价**：会立刻 G1.9 FAIL（负向控制 N15 已证明：`plan.txt` 端口改一个字符 → `G1.9 FAIL`，`NOT_PROVEN(NP-VOID)`），并让 `freeze_commit`/`freeze_tree` 的整条身份链失效。**没有**「只改端口、不改判据」的合法路径；要换段只能新开 epoch 并重新冻结 plan.txt。

因此：**此前给 campaign 任务书的 25200–25299 是错误输入，执行者应忽略它**，按 `rev11/legs/plan.txt` 的 25000–25083 逐腿取端口。若 25000–25083 被占用，正确动作是停止并报告（预检失败），不是换段。

### 证据（命令 + 观测）

```bash
cd "$D/rev10"
grep -n -w 'port' checks/check.py | wc -l                    # 0
grep -n -E '25000|25083|25084|25100' checks/check.py | wc -l # 0
grep -n 'plan.txt' checks/check.py | wc -l                   # 0
awk -F'|' 'NR>2{print $6}' legs/plan.txt | sort -n | awk 'NR==1{min=$1}{max=$1}END{print min,max,NR}'
# 25000 25083 84
grep -n -A4 '"legs/plan.txt"' checks/check-pins.json
# 131:    "legs/plan.txt": {
# 132-      "sha256": "d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1",
# 133-      "lines": 86,
# 134-      "bytes": 3663
sed -n '17,34p' protocol.md
```

负向控制 N15 的实测（`rev10-run/verify/negative-controls.log`）：

```text
N15  plan.txt port edited    G1.9  FAIL  ... ['legs/plan.txt: 04a6c5a94ea10b6b/86/3663 != pin d8f35529361e361b/86/3663']
```

### 执行者要做的具体动作

1. 在 `protocol.md §2` 增加一句（rev11 明确化）：

```markdown
- rev11 沿用本表：84 条测量腿固定 `25000–25083`（`legs/plan.txt`，G1.9 逐字节钉住）。
  任何「用 25200–25299 跑」的指令都与本协议冲突，以本文件与 `plan.txt` 为准；端口被占用时
  停止并报告，不得改 `plan.txt`、不得换段。
```

2. campaign 前执行两段 `lsof`：

```bash
lsof -nP -iTCP:25000-25083 -sTCP:LISTEN
lsof -nP -iTCP:25100-25109 -sTCP:LISTEN
```

两段都必须为空；否则停止。
3. `r84_campaign.py` 只从 `plan.txt` 读端口，执行者不得传自定义 `--port`（`legrun.py` 允许单腿 `--port`，但 campaign 的 `r84_campaign.py` 传的是 `plan_row["port"]`；单腿调试也不得在 `rev11/legs/` 下落证据）。

---

## Q11 与 rev10 的关系登记

### 结论

在不删改任何 rev10/rev9 证据的前提下，用**新增文件**登记「rev10 纪元因仪器缺陷终止、无判决」。rev10 的 0 条测量腿、冻结包、复验证据、`round-r84-verdict.md`、`round-r84-rev9-verdict.md`、`deviations.md` 全部保持原字节。

**必须新增的登记文件**：

| 路径 | 位置 | 内容要点 |
|---|---|---|
| `$D/rev11/EPOCH-TERMINATION-rev10.md` | rev11 包内（content commit，pinned） | ① rev10 终止、**无判决**、0 测量腿；② 根因链（`make_rev10_freeze.py:458` → `leglib.py:70`/`check.py:587` → `check.py:3497-3516`/`3528-3594` → `check.py:4816-4833`）；③ 复现命令与观测（`absent（rule_3c`、`git cat-file -t` exit 128、合成腿 `NOT_PROVEN(NP-VOID)`）；④ rev10 关键 sha256 清单；⑤ 未改动声明（rev10/rev10-run/rev9/rev9-run/deviations 的 sha 由 `rev11-run/verify/rev10-tree.sha256` 证明）；⑥ 无 tag、41 个既有 tag 不变；⑦ 授权范围（不回溯改判、不删除证据、不把 rev10 当 rev11 的起点） |
| `$D/rev11-run/verify/rev10-tree.sha256` | 包外证据 | 对 `rev10/`、`rev10-run/`、`rev9/`、`rev9-run/`、`deviations.md` 全树逐文件 sha256（`find ... -type f -print0 | sort -z | xargs -0 shasum -a 256`），在 rev11 工作开始前与结束后各生成一次，`diff` 必须为空 |
| `$D/rev11-run/verify/rev10-defect-repro.md` + `rev10-defect-repro/` | 包外证据 | 独立复现的完整命令与输出：解析值、`git cat-file -t`、合成腿 checker JSON（G6.13/G6.16 状态、`NOT_PROVEN(NP-VOID)`、`MERGE_ALLOWED:false`）；与 V15 的负向对照共享同一份逻辑 |
| `$D/rev11-run/verify/commits.txt` | 包外证据 | `content=<C>`、`package=<PKG>`、`finalize=<FIN>`、父提交、两个 3 路径 diff 的输出；补上 rev10 的 `package_commit` 只指向 PENDING 树的歧义 |
| `$D/rev11/README.md` 的「rev11 与 rev10 的关系」节 | 包内（pinned） | 指向 `EPOCH-TERMINATION-rev10.md`；写明 rev10 无判决、0 腿、证据零改动；rev11 不继承 rev10 的任何腿数据 |

**禁止的动作（硬约束）**：

1. 不修改 `$D/rev10/`、`$D/rev10-run/`、`$D/rev9/`、`$D/rev9-run/`、`$D/deviations.md`、`round-r84-verdict.md`、`round-r84-rev9-verdict.md` 的任何字节。
2. 不删除、不移动、不压缩任何证据；不清理 `/private/tmp/r84-*` 中的 rev10 证据（除非已复制进 `rev11-run/` 并核对 sha）。
3. 不改 rev10 的 `criteria.json`/`thresholds.json`/`checks/**`/`freeze.*`/`MANIFEST.sha256`；不给 rev10 追加 `revision_11` 或 errata 到原文件。
4. 不创建、不移动、不删除任何 git tag；不为 rev10/rev11 建 r84 tag；`git tag | wc -l` 必须仍为 41。
5. 不动 `$D/legs/LEDGER.jsonl`（rev8 的 10,750 B）、`$D/rev9/legs/LEDGER.jsonl`（3,672 B）、`$D/rev10/legs/LEDGER.jsonl`（0 B）；rev11 自己的 `rev11/legs/LEDGER.jsonl` 是**新文件**，冻结时 0 字节，之后每腿追加一行。
6. 不做 `git commit --amend`、`git rebase`、`git reset --hard`、`git checkout -- <rev10 path>`、`git clean`；只允许在 rev11 上追加新提交。
7. 不把 rev10 的 `verdict.txt`/`checker.json`/`selfcheck.log` 当作 rev11 的验证结果；它们只作对照输入。
8. 不在 `rev11/` 包内放 `rev11-run/`（证据目录必须在包外），否则 MANIFEST/pins 会把证据也钉住，且 content..package 不再是 3 路径。

### 证据（命令 + 观测）

**E11.1 rev10 证据当前状态**：

```bash
cd /private/tmp/r84-construction/wt
git status --porcelain -- "$D/rev10" "$D/rev10-run" | wc -l   # 0
git log --oneline -4                                          # 1dd9c089 / 2d420fff / ed9695f4 / e634bccf
git tag | wc -l                                               # 41
git tag | grep -i r84 | wc -l                                 # 0
wc -c "$D/rev10/legs/LEDGER.jsonl" "$D/rev9/legs/LEDGER.jsonl" "$D/legs/LEDGER.jsonl"
# 0 / 3672 / 10750
```

**E11.2 rev10 的关键 sha256**（登记文件里逐条列出）：`criteria f0fa8cf8`、`thresholds bf17e9a5`、`check.py 05c13936`、`second_impl 591ff644`、`check-pins 297bfa95`、`plan d8f35529`、`freeze.json a354db39`、`freeze.txt e97d5df6`、`MANIFEST 78c6b539`、`gate0 manifest 7830c33e`、`design 179d6944`。

**E11.3 复现记录**（写进 `rev10-defect-repro.md`）：

```bash
cd "$D/rev10"
grep -n 'freeze_tag_object' freeze.txt
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import sys; sys.path.insert(0,'checks'); import check
print(repr(check._freeze_txt_fields(open('freeze.txt',encoding='utf-8').read())['freeze_tag_object']))"
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import sys; sys.path.insert(0,'legs/scripts'); import leglib
print(repr(leglib.frozen_identity()['freeze_tag_object']))"
git -C /private/tmp/r84-construction/wt cat-file -t 'absent（rule_3c'; echo "exit=$?"
# 期望：'absent（rule_3c' / 'absent（rule_3c' / exit=128
```

### 执行者要做的具体动作

1. 在 rev11 工作开始前生成 `rev11-run/verify/rev10-tree.sha256`（只读）。
2. 写 `EPOCH-TERMINATION-rev10.md`（content commit 前；它被 pins/MANIFEST 覆盖）。
3. 在 rev11 工作结束后再生成一次同格式清单，`diff` 两次，必须为空；把 `diff` 输出存 `rev10-tree.diff`（0 行）。
4. 在 `README.md` 的「rev11 与 rev10 的关系」节指向登记文件。
5. 复验报告（`rev11-run/verify/report.md`）的第一节写「rev10 无判决；rev11 是独立 epoch；rev11 不继承 rev10 的任何腿数据」。
6. 全程不执行 Q11 禁止清单中的任何命令。

---

### 实施步骤（可勾选，每步含验证点）

> 所有命令默认 `cd "$D/rev11"`，`export PYTHONDONTWRITEBYTECODE=1`，`D=/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`。

- [ ] **S01 预检**：`git rev-parse HEAD` = `1dd9c089…`；`git status --porcelain -- rev10 rev10-run` = 0；`git tag | wc -l` = 41；`test ! -e rev11`。验证：四条命令输出符合预期。
- [ ] **S02 拷贝与删除**：`cp -R rev10 rev11`；删除 `rev11/{freeze.json,freeze.txt,MANIFEST.sha256}`、`scripts/make_rev10_freeze.py`、`checks/fixtures/make_campaign_rev10.py`。验证：`find rev11 -name __pycache__` 为空；硬核心 `cmp` 全 0。
- [ ] **S03 写 EPOCH-TERMINATION-rev10.md**：按 Q11 内容。验证：`grep -n 'NO_VERDICT'` 命中；`git status` 只见新增文件。
- [ ] **S04 改 legrun.py:321**：`"epoch": leglib.frozen_field("epoch") or "r84-rev11"`。验证：`python3 -B -c` 在 rev11/legs/scripts 下 `leglib.frozen_field('epoch')` 在写完 freeze.txt 前返回 None（回退 r84-rev11），之后返回 r84-rev11。
- [ ] **S05 重新生成 drivers.sha256**：按 Q7 步骤 1.3。验证：逐行重算 17 个驱动的 `sha256/lines/bytes`（`shasum` + `wc`）；S1 在 S14 之后由 selfcheck 复验。
- [ ] **S06 改 protocol.md**：Q6-A 的 §2/§7/§9 文本。验证：`grep -n 'V15\\|V16'` 各 2 处；§2 有 25000–25083 的 rev11 说明。
- [ ] **S07 改 H-decisions.md**：H-17…H-21 + §3b。验证：`grep -c '^### H-1[7-9]\\|^### H-2[01]'` = 5。
- [ ] **S08 改 README.md**：rev11 入口 + 与 rev10 的关系 + 文件清单 + 复现命令。验证：`grep -n 'r84-rev11'` ≥ 5；无 `r84-rev10` 的当前身份引用（历史引用除外）。
- [ ] **S09 新增 make_rev11_freeze.py**：Q5-A 的常量/格式 v2/断言/两段式。验证：`python3 -B scripts/make_rev11_freeze.py --help` 退出 0；`--stage check` 在空包上报错而非静默。
- [ ] **S10 新增 make_campaign_rev11.py**：从 pins 读 epoch/version/revision/prior archives；改 GIT_IDENTITY 与 meta.epoch。验证：`python3 -B checks/fixtures/make_campaign_rev11.py /private/tmp/r84-rev11-dryrun --force` 输出 `84 legs, 458 files`。
- [ ] **S11 新增 verify_identity_roundtrip.py**：Q6-C 的 1–9 步。验证：`--help` 退出 0；在真实包上运行输出 JSON。
- [ ] **S12 改 inject_rev10.py:279**：默认 `--report` → `/private/tmp/r84-rev11-neg-report`。验证：不传 `--report` 时包内 `dry-run/` 不变。
- [ ] **S13 新增 design/r84-rev11-identity-fix-design.md**：复制本文件，`cmp` 原件。验证：`cmp` 为空；sha 记录进 `freeze.json`。
- [ ] **S14 stage pins**：Q7 步骤 2。验证：37 个 frozen files；`check-pins.epoch` = r84-rev11；`criteria`/`thresholds`/`second_impl`/`appendix_c`/`legacy_expectations`/`append_only` 与 rev10 逐字段相同（V10 的指针 diff）。
- [ ] **S15 Gate 0 新鲜度**：Q7 步骤 3。验证：`status=PASS`、`cases=6`、`mismatches=[]`、两段端口空；语义字段与冻结 manifest 全等。
- [ ] **S16 干跑与负向控制**：Q7 步骤 4。验证：`VERDICT PASS`、`MERGE_ALLOWED true`、`G6.13 PASS`、`G6.16 PASS`、`17/17`；把 5 个产物复制进 `rev11/dry-run/`。
- [ ] **S17 时间戳**：`FROZEN_AT` 取在 Gate 0 与干跑之后；断言 `GATE0_AT <= DRYRUN_AT <= FROZEN_AT`。验证：Q7 步骤 5 的时间顺序断言与 `rev11-run/verify/frozen_at.txt`。
- [ ] **S18 content commit**：`git add rev11`；提交；`C=$(git rev-parse HEAD)`；断言只含 `rev11/`；断言 `frozen_at <= C.committer_time`。验证：`git show --name-only` 路径全在 rev11。
- [ ] **S19 package commit**：Q7 步骤 6 的 P0–P3；提交；`PKG=$(git rev-parse HEAD)`；`git diff --name-only $C..$PKG | wc -l` = 3。验证：两次 MANIFEST sha 相等。
- [ ] **S20 finalize commit**：Q7 步骤 7 的 F0–F3；`--stage check` PASS；提交；`FIN=$(git rev-parse HEAD)`；`git diff --name-only $PKG..$FIN | wc -l` = 3。验证：`freeze.package_commit == PKG`；`freeze.identity.manifest.sha256` = 活 MANIFEST sha；`freeze.identity.pins.sha256` = 活 pins sha。
- [ ] **S21 selfcheck**：`python3 -B scripts/selfcheck.py` → `SELFCHECK PASS (12/12)`。验证：S2 = 37、S3 全部匹配、S11/S12 PASS。
- [ ] **S22 checker 模式**：self-test（37）、crosscheck（X1–X7b）、self-check-mutation（M1–M10）、threshold-liveness（39）、mutation matrix（28/28）、legacy-r83（13 PASS + 预期 FAIL）。验证：每项日志尾行 `VERDICT: PASS`（legacy 例外）。
- [ ] **S23 V1–V14**：按 Q8 逐项执行并落日志。验证：每条 0 mismatch/预期输出。
- [ ] **S24 V15**：`verify_identity_roundtrip.py` 真实包 + 合成腿 + 负向对照。验证：`G6.13=PASS`、`G6.16=PASS`、负向 `G6.16=FAIL`。
- [ ] **S25 证据提交**：`git add rev11-run`；`docs(r84-rev11)：归档…`；断言不触及 `rev11/`。验证：`git diff --name-only $FIN..HEAD | grep -v '^docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev11-run/'` 为空。
- [ ] **S26 campaign 预检**：两段 lsof 为空；`wc -c rev11/legs/LEDGER.jsonl` = 0；`git tag | wc -l` = 41。验证：三条命令。
- [ ] **S27 跑 84 腿**：`python3 -B legs/scripts/r84_campaign.py` → `--closing`。验证：每腿 `r84-leg:` 提交、LEDGER 84 行、`launcher_stop clean`、`session_seats=0`、`active_permits=0`。
- [ ] **S28 V16 campaign 验证**：`checks/check.py --legs legs --criteria criteria.json --r83-root …`。验证：`VERDICT`/`MERGE_ALLOWED`、G6.17 PASS、`perf-results.json` schema、84/84。
- [ ] **S29 终检**：rev10 全树 sha 与 S01 前一致；41 tags；无 r84 tag；`git status` 无未预期修改。验证：`rev10-tree.diff` 0 行。

---

### Critical Files for Implementation

- `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10/scripts/make_rev10_freeze.py`
- `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10/legs/scripts/leglib.py`
- `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10/checks/check.py`
- `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10/checks/check-pins.json`
- `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10/protocol.md`
