```
DESIGN_VERDICT: FAIL
BLOCKERS: 3
ITEMS: 8
RELAXATIONS_FOUND: 1 项 —— 删除 §9.3「无放宽扫描」的 R-7…R-12 共 6 条断言（未在 §11 声明；不是阈值/样本量/统计口径的数值放宽，而是验证面被削弱）
READY_TO_IMPLEMENT: no
```

# r84 rev13 判据修订设计 v4 —— 第四独立核验报告（verify4）

- 核验对象：`docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev13-design/rev13-criteria-amendments-design-v4.md`
- 工作树：`/private/tmp/r84-construction/wt`（分支 `round/r84-construction`）
- 性质：**只读**。未改仓库任何字节；未起栈、未跑 Gate 0 / campaign、未测量；未运行 `rev12/legs/scripts/plan.py`；未做任何 git 写操作；所有 Python 均 `PYTHONDONTWRITEBYTECODE=1 python3 -B`。
- 本报告**不把**协调者裁决、v3 核验报告、v4 自己的 §11 差异清单当作通过前提；三者都是被核对对象。
- 每个数字都由我现算；少数无法复算者明确标 `UNVERIFIED`。

---

## 0. 边界（开始）

### Check: 核验开始时的仓库状态
**Command run:**
```
cd /private/tmp/r84-construction/wt
git rev-parse HEAD
git status --porcelain | wc -l
git status --porcelain -- <$D>/rev12/ <$D>/rev12-run/ | wc -l
find . -name '__pycache__' -type d | sort ; find . -name '*.pyc' | wc -l
```
**Output observed:**
```
e328ce2ff6f9fbf88b199124f9ec9d4879d47a6f
      48
       0
./docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev9/legs/scripts/__pycache__
./docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev9/scripts/__pycache__
       2
```
**Result: PASS** —— HEAD 与任务书写入的 `e328ce2…` 一致；porcelain 48；`rev12/` 与 `rev12-run/` 零改动；`__pycache__` 仅 rev9 既存 2 个。

---

## 1. IDENTITY（v4 自身）

### Check: 行数 / 字节 / sha256
**Command run:**
```
shasum -a 256 <v4>
wc -l -c <v4>
```
**Output observed:**
```
e71a4de1d8ef081b18f080179813fb6a11d85cc5153011f592aeb1e0fa14d6f6  rev13-criteria-amendments-design-v4.md
    2744  233143 rev13-criteria-amendments-design-v4.md
```
**Result: PASS** —— 2,744 行 / 233,143 B / `e71a4de1…d6f6`，与期望身份逐位一致（`b.count(b"\n")=2744`、以 LF 结尾）。

---

## 2. 两条 BLOCKER 是否真正闭合

### 2.1 BLK-1（A13-1）：`S23③` × `S13-5′` 的箭头记号

**v3 报告原文要求（引用）**：第 92–97 行「`S23③`（设计行 1798）要求『三处…都含 `0.286→0.977` 与 `0.747→0.970`』… 设计行 635–639 给出的 S13-5′ 条款原文写的是『把零效应下的 PASS 概率从 0.286 抬到 0.977…』——**不含**箭头子串… ⇒ 冻结期必抛 `CheckerError`」。

**v4 落点**：`§2.4.1` 第 655–660 行（S13-5′ 正文）、第 662–667 行（新增 `S13-5′.arrow`）、`§9.4` 第 1965 行（S23③）、`§3.1` 第 992 行（T-D1c）、第 994 行（新增 T-D1e）。

**我就地取出 v4 里最终要冻结进 criteria 的那一行，做字面断言：**

**Command run:**
```python
blk = v4 lines 655..660            # S13-5′ blockquote
strip = [l[2:] for l in blk]       # 去掉 "> "
for s in ['0.286→0.977','0.747→0.970','从 **0.286** 抬到 **0.977**','从 **0.747** 抬到 **0.970**']:
    print(s in '\n'.join(strip), s in ' '.join(strip), s)
```
**Output observed:**
```
arrow_PASS    raw=True  join_nl=True  join_space=True    0.286→0.977
arrow_PW      raw=True  join_nl=True  join_space=True    0.747→0.970
prose_PASS    raw=False join_nl=False join_space=True    从 **0.286** 抬到 **0.977**
prose_PW      raw=True  join_nl=True  join_space=True    从 **0.747** 抬到 **0.970**
```
**Result: PARTIAL（BLK-1 的核心已闭合，但新引入一处 false-red 风险）**

- **已闭合的那一半**：S13-5′ 条款正文现在**字面含** `0.286→0.977` 与 `0.747→0.970`，且三处（S13-5′ / `P13_6_LINE` / H-decisions R13-7）都能用**同一子串**比对；`S23③` 没有被退化成「四个数字各自出现」，反而加了 T-D1e（删箭头 ⇒ 红）作为反向测试。这与 v3 报告要求的「机器可判定的文本相容」方向一致，**不是**换措辞。
- **未闭合的一半**：`S23③` 额外新增要求「S13-5′ 还必须同时含散文式『从 **0.286** 抬到 **0.977**』」。该子串在 v4 正文里**跨行**（第 657 行以「从」结尾，第 658 行以「**0.286**」开头），**不是连续字节**；只有在「去 `> ` 前缀 + 用空格合并行」时才成立。若实现者按「逐字复制 §2.4.1 的条款、保留换行」写入 `criteria.revision_11`，`S23③` 会在一个**正确**实现上转红 —— 与 v3 报告 BLOCKER 1 同类的 fail-closed 误红。

**判定**：A13-1 的**箭头**部分 CLOSED；`S23③` 新增的散文逐字要求使该条**仍不可稳定实现**。记为 **ITEM-2**（非阻断，因为箭头主判据已可满足，且实现者可把条款写成单行）。

**反向测试核对（§11.4）**：T-D1e（删箭头 ⇒ S23③ 红）、T-D1c（`0.747→0.970`→`0.747→0.965`）、T-D1b（`0.977`→`0.976`）、T-D1a（删 H-decisions 条目）四条构造在 v4 中都存在且判据写清。**PASS**。

---

### 2.2 BLK-2（A13-2）：`literal_consumers.json` 的唯一权威定义

**v3 报告原文要求（引用）**：第 135–146 行「`literal_consumers.json` 的『允许清单』在四处被定义成四个不同集合… `§3.2` 允许清单表只有 9 行… `§2.4.3` 的数组是 14 条，其中 7 条没有 `file:line`… `P-18` 写『§3.2 表格的 14 行』而该表只有 9 行」。

**我就地复算 v4 §3.2 的 A/B 表（tokenize，丢弃 `COMMENT` 与独立 `STRING`）：**

**Command run:**
```python
NAMES={"SAMPLES","BLOCKS","EXPECTED_SAMPLES","B1_PACING_BLOCKS","BLOCK_SAMPLES","block_samples"}
for each *.py in rev12/legs/scripts and rev12/checks/check.py:
    tokenize; drop COMMENT/STRING
    hit if (NAME in NAMES) or (NUMBER in {'60','240'})
```
**Output observed:**
```
name hits: 18  literal hits: 23  total hits: 41   sites(file,line): 34
per file (sites/hits): checks/check.py [16,19]
                       legs/scripts/aggregate_selfcheck.py [1,1]
                       legs/scripts/check_invariants.py [3,3]
                       legs/scripts/gate0_b1.py [8,12]
                       legs/scripts/leglib.py [1,1]
                       legs/scripts/legrun.py [5,5]
```
逐条与 v4 §3.2 A 表（18 站点 / 22 命中）与 B 表（16 站点 / 19 命中）**逐 file:line 完全一致**（34 站点 / 41 命中）。v4 表格没有编造条目。

**四处计数一致性：**

| 位置 | v4 文本 | 我实测 | 判定 |
|---|---|---|---|
| §3.2 计数段（行 1089–1092） | 基线 34 站点/41 命中；X=4/6；改动后 30/36 | 34 / 41 / 4 / 6 / 30 / 36 | **一致** |
| `P-18`（行 1916） | `set(sites)` == A+B 表**全部 34 行**；counts 30/36、4/6 | 同上 | **一致** |
| `S21②`（行 1965） | `len(sites)==30`、`Σhits==36`、`must_disappear 4/6`、check.py 16 站点全在册 | 同上 | **一致** |
| `effective_sizes.json`（行 731–740） | `sites:30,hits:36,must_disappear_sites:4,must_disappear_hits:6` | 同上 | **一致** |

**每一条都有可执行锚点**：A/B 表 34 行全部给 `file:line`，我逐行去 `rev12/` 对应文件核对命中 token，**34/34 命中**（见上枚举）。

**反向测试（回退成 v3 形态）**：把允许清单换成 v3 的 9 行表 ⇒ 扫描器在改动后的树上仍产出 34 行基线命中（含 30 个未在 9 行表中的站点）⇒ `S21②` 的「未登记命中 ⇒ FAIL」立刻转红。构造成立。v4 另给 T-B3e-4（未登记命中）与 T-B3e-5（陈旧条目）两条显式负例。

**Result: PARTIAL（BLOCKER 2 的表格级闭合成立，但去重键自相矛盾）**

**不成立点（我新发现，记 BLOCKER-3）**：`S21②`、`effective_sizes.json` 的 `rule`、`§11.1(c)` 三处都把扫描结果写成 **`set[(file, line, token)]`**，同时又要求 **`len(sites)==30`**。可是：

**Command run:**
```python
print(len(hits), len(set((f,l) for f,l,t in hits)), len(set(hits)))
# 改动后：X 站点删除、gate0_b1.py:38 增加一个 token
print(len(pairs_after), len(triples_after), len(hits_after))
```
**Output observed:**
```
baseline: hits=41  pairs(file,line)=34  triples(file,line,token)=37
after-change: pairs=30  triples=32  hits=36
X hits: 6   M extra hit: 1
```
**Expected vs Actual**：设计声称 `sites=30`；若按它自己写的 `(file, line, token)` 去重，改动后是 **32**（基线 37），而不是 30（基线 34）。⇒ 一个**正确**实现（30 个 `file:line` 条目 + 32 个 triple 命中）会让 `S21②` 的「集合完全相等」与 `len(sites)==30` **同时不可满足**，`P-18` 的「== 34 行」也同样失败。这与你要求我判定的「fail-closed 审计必然误红」是同一故障类。

**结果**：A13-2 的**表格、站点、计数、反向测试**全部落实；但**去重键**（`(file,line,token)` vs `(file,line)`）与四处计数不相容。计入 **BLOCKER-3**（详见 §7）。

---

## 3. 十二条 ITEM 逐条

> 12 条由我**自己**从 v3 报告正文 §5 枚举（第 465–476 行），未使用任务摘要。
> 每条给：v3 要求 → v4 落点（`file:line` + 逐字）→ 我的复算 → 反向测试 → 判定。

### ITEM-1（A13-9：`wc -l` 与「末行无换行」）
- **v3 要求**：「『`wc -l` 报 70，因末行无换行』（行 158）与 §1.1 注（166–168）与事实相反（实测 `wc -l`=69、以 LF 结尾）」。
- **v4 落点**：`§1.1` 行 **170** 改为「**69 个换行 / 5,167 B**（文件**以 LF 结尾**，故 `wc -l` 也报 **69**；`b.count(b"\n")` = `len(b.splitlines())` = 69）」；行 **181–185** 的更正注删除「70 是末行无 LF 的逻辑行数」，改为「该解释与事实相反」。
- **我的复算**：`round-r84-rev13-ruling.md` → bytes=5167、LF=69、splitlines=69、endsLF=True、sha=`2eff0acf…`。**69 / 5,167 B 正确**。
- **反向测试**：写回 70 ⇒ 与现算 69 不符（S24 的 `lines` 比对）。
- **判定：CLOSED**

### ITEM-2（A13-10：`check.py` 行号偏移）
- **v3 要求**：「`check.py:1340-1343`、`check.py:1341-1342` 实际是 **1345**；`check.py:5212-5213` 实际是 **5219**」。
- **v4 落点**：`§3.10` 行 **1274**、**1287–1288**、**1301–1305** 全部改为 `1345-1346` / `5219-5220`，并加「复算：`grep -n 'pauses observed, expected'` → 1345」说明。
- **我的复算**：
```
1345: problems.append("%s: %d pauses observed, expected %d"
5219: problems.append("%s: %d pause(s) observed, expected %d"
```
  两处措辞确实不同（`pauses` vs `pause(s)`），v4 的「注意两处措辞不同」成立。
- **反向测试**：S21④ 以 `gate0_frame_check` 渲染为准 + 「格式串在 check.py 出现 1 次」；我 `grep` 确认该串只出现 1 次（1345 行），`pause(s)` 只有 1 次（5219 行）。
- **判定：CLOSED**

### ITEM-3（A13-5：「v3 共 5 处」「不保留任何 240」按字面为假）
- **v3 要求**：「全文 40+ 处 `240`，只是可归入 5 个类别」。
- **v4 落点**：`§3.5` 行 **1192** 标题改「**这是分类，不是处数**」；行 **1194–1197** 给出「v3 全文含 `240` 的行有 **53 行**」；行 **1208–1210** 给出可判定断言「判据性取值 0 处」+ S21⑦。
- **我的复算**：v3 全文含 `240` 的行 = **53**（`grep -c` 口径，与我用 Python 逐行计数一致）。**53 正确**。
  冻结件按类别：`criteria.json` 20 行/21 次（其中 4 处为 B1 样本量散文、其余是 sha 十六进制与无关叙述）；`thresholds.json` 7 行/9 次（4 处 criteria_anchors 副本 + `derived_limits.tm10.note` + 2 处行号引用 `:2404-2408`/`:2400`）；`check.py` 10 行/11 次（G3.5 锚 1 + 自检 fixture 9）；`plan.txt` 0；`LEDGER.jsonl` 1；`freeze.txt` 1；`freeze.json` 1；`MANIFEST.sha256` 3。
- **反向测试**：把 `derived_blocks.block_samples` 改 240 ⇒ `effective_sizes.json` 出现整数 240 ⇒ S21⑦ 红。
- **判定：CLOSED**

### ITEM-4（S13-1′.c「不参与判定」过强）
- **v3 要求**：「`G3.5`（`check.py:2385–2391`）是静态锚… 『这三处散文不参与判定』在措辞上过强」。
- **v4 落点**：`§0.2` 行 **52**、`§2.4.1` 行 **635–643**、`§7.1 F-13` 行 **1824–1826**、S21⑧ 行 **1965**。
- **我的复算**：`check.py:2385–2391` 实际代码为
```
2385: tm10_line = src.anchor_named("tm10_definition", "1766")
2386: want = "floor(0.10*240)=24"
2387: if want in tm10_line and "192" in tm10_line: ok("G3.5", ...)
2389: else: bad("G3.5", ...)
```
  即**确是静态锚**。v4 的最终措辞「**不参与 B1 统计量求值**、但**被 `G3.5` 静态锚定**」与 `check.py` 行为**一致**，且明文「不得简写为『不参与判定』」。S21⑧ 用三处散文的字节 sha 把这一事实机器化。
- **判定：CLOSED**（措辞精确）

### ITEM-5（两轮公式歧义：PASS 平方 vs FAIL 并集）
- **v3 要求**：「§5.1 的『两轮：P(单轮事件)^2』无法复现 §5.2 的 FAIL 两轮列 0.4115（实际为并集 `1-(1-p)^2`）」。
- **v4 落点**：`§5.1` 行 **1433–1436** 显式写两条不同公式 + 数值校验「`0.2861² = 0.0819`；`1 − 0.7671² = 0.4115`」；S23② 行 **1965** 明确「PASS 取平方、FAIL 取并集」；V-16 行 **1938–1941** 同步。
- **我的复算**（`CV=0.168,k=4,infl=1.10,α=0.05`）：
```
m=60  sd=0.130673  FAIL1=0.2329 FAIL2=0.4115  PASS1=0.2861 PASS2=0.0819
m=480 sd=0.046200  FAIL1=0.0196 FAIL2=0.0387  PASS1=0.9765 PASS2=0.9536
```
  与 §5.2 表逐位一致；两轮 FAIL 列确为并集，两轮 PASS 列确为乘积。
- **反向测试**：两轮 FAIL 改 `p²`（0.0542）⇒ 与常量 0.4115 不符 ⇒ S23② 红。
- **判定：CLOSED**

### ITEM-6（`T-D1d` 的 0.986/0.976）
- **v3 要求**：「`T-D1d`（行 931）声称 CV=0.150 重算得 `0.986/0.976`，实算为 **0.990/0.983**」。
- **v4 落点**：`§3.1` 行 **993**（T-D1d 期望）+ **996–1000**（依据行：`sd=0.041250`、`Φ(ln1.10/0.041250)=0.9896→0.990`、`1−Φ(...)=0.983`）。
- **我的复算**：`sd_log(480,CV=0.150)=0.041250000…`；`P(PASS|1)=0.989571→0.990`；`power@1.20=0.982544→0.983`。**与 v4 的 0.990/0.983 完全一致**。
- **判定：CLOSED**

### ITEM-7（降级路径的披露改写）
- **v3 要求**：「降级路径（§2.4.5，行 789–792）未说明 `P13-6′③`、R13-7 条目、`S23` 在 m=60 下如何改写 ⇒ 一旦降级，报告会打印虚假的『60→480』」。
- **v4 落点**：`§2.4.5` 行 **826–845** 新增四条（降级常量、H-decisions 改写、S23 选组、三处打印实际值）+ 双向代价披露；`§2.6` 行 **935–938**「③ 的降级形态」；`§7.0` 行 **1738–1746** `R13-7-DOWNGRADE` 块；`§6.4` 行 **1666/1682–1685** 降级 sha 与注；P-15 行 **1913–1916**「降级时另含 `R13-7-DOWNGRADE` 且不含 `R13-7`」。
- **我的复算**：
```
P13_6_LINE          = 125 chars / 133 B / caf293b4d1a73cd056dea86ea5af24a360f0b8245c7120ee285b0b9aef79b85b
P13_6_LINE_DOWNGRADE= 123 chars / 131 B / d0e1ca6ed0cb51696d6237fabd212410631ed6d64f370667c152b8800b305fc5
R13_7_SENTENCE      =  29 chars /  87 B / 0b6534263ca2dde0f94c5da1ccf96f3cb78b20b80a6a204a9f680ac768599d15
```
  三个常量与 v4 声称的字符/字节/sha **逐位一致**；降级组的两条箭头（`0.286→0.286`、`0.747→0.747`）在 §2.4.5、§2.6、§7.0、S23③ 四处都在。
- **反向测试**：降级仍打印主组 ⇒ S23③ 组不匹配 ⇒ 红；降级常量 sha 不符 ⇒ S23① 红。
- **判定：PARTIAL** —— 报告层「虚假 60→480」已闭合，但降级模式与 `S21①`/`P-8` 自相矛盾（见 **ITEM-1**）。

#### 关于「m=60 降级路径」是否新增未授权可测量通道（任务特别要求）
**判 (a)：闭合 ITEM-7 所必需的连带，不是新开降级通道。** 依据：
1. 降级路径本身**在 v3 就存在**（v3 §2.4.5 行 789–792 与 v4 行 821–824 **触发条件与措辞逐字相同**，v4 只在后面**新增**了披露改写 21 行）。
2. 授权链：R13-5 第 50 行「若无法在不改前缀的前提下实现 `m` 上调，则保持 `m=60`，并在设计「未闭合项」中记录功效限制」；R13-7 第 11 行「前缀锚被破坏即退回 m=60」。所以「在 m=60 下测量」是裁决**写明**的 fallback，不是 v4 新创。
3. v4 只在 fallback 上加了**可机检的披露常量**，使降级时不再打印 `60→480` 的假话——这正是 ITEM-7 要求的。
4. 它**没有**放宽任何阈值/样本量/统计口径：降级组本身把功效写得更差（PASS 0.977→0.286、power 0.970→0.747）并明确「CI 条款不可满足」。
**但**：降级模式自身不能通过 `S21①`/`P-8`（见 ITEM-1），因此按现文本**无法真的降级盖章**——这是 fail-closed 的缺口，不是放宽。

### ITEM-8（E-3 把 `ATTRIBUTION` 条件化）
- **v3 要求**：「A13-12 的 `ATTRIBUTION` 字面量被 E-3（行 2312）改为『条件常量』，属未请求的解释性细化」。
- **v4 落点**：附录 E 行 **2561** 明确「**v4 撤回 v3 的条件化**：该串**无条件逐字出现**；若 rev13 自己的越界单元不同，**另起一行**打印实际单元，**不改写**这一行」；`§2.5 K13-5′` 行 **879–881**、`§3.12` 行 **1338–1339**、`§7.0 A13-12` 行 **1770** 同步为无条件。
- **我的复核**：v4 全文只保留一处「条件化」字样，且是**撤回叙述**。`ATTRIBUTION` 行现在无条件写「唯一越界单元为 C 臂 E1 0.8969 / E3 0.8557」。
- **反向测试**：改成「仅在等于 rev12 形态时出现」⇒ 在「实际单元不同」的 fixture 上该行缺失 ⇒ P-15 子串断言红。
- **判定：CLOSED**

### ITEM-9（`h1-json-cursor-f-r2-1` 的 7 文件）
- **v3 要求**：「实测为 **6**（`find -mindepth 1` 与 `git ls-tree -r` 都是 6）；T-PMI-1 的合成构造也因此多算一个文件」。
- **v4 落点**：`§0.2` 行 **40**（7→6）、`§2.3.5` 行 **602**（T-PMI-1 逐字列出 6 个文件名）、行 **605**（T-PMI-4）、`§3.3` 行 **1117–1121**（ITEM-9 更正块）、`§3.3` 行 **1143**、S21⑨ 行 **1965**。
- **我的复算**：
```
find rev12/legs/h1-json-cursor-f-r2-1 -mindepth 1 | wc -l  → 6
leg.txt meta.json metrics.json raw.jsonl summary.json summary.md
```
  **6 正确**，且文件名与 v4 列出的 6 个逐字一致。
- **反向测试**：合成树写 7 文件 ⇒ V-21 构造校验红；写回 7 ⇒ 与 `find` 现算不符 ⇒ S21⑨ 红。
- **判定：CLOSED**

### ITEM-10（`S21⑤` 把 `pause_observed` 写成 `gate0_b1.py` 的属性）
- **v3 要求**：「实际只能在重采证据（`run.json`）上断言；`V-20` 已覆盖同一事实，表述应收敛到证据侧」。
- **v4 落点**：`§9.4 S21⑤` 行 **1965**「**证据侧**：`legs/_gate0-b1-run{1,2,3}/run.json` 的 `pacing.pause_observed` 长度 == `pacing.blocks - 1 == 23`（**不在 `gate0_b1.py` 的源码上断言**；`V-20` 在包级覆盖同一事实）」；`§2.4.4` 行 **1295–1296** 同步。
- **我的复核**：`gate0_b1.py` 确实不打印该报文（它输出 `{"runs":[… "pauses": N …]}`）；产生报文的是 `check.py:1345`。断言移到证据侧与实现一致。
- **判定：CLOSED**

### ITEM-11（允许清单把 `aggregate.py:72` 的 docstring 当命中行）
- **v3 要求**：「扫描规则明确丢弃 docstring/COMMENT ⇒ 该行无法由扫描产生，混淆了『散文要求』与『代码命中』」。
- **v4 落点**：`§3.2` 行 **1083–1087** 新增 **C 表「散文要求（不由扫描器产生）」**，单列该行并解释「扫描规则丢弃 `COMMENT` 与独立 `STRING`，该行是 docstring ⇒ 不可能成为命中」；判定改由 S21⑥（`aggregate.py` 全文不得含 `4 x 60 = 240`）。
- **我的复算**：`tokenize` 扫描不会把 `aggregate.py:72` 计入（它在字符串常量里）；我的 34 站点表里也不含它。v4 的 C 表处理正确。
- **判定：CLOSED**

### ITEM-12（附录 F 不可机检）
- **v3 要求**：「绝大多数行写『见 `grep -n …`』而无实际行号… 不可机检」。
- **v4 落点**：附录 F（行 **2570–2625**）整表重写为「唯一子串（`grep -nF`）+ 期望命中行数」，并声明「命中数不符 ⇒ 锚点漂移」。
- **我的复算**：对表中 **37 行**逐行 `grep -cF`：
```
ok 3  [本文件 supersedes v1、v2 与 v3]
ok 2  [### 0.1 一句话] … ok 2 [### 2.6 `report_caliber_v13`] …
ok 2  [## §11 v3 → v4 差异清单] … ok 2 [## 附录 F：…]
ok 5  [S13-5′.arrow]
ok 2  [| **S23** |]
ok 12 [checks/literal_consumers.json]
ok 6  [P13_6_LINE_DOWNGRADE]
ok 3  [P(FAIL 两轮) = 1 − (1 − P(FAIL 单轮))^2]
（37/37 全部命中数与声明值相等）
```
- **判定：CLOSED**

**十二条 ITEM 汇总**：**CLOSED ×11**（ITEM-1/2/3/4/5/6/8/9/10/11/12）、**PARTIAL ×1**（ITEM-7：报告层已闭合，降级模式仍与 `S21①`/`P-8` 互斥，见 ITEM-1）。

---

## 4. 数字的独立复算（不抄 v4 / v3）

### 4.1 三份裁决件

**Command run:** `python3 -B -c "hashlib.sha256(open(p,'rb').read())…"`
**Output observed:**
```
round-r84-rev13-ruling.md          bytes=5167   wc_l=69  LF=69  splitlines=69  endsLF=True  sha=2eff0acf4f5f73e189470231cb4b416116a5fd06d830b7b952e093254fa4b3fb
round-r84-rev13-ruling-d1-d5.md    bytes=4561   wc_l=52  LF=52  splitlines=52  endsLF=True  sha=4726b63d4e5fd6970b8a53347382567973f9fb119f7aab6735abc8b5c66dc511
round-r84-rev13-ruling-v2verify.md bytes=15445  wc_l=169 LF=169 splitlines=169 endsLF=True  sha=194ac35947e0ad71de9277bce3550b2f5ab228204c35dd4a888c3ab2af561dde
```
**Result: PASS** —— 三件都以 LF 结尾，`wc -l` 与 `b.count(b"\n")` 相等（69/52/169），与 v4 §1.1 逐项一致。

### 4.2 双向概率表（m=60 / m=480）

**Command run:** 自实现 `Φ(x)=0.5(1+erf(x/√2))`；`sd_log(n)=√2·(0.168·√(60/n)/√4)·1.10`；`P(FAIL|δ)=1−Φ((ln1.10−lnδ)/sd)`；`P(PASS|δ)=Φ(min(ln1.10, ln1.20−1.96·sd)/sd)`；`power@X=P(FAIL|X)`；`exp(1.96·sd)`。
**Output observed:**
```
   m    sd_log    FAIL1    FAIL2    PASS1    PASS2  pw1.15  pw1.20  pw1.30  exp1.96sd
  60    0.1307   0.2329   0.4115   0.2861   0.0819  0.6331  0.7473  0.8994     1.2919
 120    0.0924   0.1512   0.2795   0.5053   0.2553  0.6848  0.8268  0.9647     1.1985
 240    0.0653   0.0723   0.1394   0.7969   0.6350  0.7519  0.9085  0.9947     1.1366
 480    0.0462   0.0196   0.0387   0.9765   0.9536  0.8320  0.9702  0.9999     1.0948
```
三位舍入（半上）：m=60 → PASS **0.286**、power@1.20 **0.747**；m=480 → PASS **0.977**、power@1.20 **0.970**；两轮 0.0819→**0.082**、0.9536→**0.954**。
**Result: PASS** —— 与 v4 §5.2 表**逐格一致**（含 `exp(1.96·sd)` 与 CI 可满足性 `1.2919 > 1.20`）。「两条公式」v4 写对了：PASS 取平方（交集），FAIL 取并集（`1−(1−p)²`）。

### 4.3 A13-8 的 distinct 计数

**Command run:** 从 `rev12/legs/*/meta.json` 的 `payload_probe.samples`（3 个/腿）按 `(scenario,protocol)` 统计「每腿 distinct」「键级 Σ」。
**Output observed:**
```
measurement legs: 84   with payload_probe: 84   samples per leg {3:84}   comparisons {3}
B1|json 16 legs per-leg 1 → key 16        F1|json 12 legs 1 → 12
F1|protobuf 12 legs per-leg 3 → key 36    H1|cursor 8 → 8
L1|json 8 → 8    W1|json 8 → 8    X1L|json 4 → 4    X1S|json 16 → 16
TOTAL key-level sum = 108
```
**Result: PASS** —— F1pb 每腿 **3**、键级 **36**、全 key 合计 **108**，与 v4 §1.3(a) 脚注逐项一致。

### 4.4 A13-12 的 soak 数字

**Command run:** 按 `check.py` 冻结实现（`x1s_windows` 每客户端首/尾 80 条；`x1s_e3` 每腿前 3/后 3 个计时块、跨 4 腿池化；`warmup_blocks=4`；`x1s_tp_arm` Σreq/Σwall）。
**Output observed:**
```
r1 C: E1=0.9971 E2=1.0085 E3=0.9267     r1 F: E1=1.0942 E2=1.1277 E3=1.0728
r2 C: E1=0.8969 E2=0.9641 E3=0.8557     r2 F: E1=1.0714 E2=1.0983 E3=1.0448
r1 R_round = 1.0820    r2 R_round = 1.1968
per-leg E1 (16 legs): [0.7468,1.2325,0.9882,1.0664,0.5378,0.9296,1.1052,1.2836,
                       0.8731,1.0917,1.4854,1.0607,1.2065,0.9048,0.9028,1.3793]
sd ddof=1: 0.2398   sd ddof=0: 0.2321
```
**Result: PASS** —— 与 v4 §1.3(f)/§5.5 **逐位一致**。`soak_round_verdict` 对 **C 与 F 两臂**都判，所以 `r2 C` 的 E1/E3 < 0.90 使 soak 仍 FAIL，与 `rev12-run/campaign/checker.json` 的 `soak=FAIL` 一致；v4 的「唯一越界单元 = r2 C 臂 E1 0.8969 / E3 0.8557」正确。

### 4.5 A13-7 的「20 红 / 64 绿」

**Command run:** 对 84 条腿逐腿判 `all(probe.masked_sha256 == 该 key 的 raw 参考 sha)`；X1S 无 timed raw 行，按 v4 声明锚到 F1-json 的参考值。
**Output observed:**
```
GREEN 64  RED 20
red by key: F1.select-1|protobuf-pipeline: 12 ; W1.insert|json-pipeline: 8
green by key: B1 16, X1S 16, F1-json 12, H1 8, L1 8, X1L 4
```
**Result: PASS** —— **恰好 20 红 / 64 绿**，且红的构成（12 protobuf + 8 W1）与 v4 §3.7 逐字一致，可从 `rev12/` 产物直接复现。

### 4.6 rev12 `freeze.txt` / `freeze.json` 与 A13-4

**Output observed:**
```
rev12/freeze.txt   bytes=11706  140 LF  sha=a21a250b0ca0474f254d50e0df112911c15d3d1354b9a5649d5442d0ac2cf8c0
rev12/freeze.json  bytes=11454  251 LF  sha=f70b59f4e2a2a48f5c752a43a93e74a34fe9b6f5ab681245cb91c31a5ea33e4e
rev11/freeze.txt   bytes=13598  181 LF  sha=2bdbda18c3e4a83fee3ffbc7e91af06db24478053164a35f223c917adf9966ef
rev12/freeze.txt:15  supersedes_freeze_sha256=2bdbda18…  （= rev11 的 sha）
```
**Result: PASS** —— v4 §6.4 的 `supersedes_freeze_sha256=a21a250b…` **指向 rev12**；v2 曾用的 `2bdbda18…` 确为 rev11 的值（A13-4 的纠正成立）。`P-19` 与 S24 的断言方向正确。

### 4.7 `literal_consumers` 扫描（我自己的数字）

见 §2.2：**名字命中 18、字面量命中 23（合计 41）、站点 34、`check.py` 16 站点 / 19 命中**。

### 4.8 `240` 在冻结件中的出现（按类别）

```
rev12/criteria.json      20 行 / 21 次   4 处 B1 样本量散文 + 其余为 sha 十六进制/无关叙述
rev12/thresholds.json     7 行 /  9 次   4 处 criteria_anchors 副本 + tm10.note + 2 处行号引用
rev12/checks/check.py    10 行 / 11 次   G3.5 锚 1 + tm10 自检 fixture 9（+1 行注释）
rev12/legs/plan.txt       0
rev12/legs/LEDGER.jsonl   1（哈希/文本）  rev12/freeze.txt 1   rev12/freeze.json 1   MANIFEST 3
rev12/protocol.md 0     rev12/H-decisions.md 0
```
设计文件：v3 **53 行**含 `240`；v4 **81 行**（v4 明确不为自己设断言，属自指回避）。

### 4.9 A13-15 三项不变式（全部现算）

**A1**
```
total 432839
sha256(prefix 424455) = cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e
LF in prefix = 7263 ; byte at 424455 = b','
```
**A2**
```
seg 2422–2461 (含尾 LF)  len=1246  sha=9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff
seg 去尾 LF               len=1245  sha=6d295a836f87fa9df9132cfd7e0f7eee87d46bfce151fa77f22898adafb5978f
byte range [150631, 151877)
```
**A3**
```
NP_IDS = (NP-REPORTING, NP-VOID, NP-PLATFORM, NP-BYTE, NP-INSTRUMENT, NP-NOT-RUN, NP-TAIL, NP-EFFICACY)   # 8
reason_priority = ['NP-REPORTING','NP-VOID','NP-PLATFORM','NP-BYTE','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-EFFICACY']
gate_reason_closure: concurrency_x1 5, non_inferiority_latency 7, soak 3, non_inferiority_h1 6
```
**Result: PASS** —— A1/A2/A3 与任务书给出的对照值**完全一致**；v4 全文只出现既有 8 个 `NP-*` + 明确「不批准/删除」的 `NP-FRAME`，**零新增**。
**但**：v4 §10.2 的「实测输出（本轮）」代码块第 2073 行打印的 A1 哈希是 **63 位**（见 BLOCKER-1），与该节「成立（本轮现算）」自相矛盾。

---

## 5. 无夹带（机械 diff）

### 5.1 改动面

**Command run:** `diff -u v3 v4`；再用 `difflib.SequenceMatcher` 做区块归并（≥2 行相同行视为分隔）。
**Output observed:**
```
unified diff: 1729 行 / 76 hunks / +651 −262
区块归并: 148 groups；其中 40 个是纯 v3→v4 自称替换（归一化后逐字相等）
实质区块 108 个： +688 −299
```
### 5.2 逐块归属

- **104 个**可归到 §11 的 2 BLOCKER / 12 ITEM，或 §11.3 的 G-0…G-17（标题、supersedes、身份表、附录 B/C/F 索引同步）。
- **4 个**纯排版（`>` 空行、`---` 分隔线）：G22、G25、G77、G82 —— 记 noise（4 区块 / 8 行）。
- **未被 §11 覆盖的实质改动 4 个区块**：
  1. **G08 / G13**：`criteria.json` 前 424,455 B 的 sha256 从 v3 的 **64 位正确值**变成 v4 的 **63 位错值**（5 处站点）→ **BLOCKER-1**。
  2. **G106**：§9.3 的 **R-7…R-12 六行被删除** → **BLOCKER-2**。
  3. **G41**：§3 开头 2 行说明段（「本节是变更的可核验记录…」）被删，仅保留标题改写 → **ITEM-5**。

**统计**：改动区块 148；被 §11 覆盖 144（含 40 机械 + 104 内容）；未覆盖 **4**（其中 2 个为 BLOCKER、1 个 ITEM、1 个与 BLOCKER-1 同源）。

### 5.3 反向核对：§11 声称的改动是否真发生

逐条抽取 §11.1/§11.2 里的关键「新文本」子串并在 v4 正文中 `grep`：

```
S13-5′ 的两条箭头括注                     存在（行 658/659）
S13-5′.arrow                             存在（行 662）
T-D1e                                    存在（行 994）
S23③ 的组选择 + 箭头                       存在（行 1965）
literal_consumers 指针对象 + 30/36/4/6     存在（行 731-740）
§3.2 A/B/C 三表 + 34 行锚点                存在（行 1039-1087，已逐行核对）
P-18 的「34 行」                          存在（行 1916）
S21 ①–⑨                                 存在（行 1965）
69 个换行 / 5,167 B                       存在（行 170）
check.py:1345-1346 / 5219-5220           存在（行 1274/1287-1288）
「这是分类，不是处数」+ 53 行               存在（行 1192/1195）
「不参与统计量求值、但被 G3.5 静态锚定」      存在（行 642 等）
两条两轮公式 + 0.2861²/0.7671²            存在（行 1434-1436）
0.990 / 0.983                            存在（行 993/999）
降级常量 + R13-7-DOWNGRADE + 三处改写      存在（行 828/1738/826-845）
E-3 撤回条件化                             存在（行 2561）
6 文件（h1-json-cursor-f-r2-1）            存在（行 40/602/605/1117-1121）
S21⑤ 证据侧                               存在（行 1965/1295-1296）
C 表「散文要求（不由扫描器产生）」            存在（行 1083）
附录 F 锚点式                             存在（行 2570-2625，37/37 计数实测）
```
**Result: PASS**（§11 声称的改动都真的发生了）。但 **§11 的「完备性」主张为假**：它漏了上面 4 个区块。

### 5.4 §11 内部的反向陈述核对

- §11.2 **ITEM-9** 说「§0.2 第 3 行（v3 31）… 全部 7 文件 → 6 文件」——**真**（G06）。
- §0.2 顶部插注（v4 行 33–34）说「v4 对该表的**唯一**改动是第 15 行（ITEM-4）」——**假**：第 3 行也被改（7→6，ITEM-9）。记 **ITEM-3**。

---

## 6. 硬约束核对

### 6.1 机检编号 ⊆ {S21…S25}

**Command run:**
```
grep -o '"S[0-9]\+"' rev12/scripts/selfcheck.py | sort -u -V
grep -nE 'add\("S' rev12/scripts/selfcheck.py | tail
grep -nE 'add\("S2[1-9]' rev12/scripts/selfcheck.py
grep -o 'S2[0-9]' v4 | sort | uniq -c
```
**Output observed:**
```
"S1" … "S20"                      ← S1–S20 全部占用
541: add("S20", True, "V18 matrix skipped on request (--skip-v18)")
553: add("S20", proc.returncode == 0 and tail and "25/25 PASS" in tail[-1], …)
（第二条 grep：无输出，exit 1）
     11 S20
    103 S21      7 S22    79 S23    13 S24    24 S25
```
**Result: PASS** —— 新增编号**只用 S21–S25**；`S26+` 零命中；`S20` 只作为既存编号出现。

### 6.2 零新增 `NP-*`

```
NP-BYTE 5, NP-EFFICACY 7, NP-FRAME 6, NP-INSTRUMENT 29, NP-NOT-RUN 3,
NP-PLATFORM 3, NP-REPORTING 6, NP-TAIL 3, NP-VOID 3
```
`NP-FRAME` 的 6 次出现全部在「不批准 / 删除 / 范围外 D-4」语境。**Result: PASS**。

### 6.3 不得放宽（逐项 v3 → v4）

**Command run:** 抽取模型参数行，v3/v4 双向比对；并对全部 148 区块做数值多重集差分。
**Output observed:**
```
BOTH  CV_leg(60)=0.168   k=4   inflation=1.10   alpha=0.05   power_target=0.80
BOTH  m_frozen=60  m_effective=480
BOTH  b1_tm10_ceiling=1.1  b1_ci_upper=1.2  b1_p50_ceiling=1.1  b1_p50_ci_upper=1.2
BOTH  b1_p75_ceiling=1.1  b1_tail_delta_pp=5.0  b1_tail_alpha=0.05  b1_tail_absolute_ms=4.0
BOTH  [floor(0.90×36), ceil(1.10×53)] = [32,59]   seed 20261108   2,000 次
BOTH  soak_decay_floor=0.90  soak_fc_floor=0.90   x1s_legs_per_arm_per_round   comparisons
0.168: v3=7 v4=7    1.6449: 2/2    0.8416: 3/3    20261108: 1/1    2,000: 1/1
0.90: 17/17    84: 121/128    25000: 4/4    25083: 4/4
```
**Result: PASS（数值维度）** —— 阈值、样本量、统计参数、bootstrap 参数、腿数/腿序/端口、判决标签**均无变化**；`m 60→480` 是 v3 已有、v4 未动的授权内收紧。

**但（非数值维度）**：`§9.3` 的 **R-7…R-12 被删除**，属验证面放宽 → 进 `RELAXATIONS_FOUND`（见 §7 BLOCKER-2）。

### 6.4 范围闸门（附录 D 的 8 条）

**Output observed**（v4 行 2534–2548）：
```
## 附录 D：范围外提案（**未获授权、不得随 v4 冻结**）
> …以下提案**全部未获授权**，v4 不实施、不依赖、不把它们写进任何判据。
| D-1 x1s 4→8 | D-2 comparisons 3→10 | D-3 实测 sd_log 反推 | D-4 frame 门控 |
| D-5 mtime | D-6 BLOCK_SAMPLES 可配 | D-7 改冻结字面量 | D-8 追认 rev12 PMI |
```
逐条检查正文：8 条都**没有**被当作结论引用；`x1s_legs_per_arm_per_round` 仍为 4、`comparisons` 仍为 3（`F-6` 明确「若要提高必须改判据，超出授权」）。**Result: PASS**。

### 6.5 不得重开裁决（A13-1…A13-17 / R13-1…R13-10）

- R13-1（`NP-FRAME` 不批准、frame 只记录）：§2.4 F13-1…F13-5、§7.0 R13-10 条目、附录 D-4 —— **仍成立**。
- R13-2/R13-3（K13-4/K13-3 不批准）：§2.5 删除表 —— **仍成立**。
- R13-4/13-8（PMI 落盘锚、禁 mtime）：§2.3 P5′ —— **仍成立**。
- R13-5/13-7（m=480 + 三处双向披露 + 前缀锚不变）：§2.4.1/§2.6/§7.0 + §10.2 —— **仍成立**（但 A1 常量被写坏，见 BLOCKER-1）。
- R13-9/R13-10：H1 span 期望、frame 落点 —— **仍成立**。
- A13-14 的「唯一放宽项 = m 60→480」：`§0.5(3)` —— 与我的数值核对一致（数值维度）。
**Result: PASS**（裁决语义未被重开；但 R-7…R-12 的删除削弱了「无放宽」扫描本身）。

### 6.6 R13-7 三处双向披露（不得只写单向）

```
§2.6 P13-6′③（行 927）      : …zero-effect PASS 0.286→0.977; power@1.20 0.747→0.970
§7.0 R13-7（行 1731–1732）   : zero-effect PASS: 0.286→0.977（单轮）、0.082→0.954（两轮）
                              power@1.20: 0.747→0.970
§9.4 S23③（行 1965）         : 三处必须含同一组的两条箭头记号…
§2.4.1 S13-5′（行 657–660）   : 从 0.286 抬到 0.977（箭头记号 `0.286→0.977`）…
                              从 0.747 抬到 0.970（箭头记号 `0.747→0.970`）
                              「前一项是**合入通道从不可通行变为可通行**（放宽方向），后一项是检出方向的收紧，
                               必须与『收紧』并列披露，不得只报后者」
```
全文检索「属收紧而非放宽 / 仅收紧」：只出现在（a）§3.1 对 v2 缺陷的**历史引用**、（b）要求「**不得**表述为『仅收紧』」的逐字句。**无单向表述**。**Result: PASS**（v2 的 BLK-1 未回归）。

---

## 7. 我发现的问题（本报告自己的 BLOCKER / ITEM）

### BLOCKER-1：`criteria.json` 前缀 A1 的 sha256 在 v4 中被写坏（63 位），且声称是「本轮现算」

**Command run:**
```python
true = hashlib.sha256(open('rev12/criteria.json','rb').read()[:424455]).hexdigest()
# 逐行扫 v3 / v4 的 64/63-hex 字面量
```
**Output observed:**
```
true: cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e  (64)
v3 行 48/134/1491/1883/2053 : 64 hex, == true
v4 行  57/146/1649/2073/2249: 63 hex, != true  （少一个 '5'）
v4 全文出现该 63 位错值 5 次；正确值 0 次
```
**Expected vs Actual**：设计要求把 A1 作为**硬边界**（§0.3）、`freeze.txt` 的 `criteria_prefix_sha256`（§6.4 行 1649）、`P-1`/`P-3`/`P-19`/S24 的判定基准；**实际**是 v4 把 v3 的**正确** 64 位值改成了 **63 位**错值，且 **§10.2 的「实测输出（本轮）」代码块（行 2073）打印的正是这个错值**——即「声称现算、实际不是现算值」。
**为什么是 BLOCKER**：
1. 直接违反 A13-15 不变式 ①（我现算证明成立的是 64 位值）；
2. 若照抄进 `freeze.txt` / `H-decisions`，`P-1`/`P-19`/`S24` 全部转红；
3. 它是**对 v3 的回归**（v3 是对的），且**未在 §11 任何一行声明** → 属未披露的实质改动。
**建议**：把 5 处改回 `cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e`，并在 §11.3 增一行说明（v3 正确、v4 曾误改）。

### BLOCKER-2：`§9.3` 的 R-7…R-12 被整段删除（未声明），并留下 8 处悬空引用

**Command run:**
```
grep -n 'R-7\|R-8\|R-9\|R-10\|R-11\|R-12' v3 v4
python: 列出 §9.3 的 R 行
```
**Output observed:**
```
v3 §9.3: R-1 R-2 R-3 R-4 R-5 R-6 R-7 R-8 R-9 R-10 R-11 R-12   (12 条)
v4 §9.3: R-1 R-2 R-3 R-4 R-5 R-6                              (6 条)
被删内容（v3 行 1781–1786）:
  R-7  报告中没有「FAIL 记为 PASS」「NP 视为通过」「槽位耗尽 PASS」
       「把 X 臂衰减写成候选回归」「frame=OUT 所以未测出」「soak 的 NP-INSTRUMENT」
  R-8  rev12/、rev12-run/ 的所有字节与冻结值相同
  R-9  soak 的判决函数逐字未改（soak_round_verdict 与 rev12 逐字节相同）
  R-10 B1 的阈值表与 tm10 定义逐字未改；改的只有「有效样本量」
  R-11 PMI 的允许路径永不产生 FAIL
  R-12 身份链不跳纪元：supersedes_freeze_sha256 指向 rev12 的 freeze.txt
v4 中仍引用 R-7…R-12 的 8 处：
  78 (§0.4 R13-2 → R-9)   79 (§0.4 R13-3 → R-7)   89 (§0.4 A13-3 → R-11)
  98 (§0.4 A13-12 → R-7) 1564 (§6.1 → R-8)      2024 (§9.7「R-1…R-12 全 PASS」)
  2039 (§10.1 → R-11)    2624 (附录 F「R-1…R-12」)
```
**Expected vs Actual**：v4 的 §9.7「可以开跑的冻结前置」要求「**R-1…R-12 全 PASS**」，而 §9.3 只定义到 R-6 ⇒ **该前置不可满足**；§0.4/§6.1/§10.1/附录 F 的索引全部悬空。
**为什么是 BLOCKER**：
1. **未在 §11 声明**（违反 v4 自己的 §9.6 第 11 条「只允许 §11 列出的 14 项及其必要连带；任何其它字节差异都算夹带」）；
2. 删除的是 6 条**「无放宽扫描」断言**（含「报告不得把 FAIL 记成 PASS / NP 视为通过 / 槽位耗尽 PASS」「rev12 零字节改动」「soak 判决函数逐字未改」），**验证面被实质削弱** → 这也是 `RELAXATIONS_FOUND` 的唯一来源；
3. §9.7 的冻结前置变成不可满足，会让实现者在冻结期二选一（补写 R 行 / 忽略前置）——两者都不是设计授权。
**建议**：恢复 R-7…R-12，或若确要合并进 P/V 项，必须在 §11 增行并同步 §9.7/§0.4/§6.1/§10.1/附录 F 的引用。

### BLOCKER-3：`literal_consumers` 的去重键自相矛盾（`(file,line,token)` vs 声明 30/34 站点）

见 §2.2 的复算：基线 **41 hits / 34 pairs / 37 triples**；改动后 **36 hits / 30 pairs / 32 triples**。
`S21②`（行 1965）、`effective_sizes.json` 的 `rule`（行 738）、`§11.1(c)`（行 2659）都要求「扫描器产出的 `set[(file, line, token)]` 与 `sites` **完全相等**，且 `len(sites)==30`」——按 tuple 去重是 32≠30；`P-18`（行 1916）的「== 34 行」也同样对不上 37。
**Expected vs Actual**：正确实现会得到 32 个 triple，而设计要求 30 ⇒ **冻结期必红**（与 v3 报告 BLOCKER 2 同一故障类）。
**建议**：把键显式写成 `(file, line)`（与 §3.2 的「站点」定义一致），并把 `hits` 定义为 token 出现次数（36）；或把 `sites` 改成 triple 并把计数改为 37→32。

### ITEM-1：ITEM-7 只部分闭合 —— 降级模式与 `S21①`/`P-8` 互斥

- `§2.4.5` 行 822：「**删除** `effective_sizes.json` 的 override」；
- `§2.4.5` 行 836–838：「`S23` 按 **`effective_sizes.overrides[b1].effective_value`** 选组：480 ⇒ 主组、**60 ⇒ 降级组**」；
- `S21①`（行 1965）与 `P-8`（行 1901）：「**1 个 override**、`direction=="increase"`、`effective_value==480`」。

三者不能同时成立：删除 override ⇒ S21①/P-8/S23③ 全红；保留 override 且 =60 ⇒ `direction=="increase"` 与 `==480` 不成立。**降级路径按现文本无法真正盖章**（fail-closed，不会误绿，但会让 fallback 变成死路）。这正是 ITEM-7 想修而没修完的部分。

### ITEM-2：`S23③` 的散文逐字要求跨行

见 §2.1：「从 **0.286** 抬到 **0.977**」在 §2.4.1 中跨第 657/658 行，**非连续字节**；只有「去 `> ` + 空格合并」才成立。建议 S23③ 对该散文式加「空白归一化」说明，或把条款写成单行。

### ITEM-3：§0.2 的「唯一改动是第 15 行」为假

v4 行 33–34 声称「v4 对该表的**唯一**改动是第 15 行的『不参与判定』措辞」；实际第 **3** 行也被改（`h1-json-cursor-f-r2-1` 7 文件 → 6 文件，ITEM-9）。同一份 §11.2 ITEM-9 又正确登记了该改动 ⇒ 文档内部自相矛盾。

### ITEM-4：附录 B 声称 v4 新增了 `.empty-dir-marker` 的正向断言，但正文没有

v4 行 **2183**：「v4 补 `.empty-dir-marker` 的正向断言（见 F-14 的同类风险）」。
实测：`grep -n 'empty-dir-marker'` 在 v3 与 v4 各 6 行，**逐字相同**（v3 503/505/579/1412/1544/1992 → v4 520/522/596/1561/1707/2187）；v4 的 S21①–⑨ 与 S22–S25 **没有任何 marker 存在性/0 字节的断言**。⇒ 「清单里写了但正文没改」。

### ITEM-5：§11 的完备性主张为假（漏了 §3 开头说明段的删除）

v3 行 888–889 的两行说明（「本节是变更的可核验记录…」「编号与裁决 A13-* 一一对应…」）在 v4 被删，§11 未列。属编辑性删减，不改变义务，但使 §11「全部语义差异都在此」的声明不成立（与 BLOCKER-1/2 一起构成完备性问题）。

### ITEM-6：身份/边界声明与当前工作树不符（C-1 的「本轮」不可复现）

v4 附录 C-1（行 2234）与文末（行 2742）写「本轮 git HEAD `be77a1e7e34076147e29a0cd5c0a72761a484d30`」。我实测当前 worktree HEAD = `e328ce2ff6f9fbf88b199124f9ec9d4879d47a6f`；`be77a1e7` 是历史提交（`docs(r84)：落盘 rev13 设计 v2/v3 核验报告`）。设计在别的检出里写成、之后仓库前进，属可解释的漂移；但作为「本轮现算」的边界声明已不可复现，且它同时是 §9.6 要求的身份证据。建议改为「设计成文时 HEAD」并注明当前 HEAD。

### ITEM-7：`aggregate.py:72` 被称作「docstring」，实为 dict 值字符串常量

`rev12/legs/scripts/aggregate.py:71-73` 是 `"B1.batch-20|json-pipeline": "该轮该臂 4 条腿…（4 x 60 = 240 条…）"` 的**字典值字符串**，不是模块/函数 docstring。扫描器丢弃的是所有 `STRING` token，结论（不会成为命中）不变；只是术语不精确。

### ITEM-8：v4 对 v3 报告「19 vs 18」的归因不准确

v4（行 1033–1037）说「v3 核验报告写 19…差异原因：报告把 `gate0_b1.py:71` 与 `:79` 的命中数各多记 1」。我复核 v3 报告第 122–126 行的枚举：`:71 BLOCK_SAMPLES ×2`、`:79 BLOCKS + BLOCK_SAMPLES`（共 2 条）**本身是对的**，逐项相加正是 **18**；「19」只是该报告的算术错误，不是「多记 2 处」。v4 自己的 18 正确，仅归因说明有误。

---

## 8. 按你指定的重点逐项回答

1. **A13-1 的三处字面相容**：**箭头部分相容**（我已用自己写的子串断言验证）；但 **`S23③` 新增的散文式跨行**，实现者若保留换行会误红 → ITEM-2。
2. **A13-2 的唯一权威定义**：表格/站点/计数四处一致（34/41→30/36，X=4/6），34 条全部有可执行 `file:line` 且我逐条命中；**反向回退 9 行表会立即转红**。**但去重键与计数不相容** → BLOCKER-3。
3. **`wc -l` / 行号 / `240` / `T-D1d` / `h1-…` 文件数**：全部闭合（69、1345/5219、53 行、0.990/0.983、6 文件）。
4. **m=60 降级路径**：判 **(a) 闭合 ITEM-7 所必需的连带**，不判 (b)。理由：降级在 v3 已存在且触发条件逐字未改；R13-5 第 50 行与 R13-7 第 11 行明确授权「保持 m=60 / 退回 m=60」；v4 只是把披露改成可机检的「零增益」常量。**未进 RELAXATIONS_FOUND**。但降级模式仍与 S21①/P-8 互斥 → ITEM-1。
5. **ITEM-4 的 `G3.5`**：v4 最终措辞「不参与统计量求值、但被 G3.5 静态锚定」与 `check.py:2385-2391` 的**静态锚行为一致**，且明文禁止简写为「不参与判定」→ 已闭合。

---

## 9. UNVERIFIED（无法在本轮验证的项）

1. **A13-13 的四个 MC 数字（0.686/0.754、0.707/0.724）**：设计自述「配方未唯一化」，仓库无可复算输入；我只能确认区间/来源/「不得宣称唯一可复现」的断言在位。
2. **「腿内客户端抽样 SE 中位 0.0135」**（`§5.5`）：引用 v1，无原始样本可复算。
3. **`T-*` 系列测试的转红/转绿行为**：需在实现后跑 `check.py --self-test`；我只核验了构造/期望/失败信号写清。
4. **Gate 0-B1 24 块重采的真实停顿数**：本任务禁止跑 Gate 0，无法验证「重采得 23」。
5. **`P13_6_LINE` / `P13_6_LINE_DOWNGRADE` 之外的 `power_disclosure.json` 结构**：文件尚未存在（设计期）。
6. **设计文件在 `/Users/kk/code/peri-loom/.peri/plans/r84-rev13-design-v4.md` 的副本**：本轮只核验工作树内的这一份；未比对另一路径。
7. **rev13 实现后的端到端行为**（S21–S25 是否真的可跑通）：设计期不可验证。

---

## 10. 边界（结束）

**Command run:**
```
cd /private/tmp/r84-construction/wt
git rev-parse HEAD ; git status --porcelain | wc -l
git status --porcelain -- <$D>/rev12/ <$D>/rev12-run/ | wc -l
find . -name '__pycache__' -type d | wc -l ; find . -name '*.pyc' | wc -l
shasum -a 256 <v4>
```
**Output observed:**
```
e328ce2ff6f9fbf88b199124f9ec9d4879d47a6f
      48
       0
       2
       2
e71a4de1d8ef081b18f080179813fb6a11d85cc5153011f592aeb1e0fa14d6f6  rev13-criteria-amendments-design-v4.md
```
**Result: PASS** —— 与开始时完全一致：HEAD 未变、porcelain 仍 48、`rev12/`+`rev12-run/` 零改动、`__pycache__` 仍 2 个（rev9 既存）、设计文件 sha 未变。本轮唯一写入是本报告（仓库外 `/private/tmp/r84-rev13-design-verify4/`）；未执行任何 git 写操作；未运行 `plan.py`。

---

## 11. 结论

- **DESIGN_VERDICT: FAIL**。
- **3 条 BLOCKER**：① A1 前缀 sha256 被写成 63 位错值（5 处，含「本轮现算」输出块，回归自 v3）；② §9.3 删除 R-7…R-12 六条「无放宽扫描」断言且未声明，留 8 处悬空引用、§9.7 前置不可满足；③ `literal_consumers` 去重键 `(file,line,token)` 与 30/34 站点计数不相容，`S21②`/`P-18` 必红。
- **8 条 ITEM**：降级模式与 S21①/P-8 互斥（ITEM-7 只部分闭合）、S23③ 散文跨行、§0.2「唯一改动」为假、附录 B 的 marker 断言不存在、§11 完备性主张为假、HEAD 声明不可复现、docstring 术语、19-vs-18 归因错误。
- **`RELAXATIONS_FOUND`：1 项**（R-7…R-12 删除）。数值维度（阈值/样本量/统计口径/腿序/端口/标签）**无放宽**。
- **READY_TO_IMPLEMENT: no**。
```
```
