# Issue 28 纯 peri-loom 性能测试结果

## 环境与数据

| 项 | 值 |
|---|---|
| target | {'endpoint': 'http://127.0.0.1:19762', 'database': {'namespace': {'tenant': 'local_default', 'database': 'demo'}, 'branch': 'main'}, 'tls': False} |
| python | 3.14.7 |
| platform | macOS-26.5.1-arm64-arm-64bit-Mach-O |
| git_revision | 06d24c0d91c271b38eb1694d207429758660eca1 |
| connection_file | provided (redacted) |
| container | peri-r77reg-reg2-r1-b2 |
| image | ghcr.io/konghayao/peri-loom:v1.2.8 |
| peri_image_version | v1.2.8 |
| peri_image_revision | 518c40dc0aa041f1b297f6a30111bdb9d206ef55 |
| platform_label | HEAD 06d24c0 / rust v1.2.8 |
| quota_max_sessions | 16 |
| quota_max_concurrent | 100 |
| quota_requests_per_second | 500 |
| quota_max_result_bytes | 4194304 |
| started_utc | 2026-11-07T15:47:50.931855+00:00 |
| ended_utc | 2026-11-07T15:47:51.541964+00:00 |
| duration_seconds | 0.61 |
| rounds | 1 |
| warmup | 1 |
| samples | 5 |
| concurrency_requests | 100 |
| resource_before | {'mem_usage': '177.6MiB / 11.73GiB', 'cpu_percent': '1.10%', 'memory_stat': {'anon': 174927872, 'file': 183689216, 'file_dirty': 139264, 'file_writeback': 0, 'inactive_file': 174039040, 'active_file': 9654272, 'slab': 0, 'pgfault': 79043, 'pgmajfault': 58}} |
| resource_after | {'mem_usage': '198.7MiB / 11.73GiB', 'cpu_percent': '1.07%', 'memory_stat': {'anon': 195190784, 'file': 183791616, 'file_dirty': 139264, 'file_writeback': 0, 'inactive_file': 174141440, 'active_file': 9654272, 'slab': 0, 'pgfault': 83997, 'pgmajfault': 58}} |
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
| HEAD 06d24c0 / rust v1.2.8 | H1.content-20mb | json-cursor | 5 | 57.62ms | 60.60ms | 55.21ms | 60.60ms | 8,625 | 20,608,525 | — | PASS |

## 协议轮次中位数

| 场景 | 协议 | 各轮中位数 |
|---|---|---|
| H1.content-20mb | json-cursor | 57.62ms |

## 备注

- 单流场景：1 轮 × 每轮 1 次 warmup + 5 次计时；表中统计各场景实际计时样本数。
- 并发场景每个并发级别 100 次，一次运行；warmup 不计入。
- 所有请求带唯一 `X-Request-ID`；SQL 请求不自动重试。
- `SQL-only` 来自响应中的 `query_duration_ms`；cursor 无该指标，显示 `—`。
- R1 的 `result_limit` 是结果预算拒绝，属于预期行为，不计为错误。
- X1 运行配额：`max_concurrent=100`。
- 当前快照的 `projection` 基本为 NULL；H2/H3 不能代表真实投影载荷。
