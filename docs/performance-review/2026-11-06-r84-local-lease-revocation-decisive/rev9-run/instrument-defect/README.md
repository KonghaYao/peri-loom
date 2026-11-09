# r84 rev9 campaign — 冻结驱动仪器缺陷（阻断，2026-11-09）

- 角色：执行（execution）。本文件只陈述**实测事实**与影响，不做 campaign 判决。
- 现场：`/private/tmp/r84-construction/wt`，分支 `round/r84-construction`。
- 冻结包：`$D/rev9/`（`$D = docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`）。
- 触发时点：第 13 条腿（`f1-protobuf-pipeline-a-r1-1`，端口 25012）。
- 结论一句话：**冻结驱动 `rev9/legs/scripts/harness/issue28/runner.py`（sha256 `025c3ea7…`）有两个
  相互独立的缺陷，使本 epoch 的 84 腿在任何平台行为下都不可能给出可用判据**；campaign 已在第 13
  条腿处停止，12 条已完成腿的证据原样保留，未做任何补跑或改判。

## 1. 缺陷 A — pipeline entry 记账读错了响应的结构（全部 JSON pipeline 腿）

**代码位置**（冻结件，`legs/drivers.sha256` 第 12 项：
`025c3ea72081792539dd95b5edd0180cff27f7827576c8b74ea3e73ae83670c4  legs/scripts/harness/issue28/runner.py`）：

```python
# runner.py:911-920
def count_pipeline_entries(body: bytes):
    """execute / close / error / total entry counts of a Hrana pipeline reply."""
    doc = json.loads(body.decode("utf-8"))
    ents = (doc.get("pipeline") or {}).get("entries") or []     # ← 读的是 WebSocket 形态
    ...
```

平台对 `POST /db/{db}/v3/pipeline` 的 JSON 回复是 **HTTP v3 形态** `{"baton": …, "results": [...]}`
（`prototypes/v1/platform/hrana_http.go:100` 的 `Results []any \`json:"results"\``，`:835`
`body["results"] = results`），**没有 `pipeline` 键**。因此 `ents` 恒为空，函数恒返回
`(0, 0, 0, 0)`。

**现场实测**（独立 scratch 栈，端口 25084，非测量腿；证据 `probe.json`）：

```
请求： [{"type":"execute","sql":"SELECT 1","want_rows":true},{"type":"close"}]
响应： 200，312 B，top_level_keys = ["baton","results"]，has_pipeline_key = false，results_len = 2
       results_types = [["ok","execute"], ["ok","close"]]
响应体（baton 已掩码）：
  {"baton":null,"results":[{"response":{"result":{"affected_row_count":0,
   "cols":[{"decltype":null,"name":"1"}],"last_insert_rowid":null,
   "query_duration_ms":0.194542,"rows":[[{"type":"integer","value":"1"}]],
   "rows_read":0,"rows_written":0},"type":"execute"},"type":"ok"},
   {"response":{"type":"close"},"type":"ok"}]}
冻结 count_pipeline_entries(body) = [0, 0, 0, 0]        ← 实测
按 results 真实计数            = {execute:1, close:1, error:0, total:2}
```

后果（`runner.py:588-600`）：`req_entries = 0`，于是
`not (cl == 1 and er == 0 and ex == req_entries - cl)` 恒为真 ⇒ 每个样本被改写成
`outcome = "entry_mismatch"`、`error_code = "execute_entry_count_mismatch"`，
四字段全部落成 `0`。

**已实测的规模**：12 条已完成腿（F1 json，3 臂 × 2 轮 × 2 索引）共 **1,500/1,500** 个 timed 样本
全部为 `outcome=entry_mismatch`，`request_entries=0 / execute=0 / close=0 / error=0`。

**对 checker 的后果**：`checks/check.py` 的 `entry_accounting_verdict()` 对
`outcome not in (None,"","ok")` 的样本 **skip**（`:2001-2002`），所以这 1,500 个 JSON 样本不会进
G5.8 的判定集合；G5.8 只在 outcome 仍为 `ok` 的样本上求值——而 protobuf 腿正是这种情况（见缺陷 B'
与 §3）。

## 2. 缺陷 B — 在 `Measurement` 对象上调用 `.get()`（从每腿第 2 个样本起抛异常）

**代码位置**（同一冻结文件）：

```python
# runner.py:92      measurements: list[Measurement] = field(default_factory=list)
# runner.py:29-75   @dataclass class Measurement: …（没有 .get 方法）
# runner.py:608-615
if (outcome == "ok"
        and any(r.get("response_masked_sha256") not in (None, masked_sha)
                for r in self.result.measurements          # ← Measurement 对象，不是 dict
                if r.get("scenario") == spec.key           # ← 同一个错误
                and r.get("protocol") == protocol.name)):
    outcome = "mismatch"
```

**现场实测**：`Measurement` 无 `get` 属性 ⇒ `AttributeError: 'Measurement' object has no attribute 'get'`。

**真实触发证据**：第 13 条腿 `f1-protobuf-pipeline-a-r1-1`（protobuf，`outcome` 保持 `ok`）在
第 2 个样本处抛出该异常，被 `legrun.py` 的兜底捕获，写成：

```
meta.status = "FAIL"
meta.fail_reasons = ["harness_exception"]
meta.exception = "AttributeError: 'Measurement' object has no attribute 'get'"
meta.samples_timed = null；无 raw.jsonl / summary.json
meta.stop = {exit_code: 0, signal: SIGTERM}；launcher_stop = clean / terminal_proof_written /
             unresolved_operations=false / hmac_verified=true
```

**触发条件**：`outcome == "ok"` 且 `self.result.measurements` 里已有同 (scenario, protocol) 的样本
⇒ **任何腿的第 2 个样本**。当前只有 protobuf 腿满足 `outcome=="ok"`（因为缺陷 A 把 JSON 腿的
outcome 改成了 `entry_mismatch`）；一旦修好 A，JSON 腿也会立刻撞上 B。

## 3. 缺陷 A+B 的组合后果（对 rev9 判据）

| 腿类型 | 当前行为 | checker 侧后果 |
|---|---|---|
| F1 / L1 / B1 / W1 的 **JSON** pipeline 腿（12+8+16+8 = 44 条） | 全部样本 `entry_mismatch`（四字段 0） | G5.8 跳过它们（outcome 非 ok）；但每条腿的证据都带一个非 ok 的 timed outcome |
| F1 的 **protobuf** pipeline 腿（12 条） | 第 2 个样本即 `AttributeError`，腿直接 `FAIL`、无 raw | G5.8 无从判定（无 raw）；即使侥幸产出 raw，`count_pipeline_entries` 对 protobuf 字节 `json.loads` 抛 `UnicodeDecodeError`，四字段缺失 ⇒ `entry_accounting_verdict` 返回 `fail`（`:2010-2011`）⇒ **G5.8 硬 FAIL** |
| H1 / X1L / X1S | 不在 `response_entry_invariant.expected` 内 | 不触发 A/B（但 A 的 `entry_mismatch` 会污染这些腿的 `outcome_counts`） |

**protobuf 侧的实测**（`probe.json`）：

```
protobuf pipeline 响应：200，40 B，首 48 字节（hex）
  1a200a1e121c0a1a0a030a013112040a0210021800300038004193a7aca6eb89b63f1a040a020a00
json.loads(body) → UnicodeDecodeError: 'utf-8' codec can't decode byte 0x93 in position 26
count_pipeline_entries(body) → 抛同一个 UnicodeDecodeError
```

即冻结驱动对 protobuf pipeline 根本没有 entry 计数器，而 `response_entry_invariant.expected`
却明确要求 `F1.select-1|protobuf-pipeline: {request_entries:2, execute:1, close:1, error:0}`。

**结论**：rev9 的第 5 项修订（G5.8 entry 记账）在真实链路上不可执行。独立复验报告 §5.1 已把
「G5.8 未在真实数据上跑过」列为残余风险；本轮是第一次真实运行，风险成立。

## 4. 为什么不能在执行轮内修

1. `runner.py` 是冻结驱动：其 sha256 同时钉在 `rev9/legs/drivers.sha256`、`rev9/MANIFEST.sha256`、
   `rev9/freeze.txt` 与 `freeze.json` 的绑定里。改一个字节即破坏冻结身份（G1/G6.7/G6.13 全部失效）。
2. `criteria.json` 的 `fail_conditions[2]`/`retest_rule` 明确规定 entry 记账不符是 **FAIL、不是
   void**，不得补跑洗掉；本轮 12 条 JSON 腿的 `entry_mismatch` 与第 13 条腿的 `harness_exception`
   因此都只能原样保留。
3. 修复本身是**驱动语义变更**（换响应结构 + protobuf 计数器 + 修 `.get`），必须走
   「新 revision 冻结 + 新独立验证 + 新 84 腿」，不能由执行者在 rev9 内完成。

## 5. 建议的 rev10 修复与冻结前门（供协调者／下一轮）

1. `count_pipeline_entries` 改为读 `doc["results"]`（HTTP v3 形态），并保留对旧形态的显式拒绝
   （未知形态返回 `entry_count_error`，不要静默当 0）。
2. 为 protobuf pipeline 写一个 wire 级 entry 计数器（与 `hranaProtoPipelineResponse` 的编码对拍）。
3. `runner.py:608-612` 改为访问 `Measurement` 属性（或用 `r.as_record()`）。
4. **冻结前**增加一个真实响应体的 Gate 0：用真实栈跑一条 JSON 与一条 protobuf pipeline，断言
   `count_pipeline_entries` 分别返回 `(1,1,0,2)`，并把真实响应体存档（当前 Gate 0-BYTE 的样本
   是合成字节，见复验 R12）。
5. 建议同时加一条负向控制：把 `results` 里的一条 execute 替换成 error entry，G5.8 必须判 FAIL；
   把 close 删掉，必须判 FAIL —— 现有 `--mutation-matrix-v9` 只覆盖合成样本。

## 6. 本轮停止点与现场（不删、不改、不补跑）

- 已完成并提交：**12/84** 腿（`f1-json-pipeline-{a,c,f}-r{1,2}-{1,2}`），每腿一条
  `r84-leg:` 提交，LEDGER 12 行，`start_utc` 严格单调，12/12 提交落在
  `[end_utc, next start_utc)` 窗口内。
- 第 13 条腿：`legs/f1-protobuf-pipeline-a-r1-1/` 只有 `leg.txt` / `meta.json` / `metrics.json`，
  `status=FAIL`（`harness_exception`），无 `raw.jsonl`/`summary.json`，**没有 LEDGER 行、没有提交**。
  该目录原样保留，不得被当成测量腿、不得复用其 run 目录。
- 未执行 `--closing`（没有 `r84-campaign:` 提交、没有 `perf-results.json`/`retention.json`/
  `summary.md`/`invariants.json`）；未跑 SOAK 之外任何额外场景。
- 运行目录：`/private/tmp/r84-stageA-exec/runs/perf-f1-*`（12 条已完成腿 + 第 13 条腿的目录）
  保留；rev8 纪元的 36 个 run 目录已改名到 `/private/tmp/r84-stageA-exec/runs-prior-epoch-r84-rev8/`
  （178,607 个文件，移动前后逐字节相同，见 `rev9-run/preflight.txt` §7）。
- 无遗留进程：scratch 栈与全部腿的 `dev.py` 都已 SIGTERM 干净停止（`launcher_stop` =
  clean / terminal_proof_written / unresolved_operations=false / hmac_verified=true）。
- `rev9/MANIFEST.sha256` 复校：**65/66 OK**，唯一差异是 `legs/LEDGER.jsonl`（append-only 证据，
  0 → 12 行），符合「只允许 LEDGER 与新增腿文件」的约束。
