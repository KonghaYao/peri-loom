# R83 revision 8 — 机械检查（C01…C49）

**唯一规则**：任何绿色结果都由 `check.py <ID>` 的退出码产生；本目录（以及本仓库）不存在手写的
结果表。`checks.sh` 只做遍历、重定向与退出码汇总。`check.py` 只读
`git show <REV>:<path>`；唯一例外是 C31/C32 读本次运行的 `$OUT`（原始日志与汇总），因为那正是
被检查的执行产物。

## 用法

```bash
REV=<frozen commit> OUT=/private/tmp/r83-raw \
  bash docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/checks/checks.sh
```

- 每条检查的原始输出写到 `$OUT/<ID>.log`（含 `EXPECT:` / `OBSERVED:` / `RESULT:`），
  汇总写到 `$OUT/CHECK-SUMMARY`：`CHECK-SUMMARY registered=49 emitted=49 fail=0`。
- 负向对照示例：`REV=2477168f… OUT=/tmp/rev5-raw bash …/checks.sh`。
- `REV` 必须是完整 40-hex commit；本目录的 `freeze.txt` 也只记录 40-hex（见 D-1）。

## 49 条检查

| 组 | 检查 | 说明 |
|---|---|---|
| 不动（31） | C01 C02 C04 C06–C30 C33 C34 C40 | 与 revision 6 相同的判据/数值/镜像检查；其中 C27/C30 只更新了 revision 常量（D-4） |
| 更新（12） | C03 C05 C31 C32 C35 C36 C37 C38 C41 C42 C43 C44 | 修订链、常量化的 59 项门槛、本次 OUT 的日志自检、`revision_7` 白名单、负向对照、`exempt_new` 必须为空、mirror digest、pin 块双向相等与 35/24 计数、checker manifest/patch、12 条自变异 probe、`即停止` 极性 |
| 重写（1） | C39 | 从 `git show 2477168f` 重算 3,200 条全量清单（md 1,554 / criteria 1,646），逐条在 rev6 与 REV 中做多重集比较 |
| 新增（5） | C45 C46 C47 C48 C49 | 三份正文整字节 pin、criteria 精确 delta 与受保护路径、freeze 行类封闭与块 digest、rev6 commit/report/checker 外部锚点与逐函数/逐文件申报、**变异账目：冻结表 == 期望 JSON == 转录** |

rev8 给 C03/C27/C30/C46/C47/C48 增加了 revision 分发：有 `criteria.revision_8` 时按 rev8 严格判定，
否则回退到 rev7 语义（C46/C49 的 pre-rev8 分支见 D-15、D-17）。除 C49 外没有新增检查项。

### 四层锚定

1. **rev5 → rev6**：`checks/gen_base_inventory.py` 对 rev5 冻结字节做全函数（行切分、机器块
   跳过、CLAUSE 标记跳过、freeze 机器记录行跳过、`[。；]` 切段、`norm` 折叠空白、含 CJK 即入册；
   criteria 用 id-aware leaf 遍历并跳过 `clauses`/`freeze`/`freeze_revision`/
   `performance.threshold_manifest`）。`checks/base-inventory.json` 是 canonical JSON；
   总摘要 `a95c6677…`，条数 3,200。C39 三处（artifact / `check.py` 常量 / `freeze.txt` 行）+
   `criteria.revision_7.base_inventory` 封闭。
2. **rev6 → rev7**：C45 把 `protocol.md`/`gate0.md`/`adversarial.md` 整文件 sha256 钉到
   `c87839eb`；C46 把 criteria 的变化限制在 `clauses`/`revision_7`/`freeze_revision`/`freeze`
   四个前缀内，受保护路径零变化，既有 clause/pin 只允许追加；C47 把 `freeze.txt` 的每一行归入
   封闭机器记录类、空行/分隔线、或 rev5/rev6 已存在的散文行；C38 的 `mirror_digests` 钉住
   40 个 md 镜像块（22 条 clause）。
3. **rev6 不可变对象**：C48 校验 rev6 commit、rev6 复验报告 commit+sha256、rev6 checker sha256、
   rev6 freeze sha256；`criteria.revision_7.checker_patch` 逐函数/逐常量申报
   before/after sha256，C42/C48 要求申报集合与实测变化集合精确相等。
4. **rev7 → rev8（第四层：账目）**：rev7 冻结树 `dd3a3660` 是外部锚点（C48 追加校验它的
   freeze/checker/report 三个 sha256 与「freeze 是 REV 的祖先、也是 rev7 报告提交的祖先」）；
   C46 只允许 `revision_8`/`freeze_revision`/`freeze` 三个前缀变化；C47 把 `freeze.txt` 的
   `mutation_table` / `mutation_expectations` / `mutation_transcript` 三行纳入封闭行类；
   **C49 要求「冻结表 == 由表派生的期望 JSON == 转录」逐组字节相等**，并用转录头部
   `campaign-base` 排除「战役跑在弱树上、冻结的是强树」（D-16）。

### 记录格式

- `freeze.txt` 头部：`revision=8`、`pin_model=byte-anchored: rev5 inventory -> rev6 frozen bytes
  -> exact delta`、`measurement_legs_at_freeze=0`、三个 `false`、四个内容 hash、四个 checker 行
  （含 `checker registered=49`）、`inventory …`、`pinned count=35 …`、
  `pinned_values count=24 …`、`checker_manifest functions=<n> digest=<sha256>`、
  `threshold_manifest_sha256=…`、`mutation_table … groups=48`、`mutation_expectations …`、
  `mutation_transcript … groups=48 pass=48`、`expected_report_name=verification-revision8.md`。
- `freeze.txt` 记录：35 条 `sentence`、24 条 `value`、22 条 `clause` 清单行、4 个
  `REVISION-{5,6,7,8}-RECORD` 块；块内容 sha256 分别由 rev6 冻结字节与
  `criteria.revision_7.record_sha256`、`criteria.revision_8.record_sha256` 钉住（D-3）。
- `criteria.revision_8` 的 key 集合是封闭的 8 项：`verification_of_revision7`、`anchors`、
  `delta_prefixes`、`criteria_delta`、`protected_paths`、`checker_patch`、`record_sha256`、
  `mutation_table`；`criteria.revision_7` 的 10 项原样保留、不可改。
- C46 的 `DELTA_PREFIXES` 仍是检查器常量，精确等于
  `["clauses", "revision_7", "freeze_revision", "freeze"]`（rev7 用）；rev8 用
  `DELTA_PREFIXES_R8 = ["revision_8", "freeze_revision", "freeze"]` 与
  `CORE_PREFIXES_R8 = ["clauses", "revision_7", "revision_8"]`；不接受任何“把 correctness 或
  performance 加进前缀”的修法。

## Deviations（D-*）

### D-1 短 sha vs 40-hex

规格 §5.9 规则 2 要求 header 按 40-hex 校验，但 §7.1 把 `rev6_report_commit` 写成 8 hex
（`e871b0e8`）。本实现把所有 commit 值（`rev6_commit`、`rev6_report_commit`、
`supersedes_commit`、`base_commit`、`candidate_*`、`pin_base_*`）都用 `git rev-parse` 展开为
完整 40-hex；`validate_header` 只接受精确 40-hex 且等于冻结常量，没有引入可匹配任意短串的
宽松正则。criteria 的 `revision_7.anchors`/`verification_of_revision6.commit`/`doc_pins.*.source_commit`
同样使用 40-hex。

### D-2 pre-rev7 兼容语义（C38/C39/C45）

rev3/rev4/rev5/rev6 没有 `revision_7`，因此：

- C45：当 REV 树没有 `revision_7.doc_pins` 时，退化为“REV 的三份正文 == `git show c87839eb:<doc>`”
  （check.py 内常量）。这只覆盖 rev6 及更早树；rev7 及其后代必须走 `doc_pins`。
  rev3/rev4/rev5 的正文不等于 rev6 字节 → C45 红；rev6 等于自己 → 绿；rev7 → 绿。
- C38：当 `revision_7` 不存在时跳过 `mirror_digests` 要求（rev6 没有该字段）；rev7 严格要求
  每个 md 镜像恰好一个 key，且 key 集合精确等于 40 个 md 镜像。criteria 镜像永远不允许 digest。
- C39：当 REV 树没有 `checks/base-inventory.json` 时跳过 artifact 字节比较（rev3–rev6 没有该文件），
  但清单常量、rev6 存在性和 REV 存在性仍然全查；rev7 树缺 artifact 直接红。

### D-3 revision record 块的 digest 来源

规格 §5.9 写“块内容 sha256 必须等于 `criteria.revision_<n>.record_sha256`（rev5/rev6/rev7 各一条）”，
但 `criteria.revision_5`/`revision_6` 没有 `record_sha256`；新增该字段会让 `revision_5`/
`revision_6` 出现在 C46 的实际变化集合里，而 `DELTA_PREFIXES` 只有四项（加入它们等于放宽 C46，
明确禁止）。本实现改为：

- rev5 块内容必须与 `git show c87839eb:freeze.txt` 的 `REVISION-5-RECORD` 块逐行相等；
- rev6 块内容必须与 rev6 freeze 的 `REVISION-RECORD` 块逐行相等；
- 整个 rev6 freeze 由 `rev6_freeze_sha256` 外部锚定（C48）；
- rev7 块内容 sha256 必须等于 `criteria.revision_7.record_sha256`。

这比“读一个可能被同步改写的 criteria 字段”更强：rev5/rev6 块是**逐行字节相等**，而不是摘要相等。

### D-4 C27/C30 的 revision 常量必须更新

任务书写“不动 31”包含 C27/C30，但 rev7 的 `freeze.txt` 必须声明 `revision=7`、
`supersedes rev6`、`expected_report_name=verification-revision7.md`；rev6 的 C27/C30 硬编码
`revision=6` 与 `R83-verification-6.md`，保留它们会使“要求的冻结件”与“检查器”互斥。
本实现只更新这两个检查的 revision 常量：

- C27 期望 `revision=7`、rev6 freeze sha、rev6 commit、`verification-revision7.md`；
- C30 在有 `revision_7` 时要求 `expected_report_name == verification-revision7.md`；
  没有 `revision_7` 的历史树接受 `^R83-verification-[3-6]\.md$`。

未放宽任何判定条件（仍要求 `report` 行与真实文件 sha256/lines/bytes 相等、仍禁止通用报告名、
仍禁止 freeze 自哈希）。

### D-5 C31/C32 的本次运行语义

C32 要求 `$OUT/CHECK-SUMMARY` 存在且 `registered==emitted==48 fail==0`；因此在负向对照运行中
C32 必然红（属于允许的额外红，must-green 列表不含 C32）。C31 检查本次 `$OUT` 的所有日志：
每条日志必须恰好一个 `RESULT` 且 ID 与文件名一致，绿色日志必须有 `EXPECT`/`OBSERVED`。
C31/C32 自身在运行时尚未写出自己的日志，因此 C31 要求除 C31/C32 外的 46 条日志齐全
（`len(ids)-2`）；C32 仍强制 48/48/fail=0。两者都不再回退到 committed `raw/`。
`checks.sh` 先跑 46 条，写临时汇总，再跑 C31/C32 并写最终汇总。

### D-6 HEADER_RE 无法表达的行类

规格 §5.9 的 `HEADER_RE` 只覆盖 `key=value`。以下记录不是该形状，本实现给它们各自的封闭正则，
由 C41/C42/C39 做值校验：`inventory total=…|inventory file sha256=…`、`pinned count=…`、
`pinned_values count=…`、`checker_manifest functions=…`、`checker_delta=…`。
不是 `FREEZE_KEYS` 成员的 `key=value` 行（如 rev6 散文里的 `outcome=…`、`reason=…`）不按 header
处理，而按散文处理：必须逐行存在于 rev5/rev6 的块外行，否则红。新增的 `note=可以继续` 这类行
无法借此通过。

### D-7 C39 对 pre-rev6 树也检查 REV

规格 §5.2 判定 4 说 REV 不是 rev6 后代时“跳过本步”，但 mutation-table §4 明确要求 C39 在
rev3/rev4 上红（“C39 的 REV 半在 REV 不是 rev6 后代时仍会检查每条清单记录在 REV 中存在”）。
本实现选择更严格的一边：始终对 REV 做多重集检查。rev5 是清单的来源，自然全中；rev3/rev4 缺
rev5 句子，故红。该选择不削弱任何检查。

### D-8 C39 的计数域

规格 §5.2 判定 3 写 `count(norm(git show …), text) == k`。直接对整份文件做子串计数会把
**机器块内**的同名文本也计入：例如 `- 断言：` 在 rev5 的 adversarial.md 里出现 10 次，而清单
只登记 9 次（第 10 次在 `R83-CLAUSE` 块外/机器记录上下文）。本实现改为对目标树运行同一个
`gen_base_inventory.py` 全函数，得到目标树的记录多重集，再要求 rev5 的每条记录在目标多重集中
至少出现 k 次（缺一即红）。这既保留“短句/表格/块内 prose/前缀行全部入册”，又不会把被排除的
机器记录当作规范句，也不会因为新增 prose 而误报。

### D-9 pin 的两种归一化

C41 的 sha256 使用 `_pin_norm`（只折叠空白、strip），因为 spec 的 E85 记录值
`a8bd0d8d…` 是 `sha256(norm("任一项 \`CONSTRUCTION_FAILED\` 即停止，"))`，**不**去掉反引号；
用 rev6 的 `_norm`（会去掉 `**` 与反引号）会得到 `c15949ec…`。但计数必须用 `_norm`：文档里的
目标属性句带 `**` 而 pin 记录不带，只有去掉 markdown 才能匹配。现有 33 条 pin 的句子不含
markdown，两种归一化对它们逐字节等价；E85 只用于 sha 与计数（计数时两边都去掉反引号）。

### D-10 新增 checker 单元的申报

规格的 `checker_patch` 只有 `changed[]`（before/after）与 `removed[]`。rev7 新增了
`gen_base_inventory.py`、C45–C48 与若干常量/辅助函数；本实现把所有“rev6 不存在、REV 存在”的
单元也放进 `changed[]`，`before_sha256: null`，`after_sha256` 为实测值。C42/C48 要求
`changed[]` 集合精确等于“实际变化 ∪ 新增”，任何新函数/常量不申报即红。这是对规格 schema 的
扩展（更严格），不是放宽。

### D-11 checker 文件级申报（C48）

规格的 `checker_patch.changed[]` 以“函数/模块常量”为单位。自测发现两类变更不在该粒度内：
`@check(...)` 的 `EXPECT` 字符串（decorator 参数）与 `checks.sh`/`README.md` 的字节改动。
C42 能通过文件 hash 与 `checker_delta` 抓住它们，但 C48 的逐函数申报看不到。本实现把
`checker_patch.changed[]` 扩展为“单元 ∪ 文件”：四个 `CHECKER_FILES` 中任何字节变化都必须在
`changed[]` 里有一条以文件名为 `name`、带 before/after sha256 与 reason 的记录；未申报 →
C48 红（M10 / S10 因此命中 C42 + C48）。rev7 自己的四个文件都在 `changed[]` 中申报。
这是对 schema 的收紧，不改变任何判据。

### D-12 C44 的否定窗口（继承 rev6 的 N-6）

C44 的 token 计数只在 `record.sentence` 内做；否定窗口使用多字符标记表 + `：` 边界，
不是字面的 40 字符窗口。该偏离在 rev6 已被判非承重：句子本身由 C41 字节 pin，C44 只做极性
词表/见证一致性。rev7 未改实现，仅把 `即停止` 加入 `PROCEDURE` 词表。

### D-13 M15 的 must_red 更正（2026-11-08，rev8 冻结前）

原文：rev7 规格输入 `mutation-table.md`（sha256 `093a95fa…`）第 65 行的「必须红」写 `C39 C45`，同一行判定列
写「C39 仍绿」。更正为 `must_red=C45`、`must_green=C17 C39`。依据三条，全部与「实测」无关：

- (a) 该行判定列自身：它已经断言「C39 仍绿（该句 CJK≥8，但 REV 半只查 missing，不查 additions）」；
  「必须红」与「判定理由」在同一行互斥，属表内部矛盾；
- (b) `c39()` 的判定是 `base_counter - target_counter`（missing-only，`check.py:2817`），而清单恒从
  `git show 2477168f` 重算（`check.py:817`）——**任何新增句在结构上不可能让 C39 变红**，这不是「这次没红」；
- (c) 同表 P1（EOF 追加）、P2（EOF 追加伪 clause 标记）对同一通道已写成 `must_red=C45` + `must_green` 含 `C39`。

**补偿**：新增 M15b（改写 `gate0.md:23` 的入册句），`must_red=C39 C45`、`must_green=C17 C37 C38 C41`，
实测 `red={C32,C39,C43,C45}`，因此 C39 的「missing」红路径仍在表内被覆盖。本更正发生在 rev8 冻结之前，
且在转录生成之前；转录由 `mutation-expectations.json` 派生，C49 逐组校验「表 == 期望 == 转录」相等。
按 §7.2a，这既不是「只删期望」，也不是「只改期望而不补覆盖」。

### D-14 rev8 为什么不改 C45 的 doc pin

三份正文（`protocol.md` / `gate0.md` / `adversarial.md`）在 rev8 零字节改动，继续直接钉 rev6 字节是最强的
可陈述事实（`rev6 == rev7 == rev8`，传递相等）。引入 `revision_8.doc_pins` 只是把同一事实换成两步断言
（rev8 == rev7 且 rev7 == rev6），不增加约束，却会让 C46 多一个可篡改的中间层。因此 `revision_8` 的
八个 key 里没有 `doc_pins`。

### D-15 C49 在 pre-rev8 树上 PASS

与 D-2 的 C38/C39/C45 兼容约定一致：没有 `revision_8` 就没有账目可查，C49 打印
`no mutation ledger (pre-revision-8 tree)` 并返回 0；它不对历史树的判据内容作任何断言。
与之相对，**rev8 树上 C49 是严格的**：`revision_8.mutation_table` 缺失、转录缺失、表/期望/转录任一不相等
都是 FAIL（这就是它能在战役树上按 §7.4 计入「允许额外红」的原因）。

### D-16 转录与 raw 前移到冻结提交 + 战役基线可核实

rev7 的 `output-mutation-rev7.txt` / `raw/` 在 `dd3a3660`（冻结之后）才进树，`e048b734`（冻结语义提交）
里没有它们，因此冻结时刻无法机械验证 §7.5。rev8 起：`mutation-table.md`、`mutation-expectations.json`、
`output-mutation-rev8.txt` **必须包含在冻结提交内**并由 `freeze.txt` 钉 sha256；转录头部记录
`campaign-base`，C49 机械校验「战役基线 → 冻结提交」的文件差异只限台账三项
（`output-mutation-rev8.txt`、`freeze.txt`、`criteria.json`），且 criteria 的路径级 diff 只限
`revision_8.mutation_table.*`，从而排除「战役跑在弱树上、冻结的是强树」。`raw/` 可在冻结提交内或紧随其后，
但必须由 C31/C32 在冻结提交上重跑一次并留存。

### D-17 C03/C27/C30/C47/C48 的 revision 分发（pre-rev8 回退）

规格 E9/E10/E15 只写了 rev8 的严格取值，但冻结树的换代是**就地**发生的：在 rev8 的
`criteria.json`/`freeze.txt` 落盘之前，本检查器仍要能被 rev7 冻结树执行（否则「先改检查器、再重算
freeze」的顺序会暂时把整棵树判红，无法区分「补丁错了」与「还没重冻结」）。因此这五条改为按
`criteria.revision_8` 是否存在分发：

- 在场：(C03) `revision=8` + `supersedes rev7`（`868fa675…` / `dd3a3660…` / `2026-11-08T15:30:00Z`）、
  (C27) 同一组 token 与 `verification-revision8.md`、(C47) 记录块必须是 `{5,6,7,8}` 且块 8 的 sha256
  等于 `revision_8.record_sha256`、(C48) 追加 rev7 五个锚点与 `_checker_patch_eval(crit,"revision_8",REV7,REV)`；
- 不在场：保持 rev7 的取值与 `{5,6,7}` 记录块。

不回退会打开的口子已被显式堵住：`c03()` 里加了「`freeze.revision == 8` 但没有 `revision_8` → 红」
（E9a），C49 同样把这种树判红，C46 的 rev7 分支则会把 `revision_8` 落到 delta 前缀之外。
rev8 分支本身**没有**放宽任何条件：锚点、记录块 digest、checker 申报、expected_report_name 全部照旧严格。
另外 C48 的 rev7 报告锚点用的是「rev7 freeze 是 REV 的祖先」+「rev7 freeze 是 rev7 报告提交的祖先」，
而不是「报告提交是 REV 的祖先」——后者在 rev8 树上永远不可能成立：报告提交 `473befbc` 是 rev7 冻结
`dd3a3660` 的**后代**（复验发生在冻结之后），而 rev8 正是从 `dd3a3660` 分出来的。

### D-18 N1b 判定修正与 M12c 理由修正（2026-11-08，rev8 冻结前）

N1b 的判定理由与 `must_green` 沿用了 rev7 的前提（「`clauses` 在 delta 前缀内 → C46 绿」），
但 rev8 的 `delta_prefixes` 已经不含 `clauses`。三条独立、无需测量的证据：

- `DELTA_PREFIXES_R8 = ["revision_8", "freeze_revision", "freeze"]`（`check.py:166`）；
- `c46()` 的 `outside = [p for p in changed if not _under_prefix(p, prefixes)]`（`check.py:3176`），
  越界即 `bad.append`（`check.py:3178`）并 FAIL（`check.py:3289`）；
- 反证：rev7 冻结树 `dd3a3660` 上同一 `exempt_new` 变异（rev7 的 `DELTA_PREFIXES` 含 `clauses`）
  实测 C46 `changed=59 delta=10 outside=10 bad=0` → PASS；rev8 树上同一变异实测
  `bad=1 || changes outside delta prefixes: ['clauses.exempt_new']` → FAIL。

因此 `clauses.exempt_new` 在 rev8 上必被 C46 拦截：C46 从 `must_green` 移入 `must_red`，
`must_green` 收缩为 `C39 C41 C45`。选择该修法（β）而非「删掉 C46」的理由：断言数保持 5
（1 red + 4 green → 2 red + 3 green），覆盖只增不减；「删掉 C46」是只删期望以匹配观测，
与 rev7 判 FAIL 的 M15 阻断（转录把 `must_red` 收窄为 `C45` 且无 D-* 登记）同构，
且会把 C46 塞进 §7.4 未列出的允许额外红。

同一陈旧前提也出现在 M12c 的判定理由里（「`clauses` 在 delta 前缀内 → C46 绿」，
`mutation-table.md:82`）；实测 C46 红：`changed=12 delta=10 outside=10 bad=2 ||
changes outside delta prefixes: ['clauses.items.CR4E-CAL.canonical'] ; CR4E-CAL: canonical changed`。
该行只改判定理由，`must_red=C37`、`must_green=C38` 不变。

独立裁定报告：`verification-n1b-adjudication.md`，sha256
`aae906a5676e39ceb7b8a45edf1568670a309805bf0e7f9f43ffc2895fd50c9c`（414 行）；
原始副本保留在 `/private/tmp/r83-rev8-stageC2/`（`.peri/plans/` 的副本会被覆盖且被忽略，不作依据）。

### D-19 C2′ 同步 checker_patch 的 README 字节钉

C2（`5e448173…`）按任务书 §3.4 在 `checks/README.md` 新增 D-18，README 字节因此变化（283 → 310 行）。
但 `criteria.revision_8.checker_patch.changed[]` 里 `README.md` 的 `after_sha256` 仍指向 C 时的字节
`17de1424fa01419b41482f4ff8f040359d900ad4da58660ac63d20a7ff6e622f`，于是 C48 在 C2 树上报
`README.md: declared after_sha256 != <C2 树内 README>`，C2 自检的红集变成 `{C32, C48, C49}`（46 PASS）。

处置：把该条目的 `after_sha256` 同步到新 README 字节、`reason` 更新为
`revision 8 checker file pin (D-13..D-19)`；并按既有规则同步 `freeze.txt` 的
`checker README.md sha256/lines/bytes` 行与 `criteria.json sha256/lines/bytes` 行、`frozen_at_utc`。

未变清单（逐项）：

- `before_sha256 = 7f01f6c6eb74ce9bbcf9214359df2e0779d004cfe3ff3d79a661f06a230a152e`（rev7 README，未动）；
- `changed[]` 成员仍是 48 条、`removed: []`；`checks/check.py` / `checks.sh` /
  `gen_base_inventory.py` 字节未变；`checker_manifest functions=244
  digest=a36a570d2bff10d3bfed74171909936886de257c88c1a9bb1262688e1b3c18da` 未变。

为什么这不是「把期望改成实测」：该字段是构件字节钉，断言语义是「冻结树内该文件的字节 == 申报值」，
同步只改变申报值本身，C48 的判定强度不变——它仍然要求申报值与 REV 树逐文件相等（`after_sha256`
仍必须是 REV 树内该文件的真实字节，任一方向的偏差都会报 `declared after_sha256 != ...`）。
这与修改 `must_red` / `must_green` 这类**断言强度**是两回事；`freeze.txt` 的同类字节钉在任务书里
本来就要求随文件合法变化同步（D-13 起的每次台账修正都同步）。

证据：scratch clone `c5b3a67c647f3254a1f5ec2e5e7f59c477ae4169` 上做过同形同步（只改 `after_sha256`、
`reason` 与 freeze 的 criteria 行）→ `registered=49 emitted=49 fail=1`、红集恰 `{C32, C49}`、
`C48 PASS bad=0`；证据目录 `/private/tmp/r83-rev8-stageC2/probe-fix/`。该 probe 提交不进入
`docs/r83-rev8`。

申报：本次同步在 C2′ 中执行；变异战役的 `campaign-base` 为 C2′。

## 输出文件

- `output-rev8.txt`：主基线（49/49，exit 0）。
- `output-rev3-control-rev8.txt`、`output-rev4-control-rev8.txt`、`output-rev5-control-rev8.txt`、
  `output-rev6-control-rev8.txt`：四套负向对照。
- `mutation-table.md`：48 组变异验收表（固定 7 列，rev8 的期望权威）。
- `mutation-expectations.json`：由表机械导出的期望集（`sort_keys` 单行，C49 要求与表逐组相等）。
- `output-mutation-rev8.txt`：48 组变异转录。C49 的解析契约（其余行按散文忽略）：

  ```
  R83 revision 8 — 48-group mutation transcript
  campaign-base: <40 hex>
  table-sha256: <64 hex>
  expectations-sha256: <64 hex>
  group <ID>: verdict=PASS missing_must_red=[] must_green_red=[]
      must_red=<升序、逗号分隔、无空格；空集写 []>
      must_green=<同上>
      observed_red=<同上>
  SUMMARY groups=48 pass=48 fail=0
  ```

  标题里的组数、`mutation_table.groups`、实际组数三者必须相等；`must_red`/`must_green` 必须逐组等于冻结表
  （由 `mutation-expectations.json` 派生）；每条 `must_red` 必须出现在该组的 `observed_red` 里。
- `raw/`：49 个 `C*.log` + `CHECK-SUMMARY`；仓库根 `.gitignore` 忽略 `raw/`，冻结后用
  `git add -f` 提交。**表、期望 JSON 与转录必须在冻结提交内**（D-16）；`raw/` 可在其后单独提交，
  但必须在冻结提交上重跑一次（rev7 的教训是转录进树太晚，冻结时刻无法验证 §7.5）。

## 边界

本检查器只证明“字节没有从已复验的 revision 5/6 漂移”与“账目自洽、字节未漂移”，**不证明变异实现本身**
（变异是否真的落到位、是否比表意更弱，只能由复验者抽组重跑），也不证明正文的自然语言含义；
不运行 Gate 0、性能腿、崩溃恢复，也不代表容量或 SLA。`measurement_legs_at_freeze=0`、
`performance_legs_started=false`、`gate0_started=false`。
