# r84 rev9 仪器缺陷记录 — 独立复核更正（corrigendum-1）

- 性质：**追加更正**。同目录的 `README.md`、`probe.json` 与 `../legs-facts.tsv` **字节不变**（sha256 见 §0），
  本文只登记「执行者陈述 → 独立复核更正」的对照。
- 依据：`../verify/report.md`（557 行 / 35,438 B / `96278c587dd4296ebea20830c98642770a9af6b06697b5ad88b41f68ee5c54d5`）
  与 `../verify/verdict.txt`（1 行 / 79 B / `8a48a034ac17ba57f61dda8dfd89027abba14e4b416086efa71b68af9f49c65c`），
  末行 `VERDICT: PASS | CONFIRMS_BLOCKER: yes | REV9_VIABLE: no | blockers=5 | items=6`。
- 采信方式：复核结论**原样采信**（`CONFIRMS_BLOCKER=yes`、`REV9_VIABLE=no`、`blockers=5`）。本文不重新判断
  阻断是否成立、不重跑任何腿、不改任何冻结件、不改写 `README.md` 的原句。
- 引用坐标：`verify/report.md:<行号>` 指归档副本 `rev9-run/verify/report.md` 的行号（与源文件逐字节相同）。

## 0. 更正不覆盖的原件（字节证明）

| 文件 | sha256 | 行数 / 字节 |
|---|---|---|
| `rev9-run/instrument-defect/README.md` | `8f2000096a1185bc252944f9c22094c1ddb868341f4ad9a87aedf32ad928f688` | 154 / 9,936 |
| `rev9-run/instrument-defect/probe.json` | `cba1b59a604fa1d9347be9eb352008087fb6ed4553a0facefd156f89ec2f8a6d` | 91 / 2,922 |
| `rev9-run/legs-facts.tsv` | `d4c53862194ebbae2458bfa71e7d9a1a419dee35d65a60b9d76d520e0ee031ed` | 14 / 3,042 |

## 1. COR-1 阻断项是 **5 个（A–E）**，不是「两处」

`README.md` 的标题与 §3 把本 epoch 的阻断描述为**两个**相互独立的缺陷（A：entry 记账读错响应结构；
B：`Measurement` 上调用 `.get()`）。独立复核确认这两项真实存在，但同时发现了 **3 个执行者未报告的
独立阻断项 C / D / E**，因此阻断计数是 **5**。

- `verify/report.md:13`（V5 摘要）、`:363-388`（C/D 的 checker 实测）、`:503-509`（「两处仪器缺陷」不完整）、
  `:550-551`（最终裁定「另有 3 个独立阻断项」）、`:555-557`（`blockers=5` 的定义）。
- 结论口径：`blockers=5` = 执行者主张的 A/B 两项**已确认** + 独立发现的 C/D/E。不是「复核另外推翻了两个」。

## 2. COR-2 缺陷 B 的触发面被高估（不是「任意腿的第 2 个样本」）

`README.md` §2 写「`outcome == "ok"` 且 `self.result.measurements` 里已有同 (scenario, protocol) 的样本
⇒ **任何腿的第 2 个样本**」，`probe.json` 的 `measurement_object_probe.note` 也写「from the 2nd sample
of every leg」。这是**过宽**的表述：B 只在**顺序腿**上必撞。

- **不触发**：
  - `_run_concurrency`（X1L 4 条 + X1S 16 条 = **20 条**）：`self.result.measurements.append(item)` 在
    `as_completed` 全部收敛之后才执行（`runner.py:358-385`），构建期间列表为空 ⇒ `any([]) == False`；
    warmup 的 `Measurement` 也不 append。
  - H1 `json-cursor`（**8 条**）：走 `_cursor_measurement`（`runner.py:492`），文件里唯一的 `r.get(`
    位于 `_pipeline_measurement`。
- **必撞**：顺序路径 `_run_standard` / `_run_write` / `_run_baton` 的第 2 个样本（含 warmup 第 2 个）。
- 证据：`verify/report.md:226-248`（代码路径与结论，`:248` 给出 44 这个数字）、`:513`、`:511`。

**口径澄清（禁止后续误引）**：两个数字含义不同，不能互换——
- **64** = 受缺陷 A 影响的 **JSON pipeline 腿总数**（F1 12 + L1 8 + B1 16 + X1L 4 + W1 8 + X1S 16，
  `verify/report.md:163`、`:512`；本目录用冻结 `rev9/legs/plan.txt` 复算一致：json-pipeline 64、
  protobuf-pipeline 12、json-cursor 8，合计 84）。
- **44** = 缺陷 A 修好后**必撞 B 的顺序 JSON pipeline 腿**（F1 12 + L1 8 + B1 16 + W1 8，`verify/report.md:248`）。

因此「64 条顺序 JSON pipeline 腿必撞 B」是错误写法：64 是 A 的影响面，B 的必撞面是其中 44 条顺序腿
（另有 12 条 protobuf pipeline 腿同样顺序执行、同样撞 B，实测见 `verify/report.md:200-224` 与 COR-7）。

## 3. COR-3 缺陷 C（执行者未报告）：五戳写在 `meta["stamp"]`，checker 读 `meta` 顶层

- 生产者：`rev9/legs/scripts/legrun.py:326` 写 `"stamp": leglib.frozen_identity()`——五戳（`criteria_sha256` /
  `criteria_commit` / `freeze_tree` / `protocol_sha256` / `freeze_tag_object`）位于 **`meta["stamp"]`** 下。
  `rev9/legs/scripts/r84_campaign.py:122`（`stamp = meta.get("stamp") or {}`）自己也是读嵌套的 `stamp`，
  即生产者知道五戳的位置。
- 消费者：`rev9/checks/check.py:2607-2616` 的 G6.6 读 `leg.meta.get(<field>)` **顶层**，`any(v is None)`
  即 `continue`；顶层不存在 ⇒ 无腿携带五戳 ⇒ `G6.6 NOT_PROVEN "no leg carries the 5 stamp fields"`
  （`:2616`）。G6.12 读顶层 `criteria_commit`（`:2929`）⇒ `per-leg criteria_commit not a single value ([])`
  ⇒ `NOT_PROVEN`；G6.13 读顶层 `freeze_tag_object`（`:2949-2950`）⇒ `freeze_tag_object is not a single
  value: []` ⇒ **FAIL**。
- **与腿数无关**：该错配来自「写入嵌套 / 读取顶层」的 schema 不一致，**完整 84 腿同样 NP/FAIL**；G6 的
  FAIL 经 `gate_mapping` 折成 `NOT_PROVEN(NP-VOID)`（`check.py:4075`、`:4109-4114`）。
- 实测（13/84 腿、无 `--closing` 的 checker 运行）：`G6.6 NOT_PROVEN`、`G6.12 NOT_PROVEN`、`G6.13 FAIL`；
  同次运行另测到 `meta` 顶层 `criteria_sha256 = None`，而 `meta.stamp.criteria_sha256` 与 `leg.txt`
  同为 `b0ba4820…`。
- 证据：`verify/report.md:363-388`（`:375-383` 为原始输出）、`:506`。

## 4. COR-4 缺陷 D（执行者未报告）：冻结 `check-pins.json` 把 `legs/LEDGER.jsonl` 钉成空文件

- `rev9/checks/check-pins.json` 的 `frozen_files["legs/LEDGER.jsonl"] = {sha256: e3b0c442…, lines: 0, bytes: 0}`
  （即空文件的 sha）。
- `check.py` 的 `verify_frozen_files` 对所有条目**逐字节比较**，没有 LEDGER 例外；G1.9（`check.py:856-858`）
  在 `protocol.md §7` 要求「每腿 append 一行」的语义下**任何合法 campaign 一追加就 FAIL**
  （实测：`legs/LEDGER.jsonl: 81cf5ae08a0f228b/12/3672 != pin e3b0c44298fc1c14/0/0`）。
- 后果不是 PASS：G1 的 FAIL 经 `gate_mapping` 折成 **`NOT_PROVEN(NP-VOID)`**（`check.py:4109-4114`）。
  即使 A/B/E 全部修好，**当前冻结 check-pins 也过不了 G1.9**。
- 独立性：与 C 无关（C 是元数据 schema，D 是清单钉值），与腿数无关，与平台行为无关。
- 证据：`verify/report.md:373-374`（原始输出）、`:387`、`:507`。

## 5. COR-5 缺陷 E（执行者未报告）：protobuf 没有 wire 级 entry 计数器

`README.md` §3 已指出「冻结驱动对 protobuf pipeline 根本没有 entry 计数器」，但把它归在 §3 的
「A+B 组合后果」里。独立复核要求把它作为**独立阻断项 E**：它与 A 的 JSON 结构错误**无关**——即使
`count_pipeline_entries` 被改成正确读 `doc["results"]`，protobuf 仍会因 `json.loads(bytes)` 抛
`UnicodeDecodeError` 而拿不到任何记账字段。

- 实测：真实 protobuf pipeline 200 / 40 B / `1a200a1e…1a040a020a00`；`json.loads` 与
  `count_pipeline_entries` 抛同一 `UnicodeDecodeError: 'utf-8' codec can't decode byte 0x94 in position 28`
  （执行者 `probe.json` 在同一位置报 `0x93`，因两次响应的 `query_duration_ms` 编码字节不同；错误类型一致）。
  `second_impl.count_pipeline_entries` 同样读 `pipeline.entries`、同样抛错——所谓「独立实现」不提供
  protobuf 计数器。
- 判据侧要求：`criteria.json performance.response_entry_invariant.expected["F1.select-1|protobuf-pipeline"]`
  = `{request_entries: 2, execute: 1, close: 1, error: 0}`；`fields missing` ⇒ `entry_accounting_verdict`
  返回 `fail`（`check.py:2010-2011`）⇒ G5.8 硬 FAIL。
- 证据：`verify/report.md:252-286`（`:261-266` 原始输出、`:276-282` 判据块）、`:508`。

## 6. COR-6 `legs-facts.tsv` 第 13 行的 `leg_commit=26c0a9f9…` 归属错误

- 第 13 行（`f1-protobuf-pipeline-a-r1-1`）填 `leg_commit=26c0a9f96946a4ee41aecfdb10cc537d680d1cbc`，
  但该提交是 **rev8 的同名腿提交**：
  ```
  git log -1 26c0a9f9
  26c0a9f9…  2026-11-09 13:18:16 +0800 (=05:18:16Z)
  r84-leg: leg_id=f1-protobuf-pipeline-a-r1-1 … criteria_sha16=a31caaac7ae7f9c0 freeze=0de49d9a…
  ```
  `criteria_sha16=a31caaac…` 是 **rev8** 的判据（rev9 是 `b0ba48200f155296`），`freeze=0de49d9a…` 是
  rev8 的冻结提交，时间早于 rev9 `frozen_at_utc=2026-11-09T06:48:58Z`；rev8 的腿目录
  `$D/legs/f1-protobuf-pipeline-a-r1-1/` 存在且 **有 raw**。
- rev9 的第 13 腿**没有提交**：`rev9/legs/LEDGER.jsonl` 只有 12 行（`legs-facts.tsv` 自身 `ledger=no`），
  `git log` 中 rev9 的 `r84-leg:` 提交 12 条、全部 `criteria_sha16=b0ba4820…`。
- 冲突：`README.md` §6 明写第 13 腿「**没有 LEDGER 行、没有提交**」，与该列自相矛盾。该列应留空或显式标注
  「rev8 同名腿」。
- 证据：`verify/report.md:219-224`（陷阱说明）、`:515`（第 7 条不符事实）。

## 7. COR-7 第 13 腿不是 `fail_conditions[2]` 的 FAIL 样本

- 事实：第 13 腿 `samples_timed = null`、`raw_sha256 = null`、目录只有 `leg.txt` / `meta.json` /
  `metrics.json`（无 `raw.jsonl` / `summary.json`），`status=FAIL`、`fail_reasons=["harness_exception"]`。
- `criteria.json fail_conditions[2]` 的原文以「**任一 timed 样本**的 pipeline entry 记账不符」为条件；
  该腿没有 timed 样本 ⇒ 条款**不字面适用**。它属于**不完整腿 / 采集缺失**（`verdict_rules.NOT_PROVEN`
  的采集缺失分支，最多 NP-INSTRUMENT/NOT-RUN），不能当作「entry-mismatch 的 FAIL 样本」。
- `README.md` §4.2 把「12 条 JSON 腿的 `entry_mismatch`」与「第 13 条的 `harness_exception`」一起归到
  `fail_conditions[2]`，**不精确**；两者适用的条款不同（前者 `fail_conditions[2]`，后者采集缺失）。
- 另一处更强的结论（供引用）：12 条 JSON 腿的 1,500 个样本在 G5.8 层面被 `entry_accounting_verdict`
  **skip**（`check.py:2001-2002`，避免与 void/fail 表重复判定），但在 verdict 层面
  `classify_record` 把它们计为 **fail**（`check.py:1443-1447`）⇒ 12 腿聚合 `{'fail': 1500}`。
  `README.md` §1 只写了「G5.8 跳过 ⇒ 不进判定集合」，容易被读成「无害」；正确表述是「G5.8 不二次判定，
  但 `classify_record` 判 fail」。
- 证据：`verify/report.md:146-153`（`:148-151` 原始分类输出）、`:200-224`、`:349-361`、`:514`。

## 8. COR-8 「改一个字节即破坏冻结身份」的机制表述不准（结论不变）

`README.md` §4.1 写「改一个字节即破坏冻结身份（G1/G6.7/G6.13 全部失效）」。独立复核：`check.py` **不重算**
`runner.py` 的 sha256；G1.9 只校验 `legs/drivers.sha256` **清单文件本身**以及其他 `frozen_files`；G6.7 是
post-hoc downgrade 检查；G6.13 是 tag object。三者都不会因为 `runner.py` 被改而自动失败。

- 但**结论不变**：驱动身份的实际约束是外部 `MANIFEST.sha256` / `freeze.txt` / 预检 / 人工复核；
  这是**检测缺口**，不是「改驱动」的合法路径，`REV9_VIABLE` 仍为 `no`。
- 证据：`verify/report.md:510`、`:527`。
- 说明：本条仅更正机制表述；执行者据「不能改冻结驱动」而停跑的决定因此**不变**。

## 9. COR-9 「G5.7 未在真实数据上跑过」这一残余风险已被真实数据触发

`README.md` §3 末段引用「独立复验报告 §5.1 已把『G5.8 未在真实数据上跑过』列为残余风险」——注意原文写作
G5.8，复核针对的是 G5.7：12 腿 raw 已在 checker 下让 **G5.7 FAIL**（`duration spans 1 != expected 0`），
原因是 A 把 `response_execute_entries` 改成 0 而 `query_duration_ms` 仍被掩码 1 次；这是 **A 的下游后果**，
不是独立缺陷。G5.7 的 `payload_probe.byte_identity` 在部分运行中 `absent`，源于未跑 `--closing`
（`aggregate.py` 才生成 `perf-results.json.byte_identity`），不应据此判缺陷。

- 证据：`verify/report.md:516`、`:525`。

## 10. 对 rev10 修复清单的补充（`README.md` §5 未覆盖 C / D）

`README.md` §5 的 5 条建议覆盖 A（第 1 条）、E（第 2 条）、B（第 3 条）与两个门（第 4、5 条），但**不含**：

1. **C 的 schema 统一**：`legrun.py` 的五戳与 `check.py` G6.6/G6.12/G6.13 的读取位置必须一致（二选一：
   写入扁平化，或 checker 读 `meta["stamp"]`）；否则任何完整 campaign 都拿不到 G6 的 PASS。
2. **D 的 pins 语义**：`check-pins.json` 不能把 `legs/LEDGER.jsonl` 钉成空文件；应改为「前缀不变 +
   append-only 行数下界」，或从 `frozen_files` 移除并单独校验 append-only 性质。

这两项与腿数、平台行为无关，属**冻结包内的结构性阻断**，必须在 rev10 冻结前解决并纳入 Gate 0。

## 11. 复核未覆盖的范围（引用时须一并说明）

- 未重跑 84 腿 campaign；「后续腿会怎样」由冻结 plan、代码路径与 12+1 腿实测组合推理
  （`verify/report.md:523`）。
- 未修改 driver 实测「修好 A 之后」的行为（`verify/report.md:524`）。
- 未运行 `--closing`，`perf-results.json` 不存在，部分 NP/FAIL 属「未收尾」伪影；C/D 的结构性结论不依赖
  closing（`verify/report.md:525`）。
- 未验证 `pipeline.entries` 这一 shape 的确切来源（`verify/report.md:526`）。
- `origin/main=d79b7f4b` 与 local `main=ea63e9f6` 的分叉**原因未追查**（`verify/report.md:528`）；相关
  ref 观测记录在 `$D/round-r84-rev9-verdict.md` §8。
