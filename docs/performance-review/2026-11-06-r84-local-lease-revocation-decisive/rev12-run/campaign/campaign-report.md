# r84 rev12 — 84 腿 campaign 执行报告（execution role）

## Command run / Output observed / Result（预检与解析）

| 命令 | 观察输出 | 结果 |
|---|---|---|
| `resource_check.py` | reclaimable=9.61 GiB、disk=126.09 GB | PASS（≥3.0 / ≥8.0） |
| `baseline_identity.py` | HEAD=3e1ce0caf2a3、main=ea63e9f69ba0、tag=0、tracked=101、dirty=0、pycache=0、ledger=0 B、frozen_all_match=True、ports_clear=True | PASS |
| `parse_plan.py` | 84 腿、端口 25000–25083 连续唯一、分段与预期一致、derived==frozen | PASS |
| `r84_campaign.py --dry-run` | 84 条 `r84-leg:` 消息全部匹配 rule_8 | PASS |

## 84 腿逐腿表

| # | leg_id | scenario | protocol | arm | port | 状态 | p50 ms | p95 ms | rows | 字节 | 不变量 | commit |
|---:|---|---|---|---|---:|---|---:|---:|---:|---:|---|---|
| 1 | `f1-json-pipeline-a-r1-1` | F1.select-1 | json-pipeline | A | 25000 | OK | 0.399 | 0.555084 | 1 | 312 | green | `9f3576a7cc98` |
| 2 | `f1-json-pipeline-c-r1-1` | F1.select-1 | json-pipeline | C | 25001 | OK | 0.310334 | 1.203 | 1 | 312 | green | `4e29faf15281` |
| 3 | `f1-json-pipeline-f-r1-1` | F1.select-1 | json-pipeline | F | 25002 | OK | 0.278125 | 0.34325 | 1 | 312 | green | `9e288debbc57` |
| 4 | `f1-json-pipeline-f-r1-2` | F1.select-1 | json-pipeline | F | 25003 | OK | 0.2955 | 0.442 | 1 | 312 | green | `07bb1879499f` |
| 5 | `f1-json-pipeline-c-r1-2` | F1.select-1 | json-pipeline | C | 25004 | OK | 0.2835 | 0.50975 | 1 | 312 | green | `7ded3dd5d13d` |
| 6 | `f1-json-pipeline-a-r1-2` | F1.select-1 | json-pipeline | A | 25005 | OK | 0.409792 | 0.571083 | 1 | 312 | green | `34f4a08fe45e` |
| 7 | `f1-json-pipeline-f-r2-1` | F1.select-1 | json-pipeline | F | 25006 | OK | 0.275417 | 0.403583 | 1 | 312 | green | `10a6d343b3c1` |
| 8 | `f1-json-pipeline-c-r2-1` | F1.select-1 | json-pipeline | C | 25007 | OK | 0.286375 | 0.531291 | 1 | 312 | green | `f1f48178127b` |
| 9 | `f1-json-pipeline-a-r2-1` | F1.select-1 | json-pipeline | A | 25008 | OK | 0.391375 | 0.476542 | 1 | 312 | green | `36e9b90b5a70` |
| 10 | `f1-json-pipeline-a-r2-2` | F1.select-1 | json-pipeline | A | 25009 | OK | 0.414542 | 0.568375 | 1 | 312 | green | `afa7f42e1f13` |
| 11 | `f1-json-pipeline-c-r2-2` | F1.select-1 | json-pipeline | C | 25010 | OK | 0.337542 | 0.557875 | 1 | 312 | green | `27760e282474` |
| 12 | `f1-json-pipeline-f-r2-2` | F1.select-1 | json-pipeline | F | 25011 | OK | 0.283291 | 0.591958 | 1 | 312 | green | `4c48aae9a875` |
| 13 | `f1-protobuf-pipeline-a-r1-1` | F1.select-1 | protobuf-pipeline | A | 25012 | OK | 0.424042 | 0.575333 | 1 | 40 | green | `d0a966edb59a` |
| 14 | `f1-protobuf-pipeline-c-r1-1` | F1.select-1 | protobuf-pipeline | C | 25013 | OK | 0.281292 | 0.349583 | 1 | 40 | green | `ea0079a25241` |
| 15 | `f1-protobuf-pipeline-f-r1-1` | F1.select-1 | protobuf-pipeline | F | 25014 | OK | 0.291917 | 0.515542 | 1 | 40 | green | `9f1e6680e89b` |
| 16 | `f1-protobuf-pipeline-f-r1-2` | F1.select-1 | protobuf-pipeline | F | 25015 | OK | 0.289125 | 0.394083 | 1 | 40 | green | `15b304f0adde` |
| 17 | `f1-protobuf-pipeline-c-r1-2` | F1.select-1 | protobuf-pipeline | C | 25016 | OK | 0.296833 | 0.619625 | 1 | 40 | green | `928b71e14ef4` |
| 18 | `f1-protobuf-pipeline-a-r1-2` | F1.select-1 | protobuf-pipeline | A | 25017 | OK | 0.40925 | 0.654375 | 1 | 40 | green | `07b53bdd281a` |
| 19 | `f1-protobuf-pipeline-f-r2-1` | F1.select-1 | protobuf-pipeline | F | 25018 | OK | 0.282292 | 0.345666 | 1 | 40 | green | `47a70f497f34` |
| 20 | `f1-protobuf-pipeline-c-r2-1` | F1.select-1 | protobuf-pipeline | C | 25019 | OK | 0.284125 | 0.39975 | 1 | 40 | green | `159f568e89e9` |
| 21 | `f1-protobuf-pipeline-a-r2-1` | F1.select-1 | protobuf-pipeline | A | 25020 | OK | 0.409167 | 0.619375 | 1 | 40 | green | `4ae09619676c` |
| 22 | `f1-protobuf-pipeline-a-r2-2` | F1.select-1 | protobuf-pipeline | A | 25021 | OK | 0.405584 | 0.579208 | 1 | 40 | green | `7f6640dd88f6` |
| 23 | `f1-protobuf-pipeline-c-r2-2` | F1.select-1 | protobuf-pipeline | C | 25022 | OK | 0.290625 | 0.410333 | 1 | 40 | green | `43db22452f7e` |
| 24 | `f1-protobuf-pipeline-f-r2-2` | F1.select-1 | protobuf-pipeline | F | 25023 | OK | 0.289458 | 0.538875 | 1 | 40 | green | `67cb5f5b85e6` |
| 25 | `l1-json-pipeline-c-r1-1` | L1.list-20 | json-pipeline | C | 25024 | OK | 0.511 | 8.838375 | 40 | 15627 | green | `95d2fa419931` |
| 26 | `l1-json-pipeline-f-r1-1` | L1.list-20 | json-pipeline | F | 25025 | OK | 0.488125 | 11.716583 | 40 | 15627 | green | `ad95e133c31e` |
| 27 | `l1-json-pipeline-f-r1-2` | L1.list-20 | json-pipeline | F | 25026 | OK | 0.488083 | 6.950667 | 40 | 15627 | green | `f43101fd343e` |
| 28 | `l1-json-pipeline-c-r1-2` | L1.list-20 | json-pipeline | C | 25027 | OK | 0.522875 | 11.010542 | 40 | 15627 | green | `74166ea6ac36` |
| 29 | `l1-json-pipeline-f-r2-1` | L1.list-20 | json-pipeline | F | 25028 | OK | 0.513708 | 9.200792 | 40 | 15627 | green | `54c2fb9a09c5` |
| 30 | `l1-json-pipeline-c-r2-1` | L1.list-20 | json-pipeline | C | 25029 | OK | 0.504791 | 7.542167 | 40 | 15627 | green | `7cf2495eb352` |
| 31 | `l1-json-pipeline-c-r2-2` | L1.list-20 | json-pipeline | C | 25030 | OK | 0.48975 | 11.79 | 40 | 15627 | green | `2243d7cf0c11` |
| 32 | `l1-json-pipeline-f-r2-2` | L1.list-20 | json-pipeline | F | 25031 | OK | 0.505541 | 9.208541 | 40 | 15627 | green | `d36980ecb891` |
| 33 | `b1-json-pipeline-c-r1-1` | B1.batch-20 | json-pipeline | C | 25032 | OK | 2.4598335000000002 | 14.407166 | 20 | 4978 | green | `3299bdbb4b22` |
| 34 | `b1-json-pipeline-f-r1-1` | B1.batch-20 | json-pipeline | F | 25033 | OK | 2.1093545000000002 | 12.305792 | 20 | 4974 | green | `c3d94ff7c449` |
| 35 | `b1-json-pipeline-f-r1-2` | B1.batch-20 | json-pipeline | F | 25034 | OK | 2.2089585 | 13.586667 | 20 | 4979 | green | `1986f846ad94` |
| 36 | `b1-json-pipeline-c-r1-2` | B1.batch-20 | json-pipeline | C | 25035 | OK | 1.4627295 | 13.392416 | 20 | 4993 | green | `cdddb7c73dab` |
| 37 | `b1-json-pipeline-c-r1-3` | B1.batch-20 | json-pipeline | C | 25036 | OK | 2.700042 | 14.510916 | 20 | 4989 | green | `d6dcd727ef2e` |
| 38 | `b1-json-pipeline-f-r1-3` | B1.batch-20 | json-pipeline | F | 25037 | OK | 1.694375 | 14.514166 | 20 | 4969 | green | `dd4c56218ec0` |
| 39 | `b1-json-pipeline-f-r1-4` | B1.batch-20 | json-pipeline | F | 25038 | OK | 2.821542 | 15.434917 | 20 | 4978 | green | `2efc38e58241` |
| 40 | `b1-json-pipeline-c-r1-4` | B1.batch-20 | json-pipeline | C | 25039 | OK | 2.1974795 | 13.296333 | 20 | 4981 | green | `4f8417f47438` |
| 41 | `b1-json-pipeline-f-r2-1` | B1.batch-20 | json-pipeline | F | 25040 | OK | 2.7360625 | 14.131375 | 20 | 4976 | green | `b8ba8c7f5815` |
| 42 | `b1-json-pipeline-c-r2-1` | B1.batch-20 | json-pipeline | C | 25041 | OK | 2.2562914999999997 | 14.449083 | 20 | 4981 | green | `db2c64db2f41` |
| 43 | `b1-json-pipeline-c-r2-2` | B1.batch-20 | json-pipeline | C | 25042 | OK | 2.3510415 | 13.287875 | 20 | 4981 | green | `ded5c713747b` |
| 44 | `b1-json-pipeline-f-r2-2` | B1.batch-20 | json-pipeline | F | 25043 | OK | 2.1163540000000003 | 16.805625 | 20 | 4991 | green | `7e0996c60368` |
| 45 | `b1-json-pipeline-f-r2-3` | B1.batch-20 | json-pipeline | F | 25044 | OK | 2.2563744999999997 | 14.204875 | 20 | 4981 | green | `161bc5205bef` |
| 46 | `b1-json-pipeline-c-r2-3` | B1.batch-20 | json-pipeline | C | 25045 | OK | 2.008229 | 12.757042 | 20 | 4989 | green | `a45316f863d7` |
| 47 | `b1-json-pipeline-c-r2-4` | B1.batch-20 | json-pipeline | C | 25046 | OK | 1.648563 | 13.475875 | 20 | 4983 | green | `ec7ea407c308` |
| 48 | `b1-json-pipeline-f-r2-4` | B1.batch-20 | json-pipeline | F | 25047 | OK | 2.2493749999999997 | 14.043875 | 20 | 4988 | green | `30f964e31b0a` |
| 49 | `h1-json-cursor-c-r1-1` | H1.content-20mb | json-cursor | C | 25048 | OK | 40.0692915 | 44.133958 | 8625 | 20608525 | green | `d222872a5c2c` |
| 50 | `h1-json-cursor-f-r1-1` | H1.content-20mb | json-cursor | F | 25049 | OK | 38.582062500000006 | 44.933 | 8625 | 20608525 | green | `03c0c931cfed` |
| 51 | `h1-json-cursor-f-r1-2` | H1.content-20mb | json-cursor | F | 25050 | OK | 41.107979 | 44.734167 | 8625 | 20608525 | green | `d7783085be6d` |
| 52 | `h1-json-cursor-c-r1-2` | H1.content-20mb | json-cursor | C | 25051 | OK | 39.4734585 | 45.831958 | 8625 | 20608525 | green | `100a6fa1d03c` |
| 53 | `h1-json-cursor-f-r2-1` | H1.content-20mb | json-cursor | F | 25052 | OK | 39.050416999999996 | 46.631875 | 8625 | 20608525 | green | `b622e3cc3381` |
| 54 | `h1-json-cursor-c-r2-1` | H1.content-20mb | json-cursor | C | 25053 | OK | 39.527729 | 46.167875 | 8625 | 20608525 | green | `20354e6f0747` |
| 55 | `h1-json-cursor-c-r2-2` | H1.content-20mb | json-cursor | C | 25054 | OK | 40.0753335 | 43.684709 | 8625 | 20608525 | green | `f830e000741c` |
| 56 | `h1-json-cursor-f-r2-2` | H1.content-20mb | json-cursor | F | 25055 | OK | 39.376521 | 47.695792 | 8625 | 20608525 | green | `0f44ddc31a72` |
| 57 | `x1l-json-pipeline-c-r1-1` | X1L.ladder | json-pipeline | C | 25056 | OK | 0.299667 | 36.322458 | None | None | green | `781dc7419b17` |
| 58 | `x1l-json-pipeline-f-r1-1` | X1L.ladder | json-pipeline | F | 25057 | OK | 0.3072915 | 24.975875 | None | None | green | `5d02c1829b8c` |
| 59 | `x1l-json-pipeline-f-r2-1` | X1L.ladder | json-pipeline | F | 25058 | OK | 0.2817915 | 51.521167 | None | None | green | `7c696c23a9ce` |
| 60 | `x1l-json-pipeline-c-r2-1` | X1L.ladder | json-pipeline | C | 25059 | OK | 0.3069375 | 25.658667 | None | None | green | `7e8a53d4ea39` |
| 61 | `w1-json-pipeline-c-r1-1` | W1.insert | json-pipeline | C | 25060 | OK | 38.4661245 | 47.735917 | 0 | 252 | green | `6fac712b776b` |
| 62 | `w1-json-pipeline-f-r1-1` | W1.insert | json-pipeline | F | 25061 | OK | 44.122646 | 47.861167 | 0 | 252 | green | `ebba953e38f3` |
| 63 | `w1-json-pipeline-f-r1-2` | W1.insert | json-pipeline | F | 25062 | OK | 37.9423125 | 45.26525 | 0 | 252 | green | `5ae2c1ed0827` |
| 64 | `w1-json-pipeline-c-r1-2` | W1.insert | json-pipeline | C | 25063 | OK | 43.786125 | 50.075375 | 0 | 252 | green | `c63ecd3bfb5c` |
| 65 | `w1-json-pipeline-f-r2-1` | W1.insert | json-pipeline | F | 25064 | OK | 36.4875835 | 50.112041 | 0 | 252 | green | `ae28c38e6948` |
| 66 | `w1-json-pipeline-c-r2-1` | W1.insert | json-pipeline | C | 25065 | OK | 44.27870849999999 | 50.710917 | 0 | 252 | green | `d9371b08d36f` |
| 67 | `w1-json-pipeline-c-r2-2` | W1.insert | json-pipeline | C | 25066 | OK | 35.0698125 | 45.534 | 0 | 252 | green | `eb43ddf25e34` |
| 68 | `w1-json-pipeline-f-r2-2` | W1.insert | json-pipeline | F | 25067 | OK | 42.7920625 | 51.530042 | 0 | 252 | green | `fcefe20e5d4b` |
| 69 | `x1s-json-pipeline-c-r1-1` | X1S.c8-sustained | json-pipeline | C | 25068 | OK | 2.2537 | 35.6175 | None | None | green | `5a2252818f63` |
| 70 | `x1s-json-pipeline-f-r1-1` | X1S.c8-sustained | json-pipeline | F | 25069 | OK | 2.1589 | 30.7372 | None | None | green | `d99981d6d02a` |
| 71 | `x1s-json-pipeline-f-r1-2` | X1S.c8-sustained | json-pipeline | F | 25070 | OK | 2.3468 | 31.3958 | None | None | green | `5aae813bc79a` |
| 72 | `x1s-json-pipeline-c-r1-2` | X1S.c8-sustained | json-pipeline | C | 25071 | OK | 2.6465 | 34.3675 | None | None | green | `e427963a770e` |
| 73 | `x1s-json-pipeline-c-r1-3` | X1S.c8-sustained | json-pipeline | C | 25072 | OK | 2.5181 | 30.574 | None | None | green | `24b07cf4ec2e` |
| 74 | `x1s-json-pipeline-f-r1-3` | X1S.c8-sustained | json-pipeline | F | 25073 | OK | 2.299 | 29.9699 | None | None | green | `98d9f90cf9f7` |
| 75 | `x1s-json-pipeline-f-r1-4` | X1S.c8-sustained | json-pipeline | F | 25074 | OK | 2.6004 | 29.9204 | None | None | green | `5c19d3f16e49` |
| 76 | `x1s-json-pipeline-c-r1-4` | X1S.c8-sustained | json-pipeline | C | 25075 | OK | 2.2311 | 29.796 | None | None | green | `3ddba5ab0d73` |
| 77 | `x1s-json-pipeline-f-r2-1` | X1S.c8-sustained | json-pipeline | F | 25076 | OK | 2.0728 | 28.3934 | None | None | green | `68860042141f` |
| 78 | `x1s-json-pipeline-c-r2-1` | X1S.c8-sustained | json-pipeline | C | 25077 | OK | 2.1858 | 50.3526 | None | None | green | `b15cc98ae6c6` |
| 79 | `x1s-json-pipeline-c-r2-2` | X1S.c8-sustained | json-pipeline | C | 25078 | OK | 2.3662 | 28.9021 | None | None | green | `69b2ced49f70` |
| 80 | `x1s-json-pipeline-f-r2-2` | X1S.c8-sustained | json-pipeline | F | 25079 | OK | 2.3546 | 30.8072 | None | None | green | `95487091fba4` |
| 81 | `x1s-json-pipeline-f-r2-3` | X1S.c8-sustained | json-pipeline | F | 25080 | OK | 2.5012 | 29.4832 | None | None | green | `6bc54f908a03` |
| 82 | `x1s-json-pipeline-c-r2-3` | X1S.c8-sustained | json-pipeline | C | 25081 | OK | 2.4795 | 30.6892 | None | None | green | `3938327daa1f` |
| 83 | `x1s-json-pipeline-c-r2-4` | X1S.c8-sustained | json-pipeline | C | 25082 | OK | 2.9044 | 34.1963 | None | None | green | `ecf93258ebca` |
| 84 | `x1s-json-pipeline-f-r2-4` | X1S.c8-sustained | json-pipeline | F | 25083 | OK | 2.4716 | 32.2 | None | None | green | `f86172f3c91f` |

## 不变量汇总

- 审计链 head==tail / gap=0 / previous-mismatch=0：**84/84**
- 干净停止（launcher_stop.outcome=clean）：**84/84**
- 腿级自检问题数：**0**；LEDGER 行：**84**
- 状态计数：`{"OK": 84}`
- 每个 leg 目录同时满足：`observer_check.clean`（全部开关为 0）、`worker_environ` 与该臂一致、platform/worker sha start==end、`stop.exit_code==0`、`launcher_stop.hmac_verified=true`。

## 终局判决（frozen checker `check.py --frame package`）

- `VERDICT: FAIL` / `MERGE_ALLOWED: false` / `EXIT_SEMANTICS: FAIL`
- `identity_frame: package`；`instrument_errors: {}`

| gate | 状态 | 证据 |
|---|---|---|
| concurrency_x1 | PASS | PASS r1; PASS r2 |
| non_inferiority_h1 | PASS | H1 r1 tm10 1.0109 ciUp 1.0289 (<=1.25); H1 r2 tm10 0.9893 ciUp 0.9977 (<=1.25) |
| non_inferiority_latency | FAIL | F1/L1 tm10 + B1 full rule per round |
| retention | PASS | retained 1.3031 (>= 0.90) and F <= C + 0.10*(A-C); retained 1.3180 (>= 0.90) and F <= C + 0.10*(A-C) |
| soak | FAIL | E1/E2/E3 + F/C per round |
| write_w1 | PASS | W1 r1 platform=0.9661 ciUp=0.9977 (<=1.30) total=0.9900 (<=1.15) [sum ratio 0.9960]; W1 r2 platform=0.9801 ciUp=1.0479 (<=1.30) total=1.0041 (<=1.15) [sum ratio |

### 全部 FAIL 的来源（逐条定性，不归类为 PASS）

1. **soak = FAIL（真实性能判决）**：round2 的 **C 臂自身衰减**越界 —— `C E1 0.8969 < 0.90`、`C E3 0.8557 < 0.90`（`soak_decay_floor=0.90`）。round1 PASS；merged 由 round2 支配。F 臂两轮 E1/E2/E3 均在 1.04–1.13。
2. **non_inferiority_latency = FAIL（真实性能判决）**：B1.batch-20 的 F/C 比值越界 —— round1 `tm10=1.2413`、`p75=1.5241`；round2 `tm10=1.1772`、`p50=1.1229`、`p75=1.2688`（阈值 1.10）。F1（json/protobuf）与 L1 两轮均 ≤1.10。
3. **G5.7 = FAIL（仪器层，producer 缺陷）**：`payload_probe.byte_identity: ['F1.select-1|protobuf-pipeline:false']`。判据要求 `payload_probe.consistent == true`；producer `legrun.py` 的 payload_probe 对 protobuf 使用 `excluded=[]` + 整条 body 哈希，未按 `performance.byte_invariant.protobuf` 掩码 field 8（fixed64）与 field 4（varint），因此 3 个样本必然得到 3 个不同 sha。**判据真正要求的字段是 `raw.jsonl.response_masked_sha256`，本轮的 12 条 protobuf 腿该字段全部单值（`masked_bytes=40`）**，即数据层的不变量成立，失败只在附加探针。
4. **G6.17 = FAIL（仪器层，checker 的 epoch key 缺陷）**：`split_epoch_commits` 只用 `criteria_sha16` 作纪元键，而 rev11 与 rev12 的 criteria 逐字节相同（invariant I1，`f0fa8cf8…`），于是 **rev11 的 84 条 `r84-leg:` 提交被算进本纪元**（168 条对 84 行 LEDGER）。rev11 提交里不含 `rev12/legs/LEDGER.jsonl`，故报 `LEDGER absent at that commit`。chain 上共 215 条 `r84-leg:`：rev12 84（freeze `068b66e2`）、rev11 84（freeze `7f27eb95`）、rev9 35（`a31caaac…`）、rev8 12（`b0ba4820…`）；后两者 criteria 不同、被正确排除。

> 上述 3、4 两项为**仪器层**问题，本轮不做任何修改（判据与 checker 逐字节冻结），也不据此把结果改判为 PASS；2 项性能 FAIL 即使排除仪器问题仍成立。

## void 尝试与执行中断

- `r84-void:` 提交：**0**；`rerun_index` 全部为 0；`void_attempts` 全为空；`slot_exhausted` 全为 false（G6.14/G6.15 PASS）。
- 一次**执行中断**（非 void）：leg 53 `h1-json-cursor-f-r2-1` 的第一次尝试在起栈后被宿主后台任务超时杀死；栈以 SIGTERM 优雅停止（`outcome=clean / terminal_proof_written / unresolved_operations=false`），空的 leg 目录与 99 MB run 目录归档到 `rev12-run/interrupted/`，同槽位以 `rerun_index=0` 重跑成功。细节见 `rev12-run/interrupted/INTERRUPTION-leg53.json`。**该中断不属于判据的 9 条 void_conditions，未消耗重跑预算，需协调者裁决**。

