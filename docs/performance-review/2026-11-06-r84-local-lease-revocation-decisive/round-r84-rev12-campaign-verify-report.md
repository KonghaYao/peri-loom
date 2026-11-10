# r84 rev12 — 84 腿 campaign 独立复核报告

- 复核对象：`docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/` 及其
  `rev12-run/campaign/` 证据
- 主工作树：`/private/tmp/r84-construction/wt`；分支 `round/r84-construction`
- 复核时 HEAD：`936a773c19bc06adbc8a2154bc31b3a292a70303`
- 复核方式：只读核验 + 独立复算（不 import checker、不修改 producer/checker、不重跑腿部测量、不写 LEDGER）
- 复核者 scratch：`/private/tmp/r84-rev12-campaign-verify/`（`audit.py`、`audit-result.json`）

> 本报告只记录复核者的观察与复算；判决与纪元处置由协调者裁定。执行者的
> `rev12/**`、`rev12-run/**` 一个字节未改。

## 0. 顶层结论

| 结论 | 值 | 依据 |
|---|---|---|
| `CAMPAIGN_EVIDENCE` | **VALID** | 84/84 腿完整、可求值、干净停止、审计链连续、卷/端口唯一、fixture 完整、默认配额；0 void / 0 void 重跑；性能数据可由原始 raw 独立复算。仪器层另有 **PARTIAL**（G5.7 producer 缺陷、G6.17 checker 缺陷），见 §4。 |
| `VERDICT_OBTAINABLE` | **yes** | 冻结 checker 产出 `VERDICT: FAIL` / `MERGE_ALLOWED: false`；复核者从 raw 独立复算得到相同的两门性能 FAIL。 |
| `EPOCH_DECISION`（建议） | **以 FAIL 收束纪元** | `non_inferiority_latency`（B1）与 `soak`（R-7 两臂口径）均为真实数据上的冻结规则 FAIL；即使把 G5.7/G6.17 视为仪器缺陷并排除，verdict 仍为 FAIL（§3.4）。不建议“因仪器缺陷终止且无判决”，因为那会推翻一个由真实性能数据独立支撑的 FAIL。 |
| `RELAXATIONS_FOUND` | **none** | 冻结路径 diff = 0；criteria/thresholds/plan 逐字节不变；40 个阈值行不变；Gate 0 未重采；无 FAIL→PASS / NOT_PROVEN accepted / 槽位耗尽 PASS。 |
| 3 项待裁决 | leg53 **可接受但属判据缺口**；G5.7 **producer 缺陷**；G6.17 **checker 设计缺陷** | 见 §4。 |
| `FIX_REQUIRES_REFREEZE` | **yes（两项都是）** | G5.7 的修复在 `legs/scripts/legrun.py`（MANIFEST 覆盖）；G6.17 的修复在 `checks/check.py`（freeze.json 钉 sha）。 |

---

## 1. 身份与提交链

### 1.1 工作树身份

**Command run:**
```
git rev-parse HEAD
git rev-parse --abbrev-ref HEAD
git rev-parse main
git tag -l 'r84*' | wc -l
git status --porcelain | wc -l
git status --porcelain -- <rev12> | wc -l
git rev-parse HEAD:<rev12>
git ls-tree -r --name-only HEAD -- <rev12> | wc -l
find <rev12> \( -name __pycache__ -o -name '*.pyc' \) | wc -l
```
**Output observed:**
```
HEAD       936a773c19bc06adbc8a2154bc31b3a292a70303
branch     round/r84-construction
main       ea63e9f69ba07458cdf150b1dc1c967faf1c61de
r84 tags   0
porcelain  48
rev12 dirty 0
rev12 tree f553c4a975f8a5fa82e2a62ed81910f61b82c56f
rev12 tracked 689
pycache/pyc 0
```
**Result: PASS** — 与执行者自报的 HEAD / main / tag=0 / 689 tracked / 0 dirty / 0 pycache 完全一致；
`main` 是 HEAD 的祖先（`git merge-base --is-ancestor main HEAD` 为真）。

### 1.2 无 push / 无 upstream

**Command run:**
```
git rev-parse --abbrev-ref --symbolic-full-name @{u}
git branch -r --contains HEAD
git for-each-ref --format='%(refname)' refs/remotes
```
**Output observed:**
```
fatal: no upstream configured for branch 'round/r84-construction'
（git branch -r --contains HEAD 输出为空）
refs/remotes/origin/HEAD
refs/remotes/origin/feat/hrana3-query-duration
...（均不含 HEAD）
```
**Result: PASS** — 无 upstream、无任何远端跟踪分支包含 HEAD；结合
`post-campaign-identity.json` 的 `push_detected=false`，未 push。

### 1.3 48 条未跟踪文件

**Command run:**
```
git status --porcelain | awk '{print $2}'   # 48 条
# 分组 + 最新 mtime
```
**Output observed:**
```
35  docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/legs/<leg>/
13  docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev9/legs/<leg>/
0   rev12/**
newest untracked mtime = 1794208761  (2026-11-09 15:19 local)
freeze.json mtime      = 1794243514  (2026-11-10 00:58 local)
```
**Result: PASS（但需更正措辞）** — 48 条全部在 `rev12/` 之外，且**全部早于冻结**：
35 条是 rev8 时代留在包根的 leg 目录（rev8 的 `r84-leg:` 提交只跟踪 `legs/LEDGER.jsonl`），
13 条是 rev9 的 leg 目录。**没有**“campaign 新增的未跟踪证据”；campaign 的 84 腿证据全部在
`r84-campaign:` 提交内（见 1.4）。

### 1.4 提交链

**Command run:**
```
git rev-list --count 3e1ce0caf2a373085c74a63c63bae5da9fd7b692..HEAD
for p in 'r84-leg:' 'r84-campaign:' 'r84-void:'; do git log --oneline <range> --grep="$p" | wc -l; done
git diff-tree --no-commit-id --name-only -r <each leg commit>
git show <commit>:<rev12>/legs/LEDGER.jsonl   # k-th commit
```
**Output observed:**
```
range commits 90
r84-leg:      84
r84-campaign: 1   (dfa2d6849635a9ff736d153187100e051f1fa42f)
r84-void:     0
每腿 diff-tree: 恰好 1 个文件 = rev12/legs/LEDGER.jsonl（+1 行）
campaign commit: 587 个文件（84 腿证据 + perf-results.json 等）
LEDGER 前缀重放: 84/84 commits 的 blob == 最终 LEDGER 前 k 行，且行数 == k（0 violations）
rule_8 语法: 84/84 leg 消息匹配；campaign 消息匹配 legs=84
committer time ∈ [end_utc, next start_utc): 84/84
```
**Result: PASS** — 提交模型与 protocol §6 一致：每条 `r84-leg:` 只追加 LEDGER 一行，腿证据目录在
`r84-campaign:` 一次提交；每腿证据与 LEDGER 的绑定由 `raw_sha256`/`soak_raw_sha256` 承担（G6.8/G6.14
PASS，见 §2）。注意：任务清单里“每腿只改自己的 leg 目录 + LEDGER 逐腿行”的措辞与 rev12 协议不符；
rev11 的实际模型也是每腿只改 LEDGER（已对照 `79c86f52` 等 rev11 提交，均为 1 文件）。

### 1.5 包外无代码改动

**Command run:**
```
git diff --name-only 3e1ce0ca..936a773c | grep -v '^<rev12>/'
git diff --name-only 3e1ce0ca..936a773c -- <rev12> | sed 's|^<rev12>/||' | cut -d/ -f1 | sort | uniq -c
git diff --stat 3e1ce0ca..936a773c | tail -1
```
**Output observed:**
```
包外 22 个文件，全部在 rev12-run/（campaign 产物、preflight、interrupted、身份快照）
包内 589 个文件，全部在 rev12/legs/
611 files changed, 910530 insertions(+)
```
**Result: PASS** — 包外只有 `rev12-run/` 证据，没有 `prototypes/**` 或其它代码改动。

### 1.6 冻结件身份

**Command run:**
```
shasum -a 256 rev12/criteria.json rev12/thresholds.json rev12/legs/plan.txt rev12/checks/check.py
shasum -a 256 rev12/MANIFEST.sha256
head -c 424455 rev12/criteria.json | shasum -a 256
# MANIFEST 73 行逐行重算（sha/lines/bytes）
# legs/drivers.sha256 21 行逐行重算
```
**Output observed:**
```
criteria.json   f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff
thresholds.json bf17e9a532b780fc58fd63fb8596c5b2e47cf7b7730bd827dc29c5856df7655e
plan.txt        d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1
check.py        ed2c1aeb1cb3b0f21ec038a6ac121839f4c9d9cc3cd46aec8ba626e7c609c8fa (9021 lines)
MANIFEST        4ef252559b326fce6474b9901dcfaac8a9976d786b72786a8872fe5c9da72dc8 (73 data rows)
criteria prefix cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e
MANIFEST        73/73 rows ok
drivers.sha256  21/21 rows ok
second_impl.py  591ff644…（与 freeze.json 一致）
```
**Result: PASS** — 五个冻结件逐字节吻合；MANIFEST 与 drivers 逐行重算全对；criteria 前缀哈希不变。

### 1.7 40 个阈值行

**Command run:**
```
sed -n '2422,2461p' rev12/criteria.json
```
**Output observed:** 40 行 `x1_* / soak_* / b1_* / gate0_* / x1s_* / f1_l1_* / h1_* / w1_* / retention_*`
字面量完整，与 `thresholds.json` 的 40 个 `criteria_line` 一一对应；criteria 整体 sha 未变。
**Result: PASS**。

---

## 2. 逐腿证据真实性

### 2.1 全量结构核对（84/84）

复核者写了独立脚本 `/private/tmp/r84-rev12-campaign-verify/audit.py`，只读 `rev12/legs/**` 与
`rev12/legs/plan.txt`，不 import checker。全部 84 腿通过：

| 检查项 | 结果 |
|---|---|
| plan 84 腿 / 端口 25000–25083 各一次 / leg_id 唯一 | PASS |
| LEDGER 84 行 / 31,436 B / sha256 `d283172f…` | PASS |
| LEDGER 行 = plan（scenario/arm/round/index）；`commit=null`；`rerun_index=0`；`void_attempts=[]` | PASS |
| LEDGER `raw_sha256` == raw.jsonl 实测 sha；`soak_raw_sha256` == soak/raw.jsonl 实测 sha | 84/84 PASS |
| LEDGER `start_utc` 严格单调 | PASS |
| leg.txt `port` == plan 端口 | 84/84 PASS |
| leg.txt / meta.json 五戳（criteria_sha256、criteria_commit、freeze_tree、protocol_sha256、freeze_tag_object）逐字相等且 == 冻结值 | 84/84 PASS |
| platform/worker sha start == end；四者唯一值 == freeze（platform `a51b5725…`、worker `b6952052…`、launcher `10c44c8a…`、fixture `092c2ad7…`） | 84/84 PASS |
| observer_check.clean；所有开关 0；`--sql-open-observer` false | 84/84 PASS |
| 默认配额：`max_databases=8, max_sessions=16, max_concurrent=100, requests_per_second=500, max_sql_bytes=65536, max_result_bytes=4194304` | 84/84 同一值 PASS |
| arm 环境：A 臂 `PERI_SESSION_VALIDATION_LOCAL=0` + interval=0；C 臂无该变量 + interval=0；F 臂无该变量 + interval=1000；worker environ matches_arm | 84/84 PASS |
| fixture.complete=true 且 threads=201 / messages=8625 / content_chars=20177069 | 84/84 PASS |
| samples：F1/L1 125、B1 60、H1 20、W1 20、X1L 200 timed（204 raw）、X1S 3200 timed（4000 raw、16 块） | 84/84 PASS |
| rows：F1=1、L1=40、B1=20、H1=8625、W1=0、X1L=1、X1S 无 rows | 84/84 PASS |
| `response_masked_sha256` 每 (scenario,protocol) 单值；`response_masked_bytes` 单值 | 84/84 PASS |
| `mask_spec_id=r84-v9-mask-1`；`response_mask_span_count == len(span_keys)` | 6,080 timed 样本 PASS |
| pipeline entry 不变量（execute == request_entries-close、close=1、error=0） | 5,120 timed pipeline 样本 0 bad |
| status_counts ⊆ {200}；outcome_counts ⊆ {ok}；warnings=[]；fatal={}；worker_errors=[] | 84/84 PASS |
| launcher_stop：clean / terminal_proof_written / unresolved_operations=false / hmac_verified=true | 84/84 PASS（复核者用 `keys/owned-proof.key` 独立重算 HMAC，84/84 OK） |
| 审计链 head==tail、gap=0、previous_mismatch=0；合计 **277,588** 条 | 84/84 PASS |
| 结束态 session_seats=0 / active_permits=0 / unknown_held_permits=0（含 X1S soak summary） | 84/84 PASS |
| 84 个唯一 run 目录 + 84 个唯一 listen 端口；每个 run 目录有独立 backend | PASS |
| 0 条 429 / 5xx / outcome_unknown / 503 / audit_unavailable；rejection_reasons_total={}；audit dropped=0 | PASS |

逐腿审计记录数：F1 845、H1 1,322、B1 1,866、X1L 1,211、W1 677、X1S 12,491；
合计 277,588，与执行者自报一致（±0）。

### 2.2 抽检 18 腿（A/C/F × 8 场景段）

| leg | scenario | arm | rnd | port | timed | rows | masked bytes | status | audit | seats/permits | stop |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|---|---|
| `f1-json-pipeline-a-r1-1` | F1.select-1 | A | 1 | 25000 | 125 | 1 | 305 | {'200':125} | 845 | 0/0 | clean |
| `f1-json-pipeline-c-r1-1` | F1.select-1 | C | 1 | 25001 | 125 | 1 | 305 | {'200':125} | 845 | 0/0 | clean |
| `f1-json-pipeline-f-r1-1` | F1.select-1 | F | 1 | 25002 | 125 | 1 | 305 | {'200':125} | 845 | 0/0 | clean |
| `f1-protobuf-pipeline-a-r1-1` | F1.select-1 | A | 1 | 25012 | 125 | 1 | 40 | {'200':125} | 845 | 0/0 | clean |
| `f1-protobuf-pipeline-c-r2-1` | F1.select-1 | C | 2 | 25019 | 125 | 1 | 40 | {'200':125} | 845 | 0/0 | clean |
| `f1-protobuf-pipeline-f-r2-2` | F1.select-1 | F | 2 | 25023 | 125 | 1 | 40 | {'200':125} | 845 | 0/0 | clean |
| `l1-json-pipeline-c-r1-1` | L1.list-20 | C | 1 | 25024 | 125 | 40 | 15,620 | {'200':125} | 845 | 0/0 | clean |
| `l1-json-pipeline-f-r2-2` | L1.list-20 | F | 2 | 25031 | 125 | 40 | 15,620 | {'200':125} | 845 | 0/0 | clean |
| `b1-json-pipeline-c-r1-3` | B1.batch-20 | C | 1 | 25036 | 60 | 20 | 4,789 | {'200':60} | 1,866 | 0/0 | clean |
| `b1-json-pipeline-f-r2-2` | B1.batch-20 | F | 2 | 25043 | 60 | 20 | 4,789 | {'200':60} | 1,866 | 0/0 | clean |
| `h1-json-cursor-c-r2-1` | H1.content-20mb | C | 2 | 25053 | 20 | 8625 | 20,608,501 | {'200':20} | 1,322 | 0/0 | clean |
| `h1-json-cursor-f-r2-1` | H1.content-20mb | F | 2 | 25052 | 20 | 8625 | 20,608,501 | {'200':20} | 1,322 | 0/0 | clean |
| `x1l-json-pipeline-c-r1-1` | X1L.ladder | C | 1 | 25056 | 200 | 1 | 305 | {'200':200} | 1,211 | 0/0 | clean |
| `x1l-json-pipeline-f-r2-1` | X1L.ladder | F | 2 | 25058 | 200 | 1 | 305 | {'200':200} | 1,211 | 0/0 | clean |
| `w1-json-pipeline-c-r1-1` | W1.insert | C | 1 | 25060 | 20 | 0 | 242 | {'200':20} | 677 | 0/0 | clean |
| `w1-json-pipeline-f-r2-2` | W1.insert | F | 2 | 25067 | 20 | 0 | 242 | {'200':20} | 677 | 0/0 | clean |
| `x1s-json-pipeline-c-r2-2` | X1S.c8-sustained | C | 2 | 25078 | 3200 | — | — | {'200':3200} | 12,491 | 0/0 | clean |
| `x1s-json-pipeline-f-r1-1` | X1S.c8-sustained | F | 1 | 25069 | 3200 | — | — | {'200':3200} | 12,491 | 0/0 | clean |

每条抽检腿的 `leg.txt`/`meta.json`/`raw.jsonl`/`summary.json` 交叉一致：`samples_timed` 与
`summary.metadata.samples` 与 raw timed 行数相等；summary 的 p50/p95 与 raw 在 harness 自身的口径下
（median = 算术中位；p95 = nearest-rank `ceil`）逐位一致；`masked_bytes` 单值。X1L 的
`metadata.samples=50` 是“每级 50”，raw 200 = 4 级 × 50，属设计口径，不是不一致。

### 2.3 Gate 0 未重采 / 未变

**Command run:**
```
git diff --stat 3e1ce0ca..936a773c -- <rev12>/gate0        # 0
find <rev12>/legs/_gate0-* -newer <rev12>/freeze.json      # 0
lsof -nP -iTCP -sTCP:LISTEN | grep -E ':250[0-8][0-9]|:251[01][0-9]'  # none
```
**Output observed:** Gate 0 diff = 0；Gate 0 run 目录无新文件；无 25000–25083 / 25110–25119 监听。
**Result: PASS** — Gate 0-REAL 7 个继承文件与 rev10 逐字节相同（第 8 个 `INHERITANCE.json` 是 rev12
新增声明）；manifest sha `7830c33e…`、6 cases、mismatches=[] 与 freeze 一致。

### 2.4 Gate 0-X1 数值独立复算

从 `_gate0-x1-run1/2` 的 summary + raw 复算：`tp=1188.48 / 1198.85`、`repeat=0.0087`、
`slow_rate=0.1616 / 0.1609`、`gap=1.2`、`refill=1.5`、`calibration=8/0`、`concurrency=8`。
与 checker 的 `repeat=0.0087 (<=0.10), slow_rate 0.1616/0.1609 (<=0.35)` 一致。
**Result: PASS**。

---

## 3. 判决独立复算

复核者按 `criteria.json` 的冻结定义从 raw 独立实现：
`percentile_linear`（pos=(n-1)q）、10% trimmed mean（floor 截尾）、leg-cluster bootstrap
（2,000 次、seed 20261108、2.5/97.5）、Fisher 单侧、tail 4.0ms、soak E1/E2 的 first80/last80
与 E3 的 first/last 3 块、X1 的 `R=Σreq/Σwall`。

### 3.1 soak（16 条 X1S 腿）

| 轮 | C E1 | C E2 | C E3 | F E1 | F E2 | F E3 | R(F/C) | checker | 复核 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| r1 | 0.9971 | 1.0085 | 0.9267 | 1.0942 | 1.1277 | 1.0728 | 1.0820 | PASS | PASS |
| r2 | **0.8969** | 0.9641 | **0.8557** | 1.0714 | 1.0983 | 1.0448 | 1.1968 | FAIL | FAIL |

- round1 两臂 E1/E2/E3 都 ≥0.90，R≥0.90 → PASS。
- round2 C 臂 E1 0.8969 < 0.90、E3 0.8557 < 0.90 → FAIL；F 臂 1.04–1.13 全部通过。
- 合并由 round2 支配 → soak = FAIL。
- 规则依据：`revision_9.known_instrument_defects_disposition.R-7` 明确“checks 的 soak 门按**两臂**
  判定，而 criteria 文本写 F 臂；rev9 采用两臂（更严），并在 revision_9 显式记录该冲突与消解”。
  因此按冻结判据，C 臂衰减是有效的门禁输入，不是 checker 自增。
- 注意：C 臂 r2 的 E1 由单腿 `x1s-json-pipeline-c-r2-1`（E1=0.5378）主导；其余三腿
  0.9296/1.1052/1.2836。criteria 的 `noise_floor_disclosure` 自述在观测值附近单轮 E1<0.90 的
  概率约 33%–42%。所以这是一个**按冻结规则成立、但统计功效很弱**的 FAIL，不是候选回归
  （F 臂两轮都健康）。

### 3.2 non_inferiority_latency（16 条 B1 + F1/L1）

| 轮 | 场景 | tm10 | tm10 CI up | p50 | p75 | tail | 复核 |
|---|---|---:|---:|---:|---:|---|---|
| r1 | F1 json | 0.9162 | 1.0246 | — | — | — | PASS |
| r1 | F1 pb | 1.0016 | 1.0358 | — | — | — | PASS |
| r1 | L1 | 0.9357 | 1.0466 | — | — | — | PASS |
| r1 | **B1** | **1.2413** | 1.7107 | 1.0348 | **1.5241** | +6.67pp (p=0.0643) | **FAIL** |
| r2 | F1 json | 0.9098 | 1.0015 | — | — | — | PASS |
| r2 | F1 pb | 0.9966 | 1.0218 | — | — | — | PASS |
| r2 | L1 | 1.0766 | 1.1468 | — | — | — | PASS |
| r2 | **B1** | **1.1772** | 1.4287 | **1.1229** | **1.2688** | +5.00pp (p=0.1393) | **FAIL** |

- B1 阈值：tm10/p50/p75 ≤1.10；两轮 tm10 与 p75 都越界，r2 p50 也越界 → FAIL。
- 我的 B1 tm10 bootstrap CI：r1 `[0.9381, 1.7107]`、r2 `[1.0367, 1.4287]`。r1 下界 <1.10，
  说明统计上不排除“真实比值低于阈值”；但冻结规则以**点估计**判 FAIL，且 CI 上界 >1.20
  （NP-EFFICACY 侧）也使其不可能 PASS。按冻结规则 FAIL 成立。
- F1 json/pb 与 L1 两轮均 ≤1.10，与执行者自报一致。

### 3.3 其余四门

| 门 | 复核结果 | 关键数字 |
|---|---|---|
| concurrency_x1 | PASS | X1S r1 `R=1.0820 p95=0.9381 p50=0.9810 slow=0.9622 p=0.9166`；r2 `R=1.1968 p95=0.8916 p50=0.9334 slow=0.8892 p=1.0000`；R CI lo r1 0.9736 / r2 0.9727（≥0.80）；p50 ciUp 1.0764/1.0611（≤1.20）；p95 ciUp 1.0109/1.0355（≤1.35） |
| non_inferiority_h1 | PASS | r1 tm10 1.0109 ciUp 1.0289；r2 0.9893 ciUp 0.9977（≤1.10 / ≤1.25） |
| write_w1 | PASS | r1 platform 0.9661 ciUp 0.9977 total 0.9900；r2 platform 0.9801 ciUp 1.0479 total 1.0041（≤1.10/≤1.30/≤1.15） |
| retention | PASS | r1 A/C/F tm10 0.4061/0.3181/0.2914 → retained 1.3031；r2 0.4041/0.3148/0.2864 → 1.3180（≥0.90 且 F ≤ C+0.1(A-C)） |

六门汇总与 checker 完全一致：
`concurrency_x1=PASS non_inferiority_h1=PASS non_inferiority_latency=FAIL retention=PASS soak=FAIL write_w1=PASS`
→ `VERDICT: FAIL` / `MERGE_ALLOWED: false` / `EXIT_SEMANTICS: FAIL`。

### 3.4 排除 G5.7/G6.17 后是否仍 FAIL

**是。** 推理与证据：
1. `gate_mapping` 第 (1) 步：performance FAIL 或任一 G5 FAIL → FAIL。当前 performance 已经是
   FAIL（B1 + soak），所以即使 G5.7 被排除、G6.17 被排除，第 (1) 步仍由 performance 触发 FAIL。
2. 复核者用**只读 raw/soak** 的独立脚本重算，未读取 `payload_probe` 或 `LEDGER` 历史，得到与
   checker 相同的 B1 与 soak 数值；说明这两门的输入**不依赖** G5.7/G6.17 的任何产物。
3. 即使把 soak 按 criteria 正文的“F 臂”读法（与 R-7 相反）改判 PASS，**B1 单独**仍使
   `non_inferiority_latency` FAIL（r1 tm10 1.2413、p75 1.5241；r2 tm10 1.1772、p50 1.1229、
   p75 1.2688，均 >1.10）。因此真实性能 FAIL 足以独立支撑 FAIL 判决。
4. 反过来，若没有性能 FAIL，只剩下 G5.7/G6.17：G5.7 是 G5 → 仍 FAIL；G6.17 是 G6 →
   NOT_PROVEN(NP-VOID)。也就是说 G5.7 也会单独造成 FAIL，但它是仪器缺陷，不应作为
   “候选不合格”的理由。当前判决不依赖它。

---

## 4. 三项待裁决的独立判定

### 4.1 leg 53 执行中断（`h1-json-cursor-f-r2-1`，端口 25052）

**判据原文（`criteria.json`）：**
- `performance.void_conditions` = 9 条（session_moved / 429 或配额 / launcher-stop / fixture /
  响应字节 / 二进制 sha / 卷或端口复用 / 观测器 / worker environ）。
- `performance.void_conditions_v84` = V11（X1S 行数/块数）与 V12（LEDGER 行未及时进入 git、五戳不符、
  raw_sha256 不符）。
- `verdict_rules_addendum_v84.retest_rule_addendum`：**“r84 的 void 条件集合 =
  performance.void_conditions（R83 的 9 条，逐字不动）∪ performance.void_conditions_v84
  （V11、V12）”**。
- `retest_rule`：补跑只用于上述条件；同一槽位最多 2 次重跑（共 3 次尝试）。

**因此：闭集是 11 条，不是 9 条。** 执行者报告与 `INTERRUPTION-leg53.json` 都写“9 条”，
是不准确的（但外部 kill 也确实不在 11 条中的任何一条）。

**事实核验：**
- `rev12-run/interrupted/INTERRUPTION-leg53.json` 存在；`leg-dir-empty-h1-json-cursor-f-r2-1-20261109T180214Z/`
  为**空目录**（0 文件）；`runs-interrupted/perf-h1-json-cursor-f-r2-1-20261109T180214Z/` 为 **99 MB**。
- 中断栈的 `launcher-stop.json`：复核者用 `keys/owned-proof.key` 独立重算 HMAC →
  `outcome=clean`、`reason=terminal_proof_written`、`unresolved_operations=false`、
  platform/worker-a/worker-b/authority 退出码全 0。
- 中断栈的实际启动时间：`launch.json`/logs mtime `17:59:42Z`；干净停止写入 `launcher-stop.json`
  mtime `18:02:03Z`。`INTERRUPTION-leg53.json` 写 `started_utc=17:59:00Z` 与
  `interrupted_utc=18:01:00+08:00`（=`18:01:00Z`），与文件系统证据分别差约 42 s / 63 s。
- 中断栈的审计事件：**368 个 `query` + 1 个 `open` + 12 条 bootstrap/管理事件；没有任何
  `cursor_start` / `cursor_fetch`**。因此它停在 fixture 校验/准备阶段，**没有产生 H1 计时样本**。
- 同槽位终局腿：LEDGER 行唯一（`h1-json-cursor-f-r2-1`），`rerun_index=0`、`void_attempts=[]`，
  LEDGER 时间窗 18:02:23–18:02:52Z；无对应 `r84-void:` 提交；`r84-void:` 总数 0；
  `sum(rerun_index)=0`。

**技术判定：**
- 外部 kill 不属于 11 条 void 条件；按封闭集合，**不能**把它记成 VOID，也不能凭空发明
  `void_reason`。执行者没有这样做，是正确的。
- 但 `retest_rule` 也只授权 void 条件重跑；**外部 kill 不在授权集合内**，所以“同槽位重跑”在
  严格文本上是一个**未定义/未授权的情形**，不是“合法 void 重跑”。
- 证据支持“该尝试不是一次测量”：leg 目录为空、无 raw、审计无 cursor 计时样本、栈干净停止。
  因此不存在“丢弃坏结果”的选择偏差。
- **结论：可接受，但属判据缺口。** 建议协调者在纪元记录中显式裁定“预测量中断（无任何计时样本、
  栈干净停止）不计为槽位尝试，也不消耗重跑预算”，并在 rev13 把它写成显式条款（例如
  V13：pre-measurement interruption）。在该裁定之前，leg 53 的终局证据本身有效，H1 门不受影响。

### 4.2 G5.7 FAIL（producer `payload_probe` 未掩码 protobuf field 8/4）

**判据原文（`criteria.json.performance.byte_invariant.protobuf`）：**
- `algorithm`: “wire 级 walker：按 tag/length 遍历 StmtResult，只改下列字段的**值字节**”。
- `masked_fields`: `field 8 = query_duration_ms (fixed64) → 8×0x00`；
  `field 4 = last_insert_rowid (varint) → 同字节长度 varint 0`。
- `gate_rule`: “同一 (scenario, protocol) 的全部 timed 样本的 `response_masked_sha256` 必须等于
  唯一参考值” + “`payload_probe.byte_identity.consistent` 必须为 true 且 comparisons>=2；
  false ⇒ FAIL”。

**producer 实现（`rev12/legs/scripts/legrun.py` `payload_probe`）：**
```
if protocol == "protobuf-pipeline":
    mask = {"excluded": [], "covers": ["status", "body_len_prefix", "response_body"]}
...
if protocol == "protobuf-pipeline":
    masked = len(body).to_bytes(8, "big") + body
```
即 protobuf 分支**不解析 wire、不掩码 field 8/4**，只对整条 body 做哈希。3 个样本的
`query_duration_ms`（fixed64）不同 → 3 个不同 sha。

**实测：**
- 12 条 protobuf 腿的 `payload_probe` 全部 `consistent=false`、`comparisons=3`、
  `distinct_masked=3`、`mask.excluded=[]`、`bytes=[40]`。
- 12 条 protobuf 腿的 **1,500 个 timed 样本** 的 `raw.jsonl.response_masked_sha256` 全部等于
  `33ad433a764767676c0aab9754a0250b1c2d0cf96224cd3275d0c4097a38837f`，`response_masked_bytes`
  全部 = 40；`mask_spec_id` 全部 = `r84-v9-mask-1`；span 键全部 = `field-8-fixed64`，
  `span_count == len(span_keys) == 1`。
- 非 protobuf 腿的 `payload_probe.consistent` 全部 true，`excluded` 均包含
  `query_duration_ms/baton/last_insert_rowid`。

**技术判定：producer 缺陷，不是判据歧义，也不是候选真实不满足。**
- 数据层（criteria 真正要求的不变量）成立；失败只在 producer 的附加探针。
- 冻结的 `gate_rule` 又明确要求该探针为 true，所以 checker 判 FAIL 是“按冻结仪器正确执行”，
  但该 FAIL 的根因是 producer 的实现违反了自己的 mask 规格。
- 修复点在 `legs/scripts/legrun.py`（MANIFEST 覆盖）→ **`FIX_REQUIRES_REFREEZE: yes`**；
  最小修复是 protobuf 分支实现 wire 级 field 8/4 掩码，并对 12 条 protobuf 腿重采
  `payload_probe`（或重跑这 12 腿）。
- 该 FAIL 不影响 §3 的两门性能 FAIL；它单独会触发 G5 硬 FAIL，所以不能把整轮判 PASS。

### 4.3 G6.17 FAIL（checker `split_epoch_commits` 只用 `criteria_sha16` 作纪元键）

**checker 实现（`rev12/checks/check.py:4155-4185`）：**
```
want_criteria, want_freeze = epoch_identity(src)
for commit in commits:
    criteria, freeze = commit_stamps(commit["body"])
    if criteria == want_criteria:
        this.append(commit)
```
docstring 自述：“a commit whose `criteria_sha16` equals the live criteria.json prefix belongs to
this epoch, whatever its `freeze=` says (revision 11 and revision 12 share the same criteria bytes
by invariant I1, so the criteria stamp alone is the epoch key...)”。

**实测 first-parent 链（215 条 `r84-leg:`）：**

| 纪元 | 条数 | criteria_sha16 | freeze | 该提交是否含 `rev12/legs/LEDGER.jsonl` |
|---|---:|---|---|---|
| rev12 | 84 | f0fa8cf8f7cf3fa1 | 068b66e20100 | 是 |
| rev11 | 84 | f0fa8cf8f7cf3fa1 | 7f27eb95943e | **否** |
| rev9 | 12 | b0ba48200f155296 | bda9d3968d2d | 否 |
| rev8 | 35 | a31caaac7ae7f9c0 | 0de49d9aa7ff | 否 |

（执行者报告把 rev9/rev8 的条数写反了：报告写“rev9 的 35 条与 rev8 的 12 条”，实际是
rev8=35、rev9=12。rev9 的 criteria `b0ba4820…` 正是 `revision_10.supersedes.criteria_sha256`。）

**G6.17 断言（`check.py:4635-4716`）：** 用 `git log --first-parent --reverse`，按 epoch 过滤后
第 k 个 `r84-leg:` 提交的 blob 必须 == 最终 LEDGER 前 k 行且行数 == k。由于过滤后前 84 条是
rev11，`git show <rev11-sha>:<rev12>/legs/LEDGER.jsonl` 不存在 → `LEDGER absent at that commit`
（报 3 条示例：`7be6a78d`、`18745892`、`c9f7396f`）；后 84 条 rev12 的行号变成 85..168 →
行数不符；且 `len(lines)=84 != len(leg_commits)=168`。

**为什么 G6.10 没跟着失败：** G6.10 用的是 `git log --all`（默认 newest-first）+ `setdefault`，
rev12 的提交先出现，所以每腿映射到 rev12 的提交；G6.17 用 `--first-parent --reverse`（oldest-first），
rev11 先出现。两者共用同一个有缺陷的 epoch 过滤器，只是一个侥幸正确、一个暴露。

**check.py / gate_mapping 未被改动：**
```
git rev-parse 3e1ce0ca:<rev12>/checks/check.py   → 0b93772aa3e37b41cb48326dc25128979ce68bd4
git rev-parse 936a773c:<rev12>/checks/check.py   → 0b93772aa3e37b41cb48326dc25128979ce68bd4
git diff --name-only 3e1ce0ca..936a773c -- <rev12>/checks → 0
```
**技术判定：checker 设计缺陷成立。** 修复只需把 epoch 键改为
`freeze=`（当提交带 freeze 时优先用它；rev11 `7f27eb95` vs rev12 `068b66e2` 可唯一区分），
或 `(criteria, freeze)` 联合键。`check.py` 是冻结件 → **`FIX_REQUIRES_REFREEZE: yes`**。
注意：checker 的 docstring 把 criteria-only 键说成“§4.1 row 17 预注册的读法”；设计文档 §D4
（`design/r84-rev12-instrument-fix-design.md:587-609`）也确实只写了 `criteria_sha16`。所以这不是
实现偏离设计，而是**设计本身没有覆盖“同一 criteria 的前一纪元仍在 first-parent 链上”**。
修复后不需要重跑 84 腿来验证 G6.17 的 LEDGER 前缀逻辑（现有 LEDGER 本身的 84/84 前缀重放已经
由复核者独立验证通过，0 violations）；但若重新冻结，腿上的五戳会指向旧 freeze，按 G6.16 的规则
可能需要重跑全部腿——这是修订策略问题，不是本纪元证据的问题。

### 4.4 三项判定对 verdict 的影响

- leg 53：不影响 H1 门（终局腿有效，H1 PASS）；不改变 verdict。
- G5.7：单独会触发 G5 硬 FAIL；排除后 verdict 仍 FAIL（performance）。
- G6.17：单独只会给 NOT_PROVEN(NP-VOID)；排除后 verdict 仍 FAIL（performance）。
- 三项都不构成“放宽”；两项仪器缺陷的修复都需要 refreeze。

---

## 5. 无放宽扫描

**Command run:**
```
git diff 3e1ce0ca..936a773c -- <rev12>/criteria.json <rev12>/thresholds.json \
  <rev12>/legs/plan.txt <rev12>/checks/ <rev12>/protocol.md <rev12>/deviations.md \
  <rev12>/README.md <rev12>/dry-run/ <rev12>/legs/scripts/ | wc -c
git diff --stat 3e1ce0ca..936a773c -- <rev12>/gate0 | wc -l
# criteria/threshold/plan/check.py 的 sha（见 1.6）
# 扫描 FAIL→PASS / accepted / 报告项
```
**Output observed:**
```
frozen-path diff: 0 bytes
gate0 diff: 0
criteria/thresholds/plan/check.py: 与冻结值逐字节相同
checker-stdout: 仅 G5.7 与 G6.17 两条 data FAIL；69 条 static 全 PASS；37 条 data 中 35 PASS
campaign-report: 无“把 FAIL 记为 PASS / NOT_PROVEN accepted / 槽位耗尽 PASS”的句子
```
**Result: `RELAXATIONS_FOUND: none`。** 两点说明：
- `revision_9.R-7` 的“soak 两臂”是**收紧**（比 criteria 正文的 F 臂更严），不是放宽。
- rev12 的 `_mask_occurrence_problems` 增加了 `response_cursor_rows`/H1 场景前缀识别 cursor，
  是**收紧**（更多样本受 cursor span 约束），但它与 `gate0/real-bodies/INHERITANCE.json` 的
  “cursor span untouched / parser unchanged”措辞不一致（见 §6 第 8 条）；不是放宽。

---

## 6. 执行者报告与实测的差异清单

| # | 位置 | 执行者/报告表述 | 实测 | 严重度 |
|---|---|---|---|---|
| 1 | `campaign-report.md`、`INTERRUPTION-leg53.json` | “判据的 **9 条** void_conditions 是闭集” | 闭集是 **11 条** = 9 base ∪ V11/V12（`retest_rule_addendum` 明文）；外部 kill 仍不在其中 | 低（措辞；结论不变） |
| 2 | `campaign-report.md` G6.17 段 | “rev9 的 **35** 条与 rev8 的 **12** 条因 criteria 不同被正确排除” | rev8=**35**（a31caaac）、rev9=**12**（b0ba4820）；数量写反 | 低（事实性） |
| 3 | 用户/执行者摘要 | “0 重跑” | `rerun_index` 与 `r84-void:` 均为 0，但 leg 53 有一次外部中断后的同槽位重跑；报告正文已披露“重跑成功” | 低（术语；应写“0 void 重跑”） |
| 4 | `INTERRUPTION-leg53.json` | `started_utc=17:59:00Z`、`interrupted_utc=18:01:00Z` | 文件系统：launch.json/logs `17:59:42Z`、launcher-stop `18:02:03Z`；分别差 ~42s / ~63s | 中低（证据记录时间不准；不影响终局腿窗口） |
| 5 | 用户摘要 | “48 条历史 `??` 全在 rev9/legs 与 campaign 新增证据” | 35 条在包根 `legs/`（rev8）、13 条在 `rev9/legs`；全部早于冻结约 9.6h；**没有** campaign 新增未跟踪证据 | 低（分类错误） |
| 6 | `rev12-run/campaign/live.log` 首行 | 未在报告中提及 | 第一次 leg 1 preflight 失败：`run_dir_exists=true`（rev11 的 run 目录）；随后 `archive-receipt.json` 把 84 个 rev11 run 目录移走（116 MB 级），leg 1 以三 false preflight 重跑成功 | 低（guard 生效；未披露） |
| 7 | checker `UNIMPL U-1/U-2` | U-1 说“本证据目录没有 protocol.md/gate0.md/adversarial.md/freeze.txt”；U-2 说 `merged_criteria.canonical_sha256=946d5e31…` | 这些文件都存在；freeze.json 没有 `canonical_sha256` 键，也没有 `946d5e31` 值 | 低（checker 的 disclosure 文本过期；不影响判决） |
| 8 | `gate0/real-bodies/INHERITANCE.json` | “rev12 does not change the parsing path (mask / entry accounting / **cursor span** are untouched)” | `_mask_occurrence_problems` 在 rev12 增加了 `response_cursor_rows`/H1 场景识别（收紧）；函数实现已变 | 低（披露不一致；方向是收紧） |
| 9 | `campaign-report.md` soak 段 | “soak = FAIL（真实性能判决）” | 按 R-7 的门确实 FAIL，但失败的是 **C（基线）臂**，F 臂健康；criteria 自述该门单轮假 FAIL 概率 33%–42% | 低（归因应写“基线臂衰减，不是候选回归”） |
| 10 | `checker.json.performance.evidence` | 末尾追加 “G5 safety invariant broken (-> FAIL): G5.7” | performance 的 FAIL 由 B1 + soak 独立决定；G5.7 是附加 note，不是 performance 的输入 | 低（展示层混淆） |
| 11 | `freeze.json.checker.rev12_changes` | 5 条 instrument-only 变更 | 未列出 `split_epoch_commits` 的 D4 作用域变更（设计文档 §D4 有写，freeze 声明漏列） | 低（披露缺口） |
| 12 | `campaign-report.md` G5.7 段 | “判据真正要求的字段是 `raw.jsonl.response_masked_sha256`” | criteria 还要求 span 计数、`mask_spec_id`、payload probe 三态；这些项也全部 PASS | 低（表述不完整） |

除此之外，以下执行者自报与实测**一致**：
84/84 腿 OK、0 `r84-void:`、LEDGER 84 行/31,436 B/`d283172f…`、`r84-campaign:`=`dfa2d684…`、
`VERDICT: FAIL`/`MERGE_ALLOWED: false`、六门取值、审计链 84/84 / 277,588 条、
seats/permits 84/84 归零、0 × 429/5xx/outcome_unknown/audit_unavailable、`rev12` tracked 689/脏 0、
pycache 0。

---

## 7. 卫生与环境

| 检查 | 结果 |
|---|---|
| 复核全程 `PYTHONDONTWRITEBYTECODE=1 python3 -B`（或 `python3 -B`） | 是；`rev12` 下 `__pycache__`/`.pyc` 结束时仍 0 |
| 未启动新栈、未绑定 25000–25083 / 25110–25119 | `lsof` 监听数 0；未运行 dev.py / docker |
| 未 push | 无 upstream；无远端分支包含 HEAD |
| `peri-r71-diag` 容器 | `docker ps`：Up 4 days（2026-11-05 创建），未触碰 |
| PID 10309 | `ps -p 10309`：STARTED 2026-11-08 14:06:42，`/private/tmp/r81v2/target-cand/release/peri-loom-v1`，未触碰 |
| 未读 `/private/tmp/peri-r75/` | 复核者没有对该路径执行任何命令（未 read/grep/copy） |
| 未修改/删除/移动任何既有证据 | `rev12` dirty=0；`rev12-run` tracked 22/22、dirty 0；48 条未跟踪文件的 mtime/内容未变 |
| scratch 写入 | 仅 `/private/tmp/r84-rev12-campaign-verify/`（`audit.py`、`audit-result.json`、本报告） |

---

## 8. 未闭合项 / UNVERIFIED

1. **rule_6 双实现对 campaign 数据未执行**：`checks/second_impl.py` 在 campaign 中没有对 4 阶段判决
   做对拍（checker 的 `--crosscheck` 是 pre-freeze dry-run/self-test 入口；`second_impl` 实现的是统计
   原语 + mask/entry 解析，不是完整 4 阶段）。影响被复核者的独立复算抵消（§3 的数字与 checker
   一致），但这是冻结判据的一处**未执行项**。
2. **U-1/U-2 未实现**：checker 的 `UNIMPLEMENTED` 列表把 rule_7 anchor immutability 与
   `merged_criteria.canonical_sha256` 登记为未实现。复核者独立闭合了 U-1（5 个内容文件在
   freeze commit `068b66e2` 与 HEAD 逐字节相同，sha 与 freeze.txt 一致）；U-2 的
   `canonical_sha256` 在 freeze.json 中不存在，属 checker 文本过期。
3. **Gate 0-REAL 未重跑**：按判据只复核继承件；复核者验证了 7 个文件与 rev10 逐字节相同、
   manifest `7830c33e…`/6 cases/mismatches=[]，但没有把 6 个真实 body 重新喂给解析器。
4. **真实掉电 / 机器崩溃**：不在本 campaign 范围（R37 已登记）；本轮无新证据。
5. **soak 的统计功效**：C 臂 r2 E1 由单腿 0.5378 主导；criteria 自述单轮假 FAIL 33%–42%。
   按冻结规则 FAIL 成立，但不应把它解读为“系统整体衰减的强证据”。
6. **B1 的统计强度**：r1 tm10 CI 下界 0.938 < 1.10；按点估计规则 FAIL 成立，但“真实比值 >1.10”
   并不具有 95% 置信度。
7. **leg53 的预测量中断**：判据没有显式条款；需要协调者裁定 / rev13 补充。复核者已确认无计时
   样本被丢弃，但不能替代协调者的正式裁定。
8. **`rev12-run/preflight` 的第一次 leg 1 preflight 失败**：guard 生效、随后归档 rev11 run 目录并
   重跑；报告未单列。不影响 leg 1 证据（其 preflight 三 false）。
9. **`camapign-report.md` 的 soak 归因**：应明确“C 臂（当前 main 行为）衰减，不是候选 F 臂回归”。

---

## Files changed

- 新增（仅此一个仓库文件）：`docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/round-r84-rev12-campaign-verify-report.md`
- scratch（不在仓库）：`/private/tmp/r84-rev12-campaign-verify/report.md`、
  `/private/tmp/r84-rev12-campaign-verify/audit.py`、`/private/tmp/r84-rev12-campaign-verify/audit-result.json`
- 未修改、未删除任何既有证据；`rev12/**` 与 `rev12-run/**` 字节未变。

## Key files

- `docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/criteria.json`
  （f0fa8cf8…；`void_conditions` 9 + `void_conditions_v84` 2；`byte_invariant.protobuf`；
  `statistics_v84`；`revision_9.R-7`）
- `.../rev12/checks/check.py`（ed2c1aeb…；`split_epoch_commits` :4155、`g6_ledger_and_git` :4635、
  `gate_mapping` :6084、`soak_round_verdict` :5451）
- `.../rev12/legs/scripts/legrun.py`（`payload_probe` :127；protobuf 分支 `excluded=[]`）
- `.../rev12/legs/LEDGER.jsonl`（84 行；d283172f…）
- `.../rev12/legs/plan.txt`（84 腿 / 25000–25083）
- `.../rev12/freeze.json` / `freeze.txt` / `MANIFEST.sha256`（身份与 73 行清单）
- `.../rev12-run/campaign/checker.json`、`checker-stdout.txt`、`campaign-report.md`、`leg-verify.csv`
- `.../rev12-run/interrupted/INTERRUPTION-leg53.json`
- `.../rev12-run/preflight/archive-receipt.json`、`baseline-identity.json`
- 复核者复算：`/private/tmp/r84-rev12-campaign-verify/audit.py`、`audit-result.json`

---

## 最终回传

```
CAMPAIGN_EVIDENCE: VALID
VERDICT_OBTAINABLE: yes
EPOCH_DECISION: close-with-FAIL
RELAXATIONS_FOUND: none
FIX_REQUIRES_REFREEZE: yes   (G5.7 producer; G6.17 checker)
```

**EPOCH_DECISION 依据：** 真实性能 FAIL 足以独立支撑 FAIL —— B1 的 `tm10/p75`（两轮）与
`p50`（r2）越过冻结阈值 1.10，soak 的 round2 C 臂 `E1=0.8969 / E3=0.8557` 越过 0.90（R-7 两臂口径）。
把 G5.7/G6.17 排除后，`gate_mapping` 第 (1) 步仍由 performance FAIL 触发 FAIL；即使把 soak 按
F 臂正文改判 PASS，B1 单独仍使 `non_inferiority_latency` FAIL。因此：
- **不建议**“因仪器缺陷终止且无判决”：那会把一个由真实数据独立支撑的 FAIL 降级为无判决，
  违反“验证者的 FAIL 不得被推翻”。
- **不建议**“先修复再重新冻结再测”作为本纪元的替代：修复是正确的后续工作，但重跑 84 腿不会改变
  B1 与 soak 的判决；应把本纪元以 FAIL 收束，并在 rev13 修 G5.7/G6.17、补 leg53 的中断条款。
- 建议在纪元记录中明确：FAIL 的 verdict 归因 = `non_inferiority_latency` + `soak`；
  G5.7/G6.17 为仪器缺陷（producer / checker），不作为候选不合格的理由；
  leg53 为预测量中断（无计时样本、干净停止），由协调者裁定是否 ratify 为“不计槽位尝试”。
