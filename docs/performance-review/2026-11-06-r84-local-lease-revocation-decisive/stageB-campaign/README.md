# r84 阶段 B：84 腿 campaign 执行报告（执行者：execution）

- 现场：`/private/tmp/r84-construction/wt`，分支 `round/r84-construction`，
  HEAD（开跑前）`0c04750bca35636d4f0fbde58f3ddeb51b1f8820`，`git status --porcelain` = 0 行。
- 证据根 `$D` = `docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`。
- 角色边界：本文件只记录**执行与留证**。判决由冻结 `checks/check.py` 给出（见
  `$D/round-r84-verdict.md`），执行者不宣布 checker 之外的新判决、不改判据、不改代码。
- 开跑时刻（UTC）：见下「首腿时间线」。

---

## 1. 最终驱动 sha256（首腿之前冻结）

`legs/drivers.sha256` 文件本身：

```
c1859e99e89c565ca3bf00b634eabe4668613ec786da039232a5bf3393cf4ff0  legs/drivers.sha256
```

当前值 11 项（逐项实测，`sha256 / lines / bytes` 三列全部相等；`absent` 行不是 sha 项）：

| # | 路径 | sha256 | lines | bytes |
|---|---|---|---:|---:|
| 1 | `legs/scripts/plan.py` | `8e277ef5e451a3cb4e840ddee0d04aad25ede5bb0e8da1b880a8de87c4983a5f` | 95 | 4196 |
| 2 | `legs/scripts/legrun.py` | `446ceb7a3cc77a38ce777b82434fa8e24dfb347055d5dcd09ac36459b3fe8cf7` | 690 | 35205 |
| 3 | `legs/scripts/r84_campaign.py` | `6f3c386bb2ef6e08d510ddf28516b756267c50887a7b3ae641ba454b6e8e734c` | 327 | 16778 |
| 4 | `legs/scripts/leglib.py` | `dae866a6a554f33b95d238ff03ca016306b9447134a199e0f186fbdce1c4ef8f` | 474 | 20212 |
| 5 | `legs/scripts/aggregate.py` | `f4ff2195c483fa33f23a8b0db146d44d37cc88aae9e72e85e1a0182363e907a1` | 1695 | 81715 |
| 6 | `legs/scripts/arm_selfcheck.py` | `07720dff339e47baa31283a37797ba1d4d2a6aeda8cd6826f93669323f954342` | 99 | 4141 |
| 7 | `legs/scripts/check_invariants.py` | `c5e9a4bba3c7aa2d1051286838fd0d13d9d8e043bae0794b33bec8bc53566036` | 106 | 5450 |
| 8 | `legs/scripts/resource_check.py` | `af2f9f16487dffaff407e2f0aca25d17ddb6ef99a357cee8f1ca6e2919df6e67` | 38 | 1210 |
| 9 | `legs/scripts/run_campaign.sh` | `e7bfd2911590083a864c5d28ba58fd6a9fa45984014b74af4e215b4b7ec5aa6f` | 56 | 2339 |
| 10 | `legs/plan.txt` | `d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1` | 86 | 3663 |
| 11 | `gate0/scripts/run-rerun2.sh` | `173f83ff7f8fbda0405bf9622bd7fa73de6bc056dc5d5a1cc50715fb5db1a8ff` | 212 | 10746 |

`legs/scripts/preflight.py` 仍为 `absent`（计划为阶段 B 新增；本轮执行者不新建驱动，直接用既有
`r84_campaign.py`，故无需登记新行）。

**权威登记声明（协调者裁定 R-8）**：`freeze.txt` 第 130/135 行的
`drivers_sha256=9bf70f8bb4a7ba95a3f7401f12d7df61bfac0b751a8ef419439583bd655ac8d5` 指向上一版
（29 行 / 2542 B 的旧文件），属**纯记录性**：checker 不读它（读 `freeze.json`）。本轮**不修改冻结件**；
权威登记是上表 / `legs/drivers.sha256`（见 `deviations.md` D-15）。

## 2. 二进制、launcher 与 fixture（5/5 一致）

| 角色 | 路径 | sha256 | 与 `freeze.txt` |
|---|---|---|---|
| platform（base = cand） | `/private/tmp/r84-stageA-exec/bin/peri-platform-cand` | `a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560` | OK |
| worker candidate | `/private/tmp/r84-stageA-exec/bin/peri-loom-cand` | `b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61` | OK |
| worker base control | `/private/tmp/r84-stageA-exec/bin/peri-loom-base` | `1330e3990042eb5d311fc481e841ba42f78c7777758af76bc8a9883edf467987` | OK |
| `peri` CLI | `/private/tmp/r84-stageA-exec/bin/peri` | `22f32d099e0499be177a16ee2ddcc3717039e91862b97339a887a9ea18cd3e26` | OK |
| launcher `dev.py` | `/private/tmp/r84-stageA-exec/src/cand/prototypes/v1/platform/dev.py` | `10c44c8a047f9c88c543fffd5e6fd5dd45817abe382a89fc3f1b4995b580c793` | OK（并等于 `git show e5607b14:prototypes/v1/platform/dev.py`） |
| fixture seed 脚本 | `…/2026-11-04-r56-cursor-page-pipeline/fixture/seed_fixture.py` | `092c2ad78024084cc9364de6b7710276e2fd04a03a552cc61dd1699f86626210` | OK |

`image_digest = native-local`（宿主本地栈，`uname_srm` 见每腿 `leg.txt`）。
本轮**不重建**任何二进制、不构建镜像。

## 3. 开跑前 8 项只读预检读数

| # | 项 | 读数 | 判据 |
|---|---|---|---|
| 1 | git 状态 | `porcelain` 0 行；HEAD `0c04750b…`；分支 `round/r84-construction`；`r84-leg:`/`r84-campaign:` 历史提交 0 条；`$D/legs/` 无性能腿目录（仅 `_gate0-x1-*`、`scripts/`） | PASS |
| 2 | `legs/drivers.sha256` | 当前值 11/11 通过（上表）；`# history` 行按登记复核未参与判定 | PASS |
| 3 | 二进制 | 5/5 + launcher + fixture 与 `freeze.txt` 逐字节一致 | PASS |
| 4 | 端口 | `lsof -nP -iTCP -sTCP:LISTEN` 在 25000–25083 命中 0；25084–25099 命中 0；禁用段 24600–24671 命中 0；24699 空闲 | PASS |
| 5 | 资源门 | `resource_check.py` rc=0：`reclaimable_gib_with_inactive = 9.57`（≥3.0）、`disk_free_gb = 158.24`（≥8.0）、`free_gib_strict = 0.22` | PASS |
| 6 | A 臂自证 | `arm_selfcheck.py`（端口 24699）：20/20 请求 200，`validate_session = 20` → **ratio = 1.0**，`within_ten_percent=true`，`pass=true` | PASS |
| 7 | Docker | Server `29.4.0`；`docker ps -a` / `docker volume ls` 无 `r84` 容器/卷 | PASS |
| 8 | plan 与 dry-run | `plan.txt` 84 行；`r84_campaign.py --dry-run` 84/84 匹配冻结 `rule_8` 正则；84 个唯一 slug；端口 25000–25083 连续；末行 `# legs=84 ports=25000-25083` | PASS |

A 臂自证的 `_selfcheck` 产物位于 `$D/legs/_selfcheck/arm-selfcheck.json`（下划线前缀，
`check.py:1101-1112` 不计入门禁腿）。

## 4. 执行协议（本轮实际采用）

- 逐腿只经 `python3 -B legs/scripts/r84_campaign.py --first N --last M`（分段推进，段间人工核对
  每腿 `meta.status`），**不使用** `run_campaign.sh`（fail-closed `exit 2`），**不使用**
  `checks/checks.sh`（R83 CLI）。
- 每腿：资源门 → `legrun.py`（独立 run dir + 全新卷 + 重新导入同一 fixture）→ stamp/scenario 校验
  → `LEDGER.jsonl` 追加 → **只提交 LEDGER** 的 `r84-leg:` 提交 → ≥2 s 间隔。
- 冻结协议（`protocol.md` §6 / `criteria.json` `rule_3b_leg_ledger`）要求每腿提交**只改 LEDGER**；
  腿证据由 `--closing` 逐文件 `git add`（命中 `.gitignore` 的用 `-f`）后随 `r84-campaign:` 提交入库。
  任务书 §5.6 的「每腿提交本腿证据」与冻结协议冲突时，以冻结协议为准（本轮记录该差异，不改判据）。
- 观测器全程 0/未设；配额与 fixture 未改；单机顺序执行，不并行跑其它负载。

## 5. 协调者书面裁定（逐字抄录）

### R-1（声明 CI 与 checker 的抽样顺序差）

`aggregate.py:227` 的 bootstrap 先抽 **F** 臂，冻结 checker 与 `second_impl` 先抽 **C** 臂，导致声明的
`ci.R_round` 与 checker 相差 ≤7.5e-4。**本轮不改驱动**（改驱动会变更 `drivers.sha256` 与起始条件）；
**判决一律以 checker 自身 CI 为准**，报告中如实标注该差异及量级。

### R-7（soak 门两臂读法）

冻结 checker 与生产者的 `soak` 门按**两臂**判定，而冻结 criteria 文本写的是「F 臂」——这是冻结件之间的
既有冲突，比文本更严。若 soak 门判 FAIL，只能表述为「**窗口比值未达 0.90**」，并同时给出 F 臂
E1/E2/E3 与两轮吞吐的实测值；**不得单方归因为候选回归**，也不得因此改写判据。

### R-8（`freeze.txt:135` 过期）

`drivers_sha256=9bf70f8b…` 指向上一版，属纯记录性（checker 不读它，读 `freeze.json`）。**禁止修改
冻结件**；权威登记为 `legs/drivers.sha256`（已在 `deviations.md` D-15 披露）。

## 6. 独立验证已披露的既有差异（只记录，不改代码）

- **R-3**：checker 不校验声明的 CI 数值（只复核点估计与门判定），报告中声明的 CI 仅作披露。
- **R-4**：探针出错时 `byte_identity=null` 仍 PASS（不变量缺证据不等于不变量成立，报告中显式标注）。
- **R-5**：生产者 Gate 0 仪器门只覆盖 5 项判据中的 2 项。
- **R-6**：生产者 latency/retention 门不计 A 臂的 fail/void（比 checker 宽松）；判决以 checker 为准。

## 7. 执行者观察的其它既有状态（不改冻结件）

- `crash-recovery/CONSTRUCTION/ORDER.json` 当前 sha256 前缀 `61275d01…`（176 行 / 8,304 B），与
  `freeze.txt:117` 的 `construction_probe_sha256_rev2=73cf81da…` 不同。该文件在冻结提交
  `0de49d9a` **之后**由 `9232289b`（Gate 0 rerun2，非腿证据提交）追加了 `gate0_epochs.rerun2`
  段；`stageB-fix/README.md:320` 已按「修改前后同为 `61275d01…`」记录该状态，`deviations.md`
  D-14 披露了 CP 与 Gate 0 的跨 epoch 组合。本轮**未修改**该文件。
- `legs/LEDGER.jsonl` 开跑前 0 字节（`e3b0c442…`），符合阶段 B 起点。

## 8. 时间线与逐腿结果

见本文件 §9 起（收尾时追加）。

---

## 9. 执行结果（**BLOCKED**：第 33 腿 VOID，按冻结作业卡停止）

- **进度**：35 / 84 腿已执行（34 OK、1 VOID），完成度 41.7%；**未跑**第 36–84 腿。
- **时间线**：首腿 `start_utc = 2026-11-09T05:14:18Z`，末腿（第 35 腿）`end_utc = 2026-11-09T05:24:23Z`；
  35 腿墙钟 **605 s（10.1 min）**；单腿时长 min/中位/max = 12 / 14 / 16 s；相邻腿
  `end_utc → 下一 start_utc` 最小间隔 **2.0 s**（满足 ≥2 s）。
- **LEDGER**：35 行（`wc -l`），`start_utc` 严格单调；35 行的 `raw_sha256` 与实测
  `legs/<leg>/raw.jsonl` **逐条相等（35/35）**；`soak_raw_sha256` 全为 `null`（前 35 腿无 X1S/soak 腿）。
- **提交**：35 条 `r84-leg:`（每条只含 `legs/LEDGER.jsonl`）+ 3 条非腿文档提交（见 §14）。
- **腿级不变量（35/35 全部成立）**：`launcher-stop` clean + `terminal_proof_written` +
  `unresolved_operations=false`；审计链 `head_equals_tail`；结束时 `session_seats=0`、
  `active_permits=0`、`unknown_held_permits=0`；`observer_check.clean=true`（观测器全 0）；
  `audit.durability_source=audit_file_v1`。34 腿 `void_reasons=[] ∧ fail_reasons=[]`。

### 9.1 逐腿表（35 腿）

| # | leg_id | port | 场景 / 协议 / 臂 / 轮 / 臂内序号 | status | commit | rerun |
|---:|---|---:|---|---|---|---:|
| 1 | `f1-json-pipeline-a-r1-1` | 25000 | F1.select-1 / json-pipeline / A / 1 / 1 | **OK** | `8ea5718` | 0 |
| 2 | `f1-json-pipeline-c-r1-1` | 25001 | F1.select-1 / json-pipeline / C / 1 / 1 | **OK** | `52f4da3` | 0 |
| 3 | `f1-json-pipeline-f-r1-1` | 25002 | F1.select-1 / json-pipeline / F / 1 / 1 | **OK** | `2072e19` | 0 |
| 4 | `f1-json-pipeline-f-r1-2` | 25003 | F1.select-1 / json-pipeline / F / 1 / 2 | **OK** | `b0748a4` | 0 |
| 5 | `f1-json-pipeline-c-r1-2` | 25004 | F1.select-1 / json-pipeline / C / 1 / 2 | **OK** | `340bfde` | 0 |
| 6 | `f1-json-pipeline-a-r1-2` | 25005 | F1.select-1 / json-pipeline / A / 1 / 2 | **OK** | `64f1af9` | 0 |
| 7 | `f1-json-pipeline-f-r2-1` | 25006 | F1.select-1 / json-pipeline / F / 2 / 1 | **OK** | `4efaeaa` | 0 |
| 8 | `f1-json-pipeline-c-r2-1` | 25007 | F1.select-1 / json-pipeline / C / 2 / 1 | **OK** | `dbef042` | 0 |
| 9 | `f1-json-pipeline-a-r2-1` | 25008 | F1.select-1 / json-pipeline / A / 2 / 1 | **OK** | `9f87a32` | 0 |
| 10 | `f1-json-pipeline-a-r2-2` | 25009 | F1.select-1 / json-pipeline / A / 2 / 2 | **OK** | `e585998` | 0 |
| 11 | `f1-json-pipeline-c-r2-2` | 25010 | F1.select-1 / json-pipeline / C / 2 / 2 | **OK** | `127ef9e` | 0 |
| 12 | `f1-json-pipeline-f-r2-2` | 25011 | F1.select-1 / json-pipeline / F / 2 / 2 | **OK** | `fb44253` | 0 |
| 13 | `f1-protobuf-pipeline-a-r1-1` | 25012 | F1.select-1 / protobuf-pipeline / A / 1 / 1 | **OK** | `26c0a9f` | 0 |
| 14 | `f1-protobuf-pipeline-c-r1-1` | 25013 | F1.select-1 / protobuf-pipeline / C / 1 / 1 | **OK** | `f3136f0` | 0 |
| 15 | `f1-protobuf-pipeline-f-r1-1` | 25014 | F1.select-1 / protobuf-pipeline / F / 1 / 1 | **OK** | `1d4320b` | 0 |
| 16 | `f1-protobuf-pipeline-f-r1-2` | 25015 | F1.select-1 / protobuf-pipeline / F / 1 / 2 | **OK** | `62b0d1f` | 0 |
| 17 | `f1-protobuf-pipeline-c-r1-2` | 25016 | F1.select-1 / protobuf-pipeline / C / 1 / 2 | **OK** | `05a0540` | 0 |
| 18 | `f1-protobuf-pipeline-a-r1-2` | 25017 | F1.select-1 / protobuf-pipeline / A / 1 / 2 | **OK** | `d3e000f` | 0 |
| 19 | `f1-protobuf-pipeline-f-r2-1` | 25018 | F1.select-1 / protobuf-pipeline / F / 2 / 1 | **OK** | `fdddfe6` | 0 |
| 20 | `f1-protobuf-pipeline-c-r2-1` | 25019 | F1.select-1 / protobuf-pipeline / C / 2 / 1 | **OK** | `6ad563e` | 0 |
| 21 | `f1-protobuf-pipeline-a-r2-1` | 25020 | F1.select-1 / protobuf-pipeline / A / 2 / 1 | **OK** | `13febdc` | 0 |
| 22 | `f1-protobuf-pipeline-a-r2-2` | 25021 | F1.select-1 / protobuf-pipeline / A / 2 / 2 | **OK** | `7f5f75e` | 0 |
| 23 | `f1-protobuf-pipeline-c-r2-2` | 25022 | F1.select-1 / protobuf-pipeline / C / 2 / 2 | **OK** | `aff7671` | 0 |
| 24 | `f1-protobuf-pipeline-f-r2-2` | 25023 | F1.select-1 / protobuf-pipeline / F / 2 / 2 | **OK** | `81d47b7` | 0 |
| 25 | `l1-json-pipeline-c-r1-1` | 25024 | L1.list-20 / json-pipeline / C / 1 / 1 | **OK** | `4e4d406` | 0 |
| 26 | `l1-json-pipeline-f-r1-1` | 25025 | L1.list-20 / json-pipeline / F / 1 / 1 | **OK** | `4e22c0b` | 0 |
| 27 | `l1-json-pipeline-f-r1-2` | 25026 | L1.list-20 / json-pipeline / F / 1 / 2 | **OK** | `f46328f` | 0 |
| 28 | `l1-json-pipeline-c-r1-2` | 25027 | L1.list-20 / json-pipeline / C / 1 / 2 | **OK** | `9c6f97b` | 0 |
| 29 | `l1-json-pipeline-f-r2-1` | 25028 | L1.list-20 / json-pipeline / F / 2 / 1 | **OK** | `1b5c3ed` | 0 |
| 30 | `l1-json-pipeline-c-r2-1` | 25029 | L1.list-20 / json-pipeline / C / 2 / 1 | **OK** | `dd694fe` | 0 |
| 31 | `l1-json-pipeline-c-r2-2` | 25030 | L1.list-20 / json-pipeline / C / 2 / 2 | **OK** | `7185d0b` | 0 |
| 32 | `l1-json-pipeline-f-r2-2` | 25031 | L1.list-20 / json-pipeline / F / 2 / 2 | **OK** | `2e71d43` | 0 |
| 33 | `b1-json-pipeline-c-r1-1` | 25032 | B1.batch-20 / json-pipeline / C / 1 / 1 | **VOID** | `9c9b7f6` | 0 |
| 34 | `b1-json-pipeline-f-r1-1` | 25033 | B1.batch-20 / json-pipeline / F / 1 / 1 | **OK** | `33c9252` | 0 |
| 35 | `b1-json-pipeline-f-r1-2` | 25034 | B1.batch-20 / json-pipeline / F / 1 / 2 | **OK** | `ad96f0b` | 0 |

## 10. 第 33 腿 VOID 的证据

`legs/b1-json-pipeline-c-r1-1/meta.json`：

| 字段 | 值 |
|---|---|
| `status` | `VOID` |
| `void_reasons` | `["http_429", "quota_rejection"]` |
| `fail_reasons` | `["5xx_or_unknown_or_transport"]` |
| `samples_timed` | 60 |
| `status_counts` | `{"200": 59, "429": 1}` |
| `outcome_counts` | `{"ok": 40, "mismatch": 19, "http_error": 1}` |
| `timed_seconds` | 1.47 |
| `stop_clean` | `true`（非环境问题） |

`raw.jsonl` 中命中 void 的样本（第 34 条计时样本）：

```json
{"phase":"timed","status":429,"outcome":"http_error","error_code":"quota_exceeded",
 "detail":"quota_exceeded","duration_ms":149.702541,"rows":0}
```

平台侧计数器（同一腿 `metrics_before` → `metrics_after` 差分）：

```
admitted_requests_total: 470 → 1811（差 1,341）
rejected_requests_total:   0 →   24
rejection_reasons_total:            {"rate_limit": 24}
```

**该腿同时被 `legrun.py` 记成 FAIL 原因**，原因是它的粗判据把 `http_error` 归入
「5xx/unknown/transport」；冻结 checker 的 `classify_record`（`checks/check.py:1348-1352`）
对 `status==429` 先判 `void`。故按冻结判据这是 **VOID（`void_conditions[1]`：出现 429 或任何配额拒绝）**，
不是 FAIL。`legrun.py` 的 `fail_reasons` 是过粗分类，不改变冻结口径。

## 11. 根因：B1 的准入消耗贴近冻结的 500 rps 令牌桶边界

同批 3 条 B1 腿（第 33–35 腿）的平台侧读数对照（同一 before/after 快照口径）：

| 腿 | 臂 | status | timed_s | admitted 差分 | rejected 差分 | `rejection_reasons_total` |
|---|---|---|---|---:|---:|---|
| `b1-json-pipeline-c-r1-1` | C | **VOID** | 1.47 | 1,341 | **24** | `{"rate_limit":24}` |
| `b1-json-pipeline-f-r1-1` | F | OK | 1.52 | 1,364 | 22 | `{"rate_limit":22}` |
| `b1-json-pipeline-f-r1-2` | F | OK | 1.51 | 1,361 | 25 | `{"rate_limit":25}` |

同一时期 **32 条 F1/L1 腿**（F1 json 12、F1 protobuf 12、L1 8）的同一读数是
**admitted 384、rejected 0、`{}`**（逐腿完全一致）。即：

- B1 每条腿在 before/after 两次快照之间约 **1,341–1,364 次准入**（覆盖 60 个计时样本 +
  3 次 payload probe，约 22 次/样本），而令牌桶容量 = `RequestsPerSecond` = **500**、补充速率 500/s
  （`prototypes/v1/platform/admission.go:154`、`:218-235`）；F1/L1 腿每次只有 384 次准入，
  落在桶的突发容量内，故 0 拒绝。
- 因此 **B1 腿整体坐在配额边界上**：是否有一条拒绝落进计时样本取决于时序。本批 3 腿中命中 1 次
  （1/3）。这正是冻结前的 `scenario_sample_size_note` 想避免、却在 B1 的 20→60 上调后重新出现的
  形态（R62 记录的 X1 100 请求/级 429 风暴是同一类问题，当时以「降到 50/级」在**冻结前**修掉）。
- 同一条腿的平台计数 24 次拒绝而客户端只看到 1 次 429：其余 23 次没有落到这 60 个顶层样本的
  `status` 上（本轮不做代码级追踪，未归因）。这一差异意味着「429 是否落在计时窗口」更接近抽签，
  而不是「跑得慢就不会中」。

## 12. 停止依据（为什么没有自行重跑）

1. **任务书 §2 必读第 1 项 / `stageB-fix/README.md` §12.4**：`meta.status == VOID` 时
   **停下来报告协调者**，不得自行改 `legs/plan.txt` 或 `LEDGER.jsonl`；重跑键是
   `legrun.py --rerun-index 1` 同参数，且 **BLK-6 明确「未自动化」**。
2. **冻结的 `void_procedure`（`criteria.json`）** 要求把该腿原始数据整体移入
   `legs/<leg>/void/` 后重跑。但冻结驱动**没有实现**这条路径：`legrun.py` 遇到同名腿目录直接
   `SystemExit`，`r84_campaign.py` 只按 `plan.txt` 的 `rerun_index=0` 驱动。若要执行，必须
   **手工拼装**（新端口、`--rerun-index 1`、手写 LEDGER 行与 `r84-leg:` 提交），这属于
   「自行发明执行程序」，不在执行者授权内。
3. **落地布局与冻结 checker 互相冲突（未裁定）**：
   - 新增 `…-rerun1` 目录会让 `legs/` 出现 85 个腿目录 → `G2.9`（总数必须 84）、`G2.8`
     （每场景腿数）、`G2.11`（臂内 index 必须 1..n 连续，重跑腿 index 重复）、`G2.12`
     （每 `(场景,轮,臂)` 腿数）全部失败；
   - 按 `void_procedure` 只把 `raw.jsonl` 移入 `<leg>/void/` 则 `Leg.raw` 为空 →
     `G2.10`（每腿计时样本数必须等于冻结值）失败；
   - 冻结包里**没有**重跑端口分配（`plan.txt` 一腿一端口，协议禁止复用端口，
     25084–25099 是 Gate 0 块），也没有「重跑腿如何与被替代腿对账」的规则。
   以上任何一条都属**判据/协议层决定**，执行者不得自行选择。
4. **重跑解决不了根因**：§11 显示这是冻结样本量（60/腿）与冻结配额（500 rps）的结构性冲突，
   重跑只是重掷骰子，并且会让「哪条腿活下来」与计时抖动相关，引入选择偏差。
5. **任务书 §10 边界**：涉及「是否改判据 / 是否补跑 / 是否改冻结件」的判断一律停下报告。

**另需披露的执行事实**：`r84_campaign.py` 不检查 `legrun.py` 的退出码（只做 stamp/scenario 校验后
即写 LEDGER），所以第 33 腿 VOID 之后，包装器继续跑了第 34、35 腿，执行者才从日志看到 VOID。
第 34、35 腿本身是冻结顺序里的正当腿（各自新栈新卷、端口 25033/25034、LEDGER 与提交齐全、
G6.10 窗口不受影响），但它们是在 VOID 之后执行的，需在收尾说明中如实记录。这是驱动行为，
本轮未修改驱动。

## 13. 恢复点与需要协调者裁定的事项

**已固定的现场**：第 1–32 腿 OK、第 33 腿 VOID、第 34–35 腿 OK；下一条待跑腿是 **第 36 腿
`b1-json-pipeline-c-r1-2`（port 25035）**。35 条 LEDGER 行与 35 条 `r84-leg:` 提交已入库，
腿证据目录在 `legs/` 下**未暂存**（按冻结协议由 `--closing` 统一入库）。

**需要裁定（三选一或另行指示）**：

- **(a) 授权具体重跑程序**：给出重跑端口（例如 25084 起的 Gate 0 空闲块）、被替代腿的落盘布局
  （保留目录 + `void/` 子目录，还是以 `_` 前缀移出发现范围）、LEDGER 行与 `r84-leg:` 消息形态、
  以及 checker 侧对「重跑腿 vs 被替代腿」的对账口径。执行者按此重跑第 33 腿后从第 36 腿继续。
- **(b) 判据/协议层修正**：例如给 B1 计时加样本间隔（降低每腿峰值准入率）、或调整
  `RequestsPerSecond` 与样本量的组合。这会改冻结件，**必须由协调者/owner 决定并走 deviations**，
  执行者不实施。
- **(c) 接受该 VOID 并继续 36–84**：B1 的 `non_inferiority_latency` 门将按
  `slot_exhausted / rerun_pending` 走 `NOT_PROVEN(NP-VOID)`，按 r84 的
  `merge_policy_override`，整轮**不可合入**。若协调者选择此路，执行者继续跑完剩余 48 腿并如实出报告。

**不建议**：把该腿当作 FAIL 直接判 B1 门失败（冻结判据里 429 是 void，不是 fail），
或删/改该腿证据。

## 14. 栈结算与留证状态

- **无残留运行中的栈**：`pgrep` 无 `r84_campaign.py` / `legrun.py` / `dev.py --listen 250xx` /
  `peri-platform-cand` / `peri-loom-cand`；`lsof -nP -iTCP -sTCP:LISTEN` 在 **25000–25099 命中 0**；
  `docker ps -a` / `docker volume ls` 无 `r84` 条目；未触碰 `peri-r71-diag` 及其它既有容器/卷。
- **磁盘现场**：`/private/tmp/r84-stageA-exec/runs/` 下 36 个 run 目录（35 条性能腿 + A 臂自证），
  每腿独立、未复用；`legs/` 下 35 个腿目录 + `_selfcheck/` + `_gate0-x1-*`（Gate 0，非腿）。
- **git 现场**：分支 `round/r84-construction`；`HEAD` = 本报告提交的父提交 +
  1 条 `docs(r84)：…` 提交（见 §15）；`git status --porcelain` 为 **35 条未跟踪腿目录**
  （冻结协议要求 `--closing` 才暂存证据）。未 push、未打 tag、未动 `main`、
  未 `amend` / `rebase` / `reset`，未使用 `git add -A`。
- **未修改的冻结件**：`criteria.json` `a31caaac…`、`thresholds.json` `1613697c…`、
  `protocol.md` `0ab3341f…`、`gate0.md` `c7f15b71…`、`adversarial.md` `129d1e17…`、
  `freeze.txt` `a6b30dbb…`、`freeze.json` `39a59699…`、`r84-criteria-delta.md` `2f709827…`、
  `FREEZE.md` `8c58a990…`、`checks/check.py` `f42d6f4f…`、`checks/second_impl.py` `4160cd33…`、
  `checks/checks.sh` `a648b9bd…`、`checks/check-pins.json` `6e4e77d7…`、`legs/plan.txt` `d8f35529…`
  （开跑后未变动；`legs/LEDGER.jsonl` 按协议只由驱动追加）。
- **未做的事**：未跑 `--closing`（会生成半套 `perf-results.json` 并做收尾提交，在 VOID 未裁定前
  没有意义）；未跑 `check.py`（判据侧自检属复验方职责，且 84 腿未齐）；未改任何产品代码。

## 15. 本轮新增的提交（非腿）

| sha | 标题 | 内容 |
|---|---|---|
| `9c72284e` | `docs(r84)：阶段 B campaign 开跑前预检与驱动 sha 首段（非腿证据）` | 本文件 §1–§8 |
| `15e3027f` | `chore(r84)：A 臂自证产物入库（非腿证据）` | `legs/_selfcheck/arm-selfcheck.json` |
| （本条） | `docs(r84)：阶段 B 第 33 腿 VOID 停跑报告（35/84，非腿证据）` | 本文件 §9–§15 |
