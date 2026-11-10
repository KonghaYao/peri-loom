# adversarial — revision 10 的负向控制（17 条）

每条控制都在干跑数据的**完整副本**（含 git 历史）上注入一处变异，再跑冻结 checker，
要求**指定的检查项**变红且判决不再是 PASS。控制失败本身算 FAIL。

基线：`PASS`；满足：**17/17**。

| # | 注入 | 期望检查 | 实际状态 | 判决 | 首行失败消息 |
|---|---|---|---|---|---|
| N01 | delete one execute entry (JSON) | G5.8 | FAIL | FAIL | `125 timed sample(s) break the entry invariant: ["f1-json-a-r1-1: ['execute 0 != request_entries 2 - close 1']", "f1-json-a-r1-1: ['execute 0 != request_entries ` |
| N02 | replace the execute entry with an error entry (B1) | G5.8 | NOT_PROVEN | FAIL | `60 sample(s) carry the platform error-entry signature (execute entries replaced by type=error entries): ["b1-json-c-r1-1: ['error 1 != 0']", "b1-json-c-r1-1: ['` |
| N03 | duplicate one execute entry | G5.8 | FAIL | FAIL | `125 timed sample(s) break the entry invariant: ["f1-json-a-r1-2: ['execute 2 != request_entries 2 - close 1']", "f1-json-a-r1-2: ['execute 2 != request_entries ` |
| N04 | request_entries self-satisfying bypass (rev9 write) | G5.8 | FAIL | FAIL | `125 timed sample(s) break the entry invariant: ["f1-json-c-r1-1: ['request_entries 1 != 2']", "f1-json-c-r1-1: ['request_entries 1 != 2']", "f1-json-c-r1-1: ['r` |
| N05 | meta.stamp removed | G6.6 | FAIL | NOT_PROVEN(NP-VOID) | `1 leg(s) carry a missing/mismatched stamp: ['l1-json-c-r1-1: meta.json.stamp missing criteria_sha256; meta.json.stamp missing criteria_commit']` |
| N06 | meta.stamp differs from leg.txt | G6.6 | FAIL | NOT_PROVEN(NP-VOID) | `1 leg(s) carry a missing/mismatched stamp: ["l1-json-c-r1-2: criteria_sha256: leg.txt 'f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff' != meta` |
| N07 | leg.txt stamp key misplaced | G6.6 | FAIL | NOT_PROVEN(NP-VOID) | `1 leg(s) carry a missing/mismatched stamp: ['l1-json-f-r1-1: leg.txt missing freeze_tree']` |
| N08 | LEDGER rows out of order | G6.9 | FAIL | NOT_PROVEN(NP-VOID) | `ledger start_utc is not strictly monotonic: ['f1-json-f-r1-1 (2026-11-09T09:16:40+00:00) <= f1-json-f-r1-2 (2026-11-09T09:16:50+00:00)']` |
| N09 | LEDGER misses the last row | G6.8 | FAIL | NOT_PROVEN(NP-VOID) | `LEDGER content anchors disagree: ["1 legs have no ledger line: ['x1s-json-f-r2-4']"]` |
| N10 | LEDGER carries an unknown leg | G6.8 | FAIL | NOT_PROVEN(NP-VOID) | `LEDGER content anchors disagree: ["1 ledger lines name unknown legs: ['l1-json-c-r1-99']"]` |
| N11 | protobuf mask flattened to the top level (defect F) | G5.7 | FAIL | FAIL | `125 span/accounting problems: ['f1-protobuf-a-r1-1: duration spans 0 != expected execute entries 1', 'f1-protobuf-a-r1-1: duration spans 0 != expected execute e` |
| N12 | protobuf span outside the closed field set | G5.7 | FAIL | FAIL | `250 span/accounting problems: ["f1-protobuf-c-r1-1: span keys outside the closed set: ['field-3-varint']", 'f1-protobuf-c-r1-1: duration spans 0 != expected exe` |
| N13 | cursor structural step count wrong (defect G) | G5.7 | FAIL | FAIL | `20 span/accounting problems: ['h1-json-cursor-c-r1-1: structural step count 2 != request batch steps 1', 'h1-json-cursor-c-r1-1: structural step count 2 != requ` |
| N14 | one of the 40 thresholds edited | G1.7 | FAIL | NOT_PROVEN(NP-VOID) | `1 line mismatches / 1 value mismatches: ['x1_throughput_floor: line 2422 moved/changed (\'"x1_throughput_floor": 0.91,\')', 'x1_throughput_floor: criteria 0.91 ` |
| N15 | plan.txt port edited | G1.9 | FAIL | NOT_PROVEN(NP-VOID) | `1 frozen file(s) drifted from check-pins.json frozen_files: ['legs/plan.txt: 04a6c5a94ea10b6b/86/3663 != pin d8f35529361e361b/86/3663']` |
| N16 | drivers.sha256 edited | G1.9 | FAIL | NOT_PROVEN(NP-VOID) | `1 frozen file(s) drifted from check-pins.json frozen_files: ['legs/drivers.sha256: 3c983dd46d5f3d42/23/2295 != pin d4268eceb42cf560/23/2294']` |
| N17 | a LEDGER row pinned to the wrong commit | G6.10 | FAIL | NOT_PROVEN(NP-VOID) | `per-leg ledger commit window violated: ['f1-json-a-r1-1: committer time 2026-11-09T09:30:25+00:00 not in [2026-11-09T09:16:22+00:00, 2026-11-09T09:16:30+00:00)'` |

## 与 rev9 adversarial 的关系

rev8 的 A 系列（A01–A24）是**判据**的对抗项，本轮未改；本文件是**仪器**的对抗项：
rev9 报告的 A（读错结构）、A′（自洽绕过）、C（戳位置）、D（空文件钉）、E/F（protobuf）、
G（自推 step）各有一到多条控制，凡 rev9 能静默通过的路径，这里都必须翻红。

复现：`python3 -B checks/fixtures/inject_rev10.py /private/tmp/r84-rev10-dryrun`

## rev12 状态（2026-11-06）

本表是 **revision 10 的原始记录**，字节保留。rev12 用同一批 17 条控制重跑（布局适配器
`checks/fixtures/inherited_controls_rev12.py`：只把 legs 路径改到 `<root>/<ROUND_DIR>/legs`、
补 `--frame dryrun`，控制定义本身逐字未改；其中 N13 的行选择器随 `Measurement` 记录 schema
从 `record_type == "cursor_timed"` 改为 `kind == "read-cursor" and phase == "timed"`，变异与
期望检查不变，见 `deviations.md` D-44），结果 **17/17**（基线 `PASS`）；另有 11 条 rev12 新增
控制（N18–N26c）**11/11**。合并记录见 `dry-run/negative-controls.{json,md}`。

复现：`python3 -B checks/fixtures/inherited_controls_rev12.py <dryrun-root> --out … --report …`
与 `python3 -B checks/fixtures/inject_rev12.py --run --dry-run-root <dryrun-root> --report …`。
