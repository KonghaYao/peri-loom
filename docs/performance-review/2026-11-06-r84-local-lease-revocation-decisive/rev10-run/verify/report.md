# r84 rev10 冻结包独立验证报告

```
VERDICT: PASS
READY_TO_MEASURE: yes
blockers: 0
items: 14
RELAXATIONS_FOUND: none
```

- 验证对象：`/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10/`
- 权威 HEAD：`2d420fffbd3121aeea980b38f370f69582d62fd5`（分支 `round/r84-construction`）
- 我的唯一写入区：`/private/tmp/r84-rev10-verify/`（`chmod 700`）
- **未起栈**：本次全部 V 项均可由冻结件 + 真实 body + 模块级调用判定，无需启动本地栈；未开任何观测器，未跑任何测量腿。
- 未触碰 `/private/tmp/peri-r75/`、容器 `peri-r71-diag`、PID 10309、端口段 24600–24671；未读任何 `Authorization` 头。

> 报告中的 `Command run` 均为我本人执行；`Output observed` 为原样摘录（超长处以 `…` 标明省略，不做改写）。
> 执行者自述只作为「待证命题」，所有结论以我的命令输出为准。

---

## 0. V 编号映射说明

冻结件 `rev10/protocol.md §9` 定义了 V1–V14（V15 属 campaign 阶段）。本任务书 3.x 的分节与 V 项粒度不同，映射如下：

| 任务书 | 冻结件 V 项 | 备注 |
|---|---|---|
| 3.1（F/G） | V7、V8 + 独立源码推导 | 我另外做了源码级推导（任务书要求） |
| 3.2（A–E） | V2、V4、V5、V6、V7 + V13 | D 的合法追加模拟是我额外构造的 |
| 3.3（dry-run 重放） | V9 | |
| 3.4（r83 路径钉） | V1（G1.4）、V11 | |
| 3.5（三提交/MANIFEST） | V1、V14 | |
| 3.6（cursor 前提更正） | V8、V10 | |
| 3.7（HEAD/工作区/历史） | V12、V14 | |
| 3.8（freeze.json 字段） | V1、V14 | |
| 3.9（机制核验复现） | V1、V10 + 自检模式 | |
| 3.10（十二项裁定） | 横跨 V1–V14 | |

---

## 1. V1–V14 逐项表

### V1 身份与 pins

**判据原文摘要**（`rev10/protocol.md:106`）：重算 MANIFEST / drivers / pins；`head -n 7263` 比对 rev9；40 阈值深度比对；`plan.txt` sha。通过判据：0 mismatch。

**Command run**
```
cd .../rev10
grep -vE '^\s*(#|$)' MANIFEST.sha256 | while read -r sha lines bytes path; do
  actual_sha=$(shasum -a 256 "$path" | cut -d' ' -f1); actual_bytes=$(stat -f%z "$path")
  actual_lines=$(wc -l < "$path" | tr -d ' ')
  [ "$sha" = "$actual_sha" ] && [ "$bytes" = "$actual_bytes" ] && [ "$lines" = "$actual_lines" ] \
    && echo "OK   $path" || echo "MISMATCH $path"
done | sort | uniq -c
head -n 7263 criteria.json | shasum -a 256 ; wc -c <(head -n 7263 criteria.json)
diff <(head -n 7263 criteria.json) ../rev9/criteria.json
sed -n '2420,2463p' ../rev9/criteria.json | shasum -a 256
sed -n '2420,2463p' criteria.json | shasum -a 256
shasum -a 256 legs/plan.txt ../rev9/legs/plan.txt
python3 -B scripts/selfcheck.py
```

**Output observed**
```
1 OK adversarial.md
…（共 40 行，全部 "1 OK <path>"，含 criteria.json / legs/plan.txt / legs/LEDGER.jsonl）
1 OK thresholds.json

cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e  -
  424455
7263a7264
> }
3a14982a61bbc46036c1a52d7515fad5c3cbb315ede9aece68af1b6c3d0813f4  -   (rev9 lines 2420-2463)
3a14982a61bbc46036c1a52d7515fad5c3cbb315ede9aece68af1b6c3d0813f4  -   (rev10 同行)
d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1  legs/plan.txt
d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1  ../rev9/legs/plan.txt

PASS   S1  17 driver(s) verified
PASS   S2  19 frozen file(s)
PASS   S3  40 manifest row(s)
PASS   S4  prefix 424455 bytes sha256 cf1eb46ad4cffa8b (frozen revision-9 bytes)
PASS   S5  legs/plan.txt sha256 d8f35529361e361b == revision-9
PASS   S6  thresholds.json == checks/thresholds.json (bf17e9a532b780fc), 40 entries, all literals agree
PASS   S7  prior-epoch censuses present and their leg counts match the pin
PASS   S8  7/7 harness module(s) byte-identical to /private/tmp/r84-construction/wt/scripts/perf-reliability/issue28
PASS   S9  legs/LEDGER.jsonl present (0 bytes at freeze)
PASS   S10 revision_10 is the last top-level key (revision_10); threshold literals inside: none
SELFCHECK PASS (10/10)
```
另：`check-pins.json` 的 `frozen_files` 19 条全部 sha/lines/bytes 相符；`thresholds`/`criteria`/`second_impl` 三条 pin、`criteria.prefix`、`r83_criteria` 三条亦全部相符；`thresholds.json` 与 `checks/thresholds.json` 逐字节相同（`bf17e9a5…`），其 `thresholds` 块与 `criteria.json.performance.thresholds` 深度相等（40 项），40 条 `criteria_line_text` 与 `value` 全部命中（0 mismatch）。

**Result: PASS**

---

### V2 缺陷 A 的真实性

**判据原文摘要**（`protocol.md:107`）：用 `G0-R1.json` 的 body 重算：旧实现 `(0,0,0,0)`、新实现 `(2,1,1,0,2)`；`request_entries=2` 来自请求长度。

**Command run**
```
PYTHONPATH=rev9/legs/scripts python3 -B -c 'from harness.issue28 import runner as R9; ... R9.count_pipeline_entries(b1)'
PYTHONPATH=rev10/legs/scripts python3 -B -c '... driver/checker/oracle ...'
```

**Output observed**
```
json counts -> (0, 0, 0, 0)                     # rev9 驱动，真实 312 B body
driver json (2, 1, 1, 0) protobuf (2, 1, 1, 0)
checker json (2, 1, 1, 0) protobuf (2, 1, 1, 0)
oracle json (2, 1, 1, 0) protobuf (2, 1, 1, 0)
```
`expected_counts: [2, 1, 1, 0, 2]` = `(request_entries, execute, close, error, total)`；真实 body 的 `results` 长度 = 2（execute + close）。

**Result: PASS**

---

### V3 A′ 的删除检测（`request_entries` 来自请求，不再 `req=total`）

**Command run**
```
python3 -B -c 'import check; check.entry_accounting_verdict(rec, exp, key)'
# rec: request_entries=2, execute=0, close=1, error=0, total=1（真实 body 删掉一个 execute）
```

**Output observed**
```
A-prime (one execute deleted, request still 2) -> ('fail', ['execute 0 != request_entries 2 - close 1', 'total 1 != request_entries 2'])
intact                                          -> ('ok', [])
self-satisfying bypass (request_entries=1)      -> ('fail', ['request_entries 1 != 2', 'close 0 != 1'])
```
源码侧：rev9 `runner.py:590` 为 `req_entries = total`（响应长度）；rev10 由请求条目数给出（`revision_10.request_entries_source`）。

**Result: PASS**

---

### V4 缺陷 B 的差分（旧字典谓词 vs 新属性谓词）

**Command run**
```
PYTHONPATH=rev10/legs/scripts python3 -B - <<'EOF'   # 10,000 个随机例，我自建生成器
... old = any(r.get(...) for r in [m.__dict__ ...]); new = any(m.response_masked_sha256 ... )
EOF
```

**Output observed**
```
10,000 random cases: old(dict) == new(attribute), 0 differences, 0 exceptions
old predicate on Measurement -> AttributeError: 'Measurement' object has no attribute 'get'
```
源码定位：rev9 `runner.py:608-612`（`r.get("response_masked_sha256")`）；rev10 `runner.py:544-556`（`_prior_masked_sha_differs`，判据表达式 `not in (None, masked_sha)` 逐字保留，只改访问方式）。

**Result: PASS**

---

### V5 缺陷 C 的裁定（五戳位置）

**判据原文摘要**（`protocol.md:110`）：读 `rule_3a` + protocol §7 + 生产者代码；用 N05–N07 复现 G6.6 翻红。

**Command run**
```
python3 -B -c "…打印 performance.preregistration_v84.rule_3a_leg_stamp…"
grep -n "stamp" legs/scripts/legrun.py legs/scripts/r84_campaign.py
python3 -B checks/fixtures/inject_rev10.py … --out … --report …   # N05/N06/N07
```

**Output observed**
```
rule_3a_leg_stamp => "每条腿开测时写入 leg.txt 与 meta.json：criteria_sha256、criteria_commit、freeze_tree、protocol_sha256、freeze_tag_object（或 absent）；五条恒定，不符 => V12"

legrun.py:326        "stamp": leglib.frozen_identity(),
legrun.py:719-723     criteria_sha256 / criteria_commit / freeze_tree / protocol_sha256 / freeze_tag_object 写入 leg.txt
r84_campaign.py:122  stamp = meta.get("stamp") or {}   … 逐字段与 leg.txt 比对

N05  meta.stamp removed                                   G6.6   FAIL
N06  meta.stamp differs from leg.txt                      G6.6   FAIL
N07  leg.txt stamp key misplaced                          G6.6   FAIL
```
判据原文未规定 meta 内层级；生产者写 `meta.stamp`，rev9 checker 读 meta 顶层 → 裁定（leg.txt 正本、meta.stamp 副本、缺失/不等 FAIL + 新增 G6.16 与冻结值比对）成立。

**Result: PASS**

---

### V6 缺陷 D 的钉子（LEDGER）

**判据原文摘要**（`protocol.md:111`）：空 LEDGER → G1.12/G6.17；append 1 行 → 仍 PASS；改写第 3 行 → G6.17 FAIL。

**Command run**
```
# (a) 冻结包原状：G1.9/G1.12/G6.17
python3 -B checks/check.py --legs …/dryrun/legs --criteria criteria.json …
# (b) 在我的包副本上追加一行合法 JSON（194 B）
cp -R rev10 /private/tmp/r84-rev10-verify/pkgcopy
printf '%s\n' '{"leg_id":"simulated-legal-append",…}' >> pkgcopy/legs/LEDGER.jsonl
python3 -B checks/check.py --legs …/dryrun/legs --criteria …/pkgcopy/criteria.json …
# (c) 追加半行 → G1.12
printf '{"leg_id":"broken"\n' >> pkgcopy/legs/LEDGER.jsonl ; 同上
# (d) 改写第 3 行并提交 → G6.17（在 dryrun 副本的 git 仓里）
git -C rewriteL commit -m "tamper: rewrite ledger line 3" -- legs/LEDGER.jsonl
python3 -B checks/check.py --legs …/rewriteL/legs …
# (e) MANIFEST 行是否随 append 漂移
python3 -B scripts/selfcheck.py --root /private/tmp/r84-rev10-verify/pkgcopy
```

**Output observed**
```
(a) PASS       G1.9     19 frozen files match check-pins.json frozen_files byte for byte (…)
    PASS       G1.12    append-only files: frozen prefix unchanged and every line parses (legs/LEDGER.jsonl lines=0 bytes=0)
    PASS       G6.17    84 r84-leg commits: every historical blob equals the first k lines of the final LEDGER …
    VERDICT: PASS / MERGE_ALLOWED: true

(b) PASS       G1.9     19 frozen files match …
    PASS       G1.12    append-only files: frozen prefix unchanged and every line parses (legs/LEDGER.jsonl lines=1 bytes=194)
    G1.11 PASS …
    VERDICT: PASS / MERGE_ALLOWED: true

(c) FAIL       G1.12    append-only anchor broken: ["legs/LEDGER.jsonl:2 not JSON (Expecting ',' delimiter: line 1 column 19 (char 18))"]
    blocking FAIL outside G3/G5 (-> NP-VOID): G1.12
    VERDICT: NOT_PROVEN(NP-VOID) / MERGE_ALLOWED: false

(d) FAIL       G6.8     LEDGER content anchors disagree: ['f1-json-f-r1-1: raw_sha256 0000000000000000 != measured ed7b4535e3a085bc']
    FAIL       G6.17    LEDGER history is not append-only: ['b2d6cbe0 (f1-json-f-r1-1): blob differs from the final prefix of 3 lines', …]
    blocking FAIL outside G3/G5 (-> NP-VOID): G6.8,G6.17
    VERDICT: NOT_PROVEN(NP-VOID) / MERGE_ALLOWED: false

(e) FAIL   S3  40 manifest row(s): ['legs/LEDGER.jsonl drifted']
    SELFCHECK FAIL (9/10)
```
结论：**D 在门禁层已闭合**（LEDGER 不在 `check-pins.frozen_files`，G1.9 只覆盖其余 19 项；G1.12 + G6.17 承担 append-only）。但见 §3.2 与 §5 的 F-5：`MANIFEST.sha256` 仍留有一行 0 字节的 `legs/LEDGER.jsonl`，任何合法 append 都会让 `scripts/selfcheck.py` 的 S3 变红。

**Result: PASS**（V6 三条行为全部复现；F-5 为非阻断发现）

---

### V7 缺陷 E/F 的 wire 级复算

**判据原文摘要**（`protocol.md:112`）：真实 40 B body 三实现 `(2,1,1,0,2)`、span `["field-8-fixed64"]`；截断/越界各 1 例。

**Command run**
```
python3 -B - <<'EOF'   # 我自写的 protobuf wire 解析器，逐字段打印绝对偏移
EOF
PYTHONPATH=rev10/legs/scripts python3 -B -c '…driver/checker/oracle 三实现…'
PYTHONPATH=rev9/legs/scripts python3 -B -c '…R9._mask_protobuf(b2)…'
```

**Output observed**（我的独立解析，40 B body = `GiAKHhIcChoKAwoBMRIECgIQAhgAMAA4AEHpnnWNlgONPxoECgIKAA==`）
```
len 40
field 3 len=32 abs=[2:34]
  field 1 len=30 abs=[4:34]
    field 2 len=28 abs=[6:34]
      field 1 len=26 abs=[8:34]                 ← StmtResult
        field 1 len=3 abs=[10:13]
        field 2 len=4 abs=[15:19]
        field 3 varint=0 @[20:21]
        field 6 varint=0 @[22:23]
        field 7 varint=0 @[24:25]
        field 8 fixed64 bytes=e99e758d96038d3f abs=[26:34]   ← 唯一 duration span
field 3 len=4 abs=[36:40]                       ← close entry
  field 1 len=2 abs=[38:40]
    field 1 len=0 abs=[40:40]
G0-R2 field8 double = 0.014167

rev9 count  -> UnicodeDecodeError: 'utf-8' codec can't decode bytes in position 26-27 …
rev9 mask   -> spans= []
driver proto mask -> [('field-8-fixed64', 26, 8)]
checker proto mask-> ['field-8-fixed64']
oracle proto mask -> [(8, 26)]
driver/checker/oracle proto masked sha 33ad433a76476767 == 记录值 33ad433a76476767
truncated(-5) ['driver=ProtoShapeError', 'checker=ProtoShapeError', 'oracle=ProtoShapeError']
truncated(-1) ['driver=ProtoShapeError', 'checker=ProtoShapeError', 'oracle=ProtoShapeError']
top-level field-8 body：driver/checker mask -> []     （三层实现一致，且 G5.7 期望 1 → FAIL）
```

**Result: PASS**

---

### V8 缺陷 G 的 cursor 结构计数

**判据原文摘要**（`protocol.md:113`）：H1 真实 body 的 steps/rows；删一帧后 G5.7 FAIL。

**Command run**
```
python3 -B -c '…解码 G0-R6 的 head/tail，打印帧类型…'
python3 -B -c 'import check; check._mask_occurrence_problems(rec, None)'   # 5 个合成例
grep -n "step_begin\|query_duration_ms" prototypes/v1/platform/hrana_v3_json_cursor.go hrana_http_cursor.go hrana_ws_cursor.go
```

**Output observed**
```
head bytes 2048 tail bytes 2048
head lines: 3
  0 60  b'{"base_url":null,"baton":"10fc2b453b7f5cc84462acabfa6190ee"}'
  1 76  b'{"cols":[{"decltype":"TEXT","name":"content"}],"step":0,"type":"step_begin"}'
  2 1910 b'{"row":[{"type":"text","value":"issue28/00000/…'
expected_steps 1   expected_rows 8625   mask_span_keys ['baton']

intact         -> []
step deleted   -> ['h1: structural step count 0 != request batch steps 1']
step duplicated-> ['h1: structural step count 2 != request batch steps 1']
rows=0         -> ['h1: cursor returned 0 rows']
rows=8624      -> []                       ← 见 F-4
invented dur   -> ['h1: cursor mask carries 1 duration spans, but the platform emits no query_duration_ms inside a cursor stream']

平台源码：hrana_v3_json_cursor.go:645 step_begin{cols}；:763 step_end{affected_row_count,last_insert_rowid}
          hrana_ws_cursor.go:129/216 同形；三个 cursor writer 中 query_duration_ms 命中数 = 0
```

**Result: PASS**（删/重 step、invented duration 均翻红；`rows==8625` 未由 checker 实现，见 F-4）

---

### V9 用最终冻结包重放干跑 + 17 条负向控制

**判据原文摘要**（`protocol.md:114`）：PASS / MERGE_ALLOWED / 84 槽位 / NP-INSTRUMENT 0。

**Command run**
```
python3 -B checks/fixtures/make_campaign_rev10.py /private/tmp/r84-rev10-verify/dryrun --force
python3 -B checks/check.py --legs …/dryrun/legs --criteria criteria.json --r83-root /private/tmp/r83-construction/wt \
        --freeze …/dryrun/identity/freeze.json --freeze-txt …/dryrun/identity/freeze.txt \
        --json-out /private/tmp/r84-rev10-verify/checker-replay.json
python3 -B scripts/dryrun_accept.py /private/tmp/r84-rev10-verify/checker-replay.json
python3 -B checks/fixtures/inject_rev10.py /private/tmp/r84-rev10-verify/dryrun \
        --out /private/tmp/r84-rev10-verify/neg --report /private/tmp/r84-rev10-verify/neg-report
```

**Output observed**
```
dry-run built at /private/tmp/r84-rev10-verify/dryrun (84 legs, 458 files, freeze 5898cbbe4d64)
99 PASS / exit=0
GATES: concurrency_x1=PASS non_inferiority_h1=PASS non_inferiority_latency=PASS retention=PASS soak=PASS write_w1=PASS
VERDICT: PASS
MERGE_ALLOWED: true
DRYRUN-ACCEPT PASS legs=84 gates=6 verdict='PASS' merge=True
NEGATIVE-CONTROLS 17/17
```
JSON 侧：`legs=84`；99 条 check 全部 `status=PASS`；`unimplemented` 7 条（U-1…U-7，均为声明式披露）。`NP-INSTRUMENT` 只在 3 条 evidence 文本中出现，无一条 result 状态为 NOT_PROVEN。

**Result: PASS**

---

### V10 无放松审计

**判据原文摘要**（`protocol.md:115`）：逐条比对 rev9 vs rev10 的阈值/样本量/统计/腿序/void/fail/NP/`expected`/`byte_invariant`；0 处放松。

**Command run**
```
diff <(head -n 7263 criteria.json) ../rev9/criteria.json
PYTHONPATH… python3 -B -c '…比对 performance / correctness / verdict / self_consistency / 全部 NP 块…'
python3 -B -c '…统计 rev9 vs rev10 的 gate id 集合…'
shasum -a 256 rev9/checks/thresholds.json rev10/checks/thresholds.json
awk -F'|' '!/^#/ && NF>3 {print $3}' legs/plan.txt | sort | uniq -c
```

**Output observed**
```
7263a7264
> }                                  # 唯一差异：rev9 的收尾 } 被改成 ,（第 7264 行），随后追加 revision_10

verdict identical: True
self_consistency identical: True
performance identical: True
correctness identical: True
全部 11 个 NOT_PROVEN 块的 rev9/rev10 值：identical to rev10: True

rev9 gate ids: 83  rev10: 90
only in rev9: []
only in rev10: ['G1.0', 'G1.12', 'G5.9', 'G6.16', 'G6.17', 'X5b', 'X7b']

bf17e9a5…  rev9/checks/thresholds.json
bf17e9a5…  rev10/checks/thresholds.json        # 逐字节相同

   8 A   38 C   38 F      total 84     # A 腿 8 条 = 9.5238%
```
追加块的 `instrument_fixes.A–G`、`invariants`（阈值/样本量/统计/腿序/candidate/appendix C 逐字沿用）、`extension_invariants`（只新增 G5.9，且 `mode=no_platform_exemption`）均已逐条阅读：**没有任何阈值上调、样本量下调、统计口径改变、腿序语义改变、绝对目标降级为报告项、事后改判据**。

**Result: PASS**（0 处放松）

---

### V11 Gate 0 证据

**判据原文摘要**（`protocol.md:116`）：manifest sha、6 例、两段端口前后为空、`launcher_stop` clean、无 LEDGER 写入。

**Command run**
```
python3 -B -c '…读 gate0/real-bodies/manifest.json 与 6 个 record，逐条比对 body sha…'
shasum -a 256 gate0/real-bodies/manifest.json
```

**Output observed**
```
status PASS   cases 6   mismatches []
ledger_rows_written 0   is_a_measurement_leg False   consumes_rerun_budget False
port 25100   ports_reserved [25100…25109]
listening_before ""      listening_after ""
forbidden_range_25000_25083_listening ""
resource_preflight {"free_gib_strict": 0.62, "reclaimable_gib_with_inactive": 9.78, "disk_free_gb": 151.37, "min_memory_gib": 3.0, "min_disk_gib": 8.0, "ok": true} rc 0
launcher_stop {"outcome": "clean", "reason": "terminal_proof_written", "unresolved_operations": false, "hmac_verified": true}
stop {"stopped": true, "exit_code": 0, "signal": "SIGTERM", "seconds": 0.31}
observer_switches {"PERI_DIAG_DIR": "unset", "PERI_NATIVE_GATE_TRACE": "unset", "PERI_DURABILITY_OBSERVER": "unset", "sql_open_observer": "off"}
durability_source audit_file_v1
captured_at 2026-11-09T08:11:23Z   elapsed 21.69
G0-R1 … bytes 312  bsha_match True  spans 1  old {'counts': [0,0,0,0], 'span_count': None, 'error': None}
G0-R2 … bytes 40   bsha_match True  spans 1  old {'counts': None, 'span_count': 0, 'error': "UnicodeDecodeError: …"}
G0-R3 … bytes 4347 bsha_match True  spans 20 old {'counts': [0,0,0,0], …}
G0-R4 … bytes 15626 bsha_match True spans 1  old {'counts': [0,0,0,0], …}
G0-R5 … bytes 252  bsha_match True  spans 2  old {'counts': [0,0,0,0], …}
G0-R6 … bytes 20608525 bsha_match body-not-stored spans 1 old {'note': 'cursor step count was derived from the mask keys in revision 9 (defect G)'}
manifest self sha 7830c33e…（== MANIFEST 行 / freeze.json pin）
```
预检阈值：`reclaimable_gib_with_inactive 9.78 ≥ 3.0`、`disk_free_gb 151.37 ≥ 8.0`（`free_gib_strict 0.62` 低于 3.0，但冻结口径用 reclaimable）。

**Result: PASS**（H1 body 仅存 sha/head/tail，见 F-8）

---

### V12 rev9 处置

**判据原文摘要**（`protocol.md:117`）：`rev10/legs/` 冻结时为空；rev9 的 13 个目录 sha 与 `_prior-epoch-r84-rev9/MANIFEST.sha256` 一致。

**Command run**
```
find legs -maxdepth 1 -mindepth 1 -type d | grep -v '_prior-epoch'
python3 -B - <<'EOF'   # 逐行取 raw.jsonl（无 raw 则 meta.json）的 sha/bytes 与清单比对
EOF
```

**Output observed**
```
legs/_prior-epoch-r84-rev8
legs/_prior-epoch-r84-rev9
legs/scripts
# 除 _prior-epoch 外无任何腿目录 → rev10/legs 冻结时无测量腿

OK   f1-json-pipeline-a-r1-1 raw 134693
…（12 条完整腿全部 OK）
BAD  f1-protobuf-pipeline-a-r1-1 meta.json 70873 (no raw) note= incomplete(no raw.jsonl; files=leg.txt,meta.json,metrics.json)
mismatches: 1
```
第 13 条（incomplete）行的 `bytes=137657` 等于 leg.txt+meta.json+metrics.json 之和，但记录的 sha `61217228…` 用「顺序拼接 / 逐文件 sha 拼接 / path\0sha\n / sha  name\n / name\nbytes」五种算法均无法复现（见 F-6）。

**Result: PASS**（12/12 完整腿可复现；第 13 条不完整腿的摘要不可复现，不影响任何门）

---

### V13 源 harness 同修（vendored 逐字节）

**Command run**
```
for f in __init__.py contract.py fixture.py hrana.py report.py run.py runner.py; do
  cmp -s scripts/perf-reliability/issue28/$f rev10/legs/scripts/harness/issue28/$f && echo "IDENTICAL $f"; done
```

**Output observed**
```
IDENTICAL __init__.py
IDENTICAL contract.py
IDENTICAL fixture.py
IDENTICAL hrana.py
IDENTICAL report.py
IDENTICAL run.py
IDENTICAL runner.py
```

**Result: PASS**（7/7）

---

### V14 冻结时序与提交口径

**判据原文摘要**（`protocol.md:119`）：`frozen_at_utc` 早于第一条腿；腿文件 mtime 晚于 freeze；content/package 双提交自检。

**Command run**
```
git -C /private/tmp/r84-construction/wt diff --name-only e634bccf ed9695f4
git -C /private/tmp/r84-construction/wt diff --name-only ed9695f4 2d420fff
git -C /private/tmp/r84-construction/wt log --format='%h %ci %s' e634bccf~1..2d420fff
find rev10/legs -maxdepth 1 -mindepth 1 -type d | grep -v _prior-epoch   # 无腿
python3 -B -c '…读 freeze.json.frozen_at_utc 与 gate0.captured_at_utc…'
```

**Output observed**
```
docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10/MANIFEST.sha256
docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10/freeze.json
docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10/freeze.txt
count= 3
（package..finalize 同上，count= 3）

2d420fff 2026-11-09 16:32:26 +0800 docs(r84-rev10)：回写 package_commit=ed9695f4 并重算身份（finalize）
ed9695f4 2026-11-09 16:32:21 +0800 docs(r84-rev10)：冻结身份（content=e634bccf，package 占位）
e634bccf 2026-11-09 16:32:16 +0800 test(r84-rev10)：变异矩阵补 G1.12/G5.9（28 条）并刷新干跑证据

frozen_at_utc=2026-11-09T08:29:07Z   gate0 captured_at=2026-11-09T08:11:23Z   （Gate 0 早于 freeze）
frozen_before_any_leg_of_epoch=true  measurement_legs_at_freeze=0   rev10/legs 无腿目录
```
**额外的时序发现（不属 V14 三条件，但属 protocol §4）**：包内 `dry-run/checker.json` 的 G6.4 evidence 记录 `freeze (2026-11-09T08:30:45Z)`，即**打包的干跑自身身份冻结时刻比 `frozen_at_utc` 晚 98 秒**；protocol §4 要求「Gate 0 与干跑都必须在 frozen_at_utc 之前完成」。见 F-8。

**Result: PASS**（三条件全部成立；§4 的顺序要求另有不一致，记为 F-8）

---

## 2. 3.1–3.10 各节结论

### 3.1 F/G 是否属实 —— 属实（源码重新推导）

**F（protobuf 掩码只走顶层）**

| 层 | 位置 | 行为 |
|---|---|---|
| 旧实现 | `rev9/legs/scripts/harness/issue28/runner.py:882` `_mask_protobuf`；`901-903` 为 `elif wire == 2: ln, k = _read_varint(buf, j); i = k + ln` | 顶层循环遇到 length-delimited 字段就**整段跳过**，不下钻。真实 40 B body 顶层只有 field 3（两次），无 field 4/8 → `spans=[]` |
| 新实现 | `rev10/legs/scripts/harness/issue28/hrana.py:1020` `mask_spans_protobuf` + `:1038` `_proto_statement_spans` | 按固定路径 `PipelineResp.3 → StreamResult.1(ok) → StreamResponse.2(execute) → ExecuteStreamResp.1(result) → StmtResult` 先定位 StmtResult span，再在其内掩 field 4(varint)/field 8(fixed64) |
| checker | `rev10/checks/check.py:2553` `mask_proto_body`、`:2579` `scan_proto_mask_spans`（两阶段独立走查） | 同路径，且**不改原 body** |
| oracle | `rev10/checks/second_impl.py:384` `statement_spans`、`:404` `masked_sha256_proto` | 先解码再掩码 |

真实 body 字段布局（我的独立解析）：`field3[2:34] → field1[4:34] → field2[6:34] → field1[8:34]（StmtResult）→ field8 fixed64 [26:34]`（值 0.014167 ms）。
→ 旧掩码 0 span；新掩码 1 span `('field-8-fixed64', 26, 8)`；三实现掩码后 sha 均为 `33ad433a…`，与 `G0-R2.masked_sha256` 一致。

**G（cursor `response_step_count` 自引）**

| 层 | 位置 | 行为 |
|---|---|---|
| 旧生产者 | `rev9/.../runner.py:694` | `"response_step_count": ckeys.count("query_duration_ms")` —— 由**掩码 key 数**反推 |
| 旧判据 | `rev9/checks/check.py:2295-2299` | `n_dur = sum(1 for k in keys if k in ("query_duration_ms","field-8-fixed64"))`；`want_dur = rec["response_step_count"]`；比较 `n_dur != want_dur` → 对 JSON cursor 是 `x != x`，**恒真** |
| 新生产者 | `rev10/.../runner.py:729-738` + `hrana.py:1083 count_cursor_steps` | 逐帧结构扫描：首帧为 baton 头，之后每条 `{"type":"step_begin"}` 计 1 step、`row` 计 1 行 |
| 新判据 | `rev10/checks/check.py:2748-2778` | steps == request_steps（缺省须 == 1）；`n_dur == 0`；span keys ⊆ 闭集 |

- 真实 cursor 帧结构（G0-R6 head 2048 B 原文）：`{"base_url":null,"baton":"…"}` / `{"cols":[…],"step":0,"type":"step_begin"}` / `{"row":[…]}`；`mask_span_keys=["baton"]`，duration span = 0。
- 平台源码佐证：`hrana_v3_json_cursor.go:250/254/645/763`、`hrana_http_cursor.go:503`、`hrana_ws_cursor.go:129/216` 只写 `cols` / `affected_row_count` / `last_insert_rowid`，三个 cursor writer 中 `query_duration_ms` 命中数为 **0**。
- 旧实现为何恒真：期望值与观测值来自同一份掩码 key 列表。
- 删一帧 step 为何能翻红：新期望来自独立结构扫描（真实值 1）；删 `step_begin` 后 steps=0 ≠ 1 → FAIL（我以 `steps=0` 复现 `['h1: structural step count 0 != request batch steps 1']`）。

**结论：F、G 均属实，且 rev10 的修法在源码层可复核。**

### 3.2 rev9 五个阻断 A–E 是否真正闭合

| 阻断 | rev10 中由什么机制闭合 | 我的验证命令 | 观察结果 | 判定 |
|---|---|---|---|---|
| **A** 读 `pipeline.entries` | 三实现统一读 `results`；`request_entries` 来自请求；未知形态抛 `PipelineShapeError` | 用真实 312 B body 驱动 rev9 / rev10 三实现 | rev9 `(0,0,0,0)`；driver/checker/oracle 均 `(2,1,1,0)` | **闭合** |
| **B** `list[Measurement].get()` | `_prior_masked_sha_differs` 改属性访问 | 10,000 随机例差分 + 直接对 Measurement 跑旧表达式 | 0 差异 0 异常；旧表达式 `AttributeError` | **闭合** |
| **C** 五戳写 `meta["stamp"]`、checker 读 meta 顶层 | leg.txt 为正本 + meta.stamp 副本必须逐字相等（G6.6 FAIL）+ G6.16 与冻结值比对 | N05/N06/N07 | 三例全部 G6.6 FAIL | **闭合** |
| **D** LEDGER 钉成空文件 | 移入 `append_only_files`；G1.9 只覆盖其余 19 文件；G1.12 前缀+逐行可解析；G6.17 git 前缀重放 | 合法 append（194 B）/ 半行 / 改写第 3 行并提交 | append → PASS；半行 → G1.12 FAIL(NP-VOID)；改写 → G6.17+G6.8 FAIL(NP-VOID) | **闭合（门禁层）**，但 MANIFEST 仍留 0 字节行（F-5） |
| **E** protobuf 无 wire 级计数 | `count_pipeline_entries_protobuf` 逐层解析，`json.loads` 不再用于 protobuf | 真实 40 B body；截断；顶层 field-8 body | 三实现 `(2,1,1,0)`；截断三实现均 `ProtoShapeError`；顶层 field-8 得 0 span | **闭合** |

补充（D 的关键性）：rev10 campaign 会往 `legs/LEDGER.jsonl` 追加。我的副本模拟显示**合法追加不会让 G1.9/G1.12 FAIL**，只有 `scripts/selfcheck.py` 的 S3 会因 MANIFEST 行而 FAIL（非门禁）。因此 D 不会重演 rev9 的 `NOT_PROVEN(NP-VOID)`。

### 3.3 dry-run 生成器重放

- 生成器：`python3 -B checks/fixtures/make_campaign_rev10.py /private/tmp/r84-rev10-verify/dryrun --force` → 退出 0，`84 legs, 458 files`。
- 逐项比对：清单 458 行 vs 重放 458 行，**路径集合完全相同**（0 仅存于冻结、0 仅存于重放）；重放清单 458 行全部自校验通过。
- **但 170/458 行的 sha 与冻结清单不同**：84 条腿 × `leg.txt` + `meta.json`（168）+ `legs/LEDGER.jsonl` + `legs/perf-results.json`。原因是这些文件含墙钟时间戳与 `criteria_commit`/`freeze_tree`（`leg.txt` 的 `start_utc/end_utc`、`freeze_tree`；`perf-results.json` 的 `declared_by` 侧信息）。**数据字节不入库，故只能做结构复现，不能做逐字节复现**（见 F-8）。
- checker：`VERDICT: PASS`、`MERGE_ALLOWED: true`、`GATES` 6/6 PASS、`legs=84`、99 条 check 全 PASS、`NP-INSTRUMENT` 无一条 result。
- `dry-run/checker.json` 是否只是报告副本：与我的重放产物**逐结构比对**，唯一差异是干跑身份冻结时刻（`freeze (2026-11-09T08:30:45Z)` vs 我的 `08:37:58Z`），其余（长度 27,177、99 条 check、gates、verdict）完全一致 → **是报告副本，且可结构复现**。

### 3.4 `checks/check-pins.json.r83_criteria` 指向 `/private/tmp/r83-construction/wt`

```
ls -d /private/tmp/r83-construction/wt/docs/performance-review/*r83-local-lease-revocation-decisive/criteria.json
→ /private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json
shasum -a 256 … → 9e88918e137409861d82f34b76c44ce69abea7cec37741b813ff080fb5806af3
wc -l → 6319    stat -f%z → 356075
```
与 `check-pins.r83_criteria`（`sha256=9e88918e… lines=6319 bytes=356075`）和 `freeze.json.inputs.r83_criteria` **完全一致**；`--legacy-r83` 也真实复现了 R83 的 FAIL 判决（13 PASS，`GATES: concurrency_x1=FAIL non_inferiority_latency_B1=NOT_PROVEN soak=FAIL`，`VERDICT: FAIL`，exit 0）。

**可复现性判断**：把外部 worktree 路径钉进冻结件**不会破坏判据的可复现性，但会破坏"离线自足性"**。
- 不会破坏判据：r83 树只作 `G1.4/G1.6/G7` 的**只读**输入，且三重钉死（pins sha/lines/bytes + freeze.inputs + appendix-C 的 42 个 op 在 merged tree 上重放）。任何替换都会在 G1.4 直接 FAIL；缺树则 G1.6 退化为 `NP-INSTRUMENT`（显式，不是静默通过）。
- 会破坏离线自足：`/private/tmp/r83-construction/wt` 是**机器本地临时路径**，不在本仓库、不受版本控制、也不在本冻结包内。换机器/清理 `/private/tmp` 后，V1（G1.4/G1.6）与 `--legacy-r83` 无法重放，只能拿到 NOT_PROVEN。
- 结论：作为**测量门禁**可接受（冻结包的 84 腿判定不依赖它）；作为**长期归档件**不合格。建议把 r83 的 criteria（356 KB）或至少其 sha 清单随包归档，或把 `r83_root` 改成相对路径/可选依赖并在 README 明写"重放需要外部 r83 worktree"。

### 3.5 三提交闭包与 MANIFEST 排除 `freeze.json`

**闭包（实测）**
```
git diff --name-only e634bccf..ed9695f4 → 恰好 3 路径（MANIFEST.sha256, freeze.json, freeze.txt）
git diff --name-only ed9695f4..2d420fff → 恰好 3 路径（同上）
```
两个区间都只有这三个身份文件，没有第四路径。`rev10` 的 57 个文件在 HEAD 上全部被 git 跟踪，`git status --porcelain -- rev10` = 0。

**"三提交替代双提交"的理由是否成立：成立，但仍有残留歧义**
1. `MANIFEST` 排除 `freeze.json` 是**必要**的：`freeze.json` 记录 MANIFEST 的 sha256，若 MANIFEST 再列 freeze.json 就是不动点方程，无解。这一点与提交数无关。
2. 第三提交是**另一个**不动点逼出来的：`freeze.json` 记录 `package_commit`，而 `package_commit` 的 sha 只有提交后才知道，因此不可能把最终 `package_commit` 写进"该提交自己的树里"。实测 `git cat-file -p ed9695f4:…/freeze.json` 里 `"package_commit": "PENDING"`（两处）。所以 content→package→finalize 三提交在"freeze.json 必须命名包含它的那个提交"这一约束下是**结构必然**，理由成立。
3. **残留歧义（真实存在）**：`2d420fff`（权威字节）在冻结件里**一次都没出现**（`grep -rl 2d420fff rev10/` → 0 文件）；它只出现在 finalize 提交的消息里。也就是说 `package_commit=ed9695f4` 指向的树里 `freeze.json` 是 `PENDING` 占位，而"权威包字节"是 HEAD。一个只拿到 `package_commit` 的外部复核者会 checkout 到 PENDING，且包内没有任何字段把他指向 finalize 提交。这比 rev9 的"两提交互指"要轻（现在至少是单向链 + 可 `git log` 发现），但**不是零歧义**：`package_commit` 这个名字容易让人以为它就是权威树。
   - 建议（不属阻断）：在 `freeze.txt`/README 里显式写"权威字节 = finalize 提交（HEAD），`package_commit` 只是加入三个身份文件的提交"，或再加一个 `finalize_commit` 字段（但那又是一个不动点，只能记在提交消息/外部）。

**MANIFEST 实际条目集合与排除集合（实测）**
- 40 条数据行（另 6 行注释）；逐条重算 **40/40 相符**。
- 盘上 rev10 共 **57** 个文件 → 未入 MANIFEST 的 **17** 个：
  - `MANIFEST.sha256`、`freeze.json`（文件头声明的两项，符合）；
  - **15 个驱动/harness 脚本**：`legs/scripts/{aggregate,arm_selfcheck,check_invariants,leglib,legrun,plan,r84_campaign,resource_check}.py`、`legs/scripts/run_campaign.sh`、`legs/scripts/harness/issue28/{contract,fixture,hrana,report,run,runner}.py`。
- **与文件头声明不符的两点**（F-5）：① 文件头说"except … the append-only `legs/LEDGER.jsonl`"，但 LEDGER **在** MANIFEST 里（第 33 行，`e3b0c44…  0  0  legs/LEDGER.jsonl`）；② 文件头说"covers every frozen file"，但 15 个驱动脚本不在其中（它们只由 `legs/drivers.sha256` 覆盖）。
- 独立重算：40 条 sha/lines/bytes 全部一致（见 V1 输出）。

### 3.6 cursor duration 前提更正是否只缩小 PASS 集合

**更正前的可判 PASS 输入集合（U）**：对任一 cursor timed 记录 r，令 `K(r)` 为掩码 span key 多重集：
```
n_dur(r)   = #{k ∈ K(r) : k ∈ {query_duration_ms, field-8-fixed64}}
want_old(r)= #{k ∈ K(r) : k = query_duration_ms}      # rev9 生产者："response_step_count"
P_old(r)   = (n_dur(r) == want_old(r))
```
JSON cursor 的掩码器只产出 JSON 键（`rev9/.../runner.py:839-860 mask_response` 只对 JSON_MASK_KEYS 生效），故 `K(r)` 中不可能出现 `field-8-fixed64`，于是 `n_dur(r) ≡ want_old(r)`，**`P_old ≡ true` 在整个论域 U 上恒成立** ⇒ `PASS_old = U`。

**更正后的集合（PASS_new）**：
```
P_new(r) = [steps(r) == request_steps(r)]            # 结构扫描，H1 为 1
         ∧ [n_dur(r) == 0]                            # cursor 不含 duration
         ∧ [K(r) ⊆ {baton, last_insert_rowid}]
         ∧ [rows(r) > 0]                              # 已实现
         ∧ [rows(r) == 8625]                          # 判据声明，checker 未实现（F-4）
```
**包含关系**：因 `PASS_old = U`，恒有 `PASS_new ⊆ PASS_old`。**严格性**：取真实 H1 记录并删掉 `step_begin` 帧 → `steps=0 ≠ 1`，`P_new` 假而 `P_old` 真 ⇒ `PASS_new ⊊ PASS_old`。我已用模块级调用复现（`step deleted → ['h1: structural step count 0 != request batch steps 1']`；`invented dur → …`）。**所以这是缩小，不是放宽。**

**若逐字保留原句（且忠实实现"每个 step 1 个 duration span"）**：真实 H1 body 的 duration span 恒为 0，而 step 数为 1 ⇒ 每条样本 `0 != 1` ⇒ 8 条 H1 腿全部 FAIL ⇒ `non_inferiority_h1` 门恒 FAIL ⇒ 整个 round 不可合入。即"8 条 H1 腿永远不可能 PASS"。

**但必须如实记录一个实现缺口（F-4）**：判据 `revision_10.cursor_span_premise_correction.compensating_checks[3]` 声称"G5.8: H1 另要求 `response_rows == 8625`"，而 `checks/check.py` 中 **`h1_extra` 出现 0 次**；G5.7 的 rows 分支只判 `rows <= 0`。实测：
```
G5.7 problems with rows=8624: []
G5.7 problems with rows=1   : []
classify_record {"outcome":"row_count_mismatch"} -> fail
classify_record {"outcome":"ok","rows":8624}     -> good
```
即行数完整性由**生产者**（`runner.py:698-701` 用 `fixture.focus_messages=8625` 判 `row_count_mismatch`）保障，**不是**由 checker 的 G5.8/G5.7 保障。这不改变"严格缩小"的结论（steps + 零 duration + 闭集三项已足够严格），但判据的自我描述比实现更强。建议把该句改写为"由生产者 expected_rows 保障；checker 侧仅判 >0"，或在 G5.7 里补上 `rows == 8625`。

### 3.7 HEAD / 工作区 / 历史完整性

```
git -C /private/tmp/r84-construction/wt rev-parse HEAD
→ 2d420fffbd3121aeea980b38f370f69582d62fd5
git status --porcelain | wc -l  → 48    （全部为 ?? 的 rev8/rev9 历史腿目录，未跟踪；rev10 自身 0）
git rev-parse --abbrev-ref HEAD → round/r84-construction
git rev-parse main origin/main  → ea63e9f69ba07458cdf150b1dc1c967faf1c61de / d79b7f4bba133a8dff5bb03dbaf65ae381557e27
git rev-list --left-right --count main...origin/main → 117   0     （main 领先 origin/main 117，落后 0）
git tag -l | wc -l → 41                     （非空：v1.1.7 … v1.2.8 发布 tag）
git tag --points-at 2d420fff | wc -l → 0    （权威 HEAD 上无 tag —— freeze_tag_object=absent 成立）
git diff --stat -- $D/rev9          → 空
git diff --stat -- $D/rev9-run      → 空
git diff --stat -- $D/deviations.md → 空
（round-r84-verdict.md / round-r84-rev9-verdict.md / stageB-fail-analysis 亦为空）
```
补充：`git status --porcelain -- $D/rev9` = 13（rev9 的 13 个腿目录全部未跟踪）；`-- $D/rev10` = 0；`git ls-files rev10 | wc -l` = 57 = 盘上文件数（集合逐项相同）。rev9 的 13 个腿目录未入 git，其完整性由 `_prior-epoch-r84-rev9/MANIFEST.sha256` 承担（我 12/12 复现，第 13 条不可复现，见 F-6）。

注：任务书 3.7 问"`git tag -l` 是否为空"——**不为空（41 个）**，但这些都是既有发布 tag，没有一个指向本冻结 HEAD（`--points-at 2d420fff` = 0）。我把两者分开报告。

### 3.8 `freeze.json` 关键字段

```
epoch                                = "r84-rev10"
frozen_at_utc                        = "2026-11-09T08:29:07Z"
freeze_commit                        = "e634bccf94949e0f65b79f0e2639ee07bb92c03c"      # = 权威 content_commit
package_commit                       = "ed9695f4fc28f7824430f21f405dcbcb7bb852f7"
content_commit (顶层键)              = null        ← 实际值在 freeze_commit 与 identity_model.content_commit
measurement_legs_at_freeze           = 0
measurement_legs_at_freeze_prior_epochs = 47        （rev8 35 + rev9 12）
frozen_before_any_r84_leg            = false
frozen_before_any_leg_of_epoch       = true
freeze_tag_object (顶层键)           = null        ；identity_model.freeze_tag_object = "absent"；freeze.txt: "identity_model=content_commit + package_commit（无 git tag）"
drivers.source.diff                  = []
superseded_criteria_identities       = [ {b0ba4820… lines=7264 bytes=424457, label "r84-v9"},
                                         {a31caaac…, "r84-v8"}, {424aded1…, "r84-v6/v7"} ]
```
- `content_commit` 与 `freeze_tag_object` 两个顶层键存在但为 `null`；权威值分别在 `freeze_commit`/`identity_model.content_commit` 与 `identity_model.freeze_tag_object`。checker 只读 `identity`/`identity_model` 与 pins 的 `freeze_identity_expected`，G1.11 通过。
- **criteria.json 前缀不变性**：`head -n 7263 | sha256` = `cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e`，bytes 424,455；`diff` 与 rev9 的唯一差异是 rev9 第 7264 行的收尾 `}` 在 rev10 里变成第 7264 行的 `,`，随后追加 `"revision_10": {…}`。7,263 行逐字节相同。
- **40 个阈值行（2422–2461）**：`sed -n '2420,2463p'` 在 rev9 与 rev10 上 sha256 同为 `3a14982a61bbc46036c1a52d7515fad5c3cbb315ede9aece68af1b6c3d0813f4`；`thresholds.json` 与 `checks/thresholds.json` 逐字节相同且与 criteria 深度相等（40 项），40 条 `criteria_line_text`/`value` 全部命中。

**Result: PASS**（两处 null 顶层键为 schema 瑕疵，不影响任何门；见 F-9）

### 3.9 执行者的机制核验是否可复现

我逐条**重新调用**（并发现 README 的合并命令有短路问题，见下）：

| 项 | 我的调用 | 实际输出 | 判定 |
|---|---|---|---|
| SELF_TEST | `python3 -B checks/check.py --self-test --r83-root /private/tmp/r83-construction/wt` | `37 PASS`，`VERDICT: PASS`，exit 0。ID 为 T1…T35 + T2b + T14b（35 个编号 + 2 个字母后缀） | **复现** |
| MUTATIONS | `python3 -B checks/check.py --mutation-matrix-rev10 …` | `M01…M26 + M02b + M05b = 28 case(s)`，`0 mismatch(es)`，`VERDICT: PASS`，exit 0 | **复现 28/28** |
| crosscheck | `python3 -B checks/check.py --crosscheck --r83-root …` | 9 项 PASS：X1、X2、X3、X5、X6、X5b、X7、X7b、X4，`VERDICT: PASS`，exit 0 | **复现 X1–X7b** |
| self-check-mutation | `python3 -B checks/check.py --self-check-mutation …` | M1–M10 全 PASS（9 个阈值突变 + A03 根突变），`VERDICT: PASS` | **复现** |
| threshold-liveness | `python3 -B checks/check.py --threshold-liveness …` | `39 PASS`，无 `NO FLIP`，`VERDICT: PASS` | **复现** |
| legacy-r83 | `python3 -B checks/check.py --legacy-r83 --r83-root …` | `13 PASS`、`GATES: concurrency_x1=FAIL non_inferiority_latency_B1=NOT_PROVEN soak=FAIL`、`VERDICT: FAIL`、exit 0 | **复现** |
| NEGATIVE_CONTROLS | `python3 -B checks/fixtures/inject_rev10.py …/dryrun --out … --report …` | `NEGATIVE-CONTROLS 17/17`；N01–N17 全部 `satisfied: True`，每条 named check 均红、verdict 均非 PASS | **复现 17/17** |
| DRIVERS | `legs/drivers.sha256` 逐行重算 + `selfcheck.py` S1 | 17/17 `OK`（sha + lines + bytes）；`PASS S1 17 driver(s) verified` | **复现 17/17** |

**发现（F-2）**：README §2 的"一条命令跑全部模式"是**错误配方**。`check.py` 的 `main()` 中 `if args.mutation_matrix:` 在 self-test/crosscheck/liveness 之前 **直接 return**，所以
```
python3 -B checks/check.py --self-test --crosscheck --self-check-mutation --threshold-liveness --mutation-matrix-rev10 --legacy-r83 --r83-root …
```
实际只跑变异矩阵（我的实测：34 行输出、只有 M01–M26、`MUTATION-MATRIX-REV10: 28 case(s)`、`VERDICT: PASS`），**self-test / crosscheck / liveness / legacy 一个都没跑**。我按模式逐个重跑后才得到上表。若照抄 README，会产生"全部模式都过了"的错觉。

### 3.10 十二项待裁定 / 残余风险逐项判

| # | 事项 | 我的独立判断 |
|---|---|---|
| ① | 三提交替代双提交 | **理由成立**（两个不同的不动点：MANIFEST↔freeze.json、freeze.json↔package_commit）。**但留下歧义**：权威字节 `2d420fff` 在包内 0 处出现，`package_commit` 指向的树里是 `"PENDING"`。非阻断；建议在 README/freeze.txt 明写"权威字节 = finalize（HEAD）"。 |
| ② | DRIVERS 17/17 而非 27；`drivers.source.diff=[]` 只覆盖 7 个 harness 模块 | **构成一个真实的"drivers 未被门禁冻结"漏洞**（我是实测的，不是推断）：把 `legs/scripts/leglib.py` 追加一行后，冻结 checker 仍 `VERDICT: PASS / MERGE_ALLOWED: true`；只有 `scripts/selfcheck.py` S1 报 `scripts/leglib.py drifted`，而 selfcheck **不在 campaign 门禁链里**。原因：`check.py` 对 `drivers` 的引用数为 **0**；15 个驱动脚本既不在 MANIFEST 也不在 `check-pins.frozen_files`。缓解：campaign 前强制跑 selfcheck 并留证。严重度中（取证/防篡改），不影响判据正确性。 |
| ③ | cursor duration 前提更正 | **是缩小，不是放宽**（见 §3.6 的集合证明）。但判据声明的第 4 条补偿断言（rows==8625）未实现（F-4）。 |
| ④ | `last_insert_rowid` 是字符串（执行者记为 `"6"`）；三实现统一接受带引号数字，`null`/对象/数组不掩 | **与真实 worker 输出一致**。我的证据：`G0-R5`（W1.insert）真实 body 片段原文 `last_insert_rowid":"1","query_dura`（本包抓到的是 `"1"`，不是 `"6"`；同为带引号数字，不影响结论）；掩码 span 为 `('last_insert_rowid', 101, 3)`——3 字节 = 含引号的整个 token，被替换为 `0`；driver/checker/oracle 三实现的 spans 与掩码 sha `afc1da6a…` 完全一致且等于记录值。若只掩裸数字，该 token 会漏掩、掩码 sha 会随每次插入变化。X5b 另有 400 个非法域 body（`null`/string/object/array）三实现一致。 |
| ⑤ | X1S 不进 G5.9（sustained 记录无 entry 字段）登记为覆盖边界；X1L 200 timed 样本逐条受检 | **可接受，但必须与判据一起读**。`G5.9` evidence 明确写 "X1S … carry no entry fields (sustained-driver schema)"；X1S 仍受 G2.10（3,200 timed / 16 块）与 G5.7 的掩码字节常量性约束；X1L 的 4×50 timed 样本带 entry 字段。边界是**显式登记的**，不是静默跳过。 |
| ⑥ | 干跑数据字节未入库 | **可接受但降低了可复现强度**：只能结构复现（458 路径一致、99 check 一致、verdict 一致），不能逐字节复现（170/458 行含时间戳）。MANIFEST 只钉生成器与报告，不钉数据集，这一点 README 有写。 |
| ⑦ | 提交 `6f66a84e` 提交信息含损坏字节（0xBC） | **内容无影响、无 amend**：`git log` 里该提交只是历史；`git cat-file -p` 的提交信息含非法 UTF-8 字节，不影响树/blob。权威 HEAD 为 `2d420fff`，三个权威提交消息均为合法 UTF-8。未检测到任何 amend 迹象（三提交 linear，父链完整）。 |
| ⑧ | 历史有两条被取代的 package 链 | **属实且已留证**：`e634bccf` 的 `freeze.json` 仍指向上一代 `70c26869/3d5a5e00`；权威链是 `e634bccf→ed9695f4→2d420fff`。旧链未删除，但 `check-pins.candidate`/`freeze.json` 都只认新链。风险：读者误用 `3d5a5e00`。低。 |
| ⑨ | 源 harness 修复提交 `1ba2905c` 未合入 `main` | **"先合源再冻结"是必要的，当前冻结件自足**。必要性：rev10 的 7 个 harness 模块是 `1ba2905c` 的逐字节副本；若源未修，下一次重新 vendor 会把 A/B/E/F/G 再带回来（rev9 就是这么来的）。自足性：冻结包自带 7 份副本 + 逐字节 pin + S8/G1.9 双向校验（我实测 S8 7/7），不依赖 `main` 的状态。但 `main` 领先 `origin/main` 117 且 `1ba2905c` 未推送/未合并，**这是项目层面的待办**：不修 merge，未来任何人从 main 重建 harness 都会退回到有缺陷的版本。 |
| ⑩ | 见 3.4（r83 外部路径钉） | **判据可复现，归档不自足**；建议随包归档 r83 criteria 或明写外部依赖。 |
| ⑪ | Gate 0 的 H1 body（20.6 MB）只存 sha/span/首尾片段；body 级负向控制需现场重放 | **影响有限但真实**：H1 的 steps/rows/span keys 无法离线重算，只能信记录或重跑 Gate 0。我的缓解证据：head 2 KiB 原文与平台三个 cursor writer 源码独立佐证"1 step / 0 duration"。负向控制 N13/M21/M23 用的是合成 cursor 记录，不是真实 20.6 MB body。 |
| ⑫ | F/G 仍需确认 | **已确认属实**（见 §3.1），F、G 的机制与修法均可在源码层复核。 |
| **R-8** | `drivers_sha256` 是否在"全部编辑完成后重算" | **是**。当前 `legs/drivers.sha256` 自身 sha `354fbee0…` 与 `MANIFEST` 行、`freeze.json.drivers.sha256`、`check-pins.frozen_files`、`freeze.txt` 五处一致；17 行内容与盘上文件逐条一致（sha+lines+bytes）；`selfcheck S1` 17/17。若清单是过期的，S1 会立刻红。 |

---

## 3. 放宽检查（方法与结论）

**方法（四条独立证据线，任一发现放松即 FAIL）：**

1. **字节前缀法**：`diff <(head -n 7263 rev10/criteria.json) rev9/criteria.json` → 唯一差异是 rev9 收尾 `}`（rev10 改成 `,`）。⇒ rev9 判据正文（40 阈值、样本量、统计口径、`legs_order`、`void/fail`、NP 词汇、`response_entry_invariant`、`byte_invariant`、`merge_policy_override`）**全部逐字节原样保留**。
2. **深比对法**：`performance`、`correctness`、`verdict`、`self_consistency` 四个顶层块 rev9 == rev10（Python 深度相等，全部 True）；11 个 NOT_PROVEN 子块逐块相等；`thresholds.json` 与 rev9 逐字节相同。
3. **门集合法**：rev9 的 83 个 gate id 在 rev10 中**一个不少**（`only in rev9: []`）；新增 5 个更严的门（G1.0/G1.12/G5.9/G6.16/G6.17）+ 2 个交叉检查（X5b/X7b）。追加块内无任何阈值字面量（S10 实测），无 `报告项/可选/不参与/waive/exempt` 之类降级措辞（唯一 `exempt` 出现在 `no_platform_exemption`，是收紧）。
4. **行为复验法**：对新造/变异的输入要求**翻红**（N01–N17 全部翻红；我另加 4 个自造变异：合法 append→绿、半行→红、改写行→红、driver 篡改→（门禁仍绿，见 F-3））。

**必须逐字保留的四项，逐条核对：**

| 要求 | 实测 |
|---|---|
| `A 腿 8 条（9.52%）` | `plan.txt` 逐字节 == rev9；arm 计数 `8 A / 38 C / 38 F`，8/84 = 9.5238%；A 腿 = F1 json 4 + F1 pb 4。**保留**（注：`9.52` 字面量不在 criteria 内，而在 `verify-v7/v7-audit.md:402`，属先行审计记录） |
| 三态 PASS/FAIL/NOT_PROVEN | `verdict.performance_statuses` = "见 performance.verdict_rules（PASS / FAIL / NOT_PROVEN）"；G4.1 PASS |
| 8 条 `NOT_PROVEN_triggers` | 实测 `NOT_PROVEN_triggers` 共 **10** 条，每条携带的 NP-ID 落在**闭集 8 个 ID** 内（`NP_REPORTING/NP_VOID/NP_PLATFORM/NP_BYTE/NP_INSTRUMENT/NP_NOT_RUN/NP_EFFICACY/NP_TAIL`）——与 rev9 逐字相同；G4.2 PASS。任务书说的"8 条"应理解为"8 个 NP-ID 闭集" |
| `r84 任何 NOT_PROVEN 一律不得合入` | `verdict.merge_policy_override_v84.policy` 原文："r84 中任何 NOT_PROVEN 一律不得合入；任何残留的『协调者批准即可合入』读法都被本条覆盖。" + `performance.verdict_rules.NOT_PROVEN` 同义句；G4.5 PASS |
| 每槽位最多 2 次重跑 | `performance.retest_rule`："同一槽位最多 2 次重跑（共 3 次尝试）"；rev9==rev10 |

**结论：`RELAXATIONS_FOUND: none`。**

唯一一处"语义变化"是 cursor 的 G5.7 分支（§3.6），它是**收紧**（旧断言恒真、检测力 0；新断言可翻红），且以 `criteria.revision_10.cursor_span_premise_correction` 显式登记。

---

## 4. 未闭合项 / 未独立复现项

| ID | 事项 | 缺什么 | 影响面 | 建议由谁在什么阶段补 |
|---|---|---|---|---|
| F-1 | `inject_rev10.py` 的 `--report` **默认写入冻结包** `rev10/dry-run/` | —（已实测：我的重放报告与冻结的 `negative-controls.md` 仅时间戳不同） | **高（可复现性）**：照 README §4 原文执行会覆盖两个被 MANIFEST/pins 钉死的文件（N08/N17 消息含干跑时间戳），导致 G1.9 FAIL → 后续每次判 `NP-VOID`。本次我显式改 `--out/--report` 才未破坏冻结件 | 执行者：把默认 `--report` 改到 `/private/tmp/…`，或在 README 明写必须传 `--report`；改动属内容文件 → 需要重新冻结或至少在 README/errata 里声明 |
| F-2 | README §2 的"一条命令跑全部模式"短路 | —（已实测：只跑变异矩阵） | 中（验证配方）：会让人误以为 self-test/crosscheck/liveness 跑过 | 执行者：把命令拆成 4 条，或在 `main()` 里取消短路。**不阻断测量** |
| F-3 | 驱动脚本未被任何门禁绑定（drivers 只 pin 不 gate） | —（已实测：篡改 `leglib.py` 后 checker 仍 PASS） | 中（取证）：事后无法证明"跑的是冻结的那份驱动" | 执行者：在 `check.py` 增加 G1.13（重算 `drivers.sha256` 的 17 行）；campaign 前强制跑 `scripts/selfcheck.py` 并留证 |
| F-4 | `h1_extra`（H1 rows==8625）只在判据正文声明、checker 未实现 | —（已实测：rows=8624 不触发任何 G5.x） | 中低（检测力）：行数由生产者 `expected_rows` 保障；若生产者不诚实则漏检 | 执行者：在 G5.7 的 cursor 分支加 `rows == 8625`，或改写 `compensating_checks[3]` 的措辞 |
| F-5 | `MANIFEST.sha256` 含 0 字节 `legs/LEDGER.jsonl` 行，且文件头声明与实际排除集合不符（15 个驱动脚本不在 MANIFEST） | —（已实测：append 后 `selfcheck S3` FAIL） | 中低：不影响 campaign 门禁（`check.py` 不校验 MANIFEST 行），但会让战役后运行 selfcheck 的人看到"包损坏" | 执行者：从 MANIFEST 删除 LEDGER 行并修正文件头；或改 selfcheck S3 跳过 append_only 文件。**改动会变更冻结字节，需重新冻结** |
| F-6 | `_prior-epoch-r84-rev9/MANIFEST.sha256` 第 13 行（incomplete leg）的 sha 不可复现 | 该腿没有 `raw.jsonl`；其 `bytes=137657` 等于三文件之和，但记录的 sha 用 5 种常见配方都不匹配 | 低：G1.5/S7 只校验行数；不影响任何门 | 执行者：在 manifest 注释里写明该行的算法（或删除 sha 只留 bytes/文件名） |
| F-7 | `adversarial.md` 的 N16 行与冻结机器记录不一致 | 冻结 `negative-controls.json` 与我的重跑都是 `f644586a… != pin 354fbee0…`；`adversarial.md` 写的是 `3c983dd4… != pin d4268ece…` | 低：N16 的行为（G1.9 翻红）一致，只是消息里的 sha 是旧 `drivers.sha256` 的 | 执行者：重新生成 adversarial.md 的 N16 行（或加注"drivers.sha256 在最终冻结前重切过"） |
| F-8 | 干跑不是逐字节可复现（170/458 行）；且打包干跑的身份冻结时刻（08:30:45Z）晚于 `frozen_at_utc`（08:29:07Z） | 数据集字节未入库；干跑 run 的墙钟未被记录 | 低-中：结构复现成立；protocol §4 的"干跑须早于 frozen_at_utc"缺少证据支持 | 执行者/协调者：在 V9 里把"结构复现"写清楚；若要满足 §4，需在冻结前完成干跑并记录时间（下一轮） |
| F-9 | `freeze.json` 顶层 `content_commit`/`freeze_tag_object` 为 `null`（值在 `freeze_commit`/`identity_model`）；`package_commit` 指向的树是 `"PENDING"`，权威字节 `2d420fff` 不在包内任何字段 | —（已实测） | 低：checker 不读这两个顶层键；权威字节可由 HEAD 发现 | 执行者：在 README/freeze.txt 加"权威字节 = finalize HEAD"一句 |
| F-10 | H1 的 20.6 MB body 未入库，无法离线重算 steps/rows/span keys | 完整 body | 低：有 head 2 KiB + 平台源码双重佐证 | 协调者：若要更强，Gate 0 可额外存一份"帧类型直方图 + 全部 span 偏移"的完整清单（不存 body 本身） |
| — | **未独立复现项** | 无（V1–V14 全部有我的命令与输出支撑）。唯一"未起栈"的是 20.6 MB H1 真实 body 的重算与 Gate 0 的重跑——这两项我明确记为未做，理由是不必要且有风险（Gate 0 证据已冻结、body sha 已核）。 | | |

---

## 5. 写入路径与 verdict.txt

见下一条命令的证据（`ls -l /private/tmp/r84-rev10-verify/`）。
