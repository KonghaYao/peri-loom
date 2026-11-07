# R77 — 用高功效设计复测同一候选的 W1.insert 效应量

- **轮次**：R77
- **slug**：`w1-effect-size`
- **候选 commit**：`a655fa88f4be2a98365b494518c50e47d2f759f1`（分支 `perf/r75-session-validation-local`，**与 R75/R76 完全相同，本轮零改动**）
- **baseline 源码**：`main` @ `82e3954b571cf0641837cf5b8c5bb4fc179e4957`
- **候选父提交**：`36d402e5b17e4a73906afe0301765d3da1298b20`
- **判据文件**：`criteria.json`（机器可判据，与本文件同目录、同一冻结提交），SHA-256
  `f2cbf7419aa7bb44263baa0d5840a74a201890f2e2e2898ac927641a25fc2ae0`
- **冻结时间（UTC）**：`2026-11-07T14:31:00Z`
- **冻结时测量腿数量**：**0**
- **本文件 SHA-256**：写完即算，记录在冻结提交信息、`freeze.txt` 与执行报告中（文件无法包含自身哈希）

本文件是人读摘要；机器判据以 `criteria.json` 为准。两者冲突时以 `criteria.json` 为准，
且不得在测量开始后修改任何一方。

---

## 0. 测量前记录的判据解释（先于任何测量腿）

以下解释在本轮**首条测量腿之前**写入，冻结后不得改动。

1. **本轮唯一的判决对象**是 W1.insert 的效应量 `R` 与同二进制对照 `R0`。R77 **不重复判定合入**，
   也不改写 R75/R76 的任何记录。
2. **R 的定义**：`R = exp( mean_{j=1..20} [ mean_{leg∈B} ln t_{leg,j} − mean_{leg∈A} ln t_{leg,j} ] )`。
   即先对每个样本序号 j 在两臂的腿之间取对数均值，再对 20 个序号取平均。等价于
   `log t ~ arm + sample_index` 的固定效应估计。`t` 取 `duration_ms`。
3. **R0 的定义**：同式，把 B 换成 B0（候选二进制 + `PERI_SESSION_VALIDATION_LOCAL=0`）。
   它把「候选源码重编译出的二进制」与 baseline 的差异从「改动效应」中分离出来。
4. **阈值**：冻结 **1.10**，与 R76 的 W1 门同值。不采用归因文件中的 1.05 可选变体：
   本轮的自变量是设计功效，不是阈值；改阈值会同时改变判决口径，使「R76 FAIL 是否伪失败」
   无法用同一门回答。功效差异见 §4。
5. **腿的有效性**：见 §5。任何一条不满足即该腿作废并按原序号重跑；某块出现 ≥2 条作废腿则整块重跑。
   作废腿与重跑腿都要留在同一块的目录下（`leg-void-*` / `leg-retry-*`），不做静默替换。
6. **R0 带**：`R0 ∈ [0.90, 1.10]`。越界 => 整场 INVALID，允许且只允许重跑一次（新的 120 腿）；
   第二次仍越界 => FAIL（fail-closed）。
7. **不得偷看**：必须按 `r77-block-order.json` 的块序执行；不得在看部分结果后增删腿、改样本量或阈值。
8. **沿用 R76 的其余条款**：主指标（F1 json/pb 6 对）、其余回归门、耐久条款 a–g、不变量原文沿用
   R76 `criteria.json`（SHA-256 `1f449460c1d0123006320ba0b6149ec8d94f53a5064c156129c05467591c23be`），
   只把 W1 一项替换为本文件。R77 不重跑这些门；它们在报告中只作为「候选未变」的参照。

---

## 1. 本轮性质与范围

**R77 不实现任何东西，也不判定合入。** 它只回答一个被 R76 的低功效设计弄脏的问题：

> 同一候选（`a655fa8`，纯 Rust 4 文件改动，去掉会话打开与每请求的 authority `validate` RPC）
> 是否真的让 `W1.insert` 变慢？

约束：

- **候选代码零改动**（`code_change_allowed: false`）。不得修改产品代码、测试、`dev.py`
  （`dev.py` 只能用副本 `scripts/dev_r77.py`）。
- **不 push、不合入 main、不 `commit --amend`、不 force-push、不删 tag、不删失败证据。**
- **不改 R76 已入库证据树**，不碰未跟踪的 `2026-11-06-p0-recovery-verification/`。
- 不读、不复制、不复用 `/private/tmp/peri-r75/run-a/launch.json`（含明文 token）。
- 凭据（`connection.json`、`Authorization` 头）不得写入文档/日志/证据；需要回显时写
  `Bearer <REDACTED>`。每条腿结束时删除 `connection.json`。

---

## 2. 背景与归因（只读，不改写 R76）

R76 的判决：**FAIL**，唯一失败项是 `W1.insert` 合并比值 **1.1429 > 1.10**。该判决在 R76 冻结判据下
有效，R77 不推翻、不改写。

只读归因（`attribution/r77-attribution-report.md`）给出的关键事实：

- 用 24 条历史 W1 腿（R75-reg 8 + R75-retest 8 + R76-reg 8）构造经验零分布：
  在「候选零回归」下，R76 的 2 腿/臂 × 5 样本门有 **29%** 概率判 FAIL；
  观测到的 **1.1429** 有 **21%** 概率出现（零假设下 P(≥1.1429)=0.217）。
- **腿间 ICC 0.68**：W1 的腿级中位本身方差很大，2 腿/臂的设计功效不足。
- **腿内序号效应**：第 1 个样本偏慢、第 4/5 个样本有一次两臂共有的停顿，24/24 条历史腿都有，
  落在 worker 的 `query_duration_ms` 内，与候选无关。
- **机制方向与观测符号相反**：候选 diff 只删掉 worker 的 authority `validate` RPC；该 RPC 位于
  `query_duration_ms` 计时窗口内（`session/execution.rs:196-218` → `RemoteWal::check_writer/index`
  → `RemoteSession::validate_session`）。改动只可能降低该窗口的时间，R76 却观测到 +7.7%。

**因此 R77 的设计目标**：假 FAIL 率 ≤0.1%、对 ≥15% 真实回归检出率 ≥95%，一次问清。

---

## 3. 设计

| 项 | 取值 |
|---|---|
| 场景 | `W1.insert` |
| 协议 | `json-pipeline` |
| 腿组 | `w1`（不跑其他场景） |
| 一条腿 | 独立 stack + 全新卷 + 重新导入同一 fixture，只跑 W1：**1 warmup + 20 timed** |
| 臂 | `a` baseline worker；`b` 候选 worker（flag 未设置）；`b0` 候选 worker（`PERI_SESSION_VALIDATION_LOCAL=0`） |
| 腿数 | **40/臂，共 120 腿** |
| 块结构 | **20 个块 × 每块 6 腿**，每块恰含 `a/a/b/b/b0/b0` 各 2 条 |
| 块内顺序 | 固定种子 `20261106` 的置换；见 `r77-block-order.json`（120 条腿的 leg 名、arm、块内位次） |
| fixture | `threads=201 / messages=8625 / chars=20177069 / focus_messages=8625` |
| 配额 | 平台默认：`max_sessions=16`、`max_concurrent=100`、`rps=500`、`max_result_bytes=4MiB` |
| 观测器 | **全程关闭** `PERI_DURABILITY_OBSERVER` / `PERI_SQL_OPEN_OBSERVER` / `PERI_COMPLETION_JOURNAL` |
| platform | 三臂**同一个** platform 二进制 |
| worker | `a` baseline；`b` 与 `b0` **同一个**候选二进制，仅进程环境不同 |
| 二进制来源 | 本轮从已提交源码自行构建并现算 SHA-256；不得沿用 R75/R76 的候选 SHA |

`b0` 是本轮新增的**同二进制因果对照**：候选源码 → 候选二进制是构建不可复现的（R24 记录过共享
`target` 卷里 turso rlib 的构建顺序会改变 SHA），`b0` 用 kill switch 把「改动」关掉，从而把
「代码效应」与「二进制布局效应」分开。

块序的生成与校验：`scripts/r77_block_order.py`（`--check` 模式复算并逐字节比较
`r77-block-order.json`；文件名与内容均冻结）。

---

## 4. 估计量、判据与功效

### 4.1 主估计量

```
R = exp( mean_{j=1..20} [ mean_{leg∈B} ln t_{leg,j} − mean_{leg∈A} ln t_{leg,j} ] )
```

- 只取 `phase=timed` 且 `concurrency=0` 的样本；每条腿恰好 20 个，`sample_index` 1..20 一一对应。
- 该估计量精确消掉两臂共有的样本序号剖面（第 1 个样本偏慢、第 4/5 个样本的停顿），
  这是 R76 的「腿中位的中位」做不到的。

### 4.2 对照估计量

```
R0 = exp( mean_j [ mean_{leg∈B0} ln t_{leg,j} − mean_{leg∈A} ln t_{leg,j} ] )
```

### 4.3 判据

| 条件 | 判决 |
|---|---|
| `R ≤ 1.10` 且 `R0 ∈ [0.90,1.10]` | **PASS**（W1 无 ≥10% 回归的证据充分） |
| `R > 1.10` 且 `R0 ∈ [0.90,1.10]` | **FAIL**（W1 存在 >10% 回归） |
| `R0 ∉ [0.90,1.10]` | **INVALID**，重跑一次（新的 120 腿）；二次仍 INVALID => FAIL |

**不设显著性豁免、不设噪声豁免、不设复测豁免。** 唯一允许的重复是 `R0` 越界触发的整场重跑。

### 4.4 功效（来自归因，模型与经验零分布两套）

| 真实比值 | 1.00 | 1.03 | 1.05 | 1.08 | 1.10 | 1.15 | 1.20 |
|---|---:|---:|---:|---:|---:|---:|---:|
| P(FAIL) 两分量模型 | 0.0001 | 0.0049 | 0.0336 | 0.2352 | 0.5000 | 0.9598 | 0.9997 |
| P(R≥1.10) 经验零分布（L=40） | 0.003 | — | — | — | — | — | — |

模型假设腿间 sd=0.105、腿内 sd=0.195（log 尺度），参数本身有约 ±20% 不确定性。
经验零分布用 24 条历史腿重建（保留腿间差异、消除臂效应），其 L=40 的 `P(≥1.10)=0.003`。
两套都远低于 R76 的 0.29。

### 4.5 次要报告项（不参与判决）

- 腿级 bootstrap 95% CI（按腿重采样，10,000 次，种子 20261106）。
- Mann-Whitney 双侧 p（样本级，20×40 vs 20×40，正态近似 + 并列校正 + 连续性校正）。
- 逐样本序号比值 `ratio_j`（展示剖面是否被消掉）。
- `query_ms` 与 `duration_ms − query_ms` 的分解。
- 块内配对估计（每块 6 腿算一次 `R_block`，20 个块取几何平均）。

---

## 5. 腿的有效性

任一条件不满足，该腿作废并按原序号重跑：

1. timed 样本数恰好 20；
2. 每个 timed 样本 `status=200`、`outcome=ok`、`rows_written=1`；
3. 每个 timed 样本 `response_bytes ∈ [240,280]`（`query_duration_ms` 浮点位数导致的小幅差异）；
4. 该腿 0×429 / 0×`outcome_unknown` / 0×`session_moved` / 0×`audit_unavailable` / 0×502 / 0×503；
5. fixture 校验 `complete=true`（`verify threads=201 messages=8625 chars=20177069 focus=8625`）；
6. 结束时 `session_seats=0`、`active_permits=0`、`unknown_held_permits=0`；
7. 审计链 `chain_ok=true` 且 `head == tail`；
8. `launcher-stop` 为 `clean / terminal_proof_written / unresolved_operations=false`；
9. 观测器环境变量全为 0（`binaries.txt` 的 `/proc/<pid>/environ` 证明）；
10. 平台/worker 二进制 SHA-256 与首腿记录一致。

作废腿与重跑腿都留在同一块的目录下（`leg-void-*/`、`leg-retry-*/`）。若某块出现 ≥2 条作废腿，
整块 6 条腿全部重跑。

---

## 6. 执行协议（留给 A/B 执行 agent）

1. 严格按 `r77-block-order.json` 的块序与块内位次执行 120 条腿；每条腿用
   `scripts/run_leg_w1.sh --arm <a|b|b0> --leg-id <w1bXX-lY> --port <port>`。
2. 每条腿：建卷 → 启动容器 → 等待 `connection.json` → 导入 fixture → 抓 `metrics-before`
   → 跑 `run.py --scenario W1.insert --protocol json-pipeline --rounds 1 --warmup 1 --samples 20`
   → 等 settle → 抓 `metrics-after` → 收集容器日志与审计 → `docker stop -t 60` → 复制
   `launcher-stop.json` 与审计目录 → `verify_audit.py` → 删除容器与卷（证据保留）。
3. 端口：从 19600 起按腿序递增；每腿启动前检查端口/容器/卷/腿目录冲突，冲突即拒绝启动。
4. 不得在任何性能腿开启观测器。Gate 0 的 `PERI_DIAG_*` 只用于机制核验。
5. 每条腿结束时删除 `connection.json`，并把它记入 `deleted-connections.log`。

---

## 7. 冻结记录

- `criteria.json` SHA-256：`f2cbf7419aa7bb44263baa0d5840a74a201890f2e2e2898ac927641a25fc2ae0`
- `r77-block-order.json` SHA-256：`d1bdb3826bcb5085f69fbdb084309d2c28a759281d0fb0134569fa5bd251719f`
- `frozen_at_utc`：`2026-11-07T14:31:00Z`
- 冻结时测量腿数：**0**
- 本文件 SHA-256：记录在冻结提交信息、`freeze.txt` 与执行报告中。

冻结 commit 之后，`criteria.json`、`protocol.md`、`r77-block-order.json` **不得再修改**；
后续新增脚本或结果另起 commit。

---

## 8. 未闭合与风险

1. `index-5` 周期性停顿的根因仍未定性；分层估计量对它免疫，但要求两臂的样本序号集合完全一致。
2. 腿间方差只有约 30% 可由 seed 期平均 put/fsync 延迟解释；若实测腿间 sd > 0.105，
   SE 会按比例变大。是否升到 56 腿/臂必须在**看不到 R 的方向**之前决定。
3. `b0` 臂首次用于计时对照，历史上没有性能基线；`R0` 越界按 INVALID 处理。
4. 120 腿 = 120 个全新卷；必须边跑边清理，否则会撞磁盘上限。
5. 单机 macOS + Docker VM、无 TLS、local backend，不构成容量或 SLA 证明。
6. R77 不重跑 fencing / 崩溃重启 / kill switch 证据；这些沿用 R75/R76（候选源码相同），
   重建二进制的 SHA 差异必须如实记录，不得声称二进制同一性。
