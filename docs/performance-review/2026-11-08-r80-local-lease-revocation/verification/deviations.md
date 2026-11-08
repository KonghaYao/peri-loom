# R80 独立验证：偏离记录

本文件记录与 `gate0.md` / `adversarial.md` / `criteria.json` / `protocol.md` 的所有偏离。
未修改任何冻结文件。

## 1. 栈形状

- `gate0.md` 写「单 worker、单库」。`dev.py` 的 `launch.json` 校验强制 `worker-a` 与 `worker-b`
  同时存在（`dev.py:348`），因此**每次启动都是 2 个 worker**；目标库落在 `worker-a`，`worker-b`
  只作为控制面 failover 的目标。`polled` 实测恒为 1（只有持有库的 worker 有 handles/resident）。
- `gate0.md` 的 `--tls=false` 不是 `dev.py` 的合法参数（`--tls` 是 `store_true`）；使用默认值
  （TLS 关闭），与 `protocol.md` 的「TLS 关闭」一致。
- 端口：21800–21815，避开 19600–19719 / 20101–20108 / 20301–20308 / 21400–21647。
- 每个栈独立 run dir、独立端口、重新 seed；未触碰容器 `peri-r71-diag`，未重启 Docker daemon。

## 2. 崩溃恢复的直接重启

`dev.py` 按设计拒绝复用 unclean run dir（`launch.json` / dirty marker / 无 S05 evidence）。
CR-1/2/3/4 需要杀死 worker 或 platform 后再起，因此使用：

- `verification/scripts/restart_worker.sh`：从 `launch.json` / `platform.json` 复现 worker 的 argv
  与全部环境（token 不落盘、不打印），重启单个 worker；
- `verification/scripts/restart_stack.sh`：CR-3 需要整栈重启（authority + platform + 两个 worker）。

**已知限制**：直接重启的 worker 没有 launcher 的 owned-stop identity proof，因此 `dev.py` 的
clean gate 判 `worker-a exited without a clean proof`。所以 CR-1/CR-4 的 `launcher-stop clean`
断言**在该构造下不可满足**，记录为 PARTIAL，而不是候选缺陷。

## 3. 周期选择

- G0-1/2/5/6 与 G0-3 的 C 臂使用 `interval=1000`（默认）或 `0`（关闭），符合判据。
- **G0-3 / AM-1 / AM-2 / AM-11 / CR-2 / CR-4 使用 `period=50 ms`**：在默认 1000 ms 下，控制面
  自己的 placement 检查（409 `placement_unavailable`）在 0.23–0.79 s 内先于 worker 复核拒绝请求，
  worker 的 `outcome=revoked` 行不会出现（实测见 `gate0/raw/g0-3-revoke-period1000-masked.json`）。
  50 ms 是判据允许的最小周期，用来让 worker 路径在控制面之前生效、可被观察。
- 这不改变候选的默认值，也不构成性能测量。

## 4. 对抗矩阵的构造限制

- **AM-3 / AM-4**：`renew` 直接打在 authority 上（判据允许），worker 不收到 `renew_lease`。
  控制面每秒 reconcile 一次，发现自身续租被 fence 后会 **re-grant（epoch+1）**，因此观察窗口只有
  ~1 s，之后会话被 `session_moved` 合法迁移。AM-4 的「无会话丢失」在该构造下不可满足。
- **AM-6**（authority 重启）：SIGKILL authority 后，裸重启被既有恢复门拒绝：
  `authority recovery operator_required: path=Unclassified; failed: recovery_evidence
  (dirty marker without a readiness record or stop proof)`。`dev.py --recover` 以 SQL 关闭模式启动，
  无法执行该用例需要的读。记为 UNVERIFIED，不伪造。
- **AM-7**（quarantine）：Rust 级钉住用例通过；另有一次**非计划内**的真实 quarantine（authority
  在 fd 上限 256 下 EMFILE → `mutation_uncertain` → `namespace_blocked`），作为旁证记录在
  `crash-recovery/raw/emfile-quarantine-authority.log`。
- **AM-11**：原生 `/v1/sql/cursor/start` 只经 Hrana 适配器可达，改用 Hrana JSON cursor
  （`/db/<ns>/<db>/<branch>/v3/cursor`，harness 的 `HranaClient`）。第一次构造用了不存在的列
  （`SELECT id` 于 messages），首帧即 `sql_error`，该次数据保留为 `AM-11-bad-sql-construction.json`，
  不作为结论。
- **AM-12** 的「失效恰好落在提交期」需要 gate 住 `append_wal` 的探针构建，本段未构造；只验证
  失效后的写被确定性拒绝。

## 5. 环境与工具

- 初始几个栈沿用 shell 默认 fd 软上限 **256**；一次 authority EMFILE 触发 `mutation_uncertain`
  → `namespace_blocked`（见上）。此后 `stack.sh start` 统一 `ulimit -n 92160`。受影响的栈
  （run-s8c）的隔离数据作为 AM-7 旁证，不作为候选失败。
- `cargo clippy --all-targets --no-deps -- -D warnings` 在本树上有缓存（0.33 s），退出码 0；
  源码未变，缓存命中有效。
- Python 3.14.7，无 numpy/scipy；统计只用了标准库。
- 观测器：Gate 0 栈开启 `PERI_DIAG_SLOW=1 / PERI_DIAG_DIR / PERI_DIAG_RPC_LINK=1 /
  PERI_NATIVE_GATE_TRACE=1`；CR 栈除 run-s9 外关闭。**本段未执行任何性能 A/B**。
- 未采集：worker/authority CPU core-seconds、内存、`retirement_health`、deferred close 的
  `pending close` 计数（只看了 `session_seats`/`active_permits`/`unknown_held_permits`/
  worker `sessions`）。
- 线程计数（G0-5）：`ps -M` 计数随诊断线程与运行时线程池波动（parent diag-on 5，candidate
  diag-on 6，candidate diag-off 4），不足以单独证明「没有新线程」；结论依据是 diff 中没有任何
  `thread::spawn`，复核跑在既有 watchdog 线程上。

## 6. 未运行的部分

- 性能 A/B（A/C/F 三臂）、retention、`verdict.json`/`retention.json`：不在本段职责内。
- CR-1/2/4 的 `launcher-stop clean`：见 §2。
- 真实掉电/机器崩溃：未测（与 R37/R71 相同的边界）。
