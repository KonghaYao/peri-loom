# R76 — 会话校验本地化：修正耐久判据下的重新测量

- **轮次**：R76
- **候选 commit**：`a655fa88f4be2a98365b494518c50e47d2f759f1`（分支 `perf/r75-session-validation-local`，与 R75 相同）
- **base commit**：`174cfc3a28d69296ad09ef68b94fcafbef2b1d70`
- **判据**：`criteria.json` SHA-256 `1f449460c1d0123006320ba0b6149ec8d94f53a5064c156129c05467591c23be`；
  `protocol.md` SHA-256 `c9e96f10eb2fde87c206c2ec1a6db29317295993e7a52f9e23f2a00a6f3c926c`
  （两者在测量开始前与结束时各核对一次，见 §9）
- **判据冻结时间**：`2026-11-07T13:22:18Z`，冻结时测量腿 0
- **R75 的 FAIL 保持原样**：本报告只回答「去掉与吞吐耦合的伪约束后，同一候选是否达标」

本报告是独立验证者的一次性执行记录。所有数字均为本轮现测；R75 的任何 leg 数据
没有进入本轮统计。R75 证据目录只用于复用方法学脚本（启动器副本、seed、快照、
审计校验、sustained-c8 驱动），脚本本身已复制进本目录 `scripts/` 并记录哈希。

---

## 0. 判据核对（任何测量之前）

| 项 | 结果 |
|---|---|
| `git log --oneline -5` 末端 | `a215d35`（R76 判据）、`45c903c`（R75 证据）、`36d402e`（R75 判据）✅ |
| `git status --porcelain` | 仅 `?? docs/performance-review/2026-11-06-p0-recovery-verification/`（他人证据树，未触碰）✅ |
| `criteria.json` SHA-256 | `1f449460…23be` ✅ |
| `protocol.md` SHA-256 | `c9e96f10…6c` ✅ |
| 冻结时测量腿 | 0（判据文本声明）✅ |
| 主规则（以冻结文本为准） | 每个必需协议：6 对 p50 比值中位 **≤0.80**；**≥5/6** 对 <1.00；样本级 Mann-Whitney 双侧 **p<0.01**；按腿重采样 10,000 次的合并 p50 比值 bootstrap 95% CI **上界 <0.90** |
| futility | 前 3 对后任一必需协议中位 **>0.85** 即停止；≤0.85 补足 6 对 |
| 耐久条款（R76 唯一变更） | (a) appends/action ∈[0.90,1.10]；(b) audit records/action ∈[0.90,1.10]；(c) journal_syncs/action ≤1.10；(d) audit fsync/action ≤1.10；(e) 单次屏障成本 B/A **≥0.90 硬门**，上界仅作解释变量；(f) diff 不含 `src/authority/` 与 journal/audit/durability 路径；(g) 每屏障记录数 B/A ≥1.00 |

> 任务摘要里「预期中位 ≤0.90 且 CI 上界 <1」比冻结判据**更松**。`protocol.md`
> 第 13 行规定两者冲突以 `criteria.json` 为准，因此本报告按 **≤0.80 / 上界 <0.90** 判定。

---

## 1. 二进制与构建（详见 `binaries.txt`）

两侧源码用 `git archive` 导出到 `/private/tmp/r76-src-{base,cand}`（不 checkout 项目工作区），
turso 子模块按 gitlink `24a3a4609683b73935888f8bc30b47727d100aa8` 只读挂载。
Rust 构建容器 `rust:1.98-bookworm`，`RUSTUP_TOOLCHAIN=1.98.1-aarch64-unknown-linux-gnu`，
`CARGO_HOME=/cargo`（`peri-v1-cargo-registry-r2`），`CARGO_TARGET_DIR=/target`，
`cargo build --release --locked --offline --bin peri-loom-v1`。

| 角色 | SHA-256 | 与预期 |
|---|---|---|
| 平台（两侧同一） | `c4d227c73e3fdaa570d653942c3a69aa33aef42f19b5784d031c5934204c518d` | **一致** |
| 基线 worker | `00f642d3b46accf615bf10a8933f23b87fab18ad3dfc298091157d9e5ff7fd6d` | **一致**（`.text`/`.rodata` 也与 R75 逐字节相同） |
| 候选 worker | `1282a2e75ec27e9649a6c29452ab9474c9fa5e14761d72af19b898fc8b5e0b49` | **不一致**（见下） |

**候选 SHA 差异的完整归因**：R75 先构建候选（12:26 UTC）再构建基线（12:27）；基线构建
重新编译了 `turso_core` 并覆盖了候选链接时所用的 rlib（当前 rlib mtime 12:27:22）。
本轮候选与基线链接同一份 rlib。证据：基线重建今天精确复现 `00f642d3…`（含段哈希）；
候选在同一环境两次独立 `cargo clean -p peri-loom-v1` + 重编均得 `1282a2e7…`（16.15s）；
R75 候选与本轮候选的 `strings` 差异 710 行，**全部**是 `turso_core` 单态化符号的
`.llvm.<hash>` 后缀，没有其他字符串差异；`PERI_SESSION_VALIDATION_LOCAL` 字符串计数
候选=1、基线=0。

按判据 §8.6，候选 SHA 与 R75 不同 ⇒ **不得**按二进制同一性沿用 R75 的 fencing /
崩溃重启 / 测试证据；本轮已全部重跑（§7）。

---

## 2. Gate 0（机制核验，先于 A/B）

同一形态栈（镜像 `ghcr.io/konghayao/peri-loom:v1.2.8`，digest
`sha256:2efe4f813b43ac3b8146296eac206b862c4cd207cd00a73a864b3db96928fe9d`），
每臂 20 条 `[execute(SELECT 1), close]` json-pipeline；worker diag sink
（`PERI_DIAG_SLOW=1` + `PERI_DIAG_RPC_LINK=1`）按字节行号切分，只统计 warmup 之后新增的
`event=authority_rpc_link, phase=complete` 事件。

| 臂 | worker | flag | `validate_session` | HTTP | `dropped_events` | 注入证明 | stop | 审计链 |
|---|---|---|---:|---|---|---|---|---|
| A `g0-a` | 基线 | 不设 | **20** | 20/20 200 | 0 | 无该变量 | clean | 515 条 head==tail |
| B `g0-b` | 候选 | 不设（默认本地） | **0**（另有 1 次 `validate_lease`，非会话校验） | 20/20 200 | 0 | 无该变量 | clean | 515 条 head==tail |
| B2 `g0-b0` | 候选 | `=0` | **20** | 20/20 200 | 0 | `/proc/<pid>/environ` 显示 `PERI_SESSION_VALIDATION_LOCAL=0`（3 个 worker 进程） | clean | 515 条 head==tail |

Gate 0 **PASS**：机制真实生效，kill switch 精确回落。

---

## 3. 主测量（F1.select-1，6 对 × A/B/B/A，每腿 1 warmup + 125 timed）

每腿独立栈 + 全新卷 + 重新导入 fixture（threads=201 / messages=8625 / chars=20177069）；
同一栈内依次 F1 json、F1 protobuf、L1 json；默认配额；观测器全程关闭。
futility 在前 3 对后执行：json 0.6405、pb 0.6635，均 ≤0.85 ⇒ 按规则补足 6 对。

### 3.1 json-pipeline

| 对 | A p50 (ms) | B p50 (ms) | 比值 B/A |
|---|---|---:|---:|
| p1 | 0.7469 | 0.4784 | 0.6405 |
| p2 | 0.6669 | 0.5029 | 0.7541 |
| p3 | 0.9727 | 0.5374 | 0.5524 |
| p4 | 0.7254 | 0.5309 | 0.7318 |
| p5 | 0.7648 | 0.5718 | 0.7477 |
| p6 | 0.8347 | 0.5807 | 0.6957 |

- 6 对中位比值 **0.7138**（≤0.80 ✅）；**6/6** 对 <1.00 ✅
- 合并样本（每侧 1,500）A p50 0.7560ms → B p50 0.5294ms（pooled ratio 0.7003）
- Mann-Whitney 双侧 **p = 1.216e-97**（<0.01 ✅，z = −20.97）
- 按腿 bootstrap 95% CI **[0.6283, 0.7722]**，上界 0.7722 <0.90 ✅
- 效应量约 **−28.6%**（超过 `<10ms` 场景 20% 门槛）

### 3.2 protobuf-pipeline

| 对 | A p50 (ms) | B p50 (ms) | 比值 B/A |
|---|---|---:|---:|
| p1 | 0.8355 | 0.5170 | 0.6188 |
| p2 | 0.8906 | 0.5909 | 0.6635 |
| p3 | 0.6836 | 0.5206 | 0.7616 |
| p4 | 0.7410 | 0.4775 | 0.6444 |
| p5 | 1.0534 | 0.4914 | 0.4665 |
| p6 | 0.7831 | 0.4900 | 0.6257 |

- 6 对中位比值 **0.6351**（≤0.80 ✅）；**6/6** 对 <1.00 ✅
- 合并 A p50 0.8185ms → B p50 0.5083ms（pooled ratio 0.6210）
- Mann-Whitney 双侧 **p = 1.138e-145**（<0.01 ✅）
- bootstrap 95% CI **[0.5338, 0.7165]**，上界 0.7165 <0.90 ✅
- 效应量约 **−36.5%**

### 3.3 次要报告：L1.list-20（json-pipeline）

6 对比值 0.9732 / 1.0140 / 0.8774 / 0.9457 / 0.8175 / 1.0651，中位 **0.9594**，
合并 p50 1.2759 → 1.1994ms。L1 不设主门槛；作为回归项 ≤1.10 通过（§4）。

### 3.4 主指标判定

两个必需协议各自四条判据全部满足 ⇒ **主指标 PASS**。

---

## 4. 耐久条款（R76 核心；仅主测量 24 腿，按动作数归一）

统计口径按 `protocol.md` §7.5：24 条主测量腿的 `/v1/metrics` 前后差值累计，
按动作数归一。两侧动作数相同：各 13,824。

| # | 条款 | 基线 A | 候选 B | B/A | 门槛 | 结果 |
|---|---|---|---:|---:|---|---|
| a | `journal_appends` / action | 0.661458 | 0.661458 | **1.0000** | ∈[0.90,1.10] | **PASS** |
| b | audit records / action | 1.000000 | 1.000000 | **1.0000** | ∈[0.90,1.10] | **PASS** |
| c | `journal_syncs` / action | 0.325448 | 0.249638 | **0.7671** | ≤1.10 | **PASS**（允许更少） |
| d | audit fsync / action | 0.207031 | 0.141855 | **0.6852** | ≤1.10 | **PASS**（允许更少） |
| e | 单次屏障成本 journal（pooled） | 1.4063ms | 1.5734ms | **1.1188** | ≥0.90 硬门 | **PASS**（上界仅解释，见下） |
| e | 单次屏障成本 audit（pooled） | 1.4172ms | 1.5552ms | **1.0974** | ≥0.90 硬门 | **PASS**（上界仅解释） |
| f | diff 机制核对 | — | — | — | 不含 `src/authority/`、journal/audit/durability | **PASS**（仅 4 文件：`object_store.rs`、`object_store/metrics.rs`、`ownership/provider.rs`、`ownership/tests.rs`） |
| g | 每屏障记录数 journal | 2.032 | 2.650 | **1.3037** | ≥1.00 | **PASS**（合批加深） |
| g | 每屏障记录数 audit | 4.830 | 7.049 | **1.4595** | ≥1.00 | **PASS**（合批加深） |

**解释（不是判据）**：单次 journal 屏障成本 B/A = 1.1188 > 1.10。这与被修正的缺陷同类：
候选把更多记录合并进同一次屏障（每屏障记录数 +30.4% / +45.9%），单次写入字节更多、
成本略升，方向是「更贵」而非「更便宜」，不掩盖耐久违规。判据 §7.4(e) 与其
`interpretation_per_barrier_upper_bound` 明确规定上界**不是硬门**；本报告按要求只记录。
记录级计数两侧**逐腿完全相等**（24/24 腿 `journal_appends/action` 均 0.661458、
audit records/action 均 1.0000），不存在记录被跳过或屏障被移除而记录在途。

`deferred_durability.pending_max`（合批程度的解释变量，每腿 fresh stack 的高水位）：
基线中位与候选中位见 `legs/durability.json` 的 per-leg 记录（候选侧更高，与合批加深一致）。

（`deferred_durability.pending_max` 每腿）：基线中位 **96.5**（47–175），候选中位 **154.0**（125–196）；
两侧 `inline_total` 均为 0（没有触发任何内联回退）。

---

## 5. 回归门（2 轮 × A/B/B/A，每腿独立栈 + 全新卷 + 重新导入）

判定口径与 R75 一致：同一轮内两条 A 腿 / 两条 B 腿的 timed 样本合并后取中位比值；
合并比值 = 两轮全部样本（每侧 20）的中位比值。F1/L1 直接使用 §3 的 24 条主测量腿（更严格）。

| 场景 | 第 1 轮比值 | 第 2 轮比值 | 合并比值 | 门槛 | 结果 |
|---|---:|---:|---:|---|---|
| B1.batch-20 / json | 0.9863 | 0.9459 | **0.9844** | ≤1.10 | PASS |
| B1.batch-20 / protobuf | 0.9221 | 0.7562 | **0.7807** | ≤1.10 | PASS |
| H1.content-20mb / json-cursor | 0.9071 | 0.8933 | **0.8940** | ≤1.10 | PASS |
| **W1.insert / json** | **1.1856** | **1.0882** | **1.1429** | ≤1.10 | **FAIL** |
| X1.concurrency c8（qps） | — | — | **1.1877** | ≥0.90 | PASS |
| sustained-c8（qps） | — | — | **1.0131** | ≥0.90 | PASS |
| F1.select-1 / json（主测量） | — | — | **0.7138** | ≤1.10 | PASS |
| F1.select-1 / protobuf（主测量） | — | — | **0.6351** | ≤1.10 | PASS |
| L1.list-20 / json（主测量） | — | — | **0.9594** | ≤1.10 | PASS |

### 5.1 W1 越界的详细分析（唯一失败项）

W1 逐腿 timed 中位（ms）：

| 轮 | a1 | b1 | b2 | a2 |
|---|---:|---:|---:|---:|
| r1 | 15.767 | 23.217 | 19.796 | 22.452 |
| r2 | 19.761 | 22.909 | 25.559 | 23.610 |

样本合并 20/20：A p50 **20.179ms**、B p50 **23.063ms**，比值 **1.1429**（两轮同向，均 >1.0）。
Mann-Whitney 双侧 **p = 0.2853**（n=20/20，不显著）；按 4 条腿中位再取中位的敏感性口径为
**1.0929**（唯一低于 1.10 的估计量），按腿均值口径 1.121。

分解（每腿 summary 的 `query_ms` 与 `duration_ms − query_ms`，取 4 腿中位）：

| 分量 | A | B | B/A |
|---|---:|---:|---:|
| `duration_ms`（端到端） | 21.107 | 23.063 | 1.0927 |
| `query_ms`（worker 原生 SQL） | 15.111 | 16.271 | **1.0767** |
| residual（平台/耐久路径） | 5.631 | 6.566 | 1.1662 |

- 差异的**主体是 worker 原生 INSERT 执行时间**（+7.7%），而本轮 diff 只改会话/事务校验，
  不进入 SQL 执行路径；残差项（+0.94ms）包含写语句 intent 屏障等待。
- 同一批 8 条回归腿中，B1/H1/X1/sustained 都是候选更快，只有 W1 候选更慢 ⇒ 不是宿主窗口
  整体偏向 A。
- 观察到的腿内离散极大（单腿 5 个样本 14.3–55.8ms；同侧腿中位 15.8–25.6ms），与 R75 记录的
  W1 噪声带一致（R75：单轮 0.84 与 1.19）。
- **但冻结判据是比值单否决，且 R76 明确「已知环境敏感项照旧记录、不作为豁免理由」**。
  两轮同向且合并 1.1429 > 1.10 ⇒ W1 越界，本轮不合入。
- 未运行 W1 复测：`protocol.md` §6 只允许在**方向不一致**时复测；本轮两轮方向一致，
  在看到结果后追加腿会违反冻结声明（"不得在中途增删腿"）。

### 5.2 X1 的 429（预先冻结的例外）

X1 每档 100 请求。c1/c4/c8 **全部 0×429**、100/100 200；c16 出现 33–80 次 429（8 条腿共 462 次），
全部为 `quota_exceeded` / `rate_limit`，按 §0 解释 8 从任何中位或 qps 计算中排除、原样报告。
判定只用 c8（比值 1.1877，A 中位 2,087 qps / B 中位 2,479 qps）。

---

## 6. 不变量（35 条冻结设计腿：3 gate0 + 24 main + 8 reg；另 12 条 kill-switch 补充腿）

汇总文件：`invariants/invariants.json`、`invariants/summary.txt`。**47/47 腿无错误**
（35 条判据设计腿 + 12 条 `legs/ks` kill-switch 延迟补充腿）。

| 项 | 结果 |
|---|---|
| wire bytes | F1 json 312（24/24）、F1 pb 40（24/24）、L1 15627（24/24）、B1 json 4940–5021（8/8，区间 4900–5050 内）、B1 pb 686（8/8）、H1 json 20608525（8/8） |
| rows | F1=1（48 次）、L1=40（24 次）、B1=20（16 次）、H1=8625（8 次） |
| verdict | F1/L1/B1/H1 全 PASS；W1 的 verdict 为 "—"（写场景设计如此，R75 相同） |
| 审计链 | 47/47 `chain_ok=true`、`head_matches_tail=true`（独立重算 payload SHA-256 与 previous 指针）；条数 515–14,177 |
| 座位/许可 | 47/47 `session_seats=0`、`active_permits=0`、`unknown_held_permits=0` |
| launcher stop | 47/47 `outcome=clean`、`terminal_proof_written`、`unresolved_operations=false`；docker stop exit 0（47/47） |
| fixture | 47/47 `complete=true`（threads=201 / messages=8625 / chars=20177069） |
| 观测器 | 47/47 `PERI_DURABILITY_OBSERVER=0`、`PERI_SQL_OPEN_OBSERVER=0`、`PERI_COMPLETION_JOURNAL=0` |
| 错误 | 0 outcome_unknown、0 session_moved、0 audit_unavailable、0×502/503；唯一拒绝类是 X1 c16 的 429 |
| 逐腿 SHA | 47/47 平台 `c4d227c7…`、A 腿 worker `00f642d3…`、B 腿 worker `1282a2e7…`（容器内 `sha256sum`） |
| warnings | 全部 leg 的 harness `warnings=[]` |

---

## 7. 正确性 / 安全证据

### 7.1 存储 fencing（真实 LocalObjectStore + OwnershipAuthority + FencedStore）

候选自带集成测试 `ownership::tests::local_validation_passing_does_not_bypass_the_storage_fence`
（本轮实测 **passed**）：授予 lease → 写入成功 → 撤销 lease → **本地校验仍然通过** →
`store.get` / `store.put` / `session.execute("INSERT ...")` 全部以 `Fenced` 错误被拒绝 →
新 lease `SELECT count(*)` = **0**（被拒的 INSERT 未落库）。这证明本地校验改变的是校验位置，
存储仍是最终 fencing authority。

其余语义单测（7 个新用例，全部 passed）：
`local_session_validation_accepts_a_live_scoped_context`、
`local_session_validation_refuses_an_expired_lease`、
`local_session_validation_refuses_a_revoked_generation`、
`local_transaction_validation_keeps_the_draining_rule`、
`the_session_validation_switch_only_accepts_an_explicit_zero`、
`session_validation_kill_switch_restores_the_authority_round_trip`、
`local_validation_passing_does_not_bypass_the_storage_fence`。

代码路径证据见 `fencing/code-path.txt`（从候选源码重新提取）：`ContextStore` 只短路
`validate_*`；`get/put/append_wal/delete/list` 仍委托 `inner`（authority Session RPC）；
`src/authority/fenced_store.rs` 的每个数据操作都调用 `check_binding`。

### 7.2 崩溃恢复（SIGKILL 平台进程）

`fencing/kill-restart/`：写入一行并 ACK → SIGSTOP launcher、SIGKILL 平台进程（确认状态 Z/gone）
→ 同一 run dir 直接重启平台 → **读回 `r76-acked`**；审计链 459 条连续且 head==tail；
结束 seats/permits/unknown 全 0、errors 与 rejected 为空。容器 stop exit 137（launcher 被
SIGSTOP 后无法优雅退出，与 R75 同类，属该 smoke 的预期）。

**未测真实掉电/机器崩溃**：只有进程级 SIGKILL（页缓存不丢）。

### 7.3 失败分类（撤销后的 503，而非 502 outcome_unknown）

- 端到端 lease 撤销没有可用的外部管理入口（控制面只有 key revoke 与 migrate），本轮**未演练**
  真实撤销后的 HTTP 分类。
- 分类链路由两条证据覆盖：`fencing/code-path.txt` 的短语表（`local ownership revoked or
  detached`、`Fenced lease unavailable` 等 → `sqlFailureRefused` → `503 sql_unavailable`），
  以及 Go 单测 `TestSQLFailureClassification/ownership_fence` **PASS**（输入
  "local ownership revoked or detached" 断言 503 `sql_unavailable`）。
- 这一项是**部分证据**：分类代码与短语表已验，但真实撤销 → HTTP 响应的端到端未验。

### 7.4 kill switch

- **计数**：Gate 0 B2（候选 + `=0`）= 20，与基线 A = 20 精确相等；`/proc/<pid>/environ`
  证明变量注入到了 worker 进程。
- **延迟**：3 个 4 腿块（A/B0/B0/A、A/B0/B0/A、B0/A/A/B0），合并 p50 比值分别为
  0.786 / 0.718 / **1.129**（换位后方向翻转）。逐腿显示**每块前两条腿明显偏慢**
  （1.03–1.24ms vs 后两条 0.64–0.79ms），A/B0 在中段块的位置分配不对称。
  因此本窗口**无法分辨** kill switch 的延迟等价性；方向随腿序翻转，判为顺序效应主导，
  **不构成 kill switch 不等价的证据**，也不宣称等价。计数等价是硬证据。

---

## 8. 质量门（候选 `a655fa8`，容器内固定 toolchain 1.98.1）

| 项 | 结果 |
|---|---|
| `cargo fmt --check` | **exit 0** |
| `cargo clippy --all-targets --no-deps -- -D warnings` | **exit 0**（仅上游 `turso_core` 9 条警告，`--no-deps` 不计入） |
| `cargo test --lib`（`ulimit -n 92160`） | **705 passed / 0 failed / 10 ignored**（79.24s） |
| `ownership::tests` | **16 passed / 0 failed**（699 filtered） |
| Go `TestSQLFailureClassification` | **PASS**（含 `ownership_fence`） |

证据：`fencing/quality/{fmt.txt,clippy.txt,cargo-test-lib.txt,ownership-tests-tail.txt,go-sql-failure.txt,new-semantic-tests.txt}`。

---

## 9. 判决

### 9.1 逐项

| 判据块 | 结果 |
|---|---|
| 主指标 json-pipeline（中位 ≤0.80、≥5/6<1、MW p<0.01、CI 上界 <0.90） | **PASS**（0.7138；6/6；p=1.2e-97；上界 0.7722） |
| 主指标 protobuf-pipeline（同上） | **PASS**（0.6351；6/6；p=1.1e-145；上界 0.7165） |
| futility 早停 | 未触发（前 3 对 json 0.6405、pb 0.6635，均 ≤0.85），按规则补足 6 对 |
| 回归门 | **FAIL**：W1.insert 合并比值 **1.1429 > 1.10**（两轮 1.1856 / 1.0882 同向）；其余 8 项 PASS |
| 不变量（wire/rows/audit/seats/stop/fixture/observers/SHA/errors） | **PASS**（35 条冻结设计腿 + 12 条 ks 补充腿 = 47/47） |
| 耐久条款 a–g | **PASS**（记录级 1.0000/1.0000；屏障 0.7671/0.6852；单次成本 1.1188/1.0974 ≥0.90；每屏障记录数 1.30/1.46；diff 仅 4 文件） |
| fencing / 崩溃恢复 / 测试 | **PASS**（端到端撤销分类为部分证据，见 §7.3） |

### 9.2 结论

**OVERALL: FAIL**。唯一失败项是回归门的 `W1.insert`（1.1429 > 1.10，单项否决）。
主指标两协议、耐久条款（R76 修正后的口径）、35 腿不变量、fencing、崩溃恢复与质量门均通过。

W1 的失败性质必须与数字一起读：MW p=0.2853（不显著）、差异主体是 worker 原生 SQL 时间
（+7.7%，本轮 diff 不进入该路径）、同一批腿的其他场景候选均不更慢。但冻结判据不含
显著性豁免，也不允许把已知环境敏感项当作豁免理由；两轮同向且合并比值越界，因此按
`verdict_rule` **不合入**，保留本轮证据。

R75 的 FAIL 判决不受影响、不改写。

---

## 10. 未测 / 不可确认 / 残留风险

1. **真实掉电/机器崩溃未测**：只有进程级 SIGKILL。
2. **真实 lease 撤销后的端到端 HTTP 分类未演练**（无外部管理入口）；由短语表 + Go 单测覆盖。
3. **kill switch 的延迟等价性不可确认**：3 个块的比值 0.786/0.718/1.129，换位即翻转，
   腿序效应主导；计数等价（20/20）是硬证据。
4. **W1 的 1.1429 统计上不显著**（p=0.2853），且分解显示主体在 worker 原生 SQL；但冻结门
   是比值单否决，不能按噪声豁免。未追加复测腿（协议只允许方向不一致时复测）。
5. **候选 worker SHA 与 R75 的 a3eb90c5… 不同**（原因见 `binaries.txt`：R75 候选链接的
   turso rlib 被随后的基线构建覆盖；本轮候选与基线链接同一 rlib，重建确定性可复现）。
   因此 R75 的 fencing/崩溃/测试证据**未**按二进制同一性沿用，本轮全部重跑。
6. **X1 c8 方差大**（100 请求/档，单腿 1,887–2,941 qps），c8 比值 1.1877 的置信度有限；
   本报告不宣称并发容量收益。
7. **单机 macOS + OrbStack、localhost、无 TLS、无观测器**，不构成容量或 SLA 证明。
8. **H1 每腿 5 timed**，仅作非劣检查；H1 的 0.8940 不是容量结论。
9. 证据目录是新增未跟踪文件；本验证**未 commit、未 push、未 merge、未建 tag**。

---

## 11. 证据索引与清理

- `criteria.json` / `protocol.md`：冻结判据（开始与结束两次 SHA-256 一致，见 §0/§9）
- `binaries.txt`：构建方法、三个二进制 SHA-256、候选 SHA 与 R75 不同的完整归因
- `gate0/`：无（Gate 0 原始 JSON 在 `legs/gate0/g0-*/gate0-run/gate0.json` 与
  `legs/gate0/g0-*/binaries.txt` 的 `/proc/<pid>/environ` 证明）
- `legs/main/p1..p6-{a1,b1,b2,a2}/`：24 条主测量腿（leg.txt、binaries.txt、seed.txt、
  metrics-before/after、harness-{f1-json,f1-pb,l1-json}/raw.jsonl+summary.json、
  launcher-stop.json、audit/、audit-verify.json）
- `legs/reg/r1..r2-{a1,b1,b2,a2}/`：8 条回归腿（W1/B1×2/H1/X1/sustained-c8）
- `legs/ks/k1..k3-*`：12 条 kill-switch 延迟补充腿
- `legs/main-stats.json`、`legs/reg-stats.json`、`legs/durability.json`：统计结果
- `invariants/invariants.json`、`invariants/summary.txt`：47 腿不变量汇总
- `invariants/audit-raw-manifest.txt`：gzip 后审计记录文件的 SHA-256/行数/字节数清单；
  gzip 后 47/47 审计目录重新独立核验通过
- `invariants/scripts-sha256.txt`：本目录脚本的 SHA-256
- `fencing/code-path.txt`、`fencing/kill-restart/`、`fencing/killswitch-latency.json`、
  `fencing/quality/`
- `scripts/`：`dev_r76.py`（仅新增 `PERI_SESSION_VALIDATION_LOCAL` 转发，`dev_r75.reference.diff`
  为 R75 的同形副本）、`rust-dispatch.sh`、`run_leg.sh`、3 个 campaign 脚本、
  `gate0_driver.py`、`r76_stats.py`、`reg_stats.py`、`collect_invariants.py`、
  `verify_audit.py`、`seed_fixture.py`、`wait_settled.py`、`snap_metrics.py`、
  `sustained_c8_driver.py`、`gate2_common.py`、`kill_restart_smoke.sh`

**清理**：48 份 `connection.json`（含私有测试 API Key）在每条腿结束后立即删除，
证据目录内 `connection.json` 数量为 **0**。凭据扫描（`Bearer <token>`、`api_key`、`launch_token`、
`BEGIN ... PRIVATE KEY`，含 gzip 内容）零命中。证据目录 39 MiB / 1,779 文件。
本轮未 commit、未 push、未 merge、未建 tag；唯一被触碰的项目文件是本证据目录（新增未跟踪）。
`docs/performance-review/2026-11-06-p0-recovery-verification/`（他人未跟踪 P0 证据树）未读取/修改。
