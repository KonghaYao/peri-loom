# G0-7 失败诊断（rerun1，2026-11-09T03:47Z）

## 1. 结论（一句话）

G0-7 的**实质**成立：故障注入后主栈建立、seed exit 0、20/20 请求成功、launcher-stop clean。
判 `FAIL` 的唯一原因是 `build_results.py` 用**整秒精度**的时间戳做严格比较
（`post.started_utc > g7.started_utc`），而两次事件落在同一秒。

## 2. 证据

`gate0/raw/g0-7-post-injection.json`（本轮）：

```json
{"id": "g0-7-post-injection",
 "started_utc": "2026-11-09T03:47:14Z",
 "finished_utc": "2026-11-09T03:47:27Z",
 "seed": {"exit_code": 0},
 "ok": 20, "requests": [ ... 20 项 ... ],
 "launcher_stop": {"outcome": "clean", "reason": "terminal_proof_written",
                   "unresolved_operations": false, "hmac_verified": true}}
```

`gate0/raw/g0-7-injection.json`（本轮）：`started_utc = 2026-11-09T03:47:14Z`，`finished_utc = null`。

断言编码（`gate0/scripts/build_results.py:333-340`）：

```python
assertion("故障注入后主栈仍可正常建立", ...,
          post["started_utc"] > g7_started
          and post["ok"] == len(post["requests"])
          and (post.get("launcher_stop") or {}).get("outcome") == "clean")
```

逐子句复算：`post.ok == len(requests)` → `20 == 20` ✔；`launcher_stop.outcome == "clean"` ✔；
`started_utc > g7.started_utc` → `"2026-11-09T03:47:14Z" > "2026-11-09T03:47:14Z"` → **false**。
`g7.finished_utc` 为 `null`（`g07.py` 不写该字段），因此编码只能用 `started_utc` 比较。

## 3. 与冻结文本的对照

| 来源 | 原文 | 是否要求整秒间隔 |
|---|---|---|
| `criteria.json` `correctness.gate0.gates[6].assert[5]` | `故障注入后主栈仍可正常建立` | 否 |
| `criteria.json` 同 gate `pass_function` | `8 个注入值逐条比对 ⇒ 全部符合 ⇒ PASS。` | 否 |
| `gate0.md:167-179`（G0-7 段） | 「…故障注入后主栈仍可正常建立」「注入于 … 完成后，主栈 … 建立，seed exit 0，服务 20/20，launcher-stop clean」 | 否（只要求「注入完成后」） |
| `gate0.md:229-231` | 「任何一项 FAIL 即停止本轮 performance 阶段，并按本文件的裁定区分**候选缺陷**与**判据缺陷**——判据缺陷只能回协调者改写后重新冻结，**不得就地放宽**」 | — |

即：冻结文本要求的是「注入完成后主栈仍可建立」这一**因果/时序**主张，而当前编码把它实现为
「两个整秒时间戳严格递增」，在两次事件同一秒时产生**假 FAIL**。这正是 `gate0.md` 所称的
「判据缺陷」形态（这里更准确地说是**断言编码**的实现缺陷），不是候选缺陷。

## 4. 为什么本轮没有自行处理

- `gate0.md:229-231` 明确：判据缺陷「只能回协调者改写后重新冻结，**不得就地放宽**」。
  因此本轮**没有**改 `build_results.py` 的断言，也**没有**改 `gate0.md` / `criteria.json`。
- `gate0/rerun1/PRECOMMIT.md` 的停止规则要求任一 gate FAIL 即停止；本轮据此停止，
  **Gate 0-X1 未开跑**（`rerun1` 占用的第 2/2 个槽位未被使用；重执行只能复用该槽位，不得新增第 3 次）。

## 5. 可选处置（供协调者裁定，本轮均未执行）

| 选项 | 内容 | 是否改判据 | 风险 |
|---|---|---|---|
| **A. 重跑注入后主栈（推荐）** | 只重跑 `g0_7_post.py`，在 `g07.py` 结束后显式等待 ≥2 s 再起主栈，使 `started_utc` 严格大于；随后 `eval_rest.py` → 开跑前筛查 → X1 → `build_results.py`。断言编码与冻结文本**都不改**；本轮 raw 已完整保留在 `gate0/rerun1/attempt-1/`。 | 否 | 需协调者确认「重跑一次机制检查以取得可判读的顺序证据」不属于「重跑到通过」；其余 7 门 raw 复用同一 epoch |
| **B. 改写断言编码并重新冻结** | 把比较改为基于可判读证据（例如新增 `g07.finished_utc`，或用 `post` 的进程因果证据），并重新冻结五个内容文件 | 是（`gate0.md` / `build_results.py`） | 需重验冻结包；`rule_7` 锚点全换 |
| **C. 接受 FAIL 并终止本轮** | 按 `verdict.round_rules` 记录（Gate 0 属 `correctness`），本轮不得 PASS | 否 | 代价最大，且失败原因与候选无关 |

## 6. 为什么选 A（若协调者同意）

- 不改任何冻结字节、不改任何断言语义：重跑得到的 `started_utc` 严格更大，是**真实证据**；
- 其余 7 门的 raw 已在本轮产生且 PASS，处于同一 epoch；
- 失败尝试完整留证（`attempt-1/`），可复核。

## 7. 未受影响的证据

- 构造探针三项（CP-CR2 / CP-CR3 两臂 / CP-CR4E）全部 `CONSTRUCTED`，见
  `crash-recovery/CONSTRUCTION/ORDER.json`（`max_finished_utc = 2026-11-09T03:37:08Z`）。
- phase A 的 Gate 0 字节完整保存在 `gate0/superseded-phaseA/`，与 `0de49d9a` 的 blob `cmp` IDENTICAL。
- 8 条 rerun1 栈全部以 SIGTERM 干净停止；`gate0/raw/` 内 24 个文件已随本轮提交入库。
