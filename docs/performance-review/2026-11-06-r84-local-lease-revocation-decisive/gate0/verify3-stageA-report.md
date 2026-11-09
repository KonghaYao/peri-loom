# r84 阶段 A 修复（attempt-2）独立复验 #3

VERDICT: PASS

复验对象：`/private/tmp/r84-construction/wt`（分支 `round/r84-construction`，HEAD `4b8c3bbbbcfd02f8ec69791522e0da4b3f09bec4`），
证据根 `$D=/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`。
本次**没有**重跑 Gate 0 或 Gate 0-X1；所有数字来自既有 raw/JSON 的只读复算与一次 `build_results.py` 的只读重生成（输出写到本验证目录）。
结论：两条可推翻判断均成立；R-1…R-11 的全部硬项通过；未发现阻断级事实矛盾；仅存在若干非阻断的元数据/文档措辞偏差（§C）。

---

## 裁定

### 裁定 1：G0-7 修正是否属于「改判据」——**成立**

证据（3–8 行）：

- 冻结判据 `$D/criteria.json:2720-2736` 的 G0-7 `assert[]` 只有 8 个注入值 + 「故障注入后主栈仍可正常建立」；全文没有「整秒」「second」或「两秒间隔」要求（`grep -n "整秒"` 0 命中；`grep -n "G0-7"` 仅命中 85/2720 行）。
- `$D/gate0/scripts/g07.py:111` 在脚本末尾写 `started_utc`，`$D/gate0/scripts/g0_7_post.py:25` 在脚本开头写 `started_utc`；两者由 `run-rerun1.sh` 相邻调用，rerun1 落在同一整秒 `2026-11-09T03:47:14Z`，于是 `build_results.py` 的 `post["started_utc"] > g7_started` 为 false。
- `git diff -U0 f56e0be5..HEAD -- .../gate0/scripts/build_results.py` 的 5 个 hunk 分别位于 :15、:18、:62、:66、:397、:401、:488，**没有**触及 G0-7 判定块；该块（从 `assertion("故障注入后主栈仍可正常建立"` 到空行）在 f56e0be5 与 HEAD 的 sha256 均为 `d8fa443d4835b19faf57ffda4ea6437704f9691aa6bd24e79e473c934554ec5a`，逐字节相同。
- `git diff --quiet f56e0be5..HEAD -- .../g07.py`、`.../g0_7_post.py`、`.../g0_x1.py`、`.../g0lib.py` 等 12 个脚本 exit code 均为 0（byte-identical）；新增的只有 `run-rerun2.sh`。
- `run-rerun2.sh:70-96` 的 `g07_timestamp_gap()` 在 `g07.py` 之后 `sleep 2`，并断言 `now - g07.started_utc >= 2`；`:176-182` 再调用 `g07_post_gap_check` 断言 `post.started_utc > g07.started_utc`。这是**运行器层新增约束**，没有删除/放宽任何断言。
- 2 s 是否必然跨整秒：`g07_epoch = floor(T0)`，`now = floor(T0+ε+2+δ)`，故 `delta = floor(T0+ε+2+δ)-floor(T0) >= 2`（时钟回拨会让检查 fail-closed，不会产生假 PASS）。
- `PRECOMMIT.md` §4、`SUPERSEDES.md` §2、`deviations.md` D-13 的记录与上述代码一致；rerun2 实测 `g07_gap: ... sleeping 2 s ... now=2026-11-09T04:06:24Z delta=2s`、`g07_post_gap: ... strict_gt=True`。

结论：**成立**。这是驱动时序实现缺陷的修复，不是判据变更；没有改任何断言表达式，也没有重新冻结。

### 裁定 2：Gate 0-X1 重跑预算读法——**成立**

证据（3–8 行）：

- `$D/criteria.json:2255` 原文：`"on_failure": "记 NP-INSTRUMENT，保留两次运行数据，报告写实测值；不得重跑到通过；重跑上限 2 次"`；同段 `:2228` 说明 `run` 是「连续 2 次 X1S c8 形状」，即一次 instrument 执行包含两次 run。
- `grep -n "重跑" $D/criteria.json` 的其余用法（:1968、:1985、:2313、:2488 等）都是 `performance.void_conditions` 的 retest_rule（「同一槽位最多 2 次重跑（共 3 次尝试）」），与 Gate 0-X1 的独立预算不同；`gate0.md:213-214` 也写「使用 1 次允许的重跑（on_failure 允许重跑、禁止重跑到通过；上限 2 次）」。
- 历史产物：`legs/_gate0-x1-attempt2-repeat-fail/eval-g0-x1.json` 存在且 `verdict.status = NP-INSTRUMENT`（repeat `abs(ln)=0.1711` 失败）；`legs/_gate0-x1-attempt1-404/` 存在但为 404、未构成测量。
- `gate0/rerun1/run.log` 中 `grep -c "STEP g0_x1" = 0`；`gate0/raw/` 只有 24 个文件且无任何 `g0-x1` 产物；`git ls-tree f56e0be5:$D/legs` 只有 `_gate0-x1-attempt1-404`、`_gate0-x1-attempt2-repeat-fail`、`_gate0-x1-superseded-phaseA-run{1,2}`，**没有** `_gate0-x1-run{1,2}`。因此 rerun1 没有开跑 X1。
- `gate0/rerun2/run.log` 中 `grep -c "STEP g0_x1 ::" = 1`（命中行 `[2026-11-09T04:06:39Z] STEP g0_x1 :: python3 -B .../g0_x1.py`），rerun2 只调用一次 `g0_x1.py`，内部两次 run 是冻结要求的形状。
- 实际 X1 instrument 执行最多为：attempt2（首次合格装载，失败）→ phase A 采纳对（允许的重跑 #1）→ rerun2（重跑 #2）；rerun1 未执行。无论按「attempt2=1 / rerun1=2 复用」还是按「phase A 采纳=1 / rerun2=2」记账，实际重跑均不超过 2 次，且不存在第 3 次。
- `x1_history.json` 明确记录 `rerun1.x1_invocations=0`、`rerun2.x1_invocations=1`、`retry_budget_after="2/2 used ... 不再有第 3 次"`。

结论：**成立**。rerun2 是对未使用的第 2 个槽位的复用，不是第 3 次；预算未超。

---

## §A 硬项核对表

**R-1 三条时间链** | Command run: `PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'` 读取 `ORDER.json`、`gate0/rerun2/raw/g0-1-s1-arm-f.json`、`g0-6-s6-arm-c.json`、`g0-4-raw.json`、`g0-7-post-injection.json`、`g0-x1-run1.json`、`g0-x1-run2.json` 后求值；`git show -s --format='%cI %H' ce0f9cf1` | Output observed: `CP max finished = 2026-11-09T03:37:08Z`；`rerun2 gates min started = 2026-11-09T04:00:32Z`；`gate max finished = 2026-11-09T04:06:38Z`；`X1 min started = 2026-11-09T04:06:39Z`；`(a) CP < gates: True`；`(b) gates < X1: True`；`PRECOMMIT committer = 2026-11-09T12:00:12+08:00`（= `04:00:12Z`）；首栈 `2026-11-09T04:00:32Z`；余量 20 s | **PASS**

**R-2 9 门状态与 artifact 生成时刻** | Command run: 读取 `gate0/rerun2/gate0-results.json` 与 34 条 `evidence[]` 的 `os.path.exists`；用当前 `build_results.py` 从 `rerun2/raw` 重生成到 `/private/tmp/r84-stageA-verify3/regen2/`（`R84_G0_RAW=$D/gate0/rerun2/raw R84_G0_RERUN_DIR=$D/gate0/rerun2 R84_G0_RUNS=/private/tmp/r84-stageA-exec/runs-rerun2 R84_G0_RESULTS_OUT=.../regen2/gate0-results.json R84_G0_SUMMARY_OUT=.../regen2/summary.md R84_G0_EVIDENCE_PREFIX=gate0/rerun2/raw R84_G0_X1_PORTS=25099,25084 python3 -B gate0/scripts/build_results.py`）| Output observed: `generated_utc=2026-11-09T04:09:51Z status=PASS`；9 门全部 PASS；`evidence total 34 missing 0`；`reference classes {'rerun1':0,'superseded':0,'attempt':1,'rerun2':29}`；重生成 `PASS / G0-1 PASS / … / G0-8 PASS / Gate 0-X1 PASS`，`JSON-equal-modulo-generated_utc: True`，`gates equal: True`，`SUMMARY_IDENTICAL`；raw 逐门数值与 canonical 一致（G0-4 `1650/1650`、`renewal_delta=11`；G0-5 `audit_delta_equal=true`、`journal_delta_equal=true`；G0-6 `audit_delta=924`、`journal_delta=616`；G0-7 时间戳 `04:06:22→04:06:24`、`20/20`、`clean`）| **PASS**

**R-3 X1 数字复算** | Command run: `PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'` 从 `legs/_gate0-x1-run{1,2}/summary.json` 取 `blocks[warmup=false]` 求 `Σrequests/Σwall_ms`，从 `raw.jsonl` 的 timed 记录用 `percentile_definition`（线性插值）求 p50 与 `#{duration_ns > 4*p50}/n` | Output observed: run1 `tp=1130.7772773776182`（声明 `1130.7772773776185`）、`p50=2427687.5ns`、`slow=514/3200=0.160625`；run2 `tp=1098.6421581500786`（声明 `1098.6421581500783`）、`p50=2726041.5ns`、`slow=571/3200=0.1784375`；`ratio=1.0292498508173487`（声明 `1.029249850817349`）、`abs_ln=0.028830236724799865`（声明 `0.0288302367248003`）；两 run 各 `16 timed blocks / 3200 timed / wall 2829.911835 / 2912.686334 ms / status_counts={200:3200} / launcher_stop=clean / driver_exit=0`；`raw.jsonl` 各 4,000 行；`block_gap=1.2`、`initial_refill=1.5`、`calibration=8/0`、`concurrency=8`（driver 默认值 `--block-gap-seconds 1.2`、`--initial-refill-seconds 1.5`、`--requests-per-block 200`、`--concurrency 8`，命令未覆盖）| **PASS**（浮点末位差 ≤2.3e-13，属求和顺序差异）

**R-4 canonical 校验** | Command run: `shasum -a 256 $D/gate0/rerun2/gate0-results.json $D/gate0/rerun2/summary.md; wc -c ...` | Output observed: `f9c7631899ce7186f84886283cb4057f53cbf4c942261419bd131b1ba1d70651`（16,836 B）；`4dc64a601505a46b650c8eaee985d66743b78e6b3f2b56dcdd09f52a433cb5f8`（4,783 B）| **PASS**

**R-5 X1 调用次数** | Command run: `grep -c "STEP g0_x1 ::" $D/gate0/rerun2/run.log; grep -n "STEP g0_x1" ...` | Output observed: `1`；`174:[2026-11-09T04:06:39Z] STEP g0_x1 :: python3 -B .../g0_x1.py`；`176:[2026-11-09T04:08:04Z] STEP g0_x1 exit=0` | **PASS**

**R-6 冻结完整性** | Command run: `shasum -a 256` 五个 rule_7 内容文件 + `cmp` freeze.txt 前缀 + `git diff --quiet f56e0be5..HEAD` / `0de49d9a..HEAD` + `git diff --stat f56e0be5..HEAD -- freeze.txt` | Output observed: 五个内容文件与 `freeze.txt:37-41` 全部一致（criteria `a31caaac…`、thresholds `1613697c…`、protocol `0ab3341f…`、gate0.md `c7f15b71…`、adversarial `129d1e17…`）；`CMP_1_101_IDENTICAL`；第 103 行分隔线与 f56e0be5 相同；`CMP_1_117_IDENTICAL`（f56e0be5 全 117 行）；freeze.txt `131` 行，相对 f56e0be5 仅 `14 insertions(+), 0 deletions`（第 118-131 行）；五个文件在 `f56e0be5..HEAD` 与 `0de49d9a..HEAD` 的 `git diff --quiet` 均 exit 0；`freeze.json.frozen_before_any_r84_leg=true`；`freeze.json.checker.sha256=f42d6f4f…` 与实际 `checks/check.py` 一致；`freeze.txt:47-49` 的 `checks/second_impl.py=4160cd33…`、`r84-criteria-delta.md=2f709827…`、`FREEZE.md=8c58a990…` 也与实际一致 | **PASS**

**R-7 归档 MANIFEST** | Command run: `cd /Users/kk/code/peri-loom/.peri/artifacts/r84-stageA && shasum -a 256 -c MANIFEST.sha256` | Output observed: 7/7 `OK`（`bin/peri`、`bin/peri-loom-base`、`bin/peri-loom-cand`、`bin/peri-platform-base`、`bin/peri-platform-cand`、`src/cand/.../dev.py`、`src/base/.../dev.py`）；exit 0 | **PASS**

**R-8 驱动文件** | Command run: `git diff --stat f56e0be5..HEAD -- $D/gate0/scripts/`；逐文件 `git diff --quiet`；`git diff -U0` 全文；比较 G0-7 块哈希；核对 `legs/drivers.sha256` | Output observed: 仅 `build_results.py`（24 行，+19/−5）与新增 `run-rerun2.sh`（212 行）；12 个声明 byte-identical 的脚本 diff-exit 全为 0；`build_results.py` 的差异只有 3 个路径 env（默认值 `rerun1`/`gate0/summary.md`/`gate0/raw`）、`EPOCH_NAME = RERUN_DIR.name` 插值、`SUMMARY_OUT` 写出；G0-7 块旧/新 sha256 同为 `d8fa443d…`；`-U0` 无任何 hunk 落在该块；`legs/drivers.sha256` 的 `run-rerun2.sh 173f83ff… 212 10746` 与实际一致，`absent … legs/scripts/preflight.py` 行存在 | **PASS**

**R-9 git 卫生** | Command run: `git status --porcelain`；`git rev-parse HEAD main`；`git branch -vv`；`git tag -l | grep -i r84`；`git log ea63e9f6..HEAD --pretty=%s | grep -E '^(r84-leg:|r84-campaign:)'`；`git log --diff-filter=D --name-status ea63e9f6..HEAD`；主工作树 `git rev-parse main` / `git status --porcelain` | Output observed: WT status 空；HEAD `4b8c3bbb`；main `ea63e9f6`；`round/r84-construction` 无 upstream 括号；41 个 tag 无 r84；无 `r84-leg:`/`r84-campaign:` 主题；删除项仅 12 个 phase A X1 文件（`legs/_gate0-x1-run{1,2}` 的 6×2），逐一与新路径 `legs/_gate0-x1-superseded-phaseA-run{1,2}` 的 6×2 文件 sha256 相同（12/12 OK）；主工作树 main=`ea63e9f6`，有 3 个**会话开始前已存在**的未跟踪 docs 目录（`2026-11-06-p0-recovery-verification`、`2026-11-08-r82-…`、`2026-11-08-r83-…`），非本次产生 | **PASS**

**R-10 不变量** | Command run: `git diff --quiet f56e0be5..HEAD -- $D/gate0/rerun1`；`shasum -a 256 -c $D/gate0/superseded-phaseA/MANIFEST.sha256`；`git ls-files $D/gate0/rerun2/raw | wc -l`；`git check-ignore --no-index -v`；`cat $D/gate0/README.md`；`grep -cE '^\| (D|N)-[0-9]+ ' $D/deviations.md`；`grep -n "0\.90\|1\.10\|1\.20"` | Output observed: `rerun1` 自 f56e0be5 起 diff 为空（无内容修改、无新增）；superseded-phaseA MANIFEST `43/43 OK`，`gate0-results.json=5626d27e…`、`summary.md=5073d437…` 与 README/freeze.txt 声称值一致，raw 27 + scripts 12；rerun2 raw 27 个全部 `git ls-files` 已跟踪，`git check-ignore --no-index` 均命中 `.gitignore:8:raw/`，`run.log` 命中 `.gitignore:7:*.log`；`gate0/README.md` 三 epoch 导航如实（phaseA superseded、rerun1 failed_before_x1、rerun2 operative）；`deviations.md` D-01…D-14 共 14 条、N-01…N-05 共 5 条；D-01 无「已修复/从未发生/原始 Gate 0 合规」；全文无 `0.90/1.10/1.20` 阈值组合；`deviations.md` 当前 `75f123…`/397 行/31,130 B、`legs/drivers.sha256` `9bf70f8b…`/33 行/2,864 B，与 freeze.txt 第 129-130 行一致 | **PASS**（附 §C-2/C-3 元数据说明）

**R-11 checker 静态门** | Command run: `cd $D && PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --legs legs --r83-root /private/tmp/r83-construction/wt`（checker 的 `find_r83_criteria` 要求 worktree 根，非证据目录；见 §E-1）| Output observed: `exit=3`；`PASS 60`、`FAIL 0`、`SKIP 1`（`G2..G6 no leg directories under legs`）；`STATUS: NO_LEGS`、`VERDICT: NOT_PROVEN(NP-NOT-RUN)`、`MERGE_ALLOWED: false`；与 `gate0/rerun2/checker-static.txt` 逐行 diff 仅多出存档末尾手动追加的 `CHECKER_EXIT=3` 一行；R83 运行前后 `git status --porcelain` 均空；未生成 `__pycache__` | **PASS**

---

## §B 阻断项

无。

- 未发现能让 rerun2 的 9/9 PASS、三条时间链、X1 数字、canonical sha、冻结字节、归档或 git 卫生失效的事实矛盾。
- `evidence[]` 中唯一一条指向旧 attempt 的路径 `legs/_gate0-x1-attempt2-repeat-fail/eval-g0-x1.json` 是 D-02 预算历史证据，不用于建立任何门的 PASS；operative 的 X1 证据是 `legs/_gate0-x1-run{1,2}`。无任何 evidence 指向 `rerun1` 或 `superseded-phaseA`。故不构成阻断（详见 §C-5）。

---

## §C 非阻断偏差

- **C-1（元数据）`manifest.json.scripts["gate0/scripts/build_results.py"]` 哈希过期**：manifest 记录 `485333a92d459b85fdabbea4b27bfb8c865827bcc272b53ad7ed979568b127c5`（即 `ce0f9cf1` 中版本），实际 HEAD 文件为 `7f1118f26ebd8bff4fafdb018ca2adc181fe7dbb30c141167f4f8d7a6fbb7235`。差额仅来自 `9232289b` 加入的 `EPOCH_NAME` 插值/措辞（不触任何门判定）；我用 HEAD 版本从 raw 重生成，canonical 的 `gates` 完全相等、`summary.md` 逐字节相同（仅 `generated_utc` 不同），故不影响结论。
- **C-2（文档语义）`manifest.json.not_committed` 是混合清单**：它列出 `gate0/rerun2/run.log`、`raw/*.log`、`raw/`，但三者实际已用 `git add -f` 入库（reason 文字已说明）；真正未入库的是 `legs/_gate0-x1-run{1,2}/driver.log`（已列出）。另有 `legs/_gate0-x1-attempt1-404/`、`_gate0-x1-attempt2-repeat-fail/`、`_gate0-x1-superseded-phaseA-run{1,2}/` 下 6 个 `driver.log` 也未入库但未逐条列出。字段名与内容不完全对应，属清单措辞/完整性问题，不影响任何 gate 或 X1 结论。
- **C-3（生成时刻）canonical 的 `generated_utc=04:09:51Z` 晚于 `run.log` 中最后一次 `build_results` 步骤（04:08:04Z）**：说明 canonical 在 runner 结束后又被重生成过一次（推测是为修正 `EPOCH_NAME` 叙事文本）。重生成未被 `run.log` 记录；但用 HEAD 的 `build_results.py` 从同一 raw 重生成得到相同 gates 与相同 summary，故只是日志透明度问题，不是结果问题。
- **C-4（存档输出）`checker-static.txt` 末行 `CHECKER_EXIT=3` 不是 `check.py` 的输出**：`grep -n "CHECKER_EXIT" checks/check.py` 为空；该行应是运行包装器追加。其余 71 行与我的复跑逐字节一致（`diff` 仅 `71a72`）。
- **C-5（evidence 历史指针）** `Gate 0-X1.evidence` 包含 `legs/_gate0-x1-attempt2-repeat-fail/eval-g0-x1.json`（phase A 的失败重跑历史），用于 D-02 预算说明；不用于建立 PASS，operative 证据是 `legs/_gate0-x1-run{1,2}` 与 `g0-x1-eval.json`。非阻断。
- **C-6（旧快照文本）`gate0/superseded-phaseA/README.md` 仍写「operative 的 Gate 0 是 gate0/rerun1 产生的 canonical 路径」**：这是被冻结/迁移的历史快照文本；当前 `gate0/README.md` 的三 epoch 导航已正确写明 rerun2 operative。非阻断。
- **C-7（历史清单）`gate0/rerun1/x1_history.json` 的 `rerun1` 条目写「采纳对写 canonical 路径…数值见 gate0/raw/g0-x1-eval.json」**：该文件不存在（rerun1 未开跑）；`rerun1/FAILED.md` 与 `gate0/README.md` 已明确 X1 not_run。属中止前的预写文本，非阻断。
- **C-8（schema）canonical 顶层没有 `warnings`/`fatal` 键**：`build_results.py` 不生成这两个字段；9 门内无 fatal/error 状态。按 schema 缺失处理，不判失败。
- **C-9（术语）** `PRECOMMIT.md` 把 `criteria.json/r84-criteria-delta.md/FREEZE.md/thresholds.json/checks/second_impl.py` 称作「5 个内容文件」，而冻结的 `rule_7` 五文件是 `criteria.json/thresholds.json/protocol.md/gate0.md/adversarial.md`（`criteria.json:2373`、freeze.txt:37-41）。两组的 sha256 均与实际一致（第二组见 freeze.txt:47-49）；只是命名口径不一致，非阻断。
- **C-10（忽略原因）** `manifest` 说 raw 同时受 `.gitignore:7 (*.log)` 与 `:8 (raw/)` 命中；`git check-ignore --no-index -v` 对 27 个 raw 文件实际报告的是 `.gitignore:8:raw/`（目录规则优先），`run.log` 报告 `:7:*.log`。两者都被忽略并 `-f` 入库，事实成立。

---

## §D 未验证项与原因

- **未重跑 Gate 0 / Gate 0-X1**：按任务硬约束，只读复算；9 门状态、X1 数字均来自既有 raw/JSON。未验证「重新执行同一套命令会再次得到 9/9」——这不是本次授权范围，且会消耗 X1 预算。
- **未触碰运行中的容器 / scratch run 目录**：`/private/tmp/r84-stageA-exec/...` 下的 8 个栈与 X1 run 目录没有现场复核；证据树里的 `g0-x1-run{1,2}.json` 已给出栈、端口、二进制与环境变量。
- **未独立重建二进制**：归档 7/7 的 sha 与 PRECOMMIT 一致；但不能从源码逐字节重放（D-07 已披露）。本轮不涉及二进制重建。
- **`manifest.not_committed` 的 attempt 目录 driver.log 内容未核**：只核了它们未入库（ignored），未读取内容（不属于本轮证据判据）。
- **canonical 的最终生成进程不可见**：C-3 的重生成没有 `run.log` 记录；我用 HEAD 脚本复算证明 gates/summary 与 canonical 一致，但无法从进程层面证明 04:09:51 那次运行所用的脚本字节与 HEAD 完全相同（只能证明 HEAD 能产生相同结果）。

---

## §E 与执行者报告的差异（逐条）

1. **checker 的 `--r83-root` 语义**：执行者报告写 `--r83-root $R83`（`$R83` 为证据目录）得到 60 PASS。实际 `checks/check.py:616-623` 的 `find_r83_criteria` 期望 **worktree 根**（`<root>/docs/performance-review/*-r83-...`）。我用 `$R83` 证据目录得到 53 PASS + 9 NOT_PROVEN（G1.4/G1.6/A01/A09-A12 等），用 `/private/tmp/r83-construction/wt` 才复现 60 PASS。存档 `checker-static.txt` 的 60 PASS 对应后者；报告里的命令写法应更正，但结论不变。
2. **`manifest.scripts.build_results.py` 哈希**：执行者未声明该字段；我观察到 `485333a9…`（旧）≠ 实际 `7f1118f2…`。canonical 可用 HEAD 脚本复现，故不是结果问题（C-1）。
3. **canonical 生成时刻**：执行者声明 `generated_utc=04:09:51Z`；`run.log` 最后一次 `build_results` 在 04:08:04Z。两者不矛盾（后者是早一版生成，最终 canonical 于 04:09:51 重生成），但执行者未说明这次重生成（C-3）。
4. **`manifest.not_committed`**：执行者称 `driver.log` 未入库并在 `not_committed`；我确认 run1/run2 的 driver.log 未入库且被列出，但该字段同时列出了已 `-f` 入库的 run.log/raw，且未列出 attempt 目录的 6 个 driver.log（C-2）。
5. **`checker-static.txt` 末行**：执行者称输出留在该文件；实际文件末尾有一行 `CHECKER_EXIT=3` 不是 `check.py` 输出（C-4）。
6. **`gate0/superseded-phaseA/README.md`**：称 operative 是 rerun1 的 canonical；与实际（rerun2 operative）不符（C-6）。
7. **`gate0/rerun1/x1_history.json`**：写 rerun1 的采纳对与 `gate0/raw/g0-x1-eval.json`；该文件不存在。`rerun1/FAILED.md` 正确说明 X1 未跑（C-7）。
8. **「5 个内容文件」**：PRECOMMIT 的 5 文件集与冻结 rule_7 的 5 文件集不同；两组的哈希都正确，但命名口径需区分（C-9）。
9. **其余执行者声明均与观察一致**：9/9 PASS、G0-7 `04:06:22→04:06:24`、三条时间链、X1 未取整值、16 块/3,200/4,000 行、block_gap 1.2/refill 1.5/calibration 8/0、`STEP g0_x1 ::` 1 次、canonical sha/字节数、归档 7/7、freeze.txt 仅 118-131 追加、41 tag 无 r84、驱动差异仅 build_results.py + run-rerun2.sh、G0-7 比较式未变。

---

## §F 现场与清理

- **未修改任何项目文件**：`/private/tmp/r84-construction/wt` 结束时 `git status --porcelain` **为空**；`HEAD=4b8c3bbbbcfd02f8ec69791522e0da4b3f09bec4` 不变；未执行任何 `git add/commit/checkout/switch/reset/stash/tag/push`。
- **未重跑 Gate 0 / Gate 0-X1**：未启动/停止任何容器；未触碰端口 25000–25083、24600–24671；未触碰 `/private/tmp/peri-r75/`（含明文 token，全程禁读/禁复制/禁 grep）；未切换 `$R83` 分支/HEAD，只做 `git show`/读文件/`git status`，其 `git status --porcelain` 运行前后均为空。
- **未生成 `__pycache__`**：全程 `PYTHONDONTWRITEBYTECODE=1 python3 -B`；`find $D -name __pycache__ -o -name '*.pyc'` 为空。
- **只读复算的写点**：仅 `build_results.py` 的重生成把 `gate0-results.json`/`summary.md` 写到 `/private/tmp/r84-stageA-verify3/regen*/`（从未写 `$D`）；canonical 文件 mtime 仍为 12:09，未被覆盖。
- **主工作树**：`/Users/kk/code/peri-loom` 的 `main=ea63e9f69ba07458cdf150b1dc1c967faf1c61de`；其 `git status --porcelain` 有 3 个**会话开始前已存在**的未跟踪 docs 目录（`2026-11-06-p0-recovery-verification/`、`2026-11-08-r82-local-lease-revocation/`、`2026-11-08-r83-local-lease-revocation-decisive/`），本次未新增/删除任何未跟踪文件。
- **本验证目录产物**（`/private/tmp/r84-stageA-verify3/`）：
  - `report.md`（本报告）
  - `freeze-f56e0be5.txt`、`freeze-head101-current.txt`、`freeze-head101-f56e0be5.txt`、`cur117.txt`（freeze.txt 比对快照）
  - `checker-rerun.txt`（`--r83-root $R83` 的 53 PASS 结果，用于说明 §E-1）
  - `checker-rerun-root.txt`（worktree 根的 60 PASS 结果）
  - `regen/`、`regen2/`（`build_results.py` 只读重生成输出；regen2 与 canonical 的 gates/summary 一致）
  - `regen2.log`
- **未留未跟踪文件于项目内**：WT 的 `git status --porcelain` 为空；`git status --porcelain --ignored` 仅显示 8 个既存的 `legs/_gate0-x1-*/driver.log`（`.gitignore` 忽略，非本次产生）。

---

## 最终判定

VERDICT: PASS

理由：裁定 1 与裁定 2 均成立；R-1…R-11 硬项全部通过；canonical 可由 raw 以当前 `build_results.py` 完整复现（仅 `generated_utc` 不同）；冻结五文件与 freeze.txt 前缀逐字节未变；归档 7/7；git 卫生与 rerun1 保留成立；checker 静态门 60 PASS / 0 FAIL / 1 SKIP 与存档一致。§C 的偏差均为元数据/文档措辞或日志透明度问题，不改变任何 gate、X1、时间链或冻结结论，故不降级为 FAIL/PARTIAL。
