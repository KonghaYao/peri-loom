# r84 rev9 阻断性仪器缺陷 — 独立复核报告

复核角色：verification（只读）。未修改项目文件、未修复缺陷、未重跑 campaign、未改判据、未提交。
现场：`/private/tmp/r84-construction/wt`，分支 `round/r84-construction`，HEAD `e5b232a7`。
工作产物只写入 `/private/tmp/r84-rev9-block-verify/`。

## 0. 结论摘要

- **V1 PASS**：冻结驱动 `runner.py` 的 sha256 `025c3ea7…` 与 `legs/drivers.sha256`、`MANIFEST.sha256` 一致，并被 `freeze.txt` 的 `drivers_sha256=` 绑定；`bda9d396`（内容冻结提交）中的历史版本也是同一 sha。
- **V2 PASS（缺陷 A 成立）**：冻结驱动 `count_pipeline_entries` 读 `doc["pipeline"]["entries"]`，而平台真实 HTTP v3 回复是 `{"baton":…,"results":[…]}`。我在独立栈（端口 25086，非测量腿）用与 12 条腿完全相同的 platform/worker 二进制抓取真实响应，冻结函数返回 `(0,0,0,0)`，按 `results` 真实计数为 `{execute:1, close:1, error:0, total:2}`。12 条腿 1,500/1,500 个 timed 样本全部 `outcome=entry_mismatch`、`error_code=execute_entry_count_mismatch`、四字段全 0、HTTP 200、rows=1、掩码 sha 全部等于 `f6d31683…`（我的独立栈也得到同一掩码 sha）。
- **V3 缺陷成立，但触发条件被夸大**：`Measurement` 是 dataclass（无 `.get`），`runner.py:608-612` 的 `r.get(...)` 最小复现抛 `AttributeError: 'Measurement' object has no attribute 'get'`；第 13 条腿 `meta.exception` 逐字相同、无 raw/summary、无 LEDGER 行、无 rev9 提交。但“任意腿的第 2 个 outcome==ok 样本”不成立：`_run_concurrency` 在全部 future 完成后才 append，X1L/X1S（20 条）不会触发；H1 cursor 走 `_cursor_measurement`，也不经过该 `.get`。修好 A 后只有 44 条**顺序** JSON pipeline 腿必撞 B，不是全部 JSON 腿。
- **V4 PASS**：protobuf pipeline 响应是二进制（真实 40 B；`json.loads` 抛 `UnicodeDecodeError`），冻结计数函数同样抛错；`response_entry_invariant.expected` 明确要求 `F1.select-1|protobuf-pipeline: {request_entries:2, execute:1, close:1, error:0}`。12 条 protobuf 腿无论 B 是否修好都无法通过。
- **V5 PASS（REV9_VIABLE=no）**：逐条排除替代计数器、豁免、重跑、换协议、错误 entry 签名、独立 checker。**另外发现 3 个执行者未报告的独立阻断项**：(C) 五戳写在 `meta["stamp"]`，checker 读 `meta` 顶层，G6.6/G6.12/G6.13 在任何完整 campaign 上都会 NP/FAIL；(D) 冻结 `check-pins.json` 把 `legs/LEDGER.jsonl` 钉成空文件，任何合法追加都会让 G1.9 FAIL 并经 `gate_mapping` 折成 NOT_PROVEN(NP-VOID)；(E) protobuf 根本没有 wire 级 entry 计数器（与 A 的 JSON 结构错误独立）。
- **V6 PASS（带两点澄清）**：当前 MANIFEST 66 行中 65 行匹配，唯一差异是 `legs/LEDGER.jsonl`（0→12 行）；rev8 35 腿 raw 35/35、12 个冻结路径 12/12；改名存档 36 个目录、178,607 个文件，移动前后清单逐字节相同；端口 25000–25086 无监听、无 campaign 进程/容器、`peri-r71-diag` 自 2026-11-05 起未重启；未 push、未打 tag、local `main=ea63e9f6`、提交链与 48 个 untracked 项均符合。澄清见 V6。
- **总体**：两个主张缺陷均真实存在，核心 BLOCKED 结论成立；但执行者的“两处”表述不完整，影响范围、触发条件与个别证据列有偏差。**CONFIRMS_BLOCKER=yes；REV9_VIABLE=no。**

---

## V1 驱动身份

### Check: `runner.py` 的 sha256 与冻结清单一致
**Command run:**
```
cd .../rev9 && shasum -a 256 legs/scripts/harness/issue28/runner.py
grep 'runner.py' legs/drivers.sha256
PYTHONDONTWRITEBYTECODE=1 python3 -B  # 逐行重算 MANIFEST.sha256 的 66 行
```
**Output observed:**
```
025c3ea72081792539dd95b5edd0180cff27f7827576c8b74ea3e73ae83670c4  legs/scripts/harness/issue28/runner.py

025c3ea72081792539dd95b5edd0180cff27f7827576c8b74ea3e73ae83670c4  legs/scripts/harness/issue28/runner.py  lines=956 bytes=41554

manifest rows: 66
missing: []
mismatch count: 1
MISMATCH ('legs/LEDGER.jsonl', 'e3b0c442…', '81cf5ae0…')
```
**Result: PASS**。`runner.py` 在三处清单中一致；MANIFEST 唯一差异是 campaign 追加后的 LEDGER。

### Check: 冻结包绑定（freeze 身份）
**Command run:**
```
grep -n -i 'drivers.sha256\|drivers_sha256\|MANIFEST' .../rev9/freeze.txt .../rev9/freeze.json
git rev-parse bda9d3968d2d984eff762503ba2c8a882eaacd46^{tree}
git show bda9d396:.../rev9/legs/scripts/harness/issue28/runner.py | shasum -a 256
```
**Output observed:**
```
freeze.txt:52  legs/drivers.sha256  sha256=c8c38dce6fc67fcb18335b5600b0d5061bdb8f987aae8b375a9da019c2a75629 lines=31 bytes=3381
freeze.txt:103 drivers_sha256=legs/drivers.sha256 sha256=c8c38dce6fc67fcb18335b5600b0d5061bdb8f987aae8b375a9da019c2a75629 lines=31 bytes=3381
MANIFEST.sha256 同时包含 c8c38dce…  legs/drivers.sha256 与 025c3ea7…  legs/scripts/harness/issue28/runner.py

freeze_commit tree: 96248b81766697d1490b2d473ba35cacce35fcff
leg.txt freeze_tree: 96248b81766697d1490b2d473ba35cacce35fcff
historical runner sha at bda9d396: 025c3ea72081792539dd95b5edd0180cff27f7827576c8b74ea3e73ae83670c4
```
**Result: PASS**。驱动是冻结包的一部分，且 12 条腿运行的实际文件与冻结提交中的文件同 sha。

---

## V2 缺陷 A（entry 记账读错响应结构）

### Check: 冻结实现语义
**Command run:**
```
nl -ba legs/scripts/harness/issue28/runner.py | sed -n '908,922p'
grep -n -A 8 'def parse_pipeline_json' legs/scripts/harness/issue28/hrana.py
```
**Output observed:**
```
911	def count_pipeline_entries(body: bytes):
912	    """execute / close / error / total entry counts of a Hrana pipeline reply."""
913	    doc = json.loads(body.decode("utf-8"))
914	    ents = (doc.get("pipeline") or {}).get("entries") or []
...
920	    return ex, cl, er, len(ents)
```
同一冻结 harness 的 `hrana.py:269-275` 却按真实形态解析：
```
274	    results: list[PipelineResult] = []
275	    for entry in document.get("results") or []:
```
**Result: PASS**。同一文件包内自相矛盾：解析器读 `results`，计数器读 `pipeline.entries`。

### Check: 平台源码写出点
**Command run:**
```
cd /Users/kk/code/peri-loom/prototypes/v1/platform
sed -n '96,103p' hrana_http.go
sed -n '829,837p' hrana_http.go
grep -rn '"pipeline"' --include=*.go .
```
**Output observed:**
```
type hranaResponse struct {
	Baton   *string `json:"baton"`
	Results []any   `json:"results"`
}
...
835		body["results"] = results
```
全平台只有路由判断里出现 `"pipeline"`（`/db/.../v3/pipeline` 的 URL 片段），没有任何响应体写出 `pipeline.entries`。
**Result: PASS**。平台 HTTP v3 真实形态是 `{baton, results}`。

### Check: 独立运行时复现（真实链路）
**Command run:**
```
# 独立 scratch 栈，端口 25086，非测量腿；使用与 12 条腿相同的二进制
PERI_HRANA_EXPERIMENTAL=1 PERI_RUST_BINARY=.../peri-loom-cand PERI_PLATFORM_BINARY=.../peri-platform-cand \
  python3 -B dev.py --run-dir /private/tmp/r84-rev9-block-verify/stack2 --no-build --listen 127.0.0.1:25086
# 然后用冻结 harness 的 HranaClient 发 [execute SELECT 1, close]
```
二进制 sha 核对（与 leg.txt 相同）：
```
a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560  peri-platform-cand
b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61  peri-loom-cand
```
**Output observed:**
```
JSON status 200 bytes 323
BODY: {"baton":null,"results":[{"response":{"result":{"affected_row_count":0,"cols":[{"decltype":null,"name":"1"}],"last_insert_rowid":null,"query_duration_ms":0.072792…,"rows":[[{"type":"integer","value":"1"}]],"rows_read":0,"rows_written":0},"type":"execute"},"type":"ok"},{"response":{"type":"close"},"type":"ok"}]}

top_level_keys ['baton', 'results'] has_pipeline_key False results_len 2
results_types [['ok', 'execute'], ['ok', 'close']]
frozen count_pipeline_entries = (0, 0, 0, 0)
correct from results = {'execute': 1, 'close': 1, 'error': 0, 'total': 2}
masked_sha256 f6d316830bc075fc88bdaf3d97da31aa190af863c93a820cfc2c6f1c8e95eee5 bytes 305 spans ['query_duration_ms']
```
**Result: PASS**。真实响应喂给冻结函数得到 `(0,0,0,0)`；掩码 sha 与 12 条腿的 1,500 个样本完全一致。独立栈已 SIGTERM 干净停止（`launcher-stop outcome=clean / reason=terminal_proof_written / unresolved_operations=false`）。

### Check: 12 条腿的统计后果
**Command run:**
```
PYTHONDONTWRITEBYTECODE=1 python3 -B  # 逐腿读取 raw.jsonl，统计 phase=timed
```
**Output observed:**
```
TOTAL samples 1500 entry_mismatch 1500 pct 100.0
all four fields zero: True
statuses {200} rows {1}
distinct masked sha count 1 ['f6d316830bc075fc88bdaf3d97da31aa190af863c93a820cfc2c6f1c8e95eee5']
errorcodes {'execute_entry_count_mismatch': 1500}
outcomes {'entry_mismatch': 1500}
```
冻结 checker 的直接分类：
```
sample record outcome/error_code: entry_mismatch execute_entry_count_mismatch error_entries= 0
classify_record -> fail
entry_accounting_verdict -> ('skip', [])
12-leg aggregate classify: {'fail': 1500}
```
**Result: PASS**。平台行为正常（200/rows=1/掩码字节一致），污染来自仪器；且样本不是“被 G5.8 跳过就无害”——`classify_record` 把它们计为 fail。

### Check: 影响范围（执行者陈述的修正）
**Command run:**
```
# 按冻结 plan.txt 统计协议分布
python3 -B: Counter((scenario, protocol))
```
**Output observed:**
```
json-pipeline legs 64   protobuf-pipeline legs 12   cursor legs 8
```
执行者 README 写“F1/L1/B1/W1 的 JSON pipeline 腿（12+8+16+8 = 44 条）”，漏掉了 **X1L 4 + X1S 16 = 20 条 JSON pipeline 腿**。X1 也走 `_pipeline_measurement`，`count_pipeline_entries` 同样把每个样本改写成 `entry_mismatch`。因此缺陷 A 影响 **64 条** JSON pipeline 腿，而不是 44 条；X1 不是“只污染 outcome_counts”，而是 fail-class（我们已用 `classify_record` 验证）。
**Result: FAIL（针对执行者的影响范围陈述）**。缺陷本身成立，但范围被低估。

---

## V3 缺陷 B（对 Measurement 调用 `.get()`）

### Check: 类型与最小复现
**Command run:**
```
nl -ba runner.py | sed -n '604,616p'
grep -n -A 45 '^class Measurement' runner.py
python3 -B: 构造 Measurement，调用 .get() 与 runner 的 any(...) 谓词
```
**Output observed:**
```
29	class Measurement:
...
71	    def as_record(self) -> dict:
（没有 get 方法）

608	                if (outcome == "ok"
609	                        and any(r.get("response_masked_sha256") not in (None, masked_sha)
610	                                for r in self.result.measurements
611	                                if r.get("scenario") == spec.key
612	                                and r.get("protocol") == protocol.name)):

type: Measurement isinstance dict: False
has get: False
DIRECT .get -> AttributeError: 'Measurement' object has no attribute 'get'
RUNNER PREDICATE (outcome==ok, 1 prior sample) -> AttributeError: 'Measurement' object has no attribute 'get'
with outcome=entry_mismatch: predicate evaluated? False (no exception: short-circuit)
```
**Result: PASS**。缺陷真实存在；且 A 先把 outcome 改成 `entry_mismatch` 时，B 的谓词被短路，这解释了 JSON 腿为何能跑完而 protobuf 腿崩。

### Check: 第 13 条腿的现场
**Command run:**
```
python3 -B: 读取 legs/f1-protobuf-pipeline-a-r1-1/meta.json
ls legs/f1-protobuf-pipeline-a-r1-1
wc -l legs/LEDGER.jsonl
git log --all --oneline --grep='f1-protobuf-pipeline-a-r1-1'
```
**Output observed:**
```
status = "FAIL"
fail_reasons = ["harness_exception"]
exception = "AttributeError: 'Measurement' object has no attribute 'get'"
stop = {"stopped": true, "exit_code": 0, "signal": "SIGTERM", ...}
launcher_stop = {"outcome": "clean", "reason": "terminal_proof_written", "unresolved_operations": false, ...}
raw_sha256 = null
files: leg.txt meta.json metrics.json   （无 raw.jsonl / summary.json）
LEDGER.jsonl: 12 行（无第 13 条腿的行）
```
提交侧有一个**必须区分的陷阱**：`git log --all --grep=…` 会命中
```
26c0a9f9 r84-leg: leg_id=f1-protobuf-pipeline-a-r1-1 … criteria_sha16=a31caaac7ae7f9c0 freeze=0de49d9a…
```
但这是 **rev8** 的提交（criteria `a31caaac`、freeze `0de49d9a`，2026-11-09T05:18:16Z，早于 rev9 冻结 06:48:58Z），存在于 rev8 的 `$D/legs/f1-protobuf-pipeline-a-r1-1/`（有 raw）。rev9 的 leg13 没有提交。
**Result: PASS**（缺陷与 leg13 现场成立）；但执行者的 `legs-facts.tsv` 给第 13 条腿填了 `leg_commit=26c0a9f9…`——这是 rev8 同名腿的提交，和“无提交”自相矛盾。见“与执行者陈述不符”。

### Check: 触发条件是否“任意腿的第 2 个 outcome==ok 样本”
**Command run:**
```
grep -n 'measurements.append\|_run_concurrency\|_run_standard\|_run_write\|_run_baton' runner.py
sed -n '170,260p' runner.py
sed -n '330,395p' runner.py
```
**Output observed（关键代码路径）:**
```
186	                    self.result.measurements.append(measurement)      # _run_standard: 每样本后立即 append
213	                        self.result.measurements.append(measurement)  # _run_write
251	                            self.result.measurements.append(measurement) # _run_baton
338	        self._request_once(... phase="warmup" ...)                   # _run_concurrency 的 warmup 结果丢弃、不 append
358	                for future in concurrent.futures.as_completed(futures):
385	            for item in measurements:
385	                self.result.measurements.append(item)                # 全部 future 完成后才 append
492	                return self._cursor_measurement(...)                 # cursor 路径，唯一 .get 不在其中
```
**Result: FAIL（执行者的“任意腿”表述过宽）**。
- 顺序腿（`_run_standard` / `_run_write` / `_run_baton`）：第 2 个样本即触发，包括 warmup 第 2 个；正确。
- X1L/X1S（`_run_concurrency`，20 条）：所有 `_request_once` 在 future 内完成，`self.result.measurements` 仍为空，`any([])` 为 False，不会触发 B。warmup 的 Measurement 也没有被 append。
- H1（json-cursor，8 条）：走 `_cursor_measurement`，文件里唯一的 `r.get(` 在 `_pipeline_measurement`，不会触发。
- “修好 A 后 JSON 腿必然撞 B”：只对 44 条**顺序** JSON pipeline 腿（F1 12 + L1 8 + B1 16 + W1 8）成立；20 条 X1 + 8 条 H1 不成立。

---

## V4 protobuf 路径

### Check: 响应是二进制，冻结计数器抛错
**Command run:**
```
python3 -B: 用冻结 HranaClient 发 pipeline_protobuf；json.loads；count_pipeline_entries；second_impl.count_pipeline_entries
```
**Output observed:**
```
PROTO status 200 bytes 40 hex 1a200a1e121c0a1a0a030a013112040a021002180030003800414142942f6821a93f1a040a020a00
protobuf json_parses = False; UnicodeDecodeError: 'utf-8' codec can't decode byte 0x94 in position 28: invalid start byte
frozen count on protobuf raised UnicodeDecodeError: 'utf-8' codec can't decode byte 0x94 in position 28: invalid start byte
second_impl.count_pipeline_entries(json real body) = {'execute': 0, 'close': 0, 'error': 0, 'total': 0}
second_impl on protobuf raised UnicodeDecodeError: 'utf-8' codec can't decode byte 0x94 in position 28: invalid start byte
```
**Result: PASS**。冻结驱动对 protobuf pipeline 没有 entry 计数器；所谓“独立实现” `second_impl.py` 不仅同样读 `pipeline.entries`，也同样对 protobuf 抛 `UnicodeDecodeError`。

### Check: 判据要求 protobuf 记账
**Command run:**
```
python3 -B: 读取 criteria.json performance.response_entry_invariant.expected
```
**Output observed:**
```
"F1.select-1|protobuf-pipeline": {
  "request_entries": 2,
  "execute": 1,
  "close": 1,
  "error": 0
}
```
**Result: PASS（12 条 protobuf 腿无法通过）**。
- 当前：第 13 条腿在第 2 个样本即 AttributeError，无 raw；后续 11 条同形。
- 即使修好 B：`entry_count_error` 被捕获，outcome 仍为 ok，四字段为 None；`entry_accounting_verdict` 返回 `fail`（`fields missing`），G5.8 硬 FAIL。
- 即使再修好 A 的 JSON 结构：protobuf 仍需独立的 wire 级计数器；冻结驱动没有。

---

## V5 rev9 是否真的无合规路径

### Check: 冻结文本的规则边界
**Command run:**
```
python3 -B: 读取 criteria.json 的 performance.verdict_rules / void_conditions /
  void_conditions_v84 / instrument_conditions_v84 / fail_conditions /
  response_entry_invariant / verdict.merge_policy_override_v84 / revision_9
cat protocol.md H-decisions.md
grep -n 'entry_accounting_verdict\|classify_record\|gate_mapping' checks/check.py
cat checks/check-pins.json
```
**Output observed（关键原文）:**
```
failure_conditions[2]:
  "任一 timed 样本的 pipeline entry 记账不符（response_execute_entries != request_entries - response_close_entries，
   或 response_close_entries != 1，或 response_error_entries != 0）⇒ FAIL，不是 void；不得按 void_procedure 重跑。
   唯一例外：mode == 'platform_known_gap_error_entry_signature' 且 response_error_entries > 0 且场景属 mode_b_scenarios
   ⇒ NOT_PROVEN(NP-PLATFORM)；response_error_entries == 0 的记账不符无此例外"

retest_rule:
  "补跑只用于 performance.void_conditions 列出的条件 … pipeline entry 记账不符在 fail_conditions[2]，
   是 FAIL、不是 void，不得靠补跑洗掉"

response_entry_invariant.mode = "platform_known_gap_error_entry_signature"
mode_b_scenarios = ["B1.batch-20|json-pipeline"]
mode_change_control = "mode 与 mode_b_scenarios 在冻结时固定，运行中不得更改"

instrument_conditions_v84[0] (V10):
  condition = "某轮 C 臂 slow_rate > 0.35"；effect = concurrency_x1 与 soak NOT_PROVEN(NP-INSTRUMENT)
  not_void = "本条件不是 void，不得据此重跑"

verdict.merge_policy_override_v84:
  "r84 中任何 NOT_PROVEN 一律不得合入"
```
`classify_record` 对 `outcome == "entry_mismatch"` 的处理：
```
1443	    if rec.get("outcome") == "entry_mismatch":
1444	        if scenario_key_name in (platform_scenarios or set()) and \
1445	                int(rec.get("response_error_entries") or 0) > 0:
1446	            return "platform"
1447	        return "fail"
```
**Result: PASS**。

### Check: 逐条排除“合法机制”
**Command run:** 阅读/验证下列对象与代码路径。
**Output observed / 排除理由:**

| 候选合法机制 | 冻结文本/代码事实 | 排除 |
|---|---|---|
| 替代计数器 | checker 只消费 `raw.jsonl` 的 `request_entries/response_execute_entries/response_close_entries/response_error_entries`；这些字段由冻结 driver 产生。`second_impl.py` 是 crosscheck oracle，不是 producer，且同样读 `pipeline.entries`。 | 无合法 producer；离线重算/回填 raw 属篡改证据。 |
| 允许豁免 | `mode` 固定为 `platform_known_gap_error_entry_signature`；`mode_b_scenarios` 只有 B1；例外要求 `response_error_entries > 0`。实测 1,500 条全部 `response_error_entries=0`；F1/L1/W1/X1 不在 mode_b。 | 不适用。 |
| 允许重跑 | `retest_rule` 是闭集 void 条件；`fail_conditions[2]` 明确“FAIL，不是 void，不得补跑洗掉”；V10 只有 C 臂 slow_rate>0.35，不是 void。 | 不适用；即使重跑，冻结 driver 重复 A/B。 |
| 不同协议路径 | `plan.txt` 固定 84 腿：JSON pipeline 64、protobuf pipeline 12、cursor 8。pipeline 腿是必需的；cursor 不能替代 pipeline 的统计门。 | 不可行。 |
| 错误 entry 签名 | 需要 `response_error_entries > 0` 且场景属 B1。实测 `error=0`；F1/L1/W1/X1 不在 mode_b。 | 不适用。 |
| checker 的独立实现 | 判决只认 `checks/check.py --legs`；`second_impl.py` 只用于 `--crosscheck`，且复制了同一结构错误；`--legacy-r83` 是 R83 数字回放，不是 rev9 判决。 | 不可行。 |
| 修 driver/checker 后继续叫 rev9 | 改 `runner.py` 或 `checks/check.py` 都改变冻结包身份（drivers.sha256 / MANIFEST / freeze.txt / check-pins）。即使 checker 不重算 driver sha，这也不是“冻结件不变”。 | 不可行。 |

### Check: 12 条已完成腿的处置（按冻结文本原文）
**Command run:**
```
python3 -B: classify_record 对 12 腿 1,500 样本；读取 fail_conditions[2]/retest_rule/protocol.md §8
```
**Output observed:**
```
12-leg aggregate classify: {'fail': 1500}
```
**Result: PASS（按冻结文本，12 条腿必须保留且计 FAIL，不是仪器无效）**。
- **必须保留**：`fail_conditions[2]` 与 `retest_rule` 明确“FAIL，不是 void；不得补跑洗掉”；protocol.md §8 同义。
- **计 FAIL**：`classify_record` 对 `outcome=entry_mismatch` 且 `response_error_entries=0` 返回 `fail`；mode 例外不成立。冻结文本没有“仪器缺陷可把 fail 改判为仪器无效”的条款；`instrument_conditions_v84` 的 V10 只覆盖 C 臂 slow_rate>0.35。
- **第 13 条腿不是同一条规则**：它没有 timed 样本（无 raw），`fail_conditions[2]` 的“任一 timed 样本”不字面适用；它是一条缺数据的不完整腿，按 `verdict_rules.NOT_PROVEN` 的“采集缺失”最多是 NP-INSTRUMENT/NOT-RUN，不能当测量腿。执行者把 12 条 JSON 腿的 `entry_mismatch` 与第 13 条的 `harness_exception` 一起归到 `fail_conditions[2]`，**不精确**。

### Check: 执行者未报告的独立阻断项 C / D
**Command run:**
```
cd .../rev9 && PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --legs legs --criteria criteria.json \
  --quiet --json-out /private/tmp/r84-rev9-block-verify/checker-12legs.json
python3 -B: 从 json-out 提取 G1.9 / G6.6 / G6.12 / G6.13
python3 -B: 用 check.Leg 读取 meta 顶层 vs meta.stamp
```
**Output observed:**
```
G1.9   FAIL  1 frozen file(s) drifted from check-pins.json frozen_files:
             ['legs/LEDGER.jsonl: 81cf5ae08a0f228b/12/3672 != pin e3b0c44298fc1c14/0/0']
G6.6   NOT_PROVEN  no leg carries the 5 stamp fields
G6.12  NOT_PROVEN  per-leg criteria_commit not a single value ([]) => ancestry not checkable
G6.13  FAIL       freeze_tag_object is not a single value: []

meta top-level criteria_sha256: None
meta.stamp.criteria_sha256: b0ba48200f155296c2f2b6f87c43e71a50ed6d8e8c4135959b10afc74bf5a4b5
leg.txt criteria_sha256: b0ba48200f155296c2f2b6f87c43e71a50ed6d8e8c4135959b10afc74bf5a4b5

gate_mapping: G1/G2/G6/G7b/A-series FAIL -> NOT_PROVEN(NP-VOID)
```
**Result: PASS（发现成立；这是执行者漏报的独立阻断项）**。
- **C（checker/driver schema 不匹配）**：`legrun.py:326` 把五戳放在 `meta["stamp"]`；`check.py` G6.6/G6.12/G6.13 读 `leg.meta.get("criteria_sha256")` 等顶层键。`r84_campaign.py:122` 自己也是读 `meta.get("stamp")`，证明生产者知道嵌套位置，checker 不知道。任何完整 84 腿都会得到同样的 NP/FAIL。
- **D（check-pins 把 LEDGER 钉成空文件）**：`checks/check-pins.json` 的 `frozen_files["legs/LEDGER.jsonl"] = {sha256: e3b0c442…, lines: 0, bytes: 0}`；`verify_frozen_files` 对所有条目逐字节比较，没有 LEDGER 例外。protocol.md §7 要求每腿 append 一行，因此**任何合法 campaign 一追加就 G1.9 FAIL**，并且 `gate_mapping` 把 G1 的 FAIL 折成 NOT_PROVEN(NP-VOID)（不是 PASS）。即使 A/B/protobuf 全部修好，当前冻结 check-pins 也过不了 G1.9。
- 说明：我这次 checker 运行只有 13/84 腿、没有 `--closing`，因此 G2.x/G3.7/G6.7/G6.8/G6.10/G6.11 的 FAIL 是“不完整 campaign”的伪影；C/D 是结构性的，与腿数无关（元数据/清单在完整运行时同样如此）。

### Check: REV9_VIABLE 裁定
**Command run:** 上述冻结文本、checker 代码、12 腿数据、独立栈复现。
**Output observed:** 无任何合法机制可同时满足“冻结件不变”与“产出有效 84 腿判决”。
**Result: PASS（REV9_VIABLE: no）**。

---

## V6 证据与环境完整性

### Check: 冻结 rev9 清单与 LEDGER
**Command run:**
```
python3 -B: 逐行重算 MANIFEST.sha256
wc -l legs/LEDGER.jsonl
python3 -B: 验证每行 raw_sha256 == legs/<id>/raw.jsonl 的 sha256
```
**Output observed:**
```
manifest rows: 66
mismatch count: 1  ('legs/LEDGER.jsonl', 'e3b0c442…', '81cf5ae0…')
LEDGER rows 12
raw sha mismatches 0 []
```
**Result: PASS**。65/66 匹配，唯一差异是 LEDGER 0→12 行 append；12 行的 raw_sha256 全部与腿 raw 一致。

### Check: rev8 35 腿与 12 个冻结路径
**Command run:**
```
python3 -B: 按 rev9/legs/_prior-epoch-r84-rev8/MANIFEST.sha256 逐腿比对 raw.jsonl 的 sha256/size
python3 -B: 按顶层 freeze.txt 的 12 个冻结路径逐项重算 sha256
```
**Output observed:**
```
rows 35
missing []
mismatch 0 []
（12 个 rev8 冻结路径）
OK criteria.json / thresholds.json / protocol.md / gate0.md / adversarial.md /
   checks/thresholds.json / freeze.json / checks/check-pins.json / checks/check.py /
   checks/second_impl.py / r84-criteria-delta.md / FREEZE.md
mismatches 0 of 12
```
**Result: PASS**。

### Check: rev8 36 个 run 目录改名后内容不变
**Command run:**
```
ls /private/tmp/r84-stageA-exec/runs-prior-epoch-r84-rev8 | wc -l
find ... -type f | wc -l
wc -l /private/tmp/r84-preflight-runmanifest.txt /private/tmp/r84-preflight-runmanifest-after.txt
shasum -a 256 两个清单
cmp 两个清单
python3 -B: 随机 300 行 + 首尾行重算 sha256/size
```
**Output observed:**
```
count_dirs=36
178607
178607 / 178607
c6bfe86c408588231eb2fd52d53f531fd93b77fd653e84659d0e55a13550ecea （两份相同）
cmp: IDENTICAL
sampled 300 of 178607 mismatches 0 []
boundary 0/178606 True True
```
**Result: PASS**。改名保留，不是删除；内容与移动前清单逐字节一致。

### Check: 进程/容器/卷/端口
**Command run:**
```
lsof -nP -iTCP -sTCP:LISTEN | awk '$9 ~ /:250[0-8][0-9]$/'
ps aux | grep -E 'r84_campaign|legrun\.py|dev\.py|peri-platform|peri-loom-v1'
docker ps -a --format '{{.Names}}\t{{.Status}}' | grep -Ei 'r84|perf|stage'
docker inspect -f '{{.Name}} created={{.Created}} started={{.State.StartedAt}} restarts={{.RestartCount}}' peri-r71-diag
docker volume ls --format '{{.Name}}' | grep -Ei 'r84|perf|stage|rev9'
```
**Output observed:**
```
（端口 25000–25086 无输出）
kk 10309 … /private/tmp/r81v2/target-cand/release/peri-loom-v1 owned-worker http://127.0.0.1:60126 …（既有 r81 worker，非 campaign）
（无 r84/perf/stage 容器）
/peri-r71-diag created=2026-11-05T02:20:48Z started=2026-11-05T02:20:48Z restarts=0
peri-r74-probe-f1-stagea-data（既有 R74 卷）
```
**Result: PASS（带说明）**。无 r84 campaign 容器/卷/进程；端口干净；`peri-r71-diag` 自 2026-11-05 起未重启（无法证明期间无人 `docker exec`，但无状态变化）。我的独立栈（25085/25086）已全部停止。

### Check: git 状态
**Command run:**
```
git rev-parse main; git rev-parse HEAD; git log --oneline -15
git status --porcelain | wc -l; git status --porcelain | awk '{print $1}' | sort | uniq -c
git tag --points-at HEAD; git for-each-ref refs/remotes | grep -i r84
GIT_TERMINAL_PROMPT=0 git ls-remote --heads origin round/r84-construction main
```
**Output observed:**
```
main = ea63e9f69ba07458cdf150b1dc1c967faf1c61de
HEAD = e5b232a75777c90f282572fd2ec07a8c9c4af7f9
父链：c194447d -> 9a1af5ef -> 58c32025 -> … -> ca6f8689 -> e5b232a7
       b2c70056 -> c194447d
rev9 r84-leg 提交（criteria_sha16=b0ba）计数 = 12
status = 48（全部 ??；无 modified tracked）
tags_at_HEAD = 0
remote refs matching r84 = none
git ls-remote: d79b7f4b… refs/heads/main   （没有 round/r84-construction）
untracked breakdown: rev9/legs 13 项 + 顶层 rev8 legs 35 项 = 48
```
**Result: PASS（带两点澄清）**。
- 未 push：远端无 `round/r84-construction`；本地无 upstream；HEAD 无 tag。local `main` 仍是 `ea63e9f6`（符合任务要求）。
- **澄清 1**：`origin/main` 的 ref 是 `d79b7f4b…`，与 local `main=ea63e9f6` 不同；这是既有分叉，不能由本次复核判定原因，也不是 campaign push 的证据。
- **澄清 2**：相对 `freeze_commit=bda9d396`，`git diff bda9d396..HEAD` 显示 `MANIFEST.sha256`、`checks/check-pins.json`、`freeze.json`、`freeze.txt` 也被改过。改动全部来自 **identity commit `79015b1a`（2026-11-09T06:54:21Z）**，早于第一条腿 `07:15:52Z`，是“写回 freeze_commit”的冻结元数据步骤；campaign 开始后只追加了 LEDGER。按“最终冻结包（首腿前）”口径，V6 的“唯一差异 LEDGER”成立；按“`bda9d396` 提交内的字节”口径，不成立。这个差异必须在后续引用时写清。

---

## 与执行者陈述不符的事实（必须显式记录）

1. **“两处仪器缺陷”不完整**：至少还有 3 个独立阻断项：
   - **C**：五戳在 `meta["stamp"]`，checker 读 `meta` 顶层 → G6.6/G6.12/G6.13 在任何完整 campaign 上 NP/FAIL。
   - **D**：`check-pins.json` 把 `legs/LEDGER.jsonl` 钉成空文件 → 合法 append 后 G1.9 FAIL → `gate_mapping` 折成 NOT_PROVEN(NP-VOID)。
   - **E**：protobuf pipeline 没有 wire 级 entry 计数器（与 A 的 JSON 结构错误独立）。
   这些不是“平台行为”问题，也不是执行者报告的 A/B。
2. **“改一个字节即破坏冻结身份（G1/G6.7/G6.13 全部失效）”不准确**：`check.py` 不重算 `runner.py` 的 sha256；G1.9 只校验 `legs/drivers.sha256` **清单文件本身**（以及 check-pins 的其它 frozen_files），G6.7 是 post-hoc downgrade，G6.13 是 tag object，三者都不会因为 `runner.py` 被改而自动失败。驱动身份的实际约束是外部 MANIFEST / freeze.txt / preflight / 人工复核；这是检测缺口，不是可用的合法路径。
3. **“任意腿的第 2 个 outcome==ok 样本”过宽**：X1L/X1S（`_run_concurrency`，20 条）在所有 future 完成后才 append，`self.result.measurements` 构建期间为空，不会触发 B；H1 cursor（8 条）走 `_cursor_measurement`，不经过该 `.get`。正确说法是“顺序腿（F1/L1/B1/W1/H1 中的 pipeline 顺序腿）的第 2 个样本”。
4. **“44 条 JSON pipeline 腿”低估**：冻结 plan 中 JSON pipeline 共 64 条（F1 12 + L1 8 + B1 16 + X1L 4 + W1 8 + X1S 16）。X1 也会被 A 改写成 `entry_mismatch` 并被 `classify_record` 计为 fail，不是“只污染 outcome_counts”。
5. **“修好 A 后 JSON 腿必然撞 B”过宽**：只有 44 条顺序 JSON pipeline 腿必撞；20 条 X1 和 8 条 H1 不会。
6. **第 13 条腿与 `fail_conditions[2]`**：第 13 条没有 timed 样本（无 raw），`fail_conditions[2]` 的“任一 timed 样本”不字面适用；它是不完整腿/NP-INSTRUMENT（采集缺失），不是 entry-mismatch 的 FAIL 样本。执行者把两者合并表述不精确。
7. **`legs-facts.tsv` 的第 13 行 `leg_commit=26c0a9f9…` 是 rev8 的同名腿提交**（criteria `a31caaac` / freeze `0de49d9a`，05:18:16Z，早于 rev9 冻结），与 README 的“无提交”矛盾；应改为空或标注 rev8。
8. **“G5.7 未在真实数据上跑过”这一残余风险表述**：实际上 12 腿的 raw 已经让 G5.7 在 checker 下报 FAIL（`duration spans 1 != expected 0`），原因是 A 把 `response_execute_entries` 改成 0，而 `query_duration_ms` 仍被掩码 1 次；这是 A 的下游后果，不是独立缺陷。G5.7 的 `payload_probe.byte_identity` 在我的部分运行中 absent，是因为没有 `--closing`（`aggregate.py` 才会生成 `perf-results.json.byte_identity`），不应据此判缺陷。
9. **“WebSocket 形态”未证实**：仓库的 `hrana_ws.go` 也没有写出 `pipeline.entries`；更直接的证据是同一 frozen harness 的 `parse_pipeline_json` 读 `results`。不必依赖“WS 形态”解释，A 是包内不一致。

---

## 未验证项 / 无法复现项

- **未重跑 84 腿 campaign**（任务禁止）。所有“后续腿会怎样”的结论来自冻结 plan、代码路径与 12 腿实测/13 腿崩溃的组合推理，不是 84 腿实测。
- **未修改 driver 来实测“修好 A 后”的行为**（任务禁止）。这是静态推理 + 最小 in-process 复现；X1/H1 的免疫结论来自 `_run_concurrency`/`_cursor_measurement` 的代码路径。
- **未运行 `--closing`**；因此 `legs/perf-results.json` 不存在，G3.7/G5.7 payload 探针/部分 G6 的 NP/FAIL 是“未收尾”的伪影，不作为独立缺陷判据。C/D 的结构性结论不依赖 closing。
- **未验证 `pipeline.entries` 这一 shape 的确切来源**；只能证明它不是平台 HTTP v3 的回复，也不是本仓库 `hrana_ws.go` 写出的形状；同包 `parse_pipeline_json` 已证明正确 shape 是 `results`。
- **未对 patched driver/checker 做实际绕过测试**（禁止修改）；“checker 不重算 driver sha”是代码阅读结论（`checks/check-pins.json` 的 frozen_files 不含 runner.py，`check.py` 不读 MANIFEST/freeze.txt）。这属于完整性缺口，不是合法路径。
- **`origin/main=d79b7f4b` 与 local `main=ea63e9f6` 的分叉原因未追查**；只能确认远端没有 `round/r84-construction`、HEAD 无 tag、local main 未动。
- **未检查 `/private/tmp/peri-r75/`**（任务禁止，含明文 token）。
- **未证明 `peri-r71-diag` 期间没有任何 `docker exec`**；只能证明 StartedAt/RestartCount 未变、状态 running。
- **未做真实掉电/崩溃恢复**；与本次仪器缺陷无关。

---

## 复核实际执行的命令（汇总）

- V1：`shasum -a 256 runner.py`、逐行 MANIFEST 校验、`git show bda9d396:… | shasum`、`git rev-parse …^{tree}`。
- V2：`nl -ba runner.py`、`hrana_http.go` 源码、独立 `dev.py` 栈 25086 + 冻结 `HranaClient` 真实请求、1,500 样本统计、`check.classify_record`。
- V3：`Measurement` 最小复现、leg13 `meta.json`、目录清单、LEDGER、`git log --grep`、`_run_standard`/`_run_concurrency`/`_cursor_measurement` 代码路径。
- V4：真实 protobuf pipeline、`json.loads`、`count_pipeline_entries`、`second_impl.count_pipeline_entries`、criteria `expected` 块。
- V5：criteria/thresholds/protocol/H-decisions/void/retest/fail 原文、`classify_record`/`entry_accounting_verdict`/`gate_mapping`、`checks/check.py --legs` 13 腿运行（json-out 在 `/private/tmp/r84-rev9-block-verify/checker-12legs.json`）。
- V6：MANIFEST/prior-epoch/12 路径哈希、run 目录前后清单 `cmp` + 300 随机样本、端口/进程/容器/卷、git 状态/父链/tag/远端。

---

## 最终裁定

- 两个主张缺陷（A：entry 记账读错结构；B：Measurement `.get`）**真实存在**，独立运行时复现成功；其直接后果与执行者描述一致。
- 核心 **BLOCKED 主张成立**：在冻结件不变的前提下，rev9 无法产出可用的 84 腿判决。
- 但执行者的“两处”与影响范围/触发条件/证据表**不完整/有偏差**；另有 3 个独立阻断项（C/D/E）未报告。
- `REV9_VIABLE = no`。

---

VERDICT: PASS | CONFIRMS_BLOCKER: yes | REV9_VIABLE: no | blockers=5 | items=6

（blockers=5 = 执行者主张的 A/B 两项已确认 + 独立发现的 C（meta.stamp 五戳位置）/ D（check-pins 把 LEDGER 钉成空文件）/ E（protobuf 无 wire 级 entry 计数器）；items=6 = V1–V6。）
