# r84 Gate 0 — 执行记录与复跑说明

本目录是 `gate0.md` 的机器证据：每个门一个（或几个）原始记录，加上由
`gate0/scripts/build_results.py` 生成的 `gate0-results.json` / `summary.md`。
**状态词只有 PASS / FAIL**；本轮结果 **9/9 PASS**（G0-1…G0-8 + Gate 0-X1），
两处偏离已写进结果与 `gate0.md`（G0-6 的 backend 对象数、Gate 0-X1 的一次重跑）。

## 1. 目录

| 路径 | 内容 |
|---|---|
| `gate0-results.json` | 权威机器结果（`{id,status,assertions,evidence,deviation}`，9 项） |
| `summary.md` | 同一内容的人读表 |
| `raw/` | 逐门原始记录（见下） |
| `scripts/` | 全部执行脚本；每个都能独立重跑 |
| `scripts/build_results.py` | 只做聚合，不产生任何测量值 |

`raw/` 的主要文件：

- `g0-1-s1-arm-f.json`、`g0-1-g0-2-g0-6f-g0-8-s1-eval.json`、`g0-1-trace.log`、`g0-1-trace-full.log`
- `g0-2-diff.txt`（六条 diff 机械检查的原始输出，分 (a1)…(c) 段）
- `g0-3-polls.json`、`g0-3-samples.jsonl`
- `g0-4-raw.json`、`g0-4-eval.json`、`g0-4-rust-harness.log`
- `g0-5-arms.json` / `-A/-C0/-B0.json`、`g0-5-eval-final.json`、`g0-5-binaries.json` / `.txt`
- `g0-6-s6-arm-c.json`、`g0-6-eval.json`、`g0-6-dir-inventory.json`
- `g0-7-injection.json`、`g0-7-post-injection.json`
- `g0-8-static.txt`
- `g0-x1-run1.json`、`g0-x1-run2.json`、`g0-x1-eval.json`

Gate 0-X1 的两次运行目录在 `../legs/_gate0-x1-run1`、`../legs/_gate0-x1-run2`
（下划线前缀，checker 跳过，不计入 84 腿）；未采用的两对尝试保留在
`../legs/_gate0-x1-attempt1-404/`（传输开关缺失，全部 404）与
`../legs/_gate0-x1-attempt2-repeat-fail/`（repeat 未过）。

## 2. 二进制与启动器

| 角色 | sha256 |
|---|---|
| 平台（base 与 cand 逐字节相同） | `a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560` |
| 候选 worker | `b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61` |
| 对照 worker（`e7242ea0` 导出树） | `1330e3990042eb5d311fc481e841ba42f78c7777758af76bc8a9883edf467987` |
| launcher `dev.py` | `10c44c8a047f9c88c543fffd5e6fd5dd45817abe382a89fc3f1b4995b580c793` |
| `peri` CLI（G0-3 phase B） | `22f32d099e0499be177a16ee2ddcc3717039e91862b97339a887a9ea18cd3e26` |

构建：`git archive <commit> | tar -x` 干净导出 + 固定 submodule
`prototypes/p0/turso` @ `24a3a460`；平台 `GOOS=darwin GOARCH=arm64 CGO_ENABLED=1
go build -trimpath -buildvcs=false`（`vcs.` 行 = 0）；worker `ulimit -n 92160 &&
cargo build --release --locked --bin peri-loom-v1`（rustc 1.98.1）。

**worker 二进制与 R83 不同**（R83 为 `a2671aa7…`）：cargo 不 remap 源码路径，导出树的绝对路径
（`/private/tmp/r84-stageA-exec/src/cand/...`，244 条嵌入字符串）进入二进制，因此跨目录重建必然不同。
按 `verdict_rules_addendum_v84.carry_over_precondition`，四个 sha256 不全部相同 ⇒ **r84 不得沿用
R83 的任何门禁实测**，retention / write_w1 / non_inferiority_h1 / F1 / L1 都必须在本轮完整重测。

## 3. 端口与运行目录

- 端口 25084（G0-1/G0-2/G0-6-F/G0-8、G0-7 后重建的主栈）、25085（G0-2 A 臂）、25087（G0-3）、
  25088（G0-4）、25090（G0-5 C0）、25092（G0-5 B0）、25093（G0-6 C 臂）、
  25086/25089/25091/25094–25098（G0-7 八个单独 worker）、25099 + 25084（Gate 0-X1 两次运行）。
- 未使用禁用段 19600–19719、20101–20108、20301–20308、21400–21647、21900–21909、21999、23332、
  24300–24340、24400–24499、24550–24556、24600–24671、24700–24799、24800–24820。
- run 目录：`/private/tmp/r84-stageA-exec/runs/g0-*`，每个栈一个全新目录，**全部保留**。
- 所有 Gate 0 栈以 SIGTERM 干净停止（`launcher-stop.json` 为
  `clean / terminal_proof_written / unresolved_operations=false`，退出码 0）。

## 4. 资源门与观测器

- 起栈前资源门（2026-11-09T02:21Z 与 02:53Z 两次采样）：
  `reclaimable_gib = 10.389 / 9.816`（阈值 3.0），`df -g /private/tmp` 可用 `163 / 161 GiB`（阈值 8.0）。
- **缺口（如实记录）**：Gate 0 的每个栈没有像性能腿那样逐栈落盘资源门两项；上面是 Gate 0 窗口前后的
  两次采样。性能腿由 `legs/scripts/leglib.py` 逐腿记录（`memory_reclaimable_gib_with_inactive`、
  `disk_free_gb`），阶段 B 必须按该口径补齐。
- 观测器只在本目录的 Gate 0 栈内开启；性能腿必须全 0（`protocol.md` §2.3）。

## 5. 复跑命令（按顺序）

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
mkdir -p /private/tmp/r84-stageA-exec/g0/logs
cd /private/tmp/r84-stageA-exec/g0
python3 -B "$D/gate0/scripts/g01.py"        # G0-1/G0-2/G0-6F/G0-8 栈（30.5 s）
python3 -B "$D/gate0/scripts/g01_eval.py"
python3 -B "$D/gate0/scripts/g05.py" all     # G0-5 A/C0/B0
python3 -B "$D/gate0/scripts/g03.py"         # G0-3
python3 -B "$D/gate0/scripts/g04.py"         # G0-4（165 s）
cd <cand export>/prototypes/v1 && ulimit -n 92160 && \
  cargo test --release --locked --test lease_revalidation \
  a_renewal_that_the_worker_has_not_seen_does_not_invalidate \
  > "$D/gate0/raw/g0-4-rust-harness.log" 2>&1
cd /private/tmp/r84-stageA-exec/g0
python3 -B "$D/gate0/scripts/g06_c.py"       # G0-6 C 臂（30 s）
python3 -B "$D/gate0/scripts/g07.py"         # G0-7 八个注入
python3 -B "$D/gate0/scripts/g0_7_post.py"   # G0-7 注入后的主栈
python3 -B "$D/gate0/scripts/g0_x1.py"       # Gate 0-X1 两次运行
python3 -B "$D/gate0/scripts/eval_rest.py"   # 派生 eval 文件 + diff/static 证据
python3 -B "$D/gate0/scripts/build_results.py"
```

注意：`g0_x1.py` 会先删除同名 launcher 日志（否则上一次的 `{"ready": true}` 会让死栈被误判为就绪，
stage A 的第一次尝试就是这么失败的）；每个脚本的 `LABEL/RUN/PORT` 常量在文件头，重跑请用新的
`RUN` 目录，否则 launcher 的 dirty-marker 语义会拒绝启动。
