# R77 Gate 0 — W1 形态机制核验（A / B / B0）

三臂各一条独立栈（独立容器 + 全新卷 + 重新导入同一 fixture），
platform 三臂相同 `c4d227c7…`；worker 与 flag 如下；请求形态为 W1 写语句
`[execute(INSERT INTO "w1_gate0" (payload) VALUES ('issue28')), close]` json-pipeline，
先建表，warmup 1 次，然后连发 **20** 个请求。

## 结果

| 臂 | worker | `PERI_SESSION_VALIDATION_LOCAL` | `validate_session` | HTTP | rows_written | dropped_events | clean stop | 审计链 |
|---|---|---|---:|---|---:|---:|---|---|
| a | baseline `00f642d3…` | 未设置 | **40** | 20/20 200 | 20/20 `1/ok` | 0 | clean / terminal_proof_written / unresolved=false | 518 条，chain_ok=true，head==tail |
| b | 候选 `1282a2e7…` | 未设置 | **0** | 20/20 200 | 20/20 `1/ok` | 0 | clean / terminal_proof_written / unresolved=false | 518 条，chain_ok=true，head==tail |
| b0 | 候选 `1282a2e7…` | `=0` | **40** | 20/20 200 | 20/20 `1/ok` | 0 | clean / terminal_proof_written / unresolved=false | 518 条，chain_ok=true，head==tail |

每臂 `stop-exit=0`；`stop-seconds` 0.269 / 0.319 / 0.244 s。
其余 authority 命令：每臂 `append_wal=20`、`validate_lease=1`，b 臂没有
`validate_session`（这正是候选改动要去掉的那一类会话校验）。

## 与冻结判据的预期不一致（如实记录，未改判据）

`criteria.json` 的 `gate0.expected_validate_session` 写的是 **a=20、b=0、b0=20**。
实测是 **a=40、b=0、b0=40**。

原因（机制解释，非判据调整）：

- 那组 20/0/20 的数字来自 R76 Gate 0 的 **F1 形态**（`[execute(SELECT 1), close]`），
  每次请求只有会话打开阶段发一次 authority `validate_session`。
- 本轮 Gate 0 按任务要求改成 **W1 写语句**：每个请求是隐式 open + INSERT。
  写语句路径在会话打开与提交/派发阶段各做一次会话校验，因此每个请求 **2 次**，
  20 个请求 = **40 次**。计数窗口从 warmup 之后开始，建表不计入。
- 方向性与冻结判据完全一致：**a 与 b0 相等（40 = 40），b 为 0**；
  kill switch 精确回落到基线的行为。
- 按任务要求：**不修改判据（已冻结，不可改）、不跳过 Gate 0、不用放宽门禁的方式绕过**。
  这里只记录事实与解释，是否接受该形态下的计数由协调者/验证者裁决。

## 环境注入证明（`/proc/<worker-pid>/environ` 片段）

- b0：三个 worker 进程都带 `PERI_SESSION_VALIDATION_LOCAL=0`
  （`gate0/b0/binaries.txt`、`gate0/b0/gate0-run/gate0.json` 的 `worker_env`）。
- b：三个 worker 进程都没有该变量
  （`gate0/b/binaries.txt`、`gate0/b/gate0-run/gate0.json` 的 `worker_env`）。
- a：同样未设置（`gate0/a/…`）。

launcher 副本的转发逻辑另做了单元级验证：

```bash
python3 - <<'PY'
import importlib.util, os
os.environ["PERI_SESSION_VALIDATION_LOCAL"] = "0"
for name, path in (("dev", "prototypes/v1/platform/dev.py"),
                   ("dev_r77", "docs/performance-review/2026-11-07-r77-w1-effect-size/scripts/dev_r77.py")):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    out = module.experimental_environment({"PATH": "/usr/bin"})
    print(name, "forwards=", "PERI_SESSION_VALIDATION_LOCAL" in out)
PY
# dev forwards= False
# dev_r77 forwards= True
```

## 候选机制核对（耐久条款 f）

`gate0/candidate-diff.txt`：`git diff --stat 36d402e..a655fa8` 仍是 4 个文件
（`object_store.rs`、`object_store/metrics.rs`、`ownership/provider.rs`、
`ownership/tests.rs`），不含 `src/authority/` 与 journal/audit/durability 路径。

## 证据索引

- `gate0/<arm>/leg.txt` — 端口、容器、卷、三份二进制与 launcher/驱动脚本 SHA-256
- `gate0/<arm>/binaries.txt` — 宿主机与容器内 `sha256sum`、worker 环境变量片段
- `gate0/<arm>/seed.txt` — fixture 导入与校验（201 / 8625 / 20177069 / focus 8625）
- `gate0/<arm>/gate0-run/gate0.json` — 命令计数、状态、行数、dropped、worker_env
- `gate0/<arm>/gate0-run/diag/` — worker diag sink 原始 JSONL 与 status 文件
- `gate0/<arm>/driver-gate0.txt` — 驱动原始输出
- `gate0/<arm>/launcher-stop.json`、`audit-verify.json`、`stop-exit.txt`
- `gate0/candidate-diff.txt` — 条款 f 的 diff 复核

## 边界

Gate 0 只证明机制生效与 kill switch 精确回落；它不是性能测量，
不产生任何延迟数字，也不构成对 W1 效应量的判决。A/B 主测量尚未运行。
