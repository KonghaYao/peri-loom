# r84 Gate 0：机制核验（先于任何性能腿）

Gate 0 是**前置门**：8 项 + Gate 0-X1 必须全部 `PASS` 才能开始性能腿。
**状态词表只有 `PASS` 与 `FAIL`**（`criteria.json → correctness.gate0.conclusion_format`）；
Gate 0-X1 的失败语义是 `instrument_limited`（`performance.gate0_x1_instrument.on_failure`），
在 `gate0-results.json` 里仍写 `FAIL`，并由 `performance.verdict_rules_addendum_v84` 映射为
`concurrency_x1` 与 `soak` 同时 `NOT_PROVEN(NP-INSTRUMENT)`。

本文件先由 `gate0/scripts/*` 跑出原始记录，再由 `gate0/scripts/build_results.py` 从原始记录生成
`gate0/gate0-results.json` 与 `gate0/summary.md`；本文件中每个「实际观测」都与这两份机器产物一致。

**执行顺序说明（偏离披露）**：`criteria.json` 的固定顺序是「构造探针 → Gate 0 → 性能腿」。
阶段 A 只执行 Gate 0，**未先跑构造探针 CP-CR2 / CP-CR3 / CP-CR4E**；这三项的
`CONSTRUCTED` 状态必须由阶段 B 在进入性能腿前补齐。该偏离不改变 Gate 0 的机制结论，
但意味着本目录的 Gate 0 证据在完整轮次里只作「机制证据」，最终判定仍以阶段 B 的顺序为准。

---

## 0. 共同准备

### 0.1 仪器（只在 Gate 0 用；性能腿全程关闭）

| 开关 | 用途 | 出现在 |
|---|---|---|
| `PERI_NATIVE_GATE_TRACE=1` | worker stderr 的复核汇总行与逐库行 | G0-1/2/3/4/5/6/8 |
| `PERI_DIAG_SLOW=1`、`PERI_DIAG_RPC_LINK=1`、`PERI_DIAG_DIR=<0700 私有目录>` | 既有 authority RPC sink（`authority_rpc_link` 事件） | G0-1/2/4/5 |
| `PERI_HRANA_EXPERIMENTAL=1` | 打开 Hrana HTTP 路由（`platform/service.go`） | 所有走 `v3/pipeline` 的栈 |
| 无 | G0-7 只起单个 worker 进程，不建栈 | G0-7 |

不新增任何指标代码（R82 D1 沿用）。

### 0.2 trace 契约（逐字）

```
NATIVE_LEASE_REVALIDATE pass=<u64> interval_ms=<u64> polled=<u64> skipped=<u64> ok=<u64> revoked=<u64> mismatch=<u64> errors=<u64> elapsed_us=<u128>
```

逐库行：`outcome=revoked … reason=<redeemed|superseded>`；`outcome=error`；`outcome=recovered`。
trace 行本身没有时间戳，G0-1/G0-2 用同一 pass 的 `get_database_state` 事件 `ts_unix_ms` 作时间代理。

### 0.3 G0-1 的计数区间（用实测 W 代入，不假设 30 s）

`n_lo = floor(W / (interval + 100))`；`n_hi = 1 + floor(W / (0.8 × interval))`；
断言区间 `[floor(0.8 × n_lo), n_hi]`。实测 `W < 10 × interval` 的窗口不作为证据（延长时间重跑）。

### 0.4 环境与二进制

- 平台 `a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560`（base 与 cand 逐字节相同）；
- 候选 worker `b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61`；
- 对照 worker `1330e3990042eb5d311fc481e841ba42f78c7777758af76bc8a9883edf467987`（base 导出树）；
- launcher `10c44c8a047f9c88c543fffd5e6fd5dd45817abe382a89fc3f1b4995b580c793`（`git show e5607b14:prototypes/v1/platform/dev.py`）；
- 全部二进制由 `git archive <commit> | tar -x` 的干净导出树构建；worker 树补齐固定 submodule
  `prototypes/p0/turso` @ `24a3a460`；`go version -m` 的 `vcs.` 行数 = 0。
- 宿主 `Darwin 25.5.0 arm64`；端口 25084–25099（每个栈一个全新 run 目录与全新本地卷）。

---

## G0-1 周期真实存在且与 interval 一致

- **命令**：`python3 gate0/scripts/g01.py`（单 worker 单库，F 臂 `interval=1000`，Hrana F1 线形状
  `[execute SELECT 1, close]`，每 100 ms 一次、窗口 30.5 s），随后 `python3 gate0/scripts/g01_eval.py`。
- **期望**：行数落在用实测 W 代入的区间内；`pass` 从 1 起严格连续；相邻 pass 的时间代理间隔
  ∈ [775,1600] ms；每行 `interval_ms=1000`；9 字段逐字匹配；无 `pass_failed`。
- **实际观测**：窗口内 **34 行**；`W = 31,750 ms` → `n_lo=28`、`n_hi=40`、区间 **[22,40]**；
  整轮 `pass` **1..48** 连续（`count=48`，无重复）；相邻间隔 **851–1095 ms**（n=33）；
  `interval_ms` 全为 1000；9 字段逐字匹配；`pass_failed` 0 行；窗口内 305 个请求全部 HTTP 200。
- **状态**：`PASS`
- **证据**：`gate0/raw/g0-1-s1-arm-f.json`、`gate0/raw/g0-1-g0-2-g0-6f-g0-8-s1-eval.json`、
  `gate0/raw/g0-1-trace.log`、`gate0/raw/g0-1-trace-full.log`

---

## G0-2 复核真的访问 authority，且请求路径零新增

- **命令**：同一窗口（`g01.py` 的 sink 采样）＋ `python3 gate0/scripts/g05.py A`（A 臂 20 条 F1）
  ＋ `python3 gate0/scripts/eval_rest.py`（六条 diff 机械检查）。
- **期望**：`get_database_state` 事件数 = 各行 `polled` 之和（±10%），且 sink 的
  `rust-slow-<pid>.status.json` 的 `dropped==0`、`write_errors==0`；F 臂 `validate_session=0`；
  `validate_lease` 全部来自 acquire/renew 上下文；A 臂 `validate_session ≈ 1.0/请求（±10%）`；
  `get_database_state` 的 p50 ≤10 ms、p95 ≤50 ms、`result=ok ≥99%`；候选 diff 的六条机械检查
  (a1)(a2)(a3)(a4)(b)(c) 全部成立。
- **实际观测**：事件 **34 = polled 34**（ratio 1.0），三个进程的 status.json 都是
  `dropped=0 / write_errors=0`；F 臂 `validate_session=0`；`validate_lease=2`，其 parent 均**不在**
  burst 的 request id 集合内（`parents_in_burst=[]`），`lease_id` 前后同为
  `36a700ab6bb9e90458baa15f00fb7c32`（无 DB 重新加载），`renewal_sequence` 0→2；A 臂
  `validate_session=20/20=1.000`；`get_database_state` **p50 6.804 ms / p95 21.228 ms / ok 1.0**。
  diff：a1=6 项、a2=3 项、a3=3 项、a4=12 项（无第 13 项）；provider.rs 恰 **2 个 hunk**
  （`@@ -4 +4,3 @@` 与 `@@ -122,0 +125,25 @@`）、**+28 / −1**；(c) 段 0 行。
- **状态**：`PASS`
- **证据**：`gate0/raw/g0-2-diff.txt`、`gate0/raw/g0-1-s1-arm-f.json`、
  `gate0/raw/g0-1-g0-2-g0-6f-g0-8-s1-eval.json`、`gate0/raw/g0-5-eval-final.json`

---

## G0-3 撤销动作可见且粒度正确

- **命令**：`python3 gate0/scripts/g03.py`（`interval=50`；phase A 单库 revoke → 请求驱动 re-grant →
  关闭会话后取 seats；phase B 建第二个库并撤销它）。
- **期望**：revoke 后 ≤400 ms 出现 `outcome=revoked … reason=redeemed`；下一个汇总行
  `revoked=1 / mismatch=0`；3a 存在采样点同时满足 `mode=revoked`、`remaining_ttl_ms=0`、
  `epoch == revoke 前`；3b 之后另一个采样点 `epoch == revoke 前 + 1` 且 `mode` 为 acquiring 或更高；
  close 后 ≤2 s 内 `session_seats == 0`（采样间隔 ≤500 ms）；撤销只影响被撤销的库。
- **实际观测**：revoke 后 **4.93 ms** 出现
  `level=warn event=lease_revalidation outcome=revoked database=local_default/demo reason=redeemed`；
  下一个汇总行 `pass=121 … revoked=1 mismatch=0 errors=0`；**3a**：`epoch=1 / mode=revoked / ttl=0`
  （revoke 前 epoch=1）；**3b**：`epoch=2 / mode=acquiring`；close 后 seats 采样 **0**；
  phase B 撤销 `second`（owner=worker-b）后 worker-a 汇总 `23→32`、末行 `ok=1 revoked=0`，
  `demo` 的 revoked 行只有 phase A 的 1 条、`second` 的 revoked 行 1 条；
  采样 **6,710 点**、间隔 max **5.056 ms**。
- **状态**：`PASS`
- **证据**：`gate0/raw/g0-3-polls.json`、`gate0/raw/g0-3-samples.jsonl`

---

## G0-4 误撤销为 0（守住续租窗口）

- **命令**：`python3 gate0/scripts/g04.py`（`interval=50`、165 s F1 循环，控制器正常续租）＋
  `cargo test --release --locked --test lease_revalidation a_renewal_that_the_worker_has_not_seen_does_not_invalidate`
  ＋ `python3 gate0/scripts/eval_rest.py`。
- **期望**：窗口内所有汇总行 `revoked=0` 且 `mismatch=0`；请求 100% 成功；authority
  `binding.renewal_sequence` 增量 ≥10；`validate_lease` sink 事件 ≥1 且与 burst request id 无交集；
  Rust harness 用例通过。
- **实际观测**：**1,565** 条汇总行、`revoked!=0: 0`、`mismatch!=0: 0`；**1,650/1,650** HTTP 200；
  `renewal_sequence 0 → 11`（Δ=**11**，窗口 165.008 s）；`validate_lease=11`，`in_burst=[]`；
  Rust 用例 **1 passed / 0 failed**；launcher-stop clean。
- **状态**：`PASS`
- **证据**：`gate0/raw/g0-4-raw.json`、`gate0/raw/g0-4-eval.json`、`gate0/raw/g0-4-rust-harness.log`

---

## G0-5 关掉即旧行为（精确性）

- **命令**：`python3 gate0/scripts/g05.py all`（A 臂：`PERI_SESSION_VALIDATION_LOCAL=0`+`interval=0`；
  C0：候选 worker + `interval=0` + 本地校验默认；B0：base worker（`e7242ea0`）+ `interval=0`）
  ＋ `python3 gate0/scripts/eval_rest.py`。
- **期望**：`interval=0` 时 0 trace 行、0 `get_database_state`、0 `pass_failed`；C0 与 B0 在同负载
  （20 条 F1）下 audit 记录数与 journal appends 增量相等（±0）；C0 的 `validate_session` 仍为 0/请求；
  再设 `PERI_SESSION_VALIDATION_LOCAL=0` 后回到 ≈1/请求；同会话缓存读仍返回旧行（缺陷 B 对照）。
- **实际观测**：C0 `trace_lines=0`、`get_database_state=0`、`validate_session=0`；audit **60 vs 60**、
  journal appends **40 vs 40**（C0 vs B0）；A 臂 `validate_session=20/20=1.000`；
  revoke 前后同一会话都读到 `[[201]]`（陈旧读原样复现）；三臂各 20/20 HTTP 200，launcher-stop 全 clean。
- **状态**：`PASS`
- **证据**：`gate0/raw/g0-5-arms.json`、`gate0/raw/g0-5-arms-C0.json`、`gate0/raw/g0-5-arms-B0.json`、
  `gate0/raw/g0-5-eval-final.json`、`gate0/raw/g0-5-binaries.txt`、`gate0/raw/g0-5-binaries.json`

---

## G0-6 复核不写 durable

- **命令**：`python3 gate0/scripts/g06_c.py`（C 臂 `interval=0`，30 s F1，同负载）＋
  `python3 gate0/scripts/eval_rest.py`（与 F 臂 `g01.py` 的 30.5 s 窗口对比）。
- **期望**：两臂 audit 记录数增量相等（±0）；journal appends 增量相等（±0）；两臂审计链
  `head == tail` 且无缺号；worker 侧 state/audit 目录的文件数量与最大 mtime 只由原负载驱动。
- **实际观测**：audit Δ **924 = 924**；journal appends Δ **616 = 616**；两臂 `head_equals_tail=True`
  且 `next_expected=1379/1379`；目录清单 owned-proof 4/4、audit 4/4、state 0/0、cache-a 2/2、
  cache-b 0/0（F/C 逐项相等）。
- **偏离**：backend 的对象数 F=4951 / C=4902（Δ49，Δbytes=40,492 B）。两者是独立 seed 的
  内容寻址本地对象库，名字与数量不能跨 run 比较；F/C 的逻辑写入量（audit 924 条、journal 616）
  完全相同，且 F 只多 1 次 renew（32.3 s vs 30.5 s 窗口）。该差异不作为复核写入的证据，
  也不能据此证明无写入；冻结断言针对 worker 侧 state/audit 目录，这两类目录在 F/C 两臂完全一致。
- **状态**：`PASS`
- **证据**：`gate0/raw/g0-6-s6-arm-c.json`、`gate0/raw/g0-1-s1-arm-f.json`、
  `gate0/raw/g0-6-eval.json`、`gate0/raw/g0-6-dir-inventory.json`

---

## G0-7 非法 interval 必须在启动前失败

- **命令**：`python3 gate0/scripts/g07.py`（8 个注入值，每个值单独起一个 worker 进程，不建栈）＋
  `python3 gate0/scripts/g0_7_post.py`（注入之后重新建立完整主栈并服务 20 条 F1）。
- **期望**：`49` / `30001` 启动失败且 stderr 含 `PERI_LEASE_REVALIDATE_INTERVAL_MS must be 0 (disabled)
  or within [50, 30000]`；`0` 启动成功且无 trace 行；`50` / `30000` 启动成功；`abc` / `-1` / 空串
  启动失败且 stderr 含 `must be an integer number of milliseconds`；故障注入后主栈仍可正常建立。
- **实际观测**：8/8 按预期（`low-49`、`high-30001` exit 1 且命中区间文本；`zero`/`min-50`/`max-30000`
  监听成功、`alive=True`、trace 0 行、SIGTERM 退出；`alpha`/`negative`/`empty` exit 1 且命中整数文本）。
  注入于 `2026-11-09T02:40:26Z` 完成后，主栈（authority+platform+worker-a/worker-b）于
  `2026-11-09T02:49:09Z` 建立，seed exit 0，服务 **20/20**，launcher-stop clean。
- **状态**：`PASS`
- **证据**：`gate0/raw/g0-7-injection.json`、`gate0/raw/g0-7-post-injection.json`

---

## G0-8 无计数型指标（R82 D1 的负向核验）

- **命令**：`python3 gate0/scripts/eval_rest.py`（`grep -rn revalidat` 与 `git diff --name-only`
  的原始输出写入 `g0-8-static.txt`）＋ 平台/worker 的 metrics 键集快照（`g01.py` 前后各一次）。
- **期望**：`grep -rn revalidat prototypes/v1/src/metrics.rs prototypes/v1/src/work_metrics/` 0 命中；
  平台 `GET /v1/metrics` 的 result 键集不含任何 lease/revalidat 键；worker `get_metrics` 的 result
  键集同样不含；候选 diff 未修改 `metrics.rs`、`work_metrics/`、`platform/metrics.go`。
- **实际观测**：`grep_exit=1`（0 命中）；平台 result **34** 个顶层键、命中 `[]`；worker result
  **15** 个顶层键、命中 `[]`；`git diff --name-only` 的 `touched_count=0`。
- **状态**：`PASS`
- **证据**：`gate0/raw/g0-8-static.txt`、`gate0/raw/g0-1-g0-2-g0-6f-g0-8-s1-eval.json`

---

## Gate 0-X1 持续窗口的仪器合格性

- **命令**：`python3 gate0/scripts/g0_x1.py`（C 臂、同一二进制、两次连续
  `X1S.c8-sustained` 形状：8 客户端 × 500 请求，100 预热 + 400 计时，16 个计时块，
  块间 1.2 s，初始 refill 1.5 s；每次全新 run 目录与全新卷；产物在
  `legs/_gate0-x1-run1|run2`，**不计入 84 腿**）。
- **期望**：`abs(ln(tp1/tp2)) ≤ 0.10`（`summary.blocks[warmup=false]` 的 `Σrequests / Σwall_ms`）；
  两次运行的 `slow_rate` 都 ≤ 0.35（`slow_rate = #{duration_ns > 4×p50}/n`）；
  `block_gap_seconds` 与 `initial_refill_seconds` 都 ≤ 5.0 且 `calibration.requests == concurrency`、
  `calibration.failures == 0`。
- **实际观测（采纳对）**：`tp1=1,292.1 qps`、`tp2=1,218.9 qps`，`ratio=1.0601`、
  **`abs(ln)=0.0584 ≤ 0.10`**；`slow_rate 0.1478 / 0.1675`（≤0.35）；`block_gap 1.2 s`、
  `initial_refill 1.5 s`、`calibration 8/8、failures=0`；两次运行各 4,000 条 raw 记录、
  3,200 条计时记录、16 个计时块。
- **偏离**：第一次合格装载（attempt 2）的两次运行 **未通过** `repeat`：`tp1=1,319.4 /
  tp2=1,111.9 qps`、`abs(ln)=0.1711 > 0.10`；按冻结文本保留数据
  （`legs/_gate0-x1-attempt2-repeat-fail/`）并使用 1 次允许的重跑（`on_failure` 允许重跑、
  禁止重跑到通过；上限 2 次），重跑对通过。更早的 attempt 1 因平台未设
  `PERI_HRANA_EXPERIMENTAL=1` 导致全部请求 404（3,200/3,200 计时记录 `http_404`），
  未构成测量，原始产物保留在 `legs/_gate0-x1-attempt1-404/`。
- **状态**：`PASS`（采纳对；失败对与全部尝试均已留证）
- **证据**：`gate0/raw/g0-x1-eval.json`、`gate0/raw/g0-x1-run1.json`、`gate0/raw/g0-x1-run2.json`、
  `legs/_gate0-x1-run1/summary.json`、`legs/_gate0-x1-run1/raw.jsonl`、
  `legs/_gate0-x1-run2/summary.json`、`legs/_gate0-x1-run2/raw.jsonl`、
  `legs/_gate0-x1-attempt2-repeat-fail/eval-g0-x1.json`、`legs/_gate0-x1-attempt1-404/`

---

## 结论格式

`gate0/gate0-results.json` 逐项为
`{id, status(PASS|FAIL), assertions:[{text, observed, pass}], evidence:[relpath], deviation}`；
`gate0/summary.md` 是同一内容的人读版本。**任何一项 FAIL 即停止本轮 performance 阶段**，
并按本文件的裁定区分「候选缺陷」与「判据缺陷」——判据缺陷只能回协调者改写后重新冻结，
不得就地放宽。

本目录的 Gate 0 结果：**9/9 PASS**（G0-1…G0-8 + Gate 0-X1）。
