# R77 Gate 0 裁决（协调者）

- 日期（UTC）：2026-11-07T14:43:20Z
- 当时 W1 测量腿数：0
- 冻结文件未改动（SHA-256）：
  - criteria.json f2cbf7419aa7bb44263baa0d5840a74a201890f2e2e2898ac927641a25fc2ae0
  - protocol.md b631e6d5891256d7c7419c62c8bf3a404c5708497ee0316bae95822e74828929
  - r77-block-order.json d1bdb3826bcb5085f69fbdb084309d2c28a759281d0fb0134569fa5bd251719f

## 事实

criteria.json 的 `gate0.expected_validate_session` 写的是 `{"a":20,"b":0,"b0":20}`。该值按 R76 Gate 0 的
F1 形态（每请求 1 次 `validate_session`）推导，而本轮 Gate 0 用的是 W1 写语句形态
`[execute(INSERT), close]`：会话打开与写/提交路径各校验一次，每请求 2 次，20 请求应为 40 次。

实测：a = 40、b = 0、b0 = 40。

## 裁决

Gate 0 的机制目的已满足（机制核验要素：新路径命中计数 > 0、关键计数器相对基线方向与机制一致、
能关掉就做关掉对照）：

- b = 0：候选新路径生效，authority `validate_session` 在写路径上完全消失；
- a = b0 = 40：同一份候选二进制用 `PERI_SESSION_VALIDATION_LOCAL=0` 精确恢复原行为；
- `dropped_events = 0`；三臂均 20/20 HTTP 200、outcome=ok、rows_written=1；clean stop；
  审计链 `chain_ok=true`、`head == tail`。

`expected_validate_session` 的差值是**预期值的推导口径错误**（按 F1 形态而非 W1 写形态估算），
不是机制不符。criteria.json 的 `failure_rule` 要求的动作是「停下并如实记录、解释」，执行 agent 已完成。

## 边界

- 不改动任何冻结文件；A/B 判据（`R <= 1.10`、`R0 ∈ [0.90,1.10]`、INVALID 重跑规则）完全不变。
- 本裁决发生在 W1 测量腿 0 时，尚未见到任何性能数据。
- 本裁决只针对 Gate 0 机制核验；R77 的最终判决仍由独立验证者复核原始证据后给出。

## 复核（裁决提交之后、首条 W1 腿之前）

```
$ shasum -a 256 criteria.json protocol.md r77-block-order.json
f2cbf7419aa7bb44263baa0d5840a74a201890f2e2e2898ac927641a25fc2ae0  criteria.json
b631e6d5891256d7c7419c62c8bf3a404c5708497ee0316bae95822e74828929  protocol.md
d1bdb3826bcb5085f69fbdb084309d2c28a759281d0fb0134569fa5bd251719f  r77-block-order.json
```

三条记录值与上方冻结值逐一相同；W1 测量腿数仍为 0（`legs/` 目录尚不存在）。
