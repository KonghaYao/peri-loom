# r84 rev13 判据修订包设计 **v2**

- 性质：**只读分析产物（设计文档）**。本轮未启动栈/容器、未做任何测量、未修改 `rev12/`、`rev12-run/`、
  `rev13-design/` 的任何字节；唯一写入是本文件（`.peri/plans/`，被 `.gitignore` 忽略）。
- 对象：`docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/`（rev12 冻结包）、
  其后的 rev12 84 腿 campaign（`rev12-run/`）、设计 v1 与独立核验报告、协调者裁决。
- 范围：**只设计 rev13 判据修订包**。rev12 的纪元判决 `close-with-FAIL` 不重判、不追溯、不重跑。
- 上级文件（只读，sha256 已复算，见 §1.1）：

| 件 | 路径 | sha256 | 行 / 字节 |
|---|---|---|---|
| 设计 v1 | `rev13-design/rev13-criteria-amendments-design-v1.md` | `8dfeac6cf382e65615ecb606afee24f0ef7c1ae8b6e30cb5fcc4b4615cc307f4` | 1,694 / 116,073 |
| 独立核验（BLOCKER 权威清单） | `rev13-design/rev13-design-verify-report-20261106.md` | `ed094c61d24ef4c37234cd5906ded28e8e665f504c6446d2c4c01b98e048d257` | 614 / 53,235 |
| 协调者裁决 | `round-r84-rev13-ruling.md` | 见 §0.4 的逐字引用（69 行） | 70 / 5,657 |

> 本 v2 的任务定义：**逐条闭合 5 条 BLOCKER（以核验报告 B-1…B-5 为准），并严格按 R13-1…R13-6 收敛，
> 不得引入任何新的判决语义放宽。** 凡与裁决不一致处一律只升级、不擅自改裁决（附录 D）。

---

## §0 摘要

### 0.1 一句话

v2 把 v1 的**两处判定语义放宽全部删除**（`NP-FRAME`、soak 的 K13-3/K13-4），把 `frame` 与 soak 归因降为
**记录项**，并用四处结构修复（期望 span 表、`m` 的有效视图、E13-4 的空 blob 过滤、G5.7 的跨产物锚）
闭合 B-1…B-5。v2 **不新增任何 `NP-*` 原因码、不改任何阈值/估计量/bootstrap 参数、不改 `legs_order`/腿数/
端口**，`criteria.json` 前 424,455 B 与第 2422–2461 行保持逐字节不变。

### 0.2 五条 BLOCKER 的闭合摘要

| BLOCKER | v1 的缺陷 | v2 的闭合手段 | 新条款 | 负例（v1 红 / v2 绿） |
|---|---|---|---|---|
| **B-1** | `NP-FRAME` 必须写进 A1 冻结前缀里的 `reason_priority` / `gate_reason_closure` / 门对象，与「前缀零字节」矛盾；`aggregate.py` 的第二套实现会 `ValueError` 或级联 7 门 NP | **删除 `NP-FRAME`**（R13-1）：`frame` 改为 **checker 自算的诊断块**（只进 `checker.json.frame`），不经 producer 声明、不进 reason 词表、不参与任何门控；**同时删除出框重测**（重测只为产出 NP-FRAME 而存在，保留它会改变样本集合） | §3.4 S13-3′；§2.1 | T-B1：出框轮里的**真实 FAIL 仍被判 FAIL** 且 `checker.json.frame.b1[0].frame=="OUT"`；v1 判 `NOT_PROVEN(NP-FRAME)` ⇒ 红 |
| **B-2** | B13-5 期望 span 表缺 X1L/X1S（20/84 腿必红）；H1 条目按 `duration × step` 写，而 cursor 实测 0 个 duration（`check.py:3425-3432`，rev10 已修正） | 期望表改为**逐 (scenario, protocol) 复制 `payload_probe` 实际打的请求形状**，八项覆盖 84 腿；cursor 期望 `duration=0, baton=1`；并登记**第 5 条判据冲突** | §2.2；§3.1 B13-5′ | T-B2a：rev12 的 84 腿形状语料喂新表 ⇒ 84/84 `span_ok=true`；v1 表对 20 腿未定义 ⇒ 红。T-B2b：`step_count=2` 的 H1 样本 ⇒ v2 仍期望 `baton`-only；v1 期望 2 个 duration ⇒ 红 |
| **B-3** | `m 60→480` 连带改前缀里的 `b1_pacing.schedule.blocks`（3→24），且 v1 的 override 面漏了 3 个消费者与 `blocks` 本身 | **前缀兼容实现**：`blocks` 不独立声明，改为**派生量** `effective_samples // block_samples`；`effective_sizes.json` 只允许一个键 `b1_samples_per_leg`（严格上调）；6 个 checker 消费点 + 3 个 producer 消费点全部改读有效视图；新增 **literal-consumer 审计** 与冻结期 S15 | §2.3；§3.4 S13-1′；§7.3 | T-B3a：480 样本 / 23 停顿的腿在 v2 通过（v1：`480 != 60` 且 `pacing.blocks 24 != 3` ⇒ 红）。T-B3b：60 样本 / 2 停顿的腿在 v2 **必红**（不得回退） |
| **B-4** | E13-4 断言 `set(路径触达) == set(腿提交)`，而 `S9` 要求 LEDGER 在冻结前就存在 ⇒ 必然有一个**创建 0 字节 LEDGER 的非腿提交**（rev12 实测 85 vs 84） | E13-4′：先按 **blob 是否为空**过滤路径触达集合，再要求**集合相等**（不是包含）；空 blob 提交 ≤ 1 条、必须是冻结提交的祖先、必须早于第一条腿、其消息不得匹配 `rule_8`；全部打印 | §2.4；§3.2 E13-4′ | T-B4a：对 rev12 的真实 84 腿历史跑 E13-4′ ⇒ 一致（`04ccf49c` 被点名，0 字节）；v1 ⇒ 85≠84 红。T-B4b：删掉一条腿的 LEDGER 触达 ⇒ v2 红。T-B4c：一条非腿提交写入 **非空** LEDGER 行 ⇒ v2 红 |
| **B-5** | 新门无法把「8 字节长度前缀」转红（定长响应下 3 个采样 sha 仍相同）；B13-3 要求「同一响应字节」上的三方计数，但 probe 不存 body | probe 改为调 `harness.issue28.hrana.mask_response` 并记录**七个必备字段**；新增**跨产物锚**（probe 的 `masked_sha256`/`masked_bytes`/`span_keys`/`span_count` 必须等于同锚键 `raw.jsonl` 的唯一参考值）；B13-3′ 的可判定形式 = Gate 0 在**同一份落盘 body** 上做 `hrana` / `check.py` / `second_impl.py` 三方对拍 | §2.5；§3.1 B13-1′…B13-7′ | T-B5a：掩码正确但加 8 字节前缀 ⇒ v2 红（`48 != 40` 且 sha 不同），v1 绿。T-B5b：用 rev12 记录的 probe 样本回放 ⇒ v2 恰好把 **20 腿**判红（12 protobuf + 8 W1），其余 64 腿绿；v1 全绿 |

### 0.3 三条硬边界（v2 的自证，已独立复算）

```text
A1  criteria.json 前 424,455 B（0 基 [0,424455)） sha256 = cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e
    7,263 个 LF；末行 "  }"；0 基下标 424,455 的字节是分隔符 ","
A2  criteria.json 第 2422–2461 行（40 行，含各行行尾 LF） sha256 = 9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff
    规范形式 "\n".join(40 行) + "\n"，实测 1,246 B（v1 与核验报告写的 1,240 B 是**计数笔误**，见 §1.1）
    不带尾 LF 会得 6d295a836f87fa9df9132cfd7e0f7eee87d46bfce151fa77f22898adafb5978f —— 错
A3  legs/plan.txt sha256 = d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1
    86 行 = 2 注释 + 84 腿；端口 25000–25083
```

A2 的全部字节落在 A1 之内，**A1 ⇒ A2**；A2 保留为独立第二判据（防「把 40 行搬到别处」）。

### 0.4 裁决落实索引（R13-1…R13-6 逐条 → 本文位置）

裁决逐字引用（`round-r84-rev13-ruling.md` §2，本文按原文执行，不重述理由）：

| 裁决 | 原文要点（逐字摘） | v2 落实位置 |
|---|---|---|
| **R13-1** | 「采用设计 §6.2 行 1521–1524 的降级版：`frame` 只记录，并在报告首页打印 `frame=IN/OUT`，**不产生 `NP-FRAME`**、不参与任何门控。」「保留部分（全部作为**记录项**，不产生判决后果）：`frame` 计算；`[32,59]` 双侧外扩带；仅在控制臂计算；`narrower_band_is_forbidden`；出框轮次的比值原样打印。」 | §2.1；§3.4 S13-2′/S13-3′；§4 行 R13-1；§5 第 1–3 行；§7.3 S15；附录 A.4′ |
| **R13-2** | 「K13-4（soak 重测并池化，4→8 腿/臂）：不批准 … 改判决所用的样本集合」 | §3.5（K13-4 删除记录）；§4 行 R13-2；§5 第 4 行 |
| **R13-3** | 「K13-3（C 臂单独越界 ⇒ `NP-INSTRUMENT`）：不批准 … 保留部分（**报告项**）：每轮逐腿 E1/E2/E3、`leave_one_out`、`single_leg_driver`/`driver_leg`；soak 判决仍按冻结的 E1/E2/E3 + 0.90 门槛 + 两臂规则输出 PASS/FAIL；报告必须并列打印 `GATE` 与 `ATTRIBUTION` 两行」 | §3.5（K13-2′ / K13-5′）；§3.6 P13-5′；§4 行 R13-3；§5 第 5–7 行 |
| **R13-4** | 「接受为仪器层条款，附三项约束：1. 认定必须来自 `launch.json` / `launcher-stop.json` 的**落盘字段**，不得依赖文件 mtime（核验项 I-9）；若这两个产物不含可跨克隆复核的时间字段，则 PMI 必须改用其它已落盘字段，或该条款作废。2. 五项合取认定、每槽位 ≤1 次、每轮 ≤5 次；超出记 `NP-INSTRUMENT`。3. 必须写入 `H-decisions.md` 并在报告中披露。」 | §3.3 I13-1′…I13-6′；§1.3(e) 落盘字段实测；§8 F-4；§9 步 1 |
| **R13-5** | 「B1 每腿样本 `m 60→480`：作为收紧允许，但不得改动冻结锚 … 前 424,455 B 的 sha256 必须仍为 `cf1eb46a…`；第 2422–2461 行的 sha256 必须保持不变。」 | §2.3；§3.4 S13-1′；§7.2；§6 |
| **R13-6** | 「A.1（G5.7 掩码）、A.2（G6.17 纪元联合键）、A.6（报告模板 + facts）为纯仪器修复，接受。A.4 的「运行点入框判定」按 R13-1 降为记录项。A.5 的 E1/E2/E3 定义、窗口、0.90 门槛、两臂规则一律不变。冻结前必须把本裁决逐字写入 `H-decisions.md` 或设计 §8.0，并在设计 §0.4 引用。」 | §3.1 / §3.2 / §3.6；§3.4 S13-3′；§3.5 K13-1′；**本节即「在设计 §0.4 引用」**；逐字落盘的要求在 §8.0 与 §9.1 步 1 |

**「裁决逐字件」的要求（冻结前置）**：rev13 包里必须有一个**独立文件** `H-decisions.md`，其第一节标题为
`## R13（逐字，来自 round-r84-rev13-ruling.md）`，正文为裁决 §2 的 R13-1…R13-6 六段**逐字拷贝**
（含「不批准」「不产生 `NP-FRAME`」「保留部分」这些词），不得改写、不得摘要。冻结时该文件的 sha256 进
`freeze.txt` 的机器块（`h_decisions_sha256=`）。若裁决文件后续有任何修订，**rev13 必须在第一条腿之前重新冻结**。

### 0.5 「零新增放宽」声明（本设计的核心自证）

v2 相对 rev12 的**全部**判决语义改动只有一处，且由裁决直接授权：

| # | 改动 | 方向 | 授权 |
|---|---|---|---|
| 1 | B1 每腿计时样本有效值 60→480 | **双向**：对 `δ≥1.20` 是收紧（power 0.747→0.970）；对 `δ≤1.10` 是**放宽**（零效应 PASS 0.286→0.977，即**合入通道从「几乎不可通行」变为可通行**） | R13-5（裁决用「收紧」表述；其双向性质由 §6.3 与本文件附录 D-1 显式披露） |

除此之外：**没有任何**新增 `NP-*`、没有任何标签归属改动、没有任何样本集合改动、没有任何阈值/估计量/
bootstrap 参数/腿数/腿序/端口改动。§5 给出逐处自审表。

---

## §1 输入与只读复算

### 1.1 冻结身份（本设计独立复算）

| 件 | sha256 | 行 / 字节 |
|---|---|---|
| `rev12/criteria.json` | `f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff` | 7,357 / 432,839 |
| ↳ 前缀 `[0,424455)` | `cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e` | 7,263 个 LF / 424,455 |
| ↳ 40 条阈值行 2422–2461（含尾 LF） | `9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff` | 40 / **1,246** |
| `rev12/thresholds.json` = `checks/thresholds.json` | `bf17e9a532b780fc58fd63fb8596c5b2e47cf7b7730bd827dc29c5856df7655e` | 726 / 26,162 |
| `checks/check.py` | `ed2c1aeb1cb3b0f21ec038a6ac121839f4c9d9cc3cd46aec8ba626e7c609c8fa` | 9,021 / 470,060 |
| `checks/second_impl.py` | `591ff6443cf2fb839ba377efd410f3f6fd03da8d418558840410ec7c5d74e76f` | 482 / 17,846 |
| `legs/plan.txt` | `d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1` | 86 / 3,663 |
| `MANIFEST.sha256` | `4ef252559b326fce6474b9901dcfaac8a9976d786b72786a8872fe5c9da72dc8` | 81 行文件 / **73 数据行** |
| freeze | `freeze_commit=068b66e20100697aa5250fac876071bed7241121`、`frozen_at_utc=2026-11-09T16:57:00Z`、`freeze_tag_object=absent` | — |
| `legs/scripts/harness/issue28/hrana.py` | `38a87200f1cbf4bd7732696a70f8c0ceff75516fa0cf703f247f6677c4f4cc2d` | 1,141 / 43,755 |
| `legs/scripts/harness/issue28/runner.py` | `20ae53c53e3c2ec599ae0e7e4fb22438c7284e6996b40091c08cd97ad080c5dc` | 891 / 41,741 |

**两处计数更正（不影响任何哈希）**

1. **A2 的字节数是 1,246，不是 1,240**（v1 §1.1/§4.1 与核验报告 §4.1 都写 1,240）。复算：
   `sha256("\n".join(lines[2421:2461])+"\n")` = `9411e6e1…`（与冻结 pin 一致）且 `len == 1246`。
   ⇒ rev13 **只能**把 A2 的 sha256 作为 pin，**不得**复制 1,240 这个字节数（见 §7.3）。
2. `MANIFEST.sha256` 是 **81 行文件 / 73 数据行**（8 行注释 + 73 条 `sha256  path`）。凡写「73 行」都指数据行。

### 1.2 rev12 判决（只读引用，不重判）

```text
concurrency_x1=PASS  non_inferiority_h1=PASS  non_inferiority_latency=FAIL
retention=PASS       soak=FAIL               write_w1=PASS
VERDICT: FAIL   MERGE_ALLOWED: false   CAMPAIGN_EVIDENCE: VALID   EPOCH_DECISION: close-with-FAIL
FIX_REQUIRES_REFREEZE: yes（G5.7 producer；G6.17 checker）
```

四项 FAIL = 2 个真实性能门（`non_inferiority_latency`=B1、`soak`）+ 2 个仪器门（G5.7、G6.17）。
本设计与该结论无关，也不依赖它。

### 1.3 本轮新增的独立复算（全部只读，命令见附录 C）

**(a) `payload_probe` 的实际形状与「probe × raw」锚（B-5 的事实基础）**

84 条腿全部带 `payload_probe`，每腿 3 个采样，`comparisons` 全为 3。逐 (scenario, protocol) 汇总：

| key | 腿数 | probe `mask.excluded` | `consistent` | probe 采样里 `masked_sha256` 的**去重个数** | 与 `raw.jsonl.response_masked_sha256` 是否相交 |
|---|---:|---|---|---:|---|
| B1.batch-20\|json-pipeline | 16 | 3 键 | true | 1 | **是** |
| F1.select-1\|json-pipeline | 12 | 3 键 | true | 1 | **是** |
| F1.select-1\|protobuf-pipeline | 12 | **`[]`** | **false** | **3** | **否** |
| H1.content-20mb\|json-cursor | 8 | 3 键 | true | 1 | **是** |
| L1.list-20\|json-pipeline | 8 | 3 键 | true | 1 | **是** |
| W1.insert\|json-pipeline | 8 | 3 键 | true | 1 | **否** |
| X1L.ladder\|json-pipeline | 4 | 3 键 | true | 1 | **是** |
| X1S.c8-sustained\|json-pipeline | 16 | 3 键 | true | 1 | 无 raw timed 行（probe 的 sha **等于** F1-json 的 raw 参考值） |

⇒ **12 条 protobuf 腿 + 8 条 W1 腿 = 20/84 腿的 probe 掩码字节与 harness 的掩码字节不同**，
其中 W1 的原因是 producer 的正则 `MASK_ROWID = rb'"last_insert_rowid":[-0-9]+'`（`legrun.py:101`）
不匹配平台实际发射的**带引号**数字（`hrana.py:999-1001` 明确说明这一点），所以 8 条 W1 腿的
`consistent=true` 只是「rowid 恰好恒为 1」的巧合。这正是「无跨产物锚 ⇒ 缺陷可长期存活」的实证。

**(b) 每 key 的 `raw.jsonl` 唯一参考值（跨全部 timed 行）**

| key | `response_masked_bytes` | `response_mask_span_count` | `response_mask_span_keys`（多重集） | `response_execute_entries` / `request_entries` |
|---|---:|---:|---|---|
| B1.batch-20\|json-pipeline | 4,789 | 20 | 20 × `query_duration_ms` | 20 / 21 |
| F1.select-1\|json-pipeline | 305 | 1 | 1 × `query_duration_ms` | 1 / 2 |
| F1.select-1\|protobuf-pipeline | 40 | 1 | 1 × `field-8-fixed64` | 1 / 2 |
| H1.content-20mb\|json-cursor | 20,608,501 | 1 | 1 × `baton`（**0 个 duration**） | — / —（`response_step_count=1`、`rows=8625`） |
| L1.list-20\|json-pipeline | 15,620 | 1 | 1 × `query_duration_ms` | 1 / 2 |
| W1.insert\|json-pipeline | 242 | 2 | `last_insert_rowid` + `query_duration_ms` | 1 / 2 |
| X1L.ladder\|json-pipeline | 305 | 1 | 1 × `query_duration_ms` | 1 / 2 |
| X1S.c8-sustained\|json-pipeline | —（无 timed raw 行） | — | probe = 单条 `SELECT 1` pipeline，sha 等于 F1-json | — |

每 key 的三元组在**全部 timed 行上单值**（无一例外）。这是 B-5 锚可判定的前提。

**(c) probe 的原始字节长度 vs masked 长度**：B1 4,921–5,064 → 4,789；F1-json 309–324 → 305；
H1 20,608,525 → 20,608,501；W1 251–261 → 242。⇒ **masked 长度与 raw 长度不同**，8 字节前缀
必然使 `masked_bytes` 与 raw 的 242/305/40/4,789/… 差 8，**与响应长度是否逐样本恒定无关**。

**(d) E13-4 的真实历史（B-4 的事实基础）**

```text
git log --first-parent --reverse --format=%h -- <rev12 LEDGER 完整相对路径>  → 85 条
其中 1 条非腿提交：04ccf49c  feat(rev12)：落地 r84 rev12 内容包 …
       git cat-file -s 04ccf49c:<path> = 0 字节
其余 84 条全部以 "r84-leg:" 开头（第一条 9f3576a7 的 blob = 361 B）
```

**(e) PMI 可用的落盘字段（R13-4 约束 1 的事实基础）**

| 产物 | 是否含墙钟时间字段 | 实测 |
|---|---|---|
| `launch.json` | **否** | 键：`backend / storage_identity / listen / tls / authority / workers / completion_journal / …`，无任何时间 |
| `launcher-stop.json` | **否** | `payload` 键：`deadline_ms`（单调时钟）/ `generation` / `outcome` / `reason` / `stages` / `unresolved_operations` / `version` |
| `launcher-terminal.json` | **否** | `generation / launch_sha256 / platform_sha256 / proof_sha256 / state_sha256 / state_floor_sha256 / version` |
| `launcher-startup-attempt.json` | **是** | `payload.created_at = 2026-11-09T17:59:42.410941+00:00` |
| `audit/events.json` | **是** | 每条记录 `event.timestamp_ms`；首条 `1794247182604` = `2026-11-09T17:59:42.604Z`；共 379 条（`query` 368 + `open` 1 + bootstrap 10） |
| `INTERRUPTION-leg53.json` | 手写 | `started_utc=2026-11-09T17:59:00Z`（**比落盘值早 42 s**）、`interrupted_utc=2026-11-10T02:01:00+08:00` |

⇒ 裁决 R13-4(1) 的「若这两个产物不含可跨克隆复核的时间字段，则 PMI 必须改用其它已落盘字段」**被触发**：
`launch.json` 与 `launcher-stop.json` 都没有墙钟。v2 依此改用
`launcher-startup-attempt.json:created_at` + `audit/events.json:*:timestamp_ms`（两者都落盘、都被内容哈希
覆盖、都可跨克隆复核），并**删除** `interrupted_utc` 的等值断言（无落盘对照物）——见 §3.3 P5′ 与 §8 F-4。

**(f) soak 的 per-leg E1 与腿间离散（披露数值的独立确认）**

用 `soak/raw.jsonl`（每腿 8 客户端 × 400 timed，按 `(block, offset)` 排序取首 80 / 尾 80 的平均时延比）
自算 16 条 X1S 腿的 E1：

```text
C: 0.7477 1.2354 0.9890 1.0670 0.5383 0.9313 1.1068 1.2841
F: 0.8731 1.0922 1.4857 1.0623 1.2081 0.9049 0.9028 1.3793
n=16  mean 1.0505  sd 0.2398（v1/核验报告用各自的聚合口径得 0.2322；量级一致）
```

⇒ 「per-leg E1 的 sd ≈0.23、腿内客户端抽样 SE ≈0.0135 ⇒ 99.7% 方差是腿间真实异质」这一结论**成立**，
因此 soak 加样本/腿确实无效（§6.4）。

**(g) 8 条 H1 腿的 cursor span 形状**：160/160 timed 样本 `response_step_count=1`、
`response_mask_span_count=1`、`span_keys=('baton',)`、`rows=8625`。与 `check.py:3425-3432` 的 rev10 修正一致。

### 1.4 需要逐字引用的判据原文（作为修订锚，均在 A1 前缀内，rev13 不改）

- `performance.sample_size_invariance_rev9.b1_60_floor`：「revision_4.numeric_authority.sample_sizes 的
  『**只允许上调**』继续有效；rev9 的 60 不得下降」⇒ **m 上调是冻结文本本身授权的**（§2.3 的依据）。
- `performance.b1_pacing.schedule`：`blocks=3 / block_samples=20 / block_pause_seconds=2.0 / warmup_samples=1`；
  `bucket_math.admissions_per_block=441 < 500`；`must_not`：「运行时调整块大小或停顿（该值在冻结前定死）」
  ⇒ **块大小 20 与停顿 2.0 不动**；`blocks` 是 `样本数 / block_samples` 的**派生量**。
- `performance.b1_pacing.semantics_unchanged`：「每臂每轮 4 腿 x 60 timed …」（描述 rev9 的取值）；
  `wall_clock`：「16 条 B1 腿合计 +64 s」——**两句在 m=480 下过期**，必须在 `revision_11` 里显式声明
  「只描述 rev9 的取值，不是上限」（§2.3 的披露项，§8 F-3）。
- `performance.byte_invariant.gate_rule[1]`：「`payload_probe.byte_identity.consistent` 必须为 true 且
  `comparisons >= 2`；false ⇒ FAIL；null 或 comparisons < 2 ⇒ NOT_PROVEN(NP-BYTE)」。
- `performance.byte_invariant.span_accounting.check`：「`span_count == len(span_keys)`；`span_keys` 只能取闭集；
  **duration 的 span 数必须等于 execute 数（cursor 为 step 数）**」——与 `check.py` rev10 的 cursor 修正冲突
  （**第 5 条判据冲突**，§2.2 与 §8 F-5）。
- `performance.byte_invariant.span_accounting.rule` / `independent_scan`：「`response_mask_span_count` 必须等于
  独立的第二遍结构扫描在同一响应字节里找到的次数」「第二遍扫描不得复用掩码器的中间状态（见
  `checks/second_impl.py` 与 `checks/check.py` 的独立实现）」。
- `performance.statistics_v84.reason_priority`（8 个 id）/ `gate_reason_closure`（4 门）/
  `reason_reduction`（`min(原因集合, key=priority.index)`）——**rev13 零改动**（§2.1）。
- `performance.rerun_layout.budget`：`max_reruns_per_slot=2`、`max_attempts_per_slot=3`；
  `commit_prefix = r84-leg: / r84-void: / r84-campaign:`。
- `performance.preregistration_v84.rule_8_commit_message`：
  `^r84-leg: … criteria_sha16=(?P<c>[0-9a-f]{16}) freeze=(?P<f>[0-9a-f]{40})$`（联合键**不需要改语法**）。
- `performance.void_conditions`（9）+ `void_conditions_v84`（V11/V12）= **11 条闭集**，PMI 不在其中。

---

## §2 五条 BLOCKER 的闭合（以核验报告 B-1…B-5 为准）

> 每条格式：**根因** → **v2 条款原文**（可直接落入 `criteria.json` / `check.py` / 脚本）→
> **为什么不会重犯** → **负例（v1 红 / v2 绿）** → **落地清单（含 rev12 行号）**。

### 2.1 B-1：`NP-FRAME` 无法在 A1 约束下注册 ⇒ **v2 由删除闭合**

#### 2.1.1 根因

v1 要求把 `NP-FRAME` 加进 `statistics_v84.reason_priority` 的「最小元序列」、`gate_reason_closure` 与门对象的
`not_proven_reasons`。这三个字段**全部位于 A1 冻结前缀**（本设计复算的字节偏移：
`"reason_priority"` 141,454、`"gate_reason_closure"` 141,857、`"not_proven_reasons"` ×5
（104,687 / 109,129 / 115,002 / 118,803 / 140,333）、`"statistics_v84"` 137,562 —— 全部 < 424,455；
核验报告给的是另一组偏移（111,645 / 111,968 / …），差异来自检索 token 不同，**结论相同：都在前缀内**）。
而冻结 checker 对该词表有三条硬约束（任一条都足以让新门不可用）：

```python
check.py:2791-2794   ok_closure = (derived == closure and 各门 not_proven_reasons == closure[g] and closure ⊆ NP_IDS)
                     if ok_closure and priority == list(NP_IDS):  → G4.3 PASS   否则 G4.3 FAIL（G4 FAIL ⇒ CheckerError，无标签）
check.py:2788        derived = {g: [x for x in priority if x in set(v)] for g, v in closure.items()}
check.py:5746-5756   for gate, closure in …gate_reason_closure…: outside = [r for r in g["reasons"] if r not in closure]
                     if outside: raise CheckerError(...)          → 整个 campaign 拿不到标签
aggregate.py:506     reduce_reasons(...) = sorted(set(reasons), key=priority.index)[0]   → 新 reason 会 ValueError
aggregate.py:1134    _np_gate() 兜底把全部 7 门置 NOT_PROVEN                                     → 级联
```

#### 2.1.2 v2 条款原文（`revision_11.frame_record_v13`）

> **F13-1（`frame` 是记录项，不是判据）**：`frame`（B1 控制臂运行点是否落在预登记带内）**只记录**，
> **不产生任何 `NOT_PROVEN` 原因、不改变任何门的标签、不参与任何门控**。rev13 **不得**新增任何
> `NP-*` 原因码；`statistics_v84.reason_priority`、`gate_reason_closure`、各门 `not_proven_reasons`
> 的**成员集与顺序逐字不变**（8 个 id）。
>
> **F13-2（`frame` 由 checker 自算，不经 producer 声明）**：`check.py` 从**既有产物**计算：
> `frame.journal_syncs_per_leg` = `metrics.json` 的
> `after.platform.state_operation_cost.operation_journal_syncs_total` − `before.…`（同理 appends / coalesced），
> `audit_fsync_per_leg` / `head_checkpoint_attempts_per_leg` 取 `platform.audit.*` 的差；
> `block_profile` 由 `raw.jsonl` 的 `sample_index` 每 20 个样本一块、`slow = duration_ms > 4.0` 直算。
> **producer 不新增任何字段**，因此不存在「声明错 ⇒ 判据错」的通道。
>
> **F13-3（带与参考值只做记录与冻结期校验）**：参考值 = rev12 的 8 条 C 臂 B1 腿的
> `journal_syncs_per_leg` = `{48,36,52,44,44,51,53,40}`（min 36 / max 53，`appends` 16/16 恒 128）；
> 入框带 = `[floor(0.90×min), ceil(1.10×max)] = [32,59]`；**只在控制臂（C）上判定**，F 臂只打印。
> `checks/frame_spec.json` 必须逐字记录这 8 个值与派生式；**带比派生区间更窄 ⇒ 冻结期自检 S15 FAIL**
> （**不是** G4 项——G4 FAIL 会让 campaign 拿不到标签，属判决后果，违反 R13-1 的「不产生判决后果」）。
>
> **F13-4（`frame=OUT` 的轮次照常判决，且比值必须打印）**：`frame=OUT` **不改变**该轮的判决流程：
> `b1_round_verdict` 照常输出 FAIL/PASS/NOT_PROVEN；报告首页必须打印
> `frame=OUT`、出带腿的 `journal_syncs`、以及该轮 `tm10/p50/p75/tail` 比值与 CI（原样，不得隐藏）。
> **出框不触发重测**：rev13 **不得**因 `frame=OUT` 消耗任何 rerun/void 预算或重测任何槽位
> （R13-1 的保留清单不含重测；保留它只会把「换宿主窗口重摇一次」制度化）。
>
> **F13-5（禁止把 `frame` 读成结论）**：报告与任何下游文档**不得**出现
> 「frame=OUT 所以未测出 / 不可判 / 需重测」这类句式（P13-4 的禁写句式的扩展）。

#### 2.1.3 为什么不会重犯

1. **没有新词**：`NP_IDS`（`check.py:122`，8 个）与 criteria 的 `reason_priority` 完全一致，G4.3 的
   `priority == list(NP_IDS)` 恒成立；`derived == closure` 恒成立；门对象与 closure 逐项相等——
   三处**零改动**。
2. **没有第二实现漂移**：`aggregate.py:506/1134` 的副本不需要新 reason，因此 `rule_6`（两份实现标签一致）
   自动保持；`_np_gate()` 的级联不会被触发（B-1 报告的第 4 点）。
3. **没有 producer 通道**：`frame` 不进 `meta.json`，因此 `check.py:5746-5756` 的
   「reasons 必须落在 gate 的 closure 内」不可能被 `frame` 触发。
4. **可机检的「不新增 reason」测试**（`--self-test`，T-B1b）：
   `set(NP_IDS) == set(criteria.performance.statistics_v84.reason_priority)` 且 `len == 8`；
   且对 `criteria.json` 的 rev12→rev13 diff **全文**断言：新增字节里**不含**任何 `"NP-` 词元
   （正则 `NP-[A-Z]+(?:-[A-Z]+)*` 的匹配集合与 rev12 **相等**）。

#### 2.1.4 负例（v1 红 / v2 绿）

| 测试 | 构造 | v1 期望 | v2 期望 |
|---|---|---|---|
| **T-B1a** | fixture：某轮 C 臂 4 腿 `journal_syncs = [28,30,31,29]`（出带低侧），同轮 F 臂 `tm10` 比 = 1.24（真实 FAIL） | `b1_round` 返回 `{NP-FRAME}` ⇒ 标签 `NOT_PROVEN(NP-FRAME)`；且 `reduce_reasons` 抛 `ValueError` / `gate_mapping` 拿不到标签 ⇒ **测试红** | 标签 **`FAIL`**（真实 FAIL 存活），`checker.json.frame.b1[0] = {"frame":"OUT","band":[32,59],"control_syncs":[28,30,31,29],"ratios":{…}}` ⇒ **绿** |
| **T-B1b** | 对 rev13 的 `criteria.json` 断言「无新增 `NP-*`」 | 需要新增 `NP-FRAME` ⇒ 断言红 | 无新增 ⇒ 绿 |
| **T-B1c** | fixture：出带 + 该轮本应 PASS（tm10 比 0.98、CI 上界 1.05） | `NP-FRAME`（**永不 PASS**，v1 自称） | `PASS` + `frame=OUT` 记录（F13-4：出框不改变判决） |

> T-B1c 是 v2 **唯一**相对 v1 在「PASS 方向」的变化：v1 的 OUT ⇒ 永不 PASS。它由 R13-1 直接要求
> （「不产生 `NP-FRAME`、不参与任何门控」），并在 §5 第 3 行登记。它**不是放宽**：
> 出框是**记录**，判决仍按冻结规则；且 v1 的「永不 PASS」本身是**未获批的语义变更**。

#### 2.1.5 落地清单

| 文件 | 动作 |
|---|---|
| `criteria.json` | **零改动**（前缀、`revision_10`、40 行阈值、`reason_priority`、`gate_reason_closure`、门对象全部不动）；仅在新增的 `revision_11.frame_record_v13` 里声明 F13-1…F13-5（不得在本块里引用 `NP-FRAME` 这个词元，以免误触发 §2.1.3 的 diff 断言） |
| `checks/check.py` | 删除 v1 草案的 `b1_round` 包装层与 `NP_FRAME` 常量（**rev12 里本来就没有**，属「不要新增」）；新增只读函数 `frame_block(src, legs)` 并把结果写入 `checker.json["frame"]`；`--self-test` 增 T-B1a/b/c |
| `legs/scripts/aggregate.py` | **零改动**（不新增 reason、不新增 gate 映射） |
| `checks/frame_spec.json` | 新建（8 个参考值 + 派生式 + `scope=control_arm_only` + `narrower_band_is_forbidden=true`） |
| `scripts/selfcheck.py` | 新增 S15：`frame_spec.band` ⊇ 派生区间，`scope=="control_arm_only"`，`reference` 与 8 个值一致 |

---

### 2.2 B-2：期望 span 表必须覆盖 84 腿，且 H1 不能按 duration 写

#### 2.2.1 根因

1. `payload_probe` 存在于**全部 84 腿**（实测），含 `X1L.ladder`（4 腿）与 `X1S.c8-sustained`（16 腿）。
   v1 的 B13-5 表只列了 F1（两协议）/B1/W1/H1，「F1/L1」一行含糊，**X1L/X1S 完全缺项** ⇒ 这 20 腿的
   `expected_spans` 未定义 ⇒ `span_ok=false` ⇒ G5.12 FAIL ⇒ G5 组 FAIL ⇒ campaign FAIL（结构性必红）。
2. v1 的 H1 条目写「`query_duration_ms × step 数`」。实测：8 条 H1 腿 × 20 timed 样本 **全部 0 个 duration**、
   **1 个 `baton`**、`step_count=1`。v1 的表达式在 `step_count=1` 时**数值上巧合等于 1**（而实际 span 也是 1），
   所以只比计数会「通过」；一旦出现多 step（`step_count=2`）期望变 2、实测仍 1 ⇒ 误判 FAIL。
   冻结 checker 早在 rev10 就把这条前提改掉了（`check.py:3425-3432` 的注释原文：
   「Cursor frames carry no `query_duration_ms` … the duration expectation for a cursor is "none",
   and the step integrity is carried by three independent assertions instead」）。
3. 连带暴露**第 5 条判据冲突**：`span_accounting.occurrence_rule.query_duration_ms.cursor`＝「每个 step 1 个」，
   与 `span_accounting.check` 的「cursor 为 step 数」同属 A1 前缀，而实现与实测都是 0。v1 §6.4 只登记了 4 条冲突。

#### 2.2.2 v2 条款原文（`revision_11.byte_probe_v13.expected_spans`，替换 B13-5）

> **B13-5′（按 (scenario, protocol) 预登记期望 span；八项覆盖全部 84 腿）**：每一条腿的
> `payload_probe.samples[*]` 必须满足 `span_count == Σ(expected)` 且 `multiset(span_keys) == multiset(expand(expected))`；
> 期望值**只能**取自下表（该表的每一行都可从 rev12 证据复算，来源列给出处）：

| # | key | 期望 `span_keys`（多重集） | `span_count` | `request_entries` / `response_execute_entries` | 来源（rev12 实测） |
|---:|---|---|---:|---|---|
| 1 | `B1.batch-20\|json-pipeline` | 20 × `query_duration_ms` | 20 | 21 / 20 | 960 timed 行，单值 |
| 2 | `F1.select-1\|json-pipeline` | 1 × `query_duration_ms` | 1 | 2 / 1 | 1,500 行，`masked_bytes=305` |
| 3 | `F1.select-1\|protobuf-pipeline` | 1 × `field-8-fixed64` | 1 | 2 / 1 | 1,500 行，`masked_bytes=40` |
| 4 | `H1.content-20mb\|json-cursor` | 1 × `baton`（**0 × duration**） | 1 | — / —（`step_count=1`、`rows=8625`） | 160 行，`masked_bytes=20,608,501` |
| 5 | `L1.list-20\|json-pipeline` | 1 × `query_duration_ms` | 1 | 2 / 1 | 1,000 行，`masked_bytes=15,620` |
| 6 | `W1.insert\|json-pipeline` | 1 × `query_duration_ms` + 1 × `last_insert_rowid` | 2 | 2 / 1 | 160 行，`masked_bytes=242` |
| 7 | `X1L.ladder\|json-pipeline` | 1 × `query_duration_ms` | 1 | 2 / 1 | probe 打的是单条 `SELECT 1`（`HARNESS_ALIAS`），sha 与 F1-json 相同 |
| 8 | `X1S.c8-sustained\|json-pipeline` | 1 × `query_duration_ms` | 1 | 2 / 1 | probe 打的是 `SOAK.c8` 的单条 `SELECT 1`；该 key 无 timed raw 行 ⇒ 锚到 #2 的参考值 |

> **B13-5′.a**：cursor（`json-cursor`）的期望 `duration = 0`。理由与处置见**冲突 5**：
> 平台不为 cursor 帧发 per-step duration（`hrana_http.go:1022`、`hrana_protobuf.go:761` 只对 pipeline
> execute 发；cursor 帧写出器只写 `cols/rows/affected_row_count/last_insert_rowid`），step 完整性改由
> `response_step_count`（结构帧扫描）+ `request_steps` + `rows` 三条断言承担（`check.py:3432-3446`）。
> **该处置是与 `span_accounting.occurrence_rule…cursor` 的显式冲突，必须在
> `revision_11.conflicts[4]`、`deviations.md` 与报告首页三处登记**（§8 F-5 升级项）。
>
> **B13-5′.b**：probe 的请求形状必须与同 key 的测量请求形状一致；`probe_spec.json` 必须逐 key 记录
> `codec / anchor_key / expected_spans / request_entries / request_bytes`（后两项用于 Gate 0 的形状核对）。
> 任何形状变化（例如未来给 SOAK.c8 的 probe 换 SQL）必须在**冻结前**重算并重新预登记；
> **运行中不得改期望表**。

#### 2.2.3 为什么不会重犯

1. **完整性可机检**：`probe_spec.json` 的 key 集合必须**等于** `plan.txt` 出现的 (scenario, protocol) 集合
   （8 个）；`check.py` 在 `--self-test` 里断言 `set(probe_spec) == set(keys(plan))` 且
   `sum(|legs(key)|) == 84`。缺一个 key 直接是**冻结期**失败，而不是 campaign 期的 20 腿红。
2. **H1 不再由 `step_count` 派生**：期望是常量 `{baton:1}`；`step_count` 只用于结构断言，二者分离后
   「多 step」只会改变结构断言（`steps != request_steps` ⇒ FAIL），不会改变 span 期望。
3. **与既有闭集一致**：`MASK_SPEC_JSON_KEYS = ("query_duration_ms","last_insert_rowid","baton")`
   （`check.py:2903`）、`MASK_SPEC_PROTO_FIELDS = (4, 8)`（`:2904`）——八项全部落在闭集内。
4. **冲突登记**：第 5 条冲突写进 `revision_11.conflicts`（4 条既有 + 1 条新增 = 5 条），
   且报告首页打印；否则「H1 期望 0 duration」会被误读成事后放宽。

#### 2.2.4 负例（v1 红 / v2 绿）

| 测试 | 构造 | v1 期望 | v2 期望 |
|---|---|---|---|
| **T-B2a** | 把 rev12 全部 84 腿的 `(scenario, protocol, span_count, span_keys)` 作为语料喂给 `expected_spans()` | X1L/X1S 未定义 ⇒ `KeyError`/`None` ⇒ 20 腿红 | 84/84 `span_ok=true` |
| **T-B2b** | 一条 `step_count=2` 的 H1 cursor 样本（`span_keys=['baton']`、`span_count=1`） | 期望 `2 × query_duration_ms` ⇒ `1 != 2` ⇒ **误判 FAIL** | 期望 `{baton:1}` ⇒ 通过（结构断言同时要求 `step_count == request_steps`） |
| **T-B2c** | 一条 H1 样本伪造成 `span_keys=['baton','query_duration_ms']` | — | 通过 B13-5′ 的计数（2≠1 红）**且** `_mask_occurrence_problems` 的 `n_dur != 0` 红（双保险） |
| **T-B2d** | `probe_spec.json` 删掉 `X1L.ladder` | — | 冻结期 `--self-test`（key 集合 ≠ 8）红 |

#### 2.2.5 落地清单

| 文件 | 动作 |
|---|---|
| `checks/probe_spec.json` | 新建（8 项 + `mask_declared` + 锚规则，§2.5） |
| `checks/check.py` | 新增 `expected_spans(spec, key)`（读 `probe_spec`，**不硬编码**）；G5.12 里逐样本比对；`--self-test` 增 T-B2a…d |
| `criteria.json` | 仅 `revision_11.byte_probe_v13.expected_spans` 写入上表（文本形式，不含阈值键的引号形式） |
| `checks/dryrun-expectations.json` | `expected_rows` 增 `"G5.12": "PASS"`（rev13 的 dry-run 必须让它活着） |

---

### 2.3 B-3：`m 60→480` 的**前缀兼容实现**（`blocks` 改为派生量）

#### 2.3.1 根因

1. `blocks` 在 A1 前缀内（`performance.b1_pacing.schedule.blocks = 3`，本设计复算偏移 170,589），
   不能改；而 `m=480 / block_samples=20` 必然产生 24 块。
2. rev12 有**六个** check.py 消费点 + **三个** producer 消费点直接读冻结的 60 / 3，v1 只写了「G2.3/G2.14
   与 `_b1_plan_ok`」三个，漏了 Gate 0-B1 的 `blocks-1` 停顿校验、每腿 timed 样本数校验、G2.15 的
   `pacing.blocks`、以及 producer 侧三处表。

#### 2.3.2 v2 条款原文（`revision_11.b1_power_v13`，替换 S13-1/S13-2/S13-3）

> **S13-1′（有效样本量：只上调，冻结字面量与锚零改动）**：B1 每腿计时样本的**有效值**从 60 上调到
> **480**（下限 240、上限 480），`legs_order`、每臂每轮 4 腿、`block_samples=20`、`block_pause_seconds=2.0`、
> `warmup_samples=1` 全部不变。**冻结字面量（`criteria.json` 第 2422–2461 行的第 30 项 `…: 60`）
> 与 `thresholds.json` 逐字节不变**；有效值只由 `checks/effective_sizes.json` 声明，且必须同时满足：
> - `frozen_threshold_block.sha256 == 9411e6e1…`（A2）且 `bytes == 1246`；
> - 每个 override 的 `frozen_value` 必须**同时**等于三处冻结来源（criteria 阈值行、`rule_b1.timed_samples_per_leg`、
>   `thresholds.derived_limits.timed_samples_per_leg['B1.batch-20|json-pipeline'].value`）——三处任一漂移 ⇒ 冻结期 FAIL；
> - `effective_value` 必须是**严格更大的整数**，`direction == "increase"`；
> - `SIZE_KEYS = {"b1_samples_per_leg"}` **只此一个键**（v1 把 `b1_legs_per_arm_per_round` 与
>   `x1s_legs_per_arm_per_round` 也放进允许上调集合，虽被 `plan.txt` 的 sha 拦住，但与「腿数一律不动」的
>   表述矛盾 ⇒ v2 直接移出）。
>
> **S13-1′.a（`blocks` 是派生量，不是可声明量）**：
> `effective_blocks = effective_samples // block_samples`（必须整除），`effective_blocks == 24`。
> 冻结一致性 `frozen_blocks × block_samples == frozen_samples`（3×20=60）必须**照旧成立**；
> 两组数不得混用：`meta.pacing.blocks` 必须等于 `effective_blocks`，`meta.pacing.block_samples` /
> `block_pause_seconds` 必须等于冻结值。**`blocks` 不得出现在 `effective_sizes.overrides` 里**——
> 它是 `effective_samples` 的函数，声明它等于给自己开一个独立旋钮。
>
> **S13-1′.b（冻结前缀里两句话的效力）**：`sample_size_invariance_rev9.b1_60_floor` 明写「只允许上调」，
> 因此 m=480 由冻结文本授权；`b1_pacing.semantics_unchanged`（「4 腿 x 60 timed」）与 `wall_clock`
> （「+64 s」）**只描述 rev9 的取值，不是上限**，`revision_11` 必须逐字引用这两句并声明其失效范围，
> `deviations.md` 与报告首页同步（§8 F-3）。
>
> **S13-2′（运行点是 checker 自算的记录项）**：见 §2.1 的 F13-2（producer 零改动）。
>
> **S13-3′（运行点入框判定：记录项，不门控）**：见 §2.1 的 F13-3/F13-4。
>
> **S13-4′（阈值、估计量、判定量一律不变）**：`b1_tm10_ceiling=1.1`、`b1_ci_upper=1.2`、`b1_p50_ceiling=1.1`、
> `b1_p50_ci_upper=1.2`、`b1_p75_ceiling=1.1`、`b1_tail_delta_pp=5.0`、`b1_tail_alpha=0.05`、
> `b1_tail_absolute_ms=4.0` 逐字不变；`tm10` 定义（`k=floor(0.10n)`、中间 `n-2k` 均值）不变；
> cluster bootstrap（腿级重采样、2,000 次、seed 20261108、2.5/97.5、线性插值）不变；
> `p50/p75` 的线性插值公式不变；`why_keep_tm10` 的论证逐字保留。
>
> **S13-5′（功效必须写进判据）**：`revision_11` 内嵌 §6.2 的表，并写明
> 「点估计判据对**恰好 1.10 倍**的真实回归，检出率恒为 **50%**，与样本量无关；
> 本门在边界的判决是定义上的硬币；能支撑结论的最小效应量见 `power=0.80` 的列。
> 另：m 从 60 到 480 会把零效应下的 PASS 概率从 0.286 抬到 0.977——这是**合入通道从不可通行变为可通行**，
> 必须与『收紧』并列披露，不得只报后者。」

#### 2.3.3 有效视图的实现与**消费点全清单**

`checks/effective_sizes.json`（新文件，MANIFEST + check-pins 覆盖）：

```json
{
  "schema": "r84-effective-sizes-v1",
  "epoch": "r84-rev13",
  "frozen_threshold_block": {"lines": "2422-2461", "bytes": 1246,
                             "sha256": "9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff"},
  "overrides": [{
    "name": "b1_samples_per_leg",
    "frozen_value": 60,
    "frozen_anchors": {
      "criteria_threshold_line": {"line": 2451, "text_sha256": "<第 2451 行含 LF 的 sha256>"},
      "criteria_rule_b1": {"path": "performance.rule_b1.timed_samples_per_leg", "value": 60},
      "thresholds_derived": {"path": "derived_limits.timed_samples_per_leg[B1.batch-20|json-pipeline].value",
                             "value": 60},
      "thresholds_json_sha256": "bf17e9a532b780fc58fd63fb8596c5b2e47cf7b7730bd827dc29c5856df7655e"},
    "effective_value": 480,
    "direction": "increase",
    "derived_blocks": {"formula": "effective_value // block_samples", "block_samples": 20, "value": 24,
                       "frozen_counterpart": {"path": "performance.b1_pacing.schedule.blocks", "value": 3,
                                              "identity": "3 * 20 == 60"}},
    "why_not_a_relaxation": "样本量只上调（冻结文本 b1_60_floor 明写『只允许上调』）；阈值/估计量/判定量/腿数/legs_order 全不变",
    "disclosed_side_effect": "零效应 PASS 0.286→0.977（合入通道由不可通行变为可通行），见 §6.3"
  }],
  "literal_consumers": [
    ["b1_samples_per_leg", "g2_b1_pins", "冻结恒等（60==60）"],
    ["b1_samples_per_leg", "_b1_plan_ok", "冻结恒等（60==60）"],
    ["b1_samples_per_leg", "threshold_liveness", "L 系列活性（用 src.thr）"],
    ["timed_samples_per_leg", "g2_14_scenario_pins", "文档恒等（60==60）"],
    ["timed_samples_per_leg", "per_leg_sample_count", "**实测**每腿样本数 ⇒ 读 effective"],
    ["blocks", "gate0_b1_pauses", "Gate 0-B1 停顿数 ⇒ 读 effective_blocks"],
    ["blocks", "g2_15_pacing", "meta.pacing.blocks ⇒ 读 effective_blocks"],
    ["block_samples", "g2_15_pacing", "冻结 20，不变"]
  ]
}
```

**check.py 的消费点（rev12 行号 → v2 处置）**

| # | rev12 位置 | 现在读什么 | v2 读什么 |
|---:|---|---|---|
| C1 | `check.py:1340-1342` Gate 0-B1 | `schedule["blocks"]`=3 ⇒ 期望 2 个停顿 | `effective_blocks`=24 ⇒ 期望 **23** 个停顿；`after_sample == k*20`、`seconds ≥ 2.0`、`timed_seconds ≥ 23*2.0 = 46` |
| C2 | `check.py:1636` G2.3 | `rule_b1[...] == 60 and thr[...] == 60` | **不变**（冻结恒等），另加 G2.3b 断言 `effective==480` 且 `frozen==60` 且 `derived_blocks*20==480` |
| C3 | `check.py:1670-1675` G2.14 | `derived["timed_samples_per_leg"]` | **不变**（文档恒等 = 60），不读 effective |
| C4 | `check.py:5085-5086` 每腿样本数 | `derived[...]`=60 | **effective**=480（`B1.batch-20\|json-pipeline` 之外仍读 derived） |
| C5 | `check.py:5190-5207` G2.15 | `schedule.blocks`=3 + `block_samples` + `pause` | `effective_blocks`=24 + 冻结的 20 / 2.0；`pause_observed` 长度 23 |
| C6 | `check.py:8284-8293`、`8477-8482` self-test fixture | 由 `schedule` 构造 3 块/2 停顿 | 由 effective 构造 24 块/23 停顿，并**同时**保留一个 3 块/2 停顿的「冻结恒等」用例 |
| C7 | `check.py:6362-6363` `_b1_plan_ok` | `thr[...] == rb[...]` | **不变**（60==60）；另加 effective 断言 |

**producer 的消费点（rev12 行号 → v2 处置）**

| # | rev12 位置 | 现在 | v2 |
|---:|---|---|---|
| P1 | `legs/scripts/legrun.py:46-58` `SAMPLES` | `("B1.batch-20","json-pipeline"): 60` | `480` |
| P2 | `legs/scripts/legrun.py:70` `B1_PACING_BLOCKS = 3` | 3 | `24`（且 `meta.pacing.blocks = samples // pause_every` 自动得 24，`legrun.py:554`） |
| P3 | `legs/scripts/check_invariants.py:24-33` `EXPECTED_SAMPLES` | B1=60 | B1=480 |
| P4 | `checks/fixtures/make_campaign_rev13.py`（由 rev12 的 `make_campaign_rev12.py` 派生） | 合成 3 块 | 合成 24 块 / 480 样本，供 `--dry-run` 的 C4 校验 |

**literal-consumer 审计（新增，防「漏改一个消费点」）**

```python
# check.py: --self-test 的 T-B3c
def audit_literal_consumers(check_py_source, pinned):
    """每个冻结符号的每一处出现都必须落在 pinned 允许的 (符号, 外层函数) 里。"""
    seen = set()
    for sym in ("b1_samples_per_leg", "timed_samples_per_leg", "block_samples", '"blocks"'):
        for hit in find_occurrences(check_py_source, sym):
            seen.add((sym, enclosing_function(check_py_source, hit)))
    missing = sorted(seen - {tuple(x) for x in pinned})
    return missing            # 非空 ⇒ 冻结期 FAIL（新增消费点必须显式登记）
```

#### 2.3.4 Gate 0-B1 的 `blocks-1` 停顿校验如何自洽

rev12 的 Gate 0-B1 有两层：`check.py:1337-1352` 的「停顿数 = `blocks-1`」与
`b1_pacing.gate0_b1` 的「连续 3 条 B1 腿 `rejected_requests_total` 增量 = 0」。v2 下：

1. **同一个函数派生两个数**：`effective_samples → effective_blocks = samples // block_samples`。
   producer 用 `samples=480` 跑，`pause_every=20` ⇒ harness 的 `result.pauses` 天然是 23 条，
   `legrun.py:554` 写 `meta.pacing.blocks = 480 // 20 = 24`。checker 用同一个派生式得 24，
   于是 `len(pause_observed) == 23`、`after_sample == 20k (k=1..23)`、`seconds ≥ 2.0`、
   `timed_seconds ≥ 46.0` —— 三条**同源自洽**，不存在「Gate 0 一套、campaign 另一套」。
2. **令牌桶账仍成立**：`admissions_per_block = 441 < 500`（`bucket_math` 冻结），块间 2.0 s 补满；
   24 块 × 441 = 10,584 次准入，全部块内不触顶 ⇒ `gate0_b1` 的「零拒绝」判据不变。
3. **Gate 0 必须重采**：rev13 的 Gate 0-B1 必须用 24 块重采 3 条腿（`b1_pacing.gate0_b1` 的「连续 3 条」
   不变），并记录 23 个停顿；rev12 的 3 块 Gate 0 证据**不得继承**（§7.5）。
4. **冻结期先验**：`--dry-run` 必须打印 `effective_samples / effective_blocks / 期望停顿数`，
   且 `checks/dryrun-expectations.json` 增 `b1_effective_samples: 480`、`b1_effective_blocks: 24`。

#### 2.3.5 失败模式（逐条给出检测点）

| 失败模式 | 后果 | 检测点 |
|---|---|---|
| 漏改 C4（每腿样本数） | 16 条 B1 腿全红「480 != 60」 | 第一条 B1 腿后的 G2 检查；`--dry-run` 合成树先红 |
| 漏改 C1/C5（Gate 0 / pacing） | Gate 0-B1 红「23 pauses observed, expected 2」或 G2.15 红 | Gate 0 阶段（冻结前） |
| 漏改 P1（producer） | 腿只跑 60 样本 ⇒ C4 红 16 腿 | 第一条 B1 腿；`--dry-run` |
| 漏改 P3（check_invariants） | `legs/invariants.json` 报 B1 样本数不符（producer 侧自检红） | 每条腿收尾 |
| 把 `blocks` 也写进 overrides | 出现独立旋钮，可能与 samples 不一致 | 冻结期 S15 + `effective_sizes_guard`（`blocks` 不在 `SIZE_KEYS`） |
| 事后把 480 改回 60 或改小 | 放宽样本量 | check-pins 的 `effective_sizes.sha256` + MANIFEST + `direction=="increase"` + S15 |
| 分母不整除（例如 481） | 派生的 blocks 与 pause 数不自洽 | `effective_value % block_samples == 0` 断言 |

#### 2.3.6 备选（不采用，但预登记以便降级）

若实现阶段发现 C1/C4/C5 中任一**无法**在不改前缀的前提下改读有效视图（例如某个断言把 60 硬编码在
`derived` 结构里且被 `second_impl` 复用），则**立即降级为 `m=60`**：删除 `effective_sizes.json` 的 override、
删除 S13-1′ 的上调条款，并在 §8 记录功效限制（零效应 PASS 概率 **0.286**／两轮 0.082；
1.20 倍回归 power 0.747）。降级**不需要**重新设计其余四条 BLOCKER 的闭合。

#### 2.3.7 负例（v1 红 / v2 绿）

| 测试 | 构造 | v1 | v2 |
|---|---|---|---|
| **T-B3a** | 合成一条 B1 腿：480 timed 样本、`pacing={blocks:24, block_samples:20, pause:2.0}`、23 条停顿、`timed_seconds=48` | C4 红（480≠60）、C5 红（24≠3）、C1 红（23≠2） | 全绿 |
| **T-B3b** | 同 key 但只有 60 样本 / 3 块 | 绿 | **红**（480 期望）——证明没有回退通道 |
| **T-B3c** | 往 `check.py` 新增一处 `b1_samples_per_leg` 用法但不登记 | 无此机制 | literal-consumer 审计 FAIL |
| **T-B3d** | 把 `effective_sizes.json` 的 `effective_value` 改成 240 再改成 60 | 无此机制 | 240 合法（≥下限）但 `derived_blocks=12` 必须一致；60 被 `strictly larger` 拒绝 |

---

### 2.4 B-4：E13-4 的「路径触达 == 戳集合」在合法历史上恒假

#### 2.4.1 根因

`selfcheck.py:262-263`（S9）要求冻结时 `legs/LEDGER.jsonl` **已存在**，因此必然有一个非腿提交创建它。
rev12 实测：**85 条路径触达提交 = 84 条 `r84-leg:` + 1 条内容包提交 `04ccf49c`（0 字节 blob）**。
把「集合相等」写成字面相等 ⇒ 任何遵守 S9 的纪元都恒 FAIL。而设计 R-2.2.b 又禁止把它放宽成「包含」。

#### 2.4.2 v2 条款原文（`revision_11.epoch_key_v13.E13-4′`，替换 E13-4）

> **E13-4′（第二独立推导：路径触达交叉核对，按 blob 是否为空过滤）**：
> 令 `rel_ledger` 为**本纪元** LEDGER 相对仓库根的路径（必须由
> `os.path.relpath(os.path.realpath(ledger), os.path.realpath(repo_root))` 现算，不得手写；rev12 的正确值是
> `docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12/legs/LEDGER.jsonl`）。
>
> 1. `touched = git log --first-parent --reverse --format=%H -- <rel_ledger>`（按时间序，全部提交）；
> 2. 对每条 `c ∈ touched` 取 `blob = git rev-parse <c>:<rel_ledger>`、`size = git cat-file -s <blob>`；
> 3. `empty = [c for c in touched if size == 0]`，`material = [c for c in touched if size > 0]`；
> 4. **断言 `set(material) == set(本纪元 r84-leg: 提交)`**（**集合相等，不是包含**）；
> 5. **断言 `len(empty) <= 1`**，且每个 `c ∈ empty` 必须满足：`c` 是 `freeze_commit` 的祖先、
>    `c` 在 `touched` 中早于 `material[0]`、且 `c` 的消息**不匹配** `rule_8`（即它不是腿提交）；
> 6. 三条都通过 ⇒ PASS，并把 `empty`（含其 `sha8` 与 `message[:60]`）、`len(material)` 打印进 evidence 行与
>    `checker.json.epoch.path_touch`；
> 7. 任一不通过 ⇒ **FAIL**，打印对称差（前 4 个）与 `empty` 名单。
>
> **为什么这不是「放宽成包含」**：它没有放宽「哪些提交算腿提交」——它把「触达路径」拆成
> 「写入过真实 LEDGER 行（非空 blob）」与「只创建了空文件」两类，并要求**前者与腿集合严格相等**。
> 于是两个方向都被堵死：某条腿没写 LEDGER ⇒ `set(material)` 少一条 ⇒ 不等；一条非腿提交写了**任何**
> 非空 LEDGER 内容 ⇒ `set(material)` 多一条 ⇒ 不等；只有「0 字节创建」被允许，而它的存在由 S9 强制。
>
> **E13-4′.a**：`empty` 的判定用 `git cat-file -s <blob>`（对象大小），不用 `git show | wc -c`
> （避免管道/编码差异）。**不得**使用文件 mtime、不得使用工作区状态。
>
> **E13-4′.b**：若 `git log -- <rel_ledger>` 返回非零 ⇒ `NP-INSTRUMENT`（不得 PASS）。

#### 2.4.3 为什么不会重犯

1. **对真实历史可过**：rev12 的 85 条里恰好 1 条空 blob（`04ccf49c`），且它是冻结提交的祖先、早于第一条腿、
   消息不匹配 `rule_8` ⇒ v2 判 PASS（本设计已用只读 git 实测，§1.3(d)）。v1 则 85≠84 恒 FAIL。
2. **不可被伪造**：伪造者要么写非空内容（被 (4) 抓）、要么删掉某条腿的触达（被 (4) 抓）、
   要么造两条空创建（被 (5) 的 `<=1` 抓）。
3. **与 E13-1 正交**：E13-4′ 完全不看提交消息里的戳，因此「前一纪元戳被伪造成相同」也过不了——
   它的 blob 在另一个路径上。
4. **预检必须跑真实历史**：`--self-test` 增 T-B4a，直接对**仓库里 rev12 的 84 腿 first-parent 历史**
   跑一次 E13-4′（只读 git），必须得到「84 条 material + 1 条 empty」。这条是 v1 §4.7 预检缺的关键一步。

#### 2.4.4 负例（v1 红 / v2 绿）

| 测试 | 构造 | v1 | v2 |
|---|---|---|---|
| **T-B4a** | 对真实 rev12 历史（85 条触达）跑 | 85≠84 ⇒ FAIL | PASS，`path_touch={material:84, empty:["04ccf49c"]}` |
| **T-B4b** | 合成历史：某条 `r84-leg:` 提交不触达 LEDGER | FAIL | FAIL（保持红） |
| **T-B4c** | 合成历史：一条非腿提交把 LEDGER 写成 1 行非空 | FAIL | FAIL（保持红） |
| **T-B4d** | 合成历史：两条 0 字节创建提交 | — | FAIL（`len(empty)>1`） |
| **T-B4e** | 合成历史：0 字节创建提交晚于第一条腿 | — | FAIL（顺序断言） |
| **T-B4f** | 用 `rev12/legs/LEDGER.jsonl` 这种**仓库相对但不完整**的路径跑 | v1 得 0 条 ⇒ 0≠84 ⇒ FAIL | v2 同样 FAIL（并在 evidence 里写 `git log rc=0 but 0 commits`，提示路径错）——该负例用于防 I-13 的实现错误 |

> T-B4f 的姿态：**路径错必须红**（不能因为「0 条」而静默通过）。因此 E13-4′.b 的 `NP-INSTRUMENT`
> 只用于 `git log` 非零（仓库不可用），不用于「0 条命中」。

#### 2.4.5 落地清单

| 文件 | 动作 |
|---|---|
| `checks/check.py` | 重写 `split_epoch_commits`（联合键，E13-1…E13-3）与新增 `g6_17_cross_check`（E13-4′）；`g6_ledger_and_git` 的 G6.17 段改为先查 conflict、再查交叉、最后保留 `4696-4718` 三条原断言（逐字不动） |
| `checks/check.py` | 新增 `rel_ledger` 现算（复用 `check.py:4641-4646` 已有的 `os.path.relpath(realpath...)`） |
| `checks/check.py` | `--self-test` 增 T-B4a…f；`checker.json` 增 `epoch.path_touch` 字段（`aggregate.py` 与 `dryrun-expectations` 同步） |
| `criteria.json` | 仅 `revision_11.epoch_key_v13`（E13-1…E13-6′） |
| `checks/dryrun-expectations.json` | 增 `prior_epoch_same_criteria` 与 `path_touch` 的验收项（R-2.2.d） |

---

### 2.5 B-5：新 G5.7 必须能把「8 字节长度前缀」转红，且 B13-3 必须可判定

#### 2.5.1 根因

1. v1 的三态只看 probe **内部** 3 个采样是否同 sha；当响应长度逐样本恒定时，`len(body)` 前缀也恒定
   ⇒ 3 个 sha 仍相同 ⇒ **缺陷 #2（8 字节前缀）测不出来**。
2. v1 的 B13-3 要求 `span_count` 等于 `check.py` 的掩码器与 `second_impl` 的计数「在**同一响应字节**上」
   相等，但 probe 不保存 body ⇒ 没有可复算路径。
3. v1 的 `spec_id = hrana.MASK_SPEC_ID` 是**错误的导入源**：`MASK_SPEC_ID` 定义在
   `runner.py:855`（`hrana.py` 无该符号）⇒ 照抄会 `AttributeError`。

#### 2.5.2 v2 条款原文（`revision_11.byte_probe_v13`，替换 B13-1…B13-4）

> **B13-1′（单一掩码实现 + 无绑定字节）**：`payload_probe` 的掩码**必须**调用
> `from issue28.hrana import mask_response`（与 harness 同一份实现；`hrana.py` 在 MANIFEST 内且
> selfcheck S8 要求与源仓库逐字节相同 ⇒ **不得改它**），`MASK_SPEC_ID` **必须**从
> `issue28.runner` 导入（`runner.py:855`）。掩码字节**不得**附加长度前缀或任何绑定字节：
> `masked_sha256 := sha256(masked_bytes)`，与 `raw.jsonl.response_masked_sha256` 的定义逐字相同。
>
> **B13-2′（每采样七个必备字段 + 一个声明）**：每次采样必须记录
> `status`、`bytes`、`masked_bytes`、`masked_sha256`、`mask_spec_id`、`span_count`、`span_keys`，
> 并在 `payload_probe` 顶层记录 `mask_declared`——它必须**逐字等于** criteria 的
> `byte_invariant.<json|protobuf>.masked_keys/masked_fields`（JSON：3 键；protobuf：field 8 + field 4）。
> 缺任一字段 / `mask_declared` 为空 / `incomplete` ⇒ `byte_identity` 不得为 `true`。
> （`mask_declared=[]` 是 rev12 的缺陷 #3「自欺」，v2 用**声明必须等于冻结集合**直接封死。）
>
> **B13-3′（跨产物锚：B-5 的核心）**：对每个 key，令 `ref = raw.jsonl` 在该 key 的**唯一**参考值
> （`response_masked_sha256` / `response_masked_bytes` / `response_mask_span_count` /
> `response_mask_span_keys` / `mask_spec_id`；`G5.7` 已保证 per-key 唯一）。则**每个**采样必须满足：
> - (a) `masked_sha256 == ref.sha`；
> - (b) `masked_bytes == ref.bytes`；
> - (c) `span_count == ref.span_count == len(span_keys) == Σ(expected_spans)`；
> - (d) `multiset(span_keys) == multiset(ref.span_keys)`；
> - (e) `mask_spec_id == ref.mask_spec_id == criteria.byte_invariant.mask_spec_id`。
>
> 对**没有 timed raw 行**的 key（`X1S.c8-sustained`），`anchor_key` 由 `probe_spec.json` 指向
> `F1.select-1|json-pipeline`（两者 probe 是同一形状的单条 `SELECT 1` pipeline；rev12 实测
> probe sha 与 F1-json 的 raw 参考值**完全相同**）。`anchor_key` 必须**在冻结前**声明。
>
> 任一 (a)…(e) 不成立 ⇒ **FAIL**（不是 NOT_PROVEN）。
>
> **B13-4′（同一字节上的三方对拍，Gate 0 期）**：`Gate 0-BYTE` 必须对**每个 key** 取一份真实 body，
> 并在**同一份字节**上要求三个独立实现给出相同的 `masked_sha256` 与相同的 span 计数/键多重集：
> `hrana.mask_response`、`checks/check.py` 的 `mask_json_body`/`mask_proto_body`、
> `checks/second_impl.py` 的 `masked_sha256_json`/`masked_sha256_proto`。
> 证据：`gate0/byte/three-way.json`（三份 sha + 计数 + 键集合 + body 的 sha256）
> 与 `gate0/byte/bodies/<key>.body`（`len ≤ 1 MiB` 的 key 必须存档；H1 例外见下）。
> 三者任一不等 ⇒ **不得冻结**（Gate 0 是冻结前置，不是 campaign 判定）。
> H1（约 20 MB）**不存档 body**，改存 `h1-witness.json`：三份 sha、`baton` span 的偏移与长度、
> body 的 sha256、前/后各 4 KiB 的 sha256；campaign 期由 B13-3′ 的 (a)(b)(c)(d) 逐腿覆盖。
>
> **B13-6′（自检必须活着：四类变异）**：(a) 只有 `query_duration_ms` 不同的两个 protobuf body ⇒ 掩码后
> sha 相同；(b) field 4 的 varint 长度不同 ⇒ 掩码后**长度不同、sha 不同**；(c) 改动任一未掩码字节 ⇒ sha 不同；
> (d) 把掩码替换成 `len(body).to_bytes(8,"big") + body` ⇒ (a) **必须转红**。
>
> **B13-7′（`byte_invariant` 的 scope 增补）**：`byte_invariant.json.scope`（5 键）与
> `protobuf.scope`（1 键）是冻结的；`payload_probe` 覆盖 8 个 key。`revision_11.byte_probe_v13.scope_addendum`
> 必须列出 `X1L.ladder|json-pipeline` 与 `X1S.c8-sustained|json-pipeline`，并声明它们的锚键（B13-3′）。

#### 2.5.3 为什么不会重犯

1. **前缀缺陷被锚抓住，与长度是否恒定无关**：`masked_bytes` 必须等于 `ref.bytes`（F1-protobuf 是 40），
   加 8 字节 ⇒ 48 ⇒ 红；同时 sha 也必变。rev12 的 `response_masked_bytes` 在每 key 都单值（§1.3(b)），
   因此 `ref.bytes` 是确定的。
2. **B13-3 变得可判定**：三方对拍在**同一份落盘 body** 上跑（B13-4′），不再要求 campaign 期重跑掩码器；
   campaign 期用 B13-3′ 的五个等式（其中 (c)(d) 的参照值来自 harness 在**真实响应字节**上的同一次掩码）。
3. **「声明为空」被封死**：`mask_declared` 必须等于冻结集合，protobuf 的 `[]` 立刻红。
4. **导入源修正**：`MASK_SPEC_ID` 从 `issue28.runner` 导入（`runner.py:855`），不再 `AttributeError`。

#### 2.5.4 负例（v1 红 / v2 绿）

| 测试 | 构造 | v1 | v2 |
|---|---|---|---|
| **T-B5a** | `F1.select-1\|protobuf-pipeline` 的 probe：掩码正确但 `masked = len(body).to_bytes(8,"big") + masked`（响应长度逐样本恒 40） | `distinct_masked=1`、`consistent=true` ⇒ **绿（漏检）** | `masked_bytes=48 != 40` **且** sha ≠ ref ⇒ **红** |
| **T-B5b**（retro，用真实数据） | 取 rev12 记录的 84 腿 probe 样本 + 每 key 的 raw 参考值，回放 B13-3′ 的 (a)(b) | 全绿 | **恰好 20 腿红**（12 protobuf + 8 W1），64 腿绿 |
| **T-B5c** | probe 掩码器「掩 0 个 span」（直接返回原 body） | `consistent=false` ⇒ 红（碰巧抓到） | 红（(a) 与 (c) 双红） |
| **T-B5d** | `mask_declared=[]`（rev12 protobuf 的实际形态） | 无此断言 | 红 |
| **T-B5e** | Gate 0 三方对拍：把 `second_impl.masked_sha256_proto` 的 field 4 替换字节改成 0x00 序列 | 无此门 | 三方不等 ⇒ 不冻结 |
| **T-B5f** | `probe_spec.json` 里 `X1S.c8-sustained` 的 `anchor_key` 指向 `W1.insert\|json-pipeline` | 无此机制 | 锚不等 ⇒ 红 |

#### 2.5.5 落地清单

| 文件 | 动作 |
|---|---|
| `legs/scripts/legrun.py` | 重写 `payload_probe`：`mask_response` + 七字段 + `mask_declared`；`MASK_SPEC_ID` 改从 `issue28.runner` 导入；删除 `len(body).to_bytes(8,"big")` 与 `MASK/MASK_BATON/MASK_ROWID` 三个正则（`legrun.py:99-101`）；`except` 分支写 `incomplete: true`（fail-closed） |
| `checks/probe_spec.json` | 新建（8 项 + `mask_declared` + `anchor_key` + `expected_spans` + `request_entries/bytes`） |
| `checks/check.py` | `g5_safety` 内新增 **G5.12**（`_group_of("G5.12")=="G5"`，FAIL ⇒ campaign FAIL）；`--self-test` 增 T-B5a…f |
| `scripts/gate0_real_bodies.py`（或新增 `gate0_byte_three_way.py`） | Gate 0-BYTE 三方对拍 + body 存档 + H1 witness |
| `criteria.json` | `revision_11.byte_probe_v13`（B13-1′…B13-7′） |
| `checks/dryrun-expectations.json` | `expected_rows` 增 `"G5.12": "PASS"` |

#### 2.5.6 G5.12 的完整判定函数（可直接实现）

```python
SAMPLE_FIELDS = ("status", "bytes", "masked_bytes", "masked_sha256",
                 "mask_spec_id", "span_count", "span_keys")

def _raw_masked_reference(legs):
    """{(scenario,protocol): {sha, bytes, span_count, span_keys, mask_spec_id}}; None on ambiguity."""
    per = {}
    for leg in legs:
        for rec in leg.raw:
            if rec.get("phase") != "timed" or not rec.get("response_masked_sha256"):
                continue
            t = (rec["response_masked_sha256"], rec.get("response_masked_bytes"),
                 rec.get("response_mask_span_count"),
                 tuple(sorted(rec.get("response_mask_span_keys") or [])),
                 rec.get("mask_spec_id"))
            per.setdefault(leg.key, set()).add(t)
    out = {}
    for key, vals in per.items():
        if len(vals) != 1:
            continue                     # 歧义 ⇒ 交给 G5.7 判红；G5.12 判「无锚」
        sha, nbytes, nspan, keys, spec = next(iter(vals))
        out[key] = {"sha": sha, "bytes": nbytes, "span_count": nspan,
                    "span_keys": list(keys), "mask_spec_id": spec}
    return out

def g5_12_payload_probe(src, legs, spec):
    bad, refs = [], _raw_masked_reference(legs)
    want_spec = src.perf["byte_invariant"]["mask_spec_id"]
    for leg in legs:
        p = leg.meta.get("payload_probe") or {}
        ent = (spec.get("probes") or {}).get(leg.key)
        if not ent:
            bad.append("%s: no probe_spec entry for %r" % (leg.leg_id, leg.key)); continue
        if not p:
            bad.append("%s: payload_probe absent" % leg.leg_id); continue
        if p.get("mask_spec_id") != want_spec:
            bad.append("%s: mask_spec_id %r" % (leg.leg_id, p.get("mask_spec_id")))
        if p.get("mask_declared") != spec["mask_declared"][ent["codec"]]:
            bad.append("%s: mask_declared %r != frozen %r"
                       % (leg.leg_id, p.get("mask_declared"), spec["mask_declared"][ent["codec"]]))
        good = [s for s in (p.get("samples") or [])
                if not s.get("incomplete") and all(k in s for k in SAMPLE_FIELDS)]
        if len(good) < 2:
            bad.append("%s: comparisons<2 (or incomplete samples)" % leg.leg_id); continue
        if len({s["masked_sha256"] for s in good}) != 1:
            bad.append("%s: probe samples disagree on masked sha" % leg.leg_id)
        exp = ent["expected_spans"]
        exp_keys = sorted(k for k, n in exp.items() for _ in range(n))
        for s in good:
            if s["span_count"] != len(exp_keys) or sorted(s["span_keys"]) != exp_keys:
                bad.append("%s: span %r/%d != expected %r/%d"
                           % (leg.leg_id, sorted(s["span_keys"]), s["span_count"],
                              exp_keys, len(exp_keys)))
        ref = refs.get(ent["anchor_key"])
        if ref is None:
            bad.append("%s: no unique raw anchor for %r" % (leg.leg_id, ent["anchor_key"])); continue
        for s in good:
            if s["masked_sha256"] != ref["sha"]:
                bad.append("%s: probe sha != raw sha of %r" % (leg.leg_id, ent["anchor_key"]))
            if s["masked_bytes"] != ref["bytes"]:
                bad.append("%s: masked_bytes %r != raw %r"
                           % (leg.leg_id, s["masked_bytes"], ref["bytes"]))
            if s["mask_spec_id"] != ref["mask_spec_id"]:
                bad.append("%s: mask_spec_id != raw" % leg.leg_id)
        if sorted(good[0]["span_keys"]) != ref["span_keys"] or \
                good[0]["span_count"] != ref["span_count"]:
            bad.append("%s: span keys/count != raw anchor %r" % (leg.leg_id, ent["anchor_key"]))
    return bad        # 非空 ⇒ G5.12 FAIL
```

---

## §3 六项修订的 v2 条款（A.1…A.6）

> 每条给出**可落地的条款原文**（`revision_11.<block>` 的内容），并注明 v1 的哪一段被替换/删除。
> 冻结时的 `revision_11` 顶层键顺序固定为：
> `revision / supersedes_revision / byte_probe_v13 / epoch_key_v13 / premeasurement_interruption_v13 /
> b1_power_v13 / soak_power_v13 / report_caliber_v13 / conflicts / H_decisions_ref / why_not_relaxation`。

### 3.1 A.1 G5.7（`byte_probe_v13`）

条款原文 = §2.5.2 的 B13-1′…B13-7′，另加：

> **B13-0（producer 的 fail-closed 义务）**：`mask_response` 抛 `WireShapeError`（或任何异常）时，
> 该采样必须写成 `{"status": …, "incomplete": true, "error": "Type: msg"}` 并**终止该腿的 probe**；
> 不得被 `except Exception: break` 之后留空 `distinct_masked` 让 `consistent` 读成 `true`
> （rev12 的 `NameError` 历史）。
>
> **B13-8（`byte_identity.consistent` 的语义不变）**：`gate_rule[1]` 的三态
> （`true` / `false⇒FAIL` / `null⇒NP-BYTE`）逐字保留；v2 只是把「什么算 true」加上了 B13-3′ 的五个等式。

**明确不改**：`byte_invariant.json.algorithm` / `masked_keys` / `closed_set` / `forbidden`、
`protobuf.algorithm` / `masked_fields` / `forbidden`、`span_accounting.fields` / `check` / `rule` /
`independent_scan` / `mismatch_effect`、`gate_rule[0..4]` 的**字节**（都在 A1 内）。

**唯一需要显式登记的冲突**：`occurrence_rule.query_duration_ms.cursor`（见 §2.2 的 B13-5′.a、§8 F-5）。

### 3.2 A.2 G6.17（`epoch_key_v13`）

> **E13-1（纪元键 = 联合键）**：一条 `r84-leg:` / `r84-void:` 提交属于本纪元，当且仅当它**同时**声明
> 本纪元活判据的 `criteria_sha16` **与** 本纪元的 `freeze=`（40 位）。只满足其一者不属于本纪元。
> （依据：`rule_8_commit_message` 已强制两个戳、锚定 `$`。）
>
> **E13-2（contradiction 仍是 conflict，纯收紧）**：声明了本纪元 `freeze=` 但 `criteria_sha16` 不符 ⇒
> `epoch_conflicts` ⇒ **FAIL**（与 rev12 逐字相同）。
>
> **E13-3（被排除者必须被点名）**：`criteria_sha16` 相等但 `freeze=` 不等 ⇒ 进
> `prior_epoch_same_criteria`，在 evidence 行打印，并写入 `checker.json.epoch.prior_same_criteria`。
> 名单空/非空都不影响判定。
>
> **E13-4′**：见 §2.4.2（按 blob 空/非空过滤后的**集合相等**）。
>
> **E13-5′（身份缺失不得退化为旧键）**：`freeze_commit` 取不到 ⇒ **NP-INSTRUMENT**；
> 实现里必须有**显式早退**：`if not want_freeze: return NP_INSTRUMENT`（v1 的伪代码写成
> `if crit == want_c and (not want_f or fz == want_f)`，`want_f` 为空时会静默退化成 rev12 行为——核验 I-12）。
>
> **E13-6（三条原断言逐字保留）**：`len(LEDGER lines) == len(本纪元 r84-leg: 提交)`；第 k 个历史 blob
> 等于最终 LEDGER 的前 k 行；第 k 行的 `leg_id` 等于第 k 条提交里的 `leg_id`（`check.py:4696-4718`）。

**新增（实施层）**：`prior_epoch_same_criteria` 与 `path_touch` 必须进 `checker.json` schema 与
`dryrun-expectations.json` 的验收项（v1 R-2.2.d 的要求，v2 保留）。

### 3.3 A.3 PMI（`premeasurement_interruption_v13`）

> **I13-1′（定义）**：「预测量中断」（PMI）指某槽位某次尝试**在任何计时样本被记录之前**被本流程之外的
> 信号终止。PMI **不是** void attempt、**不是** FAIL、**不消耗** `rerun_layout.budget`、**不写**
> `r84-void:`、**不改变** `rerun_index`；允许在**同一 `rerun_index`** 下用 `plan.txt` 的同一端口重跑。
>
> **I13-2′（五项合取，缺一即不是 PMI；全部机器可判、全部来自落盘字段）**：
>
> - **P1 无证据**：`INTERRUPTION.json.leg_dir_file_count == 0`；若 `legs/<slot>/` 在包内存在，
>   重算的文件数也必须为 `0`；且 `git ls-files legs/<slot>/**` 为空；且 LEDGER 无该 slot 行。
>   （**接受 git 不跟踪空目录**：P1 的可判形式是「字段 + 重算 + git 索引 + LEDGER」四者一致，
>   不要求目录本身进包——核验 I-10。）
> - **P2 无测量动作**：该尝试 run dir 的 `audit/events.json` **必须存在**、可解析、其
>   `payload.event.action` 落在测量动作闭集 `{statement, cursor_start, cursor_fetch}` 的记录数为 **0**。
>   文件缺失/不可解析/链不完整 ⇒ **不是 PMI**（fail-closed：删证据不能换来 PMI）。
>   （`query`/`open`/`close` 与 bootstrap `/v1/*` 不计入；rev12 实测正常腿 `query` 恒 444、leg53 为 368。）
> - **P3 干净停止**（落盘字段，全部在 `launcher-stop.json` 里）：`outcome=="clean"`、
>   `reason=="terminal_proof_written"`、`unresolved_operations==false`、四个 `stages[*].exit_code==0`、
>   顶层带 `mac`；若能取到 `keys/owned-proof.key`（32 B 对称）则重算 HMAC 记 `hmac="verified"`，
>   否则记 `hmac="attested"` 并在报告首页降级说明（**密钥绝不入包**）。
> - **P4 未占槽位**：终局 `meta.json` 的 `rerun_index == len(void_attempts)`；`legs/<slot>/void/` 下无该尝试
>   的 attempt 目录；first-parent 链上无与该 slot 关联的 `r84-void:` 提交。
> - **P5′ 声明 + 落盘时间（**删除 mtime**）**：`interruptions/<slot>/INTERRUPTION.json` 存在且含
>   `not_a_void_attempt=true`、`void_budget_consumed=0`、`slot`、`plan_ordinal`、`port`、
>   `time_evidence`（列出下面两个源）。**时间判据只有两条**：
>   (a) `started_utc` 必须**逐字等于** `launcher-startup-attempt.json` 的 `payload.created_at`
>       截断到秒（UTC，`…Z`），且与 `audit/events.json` **首条** `event.timestamp_ms` 相差 ≤ 5 s
>       （两个独立落盘源互证）；
>   (b) `interrupted_utc` **不设等值断言**（无落盘墙钟），只要求 `interrupted_utc ≥ started_utc` 且
>       `interrupted_utc ≥ 最后一条审计事件的 timestamp_ms`（声明的时间不得早于任何已记录动作），
>       并在报告首页打印 `interrupted_utc=<declared>` 与「无落盘墙钟」标注。
>   **禁止**用任何文件的 mtime 作为判据（R13-4 约束 1）。
>
> **I13-3′（上限与升级）**：每槽位 ≤ 1 次、每轮 campaign ≤ 5 次；超出 ⇒ **NP-INSTRUMENT**
> （不得 PASS、不得 FAIL），并进 `checker.json.campaign.interruptions` 与报告首页。
>
> **I13-4′（与 void 的分界）**：有 `raw.jsonl` ⇒ 只能按 11 条 void 闭集判；没有 `raw.jsonl` **且**
> P1–P5′ 成立 ⇒ PMI。二者互斥。
>
> **I13-5′（证据包自足）**：`interruptions/<slot>/` 必须含 `INTERRUPTION.json`、
> `evidence/{launch.json, launcher-startup-attempt.json, launcher-stop.json, launcher-terminal.json,
> audit-events.jsonl, audit-head.json}`、`evidence/SHA256SUMS`（覆盖上述 6 个）、`key-sha256.txt`
> （记录 `owned-proof.key` 的 sha256 + 「未入包」声明）、`PROVENANCE.json`（记录 run dir 的**名字**
> 与 `leg_dir_file_count`）。**不得**只写悬空路径；来自 `/tmp` 的中断 run dir 必须整段复制进包
> （rev12 的 99 MB 目录必须剪裁为上述 6 个文件 + 一份 `sizes.json`）。
>
> **I13-6′（不得用于淘汰结果）**：任何带 `raw.jsonl` 的尝试永不适用本条；把有结果的尝试登记成 PMI
> 属证据伪造 ⇒ **FAIL**。

**与 v1 的差异（逐条）**：P5 的 mtime 等值（v1）→ 落盘字段（v2，R13-4(1) 触发）；
P1 的「目录文件数 0」（v1）→ 加上 `leg_dir_file_count` 字段 + git 索引 + LEDGER 四者一致（核验 I-10）；
P2 增加「审计文件必须存在且可解析」（fail-closed，堵删证据）；
I13-5 增加 `PROVENANCE.json` 与 `launcher-startup-attempt.json`。
I13-3 的 NP-INSTRUMENT 保留（R13-4(2) 明确授权），且它**只关闭合入通道**，不产生 PASS。

### 3.4 A.4 B1（`b1_power_v13`）

条款原文 = §2.3.2 的 S13-1′…S13-5′ + §2.1.2 的 F13-1…F13-5。合并后的可读摘要：

1. **有效样本量 480**（下限 240），只上调；`block_samples=20` / `pause=2.0` / `warmup=1` / 4 腿/臂/轮 不变；
   `blocks` 是派生量（24）。
2. **运行点与 block profile 由 checker 自算**（`metrics.json` + `raw.jsonl`），producer 零改动，
   只进 `checker.json.frame`，**不参与任何门控**。
3. **入框判定只在 C 臂**，带 `[32,59]`（= `floor(0.9×36), ceil(1.1×53)`），`narrower_band_is_forbidden`；
   出框轮照常判决并原样打印比值；**不重测**。
4. **阈值/估计量/判定量全不变**（S13-4′）。
5. **功效表内嵌**（S13-5′），且必须**并列披露**「零效应 PASS 0.286→0.977」。

**v1 删除项**：`NP_FRAME` 常量、`b1_round` 的 OUT 包装层、`RETRIED_OK`（未定义）、
「出框轮 8 槽位各重测一次」、`meta.frame` 的 producer 声明、N21（override 下限改 30）保留但改为
「`effective < frozen` ⇒ 冻结期 FAIL」、N22（缺 `frame` ⇒ NP-FRAME）**整条删除**。

### 3.5 A.5 soak（`soak_power_v13`）

> **K13-1′（估计量与阈值一律不变）**：E1/E2/E3 定义、窗口（每客户端第 1–80 / 321–400 条计时请求）、
> `soak_decay_floor=0.90`、`soak_fc_floor=0.90`、两臂判定（R-7）、记录级分类先行、`errors_clause`、
> pacing（8 客户端 × 500 请求、100 预热 + 400 计时、块间 1.2 s）**全部逐字不变**；不引入任何新阈值。
>
> **K13-2′（报告项：逐腿分解与杠杆；不影响判决）**：每轮必须报告
> `per_leg[arm] = {E1,E2,E3,R_leg}`、`leave_one_out[arm][estimator]`、`single_leg_driver` 与 `driver_leg`
> （定义：存在**恰好一条**腿 ℓ，使「去掉 ℓ 后该 (arm, estimator) 从 `<0.90` 变为 `≥0.90`」，且无其它腿
> 有同样效果）。这些字段只进 `checker.json.soak_attribution` 与报告，**不参与任何标签**。
>
> **K13-5′（功效必须被印刷；数字为 v2 复算/引用，见 §6.4）**：`revision_11` 必须内嵌 §6.4 的表并写明
> 「在 `legs_order` 冻结、k=4、per-leg E1 sd≈0.23 的前提下，本门在真实零效应下的**两轮非 PASS 概率
> ≈0.69–0.75**（v1 的 MC 0.686；独立复算 0.754）；真实 10% 衰减的检出 ≈0.71–0.72。
> ⇒ **soak 的 PASS 是强证据（零效应下稀有），soak 的 FAIL 不是**；任何 soak FAIL 必须在报告里标注
> 『低功效判据下的越界』，且只有当 **F 臂**越界时才可以被引用为候选回归。」

**删除的 v1 条款（逐条 + 裁决依据）**

| v1 条款 | v2 处置 | 依据 |
|---|---|---|
| **K13-3**（全部越界单元都在 C 臂 ⇒ 该轮 `NP-INSTRUMENT`） | **整条删除**；C 臂越界照冻结规则判 FAIL | R13-2/R13-3：「改判决标签归属 … 同一份证据在 rev12 下被判为 FAIL」 |
| **K13-4**（8 槽位重测 + 两次尝试并集 4+4=8 腿/臂） | **整条删除**（连同 `retry_round_and_pool`、`pooled_round_estimators`、N31/N32/N33） | R13-2：「改判决所用的样本集合」 |
| **R-2.5.b**（两次尝试 `journal_syncs` 差 >20% ⇒ 降级 `NP-INSTRUMENT`） | **整条删除**（v1 自己把它放在风险段、无条款号、无负例；核验 I-17 视其为「藏在风险段的门规则」） | 无裁决授权；且属判决语义改动 |
| **K13-2**（逐腿/leave-one-out/single_leg_driver） | **保留**，明确为**报告项** | R13-3 的保留清单 |
| **K13-5**（披露 0.68/0.56） | **重写为 K13-5′**：删除池化的 0.56，改为「0.69–0.75」区间并标注来源 | R13-2 使池化不存在 |

**说明**：删掉 K13-3/K13-4 后，soak 的判决流程与 rev12 **完全一致**（零改动）；v2 对 soak 只保留
报告项与披露（R13-3 的保留清单 + R13-6 的「A.5 一律不变」）。

### 3.6 A.6 报告口径（`report_caliber_v13`）

> **P13-1′（报告 100% 由模板 + facts 生成）**：`campaign-report.md` 不得手工编辑；必须由
> `make_report.py --facts <facts.json> --template <template.md> --out <report.md>` 生成；模板只允许固定散文与
> `{{fact:path}}` 占位符，**不得含裸数字**（日期/路径/端口/vX.Y.Z/R#/G#/rev# 除外）。checker 必须
> **重跑生成器**到临时目录并要求与包内报告**逐字节相等**（G8.2）；不等 ⇒ FAIL。
>
> **P13-2′（最小事实清单）**：v1 §2.6.2 的字段表**整体保留**（v1 写「24 个字段」为笔误，实为 21 行；
> v2 **不再给出行数**，以表为准），并**新增**四组：
> - `frame.b1[].{round, frame, band, control_syncs, case_syncs, ratios}`（来自 `checker.json.frame`）；
> - `soak_attribution.{per_leg, leave_one_out, single_leg_driver, driver_leg}`；
> - `effective_sizes.{b1_samples_per_leg.frozen, .effective, .blocks_frozen, .blocks_effective}`；
> - `conflicts[].{id, criteria_quote, implementation, disposition}`（5 条）。
>
> **P13-3′（facts 不得就地计算）**：报告层禁止任何「就地计算」；`power.*` 必须由 §6 的公式在冻结参数上重算，
> `frame.*` 必须原样读 `checker.json`，`conflicts[]` 必须原样读 `revision_11.conflicts`。
>
> **P13-4′（禁写句式）**：v1 的六个句式保留，另加三个：
> 「frame=OUT 所以未测出/不可判/需重测」、「soak 的 NP-INSTRUMENT」、「零效应下 PASS 概率很高」（后者必须
> 写成双向披露：「零效应 PASS 0.286→0.977，1.20 倍回归 power 0.747→0.970」）。
>
> **P13-5′（归因与标签分离，R13-3 要求的并列两行）**：报告首页必须分两行打印
> `GATE <gate> = <label>`（来自 `checker.json`）与
> `ATTRIBUTION: <哪个臂、哪几个单元、single_leg_driver/driver_leg、以及 C 臂自身衰减的归因>`。
> 两行不得合并成一句；`ATTRIBUTION` 不得改变 `GATE`。
>
> **P13-6′（首页五要素）**：报告首页必须固定打印
> ① `GATE`/`ATTRIBUTION` 两行；② `frame=IN/OUT`（B1 每轮）；
> ③ `EFFECTIVE SIZES: b1_samples_per_leg 60→480（blocks 3→24），frozen anchors unchanged (A1 cf1eb46a…, A2 9411e6e1…)`；
> ④ `INTERRUPTIONS: n（每槽位 ≤1、每轮 ≤5）` + 每条 PMI 的 `hmac=verified|attested` 与
> `interrupted_utc=<declared>（无落盘墙钟）`；
> ⑤ `CONFLICTS: 5（含 cursor duration 解释）`。

---

## §4 v1 §2.4 / §2.5 的收敛 diff（逐条：v1 条款 → v2 处置）

> 「删除理由」列必须能追到裁决条目。凡「保留」项，v2 不改其文字。

### 4.1 §2.4 B1

| v1 条款（行号） | v1 内容 | v2 处置 | 删除/改写理由 |
|---|---|---|---|
| §2.4.2 S13-1（727-734） | 样本 60→480；`blocks=24`；「本项是唯一被上调的数字」 | **改写为 S13-1′ + S13-1′.a/.b**：`blocks` 改为派生量；三处冻结来源交叉锚；`SIZE_KEYS` 只留一个键；显式声明两句前缀散文失效范围 | 「唯一被上调的数字」是错的（`blocks` 与三个消费点一起变），B-3 的核心；`blocks` 派生可消除独立旋钮 |
| §2.4.2 S13-2（736-742） | `meta.json` 必须新增 `frame` 块与 `block_profile` | **改写为 S13-2′**：checker 从 `metrics.json`/`raw.jsonl` 自算，producer 零改动 | 消除「声明错 ⇒ 判据错」通道；`frame` 是记录项（R13-1 保留清单只要「`frame` 计算」） |
| §2.4.2 S13-3（744-757） | 出框 ⇒ 重测 1 次 ⇒ 仍出框记 `NP-FRAME`；带与参考冻结在 `frame_spec.json` | **改写为 S13-3′ + F13-3/F13-4**：`NP-FRAME` 删除；**重测删除**；带仍记录且 `narrower_band_is_forbidden` 移到冻结期 S15 | **R13-1**：不产生 `NP-FRAME`、不参与门控；保留清单不含重测；G4.y 会带来判决后果（CheckerError），与「不产生判决后果」冲突 |
| §2.4.2 S13-4（759-764） | 阈值/估计量/bootstrap 不变 | **保留（逐字）** | R13-5/R13-6 |
| §2.4.2 S13-5（766-770） | 功效表 + 「1.10 处恒为 50%」 | **保留并加一句**：零效应 PASS 0.286→0.977 的双向披露 | 核验 I-5（99%→0.965）与 §6.3 的双向性 |
| §2.4.3 判据函数（774-819） | `frame_block` 读 `meta.frame`；`b1_round` 包装层返回 `{NP_FRAME}`；「把 `NP_FRAME` 加入 `reason_priority` 的最小元序列」 | **重写**：`frame_block` 读 `metrics.json`；删除包装层与「加入 reason_priority」整句 | **B-1**（前缀不可改）+ R13-1 |
| §2.4.4 N21…N27（821-831） | 7 条负例 | **保留 N21/N23/N24/N26/N27 的意图**；N22（缺 `frame` ⇒ NP-FRAME）删除；新增 T-B1a/b/c、T-B3a/b/c/d | N22 依赖已删除的 NP-FRAME；T-B* 是本 v2 的 BLOCKER 闭合负例 |
| §2.4.5 R-2.4.a（835-841） | 三条反证 + 收窄禁止；第 (ii) 条引用「诊断窗口 32.5」 | **保留 (i)(iii) 与「收窄禁止」；删除 (ii)**，改为「带由 rev12 的 8 条 C 腿 ±10% 外扩派生，且只在控制臂判定」 | 核验 I-7：32.5 出自已被判「不可复现」的诊断产物，不得作为证据 |
| §2.4.5 R-2.4.b（842-845） | 「m 改变估计量含义；两臂同等偏移，**比值不受影响**」 | **改写**：「m 改变**混合权重**，比值随窗口移动（rev12 同一数据：r1 全 3 块 1.2413 / 块 1–2 1.3004 / 块 0 0.9929）⇒ 比值不可与 rev12 比较，且 1.10 边界附近的方向不可预测」 | 核验 I-8：原文「不受影响」不成立 |
| §2.4.5 R-2.4.c（846-849） | 24 块 ×2 s = 46 s/腿，+12 min | **保留并更正为**：24 块 × 20 样本 ≈ 12 s 计时 + 23×2.0 s ≈ 58 s/腿；16 腿 **+14 min** | 算术更正（v1 的 46 s 是停顿和，不是腿耗时） |

### 4.2 §2.5 soak

| v1 条款（行号） | v1 内容 | v2 处置 | 理由 |
|---|---|---|---|
| §2.5.2 K13-1（870-873） | 估计量与阈值不变 | **保留（逐字）** | R13-6「A.5 … 一律不变」 |
| §2.5.2 K13-2（875-880） | per-leg / leave_one_out / single_leg_driver | **保留**，并显式标注「报告项，不影响判决」 | R13-3 保留清单 |
| §2.5.2 K13-3（882-888） | C 臂越界 ⇒ `NP-INSTRUMENT` | **整条删除** | **R13-3**（改标签归属） |
| §2.5.2 K13-4（890-895） | 重测并池化 4→8 腿/臂 | **整条删除** | **R13-2**（改样本集合） |
| §2.5.2 K13-5（897-901） | 0.68 / 0.56 / 0.91 / 0.90 | **重写为 K13-5′**：0.69–0.75（非 PASS）、0.71–0.72（δ=0.90），删 0.56 | 池化不存在；数字用区间并标注来源 |
| §2.5.3 判据函数（905-923） | `soak_round` 的 K13-3 分支 + `pooled_round_estimators` | **删除**这两个函数；`soak_round_verdict` 逐字保留；新增 `soak_attribution()`（只读） | R13-2/R13-3 |
| §2.5.4 N28…N34（927-935） | 8 条负例，其中 N31/N32/N33 依赖池化/归因判决 | **保留 N28/N29/N30/N34 的意图**（F 臂越界一律 FAIL、两臂越界 FAIL、不得改 PASS、重测上限）；**删除 N31/N32/N33**；新增 T-S1（C 臂越界 ⇒ 标签仍 FAIL、`ATTRIBUTION` 行写明 C 臂） | 池化/归因判决已删 |
| §2.5.5 R-2.5.a（939-943） | 「K13-3 是标签层面的放宽 … 必须 ratify」 | **删除该风险段**，改为「soak 无标签改动；风险只剩功效」 | K13-3 不存在 |
| §2.5.5 R-2.5.b（944-947） | 池化的不可交换性 | **删除** | 池化不存在 |
| §2.5.5 R-2.5.c（948-950） | 池化代价 0.914→0.895 | **删除**，改为「v2 不接受任何以功效换标签的变体」 | R13-2 |
| §2.5.5 R-2.5.d（951-953） | 「8 条腿是两次尝试的并集，不是一轮 8 条腿」 | **删除**（无并集）；保留一句「`x1s_legs_per_arm_per_round=4` 是冻结字面量，不得改成 8」 | R13-2 |

### 4.3 §0.4 / 其它受裁决影响的段落

| v1 位置 | v1 内容 | v2 处置 | 理由 |
|---|---|---|---|
| §0.4 第 1 项（61-63） | `NP-FRAME` 需 ratify | **改写**为「已裁决：不批准；降级为记录项（F13-1…F13-5）」 | R13-1 已裁决 |
| §0.4 第 2 项（64-65） | soak 归因 + 池化需 ratify | **改写**为「已裁决：两项均不批准；只保留报告项 K13-2′ + 披露 K13-5′」 | R13-2/R13-3 已裁决 |
| §3.3 表（1205） | B1 有效值 480（下限 240） | **保留**，加 `blocks` 派生行 | B-3 |
| §4.3 `SIZE_KEYS`（1300） | 三个键（含两个腿数键） | **只留 `b1_samples_per_leg`**；新增 `derived_blocks` 与 `literal_consumers` | 核验附注（腿数键与「腿数不动」矛盾） |
| §4.4 `frame_spec.json` + G4.y（1323-1344） | 收窄 ⇒ **G4 FAIL** | **改为冻结期 S15**（`scripts/selfcheck.py`），`frame_spec.json` 保留 | G4 FAIL ⇒ CheckerError ⇒ 有判决后果，违反 R13-1「不产生判决后果」 |
| §5.2 V-11（1425） | 「在 `frame=OUT` 的 fixture 上，`gate_mapping` 输出的 label 不是 PASS」 | **改写为**「出框轮的 label 与不带出框时**相同**；且 `checker.json.frame.b1[i].frame=="OUT"` 被记录」 | R13-1：出框不改变判决 |
| §5.2 V-12/V-13（1426-1427） | soak 归因方向 + 池化并集 | **V-12 改写**为「C 臂越界 ⇒ 标签仍 FAIL 且 `ATTRIBUTION` 指名 C 臂」；**V-13 删除** | R13-2/R13-3 |
| §5.3 R-3（1438） | 「NP 原因集只增加 `NP-FRAME` 这一个成员」 | **改写为**「NP 原因集**零新增**（8 个 id 逐字不变）」 | B-1 |
| §6.1 H2（1477-1481） | 「`frame` 门控可能被读成挑窗口」+「必须 ratify」 | **改写**：门控不存在；风险降为「记录项被误读」，缓解 = f13-5 禁写句式 + GATE/ATTRIBUTION 两行 | R13-1 |
| §6.2 攻击 2/3（1499-1510） | 「出框永不 PASS」「把 FAIL 降级为未测出」 | **改写**：「出框不改变判决 ⇒ 攻击 2/3 的前提消失」；保留「带来自上一轮窗口」的残余风险 | R13-1 |
| §6.2 结论（1521-1524） | 降级版 = 只记录 | **采纳为正文** | R13-1 逐字采纳该段 |
| §6.3 U-2（1531） | 建议 rev14 把 `x1s_legs_per_arm_per_round` 4→8 | **保留**（未闭合项，需 rev14 授权） | 不在 rev13 授权范围 |
| §6.3 U-6/U-7（1535-1536） | 前缀 pin 自施加纪律 / 参考只有 8 腿 | **保留** | 诚实披露 |
| §6.4 冲突 1–4（1542-1550） | 4 条冲突 | **保留 + 新增冲突 5（cursor duration）** | B-2 |
| §7.1 步 1（1560） | 把 §0.4 两处 ratify 写进 `H-decisions.md` | **改写**：把裁决 R13-1…R13-6 **逐字**写入 `H-decisions.md`，并把本 v2 的 §0.4 作为索引 | R13-6 的硬要求 |
| §7.2 最小改动面（1575-1591） | 14 行表 | **扩为 22 行**（见 §9.2），新增 `effective_sizes.json`、`probe_spec.json`、`frame_spec.json`、`scripts/selfcheck.py`、`scripts/make_rev13_freeze.py`、`checks/fixtures/make_campaign_rev13.py`、`gate0_byte_three_way` | 核验 I-14/§7.2 的遗漏 |
| 附录 A.4（1629-1636） | 含「仍出框记 NP-FRAME」 | **改写**为 v2 的 S13-1′…S13-5′ 摘要 | R13-1 |
| 附录 A.5（1638-1644） | 含 K13-3/K13-4 | **改写**为 K13-1′/K13-2′/K13-5′ | R13-2/R13-3 |

---

## §5 判决可达性自审表（v1 每一处可能改变标签或合入路径的地方）

> 「合入路径」= `MERGE_ALLOWED`（只有 `("PASS", [])` 才为真）。
> 结论列：**不存在**（v2 删了）/ **存在·授权**（裁决明确授权）/ **存在·收紧**（只可能增加非 PASS）。

| # | v1 位置 | 改动前的标签/路径 | v2 后 | 属用户授权范围？ |
|---:|---|---|---|---|
| 1 | §2.4 S13-3 `NP-FRAME` | FAIL → `NOT_PROVEN(NP-FRAME)` | **不存在** | 删除（R13-1） |
| 2 | §2.4 S13-3 出框重测 8 槽位 | 改变该轮样本集合（重摇窗口） | **不存在** | 删除（R13-1 保留清单不含重测；R13-2 的样本集合红线） |
| 3 | §2.4.3「把 `NP_FRAME` 加入 reason_priority」 | 需要改 A1 前缀 | **不存在** | 删除（B-1） |
| 4 | §2.5 K13-3 | soak FAIL → `NP-INSTRUMENT` | **不存在**（标签仍 FAIL） | 删除（R13-3） |
| 5 | §2.5 K13-4 | 判决样本 4 腿 → 8 腿 | **不存在** | 删除（R13-2） |
| 6 | §2.5.5 R-2.5.b | 交换性差 → `NP-INSTRUMENT` | **不存在** | 删除（无授权，且是隐藏门规则） |
| 7 | §3.3 B1 有效样本 60→480 | 零效应 PASS 0.286→0.977；1.20 倍 power 0.747→0.970；`δ=1.10` 恒 50% | **存在·双向**（合入方向变宽、检出方向收紧） | **R13-5 授权**（裁决称「收紧」；双向性由 §6.3 与附录 D-1 披露） |
| 8 | §3.3 I13-3′ 超限 ⇒ `NP-INSTRUMENT` | 某槽位「没跑」→ NP 而非 VOID | **存在·授权** | R13-4(2) 明确授权；只关闭合入、永不 PASS；且它替换的是「无结果」而非「已测结果」 |
| 9 | §2.5 G5.12（新 G5 项） | 新增 FAIL 来源（G5 FAIL ⇒ campaign FAIL） | **存在·收紧** | A.1 仪器修复（R13-6 接受） |
| 10 | §2.5 B13-5′ 期望表修正 | 移除 20 腿的**结构性假红** | **存在·修复** | 不是放宽断言：每项的计数仍被 execute 数/step 数约束（§2.2.3） |
| 11 | §2.2 B13-5′.a H1 `duration=0` | 对 A1 里 `span_accounting` 的 cursor 条款做**解释** | **存在·需确认** | 继承 rev10 的实现与实测（§8 F-5 升级；若不接受则 H1 8/8 结构性红） |
| 12 | §2.4 E13-4′ | 修掉「合法历史恒假」 | **存在·收紧**（按非空 blob 相等，两方向都堵） | A.2 仪器修复（R13-6 接受） |
| 13 | §3.2 E13-1 联合键 | rev11 的 84 条被误吸 → 现在被点名排除 | **存在·收紧** | 同上 |
| 14 | §3.2 E13-5′ 缺 freeze ⇒ NP-INSTRUMENT | 阻止「退化为旧键」的假 PASS | **存在·收紧** | 同上 |
| 15 | §3.6 G8.2/G8.3 | 报告不可复现/含裸数字 ⇒ NP-REPORTING（**只在硬 FAIL 之后**，故不会盖住 FAIL） | **存在·收紧**（只把 PASS 变 NP） | A.6 仪器修复 |
| 16 | §2.5 PMI P5′ 删 `interrupted_utc` 等值 | 一条声明值的约束变弱（只保留下界与顺序） | **存在·需确认** | R13-4(1) 的「改用其它已落盘字段」；**无落盘对照物**，见 §8 F-4 |
| 17 | §4.3 `SIZE_KEYS` 从 3 键缩到 1 键 | 允许上调的面变窄 | **不存在**（收紧） | 核验附注 |
| 18 | `byte_invariant.*.scope` 增补 X1L/X1S | 20 腿从「无断言」变为「有断言」 | **存在·收紧** | A.1 |
| 19 | §2.5 锚等式 (a)(b)(c)(d)(e) | 新增 FAIL 来源 | **存在·收紧** | A.1 |
| 20 | `NP-FRAME` 永不 PASS 的性质消失（T-B1c） | OUT 轮的 PASS 从「不可能」变为「按冻结规则」 | **存在·授权** | R13-1 直接要求；且 v1 的「永不 PASS」是未获批的语义变更 |

**结论**：v2 下**没有任何未经授权的新增放宽**。唯一在「合入方向」上变宽的是第 7 行（m↑），由 R13-5
授权且被 §6.3/附录 D-1 双向披露；第 8/16/20 行属裁决明确授权的仪器/记录层处置，均**不产生 PASS**；
第 11 行是对冻结文本的一处**解释**（继承 rev10 的既有实现），必须在冻结前获协调者确认（§8 F-5），
否则只能按字面执行并接受 H1 8/8 结构性 FAIL——二者都**不放宽**任何断言。

---

## §6 功效与样本量（D）

> 本节所有 B1 数字都是**本轮复算**（纯 Python，`math.erf`，无第三方库），命令与输出见附录 C-3；
> soak 的数字是**引用**（v1 §3.2.2 的 MC 与核验报告 §4.3/I-6 的独立 MC），本轮另用 16 条真实腿的
> E1 复算了「腿间异质占主导」这一前提（附录 C-4）。

### 6.1 B1 的模型（与 v1 同，但 sd_log 用本轮复算值）

```
CV_leg(n) = CV_leg(60) · sqrt(60/n)，CV_leg(60) = 0.168（rev12 实测，n=60 的腿内 tm10）
sd_between ≈ 0（var(residual)=0.3066 < mean(s_w²)=0.3925，χ²(12)=12.5）
CV_arm = CV_leg(n)/sqrt(k)，k=4；两臂独立 ⇒ sd_log = sqrt(2)·CV_arm
bootstrap 只有 4 个 cluster ⇒ 实测 sd_log 比理论高 10–15% ⇒ 下表统一乘 1.10（保守）
P(FAIL|δ) = 1 − Φ( (ln1.10 − lnδ)/sd_log )
P(PASS|δ) ≈ Φ( min(ln1.10, ln1.20 − 1.96·sd_log) / sd_log )
```

### 6.2 表（本轮复算；v1 的同格值在括号内，差异来自 sd_log 取整）

| m | sd_log | **P(FAIL\|δ=1)** 单轮 / 两轮 | **P(PASS\|δ=1)** 单轮 / 两轮 | power@1.15 | power@1.20 | power@1.30 | `exp(1.96·sd_log)`（CI 条款可满足性，门槛 1.20） |
|---:|---:|---|---|---|---|---|---|---|
| **60（rev12）** | 0.1307 | **0.2329 / 0.4115**（v1 0.233/0.413） | **0.2861 / 0.0819**（v1 0.285/0.081） | 0.633 | 0.747 | 0.899 | **1.2919 ⇒ 不可满足** |
| 120 | 0.0924 | 0.1512 / 0.2795 | 0.5053 / 0.2553 | 0.685 | 0.827 | 0.965 | 1.1985 ⇒ 临界可满足 |
| 240（下限） | 0.0653 | 0.0723 / 0.1394 | 0.7969 / 0.6350 | 0.752 | 0.909 | 0.995 | 1.1366 |
| **480（v2 采用）** | 0.0462 | **0.0196 / 0.0387**（v1 0.024/0.047） | **0.9765 / 0.9536**（v1 0.967/0.935） | 0.832 | **0.970** | 1.000 | 1.0948 |

尾率条款（`tail_rate(F) − tail_rate(C) ≥ +5pp` 且单侧 Fisher `p<0.05`；基线 `p_C=129/480=0.2687`）：

| m | n/臂/轮 | MDE(80%) | power @ +5pp | power @ +6.67pp（rev12 实测 Δ） |
|---:|---:|---:|---:|---:|
| 60 | 240 | 10.1pp | 0.345 | **0.501** |
| 240 | 960 | 5.0pp | 0.789 | 0.945 |
| 480 | 1,920 | 3.6pp | 0.964 | 0.998 |

### 6.3 双向披露（这是 v2 必须写进判据的一句话）

m 从 60 到 480 **不是单向的收紧**：

- **收紧方向**：`δ=1.20` 的检出 0.747 → 0.970；零效应的误判 0.233 → 0.020；尾率能测的最小效应
  10.1pp → 3.6pp。
- **变宽方向**：零效应下的 **PASS** 从 0.286 升到 0.977 —— 因为 m=60 时 CI 上界条款
  （`exp(1.96×0.1307)=1.292 > 1.20`）**几乎必然触发**，门在「合格候选」上也只能给 NP-EFFICACY；
  m=480 时该条款变成可满足（1.095 < 1.20），合入通道从「事实上不可通行」变为「可通行」。
- 因此**唯一诚实**的表述是：「m=480 修的是**判据的可操作性**（原参数下 CI 条款不可满足），
  它同时降低误判、提高检出，并让 PASS 变得可达」。裁决用「收紧」概括了前两项，第三项必须并列披露
  （附录 D-1）。

### 6.4 soak（引用 + 前提复算）

| 量 | 值 | 来源 |
|---|---|---|
| per-leg E1 sd | **0.2398**（16 腿，本轮聚合口径）；0.2322（v1/核验口径） | **本轮复算**（附录 C-4） |
| 腿内客户端抽样 SE 中位 | 0.0135 | 引用 v1 §1.3(d)（本轮未复算） |
| ⇒ 腿间真实异质占比 | ≈99.7% | 由上两行 |
| 零效应「两轮非 PASS」 | **0.686**（v1 MC）/ **0.754**（核验 MC，更保守） | 引用；v2 披露为 **0.69–0.75** |
| δ=0.90 的单轮检出 | 0.707（v1）/ 0.724（核验） | 引用；v2 披露为 **0.71–0.72** |
| δ=0.95 的单轮检出 | 0.560（v1） | 引用 |

⇒ **soak 加样本/腿无效**（E1 只用每客户端首/尾 80 条）；**加腿**是唯一结构性手段，而 `legs_order`
冻结 ⇒ rev13 只能披露（K13-5′），不能修（§8 F-1）。

### 6.5 成本

- B1：`m=480` ⇒ 24 块 × 20 样本 ≈ 12 s 计时 + 23 × 2.0 s ≈ 46 s 停顿 ≈ **58 s/腿**；16 腿 **+14 min**
  （rev12 为 ≈5.5 s/腿）。
- Gate 0-B1 重采 3 条腿 ≈ **3 min**（24 块）。
- soak：零新增（判决流程不变）。

---

## §7 冻结身份链（E）

### 7.1 v2 改动/不动的文件与字节区间

| 文件 | 动作 | 字节区间 / 说明 |
|---|---|---|
| `rev13/criteria.json` | **只在尾部追加** `revision_11` | `[0,424455)` **零字节改动**；`revision_10` 整段（含 `"revision_10":   {` 的三空格）**零字节改动**；在 `revision_10` 的收尾 `\n  }\n` 之后、根 `}` 之前插入 `,\n  "revision_11": { … }\n`；文件仍以 `\n}\n` 结尾、2 空格缩进、`json.loads` 成功、最后一个顶层键是 `revision_11` |
| `rev13/thresholds.json` / `checks/thresholds.json` | **逐字节不变** | `bf17e9a5…` / 726 行 / 26,162 B |
| `rev13/legs/plan.txt` | **逐字节不变** | `d8f35529…` / 86 行 / 3,663 B；端口 25000–25083 |
| `rev13/checks/second_impl.py` | **逐字节不变** | `591ff644…` / 482 行 |
| `rev13/legs/scripts/harness/**` | **逐字节不变** | selfcheck S8：7 个模块与源仓库逐字节相同（含 `hrana.py 38a87200…`、`runner.py 20ae53c5…`） |
| `rev13/checks/check.py` | 改 | 新增 G5.12、E13-4′、联合键、有效视图、`frame` 诊断、T-B*/T-S* 自测 |
| `rev13/legs/scripts/legrun.py` | 改 | `payload_probe` 重写；`SAMPLES`/`B1_PACING_BLOCKS` |
| `rev13/legs/scripts/check_invariants.py` | 改 | `EXPECTED_SAMPLES` B1=480 |
| `rev13/legs/scripts/aggregate.py` | 改（仅报告侧） | `byte_identity` 增 `masked_bytes`/`span` 透传；`soak_attribution`；**不得**新增 reason/gate 映射 |
| `rev13/legs/scripts/make_report.py` + `templates/campaign-report.template.md` | 改/新建 | P13-1′…P13-6′ |
| `rev13/checks/effective_sizes.json` | **新建** | §2.3.3 |
| `rev13/checks/probe_spec.json` | **新建** | §2.2.2 + §2.5.2 |
| `rev13/checks/frame_spec.json` | **新建** | §2.1.2 F13-3 |
| `rev13/checks/dryrun-expectations.json` | 改 | 增 `G5.12`、`prior_epoch_same_criteria`、`path_touch`、`b1_effective_*` |
| `rev13/checks/fixtures/make_campaign_rev13.py` | **新建**（由 rev12 派生） | 480 样本 / 24 块；G5.12 的 8 key 齐全 |
| `rev13/scripts/selfcheck.py` | 改 | S10 → `revision_11`；S11 的 `criteria_revision` 10→11；新增 S15（frame_spec + effective_sizes + literal consumers） |
| `rev13/scripts/make_rev13_freeze.py` | **新建** | 由 `make_rev12_freeze.py` 派生：定位 `"revision_11":` 行、校验 `criteria["revision_11"]["revision"]`、重建 MANIFEST/check-pins/freeze.txt/freeze.json |
| `rev13/scripts/gate0_byte_three_way.py` | **新建** | B13-4′ 的三方对拍 + body 存档 |
| `rev13/interruptions/**` | 新建（按需） | I13-5′；进 MANIFEST |
| `rev13/H-decisions.md` | **新建** | 裁决逐字件（§0.4 末）+ PMI + R-2.4.b 更正 + 冲突 5 |
| `rev13/protocol.md`、`README.md`、`gate0.md`、`adversarial.md`、`deviations.md`、`MANIFEST.sha256`、`freeze.json`、`freeze.txt`、`checks/check-pins.json` | 新建/重建 | 见 §7.3 |
| `rev12/**`、`rev12-run/**` | **零字节改动** | R-8 |

### 7.2 `criteria.json` 的追加策略与 `revision_11` 的自述要求

1. 顶层键顺序：`… revision_9, revision_10, revision_11`；`revision_11` 必须**最后一个**。
2. `revision_11.revision = 11`、`epoch = "r84-rev13"`、`supersedes_revision = 10`。
3. **不得**在 `revision_11` 里以**被引号完整包裹**的形式出现任何阈值键名（selfcheck S10 的
   `literal_hits`，判据为 `'"%s"' % name in json.dumps(block)`）。⇒ 有效样本量**只**写在
   `checks/effective_sizes.json`；正文提及一律用「第 2422–2461 行 / 第 30 项」定位。
4. `revision_11` 必须自述：本修订**零新增 `NP-*`**、**零标签归属改动**、**零样本集合改动**、
   **唯一的上调是 B1 每腿有效样本（60→480，由 `b1_60_floor` 授权）**、**其余全是仪器/报告层**。
5. `revision_11.conflicts[]` 必须是 5 条（v1 的 4 条 + cursor duration），每条含
   `{id, criteria_quote, implementation, disposition}`。
6. `revision_11.H_decisions_ref = "H-decisions.md"`（§0.4 的逐字件）。

### 7.3 `check-pins.json` 的重绑清单（**v1 漏了 3 项**）

| pin | v1 | v2 必须做的事 |
|---|---|---|
| `revision` | 12 | **13** |
| `epoch` | `r84-rev12` | **`r84-rev13`** |
| `criteria.sha256` / `.lines` / `.bytes` | rev12 值 | **重建后现算**（不得抄 v1 的任何数字：`revision_11` 的长度未定） |
| `criteria.prefix.{lines,bytes,sha256}` | `7263 / 424455 / cf1eb46a…` | **不变** |
| `thresholds` / `second_impl` / `legs.plan` | — | **不变** |
| `frozen_files["criteria.json"]` | rev12 值 | **更新** |
| **`freeze_identity_expected.merged_criteria`** | `f0fa8cf8… / 7357 / 432839` | **更新**（v1 §4.5 **漏了这一项**） |
| **`freeze_identity_expected.criteria_revision`** | `10` | **11**（v1 漏了） |
| `freeze_identity_expected.{epoch,revision,criteria_version}` | `r84-rev12 / 12 / r84-v10` | `r84-rev13 / 13 / r84-v11` |
| `freeze_identity_expected.prior_epoch_archives` | rev8/rev9 | 追加 rev12 的归档（若把 rev12 的 84 腿作为 prior epoch 引入，必须新建 `legs/_prior-epoch-r84-rev12/MANIFEST.sha256`；**若不做**，必须显式声明「rev12 的 84 腿不参与 rev13 的 epoch 普查」并给出理由——**二选一，不得静默**） |
| 新增 pin：`effective_sizes` / `probe_spec` / `frame_spec` / `interruptions` / `gate0_byte_bodies` | — | 各 `{path, sha256, lines, bytes}` |
| `r83_criteria` pin | 存在 | **保留**（但 `--r83-root` 的可用性属 §8 F-8 的处置表） |

### 7.4 `freeze.txt` 的块格式（沿用 rev12 的两段式）

```text
<第一段：name=value 机器块，一行一个 token，注释只用 "# 行" 或 "key: value" 行>
title: 本地租约撤销的决策关键子集（rev13：判据修订轮；五条 BLOCKER 闭合 + 两处语义放宽删除）
kind: 判据修订轮（仪器修复 + NP 零新增 + B1 有效样本上调）
round=r84
epoch=r84-rev13
revision=13
criteria_revision=11
criteria_version=r84-v11
branch=<现算>
base_commit=<现算>
candidate_commit=<现算>
candidate_parent=<现算>
supersedes_revision=12
supersedes_freeze_sha256=2bdbda18c3e4a83fee3ffbc7e91af06db24478053164a35f223c917adf9966ef
supersedes_freeze_commit=068b66e20100697aa5250fac876071bed7241121
supersedes_package_commit=e1cf61d9e1529d454544fa26335dc8063e3ad35e
supersedes_measurement_legs=0
# revision_reason: rev12 判 close-with-FAIL（B1/soak 真实 + G5.7/G6.17 仪器）；rev13 只修仪器与功效，重判据不重判历史。
frozen_at_utc=<现算，必须 <= 第一条腿的 start_utc>
freeze_commit=<现算>
package_commit=<第一条腿之前写入>
identity_model=content_commit+package_commit
freeze_tag_object=absent
criteria_sha256=<现算>
criteria_commit=<= freeze_commit>
freeze_tree=<现算>
protocol_sha256=<现算>
frozen_before_any_leg_of_epoch=true
frozen_before_any_r84_leg=false
measurement_legs_at_freeze=0
measurement_legs_at_freeze_prior_epochs=<现算；若 rev12 未归档则写 47 并注明「rev12 不计入」>
campaign_legs=84
criteria_lines=<现算>
criteria_bytes=<现算>
criteria_prefix_lines=7263
criteria_prefix_bytes=424455
criteria_prefix_sha256=cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e
criteria_threshold_lines=2422-2461
criteria_threshold_sha256=9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff
criteria_threshold_bytes=1246
np_reason_count=8
np_reason_set_unchanged=true
effective_sizes=checks/effective_sizes.json
effective_sizes_sha256=<现算>
effective_b1_samples_per_leg=480
effective_b1_blocks_per_leg=24
frame_spec=checks/frame_spec.json
frame_spec_sha256=<现算>
probe_spec=checks/probe_spec.json
probe_spec_sha256=<现算>
h_decisions_sha256=<现算>
revision_10_unchanged=true
revision_11_is_last_key=true
ledger_append_only=true
legs_LEDGER_rows_at_freeze=0
...（drivers/harness/gate0 与 rev12 同形的其余行）
<第二段：内容文件的 sha256/lines/bytes，一律现算>
```

> **注**：`criteria_threshold_bytes=1246`（不是 1,240，见 §1.1）。`freeze.txt` 的每个 `name=value` 必须是
> **单 token**（`selfcheck.py` 的 S11 会断言 `value == value.split()[0]`）。

### 7.5 Gate 0 的继承与重采（冻结前置）

| Gate 0 | rev13 处置 | 理由 |
|---|---|---|
| Gate 0-B1 | **必须重采 3 条腿（24 块 / 23 停顿）** | `blocks` 由 3→24，旧证据的停顿数=2 与新派生不符 |
| Gate 0-BYTE | **必须重采**，且必须跑 B13-4′ 的三方对拍 + body 存档 + H1 witness | 新门 G5.12 的锚与三态都以它为前置 |
| Gate 0-X1 | **可继承 rev12**，但必须写 `INHERITANCE.json`（源 epoch / 源 package_commit / 字节相同证明） | X1 判据与仪器零改动；与 rev12 继承 rev10 的做法同形 |
| Gate 0-REAL bodies | **可继承**（criteria 的 `byte_invariant` 字节未变），同样写 `INHERITANCE.json` | 同上 |

### 7.6 冻结后的自检项（全部必须在冻结提交里跑并留证）

1. **A1/A2/A3**：`sha256(criteria[:424455]) == cf1eb46a…`、`sha256(join(lines[2421:2461])+LF) == 9411e6e1…`
   且 `len == 1246`、`sha256(plan.txt) == d8f35529…`。
2. **P-3**（`revision_10` 未动）：从字节 424,455 到 `revision_10` 收尾 `}` 的区间 sha256 == rev12 的同一区间。
3. **P-4/P-5**：`list(json.load())[-1] == "revision_11"`；S10 的 `literal_hits == []`（判据指针改为 `revision_11`）。
4. **check-pins 重绑**：§7.3 的 11 行全部更新；S4（`pins["criteria"]["lines"]`）、S10、S11、S12 全绿。
5. **身份回环**（S11）：`freeze.txt` 解析出的 `criteria_sha256` / `criteria_commit` / `freeze_tree` /
   `protocol_sha256` / `freeze_tag_object` 与 `freeze.json` / `check-pins.json` / **活内容文件现算值**逐项相等；
   `freeze_commit == criteria_commit`；`freeze_tag_object == "absent"`（三处）。
6. **MANIFEST 覆盖**（S12）：数据行集合 == 包内应覆盖的文件集合（**81 行文件 / 73+ 数据行**，行数会随新文件增加）；
   `legs/LEDGER.jsonl` 与 `legs/<leg>/**` 仍不入 manifest。
7. **S15**（新）：`effective_sizes` 的 `frozen_threshold_block.sha256/bytes` 正确、override 只含
   `b1_samples_per_leg`、`direction=="increase"`、`effective > frozen`、`effective % 20 == 0`、
   `derived_blocks == effective//20 == 24`、`frozen_blocks*20 == 60`、`expected_blocks` 与 3 处冻结来源一致；
   `frame_spec.band` ⊇ `[floor(0.9*36), ceil(1.1*53)]`、`scope=="control_arm_only"`、`reference` 8 值一致；
   literal-consumer 审计零遗漏；`np_reason_count==8` 且与 `NP_IDS` 集合相等。
8. **`--dry-run` 的两戳**：84 条 `r84-leg:` 消息逐条打印 `criteria_sha16` 与 `freeze=`（E13-1 的机械前提）。
9. **`reproduction` 命令可执行性**：`freeze.json.reproduction[]` 的每条命令必须**现跑一次**并把
   `{cmd, exit_code, stdout_sha256}` 写进 `freeze.json.reproduction_runs[]`；任何依赖不存在路径
   （例如 `/private/tmp/r83-construction/wt`）的命令必须替换或标注 `skipped_with_reason`
   （§8 F-8(a)）。
10. **冻结后不可变**：`criteria.json` 前缀、40 行阈值、`thresholds.json`、`plan.txt`、`harness/**`、
    `second_impl.py` 的任何改动都属于**新纪元**，不得在 rev13 内进行。

---

## §8 未闭合项与需裁决项（F）——单列，不埋正文

| # | 项 | 事实 | 影响 | 需要谁 | 若裁决为「否」的后果 |
|---:|---|---|---|---|---|
| **F-1** | soak 的功效不可修 | per-leg E1 sd≈0.23、腿内 SE 0.0135 ⇒ 99.7% 方差在腿间；k=4 冻结 ⇒ 零效应两轮非 PASS 0.69–0.75，δ=0.90 检出 0.71–0.72 | soak 的 FAIL 不构成「候选回归」的证据（除非 F 臂越界）；PASS 稀有 | 建议 **rev14** 重新考虑 `x1s_legs_per_arm_per_round: 4→8`（需改冻结字面量，超出 rev13 授权） | rev13 只能披露（K13-5′），不得声称已修好 soak |
| **F-2** | `δ=1.10` 的判决恒为 50% | 点估计 + 固定边距判据的定义性后果（`ln1.10−ln1.10=0`） | 边界候选的判决等价于掷硬币 | 需在**判据文本**里承认（S13-5′ 已写）；若协调者要求「边界可判」，必须换判据（等价于改估计量/阈值 ⇒ **超出 rev13**） | rev13 只能声明「不能用本门宣称候选满足/不满足 ≤1.10」 |
| **F-3** | `m` 改变 B1 比值的**窗口含义** | 同一份 rev12 数据：r1 全 3 块 1.2413 / 块 1–2 1.3004 / 块 0 0.9929（块 0 系统性最快：均值 1.885 ms vs 4.45/4.57） | rev13 的 B1 比值**不可与 rev12 比较**；1.10 边界附近的方向不可预测；`b1_pacing.semantics_unchanged`（「4 腿 x 60 timed」）与 `wall_clock`（「+64 s」）两句前缀散文在 m=480 下过期 | 协调者确认「这两句只描述 rev9 取值、不是上限」（§2.3.2 S13-1′.b 已按此写） | 若不确认，只能降级 m=60（§2.3.6），B1 重新变成「CI 条款不可满足」的死门 |
| **F-4** | PMI 的 `interrupted_utc` 无落盘墙钟 | `launch.json` / `launcher-stop.json` / `launcher-terminal.json` 都不含墙钟；只有 `launcher-startup-attempt.created_at` 与 `audit/events.json.timestamp_ms`；rev12 的手写 `started_utc` 比落盘值早 **42 s** | P5′ 的 `started_utc` 可严格判定；`interrupted_utc` 只能「声明 + 下界」 | 协调者确认 R13-4(1) 的「改用其它已落盘字段」成立，并接受 `interrupted_utc` **不做等值断言** | 若要求等值断言，则 **PMI 条款作废**（R13-4 的原文允许「该条款作废」），rev13 遇中断只能请示 |
| **F-5** | cursor duration span 的冻结文本冲突 | `span_accounting.occurrence_rule.query_duration_ms.cursor`＝「每 step 1 个」；`span_accounting.check`＝「cursor 为 step 数」；实测 8 腿 × 20 样本 **0 个 duration、1 个 baton**；`check.py:3425-3432`（rev10）已改成「duration 期望 none」 | 若按字面执行 B13-5′，H1 **8/8 结构性 FAIL**（对一个非缺陷）；若按实测（0 duration），则是对 A1 文本的一处解释 | 协调者**确认该解释**（与 rev10/11/12 的实现一致），并在 `H-decisions.md` 与 `deviations.md` 登记 | 若否认该解释，H1 门恒红、campaign 不可能 PASS；rev13 不能自行改 A1 文本 |
| **F-6** | `payload_probe` 只采 3 个样本 | `comparisons=3 >= 2` 满足 `gate_rule[1]`，但不足以发现低频漂移（例如 1/20 的 run-dependent 字段） | 极低频漂移可能漏检 | 若要提高必须改 `gate_rule` 的 `comparisons` 门槛（判据变更）⇒ **rev13 不做** | 登记为已知限制 |
| **F-7** | H1 的 20 MB body 不入包 | 只能存 `h1-witness.json`（三份 sha + baton 偏移 + 首尾 4 KiB） | 未来若要离线重跑三方对拍，H1 缺 body | 可接受（campaign 期由 B13-3′(a)(b)(c)(d) 逐腿覆盖） | 若要求存档，包体 +≈165 MB（8 腿 × 20.6 MB 不现实；单 key 20.6 MB 可行） |
| **F-8** | rev12 包复验的 8 条非阻断项 | 本设计**无法**逐条复核（其中 4 条可在 rev12 里定位）：(a) `freeze.json.reproduction` 有命令依赖 `/private/tmp/r83-construction/wt`（外部路径）⇒ 从仓库克隆不可执行；(b) `aggregate.py:1613 _total_block` 的 `_np_gate()` 兜底会级联 7 门 NP；(c) `checks/fixtures/v18` 的 `check_matrix` 依赖 r83 工作树；(d) `--frame dryrun` 的 A/B 轴不钉最终 verdict | 若照抄进 rev13，缺陷会**带入新纪元** | 实现者必须在 §9 的「冻结前置清单」里给每条一个**处置**（修 / 不修 + 理由），并进 `deviations.md` | v2 **不声称**已修；只要求「不得零命中」（核验 I-16 的问题） |
| **F-9** | `m=120` 的 CI 条款只在临界点可满足 | `exp(1.96×0.0924)=1.1985 ≤ 1.20`，余量 0.13% | 若把 480 降级到 120，CI 条款会因 bootstrap 放大而随机不可满足 | 若启用 §2.3.6 的降级路径，**只允许 240 或 480**，不允许 120 | 否则 B1 会重新变成死门 |
| **F-10** | 容量 / SLA / 公平性 | rev13 仍是单机单窗口受控对比 | 不构成容量或 SLA 证明 | — | 报告不得引用 rev13 作容量结论 |
| **F-11** | 崩溃恢复 / 真实掉电 | 不在本轮范围（R37 已登记） | — | — | — |
| **F-12** | rev12 的 84 腿是否进 rev13 的 epoch 普查 | 二选一：新建 `legs/_prior-epoch-r84-rev12/MANIFEST.sha256`，或显式声明「不计入」 | 影响 `measurement_legs_at_freeze_prior_epochs` 与 `prior_epoch_archives` | 实现者在 §9 步 2 决定并留证 | 不得静默（S12/S11 会因 pin 与事实不符而红） |

### 8.0 与裁决的关系（R13-6 的「写入 `H-decisions.md` 或设计 §8.0」）

本节即 §8.0。**冻结前**必须把 §0.4 的六段裁决**逐字**拷进 `rev13/H-decisions.md`，并在该文件里追加：

1. F-3/F-4/F-5 三条的**确认记录**（谁确认、何时、原文）；
2. `R-2.4.b` 的更正（§4.1 末行）；
3. 冲突 5 的登记；
4. 本 v2 的 sha256（设计件的身份）。

---

## §9 实施顺序与最小改动面

### 9.1 顺序（每步都有独立可验证的产物）

| 步 | 动作 | 产物 | 验证 |
|---:|---|---|---|
| 1 | 建 `rev13/` 骨架（只复制 rev12 的冻结件，**不含** `legs/<leg>/**` 与 `rev12-run/**`）；写 `H-decisions.md`（裁决逐字 + F-3/F-4/F-5 确认） | 包骨架 + H-decisions | §0.4 末、§8.0 |
| 2 | 追加 `revision_11`（只做文本追加） | `criteria.json` | P-1…P-5、S10 |
| 3 | 新建 `effective_sizes.json` / `probe_spec.json` / `frame_spec.json` | 三个 JSON | S15、G4.x 等价守卫 |
| 4 | 改 `legrun.py`（B13-1′…B13-3′；`SAMPLES`/`B1_PACING_BLOCKS`） | producer | T-B5a…f、T-B3a |
| 5 | 改 `check_invariants.py`（B1=480） | producer 自检 | T-B3b |
| 6 | 改 `check.py`（G5.12、E13-4′、联合键、有效视图、`frame` 诊断） | checker | T-B1…T-B5 全表 |
| 7 | 改 `aggregate.py`（`byte_identity` 透传、`soak_attribution`、`frame`/`power` 由公式重算） | producer | 声明-复算一致（G3.7） |
| 8 | 改 `make_report.py` + 模板（P13-1′…P13-6′） | 报告层 | G8.2/G8.3、P13-5′ |
| 9 | 补 `--self-test` / `--self-check-mutation` / `--mutation-matrix` 的新用例 | checker 自测 | §10.2 |
| 10 | **重采 Gate 0-B1（24 块）+ Gate 0-BYTE（三方对拍 + body）**；写 `gate0/**` 与 `INHERITANCE.json` | Gate 0 证据 | §7.5 |
| 11 | `--dry-run`（84 条消息两戳逐条核对）+ `reproduction` 逐条现跑 | dry-run 日志 + `reproduction_runs` | §7.6-8/9 |
| 12 | 生成 MANIFEST / freeze.txt / freeze.json / check-pins；**先提交冻结，再跑第一条腿** | 冻结提交 | §7.6 全表 |

### 9.2 最小改动面（**22 行**，含 v1 漏掉的 7 项）

| # | 文件 | 动作 | 规模 |
|---:|---|---|---|
| 1 | `criteria.json` | 追加 `revision_11`（~10 个块） | +120…160 行 |
| 2 | `checks/effective_sizes.json` | 新建 | ~50 行 |
| 3 | `checks/probe_spec.json` | 新建 | ~60 行 |
| 4 | `checks/frame_spec.json` | 新建 | ~25 行 |
| 5 | `checks/check.py` | G5.12 / E13-4′ / 联合键 / 有效视图 / frame / 自测 | ~600…800 行 |
| 6 | `checks/second_impl.py` | **不改**（`591ff644…`） | 0 |
| 7 | `checks/dryrun-expectations.json` | 4 组验收项 | ~10 行 |
| 8 | `checks/fixtures/make_campaign_rev13.py` | 新建（480/24 + 8 key） | ~900 行（由 rev12 派生） |
| 9 | **`checks/fixtures/v18/**`** | 新增 G5.12/G6.21 形状（v1 漏） | 小 |
| 10 | `legs/scripts/legrun.py` | probe 重写 + SAMPLES/PACING | ~120 行 |
| 11 | `legs/scripts/check_invariants.py` | `EXPECTED_SAMPLES` | 1 行 |
| 12 | `legs/scripts/aggregate.py` | byte_identity / soak_attribution / power / frame | ~200 行 |
| 13 | `legs/scripts/r84_campaign.py` | PMI 声明与证据归档（I13-5′）、`--dry-run` 两戳 | ~150 行 |
| 14 | `legs/scripts/make_report.py` + `templates/campaign-report.template.md` | 模板化 | ~250 + ~150 行 |
| 15 | **`scripts/selfcheck.py`** | S10/S11 改 revision_11；新增 S15（v1 漏） | ~80 行 |
| 16 | **`scripts/make_rev13_freeze.py`** | 新建（v1 漏；rev12 是 `make_rev12_freeze.py`） | ~800 行（派生） |
| 17 | **`scripts/gate0_byte_three_way.py`** | 新建（B13-4′，v1 漏） | ~150 行 |
| 18 | `checks/check-pins.json` | 11 项重绑 + 5 个新 pin | 小 |
| 19 | `MANIFEST.sha256` / `freeze.json` / `freeze.txt` | 重建 | 中 |
| 20 | `H-decisions.md` | 新建（裁决逐字） | ~120 行 |
| 21 | `protocol.md` / `README.md` / `gate0.md` / `adversarial.md` / `deviations.md` | 新建 | 中 |
| 22 | `legs/plan.txt` / `thresholds.json` / `checks/thresholds.json` / `legs/scripts/harness/**` | **不改** | 0 |

### 9.3 三条「不得静默」的实施规则

1. **literal-consumer 审计**（§2.3.3）：`check.py` 里任何冻结符号的新出现必须登记，否则冻结期红。
2. **probe_spec 的 key 集合必须 = plan.txt 的 key 集合**（8 个）且腿数 84；否则冻结期红。
3. **`reproduction_runs` 必须逐条有 exit_code**；`skipped_with_reason` 不得超过 1 条（F-8(a)）。

---

## §10 验证标准 v2（未来独立验证者按此判 PASS/FAIL）

### 10.1 包级（P 系列）

| ID | 断言 |
|---|---|
| P-1 | `sha256(criteria[:424455]) == cf1eb46a…` |
| P-2 | `sha256(join(lines[2421:2461])+LF) == 9411e6e1…` **且 `len == 1246`** |
| P-3 | 字节 424,455→`revision_10` 收尾 `}` 的区间 sha256 == rev12 的同一区间 |
| P-4 | 最后一个顶层键 == `revision_11`；`revision==11`、`supersedes_revision==10` |
| P-5 | S10 的 `literal_hits == []`（指针为 `revision_11`） |
| P-6 | `thresholds.json`（= `checks/thresholds.json`）逐字节 `bf17e9a5…` |
| P-7 | `plan.txt` 逐字节 `d8f35529…`；86 行；端口 25000–25083 |
| P-8 | `effective_sizes`：只 1 个 override、`increase`、严格更大、三处冻结来源一致、`derived_blocks` 与派生式一致、`%20==0` |
| P-9 | `frame_spec.band` ⊇ 派生区间、`scope=="control_arm_only"`、8 个参考值一致 |
| P-10 | `second_impl.py` 逐字节 `591ff644…` |
| P-11 | S8：harness 7 个模块与源仓库逐字节相同 |
| P-12 | MANIFEST 覆盖全部新件（S12）；行数现算，不得抄旧值 |
| **P-13** | **`np_reason_count == 8` 且集合与 rev12 逐字相同；`criteria` 的 rev12→rev13 新增字节不含新 `NP-*`** |
| **P-14** | `probe_spec` 的 key 集合 == plan.txt 的 8 个 key；腿数 84 |
| **P-15** | `H-decisions.md` 含 R13-1…R13-6 的逐字六段（可机检：对每段取 12 字窗口做子串匹配） |
| **P-16** | `freeze.json.reproduction_runs[]` 长度 == `reproduction[]` 长度，每条有 `exit_code`，`skipped_with_reason ≤ 1` |

### 10.2 仪器级（V 系列）

| ID | 断言 | 怎么验 |
|---|---|---|
| V-1 | G5.7 修复生效 | B13-6′ 的 (a)–(d) 全 PASS；(d) 回退后 (a) 转红 |
| V-2 | probe 与 harness 同源 | 同一 body 上 `payload_probe` 与 `runner` 的 `masked_sha256` **逐字节相同** |
| V-3 | 期望 span 表正确 | T-B2a（84/84）、T-B2b（多 step）、T-B3 无关 |
| V-4 | G6.17 联合键 | N6/N7/N8（前一纪元被排除且被点名）全 PASS |
| V-5 | E13-4′ | T-B4a（真实历史 84+1）PASS；T-B4b/c/d/e/f 全 FAIL |
| V-6 | 不回退旧键 | 缺 `freeze_commit` ⇒ **NP-INSTRUMENT**，不得 PASS（E13-5′ 的显式早退） |
| V-7 | PMI 五谓词 | T-PMI：有 raw 冒充 PMI 红；有测量动作红；手写时间红（**用 rev12 的 17:59:00 vs 落盘 17:59:42**）；走 void 红；两次中断红；证据缺失红；合法形状 PASS |
| V-8 | PMI 不产生 void | `sum(rerun_index) == #r84-void:`（G6.14），interruptions 不计入 |
| V-9 | 运行点由 checker 自算 | 抽样 4 条 B1 腿，`checker.json.frame.*.journal_syncs_per_leg` 与独立重算的 `metrics.json` 差 **== 0** |
| V-10 | 入框判定只读 C 臂 | 把某条 F 腿的 syncs 改成 70，`frame` 仍为 `IN` |
| V-11 | **出框不改变判决** | 同一条腿在带内/带外两种 `syncs` 下，`gate_mapping` 的 label **相同**；且 `frame=="OUT"` 被记录 |
| V-12 | **soak 归因不改变标签** | C 臂越界 + F 臂全过 ⇒ label `FAIL`，`ATTRIBUTION` 行指名 C 臂与 `single_leg_driver` |
| V-13 | **无池化** | `checker.json` 与 `perf-results.json` 里**不存在** `pooled`/`retry_round_and_pool` 字段（grep 零命中） |
| V-14 | 报告可复现 | 重跑生成器逐字节相等（G8.2） |
| V-15 | 无裸数字 | G8.3 零命中 |
| V-16 | 功效可重算 | 用 §6 的公式与 `effective_sizes` 重算 §6.2 的行，与判据内嵌表逐格相等（±0.01） |
| **V-17** | **literal-consumer 审计** | 新增一处消费未登记 ⇒ 冻结期 FAIL |
| **V-18** | **三方对拍** | Gate 0-BYTE 的 `three-way.json`：8 个 key 的三份 sha/计数全相等；H1 witness 齐全 |

### 10.3 「无放宽」扫描（R 系列）

| ID | 断言 |
|---|---|
| R-1 | 40 条阈值字面量逐字不变（P-2）；`thresholds.json` 逐字节不变（P-6） |
| R-2 | 每个门/规则的 `FAIL_cond` 只增不减；`PASS_cond` 不减 |
| R-3 | **`NP-*` 集合零新增**（8 个）；`reason_priority` / `gate_reason_closure` / 门对象逐字不变 |
| R-4 | `legs_order`、腿数（84）、端口（25000–25083）、每臂每轮腿数（B1 4 / X1S 4）全部不变 |
| R-5 | `rerun_layout.budget`（2/3）与 `commit_prefix` 三种不变 |
| R-6 | 任何 override 都是 `increase` 且整数严格变大；`SIZE_KEYS` 只含 `b1_samples_per_leg` |
| R-7 | 报告中没有「FAIL 记为 PASS」「NP 视为通过」「槽位耗尽 PASS」「把 X 臂衰减写成候选回归」「frame=OUT 所以未测出」 |
| R-8 | `rev12/`、`rev12-run/` 的所有字节与冻结值相同 |
| **R-9** | **soak 的判决函数逐字未改**（`soak_round_verdict` 与 rev12 逐字节相同） |
| **R-10** | **`B1` 的阈值表与 `tm10` 定义逐字未改**；改的只有「有效样本量」 |

### 10.4 独立验证者必须自己重算的八个数（不得引用执行者报告）

1. B1 的 `tm10/p50/p75/tail` 两轮比值（`raw.jsonl` 的 `phase=="timed"`）。
2. B1 的 `journal_syncs/腿`（`metrics.json` 的 before/after 差）与**出框判定**。
3. soak 的 E1/E2/E3/R_round（E3 必须用「跨 4 腿前 3 / 后 3 块共 12 块」池化口径）。
4. `criteria.json` 前缀（424,455 B）与 40 行（1,246 B）的 sha256。
5. `sum(rerun_index)` 与 first-parent 上的 `r84-void:` 条数。
6. 每条 PMI 的五个谓词（P1–P5′），特别是 `started_utc` 与 `launcher-startup-attempt.created_at` 的**逐字相等**。
7. **probe × raw 锚**：每腿 probe 的 `masked_sha256`/`masked_bytes` 与锚键 raw 的参考值。
8. **E13-4′** 的 `material`（84）与 `empty`（1，`04ccf49c`，0 字节）。

### 10.5 「可以开跑」的冻结前置（全部满足）

- P-1…P-16 全 PASS；
- V-1…V-18 全 PASS（`--self-test`、`--crosscheck`、`--self-check-mutation` 三件都跑）；
- Gate 0-B1 **重采**（24 块）+ Gate 0-BYTE **重采**（三方对拍）+ Gate 0-X1/REAL 的 `INHERITANCE.json`；
- `--dry-run` 的 84 条消息两戳逐条核对；
- R-1…R-10 全 PASS；
- `frame_spec.reference` 与 rev12 的 8 条 C 腿重算值一致；
- `H-decisions.md` 的 F-3/F-4/F-5 确认记录齐全。

---

## 附录 A：规范性格言 v2（每条一段，可直接实现）

```text
A.1′ G5.7（掩码与探针）
     payload_probe 的掩码必须调用 harness 的 hrana.mask_response 并以 masked 字节直接取 sha256
     （不得加长度前缀、不得另写掩码）；MASK_SPEC_ID 从 issue28.runner 导入；每采样必须记录
     status/bytes/masked_bytes/masked_sha256/mask_spec_id/span_count/span_keys 七项，顶层
     mask_declared 必须等于冻结的掩码集合；每个采样必须与锚键 raw.jsonl 的唯一参考值满足五个等式
     （sha / masked_bytes / span_count / span_keys 多重集 / mask_spec_id），无 raw 行的 key 由
     probe_spec.anchor_key 指向同形状的锚键；span 期望按 (scenario,protocol) 预登记八项，
     cursor 期望 duration=0、baton=1；同一份落盘 body 上 hrana / check.py / second_impl 三方必须给出
     相同的 sha 与 span 计数；任何 incomplete 采样不得读成 true；自检必须让「加 8 字节前缀」转红。

A.2′ G6.17（纪元键）
     一条 r84-leg:/r84-void: 提交属于本纪元当且仅当它同时声明本纪元 criteria_sha16 与 freeze=40 位；
     criteria 相同 freeze 不同者必须被点名排除，freeze 相同 criteria 不同者仍记 conflict⇒FAIL；
     路径触达交叉核对必须按 blob 是否为空分两类，要求「写入过真实行」的集合与本纪元腿提交集合
     严格相等，空 blob 创建至多 1 条且必须是冻结提交的祖先并早于第一条腿；freeze_commit 缺失时
     显式早退 NP-INSTRUMENT，不得退化为只用 criteria_sha16；三条原断言逐字保留。

A.3′ PMI（预测量中断）
     指某槽位某次尝试在任何计时样本被记录前被外部终止；不是 void、不是 FAIL、不消耗重跑预算、
     不写 r84-void:、不改变 rerun_index。五项合取：腿目录文件数 0（字段+重算+git 索引+LEDGER 四者一致）、
     审计存在且测量动作 {statement,cursor_start,cursor_fetch} 计数 0、launcher-stop 为
     clean+terminal_proof_written+unresolved_operations=false+四子进程退出码 0+带 mac、
     rerun_index==len(void_attempts) 且无 void 目录且无 r84-void: 提交、声明文件存在且 started_utc
     逐字等于 launcher-startup-attempt.created_at（并与首条审计时间戳相差≤5 s）、interrupted_utc
     只要求不早于任何已记录动作并标注「无落盘墙钟」。禁止 mtime。每槽位≤1、每轮≤5，超出记 NP-INSTRUMENT；
     带 raw.jsonl 的尝试永不适用。

A.4′ B1（功效与运行点）
     B1 每腿计时样本的有效值只上调（60→480，下限 240），块大小 20、块间 2.0 s、预热 1 不变，
     legs_order 与每臂每轮 4 腿不变；blocks 是 effective_samples//block_samples 的派生量（24），
     不得作为独立 override；冻结字面量与三类冻结来源必须交叉一致；运行点与 block_profile 由 checker
     从 metrics.json 与 raw.jsonl 自算并只写入 checker.json.frame，不参与任何门控；入框带 [32,59]
     只在控制臂判定、不得收窄、出框轮照常判决并原样打印比值、不得重测；阈值/估计量/判定量全不变；
     必须内嵌功效表并同时披露「零效应 PASS 0.286→0.977」。

A.5′ soak（功效）
     E1/E2/E3 定义、窗口、0.90 门槛、两臂判定、pacing 一律不变；每轮必须报告逐腿 E1/E2/E3、
     leave-one-out 与 single_leg_driver/driver_leg（报告项，不影响判决）；不得有任何
     「C 臂越界 ⇒ NP」「重测并池化」「交换性差 ⇒ NP」条款；判据必须内嵌功效披露并写明
     「soak PASS 是强证据、soak FAIL 不是（除非 F 臂越界）」；报告首页必须并列 GATE 与 ATTRIBUTION。

A.6′ 报告口径
     campaign-report.md 必须由 make_report.py 以「模板+facts」生成，checker 重跑生成器要求逐字节相等；
     模板只允许固定散文与 {{fact:path}}、不得含裸数字；facts 必须含 frame/soak_attribution/
     effective_sizes/conflicts 四组；首页固定打印 GATE、ATTRIBUTION、frame、EFFECTIVE SIZES、
     INTERRUPTIONS、CONFLICTS 五要素；禁止把 ATTRIBUTION 合并进 GATE。
```

---

## 附录 B：v1 → v2 条款索引（供核验者逐条比对）

| v1 条款 | v2 条款 | 位置 |
|---|---|---|
| B13-1 | B13-1′ | §2.5.2 |
| B13-2 | B13-2′ | §2.5.2 |
| B13-3 | B13-3′（跨产物锚）+ B13-4′（三方对拍） | §2.5.2 |
| B13-4 | B13-4′（改名：三态语义移到 B13-8） | §2.5.2、§3.1 |
| B13-5 | B13-5′（八项期望表 + cursor=0 duration） | §2.2.2 |
| B13-6 | B13-6′（四类变异） | §2.5.2 |
| （无） | B13-0（fail-closed）、B13-7′（scope 增补）、B13-8（三态不变） | §3.1 |
| E13-1…E13-3 | 逐字保留 | §3.2 |
| E13-4 | E13-4′（空 blob 过滤后的集合相等） | §2.4.2 |
| E13-5 | E13-5′（显式早退） | §3.2 |
| E13-6 | 逐字保留 | §3.2 |
| I13-1…I13-4 | I13-1′…I13-4′（P1/P2/P5 改写） | §3.3 |
| I13-5 | I13-5′（+`launcher-startup-attempt.json`、`PROVENANCE.json`、剪裁 99 MB） | §3.3 |
| I13-6 | I13-6′ | §3.3 |
| S13-1 | S13-1′ + S13-1′.a/.b | §2.3.2 |
| S13-2 | S13-2′（checker 自算） | §2.1.2 F13-2 |
| S13-3 | S13-3′（记录项，无 NP、无重测） | §2.1.2 F13-3/F13-4 |
| S13-4 | 逐字保留 | §2.3.2 |
| S13-5 | S13-5′（+双向披露） | §2.3.2 |
| K13-1 | K13-1′ | §3.5 |
| K13-2 | K13-2′（报告项） | §3.5 |
| K13-3 | **删除** | §3.5 删除表 |
| K13-4 | **删除** | §3.5 删除表 |
| K13-5 | K13-5′ | §3.5 |
| P13-1…P13-5 | P13-1′…P13-5′ + P13-6′ | §3.6 |
| §4.3 `SIZE_KEYS` 三键 | 一键 + `derived_blocks` + `literal_consumers` | §2.3.3 |
| §4.4 G4.y | 冻结期 S15 | §7.6-7 |
| §5.2 V-11/V-12/V-13 | V-11′/V-12′/V-13 删除 | §10.2 |
| §5.3 R-3 | R-3（NP 零新增） | §10.3 |

---

## 附录 C：本轮实际执行的复算命令与输出摘要

> 全部只读；python 一律 `PYTHONDONTWRITEBYTECODE=1 python3 -B`；cwd 不在任何 `rev*` 目录内；
> `rev12/` 下 `__pycache__`/`.pyc` 计数保持 0（见 C-6）。

### C-1 A1 / A2 / plan / 阈值块

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import hashlib
b=open('<rev12>/criteria.json','rb').read()
print(len(b), hashlib.sha256(b).hexdigest(), b.count(b'\n'))
print(hashlib.sha256(b[:424455]).hexdigest(), b[:424455].count(b'\n'), b[424440:424470])
lines=b.split(b'\n'); seg=b'\n'.join(lines[2421:2461])+b'\n'
print(hashlib.sha256(seg).hexdigest(), len(seg))
print(hashlib.sha256(b'\n'.join(lines[2421:2461])).hexdigest())"
```

输出摘要：

```text
432839 f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff 7357
cf1eb46ad4cffa8b0e50589450bc79e62e7d8269a0542c53684adf304218d81e 7263 b'...\xe7\x9a\x84\xe8\xb5\xb7\xe7\x82\xb9"\n  }\n,\n  "revision_1'
9411e6e163026439aa3ad297aefcc6bd094685f21b3fff39b3cbbd50bf36b5ff 1246
6d295a836f87fa9df9132cfd7e0f7eee87d46bfce151fa77f22898adafb5978f
```

### C-2 关键符号的字节偏移（B-1 的前提）

```text
"reason_priority"      count=1 offsets=[141454]    all<424455 True
"gate_reason_closure"  count=1 offsets=[141857]    all<424455 True
"not_proven_reasons"   count=5 offsets=[104687,109129,115002,118803,140333] all<424455 True
"statistics_v84"       count=1 offsets=[137562]    all<424455 True
"b1_pacing"            count=1 offsets=[169895]    all<424455 True
"b1_samples_per_leg"   count=1 offsets=[151547]    all<424455 True
"blocks": 3            count=1 offsets=[170589]    all<424455 True
```

> 与核验报告 §1 的偏移（111645 / 111968 / 109065 …）不同：检索 token 不同（本表用带引号的键名）。
> **结论一致**：全部落在 A1 内。

### C-3 B1 功效（§6.2）

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import math
Phi=lambda z:0.5*(1+math.erf(z/math.sqrt(2)))
CV60=0.168
sd=lambda m: math.sqrt(2)*(CV60*math.sqrt(60.0/m)/2.0)*1.10
for m in (60,120,240,480):
    s=sd(m); pf=1-Phi(math.log(1.10)/s); pp=Phi(min(math.log(1.10),math.log(1.20)-1.96*s)/s)
    print(m, round(s,4), round(pf,4), round(1-(1-pf)**2,4), round(pp,4), round(pp*pp,4),
          [round(1-Phi((math.log(1.10)-math.log(d))/s),3) for d in (1.15,1.20,1.30)], round(math.exp(1.96*s),4))"
```

输出摘要：

```text
60  0.1307 0.2329 0.4115 0.2861 0.0819 [0.633, 0.747, 0.899] 1.2919
120 0.0924 0.1512 0.2795 0.5053 0.2553 [0.685, 0.827, 0.965] 1.1985
240 0.0653 0.0723 0.1394 0.7969 0.6350 [0.752, 0.909, 0.995] 1.1366
480 0.0462 0.0196 0.0387 0.9765 0.9536 [0.832, 0.970, 1.000] 1.0948
```

尾率：`m=60/240/480` 的 MDE(80%) = 10.1 / 5.0 / 3.6 pp；power@+5pp = 0.345 / 0.789 / 0.964；
power@+6.67pp = 0.501 / 0.945 / 0.998。

### C-4 soak 的 per-leg E1（§6.4 的前提）

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
# 每腿 soak/raw.jsonl：按 (block>=4, offset) 排序，取每客户端首 80 / 尾 80 的平均时延之比，再对 8 客户端取均值
..."
```

输出摘要：

```text
C: 0.7477 1.2354 0.9890 1.0670 0.5383 0.9313 1.1068 1.2841
F: 0.8731 1.0922 1.4857 1.0623 1.2081 0.9049 0.9028 1.3793
n=16 mean 1.0505 sd 0.2398
```

与 v1/核验报告的 per-leg E1（0.7468/1.2325/…）逐项差 ≤0.003（聚合口径略有差异，结论不变）。

### C-5 probe × raw 锚与 span 形状（§1.3、B-2、B-5 的事实基础）

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
# 遍历 rev12/legs/*/meta.json 与 raw.jsonl（phase=='timed'）：
#   (a) 每 key 的 (response_masked_bytes, span_count, span_keys) 是否单值
#   (b) probe.masked_sha256 是否与 raw 的唯一 sha 相交
#   (c) probe 的 mask.excluded / consistent / 去重 sha 个数
..."
```

输出摘要：

```text
excluded sets: {('baton','last_insert_rowid','query_duration_ms'): 72, (): 12}
consistent: {True: 72, False: 12}
comparisons: {3: 84}
probe sha intersects raw masked sha per leg:
  B1 json True(16) | F1 json True(12) | F1 pb False(12) | H1 True(8) | L1 True(8) | W1 False(8) | X1L True(4) | X1S False(16)
每 key 的 (masked_bytes, span_count, span_keys) 在全部 timed 行上单值：
  B1 (4789,20,20×dur) | F1j (305,1,1×dur) | F1pb (40,1,1×field-8) | H1 (20608501,1,1×baton)
  L1 (15620,1,1×dur) | W1 (242,2,rowid+dur) | X1L (305,1,1×dur)
H1: step_count=1, rows=8625（160/160 样本）
```

### C-6 E13-4 的真实历史（B-4）

```bash
git -C <wt> log --first-parent --reverse --format=%h -- <rev12 LEDGER 完整相对路径> | wc -l     # 85
git -C <wt> log ... | grep -v ' r84-leg:' | head -1                                             # 04ccf49c feat(rev12)…
git -C <wt> show 04ccf49c:<path> | wc -c                                                        # 0
git -C <wt> show 9f3576a7:<path> | wc -c                                                        # 361
```

### C-7 PMI 的落盘时间字段（R13-4 / F-4）

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import json
d=json.load(open('<run>/launcher-startup-attempt.json')); print(json.loads(d['payload'])['created_at'])
for n in ('launch.json','launcher-stop.json','launcher-terminal.json'):
    print(n, sorted(json.load(open('<run>/'+n)).keys()))
import datetime as dt; print(dt.datetime.fromtimestamp(1794247182.604, dt.timezone.utc).isoformat())"
```

输出摘要：

```text
created_at = 2026-11-09T17:59:42.410941+00:00
launch.json            = ['authority','backend','completion_journal','dev_sql_timeout_seconds','listen',…]   # 无时间
launcher-stop.json     = ['mac','payload']        # payload: deadline_ms/generation/outcome/reason/stages/unresolved_operations/version
launcher-terminal.json = ['mac','payload']        # payload: generation/launch_sha256/platform_sha256/proof_sha256/state_*
audit/events.json 首条 timestamp_ms=1794247182604 → 2026-11-09T17:59:42.604000+00:00
INTERRUPTION-leg53.json: started_utc=2026-11-09T17:59:00Z（比落盘值早 42 s）
```

### C-8 卫生

```text
rev12/ 下 __pycache__ / *.pyc 计数：0（本设计未在 rev12 或 rev12-run 下运行任何 python）
本轮未启动栈/容器；未做任何性能测量；未执行任何 git 写操作；唯一写入是本文件。
```

---

## 附录 D：与裁决不一致/需升级之处（**只升级，不擅自改裁决**）

| # | 事项 | 裁决文本 | 本设计的事实 | 处置 |
|---:|---|---|---|---|
| **D-1** | R13-5 把 `m 60→480` 称为「收紧」 | 「提高样本量属收紧而非放宽」 | **双向**：`δ≥1.20` 收紧（power 0.747→0.970）；`δ≤1.10` **变宽**（零效应 PASS 0.286→0.977；m=60 时 CI 上界条款 `exp(1.96×0.1307)=1.292>1.20` 几乎必然触发 ⇒ 门在合格候选上也只能 NP）。即它修的是**判据的可操作性**，不是单纯的收紧 | **按裁决执行**，但必须在 `revision_11`（S13-5′）、报告首页（P13-6′ ③）与 `H-decisions.md` 三处**双向披露**。若协调者认为「让 PASS 可达」本身需要额外授权，则本项应改为「保持 m=60 + 记录功效限制」（§2.3.6 的降级路径已预登记） |
| **D-2** | R13-4(1) 指名 `launch.json` / `launcher-stop.json` 的落盘字段 | 「认定必须来自 `launch.json` / `launcher-stop.json` 的**落盘字段**…若这两个产物不含可跨克隆复核的时间字段，则 PMI 必须改用其它已落盘字段，或该条款作废」 | **两者都不含墙钟**（§1.3(e)）。可用的其它落盘字段：`launcher-startup-attempt.json:created_at`（起点）与 `audit/events.json:timestamp_ms`（首/末事件）；**终点无落盘墙钟** | 按裁决的「改用其它已落盘字段」实现：`started_utc` **严格可判**；`interrupted_utc` 只保留下界与顺序，声明值必须在报告首页标注「无落盘墙钟」。**若协调者要求终点等值断言 ⇒ 该条款作废**（§8 F-4） |
| **D-3** | R13-6 把 A.1 归为「纯仪器修复」（隐含不改语义） | 「A.1（G5.7 掩码）… 为纯仪器修复，接受」 | B-2 的 H1 期望（cursor duration=0）**必须**对 A1 里的 `span_accounting.occurrence_rule…cursor`（「每 step 1 个」）做解释，否则 H1 8/8 恒红（对一个自 rev10 起就存在的平台行为） | 按「实测 + rev10 实现」解释，并**升级**：`H-decisions.md` 必须登记冲突 5 与解释；若协调者否认，rev13 的 H1 门恒红、campaign 不可能 PASS（§8 F-5） |
| **D-4** | R13-1 保留 `narrower_band_is_forbidden` 为「记录项，不产生判决后果」 | 同上 | v1 把它实现为 **G4.y FAIL**，而 `gate_mapping` 的 G4 FAIL ⇒ `CheckerError`（**拿不到任何标签**）⇒ **有**判决后果 | 移到**冻结期** `scripts/selfcheck.py` 的 S15（不进入 campaign 判定）。这不是改裁决，而是按裁决的字面执行 |
| **D-5** | R13-1 只说「降级为记录项」，未提「出框重测」 | 「保留部分（全部作为**记录项**…）… 出框轮次的比值原样打印」 | 保留清单**不含**重测；而重测只为产出 NP-FRAME 而存在，保留它等于允许「换宿主窗口重摇」并改变该轮样本集合（触 R13-2 的红线） | **删除重测**（§2.1.2 F13-4 末句）。若协调者认为应保留重测，必须同时授权「重测后的样本集合」定义——本设计不自行设计该定义 |
| **D-6** | R13-6 说「A.5 的 E1/E2/E3 定义…一律不变」 | — | 删除 K13-3/K13-4 后，**soak 的判决流程与 rev12 完全一致**，v2 只加报告项与披露 | 与裁决一致；此处仅记录「soak 门在 rev13 的实际变化为 0」这一事实，防止被读成「已修好」 |

**升级结论**：D-1/D-2/D-3 需要协调者在**冻结前**给出明确确认（或选择降级路径）；D-4/D-5 是
「按裁决逐字执行」的实现选择，已在正文写死，无需额外授权。**本设计不自行改变任何裁决。**

### C-9 B1 运行点（入框带的 8 个参考值，§2.1.2 F13-3 的依据）

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
# 对 16 条 b1-* 腿读 meta.json 的 metrics_before/metrics_after：
#   appends/syncs/coalesced = state_operation_cost.* 的差；fsync = audit.fsync_count 的差
#   checkpoint = audit.head_checkpoint_attempts_total 的差
..."
```

输出摘要（逐腿）：

```text
c-r1-1 128 48 80 39 33   |  c-r2-1 128 44 84 38 33
c-r1-2 128 36 92 35 31   |  c-r2-2 128 51 77 38 33
c-r1-3 128 52 76 39 33   |  c-r2-3 128 53 75 37 33
c-r1-4 128 44 84 35 32   |  c-r2-4 128 40 88 36 31
f-r1-1 128 45 83 38 32   |  f-r2-1 128 54 74 38 33
f-r1-2 128 52 76 37 33   |  f-r2-2 128 52 76 40 33
f-r1-3 128 49 79 39 33   |  f-r2-3 128 50 78 39 32
f-r1-4 128 56 72 38 33   |  f-r2-4 128 53 75 38 33
C syncs = [48,36,52,44,44,51,53,40]  min 36 max 53  floor(0.9*36)=32 ceil(1.1*53)=59
F syncs = [45,52,49,56,54,52,50,53]
appends 16/16 = 128
```

---

## 附录 E：本文件的行号索引（供「逐条落实位置」核对）

> 行号为**本文件**的 1 基行号（在本附录追加之前计算，追加不会移动它们）。

| 定位 | 行 |
|---|---|
| §0.4 裁决落实索引（R13-1…R13-6） | 54（六行分别在 **60 / 61 / 62 / 63 / 64 / 65**） |
| §0.5 「零新增放宽」声明 | 72 |
| §1.1 身份（含 A2=1,246 更正） | 87 |
| §1.3 本轮复算（probe×raw 锚 / 形状表 / E13-4 历史 / PMI 落盘字段 / E1） | 122 |
| §2.1 **B-1**（NP-FRAME 删除） | 238；条款 259（F13-1 261、F13-3 273、F13-4 279）；负例 302 |
| §2.2 **B-2**（期望 span 表） | 326；条款 342（B13-5′ 344）；负例 383 |
| §2.3 **B-3**（m=480 前缀兼容） | 403；条款 413（S13-1′ 415）；消费点清单 455（`literal_consumers` 482）；Gate 0 自洽 530；失败模式 547；降级 559；负例 566 |
| §2.4 **B-4**（E13-4′） | 577；条款 585（E13-4′ 587）；负例 623 |
| §2.5 **B-5**（锚 + 三方对拍） | 649；条款 660（B13-1′ 662、B13-3′ 675、B13-4′ 690）；负例 718；G5.12 函数 740 |
| §3.1 A.1 G5.7 | 821 |
| §3.2 A.2 G6.17 | 839 |
| §3.3 A.3 PMI | 864（P5′ 886） |
| §3.4 A.4 B1 | 919 |
| §3.5 A.5 soak（含删除表） | 936（K13-2′ 942、K13-5′ 947） |
| §3.6 A.6 报告口径 | 966 |
| §4 §2.4/§2.5 收敛 diff | 1001（B1 1005 / soak 1020 / 其它 1036） |
| §5 判决可达性自审表（20 行） | 1061 |
| §6 功效（D） | 1096（表 1113 / 双向披露 1130 / soak 1143 / 成本 1157） |
| §7 身份链（E） | 1166（改动面 1168 / 追加策略 1195 / pins 1208 / freeze.txt 1225 / Gate 0 1290 / 自检 1299） |
| §8 未闭合项（F） | 1326（§8.0 1343） |
| §9 实施顺序与改动面 | 1354（顺序 1356 / 22 行表 1373 / 三条规则 1400） |
| §10 验证标准 | 1408（P 1410 / V 1431 / R 1454 / 八个数 1469 / 冻结前置 1480） |
| 附录 A 格言 v2 | 1492 |
| 附录 B v1→v2 条款索引 | 1545 |
| 附录 C 复算命令 | 1581（C-1 1586 … C-9） |
| 附录 D 与裁决不一致/升级（D-1…D-6） | 1732 |
