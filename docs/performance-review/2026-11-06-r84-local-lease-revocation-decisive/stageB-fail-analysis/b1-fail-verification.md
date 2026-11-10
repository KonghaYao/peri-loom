# r84 阶段 B：规划报告五条关键论断的独立复核

- 角色：独立验证（verification），只读。未修改 worktree、`$D`、`$R83`、`LEDGER.jsonl`、`deviations.md`、`plan.txt`；未启停容器、未重跑腿、未占用 25xxx 端口。
- 现场：worktree `/private/tmp/r84-construction/wt`，HEAD `7171bc512ca3e529aeb3540d9c97a1ff68149ec2`（与任务书一致）；`git status` 只显示 35 条既有未跟踪腿目录。
- 冻结包：`$D` = `/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`。
- 临时脚本/模拟：仅写 `/private/tmp/r84-b1-fail-verify/`；所有 Python 均为 `PYTHONDONTWRITEBYTECODE=1 python3 -B`，worktree 内无 `__pycache__`/`*.pyc`。

VERDICT: PASS

---

## C1（合规重跑不存在）

**命题**：冻结文本只规定「原始数据移入 `legs/<leg>/void/`」，没有定义重跑目录/端口/LEDGER 行/提交形态；`plan.py` 只产 `rerun_index=0`，`legrun.py` 拒绝已存在的腿目录；因此只有原地手改并移动既有 LEDGER 行才可能让 checker 接受，而作业卡 §12 禁止改 `plan.txt`/`LEDGER`。

**结论：CONFIRMED**（两处细节须更正，见 Result）。

**Command run**
```bash
grep -n 'rerun' "$D/criteria.json"                       # 全文仅 1 处
nl -ba "$D/criteria.json" | sed -n '1966,1986p;2330,2342p'
nl -ba "$D/legs/scripts/plan.py" | sed -n '63,74p'
nl -ba "$D/legs/scripts/legrun.py" | sed -n '228,245p'
nl -ba "$D/stageB-fix/README.md" | sed -n '360,372p'
# 模拟 1：额外的 -rerun1 腿目录（legrun.py --rerun-index 1 的布局）
# 模拟 2：LEDGER 追加同 leg_id 的第二行（原地重跑若保留旧行）
cd /private/tmp/r84-b1-fail-verify && PYTHONDONTWRITEBYTECODE=1 python3 -B c1_rerun_sim.py
```

**Output observed**
```
$ grep -n 'rerun' "$D/criteria.json"
2338:        "effect": "该腿 void，按 retest_rule 重跑（新 rerun_index）；旧腿原样保留；两门同时损失该腿"
```
- `criteria.json:1968` `retest_rule`：只说「补跑必须同参数、同顺序、新栈新卷；作废腿的原始数据全部保留」，无目录/端口/LEDGER/提交形态。
- `criteria.json:1986` `void_procedure`：「把原始数据整体移入 `legs/<leg>/void/` 保留，然后在报告里列作废原因与重跑序号」；无重跑布局。
- `criteria.json:2338`（V12，X1S 专用）只说「新 rerun_index；旧腿原样保留」；`criteria.json` 全文没有第二处 `rerun`。
- `plan.py:72`：`"port": port, "rerun_index": 0`；`:81-90` 每次重生成覆盖 `plan.txt`。
- `legrun.py:236-237`：`if arguments.rerun_index: slug += "-rerun%d"`；`:243-244`：`if leg_dir.exists(): raise SystemExit(...)`。
- `stageB-fix/README.md:370-371`：「不要自行改 `legs/plan.txt`（`plan.py` 会覆盖）或 `LEDGER.jsonl`；重跑键是 `legrun.py --rerun-index 1` 同参数（BLK-6 未自动化）」。

模拟 1（额外 `b1-json-pipeline-c-r1-1-rerun1` 目录，60 条 timed）：
```
FAIL G2.8  leg count drift (got, expected): [('B1.batch-20|json-pipeline', (4, 16)), ...]
FAIL G2.9  campaign legs on disk = 36 != 84
PASS G2.10 36 legs carry exactly the frozen per-leg sample counts
FAIL G2.11 leg index sequence broken: ['B1.batch-20|json-pipeline r1 C: indices [1, 1]']
FAIL G2.12 20 (scenario, round, arm) cells disagree with the frozen plan (... 2 legs != 4 ...)
```
模拟 2（LEDGER 追加同 `leg_id` 的第二行，模拟原地重跑保留旧行）：
```
FAIL G6.8  LEDGER content anchors disagree: ['duplicate leg_id in ledger',
           'b1-json-pipeline-c-r1-1: raw_sha256 000... != measured a8f79b8a...']
FAIL G6.9  ledger start_utc is not strictly monotonic: ['b1-json-pipeline-c-r1-1
           (2026-11-09T05:23:33+00:00) <= b1-json-pipeline-f-r1-2 (2026-11-09T05:24:07+00:00)']
```
`check.py:1101-1112` `discover_legs` 只跳过 `_` 前缀和无 `leg.txt` 的目录，不识别 `rerun_index`；`check.py:2121-2130` 对重复 `leg_id` 直接 FAIL；`check.py:2161-2177` 要求 `start_utc` 严格单调。

**Result**：CONFIRMED。存在三条互相独立的阻断：(a) 额外 `-rerun1` 目录 → G2.8/G2.9/G2.11/G2.12 FAIL；(b) 原地重跑并保留旧 LEDGER 行 → G6.8 duplicate / raw_sha 不符，且新 `start_utc` 排在 34/35 之前会 G6.9 FAIL；(c) 要消除 (b) 必须替换/移动 LEDGER 行，即手改 `LEDGER.jsonl`，而 `stageB-fix/README.md:370-371` 明确禁止。**不存在「被冻结文本允许且不需手改 LEDGER」的重跑路径。**

**两处更正**：① `legrun.py` 拒绝已存在目录在 **243-244 行**（不是 240-241）；② `legrun.py` 实际实现了 `--rerun-index`（236-237 行、slug 后缀），所以「驱动完全未实现重跑」过强；准确说法是：**驱动实现的唯一重跑布局（`-rerunN` 目录）与 checker 的 G2 不相容**，而冻结文本没有定义任何别的布局。

---

## C2（B1 应判 FAIL 而非 VOID）

**命题**：三条 B1 腿各有 19 条 `outcome=mismatch` / `error_code=row_count_mismatch`；冻结 delta 兜底行把「`outcome != ok` 或 `error_code != ''`」判 fail，`check.py:1326-1355` 逐字实现；用冻结 checker 分类得到 `fail=19`，`phase_b` 判 FAIL。

**结论：CONFIRMED**（附一条整体标签的时序 nuance，见 Result）。

**Command run**
```bash
nl -ba "$D/r84-criteria-delta.md" | sed -n '326,338p'
nl -ba "$D/checks/check.py" | sed -n '1326,1384p;1677,1702p'
cd /private/tmp/r84-b1-fail-verify && PYTHONDONTWRITEBYTECODE=1 python3 -B c2_c4_call_checker.py
```
（该脚本 `sys.path.insert(0, "$D/checks")` + `import check`，调用 `Sources`、`discover_legs`、`classify_leg`、`_void_and_fail`、`_round_verdict_flags`、`phase_b`、`evaluate_campaign`、`g5_safety`，不写 worktree。）

**Output observed**
- `r84-criteria-delta.md:335` 原文：
```
| 其余（非 200、`outcome != "ok"`、或 `error_code != ""`） | **fail**（`fail_conditions[0]`） |
```
- `check.py:1326-1355` `classify_record`：`status==200` 且 `err` 非空且不是 `ok` → 含 quota/rate_limit/session_moved 则 void，否则 **fail**；`status==429/409` → void；其余 → fail。`check.py:1357-1359` `classify_leg` 对每条 raw 记录计数。
- 实际调用输出：
```
b1-json-pipeline-c-r1-1 rerun_index=0 timed=60 classify={'good': 40, 'void': 1, 'fail': 19}
b1-json-pipeline-f-r1-1 rerun_index=0 timed=60 classify={'good': 41, 'void': 0, 'fail': 19}
b1-json-pipeline-f-r1-2 rerun_index=0 timed=60 classify={'good': 41, 'void': 0, 'fail': 19}
_void_and_fail fails=['b1-json-pipeline-c-r1-1:19', 'b1-json-pipeline-f-r1-1:19', 'b1-json-pipeline-f-r1-2:19']
                 voids=['b1-json-pipeline-c-r1-1:1'] max_rerun=0
_round_verdict_flags={"complete_valid_set": false,
  "fail_records": ["b1-json-pipeline-c-r1-1:19", "b1-json-pipeline-f-r1-1:19", "b1-json-pipeline-f-r1-2:19"],
  "rerun_pending": true, "slot_exhausted": false}
phase_b(non_inferiority_latency, r1)=FAIL evidence="B1 fail-class record: ['b1-json-pipeline-c-r1-1:19', 'b1-json-pipeline-f-r1-1:19']"
evaluate_campaign: gate non_inferiority_latency FAIL
line: non_inferiority_latency r1: ... B1.batch-20 ... p50=1.1613 ... -> FAIL
```
- raw 逐条计数（60 条 timed/腿）：
```
c-r1-1: outcome {ok:40, mismatch:19, http_error:1}; error_code {'':40, row_count_mismatch:19, quota_exceeded:1}
f-r1-1: outcome {ok:41, mismatch:19};               error_code {'':41, row_count_mismatch:19}
f-r1-2: outcome {ok:41, mismatch:19};               error_code {'':41, row_count_mismatch:19}
```

**Result**：CONFIRMED。冻结 checker 对三条腿的分类恰为 `fail=19/19/19`、`void=0/0/1`（第 33 腿的 429 记 void）；`phase_b(..., r1)` 在第一步 `fail_records` 即返回 **FAIL**，不会走到 `slot_exhausted`/`rerun_pending`。**只重跑第 33 腿不能把 B1 门变为可通过**：34/35 各有 19 条 fail-class 记录，`retest_rule`（`criteria.json:1968`）明确 fail 不可重跑；即使第 33 腿完美重跑，38 条 fail 仍在。并且 B1 冻结计划是 16 条腿（4/臂/轮 × 2 轮 × 2 臂，`criteria.json:1762-1764`），当前只有第 1 轮的 3 条，第 2 轮完全缺失——即使 34/35 无 fail，`phase_b` 的 r2 也会因 leg set 缺失判 `NOT_PROVEN(NP-INSTRUMENT)`。

**Nuance（不推翻命题）**：`evaluate_campaign` 当前的整体 `perf_label` 是 `NOT_PROVEN(NP-NOT-RUN)`，因为 `legs/perf-results.json` 不存在（campaign 未 closing），而 `phase_d`（`check.py:1757-1759`）在检查 gate FAIL 之前先判 `not_run`。**门级 `non_inferiority_latency` 是 FAIL**；`gate_mapping`（最终标签）在 `check.py:3472-3479` 第 (1) 步仍会把该 FAIL / G5 FAIL 折成整轮 FAIL。规划报告说的「B1 门 FAIL」在门级成立，但不能把 `evaluate_campaign` 的整体 `perf_label` 当作 FAIL——它当前是 NP-NOT-RUN。

---

## C3（B1 参数与配额结构性冲突）

**命题**：B1 从 R83 的 2 腿 × 20 样本上调为 4 腿/臂/轮 × 60 样本；60 × ≈22 次准入 ≈ 1,320 次请求，远超 `requests_per_second=500`；实测第 33 腿 admitted 1,341 / 1.47s ≈ 912/s，异常从第 25 个样本起；R83 的 20 样本 506 次请求恰在 500+refill 边缘、0 拒绝。

**结论：CONFIRMED（边界型；速率数字须扣除 payload probe 的 66 次准入，见 Result）。**

**Command run**
```bash
nl -ba "$D/criteria.json" | sed -n '686,694p;1513,1533p;1758,1772p'
nl -ba "$D/thresholds.json" | sed -n '513,534p'
nl -ba "$D/protocol.md" | sed -n '120,155p'
nl -ba "$D/legs/scripts/legrun.py" | sed -n '353,375p;469,473p'
nl -ba "prototypes/v1/platform/admission.go" | sed -n '149,155p;215,236p'
nl -ba "scripts/perf-reliability/issue28/runner.py" | sed -n '141,164p'
nl -ba "scripts/perf-reliability/issue28/contract.py" | sed -n '143,153p'
# meta.json 逐腿 admitted/rejected/timed_seconds
```

**Output observed**
- `criteria.json:1519`：`"timed_samples_per_leg": 60`；`criteria.json:1762-1764`：`gate_sample_set = 4 × 60 = 240`、`timed_samples_per_leg: 60`、`legs_per_arm_per_round: 4`；`criteria.json:1695`：「B1 由 2 腿 × 20 上调到 4 腿 × 60」。
- `criteria.json:691`：`"requests_per_second": 500`；`:687`：`"mode": "平台默认值，不放宽"`。
- `thresholds.json:513-534` `b1_expanded_leg_order`：round1/round2 各 8 项（C,F,F,C,C,F,F,C / F,C,C,F,F,C,C,F）→ 4/臂/轮；`plan.txt` 共 16 条 B1 腿（端口 25032-25047）。
- `admission.go:154`：初始 `tokens = float64(quota.RequestsPerSecond)`（=500）；`:216-229`：`elapsed` 秒 × `generalRate`（=500）累加，`state.tokens = min(accrued+elapsed*rate, max(accrued, rate))` → 稳态 500/s、突发 500。
- `protocol.md:142` 只规定「腿之间至少间隔 2 s」；`protocol.md:120-128` 的 harness 命令无样本间隔；`runner.py:141-163` 的 `_run_standard` 是 `for sample_index in range(1, count+1)`，无 sleep；`contract.py:143-153` B1 `batch_size=20`、`expected_rows=20`，`runner.py:629-647` 生成 20 条 execute + 1 条 close。
- 三条腿的 metrics 差分与复算：
```
leg 33 (c-r1-1): timed=1.47s samples=60 admitted=1341 rejected=24  → 912.2/s; 22.35/sample
                  rejection_reasons_total delta={rate_limit:24}; actions={open:63, statement:1240, close:62}
leg 34 (f-r1-1): timed=1.52s samples=60 admitted=1364 rejected=22  → 897.4/s; 22.73/sample
                  rejection_reasons_total delta={rate_limit:22}
leg 35 (f-r1-2): timed=1.51s samples=60 admitted=1361 rejected=25  → 901.3/s; 22.68/sample
                  rejection_reasons_total delta={rate_limit:25}
```
- 首异常样本与桶耗尽点吻合：三条腿的**第 1 条异常样本均为 sample_index 25**。前 24 个样本的累计耗时 59.7 / 63.4 / 63.7 ms，桶容量 ≈ 500 + 0.06×500 = 530，消耗 ≈ 24×22 = 528 → 第 25 个样本耗尽。
- 60 样本所需准入（timed-only）≈ 1341 − 66（payload probe 3×22）= 1275；1.47s 内桶容量 ≈ 500 + 735 = 1235 → **缺口 ≈40 次（约 3%）**；用粗算 60 × 22 = 1320 则缺口 ≈85 次（约 6.4%）。按 `(N−500)/500` 反解，timed-only 1275 的最小窗口 ≈1.55s，粗算 1320 的最小窗口 ≈1.64s；实测 1.47-1.52s 低于该下界。
- R83 对照：`$R83/criteria.json:1505` `timed_samples_per_leg: 20`，scenario 的 `legs_order_round1` 4 项（2/臂/轮），8 条 B1 腿；8 条腿的 meta 全部 `admitted=506, rejected=0, timed=0.05-0.06s`。506 = 20×22 + 66（probe），正好落在 500 桶 + ~30 refill 内。

**Result**：CONFIRMED（边界型，不是数量级越界）。B1 的 60 样本、每样本约 22 次准入与 500 rps 的令牌桶在**没有任何样本间隔**的冻结流程下结构性冲突：按 `(N−500)/500` 反解，60 样本至少需要 ≈1.55-1.64s 的计时窗口（500 初始突发 + 其余靠 refill），实测 timed 窗口只有 1.47-1.52s；第 25 个样本的首异常与 24×22≈528 的桶耗尽点精确吻合。R83 的 20 样本 506 次准入恰好是「桶 + 少量 refill」的边缘且 0 拒绝，说明 60 样本的上调越过了同一阈值。**在该实测窗口下，60 样本无法跑满而不触发 429**；但缺口只有约 3-7%，不是「远超」——若栈再慢约 8%，同样的 60 样本可以不触发 429。要稳定跑满，仍需 ≥44ms/样本的稳态 pacing（改变测量程序）或提高 rps（改变「不放宽」语义）。

**更正**：① `admitted/timed_seconds` 的 912/s 把 payload probe 的 66 次准入算进了计时窗口；timed-only 约 1275/1.47 ≈ 867/s，仍为 refill 的 1.7 倍。② 「远超令牌桶容量」是过强的表述：按窗口总容量 500+500T 计算，1320 次相对 1.47s 的 1235 只超出约 7%；真正「远超」的是**瞬时速率**（912/s vs 500/s），不是窗口总量。结论（该窗口下必然触发 429）成立，但应按「边界型缺口」记录。

---

## C4（G5.7 是 checker 实现缺陷）

**命题**：G5.7 要求同一 scenario 的 raw `response_bytes` 恒定；真实 F1 json（309-325）与 L1（15,624-15,638）随 `query_duration_ms` 文本长度变化；直接调用 `g5_safety` 得 G5.7 FAIL；G5 FAIL 在 `gate_mapping` 第 (1) 步导致整轮 FAIL；该要求不在 criteria/`checks/README.md`，R83 checker 也没有 → 实现新增约束。

**结论：CONFIRMED**。

**Command run**
```bash
nl -ba "$D/checks/check.py" | sed -n '1939,1957p;3472,3479p'
nl -ba "$D/r84-criteria-delta.md" | sed -n '1303p;321p'
grep -c 'response_bytes' "$D/criteria.json"                      # 0
grep -c 'G5\.7' "$D/checks/README.md"; grep -c 'response_bytes' "$D/checks/README.md"   # 0; 0
grep -c 'G5\.7' "$R83/checks/check.py"; grep -c 'response_bytes' "$R83/checks/check.py" # 0; 0
grep -c 'response_bytes' "$R83/criteria.json"                   # 0
cd /private/tmp/r84-b1-fail-verify && PYTHONDONTWRITEBYTECODE=1 python3 -B c2_c4_call_checker.py
cd /private/tmp/r84-construction/wt && git log --oneline -S 'G5.7' -- docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/checks/check.py
```

**Output observed**
- `git log -S 'G5.7'`：`5682ff52 feat(r84)：新增 performance-only checker（G1–G7 + A 系列 + legacy R83 回归钉）`（G5.7 由 r84 checker 初始提交引入，不是 R83 继承）。
- `check.py:1939-1956`：
```python
# wire bytes / rows: every leg of a scenario must agree, and byte_identity must be consistent
lens = sorted({r.get("response_bytes") for r in leg.raw if r.get("response_bytes") is not None})
by_key.setdefault(leg.key, set()).update(lens)
disagree = {k: sorted(v) for k, v in by_key.items() if len(v) > 1}
...
out.append(bad("G5.7", "wire bytes not constant per scenario: ...") if disagree or bogus else ...)
```
  **比较的是未掩码的 `response_bytes`**（`leg.raw` 的原始字段），没有 `query_duration_ms` 掩码。
- 实际调用 `g5_safety(src, 35 legs)`：
```
PASS G5.1 ... PASS G5.6
FAIL G5.7  wire bytes not constant per scenario: [('B1.batch-20|json-pipeline', [211, 4620, ...]),
            ('F1.select-1|json-pipeline', [309, 310, 311, 312, 324, 325]), ...]
response_bytes[B1.batch-20|json-pipeline] distinct=112 range=211..5085
response_bytes[F1.select-1|json-pipeline] distinct=6 range=309..325
response_bytes[F1.select-1|protobuf-pipeline] distinct=1 range=40..40
response_bytes[L1.list-20|json-pipeline] distinct=5 range=15624..15638
```
- `gate_mapping` 实际调用（`check.py:3472-3479` 第 (1) 步）：
```
gate_mapping(perf FAIL, real G5 items)            -> ('FAIL', [], ['G5 safety invariant broken (-> FAIL): G5.7'])
gate_mapping(NP-NOT-RUN, real G5 items)           -> ('FAIL', [], ['G5 safety invariant broken (-> FAIL): G5.7'])
gate_mapping(NP-NOT-RUN, G5.7 removed)            -> ('NOT_PROVEN', ['NP-NOT-RUN'], [])
```
- 字节与 `query_duration_ms` 文本长度的逐组对应（F1/L1 的 row 数恒定）：
```
F1 json: bytes 309→len(query_ms)=5, 310→6, 311→7, 312→8, 324→20, 325→21
L1 json: bytes 15624→5, 15625→6, 15626→7, 15627→8, 15638→19
```
  即 `response_bytes = 固定基线 + len(str(query_duration_ms))`；F1 的 312→324 正好 +12 字节对应 +12 字符，L1 的 15627→15638 正好 +11 字节对应 +11 字符。
- 检索计数：`criteria.json` 的 `response_bytes` = **0**；`checks/README.md` 的 `G5.7` = **0**、`response_bytes` = **0**；`r84-criteria-delta.md` 只在 `:321` 的 raw 字段清单里出现 `response_bytes`（不是恒定要求）；`delta:1303` 的 G5 定义只列审计链、seats/permits、launcher_stop、5xx/unknown/503/audit_unavailable、观测器开关、sha256 起止，**没有 wire bytes**。
- `$R83/checks/check.py` 的 `G5.7` = **0**、`response_bytes` = **0**；`$R83/criteria.json` 的 `response_bytes` = **0**。

**Result**：CONFIRMED。G5.7 是 r84 checker 在初始化提交 `5682ff52` 引入的实现新增约束（`git log -S 'G5.7'` 只命中该提交），不是冻结判据的忠实实现：它 (a) 比较未掩码的 `response_bytes`，(b) 要求跨腿恒定而非与参考值掩码后比较，(c) 把违反映射为 G5 **FAIL**（不可重跑）而不是 `void_conditions[4]` 的 void。真实 F1/L1 的字节差异精确等于 `query_duration_ms` 的文本长度差，所以任何真实 campaign 都会 G5.7 FAIL；G5 FAIL 在 `gate_mapping` 第 (1) 步直接把整轮判 FAIL（已实测）。必须在下一版冻结中改为「掩码 `query_duration_ms` 后逐字节比较」或删除，并同步 `checks/README.md`。

---

## C5（HTTP 200 但少 1–2 个 execute entry、无 error entry）

**命题**：B1 的 mismatch 样本可能是平台静默丢 step，也可能是 harness 期望/解析问题，需先定性。

**结论：CONFIRMED（现象存在；定性为平台侧 wire 级丢 entry，内部具体路径未定位）**。

**Command run**
```bash
# raw 逐样本：request_bytes/response_bytes/rows/status/outcome 分布
cd /private/tmp/r84-b1-fail-verify && PYTHONDONTWRITEBYTECODE=1 python3 -B c5_b1_summary.py
nl -ba "scripts/perf-reliability/issue28/runner.py" | sed -n '498,557p'
nl -ba "scripts/perf-reliability/issue28/hrana.py" | sed -n '269,302p'
nl -ba "scripts/perf-reliability/issue28/contract.py" | sed -n '143,153p'
# 构造 20/19 条 execute 的请求体，核对 request_bytes
cd /private/tmp/r84-b1-fail-verify && PYTHONDONTWRITEBYTECODE=1 python3 -B c5_request_bytes.py
```

**Output observed**
- `runner.py:538-542`：B1 的 `outcome=mismatch` / `error_code=row_count_mismatch` 是 **harness 派生**，条件是 `rows != spec.expected_rows`；`rows` 来自 `sum(item.rows for item in executes)`，`executes` 只统计 `item.ok and item.response_type=="execute"`；`failures` 非空时 outcome 会是 `error`，不是 mismatch。`contract.py:151` `expected_rows=20`。
- `hrana.py:269-302` `parse_pipeline_json`：`json.loads(body)` 后对 `document["results"]` 逐条 append，**没有丢弃条目的逻辑**；解析失败会抛 `HranaError` 并被 runner 记为 `decode_error`，不会变成 mismatch。
- 三条腿的 mismatch 样本全部 HTTP 200、`rows=19`（17/18/16 条）或 `rows=18`（2/1/3 条）、`detail='expected 20 rows, got 19/18'`、无 `error` entry；`status=429` 的样本（leg 33 sample 35）是独立的一条 `outcome=http_error`，**429 与 mismatch 不在同一样本**。
- `request_bytes` 在 ok 与 mismatch 样本中**恒为 1413**；用 harness 的同一编码构造 20 条 execute + close = **1413** 字节，19 条 = **1344** 字节 → mismatch 样本的请求仍是 20 条 execute。
- 响应字节按行数分层，且差值与「整条 execute entry」一致：20 行 4938-5085、19 行 **4771-4874**、18 行 **4620-4656**；同腿 payload probe（计时窗外，3 条 pipeline）也出现同一形态：
```
leg 33 payload_probe: bytes=[4786, 4797, 4958], statuses=[200], consistent=false
leg 34 payload_probe: bytes=[4822, 4831, 4986], statuses=[200], consistent=false
leg 35 payload_probe: bytes=[4656, 4808, 5000], statuses=[200], consistent=false
```
  probe 的 mask 已排除 `query_duration_ms`/`baton`/`last_insert_rowid`，masked sha256 仍各不相同；4786/4797 相对 4958 的差为 161/172 字节，与「整条 execute entry（约 150-190 字节）」一致，远大于一个 null/error entry 的 ~50-80 字节。
- 三条腿的 mismatch 缺失行数 vs 平台拒绝数：leg 33 缺 17×1+2×2=21 / 拒绝 24；leg 34 缺 18×1+1×2=20 / 拒绝 22；leg 35 缺 16×1+3×2=22 / 拒绝 25 —— 近似相等，且首异常都在第 25 个样本（桶耗尽点）。

**Result**：CONFIRMED。**定性：平台侧在 wire 上静默丢 execute entry（HTTP 200、有效 JSON、无 error entry），不是 harness 期望不符，也不是 harness 解析问题**——请求确为 20 条 execute（1413 字节精确匹配），解析器逐条 append 且解析失败会记 `decode_error`，而响应体比 20 条短约 150-190 字节/条且 no error entry；payload probe 在计时窗外独立复现同一形态。**内部具体代码路径未定位**：静态阅读 `hrana_http.go:337-613` 的 pipeline 循环显示每条 execute 都会 append 一个 entry（error 或 ok），`assembleHranaResponse`（`hrana_encoded_execute.go:717-745`）也写全部 entry；因此丢 entry 发生在本次未定位的更低/共享层（worker batch 回复消费或其它路径），这一点是推断而非实跑证明。

**与历史 L1 夹具项的区别**：本轮 32 条 F1/L1 腿的 timed 记录全部 `200/ok`（每腿 125 条），L1 的 `rows` 恒为 40；B1 的 mismatch 是动态的（第 25 个样本起）、与配额拒绝数近似相等、且 payload probe 复现。**B1 不是 L1 的 `list_threads=100` vs `LIMIT 40` 夹具项同类**。

---

## B1 三条腿取证表

| leg_id | 端口 | 开始–结束 UTC | 请求总数（timed raw） | HTTP 200 | 429 | rate_limit 拒绝（平台计数） | outcome 分布 | error_code 分布 | 首个异常样本 | raw_sha256 vs LEDGER |
|---|---:|---|---:|---:|---:|---:|---|---|---:|---|
| `b1-json-pipeline-c-r1-1` | 25032 | 05:23:33–05:23:49 | 60（+1 warmup+3 probe=64 HTTP） | 59 | 1 | 24 | ok 40 / mismatch 19 / http_error 1 | `''` 40 / `row_count_mismatch` 19 / `quota_exceeded` 1 | 25 | MATCH (`a8f79b8a…`) |
| `b1-json-pipeline-f-r1-1` | 25033 | 05:23:51–05:24:05 | 60（+1+3=64） | 60 | 0 | 22 | ok 41 / mismatch 19 | `''` 41 / `row_count_mismatch` 19 | 25 | MATCH (`64ffec87…`) |
| `b1-json-pipeline-f-r1-2` | 25034 | 05:24:07–05:24:23 | 60（+1+3=64） | 60 | 0 | 25 | ok 41 / mismatch 19 | `''` 41 / `row_count_mismatch` 19 | 25 | MATCH (`1055200c…`) |

说明：
- `429` 是 timed raw 中 `status=429` 的样本数；`rate_limit 拒绝` 是 `meta.metrics_before/after` 的 `rejection_reasons_total.rate_limit` 差分（覆盖 timed 窗口 + 其后的 payload probe；warmup 在 `metrics_before` 之前，不计入），两者口径不同。
- `request_bytes` 三条腿的 timed 样本恒为 1413（20 execute + close）；`payload_probe` 的 3 条 pipeline 在计时窗外，`consistent=false`（三条腿均是）。
- **前 32 条 F1/L1 腿**：32/32 腿、每腿 125 条 timed、全部 `status=200`、`outcome=ok`、`error_code=''`；无任何 mismatch/429/5xx。B1 的异常是场景专属。

---

## 额外发现（与本轮判决相关）

1. **criteria 的 B1 腿数存在两套表述**：`criteria.json:1521-1532` 的 `legs_order_round1/2` 仍是 4 项（2/臂/轮），而 `rule_b1:1764` 要求 4/臂/轮；实际展开在 `thresholds.json:513-534` 的 `b1_expanded_leg_order`（8 项/轮），`plan.py:43` 使用它，`plan.txt` 因此有 16 条 B1 腿。结论不受影响，但只读 criteria 的读者会误算腿数，建议在下一版把 scenario 块改成展开后的顺序或加显式指针。
2. **legrun 的 429 同时落入 void 和 fail**：`legrun.py:532-538` 把 429/quota 记 void，但 `:539-542` 的 `outcome=="http_error"` 又记 `5xx_or_unknown_or_transport` fail；leg 33 的 `meta.fail_reasons=['5xx_or_unknown_or_transport']` 就是这样来的。由于 void 优先（`:627-630`），`meta.status=VOID`；checker 的 `classify_record` 对 429 只判 void，未被污染。这是驱动层的分类噪声，不是判据问题。
3. **`evaluate_campaign` 的整体标签时序**：`perf-results.json` 不存在时 `phase_d` 先返回 `NOT_PROVEN(NP-NOT-RUN)`（`check.py:1757-1758`），门级 FAIL 只在 `perf-results.json` 存在后才进入整体标签；但 `gate_mapping` 的 G5.7 FAIL 不受此影响（实测直接返回 FAIL）。报告里区分「门级 FAIL」与「整体 NP-NOT-RUN」。
4. **G5.7 的字节差精确等于浮点文本长度**：F1 的 309→325 对应 `query_ms` 文本 5→21 字符；L1 的 15624→15638 对应 5→19 字符。这比「位数」更精确：`encoding/json` 会把 `0.006167000000000001` 这类浮点原样写出，长度随值变化。
5. **B1 门还有第二个失败项**：实际 `evaluate_campaign` 输出 `B1 ... p50=1.1613 ... -> FAIL`（B1-F2 p50 比 >1.10）。但这是仅 1 条 C 腿 vs 2 条 F 腿、且包含 mismatch 样本的非完整集合，不作为独立判据；主判据仍是 `fail_records`。
6. **R83 的 506 = 20×22 + 66**：R83 的 `admitted=506` 精确等于 20 样本 ×22 准入 + 3 条 probe ×22；这反证 r84 的每样本 22 次准入模型，以及 60 样本必然越界。

---

## 未验证项与残余风险

1. **C5 的内部代码路径未定位**：只证明了「wire 上少整条 execute entry、无 error entry、请求确为 20 条」。静态阅读 JSON pipeline 循环未找到丢 entry 的分支；需要低配额单条 20-execute pipeline 的可控复现（本次禁止起容器/重跑腿，未做）。这是推断层，不是实跑证明。
2. **C4 的「掩码后恒定」是推断**：raw 不保存响应体，无法直接对 body 做 `query_duration_ms` 掩码后比较；结论基于 `response_bytes = 基线 + len(query_ms 文本)` 的精确逐组对应（F1/L1 的 row 数恒定）。这是强证据，但不是掩码后逐字节 diff。
3. **C3 的 22 次/样本是实测均值**：timed 窗口内没有独立的 per-sample 准入计数；1341/1364/1361 的差分包含 66 次 probe 准入。即使用更保守的 21 次/样本，60 样本 × 21 = 1260 仍超过 1.5s 窗口的 500+750=1250，结论不变。
4. **未跑任何容器/腿**：本报告所有结论来自冻结代码、现有 raw/meta 与 check.py 的实际调用；没有复现 429、没有重跑 B1、没有验证修复后的行为。
5. **R83 对照的完整性**：R83 的 gate 结构与 r84 不同（C 系列检查），「R83 没有 G5.7」由 `G5.7`/`response_bytes` 字符串计数为 0 得出，不是对 R83 全部 G5 语义的逐行比对。
6. **C2 的整体标签**：`evaluate_campaign` 当前返回 `NOT_PROVEN(NP-NOT-RUN)`（缺 `perf-results.json`）；若在未修 G5.7 的情况下 closing，最终 `gate_mapping` 会因 G5.7 判 FAIL。两个 FAIL 来源不同，不能混写。

---

## 关键文件与行号索引

- `$D/criteria.json`
  - `:1968` `retest_rule`；`:1970-1979` `void_conditions`（`:1972` = 429/quota）；`:1986` `void_procedure`；`:1975` = 掩码 `query_duration_ms` 的响应字节 void。
  - `:2330-2340` `void_conditions_v84` V12；`:2338` 唯一 `rerun_index` 提法。
  - `:1513-1532` B1 scenario（`:1519` 60 样本；`:1521-1532` 4 项交错模式）。
  - `:1758-1771` `rule_b1`（`:1762` 4×60=240；`:1763` 60；`:1764` 4/臂/轮）。
  - `:686-694` quotas（`:691` rps=500；`:687` 不放宽）。
- `$D/thresholds.json:513-534` `b1_expanded_leg_order`（8 项/轮）。
- `$D/legs/scripts/plan.py:30-34`（expanded 选择）、`:43`、`:63-74`（`:72` rerun_index=0）、`:81-90`（覆盖 plan.txt）。
- `$D/legs/scripts/legrun.py:236-237`（`-rerunN` slug）、`:243-244`（拒绝已存在目录）、`:353-375`（warmup）、`:469-473`（Runner 无 pacing）、`:532-550`（void/fail 分类，仅 L1 查 row mismatch）、`:624-632`（void 优先于 fail）、`:615-620`（raw_sha256）。
- `$D/legs/scripts/r84_campaign.py:77-80`（slug）、`:134-156`（append_ledger 只追加）、`:293-300`（不检查 returncode/meta.status）。
- `$D/checks/check.py:1101-1112`（discover_legs）、`:1326-1359`（classify_record/classify_leg）、`:1362-1384`（_void_and_fail/_round_verdict_flags）、`:1677-1702`（phase_b）、`:1754-1768`（phase_d）、`:1857-1957`（g5_safety；G5.7 在 `:1939-1956`）、`:2110-2177`（G6.8/G6.9）、`:2649-2754`（G2.8-G2.12）、`:3434-3479`（gate_mapping，第 (1) 步 `:3472-3479`）。
- `$D/r84-criteria-delta.md:321`（raw 字段清单含 response_bytes）、`:335`（fail 兜底行）、`:1303`（G5 定义，无 wire bytes）。
- `$D/stageB-fix/README.md:370-371`（§12 第 4 条：禁止改 plan/LEDGER）。
- `$D/protocol.md:142`（仅腿间隔 2s）、`:148-155`（B1 16 腿/60 样本）、`:279`（void[4] 掩码）、`:292-295`（重跑规则）。
- `prototypes/v1/platform/admission.go:149-155`（初始 tokens=500）、`:215-236`（refill/cap）。
- `scripts/perf-reliability/issue28/runner.py:141-164`（无样本间隔）、`:498-557`（mismatch 来源）、`:629-647`（20 execute + close）。
- `scripts/perf-reliability/issue28/hrana.py:269-302`（JSON pipeline 解析，不丢条目）。
- `scripts/perf-reliability/issue28/contract.py:143-153`（B1 batch_size/expected_rows=20）。
- 证据样本：`$D/legs/b1-json-pipeline-{c-r1-1,f-r1-1,f-r1-2}/{raw.jsonl,meta.json,summary.json}`；LEDGER 三行见 `$D/legs/LEDGER.jsonl` 末尾。

VERDICT: PASS
