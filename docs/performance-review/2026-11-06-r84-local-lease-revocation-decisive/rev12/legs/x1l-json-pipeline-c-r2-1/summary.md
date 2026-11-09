# Issue 28 纯 peri-loom 性能测试结果

## 环境与数据

| 项 | 值 |
|---|---|
| platform_label | native-local |
| py | 3.14.7 |
| head | 7c696c23a9ce54e5d399916cca9e94e535fdbf53 |
| samples | 50 |
| warmup | 0 |
| rounds | 1 |
| threads | 201 |
| messages | 8,625 |
| content chars | 20,177,069 |
| content bytes | 20,177,069 |
| focus thread messages | 8,625 |
| projection non-null | 0 |
| projection bytes | 0 |
| fixture | PASS |
| quota max_sessions | 16 |
| quota max_concurrent | 100 |
| quota requests_per_second | 500 |
| quota max_result_bytes | 4,194,304 |

## 结果

| 版本 | 场景 | 协议 | 样本 | 中位数 | p95 | 最小 | 最大 | 行数 | 响应字节 | SQL-only | 结果 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|

## 协议轮次中位数

| 场景 | 协议 | 各轮中位数 |
|---|---|---|

## 并发

| 并发 | 请求 | 中位数 | p95 | p99 | 429 | 错误 | active_permits | unknown_held_permits | session_seats | 排空 | 结果 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 50 | 0.31ms | 4.64ms | 15.40ms | 0 | 0 | 0 | 0 | 0 | 2.15ms | PASS |
| 4 | 50 | 2.54ms | 13.29ms | 13.64ms | 0 | 0 | 0 | 0 | 0 | 3.60ms | PASS |
| 8 | 50 | 3.71ms | 20.74ms | 22.37ms | 0 | 0 | 0 | 0 | 0 | 11.97ms | PASS |
| 16 | 50 | 6.12ms | 25.66ms | 28.78ms | 0 | 0 | 0 | 0 | 0 | 5.08ms | PASS |

## 备注

- 单流场景：1 轮 × 每轮 0 次 warmup + 50 次计时；表中统计各场景实际计时样本数。
- 并发场景每个并发级别 100 次，一次运行；warmup 不计入。
- 所有请求带唯一 `X-Request-ID`；SQL 请求不自动重试。
- `SQL-only` 来自响应中的 `query_duration_ms`；cursor 无该指标，显示 `—`。
- R1 的 `result_limit` 是结果预算拒绝，属于预期行为，不计为错误。
- X1 运行配额：`max_concurrent=100`。
- 当前快照的 `projection` 基本为 NULL；H2/H3 不能代表真实投影载荷。
