# R83 revision 6 — 机械检查（C01…C44）

**唯一规则**：任何一个 `PASS` 都由 `check.py <ID>` 的退出码产生；本目录（以及本仓库）不存在手写的
结果表。`checks.sh` 只做遍历、重定向与退出码汇总。

## 用法

```bash
REV=<rev5 commit> bash docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/checks/checks.sh
```

- 默认把每条检查的原始输出写到 `checks/raw/<ID>.log`（含 `EXPECT:` / `OBSERVED:` / `RESULT:`），
  并在 `checks/raw/CHECK-SUMMARY` 写 `CHECK-SUMMARY registered=<n> emitted=<n> fail=<n>`。
- 负向对照：`REV=39c7fbca OUT=/tmp/rev3-raw bash …/checks.sh`，会得到 `checks/output-rev3-control.txt`
  里记录的那组红/绿结果。
- `check.py` 只读 `git show <REV>:<path>`，不读工作区、不写仓库；唯一例外是 C31/C32 会读本次运行的
  `$OUT`（原始日志与汇总），因为那正是被检查的执行产物。

## 检查清单

| ID | 查什么 | 命令（等价） | 期望 | 失败含义 |
|---|---|---|---|---|
| C01 | `criteria.json` 合法 | `git show $REV:$D/criteria.json \| python3 -m json.tool` | 退出码 0 | 冻结件不可解析，后续检查无意义 |
| C02 | 四份内容文件的 sha256/行数/字节数与 `freeze.txt` 头部一致 | 对四文件取 `shasum -a 256` / `wc -l` / `git cat-file -s`，与头部 12 项比较 | 12/12 相等 | 改过内容未重新冻结，或头部抄写错误 |
| C03 | revision=4 与 supersedes 链 | 读 `criteria.freeze_revision`、`criteria.freeze`、`freeze.txt` | 三处均为 4 / `eead80bf…` / `39c7fbca…` / `2026-11-08T09:25:17Z` | 没接上 rev3 的冻结链 |
| C04 | 四条零/假声明 | 读 `freeze.txt`、`criteria.freeze`、`criteria.freeze_revision` | 三处值一致；`freeze_revision` 缺 `construction_probe_started` 不算失败（rev3 即如此），出现时必须为 false | 已有测量后才冻结，或声明缺失/写错 |
| C05 | 门槛值未变 | 对 `performance.gates.*.rule`、`performance.retention.{require,absolute_caps_rule,uninterpretable_values}`、`performance.arms` 做 rev3↔rev4 深比较 | 逐项相等 | 放宽或改写门槛，必须回协调者 |
| C06 | 样本量未减 | 比较 `revision_4.numeric_authority.sample_sizes`、各场景 `timed_samples_per_leg`、X1/SOAK | F1/L1=125、B1/H1/W1=20、X1=50、SOAK=500/100，且均 ≥ rev3 | 用减少样本量换通过概率 |
| C07 | G0-2(a1) 真实输出 | `git diff --name-only 5f811433 e5607b14 -- prototypes/v1/src \| LC_ALL=C sort` | 恰好 6 项，且 `G0-2.assert[5]` 逐条写出这 6 条完整路径 | pathspec 与声明集合仍不匹配（rev3 永 FAIL） |
| C08 | G0-2(a2) 真实输出 | 同上，`-- prototypes/v1/tests` | 恰好 3 项 | 把 integration tests 混进 src 集合 |
| C09 | G0-2(a3) 真实输出 | 同上，`-- prototypes/v1/platform` | 恰好 3 项 | platform allowlist 漏项 |
| C10 | G0-2(a4) 全仓并集 | `git diff --name-only 5f811433 e5607b14` | 恰好 12 项 = (a1)∪(a2)∪(a3)，无第 13 项 | 有未声明的生产改动 |
| C11 | G0-2(b) hunk 与 `+` 行落点 | 解析 `git diff -U0 … -- provider.rs` 的 hunk 头与 +/- 计数 | 2 个 hunk：`@@ -4 +4,3 @@`(+3/−1)、`@@ -122,0 +125,25 @@`(+25/−0)，合计 +28/−1；文本含 125–149 与「28 条 +」，不含 132-150 | 行号区间或落点仍与真实 diff 不符 |
| C12 | G0-2(c) 三条路径零改动 | `git diff --stat … -- ownership/provider.rs ownership/context.rs src/session` | 输出 0 行 | 改了本地校验开关或 `lease_window` |
| C13 | sink 字段可寻址 | 扫 G0-2.assert[0..2]、CR-4e、FIX-3、KG-3、gate0/adversarial/protocol | 0 处 `detail.command`；G0-2 计数前提含 `dropped == 0` 与事件过滤 | 字段不可寻址（rev4-R4-B11） |
| C14 | G0-1 区间数学 | 读 `G0-1.interval_math`、`assert[0]`、`gate0.md §G0-1` | 公式逐字；代入值 27/38/[21,38]；活文本只出现 `[21, 38]`，不出现 39 / `ceil(` / `+1` | 区间数学再次自相矛盾 |
| C15 | AM-5 判定式与措辞 | 读 `two_readings` 与 `adversarial.md §AM-5` | 两处都有 `count(NATIVE_LEASE_EXPIRED) ≥ 1` 与 revoked==0；无「互斥」；合取措辞只出现在否定语境；含否定说明 | 判定式退回合取，或保留自相矛盾措辞 |
| C16 | AM-12 fallback 一致 | 读 `fail_if[3]`、`pass_function`、`binary_identity_note.how`、adversarial FAIL 行 | 三处都允许 fallback；`how` 只允许 `git archive`，不得 `git worktree add` | fallback 永远用不上 |
| C17 | void/fail 分类 | 读 `void_conditions`、`fail_conditions`、`retest_rule`、`SC-28` | void 长度 10 且无 5xx；`fail_conditions[0]` 含四类；void[1] 是 429；两处引用 `void_conditions[1]` | fail-open 路径仍在 |
| C18 | CR-4e 单一动作路径 | 读 `CP-CR4E.commands`、`calibration.procedure`、`formal.*`、五份文档 | 标定无 `kill -9` 且保持 STOP；正式腿有 `kill -9` 且不含 errors/200000/elapsed_us；全文无「再 SIGCONT」「再恢复 authority」 | 仍要求互斥的后续动作（rev3 B-3/B-4） |
| C19 | CR-4e 可满足性 | 比较 `CP-CR4E.success_criteria` 与 `calibration.success_criteria`；读 formal 断言 | 两者逐字相同；含采样保真/静默普查/阻塞证明；formal 含 `t_kill < t_cont`、`t_kill_done < t_cont`、`≤60 ms`、`P_kill == P_inc` | 按字面执行必 CONSTRUCTION_FAILED |
| C20 | pass 计数不变量 | 读 `formal.procedure` 与 `formal.assertions` | 定义 `P_inc`/`P_kill`，断言相等、≥2，且 P_inc+1 汇总行不存在 | 「有 pass N」不可判 |
| C21 | CR-4e 数值权威 | 读 `revision_4.numeric_authority.cr4e` | 28 个键值逐项正确 | 数字散落/不一致 |
| C22 | CP-CR2 argv 信封 | 读 `argv_source`、`CP-CR2.commands[1]`、`KG-15.fact`、adversarial §7 | 四处都含 payload/mac/owned-proof.key/read_signed_private；全仓无裸 `#commands` 路径 | 按字面 KeyError（rev3 B-7） |
| C23 | ValidateLease 调用点 | 读 `what_is_in_flight` | 含 4 个 worker 调用点与 `runtime.rs:449`；无「只由 open_store 发起」 | 论据与代码冲突（rev3 B-9） |
| C24 | N-1…N-13 记录 | 读 `revision_log.revision_3.non_blocking` | 13 项、id 连续、每项有 issue 与合法 status | 记录不可核（rev3 B-10） |
| C25 | 探针传导链 | 读 `statuses.UNVERIFIED`、`rule_on_failure`、`round_rules[7]`、`rule_coverage_matrix` | UNVERIFIED 阻止 PASS；rule_on_failure 禁止 Gate 0；rule 8 含 construction_failed+not_run；无 construction_failed⇒PASS 格 | 探针失败可绕过成 PASS |
| C26 | KG-6 授权措辞 | 读 `known_gaps` | KG-6 含「只有用户明确授权」「当前未授权」；其它 KG 不提 CR-4e | 未授权降级（rev3 SC-22） |
| C27 | freeze.txt 文本与自指 | 读 `freeze.txt` | revision=4、supersedes、四行零/假、落点规则；不含自身 sha256；不出现 revision=3 | 冻结链断裂或违反自指规则 |
| C28 | 数值权威可寻址 | 抽取五份文档里所有 `revision_4.numeric_authority.<path>` 并在 JSON 中寻址 | 全部存在 | 引用不存在的权威键 |
| C29 | 旧权威降级为历史 | 读 `revision_3.numeric_authority` 状态；扫活文本 | status=superseded、superseded_by 正确；历史块外 0 命中 | 两个数值权威并存 |
| C30 | 落点唯一性 | `git ls-tree -r --name-only $REV -- $D/`；读 freeze/protocol | 无 `verification-report.md`；freeze 命名 `verification-r83-rev4.md`；证据都在该目录；`/tmp` 只作中转 | 通用名复用导致覆盖（facts F-73） |
| C31 | 无硬编码 PASS 表 | 扫 `checks.sh`/`check.py`/`README.md` 与 `raw/*.log` | 无 `CHECK <id> PASS` 字面量、无 `[PASS]` 行；每条 PASS 日志都有 EXPECT 与 OBSERVED | 回到手写 PASS 表（rev3 §18） |
| C32 | 检查数量自证 | `check.py --list` 与 `CHECK-SUMMARY` | 恰好 C01…C36；摘要 registered==emitted==36、fail==0（首次运行无摘要时只做登记表自证） | 有检查没执行或未登记 |
| C33 | delay/Q̂ 零残留 | 按 JSON 路径扫 criteria 活段；按行扫三份 md | 0 个白名单外命中；白名单命中逐条列出 | 可执行旧公式残留（rev3 §2） |
| C34 | `and`/`or` 优先级 | 静态扫 `check.py` 与 criteria 字符串 | 0 个未加括号的混合布尔表达式 | 判定式优先级导致误判（rev3 §12） |
| C35 | 变更白名单 | rev3↔rev4 JSON 路径级 diff | 所有变化路径都在白名单内；门槛/样本量/round_rules 逐字相同 | 夹带未声明改动 |
| C36 | 负向对照 | 以 `REV=39c7fbca` 逐个运行 A/B/C 三组检查 | A 组 12 条与 B 组 6 条必须 FAIL；C 组 10 条必须 PASS | 检查对已知缺陷不敏感，或过严产生假阳性 |

## 关于输出文件

- `raw/<ID>.log`、`raw/CHECK-SUMMARY`：最近一次运行的原始输出（提交入库）。
- `output-rev4.txt`：在 revision 4 上的完整跑批转录。
- `output-rev3-control.txt`：同一脚本在 revision 3 上的负向对照转录（证明检查有牙齿）。
- `revision3-checks.txt`（上层目录）：rev3 的旧检查记录，**原样保留**，只作为「不可信检查」的证据。

## revision 5 的变更（40 条）

| ID | 查什么 | 期望 | 失败含义 |
|---|---|---|---|
| C04 | 四条零/假声明 | `freeze.txt` + `criteria.freeze` + `freeze_revision` 三处一致；**只有 revision 3 的提交走显式豁免表**，其余修订缺任一键即红 | 已有测量后才冻结，或声明缺失/写错 |
| C05 | 门槛值未变 | 9 条路径同时与 **rev3 和 rev4** 逐字相等 | 放宽或改写门槛 |
| C06 | 门禁数字与样本量陈述 | 6 条规则的十进制数与 `numeric_authority.gates[*].decimals_in_order` 全等；H1「每腿 N 个 / 共 M 个」= `H1_timed_per_leg` 与 `× legs_per_arm_per_round`；样本量不低于 rev4 | 门槛文本与数值权威脱节，或样本量被减 |
| C07–C10 | G0-2 的 (a1)(a2)(a3)(a4) | **解析 `assert[5]` 的冻结文本**（pathspec、计数、路径集合），再与 `git diff` 与 `numeric_authority.g0_2_diff_allowlist` 三方比对；缺段即红 | pathspec 与声明集合不一致，或有未声明的第 13 项 |
| C17 | void/fail 分类 | `void_conditions` 长度 9、无 5xx/审计链；`fail_conditions[0]`=5xx/unknown、`[1]`=审计链，均 FAIL 不是 void；429 仍在 void[1]；retest_rule/SC-28/soak 同步 | fail-open 复辟 |
| C18 | CR-4e **逐位置** | 6 个标定位置 + 5 个正式位置**各自**判定（禁止跨文件拼接）；标定顺序、禁用词、full 镜像的三个超时；正式腿 `revoke`/`Q0==0`/`Qn≥request_bytes`/`P_kill==P_inc`/`kill -CONT` 在 `kill -9` 之后 | 序列在两处不一致 |
| C19 | 跨位置语义合约 | 6 个标定位置的步骤签名完全相同；`CP-CR4E.success_criteria == calibration.success_criteria`；正式位置不含标定阈值；可达性锚点只在 `calibration.procedure` | 字面执行会 CONSTRUCTION_FAILED |
| C30 | 报告落点与存在性 | 无通用名；`freeze.txt` 有 `expected_report_name`；每条 `report … status=committed` 的文件必须在树中且 sha256/行数/字节全等 | 报告未入库或记录与实物不符 |
| C31 | 无硬编码 PASS 表 | `checks.sh`/`check.py`/`README.md` 不含硬编码 PASS；每个日志恰一条 `RESULT`，ID 与文件名一致，PASS 必须带 EXPECT/OBSERVED | 手写 PASS 表复辟 |
| C32 | 注册表完整性 | `C01…C40`；`CHECK-SUMMARY` 报 `registered==emitted==40 fail==0` | 有检查被跳过 |
| C35 | 相邻修订比较 | rev4→rev5 的每个 JSON 变化路径都在白名单内 | 有未声明的改动 |
| C36 | 三段负向对照 | rev3 A/B 组必红、C 组必绿（C08–C10 按 §6.4 更严：缺段即红）；rev4 A 组必红、B 组必绿；逐条打印 REV 与退出码 | 检查失去牙齿或过严 |
| C37 | 条款清单 | `clauses` schema/ID/kind/canonical 长度/severity；每个镜像的 criteria 路径可解析、md 锚点恰好一对；`freeze.txt` 的 `clause <ID> sha256=… mirrors=… files=…` 与条款表双向相等 | 权威文本改了而清单没更新 |
| C38 | 镜像逐位置一致 | 每个镜像按 `form` 检查 steps 顺序 / required / forbidden（否定语境豁免）/ counts / list_lengths；禁止跨位置拼接 | 镜像漂移 |
| C39 | 受保护句覆盖 | 含受保护词 + 祈使标记的句子必须在条款镜像块内或登记在 `clauses.exempt[]`（每条有 `non_normative_kind` + `reason`）；跨文件重复的长句同样要覆盖 | 新规则从缝里长出来 |
| C40 | CR-4e 数值可达性 | `min_elapsed_us == 0.8×call_budget×1000`、`sink_duration_ns_min == 1000×min_elapsed_us`、`60+60 ≤ 120 < 250 ≤ 500`、`5 s > 2×interval`，三个超时在每处 full 标定镜像一致 | 阈值与推导脱节 |

**C39 的边界**：覆盖是**词法**的，挡不住完全避开受保护词的改写；语义守护只有 C38 的 steps/forbidden。

## revision 6 的变更（44 条）

revision 5 被独立复验判 FAIL（5 条阻断，全部在任何测量腿之前）。revision 6 改用
**review-once-then-freeze-bytes**：rev5 的散文逐字保留，`BASE = 2477168fe652…` 是唯一锚点；
新增文本只能进封闭的 clause/pointer/revision_6/机器可证 `exempt_new`；承重断言带显式极性。

### 新增

| ID | 查什么 | 期望 | 失败含义 |
|---|---|---|---|
| C41 | 句子/整值跨修订 pin | `clauses.pinned[]` 的每条句子在 BASE 与 REV 的对应 file/path 中出现 `occurrences` 次（sha 现算）；`pinned_values[]` 的 canonical JSON sha 与 BASE/REV 相等（`exclude` 键比较前删除）；`pin.migrations` 与顶层 `clauses.migrations` 均为空；`BASE` 必须是 `REV` 祖先 | 承重句/冻结值发生任何字节漂移，或声明了迁移 |
| C42 | 检查器自冻结 | `checker check.py/checks.sh/README.md` 的 sha256/行数/字节数与 freeze 相等；`checker registered=44` 等于注册表；`checker base_commit` 是 REV 祖先；`checker_delta` 恰等于「EXPECT 的 sha256 与 `REV5_EXPECT_SHA` 表不一致」的 ID 集合 | 检查器被静默编辑、被削弱而未申报，或注册表被裁 |
| C43 | 自变异探针 | `check.py` 内的 8 条内存探针（P1…P8）必须全部被对应谓词拒绝，未变异文本必须被接受 | 检查器被改弱到不再抓语义反转 |
| C44 | 承重断言极性 | `polarity ∈ allowed`；`token` 在 **record.sentence 内**恰好一次；属于该 polarity 的封闭词表；不被否定（多字符否定标记，40 字符窗口，`：` 视作子句边界；token 自带否定时只查双重否定）；`forbidden` 不命中；witness 存在且极性兼容（同值或 `MUST_NOT ↔ JUDGMENT_FAIL`）、token 在 witness 句中；`criteria.clauses.polarity.tokens` 与 checker 常量逐项相等 | 保留 token 只把否定改成肯定 |

### 重写 / 强化

| ID | 变化 |
|---|---|
| C05 | 59 项路径由 `performance.threshold_manifest` 显式列出；59/59 等于 rev5；58 项同时等于 rev4；`soak.pass_function` 必须含「审计链不连续（`fail_conditions[1]`）」且不含「审计链断裂」 |
| C06 | 逻辑不变（6 条 gate 十进制数、H1 每腿 × 腿数、样本量不降），失败信息中的修订号改为 6 |
| C32 | 注册表 `C01…C44`；`CHECK-SUMMARY` 报 `registered==emitted==44 fail==0` |
| C35 | 白名单追加 `revision_6`、`performance.destructive_actions_window`、`performance.threshold_manifest`；保留 rev5 全部条目 |
| C36 | 三段递归：rev3（33 红 + 5 绿）、rev4（13 红 + 26 绿）、rev5（6 红 + 5 绿），逐条打印 REV 与退出码 |
| C37 | `schema_version=2`、22 条封闭 `required_ids`、33 条 pinned、24 条 pinned values、`pin.migrations=[]`、`exempt_new=[]`、极性词表镜像、`criteria_only_allowed=["CR4E-POST"]` 且 `human_readable_ref` 可解析、22 行 clause 清单双向相等 |
| C38 | 新增 `verbatim`（canonical 必须逐字出现）、`structured`（argv 提取键、六元组逐元素、第 5 元素 == `<argv_shape[4]>`）、`per_mirror_required`（clause 级 required/steps/counts 全空时每个镜像必须自带要求） |
| C39 | 句集不变式：criteria 按路径、md 按文件；`missing` 必须为空；`added` 必须落在 clause 镜像/纯指针/revision 记录/机器可证的 `exempt_new`；`freeze.txt` 的 machine 行与 `R83-CLAUSE` 标记行在分段前整行删除 |
| C03 / C27 / C30 | 修订链常量：`revision=6`、supersedes rev5（`e6ff51bc…` / `2477168f…` / `2026-11-08T11:12:35Z`）、`expected_report_name=R83-verification-6.md`、rev3/rev4/rev5 报告以 `status=committed` 登记 |

### 边界（与 freeze.txt 一致）

- C41/C39 证明**文本没有从已复验的 revision 5 漂移**；不证明 revision 5 文本的自然语言含义正确。
  后者由独立复验对 BASE 的语义审阅承担。
- C39 的 `missing` 是**多重集**、md 按文件比较：同文件内的非承重句移动不会被发现；承重句由 C41 的
  句子 pin 兜底。
- C39 对 `clauses.*`、`freeze.*`、`freeze_revision.*`、`performance.threshold_manifest` 不做句集比较
  （它们由 C02/C03/C27/C37/C41 逐值与逐句校验）。
- C42 只能发现「未重新冻结」的 checker 编辑；同时改 checker + freeze + `REV5_EXPECT_SHA` 的协同
  改写只能由 `checker_delta` 与 `git diff` 审阅发现。
- C43 的探针表若被删除，只能由 C42 的 sha 记录暴露。

### 输出文件

- `output-rev6.txt`：revision 6 冻结提交上的全量转录。
- `output-rev4-control-rev6.txt` / `output-rev3-control-rev6.txt`：revision 6 检查器在 rev4/rev3 上的负向对照。
- `output-mutation-rev6.txt`：35 组变异（原 23 + S1…S12）的逐组结果。
- rev5 的 `output-*.txt` 原样保留，不覆盖。
