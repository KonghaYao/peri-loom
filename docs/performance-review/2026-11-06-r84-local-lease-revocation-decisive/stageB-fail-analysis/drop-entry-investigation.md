# r84 B1「HTTP 200 少 1–2 条 execute」机制调查（只读）

对象：冻结包 `$D` = `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`；
候选 `e5607b14`（只读 `git show`/`git diff`）；三腿 `raw.jsonl`/`meta.json`。未修改任何仓库/worktree/冻结件，
未启停容器/占端口/重跑腿；临时文件只写 `/private/tmp/r84-drop-investigate/`。

## 0. 摘要

1. **平台没有丢 entry。** 每条顶层 execute 都经 `executeWithin → /v1/sql/statement` 走一次平台准入
   （`hrana_http.go:1081`、`gateway_http.go:354-369`）；被令牌桶拒绝时适配器把它编码成
   `{"type":"error","error":{"code":"quota_exceeded","message":"quota_exceeded"}}`（`hrana_http.go:512-514`），
   pipeline 继续，最终 HTTP 200。
2. **「无 error entry」是误判。** harness 的 B1 `kind=="batch"` 分支（`runner.py:538-542`）在行数不符时无条件把
   `outcome/error_code/detail` 覆盖成 `mismatch / row_count_mismatch / expected 20 rows, got N`，掩盖已有 error entry。
3. **触发：campaign 采样 vs 冻结配额。** B1 每样本 22 次准入（1 open + 20 statement + 1 close；close 不耗令牌）。
   计时前还有 1 个 warmup 样本（`legrun.py:365-372`）：warmup 21 + 前 24 样本 24×21 = 525 次耗令牌，
   桶 500 + 前 60ms 约 30 回填 ⇒ 第 25 样本开头约剩 5–10 令牌 ⇒ 恰有 1 条被拒（三腿实测均为 sample 25 少 1 行）；
   该样本 372ms 期间回填令牌，之后只间歇少 1–2 条。
4. **臂：非候选专属。** A/C/F 同一对二进制，只靠环境变量区分（`criteria.json:1423-1434`）；B1 只跑 C/F
   （`criteria.json:1513-1533`、`protocol.md:153`）。C 腿关闭候选新增 watchdog（interval=0）仍复现。
5. 平台二进制 base 与 cand 逐字节相同（`stageB-campaign/README.md:48`）；候选 diff 12 文件不含 Hrana/准入/写出代码。
6. **复现**：Go 单测用 `newGatewayFixture` + `httptest`，预置桶 `tokens=21.5−k`，发 20 execute + close，
   断言 200 / 21 entries / k 个 `quota_exceeded` error / rows=20−k；不依赖 Docker/端口/真实 worker。

---

## Q1 臂语义

**命令**：`nl -ba $D/criteria.json | sed -n '1421,1434p;1513,1533p'`；`nl -ba $D/protocol.md | sed -n '146,159p'`；
`grep -n 'B1.batch-20' $D/legs/plan.txt`；三腿 `meta.json` 的 `arm_env_injected`/`worker_environ_observed`。

**原文**：
- `criteria.json:1423-1427`：`A:"同一二进制 + PERI_SESSION_VALIDATION_LOCAL=0 + PERI_LEASE_REVALIDATE_INTERVAL_MS=0"`；
  `C:"同一二进制 + 本地校验默认开（变量**不设置**）+ PERI_LEASE_REVALIDATE_INTERVAL_MS=0（= 当前 main 的可见行为）"`；
  `F:"同一二进制 + 本地校验默认开 + PERI_LEASE_REVALIDATE_INTERVAL_MS=1000（修复后）"`。
- `criteria.json:1429-1430`：三臂共用同一平台/worker 二进制，只靠两个环境变量区分；变量由候选 `dev.py` 转发给 worker。
- `criteria.json:1513-1519`（B1）：`"arms": ["C","F"]`、`timed_samples_per_leg: 60`。
- `protocol.md:148-159`：F1 json/protobuf 是 A/C/F；L1/B1/H1/W1/X1S 是 C/F；**`A=8（全在 F1 两协议）`**。
- `plan.txt:35-37`：第 33/34/35 腿依次 `C/F/F`（端口 25032/25033/25034）。
- 三腿 `meta.json`：`platform_sha256=a51b5725…`、`worker_sha256=b6952052…` 相同；C 腿注入 `PERI_LEASE_REVALIDATE_INTERVAL_MS=0`，
  F 腿 `=1000`；`PERI_SESSION_VALIDATION_LOCAL` 三腿均为 `null`（本地校验默认开）。

**结论**：A=关本地校验、无新 watchdog（模拟 authority 往返）；C=本地校验开、无新 watchdog（=当前 main 可见行为）；
F=本地校验开 + 新 watchdog（候选修复）。三臂不是 base/cand 两个二进制。B1 只跑 C/F 是冻结计划的显式选择，
冻结文本未给理由（推断：唯一需要 A 的 retention 只适用于 F1，`criteria.json:1943-1948`；B1 门 `rule_b1` 只需 C-vs-F）。

---

## Q2 候选 diff 范围

**命令**：`git diff --stat 5f811433 e5607b14`；`git diff --name-only 5f811433 e5607b14`；
`git diff --stat 5f811433 ea63e9f6 -- prototypes/`（空，确认 base `ea63e9f6` 相对候选父提交只多 docs/CLAUDE.md，`criteria.json:7` 成立）。

```
platform/dev.py 12± ; platform/gateway_fenced_write_evidence_test.go +55 ; platform/test_dev_sql_observer.py +32
src/authority_rpc/provider.rs 29± ; src/ownership.rs +4 ; src/ownership/runtime.rs +306 ; src/ownership/runtime_tests.rs +232
src/ownership/tests/session_validation_adversarial.rs 9± ; src/worker_rpc/server.rs +43
tests/lease_revalidation.rs +396 ; tests/p4_runtime_helpers/remote.rs +8 ; tests/statement_worker.rs +397
（12 files, +1511/−12）
```

| 文件 | 性质 | 触碰 Q2 区域？ |
|---|---|---|
| `dev.py` | 新增 `worker=True` 白名单，转发两个 `PERI_*` | 否（不碰 SQL/配额路径） |
| `platform/*_test.go`、`test_dev_sql_observer.py` | 测试 | 否 |
| `authority_rpc/provider.rs` | 新增 `database_state()`（watchdog 读 authority） | 否 |
| `ownership.rs`/`runtime.rs` | 后台租约复核 pass，可 `stop(..., Revoked)` | 否（worker 会话失效，非响应组装） |
| `worker_rpc/server.rs` | watchdog 周期调度 revalidation | 否 |
| `tests/*` | 测试 | 否 |

**结论：候选 diff 在机制上不能引发响应条目缺失。** 未改 Hrana pipeline 响应组装（`hrana_http.go`、
`hrana_encoded_execute.go`）、逐 entry 派发、准入/限流（`admission.go`、`gateway_http.go`）、HTTP 写出/flush、
结果预算或错误编码。唯一行为通道是租约复核可能让会话失效——那会产生 `sql_unavailable`/`session_moved`
错误 entry 或非 200，不会静默少条；且 C 臂（pass 关闭）同样复现（Q6）。
`stageB-campaign/README.md:48` 记录 `platform（base = cand）` sha256 同为 `a51b5725…`。

---

## Q3 代码路径追踪

**主循环/派发**：`hrana_http.go:337` 遍历 `pipeline.Requests`；`:344-370` 首条 entry 触发隐式 `hranaOpen`；
`:378-385` 连续只读 execute 规划成 `guardedBatch`（≤8 条），但每条 entry 仍各自走内部 HTTP 派发。
`hrana_http.go:498-521`：

```go
case "execute":
    ...
    dispatched = true
    value, reply := handler.executeWithin(entryRequest, credential, stream.session, entry.Stmt, resultLimit)
    if ctx.Err() != nil { limitFailure(504, "pipeline_timeout"); return }   // :504-507
    if reply.unknown { failPipeline(reply); return }                        // :508-511
    if reply.code != "" {
        rememberFailure(reply)
        response.Results = append(response.Results, map[string]any{"type": "error", ...})  // :512-514
    } else if encoded, ok := value.(hranaEncodedEntry); ok { ... }          // :515-518
    else { response.Results = append(response.Results, 正常 execute) }      // :519-521
```

`hrana_http.go:995-1006`：`dispatch` 用 `httptest.NewRequest` + `handler.gateway.ServeHTTP` —— 每个 entry
重新进入网关、**重新走完整准入**；`:1081` 发送 `/v1/sql/statement`。

**准入/限流**：`gateway_http.go:348-369` 非 deferred 时 `admission.reserve`，拒绝即
`gatewayRefusal(429,"quota_exceeded",reason)`（`:359-362`）；deferred 在 `gateway_sessions.go:318-320` reserve。
`admission.go:190-199`：`control`（close）在令牌检查前 return，不耗令牌；`:215-236` 每项目一个令牌桶，
`tokens` 初值=`RequestsPerSecond`（`:154`/`:176`），按 `elapsed*RequestsPerSecond` 回填（上限 500），`<1 ⇒ rejectionRate`。
默认 500 rps/100 并发/16 会话/4 MiB：`management_tenancy.go:28-47`；三腿 `state.json` 实测 `"requests_per_second":500`。

**错误→响应**：内部 429 body 由 `gateway.writeResponse` 生成（`gateway_http.go:690-755`，`:693` 只写 `code`，
本地拒绝无 `message`）。`hranaGatewayReply`（`hrana_http.go:956-985`）：`quota_exceeded` 属 `Capacity`
（`sqlcontract/contract.go:178`），`Unknown(429)=false`（`contract.go:445-456`）。`hranaReply` 注释明确规定
（`hrana_http.go:893-898`）：「unknown is the only condition that may abort a pipeline... a failure the platform
proved — settled or rejected — stays a step error and the pipeline continues」。随后 append error entry，
`hranaErrorMessage` 回落 code（`:928-938`）⇒ `{"type":"error","error":{"message":"quota_exceeded","code":"quota_exceeded"}}`（77 B）。

**写出**：非 200 只有 `limitFailure`（`:290-302`）、`failPipeline*`（`:303-314`、`:832-847`，写 `reply.status`）、
`writePipelineAuditFailure`（`:853-862`，503）。成功路径 `:652-673` 先 `collector.FlushDeferred`（失败→503），
再 `assembleHranaResponse`（`hrana_encoded_execute.go:717-745`，逐 entry 追加、不筛选），最后
`writer.Write` 且**检查写错误**（`:667-671`）。无 `Content-Length` 预置、无流式截断、无 entry 级 `continue`、
无 rows 截断、无 panic recover。

**结论**：被限流的 entry 被编码成 error entry 并继续（不是整请求中止，也不是静默跳过）；外层状态由最后成功写出决定为 200。

---

## Q4 机制候选排序

| # | 机制 | 可能性 | 支持证据 | 反证 | 需补证据 |
|---|---|---|---|---|---|
| 1 | 逐 entry 准入 429 → **error entry**；harness `kind=batch` 分支把 error 覆盖成 row_count_mismatch | **很高** | ①三腿「拒绝数=缺失行数」精确到 probe（Q5 表）：23/22/25；②warmup 21 + 前 24 样本 24×21=525 次耗令牌 vs 桶 500+~30 回填 ⇒ 第 25 样本仅剩 ~5–10 令牌 ⇒ 恰 1 条被拒（三腿一致）；③`execute`只有 200/错误 entry 两条出口；④响应字节差 155–192 ≈ ok entry ~242 − error entry 77；⑤C 腿（watchdog 关闭）同样复现 | 无保存的 body，error entry 由代码+字节重建 | 抓一条 19 行样本 body |
| 2 | 平台静默跳过该 entry（无 error entry） | 很低 | 表面「无 error entry」来自 harness 分类而非 body | ①代码无跳过分支；②字节差 ~166 < 整条 ok entry ~243；整条消失应 ≈4705–4755 B，实测 4786–4831；③拒绝/缺失逐条对上 | — |
| 3 | pipeline 中途中止但头已发 200 | 很低 | 无 | 失败路径都写 `reply.status`（429/503/504）；会产生非 200 或半截 JSON；`json.loads` 未失败 | — |
| 4 | guarded batch 回复少结果 | 很低 | 无 | `parseGuardedBatchReply` 要求 `next==len(items)`、index 连续（`gateway_guarded_batch.go:211-263`），不合格整块 unknown；entry 仍逐条派发 | — |
| 5 | 候选 watchdog 撤销租约 | 很低 | 无 | C 腿 interval=0 同样复现；失效会走 error entry/非 200；三腿拒绝原因 100% `rate_limit` | worker 日志（三腿为空） |
| 6 | 结果预算/rows 截断 | 排除 | — | 超限走 413（`hrana_http.go:596-599`）；~5KB << 4MiB | — |
| 7 | 传输短写/JSON 截断 | 排除 | — | 短写返回错误并 return（`:667-671`），会 `decode_error` 而非 `mismatch` | — |
| 8 | harness 解析器丢条 | 排除 | — | `json.loads` 后逐条 append（`hrana.py:269-302`），无过滤 | — |

**为什么只少 1–2 条**：每条 execute 独立准入（22 次/样本），拒绝只影响该条；pipeline 按设计继续。
mismatch 样本 duration 88–372ms，期间回填 ≥1 令牌，后续 entry 又能通过（慢的原因未归因，可能是拒绝路径的
审计/耐久开销，也可能是 worker 抖动）。
**为什么恢复**：慢样本自身回填桶（第 25 样本 372ms ≈ 回填 186 令牌）。

---

## Q5 证据取证

**raw.jsonl**：字段 `scenario/protocol/kind/phase/round_index/sample_index/status/duration_ms/ttfb_ms/request_bytes/
response_bytes/rows/rows_read/rows_written/affected_row_count/query_ms/outcome/error_code/detail/operation/concurrency/
baton_reused/connection_reused/request_id/baton_out/cleanup_ms/cleanup_error`。**不保存响应体，也不保存 entry 级字段**；
`error_code/detail` 已被 `runner.py:538-542` 的 batch 覆盖逻辑改写。
**meta.json**：`payload_probe` 只有 `status`/`bytes`/`masked_sha256`（`legrun.py:159`），`groups` 也只有 hash 与字节数（`:169-196`）。**不保存 body**。

**能直接证明**：HTTP 200；`rows`=19/18；`request_bytes=1413`（20 execute+close）；`response_bytes` 比 20 行样本短 155–192 B；
三腿 `rejected_requests_total` / `rejection_reasons_total.rate_limit` = 24/22/25；`actions_total` = open 63、
statement 1240/1260/1260、close 62/63/63。

**不能直接证明**：「无 error entry」——没有保存 body 支撑；三条重建指向相反结论：

| 腿 | 计时缺失行 | probe 字节（同腿 20 行基线） | probe 缺失 | 缺失合计 | statement 拒绝（总拒绝−open 429） |
|---|---:|---|---:|---:|---:|
| 33 `b1-…-c-r1-1` | 17×1+2×2=21 | 4958 / 4797(−161) / 4786(−172) | 2 | **23** | 24−1=**23** |
| 34 `b1-…-f-r1-1` | 18×1+1×2=20 | 4986 / 4831(−155) / 4822(−164) | 2 | **22** | **22** |
| 35 `b1-…-f-r1-2` | 16×1+3×2=22 | 5000 / 4808(−192) / 4656(−344≈2×172) | 3 | **25** | **25** |

- 逐腿「缺失合计 == statement 拒绝数」精确相等；第 33 腿 1 次 open 拒绝正对应唯一 429 样本
  （close 62 vs 63、statement 1240 vs 1260：该 pipeline 在 open 处中止、未进入 20 条语句与 close）。
- 20 行体 ≈ 28 B 框架 + 20×~243 B + close 41 B + 20 逗号 ≈ 4950–5000 B；19 行若**整条删除**应 ≈4705–4755 B，
  实测 4786–4831 B；差额 ~77–125 B 恰在一条 quota error entry（77 B）量级。
- **推断（非直接观测）**：响应体语法完整、条目数不足，但被删的 ok entry 位置上有 error entry。

---

## Q6 是否候选专属

**结论：平台既有（与候选无关）——更精确：campaign 采样节奏 vs 冻结 500 rps + harness 分类缺陷；不是平台丢条。**

1. 候选 diff 12 文件不含 Hrana/准入/响应代码；平台二进制 base 与 cand **逐字节相同**（`stageB-campaign/README.md:48`，`a51b5725…`）。
2. C 臂 = 候选新特性关闭（`PERI_LEASE_REVALIDATE_INTERVAL_MS=0`，`criteria.json:1425`），仍出现 19 条 mismatch /
   21 行缺失 / 24 次 `rate_limit` ⇒ 候选新增 watchdog 不可能是原因。
3. 三腿拒绝原因 100% 是 `rate_limit`（`meta.metrics_before/after` 差分），与租约/会话无关。
4. 触发：B1 每 pipeline 21 次耗令牌准入（close 免费）×60 样本；warmup 21 + 前 24 样本 504 = 525 次耗令牌
   vs 桶 500 + 前 60ms 约 30 回填 ⇒ 第 25 样本开头剩 ~5–10 令牌、恰 1 条被拒（三腿首个异常均为 sample 25，D-18 已记录方向）。
5. 「候选提高吞吐→更易撞桶」：本地校验并非本候选引入（C 臂=当前 main 可见行为）；A 臂在 B1 未跑。
   即使吞吐改变撞桶时刻，也只是**触发条件**；「缺陷」是 harness 对 error entry 的分类覆盖，base 上同样存在。

**升格为「候选专属」需要**：①base worker+base platform 在同一 B1 节奏下不出现 19 行响应；或
②腿内出现 `stop(Revoked)`（`ownership/runtime.rs:376+` 的 `lease_revalidation outcome=revoked`）。两者均无；C 臂是反证。
**升格为「平台缺陷」也需要**：一条保存的 19 行 body 证明没有 error entry——目前没有，且字节/代码指向相反。

---

## Q7 最小确定性复现设计（只设计，不实现不运行）

### 方案 A（首选）：Go 单测，fixture + httptest，不需要 Docker/端口/worker

**文件**：`prototypes/v1/platform/hrana_pipeline_step_quota_test.go`（新文件，package `platform`）。
复用 `gatewayFixture`（`gateway_fixture_test.go:220-265`）与 `hrana_http_test.go:410-432` 的
`newHranaHTTP(fixture.gateway).ServeHTTP(...)` 调用形态。

```go
func TestHranaPipelineStepQuotaBecomesAnErrorEntry(t *testing.T) {
    for _, k := range []int{0, 1, 2} {                 // k = 尾部被拒的 execute 数
        fixture := newGatewayFixture(t)
        fixture.state.Update(func(s *State) error {     // 放大结果预算；rps=1 使回填 <1 token/500ms
            p := s.Projects["project-a"]
            p.Quotas.RequestsPerSecond = 1
            p.Quotas.MaxResultBytes = 1 << 20
            s.Projects["project-a"] = p
            return nil
        })
        fixture.gateway.admission.mu.Lock()             // open 耗 1、每条 statement 耗 1、close 免费
        fixture.gateway.admission.projects["project-a"] =
            &projectAdmission{tokens: 21.5 - float64(k), last: time.Now()}
        fixture.gateway.admission.mu.Unlock()

        requests := make([]map[string]any, 0, 21)       // 与 harness 的 B1 完全同形
        for i := 0; i < 20; i++ {
            requests = append(requests, map[string]any{
                "type": "execute", "stmt": map[string]any{"sql": "SELECT 1", "want_rows": true}})
        }
        requests = append(requests, map[string]any{"type": "close"})
        body, _ := json.Marshal(map[string]any{"requests": requests})
        request := httptest.NewRequest(http.MethodPost, "/db/tenant-a/db-a/main/v3/pipeline", bytes.NewReader(body))
        request.Header.Set("Authorization", "Bearer "+fixture.tokenA)
        request.Header.Set("Content-Type", "application/json")
        response := httptest.NewRecorder()
        newHranaHTTP(fixture.gateway).ServeHTTP(response, request)
        // 断言清单见下
    }
}
```

**确定性**：`rps=1` 时测试期间回填 <1 token；`tokens=21.5−k` ⇒ 前 20−k 条 execute 通过、最后 k 条被拒。
`close` 不耗令牌（`admission.go:190-199`）；`MaxSessions=8`/`MaxConcurrent=2` 不会误伤（内部请求串行、close 释放座位）。

**断言清单**：
- **HTTP 状态**：`response.Code == 200`（即使有条目被拒，不是 429/500）。
- **body 完整性**：`json.Unmarshal` 成功；`len(results) == 21`（20 execute + 1 close），没有条目消失。
- **error entry**：恰好 k 条 `type=="error"`、`error.code=="quota_exceeded"`、`error.message=="quota_exceeded"`。
- **ok entry**：其余 20−k 条 `type=="ok"` 且 `response.type=="execute"`，1 条 close。
- **行数（harness 口径）**：ok execute 的 `len(result.rows)` 之和 == 20−k ⇒ 当前 harness 会记为
  `mismatch/row_count_mismatch`，修复后应记为 `error/quota_exceeded`。
- **未派发**：`fixture.upstream.count("statement") == 20−k`（被拒 entry 没到 worker）。
- **指标**：`rejected_requests_total` 增量 == k；`rejection_reasons_total["rate_limit"] == k`；
  `errors_total["quota_exceeded"] == k`。
- **对照组 k=0**：21 条全 ok、rows==20、拒绝指标 0。

**为何不需要真实栈**：可观察单元是「一个 21-entry pipeline 的响应组装」，在 `hranaHTTP.ServeHTTP` + 网关准入 +
fixture upstream 内即可完整复现；worker 只提供 statement 结果形状（fixture 已提供）。campaign 的 60 样本节奏
只决定撞桶时刻，不改变响应形状。

### 方案 B（可选，覆盖分类缺陷）：离线 harness 单测

`scripts/perf-reliability/test_issue28_support.py` 构造 19 个 ok execute + 1 个 `error_code="quota_exceeded"` 的
`PipelineReply`，喂给 `runner._pipeline_measurement`（或抽出的纯函数）断言：
当前返回 `mismatch/row_count_mismatch`（记录 bug）；修复后返回 `error/quota_exceeded`。
同时建议把 pipeline 内 step error `quota_exceeded` 加入 campaign `void_conditions`——目前
`deviations.md:484-486` 只把顶层 HTTP 429 记作 void。

### 若坚持真实栈（最小方案，不执行）

1 platform（`go build ./cmd/peri-platform`）+ 1 worker（`peri-loom-v1`）+ 本地 authority，不启 Docker；
项目 `requests_per_second=22`，用 harness `pipeline_json` 发 20 execute + close 循环 3 次即可稳定看到末条
execute 变成 `quota_exceeded` error entry。方案 A 已覆盖同一代码路径，真实栈只增加进程/端口成本。

---

## 8. 未解决问题与残余风险

1. **没有保存的响应体**：error entry 由代码 + 字节算术重建（155–192 B vs 77 B），非直接观测；建议补抓一条 19 行 body。
2. **probe 字节噪声**：`payload_probe.bytes` 未掩码（`legrun.py:159`），同腿 ±20 B 来自 `query_duration_ms`
   文本长度；不影响 ~166 B 结论量级。
3. **令牌模型**：warmup 21 + 前 24 样本 504 = 525 次耗令牌 vs 桶 500 + ~30 回填 是强吻合，但样本 1.3–372ms
   回填不均匀，不能精确预测后续每个 mismatch 的位置。
4. **与验证报告 C5 的措辞冲突**：
   - 「无 error entry」无证据支撑，且被 `runner.py:538-542` 的覆盖逻辑证伪；
   - 「平台侧 wire 级静默丢整条 execute entry」不成立——没有丢条，是 error entry + harness 误分类；
   - 「丢 entry 发生在更低/共享层（worker batch 回复消费或其它路径）」无证据；`parseGuardedBatchReply`
     严格解析，且缺失量与准入拒绝数逐条对齐。
5. **与 D-18 的冲突**：`deviations.md:489` 称 F 臂两条腿的 22/25 次拒绝「恰好没有落进计时样本」——
   实际它们以 step error 落在计时样本里（20/22 行缺失），只是没变成顶层 429。若把 step-level `quota_exceeded`
   计入 void 条件，三条 B1 腿都应 VOID，而非仅第 33 腿。
6. **未验证**：本调查未执行任何 Go 测试或真实栈复现；方案 A 的 token 预置依赖包内可见的 `projectAdmission`
   （`admission.go:116`，同包可见），未来该结构重构需同步调整。
