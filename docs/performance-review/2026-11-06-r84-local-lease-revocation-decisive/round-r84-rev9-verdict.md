# R84 rev9 终态（无判决）

- 归档时间（`date -u`）：`2026-11-09T07:40:41Z`（UTC 日期 **2026-11-09**）
- 分支：`round/r84-construction`；起点：`main@ea63e9f6`（**未改动**）
- 本轮终态代码 HEAD：`e5b232a7`（缺陷记录提交）；本文档随归档提交落盘
- 性质：**只读归档**。本轮未改判据、未改驱动、未改 checker、未重跑任何腿、未产生新测量、未执行 `--closing`。

## 1. 终态：无判决（NO_VERDICT）

| 项 | 值 |
|---|---|
| `CONFIRMS_BLOCKER` | **yes** |
| `REV9_VIABLE` | **no** |
| `blockers` | **5**（A、B、C、D、E） |
| rev9 判决 | **无**——不产出 `PASS` / `FAIL` / `NOT_PROVEN` |

依据：独立阻断复核 `rev9-run/verify/verdict.txt`
（`VERDICT: PASS | CONFIRMS_BLOCKER: yes | REV9_VIABLE: no | blockers=5 | items=6`）
与 `rev9-run/verify/report.md`（557 行 / 35,438 B / `96278c58…`，V1–V6 全 PASS）。复核结论**原样采信**：
冻结件不变的前提下，rev9 无法产出可用的 84 腿判决。

**候选不得据此合入。** rev9 没有任何门级结论，也没有任何「平台行为」结论；本文件不构成合入依据。

## 2. 阻断项 A–E（谁是仪器缺陷、谁在冻结包内）

| # | 阻断项 | 事实（一句话） | 证据 |
|---|---|---|---|
| A | entry 记账读错响应结构 | 冻结 `runner.py:911-920` 读 `doc["pipeline"]["entries"]`，平台真实 HTTP v3 回复是 `{baton, results}` ⇒ 恒返回 `(0,0,0,0)` ⇒ 64 条 JSON pipeline 腿的每个 timed 样本被改写成 `entry_mismatch`（12 腿实测 **1,500/1,500**） | `verify/report.md:62-166`；执行者 `instrument-defect/README.md` §1 |
| B | 在 `Measurement` 上调用 `.get()` | `runner.py:608-612` 对 dataclass 实例调用 `.get` ⇒ `AttributeError`；**顺序腿**从第 2 个样本起必撞（X1L/X1S 20 条与 H1 cursor 8 条不触发） | `verify/report.md:170-248`；`corrigendum-1.md` COR-2 |
| C | 五戳位置与 checker 读取位置不一致 | `legrun.py:326` 写 `meta["stamp"]`，`check.py:2607-2616 / :2929 / :2949` 读 `meta` 顶层 ⇒ G6.6/G6.12 `NOT_PROVEN`、G6.13 `FAIL`；**完整 84 腿同样**，经 `gate_mapping` 折成 `NP-VOID` | `verify/report.md:363-388`；`corrigendum-1.md` COR-3 |
| D | `check-pins.json` 把 LEDGER 钉成空文件 | `frozen_files["legs/LEDGER.jsonl"] = {e3b0c442…, lines: 0, bytes: 0}` ⇒ 任何合法 append 都让 G1.9 `FAIL`（实测 12 行即失败）⇒ `NP-VOID` | `verify/report.md:373-374, :387`；`corrigendum-1.md` COR-4 |
| E | protobuf 无 wire 级 entry 计数器 | 真实 protobuf pipeline 40 B 二进制，`json.loads` 抛 `UnicodeDecodeError`；冻结驱动与 `second_impl` 都没有 protobuf 计数器，而判据要求 `{request_entries:2, execute:1, close:1, error:0}` | `verify/report.md:252-286`；`corrigendum-1.md` COR-5 |

C/D/E 是执行者**未报告**的独立阻断项（`verify/report.md:503-509`）；A/B 是执行者主张且被确认的两项。
`blockers=5` 的含义见 `verify/report.md:557`。

## 3. campaign 终态：12 条已完成腿 + 1 条不完整腿，**仅作证据保留**

- 腿 1–12：`f1-json-pipeline-{a,c,f}-r{1,2}-{1,2}`，端口 **25000–25011**，`2026-11-09T07:15:52Z` –
  `07:19:05Z`，每腿 125 个 timed 样本，共 **1,500** 个样本。
- 腿 13：`f1-protobuf-pipeline-a-r1-1`，端口 **25012**，`07:19:07Z` – `07:19:21Z`，
  `status=FAIL`、`fail_reasons=["harness_exception"]`、`samples_timed=null`、`raw_sha256=null`，
  目录只有 `leg.txt` / `meta.json` / `metrics.json`（无 `raw.jsonl` / `summary.json`），
  **无 LEDGER 行、无 rev9 提交**。

**处置（三者同时成立）**：

1. **不补跑**：`criteria.json retest_rule` 是闭集；`fail_conditions[2]` 明写 entry 记账不符是 FAIL、
   不是 void，不得靠补跑洗掉；本 epoch 已在腿 13 终止。
2. **不洗掉**：12 条腿的 1,500 个 `entry_mismatch` 样本与腿 13 的 `harness_exception` 原样保留；
   不重算、不回填、不改写 `raw.jsonl`/`meta.json`。
3. **不计 PASS/FAIL**：本 epoch **无判决**，12 条腿与腿 13 都**不进入任何门级统计**。
   腿 13 属**不完整腿 / 采集缺失**（无 timed 样本，`fail_conditions[2]` 不字面适用），
   不是「entry-mismatch 的 FAIL 样本」（`verify/report.md:349-361`、`corrigendum-1.md` COR-7）。

腿级事实表：`rev9-run/legs-facts.tsv`（14 行；第 13 行的 `leg_commit` 列归属错误见
`corrigendum-1.md` COR-6，该列是 **rev8** 同名腿的提交 `26c0a9f9…`）。

## 4. 未运行 checker 判决

- 本轮**未执行** `--closing`：没有 `r84-campaign:` 提交，没有 `legs/perf-results.json` /
  `summary.md` / `retention.json` / `invariants.json`。
- 因此 rev9 **不产出** `PASS` / `FAIL` / `NOT_PROVEN`。
- 独立复核另跑过一次 `check.py --legs`（13/84 腿、无 `--closing`），**只用于仪器诊断**：
  其中 G2.x/G3.7/G6.7/G6.8/G6.10/G6.11 的 FAIL 是「不完整 campaign / 未收尾」的伪影，
  **不是 rev9 的判决**；C/D 的结构性结论不依赖 closing（`verify/report.md:388`、`:525`）。
- 冻结文本对 12 条腿的处置与「不计 PASS/FAIL」不冲突：`classify_record` 的 `fail` 是**冻结规则下**
  的单样本分类，而本轮按 `fail_conditions[2]`/`retest_rule` **停止 campaign、不进判决流程**；
  任何门级引用都必须来自一次完整 84 腿 + `--closing` 的运行。

## 5. 冻结完整性

- `rev9/MANIFEST.sha256` 复校（归档前、归档后各一次）：**66 行，65 匹配、0 缺失、1 差异**。
- 唯一差异：`legs/LEDGER.jsonl` —— 冻结时为**空文件**（`e3b0c442…` / 0 行 / 0 B），campaign 追加为
  **12 行 / 3,672 B**（`81cf5ae0…`）。这是 append-only 的 campaign 证据，不是对冻结文件的改写。
  12 行的 `raw_sha256` 与 `legs/<id>/raw.jsonl` 实测 sha256 全部一致（`verify/report.md:407-413`）。
- **口径说明（引用时必须带上）**：相对 `freeze_commit=bda9d396`，`MANIFEST.sha256`、
  `checks/check-pins.json`、`freeze.json`、`freeze.txt` 也曾被改动；这些改动全部来自 identity commit
  `79015b1a`（`2026-11-09T06:54:21Z`，早于首腿 `07:15:52Z`），属「写回 `freeze_commit`」的冻结元数据步骤。
  按「最终冻结包（首腿前）」口径 → 唯一差异是 LEDGER；按「`bda9d396` 提交内的字节」口径 → 不成立
  （`verify/report.md:499`）。
- rev8 冻结件未触碰：`rev9/legs/_prior-epoch-r84-rev8/MANIFEST.sha256` 35/35 匹配；顶层 `freeze.txt`
  的 12 个冻结路径 12/12 匹配（`verify/report.md:415-432`）。rev8 的 36 个 run 目录改名后 178,607 个文件
  前后清单逐字节相同（`:434-454`）。

## 6. 提交链与仓状态

```
b2c70056  docs(r84-rev9)：记录独立复验披露项（PARTIAL，0 阻断）
c194447d  docs(r84-rev9)：记录执行轮预检（资源门、端口、二进制、驱动、pins、MANIFEST）
9a1af5ef → ca6f8689   12 条 r84-leg:（criteria_sha16=b0ba48200f155296，freeze=bda9d396）
e5b232a7  docs(r84-rev9)：记录阻断性仪器缺陷（entry 记账读错响应结构、Measurement 上调用 get）
本次归档提交（本文档所在提交）
```

- 12 条 `r84-leg:` 提交各只含 `legs/LEDGER.jsonl`（append 一行），`start_utc` 严格单调。
- **未 push**：远端无 `round/r84-construction`（`git ls-remote` 无该 ref）；本地无 upstream。
- **未打 tag**：`git tag --points-at HEAD` 为空。
- **`main` 未动**：local `main = ea63e9f69ba07458cdf150b1dc1c967faf1c61de`（与起点相同）。
- 工作树：本次归档前 `git status --porcelain | wc -l = 48`，全部为未跟踪的 campaign 腿目录
  （`rev9/legs` 13 项 + 顶层 rev8 legs 35 项）；**无 modified tracked 文件**（`verify/report.md:490`）。
  本次归档**未添加**这些腿目录，只按显式路径添加 5 个文件（2 份复核副本 + 3 份文档，
  `git add -A` 未使用）。

## 7. 环境

- **原生本地栈**（`dev.py --no-build --listen 127.0.0.1:250xx`），宿主 `Darwin arm64`；
  **无容器、无 Docker 卷**参与 rev9（`docker ps -a` 无 r84 容器；卷列表无 rev9/r84 卷）。
- 预检：资源门双采样达标（reclaimable 9.69 / 9.73 GiB ≥ 3.0；disk 153.73 GB ≥ 8.0）；
  端口 25000–25083 起跑前 0 条监听（`rev9-run/preflight.txt` §1–§2）。
- **无遗留进程**：全部腿与 scratch 栈均 SIGTERM 干净停止，
  `launcher_stop = clean / terminal_proof_written / unresolved_operations=false / hmac_verified=true`；
  端口 25000–25086 结束时无监听（`verify/report.md:456-473`）。
- **`peri-r71-diag` 未触碰**：容器 `created=2026-11-05T02:20:48Z`、`started=2026-11-05T02:20:48Z`、
  `restarts=0`，自 2026-11-05 起未重启（无法证明期间无人 `docker exec`，但无状态变化）。

## 8. 开放项（只读观测，未追查）

`origin/main` 与本地 `main` 不同。**只记录现有 refs 的观测值，未 fetch、未 push、未追查原因**
（`verify/report.md:493`、`:528`）：

```
$ git rev-parse origin/main main
d79b7f4bba133a8dff5bb03dbaf65ae381557e27      # origin/main
ea63e9f69ba07458cdf150b1dc1c967faf1c61de      # main

$ git log -1 --format='%H %ci %s' origin/main main
ea63e9f69ba07458cdf150b1dc1c967faf1c61de 2026-11-09 01:08:29 +0800 docs(r83)：revision 8 变异战役转录与冻结提交

$ git log -1 --format='%H %ci %s' origin/main        # 同一 ref 单独取，补记
d79b7f4bba133a8dff5bb03dbaf65ae381557e27 2026-11-05 20:01:03 +0800 docs(perf)：记录 R74 会话建立上限探针——connect 预热不足门槛

$ git rev-list --left-right --count main...origin/main
117     0        # main 领先 origin/main 117 个提交，落后 0 个
```

- 该分叉**不由本次复核判定归属**，也不是 campaign push 的证据（远端没有 `round/r84-construction`）。
- 按任务约束：**未 fetch、未 push、未追查原因**；本项保持 open。

## 9. 下一步（rev10 前置，非本轮结论）

1. 修 **A/B/E**（驱动）与 **C/D**（冻结包内的 schema 与 pins 语义）；C/D 是 rev9 `README.md` §5
   未覆盖的两项，见 `corrigendum-1.md` §10。
2. **冻结前全链路干跑**：Gate 0 必须用真实栈跑通 84 腿形态（含 protobuf wire 计数器、`meta["stamp"]`
   与 checker 读取位置、LEDGER 追加后的 G1.9），而不是只用合成响应体（见 `deviations.md` D-28）。
3. 新 revision 需**新冻结 + 新独立验证 + 新 84 腿**；rev9 的 12+1 条腿不得复用、不得补跑。
