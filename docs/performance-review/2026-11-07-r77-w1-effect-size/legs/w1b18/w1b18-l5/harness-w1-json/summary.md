# Issue 28 纯 peri-loom 性能测试结果

## 环境与数据

| 项 | 值 |
|---|---|
| target | {'endpoint': 'http://127.0.0.1:19706', 'database': {'namespace': {'tenant': 'local_default', 'database': 'demo'}, 'branch': 'main'}, 'tls': False} |
| python | 3.14.7 |
| platform | macOS-26.5.1-arm64-arm-64bit-Mach-O |
| git_revision | a4e1929e36e1aa7d4f67fbef8da68a38a1574d9f |
| connection_file | provided (redacted) |
| container | peri-r77-w1b18-l5 |
| image | ghcr.io/konghayao/peri-loom:v1.2.8 |
| peri_image_version | v1.2.8 |
| peri_image_revision | 518c40dc0aa041f1b297f6a30111bdb9d206ef55 |
| platform_label | HEAD a4e1929 / rust v1.2.8 |
| quota_max_sessions | 16 |
| quota_max_concurrent | 100 |
| quota_requests_per_second | 500 |
| quota_max_result_bytes | 4194304 |
| started_utc | 2026-11-07T15:17:51.011816+00:00 |
| ended_utc | 2026-11-07T15:17:52.271989+00:00 |
| duration_seconds | 1.26 |
| rounds | 1 |
| warmup | 1 |
| samples | 20 |
| concurrency_requests | 100 |
| resource_before | {'mem_usage': '178.1MiB / 11.73GiB', 'cpu_percent': '0.47%', 'memory_stat': {'anon': 169582592, 'file': 166031360, 'file_dirty': 139264, 'file_writeback': 0, 'inactive_file': 150323200, 'active_file': 15712256, 'slab': 0, 'pgfault': 64621, 'pgmajfault': 122}} |
| resource_after | {'mem_usage': '179.1MiB / 11.73GiB', 'cpu_percent': '0.51%', 'memory_stat': {'anon': 170774528, 'file': 176197632, 'file_dirty': 139264, 'file_writeback': 0, 'inactive_file': 160489472, 'active_file': 15712256, 'slab': 0, 'pgfault': 65966, 'pgmajfault': 122}} |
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
| HEAD a4e1929 / rust v1.2.8 | W1.insert | json-pipeline | 20 | 17.64ms | 42.21ms | 14.87ms | 56.01ms | 0 | 252 | 12.48ms | — |

## 协议轮次中位数

| 场景 | 协议 | 各轮中位数 |
|---|---|---|
| W1.insert | json-pipeline | 17.64ms |

## 备注

- 单流场景：1 轮 × 每轮 1 次 warmup + 20 次计时；表中统计各场景实际计时样本数。
- 并发场景每个并发级别 100 次，一次运行；warmup 不计入。
- 所有请求带唯一 `X-Request-ID`；SQL 请求不自动重试。
- `SQL-only` 来自响应中的 `query_duration_ms`；cursor 无该指标，显示 `—`。
- R1 的 `result_limit` 是结果预算拒绝，属于预期行为，不计为错误。
- X1 运行配额：`max_concurrent=100`。
- 当前快照的 `projection` 基本为 NULL；H2/H3 不能代表真实投影载荷。
