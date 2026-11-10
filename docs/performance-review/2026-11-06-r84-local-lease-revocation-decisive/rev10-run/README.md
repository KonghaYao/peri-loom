# r84 rev10 冻结包 — 独立复验归档（rev10-run）

**一句话结论**：rev10 冻结包（`../rev10/`）经独立验证者逐项复核，`VERDICT: PASS`、`READY_TO_MEASURE: yes`、
`blockers: 0`、`items: 14`、`RELAXATIONS_FOUND: none`；另有 10 项非阻断发现（F-1…F-10），
其中 F-1/F-2 必须在 campaign 开跑前以操作纪律规避（见 §4），F-3/F-5 以哈希快照补偿（见 §6）。

- 归档时间：2026-11-09（本文件随 `docs(perf)：归档 rev10 冻结包独立复验结论与十项非阻断发现` 提交）
- 验证者写入区（只读来源，保留原样）：`/private/tmp/r84-rev10-verify/`
- 入库副本根：`docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10-run/verify/`
- 验证者未启动任何栈、未开观测器、未跑测量腿；本归档同样只做文件复制，不产生性能数字。

## 1. 被验证对象身份

| 项 | 值 | 证据 |
|---|---|---|
| 对象 | `docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10/` | `rev10/freeze.json` |
| 权威链（content → package → finalize） | `e634bccf` → `ed9695f4` → `2d420fff` | `rev10/freeze.json`、`rev10/freeze.txt` |
| finalize = 仓库 HEAD | `2d420fffbd3121aeea980b38f370f69582d62fd5`（分支 `round/r84-construction`） | 验证者 V14、本次归档前复核 |
| `freeze.json.frozen_at_utc` | `2026-11-09T08:29:07Z` | `rev10/freeze.json` |
| `measurement_legs_at_freeze` | `0`（**没有任何测量腿**，本版是仪器修订版） | `rev10/freeze.json` |
| 判据 | `rev9` 字节 + 追加 `revision_10`：前缀 7,263 行 / 424,455 B / `cf1eb46a…`；合并后 7,357 行 / 432,839 B / `f0fa8cf8…` | `rev10/README.md`、验证者 V1/V10 |
| 阈值 | 40 个，`thresholds.json` 与 `checks/thresholds.json` 逐字节相同（`bf17e9a5…`） | 验证者 V1/S6 |

## 2. 验证范围：V1–V14

V1–V14 的定义在 `rev10/protocol.md §9`（`## 9. 验证顺序（给新独立 verifier）`），验证者按该表逐项执行并给出
命令与输出。摘要如下：

| 项 | 内容 | 验证者结论 |
|---|---|---|
| V1 | 身份与 pins：重算 MANIFEST / drivers / pins；前缀 7,263 行比对 rev9；40 阈值深比对；`plan.txt` sha | PASS（0 mismatch；`SELFCHECK PASS (10/10)`） |
| V2 | 缺陷 A 的真实性：用 `G0-R1.json` 的 body 重算旧/新实现 | PASS |
| V3 | A′ 的删除检测：删一条 execute 后 `request_entries` 仍为 2 且 G5.8 FAIL | PASS |
| V4 | 缺陷 B：旧字典谓词 vs 新属性谓词（随机 10k 例） | PASS（0 差异 0 异常） |
| V5 | 缺陷 C：`rule_3a` + protocol §7 + 生产者代码；N05–N07 复现 G6.6 翻红 | PASS |
| V6 | 缺陷 D：空 LEDGER → G1.12/G6.17；合法 append → 仍 PASS；改写第 3 行 → G6.17 FAIL | PASS（门禁层） |
| V7 | E/F：真实 40 B body 三实现 `(2,1,1,0,2)`、span `["field-8-fixed64"]`；截断/越界各 1 例 | PASS |
| V8 | G：H1 真实 body 的 steps/rows；删一帧后 G5.7 FAIL | PASS |
| V9 | 用最终冻结包重放干跑 + 17 条负向控制 | PASS（99 PASS / `MERGE_ALLOWED: true` / 84 槽位 / `NP-INSTRUMENT` 0 / 17/17 翻红） |
| V10 | 无放松审计：阈值/样本量/统计/腿序/void/fail/NP/`expected`/`byte_invariant` | PASS（0 处放松） |
| V11 | Gate 0 证据：manifest sha、6 例、端口前后为空、`launcher_stop` clean、无 LEDGER 写入 | PASS |
| V12 | rev9 处置：`rev10/legs/` 冻结时为空；rev9 的 13 个目录 sha 与 prior-epoch 普查一致 | PASS |
| V13 | R3：vendored harness 与源仓库逐字节相同（7/7） | PASS |
| V14 | 冻结时序：`frozen_at_utc` 早于第一条腿；content/package 双提交自检 | PASS |

### 2.1 验证者独立确认的要害结论

**F/G 属实（源码级重新推导）**

- **F（protobuf 掩码只走顶层）**：旧实现在 `rev9/legs/scripts/harness/issue28/runner.py:882`（`_mask_protobuf`），
  `901-903` 对 length-delimited 字段整段跳过、不下钻，真实 40 B body 得 `spans=[]`；新实现
  `rev10/.../hrana.py:1020` / `:1038` 先定位 `StmtResult` span 再掩 field 4/8；checker
  `rev10/checks/check.py:2553` / `:2579` 两阶段独立走查；oracle `rev10/checks/second_impl.py:384` / `:404`。
  三实现掩码后 sha 均为 `33ad433a…`，与 `G0-R2.masked_sha256` 一致；新掩码 1 span
  `('field-8-fixed64', 26, 8)`。
- **G（cursor `response_step_count` 自引）**：旧生产者在 `rev9/.../runner.py:694`
  （`"response_step_count": ckeys.count("query_duration_ms")`）；旧判据在
  `rev9/checks/check.py:2295-2299` 把同一份掩码 key 列表同时当期望与观测，对 JSON cursor 是
  `x != x`、恒真。新生产者 `rev10/.../runner.py:729-738` + `hrana.py:1083` 逐帧结构扫描；新判据
  `rev10/checks/check.py:2748-2778`。验证者以 `steps=0` 复现
  `['h1: structural step count 0 != request batch steps 1']`。

**A–E 在门禁层闭合**

| 阻断 | 闭合机制 | 验证者观察 |
|---|---|---|
| **A** 读 `pipeline.entries` | 三实现统一读 `results`；`request_entries` 来自请求；未知形态抛 `PipelineShapeError` | 真实 312 B body：旧 `(0,0,0,0)`（来自 `pipeline.entries`）、新 `(2,1,1,0)`（`request_entries=2` 来自 `results`）；driver/checker/oracle 一致 |
| **B** `list[Measurement].get()` | `_prior_masked_sha_differs` 改属性访问 | 10,000 随机例 0 差异 0 异常；旧表达式 `AttributeError` |
| **C** 五戳写 `meta["stamp"]`、checker 读 meta 顶层 | `leg.txt` 为正本 + `meta.stamp` 副本必须逐字相等（G6.6 FAIL）+ G6.16 与冻结值比对 | N05/N06/N07 三例全部 G6.6 FAIL |
| **D** LEDGER 钉成空文件 | 移入 `append_only_files`；G1.9 只覆盖其余 19 文件；G1.12 前缀 + 逐行可解析；G6.17 git 前缀重放 | 合法 append（194 B）→ PASS；追加半行 → G1.12 FAIL（`NP-VOID`）；改写第 3 行并提交 → G6.17 + G6.8 FAIL（`NP-VOID`） |
| **E** protobuf 无 wire 级计数 | `count_pipeline_entries_protobuf` 逐层解析，`json.loads` 不再用于 protobuf | 真实 40 B body 三实现 `(2,1,1,0,2)`；截断与越界三实现均 `ProtoShapeError` |

**无放宽（`RELAXATIONS_FOUND: none`）**

- `criteria.json` 前 **7,263 行**与 `rev9/criteria.json` 逐字节相同（唯一差异是 rev9 收尾 `}` 在 rev10 改成 `,`），
  即 40 个阈值、样本量、统计口径、`legs_order`、`void/fail`、NP 词汇、`response_entry_invariant`、
  `byte_invariant`、`merge_policy_override` 全部原样保留。
- 40 个阈值行 sha 与 rev9 相同；`thresholds.json` 与 rev9 逐字节相同。
- rev9 的 **83 个 gate id 一个不少**（`only in rev9: []`），并新增 5 个更严的门
  （G1.0 / G1.12 / G5.9 / G6.16 / G6.17）+ 2 个交叉检查（X5b / X7b）；追加块内无阈值字面量（S10 实测）。
- **A 腿 8 条 = 9.5238%** 保留（`plan.txt` 与 rev9 逐字节相同；`8 A / 38 C / 38 F`，8/84 = 9.5238%，
  A 腿 = F1 json 4 + F1 pb 4）。

## 3. 验证者实际读数（可复核）

| 模式 | 读数 | 入库日志 |
|---|---|---|
| `--self-test` | **37 PASS**，`VERDICT: PASS` | `verify/selftest.log` |
| 变异矩阵（`--mutation-matrix-rev10`） | **28 case(s) / 0 mismatch**，`VERDICT: PASS` | `verify/check-modes.log` |
| `--crosscheck` | **9 PASS**，`VERDICT: PASS` | `verify/crosscheck.log` |
| `--threshold-liveness` | **39 PASS**，无 `NO FLIP`，`VERDICT: PASS` | `verify/threshold-liveness.log` |
| `--legacy-r83` | **13 PASS**，`VERDICT: FAIL`（复现 R83 判决，exit 0） | `verify/legacy-r83.log` |
| 17 条负向控制 | **17/17** 翻红 | `verify/negative-controls.log` |
| 冻结包自检 `scripts/selfcheck.py` | **`SELFCHECK PASS (10/10)`** | `verify/selfcheck.log`（另有 `selfcheck-mutation.log`） |
| 干跑重放（checker） | **99 PASS**、`MERGE_ALLOWED: true` | `verify/dryrun/checker.json`、`verify/checker-replay.*` |

## 4. 开测前必须执行的两条操作规定（原文照录，不得弱化）

> **OP-1**：不得按 `rev10/README.md §4` 原文调用 `checks/fixtures/inject_rev10.py`——其 `--report` 默认写入冻结包
> `rev10/dry-run/`，会覆盖被 MANIFEST/pins 钉死的文件（N08/N17 消息含干跑时间戳，必然改变），随后 G1.9 FAIL →
> 每条腿判 `NP-VOID`。任何使用必须显式 `--report` / `--out` 指向 `/private/tmp` 下的临时目录。
>
> **OP-2**：不得按 `rev10/README.md §2` 的"一条命令跑全部模式"执行——`main()` 在 `args.mutation_matrix` 处提前
> return，实测只跑 28 个变异。必须按模式逐条调用（self-test / mutations / crosscheck / threshold-liveness /
> legacy / negative-controls 各自单独一次），验证者的实际读数为 `37 PASS / 9 PASS / 39 PASS / 13 PASS`。

两条的来源：F-1、F-2（`verify/report.md` §4 与 §3.9）。F-1 的实测是验证者的重放报告与冻结的
`rev10/dry-run/negative-controls.md` 仅时间戳不同；F-2 的实测是 34 行输出、只有 M01–M26、
`self-test / crosscheck / liveness / legacy` 一个都没跑。

## 5. 已知覆盖缺口（非阻断）

### 5.1 F-3：驱动脚本只 pin 不 gate

向 `legs/scripts/leglib.py` 追加一行后，冻结 checker 仍返回 `VERDICT: PASS / MERGE_ALLOWED: true`；
只有 `scripts/selfcheck.py` S1 报 `scripts/leglib.py drifted`，而 **selfcheck 不在 campaign 链里**。
根因：`check.py` 对 `drivers` 的引用数为 0；15 个驱动脚本既不在 `MANIFEST.sha256` 也不在
`check-pins.frozen_files`。后果：事后无法自证"跑的是冻结的那份驱动"。严重度：中（取证/防篡改），
不影响判据正确性。

### 5.2 F-4：判据声称的 H1 行数断言未实现

判据正文声称 G5.8 要求 H1 `response_rows == 8625`，但 `check.py` 里 `h1_extra` **出现 0 次**；
`rows=8624` 与 `rows=1` 都不触发 G5.7。行数实际由生产者 `expected_rows` 保障；若生产者不诚实则漏检。
严重度：中低（检测力）。验证者的现场树见 `verify/h1rows*`（未入库树，清单见 §7）。

### 5.3 F-5：MANIFEST 与文件头自相矛盾

`MANIFEST.sha256` 仍含一行 **0 字节 `legs/LEDGER.jsonl`**，与文件头"except … append-only LEDGER"矛盾；
15 个驱动脚本未入 MANIFEST；任何合法 append 后 `scripts/selfcheck.py` 的 **S3 会 FAIL**。
不影响 campaign 门禁（`check.py` 不校验 MANIFEST 行），但战役后跑 selfcheck 的人会看到"包损坏"。
严重度：中低。

### 5.4 低 severity 项（F-6 … F-10）

| ID | 事实 |
|---|---|
| F-6 | `_prior-epoch-r84-rev9/MANIFEST.sha256` 第 13 行（incomplete leg）的 sha 不可复现：该腿无 `raw.jsonl`，`bytes=137657` 等于三文件之和，但记录的 sha 用 5 种常见配方都不匹配；G1.5/S7 只校验行数。 |
| F-7 | `adversarial.md` 的 N16 行 sha 属**旧** `drivers.sha256`：冻结的 `negative-controls.json` 与验证者重跑都是 `f644586a… != pin 354fbee0…`，而 `adversarial.md` 写的是 `3c983dd4… != pin d4268ece…`；N16 行为（G1.9 翻红）一致。 |
| F-8 | 干跑不是逐字节可复现：**170/458 行**含时间戳，只能结构复现（458 路径一致、99 check 一致、verdict 一致）；且打包干跑的身份冻结时刻 **`08:30:45Z`** 比 `frozen_at_utc` **`08:29:07Z`** 晚 **98 秒**，`protocol §4` 的"干跑须早于 `frozen_at_utc`"缺少证据支持。 |
| F-9 | `freeze.json` 顶层 `content_commit` / `freeze_tag_object` 为 `null`（值在 `freeze_commit` / `identity_model`）；`package_commit` 指向的树里是 `"PENDING"`；权威字节 **`2d420fff` 在包内 0 处出现**。checker 不读这两个顶层键，权威字节可由 HEAD 发现。 |
| F-10 | H1 的 20.6 MB body 未入库，无法离线重算 steps/rows/span keys；已有 head 2 KiB 原文 + 平台三个 cursor writer 源码双重佐证。 |

### 5.5 未独立复现项

无。V1–V14 全部有验证者的命令与输出支撑。唯一"未起栈"的是 20.6 MB H1 真实 body 的重算与 Gate 0 的重跑，
验证者明确记录为未做（理由：Gate 0 证据已冻结、body sha 已核，重跑不必要且有风险）。

## 6. 处置结论

- 以上 **F-1…F-10 全部为非阻断**。按验证者判据 `READY_TO_MEASURE: yes`，84 腿 campaign **可以开跑**。
- 开跑必须携带 **OP-1 / OP-2**（§4 原文照录）。
- campaign 期间对 `prototypes/v1/.../rev10/legs/scripts/` 做**一次性哈希快照 + 结束复核**，作为 F-3/F-5 的补偿。
  这是**操作纪律**：不改判据、不改冻结件、不重新冻结、不改任何 `rev10/` 字节。快照产物放 campaign 的临时目录，
  不写入 `rev10/`。
- F-1 的根因（`inject_rev10.py` 默认 `--report` 指向冻结包）与 F-2 的根因（`main()` 提前 return）属于冻结件的
  实现缺陷，只能在下一版（rev11）修复；本版靠 OP-1/OP-2 规避。

## 7. 归档内容与校验方法

### 7.1 目录结构

```
rev10-run/
├── README.md                 ← 本文件
└── verify/
    ├── MANIFEST.sha256       ← 605 条 / 62,630 B，覆盖 verify/ 下全部入库文件（自身不列入）
    ├── report.md             ← 验证报告（55,597 B，763 行，含 14 项 V 与 10 项非阻断发现）
    ├── verdict.txt           ← 686 B
    ├── *.log / *.json        ← 顶层日志与 checker JSON（20 个文件，含 report/verdict）
    ├── dryrun/               ← V9 现场重放的 84 腿干跑树 + checker.json（465 文件，18,384,196 B；排除 .git）
    ├── neg-report/           ← 负向控制判定（2 文件，11,227 B）
    ├── pkgcopy/              ← V6/D 的包副本实验：合法 append / 半行 / 改写（57 文件，1,736,205 B）
    ├── pkgdrv/               ← F-3 的驱动篡改实验（57 文件，1,736,011 B）
    ├── dryrun-dotgit.sha256  ← dryrun/.git 的 734 条 / 88,145 B 清单（见 §7.2）
    ├── neg-tree.sha256       ← neg/ 的 20,496 条 / 2,369,496 B 清单（见 §7.2）
    ├── h1rows-tree.sha256    ← h1rows/ 的 1,199 条 / 133,888 B 清单（F-4 现场）
    └── rewriteL-tree.sha256  ← rewriteL/ 的 1,203 条 / 134,372 B 清单（改写实验现场）
```

### 7.2 未入库树（体积条款）

任务规定 `dryrun/` 树体 ≤25 MB 才整棵入库；实测 18,384,196 B（不含 `.git`）/ 19,281,655 B（含 `.git`），
故 **dryrun 整棵入库**，但排除 `dryrun/.git`（734 文件 / 897,459 B）。排除原因是 `<tree>/.git` 会被 Git 当作
嵌套仓库/gitlink，无法以普通文件入库；其内容由 `dryrun-dotgit.sha256`（相对 `dryrun/` 的 `.git/...` 路径）钉住。

三棵未点名的大树按同一体积条款处理，**树本体未入库**，清单可校验重放结果：

| 树 | 文件数 | 字节 | 清单（条目数 / 字节） | 说明 |
|---|---:|---:|---|---|
| `neg/`（N01–N17 负控现场） | 20,496 | 331,682,923 | `neg-tree.sha256`（20,496 条 / 2,369,496 B） | 每棵 N 树是完整包副本 + 84 腿重放；结论已由 `negative-controls.log` / `neg-report/` 承载 |
| `h1rows/`（F-4 现场） | 1,199 | 19,294,615 | `h1rows-tree.sha256`（1,199 条 / 133,888 B） | rows=8624 / rows=1 不触发 G5.7 的现场 |
| `rewriteL/`（改写实验现场） | 1,203 | 19,289,269 | `rewriteL-tree.sha256`（1,203 条 / 134,372 B） | 改写 LEDGER 第 3 行后 G6.8 + G6.17 FAIL 的现场 |

清单格式与 `MANIFEST.sha256` 相同：`<sha256>  <相对该树根的路径>`，按路径字节序排序；**清单包含各树自己的
`.git/` 内部文件**，因此重放树连同其提交历史一起可校验。重放校验方法（在来源可用时）：

```bash
cd /private/tmp/r84-rev10-verify
python3 - <<'PY'
import hashlib, os
for root, man in [("neg", ".../rev10-run/verify/neg-tree.sha256"),
                  ("h1rows", ".../rev10-run/verify/h1rows-tree.sha256"),
                  ("rewriteL", ".../rev10-run/verify/rewriteL-tree.sha256")]:
    bad = 0
    for line in open(man, encoding="utf-8"):
        want, rel = line.rstrip("\n").split("  ", 1)
        h = hashlib.sha256()
        with open(os.path.join(root, rel), "rb") as f:
            for c in iter(lambda: f.read(1 << 20), b""):
                h.update(c)
        bad += h.hexdigest() != want
    print(root, "mismatch", bad)
PY
```

`verify/MANIFEST.sha256` 的自校验（入库后、任意机器）：

```bash
cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10-run/verify
while read -r sha path; do
  [ "$sha" = "$(shasum -a 256 "$path" | cut -d' ' -f1)" ] || echo "MISMATCH $path"
done < MANIFEST.sha256
```

### 7.3 顶层文件清单（20 个）

| 文件 | 字节 | 内容 |
|---|---:|---|
| `report.md` | 55,597 | 独立验证报告（V1–V14 + A–E + 无放宽 + F-1…F-10 + 未闭合项） |
| `verdict.txt` | 686 | `VERDICT: PASS` / `READY_TO_MEASURE: yes` / `blockers: 0` / `items: 14` / `RELAXATIONS_FOUND: none` |
| `selftest.log` | 5,757 | `--self-test` 37 PASS |
| `check-modes.log` | 4,241 | 变异矩阵 28 case / 0 mismatch |
| `crosscheck.log` | 1,852 | `--crosscheck` 9 PASS |
| `threshold-liveness.log` | 8,338 | 40 阈值翻红 39 PASS |
| `legacy-r83.log` | 3,013 | `--legacy-r83` 13 PASS、`VERDICT: FAIL`（复现 R83） |
| `negative-controls.log` | 2,841 | 17/17 负向控制翻红 |
| `selfcheck.log` | 708 | `SELFCHECK PASS (10/10)` |
| `selfcheck-mutation.log` | 1,384 | selfcheck 变异对照 |
| `checker-replay.log` / `checker-replay.json` | 16,960 / 28,140 | 干跑重放 checker 输出（99 PASS、`MERGE_ALLOWED: true`） |
| `gen.log` | 96 | 干跑生成器输出（84 legs / 458 files） |
| `h1rows.log` / `h1rows-checker.json` | 17,275 / 28,487 | F-4 现场：把 H1 行数改成 8624 / 1 后 **G5.7 与 G5.8 仍 PASS**（该次 `NP-VOID` 来自 G6.8 的 LEDGER 锚点不一致，与 F-4 无关） |
| `pkgcopy.log` / `pkgcopy-checker.json` / `pkgcopy2.json` | 17,000 / 28,142 / 28,255 | D：合法 append 194 B → **PASS**（`merge_allowed: true`）；追加半行 → **G1.12 FAIL → NP-VOID** |
| `pkgdrv.json` | 28,140 | F-3：向 `legs/scripts/leglib.py` 追加一行后 checker **仍 `VERDICT: PASS` / `merge_allowed: true`** |
| `rewriteL.json` | 28,346 | 改写 LEDGER 第 3 行并提交 → **G6.8 + G6.17 FAIL → NP-VOID** |

### 7.4 凭据扫描登记

按任务要求在复制前对来源执行 `grep -rIl -E 'Bearer |Authorization: '`，命中 17 个文件，全部位于未入库树
（`neg/N15`、`neg/N16`、`pkgcopy`、`pkgdrv` 下的 `design/r84-rev10-criteria-design.md`、
`legs/scripts/leglib.py`、`legs/scripts/harness/issue28/{fixture,hrana}.py`）。

逐个核对命中形态后确认：**均为模板拼接与文档占位符**——`"Authorization": "Bearer " + self.target.project_api_key`
（harness 构造请求头）、`headers["Authorization"] = "Bearer " + token`（`leglib.py`），以及设计文档中
"证据里出现 `Authorization` 一律替换为 `Bearer <REDACTED>`"的规范说明。另以
`grep -rIn -E 'Bearer [A-Za-z0-9._+/=-]{16,}'` 检查长 token 形态，命中数 **0**。

结论：**来源不含真实凭据值**；因此本次归档保持**逐字节复制**（未做 `Bearer <REDACTED>` 改写，也不允许
改写来源或入库副本）。入库文件不含任何凭据。若后续发现真实 token，处置应是删除该文件并重新登记，而不是
在归档里就地改写（那会破坏 `MANIFEST.sha256` 的可校验性）。

## 8. 与来源的逐字节一致性

复制完成后对每棵树执行了目录级比较，结果全部一致：

| 比较 | 命令 | 结果 |
|---|---|---|
| 顶层 20 文件 | 逐文件 `cmp -s` | 0 差异 |
| `dryrun/` | `diff -r --exclude=.git` | identical |
| `neg-report/` | `diff -r` | identical |
| `pkgcopy/` | `diff -r` | identical |
| `pkgdrv/` | `diff -r` | identical |
| `verify/MANIFEST.sha256` | 605 条逐条重算 | `ok=605 bad=0` |

来源 `/private/tmp/r84-rev10-verify/` 保持原样，未删除、未修改。
