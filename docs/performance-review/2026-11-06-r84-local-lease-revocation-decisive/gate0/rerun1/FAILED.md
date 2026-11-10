# rerun1 FAILED — G0-7（在 Gate 0-X1 之前停止）

- 时间（UTC）：`2026-11-09T03:47:28Z`（gatecheck_8 返回 `status=FAIL` 后立即停止）
- 失败步骤：`gatecheck_8` —— 用 `R84_G0_SKIP_X1=1` 只求值 G0-1…G0-8 的开跑前筛查（写 scratch，
  不碰 canonical 产物）得到 `status=FAIL`，唯一失败项是 **G0-7 的第 5 条断言**。
- 处理：按 `gate0/rerun1/PRECOMMIT.md` 的停止规则，**不进入 performance 阶段**；
  **Gate 0-X1 没有开跑**。按最严口径，`rerun1` 这个 epoch 占用的就是最后一个槽位（第 2/2 次），
  本次只是没有使用它；**不得**把它当作「还剩一次可以另开第三轮」的理由。
- 原始输出：`gate0/rerun1/run.log`；本轮 raw 证据：`gate0/raw/`（完整副本 `gate0/rerun1/attempt-1/`）。
- 未清 marker、未强启、未删卷、未裁减测试集、未就地放宽任何断言。

## 失败项

| 门 | 状态 | 说明 |
|---|---|---|
| G0-1 | PASS | — |
| G0-2 | PASS | — |
| G0-3 | PASS | — |
| G0-4 | PASS | 含 Rust harness `1 passed` |
| G0-5 | PASS | A / C0 / B0 三臂 |
| G0-6 | PASS | — |
| **G0-7** | **FAIL** | 第 5 条断言「故障注入后主栈仍可正常建立」的布尔值为 `false`，见 `DIAGNOSIS.md` |
| G0-8 | PASS | — |

## 事实（`gate0/raw/g0-7-post-injection.json`）

- 主栈确实建立：authority + platform + worker-a/worker-b；
- `seed.exit_code = 0`；
- 请求 `20/20` 成功；
- `launcher_stop = {outcome: "clean", reason: "terminal_proof_written", unresolved_operations: false,
  hmac_verified: true}`；
- 唯一不成立的是**时间戳的整秒严格比较**：`post.started_utc = 2026-11-09T03:47:14Z` 与
  `g7.started_utc = 2026-11-09T03:47:14Z` 相同，`>` 为 `false`。

详细分析、与冻结文本的对照、以及可选处置见 `DIAGNOSIS.md`。本轮**没有**修改
`build_results.py` 的断言编码（`gate0.md` 明写：判据缺陷「只能回协调者改写后重新冻结，不得就地放宽」）。

## 预算与后续

- Gate 0-X1：预算按最严口径 **2/2 已用尽**（`attempt2-repeat-fail` 记 1，`rerun1` 记 2）。
  `rerun1` 的 X1 本次未开跑，该槽位只能用于 `rerun1` 本身的重执行，**不得**作为第 3 次使用。
- 若协调者决定重跑 G0-7 的注入后主栈（加一段可判读的时间间隔，不改任何断言），
  需要重新执行 `g0_7_post.py` → `eval_rest.py` → 开跑前筛查 → X1 → `build_results.py`；
  `run-rerun1.sh` 可以从 `g0_7_post` 起重跑（其余 7 门的 raw 已存在）。
- 若协调者判定这是「判据缺陷」，则须改写断言编码并重新冻结，本轮不得自行放宽。
