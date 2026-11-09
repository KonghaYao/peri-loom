# Issue 28 纯 peri-loom 性能测试结果

## 环境与数据

| 项 | 值 |
|---|---|
| platform_label | native-local |
| py | 3.14.7 |
| head | f5148b10da35b938e8efe177b3dbf0bc0fdd3174 |
| samples | 60 |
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
| native-local | B1.batch-20 | json-pipeline | 60 | 6.99ms | 53.77ms | 1.29ms | 332.68ms | 20 | 4,972 | 0.22ms | FAIL (outcomes: http_error=1, mismatch=17, error=17) |

## 协议轮次中位数

| 场景 | 协议 | 各轮中位数 |
|---|---|---|
| B1.batch-20 | json-pipeline | 6.99ms |

## 备注

- 单流场景：1 轮 × 每轮 0 次 warmup + 60 次计时；表中统计各场景实际计时样本数。
- 并发场景每个并发级别 100 次，一次运行；warmup 不计入。
- 所有请求带唯一 `X-Request-ID`；SQL 请求不自动重试。
- `SQL-only` 来自响应中的 `query_duration_ms`；cursor 无该指标，显示 `—`。
- R1 的 `result_limit` 是结果预算拒绝，属于预期行为，不计为错误。
- X1 运行配额：`max_concurrent=100`。
- 当前快照的 `projection` 基本为 NULL；H2/H3 不能代表真实投影载荷。
