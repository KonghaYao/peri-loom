# R82 Gate 0 汇总表

| ID | 状态 | 关键数字 | 偏离 |
|---|---|---|---|
| G0-1 | PASS | 32.006 s 内 33 行；pass 1..281 连续；间隔 846–1086 ms；interval=1000；9 字段齐 | 时间戳代理（sink ts），见 env.md D7 |
| G0-2 | PASS | gds 33 = polled 33；F validate_session 0；A 20/20；p50 6.92 ms / p95 7.61 ms / ok 100%；diff 0 命中 | 物理双 worker（只取 worker-a），D3 |
| G0-3 | PARTIAL | 1/3 命中（60.2 ms redeemed）；未命中 409 placement_unavailable；generation 不导出；seats 56.6 s 内仍 1 | 3 次尝试，D5/D8 |
| G0-4 | UNVERIFIED | 165 s：revoked/mismatch/errors 0；renewal_sequence 5→16；sink renew 事件 0 | 165 s 窗口（D4）；renew 事件结构性不可达 |
| G0-5 | PASS | trace 0 / gds 0 / pass_failed 0；audit +60/60、appends +40/40；local=0 → 20/20；缓存读旧行 | — |
| G0-6 | PASS | audit +600/+600、appends +400/+400；tail 15 s 全不变；两臂链 head==tail | 30 s 构造 = 15 s idle + 200 负载 + 15 s tail |
| G0-7 | PASS | 49/30001 range 文本；abc/-1/空 integer 文本；0/50/30000 成功 | 需要 KMS endpoint 与 4 个 token |
| G0-8 | PASS | grep 0；平台 731 键 / worker 241 键命中 0；diff 0 | — |

**verdict：PARTIAL**（6 PASS / 1 PARTIAL / 1 UNVERIFIED）。Gate 0 全绿之前不得开始性能阶段。
