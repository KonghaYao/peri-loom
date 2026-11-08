# R82 阶段一测量结果的独立复验（verification-recheck）

复验对象：`main` @ `d3888e88`（冻结判据）+ 执行者提交 `40ca45c2`（Gate 0 与对抗矩阵测量结果）。
候选：`fix/r82-local-lease-revocation` @ `e5607b14`。
本报告的所有读数来自我自己的命令输出或我复核过的原始证据文件；未引用历史轮次数字，
未修改任何项目文件 / 判据 / 执行者证据，未触碰 `fix/r80-…`、`fix/r81-…` 与 `/private/tmp/peri-r75/`。

> 交付说明：本目录随单个提交 `docs(perf)：R82 阶段一测量结果的独立复验` 提交。
> 为遵守「提交一次、不得 amend / 不得补记提交」的约束，提交 sha 不在本文件内第二次写入，
> 而是写在本次交付的返回结构里（`改动文件 + 提交 sha` 一栏）。

## 0. 能力探测、身份与复验环境

第一条命令（原文）：

```
git -C /private/tmp/r82/base-main rev-parse HEAD && git -C /private/tmp/r82/base-main log --oneline -3 && shasum -a 256 /private/tmp/r82/bin/*
40ca45c2bb9b2a49ea8f85876cf2250bfc8b90c2
40ca45c2 docs(perf)：R82 Gate 0 与对抗矩阵测量结果
d3888e88 docs(perf)：冻结 R82 本地租约撤销重评与性能三臂判据
5f811433 docs(perf)：冻结 R81 派发前确定性拒绝分类修复的判据
722785f4…  /private/tmp/r82/bin/peri-platform-base
a51b5725…  /private/tmp/r82/bin/peri-platform-base-novcs
a51b5725…  /private/tmp/r82/bin/peri-platform-cand-novcs
043b81d0…  /private/tmp/r82/bin/peri-platform-r82-cand
7e341db3…  /private/tmp/r82/bin/worker-base
29c62459…  /private/tmp/r82/bin/worker-r82-cand
```

判据 5 文件 sha256 我重算后 5/5 与任务书一致（`criteria.json fc70e8ff…`、`adversarial.md 0f7d1848…`、
`gate0.md 51560eec…`、`protocol.md 579c6fbd…`、`freeze.txt 36ba446f…`），复核时刻未变。

我自己的栈（不复用执行者的栈/脚本/run dir）：

| 项 | 值 |
|---|---|
| run dir | `/private/tmp/r82recheck/s1`（0700，全新卷） |
| 端口 | `127.0.0.1:21810`（起栈前 lsof 探测为空） |
| launcher | `/private/tmp/r82/r82v/dev-r82.py`，sha256 `10c44c8a…`，与候选 `dev.py` 逐字节相同；仓库 `dev.py` 仍为 `9ef52b88…`（未改） |
| launcher 参数 | `--run-dir … --listen 127.0.0.1:21810 --no-build`（`--tls` 未传 = TLS 关） |
| 平台 / worker | `peri-platform-r82-cand 043b81d0…` / `worker-r82-cand 29c62459…`（与判据 identity 一致） |
| 环境 | `PERI_NATIVE_GATE_TRACE=1`、`PERI_LEASE_REVALIDATE_INTERVAL_MS=50`、`PERI_DIAG_SLOW=1`、`PERI_DIAG_DIR=<0700>`、`PERI_DIAG_RPC_LINK=1` |
| 停止 | `launcher-stop.json` = `clean / terminal_proof_written / unresolved_operations=false`，4 个服务 exit 0（`evidence/recheck-stack-stop.json`） |

证据文件全部在 `verification-recheck/evidence/`，文件名避开 `.gitignore` 的 `raw/` 与 `*.log`。

---

# （A）决定性项

## A1. G0-3「撤销动作可见且粒度正确」

**判据原文**

- `gate0.md:123-146`：臂 F、`interval=50`；断言 1「revoke 后 ≤ `2×50+300 = 400 ms` 内出现
  `outcome=revoked database=<tenant>/<database> reason=redeemed`」；断言 2「下一个汇总行 `revoked=1`、`mismatch=0`」；
  断言 3「worker `get_worker_state`：该库 `mode=revoked`、`remaining_ttl_ms=0`、`generation` 较 revoke 前 `+1`」；
  断言 4「平台 `/v1/metrics`：`session_seats` 从 1 归 0（既有 sweep），`active_permits` 最终归 0」；
  断言 5 粒度（多库）。
- `criteria.json:200-215`：同上五条与 `fail_if`。
- `criteria.json:293`：Gate 0 结果格式是 `status(PASS|FAIL)` —— **冻结词表里没有 PARTIAL / UNVERIFIED**。
- `gate0.md:271-272`：任何一项 FAIL → 停止 performance；**若 FAIL 项本身来自判据缺陷，回到协调者重写判据并重新冻结，不得就地放宽**。

**执行者说法**（`verification/gate0-results.md:37-50`、`gate0/gate0-results.json`）：PARTIAL。理由三条：
撤销行与 pass 相位竞态、3 次尝试仅 1 次命中；`generation` 不导出；`session_seats` 56.6 s 未归零。

**我的独立观测**

1. **机制成立，且命中是竞态而不是缺陷。** 我自己的栈上两轮 revoke 都命中：
   `worker-a.log` 有两行 `level=warn event=lease_revalidation outcome=revoked database=local_default/demo reason=redeemed`；
   对应汇总行 `NATIVE_LEASE_REVALIDATE pass=204 … revoked=1 mismatch=0 errors=0` 与
   `pass=862 … revoked=1 mismatch=0 errors=0`。即 **2/2 命中**（执行者为 1/3）。
   第二轮我用 ~5–20 ms 的间隔采样 `get_worker_state`：`t=33.2 ms` 仍是 `writer`，`t=53.7 ms` 采到
   `{mode:"revoked", remaining_ttl_ms:0, epoch:3}`，`t=74.9 ms` 已变成 `acquiring`（epoch 4）——控制面 re-grant 在
   约 75 ms 完成，这就是竞态窗口（`evidence/g0-3-round2.json`）。
2. **`mode=revoked` 是可观测的。** 上面的 53.7 ms 样本直接证明接口能给出 `mode=revoked` + `removed_ttl=0`。
   执行者「未采集到 `mode=revoked`」是采样间隔问题——他们自己的 AM-2 证据
   `verification/adversarial/AM-2/grant-supersede.json` 的 `worker_state_after` 就是 `mode:"revoked", remaining_ttl_ms:0`。
3. **`generation` 确实不导出。** 我实测 `get_worker_state` 的库条目键集 =
   `["binding","database","epoch","mode","remaining_ttl_ms"]`；类型定义 `src/ownership/types.rs:155-165`
   的 `DatabaseOwnership` 没有 `generation` 字段（`generation` 只在 `ownership/runtime.rs` 内部用于竞态校验）。
   ⇒ 断言 3 的后半 **在当前可观测面上不可达成**（判据缺陷，不是候选缺陷）。
4. **`session_seats` 1→0 不是泄漏。** 平台自带语义文案
   `session_seats_semantics = "occupied_session_seats_not_concurrency_permits_an_open_keeps_its_seat_until_close_or_idle_expiry"`
   （`platform/metrics.go:98`；实现注释 `platform/admission.go:342-348`），空闲超时是
   **5 分钟**（`platform/gateway_native_idle.go:11`、`platform/hrana_http.go:38`）。我的观测：
   2 个未关闭会话 → seats 2；关闭一个 → 1；两个都在**无人关闭**的情况下按 5 分钟超时归零
   （15:50:49 seats=1，15:54:22 seats=0）。执行者自己的 `g0-3-revoke.json` 里
   `metrics_before.session_seats` 在 revoke **之前**就是 1（会话是测试自己打开的）。
   ⇒ 断言 4 的写法与该构造冲突（判据缺陷）。详见 `evidence/am9-seat-timeline.json`。
5. 断言 5（多库粒度）我未独立复做；复核执行者 `s2c` 原始读数：worker-b（demo2）`ok 256→379`、
   `revoked=0`、无 revoked 行、revoke 后 demo2 读 200/201 —— 与其报告一致。

**我的分类：FAIL（不是 PASS）**，但归因是**判据缺陷 + 竞态**，机制本身工作：
断言 3 的 `generation` 不可观测；断言 4 与文档化的座位语义冲突；断言 1 是 20–90 ms 的竞态窗口
（我 2/2、执行者 1/3，说明它可达但不稳定）。按 `gate0.md:271-272`，这类 FAIL 应回到协调者改写判据后重新冻结。
执行者用 PARTIAL 标签不在冻结词表内（他们在 `env.md:110` D12 已承认），但其「阻断」结论与我的相同；
**我不认同把 `session_seats=1` 列为阻断项**——它是未关闭会话的正常占用。

**证据**：`evidence/g0-3-round1.json`、`evidence/g0-3-round2.json`、`evidence/am9-seat-timeline.json`、
`evidence/recheck-env.json`；代码锚点 `src/ownership/types.rs:155-165`、`platform/metrics.go:98`、
`platform/admission.go:342-348`、`platform/gateway_native_idle.go:11`、`platform/hrana_http.go:38`。

---

## A2. G0-4「误撤销为 0（守住续租窗口）」

**判据原文**

- `gate0.md:150-169`：`critical` 断言 3（`gate0.md:161`）「`detail.command=renew` 事件数 ≥ 10（证明窗口内确实发生了续租；
  否则该窗口不算 G0-4 证据）」；`gate0.md:169` FAIL 条件「`renew` 事件 < 10」。
- `criteria.json:216-230`：`:223` 同一断言；`:228` fail_if「renew 事件数 < 10（则该窗口不作为 G0-4 的证据，
  改换更长窗口或更多库）」。
- `gate0.md:39`：L2 腿 = sink 的 `event=authority_rpc_link` 行（`detail.command` / `duration_ns` / `result`）。

**执行者说法**（`gate0-results.md:52-64`）：UNVERIFIED。理由：`detail.command=renew` sink 事件结构性不存在，
worker 不调 `AuthorityCommand::Renew`；控制面续租走 Go reconcile，不经过 Rust sink。

**我的独立核查（代码检索 + 执行者原始证据）**

- `git grep -n 'AuthorityCommand::Renew' e5607b14 -- prototypes/v1` 共 7 处：
  `src/authority_rpc/client.rs:215`（只做 `request_id` 匹配）、`src/authority_rpc/server.rs:1279`（authority 侧处理分支）、
  `src/slow_diagnostics/rpc_link.rs:199`（诊断名映射 `"renew"`）、以及 4 处测试
  （`tests/lease_revalidation.rs:214`、`tests/p4_remote.rs:168`、`tests/p4_runtime_helpers/remote.rs:222`、
  `tests/p4_verify/process.rs:422`）。**`src/` 下没有任何生产构造点。**
- worker 侧的续租入口是 `OwnershipCommand::RenewLease`（`src/ownership/runtime.rs:210`），由控制面下发，不是 worker 调 authority。
- 控制面的续租：`controller/reconcile_grants.go:59-78`（`planRenew` 组 `authorityAction{Command:"challenge", Intent:{Kind:"renew"}}`）
  和 `:130` 的 `controller.authorityCall(...)` —— Go 进程直接调 authority，不经过 worker 的 `AuthorityRpcLink`。
- sink 只在 worker 侧客户端（`src/slow_diagnostics/rpc_link.rs`）产出，所以 `"renew"` 只有在 worker 自己发 `AuthorityCommand::Renew` 时才会出现。
- 执行者原始证据 `verification/gate0/evidence/g0-4-renew-window.json`：
  `authority_before.renewal_sequence = 5`、`authority_after.renewal_sequence = 16`（+11，续租确实发生），
  但 `sink_commands = {"get_database_state": 1467, "validate_lease": 11}`、`sink_renew_results = {}`、
  `out_of_band_renews = []`。

**我的分类：判据不可达（判据缺陷），不是候选缺陷。** 断言 3 在任何窗口长度、任何库数下都不可能达成，
`fail_if` 里「改换更长窗口或更多库」的补救也不存在。执行者的 UNVERIFIED 定性正确；但按 `criteria.json:293`
的冻结词表，G0-4 也只能记 FAIL（阻断），且同样是判据缺陷。这不是候选能修的项。

**证据**：`evidence/g0-4-renew-sink.txt`（含逐条 `file:line`）。

---

# （B）分类正确性

## B1. AM-1（authority revoke）

**判据原文**：`criteria.json:334-353`（detection half 四条 + classification half 要求把
`(worker 文本, HTTP, code, audit outcome)` 四元组原样落盘）；`adversarial.md:69-80`；
`criteria.json:305-332`（`classification_matrix`：只有两行文本）；`criteria.json:306`「先记录文本，再按下表取期望」；
`adversarial.md:47-49`「不得把 R81 的映射当作门槛」。

**执行者说法**（`adversarial-results.md:31-46`）：PARTIAL。s2b 命中 60.2 ms、下一行 `revoked=1`、四元组成立；
s2c/s2d 未命中（409 `placement_unavailable`）；平台 message 是固定文案，**推断**文本与 `unknown worker session` 行一致（KG-1）。

**我的独立观测**

- 命中：2/2（见 A1）。
- 撤销后语句：**502 `upstream_rejected`**、`execution_completed=false`、`may_have_committed=false`；
  无隔离、无 `outcome_unknown`（`evidence/g0-3-round1.json`）。
- **worker 实际文本不是 `unknown worker session`**：平台日志写的是
  `worker_error=SQL execution not entered: worker session closing`（两处，15:45:18 与 15:48:48，
  `evidence/refusal-text.txt`）。出处 `src/worker_rpc/session_entry.rs:194` `ensure!(!state.closing, "worker session closing")`。
  该文本不在 `sql_failure.go:55-90` 的短语表里，落到 `sql_failure.go:152` 的默认分支 → 502。
- operation journal（我自己的）：`state=terminal`、`business_outcome=not_executed`、`cleanup_outcome=not_applicable`、
  `ambiguous=false`、`rejected=true`、`execution_completed=false`、`may_have_committed=false`、`execution_proven=false`
  —— §1 的共同不变量全部成立。
- `mode=revoked`/`ttl=0` 成立（53.7 ms 样本）；`generation` 不可观测；`session_seats` 不成立（见 A1）。

**我的分类：PARTIAL**。理由：断言 3 的 `generation` 不可观测、断言 4 的座位期望与构造冲突；
并且**冻结 `classification_matrix` 缺第三种文本**（`worker session closing`），
所以分类半场无法用冻结表逐字判定。**安全不变量全部成立**。
与执行者同标签，但纠正两点：(a) 文本不是 `unknown worker session`，而是 `worker session closing`；
(b) `session_seats` 不构成问题。

## B2. AM-2（epoch 取代）

**判据原文**：`criteria.json:355-371`；`expected`（`:366`）「reason=superseded；旧会话在 fence 前提交的行对新 epoch
不可见（`visible=0`，**复用 R77T2 已通过的运行时断言**）」；`fail_if`（`:367-370`）reason=redeemed / 旧会话仍能读到旧行。
`adversarial.md:82-87` 同。

**执行者说法**（`adversarial-results.md:48-56`）：PARTIAL。reason=superseded（96.1 ms）、旧会话不再服务；
但「在 epoch 5 提交并 ack 的行 `r82-am2-fence` 在 epoch 7 读回 rows=1」⇒ 他们判 `visible=1`、与判据写的 0 不符。

**我的核查（R77T2 的真实语义）**

- R77T2 的断言在 `src/ownership/tests/session_validation_adversarial.rs:576` 的测试里：
  `:581-585` 取子进程标记 `R77T2 visible=` 并断言 `== "0"`，失败消息是
  **"the fence-refused insert became visible to the superseding lease"**。
- 子进程（`:761`）对**旧会话**执行 `INSERT INTO items VALUES (1)`（被 fence 拒绝），
  `:784` 用 `next_epoch_count` 在新 epoch 上 `SELECT count(*) FROM items WHERE id = 1`（`:524`）。
- ⇒ `visible=0` 说的是「**被 fence 拒绝的写入**不得对新 epoch 可见」，不是「fence 前已提交的行走不可见」。
  判据条文把主语写错了（R80 的 `criteria.json:83` 写作「崩溃前已提交行对旧会话不可见」，措辞也不一致）。
- 判据自己要求「**复用 R77T2 已通过的运行时断言**」。该用例在执行者的 T1–T4 证据
  `verification/adversarial/T1-T4/session-validation-adversarial.txt` 里是 `... ok`（同一 target 同一次 run）。
- 执行者的 E2E 读的是**已提交并 ack** 的行在新 epoch 可见（rows=1）。这与 CR-1「已 ack 写不丢」是同一安全属性，
  `visible=1` 才是安全侧；若真按「fence 前提交的行不可见」实现，反而是数据丢失。

**我的分类：PASS**（在声明的两层：E2E 的 reason=superseded、四元组、复核后旧 worker 不再服务缓存读；
Rust 层的 `visible=0` 由已通过的 R77T2 用例覆盖）。判据条文有**措辞缺陷**（主语写错），需要改写，
但**不是候选缺陷**。**与执行者分歧**：他们的 PARTIAL 建立在对 `visible` 的误读上，并且与「已 ack 写不丢」自相矛盾。

**我未独立复做**：E2E 的四元组复核（执行者 502 记录与其 raw `responses` 一致：4 次 200/201 行后在 108.4 ms 得到 502）；
我采信其 raw 读数，未自己起第二条库做 supersede。

## B3. AM-5（authority 不可达）

**判据原文**：`criteria.json:407-423`；断言 4（`:416`）「本地 deadline 到期后由既有 `check()` 置 `Revoked`，
出现的是 **503 `sql_unavailable`** 而不是复核 revoked 行」；`fail_if`（`:419-421`）只有两条：
authority 不可达导致本地撤销、出现 `pass_failed`。
`adversarial.md:109-117` 同；`criteria.json:306` 要求先记录 worker 文本；`criteria.json:331` 只把
「`unknown worker session` → 503」排除出通过条件（KG-1，`criteria.json:883-888`）。

**执行者说法**（`adversarial-results.md:69-77`）：PARTIAL。25 个 pass、`errors` 合计 25、`revoked=0`、`pass_failed=0`；
deadline 前读 200/201；33 s 后读 **502**（判据写 503）。

**我的核查**

- 我复核其原始 `adversarial/AM-5/authority-unreachable.json`：`during.trace` 25 条，`errors` 合计 25，`revoked` 0；
  `lease_revalidation_lines` 只有一条
  `outcome=error … error=authority transport failed; outcome may be unknown`；`pass_failed_lines` 空；
  `read_before_deadline = 200/201`；`read_after_deadline = 502 upstream_rejected` 且
  `execution_completed=false`、`may_have_committed=false`；`metrics_after` 三个计数全 0。这些与他们的描述一致。
- **但他们没有记录 worker 文本**（判据 `criteria.json:306` 的第一步）。平台的 message 是固定文案，
  无法从中反推文本。我用同一拒绝路径做了独立观测：撤销/本地失效后语句拿到的文本是
  `worker session closing`（`session_entry.rs:194`），平台按 `sql_failure.go:152` 默认分支给 502。
- 503 那一行需要 `local ownership revoked or detached`（`sql_failure.go:76` → `sqlFailureRefused` → 503，`:138-139`），
  它要求语句到达 `ownership/context.rs:91` 的本地检查、而会话还没进入 closing。`stop()` → `finish_detach()`
  在句柄空闲时会 `worker.close(database)`（`src/ownership/runtime.rs:923-990`），会话随即 closing/被移除，
  所以 503 只在「会话尚未开始关」的窄窗口可达。这是一个**构造/时序**问题，不是候选改了分类。

**我的分类：判据不可达（503 字面）+ 安全不变量成立 → PARTIAL，不是候选缺陷。**
执行者的 PARTIAL 标签对，但归属应写成「未记录文本 + 该构造实际文本不在冻结表内」；
不能记作「候选返回了 502 而判据要 503」。

## B4. AM-9（会话回收与资源归零）—— 最高优先级正确性问题

**判据原文**：`criteria.json:478-496`；`status_rule`（`:490`）「必须全部采集到且全为 0/空；任一命名信号未采集 →
本条判 PARTIAL（reporting gap）」；`fail_if`（`:492-495`）「任一计数非 0 且**不能归因于尚未完成的既有 sweep**
（超过 `2×interval+500 ms` 仍非 0）」、`ownership_failures` 非空。
`adversarial.md:150-168`；SC-5（`criteria.json:980`）。

**执行者说法**（`adversarial-results.md:106-121`）：PARTIAL。全部命名信号已采集；
`session_seats=1` 在 600 ms、5 s、56.6 s 采样都未归零。

**我的独立观测（自己的栈）**

- 全部命名信号都能采集：平台 `session_seats` / `active_permits` / `unknown_held_permits`、
  `deferred_session_close` 的 10 个键、`deferred_durability.maximum=4096`；
  worker `sessions`、`retirement` 9 个字段、`ownership_failures`。
- 除 `session_seats` 外全为 0/空：`sessions=0`、`retiring/quarantined/tombstones/pending_statements/pending_io/
  retained_engines/retained_connections=0`、`native_instances=1 == len(instances)=1`、`ownership_failures=[]`、
  `deferred_session_close` 全 0（`pending/pending_max/enqueued/inline/failed/retried/unresolved/flushed`）、
  `deferred_durability.inline_total=0`（`evidence/am9-signals.json`）。
- `session_seats` 就是「当时未关闭的会话数」：2 个未关闭会话 → 2；close 一个 → 1；
  两个都在**无人关闭**的情况下按 5 分钟空闲超时归零（15:50:49 → 1，15:54:22 → 0）。
- 执行者自己的 `g0-3-revoke.json` 的 `metrics_before.session_seats=1` 是在 **revoke 之前**采集的。

**我的分类：PARTIAL（按 status_rule 的字面：seats≠0），但没有座位泄漏。**
「修复会破坏会话配额」这一假设被**否证**：座位按 open/close 与文档化的 5 分钟空闲超时正常流转。
`fail_if` 的「不能归因于尚未完成的既有 sweep」在此可归因于「未关闭的会话 + 5 分钟超时」，
不是复核引入的占用。判据把 `2×interval+500 ms` 当成回收窗口，与平台 5 分钟的空闲超时不一致（判据缺陷）。

## B5. AM-11（mid-cursor 失效）

**判据原文**：`criteria.json:519-536`：断言 1「撤销后不再交付任何结果行（新增行数 = 0）」、断言 2 HTTP 200、
断言 3 终止帧为**流内** error 帧、断言 4 close 200 / 不隔离 / 无 `outcome_unknown`；
`single_reading_note`（`:530`）只有一种读法；`adversarial.md:181-190`。

**执行者说法**（`adversarial-results.md:133-142`）：PARTIAL。首页 200/8625 行/baton；revoke 成功；`invalidation_seen=true`；
第二页 200/8625 行/8628 帧/`errors=[]`；原因：第二页落在 re-grant 之后，是合法新查询。

**我的核查（读其 raw `adversarial/AM-11/cursor.json`）**

- `first_page = 200 / 8625 行 / baton:true`；`revoke = 200 / mode:"revoked"`；`invalidation_seen = true`。
- `second_page = 200 / 8625 行 / 8628 帧 / errors:[]`，`body_head` 以
  `{"base_url":null,"baton":"0ee67536c19e5f1935c07bf9b2eb96ba"}` **新的 baton 开头**，随后是 `step_begin` 与行。
- 首页已经把 8625 行全部返回；若是「续页」，第二页应当 0 行。返回 8625 行 + 新 baton ⇒ 平台**重新执行**了 cursor
  （新会话/新 baton），不是陈旧缓存；`cursor_close = 200, baton:null`；`open_after = 200`。
- 全部信号的 `session_seats=2`（会话未关）、`worker.sessions=0`、`rejection_reasons_total={"placement_unavailable":9}`（未命中撤销的那些尝试）。

**我的分类：PARTIAL（判据不可达其预期形态）**：该构造的失效发生在两页之间，平台在 re-grant 后重开会话并重跑 SQL，
因此不可能出现「流内 error 帧 + 0 新行」；交付的是**新鲜行**，安全不变量（不静默截断、不隔离、无 `outcome_unknown`）未破。
与执行者同标签，关键事实（新 baton）由我复核确认。

## B6. AM-12 前半（撤销窗口内的 INSERT）

**判据原文**：`criteria.json:538-554`：前半「INSERT 在派发前被拒，`execution_completed=false`、`may_have_committed=false`，
状态码按 `classification_matrix`」；后半降为 Go 单元（KG-5 `criteria.json:911-915`）。
`adversarial.md:192-206`。

**执行者说法**（`adversarial-results.md:144-154`）：PARTIAL。撤销窗口只有 60–85 ms，未能在窗口内发 INSERT；
600 ms 后用旧 session 发 INSERT 得到 409 `session_moved`（re-grant 已发生，不属于 classification_matrix 的两种形态）。

**我的独立构造（做到了）**

- 先 `CREATE TABLE r82recheck` + 插入 baseline（id=1，200）。
- revoke（epoch 5）；以 ~4 ms 间隔轮询 `get_worker_state`，**一采到 `mode=revoked`（t=84.8 ms）立即**发
  `INSERT INTO r82recheck(id,note) VALUES (2,'window')`。
- 读数：**502 `upstream_rejected`**、`execution_completed=false`、`may_have_committed=false`；
  平台日志 `worker_error=SQL execution not entered: worker session closing`；**无 `outcome_unknown`**；
  随后读回 `[[1,"baseline"]]` —— 窗口内的写**没有落库**（`evidence/am12-window-insert.json`）。
- journal 记录：`execute / terminal / not_executed / rejected=true / ambiguous=false / execution_completed=false /
  may_have_committed=false / execution_proven=false`。

**我的分类：PASS（前半）**：INSERT 在派发前被拒、证据正确、无副作用。
状态码按「实际文本」是 502 —— 但该文本不在冻结表内（与 AM-1 同一处判据缺口），所以「按表」这一步无法逐字完成。
**与执行者分歧**：他们说未构造；我构造并通过。

---

# （C）完整性

## C6. 提交内容只新增证据、未改产品代码

```
git show --numstat --pretty=format: 40ca45c2 | awk ...  → files 67  insertions 60038  deletions 0
git show --name-only --pretty=format: 40ca45c2 | grep -v '^docs/performance-review/2026-11-08-r82-local-lease-revocation/verification/'
  → 空
git show --name-only ... | grep -E 'prototypes/|\.gitignore|dev\.py|_test\.go'
  → 空
```
**结论：通过**（67 个文件全部在 `verification/` 下，零删除；无产品代码/测试/`dev.py`/`.gitignore` 改动）。

## C7. 仓库与分支状态

- `main`：`40ca45c2`（= `d3888e88` + 1 个提交；`git rev-list --count d3888e88..HEAD` = 1）。
- `fix/r82-local-lease-revocation` = `e5607b143ec2101628c7972a680a6362c9869965`（未动）。
- `fix/r80-local-lease-revocation` = `d8f6e20ab742d9146a926ce7709e2a339f1dc9db`（未动）。
- `fix/r81-predispatch-rejection-classification` = `33fc646ca001f84783c062b8d8cb9e9970a0d3e4`（未动）。
- `origin/main` = `d79b7f4bba133a8dff5bb03dbaf65ae381557e27`（未 push）。
**结论：通过**（`evidence/repo-state.txt`）。

## C8. 密钥扫描（67 个文件）

- `Authorization` 5 处、`Bearer` 3 处：全部是 `scripts/r82_api.py` / `scripts/r82_stack.py` 里构造请求头的代码，
  与 `env.md:122` 的说明文字；不是凭据值。
- `plk1_`（API Key 前缀）**0**、`pldb1.`（库 id 前缀）**0**、PEM **0**。
- 形如 `"sql_token"/"control_token"/"authority_token"/…` 的**键名** 5 处：全部是读取路径代码（`r82_api.py:104,105,110,116`、`r82_stack.py:132`），没有值。
- 38 个可解析 JSON 的键名遍历：含黑名单片段的键 **0** 个。
- 2 个不是单 JSON 的多段文件（`evidence/stacks-stop-1.json`、`stacks-stop-2.json`）只含 `launcher_stop` 字段。
- `launch.json` 全文/片段未出现在提交里。
**结论：0 个真实凭据命中，通过**（`evidence/secret-scan.txt`；按要求只报文件与行号）。

## C9. 残留进程与端口

- 起栈前：21800–21860、22000–22130 全部无监听。
- 停栈后：我自己的 5 个 pid（36782 launcher、36797 authority、36798 platform、36800 worker-a、36801 worker-b）全部退出；
  `ps` 无任何 `dev-r82` / `peri-platform-r82` / `worker-r82` / `peri-platform-base` / `worker-base` 进程；
  两段端口全部空闲。
- 无关进程 `/private/tmp/r81v2/target-cand/release/peri-loom-v1`（pid 10309）未被触碰。
**结论：通过**（`evidence/recheck-stack-stop.json`、`evidence/recheck-env.json`）。

## C10. 证据自洽性抽查（3 份原始证据 vs 报告文字）

| 抽查 | 原始证据 | 重算读数 | 与报告 |
|---|---|---|---|
| G0-7 非法 interval | `gate0/evidence/g0-7-injection.json` | 49/30001 → exit 1 + range；abc/-1/"" → exit 1 + integer；0 → 2.5 s 存活、trace 0；50 → 24 行；30000 → 1 行 | 一致 |
| AM-10 Go 单元 | `adversarial/AM-10/go-unit.txt` | 4 个用例 PASS；503 `sql_unavailable`（local ownership）/ 502 `upstream_rejected`（authority rejection）/ 502 `outcome_unknown`+隔离 / P6 EOF 用例 PASS | 一致 |
| G0-6 不写 durable | `gate0/evidence/g0-6-{f,c}-load.json` | C：idle 517/922 → load 1117/1322（+600/+400），tail 不变、trace 0；F：454/880 → 1054/1280，tail 不变、trace 16；两臂 `head_equals_tail=true`、`sequence_gaps=[]` | 一致 |

**结论：3/3 一致**（另附两项非随机抽查，见 `evidence/spot-checks.txt`；其中
`gate0/evidence/g0-3-revoke.json` 的 `metrics_before.session_seats=1` 报告未提及）。

---

# 总判定

**「阻断进入性能阶段」在冻结判据下成立**，但归因不是候选缺陷：

1. Gate 0 无法全绿：**G0-3**（断言 3 的 `generation` 不可观测、断言 4 与平台座位语义冲突、断言 1 是 20–90 ms 竞态）
   与 **G0-4**（`renew` sink 结构性不存在）**都不是候选能修的**；按 `gate0.md:271-272` 属「FAIL 项本身来自判据缺陷」，
   应回协调者改写并重新冻结。
2. `classification_matrix`（`criteria.json:307-321`）缺第三种实际文本 `worker session closing`
   （`src/worker_rpc/session_entry.rs:194`），影响 AM-1 / AM-5 / AM-10 / AM-12 的分类半场。
3. 即使按我对 AM-2（PASS）与 AM-12 前半（PASS）的更有利读法，AM-1 / AM-5 / AM-9 / AM-11 仍是 PARTIAL，
   加上 CR-2 / CR-4e 的 UNVERIFIED，按 `criteria.json` 的 verdict 规则 **correctness 不得为 PASS**，
   因此性能阶段不得开始。
4. **没有任何安全不变量被破**：无隔离、无 `outcome_unknown`、`may_have_committed=false`、已 ack 写不丢、
   审计链/操作日志连续、窗口内的写没有副作用（我复核的范围内）。
5. **最高优先级的正确性疑问（座位泄漏）被否证**：`session_seats` 按 open/close 与 5 分钟空闲超时正常流转，不会破坏会话配额。

**建议**（不属于我的判决）：把 G0-3 的断言 3/4、G0-4 的断言 3 与 `classification_matrix` 补全后重新冻结，
再重跑 Gate 0；不要把本轮的四项记为候选缺陷。
