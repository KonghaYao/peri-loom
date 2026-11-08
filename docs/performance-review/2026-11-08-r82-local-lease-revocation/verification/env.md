# R82 环境记录（Gate 0 + 对抗矩阵第一阶段）

本文件只记录本轮**实际使用的环境**与偏离；所有数字来自本轮 `/private/tmp/r82/` 下的原始输出。

## 1. 判据身份（开跑前核对，5/5 匹配）

| 文件 | sha256 | 匹配 |
|---|---|---|
| `criteria.json` | `fc70e8ff6f0d2bf1c985ef47225ff00c0d3830b5cebb671d389694e5450c96a4` | 是 |
| `protocol.md` | `579c6fbdbe932d136561ded74232d33c5af7164c1fce08b4de62df94d0a204cd` | 是 |
| `gate0.md` | `51560eec25ca6d838954107c6431d375ac1314ea8cec277fe9164ebfcd095a2f` | 是 |
| `adversarial.md` | `0f7d1848a43bf2e045e12c4e1e3e5e0853ab63a5fbb18fde54ca0393aa33b20a` | 是 |
| `freeze.txt` | `36ba446fea2a16fdb31dd127b0f01d198752f796539dc04e28fd9803128d243f` | 是 |

worktree：`/private/tmp/r82/base-main`，HEAD `d3888e881edaa2ab2d732d211f26ac60af327a8a`，开跑时
`git status --porcelain` 为空。

## 2. 二进制与工具链

| 角色 | 路径 | sha256 | strings 核验 |
|---|---|---|---|
| 平台（A/C/F 唯一） | `/private/tmp/r82/bin/peri-platform-r82-cand` | `043b81d0ed2990ed6ac706f77be502e654df922e8418f90cb3d0fd4df64e1feb` | `PERI_LEASE_REVALIDATE_INTERVAL_MS` = 0 |
| worker（A/C/F 唯一） | `/private/tmp/r82/bin/worker-r82-cand` | `29c6245931cfb2be412fd9bd2b9733fb241a7b82de6197af05ebdc83af25faac` | `NATIVE_LEASE_REVALIDATE` = 1 |
| 平台（仅 G0-5 对照） | `/private/tmp/r82/bin/peri-platform-base` | `722785f4319cbb9cdc54c7f2093a3eae79fb1980ed92be0671b27d7e3a5e382e` | — |
| worker（仅 G0-5 对照） | `/private/tmp/r82/bin/worker-base` | `7e341db3b6f195a55ab43f592bf1c4d76fdeef163312a84679839b9f67e00457` | `lease_revalidation` = 0 |

工具链：`go1.27.3 darwin/arm64`、`rustc 1.98.1 (48a229cea 2026-09-01)`、Darwin arm64、
24.0 GiB RAM、可用磁盘 184 GiB（开跑前）。`ulimit -n 92160` 用于所有 launcher / cargo。

## 3. Launcher

`dev.py` 使用**候选提交的版本**，因为 `protocol.md:24` 把 launcher 定义为
「仓库内 `prototypes/v1/platform/dev.py`（候选提交版本；两处转发 `:1022` 白名单、`:3293`
`worker=True`）」，而 `main` 树的版本不含这两个转发（直接用 main 的 `dev.py` 会让开关到不了
worker）。

- 来源：`git -C /private/tmp/r82/base-main show e5607b14:prototypes/v1/platform/dev.py`
- 副本：`/private/tmp/r82/r82v/dev-r82.py`，sha256
  `10c44c8a047f9c88c543fffd5e6fd5dd45817abe382a89fc3f1b4995b580c793`
- 与 `main`（`d3888e88`）版本 `9ef52b881f294de02f45e700322c2b8ba82cb8e4296c1db5d004b3568fb12d60`
  的差异：`12 +++++++++---`（9 插入 / 3 删除），与候选提交 `e5607b14` 对 `dev.py` 的 diff
  逐字一致（`git diff 5f811433 e5607b14 -- prototypes/v1/platform/dev.py` 同形）。
- **仓库内文件一个字节都未修改**；所有栈都由该副本启动。

## 4. 栈表（本轮的 run 目录与端口）

所有栈都在 `/private/tmp/r82/r82v/<name>/`；每条栈使用全新 run dir、全新卷、重新 seed
（`docs/performance-review/2026-11-04-r56-cursor-page-pipeline/fixture/seed_fixture.py`，
sha256 `092c2ad78024084cc9364de6b7710276e2fd04a03a552cc61dd1699f86626210`，
threads=201 / messages=8625 / chars=20177069 / focus=8625）。

| 栈 | 端口 | interval | local | worker | 用途 | 停止 |
|---|---|---|---|---|---|---|
| s1-f-1000 | 22010 | 1000 | 未设 | cand | 失败：`PERI_DIAG_DIR` 非私有目录，dev.py 拒绝启动 | 未启动 |
| s1-f-1000b | 22010 | 1000 | 未设 | cand | G0-1 / G0-2(F) / G0-8 键集 | clean |
| s2-f-50 | 22020 | 50 | 未设 | cand | G0-4（20 s 预热尝试） | clean |
| s2b-f-50 | 22030 | 50 | 未设 | cand | G0-3/AM-1 第一次 revoke（命中） | clean（补停） |
| s2c-f-50 | 22040 | 50 | 未设 | cand | G0-3/AM-1 第二次（未命中）、AM-2、AM-11 | clean |
| s2d-f-50 | 22050 | 50 | 未设 | cand | G0-3/AM-1 第三次（未命中，落盘为 `gate0/evidence/g0-3-revoke.json`） | clean（补停） |
| s3-c-0 | 22090 | 0 | 未设 | cand | C 臂：G0-5 / G0-6(C) / AM-8 | clean |
| s4-base | 22110 | 0 | 未设 | **base** | G0-5 对照臂 | clean |
| s5-a | 22120 | 0 | `0` | cand | A 臂：G0-2.4 / G0-5.4 | clean |
| s6-f-1000 | 22100 | 1000 | 未设 | cand | G0-6(F：load 200 + tail 15 s) | clean |
| s7-am5 | 22060 | 50 | 未设 | cand | AM-5（SIGSTOP authority） | clean |
| s8-cr1 | 22070 | 50 | 未设 | cand | CR-1 / CR-1r | unclean（构造）/ recover clean |
| s9-cr3 | 22080 | 50 | 未设 | cand | CR-3 | unclean（构造）/ recover+重启 clean |
| s11-cr4 | 22010 | 50 | 未设 | cand | **作废**：`r82_cr.py` 调用缺 mode，实际 SIGKILL 了 platform | unclean |
| s11b-cr4 | 22030 | 50 | 未设 | cand | **作废**：端口 22030 被 s2b 孤儿占用，启动失败 | 未启动 |
| s11c-cr4 | 22030 | 50 | 未设 | cand | CR-4（pass 期间 SIGKILL worker） | unclean（构造） |

平台配额：默认值未放宽（`max_sessions=16`、`max_concurrent=100`、`requests_per_second=500`、
`max_result_bytes=4 MiB`、`max_sql_bytes=65536`）。TLS 关闭（`--tls=false` 在
`dev.py` 里是 `--tls` 布尔 flag，默认 false；判据文本写 `--tls=false` 但该 CLI 不接受
`=false`，两者等价，见 §7 偏离 D2）。`durability_source=audit_file_v1`（v1 耐久模式）。

## 5. 测量脚本（本轮新增，均只读、不改生产代码）

| 文件 | 作用 |
|---|---|
| `scripts/r82_api.py` | R80 `r80_api.py` 的只读扩展：`retirement`、`deferred_session_close`、审计链连续性、worker cache / platform state 文件快照、键名黑名单脱敏 |
| `scripts/r82_stack.py` | 起/等/停栈；`environ` 只报告两个冻结开关与诊断名 |
| `scripts/r82_harness.py` | `window` / `revoke` / `renew-window` / `cursor` / `grant-supersede` / `signals` |
| `scripts/r82_g0_7.py` | G0-7 非法 interval 注入（独立 worker 进程） |
| `scripts/r82_verify.py` | 直接调用候选 `dev.py` 的 `verify_no_unresolved_operations` |
| `scripts/r82_am5.py` | AM-5 SIGSTOP/SIGCONT authority |
| `scripts/r82_cr.py` | CR-1/2/3/4 的 kill 构造 |
| `scripts/r82_recover.py` | `dev.py --recover` 受支持路径，marker 文件哈希前后对比 |

## 6. 本轮未使用的既有目录

`/private/tmp/peri-r75/`（含明文 token，未读未复制）、`/private/tmp/r76*`、`r77*`、`r78*`、
`r79*`、`r80v`、`r81v*`、`r81c` 均未触碰。唯一存在于宿主上的本轮外 peri 进程
`/private/tmp/r81v2/target-cand/release/peri-loom-v1`（pid 10309）未被停止或修改。

## 7. 偏离（逐条）

| ID | 偏离 | 原因 / 等价性 |
|---|---|---|
| D1 | `dev.py` 用**候选提交的副本**（`/private/tmp/r82/r82v/dev-r82.py`），不是 `main` 树文件 | 判据 `protocol.md:24` 明确要求候选版本；`main` 版本缺两个 worker 转发，直接用会产生假阴性。副本 sha256 与候选一致，仓库文件未改。 |
| D2 | 起栈不传 `--tls=false` | `dev.py` 的 `--tls` 是 `store_true`，`--tls=false` 会被 argparse 拒绝；不传即默认关闭，与判据意图等价。 |
| D3 | G0 栈物理上有两个 worker（`worker-a`/`worker-b`），不是判据写的「单 worker」 | `dev.py` 固定起两个 worker（`dev.py:2903-2911`），无法从 CLI 减到一个。所有 Gate 0 断言只取持有目标库的 `worker-a`（G0-3 的粒度断言取 `worker-b` 为未撤销库），`worker-b` 的空载 `polled=0` 行不参与判定。 |
| D4 | G0-4 用 165 s 窗口（不是 30 s） | 控制面续租周期 ≈15 s（`localLeaseTTL=30 s`，`renewalDue=remaining/2`，`controller/reconcile_schedule.go:116-124`），30 s 窗口内不可能有 ≥10 次续租。 |
| D5 | G0-3 的 revoke 构造重跑 3 次（s2b 命中，s2c/s2d 未命中） | Gate 0/对抗项不受 E1 的 2 次重跑上限约束；每次都是新栈新卷。命中率与原因见 `gate0-results.md` 的 G0-3。 |
| D6 | `r82_harness.py` 的 `window` 在 burst 后额外等 1 s 才读诊断 sink | 诊断 sink 由 worker 异步写入；37 ms 的 burst 若立即读会漏事件（实测过一次）。切片仍按记录的时间戳，不改变窗口定义。 |
| D7 | 时间戳代理：G0-1 的「相邻汇总行间隔」用每个 pass 对应的 `get_database_state` 事件 `ts_unix_ms` 计算 | trace 行本身无时间戳；每个 pass 在 `polled=1` 时恰好一次 `get_database_state`，pass 行在该 RPC 返回后立即打印（`runtime.rs:517-523`），误差为微秒级。 |
| D8 | `worker-a` 的 `get_worker_state` 条目不导出 `generation` | 实测键集 `{binding, database, epoch, mode, remaining_ttl_ms}`（`raw/` 中的 worker_state 快照）。判据 G0-3.3 / AM-1 的 `generation+1` 无法用该接口验证，记为不可验证。 |
| D9 | 一次 `r82_cr.py` 调用缺少 `mode` 参数，误 SIGKILL 了 platform（栈 s11-cr4） | 该次运行作废，未计入任何项；已用正确参数在 s11c-cr4 重跑 CR-4。 |
| D10 | s2b / s2d 两个栈在测量后漏执行 stop，一度成为孤儿进程（launcher + platform） | 事后补停，两者 `launcher-stop.json` 均为 clean；补停输出在 `raw/stacks-stop-2.json`。端口 22030 因此让 s11b 启动失败（作废），CR-4 改用 s11c。 |
| D11 | 未执行 CR-2 与 AM-12 前半的 revoked-窗口写入 | 时间用尽；原因与可达性说明见 `adversarial-results.md`。 |
| D12 | 判据 `criteria.json` 的 `correctness.gate0.conclusion_format` 只允许 `PASS|FAIL`，本报告按任务要求用四值 | `UNVERIFIED` / `PARTIAL` 在 `gate0-results.json` 里额外带 `blocking` 与 `to_close`，不改判据阈值。 |

## 8. 资源与残留

- 全部 16 个栈目录都在 `/private/tmp/r82/r82v/`；所有成功启动的栈均已停止。
- 停止结果：s1-f-1000b / s2-f-50 / s2b-f-50 / s2c-f-50 / s2d-f-50 / s3-c-0 / s4-base /
  s5-a / s6-f-1000 / s7-am5 = `clean / terminal_proof_written / unresolved_operations=false`；
  s8-cr1 = `unclean`（`worker-a exited without a clean proof`，CR-1 的构造要求）；
  s9-cr3 = `unclean`（`platform exited without a clean proof`，CR-3 的构造要求）后经
  `--recover` 与正常重启两次 clean 停止；s11-cr4 / s11c-cr4 = `unclean`（构造要求）。
- 证据目录不包含 `connection.json` / `launch.json` / `platform.json` 全文；`r82_api` 写盘前
  做键名黑名单过滤，本轮所有 JSON 的 `filtered_fields` 均为 0（没有任何含
  `authorization/token/api_key/secret/password/private_key` 的字段被输出）。
