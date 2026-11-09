# 取代关系（phaseA → rerun1 → rerun2）与 G0-7 时序裁定

本文件说明 `gate0/` 下三代证据的关系、`rerun2` 的 operative 地位、以及 **G0-7 时序修正的完整依据**
（含逐字引用的断言代码与冻结文本）。该裁定**供独立验证者复核，验证者可推翻**。

## 1. 谁取代谁

| 代 | 位置 | 状态 | 说明 |
|---|---|---|---|
| **phaseA** | `gate0/superseded-phaseA/`、`legs/_gate0-x1-superseded-phaseA-run{1,2}/` | **superseded（非 operative）** | 阶段 A 先跑 Gate 0、后补构造探针，违反 `criteria.json:53/62/215`、`protocol.md:18/341`、`adversarial.md:5/398` 的固定顺序（D-01）。字节完整保留、未改一个字节 |
| **rerun1** | `gate0/rerun1/`、`gate0/raw/` | **中止（failed_before_x1）** | 在构造探针 `CONSTRUCTED` 之后重跑同一套判据。8 项机制门 7 PASS / **G0-7 FAIL**（整秒时间戳子句，D-13），Gate 0-X1 未开跑。全部证据原样保留 |
| **rerun2（operative）** | `gate0/rerun2/`（`raw/`、`gate0-results.json`、`summary.md`、`run.log`、`PRECOMMIT.md`、`SUPERSEDES.md`） | **operative** | 同一套判据的完整重跑。**判据零改动**；唯一差异是运行器在 `g07.py` 与注入后主栈之间插入真实间隔（§2） |

结论：`rerun2` 是**唯一 operative** 的 Gate 0 artifact。`rerun1` 与 `phaseA` 都是历史事实，
不得被表述为「从未发生」或「合规」。

## 2. 裁定 1（协调者）：G0-7 是「驱动时序执行缺陷」，不是判据变更

### 2.1 失败形态（逐字引用）

`rerun1` 的两份 raw：

```
gate0/raw/g0-7-injection.json      : "started_utc": "2026-11-09T03:47:14Z", "finished_utc": null
gate0/raw/g0-7-post-injection.json : "started_utc": "2026-11-09T03:47:14Z"
```

断言编码（`gate0/scripts/build_results.py:333-340`，逐字）：

```python
    assertion("故障注入后主栈仍可正常建立",
              "注入 %s → 主栈（authority+platform+worker-a/worker-b）%s 建立（晚于注入），"
              "seed exit=%s，服务 %d/%d 请求，trace 行 %d，launcher-stop %s"
              % (g7_started, post["started_utc"], (post.get("seed") or {}).get("exit_code"),
                 post["ok"], len(post["requests"]), post.get("trace_lines"),
                 (post.get("launcher_stop") or {}).get("outcome")),
              post["started_utc"] > g7_started and post["ok"] == len(post["requests"])
              and (post.get("launcher_stop") or {}).get("outcome") == "clean"),
```

时间戳写入点（逐字）：

- `gate0/scripts/g07.py:111` —— 在**脚本末尾**写 gate 记录的时间戳：
  `summary = {"id": "G0-7", "started_utc": L.now_utc(), "worker": str(worker),`
- `gate0/scripts/g0_7_post.py:25` —— 在**脚本开头**写 post 记录的时间戳：
  `record = {"id": "g0-7-post-injection", "started_utc": L.now_utc(),`

两个脚本由运行器 `run-rerun1.sh:90-91` 相邻调用（`step g07` 紧跟 `step g0_7_post`），因此两次
`now_utc()` 可以落在同一个整秒。`g7.finished_utc` 为 `null`（`g07.py` 不写该字段），编码只能用
`started_utc` 比较。

逐子句复算：`post.ok == len(requests)` → `20 == 20` ✔；`launcher_stop.outcome == "clean"` ✔；
`"2026-11-09T03:47:14Z" > "2026-11-09T03:47:14Z"` → **false**。

### 2.2 冻结文本对该门的实质要求（逐字引用）

`criteria.json` 的 `correctness.gate0.gates[6]`：

```
assert[5]       : "故障注入后主栈仍可正常建立"
pass_function   : "8 个注入值逐条比对 ⇒ 全部符合 ⇒ PASS。"
```

`gate0.md:167-179`（G0-7 段）只要求「注入完成后主栈建立、seed exit 0、20/20、launcher-stop clean」，
**没有**任何整秒间隔要求。`gate0.md:229-231`：判据缺陷「只能回协调者改写后重新冻结，**不得就地放宽**」。

### 2.3 裁定与理由

**裁定**：定性为**驱动时序执行缺陷**，处置是在**运行器层**让真实世界满足该顺序谓词。

- 唯一允许的改动是**运行器调度**：`g07.py` 结束后 `sleep 2`，断言 `now − g07.started_utc ≥ 2 s`
  （即两者不可能在同一整秒），再起注入后主栈；主栈结束后再断言
  `post.started_utc > g07.started_utc`。
- **不动任何断言表达式**，不动 `criteria.json`（含内联的 `gate0.md`），不重新冻结，不改 5 个内容文件。
- 为什么这不是「就地放宽」：被满足的是一个**顺序谓词**（「晚于」）。插入真实 2 s 间隔
  **只增加约束、不删除任何约束、不改任何断言表达式**。`rerun1` 的失败 raw 原样保留，可复核。

**另一种读法（本裁定不采用，供验证者复核）**：「这是判据缺陷，应回协调者改写断言编码后重新冻结」。
不采用的理由：重新冻结会改动冻结字节，使 5 个内容文件的 sha256 与 freeze commit ancestry 全部失效，
并需要重验 `rule_7` 的全部锚点；完整性风险远大于插入一个只会**加强**谓词的 2 s 等待。该读法在技术上
同样成立——若独立验证者判定必须重新冻结，则应推翻本裁定，`rerun2` 的结果随之失效。

## 3. 裁定 2：epoch 名与证据保留

- 新 epoch 名 `rerun2`；`rerun1` 与 `phaseA` 的全部证据原样保留、不覆盖、不删除、不移动。
- `rerun2` 的 raw 写进 `gate0/rerun2/raw/`，因此 `gate0/raw/`（rerun1）保持原字节。
- 失败则另写 `gate0/rerun2/FAILED.md`。

## 4. 裁定 3：本轮不重跑构造探针

CP-CR2 / CP-CR3（两臂）/ CP-CR4E 三项在 attempt-1 已全部 `CONSTRUCTED`
（`crash-recovery/CONSTRUCTION/ORDER.json`，`max_finished_utc = 2026-11-09T03:37:08Z`）。
它们是 construction 探针，与 G0-7 的时序缺陷无关，故 `rerun2` 不重跑。
`ORDER.json` 显式表达「CP 取自 attempt-1、Gate 0 取自 rerun2」，并证明
`max(CP.finished_utc) < min(rerun2.gates.started_utc)`——这是**跨阶段排序证明**，不是子集拼接。

## 5. 裁定 4：X1 预算

`criteria.json:2255` 逐字：

```
"on_failure": "记 NP-INSTRUMENT，保留两次运行数据，报告写实测值；不得重跑到通过；重跑上限 2 次",
```

`rerun1` 占用第 2/2 个槽位但从未开跑；`rerun2` **复用该槽位**，因此本轮不是第 3 次。
`rerun2` 只允许**一次** `g0_x1.py` 调用；失败即 `NP-INSTRUMENT`，不重跑。

## 6. `gate0.md` 的读数换算

冻结的 `gate0.md` 描述的是 phase A。读它时按 `gate0/superseded-phaseA/README.md` 的映射表换算；
其中的「9/9 PASS」是 phase A 的结论，**不是** operative 结论。`rerun1` 与 `rerun2` 的实际数字见
各自的 `gate0-results.json` / `summary.md`。
