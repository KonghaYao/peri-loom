# r84 rev12 dry-run negative controls (inherited rev10 + rev12 additions)

baseline verdict: `PASS`  |  controls satisfied: **28/28** (`17/17` inherited + `11/11` rev12)

| # | control | expected check | check status | verdict | message |
|---|---|---|---|---|---|
| N01 | delete one execute entry (JSON) | G5.8 | FAIL | FAIL | `125 timed sample(s) break the entry invariant: ["f1-json-a-r1-1: ['execute 0 != request_entries 2 - close 1']", "f1-json-a-r1-1: ['execute 0 != reques` |
| N02 | replace the execute entry with an error entry (B1) | G5.8 | NOT_PROVEN | FAIL | `60 sample(s) carry the platform error-entry signature (execute entries replaced by type=error entries): ["b1-json-c-r1-1: ['error 1 != 0']", "b1-json-` |
| N03 | duplicate one execute entry | G5.8 | FAIL | FAIL | `125 timed sample(s) break the entry invariant: ["f1-json-a-r1-2: ['execute 2 != request_entries 2 - close 1']", "f1-json-a-r1-2: ['execute 2 != reques` |
| N04 | request_entries self-satisfying bypass (rev9 write) | G5.8 | FAIL | FAIL | `125 timed sample(s) break the entry invariant: ["f1-json-c-r1-1: ['request_entries 1 != 2']", "f1-json-c-r1-1: ['request_entries 1 != 2']", "f1-json-c` |
| N05 | meta.stamp removed | G6.6 | FAIL | NOT_PROVEN(NP-VOID) | `1 leg(s) carry a missing/mismatched stamp: ['l1-json-c-r1-1: meta.json.stamp missing criteria_sha256; meta.json.stamp missing criteria_commit']` |
| N06 | meta.stamp differs from leg.txt | G6.6 | FAIL | NOT_PROVEN(NP-VOID) | `1 leg(s) carry a missing/mismatched stamp: ["l1-json-c-r1-2: criteria_sha256: leg.txt 'f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56f` |
| N07 | leg.txt stamp key misplaced | G6.6 | FAIL | NOT_PROVEN(NP-VOID) | `1 leg(s) carry a missing/mismatched stamp: ['l1-json-f-r1-1: leg.txt missing freeze_tree']` |
| N08 | LEDGER rows out of order | G6.9 | FAIL | NOT_PROVEN(NP-VOID) | `ledger start_utc is not strictly monotonic: ['f1-json-f-r1-1 (2026-11-09T17:51:54+00:00) <= f1-json-f-r1-2 (2026-11-09T17:52:04+00:00)']` |
| N09 | LEDGER misses the last row | G6.8 | FAIL | NOT_PROVEN(NP-VOID) | `LEDGER content anchors disagree: ["1 legs have no ledger line: ['x1s-json-f-r2-4']"]` |
| N10 | LEDGER carries an unknown leg | G6.8 | FAIL | NOT_PROVEN(NP-VOID) | `LEDGER content anchors disagree: ["1 ledger lines name unknown legs: ['l1-json-c-r1-99']"]` |
| N11 | protobuf mask flattened to the top level (defect F) | G5.7 | FAIL | FAIL | `125 span/accounting problems: ['f1-protobuf-a-r1-1: duration spans 0 != expected execute entries 1', 'f1-protobuf-a-r1-1: duration spans 0 != expected` |
| N12 | protobuf span outside the closed field set | G5.7 | FAIL | FAIL | `250 span/accounting problems: ["f1-protobuf-c-r1-1: span keys outside the closed set: ['field-3-varint']", 'f1-protobuf-c-r1-1: duration spans 0 != ex` |
| N13 | cursor structural step count wrong (defect G) | G5.7 | FAIL | FAIL | `20 span/accounting problems: ['h1-json-cursor-c-r1-1: structural step count 2 != request batch steps 1', 'h1-json-cursor-c-r1-1: structural step count` |
| N14 | one of the 40 thresholds edited | G1.7 | FAIL | NOT_PROVEN(NP-VOID) | `1 line mismatches / 1 value mismatches: ['x1_throughput_floor: line 2422 moved/changed (\'"x1_throughput_floor": 0.91,\')', 'x1_throughput_floor: crit` |
| N15 | plan.txt port edited | G1.9 | FAIL | NOT_PROVEN(NP-VOID) | `1 frozen file(s) drifted from check-pins.json frozen_files: ['legs/plan.txt: 04a6c5a94ea10b6b/86/3663 != pin d8f35529361e361b/86/3663']` |
| N16 | drivers.sha256 edited | G1.9 | FAIL | NOT_PROVEN(NP-VOID) | `1 frozen file(s) drifted from check-pins.json frozen_files: ['legs/drivers.sha256: 5d353cacc9fda065/29/2899 != pin 8c99e7d8df4de6f7/29/2898']` |
| N17 | a LEDGER row pinned to the wrong commit | G6.10 | FAIL | NOT_PROVEN(NP-VOID) | `per-leg ledger commit window violated: ['f1-json-a-r1-1: committer time 2026-11-09T18:05:39+00:00 not in [2026-11-09T17:51:36+00:00, 2026-11-09T17:51:` |
| N18 | delete | G6.8=FAIL | - | - | `G6.8=FAIL` |
| N19 | delete | G6.8=FAIL | - | - | `G6.8=FAIL` |
| N20 | delete | G3.7=NOT_PROVEN G3.8=FAIL G3.9=NOT_PROVEN | - | - | `G3.7=NOT_PROVEN G3.8=FAIL G3.9=NOT_PROVEN` |
| N21 | delete | G1.13=FAIL | - | - | `G1.13=FAIL` |
| N22 | rewrite | G6.16=FAIL | - | - | `G6.16=FAIL` |
| N23 | create | G2.13=FAIL | - | - | `G2.13=FAIL` |
| N24 | rewrite | G5.7=FAIL | - | - | `G5.7=FAIL` |
| N25 | rewrite | G6.19=FAIL (clean PASS) | - | - | `G6.19=FAIL (clean PASS)` |
| N26a | rewrite | G2.17=FAIL verdict=NOT_PROVEN(NP-VOID) | - | - | `G2.17=FAIL verdict=NOT_PROVEN(NP-VOID)` |
| N26b | create | G2.17=FAIL G6.14=FAIL verdict=NOT_PROVEN(NP-VOID) | - | - | `G2.17=FAIL G6.14=FAIL verdict=NOT_PROVEN(NP-VOID)` |
| N26c | delete | G2.17=FAIL G6.8=FAIL verdict=NOT_PROVEN(NP-VOID) | - | - | `G2.17=FAIL G6.8=FAIL verdict=NOT_PROVEN(NP-VOID)` |
