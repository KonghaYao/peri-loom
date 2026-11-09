# r84 判据 v7 修订 —— 独立验证报告

- 验证对象：worktree `/private/tmp/r84-construction/wt`，分支 `round/r84-construction`，HEAD `c3d5ebdc`
- 冻结目录（下文 `$D`）：`/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/`
- 主仓库 `/Users/kk/code/peri-loom` HEAD = `e5607b14`（未改动；本轮唯一写入主仓库的文件是 `.peri/plans/` 下的本报告）
- scratch：`/private/tmp/r84-v7-verify-kk1/`
- 只读保证：所有需要篡改的测试都在 `$D` 的**副本**上运行；`$D` 与 worktree 全程 `git status --porcelain` 为空、无 `__pycache__`/`*.pyc`，运行前后 7 个核心文件 sha256 完全一致（见 A⑧/A⑨）。

## 结论摘要

**OVERALL: FAIL**（唯一阻断项在 A①–A⑨、B1–B10 之外，见「阻断项 B-1」）

- 九条验收 **全部 PASS**；B1–B10 全部有结论，其中 B3、B10 有文档级不精确（不阻断）。
- v7 三项改动本身（`rule_8 [CF]→[ACF]`、G 门 NOT_PROVEN 收紧、身份重钉 + G1.2b 血缘 + git 版合成 campaign）**逐项独立复现成立**。
- **阻断项 B-1**：checker 的 campaign 判决只折叠 G1/G2/G6，**不折叠 G3/G5**。实测：一条腿出现 HTTP 502（`fail_conditions[0]` 明文要求 FAIL）、或审计链断裂（`fail_conditions[1]`）、或 seats 泄漏、或声明值与重算不符（delta §10 G3 要求该门 `NP-EFFICACY`），checker 仍打印 `VERDICT: PASS` + `MERGE_ALLOWED: true`。该缺陷在 v6 中同样存在（非本轮引入），但本轮 P3 的标题与 v7-changelog §3.1 引用的映射表覆盖 G3/G5，实现却只做了 G1/G2/G6，且本轮文档未披露这一残留。

---

## A. 九条验收

### A① `[CF]` 归零与 `rule_8` 单一定义 —— PASS

**Command run:**

```bash
D=/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
for f in criteria.json r84-criteria-delta.md FREEZE.md; do
  grep -o -F 'arm=(?P<arm>[CF])'  "$D/$f" | wc -l
  grep -o -F 'arm=(?P<arm>[ACF])' "$D/$f" | wc -l
done
grep -o 'rule_8_commit_message' "$D/criteria.json" | wc -l
grep -o 'arm=(?P<arm>'          "$D/criteria.json" | wc -l
```

**Output observed:**

```
criteria.json : 0        # arm=(?P<arm>[CF])
r84-criteria-delta.md : 0
FREEZE.md : 0
criteria.json : 1        # arm=(?P<arm>[ACF])
r84-criteria-delta.md : 3
FREEZE.md : 1
rule_8_commit_message 在 criteria.json 中 = 1
arm=(?P<arm> 在 criteria.json 中 = 1
```

历史证据目录仍含旧字面（预期）：`verify-checker/checker-audit.md` = 1，`verify-checker2/checker-audit-2.md` = 1；两目录的 `MANIFEST.sha256` 校验全 OK 且 `git diff 8e660d8a..c3d5ebdc` 不含它们（见 A⑧）。

正则其余部分逐字未动，证据是 v6/v7 现场提取的完整字符串（长度 290 → 291，只多一个 `A`）：

```
v6: 每腿：^r84-leg: leg_id=(?P<leg>[a-z0-9-]+) scenario=(?P<sc>[A-Za-z0-9._-]+) arm=(?P<arm>[CF]) round=(?P<r>[12]) index=(?P<i>[1-4]) criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40})$；收尾：^r84-campaign: criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40}) legs=(?P<n>[0-9]+)$
v7: 每腿：^r84-leg: leg_id=(?P<leg>[a-z0-9-]+) scenario=(?P<sc>[A-Za-z0-9._-]+) arm=(?P<arm>[ACF]) round=(?P<r>[12]) index=(?P<i>[1-4]) criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40})$；收尾：^r84-campaign: criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40}) legs=(?P<n>[0-9]+)$
```

`leg_id`、`scenario`、`round`、`index=[1-4]`、`criteria_sha16`、`freeze`、`legs=...` 与两个锚点逐字相同。

**Result: PASS**

### A② 可复现生成 —— PASS

**Command run**（先读脚本 Usage：`--base/--delta/--out`）：

```bash
BASE=/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json
PYTHONDONTWRITEBYTECODE=1 python3 -B $D/make_r84_criteria.py --base $BASE --delta $D/r84-criteria-delta.md --out $SCR/gen1.json
PYTHONDONTWRITEBYTECODE=1 python3 -B $D/make_r84_criteria.py --base $BASE --delta $D/r84-criteria-delta.md --out $SCR/gen2.json
shasum -a 256 $SCR/gen1.json $SCR/gen2.json $D/criteria.json
```

**Output observed:**

```
base_sha256      9e88918e137409861d82f34b76c44ce69abea7cec37741b813ff080fb5806af3
delta_sha256     2f7098273bebd821a62dcb22f165a0a2780789b7ea35e35fc69cbb95160bf66b
json_blocks      6 (plan = block 5)
ops              26 {'replace': 13, 'add': 13}
merged_sha256    a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56
merged_lines     6841
merged_bytes     397692
leaf_diff        changed=23 added=388 deleted=6

a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56  gen1.json
a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56  gen2.json
a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56  $D/criteria.json
```

两次独立生成逐字节相同，且等于冻结件的实际 sha256；同时证明 v7 delta 是合并树的权威来源（26 op 重放一致）。

**Result: PASS**

### A③ 80+ 腿合成 campaign（含 8 条 A 腿）—— PASS

**Command run:**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B $D/checks/fixtures/make_campaign_git.py $SCR/camp1
# 生成：84 leg 目录 + 84 行 LEDGER + 86 个 commit（1 freeze + 84 leg + 1 campaign）
PYTHONDONTWRITEBYTECODE=1 python3 -B $D/checks/check.py \
    --legs $SCR/camp1/legs --criteria $D/criteria.json \
    --r83-root /private/tmp/r83-construction/wt
```

**Output observed（节选）:**

```
EXIT=0
71:PASS  G2.12  every (scenario, round, arm) cell carries exactly the frozen leg count (B1 = 4/arm/round from rule_b1; X1S = 4; total 84)
89:PASS  G6.10  84 legs: ledger commit committer time inside [end_utc, next start_utc)
90:PASS  G6.11  84 leg commits and the campaign commit match the frozen rule_8 grammar and agree with meta.json
101:GATES: concurrency_x1=PASS non_inferiority_h1=PASS non_inferiority_latency=PASS
         retention=PASS soak=PASS write_w1=PASS
102:VERDICT: PASS
103:MERGE_ALLOWED: true
```

8 条 A 腿如实写 `arm=A`（4 条 json + 4 条 protobuf，commit message 逐条为 `... arm=A round=n index=i ...`）：

```
r84-leg: leg_id=f1-json-r1-1-a     scenario=F1.select-1 arm=A round=1 index=1 ...
r84-leg: leg_id=f1-json-r1-2-a     scenario=F1.select-1 arm=A round=1 index=2 ...
r84-leg: leg_id=f1-json-r2-7-a     scenario=F1.select-1 arm=A round=2 index=1 ...
r84-leg: leg_id=f1-json-r2-8-a     scenario=F1.select-1 arm=A round=2 index=2 ...
r84-leg: leg_id=f1-protobuf-r1-1-a ...（同形 4 条）
```

**Result: PASS**（exit 0，六门全 PASS，`VERDICT: PASS`，`MERGE_ALLOWED: true`）

### A④ 两个反向对照都必须 FAIL —— PASS

对照 (a)：消息写 `arm=A`，但 `meta.json.arm` 与 `leg.txt` 同时改为 `C`（在 `$D` 副本上注入，并复位 mtime 以免被 G6.5 抢先）。

**Command run / Output observed:**

```
EXIT=1
70:FAIL  G2.11  leg index sequence broken: ['F1.select-1|json-pipeline r1 C: indices [1, 1, 2]', '... r1 A: indices [2]']
71:FAIL  G2.12  2 (scenario, round, arm) cells disagree with the frozen plan: [... A: 1 legs != 2, ... C: 3 legs != 2]
73:FAIL  G3.7   3 declared/recomputed mismatches ...
90:FAIL  G6.11  rule_8 commit messages: ['f1-json-r1-1-a: message fields disagree with meta.json']
103:VERDICT: NOT_PROVEN(NP-VOID)
104:MERGE_ALLOWED: false
```

对照 (b)：用夹具自带的负向开关 `R84_LIE_ARM_LEG=f1-json-r1-1-a`，消息写 `arm=C` 而 `meta.json` 仍为 `A`。

```
EXIT=1
86:FAIL  G6.11  rule_8 commit messages: ['f1-json-r1-1-a: message fields disagree with meta.json']
103:VERDICT: NOT_PROVEN(NP-VOID)
104:MERGE_ALLOWED: false
```

- 对照 (a) 被抓的检查：G6.11（消息 vs meta 矛盾）+ G2.11/G2.12（腿清单）+ G3.7（声明值）。
- 对照 (b) 被抓的检查：**只有 G6.11**——说明 G6.11 的 meta 交叉核对**没有被放宽**（否则 meta 未变时该注入会漏过）。
- 两向都 `MERGE_ALLOWED: false`、verdict 非 PASS、exit 1。

**Result: PASS**

### A⑤ P2：G 门 NOT_PROVEN 不得放行合入 —— PASS

v7 侧：把 fixture 复制到一个**不在 git 工作树内**的目录（G6.10–G6.13 变为 `NP-INSTRUMENT`）。

```
EXIT=1
89:NOT_PROVEN G6.10  evidence is not inside a git worktree ... (NP-INSTRUMENT)
90:NOT_PROVEN G6.11  ... (NP-INSTRUMENT)
91:NOT_PROVEN G6.12  ... (NP-INSTRUMENT)
92:NOT_PROVEN G6.13  ... (NP-INSTRUMENT)
101:    G-series NOT_PROVEN (not a failure; merge channel closed by verdict.merge_policy_override_v84): G6.10(NP-INSTRUMENT),...
103:VERDICT: NOT_PROVEN(NP-INSTRUMENT)
104:MERGE_ALLOWED: false
```

- 保留了 G 项自身的 NP-ID（`NP-INSTRUMENT`），**没有**被改写成 `NP-VOID`。
- `MERGE_ALLOWED: false`、exit 1。

v6 对照（用 `git archive 8e660d8a` 取出整套 v6 `checks/`，其 `check.py` sha256 = `9b8660130fac1727d0cfa309919952edd05f739c372c1e626745615858aac56e`，与声称值一致；用版本匹配的 v6 criteria + v6 夹具构造同形状的 non-git fixture）：

```
EXIT=1
89:NOT_PROVEN G6.10 ... (NP-INSTRUMENT)
...
101:GATES: concurrency_x1=PASS non_inferiority_h1=PASS non_inferiority_latency=PASS
         retention=PASS soak=PASS write_w1=PASS
102:VERDICT: PASS
103:MERGE_ALLOWED: true
```

v6 在同样的 `NOT_PROVEN` 状态下打印 `VERDICT: PASS` + `MERGE_ALLOWED: true`（其 `check.py:3374`
`report["merge_allowed"] = (perf_label[0] == "PASS")`），**缺口真实存在**；v6 的 exit 此时已是 1
（`if label == "PASS" and all(s == "PASS" ...)`），所以缺口的表现是「标签与合入许可自相矛盾」，而不是退出码。

FAIL 路径仍映射为 `NP-VOID`（单独验证）：A④ 的两向对照（G2/G3/G6 FAIL）与本轮 B6 的 t1/tw5/tw6b
（G1 FAIL）都给出 `VERDICT: NOT_PROVEN(NP-VOID)` + `MERGE_ALLOWED: false` + exit 1。

**Result: PASS**

### A⑥ 自测套件 —— PASS

**Command run:**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B $D/checks/check.py \
  --self-test --crosscheck --self-check-mutation --threshold-liveness \
  --r83-root /private/tmp/r83-construction/wt
```

**Output observed:**

```
EXIT=0
PASS 行数 = 77，FAIL 行数 = 0
-- self-test --                                          24 PASS
-- self-check-mutation (9 threshold mutations + A03) --   10 PASS
-- threshold-liveness --                                  39 PASS
-- crosscheck vs second_impl.py --                         4 PASS
VERDICT: PASS
```

**`--legacy-r83`：**

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B $D/checks/check.py --legacy-r83 \
  --r83-root /private/tmp/r83-construction/wt
```

```
EXIT=0
PASS G7.0  R83 criteria 9e88918e13740986 / 6319 lines / 356075 B == pin
PASS G7.1  0.867538 (expected 0.8675, delta 3.79e-05)
PASS G7.2  0.891293 (expected 0.8913, delta 7.01e-06)
PASS G7.3  0.912352 (expected 0.9124, delta 4.77e-05)
PASS G7.4  0.904830 (expected 0.9048, delta 3.03e-05)
PASS G7.5  0.830189 (expected 0.8302, delta 1.13e-05)
PASS G7.6  1.500000 (expected 1.5000, delta 2.22e-16)
PASS G7.7  0.757254 (expected 0.7573, delta 4.59e-05)
PASS G7.8  0.687731 (expected 0.6877, delta 3.12e-05)
PASS G7.9  1.094390 (expected 1.0944, delta 9.72e-06)
PASS G7.10 1.325507 (expected 1.3255, delta 6.85e-06)
PASS G7.c16 X1 c16 = 1134.22 qps (8-leg arithmetic mean) == expected
PASS G7.verdict legacy verdict FAIL: soak [...], concurrency_x1 [...], B1 r2 NOT_PROVEN
VERDICT: FAIL
```

13 项 PASS；十个数字与钉值偏差全部 ≤ 5e-5；X1 c16 = 1134.22。legacy 模式的 `VERDICT: FAIL` 是冻结文本要求的复现结果（R83 判决），不影响 exit 0。

**Result: PASS**

### A⑦ A01–A24 断言来源与哨兵 —— PASS

**Command run（独立重算，不调用 checker 的断言执行）：**

```python
# 从 delta 抽出唯一含 post_merge_assertions 的 ```json 块
raw = re.finditer(r"```json\n(.*?)```", txt, re.S)  # checker 同款选择器
sha256(block_raw)                                  # 50742 → 50743 bytes
canonical = sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',',':')))
```

**Output observed:**

```
v7 block raw sha256        d03e0993fa474b65901dbfbb13bd5a4e9ece4dec5307f792b764e7271f255a5d
v6 block raw sha256        9ddb3862293057e7298df9710a725a0ce8f9c1c13c6b71ca45b7a1b2cdc633c8
v7 assertions canonical    c22b795193dda14a5e7283d0e8056fe0035632c2c8a259f513a9d36a5832d45f
v6 assertions canonical    c22b795193dda14a5e7283d0e8056fe0035632c2c8a259f513a9d36a5832d45f
operations 26 / post_merge_assertions 24
```

`__builtins__` 与 `thr`（导入 `$D` 的**副本**检查器后读取环境）：

```
builtins: {}
thr type: _Unusable
sentinel raises: TypeError : '_Unusable' object is not subscriptable
```

即 `thr` 仍是「一旦使用即抛异常」的哨兵对象；24 条断言在带 `--r83-root` 的正式运行中全部 PASS（A①–A24 全 PASS，见 camp1 输出）。

**块哈希变化的成因（逐叶对照）**：v6→v7 的附录 C 块在 JSON 结构上只有 **2 处**变化——

1. `merge_version`：`"r84-v6"` → `"r84-v7"`（版本自指）；
2. `operations[17].value.rule_8_commit_message`：`[CF]` → `[ACF]`（本轮唯一判据改动）。

`post_merge_assertions`（24 条）与 `assertion_eval_contract` **逐字节相同**；块文本长度 50742 → 50743（+1）。
因此「断言未被改」成立；但「块哈希只由 rule_8 引起」的表述**不精确**：`merge_version` 也参与其中（见 B10 ③）。

**Result: PASS**（附一条表述不精确，非阻断）

### A⑧ 前后哈希表与三个 verify 目录 —— PASS

**Command run:** `wc -l` / `wc -c` / `shasum -a 256` 逐文件；三个 MANIFEST 用 `shasum -a 256 -c`。

**Output observed（实际值 vs 声称值，全部一致）:**

| 文件 | 行 | 字节 | sha256 | 结论 |
|---|---:|---:|---|---|
| `criteria.json` | 6,841 | 397,692 | `a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56` | 一致 |
| `r84-criteria-delta.md` | 2,593 | 226,756 | `2f7098273bebd821a62dcb22f165a0a2780789b7ea35e35fc69cbb95160bf66b` | 一致 |
| `FREEZE.md` | 1,078 | 74,766 | `8c58a990e5f2a86caecb77b67e33ef342a4a357f5021437f38e5fcebd6d8c2b9` | 一致 |
| `freeze.json` | 409 | 20,750 | `0f838e4ccb60f6d68599cc453d9412ec312bd5811d9cddfb67dd6c80be4e7acb` | 一致 |
| `checks/check-pins.json` | 283 | 9,425 | `85bcab489f6d40245b321f362f2634ed38a717463a0340c6036c424b12e0b280` | 一致 |
| `checks/check.py` | 4,476 | 217,524 | `315eadaf0172fda6f638bcca66a2b3521473fd7adacb8b9acd44dbd511e95538` | 一致 |
| `v7-changelog.md` | 211 | 14,719 | `418bce547c04d787e6af88272e3110580aa0aafd774100c5c23fb75ed558da5e` | 一致 |
| 附录 C 块 | — | 50,743 | `d03e0993fa474b65901dbfbb13bd5a4e9ece4dec5307f792b764e7271f255a5d` | 一致（v6 `9ddb3862…c633c8`） |
| 24 条断言 canonical | — | — | `c22b795193dda14a5e7283d0e8056fe0035632c2c8a259f513a9d36a5832d45f` | 未变 |
| `criteria.json` canonical | — | — | `c14d972fce7594a097ff9530f79bbb53d2cd9eadc18a0a810057e7db034e5427` | 一致（`sort_keys`+紧凑分隔符；文件本身是 `indent=2`+LF 的往返） |

禁改项：

| 文件 | 实际 sha256 | 结论 |
|---|---|---|
| `checks/thresholds.json` | `1613697c2fe602e2398446e03d55e57f6d9e004537f8718c7ceb3d4304757f28` | 未变 |
| `checks/second_impl.py` | `4160cd33a5c15de61547065dd57e6fc4280bc9335bb91aa7901f1b03dd79331e` | 未变 |
| `v6-changelog.md` | `4a67b7e11e783135222210bc62da16bb00a40668662f06d858f27047b2bf8139` | 未变 |
| `v6-changelog-corrigendum.md` | `a20145d94e224c3d879ff1f2d6f748fa9cd796d1be764e666ebe3fd6612e958d` | 未变 |
| `make_r84_criteria.py` | `c03049d28ec970401920b9d8de21489c184995f38adaba44f871d9271a785547` | 未变 |
| `checks/fixtures/inject_arm_swap.py` | `c247592c9264ec89bc689e9fea036d1155fa6df9a061ba3cbff8cfd920fb4ce1` | 未变 |

三个 verify 目录的 MANIFEST（在各自目录内执行 `shasum -a 256 -c MANIFEST.sha256`）：

```
verify-v6        exit=0   OK=50  FAILED=0
verify-checker   exit=0   OK=52  FAILED=0
verify-checker2  exit=0   OK=51  FAILED=0
```

且 `git diff --stat 8e660d8a..c3d5ebdc -- $D/verify-v6 $D/verify-checker $D/verify-checker2` 输出为空，
三个目录各有 0 个文件被本轮触碰。

**Result: PASS**

### A⑨ 提交卫生 —— PASS

**Command run / Output observed:**

```
git -C <wt> status --porcelain                          → 0 行
find <wt> -name __pycache__ -o -name '*.pyc'            → 空
三个提交信息均含中文全角冒号                             → grep -c '：' = 3
git log --format='%h %s' 8e660d8a..c3d5ebdc
  c3d5ebdc fix(r84)：冻结身份里的版本自指更新为 v7 并重钉
  0b6532f2 test(r84)：新增 git 版合成 campaign 生成器并同步 v7 身份钉
  9997c1d6 fix(r84)：修订 rule_8 臂字符类并收紧 G 门合入判定（v7）
git branch -r --contains c3d5ebdc                      → 空（未 push）
@{u}                                                   → fatal: no upstream configured
git tag --points-at c3d5ebdc                           → 空
git tag -l | wc -l                                     → 41
git -C /Users/kk/code/peri-loom rev-parse --short HEAD → e5607b14
git reflog show round/r84-construction                 → 9 条，全为 commit/branch，无 amend/rebase/reset
```

**Result: PASS**（reflog 无 history rewrite 迹象）

---

## B. 额外独立检查

### B1 「唯一一处判据语义改动」—— PASS

**Command run:** 自写叶子级 JSON diff（对 v6 `8e660d8a` 与 v7 `c3d5ebdc` 的 `criteria.json`，逐类型递归、
列出 added/deleted/listlen/type/value 全部差异），外加 `git diff --numstat`。

**Output observed:**

```
total leaf diffs: 1
('performance.preregistration_v84.rule_8_commit_message', 'VALUE',
 '… arm=(?P<arm>[CF]) …', '… arm=(?P<arm>[ACF]) …')

git diff --numstat 8e660d8a..c3d5ebdc -- <criteria path>
1       1       …/criteria.json
```

- 有且仅有 1 个叶子变化，且就是 `rule_8_commit_message`（差异为插入一个字符 `A`，290→291）。
- 字节 +1（397,691 → 397,692），行数不变（6,841）。
- 未发现任何阈值、样本量、统计口径、`arms`、`legs_order`、门规则字面、`statistics_v84.version`、
  `merge_policy_override_v84`、`fail_conditions` 的改动。

**Result: PASS**（无阻断）

### B2 `index=[1-4]` 的每臂每轮兼容性 —— PASS

**数据全部现场解析自 v7 `criteria.json`**（未引用执行者表格）：

| 场景 | arms | `legs_order_round1` 长度 | 每臂每轮腿数 | 来源 | 总腿数 |
|---|---|---:|---:|---|---:|
| F1.select-1 / json | A,C,F | 6 | 2 | len(order)/arms | 12 |
| F1.select-1 / protobuf | A,C,F | 6 | 2 | len(order)/arms | 12 |
| L1.list-20 / json | C,F | 4 | 2 | len(order)/arms | 8 |
| B1.batch-20 / json | C,F | 4（interleave pattern） | 4 | `rule_b1.legs_per_arm_per_round` = `thresholds.b1_legs_per_arm_per_round` = 4 | 16 |
| H1.content-20mb / cursor | C,F | 4 | 2 | len(order)/arms | 8 |
| X1L.ladder / json | C,F | 2 | 1 | len(order)/arms | 4 |
| W1.insert / json | C,F | 4 | 2 | len(order)/arms | 8 |
| SOAK.c8 / json | C,F | 4 | 0 | F-O2（soak 门由 X1S 的 16 条腿承担） | 0 |
| X1S.c8-sustained / json | C,F | 8 | 4 | `scenarios[].legs_per_arm_per_round` = 4，`legs_total` = 16 | 16 |

```
TOTAL legs = 84
A legs     = 8   （share 9.5238%）
max per-arm-per-round = 4  <= 4  → index [1-4] 够用
```

- 最大需求 = 4 = `index=[1-4]` 的上界（B1 与 X1S），其余场景 ≤ 2。
- 总腿 84、A 腿 8（F1 json 4 + F1 pb 4），与冻结文本的 9.52% 一致。
- B1 的 `legs_order` 只有 4 个元素而要求 4 腿/臂/轮，checker 把它读作 **arm interleave pattern**（`G2.3` 明示，
  `G2.4/G2.4b` 用周期性展开与 X1S 的 8 元素冻结顺序对齐）。这是 F-O1 的既有裁决，不是本轮引入。

**Result: PASS**

### B3 版本自指一致性 —— PARTIAL（一致性成立，文档覆盖少一处）

```
performance.statistics_v84.version = r84-stats-v6      （未改）
附录 C 块 merge_version            = r84-v7            （已改）
```

书面理由出现位置（逐字核对）：

| 位置 | 是否写明不对称理由 |
|---|---|
| `r84-criteria-delta.md:1713-1715` | 是：「…`statistics_v84.version` 仍是 `r84-stats-v6`（统计口径未变…）」 |
| `FREEZE.md:4-5` | 是：「`merge_version = "r84-v7"`，`statistics_v84.version = "r84-stats-v6"` —— v7 只改 `rule_8` 的臂字符类，统计口径未变」 |
| `freeze.json` F-O5（:348） | 是：「The r84 identity is carried by the delta merge_version "r84-v7" (v6: "r84-v6"), statistics_v84.version "r84-stats-v6"」 |
| `v7-changelog.md` | **否**：只在 §5「未改项」写 `statistics_v84`（含 `version = "r84-stats-v6"`），全文没有出现 `merge_version`，也没有解释两边版本号为何不同；附录 C 块哈希变化（`9ddb3862…` → `d03e0993…`）也未说明含 `merge_version` 一处 |

其它 v6 自指（逐一裁决）：

- `freeze.json.audit_hard_gates.H9_reproducibility.sha256 = b92cc3f7…` 仍是 **v6 delta**；`FREEZE.md:1071`
  明确写「仍为 `b92cc3f7…`（v7 只改本目录的副本，未写回 spec 目录）」，属**已声明的保留 v6 事实**。
  我另行核对了 `/private/tmp/r84-spec/r84-criteria-delta-v6.md`：sha `b92cc3f7…` / 2,572 行 / 224,750 字节，未被改动。
- `FREEZE.md` 中 `424aded1…`、`946d5e31…`、`r84-v6` 的其余出现均为「v6 时为…/v6 阶段…」的历史血缘标注，
  不是 operative 身份。

**判定：非阻断**（缺的是 v7-changelog 一处说明，不影响任何机检身份）。

### B4 `freeze.json` 与 `check-pins.json` 一致性 —— PASS

| 检查项 | 实际 | 结论 |
|---|---|---|
| `inputs.delta.sha256/lines/bytes` | `2f709827…` / 2,593 / 226,756 | = 实测 |
| `merged_criteria.lines/bytes/sha256` | 6,841 / 397,692 / `a31caaac…` | = 实测 |
| `inputs.changelog_v7.sha256` | `418bce54…` | = 实测 |
| `checker.sha256` | `315eadaf…` | = 实测 |
| `leaf_diff_v6_to_v7` | changed 1 / added 0 / deleted 0 | = B1 实测 |
| `thresholds_lineage.recorded_criteria_identity` | `424aded1…` / 6,841 / 397,691 | = `thresholds.json.criteria_identity` 逐字段相等 |
| `frozen_before_any_r84_leg` | `true` | 保留 |
| `inputs.r83_criteria` | `9e88918e…` / 6,319 / 356,075 | = R83 实测，且 = 生成器 base |
| `leaf_counts` | r83 4001/46/4047，merged 4383/46/4429 | = 我独立生成时的输出 |
| `leaf_diff_r83_to_merged` | 23 / 6 / 388 | = 生成器输出 `changed=23 added=388 deleted=6` |
| `leaf_diff_v5_to_v6` / `ops` | 未变 | freeze.json v6↔v7 叶子 diff 中未出现 |
| `check-pins.frozen_files` | 7 个根文件，sha/lines/bytes 全 = 实测；G1.9 PASS | 一致 |
| `appendix_c` | `d03e0993…` + delta `2f709827…` + 26 op + 24 断言 | 一致 |
| `owner_rulings` | `frozen_facts` `5cd75455a2976baedc2d584158fa772552118302b26b99d4a3837455ba3ff4a1` / 1,846 行；`fo_rulings` `b068dc2625351477d0a4828f25d8b8fd6c8fe571c2ad3f6137ac1dbc094df096` / 670 行 | = `/private/tmp/r84-rulings/` 实测（mtime 07:49/07:58，早于 v7 提交 09:19+，未被改动） |
| `inputs.audit` / `verify_v6_manifest_sha256` | `ec55e7c8…` / 259 行 / 25,615 B；`992124c1…` | = 实测 |

freeze.json v6→v7 的叶子变化共 14 处，全部是重钉与血缘字段（`criteria_version`、`frozen_at_utc`、delta 身份、
`merged_criteria` 身份、`changelog_v7`、`thresholds_lineage`、`checker`、`leaf_diff_v6_to_v7`、F-O5 文本），
`audit_hard_gates`、`leaf_counts`、`leaf_diff_r83_to_merged`、`legacy_r83`、`inputs.r83_criteria` 未动。

遗留一处：`freeze.json` 的 `merged_criteria.canonical_sha256 = c14d972f…` 可用
`json.dumps(sort_keys=True, ensure_ascii=False, separators=(',',':'))` 复现（我已复现），但 checker 的 G1.11
用 `indent=2` 往返校验，得到 `a31caaac…`，因此该子字段**被披露为 U-2、不强制**。属已声明缺口。

**Result: PASS**

### B5 P2 实现与冻结原文一致性 —— PASS

冻结原文（`r84-criteria-delta.md` §10「G1–G7 失败时的判决映射」）只规定**失败**：

```
G1/G6/G7b → 该腿 void（V12）→ 重跑 → 耗尽 ⇒ NP-VOID；若涉及 thresholds.json 本身 ⇒ checker 报错
G2        → 该腿 void（V11）→ 重跑 → 耗尽 ⇒ NP-VOID
G3        → 该门 NP-EFFICACY
G4        → checker 报错
G5        → FAIL（fail_conditions[0]/[1]），不可重跑
G7        → checker 不合格
G8        → NP-REPORTING（不覆盖 FAIL）
```

表中**没有任何一行**规定 `NOT_PROVEN`；因此「G 项不可求值」在原文中是空档，不构成「原文已有相反规定」。
与此同时 `verdict.merge_policy_override_v84.policy` 逐字为：「r84 中任何 NOT_PROVEN 一律不得合入；任何残留的
『协调者批准即可合入』读法都被本条覆盖。」——v7 正是按这条补全 NOT_PROVEN 半边。

标注情况：
- `checks/README.md`：「The delta's "G1–G7 失败时的判决映射" table only covers failures. The NOT_PROVEN half is
  therefore an explicit v7 completion of `merge_policy_override_v84`, not a transcription」；
- `v7-changelog.md` §3.2 标题：「原文没有规定 `NOT_PROVEN`，v7 按合入策略补全（显式 deviation）」；
- 实现侧 `gate_mapping` 的 docstring 同样写明「explicit completion, not a transcription」。

**未发现冻结原文已有相反规定 ⇒ 不阻断。**

**Result: PASS**

### B6 `G1.2b` 未列改动的四条实测 —— PASS（在副本上运行）

`--criteria` 可指向副本；`thresholds.json`/`check-pins.json`/`freeze.json`/delta 从副本的 `checks/` 与同级目录读取
（默认路径相对 `check.py`），因此全部在 scratch 副本 `$SCR/b6/*` 上运行，未写入 `$D`。

| # | 注入 | exit | 关键输出 | 结论 |
|---|---|---:|---|---|
| ① | `criteria.json` 换成 v6 树（`424aded1…`） | 1 | `FAIL G1.1 criteria identity drift: got 424aded1…/6841/397691 expected a31caaac…/6841/397692`；`VERDICT: NOT_PROVEN(NP-VOID)` | FAIL 成立 |
| ② | `thresholds.json` 的 `x1_ci_lower` 0.80→0.81 | 1 | `FAIL G1.2 thresholds pin drift …/23816`；`FAIL G1.8 appendix-C literal thresholds differ: ['x1_ci_lower']` | FAIL 成立 |
| ③ | `thresholds.json` 追加一个空行（676→677 行） | 1 | `FAIL G1.2 thresholds pin drift: got c9e3eac6…/677/23816 expected 1613697c…/676/23815` | FAIL 成立 |
| ④ | 正常 v7（含血缘声明） | 0 | `PASS G1.2b thresholds.json criteria_identity 424aded1… is the predecessor declared in freeze.json.thresholds_lineage; live criteria.json a31caaac…/6841/397692 is the pinned tree`；`VERDICT: PASS`、`MERGE_ALLOWED: true` | PASS 成立 |

额外加固测试（我自己加的）：
- ②′ 改阈值**并把 check-pins 的 sha/lines/bytes 一起改**：`G1.2` 转 PASS，但 `G1.8`/`G1.10`
  仍 FAIL（`inline_thresholds_equals_pin pin=True but comparison=False`）⇒ 仍然抓得住。
- ③′ 空行 + 同时改 `criteria.json` 与 pin：`G1.2b` 直接 FAIL
  （`criteria.json f06d6db3…/6842/397693 is NOT the pinned tree a31caaac…`）⇒ 血缘路径**没有**为「追加空行」开口子。
- ⑥ 换成 v6 树并同步 `check-pins.criteria`：`G1.1` 转 PASS、`G1.2b` 走「等于 live」路径 PASS，但
  `G1.3`/`G1.6`/`G1.9`/`G1.11` 全部 FAIL ⇒ 仍被抓。

**Result: PASS**（`G1.2b` 没有被放宽；新增血缘路径只在「live criteria 恰为 freeze 钉住的树」时生效）

### B7 `gate_mapping` 不得放行任何 NOT_PROVEN —— PASS

| 态 | 构造 | VERDICT | MERGE_ALLOWED | exit |
|---|---|---|---:|---:|
| performance PASS + G PASS | git campaign `camp1` | `PASS` | true | 0 |
| performance PASS + G NOT_PROVEN | 非 git fixture `nogit7` | `NOT_PROVEN(NP-INSTRUMENT)` | false | 1 |
| performance PASS + G FAIL | 对照 (a)/(b)、t1、tw5、tw6b | `NOT_PROVEN(NP-VOID)` | false | 1 |
| performance NOT_PROVEN + G NOT_PROVEN | 非 git + 删除 `_gate0-x1-run1/2`（concurrency_x1/soak 变 NP-INSTRUMENT） | `NOT_PROVEN(NP-INSTRUMENT)`（INSTRUMENT 优先） | false | 1 |
| performance FAIL（额外） | 把夹具 F 臂常数 10.5→12.0（tm10 比 1.20） | `FAIL`（未被改写） | false | 1 |

实现侧对照（`check.py:3415-3450`）：`blocking`（G1/G2/G6 FAIL）优先映射 `NP-VOID`；`blocking_np` 只在没有
blocking FAIL 时生效，携带各 G 项自身 reason 并按冻结 `reason_priority` 归约；`perf_label == "FAIL"` 永不改写。

**注意**：本项只覆盖 G1/G2/G6。G3/G5 的 FAIL **完全不进入** `gate_mapping`，见阻断项 B-1。

**Result: PASS**（就 G1/G2/G6 而言）

### B8 篡改矩阵回归 —— PASS（在副本上运行；附基线漂移说明）

脚本已复制到 scratch、输出根改到 scratch（`$SCR/tmwork*`、`$SCR/tm.json`、`$SCR/eiwork`）。
campaign 用 `verify-checker2/scripts/mkcamp.py` 的 `clean` 变体（84 腿、命名与矩阵脚本匹配）。

**第一次运行（未改脚本）**：基线不干净——

```
baseline exit=1 non-PASS={'G6.4':'FAIL','G6.5':'FAIL','G6.10':'NOT_PROVEN',...,'G6.13':'NOT_PROVEN'}
FAIL G6.4 first leg f1-json-r1-01-a starts 4396s BEFORE the freeze timestamp 2026-11-09T01:23:26Z
FAIL G6.5 436 leg files predate the freeze
→ 09-mtime 被误判 MISSED（因为 G6.5 在基线就已 FAIL，注入没有新增非 PASS 行）
```

原因：`mkcamp.py` 的 `FREEZE = 1794180751`（v6 的 `2026-11-08T23:32:31Z`）、`TS0 = 1794183000` 仍是 **v6 冻结**
时刻；v7 把 `frozen_at_utc` 改为 `2026-11-09T01:23:26Z` 后，该合成夹具的首腿早于冻结 4,396 s。
这是**验证者侧脚本**未随 v7 重钉（它不在 `frozen_files` 内），不是交付件缺陷。

**第二次运行（把副本的 FREEZE/TS0 重钉到 v7 冻结时刻）**：基线仅剩 `G6.10–G6.13 = NOT_PROVEN`（非 git，预期），
18 项中 **17 CAUGHT / 1 MISSED**：

```
01-criteria-tm10      CAUGHT A03,G1.1,G1.11,G1.2b,G1.3,G1.6,G1.7,G1.9
02a-thr-p95           CAUGHT G1.10,G1.2,G1.8
02b-thr-p95-entry     CAUGHT G1.10,G1.2,G1.7,G1.8
03a-thr-b1samples     CAUGHT G1.10,G1.2,G1.8,G2.3
04-pins-criteria      CAUGHT G1.1
06a-del-leg           CAUGHT G2.11,G2.12,G2.8,G2.9,G6.8
06c-index             CAUGHT G2.11
07-leg-summary-tm10   MISSED
07b-perfresults-tm10  CAUGHT G3.7
08a-502               CAUGHT G2.10,G5.1,G6.8
08b-audit-chain       CAUGHT G5.2
08c-seats             CAUGHT G5.3
09-mtime              CAUGHT G6.5
10-report-only        CAUGHT G1.1,G1.11,G1.2b,G1.3,G1.6,G1.7,G1.9
11-double             CAUGHT A03,G1.1,G1.10,G1.11,G1.2,G1.2b,G1.3,G1.6,G1.7,G1.8,G1.9
x1-soak-blocks        CAUGHT G3.8
x3-meta-arm           CAUGHT G2.13
n3-arm-swap           CAUGHT G2.12,G6.8
```

`extra_injections.py`（两项）：

```
repin（改 rule_b1.lpr 4→2 并重钉全部哈希）: new-non-PASS=['G1.11','G1.2','G1.6','G1.7','G1.9','G2.1','G2.12','G2.2','G2.3','G2.8']  → CAUGHT（G1.6 内容级重放是哈希之外的第二道防线）
status（perf-results 的 gate → REPORT_ONLY）: FAIL G6.7 post-hoc downgrade detected: demoted ['non_inferiority_latency']  → CAUGHT
```

我另补两项（矩阵清单里的 6b 与第 5 项）：

```
6b 复制一条腿目录      → FAIL G2.8 (+1) / G2.9 (85 != 84) / G2.11 / G2.12 / G6.8，VERDICT NOT_PROVEN(NP-VOID)
5  criteria.json 追加空行 → FAIL G1.1 / G1.2b / G1.3 / G1.9 / G1.11，VERDICT NOT_PROVEN(NP-VOID)
```

合计 22 项注入，**21 caught / 1 missed**，唯一 missed 就是「腿内 `summary.json.tm10`」，与声称一致。
理由成立：`preregistration_v84.rule_2a_scope` 的白名单显式包含 `legs/*/summary.json`（可含任意数字），
规范声明值由 7b 的 G3.7 覆盖。

**Result: PASS**（附：`mkcamp.py` 的冻结时刻在 v7 下已过期，需重钉后矩阵才有干净基线——非阻断，但执行者记录的
22 项数字是在 v6 冻结时刻下取得的，不能原样当作 v7 的复现结果）

### B9 是否仍处于「任何 r84 腿之前」—— PASS

```
ls $D/legs                                      → No such file or directory
find $D -name perf-results.json -o -name round-r84-verdict.md → 空
find <wt> -maxdepth 3 -iname '*r84*'             → 只有 $D 本身
git log --all --format='%s' | grep -E 'r84-leg:|r84-campaign:' → 空
git stash list                                   → 空
git status --porcelain --ignored -- $D           → 空
```

`freeze.json.frozen_before_any_r84_leg = true` 与事实一致：仓库内不存在任何 r84 测量产物（其它 `legs/`
目录属于 R63/R64/R71/R72/R73/R75 等历史轮次）。

**Result: PASS**

### B10 执行者自报的偏离与缺口 —— 逐条裁决

| # | 项 | 裁决 | 理由与证据 |
|---|---|---|---|
| ① | P2 NOT_PROVEN 半边是 v7 显式化而非原文转录 | **非阻断** | B5 已证明原文只规定失败；补全方向是「更严格」（堵住 `MERGE_ALLOWED: true`），且两处文档明写 deviation。 |
| ② | `G1.2b` 血缘判定属任务书未列改动 | **非阻断** | B6 四条 + 三条加固测试证明没有放松：替换 criteria、改阈值、加空行、同步重钉都会 FAIL；只有「live == freeze 钉住的树 且 predecessor 在 lineage 中」才放行。 |
| ③ | 附录 C 块哈希必然变化 | **非阻断（表述需更正）** | 块确实必须变；但变化有**两处**：`merge_version` 与 `rule_8`。`v7-changelog` §4.2 只列了新块哈希、未说明 `merge_version` 也参与；声称「仅由 rule_8 引起」不精确（断言确未改，canonical `c22b7951…` 不变）。 |
| ④ | 合成夹具腿目录臂后缀改小写 | **非阻断** | `rule_8` 的 `leg_id` 字符类是 `[a-z0-9-]+`，大写后缀会让 message 无法匹配；`meta.json.arm`/`leg.txt` 仍写大写 `A`，G2.13/G6.11 的交叉核对因此仍有效（A③ 实测 PASS、A④ 双向 FAIL）。 |
| ⑤ | 修了 v6 的「G-series blocking 备注从未打印」可观测性缺陷 | **非阻断（改进）** | 实测两种备注都会打印：`G-series blocking FAIL (-> NP-VOID): G6.4,G6.5` 与 `G-series NOT_PROVEN (not a failure; merge channel closed by verdict.merge_policy_override_v84): …`。 |
| ⑥ | `check.py` 不在 `frozen_files`，改 checker 不会让任何检查转红 | **阻断性风险，但可由流程兜住；本轮判非阻断 + 强提示** | 实测：把 `g5_safety` 整个函数替换为「返回一条 PASS」后，运行结果除该行外**没有任何新增非 PASS**（`G1.9` 仍 PASS、exit 与 verdict 不变）；`grep` 确认 `check.py` 内**不存在**任何比较自身 sha256 / `freeze.json.checker` 的代码，`check-pins.frozen_files` 只有 7 个文件、不含 `check.py`。结论：**checker 可以被替换而不被发现**。缓解事实：`freeze.json.checker.sha256 = 315eadaf…` 与 `git` HEAD 的 blob（`6550dbcd3be40ac7974021a657f63e7e78d10c48`）及工作区文件三方一致，我本轮跑的正是这一份；r84 报告必须记录「运行时 check.py 的 sha256」并与 `freeze.json.checker` 比对。是否影响 r84 结论：**只要报告记录并核对 sha，就不影响**；但冻结件本身没有自动强制，属流程性缺口（且是 v6 既有形态）。 |
| ⑦ | `v7-changelog.md` 未进 `frozen_files` | **非阻断** | 实测：给 `v7-changelog.md` 追加一行后，运行结果与干净基线逐项相同（无新增非 PASS）。`freeze.json.inputs.changelog_v7` 记了它的身份，但没有任何检查比对它；它只是说明文档，不是判据来源。 |
| ⑧ | `freeze.json.audit_hard_gates.H9_reproducibility.sha256` 仍是 v6 delta | **非阻断（已声明）** | `FREEZE.md:1071` 明写「仍为 `b92cc3f7…`（v7 只改本目录的副本，未写回 spec 目录）」；我也核对 `/private/tmp/r84-spec/r84-criteria-delta-v6.md` 仍是 `b92cc3f7…`/2,572 行/224,750 字节。 |
| ⑨ | 三项已知缺口未修 | **非阻断，但其中一项与 B-1 相关** | (a) `thresholds.json` 失败态：实测**非法 JSON** 会 `VERDICT: CHECKER_ERROR` + exit 2（不输出标签）；但**语义错误 + 重钉 pin**（如 t5 改 `x1_ci_lower` 并同步 pin）只得到 `G1.8/G1.10 FAIL → NOT_PROVEN(NP-VOID)`，**不是** delta 要求的「checker 报错、不得输出任何标签」。(b) `--json-out` 拒写发生在分析之后：实测 PASS 场景下先打印 `VERDICT: PASS`/`MERGE_ALLOWED: true`，再打印拒绝行，exit 1，未创建文件。(c) 矩阵第 7 项仍 missed：已复现。 |
| ⑩ | F-O3（目录名 2026-11-06 vs 冻结 2026-11-09）与 F-O5（`round` 仍为 `R83`）未处理 | **非阻断** | 目录名 `2026-11-06-r84-local-lease-revocation-decisive`，`freeze.json.frozen_at_utc = 2026-11-09T01:23:26Z`；`criteria.round = "R83"`、`title` 仍为 R83 原文。两者都在 freeze.json 的 `freeze_time_observations` 里登记为 F-O3/F-O5。**附带发现**：F-O3 的文字仍写「The wall-clock freeze is 2026-11-08 UTC」，与 v7 的 11-09 冻结时刻已不一致（纯文档陈旧）。 |

---

## 阻断项清单

### B-1（阻断）checker 的 campaign 判决/MERGE_ALLOWED 只折叠 G1/G2/G6，不折叠 G3/G5

**证据位置**
- 代码：`$D/checks/check.py:3407` `report["merge_allowed"] = (perf_label[0] == "PASS")`；
  `gate_mapping()`（`:3415-3450`）的 `blocking` / `blocking_np` 只筛选 `r.id.split(".")[0] in ("G1","G2","G6")`
  （筛选发生在 `:3404` 的 `g_items`）。
- 冻结规范：`performance.fail_conditions[0]`（任一腿 outcome_unknown/502/503/audit_unavailable ⇒ **FAIL，不是 void**）；
  `fail_conditions[1]`（审计链不连续 ⇒ **FAIL**）；`r84-criteria-delta.md` §10 表 G5 行「安全不变量被破 ⇒ FAIL」、
  G3 行「⇒ 该门 NP-EFFICACY」。

**最小复现（均在 scratch 副本上，campaign = A③ 的 git fixture）**

| 注入 | checker 输出 | 期望（冻结文本） |
|---|---|---|
| H1 腿 raw.jsonl 追加一条 `phase=warmup` 的 502（并同步 LEDGER `raw_sha256`，使 G6.8 不抢答） | `FAIL G5.1 … HTTP 502`；六门全 PASS；`VERDICT: PASS`；`MERGE_ALLOWED: true`；exit 1 | FAIL |
| L1 腿 `meta.json.audit_chain = {head_equals_tail:false, gaps:2}` | `FAIL G5.2 audit chain discontinuous …`；六门全 PASS；`VERDICT: PASS`；`MERGE_ALLOWED: true`；exit 1 | FAIL |
| 两条腿 `metrics.json.after.platform.session_seats = 3` | `FAIL G5.3 seats/permits not zero …`；六门全 PASS；`VERDICT: PASS`；`MERGE_ALLOWED: true`；exit 1 | FAIL |
| `perf-results.json` 的 `F_over_C_tm10` 改成 1.0（声明≠重算） | `FAIL G3.7 declared/recomputed mismatches …`；六门全 PASS；`VERDICT: PASS`；`MERGE_ALLOWED: true`；exit 1 | 该门 NP-EFFICACY |

补充（不改变结论）：把一条 **timed** 样本的 `status` 直接改成 502（时长与行数不变、同步 LEDGER）时，
`FAIL G5.1` 同时把 `non_inferiority_latency` 也推成 FAIL（该门的 slow/tail 统计把非 200 计入），
`VERDICT: FAIL`——这是统计副作用带来的偶然正确，而不是 G5 被折叠。上表四个注入都刻意避开了统计副作用，
因此它们单独暴露了映射缺口：**唯一能阻止合入的只有退出码**。

**后果**：一份审计链断裂或含 502 腿的 campaign 会打印 `MERGE_ALLOWED: true`；只有退出码（1）与单行 G5.x FAIL
能提示问题。而本轮 P3 的对外表述是「收紧 G 门合入判定」，`v7-changelog` §3.1 逐字引用了含 G3/G5 行的映射表，
§3.2 的「G 项 FAIL ⇒ 维持 v6 `NP-VOID`」一行对 G3/G5 不成立；`checks/README.md` 的 v7 一节虽把范围写成
G1/G2/G6，但**没有把 G3/G5 未折叠登记为缺口**（v6 的独立验证 `verify-checker2/checker-audit-2.md:236-240`
曾以「忽略检查状态」的形式报告过，建议范围也写的是 G1/G2/G6，本轮沿用了该建议）。

**性质**：v6 既有缺陷，非本轮引入；但 r84 的所有合入判断都依赖这个标签，且历史轮次出现过真实的
502/`outcome_unknown`（例如 R71c 8 条腿中 3 条各出现一次 502），不是构造性极值场景。

**修复方向（供决策，不在本轮实施）**：把 G3/G4/G5（以及适用的 G8）的状态按 §10 表折进 campaign 标签：
G5 FAIL ⇒ `FAIL`；G3 FAIL ⇒ 对应门 `NP-EFFICACY`；G4/G7 ⇒ checker 报错。改动只涉及 `check.py` 与 `freeze.json.checker`
的身份重钉，不需要改 `criteria.json`/delta 的判据语义（因为 §10 已规定），但会构成一次新的 checker 修订（v8）。

---

## 非阻断项清单

1. **B3 文档缺口**：`v7-changelog.md` 未写明 `merge_version = r84-v7` 与 `statistics_v84.version = r84-stats-v6` 的不对称理由，
   也未说明附录 C 块变化除 `rule_8` 外还包含 `merge_version`。其余三处（delta / FREEZE.md / freeze.json F-O5）已写。
2. **B4 遗留 U-2**：`freeze.json.merged_criteria.canonical_sha256 = c14d972f…` 可被
   `sort_keys`+紧凑分隔符复现，但 checker 的 G1.11 用 `indent=2` 往返校验（得 `a31caaac…`），因此该子字段不强制、
   只披露。已登记 U-2，不影响其它身份钉。
3. **B8 验证者侧脚本过期**：`verify-checker2/scripts/mkcamp.py` 的 `FREEZE/TS0` 仍是 v6 冻结时刻
   （`2026-11-08T23:32:31Z`），v7 把 `frozen_at_utc` 改为 `2026-11-09T01:23:26Z` 后，该合成夹具在基线上就
   `G6.4/G6.5 FAIL`，使 `09-mtime` 被误判 MISSED。重钉 FREEZE/TS0 后恢复 17/18 + 2/2 + 2/2 = 21/22。
   脚本不在 `frozen_files` 内，不影响判据，但执行者记录的 22 项数字不能原样当作 v7 的复现结果。
4. **B10③ 表述**：附录 C 块变化含 `merge_version`，非「仅 rule_8」。
5. **B10⑥ checker 无自校验**：`check.py` 不在 `frozen_files`，也不比对 `freeze.json.checker.sha256`；实测整体替换
   `g5_safety` 不会新增任何非 PASS。缓解：`freeze.json.checker.sha256 = 315eadaf…` 与 `git` HEAD blob
   `6550dbcd3be40ac7974021a657f63e7e78d10c48` 及工作区一致；r84 报告必须记录运行时 `check.py` 的 sha256 并比对。
   判**非阻断但必须写进运行规程**。
6. **B10⑦ `v7-changelog.md` 不在 `frozen_files`**：追加一行无任何检查反应；它只是说明文档。
7. **B10⑧ H9 仍是 v6 delta**：`FREEZE.md:1071` 已声明；`/private/tmp/r84-spec/` 源文件未被改写。
8. **B10⑨ `thresholds.json` 语义失败态**：非法 JSON ⇒ `CHECKER_ERROR`（正确）；但「值被改 + pin 同步重钉」
   ⇒ `NOT_PROVEN(NP-VOID)`，与 delta §10 要求的「checker 报错、不输出任何标签」不符（不误 PASS，方向保守）。
9. **B10⑨ `--json-out` 拒写时机**：分析完成后才拒绝，PASS 场景下先打印 `MERGE_ALLOWED: true` 再拒绝；exit 1、不落盘。
10. **B10⑨ 矩阵第 7 项 missed**：`legs/*/summary.json.tm10` 非规范来源（`rule_2a_scope` 白名单），规范值由 G3.7 覆盖。
11. **F-O3 文本陈旧**：`freeze.json.freeze_time_observations[F-O3]` 仍写「wall-clock freeze is 2026-11-08 UTC」，
    与 v7 的 `2026-11-09T01:23:26Z` 不一致；仅元数据说明。
12. **`G1.2b` 血缘路径属新增语义面**：B6 证明未放松，但它把「阈值清单身份」与「freeze.json 的血缘声明」耦合；
    若未来有人同时改 `freeze.json.thresholds_lineage` 与 live criteria 并重钉 `frozen_files`，需要 G1.6 内容重放兜底
    （已验证 G1.6 在 t6/repin 两例中都 FAIL）。

---

## 未验证项

1. **真实 r84 campaign 的端到端行为**：本任务禁止起栈、禁止性能测量，因此所有 campaign 都是合成夹具；
   `G6.10/G6.11` 在真实证据目录（真实 commit 时间、真实 rule_8 消息）下的行为只由合成 git 夹具与临时仓库覆盖。
2. **`G6.13 freeze_tag_object` 的真实 tag 场景**：合成夹具用合法值 `'absent'`；真实 tag 存在/不存在的两条分支
   未在本轮重跑（历史 `verify-checker2/out/g6-tag-valid.txt` 有记录，我未复算）。
3. **G8（报告首页 `conclusion_ceiling_display`）**：报告不存在，登记为 U-3；本轮未验证。
4. **`--legacy-r83` 之外的历史轮次回归**：未跑任何其它 checker 版本对照（除 v6 P2 对照）。
5. **B8 的 22 项注入在未重钉的 `mkcamp.py` 上**：执行者原始数字（21/22）来自 v6 冻结时刻的基线；我在 v7 时刻
   重钉后复现 21/22，但没有办法证明执行者当时的具体命令序列与其记录完全一致（其 `verify-checker2/out/tamper-matrix.json`
   的基线只有 G6.10–G6.13 非 PASS，与该假设自洽）。
6. **`/private/tmp/r84-rulings/` 的「未被改动」**：只能靠哈希 + 文件 mtime（07:49/07:58，早于 v7 提交 09:19+）判断，
   这些文件在 git 之外，没有版本历史可比。

---

## 附：本轮所有生成物位置

- scratch 根：`/private/tmp/r84-v7-verify-kk1/`
  - `camp1/`（git 版 84 腿夹具）、`campA/`、`campB/`、`nogit7/`、`state4/`、`campfail/`
  - `b6/{base,t1..t6}/`（G1.2b 四态 + 加固）、`c6/`（G5 禁用实验）、`c7/`（changelog 追加实验）
  - `g5d/`、`g5b-chain/`、`g5-seats/`、`g3-git/`（阻断项 B-1 的四个最小复现）
  - `v6world/`（`git archive 8e660d8a` 的 v6 全套）、`nogit6/`（v6 P2 对照）
  - `mkcamp-clean/`、`mkcamp-v7/`、`tmwork/`、`tmwork2/`、`eiwork/`、`tw5/`、`tw6b/`
  - 原始输出：`camp1.out`、`campA.out`、`campB.out`、`p2_v7.out`、`p2_v6.out`、`selftest.out`、`legacy.out`、
    `tm.out`、`tm2.out`、`ei.out`、`g5*.out`、`g3-git.out`、`manifest-*.txt`
- 报告副本：`/private/tmp/r84-v7-verify-kk1/verification-report.md`、`/Users/kk/code/peri-loom/.peri/plans/r84-v7-verification-report.md`

**未写入**：`$D`、worktree 任何文件、`/private/tmp/r84-rulings/`、`/private/tmp/r84-spec/`、`/private/tmp/r83-construction/`。

VERDICT: FAIL
