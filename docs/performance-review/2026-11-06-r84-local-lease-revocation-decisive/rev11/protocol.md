# r84 revision 11 — 执行协议（端口、Gate 0-REAL、干跑、验证顺序）

本文件是 rev11 的运行契约。判据正文在 `criteria.json`（**逐字节等于 revision 10**，`f0fa8cf8…`：
rev11 是身份/仪器修订，不是判据修订）；本文件不新增阈值，只固定**流程与端口**。

## 1. 唯一的执行入口

| 目的 | 命令 |
|---|---|
| 84 腿 campaign | `python3 -B legs/scripts/r84_campaign.py`（逐腿提交；`--closing` 收尾） |
| 单腿 | `python3 -B legs/scripts/legrun.py --scenario … --protocol … --arm … --round … --leg-index … --port …` |
| checker | `python3 -B checks/check.py --legs legs --criteria criteria.json --r83-root /private/tmp/r83-construction/wt` |
| 干跑（冻结前 / V9 重放） | §8 |
| Gate 0-REAL | `python3 -B scripts/gate0_real_bodies.py --out gate0/real-bodies --port 25100` |

`legs/scripts/run_campaign.sh` 是 R83 时代的入口，**拒绝执行**（它不写 LEDGER、不提交 `r84-leg:`）。

## 2. 端口与并发

- 每条腿一个端口，`legs/plan.txt` 已写死（25000–25083）。**不得**改端口或复用同一端口跑两条腿。
- rev11 沿用本表：84 条测量腿固定 `25000–25083`（`legs/plan.txt`，G1.9 逐字节钉住）。
  任何「用 25200–25299 跑」的指令都与本协议冲突，以本文件与 `plan.txt` 为准；端口被占用时
  停止并报告，不得改 `plan.txt`、不得换段。
- 一条腿跑完必须 `launcher_stop.outcome=clean`（`reason=terminal_proof_written`、
  `unresolved_operations=false`），否则该腿按 `void_conditions` 处置，**不得**手工清 marker 重跑。

## 3. 端口保留段（R4）

| 段 | 用途 | 允许监听 |
|---|---|---|
| **25000–25083** | 84 条测量腿（`plan.txt`） | 仅 campaign 期间，逐腿 |
| **25084–25099** | rev8/rev9 的 Gate 0 证据端口（只读留档） | 否 |
| **25100–25109** | **rev10 Gate 0-REAL**（真实 body 抓取） | 仅 Gate 0 期间 |
| **24600–24671** | 禁用段（历史冲突） | 否 |

预检（Gate 0 与 campaign 都执行）：`lsof -nP -iTCP:25000-25083 -sTCP:LISTEN` 与
`lsof -nP -iTCP:25100-25109 -sTCP:LISTEN` **两段都必须为空**；结果落盘（Gate 0 写进
`gate0/real-bodies/manifest.json` 的 `listening_before`/`listening_after`）。

## 4. 冻结前必须完成的两件事

1. **Gate 0-REAL**：真实栈、真实响应体、6 个 case、每例 5 次重复、旧实现对照片。
2. **全链路干跑**：schema 精确的 84 腿数据集 + 真实 git 仓库 → checker 输出 `VERDICT: PASS`、
   `MERGE_ALLOWED: true`、84/84 槽位结构良好、零 `NP-INSTRUMENT`；17 条负向控制逐条翻红。

两者都必须在 `freeze.json.frozen_at_utc` **之前**完成，且**不写入** `legs/`（不消耗重跑预算）。

## 5. Gate 0-REAL 流程

```text
1) 预检：两段端口为空；resource_check.py 输出 reclaimable_gib_with_inactive ≥ 3.0 且 disk_free_gb ≥ 8.0
2) dev.py --no-build --listen 127.0.0.1:25100 --run-dir /private/tmp/r84-rev10-gate0/run[-N]
   （每次调用用全新 run 目录：launcher 拒绝复用旧目录，见 CLAUDE.md 环境陷阱 #4）
3) seed：docs/performance-review/2026-11-04-r56-cursor-page-pipeline/fixture/seed_fixture.py
   fixture 必须复核 threads=201 / messages=8625 / chars=20177009（fixture.discover 实测）
4) 6 个 case × 5 次重复：F1 json、F1 protobuf、B1 json（20×execute+close）、L1 json、W1 json、H1 cursor
5) 断言：entry counts、mask spans（JSON 键闭集 / protobuf field-8）、cursor 的 step 数与行数、
   掩码后逐字节相同；protobuf 顶层无 field 1（无 baton）、每个 execute 有 field 8
6) 对照片：同一份字节交给冻结的 rev9 实现 —— JSON 计数器必须返回 (0,0,0,0)；
   protobuf 计数器必须抛 UnicodeDecodeError，掩码器必须返回 0 个 span
7) SIGTERM 停机；记录 launcher_stop 与停机后的端口
8) 证据：gate0/real-bodies/manifest.json + records/G0-R*.json（≤64 KiB 的 body 以 base64 入库；
   H1 只存 sha/span/step/首尾 2 KiB）
```

**失败即停**：任何 mismatch ⇒ 不得冻结；不得靠放宽掩码集合或改 `expected` 绕过。

## 6. 84 腿 campaign 的流程（未变）

1. `r84_campaign.py` 逐腿起栈 → 跑 → 停栈 → 写 `raw.jsonl`/`meta.json`/`metrics.json` →
   append 一行 LEDGER → 提交 `r84-leg:`（committer time ∈ `[end_utc, next start_utc)`）。
2. 每腿开测前把五戳写进 `leg.txt` **与** `meta.json.stamp`（生产者 `leglib.frozen_identity()`）。
3. `--closing`：生成 `legs/perf-results.json`、提交 `r84-campaign:`。
4. 出现 5xx / `outcome_unknown` / `audit_unavailable` / 审计链不连续 ⇒ 按 FAIL 保留，**不补跑**。
5. 只有 `performance.void_conditions` 列出的条件才允许同槽位重跑（`void/attempt-k`），上限见判据。

## 7. 五戳的正本/副本（C2，rev10）

- **正本**：`leg.txt` 的五行 `name: value`（`protocol.md` 的强制位置）。
- **副本**：`meta.json["stamp"]`（生产者的自检读法）。
- 两者必须**逐字相等**；缺失或不等 ⇒ **FAIL**（G6.6），并与冻结值逐条比对（G6.16）。
- 五字段：`criteria_sha256`、`criteria_commit`、`freeze_tree`、`protocol_sha256`、
  `freeze_tag_object`（无 tag 时为 `absent`）。
- **格式约束（rev11）**：`freeze.txt` 中每个被解析的 `name=value` 行，值必须是**单 token**
  （无空格、无行内注释）；`freeze_tag_object` 必须写成裸 `absent`。注释只能放在以 `#` 开头的行
  或 `key: value` 行。违反者由生成时断言、selfcheck S11、V15 三层拦截（H-17）。

## 8. 干跑流程（冻结前一次、冻结后 V9 重放一次）

```bash
python3 -B checks/fixtures/make_campaign_rev10.py /private/tmp/r84-rev10-dryrun --force
python3 -B checks/check.py --legs /private/tmp/r84-rev10-dryrun/legs \
        --criteria criteria.json --r83-root /private/tmp/r83-construction/wt \
        --freeze /private/tmp/r84-rev10-dryrun/identity/freeze.json \
        --freeze-txt /private/tmp/r84-rev10-dryrun/identity/freeze.txt \
        --json-out /private/tmp/r84-rev10-dryrun/checker.json
python3 -B scripts/dryrun_accept.py /private/tmp/r84-rev10-dryrun/checker.json
python3 -B checks/fixtures/inject_rev10.py /private/tmp/r84-rev10-dryrun
```

- `--freeze`/`--freeze-txt` **只用于干跑**：非默认 freeze 文件必须声明 `identity_frame="dryrun"`，
  否则 G1.0 FAIL（campaign 不能拿伪造的 freeze 块判自己）。
- 干跑数据集的时长是合成常数；它证明**仪器可用**，不是性能证据。
- 负向控制 17 条：删/换/重 execute、`request_entries` 自洽绕过、戳缺失/不等/错位、LEDGER 乱序/少行/多行、
  protobuf 顶层扁平化/越界字段、cursor step 错、阈值改动、plan 改动、drivers 改动、commit 与 LEDGER 不符。

## 9. 验证顺序（给新独立 verifier）

**固定顺序：新冻结 → 新独立验证（V1–V15）→ 全新 84 腿 → campaign 独立验证（V16）。**

| 项 | 内容 | 通过判据 |
|---|---|---|
| V1 | 身份与 pins：重算 MANIFEST / drivers / pins；`head -n 7263` 比对 rev9；40 阈值深度比对；`plan.txt` sha | 0 mismatch |
| V2 | 缺陷 A 的真实性：用 `gate0/real-bodies/records/G0-R1.json` 的 body 重算旧/新实现 | 旧 `(0,0,0,0)`、新 `(2,1,1,0,2)` |
| V3 | A′ 的删除检测：真实 body 删一条 execute，`request_entries` 仍为 2 且 G5.8 FAIL | 通过 |
| V4 | 缺陷 B：旧字典谓词 vs 新属性谓词（随机 10k 例） | 0 差异、0 异常 |
| V5 | 缺陷 C：`rule_3a` + protocol §7 + 生产者代码；用 N05–N07 复现 G6.6 翻红 | 4 个控制全部 FAIL |
| V6 | 缺陷 D：空 LEDGER → G1.12/G6.17；append 1 行 → 仍 PASS；改写第 3 行 → G6.17 FAIL | 通过 |
| V7 | E/F：真实 40 B body 三实现 `(2,1,1,0,2)`、span `["field-8-fixed64"]`；截断/越界各 1 例 | 0 差异、具名抛错 |
| V8 | G：H1 真实 body 的 steps/rows；删一帧后 G5.7 FAIL | 通过 |
| V9 | 用**最终冻结包**重放干跑（§8）+ 17 条负向控制 | PASS / MERGE_ALLOWED / 84 槽位 / NP-INSTRUMENT 0 |
| V10 | 无放松审计：逐条比对 rev9 vs rev10 的阈值/样本量/统计/腿序/void/fail/NP/`expected`/`byte_invariant` | 0 处放松 |
| V11 | Gate 0 证据：manifest sha、6 例、两段端口前后为空、launcher_stop clean、无 LEDGER 写入 | 全部通过 |
| V12 | rev9 处置：`rev10/legs/` 冻结时为空；rev9 的 13 个目录 sha 与 `_prior-epoch-r84-rev9/MANIFEST.sha256` 一致 | 通过 |
| V13 | R3：vendored harness 与源仓库逐字节相同（7/7）；源/平台各有真实 body 测试 | 0 差异 |
| V14 | 冻结时序：`frozen_at_utc` 早于第一条腿；腿文件 mtime 晚于 freeze；content/package 双提交自检 | 通过 |
| V15 | **真实包身份回环**：在 `rev11/` 真实包（不是 fixture）上求值 `legs/scripts/leglib.py::frozen_identity()` 与 `checks/check.py::_freeze_txt_fields(freeze.txt)`；五戳（`criteria_sha256`、`criteria_commit`、`freeze_tree`、`protocol_sha256`、`freeze_tag_object`）两两相等，各自 `absent` 或可被 `git cat-file -t` 解析为预期类型（blob/commit/tree）；断言 `freeze.json.identity_model.freeze_tag_object == freeze.txt` 的 `freeze_tag_object`，且 `freeze_commit`/`merged_criteria.sha256`/`identity.pins.sha256`/`identity.manifest.sha256` 与活文件一致；用冻结生产者代码路径产出至少 1 条合成腿，跑**未改动** checker | `G6.13=PASS` **且** `G6.16=PASS`（正面断言，不是"不红"）；五戳逐字段相等；`freeze.json` 与 `freeze.txt` 0 mismatch；负向对照（把 `freeze_tag_object` 改回 `absent（rule_3c…`）使 `G6.16=FAIL`、`G6.13≠PASS` |

campaign 结束后再做 V16：84 腿证据完整性、`GATES`/`VERDICT`/`MERGE_ALLOWED`、LEDGER 84 行、
G6.17 前缀重放、`perf-results.json` 与判据 schema 一致。
