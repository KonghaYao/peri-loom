# R80 独立验证报告：worker watchdog 周期复核本地租约

- 候选：`d8f6e20a`（父 `e2a2df1b`，分支 `fix/r80-local-lease-revocation`，`main` 未动）
- 冻结判据（未修改，哈希已核）：
  `criteria.json 3f54ca7e…`、`gate0.md 5845515e…`、`adversarial.md 1145f627…`、
  `protocol.md 60b41bcc…`、`freeze.txt 0ebc6059…`、草稿 `03fa6483…`
- 本段只做三件事：独立重建 + 质量门、Gate 0、对抗矩阵与崩溃恢复 E2E。**未做性能 A/B**。

## 1. 结论

| 区域 | 结论 |
|---|---|
| 重建与质量门 | **PASS**（Rust 715+48+10 全过；Go `vet` + 整包测试全绿；Python 2 个失败为父提交同款既有失败） |
| Gate 0 | **PASS（带偏离）**：G0-1/2/4/5/6 通过；G0-3 机制通过，但客户端可见分类与判据不符（见 §4.2） |
| 对抗矩阵 | 6 PASS（AM-2/3/5/7/8/11）、5 PARTIAL（AM-1/4/9/10/12）、1 UNVERIFIED（AM-6） |
| 崩溃恢复 | 1 PASS（CR-2）、3 PARTIAL（CR-1/3/4）；CR-3 的「不隔离」子项在会话未关闭的变体下 **FAIL** |
| 总体 | **PARTIAL** —— 修复的核心机制成立且可复现，但判据里若干字面期望（语句路径 503、AM-4 无会话丢失、AM-6、CR-3 不隔离、CR-1/4 clean stop）未被观测到 |

一句话：**复核按周期跑、请求路径零新增、误撤销为 0、关掉精确回退、不写耐久记录**——这些都被
实测坐实；**失效后的语句分类是 502 `upstream_rejected` 而不是 503 `sql_unavailable`**，且在本机
单控制面配置下控制面往往先于 1000 ms 的 worker 复核拒绝请求。

## 2. 重建、身份与质量门

工作区：`git status --porcelain` 只有两条未跟踪目录（`2026-11-06-p0-recovery-verification/`
未触碰；本证据目录未提交）。HEAD = `d8f6e20ab742d9146a926ce7709e2a339f1dc9db`。

| 二进制 | sha256 | 构建 |
|---|---|---|
| worker（候选） | `29c6245931cfb2be412fd9bd2b9733fb241a7b82de6197af05ebdc83af25faac` | `cd prototypes/v1 && ulimit -n 92160 && cargo build --release --locked --bin peri-loom-v1`（rustc 1.98.1，17.79 s） |
| platform | `9e657069570c0f9ea33e23393bc0846e423fa4deb3aa9bd2ae5a8edc7e838883` | `cd prototypes/v1/platform && go build -o … ./cmd/peri-platform`（go1.27.3，`vcs.revision=d8f6e20a`，`vcs.modified=true` 仅因未跟踪证据目录） |
| 修复前 worker（对照） | `a5f06389bc5b870e463f7f4e8c083955e27dd97e0bcad77ba84273a41dd5cf5d` | `git archive e2a2df1b` → `/private/tmp/r80v/parent-src`，`CARGO_TARGET_DIR=…/parent-target cargo build --release --locked`；`strings` 中无 `lease_revalidation` |
| launcher `dev.py` | `10c44c8a047f9c88c543fffd5e6fd5dd45817abe382a89fc3f1b4995b580c793` | 仓库文件 |
| fixture seed | `092c2ad78024084cc9364de6b7710276e2fd04a03a552cc61dd1699f86626210` | R56 修正版，201 threads / 8,625 messages / 20,177,069 chars |

质量门（原始输出在 `verification/quality-gates/`）：

| 命令 | 结果 |
|---|---|
| `cargo fmt -- --check` | exit 0 |
| `cargo clippy --all-targets --no-deps -- -D warnings` | exit 0（9 条上游 `turso_core` 警告，不失败） |
| `cargo test --lib` | **715 passed / 0 failed / 12 ignored**（75.6 s） |
| `cargo test --test statement_worker` | **48 passed / 0 failed / 5 ignored** |
| `cargo test --test lease_revalidation` | **10 passed / 0 failed**（含 AM-7 钉住用例、AM-3 续租竞争） |
| `go vet ./...` | exit 0 |
| `go test -count=1 .`（platform 整包） | **ok 178.173 s**，exit 0；本轮已知 flaky 未复现（不据此宣称稳定） |
| `python3 -m unittest test_dev_sql_observer` | 16 tests / **2 failed**：`test_cli_flag_pins_fresh_launch`、`test_default_off_cannot_reopen_without_stop_proofs`。用父提交同一对文件复跑同样 **2 failed**（14 tests），属既有环境失败；候选新增的 2 个测试通过 |

## 3. Gate 0（先于任何 A/B，A/B 未在本段执行）

细节与原始数字见 `verification/gate0-results.json`；原始 JSON 在 `verification/gate0/raw/`。

| 项 | 结果 | 关键数字 |
|---|---|---|
| G0-1 调用按周期出现 | PASS | 36.1 s 窗口 **38 条** `NATIVE_LEASE_REVALIDATE`（自 30 s 的 25–32 按比例换算 28.9–43.3）；`get_database_state` 严格窗口 **38 = polled 之和 38**；间隔 **846–1086 ms**（阈值 700–1300）；`duration_ns` p50 **5.68 ms**、p95 **7.63 ms**（阈值 10/50 ms）；`result=ok` **39/39**；`polled={1}` |
| G0-2 请求路径零新增 | PASS | F 臂 `validate_session` **0**（36 s 窗口与 20 条 pipeline 的受控 burst 均为 0）；A 臂同一 20 条 burst **20 次 = 1.0/请求**，证明仪器有效。窗口内 3 次 `validate_lease` 全部来自控制面续租（burst 内 5 次共享同一个续租 parent request id，与 20 个 SQL request id 无交集） |
| G0-3 撤销动作可见 | PASS（机制） | period=50：revoke 后 **64.8 ms** 出现 `outcome=revoked reason=redeemed`（阈值 ≤2×period=100 ms）；worker `mode=revoked`、`ttl=0`、`sessions=0`；平台 `session_seats 1→0`。**分类偏离见 §4.2**；period=1000 时控制面先在 587 ms 以 409 拒绝，worker 行不出现 |
| G0-4 误撤销为 0 | PASS | period=50 两轮共 **37 次成功 authority renew**、**400/400 条 F1 成功**、`revoked=0`、`mismatch=0`（33 个 pass）；一轮在 50 ms 调用预算下出现 1 条 `outcome=error` 并由 `outcome=recovered` 清除，无撤销。**最佳单窗口 19 次 renew，略低于「≥20」的字面计数**（第 20 次被控制面自身续租 fence），记录为子项偏离 |
| G0-5 关掉即旧行为 | PASS | interval=0：trace 行 **0**、`get_database_state` **0**、`validate_session` **0**、`session_seats 0→0`；同负载（20 条 F1）audit **+66**、journal **+42**，与**修复前二进制完全相同**（parent 亦 +66/+42）。无新增 `thread::spawn`（代码检查）；线程计数随诊断/线程池波动（4–6），不作为独立证据 |
| G0-6 复核不写 durable | PASS | C 臂（0 个 pass）与 F 臂（38 个 pass）同负载：audit **66 = 66**、operation journal **42 = 42**（±0） |

## 4. 对抗矩阵（`verification/adversarial-results.json`）

### 4.1 逐项

| ID | 状态 | 关键实测 |
|---|---|---|
| AM-1 revoke | **PARTIAL** | 64.8 ms 本地失效；mode revoked/ttl 0/sessions 0；`may_have_committed=false`、`execution_completed=false`、journal `terminal/not_executed`、**不隔离**、**无 outcome_unknown**；但客户端拿到 **502 `upstream_rejected`**，不是判据的 503（见 §4.2） |
| AM-2 epoch 取代 | PASS | grant(worker-b, epoch 9, expected 8) → **95.4 ms** `reason=superseded`；旧会话 502、0 行；`visible=0` 由已通过的 R77T2 运行时用例覆盖；控制面 1.5 s 后 re-grant 恢复服务 |
| AM-3 续租竞争 | PASS | authority 先续租、worker 不续：16 个 pass 内 `revoked=0`、200/200 读成功；runtime 用例通过 |
| AM-4 续租风暴 | **PARTIAL** | 19 次 renew + 200 条 F1 全成功、`revoked=0`；但第 20 次被控制面续租 fence，控制面 re-grant 使会话 `session_moved`——「无会话丢失」在该构造下不成立 |
| AM-5 authority 不可达 | PASS | SIGSTOP authority 后同一会话 **50 次读跨 25.0 s 全成功**；21 个 pass 全部报错但 **撤销 0**，ledger 只打一条 `outcome=error`；本地 deadline 到期后 **503 `sql_unavailable`**、mode revoked/ttl 0，且**没有** revalidation revoked 行 |
| AM-6 authority 重启 | **UNVERIFIED** | 裸重启被恢复门拒绝：`authority recovery operator_required … dirty marker without a readiness record or stop proof`；`--recover` 无法执行读 |
| AM-7 quarantine | PASS（钉住） | Rust 用例通过；另一次非计划内真实 quarantine（authority EMFILE → `namespace_blocked`）中 `get_database_state` 报错、复核不撤销，与钉住行为一致 |
| AM-8 kill switch=0 | PASS | 5 次试验：revoked 行 **0**、`get_database_state` **0**、同会话继续返回 **201 行** 7–26 次，mode 保持 writer；控制面在 **229–790 ms** 后以 409 拒绝（缺陷 B 原样复现） |
| AM-9 资源归零 | PASS（报告缺口） | worker `sessions=0`、`session_seats=0`、`active_permits=0`、`unknown_held_permits=0`、cleanup 无失败；`pending close`/`retirement_health` 未单独采集 |
| AM-10 平台分类 | **PARTIAL** | 单元层：新 Go 用例把 `local ownership revoked or detached` 归为 **503 `sql_unavailable`**、`may_have_committed=false`、`terminal/not_executed`、不隔离；E2E 语句路径的 worker 文本是 **`unknown worker session`**（平台日志），不在短语表 → **502 `upstream_rejected`**。**开会话路径**（open）文本是 ownership 短语 → 503 |
| AM-11 mid-cursor | PASS | 首页 8,625 行；失效后下一页 `step_error code=upstream_rejected`、**0 行**、非静默截断；cursor close 200；不隔离 |
| AM-12 写路径 | **PARTIAL** | 失效后 `INSERT` 派发前拒绝、`execution_completed=false`、`may_have_committed=false`（同样 502）；「失效恰好落在提交期」的 fence 半场未构造，引用 R77T3 与已通过运行时用例 |

### 4.2 关键发现（判据期望与实现的差异）

1. **语句路径的分类不是 503。** 失效后 sweep 立刻把平台会话标记关闭/退役，下一条语句在 worker
   侧命中的文本是 `SQL execution not entered: unknown worker session`（平台日志原文；
   直接打 worker 时是 `worker session closing`），两者都不在 `sql_failure.go` 的短语表里，
   于是落到 `502 upstream_rejected`。判据 AM-1/AM-10/AM-12 期望的 `503 sql_unavailable` 只在
   **open 路径**上出现（worker 返回 `local ownership revoked or detached`）。安全性质
   （NotExecuted、`may_have_committed=false`、不隔离、无 outcome_unknown）全部成立。
2. **默认 1000 ms 下控制面先手。** 直接对 authority revoke 后，控制面在 **0.23–0.79 s** 内就把
   placement 标为非服务并以 409 `placement_unavailable` 拒绝，worker 的复核行在 1000 ms 周期下
   不会出现。也就是说本机单控制面配置下，缺陷 B 的用户可见陈旧窗由控制面决定（亚秒级），
   而不是租约 TTL；R80 的本地复核只在控制面更慢（或不可用）时提供额外保护。period=50 时
   worker 复核赢下竞态（64.8–95.4 ms），证明机制本身有效。
3. **非计划内发现（与 R80 无关，但真实）**：原生 `/v1/sql/cursor/fetch` 在没有已打开 cursor 时
   返回 **502 `outcome_unknown`（possible_commit=true）并隔离命名空间**（复现于 run-s1，
   `adversarial/raw/incidental-cursor-fetch-no-cursor.json`）。一个畸形客户端序列就制造
   提交疑点并触发隔离，属既有分类缺陷。
4. **AM-6 与 CR-3 暴露同一族恢复门**：不干净的 run dir 无法就地重启
   （`recovery_evidence` 缺失 / pending open 未结算 → 隔离），与本轮 R80 改动无关。

## 5. 崩溃恢复（`verification/crash-recovery/cr-results.json`）

| 用例 | 状态 | 结果 |
|---|---|---|
| CR-1（写 ack 后 SIGKILL worker） | **PARTIAL** | 关会话变体：行 **恰好 1 份**、`total_threads 201→202`、audit 899→901 **连续且 hash 链接**、`verify_no_unresolved_operations` **PASS**；`launcher-stop` **unclean（"worker-a exited without a clean proof"）**——直接重启的 worker 没有 owned-stop proof，属构造限制。开会话变体：写仍在 1 份，但 launcher-stop 与未决检查失败（pending open 未结算） |
| CR-2（失效后 SIGKILL worker） | **PASS** | 失效行出现后杀 worker；重启后 **regrant 前 0 次 200**（503×3），1.32 s 后由控制面 re-grant 恢复；插入行 **1 份**；旧会话 **409 `session_moved`**；audit 908→917 连续 |
| CR-3（revoke 后核前 SIGKILL platform） | **PARTIAL / 子项 FAIL** | 关会话变体：重启后首次 open **200 且数据正确（202 行）**——控制面启动期已 re-grant，属**新租约的合法读**，不是缓存读；无 outcome_unknown、无隔离、链连续。开会话变体：旧会话 **403 `invalid_session`**（确定性拒绝、0 行 ✓），但新 open **409 `database_isolated`**（判据要求不隔离 ✗），`verify_no_unresolved_operations` **FAIL**。隔离来自既有「pending open 未结算」启动规则 |
| CR-4（复核在途 SIGKILL，period=50） | **PARTIAL** | revoke 后 30 ms 杀 worker；重启后 regrant 前无 200 缓存行、插入行 1 份、旧会话 409、audit 连续 927；「pass 在途」无法证明（重启 worker 的日志未带 trace），`launcher-stop` 仍 unclean |

不变量：**复核零 durable 写入**（G0-6 精确相等）；**已 ack 写不丢不重**（CR-1/2/4 均为 1 份，
messages 保持 8,625）；**隔离只由既有规则产生**（CR-3 的 pending open、§4.2 的第 3 条），
复核判定本身从未产生隔离。

## 6. 未验证项

1. **AM-6**（authority 重启、authorized 集合为空）：被恢复门拒绝，无法构造。
2. **AM-12 的「失效落在提交期」**：需要 gate 住 `append_wal` 的探针，本段未构造。
3. **CR-1/CR-2/CR-4 的 `launcher-stop clean`**：直接重启的 worker 无 owned-stop proof。
4. **「复核 pass 在途」的 CR-4 证明**：重启 worker 未带 trace，无法定位被杀瞬间是否有 pass 在途。
5. **线程计数**：只做了代码检查（无新增 spawn）+ 不稳定的 `ps -M` 计数。
6. **`pending close` / `retirement_health`**：未单独采集。
7. 真实掉电/机器崩溃、性能与容量：不在本段。
8. 统计功效：本段只做机制与对抗，不做性能结论

## 7. 偏离与不确定点

见 `verification/deviations.md`。要点：两 worker 的栈形状、period=50 用于可观察性、
CR 的直接重启、AM-3/4 的控制面干扰、AM-6 的恢复门、fd 上限导致的非计划 quarantine。

## 8. 证据文件

原始数据（全部为本次运行生成，未修改任何冻结文件）：

```
verification/
  binaries.json                                        (重建身份、质量门、哈希)
  gate0-results.json                                   (G0-1…G0-6 逐项)
  adversarial-results.json                             (AM-1…AM-12 逐项)
  crash-recovery/cr-results.json                       (CR-1…CR-4 逐项)
  deviations.md
  verification-report.md                               (本文件)
  quality-gates/{rust-gate1.log,rust-tests.log,go-gates.log}
  gate0/raw/*.json                                     (10 个窗口/风暴/撤销原始结果 + 4 个 harness summary)
  adversarial/raw/*.json|*.log                         (AM-2/5/8/11、分类日志、非计划隔离)
  crash-recovery/raw/*.json|*.log                      (CR-1/2/3/4、EMFILE quarantine、控制面 failover)
  scripts/{r80_api.py,r80_harness.py,stack.sh,restart_worker.sh,restart_stack.sh,cr1.py,cr2.py}
```

复跑入口：`verification/scripts/stack.sh start <run-dir> <port> <interval|-> <local|-> <diag|->`，
再用 `r80_harness.py window|revoke-case|renew-race|cursor-case` 与 `cr1.py`/`cr2.py`。

## 9. 给下一段的判断材料

- 机制层可以直接引用：周期调用、请求路径零新增、误撤销 0、kill switch 精确、零 durable 写入、
  ≤2×period 的本地失效（50 ms 周期下 64.8/95.4 ms）。
- 若要宣称「失效后客户端得到 503」，需要先把语句路径的 `unknown worker session` /
  `worker session closing` 纳入平台分类（或让 worker 在 sweep 前返回 ownership 短语）；
  当前实现与判据不一致。
- 默认 1000 ms 下控制面先手（0.23–0.79 s），因此性能 A/B 的「成本为 0」结论仍应由 Gate 0 的
  机制证据承担；本轮未做 A/B。
