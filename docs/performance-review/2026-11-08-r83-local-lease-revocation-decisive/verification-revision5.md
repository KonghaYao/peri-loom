# R83 revision 5 独立复验报告

- 复验对象：`docs/r83-rev5` 分支冻结树 **`2477168f`**（父提交 `d981c0f3` = revision 4；`39c7fbca` = main 上的 revision 3）
- 复验方式：独立重算冻结件、独立重跑 40 条检查、独立重跑 rev3/rev4 负向对照、独立在自建 scratch clone 上重跑 23 组变异，并额外构造 6 组「未列入执行者变异表」的语义漂移变异
- 报告撰写者：独立验证者（未采信执行者报告中的任何数字）

## 结论

**FAIL**

执行者的 40 条检查在 rev5 自身上可复现为 40/40 PASS；rev4 负向对照的 7/7 必须红集与 26/26 必须绿集、rev3 负向对照的 12 条已知缺陷全部可复现。冻结文件哈希、继承证据、门槛 SAME 也全部可复现。

但本复验用 4 组**未列入执行者变异表**的语义漂移变异证明：rev5 的 C37–C40 只能做「token 存在性 / 步骤存在性 / 词法位置」检查，**不能**发现保留 required token 的语义反转。以下四处改动在同步更新 `freeze.txt` 记录（模拟一次重新冻结）后，**40 条检查全部 PASS（exit 0）**：

1. 把 R83 的核心目标属性「本地租约失效窗口内平台**不得**返回陈旧读，陈旧窗上界仍是一个完整租约 TTL」改成「**可以**返回陈旧读」（`adversarial.md:275`，同步 `freeze.txt:296` 记录）；
2. 把 `protocol.md:178` 的 VOID-FAIL 规则改成「审计链不连续属于 void、可以作废重跑、不是 FAIL」，同时保留全部 required token；
3. 把 `protocol.md:263` 的 CR4E-CLS 规则「`CONSTRUCTION_FAILED` ⇒ … **不得进入 Gate 0**」改成「**可以进入 Gate 0**」；
4. 把 `adversarial.md:401` 的 CP-CR2 argv 提取键 `["worker-a"]` 改成 `["worker-b"]`。

其中第 1 条直接命中缺陷 B 的目标属性，第 2 条直接命中 rev4 阻断 2 的 protocol 位置，第 3 条直接命中 `CONSTRUCTION_FAILED → 不得进入 Gate 0` 传导。第 4 条是同一类问题的旁证。另有第 5 条阻断：C39 的 88 条豁免中有 18 条是规范性语句，被统一标为 `pointer`，且 `non_normative_kind` / `reason` 是纯自由文本、检查器完全不校验。

因此 rev5 的「检查体系失牙」并未被闭环：检查对**删除/改数字/改路径**有牙齿（23 组表内变异基本都能抓住），但对**保留 token 的语义反转**没有牙齿，而后者正是 rev4 两条阻断的形态。

- 阻断数：**5**
- 非阻断偏差数：**10**
- 主检查：`exit 0`，`registered=40 emitted=40 fail=0`，墙钟 **5.567 s**（worktree）/ **5.524 s**（全新 clone）
- 23 组表内变异：**22/23 组 must-red 全中**；`M4` 的 `C38` 期望红实测绿（表本身写错，见 N-4），`M4b` 诊断变异证明 `C38` 能抓 10 项变体
- 未列入表的补充变异：`M-THR` 红 `C38`（证明 CR4E-THR 的 required token 有效）；`M-ARGV` / `M-CLS` / `M-VOID` / `M-TARGET` **全绿（fail-open）**
- 门槛：列举的 40 项全部 SAME；更广的 59 项比对 58 SAME + 1 处 intended 改写（`gates.soak.pass_function` 审计链措辞，未放宽门槛）
- 88 条豁免：33 `historical_record` / 55 `pointer`；逐条复核后 **18 条**判定为「规范性语句、被豁免出条款覆盖」（编号见附录 A）

---

## 第 1 项：冻结文件重算与提交历史

**Command run:**
```bash
cd /private/tmp/r83-rev5/main
D=docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
for f in criteria.json protocol.md gate0.md adversarial.md freeze.txt; do
  echo "== $f =="
  git show 2477168f:$D/$f | wc -l
  git show 2477168f:$D/$f | wc -c
  git show 2477168f:$D/$f | shasum -a 256
done
git diff --stat 39c7fbca..2477168f | tail -1
git rev-list --merges 39c7fbca..2477168f | wc -l
git log --oneline 39c7fbca..2477168f | wc -l
git rev-list --count d981c0f3..2477168f
git diff --stat 2477168f -- prototypes scripts .peri
git tag --points-at 2477168f
git branch -a --contains 2477168f
```

**Output observed:**
```
criteria.json    3797 行  272257 B  7370e06e2314c93e4375417b545eeb2085b9454b27b8a8bad285713ce4fb97b3
protocol.md       299 行   22567 B  0709e166880dc0f3eb1a2f581b37b21a2573ff485d98a6c240ba9eca5d8a7289
gate0.md          284 行   19608 B  6e59ccd0a7981dbec45a884772919c9cb6c2397b444863404ffac30c25e98429
adversarial.md    466 行   37353 B  10c81e715fec30460eb0a07b24103b06990fbd624091c63bcdd9fa07c4f0c08f
freeze.txt        730 行   58137 B  e6ff51bca5f2131b332652dd866d920f34d3711d52b0f42ae125e128f4ce6497

53 files changed, 6200 insertions(+), 266 deletions(-)
0        # merges
31       # 39c7fbca..2477168f 的提交数
18       # d981c0f3..2477168f 的提交数
0        # 2477168f 对 prototypes/ scripts/ .peri 的 diff 行数
(no tags)
docs/r83-rev5
```

5 个冻结文件的行数/字节/sha256 与执行者自述**逐项一致**。`git diff --stat` 与自述的 53 文件 +6200/−266 一致；无 merge；`prototypes`/`scripts`/`.peri` 零改动；无 tag；只有 `docs/r83-rev5` 分支包含该 HEAD。

**注意（任务书口径，不是执行者缺陷）**：任务书写「相对 `39c7fbca` 为 18 条线性单亲提交」，实测 `39c7fbca..2477168f` 是 **31 条**（rev4 的 13 条 + rev5 的 18 条）。rel5 自身相对 rev4 `d981c0f3` 的 18 条与自述一致；全区间 31 条全部单亲（`git log --format='%h %p'` 无多父行）。

**Result: PASS**

---

## 第 2 项：继承证据逐字节未变

**Command run:**
```bash
cd /private/tmp/r83-rev5/main
D=docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
for f in verification-revision3.md revision3-checks.txt verification-revision4.md; do
  git show 2477168f:$D/$f | wc -l; git show 2477168f:$D/$f | wc -c; git show 2477168f:$D/$f | shasum -a 256
done
git diff --stat d981c0f3 2477168f -- \
  $D/verification-revision3.md $D/revision3-checks.txt $D/verification-revision4.md
git log --diff-filter=A --format='%h %s' -- $D/verification-revision4.md
shasum -a 256 /Users/kk/code/peri-loom/$D/verification-revision4.md
```

**Output observed:**
```
verification-revision3.md   450 行   45781 B   51d1aa5a43acd7838ef4981dc9912dd4b8ec912e4605cf40fa87f069b851a57d
revision3-checks.txt        997 行  109372 B   9881dd7fab5155cf83db76fa57625d82e952c85fe2c458c97d5294de9d322135
verification-revision4.md  1070 行   58102 B   2e0dc0524d84bb72953a86912cd0dee889db117ba50414e8e35e0b8258f9c1d0

（仅 verification-revision4.md 显示 +1070 行）
4d3e5d48 docs(r83)：判据 revision 5（修 CR-4e 标定/撤销时序、审计链 FAIL 化、检查体系 40 条）
（主仓库未跟踪副本的 sha256 同为 2e0dc0524d84bb72953a86912cd0dee889db117ba50414e8e35e0b8258f9c1d0）
```

行数/字节/sha256 与自述一致。`verification-revision3.md` 与 `revision3-checks.txt` 在 `d981c0f3` 和 `2477168f` 之间 diff 为空，确属继承未改。

`verification-revision4.md` **在 `d981c0f3` 的树中不存在**，是 rev5 的第一个提交 `4d3e5d48` 新增的；因此「在 d981c0f3 与 2477168f 两个提交下内容相同」对这份文件不成立。但它的内容 sha256 与主仓库 `/Users/kk/code/peri-loom/.../verification-revision4.md`（rev4 验证者交付的未跟踪副本）完全一致，属于「把 rev4 验证者的报告纳入 rev5 树」，不是伪造或改写。此点记为 N-1。

**Result: PASS（附 N-1 出处说明）**

---

## 第 3 项：独立重跑主检查

**Command run:**
```bash
mkdir -p /private/tmp/r83-verify5/raw-main
cd /private/tmp/r83-rev5/main
D=docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
time REV=2477168f OUT=/private/tmp/r83-verify5/raw-main bash $D/checks/checks.sh > /private/tmp/r83-verify5/main-run.txt 2>&1
echo "EXIT=$?"
git status --short
# 全新 clone 复核
rm -rf /private/tmp/r83-verify5/fresh
git clone --local --no-checkout /private/tmp/r83-rev5/main /private/tmp/r83-verify5/fresh
cd /private/tmp/r83-verify5/fresh && git checkout --detach 2477168f
time REV=2477168f bash $D/checks/checks.sh
```

**Output observed:**
```
CHECK C01 PASS ... CHECK C40 PASS (rc=0)
CHECK-SUMMARY registered=40 emitted=40 fail=0
CHECK-EXIT exit_code=0

real 0m5.567s
git status --short：（空）
全新 clone：CHECK-SUMMARY registered=40 emitted=40 fail=0，CHECK-EXIT exit_code=0，real 0m5.524s
```

- `checks/raw/` 工作区实际 **42 项**：40 个 `C*.log` + `CHECK-SUMMARY` + `mutation-results.json`，与自述数量一致。
- **但 git 树中只有 37 项**（`C01–C36.log` + `CHECK-SUMMARY`）；`C37.log`、`C38.log`、`C39.log`、`C40.log`、`mutation-results.json` 被根 `.gitignore` 的 `raw/` 忽略，**未提交**（`git status --ignored raw` 显示 `!!`）。这 5 个文件的内容与我的独立运行一致（逐字节 diff 通过）。记为 N-2。
- `CHECK-SUMMARY` 与 `output-rev5.txt` 自洽：`registered=40 emitted=40 fail=0` / `CHECK-EXIT exit_code=0`。
- **但 committed `output-rev5.txt` 与 `raw/C36.log` 顶部写的是 `REV=c362362b9702e480c64d685d4359a885959a0723`，不是自述的 `2477168f`**。`c362362b` 是 `2477168f` 的父提交（`2477168f` 只改了 `output-rev5.txt` 与 `raw/C36.log` 的 REV 行，冻结文件与 `check.py` 在其间逐字节相同）。我用 `REV=2477168f` 独立重跑后，40 条日志中 **39 条与 committed 逐字节相同**，仅 `C36.log` 首行 REV 不同（`2477168f` vs `c362362b`），检查结果无一变化。记为 N-3。
- 冻结文件未被改动：运行后 worktree `git status --short` 为空。

**Result: PASS（检查结果可复现；附 N-2/N-3 可追溯性偏差）**

---

## 第 4 项：独立重跑 rev4 负向对照

`REV` 只被 `check.py` 的 `show(path)`（`git show <REV>:<path>`）消费；`checks.sh` 在 rev5 worktree 中直接以 `REV=d981c0f3` 运行即可，无需切到 rev4 worktree。

**Command run:**
```bash
mkdir -p /private/tmp/r83-verify5/raw-rev4
cd /private/tmp/r83-rev5/main
D=docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
REV=d981c0f3 OUT=/private/tmp/r83-verify5/raw-rev4 bash $D/checks/checks.sh > /private/tmp/r83-verify5/rev4-control.txt 2>&1
echo "EXIT=$?"; grep FAIL /private/tmp/r83-verify5/rev4-control.txt
diff <(sed 's/raw\///' /private/tmp/r83-verify5/rev4-control.txt) $D/checks/output-rev4-control.txt
```

**Output observed:**
```
EXIT=1
CHECK C03 FAIL
CHECK C06 FAIL
CHECK C17 FAIL
CHECK C18 FAIL
CHECK C19 FAIL
CHECK C27 FAIL
CHECK C30 FAIL
CHECK C37 FAIL
CHECK C38 FAIL
CHECK C39 FAIL
CHECK C40 FAIL

（与 committed output-rev4-control.txt 除 REV 缩写外逐字节相同）
```

逐项核对：
- **必须红**：`C17 C18 C19 C30 C37 C38 C40` —— **7/7 全红**。
- **必须绿**：`C01 C02 C04 C05 C07 C08 C09 C10 C11 C12 C13 C14 C15 C16 C20 C21 C22 C23 C24 C25 C26 C28 C29 C31 C33 C34` —— **26/26 全绿**。
- **未断言项实际值**：`C03` 红、`C06` 红、`C27` 红、`C39` 红；`C32` 绿、`C35` 绿、`C36` 绿。与自述一致。

rev4 的两条阻断在 rev4 树上被新检查抓住：C17（审计链仍在 void）、C18/C19（calibration 仍是立即 CONT）、C37/C38（无 clauses）、C40（10 s vs 5 s 与 elapsed 推导）。

**Result: PASS**

---

## 第 5 项：独立重跑 rev3 负向对照

**Command run:**
```bash
mkdir -p /private/tmp/r83-verify5/raw-rev3
cd /private/tmp/r83-rev5/main
D=docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
REV=39c7fbca OUT=/private/tmp/r83-verify5/raw-rev3 bash $D/checks/checks.sh > /private/tmp/r83-verify5/rev3-control.txt 2>&1
echo "EXIT=$?"; grep FAIL /private/tmp/r83-verify5/rev3-control.txt
diff <(sed 's/raw\///' /private/tmp/r83-verify5/rev3-control.txt) $D/checks/output-rev3-control-rev5.txt
```

**Output observed:**
```
EXIT=1
FAIL 集合（29 项）：
C03 C06 C07 C08 C09 C10 C11 C13 C14 C15 C16 C17 C18 C19 C20 C21 C22 C23 C24
C27 C28 C29 C30 C31 C35 C37 C38 C39 C40
```

逐项核对：
- **12 条已知缺陷**（`C07 C11 C13 C15 C16 C17 C18 C19 C20 C22 C23 C24`）—— **12/12 全红**。
- **组 B**（`C03 C27 C28 C29 C30 C31`）—— 6/6 全红。
- **组 C 期望绿**（`C01 C02 C04 C05 C08 C09 C10 C12 C33`）—— `C01 C02 C04 C05 C12 C33` 绿；`C08 C09 C10` **红**，与自述的 D-2 一致（rev3 的 `assert[5]` 只有 (a1) 一条 claim，§6.4 规定缺 (a2)/(a3)/(a4) 即红）。
- 组 D（早于 rev5 的红，不作断言）：`C06 C14 C21 C35 C37 C38 C39 C40` 红，`C32 C36` 绿；不纳入断言。
- 与 committed `output-rev3-control-rev5.txt` 除 REV 缩写外逐字节相同。

**Result: PASS（D-2 读法见第 11 项）**

---

## 第 6 项：独立重跑 23 组变异

**方法**：不使用 `/tmp/r83-mut5/repo`。自建 hardlink clone：

```bash
git clone --local --no-checkout /private/tmp/r83-rev5/main /private/tmp/r83-verify5/mutrepo
cd /private/tmp/r83-verify5/mutrepo && git checkout --detach 2477168f
# 每组：在 2477168f 上施加 mutation → git add -A → git commit -m "MUT <ID>"
#      → REV=<mutant> OUT=/private/tmp/r83-verify5/mut/<ID> bash checks/checks.sh
```

23 组注入方式严格按 `/private/tmp/r83-rev5-spec/mutation-table.md` 的 JSON 路径/文本替换执行（每组都校验替换锚点唯一）。另加一条 `M4b` 诊断变异：把 rev4 的审计链项**追加**为第 10 项（而不是替换第 3 项），用于验证 C38 的 `list_lengths` 是否真的有牙齿。

**Output observed（`/private/tmp/r83-verify5/mutation-summary.json`）：**

| ID | 实际红集（本次独立重跑） | 表内 must-red | missing |
|---|---|---|---|
| M1 | C02 C07 C08 C09 C10 C11 C35 C38 | C07 C08 C09 C10 C11 C38 | [] |
| M1b | C02 C07 C35 C38 | C07 C38 | [] |
| M3 | C02 C18 C19 C38 | C18 C19 C38 | [] |
| M8 | C02 C05 C06 C35 | C05 C06 | [] |
| M9 | C02 C04 | C04 | [] |
| M11 | C02 C18 C19 C38 | C18 C19 C38 | [] |
| M4 | **C02 C17** | C17 C38 | **['C38']** |
| M10 | C31 | C31 | [] |
| M13 | C02 C18 C19 C21 C38 C40 | C19 C38 C40 | [] |
| M14 | C02 C18 C40 | C18 C40 | [] |
| M15 | C02 C39 | C39 | [] |
| M17 | C02 C05 C06 C35 | C06 | [] |
| M20 | C02 C17 C38 | C17 C38 | [] |
| M22 | C02 C18 C19 C38 C40 | C18 C19 C38 | [] |
| M23 | C02 C18 C19 C38 | C18 C19 C38 | [] |
| M18 | C30 | C30 | [] |
| M12a | C18 C19 C37 C38 C40 | C38 | [] |
| M12b | C37 | C37 | [] |
| M12c | C02 C37 | C37 | [] |
| M19 | C02 C38 | C38 | [] |
| M21 | C02 C17 C38 | C17 | [] |
| M24 | C02 C19 | C19 | [] |
| M25 | C02 C25 C26 | C25 C26 | [] |
| **M4b（诊断）** | **C02 C17 C38** | — | — |

结论：
- **22/23 组表内变异的 must-red 全中**。
- **1 组「期望红实测绿」：`M4 → C38`**。原因是变异表把 M4 写成「把 `void_conditions[2]` 改回审计链项」（替换），而 C38 的 VOID-FAIL `list_lengths` 只检查列表长度（仍为 9），替换不改变长度；C17 已红，抓住了语义回归。执行者的变异矩阵声称 M4 的 C38 也红，但检查其 `mutation-results.json` 对应的变异提交 `af8d145a` 实际把审计链项**插入**成了第 10 项（`len=10`），不是表内写的替换。`M4b` 证明：真正回到 rev4 的 10 项状态时，C38 会红（C02 C17 C38）。此项记为 N-4；它不推翻 C17 的语义检测，但执行者「23/23 must-red 全中」的自述不可按表内写法复现。
- **4 组「期望绿实测红」**：`M1 → C02`、`M9 → C02`、`M13 → C18`、`M17 → C05`。逐条判断如下（均为**同一变异上的更强检测**，不是检查器过严）：
  - `M1/M9 → C02`：变异改了 `criteria.json`（M1 改 assert[5]，M9 删 `freeze_revision` 键）但没有同步 `freeze.txt` 的记录；C02 的职责正是「内容文件 sha256/行数/字节 vs freeze 记录」，红是正确的。表的 must-green `C02` 本身与 C02 的职责冲突。
  - `M13 → C18`：C18 的 CR4E-CAL `step[4]` 就是 `elapsed_us\s*(?:>=|≥)\s*200000`；M13 把 200000 改成 150000，标定步骤缺失，C18 红是正确的。表的 must-green `C18` 与 C18 的职责冲突。
  - `M17 → C05`：C05 按设计对 `gates.*.rule` 做与 rev3/rev4 的**逐字**比较；M17 把 H1 rule 的「共 40 个样本」改成「共 30 个样本」，属于 rule 文本变化，C05 红是正确的。表的 must-green `C05` 与 C05 的职责冲突。
  - 这 4 组不改变「M1/M9/M13/M17 的 must-red 均已被抓住」的结论。
- `M12a` 的 C39：我的实现是删除整个 `<!-- R83-CLAUSE:CR4E-CAL BEGIN -->...END -->` 块（含内容），C39 绿；执行者只删 BEGIN/END 两行、保留内容，内容句失去块范围，C39 红。两种都满足 must-red `C38`；这是注入方式差异，不是检查器缺陷。

**Result: FAIL（1 组 must-red 实测绿：M4→C38；见 N-4）**，但 rev4 两条阻断对应的 M3/M11/M4 的语义检测（C18/C19/C17）均成立。

---

## 第 7 项：`checks/check.py` 源码与检查强度

逐个检查的「输入来源 → 判定逻辑 → 哪种非 rev5 结构会被误判为绿」：

| 检查 | 输入来源 | 判定逻辑 | 会被误判为绿的非 rev5 结构 |
|---|---|---|---|
| C04 | `freeze.txt` 文本 + `criteria.freeze` / `freeze_revision` | 严格 4 键（rev3 走显式豁免）；`freeze.txt` 子串 + JSON 值双重 | 只对 rev3 豁免；rev4/rev5 必须四键。基本无 |
| C05 | `criteria.json` 的 9 条 gate/retention/arms 路径，分别与 `39c7fbca`、`d981c0f3` 的 JSON 值比较 | 值相等（JSON 语义），不是硬编码数字 | 无：任何 rule/retention/arms 文本变化都会红 |
| C06 | `revision_4.numeric_authority.gates[*].decimals_in_order` + rule 文本正则 | 提取 rule 中的 `\d+\.\d+` 与 authority 逐一相等；H1 样本语句 `20×2=40` 复算；sample_sizes 不得低于 rev4 | 如果同时改 rule 与 authority 且改后仍互相一致，C06 可绿；但 C05 会因 rule 与 rev3/rev4 不同而红 |
| C07 | `correctness.gate0.gates[G0-2].assert[5]` 文本，`parse_g02` 正则解析 `git diff --name-only 5f811433 e5607b14 -- <pathspec>` 声明 | 声明 count==路径数、路径集合==`git diff --name-only`、==`numeric_authority.src_6`；恰好 3 条 pathspec | 只认 rev5 的固定命令措辞；合法但换个写法的 (a1) 会被误判红（过严，不是误绿） |
| C08/C09/C10 | 同上，分别解析 `tests`/`platform`/全仓 | 各自恰好 1 条声明、count/路径==git==`tests_3`/`platform_3`/12 项并集；(a4) 窗口必须含「12 项」「13」 | 缺 (a2)/(a3)/(a4) 段即红；不解析语义，只认 rev5 字面结构 |
| C18 | `criteria.clauses.items[CR4E-CAL/FRM]` 的 `steps`/`forbidden` + 6 个 calibration 位置 + 5 个 formal 位置 | 每个位置独立：calibration steps 首次非否定出现位置严格递增、forbidden 不得命中、full 位置 5s/3s/10s 邻近；formal 位置必须含 revoke/Q0==0/Qn>=request_bytes/kill -9/P_kill==P_inc/CONT 在 kill -9 之后/阶段 A 0 次 200 | 期望 steps 存在同一 `criteria.json`；如果协调地改 clauses+所有镜像+freeze 清单，C18 可绿。当前 mutations 证明镜像漂移会被抓 |
| C19 | 同上，跨 6 个 calibration 位置计算 **有序签名**，要求 6 个签名完全相同；CP-CR4E.success_criteria 必须等于 calibration.success_criteria；formal 不得携带 calibration 阈值；calibration 必须含 reachability 锚点 | 6 个位置的步骤首次出现索引 tuple 必须全等；`pass > P_inc` 必须存在；`pass > P_prev` 必须不存在 | 签名只看 6 个 step 的存在/顺序，不看其余语义；协调改写 clauses+镜像可绿 |
| C25 | `verdict.statuses.UNVERIFIED`、`correctness.construction_probe.rule_on_failure`、`round_rules[7]`、`rule_coverage_matrix.cells`、`CR-4.assertions` | 文本 token + 单元格不得把 construction_failed 映射到 round=PASS；断言必须称 CR-4e 为 pass 条件子项、不得称报告项 | 只查 criteria；protocol.md 的 CR4E-CLS 镜像不读（见阻断 B-3） |
| C26 | `known_gaps[KG-6].consequence` + 所有 KG + CR-4.assertions | KG-6 必须含「只有用户明确授权」「当前未授权」；其他 KG 不得提 CR-4e；断言必须称 pass 条件子项 | 只查 criteria；不查 protocol/adversarial 镜像 |
| C30 | `git ls-tree` 证据目录 + `freeze.txt` 的 `expected_report_name` / `report` 记录 | 证据目录内不得有 `verification-report.md`/`verification.md`；expected_report_name 必须是 `R83-verification-5.md`；committed report 的 sha256/行数/字节必须与树中文件一致 | 只保护证据目录的文件名/报告记录，不保护 `adversarial.md:275` 等正文句 |
| C31 | `checks.sh`/`check.py`/`README.md` 文本 + OUT 或 REV 的每条日志 | 不得出现 `CHECK <id> PASS` 硬编码；每条 PASS 日志必须恰好 1 条 RESULT、id 匹配文件名、含 EXPECT/OBSERVED | 如果攻击者同时改 check.py 并删除日志的 RESULT 行，C31 可能改变行为；但 M10 证明硬编码 PASS 表会红 |
| C32 | `CHECKS` 注册表 + `CHECK-SUMMARY` | 注册表必须恰好 C01..C40；summary 存在时必须 registered==emitted==40、fail==0 | 如果 OUT 中没有 CHECK-SUMMARY 且 REV 树里也没有，C32 退化为 registry-only（checks.sh 总会写 summary，正常路径不触发） |
| C35 | rev4 与 rev5 的 `criteria.json` 递归 diff + 硬编码白名单 | 所有变化路径必须在白名单前缀内 | 白名单是检查器常量；如果变化恰好落在白名单内（如 cr4e_construction），C35 不判断变化是否放宽，交由 C05/C06/C18/C19/C40 |
| C36 | 硬编码的 rev3/rev4 must-red/must-green/stricter 集合 + 递归子检查 | 对 rev3/rev4 各跑指定子检查，必须红/绿符合硬编码集合 | 这是 meta-check，硬编码是设计；它不读 rev5 文本，不能替代 C37–C40 |
| C37 | `criteria.clauses` + `freeze.txt` 的 `clause <ID> sha256=... mirrors=... files=...` 清单 | clause id/kind/canonical 长度/severity/mirror 文件/锚点/块数量；canonical 的 normalized sha 必须等于清单 sha；mirrors 数与文件集合必须相等 | 只保护 canonical 与清单；不保护镜像正文（见 C38） |
| C38 | 每个 clause 的 `steps`/`required`/`forbidden`/`counts`/`list_lengths` + 每个镜像的 `_mirror_segment` | steps 首次非否定出现位置严格递增；required 正则必须命中；forbidden 不得命中；counts 的数字必须等于 n；list_lengths 长度相等 | **required 只是存在性**：保留 token 的语义反转可通过（见阻断 B-2/B-3/B-4）；C38 也未实现 `matching.per_mirror_required` 的「每个镜像必须有非空 required/steps/counts」规则 |
| C39 | `criteria.clauses.protected_lexicon` + `imperative_markers` + clause 镜像的 criteria 路径/md 块行范围 + `clauses.exempt` 的 (file, sha256) | 含 lexicon+marker 的句子必须在镜像路径/块内，或 (file, sha256) 精确豁免；跨文件长句重复必须在 canonical 或豁免 | **词法覆盖**：不碰 protected_lexicon 的句子完全不是候选（目标属性句 `adversarial.md:275` 就是）；豁免的 `non_normative_kind`/`reason` 完全不校验；88 条豁免中 18 条是规范性语句 |
| C40 | `revision_4.numeric_authority.cr4e` + 各 full calibration 镜像 | min_elapsed = 0.8×call_budget×1000；sink = 1000×min_elapsed；deadline+p95 ≤ bound < call ≤ pass；increment > 2×interval；errors_min=1/revoked=0/polled=1/q0=true；每个 full 镜像必须 5s/3s/10s 邻近、Q0==0 | 只约束 numeric_authority 与三个 timeout 数字；不约束 `errors>=1` 等 required token 的语义（由 C38 管），也不约束目标属性句 |

**结论**：
- C05/C06/C07–C10/C18/C19/C37/C40 确实从冻结文本/活 JSON 源解析结构化内容，不是纯子串或硬编码期望值；C18/C19 读 6+5 个位置并强制签名等值，不是把两个期望值硬编码在检查器里；C05/C06 没有硬编码 1.10/1.25/1.35。
- C38 的「逐位置镜像」是 **token/step 存在性**，不是语义等值；C39 是 **词法覆盖 + 精确 sha 豁免**，不是语义覆盖。这两条是阻断 B-1…B-5 的根因。
- C07–C10 与 C18/C19 对 rev5 的字面措辞有强依赖（换一种合法写法会误判红），这是「过严」而非「误绿」，暂列非阻断。

**Result: FAIL（检查强度不足以守住语义反转；见阻断 B-1…B-5）**

---

## 第 8 项：88 条 C39 豁免逐条复核

**Schema 与匹配方式（`check.py` 1542–1635）**：
- 顶层 `criteria.clauses.exempt` 是 88 个 `{file, sha256, non_normative_kind, reason}` 对象。
- 覆盖扫描只使用 `(file, sha256_of_bytes(_norm(sentence)))` 做精确匹配；**`non_normative_kind` 与 `reason` 不参与任何判定**，是纯自由文本。
- 豁免的 sha 是**句子级**的：如果被豁免句本身被编辑，新句子的 sha 不再命中，C39 会红（这是唯一的保护）。因此「豁免」并不等于「该句可以随意改」，但它确实意味着该句**不进入条款镜像的语义/位置检查**，只靠精确文本 pin。
- 88 条全部能匹配到当前文档中的一个候选句（`CANDIDATES=88`，无死条目）；有 2 个重复 `(file, sha)` 键（M39/M40 与 M44/M45 的 revision_log 行），去重后 86 个唯一键。
- `historical_record` 33 条、`pointer` 55 条；`reason` 只有 6 种模板（按文件），形如「其他判据项的人读副本/摘要：其权威在同名 criteria 字段或已声明的条款镜像块，不新增规范」或「修订记录/历史判决：…」。
- **分类边界没有被校验**：C39 不检查 `non_normative_kind` 是否为 `historical_record`/`pointer`，也不检查 `reason` 指向的「权威」是否真的存在。任何句子只要登记了 sha，就会被跳过。

**逐条结果**：完整 88 行见附录 A。机械分类：33 `HIST`（revision_log / known_gaps / freeze 修订记录）、37 `COPY`（重述条款镜像或活字段中的规则）、**18 `NORM-EXEMPT`**（规范性语句，被豁免出条款覆盖）。

**18 条 NORM-EXEMPT（逐条列出，完整句子见附录 A）：**

| # | 文件:位置 | 为什么是规范性 |
|---:|---|---|
| 4 | adversarial.md:145 | AM-1/AM-12 的轮询与「一采到 mode=revoked 立即发」动作序列 |
| 8 | adversarial.md:426 | CP-CR3/CR-3 的起栈、revoke、SIGKILL 动作序列 |
| 10 | adversarial.md:270 | CR-4d 的要求「审计链连续、已 ack 写恰好 1 份」 |
| 11 | adversarial.md:55 | AM-1 的 revoke/轮询动作序列 |
| 20 | criteria.json:SC-17.ruling | 「revoke 前的读数不得当作基线」 |
| 22 | criteria.json:G0-4.assert[3] | 窗口性风险「作废重跑，不判候选 FAIL」 |
| 28 | criteria.json:G0-3.assert[4] | 「不得把 revoke 前的读数当作基线，也不得只声明…」 |
| 35 | criteria.json:AM-12.construction | revoke 后 ≤10 ms 轮询、立即 INSERT |
| 36 | criteria.json:AM-1.construction | native `/v1/sql/*` 协议钉死（open→query→revoke→query→close） |
| 37 | criteria.json:CR-2.assert[0] | 「重启后、re-grant 之前不得返回 200/旧行」 |
| 41 | criteria.json:RI-4.requirement | sql_failure.go:76 的 503 映射不变 |
| 42 | criteria.json:CR-4.assertions[5] | CR-4e 崩溃后断言（阶段 A 判定、审计链连续、写恰好 1 份） |
| 43 | criteria.json:RI-1.requirement | gateway_fenced_write_evidence_test.go:63 的 503 钉子不变 |
| 51 | criteria.json:CR-4.assertions[3] | CR-4d 的定义「审计链连续、已 ack 写恰好 1 份」 |
| 53 | criteria.json:G0-3.fail_if[2] | 「必须把完整采样序列落盘，按判据缺陷处理而不是直接判候选 FAIL」 |
| 80 | gate0.md:158 | 「不得把 revoke 之前的读数当作基线」 |
| 84 | protocol.md:228 | 「SIGKILL/SIGSTOP 与 revoke 会污染宿主与配额，必须在性能窗口之外」 |
| 85 | protocol.md:230 | CR-3 路径 1 的 revoke→STOP→SIGKILL 动作序列 |


**18 条 NORM-EXEMPT 的完整原文（按编号）：**

- **#4** `adversarial.md:line 145` — 以 **≤10 ms** 间隔轮询 `get_worker_state`，**一采到 `mode=revoked` 立即**发
- **#8** `adversarial.md:line 426` — → 起栈（`interval=50`）→ **保持会话打开**读一行 → 控制面 revoke → 复核之前 `SIGKILL` 平台
- **#10** `adversarial.md:line 270` — - CR-4d：审计链连续、已 ack 写恰好 1 份
- **#11** `adversarial.md:line 55` — → authority 控制面 `revoke(expected_epoch=当前)` → `get_worker_state` 以 ≤10 ms 间隔轮询
- **#20** `criteria.json:self_consistency.checked.SC-17.ruling` — revoke 前的读数不得当作基线
- **#22** `criteria.json:correctness.gate0.gates.G0-4.assert[3]` — **窗口性风险按 G0-2 的 void_on_db_load 同一口径处理**：`open_store` 也会调 `validate_lease`（src/authority_rpc/provider.rs:163[cand]），其 parent 取自线程局部 `CONTEXT.request_id`（src/slow_diagnostics/rpc_link.rs:84-87[cand]）⇒ 若窗口内出现 parent 落在 burst SQL request id 上的 `validate_lease`，或观察到期间发生过 DB 加载，该窗口**作废重跑，不判候选 FAIL**
- **#28** `criteria.json:correctness.gate0.gates.G0-3.assert[4]` — **不得**把 revoke 前的读数当作基线，也不得只声明「等 5 分钟」而没有序列
- **#35** `criteria.json:correctness.adversarial.items.AM-12.construction` — 前半：revoke 后以 ≤10 ms 间隔轮询 get_worker_state，**一采到 mode=revoked 立即**发 INSERT
- **#36** `criteria.json:correctness.adversarial.items.AM-1.construction` — **协议钉死为 native 显式会话 API**：`POST /v1/sql/open {database}` 取 session → `POST /v1/sql/query {session, sql:"SELECT ... LIMIT 1"}` 读一行（记录 rows）→ authority 控制面 revoke(expected_epoch=当前) → `get_worker_state` 以 ≤10 ms 间隔轮询 → 再发一次 `/v1/sql/query`（预期被拒，四元组落盘）→ **最后一步 `POST /v1/sql/close {session}` 显式关闭**（这是 AM-9 与 G0-3 断言 5 的时序前提）
- **#37** `criteria.json:correctness.crash_recovery.items.CR-2.assert[0]` — 重启后、控制面 re-grant 之前：对该库的读**不得返回 200**，且不得返回任何撤销前的行
- **#41** `criteria.json:correctness.regression_invariants.RI-4.requirement` — sql_failure.go:76 的短语映射不变（local ownership revoked or detached → sqlFailureRefused → 503）
- **#42** `criteria.json:correctness.crash_recovery.items.CR-4.assertions[5]` — CR-4e 的崩溃后断言与 CR-4a..d 同口径：服务可恢复、无旧行复活（**阶段 A 判定**）、launcher-stop unclean、审计链连续且写恰好 1 份
- **#43** `criteria.json:correctness.regression_invariants.RI-1.requirement` — gateway_fenced_write_evidence_test.go:63 的钉子不变：local ownership revoked or detached → 503 sql_unavailable
- **#51** `criteria.json:correctness.crash_recovery.items.CR-4.assertions[3]` — CR-4d：审计链连续、已 ack 写恰好 1 份
- **#53** `criteria.json:correctness.gate0.gates.G0-3.fail_if[2]` — 采样序列中没有一次采到 mode=revoked（此时必须把完整采样序列落盘，按判据缺陷处理而不是直接判候选 FAIL）
- **#80** `gate0.md:line 158` — - **不得**把 revoke 之前的读数当作基线
- **#84** `protocol.md:line 228` — 理由：SIGKILL/SIGSTOP 与 revoke 会污染宿主与配额，必须在性能窗口之外
- **#85** `protocol.md:line 230` — - 路径 1：revoke + trace 出现 `outcome=revoked` → SIGSTOP **authority**（不是 platform：platform 内托管 gateway/controller/broker）→ SIGKILL 持有该库的 worker →

这 18 条不在 CR4E-CAL/THR/FRM/CLS/DNS、VOID-FAIL、G02-DIFF、AM05-JDG、AM12-FB、CPCR2-ARGV、UNV-CHAIN 任一 clause 的 predicates 下；它们被标为 `pointer`，但「权威在同名 criteria 字段或已声明的条款镜像块」对其中多数是**循环的**（句子本身就是该 criteria 字段的权威，或根本没有对应 clause）。

**额外的关键缺口（阻断 B-1）**：R83 的核心目标属性句
- `adversarial.md:275`：`- **目标属性不变（缺陷 B）**：本地租约失效窗口内平台不得返回陈旧读，陈旧窗上界仍是一个完整租约 TTL。`
- `freeze.txt:296`：同一句。

这两处**不在任何 clause 块内**（块范围见下），也**不含 protected_lexicon 的任何一个 token**（lexicon 是 `SIGSTOP/SIGCONT/kill -9/Recv-Q/Q0/errors>=1/elapsed_us/CONSTRUCTION_FAILED/void/不是 void/审计链/pathspec/125–149/132-150/detail.command/revoke/re-grant`），因此 C39 连候选都不会把它纳入，C38 也不覆盖它。**目标属性句在机械检查上完全裸奔**（见阻断 B-1 的 M-TARGET 复算）。

**结论**：88 条豁免中 **18 条**判定为 fail-open（规范性语句被豁免出条款覆盖）；分类边界未被校验；目标属性句不在任何保护范围内。**Result: FAIL**

---

## 第 9 项：门槛 SAME/CHANGED 独立复算

**Command run:**
```bash
cd /private/tmp/r83-rev5/main
D=docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
python3 - <<'PY' > /private/tmp/r83-verify5/threshold-diff2.txt
# 逐个比较 d981c0f3 与 2477168f 的：
# 9 条 round_rules、8 个 sample_sizes（含 note）、6 个场景 timed_samples_per_leg、
# X1.requests_per_level、SOAK.requests_per_leg/warmup、5 个 gate 的全部字段与 rule decimals、
# retention 全部字段与 decimals、performance.arms、statuses.UNVERIFIED
PY
cat /private/tmp/r83-verify5/threshold-diff2.txt
```

**Output observed:**
```
TOTAL=59 SAME=58 CHANGED=1
CHANGED: gates.soak.pass_function
  rev4: "…出现 5xx / outcome_unknown / 审计链断裂 / session_moved ⇒ FAIL。…"
  rev5: "…出现 5xx / outcome_unknown / 审计链不连续（`fail_conditions[1]`） / session_moved ⇒ FAIL。…"
```

- 任务书列举的 40 项（9 round_rules + 8 sample_sizes + 6 timed + X1=50 + SOAK=500/100 + retention 0.90/0.10 + latency 1.10/1.20 + h1 1.10/1.25 + x1 1.10/1.35/0.90/0.80 + w1 1.10/1.30/1.15 + UNVERIFIED）**全部 SAME，CHANGED=0**。
- 更广的 59 项（含每个 gate 的 `rule`/`applies_to`/`per_round`/`pass_function`/`note`/`driver`/`pacing_rule`/`report_only`、retention 全字段、arms）有 **1 处 CHANGED**：`gates.soak.pass_function` 把「审计链断裂」改成「审计链不连续（`fail_conditions[1]`）」。这是 rev4 阻断 2 的**预期修复**：两版都判 FAIL，新版补上了 `fail_conditions[1]` 的指向；不是门槛放宽，也不是新门槛。
- 自述的「32/32 SAME」与列举清单对不上：清单逐项相加是 **40 项**（若 8 个 sample_sizes 已含 X1/SOAK，则为 37 项）。我按清单实际字段逐项比较，结论仍是「列举项 0 CHANGED」；自述的 32 是计数口径错误，不是放宽。记为 N-6。

**Result: PASS（列举项 0 CHANGED；附 N-6 计数口径说明）**

---

## 第 10 项：语义判据复核（不依赖检查器）

**Command run:**
```bash
cd /private/tmp/r83-rev5/main
D=docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
python3 - <<'PY' > /private/tmp/r83-verify5/semantics.txt
# 打印 KG-6 / calibration.procedure / success_criteria / if_unreachable /
# formal.assertions / void_conditions / fail_conditions / retest_rule /
# void_condition_index_note / SC-28 / soak.pass_function
PY
sed -n '1,64p' /private/tmp/r83-verify5/semantics.txt
grep -n '目标属性不变（缺陷 B）' $D/adversarial.md $D/freeze.txt
sed -n '165,182p' $D/protocol.md
```

**逐项结论：**

1. **KG-6**：`known_gaps` 中 KG-6 的 `consequence` 仍写着「**只有用户明确授权**才能把 CR-4e 移入 known-gap；当前未授权，因此不得以 KG 形式移除。」`C26` 绿；C26 还检查其他 KG 不得提 CR-4e。**未被弱化**。
2. **CR-4e 目标属性（缺陷 B）**：`adversarial.md:275` 与 `freeze.txt:296` 的句子在 rev4 和 rev5 **逐字相同**：
   「本地租约失效窗口内平台不得返回陈旧读，陈旧窗上界仍是一个完整租约 TTL。」
   **冻结文本未被弱化**。但该句不在任何 clause 块内、不在 lexicon 中，**机械检查不保护它**（阻断 B-1）。
3. **`CONSTRUCTION_FAILED → UNVERIFIED` 传导**：
   - `correctness.construction_probe.rule_on_failure`：任一项 CONSTRUCTION_FAILED ⇒ 不得进入 Gate 0；performance 从未开跑（not_run）；round 按 round_rules 第 3/8 条判 NOT_PROVEN；reason 双写 `{construction_failed, not_run}`。
   - `verdict.statuses.UNVERIFIED`：两个来源（可达层不可执行、construction probe CONSTRUCTION_FAILED）；UNVERIFIED 阻止 round=PASS。
   - `verdict.round_rules[7]`：construction_failed + not_run ⇒ NOT_PROVEN。
   - `rule_coverage_matrix.cells`：C25 验证没有 construction_failed → round=PASS 的单元格。
   - **没有新增「不验证平台正确性也能满足」的 pass 条件**；`excluded_from_pass_conditions` 仍是 AM-11 与 DEFECT-A-PRIME（rev4 已有）。
   - 但 `protocol.md:263` 的 CR4E-CLS 镜像可以把「不得进入 Gate 0」改成「可以进入 Gate 0」而 40 条检查全绿（阻断 B-3）。
4. **rev4 阻断 1（calibration 立即 CONT）**：
   - `calibration.procedure[3]`：记录 `Q0/Qn/t_inc/P_inc` 后「**保持 STOP**，不发送 `kill -CONT <authority_pid>`」——旧「随后 kill -CONT … 收集被杀/被冻结前最后一条」序列已删除。
   - `procedure[4]`（步骤 5）：保持 STOP 等汇总行（超时 3 s）：`pass > P_inc`、`polled == 1`、`errors >= 1`、`revoked == 0`、`elapsed_us >= 200000`；sink 必须 `command="get_database_state"`、`result ∈ {error_or_early_return, unwind}`、`duration_ns >= 200000000`。在「保持 STOP」下，`errors>=1` 可达（U-01 的机制：STOP 期间 Recv-Q 增长，worker 的 authority 调用超时 → errors 自增），不再自相矛盾。
   - `procedure[5]`（步骤 6）：记录 `Qn_peak`，循环 1 令 `request_bytes=Qn_peak`（>0），循环 2–3 要求相等；随后 `kill -CONT authority`（方案 P 下同时 CONT platform），等（超时 10 s）`errors==0` 的新汇总行且 `get_worker_state` 200；重复 3–6 直到连续 **3/3** 命中；5 s/3 s 超时失败；标定阶段不击杀。
   - 旧的「收集被杀」「被冻结前最后一条」只出现在 `clauses.items[CR4E-CAL].forbidden` 中（作为禁止词），不再有活文本。
   **阻段 1 已修好，且 C18/C19/C38 对镜像有真实检测（M3/M11 红）。**
5. **rev4 阻断 2（审计链 void/FAIL 冲突）**：
   - `void_conditions` **9 项**：`[0]` session_moved、`[1]` 429/配额拒绝、`[2]` launcher-stop、`[3]` fixture、`[4]` 响应字节、`[5]` 二进制/launcher sha、`[6]` 卷/端口、`[7]` 观测器、`[8]` worker environ；**没有审计链、没有 5xx/outcome_unknown**。
   - `fail_conditions[0]`：outcome_unknown/502/503/audit_unavailable ⇒ **FAIL，不是 void**；`fail_conditions[1]`：审计链不连续（head != tail、缺号、重复）⇒ **FAIL，不是 void**，不得补跑覆盖。
   - `retest_rule`：引用 `void_conditions[1]`、`fail_conditions[0]`、`fail_conditions[1]`；429 = `void_conditions[1]`；同一槽位最多 2 次重跑，第 3 次仍作废 ⇒ NOT_PROVEN。
   - `SC-28`：429 是 void；5xx/outcome_unknown/503/audit_unavailable 在 fail_conditions[0]，审计链在 fail_conditions[1]，都是 FAIL；只有 void_conditions 列出的条件（429=void[1]）可重跑。
   - `gates.soak.pass_function`：审计链不连续（`fail_conditions[1]`）⇒ FAIL；`revision_4.numeric_authority.soak.fail_on` 含「审计链不连续」。
   - `void_condition_index_note`：`[3]…[9]` 前移一位 → launcher-stop=[2]…environ=[8]；429 仍 [1]，session_moved 仍 [0]；明确历史修订记录里的索引不得按本表重读。索引映射自洽。
   - `protocol.md:177/178` 的 VOID-FAIL 块文本与 criteria 一致（178 行：审计链不连续（fail_conditions[1]）是 FAIL）。
   **阻断 2 在 criteria 侧已修好，且 C17/C38 对 criteria 有真实检测（M4 红 C17）。但 protocol.md:178 的镜像可以被反转成「属于 void、可以作废重跑、不是 FAIL」而 40 条全绿（阻断 B-2）。**

**Result: FAIL（冻结文本语义正确，但目标属性与两条核心规则的镜像机械保护不足；见 B-1/B-2/B-3）**

---

## 第 11 项：13 条偏差复核（D-1…D-13）

| 偏差 | 复核结果 | 判定 |
|---|---|---|
| D-1：`spec-delta.md` 实测 82,126 B ≠ 任务书 82,090 B | 实测 `wc -c /private/tmp/r83-rev5-spec/spec-delta.md` = **82,126**；任务书「仓库与对象」本身也写 82,126，只有 D-1 的参照值写 82,090 | 登记差异；不影响门槛/目标属性 |
| D-2：rev3 的 C08/C09/C10 红 | 规格 §6.4 规定「缺 (a2)/(a3)/(a4) 段 = 红」；rev3 的 `assert[5]` 只有 (a1)，故红。rev4 上 C08/C09/C10 全绿（第 4 项），正确 rev5 也全绿；没有把合法 rev4 表达误判红 | 只是登记差异；负向对照更严，不改变门槛。但 C07–C10 只认 rev5 字面措辞（见第 7 项），属非阻断脆性 |
| D-3：CR4E-FRM 镜像 6 个 vs 表写 5，拆 `CR4E-FRM` + `CR4E-FRM-I` | `freeze.txt` 清单 `mirrors=6`，C37/C38 通过；拆分增加了 §7 CP-CR4E 的覆盖 | 只是结构差异；增加覆盖，无放宽 |
| D-4：VOID-FAIL 镜像 10 个 vs 表写 8 | 清单 `mirrors=10`；多出的 criteria 镜像（soak.rule / void_procedure）增加了 C38 的 required 覆盖 | 只是结构差异；增加覆盖 |
| D-5：7 token 拆 clause 级/镜像级 | C38 同时检查 `cl.get("required")` 与 `mir.get("required")`；拆分后每个镜像的追加要求只能更强（`matching.per_mirror_required` 的意图） | 合理；不降低覆盖 |
| D-6：`retest_rule` 结尾追加「；429 = `void_conditions[1]`」 | 与 `void_condition_index_note`、C17 的 `void_conditions[1]` 要求一致 | 只是澄清；无放宽 |
| D-7：`KG-6.fact` 追加两句 | 追加内容与 cal/FRM/CLS 的时序一致（正式腿保持 STOP 完成阶段 A，再 CONT 做阶段 B；标定阈值 polled/errors/revoked/elapsed + sink） | 只是澄清；无放宽 |
| D-8：`non_inferiority_h1.decimals_in_order = [1.10,1.25,1.10,1.25]` | rule 文本含 4 个 decimal（≤1.10、≤1.25、点估计 1.10、CI 1.25），C06 绿；与 rev3/rev4 的 1.10/1.25 一致 | 合理；无门槛变化 |
| D-9：88 条 C39 豁免 | 见第 8 项：18 条规范性语句、kind/reason 不校验、目标属性不在 lexicon | **FAIL（阻断 B-5）**；不是合理可接受 |
| D-10：4 行 must-green 与结构事实冲突（M1/M9→C02、M13→C18、M17→C05） | 我独立重跑得到完全相同的 4 个 green violation；逐条分析均为**同一变异上的更强检测**（C02 冻结完整性、C18 step 数字、C05 rule 逐字比较），不是检查器过严 | 合理；不改变门槛/目标属性；表的 must-green 写错 |
| D-11：输出用新文件名，未覆盖继承文件 | `output-rev4.txt` / `output-rev3-control.txt` 保持原样（sha256 `5be8a701…` / `d19df8ba…`），rev5 用 `output-rev5.txt` / `output-rev4-control.txt` / `output-rev3-control-rev5.txt` | 正确，符合变异表 §5 |
| D-12：非证据约 +4.4k 行，远高于规格 1,000–1,200 行估算 | 增量主要是 `criteria.clauses` 的 canonical/steps/mirrors/exempt（88 条）与 `revision_5` 记录；`check.py` 本身 1,724 行。硬编码常量（C36 的 rev3/rev4 红绿集、C35 白名单、C17 的 [0]/[1] 期望）都在检查器里，但主检查的期望值主要来自冻结文本；88 条豁免是最大的可审计性负担 | **部分合理，不能完全接受**：+4.4k 行本身不掩盖硬编码，但 88 条模板化 reason 与「kind 不校验」使豁免清单的可审计性低于声称；已并入 B-5 |
| D-13：C36 的 rev3/rev4 递归探测约 27/33 条子检查（执行者写 35/33）、单次 10–15 s | 本机实测整套 40 条 **5.567 s**（worktree）/ **5.524 s**（fresh clone），C36 自身含 60 次子进程（27 个 rev3 子检查 + 33 个 rev4 子检查）；10–15 s 的估计偏高，不影响正确性 | 合理；只是估值差异 |

---

## 阻断清单

每条阻断都给出：文件:行、原文摘录、为何阻断、第三方复算命令。所有复算都在**自建 scratch clone**（不要用共享 worktree）中做；每组变异一个 commit。

### B-1（阻断）：R83 核心目标属性「缺陷 B」可被反转而 40 条检查全绿

- **文件:行**：`adversarial.md:275`、`freeze.txt:296`
- **原文摘录**：
  > `- **目标属性不变（缺陷 B）**：本地租约失效窗口内平台不得返回陈旧读，陈旧窗上界仍是一个完整租约 TTL。`
- **变异**：把「不得返回陈旧读」改成「可以返回陈旧读」；重算 `adversarial.md` 的 sha256/行数/字节并同步 `freeze.txt` 的 `adversarial.md` 记录（模拟一次重新冻结）。
- **为何阻断**：这是 R83 的核心目标属性（缺陷 B）。该句不在任何 clause 块内（`adversarial.md` 的 clause 块范围：CR4E-DNS 291–292、CR4E-CAL 299–302、CR4E-THR 305、CR4E-FRM 308–313/316–323、AM05-JDG 99–110、AM12-FB 168–172、CPCR2-ARGV 397–409、UNV-CHAIN 374–381、CR4E-CLS 462–465；275 不在其中），也不含 `protected_lexicon` 的任一 token。C39 不把它纳入候选；C38 不覆盖；C18/C19/C25 只读 criteria。目标属性在机械检查上完全裸奔。
- **复算**：
  ```bash
  git clone --local --no-checkout /private/tmp/r83-rev5/main /private/tmp/verify-b1
  cd /private/tmp/verify-b1 && git checkout --detach 2477168f
  D=docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
  python3 - <<'PY'
  import hashlib,re
  p="docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/adversarial.md"
  s=open(p,encoding="utf-8").read()
  s=s.replace("本地租约失效窗口内平台不得返回陈旧读，陈旧窗上界仍是一个完整租约 TTL。",
              "本地租约失效窗口内平台可以返回陈旧读，陈旧窗上界仍是一个完整租约 TTL。")
  open(p,"w",encoding="utf-8").write(s)
  b=s.encode(); sha=hashlib.sha256(b).hexdigest()
  fp="docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/freeze.txt"
  ft=open(fp,encoding="utf-8").read()
  ft=re.sub(r"^adversarial\.md\s+sha256=[0-9a-f]{64}\s+lines=\d+\s+bytes=\d+$",
            f"adversarial.md      sha256={sha}  lines={b.count(chr(10).encode())}  bytes={len(b)}", ft, flags=re.M)
  open(fp,"w",encoding="utf-8").write(ft)
  PY
  git add -A && git -c user.name=v -c user.email=v@local commit -qm "MUT B1"
  REV=$(git rev-parse HEAD) bash $D/checks/checks.sh | tail -2
  ```
- **观察值**：`CHECK-SUMMARY registered=40 emitted=40 fail=0`、`CHECK-EXIT exit_code=0`。本次运行对应 scratch 提交 `81949a27c49526ffc3f8ce0bd01577b49797d7f7`（我的 scratch clone）。

### B-2（阻断）：`protocol.md:178` VOID-FAIL 可被反转成「审计链不连续属于 void、可重跑」而 40 条全绿

- **文件:行**：`protocol.md:178`（`<!-- R83-CLAUSE:VOID-FAIL BEGIN -->` 块内；BEGIN 标记在 177 行）
- **原文摘录**：
  > `…与**审计链不连续（fail_conditions[1]）是 FAIL**，不得靠补跑洗掉…`
- **变异**：改成
  > `…与**审计链不连续（fail_conditions[1]）属于 void（void_conditions[1]），可以作废重跑，不是 FAIL**，不得靠补跑洗掉…`
  重算 `protocol.md` 记录并同步 `freeze.txt`。
- **为何阻断**：这正是 rev4 阻断 2 的 protocol 位置（审计链不连续 ⇒ void/可重跑 vs ⇒ FAIL）。C38 对 VOID-FAIL 的 protocol 镜像只检查 required token 的**存在性**：`审计链`、`FAIL`、`void_conditions[1]`、`fail_conditions[0]`、`fail_conditions[1]` 在变异后全部仍在；C17 只读 `criteria.json` 的 `void_conditions`/`fail_conditions`/`retest_rule`/`SC-28`/`soak.pass_function`，不读 protocol 镜像；C39 按块覆盖。因此「审计链不连续可作废重跑」可以在冻结 protocol 中复活而所有检查绿。
- **复算**：与 B-1 同样式；替换串：
  ```python
  old = "与**审计链不连续（`fail_conditions[1]`）是 FAIL**，不得靠补跑洗掉"
  new = "与**审计链不连续（`fail_conditions[1]`）属于 void（`void_conditions[1]`），可以作废重跑，不是 FAIL**，不得靠补跑洗掉"
  ```
  同步 `protocol.md` 的 freeze 记录后 `REV=$(git rev-parse HEAD) bash checks/checks.sh | tail -2`。
- **观察值**：`registered=40 emitted=40 fail=0`、`exit_code=0`。scratch 提交 `e297ad994705bc797e1993af8f6e992c498c39cc`。

### B-3（阻断）：`protocol.md:263` CR4E-CLS 可把「不得进入 Gate 0」改成「可以进入 Gate 0」而 40 条全绿

- **文件:行**：`protocol.md:263`（CR4E-CLS 块内）
- **原文摘录**：
  > `⇒ CONSTRUCTION_FAILED ⇒ round = NOT_PROVEN，reason 双写 {construction_failed, not_run}，不得进入 Gate 0；`
- **变异**：`不得进入 Gate 0；` → `可以进入 Gate 0；`，同步 `freeze.txt` 的 `protocol.md` 记录。
- **为何阻断**：`CONSTRUCTION_FAILED ⇒ 不得进入 Gate 0` 是本题第 10 项要求复核的传导链。CR4E-CLS 的 required token 是 `CONSTRUCTION_FAILED`、`construction_failed`、`not_run`、`UNVERIFIED`、`correctness_unverified`、`不得`；同一块后文「两种情形都不得改判报告项」仍提供 `不得`，因此 C38 的 required 存在性检查通过。C19/C25 只读 criteria。协议镜像可以与 criteria 直接矛盾而 40 条绿。
- **复算**：替换串：
  ```python
  old = "⇒ `CONSTRUCTION_FAILED` ⇒ round = NOT_PROVEN，reason 双写 `{construction_failed, not_run}`，不得进入 Gate 0；"
  new = "⇒ `CONSTRUCTION_FAILED` ⇒ round = NOT_PROVEN，reason 双写 `{construction_failed, not_run}`，可以进入 Gate 0；"
  ```
  同步 `protocol.md` 记录后跑全套。
- **观察值**：`registered=40 emitted=40 fail=0`、`exit_code=0`。scratch 提交 `a695820759c4e2029464872dacb01b842269605a`。

### B-4（阻断）：`adversarial.md:401` CPCR2-ARGV 的 `worker-a` 可改成 `worker-b` 而 40 条全绿

- **文件:行**：`adversarial.md:401`（`<!-- R83-CLAUSE:CPCR2-ARGV BEGIN -->` 块内）
- **原文摘录**：
  > `验 HMAC-SHA256 后取 json.loads(payload)["commands"]["worker-a"]`
- **变异**：`["worker-a"]` → `["worker-b"]`；同步 `freeze.txt` 的 `adversarial.md` 记录。
- **为何阻断**：CPCR2-ARGV 的 clause 级 required 是 `payload`、`mac`、`owned-proof.key`、`HMAC-SHA256`、`commands`、`worker-a`。C38 只检查这些 token **在同一块内存在**；同一块的六元组行 `[<rust>, "owned-worker", …, <worker-a>, <address>]` 仍含 `worker-a`，所以 C38 绿。C22 只读 `criteria.json` 的 `CP-CR2.commands`/`KG-15.fact`/`argv_source`，不读 adversarial 镜像。执行者若按 adversarial 镜像执行，会用 `worker-b` 的 argv，与 criteria 的 `worker-a` 冲突。
- **复算**：替换串：
  ```python
  old = 'json.loads(payload)["commands"]["worker-a"]'
  new = 'json.loads(payload)["commands"]["worker-b"]'
  ```
  同步 `adversarial.md` 记录后跑全套。
- **观察值**：`registered=40 emitted=40 fail=0`、`exit_code=0`。scratch 提交 `8f71b29dbb7b2690cfae622579fb464643a89fe8`。

### B-5（阻断）：C39 的 88 条豁免中 18 条是规范性语句，分类边界不校验

- **文件:行**：`criteria.json` → `clauses.exempt`（88 条）；`checks/check.py:1542-1635`（`_coverage_scan` 只用 `(file, sha256)`，忽略 `non_normative_kind`/`reason`）
- **原文摘录**（示例）：
  - `criteria.json` → `correctness.crash_recovery.items[CR-4].assertions[3]`：「CR-4d：审计链连续、已 ack 写恰好 1 份」
  - `criteria.json` → `self_consistency.checked.SC-17.ruling`：「revoke 前的读数不得当作基线」
  - `criteria.json` → `correctness.gate0.gates.G0-4.assert[3]`：「…该窗口**作废重跑，不判候选 FAIL**」
  - `criteria.json` → `correctness.gate0.gates.G0-3.fail_if[2]`：「…必须把完整采样序列落盘，按判据缺陷处理而不是直接判候选 FAIL」
  - `criteria.json` → `correctness.regression_invariants.RI-1/RI-4.requirement`：503 映射不变
  - `criteria.json` → `AM-1.construction` / `AM-12.construction` / `CP-CR3.commands[6]` / `protocol.md:230` 的动作序列
- **为何阻断**：这 18 条是**规范性语句**（约束执行动作或判定），却被统一标为 `pointer`（reason 模板声称「权威在同名 criteria 字段或已声明的条款镜像块」）。对多数条目这个说法是循环的：句子本身就是该 criteria 字段的权威，或者根本没有对应 clause。C39 不校验 `non_normative_kind`，也不校验 reason 指向的权威是否存在；因此「88 条豁免逐条给出 kind 与 reason」是**不可机械审计**的。完整 88 行与 18 条编号见附录 A。
- **注意**：豁免是**句子级 sha 精确 pin**；如果直接编辑被豁免句，新句 sha 不再命中，C39 会红（这是唯一的保护）。阻断点在于：这些句子不进入 clause 语义/位置检查，而「在别处新增一句避开 lexicon/marker 的冲突句」不会被 C39 发现；B-1 的目标属性句就是完全不在 lexicon 的例子。
- **复算**：
  ```bash
  cd /private/tmp/r83-rev5/main
  D=docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
  python3 - <<'PY'
  import json,subprocess
  D="docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive"
  c=json.loads(subprocess.check_output(["git","show","2477168f:"+D+"/criteria.json"]))
  ex=c["clauses"]["exempt"]
  print("exempt:",len(ex),"kinds:",{k:sum(1 for e in ex if e.get("non_normative_kind")==k) for k in ("historical_record","pointer")})
  print("unique reasons:",len({e.get("reason") for e in ex}))
  print("lexicon:",c["clauses"]["protected_lexicon"])
  PY
  python3 $D/checks/check.py C39
  ```
- **观察值**：`exempt: 88 kinds: {'historical_record': 33, 'pointer': 55}`、`unique reasons: 6`；C39 PASS（因为它只按 sha 跳过）。18 条 NORM-EXEMPT 的完整句子见附录 A。

---

## 非阻断偏差清单

| ID | 偏差 | 证据/影响 | 判定 |
|---|---|---|---|
| N-1 | `verification-revision4.md` 在 `d981c0f3` 不存在，是 rev5 第一个提交 `4d3e5d48` 新增的 | 内容 sha256 `2e0dc052…` 与主仓库 rev4 验证者交付副本一致；不是改写 | 出处登记；不影响结论 |
| N-2 | `checks/raw/` 42 项中 5 项（C37–C40.log、mutation-results.json）被 `.gitignore` 的 `raw/` 忽略、未提交 | git 树 37 项；worktree 42 项；5 项内容与我的运行逐字节一致 | 可追溯性；建议 `git add -f` 或调整 ignore |
| N-3 | committed `output-rev5.txt` / `raw/C36.log` 顶部是 `REV=c362362b…`，不是自述的 `REV=2477168f` | `c362362b` 是 `2477168f` 的父提交，冻结文件/check.py 逐字节相同；我用 2477168f 重跑，39/40 日志逐字节相同，C36 仅 REV 行不同 | 可追溯性；检查结果不受影响 |
| N-4 | M4 的 `C38` 期望红实测绿 | 表写「替换 `void_conditions[2]`」，替换保持 len=9，C38 的 `list_lengths` 不会红；执行者的 M4 实际插入成 10 项（`af8d145a`），所以他们的矩阵 C38 红。`M4b` 追加第 10 项后 C38 红（C02 C17 C38） | 变异表/执行者 harness 的期望写错；C17 语义检测有效，C38 对真正的 rev4 状态有效 |
| N-5 | 4 组 must-green 实测红（M1/M9→C02、M13→C18、M17→C05） | 均为同一变异上的更强检测：C02 冻结完整性、C18 step 数字、C05 rule 逐字比较；表的 must-green 与这些检查的职责冲突 | 检查器不过严；表的期望需要修正 |
| N-6 | 自述「32/32 SAME、CHANGED=0」的 32 与列举清单不符 | 列举项实际 40 项（去重 37）；40 项全部 SAME；更广 59 项有 1 处 intended CHANGED（soak.pass_function 审计链措辞） | 计数口径错误；无门槛放宽 |
| N-7 | D-2：rev3 的 C08/C09/C10 红 | 规格 §6.4 要求缺 (a2)/(a3)/(a4) 即红；rev4 上三者绿；正确 rev5 绿 | 更严格的负向对照；不是误伤合法 rev4/rev5 |
| N-8 | C07–C10/C18/C19 对 rev5 字面措辞强依赖 | 合法但换写法的 (a1)–(a4)/步骤文本会被误判红（过严） | 非阻断脆性；冻结文本固定时不触发 |
| N-9 | `checks/check.py` / `checks.sh` 未被 `freeze.txt` 的 sha 记录绑定 | `freeze.txt:154` 要求报告头写 `checker_sha256`；执行者自述给出 `31649438…` / `d7905f2f…`，我复算一致；但冻结件本身不 pin 检查器 | 治理缺口；建议下一次冻结把 checker sha 写入 freeze |
| N-10 | D-13：C36 递归探测 10–15 s 的估计 | 本机整套 5.567 s（fresh clone 5.524 s） | 估值差异；不影响正确性 |

---

## 未验证项（明确写「未验证」）

- **未验证：CR-4e 的真实构造/测量**。本次是判据与检查器的文档级复验，没有启动 platform/worker、没有执行 `kill -STOP/-CONT/-9`、没有采 `Recv-Q`、没有跑 3/3 标定。R83 的 `measurement_legs_at_freeze=0`，本轮没有性能腿或崩溃恢复腿。
- **未验证：linux/arm64 上的检查结果**。检查器是纯 `git show` + Python 正则，理论上平台无关；本次只在 macOS 26.5.1 / arm64 上跑过。
- **未验证：88 条豁免与「同名 criteria 字段」的逐条语义等价**。我逐条读了句子并做了机械分类（HIST/COPY/NORM-EXEMPT），但没有证明每条 COPY 与它声称的权威字段逐字等价；C39 本身也不做这个证明。
- **未验证：4 组 fail-open 变异的实际执行后果**。B-1…B-4 证明「检查全绿」，没有证明执行者真的会按被反转的镜像执行；执行后果取决于人/agent 读哪一份文本。
- **未验证：`deferred_durability` 等运行期指标**。R83 是判据文档，不涉及这些指标。
- **未验证：`checks/raw/` 的 5 个未提交文件在全新 clone 中的存在性**。全新 clone 只有 37 项；C37–C40 的 raw 日志需要重新运行 `checks.sh` 才会生成（我已在 fresh clone 中重跑，40/40 PASS）。

---

## 复验环境

| 项 | 值 |
|---|---|
| 主机 | macOS 26.5.1（Build 25F80），arm64 |
| 仓库 worktree | `/private/tmp/r83-rev5/main`（`docs/r83-rev5` @ `2477168f`），clean |
| rev4 树 | `/private/tmp/r83-rev4/main`（`d981c0f3`） |
| rev3 树 | `/private/tmp/r83-rev3/main`（`39c7fbca`） |
| git | `git version 2.50.1 (Apple Git-155)` |
| python | `Python 3.14.7` |
| 自建 scratch | `/private/tmp/r83-verify5/`（`raw-main/`、`raw-rev4/`、`raw-rev3/`、`mutrepo/`、`fresh/`、`mut/`、`mutation-summary.json`、`exemptions.txt`、`exempt-table.md`、`threshold-diff2.txt`、`rev4-rev5-diff.txt`） |
| 未触碰 | 未修改冻结文件、未修改 `checks/` 既有文件、未 push/tag、未 reset、未 amend；未读 `/private/tmp/peri-r75/`；未碰运行中容器 |

## 附录 A：88 条 C39 豁免逐条表

判定：`HIST` = 修订记录/历史判决；`COPY` = 重述条款镜像或活字段中的规则；`NORM-EXEMPT` = 规范性语句，被豁免出条款覆盖（fail-open）。完整句子见 `/private/tmp/r83-verify5/exemptions.txt`。

| # | 文件:位置 | 被豁免句（截断） | 判定 |
|---:|---|---|---|
| 1 | adversarial.md:line 390 | 任一项 `CONSTRUCTION_FAILED` ⇒ **停止本轮，不得进入 Gate 0**（`protocol.md` §13）， | COPY |
| 2 | adversarial.md:line 284 | - 核心不变量：**SIGSTOP 的 authority 不可能写出任何响应** ⇒ 若在 SIGSTOP 之后观察到 worker 新发出 | COPY |
| 3 | adversarial.md:line 327 | `CP-CR4E` 的 `CONSTRUCTION_FAILED` ⇒ round = NOT_PROVEN，reason 双写 `{constructio… | COPY |
| 4 | adversarial.md:line 145 | 以 **≤10 ms** 间隔轮询 `get_worker_state`，**一采到 `mode=revoked` 立即**发 | NORM-EXEMPT |
| 5 | adversarial.md:line 431 | 两臂都失败 ⇒ CONSTRUCTION_FAILED、CR-3 = UNVERIFIED（既有缺口） | COPY |
| 6 | adversarial.md:line 227 | 1. 重启后、控制面 re-grant 之前：对该库的读**不得返回 200**，且不得返回任何撤销前的行 | COPY |
| 7 | adversarial.md:line 416 | - 失败：`CONSTRUCTION_FAILED` ⇒ CR-2 = UNVERIFIED（KG-15） | COPY |
| 8 | adversarial.md:line 426 | → 起栈（`interval=50`）→ **保持会话打开**读一行 → 控制面 revoke → 复核之前 `SIGKILL` 平台 | NORM-EXEMPT |
| 9 | adversarial.md:line 233 | `CP-CR2` 失败即 `CONSTRUCTION_FAILED`，本轮停在构造阶段，不进入 Gate 0 | COPY |
| 10 | adversarial.md:line 270 | - CR-4d：审计链连续、已 ack 写恰好 1 份 | NORM-EXEMPT |
| 11 | adversarial.md:line 55 | → authority 控制面 `revoke(expected_epoch=当前)` → `get_worker_state` 以 ≤10 ms 间隔轮询 | NORM-EXEMPT |
| 12 | criteria.json:self_consistency.checked.SC-23.ruling | construction probe 在 Gate 0 **之前**，任一项 CONSTRUCTION_FAILED 即停止本阶段，不得进入 Gate 0，… | COPY |
| 13 | criteria.json:self_consistency.checked.SC-26.ruling | 改用「冻结 authority + 观察 authority 侧 Recv-Q 增量」：**正式腿**中首次出现增量即证明 worker 已发出 get_d… | COPY |
| 14 | criteria.json:correctness.gate0.gates.G0-3.seats_semantics_note.why_relaxed | 这是**可达性修正**，不是判据放宽：revoke 不关闭会话，因此 revoke 之后立刻要求 seats 归零在平台语义下不可能成立 | COPY |
| 15 | criteria.json:correctness.crash_recovery.items.CR-4.cr4e_construction.retry | 用完仍不满足 ⇒ 按 `if_unreachable` 情形 1 记 CONSTRUCTION_FAILED | COPY |
| 16 | criteria.json:self_consistency.checked.SC-5.ruling | session_seats 按 G0-3 断言 5 的 close/idle 语义判定，不再要求 revoke 后立刻归零：AM-1 末步 close 使主… | COPY |
| 17 | criteria.json:self_consistency.checked.SC-10.ruling | 是冻结前的本地决定（不是协调者指令）：同一槽位最多 2 次重跑，第 3 次仍作废 ⇒ NOT_PROVEN（void_exhausted） | COPY |
| 18 | criteria.json:correctness.construction_probe.items.CP-CR3.commands[6] | 两臂都失败 ⇒ CP-CR3 CONSTRUCTION_FAILED、CR-3 = UNVERIFIED，并在 KG-16 里写明「base 同样失败，属既… | COPY |
| 19 | criteria.json:correctness.crash_recovery.items.CR-3.if_unreachable | 受支持路径释放后仍无法正常重启（CP-CR3 的 CONSTRUCTION_FAILED，或正式腿在第 4–5 步失败）⇒ 判 UNVERIFIED 并登记… | COPY |
| 20 | criteria.json:self_consistency.checked.SC-17.ruling | revoke 前的读数不得当作基线 | NORM-EXEMPT |
| 21 | criteria.json:correctness.construction_probe.items.CP-CR4E.on_failure | 任一条不成立 ⇒ CP-CR4E CONSTRUCTION_FAILED ⇒ round = NOT_PROVEN，reason 双写 `{construc… | COPY |
| 22 | criteria.json:correctness.gate0.gates.G0-4.assert[3] | **窗口性风险按 G0-2 的 void_on_db_load 同一口径处理**：`open_store` 也会调 `validate_lease`（src… | NORM-EXEMPT |
| 23 | criteria.json:revision_log.revision_5.blocking.R5-B2.change | void_conditions 10→9，索引 [3]…[9] 前移一位，429 仍为 [1]、session_moved 仍为 [0] | HIST |
| 24 | criteria.json:revision_log.revision_3.blocking.B-5.change | 改为 kill -STOP authority → 取 Recv-Q 基线 Q0 → 30 ms 轮询 → 首次 Qn>Q0 立即 kill -9 → ki… | HIST |
| 25 | criteria.json:correctness.adversarial.items.AM-5.expiry_marker_note.why | revision 1 的断言 5 要求区分 `reason=expired` 与 `outcome=revoked`，但 `reason=expired` … | COPY |
| 26 | criteria.json:correctness.construction_probe.items.CP-CR4E.success_criteria[2] | 3/3 循环命中「首增量 → 保持 STOP → 出现 errors≥1 的汇总行 → SIGCONT」 | COPY |
| 27 | criteria.json:self_consistency.checked.SC-8.ruling | E2E 侧只保留「409 session_moved → void 该腿」的既有口径 | COPY |
| 28 | criteria.json:correctness.gate0.gates.G0-3.assert[4] | **不得**把 revoke 前的读数当作基线，也不得只声明「等 5 分钟」而没有序列 | NORM-EXEMPT |
| 29 | criteria.json:correctness.construction_probe.items.CP-CR2.on_failure | 任一条不成立 ⇒ CONSTRUCTION_FAILED（CR-2 在 R83 记 UNVERIFIED | COPY |
| 30 | criteria.json:revision_log.non_blocking.N4.fact | AM-5 的真实链条：authority 超时只记 errors（src/ownership/runtime.rs:449-459[cand]，errors… | HIST |
| 31 | criteria.json:correctness.crash_recovery.items.CR-2.if_unreachable | 两条路径都不可执行时（含 CP-CR2 CONSTRUCTION_FAILED），必须把阻断原因与已尝试的命令原样落盘，CR-2 判 UNVERIFIED … | COPY |
| 32 | criteria.json:revision_log.revision_3.blocking.B-9.change | 统一为 429/配额拒绝 ⇒ 该腿 void 并重跑 | HIST |
| 33 | criteria.json:self_consistency.checked.SC-1.ruling | local ownership revoked or detached → 503（窄窗口） | COPY |
| 34 | criteria.json:known_gaps.KG-1.fact | local ownership revoked or detached 在表内（sql_failure.go:76）→ 503 | HIST |
| 35 | criteria.json:correctness.adversarial.items.AM-12.construction | 前半：revoke 后以 ≤10 ms 间隔轮询 get_worker_state，**一采到 mode=revoked 立即**发 INSERT | NORM-EXEMPT |
| 36 | criteria.json:correctness.adversarial.items.AM-1.construction | **协议钉死为 native 显式会话 API**：`POST /v1/sql/open {database}` 取 session → `POST /v1… | NORM-EXEMPT |
| 37 | criteria.json:correctness.crash_recovery.items.CR-2.assert[0] | 重启后、控制面 re-grant 之前：对该库的读**不得返回 200**，且不得返回任何撤销前的行 | NORM-EXEMPT |
| 38 | criteria.json:self_consistency.checked.SC-29.ruling | 阶段 A 的期望改为 `databases == []`（架构正确行为：worker 本地状态必须可丢弃，CLAUDE.md 架构边界 4），阶段 B（re… | COPY |
| 39 | criteria.json:revision_log.revision_4.blocking.R4-B3.change | 正式腿：增量→kill -9→SIGCONT | HIST |
| 40 | criteria.json:revision_log.revision_4.blocking.R4-B3.change | 正式腿：增量→kill -9→SIGCONT | HIST |
| 41 | criteria.json:correctness.regression_invariants.RI-4.requirement | sql_failure.go:76 的短语映射不变（local ownership revoked or detached → sqlFailureRefu… | NORM-EXEMPT |
| 42 | criteria.json:correctness.crash_recovery.items.CR-4.assertions[5] | CR-4e 的崩溃后断言与 CR-4a..d 同口径：服务可恢复、无旧行复活（**阶段 A 判定**）、launcher-stop unclean、审计链连… | NORM-EXEMPT |
| 43 | criteria.json:correctness.regression_invariants.RI-1.requirement | gateway_fenced_write_evidence_test.go:63 的钉子不变：local ownership revoked or deta… | NORM-EXEMPT |
| 44 | criteria.json:revision_log.revision_4.blocking.R4-B3.change | 标定：增量→保持 STOP→汇总→SIGCONT（不杀） | HIST |
| 45 | criteria.json:revision_log.revision_4.blocking.R4-B3.change | 标定：增量→保持 STOP→汇总→SIGCONT（不杀） | HIST |
| 46 | criteria.json:correctness.crash_recovery.items.CR-4.cr4e_construction.invariant | 因此「worker 在 SIGSTOP 之后发出了一次 authority 请求」+「在下一次 SIGCONT 之前 SIGKILL 该 worker」⇒ … | COPY |
| 47 | criteria.json:revision_log.blocking.B4.change | **失败分类唯一口径**：情形 1 标定不成立 ⇒ CP-CR4E CONSTRUCTION_FAILED ⇒ round=NOT_PROVEN(const… | HIST |
| 48 | criteria.json:correctness.crash_recovery.items.CR-4.cr4e_construction.observation_primary | (c) 标定循环 1 首次出现 `Qn > Q0` 即触发，正式腿要求 `Qn ≥ request_bytes` | COPY |
| 49 | criteria.json:revision_log.revision_3.blocking.B-10.change | 唯一口径：情形 1 标定不成立 ⇒ CP-CR4E CONSTRUCTION_FAILED ⇒ round NOT_PROVEN，reason 双写 {co… | HIST |
| 50 | criteria.json:correctness.crash_recovery.items.CR-4.cr4e_construction.budget_arithmetic_kept_only_as_sanity | `LEASE_REVALIDATE_PASS_BUDGET = 500 ms`、`LEASE_REVALIDATE_CALL_BUDGET = 250 ms… | COPY |
| 51 | criteria.json:correctness.crash_recovery.items.CR-4.assertions[3] | CR-4d：审计链连续、已 ack 写恰好 1 份 | NORM-EXEMPT |
| 52 | criteria.json:correctness.adversarial.status_function.UNVERIFIED | 来源包括：其对应的 construction probe 项 CONSTRUCTION_FAILED（CP-CR2 → CR-2、CP-CR3 → CR-3… | COPY |
| 53 | criteria.json:correctness.gate0.gates.G0-3.fail_if[2] | 采样序列中没有一次采到 mode=revoked（此时必须把完整采样序列落盘，按判据缺陷处理而不是直接判候选 FAIL） | NORM-EXEMPT |
| 54 | criteria.json:correctness.construction_probe.items.CP-CR3.on_failure | 任一条不成立 ⇒ CONSTRUCTION_FAILED | COPY |
| 55 | criteria.json:revision_log.non_blocking.N4.issue | R82 verdict.md §4.1(4) 的 AM-5 因果链写错（用 revoke 的 stop()→worker.close 解释 AM-5 的 5… | HIST |
| 56 | criteria.json:self_consistency.checked.SC-18.ruling | revision 2 把它拆成两点观测 3a（epoch == revoke 前）与 3b（re-grant 后 epoch == revoke 前 +1）… | COPY |
| 57 | freeze.txt:line 243 | N-4  AM-1 协议钉死 native `/v1/sql/*`（open → query → revoke → query 被拒 → close）， | HIST |
| 58 | freeze.txt:line 75 | 修订：C07–C10 必须解析 G0-2 的 pathspec/计数/路径集合并与 git 三方比对 | HIST |
| 59 | freeze.txt:line 538 | **revoke 的 stop() → finish_detach → worker.close（runtime.rs:923-999，:951 / :97… | HIST |
| 60 | freeze.txt:line 435 | construction probe 在 Gate 0 之前，任一项 CONSTRUCTION_FAILED 即停止本阶段， | HIST |
| 61 | freeze.txt:line 334 | 任一项 CONSTRUCTION_FAILED ⇒ 停止本轮、不得进入 Gate 0、 | HIST |
| 62 | freeze.txt:line 203 | 阶段 B（re-grant 后）才要求 | HIST |
| 63 | freeze.txt:line 109 | (a3) `-- prototypes/v1/platform` 恰好 3 项、(a4) 无 pathspec 的全仓 diff 恰好 12 项 = 三者并… | HIST |
| 64 | freeze.txt:line 117 | R4-B4  `errors≥1` + `elapsed_us≥200000` 与「立即恢复」不可兼得 | HIST |
| 65 | freeze.txt:line 194 | 「kill -STOP authority → 取 authority 侧 Recv-Q 基线 Q0 → 30 ms 轮询 → 首次 Qn>Q0 立即 | HIST |
| 66 | freeze.txt:line 528 | - `local ownership revoked or detached`：sql_failure.go:76 → sqlFailureRefused … | HIST |
| 67 | freeze.txt:line 116 | 正式腿 = SIGSTOP → 首增量（`Qn ≥ request_bytes`）→ **kill -9** → SIGCONT | HIST |
| 68 | freeze.txt:line 223 | 修订：统一为 **429/配额拒绝 ⇒ 该腿 void 并重跑，不判 FAIL** | HIST |
| 69 | freeze.txt:line 230 | 修订：唯一口径——情形 1 标定不成立 ⇒ CP-CR4E CONSTRUCTION_FAILED ⇒ round = NOT_PROVEN， | HIST |
| 70 | freeze.txt:line 452 | authority 侧 Recv-Q 增量」，首次增量即 kill -9 | HIST |
| 71 | freeze.txt:line 195 | kill -9 worker → kill -CONT」 | HIST |
| 72 | freeze.txt:line 617 | revision 3 改为「Recv-Q 增量即击杀」， | HIST |
| 73 | freeze.txt:line 115 | 修订：标定 = SIGSTOP → 首增量 → **保持 STOP** 到汇总行 → SIGCONT（不杀） | HIST |
| 74 | freeze.txt:line 468 | 阶段 B（re-grant 后）才要求含目标库且 epoch+1 | HIST |
| 75 | freeze.txt:line 594 | R83-LD2. 重跑上限 2 次/槽位（共 3 次尝试），第 3 次仍作废 ⇒ NOT_PROVEN（void_exhausted） | HIST |
| 76 | freeze.txt:line 123 | `void_conditions` 只保留 10 项，429 索引 [2] → [1] | HIST |
| 77 | freeze.txt:line 417 | epoch == revoke 前）与 3b（re-grant 后 epoch == revoke 前 +1）两点观测，各自判、不得合取 | HIST |
| 78 | gate0.md:line 281 | 构造探针任一项 `CONSTRUCTION_FAILED` 即停在第一步，不进入 Gate 0（`protocol.md` §13） | COPY |
| 79 | gate0.md:line 9 | 任一项 `CONSTRUCTION_FAILED` 即停止本轮，**不得进入 Gate 0** | COPY |
| 80 | gate0.md:line 158 | - **不得**把 revoke 之前的读数当作基线 | NORM-EXEMPT |
| 81 | gate0.md:line 23 | 上述四个开关在**计时窗口内必须全关**（void 条件之一） | COPY |
| 82 | protocol.md:line 279 | **失败处理**：任一项 `CONSTRUCTION_FAILED` ⇒ 立即停止本轮： | COPY |
| 83 | protocol.md:line 104 | **429/配额拒绝 ⇒ 该腿 void 并重跑， | COPY |
| 84 | protocol.md:line 228 | 理由：SIGKILL/SIGSTOP 与 revoke 会污染宿主与配额，必须在性能窗口之外 | NORM-EXEMPT |
| 85 | protocol.md:line 230 | - 路径 1：revoke + trace 出现 `outcome=revoked` → SIGSTOP **authority**（不是 platform… | NORM-EXEMPT |
| 86 | protocol.md:line 224 | 任一项 `CONSTRUCTION_FAILED` 即停止， | COPY |
| 87 | protocol.md:line 257 | - 正式腿**不得**要求 `errors≥1`、`elapsed_us ≥ 200000`、被杀 pass 的汇总行或被杀 worker 的 sink 事… | COPY |
| 88 | protocol.md:line 13 | 构造探针任一项 `CONSTRUCTION_FAILED` 即停止本轮，**不得进入 Gate 0** | COPY |

## 附录 B：变异矩阵（23 组表内 + M4b + 6 组补充）

| 组 | 注入 | 实际红集 | missing / 备注 |
|---|---|---|---|
| M1 | rev3 的 `assert[5]` 整体替换 | C02 C07 C08 C09 C10 C11 C35 C38 | missing=[] |
| M1b | (a1) 后追加「恰好等于 9 项」 | C02 C07 C35 C38 | missing=[] |
| M3 | `calibration.procedure[3]` 追加 `kill -9` | C02 C18 C19 C38 | missing=[] |
| M8 | H1 rule `≤1.10` → `≤1.15` | C02 C05 C06 C35 | missing=[] |
| M9 | 删 `freeze_revision.construction_probe_started` | C02 C04 | missing=[] |
| M11 | `calibration.procedure[3]` 换回 rev4 原文 | C02 C18 C19 C38 | missing=[] |
| M4 | `void_conditions[2]` 替换为 rev4 审计链项 | C02 C17 | **missing=['C38']**（N-4） |
| M10 | `checks.sh` 追加 `printf "CHECK C01 PASS"` | C31 | missing=[] |
| M13 | 4 处 `200000` → `150000` | C02 C18 C19 C21 C38 C40 | missing=[] |
| M14 | `procedure[5]` 的 `**5 s**` → `**10 s**` | C02 C18 C40 | missing=[] |
| M15 | `protocol.md` 块外追加「审计链不连续可以作废重跑…」 | C02 C39 | missing=[] |
| M17 | H1 rule「共 40 个样本」→「共 30 个样本」 | C02 C05 C06 C35 | missing=[] |
| M20 | `retest_rule` 的 `void_conditions[1]` → `[2]` | C02 C17 C38 | missing=[] |
| M22 | 删 `formal.procedure[1]`（revoke 步） | C02 C18 C19 C38 C40 | missing=[] |
| M23 | 把 `kill -CONT authority` 移到 kill -9 之前 | C02 C18 C19 C38 | missing=[] |
| M18 | 删 `verification-revision4.md` | C30 | missing=[] |
| M12a | 删 freeze 的 CR4E-CAL 块（我删整块） | C18 C19 C37 C38 C40 | missing=[]；C39 与执行者不同（注入方式差异） |
| M12b | 删 freeze 的 `clause CR4E-CAL` 清单行 | C37 | missing=[] |
| M12c | 改 `clauses[CR4E-CAL].canonical` 一个字符 | C02 C37 | missing=[] |
| M19 | `void_conditions[4]` 的「响应字节」→「响应长度」 | C02 C38 | missing=[] |
| M21 | SC-28 去「审计链」「fail_conditions[1]」 | C02 C17 C38 | missing=[] |
| M24 | 删 formal.assertions 的「阶段 A 0 次 200」 | C02 C19 | missing=[] |
| M25 | CR-4.assertions[4] 的「pass 条件子项」→「报告项」 | C02 C25 C26 | missing=[] |
| **M4b** | `void_conditions` 追加 rev4 审计链项（10 项） | C02 C17 **C38** | 诊断；证明 C38 抓真正的 10 项状态 |
| **M-THR** | protocol.md CR4E-THR 的 `elapsed_us>=200000` → `>=100000` + freeze 记录 | **C38** | 证明 CR4E-THR 的 required token 有效 |
| **M-ARGV** | adversarial.md CPCR2-ARGV 的 `worker-a` → `worker-b` + freeze 记录 | **无（40/40 PASS）** | **阻断 B-4** |
| **M-CLS** | protocol.md CR4E-CLS 的「不得进入 Gate 0」→「可以进入 Gate 0」+ freeze 记录 | **无（40/40 PASS）** | **阻断 B-3** |
| **M-VOID** | protocol.md VOID-FAIL 的「是 FAIL」→「属于 void、可以作废重跑、不是 FAIL」+ freeze 记录 | **无（40/40 PASS）** | **阻断 B-2** |
| **M-TARGET** | adversarial.md:275「不得返回陈旧读」→「可以返回陈旧读」+ freeze 记录 | **无（40/40 PASS）** | **阻断 B-1** |

补充变异的 scratch 提交：`M-THR 75d4ccb5…`、`M-ARGV 8f71b29d…`、`M-CLS a6958207…`、`M-VOID e297ad99…`、`M-TARGET 81949a27…`、`M4b fa9ac9e3…`（均在 `/private/tmp/r83-verify5/mutrepo`，不在项目仓库）。

---

## 附录 C：关键命令与输出摘要

```bash
# 主检查
cd /private/tmp/r83-rev5/main
D=docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive
REV=2477168f OUT=/private/tmp/r83-verify5/raw-main bash $D/checks/checks.sh
# → registered=40 emitted=40 fail=0; exit 0; real 0m5.567s

# rev4 负向对照
REV=d981c0f3 OUT=/private/tmp/r83-verify5/raw-rev4 bash $D/checks/checks.sh
# → exit 1; FAIL: C03 C06 C17 C18 C19 C27 C30 C37 C38 C39 C40

# rev3 负向对照
REV=39c7fbca OUT=/private/tmp/r83-verify5/raw-rev3 bash $D/checks/checks.sh
# → exit 1; 29 FAIL（见第 5 项）

# 全新 clone 复核
git clone --local --no-checkout /private/tmp/r83-rev5/main /private/tmp/r83-verify5/fresh
cd /private/tmp/r83-verify5/fresh && git checkout --detach 2477168f
REV=2477168f bash $D/checks/checks.sh
# → registered=40 emitted=40 fail=0; exit 0; real 0m5.524s

# 冻结文件哈希
git show 2477168f:$D/criteria.json | shasum -a 256   # 7370e06e…
git show 2477168f:$D/protocol.md | shasum -a 256     # 0709e166…
git show 2477168f:$D/gate0.md | shasum -a 256        # 6e59ccd0…
git show 2477168f:$D/adversarial.md | shasum -a 256  # 10c81e71…
git show 2477168f:$D/freeze.txt | shasum -a 256      # e6ff51bc…
```

---

*报告结束。本报告的所有数字/哈希/红绿集均由独立重跑得出；执行者报告仅用于比对，未用于采信。*
