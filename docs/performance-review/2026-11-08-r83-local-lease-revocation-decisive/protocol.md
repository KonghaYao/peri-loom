# R83 测量协议

本协议与 `criteria.json` 一起冻结；两者冲突时以 `criteria.json` 为准，并在 `deviations.md` 记录。
本协议**不覆盖** R82 的判决：R82 = NOT PASS，其数据与结论保持原样。

---

## 0. 适用与边界

- 本轮只做**决策关键子集**：性能 A/C/F 三臂、retention、崩溃恢复 CR-1/CR-1r/CR-2/CR-3/CR-4、
  Gate 0 八项、correctness re-check 子集（AM-1/2/5/9/12）。
- AM-11 与缺陷 A′ 明确排除在 pass 条件之外（`criteria.json` 的
  `scope.excluded_from_pass_conditions`），但必须引用与记录。
- 不做全对抗矩阵重跑；R82 的其它项保持原结论。

---

## 1. 身份

| 项 | 值 / 规则 |
|---|---|
| 候选分支 | `fix/r82-local-lease-revocation` @ `e5607b143ec2101628c7972a680a6362c9869965`（父 `5f811433`） |
| base | `e7242ea028353f050526ce2e5d142de13c010cb9`；`git diff --stat 5f811433 <base> -- prototypes/` 必须为空 |
| 平台二进制 | `GOOS=darwin GOARCH=arm64 CGO_ENABLED=1 go build -trimpath ./cmd/peri-platform`（go1.27.3）；**CGO_ENABLED=0 的 darwin 构建不可用** |
| worker 二进制 | `cargo build --release --locked --bin peri-loom-v1`（rustc 1.98.1；`ulimit -n 92160`） |
| worker 必备符号 | `NATIVE_LEASE_REVALIDATE` ≥1、`PERI_LEASE_REVALIDATE_INTERVAL_MS` ≥1、`lease_revalidation` ≥1 |
| 对照 worker | 只用于 G0-5；`lease_revalidation` 与 `PERI_LEASE_REVALIDATE_INTERVAL_MS` 必须 0 次出现 |
| launcher | 候选提交内的 `prototypes/v1/platform/dev.py`（`:1022` 白名单、`:3293` `worker=True`、`:980` 的 `PERI_NATIVE_GATE_TRACE`）；导出副本并记录 sha256；仓库文件不得修改 |
| fixture | `docs/performance-review/2026-11-04-r56-cursor-page-pipeline/fixture/seed_fixture.py`，sha256 `092c2ad78024084cc9364de6b7710276e2fd04a03a552cc61dd1699f86626210`；201 threads / 8,625 messages / 20,177,069 chars / list_threads=40 |
| 配额 | 平台默认、不放宽：`max_sessions=16`、`max_concurrent=100`、`requests_per_second=500`、`max_result_bytes=4 MiB`、`max_sql_bytes=65536` |
| 耐久 | `audit_file_v1`；v2 `completion_journal` 不覆盖（KG-12） |

每条腿开始与结束各核一次平台/worker 二进制 sha256；不符即作废该腿。

---

## 2. 环境

### 2.1 端口与栈

- 每条腿一个全新 run 目录与全新卷；端口从冻结的区间顺序分配（例如 23000–23199），启动前探测未被占用。
- `dev.py` 起 authority / platform / worker-a / worker-b / controller / key broker 全栈；
  **不要传 `--tls=false`**：`--tls` 是 `store_true`（`dev.py:3571`），默认关闭；传 `=false` 会被 argparse 拒绝。
- TLS 关闭仅对本地 fixture 有效；不得把该配置外推到其它环境。

### 2.2 卷与运行目录

- 每条腿必须**新卷 + 重新 seed**；复用卷或端口即作废。
- seed 后校验 `threads=201`、`messages=8,625`、`chars=20,177,069`、focus 消息 8,625；L1 另核 `row_count=40`。

---

## 3. 三臂

| 臂 | `PERI_SESSION_VALIDATION_LOCAL` | `PERI_LEASE_REVALIDATE_INTERVAL_MS` | 含义 |
|---|---|---|---|
| A | `0` | `0` | 恢复 authority 往返；复核关闭 = 修复前行为 |
| C | **不设置** | `0` | 本地校验默认开 + 复核关闭 = 当前 main 的可见行为 |
| F | **不设置** | `1000` | 本地校验默认开 + 复核按 1 s 周期 |

硬规则：

1. C/F 臂必须让 `PERI_SESSION_VALIDATION_LOCAL` **不出现在** worker environ 中，不得设成 `1`
   （代码只对字面量 `"0"` 关闭：`src/ownership/provider.rs:34-36`）。
2. 两个开关只由候选 `dev.py` 转发给 worker；authority 与 platform 必须不接收。
3. A 臂自证：同一 harness 下 `validate_session ≈ 1.0/请求（±10%）`；不成立则该腿作废。
4. 三臂共用同一对二进制；把 base 二进制放进 A/C/F 腿即作废。

---

## 4. 一条腿（leg）的固定流程

1. **前置检查**：进程/容器不存在、卷不存在、端口空闲、平台与 worker sha256 与冻结记录一致、
   `git rev-parse HEAD` = base、`git diff 5f811433 HEAD -- prototypes/` 为空。
2. **启动**：`python3 <dev.py 副本> --run-dir <legdir>/run`，以环境变量注入该臂的两个开关。
   等待平台就绪探测成功。
3. **environ 核验**：读取每个 worker 进程的环境（`ps -E` 或 `/proc/<pid>/environ` 等价物），
   断言与 §3 一致；写入 `leg.txt`。
4. **seed**：导入同一份 fixture 并校验 §2.2 的四个数字。
5. **预热**：F1/L1/B1/W1 = 1 个样本；H1 = 1 个样本；X1 = 每级 10 请求；SOAK = 4 个块。
6. **计时**：按 `criteria.json` 的样本量跑 harness：

   ```bash
   python3 scripts/perf-reliability/issue28/run.py \
     --connection-file <run>/connection.json --out <legdir>/harness \
     --scenario <id> --protocol <p> --rounds 1 --warmup 0 --samples <n>
   ```

   `--warmup 0`：预热已放在第 5 步，避免双重预热导致样本数不一致；若 harness 不接受 `0`，
   记录实际值并在所有腿保持一致。

   X1：`--concurrency-requests 50`，级间 ≥2 s（冻结前的本地决定，理由见
   `criteria.json` 的 `performance.scenario_sample_size_note`）。

   SOAK：`docs/performance-review/2026-11-05-r72-deferred-close-default-ab/sustained_c8_driver.py`
   （8 客户端 × 500 请求/腿，100 预热 + 400 计时，块间 1.2 s）。

7. **快照**：`/v1/metrics` 只在计时窗口之外各取一次（前、后），记录
   `session_seats` / `active_permits` / `unknown_held_permits` / `deferred_session_close.*` /
   `deferred_durability.*` / `audit.durability_source` / `audit` 链摘要；worker
   `POST /control {"command":{"command":"get_metrics"}}` 取 `retirement.*` / `ownership_failures` / `sessions`。
8. **关闭**：SIGTERM（或等价的 `docker stop`）并计时；读 `launcher-stop.json`，要求
   `clean / terminal_proof_written / unresolved_operations=false`。
   **作用域**：本条只适用于性能腿；崩溃恢复用例是 SIGKILL/SIGSTOP，其 `launcher-stop.json`
   **必须 unclean** 且 reason 含 `exited without a clean proof`（见 `adversarial.md` §3）。
9. **留证**：见 §6。

腿之间至少间隔 2 s；所有腿**串行**，不并行。

---

## 5. 顺序

- 三臂场景（F1 json、F1 pb）：round1 `A C F F C A`；round2 `F C A A C F`。
- 两臂场景（L1、B1、H1、X1、W1、SOAK）：round1 `C F F C`；round2 `F C C F`。
- 腿序已冻结，不得为了更好的数字交换顺序。

---

## 6. 证据落盘与 `leg.txt`

```
docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/
├── criteria.json  protocol.md  gate0.md  adversarial.md  freeze.txt
├── gate0/            # gate0-results.json、summary.md、raw/、evidence/
├── legs/<scenario>-<arm>-r<round>/   # 性能腿
├── adversarial/<ID>/ # AM 项
├── crash-recovery/<ID>/
├── verdict.json  retention.json  report.md  deviations.md
```

`leg.txt` 必须含：`leg_id`、`scenario`、`protocol`、`arm`、`round`、`start_utc`、`end_utc`、
`uname_srm`、`load_avg`、`disk_free_gb`、`platform_sha256_start/end`、`worker_sha256_start/end`、
`launcher_sha256`、`fixture_sha256`、`image_digest`（native-local）、`quotas`、
`arm_env_injected`、`worker_environ_observed`、`samples_timed`、`void`（null 或原因）、`rerun_index`。

作用域：以上只适用于性能腿；Gate 0 / 对抗 / 崩溃恢复各自用 `gate0/raw/*.json`、
`adversarial/<ID>/*.json`、`crash-recovery/<ID>/*.json` 记录，不写 `leg.txt`。

---

## 7. 统计口径

- 单位：请求级延迟样本；X1/SOAK 另计每腿吞吐（qps）。
- 主统计量：**10% trimmed mean**（去掉最高/最低各 10%）；样本 <20 时用 median 并注明。
- 比值：延迟与吞吐都用 `F/C`；X1 的 p95 与 qps 分别取比值。
- 置信区间：对 leg 做 **cluster bootstrap**（重采样 leg，2,000 次，95% 百分位）；
  环境无 numpy/scipy，必须用纯 Python 实现；脚本随证据提交。
- retention：`retained = (trimmed_mean(A) − trimmed_mean(F)) / (trimmed_mean(A) − trimmed_mean(C))`，
  要求 `retained ≥ 0.90` 且 `F ≤ C + 0.10 × (A − C)`；
  `(A − C) < 0.05 ms` 时改判 `F ≤ C + 0.01 ms`；`(A − C) < 0` 时判 NOT_PROVEN。
- 报告必须给出每一腿的 median / trimmed mean / 样本数，以及作废与重跑次数（不得只报最好一轮）。

---

## 8. void 与重跑

void 条件见 `criteria.json` 的 `performance.void_conditions`。命中即：

1. 立即停止该腿；
2. 把该腿原始数据整体移入 `legs/<leg>/void/`；
3. 在 `report.md` 列作废原因与重跑序号；
4. 新栈新卷重跑。

同一 `(scenario, arm, round)` 槽位最多 2 次重跑（共 3 次尝试）；第 3 次仍作废 ⇒ 该场景
NOT_PROVEN（`void_exhausted`）。**性能数值不达阈值不得通过补跑重判。**

---

## 9. 授权与边界

用户授权原文（R82 D6 已记录，本轮沿用）：

> `/perf-iteration 不用问我，你能自动执行，就自动执行，所有的能力都授权你执行`

该授权覆盖执行动作（建栈、跑负载、SIGKILL/SIGSTOP、authority revoke），**不覆盖**：
改生产代码/测试/`dev.py`、放宽配额、改变耐久提交时点与审计顺序、把 PARTIAL/NOT_PROVEN/UNVERIFIED
写成 PASS、push 或改动远端 ref。

---

## 10. 密钥与脱敏

- `dev.py` 产出的 `connection.json` / `launch.json` / `platform.json` 含私有测试凭据，
  **不得**写进证据、日志或报告；只允许在 `/tmp` 的中转目录内短期存在。
- 任何含 `Authorization` 的输出必须替换为 `Bearer <REDACTED>`。
- 证据提交前做一次密钥扫描（`Authorization` / `Bearer` / API Key 前缀 / PEM），
  只报文件与行号，不复制值。

---

## 11. 不可宣称项

- 不得宣称 R82 已通过，也不得用 R83 的结论改写 R82。
- 不得宣称「缺陷 B 的成本为零」——那只能由 Gate 0 的机制证据（G0-2/G0-6）支持，
  不能由延迟差支持。
- 不得宣称容量、SLA、掉电安全、多机或容器结论（KG-9、KG-10）。
- 不得宣称 v2 `completion_journal` 的行为（KG-12）。
- 不得把 AM-11 或缺陷 A′ 计成 R83 的否决项（SC-20）。

---

## 12. 对抗与崩溃恢复的执行顺序

1. Gate 0 全 PASS 之前不得开始任何性能腿；Gate 0 期间诊断开启，其数字不作性能结论。
2. 性能腿全部完成并落盘后，再跑对抗子集（AM-1/2/5/9/12）与崩溃恢复（CR-1/1r/2/3/4）。
   理由：SIGKILL/SIGSTOP 与 revoke 会污染宿主与配额，必须在性能窗口之外。
3. **CR-2 必做**（`criteria.json` 的 `crash_recovery.items[CR-2]`）：
   - 路径 1：revoke + trace 出现 `outcome=revoked` → SIGSTOP 控制面 → SIGKILL 持有该库的 worker →
     用候选 worker 二进制 + 同一 worker 配置直接重启替代 worker（绕过 launcher 的 clean gate，
     该绕过只用于构造）→ 控制面仍暂停时执行读。
   - 路径 2：SIGKILL 两个 worker 后同法重启替代 worker，控制面保持暂停。
   - 控制面 SIGCONT 后再验证 re-grant 与旧 session 的确定性拒绝。
   - 两条路径都不可达 ⇒ CR-2 = UNVERIFIED（KG-15），round 不得为 PASS；不得省略、不得改判报告项。
4. 每个破坏性用例使用**独立 run 目录与卷**；不复用性能腿的卷。
5. 结束时核对：无残留进程、端口空闲、`launcher-stop.json` 与 `report.md` 一致。
