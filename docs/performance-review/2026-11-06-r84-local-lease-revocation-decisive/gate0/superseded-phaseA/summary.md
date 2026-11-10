# r84 Gate 0 — summary

| ID | 状态 | 关键数字 | 偏离 |
|---|---|---|---|
| G0-1 | PASS | 34 行 / 区间 [22,40]（W=31.750 s）；间隔 851–1095 ms；pass 1..48 连续 | — |
| G0-2 | PASS | events 34 = polled 34；validate_session 0；validate_lease 2（parent 不在 burst）；p50 6.80 / p95 21.23 ms；A 臂 20/20=1.00；diff 六条检查成立 | — |
| G0-3 | PASS | revoked 4.93 ms；summary revoked=1 mismatch=0；3a epoch=1 revoked ttl=0；3b epoch=2 acquiring；seats 末次 0；多库未串扰（worker-b revoked 行 1） | — |
| G0-4 | PASS | 1650/1650 成功；renewal_sequence 0→11（Δ=11）；validate_lease 11（0 个在 burst）；Rust 1 passed | — |
| G0-5 | PASS | interval=0：0 trace / 0 get_database_state；audit 60=60、journal 40=40；validate_session 0 vs 1.00；陈旧读 [[201]] 复现 | — |
| G0-6 | PASS | audit Δ 924=924；journal Δ 616=616；两臂 head==tail（next=1379/1379） | backend 对象数 F=4951 / C=4902（Δ49，Δbytes=40492 B）。两者是独立 seed 的内容寻址本地对象库，名字与数量不能跨 run 比较；F/C 的逻辑写入量（audit 924 条、journal appends 616）完全相同，且 F 只多 1 次 renew（32.3 s vs 30.5 s 窗口）。该差异不作为复核写入的证据，也不能据此证明无写入；冻结断言针对 worker 侧 state/audit 目录，这两类目录在 F/C 两臂完全一致。 |
| G0-7 | PASS | 8/8 注入按预期；0/50/30000 启动成功，49/30001/abc/-1/空串失败 | — |
| G0-8 | PASS | grep_exit=1（0 命中）；平台/worker result 键 0 命中；diff touched=0 | — |
| Gate 0-X1 | PASS | repeat abs(ln)=0.0584≤0.10；slow_rate ['0.1478', '0.1675']≤0.35；idle_gap gaps=[1.2, 1.2]/refill=[1.5, 1.5] | 第一次合格装载（attempt 2）的两次运行未通过 repeat：tp1=1319.4 / tp2=1111.9 qps、abs(ln)=0.1711>0.1000；按冻结文本保留数据（`legs/_gate0-x1-attempt2-repeat-fail/`）并使用 1 次允许的重跑（上限 2 次；`on_failure` 允许重跑、禁止重跑到通过），重跑对通过 repeat（abs(ln)=0.0584）。更早的 attempt 1 因平台未设 PERI_HRANA_EXPERIMENTAL=1 全部 404，未构成测量，原始产物保留在 `legs/_gate0-x1-attempt1-404/`。 |

## evidence

- G0-1: `gate0/raw/g0-1-trace.log`
- G0-1: `gate0/raw/g0-1-trace-full.log`
- G0-1: `gate0/raw/g0-1-s1-arm-f.json`
- G0-1: `gate0/raw/g0-1-g0-2-g0-6f-g0-8-s1-eval.json`
- G0-2: `gate0/raw/g0-2-diff.txt`
- G0-2: `gate0/raw/g0-1-s1-arm-f.json`
- G0-2: `gate0/raw/g0-1-g0-2-g0-6f-g0-8-s1-eval.json`
- G0-2: `gate0/raw/g0-5-eval-final.json`
- G0-3: `gate0/raw/g0-3-polls.json`
- G0-3: `gate0/raw/g0-3-samples.jsonl`
- G0-4: `gate0/raw/g0-4-raw.json`
- G0-4: `gate0/raw/g0-4-eval.json`
- G0-4: `gate0/raw/g0-4-rust-harness.log`
- G0-5: `gate0/raw/g0-5-arms.json`
- G0-5: `gate0/raw/g0-5-arms-C0.json`
- G0-5: `gate0/raw/g0-5-arms-B0.json`
- G0-5: `gate0/raw/g0-5-eval-final.json`
- G0-5: `gate0/raw/g0-5-binaries.txt`
- G0-6: `gate0/raw/g0-6-s6-arm-c.json`
- G0-6: `gate0/raw/g0-1-s1-arm-f.json`
- G0-6: `gate0/raw/g0-6-eval.json`
- G0-6: `gate0/raw/g0-6-dir-inventory.json`
- G0-7: `gate0/raw/g0-7-injection.json`
- G0-7: `gate0/raw/g0-7-post-injection.json`
- G0-8: `gate0/raw/g0-8-static.txt`
- G0-8: `gate0/raw/g0-1-g0-2-g0-6f-g0-8-s1-eval.json`
- Gate 0-X1: `gate0/raw/g0-x1-eval.json`
- Gate 0-X1: `gate0/raw/g0-x1-run1.json`
- Gate 0-X1: `gate0/raw/g0-x1-run2.json`
- Gate 0-X1: `legs/_gate0-x1-run1/summary.json`
- Gate 0-X1: `legs/_gate0-x1-run1/raw.jsonl`
- Gate 0-X1: `legs/_gate0-x1-run2/summary.json`
- Gate 0-X1: `legs/_gate0-x1-run2/raw.jsonl`
- Gate 0-X1: `legs/_gate0-x1-attempt2-repeat-fail/eval-g0-x1.json`

## 环境与端口

- 栈：平台 `a51b572545818b4e`；候选 worker `b6952052ea304e37`；G0-5 对照 base worker `1330e3990042eb5d`；launcher 为候选 `dev.py` `10c44c8a047f9c88`。
- 端口：25084（G0-1/G0-2/G0-6-F/G0-8）、25085（G0-2 A 臂）、25087（G0-3）、25088（G0-4）、25090（G0-5 C0）、25092（G0-5 B0）、25093（G0-6 C 臂）、25086/25089/25091/25094–25098（G0-7 单独 worker）、25099+25084（Gate 0-X1 两次运行）。
- run 目录：`/private/tmp/r84-stageA-exec/runs/g0-*`，每个栈一个全新目录，全部保留。
- 观测开关只在 Gate 0 开启；所有 Gate 0 栈以 SIGTERM 干净停止。

状态词只有 PASS/FAIL；本文件由 `gate0/scripts/build_results.py` 从原始记录生成。
