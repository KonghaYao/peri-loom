DESIGN_VERDICT: FAIL
BLOCKERS: 2
ITEMS: 12
RELAXATIONS_FOUND: none
READY_TO_IMPLEMENT: no

---

# R84 rev13 判据修订设计 v3 —— 独立核验报告（verify3）

- 核验对象：`docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v3.md`
- 核验方式：**只读**。未改仓库任何字节；未起栈、未跑 Gate 0、未跑 campaign、未做任何性能测量；未运行 `rev12/legs/scripts/plan.py`；所有 Python 均 `PYTHONDONTWRITEBYTECODE=1 python3 -B`。
- 本报告不引用上一份 v2 核验报告的任何结论（仅把它当对照物，并核对了它的身份 sha256）。
- 下面每一条判决都由我**自己**打开设计文本 + 用仓库冻结物复算得出；文中每个数字都视为待证命题并已复算（少数标注「引用、不可复算」者除外）。

---

## 1. IDENTITY

### Check: 设计文件自身身份（sha256 / 行数 / 字节数）与 HEAD
**Command run:**
```
cd /private/tmp/r84-construction/wt
git rev-parse HEAD
F=docs/.../rev13-design/rev13-criteria-amendments-design-v3.md
shasum -a 256 "$F"; wc -l "$F"; wc -c "$F"
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "b=open('$F','rb').read(); print(len(b), b.count(b'\n'), len(b.splitlines()), b.endswith(b'\n'))"
```
**Output observed:**
```
14920ac5685efc740f1372e9985a437c33bf82f3
623b228976930cd94d23353a6600a8947c59fd95a142f42e0eaa8d405373c741  .../rev13-criteria-amendments-design-v3.md
    2355 .../rev13-criteria-amendments-design-v3.md
  182115 .../rev13-criteria-amendments-design-v3.md
bytes 182115
LF count 2355
lines(splitlines) 2355
ends with LF True
```
**Result: PASS** —— 与期望 `2,355 行 / 182,115 字节 / sha256 623b2289…c741` 完全一致；HEAD = `14920ac5…`（期望值）。

附带核对：设计自称的写入路径 `/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v3.md` 存在且**逐字节相同**（同 sha256 / 182,115 B / 2,355 行），因此「设计身份」不存在两份不一致的副本。

---

## 2. A13 TABLE（逐条判决）

### A13-1（BLK-1）：三处双向判决概率 + 一致性机检 + 可复算输入
**判决：部分落实（BLOCKER）**

**Command run:**
```
# ① P13-6′③ 冻结行逐字比较 + 长度 + sha256
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'EOF'
import hashlib
req = "EFFECTIVE SIZES: b1_samples_per_leg 60→480 (blocks 3→24); POWER two-way: zero-effect PASS 0.286→0.977; power@1.20 0.747→0.970"
design = "…（同字面量，逐字节取自设计行 871）…"
print(req==design); b=design.encode(); print(len(design), len(b), hashlib.sha256(b).hexdigest())
EOF

# ② R13-7 逐字句比较（对照裁决原文 v2verify 行 45）
python3 -c 's="该变更同时提高样本量与判决统计功效；不得表述为『仅收紧』。"; print(hashlib.sha256(s.encode()).hexdigest())'

# ⑤ 从 §5.1 输入重算 §5.2 表
python3 -  # CV60=0.168,k=4,inflation=1.10,sd=√2·(CV60·√(60/n)/√k)·1.10
```
**Output observed:**
```
equal to ruling-required literal: True
chars 125 bytes 133
sha256 caf293b4d1a73cd056dea86ea5af24a360f0b8245c7120ee285b0b9aef79b85b
（设计声称 caf293b4…79b85b、125 字符 / 133 B —— 一致）

sentence sha256 0b6534263ca2dde0f94c5da1ccf96f3cb78b20b80a6a204a9f680ac768599d15
design contains sentence: True
ruling contains sentence: True        ← 引号字符一致（『』U+300E/U+300F），未换字符

m  sd_log  FAIL1   FAIL2u  PASS1   PASS2   pw1.15 pw1.20 pw1.30 exp1.96sd
60 0.1307  0.2329  0.4115  0.2861  0.0819  0.633  0.747  0.899  1.2919
120 0.0924 0.1512  0.2795  0.5053  0.2553  0.685  0.827  0.965  1.1985
240 0.0653 0.0723  0.1394  0.7969  0.6350  0.752  0.909  0.995  1.1366
480 0.0462 0.0196  0.0387  0.9765  0.9536  0.832  0.970  1.000  1.0948
（三个敏感度输入复算：CV 0.168→0.9765/0.9702、0.1706→0.9730/0.9682、0.1909→0.9349/0.9513）
```
**设计位置与落实证据：**
- ① `P13-6′③` 冻结行：设计行 **868–872**，逐字等于 A13-1 要求的常量；sha256/长度自证与我的复算一致。
- ② `H-decisions.md` §8.0 的 R13-7 条目：设计行 **1565–1573**，含 `m: 60→480`、`blocks: 3→24`、`zero-effect PASS: 0.286→0.977（单轮）、0.082→0.954（两轮）`、`power@1.20: 0.747→0.970`，以及**逐字句**（设计行 1571，字节与裁决原文相同，含『仅收紧』的直角引号）。
- ③ `S13-5′` 保留：设计行 **635–639**。
- ④ 机检：`D13-1`（设计行 **641–645**）+ `S23`（设计行 **1798**）——缺一即 `CheckerError`、零新增 `NP-*`。**但见下「不成立点」。**
- ⑤ 输入与公式：设计行 **1265–1301**（`CV_leg(60)=0.168`、`k=4`、`inflation=1.10`、`alpha=0.05` 双侧 z=1.96 / 单侧 1.6449、`power_target=0.80`、`m_frozen/m_effective`、`sd_log(n)=√2·CV_leg(n)/√k·inflation`、`P(FAIL)`/`P(PASS)` 公式）。我据此**完整复现**了 §5.2 的 4 行 × 9 列每一位（见上表），并复现了 `0.2861/0.9765/0.7473/0.9702` → 三位小数 `0.286/0.977/0.747/0.970`。

**不成立点（BLOCKER 1）：S23③ 与设计自己的 S13-5′ 文本互相矛盾，按文本实现必然误红。**
- `S23③`（设计行 **1798**）要求「三处（**criteria S13-5′ 文本**、`power_disclosure.P13_6_LINE`、`H-decisions.md` 的 R13-7 条目）都含 **`0.286→0.977`** 与 **`0.747→0.970`**」。
- 设计行 **635–639** 给出的 S13-5′ 条款原文写的是「把零效应下的 PASS 概率从 **0.286** 抬到 **0.977**，把 1.20 倍真实回归的检出率从 **0.747** 抬到 **0.970**」——**不含**箭头子串。
- 设计行 **910** 明确「S13-5′ 现有文本保留」，设计行 **930** 的 `T-D1c` 更把「把 S13-5′ 的 `0.747→0.970` 改成 `0.747→0.965`」当作可执行构造——而该子串在指定文本里根本不存在。
- 我也检查了「criteria S13-5′ 是否可能通过内嵌 §5.2 表间接含箭头串」：§5.2 表用的是 `0.2861 / 0.0819`、`0.9765 / 0.9536`、`0.970` 这种分列写法，同样不含 `0.286→0.977`。
- 结论：按设计文本把 S13-5′ 写进 `criteria.revision_11`，`S23③` 是 fail-closed 的 `CheckerError`，**冻结必然被自己的新机检卡住**；要冻结就得临时修改设计（改 S13-5′ 文本或松 S23③），这正是「设计不足以支撑据此实现并冻结」。

> 注：A13-1 第 2 条我只判定裁决原文要求的**逐字句**；设计用的引号字符与裁决完全一致（『仅收紧』），因此**不构成** ITEM。

---

### A13-2（BLK-2）：Gate 0-B1 producer 派生 + 三处登记 + 审计扩面 + 24 块重采 + 合成用例
**判决：部分落实（BLOCKER）**

**Command run / Output observed（逐项）：**
```
# producer 现状
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "... gate0_b1.py sha/lines/bytes ..."
gate0_b1.py sha 5cc1d3c7d230a48bf1bf5c7be7bd6aedb9452cbc6ac591cdb7cb1dc824980c1b
bytes 6484 splitlines 130
38 BLOCKS = 3 / 39 BLOCK_SAMPLES = 20 / 41 SAMPLES = BLOCKS * BLOCK_SAMPLES
79 pacing = {"blocks": BLOCKS, "block_samples": BLOCK_SAMPLES, ...
121 print(json.dumps({"runs": [{"run":…, "raw_rows":…, "pauses": len(r["pacing"]["pause_observed"]), …

# literal-consumer 实测枚举（tokenize，丢 COMMENT / 独立 STRING）
=== integer 60/240 in code tokens ===
('aggregate_selfcheck.py', 111, '60')
('check_invariants.py', 30, '60')
('leglib.py', 372, '60')
('legrun.py', 53, '60')
=== name hits ===（节选完整 19 条）
check_invariants.py 26,49 EXPECTED_SAMPLES
gate0_b1.py 38 BLOCKS; 39 BLOCK_SAMPLES; 41 SAMPLES; 41 BLOCKS; 41 BLOCK_SAMPLES;
            61 SAMPLES; 62 BLOCK_SAMPLES; 70 BLOCKS; 71 BLOCK_SAMPLES ×2; 79 BLOCKS; 79 BLOCK_SAMPLES
legrun.py 49 SAMPLES; 68 B1_PACING_BLOCKS; 265 SAMPLES; 267 SAMPLES
```
**设计位置与落实证据：**
1. **派生**：设计行 **741**（P4）`SAMPLES, BLOCKS = leglib.effective_b1()`（480, 24）；`BLOCK_SAMPLES=20`、`BLOCK_PAUSE_SECONDS=2.0` 保留；`leglib.effective_b1()` 的规范实现见设计行 **746–768**（fail-closed，不硬编码 480/24）。设计行 **697–699** 的 `derived_blocks` 与 `assertions`（`==480`/`==24`/`==blocks*20`）齐全。
2. **三处登记**：§2.4.3 的 **P4**（行 741，标注「Gate 0-B1 producer」）、§6.1 文件表（行 **1396**，同一标注）、§8.2 第 15 行（行 **1694**，同一标注）；另有 §9.2 `V-20`（行 **1767**）。设计行 **946–948** 显式把 v2 的 §7.1/§9.2/P1–P4 映射到 §6.1/§8.2/§2.4.3。**三处（实为四处）均落实。**
3. **审计扩面**：设计行 **949–968**（`tokenize` 扫描 `check.py` + `legs/scripts/*.py`、目标 A/B/C、逐条 `file:line`、允许清单、fail-closed）+ 附录 **C-6**（行 2214–2242）的完整枚举脚本与输出。我独立跑同一枚举，**输出与 C-6 逐条一致**（见上）。
4. **24 块重采 / C1 期望 23**：设计行 **726**（C1）、**972–973**、**1528**（§6.5「必须用 §6.1 的派生 producer 重采 3 条腿（24 块 / 23 停顿）」）。
5. **合成用例**：设计行 **802** `T-B3e`（三条独立转红路径）+ **981–984** `T-B3e-1/2/3/4`（静态 AST、动态导入、端到端报文、清单命中）。

**不成立点（BLOCKER 2）：`literal_consumers.json` 的「允许清单」在四处被定义成四个不同集合，fail-closed 审计无法同时满足。**
- 扫描规则（设计行 **953–954**）：「目标 B：名字 `SAMPLES`/`BLOCKS`/`EXPECTED_SAMPLES`/`B1_PACING_BLOCKS`/`BLOCK_SAMPLES`/`block_samples` 的**每次出现（读或写）**」。
- 实测命中：**19 处名字出现 + 4 处整数字面量**（见上）。`§3.2` 允许清单表（设计行 **958–968**）只有 **9 行**，且其中 `legrun.py:53`/`check_invariants.py:30` 是字面量行、不是名字出现行；未覆盖 `check_invariants.py:26,49`、`gate0_b1.py:61,62,70,71(×2),79`、`legrun.py:49,265,267`。
- `§2.4.3` 的 `literal_consumers` 数组（设计行 **703–718**）是 **14 条**，但粒度为「符号 + 站点（函数名）」，其中 7 条是 `check.py` 的站点，**没有 `file:line`**。
- `P-18`（设计行 **1741**）写「其条目集合 == **§3.2 表格的 14 行**」——而 §3.2 的表只有 **9 行**；14 是 §2.4.3 数组的条数。该断言自相矛盾。
```
# 复算
§3.2 allow-list rows = 9
§2.4.3 literal_consumers array entries = 14
C-6 tokenize hits = 19 name occurrences (+4 literal)
```
- 后果：按「每次出现」实现 `S21②`（命中集合 == `literal_consumers.json`，未登记即 FAIL）会红在**必须存在**的 producer 代码上；把 19 处都登记则 `P-18` 必红。A13-2(3) 要求「逐条 `file:line` + 允许/禁止 + 允许清单 + fail-closed」，设计给出的三次定义互不兼容，冻结期必然误红。

> 附：`aggregate.py:72` 是 **docstring**，而扫描规则明确「丢弃 `COMMENT` 与独立 `STRING`（docstring）」，把它放进允许清单表本身也说明该表混了两类东西（散文要求 vs 代码命中）。这一条列入 ITEM-11。

---

### A13-3（BLK-3）：PMI 的 P1 收窄 + 三条删除 + P1′ + 允许路径 + 4 用例
**判决：落实成立**

**设计位置：**
- P1 改写为中断时刻快照：设计行 **496–510**（`PROVENANCE.json` 必备字段清单、中断时刻 `leg_dir_file_count==0` 且用整目录副本 + `.empty-dir-marker` 可重算、该尝试无 `raw.jsonl`、`created_at` 与首条审计 ≤5 s 互证）。
- 删除三条：设计行 **1000**（「删除三条：包内 `legs/<slot>/` 文件数 = 0、`git ls-files legs/<slot>/**` 为空、LEDGER 无该 slot 行」）；`grep -n "git ls-files"` 显示该三句只出现在 §3.3 的「v2 事实/删除」叙述（行 31/989/992/1000），**§2.3.2 的 P1 正文里不再出现**。
- P1′：设计行 **536–542**（LEDGER 恰好一行且 `rerun_index == meta.json.rerun_index`；`rerun_index == len(void_attempts)`；`void_attempts` 不含 PMI）。
- 机器后果：设计行 **544–555**（「合法 PMI + 同槽位重跑」= 允许路径、`NP-*` 否；只有快照自相矛盾/超限才记**既有** `NP-INSTRUMENT`）；注入点精确到函数 `phase_d(instrument_reasons=())` 并给出代码（行 **556–570**），且论证「不可能把 FAIL 变成 NP」。
- 禁止性条款：设计行 **490–492**（`I13-6″` 逐字）+ §7.0 的 A13-3 条目（行 **1590–1594**，含「不得把 PMI 之后按 I13-1′ 正常重跑读成『证据伪造 ⇒ FAIL』」）。
- 4 条合成用例：设计行 **581–588**（T-PMI-1…4，含「无任何 `NP-*`；无 FAIL」）。

**我自己复核的事实基础：**
```
rev12/legs/h1-json-cursor-f-r2-1: rerun_index=0 void_attempts=[] ; LEDGER 该 slot 1 行
该目录文件数 = 6（find -mindepth 1 与 git ls-tree 都是 6）
```
即「P1 要求 0 文件」与「终局腿目录非空」确实互斥，A13-3 要纠正的矛盾**真实存在**（数量口径见 ITEM-9）。

**Result: PASS**（P1/P1′/机器后果/禁止条款/4 用例逐项在位，且不新增 `NP-*`）

---

### A13-4：`supersedes_freeze_sha256` 取值纠正 + 机检
**判决：落实成立**

**Command run / Output observed:**
```
shasum -a 256 rev12/freeze.txt rev12/freeze.json rev11/freeze.txt
a21a250b0ca0474f254d50e0df112911c15d3d1354b9a5649d5442d0ac2cf8c0  rev12/freeze.txt
f70b59f4e2a2a48f5c752a43a93e74a34fe9b6f5ab681245cb91c31a5ea33e4e  rev12/freeze.json
2bdbda18c3e4a83fee3ffbc7e91af06db24478053164a35f223c917adf9966ef  rev11/freeze.txt

grep 'supersedes' rev12/freeze.txt
supersedes_revision=11
supersedes_freeze_sha256=2bdbda18…   ← 正是 rev11/freeze.txt 自己的 sha（指向上一纪元同名冻结件）
freeze_commit=068b66e20100697aa5250fac876071bed7241121

git cat-file -t 068b66e2… → commit ; git cat-file -t e1cf61d9 → commit
e1cf61d9… docs(r84-rev12)：包文件（package 段，package_commit=null）
```
**设计位置：** `freeze.txt` 块设计行 **1467–1471**（`supersedes_freeze_sha256=a21a250b…`、`supersedes_freeze_commit=068b66e2…`、`supersedes_package_commit=e1cf61d9…`、`supersedes_revision=12`）；身份表设计行 **143–144**；机检 `S24` 设计行 **1799**（「必须等于被引用文件的实际 sha256，否则 `CheckerError`」）+ `P-19`（行 1742）+ `V-22`（行 1769，「把值改回 `2bdbda18…` 会让 S24 转红」）。

**Result: PASS**（两个 sha256 与我现算一致；commit 可解析；语义「指向上一纪元同名冻结件」与实际 `supersedes` 链一致）

---

### A13-5：删除 240 下限 + 三条断言 + T-B3d 不误红 + 其余 240 逐处说明
**判决：落实成立（附 ITEM-3/4）**

**设计位置：**
- 删除：设计行 **594–598**（「只允许 480」，明写「A13-5 删除了 v2 的『下限 240』与 `{240,480}`」）、**791–792**（降级「不得改用 240 或任何其它中间值」）。
- 三条硬断言：设计行 **604**（`effective_samples == 480`、`derived_blocks == 24`、`blocks == effective_samples // 20`）；`S21①`（行 **1796**）、`P-8`（行 **1731**）重复同一组。
- T-B3d：设计行 **801**（240 与 60 都必须被拒，且明写「本用例不因『240 合法』而误红」）。
- 保留的 240 逐处说明：设计行 **1064–1074** 的 5 类清单（冻结散文 3 处、§5.2 诊断行、§3.5/§0.2 历史引用）。

**Result: PASS**（核心要求全部落实）；证据缺陷见 ITEM-3（「共 5 处 / 除上表外不保留任何 240 字样」按字面计数为假）与 ITEM-4（「不参与判定」措辞不精确）。

---

### A13-6：24 块实测 `sd_log` 不作冻结前置 + 两处披露
**判决：落实成立**

**设计位置：**
- `§0.5(2)`：设计行 **104–111**（逐字写明「基于 rev12 3 块窗口的输入外推得到的推导值，**未在 24 块形状下重测**」、「该 0.0462 也是外推值」、「判决阈值不变」、「Gate 0-B1 的 24 块重采只用于机制核验…**不是功率输入**」）。
- `§7.0`（= v2 §8.0 等价章节，设计行 **1555** 标题显式声明等价）：`A13-6（外推性质）` 条目设计行 **1605–1607**。
- 不列为冻结前置、不改门槛：设计行 **1080–1085**；`power_model.measured == false` / `extrapolated_from == "rev12 3-block window (m=60)"` 见 `S23⑤`（行 1798）与 **1430–1432**。
- 报告不得写成实测：设计行 **1083–1084**（P13-4′ 新增禁写句式 `sd_log 实测为 0.0462`）。

**Result: PASS**（两处披露齐备，且机器断言把「measured=false」钉住）

---

### A13-7：T-B5b 改「回放 (a) + 锚键」+ 字段不存在说明 + 负向 fail-closed
**判决：落实成立**

**设计位置：** 设计行 **1096–1118**（T-B5b 改为「回放 (a) + 锚键」；明列 `masked_bytes`/`span_count`/`span_keys`/`mask_spec_id` 在 rev12 产物中**不存在**；新增 `T-B5g` 抛 `ReplayNotAvailable("masked_bytes absent")`，并断言 (i) 异常匹配 (ii) 该腿判 `bad` (iii) 整体非全绿）。§9.2 的 `T-B5b` 行（设计行 **1796** 附近，§9.2 表在 1748–1769）与 B13-3′ 锚键（行 **369** 起）。

**我自己复算「20 红 / 64 绿」：**
```
per-key: B1 0/16 red, F1json 0/12, F1pb 12/12 red, H1 0/8, L1 0/8, W1 8/8 red,
         X1L 0/4, X1S 0/16（锚到 F1-json 的 raw 参考 sha f6d31683…，16/16 命中）
TOTAL red 20 green 64
W1 probe sha 3d5df960… vs 其 raw 参考 afc1da6a…（probe bytes 252 vs masked 242）
```
**Result: PASS**（20/64 与设计一致；字段缺失与 fail-closed 负向测试落到具体异常）

---

### A13-8：§1.3(a) 分单位（按腿 / 按 key）
**判决：落实成立**

**设计位置：** 表头设计行 **194**（列名分别是「probe 采样里 `masked_sha256` 的**每腿**去重个数」与「**按 key 计**（= Σ 腿）」）+ 脚注设计行 **205–208**（明写「不得把每腿值填进 key 级列（v2 的缺陷）」，F1pb 每腿 3、12 腿键级 36、其余每腿 1、键级合计 108）。

**我自己从冻结物复算：**
```
B1.batch-20|json-pipeline       legs=16 per_leg_distinct=[1] key_level_sum=16
F1.select-1|json-pipeline       legs=12 per_leg_distinct=[1] key_level_sum=12
F1.select-1|protobuf-pipeline   legs=12 per_leg_distinct=[3] key_level_sum=36   ← excl=[]
H1.content-20mb|json-cursor     legs=8  per_leg_distinct=[1] key_level_sum=8
L1.list-20|json-pipeline        legs=8  per_leg_distinct=[1] key_level_sum=8
W1.insert|json-pipeline         legs=8  per_leg_distinct=[1] key_level_sum=8
X1L.ladder|json-pipeline        legs=4  per_leg_distinct=[1] key_level_sum=4
X1S.c8-sustained|json-pipeline  legs=16 per_leg_distinct=[1] key_level_sum=16
合计 16+12+36+8+8+8+4+16 = 108
```
**Result: PASS**（3 / 36 / 1 / 108 与仓库冻结物逐项一致）

---

### A13-9：身份表补裁决件「69 换行 / 5,167 B / sha256 2eff0acf…」
**判决：落实成立（附 ITEM-1）**

**Command run / Output observed:**
```
shasum -a 256 round-r84-rev13-ruling.md
2eff0acf4f5f73e189470231cb4b416116a5fd06d830b7b952e093254fa4b3fb  …/round-r84-rev13-ruling.md
python3 -c "b=open(...).read(); print(len(b), b.count(b'\n'), len(b.splitlines()), b.endswith(b'\n'))"
bytes 5167
LF count 69
splitlines 69
ends LF True
wc -l → 69
```
**设计位置：** 身份表设计行 **158**：`2eff0acf…` / **69 个换行 / 5,167 B**。
**Result: PASS**（三个必需值全部正确且可复算）。
**但附 ITEM-1**：同一行的括号注释「（`wc -l` 报 70，因末行无换行）」与事实相反——文件**以 LF 结尾**，`wc -l` 报 **69**；§1.1 的更正说明（设计行 166–168）重复了同一错误。设计承诺「v3 一律写 69 换行 / 5,167 B / sha256」，主体正确，故只记 ITEM。

---

### A13-10：§2.3.5（实为 §2.4.4）报文纠正 + 与脚本实际格式对拍
**判决：落实成立（附 ITEM-2）**

**我自己读代码判定谁产生报文：**
```
grep -n "pauses observed" rev12/checks/check.py
1345:  problems.append("%s: %d pauses observed, expected %d"
5219:  problems.append("%s: %d pause(s) observed, expected %d"      ← G2.15，措辞不同
1242:  def gate0_frame_check(src, ev_dir, legs_dir, scenario)      ← 报文在这里产生
```
`gate0_b1.py` **不打印**该失败报文；它打印的是
```
121: print(json.dumps({"runs": [{"run":…, "raw_rows":…, "pauses": len(r["pacing"]["pause_observed"]), "timed_seconds": …}], "manifest": …}))
```
即报文的真正 producer 是 `check.py` 的 `gate0_frame_check`（期望值 = `src.perf["b1_pacing"]["schedule"]["blocks"] - 1`）。设计在附录 E-1（行 **2310**）**正确地**指出了这一点，并给出「两侧同时核验」的最小替代（producer 侧 `len(pause_observed)==23` + consumer 侧格式串渲染）。

**设计位置：** 失败模式表设计行 **773–785**（报文 `<run>: 2 pauses observed, expected 23`，并同时标注 G2.15 是 `pause(s)`）；`S21④`（行 **1796**）用 `GATE0_B1_PAUSE_FMT % (name,2,23)` 与 `gate0_frame_check` 的**实测渲染**逐字比对（不是只对手写文本），并断言该格式串在 `check.py` 出现 1 次；`T-M1` 负例（行 **1165**）。
**Result: PASS**（报文正确、producer 判定正确、对拍方式可机检）。

**附 ITEM-2**：设计引用的行号错了——`check.py:1340-1343`、`check.py:1341-1342`（设计行 1138/1151）实际是 **1345**；`check.py:5212-5213`（设计行 1152）实际是 **5219**。由于 S21④ 以渲染为准、不依赖行号，不阻断实现。

---

### A13-11：`mask_declared` 规范形 + 机检按规范形
**判决：落实成立**

**设计位置：** `B13-2′` 设计行 **350–367**：
```
JSON 侧   mask_declared.json      = [{key, value_kind, replacement_bytes}, …]   # 集合语义，忽略顺序
protobuf  mask_declared.protobuf  = [{field, name, wire_type, replacement_bytes}, …]
(i) 键名集合相等 (ii) 每键 value_kind / replacement_bytes 逐字节相等（protobuf 另比 wire_type）
(iii) 顺序不参与比较 (iv) 禁止与 criteria 的 masked_keys/masked_fields 做字符串直比
```
`S25`（行 **1800**）：「按**规范形**比较…**禁止**用 `json.dumps` 字符串直比（实现须调用 `canonical_mask_declared()`）」；`G5.12` 用同一函数（行 **1177**）；负例 `T-B5d`（行 1183）覆盖 `mask_declared=[]`。
**Result: PASS**

---

### A13-12：soak 仍 FAIL + `GATE`/`ATTRIBUTION` 两行 + 指名 C 臂 + 不改判决 + 零新增 NP
**判决：落实成立（附 ITEM-8）**

**Command run / Output observed（冻结物）：**
```
rev12-run/campaign/checker.json: verdict=FAIL merge_allowed=False gates.soak.label=FAIL
自算（按 check.py 冻结估计量 x1s_windows / x1s_e3 / _tp_leg）：
r1 C: E1=0.9971 E2=1.0085 E3=0.9267   r1 F: E1=1.0942 E2=1.1277 E3=1.0728   F/C R=1.0820
r2 C: E1=0.8969 E2=0.9641 E3=0.8557   r2 F: E1=1.0714 E2=1.0983 E3=1.0448   F/C R=1.1968
⇒ 唯一越界单元 = r2 C 臂 E1=0.8969 / E3=0.8557（均 <0.90）；F 臂四估计量全 ≥0.90
```
**设计位置：** `K13-5′` 设计行 **815–826**（第 4 条「报告必须并列两行…`ATTRIBUTION` 必须写『**唯一越界单元为 C 臂 E1 0.8969 / E3 0.8557**』」；第 5 条「`GATE soak = FAIL` 与 rev12 逐字相同；零新增 `NP-*`」）；`P13-5′` 设计行 **860–864**；§7.0 的 A13-12 条目设计行 **1596–1599**；`V-12`（行 1759）、`T-S1`、`R-7`。
**Result: PASS**（标签仍 FAIL、两行并列、三个数字与我的复算逐位一致、归属不改判决）。
**附 ITEM-8**：附录 E-3（行 2312）把该字面量改成「条件常量」（仅在计算出的归属等于 rev12 形态时逐字出现）——这是对裁决的一处解释性细化，不改标签/阈值，但属未请求的措辞调整。

---

### A13-13：`revision_11` 内嵌处附「配方未唯一化」+ 区间与来源
**判决：落实成立**

**设计位置：** `K13-5′` 设计行 **816–820**（内嵌「两轮非 PASS 概率 ≈0.69–0.75（0.686 / 0.754）；真实 10% 衰减检出 ≈0.71–0.72（0.707 / 0.724）」，并写「**配方未唯一化**…本节给出的是**区间**而非点值；**不得**宣称可唯一复现」）；§5.5 设计行 **1359–1367**（逐行给来源：v1 MC / v1 核验 MC）；§7.0 的 A13-13 条目设计行 **1601–1603**；`S23⑥`（行 1798）「若 `revision_11` 出现『唯一可复现』⇒ FAIL」。
**Result: PASS**（区间、来源、禁止性断言三者齐备；区间数字为引用值，不可由我复算——见 §7 UNABLE_TO_VERIFY）。

---

### A13 汇总

| 编号 | 判决 | 阻断？ |
|---|---|---|
| A13-1 | **部分落实** | **是（BLOCKER 1：S23③ 与 S13-5′ 文本互斥）** |
| A13-2 | **部分落实** | **是（BLOCKER 2：允许清单 9/14/19 三套定义互相矛盾，P-18 还写错行数）** |
| A13-3 | 落实成立 | 否 |
| A13-4 | 落实成立 | 否 |
| A13-5 | 落实成立 | 否（ITEM-3/4） |
| A13-6 | 落实成立 | 否 |
| A13-7 | 落实成立 | 否 |
| A13-8 | 落实成立 | 否 |
| A13-9 | 落实成立 | 否（ITEM-1） |
| A13-10 | 落实成立 | 否（ITEM-2） |
| A13-11 | 落实成立 | 否 |
| A13-12 | 落实成立 | 否（ITEM-8） |
| A13-13 | 落实成立 | 否 |

---

## 3. INVARIANTS（A13-15 第 8 条）

### Check A1：`criteria.json` 前 424,455 字节
**Command run:**
```
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import hashlib; b=open('rev12/criteria.json','rb').read()
print(len(b), hashlib.sha256(b).hexdigest())
print(hashlib.sha256(b[:424455]).hexdigest(), b[:424455].count(b'\n'), repr(b[424455:424456]))"
```
**Output observed:**
```
432839 f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff
cf1eb46ad4cffa8b0e5058940bc79e62e7d8269a0542c53684adf304218d81e 7263 b','
```
**Result: PASS** —— 前缀 sha256 等于要求值；7,263 个 LF；偏移 424,455 处是分隔符 `,`；设计行 48/134/1491/1883/2053 的五处 64 位常量也全部等于该值（我用正则逐处比对，无一处偏差）。

### Check A2：`criteria.json` 第 2422–2461 行（40 行，含尾 LF）
**Command run:**
```
python3 -B -c "
b=open('rev12/criteria.json','rb').read(); L=b.split(b'\n')
seg=b'\n'.join(L[2421:2461])+b'\n'
print(hashlib.sha256(seg).hexdigest(), len(seg))
print(hashlib.sha256(seg[:-1]).hexdigest(), len(seg[:-1]))
start=len(b'\n'.join(L[:2421]))+1; print(start, start+len(seg))"
```
**Output observed:**
```
9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff 1246
6d295a836f87fa9df9132cfd7e0f7eee87d46bfce151fa77f22898adafb5978f 1245
150631 151877
```
**Result: PASS** —— 含尾 LF 为 `9411e6e1…` / **1,246 B**；去尾 LF 为 `6d295a83…` / 1,245 B（设计行 51 的两个值都正确）；字节区间 `[150631,151877)` 完全落在 A1 内（设计行 52 的推论成立：A1 ⇒ A2）。

### Check A3：`check.py:122` 的 `NP_IDS`（8 项）与 `reason_priority` / `gate_reason_closure` 镜像
**Command run:**
```
sed -n '110,140p' rev12/checks/check.py
python3 -B -c "
import json; st=json.load(open('rev12/criteria.json'))['performance']['statistics_v84']
print(st['reason_priority']); print(list(st['gate_reason_closure']));
[print(k, len(v), sorted(v)) for k,v in st['gate_reason_closure'].items()]"
```
**Output observed:**
```
122: NP_IDS = (NP_REPORTING, NP_VOID, NP_PLATFORM, NP_BYTE, NP_INSTRUMENT, NP_NOT_RUN, NP_TAIL, NP_EFFICACY)
['NP-REPORTING','NP-VOID','NP-PLATFORM','NP-BYTE','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-EFFICACY']  len 8
['concurrency_x1','non_inferiority_latency','soak','non_inferiority_h1']
concurrency_x1 5 ['NP-EFFICACY','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-VOID']
non_inferiority_latency 7 ['NP-BYTE','NP-EFFICACY','NP-INSTRUMENT','NP-NOT-RUN','NP-PLATFORM','NP-TAIL','NP-VOID']
soak 3 ['NP-INSTRUMENT','NP-NOT-RUN','NP-VOID']
non_inferiority_h1 6 ['NP-BYTE','NP-EFFICACY','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-VOID']
```
**Result: PASS** —— `NP_IDS` 仍 8 项、顺序与 `reason_priority` 逐项相同；四个门的 reason 集合与设计行 55–57 声明的 5/7/3/6 一致。设计全文未新增任何 `NP-*` 标识符（只出现既有 8 个 + `NP-FRAME` 的「不批准/删除」叙述），与「零新增 `NP-*`」相符。

---

## 4. SCOPE_GATE（A13-17）

### 判定：**成立（无未授权的实体性夹带）**
设计 §0.6（行 117–123）与附录 D（行 2285–2300）把「范围外提案」单列并标注「未获授权、不得随 v3 冻结」，共 8 条（D-1 x1s 腿 4→8、D-2 comparisons 3→10、D-3 用实测 sd_log 反推功率表、D-4 frame 门控、D-5 mtime、D-6 BLOCK_SAMPLES 可配、D-7 改冻结字面量、D-8 追认 rev12 PMI）。这些确实是越界项，且**没有**被正文当作结论引用。

### 我认定的「范围外 / 需单独裁决」内容（设计已单列）
- D-1…D-8（附录 D）；
- 附录 E 的 E-1…E-3（表述精度，不改判决）；
- 未闭合项 F-1…F-13（披露，不是判据）。

### 两条“新发现”的必要性裁定
**(a) `selfcheck.py` 是否真的已占用 S15–S20 → 新增编号是否必须用 S21–S25？——是，属必要修正。**
```
grep -o '"S[0-9]\+"' rev12/scripts/selfcheck.py | sort -u -V
"S1" … "S14" "S15" "S16" "S17" "S18" "S19" "S20"          ← S1–S20 全部占用
grep -n "S15\|S16\|…" → 415 S15 身份 diff / 448 S16 INHERITANCE / 473 S17 replay-expectations /
                          485 S18 deliverables / 507 S19 design tables / 538 S20 V18 matrix
grep -nE 'add\("S2[1-9]' rev12/scripts/selfcheck.py → 无输出（exit 1）
```
设计行 **42/916–922** 的描述与代码逐条吻合。v2 反复写「新增 S15」会直接落到既有 S15 ⇒ 这是**可实施性所必需**的编号修正，不是新判据。

**(b) 冻结前缀里 `rule_b1.gate_sample_set` 的「4 x 60 = 240」与 `statistics.tm10` 的「floor(0.10*240)=24」在 m=480 下是否过期，以及 S13-1′.c 是否确实不改动任何冻结字面量？——是，且 S13-1′.c 不改字面量。**
```
check.py:445-452
def trimmed_mean(values, trim_fraction=0.10):
    vals = sorted(values); n = len(vals)
    k = int(math.floor(trim_fraction * n))      ← 判定式按实际 n 现算，不读字面量 24
    mid = vals[k:n - k]
→ n=480×4=1,920 ⇒ k=192、中间 1,536（设计行 622 的算式正确）
```
但必须指出：**`check.py:2385–2391`（G3.5）是静态锚**，要求 criteria 的 `tm10_definition` 行**仍包含** `"floor(0.10*240)=24"` 与 `"192"`。因此「这三处散文**不参与判定**」（设计行 43、618–623）在措辞上过强——它们不参与 **B1 统计量求值**，但确实被 G3.5 静态断言。设计坚持「三处字面量逐字节不改」，功能上无冲突，故此条记为 **ITEM-4**，不阻断。

---

## 5. UNIMPLEMENTABLE（不可实施 / 自相矛盾清单）

我逐条检查了：每个 S/T/V/R/P 编号是否给出可执行输入、期望与失败信号；每条常量/行号/字段是否能在冻结物上定位；每条机检的判据是否与设计自己的规范文本相容。

**阻断级（计入 BLOCKERS）：**
1. **S23③ × S13-5′（A13-1）**：`S23③` 要求 criteria 的 S13-5′ 文本含 `0.286→0.977` / `0.747→0.970`；同设计给出的 S13-5′ 原文（行 635–639）只有「从 0.286 抬到 0.977 / 从 0.747 抬到 0.970」；`T-D1c`（行 930）还把它当作可替换的字面量。⇒ 按文本实现，冻结期必抛 `CheckerError`。
2. **`literal_consumers.json` 三套定义（A13-2）**：扫描规则要求「每次出现」（实测 19 处名字命中 + 4 处字面量），`§3.2` 允许清单 9 行，`§2.4.3` 数组 14 条（7 条 check.py 站点无 `file:line`），`P-18` 又声称「§3.2 表格的 **14** 行」而该表只有 9 行。⇒ `S21②` 与 `P-18` 至少一条必红；A13-2(3) 的「逐条 `file:line` + 允许清单 + fail-closed」无法同时满足。

**非阻断但确实不可按字面执行/会误导（计入 ITEMS）：**
- ITEM-1：A13-9 的「`wc -l` 报 70，因末行无换行」（行 158）与 §1.1 注（行 166–168）与事实相反（实测 `wc -l`=69、以 LF 结尾）。
- ITEM-2：A13-10 引用的 `check.py` 行号全部偏移（1340-1343/1341-1342 → 实际 1345；5212-5213 → 实际 5219）。
- ITEM-3：A13-5「v3 共 5 处」「除上表外不保留任何 `240` 字样」（行 1064/1074）按字面为假（全文 40+ 处 `240`，只是可归入 5 个类别）。
- ITEM-4：S13-1′.c / §0.2#15 的「不参与判定」过强（G3.5 静态锚要求该散文存在）。
- ITEM-5：§5.1 的「两轮（R1 与 R2 独立）：P(单轮事件)^2」无法复现 §5.2 的 FAIL 两轮列 0.4115（实际为并集 `1-(1-p)^2`）；`S23②` 的「含两轮」因此有歧义。
- ITEM-6：`T-D1d`（行 931）声称 CV=0.150 重算得 `0.986/0.976`，实算为 **0.990/0.983**（测试结论 S23 FAIL 仍成立）。
- ITEM-7：降级路径（§2.4.5，行 789–792）未说明 `P13-6′③`、R13-7 条目、`S23` 在 m=60 下如何改写 ⇒ 一旦降级，报告会打印虚假的「60→480」。
- ITEM-8：A13-12 的 `ATTRIBUTION` 字面量被 E-3（行 2312）改为「条件常量」，属未请求的解释性细化。
- ITEM-9：`h1-json-cursor-f-r2-1` 的「7 文件」（行 31/585/588）实测为 **6**（`find -mindepth 1` 与 `git ls-tree -r` 都是 6）；T-PMI-1 的合成构造也因此多算一个文件。
- ITEM-10：`S21⑤` 把 `len(pause_observed)==23` 写成「`gate0_b1.py` 的」属性，实际只能在重采证据（`run.json`）上断言；`V-20` 已覆盖同一事实，表述应收敛到证据侧。
- ITEM-11：允许清单表把 `aggregate.py:72` 的 **docstring** 列为命中行（行 967），而扫描规则明确丢弃 docstring/COMMENT ⇒ 该行无法由扫描产生，混淆了「散文要求」与「代码命中」。
- ITEM-12：附录 F「本文件的行号索引」（行 2325–2350）绝大多数行写「见 `grep -n …`」而无实际行号，作为「逐条落实位置」的索引不可机检（对 A13 判决无影响）。

---

## 6. RELAXATIONS

**结论：未发现未授权的放宽。**

逐维核对（`$D/rev12` 与设计文本对照）：
- **阈值**：`S13-4′`（行 629–633）与 `R-1`/`R-10`（行 1775/1784）要求 40 条阈值行逐字节不变、`thresholds.json` 逐字节不变；我确认 A2 段与 `thresholds.json bf17e9a5…` 未变。**无放宽。**
- **样本量**：唯一的 `m 60→480` 属**收紧**（零效应 PASS 0.286→0.977 是「合入通道变宽」，但样本量与统计功效同时上升，且已在 §0.5/§5.3/H-decisions 双向披露），由 R13-5/R13-7 授权。设计明确拒绝 `{240,480}`、拒绝 `m=240`、拒绝 8 腿池化（K13-4 整条删除）、拒绝 `comparisons 3→10`。**无其它放宽。**
- **统计口径**：`K13-1′`（行 806–808）要求 E1/E2/E3 定义、窗口、0.90 门槛、两臂判定、pacing 逐字不变；我实算的两臂数值与 `checker.json` 的 soak=FAIL 一致（`soak_round_verdict` 确为两臂判定，见 check.py:5451-5462）。**无放宽。**
- **`legs_order` / 腿数 / 端口**：`P-7`（行 1730）与 §6.1（行 1391）要求 `plan.txt` 逐字节不变；我复算 86 行 / 84 腿 / 端口 25000–25083 全不重复 / `rerun_index` 全 0。**无放宽。**
- **判决标签**：soak 仍 FAIL；不新增 `NP-*`；`NP-FRAME` 不批准且删除；PMI 允许路径只是「不误判为 FAIL」，不产生 PASS。**无放宽。**
- 两处**方向性注意**（已列入 ITEMS，不算放宽）：E-3 把 `ATTRIBUTION` 字面量条件化（ITEM-8）；m=60 降级路径未改写冻结披露（ITEM-7）。

---

## 7. UNABLE_TO_VERIFY

1. **A13-13 的四个 MC 数字（0.686/0.754、0.707/0.724）**：设计自己声明「配方未唯一化」且原始 MC 配方缺失，仓库里没有可复算的输入。我只能核验「区间与来源被正确登记、且禁止宣称唯一可复现」，**不能**复核数值本身。这也是设计 F-1 已承认的客观缺口。
2. **「腿内客户端抽样 SE 中位 0.0135」**（设计行 1362）：设计标注「引用 v1 §1.3(d)，本轮未复算」。v1 报告里没有可复算的原始样本，我未复核。
3. **`S21④` 的「该格式串在 `check.py` 出现 1 次」**：我确认两处报文措辞不同（`pauses` / `pause(s)`），Gate 0 的那条确实是唯一的 `"%s: %d pauses observed, expected %d"`；但实现时若同时匹配子串 `pauses observed, expected` 仍可能误计，属实现细节，无法在「设计阶段」判定。
4. **`T-PMI-1…4`、`T-B3a…e`、`T-B5*`、`T-D1*`、`T-M1` 等的「转红/转绿」行为**：这些要等实现并运行 `check.py --self-test` 才能判定。我只核验了它们的**构造、期望与失败信号**是否写清（结论：写清了）。
5. **`S23②` 的「含两轮」**：见 ITEM-5，需实现时选定口径；我无法替设计裁决它是否指「两轮 PASS（平方）」还是「两轮 FAIL（并集）」。
6. **Gate 0-B1 24 块重采后的真实停顿数**：本任务禁止跑 Gate 0，无法验证「重采确实得到 23 个停顿」；我只能确认设计把该前置写死（行 972–973、1528）且 C1 的期望值由派生的 24 推出。

---

## 8. BOUNDARY（首尾实测）

| 项 | 开始 | 结束（写完报告前） |
|---|---|---|
| `git rev-parse HEAD` | `14920ac5685efc740f1372e9985a437c33bf82f3` | `14920ac5685efc740f1372e9985a437c33bf82f3` |
| `git status --porcelain \| wc -l` | `48` | `48` |
| `git status --porcelain -- $D/rev12 $D/rev12-run` | 空（0 行） | 空（0 行） |
| `__pycache__` / `*.pyc` 计数（`$D/rev12` + `$D/rev12-run`） | `0` | `0` |
| 设计文件 sha256 | `623b2289…c741` | `623b2289…c741`（未变） |

**Command run（结束核对）：**
```
cd /private/tmp/r84-construction/wt
echo HEAD=$(git rev-parse HEAD)
echo porcelain=$(git status --porcelain | wc -l)
echo rev12dirty=$(git status --porcelain -- …/rev12 …/rev12-run | wc -l)
echo pycache=$(find …/rev12 …/rev12-run -name '__pycache__' -o -name '*.pyc' | wc -l)
shasum -a 256 …/rev13-design/rev13-criteria-amendments-design-v3.md
```
**Output observed:**
```
HEAD=14920ac5685efc740f1372e9985a437c33bf82f3
porcelain=48
rev12dirty=0
pycache=0
623b228976930cd94d23353a6600a8947c59fd95a142f42e0eaa8d405373c741  …/rev13-criteria-amendments-design-v3.md
```
未在仓库内创建/修改/删除任何文件（唯一写入是本报告，位于 `/private/tmp/r84-rev13-design-verify3/`）；未执行任何 git 写操作；未运行 `plan.py`。

---

## 9. RESIDUAL RISK（即便修好上述两条，实现/冻结阶段仍可能踩到）

1. **S23③ 的修法有方向性风险**：若为了让 S23 通过而「松」成只比数字（`0.286`/`0.977` 各自出现），会弱化 A13-1 的「三处一致」；若「紧」成要求 S13-5′ 也写箭头形式，则必须改动 §2.4.1 的条款原文。两种修法都应在 v4 中**显式**写明，不要留给实现者随手选择。
2. **literal-consumer 审计的粒度**：一旦把 19 处名字命中全部登记，`literal_consumers.json` 会同时包含「定义点」与「使用点」，`P-18` 的「条目集合相等」需要改成「至少覆盖 + 无未登记命中」，否则每次改 producer 都会误红。
3. **`.empty-dir-marker` 是 v3 新引入的打包约定**（行 504–506）：它让「0 文件」可进内容寻址包，但也把「0」重定义为「除 marker 外为 0」。若 MANIFEST 未钉住 marker 的存在与 0 字节，或 future epoch 忘了这条，P1 会静默地退回「永远为真」。建议在 S21/`check_invariants` 里加一条「marker 必须存在且 0 字节」的正向断言。
4. **m=60 降级路径**未被完整设计（ITEM-7）：若真触发，冻结包里会同时存在「effective_sizes 已删」与「P13-6′③ 仍写 60→480」的矛盾，报告会说谎。降级必须同时改 `power_disclosure.P13_6_LINE`、H-decisions R13-7 与 S23 的期望。
5. **`G3.5` 静态锚**要求冻结散文保留「240 / 192」：任何「清理散文」的顺手改动都会让 G3.5 转红。设计已经保留，但实现者容易在改 `aggregate.py` 散文时误改 criteria 散文。
6. **PMI 的 `PROVENANCE.json` 是全新产物**：rev12 没有先例，第一次真实中断时字段完整性与「除 marker 外 0 文件」的可重算性都要靠实现者一次写对；否则 `NP-INSTRUMENT` 会把一个良性中断升级成「仪器不可信」。
7. **`S21⑤`/`V-20` 依赖 Gate 0-B1 的重采证据**：若重采在本机跑不出 23 个停顿（例如在更快的宿主上块间 2.0 s 被压缩），失败会表现为「producer 不可信」而不是「环境不同」，需要一个显式的环境排除说明。
8. **A13-12 的条件 `ATTRIBUTION`（E-3）**：rev13 自己的 campaign 若越界单元与 rev12 不同，报告必须打印**实际**单元；任何把 rev12 的 0.8969/0.8557 复制进 rev13 报告的行为都应被 `P13-5′` + `G8.3` 抓住——这条依赖实现，不是设计能保证的。

---

## 附：本报告用到的关键复算命令一览（可复现）

```bash
cd /private/tmp/r84-construction/wt
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
shasum -a 256 $D/rev13-design/rev13-criteria-amendments-design-v3.md
python3 -B -c "import hashlib; b=open('$D/rev12/criteria.json','rb').read(); print(hashlib.sha256(b[:424455]).hexdigest(), b[:424455].count(b'\n'), b[424455:424456])"
python3 -B -c "import hashlib; b=open('$D/rev12/criteria.json','rb').read(); L=b.split(b'\n'); s=b'\n'.join(L[2421:2461])+b'\n'; print(hashlib.sha256(s).hexdigest(), len(s))"
python3 -B -c "import hashlib; b=open('$D/round-r84-rev13-ruling.md','rb').read(); print(len(b), b.count(b'\n'), b.endswith(b'\n'), hashlib.sha256(b).hexdigest())"
python3 -B -c "import hashlib; print(hashlib.sha256('EFFECTIVE SIZES: …'.encode()).hexdigest())"
grep -n 'pauses observed, expected' $D/rev12/checks/check.py
sed -n '445,452p' $D/rev12/checks/check.py     # trimmed_mean: k=floor(0.10*n) 现算
sed -n '2385,2391p' $D/rev12/checks/check.py   # G3.5 静态锚 "floor(0.10*240)=24" + "192"
sed -n '1342,1352p' $D/rev12/checks/check.py   # Gate 0-B1 报文（want_blocks 来自 schedule.blocks）
sed -n '38,41p'   $D/rev12/legs/scripts/gate0_b1.py
grep -nE 'add\("S2[1-9]' $D/rev12/scripts/selfcheck.py   # 无输出
find $D/rev12/legs/h1-json-cursor-f-r2-1 -mindepth 1 | wc -l   # 6
```
