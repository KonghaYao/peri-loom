# R75 — 会话校验本地化（session-validation-local）

- **轮次**：R75
- **slug**：`session-validation-local`
- **base commit**：`174cfc3a28d69296ad09ef68b94fcafbef2b1d70`
- **判据文件**：`criteria.json`（机器可判据，与本文件同目录、同一提交）
- **冻结时间（UTC）**：`2026-11-07T11:57:59Z`
- **冻结时测量腿数量**：0（本文件与 `criteria.json` 提交时，本轮尚无任何 A/B 测量腿）

本文件是人读摘要；机器判据以 `criteria.json` 为准。两者冲突时以 `criteria.json` 为准，且不得在测量开始后修改任何一方。

---

## 1. 假设与机制

把 `ContextStore::validate_session` / `ContextStore::validate_transaction` 改为**本地校验**：只做
`generation()` 比对与 `context.check(...)`（保留 lease deadline 检查与 draining 状态下拒绝新事务的规则），
不再为「打开会话」与「每请求」发出 authority `validate_session` / `validate_transaction` RPC。

关键安全前提：**真实读写仍由 `FencedStore::check_binding` 做最终 fencing**——本地校验通过不等于数据操作被授权；
陈旧 binding 必须在首次真实数据操作时被存储层拒绝，而不是静默成功。因此本改动改变的是**校验的位置**，
不是**授权的结论**。

预期收益来源（同窗口必须自行重测，见 §9）：

- R74 Stage B 实测 `validate_authority` p50 **151.3µs = `open_session` 的 88.0%**；
- R44 probe C 实测 authority `check_binding` 约 **84µs/次**，其中 `ownership_view()` 约 85µs；
- R41 的**部分**本地校验（只去掉 open 路径上一次）已使 F1 json −17.6%、pb −18.4%（6/6 轮同向）；
- R44 probe B 的**全量**本地校验上限探针为 F1 **0.50 → 0.34/0.36ms（−28%~−32%）**。

因此本轮假设：F1.select-1 两种协议的中位延迟下降 **≥20%**（`<10ms` 场景的仓库协议门槛）。

**上限证据与本轮的差别**：R41/R44 的探针不在当前 `main` 栈上测得（`main` 已前进到
`174cfc3`，含 R45–R52/R56/R57/R64/R71/R72/R73/R74 等改动）。本轮**必须同窗口重测基线**，
不得复用历史窗口的绝对值；历史数字只用于确认「方向存在且量级够」。

---

## 2. A/B 设计

| 项 | 取值 |
|---|---|
| 主场景 | `F1.select-1`，协议 `json-pipeline` 与 `protobuf-pipeline`（**均为必需协议**） |
| 次要报告场景 | `L1.list-20`，协议 `json-pipeline`（只报告，不设主门槛，见 §4） |
| 对数 | **6 对** |
| 每对腿数 | **4 腿**，顺序 `A/B/B/A`（抵消腿内的单调漂移） |
| 每腿样本 | **1 warmup + 125 timed** |
| 每腿环境 | **独立 stack + 全新卷 + 重新导入同一 fixture**（`threads=201 / messages=8625 / chars=20177069`） |
| 配额 | 默认值：`max_sessions=16`、`max_concurrent=100`、`rps=500`、`max_result_bytes=4MiB` |
| 观测器 | **全程关闭** `PERI_DURABILITY_OBSERVER` 与 SQL open observer |
| 二进制 | **A 与 B 的 platform 二进制相同**（同一 base commit 构建）；A/B **仅 worker 二进制不同** |
| 二进制来源 | 验证者必须从**已提交源码**自行构建，并记录 platform/worker 两侧 SHA-256 |
| 测量窗口 | 所有基线数字**同窗口现测**；不得引用历史窗口绝对值 |

为什么 platform 必须相同：本轮改动位于 Rust worker（`ContextStore` 的校验实现）。若两侧 platform 不同，
F1 的端到端差异会混入 Go 侧改动，主指标不可归因。worker 差异是唯一的自变量。

`125 timed` 的样本量是为统计判据（§3）服务的：R67 已证明在亚毫秒场景、腿内 CV 50–90% 时，
「每腿 5 样本、以腿中位的中位做判决」的功效接近掷硬币；125 样本/腿 × 6 对可支撑样本级
Mann-Whitney 与 bootstrap。

---

## 3. 主指标（每个必需协议分别判定）

对 `json-pipeline` 与 `protobuf-pipeline` **各自独立**判定，四条全部满足才算该协议达标：

1. **效应量**：6 对的 p50 比值（B/A）的**中位 ≤ 0.80**（即 ≥20% 改善）；
2. **一致性**：**≥5/6** 对 < 1.00（允许 1 对反向，避免单轮噪声否决，但不容忍系统性反向）；
3. **统计显著性**：两臂合并样本级 **Mann-Whitney 双侧 p < 0.01**；
4. **区间估计**：按**腿**重采样 10,000 次的合并 p50 比值 **bootstrap 95% CI 上界 < 0.90**
   （下界不设限；上界卡 0.90 是为了拒绝「改善但不确定是否 ≥10%」的结果）。

第 4 条与第 1 条不重复：第 1 条测点估计，第 4 条测估计的稳定性；两者都过才不依赖偶然窗口。

---

## 4. 次要报告项：L1.list-20

L1 **不设主门槛**，只报告比值与样本级统计（中位、Mann-Whitney、bootstrap CI）。同时 L1 受**回归门
≤1.10 保护**（见 §5）——即 L1 不能退化，但不能用来证明本假设。

---

## 5. 回归门清单

设计：**2 轮 × A/B/B/A，每腿 1 warmup + 5 timed**，使用与主测量**同一对二进制**。

| 场景 | 协议 / 档位 | 约束 |
|---|---|---|
| `W1.insert` | json-pipeline | 比值 ≤ **1.10** |
| `B1.batch-20` | json-pipeline、protobuf-pipeline | 比值 ≤ **1.10** |
| `X1.concurrency` | c8，指标 qps | 比值 ≥ **0.90** |
| `sustained-c8` | 指标 qps | 比值 ≥ **0.90** |
| `H1.content-20mb` | json-cursor | 比值 ≤ **1.10** |
| `F1.select-1` | json-pipeline、protobuf-pipeline | 比值 ≤ **1.10**（自回归保护；与主指标方向相反则不构成冲突） |
| `L1.list-20` | json-pipeline | 比值 ≤ **1.10** |

回归门是**单项否决**：任一项越界即不合入，不因主指标收益大而豁免。

已知环境敏感项（照旧记录、不作为豁免理由）：快场景（F1/B1/C1）单腿抖动可达数十个百分点；
X1 的 c8/c16 在宿主瞬态下方向可互换；H1 每腿 5 timed 仅作非劣检查。若出现方向不一致，
按 CLAUDE.md 既有做法**复测**并在记录中写明是复测结论还是判噪声，不得静默取有利方向。

---

## 6. 不变量

全部腿（主测量 + 回归门）都必须满足：

- **wire 字节**：`F1.json=312`、`F1.protobuf=40`、`L1.json=15627`、`B1.json=4900-5050`
  （区间仅因 `query_duration_ms` 位数）、`B1.protobuf=686`、`H1.json=20608525`、`H1.protobuf=20272006`；
- **行数**：`F1=1`、`L1=40`、`H1=8625`；
- **审计链**：连续且 `head == tail`；
- **座位/许可**：结束时 `session_seats=0`、`active_permits=0`、`unknown_held_permits=0`；
- **耐久计数器**：`journal_appends`/`journal_syncs`/audit fsync 的**每请求**值与基线差异 **≤10%**
  （本改动不移除任何耐久记录；若计数下降，说明有记录被跳过，属缺陷而非收益）；
- **错误**：`0 × 429`、`0 outcome_unknown`、`0 audit_unavailable`、`0 session_moved`、`0 × 502/503`；
- **launcher stop**：`clean`、`terminal_proof_written`、`unresolved_operations=false`；
- **fixture**：`complete`，`threads=201 / messages=8625 / chars=20177069`。

---

## 7. 正确性 / 安全证据（合入前必须具备）

1. **Gate 0（机制核验）**：B 侧 worker 的 authority `validate_session` 计数必须**低于** A 侧
   （预期 `2→0` 或 `2→1`，以实测为准）；`PERI_SESSION_VALIDATION_LOCAL=0` 时必须回落到 A 侧计数与行为。
   **计数探针在正式测量前移除**，且探针二进制不得用于任何测量腿。
2. **kill switch**：`PERI_SESSION_VALIDATION_LOCAL=0` 恢复完整 authority 校验，计数与延迟与基线等价（噪声内）。
3. **存储 fencing**：必须有证据证明本地校验后真实读写仍经 `FencedStore::check_binding`——
   代码路径证据（调用于数据操作路径上、非仅会话打开）+ 单元/集成测试
   （**陈旧 binding 在首次数据操作被拒绝，不得静默成功**）。此项不成立则本改动不可合入，
   与性能数字无关。
4. **崩溃重启 smoke**：kill 平台进程后重启：已 ack 写可读、审计链连续、无可疑状态。
5. **测试**：本地校验语义单测（合法通过 / deadline 过期拒绝 / draining 拒绝新事务 / generation 不匹配拒绝）；
   flag 关闭等价测试。

---

## 8. 失效条件（invalidation）

出现任一条，该腿/该轮数据作废，不得进入统计，也不得用其余数据「补齐」结论：

- 任何非 200 响应；
- `outcome_unknown` / `session_moved` / `audit_unavailable` / 502 / 503；
- 审计链断裂；
- fixture 不完整；
- 二进制 SHA 或镜像 digest 与记录不符；
- 观测器未关闭；
- 环境异常（启动失败、端口冲突、磁盘不足、遗留压测进程）。

---

## 9. 判决规则

**合入条件**（全部满足）：

1. 主指标两个必需协议各自通过 §3 的四条判据；
2. §5 回归门全部项通过；
3. §6 不变量全部满足；
4. §7 的 fencing 证据成立（其余正确性证据同为合入前置，不得以「性能通过」代替）。

合入后写 CLAUDE.md 实验记录表（只写实测数字、受控 A/B 结论与剩余风险）。

**未达条件**：`git reset` 实验分支回 `main`，**保留失败证据与 reset 前的 commit sha**，
不合入、不申请例外（`criteria.json` 的 `no_exception`）。

---

## 10. 与 reflect 草案的偏离及理由

### 偏离 (a)：L1 从「主门槛」改为「次要报告项 + 回归门 ≤1.10」

**理由**：会话校验是**每请求的固定绝对成本**（R74 实测 `validate_authority` p50 151.3µs）。
L1.list-20 的端到端时间被 20 行结果的序列化与传输抬高，固定绝对成本在其中占比被显著稀释；
用 L1 做 20% 主门槛**检验的不是本假设**，而是在测「大结果路径是否也顺带变快」。
把它降为次要报告项，同时**保留 ≤1.10 的回归门**，既不让它否决一个已被 F1 证明的改动，
也不容忍它退化。

**该决定在首条测量腿之前做出**（本文件与 `criteria.json` 同一提交，此时测量腿数量为 0）。

### 偏离 (b)：取消「先做上限探针」，改为「引用 R44 probe B 已测上限 + 前 3 对 futility 早停」

**理由**：生产补丁与探针补丁是**同一代码路径**（差异只有 flag 与测试代码），
先实现生产补丁再测量，避免对同一路径重复测量两次、也避免探针二进制与生产二进制不可比。
上限证据已经存在：R44 probe B 全量本地校验上限 **−28%~−32%**，明显高于 20% 门槛。

用**前 3 对 futility 早停**替代「实施前探针」作为成本控制：

> 完成前 3 对（即 3 对 × 4 腿 = 12 腿）后，若**任一必需协议**的中位比值 **> 0.85**，
> 立即停止并判**方向关闭**（上限未达 `<10ms` 场景 20% 门槛），不再补足 6 对；
> 若 **≤ 0.85** 则继续补足 6 对。

0.85 是**早停阈值而非验收阈值**：它比 0.80 更宽松，只用于在「明显够不着 20%」时尽早止损；
即便前 3 对 ≤0.85 通过早停检查，最终仍必须按 §3 用 6 对判定。

---

## 冻结声明

本判据（`criteria.json` 与本 `protocol.md`）在本轮**首条测量腿之前**冻结，
冻结时间 `2026-11-07T11:57:59Z`，base commit `174cfc3a28d69296ad09ef68b94fcafbef2b1d70`。

- 冻结之后**不得改判**：不得修改阈值、样本量、场景清单、回归门、不变量、失效条件或判决规则；
  不得在中途增删腿、复用其他窗口的基线、或把某条不适用判据事后剔除。
- 若实测发现判据本身有缺陷（例如某不变量在两侧都不成立），只能**记录该缺陷并判本轮无效**，
  不能就地改判后继续。
- **验证者的 FAIL 不得被单方面推翻**。执行者可以提出异议并附证据，但最终由用户裁决；
  用户未裁决前，FAIL 保持生效，实验分支不得合入。
