# r84 构造探针（construction probe）— CP-CR2 / CP-CR3 / CP-CR4E

本目录是 `criteria.json` 的 `correctness.construction_probe`（`criteria.json:2499-2571`）、
`protocol.md` §13、`adversarial.md` §7 要求的构造探针产物落点。

- 位置：**在 Gate 0 之前**、在任何性能腿之前。`measurement_legs_at_freeze` 仍为 0；
  这里没有任何性能腿，也没有任何 Gate 0 门禁。
- 顺序：**CP-CR2 → CP-CR3（base 对照臂 → 候选臂）→ CP-CR4E**；
  每项独立 run-dir、独立卷、独立端口，不复用性能腿的栈。
- 失败语义：任一项 `CONSTRUCTION_FAILED` ⇒ 停止本阶段，不进入 Gate 0；round 按
  `verdict.round_rules` 记 `NOT_PROVEN {construction_failed, not_run}`。
- 顺序证明：`ORDER.json`（机器可判）断言 `max(CP.finished_utc) < min(G0-1/X1.started_utc)`，
  并记录各自的 commit sha。

## 0. 预检（只读，2026-11-09 实测）

```text
$ git -C /private/tmp/r84-construction/wt status --porcelain
(空)
$ git rev-parse HEAD
2b87b19f66e6924643cc8ec87b9feadb8d8711fe      # 本轮所有新提交追加在其之上
$ git merge-base --is-ancestor 0de49d9aa7ff5863ca2159becbd603f6364ea9fd HEAD ; echo $?
0                                              # freeze_commit 是 HEAD 的祖先

$ shasum -a 256 $D/{criteria.json,thresholds.json,protocol.md,gate0.md,adversarial.md}
a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56  criteria.json
1613697c2fe602e2398446e03d55e57f6d9e004537f8718c7ceb3d4304757f28  thresholds.json
0ab3341f43f77acf6a3dcea72e44f608e350f313bee5654ab2792089a9e734ba  protocol.md
c7f15b7140b37eb3043b90d6809239a9483df41554b9296935af84c6ccb8717c  gate0.md
129d1e1781281ed8867f42924fff7550653523c2bb9fb132db2783c7b9c43987  adversarial.md
$ wc -lc ...
   6841  397692 criteria.json
    676   23815 thresholds.json
    375   26375 protocol.md
    233   15519 gate0.md
    531   42858 adversarial.md
# 逐项等于 freeze.txt:37-41

$ shasum -a 256 /private/tmp/r84-stageA-exec/bin/*
22f32d099e0499be177a16ee2ddcc3717039e91862b97339a887a9ea18cd3e26  peri
1330e3990042eb5d311fc481e841ba42f78c7777758af76bc8a9883edf467987  peri-loom-base
b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61  peri-loom-cand
a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560  peri-platform-base
a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560  peri-platform-cand
$ shasum -a 256 /private/tmp/r84-stageA-exec/src/cand/prototypes/v1/platform/dev.py
10c44c8a047f9c88c543fffd5e6fd5dd45817abe382a89fc3f1b4995b580c793  dev.py (候选)
# 逐项等于 freeze.txt:53-57；工作区的 dev.py 是 base 版 9ef52b88…，本轮一律用归档候选版

$ lsof -nP -iTCP:24200-24219 -sTCP:LISTEN   # 空
$ lsof -nP -iTCP:25084-25099 -sTCP:LISTEN   # 空（留给 Gate 0 rerun1）
$ uname -srm ; sysctl -n vm.loadavg ; df -g /private/tmp
Darwin 25.5.0 arm64
{ 1.36 1.62 1.76 }
/dev/disk3s5       460  275       161    64%   /System/Volumes/Data
$ go version ; rustc --version ; python3 -V
go version go1.27.3 darwin/arm64
rustc 1.98.1 (48a229cea 2026-09-01)
Python 3.14.7
```

归档与清单：`binaries.sha256` / `binaries.verify.txt`（`shasum -a 256 -c` 7/7 OK），
归档根 `/Users/kk/code/peri-loom/.peri/artifacts/r84-stageA`（`.gitignore:31` 忽略，不入 git）。

## 1. 状态

| 探针 | 状态 | 窗口（UTC） | run 目录 | 端口 | 产物 |
|---|---|---|---|---|---|
| CP-CR2 | **CONSTRUCTED**（1/1） | `03:33:21Z → 03:33:39Z` | `/private/tmp/r84-stageA-exec/cp/CP-CR2/run` | 24200 | `CP-CR2/` |
| CP-CR3 base 对照 | **CONSTRUCTED**（1/1，第 0 步） | `03:34:23Z → 03:34:41Z` | `/private/tmp/r84-stageA-exec/cp/CP-CR3-base/run` | 24211 | `CP-CR3/base-control/` |
| CP-CR3 候选 | **CONSTRUCTED**（1/1） | `03:35:16Z → 03:35:33Z` | `/private/tmp/r84-stageA-exec/cp/CP-CR3-candidate/run` | 24210 | `CP-CR3/` |
| CP-CR4E | **CONSTRUCTED**（1/1；`kill9_count=0`） | `03:36:42Z → 03:37:08Z` | `/private/tmp/r84-stageA-exec/cp/CP-CR4E/run` | 24212 | `CP-CR4E/` |

四项全部 `CONSTRUCTED`、且每项的全部 success_criteria 成立 ⇒ `G-CONSTRUCTION` 的前置条件满足，
Gate 0 才被重跑（`gate0/rerun1`）。机器可判的顺序证明见 `ORDER.json`
（`construction.max_finished_utc = 2026-11-09T03:37:08Z`；`gate0.min_started_utc` 与 `pass` 在 `rerun1` 完成后填入）。


## 2. 身份（代码与二进制）

| 项 | 值 |
|---|---|
| 判据冻结提交 | `0de49d9aa7ff5863ca2159becbd603f6364ea9fd`（`frozen_at_utc=2026-11-09T02:53:43Z`） |
| 候选提交 | `e5607b143ec2101628c7972a680a6362c9869965` |
| base 提交 | `e7242ea028353f050526ce2e5d142de13c010cb9` |
| Turso submodule（两棵树） | `24a3a4609683b73935888f8bc30b47727d100aa8` |
| 平台（base 与 cand 逐字节相同） | `a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560` |
| 候选 worker | `b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61` |
| 对照 worker | `1330e3990042eb5d311fc481e841ba42f78c7777758af76bc8a9883edf467987` |
| launcher `dev.py`（两臂同一份） | `10c44c8a047f9c88c543fffd5e6fd5dd45817abe382a89fc3f1b4995b580c793`（候选） |
| `peri` CLI | `22f32d099e0499be177a16ee2ddcc3717039e91862b97339a887a9ea18cd3e26` |
| fixture seed 脚本 | `092c2ad78024084cc9364de6b7710276e2fd04a03a552cc61dd1699f86626210` |
| 工具链 | `go1.27.3 darwin/arm64`、`rustc 1.98.1 (48a229cea 2026-09-01)`、`Python 3.14.7`、`Darwin 25.5.0 arm64` |

## 3. 脚本来源

`scripts/SOURCE.md` 记录三个脚本的 R83 源 blob sha 与「逐字节复用」的判据：r84 与 R83 的
`correctness.construction_probe` 整块语义 diff 为 0 行（`scripts/criteria-identity.txt`），
其余差异全部通过 argv 传入。运行包装器见 `scripts/run-cp-*.sh`。

## 4. 每项的判据 → 证据映射

| 探针 | success_criteria 条数 | 全部成立 | 映射文件 |
|---|---|---|---|
| CP-CR2 | 5 | 是（`criteria` 的 10 个键全 `true`） | `CP-CR2/README.md` |
| CP-CR3（两臂） | 5 | 是（每臂 6 个键全 `true`） | `CP-CR3/README.md` |
| CP-CR4E | 6 | 是（6 个 `verdict=PASS`） | `CP-CR4E/README.md` |


## 5. 未入库的文件

- 每个 run 目录与 launcher 日志、诊断目录、`credential.txt` 都在 scratch
  `/private/tmp/r84-stageA-exec/cp/` 下；`credential.txt` 权限 0600，**不入 git**。
- 大体积原始日志按需摘录进本目录；未摘录的以 sha256 + 路径在各自的 `README.md` 里登记。
