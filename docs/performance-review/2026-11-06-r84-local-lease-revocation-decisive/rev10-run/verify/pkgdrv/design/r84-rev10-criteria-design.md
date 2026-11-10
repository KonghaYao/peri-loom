# r84 revision 10 — 判据/仪器修订设计（可执行计划）

- 角色：planning（只读）。本文件只做设计与裁定，不写代码、不改冻结件、不跑 campaign、不做验证。
- 现场：`/private/tmp/r84-construction/wt`；本地 `main` `ea63e9f6`；未 push。
  - 会话开始 HEAD = `e5b232a7`；规划期间另一角色追加了两条**纯文档**提交
    （`a76b5727`、`c3cd17e7`），HEAD 现为 `c3cd17e7`。`git diff --stat e5b232a7..c3cd17e7`
    只新增 `deviations.md`、`round-r84-rev9-verdict.md`、`rev9-run/verify/report.md`、
    `rev9-run/verify/verdict.txt`、`rev9-run/instrument-defect/corrigendum-1.md`；
    **`rev9/` 目录 0 改动**，本文件引用的行号锚点仍然有效。
- `$D` = `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`
- 新纪元目录：`$D/rev10/`（自包含；rev8 的 35 腿、rev9 的 12 腿与全部冻结件逐字节不变）
- 输入事实：`/private/tmp/r84-rev9-block-verify/report.md` + `verdict.txt`
  （`VERDICT: PASS | CONFIRMS_BLOCKER: yes | REV9_VIABLE: no | blockers=5`）；
  纪元终态以 `$D/round-r84-rev9-verdict.md`（§1 NO_VERDICT、§3 仅作证据、§9 rev10 前置）为准；
  偏离与前置缺口见 `$D/deviations.md` D-25…D-28（D-28 = 「Gate 0 只用合成响应体、未做全链路干跑」）。

---

## 0. 决策摘要（先读这一节）

| 阻断项 | 裁定 | 一句话理由 |
|---|---|---|
| **A** JSON entry 记账读错结构 | 改 **driver**：新增严格 JSON 计数器读 `results`；`request_entries` 改为**由请求体长度**得出（不是响应长度）；未知形态抛 `PipelineEntryShapeError`，腿 FAIL，绝不写 `(0,0,0,0)` | 冻结包内自相矛盾（`hrana.py:274` 读 `results`、`runner.py:914` 读 `pipeline.entries`）；平台真实形态是 `{baton, results}`（`hrana_http.go:96-99, :835`） |
| **B** `Measurement.get()` | 改 **driver**：改属性访问（`r.response_masked_sha256` / `r.scenario` / `r.protocol`），谓词真值逐字不变 | dataclass 无 `.get`；该谓词只改 `outcome` 标签，不进入任何估计量 |
| **C** 五戳位置 | 改 **checker**（不是 runner）：以 `leg.txt` 为权威 + `meta.stamp` 为第二锚，两者必须存在且相等；缺失/不等由 `NP-INSTRUMENT` 收紧为 **FAIL**；新增 G6.16 与冻结值逐条比对（闭合 V12） | `criteria.preregistration_v84.rule_3a_leg_stamp` 原文要求「写入 leg.txt **与** meta.json」，未规定 meta 内层级；`protocol.md §6` 只把 `leg.txt` 定为强制位置；生产者 `r84_campaign.py:122-131` 自己就是读 `meta.stamp` |
| **D** LEDGER 被钉成空文件 | 改 **pins/manifest/drivers/freeze.txt**：把 LEDGER 从 `frozen_files` 移入新的 `append_only_files`；G1.9 其余 18 项仍逐字节比对；新增 G1.12（前缀 + 逐行可解析）与 G6.17（git 历史前缀重放） | `verify_frozen_files` 无例外（`check.py:925-946`）；`protocol.md §7` 要求每腿 append ⇒ 任何合法 append 必 FAIL G1.9 → `NP-VOID` |
| **E** protobuf 无 wire 级 entry 计数 | 改 **driver + checker + second_impl** 三实现：按 tag/length 遍历 `PipelineResp.field3 → StreamResult(1/2) → StreamResponse(1=close,2=execute)`；严格闭集，越界抛错 | 真实 40 B 响应是二进制；`json.loads` 抛 `UnicodeDecodeError`；`expected` 却要求 `{request_entries:2, execute:1, close:1, error:0}` |
| **F**（本轮新增发现）protobuf 掩码只遍历顶层 | 同 E 的 walker 统一修：按文档路径下钻到 `StmtResult` 的 field 4/8；真实响应上「零 span」必须报错而不是静默 | `runner.py:882-909` / `check.py:2174-2232` / `second_impl.py:263-304` 都只走顶层；真实 body 的 field 8 在 4 层嵌套内 ⇒ 真实响应 span=0，G5.7 `duration spans 0 != expected 1` 必 FAIL |
| **G**（本轮新增发现）cursor step 计数自引 | 改 **driver**：`response_step_count` 改为结构扫描（`step_begin` 帧数），不再由掩码结果反推 | `runner.py:694` 用 `ckeys.count("query_duration_ms")`，而 G5.7 的 `want_dur` 也正是这个值（`check.py:2297-2301`）⇒ 该断言恒真 |

**一句话**：rev10 = rev9 判据文本 + 一个**只在文件末尾追加**的 `revision_10` 对象；40 个阈值与 `thresholds.json` **逐字节不变**（靠 G1.2b 的 predecessor lineage）；仪器侧把「读错结构 / 类型错误 / 戳位置 / 空文件钉死 / protobuf 无计数器 / protobuf 掩码不下钻 / cursor 自引」一次修清，并用**真实响应体 Gate 0 + 84 腿全链路干跑**证明仪器可用。

---

## 1. 输入事实与证据锚点

### 1.1 rev9 的实际状态

- 12/84 腿完成并提交（`f1-json-pipeline-{a,c,f}-r{1,2}-{1,2}`），LEDGER 12 行，1,500/1,500 个 timed 样本
  全部 `outcome=entry_mismatch`、`error_code=execute_entry_count_mismatch`、四字段全 0、HTTP 200、rows=1、
  掩码 sha 全部 `f6d31683…`。
- 第 13 条腿 `f1-protobuf-pipeline-a-r1-1` 在第 2 个样本处
  `AttributeError: 'Measurement' object has no attribute 'get'`，无 `raw.jsonl`/`summary.json`、
  无 LEDGER 行、无 rev9 提交（`legs-facts.tsv` 里填的 `26c0a9f9…` 是 **rev8 同名腿**的提交，须在
  rev10 文档中更正为 `leg_commit=` 空并注明 rev8）。
- 冻结包身份：`runner.py` sha256 `025c3ea7…` 同时被 `legs/drivers.sha256`、`MANIFEST.sha256`、
  `freeze.txt:52/103`、`freeze.json` 绑定。

### 1.2 五（+2）个阻断项的最小证据

| 项 | 证据位置 | 事实 |
|---|---|---|
| A | `runner.py:911-920`；`hrana.py:269-302`；`hrana_http.go:96-99, :835` | 计数器读 `doc["pipeline"]["entries"]`，解析器读 `doc["results"]`；平台只写 `results` |
| A′（隐藏） | `runner.py:590` `req_entries = total` | `request_entries` 取自**响应**长度 ⇒ `ex == req - cl` 自我满足，删掉一条 execute 也成立；`criteria.expected` 却规定 2/21，说明本意是**请求**条目数 |
| B | `runner.py:29-75`（dataclass）、`:608-612` | `Measurement` 无 `.get`；`_run_standard/_run_write/_run_baton` 在每样本后 append，故**顺序腿**第 2 个样本即触发；`_run_concurrency` 在全部 future 完成后才 append（20 条 X1 不触发）；`_cursor_measurement` 不经过该谓词（8 条 H1 不触发） |
| C | `legrun.py:326`（`meta["stamp"]`）、`:713-717`（`leg.txt` 五行）、`check.py:2609-2618`（读 `meta` 顶层）、`r84_campaign.py:122-131`（生产者自检读 `meta.stamp`） | 生产者与自身自检一致；只有 checker 读错层级 |
| D | `check-pins.json:123`；`check.py:925-946`；`gate_mapping`（G1 FAIL → `NP-VOID`）；`MANIFEST.sha256:28`；`drivers.sha256:5`；`freeze.txt:53` | 四处都把 `legs/LEDGER.jsonl` 钉成 0 字节；`protocol.md §7` 要求每腿 append |
| E | 真实 40 B protobuf：`1a20 0a1e 121c 0a1a 0a030a013112040a021002180030003800414142942f6821a93f 1a04 0a02 0a00`；`criteria.response_entry_invariant.expected["F1.select-1|protobuf-pipeline"]` | 二进制不可 JSON 解析；没有 wire 计数器；判据要求 pb 记账 |
| F | `runner.py:882-909` / `check.py:2174-2232` / `second_impl.py:263-304`；`check.py:2292-2301` | 三实现都只解顶层字段；真实 field 8 在 `field3→1→2→1→StmtResult` 内 ⇒ span=0；G5.7 的 `duration spans 0 != expected 1` 必 FAIL |
| G | `runner.py:694` vs `check.py:2297-2301` | cursor 的 `response_step_count` 由掩码 key 数反推，G5.7 又拿它当期望值 ⇒ 自证 |

### 1.3 为什么 rev9 的 Gate 0 没抓到（必须写进 rev10 的 H-decisions）

1. **Gate 0-ENTRY 的夹具用的是错误形态**：`rev9/scripts/gate0_entry_byte.py:66` 生成
   `{"baton":…,"pipeline":{"entries":[…]}}`，与被测计数器同错 ⇒ 「两个独立实现」一致地错。
2. **Gate 0-BYTE 的 protobuf 夹具是扁平编码**：`gate0_entry_byte.py:274-277` 把 `tag(8,1)` 写在顶层，
   而真实响应的 field 8 在 4 层嵌套内 ⇒ 掩码器「找到 2 个 span」只在合成字节上成立。
3. **84 腿夹具与真实生产者 schema 不一致**：`rev9/checks/fixtures/make_campaign.py:207` 用
   `meta.update(STAMPS)`（顶层），`leg.txt` 不写五戳；`raw.jsonl` 不含
   `mask_spec_id`/`response_masked_sha256`/`request_entries` 等字段 ⇒ G5.7/G5.8/G6.6 从未在
   真实 schema 上跑过。`--self-test` 是单元级 T1–T29，不含 84 腿端到端。
4. **结论**：rev10 的 Gate 0 必须用**真实响应体**；干跑夹具必须**逐字段对齐 `legrun.py`/`Measurement.as_record()`**。
   凡「夹具由被测实现生成」的闭环一律废止。

---

## 2. 设计原则（适用于全部修法）

1. **单一 wire 契约，三实现**：driver（`hrana.py` + `runner.py`）、checker（`check.py`）、oracle
   （`second_impl.py`）各自实现同一份规格；`--crosscheck` 在**真实 body 语料**上要求 0 差异。
2. **未知即错**：任何不在冻结闭集内的 JSON 形态、protobuf 字段、entry 类型、stream response 类型，
   一律抛**具名异常**；禁止返回 0、禁止 `except: pass`、禁止用第二种编码去「兜底解析」。
3. **可证明的失败**：仪器失败必须让腿变成 `FAIL`（含 `fail_reasons` 与新错误码），不得落成
   `outcome=ok` + 字段缺失后被某道门跳过。
4. **不改判据强度**：除「追加 `revision_10`」外，40 个阈值、样本量、统计口径、`plan.txt`、
   `legs_order`、`void_conditions`/`fail_conditions`/`response_entry_invariant`/`byte_invariant`
   全部逐字节不变；新增的只是**更严**的仪器与门。
5. **候选零改动**：`e5607b14` 与两侧二进制一个字节都不动。

---

## 3. 逐项修法

### 3.1 A — JSON pipeline entry 记账

**改哪里**

| 文件 | 函数/行 | 改动 |
|---|---|---|
| `rev10/legs/scripts/harness/issue28/hrana.py` | 新增 `class PipelineShapeError(HranaError)`；`count_pipeline_entries(body: bytes, codec: str) -> dict`；`count_pipeline_entries_json`；`count_pipeline_entries_protobuf`（见 E） | 唯一 wire 计数器入口 |
| `rev10/legs/scripts/harness/issue28/runner.py` | `_request_once`（`:456-500`）与 `_pipeline_measurement`（`:528-625`）、`count_pipeline_entries`（`:911-920` 删除或改为 `hrana.count_pipeline_entries` 的薄封装） | 传入 `request_entries=len(requests)`；记录新字段；严格校验 |
| `rev10/checks/check.py` | `count_pipeline_entries`（`:2243-2266`） | 改读 `results`；严格抛错 |
| `rev10/checks/second_impl.py` | `count_pipeline_entries`（`:307-317`） | 独立实现，改读 `results`；严格抛错 |

**正确行为（规格）**

```text
count_pipeline_entries_json(body) ->
  doc = json.loads(utf-8); 必须是 dict
  禁止出现 "pipeline" 键            -> PipelineShapeError("legacy/websocket shape not accepted on HTTP v3")
  必须有 "results" 且为 list
  每个 entry 必须是 dict，type ∈ {"ok","error"}
    type=="error"  -> error += 1（并校验 error 是 dict）
    type=="ok"     -> 必须有 dict 型 "response"，其 type ∈ {execute,close,batch,sequence,describe,
                      store_sql,close_sql,get_autocommit}
                      execute/close 计数；其余计入 other
  total = len(results)              （并与 execute+close+error+other 相减为 0）
  返回 {"execute","close","error","other","total"}
任何一步不满足 -> PipelineShapeError（消息带 offending token），不得返回 0
```

**`request_entries` 的来源（关键修正）**

```python
# runner.py::_request_once
requests = _pipeline_requests(spec, sql, args, want_rows, close_stream)
request_entries = len(requests)          # 2 / 21 / …；来自请求，不来自响应
```

- 判据依据：`criteria.performance.response_entry_invariant.expected` 明确给出
  `F1/L1/W1=2`、`B1=21`；`rule` 的语义是「平台被要求运行的条目数」。
- 禁止：`req_entries = total`（rev9 的写法）。它让 `execute == request - close` 变成
  `execute == total - close`，在「整条 execute 被删除」时仍然成立。

**样本内不变量（driver 侧，与 checker 同形但更早）**

```python
if not (cl == 1 and er == 0 and ex == request_entries - cl and total == request_entries):
    outcome = "entry_mismatch"; error_code = "execute_entry_count_mismatch"
```
- `entry_mismatch` 的 checker 语义**保持不变**（`classify_record` → fail；
  `entry_accounting_verdict` 仅在 `response_error_entries>0` 且场景属 `mode_b_scenarios` 时 → platform）。
- 新增记录字段 `response_total_entries`（int）。G5.8 在字段存在时要求 `total == request_entries`
  （收紧；缺少该字段的老证据不会被 rev10 评分）。

**失败如何显式报错（不得静默 0）**

1. `count_pipeline_entries_*` 对未知形态抛 `PipelineShapeError`。
2. `Runner` 在**第一次**捕获到 `PipelineShapeError` 时置 `self.result.instrument_fatal = True`
   并停止该场景（不再发第 2–125 个必错样本）；已经产生的样本保留在 `raw.jsonl`。
3. `legrun.py` 捕获后写 `document["fail_reasons"]=["instrument_shape_error"]`、
   `document["status"]="FAIL"`、`document["instrument_error"]="<类型>: <消息>"`。
4. checker 侧：`entry_count_error` 仍保留；若某样本 `outcome=="ok"` 而四字段缺失，G5.8 报
   `fields missing` → FAIL（现状保留，作为第二道网）。
5. 负向自检：把 `{"pipeline":{"entries":[…]}}` 喂给新计数器，**必须抛错**；把 `results` 改为
   `null`、把 entry 改成字符串、去掉 `response.type`，都必须抛错。

**测试**

- 单元：真实 312 B JSON body（见 §5）；B1 21 条形状；`results` 缺失/非 list；`pipeline` 形态；
  entry 非 dict；未知 `response.type`；`baton` 为字符串时的计数（baton 不是 entry）。
- 差分：driver / checker / oracle 三个计数器在同一语料上 `(execute,close,error,total)` 全等。
- 端到端：负向控制「删一条 execute」「换成 error entry」「重复一条 execute」「删 close」
  分别得到 `(1,1,0,1)`、`(0,1,1,2)`、`(2,1,0,3)`、`(1,0,0,1)`，对应的 G5.8 结论分别为
  FAIL / platform（仅 B1）/ FAIL / FAIL。

---

### 3.2 B — `Measurement` 访问方式

**改哪里**：`rev10/legs/scripts/harness/issue28/runner.py:608-612`。

**正确行为**：把

```python
any(r.get("response_masked_sha256") not in (None, masked_sha)
    for r in self.result.measurements
    if r.get("scenario") == spec.key and r.get("protocol") == protocol.name)
```

改为一个具名 helper：

```python
def _prior_masked_sha_differs(self, spec, protocol, masked_sha) -> bool:
    return any(m.response_masked_sha256 not in (None, masked_sha)
               for m in self.result.measurements
               if m.scenario == spec.key and m.protocol == protocol.name)
```

- **逐字保持谓词**：`not in (None, masked_sha)`；`None` 不触发；只影响 `outcome` 标签。
- **为什么不动统计口径**（可验证）：
  - 估计量只读 `phase == "timed"` 的记录与 `duration_ms` / `query_ms` / `duration_ns`
    （`check.py:3922-3930` 的 W1、`:5324` 的 B1、X1S 的 `duration_ns`），**不读 `outcome`**；
  - `gate_sample_set` 由 `(scenario, protocol, arm, round)` 与 `phase` 定义，不由 outcome 定义；
  - `classify_record` 只把 outcome 映射成 good/void/fail/platform，不参与任何数值；
  - 因此 B 的修复**只可能**把「本该是 mismatch 的样本」标成 mismatch（rev9 是崩溃），
    不会增删任何进入 tm10/p50/p95/bootstrap/Fisher 的样本。
- **触发范围更正**（写入 rev10 文档，避免再一次误述）：顺序 JSON pipeline 腿 44 条必触发；
  X1L/X1S 20 条与 H1 8 条不触发。
- **测试**：构造 10k 条随机 `Measurement` + 其 `as_record()` 字典副本，对「旧字典谓词」与
  「新属性谓词」求值，要求**逐例相等**（含 `response_masked_sha256=None`、
  `scenario/protocol` 不匹配、多条历史样本等边界）。

---

### 3.3 C — 五戳的位置（改 checker，不改 runner）

**裁定：C2 — `leg.txt` 为权威，`meta.stamp` 为第二锚，两者必须存在且相等；并新增与冻结值的比对。**

证据链（全部为冻结原文/代码）：

| 来源 | 原文/实现 | 推论 |
|---|---|---|
| `criteria.preregistration_v84.rule_3a_leg_stamp` | 「每条腿开测时写入 **leg.txt 与 meta.json**：criteria_sha256、criteria_commit、freeze_tree、protocol_sha256、freeze_tag_object（或 absent）；五条恒定，不符 => V12」 | 两个文件都要求；**未规定 meta.json 内的层级** |
| `protocol.md §6` | 「每条腿的 `leg.txt` **必须记录** …，且五个戳与冻结值逐字一致」 | `leg.txt` 是规范性位置 |
| `legrun.py:713-717` | `leg.txt` 写入 5 行 `name: value` | 生产者已满足 |
| `legrun.py:326` | `meta.json["stamp"] = leglib.frozen_identity()` | 生产者已满足「写入 meta.json」 |
| `r84_campaign.py:122-131` | 提交前自检：`leg.txt` 字段 == `meta.json.stamp.*`；且 `criteria_commit == freeze.txt.freeze_commit` | 生产者自己的权威读法就是 `meta.stamp` |
| `check.py:2609-2618/2929-2960` | 读 `leg.meta.get("criteria_sha256")` 等**顶层** | 与上述全部冲突 |

**为什么不选 C1（让 runner 在 meta 顶层再写一份）**

1. criteria 没要求顶层，改 runner 等于让实现去迁就一个未写进判据的假设；
2. 同一文件两份同义字段，天然会漂移；一旦不一致，checker 仍要选一个，等于没有第二锚；
3. C1 **不能**闭合现有的两个洞：G6.6 缺戳时只报 `NP-INSTRUMENT`（`check.py:2616`），
   而 V12 要求「与冻结值不一致 ⇒ void」根本没有实现。
4. C2 不需要改 driver，改动面更小、可验证性更强（三处锚点 + 与冻结值比对）。

**改哪里**

| 文件 | 位置 | 改动 |
|---|---|---|
| `rev10/checks/check.py` | `class Leg`（`:1126-1187`）新增 `stamps()`；`G6.6`（`:2609-2618`）；`G6.12`（`:2929-2947`）；`G6.13`（`:2949-2962`）；新增 `G6.16` | 见下 |
| `rev10/protocol.md` | §6 | 明确「五戳以 `leg.txt` 为正本、`meta.json.stamp` 为副本，二者必须逐字相等」 |
| `rev10/legs/scripts/legrun.py` | **不改**（保持 `meta.stamp` + `leg.txt` 双写） | — |
| `rev10/checks/fixtures/make_campaign.py` | `:207` | 改为写 `meta["stamp"]`（嵌套）+ `leg.txt` 五行，与生产者对齐 |

**`Leg.stamps()` 规格**

```python
STAMP_FIELDS = ("criteria_sha256","criteria_commit","freeze_tree","protocol_sha256","freeze_tag_object")

def stamps(self):
    """Return (values, problems). leg.txt is authoritative; meta.stamp must repeat it."""
    txt  = {f: self.leg_txt.get(f) for f in STAMP_FIELDS}
    meta = (self.meta.get("stamp") or {})
    problems = []
    for f in STAMP_FIELDS:
        if not txt.get(f):  problems.append("leg.txt missing %s" % f)
        if not meta.get(f): problems.append("meta.json.stamp missing %s" % f)
        if txt.get(f) and meta.get(f) and txt[f] != meta[f]:
            problems.append("%s: leg.txt %r != meta.stamp %r" % (f, txt[f], meta[f]))
    return txt, problems
```

- `G6.6`：任一 leg `problems` 非空 → **FAIL**（不再 `NP-INSTRUMENT`）；否则比较 84 条 tuple 是否唯一。
  失败消息要列出 leg_id 与字段名，便于定位。
- `G6.12` / `G6.13`：改用 `stamps()` 的 `criteria_commit` / `freeze_tag_object`；缺失同样 FAIL。
- **新增 G6.16（闭合 V12：五条与冻结值一致）**：对每条腿
  - `criteria_sha256` == 现算 `sha256(criteria.json)`；
  - `protocol_sha256` == 现算 `sha256(protocol.md)`；
  - `criteria_commit` == `freeze.txt` 的 `freeze_commit`，且 `git cat-file -e <sha>^{commit}` 成立；
  - `freeze_tree` == `git rev-parse <criteria_commit>^{tree}`；
  - `freeze_tag_object` == `freeze.txt` 的 `freeze_tag_object`（或 `absent`），且存在时
    `git cat-file -t` 必须返回 `tag`/`commit`。
  任一不符 → FAIL（G6 组 → `NP-VOID`，与 V12「该腿 void」的强度一致）。
- **没有放松任何门**：旧语义 = 「meta 顶层五字段跨腿恒定，缺失则 NP」；新语义 =
  「leg.txt 与 meta.stamp 双存在 + 相等 + 跨腿恒定 + 与冻结值逐条相等，任一缺失/不等即 FAIL」。
  PASS 集合严格缩小。

---

### 3.4 D — LEDGER 的 append-only 钉法

**改哪里**

| 文件 | 改动 |
|---|---|
| `rev10/checks/check-pins.json` | `frozen_files` 删除 `legs/LEDGER.jsonl`（19→18 项）；新增顶层 `append_only_files` |
| `rev10/checks/check.py` | `verify_frozen_files` 不变（只看 `frozen_files`）；新增 `G1.12`；新增 `G6.17` |
| `rev10/legs/drivers.sha256` | 删除 LEDGER 行；改为注释行 `# legs/LEDGER.jsonl is append-only evidence, not a driver; see check-pins.json append_only_files` |
| `rev10/MANIFEST.sha256` | 生成器跳过 `legs/LEDGER.jsonl` 与 `legs/<leg_id>/**`（证据目录） |
| `rev10/freeze.txt` | 内容文件清单里把 LEDGER 行改为 `append_only=true baseline_sha256=e3b0… lines=0 bytes=0` |

**`append_only_files` 的形态**

```json
"append_only_files": {
  "legs/LEDGER.jsonl": {
    "baseline_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "baseline_lines": 0,
    "baseline_bytes": 0,
    "rule": "append-only; the frozen prefix must never change",
    "anchors": ["G1.12", "G6.8", "G6.9", "G6.10", "G6.11", "G6.17"]
  }
}
```

**G1.12（新增，G1 组）**

1. 文件必须存在（缺失 → FAIL；「尚未开跑」由 `--legs` 的 `NO_LEGS` 分支处理，不走 G1.12）；
2. `prefix = 前 baseline_bytes 字节` 的 sha256 必须等于 `baseline_sha256`；
3. 行数 ≥ `baseline_lines`；每一行必须能 `json.loads` 且是 dict（截断/半行 → FAIL）；
4. 报告 `{"baseline_bytes":0,"current_bytes":N,"lines":84}`。

> 说明（必须诚实写进 README）：`baseline_bytes = 0` 时，前缀检查本身是平凡的。
> 它不是 append-only 的证明，只是「不允许在冻结时预置行」的锚。真正的 append-only 由
> G6.17 + G6.8/G6.9/G6.10/G6.11 共同承担。

**G6.17（新增，G6 组）：git 历史前缀重放**

对 LEDGER 的每一行 k（`1..N`），找到对应的 `r84-leg:` 提交 `C_k`（G6.10 已经把它们与腿一一配对），
断言：

```text
git show C_k:legs/LEDGER.jsonl  ==  最终 LEDGER 的前 k 行（逐字节）
k 按提交顺序严格 +1
最终 LEDGER 行数 == 84 + 0（无 void 时；有 void 时 == 接受的腿数）
```

- 这直接证明：历史只能**追加**；任何对早前行的手改都会让某个 `C_k` 的 blob 与最终前缀不符。
- 成本：84 次 `git show`（每次 &lt;1 KB），可接受；失败时给出第一处不符的 `k` 与两条 sha。

**为什么不再误伤合法 append**：G1.9 不再把一个**可变证据文件**与「0 字节」比较；
比较对象变成「冻结前缀 + 每行的自身锚（`raw_sha256`）+ 每行的提交锚（窗口 + 消息文法 + 前缀）」。
合法 append 只增加尾部字节，前缀不变，因此全部通过；只有**改写/截断/插入**才会被抓。

> 四个「钉住 LEDGER」的位置里，**只有 `check-pins.json` 是门禁强制的**（G1.9 → `NP-VOID`）。
> `MANIFEST.sha256` / `drivers.sha256` / `freeze.txt` 属于外部身份面：`shasum -c MANIFEST.sha256`
> 与独立 verifier 会把它们列为漂移，但 checker 不读它们（rev9 复核 V1/V6 的唯一 mismatch
> 正是 MANIFEST 的 LEDGER 行）。rev10 必须同时清掉这四处，否则「冻结包在 campaign 后仍可
> `shasum -c` 全 OK」这一性质不成立。

---

### 3.5 E — protobuf wire 级 entry 计数（并修掩码下钻）

**真实 40 B 响应的解码（作为冻结 golden vector）**

```text
1a 20                          field 3 (StreamResult), len 32
  0a 1e                        field 1 (ok / StreamResponse), len 30
    12 1c                      field 2 (execute), len 28
      0a 1a                    field 1 (ExecuteStreamResp.result), len 26
        0a 03 0a 01 31          StmtResult.field1 (Stmt) -> field1 (Col) "1"
        12 04 0a 02 10 02       StmtResult.field2 (Row)  -> field1 (Value) -> field2 (integer) 2
        18 00                    field 3 affected_row_count = 0
        30 00                    field 6 rows_read = 0
        38 00                    field 7 rows_written = 0
        41 41 42 94 2f 68 21 a9 3f   field 8 query_duration_ms (fixed64)
1a 04                          field 3 (StreamResult), len 4
  0a 02 0a 00                  field 1 (ok) -> field 1 (close, 空 message)
```
⇒ `{request:2, execute:1, close:1, error:0, total:2}`；掩码 span = `["field-8-fixed64"]`（1 个）；
顶层没有 field 1（baton **缺失**，不是 `null`）。

> 现有两次真实抓取（`rev9-run/instrument-defect/probe.json` 与独立复核报告 V4）只在
> **field-8 的 8 个值字节**上不同（`query_duration_ms` 本身），字段层次与长度逐字节相同。
> rev10 的 golden 以 Gate 0 当次抓取为准，记录 `response_sha256`，不硬编码旧字节。

**改哪里**

| 文件 | 位置 | 改动 |
|---|---|---|
| `rev10/legs/scripts/harness/issue28/hrana.py` | 新增 `iter_proto_fields(buf, base=0)`（带 `(number, wire, value_start, value_end)`）；`count_pipeline_entries_protobuf`；`mask_protobuf_spans` | driver 侧唯一实现；`read_fields` 保留为薄适配器（不改变既有 `parse_pipeline_*` 行为） |
| `rev10/legs/scripts/harness/issue28/runner.py` | `_mask_protobuf`（`:882-909`）、`count_pipeline_entries`（`:911-920`） | 改为调用 `hrana` 的 walker；删除本地扁平实现 |
| `rev10/checks/check.py` | `mask_proto_body`（`:2174-2207`）、`scan_proto_mask_spans`（`:2209-2232`）、`count_pipeline_entries`（`:2243-2266`） | 下钻到 `StmtResult`；新增 protobuf 计数；越界抛错 |
| `rev10/checks/second_impl.py` | `proto_fields`（`:263-287`）、`masked_sha256_proto`（`:290-304`）、`count_pipeline_entries`（`:307-317`） | 独立递归实现（不同算法：递归下降 + 两阶段掩码） |

**规格（三实现共同遵守）**

```text
PipelineResp :=
  field 1 (string, optional)      = baton          —— 计数忽略；掩码不处理（闭集只有 4/8）
  field 3 (repeated message)      = StreamResult   —— 每条 = 一个 entry
  other fields                    = 允许存在但必须能按 wire type 跳过；不得影响计数

StreamResult :=
  oneof: field 1 (StreamResponse) | field 2 (Error)
  两者同时出现或都不出现 -> ShapeError

Error := field 1 message(string), field 2 code(string)

StreamResponse := oneof
  1 close | 2 execute | 3 batch | 4 sequence | 5 describe | 6 store_sql | 7 close_sql | 8 get_autocommit
  —— 对冻结 scope（F1 protobuf-pipeline）只允许 1 与 2；出现 3..8 -> ShapeError("unsupported …")

ExecuteStreamResp := field 1 (message) = StmtResult      —— 必须恰好 1 个
StmtResult :=
  field 1 repeated Stmt；field 2 repeated Row；field 3 affected(varint)；
  field 4 last_insert_rowid(varint, zigzag)；field 6 rows_read；field 7 rows_written；
  field 8 query_duration_ms(fixed64)
  —— 掩码只改 field 4 / field 8 的**值字节**；tag 与 length 原样
```

- **计数**：`execute` = 含 `StreamResponse.field2` 的 StreamResult 数；`close` = 含 `field1`；
  `error` = 含 `StreamResult.field2`；`other` = 1..8 中除 1/2 之外；`total` = field3 出现次数。
- **掩码**：只对 `StreamResponse.field2` 路径下的 `StmtResult.field4/field8` 生成 span；
  每个 execute 期望 1 个 `field-8-fixed64`；W1 额外 1 个 `field-4-varint`。
- **必须在 Gate 0 断言的平台事实**（否则掩码不变式不成立，不得冻结）：
  1. protobuf pipeline 回复**没有** field 1（baton）；若有字符串 baton 且逐样本变化，
     掩码后 sha 会变（闭集不含 baton）→ 必须当场失败，而不是等到 G5.7；
  2. 每个 execute 都有 field 8；缺 metrics 的旧 worker 会让 `duration spans 0 != expected 1`。

**失败模式（全部具名、全部不吞）**

| 输入 | 结果 |
|---|---|
| 截断的 varint / length 超界 | `ProtoShapeError("truncated …")` |
| wire type 3/4/6/7 | `ProtoShapeError("unsupported wire type N")` |
| field 3 内既无 field1 也无 field2 | `ProtoShapeError` |
| field3 内两者都有 | `ProtoShapeError` |
| StreamResponse 出现 3..8 | `ProtoShapeError("unsupported stream response N")` |
| ExecuteStreamResp 无 field 1 / 多于 1 个 | `ProtoShapeError` |
| execute 的 StmtResult 无 field 8 | 不抛（记录 span=0），由 Gate 0 与 G5.7 判 FAIL；错误消息必须点名 |
| 把 protobuf body 交给 JSON 计数器 | 由调用方按 codec 分派，永不尝试 `json.loads` |

**测试**：真实 40 B body（上表）；20 条 B1 形状的 pb body（用 Go 编码器生成一次，冻结为 golden）；
截断/加字段/换 entry/重复 entry/删 close；三实现差分 0 差异。

---

### 3.6 F — protobuf 掩码下钻（与 E 同批，不单独成轮）

见 §3.5。**必须显式记录**：rev9 的 `Gate 0-BYTE` PASS 不覆盖真实形态；rev10 的 Gate 0
用真实 40 B body 重新发现，且要求「5 次重复的差异区间 ⊆ 声明 span 集合」在**真实 body**上成立。

---

### 3.7 G — cursor `response_step_count` 改为结构计数

**改哪里**：`rev10/legs/scripts/harness/issue28/hrana.py`（`CursorReply` 增加 `steps`）、
`runner.py:689-694`。

**行为**：`steps` = NDJSON 中 `{"type":"step_begin"}` 帧数（protobuf cursor 的
`step_begin` 帧数）；`response_step_count = reply.steps`，**不再** `ckeys.count("query_duration_ms")`。

**为什么**：`criteria.byte_invariant.span_accounting.check` 原文要求「duration 的 span 数必须等于
execute 数（cursor 为 step 数），因此丢一个 execute/step 会直接把这条断言打红」。
现状的期望值由掩码器自己给出，断言恒真。

**测试**：真实 H1 cursor body（或落盘的 head/tail + 完整 step 序列）上，`steps == N`；
人工删一帧 `step_begin` 后 `response_step_count` 减 1，而掩码 span 数不变 ⇒ G5.7 报
`duration spans N != expected N-1` → FAIL（负向控制）。

---

## 4. 冻结前全链路干跑（rev9 缺失的一步）

### 4.1 目标与验收定义

**目标**：在冻结前，用**schema 精确**的 84 腿合成数据集 + **真实响应体**派生的记录，跑完整
checker 链，证明「仪器不会自己制造 NP/FAIL」。

**验收（硬性）**：

1. `check.py --legs <dryrun>/legs` 输出 `VERDICT: PASS`、`MERGE_ALLOWED: true`、exit 0；
2. `GATES:` 行恰好 6 个性能门，全部 `PASS`（不允许出现由缺失字段导致的 `NOT_PROVEN`）；
3. `--self-test`、`--crosscheck`、`--self-check-mutation`、`--threshold-liveness`、
   `--mutation-matrix-rev10`、`--legacy-r83` 全 PASS；
4. 84 个槽位**全部**在 `--json-out` 的 `report["legs"]` 中出现，且每个腿的
   `(scenario, protocol, arm, round, index)` 与 `plan.txt` 一一对应；
5. 每个 pipeline timed 记录都有 `request_entries / response_execute_entries /
   response_close_entries / response_error_entries / response_total_entries`，且
   `execute == request_entries - 1`、`close == 1`、`error == 0`、`total == request_entries`；
6. 每个 cursor timed 记录都有 `response_step_count >= 1` 且等于结构扫描值；
7. `G1.1–G1.12 / G5.7 / G5.8 / G6.6 / G6.12 / G6.13 / G6.16 / G6.17` 全部 `PASS`；
8. 除**显式登记的**「非仪器 NP」外，任何检查行不得是 `NOT_PROVEN(NP-INSTRUMENT)`。

### 4.2 数据集规格（逐字段对齐生产者）

生成器：`rev10/checks/fixtures/make_campaign_rev10.py`（在 rev9 的 `make_campaign.py` 上扩展，
**不得**复用其错误的 stamp/schema 写法），配套 `make_campaign_git_rev10.py` 建真实 git 仓库。

每条腿目录必须包含：

```text
legs/<leg_id>/
  leg.txt          leg_id/scenario/protocol/arm/round/start_utc/end_utc/
                   platform_sha256_start|end、worker_sha256_start|end、launcher_sha256、
                   fixture_sha256、port、samples_timed、status、
                   criteria_sha256、criteria_commit、freeze_tree、protocol_sha256、freeze_tag_object、
                   rerun_index
  meta.json        scenario/protocol/arm/round/leg_index/rerun_index/epoch="r84-rev10"/kind、
                   start_utc/end_utc、stamp{5 字段}、audit_chain、launcher_stop、
                   observer_check、metrics（before/after）、payload_probe、status/fail_reasons/void_reasons、
                   raw_sha256/soak_raw_sha256、x1_levels（X1L）
  raw.jsonl        Measurement.as_record() 的完整字段集（见下）
  summary.json     report 行（scenario/arm/round/tm10/n_timed…）
  metrics.json     {"before":…,"after":…}
  soak/summary.json + soak/raw.jsonl   （仅 X1S）
```

`raw.jsonl` 的每行（pipeline/cursor）至少包含：

```text
scenario protocol kind phase round_index sample_index status duration_ms ttfb_ms
request_bytes response_bytes rows rows_read rows_written affected_row_count query_ms
outcome error_code detail operation concurrency baton_reused connection_reused request_id baton_out
cleanup_ms cleanup_error
request_entries response_execute_entries response_close_entries response_error_entries
response_total_entries                       <-- rev10 新增
mask_spec_id response_masked_sha256 response_masked_bytes response_mask_span_count
response_mask_span_keys response_step_count
```

- 各场景样本量：F1 125、L1 125、B1 **60（全部 phase=timed）**、H1 20、W1 20、X1L 200 timed +
  4 条 `record_type="concurrency_metrics"`、X1S 4,000（16 块 × 8 客户端 × 25）。
- 数值：沿用 rev9 夹具的常数臂（A=20.0 / C=10.0 / F=10.5 ms），保证六门可 PASS；
  **不得**为了好看改动任何阈值或样本量。
- **真实响应体**：`response_masked_sha256` / `response_mask_span_count` /
  `response_mask_span_keys` / `response_step_count` / `response_total_entries` 取自
  §5 的 Gate 0 记录（`rev10/gate0/real-bodies/records/*.json`），**不得**由夹具自己编造。
  `duration_ms` 等时长仍是合成常数（夹具不是性能证据，这一点必须在文件头写明）。
- `perf-results.json`：按 `r84-criteria-delta.md §10.1` 生成（`legs[]`/`scenarios{}`/`gates{}`/
  `estimators`/`ci`/`declared_by`/`generated_utc`），并附 `byte_identity`。
- `LEDGER.jsonl`：84 行，每行 `leg_id/scenario/arm/round/index/start_utc/end_utc/raw_sha256/
  soak_raw_sha256`；行内 `raw_sha256` 必须等于该腿 `raw.jsonl` 实测值。
- git：初始 `freeze` 提交 → 84 条 `r84-leg:` 提交（committer time ∈ `[end_utc, next start_utc)`，
  消息按 rule_8 文法，只改 `legs/LEDGER.jsonl`）→ 一条 `r84-campaign:` 提交；
  `meta.criteria_commit` = freeze 提交；`leg.txt` 五戳由**包内实际文件现算**（模拟 `leglib.frozen_identity()`）。
- mtime：所有腿文件 `os.utime` 到 freeze 之后（G6.5）。

### 4.3 运行矩阵（固定顺序，全部 `PYTHONDONTWRITEBYTECODE=1 python3 -B`）

```bash
# 0) 一次性：真实响应体记录
python3 -B rev10/scripts/gate0_real_bodies.py --out rev10/gate0/real-bodies

# 1) 单元 / 变异 / 交叉
python3 -B rev10/checks/check.py --self-test --quiet
python3 -B rev10/checks/check.py --crosscheck --r83-root /private/tmp/r83-construction/wt --quiet
python3 -B rev10/checks/check.py --self-check-mutation --quiet
python3 -B rev10/checks/check.py --threshold-liveness --quiet
python3 -B rev10/checks/check.py --mutation-matrix-rev10 --quiet
python3 -B rev10/checks/check.py --legacy-r83 --r83-root /private/tmp/r83-construction/wt --quiet

# 2) 84 腿全链路（PASS 对照）
python3 -B rev10/checks/fixtures/make_campaign_rev10.py /private/tmp/r84-rev10-dryrun
python3 -B rev10/checks/fixtures/make_campaign_git_rev10.py /private/tmp/r84-rev10-dryrun
python3 -B rev10/checks/check.py --legs /private/tmp/r84-rev10-dryrun/legs \
        --criteria rev10/criteria.json --r83-root /private/tmp/r83-construction/wt \
        --json-out /private/tmp/r84-rev10-dryrun/checker.json
python3 -B rev10/scripts/dryrun_accept.py /private/tmp/r84-rev10-dryrun/checker.json

# 3) pins / MANIFEST / 五戳
shasum -a 256 -c rev10/MANIFEST.sha256          # 排除 LEDGER 与 legs/<id>/ 后必须全 OK
python3 -B rev10/scripts/selfcheck.py           # drivers.sha256、pins、prior-epoch 清单、前缀
```

### 4.4 负向控制（每条都必须让指定检查翻红，且消息可读）

| # | 注入 | 期望 |
|---|---|---|
| N1 | 从真实 JSON body 删一条 execute | 计数器 `execute=0,total=1`；G5.8 `execute 0 != request_entries 2 - close 1` → FAIL；G5.7 `duration spans 0 != expected 0`（仍 PASS）⇒ 由 G5.8 抓 |
| N2 | 把一条 execute 换成 `{"type":"error","error":{"code":"quota_exceeded"}}` | `error=1`；F1 → FAIL（无签名豁免）；B1 → `platform`（`NP-PLATFORM`） |
| N3 | 重复一条 execute | `execute=2,total=3`；G5.8 `execute 2 != 2-1` → FAIL；G5.7 span 2 != execute 2 但 request 2 ⇒ 由 G5.8 抓 |
| N4 | 删 close | `close=0` → G5.8 FAIL |
| N5 | 把 `results` 换成 `pipeline.entries` 形态 | 新计数器**抛错**；腿 FAIL（`instrument_shape_error`）——不得出现 `(0,0,0,0)` |
| N6 | protobuf 截断 1 字节 | `ProtoShapeError`；腿 FAIL |
| N7 | protobuf 把 execute 换成 close | `execute=0,close=2` → G5.8 FAIL |
| N8 | protobuf 掩码只走顶层（回退实现） | G5.7 `duration spans 0 != expected 1` → FAIL（证明 F 的检测力） |
| N9 | 五戳只写在 `leg.txt`（`meta.stamp` 缺失） | G6.6 FAIL（不再是 NP） |
| N10 | 五戳只写在 `meta.stamp`（`leg.txt` 缺失） | G6.6 FAIL |
| N11 | 两处都写但 `criteria_sha256` 不同 | G6.6 FAIL |
| N12 | 某腿 `criteria_commit` 改成孤儿提交 | G6.16 FAIL；G6.12 NP/FAIL（`cat-file` 失败） |
| N13 | LEDGER 追加 1 行（合法） | G1.9 PASS（18 项）、G1.12 PASS、G6.17 PASS |
| N14 | 改写 LEDGER 第 3 行（长度不变） | G6.17 FAIL（某个 `C_k` 的 blob 与最终前缀不符）；G6.8 也可能先报 `raw_sha256` |
| N15 | 截断 LEDGER 到最后 10 行 | G1.12 PASS（前缀为空）、G6.17 FAIL（k 序列中断/行数不符） |
| N16 | 删掉一条 cursor 的 `step_begin` | G5.7 `duration spans N != expected N-1` → FAIL（证明 G） |
| N17 | 某腿 `ledger` 行的 `raw_sha256` 改成别的腿的 | G6.8 FAIL |

> 负向控制全部由 `rev10/checks/fixtures/inject_rev10.py` 生成到 `/private/tmp/r84-rev10-dryrun-neg/NN/`，
> 每例保留 `checker.json` 与首行失败消息；结果表写入 `rev10/gate0/dryrun.md`。

### 4.5 「84 个槽位都能产出结构良好的判决」的机器判据

`rev10/scripts/dryrun_accept.py` 读 `checker.json`，断言：

```python
len(report["legs"]) == 84
for leg in report["legs"]:
    leg["scenario"] and leg["protocol"] and leg["arm"] in ("A","C","F") and leg["round"] in (1,2)
    leg["index"] >= 1 and leg["status"] in ("PASS","FAIL","NOT_PROVEN","SKIP")  # 结构可读
for each timed pipeline row:
    request_entries == expected(leg.key)
    response_execute_entries == request_entries - 1
    response_close_entries == 1 and response_error_entries == 0
    response_total_entries == request_entries
    mask_spec_id == criteria.performance.byte_invariant.mask_spec_id
    response_mask_span_count == len(response_mask_span_keys)
for each timed cursor row:
    response_step_count == structural_steps > 0
gates = set(report["GATES"]) == {6 个性能门}
no NP-INSTRUMENT outside the declared allowlist
```

**PASS 对照之外**，还要求同一脚本对 17 个负向控制目录各跑一次，断言失败项**恰好**是表中列出的检查
（不允许「多错」或「错在别的门上」），并把结果写入 `rev10/gate0/dryrun.md`。

---

## 5. Gate 0（真实响应；先于 A/B、先于冻结）

### 5.1 栈、端口、二进制

| 项 | 规定 |
|---|---|
| 性质 | 仪器门，**不是测量腿**：不写 `rev10/legs/`、不写 LEDGER、不消耗重跑预算 |
| 二进制 | 与 rev9 完全相同的候选/基线二进制 + launcher + fixture（sha256 记入 `freeze.json.gate0.real_bodies.binaries`） |
| 栈 | `dev.py --no-build --listen 127.0.0.1:<port>`，全新 run 目录 + 全新卷 + 同一 seed 脚本（201 threads / 8,625 messages / 20,177,069 chars） |
| 端口 | **25100–25109**（`25000–25083` 是 84 腿专用；`25084–25099` 保留 rev8/rev9 Gate 0 证据；`24600–24671` 为禁用段）。开跑前后各 `lsof -nP -iTCP:25100-25109 -sTCP:LISTEN` 必须为空 |
| 停止 | SIGTERM；`launcher_stop.outcome=clean`、`reason=terminal_proof_written`、`unresolved_operations=false` |
| 观测器 | 全 0（`PERI_DIAG_*` / `PERI_NATIVE_GATE_TRACE` / `PERI_DURABILITY_OBSERVER` / `--sql-open-observer`） |
| 凭据 | `connection.json` 只留在 `/private/tmp`，**不得**复制进 `$D/rev10/`；证据里出现 `Authorization` 一律替换为 `Bearer <REDACTED>` |

### 5.2 必须抓的用例与断言

| # | 请求 | 断言 |
|---|---|---|
| G0-R1 | `POST /v3/pipeline` JSON `[{"type":"execute","sql":"SELECT 1","want_rows":true},{"type":"close"}]` | HTTP 200；顶层键集合 == `{baton, results}`；`len(results)==2`；`results[0].type=="ok" and response.type=="execute"`；`results[1].type=="ok" and response.type=="close"`；`baton is None`；**计数器 == (request=2, execute=1, close=1, error=0, total=2)**；`response_mask_span_keys == ["query_duration_ms"]`（baton/last_insert_rowid 为 null 不掩码） |
| G0-R2 | 同请求，protobuf codec | HTTP 200；字节数记录（≈40）；`json.loads` 必须失败；顶层 field 序列 == `[3,3]`；**计数器 == (2,1,1,0,2)**；`response_mask_span_keys == ["field-8-fixed64"]`；无 field 1（baton 缺失） |
| G0-R3 | B1 形状 20×execute + close（JSON） | `(21,20,1,0,21)`；span=20 |
| G0-R4 | L1 形状 `SELECT … LIMIT 40`（JSON） | `(2,1,1,0,2)`；`rows==40` |
| G0-R5 | W1 `INSERT …`（JSON） | `(2,1,1,0,2)`；`response_mask_span_keys` == `["query_duration_ms","last_insert_rowid"]`（顺序按文档顺序） |
| G0-R6 | H1 cursor（JSON，20 MB） | `steps == N`（结构扫描）且 `response_mask_span_keys` 中 `query_duration_ms` 个数 == N；`rows == 8,625` |
| G0-D | 上述**每例连发 5 次** | 逐字节 diff 的差异区间并集 ⊆ 声明的 span 集合；出现任何未声明差异 ⇒ `NP-BYTE`，不得冻结 |
| G0-N | 负向：删 execute / 换 error entry / 删 close / 改非掩码字节 | 分别让计数器或掩码 sha 变化到「预期值」（见 §4.4 N1–N4、N6–N8） |

> G0-R6 的 20 MB body 不提交：`records/h1.json` 只存 sha256、masked sha、span 列表、step 数、
> 首尾各 2 KiB（base64）；完整 body 留在 `/private/tmp/r84-rev10-gate0/bodies/` 并在 manifest 里记 sha。
> 其余 ≤64 KiB 的 body（R1–R5）以 base64 原样入库，供 `--crosscheck` 离线复用。

### 5.3 证据落盘与冻结绑定

```text
rev10/gate0/real-bodies/
  manifest.json          status/cases/mismatches/ports/run_dirs/binary_shas/frozen_at
  records/G0-R1.json …   request_bytes_base64、response_bytes_base64（H1 除外）、
                         response_sha256、masked_sha256、entry_counts、mask_spans、step_count、rows
```

- `freeze.json.gate0.real_bodies = {status, manifest, manifest_sha256, cases, mismatches, binaries}`
- `freeze.txt` 增加 `gate0_real_bodies=PASS cases=… manifest_sha256=…`
- `check-pins.json.frozen_files` 收录 `gate0/real-bodies/manifest.json`
- Gate 0 必须在 `freeze.json.frozen_at_utc` **之前**完成；`measurement_legs_at_freeze` 仍为 0。

---

## 6. 冻结范围

### 6.1 必须改（全部位于 `rev10/`，rev9 目录一个字节不动）

| 文件 | 原因 |
|---|---|
| `criteria.json` | rev9 字节 + 文件末尾追加 `revision_10`（见 §6.4） |
| `r84-criteria-rev10.md` | delta：rev9 的 42 ops + 1 个 `add /revision_10`；appendix C 的 ops/断言计数重算 |
| `checks/check.py` | A（JSON 计数器）、C（stamps/G6.6/6.12/6.13/6.16）、D（G1.12/G6.17）、E+F（protobuf walker/mask/counter）、G（G5.7 step 语义不变但期望值来源变）、G1.2b lineage 兼容、`DEFAULT_DELTA` 指向 rev10 |
| `checks/second_impl.py` | A/E 的独立实现 |
| `checks/check-pins.json` | 新 sha、frozen_files −LEDGER、`append_only_files`、appendix_c、freeze_json pin、prior-epoch 数组 |
| `checks/fixtures/make_campaign_rev10.py` / `make_campaign_git_rev10.py` / `inject_rev10.py` | schema 精确夹具 + 负向控制 |
| `checks/README.md` | 记录新门与新证据 |
| `protocol.md` | §6 五戳正本/副本；§7 LEDGER append-only；新增 §12 真实 body Gate 0 与干跑 |
| `gate0.md` | 新增 Gate 0-REAL（取代 rev9 的合成 ENTRY/BYTE 主张）；保留 rev8 Gate 0 继承 |
| `README.md` / `H-decisions.md` / `adversarial.md` | H-16…H-24；N1–N17 负向控制；rev9 缺陷与更正 |
| `legs/scripts/harness/issue28/{hrana,runner}.py` | A/B/E/F/G |
| `legs/scripts/{legrun,leglib,r84_campaign}.py` | `epoch="r84-rev10"`、`try/except` 新错误、G6.17 需要的 LEDGER 提交信息（不变）、`FROZEN_IDENTITY` 路径 |
| `legs/drivers.sha256` | 新 sha 清单；LEDGER 行改为注释 |
| `legs/_prior-epoch-r84-rev8/MANIFEST.sha256` | 从 `$D/legs/` 原样复制（内容不变） |
| `legs/_prior-epoch-r84-rev9/MANIFEST.sha256` | 新建：12 条已接受腿 + 1 条 incomplete（三文件）的 sha 清单 |
| `freeze.json` / `freeze.txt` / `MANIFEST.sha256` | 身份、pins、包清单（排除 LEDGER 与 legs 证据） |
| `scripts/*` | `make_rev10_criteria.py` / `make_rev10_thresholds.py`（若确需）/ `make_rev10_freeze.py` / `gate0_real_bodies.py` / `dryrun_accept.py` / `selfcheck.py` |

### 6.2 必须逐字节不变（附证明命令）

| 对象 | 证明 |
|---|---|
| 40 个阈值与 `thresholds.json` | `shasum -a 256 rev10/thresholds.json rev10/checks/thresholds.json` == `bf17e9a532b780fc…`；40 项 `(name,value,criteria_line_text)` 深度相等 |
| `legs/plan.txt` | sha256 == `d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1`；86 行 / 3,663 B；端口 25000–25083；腿序逐行相同 |
| B1 `legs_order_round1/2` | 8 元素数组逐项相等（`["C","F","F","C","C","F","F","C"]` / `["F","C","C","F","F","C","C","F"]`） |
| 样本量 / 统计口径 / 配额 / NP 词汇 / `void_conditions` / `fail_conditions` / `response_entry_invariant` / `byte_invariant` | criteria 前 7,263 行逐字节相同（见 §6.4） |
| `revision_1..9` 全部文本 | 同上 |
| rev8 的 35 腿、rev9 的 12 腿与全部 rev8/rev9 冻结件 | `legs/_prior-epoch-*/MANIFEST.sha256` 重算 + `git status` 无改动 |
| 候选代码 `e5607b14` 与两侧二进制 | `git diff 5f811433..HEAD -- prototypes/` 为空；二进制 sha 与 `freeze.txt` 相同 |

```bash
# 关键：criteria 的 append-only 证明（前 7263 行必须逐字节相同）
cmp <(head -n 7263 $D/rev10/criteria.json) <(head -n 7263 $D/rev9/criteria.json)
python3 -B - <<'PY'
import json,hashlib
a=json.load(open("$D/rev9/criteria.json")); b=json.load(open("$D/rev10/criteria.json"))
# 40 thresholds deep-equal, B1 orders, sample sizes, statistics, gates, void/fail 全部相等
PY
```

### 6.3 `freeze.json` / `freeze.txt` / `MANIFEST` / `drivers` 的新内容

```jsonc
// freeze.json（rev10）
{
  "schema_version": "r84-freeze-v1",
  "criteria_version": "r84-v10",
  "revision": 10,
  "epoch": "r84-rev10",
  "frozen_at_utc": "<UTC>",
  "freeze_commit": "<内容提交 A>",
  "freeze_tag_object": "<annotated tag sha 或 absent>",
  "frozen_before_any_leg_of_epoch": true,
  "frozen_before_any_r84_leg": false,
  "measurement_legs_at_freeze": 0,
  "measurement_legs_at_freeze_prior_epochs": 47,
  "prior_epoch_archives": [
    {"epoch":"r84-rev8","manifest":"legs/_prior-epoch-r84-rev8/MANIFEST.sha256","sha256":"f3d35c58…","legs":35},
    {"epoch":"r84-rev9","manifest":"legs/_prior-epoch-r84-rev9/MANIFEST.sha256","sha256":"<新>","legs":12,
     "incomplete_legs":1,
     "incomplete":["f1-protobuf-pipeline-a-r1-1（leg.txt/meta.json/metrics.json，无 raw）"]}
  ],
  "merged_criteria": {"sha256":"<新>","lines":<新>,"bytes":<新>},
  "thresholds_lineage": {
    "path":"checks/thresholds.json","sha256":"bf17e9a5…","lines":726,"bytes":26162,
    "recorded_criteria_identity":{"sha256":"b0ba4820…","lines":7264,"bytes":424457},
    "superseded_criteria_identities":[
      {"sha256":"b0ba4820…","lines":7264,"bytes":424457,"label":"r84-v9"},
      {"sha256":"a31caaac…","lines":6841,"bytes":397692,"label":"r84-v8"},
      {"sha256":"424aded1…","lines":6841,"bytes":397691,"label":"r84-v6/v7"}],
    "rule":"40 个阈值逐值不变；rev10 只在文件末尾追加 revision_10，不移动任何 criteria 行"
  },
  "ops": {"total": 43, "replace": 21, "add": 22, "delete": 0},
  "checker": {"sha256":"<新>","second_impl":{"sha256":"<新>"},"rev10_changes":[...]},
  "gate0": {
    "real_bodies": {"status":"PASS","manifest":"rev10/gate0/real-bodies/manifest.json","manifest_sha256":"<新>",
                    "cases": 6, "mismatches": [], "binaries": {...}},
    "dryrun": {"status":"PASS","checker_json_sha256":"<新>","legs":84,"gates":"6/6 PASS",
               "negative_controls":"17/17 expected","note":"pre-freeze draft identity; must be replayed post-freeze (V7)"}
  },
  "drivers": {
    "path":"legs/drivers.sha256","sha256":"<新>",
    "source": {"repo":"/Users/kk/code/peri-loom","path":"scripts/perf-reliability/issue28/",
               "commit":"<source commit>","vendored":"verbatim copy","diff":[]}
  }
}
```

- `freeze.txt`：`legs_LEDGER_rows_at_freeze=0 append_only=true`、`drivers_sha256=…`、`gate0_real_bodies=…`、
  `gate0_dryrun=…`、`campaign_legs=84`、`revision=10`、`epoch=r84-rev10`、`supersedes_freeze_sha256=<rev9 freeze.txt sha>`。
- `MANIFEST.sha256`：包内除 `MANIFEST.sha256` 自身、`legs/LEDGER.jsonl`、`legs/<leg_id>/**` 外的全部文件。
- `drivers.sha256`：driver + harness + 一次性脚本；**不含** LEDGER。

### 6.4 criteria 的 append-only 变更（唯一允许的文本改动）

在 `rev9/criteria.json` 的**末尾**追加一个顶层对象（`json.dumps(indent=2, ensure_ascii=False)` 顺序）：

```jsonc
"revision_10": {
  "revision": 10,
  "epoch": "r84-rev10",
  "supersedes": {"revision": 9, "criteria_sha256": "b0ba4820…", "freeze_sha256": "<rev9 freeze.txt>"},
  "reason": "rev9 的冻结仪器在执行中暴露出 7 项结构缺陷（A/B/C/D/E/F/G），使 84 腿在任何平台行为下都不可能给出可用判决；rev10 只修仪器与证据钉法，不改任何阈值/样本量/统计口径/腿序/门强度。",
  "instrument_only": true,
  "invariants": {
    "thresholds": "40 个 (name,value) 与 criteria_line_text 逐字不变；thresholds.json 与 checks/thresholds.json 逐字节不变",
    "sample_sizes": "F1/L1 125、B1 60、H1 20、W1 20、X1L 4×50、X1S 8×500/3200 timed/4000 raw/16 块/8 客户端",
    "statistics": "tm10、线性插值分位、bootstrap 2000/seed 20261108、Fisher 单侧、tail 4.0 ms、slow 带、np_tail_band 逐字不变",
    "leg_plan": "legs/plan.txt 逐字节不变（84 腿 / 端口 25000–25083 / B1 8 元素 legs_order）",
    "candidate": "e5607b14 不改一个字节"
  },
  "instrument_fixes": {
    "A": "pipeline entry 计数改读 HTTP v3 的 results；request_entries 由请求体条目数得出；未知形态抛 PipelineEntryShapeError",
    "B": "Measurement 属性访问；谓词真值不变",
    "C": "五戳以 leg.txt 为正本、meta.stamp 为副本，两者必须存在且相等；新增与冻结值逐条比对（V12）",
    "D": "LEDGER 从 frozen_files 移入 append_only_files；G1.9 仍逐字节校验其余冻结件；新增 G1.12/G6.17",
    "E": "protobuf wire 级 entry 计数（PipelineResp.field3 → StreamResult → StreamResponse 1/2）",
    "F": "protobuf 掩码下钻到 StmtResult.field4/field8；真实响应上零 span 必须报错",
    "G": "cursor response_step_count 改为结构扫描（step_begin 帧数）"
  },
  "request_entries_source": "the number of entries in the request body sent to /v3/pipeline (execute entries + close); never the response length",
  "protobuf_traversal": "PipelineResp.field3 -> StreamResult.ok(1)|error(2) -> StreamResponse.close(1)|execute(2) -> ExecuteStreamResp.result(1) -> StmtResult{field4 varint, field8 fixed64}",
  "rev9_disposition": "rev9 的 12 条腿只作证据，不复用、不补跑、不并入 rev10 的判决集合；第 13 条腿为 incomplete，不重跑",
  "mask_spec_id_note": "byte_invariant.mask_spec_id 保持 r84-v9-mask-1：闭集与替换字节未变，改动只是按判据原文实现下钻"
}
```

- **为什么能保证 40 个阈值逐字节不变**：新键追加在文件末尾，前 7,263 行一字不动；
  `thresholds.json.entries[*].criteria_line` 仍指向同一行、同一字面量；`G1.7` 照常通过。
- **`G1.2b` 的 lineage 用法**：`thresholds.json` 记录的 `criteria_identity` 仍是 rev9 的
  `b0ba4820…`；`freeze.thresholds_lineage.superseded_criteria_identities` 已包含它，
  且 `freeze.merged_criteria` == 现算 rev10 criteria ⇒ `G1.2b` 走 predecessor 分支 PASS
  （这是 v7 已存在、已验证的机制，不是新放松）。
- **`revision_10` 不放任何阈值字面量、不放任何样本量数字的“新值”**，只引用不变式声明，
  避免出现第二份权威。

### 6.5 冻结提交序列（消除 rev9 的身份歧义）

推荐的固定顺序（`frozen_before_any_leg_of_epoch=true` 在 A 之前成立）：

1. **A（内容提交）**：`rev10/` 全部内容文件（含 `freeze.txt` 的占位 `freeze_commit=` 留空说明）。
2. **tag**：`git tag -a r84-rev10-freeze -m "r84 rev10 freeze content" A`（本地，不 push）。
3. **B（身份提交）**：写 `freeze.json.freeze_commit=A`、`freeze_tag_object=<tag sha>`，
   重新生成 `checks/check-pins.json`、`freeze.txt`、`MANIFEST.sha256`；提交。
4. **记录口径（写进 README/H-decisions）**：
   - 权威包字节 = **B**（`git show B:rev10/**`）；
   - `freeze_commit` 指向 **A**（内容树），`git show A:rev10/freeze.json|freeze.txt|MANIFEST|check-pins.json`
     与 B **预期不同**，这不是篡改；
   - G6.12 检查 `A` 是证据 HEAD 的祖先；G6.16 用 A 的 tree 校验 `freeze_tree` 戳。
   （rev9 只有 A+B 两步、没有 tag，导致 V6 必须写「两种口径」的澄清；rev10 用 tag 消除它。）

---

## 7. 验证清单与顺序（给新独立 verifier）

**固定顺序：新冻结 → 新独立验证 → 全新 84 腿 → campaign 独立验证。**

verifier 只读；不修任何东西；证据写 `/private/tmp/r84-rev10-verify/`。

| 项 | 内容 | 通过判据 |
|---|---|---|
| **V1 身份与 pins** | 逐行重算 `MANIFEST.sha256`（排除 LEDGER/legs 证据）、`drivers.sha256`、`check-pins.json`；`head -n 7263` 比对 rev9 criteria；40 阈值深度比对；`plan.txt` sha；B1 8 元素 | 0 mismatch；thresholds 与 plan 字节相同 |
| **V2 A 的真实性** | 用 `rev10/gate0/real-bodies/records/G0-R1.json` 的 body 重算：旧实现 `(0,0,0,0)`、新实现 `(2,1,1,0,2)`；`request_entries=2` 来自请求长度 | 一致；旧实现在同 body 上必须复现失败 |
| **V3 A′ 的删除检测** | 在真实 body 上删一条 execute，断言 `request_entries` 仍为 2 且 G5.8 FAIL | 通过（证明不再是 `req=total`） |
| **V4 B 的差分** | 旧字典谓词 vs 新属性谓词 10k 随机例；`Runner` 在 2 条样本上不再抛异常 | 0 差异、0 异常 |
| **V5 C 的裁定** | 读 criteria `rule_3a_leg_stamp` + protocol §6 + `legrun.py:326/713` + `r84_campaign.py:122`；用 N9–N12 复现 G6.6/G6.16 的翻红 | 裁定成立；4 个负向控制全部 FAIL |
| **V6 D 的钉子** | 空 LEDGER → G1.9/G1.12 PASS；append 1 行 → 仍 PASS；改写第 3 行 → G6.17 FAIL；`MANIFEST` 在 append 后 `shasum -c` 仍全 OK | 通过 |
| **V7 E/F 的 wire** | 用 40 B body 复算三实现：`(2,1,1,0,2)`、span=`["field-8-fixed64"]`；截断/换 entry/加未知字段各 1 例 | 三实现 0 差异；负向全部具名抛错 |
| **V8 G 的 cursor** | H1 真实 body：`steps == N` == 掩码 duration 数；删一帧后 G5.7 FAIL | 通过 |
| **V9 干跑（post-freeze 重放）** | 用**最终冻结包**重新生成 84 腿夹具并跑 `check.py`；跑 `dryrun_accept.py`；17 个负向控制 | `VERDICT: PASS` / `MERGE_ALLOWED: true` / exit 0；84/84 槽位结构良好；NP-INSTRUMENT 0 |
| **V10 无放松审计** | 逐条比对 rev9 vs rev10：40 阈值、样本量、统计、legs_order、void/fail、NP 词汇、`response_entry_invariant`、`byte_invariant`；列出所有**新增/收紧**项 | 0 处放松；新增项清单与 H-decisions 一致 |
| **V11 Gate 0 证据** | manifest sha、6 个 case、端口前后为空、launcher_stop clean、无 LEDGER 写入、body sha 与 records 一致 | 全部通过 |
| **V12 rev9 处置** | `rev10/legs/` 在冻结时为空；rev9 12 腿 + 第 13 腿 sha 与 `_prior-epoch-r84-rev9/MANIFEST.sha256` 一致；`legs-facts` 更正 | 通过；无复用/补跑 |
| **V13 源 harness 同修** | `rev10/legs/scripts/harness/issue28/*` 与源仓库同 commit 的对应文件逐字节相同；源仓库有真实 body 契约测试；平台侧有 wire golden 测试 | 0 差异；测试存在且在 `main` 上通过 |
| **V14 冻结时序** | `freeze.json.frozen_at_utc` 早于第一条腿；腿文件 mtime 晚于 freeze；`frozen_before_any_leg_of_epoch=true`；A/B 提交口径与 §6.5 一致 | 通过 |

campaign 结束后再做一次独立验证（V15）：84 腿证据完整性、`GATES`/`VERDICT`/`MERGE_ALLOWED`、
`LEDGER` 84 行、G6.17 前缀重放、`perf-results.json` 与 §10.1 schema。

---

## 8. rev9 的 12 条腿（明确处置）

1. **只作证据**：保留在 `$D/rev9/legs/` 原处、原字节；不移动、不提交、不改名。
2. **不复用**：rev10 的 `legs/` 是全新目录；`freeze.json.prior_epoch_archives` 只记录其 sha 清单与计数。
3. **不补跑**：`fail_conditions[2]` 与 `retest_rule` 的 rev9 判决原样保留；rev10 不重评。
4. **第 13 条腿**：记录为 `incomplete_legs=1`（3 个文件，无 raw），不重跑、不写 LEDGER。
5. **`legs-facts.tsv` 更正**：第 13 行的 `leg_commit=26c0a9f9…` 标注为 `rev8-same-name`，
   rev10 的 `legs/_prior-epoch-r84-rev9/README.md` 里写清这一点。
6. **不复用 preflight 结论**：rev10 必须重新核对二进制 sha、fixture sha、端口、磁盘与 `arm_selfcheck`。

---

## 9. 修复一类问题（不只修这一个文件）

**来源核查结论**：`rev10/legs/scripts/harness/issue28/` 的 6 个模块中，`contract.py`、`fixture.py`、
`hrana.py`、`report.py`、`run.py` 与仓库 `scripts/perf-reliability/issue28/` **逐字节相同**；
`runner.py` 是 rev9 的扩展副本。仓库源里**不存在** A/B/E（没有 `count_pipeline_entries`、
没有掩码 `.get`、`hrana.py` 的 `parse_pipeline_*` 本就按 `results`/嵌套 protobuf 解析）。
也就是说：**A/B/E/F/G 是 rev9 在扩展副本里新引入的，不是从源继承的**。

**同修方案（推荐，避免下一次复制再犯）**：

1. **先在源仓库修 `hrana.py`**：加入 `iter_proto_fields(buf, base)`、`count_pipeline_entries(body, codec)`、
   `mask_spans_json/protobuf`（带 span），并让 `parse_pipeline_*` 与计数器共用同一个 field walker。
2. **在源仓库加契约测试**（`scripts/perf-reliability/test_issue28_support.py`）：
   - 真实 312 B JSON body（hex 字面量 + sha256 断言）→ `(2,1,1,0,2)`；
   - 真实 40 B protobuf body（hex 字面量）→ `(2,1,1,0,2)` + span `["field-8-fixed64"]`；
   - 21 条 B1 形状；未知形态必须抛错；
   - 这些测试属于离线单测（不开 socket），并进 CI。
3. **在平台侧加 wire golden 测试**（`prototypes/v1/platform`）：
   - `[execute, close]` 的 JSON 顶层键固定为 `baton/results`；
   - protobuf 顶层 field 序列固定为 `[3,3]`，field 8 位于
     `3→1→2→1→StmtResult`；一旦编码器改层，测试先红。
4. **vendor 步骤**：rev10 的副本 = 源仓库同 commit 的**逐字节复制**（同一 `hrana.py`/`runner.py`），
   `freeze.json.drivers.source = {commit, path, diff: []}`；`selfcheck.py` 断言
   `sha(rev10 副本) == sha(git show <commit>:<path>)`。这样「复制」不再是一次重新实现。
5. **禁止**在冻结包里再出现「夹具由被测实现生成」的 Gate 0（rev9 的 0-ENTRY/0-BYTE 就栽在这里）。

---

## 10. 风险、开放问题、边界声明

### 10.1 风险

1. **criteria 追加改动 identity**：任何在正文中插字都会移动 40 个阈值行号。必须用「文件末尾追加」，
   并用 `head -n 7263` 证明；一旦有人中途改了正文，G1.7/G1.2b 会红，冻结必须中止。
2. **G6.6 由 NP 收紧为 FAIL**：如果某条腿的 `meta.stamp` 在崩溃时没写全，campaign 会 `NP-VOID`。
   这是正确行为，但要求 `legrun.py` 在**开测前**就把 stamp 写进 `meta.json`（当前是 `document` 初值，
   满足；需在 dry-run 与 Gate 3 崩溃演练中复验）。
3. **G6.17 依赖每腿只有一条 LEDGER 提交**：如果将来改成批量提交（一次提交多条腿），
   「每次 +1 行」的断言会失效。rev10 的 protocol 明确保持「每腿一条 `r84-leg:` 提交」。
4. **protobuf 掩码依赖 field 8 存在**：旧 worker 省略 metrics 会让 G5.7 必 FAIL。Gate 0 必须断言
   field 8；若未来 worker 变更，先改 Gate 0 与判据，不得现场放宽。
5. **baton 闭集**：protobuf 掩码不含 baton；若平台开始给 pipeline 回写字符串 baton，掩码 sha 会变。
   Gate 0 断言「无 field 1」把这一风险前移。
6. **三实现相关 bug**：driver/checker/oracle 若由同一人按同一份说明写，可能同错。
   缓解：三份实现用不同算法（token 流 / 递归下降 / 两阶段），差分语料含真实 body + 17 个变异。
7. **X1 的 entry 记账仍未进门**：`response_entry_invariant.expected` 不含 X1L/X1S（20 条腿）。
   rev10 保持 `expected` 不变（避免正文改动）；dry-run 的验收脚本会断言其字段正确，但**不是冻结门**。
   这是显式登记的缺口，若未来要闭合，需要一次新的 revision（插入 `expected` 会移动行号）。
8. **H1 20 MB body 不入库**：records 只存 sha/span/step/首尾片段；H1 的 body 级负向控制只在
   Gate 0 的临时证据里做，verifier 需现场重放。
9. **单机 macOS + 本机卷**：Gate 0/干跑都不构成容量或 SLA 证明。

### 10.2 开放问题（需要协调者/用户裁决）

| # | 问题 | 选项 | 建议 |
|---|---|---|---|
| Q1 | 是否把 X1L/X1S 加入 `response_entry_invariant.expected`（收紧，但会移动 criteria 行号 ⇒ 需要重算 40 个 `criteria_line`） | (a) 保持不动（推荐，零行移动）；(b) 新开 revision 处理 | (a) |
| Q2 | 冻结身份用 annotated tag（§6.5）还是 rev9 式两提交无 tag | (a) tag（推荐，消除歧义）；(b) 两提交 + 显式口径说明 | (a) |
| Q3 | 源 harness 的同修是否在 rev10 冻结前进入 `main` | (a) 先合源、再 vendor（推荐）；(b) 只在冻结包内修、源仓库留 TODO | (a) |
| Q4 | Gate 0 的 25100–25109 端口段是否需要登记进 `protocol.md` 的禁用/保留表 | (a) 登记（推荐）；(b) 只写在 gate0.md | (a) |
| Q5 | rev9 的 `legs-facts.tsv` 更正落在 `$D/rev9-run/` 还是只在 `rev10/legs/_prior-epoch-r84-rev9/README.md` 说明 | (a) 只在 rev10 说明（不改 rev9 证据）；(b) 原地更正（会改 rev9 证据） | (a) |

### 10.3 边界声明

- 本设计**不改变候选代码**（`e5607b14` 与两侧二进制零改动）、**不放宽任何阈值**、
  **不改样本量/统计口径/`legs_order` 语义/配额**、**不新增可合入的 `NOT_PROVEN`**。
- 本设计**不实施**：不写代码、不建 freeze、不跑 Gate 0/campaign；实现与冻结由后续执行角色完成。
- 本设计**不把 rev9 的 12 条腿并入 rev10 的判决集合**，也不宣称 rev9 的任何结论。
- 本设计的所有行号引用基于 HEAD `e5b232a7` 的 `$D/rev9/`；实现时若文件已变，以符号名（函数名）为准。

---

## 11. 实施顺序（给执行角色）

```text
P0  源仓库 harness 升级 + 单测 + 平台 wire golden（Q3=(a)）
P1  rev10/ 目录骨架：复制 plan.txt、prior-epoch manifests、thresholds.json（逐字节）
P2  driver 修 A/B/E/F/G；checker/oracle 修 A/C/D/E/F/G；check-pins/MANIFEST/drivers 生成器
P3  criteria += revision_10（末尾追加）+ 新 delta/appendix C；pins 重算
P4  Gate 0-REAL（真实 body 6 例 + 5 次重复 + 负向）→ 证据入库
P5  84 腿 schema 精确夹具 + git 夹具 + 17 个负向控制
P6  干跑 stage-1（draft 包）：checker 全模式 + dryrun_accept → 全绿
P7  冻结：A → tag → B；重算 pins/MANIFEST/freeze.txt/freeze.json；dryrun stage-2 作为 V7 重放
P8  新独立 verifier 跑 V1–V14
P9  全新 84 腿（端口 25000–25083，逐腿提交）
P10 campaign 独立验证（V15）
```

---

## 12. 附：关键源码锚点（实现时按函数名定位，不按行号硬编码）

| 对象 | 锚点 |
|---|---|
| JSON 计数器（错） | `runner.py::count_pipeline_entries`（`:911-920`） |
| `request_entries`（错） | `runner.py::_pipeline_measurement`（`:590`） |
| 掩码谓词（错） | `runner.py::_pipeline_measurement`（`:608-612`） |
| protobuf 掩码（错） | `runner.py::_mask_protobuf`（`:882-909`）；`check.py::mask_proto_body`（`:2174`）；`second_impl.py::masked_sha256_proto`（`:290`） |
| cursor step（错） | `runner.py::_cursor_measurement`（`:694`）；`check.py::_mask_occurrence_problems`（`:2297-2301`） |
| 五戳生产 | `legrun.py:326`、`:713-717`；`leglib.py::frozen_identity` |
| 五戳消费（错） | `check.py::g6_*`（`:2609-2618`、`:2929-2962`） |
| LEDGER pin | `check-pins.json:123`；`check.py::verify_frozen_files`（`:925`）；`MANIFEST.sha256:28`；`drivers.sha256:5`；`freeze.txt:53` |
| G5.8 | `check.py::entry_accounting_verdict`（`:1992`）、`g5_*`（`:2475-2517`） |
| 平台写出点 | `hrana_http.go:96-99`（`results`）、`:835`（`body["results"]`）；`hrana_protobuf.go:922-1013`（`field 3 → 1 → N`）、`:690-752`（StmtResult field 3/4/6/7/8） |
| 真实 body 解析器（本就正确） | `hrana.py::parse_pipeline_json`（`:269`）、`parse_pipeline_protobuf`（`:305`）、`read_fields`（`:173`） |

---

### Critical Files for Implementation

- `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev9/legs/scripts/harness/issue28/runner.py`
- `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev9/legs/scripts/harness/issue28/hrana.py`
- `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev9/checks/check.py`
- `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev9/checks/check-pins.json`
- `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev9/legs/scripts/legrun.py`
