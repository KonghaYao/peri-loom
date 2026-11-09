# r84 性能腿结果（自动生成：legs/scripts/aggregate.py，生产者 r84_campaign.py）

- generated_utc: 2026-11-09T18:23:08Z
- legs: 84
- thresholds: bf17e9a532b780fc58fd63fb8596c5b2e47cf7b7730bd827dc29c5856df7655e
- criteria: f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff
- bootstrap: 2000 iterations, seed 20261108, 2.5/97.5 percentiles

## 门状态（声明值；checker 独立重算）

| gate | round1 | round2 | merged | status |
|---|---|---|---|---|
| concurrency_x1 | PASS | PASS | PASS | PASS |
| soak | PASS | FAIL | FAIL | FAIL |
| non_inferiority_latency | FAIL | FAIL | FAIL | FAIL |
| non_inferiority_h1 | PASS | PASS | PASS | PASS |
| write_w1 | PASS | PASS | PASS | PASS |
| retention | PASS | PASS | PASS | PASS |
| X1L | OBSERVATION_ONLY | OBSERVATION_ONLY | OBSERVATION_ONLY | OBSERVATION_ONLY |

## 场景比值（F/C，越大越慢）

| scenario | round | tm10 | p50 | p75 | p95 |
|---|---|---|---|---|---|
| F1.select-1|json-pipeline | 1 | 0.9162 | 0.9829 | 0.9157 | 0.3468 |
| F1.select-1|json-pipeline | 2 | 0.9098 | 0.9036 | 0.8604 | 0.7786 |
| F1.select-1|protobuf-pipeline | 1 | 1.0016 | 1.0021 | 0.9997 | 0.9299 |
| F1.select-1|protobuf-pipeline | 2 | 0.9966 | 1.0009 | 0.9889 | 0.9883 |
| L1.list-20|json-pipeline | 1 | 0.9357 | 0.9402 | 0.9378 | 0.8000 |
| L1.list-20|json-pipeline | 2 | 1.0766 | 1.0233 | 1.0690 | 0.8954 |
| B1.batch-20|json-pipeline | 1 | 1.2413 | 1.0348 | 1.5241 | 0.9966 |
| B1.batch-20|json-pipeline | 2 | 1.1772 | 1.1229 | 1.2688 | 1.0512 |
| H1.content-20mb|json-cursor | 1 | 1.0109 | 1.0111 | 1.0211 | 0.9829 |
| H1.content-20mb|json-cursor | 2 | 0.9893 | 0.9893 | 0.9731 | 1.0391 |
| W1.insert|json-pipeline | 1 | 0.9900 | 0.9978 | 1.0052 | 0.9706 |
| W1.insert|json-pipeline | 2 | 1.0041 | 0.9936 | 1.0016 | 1.0497 |
| X1S.c8-sustained|json-pipeline | 1 | 1.0820 | n/a | n/a | n/a |
| X1S.c8-sustained|json-pipeline | 2 | 1.1968 | n/a | n/a | n/a |
| X1L.ladder|json-pipeline | 1 | n/a | n/a | n/a | n/a |
| X1L.ladder|json-pipeline | 2 | n/a | n/a | n/a | n/a |
