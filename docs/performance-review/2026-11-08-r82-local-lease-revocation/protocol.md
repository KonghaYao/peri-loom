# R82 测量协议

本协议与 `criteria.json`、`gate0.md`、`adversarial.md` 同次提交，并在**任何性能腿之前**冻结
（见 `freeze.txt`）。冻结后只读；任何偏离必须写进本目录的 `deviations.md`，并在结论里显式降级。
不得事后调整阈值、样本量、腿顺序或统计口径。

执行者的授权原文见 `criteria.json` 的 `user_authorization`，也重述于本文 §9。

---

## 1. 身份

| 项 | 值 |
|---|---|
| base | `main` @ `5f811433645010a352444c1101f255721a873c5e` |
| 候选 | `fix/r82-local-lease-revocation` @ `e5607b143ec2101628c7972a680a6362c9869965` |
| 候选父提交 | `5f811433…`（与 base 相同） |
| patch-id | `5d3d37c9ebe1c80dd79cdd6786f54063703635b5`（与 R80 原提交 `d8f6e20a` 相同） |
| R80 原分支 | `fix/r80-local-lease-revocation` @ `d8f6e20ab742d9146a926ce7709e2a339f1dc9db`，**必须保持不动** |
| 平台二进制（三臂唯一） | `043b81d0ed2990ed6ac706f77be502e654df922e8418f90cb3d0fd4df64e1feb` |
| worker 二进制（三臂唯一） | `29c6245931cfb2be412fd9bd2b9733fb241a7b82de6197af05ebdc83af25faac` |
| 平台二进制（仅 G0-5 对照） | `722785f4319cbb9cdc54c7f2093a3eae79fb1980ed92be0671b27d7e3a5e382e` |
| worker 二进制（仅 G0-5 对照） | `7e341db3b6f195a55ab43f592bf1c4d76fdeef163312a84679839b9f67e00457` |
| launcher | 仓库内 `prototypes/v1/platform/dev.py`（候选提交版本；两处转发：`:1022` 白名单、`:3293` `worker=True`） |
| fixture | R56 修正版 seed（`list_threads=40`：39 普通线程 + focus 线程落在 list cwd；总量 201 threads / 8,625 messages / 20,177,069 chars 不变），记录脚本 sha256 |
| 工具链 | go1.27.3 darwin/arm64；rustc/cargo 1.98.1 |

**三臂共用同一对二进制**：A/C/F 只靠环境变量区分。`peri-platform-base` / `worker-base`
**只**用于 G0-5 的「关掉即旧行为」对照与身份核验，**不得**出现在任何 A/C/F 腿。
把 base 二进制放进 A/C/F 腿即作废该腿。

身份不变量（每条腿开始与结束各核一次）：

- `shasum -a 256` 与上表逐一相等；
- `go version -m <platform>` 的 `vcs.revision` / `vcs.modified` 落盘（只作provenance，不作判据）；
- `strings worker-r82-cand | grep -c NATIVE_LEASE_REVALIDATE` ≥ 1；
- `strings worker-base | grep -c lease_revalidation` = 0（证明对照二进制确实不含复核代码）；
- `strings peri-platform-r82-cand | grep -c PERI_LEASE_REVALIDATE_INTERVAL_MS` = 0
  （该开关只属于 worker；平台二进制出现该字符串说明构建被污染）。

---

## 2. 环境

| 项 | 值 |
|---|---|
| 宿主 | macOS arm64；每条腿记录 `uname -srm`、`sysctl -n vm.loadavg`、可用磁盘 |
| 构建平台二进制 | **`CGO_ENABLED=1`**（Darwin 必须；`CGO_ENABLED=0` 的 darwin 构建不可用于本机栈） |
| 构建/测试 fd 上限 | `ulimit -n 92160`（R41/R42/R80 记录过 256 软上限导致的 `Too many open files` 环境失败） |
| 运行镜像 | 本轮为宿主本地二进制栈（`native-local`）；若改用容器，记录 `docker image inspect --format '{{.Id}}'` |
| 配额 | 平台默认值，**不放宽**：`max_sessions=16`、`max_concurrent=100`、`requests_per_second=500`、`max_result_bytes=4MiB`、`max_sql_bytes=65536` |
| TLS | 关闭（`--tls=false`，127.0.0.1 本地栈，与 R73/R74/R80 一致） |
| 观测器 | 性能腿**全关**：`PERI_DIAG_*`、`PERI_NATIVE_GATE_TRACE`、`PERI_DURABILITY_OBSERVER`、`--sql-open-observer` 一律不设；`PERI_WORK_METRICS` 等默认不设 |

### 2.1 端口策略

**必须避开**下列已占用/已预留区间：

- `19600–19719`
- `20101–20108`
- `20301–20308`
- `21400–21647`
- `21900–21909`
- `21999`

因此统一从 **`22000` 以上**分配：本轮用 `22000–22099`，一条腿占一个连续端口段（平台 + 每
worker 一个）。分配前必须探测：

```bash
lsof -nP -iTCP:<port> -sTCP:LISTEN    # 必须无输出
```

探测有输出 → 顺延到下一个未占用端口并写入 `leg.txt`。不得复用上一条腿的端口。

### 2.2 卷与运行目录

每条腿一个全新 run dir + 全新数据卷 + 重新 seed。禁止复用上一条腿的 run dir 或卷
（R80 的 void 条件之一）。

---

## 3. 三臂

| 臂 | `PERI_SESSION_VALIDATION_LOCAL` | `PERI_LEASE_REVALIDATE_INTERVAL_MS` | 含义 |
|---|---|---|---|
| A | `0` | `0` | 恢复 authority 往返；复核关闭 = 修复前行为 |
| C | **不设置** | `0` | 本地校验默认开 + 复核关闭 = 当前 main 的可见行为 |
| F | **不设置** | `1000` | 本地校验默认开 + 复核按 1 s 周期 |

两条硬规则：

1. **C/F 臂必须让 `PERI_SESSION_VALIDATION_LOCAL` 不出现在 worker environ 中**，不得设成 `1`。
   因为代码只对字面量 `"0"` 关闭（`src/ownership/provider.rs:34-36`），设 `1` 与不设行为等价，
   但「不设」才是被冻结的臂定义；两条臂的 environ 必须用同一手段（`ps -E` / `/proc/<pid>/environ`
   等价物）落盘。
2. 环境变量由仓库内 `dev.py` 转发给 **worker**。authority 与 platform 不接收这两个名字。
   不得使用私改的 `dev.py` 副本（R10 记录过该做法不可复现）。

A 臂的自证：同一 harness 下 `validate_session` ≈ 1.0/请求（±10%）。若不成立，仪器或转发失效，
该腿作废。

---

## 4. 一条腿（leg）的固定流程

1. **前置检查**：容器/进程不存在、卷不存在、端口未占用（§2.1）、五个二进制/launcher/fixture
   的 sha256 与 §1 一致、`git rev-parse HEAD` 与候选 commit 一致。
2. **启动**：`python3 prototypes/v1/platform/dev.py --run-dir <legdir>/run --tls=false`，
   以环境变量注入该臂的两个开关。等待平台 `/v1/reconcile` 后的 status 探测成功。
3. **environ 核验**：读取每个 worker 进程的环境，断言与 §3 的臂定义一致；写入 `leg.txt`。
4. **seed**：导入同一份 fixture；校验 threads / messages / chars 与 focus 消息数。
5. **预热**：1 个 timed 单位（F1/L1/B1/W1 = 1 个样本；H1 = 1 个样本；X1 = 每级 10 请求；
   SOAK = 4 个块）。
6. **计时**：按 `criteria.json` 的样本量跑 harness：

   ```bash
   python3 scripts/perf-reliability/issue28/run.py \
     --connection-file <run>/connection.json --out <legdir>/harness \
     --scenario <id> --protocol <p> --rounds 1 --warmup 0 --samples <n>
   ```

   harness 自身还会再跑 warmup，因此 leg 内统一 `--warmup 0`，把预热放在第 5 步，避免双重预热
   后样本数不一致。若 harness 不接受 `0`，记录实际值并在所有腿保持一致。

   SOAK 用 `docs/performance-review/2026-11-05-r72-deferred-close-default-ab/sustained_c8_driver.py`
   （8 客户端 × 500 请求/腿，100 预热 + 400 计时，块间 1.2 s 让 500 rps 桶回填）。

7. **快照**：`/v1/metrics` 只在计时窗口之外各取一次（前、后），记录 `session_seats` /
   `active_permits` / `unknown_held_permits` / `deferred_session_close.*` / `deferred_durability.*` /
   `audit.durability_source`；worker `POST /control {"command":{"command":"get_metrics"}}` 取
   `retirement.*` / `ownership_failures` / `sessions`。
8. **关闭**：`docker stop` 或等价 SIGTERM 并计时；读取 `launcher-stop.json`，要求
   `clean / terminal_proof_written / unresolved_operations=false`。
   **作用域**：本条只适用于性能腿（正常关闭）。崩溃恢复用例是 SIGKILL/SIGSTOP，其
   `launcher-stop.json` **必须 unclean** 且 reason 含 `exited without a clean proof`
   （见 `adversarial.md` §4）。两者作用域不同，不构成矛盾。
9. **留证**（见 §6）：`leg.txt`、`harness/`、`metrics-before.json`、`metrics-after.json`、
   `launcher-stop.json`、`platform.log`、`worker-*.log`（脱敏）。

腿之间至少间隔 2 s（让配额桶与宿主回写落定）。所有腿**串行**，不并行。

---

## 5. 顺序

三臂场景（F1 json、F1 pb）：

- round1：`A C F F C A`
- round2：`F C A A C F`

两臂场景（L1、B1、H1、X1、W1、SOAK）：

- round1：`C F F C`
- round2：`F C C F`

位置偏置在两轮之间抵消，同一二进制 + 同参数。**不得**为了得到更好的数字而交换腿序；腿序已冻结。

---

## 6. 证据落盘

全部落在仓库内本目录（`/tmp` 只作中转，不作为最终位置）：

```
docs/performance-review/2026-11-08-r82-local-lease-revocation/
├── criteria.json  protocol.md  gate0.md  adversarial.md  freeze.txt
├── gate0/
│   ├── gate0-results.json      # {id,status,assertions[],evidence[],deviation}
│   ├── summary.md
│   └── raw/                    # trace 行、rpc_link sink、前后 metrics
├── legs/
│   └── <scenario>-<protocol>-r<round>-<arm>-<n>/   # 例：f1-json-r1-A-1
│       ├── leg.txt             # 身份、sha256、environ、端口、时间戳
│       ├── harness/            # 原始 samples + summary.json（未删改）
│       ├── metrics-before.json  metrics-after.json
│       ├── launcher-stop.json
│       ├── platform.log  worker-<id>.log        # 脱敏
│       └── void/               # 命中 void 时的原始数据整体移入
├── adversarial/                # AM-*/CR-* 的原始输出与 JSON
├── crash-recovery/
├── scripts/                    # r82_api.py（R80 r80_api.py 的只读扩展）、leg runner、aggregate.py
├── verdict.json  retention.json
└── summary.md
```

`aggregate.py` 与 `retention.py` 必须可重跑且输出稳定（同一输入两次运行 sha256 相同）；
报告里给出重跑校验结果。

---

## 7. 统计口径

环境无 numpy/scipy，**必须用纯 Python 实现**，且算法写进 `scripts/aggregate.py` 的 docstring：

- **主统计量**：10% trimmed mean（排序后去掉最高/最低各 10%，向下取整；样本 <20 时改用 median
  并在报告注明）。
- **比值**：延迟类用 `trimmed_mean(F) / trimmed_mean(C)`；吞吐类用 qps 比。
- **置信区间**：对 **leg** 做 cluster bootstrap（重采样 leg，2,000 次，取 2.5/97.5 百分位）。
  **不在样本级重采样**——样本级 CI 会低估腿间宿主漂移。
- **功效声明**：R67 已证明 0.5 ms 量级场景用「腿中位数」无法检验 ±10%。因此：
  - 主统计量用合并样本的 trimmed mean；
  - F1 每臂 500 个 timed 样本（2 轮 × 2 leg × 125）；
  - CI 用 cluster bootstrap，如实反映 4 个 leg 的不确定度；
  - 「请求路径代价为 0」的真正证据由 Gate 0 的机制核验承担（G0-2 / G0-6），**不由** 0.5 ms
    的延迟差承担。
- **判定**：见 `criteria.json` 的 `performance.gates` 与 `performance.verdict_rules`。
  点估计通过但 CI 上界超阈值 → **NOT_PROVEN**（不是 PASS）。
- **retention**：`(trimmed_mean(A) − trimmed_mean(F)) / (trimmed_mean(A) − trimmed_mean(C)) ≥ 0.90`
  且 `F ≤ C + 0.10 × (A − C)`；若 `(A − C) < 0.05 ms`，改用绝对规则 `F ≤ C + 0.01 ms` 并写明原因。
- **禁止选择性报告**：所有腿（含作废腿）的原始数据必须保留；报告必须列出每一腿的中位、
  trimmed mean、以及作废/重跑次数。

---

## 8. void 与重跑

命中 `criteria.json` 的 `performance.void_conditions` 任一条即作废该腿：

1. 立即把该腿目录整体移到 `legs/<leg>/void/`（保留原始数据，不删改）；
2. 在 `leg.txt` 与报告里记录作废原因；
3. **必须**用新栈新卷重跑；
4. 同一 `(scenario, arm, round)` 槽位**最多 2 次重跑**（共 3 次尝试）；
5. 第 3 次仍作废 → 该场景判 **NOT_PROVEN**（原因 `void_exhausted`），**不得**用剩余有效腿的
   单侧数据凑判决。

特别地：**窗口内出现一次 409 `session_moved`（re-grant）即作废该腿**。作废与重跑次数必须如实
报告，不得静默丢弃。性能数值不达阈值**不得**通过补跑重判。

---

## 9. 授权与边界

用户授权原文（本轮触及安全/校验语义，必须入判据）：

> /perf-iteration 不用问我，你能自动执行，就自动执行，所有的能力都授权你执行

该授权覆盖：建栈、跑负载、跑 Gate 0 与对抗/崩溃恢复（含 SIGKILL / SIGSTOP / revoke 等破坏性
动作，仅限本轮新建的隔离 run 目录与卷）、写入 `docs/performance-review` 证据。

该授权**不覆盖**：修改生产代码/测试/CLAUDE.md/任何既有冻结文件；放宽默认配额；改变耐久提交
时点、审计顺序、隔离规则或 fail-closed 门禁；把 PARTIAL / NOT_PROVEN / UNVERIFIED 表述为
PASS；push / 建 tag / 改动远端 ref。

---

## 10. 密钥与脱敏

- `dev.py` 产出的 `connection.json` 含私有测试 API Key 与开发 CA 路径，**不可公开**、不可写入
  文档或日志、不可提交入库。
- 任何含 `Authorization` 的输出必须替换成 `Bearer <REDACTED>` 后才能落盘。
- worker `control_token`、平台 `api_key`、`launch.json` 全文**不得**进入证据目录；需要证明
  转发时，只记录变量名与「已设置/未设置」，不记录值。
- 采集脚本必须在写盘前做一次键名黑名单过滤（`authorization`、`token`、`api_key`、`secret`、
  `password`、`private_key`），命中即整体丢弃该字段并在 `leg.txt` 记录「已过滤 N 个字段」。

---

## 11. 不可宣称项

- 不得宣称完整 Hrana 兼容；E1（HTTP v3 写 cursor abort 无可确认回滚证明）仍是 known-gap。
- 不得宣称 SQL 门禁全绿（须按固定 64 MiB hash 预算重测，且不自行更新快照）。
- 不得宣称容量或 SLA：所有腿是单机 macOS + 本地栈 + 127.0.0.1 + 无 TLS + 默认配额。
- 不得宣称掉电安全：崩溃恢复全是进程级 SIGKILL/SIGSTOP 与确定性注入。
- 不得把 `unknown worker session` → 503 的缺失算作本轮实现的缺陷（需要 R81，见
  `known_gaps.KG-1`），也不得宣称 R81 已闭合。
- 不得把 trace 行当作生产可观测性；复核没有计数型指标（`known_gaps.KG-2`）。
