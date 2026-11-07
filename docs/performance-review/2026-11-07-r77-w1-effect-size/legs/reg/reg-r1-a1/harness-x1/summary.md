# Issue 28 纯 peri-loom 性能测试结果

## 环境与数据

| 项 | 值 |
|---|---|
| target | {'endpoint': 'http://127.0.0.1:19720', 'database': {'namespace': {'tenant': 'local_default', 'database': 'demo'}, 'branch': 'main'}, 'tls': False} |
| python | 3.14.7 |
| platform | macOS-26.5.1-arm64-arm-64bit-Mach-O |
| git_revision | f67770f8714887a9935a64b65208c562c300a70a |
| connection_file | provided (redacted) |
| container | peri-r77reg-reg-r1-a1 |
| image | ghcr.io/konghayao/peri-loom:v1.2.8 |
| peri_image_version | v1.2.8 |
| peri_image_revision | 518c40dc0aa041f1b297f6a30111bdb9d206ef55 |
| platform_label | HEAD f67770f / rust v1.2.8 |
| quota_max_sessions | 16 |
| quota_max_concurrent | 100 |
| quota_requests_per_second | 500 |
| quota_max_result_bytes | 4194304 |
| started_utc | 2026-11-07T15:26:36.326089+00:00 |
| ended_utc | 2026-11-07T15:26:36.705066+00:00 |
| duration_seconds | 0.379 |
| rounds | 3 |
| warmup | 1 |
| samples | 5 |
| concurrency_requests | 100 |
| resource_before | {'mem_usage': '242.5MiB / 11.73GiB', 'cpu_percent': '1.08%', 'memory_stat': {'anon': 238194688, 'file': 29794304, 'file_dirty': 135168, 'file_writeback': 0, 'inactive_file': 16920576, 'active_file': 12877824, 'slab': 0, 'pgfault': 106420, 'pgmajfault': 177}} |
| resource_after | {'mem_usage': '252.7MiB / 11.73GiB', 'cpu_percent': '1.12%', 'memory_stat': {'anon': 247996416, 'file': 31338496, 'file_dirty': 135168, 'file_writeback': 0, 'inactive_file': 18399232, 'active_file': 12943360, 'slab': 0, 'pgfault': 108871, 'pgmajfault': 178}} |
| resource_after_idle | {} |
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
| 1 | 100 | 0.60ms | 3.76ms | 5.13ms | 0 | 0 | 0 | 0 | 0 | 2.91ms | PASS |
| 4 | 100 | 1.76ms | 6.59ms | 10.23ms | 0 | 0 | 0 | 0 | 0 | 2.90ms | PASS |
| 8 | 100 | 5.37ms | 8.01ms | 10.61ms | 0 | 0 | 0 | 0 | 0 | 2.97ms | PASS |
| 16 | 100 | 7.29ms | 14.85ms | 17.29ms | 54 | 69 | 0 | 0 | 0 | 2.87ms | FAIL |

## 备注

- 单流场景：3 轮 × 每轮 1 次 warmup + 5 次计时；表中统计各场景实际计时样本数。
- 并发场景每个并发级别 100 次，一次运行；warmup 不计入。
- 所有请求带唯一 `X-Request-ID`；SQL 请求不自动重试。
- `SQL-only` 来自响应中的 `query_duration_ms`；cursor 无该指标，显示 `—`。
- R1 的 `result_limit` 是结果预算拒绝，属于预期行为，不计为错误。
- X1 运行配额：`max_concurrent=100`。
- **并发验收 FAIL；本次运行不计为 PASS。**
- 当前快照的 `projection` 基本为 NULL；H2/H3 不能代表真实投影载荷。
