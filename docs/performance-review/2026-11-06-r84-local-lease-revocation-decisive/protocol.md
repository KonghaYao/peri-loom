# r84 测量协议

本协议与 `criteria.json`、`thresholds.json`、`gate0.md`、`adversarial.md`、`freeze.txt` 一起构成 r84 的
六个规范来源（`criteria.json → performance.preregistration_v84.normative_sources`）。协议与
`criteria.json` 冲突时以 `criteria.json` 为准，并在 `deviations.md` 记录；本协议**不重定义**任何阈值，
只复述 `criteria.json → performance.thresholds` 与 `thresholds.json → thresholds` 的既有名称与取值
（规则 2b：同名阈值不得给出不同数值）。

本协议**不覆盖** R83 的判决：R83 = FAIL / 不合入，其数据与结论保持原样。

---

## 0. 适用与边界

- 本轮对象是**本地租约撤销**的决策关键子集：构造探针、A/C/F 三臂性能、retention、崩溃恢复
  CR-1/CR-1r/CR-2/CR-3/CR-4（含 CR-4e）、Gate 0 八项、correctness re-check 子集
  （AM-1/AM-2/AM-5/AM-9/AM-12）。
- **执行顺序固定**：构造探针（本协议 §13）→ Gate 0（`gate0.md`）→ 性能腿（§4–§8）→ 对抗与崩溃恢复
  （`adversarial.md`）。构造探针任一项 `CONSTRUCTION_FAILED` 即停止本轮，**不得进入 Gate 0**；
  Gate 0 未全 `PASS` 之前**不得开始 performance**（`criteria.json → correctness.gate0.note`）。
- AM-11 与 DEFECT-A-PRIME 明确排除在 pass 条件之外（`scope.excluded_from_pass_conditions`，
  来自协调者授权），但必须在报告里引用与记录。**CR-4e 不在该豁免内**，它是 CR-4 的 pass 条件子项。
- 范围缩减相对 R82 显式记录在 `scope.scope_reduction_vs_r82`：AM-3/AM-4/AM-7/AM-8/AM-10 只作报告项、
  AM-6 只作沿用记录；不得把它们写成 PASS 或「已覆盖」。
- `SOAK.c8` 本轮**不跑**（0 腿，`thresholds.json → derived_limits.scenario_legs`）；c8 的门由
  `X1S.c8-sustained` 承担（`gate_owner`），`X1L.ladder` 只报告。

---

## 1. 身份

| 项 | 值 / 规则 |
|---|---|
| 候选分支 | `fix/r82-local-lease-revocation` @ `e5607b143ec2101628c7972a680a6362c9869965`（父 `5f811433645010a352444c1101f255721a873c5e`） |
| base | `e7242ea028353f050526ce2e5d142de13c010cb9`；`git diff --stat 5f811433 e7242ea0 -- prototypes/` 必须为空 |
| 平台二进制 | 从 `git archive <commit> \| tar -x -C <out>/<side>` 的干净导出树构建：`cd prototypes/v1/platform && GOOS=darwin GOARCH=arm64 CGO_ENABLED=1 go build -trimpath -buildvcs=false -o <out>/peri-platform-<side> ./cmd/peri-platform`（go1.27.3）。`go version -m` 不得出现 `vcs.` 行；**CGO_ENABLED=0 的 darwin 构建不可用**；不得用 dirty worktree |
| worker 二进制 | 同一导出树：`cd prototypes/v1 && ulimit -n 92160 && cargo build --release --locked --bin peri-loom-v1`（rustc 1.98.1，与 `rust-toolchain.toml` 一致）。导出树必须补齐固定 submodule `prototypes/p0/turso` @ `24a3a4609683b73935888f8bc30b47727d100aa8`（两个提交的 gitlink 相同），否则 workspace 无法解析 |
| worker 必备符号 | `NATIVE_LEASE_REVALIDATE` ≥1、`PERI_LEASE_REVALIDATE_INTERVAL_MS` ≥1、`lease_revalidation` ≥1 |
| 对照 worker | 只用于 G0-5：构建自 **base 提交 `e7242ea0`** 的干净导出树；`strings <bin> \| grep -c -E 'lease_revalidation\|PERI_LEASE_REVALIDATE_INTERVAL_MS'` 必须输出 **0**（候选二进制必须 ≥1），结果写入 `gate0/raw/g0-5-binaries.json` |
| launcher | 候选提交内的 `prototypes/v1/platform/dev.py`（**候选行号**：`:1022` worker 白名单、`:3293` `worker=True`、`:980` 的 `PERI_NATIVE_GATE_TRACE`、`:3577` `--tls`、`:3587` `--recover`）。导出副本并记录 sha256；仓库内文件不得修改 |
| launcher 行号口径 | 凡引用 `dev.py:NNNN` 必须标注提交。base `e7242ea0` 的 `--tls` 在 `:3571`、`--recover` 在 `:3581`；候选 `e5607b14` 因新增 6 行而是 `:3577` / `:3587`（`identity.launcher.line_number_policy`） |
| fixture | `docs/performance-review/2026-11-04-r56-cursor-page-pipeline/fixture/seed_fixture.py`，sha256 `092c2ad78024084cc9364de6b7710276e2fd04a03a552cc61dd1699f86626210`；201 threads / 8,625 messages / 20,177,069 chars / list_threads=40（39 普通 + focus） |
| 配额 | 平台默认、**不放宽**：`max_sessions=16`、`max_concurrent=100`、`requests_per_second=500`、`max_result_bytes=4194304`、`max_sql_bytes=65536` |
| 耐久 | `audit_file_v1`（v1 耐久模式）；v2 `completion_journal` 的同一组测量不覆盖（KG-12） |
| image_digest | 本轮为宿主本地二进制栈 ⇒ 记为 `native-local` 并记录 `uname -srm`、load average、可用磁盘 |

**二进制身份与沿用规则（决定本轮是否可以沿用 R83 实测）**：
`verdict_rules_addendum_v84.carry_over_precondition` 只允许 retention / write_w1 / non_inferiority_h1 /
F1 / L1 沿用 R83 实测，前提是**平台 base/cand 与 worker base/cand 四个 sha256 与 R83 完全一致**、
fixture sha256 一致、宿主 uname 一致。任何一项不一致 ⇒ 这些门必须在 r84 **重测完整版**，不得沿用；
`binary_identity_protocol` 明确「跨目录重建通常不同」时处置唯一（走完整版重测），不得以「源码相同」为由沿用。
本轮的四个 sha256 与 R83 的对照写在 `freeze.txt` 的「判据冻结」段与 `gate0/README.md`。

每条腿开始与结束各核一次平台/worker 二进制 sha256；不符即作废该腿。

---

## 2. 环境

### 2.1 端口与栈

- 端口段固定：**性能腿 25000–25083**（84 腿，一条腿一个端口，`legs/scripts/plan.py` 顺序分配）；
  **Gate 0 25084–25099**（16 个，含 G0-7 的 8 个单独 worker 端口与 Gate 0-X1 的两次运行）。
- 启动前用 `lsof -nP -iTCP -sTCP:LISTEN` 探测目标端口无监听。禁止使用
  19600–19719、20101–20108、20301–20308、21400–21647、21900–21909、21999、23332、24300–24340、
  24400–24499、24550–24556、24600–24671、24700–24799、24800–24820。
- `dev.py` 起 **authority / platform / worker-a / worker-b 四个进程**；controller 与 key broker 是 Go 包，
  链接在 `platform` 二进制内。冻结控制面时一律 **SIGSTOP authority**（不是 platform）。
- **不要传 `--tls=false`**：`--tls` 是 `store_true`（候选 `e5607b14` 的 `dev.py:3577`），默认关闭。
- TLS 关闭仅对本地 fixture 有效；不得把该配置外推到其它环境。

### 2.2 卷、运行目录与资源门

- 每条腿必须**全新 run 目录（= 全新本地卷）+ 重新 seed**；复用卷或端口即作废该腿。
- seed 后校验 `threads=201`、`messages=8,625`、`chars=20,177,069`、focus 消息 8,625；L1 另核
  `row_count=40`，出现 `row_count_mismatch` 即作废该腿。
- **每次起栈前**记录资源门两项并落盘（写进 `leg.txt`）：
  `reclaimable_gib = (Pages free + Pages inactive + Pages speculative + Pages purgeable) × 16 KiB ≥ 3.0`，
  且 `df -g /private/tmp` 的可用值 `≥ 8.0` GiB。低于阈值即停止，报告「环境不足」，不得硬跑。
- 容器/进程命名：r84 用 `peri-r84-*`；不得重启 Docker daemon、不得 `prune`、不得启动/停止其它项目的容器或卷。
- launcher/authority 的 fail-closed（dirty marker/seal、`requires_operator`、`operation_incomplete`）
  是**设计行为**：禁止清 marker、强启、删卷绕过；遇到就保留现场并报告。

### 2.3 观测器

计时窗口内**必须全 0**：`PERI_DIAG_SLOW`、`PERI_DIAG_RPC_LINK`、`PERI_NATIVE_GATE_TRACE`、
`PERI_DURABILITY_OBSERVER`、`--sql-open-observer`。任一非 0 ⇒ 该腿作废（`void_conditions[7]`）。
Gate 0 期间按 `gate0.md` 的清单开启对应诊断，**Gate 0 的绝对数值不得作为性能结论**。

---

## 3. 三臂

| 臂 | `PERI_SESSION_VALIDATION_LOCAL` | `PERI_LEASE_REVALIDATE_INTERVAL_MS` | 含义 |
|---|---|---|---|
| A | `0` | `0` | 恢复 authority 往返；复核关闭 = 修复前行为 |
| C | **不设置** | `0` | 本地校验默认开 + 复核关闭 = 当前 main 的可见行为 |
| F | **不设置** | `1000` | 本地校验默认开 + 复核按 1 s 周期 |

硬规则：

1. C/F 臂必须让 `PERI_SESSION_VALIDATION_LOCAL` **不出现在** worker environ 中，不得设成 `1`
   （代码只对字面量 `"0"` 关闭：`src/ownership/provider.rs`）。出现即作废（`void_conditions[8]`）。
2. 两个开关只由候选 `dev.py` 转发给 worker；authority 与 platform 必须不接收。
3. A 臂自证：同一 harness 下 `validate_session ≈ 1.0/请求（±10%）`；不成立则该腿作废。
4. 三臂共用同一对候选二进制；把 base worker 放进 A/C/F 腿即作废（base worker 只允许出现在 G0-5）。

---

## 4. 一条腿（leg）的固定流程

1. **前置检查**：端口空闲、run 目录与 leg 目录不存在、平台/worker/launcher/fixture sha256 与冻结记录
   一致、`git rev-parse HEAD` 的 `prototypes/` 与 `5f811433` 无 diff、资源门两项达标。
2. **启动**：`python3 <dev.py 副本> --run-dir <legdir>/run --no-build --listen 127.0.0.1:<port>`，
   环境变量注入该臂的两个开关与 `PERI_RUST_BINARY`/`PERI_PLATFORM_BINARY`；等待 launcher 就绪。
3. **environ 核验**：读 worker-a/worker-b 的实际环境，断言与 §3 一致；写入 `leg.txt`。
4. **seed**：导入同一份 fixture 并校验 §2.2 的四个数字（L1 另核 40 行）。
5. **预热**（在两次 metrics 快照之外）：F1/L1/B1/H1/W1 = 1 个样本；X1L = 每级 10 请求；
   X1S = driver 自带的 4 个预热块（每客户端 100 请求）。
6. **计时**：按 `criteria.json → performance.scenarios` 的样本量跑 harness：

   ```bash
   python3 scripts/perf-reliability/issue28/run.py \
     --connection-file <run>/connection.json --out <legdir>/harness \
     --scenario <harness key> --protocol <p> --rounds 1 --warmup 0 --samples <n>
   ```

   `--warmup 0`：预热已在第 5 步，避免双重预热导致样本数不一致。
   X1L：`--concurrency-requests 50`，级间 **2.0 s**。
   X1S：`docs/performance-review/2026-11-05-r72-deferred-close-default-ab/sustained_c8_driver.py`
   （8 客户端 × 500 请求/腿，100 预热 + 400 计时，块间 **1.2 s**，初始 refill **1.5 s**）。
7. **快照**：`/v1/metrics` 只在计时窗口之外各取一次（前、后），记录 `session_seats` /
   `active_permits` / `unknown_held_permits` / `deferred_session_close.*` / `deferred_durability.*` /
   `audit.durability_source` / 审计链摘要；worker `POST /control {"command":{"command":"get_metrics"}}`
   取 `retirement.*` / `ownership_failures` / `sessions`。
8. **关闭**：SIGTERM（或等价的 `docker stop -t 60`）并计时；读 `launcher-stop.json`，要求
   `clean / terminal_proof_written / unresolved_operations=false`，退出码 0。
   **作用域**：本条只适用于性能腿；崩溃恢复用例是 SIGKILL/SIGSTOP，其 `launcher-stop.json`
   **必须 unclean** 且 reason 含 `exited without a clean proof`（见 `adversarial.md` §3）。
9. **留证**：见 §6。

腿之间至少间隔 2 s；所有腿**串行**，不并行。

---

## 5. 顺序与腿数（84 腿，必须与 `derived_limits` 一致）

| 场景 | 协议 | 腿/轮 | 总计 | 每腿计时样本 | 臂 |
|---|---|---:|---:|---:|---|
| F1.select-1 | json-pipeline | 6 | 12 | 125 | A/C/F |
| F1.select-1 | protobuf-pipeline | 6 | 12 | 125 | A/C/F |
| L1.list-20 | json-pipeline | 4 | 8 | 125 | C/F |
| B1.batch-20 | json-pipeline | 8 | 16 | 60 | C/F |
| H1.content-20mb | json-cursor | 4 | 8 | 20 | C/F |
| X1L.ladder | json-pipeline | 2 | 4 | 4 级 × 50 请求 | C/F |
| W1.insert | json-pipeline | 4 | 8 | 20 | C/F |
| SOAK.c8 | json-pipeline | — | **0** | — | 不跑 |
| X1S.c8-sustained | json-pipeline | 8 | 16 | 8 × 500（100 预热 + 400 计时） | C/F |
| **合计** | | | **84** | | A=8（全在 F1 两协议） |

轮内腿序（读自 `criteria.json`，不得手改）：

- F1 json / F1 protobuf：round1 `A C F F C A`；round2 `F C A A C F`。
- L1、H1、W1、X1L：round1 `C F F C`；round2 `F C C F`（X1L 为 2 元素 `C F` / `F C`）。
- B1：`criteria.json` 只给 4 元素交错模式；**腿数 4/臂/轮**，展开序由
  `thresholds.json → derived_limits.b1_expanded_leg_order` 钉死：round1 `C F F C C F F C`、
  round2 `F C C F F C C F`。
- X1S：round1 `C F F C C F F C`、round2 `F C C F F C C F`（8 腿/轮，4/臂/轮）。

腿序与腿数已冻结，不得为了更好的数字交换顺序或增减腿。`legs/scripts/plan.py` 从
`criteria.json` + `thresholds.json` 生成计划并在生成时逐项校验上表（含 84 腿总数与 `rule_8`
要求的 `index ∈ [1,4]`：index 是**臂内序号**，不是轮内位置）。

---

## 6. 证据落盘、`leg.txt`、`LEDGER.jsonl`

```
docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/
├── criteria.json  thresholds.json  protocol.md  gate0.md  adversarial.md  freeze.txt
├── checks/                 # 冻结 checker（check.py / second_impl.py / thresholds.json / check-pins.json）
├── gate0/                  # gate0-results.json、summary.md、raw/、scripts/
├── legs/
│   ├── plan.txt  LEDGER.jsonl
│   ├── <leg_id>/           # leg.txt meta.json raw.jsonl summary.json metrics.json
│   └── _gate0-x1-run1/  _gate0-x1-run2/     # 下划线前缀：Gate 0-X1，不计入门禁腿
├── adversarial/<ID>/
├── crash-recovery/<ID>/
├── round-r84-verdict.md  verdict.json  retention.json  deviations.md
```

`leg_id = <scenario 前缀小写>-<protocol>-<arm>-r<round>-<index>`（index 为臂内序号，1–4）。

`leg.txt` 必须含：`leg_id`、`scenario`、`protocol`、`arm`、`round`、`start_utc`、`end_utc`、
`uname_srm`、`load_avg`、`disk_free_gb`、`memory_free_gib_strict`、
`memory_reclaimable_gib_with_inactive`（资源门两项）、`platform_sha256_start/end`、
`worker_sha256_start/end`、`launcher_sha256`、`fixture_sha256`、`image_digest`（native-local）、
`quotas`、`arm_env_injected`、`worker_environ_observed`、`observer_check`、`durability_source`、
`samples_timed`、`port`、`run_dir`、`void`（null 或原因）、`fail_reasons`、`rerun_index`、`status`，
以及 `rule_3a_leg_stamp` 要求的三条冻结戳：`criteria_sha256`、`criteria_commit`、`freeze_tree`、
`protocol_sha256`、`freeze_tag_object`（或 `absent`）。

作用域：`leg.txt` 只适用于性能腿；Gate 0 / 对抗 / 崩溃恢复各自用 `gate0/raw/*.json`、
`adversarial/<ID>/*.json`、`crash-recovery/<ID>/*.json` 记录。

**每腿提交与台账（规则 3b / 规则 8）**：

1. 腿结束、**下一条腿开测之前**，向 `legs/LEDGER.jsonl` 追加一行并 commit（只改该文件）。
   该行必须含 `leg_id`、`start_utc`、`end_utc`、`raw_sha256`（该腿 `raw.jsonl` 的 sha256）与
   `soak_raw_sha256`（若存在）。
2. commit message 逐字匹配 `rule_8_commit_message` 的每腿形式：
   `r84-leg: leg_id=<...> scenario=<...> arm=<[ACF]> round=<[12]> index=<[1-4]> criteria_sha16=<16 hex> freeze=<40 hex>`；
   收尾 commit 用 `r84-campaign: criteria_sha16=<16 hex> freeze=<40 hex> legs=<n>`。
3. 断言：每 `leg_id` 唯一 commit、committer time ∈ [该腿 `end_utc`, 下一腿 `start_utc`)、
   ledger 的 `start_utc` 严格单调、`raw_sha256` 与实测一致；**禁止一次 commit 覆盖多条腿**；
   最后一腿的时间窗右端取 campaign 收尾 commit 的 committer time。
4. `commit` 失败 ⇒ V12（该腿 void，新 `rerun_index` 重跑）；**不得事后补提交**；
   包装器必须在 commit 返回后才开始下一腿的 `start_utc`。
5. `git add` 前先 `git check-ignore -v <path>`；被忽略的证据文件（如 `legs/*/raw.jsonl`、`*.log`）
   用 `git add -f` 显式入库。

---

## 7. 统计口径

- **样本集声明**：每个门禁统计量必须声明 `gate_sample_set`；点估计、CI、逐腿明细使用**同一**集合。
  CI 必须带 `ci_sample_set`；与 `gate_sample_set` 不同且该门未明写允许合并时，该 CI 无效，
  该门记 `NOT_PROVEN(NP-EFFICACY)`。合法字段名只有 `{gate_sample_set, ci_sample_set}`。
  禁止跨并发级、跨轮池化（唯一例外：`concurrency_x1` 的 merged 一致性断言）。
- **主统计量**：**10% trimmed mean**（合并该臂该轮的全部门禁样本后排序，去掉两端各 10%，取中间均值）。
- **分位**：线性插值，`pos=(n-1)*q; lo=floor(pos); hi=min(lo+1,n-1); frac=pos-lo;
  result=sorted[lo]*(1-frac)+sorted[hi]*frac`。r84 的判定、报告与复算只允许这一实现。
- **比值方向**：延迟类与吞吐类都是 `F/C`；延迟 >1 表示候选更慢，吞吐 <1 表示候选更慢；
  `slow_rate` 比 = `slow_rate(F)/slow_rate(C)`。
- **CI**：对 **leg** 做 cluster bootstrap——在每臂内按腿有放回重采样，按该门聚合规则重算，
  **2,000 次**，取 2.5% / 97.5% 百分位；**seed = 20261108**；**禁止样本级重采样**。
  吞吐类聚合 = `Σ完成请求 / Σ计时块 wall`；分位类 = 重采样腿的全部样本合并后取分位；
  trimmed mean 类 = 重采样腿样本合并后取 10% trimmed mean。
- **门与规则**（`performance.gates`，逐轮判定，两轮都 PASS 才算该门 PASS）：

| 门 | 场景 | 规则（点估计 / CI） |
|---|---|---|
| non_inferiority_latency | F1 json、F1 pb、L1 | `trimmed_mean(F)/trimmed_mean(C) ≤ 1.10` 且 95% CI 上界 `≤ 1.20` |
| non_inferiority_latency | B1 json | `tm10 ≤ 1.10` 且 CI 上界 `≤ 1.20`；`p50 ≤ 1.10` 且 CI 上界 `≤ 1.20`；`p75 ≤ 1.10`；尾率差未达 `≥ +5pp 且单侧 Fisher p < 0.05`（尾阈值 4.0 ms） |
| non_inferiority_h1 | H1 json-cursor | `tm10 ≤ 1.10` 且 CI 上界 `≤ 1.25` |
| concurrency_x1 | X1S c8 | `R_round ≥ 0.90`（CI 下界 `≥ 0.80`）；`p95 ≤ 1.10`（CI 上界 `≤ 1.35`）；`p50 ≤ 1.10`（CI 上界 `≤ 1.20`）；`slow_rate 比 ≤ 1.20`；merged 一致性断言 |
| soak | X1S c8（同 16 腿） | `E1/E2/E3 ≥ 0.90` 且 `R_round ≥ 0.90`，且 errors clause 成立 |
| write_w1 | W1.insert | 平台侧 `(duration_ms − query_ms)` 的 tm10 比 `≤ 1.10`（CI 上界 `≤ 1.30`）；总耗时比 `≤ 1.15` |
| retention | F1 json、F1 pb | `retained = (tm10(A) − tm10(F)) / (tm10(A) − tm10(C)) ≥ 0.90` 且 `F ≤ C + 0.10 × (A − C)`；`(A−C) < 0.05 ms` 时改判 `F ≤ C + 0.01 ms`；`(A−C) < 0` 时 NOT_PROVEN |

- **X1S 的样本集**：该轮该臂 4 腿 × 8 客户端 × 400 计时记录（12,800 条 `duration_ns`）+ 64 个计时块；
  merged 断言用两轮 8 腿（25,600 条）。`slow_rate(leg) = #{duration_ns > 4 × p50(leg)} / 3200`。
- **soak 的窗口**：按「客户端 × 请求序」切窗——每客户端第 1–80 条（first）与第 321–400 条（last）
  计时请求；`E1` 为全腿全客户端 `first80/last80` 的时长比，`E2` 为逐腿时长的比再取腿均值，
  `E3` 为「最后 3 个计时块吞吐 / 最前 3 个计时块吞吐」（块等权，跨 4 腿共 12 块）。
- **MDE / 可检出性披露**（`instrument_mde_disclosure`，报告首页必须复述）：
  B1 `tm10` 逐腿 CV 9.808%，n=60 时 4 腿 SE ∈ [4.00%, 6.94%]，MDE(2.8×SE) ∈ [11.2%, 19.4%]；
  X1S `sigma_leg = 6.20%`、4 腿 SE 4.38%、MDE 12.3%，真实 10% 退化的 PASS 概率 24.45%–25.00%，
  PASS ≤5% 需真实退化 ≥12.94%；H1 每轮 2 腿 × 20 样本，功效低于 B1/X1。
  **未检出不得表述为「已证明无退化」**。
- **报告口径**：每腿给出 median / trimmed mean / 样本数，以及作废与重跑次数；不得只报最好一轮。
  报告首页的第一屏（≤120 行）必须含 `conclusion_ceiling_display` 的 6 项
  （`CC-1`…`CC-6`，块 sha256 `0c35cbd9…`，`<!-- r84-conclusion-ceiling:begin -->` /
  `<!-- r84-conclusion-ceiling:end -->` 包裹），缺项或块哈希不符 ⇒ 整份报告 NOT_PROVEN(NP-REPORTING)。

---

## 8. void 与 FAIL 的区分、重跑规则

**void（可重跑，`performance.void_conditions` + `void_conditions_v84`）**，索引按 `void_conditions`
原顺序：

| 索引 | 条件 |
|---|---|
| [0] | 出现 409 `session_moved`（窗口内一次即作废） |
| [1] | 出现 429 或任何配额拒绝（含 pipeline 内 `quota_exceeded`） |
| [2] | launcher-stop 非 clean、`unresolved_operations=true`、`docker stop` 退出码非 0 |
| [3] | fixture 不完整，或 L1 出现 `row_count_mismatch` |
| [4] | 响应字节与参考值不符（掩码 `query_duration_ms` 后必须逐字节相同） |
| [5] | 平台/worker 二进制 sha256、launcher sha256 与冻结记录不符 |
| [6] | 卷或端口复用（每条腿必须全新卷 + 重新 seed + 先探测端口） |
| [7] | 计时窗口内观测器/诊断开启 |
| [8] | worker environ 中该臂的环境变量与 §3 不符 |
| V11 | 任一条 X1S 腿：`raw.jsonl` 行数 ≠ 4000；计时记录 ≠ 3200；计时块 ≠ 16；每客户端计时 ≠ 400；`Σ 计时块 wall_ms ≤ 0` |
| V12 | LEDGER 行未在其后一条腿开测前进入 git 历史，或五条 stamp 与冻结值不一致，或 LEDGER 的 `raw_sha256` 与实测不符 |

**FAIL（不可重跑、不得洗掉）**（`performance.fail_conditions`）：

1. 任一腿出现 `outcome_unknown` / HTTP 502 / 503 / `audit_unavailable`（本场景不应出现时）；
2. 任一腿的审计链不连续（head ≠ tail、缺号、重复）。

**重跑规则**：命中 void ⇒ 立即停止该腿，原始数据整体移入 `legs/<leg>/void/` 保留，在报告里列
作废原因与重跑序号，用**新栈新卷、同参数同顺序**重跑。同一 `(scenario, arm, round)` 槽位最多
**2 次重跑（共 3 次尝试）**；第 3 次仍作废 ⇒ 该场景 NOT_PROVEN（`void_exhausted`）。
**性能数值不达阈值不得通过补跑重判。**
`V10`（C 臂 `slow_rate > 0.35` ⇒ `instrument_limited`）**不是 void**，不得据此重跑；
命中只产生 `NOT_PROVEN(NP-INSTRUMENT)`，且 `concurrency_x1` 与 `soak` 同时记。

**NOT_PROVEN 原因闭集与优先级**：`NP-REPORTING` > `NP-VOID` > `NP-INSTRUMENT` > `NP-NOT-RUN` >
`NP-TAIL` > `NP-EFFICACY`；多个原因并存时取优先级最小元。**r84 中任何 NOT_PROVEN 一律不得合入**
（`verdict.merge_policy_override_v84`，覆盖 R83 的协调者批准通道）。

---

## 9. 授权与边界

- 用户授权（`user_authorization.verbatim`）只覆盖 `applies_to` 列出的两项；`does_not_authorize`
  的六项不得顺手实施。
- 表结构、配额、耐久时点、审计链语义、隔离/fail-closed 规则都不在本轮改动范围内。
- 不得 force-push、不得 `commit --amend`、不得 `git reset`、不得删 tag、不得删任何失败证据、
  不得覆盖已冻结的 `verify-*` 目录。

---

## 10. 密钥与脱敏

- `dev.py` 产出的 `connection.json` 含私有测试 API Key 与开发 CA 路径，**不得复制进证据目录**、
  不得写入任何文档或日志。
- 抓取或回显任何含 `Authorization` 的输出时替换为 `Bearer <REDACTED>`；
  `PERI_WORKER_*_TOKEN` / `PERI_KMS_ENDPOINT` 等键在落盘前一律脱敏。

---

## 11. 不可宣称项（报告首页必须复述）

`CC-1`…`CC-6`（`conclusion_ceiling_display.items`）逐条限定本轮能证明与不能证明的范围：
X1 判 PASS 只能断言「不存在 ≥13.3% 的吞吐退化」；10%–13.3% 是分辨盲区；p95 的 10%–17.6% 与
p99 级尾部不能证明；任何容量/SLA/并发扩展性结论都不能下；Gate 0-X1 或 V10 不合格时 X1 与 soak
不产生结论；soak 只对 F 臂绝对衰减 ≥0.90 作断言，且该门在观测值附近本身有较高假 FAIL 概率。

---

## 12. 对抗与崩溃恢复的执行顺序

见 `adversarial.md`：阶段 A 只描述与准备脚本；实跑由阶段 B / 验证阶段按该文件执行。
分类矩阵（撤销后拒绝文本 → HTTP/code）与 `unknown worker session` 的归因订正以
`criteria.json → correctness.adversarial.classification_matrix` 为准。

---

## 13. 构造探针（construction probe，在 Gate 0 之前）

CP-CR2 / CP-CR3 / CP-CR4E 三项必须全部 `CONSTRUCTED` 才能进入 Gate 0；产物只用于证明构造可执行，
**不计入 `measurement_legs`**，其数字不得作为性能结论。任一项 `CONSTRUCTION_FAILED` ⇒ 停止本轮，
`performance` 记 `NOT_PROVEN(NP-NOT-RUN)`（reason 双写 `{construction_failed, not_run}`）。

---

## 14. `freeze_tag_object` 与锚

- `rule_3c_third_party_anchor`：可选锚 = 指向 `freeze_commit` 的 **annotated tag**（比对 tag 对象 sha）
  或远端 CI run id。
- 取值规则：若存在指向 `freeze_commit` 的 annotated tag，`freeze_tag_object` 写
  `git rev-parse <tag>^{tag}` 的 40 位对象 sha；若只有 lightweight tag，写 `absent` 并在
  `deviations.md` 说明（lightweight tag 的 ref 可移动，不能充当锚）；若没有 tag，写 `absent`。
  本轮不 push、不打 tag ⇒ `freeze_tag_object = absent`，`freeze.txt` 记 `third_party_anchor=absent`，
  报告首页复述（披露，不判 FAIL）。
- `freeze.txt` 的完整性由 `git rev-parse <freeze_commit>:freeze.txt` 的 blob sha 承担；
  `freeze.txt` 不能包含自身 sha256（`freeze_txt_self_hash_exemption`）。
- `freeze.txt` 分两段：**「判据冻结」**（5 个内容文件的 sha256/lines/bytes + `freeze_commit` +
  `frozen_at_utc`）与**「证据提交」**（`evidence_head` + 逐腿 commit 链，冻结后可追加）；
  `rule_7` 只对前一段求值。

---

## 15. 冻结时点与本轮的偏离披露

- `criteria.json → freeze` 的 `gate0_started=false` / `construction_probe_started=false` 是
  **revision 8 自身的冻结属性**（继承自 R83 的时间线），不是本证据目录的 r84 冻结状态。
- 本 r84 冻结在 Gate 0 执行**之后**完成，原因是 `gate0.md` 是 `rule_7` 的五个内容文件之一，
  必须与实测结果一起冻结；`freeze.txt` 的「判据冻结」段因此记录 `gate0_started=true`、
  `measurement_legs_at_freeze=0`（`rule_5_time_order` 只约束**测量腿**：`min(start_utc) ≥
  freeze_commit committer time + 1 s`）。
- 阶段 A 未执行构造探针（§13）与任何性能腿；`gate0.md` 如实记录这一顺序偏离，构造探针的
  `CONSTRUCTED` 状态由阶段 B 在进入性能腿前补齐。
