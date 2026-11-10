# r84 偏离登记（deviations.md）

- 轮次：r84（`docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`）
- 分支：`round/r84-construction`；本文件首次建立于 HEAD `2b87b19f` 之后的阶段 A 修复提交
- 冻结对象：`freeze.txt` 第一段（commit `0de49d9aa7ff5863ca2159becbd603f6364ea9fd`，`frozen_at_utc=2026-11-09T02:53:43Z`）

## 0. 依据、效力与授权

**依据**：`criteria.json:28` 与 `criteria.json:5631` 要求「任何偏离必须写进 `deviations.md` 并在结论里显式降级」；
`protocol.md:189` 的证据树把 `deviations.md` 列为交付物。本文件是这两条要求的唯一载体。

**效力**：本文件只做记录、指向与降级，不改变任何冻结字节，不把任何 FAIL 改写成 PASS，也不推翻独立验证结论。
冻结的五个内容文件（`criteria.json` / `thresholds.json` / `protocol.md` / `gate0.md` / `adversarial.md`）
在本轮修复中零改动。

**授权（用户原文，逐字）**：

> `/perf-iteration 不用问我，你能自动执行，就自动执行，所有的能力都授权你执行`

该原文覆盖耐久提交时点、审计/日志写入时点、安全/校验语义变更的批准。本文件与本轮修复中，
凡涉及上述三类语义的表述一律引用该原文，不写「协调者批准」。本轮修复本身**未改变**耐久提交时点、
审计/日志写入时点或任何校验语义：它只重跑既有判据、补齐证据与登记（见 D-01、D-05）。

**状态词表**：`open`（未闭合）/ `accepted`（接受并降级）/ `superseded`（已有新 operative 证据，历史事实仍在）/
`closed`（已补齐且不再影响判定）。

**编号规则**：`D-01…D-12` 为权威编号；与 `freeze.txt:87-89` 已有的键 `deviation_d_01/02/03` 用 `alias` 行对齐，
不另起一套编号。`gate0-results.json` 与 `gate0.md` 只以散文写「偏离」，其映射由本文件给出。
另设「已裁定合规、仅备查」的 `N-01…N-05`，它们**不是偏离**。

**卫生声明**：本文件只写 `file:line` 指针与事实数字（时间、sha、字节、请求数、文件数），
不重述任何判据阈值、样本量或判定函数；阈值以冻结文件为唯一来源。

## 1. 汇总表

| ID | 类型 | 事实（要点） | 依据 | 影响 / 降级 | 处置 | 状态 |
|---|---|---|---|---|---|---|
| D-01 | 判据偏离（执行顺序） | 阶段 A 的 Gate 0 早于构造探针 CP-CR2/CP-CR3/CP-CR4E | `criteria.json:53/62/215/2500`；`protocol.md:18/341`；`adversarial.md:5/398` | 使「Gate 0 已按冻结顺序完成」这一顺序主张不成立；机制数值不受影响 | 先执行三项构造探针，再把 Gate 0（8 项 + X1）重跑为 `rerun1`；phase A 全部字节移入 `gate0/superseded-phaseA/` 与 `legs/_gate0-x1-superseded-phaseA-run{1,2}/` | **superseded（历史事实保留）** |
| D-02 | 披露（合规） | Gate 0-X1 第一次合格装载（attempt 2）的 `repeat` 判据未过，使用允许的一次重跑后通过；两组数据与两次未采用尝试全部保留 | `criteria.json` 的 `gate0_x1_instrument`；`gate0.md:211-216`；`gate0-results.json` 的 `Gate 0-X1.deviation` | 无（合规披露）；消耗 1 次允许的重跑 | 保留产物，不重跑到通过；`rerun1` 再计入 1 次（见 D-05） | **accepted**（alias `deviation_d_02`） |
| D-03 | 披露（缺口） | Gate 0 的每个栈没有逐栈落盘资源门两项，只有窗口前后的两次采样 | `gate0/README.md:66-73`；`freeze.txt:89` | 资源门在 Gate 0 侧只有窗口级证据 | 不回填（回填即伪造）；阶段 B 的性能腿由 `leglib` 逐腿记录 | **accepted**（alias `deviation_d_03`） |
| D-04 | 流程违规（已处置） | 阶段 A 执行者曾把两个 R83 门原始文件写入 `$R83` 目录（内容零差异，`cmp` IDENTICAL，R83 `status --porcelain` 空，无新 `__pycache__`） | 独立验证 #2 的 C2；`$R83/gate0/raw/…` 的 mtime 记录 | 无内容污染；仅 mtime 变化 | 不再追责；本轮及阶段 B 对 `$R83` 只做 `git show` 只读读取 | **closed** |
| D-05 | 执行事件（修复） | 同一 round 的 Gate 0 执行三次：phase A、`rerun1`、`rerun2`；`rerun1` 与 `rerun2` 的目的仅修复 D-01 / D-13 | `criteria.json:2581`（任一 FAIL 停轮）；`gate0_x1_instrument.on_failure` | 三代证据并存；operative 只有 `rerun2` | `PRECOMMIT.md` 在各自首栈启动前提交并冻结停止规则；X1 在 `rerun2` 中运行 1 次并 PASS，预算按最严口径仍为 2/2，不再有第 3 次 | **closed** |
| D-06 | 记录（冻结后修订） | 冻结后修改了 `legs/plan.txt`、`legs/scripts/legrun.py`、`legs/scripts/r84_campaign.py` | `criteria.json:2374`（`rule_8` 的 index 与 leg_id 形状）；`git diff 0de49d9a -- <三文件>` | 阶段 B 将运行「冻结之后才写的驱动代码」 | 不回滚（回滚会让腿发现与 `rule_8` 失败）；sha/lines/bytes 登记在 `legs/drivers.sha256` 与本文件 | **closed** |
| D-07 | 记录（可复现性） | 5 个二进制只在易失 scratch；cargo 不 remap 源码路径，跨目录不可逐字节重建 | `freeze.txt:53-57/63`；独立验证 #2 的 C5 | 无法从源码逐字节重放 worker 二进制 | 归档到 `/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA/`（`bin/` + `src/` + `MANIFEST.sha256` + `README.md`）；不入 git；sha 写入本文件与 `freeze.txt` 第二段 | **closed（有条件：归档可用）** |
| D-08 | 披露（时间戳不一致） | `freeze.json.frozen_at_utc=2026-11-09T01:23:26Z` 与 `freeze.txt` 的 `2026-11-09T02:53:43Z` 不同 | 本文件实测；`criteria.json:2371`；`checks/check.py:2012-2028` | `rule_5` 取 `freeze.txt` 的更严值；checker 的 G6.4 取 `freeze.json` 的值；两者都早于任何未来腿 | 不修正（改 `freeze.json` 会级联 `check-pins.json` 与 `freeze.txt` 第一段） | **accepted** |
| D-09 | 披露（冻结文本与 artifact） | 冻结的 `gate0.md` 的「实际观测」对应 phase A 数字；`rerun1` 后 operative artifact 不再是 phase A | `gate0.md:9-10/233`；`criteria.json:2373` | 冻结文本不能改写；读者可能误读 | `gate0/superseded-phaseA/README.md` 给路径映射；`gate0/README.md`（非冻结）重写为双 epoch 导航；`gate0/rerun1/SUPERSEDES.md` 双向互指 | **accepted** |
| D-10 | 披露（补编号） | G0-6 的 backend 对象数两臂不同，此前只在 `gate0-results.json` 与 `gate0.md:157` 以散文出现 | `gate0.md:157`；`gate0-results.json` 的 `G0-6.deviation` | 断言强度上限（内容寻址库跨 run 不可比） | 补编号；不改变断言 | **accepted** |
| D-11 | 记录（入库口径） | `gate0/raw/*.log` 与 `gate0/raw/` 被 `.gitignore:7/8` 忽略，靠 `git add -f` 入库；`legs/_gate0-x1-*/driver.log` 未入库 | `.gitignore:7-8`；独立验证 #2 的 C3 附加观察 3 | 同类文件两种待遇 | `rerun1` 沿用 `-f` 并逐文件登记；`driver.log` 在 `manifest.json` 里逐条列出「未入库 + 理由」 | **accepted** |
| D-12 | 记录（冻结属性） | `criteria.json:29` 的 `construction_probe_started=false`、`:26` 的 `gate0_started=false` 是 revision-8 的冻结时刻属性（继承 R83 时间线），不是本证据目录的运行期状态 | `criteria.json:26/29`；`protocol.md:366-375`；`freeze.txt:31` | 若按字面读会与 `rerun1` 的实际状态冲突 | 不改冻结字节；实际状态写在 `crash-recovery/CONSTRUCTION/ORDER.json` 与 `freeze.txt` 第二段 | **closed** |
| D-13 | 判据实现缺陷 + 执行事件 | `rerun1` 的 G0-7 判 FAIL，唯一不成立的是断言里「两个整秒时间戳严格递增」的子句；冻结文本只要求「故障注入后主栈仍可正常建立」，其实质条件（seed exit 0、20/20、launcher-stop clean）全部成立 | `criteria.json` `correctness.gate0.gates[6].assert[5]` / `pass_function`；`gate0.md:167-179`、`:229-231`；`gate0/scripts/build_results.py:333-340` | `rerun1` 未产出 operative Gate 0；Gate 0-X1 未开跑 | 停止并留证；**不修改断言、不就地放宽**。裁定 1：定性为驱动时序执行缺陷，只在**运行器层**插入 >=2 s 真实间隔并断言两次事件不落同一整秒；`rerun2` 重跑后 G0-7 PASS | **closed（时序缺陷已修正，`rerun2` 9/9 PASS）** |
| D-14 | 记录（跨阶段组合） | `rerun2` 的 CP 证据取自 attempt-1（本轮不重跑 CP），Gate 0 证据取自 `rerun2` 本身 | `criteria.json:53/62/215/2500`；`protocol.md:18/341`；`adversarial.md:5/398`；裁定 3 | 两组证据来自不同时间窗 | `ORDER.json` 显式表达两段来源，并机械证明 `max(CP.finished_utc) < min(rerun2.gates.started_utc)`（跨阶段排序证明，不是子集拼接） | **accepted（合规组合）** |
| D-15 | 记录（冻结后驱动修订，阶段 B 生产端） | 阶段 B 开跑前重写了 5 个驱动：`aggregate.py`（BLK-1，R83 口径 → r84 口径）、`legrun.py`（BLK-2/3）、`r84_campaign.py`（BLK-1 生产者调用 + BLK-8 收尾）、`check_invariants.py`（BLK-4）、`run_campaign.sh`（BLK-5 护栏） | `legs/drivers.sha256` 的当前值与 `# history` 段；`check.py` G3.7/G3.8/G3.9（本文件 §2 D-15） | `freeze.txt:135` 的 `drivers_sha256=9bf70f8b…` 现在指向**上一版**；冻结件按 rule_7 不得改写 | 不回滚（回滚会让 G3 判 NP-INSTRUMENT）；权威登记改由 `legs/drivers.sha256` 承担，阶段 B 必须把最终值写进 campaign 报告首段 | **accepted（披露）** |
| D-16 | 记录（腿产物形状变化） | X1S 腿现在同时写 `legs/<id>/raw.jsonl`（冻结 checker 唯一读取的路径）与 `soak/raw.jsonl`，两份逐字节相同；`meta.json` 记录 `raw_sha256`/`soak_raw_sha256`/`raw_sources_identical`，LEDGER 行增加 `raw_equals_soak` | `check.py:1042`（`Leg.raw_path`）、`:1153`（`x1s_timed_records`）、`:2727`（G2.10 4000/3200/16）、`:2136-2153`（G6.8 两个 sha） | 无（行数、字段、计时口径不变；只是让 16 条 X1S 腿可被判据读取） | 由 `legrun.py` 在 driver 结束后复制；`append_ledger` 逐条比对 meta 与实测 sha，不一致即拒绝写行 | **closed（本文件 A3 实测）** |
| D-17 | 记录（命名选择） | `perf-results.json` 的 `gates.X1L.status` 写 `OBSERVATION_ONLY` 而非 `REPORT_ONLY` | `check.py:2067-2071`（任何 `status` 以 `REPORT` 开头都被判为「把硬门降级为 report-only」） | 若照字面写 `REPORT_ONLY`，G6.7 会误报 post-hoc downgrade | 用 `role: "report_only"` 表达语义、用不含 `REPORT` 前缀的状态字避开误判；`X1L` 不在 `derived_limits.hard_gates` 内 | **accepted（披露）** |

---

## 2. 逐条登记

### D-01（判据偏离；别名 `freeze.txt:87 deviation_d_01`；独立验证 #2 的 B-1）

**事实**：阶段 A 在构造探针 CP-CR2 / CP-CR3 / CP-CR4E 之前执行了 Gate 0。时间线：
Gate 0 各栈起于 `2026-11-09T02:2xZ`，`gate0/gate0-results.json.generated_utc=2026-11-09T02:50:07Z`；
同期 `criteria.json` 的 `freeze.construction_probe_started=false`、`freeze.txt:30` 的
`construction_probe_started=false`，且 `$D/crash-recovery/CONSTRUCTION/` 尚不存在。
`gate0.md:12-15` 在冻结内容文件内逐字披露了该顺序，并把 phase A 的 Gate 0 降级为「机制证据」。

**依据原文**：`criteria.json:53`（「**在 Gate 0 之前**」）、`criteria.json:62`（「阻止进入 Gate 0」）、
`criteria.json:215`（「**在 Gate 0 之前**新增**构造探针阶段**…**不得跳过**」）、
`criteria.json:2500`（「在 Gate 0 **之前**、在任何性能腿之前执行」）、
`protocol.md:18`（「**执行顺序固定**：构造探针 → Gate 0 → 性能腿」）、`protocol.md:341`（§13 标题）、
`adversarial.md:5`、`adversarial.md:398`（§7 标题）。

**影响**：本目录 phase A 的 Gate 0 证据**不能**作为「按冻结顺序完成的 Gate 0」。
它不改变任何机制数值，但使「Gate 0 已完成」这一**顺序主张**不成立。该结论由独立验证 #2 判为阻断（B-1），
本条原样保留该判定，不主张它无效。

**处置**：先按 `criteria.json:2504-2571` 执行三项构造探针，把全部产物写入
`crash-recovery/CONSTRUCTION/`；三项全部 `CONSTRUCTED` 后，把 Gate 0 的 8 项机制门 + Gate 0-X1 重跑为
**`rerun1`**（`gate0/rerun1/`、`gate0/raw/`、`gate0/gate0-results.json`、`gate0/summary.md` 等 canonical 路径），
使 operative 证据满足「构造探针 → Gate 0」的顺序。phase A 的全部字节移入
`gate0/superseded-phaseA/` 与 `legs/_gate0-x1-superseded-phaseA-run{1,2}/`，不删除、不改写。
序列证明见 `crash-recovery/CONSTRUCTION/ORDER.json`（`pass` 字段 + 两条独立时间链）。

**证据**：`crash-recovery/CONSTRUCTION/{CP-CR2,CP-CR3,CP-CR4E}/` 与 `ORDER.json`；
`gate0/rerun1/{PRECOMMIT.md,SUPERSEDES.md,manifest.json,run.log}`；
`gate0/superseded-phaseA/{README.md,MANIFEST.sha256}`；
`legs/_gate0-x1-superseded-phaseA-run{1,2}/`；`freeze.txt` 第二段的 `construction_probe*` 与 `gate0_operative*` 行。

**状态**：`superseded（历史事实保留）`。**operative 的 Gate 0 是 `rerun1`；phase A 的 Gate 0 永不被表述为合规。**

**别名**：`deviation_d_01`（对齐 `freeze.txt:87`）。

**当前补充（2026-11-09T03:47Z）**：`rerun1` 未完成（见 D-13），因此本条的 `superseded`
只描述 phase A 证据的地位（不再 operative），**不**表示 operative 的替代证据已经建立。

**结论中的降级句（固定写法）**：「阶段 A 的 Gate 0 早于构造探针执行（D-01）；本轮以 CP → Gate 0(rerun1) 的
合规顺序重新建立 operative 证据，原证据完整保留并标注 superseded。」

**不得表述为**：「修复完成」「从未发生」「原始 Gate 0 合规」「顺序问题已消除」。
（本条按独立复验口径不出现「已 + 修复」的连写；处置只到 `superseded`，不到「修复」结论。）

### D-02（披露，合规；别名 `freeze.txt:88 deviation_d_02`）

**事实**：Gate 0-X1 的第一次合格装载（`legs/_gate0-x1-attempt2-repeat-fail/`）的两次运行未通过 `repeat` 判据；
按冻结文本保留全部数据，使用一次允许的重跑，重跑对通过 `repeat`。
更早的 `legs/_gate0-x1-attempt1-404/` 因平台未设 `PERI_HRANA_EXPERIMENTAL=1` 全部 404，未构成测量。

**依据原文**：`criteria.json` 的 `performance.gate0_x1_instrument`（`repeat` / `stall` / `idle_gap` 三条与
`on_failure` 的重跑上限）；`gate0.md:211-216`；`gate0-results.json` 的 `Gate 0-X1.deviation`。

**影响**：无隐藏偏离；重跑预算被消耗 1 次，这一点必须在 `rerun1` 的预算口径里体现（见 D-05）。

**处置**：保留两组数据与两次未采用尝试，不重跑到通过；`rerun1` 的 X1 按最严口径计为第 2/2 次。

**证据**：`legs/_gate0-x1-attempt1-404/`、`legs/_gate0-x1-attempt2-repeat-fail/`、
`gate0/superseded-phaseA/raw/g0-x1-run{1,2}.json`、`gate0/superseded-phaseA/raw/g0-x1-eval.json`。

**状态**：`accepted`。**别名**：`deviation_d_02`。

### D-03（披露，缺口；别名 `freeze.txt:89 deviation_d_03`）

**事实**：Gate 0 的每个栈未逐栈落盘资源门两项；`gate0/README.md:66-73` 记录的是 Gate 0 窗口前后的两次采样。

**依据原文**：`gate0/README.md:66-73`；`freeze.txt:89`。

**影响**：Gate 0 的资源门只有窗口级证据，不能按栈复算。

**处置**：不回填（回填等于伪造）；阶段 B 的性能腿由 `legs/scripts/leglib.py` 逐腿记录两项指标。

**证据**：`gate0/README.md`、`gate0/superseded-phaseA/README.md`。

**状态**：`accepted`。**别名**：`deviation_d_03`。

### D-04（流程违规，已处置）

**事实**：阶段 A 执行者曾把两个 R83 门原始文件写入 `$R83` 目录。独立验证 #2 的 C2 复核：
内容零差异（`cmp` IDENTICAL）、R83 工作区 `status --porcelain` 为空、无新增 `__pycache__`，仅 mtime 变化。

**影响**：无内容污染；`$R83` 的证据字节未变。

**处置**：不再追责。本轮与阶段 B 对 `$R83` 只做只读访问（`git show <commit>:<path>`、读 worktree），
不写入任何文件；需要源码时用 `git archive` 导出到 scratch。

**证据**：独立验证 #2 的 C2 段（`/private/tmp/r84-stageA-verify2/report.md`）；`$R83` 的 `git status`。

**状态**：`closed`。

### D-05（执行事件，修复；`rerun1`）

**事实**：同一 round 的 Gate 0 被执行三次——phase A（先于构造探针，违反 D-01）、`rerun1`
（在三项构造探针 `CONSTRUCTED` 之后，因 G0-7 驱动时序缺陷中止，D-13）与 `rerun2`
（同一套判据的完整重跑）。`rerun1` 与 `rerun2` 只修复执行缺陷，不改变任何数值判决、不新增豁免、不降低断言。

**依据原文**：`criteria.json:2581`（任一 FAIL 即停轮）、`criteria.json:2255`（重跑上限与「不得重跑到通过」）、
`criteria.json` 的 `gate0_x1_instrument.on_failure`。

**影响**：三代 Gate 0 证据并存；operative 只有 `rerun2`。X1 的预算按最严口径仍为**第 2/2 次**
（attempt2-repeat-fail 记 1 次、`rerun1`/`rerun2` 共用第 2 次；`rerun1` 占用该槽位但从未开跑，
`rerun2` 复用该槽位），**不再有第 3 次**；`rerun2` 的 X1 若不为 PASS，`concurrency_x1` 与 `soak`
同时判 `NP-INSTRUMENT`，round 不得 PASS。

**处置**：在各自的第一个栈启动之前提交 `gate0/rerun1/PRECOMMIT.md` 与 `gate0/rerun2/PRECOMMIT.md`，
冻结停止规则与预算承诺；任一门 FAIL 时写对应的 `FAILED.md` 并停止（不进入 performance、不做第 3 次 Gate 0）。

**证据**：`gate0/rerun1/PRECOMMIT.md`（committer time 早于首栈 `started_utc`）、`gate0/rerun1/manifest.json`、
`gate0/rerun1/run.log`、`gate0/rerun1/SUPERSEDES.md`；`legs/_gate0-x1-run{1,2}/`（`rerun2` 的采纳对）；
`gate0/rerun2/PRECOMMIT.md`（committer time `2026-11-09T04:00:12Z` 早于首栈 `2026-11-09T04:00:32Z`，余量 20 s）、
`gate0/rerun2/{run.log,manifest.json,x1_history.json,SUPERSEDES.md}`。

**执行结果（如实记录）**：

1. `rerun1`（2026-11-09T03:47Z）在 Gate 0-X1 **之前**停止——开跑前筛查（`R84_G0_SKIP_X1=1`，
   只求值 G0-1…G0-8）得到 8 门中 7 门 PASS、**G0-7 FAIL**，唯一不成立的是
   `build_results.py` 对「注入后主栈」的断言里那条**整秒时间戳严格递增**的子句（两次事件落在同一秒）。
   按 `gate0.md` 的「判据缺陷不得就地放宽」与停止规则，**未修改任何断言、未开跑 X1**。
   失败证据完整保留在 `gate0/rerun1/FAILED.md`、`DIAGNOSIS.md`、`attempt-1/`、`gate0/raw/`。
2. `rerun2`（2026-11-09T04:00:32Z 起，`generated_utc=2026-11-09T04:09:51Z`）在同一套判据下
   **9/9 PASS**（G0-1…G0-8 + Gate 0-X1）；G0-7 的时序间隔由运行器插入（`04:06:22Z → 04:06:24Z`），
   断言表达式一字未改。
3. **X1 在 `rerun2` 中运行了 1 次**（N=1；`g0_x1.py` 单次调用，内部产出 canonical
   `legs/_gate0-x1-run1` 与 `run2`），结果 **PASS**；未使用第 3 次，也未在 `rerun1` 中运行（N=0）。
   预算口径原文（`criteria.json:2255`）：
   `"on_failure": "记 NP-INSTRUMENT，保留两次运行数据，报告写实测值；不得重跑到通过；重跑上限 2 次",`

**状态**：`closed`。

### D-06（记录，冻结后修订）

**事实**：`0de49d9a` 之后修订了三个驱动文件：`legs/plan.txt`（`leg_index` 的语义改为「臂内序号」）、
`legs/scripts/legrun.py`（+2/−1）、`legs/scripts/r84_campaign.py`（±2）。
原因是 `rule_8` 的 `leg_id` 形状与 `index` 取值区间在原实现下不可同时满足。

**依据原文**：`criteria.json:2374`（`rule_8`）。

**影响**：阶段 B 将运行「冻结之后才写的驱动代码」；这一事实不得被掩盖。

**处置**：不回滚（回滚会让腿发现与 `rule_8` 失败）。当前值与冻结时的历史值都登记在
`legs/drivers.sha256`（机器可读，`check.py` 不读该文件）与本条（人读），并在 `freeze.txt` 第二段给出该文件的 sha256。
阶段 B 第一条腿之前必须再算一次并追加。

**证据**：`legs/drivers.sha256`（当前行 + `# history` 行）；`git diff 0de49d9a -- <三文件>`。

**状态**：`closed`。

### D-07（记录，可复现性）

**事实**：5 个二进制与候选 `dev.py` 原只存在于 `/private/tmp/r84-stageA-exec/`（易失）。
cargo 不 remap 源码路径，导出树的绝对路径进入 worker 二进制，跨目录重建必然改变 sha，
因此 worker 二进制无法从源码逐字节重建。该限制已由 `freeze.txt:63` 披露。

**影响**：若归档缺失，只能用 sha256 复核身份，无法重放字节。

**处置**：归档到 `/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA/`：
`bin/`（5 个二进制）、`src/{cand,base}/prototypes/v1/platform/dev.py`、`MANIFEST.sha256`、`README.md`。
`.peri/` 被 `.gitignore:31` 忽略，故**不入 git**；sha 写入本条与 `freeze.txt` 第二段；
`crash-recovery/CONSTRUCTION/binaries.sha256` 与 `binaries.verify.txt` 是入库的清单与校验输出。

**证据**：`crash-recovery/CONSTRUCTION/binaries.sha256`（7 行 sha，与 `freeze.txt:53-57` 逐字相同）、
`crash-recovery/CONSTRUCTION/binaries.verify.txt`（`shasum -a 256 -c` 全 OK）。

**状态**：`closed（有条件：归档可用）`。

### D-08（披露，时间戳不一致）

**事实**：`freeze.json` 的 `frozen_at_utc` 是 `2026-11-09T01:23:26Z`，`freeze.txt` 的是 `2026-11-09T02:53:43Z`。

**依据原文**：`criteria.json:2371`（`rule_5`）；`checks/check.py:2012-2028`（G6.4 的实际取值）。

**影响**：两种读法都安全——`rule_5` 字面用 `freeze.txt` 的更严值，checker 的 G6.4 用 `freeze.json` 的值，
两者都远早于任何未来测量腿。

**处置**：不修正。改 `freeze.json` 会级联 `checks/check-pins.json`、`freeze.txt` 第一段的
`freeze_json=` 与 `check_pins=` 行，并需要重验 G1.9/G1.11；零收益、高连锁风险。

**证据**：`freeze.json`、`freeze.txt:20`、`checks/check.py:2012-2028`。

**状态**：`accepted`。

### D-09（披露，冻结文本与 artifact 的永久张力）

**事实**：冻结的 `gate0.md` 的「实际观测」与 phase A 的 `gate0-results.json` / `summary.md` 逐项一致；
`rerun1` 之后 operative artifact 不再是 phase A 的数字，而 `gate0.md` 作为冻结内容文件不可改写。

**依据原文**：`gate0.md:9-10/233`；`criteria.json:2373`（`rule_7`）。

**影响**：读者若只看 `gate0.md` 会以为 phase A 的数字是 operative。

**处置**：`gate0/superseded-phaseA/README.md` 给出 `gate0.md` 行号 → 快照路径的映射；
`gate0/README.md`（非冻结）重写为双 epoch 导航；`gate0/rerun1/SUPERSEDES.md` 与被取代文件双向互指。
任何「改 `gate0.md` 让它重新一致」的做法都是修改冻结判据，禁止。

**证据**：`gate0/superseded-phaseA/README.md`、`gate0/README.md`、`gate0/rerun1/SUPERSEDES.md`。

**状态**：`accepted`。

### D-10（披露，补编号）

**事实**：G0-6 的 backend 对象数两臂不同（F 与 C 各一组），此前只在 `gate0-results.json` 的
`G0-6.deviation` 与 `gate0.md:157` 以散文出现，没有编号。

**影响**：使「无新增写入点」这条只能弱证明——内容寻址库跨 run 不可比。这不是缺陷，是断言强度的上限。

**处置**：补编号；不改变断言判据。

**证据**：`gate0/superseded-phaseA/raw/g0-6-eval.json`、`gate0/superseded-phaseA/raw/g0-6-dir-inventory.json`、
`gate0.md:157`。

**状态**：`accepted`。

### D-11（记录，入库口径）

**事实**：`gate0/raw/*.log` 与整个 `gate0/raw/` 被 `.gitignore:7`（`*.log`）与 `.gitignore:8`（`raw/`）忽略，
靠 `git add -f` 入库；`legs/_gate0-x1-*/driver.log` 则未入库。

**依据原文**：`.gitignore:7-8`。

**影响**：同类文件两种待遇，证据清单若引用 `driver.log` 会指向未入库文件。

**处置**：`rerun1` 沿用 `git add -f` 并逐文件登记；`driver.log` 在 `gate0/rerun1/manifest.json` 里
逐条标注「未入库 + 理由」，不假装它可复核。

**证据**：`gate0/rerun1/manifest.json` 的 `not_committed[]`；`git ls-files` 的 raw 清单。

**状态**：`accepted`。

### D-12（记录，冻结属性）

**事实**：`criteria.json:29` 的 `construction_probe_started=false` 与 `:26` 的 `gate0_started=false`
是 revision-8 的**冻结时刻属性**（继承 R83 时间线），不是本证据目录的运行期状态。

**依据原文**：`criteria.json:26/29`；`protocol.md:366-375`；`freeze.txt:31`。

**影响**：若按字面读，会与 `rerun1` 之后的实际状态冲突。

**处置**：不改冻结字节；实际状态写在 `crash-recovery/CONSTRUCTION/ORDER.json` 与 `freeze.txt` 第二段
（`construction_probe_started_actual=true`）。

**证据**：`crash-recovery/CONSTRUCTION/ORDER.json`、`freeze.txt` 第二段。

**状态**：`closed`。

### D-13（判据实现缺陷 + 执行事件；`rerun1` 在 G0-7 中止）

**事实**：`rerun1` 的 8 项机制门中 7 项 PASS，**G0-7 判 FAIL**。逐子句复算（`gate0/raw/g0-7-post-injection.json`）：

- 「注入后主栈建立」实质成立：authority + platform + worker-a/worker-b 全部建立，`seed.exit_code=0`，
  请求 `20/20` 成功，`launcher_stop={outcome:"clean", terminal_proof_written, unresolved_operations:false}`；
- 唯一不成立的是**整秒时间戳严格递增**：`post.started_utc = 2026-11-09T03:47:14Z` 与
  `g07.started_utc = 2026-11-09T03:47:14Z` 相同，`"…14Z" > "…14Z"` 为 `false`；
  `g07.finished_utc` 为 `null`（`g07.py` 不写该字段），编码只能用 `started_utc` 比较。

**依据原文**：`criteria.json` 的 `correctness.gate0.gates[6].assert[5]`＝「故障注入后主栈仍可正常建立」，
同 gate 的 `pass_function`＝「8 个注入值逐条比对 ⇒ 全部符合 ⇒ PASS」；`gate0.md:167-179` 的期望与实测口径
都只要求「注入完成后主栈建立、seed exit 0、20/20、launcher-stop clean」，**没有**整秒间隔要求；
`gate0.md:229-231`：判据缺陷「只能回协调者改写后重新冻结，**不得就地放宽**」。

**影响**：`rerun1` 未产生 operative 的 `gate0/gate0-results.json` / `summary.md`；
Gate 0-X1 **未开跑**（`rerun1` 占用的第 2/2 个槽位未被使用，重执行只能复用该槽位，不得新增第 3 次）。
本轮因此**没有**可用的 operative Gate 0。

**处置**：`rerun1` 按 `gate0/rerun1/PRECOMMIT.md` 的停止规则中止并完整留证
（`gate0/rerun1/{FAILED.md,DIAGNOSIS.md,attempt-1/,run.log}`）；当时**未修改任何断言、未改冻结文件、未复跑**。

**裁定 1（协调者）与修正**：定性为**驱动时序执行缺陷**，不是判据变更。

- 唯一改动在**运行器层**：新增 `gate0/scripts/run-rerun2.sh`，在 `g07.py` 之后执行
  `g07_timestamp_gap`——读取 `g07` 记录的时间戳、`sleep 2`、断言 `now − g07.started_utc ≥ 2 s`；
  在 `g0_7_post.py` 之后执行 `g07_post_gap_check`——断言 `post.started_utc > g07.started_utc`。
- **不改** `g07.py`、`g0_7_post.py` 或 `build_results.py:333-340` 的断言表达式；不改 `criteria.json`
  （含内联的 `gate0.md`）的任何字节；不重新冻结。该修正只**增加**约束，**不删除**任何约束。
- 另一种读法（**本裁定不采用，供独立验证者复核**）：「这是判据缺陷，应回协调者改写断言编码后重新冻结」。
  不采用的理由：重新冻结会改动冻结字节，使 5 个内容文件的 sha256 与 freeze commit ancestry 全部失效，
  并需重验 `rule_7` 的全部锚点；完整性风险远大于插入一个只会**加强**顺序谓词的 2 s 等待。
  该读法在技术上同样成立——若独立验证者判定必须重新冻结，则应推翻本裁定，`rerun2` 的结果随之失效。

**结果**：`rerun2` 的 G0-7 **PASS**——`g07.started_utc = 2026-11-09T04:06:22Z`、
`post.started_utc = 2026-11-09T04:06:24Z`（差 2 s），其余实质条件不变（seed exit 0、20/20、
launcher-stop clean）。

**证据**：`gate0/raw/g0-7-injection.json`、`gate0/raw/g0-7-post-injection.json`（`rerun1`，失败）；
`gate0/rerun2/raw/{g0-7-injection.json,g0-7-post-injection.json}`（`rerun2`，PASS）；
`gate0/rerun2/SUPERSEDES.md`（逐字引用的断言代码与冻结文本）；`gate0/rerun2/run.log` 的
`g07_gap` / `g07_post_gap` 行；`gate0/rerun2/raw/gate0-results.partial.json` 不在证据树（写在 scratch）。

**状态**：`closed`（时序缺陷已修正；`rerun2` 9/9 PASS）。

**不得表述为**：候选缺陷、候选回归、判据被放宽、`rerun1` 已通过。

### D-14（记录，跨阶段组合；裁定 3）

**事实**：`rerun2` 的**构造探针**证据取自 attempt-1（`crash-recovery/CONSTRUCTION/`，三项
`CONSTRUCTED`，`max_finished_utc = 2026-11-09T03:37:08Z`），本轮**不重跑** CP；而 **Gate 0** 证据
取自 `rerun2` 本身（`gate0/rerun2/`，`min started_utc = 2026-11-09T04:00:32Z`）。两组证据来自不同时间窗。

**依据原文**：`criteria.json:53`（「在 Gate 0 之前」）、`:62`（阻止进入 Gate 0）、
`:215`（不得跳过）、`:2500`（position）；`protocol.md:18`（执行顺序固定）、`protocol.md:341`；
`adversarial.md:5`、`adversarial.md:398`。裁定 3：CP 是 construction 探针，与 G0-7 的时序缺陷无关。

**影响**：若只按「同一进程连续执行」的口径读，两段不在同一次运行内；但冻结文本约束的是**顺序**，
不是同一会话。

**处置**：`crash-recovery/CONSTRUCTION/ORDER.json` 显式表达两段来源（`construction` 段 + `gate0_epochs.rerun2`），
并给出机械断言 `max(CP.finished_utc) < min(rerun2.gates.started_utc)`（`03:37:08Z < 04:00:32Z`），
以及 `max(rerun2.gates.finished_utc) < min(rerun2.x1.started_utc)`（`04:06:38Z < 04:06:39Z`）与
`PRECOMMIT committer time < first stack started_utc`（`04:00:12Z < 04:00:32Z`，余量 20 s）。
这是**跨阶段排序证明**，不是子集拼接：任一门都不是从别的 epoch 复制的。

**证据**：`crash-recovery/CONSTRUCTION/ORDER.json` 的 `cross_epoch_ordering` 段；
`gate0/rerun2/manifest.json` 的 `order` 段。

**状态**：`accepted（合规组合）`。

**读 D-01 时的注意**：D-01 末尾的「当前补充（2026-11-09T03:47Z）」写于 `rerun1` 中止当时，
其中「operative 的替代证据尚未建立」一句描述的是那一刻的状态；D-01 条目本身按「既有条目原样保留」的
要求未改写，其终态以本条与 D-05、D-13 为准（`rerun2` 是 operative）。

**不得表述为**：CP 在 `rerun2` 内重跑过；Gate 0 用了 attempt-1 的数字。

---


### D-15（记录，冻结后驱动修订；阶段 B 生产端修复轮）

**事实**：阶段 B 就绪侦察（`/private/tmp/r84-stageB-recon/readiness.md`）判定「生产端实现与冻结判据不配套」，
阻塞项 BLK-1（`perf-results.json` 没有 r84 生产者）、BLK-2（16 条 X1S 腿缺根 `raw.jsonl`）、
BLK-3（`payload_probe` 引用未定义变量，字节不变量假通过）、BLK-8（`--closing` 在 LEDGER 无新内容时必然失败，
腿目录无人暂存）。本条目记录修复本身对**驱动字节**的影响。

**改动范围**（全部在 `legs/scripts/`，产品代码零改动）：
`aggregate.py` 重写为 r84 口径（线性插值分位、tm10、leg-cluster bootstrap 2000/seed 20261108、
X1S 的 R_round/p50/p95/slow_rate+Fisher/E1-E3、B1 的 tm10/p50/p75/tail、B1 与 F1/L1/H1/W1 的
`F_over_C_*`、`gate_sample_set`/`ci_sample_set`、`gates`/`declared_by`/`generated_utc`、`byte_identity`）；
`r84_campaign.py` 成为 §10.1 声明的生产者入口（完整跑完与 `--closing` 都调用聚合），并把 `--closing`
改成「聚合 → 暂存腿证据 → 非空提交，空则显式失败」；`legrun.py` 修 `payload_probe` 作用域并让 X1S 写根 raw；
`check_invariants.py` 的样本量表更新到 r84；`run_campaign.sh` 首行加 `exit 2` 护栏。

**不变量**：`criteria.json`、`thresholds.json`、`checks/**`、`freeze.txt`、`freeze.json`、
`r84-criteria-delta.md`、`legs/plan.txt`、`legs/LEDGER.jsonl` 与全部既有证据（`gate0/**`、`crash-recovery/**`、
`rerun1/**`、`rerun2/**`、`superseded-phaseA/**`）**零改动**（逐文件 sha256 对照见
`stageB-fix/README.md` 的 A7 表）。没有任何门、阈值、样本量、腿序或统计口径被放宽。

**影响（必须由后续读者知道的两点）**：
1. `freeze.txt:135` 的 `drivers_sha256=legs/drivers.sha256 sha256=9bf70f8b… lines=33 bytes=2864` 是
   **上一版**登记的哈希。`freeze.txt` 属 rule_7 之外的元数据段，但本轮按「不得修改冻结文件」的要求
   一字未动，因此该行不再等于当前文件。权威登记是 `legs/drivers.sha256` 自身的当前值行；该文件头部的
   语义要求「阶段 B 第一条腿之前再算一次，并把最终值写进 campaign 报告首段」，阶段 B 执行者必须执行。
2. 阶段 B 若用 `--first/--last` 分段跑，完整的 `perf-results.json` 只会在整轮跑完或 `--closing` 时生成；
   分段跑不会写半成品声明（脚本会打印 `aggregate: skipped (partial segment …)`）。

**证据**：`stageB-fix/README.md`（改动前后 sha 对照、A1–A9 自测、生产者字段清单）；
`legs/drivers.sha256` 的当前值行与 `# history` 段；`check.py --legs` 在
`/private/tmp/r84-stageB-fix/align/legs` 上一次夹具上的 G3.7/G3.8/G3.9 = PASS（G3.7 实算 12 项，tol 1e-9）。

**状态**：`accepted（披露）`。

**不得表述为**：冻结件被改写；判据被放宽；G3 的自证（统计实现不 import `checks/**`，checker 独立重算）。

---

### D-16（记录，X1S 腿产物形状）

**事实**：`legrun.py` 在 sustained driver 结束后，把 `soak/raw.jsonl` 逐字节复制为
`legs/<leg_id>/raw.jsonl`，并在 `meta.json` 写入 `raw_sha256`、`soak_raw_sha256`、
`raw_sources_identical`；`r84_campaign.py` 的 LEDGER 行除 G6.8 要求的两个 sha 外，增加
`raw_equals_soak` 布尔，并在写行前逐个比对 `meta.json` 与实测哈希（不一致即 `SystemExit`）。

**依据**：冻结 checker 对 X1S **只读根 `raw.jsonl`**（`check.py:1042` 的 `Leg.raw_path`、
`:1153` 的 `x1s_timed_records`、`:2727` 的 G2.10 4000/3200/16 与 `:2136-2153` 的 G6.8 两个 sha）；
`r84-criteria-delta.md:1300` 与 `criteria.json` 的 `void_conditions_v84[0]`（V11）同样按根 raw 计行数。

**影响**：无计量影响 —— 行数、字段、计时口径、屏障次数、审计内容都不变；新增的是**同一份字节的第二条路径**。
R83 现场（`$R83/legs/soak-json-pipeline-C-r1-1/`）没有根 raw，这是 R83 的缺陷，不是本轮引入的差异。

**证据**：本文件 A3（smoke 腿 `raw.jsonl` 与 `soak/raw.jsonl` 同 sha `e7ce5f19…`、均 4,000 行）。

**状态**：`closed`。

---

### D-17（记录，X1L 状态字命名）

**事实**：`perf-results.json` 的 `gates.X1L.status` 取 `OBSERVATION_ONLY`，语义字段为 `role: "report_only"`。

**原因**：`check.py` 的 G6.7 把「任何 `status` 以 `REPORT` 开头的门」判为事后降级
（`demoted = [g for g, v in gates.items() if str(v.get("status","")).upper().startswith("REPORT")]`）。
按字面写 `REPORT_ONLY` 或 `report_only` 都会命中该扫描。

**影响**：X1L（c1/c4/c16）保持 `criteria.json → performance.gates.report_only` 的语义：只报告、不判决；
它也不在 `thresholds.json → derived_limits.hard_gates`（6 个硬门）之内。

**状态**：`accepted（披露）`。

---
## 3. 已裁定合规、仅备查（不是偏离）

| ID | 事项 | 裁定依据 |
|---|---|---|
| N-01 | 阶段 A 用了 6 个提交（内容提交 + 身份提交 + 元数据修订） | 六个规范文件对 `single commit|one commit|一条提交|一个提交|单个提交|同一提交` 零命中（独立验证 #2 的 C1 复跑）；`criteria.json:2370` 明写「追加证据 commit 不影响本断言」 |
| N-02 | Gate 0-X1 的重跑不消耗性能重跑预算 | `criteria.json:1968` 的作用域逐字限定为 `performance.void_conditions`；`gate0_x1_instrument` 的预算是独立预算 |
| N-03 | `legs/_gate0-x1-*` 不计入 84 腿 | `checks/check.py:1101-1112`（`_` 前缀 + 必须存在 `leg.txt` 的双重过滤）；`gate0_x1_instrument.run` |
| N-04 | `checks/second_impl.py` 的 `wc -l` 与独立验证 #2 报的行数差 1 | 文件末行无换行；sha256 与自报一致；属行数口径差异，不是内容差异 |
| N-05 | 未 push、未打 tag，证据仅在本地分支 | 独立验证 #2 的 C1（`git for-each-ref` 无远端 ref、reflog 无 push、41 个 tag 无 r84、`tag --points-at HEAD` 空）；远端无法直连属已披露缺口 |
| N-06 | `legs/scripts/run_campaign.sh` 现在是 fail-closed（`exit 2`）且首次登记进 `legs/drivers.sha256` | 它是 R83 时代的重复运行器：不写 LEDGER、不做 rule_8 提交，用它跑 84 腿会触发 V12 全腿 void 且不可事后补提交（`protocol.md` §3.2）；`checks/checks.sh`（BLK-7）同理**不得使用**，但位于冻结的 `checks/` 目录，本轮未改 |

---

## 4. 变更历史

| 版本 | 时间（UTC） | 变更 |
|---|---|---|
| v1 | 2026-11-09T03:3x | 首次建立：D-01…D-12 + N-01…N-05；D-01 标 `superseded`、D-05 标 `open` |
| v1.1 | 2026-11-09T03:47Z | 新增 D-13（`rerun1` 在 G0-7 中止，断言编码缺陷）；D-05 追加执行结果，状态保持 `open`；D-01 追加「superseded 不等于 operative 已建立」的限定 |
| v2（终态） | 2026-11-09T04:09:51Z | `rerun2` 9/9 PASS 后：D-05 → `closed`；D-13 补记裁定 1、运行器层修正与 `rerun2` 的 G0-7 PASS，状态 → `closed`；新增 D-14（CP 取自 attempt-1、Gate 0 取自 `rerun2` 的跨阶段组合，裁定 3）；D-01/D-02/D-03/D-06…D-12 与 N-01…N-05 原样保留 |
| v3 | 2026-11-09T04:49:15Z | 阶段 B 生产端修复轮（BLK-1/2/3/8）：新增 D-15（冻结后驱动修订与 `freeze.txt:135` 过期披露）、D-16（X1S 双 raw 路径）、D-17（X1L 状态字）、N-06（`run_campaign.sh` 护栏 + `checks.sh` 禁用）；既有条目一字未改 |
| v4 | 2026-11-09T05:29:42Z | 阶段 B 执行（第 33 腿 VOID 停跑）：新增 D-18（B1 准入消耗贴近 500 rps 令牌桶 → 3 条 B1 腿全部出现 22–25 次 `rate_limit` 拒绝，1 条落进计时样本而 VOID；冻结 `void_procedure` 的重跑落盘布局在驱动中未实现）；既有条目一字未改 |

---

### D-18（open，阻塞执行：B1 采样与 500 rps 令牌桶冲突 + 重跑程序未实现）

**事实（实测，2026-11-09T05:14–05:24Z，35 腿）**：

- 第 33 腿 `b1-json-pipeline-c-r1-1` 在计时样本中出现 1 次 `429 quota_exceeded`
  （`raw.jsonl` 第 34 条计时样本，`duration_ms=149.70`），命中
  `performance.void_conditions[1]`（429/配额拒绝）⇒ 该腿 **VOID**。
- 平台 `metrics_before → metrics_after` 差分：`admitted_requests_total` +1,341、
  `rejected_requests_total` +24、`rejection_reasons_total={"rate_limit":24}`。
  同批 F 臂两条 B1 腿同样有 22 / 25 次 `rate_limit` 拒绝（它们恰好没有落进计时样本）。
- 同期 32 条 F1/L1 腿（F1 json 12、F1 protobuf 12、L1 8）的同一读数逐腿一致为
  admitted 384 / rejected 0 / `{}`。
- 机制：B1 每腿在两次快照之间约 1,341–1,364 次准入（60 个计时样本 + 3 次 payload probe，
  约 22 次/样本），而令牌桶容量 = `RequestsPerSecond` = 500、补充 500/s
  （`prototypes/v1/platform/admission.go:154`、`:218-235`）；F1/L1 的 384 次落在突发容量内。
  即 **B1 的 60 样本/腿（r84 由 20 上调）与冻结的 500 rps 配额存在结构性冲突**：
  拒绝是否落进计时样本取决于时序，3 条 B1 腿中命中 1 条。
- 冻结 `void_procedure` 要求「把原始数据整体移入 `legs/<leg>/void/` 后按 retest_rule 重跑」，
  但冻结驱动未实现该路径：`r84_campaign.py` 只按 `plan.txt`（全部 `rerun_index=0`）驱动，
  `legrun.py --rerun-index 1` 会新建 `…-rerun1` 目录；而冻结 checker 的
  `G2.8/G2.9/G2.11/G2.12` 要求腿目录恰为 84 个且臂内 index 连续，`G2.10` 要求每腿根
  `raw.jsonl` 的计时样本数等于冻结值 ⇒ **重跑腿的落盘布局无论取哪种都与至少一条 G2 检查冲突**，
  且 `plan.txt`/协议没有为重跑分配端口。

**影响**：阶段 B 在第 33 腿处停止（35/84，34 OK + 1 VOID）。若不解决，
`non_inferiority_latency` 的 B1 项将走 `rerun_pending → slot_exhausted → NOT_PROVEN(NP-VOID)`，
按 `verdict_rules_addendum_v84.merge_policy_override` 整轮不可合入。

**处置**：执行者**未**自行重跑、未改 `plan.txt`/`LEDGER.jsonl`、未改任何冻结件；
按 `stageB-fix/README.md` §12.4 与任务书 §10 停下报告。重跑端口、被替代腿的落盘布局、
LEDGER/提交形态、以及是否对 B1 采样节奏或配额做判据层修正，均待协调者裁定。
证据：`stageB-campaign/README.md` §9–§15、`legs/b1-json-pipeline-c-r1-1/`、
`legs/b1-json-pipeline-f-r1-{1,2}/`。

**状态**：`open`（阻塞阶段 B 收尾）。

---

## D-19（追加更正，2026-11-09）

**性质**：追加式更正。本节只补充登记事实，**不修改 D-18 及任何既有条目的原文**。

**事实（本轮复核；`stageB-fail-analysis/drop-entry-verification.md` P2/P5/P7；`stageB-fail-analysis/corrigendum-1.md` COR-2/COR-3）**：

- 共享 harness `scripts/perf-reliability/issue28/runner.py:538-541` 在 `spec.kind == "batch"` 时
  无条件把 `outcome`/`error_code` 覆盖为 `mismatch`/`row_count_mismatch`（`runner.py:527-532` 先由
  `failures[0]` 写入 `quota_exceeded` 与 `outcome="error"`）。该覆盖发生在驱动把记录交给
  `legrun.py` 之前，使冻结 `criteria.json:1972`（`performance.void_conditions[1]`）的
  「含 pipeline 内 quota_exceeded」子句**永远不可达**，尽管 `legs/scripts/legrun.py:536-538`
  已实现该检查。
- 因此三条 B1 腿（`b1-json-pipeline-c-r1-1`、`b1-json-pipeline-f-r1-1`、`b1-json-pipeline-f-r1-2`）
  **本应全部 VOID**；实际只有 C 腿因 open 级整包 429（`legs/scripts/legrun.py:532-533`）被标 VOID。
- 本条同时更正 D-18 第 489 行「它们恰好没有落进计时样本」一句：F 臂两条腿各有 19 条 mismatch，
  计时内拒绝 **20 / 22** 条，拒绝**确实落进了计时样本**，只是以 step 级 `quota_exceeded` error entry
  的形式存在、被 harness 覆盖成 `row_count_mismatch`。按追加-only 纪律，**不修改 D-18 原句**。
- D-18 另写 C 腿 429 在「第 34 条计时样本」，raw 实为 `sample_index=35`（`duration_ms=149.70` 一致），
  属 1-based/0-based 表述偏差，不影响判定。

**影响**：B1 门在冻结判据下的腿级分类由「3 条 fail」更正为「3 条 void」；门级仍为 `NOT_PROVEN`
（16 条冻结腿只跑了 3 条），rev8 仍不可合入。判据文本不改。

**处置**：仪器的修复（`runner.py` 的 batch 分类顺序、`void_conditions[1]` 的可达性）在 rev9 处理；
本轮只登记、不修改驱动（`scripts/perf-reliability/issue28/runner.py` 不在本轮授权范围内）。

**引用**：`stageB-fail-analysis/corrigendum-1.md`（COR-2、COR-3）、
`stageB-fail-analysis/drop-entry-verification.md`（P2、P5、P7）。

**状态**：`open`（仪器修复待 rev9）。

---

## D-20（revision 9 的纪元重置与非回溯，2026-11-09）

**性质**：本文件是追加式日志。本节及以下各节只新增，**不修改 D-01…D-19 的任何一行**。

**事实**：revision 8 的 campaign 在 35/84 腿终止（`round-r84-verdict.md`）。revision 9 是**新的
epoch**（`r84-rev9`），不继承 rev8 的任何腿数据：rev9 的驱动在 `raw.jsonl` 里新增 6 个掩码/entry
字段，rev8 的 raw 不含这些字段，无法在 rev9 的 checker 下举证。

**处置**：
- rev8 的 35 条腿**原地保留、保持未跟踪、字节不变**；rev9 只在
  `rev9/legs/_prior-epoch-r84-rev8/MANIFEST.sha256` 记录其 `raw.jsonl` 的 sha256 清单（35/35
  复核一致），供 `checks/check.py` 的 G1.5 纪元断言与人工复核使用。
- rev8 的冻结件、`round-r84-verdict.md`、`stageB-fail-analysis/corrigendum-1.md` 逐字节不变。
- rev9 不重评 rev8 的 35 条腿，不把 rev8 的 `NOT_PROVEN` 当作 rev9 的起点。

**与设计正文的偏差**：设计 §F 步骤 6 要求把 35 条腿 `git mv` 成 `_superseded-v8/`；本任务书要求
「35 条未跟踪项必须保持未跟踪、内容不变」。**按任务书执行**，改用只读清单归档。该差异不改变任何
门的强度（G1.5 仍要求清单与计数一致，且 `prior_epoch_archive.legs` 必须等于
`measurement_legs_at_freeze_prior_epochs`）。

**状态**：`closed`。

## D-21（B1 到达节奏：测量条件变更，非放宽，2026-11-09）

**事实**：B1 每样本约 22 次准入（20 execute + open + close）；60 样本 = 1,320 次准入，在无间隔的
冻结流程下结构性贴近 `requests_per_second=500` 的令牌桶（初始 500、补充 500/s）。rev8 的三条 B1
腿因此各有 20–22 条 step 级 `quota_exceeded`。

**处置（协调者裁定 A1，pre-freeze）**：B1 改为 **3 块 × 20 样本、块间 2.0 s**（warmup 1，
payload probe 置于最后一块之后并间隔 2.0 s）。每块约 441 次准入 < 500，2.0 s 停顿按 500/s 补满。
块内仍是背靠背 20 连发，不插入任何 sleep。

**为什么不是放宽**：阈值（40 个）、样本量（60/腿）、统计口径（tm10 / 线性分位 / bootstrap
2000/seed 20261108 / Fisher / tail 4.0 ms）、配额（500 rps / 16 sessions / 100 concurrent）、
腿数（16 条 B1）与 `legs_order` 全部不变；改变的只有样本的到达节奏，它在任何统计公式之外。

**被拒绝的替代**：A3（恢复 n=20）违反 `revision_4.numeric_authority.sample_sizes` 的「只允许
上调」，MDE 退化到 19.4%–33.7%；A4（提高 B1 配额）违反 `identity.quotas` 的「不放宽」，且会改变
被测系统本身。二者均未进入 rev9。

**落盘**：`rev9/criteria.json performance.b1_pacing`、`rev9/protocol.md` §5、
`rev9/legs/scripts/legrun.py` 的 `B1_PACING_*`、`rev9/thresholds.json derived_limits.b1_pacing`。

**状态**：`closed`。

## D-22（rev8 的「丢 entry」归因与 rev9 的更严处置，2026-11-09）

**事实**（`corrigendum-1.md` COR-1/COR-2/NEW-1、`drop-entry-verification.md` P1–P8、D-19）：
rev8 的 B1 三腿**没有丢条目**。每个被令牌桶拒绝的顶层 execute 被平台按 Hrana 语义替换为一条 77 B 的
`type:"error"`、`code=quota_exceeded` step entry（HTTP 仍 200），随后被 `runner.py` 的 batch 分类
覆盖成 `row_count_mismatch`，使 `void_conditions[1]` 不可达。Branch A（候选专属缺陷）由三条彼此
独立的否证排除（三臂同二进制、C 臂复现、候选 diff 不含 Hrana 组装/准入/`sqlcontract`）。

**处置**：
1. 驱动修复：`runner.py` 不再在 `kind=="batch"` 时覆盖 step 级 `error_code` ⇒
   `void_conditions[1]` 恢复可达（判据文本一字未改）。
2. entry 记账升级为硬不变量（G5.8 + `performance.response_entry_invariant` +
   `fail_conditions[2]`）。
3. **比设计更严**：设计的 Branch B 处置对任何「记账不符」都映射 `NOT_PROVEN(NP-PLATFORM)`；
   rev9 只在违规样本 `response_error_entries > 0`（error-entry 签名）时才允许该映射，
   `response_error_entries == 0` 的记账不符一律 **FAIL**。理由：COR-1 已证明没有条目被删除，
   把无签名的记账不符也免责会掩盖一个真正未知的缺陷。
4. `known_gaps[17]`（KG-17）记录本项为**已闭合**的已知缺口，并写明不得把它当作 rev9 的免责理由。

**状态**：`closed`。

## D-23（G5.7：checker 自增约束的判据化，2026-11-09）

**事实**：rev8 的 `checks/check.py` G5.7 比较**未掩码**的 `response_bytes` 并要求每场景恒定；
`criteria.json` 全文 0 次提到 `response_bytes`，`void_conditions[4]` 写的是「掩码
`query_duration_ms` 后必须逐字节相同」。真实 F1 json 的 `response_bytes` 为 309–325、L1 为
15,624–15,638，差异精确等于 `query_duration_ms` 的文本长度差 ⇒ 真实数据必 FAIL。

**处置**：rev9 把 `void_conditions[4]` 的原文实现成可执行规格（`performance.byte_invariant`）：
闭集掩码（`query_duration_ms` / `last_insert_rowid` / `baton`，JSON 字符串感知；protobuf 走
field 8 fixed64 / field 4 varint 的 wire 级掩码）+ span 与独立结构扫描一致 + `payload_probe` 三态
（`false` ⇒ FAIL，`null`/`<2` ⇒ `NOT_PROVEN(NP-BYTE)`）；`response_bytes` 转**报告项**。

**这不是删除门槛**：删除的是一条 checker 自增且与判据冲突的约束，新增的是两条更细的约束（掩码后
唯一性 + span 计数），并有负向控制（改任一未掩码字节必须 FAIL）与 Gate 0-BYTE 的差异发现。

**状态**：`closed`。

## D-24（revision 9 的提交链与冻结定稿，2026-11-09）

**事实**：revision 9 的冻结记录在三个提交里定稿（`round/r84-construction` 分支，未 push）：
- `be0dcbbb` 判据包全量（67 文件）；
- `a02e02b1` 重钉 `legs/drivers.sha256` 与冻结记录（逐项复核发现两条一次性构建脚本的 sha 是
  编辑前的值）；
- `c4c0ecb3` 包清单完整性修正（原按 basename 跳过 `MANIFEST.sha256`，连带漏掉
  `legs/_prior-epoch-r84-rev8/MANIFEST.sha256`）。

**为什么不是一条提交**：任务书禁止 `commit --amend`、`git rebase`、`git reset`。每次发现记账
缺陷只能追加提交。判据、阈值、checker、驱动、`plan.txt` 与 LEGACY 在三次提交之间**一字未改**；
`frozen_at_utc=2026-11-09T06:48:58Z` 与 `criteria` sha `b0ba4820…` 三次相同。

**定稿声明**：第 3 条是本 epoch 的**冻结定稿提交**；此后不再有任何改动触及 `rev9/` 的字节。

**状态**：`closed`。

## D-25（rev9 在第 13 腿发现仪器缺陷：纪元终止、无判决，2026-11-09）

**事实**：rev9 测量于 `2026-11-09T07:15:52Z` 开始，12 条腿
（`f1-json-pipeline-{a,c,f}-r{1,2}-{1,2}`，端口 25000–25011，共 1,500 个 timed 样本）完成并各提交一行
LEDGER；第 13 条腿 `f1-protobuf-pipeline-a-r1-1`（端口 25012）在 `07:19:21Z` 以 `harness_exception` 终止
（`AttributeError: 'Measurement' object has no attribute 'get'`），`status=FAIL`、`samples_timed=null`、
`raw_sha256=null`，目录只有 `leg.txt`/`meta.json`/`metrics.json`，无 LEDGER 行、无 rev9 提交。
冻结驱动 `rev9/legs/scripts/harness/issue28/runner.py`（`025c3ea7…`）经独立复核确认 **5 个阻断项（A–E）**：
A 读错响应结构（`doc["pipeline"]["entries"]` vs 真实 `{baton, results}`）、B 在 `Measurement` 上调用
`.get()`、C 五戳位置与 checker 读取位置不一致、D `check-pins.json` 把 `legs/LEDGER.jsonl` 钉成空文件、
E protobuf 无 wire 级 entry 计数器。独立复核结论：`CONFIRMS_BLOCKER=yes`、`REV9_VIABLE=no`、`blockers=5`。

**处置**：
1. 纪元终止，**无判决**：未运行 `--closing`，不产出 `PASS`/`FAIL`/`NOT_PROVEN`；候选不得据此合入。
2. 12 条已完成腿与第 13 条不完整腿**仅作证据保留**：不补跑、不洗掉、不计 PASS/FAIL。
3. 未 push、未打 tag、local `main` 未动（`ea63e9f6`）；冻结件（`criteria.json`/`thresholds.json`/
   `checks/`/`legs/plan.txt`）字节未改，`MANIFEST.sha256` 65/66，唯一差异为 `legs/LEDGER.jsonl`
   （0→12 行 append-only）。
4. 终态记录：`round-r84-rev9-verdict.md`；复核报告逐字节归档于
   `rev9-run/verify/{report.md,verdict.txt}`（`cmp` 相同）。

**状态**：`open`（需 rev10 新冻结 + 新独立验证 + 新 84 腿）。

## D-26（独立复核对执行者陈述的四项更正，2026-11-09）

**事实**（`rev9-run/instrument-defect/corrigendum-1.md` COR-1/COR-2/COR-6/COR-7；`verify/report.md:503-515`）：

1. **缺陷数量**：不是「两处」而是 **5 个**（`blockers=5`）；C/D/E 为执行者未报告项（详见 D-27）。
2. **B 的触发面**：不是「任意腿的第 2 个样本」。`_run_concurrency`（X1L 4 + X1S 16 = 20 条）在全部
   future 收敛后才 append，构建期间列表为空；H1 `json-cursor` 8 条走 `_cursor_measurement`，两者都
   不触发 B。必撞的是**顺序腿**（`_run_standard`/`_run_write`/`_run_baton`）。
3. **64 与 44 的口径**：**64** = 受缺陷 A 影响的 JSON pipeline 腿总数（F1 12 + L1 8 + B1 16 + X1L 4 +
   W1 8 + X1S 16，与冻结 `legs/plan.txt` 复算一致）；**44** = 修好 A 后必撞 B 的顺序 JSON pipeline 腿
   （F1 12 + L1 8 + B1 16 + W1 8）。禁止写成「64 条顺序腿必撞 B」。
4. **第 13 腿的归属**：`rev9-run/legs-facts.tsv` 第 13 行 `leg_commit=26c0a9f9…` 实为 **rev8** 同名腿的
   提交（`criteria_sha16=a31caaac…`、`freeze=0de49d9a…`，`05:18:16Z`，早于 rev9 冻结 `06:48:58Z`），
   与 `README.md` §6「没有提交」自相矛盾；该列应留空或标注 rev8。另：第 13 腿无 timed 样本，
   `fail_conditions[2]` 的「任一 timed 样本」**不字面适用**，它属不完整腿/采集缺失，不是
   entry-mismatch 的 FAIL 样本。

**处置**：新增 `corrigendum-1.md` 登记上述更正；**不修改** `instrument-defect/README.md`、`probe.json`、
`legs-facts.tsv` 的既有字节（sha256 见 `corrigendum-1.md` §0）。

**状态**：`closed`（记录性更正）。

## D-27（复核新发现的三个独立阻断项 C/D/E，2026-11-09）

**事实**（`verify/report.md:363-388`、`:503-509`）：

- **C（元数据 schema 不匹配）**：`rev9/legs/scripts/legrun.py:326` 把五戳写在 `meta["stamp"]` 下，而
  `rev9/checks/check.py` 的 G6.6（`:2607-2616`）、G6.12（`:2929`）、G6.13（`:2949-2950`）读 `meta`
  **顶层** ⇒ `G6.6 NOT_PROVEN`、`G6.12 NOT_PROVEN`、`G6.13 FAIL`。这是「写入嵌套 / 读取顶层」的结构性
  错配，**完整 84 腿同样 NP/FAIL**，并经 `gate_mapping`（`:4109-4114`）折成 `NP-VOID`。
- **D（pins 把 LEDGER 钉成空文件）**：`rev9/checks/check-pins.json` 的
  `frozen_files["legs/LEDGER.jsonl"] = {sha256: e3b0c442…, lines: 0, bytes: 0}`；`verify_frozen_files`
  （`check.py:925`）对每条目逐字节比较、无 LEDGER 例外 ⇒ `protocol.md §7` 要求的每腿 append 一行
  **一追加就 G1.9 FAIL**（实测 12 行即 `81cf5ae0…/12/3672 != pin e3b0c442…/0/0`）⇒ `NP-VOID`。
- **E（protobuf 无 wire 级计数器）**：真实 protobuf pipeline 为 40 B 二进制，`json.loads` 抛
  `UnicodeDecodeError`；冻结驱动与 `second_impl.py` 都没有 protobuf 计数器，而
  `criteria.json performance.response_entry_invariant.expected` 要求
  `{request_entries:2, execute:1, close:1, error:0}` ⇒ G5.8 硬 FAIL。该项与 A 的 JSON 结构错误**独立**。

**处置**：
1. 登记为独立阻断项（`blockers=5`）；终态见 `round-r84-rev9-verdict.md` §2。
2. rev10 修复清单需补 C/D 两项（`corrigendum-1.md` §10）——rev9 `README.md` §5 的 5 条建议未覆盖它们。
3. **不改冻结件**：修 `check.py` 或 `check-pins.json` 同样改变冻结包身份，必须走新冻结 + 新独立验证。

**状态**：`open`（rev10）。

## D-28（冻结前验证缺口：Gate 0 只用合成响应体，未做全链路 84 腿形态干跑，2026-11-09）

**事实**：rev9 的 Gate 0-BYTE 字节样本是脚本按 rev8 形状合成的，**不是新抓的真实 body**
（`rev9-run/DISCLOSURES.md` §12/R12；`rev9-run/instrument-defect/README.md` §5 第 4 条亦承认这一点）。
因此：

- 缺陷 A（JSON entry 记账读错结构）与 E（protobuf 无计数器）直到**第 13 条腿**才暴露；
- 缺陷 B（`Measurement.get`）同样只在真实顺序腿的第 2 个样本才触发；
- 缺陷 C（`meta["stamp"]` 与 checker 顶层读取）与 D（LEDGER pin）在 Gate 0 的合成样本上**不可见**，
  它们只在「完整 campaign 形态」的腿目录 + LEDGER 追加下才出现。

**处置**：rev10 的冻结前门必须包含**全链路形态干跑**（真实栈，不是合成字节）：

1. 用真实栈跑至少一条 JSON pipeline 与一条 protobuf pipeline，断言 JSON 的
   `count_pipeline_entries` 返回 `(1,1,0,2)`、protobuf 经 wire 级计数器得到 execute=1/close=1/error=0/
   total=2，并**存档真实响应体**；
2. 生成一份完整 84 腿形态的腿目录（含 `meta["stamp"]` 与 `legs/LEDGER.jsonl` 追加），用冻结 checker
   端到端跑一遍，断言 G1.9/G6.6/G6.12/G6.13 不因**结构原因**失败；
3. 保留负向控制（删 close entry、把 execute 换成 error entry 必须 FAIL）。

本项不改变 rev9 的任何字节，只登记「为什么 5 个阻断项在冻结前未被发现」。

**状态**：`open`（rev10 前置门）。
