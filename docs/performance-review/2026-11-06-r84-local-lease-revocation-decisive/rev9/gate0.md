# r84 revision 9 — Gate 0（冻结件）

本文件规定本 epoch 的开工门。Gate 0 与 Gate 0-X1 沿用 revision 8（已完成，证据在
`../gate0/`，只读）；revision 9 新增两道**仪器门**：Gate 0-ENTRY 与 Gate 0-BYTE。
两者都必须在 `rev9` 冻结前 PASS。

## 0. 适用范围与预算

| 项 | 规则 |
|---|---|
| 是否测量腿 | **不是**。不写 `legs/`、不写 `LEDGER.jsonl`、不计入 84 腿 |
| 重跑预算 | 独立预算，不消耗 `performance` 的 2 次重跑 |
| 证据目录 | `gate0/entry-parity/`、`gate0/byte-spans/` |
| 失败处置 | 任一不成立 ⇒ 不得开跑（`NOT_PROVEN(NP-INSTRUMENT)` / `NOT_PROVEN(NP-BYTE)`） |
| 记录 | `freeze.json.gate0_entry_byte` 记录状态、证据 sha256 与结论 |

## A. Gate 0-ENTRY（entry 记账的仪器门）

**要证明什么。** revision 8 的 B1 三腿各有 19 条 `row_count_mismatch`。归因结论
（`../stageB-fail-analysis/corrigendum-1.md` COR-1、`../stageB-fail-analysis/drop-entry-verification.md`
P1–P8）是：平台**没有丢条目**，每个被 500 rps 令牌桶拒绝的顶层 execute 被替换为一条 77 B 的
`{"type":"error","error":{"code":"quota_exceeded","message":"quota_exceeded"}}` step entry（HTTP 仍
200），随后被 `runner.py:538-541` 的 batch 分类覆盖成 `row_count_mismatch`，使
`void_conditions[1]` 不可达。

因此 Gate 0-ENTRY 要证明的是**仪器能力**，不是重新测平台：

1. **可达性**：step 级 `error_code` 不再被 batch 分类覆盖——`quota_exceeded` 必须能到达
   `classify_record` 并归为 `void`（对应 `void_conditions[1]`）。
2. **区分力**：仪器必须能区分三种形态
   - `20 ok + 1 close`（健康）⇒ `execute=20 close=1 error=0`，G5.8 PASS；
   - `k` 条 ok 被 error entry 替换 ⇒ `error=k`，带 error-entry 签名 ⇒ `platform`（B1 槽位）；
   - 整条 entry 被删除（`total` 变少）⇒ `execute=20-k` 且 `error=0` ⇒ **FAIL**（无签名）。
3. **计数正确**：`request_entries`、`response_execute_entries`、`response_close_entries`、
   `response_error_entries` 与响应体的实际结构一致，两个独立实现（`checks/check.py` 与
   `checks/second_impl.py`）逐项相等。

**执行方式。** 用冻结的 entry 模板（ok execute 243.5–243.7 B、error entry 77 B、请求体 1413 B，
均取自 revision 8 的实测反解）生成 B1 形状的响应体，再让 rev9 的驱动与 checker 走真实代码路径。
证据：`gate0/entry-parity/manifest.json` + `gate0/entry-parity/records/`。

**不证明什么（必须显式声明）。** 本 Gate 不重新测量平台，不替代 Branch 归因（引用归档报告），
也不证明真实栈上不会出现新的丢 entry 机制。真实栈的每样本 entry 记账由 G5.8 在 campaign 期间
持续核验。

## B. Gate 0-BYTE（掩码的发现式门）

**要证明什么。** `performance.byte_invariant` 规定掩码集合是**闭集**
（`query_duration_ms`、`last_insert_rowid`、`baton`），且 `response_mask_span_count` 必须等于独立
结构扫描找到的出现次数。Gate 0-BYTE 要证明：

1. **发现式**：同一请求连发 5 次，逐字节 diff；差异区间的并集**恰好等于**声明的掩码 span 集合
   （键集合与字节区间都相等）。这证明掩码不是事后挑的。
2. **一致性**：掩码器的 span 列表与独立结构扫描的 key 列表逐项相等（顺序与计数）。
3. **负向控制**：改动任一未被掩码的字节（行值、列名、状态位、分隔符）⇒ 掩码后 SHA 必须变化；
   只改 `query_duration_ms` ⇒ 掩码后 SHA 必须不变。
4. **protobuf 保真**：只重写 field 8（fixed64）与 field 4（varint）的值字节，tag 与长度字节不变；
   未知字段与字段顺序不变。

证据：`gate0/byte-spans/manifest.json` + `gate0/byte-spans/records/`。

**不证明什么。** 与 A 同理：NEW-3 记录 revision 8 的 `raw.jsonl` 不含响应 body，因此本 Gate 用
「记录形状 + wire 语法」的合成夹具做发现式检查。真实栈上的 span 计数由 G5.7 逐样本核验。

## C. Gate 0 / Gate 0-X1（沿用 revision 8）

revision 8 的 8 项 Gate 0 与 Gate 0-X1 已完成：`../gate0/README.md`、`../gate0/verify3-stageA-report.md`、
`../gate0/rerun1/`、`../gate0/rerun2/`。revision 9 **不重跑**它们，也不修改其证据；`freeze.json`
只记录它们的 identity。

## D. B1 pacing 的配额门（冻结前一次性）

连续 3 条 B1 腿（`b1-json-pipeline-c-r1-1`、`b1-json-pipeline-f-r1-1`、`b1-json-pipeline-f-r1-2`
形状）：

- `rejected_requests_total` 增量 = 0；
- `rejection_reasons_total` 无 `rate_limit`；
- pipeline 内无 `quota_exceeded`。

任一非零 ⇒ 不冻结。本项在冻结前用 Gate 0-ENTRY 的准入模型核验（块大小 20 × 22 = 441 < 500），
并在 campaign 前 3 条 B1 腿的 `metrics` 前后快照上再核一次；**不得靠重跑洗掉**。

## E. 开工前的硬检查（每次 campaign 启动）

1. `python3 -B legs/scripts/r84_campaign.py --dry-run` 必须输出 84 行；
2. `legs/scripts/resource_check.py` rc=0（`reclaimable_gib_with_inactive ≥ 3.0`、`disk_free_gb ≥ 8.0`）；
3. `lsof -nP -iTCP:25000-25083 -sTCP:LISTEN` 为空；
4. 5 个二进制 + launcher + fixture 的 sha256 与 `freeze.txt` 一致；
5. `legs/scripts/arm_selfcheck.py`（端口 24699）A 臂比例 ∈ [0.9, 1.1]；
6. `checks/check.py --mutation-matrix-v9`、`--self-test`、`--crosscheck`、`--legacy-r83` 全 PASS；
7. `checks/check.py --legs legs` 在**空** legs 目录上必须返回 `STATUS: NO_LEGS`（exit 3），
   证明 epoch 未开跑。
