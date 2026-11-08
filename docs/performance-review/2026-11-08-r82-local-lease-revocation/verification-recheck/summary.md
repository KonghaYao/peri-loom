# R82 阶段一复验：总表与三条最重要发现

复验者：独立验证角色。判据 `main` @ `d3888e88`（5 文件 sha256 5/5 匹配），
执行者提交 `40ca45c2`，候选 `e5607b14`。详细论证见 `recheck-report.md`。

## 总表

| 项 | 执行者 | 我的分类 | 一句话 | 证据 |
|---|---|---|---|---|
| G0-1 | PASS | 未独立复跑 | 不在本次范围；抽查未见矛盾 | — |
| G0-2 | PASS | 部分复核 | 断言 6（diff 不含 `execution.rs`/`ownership/provider.rs`/`ownership/context.rs`）我独立核对成立；其余未复跑 | `evidence/repo-state.txt` |
| **G0-3** | **PARTIAL** | **FAIL（判据缺陷 + 竞态）** | 机制成立（我 2/2 命中、53.7 ms 采到 `mode=revoked`/`ttl=0`）；但 `generation` 不导出、`session_seats→0` 与 5 分钟空闲语义冲突、断言 1 是 20–90 ms 竞态 | `evidence/g0-3-round1.json`、`g0-3-round2.json`、`am9-seat-timeline.json` |
| **G0-4** | **UNVERIFIED** | **判据不可达（G0-4 层面 FAIL）** | `detail.command=renew` 在 worker 侧 sink 结构性不存在；任何窗口都拿不到 ≥10 次 | `evidence/g0-4-renew-sink.txt` |
| G0-5 | PASS | 未独立复跑 | 判据要求 `worker-base` 对照，不在本次范围 | — |
| G0-6 | PASS | 抽查一致 | 我重算 C/F 两臂的 load/tail 计数与链连续性，与报告逐项相同 | `evidence/spot-checks.txt` |
| G0-7 | PASS | 抽查一致 | 8 个注入值的退出码/错误文本/trace 行数全部与报告相同 | `evidence/spot-checks.txt` |
| G0-8 | PASS | 未独立复跑 | — | — |
| **AM-1** | PARTIAL | **PARTIAL** | 安全不变量全部成立；但实际文本是 `worker session closing`（不在冻结表内），`generation` 不可观测，座位不是问题 | `evidence/g0-3-round1.json`、`refusal-text.txt` |
| **AM-2** | PARTIAL | **PASS** | `visible=0` 是判据误写（R77T2 说的是「被 fence 拒绝的 INSERT 不可见」）；`visible=1` 对已 ack 行才是安全侧 | `recheck-report.md` B2 |
| AM-3 / AM-4 / AM-7 / AM-8 | PASS | 未独立复跑 | Rust harness 用例，证据在提交里 | — |
| AM-5 | PARTIAL | **PARTIAL（判据不可达 503）** | 撤销风暴/pass_failed 均未出现；503 需要 `local ownership revoked or detached`，该构造实际文本是 `worker session closing` → 502 | `evidence/refusal-text.txt` |
| **AM-9** | PARTIAL | **PARTIAL（无泄漏）** | 全部命名信号可采集、除 seats 外全 0/空；seats 等于未关闭会话数，5 分钟空闲超时归零 | `evidence/am9-signals.json`、`am9-seat-timeline.json` |
| AM-10 | PASS | 抽查一致 | Go 单元两条钉子 + 无证据 502 均通过；E2E 502 四元组与我观测一致（文本见上） | `evidence/spot-checks.txt` |
| AM-11 | PARTIAL | **PARTIAL（判据不可达其形态）** | 第二页是新 baton + 8625 行 = 平台重执行；交付新鲜行，不是陈旧缓存 | `recheck-report.md` B5 |
| **AM-12** | PARTIAL | **PASS** | 我在 t=84.8 ms 构造了窗口 INSERT：502 + `not_executed` + 无副作用 | `evidence/am12-window-insert.json` |
| CR-1 | PASS | 未独立复跑 | 不在本次范围 | — |
| CR-1r / CR-3 / CR-4 | PARTIAL | 未独立复跑 | 不在本次范围 | — |
| CR-2 | UNVERIFIED | 未独立复跑 | 执行者自述未执行 | — |
| T1–T4 | PASS | 未独立复跑 | 证据在提交里 | — |

## 三条最重要的发现

### 1. `session_seats=1` 不是座位泄漏（否证「修复会破坏会话配额」）
平台自带语义 `session_seats_semantics = "…an open keeps its seat until close or idle expiry"`
（`platform/metrics.go:98`），空闲超时 **5 分钟**（`gateway_native_idle.go:11`、`hrana_http.go:38`）。
我自己的栈：2 个未关闭会话 → seats 2；close 一个 → 1；两个都无人关闭时按 5 分钟超时归零
（15:50:49 seats=1，15:54:22 seats=0）。执行者自己的 `g0-3-revoke.json` 里
`metrics_before.session_seats` 在 revoke **之前**就是 1。
⇒ G0-3 断言 4 与 AM-9 的座位期望都与平台语义冲突，应改判据；候选没有座位泄漏。
（与执行者不一致：他们把 `session_seats=1` 列为阻断项之一。）

### 2. AM-2 的 `visible=0` 是判据误写，执行者的 `visible=1` 是安全侧
R77T2 的断言（`src/ownership/tests/session_validation_adversarial.rs:576-585`，子进程 `:761` / `:784`）
说的是「**被 fence 拒绝的 INSERT** 不得对后继 epoch 可见」，失败消息原文
"the fence-refused insert became visible to the superseding lease"。
判据（`criteria.json:366`、`adversarial.md:86`）写成「fence 前**提交**的行不可见」，把主语写反了。
执行者的 E2E 读的是已提交并 ack 的行在新 epoch 可见（rows=1）—— 那正是「已 ack 写不丢」（CR-1）要求的行为。
该断言按判据自己的「复用 R77T2 已通过的运行时断言」由已通过用例覆盖 ⇒ AM-2 应为 **PASS**。
（与执行者不一致：他们判 PARTIAL 并把它当成冲突项。）

### 3. AM-12 前半可以构造，而且通过；同时暴露出 `classification_matrix` 缺第三种文本
我撤到 `mode=revoked`（t=53.7 ms 采到）后，在 t=84.8 ms 立即发
`INSERT INTO r82recheck(id,note) VALUES (2,'window')`：得到 **502 `upstream_rejected`**、
`execution_completed=false`、`may_have_committed=false`、平台日志 `worker_error=SQL execution not entered: worker session closing`、
无 `outcome_unknown`；随后读回只有 baseline 一行 ⇒ 窗口内的写**没有落库**。
（与执行者不一致：他们判「前半未构造」→ PARTIAL。）
同一观测暴露判据缺陷：`classification_matrix`（`criteria.json:307-321`）只有
`unknown worker session → 502` 与 `local ownership revoked or detached → 503` 两行，
而本 base 上撤销后的实际文本是 **`worker session closing`**（`src/worker_rpc/session_entry.rs:194`），
不在表内，平台按 `sql_failure.go:152` 默认分支给 502。这影响 AM-1 / AM-5 / AM-10 / AM-12 的分类半场。

## 结论

**阻断进入性能阶段在冻结判据下成立**：Gate 0 的 G0-3 / G0-4 无法 PASS，且按 `gate0.md:271-272`
两者属「FAIL 项本身来自判据缺陷」，应回协调者改写并重新冻结；correctness 也因 AM-1/5/9/11 与
CR-2/CR-4e 的 PARTIAL/UNVERIFIED 不得为 PASS。
**但没有任何安全不变量被破**（无隔离、无 `outcome_unknown`、`may_have_committed=false`、
已 ack 写不丢、窗口写无副作用），本轮的阻断项**不应记成候选缺陷**。
