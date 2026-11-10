# P0 本地崩溃恢复验收（g2b 独立验证）

- 分支：`feat/p0-post-ready-recovery`，HEAD `34f2c91`
- 验证者：独立实例（g2b），无历史上下文；只读仓库 + `/private/tmp/peri-g2b-*` 下的自有驱动与运行目录。
- 范围：**N5（3 卷）**、**N12（2 卷）**，并回归 **N2（3 卷）、N4（3 卷）、N11（5 卷）**。
- 结论摘要：N5 3/3 PASS；N12 2/2 的「旧 etag 拒绝 + 旧 argv flock」PASS，但「storage 拒绝旧 epoch」**UNVERIFIED**（无受支持注入手段，不读取/复用真实 worker 凭据），故 N12 整体 **PARTIAL**；N2/N4/N11 全部 PASS。修复未弱化 fail-closed（含负向测试）。**总判决 PARTIAL**。

---

## 1. 前置检查

| 检查 | 期望 | 实际 |
|---|---|---|
| 分支 | `feat/p0-post-ready-recovery` | `feat/p0-post-ready-recovery` |
| HEAD | `34f2c91` | `34f2c914657742a07a7b76680cdd99487ad98374` |
| 链上包含修复 | `69c7677`、`34f2c91` | `git log`：`34f2c91 test(recovery)：按签名信封读取 launcher 停止记录` / `69c7677 fix(launcher)：post 恢复事实改由权威校验器快照生成` |
| `git status --short` | 仅未跟踪 `docs/performance-review/2026-11-06-p0-recovery-verification/` | 一致（验证结束时仍一致，见 §9） |
| 判据 `:363-403` SHA-256 | `76e660121cee6ed497113a1e6dc5321f3b4c86a911d7ad94f03e6c490446718f` | 一致 |
| 整文件 SHA-256 | `c4faadb1c58c745b1c27928713b7e30ffb211b15806db1b975996881e21af126` | 一致 |
| Python | 3.14.7 | 3.14.7 |
| `import blake3` | 必须失败 | `ModuleNotFoundError: No module named 'blake3'`（exit 1） |

命令与输出：

```
$ cd /Users/kk/code/peri-loom && git rev-parse --abbrev-ref HEAD && git rev-parse HEAD
feat/p0-post-ready-recovery
34f2c914657742a07a7b76680cdd99487ad98374
$ git status --short
?? docs/performance-review/2026-11-06-p0-recovery-verification/
$ git log --oneline -6
34f2c91 test(recovery)：按签名信封读取 launcher 停止记录
69c7677 fix(launcher)：post 恢复事实改由权威校验器快照生成
982916c docs(recovery)：更正 D3 的哈希算法为 blake3
896fbcf docs(recovery)：冻结本地 post-ready 恢复的六项范围裁决
0033e01 test(recovery)：补充只读不写、审计篡改与 attempt 生命周期测试
9631f6e feat(launcher)：实现 post-ready 恢复 attempt 协议与证据合并
$ python3 -c 'import blake3' ; echo "EXIT=$?"
ModuleNotFoundError: No module named 'blake3'
EXIT=1
$ sed -n '363,403p' spec/issues/2026-11-06-p0-local-post-ready-recovery-unreachable.md | shasum -a 256
76e660121cee6ed497113a1e6dc5321f3b4c86a911d7ad94f03e6c490446718f  -
$ shasum -a 256 spec/issues/2026-11-06-p0-local-post-ready-recovery-unreachable.md
c4faadb1c58c745b1c27928713b7e30ffb211b15806db1b975996881e21af126  spec/issues/...
```

### 二进制

```
$ cd prototypes/v1/platform && go build -o /private/tmp/peri-g2b-bin/peri-platform ./cmd/peri-platform
BUILD_OK
af73d7dd12e1b7bb10b0a21e258688a06c5af368bfc53009b9a9fabf5045a921  /private/tmp/peri-g2b-bin/peri-platform

$ cargo build --manifest-path prototypes/v1/Cargo.toml --bin peri-loom-v1
Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.08s
ed79fb85638318ae57eab79fc295a838154b29221e2716e9eee167b0dfe234e2  prototypes/v1/target/debug/peri-loom-v1
ed79fb85638318ae57eab79fc295a838154b29221e2716e9eee167b0dfe234e2  /private/tmp/peri-g2b-bin/peri-loom-v1
```

产物对应当前源码的依据：cargo 在干净工作树上以 0.08s 完成并通过 fingerprint（未重编译）＝产物与当前源码一致；`69c7677` 只改 `dev.py`、`34f2c91` 只改 `prototypes/v1/platform/tests/recovery-post-ready.py`，两者均不含 Rust 源码；最近触碰 Rust 的提交为 `b766523`/`481a6a8`（均早于构建）。

---

## 2. 方法

- 每个场景使用**全新、独立 private（0700）run 目录**：`/private/tmp/peri-g2b-runs/<scenario>-<n>`；端口严格在 23300–23319。
- 驱动脚本（自写）：`/private/tmp/peri-g2b/driver.py`；补充探针：`race-cas.py`、`negative-post-facts.py`。
- SQL 夹具冻结：`CREATE TABLE IF NOT EXISTS recovery_probe (id INTEGER PRIMARY KEY, body TEXT)` + `(1,'ack-before-crash')`、`(2,'second-row')`。
- **未读取** `launch.json` / `connection.json` 的内容；驱动只在进程内加载连接以完成 SQL（与仓库自带 `tests/recovery-post-ready.py` 同一做法），从不打印、不落盘、不进入证据。运行目录里的 `launch.json`/`connection.json` 只做存在性与权限检查。
- 权威 CLI 交叉核对只用仓库工具：`peri-loom-v1 authority-verify`、`peri-platform recovery-inspect`，且只对副本/不受锁目录运行。
- seal 观测：对 `backend/*.obj` 做信封扫描，仅用于**观测注入时点**；post 事实的判定只用 launcher 记录（由 `authority-verify` 生成）。seal 的 `sha256` 口径为 **payload 字节**（与 `SealFacts.sha256` 一致），另有信封文件 SHA-256 单独记录。

冻结卷数（逐条从判据表抄录）：N5=3（`:378`）、N12=2（`:385`）、N2=3、N4=3、N11=5。

### 被丢弃的注入样本（如实披露）

以下样本未计入矩阵（方法/时序不符合冻结注入点），其运行目录在建立"全部保留"纪律前已被删除，仅保留工具输出事实：

| 样本 | 原因 | 观测事实 |
|---|---|---|
| n2-1（第 1 次） | 用 `ps` 轮询 pid，延迟过大，杀掉时 authority 已 ready、platform 已启动 | launcher 失败信息为 `operation_incomplete`；启动 intent `ready=false`（丢弃） |
| n2-1（第 2 次） | 注入正确，但驱动的断言文本过窄（只认 "announced"） | 注入有效、拒绝有效（丢弃） |
| n12-1（第 1 次） | 直接 authority 命令把 STORE 参数误写为字面 `local`（应为 backend 路径） | `local object store local is unavailable`（丢弃） |
| n11-4/5（第 1 次） | 驱动缺少 `import shutil`，在首轮 clean stop 后中断 | 已 clean stop，未做重启（丢弃） |

这是本轮的流程偏差：应保留这些目录而未保留。所有计分卷均为全新目录、完整执行。

---

## 3. N5（3 卷）：接管后未 ready 时 SIGKILL

注入：`dev.py --recover` 启动 → 轮询 `attempt.json` 到 `phase=authority_starting` 且 authority 进程存在 → `SIGSTOP` launcher → 以 0.5 ms 轮询 seal etag 变化（接管完成）→ 立即 `SIGKILL` **Authority** → `SIGCONT` launcher → 失败路径记录 attempt-1 post → 重新 `--recover` 跑 attempt-2 → 观察 ready 并干净停止。

"未 ready"判定：attempt-1 的 `plan.json` 为 **pre-seal plan**（`seal_verified=null`）；final plan 只在 `ready()` 之前一步写出（`service_cli.rs: `server.write_recovery_plan()` → `ready()`），因此 `seal_verified!=true` 证明杀掉时未打印 ready；同时 attempt-1 `phase=failed`、`post.ready=false`。

| 卷 | 接管时点证据 | attempt-1 phase / exit | attempt-1 post.seal（owner / etag / sha256） | attempt-2 pre.seal 三项相等 | evidence 复用 | attempt-1 5 文件不可变 | 无 terminal（attempt-1 后） | attempt-2 结果 |
|---|---|---|---|---|---|---|---|---|
| n5-1 | plan.seal_verified=**null**（pre-plan）；post.seal 与 kill 时 live seal payload sha 相等 | failed / 1 | `795a3d…` / `431a6f…` / `fc8d32…` | ✅ etag/owner/sha256 全等 | 否（`a7f0e9…` vs `0d85f9…`） | ✅ | ✅ | recovery ready，干净停止 exit 0 |
| n5-2 | 同上 | failed / 1 | `97c7d5…` / `50c076…` / `3206c1…` | ✅ | 否 | ✅ | ✅ | ready，exit 0 |
| n5-3 | 同上 | failed / 1 | `d20ad9…` / `83bbda…` / `dfa4f8…` | ✅ | 否 | ✅ | ✅ | ready，exit 0 |

补充（更强）：attempt-2 的 `evidence.json.previous_authority` 与 attempt-1 `post.seal` 的 owner/etag **完全相等**（3/3 卷），attempt-2 `plan.seal_expectation` 也等于 attempt-1 post etag（3/3），即"新 attempt 读新 seal"；attempt-2 最终 `phase=stopped`、`result.outcome=clean`。

完整值：

- n5-1 post/attempt-2 pre：owner `795a3daee277974f677e7b34c2745cc6f523bc7b708c6ac84bb67374b42cf0dc`，etag `431a6f2a8e9ff1d88fe36c88a7194df54735b8954d2791263b7f82c550e97ae1`，sha256 `fc8d322aa1e4e08c875fa03153429400af234a10fecd8bdd7759ec41a327912d`（kill 时 seal 信封文件 sha256 `a3e74427…`，payload sha 与 post.sha256 相等）。
- n5-2：owner `97c7d5b343b11ee641da1a83f1f954801174528350cc6669415115ea469f745f`，etag `50c076898ba867818006ab23a111d50c6f9b9c773fe99c9556b093964d2ff6d5`，sha256 `3206c1555ae31ee560db2da4b50b6a06ebe4ec4edd5a5349ddc2ce264100738d`。
- n5-3：owner `d20ad9ea8a33b4da2c647843736c526a04502b1afedb034fd2abde6902aa0b74`，etag `83bbda540d0a0980ef8c091083873342732ee77162f88ee0df1d9a400980579d`，sha256 `dfa4f8c2cbd2e2b23df7e5a254e233979c245199ee332d2fbf22bfe24c5fb026`。

判定：**N5 PASS（3/3）**。证据：
`/private/tmp/peri-g2b-evidence/n5-{1,2,3}/`（`setup-crash.json`、`n5-attempt1.json`、`n5-attempt2.json`、`n5-assertions.json`）；运行目录 `/private/tmp/peri-g2b-runs/n5-{1,2,3}/`（attempt/plan/stop/seal/marker 全保留）。

> 观察（非缺陷）：attempt-1 的 `result.error` 含 `launcher cleanup failed: authority exited without a clean proof`。cleanup 仍先写了 unclean stop record，attempt-2 因此可被正常受理；post 事实由失败路径的 verifier 生成（`ready=false`）。

---

## 4. N12（2 卷）：旧 writer 被拒

场景：post-ready 崩溃 → `--recover` → recovery Authority ready 后执行三组探针。

### 4.1 逐卷表格

| 卷 | 旧 argv authority（state-dir flock） | 旧 etag evidence（隔离副本） | seal 未改写 | marker | 旧 epoch |
|---|---|---|---|---|---|
| n12-1 | exit **1**，`authority state directory already exclusively locked: lock acquisition failed because the operation would block` | 构造：attempt-1 evidence + **当前** `storage_digest`（`evidence_storage_digest_matches=true`）+ 旧 owner/etag（`c60b1d…/505c30…` vs live `2aefbc…/de3e55…`）；真实 Authority exit **1**，`authority seal owner/etag changed after the recovery evidence was produced`；plan=`start_restricted`、`seal_verified=null` | 副本 seal 文件 SHA-256 前后均 `67a5f691ffbfc1f6c72d16b692086fb8d9cad4782d2fe4bdcb5a084c304835d6` | 副本 marker 前后均 `dirty\n`；live marker 运行中 `dirty` | **UNVERIFIED** |
| n12-2 | exit **1**，同一条 flock 拒绝 | 旧 `6c11c8…/e4cd91…` vs live `7fee1c…/5c74ed…`；exit **1**，同一拒绝文本；plan 同上 | 副本 seal 前后均 `6d2340f25cc911dfbbd33db40459309deb2015aea917facce730e0db8e4aed78` | 副本 marker 前后均 `dirty\n`；live marker `dirty` | **UNVERIFIED** |

- 旧 argv 是**真实记录的 argv 形态**：`peri-loom-v1 authority <run>/backend 127.0.0.1:<topology 中的 authority 端口> <run>/authority`；端口取自 `topology.json`（非 `launch.json`）。state-dir flock 在打开 backend 之前（`service_cli.rs` 的 `LockedStateDir::acquire` 先于 `open_read_only_store`/`Seal::acquire`），因此该进程未触碰 store；实测 live seal 的 etag/sha256 均未变。
- 旧 etag 探针在**隔离副本**上运行（`/private/tmp/peri-g2b-copies/n12-{1,2}`），真实 `peri-loom-v1 authority` + 真实 store 副本；`authority-verify` 在副本上重新推导出的 `storage_digest` 被写入 evidence，确保只有 owner/etag 是"旧的"。
- 旧 epoch：无受支持注入手段（fencing 需要真实 worker 凭据；本轮**未读取/未复用** `authority-workers.json` 或任何 worker token），记为 **UNVERIFIED**，不声称通过。

### 4.2 字面 `Match(old_etag)` 条件写的定向证据

代码顺序（`prototypes/v1/src/authority_rpc/seal.rs`）：

- `:86-93`：先做 plan expectation 检查（`observation.owner == owner && observation.etag == etag`），不匹配即 `bail!("authority seal owner/etag changed after the recovery evidence was produced")`；
- `:114-119`：再执行字面条件写 `PutCondition::Match(previous.etag)`。

因此 **N12 的旧 etag E2E 只覆盖前者（expectation），不覆盖字面条件写分支**。为补足：

1. **并发接管竞态探针**（真实二进制，未改任何代码）：在一个 `clean=true` seal 的 store 副本上同时启动两个 Authority（独立 state-dir、独立端口），二者都会对同一 etag 执行 `Match(previous.etag)`。20 次中 **19 次**其中一个进程 exit 1、stderr 精确为 `object store precondition failed`（= `PreconditionFailed`），胜者持有新 dirty seal；1 次败者读到胜者的 dirty seal 被 "dirty backend authority seal" 拒绝。**20/20 次都恰好只有 1 个进程存活（ready 后持续运行）、恰好 1 个进程非零退出，0 次出现双存活**——即没有双接管。该路径在 ready 前的唯一 backend 写就是 seal 接管（`OwnershipAuthority::new` 只构造结构体、不写 store；marker 在各自 state-dir），故 `PreconditionFailed` 即字面条件写分支。判定"单接管"用的是**存活进程数**（每轮 1 alive + 1 exit 1）；早期脚本里基于 stderr 的 "ready" 计数是无效口径，未用于结论。
2. **既有单测**（运行结果）：`authority_rpc::seal::tests::rollback_requires_the_etag_of_the_record_this_authority_wrote` 覆盖**兄弟分支** `mark_dirty` 的 `Match(self.etag)` 失败（同一 CAS 机制）；`dirty_marker_with_clean_seal_takes_over_once_with_bound_evidence` 覆盖"同一 plan 的旧 etag 不能二次接管"，但它走的是 expectation 检查。

结论：**N12 E2E 未覆盖字面 `Match(old_etag)` 分支；该分支由并发接管探针直接命中 19/20**。仍需如实记一条**证据缺口**：仓库内没有单测在 seal 接管路径上并发改写 seal 来断言该分支失败（现有 seal 单测覆盖的是 `mark_dirty` 的 CAS 与 expectation 检查）。

判定：**N12 PARTIAL** —— 3 条并列不变式中 2 条 E2E PASS（旧 etag 被拒 + seal/marker 未变；旧 argv flock 失败），字面条件写由补充探针 PASS，**旧 epoch UNVERIFIED**。

证据：`/private/tmp/peri-g2b-evidence/n12-{1,2}/`（`n12-old-argv.json`、`n12-old-etag.json`、`n12-summary.json`、`n12-live-after.json`）；副本 `/private/tmp/peri-g2b-copies/n12-{1,2}/`；竞态 `/private/tmp/peri-g2b-cas-race/cas-race.json`。

---

## 5. 回归

### N2（3 卷）：pre-ready SIGKILL（fresh 无 staging）

注入：轮询签名 startup intent 的 `pids.authority`（0.2 ms），拿到 pid 后立即 `SIGKILL`（实测信号延迟 0.007–0.010 ms），保证 ready 未公布。

| 卷 | kill 时 intent | platform 操作 | recovery 结果 | attempt | seal/marker/业务字节 |
|---|---|---|---|---|---|
| n2-1 | `ready=false`，`services=["authority"]`，`starting=None` | 无 platform state（inspect exit 1，ops=None）⇒ not_announced | exit 1，`interrupted startup proof recovery refused: preserved startup snapshot is not recorded` | `phase=failed`，`readiness=not_announced`，`outcome=refused` | 全部不变（seal 不存在→不存在；marker `""`；backend 0 个对象） |
| n2-2 | 同上 | 同上 | 同上 | 同上 | 全部不变 |
| n2-3 | 同上 | 同上 | 同上 | 同上 | 全部不变（marker 不存在→不存在） |

不接管 seal：recovery 在 `recover_interrupted_startup` 即拒绝（无 preserved staging），从未启动 Authority；事后 seal 对象仍不存在，backend 对象数仍为 0。

"plan 记录失败步骤"：本轮 E2E 中 Authority 未启动，因此**没有 plan.json**；失败步骤记录在 `attempt.json`（`result.error` = 上述拒绝原因）。对应的 plan 决策由既存单测覆盖并运行通过：
`authority_rpc::recovery::tests::pre_ready_crash_is_owned_by_the_launcher_not_the_authority`（InterruptedStartup → `LauncherRollbackRequired`，`may_start=false`）与 `pre_ready_without_preserved_snapshot_requires_operator`（OperatorRequired），均 `ok`。

判定：**N2 PASS（3/3）**。证据：`/private/tmp/peri-g2b-evidence/n2-{1,2,3}/`。

### N4（3 卷）：recovery Authority 在写 dirty 前失败

注入：`--recover` 到 `phase=evidence_ready` 后 `SIGSTOP` launcher，把 `evidence.json.storage_digest` 首字符翻转（`bc09…→0c09…`、`b587…→0587…`、`3cdb…→0cdb…`），`SIGCONT`；真实 Authority 在 storage 复算阶段拒绝（早于 `into_startup` 写 dirty marker）。

| 卷 | 原/篡改 digest | plan decision | 失败步骤 | seal SHA-256 前后 | marker 前后 | attempt | launcher |
|---|---|---|---|---|---|---|---|
| n4-1 | `bc0917…` / `0c0917…` | `operator_required` | `storage_evidence_match=failed`（`authority storage facts do not match the recovery evidence`） | `a8c5667d…` / `a8c5667d…`（同） | `dirty\n` / `dirty\n`（sha 不变） | `phase=failed`，`outcome=failed` | exit 1 |
| n4-2 | `b587c7…` / `0587c7…` | 同上 | 同上 | `73bc0746…` / `73bc0746…` | 同上 | 同上 | exit 1 |
| n4-3 | `3cdbfc…` / `0cdbfc…` | 同上 | 同上 | `cc628516…` / `cc628516…` | 同上 | 同上 | exit 1 |

3/3 卷 `backend_unchanged=true`（对象哈希表前后相同）。注入副作用（如实记录）：`attempt.evidence_sha256` 绑定的是篡改前的 evidence 文件，故与该文件当前 SHA-256 不相等；这是注入本身造成，不是产品行为。

判定：**N4 PASS（3/3）**。证据：`/private/tmp/peri-g2b-evidence/n4-{1,2,3}/n4-result.json`。

### N11（5 卷）：clean restart 回归

| 卷 | 植入 attempt | 重启方式 | 两次 clean stop | 两行可读 | ready 服务 | terminal 重写 | restart-failure | 最终 stop | 末态 marker | planted 未改写 |
|---|---|---|---|---|---|---|---|---|---|---|
| n11-1 | 无 | 正常（无 `--recover`） | 0 / 0 | ✅ | `local-project`（非 recovery） | ✅ | 无 | `clean` | `clean` | — |
| n11-2 | 无 | 正常 | 0 / 0 | ✅ | 同上 | ✅ | 无 | `clean` | `clean` | — |
| n11-3 | 无 | 正常 | 0 / 0 | ✅ | 同上 | ✅ | 无 | `clean` | `clean` | — |
| n11-4 | **是**（真实 `attempt-0001/0002` 副本，来自 n5-1） | 正常 | 0 / 0 | ✅ | 同上 | ✅ | 无 | `clean` | `clean` | ✅ |
| n11-5 | **是**（同上） | 正常 | 0 / 0 | ✅ | 同上 | ✅ | 无 | `clean` | `clean` | ✅ |

说明：n11-4/5 直接检验"新 attempt 文件不阻塞 clean gate"——把真实恢复 attempt 目录（含 attempt.json/plan.json/evidence.json）复制进一个干净卷的 `recovery/` 后再正常重启；重启不进入恢复路径、不改写这些文件，正常 ready 并写出新的 clean terminal。

判定：**N11 PASS（5/5）**。证据：`/private/tmp/peri-g2b-evidence/n11-{1..5}/n11-result.json`。

---

## 6. 修复是否弱化 fail-closed

| 检查 | 结果 |
|---|---|
| post 事实来源 | 只来自 `authority-verify` 报告（`verified_post_facts`），不再有 `post_seal_facts`/`post_root_facts`（已删除）；`grep` 仅剩 `verified_post_facts` 的三处调用（ready/clean-stop/failure） |
| 是否校验 verifier 报告自身绑定 | 是：`report_digest_valid(report,"storage_digest")`；seal 的 owner/etag/sha256 必须与 live 信封解码出的记录和 payload sha 完全相等 |
| live 绑定 | 是：快照（hardlink/复制）先验证，随后把 live 上 seal+全部 root 对象的 SHA-256 与快照比对，任何变化即 `authority backend changed during post-recovery verification` |
| ready 路径失败 | `complete_recovery_authority_ready` 直接抛错 → recovery 启动失败（不会以空 post 继续） |
| 失败路径失败 | `fail_recovery_attempt` 捕获后**保持 post 缺失**，attempt 仍为 failed（不编造事实） |
| 负向测试（本轮） | 在 scratch 卷 `n5-negative`：接管完成并 SIGKILL authority 后、launcher 恢复前篡改一个 backend 对象；结果 launcher exit **1**、attempt `phase=failed`、**`post=null`**、无 post seal。篡改 store 上 `authority-verify` 也以 `scan_objects: local object checksum mismatch`、`storage_digest=null` 拒绝 |

未发现"未校验扫描结果被当作 post 事实""live 绑定缺失""失败路径不再拒绝"。

---

## 7. 复算命令

```bash
# 前置
cd /Users/kk/code/peri-loom && git rev-parse HEAD && git status --short
sed -n '363,403p' spec/issues/2026-11-06-p0-local-post-ready-recovery-unreachable.md | shasum -a 256
shasum -a 256 spec/issues/2026-11-06-p0-local-post-ready-recovery-unreachable.md
python3 -c 'import blake3'

# N5（每卷；端口 23301-23303）
python3 /private/tmp/peri-g2b/driver.py n5 n5-<n> /private/tmp/peri-g2b-runs/n5-<n> 127.0.0.1:2330<n>
# 断言：attempt-1 phase=failed、post.ready=false、plan.seal_verified=null、
#      attempt-2 pre.seal(owner/etag/sha256)==attempt-1 post.seal、
#      evidence SHA 不同、attempt-1 5 文件哈希不变、attempt-1 后无 launcher-terminal.json

# N12（端口 23304-23305）
python3 /private/tmp/peri-g2b/driver.py n12 n12-<n> /private/tmp/peri-g2b-runs/n12-<n> 127.0.0.1:2330<n>
python3 /private/tmp/peri-g2b/race-cas.py 20        # 字面 Match(old_etag) 并发探针

# N2 / N4 / N11（端口 23306-23316）
python3 /private/tmp/peri-g2b/driver.py n2  n2-<n>  /private/tmp/peri-g2b-runs/n2-<n>  127.0.0.1:2330<n>
python3 /private/tmp/peri-g2b/driver.py n4  n4-<n>  /private/tmp/peri-g2b-runs/n4-<n>  127.0.0.1:2330<n>
python3 /private/tmp/peri-g2b/driver.py n11 n11-<n> /private/tmp/peri-g2b-runs/n11-<n> 127.0.0.1:2331<n>
python3 /private/tmp/peri-g2b/driver.py n11-plant n11-<n> /private/tmp/peri-g2b-runs/n11-<n> 127.0.0.1:2331<n>

# 负向（fail-closed）
python3 /private/tmp/peri-g2b/negative-post-facts.py

# Rust 定向单测
cd prototypes/v1
cargo test --lib --locked authority_rpc::seal
cargo test --lib --locked pre_ready_crash_is_owned_by_the_launcher_not_the_authority
cargo test --lib --locked pre_ready_without_preserved_snapshot_requires_operator
cargo test --lib --locked dirty_marker_with_clean_seal_takes_over_once_with_bound_evidence
cargo test --lib --locked local_binding_rejects_wrong_epoch_namespace_and_stale_wal
```

Rust 单测结果（全部 `ok`）：`authority_rpc::seal` 4 passed / 0 failed；其余 4 个定向用例各 1 passed / 0 failed。`local_binding_rejects_wrong_epoch_namespace_and_stale_wal` 覆盖"storage 层以 identity 拒绝错误 epoch 的绑定/WAL"，是 **unit 级**证据，不能替代 N12 的 E2E 旧 epoch 写入。

---

## 8. 未验证项与残留风险

1. **N12「storage 拒绝旧 epoch」= UNVERIFIED**：没有受支持的注入手段（需真实 worker fencing 凭据；本轮未读取/未复用）。unit 级 epoch 拒绝测试通过，但不等价于 E2E 旧 epoch 写被 storage 拒绝。
2. **字面 `Match(old_etag)` 分支**：N12 E2E 未覆盖（被前置 expectation 检查拦下）；由**真实二进制并发接管**探针 19/20 命中，但**仓库缺少覆盖该分支失败的单测**（现有 seal 单测覆盖 `mark_dirty` 的 CAS 与 expectation 检查）。
3. N2 的 E2E 没有 plan.json（Authority 未启动），失败步骤落在 `attempt.json`；plan 决策只由既存单测覆盖。
4. N4 的 evidence 篡改是运行时注入；`attempt.evidence_sha256` 因此不再绑定被篡改文件（注入副作用，已记录）。
5. N11-4/5 的 attempt 目录是从 n5-1 复制的真实副本（不是该卷自身历史）；仅用于检验"attempt 文件不阻塞 clean gate"。
6. 所有场景都是"真实 dev.py + 真实 Authority + 真实平台"，但 N12 的旧 etag 与 N4 使用**隔离副本**（按判据/方法要求）；没有对 live 卷做破坏性写入。
7. 未做真实掉电/机器崩溃（N5 用 SIGKILL Authority），与既有 R37/R71 的边界一致。
8. Rust 单测全部为 `--lib` 定向子集（未跑全量 `cargo test`）；未跑 Go 全量测试（本轮不以代码变更为对象，且仓库禁止我修改/新增测试）。
9. 流程偏差：4 个被丢弃的注入样本目录未按"全部保留"纪律保留（见 §2 表），关键事实来自当时的工具输出。

---

## 9. 仓库状态

验证结束时：

```
$ git status --short
?? docs/performance-review/2026-11-06-p0-recovery-verification/
$ git diff --stat
（空）
```

未 commit / push / merge / tag / reset / clean / stash；未修改任何生产代码或测试代码；未安装 Python 包；未读取 `launch.json`/`connection.json` 内容。所有自有目录保留在 `/private/tmp/peri-g2b-*`。

---

## 10. 判决

- N5：**PASS**（3/3 卷，全部冻结不变式成立，且 attempt-2 evidence 的 previous_authority 也等于 attempt-1 post seal）。
- N12：**PARTIAL**（旧 etag 被拒 + seal/marker 未变 PASS ×2 卷；旧 argv flock PASS ×2 卷；字面条件写由补充并发探针 PASS；旧 epoch **UNVERIFIED**；缺覆盖该分支的单测）。
- N2：**PASS**（3/3）；N4：**PASS**（3/3）；N11：**PASS**（5/5）。
- 修复质量：post 事实由权威校验器快照生成并做 live 绑定；负向测试证明篡改后不编造 post 事实。未发现 fail-closed 弱化。

VERDICT: PARTIAL
