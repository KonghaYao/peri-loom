# R83 测量协议

本协议与 `criteria.json` 一起冻结；两者冲突时以 `criteria.json` 为准，并在 `deviations.md` 记录。
本协议**不覆盖** R82 的判决：R82 = NOT PASS，其数据与结论保持原样。

---

## 0. 适用与边界

- 本轮只做**决策关键子集**：构造探针、性能 A/C/F 三臂、retention、崩溃恢复
  CR-1/CR-1r/CR-2/CR-3/CR-4（含 CR-4e）、Gate 0 八项、correctness re-check 子集（AM-1/2/5/9/12）。
- **执行顺序固定**：构造探针（§13）→ Gate 0（`gate0.md`）→ 性能腿（§4–§8）→ 对抗与崩溃恢复（§12）。
  构造探针任一项 `CONSTRUCTION_FAILED` 即停止本轮，**不得进入 Gate 0**。
- AM-11 与缺陷 A′ 明确排除在 pass 条件之外（`criteria.json` 的
  `scope.excluded_from_pass_conditions`，来自协调者授权），但必须引用与记录。
  **CR-4e 不在该豁免内**，它是 CR-4 的 pass 条件子项。
- 范围缩减相对 R82 显式记录在 `criteria.json` 的 `scope.scope_reduction_vs_r82`：
  AM-3/4/7/8/10 只作报告项、AM-6 只作沿用记录。
- 不做全对抗矩阵重跑；R82 的其它项保持原结论。

---

## 1. 身份

| 项 | 值 / 规则 |
|---|---|
| 候选分支 | `fix/r82-local-lease-revocation` @ `e5607b143ec2101628c7972a680a6362c9869965`（父 `5f811433`） |
| base | `e7242ea028353f050526ce2e5d142de13c010cb9`；`git diff --stat 5f811433 <base> -- prototypes/` 必须为空 |
| 平台二进制 | `cd prototypes/v1/platform && GOOS=darwin GOARCH=arm64 CGO_ENABLED=1 go build -trimpath -buildvcs=false -o <out>/peri-platform-<side> ./cmd/peri-platform`（go1.27.3；权威串见 `criteria.json` 的 `revision_4.numeric_authority.build.platform`）。**必须来自干净导出树**（`git archive <commit> \| tar -x -C <out>/<side>`），不得用 dirty worktree；`go version -m <bin>` 不得出现任何 `vcs.` 开头的行；**CGO_ENABLED=0 的 darwin 构建不可用** |
| worker 二进制 | `cargo build --release --locked --bin peri-loom-v1`（rustc 1.98.1；`ulimit -n 92160`） |
| worker 必备符号 | `NATIVE_LEASE_REVALIDATE` ≥1、`PERI_LEASE_REVALIDATE_INTERVAL_MS` ≥1、`lease_revalidation` ≥1 |
| 对照 worker | 只用于 G0-5；构建自 **base 提交 `e7242ea0`** 的干净导出树（`git archive e7242ea0 \| tar -x -C <out>/base && cd <out>/base/prototypes/v1 && ulimit -n 92160 && cargo build --release --locked --bin peri-loom-v1`）；`strings <bin> \| grep -c -E 'lease_revalidation\|PERI_LEASE_REVALIDATE_INTERVAL_MS'` 必须输出 **0**（候选二进制必须 ≥1），结果写入 `gate0/raw/g0-5-binaries.json` |
| launcher | 候选提交内的 `prototypes/v1/platform/dev.py`（**候选行号**：`:1022` 白名单、`:3293` `worker=True`、`:980` 的 `PERI_NATIVE_GATE_TRACE`、`:3577` `--tls`、`:3587` `--recover`）；导出副本并记录 sha256；仓库文件不得修改 |
| launcher 行号口径 | 凡引用 `dev.py:NNNN` 必须标注提交。base `e7242ea0` 的 `--tls` 在 `:3571`、`--recover` 在 `:3581`；候选 `e5607b14` 因新增 6 行而是 `:3577` / `:3587`。混用会让执行者按错行核对参数或误判副本来源（`criteria.json` 的 `identity.launcher.line_number_policy`） |
| fixture | `docs/performance-review/2026-11-04-r56-cursor-page-pipeline/fixture/seed_fixture.py`，sha256 `092c2ad78024084cc9364de6b7710276e2fd04a03a552cc61dd1699f86626210`；201 threads / 8,625 messages / 20,177,069 chars / list_threads=40 |
| 配额 | 平台默认、不放宽：`max_sessions=16`、`max_concurrent=100`、`requests_per_second=500`、`max_result_bytes=4 MiB`、`max_sql_bytes=65536` |
| 耐久 | `audit_file_v1`；v2 `completion_journal` 不覆盖（KG-12） |
| 报告落点 | 每份验证/复验报告必须使用**唯一文件名** `<round>-verification-<revision>.md`；本轮 rev5 的复验报告为 `R83-verification-5.md`；revision 4 的实际报告名是 `verification-revision4.md`（已逐字节入库作历史证据）。**禁止** `verification-report.md`、`verification.md` 或任何跨轮通用名；正式证据必须落在 `docs/performance-review/<round>/`，`/tmp` 只作中转，`.peri/` 只作草稿（`.gitignore:31` 整目录忽略、无 git 历史）。任何重新生成都写新文件名，不得覆盖旧报告。 |

每条腿开始与结束各核一次平台/worker 二进制 sha256；不符即作废该腿。

---

## 2. 环境

### 2.1 端口与栈

- 每条腿一个全新 run 目录与全新卷；端口从冻结的区间顺序分配（例如 23000–23199），启动前探测未被占用。
- `dev.py` 起 **authority / platform / worker-a / worker-b 四个进程**；controller 与 key broker 是 Go 包，链接在 `platform` 二进制内（`import controller "peri-loom/controller"`，`dev.py` 配置里有 `controller.*` 与 `broker_listen`）。因此 SIGSTOP platform 会连 gateway 一起冻结——构造里冻结控制面时一律 **SIGSTOP authority**（`criteria.json` 的 `revision_4.numeric_authority.cp_cr2.frozen_window`）。
- **不要传 `--tls=false`**：`--tls` 是 `store_true`（候选 `e5607b14` 的 `dev.py:3577`；
  base `e7242ea0` 为 `:3571`），默认关闭；传 `=false` 会被 argparse 拒绝。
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
   （8 客户端 × 500 请求/腿，100 预热 + 400 计时，块间 1.2 s）。**429/配额拒绝 ⇒ 该腿 void 并重跑，
   不判 FAIL**；只允许把块间间隔上调到 ≥2.0 s（样本量/并发/轮次不得改，见 `criteria.json` 的
   `gates.soak.pacing_rule`）。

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
- 主统计量：**10% trimmed mean**（去掉最高/最低各 10%）。**回落规则的作用域**：仅当某个（场景, 臂, 轮）的合并 timed 样本数 **< 20** 时该格改用 median 并注明；本轮所有门禁场景都不触发（F1/L1 = 2×125=250、B1/W1 = 2×20=40、H1 = 2×20=40、X1 = 50/级、SOAK = 500/腿），权威表述见 `criteria.json` 的 `performance.statistics.primary_statistic`。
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
<!-- R83-CLAUSE:VOID-FAIL BEGIN -->
**429 / 配额拒绝属于 void（`void_conditions[1]`），不属于 FAIL**；5xx / `outcome_unknown` / 503 / `audit_unavailable`（`fail_conditions[0]`）与**审计链不连续（`fail_conditions[1]`）是 FAIL**，不得靠补跑洗掉（`criteria.json` 的 `verdict_rules.retest_rule`、`gates.soak.pass_function`）。
<!-- R83-CLAUSE:VOID-FAIL END -->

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
<!-- R83-CLAUSE:UNV-CHAIN BEGIN -->
- 不得把 `round = NOT_PROVEN` 说成 PASS。**correctness = UNVERIFIED 且 performance = PASS ⇒
  round = NOT_PROVEN（`correctness_unverified`），不得合入**；构造探针失败同理
  （round = NOT_PROVEN，reason 双写 `{construction_failed, not_run}`）。
<!-- R83-CLAUSE:UNV-CHAIN END -->
- 不得把构造探针的耗时或吞吐当作任何性能结论。

---

## 12. 对抗与崩溃恢复的执行顺序

0. **构造探针先跑**（§13）：CP-CR2 → CP-CR3 → CP-CR4E。任一项 `CONSTRUCTION_FAILED` 即停止，
   不进入 Gate 0。
1. Gate 0 全 PASS 之前不得开始任何性能腿；Gate 0 期间诊断开启，其数字不作性能结论。
2. 性能腿全部完成并落盘后，再跑对抗子集（AM-1/2/5/9/12）与崩溃恢复（CR-1/1r/2/3/4，含 CR-4e）。
<!-- R83-CLAUSE:PERF-WINDOW BEGIN -->
   理由：SIGKILL/SIGSTOP 与 revoke 会污染宿主与配额，必须在性能窗口之外。
<!-- R83-CLAUSE:PERF-WINDOW END -->
3. **CR-2 必做**（`criteria.json` 的 `crash_recovery.items[CR-2]`）：
<!-- R83-CLAUSE:CR2-PROC BEGIN -->
   - 路径 1：revoke + trace 出现 `outcome=revoked` → SIGSTOP **authority**（不是 platform：platform 内托管 gateway/controller/broker）→ SIGKILL 持有该库的 worker →
     用候选 worker 二进制 + 同一 worker 配置直接重启替代 worker（绕过 launcher 的 clean gate，
     该绕过只用于构造）→ authority 仍暂停时执行读。
   - 路径 2：SIGKILL 两个 worker 后同法重启替代 worker，authority 保持暂停。
<!-- R83-CLAUSE:CR2-PROC END -->
   - 控制面 SIGCONT 后再验证 re-grant 与旧 session 的确定性拒绝。
   - 两条路径都不可达 ⇒ CR-2 = UNVERIFIED（KG-15）⇒ correctness = UNVERIFIED ⇒
     round = NOT_PROVEN（`correctness_unverified`）；不得省略、不得改判报告项。
4. **CR-4e 必做**（`criteria.json` 的 `correctness.crash_recovery.items[CR-4].cr4e_construction`）：
   - **标定（CP-CR4E）与正式腿分离**，两步的动作不同，不得混写：
     <!-- R83-CLAUSE:CR4E-CAL BEGIN -->
     - 标定：`kill -STOP <authority_pid>` → 首个 Recv-Q 增量（`Qn > Q0`，`Q0 == 0`）→ 记录 `Q0/Qn/t_inc/P_inc` → **保持 STOP**（不发 `kill -CONT`）→ 该 pass 汇总行出现（`pass > P_inc`、`polled == 1`、`errors >= 1`、`revoked == 0`、`elapsed_us >= 200000`，sink `command="get_database_state"`、`result ∈ {error_or_early_return, unwind}`、`duration_ns >= 200000000`）→ `kill -CONT <authority_pid>`。标定阶段**不击杀**任何进程（不发送 `kill -9`）。
     <!-- R83-CLAUSE:CR4E-CAL END -->
     <!-- R83-CLAUSE:CR4E-FRM BEGIN -->
     - 正式腿：authority 控制面 `revoke(expected_epoch=当前)`（记录 `t_revoke_reply`）→ **≤100 ms 内** `kill -STOP <platform_pid>` 与 `kill -STOP <authority_pid>` → 取 `Q0 == 0` → 采样至 `Qn >= request_bytes` → 记录 `t_inc`、`P_inc` → **立即 `kill -9` worker** → `kill -CONT <platform_pid>`（**保持 authority STOP**）→ 读被杀 worker 的 `P_kill = max(pass)`，要求 `P_kill == P_inc ≥ 2`；并证明 `pass = P_inc + 1` 的汇总行不存在 → 阶段 A（authority 仍 STOP）：替代 worker 的 `get_worker_state` 200 且 `databases == []`、对该库的读确定性非 200、**0 次 200** → `kill -CONT <authority_pid>` → 阶段 B：re-grant 后读 200 且无旧行。断言 `t_kill_request < t_cont`、`t_kill_done < t_cont`、`t_kill_request − t_inc ≤ 60 ms`。正式腿**不得**要求 `errors>=1`，**不得**要求 `elapsed_us >= 200000`，**不得**要求被杀 pass 的汇总行或被杀 worker 的 sink 事件。
     <!-- R83-CLAUSE:CR4E-FRM END -->
   - `interval=1000` + `PERI_NATIVE_GATE_TRACE=1` + **恰好 1 个库 resident** + 保持一个 SQL 会话打开；
     用 `get_worker_state` 断言 `databases` 长度 == 1 且 `mode ∈ {writer, readonly}`，每个 pass 的汇总行 `polled=1`；
   - 观测：authority 侧 `127.0.0.1:<AUTH_PORT>` 全部 ESTABLISHED 连接的 `sum(Recv-Q)`；采样周期按标定第 1 项
     （中位 ≤40 ms、p95 ≤60 ms、max ≤80 ms）；`Q0 == 0`；标定循环 1 首次 `Qn > 0` 触发，循环 2–3 与正式腿要求
     `Qn ≥ request_bytes`；
   <!-- R83-CLAUSE:CR4E-DNS BEGIN -->
   - 去噪只允许**方案 P**（t0 前 `kill -STOP <platform_pid>`）；**禁止用 `lsof` 做归属或端口集合证据**（revision 3 的方案 A 已删除，不得再作为选项）；
   <!-- R83-CLAUSE:CR4E-DNS END -->
   - pass 计数不变量：`P_inc` = 观察到首个增量时最后一条已打印汇总行的 pass（≥2）；`P_kill` = 击杀后被杀 worker
     stderr 中最大的 pass；断言 `P_kill == P_inc`，且 `pass = P_inc + 1` 的汇总行不存在；
   - 「在途且未完成」：`t_kill_request < t_cont`、`t_kill_done < t_cont`、`t_kill_request − t_inc ≤ 60 ms`，
     且标定采样 p95 ≤60 ms ⇒ 写入→击杀 ≤120 ms < call budget 250 ms；
   - 正式腿**不得**要求 `errors≥1`、`elapsed_us ≥ 200000`、被杀 pass 的汇总行或被杀 worker 的 sink 事件
     （被 SIGKILL 的进程不会写 Drop 事件）；`errors` 与 `elapsed_us` 只属于标定；
   - **不得**使用 `delay(pass)`、`Q̂` 或任何基于 `sample` 的时间预测——`sample` 含墙钟纳秒，不可从 trace 反推；
   <!-- R83-CLAUSE:CR4E-CLS BEGIN -->
   - 失败分类（唯一口径，与 `criteria.json` 的 `cr4e_construction.if_unreachable` 逐字一致）：
     **情形 1** 标定不成立（采样保真 / 静默普查 / 阻塞证明 / request_bytes 一致性任一失败；或 revoke/STOP 前置在 5 次上限内无法满足）
     ⇒ `CONSTRUCTION_FAILED` ⇒ round = NOT_PROVEN，reason 双写 `{construction_failed, not_run}`，不得进入 Gate 0；
     **情形 2** 标定成立但正式腿 3 次都没命中 ⇒ CR-4e = `UNVERIFIED` ⇒ round = NOT_PROVEN（`correctness_unverified`）。
     两种情形都不得改判报告项，不得新增延迟注入开关或探针二进制（只有用户明确授权才能降级）。
   <!-- R83-CLAUSE:CR4E-CLS END -->
5. 每个破坏性用例使用**独立 run 目录与卷**；不复用性能腿的卷。
6. 结束时核对：无残留进程、端口空闲、`launcher-stop.json` 与 `report.md` 一致。

---

## 13. 构造探针（construction probe，在 Gate 0 之前）

**性质**：不是性能测量腿。不计入 `measurement_legs_at_freeze`（仍为 0），其耗时与吞吐不得作为
性能或容量结论。目的是把「构造能不能做出来」与「安全属性是否成立」分开判定。

**顺序**：`CP-CR2` → `CP-CR3` → `CP-CR4E`；每项独立 run-dir 与独立卷。

**失败处理**：任一项 `CONSTRUCTION_FAILED` ⇒ 立即停止本轮：
- **不得**进入 Gate 0，**不得**跳过该项继续；
- 把构造命令、原始输出、阻断原因写入 `crash-recovery/CONSTRUCTION/<ID>/`；
- 对应的对抗/崩溃恢复项记 `UNVERIFIED`；
- round 按 `criteria.json` 的 `verdict.round_rules` 第 8 条判 **NOT_PROVEN**，reason 双写 `{construction_failed, not_run}`
  （performance 从未开跑，不是 PASS），不得留空白格，也不得用「没跑」当作通过。

**三项的定义**（命令、成功判据、失败处理见 `adversarial.md` §7 与
`criteria.json` 的 `correctness.construction_probe.items`）：

| ID | 服务对象 | 成功判据摘要 |
|---|---|---|
| CP-CR2 | CR-2 | 阶段 A（authority 冻结）：替代 worker 在 ≤10 s 内监听；`get_worker_state` 200 且 `databases == []`；目标库读返回确定非 200。阶段 B（re-grant 后）：`databases` 含目标库且 `epoch == revoke 前 + 1`；读返回 200 |
| CP-CR3 | CR-3 | 观察到隔离且可归因到 pending open；三条释放命令 exit 0；重启后一次成功读；marker 未被删除；**base 对照臂同构跑完并逐条比对**（两臂都失败 ⇒ 既有缺口；base 成功、候选失败 ⇒ CR-3 = FAIL） |
| CP-CR4E | CR-4e | **只标定**：3/3 命中（步骤与阈值见下方 R83-CLAUSE:CR4E-THR 块与 `criteria.json` 的 `cr4e_construction.calibration`）；标定阶段不击杀任何进程；另有采样保真（20 次，中位 ≤40 / p95 ≤60 / max ≤80 ms）、静默普查（5 s 内只有 `get_database_state`，`dropped==0`/`write_errors==0`）、`request_bytes` 三次相同 |

<!-- R83-CLAUSE:CR4E-THR BEGIN -->
**CP-CR4E 的标定阈值（可达且只在保持 STOP 时成立）**：每次命中的汇总行必须同时满足 `polled == 1`、`errors >= 1`、`revoked == 0`、`elapsed_us >= 200000`，且 sink 必须出现 `command="get_database_state"`、`result ∈ {error_or_early_return, unwind}`、`duration_ns >= 200000000` 的事件。
<!-- R83-CLAUSE:CR4E-THR END -->

**不可宣称**：构造探针通过只等于「后续的对抗/崩溃恢复项可以开始判」，不等于任何安全属性成立。
