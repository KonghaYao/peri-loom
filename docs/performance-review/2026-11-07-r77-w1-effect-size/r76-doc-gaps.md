# R76 证据树的两处文档缺口（只在 R77 目录补充，不改 R76 已入库证据）

本文件只记录事实与可复算命令；**R76 的证据树一个字节都没有改动**。
R76 的判决（`W1.insert` FAIL）与全部已入库文件保持原样。

## 缺口 ①：`invariants/audit-raw-manifest.txt` 只覆盖 15/47 腿

事实：

- `docs/performance-review/2026-11-06-r76-session-validation-local/invariants/audit-raw-manifest.txt`
  共 16 行：1 行表头 + **15 条**记录。
- 15 条覆盖的是 `legs/gate0/`（3 腿）与 `legs/ks/`（12 腿）。
- R76 的腿目录共 **47** 个：gate0 3 + ks 12 + main 24 + reg 8。
- 缺失的 **32** 条全部是 `legs/main/`（24）与 `legs/reg/`（8）下的 `.gz` 审计文件
  （`events.json.gz`）。这 32 条在 R76 入库时被 gzip 压缩，清单脚本只扫描了未压缩的
  `events.json`，所以没有列出。

复算命令：

```bash
cd docs/performance-review/2026-11-06-r76-session-validation-local
wc -l < invariants/audit-raw-manifest.txt          # 16
tail -n +2 invariants/audit-raw-manifest.txt | wc -l  # 15
find legs -maxdepth 2 -mindepth 2 -type d | wc -l # 47
find legs/main legs/reg -name '*.gz' | wc -l      # 32
```

47/47 的可信来源不是该清单，而是：

- `invariants/invariants.json` 与 `invariants/summary.txt` 的逐腿汇总（47 腿）；
- R76 的 `results.md` §4 表格（`47/47 chain_ok=true、head_matches_tail=true`、
  `session_seats=0`、`active_permits=0`、`launcher stop clean`、`fixture complete=true`、
  观测器全 0、平台/worker SHA 逐腿一致）；
- `scripts/verify_audit.py` 对 47 个审计目录的**独立复跑**：该脚本直接读取
  `events.json`、`events.json.gz` 与 `events.json.segment.*`，逐条重算 payload SHA-256
  与 `previous` 指针，并检查链头文件。它对 `.gz` 与未压缩文件一视同仁，因此 47/47
  的结论不受清单缺项影响。

R77 的处理：不补 R76 的清单、不改 R76 的任何文件。R77 自己的每条腿都会在腿目录内
直接保存 `audit-verify.json`（`chain_ok` / `head_matches_tail` / `records`），
不依赖跨腿汇总清单。

## 缺口 ②：`verdict.json.durability.clauses` 缺条款 f 的机器可读字段

事实：

- R76 `verdict.json` 的 `durability.clauses` 只有
  `a_journal_appends_per_action`、`b_audit_records_per_action`、
  `c_journal_syncs_per_action`、`d_audit_fsync_per_action`、
  `e_per_barrier_cost`、`g_records_per_barrier` **六个**键。
- 条款 **f（mechanism_check）** 只出现在两处：
  `criteria.json` 的 `durability_invariant.new_clause.f_mechanism_check`，以及
  `results.md` 的耐久条款表格行（`f | diff 机制核对 | … | PASS（仅 4 文件：object_store.rs、
  object_store/metrics.rs、ownership/provider.rs、ownership/tests.rs）`）。
- `verdict.json` 的顶层 `durability.all_pass` 为 `true`，但该字段的机器可读集合不含 f，
  因此「f 已核对且通过」无法从 `verdict.json` 单独复算。

复算命令：

```bash
cd docs/performance-review/2026-11-06-r76-session-validation-local
python3 - <<'PY'
import json
v = json.load(open("verdict.json"))
print(sorted(v["durability"]["clauses"]))   # 无 f_mechanism_check
PY
grep -n "f_mechanism_check" criteria.json
grep -n "| f |" results.md
```

R77 的处理：不改 R76 的 `verdict.json`。R77 在自己的 `criteria.json` 的
`reused_from_R76.durability_invariant` 里保留了 f 的完整文字，并在
`correctness_and_security.candidate_diff_mechanism_check` 里重复了可执行的
`git diff --stat 36d402e..a655fa8` 断言（4 个文件）。R77 的 Gate 0 证据目录也会独立
记录该 diff 的复算结果。
