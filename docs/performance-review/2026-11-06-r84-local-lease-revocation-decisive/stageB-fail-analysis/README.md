# r84 阶段 B：B1 FAIL 判定与 VOID 规划报告归档

只读归档。本目录由执行者（execution 角色）创建，只做文件搬运与索引，**不分析结论、不改判、不重跑**。
目录内两份文件的正文逐字节复制自各自的源路径，未做任何编辑、裁剪或重排。

## 1. 归档清单

| 归档文件 | 源路径（只读） | 行数 | 字节数 | sha256 |
|---|---|---:|---:|---|
| `b1-fail-verification.md` | `/private/tmp/r84-b1-fail-verify/report.md` | 310 | 30,441 | `1a5852aeb0f5871af5ce13217efcc1fd75717b8a254753a76c4f21e8ab12fc61` |
| `b1-void-plan-decision.md` | `/private/tmp/r84-b1-void-plan/decision.md` | 181 | 25,484 | `1a578d97bc8fdf63024b5ec5ba4fee886fd89d359c34f7412497ee5c940ebbbb` |

- 归档时间（UTC）：`2026-11-09T06:04:46Z`
- 校验方式：`cmp` 源文件与归档副本返回字节一致；`sha256sum` 与 `wc -l -c` 两侧完全相符。
  复制后源文件保持原样，未被修改。

## 2. 身份与用途（两者性质不同，不可互换）

### 2.1 `b1-fail-verification.md` —— 独立验证报告（`VERDICT: PASS`）

- 角色：独立验证（verification），只读；未修改 worktree、冻结包、`LEDGER.jsonl`、`deviations.md`、
  `plan.txt`，未启停容器、未重跑腿。
- 文首即声明 `VERDICT: PASS`（第 8 行），文末再次声明 `VERDICT: PASS`（第 310 行）。
- **用途：本目录内唯一具证据地位的判定依据**。B1 门级 FAIL 的结论、以及缺陷 C1–C5 的认定，
  均以本文件为准；其结论来自冻结代码、现有 raw/meta 与对冻结 checker 的实际调用。

### 2.2 `b1-void-plan-decision.md` —— 规划产出（命题来源，**不是证据**）

- 角色：只读分析形成的决策简报/路径规划。
- **性质：命题清单，不是证据**。它提出的判断在归档时**未经**本目录背书，不得被引用为验证结论，
  也不得替代 `b1-fail-verification.md` 作为判定依据。凡两份文件表述不一致处，
  以独立验证报告中标注的「更正」为准（见 §3.2）。

## 3. 验证报告的结论结构（仅指路，不复述数字）

### 3.1 五条命题 C1–C5

位于 `b1-fail-verification.md` 的五个 `##` 小节，每条均给出「命题 / Command run / Output observed /
Result」四段式，结论均为 `CONFIRMED`：

| 编号 | 命题（标题原文） | 归档内位置 |
|---|---|---|
| C1 | 合规重跑不存在 | `## C1（合规重跑不存在）` |
| C2 | B1 应判 FAIL 而非 VOID | `## C2（B1 应判 FAIL 而非 VOID）` |
| C3 | B1 参数与配额结构性冲突 | `## C3（B1 参数与配额结构性冲突）` |
| C4 | G5.7 是 checker 实现缺陷（实现自增约束） | `## C4（G5.7 是 checker 实现缺陷）` |
| C5 | HTTP 200 但少 1–2 个 execute entry、无 error entry | `## C5（HTTP 200 但少 1–2 个 execute entry、无 error entry）` |

补充说明（仅指路）：C5 的定性范围、C4 的「非逐字节 diff」性质、C3 的「边界型缺口」口径、
C2 的「门级 FAIL 与整体 `NP-NOT-RUN` 需分开写」等限定，见文末
`## 未验证项与残余风险` 与各条 `Result` 段落。

### 3.2 对规划报告的 4 处修正

验证报告在两处 `Result` 段内共列出 4 项更正（2 + 2），均为对 `b1-void-plan-decision.md` 表述的收窄或订正：

1. C1 `Result` 的「两处更正」之一：`legrun.py` 拒绝已存在目录的行号订正。
2. C1 `Result` 的「两处更正」之二：`legrun.py` 实际实现了 `--rerun-index`，
   「驱动完全未实现重跑」表述过强；准确说法是驱动实现的唯一重跑布局与 checker G2 不相容。
3. C3 `Result` 的「更正」① ：速率数字须扣除 payload probe 的准入次数。
4. C3 `Result` 的「更正」② ：「远超令牌桶容量」表述过强，应按「边界型缺口」记录。

位置：`b1-fail-verification.md` 中 `## C1` 与 `## C3` 两个 `Result` 段。具体数字与行号见原文，
本 README 不复述。

另见 `## 额外发现（与本轮判决相关）`（6 条）与 `## B1 三条腿取证表`：前者记录与判决相关但
不改变结论的观察，后者为三条 B1 腿的逐腿取证汇总。两者同样只指路，不在此转写。

## 4. 声明

- 本目录**只做归档**：未修改任何冻结件（`criteria.json`、`FREEZE.md`、`thresholds.json`、
  `protocol.md`、`checks/` 等）、未修改 `deviations.md`、未改动 `legs/` 或 `gate0/` 下任何文件。
- **未重跑**任何腿、**未启停**任何容器、**未改判**任何结论；不含新增测量或新的证据。
- 归档副本与源文件逐字节一致；若未来需要复核，请以 `sha256` 与行数对照表为准。
- 本次提交只新增本目录 3 个文件（两份报告 + 本 README），未触碰工作区其余未跟踪项。
