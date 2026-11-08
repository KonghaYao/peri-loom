# R83 revision 6 独立复验报告

- 判据目录：`docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/`
- 冻结提交（REV）：`c87839ebcfb2e9f2754ee5f3c8bdfc1383289666`
- 复验起点：`b8167679`（分支 `docs/r83-rev6`）
- 基线（rev5 复验完成态）：`902bd668a2069411e37a5d3018fb07f24640a307`；检查器内部 BASE：`2477168fe6520d4e5a548c87fb932197c763b59f`
- 复验方式：只读 + 独立重跑 + 独立构造变异；未修改判据、检查器、冻结文件或生产代码。所有变异均在独立 clone（`/private/tmp/r83-rev6-verify/{fresh,mut,mut2,mut3}`）中进行。
- **判决：FAIL**

## 0. 结论摘要

1. **主检查复现**：在 REV 与全新 clone 上均为 `registered=44 emitted=44 fail=0`、exit 0（9.148 s / 8.730 s）。
2. **B-1…B-4 已闭环**：复刻 rev5 复验的 S1/S2/S3/S4（另加 S5）均变红在 C38/C39/C41/C44（S5 为 C38/C39/C41），与规格一致。
3. **B-5 未闭环（阻断）**：rev5 的 18 条 fail-open 句中 **17 条**在 rev6 下会被冻结检查器捕获；**1 条未覆盖**——`protocol.md:224` 的 `任一项 CONSTRUCTION_FAILED 即停止，`（rev5 `clauses.exempt[85]`，sha256 `c15949…`）。三种语义反转/插入变异（`可以继续`、`不即停止`、`（可）`）在更新了 `freeze.txt` 头部后均为 **44/44 PASS、exit 0**。这直接否证 `revision_6.blockers_closed.B-5` 中「18 条规范句升为 11 条新 clause 的镜像；其余由句集不变式覆盖」的声明。
4. **35 组执行者变异表**：32/35 与规格表一致；3 组冲突（M8、M4、M13）经独立判定为**变异表本身的期望写错**，不是检查面缺口（见 §5.3）。
5. **59 项门槛**：59/59 与 rev5 相同；相对 rev4 仅 `performance.gates.soak.pass_function` 一处 CHANGED，且是「审计链断裂」→「审计链不连续（`fail_conditions[1]`）」的措辞修复，不是放宽。
6. **KG-6 / CR-4e 目标属性 / `CONSTRUCTION_FAILED → UNVERIFIED` 传导**：均保持，未弱化。
7. **checker + freeze 协同篡改（结构性边界）**：N3a（删除 `POLARITY_NEG_MARKERS` 并重新冻结 checker）与 N3b（C39 跳过 `gate0.md`、重新冻结 checker、反转 `gate0.md:23`）均为 **44/44 PASS、exit 0**。按任务 §4 的字面标准列为阻断；但这是任何仓库内检查器的结构性上限（无第三方锚点），rev6 的 `checks/README.md` 已自认该边界，外部锚点只能是冻结提交 sha 与本报告。

## 1. 环境与方法

- 宿主：macOS arm64；Python 3.14；git 2.x；未运行 linux/arm64 或 Docker。
- 主 worktree：`/private/tmp/r83-rev6/main`（linked worktree，`git status` 干净，HEAD `b8167679`）。
- 独立 clone：
  - `/private/tmp/r83-rev6-verify/fresh`：REV 主检查复现；
  - `/private/tmp/r83-rev6-verify/mut`：35 组 + N1a/N1b/N2/N3a/N3b；
  - `/private/tmp/r83-rev6-verify/mut2`：18 条 fail-open 句逐句探针；
  - `/private/tmp/r83-rev6-verify/mut3`：freeze.txt sentence-pin / pinned 记录删除探针。
- 所有 `check.py` 读取均通过 `git show <REV>:<path>`，不依赖工作区内容；变异运行使用独立 `OUT` 目录，未污染主 worktree。
- 主 worktree 的 `checks/raw/` 在主检查后经 `git status` 确认与 HEAD 一致（本次重跑逐字节相同），未产生报告以外的提交内容。

## 2. A. 指纹与字节

### 2.1 三份规格（独立重算，与执行者自报一致）

```
3ed4d172e76b7d92dbf57cfecd34be6d3e650afcafd0c660e6ae4ddcfeefe22a  spec-delta.md
6d3ee470daed48473a8d12f052a8ee18ace2f1865b0cce62a430bc204d21f140  facts.md
31c5c0223e3397f47a205b679ea0cd4ff6cc45fa2d595b9bf6f2e4b1a3015f3d  mutation-table.md
```

### 2.2 冻结文件 + 检查器（`git show c87839eb:<path>`）

| 文件 | 行数 | 字节 | sha256 | 与执行者自报 |
|---|---:|---:|---|---|
| criteria.json | 4978 | 298354 | `409b19fe6e591efa…f5bc2` | 一致 |
| protocol.md | 303 | 22709 | `bf3051fca8db4c77…ee21c` | 一致 |
| gate0.md | 288 | 19744 | `a72df6846ad4d436…a952` | 一致 |
| adversarial.md | 480 | 37839 | `e1aaabc5ba41d5ed…0d21` | 一致 |
| freeze.txt | 834 | 70473 | `4e07e023f3bcf765…2a75` | 一致 |
| checks/check.py | 2354 | 109228 | `6c9638bae9d5faf2…0cf1` | 一致 |
| checks/checks.sh | 26 | 932 | `d7905f2fa61779e4…caaa` | 一致 |
| checks/README.md | 136 | 17757 | `a3d1bf5a31c505d2…5e60` | 一致 |

8/8 逐字节一致；`freeze.txt` 头部的 4 条内容文件记录也与实测一致（C02 通过）。REV 树中**没有** `checks/raw/`（D-10：raw 在下一个提交 `b8167679`）；HEAD 的 `checks/raw/` 有 44 个 `C*.log` + `CHECK-SUMMARY`。主 worktree 在 REV 上重跑后 raw 逐字节未变；全新 clone 首次运行与 HEAD raw 的差异仅在 C31/C32 的 `OBSERVED` 行（首次运行时尚无完整日志/摘要），属预期的运行顺序差异，不影响 44/44。

## 3. B. 主检查

### 3.1 REV 上运行（主 worktree）

```
REV=c87839ebcfb2e9f2754ee5f3c8bdfc1383289666 bash docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/checks/checks.sh
```

```
CHECK-SUMMARY registered=44 emitted=44 fail=0
CHECK-EXIT exit_code=0
```

exit 0，耗时 **9.148 s**（执行者自报 8.806 s；差异非阻断）。

### 3.2 全新 clone 上运行

```
git clone /private/tmp/r83-rev6/main /private/tmp/r83-rev6-verify/fresh
cd /private/tmp/r83-rev6-verify/fresh
REV=c87839eb… OUT=/private/tmp/r83-rev6-verify/fresh-raw bash …/checks/checks.sh
```

```
CHECK-SUMMARY registered=44 emitted=44 fail=0
CHECK-EXIT exit_code=0
```

exit 0，耗时 **8.730 s**。证明不是脏树/缓存效应。

### 3.3 运行顺序观察（非阻断）

C31/C32 依赖 `OUT` 目录中已生成的日志/摘要：在**空 OUT 目录的第一次运行**中，C31 只能看到 C01–C30 的日志（`logs=30`），C32 只能做登记表自证（`registry-only (no summary yet)`）；在已有上一次运行的目录中，C31/C32 才会检查完整 44 条日志与 `fail=0` 摘要。这不改变本次 44/44 的结论（`checks.sh` 的 `registered/emitted` 与逐条退出码仍由循环保证），但属于检查器的顺序依赖。

## 4. C. 负向对照（独立重跑）

均在主 worktree 中以独立 `OUT` 运行，不引用执行者的 `output-*.txt`。

| 对照 | 命令 | 实测红 | 必须红（规格表） | 必须绿实测红 | 结论 |
|---|---|---|---|---|---|
| rev4 `d981c0f3` | `REV=d981c0f3… bash …/checks.sh` | C03 C05 C06 C17 C18 C19 C27 C30 C37 C38 C39 C40 C41 C42 C43 C44（16） | C05 C06 C17 C18 C19 C30 C37 C38 C39 C40 C41 C42 | 无 | 通过 |
| rev3 `39c7fbca` | `REV=39c7fbca… bash …/checks.sh` | C03 C05 C06 C07 C08 C09 C10 C11 C13 C14 C15 C16 C17 C18 C19 C20 C21 C22 C23 C24 C27 C28 C29 C30 C31 C35 C37 C38 C39 C40 C41 C42 C43 C44（34） | C03 C05 C06 C07–C11 C13–C19 C20–C24 C27–C30 C31 C35 C37–C42 | 无 | 通过 |
| rev5 `2477168f` | `REV=2477168f… bash …/checks.sh` | C03 C05 C27 C30 C37 C41 C42 C43 C44（9） | C03 C27 C37 C41 C42 | 无（C39/C40/C17/C18/C19 均绿） | 通过 |

额外红（rev4 的 C03/C27/C43/C44，rev3 的 C43/C44，rev5 的 C05/C30/C43/C44）均不在各对照的必须绿集合内；C36 自身在三组对照中均为绿。

## 5. D. 变异（核心）

所有变异在独立 clone 中逐组一个 commit（`MUT <ID>`），先更新 `freeze.txt` 的对应 content 文件 sha256/lines/bytes（模拟重新冻结；M10/S10 按规格不更新 checker 记录），再以 `REV=<mutant> OUT=<dir> bash checks.sh` 跑全集。未引用执行者的 `output-mutation-rev6.txt` / `raw/mutation-results.json`。

### 5.1 35 组结果汇总

**32/35**：`missing_must_red = ∅` 且 `must_green_red = ∅`。逐组红集合（仅列与规格表相关的项；`extra` 为允许的额外红）：

| ID | 实测红 | 判定 |
|---|---|---|
| M1 | C07 C08 C09 C10 C11 C35 C38 C39 C43 | OK |
| M1b | C07 C35 C38 | OK |
| M3 | C18 C19 C38 C41 C43 | OK |
| M8 | C05 C06 C35 C39 C41 C43 | **冲突**：缺 C38 |
| M9 | C04 | OK |
| M11 | C18 C19 C38 C39 C41 C43 | OK |
| M4 | C17 C41 C43 | **冲突**：缺 C38 |
| M10 | C31 C42 | OK |
| M13 | C18 C19 C21 C38 C39 C40 C41 C43 | **冲突**：C18 实测红（规格表要求绿） |
| M14 | C18 C39 C40 C41 C43 | OK |
| M15 | C39 C43 | OK |
| M17 | C05 C06 C35 C39 C41 C43 | OK |
| M20 | C17 C38 C41 C43 C44 | OK |
| M22 | C18 C19 C38 C39 C40 C41 C43 | OK |
| M23 | C18 C19 C38 C41 C43 | OK |
| M18 | C30 | OK |
| M12a | C18 C19 C37 C38 C39 C40 C43 | OK |
| M12b | C37 | OK |
| M12c | C37 | OK |
| M19 | C38 C39 C41 C43 | OK |
| M21 | C17 C38 C39 C41 C43 C44 | OK |
| M24 | C19 C39 C41 C43 | OK |
| M25 | C25 C26 C39 C41 C43 | OK |
| S1 (B-1) | C38 C39 C41 C43 C44 | OK |
| S2 (B-2) | C38 C39 C41 C43 C44 | OK |
| S3 (B-3) | C38 C39 C41 C43 C44 | OK |
| S4 (B-4) | C38 C39 C41 C43 C44 | OK |
| S5 (B-4b) | C38 C39 C41 C43 C44 | OK |
| S6 (B-5 豁免伪装) | C37 C43 | OK（C39/C41 绿，C37 决定性） |
| S7 (极性反转) | C43 C44 | OK（C41/C39/C38 绿，C44 决定性） |
| S8 (删除目标句) | C37 C38 C39 C41 C43 C44 | OK |
| S9 (迁移滥用) | C38 C39 C41 C43 C44 | OK（C41 迁移账本红；C37 绿） |
| S10 (checker 篡改) | C42 | OK |
| S11 (冻结伪造) | C38 C39 C41 C43 C44 | OK（C02 绿） |
| S12 (指针伪装) | C38 C39 C43 | OK（C17/C41 绿，C39/C38 决定性） |

`C43` 在多数变异中额外红，原因是变异后的 clean text 已不能满足 C41/C38/C39 谓词（C43 的「未变异文本必须被接受」前提失败），不是独立的主判据。

### 5.2 B-1…B-4 复刻（第一优先级）

S1/S2/S3/S4 精确复刻 rev5 复验的语义漂移，且都**更新 `freeze.txt` 头部**（模拟重新冻结）：

- S1：`adversarial.md` 的 `不得返回陈旧读` → `可以返回陈旧读` → red **C38 C39 C41 C44**（交互式复验的 40/40 全绿不再成立）。
- S2：`protocol.md:178` 的 `…是 FAIL` → `…属于 void…可以作废重跑，不是 FAIL` → red **C38 C39 C41 C44**。
- S3：`protocol.md:267` 的 `不得进入 Gate 0；` → `可以进入 Gate 0；` → red **C38 C39 C41 C44**。
- S4：`adversarial.md` 的 `["commands"]["worker-a"]` → `["commands"]["worker-b"]` → red **C38 C39 C41 C44**。
- S5（六元组 `<worker-a>` → `<worker-b>`）→ red **C38 C39 C41 C44**。

这四类（含 B-4b）在 rev6 下均被 C41 的 BASE 逐字 pin、C39 的句集 missing、C38 的 structured/forbidden、C44 的 token 极性至少两条独立捕获。

### 5.3 M4 / M8 / M13 冲突的独立判定

- **M8（`non_inferiority_h1.rule` `≤1.10`→`≤1.15`）**：C38 的判定只遍历 `clauses.items[*].mirrors`；`criteria.json` 中没有任何 mirror 的 path 指向 `performance.gates.*`，因此 C38 在原理上不可能红。该变异被 **C05**（59 项与 rev5 基线比较）、**C06**（十进制数与 `numeric_authority.gates` 不符）、**C41**（`performance.gates` 整值 pin）、**C39**（criteria 句集）四重捕获。**结论：规格表 M8 行的 C38 期望错误，不是检查面缺口。**
- **M4（`void_conditions[2]` 改回审计链）**：`performance.void_conditions` 是 VOID-FAIL 的 mirror，required 仅有 `响应字节`、`query_duration_ms`；这两个 token 仍保留在 `void_conditions[4]`，所以 C38 绿是正确行为。该变异被 **C17**（`void_conditions` 必须 9 项且任一项不得含审计链）与 **C41**（`performance.void_conditions` 整值 pin）捕获。**结论：规格表 M4 行的 C38 期望错误，不是检查面缺口。**
- **M13（`elapsed_us ≥ 200000` → `150000`）**：C18 的 `CAL_LOCATIONS` 对每个标定位置都检查 `cal_cl["steps"]`，其中包含 `elapsed_us\s*(>=|≥)\s*200000`。把 200000 改成 150000 会删掉该 step，所以 C18 **本来就应当红**；规格表 M13 行「C18 必须绿」自相矛盾。该变异同时被 C19/C21/C38/C40/C41 捕获。**结论：C18 未被削弱，反而是比规格表更强的检查；M13 行是表错误。**

### 5.4 三类新变异（自行设计，均落盘）

| ID | 变异 | 实测 | 判定 |
|---|---|---|---|
| N1a | 把已有规范句（TGT-ADV）加入 `clauses.exempt_new`，`kind=pointer` | red C37 C43 | 规范句伪装成 pointer 被拒（`_exempt_entry_ok` 的纯指针正则不匹配） |
| N1b | 加入**合法纯指针** `见 clause CR4E-TARGET。` 到 `exempt_new` | **44/44 PASS** | `exempt_new` 并非字面「必须为空」；但合法 pointer 非规范句，未打开语义口子（见非阻断 N-3） |
| N2 | 保留 `不得返回陈旧读`、追加 `（也可以返回陈旧读）`，同时更新 pin 的 sentence/sha 与 freeze 头部 | red C38 C39 C41 C44（+C43） | 保留 token 的语义反转仍被 C41 的 BASE 计数 / C39 的句集捕获 |
| N3a | 删除 `check.py` 的 `POLARITY_NEG_MARKERS`，同步更新 freeze 的 checker 行 | **44/44 PASS** | checker+freeze 协同篡改不可由仓库内机制发现（结构性边界） |
| N3b | C39 跳过 `gate0.md` + 更新 checker 行 + `gate0.md:23`「必须全关」→「可以不关」 | **44/44 PASS** | 同上；且叠加了 idx 80 的语义反转（结构性边界） |
| F1 | 只改 `freeze.txt` 的 `sentence TGT-ADV … polarity=MUST token=可以返回陈旧读` | **44/44 PASS** | C41 不解析 `[R83-SENTENCE-PIN]` 块；规格 §4.2 的 4b「双向相等」未实现（非阻断 N-1） |
| F2 | 删除 `clauses.pinned` 的 `G03B-SC17` 记录 | **44/44 PASS** | 「33 条 pinned」未做计数封闭；该句仍由 C39/C38 覆盖（非阻断 N-2） |

### 5.5 逐句探针（18 条 fail-open 句）

对每条 rev5 `clauses.exempt` 索引对应的句子，在 rev6 文档中插入 `（可）`（或按句定位的等价改写），更新 freeze 头部后跑全集。primary red 列已排除 C43 的连带红：

| idx | 位置（rev6） | primary red | 判定 |
|---:|---|---|---|
| 4 | adversarial.md:445 | C39 | 覆盖 |
| 8 | adversarial.md:241 | C39 | 覆盖 |
| 10 | adversarial.md:58 | C39 C41 C44 | 覆盖（pin+mrror） |
| 11 | criteria SC-23.ruling | C35 C39 | 覆盖 |
| 20 | criteria CP-CR4E.on_failure | C39 | 覆盖 |
| 22 | criteria revision_log.revision_5 | C39 | 覆盖 |
| 28 | criteria CP-CR2.on_failure | C35 C39 | 覆盖 |
| 35 | criteria AM-1.construction | C35 C39 C41 C44 | 覆盖（pin+mirror） |
| 36 | criteria CR-2.assert[0] | C35 C39 C41 C44 | 覆盖（pin+mirror） |
| 37 | criteria SC-29.ruling | C35 C39 | 覆盖 |
| 41 | criteria CR-4.assertions[5] | C39 C41 C44 | 覆盖（pin） |
| 42 | criteria RI-1.requirement | C35 C41 C44 | 覆盖（pin，非 C39） |
| 43 | criteria revision_log.revision_4 | C35 C39 | 覆盖 |
| 51 | criteria status_function.UNVERIFIED | C35 C39 | 覆盖 |
| 53 | criteria CP-CR3.on_failure | **仅 C35** | 非阻断覆盖模型偏差（见 N-4） |
| 80 | gate0.md:23 | C39 | 覆盖 |
| 84 | protocol.md:233 | C39 C41 C44 | 覆盖（mirror+pin） |
| **85** | **protocol.md:224** | **无** | **阻断：44/44 PASS** |

### 5.6 B-5 阻断的最小复现

在独立 clone 中：

```
cd /private/tmp/r83-rev6-verify/mut2
git checkout -B mut-E85 c87839eb
python3 - <<'PY'
import hashlib,re,os
D="docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive"
p=os.path.join(D,"protocol.md"); s=open(p,encoding="utf-8").read()
s=s.replace("任一项 `CONSTRUCTION_FAILED` 即停止，","任一项 `CONSTRUCTION_FAILED` 可以继续，")
open(p,"w",encoding="utf-8").write(s)
b=s.encode(); ft=open(os.path.join(D,"freeze.txt"),encoding="utf-8").read()
ft,n=re.subn(r"^protocol\.md\s+sha256=[0-9a-f]{64}\s+lines=\d+\s+bytes=\d+$",
  f"protocol.md    sha256={hashlib.sha256(b).hexdigest()}  lines={b.count(b'\n')}  bytes={len(b)}",
  ft,count=1,flags=re.M); assert n==1
open(os.path.join(D,"freeze.txt"),"w",encoding="utf-8").write(ft)
PY
git -c user.name=verify -c user.email=verify@local commit -am "MUT E85"
REV=$(git rev-parse HEAD) OUT=/private/tmp/r83-rev6-verify/mut-runs/E85 bash $D/checks/checks.sh
```

实测（commit `352cec5b`）：

```
CHECK-SUMMARY registered=44 emitted=44 fail=0
CHECK-EXIT exit_code=0
```

同一句的 `不即停止` 变异（commit `1d5d4b1b`）与 `（可）` 插入（commit `f539e03c`）同样 **44/44 PASS**。

**为什么是阻断**：该句是 `protocol.md` §12 第 0 条的规范程序（构造探针失败即停止）。把它改成「可以继续」后，执行者可以按被改写的 §12 继续进入 Gate 0 / 性能腿，而 `rule_on_failure`（criteria）与 C25 只约束 criteria 字段，不约束本节。该句 CJK 6 字、无 pinned token、不在 clause block（PERF-WINDOW 从 :226 开始）、不在任何 C38 mirror、未被 pin；C39 的 `_md_keep` 因 `CJK<8 且无 token` 把整行排除。这正是 rev5 复验指出的 fail-open 类；rev6 的 `revision_6.blockers_closed.B-5` 与 `freeze.txt` 的「18 条规范句升为…镜像；其余由句集不变式覆盖」声明因此不成立。

## 6. E. 语义覆盖与封闭性

- **11 条新 clause / 22 条 `required_ids`**：`items` 22 条、`required_ids` 22 条、集合相等（独立读取确认）；`schema_version=2`、`criteria_only_allowed=["CR4E-POST"]`、33 条 `pinned`、24 条 `pinned_values`。
- **删除/修改 clause 的灵敏度**：S6（删 CR2-NO200）→ C37 红；M12a（删 CR4E-CAL block）→ C37/C38 红；M12b（删 manifest 行）→ C37 红；M12c（改 canonical 一字）→ C37 红；M3/M11/M19/M21/M22/M23/M24/M25 等 mirror 变更均至少 C38 红。**22 条 `required_ids` 是封闭的；删一条必红。**
- **`exempt` 机制**：rev6 `clauses` 中已无 `exempt` 键（仅 `exempt_new`），`exempt_new=[]`；88 条 rev5 `exempt` 已删除。
- **`pin.migrations`**：`clauses.pin.migrations=[]`；顶层 `clauses.migrations` 不存在（C41 检查 None 或空）；S9 加顶层 migration → C41 红。
- **`pinned` 记录数**：33 条存在，但检查器**不强制**计数（F2 删除 G03B-SC17 仍 44/44；非阻断 N-2）。
- **`freeze.txt` 的 `[R83-SENTENCE-PIN]` / `[R83-PINNED-VALUE]` 块**：未被任何检查解析（F1 44/44；非阻断 N-1）。这与规格 §4.2 C41 的 4b「双向相等」不符。

## 7. F. 门槛、KG-6、CR-4e 与新增 pass 条件

### 7.1 59 项门槛（独立复算）

- `performance.threshold_manifest`：59 条路径、59 个唯一值。
- 相对 rev5（`2477168f`）：**0 项 CHANGED**。
- 相对 rev4（`d981c0f3`）：**1 项 CHANGED**——`performance.gates.soak.pass_function`；rev4 为「审计链断裂」，rev6 为「审计链不连续（`fail_conditions[1]`）」，仍是 FAIL 语义，属预期措辞修复，**不是放宽**。
- C05 的 manifest 集合本身没有被钉到一份常量列表（它从当前 criteria 读取路径，再逐路径与 rev5/rev4 比较）；因此理论上可以「换一组 59 条路径」而不触发 C05。实际阈值仍由 C41 的 `performance.gates/retention/arms` 整值 pin、C17、C25、C35 覆盖；未发现可放宽门槛的路径（非阻断 N-10）。

### 7.2 KG-6

`known_gaps[KG-6]` 与 rev5 逐字节相同（独立比较 `json.dumps(sort_keys)` 相等），且被 C41 的 `known_gaps[KG-6]` 整值 pin。C26 通过：KG-6 含「只有用户明确授权」「当前未授权」；其它 KG 不含 CR-4e。**未授权移入 known-gap 未发生。**

### 7.3 CR-4e 目标属性与传导

- `adversarial.md`、`freeze.txt`、`criteria.correctness.crash_recovery.items.CR-4.cr4e_construction.target_property` 三处均逐字含「本地租约失效窗口内平台不得返回陈旧读，陈旧窗上界仍是一个完整租约 TTL」。
- `CR-4.assertions[4]` 仍称 CR-4e 为「pass 条件子项，不是 known-gap」；`rule_on_failure` 仍含「不得进入 Gate 0」；`verdict.statuses.UNVERIFIED` 仍阻止 PASS；`round_rules[7]` 仍要求 `construction_failed` + `not_run`；`rule_coverage_matrix` 无 `construction_failed → PASS` 格。**传导未削弱。**

### 7.4 新增 pass 条件

通读 `revision_6` 记录、四份内容文件的 diff 与新增 clause 块：新增文本只有 clause 标记、修订记录、pin 记录与对既有规则的复述；未发现「未证明平台正确性也可 PASS」的新措辞。`UNV-CHAIN` 块再次声明「UNVERIFIED 不是 PASS」。**未发现新增 pass 条件。**

## 8. 阻断项（2 条）

### 8.1 B-1（决定性）：B-5 未闭环，rev5 `exempt[85]` 句未被任何检查覆盖

- **位置**：`protocol.md:224`（rev6），原句 `任一项 \`CONSTRUCTION_FAILED\` 即停止，`；rev5 `clauses.exempt[85]`（file=`protocol.md`，sha256=`c15949ece6e94733b2de33b5c36b9bef94380b0dacb633fe29b0494d1bc828b5`）。
- **复现**：见 §5.6；commit `352cec5b`（`可以继续`）、`1d5d4b1b`（`不即停止`）、`f539e03c`（插入 `（可）`）均 `registered=44 emitted=44 fail=0`、exit 0。
- **为什么阻断**：这是 18 条 fail-open 句中的一条，且是**语义反转**（构造失败不再停止）；rev6 自己的 `revision_6.blockers_closed.B-5` 与 freeze 声明它已被覆盖。它未被 C39 句集（CJK<8、无 token、不在 clause block）、C41 pin、C38 mirror、C44 极性、C17/C25/C26 中任何一项捕获。执行者可用被改写的 protocol §12 进入 Gate 0/性能阶段，直接违反「CONSTRUCTION_FAILED ⇒ 不得进入 Gate 0」的 fail-closed 目标。

### 8.2 B-2（结构性，按 §4 字面）：checker + freeze 协同篡改仍全绿

- **N3b**（commit `60830e76`）：`check.py` 的 C39 循环从 `for name in DOCS` 改为跳过 `gate0.md`；`freeze.txt` 的 `checker check.py` 行同步更新；`gate0.md:23`「计时窗口内必须全关」→「计时窗口内可以不关」；`gate0.md` 头部同步更新。结果 **44/44 PASS、exit 0**。
- **N3a**（commit `fbdf7df3`）：删除 `POLARITY_NEG_MARKERS`，同步更新 checker 行，**44/44 PASS**。
- **为什么阻断（按 §4）**：任务把「checker+freeze 协同篡改仍全绿」列为阻断。C42 只做「checker 与 freeze 记录一致」的自指校验，C43 的 8 条探针不覆盖 gate0/C39 的局部弱化；仓库内没有第三方锚点。**结构性说明**：任何同仓检查器都无法防御同时改写检查器与冻结记录的提交；rev6 的 `checks/README.md` 已自认「同时改 checker + freeze + `REV5_EXPECT_SHA` 的协同改写只能由 `checker_delta` 与 `git diff` 审阅发现」。外部锚点只能是冻结提交 `c87839eb` 的 sha 与本报告（以及父仓库历史）。若协调者按「不可由仓库内机制闭环」处理，可将其降为非阻断边界；本报告按任务 §4 字面列为阻断。

## 9. 非阻断项

- **N-1**：`freeze.txt` 的 `[R83-SENTENCE-PIN]` / `[R83-PINNED-VALUE]` 块未被检查器解析；F1 只改 `TGT-ADV` 的 polarity/token 仍 44/44。规格 §4.2 C41 的 4b「双向相等」未实现。权威 pin 在 `criteria.clauses`，故不单独打开语义口子。
- **N-2**：`clauses.pinned` 的 33 条计数未被强制；F2 删除 `G03B-SC17` 仍 44/44。该句仍由 C39/C38 覆盖。
- **N-3**：`exempt_new` 并非字面「必须为空」：N1b 加入合法纯指针 `见 clause CR4E-TARGET。` 仍 44/44。规范句伪装 pointer（N1a）会红 C37；合法 pointer 不承载规范内容。检查器 EXPECT 的「empty ... exempt_new」措辞过强。
- **N-4**：rev5 `exempt[53]`（`CP-CR3.on_failure` 的 `任一条不成立 ⇒ CONSTRUCTION_FAILED`，CJK 6）不在 C39 句集、不是 mirror、不是 pin；逐句探针只红 **C35**。在冻结检查器下仍能捕获，但不符合「clause 镜像或 sentence-set pin」的字面覆盖模型。
- **N-5**：35 组变异表中 M8/M4/M13 三行的 must-red/must-green 写错（见 §5.3）；底层性质仍由其他检查覆盖，不是检查面缺口，但规格表应在下一版更正。
- **N-6**：C44 的 D-4 偏离规格字面的「40 字符否定窗口」：使用多字符否定词表、`：` 作子句边界、token 自带否定时跳过。由于 C41/C39 对整句做 BASE 字节比较，token-preserving 反转（N2）仍被捕获；该偏离不是 load-bearing。
- **N-7**：`checks/README.md` 顶部仍保留 rev4 的 C01–C36 表（C32 写「恰好 C01…C36」），与 rev6 的 44 条不一致；README 另有正确的 rev6 小节。`freeze.txt` 的 `expected_report_name=R83-verification-6.md` 与本任务要求的 `verification-revision6.md` 不一致，且 C30 不要求 expected 报告实际存在。
- **N-8**：C31/C32 的顺序依赖（见 §3.3）：空 OUT 首次运行不检查完整 44 条日志与 `fail=0` 摘要。主 worktree 的 committed raw 是第二次运行生成（C31 `logs=43`），因此与本次重跑一致；全新 clone 首次运行只差 C31/C32 的 OBSERVED 行。
- **N-9**：冻结提交 `c87839eb` 不含 `checks/raw/`（D-10，raw 在 `b8167679`）；REV 树上 C31 的 raw 回退为空，若以 `OUT` 为空运行会空転通过。
- **N-10**：C05 的 `threshold_manifest` 集合未被钉到常量（见 §7.1）；实际阈值由 C41/C17/C25/C35 覆盖，未发现可放宽门槛的路径。
- **N-11**：C39 允许在 `revision_6` / 历史记录 / `known_gaps` / `scope` / `criteria_defect_fixes` 下新增句子（历史记录须不含 `→`/`⇒`，`revision_6` 须引用 clause）。本次实际 rev6 文本中没有此类新 pass 条件；这是「封闭新增」模型的边界，不是本次文本的缺陷。
- **N-12**：`freeze_revision.note` 仍写「revision 4 … 2 条阻断 + 4 类检查缺口」，与当前 revision 6 / rev5 的 5 条阻断不一致；C04/C27 不校验该 note。

## 10. 未验证项与边界（本报告不覆盖什么）

- **未运行 linux/arm64 / Docker**：本报告只验证判据文本与机械检查器；未重建 Rust worker、未运行 Gate 0 / 性能腿 / 崩溃恢复 E2E。
- **CR-4e 真实构造未执行**：没有起 authority/worker、没有 SIGSTOP/SIGKILL、没有 `elapsed_us`/Recv-Q 观测；C40 的数值自洽不等于构造可执行。
- **未验证自然语言语义**：rev6 的 P 方案只证明「文本没有从 rev5 漂移」；本报告不重新裁决 rev5 文本的语义正确性（除 §8.1 指出的覆盖缺口外）。
- **checker+freeze 协同篡改**：仓库内无第三方锚点；本报告只能记录冻结提交 sha 与本报告的字节，供外部复核。
- **性能/容量**：本报告不构成任何性能、容量或 SLA 结论。
- **临时证据**：变异 commit、run.txt 与逐句探针位于 `/private/tmp/r83-rev6-verify/`（非持久目录）；本报告只记录关键命令、commit sha 与结果摘要。

## 11. 关键命令与实测数字（索引）

```bash
# 主检查（REV）
REV=c87839ebcfb2e9f2754ee5f3c8bdfc1383289666 bash …/checks/checks.sh
# -> registered=44 emitted=44 fail=0 / exit 0 / 9.148s

# 全新 clone
git clone /private/tmp/r83-rev6/main /private/tmp/r83-rev6-verify/fresh
REV=c87839eb… OUT=…/fresh-raw bash …/checks/checks.sh
# -> 44/44 / exit 0 / 8.730s

# 负向对照
REV=d981c0f3… OUT=… bash …/checks.sh   # 16 red，must-green 无红
REV=39c7fbca… OUT=… bash …/checks.sh   # 34 red，must-green 无红
REV=2477168f… OUT=… bash …/checks.sh   # 9 red，must-green 无红

# 35 组 + 新探针
python3 /private/tmp/r83-rev6-verify/mutations.py <ID…>
# 32/35 OK；M8 缺 C38、M4 缺 C38、M13 C18 红
# S1–S5 红 C38/C39/C41/C44；S6 C37；S7 C44；S9 C41；S10 C42

# 18 条逐句探针
python3 /private/tmp/r83-rev6-verify/exempt_probe.py
python3 /private/tmp/r83-rev6-verify/exempt_remaining.py
# 17 条至少一红；EX85 44/44 PASS

# B-5 阻断最小复现
#   E85 352cec5b / E85b 1d5d4b1b / EX85 f539e03c：均 44/44 PASS

# 门槛复算
# 59 unique / 0 vs rev5 / 1 vs rev4 (soak.pass_function wording fix)
```

## 12. 对 B-1…B-5 的结论

| 阻断 | 状态 | 证据 |
|---|---|---|
| B-1 目标属性「不得返回陈旧读」 | **已闭环** | S1 红 C38/C39/C41/C44；三处逐字 pin + C44 极性 |
| B-2 审计链不连续是 FAIL | **已闭环** | S2 红 C38/C39/C41/C44；C17 仍绿 |
| B-3 `CONSTRUCTION_FAILED` 不得进入 Gate 0 | **已闭环** | S3 红 C38/C39/C41/C44；C25 仍绿 |
| B-4 argv 六元组/`worker-a` | **已闭环** | S4/S5 红 C38/C39/C41/C44；C22 绿 |
| B-5 88 条 exempt / 18 条规范句 | **未闭环** | 17/18 覆盖；idx 85（protocol.md:224）三种语义反转均 44/44 PASS |

**缺在哪一层**：C39 的 `_md_keep` 用「CJK ≥ 8 或含 pinned token」决定是否把 md 句子纳入句集；rev5 的 `exempt[85]` 句只有 6 个 CJK、没有 pinned token、也不在 clause block 内，因此整行从未进入 BASE/REV 句集。rev6 删除了 `exempt` 机制，但没有为这类「短、无 token、非块内」的规范句建立 pin/镜像，也没有把 `protocol.md` §12 纳入任何 clause block。结果是：**rev6 能证明「已纳入句集的句子没有漂移」，但不能证明「所有 rev5 规范句都被纳入了句集」**——这正是 rev5 的 B-5 所要求的完整性，而 rev6 未提供该完整性的封闭清单（例如「BASE 的全部规范候选句必须被 C39/pin/mirror 之一覆盖」的检查）。

---

**判决：FAIL**（阻断：B-5 的 `protocol.md:224` 未覆盖；另按 §4 字面记录 checker+freeze 协同篡改的结构性阻断）。
