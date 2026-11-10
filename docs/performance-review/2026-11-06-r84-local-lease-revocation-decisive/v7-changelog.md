# r84 判据 v7 修订记录（v6 → v7）

> 范围：本文件只记录 **v6 → v7** 的修订。v6 的来龙去脉见 `v6-changelog.md` 与
> `v6-changelog-corrigendum.md`（**v7 未修改这两个文件**）。v6 全文与 v7 的唯一字面差异是
> `rule_8` 的臂字符类，见 §2。
>
> 触发：checker 的独立复验（`verify-checker2/checker-audit-2.md`）判 **PARTIAL** 并登记了
> 3 处必须由判据所有者裁决的问题；owner 裁决为「开 v7 修订」。本文件是该修订的落点记录。

---

## 0. 一句话

v7 只做 **一处判据语义改动**（`rule_8` 的臂字符类 `[CF]` → `[ACF]`，让必需的 8 条 A 腿能被同一
正则接受），外加 **两处 checker 侧的实现补全**（G 门 `NOT_PROVEN` 不再放行合入；`G1.2b` 的阈值
清单血缘）与随之必须更新的冻结身份钉。阈值、样本量、统计口径、`arms`、`legs_order`、Gate 0 断言、
24 条断言、40 项阈值、`thresholds.json`、`second_impl.py` 全部未动。

---

## 1. 三处缺陷与 v7 的处置

| # | 缺陷（复验编号） | 性质 | v7 处置 | 落点 |
|---|---|---|---|---|
| P1 | `rule_8` 只允许 `arm=[CF]`，而 F1 json / F1 pb 的 `arms` 含 `A`（`checker-audit-2.md` §6.1） | 冻结件自相矛盾：忠实执行的 campaign 必然 G6.10/G6.11 FAIL ⇒ `NP-VOID` ⇒ 永不可合入 | 臂字符类改为 `[ACF]`；其余字符逐字不变 | `criteria.json:2374`、delta `:1014` / 附录 C op18、`FREEZE.md` §6.7 |
| P2 | G 门 `NOT_PROVEN` 不阻止合入（§6.2）：打印 `VERDICT: PASS` / `MERGE_ALLOWED: true` 的同时 exit 1 | 安全缺口：一份「仪器不可评估」的证据仍被标成可合入 | G1/G2/G6 的 `NOT_PROVEN` 现在把 PASS 降级为 `NOT_PROVEN(<该 G 项自身的原因>)` 且 `merge_allowed=false`；FAIL 仍映射 `NP-VOID`（不合并两种状态） | `checks/check.py`（`run_r84`） |
| P3 | pins 与冻结身份因 v7 变化 | 复验已把 `frozen_files`/`appendix_c`/`freeze_json` 从死配置变成活检查（G1.9/G1.10/G1.11） | 按实际变化的文件重钉；`thresholds.json` / `second_impl.py` 保持字节不变 | `checks/check-pins.json`、`freeze.json`、`FREEZE.md` |

---

## 2. P1：`rule_8` 的臂字符类 `[CF]` → `[ACF]`

### 2.1 事实链（逐条可机检）

- `performance.preregistration_v84.rule_8_commit_message`（`criteria.json:2374`）的 `arm` 分组原先只
  允许 `C` 或 `F`（字符类 `[CF]`）；全树只有这一处定义（另一处 `rule_3b_leg_ledger` 只是引用名）。
- `performance.scenarios[0]`（F1 json）与 `[1]`（F1 pb）的 `arms` 均为 `["A","C","F"]`；
  `legs_order_round1 = ["A","C","F","F","C","A"]`、`legs_order_round2 = ["F","C","A","A","C","F"]`
  ⇒ 每协议每轮 2 条 A 腿 ⇒ 两轮 × 两协议 = **8 条 A 腿**（84 腿的 **9.52%**）。
- A 臂不可删：`legs_order_*` 要求它；`performance.arm_environment_rules` 第 3 条要求把
  `PERI_SESSION_VALIDATION_LOCAL=0` 的实际观察写入 `leg.txt`；`void_conditions` 反向要求 C/F 臂
  不得出现该变量；Gate 0 的 `G0-2` 用 A 臂证明仪器有效（`validate_session ≈ 1.0/请求`）。
- 也不能把 A 腿的消息写成 `arm=C`：`G6.11` 会把消息里的 `arm` 与 `meta.json.arm` 比对
  （`check.py` 的 rule_8 分支），改消息只会把 G6.11 的失败原因从「不匹配正则」换成「与
  meta.json 不一致」。

### 2.2 影响面与 `index` 兼容性（每场景每臂每轮的腿数）

`rule_8` 的 `index` 组仍是 `[1-4]`。逐场景（`rounds = 2`）：

| 场景 | 协议 | arms | 每臂每轮腿数 | 取值来源 | index 需要 | 兼容 |
|---|---|---|---|---:|---|
| F1.select-1 | json-pipeline | A,C,F | 2 | `len(legs_order_round1)=6 / 3 臂` | 1–2 | ✔ |
| F1.select-1 | protobuf-pipeline | A,C,F | 2 | 同上 | 1–2 | ✔ |
| L1.list-20 | json-pipeline | C,F | 2 | `4 / 2` | 1–2 | ✔ |
| B1.batch-20 | json-pipeline | C,F | **4** | `gates.non_inferiority_latency.rule_b1.legs_per_arm_per_round = 4`（4 元素数组只是 interleave pattern，F-O1） | 1–4 | ✔（恰好触上界） |
| H1.content-20mb | json-cursor | C,F | 2 | `4 / 2` | 1–2 | ✔ |
| X1L.ladder | json-pipeline | C,F | 1 | `2 / 2` | 1 | ✔ |
| W1.insert | json-pipeline | C,F | 2 | `4 / 2` | 1–2 | ✔ |
| SOAK.c8 | json-pipeline | C,F | **0** | F-O2：本场景不产生腿（16 条 X1S 腿兼作 soak） | — | ✔（无腿即无 index） |
| X1S.c8-sustained | json-pipeline | C,F | **4** | `legs_per_arm_per_round = 4`，`legs_total = 16` | 1–4 | ✔（恰好触上界） |

合计 12+12+8+16+8+4+8+0+16 = **84** 腿；A 腿 4+4 = **8**。最大 index 需求 = 4 = `[1-4]` 的上界，
`[ACF]` 不改变任何 index 约束。

### 2.3 展开的 `rule_8`（v7，operative）

```
^r84-leg: leg_id=(?P<leg>[a-z0-9-]+) scenario=(?P<sc>[A-Za-z0-9._-]+) arm=(?P<arm>[ACF]) round=(?P<r>[12]) index=(?P<i>[1-4]) criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40})$
^r84-campaign: criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40}) legs=(?P<n>[0-9]+)$
```

注意 `leg_id` 仍是 `[a-z0-9-]+`：**腿目录名必须小写**（例如 `f1-json-r1-1-a`），而
`meta.json` / `leg.txt` / 消息里的 `arm=` 用大写 `A`/`C`/`F`。合成夹具原先把臂后缀写成大写，
v7 同批把 `checks/fixtures/make_campaign.py` 的腿目录后缀改为小写（否则任何 git campaign 都
必然过不了 G6.11）；`meta.json` 的 `arm` 不受影响。

---

## 3. P2：G 门 `NOT_PROVEN` 不再放行合入

### 3.1 冻结原文（逐字，`r84-criteria-delta.md` §10「G1–G7 失败时的判决映射」）

| 组 | 失败含义 | 映射 |
|---|---|---|
| G1 / G6 / G7b | 冻结钉、事前性、阈值清单不成立 ⇒ 证据链不可信 | 该腿 **void**（V12）→ 重跑 → 耗尽 ⇒ `NP-VOID`；若失败涉及 `thresholds.json` 本身 ⇒ 整个 campaign **checker 报错**（不得输出任何标签） |
| G2 | 腿清单/腿序/样本量不符 | 该腿 **void**（V11）→ 重跑 → 耗尽 ⇒ `NP-VOID` |
| G3 | 声明值与重算不符 | 该门 `NP-EFFICACY` |
| G4 | 决策过程实现错误 | **checker 报错**（不得输出标签） |
| G5 | 安全不变量被破 | **FAIL**（`fail_conditions[0]/[1]`），不可重跑 |
| G7 | legacy 自检失败 | **checker 不合格**（不得输出任何 r84 标签） |
| G8 | 报告不合规 | 阶段 D 的 D3 ⇒ `NP-REPORTING`（不覆盖 FAIL） |

同处另有 `verdict.merge_policy_override_v84.policy` 逐字：
「r84 中任何 NOT_PROVEN 一律不得合入；任何残留的『协调者批准即可合入』读法都被本条覆盖。」

### 3.2 原文没有规定 `NOT_PROVEN`，v7 按合入策略补全（显式 deviation）

上表只规定**失败**时的映射；它对「G 项**不可求值**（NOT_PROVEN）」没有一句话。原文因此存在一个
缝：G 项 `NOT_PROVEN` 既不触发 `NP-VOID`，也不影响 `merge_allowed`（后者只由 campaign 的
perf 标签推出），于是会出现「`VERDICT: PASS` + `MERGE_ALLOWED: true` + exit 1」的自相矛盾输出
（复验在无 git 历史的证据目录实测到）。

v7 按 `merge_policy_override_v84` 的「任何 NOT_PROVEN 一律不得合入」补全，并把两件事分开：

| G 项状态 | 含义 | v7 映射 | 是否新语义 |
|---|---|---|---|
| `FAIL` | 检查跑了且不成立 | 维持 v6：`NOT_PROVEN(NP-VOID)`（原文逐字） | 否 |
| `NOT_PROVEN` | 检查**没跑成**（缺仪器/缺数据源） | `NOT_PROVEN(<该 G 项自身的原因>)`，今天恒为 `NP-INSTRUMENT`；`merge_allowed=false` | **是**（原文未规定，v7 显式化） |
| campaign `FAIL` | 性能门 FAIL | 不降级、不改写：`FAIL` 已经阻断合入，也是更强的标签 | 否 |

`NP-VOID` 与 `NP-INSTRUMENT` 不合并：前者表示「槽位作废耗尽」，后者表示「仪器/采集缺失」，
把不可求值改写成 VOID 会掩盖证据链可用性问题。多个 G 项同时 `NOT_PROVEN` 时按冻结的
`statistics_v84.reason_priority` 取最小元。

**这是本轮要报给验证者的 deviation**：delta §10 的映射表没有覆盖 NOT_PROVEN，v7 的补全属于
「按合入策略的显式化」，不是原文转录。`checks/README.md` 的「G-series items and `MERGE_ALLOWED`
（v7）」一节逐字记录了同一说明。

---

## 4. P3：阈值清单血缘与冻结身份重钉

### 4.1 为什么 `G1.2b` 会因 v7 失配

`checks/thresholds.json` 里记着 `criteria_identity = {sha256: 424aded1…, lines: 6841, bytes: 397691}`
（v6 的 criteria）。`G1.2b` 原本要求它与**当前** `criteria.json` 逐字段相等。v7 改了
`criteria.json` 里的一个字符串（`+1 B`），但 `thresholds.json` 是**字节冻结件**（`G1.2` 钉
`1613697c…`）、本轮明令不得修改，两者必然失配。

v7 的处置是**声明血缘**而不是放宽比较：

- `freeze.json.thresholds_lineage.superseded_criteria_identities` 逐字声明被取代的身份
  `(424aded1…, 6841, 397691)`（v6）；
- `G1.2b` 接受「等于当前 criteria.json」**或**同时满足「逐字段等于血缘声明里的某一项」+「live
  criteria.json 就是 `freeze.json.merged_criteria` 钉住的那棵树」；其它任何不匹配仍是 `FAIL`。
  第二个条件让 G1.2b 保持为一个真实的钉：替换 criteria、改一个阈值、或追加一个空行都会让它 FAIL
  （与复验篡改矩阵的第 1/5/11 项一致），而「冻结的阈值清单 + 一次合法的一字符串修订」仍通过；
- 阈值本身的锚不受影响：`G1.7` 仍逐条比对 40 项阈值的 `criteria_line` 行号、该行字面与解析值，
  v7 没有移动任何阈值行（`rule_8` 在 `:2374`，40 项阈值在 `:2380–:2419`，同一行内 +1 字节不改变行号）。

### 4.2 重钉清单（只重钉「确实变了」的）

| 文件 | 字段 | v6 | v7 |
|---|---|---|---|
| `criteria.json` | sha256 / lines / bytes | `424aded1…` / 6,841 / 397,691 | `a31caaac…` / 6,841 / **397,692** |
| `criteria.json` | canonical sha256（sort_keys + 紧凑分隔符） | `946d5e31…` | `c14d972f…` |
| `r84-criteria-delta.md` | sha256 / lines / bytes | `b92cc3f7…` / 2,572 / 224,750 | `2f709827…` / 2,593 / 226,756 |
| delta 附录 C 块 | `block_sha256` | `9ddb3862…c633c8` | `d03e0993…f255a5d` |
| `FREEZE.md` | sha256 / lines / bytes | `0538a891…` / 1,040 / 71,072 | 见 `checks/check-pins.json` 与 §6 |
| `freeze.json` | sha256 / lines / bytes / `frozen_at_utc` | `67dc75c4…` / 352 / 17,748 / `2026-11-08T23:32:31Z` | 见 `checks/check-pins.json` 与 §6 |
| `v6-changelog.md`、`v6-changelog-corrigendum.md`、`make_r84_criteria.py` | 全部 | — | **未变**（`G1.9` 仍逐字节通过） |
| `checks/thresholds.json` | sha256 | `1613697c…` | **未变** |
| `checks/second_impl.py` | sha256 | `4160cd33…` | **未变** |
| 附录 C 的 `assertions_sha256` / `inline_thresholds_sha256` | canonical | `c22b7951…` / `bd1df483…` | **未变**（24 条断言与 40 项阈值逐字未动） |

`freeze.json` 其余字段：`inputs.r83_criteria.sha256 = 9e88918e…` **未变**；
`frozen_before_any_r84_leg` 仍为 `true`（冻结时仍 0 腿）；`leaf_counts`、`leaf_diff_r83_to_merged`、
`leaf_diff_v5_to_v6` **未变**（v7 只替换一个字符串值，叶子数与路径不变：标量 4,383 / 空容器 46 /
总 4,429；changed=23 added=388 deleted=6）；新增 `leaf_diff_v6_to_v7 = 1/0/0`。

### 4.3 两处易误读的表述（v7b 补记）

1. **`merge_version` 与 `statistics_v84.version` 为什么不对称**：本节只改 `rule_8`，附录 C 的
   `merge_version` 随之从 `r84-v6` 升到 `r84-v7`（合并清单的版本号），而
   `performance.statistics_v84.version` 保持 `r84-stats-v6`。两者不在同一层：前者标识「这份合并
   清单是第几版」，后者标识「统计口径是第几版」。v7 与 v7b 都没有改动任何阈值、样本量、估计量
   或检验，也没有获得改动统计口径的授权，所以后者不动。delta `:1712`、`FREEZE.md:4` /
   `:890-891`、`freeze.json` 已按此记录；本小节只是把它补进 changelog，避免「版本号不一致 =
   遗漏重钉」的误读。
2. **附录 C 块变化的原因不是只有 `rule_8`**：`appendix_c.block_sha256` 从 `9ddb3862…` 变为
   `d03e0993…`，因为 v6→v7 的 fenced block 有 **2 处叶子**变化——`merge_version`
   （`r84-v6`→`r84-v7`）与 `operations[17].value.rule_8_commit_message`（`[CF]`→`[ACF]`，
   即列表里第 18 条 op）。`assertions_sha256`（`c22b7951…`）与
   `inline_thresholds_sha256`（`bd1df483…`）均未变，24 条断言与 40 项阈值逐字未动。


---

## 5. 未改项（逐条）

- 40 项阈值、`checks/thresholds.json`（字节）、`checks/second_impl.py`（字节）。
- 样本量：F1 每臂 500、B1 每臂每轮 4×60=240、H1 每臂每轮 40、X1S 每腿 4,000（计时 3,200）。
- 统计口径：tm10 / percentile 线性插值 / leg-cluster bootstrap 2,000×seed 20261108 / Fisher。
- `arms`、`legs_order_round1/2`、`legs_per_arm_per_round`、场景清单、`rounds=2`。
- Gate 0-X1 与 Gate 0 的断言表达式（含 `G0-2` 的 A 臂 `validate_session ≈ 1.0/请求`）。
- 24 条 `post_merge_assertion`（canonical sha256 `c22b7951…` 未变）。
- `verdict_rules`、`merge_policy_override_v84`、`statistics_v84`（含 `version = "r84-stats-v6"`）。
- 文件命名、目录名、`round`/`title`/`kind`（F-O5 遗留：合并树仍写 `round = "R83"`，v7 未改）。

## 6. `frozen-facts.md` 与 `FO-rulings.md` 保留 v6 原文

`/private/tmp/r84-rulings/frozen-facts.md` 与 `/private/tmp/r84-rulings/FO-rulings.md` 是**历史证据**，
记录的是 v6 的判据文本与裁决。v7 **没有修改它们**，因此它们里面的 `rule_8` 仍是 `[CF]`。
两者的 sha256/lines 仍由 `checks/check-pins.json` 的 `owner_rulings` 块钉住、未变
（`5cd75455…` / 1,846 行；`b068dc26…` / 670 行）。任何「v7 的 `rule_8` 与裁决文档不一致」的观察
都应读作「v7 修订了判据、没有改写历史裁决」。

## 7. 复现命令

```bash
cd docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
B=/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json
PYTHONDONTWRITEBYTECODE=1 python3 -B make_r84_criteria.py --base "$B" --delta r84-criteria-delta.md --out /private/tmp/r84-gen-v7a.json
PYTHONDONTWRITEBYTECODE=1 python3 -B make_r84_criteria.py --base "$B" --delta r84-criteria-delta.md --out /private/tmp/r84-gen-v7b.json
shasum -a 256 criteria.json /private/tmp/r84-gen-v7a.json /private/tmp/r84-gen-v7b.json
# 三行相同：a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56
```

git 版合成 campaign（验收 G6.10/G6.11 用；84 腿，含 8 条 `arm=A`）：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/make_campaign_git.py /private/tmp/r84-v7-fixture
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --legs /private/tmp/r84-v7-fixture/legs \
    --criteria criteria.json --r83-root /private/tmp/r83-construction/wt
# 期望：G6.10/G6.11 PASS、六门 PASS、VERDICT: PASS、MERGE_ALLOWED: true、exit 0
# 负向对照：R84_LIE_ARM_LEG=f1-json-r1-1-a 重建 => G6.11 FAIL（message fields disagree with meta.json）
```

## 8. 未在本轮范围（记录为已知缺口，不修）

1. 「`thresholds.json` 本身失败 ⇒ checker 报错且不输出任何标签」仍未实现（当前输出
   `NOT_PROVEN`，不会误 PASS）。
2. `--json-out` 拒绝写入证据目录的行为发生在分析之后并借用 exit 1。
3. 篡改矩阵第 7 项（腿内 `summary.json.tm10`）仍 missed；该文件不是规范来源，规范值由 `G3.7` 覆盖。
4. `G6.5` 用文件 mtime 判「leg 文件不早于冻结」：合成夹具靠 `os.utime` 把 mtime 钉在首个
   `start_utc` 之后；真实 campaign 依赖包装器不复制旧文件。

---

## 9. v7b：合入判定收敛为单一来源（独立验证 B-1）

> 本节记录 v7 冻结之后、同一修订轮次内的第二处改动。**判据本体未动**：`criteria.json`、
> `r84-criteria-delta.md`、`checks/thresholds.json`、`checks/second_impl.py` 四个文件与 §4.2
> 记录的身份逐字节相同。改的是 checker 的合入判定、它的自测、以及因此必须重钉的
> `freeze.json` / `checks/check-pins.json`。

### 9.1 缺陷（验证编号 B-1）

v7 的 `checks/check.py` 里合入判定有两个独立来源：

- `run_r84` 计算 `merge_allowed = (perf_label[0] == "PASS")`，而 `perf_label` 只来自六门性能标签
  （`concurrency_x1` / `soak` / `non_inferiority_latency` / `write_w1` / `retention` /
  `non_inferiority_h1`）；
- `gate_mapping` 只把 **G1 / G2 / G6** 的 FAIL 与 NOT_PROVEN 折进 `perf_label`。

于是 G3、G5、G8 的失败不改变 verdict，只由进程退出码拦阻。以同一份合法的 84 腿 git campaign
（`checks/fixtures/make_campaign_git.py`，含 8 条 `arm=A`）为底，四个最小注入各自单独重放，
在 v7 上都得到 **`VERDICT: PASS` + `MERGE_ALLOWED: true` + exit 1**：

| # | 注入 | 触发的检查 | 冻结文本要求 |
|---|---|---|---|
| 1 | H1 腿插入一条 `phase=warmup` 的 502 记录（LEDGER `raw_sha256` 同步） | `G5.1` FAIL | `fail_conditions[0]`：任一腿 502 ⇒ **FAIL，不是 void** |
| 2 | L1 腿 `audit_chain.head_equals_tail=false`、`sequence_gap_count=2` | `G5.2` FAIL | `fail_conditions[1]`：审计链断裂 ⇒ **FAIL** |
| 3 | 两条腿 `metrics.after.platform.session_seats=3` | `G5.3` FAIL | delta §10 G5 行「⇒ FAIL」 |
| 4 | `perf-results.json` 的 `scenarios["F1.select-1\|json-pipeline"].rounds["1"].F_over_C_tm10` 改成 1.0 | `G3.7` FAIL | delta §10 G3 行「⇒ 该门 NP-EFFICACY」 |

**该缺陷在 v6 同样存在**（`gate_mapping` 自 v6 起只覆盖 G1/G2/G6），**不是 v7 引入**。但 v7 的
P3 标题与 §3.1 的映射表引用了 G3/G5，实现没有覆盖，文档也没有把残留登记为缺口——「文档承诺
大于实现」本身是一处必须修的偏差，v7b 一并修正。

### 9.2 修复：单一来源

```
merge_allowed := (最终 verdict == "PASS" 且 reasons 为空)
exit code      := 0 当且仅当 merge_allowed
```

- `merge_permitted(perf_label)` 是唯一判据，`report["merge_allowed"]`、`MERGE_ALLOWED:` 行与
  进程退出码都只读它；
- `gate_mapping` 的输入从「G1/G2/G6 的检查项」改为**全部已求值检查项**（`static + data`，含
  G1–G6 与附录 C 的 A01–A24），因此 G3/G5/G8 的失败必然进入 verdict；
- 删除了 `if label == "PASS" and all(s == "PASS" for s in statuses)` 这条与 verdict 无关的放行
  分支；`statuses` 只在出现 `ERROR` 时用来判 `EXIT_CHECKER_ERROR`。

### 9.3 逐门映射（delta §10 原文，逐条落点）

| 组 | 冻结映射（§10 逐字） | v7b 实现 | 检查项来源 |
|---|---|---|---|
| G1 / G6 / G7b | 该腿 void（V12）→ 重跑 → 耗尽 ⇒ `NP-VOID` | FAIL → `NOT_PROVEN(NP-VOID)` | `G1.*`、`G6.*`；G7b 无独立 item，其失败体现为 `G1.2`/`G1.7` |
| G2 | 该腿 void（V11）→ 重跑 → 耗尽 ⇒ `NP-VOID` | FAIL → `NOT_PROVEN(NP-VOID)` | `G2.*` |
| G3 | 该门 `NP-EFFICACY` | FAIL → `NOT_PROVEN(NP-EFFICACY)` | `G3.*` |
| G4 | **checker 报错**（不得输出标签） | FAIL → `raise CheckerError`，进程 exit 2，只打印 `VERDICT: CHECKER_ERROR`，不打印 `MERGE_ALLOWED` | `G4.*` |
| G5 | **FAIL**（`fail_conditions[0]/[1]`），不可重跑 | FAIL → `FAIL` | `G5.*` |
| G7 | legacy 自检失败 ⇒ **checker 不合格**（不得输出任何 r84 标签） | `--legacy-r83` 是独立入口：复现不出 FAIL 时 exit 1；它从不产生 r84 标签，campaign 模式不执行 G7 | `G7.*`（`legacy_r83`） |
| G8 | 阶段 D 的 D3 ⇒ `NP-REPORTING`（不覆盖 FAIL） | FAIL → `NOT_PROVEN(NP-REPORTING)`；当前 G8 注册为 `U-3` 未实现，故该分支**不可达**（见 §9.6） | `G8.*` |
| A01–A24 | 原文未覆盖（附录 C 的 post-merge assertions，不是 G 门） | FAIL → `NOT_PROVEN(NP-VOID)`（与 G1 同属证据链不可信）；NOT_PROVEN → 自身 NP 原因 | `A0x` |

「不覆盖 FAIL」按字面实现：硬 FAIL 分支（性能门 FAIL 或 G5 FAIL）在 G8 之前判定，所以 G8 的
`NP-REPORTING` 永远不会把已经成立的 FAIL 改写成 NOT_PROVEN。

### 9.4 确定性优先级（**v7b 显式化，不是原文转录**）

冻结原文只给「逐门」映射，没有规定「两门同时非 PASS 时取哪个标签」。v7b 定义如下两级，二者
来源不同、必须分开读：

**第一级：G 门 FAIL 产生的判决标签**（本节新定义）

```
G4 FAIL                                 → checker 报错（不产生标签）
硬 FAIL（性能门 FAIL 或 G5 FAIL）        → FAIL
G1/G2/G6/G7b/A 系列 FAIL                → NOT_PROVEN(NP-VOID)
G3 FAIL                                 → NOT_PROVEN(NP-EFFICACY)
G8 FAIL                                 → NOT_PROVEN(NP-REPORTING)
```

即 `FAIL > NP-VOID > NP-EFFICACY > NP-REPORTING`。理由：FAIL 是冻结文本里最强、且明确
「不可重跑」的标签；证据链不可信（void）比「某一门的声明不可复算」更根本；「报告首页不合规」
是阶段 D 的最后一环，不应盖过前面的实质失败。这与协调者建议的顺序一致。

**第二级：多个 NOT_PROVEN 原因并存**（沿用 v7 §3.2 与冻结的 `statistics_v84.reason_priority`）

`NOT_PROVEN(<reason>)` 的 reason 取 `min(原因集合, key=reason_priority.index)`，即
`NP-REPORTING > NP-VOID > NP-INSTRUMENT > NP-NOT-RUN > NP-TAIL > NP-EFFICACY`。这条**没有变**：
v7 已确立「多个 G 项同时 NOT_PROVEN 时按冻结的 reason_priority 取最小元」，v7b 不改。

两级的差别只在「谁先决定标签类型」：第一级决定「是 FAIL 还是哪一类 NP」，第二级只在同一类
（NOT_PROVEN）内部裁决原因。今天可观察到的差异是：`G3 FAIL + G6 NOT_PROVEN` → `NP-EFFICACY`
（第一级先命中 G3），而 `性能 NOT_PROVEN(NP-EFFICACY) + G6 NOT_PROVEN` → `NP-INSTRUMENT`
（第二级按冻结 priority）。两者都不可合入。

硬约束：任何非 PASS 组合都不产生 `MERGE_ALLOWED: true`、不 exit 0。

### 9.5 自测与验收

- `--self-test` 新增 `T23`–`T29`：G5 折叠（T23）、G3 折叠与 G1 抢占（T24）、G8 折叠与 G3 抢占
  （T25）、G4 抛 `CheckerError`（T26）、A 系列折叠与「G5+G1 组合」（T27）、硬 FAIL 支配
  （T28）、`merge_permitted` 单一来源（T29）。四件套合计 **PASS=84 / FAIL=0**（v7 为 77）。
- 合法 84 腿 git campaign 仍 `VERDICT: PASS` / `MERGE_ALLOWED: true` / exit 0（G6.10、G6.11、
  G1.9、G1.10、G1.11 全 PASS）。
- 两个反向对照（消息 `arm=A` 而 meta 改 `C`；消息 `arm=C` 而 meta 仍 `A`）均为
  `NOT_PROVEN(NP-VOID)` / `MERGE_ALLOWED: false` / exit 1。
- 四个注入的标签：502 → `FAIL`；审计链断裂 → `FAIL`；`session_seats=3` → `FAIL`；
  `tm10` 声明 1.0 → `NOT_PROVEN(NP-EFFICACY)`；均 `MERGE_ALLOWED: false`、exit 1。
- 组合态 G5 FAIL + G1 FAIL → `FAIL`（按 §9.4 第一级）。
- G4 报错路径：把 `criteria.json` 的 `statistics_v84.reason_reduction` 改空后
  `G4.4` FAIL → exit 2、`ERROR G4 …`、`VERDICT: CHECKER_ERROR`，输出里没有 `MERGE_ALLOWED`。
- `--legacy-r83` 仍 exit 0、13 项 PASS、十个数字与 X1 c16 `1134.22` 全部一致（容差 5e-5）。

### 9.6 残余缺口（如实登记，不当作已修好）

1. **`checks/check.py` 不被任何 pin 覆盖**：`check-pins.json.frozen_files` 只有 7 个根文件
   （`criteria.json`、`freeze.json`、`FREEZE.md`、`r84-criteria-delta.md`、两个 v6 changelog、
   `make_r84_criteria.py`），不含 `checks/**`。把 `thresholds.json` 或 `second_impl.py` 改掉会
   被 G1.2 / crosscheck 抓住，但**改 `check.py` 不会让任何检查转红**。
   缓解：`freeze.json.checker` 记录运行时 `check.py` 的 sha256/lines/bytes；后续每一份 r84 报告
   必须记录实际使用的 `check.py` sha256 并与该字段比对（v7b 已按新值重钉）。
2. **G8 未实现**（注册为 `U-3`）：`G8.*` 检查项在当前代码里不存在，§9.3 的 G8 行是为实现预留
   的映射；今天不可能出现 `G8 FAIL`，所以这条折叠**不可达**，不是「已验证」。报告首页检查一旦
   实现，必须直接接上本节的分支，不得另开路径。
3. **G7 只在 `--legacy-r83` 执行**：campaign 模式不运行 legacy 自检，所以「G7 失败 ⇒ checker
   不合格」由 legacy 模式的非零退出承担，而不是 campaign 的 verdict。两者不共享一条输出。
4. `thresholds.json` 自身的失败仍输出 `NOT_PROVEN` 而不是 checker 报错（§8 第 1 条，未变）。
5. 本节第一级优先级是 v7b 的新语义，冻结原文没有这段文字；下一轮修订若把优先级写入判据本体，
   应以本节为起点而不是重新发明。

### 9.7 复现

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
S=/private/tmp/r84-v7b-<suffix>            # 任意 scratch，不写进证据目录

# 合法 84 腿 git campaign
PYTHONDONTWRITEBYTECODE=1 python3 -B "$D/checks/fixtures/make_campaign_git.py" "$S/campaign"
PYTHONDONTWRITEBYTECODE=1 python3 -B "$D/checks/check.py" --legs "$S/campaign/legs" \
    --criteria "$D/criteria.json" --r83-root /private/tmp/r83-construction/wt
# 期望：VERDICT: PASS / MERGE_ALLOWED: true / exit 0

# 反向对照 1（消息 arm=A、meta 改 C）：改 meta.json 的 arm 后重跑 => G2.13/G6.11 FAIL
# 反向对照 2（消息 arm=C、meta 仍 A）：
PYTHONDONTWRITEBYTECODE=1 R84_LIE_ARM_LEG=f1-json-r1-1-a \
    python3 -B "$D/checks/fixtures/make_campaign_git.py" "$S/lie"
# 期望：VERDICT: NOT_PROVEN(NP-VOID) / MERGE_ALLOWED: false / exit 1

# 四个 B-1 注入：见本文件 §9.1 表格（各在 campaign 的独立副本上做，LEDGER raw_sha256 同步）
```

