# R84 B1「HTTP 200 少 1–2 条 execute」机制结论的独立复核

- 复核者角色：verification（独立验证者），不采信调查者 `findings.md` 的任何主张，全部结论由本轮命令自取。
- 仓库：`/Users/kk/code/peri-loom`（`HEAD=e5607b14`，分支 `fix/r82-local-lease-revocation`）
- 证据根 `$D` = `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`
- 复核时间窗：本轮会话；未修改任何项目文件，未启停任何服务，未跑 campaign / cargo / go test。
- Python 一律 `PYTHONDONTWRITEBYTECODE=1 python3 -B`；结束后 `find -name __pycache__ -newermt "-30 minutes"` 为空。

---

## 结论

**VERDICT: PASS**

P1–P8 全部可判并已判。归属（平台按设计返回 per-step `quota_exceeded` error entry；campaign 采样与冻结 500 rps 冲突；harness 分类覆盖掩盖拒绝并绕过冻结 void 条件）由一条闭合的间接证据链支持：代码路径 + **逐字节可复算**的响应长度模型（429 整包 211 B 被精确复现）+ 三腿拒绝/缺失/actions/admitted 的精确算术 + 三臂二进制同一性。未发现任何未披露的反证。

唯一遗留的证据形态缺口（未保存响应 body，P8）已由本轮新增的严格字节模型闭合：在「一条 ok entry 被替换为 77 B error entry」的模型下，六个分组的隐含单条 ok entry = **242.4–243.4 B（极差 0.94 B）**；在「整条删除」模型下隐含值必须从 243.7 单调升到 251.9（极差 5.11 B）并留下 **+60…+75 B（k=1）/ +135…+148 B（k=2）** 的残差，该残差恰为 ~k×68–75 B。详 P4。

同时发现两条与调查者无关、但影响 R84 收尾的事实：

1. **三腿全部应 VOID**：冻结 `criteria.json.performance.void_conditions[1]` 明写「出现 429 或任何配额拒绝（**含 pipeline 内 quota_exceeded**）」；`legrun.py:536-538` 也实现了该检查，但 `runner.py:538-541` 先把 `error_code` 覆盖成 `row_count_mismatch`，检查永远看不到 `quota_exceeded` ⇒ 三条 B1 腿都应作废，实际只有 C 腿（整包 429）被判 VOID。
2. **`deviations.md` 的 D-18 事实错误**：F 臂两腿的拒绝**确实落进了计时样本**（20 / 22 条），不是「恰好没有落进」。

---

## P1–P8

### P1 三臂平台/worker 二进制同一性

**命题**：A/C/F 三臂平台侧同一个二进制（`a51b5725…`）；C 与 F 只差 `PERI_LEASE_REVALIDATE_INTERVAL_MS`；**「A 与 C/F 的差别在 worker 二进制（base `1330e399…` vs cand `b6952052…`）」**。

**Command run**
```
cd $D && PYTHONDONTWRITEBYTECODE=1 python3 -B -c "<遍历 legs/*/meta.json，按 arm 去重 platform/worker start,end 与 arm_env_injected>"
grep -n "WORKER_BASE\|1330e399" legs/scripts/*.py
grep -n "worker_sha_start != leglib.SHA_WORKER_CAND" legs/scripts/legrun.py
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "<读 criteria.json performance.arms / arm_environment_rules / identity.binaries>"
grep -rn "1330e399" --include=*.md $D ; grep -c 1330e399 /private/tmp/r84-drop-investigate/findings.md
```

**Output observed**
```
==== ARM 'A' legs= 8
  platform (start,end): ('a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560', same)
  worker   (start,end): ('b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61', same)
  env: {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "0", "PERI_SESSION_VALIDATION_LOCAL": "0"}
==== ARM 'C' legs= 13  platform a51b5725…  worker b6952052…  env {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "0"}
==== ARM 'F' legs= 14  platform a51b5725…  worker b6952052…  env {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "1000"}

leglib.py:40: WORKER_BASE = BIN / "peri-loom-base"
leglib.py:45: SHA_WORKER_BASE = "1330e3990042eb5d311fc481e841ba42f78c7777758af76bc8a9883edf467987"
（其余出现处：无。legrun.py 只 import WORKER_CAND）
legrun.py:248: worker_sha_start = leglib.sha256_file(leglib.WORKER_CAND)
legrun.py:274: if platform_sha_start != leglib.SHA_PLATFORM or worker_sha_start != leglib.SHA_WORKER_CAND: SystemExit

criteria.json identity.binaries.platform_candidate.role = "A/C/F 三臂与 Gate 0 的**唯一**平台二进制"
criteria.json identity.binaries.worker_candidate.role = "A/C/F 三臂、Gate 0、对抗与崩溃恢复的**唯一** worker 二进制"
criteria.json identity.binaries.worker_baseline_crosscheck_only.role = "只用于 G0-5 的「关掉即旧行为」对照；**不得**出现在任何 A/C/F 腿"
criteria.json performance.arm_environment_rules[0] = "三臂共用同一个平台二进制与同一个 worker 二进制；只靠两个环境变量区分。"
criteria.json performance.arms = {A: 同一二进制 + VALIDATION_LOCAL=0 + INTERVAL=0; C: 同一二进制 + INTERVAL=0; F: 同一二进制 + INTERVAL=1000}

grep 1330e399 *.md → 只出现在 stageB-campaign/README.md:50（登记为 "worker base control"）、
gate0/*（G0-5 对照）、crash-recovery/CONSTRUCTION/*；findings.md 命中数 = 0
```
三条腿 `leg.txt` 亦为同一组值（`platform_sha256_start/end` 都是 `a51b5725…`，`worker_sha256_start/end` 都是 `b6952052…`，launcher `10c44c8a…` 相同）。

**Result: CONFIRMED（平台同一性、C/F 只差 interval）/ REFUTED（子命题「A 与 C/F worker 二进制不同」）**
- 决定性部分成立且比命题更强：三臂**平台与 worker 二进制都相同**，唯一差别是两个环境变量；`worker_environ_observed` 证明变量确实到达 worker。
- 子命题「A 臂用 base worker `1330e399…`」被三处独立证据否证：35 个 `meta.json` / 三腿 `leg.txt`、`legrun.py` 只使用 `WORKER_CAND` 并硬校验其 sha、以及 `criteria.json` 明文规定 base worker「不得出现在任何 A/C/F 腿」。
- **该子命题不是调查者的主张**：`findings.md` §Q1/摘要 4 明确写「A/C/F 同一对二进制」，全文 0 次提及 `1330e399`。冲突来自任务书的转述，不与 `findings.md` 冲突。

### P2 harness 分类覆盖

**Command run**
```
grep -n -E "failures = \[item|if failures:|outcome = \"expected_limit\"|if spec.kind == \"batch\"|outcome = \"mismatch\"|error_code = \"row_count_mismatch\"" scripts/perf-reliability/issue28/runner.py
sed -n '505,545p' scripts/perf-reliability/issue28/runner.py
grep -n -A10 'key="B1.batch-20"' scripts/perf-reliability/issue28/contract.py
sed -n '269,302p' scripts/perf-reliability/issue28/hrana.py
```

**Output observed**
```
runner.py:514:            failures = [item for item in reply.results if not item.ok]
runner.py:527:            if failures:
runner.py:529:                error_code = failures[0].error_code or "error"
runner.py:530:                detail = failures[0].error_message or ""
runner.py:530:                outcome = "expected_limit" if _is_result_limit(error_code) else "error"
runner.py:532:                outcome = "ok"
runner.py:538:            if spec.kind == "batch" and spec.expected_rows is not None:
runner.py:540:                    outcome = "mismatch"
runner.py:541:                    error_code = "row_count_mismatch"
runner.py:542:                    detail = "expected %d rows, got %d" % (spec.expected_rows, rows)

contract.py:144-152: key="B1.batch-20", kind="batch", sql="SELECT 1", expected_rows=20, batch_size=20
hrana.py:292-300: elif entry.get("type") == "error": results.append(PipelineResult(ok=False, response_type="error",
                  error_code=str(error.get("code") or ""), error_message=str(error.get("message") or "")))
```
赋值顺序：**先**在 514 收集 `failures`、527–530 用 `failures[0]` 写 `error_code`（`quota_exceeded`）与 `outcome="error"`；**后**在 538–541 对 `kind=="batch"` 无条件覆盖成 `mismatch` / `row_count_mismatch`。`rows` 只累加 `item.ok and item.response_type=="execute"`，被拒 step 记 0 行，故 `rows=19/18` 必然触发覆盖。

**Result: PASS（CONFIRMED）**。`hrana.py` 正确保留了 `type:"error"` 的 code（`ok=False`、`error_code` 非空），缺陷纯在 `runner.py` 的 batch 后置覆盖。

### P3 平台语义：per-step 准入 → error entry，HTTP 仍 200

**Command run**
```
grep -n -E "for entryIndex|case \"execute\"|append\(response.Results.*\"type\": \"error\"|if reply.unknown|func .*dispatch" prototypes/v1/platform/hrana_http.go
sed -n '498,521p;988,1010p' prototypes/v1/platform/hrana_http.go
sed -n '165,240p' prototypes/v1/platform/admission.go
sed -n '170,182p;432,456p' prototypes/v1/platform/sqlcontract/contract.go
```

**Output observed**
```
hrana_http.go:337: for entryIndex := 0; entryIndex < len(pipeline.Requests); entryIndex++ {
hrana_http.go:498: case "execute":
hrana_http.go:501:   value, reply := handler.executeWithin(entryRequest, credential, stream.session, entry.Stmt, resultLimit)
hrana_http.go:508:   if reply.unknown { failPipeline(reply); return }
hrana_http.go:512:   if reply.code != "" {
hrana_http.go:513:     rememberFailure(reply)
hrana_http.go:514:     response.Results = append(response.Results, map[string]any{"type": "error",
                     "error": map[string]any{"message": hranaErrorMessage(reply), "code": reply.code}})
hrana_http.go:995-1006: dispatch(): json.Marshal(input) → httptest.NewRequest → handler.gateway.ServeHTTP(recorder, internal)
hrana_http.go:1081: reply := handler.call(request, credential, "/v1/sql/statement", …)

admission.go:190-199: if control { … state.control++; return permit }   // close 不耗令牌
admission.go:215-232: state.tokens = min(accrued+elapsed*generalRate, max(accrued, generalRate))
admission.go:233-235: if *credit < 1 { return nil, rejectionRate }
contract.go:178: {"quota_exceeded", Capacity}
contract.go:445-456: Unknown(status): outcome_unknown→true; evidence.Proven()→false; Class()==Statement→true; return status>=500
```
成功路径不使用 `failPipeline`（只有 `limitFailure` / `failPipeline*` / `writePipelineAuditFailure` 会改状态码），因此 pipeline 内 error entry 不改变外层 HTTP 状态。

**Result: PASS（CONFIRMED）**。`quota_exceeded` 属 `Capacity`、非 `Statement`、429<500 ⇒ `Unknown=false` ⇒ 不中止 pipeline，append 一条 `type:"error"` entry，HTTP 仍 200，且 error entry 与其它 entry 同处一个响应体。

### P4 字节算术：替换，而非删除

**Command run**
```
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "<按 20-rows 分组统计 response_bytes；用 assembleHranaResponse 骨架
  反解单条 entry 大小：total = 58 + Σentries + 20(逗号) ；X_close=41；X_error=77>"
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "<重建 C 腿整包 429 body 长度并与 raw 记录比对>"
```

**Output observed**
```
C  b1-…-c-r1-1: k=0 n=40 mean=4992.9 | k=1 n=17 mean=4808.9 | k=2 n=2 mean=4646.5
F1 b1-…-f-r1-1: k=0 n=41 mean=4993.1 | k=1 n=18 mean=4809.8 | k=2 n=1 mean=4654.0
F2 b1-…-f-r1-2: k=0 n=41 mean=4988.6 | k=1 n=16 mean=4820.2 | k=2 n=3 mean=4637.0
（k = 缺失行数；http_error 样本已排除）

k=0 组直接测得 X_ok = 243.5–243.7 B（三腿）
模型 A（一条 ok entry 被 77 B error entry 替换）隐含 X_ok：
   C 242.8 / 243.0 ; F1 242.8 / 243.4 ; F2 243.4 / 242.4   → 极差 0.94 B
模型 B（整条 ok entry 删除、无 error entry）隐含 X_ok：
   246.8 / 251.5 ; 246.9 / 251.9 ; 247.4 / 251.0           → 极差 5.11 B，且随 k 单调上升
模型 B 相对 k=0 的 X_ok 的残差：k=1 +59.7 / +60.3 / +75.1 B；k=2 +141.0 / +148.3 / +135.4 B
   （≈ k × 68–75 B，即每条缺失恰缺一条 70 B 量级的 error entry）

逐条差值（同腿 ok 均值 − mismatch 均值）= 184.0 / 183.3 / 168.4 B；两处 rows=18 相对 k=0 = 346/339/352 B ≈ 2×173
payload probe 同腿字节差：C 4958/4797(−161)/4786(−172)；F1 4986/4831(−155)/4822(−164)；F2 5000/4808(−192)/4656(−344≈2×172)

整包 429 体（hranaPipelineFailureReply）重建长度 = **211**，raw 记录 C 腿 429 样本 response_bytes = **211**（逐字节吻合）
```
估算方法与依据：`assembleHranaResponse`（`hrana_encoded_execute.go:717-745`）固定骨架 `{"baton":"<32hex>","results":[` + `]}` + 换行 = 58 B，21 个 entry 之间 20 个逗号；close entry `{"type":"ok","response":{"type":"close"}}` = 41 B；ok execute entry 按 `hrana_encoded_execute.go:282-310` 的字段序重建（`decltype`/`query_duration_ms` 位数决定 241–248 B 的抖动）；error entry 按 `hrana_http.go:514` 的 map（json.Marshal 键排序，两个键都是 `quota_exceeded`）= 77 B。用同一重建器计算 429 体得到 211 B，与实测 211 完全相等，说明该重建器（字段集、消息回落规则、换行）是准确的。

**Result: PASS（CONFIRMED，间接但闭合）**
- 「整条删除」模型要求同一条 ok entry 在不同 k 下变大 8 B，且残差按 k 精确累加 ~68–75 B/条；「替换为 error entry」模型给出六个分组一致的 242.4–243.4 B。
- 三腿的两处 rows=18 样本差值 ≈ 2×（184/173），进一步支持「每条缺失 = 少一条 ok、多一条 error」。
- **诚实标注**：三条腿的 `raw.jsonl` **不保存响应 body**（26 个字段，无 body/entry 字段；`payload_probe` 只存 `status/bytes/masked_sha256`）。本结论是代码 + 字节重建，不是 body 直接观测。

### P5 计数对齐

**Command run**
```
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "<meta.metrics_before/after 差分取 rejected_requests_total /
  rejection_reasons_total / admitted_requests_total / actions_total；raw 统计 ok/mismatch/缺失行>"
```

**Output observed**
```
腿                          arm  admitted  rejected(rate_limit)  actions(open/statement/close)  计时缺失行  probe缺失  open 429
b1-json-pipeline-c-r1-1     C     1341        24                 63 / 1240 / 62                  21          2         1
b1-json-pipeline-f-r1-1     F     1364        22                 63 / 1260 / 63                  20          2         0
b1-json-pipeline-f-r1-2     F     1361        25                 63 / 1260 / 63                  22          3         0

admitted + rejected: 1365 / 1386 / 1386
1386 = 63 个 pipeline × 22 次准入（1 open + 20 execute + 1 close；close 持许可但不耗令牌）
C 腿 1365 = 1386 − 21：唯一一次 open 处 429 中止了该请求，20 条 execute + 1 条 close 未发出
  → actions 也正好少 20 statement 与 1 close（1240 vs 1260、62 vs 63）

三腿首个 mismatch 均为 sample 25（样本 25–60 密集出现），与「warmup 21 token + 前 24 样本 24×21=504 token
  > 桶 500」的令牌模型一致
```
逐腿算术：
- C：**24 = 1（open 429）+ 21（计时内 statement 拒绝）+ 2（probe）**
- F1：**22 = 0 + 20 + 2**
- F2：**25 = 0 + 22 + 3**

**Result: PASS（CONFIRMED）**
- 三腿「拒绝数 = 缺失行数（含 probe）」精确对齐，误差 0。
- **关于任务书指出的「24 = 1+21+2 = 23」**：`findings.md` 中**不存在**这个等式。其 §Q5 表写的是「计时缺失 21 + probe 2 = **23**」，再与「open 429 = 1」合成总拒绝 **24**（`24−1=23`），算术自洽。任务书转述有误，调查者此处无误。

### P6 候选 diff 范围

**Command run**
```
cd /Users/kk/code/peri-loom && git rev-parse --short=8 HEAD && git diff --stat 5f811433 e5607b14 && git diff --name-status 5f811433 e5607b14
git merge-base e5607b14 main ; git log --oneline e5607b14 ^main ; git merge-base --is-ancestor 5f811433 e5607b14
```

**Output observed**
```
HEAD=e5607b14 (fix/r82-local-lease-revocation)
merge-base(e5607b14, main) = 5f811433645010a352444c1101f255721a873c5e   → 5f811433 是真实分叉点
分支上非 merge 提交：仅 e5607b14 一条

M prototypes/v1/platform/dev.py
M prototypes/v1/platform/gateway_fenced_write_evidence_test.go
M prototypes/v1/platform/test_dev_sql_observer.py
M prototypes/v1/src/authority_rpc/provider.rs
M prototypes/v1/src/ownership.rs
M prototypes/v1/src/ownership/runtime.rs
M prototypes/v1/src/ownership/runtime_tests.rs
M prototypes/v1/src/ownership/tests/session_validation_adversarial.rs
M prototypes/v1/src/worker_rpc/server.rs
A prototypes/v1/tests/lease_revalidation.rs
M prototypes/v1/tests/p4_runtime_helpers/remote.rs
M prototypes/v1/tests/statement_worker.rs
（12 files, +1511/−12）
```
逐个判定：`dev.py` = launcher 环境变量白名单（不参与平台二进制）；两个 Go 文件是测试；其余 9 个全是 Rust worker/测试。**`hrana_http.go`、`admission.go`、`hrana_encoded_execute.go`、`gateway_http.go`、`sqlcontract/` 均不在清单内**。

**Result: PASS（CONFIRMED）**。候选在 Go 生产代码上零改动，无法在机制上决定 Hrana entry 的组装/写出或准入判定。

### P7 偏差记录冲突

**Command run**
```
grep -n "D-18" $D/deviations.md ; sed -n "<D-18 段>,末尾" $D/deviations.md
# 对照 P5 实测 mismatch 数
```

**Output observed**
```
deviations.md:489（D-18 正文）：
  「同批 F 臂两条 B1 腿同样有 22 / 25 次 `rate_limit` 拒绝（它们恰好没有落进计时样本）。」

实测：
  F1 腿 mismatch 19 条，其中 18 条 rows=19、1 条 rows=18 → 计时内拒绝 20 条，首个在第 25 样本
  F2 腿 mismatch 19 条，其中 16 条 rows=19、3 条 rows=18 → 计时内拒绝 22 条，首个在第 25 样本
  （另有 probe 拒绝 2 / 3 条；F 臂无顶层 429）
```
**Result: PASS（CONFIRMED 调查者；即 deviations.md 该句 REFUTED）**。F 臂两条腿各有 19 条 mismatch，拒绝确实落在计时样本内，只是以 step error 形式存在、被 harness 覆盖成 `row_count_mismatch`，因而没有触发 void 条件。D-18 的「恰好没有落进计时样本」与实测不符。

补充：D-18 另写 C 腿 429 在「第 34 条计时样本」，`raw.jsonl` 实为 `sample_index=35`（`duration_ms=149.70` 一致），属 1-based/0-based 表述偏差，不影响结论。

### P8 仪器缺口

**Command run**
```
sed -n '91,196p' $D/legs/scripts/legrun.py          # payload_probe 实现与写入字段
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "<打印 raw.jsonl 首行 keys；检查 meta 中 body/entry 关键字>"
grep -c '"body"' $D/legs/b1-*/raw.jsonl
```

**Output observed**
```
legrun.py:157-159: out.append({"status": raw.status, "bytes": len(body), "masked_sha256": leglib.sha256_bytes(masked)})
                   # body 只用于算长度与掩码哈希，立即丢弃
legrun.py:181-196: document = {"samples": out, "distinct_masked": …, "bytes": …, "consistent": …}

raw.jsonl keys(26)：… response_bytes, rows, rows_read, rows_written, affected_row_count, query_ms, outcome,
                    error_code, detail, operation, concurrency, baton_reused, connection_reused, request_id,
                    baton_out, cleanup_ms, cleanup_error …
meta.json 中含 body/entry 的键：[]（无）
payload_probe.samples[0] 的键：['bytes','masked_sha256','status']
```
**Result: PASS（CONFIRMED）**。`raw.jsonl` 与 `meta.json` 均无响应体或 entry 级字段；仅凭已保存数据无法**直接**观测「有 error entry」还是「整条缺失」，只能靠代码 + 字节算术（P4）。

---

## 三方归属的独立判断

我自己的证据链只支持一种归属：**Branch B（平台既有行为按设计 + campaign 采样/配额冲突 + harness 分类缺陷）**。

**Branch A（候选专属缺陷）不成立**，三条彼此独立的否证：

1. **三臂同二进制**（P1）：A/C/F 的平台与 worker sha256 完全相同（`a51b5725…` / `b6952052…`，start=end）。不存在「只有候选代码那一侧」的实验组，因此任何三臂共有的现象在结构上都无法归因于候选 diff。
2. **C 臂是候选新特性关闭的对照组，仍复现**（P5）：C 臂 `PERI_LEASE_REVALIDATE_INTERVAL_MS=0`（= 当前 main 可见行为），仍有 21 条计时内拒绝 + 1 次 open 429 + 2 条 probe 拒绝，数量与 F 臂同量级（F1 20，F2 22）。若新增 watchdog 是原因，C 臂应干净。
3. **diff 范围**（P6）：候选只改 launcher、Go 测试与 Rust worker/测试，没有触碰 Hrana 组装/写出、准入、sqlcontract。即使有缺陷，也产生不了「HTTP 200 + 少一行」这一形状。

**补充否证（本轮新增）**：三腿的拒绝原因 100% 是 `rate_limit`，与租约/会话无关；三腿工作量完全相同（admitted+rejected = 1386 = 63×22，C 腿少 21 是因 open 429 中止），说明拒绝是**同一负载对同一令牌桶**的确定性结果，不是某一臂的行为差异。

**Branch B 的完整机制**（我自己的证据）：
- 平台对每条顶层 execute 重新进入网关并独立走准入（P3），B1 一次 pipeline = 22 次准入（1 open + 20 execute + 1 close）。
- 冻结配额 500 rps、桶容量 500；60 个计时样本 + 3 个 probe 共 63 个 pipeline = 1386 次准入、1323 次耗令牌，在 ~1.5–1.7 s 内完成 ⇒ 结构性贴近/超过令牌补给，第 25 个样本起桶耗尽（三腿一致）。
- 被拒的 execute 变成 77 B 的 `{"type":"error",...}` entry，HTTP 仍 200（P3/P4）。
- harness `runner.py:538-541` 把 `quota_exceeded` 覆盖成 `row_count_mismatch`（P2），于是
  (a) 冻结 void 条件「含 pipeline 内 quota_exceeded」被绕过（`legrun.py:536-538` 永远读不到该 code）；
  (b) F 臂两腿被判 OK，只有 C 臂因为 open 处整包 429 才 VOID。
- **结论升级**：按冻结 `void_conditions[1]`，**三条 B1 腿都应 VOID**，现在只有一条。

**第三种解释（契约/驱动/环境）**：有一项独立成立且值得单列——**冻结判据与冻结驱动的不一致**。criteria 的 void 条件包含 pipeline 内 quota，但共享 harness（`scripts/perf-reliability/issue28/runner.py`）的分类规则把该信息抹掉；这不是候选的问题，也不是平台的问题，而是**测量层契约缺陷**。它与 Branch B 同向，不构成第三种归属。环境因素（主机负载）不参与本现象：三腿的拒绝/缺失/actions 完全可由令牌桶算术解释。

**P1 是否足以排除 Branch A**：**是**（在「候选 diff」这一维度上足够）。平台同一性证明三臂共享同一份产物，因此 B1 现象不可能只在候选侧出现；但要完全排除候选，还需 C 臂复现（已具备，P5）。两条合起来把 Branch A 关死。

---

## 对既有验证报告 C5 的裁定建议

**建议：修正（改判）**。C5 的原文主张是：

> 「平台侧 wire 级静默丢整条 execute entry（HTTP 200、有效 JSON、无 error entry），不是 harness 期望不符，也不是 harness 解析问题」
> 「响应体比 20 条短约 150-190 字节/条且 no error entry」
> 「丢 entry 发生在本次未定位的更低/共享层（worker batch 回复消费或其它路径）」

**我实测到的最强反证**（三条，按强度排序）：

1. **单条 ok execute entry 的真实大小是 243.5–243.7 B，不是 150–190 B**。它由 k=0 组（20 行、无拒绝）直接反解得到：`response_bytes − 58（骨架）− 41（close）− 20（逗号）` ÷ 20。C5 用「整条 entry ≈150–190 B」去解释 161/172 B 的差值，本身就把待解释量当成了结论；实际差值 168–184 B 对应的是「243 B 的 ok entry 被 ~60–77 B 的 error entry 替换」。
2. **「整条删除」模型留下按 k 累加的残差**：k=1 残差 +60/+60/+75 B、k=2 残差 +141/+148/+135 B，恰好是每条一次 68–75 B；而「替换」模型在六个分组给出恒定的 242.4–243.4 B（极差 0.94 B）。删除模型无法解释这个结构性残差。
3. **429 整包长度被逐字节复现**：用与 entry 相同的重建器（`hranaFailureFields` 字段集 + 换行）算出 211 B，与 raw 记录的 C 腿 429 样本 `response_bytes=211` 完全相等；同一重建器给出的 error entry = 77 B，与残差量级吻合。

**次要修正**：C5 说「不是 harness 期望/解析问题」。解析确实没有问题，但**分类**有缺陷——`runner.py:538-541` 覆盖了 `quota_exceeded`，直接导致冻结 void 规则失效（P2/P5）。因此「不是 harness 问题」这一半措辞需改为「解析无问题、分类有缺陷」。

**建议的替代措辞**：
> C5′：HTTP 200 的 mismatch 样本并非平台丢条。每个被拒的顶层 execute 在 pipeline 响应体内被编码为 77 B 的 `{"type":"error","error":{"code":"quota_exceeded",…}}` entry，ok entry（≈243 B）被替换，故响应体短 ~166–184 B/条。`runner.py:538-541` 的 batch 分类随后把 `quota_exceeded` 覆盖为 `row_count_mismatch`，使冻结 void 条件（含 pipeline 内 quota）失效。没有直接 body 证据（`raw.jsonl` 不存 body），但代码路径 + 字节模型 + 计数逐条对齐构成闭合证据链。

**C5 中应当保留的部分**：请求确为 20 条 execute（`request_bytes=1413` 恒等）、解析器不丢条目、`status=429` 与 `mismatch` 不在同一样本、首异常都在第 25 样本、缺失数与拒绝数近似相等——这些本轮均复现。**应当撤回的部分**：整条 entry 缺失、150–190 B 的 entry 大小、「更低/共享层（worker batch 回复消费）」的推断。

---

## 未验证项与残余风险

1. **没有历史响应 body**：P4/P8 的结论是代码 + 字节算术的推断，无法直接看到 `"type":"error"` 字样。补一条 19 行样本的 body 即可把间接证据变成直接证据。
2. **guarded batch 与准入拒斥的交互未读**：B1 的连续 execute 会被 `planGuardedBatch` 合批（≤8 条）；一个 entry 在准入处被拒时，批次槽位的消费/泄漏语义我没有逐行核验。它不改变「响应里出现 error entry」的结论（字节已定），但可能是另一个潜在缺陷（错位/泄漏），需单独审。
3. **令牌模型的精确时刻未验证**：桶容量/回填推导与我实测的「首个 mismatch 都在第 25 样本」一致，且 `admitted+rejected = 63×22` 精确闭合；但每个样本的回填不均匀，无法预测后续每个 mismatch 的位置。
4. **`worker_environ_observed` 只覆盖两个变量**：不排除其它环境变量在两臂间不同（`arm_env_injected` 只记录注入的两个；`observer_check` 显示诊断开关全 0）。
5. **未复核 `parseGuardedBatchReply` 的严格性**（调查者引用 `gateway_guarded_batch.go:211-263`）；我的结论不依赖它。
6. **未做真实栈复现**（禁止起服务）：边界结论依赖静态代码 + 既有数据。
7. **D-18 的第二处小错**：429 样本号 34 vs 实测 35；不影响任何判定。

---

## 我没有做的检查

- 没有启动 Docker / `dev.py` / 任何服务，没有跑 campaign，没有跑 `cargo` / `go test`（按任务约束）。
- 没有读取 `/private/tmp/peri-r75/`。
- 没有修改、删除或改写任何既有证据文件、冻结件、驱动或代码；只写 `/private/tmp/r84-drop-verify/`。
- 没有 git 写操作；历史只用 `git show`/`git diff`/`git log`/`git merge-base` 读。
- 没有直接观测任何历史响应 body（不存在于已保存证据中），也没有重放请求去抓取新的 body。
- 没有验证 Gate 0 / 对抗 / 崩溃恢复产物，也没有复核三条腿之外的其他 32 条腿（只按需读取了聚合口径）。
- 没有对 `worker_rpc` 侧的租约复核代码做逐行审计（候选机制本身不在本次冲突的判定路径上）。
