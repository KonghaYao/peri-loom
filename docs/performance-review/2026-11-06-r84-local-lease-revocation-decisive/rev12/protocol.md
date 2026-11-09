# r84 revision 12 — 执行协议（端口、Gate 0-REAL、干跑、验证顺序 V1–V25）

本文件是 rev12 的运行契约。判据正文在 `criteria.json`（**逐字节等于 revision 10**，`f0fa8cf8…`；
rev12 是仪器修订，不是判据修订）；本文件不新增阈值，只固定**流程与端口**。

## 1. 唯一的执行入口

| 目的 | 命令 |
|---|---|
| 84 腿 campaign | `python3 -B legs/scripts/r84_campaign.py`（逐腿提交；`--closing` 收尾） |
| 单腿 | `python3 -B legs/scripts/legrun.py --scenario … --protocol … --arm … --round … --leg-index … --port …` |
| checker | `python3 -B checks/check.py --legs legs --criteria criteria.json --r83-root /private/tmp/r83-construction/wt` |
| 干跑（冻结前 / V9 重放） | §8 |
| Gate 0-REAL | **本纪元不重采**：`gate0/real-bodies/**` 按字节继承 rev10（§5、§10） |
| 冻结 | `python3 -B scripts/make_rev12_freeze.py --stage pins|manifest|finalize|check` |
| 自检 | `python3 -B scripts/selfcheck.py`（S1–S20；S20 是 V18 的 25 输入矩阵） |
| V18 矩阵（单独跑） | `python3 -B checks/fixtures/v18/check_matrix.py --build`（25/25，约 100 s） |

`legs/scripts/run_campaign.sh` 是 R83 时代的入口，**拒绝执行**（它不写 LEDGER、不提交 `r84-leg:`）。

## 2. 端口与并发

- 每条腿一个端口，`legs/plan.txt` 已写死（**25000–25083**，86 行 = 84 条腿 + 2 行注释）。
  **不得**改端口或复用同一端口跑两条腿。
- 任何「用 25200–25299 跑」的指令都与本协议冲突，以本文件与 `plan.txt` 为准；端口被占用时
  停止并报告，不得改 `plan.txt`、不得换段。
- 一条腿跑完必须 `launcher_stop.outcome=clean`（`reason=terminal_proof_written`、
  `unresolved_operations=false`），否则该腿按 `void_conditions` 处置，**不得**手工清 marker 重跑。

## 3. 端口保留段

| 段 | 用途 | 允许监听 |
|---|---|---|
| **25000–25083** | 84 条测量腿（`plan.txt`） | 仅 campaign 期间，逐腿 |
| **25084–25099** | rev8/rev9 的 Gate 0 证据端口（只读留档） | 否 |
| **25100–25109** | **rev10 Gate 0-REAL**（rev12 只读继承） | 否 |
| **25110–25119** | rev12 Gate 0-X1 + Gate 0-B1（X1: 25110/25111；B1: 25112/25113/25114，D-36） | 否（采集已完成） |
| **25120–25129** | 设计里 Gate 0-B1 的原始位置（本机不可用，改落 25112–25114，D-36） | 否 |
| **24600–24671** | 禁用段（历史冲突） | 否 |

预检：`lsof -nP -iTCP:25000-25083 -sTCP:LISTEN` 与 `lsof -nP -iTCP:25100-25129 -sTCP:LISTEN`
**两段都必须为空**；结果落盘。

## 4. 冻结前必须完成的两件事

1. **Gate 0-REAL**：`gate0/real-bodies/**` 是 rev10 的真实栈采集件，rev12 **按字节继承**，
   不重采、不覆盖；逐文件 sha256 冻结在 `gate0/real-bodies/INHERITANCE.json` 与 `MANIFEST.sha256`。
2. **全链路干跑**：schema 精确的 84 腿数据集 + 真实 git 仓库 → checker 输出 `VERDICT: PASS`、
   `MERGE_ALLOWED: true`、84/84 槽位结构良好、零 `NP-INSTRUMENT`；负向控制逐条翻红
   （继承的 17 条 + rev12 新增 11 条 N18–N26c）。包内 `dry-run/` 保存当次产物。

两者都必须在 `freeze.json.frozen_at_utc` **之前**完成，且**不写入** `legs/`（不消耗重跑预算）。

## 5. Gate 0-REAL 流程（rev10 采集；rev12 只复核，不重跑）

```text
1) 继承件：gate0/real-bodies/{manifest.json, records/G0-R1..R6.json}（7 文件 / 1,357 行 / 100,641 B）
2) 逐字节复核：cmp -s rev12/gate0/real-bodies/<rel> rev10/gate0/real-bodies/<rel>  ⇒ 7/7 为 0
3) 身份复核：manifest_sha256 == 7830c33e…；cases == 6；mismatches == []
4) 声明复核：INHERITANCE.json.source_epoch == "r84-rev10"、
   source_package_commit == "ed9695f4fc28f7824430f21f405dcbcb7bb852f7"
5) 解析路径复核：INHERITANCE.json.parser_fingerprint 与活文件一致（解析路径未变）
```

**失败即停**：任何 mismatch ⇒ 不得冻结；不得靠放宽掩码集合或改 `expected` 绕过。
**理由**见 §10：继承件是**解析器一致性输入**，rev12 不改解析路径。

## 6. 84 腿 campaign 的流程（未变）

1. `r84_campaign.py` 逐腿起栈 → 跑 → 停栈 → 写 `raw.jsonl`/`meta.json`/`metrics.json` →
   append 一行 LEDGER → 提交 `r84-leg:`（committer time ∈ `[end_utc, next start_utc)`）。
2. 每腿开测前把五戳写进 `leg.txt` **与** `meta.json.stamp`（生产者 `leglib.frozen_identity()`）。
3. `--closing`：生成 `legs/perf-results.json`、提交 `r84-campaign:`。
4. 出现 5xx / `outcome_unknown` / `audit_unavailable` / 审计链不连续 ⇒ 按 FAIL 保留，**不补跑**。
5. 只有 `performance.void_conditions` 列出的条件才允许同槽位重跑（`void/attempt-k`），上限见判据。
   **作废尝试只出 `r84-void:` 提交、不写 LEDGER 行**；LEDGER 行只在终局尝试写一次（H-22）。
   每次作废尝试一条 `r84-void:` 提交是**生产者的选择，不是判据强制**：判据只规定 `r84-void:`
   不进入 G6.10 的 per-leg 窗口，更弱的粒度同样合法；选这一粒度是为了让尝试次数与时序能从
   git 历史独立核对（`len(r84-void: commits) == Σ rerun_index`）。

## 7. 五戳的正本/副本，与两个 `commit` 字段

- **正本**：`leg.txt` 的五行 `name: value`。**副本**：`meta.json["stamp"]`。两者必须**逐字相等**
  （G6.6），并与冻结值逐条比对（G6.16）。
- 五字段：`criteria_sha256`、`criteria_commit`、`freeze_tree`、`protocol_sha256`、
  `freeze_tag_object`（无 tag 时为 `absent`）。
- **格式约束（rev11 起）**：`freeze.txt` 中每个被解析的 `name=value` 行，值必须是**单 token**
  （无空格、无行内注释）；`freeze_tag_object` 必须写成裸 `absent`。注释只能放在以 `#` 开头的行
  或 `key: value` 行。
- **两个 `commit` 不要混用（H-23）**：LEDGER 行自身的 `commit` **恒为 `null`**（一个提交不能包含
  自身的 sha；G6.10 用 rule_8 消息回退反查）；`void_attempts[*].commit` 是该次作废尝试的
  `r84-void:` 提交 sha，**非 null**。

## 8. 干跑流程（冻结前一次、冻结后 V9 重放一次）

```bash
python3 -B checks/fixtures/make_campaign_rev12.py /private/tmp/r84-rev12-dryrun --force
python3 -B checks/check.py --legs /private/tmp/r84-rev12-dryrun/legs \
        --criteria criteria.json --r83-root /private/tmp/r83-construction/wt \
        --freeze /private/tmp/r84-rev12-dryrun/identity/freeze.json \
        --freeze-txt /private/tmp/r84-rev12-dryrun/identity/freeze.txt \
        --json-out /private/tmp/r84-rev12-dryrun/checker.json
python3 -B scripts/dryrun_accept.py /private/tmp/r84-rev12-dryrun/checker.json
python3 -B checks/fixtures/inject_rev12.py --run --dry-run-root /private/tmp/r84-rev12-dryrun
```

- `--freeze`/`--freeze-txt` **只用于干跑**：非默认 freeze 文件必须声明 `identity_frame="dryrun"`，
  否则 G1.0 FAIL（campaign 不能拿伪造的 freeze 块判自己）。
- 干跑数据集的时长是合成常数；它证明**仪器可用**，不是性能证据。
- 负向控制：`inject_rev12.py` 转发 `inject_rev10.py` 的 17 条（删/换/重 execute、`request_entries`
  自洽绕过、戳缺失/不等/错位、LEDGER 乱序/少行/多行、protobuf 顶层扁平化/越界字段、cursor step 错、
  阈值改动、plan 改动、drivers 改动、commit 与 LEDGER 不符）并追加 11 条 rev12 控制
  （N18–N26c：G6.8 通道文案拆分、G3.7/G3.8/G3.9 早退、G1.13/G6.16/G2.13/G5.7/G6.19、槽位耗尽三形状）。

## 9. 验证顺序（给新独立 verifier）：**V1–V25**

**固定顺序：新冻结 → 新独立验证（V1–V16）→ 全新 84 腿 → campaign 独立验证（V16）→ 反放宽重放与
矩阵（V17–V25）。** 每一步的输入都在其之前产出（无环）。

| 项 | 内容 | 通过判据 |
|---|---|---|
| V1 | 身份与 pins：重算 MANIFEST / drivers / pins；判据前缀比对 rev9；40 阈值深度比对；`plan.txt` sha | 0 mismatch |
| V2 | 缺陷 A 的真实性：用 `gate0/real-bodies/records/G0-R1.json` 的 body 重算旧/新实现 | 旧 `(0,0,0,0)`、新 `(2,1,1,0,2)` |
| V3 | A′ 的删除检测：真实 body 删一条 execute，`request_entries` 仍为 2 且 G5.8 FAIL | 通过 |
| V4 | 缺陷 B：旧字典谓词 vs 新属性谓词（随机 10k 例） | 0 差异、0 异常 |
| V5 | 缺陷 C：`rule_3a` + §7 + 生产者代码；用 N05–N07 复现 G6.6 翻红 | 4 个控制全部 FAIL |
| V6 | 缺陷 D：空 LEDGER → G1.12/G6.17；append 1 行 → 仍 PASS；改写第 3 行 → G6.17 FAIL | 通过 |
| V7 | E/F：真实 40 B body 三实现 `(2,1,1,0,2)`、span `["field-8-fixed64"]`；截断/越界各 1 例 | 0 差异、具名抛错 |
| V8 | G：H1 真实 body 的 steps/rows；删一帧后 G5.7 FAIL | 通过 |
| V9 | 用**最终冻结包**重放干跑（§8）+ 17 条负向控制 | PASS / MERGE_ALLOWED / 84 槽位 / NP-INSTRUMENT 0 |
| V10 | 无放松审计：逐条比对阈值/样本量/统计/腿序/void/fail/NP/`expected`/`byte_invariant` | 0 处放松 |
| V11 | Gate 0 证据（R1）：7 文件逐字节等于 rev10、`manifest_sha256=7830c33e…`、6 例、`mismatches=[]`、`INHERITANCE.json.source_epoch=="r84-rev10"`、`source_package_commit=="ed9695f4…"`、无 LEDGER 写入 | 全部通过 |
| V12 | 前置纪元处置：`rev12/legs/` 冻结时只有 `plan.txt`/`drivers.sha256`/`scripts/`/`_prior-epoch-*`/空 LEDGER；rev9 的 13 个目录 sha 与 `_prior-epoch-r84-rev9/MANIFEST.sha256` 一致 | 通过 |
| V13 | R3：vendored harness 与源仓库逐字节相同（**7/7**）；源/平台各有真实 body 测试 | 0 差异 |
| V14 | 冻结时序：Gate 0 采集（继承）早于干跑早于 `frozen_at_utc` 早于第一条腿；content/package/finalize 三段 diff | 通过 |
| V15 | **真实包身份回环**：`leglib.frozen_identity()` 与 `check.py::_freeze_txt_fields(freeze.txt)` 五戳两两相等；`freeze_tag_object` 为裸 `absent`；负向对照能复现 rev10 缺陷 | `G6.13=PASS` 且 `G6.16=PASS`；0 mismatch |
| V16 | **campaign 判决可得性**：84 腿证据完整 + `GATES`/`VERDICT`/`MERGE_ALLOWED`/`EXIT_SEMANTICS` + `--json-out` 可解析 + 退出码与 JSON 自洽 | 判决行存在；无 `CHECKER_ERROR`；**不**断言任何外部兼容性 |
| V17 | **反放宽重放**：用最终冻结包重放 rev11 证据，逐行比对设计 §4.1 的 30 行期望表 | 全部 30 行一致；`VERDICT != PASS`；`merge_allowed=false`；`rev11/`+`rev11-run/` 0 字节变化 |
| V18 | **崩溃免疫矩阵**：25 个输入（6 门 × 3 轴 = 18 + 3 个包级 + 4 个 v6 形状；其中第 8/10/11 项按 D 轴实例化），在 §5.3.2 的 V18 基树上构造；入口 `checks/fixtures/v18/check_matrix.py` | 每项恰好一行 `VERDICT:`/`EXIT_SEMANTICS:`；可解析 JSON（第 21 项按码 2 允许无 JSON）；无 traceback；`exit == EXIT_BY_SEMANTICS[exit_semantics]`；并集 == `{1,2,3,5}` 且 **6 ∉ 并集** |
| V18b | **`PENDING_RERUN` 可达性**：投影是总函数；门级可产出，自洽证据下被 `G2.17` 折叠 | `EXIT_BY_SEMANTICS["PENDING_RERUN"] == 6`；`phase_b` 给 `PENDING_RERUN`、`gate_mapping` 给 `NOT_PROVEN(NP-VOID)` |
| V19 | **生产者 totality**：8 种退化腿集（含 W1 零 timed 样本两形状） | 8/8 写出三文件；`warnings` 非空但不抛；W1 门 = NOT_PROVEN |
| V20 | **Gate 0 帧区分**：`dryrun` 帧接受 `synthetic:true`、`package` 帧拒绝；`package` 帧缺两件套 ⇒ FAIL；**无 SKIP** | 正反各 2 例 |
| V21 | **变异矩阵差集**：`E0 ⊆ E1`、`card(E1 \ E0)==12`、既有行期望不变、`E0 \ E1 == ∅` | 三条件全成立（**不看总数**） |
| V22 | **裁定合规**：R1 ⇒ Gate 0 逐文件 sha + 纪元声明；R2 ⇒ `commit==null` + `len(r84-void:) == Σrerun_index`；R3 ⇒ `G2.15` 只有停顿下界、无测量时间项；R4 ⇒ 耗尽槽位永不 accepted/PASS | 每条裁定都有可执行断言 |
| V23 | **无环产物顺序**：每个交付物的输入都在其之前产出；没有任何步骤引用后续步骤才实现的产物 | `forward_refs=0` |
| V24 | **新增交付物存在**：`checks/fixtures/v18/`（含 `check_matrix.py`）、`checks/fixtures/make_campaign_rev12.py`、`gate0/real-bodies/INHERITANCE.json`、`legs/scripts/` 全部存在 | `missing=[]` |
| V25 | **文档卫生**：无未转义表格管道、无 v1 错误定性残留、无 replay/dryrun 跳过字样 | `unescaped_pipe_rows=0`；`forbidden_hits=0` |

**M-1 更正（相对设计 §9/§11.3(A)/S13）**：设计三处把变更范围只写到 V1–V16，而 §9 的出口是「V1–V25
全通过」。rev12 的 runbook **覆盖 V1–V25**：V1–V16 由独立复验会话在冻结后立即执行；V17–V25 在
**首次 84 腿 campaign 之前**（V17–V18、V21–V25）与 **campaign 判决之后**（V16、V19–V20）分别执行。
这是**排期更正，不改任何判据语义**，登记在 `deviations.md`（见 §14）。

## 10. Gate 0-REAL 为什么可以继承（R1(c)）

这些 body 是 **golden wire vectors**——它们的作用是证明「同一批字节在 rev10/rev11 的解析路径下得到
相同结论」。rev12 的改动集合是**门与证据钉法**（判决可得性、槽位类型判据、三处原型更正），
**掩码、entry 记账、cursor span 三个解析函数族一行不改**；这一点由
`gate0/real-bodies/INHERITANCE.json.parser_fingerprint` 记录并在 V11 中复核。
因此这些向量仍然有效，重采只会引入新字节、破坏跨纪元可比性。
**若将来必须改解析路径**：`parser_fingerprint` 会变，V11 失败并指向重采；重采后 `source_epoch`
必须改写、`INHERITANCE.json.files` 全部重算。

## 11. 术语：`response_rows` ≡ `response_cursor_rows`

判据 `performance.response_entry_invariant.h1_extra` 的 `response_rows` **等于** raw.jsonl 的
`response_cursor_rows`（同一量、两个名字；`revision_10.cursor_span_premise_correction`）。
H1 的另一条要求是 `response_rows == 8625`（冻结 fixture 的消息数），由 `G5.8` 现算：期望值从
判据文本解析（`response_rows\s*==\s*(\d+)`），逐条断言 `response_cursor_rows == rows` 且
`== 8625`；`response_cursor_rows` 缺失的 cursor 计时样本直接 FAIL。生产者侧对应字段是
`Measurement.response_cursor_rows`（rev12 D1），`M-R12-01` 用 8625→8624 的变异证明断言有效。

## 12. 仪器边界与 Gate 0 采集记录（单一当前事实版本）

`criteria.json` 与 `thresholds.json` 逐字节等于 revision 10；rev12 的 checker 是 9,021 行的
仪器修复（`checks/check.py`，`ed2c1aeb…`）。相对 rev11（`05c13936…`，6,763 行）它是 **109 hunk /
+2,408 / −150**，包含设计 §11.3 的**全部**实现项：

- 判决可得性：5 处显式降级 + `_guard_gate`/`_guard_rows`/`_campaign_prologue` + 三处终端
  `VERDICT: CHECKER_ERROR` + `--json-out` 返回状态（D3/D4/D5/D6）；
- 新门：`G1.13`（Gate 0-X1 帧）、`G1.14`（Gate 0-B1 帧 + **冻结 `b1_pacing.gate0_b1` 的
  `rejected_requests_total` 增量 / `rate_limit` / `quota_exceeded` 断言**）、`G1.15`（Gate 0-REAL
  逐文件继承）、`G2.15`（pacing）、`G2.16`（重跑深度）、`G2.17`（槽位布局）、`G6.19`（preflight）、
  `G6.20`（LEDGER 12 键）；
- 生产者修复：`Measurement.response_cursor_rows`（D1）、`PACING` 元组键与实测停顿（D10）、
  B1 字节参考池（D8.2）、`metrics_after_stage`（D7）、同槽位重跑与 LEDGER 12 键（D12）；
- 聚合器全函数化（D2）：任一退化腿集都写三份文档，空池声明 `NOT_PROVEN` 而不是抛异常；
- `--frame package|dryrun|replay`、`--pins/--thresholds/--delta`、`--list`、`replay-expectations.json`、
  `aggregate_selfcheck.py`（8 形状）、`tests/test_producer.py`（10 用例）、V18 的 16 个 `meta` 形状
  与 **25 输入矩阵**（`checks/fixtures/v18/check_matrix.py`）。

Gate 0 在本纪元**真实采集**（端口见 §3），不是继承也不是跳过：

| 件 | 端口 | 运行 | 产物 | 机制证据 |
|---|---|---|---|---|
| Gate 0-X1 | 25110 / 25111 | 2 | `legs/_gate0-x1-run{1,2}/{summary.json,raw.jsonl,run.json,driver-summary.json,window-before.json,window-after.json}` + `gate0/x1/manifest.json` | 各 4,000 raw 行 / 20 blocks / `synthetic=false` / `launcher_stop` clean / `rejected_requests_total` 0 |
| Gate 0-B1 | 25112 / 25113 / 25114 | 3 | `legs/_gate0-b1-run{1,2,3}/…` + `gate0/b1/manifest.json` | 各 60 timed 样本 / 3 blocks / **每 run 两条实测停顿 2.001–2.010 s** / `timed_seconds` 4.191–4.293 / 60 行全 `200`+`ok` |

- 二进制：`platform a51b5725…`、`worker_candidate b6952052…`、`launcher 10c44c8a…`、
  `seed_fixture 092c2ad7…`（= `freeze.json.gate0.real_bodies.binaries`，逐条相同）。
- 配额：默认（`max_sessions=16`、`max_concurrent=100`、`rps=500`、`max_result_bytes=4 MiB`）。
- 每次采集一条一次性隔离栈（`/private/tmp/r84-stageA-exec/runs/gate0-*`），采集后容器停止；
  原始 body 与 manifest 保留在包内。
- **端口偏差（D-36）**：设计把 Gate 0-B1 放在 25120–25129；本轮任务书只允许 25110–25119，
  三次 B1 采集因此落在 25112–25114。`G1.13`/`G1.14` 只拒绝 25000–25083。
- **为什么这能让两个门可求值**：`concurrency_x1`/`soak` 的前置条件是
  `performance.gate0_x1_instrument`；`G1.13` 在 `package` 帧要求两个 run 目录存在、
  `synthetic=false`、每个文件 sha 与 `gate0/x1/manifest.json` 逐条一致、端口不落在测量腿区间。
  缺失或不符 ⇒ FAIL，不是 SKIP。

## 13. `--frame replay` 的语义（V17 的执行前提）

- `--frame replay` **只**改变三件事：允许 `--freeze` 指向另一个 `identity_frame=package` 的包；
  报告的 `identity_frame`/`evaluator`/`subject_package` 披露正在用哪个评估器评哪个包；
  强制 `MERGE_ALLOWED: false`（`merge_blocked_reason = "identity_frame=replay"`）。
- 它**不**改变任何检查的求值逻辑，也**绝不**写进 `freeze.json`/`freeze.txt`。
- `--pins/--thresholds/--delta` 三个纯附加路径参数让同一份 checker 评另一个包的证据；
  默认值仍是包内文件，campaign 路径行为不变。

## 14. 本冻结包**不做**的事（scope）

- **不运行 84 腿 campaign**；`legs/` 只含 `plan.txt`、`drivers.sha256`、`scripts/**`、
  `_prior-epoch-*`、Gate 0 采集目录与 0 字节 `LEDGER.jsonl`。`measurement_legs_at_freeze = 0`。
- **不重采 Gate 0-REAL**（R1：按字节继承 rev10）。
- 干跑使用合成常数时长，只证明仪器可用，**不是性能证据**。

## 15. 偏差登记

见包内 `deviations.md`（D-29 起的实现偏差与本轮 D-38 起的新增偏差）。
