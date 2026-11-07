# R75 独立验证 — 会话校验本地化（session-validation-local）

验证者角色：独立验证，不修改产品代码、不合并/重置分支、不 commit。结论只来自本目录下的原始输出。

- 判据：`criteria.json` SHA-256 `22b9d272ddf09936730fab83ccb6b27dd13c880b416133d0c100482014faf4d2`（与本目录文件一致）
- 人读协议：`protocol.md` SHA-256 `c0a4be464d9b38b7b0ac05cf4fc4afc8a1dd168e1a776f3e06a4bf2361144ba2`（一致）
- 候选分支：`perf/r75-session-validation-local` @ `a655fa88f4be2a98365b494518c50e47d2f759f1`（执行者交付，未 push）
- base：`36d402e`（判据冻结）→ 父 `174cfc3`（代码 base）
- 冻结时间：`2026-11-07T11:57:59Z`；冻结时测量腿数量：0

## 0. 测量前记录的判据解释（先于任何测量腿）

以下解释在首条测量腿之前写入；均取不弱于字面含义的读法。任何与 `criteria.json` 冲突之处以判据文件为准。

1. **每对 p50 比值（B/A）**：一对 = 4 腿 `A/B/B/A`；A 侧样本 = 两条 A 腿的全部 timed 样本（2 × 125 = 250），
   B 侧同理（250）；`ratio = p50(B samples) / p50(A samples)`。6 对取比值中位数，判 `≤0.80`。
   `≥5/6 对 <1.00` 使用同一组每对比值。
2. **Mann-Whitney 双侧 p**：两臂合并的全部 timed 样本（每侧 6 对 × 2 腿 × 125 = 1500）做双侧
   Mann-Whitney U，使用正态近似 + 并列校正 + 连续性校正，判 `p<0.01`。
3. **bootstrap 95% CI**：按**腿**重采样（A 侧 12 条腿、B 侧 12 条腿，各自有放回抽取 12 条并合并），
   每次计算合并 p50 比值，10,000 次，取 2.5%/97.5% 分位；判上界 `<0.90`。随机种子固定 `20261106`，
   脚本 `scripts/aggregate.py` 可复跑。
4. **futility 早停**：完成前 3 对（12 腿）后，若**任一**必需协议的前 3 对比值中位数 `>0.85`，立即停止、
   判方向关闭；`≤0.85` 才补足第 4–6 对。
5. **一腿的内容**：主测量的一腿 = 一个独立 stack + 全新卷 + 重新导入 fixture，随后在**同一栈内依次**执行
   `F1 json`（1 warmup + 125 timed）、`F1 protobuf`（同）、`L1 json`（同）。协议之间不重建栈；
   每个协议各自的 warmup/样本数满足判据。任一协议的任一 timed 样本违反失效条件 → 整腿作废并重跑。
6. **回归门**：一腿 = 独立 stack + 全新卷 + 重新导入，依次执行 `W1.insert/json`、`B1.batch-20/json`、
   `B1.batch-20/protobuf`、`H1.content-20mb/json-cursor`（各 1 warmup + 5 timed），以及 `X1`（每档 100 请求，
   即 harness 合同值）与 `sustained-c8`（R72 预注册的 8 客户端 × 500 请求、1 warmup 块 + 16 timed 块）。
   2 轮 × `A/B/B/A` = 8 腿/侧组。`X1 c8` 与 `sustained-c8` 的 qps 用 8 条腿的中位比值判 `≥0.90`。
7. **F1/L1 回归项**：直接使用主测量的 24 条腿（每协议每侧 1500 样本、6 对 × `A/B/B/A`）作为回归证据。
   这比判据的"2 轮 × 4 腿 × 5 timed"样本更多、窗口相同、二进制相同，属于更严格证据；不另跑弱化版本。
8. **失效条件**：按 `criteria.json` invalidate 列表逐腿执行；`X1` 档出现 429 的样本不得计入中位，
   该腿作废重跑（重跑前的腿目录保留，命名加 `-retry`）。
9. **worker/authority 二进制**：`dev.py` 用同一个 `PERI_RUST_BINARY` 启动 authority、`authority-verify`
   与 owned worker。为让 A/B 的唯一自变量是 worker，本验证使用 `scripts/rust-dispatch.sh`：
   `owned-worker` 走本侧 worker，其余角色一律走**同一份 baseline** Rust 二进制。两侧的 platform
   二进制完全相同。这是对判据 "A/B 仅 worker 二进制不同" 的严格执行（比整份 Rust 二进制替换更强）。
10. **kill switch 注入**：仓库 `dev.py` 不转发 `PERI_SESSION_VALIDATION_LOCAL`。两侧统一使用
    `scripts/dev_r75.py`（仅新增该名字的转发与一段说明，diff 见 `scripts/dev_r75.diff`）。这是判据 §7
    要求的注入手段，属已记录偏离。
11. **Gate 0 计数口径**：worker 侧 `PERI_DIAG_RPC_LINK=1` 的 diag sink 每个 authority 命令完成时写一条
    `event=authority_rpc_link, phase=complete` 事件；统计其中 `command=validate_session` 的条数。
    用 diag 文件的字节行号切分「warmup 后」与「20 条请求后」，只统计新增行。计数探针只在 Gate 0 开启，
    不进入任何性能腿。
12. **观测器**：性能腿全程 `PERI_DURABILITY_OBSERVER=0` / `PERI_SQL_OPEN_OBSERVER=0`（dev.py 缺省即 0，
    并在 `binaries.txt` 记录进程环境证明）；Gate 0 只开 `PERI_DIAG_*`，其数字不进入性能结论。

**测量期间对解释 8 的一处偏离（必须记录）**：X1 的 429 只出现在 **c16**（c1/c4/c8 全部 0×429），
且是固定 500 rps 令牌桶在快栈上的必然结果（重跑会复现）。我没有把整条腿作废重跑，而是
**丢弃 c16 的 429 样本、只用 c8 的 100/100 干净样本做判定**，与任务对 X1 的明确说明一致；
W1/B1/H1/sustained-c8 的数据不受 X1 c16 影响。这个处理比"整腿重跑"弱，故在此显式记录：
若坚持解释 8 的字面（整腿作废），则 8 条回归腿全部不可用、回归门无法判定，本轮只能判
"不可验证"；本报告选择按任务说明的"样本级排除"处理，并保留全部原始 429 记录供复核。

## 1. 机械核对

| 项 | 实际值 | 判定 |
|---|---|---|
| 分支 | `perf/r75-session-validation-local` | 符合 |
| HEAD | `a655fa88f4be2a98365b494518c50e47d2f759f1` | 符合（= 交付 sha） |
| 工作区 | 仅 `?? docs/performance-review/2026-11-06-p0-recovery-verification/`（他人 P0 证据树） | 符合（未触碰） |
| `git diff --stat 36d402e..HEAD` | 4 files changed, 479 insertions(+), 16 deletions(-)：`object_store.rs +15`、`object_store/metrics.rs +8`、`ownership/provider.rs +90/−16`、`ownership/tests.rs +382` | 与执行者声明逐项一致 |
| 提交信息 | 首行 `perf(worker)：会话与事务校验本地化（PERI_SESSION_VALIDATION_LOCAL=0 可回退）`；正文含机制说明与 `Co-Authored-By: deepseek-v4-flash <deepseek-ai@claude-code-best.win>` | 符合 |
| 未 push | `origin/main` = `d79b7f4bba133a8dff5bb03dbaf65ae381557e27`；`git branch -r --contains a655fa8` 为空 | 符合 |
| 数据路径函数体 | `provider.rs` 的 diff 只有 4 个 hunk（imports、helper、`impl ContextStore` 的 validate helper、`impl ObjectStore` 的 validate 分派）；`fn get/put/append_wal/delete/list` 无 `+/-` 行 | 未改动 |
| `fenced_store.rs` | 不在 `36d402e..HEAD` 的 diff 中 | 未改动 |
| 判据文件 SHA-256 | criteria `22b9d272…faf4d2`、protocol `c0a4be46…144ba2` | 与要求一致 |

## 2. 构建与二进制

两侧使用同一构建容器 `peri-rust-build2`（镜像 `rust:1.98-bookworm`，digest
`sha256:93ce27a88655056a51dbdd8f5f2d7ddc071c7b0070fb288a37b5a285fc83971e`），
`RUSTUP_TOOLCHAIN=1.98.1-aarch64-unknown-linux-gnu`、`cargo build --release --locked --offline --bin peri-loom-v1`。
平台用宿主 `go1.27.3 darwin/arm64`、`CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -trimpath`。

| 角色 | 源码 | SHA-256 |
|---|---|---|
| 候选 worker | `a655fa8`（工作树，`cargo clean -p peri-loom-v1` 后强制重编 16.15s） | `a3eb90c5e76a5ffd5666c448c3f68b90678d27c3d6c89c95f87d68987e9cf068` |
| 基线 worker | `36d402e`（worktree `/private/tmp/r75-base-worker`，turso 子模块按 gitlink `24a3a460…` 只读挂载） | `00f642d3b46accf615bf10a8933f23b87fab18ad3dfc298091157d9e5ff7fd6d` |
| 平台（两侧同一） | `174cfc3`（worktree `/private/tmp/r75-base-platform`） | `c4d227c73e3fdaa570d653942c3a69aa33aef42f19b5784d031c5934204c518d` |

- 候选 worker 的 SHA-256 与执行者声明**完全一致**；为排除“直接复用执行者产物”，我先
  `cargo clean -p peri-loom-v1 --release`（删除本 crate 的产物）再重编并重新链接（16.15s），
  哈希仍不变。依赖（含固定 gitlink 的 turso）来自同一 `--locked` 源码与 registry 卷，未改锁文件。
- `strings` 计数：候选 `PERI_SESSION_VALIDATION_LOCAL` = 1，基线 = 0。
- 基线 worker 无法直接用 git worktree（子模块未检出）构建；把主仓只读的
  `prototypes/p0/turso` 挂到 worktree 的同路径后成功构建，gitlink 三个提交均为
  `24a3a4609683b73935888f8bc30b47727d100aa8`。
- 执行者声明的 **705 passed / 0 failed / 10 ignored** 与本轮实测**一致**（§7.1）。
- 运行容器：镜像 `ghcr.io/konghayao/peri-loom:v1.2.8`（digest
  `sha256:2efe4f813b43ac3b8146296eac206b862c4cd207cd00a73a864b3db96928fe9d`），
  `--network host`、无 TLS、默认配额、观测器关闭；每腿独立新卷 + 重新导入 fixture。
- 由于 `dev.py` 用同一 `PERI_RUST_BINARY` 启动 authority/`authority-verify`/owned worker，本轮用
  `scripts/rust-dispatch.sh` 把除 `owned-worker` 外的角色全部路由到**同一份基线**二进制；
  两侧只有 worker 可执行文件不同（见 §0 解释 9）。

## 3. Gate 0（机制核验）

同一栈形态（`v1.2.8` 镜像、同一 platform、基线 authority），各发 **20 条** `[execute(SELECT 1), close]`
json-pipeline，worker diag sink（`PERI_DIAG_SLOW=1` + `PERI_DIAG_RPC_LINK=1`）按字节行号切分，
只统计 warmup 之后新增的 `event=authority_rpc_link, phase=complete` 事件：

| 臂 | worker | 20 请求的 authority `validate_session` | HTTP | 注入证明 | stop | 审计链 |
|---|---|---:|---|---|---|---|
| A | 基线 `00f642d3…` | **20**（1/请求） | 20/20 200 | flag 未设置 | clean | 515 条，head==tail |
| B | 候选 `a3eb90c5…` | **0** | 20/20 200 | flag 未设置 | clean | 515 条，head==tail |
| B0 | 候选 + `PERI_SESSION_VALIDATION_LOCAL=0` | **20**（1/请求） | 20/20 200 | 两个 worker 进程 `/proc/<pid>/environ` 均含 `PERI_SESSION_VALIDATION_LOCAL=0` | clean | 515 条，head==tail |

- 基线每请求 **1 次** authority `validate_session`（不是 2 次：R42 的 fused open 让 open 与首条只读
  execute 共用同一租约窗口），候选为 **0**；kill switch 显式 `=0` 精确回落。
- 原始输出：`gate0/g0-a|g0-b|g0-b0.gate0.json`、`.worker-env.txt`；完整腿在 `legs/gate0/`。
- diag sink 完整性：三臂所有 diag 进程的 status 文件 `dropped_events=0`、`write_errors=0`、
  `capped_or_failed=false`，计数没有被丢弃。
- 该计数只在 Gate 0 开启诊断，任何性能腿均未开启。

## 4. 主指标 A/B（F1.select-1）

6 对 × 4 腿（`A/B/B/A`），每腿独立栈 + 全新卷 + 重新导入同一 fixture，每协议 1 warmup + 125 timed；
两侧 platform 与 authority 相同，仅 worker 不同。24 腿全部有效（§6）。

### 4.1 json-pipeline

| 对 | A p50 (ms) | B p50 (ms) | B/A |
|---|---:|---:|---:|
| p1 | 0.6964 | 0.4910 | **0.7050** |
| p2 | 0.8820 | 0.5179 | **0.5871** |
| p3 | 1.1561 | 0.4862 | **0.4205** |
| p4 | 0.8715 | 0.4887 | **0.5607** |
| p5 | 0.9083 | 0.6233 | **0.6862** |
| p6 | 0.9573 | 0.5326 | **0.5563** |
| **6 对中位** | | | **0.5739** |

- 6/6 对 < 1.00；合并 1500 vs 1500 样本：A p50 **0.8855ms** → B p50 **0.5144ms**。
- Mann-Whitney 双侧 **p = 3.69e-122**（U=567,453，z=−23.50）。
- 按腿重采样 10,000 次 bootstrap 95% CI：**[0.5055, 0.6920]**，上界 0.6920 < 0.90。
- **PASS**（四条判据全满足）。
- futility（前 3 对）：中位比值 **0.5871** ≤ 0.85 → 继续补足 6 对。

### 4.2 protobuf-pipeline

| 对 | A p50 (ms) | B p50 (ms) | B/A |
|---|---:|---:|---:|
| p1 | 0.9250 | 0.4755 | **0.5141** |
| p2 | 0.6896 | 0.4995 | **0.7244** |
| p3 | 0.8194 | 0.5097 | **0.6221** |
| p4 | 0.7262 | 0.4489 | **0.6181** |
| p5 | 0.7254 | 0.4980 | **0.6866** |
| p6 | 0.8789 | 0.4803 | **0.5465** |
| **6 对中位** | | | **0.6201** |

- 6/6 对 < 1.00；合并样本 A p50 **0.7818ms** → B p50 **0.4814ms**。
- Mann-Whitney 双侧 **p = 2.66e-153**（U=499,358.5，z=−26.37）。
- bootstrap 95% CI：**[0.5745, 0.6734]**，上界 0.6734 < 0.90。
- **PASS**；futility（前 3 对）中位比值 **0.6221** ≤ 0.85 → 继续。

### 4.3 次要报告项 L1.list-20 / json-pipeline

6 对中位比值 **0.8423**；6/6 对 < 1.00；合并 A 1.3469ms → B 1.1769ms；Mann-Whitney
p = 6.72e-23；bootstrap 95% CI **[0.8169, 0.9321]**。按判据只报告、不设主门槛；回归门 ≤1.10 满足。

### 4.4 机制一致性

- 基线每请求 1 次 authority `validate_session` 往返（Gate 0）。F1 的 A/B 差 **0.371ms**
  （json）/ 0.300ms（pb），量级与 R44 probe C 的 worker→authority RPC **207µs/次**
  加 authority 侧 `check_binding` ≈84µs（含 `ownership_view` 读根）一致；R74 的 151µs 只是
  authority 侧一个分段，不是完整往返。
- 同一机制解释了其余场景：B1 每请求 20 条语句 → 每个 execute 各自验证，故 B/A ≈0.58；
  H1 每页 cursor fetch 也验证，34 页 × ≈0.2ms ≈ 6.5ms，实测 62.4→55.4ms（−11.2%）；
  L1 的固定成本被 20 行结果稀释，B/A 0.842。
- 候选 **没有**移除数据路径上的验证：`ContextStore::get/put/append_wal` 仍委托给 authority
  session store（见 §7.3），数据操作仍由 authority 侧 `FencedStore::check_binding` 复核。

## 5. 回归门（2 轮 × A/B/B/A，每腿独立栈 + 全新卷 + 重导入）

| 场景 / 协议 | A（基线） | B（候选） | B/A | 阈值 | 判定 |
|---|---:|---:|---:|---|---|
| W1.insert / json | p50 18.580ms | p50 18.806ms | **1.0122** | ≤1.10 | PASS（噪声，见下） |
| B1.batch-20 / json | p50 4.459ms | p50 2.600ms | **0.5832** | ≤1.10 | PASS |
| B1.batch-20 / protobuf | p50 4.702ms | p50 2.775ms | **0.5902** | ≤1.10 | PASS |
| H1.content-20mb / json-cursor | p50 62.381ms | p50 55.398ms | **0.8881** | ≤1.10 | PASS |
| X1.concurrency c8（qps） | 中位 1941.0 | 中位 1981.9 | **1.0211** | ≥0.90 | PASS |
| sustained-c8（qps） | 中位 1545.8 | 中位 1547.0 | **0.9994** | ≥0.90 | PASS |
| F1.select-1 / json | 见 §4 | 见 §4 | **0.5739** | ≤1.10 | PASS |
| F1.select-1 / protobuf | 见 §4 | 见 §4 | **0.6201** | ≤1.10 | PASS |
| L1.list-20 / json | 见 §4 | 见 §4 | **0.8423** | ≤1.10 | PASS |

**W1 的方向不一致与复测**：原 2 轮的逐轮比值为 **0.832 / 1.451**；按 CLAUDE.md 的既有做法另跑
2 轮 A/B/B/A 复测，得 **1.395 / 0.849**；4 轮合并 40 vs 40 样本比值 **1.0247**（原 2 轮 1.0122）。
四个独立轮次跨度 0.83–1.45，方向不一致且与候选无关（W1 的 15–26ms 由 worker 原生写执行主导，
每次校验只值约 0.2ms），判为宿主噪声、不构成可复现回归；W1 的"无回归"证据是弱证据，不是稳健证明。

**X1 的 429（必须说明）**：8 条回归腿的 **c1/c4/c8 均为 0×429、100/100 200**；只有 **c16** 出现
10–80 次 429（配额 500 rps 令牌桶 + 每请求 2 个计费动作；候选更快时烧得更快）。另有少量 fixture
discovery 请求落在同一窗口也收到 rate_limit。这些样本全部是 `quota_exceeded/rate_limit`，
**没有**进入任何中位或 qps 计算；被判定的 c8 档干净。按任务对 X1 的明确说明处理，不据此判候选失败。

回归门 **PASS**（逐项无越界；X1 与 W1 的已知环境敏感性已记录）。

## 6. 不变量

逐腿核对 51 条腿（3 Gate 0 + 24 主测量 + 8 回归 + 8 W1 复测 + 8 kill-switch）。原始输出：
`invariants/invariants.json`。

| 不变量 | 实测 | 判定 |
|---|---|---|
| wire bytes | F1 json 312、F1 pb 40、L1 15627、B1 json 4959–4973（区间内）、B1 pb 686、H1 json 20608525 | PASS |
| 行数 | F1 1、L1 40、H1 8625、B1 20 | PASS |
| 审计链 | 51/51 `chain_ok=true` 且 `head==tail`（独立重算每条 payload 的 SHA-256 与 previous 链接；自测：篡改 1 条 → hash mismatch，截断尾条 → head!=tail） | PASS |
| 座位/许可 | 51/51 结束 `session_seats=0`、`active_permits=0`、`unknown_held_permits=0` | PASS |
| fixture | 51/51 `complete=true`，`threads=201 messages=8625 chars=20177069 focus=8625` | PASS |
| launcher stop | 51/51 `clean` + `terminal_proof_written` + `unresolved_operations=false`，stop exit 0 | PASS |
| 观测器 | 51/51 platform 进程 `PERI_DURABILITY_OBSERVER=0`、`PERI_SQL_OPEN_OBSERVER=0`、`PERI_COMPLETION_JOURNAL=0` | PASS |
| 二进制 | 51/51 platform `c4d227c7…`；A/B 侧 worker 分别 `00f642d3…`/`a3eb90c5…`；launcher/dispatcher SHA 一致 | PASS |
| 错误 | 0 `outcome_unknown` / `audit_unavailable` / `session_moved` / 502 / 503（51/51 容器日志与 metrics 均无）；0 非配额类 error | PASS |
| **耐久计数器** | **记录级**：journal appends/动作 A=B=**0.661458**（比值 **1.0000**）；audit records/动作 A=B=**1.0**（比值 **1.0000**，每腿 1152 条）。**屏障级**：journal syncs/动作 0.3359→0.2491（**0.7416**）；audit fsync/动作 0.2183→0.1445（**0.6620**） | **字面 FAIL** |

**耐久计数器的裁决（必须显式记录，不做静默改判）**：判据要求 `journal_syncs`/audit fsync 的每请求值
与基线差异 ≤10%。实测主测量腿的屏障计数为 −25.8% / −33.8%，**超出该字面阈值**。但判据括号给出的
失败模式是"有记录被跳过"，而实测反驳了它：

- 记录级计数逐腿**完全相等**：journal appends/动作两侧同为 0.661458（每腿 762 条 / 1152 动作）；
  audit records/动作两侧同为 1.0（每腿 1152 条 / 1152 动作）。
- 两侧单次 fsync 成本几乎相同（audit 1.376 vs 1.459ms；journal 1.319 vs 1.48ms），不是磁盘变快/变慢。
- 候选的 `deferred_durability.pending_max` 中位 **158.5**，基线 **95**：候选更快，同样多的记录在
  屏障前积得更深，因而合并成更少的 fsync。这是合批（barrier coalescing）效应，不是记录丢失。
- 回归门的混合负载腿（动作构成不同）耐久计数全部在 ±10% 内：appends 0.9975、syncs 0.9882、
  audit fsync 0.9412、audit records 0.99999。

因此：**耐久语义（不丢记录）成立，但冻结判据的字面数值条款未满足**。按 `protocol.md` 的冻结声明，
验证者不得就地改判；本轮因此不能按"不变量全部满足"判 PASS。若用户裁决该条款的意图是记录级计数
（与 R64/R65 对同类屏障下降的既有处理一致），则本条转为 PASS。

## 7. 正确性 / fencing / 崩溃恢复

### 7.1 测试与质量门

| 命令 | 结果 |
|---|---|
| `cargo test --release --locked --lib`（`ulimit -n 92160`，容器内） | **705 passed; 0 failed; 10 ignored**（31.79s）；已知 flaky 本轮未出现 |
| `cargo test --release --locked --lib ownership::tests` | **16 passed; 0 failed**（9 个既有 + 7 个新增） |
| `cargo fmt -- --check` | 退出码 0（无输出） |
| `cargo clippy --locked --all-targets --no-deps -- -D warnings` | 退出码 0；只有上游 `turso_core` 的 9 条既有 warning |

新增的 7 个测试（真名）：
`local_session_validation_accepts_a_live_scoped_context`（合法通过）、
`local_session_validation_refuses_an_expired_lease`（deadline 过期拒绝）、
`local_session_validation_refuses_a_revoked_generation`（generation 不匹配拒绝）、
`local_transaction_validation_keeps_the_draining_rule`（draining 拒新事务）、
`the_session_validation_switch_only_accepts_an_explicit_zero`（flag 解析）、
`session_validation_kill_switch_restores_the_authority_round_trip`（flag=0 到达完整校验、flag=1 不到达，
用 `CountingStore` 计数证明）、
`local_validation_passing_does_not_bypass_the_storage_fence`（陈旧 binding 仍被存储拒绝）。

### 7.2 fencing 测试（独立阅读，不只看绿灯）

`local_validation_passing_does_not_bypass_the_storage_fence` 使用**真实的** `LocalObjectStore` +
`OwnershipAuthority` + `FencedStore`（`control.open_session(&lease.binding, Writer)`），流程是：

1. grant 租约 → `open_session` → `CREATE TABLE items`；
2. 租约存活时通过 fence 写入 `r75-fenced-body` 并读回；
3. `store.validate_session_with(true)`（本地）通过；随后 `control.revoke(...)`；本地校验**仍然通过**
   （这是本改动的设计前提：worker 看不到权威侧撤销）；
4. 第一次真实读/写/INSERT 全部被拒，错误文本含 **"Fenced"**；
5. 新租约（epoch 2）读回 `SELECT count(*) FROM items` = **"0"**——被 fence 拒绝的插入没有落地。

结论：本地校验的"通过"不能绕过存储 fence；陈旧 binding 在首次真实数据操作被拒绝，不是静默成功。

### 7.3 代码路径证据

`fencing/code-path.txt` 记录：worker 的 `ContextStore::get/put/append_wal` 仍把每个操作交给
`inner`（生产为 `RemoteStore`）→ authority `SessionOperation`（Get/Put/AppendWal）→ authority 侧
session 的 `FencedStore` → `service.check_binding(&binding)`；`authority/fenced_store.rs` 不在
`36d402e..HEAD` 的 diff 中，`ContextStore` 的 `get/put/append_wal/delete/list` 函数体也没有
`+/-` 行。改动只缩短了 open/每请求的 `validate_session`/`validate_transaction` 显式校验。

### 7.4 崩溃重启 smoke

`fencing/kill-restart/`：候选栈上 ack 一条写（`INSERT INTO r75_rows`），`wait_settled` 后
`SIGSTOP` launcher、`SIGKILL` platform（`/proc/<pid>/stat` 状态 = **Z**，父进程被 STOP 无法 reap），
再用同一 run dir / 卷直接启动同一 platform（新 pid 1821）：

- 重启后读回 `[["r75-acked"]]`（`read-after-restart.json`）；
- 审计链 **459 条连续、head==tail、errors=[]**；
- 重启前后 `session_seats=0`、`active_permits=0`、`unknown_held_permits=0`、`errors_total={}`；
- 未出现 `outcome_unknown`/隔离/未决操作日志。

**限制**：`docker stop` 的 exit 是 **137**，且没有 `launcher-stop.json`——launcher 本身就是被模拟
崩溃的一部分（被 SIGSTOP 后无法优雅收尾）。判据的 `crash_restart_smoke` 只要求"已 ack 写可读、
审计链连续、无可疑状态"，本项满足；"kill 后由 launcher 干净重启"在设计中就是 fail-closed，
不在本轮判据内（与 R37/R71 的处理一致）。

### 7.5 撤销场景的错误分类（只记录，不设门槛）

- `prototypes/v1/platform/sql_failure.go` 的短语表把 `local ownership revoked or detached`、
  `local ownership epoch mismatch`、`scoped store generation revoked`、`draining rejects new
  transactions`、`lease clock moved backwards` 全部归入 **`sqlFailureRefused`** →
  `503 sql_unavailable`（"worker refused the statement before execution"）。
- 实测 `go test -run TestSQLFailureClassification` **PASS**，其中 `ownership_fence` 用例正是
  `"SQL execution not entered: local ownership revoked or detached"` → 503 `sql_unavailable`。
- 因此本改动下的本地拒绝在"worker 证明未执行"时是 **503 `sql_unavailable`**，不是 502
  `outcome_unknown`。502 `outcome_unknown` 只在 worker 回复**没有执行证据**时出现；而 pre-dispatch
  拒绝会被 `dispatch.rs` 的 `not_executed` 包上 `SqlEvidence::NotExecuted`，所以不会落到 unknown。
  本轮的测量场景没有触发真实的撤销，故这是**表驱动 + 代码路径**结论，不是端到端撤销演练。

### 7.6 kill switch 延迟等价

- 计数：Gate 0 A=20、B0=20（§3）。
- 延迟：8 腿 A/B0/B0/A（两轮），500 vs 500 个 timed 样本：
  A p50 **0.7200ms** → B0 p50 **0.7267ms**，比值 **1.0094**（0.94%，噪声内）。
- B0 每腿的 `/proc/<pid>/environ` 均含 `PERI_SESSION_VALIDATION_LOCAL=0`；stop/审计链均正常。
- 原始输出：`fencing/killswitch-latency.json`、`legs/ks/`。

### 7.7 凭据处理事件（自查）

第一次 crash-smoke 尝试因脚本把 `connection.json` 当作 python 脚本传入，traceback 打印了该文件的
内容（含测试 API Key）。该输出只存在于 `/private/tmp/peri-r75-verify/logs/kill-smoke.log`，已就地
覆盖为 REDACTED；**没有任何凭据进入本证据目录或报告**。脚本已修复并重跑，最终证据用干净的重跑结果。

## 8. 结论与未闭合项

### 8.1 判定

**OVERALL: FAIL（冻结判据的字面耐久不变量未满足）**。但需要把失败的性质说清楚：

| 判据块 | 结果 |
|---|---|
| 主指标 F1 json（6 对、p50 中位 ≤0.80、≥5/6<1、MW p<0.01、bootstrap 上界<0.90） | **PASS**（0.5739；6/6；p=3.69e-122；CI 上界 0.6920） |
| 主指标 F1 protobuf（同上） | **PASS**（0.6201；6/6；p=2.66e-153；CI 上界 0.6734） |
| futility 早停 | 未触发（json 0.5871、pb 0.6221 ≤0.85），按规则补足 6 对 |
| 回归门（9 项） | **PASS**（W1 1.012/复测 1.025 为噪声；其余全部 ≤0.888 或 ≥0.999） |
| 不变量（wire/rows/audit/seats/fixture/stop/observers/SHA/error） | **PASS**（51/51） |
| 不变量（耐久计数器 ≤10%） | **FAIL（字面）**：journal_syncs 0.7416、audit fsync 0.6620；记录级计数完全相等 |
| fencing / 崩溃恢复 / kill switch / 测试 | **PASS**（见 §7） |

**唯一失败项**是判据 §6 的耐久计数器数值条款。它没有对应的候选缺陷：审计记录与 journal 记录
逐腿 1:1 相等、审计链 51/51 连续、单次 fsync 成本两侧相同、崩溃后 ack 写可读。下降来自候选更快
导致的屏障合批（`deferred_durability.pending_max` 158.5 vs 95）。按 `protocol.md` 的冻结声明，
验证者不得就地改判；因此：

- **若坚持字面条款** → 本轮 FAIL，实验分支不得合入（按 `verdict_rule` reset，保留本证据与 `a655fa8`）。
- **若用户裁决该条款的意图是"不丢耐久记录"（记录级计数）** → 本轮所有判据均 PASS，可合入。

这一裁决只能由用户做；本报告不替用户做。

### 8.2 未测 / 不可确认项

1. **H1 protobuf 的 wire bytes 20272006 本轮未测**：回归门只要求 H1 json-cursor。
2. **X1 c16**：8/8 回归腿在 c16 出现 10–80 个 429（500 rps 配额），c16 数据不可用；被判定的
   c8 全部干净（100/100、0×429）。另有少量 fixture discovery 的 rate_limit。
3. **W1 无回归是弱证据**：4 个独立轮次比值 0.83–1.45，合并 1.025；W1 由 worker 原生写主导，
   本改动的固定成本占比太小，无法用 W1 证明或否证回归。
4. **A1/A2 的 json 侧不对称**：A1 中位 1.025ms、A2 0.773ms（pb 侧无此现象）。冻结设计是严格
   A/B/B/A；用 A1-vs-B1 / A2-vs-B2 分别估计，json 为 0.473/0.735、pb 为 0.618/0.638，均仍
   ≤0.80，结论对配对方式稳健；但本报告不能解释该不对称（宿主噪声或栈效应未归因）。
5. **真实掉电/机器崩溃未测**：SIGKILL 只保证进程级崩溃（页缓存不丢）。
6. **撤销/隔离的端到端分类未演练**：§7.5 是短语表 + 单测 + 代码路径结论。
7. **容量/SLA**：单机 macOS + OrbStack、localhost、无 TLS，不构成容量或 SLA 证明。
8. **c128 / deferred 4096 满载**未测。
9. 证据目录是新增未跟踪文件；本验证不 commit、不合并、不 reset。

### 8.3 证据索引

- `criteria.json` / `protocol.md`：冻结判据（SHA-256 已核对）
- `gate0/`：三臂计数原始 JSON 与 worker 环境注入证明
- `legs/main/p1..p6-{a1,b1,b2,a2}/`：24 条主测量腿（leg.txt、binaries.txt、seed.txt、metrics-*、
  harness-*/raw.jsonl+summary.json、driver-*.txt、launcher-stop.json、audit/、audit-verify.json）。
  `audit/events.json` 在核验后 gzip 为 `events.json.gz`，原始行数与 SHA-256 见
  `invariants/audit-raw-manifest.txt`；gzip 后 51/51 重新核验通过。
- **`connection.json` 未保留**（含私有测试 API Key）；测量完成后 53 份全部删除，证据目录不含私有 key 前缀或 Bearer 令牌。
- `legs/reg/r1..r2-*`：8 条回归腿；`legs/w1/`：W1 复测 8 腿；`legs/ks/`：kill switch 8 腿
- `legs/main-order-sensitivity.json`、`legs/w1-retest.json`
- `invariants/invariants.json`：51 腿不变量汇总与耐久计数
- `fencing/`：code-path.txt、kill-restart/（含 attempt1）、killswitch-latency.json
- `scripts/`：dev_r75.py（+diff）、rust-dispatch.sh、run_leg.sh、campaign 脚本、gate0_driver.py、
  aggregate.py、collect_invariants.py、verify_audit.py、kill_restart_smoke.sh、seed/settle/snap/c8 副本

