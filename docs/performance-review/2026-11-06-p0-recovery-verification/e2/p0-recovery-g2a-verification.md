# P0 本地 post-ready 恢复：N1（5 卷）与 N6（3 卷）独立验证报告

- 验证者：独立实例（g2a），无历史上下文
- 日期：2026-11-06
- 仓库：`/Users/kk/code/peri-loom`
- 分支：`feat/p0-post-ready-recovery`
- HEAD：`34f2c914657742a07a7b76680cdd99487ad98374`
- 被验证风险：`dev.py` 的 `post_seal_facts()` 依赖 `local_object_any_etag()` 的 `reliable=True`，
  而本机 Python 3.14.7 无 `blake3`，旧路径在恢复 Authority 接管 seal 后固定抛
  `project stopped: authority seal is unavailable after takeover`，导致 N1 的 post 断言与 N6 的后续链路不可达。
  修复提交：`69c7677`（`dev.py` +136/−66）与 `34f2c91`（N1 驱动改读签名信封）。

**最终结论：N1 五卷、N6 三卷全部通过冻结判据；VERDICT: PASS。**
未验证项与残留风险见第 9 节。

---

## 1. 前置检查（命令与原始输出）

### 1.1 分支、HEAD、工作区

```console
$ cd /Users/kk/code/peri-loom && pwd && git rev-parse --abbrev-ref HEAD && git rev-parse HEAD
/Users/kk/code/peri-loom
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
```

HEAD 与期望一致；`69c7677`、`34f2c91` 均在提交链上。工作区除任务说明允许的未跟踪 docs 目录外为空。

### 1.2 判据未被事后修改

```console
$ sed -n '363,403p' spec/issues/2026-11-06-p0-local-post-ready-recovery-unreachable.md | shasum -a 256
76e660121cee6ed497113a1e6dc5321f3b4c86a911d7ad94f03e6c490446718f  -

$ shasum -a 256 spec/issues/2026-11-06-p0-local-post-ready-recovery-unreachable.md
c4faadb1c58c745b1c27928713b7e30ffb211b15806db1b975996881e21af126  spec/issues/2026-11-06-p0-local-post-ready-recovery-unreachable.md
```

判据节哈希与整文件哈希均与期望完全一致（整文件 734 行）。

### 1.3 `blake3` 缺失（本次要验证的环境）

```console
$ python3 -V
Python 3.14.7

$ python3 -c 'import blake3'; echo "exit=$?"
Traceback (most recent call last):
  File "<string>", line 1, in <module>
ModuleNotFoundError: No module named 'blake3'
exit=1
```

验证期间**未安装任何 Python 包**、未 vendoring、未改 `sys.path`。

### 1.4 二进制构建与 SHA-256

Go 平台（在 HEAD 工作区直接构建，构建时 `git status` 干净）：

```console
$ cd prototypes/v1/platform && go build -o /private/tmp/peri-g2a-bin/peri-platform ./cmd/peri-platform
（成功，无输出）

$ shasum -a 256 /private/tmp/peri-g2a-bin/peri-platform
af73d7dd12e1b7bb10b0a21e258688a06c5af368bfc53009b9a9fabf5045a921
```

Rust worker/authority：

```console
$ cargo build --manifest-path prototypes/v1/Cargo.toml --bin peri-loom-v1
    Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.08s
    Fresh peri-loom-v1 v1.2.8 (/Users/kk/code/peri-loom/prototypes/v1)

$ shasum -a 256 prototypes/v1/target/debug/peri-loom-v1
ed79fb85638318ae57eab79fc295a838154b29221e2716e9eee167b0dfe234e2
```

- **未重新编译**（cargo 判定 `Fresh`，0.08s 空转）。
- 产物路径：`prototypes/v1/target/debug/peri-loom-v1`，mtime `2026-11-06 18:43:45`。
- 对应当前源码的依据：`cargo build` 的 fingerprint 判定为 Fresh；所有相关源码 mtime
  （`service_cli.rs` 18:43:37、`recovery.rs` 18:37:36、`storage_verify.rs` 18:32:53、`seal.rs` 18:23:34）
  均不晚于产物；最后一个触及 `prototypes/v1/src`/`Cargo.toml` 的提交
  `b766523b65226b1d821dadf876f6126e738a43cc`（`2026-11-06T18:44:02+08:00`）是 HEAD 的祖先；
  `git status` 在该路径无改动。
- 每条场景证据 JSON 都记录了当次使用的 rust/platform 路径与 SHA-256（均为上值），见第 5、6 节。

### 1.5 环境与端口事实

- 全部 run-dir 位于 `/private/tmp/peri-g2a-*`，权限 `0700`（`dev.py` 要求私有无符号链接；
  `/tmp` 是软链，故一律用 `/private/tmp`），每卷全新、独立 `--run-dir`、独立 scratch。
- 网关 `--listen` 只使用 **23200–23219**：v0=23200、N1 校准=23201、N1 正式=23202–23206、
  N6 校准=23210、N6 正式=23211–23213。
  `dev.py` 内部 Authority/Broker/Worker 端口由 `free_address()` 绑定 0 号端口由内核分配
  （macOS ephemeral 范围 49152–65535），不是我可选端口；这是 launcher 的既有行为。
- 未读取/打印 `launch.json`、`connection.json` 的内容；场景驱动在进程内读取 connection.json
  仅用于发 HTTP（与仓库驱动相同），从未落盘或输出凭据。
- 未覆盖、未修改、未读取 `/private/tmp/peri-w1g1-*`、`/private/tmp/peri-w1e1-*`、
  `/private/tmp/peri-w1e2-*`（其 mtime 分别为 19:17、19:06、19:05，早于本会话创建的 19:25）。
- 未执行任何 git 写操作；验证结束时 `git status --short` 仍只有未跟踪 docs 目录。

---

## 2. 修复审阅与本次验证的针对性

`69c7677` 的核心变化：

1. 新增 `Project.verified_post_facts()`：把 `backend/*.obj` 硬链接（失败则复制）到私有 scratch，
   以 `peri-loom-v1 authority-verify --store <snapshot> --state-dir <scratch>` 读取
   `seal{owner,etag,sha256}` 与 `root{revision,checksum}`；随后校验
   `report.storage_digest` 自绑定、seal 字段为 64-hex、verifier 的 seal 与现场信封逐字段一致，
   最后对 live `backend` 的 seal/root 文件重算 SHA-256 与快照绑定值比对，变更即拒绝。
2. `complete_recovery_authority_ready()` 与失败路径都改用该函数；删除了 `post_seal_facts`/
   `post_root_facts` 与 50ms 轮询。

针对本次风险，验证必须回答两件事：

- **修复是否真的生效**：在 `blake3` 缺失的环境下，旧路径必然抛
  `authority seal is unavailable after takeover`；本次 8 条恢复卷（N1×5 + N6×3）都没有出现该错误，
  且 attempt 在 **ready 阶段**就写入了 `post.seal`/`post.root`（见 `attempt1_ready` 证据），
  这与旧路径的行为互斥。
- **修复是否弱化了 fail-closed**：代码审阅确认（a）verifier 报告必须自绑定 `storage_digest`；
  （b）seal owner/etag/sha256 必须与现场信封一致；（c）seal 与所有 root 对象在验证后必须与快照
  逐字节一致，否则拒绝；（d）seal 缺失/重复、后端在验证期间变化、非 local 后端、pack 布局
  全部抛错；（e）失败路径在拿不到 verifier 事实时**不编造** post，attempt 保持 failed。
  运行时的正向证据是：所有卷的 `attempt.post.seal` 与恢复 ready 时我独立读取的 live seal
  以及独立 verifier 报告完全一致（第 5 节 `seal.post_root_ready_verify`、第 6 节同项）。

---

## 3. 验证方法

### 3.1 场景驱动

- 仓库自带 N1 驱动：`prototypes/v1/platform/tests/recovery-post-ready.py`。先用**未修改**的它跑了一卷
  smoke（`/private/tmp/peri-g2a-n1-v0`，4.16s，PASS），确认修复在原始驱动上生效。
- 为独立复核“崩溃前 live seal”“恢复 ready 时 live seal”“authority.lock 变化来源”等断言，
  我在 `/private/tmp/peri-g2a-tools/g2a_driver.py` 中写了自己的观测驱动：**场景步骤（DDL、两行、
  等待 5 个操作 terminal、SIGKILL Authority、`dev.py --recover`、干净停止、正常重启读回）逐字复用
  仓库驱动的函数**（`importlib` 加载仓库驱动并调用 `Launcher`/`write_probe`/`read_probe`/
  `wait_for_terminal_operations`/`kill_authority`），只增加只读观测：
  - 在 SIGKILL **前**读取 live seal（backend 中 `authority-control/single-authority-seal` 信封）；
  - 在恢复 ready 时读取 live seal，并做 backend/authority 的硬链接/复制快照；
  - 对快照运行 `authority-verify` 与 `recovery-inspect`；
  - 用纯 Python 沿 `root → branches.main.wal → authority/blobs/<blob>` 解码 WAL 索引，
    独立复算 `commit.lsn` / `commit.position.frame_count`；
  - 在 kill 后、恢复 ready、干净停止、正常重启各阶段记录 `authority/authority.lock` 字节。
- 仓库驱动本身也检查 `attempt.plan_sha256/evidence_sha256` 与 `launcher-stop.json` 签名；
  我的证据额外绑定 `attempt.result.terminal_sha256/stop_sha256`（在恢复停止瞬间取哈希）。

### 3.2 交叉核对工具（只对副本运行）

```console
# 崩溃态（kill + 初次 launcher 清理之后）快照上的独立校验
peri-loom-v1 authority-verify --store <work>/crash/backend --state-dir <work>/crash/authority --out <work>/crash-verify.json
peri-platform recovery-inspect --state-dir <work>/crash/platform --out <work>/crash-inspect.json

# 恢复 ready 时（Authority 存活，state-dir 副本带 dirty lock）快照上的独立校验
peri-loom-v1 authority-verify --store <work>/ready/backend --state-dir <work>/ready/authority --out <work>/ready-verify.json

# 恢复干净停止后的独立校验
peri-loom-v1 authority-verify --store <work>/post-recovery/backend --state-dir <work>/post-recovery/authority --out <work>/post-recovery-verify.json
peri-platform recovery-inspect --state-dir <work>/post-recovery/platform --out <work>/post-recovery-inspect.json
```

`authority-verify` 需要独占 state-dir 锁，因此从不指向 live 原件；它运行在我复制的
`crash/authority`、`ready/authority`（含 `authority.lock` 的 dirty 副本）与 `post-recovery/authority` 上。
工具退出码与报告在本报告第 5 节逐卷列出。

---

## 4. N1：post-ready 写入两行后 SIGKILL Authority（冻结要求 5 卷）

判据：`spec/issues/2026-11-06-p0-local-post-ready-recovery-unreachable.md:374`（表格行）与 `:387-402`（精确断言）。
**实际样本量：5 个全新卷**（未缩减）。

每卷命令形态（仅 run-dir/port/scratch/output 不同）：

```console
$ python3 /private/tmp/peri-g2a-tools/g2a_driver.py n1 \
    --run-dir /private/tmp/peri-g2a-n1-<n> \
    --rust /Users/kk/code/peri-loom/prototypes/v1/target/debug/peri-loom-v1 \
    --platform /private/tmp/peri-g2a-bin/peri-platform \
    --listen 127.0.0.1:<port> --scratch /private/tmp/peri-g2a-scratch/<n> \
    --work /private/tmp/peri-g2a-evidence/n1-<n> \
    --output /private/tmp/peri-g2a-evidence/n1-<n>.json
{"mode": "n1", "checks": 57, "failed": []}   # n=1..5 全部
```

### 4.1 逐卷表

| 卷 | run-dir / 端口 | kill 证据 | attempt-1（ready 阶段） | attempt-1（最终） | `plan.json` 四字段 |
|---|---|---|---|---|---|
| N1-1 | `/private/tmp/peri-g2a-n1-1` / 23202 | pid 88790；launcher exit 1；stderr `a control-plane service stopped; ... launcher cleanup failed: authority exited without a clean proof` | phase `authority_ready`，post.seal=`ef357f86…72088bd1`（ready 时已存在） | phase `stopped`，result `clean` | `start_restricted` / `post_ready_crash` / `never` / `true` |
| N1-2 | `/private/tmp/peri-g2a-n1-2` / 23203 | pid 88851；launcher exit 1；同上 | phase `authority_ready`，post.seal=`4412e9e8…1112ce47` | phase `stopped`，result `clean` | 同上 |
| N1-3 | `/private/tmp/peri-g2a-n1-3` / 23204 | pid 88877；launcher exit 1；同上 | phase `authority_ready`，post.seal=`2b97c923…9a273f68` | phase `stopped`，result `clean` | 同上 |
| N1-4 | `/private/tmp/peri-g2a-n1-4` / 23205 | pid 88908；launcher exit 1；同上 | phase `authority_ready`，post.seal=`dddc5b47…a4b9ce84` | phase `stopped`，result `clean` | 同上 |
| N1-5 | `/private/tmp/peri-g2a-n1-5` / 23206 | pid 88984；launcher exit 1；同上 | phase `authority_ready`，post.seal=`367f855b…977e74ac` | phase `stopped`，result `clean` | 同上 |

| 卷 | pre.seal.etag == 崩溃前 live seal（kill 前读取） | post.seal.etag ≠ pre 且 == 恢复 ready 时 live seal | storage_digest（pre == evidence == storage == 独立 verify） |
|---|---|---|---|
| N1-1 | `6aef7409…ff5ed719`（kill 前、kill 后、attempt.pre 三者 owner/etag/sha256 完全相等） | `ef357f86…72088bd1`（与 ready 时 live seal 的 owner/etag/sha256 完全相等） | `5fd521724034dc7caf3e756f00a934b2ee1576798b315e533bf68b52677a5b01` |
| N1-2 | `e639bb59…abf2f674`（三处相等） | `4412e9e8…1112ce47`（三处相等） | `b1953f417029b6e44b62926a330881d766f8e23c91653a5315627c3f7cabe47a` |
| N1-3 | `e1239869…fee9b6a7`（三处相等） | `2b97c923…9a273f68`（三处相等） | `d8d3cbcd3f42b9ff52ffe874c44f326c5d03a0934b971b0ff7da9e1d04b30c32` |
| N1-4 | `b602910c…107138e7`（三处相等） | `dddc5b47…a4b9ce84`（三处相等） | `6028fc25865dfbfe0880c541461b283423738f7211a00e41e9e418b921775fc2` |
| N1-5 | `e3ecfd76…12755b84`（三处相等） | `367f855b…977e74ac`（三处相等） | `ac926caea0239cfc36ce5fe7d5a0b63b6c24c8597ce66c65a799de00dd93d7b1` |

| 卷 | WAL：storage.json `commit_lsn/frame_count` | **独立 index 解码**（root→branch→blob）`commit.lsn/frame_count` | `storage.wal.index_checksum` == root 中 `wal` entry hash | operations known/unknown（attempt 与恢复后 view） | audit（crash → 恢复后） | `authority.lock` 变化 | 恢复后读回 |
|---|---|---|---|---|---|---|---|
| N1-1 | 4 / 4 | **4 / 4**（entry_count 4，last_lsn 4，index sha256 `a25f4d0c…`） | 相等 | 5 / `[]`；恢复后仍是 5 / `[]`，`terminal_sha256` 相同 | head `88cf2693…`/15 条 → `79b8a5f6…`/17 条，两次 `verified=true` | ready 前 dirty → crash dirty → recovery ready dirty → **干净停止后 clean** → 正常启动 dirty → 正常停止 clean | `[[1,"ack-before-crash"],[2,"second-row"]]` |
| N1-2 | 4 / 4 | **4 / 4**（entry_count 4） | 相等 | 5 / `[]`；同上 | 15 → 17 条，`verified=true` 两次 | 同上 | 同上 |
| N1-3 | 4 / 4 | **4 / 4**（entry_count 4） | 相等 | 5 / `[]`；同上 | 15 → 17 条，`verified=true` 两次 | 同上 | 同上 |
| N1-4 | 4 / 4 | **4 / 4**（entry_count 4） | 相等 | 5 / `[]`；同上 | 15 → 17 条，`verified=true` 两次 | 同上 | 同上 |
| N1-5 | 4 / 4 | **4 / 4**（entry_count 4） | 相等 | 5 / `[]`；同上 | 15 → 17 条，`verified=true` 两次 | 同上 | 同上 |

说明：每卷的 WAL 数值都是在**该卷自己的** backend 上由 `wal_index_facts()` 沿
`<tenant>/<database>/authority/root` 的解码信封 → `branches.main.wal`（ObjectEntry）
→ `<prefix>/authority/blobs/<blob>` 读出的索引 JSON 得到的，不是沿用历史数字；
五卷恰好都为 4/4 是确定性 fixture 的结果，但每卷的 `index_checksum` 互不相同
（`a25f4d0c…`、`2eec0b8b…`、`6e985fa5…`、`41935237…`、`9846682a…`），说明确实是逐卷读取。

补充核对（五卷全部成立）：

- 崩溃快照上的独立 `authority-verify` 报告与 attempt 的 `storage.json` **整个字典逐字段相等**
  （包括 `root`、`seal`、`manifest`、`wal`、`counts`、`storage_digest`、`failure:null`）。
- 崩溃快照上的独立 `recovery-inspect` 报告与 attempt 的 `platform.json` **整个字典逐字段相等**。
- `plan.seal_expectation == attempt.pre.seal`（owner/etag）。
- `attempt.pre.stop_record_archive_sha256` == `launcher-stop.pre-recovery.json` 的 SHA-256。
- `attempt.evidence_sha256` / `attempt.plan_sha256` 分别绑定 `evidence.json` / 最终 `plan.json`；
  `attempt.result.terminal_sha256` / `stop_sha256` 绑定恢复停止瞬间的文件。
- plan 中 `storage_evidence`、`old_authority_term`、`old_process_stopped`、`operations_reconciled`、
  `audit_reconciled` 步骤均为 `passed`。
- 恢复干净停止的签名记录：`outcome=clean`、authority stage `joined=true`、`exit_code=0`、`ack=true`。

### 4.2 N1 逐条断言判定

| 冻结断言 | 判定 | 证据 |
|---|---|---|
| `plan.decision == start_restricted` | PASS（5/5） | `n1-*.json` → `attempt1.plan.decision` |
| `plan.path == post_ready_crash` | PASS（5/5） | 同上 `plan.path` |
| `plan.replay_policy == never` | PASS（5/5） | 同上 |
| `plan.seal_verified == true` | PASS（5/5） | 同上；且 `decision_detail.decision` 一致 |
| `storage.wal.commit_lsn == WAL index commit lsn` | PASS（5/5） | 逐卷独立 index 解码，见 4.1 |
| `storage.wal.frame_count == index commit.position.frame_count` | PASS（5/5） | 同上 |
| Authority 重推导 `storage_digest` 与 evidence 相等 | PASS（5/5） | attempt.pre == evidence == storage.json == 独立 verify；plan 的 `storage_evidence=passed` |
| `operations.known` 等于场景内全部操作、`unknown == []` | PASS（5/5） | 5/5/0，known 与 pre 相等，unknown `[]` |
| `terminal_sha256` 与恢复后 operation view 重算一致 | PASS（5/5） | 崩溃快照与恢复后快照的 `operations.terminal_sha256` 逐卷相同；恢复后仍 5/5/0 |
| `attempt.pre.seal.etag` 等于崩溃前 live seal etag | PASS（5/5） | kill 前读取的 live seal == kill 后 == attempt.pre（owner/etag/sha256） |
| `attempt.post.seal.etag` 与之不同且等于恢复后 live seal | PASS（5/5） | ready 时读取的 live seal == attempt.post.seal（owner/etag/sha256），且独立 verifier 报告一致 |
| 干净停止 + 正常启动后精确读回两行 | PASS（5/5） | `[[1,"ack-before-crash"],[2,"second-row"]]` |
| 审计链连续、head 匹配 tail | PASS（5/5） | 崩溃态与恢复后 `recovery-inspect` 均 `verified=true`；恢复只追加 2 条（15→17） |
| `launcher-stop.json` authority stage `joined=true` | PASS（5/5） | 签名记录，`exit_code=0`、`ack=true` |
| `authority.lock` dirty→clean 只能由真实干净停止产生 | PASS（5/5） | 见 4.1 的 lock 时间线；clean 只出现在恢复干净停止与正常干净停止之后 |

**N1 判定：PASS（5/5 卷，57 项/卷全部通过）。**

补充：仓库自带驱动（未修改）在 `/private/tmp/peri-g2a-n1-v0` 上也通过（`attempt-0001` phase `stopped`、
result `clean`，plan 四字段正确，pre/post seal 分别为 `fd13b920…`/`8726690c…`，读回两行）。

---

## 5. N6：recovery ready 后 SIGKILL Authority（受限窗口，冻结要求 3 卷）

判据：`spec/issues/2026-11-06-p0-local-post-ready-recovery-unreachable.md:379`。
**实际样本量：3 个全新卷**（未缩减）。

每卷流程：按 N1 造 post-ready 崩溃卷 → 启动 `--recover`（attempt-0001）→ 等到 launcher 打印
`{"ready": true, "service": "recovery"}` → 对 **recovery Authority 进程**（不是 launcher）SIGKILL →
等 launcher 失败退出 → 启动新 `--recover`（attempt-0002）→ 检查其读到的 seal 与结果。

### 5.1 kill 时点证据（逐卷）

| 卷 | ready 已打印 | 被杀进程 pid / argv | kill 前存活 | kill 后 | launcher 结果 | 失败 stop 记录（authority stage） |
|---|---|---|---|---|---|---|
| N6-1（校准卷） | 是 | 89153（`--recovery-evidence …/attempt-0001/evidence.json`） | 是 | 已消失 | exit 1，stderr `a control-plane service stopped; ...` | 未捕获（校准轮驱动在收集阶段报错），但 attempt-0002 的 `pre.authority.pid=89153` 反证 |
| N6-2 | 是 | 89367；`ps -ww` argv 与 `launcher-startup-attempt.json.commands.authority` **逐项一致** | 是 | `alive_after_join=false` | exit 1，同 stderr | `outcome=unclean`，authority `exit_code=-9`、`joined=true`、`ack=false` |
| N6-3 | 是 | 89593；argv 一致 | 是 | `alive_after_join=false` | exit 1，同 stderr | `outcome=unclean`，authority `-9`、`joined=true`、`ack=false` |
| N6-4 | 是 | 89631；argv 一致 | 是 | `alive_after_join=false` | exit 1，同 stderr | `outcome=unclean`，authority `-9`、`joined=true`、`ack=false` |

被杀的确实是恢复 Authority：`attempt-0001.post.authority_pid` == 上述 pid == 失败 stop 记录中
authority stage 的 pid == 新 attempt 的 `pre.authority.pid` / `evidence.local_process.pid`。

### 5.2 新 attempt 读取“当前 seal”的比对（逐卷）

| 卷 | attempt-1 失败后 live seal（kill 后） | attempt-2 `pre.seal`（owner/etag/sha256） | attempt-2 evidence `previous_authority` | 与 live seal 相等 |
|---|---|---|---|---|
| N6-2 | `d2dbf9a0…b08aed8d`（dirty） | `d2dbf9a0…b08aed8d`（同 owner `b372eedf…`、同 sha256 `9045a0e2…`） | 同上 | 是（etag/owner/sha256 三者） |
| N6-3 | `e6bf7b3d…f7f43bf1`（dirty） | `e6bf7b3d…f7f43bf1`（owner `bebc3d51…`） | 同上 | 是 |
| N6-4 | `9c77df7f…6a5fd489`（dirty） | `9c77df7f…6a5fd489`（owner `6bab8fd9…`） | 同上 | 是 |

此外，attempt-2 的 `evidence.local_process.pid` == 被 SIGKILL 的 recovery Authority pid，
`joined=true`，`argv_sha256` == 失败 stop 记录中 authority stage 的 `argv_sha256`；
evidence 不是 attempt-1 的复制（`previous_authority` 与 `local_process` 都已更新）。

### 5.3 新 attempt 的结果与后续（逐卷）

| 卷 | attempt-2 phase / result | attempt-2 plan | attempt-2 接管后 post.seal | 干净停止 | 正常重启读回 |
|---|---|---|---|---|---|
| N6-2 | `stopped` / `clean` | `start_restricted` / `post_ready_crash` / `never` / `true` | `1c62763d…c2287a7c`（与 ready 时 live seal 及独立 verify 一致） | `outcome=clean`、authority `joined=true` | `[[1,"ack-before-crash"],[2,"second-row"]]` |
| N6-3 | `stopped` / `clean` | 同上 | `75ca7519…a5c0c180` | `clean`、`joined=true` | 同上 |
| N6-4 | `stopped` / `clean` | 同上 | `2989292a…73c174ad` | `clean`、`joined=true` | 同上 |

即三卷都满足“新 attempt 读当前 seal，**成功**”，没有静默重试、没有伪造。

### 5.4 平台 state / audit 的 pre/post 摘要（逐卷）

| 卷 | state：崩溃态（pre） | state：attempt-1 恢复平台停止后（post） | audit：pre → post | operations：pre → post | quarantine 标记 |
|---|---|---|---|---|---|
| N6-2 | rev 11、floor 11、`operations_checkpoint=11`、checksum `db3abe0f…` | rev 13、floor 13、`operations_checkpoint=13`、checksum `05646d5d…` | head `4cab6acc…` / 15 条 / verified → `cfacffaf…` / 17 条 / verified | known 5、unknown `[]`、terminal `c41bb048…` → 完全一致 | 无 |
| N6-3 | rev 11、floor 11、ckpt 11 | rev 13、floor 13、ckpt 13 | 15 条 → 17 条，两次 verified | known 5、unknown `[]`、terminal `566fd552…` → 一致 | 无 |
| N6-4 | rev 11、floor 11、ckpt 11 | rev 13、floor 13、ckpt 13 | 15 条 → 17 条，两次 verified | known 5、unknown `[]`、terminal `2475008f…` → 一致 | 无 |

- 发生了 checkpoint（state revision/floor/operations_checkpoint 11→13），没有 quarantine 文件；
  摘要已按判据记录。
- “不自动改判 unknown”：三卷 pre/post 的 `unknown` 都是 `[]`，且 **整组 terminal 记录的
  `terminal_sha256` 逐卷完全不变**，说明恢复没有改写任何操作记录。场景本身不含 unknown 操作，
  非空 unknown 的“保持 pending”分支未被本场景直接触发（见第 9 节）。

**N6 判定：PASS（3/3 卷，34 项/卷全部通过）。**

---

## 6. 检查项汇总

- N1：每卷 57 项检查，5 卷全部 `failed: []`。检查名与结果见
  `/private/tmp/peri-g2a-evidence/n1-<n>.json` 的 `checks` 字段（含
  `plan.*`、`seal.pre/post*`、`wal.*`、`storage_digest.*`、`operations.*`、`audit.*`、`lock.*`、
  `attempt1.*`、`stop.*`、`rows.read_back`）。
- N6：每卷 34 项检查，3 卷全部 `failed: []`。检查名包括
  `recovery1.ready_printed/authority_pid/listens_argv_matches_intent/alive_before_kill/dead_after_join/
  stop_authority_signal_killed/stop_authority_joined/stop_outcome_unclean/launcher_failed/
  attempt_phase_failed/attempt_result_failed/attempt_post_seal_present`、
  `seal_after_kill_equals_recovery1_post`、`seal_before_attempt2_is_dirty`、
  `attempt2.pre_seal_current_{etag,owner,sha256}/evidence_previous_authority/
  local_process_is_killed_authority/plan_*/final_*/success`、
  `state.*_inspect_verified`、`operations.post_recovery1_not_reclassified`、`rows.after_n6` 等。

---

## 7. 构建、测试与回归

| 检查 | 命令 | 结果 | 判定 |
|---|---|---|---|
| Go 构建 | `cd prototypes/v1/platform && go build -o /private/tmp/peri-g2a-bin/peri-platform ./cmd/peri-platform` | 成功，SHA `af73d7dd…` | PASS |
| Rust 构建 | `cargo build --manifest-path prototypes/v1/Cargo.toml --bin peri-loom-v1` | Fresh（无重编译），SHA `ed79fb85…` | PASS |
| Rust 单测 | `cargo test --manifest-path prototypes/v1/Cargo.toml --locked --lib` | **697 passed / 1 failed / 10 ignored**；失败为 `authority::local_migration_tests::near_8mib_v1_root_migrates_on_a_real_local_store`，`Too many open files (os error 24)`（shell `ulimit -n` 为 256） | 环境问题：`ulimit -n 92160` 后单跑该用例 **1 passed**；非修复引入 |
| Go 全量测试 | `cd prototypes/v1/platform && PERI_RUST_BINARY=<rust debug> go test ./...` | `ok peri-loom/platform 212.200s`；`cmd/peri`、`cmd/peri-platform`、`sdk/go`、`sqlcontract` 均 ok | PASS |
| Python launcher：recovery | `python3 prototypes/v1/platform/tests/dev-recovery.test.py` | `Ran 17 tests ... OK` | PASS |
| Python launcher：protocol | `python3 prototypes/v1/platform/tests/dev-protocol.test.py` | `Ran 13 tests ... OK` | PASS |
| Python launcher：runtime | `python3 prototypes/v1/platform/tests/dev-runtime.test.py` | 2 failures + 14 errors（`Mock` 不可 JSON 序列化、terminal proof 文案不符） | **与父提交 `982916c` 的 dev.py 失败集合逐条相同**（`diff` 为空）⇒ 预存/环境问题，非本次修复引入 |
| Python launcher：pack-format | `python3 prototypes/v1/platform/tests/dev-pack-format.test.py` | 1 failure + 2 errors（8 skipped） | 父提交失败集合相同 |
| Python launcher：writer-profile | `python3 prototypes/v1/platform/tests/dev-writer-profile.test.py` | 2 failures | 父提交失败集合相同 |

说明：两次修复提交只改 `dev.py` 与 Python 驱动；Rust/Go 产品代码未被这两次提交修改。
我仍运行了 Rust lib 与 Go 全量测试，结果如上。未运行 Rust `clippy`/`fmt`（无 Rust 改动；
且不属于 N1/N6 的冻结判据）。

---

## 8. 逐项判定汇总

| 项目 | 判定 | 复算命令 / 证据 |
|---|---|---|
| 前置 HEAD/status/判据哈希/整文件哈希 | PASS | 第 1.1–1.2 节；证据：本报告命令输出 |
| `blake3` 缺失环境 | PASS（符合预期） | 第 1.3 节；`python3 -c 'import blake3'` |
| 二进制构建与来源 | PASS | 第 1.4 节；`shasum -a 256`、`cargo build`（Fresh） |
| 修复在缺 `blake3` 环境下生效 | PASS | N1×5 + N6×3 的 attempt 在 ready 阶段均有 `post.seal`，无旧错误；`attempt1_ready` 字段 |
| post 事实经过权威校验 + live 绑定（代码审阅 + 运行时一致性） | PASS（含残留风险，见 9） | `dev.py:verified_post_facts`；五卷 `seal.post_root_ready_verify` 与独立 verify 报告逐字段一致 |
| **N1**（5 卷） | **PASS** | 第 4 节；`/private/tmp/peri-g2a-evidence/n1-{1..5}.json`、`/private/tmp/peri-g2a-n1-{1..5}` |
| **N6**（3 卷） | **PASS** | 第 5 节；`/private/tmp/peri-g2a-evidence/n6-{2,3,4}.json`、`/private/tmp/peri-g2a-n6-{2,3,4}` |
| 仓库自带 N1 驱动（未修改） | PASS（补充 smoke，不计入 5 卷） | `/private/tmp/peri-g2a-n1-v0`、`/private/tmp/peri-g2a-n1-v0-result.json` |
| Rust 单测 | PASS（1 个 fd 上限环境失败，提高上限后通过） | 第 7 节 |
| Go 全量测试 | PASS | 第 7 节 |
| Python launcher 测试回归 | PASS（无本次引入的失败；预存失败集合与父提交相同） | 第 7 节；`/private/tmp/peri-g2a-evidence/dev-runtime-*-failures.txt` |
| N6 “unknown 不被自动改判” | PASS（terminal_sha256 全程不变、unknown 保持 `[]`；**非空 unknown 分支未触发**） | 第 5.4 节 |
| 真实掉电/机器崩溃 | UNVERIFIED | 本轮只做进程 SIGKILL；无掉电注入 |
| 新 post 绑定逻辑的故障注入（验证期间篡改后端） | UNVERIFIED | 只做了代码审阅；未在运行时注入“验证期间改写 seal/root” |

---

## 9. 未验证项与残留风险

1. **`blake3` 缺失的旧路径没有被直接“重放失败”**。本机确实缺模块；修复后的 8 条恢复卷都没有
   出现旧错误，且 post 在 ready 阶段已写入，足以证明走的是新路径。但旧的
   `post_seal_facts()` 已经不存在，无法在同一 HEAD 上让它再失败一次作对照。
2. **post 绑定存在一个窄的竞态窗口**：快照 → verifier → live 文件 SHA-256 绑定 → 写 attempt。
   若 live seal/root 在绑定检查之后、写 attempt 之前被改写，attempt 会记录稍旧但仍经校验的事实。
   代码在检测到验证期间变化时是 fail-closed 的；我没有做该窗口的故障注入，无法量化其概率。
   本场景中恢复 Authority 在 ready 后不会再次改写 seal（直到干净停止才 `mark_clean`），且我在
   ready 时独立读取的 live seal 与 attempt.post 完全一致。
3. **“验证期间后端被篡改”没有运行时注入**：`verified_post_facts` 的
   `authority backend changed during post-recovery verification` 分支只经代码审阅确认存在，
   未在本次运行中触发。
4. **N6 的 unknown 分支**：冻结场景写入的两行都成功且 5 个操作全 terminal，`unknown=[]`。
   我验证了“恢复没有重写任何 terminal 记录”（`terminal_sha256` 不变），但没有构造非空 unknown
   去直接观察 `pending_unknown` 的保留行为。
5. **真实机器掉电 / worker 崩溃未测**：所有 kill 都是进程级 `SIGKILL`；页缓存、设备屏障语义
   不在本轮范围内。
6. **对象级 blake3 校验委托给 Rust 权威工具**：Python 端无 `blake3`，无法独立重算 `.obj`
   的 `checksum` 与 blob 的 `hash`。我独立复算的是 root revision/checksum（root 信封内的
   `checksum` 字段）与 WAL 索引的 `commit.lsn`/`frame_count`（从原始字节解码），其余完整性由
   仓库权威 `authority-verify` 负责；两个来源的 `storage_digest` 逐字段相等。
7. **`.post-verify-*` scratch 的崩溃残留**：成功路径会在 `finally` 删除；若 launcher 在验证中途
   被杀，run-dir 内会留下一个含硬链接的隐藏 scratch（不弱化 fail-closed，但会保留旧对象 inode）。
   本轮未注入该场景。
8. **持久化/容量结论**：单机 macOS + 本地卷、无 TLS，只代表功能路径，不代表容量或 SLA。
9. **未跑 N1/N6 之外的冻结场景**（N2–N5、N7–N12）；本报告的 PASS 只覆盖 N1 与 N6。
10. **Go 二进制未嵌 VCS 信息**（`go version -m` 无 `vcs.revision`）：其来源依据是“在 HEAD 工作区、
    工作区干净（仅允许的未跟踪 docs）时直接 `go build`”；SHA 已记录，便于复现核对。

---

## 10. 证据路径索引

- 验证驱动与工具：`/private/tmp/peri-g2a-tools/g2a_driver.py`（我的观测驱动）、
  `/private/tmp/peri-g2a-tools/dev-base.py`（父提交 `982916c` 的 dev.py 只读对照）、
  `/private/tmp/peri-g2a-tools/dev-runtime-base.test.py`、`dev-pack-format.base.py`、
  `dev-writer-profile.base.py`（失败集合对照）。
- 二进制：`/private/tmp/peri-g2a-bin/peri-platform`（`af73d7dd…`）、
  `prototypes/v1/target/debug/peri-loom-v1`（`ed79fb85…`）。
- N1 正式卷：`/private/tmp/peri-g2a-n1-{1..5}`；证据 JSON
  `/private/tmp/peri-g2a-evidence/n1-{1..5}.json`；每卷的快照与工具报告在
  `/private/tmp/peri-g2a-evidence/n1-<n>/{crash,ready,post-recovery}`。
- N1 校准/smoke：`/private/tmp/peri-g2a-n1-v0`（仓库原驱动，PASS）、
  `/private/tmp/peri-g2a-n1-v1`（我的驱动首版，仅 2 项校验时序写错，不涉及产品行为）。
- N6 正式卷：`/private/tmp/peri-g2a-n6-{2,3,4}`；证据 JSON
  `/private/tmp/peri-g2a-evidence/n6-{2,3,4}.json`；
  `/private/tmp/peri-g2a-evidence/n6-<n>/{crash,recovery1-ready,post-recovery1-kill,recovery2-ready,post-attempt2}`。
- N6 校准卷：`/private/tmp/peri-g2a-n6-1`（驱动检查函数签名 bug，场景本身完成；
  用来提前确认 attempt-2 会读取 attempt-1 的接管 seal）。
- Python 失败集合对照：`/private/tmp/peri-g2a-evidence/dev-runtime-head-failures.txt`、
  `dev-runtime-base-failures.txt`、`dev-pack-format.test.py.{head,base}.txt`、
  `dev-writer-profile.test.py.{head,base}.txt`。

---

VERDICT: PASS
