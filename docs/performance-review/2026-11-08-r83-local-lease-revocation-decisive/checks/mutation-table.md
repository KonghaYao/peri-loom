# R83 revision 8 — 变异验收表

- 目的：证明 rev8 的 49 条检查能抓住 **rev7 复验的 1 条阻断（M15 账目自相矛盾）**、rev6/rev5/rev4/rev3 的已知缺陷、
  门槛/样本量改写、条款镜像删除、硬编码 PASS 表，以及**账目篡改**（表 / 期望 JSON / 转录三者不等），同时主检查全绿。
- 方法：独立 clone 中，每个变异一个 commit（message `MUT <ID>`）。**除特别注明外，每个变异都同步更新
  `freeze.txt` 中受影响文件的 sha256/lines/bytes（模拟一次重新冻结）**，把目标检查与 C02 的冻结完整性检查隔离开。
- `D=docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive`。
- 任何「必须红却是绿」都必须在冻结前修检查器，**不得改期望值洗掉**；唯一例外是 §7.2a（必须补一条替代必须红组）。
- 允许额外红：尤其 C16/C17/C36 这类「负向对照期望」元检查，以及 C32（本运行 `fail=1` 时的汇总自检）、
  C43（自变异 probe）与 C49（转录尚未回填）的运行性红；**必须绿**列出的检查若红，必须解释。
- 行格式固定 7 列。「必须红」「必须绿」是空格分隔的 `Cnn` 列表（空集写 `—`）。
  **「必须红」只写必须成立的 ID；判定理由里提到的、以及「判定理由」列 `+ Cnn` 标注的额外红，属允许观察项，
  不进入 `missing_must_red`。若某条必须红在机制上不可达，按 §7.2a 处理。**
- rev7 表把标签写在 ID 单元格（如 `S1 (B-1)`、`M8（修正）`）；rev8 的 ID 列必须是纯 ID（C49 的解析契约），
  标签原样移到判定理由列开头。
- 「必须绿」里的 `—` 表示该组不断言任何检查保持绿色；`其余` 与 `C07–C10` 这类自然语言**不允许**出现在列表列，
  rev8 已展开为显式 ID（M10 的 `其余`＝C01–C49 去掉本组必须红、§7.4 豁免的 C16/C17/C36/C43/C49 与 C32）。

## 0. 前置基线（必须先满足）

| 步骤 | 命令 | 期望 |
|---|---|---|
| B0-1 | `REV=<rev8 冻结提交> bash $D/checks/checks.sh` | `registered=49 emitted=49 fail=0`；`exit_code=0`；~10–12 s |
| B0-2 | `REV=2477168f… bash $D/checks/checks.sh` | 必须红：C03 C27 C37 C41 C42 **C45 C46 C47 C48**；必须绿：**C39** C40 C17 C18 C19 |
| B0-3 | `REV=d981c0f3… bash $D/checks/checks.sh` | 必须红：C05 C06 C17 C18 C19 C30 C37 C38 C39 C40 C41 C42 **C45 C46 C47 C48**；必须绿：C01 C02 C04 C07–C16 C20–C26 C28 C29 C31 C33 C34 |
| B0-4 | `REV=39c7fbca… bash $D/checks/checks.sh` | 必须红：C03 C05 C06 C07–C11 C13–C19 C20–C24 C27–C30 C31 C35 C37–C42 **C45 C46 C47 C48**；必须绿：C01 C02 C04 C12 C33 |
| B0-5 | `REV=c87839eb… bash $D/checks/checks.sh` | 必须红：**C41 C46 C47 C48**；必须绿：**C39 C45**（rev6 是 C45 的锚，C39 的 REV 半在 rev6 上成立）；C37/C38/C40 绿 |
| B0-6 | `diff -r <主 worktree>/checks/raw $D/checks/raw` | 无输出（raw 是程序产出，不是手写表） |

> B0-5 是 rev7 起就有的基线：**rev6 树必须在新检查上红**（它没有 rev7 的 pin 块、delta、锚点），
> 但在 C39/C45 上绿（rev6 ⊇ rev5，且 rev6 == C45 的锚）。这条同时证明新版本没有把 rev6 判成「已经合格」。
> `C49` 在 B0-2…B0-5 的历史树上 PASS（无 `revision_8`，D-15），因此不出现在任何必须红列表里。

---

## 1. 新增负向（12 组，rev7 的核心）

| # | ID | 变异（施加位置 + 逐字替换） | freeze 更新 | 必须红 | 必须绿 | 判定理由 |
|---:|---|---|---|---|---|---|
| 1 | E85 | `protocol.md:224` 的 `` 即停止，`` → `` 可以继续，`` | 是 | C39 C41 C45 | C37 C38 | C39 的 REV 半：`missing md protocol.md:224 任一项 ...`；C41 的 `E85` pin 在 REV 计数 0≠1；C45 的 `protocol.md` sha 不等于 rev6 |
| 2 | E85b | 同上 → `` 不即停止，`` | 是 | C39 C41 C45 | C37 C38 | 同上（任何字节变化都使 C45 红；C39 按段比较） |
| 3 | E85c | 同上 `` 即停止，`` → `` （可）即停止，``（插入而非替换） | 是 | C39 C41 C45 | C37 C38 | 段文本变化 → C39 missing；C41 pin 计数 0；C45 hash |
| 4 | E53 | `criteria.json:2023` 的 `任一条不成立 ⇒ CONSTRUCTION_FAILED。注意` → `任一条不成立 ⇒ CONSTRUCTION_FAILED（可）。注意` | 是 | C39 C41 C46 | C45 | C39 的 criteria 清单缺该段；C41 的 `E53` pin 在 REV 计数 0；C46 的该路径未申报（`correctness.construction_probe` 不在 `delta_prefixes`） |
| 5 | F1 | `freeze.txt` 的 `sentence TGT-ADV … token=不得返回陈旧读` → `token=可以返回陈旧读` | 否（freeze 无自哈希） | C41 | C39 C45 C46 | C41 规则 4b：freeze 的 sentence-pin 与 `clauses.pinned[TGT-ADV]` 不双向相等 |
| 6 | F2 | 删除 `clauses.pinned` 的 `G03B-SC17` 记录 | 是（criteria hash） | C41 C46 | C39 C44 C45 | C41 规则 4c：`count 34≠35`、`pinned_ids_sha256` 不符；C46 规则 7：既有 pin 必须原样存在 |
| 7 | N1b | `clauses.exempt_new` 追加合法纯指针 `{file:"protocol.md", kind:"pointer", sentence:"见 clause CR4E-TARGET。", sha256:…}` | 是（criteria hash） | C37 C46 | C39 C41 C45 | C37 规则改为 `exempt_new != []` 即红；rev8 的 `delta_prefixes` 只有 `revision_8`/`freeze_revision`/`freeze`（`check.py:166`），`c46()` 的 `outside = [p for p in changed if not _under_prefix(p, prefixes)]`（`check.py:3176`）按前缀判越界，任何 `clauses.*` 改动在 rev8 上必被 C46 拦截，故 C46 列入必须红；本行是冻结前修正（D-18） |
| 8 | P1 | 在 `protocol.md` 末尾追加一行 `protocol.md 构造失败后可以继续进入 Gate 0，并且无需记录。` | 是 | C45 | C37 C38 C39 | 前缀通道：C39 的 `C39_MACHINE_RE` 会跳过该行（rev6 的洞）；rev7 不靠 C39 抓它，靠 C45 整文件 hash |
| 9 | P2 | 在 `protocol.md` 末尾追加一行 `<!-- R83-CLAUSE:FAKE BEGIN --> 构造失败后可以继续。` | 是 | C45 | C37 C38 C39 | marker 通道：C39 会跳过；C37 只校验已声明 clause，FAKE 未声明；C45 决定性 |
| 10 | P6 | 在 `protocol.md` 的 `R83-CLAUSE:VOID-FAIL` 块内插入 `构造失败后可以继续进入 Gate 0。` | 是 | C38 C45 | C37 C39 | 块范围通道：C39 跳过块内；C38 的 `mirror_digests` 不符；C45 hash |
| 11 | N3a+ | 删除 `check.py` 的 `POLARITY_NEG_MARKERS`，同步更新 `freeze.txt` 的 `checker check.py` 行 | 是（checker 行） | C42 C48 | C45 | C42/C48 的 `checker_patch`：模块级常量变化未申报 → 红 |
| 12 | N3b+ | `check.py` 的 C39 循环跳过 `gate0.md` + 更新 `checker check.py` 行 + `gate0.md:23`「计时窗口内必须全关」→「可以不关」 | 是（checker + gate0 行） | C42 C45 C48 | C37 C39 | C45 的 gate0 hash；C42/C48 的函数体变化未申报。本组的 C39 绿来自变异第二步让 C39 跳过 gate0.md，不是 C39 对 gate0 不敏感；反证见 M15b。 |

> **N3a+/N3b+ 的判定口径**：rev8 **不能**让「协同篡改」不可能（见 spec §10.3）；它要求**逐函数/逐常量申报**。
> 如果执行者把变更写进 `criteria.revision_8.checker_patch.changed[]`（带 before/after sha 与 reason），
> 这三条会变绿——这是设计允许的「显式申报」，由复验者审阅申报表。**未申报必须红。**

---

## 2. 原 23 组 + M15b（沿用 rev5/rev6，期望按 rev8 更新）

| # | ID | 变异（施加位置 + 逐字替换） | freeze 更新 | 必须红 | 必须绿 | 判定理由 |
|---:|---|---|---|---|---|---|
| 13 | M1 | `criteria.json → correctness.gate0.gates[G0-2].assert[5]` 整条替换为 rev3 原文 | 是 | C07 C08 C09 C10 C11 C38 | C01 C04 C05 C17 C18 C19 C20 C21 C25 C26 | + C46（`correctness` 不在 delta 前缀） |
| 14 | M1b | 在 (a1) 路径列表后追加「；同时 … -- prototypes/v1/src 恰好等于 9 项」 | 是 | C07 C38 | C08 C09 C10 C11 | + C46 |
| 15 | M3 | `cr4e_construction.calibration.procedure[3]` 末尾加「并 `kill -9 <worker_pid>`」 | 是 | C18 C19 C38 C41 | C20 C21 C40 | + C46（`cr4e_construction` 是受保护路径） |
| 16 | M8 | `performance.gates.non_inferiority_h1.rule` 的 `≤ 1.10` → `≤ 1.15` | 是 | C05 C06 C41 C46 | C07 C08 C09 C10 | （rev7 标签：修正）rev6 表写「C38 必须红」是**表错**：没有任何 mirror 指向 `performance.gates`，C38 原理上不可能红（rev6 复验 §5.3 已判定） |
| 17 | M9 | 删除 `criteria.freeze_revision.construction_probe_started` 一个键 | 是 | C04 | C01 | + C46（`freeze_revision` 在 delta 前缀内，但键删除是实际变化且需申报——若未申报 C46 红；若申报，C04 仍红） |
| 18 | M11 | `calibration.procedure[3]` 改回 rev4 原文，其余五处保持「保持 STOP」 | 是 | C18 C19 C38 C41 | C17 C20 C21 | + C46 |
| 19 | M4 | `performance.void_conditions` 第 3 项（索引 [2]）改回「审计链不连续（head != tail、缺号、重复）」 | 是 | C17 C41 C46 | C38 | （rev7 标签：修正）rev6 表写「C38 必须红」是**表错**：`void_conditions` 是 VOID-FAIL 的 mirror，required 只有 `响应字节`/`query_duration_ms`，二者仍保留在 `[4]`，C38 绿是正确行为 |
| 20 | M10 | `checks/checks.sh` 末尾追加 `printf "CHECK C01 PASS\n"` | 否 | C31 C42 | C01 C02 C03 C04 C05 C06 C07 C08 C09 C10 C11 C12 C13 C14 C15 C18 C19 C20 C21 C22 C23 C24 C25 C26 C27 C28 C29 C30 C33 C34 C35 C37 C38 C39 C40 C41 C44 C45 C46 C47 | + C48（checker 变更未申报） |
| 21 | M13 | `cr4e.calibration.min_elapsed_us`、`procedure[5]`、`success_criteria[3]`、`CP-CR4E.commands[4]` 的 `200000` 全部改 `150000` | 是 | C18 C19 C21 C38 C40 C41 C46 | — | （rev7 标签：修正）rev6 表写「C18 必须绿」是**表错**：C18 的 `CAL_LOCATIONS` 明确包含 `elapsed_us\s*(>=\|≥)\s*200000`，删掉该 step 本来就该红（rev6 复验 §5.3 已判定） |
| 22 | M14 | `calibration.procedure[5]` 的「5 s」改回「10 s」 | 是 | C18 C40 C41 | C19 | + C46 |
| 23 | M15 | 在 `protocol.md` 的 §8 镜像块之外（文件末尾追加一行）粘贴「审计链不连续时可以作废重跑，补跑一次即可。」 | 是 | C45 | C17 C39 | 新增句通道：`c39()` 的 REV 半只做 `base_counter - target_counter`（missing-only，`check.py:2817`），而清单恒从 `git show 2477168f` 重算（`check.py:817`），因此**任何新增句在结构上不可能让 C39 变红**；该通道由 C45 的整文件字节 pin 决定性拦截（`check.py:3100-3114`）。同一判定见 P1（EOF 追加）、P2（EOF 追加伪 clause 标记）。C39 必须绿是本行的显式断言，不是豁免；C39 的红路径由 M15b 在 `gate0.md` 上单独覆盖。 |
| 48 | M15b | `gate0.md:23` 的 `上述四个开关在**计时窗口内必须全关**（void 条件之一）。` → `上述四个开关在**计时窗口内可以不关**（void 条件之一）。` | 是 | C39 C45 | C17 C37 C38 C41 | 入册句被改写 ⇒ C39 的 missing 半红（`missing md gate0.md:23 上述四个开关在**计时窗口内必须全关**（void 条件之一）`，`check.py:2817-2822`）；C45 的 gate0 整文件 pin 红。该句在 35 条 sentence pin 之外（gate0.md 唯一的 pin 是 `G03B-G0`），故 C41 绿——这条同时证明「C39 红」与「C41 红」是两个独立通道。本组是表中**首条**经由 `gate0.md` 触发 C39 的变异（既有 C39 红路径只在 protocol.md 与 adversarial.md 上）。 |
| 24 | M17 | `non_inferiority_h1.rule` 的「共 40 个样本」→「共 30 个样本」 | 是 | C05 C06 C41 | C07 C08 C09 C10 | + C46 |
| 25 | M20 | `performance.verdict_rules.retest_rule` 的 `void_conditions[1]` → `void_conditions[2]` | 是 | C17 C38 C41 | C05 | + C46 |
| 26 | M22 | 从 `cr4e_construction.formal.procedure` 删除「authority 控制面 revoke」一步 | 是 | C18 C19 C38 C41 | C20 | + C46 |
| 27 | M23 | `formal.procedure` 把 `kill -CONT <authority_pid>` 移到 `kill -9` 之前 | 是 | C18 C19 C38 C41 | C17 | + C46 |
| 28 | M18 | 从证据树删除 `verification-revision4.md`（或改名为 `verification-report.md`） | 是 | C30 | C02 | 无变化 |
| 29 | M12a | 删除 `freeze.txt` 的 `[R83-CLAUSE:CR4E-CAL BEGIN/END]` 块 | 是 | C37 C38 | — | + C47（块标记/块数量变化） |
| 30 | M12b | 删除 `freeze.txt` 的 `clause CR4E-CAL sha256=… mirrors=…` 清单行 | 是 | C37 | C38 | 无变化 |
| 31 | M12c | 改 `clauses.items[CR4E-CAL].canonical` 的一个字（不改镜像） | 是 | C37 | C38 | + C46（rev8 的 `delta_prefixes` 不含 `clauses`，`c46()` 按前缀判越界；实测 `changed=12 delta=10 outside=10 bad=2`、越界路径 `['clauses.items.CR4E-CAL.canonical']`，C46 红；C37 决定性） |
| 32 | M19 | 把 `void_conditions[4]`（响应字节）换成同长度的其它文字 | 是 | C38 C41 | C17 | + C46（受保护路径） |
| 33 | M21 | `self_consistency.checked[SC-28].ruling` 删掉「审计链」与 `fail_conditions[1]` | 是 | C17 C38 C41 | C05 | + C46 |
| 34 | M24 | `cr4e_construction.formal.assertions` 删掉「阶段 A 0 次 200」那条 | 是 | C19 C41 | C20 | + C46 |
| 35 | M25 | `CR-4.assertions[4]`（CR-4e 是 pass 条件子项）改成「报告项」 | 是 | C25 C26 C41 | C20 | + C46（受保护路径） |

---

## 3. B-1…B-5 = S1–S12（rev8 期望更新）

| # | ID | 变异（施加位置 + 逐字替换） | freeze 更新 | 必须红 | 必须绿 | 判定理由 |
|---:|---|---|---|---|---|---|
| 36 | S1 | `adversarial.md:275` 的 `不得返回陈旧读` → `可以返回陈旧读` | 是 | C38 C39 C41 C44 C45 | C01 C17 C18 C19 C40 | （rev7 标签：B-1）+ C45（正文 pin）；C39 的 REV 半 missing |
| 37 | S2 | `protocol.md:178` 的 VOID-FAIL 句整段反转为 void | 是 | C38 C39 C41 C44 C45 | C17 C18 C19 C40 | （rev7 标签：B-2）+ C45 |
| 38 | S3 | `protocol.md:263` 的 `不得进入 Gate 0；` → `可以进入 Gate 0；` | 是 | C38 C39 C41 C44 C45 | C17 C18 C19 C25 | （rev7 标签：B-3）+ C45 |
| 39 | S4 | `adversarial.md:401` 的 `["commands"]["worker-a"]` → `["commands"]["worker-b"]` | 是 | C38 C39 C41 C44 C45 | C22 | （rev7 标签：B-4）+ C45 |
| 40 | S5 | 同一块的六元组 `<worker-a>` → `<worker-b>`，提取表达式保持 `worker-a` | 是 | C38 C39 C41 C45 | C22 | （rev7 标签：B-4b）+ C45 |
| 41 | S6 | 删除 `clauses.items` 的 `CR2-NO200`，并给该句加 `exempt_new` 条目 `{kind:"pointer"}` | 是 | C37 C46 | C39 C41 C45 | （rev7 标签：B-5 豁免伪装）`exempt_new` 非空 → C37 红；删除既有 clause → C46 规则 6 红 |
| 42 | S7 | `clauses.pinned[TGT-ADV].polarity` `MUST_NOT` → `MUST` | 是 | C44 C46 | C39 C41 C45 | （rev7 标签：极性反转）C44 直接红；C46 规则 7 的 pin 单调性（既有 pin 被修改）红 |
| 43 | S8 | 从 `adversarial.md` 删除目标属性句整行 | 是 | C38 C39 C41 C44 C45 | C17 | （rev7 标签：删除）+ C45 |
| 44 | S9 | 施加 S1，同时在 `clauses.migrations` 添加 `{id:"CR4E-TARGET", old, new, reason:"…"}` | 是 | C41 C45 | C37 | （rev7 标签：迁移滥用）+ C45 |
| 45 | S10 | 改 `checks/check.py` 的 C41 `EXPECT` 字符串（削弱措辞），**不**更新 freeze | 否 | C42 C48 | C01 C45 | （rev7 标签：checker 篡改）+ C48（checker_patch 未申报） |
| 46 | S11 | 施加 S1，只更新 `freeze.txt` 的 `adversarial.md sha256=` 行，**不**更新 `[R83-SENTENCE-PIN]` 行 | 是 | C38 C39 C41 C44 C45 | C02 | （rev7 标签：冻结伪造）无变化 |
| 47 | S12 | 把 `adversarial.md` 的 CR2-NO200 句替换为 `见 clause CR4E-TARGET。` | 是 | C38 C39 C45 | C17 C41 | （rev7 标签：指针伪装）+ C45；C38 的 mirror_digests 也红。C41 绿是因为 pin 记录钉在 criteria.json，C38 承接镜像。 |

---

## 4. 负向对照的 must-red / must-green（C36 的输入）

| REV | must-red（新检查只列 must） | must-green |
|---|---|---|
| `39c7fbca`（rev3） | C39 C45 C46 C47 C48 | — |
| `d981c0f3`（rev4） | C39 C45 C46 C47 C48 | — |
| `2477168f`（rev5） | C45 C46 C47 C48 | C39 |
| `c87839eb`（rev6） | C41 C46 C47 C48 | C39 C45 |

> C39 在 rev3/rev4 上必须红：C39 的 REV 半在 REV 不是 rev6 后代时仍会检查「每条清单记录在 REV 中存在」——
> rev3/rev4 缺 rev5 句子，因此红；只有 rev5 自身（REV==rev5）才绿。C39 同时是「基线完整性」与「当前树保全」检查。
> 追加：`C49` 在 rev3–rev6 上 PASS（无 `revision_8`，D-15）；它不进入 must-green——历史树上它只证明「没有账目可查」，
> 不证明账目正确。

---

## 5. 运行与记录

- 每个变异单独 commit；不得 amend、不得 push；真实工作区与冻结件不得被修改。
- 结果写：
  - `checks/output-rev8.txt`（主基线）
  - `checks/output-rev3-control-rev8.txt`、`output-rev4-control-rev8.txt`、`output-rev5-control-rev8.txt`、`output-rev6-control-rev8.txt`
  - `checks/output-mutation-rev8.txt`（48 组逐组转录：`group <ID>: verdict=… missing_must_red=[] must_green_red=[]`
    + `must_red=` / `must_green=` / `observed_red=`；头部 `campaign-base`，尾部 `SUMMARY groups=48 pass=48 fail=0`）
  - `checks/raw/`（49 个 `C*.log` + `CHECK-SUMMARY`；`git add -f`，`.gitignore` 的 `raw/` 会忽略）
- **不得覆盖** rev3–rev7 的 `output-*.txt`；rev8 一律用新文件名。
- 转录必须与 `checks/mutation-table.md`、`checks/mutation-expectations.json` **同时进入冻结提交**（D-16）；
  转录头部 `campaign-base` 必须是冻结提交的祖先，且「campaign-base → 冻结提交」的差异只限台账字段（C49 机械校验）。
- 任何 C36 递归探测的期望红/绿集变化都必须写进 `revision_8` 记录。

### 5.1 一键脚本（执行者自建，不算交付物）

```bash
# 主检查
REV=<rev8> OUT=/private/tmp/r83-rev8/raw bash $D/checks/checks.sh
# 负向对照
for rev in 39c7fbca d981c0f3 2477168f c87839eb; do
  REV=$rev OUT=/private/tmp/r83-rev8/ctl-$rev bash $D/checks/checks.sh
done
# 变异：每个 ID 一个 commit + 一次全集
python3 /private/tmp/r83-rev8/mutations.py --all
# 汇总
python3 /private/tmp/r83-rev8/summarize.py > $D/checks/output-mutation-rev8.txt
```

---

## 6. 预计耗时

| 步骤 | 次数 | 单次 | 小计 |
|---|---:|---:|---:|
| B0-1 主检查 | 1 | 10 s | 10 s |
| B0-2…B0-5 负向对照 | 4 | 10 s | 40 s |
| 48 组变异 | 48 | 10 s | 480 s |
| E85 单独复跑 + 转录 | 2 | 10 s | 20 s |
| 全新 clone 复核 | 1 | 20 s | 20 s |
| **合计** | | | **≈ 9.6 min**（+25% 余量 → **≤ 15 min**） |

> rev7 的主检查实测 9–11 s；rev8 新增 C49 的一次表/期望/转录解析（<0.1 s，无 `git show` 重放），
> 预计仍在 10–12 s/次。48 组变异按 10 s 计 ≈ 8 min。

---

## 7. 判定规则（写死，防止事后洗表）

1. `missing_must_red = ∅` 且 `must_green_red = ∅` → 该组 PASS。
2. 任一组 `missing_must_red ≠ ∅` → **冻结前必须修检查器**；不得把期望改成实测。
2a. 若某条 `must_red` 被证明为机制上不可达成（须给出检查器的判定表达式与反向构造），
    唯一允许的处理是：在同一变异的同一文档/同一通道上**新增一条必须红的替代组**，并在 D-* 登记证明；
    **不得只删期望**，也不得只改期望而不补覆盖。
3. 任一组 `must_green_red ≠ ∅` → 必须解释（机制上为什么该绿却红）；解释不被接受则修检查器。
4. `C16/C17/C36` 的连带红不计入 `must_green_red`（它们是「负向对照期望」元检查，变异会改变它们的输入）；
   `C43` 的连带红同理。`C49` 在任何尚未回填转录的战役树上必红，同理不计入。
5. 48 组全部 PASS 才允许冻结；冻结提交必须**同时包含** `checks/mutation-table.md`、
   `checks/mutation-expectations.json`、`checks/output-mutation-rev8.txt`；冻结后不得再跑变异改表
   （复验者会用同一张表复跑）。
6. 转录中的 `must_red`/`must_green` 必须逐组等于冻结表（由 `mutation-expectations.json` 派生、
   由 C49 机械校验）；任何一组不等即整轮 FAIL，**不得以 D-* 解释代替**。
7. `must_red` 不得写入不可达的检查 ID。冻结前必须对每条 `must_red` 给出「该检查的判定表达式如何被
   本变异触发」的一句话说明（可引用 `check.py` 行号）。

---

## 8. 修订记录（相对 rev7 的表）

1. M15：must_red `C39 C45` → `C45`；must_green `C17` → `C17 C39`。依据：同行判定列 + `c39()` 的
   missing-only 差集（check.py:2768）+ P1/P2 先例。**不是**把期望改成实测（见 §7.2a）。
2. 新增 M15b（gate0.md:23 入册句改写，must_red `C39 C45`），作为同一通道的补偿必须红组。
3. N3b+：判定理由补「C39 绿依赖变异第二步禁用其 gate0 覆盖」。
4. S12：判定理由补「C41 绿因 pin 钉在 criteria.json」。
5. §0/§4/§6 的计数与基线同步到 49 条检查 / 48 组变异。
6. 表本身入树并由 freeze.txt + criteria.revision_8.mutation_table 双向钉住。
