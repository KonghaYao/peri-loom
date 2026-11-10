# r84 rev11 — 84 腿实测表

| # | leg | 场景 | 协议 | 臂 | 轮 | 端口 | 状态 | 样本 | p50 ms | p95 ms | 响应字节 | 行 | 审计记录 | 链连续 | fsync/请求 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | f1-json-pipeline-a-r1-1 | F1.select-1 | json-pipeline | A | 1 | 25000 | OK | 125 | 0.415 | 0.585 | 312 | 1 | 845 | True | 0.01562 |
| 2 | f1-json-pipeline-c-r1-1 | F1.select-1 | json-pipeline | C | 1 | 25001 | OK | 125 | 0.274 | 0.35 | 312 | 1 | 845 | True | 0.01302 |
| 3 | f1-json-pipeline-f-r1-1 | F1.select-1 | json-pipeline | F | 1 | 25002 | OK | 125 | 0.291 | 0.478 | 312 | 1 | 845 | True | 0.01823 |
| 4 | f1-json-pipeline-f-r1-2 | F1.select-1 | json-pipeline | F | 1 | 25003 | OK | 125 | 0.291 | 1.132 | 312 | 1 | 845 | True | 0.01823 |
| 5 | f1-json-pipeline-c-r1-2 | F1.select-1 | json-pipeline | C | 1 | 25004 | OK | 125 | 0.296 | 0.391 | 312 | 1 | 845 | True | 0.01302 |
| 6 | f1-json-pipeline-a-r1-2 | F1.select-1 | json-pipeline | A | 1 | 25005 | OK | 125 | 0.399 | 0.65 | 312 | 1 | 845 | True | 0.02083 |
| 7 | f1-json-pipeline-f-r2-1 | F1.select-1 | json-pipeline | F | 2 | 25006 | OK | 125 | 0.286 | 0.361 | 312 | 1 | 845 | True | 0.01823 |
| 8 | f1-json-pipeline-c-r2-1 | F1.select-1 | json-pipeline | C | 2 | 25007 | OK | 125 | 0.283 | 0.348 | 312 | 1 | 845 | True | 0.01302 |
| 9 | f1-json-pipeline-a-r2-1 | F1.select-1 | json-pipeline | A | 2 | 25008 | OK | 125 | 0.415 | 0.613 | 312 | 1 | 845 | True | 0.01823 |
| 10 | f1-json-pipeline-a-r2-2 | F1.select-1 | json-pipeline | A | 2 | 25009 | OK | 125 | 0.403 | 0.55 | 312 | 1 | 845 | True | 0.01823 |
| 11 | f1-json-pipeline-c-r2-2 | F1.select-1 | json-pipeline | C | 2 | 25010 | OK | 125 | 0.282 | 0.357 | 312 | 1 | 845 | True | 0.01823 |
| 12 | f1-json-pipeline-f-r2-2 | F1.select-1 | json-pipeline | F | 2 | 25011 | OK | 125 | 0.28 | 0.421 | 312 | 1 | 845 | True | 0.01562 |
| 13 | f1-protobuf-pipeline-a-r1-1 | F1.select-1 | protobuf-pipeline | A | 1 | 25012 | OK | 125 | 0.409 | 1.431 | 40 | 1 | 845 | True | 0.02083 |
| 14 | f1-protobuf-pipeline-c-r1-1 | F1.select-1 | protobuf-pipeline | C | 1 | 25013 | OK | 125 | 0.284 | 0.346 | 40 | 1 | 845 | True | 0.01302 |
| 15 | f1-protobuf-pipeline-f-r1-1 | F1.select-1 | protobuf-pipeline | F | 1 | 25014 | OK | 125 | 0.279 | 0.426 | 40 | 1 | 845 | True | 0.01562 |
| 16 | f1-protobuf-pipeline-f-r1-2 | F1.select-1 | protobuf-pipeline | F | 1 | 25015 | OK | 125 | 0.283 | 0.336 | 40 | 1 | 845 | True | 0.01302 |
| 17 | f1-protobuf-pipeline-c-r1-2 | F1.select-1 | protobuf-pipeline | C | 1 | 25016 | OK | 125 | 0.297 | 0.436 | 40 | 1 | 845 | True | 0.01562 |
| 18 | f1-protobuf-pipeline-a-r1-2 | F1.select-1 | protobuf-pipeline | A | 1 | 25017 | OK | 125 | 0.408 | 0.587 | 40 | 1 | 845 | True | 0.01562 |
| 19 | f1-protobuf-pipeline-f-r2-1 | F1.select-1 | protobuf-pipeline | F | 2 | 25018 | OK | 125 | 0.283 | 0.36 | 40 | 1 | 845 | True | 0.01823 |
| 20 | f1-protobuf-pipeline-c-r2-1 | F1.select-1 | protobuf-pipeline | C | 2 | 25019 | OK | 125 | 0.291 | 0.436 | 40 | 1 | 845 | True | 0.01562 |
| 21 | f1-protobuf-pipeline-a-r2-1 | F1.select-1 | protobuf-pipeline | A | 2 | 25020 | OK | 125 | 0.409 | 0.531 | 40 | 1 | 845 | True | 0.01823 |
| 22 | f1-protobuf-pipeline-a-r2-2 | F1.select-1 | protobuf-pipeline | A | 2 | 25021 | OK | 125 | 0.4 | 0.597 | 40 | 1 | 845 | True | 0.01823 |
| 23 | f1-protobuf-pipeline-c-r2-2 | F1.select-1 | protobuf-pipeline | C | 2 | 25022 | OK | 125 | 0.286 | 0.366 | 40 | 1 | 845 | True | 0.01562 |
| 24 | f1-protobuf-pipeline-f-r2-2 | F1.select-1 | protobuf-pipeline | F | 2 | 25023 | OK | 125 | 0.29 | 0.439 | 40 | 1 | 845 | True | 0.01302 |
| 25 | l1-json-pipeline-c-r1-1 | L1.list-20 | json-pipeline | C | 1 | 25024 | OK | 125 | 0.509 | 9.159 | 15627 | 40 | 845 | True | 0.03125 |
| 26 | l1-json-pipeline-f-r1-1 | L1.list-20 | json-pipeline | F | 1 | 25025 | OK | 125 | 0.485 | 8.452 | 15627 | 40 | 845 | True | 0.03125 |
| 27 | l1-json-pipeline-f-r1-2 | L1.list-20 | json-pipeline | F | 1 | 25026 | OK | 125 | 0.519 | 8.388 | 15627 | 40 | 845 | True | 0.03125 |
| 28 | l1-json-pipeline-c-r1-2 | L1.list-20 | json-pipeline | C | 1 | 25027 | OK | 125 | 0.495 | 10.86 | 15627 | 40 | 845 | True | 0.03385 |
| 29 | l1-json-pipeline-f-r2-1 | L1.list-20 | json-pipeline | F | 2 | 25028 | OK | 125 | 0.485 | 7.285 | 15627 | 40 | 845 | True | 0.03385 |
| 30 | l1-json-pipeline-c-r2-1 | L1.list-20 | json-pipeline | C | 2 | 25029 | OK | 125 | 0.482 | 8.378 | 15627 | 40 | 845 | True | 0.03125 |
| 31 | l1-json-pipeline-c-r2-2 | L1.list-20 | json-pipeline | C | 2 | 25030 | OK | 125 | 0.494 | 10.522 | 15627 | 40 | 845 | True | 0.03385 |
| 32 | l1-json-pipeline-f-r2-2 | L1.list-20 | json-pipeline | F | 2 | 25031 | OK | 125 | 0.513 | 10.474 | 15627 | 40 | 845 | True | 0.03125 |
| 33 | b1-json-pipeline-c-r1-1 | B1.batch-20 | json-pipeline | C | 1 | 25032 | VOID (http_429,quota_rejection) | 60 | 8.871 | 59.719 | 4963 | 20 | 1845 | True | 0.09288 |
| 34 | b1-json-pipeline-f-r1-1 | B1.batch-20 | json-pipeline | F | 1 | 25033 | VOID (quota_rejection) | 60 | 9.343 | 73.026 | 4962 | 20 | 1866 | True | 0.0826 |
| 35 | b1-json-pipeline-f-r1-2 | B1.batch-20 | json-pipeline | F | 1 | 25034 | VOID (http_429,quota_rejection) | 60 | 9.736 | 54.569 | 4949 | 20 | 1824 | True | 0.09437 |
| 36 | b1-json-pipeline-c-r1-2 | B1.batch-20 | json-pipeline | C | 1 | 25035 | VOID (quota_rejection) | 60 | 11.905 | 57.673 | 4967 | 20 | 1866 | True | 0.07985 |
| 37 | b1-json-pipeline-c-r1-3 | B1.batch-20 | json-pipeline | C | 1 | 25036 | VOID (http_429,quota_rejection) | 60 | 4.073 | 51.881 | 4954 | 20 | 1824 | True | 0.10284 |
| 38 | b1-json-pipeline-f-r1-3 | B1.batch-20 | json-pipeline | F | 1 | 25037 | VOID (http_429,quota_rejection) | 60 | 8.561 | 73.328 | 4967 | 20 | 1845 | True | 0.07944 |
| 39 | b1-json-pipeline-f-r1-4 | B1.batch-20 | json-pipeline | F | 1 | 25038 | VOID (quota_rejection) | 60 | 3.587 | 55.157 | 4969 | 20 | 1845 | True | 0.0997 |
| 40 | b1-json-pipeline-c-r1-4 | B1.batch-20 | json-pipeline | C | 1 | 25039 | VOID (quota_rejection) | 60 | 8.188 | 55.157 | 4963 | 20 | 1866 | True | 0.09118 |
| 41 | b1-json-pipeline-f-r2-1 | B1.batch-20 | json-pipeline | F | 2 | 25040 | VOID (quota_rejection) | 60 | 8.821 | 61.655 | 4959 | 20 | 1845 | True | 0.0834 |
| 42 | b1-json-pipeline-c-r2-1 | B1.batch-20 | json-pipeline | C | 2 | 25041 | VOID (quota_rejection) | 60 | 10.519 | 63.829 | 4967 | 20 | 1866 | True | 0.09244 |
| 43 | b1-json-pipeline-c-r2-2 | B1.batch-20 | json-pipeline | C | 2 | 25042 | VOID (quota_rejection) | 60 | 7.317 | 70.942 | 4977 | 20 | 1866 | True | 0.08944 |
| 44 | b1-json-pipeline-f-r2-2 | B1.batch-20 | json-pipeline | F | 2 | 25043 | VOID (http_429,quota_rejection) | 60 | 4.069 | 50.745 | 4964 | 20 | 1845 | True | 0.09835 |
| 45 | b1-json-pipeline-f-r2-3 | B1.batch-20 | json-pipeline | F | 2 | 25044 | VOID (quota_rejection) | 60 | 9.065 | 73.371 | 4966 | 20 | 1866 | True | 0.0767 |
| 46 | b1-json-pipeline-c-r2-3 | B1.batch-20 | json-pipeline | C | 2 | 25045 | VOID (quota_rejection) | 60 | 10.698 | 51.501 | 4955 | 20 | 1866 | True | 0.09446 |
| 47 | b1-json-pipeline-c-r2-4 | B1.batch-20 | json-pipeline | C | 2 | 25046 | VOID (http_429,quota_rejection) | 60 | 6.992 | 55.268 | 4972 | 20 | 1845 | True | 0.08488 |
| 48 | b1-json-pipeline-f-r2-4 | B1.batch-20 | json-pipeline | F | 2 | 25047 | VOID (quota_rejection) | 60 | 8.537 | 74.63 | 4948 | 20 | 1866 | True | 0.08114 |
| 49 | h1-json-cursor-c-r1-1 | H1.content-20mb | json-cursor | C | 1 | 25048 | FAIL (harness_exception) | None | None | None | None | None | 494 | True | None |
| 50 | h1-json-cursor-f-r1-1 | H1.content-20mb | json-cursor | F | 1 | 25049 | FAIL (harness_exception) | None | None | None | None | None | 494 | True | None |
| 51 | h1-json-cursor-f-r1-2 | H1.content-20mb | json-cursor | F | 1 | 25050 | FAIL (harness_exception) | None | None | None | None | None | 494 | True | None |
| 52 | h1-json-cursor-c-r1-2 | H1.content-20mb | json-cursor | C | 1 | 25051 | FAIL (harness_exception) | None | None | None | None | None | 494 | True | None |
| 53 | h1-json-cursor-f-r2-1 | H1.content-20mb | json-cursor | F | 2 | 25052 | FAIL (harness_exception) | None | None | None | None | None | 494 | True | None |
| 54 | h1-json-cursor-c-r2-1 | H1.content-20mb | json-cursor | C | 2 | 25053 | FAIL (harness_exception) | None | None | None | None | None | 494 | True | None |
| 55 | h1-json-cursor-c-r2-2 | H1.content-20mb | json-cursor | C | 2 | 25054 | FAIL (harness_exception) | None | None | None | None | None | 494 | True | None |
| 56 | h1-json-cursor-f-r2-2 | H1.content-20mb | json-cursor | F | 2 | 25055 | FAIL (harness_exception) | None | None | None | None | None | 494 | True | None |
| 57 | x1l-json-pipeline-c-r1-1 | X1L.ladder | json-pipeline | C | 1 | 25056 | OK | 200 | 2.126 | 24.549 | None | None | 1211 | True | 0.04992 |
| 58 | x1l-json-pipeline-f-r1-1 | X1L.ladder | json-pipeline | F | 1 | 25057 | OK | 200 | 2.31 | 33.584 | None | None | 1211 | True | 0.04831 |
| 59 | x1l-json-pipeline-f-r2-1 | X1L.ladder | json-pipeline | F | 2 | 25058 | OK | 200 | 2.991 | 37.333 | None | None | 1211 | True | 0.04831 |
| 60 | x1l-json-pipeline-c-r2-1 | X1L.ladder | json-pipeline | C | 2 | 25059 | OK | 200 | 1.713 | 31.738 | None | None | 1211 | True | 0.04831 |
| 61 | w1-json-pipeline-c-r1-1 | W1.insert | json-pipeline | C | 1 | 25060 | OK | 20 | 43.715 | 51.038 | 252 | 0 | 677 | True | 0.99524 |
| 62 | w1-json-pipeline-f-r1-1 | W1.insert | json-pipeline | F | 1 | 25061 | OK | 20 | 35.987 | 42.989 | 252 | 0 | 677 | True | 0.99524 |
| 63 | w1-json-pipeline-f-r1-2 | W1.insert | json-pipeline | F | 1 | 25062 | OK | 20 | 42.959 | 52.722 | 252 | 0 | 677 | True | 0.99524 |
| 64 | w1-json-pipeline-c-r1-2 | W1.insert | json-pipeline | C | 1 | 25063 | OK | 20 | 38.666 | 49.45 | 252 | 0 | 677 | True | 0.99524 |
| 65 | w1-json-pipeline-f-r2-1 | W1.insert | json-pipeline | F | 2 | 25064 | OK | 20 | 44.214 | 54.06 | 252 | 0 | 677 | True | 0.99524 |
| 66 | w1-json-pipeline-c-r2-1 | W1.insert | json-pipeline | C | 2 | 25065 | OK | 20 | 42.789 | 46.959 | 252 | 0 | 677 | True | 0.99524 |
| 67 | w1-json-pipeline-c-r2-2 | W1.insert | json-pipeline | C | 2 | 25066 | OK | 20 | 42.696 | 47.23 | 252 | 0 | 677 | True | 0.99524 |
| 68 | w1-json-pipeline-f-r2-2 | W1.insert | json-pipeline | F | 2 | 25067 | OK | 20 | 42.932 | 58.599 | 252 | 0 | 677 | True | 0.99524 |
| 69 | x1s-json-pipeline-c-r1-1 | X1S.c8-sustained | json-pipeline | C | 1 | 25068 | OK | 3200 | 2.383 | 32.485 | None | None | 12491 | True | 0.03416 |
| 70 | x1s-json-pipeline-f-r1-1 | X1S.c8-sustained | json-pipeline | F | 1 | 25069 | OK | 3200 | 2.654 | 31.584 | None | None | 12491 | True | 0.03607 |
| 71 | x1s-json-pipeline-f-r1-2 | X1S.c8-sustained | json-pipeline | F | 1 | 25070 | OK | 3200 | 2.373 | 32.713 | None | None | 12491 | True | 0.03731 |
| 72 | x1s-json-pipeline-c-r1-2 | X1S.c8-sustained | json-pipeline | C | 1 | 25071 | OK | 3200 | 2.139 | 34.838 | None | None | 12491 | True | 0.03424 |
| 73 | x1s-json-pipeline-c-r1-3 | X1S.c8-sustained | json-pipeline | C | 1 | 25072 | OK | 3200 | 2.333 | 30.106 | None | None | 12491 | True | 0.03366 |
| 74 | x1s-json-pipeline-f-r1-3 | X1S.c8-sustained | json-pipeline | F | 1 | 25073 | OK | 3200 | 2.386 | 29.071 | None | None | 12491 | True | 0.03374 |
| 75 | x1s-json-pipeline-f-r1-4 | X1S.c8-sustained | json-pipeline | F | 1 | 25074 | OK | 3200 | 2.783 | 30.173 | None | None | 12491 | True | 0.03382 |
| 76 | x1s-json-pipeline-c-r1-4 | X1S.c8-sustained | json-pipeline | C | 1 | 25075 | OK | 3200 | 2.792 | 30.868 | None | None | 12491 | True | 0.03366 |
| 77 | x1s-json-pipeline-f-r2-1 | X1S.c8-sustained | json-pipeline | F | 2 | 25076 | OK | 3200 | 2.044 | 29.455 | None | None | 12491 | True | 0.0354 |
| 78 | x1s-json-pipeline-c-r2-1 | X1S.c8-sustained | json-pipeline | C | 2 | 25077 | OK | 3200 | 2.128 | 30.848 | None | None | 12491 | True | 0.03499 |
| 79 | x1s-json-pipeline-c-r2-2 | X1S.c8-sustained | json-pipeline | C | 2 | 25078 | OK | 3200 | 2.063 | 29.402 | None | None | 12491 | True | 0.03382 |
| 80 | x1s-json-pipeline-f-r2-2 | X1S.c8-sustained | json-pipeline | F | 2 | 25079 | OK | 3200 | 2.178 | 41.046 | None | None | 12491 | True | 0.04272 |
| 81 | x1s-json-pipeline-f-r2-3 | X1S.c8-sustained | json-pipeline | F | 2 | 25080 | OK | 3200 | 2.199 | 29.797 | None | None | 12491 | True | 0.03416 |
| 82 | x1s-json-pipeline-c-r2-3 | X1S.c8-sustained | json-pipeline | C | 2 | 25081 | OK | 3200 | 2.429 | 29.865 | None | None | 12491 | True | 0.03382 |
| 83 | x1s-json-pipeline-c-r2-4 | X1S.c8-sustained | json-pipeline | C | 2 | 25082 | OK | 3200 | 2.854 | 34.194 | None | None | 12491 | True | 0.03648 |
| 84 | x1s-json-pipeline-f-r2-4 | X1S.c8-sustained | json-pipeline | F | 2 | 25083 | OK | 3200 | 2.217 | 31.47 | None | None | 12491 | True | 0.03416 |
