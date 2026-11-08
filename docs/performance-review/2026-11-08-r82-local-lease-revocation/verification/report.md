# R82 第一阶段（Gate 0 + 对抗矩阵）执行报告

判据：`criteria.json` / `protocol.md` / `gate0.md` / `adversarial.md` / `freeze.txt`
（sha256 开跑前 5/5 核对匹配）。本轮**不执行**性能三臂（A/C/F）、retention、issue28 场景。

## 结论（逐项）

### Gate 0

| ID | 状态 | 关键读数 |
|---|---|---|
| G0-1 | **PASS** | 32.006 s / 33 行；全日志 pass 1..281 连续；间隔 846–1086 ms（区间 [775,1600]）；interval=1000；9 字段齐 |
| G0-2 | **PASS** | get_database_state 33 = polled 33；F 臂 validate_session 0；A 臂 20/20=1.0；gds p50 6.92 ms / p95 7.61 ms / ok 100%；diff 三项 0 命中 |
| G0-3 | **PARTIAL** | 3 次尝试 1 次命中（60.2 ms reason=redeemed）；未命中时 authority 报错→不撤销、客户端 409；generation 不导出；session_seats 56.6 s 内仍 1 |
| G0-4 | **UNVERIFIED** | 165 s：revoked/mismatch/errors 全 0；renewal_sequence **5→16（+11）**；sink `renew` 事件 **0**（结构性不可达） |
| G0-5 | **PASS** | interval=0：trace 0 / gds 0 / pass_failed 0；vs worker-base：audit +60/60、appends +40/40；local=0 → 20/20；缓存读仍返回旧行 |
| G0-6 | **PASS** | load 200：audit **+600/+600**、appends **+400/+400**；tail 15 s（F 16 pass）audit/appends/cache/state 全不变；两臂链 head==tail |
| G0-7 | **PASS** | 49/30001 → range 文本；abc/-1/空 → integer 文本；0/50/30000 成功（0 无 trace） |
| G0-8 | **PASS** | grep 0 命中；平台 731 键 / worker 241 键，lease/revalidat 命中 0；diff 三项 0 命中 |

**Gate 0 不是全绿**（G0-3 PARTIAL、G0-4 UNVERIFIED）→ 按 `gate0.md:271`/`:282` 不得进入性能阶段。

### 对抗矩阵

| ID | 状态 | 关键读数 |
|---|---|---|
| AM-1 | PARTIAL | 1/3 命中：60.2 ms reason=redeemed；502 upstream_rejected + execution_completed=false + may_have_committed=false + journal not_executed；未命中两次 409 placement_unavailable |
| AM-2 | PARTIAL | 96.1 ms reason=superseded、mismatch=1、502；旧会话不再服务；fence 前 ack 行在新 epoch visible=**1**（判据写 0） |
| AM-3 | PASS | `a_renewal_that_the_worker_has_not_seen_does_not_invalidate` ok |
| AM-4 | PASS | `a_renewal_storm_does_not_invalidate` ok；E2E 409 session_moved=0 |
| AM-5 | PARTIAL | 25 pass errors=25 / revoked=0 / pass_failed=0；deadline 前 200；deadline 后 **502**（判据写 503） |
| AM-6 | PARTIAL | clean-restart 锚点测试 1 passed；Unauthorized 不撤销有 E2E 证据；直证缺失 |
| AM-7 | PASS | quarantine 测试 ok（钉住现状） |
| AM-8 | PASS | trace 0 / gds 0 / mode=writer / revoke 后 200/201 持续至 783 ms |
| AM-9 | PARTIAL | 信号全采集；session_seats=1 在 56.6 s 内未归零 |
| AM-10 | PASS | Go 单元 4 个测试全过（2 条文本映射 + 无证据 502 + unsettled isolate）；E2E 四元组一致 |
| AM-11 | PARTIAL | 首页 200/8625；revoke 后第二页 200 + 8625 行 + 0 error（re-grant 后新 cursor） |
| AM-12 | PARTIAL | Go 单元（提交期未知/隔离）通过；撤销窗口内 INSERT 未构造（只有 409 session_moved） |
| CR-1 | **PASS** | 行恰好 1 份；链 454→464 连续；unclean `worker-a exited without a clean proof`；verify pass |
| CR-1r | PARTIAL | recover exit 0、stop clean、链连续；SQL disabled（无成功读）；2 个 backend 对象哈希变化 |
| CR-2 | UNVERIFIED | 未执行（时间）；需 worker 级重启路径或暂停 re-grant 的开关 |
| CR-3 | PARTIAL | unclean ✓；重启被门禁拒；recover 后重启成功并读到 201 行、**无隔离** |
| CR-4 | PARTIAL | c/d ✓；a 由 worker-b 接管；b 未构造；**CR-4e UNVERIFIED** |
| T1–T4 | **PASS** | 5 passed / 0 failed / 2 ignored |
| RI-1..4 | PASS | 钉子行未变；Go 单元通过 |

## 是否阻断进入性能阶段

**是。** 两个阻断项：

1. **G0-3 PARTIAL**：撤销行与 50 ms pass 的相位是竞态（3 次 1 命中）；且 `get_worker_state`
   不导出 `generation`、`session_seats` 在 56.6 s 内未归零。
2. **G0-4 UNVERIFIED**：冻结判据要求 `detail.command=renew` 的 sink 事件 ≥10，但 worker
   从不调用 `AuthorityCommand::Renew`（控制面续租走 Go reconcile），该信号结构性不存在。

另有 9 项对抗/崩溃恢复为 PARTIAL、2 项 UNVERIFIED（CR-2、CR-4e），
按 `criteria.json` 的 `adversarial_matrix.rule`，`correctness` 不得为 PASS。

## 未闭合项

- CR-2（未执行）、CR-4e（判据已标 UNVERIFIED）、AM-6 的「authority 重启后直证」、
  AM-12 前半（撤销窗口内 INSERT）。
- G0-3 的 `generation` 与 `session_seats` 归零；G0-4 的 renew 事件口径。
- 全部结论仅覆盖单机 macOS arm64 + 本地栈 + 127.0.0.1 + 无 TLS + 默认配额；不构成容量/SLA，
  也不构成掉电安全结论（KG-9）。

## 证据与复算

- 原始读数：`gate0/evidence/`、`adversarial/<ID>/`、`crash-recovery/<ID>/`、`raw/`。
- 脚本：`scripts/r82_api.py`、`r82_stack.py`、`r82_harness.py`、`r82_g0_7.py`、
  `r82_verify.py`、`r82_am5.py`、`r82_cr.py`、`r82_recover.py`。
- 环境与偏离：`env.md`（含 dev.py 副本来源/diff、二进制 sha256、栈表、D1–D12 偏离）。
- 提交：本目录所在 commit（`git log --oneline -1`），未 push。
