# R80 测量协议

本协议在任何测量之前与 `criteria.json` 同次提交。任何偏离都必须写进 `deviations.md` 并在结论里
显式降级；不得事后调整阈值、样本量或腿顺序。

## 1. 环境与身份

| 项 | 值 |
|---|---|
| 宿主 | macOS arm64（记录 `uname -srm`、`load average`、可用磁盘） |
| 运行镜像 | `ghcr.io/konghayao/peri-loom:v1.2.8`（记录 `docker image inspect --format '{{.Id}}'` 的 digest） |
| 平台二进制 | **两侧同一二进制**（本轮唯一构建，`CGO_ENABLED=0 GOOS=linux GOARCH=arm64 -trimpath`），记录 sha256 与 `go version -m` 的 `vcs.revision`/`vcs.modified` |
| worker 二进制 | **两侧同一二进制**（rust 1.98.1 / `rust:1.98-bookworm`，`--locked --offline`），记录 sha256 |
| launcher | 仓库内 `prototypes/v1/platform/dev.py`（含本轮新增的两个转发名），记录 sha256 |
| fixture | 采用 R56 修正后的 seed（`list_threads=40`：39 普通线程 + focus 线程落在 list cwd；总量 201 threads / 8,625 messages / 20,177,069 chars 不变），记录脚本 sha256 |
| 配额 | 平台默认值，**不放宽**：`max_sessions=16`、`max_concurrent=100`、`requests_per_second=500`、`max_result_bytes=4MiB`、`max_sql_bytes=65536` |
| TLS | 关闭（127.0.0.1 本地栈，与 R73/R74 一致） |
| 观测器 | **全关**：`PERI_DIAG_*`、`PERI_NATIVE_GATE_TRACE`、`PERI_DURABILITY_OBSERVER`、`--sql-open-observer` 一律不设 |

同一二进制是硬要求：R52/R57 的教训是不同的构建（脏标记、绝对路径、工具链）会引入不可解释的
腿间差异。A/C/F 三臂只靠**环境变量**区分，环境变量必须由 launcher 显式转发。

## 2. 环境变量与臂

| 臂 | `PERI_SESSION_VALIDATION_LOCAL` | `PERI_LEASE_REVALIDATE_INTERVAL_MS` |
|---|---|---|
| A | `0` | `0` |
| C | 未设置（默认开） | `0` |
| F | 未设置 | `1000` |

`prototypes/v1/platform/dev.py` 的 `experimental_environment()` 目前只转发固定名单
（`dev.py:999-1018`），`PERI_SESSION_VALIDATION_LOCAL` 与 `PERI_LEASE_REVALIDATE_INTERVAL_MS`
都不在其中。实现必须把这两个名字加入 worker 的转发白名单，否则 A 臂无法从仓库复现
（R10 记录过同类问题：bench 侧私改 dev.py 副本无法复现）。launcher 的改动要有独立测试。

## 3. 一条 leg 的固定流程

每条 leg 一个全新容器 + 全新卷 + 重新 seed，端口独占，禁止复用。

1. 前置检查：容器不存在、卷不存在、端口未占用、二进制/镜像/launcher sha256 与冻结记录一致。
2. 启动：`python3 prototypes/v1/platform/dev.py --run-dir <legdir>/run --tls=false`，以环境变量注入
   该臂的两个开关；等待 `/v1/reconcile` 后的 status 探测成功。
3. seed：用 fixture 脚本导入同一份数据；校验 threads/messages/chars 与 focus 消息数。
4. 预热：1 个 timed 单位（F1/L1/B1/W1 = 1 个样本；H1 = 1 个样本；X1 = 每级 10 请求；SOAK = 4 个块）。
5. 计时：按 `criteria.json` 的 `timed_samples_per_leg` 跑 harness：
   `python3 scripts/perf-reliability/issue28/run.py --connection-file <run>/connection.json --out <legdir>/harness --scenario <id> --protocol <p> --rounds 1 --warmup 0 --samples <n>`。
   （harness 自身再跑 warmup，故 leg 内部统一用 `--warmup 0` 并把预热放在第 4 步，避免双重预热后
   样本数不一致。若 harness 不接受 0，则记录实际值并在所有 leg 上保持一致。）
6. SOAK 用既有 `docs/performance-review/2026-11-05-r72-deferred-close-default-ab/sustained_c8_driver.py`
   （8 客户端 × 500 请求/leg，100 预热 + 400 计时，块间 1.2s 让 500 rps 桶回填，见该脚本 docstring）。
7. 采样：`/v1/metrics` 只在计时窗口之外各取一次快照（前后各一），记录
   `session_seats`/`active_permits`/`deferred_durability`/`ownership` 相关计数。
8. 关闭：`docker stop` 计时；读取 `launcher-stop.json`，要求 `clean / terminal_proof_written /
   unresolved_operations=false`。
9. 留证：`leg.txt`（腿身份、sha256、环境）、`harness/`（原始 samples + summary）、`metrics-before.json`、
   `metrics-after.json`、`launcher-stop.json`、`docker.log`、平台/worker 日志（脱敏）。

leg 之间至少间隔 2 s（避免配额桶与宿主回写未落定）。所有 leg 串行，不并行。

## 4. 顺序

- F1 json / F1 pb（三臂）：round1 `A C F F C A`，round2 `F C A A C F`（位置偏置在两轮中抵消）。
- 其余场景（两臂）：round1 `C F F C`，round2 `F C C F`。

每条 leg 的 arm 与顺序写进 `legs.txt`；执行顺序不得改动（改顺序等于改判据）。

## 5. 统计

- 每 leg 的 timed 样本进入 `samples.jsonl`（含 `duration_ms`、`query_ms`、`status`、`rows`、
  `response_bytes`）。
- 主统计量：**10% trimmed mean**（对合并后的每臂样本）。样本数 <20 时用 median 并在结论里注明。
- 比值：`ratio = stat(F) / stat(C)`；吞吐用 `qps(F) / qps(C)`。
- 置信区间：**leg 级 cluster bootstrap**（对每臂的 4 个 leg 做有放回重采样，每次重采样内把样本合并
  后重算统计量，2,000 次，取 2.5%/97.5% 分位）。不使用样本级 bootstrap（会低估 leg 间漂移）。
- 报告 p50/p95/mean/每 leg 的统计量与样本数。

## 6. 作废与补跑

作废条件见 `criteria.json.performance.void_conditions`。作废一次 leg 时：

1. 保留该 leg 的全部原始数据（不删除），在 `legs.txt` 标注 `void=<reason>`；
2. 用同一 arm、同一顺序位置补跑一次，补跑数据替换该 leg（原始数据显示为 `void`）；
3. 同一场景若作废 ≥2 条 leg，整个场景判 `NOT_PROVEN`，不得继续重跑；
4. 性能数值不达阈值不属于作废，不得补跑重判。

## 7. 不可复算项

- 宿主 load 与 fsync 抖动：记录但不解释为候选效应；`load average > 4` 的窗口在报告里标注。
- CPU：尝试 `docker exec <cid> cat /proc/<pid>/stat`（`utime+stime`）在计时窗口前后各取一次，
  换算 core-seconds；若不可读，标注 `unattributable` 并**不**作为门槛（见 criteria 的 report_only）。
- 内存：`docker stats --no-stream` 前后各一次，仅报告。

## 8. 结论产物

- `verdict.json`：每场景 `stat(C)`、`stat(F)`、`ratio`、`ci`、`gate`、`verdict`；
- `retention.json`：F1 json/pb 的 A/C/F 与 `retained`；
- `README.md`：结论、证据位置、残余风险、与判据逐条对应；
- 若 FAIL/NOT_PROVEN：分支保留、记录 commit sha 与失败原因，`main` 不动。
