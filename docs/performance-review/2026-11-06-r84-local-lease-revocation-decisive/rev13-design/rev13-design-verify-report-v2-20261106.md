# r84 rev13 判据设计 v2 —— 第二独立核验报告

```
DESIGN_VERDICT: FAIL
BLOCKERS: 3
ITEMS: 9
RELAXATIONS_FOUND: 1（m 60→480，v2 已披露且由 R13-5/R13-7 授权；未发现隐藏放宽）
READY_TO_IMPLEMENT: no
```

一句话：v2 对 B-1/B-2/B-4/B-5 的闭合成立（逐条复算通过），对 R13-1…R13-6 与 R13-8…R13-10 的落实也成立；
但 **B-3 的"消费点全清单"漏掉 Gate 0-B1 的 producer（`gate0_b1.py` 硬编码 3 块/60 样本）**、
**R13-7 要求的三处双向披露只落实了一处**、**PMI 的 P1 与 P4 自相矛盾（P1 要求槽位为空，
P4 却读"终局 meta.json"）**。三处都需要改设计后才能实现；均不产生"判决放宽"，其中两处会让冻结被阻塞。

---

## 0. 核验边界、身份与只读声明

### Check: 环境与起止身份
**Command run:**
```
cd /private/tmp/r84-construction/wt && pwd && git rev-parse HEAD && git rev-parse --abbrev-ref HEAD && git status --porcelain | wc -l
```
**Output observed:**
```
/private/tmp/r84-construction/wt
7c5859ffcdefdc1db08ae816699186f0725eb017
round/r84-construction
      48
```
**Result: PASS**（与任务给定 HEAD/分支/48 一致；核验结束时再测一次，见 §7 E）

### Check: 输入件 sha256 / 行数 / 字节数
**Command run:**
```
cd .../2026-11-06-r84-local-lease-revocation-decisive && wc -lc rev13-design/*.md round-r84-rev13-ruling*.md \
  rev12/criteria.json rev12/thresholds.json rev12/checks/check.py rev12/checks/second_impl.py \
  rev12/legs/plan.txt rev12/MANIFEST.sha256 rev12/legs/LEDGER.jsonl \
  rev12/legs/scripts/harness/issue28/{hrana.py,runner.py}
shasum -a 256 <same>
```
**Output observed:**
```
      69    5167 round-r84-rev13-ruling.md
      52    4561 round-r84-rev13-ruling-d1-d5.md
    1694  116073 rev13-design/rev13-criteria-amendments-design-v1.md
    1805  142964 rev13-design/rev13-criteria-amendments-design-v2.md
     614   53235 rev13-design/rev13-design-verify-report-20261106.md
    7357  432839 rev12/criteria.json
     726   26162 rev12/thresholds.json
    9021  470060 rev12/checks/check.py
     482   17846 rev12/checks/second_impl.py
      86    3663 rev12/legs/plan.txt
      81    8281 rev12/MANIFEST.sha256
      84   31436 rev12/legs/LEDGER.jsonl
    1141   43755 rev12/legs/scripts/harness/issue28/hrana.py
     891   41741 rev12/legs/scripts/harness/issue28/runner.py

8dfeac6c…5cc307f4  rev13-design/rev13-criteria-amendments-design-v1.md
84941532…cbd651d  rev13-design/rev13-criteria-amendments-design-v2.md
ed094c61…048d257  rev13-design/rev13-design-verify-report-20261106.md
4726b63d…66dc511  round-r84-rev13-ruling-d1-d5.md
2eff0acf…4b3fb    round-r84-rev13-ruling.md
f0fa8cf8…f8a56ff  rev12/criteria.json
bf17e9a5…df7655e  rev12/thresholds.json
ed2c1aeb…09c8fa  rev12/checks/check.py
591ff644…5d74e76f rev12/checks/second_impl.py
d8f35529…0acd82b1 rev12/legs/plan.txt
4ef25255…c9da72dc8 rev12/MANIFEST.sha256
d283172f…0f43e0b2 rev12/legs/LEDGER.jsonl
38a87200…f4f4cc2d rev12/legs/scripts/harness/issue28/hrana.py
20ae53c5…080c5dc rev12/legs/scripts/harness/issue28/runner.py
```
**Result: PASS**（全部与任务给定值一致；`rev12/`、`rev12-run/` 在核验前后均未变，见 §7 E）

> 只读卫生：全部 python 用 `PYTHONDONTWRITEBYTECODE=1 python3 -B`；cwd 恒在
> `.../2026-11-06-r84-local-lease-revocation-decisive`（**不在** `rev12/` 内），未执行任何
> `plan.py`、未跑 campaign/判据包、未启动栈、未做 git 写操作。核验后 `rev12/`+`rev12-run/` 下
> `__pycache__`/`*.pyc` 计数 0，`git status --porcelain | wc -l` 仍为 48。

---

## 1. 判决与计数依据

| 计数 | 值 | 依据 |
|---|---:|---|
| BLOCKERS | 3 | BLK-1（R13-7 三处披露缺二）、BLK-2（B-3 消费点漏 `gate0_b1.py`）、BLK-3（PMI P1⊥P4） |
| ITEMS | 9 | §6 表；均不阻断判决方向，其中 3 条是事实/表述错误、3 条是内部不一致、3 条是实现前提 |
| RELAXATIONS_FOUND | 1 | `m 60→480`（§4 第 1 行）：v2 自披露、R13-5/R13-7 授权；**未发现**未披露的放宽 |
| READY_TO_IMPLEMENT | no | BLK-1/BLK-2/BLK-3 任一未改都会在冻结期红（fail-closed），但会阻塞实现 |

v1 核验报告的 `FAIL / 5 / 18 / 2 / no` 与 v2 的自述（"5 条全部闭合""零新增放宽"）均只作待核验主张；
本报告不引用二者的结论，只引用可从落盘文件与代码复算的事实。

---

## 2. A. 五条 BLOCKER 是否闭合

### Check: B-1（`NP-FRAME` 无法在 A1 约束下注册）
**Command run:**
```
python3 -B -c "b=open('rev12/criteria.json','rb').read(); print(len(b), hashlib.sha256(b[:424455]).hexdigest(), b[424455:424456]); print(b.find(b'\"reason_priority\"'), b.find(b'\"gate_reason_closure\"'))"
sed -n '2784,2800p;5744,5760p' rev12/checks/check.py
sed -n '495,515p;1120,1145p' rev12/legs/scripts/aggregate.py
grep -o 'NP-[A-Z][A-Z-]*' rev13-design/rev13-criteria-amendments-design-v2.md | sort | uniq -c
python3 -B -c "import json; c=json.load(open('rev12/criteria.json')); print(c['performance']['statistics_v84']['reason_priority'])"
```
**Output observed:**
```
432839 cf1eb46ad4cffa8b0e5058940bc79e62e7d8269a0542c53684adf304218d81e b','
141454 141857
check.py:2788  derived = {g: [x for x in priority if x in set(v)] for g, v in closure.items()}
check.py:2791-2794 ok_closure = (...); if ok_closure and priority == list(NP_IDS):  → G4.3 PASS 否则 FAIL
check.py:5746-5755 outside = [r for r in g["reasons"] if r not in closure]; if outside: raise CheckerError(...)
aggregate.py:505-509  return sorted(set(reasons), key=priority.index)[0]
aggregate.py:1130-1140 def _np_gate(reason): ... per_round = {rnd: ("NOT_PROVEN", ["NP-INSTRUMENT"], reason) ...}
NP- tokens in v2: 29 NP-FRAME / 18 NP-INSTRUMENT / 2 NP-BYTE / 1 NP-REPORTING / 1 NP-EFFICACY
reason_priority = ['NP-REPORTING','NP-VOID','NP-PLATFORM','NP-BYTE','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-EFFICACY']  (8)
```
**Result: PASS**
- v2 §2.1.2 F13-1 明文："rev13 **不得**新增任何 `NP-*` 原因码；`reason_priority`、`gate_reason_closure`、
  各门 `not_proven_reasons` 的成员集与顺序逐字不变（8 个 id）"；§2.1.5 要求 `criteria.json` 零改动；
  `aggregate.py` 零改动。
- v2 全文的 `NP-FRAME` 出现全部是"删除它"的上下文（29 次），没有一处把它注册进词表；
  `NP-INSTRUMENT`/`NP-BYTE`/`NP-REPORTING`/`NP-EFFICACY` 都是 rev12 既有 token（我复算 `NP_IDS` = 8，
  与 criteria 的 `reason_priority` 逐项相等）。
- v2 的"为什么不会重犯"三点与代码一致：G4.3 的 `priority == list(NP_IDS)`、
  `derived == closure`、`5746-5756` 的闭包外 `CheckerError`、`aggregate.py:506/1134` 的第二实现
  全都不需要新 reason，`frame` 不进 `meta.json`（producer 零改动），因此不会被 `5746` 抓到。
- 附：v2 §2.1.3 的 T-B1b 用"新增字节里的 `NP-` 词元集合与 rev12 相等"而不是"零命中"，
  与 `revision_11` 必须写 `NP-INSTRUMENT`（PMI）的实际需求兼容（集合相等仍成立）。

### Check: B-2（期望 span 表必须覆盖 84 腿；H1 不能按 duration 写）
**Command run:**
```
python3 -B -c "遍历 rev12/legs/*/meta.json 与 raw.jsonl(phase=timed)：按 (scenario,protocol) 汇总
(response_masked_bytes, span_count, span_keys, mask_spec_id) 的唯一值与行数；同时统计
H1 的 (response_step_count, span_count, span_keys, rows)"
ls rev12/legs | grep -c '^x1l-\|^x1s-'
```
**Output observed:**
```
B1.batch-20|json-pipeline        legs=16 rows=960  raw tuple: bytes=4789   spans=20 keys=20×query_duration_ms
F1.select-1|json-pipeline        legs=12 rows=1500 raw tuple: bytes=305    spans=1  keys=query_duration_ms
F1.select-1|protobuf-pipeline    legs=12 rows=1500 raw tuple: bytes=40     spans=1  keys=field-8-fixed64
H1.content-20mb|json-cursor      legs=8  rows=160  raw tuple: bytes=20608501 spans=1 keys=baton
L1.list-20|json-pipeline         legs=8  rows=1000 raw tuple: bytes=15620  spans=1  keys=query_duration_ms
W1.insert|json-pipeline          legs=8  rows=160  raw tuple: bytes=242    spans=2  keys=last_insert_rowid+query_duration_ms
X1L.ladder|json-pipeline         legs=4  rows=800  raw tuple: bytes=305    spans=1  keys=query_duration_ms
X1S.c8-sustained|json-pipeline   legs=16 rows=0    （无 timed raw 行）
H1 shapes (step_count, span_count, span_keys, rows): {(1, 1, ('baton',), 8625): 160}
request/execute entries: B1 (21,20) / F1j (2,1) / F1pb (2,1) / L1 (2,1) / W1 (2,1) / X1L (2,1) / H1 (None,None,step=1)
legs with probe samples != 3: []
```
**Result: PASS**
- 八项表的每一行都与 rev12 实测形状逐条一致（表格 `span_count`/`span_keys`/`request_entries`/
  `response_execute_entries` 全部对上；`masked_bytes` 也对上）。X1S 无 timed raw 行属实，
  v2 用 `anchor_key → F1.select-1|json-pipeline` 处置（其 probe 掩码 sha 与 F1j raw 参考 sha
  **逐字节相同**，见 §3 D-4）。
- H1 = **0 个 duration + 1 个 baton** 属实：8 腿 × 20 样本 = 160/160 `(step=1, spans=1, baton, rows=8625)`。
- `check.py:3425-3432` 的 rev10 注释与实现（`n_dur != 0` 即红）我逐行读过，与 v2 引述一致。
- 冲突 5 登记在 `revision_11.conflicts[4]`、`deviations.md`、报告首页三处（§2.2.2、§8 F-5、
  P13-6′⑤），符合 R13-9 的要求。
- 条件：X1S 行的"实际形状"只能由 probe 字节同一性推出（raw 无 masked 字段），**不能**从 raw 复算；
  这不构成与表格冲突，但"84/84 span_ok"是设计期投影而不是可在 rev12 产物上回放的结果（见 ITEM-1）。

### Check: B-3（`m 60→480` 的前缀兼容实现）
**Command run:**
```
grep -n 'schedule.get("blocks")\|b1_samples_per_leg\|timed_samples_per_leg\|block_samples\|"blocks"' rev12/checks/check.py
sed -n '1337,1352p;1631,1648p;1670,1682p;5083,5090p;5189,5215p;8283,8295p;8477,8484p;6360,6365p;6465,6472p' rev12/checks/check.py
sed -n '44,74p;535,562p' rev12/legs/scripts/legrun.py
sed -n '20,36p' rev12/legs/scripts/check_invariants.py
sed -n '1,70p' rev12/legs/scripts/gate0_b1.py
grep -rn 'BLOCKS\s*=\|SAMPLES\s*=' rev12/legs/scripts/*.py
```
**Output observed:**
```
check.py:1340-1342   want_blocks = int(schedule.get("blocks")) ; len(observed) != want_blocks - 1 ; timed_seconds >= (want_blocks-1)*want_pause
check.py:1636        rule_b1["timed_samples_per_leg"] == 60 and samples_b1 == 60
check.py:1670-1675   want_timed = src.derived["timed_samples_per_leg"] ; 与 sc["timed_samples_per_leg"] 比
check.py:5085-5086   want_n = src.derived["timed_samples_per_leg"][leg.key]["value"] ; len(leg.timed_samples()) != want_n
check.py:5190-5215   blocks_want = schedule.get("blocks") ; want_count = blocks_want-1 ; after_sample == index*samples_want
check.py:8283-8295   由 schedule 构造 good_pacing（默认 3/20）
check.py:8477-8484   fixture: "pacing": {"blocks": 3, "block_samples": 20, ...}
check.py:6362-6363   thr["b1_samples_per_leg"] == rb["timed_samples_per_leg"]（60==60）
check.py:6469        ("b1_samples_per_leg", "G2.3", lambda t: _b1_plan_ok(src, t), 61, "PASS", "FAIL")
legrun.py:49-58      SAMPLES = {... ("B1.batch-20","json-pipeline"): 60 ...}
legrun.py:68         B1_PACING_BLOCKS = 3            ← 死常量（全文再无引用）
legrun.py:554        blocks = (samples // pause_every) if pause_every else 1
legrun.py:555-561    document["pacing"] = {blocks, block_samples, pause, resolved, timed_seconds, pause_observed}
check_invariants.py:27-36  EXPECTED_SAMPLES[("B1.batch-20","json-pipeline")] = 60
gate0_b1.py:38-41    BLOCKS = 3 ; BLOCK_SAMPLES = 20 ; SAMPLES = BLOCKS * BLOCK_SAMPLES   ← 硬编码 60
gate0_b1.py:61-63    Runner(..., samples=SAMPLES, sample_pause_every=BLOCK_SAMPLES, ...)
gate0_b1.py:79-83    pacing = {"blocks": BLOCKS, "block_samples": BLOCK_SAMPLES, ...}
```
**Result: PARTIAL（判定为 BLOCKER，见 §6 BLK-2）**
- 机制本身**可实施**：`meta.pacing.blocks` 在 `legrun.py:554` 由 `samples // pause_every` 自动派生，
  因此 `SAMPLES: 60→480` 后天然得 24 块/23 停顿；`criteria` 前缀里的 `blocks=3` 不动，
  `3×20 == 60` 的冻结恒等仍成立；v2 的 C1/C4/C5/C6 改读"有效视图"在代码上都有明确落点，
  C2/C3/C7（字面 60 恒等）保持不变也不会误红（它们只比较 criteria 内部两处 60）。
- **但"消费点全清单"不成立**：`gate0_b1.py:38-41` 硬编码 `BLOCKS=3 / BLOCK_SAMPLES=20 / SAMPLES=60`
  并把它写进 Gate 0-B1 的 `run.json.pacing`；v2 的 C 表、producer 表（P1–P4）与 §9.2 的 22 行改动面
  **都没有列这个文件**，而 §7.5 又要求"Gate 0-B1 必须重采 3 条腿（24 块 / 23 停顿）"。
  按设计实现，重采出来的 Gate 0 证据仍是 2 个停顿，而 C1（改后）期望 23 个 ⇒ 冻结期 Gate 0-B1 必红。
- 附带：v2 §2.3.1 写"**六个** check.py 消费点"，其表列 C1–C7（7 行）；`B1_PACING_BLOCKS` 在 rev12
  是死常量（只在 68 行定义，无引用），v2 把它当作"必须改成 24"的消费点（无害但描述不准确）。

### Check: B-4（E13-4 的"路径触达 == 戳集合"在合法历史上恒假）
**Command run:**
```
cd /private/tmp/r84-construction/wt
P='docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/legs/LEDGER.jsonl'
git log --first-parent --reverse --format='%H %h %s' -- "$P" | wc -l
git log ... | grep -v ' r84-leg:'                    # 非腿提交
git cat-file -s 04ccf49c:<P>                          # 0
git cat-file -s 9f3576a7:<P>                          # 361
git log --first-parent --format=%h -- "rev12/legs/LEDGER.jsonl" | wc -l   # 0（错路径）
git merge-base --is-ancestor 04ccf49c 068b66e2 && echo ancestor: YES
sed -n '261,263p' rev12/scripts/selfcheck.py
```
**Output observed:**
```
85
04ccf49c9ad2a04c5363036b3e506ecdcc0da315 04ccf49c feat(rev12)：落地 r84 rev12 内容包（…）
0
361
0
ancestor: YES
selfcheck.py:261-263  ledger = root / "legs" / "LEDGER.jsonl"; add("S9", ledger.is_file(), "legs/LEDGER.jsonl present (%d bytes at freeze)")
```
**Result: PASS**
- E13-4′ 的五个条件对 rev12 真实历史全部成立：`touched=85`、`material=84`（与 84 条 `r84-leg:` **集合相等**）、
  `empty=[04ccf49c]`（0 字节）、`len(empty)=1 ≤ 1`、`04ccf49c` 是 `freeze_commit=068b66e2` 的祖先、
  早于首腿 `9f3576a7`、消息不匹配 `rule_8`。
- 未放宽：断言是**集合相等**（不是包含），两个方向都堵死；只允许"0 字节创建"这一类，
  而它的存在由 `selfcheck.py:262` 的 S9 强制。T-B4b/c/d/e/f 的负例方向正确
  （错路径 `rev12/legs/LEDGER.jsonl` 复算得 0 条，设计要求它红，`NP-INSTRUMENT` 只用于 git 非零）。

### Check: B-5（新门必须能把"8 字节长度前缀"转红；B13-3 可判定）
**Command run:**
```
# 1) probe 样本字段
python3 -B -c "读 rev12/legs/*/meta.json 的 payload_probe['samples'] 键集合"
# 2) 跨产物锚：逐腿比较 probe.masked_sha256 与锚键 raw 唯一 sha
python3 -B -c "refs[key]=唯一(response_masked_sha256,bytes,spans,keys)；ANCHOR X1S→F1j；逐腿 (a) 判定"
# 3) MASK_SPEC_ID 来源
grep -rn 'MASK_SPEC_ID' rev12/legs/scripts/harness/issue28/*.py
# 4) mask_declared 的冻结集合
python3 -B -c "print(byte_invariant.json.masked_keys, protobuf.masked_fields, mask_spec_id)"
# 5) 三方实现存在性
grep -n 'def mask_json_body\|def mask_proto_body' rev12/checks/check.py; grep -n 'masked_sha256_json\|masked_sha256_proto' rev12/checks/second_impl.py
```
**Output observed:**
```
probe sample fields (all 84 legs): ['bytes', 'masked_sha256', 'status']   ← 无 masked_bytes / span / spec
(a)-only replay: red legs = 20, green = 64
  red by key: {'F1.select-1|protobuf-pipeline': 12, 'W1.insert|json-pipeline': 8}
X1S probe sha == F1j raw sha: f6d316830bc075fc…（相同）
W1 probe sha 3d5df960… vs W1 raw sha afc1da6a…（不同）
legs whose probe samples LACK masked_bytes: 84 of 84
MASK_SPEC_ID = "r84-v9-mask-1" 只在 runner.py:855；hrana.py 无该符号
criteria: json masked_keys 3 项；protobuf masked_fields = field 8 + field 4；mask_spec_id = r84-v9-mask-1
check.py: mask_json_body / mask_proto_body 存在；second_impl.py: masked_sha256_json / masked_sha256_proto 存在
```
**Result: PASS（附 ITEM-1）**
- 七字段 + `mask_declared` + 五等式锚**足以**区分"8 字节长度前缀"：`masked_bytes` 必须等于该 key
  的唯一参考值（F1 pb = 40），加 8 字节 ⇒ 48 ≠ 40，且 `masked_sha256` 也必变；与响应长度是否逐样本
  恒定无关（我复算 F1 pb 的 raw/masked 长度恒为 40，B1 的 probe 原始长度 4,921–5,064 有 40 个不同值，
  两者都会被锚抓住）。
- `mask_declared` 必须等于冻结集合 ⇒ rev12 protobuf 的 `mask.excluded=[]` 形态被直接封死（T-B5d 成立）。
- `MASK_SPEC_ID` 的来源确为 `runner.py:855`（v2 的纠错正确）。
- **回放口径的偏差（ITEM-1）**：v2 的 T-B5b 写"回放 B13-3′ 的 **(a)(b)**，恰好 20 腿红"。
  rev12 的 probe 样本只有 `status/bytes/masked_sha256`，**没有 `masked_bytes`**，所以 (b)(c)(d)(e)
  在 rev12 产物上**不可回放**。我用 (a) 复算得到的正是 **20 红（12 pb + 8 W1）/ 64 绿**，
  所以结论成立、但"回放 (a)(b)"这句不成立。另：`distinct_masked` 的 3 是**每腿**值（键级 36），
  v2 §1.3(a) 的表头把它列在 key 级（ITEM-4）。

---

## 3. B. 裁决落实（R13-1…R13-10）

| 裁决 | 判定 | 证据（v2 位置 + 独立核验） |
|---|---|---|
| **R13-1** `NP-FRAME` 不批准；降级为记录项；保留 `frame` 计算 / `[32,59]` / 仅控制臂 / `narrower_band_is_forbidden` / 出框比值原样打印 | **IMPLEMENTED** | §2.1.2 F13-1…F13-5；`frame` 只进 `checker.json.frame`（F13-2，producer 零改动）；带 `[32,59]` 由 rev12 8 条 C 腿复算 `min=36,max=53 ⇒ [floor(32.4),ceil(58.3)]`（我复算，见 §5 D-2）；`scope=control_arm_only`（F13-3、`frame_spec.json`）；出框比值原样打印（F13-4）；`narrower_band_is_forbidden`（F13-3/S15）；无 NP、无门控、无重测 |
| **R13-2** K13-4（pooling 4→8 腿/臂）不批准 | **IMPLEMENTED** | §3.5 删除表"K13-4 整条删除（连同 `retry_round_and_pool`、`pooled_round_estimators`、N31/N32/N33）"；§10.2 V-13 要求 `checker.json`/`perf-results.json` 中 `pooled`/`retry_round_and_pool` **grep 零命中** |
| **R13-3** K13-3（C 臂单独越界⇒NP-INSTRUMENT）不批准；报告须并列 `GATE`/`ATTRIBUTION` | **IMPLEMENTED** | §3.5 K13-1′（E1/E2/E3/0.90/两臂规则逐字不变）、K13-2′（报告项）；P13-5′"两行不得合并"；V-12"标签仍 FAIL 且 ATTRIBUTION 指名 C 臂"；R-9"`soak_round_verdict` 与 rev12 逐字节相同" |
| **R13-4** PMI 接受（落盘字段、五项合取、≤1/槽、≤5/轮、写入 H-decisions、披露） | **IMPLEMENTED（但见 BLK-3）** | `I13-2′` 五谓词 + `I13-3′` 上限 + `P13-6′④` 首页披露 + `H-decisions` 逐字 R13-1…R13-6；落盘字段实测成立（§5 D-6）。**但 P1 与 P4 自相矛盾，见 BLK-3** |
| **R13-5** m=480 允许，两项冻结锚；不可则退回 m=60 | **IMPLEMENTED** | S13-1′ + S13-1′.a/.b；A1/A2 pin 在 `effective_sizes.json.frozen_threshold_block`；§2.3.6 降级路径（m=60 + 记录 0.286/0.082/0.747） |
| **R13-6** A.1/A.2/A.6 接受；A.4 降为记录项；A.5 不变；裁决写入 H-decisions 或 §8.0 并在 §0.4 引用 | **IMPLEMENTED** | §3.1/§3.2/§3.6；§3.4 S13-3′；§3.5 K13-1′；§0.4 索引 + §0.4 末"裁决逐字件"要求 + §8.0 四项追加 |
| **R13-7** m=480 + 前缀兼容；**三处双向披露**（S13-5′ / P13-6′③ / H-decisions）缺一即 FAIL | **MISSING（→ BLK-1）** | S13-5′ 有（§2.3.2 末段、附录 A.4′）；**P13-6′③ 只写 `60→480（blocks 3→24）+ anchors`，没有 0.286/0.977/0.747/0.970**；**H-decisions 的追加清单（§8.0）不含概率，且要求逐字拷贝的 R13-5 原文是"提高样本量属收紧而非放宽"**——正好触发"不得只写『收紧』" |
| **R13-8** PMI 起点锚 = `created_at` + 首条审计 5 s 互证；终点不等值；禁 mtime | **IMPLEMENTED** | P5′(a) 逐字等于 `created_at` 截断到秒 + 与首条审计 ≤5 s；(b) 无等值断言、只要求 ≥started 且 ≥最后一条审计；"禁止用任何文件的 mtime"；实测 0.193 s（§5 D-6） |
| **R13-9** H1 = 0 duration + 1 baton；登记冲突 5；84 腿形状语料是核验输入 | **IMPLEMENTED** | §2.2.2 B13-5′ 表第 4 行；冲突 5 三处登记；我复算 84 腿形状与表逐条一致（§2 A B-2） |
| **R13-10** 删除"出框重测"；`narrower_band_is_forbidden` 只在 S15、不进 G4/gate_mapping；零新增 `NP-*` | **IMPLEMENTED** | F13-4 末句"**不得**因 `frame=OUT` 消耗任何 rerun/void 预算或重测"；F13-3"**不是** G4 项"（并给出理由：G4 FAIL ⇒ CheckerError 有判决后果）；附录 D-4 记录 why；`reason_priority` 零改动（§2 A B-1） |

**结论**：R13-1…R13-6、R13-8…R13-10 共 9 条落实；**R13-7 未完整落实**（三处披露缺二）。

---

## 4. C. 隐藏放宽扫描

> 判据：任何使判决**更可能 PASS**（阈值、样本集合、统计口径、腿序、reason 归属、门控范围、
> 重测规则、归因改标签）或使**断言失效**的改动。逐条给位置、原文、是否放宽、理由。

| # | 位置（v2 行） | 原文（摘） | 是放宽？ | 理由 |
|---:|---|---|---|---|
| 1 | 72–84（§0.5）、415–455（S13-1′）、1113–1141（§6.2/6.3） | "B1 每腿计时样本有效值 60→480 … 对 `δ≤1.10` 是**放宽**（零效应 PASS 0.286→0.977，即合入通道从『几乎不可通行』变为可通行）" | **是（唯一）** | 我复算：sd_log 0.1307→0.0462、零效应单轮 PASS 0.2861→0.9765、power@1.20 0.747→0.970、`exp(1.96·sd)` 1.2919→1.0948（CI 条款由"不可满足"变"可满足"）。**已披露**（§0.5、S13-5′、§6.3、附录 D-1），**已授权**（R13-5 称收紧、R13-7 明确要求双向披露并批准执行）。不属隐藏放宽 |
| 2 | 302–312（§2.1.4 T-B1c 与脚注） | "T-B1c 是 v2 **唯一**相对 v1 在『PASS 方向』的变化：v1 的 OUT ⇒ 永不 PASS" | 是（相对 v1），**已披露+授权** | R13-1 直接要求"不产生 NP-FRAME、不参与任何门控"；相对 rev12（无 frame 概念）零改动；`gate_mapping` 第 (1) 步先判 FAIL，故不可能把 FAIL 变 PASS |
| 3 | 886–892（P5′(b)） | "`interrupted_utc` **不设等值断言**（无落盘墙钟），只要求 ≥started 且 ≥最后一条审计" | 是（相对 v1） | R13-4(1)/R13-8 明确接受"终点不要求等值"；PMI 永不产生 PASS（只关闭合入）；已登记 §5 第 16 行"存在·需确认"与 F-4 |
| 4 | 344–370（B13-5′.a） | "cursor 的期望 `duration = 0`" | 是对 A1 文本的**解释**，非放宽 | 与 rev10 实现（`check.py:3425-3432`）和 160/160 实测一致；R13-9 明确接受；三处登记冲突 5；若按字面执行则 H1 8/8 结构性红（更严但错误） |
| 5 | 455–490（literal_consumers / `SIZE_KEYS`） | "`SIZE_KEYS = {"b1_samples_per_leg"}` 只此一个键" | **不是**（收紧） | v1 的 3 键里两个腿数键被移出；`legs_order`/腿数/端口不变（R-4） |
| 6 | 660–708（B13-1′…B13-7′）、740–813（G5.12 函数） | "任一 (a)…(e) 不成立 ⇒ **FAIL**（不是 NOT_PROVEN）"；`mask_declared` 必须等于冻结集合；`comparisons<2` ⇒ bad | **不是**（收紧） | 新增 FAIL 来源；rev12 的 `mask.excluded=[]`、probe 内部同 sha 的"自欺"被直接封死 |
| 7 | 585–611（E13-4′） | 按 blob 空/非空过滤后**集合相等**；空 blob ≤1 且须为冻结祖先、早于首腿、消息不匹配 `rule_8` | **不是**（新收紧断言） | 相对 rev12 是新增门；相对 v1 是把"恒假"改成"可满足的集合相等"，两个方向都堵（写入非空 ⇒ 多一条；缺腿 ⇒ 少一条） |
| 8 | 1038–1050（§4.3 其它受裁决影响段落） | "`R-2.5.b`（两次尝试 `journal_syncs` 差 >20% ⇒ 降级 NP-INSTRUMENT）**整条删除**" | 删除一个**未授权**的 NP 规则 | 该规则在 v1 无条款号、无负例、未实现；删除=回到 rev12 语义，不是放宽（若保留反而会在同一证据上把可判变不可判） |
| 9 | 936–965（K13-1′/K13-2′/K13-5′） | "soak 的判决流程与 rev12 **完全一致**（零改动）"；"任何 soak FAIL 必须在报告里标注『低功效判据下的越界』，且只有当 **F 臂**越界时才可以被引用为候选回归" | **不是**（标签不变） | 我复算 rev12 soak：r2 C 的 E1=0.8969、E3=0.8557 越界，F 全 ≥0.90 ⇒ 按冻结规则 FAIL，v2 不改标签；K13-5′ 只是归因/引用规则，与 R13-3 的 ATTRIBUTION 行一致。**但需注意**：这句会预先弱化"C 臂单独越界"这一历史 FAIL 的证据权重，属报告口径而非判决口径（见 ITEM-8） |
| 10 | 1096–1164（§6） | 功效表、双向披露、成本 | 不是 | 纯披露；我逐格复算 §6.2 全部 4 行 × 7 列，与 v2 数值一致（§5 D-2） |
| 11 | 1166–1330（§7） | 前缀零改动、pins 重绑、freeze.txt 块 | 不是 | A1/A2/A3 独立复算一致；`np_reason_count=8`、`np_reason_set_unchanged=true` 写入 freeze 机器块 |
| 12 | 1410–1491（§10 P/V/R 系列） | R-1…R-10（阈值、FAIL_cond 只增不减、NP 零新增、腿序/端口不变、override 只增、soak 判决函数逐字未改） | 不是（收紧/自证） | 与 §2 A 的复算一致；R-10 明写"B1 阈值表与 tm10 定义逐字未改" |
| 13 | 130–152（§1.3(b)） | 每 key 的 `(masked_bytes, span_count, span_keys)` 在全部 timed 行上单值 | 不是 | 我复算：8 个 key 全部单值（68 条有 raw 的腿 100% 单值） |
| 14 | 413–455（S13-1′.b） | 声明 `b1_pacing.semantics_unchanged`（「4 腿 x 60 timed」）与 `wall_clock`（「+64 s」）"只描述 rev9 的取值，不是上限" | 不是（对散文的解释） | 两句都不在 `gates`/`thresholds` 里，不参与任何判定；字节不动；F-3 要求协调者确认 |

**结论**：**RELAXATIONS_FOUND = 1**（第 1 行，m=480），已披露且由 R13-5/R13-7 授权；
**未发现任何隐藏（未披露且未授权）的放宽**。v2 自称的"除 B1 m=480 外全部是删除或收紧"在第 2/3 行上
字面不精确（二者相对 v1 是变宽，但都由 R13-1/R13-8 直接授权且已登记），除此之外成立。

---

## 5. D. 必须独立复算的具体项

### D-1 前缀锚 A1/A2
**Command run:**
```
python3 -B -c "
b=open('rev12/criteria.json','rb').read()
print(len(b), hashlib.sha256(b).hexdigest())
print(hashlib.sha256(b[:424455]).hexdigest(), b[:424455].count(b'\n'), b[424455:424456], b[424440:424470])
lines=b.split(b'\n'); seg=b'\n'.join(lines[2421:2461])+b'\n'
print(hashlib.sha256(seg).hexdigest(), len(seg))
print(hashlib.sha256(b'\n'.join(lines[2421:2461])).hexdigest(), len(b'\n'.join(lines[2421:2461])))
# 行 2422 起点与 2461 终点（含 LF）
off=0
for i,l in enumerate(lines,1):
    if i==2422: start=off
    off+=len(l)+1
    if i==2461: end=off
print(start,end, end<=424455)"
```
**Output observed:**
```
432839 f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff
cf1eb46ad4cffa8b0e5058940bc79e62e7d8269a0542c53684adf304218d81e 7263 b',' b'...\xe8\xb5\xb7\xe7\x82\xb9"\n  }\n'
9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff 1246
6d295a836f87fa9df9132cfd7e0f7eee87d46bfce151fa77f22898adafb5978f 1245
150631 151877 True
```
**Result: PASS**
- A1 = `cf1eb46a…`，7,263 个 LF，末行 `  }`，0 基 424,455 处是 `,`；A2 = `9411e6e1…`，
  **字节数 1,246**（无尾 LF 时 1,245 B / `6d295a83…`）。
- **v2 的"1,246 而非 1,240"更正成立**：v1 §1.1/§4.1 与 v1 核验报告 §4.1 的 1,240 是计数笔误；
  v2 §1.1 与 freeze.txt `criteria_threshold_bytes=1246` 正确。
- A2 的字节区间 `[150631, 151877)` 完全落在 A1 内 ⇒ "A1 ⇒ A2" 成立。

### D-2 B1 七组（tm10 / 比值 / appends / C 腿 syncs / 带）
**Command run:**
```
python3 -B - <<'EOF'
# 与 check.py 同义：tm10=trimmed_mean(k=floor(0.10n))、p75=percentile_linear、ratio=F/C（腿级池化）
# appends/syncs/coalesced = metrics_after.platform.state_operation_cost.* − before；fsync/checkpoint 同取审计差
EOF
```
**Output observed:**
```
r1 c n=240 k=24 tm10=3.0274 p50=2.1686 p75=3.9517
r1 f n=240 k=24 tm10=3.7579 p50=2.2439 p75=6.0227
r2 c n=240 k=24 tm10=3.3265 p50=2.0532 p75=5.1227
r2 f n=240 k=24 tm10=3.9161 p50=2.3055 p75=6.4997
r1 tm10 ratio 1.2413  p50 ratio 1.0348  p75 ratio 1.5241
r2 tm10 ratio 1.1772  p50 ratio 1.1229  p75 ratio 1.2688

c-r1-1 app=128 sync=48 coa=80 fsync=39 ckpt=33   | c-r2-1 128 44 84 38 33
c-r1-2 128 36 92 35 31                           | c-r2-2 128 51 77 38 33
c-r1-3 128 52 76 39 33                           | c-r2-3 128 53 75 37 33
c-r1-4 128 44 84 35 32                           | c-r2-4 128 40 88 36 31
f-r1-1 128 45 83 38 32 … f-r2-4 128 53 75 38 33
appends set: [128] count16 = 16
C syncs: [36, 40, 44, 44, 48, 51, 52, 53] min 36 max 53
band = [32,59]
```
**Result: PASS**
- v2 给的 3.0274/3.7579/3.3265/3.9161、1.2413/1.1772、1.5241/1.2688、16 腿 appends=128、
  C 腿 syncs min 36 / max 53、带 `[32,59]` **全部逐位复现**；附录 C-9 的 16 行逐腿表也逐格对上
  （含 fsync 与 checkpoint 列）。
- 附带证实 R13-1 的理由 2："rev12 的 8 条 C 腿 syncs 36–53 全部落在 `[32,59]` 内（frame=IN），
  该门在历史上零收益"。

### D-3 soak（16 腿 E1/E2/E3 与 single_leg_driver；per-leg sd）
**Command run:**
```
python3 -B - <<'EOF'
# 与 check.py 同义：E1=Σfirst80/Σlast80（跨客户端、跨腿）、E2=mean(per-leg first/last)、
# E3=mean(last3 blocks qps)/mean(first3 blocks qps)（跨 4 腿 12 块池化）、R=Σreq/Σwall_ms
# 另做 leave-one-out
EOF
```
**Output observed:**
```
r1 C: E1=0.9971 E2=1.0085 E3=0.9267 tp=1073.5
r1 F: E1=1.0942 E2=1.1277 E3=1.0728 tp=1161.5
r2 C: E1=0.8969 E2=0.9641 E3=0.8557 tp=981.1
r2 F: E1=1.0714 E2=1.0983 E3=1.0448 tp=1174.2
r1 R_round=1.0820   units<0.90: []
r2 R_round=1.1968   units<0.90: ['C.E1','C.E3']

drop c-r2-1: E1=1.1025 E2=1.1062 E3=0.9970
drop c-r2-2: E1=0.8874 …   drop c-r2-3: E1=0.8454 …   drop c-r2-4: E1=0.7927 …
base:        E1=0.8969 E2=0.9641 E3=0.8557

per-leg E1: C 0.7468 1.2325 0.9882 1.0664 0.5378 0.9296 1.1052 1.2836
            F 0.8731 1.0917 1.4854 1.0607 1.2065 0.9048 0.9028 1.3793
n=16 mean=1.0497 sd(sample,ddof=1)=0.2398 sd(population,ddof=0)=0.2321
```
**Result: PASS**
- 与 rev12 判决形状一致：**唯一失败单元是 r2 的 C 臂 E1=0.8969 与 E3=0.8557**，F 臂全 ≥0.90，
  R_round 两轮 1.0820/1.1968 ⇒ soak FAIL（与 `rev12-run/campaign/checker.json` 的 `soak: FAIL` 一致）。
- `single_leg_driver` 成立且唯一：去掉 `x1s-json-pipeline-c-r2-1` 后 E1 回到 1.1025、E3 回到 0.9970；
  去掉其它三条仍 <0.90 ⇒ 恰好一条腿驱动（与 v1 核验报告 §4.3 的 0.8969→1.1025 一致）。
- **sd 之争的裁决**：v2 的 0.2398 是**样本 sd（ddof=1）**，v1/核验的 0.2322 是**总体 sd（ddof=0）**；
  两者都在各自定义下正确，不是复算错误。腿内客户端抽样 SE 0.0135 ⇒ 腿间方差占比
  `1 − 0.0135²/0.2398² ≈ 99.68%`，v2 的"≈99.7%"成立。
- 功效引用核对：v2 的"零效应两轮非 PASS 0.69–0.75（v1 MC 0.686 / 核验 0.754）、δ=0.90 检出 0.71–0.72
  （0.707/0.724）"与两份上游文档的数值一一对应；我方不做新 MC（配方不唯一，见 ITEM-9）。

### D-4 probe × raw 锚（20/84 与每 key 唯一参考值）
见 §2 A B-5 的 Command/Output。**Result: PASS**
- 每 key 唯一参考值全部复现：B1 `4789/20`、F1j `305/1`、F1pb `40/1 (field-8-fixed64)`、
  H1 `20,608,501/1/baton`、L1 `15,620/1`、W1 `242/2 (rowid+dur)`、X1L `305/1`；
  X1S 无 timed raw 行（0 行）。
- 行数：B1 960 / F1j 1,500 / F1pb 1,500 / H1 160 / L1 1,000 / W1 160 / X1L 800（v2 的 960/1,500/160/1,000/160 全对）。
- **恰好 20 腿红（12 pb + 8 W1）、64 腿绿**在 (a) 等式下复现；X1S 的锚键 sha 与 F1j 完全相同。
- 限制：见 ITEM-1（(b) 不可回放）。

### D-5 E13-4′ 的 git 事实
见 §2 A B-4。**Result: PASS**（85 / 04ccf49c=0 B / 9f3576a7=361 B / 84 条 `r84-leg:` / 祖先 YES / 错路径 0 条）

### D-6 PMI 落盘字段
**Command run:**
```
python3 -B -c "
import json,datetime as dt
pl=json.loads(json.load(open('launcher-startup-attempt.json'))['payload']); print(pl['created_at'])
for n in ('launch.json','launcher-stop.json','launcher-terminal.json'): print(n, sorted(json.load(open(n)).keys()), sorted((json.loads(json.load(open(n))['payload']) if isinstance(json.load(open(n)).get('payload'),str) else {}).keys()))
ev=[json.loads(l)['payload']['event'] for l in open('audit/events.json')]
print(len(ev), collections.Counter(e.get('action') for e in ev), ev[0]['timestamp_ms'], ev[-1]['timestamp_ms'])"
```
**Output observed（run dir = `/private/tmp/r84-stageA-exec/runs-interrupted/perf-h1-json-cursor-f-r2-1-20261109T180214Z`）:**
```
launch.json            topkeys=['authority','backend','completion_journal','dev_sql_timeout_seconds','listen','local_object_pack','sql_max_duration_ms','sql_open_observer','storage_identity','tls','wal_replay_bytes','worker_max_request_bytes','workers','writer_admission']   ← 无墙钟
launcher-stop.json     topkeys=['mac','payload']  payload=['deadline_ms','generation','outcome','reason','stages','unresolved_operations','version']  ← 无墙钟
launcher-terminal.json topkeys=['mac','payload']  payload=['generation','launch_sha256','platform_sha256','proof_sha256','state_floor_sha256','state_sha256','version'] ← 无墙钟
launcher-startup-attempt.json payload.created_at = 2026-11-09T17:59:42.410941+00:00
audit/events.json 379 条 actions={'query':368,'open':1,'/v1/reconcile':2, '/v1/{organizations,projects,keys,databases}/create':8}
首条 timestamp_ms=1794247182604 → 2026-11-09T17:59:42.604Z，与 created_at 差 0.193 s
末条 timestamp_ms=1794247193337 → 2026-11-09T17:59:53.337Z
INTERRUPTION-leg53.json started_utc=2026-11-09T17:59:00Z，比 created_at(截断)=17:59:42 早 42 s
interrupted_utc=2026-11-10T02:01:00+08:00 ≥ 末条审计
measurement-action records ({statement,cursor_start,cursor_fetch}) = 0
launcher-stop stages = 4，全部 exit_code=0；mac 存在
```
**Result: PASS**
- v2 §1.3(e)/§3.3 P5′ 的每个断言都能在落盘字段上复算：`created_at` 严格可得、首条审计 0.193 s ≤ 5 s、
  `INTERRUPTION` 手写时间确早 42 s、三个 launcher 产物确无墙钟（R13-4(1) 的"改用其它落盘字段"被正确触发）。
- 附带：P2/P3 的前提也成立（审计可解析、测量动作 0、4 个 stage exit 0、带 mac）。
- **限制**：`interrupted_utc` 确无落盘对照物（只能取下界），与 v2 的 F-4 自述一致。

### D-7 H1/X1 形状
见 §2 A B-2 与 D-4。**Result: PASS**
```
H1: 8 腿 × 20 样本 = 160/160 (step=1, spans=1, keys=('baton',), rows=8625) ⇒ 0 duration / 1 baton
X1L: 4 腿，每腿 200 timed 行（raw 800），probe 形状 = 1×query_duration_ms（sha 与 F1j 相同）
X1S: 16 腿，每腿 3,200 timed 行（raw 4,000，含 800 预热），无 masked 字段；probe 形状同 F1j
```

### D-8 m=480 可实施性（消费点逐点）
**Command run:** 见 §2 A B-3 的 `grep`/`sed`。
**Output observed:** 见 §2 A B-3。
**Result: PARTIAL（见 BLK-2）**
- 自洽部分：`legrun.py:554` 的 `blocks = samples // pause_every` 保证 producer 侧自动得 24 块/23 停顿；
  C1（Gate 0-B1）/C4（每腿样本数）/C5（G2.15）/C6（自测 fixture）四处改读有效视图在代码上都是局部替换；
  C2/C3/C7 保持"60==60"的冻结恒等不会误红（它们只比较 criteria 内部两处 60）；
  `src.derived` 来自 `thresholds.json`（`check.py:631`），故 C4 必须就地覆盖为 effective——v2 已如此写。
- 不自洽部分：`gate0_b1.py` 未被列入；见 BLK-2。

### D-9 零新增 `NP-*` / 三处词表零改动
**Command run:** `grep -o 'NP-[A-Z][A-Z-]*' v2 | sort | uniq -c`；`grep -n 'NP-FRAME' v2`（逐条读上下文）；
`python3 -B -c "print(criteria...reason_priority, gate_reason_closure)"`。
**Output observed:** 29×`NP-FRAME`（全部是"删除/不产生"）、18×`NP-INSTRUMENT`、2×`NP-BYTE`、
1×`NP-REPORTING`、1×`NP-EFFICACY`；`reason_priority` 8 项；`gate_reason_closure` 4 门
（concurrency_x1 5 / non_inferiority_latency 7 / soak 3 / non_inferiority_h1 6）。
**Result: PASS**（无新 token；v2 §2.1.2/§10.3 R-3/P-13 明文零改动；§7.4 freeze.txt 写
`np_reason_count=8`、`np_reason_set_unchanged=true`）

### D-10 B-5 可判定性与 `MASK_SPEC_ID` 来源
见 §2 A B-5。**Result: PASS**（七字段 + 五等式可判 8 字节前缀；`mask_declared` 的冻结集合 =
criteria 的 3 键 / field 8+4；`MASK_SPEC_ID` 只在 `runner.py:855`）

### D-11 v2 是否修正/重复 v1 的三处复算错
| v1 的错 | v2 的处置 | 结论 |
|---|---|---|
| `R_round` 用逐腿 qps 均值（1.0721/1.1612）而非冻结 Σreq/Σwall（1.0820/1.1968） | v2 **不再引用 R_round 数值**；只在 §10.4 第 3 项要求复核者按冻结口径重算；我复算冻结口径 = **1.0820/1.1968** | **未重复**（正确回避） |
| 中断栈 bootstrap 条数（v1 写"bootstrap 8 + 头锚 2"） | v2 §1.3(e) 写 `379 条（query 368 + open 1 + bootstrap 10）` | **已修正**（我复算 bootstrap 动作恰 10 条） |
| `MANIFEST` 行数（v1 写"73 行"） | v2 §1.1 写 `81 行文件 / 73 数据行`，§7.6 第 6 项同样 | **已修正**（我复算 81 行、8 注释 + 73 数据行） |

**Result: PASS**（3 处全部修正或正确回避）

---

## 6. E. 新增 BLOCKER 详述

### BLK-1（高）：R13-7 要求的三处双向披露只落实一处

**事实**

1. R13-7 原文（`round-r84-rev13-ruling-d1-d5.md:15`）：
   > 强制披露（缺一即核验 FAIL）：判据 S13-5′、报告首页 P13-6′③、`H-decisions.md` 三处并列给出
   > m=60 与 m=480 的双向概率，不得只写「收紧」。

2. 三处在 v2 中的实际文本：

| 站点 | v2 位置 | 实际文本（摘） | 含双向概率？ |
|---|---|---|---|
| 判据 S13-5′ | 452–455、附录 A.4′ | "另：m 从 60 到 480 会把零效应下的 PASS 概率从 0.286 抬到 0.977——这是**合入通道从不可通行变为可通行**，必须与『收紧』并列披露，不得只报后者。" | **是** |
| 报告首页 P13-6′③ | 992–993 | "③ `EFFECTIVE SIZES: b1_samples_per_leg 60→480（blocks 3→24），frozen anchors unchanged (A1 cf1eb46a…, A2 9411e6e1…)`" | **否**（只有尺寸与锚，没有 0.286/0.977/0.747/0.970） |
| `H-decisions.md` | 68–71、1343–1352（§8.0） | H-decisions = "裁决 §2 的 R13-1…R13-6 六段逐字拷贝" + §8.0 追加 F-3/F-4/F-5 确认、R-2.4.b 更正、冲突 5、v2 sha256 | **否**（R13-5 原文是"提高样本量属收紧而非放宽"，逐字拷贝正好落入"只写收紧"） |

3. 反证：v2 自己的附录 D-1（1736 行）明写"必须在 `revision_11`（S13-5′）、报告首页（P13-6′ ③）与
   `H-decisions.md` 三处**双向披露**"——即设计要求与条款文本不一致；按条款实现会在 2/3 处缺披露。

**影响**：这正是 R13-5/R13-7 用"缺一即 FAIL"锁死的合入前置条件。缺披露不改变任何标签，
但会让 rev13 在"零效应 PASS 0.286→0.977"这一事实上没有正当授权记录——而这恰是 m=480 唯一的放宽方向。

**最小修复**：
- P13-6′③ 改为必须打印 `EFFECTIVE SIZES: 60→480（blocks 3→24）; POWER two-way: zero-effect PASS 0.286→0.977, power@1.20 0.747→0.970`；
- §8.0 的 H-decisions 追加清单加一条：R13-7 的双向概率原文；
- 可选：在 §10.2 V 系列加一条 V-19，机检三处字符串存在。

### BLK-2（中高）：B-3 的"消费点全清单"漏掉 Gate 0-B1 的 producer

**事实**

1. v2 的闭合主张（36 行、§2.3.1、§0.2）：
   > "6 个 checker 消费点 + 3 个 producer 消费点全部改读有效视图"
2. rev12 的实际 producer 站点（`grep -rn 'BLOCKS\s*=\|SAMPLES\s*='`）：
```
legs/scripts/legrun.py:49,68-69        SAMPLES / B1_PACING_BLOCKS
legs/scripts/check_invariants.py:27-36 EXPECTED_SAMPLES
legs/scripts/gate0_b1.py:38-41         BLOCKS = 3 ; BLOCK_SAMPLES = 20 ; SAMPLES = BLOCKS*BLOCK_SAMPLES
checks/fixtures/make_campaign_rev12.py （合成树）
```
3. `gate0_b1.py` 是 **Gate 0-B1 的唯一 collector**（输出 `legs/_gate0-b1-run{1,2,3}/{summary.json,raw.jsonl,run.json}`
   与 `gate0/b1/manifest.json`），其 `run.json.pacing` 直接写 `BLOCKS`。
4. v2 §7.5 第 1 行要求"Gate 0-B1 **必须重采 3 条腿（24 块 / 23 停顿）**"，但 §7.1 改动面、§9.2 的 22 行表、
   P1–P4 消费点表都没有 `gate0_b1.py`。
5. 失败链条：按设计实施 → 重采 Gate 0-B1 仍产 2 个停顿 → C1（改后读 effective_blocks=24）判
   "2 pauses observed, expected 23" → Gate 0-B1 FAIL → §10.5"Gate 0-B1 重采"作为冻结前置失败 ⇒ **无法冻结**。

**影响**：不产生错误判决（fail-closed），但 **B-3 未完全闭合**，且 v2 的"全清单"自证为假。
附带：v2 新增的 `literal-consumer` 审计只接收 `check_py_source`（§2.3.3 伪代码），**不覆盖 producer**，
所以这一类遗漏不会被它自己发现。

**最小修复**：把 `gate0_b1.py:38-41` 改为从 `effective_sizes.json` 派生（或 `SAMPLES=480`、
`BLOCKS = SAMPLES // BLOCK_SAMPLES`），并把该文件加进 §7.1/§9.2 与 `literal_consumers` 的 producer 清单；
把 literal-consumer 审计扩展到 `legs/scripts/*.py`。

### BLK-3（中）：PMI 的 P1 与 P4 自相矛盾（P1 要求槽位为空，P4 读"终局 meta.json"）

**事实**

1. P1（872–873）：
   > "`INTERRUPTION.json.leg_dir_file_count == 0`；**若 `legs/<slot>/` 在包内存在，重算的文件数也必须为 `0`**；
   > 且 `git ls-files legs/<slot>/**` 为空；且 **LEDGER 无该 slot 行**。"
2. P4（884–885）：
   > "**终局 `meta.json`** 的 `rerun_index == len(void_attempts)`；`legs/<slot>/void/` 下无该尝试的 attempt 目录…"
3. I13-1′（866–868）：PMI "允许在**同一 `rerun_index`** 下用 `plan.txt` 的同一端口重跑"。
4. rev12 的真实状态（我实测）：`rev12/legs/h1-json-cursor-f-r2-1/` 有 7 个文件（meta/raw/metrics/leg.txt/
   summary.*）、`meta.rerun_index=0`、`void_attempts=[]`、LEDGER 有该 slot 一行（rerun_index=0）、
   `git ls-files` 非空。这正是"PMI 之后按 I13-1′ 重跑"的正常终局。
5. 于是 P1 的三条子句（重算文件数=0、`git ls-files` 为空、LEDGER 无行）与 P4 的"终局 meta.json"**不可能
   同时成立**：任何被重跑过的 PMI 槽位都会让 P1 失败；而 PMI 若不重跑，槽位缺腿 → G2.1 腿数/完整性红。
6. 设计未定义"INTERRUPTION 存在但 P1 失败"的机器后果：可能是 PMI 不成立（条款沦为装饰），
   也可能被 I13-6′（"把有结果的尝试登记成 PMI 属证据伪造 ⇒ FAIL"）读成 campaign FAIL。

**影响**：R13-4/R13-8 接受 PMI 的前提是"五项合取机器可判"；P1 与 P4 矛盾使该前提不成立。
不产生放宽（fail-closed），但可能让一次良性外部中断把 campaign 判成 FAIL（若实现者采用 I13-6′ 的宽读法）。

**最小修复**：把 P1 的断言限定在**中断尝试的快照**上，而不是槽位目录：
- 用 `interruptions/<slot>/` 内的证据（`PROVENANCE.json` 的 run dir 名 + 中断时刻的 `leg_dir_file_count=0`）
  加上"该 attempt 没有 `raw.jsonl`"（P2 已隐含）；
- 删除"`git ls-files legs/<slot>/**` 为空"与"LEDGER 无该 slot 行"两条（它们必然被重跑违反），
  改为"该 slot 的 LEDGER 行 `rerun_index` 指向的是 PMI 之后的那次尝试"，
- 或在 P4 里显式声明 P1 的时间点（中断时刻）并把 `git ls-files`/LEDGER 的判定写成"中断时刻快照"。

---

## 7. ITEMS（非阻断）

| # | 项 | 证据 | 影响与建议 |
|---:|---|---|---|
| **ITEM-1** | B-5 的 T-B5b 声明"回放 (a)(b)"不可执行 | rev12 probe 样本只有 `{status, bytes, masked_sha256}`（84/84 腿）；无 `masked_bytes`/`span_count`/`span_keys`/`mask_spec_id`。我用 (a) 复算 **20 红 / 64 绿** 成立 | 结论成立、口径需更正为"回放 (a)+锚键，其余在 rev13 才可判"；否则复核者按 (b) 无法复现 |
| **ITEM-2** | freeze.txt 模板的 `supersedes_freeze_sha256` 指向 rev11 而非 rev12 | v2 §7.4 写 `supersedes_freeze_sha256=2bdbda18…`，但该值是 **rev12/freeze.txt 自己的 supersedes 值**（rev12 指向 rev11）；rev12 的 freeze 文件 sha256 是 `a21a250b…`（freeze.txt）/`f70b59f4…`（freeze.json）。同块的 `supersedes_freeze_commit=068b66e2`、`supersedes_package_commit=e1cf61d9` 确指 rev12 | 身份链会跳过 rev12；§7.6 第 5 项的自检清单不含 `supersedes_freeze_sha256`，冻结时不会自动发现。必须现算 |
| **ITEM-3** | S13-1′ 的"下限 240"与 S15 的 `derived_blocks == 24` 矛盾，T-B3d 会误红 | §2.3.2 "480（下限 240、上限 480）"；§7.6 第 7 项 "`derived_blocks == effective//20 == 24`"；§2.3.7 T-B3d "240 合法（≥下限）但 `derived_blocks=12` 必须一致" | 240 与 S15 的 `==24` 不能同时成立；按 S15 实现时 T-B3d 的期望应改为"240 被拒绝（derived_blocks≠24）"。建议把"下限 240"改成"只允许 480" |
| **ITEM-4** | §1.3(a) 的"probe 采样里 `masked_sha256` 的去重个数"是每腿值混入 key 级表 | 我复算：F1pb 每腿 `distinct=3`（12 腿键级合计 36），其余 key 每腿 1 | 表头应写"每腿去重个数"，或给键级值；不影响 (a) 判定 |
| **ITEM-5** | 身份表把裁决件写成"70 / 5,657"，未给 sha256 | 实测 `round-r84-rev13-ruling.md` = 69 个换行 / 5,167 B / `2eff0acf…`；v2 §1.1 表列"见 §0.4 的逐字引用（69 行） 70 / 5,657" | 与"数字必须可追溯"冲突；应改为 70 逻辑行 / 5,167 B + sha256 |
| **ITEM-6** | §2.3.5 失败模式表的 Gate 0 报文写反 | check.py 报文是 `"%d pauses observed, expected %d" % (len(observed), want_blocks-1)`；v2 写"23 pauses observed, expected 2"（实际会是"2 pauses observed, expected 23"） | 只影响阅读，不影响实现 |
| **ITEM-7** | `mask_declared` "逐字等于 criteria 的 `masked_keys`/`masked_fields`" 不精确 | criteria 的 `masked_keys` 是对象数组（含 `value_kind`/`replacement_bytes`），probe 现有 `masked_fields` 是字符串列表且顺序不同（`query_duration_ms, baton, last_insert_rowid`） | 必须在 `probe_spec.json` 定义规范形（排序后的键名/字段号）并让 G5.12 与冻结集合比对；否则"逐字等于"不可实现 |
| **ITEM-8** | K13-5′ 的"只有当 **F 臂**越界时才可以被引用为候选回归"是报告层的证据权重规则 | §3.5 K13-5′；我复算 rev12 soak 的唯一越界单元是 **C 臂**（E1 0.8969 / E3 0.8557） | 标签仍是 FAIL、`MERGE_ALLOWED` 仍 false，不构成判决放宽；但它是"同一份证据在 rev12 下被判 FAIL"的注脚，必须与 `ATTRIBUTION` 行同时出现，不得单独引用 |
| **ITEM-9** | soak 的 MC 数字仍不可唯一复现（v2 沿用 v1/核验的两组值并给区间） | v2 §6.4 表"0.686（v1 MC）/0.754（核验 MC）"、"0.707/0.724"；两套配方均未写死 | v2 用区间披露是诚实的；但 `revision_11` 内嵌该表时应附"配方未唯一化"的注（与 v1 核验 I-6 同因） |

---

## 8. 无法核验（明确列出，不用推理代替）

1. **v2 的实现级行为**（`check.py`/`legrun.py`/`gate0_b1.py` 实际改完后的 Gate 0-B1、G5.12、
   E13-4′、有效视图是否正确）——rev13 包尚未存在，无法运行；本报告只核验"设计条款在 rev12 代码上
   是否可落地/是否自相矛盾"。
2. **m=480 的真实运行点与 campaign 时长**——需实际重采 Gate 0-B1（24 块）与 16 条 B1 腿（480 样本）；
   v2 的 58 s/腿、+14 min、sd_log 0.0462 都是推导值，**未实测**（R13-7 也未作数字承诺）。
3. **soak 蒙特卡洛的唯一复现**——v1 设计的 MC 配方不完整（v1 核验 I-6 已指出），v2 引用两组值给区间，
   我方**没有**重跑 MC（无法确定"正确配方"，且不属本轮判决所需）。
4. **`mask_response` 在 protobuf 上的逐字节行为**——`hrana.py` 的 proto 掩码函数我读了签名与
   `WireShapeError`，但未对 20 MB 真实 body 跑三方对拍（该证据属 Gate 0-BYTE，rev13 冻结前才产生）。
5. **真实掉电/崩溃语义**——不在本轮范围（与 R37/R72 的记录一致）。
6. **v2 是否"实际执行"过其附录 C 的命令**——我只能复算这些命令的结果（全部复现），不能证明
   设计者当时的执行路径（例如是否在 `rev12/` 里跑过 python）；`rev12/` 下 `__pycache__` 计数现为 0，
   与 v2 §C-8 的自述一致，但这不能排除事后清理。

---

## 9. 需要协调者裁决的升级项

| # | 事项 | 为什么需要协调者 | 建议 |
|---:|---|---|---|
| U-1 | **R13-7 的三处披露**是否按 BLK-1 的修复补进 P13-6′③ 与 H-decisions，还是判定 R13-7 的"三处"为"判据 + 首页 + 逐字件"以外的读法 | 这是裁决文本的硬要求（"缺一即 FAIL"），设计者无权自行解释 | 要求设计 v3 补齐三处；不接受"首页由模板统一打印"的替代 |
| U-2 | **`gate0_b1.py` 的归属**：是 rev13 的改动面（BLK-2），还是 §7.5 的"重采"允许换一个脚本 | 影响"最小改动面"与 Gate 0 证据身份；也影响 literal-consumer 审计的范围 | 明确写入 §9.2 与 §7.1；literal-consumer 审计扩到 producer |
| U-3 | **PMI 的 P1 时间点**（BLK-3）：是"中断时刻快照"还是"检查时刻状态" | R13-4 只授权"落盘字段 + 五项合取"，未授权"槽位必须为空"这种与重跑冲突的形式 | 要求把 P1 限定到 attempt 快照，并补一条"重跑后 P1 如何仍可判"的条款；否则 PMI 作废（R13-4 原文允许） |
| U-4 | **freeze.txt 的 `supersedes_freeze_sha256`**（ITEM-2） | 身份链属于交付物的一部分，是否允许"指向 rev11"需要裁决；我判为错误 | 要求现算 rev12 freeze 的 sha256 并写死 |
| U-5 | **S13-1′ 的 240 下限**（ITEM-3） | "只允许 480"与"240 合法"是两种授权范围；R13-7 只授权 480 | 建议删除 240 下限，或把 S15 改为 `effective in {240,480} and blocks == effective//20` |
| U-6 | **m=480 的样本量与 §6.2 的 sd_log 0.0462** 是否要在第一条腿之前用真实 Gate 0-B1（24 块）复测后再冻结 | R13-7 说"sd_log/真实运行点须由实际 campaign 复算" | 建议把"Gate 0-B1 24 块实测 sd_log"列为冻结前置，但不改功率门槛 |

---

## 10. 结论

- **B-1 / B-2 / B-4 / B-5 闭合成立**：删除 `NP-FRAME`、八项 span 表、空 blob 过滤的集合相等、
  七字段 + 五等式跨产物锚，都在 rev12 的落盘文件与代码上逐条复算通过，负例方向正确，
  未引入未授权的判决语义改动。
- **B-3 只闭合到 PARTIAL**：前缀兼容机制可实施，但 consumer 清单漏 `gate0_b1.py:38-41`，
  Gate 0-B1 无法按设计重采（BLK-2）。
- **9 条裁决落实、R13-7 未落实**：三处双向披露缺 P13-6′③ 与 H-decisions（BLK-1）。
- **新增 1 条结构性缺陷**：PMI 的 P1 与 P4 互斥（BLK-3）。
- **未发现隐藏放宽**；唯一的放宽方向是 m=480，v2 已自披露，但披露面不足（BLK-1 使其无法作为
  合法授权记录）。
- **11 个独立复算项全部执行**：前缀锚（1,246 B 的更正成立）、B1 七组、soak 16 腿 + single_leg_driver、
  probe×raw 20/84、E13-4′（85/0/361）、PMI 落盘字段（0.193 s / 42 s）、H1 与 X1 形状、
  m=480 消费点、零新增 `NP-*`、B-5 可判定性、v1 三处复算错的处置——全部有命令与输出。
- 因此 **DESIGN_VERDICT: FAIL / BLOCKERS: 3 / READY_TO_IMPLEMENT: no**。

---

### 附：本报告使用的全部只读命令（可重跑）

```bash
# 身份与边界
git rev-parse HEAD; git rev-parse --abbrev-ref HEAD; git status --porcelain | wc -l
wc -lc <每个输入文件>; shasum -a 256 <每个输入文件>

# A1/A2
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "…（见 §5 D-1）"

# B1
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF' …（tm10/p50/p75 + metrics 差 + appends/syncs）EOF

# soak
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF' …（E1/E2/E3/R + leave-one-out + per-leg sd）EOF

# probe × raw
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF' …（每 key 唯一参考值 + (a) 回放 + H1 形状）EOF

# E13-4'
git log --first-parent --reverse --format='%H %h %s' -- <rel_ledger> | wc -l
git cat-file -s 04ccf49c:<rel_ledger>; git cat-file -s 9f3576a7:<rel_ledger>
git merge-base --is-ancestor 04ccf49c 068b66e2

# PMI
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF' …（created_at / 首末审计 / 42 s / 五谓词）EOF

# 代码锚点
grep -n '…' rev12/checks/check.py rev12/legs/scripts/{legrun.py,check_invariants.py,gate0_b1.py} \
      rev12/scripts/selfcheck.py rev12/legs/scripts/aggregate.py
sed -n '…' <上述文件>
```
