# P0：本地卷 post-ready 崩溃恢复闭环（唯一契约来源）

> 原标题：P0：本地卷 post-ready 崩溃后恢复路径不可达（launcher 不生成 S05 证据）。
> 自 2026-11-06 起，本文是 P0 本地卷 post-ready 崩溃恢复的**唯一契约来源**：后续实现与独立验证
> agent 只读本文的「事实更正」「冻结验收判据」「冻结接口契约」「设计摘要」；本文之外的旧结论、
> 旧验收标准仅作历史追溯，冲突时以本文为准。

**状态**：已确认，未修复；契约已冻结（2026-11-06）。
**优先级**：P0（恢复能力是下一阶段可靠性版本的硬门槛）。
**类型**：能力缺口（fail-closed 行为正确，但「受控恢复」不存在）。
**创建日期**：2026-11-06。
**最后更新**：2026-11-06（事实更正、离线校验结论、证据链现状、裁决与范围、冻结判据与契约）。
**来源**：用户批准的 P0 受控本地卷恢复主线（决策 A/B）；本机实测现场 `run-a`，基线 `main` `d79b7f4`。
**确认方式**：真实进程栈（Go 平台 + 两个加密 Worker + Authority + Key Broker/Controller）跑通一次完整业务，
在 post-ready 阶段 `SIGKILL` Authority 后续以正常重启与 `--recover` 两条路径分别实测；磁盘证据为只读核查；
2026-11-06 追加离线完整性校验（W1-a）与证据生产链复核（W1-b）。
**未覆盖**：掉电/引擎级崩溃、真实 v7/v8 旧卷升级、长期容量测试（均未执行，不得据本文宣称通过）。

## 阅读顺序

1. 事实更正（契约级，权威）
2. 离线完整性校验结论（W1-a）
3. 证据生产链现状（W1-b）
4. 裁决与范围
5. 冻结验收判据
6. 冻结接口契约
7. 设计摘要
8. 剩余风险与未测量项

「复现步骤」「磁盘证据」「代码级根因」「影响面」「原始修复方向」「原始验收标准」「未完成核查」
保留作历史追溯；与上述章节冲突时，以上述章节为准。

## 结论

1. **fail-closed 是正确的**：崩溃后正常重启被拒绝，`--recover` 也被拒绝，launcher **未改写** markers、
   stop proof 或任何业务字节。这正是期望的安全方向。
2. **但 P0 验收未达成**：卷上有完整的对象、Manifest、WAL、Segment、操作日志与平台状态，
   却没有任何受支持的路径把它们交回服务；用户唯一的选择是丢弃数据卷或手工伪造证据。
3. **根本缺口是证据生产者缺失（修订 2026-11-06）**：`RecoveryEvidence` 在仓库中只有消费者
   （`authority_rpc/recovery.rs`）与单测，没有任何生产代码生成它；launcher 自陈不生成 S05 证据，
   `--recover` 却硬性要求 `authority/authority.lock == clean\n`。因此 `PostReadyCrash` /
   `StartRestricted` 在真实栈上不可达。W1-b 复核确认该结论，并补充第二层缺口：launcher 侧启动事实
   本身也不完整（fresh run 无 `launcher-startup-attempt.json`、`ready=True` 在 ready 打印之后写、
   stop stage 无 `joined`/`pid`/`argv_sha256`、`local_object_any` 丢弃 envelope `etag`），
   所以即使手工拼出 `RecoveryEvidence`，`old_process_stopped` 与 seal CAS 也无法被诚实满足。
4. **数据本身未损坏（新增，W1-a）**：18/18 个 `.obj` 正文 blake3 与 envelope `checksum` 一致；
   root/branch/Manifest/Segment/WAL/平台日志的引用与哈希链全部通过。`ack-before-crash` 与
   `second-row` **只存在于 WAL**，不在 Segment、不在 manifest 已应用镜像，必须 WAL 重放才能读到。
   W1-a 判定 **PASS/PARTIAL**（离线完整性 PASS；引擎级重放、真实掉电、生产 KMS/lease 未验证）。
5. **裁决采用方案 A（新增）**：本地卷证据只证明到「WAL 已提交前缀可重放」；新增
   `durable_prefix_replayed`（Passed/Failed），`confirmed_writes_readable` 对 local 记
   `not_applicable`，`readback_verified=false`，行级回读作为恢复后的**强制验收**，不写入证据布尔值。
   用户未对两项契约问题作答；该选择是按用户既有合同选取的更严格/最小默认，**不构成任何放宽授权**。

## 复现步骤（命令序）

环境：macOS arm64，Go 1.27.3，Rust 1.98.1（`prototypes/v1/target/debug/peri-loom-v1`），
`/private/tmp/peri-r75/bin/peri-platform`（`main` 构建）。run 目录必须是真实路径且 0700
（`/tmp` 是 `/private/tmp` 的符号链接，会触发 `runtime directory must be private and not a symlink`）。

1. 全新 run 目录启动全栈（`dev.py --run-dir <fresh> --listen 127.0.0.1:<port> --no-build`），
   等待 ready。
2. 用最小客户端（`/private/tmp/peri-r75/probe.py`）建立会话并写入两行：
   `CREATE TABLE IF NOT EXISTS recovery_probe` → `INSERT (1,'ack-before-crash')` →
   `INSERT (2,'second-row')`，全部收到 ACK；随后 `close`。
3. 确认请求已结算（5 个操作全部 `terminal`），`SIGKILL` Authority 进程（`run-a` 中 pid 37359）。
4. 直接再次启动同一 run 目录 → 拒绝：
   `project stopped: clean launcher terminal proof missing or invalid`（EXIT=1）。
5. `--recover` 同一 run 目录 → 拒绝：
   `project stopped: recovery refused: it requires a clean authority startup marker, but the previous authority term is not provably fenced; keep the volume isolated and supply the S05 authority recovery evidence (this launcher does not generate it); markers and proofs were left untouched`（EXIT=1）。

第 4、5 条为上一轮实测终端输出原文；本 issue 的其余事实均可在 `run-a` 现场只读复核。
**现场目录 `/private/tmp/peri-r75/run-a` 必须保留**；任何写入型实验前先整目录复制。

**修订（2026-11-06）**：第 4、5 条仍是 `run-a` 的现行结果；按「裁决与范围」，`run-a` 继续保持
明确拒绝并原样留证，不引入任何旧证据兼容开关。现场目录**没有** `launcher-startup-attempt.json`，
也没有 `recovery/` 目录（2026-11-06 只读列目录核实）。`run-a` 的有效 WAL 索引是 branch 引用的
`8573767d…`，不是原文「磁盘证据」中写的 `156df978…`；见「事实更正」第 1 条。

## 磁盘证据（只读）

### 1. launcher 停止记录 `launcher-stop.json`

- `outcome: "unclean"`、`reason: "authority exited without a clean proof"`、
  `unresolved_operations: "not_verified"`（launcher 未校验，不等于「存在未决」）。
- stages：platform `ack:true, exit_code:0, waited_ms:87.5`；worker-a/worker-b `ack:true, exit_code:0`
  且带 `identity_sha256`；authority `ack:false, exit_code:-9, waited_ms:1.35, waits:[]`，
  **没有 `identity_sha256`**（Authority 不在 `owned_identities`，本就不参与 owned proof）。
- 无 `launcher-terminal.json`；`authority/authority.lock` = `dirty\n`（6 B，0600）。

**修订/补充（事实更正 8，2026-11-06）**：authority stage 的 `exit_code:-9` 来自
`shutdown_stage` 的 `poll()`（`dev.py:2746`，取到时进程已被 reap），但记录里没有
`joined`、`pid`、`argv_sha256`。新契约要求三者齐全；`exit_code<0` 且 `joined=false`
时一律 `OperatorRequired`，**不得**把 state-dir flock 当作 terminal 证明。

### 2. backend seal（恢复证据的关键输入）

文件 `backend/c3d5c072ed1f43c5ec9fd9ff7d31af57c275b1ce0fcf7c706bf214f9b8e9b4b2.obj`：

- `key`：`authority-control/single-authority-seal`
- 解码正文（102 B）：`{"version":1,"owner":"18b744da229e5c052a825f0eb9c6a1a84677956d59c5746d0ad759fa7c0870d6","clean":false}`
- `etag`：`96b0eddd8b9bc92ca93dea338951bb4de7e93242b05fecb6b0776115616f1d8f`
- `checksum`（= blake3(正文)）：`a850a50434836edda01dcebdeea7a63c749f60989cf4acf65bf2cd2e097e9e67`

`owner` + `etag` 正是 `RecoveryEvidence.previous_authority` 需要的两个值；`clean:false` 表示上一位
Authority 没有给出干净终止证明——这与 `authority.lock = dirty` 互相印证。

### 3. Authority root

文件 `backend/29a6dafa7e19a574a508307ce595c66deb4ee3b8a6528a2ad9f2f7139fc40814.obj`：

- envelope `etag`：`3ad12efd3688f151b3681f265c0c5d7be4a6bfc105aee6db198de8068b3314d2`；
  envelope `checksum`：`36eda76f3370be612d55228f1e36a9f54c27e06e8a1d046a781291f48e5903e6`
- 外层 `{root, checksum}` 内 checksum：`d5d05ed6b81600332d84fac9b0aa9ad517988779ff589e19adeb27d6b70c4b6d`
- `root.version = 5`、`root.revision = 19`、`incarnation = 525757b96b2fac6b81f47aed9feaa7d4f64aa444f76f767a24f329af287cd3ea`
- `namespace = local_default/demo`；`ownership.authority_term = 1`
- `branches.main`：1 个 active writer lease（`worker-a`、`lease_id 8a723bcdf6d0d1ab…`、
  `grant_id 3ec6e2bdad264132…`、`epoch 1`、`branch_incarnation 1`）+ 2 条已记录 command
- 引用计数：`objects` 7、`blobs` 13、`receipts` 18、`pins` 1、`pin_schema = 2`；
  `snapshots/uploads/tombstones` 为空
- **7 个 objects 与 13 个 blobs 的 envelope `checksum` 全部等于 root 中引用的 `hash`（0 不符）**
  —— 这是「引用一致」。

**修订（2026-11-06，W1-a 已完成内容级校验）**：原文「尚未做内容级 blake3 重算」已被取代。
W1-a 对 18/18 个 `.obj` 的正文做 blake3 重算，全部等于 envelope `checksum`；root 外层 checksum
`36eda76f…`、内层 checksum `d5d05ed6…` 均复算通过；`objects`/`blobs`/head/wal/history/pin 的
引用 hash 全部一致，无悬挂 blob。详见「离线完整性校验结论（W1-a）」。

### 4. branch / Manifest / Segment / WAL

- `branches.main`：`incarnation 1`、`sequence = current_sequence = 3`、`current_commit_ms 1793957233655`；
  head = blob `12f84e16…`（正文 `{"manifest":"ed5da7d3…"}`）、wal = blob `8573767d…`；
  history 3 条（seq1 `3c3b33e6…`/wal `4cccfbfc…`；seq2 `ec9539a6…`/wal `f799af4f…`；seq3 `9ee83d8f…`）。
- Manifest `5ecfec6d…`（blob `028ce9aa…`）：generation 0、`logical_db_size 0`、segments {}、
  `applied_lsn 0`、`frame_count 0`。
- Manifest `ed5da7d3…`（blob `2851ed08…`）：generation 1、`logical_db_size 4096`、
  segments `{"0": "f90d6147…"}`、parent `5ecfec6d…`、`applied_lsn 0`。
- Segment `f90d6147…`（blob `6f4323ae…`）：131,072 B。
- WAL chunk 4 个：`27b21485…`(292 B，`append_id 37384-1793957233594599000-0`，epoch 1，lsn 1，
  32 B 头 Truncate+Write，`commit:null`)、`5644c2b8…`(5,789 B)、`89d07e72…`(5,790 B)、
  `fd1579da…`(11,279 B)。
- **原文索引陈述已修订**：原文写「另有索引 blob `156df978…`(336 B)：`{epoch:1,last_lsn:1,
  replay_baseline_lsn:0,entries:[{lsn:1,hash:"27b21485…"}],receipts:{...:1},entry_count:1,commit:null}`」；
  `156df978…` 是**未被任何 root/branch 引用的陈旧 index blob**（`last_lsn=1`），不是现场有效索引。
  现场有效索引是 `branches.main.wal` 引用的 blob `8573767d…`：`last_lsn=4`、entries 1–4、
  `commit={lsn:4, position:{salts:[1241399289,1966430682],frame_count:4}}`。
  实现必须沿 root/branch 引用读取，**禁止扫描目录猜索引**。
- `recovery-index` 对象 3 个（`0e466433…`/`f1122cf6…`/`32f40dd5…`），均 `kind:"leaf", depth:0`，
  含 1/2/3 个 point，**无内部节点**。

### 5. 平台状态与操作日志

- `platform/state.json`：`revision 11`、`checksum b9ea9403…`；`payload` 中
  organization/project/database（`local_default/demo/main`，`state:"active"`，`root_incarnation`
  与 root 一致）、keys `ready`、2 个 API Key 记录、`operations` 5 条、`operation_sequence 5`、
  `operations_checkpoint 11`、`owned_run_generation bfb0303e…`、`owned_run_binding ad1dab16…`。
- `platform/state.json.floor` 与 `audit/events.json.head.floor` 各 105 B（`floor_and_root` 可满足）；
  `audit/events.json` 6,012 B（sequence 1…，哈希链）、`events.json.head` 217 B。
- `platform/operations/journal`：9,174 B，9 条非空记录 = 1 条快照头 + 8 条编辑；首条 `base_revision 10`，
  编辑 revision 1…8、`sequence` 1…5、`evictions 0`。
- 5 个操作全部 `state:"terminal"`：
  `cf918e12…` open（`cleanup_outcome:"completed"`）、`4c98efd1…` execute（`probe_0cba43282a21ea20`）、
  `4d569880…` execute（`probe_0c2d64b5d15bf225`）、`4f765b78…` execute（`probe_652fad0cb1f8c11e`）、
  `b3ca32f8…` close（`cleanup_outcome:"completed"`）。
- 全部 `ambiguous:false, rejected:false, execution_proven:true, may_have_committed:false,
  retry_allowed:false, local_resources_retired:false` ⇒ **没有 unknown / unresolved 操作**，
  两行写入都是「已确认执行、无未决提交」。
- 注意：`launcher-stop.json` 的 `unresolved_operations:"not_verified"` 是 launcher 没做校验，
  与这里的「无未决」不矛盾。

**修订/补充（2026-11-06，W1-a）**：上述平台侧证据已完成离线链路校验——`state.json` revision 11 /
checksum `b9ea9403…` 通过且 floor 匹配；journal 1 witness + 8 编辑的 hash/previous/revision 链通过、
sequence 单调；audit 16 条链连续、head/floor `5ced4bf0…` 一致；5 个操作与审计 `request_id` 一一对应。

## 事实更正（契约级，权威）

> 以下 15 条优先于本文其它章节的旧表述；实现与独立验证以此为准。行号为 2026-11-06 的
> `main` `d79b7f4` 基线。

1. **有效 WAL 索引**：现场有效索引是 branch 引用的 blob `8573767d…`（`last_lsn=4`、entries 1–4、
   `commit={lsn:4, position:{salts:[1241399289,1966430682],frame_count:4}}`）；旧文写的
   `156df978…`（`last_lsn=1`）是**未被任何 root/branch 引用的陈旧 index blob**。实现必须沿
   root/branch 引用读取，禁止扫描目录猜索引。
2. **`check_post_ready` 的实际条件**：不要求 known/unknown 双双非空（`recovery.rs:886-913`、
   `707-715`），只要求各项非空、无重复、无交叉；`operations_checkpoint` 只打印不校验
   （`742-751`）；`previous_authority` 只要求非空、不要求 64-hex（`762-776`）。这些由
   launcher/Rust 校验器补强，**不改变既有 admission 语义**。
3. **`recover_interrupted_startup` 对 `ready=true` 直接 raise**（`dev.py:1175-1176`）；新流程必须
   改为返回 `False`，否则新写入的 attempt 会把 `--recover` 提前挡死。
4. **`verify_startup_attempt` 对 `ready=true` 要求 operator**（`dev.py:1611-1612`）；正常启动仍应
   拒绝，但 recovery 路径**不得调用**它。
5. **失败的 recovery 不得算作 startup failure**：`dev.py:2939` 只排除 `phase=="running"`，而
   recovery 的 phase 是 `"recovery"`，当前会污染 restart-failure/clean evidence；必须加
   `and not project.recovery`。
6. **`launcher-startup-attempt.json` 只在 restart-over-clean 分支建立**（`dev.py:2282` →
   `1739-1750`），fresh run 没有；必须在 fresh 分支补建。`run-a` 现场已核实没有该文件。
7. **`ready=True` 当前写在 ready 打印之后**（`dev.py:2691` print → `2694` discard → `1761` write）；
   必须改成先 `write_startup_intent(ready=True)` + fsync，再 print，消除 readiness 误判窗口。
8. **stop record 缺 joined/pid/argv**：现场 `launcher-stop.json` 的 authority stage 有
   `exit_code:-9` 但无 `joined`/`pid`/`argv_sha256`；`exit_code` 来自 `shutdown_stage:2746` 的
   `poll()`（已 reap）。新代码必须补 `pid`、`argv_sha256`、`joined`。
9. **`seal::authorize_seal_takeover` 对 `clean==true` 直接 Ok**（`recovery.rs:231-233`），即使 plan
   是 `PostReadyCrash`；测试必须覆盖「dirty marker + clean seal」组合。
10. **只读检查器不得复用会写的入口**：`OpenStateStore` 会做 quarantine/retention 更新
    （`state.go:82-105`、`76-81`）；`OpenAudit` 会 `finishAuditRotation`/`clearAuditRotation`
    （`audit.go:661-675`），`openAuditActive` 即使不创建也会 `Sync` + fsync 目录（`516-539`）；
    `openOperationJournal` 在空目录写 witness、总是取 lock、`O_RDWR`（`operation_journal.go:351-402`），
    `replay()` 会 `resealLegacySnapshot` 与 `Truncate`（`419-484`）。
11. **`Authority::from_loaded_local` 会迁移 root**：对非 local 形状的 root 会
    `migrate_local_root`（`authority.rs:503-507`）；校验器必须新增 `from_loaded_read_only`；
    现场 root 是 version 5 且带 ownership，不能走 `open_local`。
12. **「受限实例 + worker 行级回读」不成立**：`Authority::branch_store`/`open_session` 会写 root
    pins（`authority.rs:165-213`、`branch.rs`）；受限 Authority 的 `RecoveryAdmission` 拒绝
    `Session`/`OpenSession`（`recovery.rs:316-332`）；`validate_session` 是 `Session{Validate}`
    （`provider.rs:311-333`），worker 连 `Database::open` 都过不去（`io.rs:129`）。
13. **launcher 与 authority 不是同一把锁**：launcher 只锁 `launcher.lock`（`dev.py:2160-2181`），
    与 `authority.lock` 不是同一把锁。
14. **dirty marker 先于 seal**：`prepare_recovery:1403` 硬性要求
    `authority.lock == b"clean\n"`（`1434-1440`）；`startup.rs:101` 先写 dirty marker 再进
    `Server::bind` 取 seal（`server.rs:395`），seal 失败必留 dirty marker + dirty seal。
15. **`local_object_any` 丢弃 envelope `etag`**（`dev.py:214-246`）；pack 模式不支持。

## 离线完整性校验结论（W1-a：PASS/PARTIAL）

**工具与自检**：使用 Rust `blake3 1.8.7` 直接链接仓库 rlib；官方测试向量自检通过
（`""` → `af1349b9…`、`"abc"` → `6437b3ac…`）；用 AEGIS 0.9.20 + aes-gcm 0.10.3 解 KMS envelope。
校验全程只读，未启动 Authority、未打开平台写入入口。

**对象与引用**：18/18 个 `.obj` 正文 blake3 = envelope `checksum`；root 外层/内层 checksum
`36eda76f…`/`d5d05ed6…`；`objects`/`blobs`/head/wal/history/pin 全部引用 hash 一致；无悬挂 blob。

**root/branch**：root `version 5`、`revision 19`、`incarnation 525757b9…`；branch main
`sequence 3`、history 3 条；`recovery.timelines["1"].root = 32f40dd5…` 与 history 逐项相等。

**Manifest/Segment**：gen0 `5ecfec6d…`（logical 0）→ gen1 `ed5da7d3…`（`logical_db_size 4096`、
page 1、segments `{"0":"f90d6147…"}`）；Segment 长度 131,072，解密后是合法 SQLite page 1
（0 个 cell，无 `recovery_probe`）。

**WAL**：4 chunk（lsn1 无 commit；lsn2/3/4 分别 commit frame 2/3/4）+ 4 个索引；当前有效索引
`8573767d…`（commit lsn4/frame4）；32 B 头、4 帧校验和链、盐 `[1241399289,1966430682]`、
逐记录边界、`receipts`/`receipt_digests` 全部通过。3 个提交帧 = `branch.sequence 3`。

**平台侧**：`state.json` revision 11 / checksum `b9ea9403…` 通过，floor 匹配；journal 1 witness +
8 编辑，hash/previous/revision 链通过，sequence 单调；audit 16 条链连续，head/floor
`5ced4bf0…` 一致；5 个操作（open + 3 execute + close）全 terminal，与审计 `request_id` 一一对应。

**关键归属**：`ack-before-crash` 与 `second-row` **只存在于 WAL**（lsn3/frame3 page2 首次出现
rowid1；lsn4/frame4 page2 含 rowid1+2），不在 Segment、不在 manifest 已应用镜像；
`applied_lsn=0`、`applied_wal_position.frame_count=0` ⇒ 必须 WAL 重放才能读到。离线解密 +
btree 解析确认 rowid 1/2 与文本正确；**引擎级重放未做**。

**未验证**：客户端 ACK 回执（probe stdout 未留档）、etag 真伪（不可离线重算）、真实掉电语义、
生产 KMS/lease 路径。因此 W1-a 为 **PASS/PARTIAL**，不是「已证明恢复可用」。

## 证据生产链现状（W1-b）

- **`RecoveryEvidence` 无任何生产者**：仅 `recovery.rs:938`、`seal.rs:196` 两处测试构造点；
  Go/Python 生产代码零命中；无 recovery attempt 持久化（只有 pre-ready 的
  `launcher-startup-recovery/<ts>/receipt.json`）。
- **launcher 从不传证据**：`dev.py:2572` 构造的 authority argv 仅
  `authority STORE LISTEN STATE_DIR`，无 `--recovery-evidence`/`--recovery-plan-out`/`--reconciled`。
- **`--reconciled` 不是逃生门**：脏 seal 只允许 `StartRestricted && PostReadyCrash` 且 owner/etag
  全等（`recovery.rs:225-249` + `seal.rs:86-100`）⇒ `LegacyReconciled` 必被拒。
- **两个字段无诚实通路**：`audit_verified`（dev.py 无审计链校验；权威实现在 Go `audit.go:565+`，
  但发生在 Authority 之后）；`readback_verified`（受限 Authority 拒绝一切会话操作
  `recovery.rs:316-332`，`PERI_RECOVERY_ONLY` 平台 SQL 全 503 `service.go:324-336`）。
- **证据一次性**：seal 接管写**新随机 owner**（`seal.rs:111`），失败后旧证据立即过期
  （命中 `seal.rs:88-90`）；恢复中再被 `SIGKILL` 需重新生产证据 ⇒ attempt 可重入是必需项。
- **首次运行无 launcher 侧证据**：`startup_intent` 只在复用 clean 终端分支建立
  （`dev.py:1739/2282`），全新卷无 `launcher-startup-attempt.json`；`ready=True` 写在 ready
  打印之后（`2691→2694→1761`），存在 readiness 误判窗口；stop stage 无 `joined` 布尔
  （只有 `exit_code`/`ack`），authority 不在 `owned_identities`；`local_object_any` 丢弃 envelope
  `etag`；无 known/unknown 分类器。
- **反序列化边界**：`deny_unknown_fields` 全局生效（多一个键即整体失败）；
  `file_sha256_or_none` 返回 `None` 会变 JSON `null` → 反序列化报 `parse recovery evidence`。

**结论**：手工准备证据不仅缺生产者，还缺 launcher 侧可信启动/停止事实；必须在 launcher 内建立
attempt 生命周期并让 Authority 重推导 storage facts，不能只补一个 JSON 生成器。

## 代码级根因（原始分析，保留；与「事实更正」冲突时以后者为准）

1. `prototypes/v1/platform/dev.py:1403`（`prepare_recovery`）在 `recover_interrupted_startup` 失败后，
   走 `verify_owned_stop_proofs` → `read_signed_private(launcher-stop.json)` → `verify_recovery_worker_joins`，
   随后**硬性要求 `authority/authority.lock == b"clean\n"`**（状态读取见 `dev.py:2152`），否则抛出
   S05 拒绝；注释自陈 launcher 不生成该证据。`authority.lock` 只在 Authority 自身优雅退出时才会被
   写成 `clean\n`，`SIGKILL` 后必然停在 `dirty\n`。
   **修订（事实更正 14）**：`startup.rs:101` 先写 dirty marker 再进 `Server::bind` 取 seal
   （`server.rs:395`）；只要 seal 获取失败，就会留下 dirty marker + dirty seal，因此「等 Authority
   下次优雅退出」也不存在。
2. `prototypes/v1/platform/dev.py:2553`（`run_recovery`）在 `dev.py:2572` 构造的 Authority 参数仅
   `[rust, "authority", backend, launch["authority"], run/authority]`，**不传
   `--recovery-evidence`、`--recovery-plan-out` 或 `--reconciled`**。即使手工准备证据，launcher
   也不会把它交给 Authority。
3. 全仓库没有 `RecoveryEvidence` 的生产者（`readback_verified|readback` 仅出现在
   `src/authority_rpc/recovery.rs` 与其单测）⇒ `RecoveryPath::PostReadyCrash` 与
   `RecoveryDecision::StartRestricted{pending_unknown}` 在真实栈上不可达。
4. **`--reconciled` 不可行（修订：已由 W1-b 在代码层确认，不再只是推断）**：即使手工起 Authority
   并传 `--reconciled`，`recovery::evaluate` 会给出 `LegacyReconciled`/`StartNormal`，但
   `Server::bind` 仍带 plan 调 `seal::acquire_with_recovery`；`seal.rs` 只在
   `decision == StartRestricted && path == PostReadyCrash` 且 owner/etag 全等时才
   `authorize_seal_takeover`，因此脏 seal 下会以
   `dirty backend authority seal; authority recovery operator_required: path=LegacyReconciled…` 失败。
   ⇒ 「用 `--reconciled` 读 ACK」不是可行路径。
5. **`check_post_ready` 条件（修订，事实更正 2）**：`recovery::evaluate` 对 `Dirty + 无 evidence`
   给 `Unclassified`/`OperatorRequired`；`Announced`（startup attempt 已宣告）才给
   `PostReadyCrash`/`StartRestricted`。`check_post_ready` **不要求 known/unknown 双双非空**，
   只要求各项非空、无重复、无交叉（`recovery.rs:886-913`、`707-715`）；
   `operations_checkpoint` 只打印不校验（`742-751`）；`previous_authority` 只要求非空、
   不要求 64-hex（`762-776`）。仍要求：`recovery_journal`、`audit_reconciled`、
   `confirmed_writes_readable`（对应 `readback_verified`）、`floor_and_root`（均 > 0）、
   `old_authority_term`（owner/etag 非空）、`old_process_stopped`
   （`joined && pid>0 && 合法 argv 摘要`）、`backend_terminal`（Local 需 `process_ok`）；
   `ReplayPolicy::Never`。上述补强放在 launcher/Rust 校验器，不改变既有 admission 语义；
   `confirmed_writes_readable` 的 local 语义按「裁决与范围」改为 `not_applicable`。
6. **只读检查器不能复用写入口（新增，事实更正 10）**：`OpenStateStore` 会做
   quarantine/retention 更新；`OpenAudit` 会完成/清理 rotation，`openAuditActive` 即使不创建也会
   `Sync` + fsync 目录；`openOperationJournal` 会写 witness、取 lock、`O_RDWR`，`replay()` 会
   `resealLegacySnapshot` 与 `Truncate`。因此 Go 侧必须新增纯只读解码路径，不能复用
   `OpenStateStore`/`OpenAudit`/`openOperationJournal`。
7. **受限 Authority 无法做行级回读（新增，事实更正 12）**：受限实例的 `RecoveryAdmission` 拒绝
   `Session`/`OpenSession`，`validate_session` 映射到 `Session{Validate}`，worker 的
   `Database::open` 过不去；`PERI_RECOVERY_ONLY` 平台 SQL 全部 503。行级回读只能发生在恢复后的
   正常启动，不能塞进恢复期证据。
8. **锁与信号（新增，事实更正 13/14）**：launcher 只锁 `launcher.lock`，与 `authority.lock`
   不是同一把锁；`startup.rs:101` 的 dirty marker 先于 seal 获取，失败路径必然留下
   dirty marker + dirty seal。恢复 attempt 必须按「取 state-dir flock → 验证无存活服务 →
   证据生成 → Authority 接管」排序，任何一步失败都保留现场。

## 影响面

- 用户影响：**持有同一数据卷的用户在异常退出后无法恢复**，只能弃卷或伪造证据；这与「保留数据卷、
  获得可解释、可审计、可验证的恢复结果」的价值目标直接冲突。
- 不受影响：数据本身未损坏。对象、Manifest、WAL、Segment、操作日志结构完整、引用一致，
  没有任何证据表明 ACK 写入丢失。
- 是否可规避：当前版本无。`--reconciled`、改 marker、删 seal 都会破坏 fail-closed 证据链，且
  `--reconciled` 在代码层面还会被 seal 拒绝（见根因 4）。
- **修订/补充（W1-a）**：不只「结构完整」——18/18 个对象正文摘要、root/Manifest/Segment/WAL
  校验和链、平台哈希链均已离线复算通过；两行 ACK 数据位于 WAL 的已提交前缀，尚需 WAL 重放。
## 裁决与范围（2026-11-06，关键）

- **裁决来源**：协调者于 2026-11-06 就两项契约问题请求用户裁决，**用户未作答**；协调者按用户既有
  合同选择更严格/最小的方案。**这不构成任何放宽授权**。
- **证据强度（方案 A）**：本地卷证据证明到「WAL 已提交前缀可重放」。新增
  `durable_prefix_replayed`（`Passed`/`Failed`）；`confirmed_writes_readable` 对 local 记为
  `not_applicable`；`readback_verified=false`；行级回读是恢复后的**强制验收**，不写进证据布尔值。
  依据用户合同②「验证持久状态（所有相关根、Manifest、Segment、WAL、日志证据；失败保留原始现场）」。
  不新增 Go 侧 DEK 释放路径；S3 保留原 `readback_verified` 语义但 P0 不可达。
- **不引入 `--accept-legacy-stop-proof`**：现有现场 `run-a` 保持明确拒绝并原样留证；恢复矩阵全部用
  全新卷。修复前产生、缺 attempt/joined/pid/argv 的旧卷在 P0 内**不能自动恢复**，作为已知限制。
- **严格 joined**：launcher 被杀 / 无 joined 证明 → `OperatorRequired`；不接受 state-dir flock
  作为 terminal 证明。
- **restricted 期 root 发布**：P0 只记录 pre/post root 摘要，不禁止；若 post 与 pre 不同，必须在
  attempt 记录（`post.root`）。
- **版本范围**：仅支持当前 root 版本 5；未知版本 fail-closed。
- **P0 不做**：`local_object_pack`、S3 证据生产、v2 completion journal
  （`PERI_COMPLETION_JOURNAL=1`）、seal v2/后端级 owner lock/跨宿主恢复、v7/v8 旧卷 fixture。
  以上均为 **P0 范围外，fail-closed**。
- **失败 recovery 语义**：写 unclean stop record，不再走 restart-failure 恢复分支
  （`dev.py:2939` 加 `and not project.recovery`）；补回归测试。
- **证据完整性**：不新增密钥管理；若仓库已有 launcher 签名原语则复用，否则以 SHA-256 摘要 +
  Authority 重推导为准。

## 冻结验收判据（实现前写死，不得事后改判）

**通用规则**：每个场景使用全新 run 目录；保留 `recovery/attempt-*`、`plan.json`、
`launcher-stop.json`、`launcher-terminal.json`、`authority.lock`、seal 对象与两份报告；
**任何一项不满足即 P0 未达成，不得用 mock/测试替身宣称通过**。

**判据冻结声明**：本表在实现开始前冻结；实现与独立验证只读本表。任何放宽、删减场景或改判口径
都必须由用户明确批准，并记录在本文的修订中，不能由实现或验证 agent 自行决定。

| # | 场景 | kill/注入点 | 期望决策 | 必须核对的不变量 | 重复 |
|---|---|---|---|---|---|
| N1 | post-ready 写入两行后 `SIGKILL` Authority | 两行 ACK、操作全 terminal 后 | `post_ready_crash` / `start_restricted`，`seal_verified=true`，`replay_policy=never` | 恢复后可读两行；`known=全部操作`、`unknown=[]`；审计链连续；`authority.lock` 仅由真实干净停止变 clean | 5 卷 |
| N2 | pre-ready `SIGKILL`（fresh 无 staging） | authority/platform 启动后、ready 打印前 | `not_announced` → `LauncherRollbackRequired`/`OperatorRequired`，不接管 seal | marker/seal/业务字节不变；plan 记录失败步骤 | 3 卷 |
| N3 | launcher `SIGKILL`，服务存活 | launcher 被杀 | `OperatorRequired`（未 joined / 存活服务） | 不启动 recovery authority；提示先 `SIGTERM`；现场不变 | 2 卷 |
| N4 | recovery Authority 在写 dirty 前失败 | 注入启动失败 | `OperatorRequired`，plan 写出 | seal 不变；attempt 记录失败 | 3 卷 |
| N5 | recovery Authority 已接管 seal、未 ready 时 `SIGKILL` | 接管后 `SIGKILL` | 新 attempt 读新 seal，成功或明确拒绝 | `attempt-2.pre.seal.etag == attempt-1.post.seal.etag`；不重用 evidence | 3 卷 |
| N6 | recovery ready 后 `SIGKILL`（受限窗口） | ready 后 `SIGKILL` | 新 attempt 读当前 seal，成功 | 平台 state/audit 若被 quarantine/checkpoint 则记录 pre/post 摘要；不自动改判 unknown | 3 卷 |
| N7 | 存在 unknown 操作 | 确定性故障注入 | `StartRestricted{pending_unknown}` | unknown 仍列出；干净停止被 `verify_no_unresolved_operations` 拒绝；正常启动仍拒绝 | 2 卷 |
| N8 | evidence 与 seal 不匹配 | 用旧 attempt 的 evidence 或改 etag | `old_authority_term` / seal CAS 失败 | seal/marker 不变；无 clean | 2 卷 |
| N9 | WAL chunk 篡改 | 改一个字节 | Rust 检查失败 | 不启动 Authority；现场不变 | 2 卷 |
| N10 | 审计链篡改/断链 | 改一条记录或删 segment | Go 检查失败 | 不启动；现场不变 | 2 卷 |
| N11 | clean restart 回归 | 正常 clean stop 后重启 | 无需 `--recover` | 新 attempt 文件不阻塞 clean gate；terminal 正常 | 5 卷 |
| N12 | 旧 writer 被拒 | recovery 接管后 | — | `Match(old_etag)` 条件写失败；旧 argv Authority 因 state-dir flock 失败；storage 拒绝旧 epoch | 2 卷 |

### N1 精确断言（新卷版本）

N1 的数值断言以**该新卷自身的** WAL 索引为准；**不得沿用 `run-a` 的 `lsn=4`/`frame_count=4` 数字**。

- `plan.decision == "start_restricted"`、`plan.path == "post_ready_crash"`、
  `plan.replay_policy == "never"`、`plan.seal_verified == true`。
- `storage.wal.commit_lsn == WAL index commit lsn`，
  `storage.wal.frame_count == index commit position.frame_count`；
  Authority 重推导的 `storage_digest` 与 evidence 完全相等。
- `platform.operations.known` 等于场景内全部操作，`unknown == []`；`terminal_sha256` 与恢复后
  operation view 重算一致。
- `attempt.pre.seal.etag` 等于崩溃前 live seal etag；`attempt.post.seal.etag` 与之不同且等于
  恢复后 live seal。
- 干净停止 + 正常启动后，`SELECT id, body FROM recovery_probe ORDER BY id` 精确返回崩溃前写入的行。
- 审计链连续（无缺口/重复），head 匹配 tail；`launcher-stop.json` authority stage `joined=true`。
- `authority.lock` 的 dirty→clean 只能由真实干净停止产生。

## 冻结接口契约

### 摘要与规范化 JSON

- 所有摘要字段（`*_sha256`、`storage_digest`、`platform_digest`、`operations_digest`、
  `terminal_sha256`）统一为 32 字节摘要的小写 64-hex。
- 规范化 JSON 必须是确定性编码：键按 UTF-8 字节序升序；UTF-8 编码、无 BOM；仅允许对象、数组、
  字符串与整数；布尔值在摘要输入中编码为字符串 `"true"`/`"false"`；禁止浮点与 `null`；成功路径的
  `failure:null` 在摘要输入中省略；无多余空白（`,` 与 `:` 后不加空格）；字符串只转义 JSON 必需字符。
- 文件字节摘要（`evidence_sha256`、`plan_sha256`、`stop_record_sha256`、
  `stop_record_archive_sha256`、`stop_sha256`）= SHA-256(原始文件字节)。
- 事实摘要（`storage_digest`、`platform_digest`、`operations_digest`、`terminal_sha256`）
  = SHA-256(规范化 JSON)，输入为对应对象去掉该摘要字段本身（以及成功时为 `null` 的 `failure`）。
- Authority 重推导的 `storage_digest` 必须与 evidence 中的值逐字节相等；比较失败即
  `OperatorRequired`，不接管 seal。

### CLI

- `peri-platform recovery-inspect --state-dir <DIR> --out <FILE>`：只读；成功 `exit 0`，失败非 0
  且输出 `failure` 非 `null`；**绝不**创建/quarantine/truncate，不调用会写的
  `OpenStateStore`/`OpenAudit`/`openOperationJournal`。
- `peri-loom-v1 authority-verify --store <STORE> --state-dir <DIR> --out <FILE>`：取 state-dir
  flock 后只读；成功 `exit 0`，失败非 0；**绝不**写 store/marker/seal；只读打开本地 backend
  （`open_read_only`），不走会迁移 root 的 `from_loaded_local`/`open_local`。
- `peri-loom-v1 authority STORE LISTEN STATE_DIR [--reconciled] [--recovery-evidence PATH]
  [--recovery-plan-out PATH]`：实际用法以 `prototypes/v1/src/service_cli.rs` 为准。
  - `STORE` 为 `s3` 或本地 backend 路径；`s3` 需要 `S3_ENDPOINT`/`S3_BUCKET`/
    `S3_ACCESS_KEY_ID`/`S3_SECRET_ACCESS_KEY`（可选 `S3_REGION`/`S3_SESSION_TOKEN`），
    本地路径由 `LocalObjectStore` 打开。`authority-verify` 与 `authority` 使用同一 `STORE` 解析规则。
  - `LISTEN` 必须是 loopback `SocketAddr`；控制 token 来自 `PERI_AUTHORITY_CONTROL_TOKEN`，
    worker 凭据文件来自 `PERI_AUTHORITY_WORKERS_FILE`。
  - `--reconciled` 不能与 `--recovery-evidence` 同时使用；P0 recovery 只传
    `--recovery-evidence` + `--recovery-plan-out`，`--reconciled` 对脏 seal 继续 fail-closed。

### `storage.json`（Rust `authority-verify` 输出）

```json
{
  "version": 1,
  "kind": "storage_verification",
  "backend": "local",
  "root": {"revision": 19, "incarnation": "<64hex>", "checksum": "<64hex>"},
  "seal": {"present": true, "clean": false, "owner": "<64hex>", "etag": "<64hex>", "sha256": "<64hex>"},
  "manifest": {"generation": 1, "checksum": "<64hex>", "logical_db_size": 4096, "page_count": 1, "segments": {"0": "<64hex>"}},
  "wal": {"index_checksum": "<64hex>", "commit_lsn": 4, "frame_count": 4, "chunks": 4, "receipts_verified": true},
  "counts": {"objects_verified": 18, "blobs_verified": 0},
  "storage_digest": "<64hex>",
  "failure": null
}
```

`failure` 非 `null` 时为 `{"step": "...", "message": "..."}`；失败时 `storage_digest` **必须省略**
（不得写 `null` 或非 64-hex 值），且不得被当作可接管证据。示例中的 `revision 19`、`commit_lsn 4`、
`frame_count 4` 取自 `run-a` 形状；N1 断言必须以新卷实际值为准，不得复制示例数字。

### `platform.json`（Go `recovery-inspect` 输出）

```json
{
  "version": 1,
  "kind": "platform_recovery_inspection",
  "state": {"revision": 11, "checksum": "<64hex>", "floor_revision": 11, "operations_checkpoint": "...", "owned_run_generation": "<64hex>"},
  "journal": {"sha256": "<64hex>", "records": 8, "verified": true},
  "operations": {"total": 5, "terminal": 5, "pending": 0, "known": ["<op-id>"], "unknown": [], "terminal_sha256": "<64hex>"},
  "audit": {"head": "<64hex>", "records": 16, "verified": true, "rotation_pending": false},
  "platform_digest": "<64hex>",
  "failure": null
}
```

`failure` 非 `null` 时同样为 `{"step": "...", "message": "..."}`；失败时 `platform_digest`
**必须省略**，且不得启动 Authority。示例中的 `revision 11`、`records 8/16`、`total/terminal 5`
取自 `run-a` 形状；新卷以现场为准。

### `attempt.json`（launcher 输出，按 phase 原子重写）

```json
{
  "version": 1,
  "kind": "launcher_recovery_attempt",
  "generation": "<owned_stop_proof generation>",
  "attempt": 1,
  "created_at": "<ISO8601>",
  "phase": "prepared|inspected|evidence_ready|authority_starting|authority_ready|stopped|failed",
  "readiness": {"value": "announced|not_announced|unknown", "source": "launcher_attempt|operations_inference|unknown"},
  "pre": {
    "marker": "dirty",
    "stop_record_sha256": "<64hex>",
    "stop_record_archive_sha256": "<64hex>",
    "seal": {"owner": "<64hex>", "etag": "<64hex>", "sha256": "<64hex>", "clean": false},
    "authority": {"pid": 1234, "argv_sha256": "<64hex>", "joined": true},
    "storage_digest": "<64hex>",
    "operations_digest": "<64hex>",
    "known": ["<op-id>"],
    "unknown": []
  },
  "evidence_sha256": "<64hex>",
  "plan_sha256": "<64hex>",
  "post": {
    "seal": {"owner": "<64hex>", "etag": "<64hex>", "sha256": "<64hex>"},
    "authority_pid": 2345,
    "ready": true,
    "root": {"revision": 19, "checksum": "<64hex>"}
  },
  "result": {"outcome": "clean|refused|failed", "terminal_sha256": "<64hex>", "stop_sha256": "<64hex>", "error": "..."}
}
```

`attempt.json` 是 attempt 目录中**唯一可变文件**，按 phase 原子重写；其余文件写后不可变。

`authority-verify` 的 root/namespace 选择、`wal.index_checksum` 的取值语义、`recovery-inspect` 的审计布局与 CLI 参数边界，以「协调者裁决」节的 **D1**、**D3**、**D6** 为准。

## 协调者裁决（2026-11-06，用户未裁决时的更严格默认）

**性质**：协调者就以下 6 项范围问题请求用户裁决，用户未作答；按「用户未裁决时选择更严格/最小方案」写入，
**不构成任何放宽授权**。本节只补充口径与失败方式，**不修改**「冻结验收判据」N1–N12 的任何措辞与断言语义；
两者若冲突，以 N1–N12 为准，并按下面的补充条款口径读取。

- **D1 多库范围**：不为 `authority-verify` 新增 namespace/root 选择参数。
  - 它只接受**恰好一个** `*/authority/root`；发现 0 个或多个时**明确失败**（非零退出 + `failure` 非 `null`，
    `failure` 形状仍是 `{"step": "...", "message": "..."}`，例如 `step=discover_root`、
    `message=expected exactly one authority root, found N`），**不得静默取其一**，也不得按名字排序或任意规则挑选。
  - P0 验收 fixture 必须**单库**（一个 namespace、一个 root）。
  - 多库本地卷的恢复列为 **P0 外已知限制**：不实现、不验收、不宣称支持。
- **D2 `plan.json` 可变性**：允许恢复过程中写两次（pre/final）——pre 在接管前写出（`seal_verified` 尚未确定），
  final 在 seal 校验完成后重写；不要求必须写两次。
  - 两次都必须是**原子私有写**（同目录临时文件 + fsync + rename + 目录 fsync，权限与 `attempt.json` 同规则）。
  - `attempt.json` 仍是 attempt 生命周期的**唯一权威文件**；`plan.json` **不参与任何准入判断**
    （不得据它决定是否接管、lock、隔离或放行）。
  - 这是「冻结接口契约」末句「其余文件写后不可变」的**唯一例外**：该句对 `plan.json` 不再适用，对其余文件仍然有效。
  - 判据只能断言「**最终** plan 存在且顶层字段可稳定读取」；**不得**断言 plan 内容全程不变。N1 的
    `plan.decision`/`plan.path`/`plan.replay_policy`/`plan.seal_verified` 一律按**最终** plan 读取。
  - `attempt.plan_sha256` 是记录该 phase 时对当时 plan 字节的摘要；只有在 final 写入之后记录时，才可断言
    它等于最终 plan 的字节摘要，否则只能当作阶段快照，不得据此反推 plan 内容不可变。
- **D3 `wal.index_checksum` 语义**：冻结为「**有效 WAL 索引 blob 正文的 blake3 摘要（小写 hex）**」，
  与 `Envelope.checksum` 同算法；**不是** blob 身份，**不是** etag，**不是** blob key，**不是** SHA-256。
  - 验证者必须独立解析 root→branch 引用取得有效索引 blob key，读其正文用 blake3 重算后比对：读
    `<namespace>/authority/root` → 取 `branches[<branch>].wal`（`ObjectEntry`）→ 由 `blob` 得物理 key
    `<namespace>/authority/blobs/<blob>` → 读正文原始字节（不规范化、不解码）→ blake3 摘要（小写 hex）
    → 与 `storage.wal.index_checksum` 比对。
  - 额外要求：`storage.wal.index_checksum` 必须等于该 blob 信封的 `checksum`（两者都是正文的 blake3 摘要）。
  - **不得**把 blob key 当作期望值，也不得只比较长度或前缀。
  - 字段名不改（仍为 `index_checksum`），只在此写清语义。
  - 实现现状核对（补充，不改本条语义）：`prototypes/v1/src/authority_rpc/storage_verify.rs:330` 目前填
    `index_checksum = ObjectEntry.hash`，而对象 `hash` 由 `prototypes/v1/src/authority.rs:1171`
    （`upload_entry`）的 `blake3::hash(bytes)` 生成；`prototypes/v1/src/object_store/local.rs` 的
    `Envelope.checksum` 同样是 `blake3::hash(正文)`。因此现有实现与本条冻结语义**一致**。
  - **更正注记（2026-11-06）**：协调者最初把算法写成 SHA-256，属事实性笔误；在**任何**恢复矩阵验证运行
    之前更正为 blake3。N1–N12 断言未因此改变（判据节 SHA-256 前后一致：`76e66012…718f`）。
- **D4 pre-ready 拒绝**：**不需要**产出 `plan.json`。
  - 此类拒绝的冻结判据是「**非零退出 + 明确原因 + 原件不被改写**」。
  - 允许写 attempt 记录与 unclean stop record；**不允许**触碰 authority 存储、marker、seal、platform state/audit。
  - 若该路径仍写出 plan（例如 evidence 校验失败后写拒绝 plan），不得因此判失败；额外产物允许，但仍不得触碰上述对象。
  - 与 N2 的关系（补充条款，不改 N2 措辞）：N2 的「plan 记录失败步骤」按「失败步骤被可核对地记录」读取；若该
    pre-ready 路径未产出 `plan.json`，以 attempt 记录中的失败步骤（`phase=failed` 与 `result.error`/失败 step）
    作为等价载体；N2 的「marker/seal/业务字节不变」不受影响。
  - N4（recovery Authority 在写 dirty 前失败）不受本条影响：该路径仍必须写出 plan。
- **D5 S3 的 `durable_prefix_replayed`**：保持 **fail-closed**——S3 证据缺该字段即判 `Failed`，
  **不为 S3 放宽为 `NotApplicable`**。
  - S3 恢复不在 P0 范围；S3 卷不进入 N1–N12 验收，也不得用 S3 的 `NotApplicable` 或缺省值充当本地卷证据。
  - 本地卷的 `durable_prefix_replayed` 语义仍按「裁决与范围」与 N1：证明「WAL 已提交前缀可重放」。
- **D6 自定义 audit 布局**：不为 `recovery-inspect` 新增 CLI 参数（不加 `--audit-path`、`--layout` 之类）。
  - 布局识别集合固定为两种默认布局：**v1 audit 文件**与 **v2 completion journal**。
  - 其他布局（自定义 audit 路径、混合或未知布局）必须**明确失败**（例如 `step=audit`、`message` 含
    `audit_layout_unsupported`），**不得静默跳过**，不得省略 `audit` 段继续判成功，也不得把 audit 降级为
    「未校验」而让 `platform_digest` 通过。
  - 失败码只能作为 `step`/`message` 的文本约定：`failure` 形状冻结为 `{"step","message"}`，不得为此新增字段。
  - 两条默认路径候选（`<state-dir>/audit/events.json`、`<state-dir 父目录>/audit/events.json`）同时存在时，
    仍按 `ambiguous audit chain location` **明确失败**，不得任选其一。
  - 与 P0 范围的关系（补充条款）：v2 completion journal 在 P0 内按「裁决与范围」fail-closed；现有实现
    （`recovery_inspect.go` 对 `completionJournalVersion` 的拒绝）属**明确失败**，不是静默跳过。N1–N12 只使用
    v1 audit 布局；v2 的读取实现不在 P0 验收范围。

## 设计摘要（供实现与独立验证 agent 读）

### 职责归属

- **launcher（`prototypes/v1/platform/dev.py`）**：负责启动事实、attempt 生命周期、证据合并与落盘；
  不解释 storage 内部结构，只编排与记录。
- **Go `recovery-inspect`（新增）**：只读解码 `state.json`/floor/journal/audit/operations，
  输出 `platform.json`；不得复用会写的 `OpenStateStore`/`OpenAudit`/`openOperationJournal`。
- **Rust `authority-verify`（新增）**：只读校验 root/manifest/segment/WAL/seal，输出 `storage.json`；
  取 state-dir flock，使用 `from_loaded_read_only` + `open_read_only`，不得写 store/marker/seal。
- **Authority 启动**：取 state-dir flock 后**重新推导 StorageFacts**，与 evidence 的
  `storage_digest` 比对，再 `evaluate` → plan → 写 dirty marker → `Server::bind` → seal CAS。
  Authority 是 storage facts 的最终权威；launcher 的 `storage.json` 只是可审计的输入副本。

### 数据流

1. `SIGKILL` Authority。
2. `dev.py --recover` 取 `launcher.lock`。
3. 验证无存活 platform/worker/authority（state-dir flock + 进程/端口检查）。
4. 读 `launcher-startup-attempt.json`、`launcher-stop.json`、`topology.json`。
5. 运行 Go `recovery-inspect` → `platform.json`（只读）。
6. 运行 Rust `authority-verify` → `storage.json`（只读，持 state-dir flock）。
7. launcher 合并 + 落盘 `recovery/attempt-N/evidence.json`。
8. 写 `attempt-N/attempt.json`（phase=`evidence_ready`）。
9. 启动 Authority，带 `--recovery-evidence`、`--recovery-plan-out`；Authority 重推导、比对、
   evaluate、写 pre-seal plan、写 dirty marker、bind、seal CAS、写 final plan、ready。
10. launcher 记录 phase=`authority_ready` + post seal owner/etag/sha + post root。
11. 启动 platform（`PERI_RECOVERY_ONLY=1`）→ `/v1/databases/status`。
12. 操作员 `SIGTERM` → 干净停止 → Authority 写 clean marker + clean seal。
13. launcher 写 `launcher-terminal.json`（仅真实干净停止）。
14. 正常启动 → worker 用 DEK 重放 WAL → 客户端读回 ACK 行。

### readiness 决策

| 情况 | 判定 | source |
|---|---|---|
| attempt 存在、签名/generation 合法、`ready==true` | `announced` | `launcher_attempt` |
| attempt.ready==false，但 Go 报告有 `source=="gateway"` 的 SQL 操作 | `announced` | `operations_inference` |
| attempt 缺失/损坏，但有 gateway SQL 操作 | `announced` | `operations_inference` |
| attempt.ready==false 且无 gateway SQL 操作 | `not_announced` | `launcher_attempt` |
| attempt 缺失且无 gateway SQL 操作 | `unknown` | `unknown` |

### attempt 目录

`<run>/recovery/attempt-0001/{attempt.json,storage.json,platform.json,evidence.json,plan.json,result.json}`；
目录 0700、文件 0600；全部 `atomic_private_json`（临时文件 + fsync + rename + 目录 fsync）。
`attempt.json` 按 phase 原子重写，是唯一可变文件；其余写后不可变。

### launcher 关键改动点

- `1175-1176`：`recover_interrupted_startup` 对 `ready=true` 返回 `False`。
- `1403-1451`：S05 硬拒绝改调 `prepare_post_ready_recovery`。
- 新增 `verify_no_surviving_services()`。
- `2572`：recovery argv 增加 `--recovery-evidence` 与 `--recovery-plan-out`。
- `2553-2603`：记录 attempt phase/失败原因/post 摘要。
- `2690-2694`：先 `write_startup_intent(ready=True)` + fsync，再 print。
- fresh 分支 `2364-2365` 后建立 startup_intent（补 `launcher-startup-attempt.json`）。
- `2433-2447`/`2466-2471`：记录 commands/seal。
- `2745-2751`/`2764-2807`/`2719-2734`：记录 `pid`/`argv_sha256`/`joined`。
- `2939`：加 `and not project.recovery`。
- `658-700`：抽出 `classify_operations(state)`，与 clean gate 共用。
- `214-246`：保留 envelope `etag`（非 pack 模式）。

### Phase 1 文件清单（实现用；本文只列清单，不改代码）

- Rust 新增 `src/authority_rpc/storage_verify.rs`、`storage_verify_tests.rs`；改
  `recovery.rs`（v2 字段、`durable_prefix_replayed`、`storage_matches_evidence`、local
  `confirmed_writes_readable=N/A`）、`startup.rs`（lock/decide 拆分、plan 0600 原子写）、
  `seal.rs`（`observe` 去掉 `#[cfg(test)]`）、`authority.rs`（`from_loaded_read_only`）、
  `object_store/local.rs`（`open_read_only`）、`service_cli.rs`（`authority-verify` 子命令）。
- Go 新增 `platform/recovery_inspect.go`、`recovery_audit_readonly.go`、
  `operation_journal_readonly.go`、`cmd/peri-platform/main.go` 子命令 + 测试。
- Python 改 `platform/dev.py`，新增 `platform/tests/dev-recovery.test.py`、
  `platform/tests/recovery-post-ready.py`。

## 剩余风险与未测量项

- 修复前产生、缺 attempt/joined/pid/argv 的旧卷（含 `run-a`）在 P0 内不能自动恢复；保持明确拒绝
  与现场。
- 证据内不做引擎级重放/行级回读；行级只在恢复后验收，未证明真实掉电语义。
- etag 真伪不可离线重算；生产 KMS/lease 路径未覆盖。
- S3、多 Authority/HA、pack 模式、v7/v8 旧卷、v2 completion journal 未覆盖。
- 未新增证据签名密钥管理；若复用既有签名原语，需在实现记录中写明验签方与失败语义。
- 恢复期 root 发布只记录不禁止；若 post 与 pre 不同，必须可审计。
- 用户未对两项契约问题作答；本文件的选择是更严格默认，不是放宽授权。

## 修复方向（原始草案，保留作追溯）

> 以下为 2026-11-06 首次分析时的分层草案；**已被「裁决与范围」「设计摘要」取代**，
> 保留用于追溯，不作为实现契约。

1. **证据生产者**：launcher 在崩溃现场生成并签名 `RecoveryEvidence`——
   `readiness` 取 `launcher-startup-attempt.json`、`previous_authority` 取 seal `owner`/`etag`、
   `local_process` 取 joined 退出与 argv 摘要、`operations` 取 operation journal/audit/floor/root、
   `known/unknown` 取自操作日志、`readback_verified` 必须由真实回读置真（不得默认 true）。
   **修订（2026-11-06 裁决）**：原文「`readback_verified` 必须由真实回读置真」已被方案 A 取代—
   local 记 `not_applicable`、`readback_verified=false`，行级回读作为恢复后的强制验收，
   不写入证据布尔值；理由见「裁决与范围」。
2. **可重入的恢复尝试**：持久化 attempt（阶段、决策、plan 哈希），任意阶段再崩溃后可继续或安全拒绝；
   `run_recovery` 改为透传 `--recovery-evidence` / `--recovery-plan-out`。
3. **运行资格**：恢复运行后由 Controller 重建合法 Placement/Lease，保持数据身份连续；
   **不得通过修改 generation 或伪造正常停止来解除隔离**。
   **修订（2026-11-06 范围裁决）**：P0 的验收闭环不依赖 Controller 重建 Placement/Lease；
   恢复期以 `PERI_RECOVERY_ONLY=1` 受限只读启动、操作员干净停止、再正常启动为准。
   Controller 重建属后续阶段，P0 范围外，fail-closed。
4. **独占接管加固**：seal v2 / 后端级 owner lock（现有证据支持需要 `authority.lock` 之外的后端级锁），
   用于跨宿主与 S3 场景；本地文件锁不延伸到远端在途请求。
   **修订（2026-11-06 范围裁决）**：seal v2/后端级 owner lock/跨宿主恢复为 **P0 范围外**，
   保持 fail-closed；P0 只加固本地 state-dir flock 与 seal CAS。

## 验收标准（原始草案，保留作追溯）

> 以下为首次分析的验收草案；**已被「冻结验收判据」N1–N12 取代**，冲突时以 N1–N12 为准。

1. 重跑本文复现步骤：`--recover` 进入 `PostReadyCrash`/`StartRestricted`，服务以受限模式启动，
   `/v1/databases/status` 显示数据身份连续；两行 `recovery_probe` 可按主键回读且内容匹配。
2. 已 ACK 的写入在恢复后仍存在；`unknown` 操作保持 pending，**不被改判为成功、不自动重放 SQL**。
3. 旧 Authority 的写入被存储层拒绝（fencing 生效），拒绝理由是确定的，不是超时推测。
4. 恢复过程中再次 `SIGKILL`：再次 `--recover` 能继续推进，或以明确理由安全拒绝；两种情况下现场不被改写。
5. 每个阶段都留下可审计记录（attempt、决策、plan、执行结果），失败时原始证据字节不变。
6. 上述任一条未满足时，必须明确报告「P0 未达成」，不得用测试替身或 mock 证据宣称通过。

## 未完成核查（2026-11-06 修订）

- **内容级校验（已完成，W1-a PASS）**：原文「尚未用 Rust 侧 blake3 重算每个 `*.obj` 的正文摘要，
  与 envelope `checksum` 及 root 引用 `hash` 对比；也尚未校验 4 个 WAL chunk / 2 个 Manifest /
  Segment 的内部提交指针」已被 W1-a 取代：18/18 对象正文 blake3 = envelope `checksum`；
  root/Manifest/Segment/WAL 的引用与校验和链、`receipts`/`receipt_digests` 全部通过。
- **行级回读（已定性，未做引擎级重放）**：原文「Manifest generation 1 已有 segment 与
  `logical_db_size 4096`，但 `applied_lsn 0` / `frame_count 0`，尚未确认两行 INSERT 是否已装进
  segment、能否离线读出」已由 W1-a 回答：两行**不在 Segment、不在 manifest 已应用镜像**，
  只存在于 WAL（lsn3/frame3 首次出现 rowid1；lsn4/frame4 含 rowid1+2）；离线解密 + btree 解析
  确认 rowid 1/2 与文本正确，但**引擎级重放未做**，必须由恢复后的正常启动完成。
- **未执行**：掉电/引擎崩溃、真实 v7/v8 旧卷、长期容量测试、跨宿主/S3 恢复。
- **新增未验证项（W1-a/W1-b）**：客户端 ACK 回执（probe stdout 未留档）、etag 真伪（不可离线重算）、
  生产 KMS/lease 路径、`RecoveryEvidence` 的端到端生产（W1-b 确认当前无生产者）。

## 不在本 issue

- 不实现 seal v2 的完整跨宿主协议与 S3 后端 owner lock（第 4 层单独评审；P0 范围外，fail-closed）。
- 不修改 Turso root/WAL/Manifest 格式，不引入行级 MVCC。
- 不把 Go 操作日志当作业务提交证明（ACK 必须建立在 Rust/存储层的耐久提交上）。
- 不涉及性能优化；已有的性能收益保持不变，性能工作转为回归门禁。
- **P0 明确不做**：`local_object_pack`、S3 证据生产、v2 completion journal
  （`PERI_COMPLETION_JOURNAL=1`）、v7/v8 旧卷 fixture；以上均 fail-closed，不在本 issue 内实现。

## 现场与证据留存

- 崩溃现场：`/private/tmp/peri-r75/run-a`（含 `backend/`、`platform/`、`audit/`、`launcher-stop.json`、
  `topology.json`、`owned-proof/`）。**禁止就地写入**；需要实验时复制到新目录。
- 2026-11-06 只读核实：`run-a` **没有** `launcher-startup-attempt.json`，也**没有** `recovery/` 目录；
  与「fresh run 不建立 startup attempt」的事实一致。`run-a` 按裁决继续保持明确拒绝，不做兼容性改写。
- 客户端：`/private/tmp/peri-r75/probe.py`（`write`/`read`/`ping`）。
- 注意：`launch.json` 含明文认证凭据，**不得复制到文档、日志或提交**。本文件任何版本都不得
  包含任何凭据值；需要引用时只写路径名与 `<REDACTED>`。
- `run-a` 的 `launcher-stop.json`、`authority/authority.lock`、`launcher-startup-attempt.json`（如有）
  与 `--recovery-plan-out` 的 JSON 应在每轮实验中一并采集归档；P0 验收场景按「冻结验收判据」的
  通用规则保留 `recovery/attempt-*`、`plan.json`、`launcher-terminal.json`、seal 对象与两份报告。

## 验证结果（2026-11-06）

**总体判定：PARTIAL —— P0 未达成，不得宣称通过。**

本节只汇总三份独立验证报告与 N12 旧 epoch 定向验证的验收事实（只读引用，原报告字节未改），
不修改上文任何冻结判据、裁决或接口契约，也不放宽任何断言；与「冻结验收判据」冲突时一律以
N1–N12 为准。

### 1. 判据未被事后修改

- 判据节第 363–403 行（含末尾空行）SHA-256：
  `76e660121cee6ed497113a1e6dc5321f3b4c86a911d7ad94f03e6c490446718f`；本节追加前后一致。
- 同一区间在 `896fbcf`（冻结判据）、`982916c`（D3 更正）、`34f2c91`（当前 HEAD）三个提交中哈希完全一致。
- N12 判据行位于 `:385`。
- 追加前全文件 SHA-256：
  `c4faadb1c58c745b1c27928713b7e30ffb211b15806db1b975996881e21af126`（734 行）。

### 2. 场景结果

| 场景 | 冻结要求 | 实际 | 结果 | 来源 |
|---|---|---|---|---|
| N1 post-ready 两行 ACK 后 SIGKILL Authority | 5 卷 | 5 卷 | **PASS**（57 项检查/卷，`failed=[]`） | g2a §4 |
| N2 pre-ready SIGKILL | 3 卷 | 3 卷 | **PASS** | g2b §5 |
| N4 recovery Authority 写 dirty 前失败 | 3 卷 | 3 卷 | **PASS** | g2b §5 |
| N5 接管后未 ready 时 SIGKILL | 3 卷 | 3 卷 | **PASS** | g2b §3 |
| N6 recovery ready 后 SIGKILL | 3 卷 | 3 卷 | **PASS**（34 项检查/卷） | g2a §5 |
| N11 clean restart 回归 | 5 卷 | 5 卷 | **PASS** | g2b §5 |
| N12 旧 argv flock + 旧 etag 拒绝（seal/marker 不变） | 2 卷 | 2 卷 | **PASS**（E2E 2/2） | g2b §4 |
| N12 storage 拒绝旧 epoch | 2 卷 | 0 卷（目标卷未注入） | **UNVERIFIED** | W1-i |

- 本节只汇总这三份报告覆盖的场景；N3、N7–N10 不在这三份报告范围内，本节既不据此判 PASS
  也不据此判 FAIL。
- N12 整体按 g2b 判为 **PARTIAL**：三条并列不变式中两条 E2E 通过，第三条仍为 UNVERIFIED。
  **不得把 N12 记作整体 PASS。**

### 3. 来源报告与哈希

| 报告 | SHA-256 | 覆盖 |
|---|---|---|
| `.peri/plans/p0-recovery-g2a-verification.md` | `602595fbabda5d92f1525697c9f8722f0c92c84156c2c39bb3ac97256b8b6f29` | N1（5 卷）、N6（3 卷） |
| `.peri/plans/p0-recovery-g2b-verification.md` | `424bb97f1a8250bf10f767514cd88562821c038b4bb036001e2a1e1ebc3e6285` | N5、N12 与 N2/N4/N11 回归 |
| `.peri/plans/n12-epoch-verification.md` | `16b2483a348969976fb214a6556296386d312809cb4bdd38a99ba3bfff8f18ac` | W1-i：N12 旧 epoch 定向验证 |

前两份哈希与任务书给定值一致（本轮复核）。第三份任务书未给哈希，上值为本轮计算。
本轮未修改任何一份报告。

### 4. g2a 关键断言与数字（N1 5 卷、N6 3 卷）

N1（每卷 57 项检查、5 卷 `failed=[]`，卷目录 `/private/tmp/peri-g2a-n1-{1..5}`）：

- `plan` 四字段 5/5：`decision=start_restricted`、`path=post_ready_crash`、`replay_policy=never`、
  `seal_verified=true`。
- `storage_digest` 五卷各自独立重算，且 attempt.pre == evidence == storage == 独立 `authority-verify`：

| 卷 | `storage_digest` |
|---|---|
| n1-1 | `5fd521724034dc7caf3e756f00a934b2ee1576798b315e533bf68b52677a5b01` |
| n1-2 | `b1953f417029b6e44b62926a330881d766f8e23c91653a5315627c3f7cabe47a` |
| n1-3 | `d8d3cbcd3f42b9ff52ffe874c44f326c5d03a0934b971b0ff7da9e1d04b30c32` |
| n1-4 | `6028fc25865dfbfe0880c541461b283423738f7211a00e41e9e418b921775fc2` |
| n1-5 | `ac926caea0239cfc36ce5fe7d5a0b63b6c24c8597ce66c65a799de00dd93d7b1` |

- WAL：每卷 `commit_lsn=4`、`frame_count=4`，由该卷自身
  `root → branches.main.wal → authority/blobs/<blob>` 独立解码所得；五卷 `index_checksum` 互不相同
  （`a25f4d0c…`、`2eec0b8b…`、`6e985fa5…`、`41935237…`、`9846682a…`），证明逐卷读取而非沿用历史数字。
- operations：`known=5`、`unknown=[]`（恢复前后一致，`terminal_sha256` 相同）。
- 审计链：15 → 17 条，崩溃态与恢复后两次 `verified=true`；恢复只追加 2 条。
- `authority.lock` 时间线：ready 前 dirty → crash dirty → recovery ready dirty → **干净停止后 clean**
  → 正常启动 dirty → 正常停止 clean。
- 读回：`[[1,"ack-before-crash"],[2,"second-row"]]`（5/5）。
- `attempt.pre.seal` == 崩溃前 live seal（kill 前 / kill 后 / attempt.pre 三处 owner/etag/sha256 全等）；
  `attempt.post.seal` 与 pre 不同，且 == 恢复 ready 时 live seal == 独立 `authority-verify`。
- `launcher-stop.json` authority stage `joined=true`、`exit_code=0`、`ack=true`。

N6（3 卷，卷目录 `/private/tmp/peri-g2a-n6-{2,3,4}`）：

- `attempt-2.pre.seal`（owner/etag/sha256）== `attempt-1.post.seal`，3/3 全等。
- evidence 未复用（`previous_authority` 与 `local_process` 均已更新）。
- 平台 state revision/floor/checkpoint 11 → 13；audit 15 → 17；无 quarantine 文件。
- `known=5`、`unknown=[]`，`terminal_sha256` 前后完全一致（未改判）。
- 两行读回一致；干净停止 `joined=true`。

### 5. N1 n1-4 `post.seal.etag` 报告差异的定性

- 结论：**笔误，不影响 N1 断言；N1 该条 PASS 成立。**
- 依据（报告 SHA-256 `602595fb…`）：第 210 行（attempt-1 ready 阶段）与第 218 行（post 断言表）
  对 n1-4 均记 `dddc5b47…a4b9ce84`，全文不存在「→实际」之类的替换标记；第 218 行标注「三处相等」，
  按同表 N1-1 的完整表述，即 post.seal 的 owner/etag/sha256 与 ready 时 live seal 完全相等，
  并与独立 `authority-verify` 报告一致。
- 因此该值唯一、与 attempt 记录及独立 ready-verify 同值，不存在两个互相矛盾的 etag；
  「post 与 pre 不同且 post 等于 ready 时 live seal」的 N1 断言成立。

### 6. g2b 关键断言与数字（N5、N12 与 N2/N4/N11 回归）

N5 3/3：

- attempt-1：`phase=failed`、exit 1、`plan.seal_verified=null`（pre-seal plan，证明未 ready）、
  `post.ready=false`、attempt-1 五文件不可变。
- attempt-2 `pre.seal` 与 attempt-1 `post.seal` 的 owner/etag/sha256 **全等**：
  - n5-1：owner `795a3daee277974f677e7b34c2745cc6f523bc7b708c6ac84bb67374b42cf0dc`、
    etag `431a6f2a8e9ff1d88fe36c88a7194df54735b8954d2791263b7f82c550e97ae1`、
    sha256 `fc8d322aa1e4e08c875fa03153429400af234a10fecd8bdd7759ec41a327912d`。
  - n5-2：`97c7d5b3…` / `50c07689…` / `3206c155…`；n5-3：`d20ad9ea…` / `83bbda54…` / `dfa4f8c2…`
    （报告 §3 给出完整值）。
- evidence 未复用（n5-1 `a7f0e9…` vs `0d85f9…`）；attempt-2 `phase=stopped`、`result.outcome=clean`、
  recovery ready 后干净停止 exit 0。

N12 E2E 2/2（判据 `:385`；旧 etag 探针在隔离副本上运行）：

- 旧 argv Authority：exit **1**，
  `authority state directory already exclusively locked: lock acquisition failed because the operation would block`（2/2）。
- 旧 etag evidence：exit **1**，
  `authority seal owner/etag changed after the recovery evidence was produced`（2/2）；
  plan `start_restricted`、`seal_verified=null`。
- seal 文件 SHA-256 前后不变（n12-1 `67a5f691…`、n12-2 `6d2340f2…`）；marker `dirty→dirty`。
- 边界：旧 etag E2E 只覆盖 `seal.rs:86-93` 的 expectation 检查，不覆盖 `seal.rs:114-119` 的字面
  `PutCondition::Match(previous.etag)`。

N12 第三子项（storage 拒绝旧 epoch）：**UNVERIFIED**（详见第 7 节）。

N2 3/3：

- pre-ready SIGKILL（签名 startup intent `ready=false`），recovery 按 `not_announced`/`refused` 处理：
  exit 1、`attempt.phase=failed`、`readiness=not_announced`、`outcome=refused`。
- seal/marker/backend 全部不变；未启动 recovery Authority。
- 无 `plan.json`（Authority 未启动），失败步骤记录在 `attempt.result.error`——按协调者裁决 D4 属等价载体。

N4 3/3：

- 篡改 `evidence.storage_digest` 首字符，真实 Authority 在 storage 复算阶段拒绝：
  `authority storage facts do not match the recovery evidence`；plan `operator_required`，
  失败步骤 `storage_evidence_match=failed`。
- seal 文件 SHA-256 前后相同；marker `dirty→dirty`；`backend_unchanged=true`；launcher exit 1。
- 注入副作用已记录：`attempt.evidence_sha256` 绑定的是篡改前的 evidence 文件，与被篡改文件当前
  哈希不等，属注入本身造成，不是产品行为。

N11 5/5：

- 3 卷纯 clean restart + 2 卷植入真实 attempt 副本（来自 n5-1 的 `attempt-0001/0002`）。
- 均无需 `--recover`、两行可读、正常 ready（非 recovery 服务）、干净停止、植入文件未被改写。

### 7. N12 旧 epoch 子项（W1-i）详细事实

- 目标卷：`/private/tmp/peri-g2b-runs/n12-1`、`n12-2`。两卷 WAL 索引 `epoch=1`、`commit_lsn=4`、
  `frame_count=4`，`epoch>0` 前提成立；两卷 `authority/authority.lock` 均为 `clean`。
- 目标卷只读比对前后完全不变：18 个 `.obj`、0 新增 / 0 删除 / 0 内容变化；root 与 wal/index 的
  envelope checksum 与文件 SHA-256 均不变：

| 卷 | root envelope checksum | root 文件 SHA-256 | wal/index envelope checksum | wal/index 文件 SHA-256 |
|---|---|---|---|---|
| n12-1 | `6aea7a7209d8d903e8d132e6da217890349c02c39c0689f75383fab44a2e3a25` | `5003da451b6e772ff506247976afe744298e98a80e1ae1d7b51c9f10e38490a6` | `a78e64eed6d1291145405d37de8a97b3a65534eb371809382dc99347142296a2` | `d58539be9b85c1efc9a0fd04fe205ad36446010e77bc673ccf78d32183c6f9fe` |
| n12-2 | `459a6aeeb5f7f13dd2d6b1d4d5ea4b903bdf21ce90ab08bdd6f7b121c4b8c07c` | `fccd00a42ff2b647403762c873fd81f36849c5567fb935fbceb1d842645d30a4` | `a2decde5b9c0714c46e471b9e76da8005e0a698ba356aa75c4b47d1779851e15` | `5562cd5b38f010100b18984d36c8e35ba61f9a65bd38caaf58d6d61cbe1c9d55` |

- **任务书指定的 `exec` 入口（字节一致副本预演）**：exit 1，
  `SQL execution not entered: prepare remote SQL statement: Parse error: no such table: recovery_probe`；
  写入 +2 对象（`local_default/demo/HEAD`、
  `local_default/demo/manifests/5ecfec6d47e0bbf8dff403d038dc74186539ba79b86cf56125c62fa1d16f86e8`），
  原 18 个对象不变、root/wal checksum 不变。说明 `exec` 不读 authority WAL 索引（plain store 无
  `wal/index`），**不是正确注入入口**。
- **真正到达 WAL floor 的 `branch-exec`（字节一致副本预演）**：exit 1 `stale WAL epoch`（拒绝成立），
  但先写 root reader pin：root revision 19→23；n12-1 envelope checksum
  `6aea7a72…`→`d68155336be8a53397268d4765a153f10181299ccd14b4dd109bad869970dc6a`、
  文件 SHA `5003da45…`→`2da923a8…`；n12-2 `459a6aee…`→
  `701712f261729477fb1a8d9f3bc31b0cfd8fbe4a89df0ef7c75ab57a08e4d9f4`、
  文件 SHA `fccd00a4…`→`d230f29f…`；wal/index 不变、无文件增删。违反「root 完全不变」，
  **因此未在目标卷执行**。
- 目标卷未被本轮修改；`stale WAL epoch` 只在字节一致副本上复现。
- 结论：N12 第三子项 **UNVERIFIED**，不得以副本结果冒充目标卷 PASS，也不得改写成 PASS。

### 8. 未闭合项

1. **N12「storage 拒绝旧 epoch」目标卷 E2E 注入缺失**：没有同时满足「到达 WAL floor」与
   「root 字节不变」的零凭据入口；该项保持 UNVERIFIED。
2. **被取代的 lease epoch 未覆盖**：只覆盖「持久 WAL 索引 floor 拒绝更旧 epoch（0）」，不覆盖被取代的
   lease epoch。
3. **ownership/lease 身份层只有机制级单测**：`local_binding_rejects_wrong_epoch_namespace_and_stale_wal`
   属 unit 级证据，不能替代 E2E 旧 epoch 写入。
4. **真实掉电 / 机器崩溃未测**：所有 kill 均为进程级 `SIGKILL`，页缓存与设备屏障语义不在本轮范围。
5. **g2b 未重跑 Rust/Go 全量**（本轮无代码变更，g2b 只跑定向 `--lib` 子集与定向用例）。g2a 跑了
   Rust `--lib` 与 Go 全量：Rust 697 passed / 1 failed / 10 ignored，失败为 fd 上限环境问题
   （`ulimit -n 92160` 后单跑通过）；Go 全量通过；Python launcher 的失败集合与父提交 `982916c`
   逐条相同。
6. **N12 字面 `Match(old_etag)` 分支仍无仓库单测**：只有真实二进制的并发接管探针（20 次：20/20
   恰好 1 个存活 + 1 个非零退出，19/20 stderr 为 `object store precondition failed`，1/20 因读到
   dirty seal 被拒）；现有 seal 单测覆盖的是 `mark_dirty` 的 CAS 与 expectation 检查。
7. **g2a 自述残留**：post 绑定的窄竞态窗口未做故障注入；
   `authority backend changed during post-recovery verification` 分支只经代码审阅；
   N6 的非空 `unknown` 分支未被构造（场景内 `unknown=[]`）。
8. **g2b 自述流程偏差**：4 个被丢弃注入样本的运行目录未按「全部保留」纪律保留，关键事实来自当时的
   工具输出。

### 9. 合入判断（协调者裁决；用户未裁决，按更严格默认）

- **实现分支可以合入 `main`，但 P0 保持 PARTIAL**：合入不等于 P0 通过，也不等于 N12 全部通过。
- **合入由后续独立任务执行；本任务不 merge、不 push、不打 tag。**
- 理由：所有能在不改写卷的前提下注入的恢复/拒绝场景通过（N1 5/5、N2 3/3、N4 3/3、N5 3/3、
  N6 3/3、N11 5/5、N12 两条 E2E 2/2）；N12 第三子项是**证据注入路径缺失**，不是实现缺陷；
  但该缺口必须保留 UNVERIFIED 并列入发布说明，不得据本节宣称 P0 达成。
- 本判断不构成对冻结判据的放宽授权；N12 判据原文与「storage 拒绝旧 epoch」的断言均未修改。

### 10. W1-i 边界声明（原样引用，不得改写为 PASS）

> 本条只证明「持久 WAL 索引 floor 拒绝更旧 epoch（0）的实际写入尝试」；**不**覆盖「被取代的 lease epoch」、**不**覆盖 ownership/lease 身份层，二者只有机制级单测。
>
> 补充（本轮事实）：上述「拒绝」在目标卷上未执行，仅在字节一致副本上以真实二进制复现；目标卷保持未修改。因此本报告不能宣称 N12 旧 epoch 子项 E2E PASS。
