# r84 阶段 B：84 腿 campaign 执行报告（执行者：execution）

- 现场：`/private/tmp/r84-construction/wt`，分支 `round/r84-construction`，
  HEAD（开跑前）`0c04750bca35636d4f0fbde58f3ddeb51b1f8820`，`git status --porcelain` = 0 行。
- 证据根 `$D` = `docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive`。
- 角色边界：本文件只记录**执行与留证**。判决由冻结 `checks/check.py` 给出（见
  `$D/round-r84-verdict.md`），执行者不宣布 checker 之外的新判决、不改判据、不改代码。
- 开跑时刻（UTC）：见下「首腿时间线」。

---

## 1. 最终驱动 sha256（首腿之前冻结）

`legs/drivers.sha256` 文件本身：

```
c1859e99e89c565ca3bf00b634eabe4668613ec786da039232a5bf3393cf4ff0  legs/drivers.sha256
```

当前值 11 项（逐项实测，`sha256 / lines / bytes` 三列全部相等；`absent` 行不是 sha 项）：

| # | 路径 | sha256 | lines | bytes |
|---|---|---|---:|---:|
| 1 | `legs/scripts/plan.py` | `8e277ef5e451a3cb4e840ddee0d04aad25ede5bb0e8da1b880a8de87c4983a5f` | 95 | 4196 |
| 2 | `legs/scripts/legrun.py` | `446ceb7a3cc77a38ce777b82434fa8e24dfb347055d5dcd09ac36459b3fe8cf7` | 690 | 35205 |
| 3 | `legs/scripts/r84_campaign.py` | `6f3c386bb2ef6e08d510ddf28516b756267c50887a7b3ae641ba454b6e8e734c` | 327 | 16778 |
| 4 | `legs/scripts/leglib.py` | `dae866a6a554f33b95d238ff03ca016306b9447134a199e0f186fbdce1c4ef8f` | 474 | 20212 |
| 5 | `legs/scripts/aggregate.py` | `f4ff2195c483fa33f23a8b0db146d44d37cc88aae9e72e85e1a0182363e907a1` | 1695 | 81715 |
| 6 | `legs/scripts/arm_selfcheck.py` | `07720dff339e47baa31283a37797ba1d4d2a6aeda8cd6826f93669323f954342` | 99 | 4141 |
| 7 | `legs/scripts/check_invariants.py` | `c5e9a4bba3c7aa2d1051286838fd0d13d9d8e043bae0794b33bec8bc53566036` | 106 | 5450 |
| 8 | `legs/scripts/resource_check.py` | `af2f9f16487dffaff407e2f0aca25d17ddb6ef99a357cee8f1ca6e2919df6e67` | 38 | 1210 |
| 9 | `legs/scripts/run_campaign.sh` | `e7bfd2911590083a864c5d28ba58fd6a9fa45984014b74af4e215b4b7ec5aa6f` | 56 | 2339 |
| 10 | `legs/plan.txt` | `d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1` | 86 | 3663 |
| 11 | `gate0/scripts/run-rerun2.sh` | `173f83ff7f8fbda0405bf9622bd7fa73de6bc056dc5d5a1cc50715fb5db1a8ff` | 212 | 10746 |

`legs/scripts/preflight.py` 仍为 `absent`（计划为阶段 B 新增；本轮执行者不新建驱动，直接用既有
`r84_campaign.py`，故无需登记新行）。

**权威登记声明（协调者裁定 R-8）**：`freeze.txt` 第 130/135 行的
`drivers_sha256=9bf70f8bb4a7ba95a3f7401f12d7df61bfac0b751a8ef419439583bd655ac8d5` 指向上一版
（29 行 / 2542 B 的旧文件），属**纯记录性**：checker 不读它（读 `freeze.json`）。本轮**不修改冻结件**；
权威登记是上表 / `legs/drivers.sha256`（见 `deviations.md` D-15）。

## 2. 二进制、launcher 与 fixture（5/5 一致）

| 角色 | 路径 | sha256 | 与 `freeze.txt` |
|---|---|---|---|
| platform（base = cand） | `/private/tmp/r84-stageA-exec/bin/peri-platform-cand` | `a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560` | OK |
| worker candidate | `/private/tmp/r84-stageA-exec/bin/peri-loom-cand` | `b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61` | OK |
| worker base control | `/private/tmp/r84-stageA-exec/bin/peri-loom-base` | `1330e3990042eb5d311fc481e841ba42f78c7777758af76bc8a9883edf467987` | OK |
| `peri` CLI | `/private/tmp/r84-stageA-exec/bin/peri` | `22f32d099e0499be177a16ee2ddcc3717039e91862b97339a887a9ea18cd3e26` | OK |
| launcher `dev.py` | `/private/tmp/r84-stageA-exec/src/cand/prototypes/v1/platform/dev.py` | `10c44c8a047f9c88c543fffd5e6fd5dd45817abe382a89fc3f1b4995b580c793` | OK（并等于 `git show e5607b14:prototypes/v1/platform/dev.py`） |
| fixture seed 脚本 | `…/2026-11-04-r56-cursor-page-pipeline/fixture/seed_fixture.py` | `092c2ad78024084cc9364de6b7710276e2fd04a03a552cc61dd1699f86626210` | OK |

`image_digest = native-local`（宿主本地栈，`uname_srm` 见每腿 `leg.txt`）。
本轮**不重建**任何二进制、不构建镜像。

## 3. 开跑前 8 项只读预检读数

| # | 项 | 读数 | 判据 |
|---|---|---|---|
| 1 | git 状态 | `porcelain` 0 行；HEAD `0c04750b…`；分支 `round/r84-construction`；`r84-leg:`/`r84-campaign:` 历史提交 0 条；`$D/legs/` 无性能腿目录（仅 `_gate0-x1-*`、`scripts/`） | PASS |
| 2 | `legs/drivers.sha256` | 当前值 11/11 通过（上表）；`# history` 行按登记复核未参与判定 | PASS |
| 3 | 二进制 | 5/5 + launcher + fixture 与 `freeze.txt` 逐字节一致 | PASS |
| 4 | 端口 | `lsof -nP -iTCP -sTCP:LISTEN` 在 25000–25083 命中 0；25084–25099 命中 0；禁用段 24600–24671 命中 0；24699 空闲 | PASS |
| 5 | 资源门 | `resource_check.py` rc=0：`reclaimable_gib_with_inactive = 9.57`（≥3.0）、`disk_free_gb = 158.24`（≥8.0）、`free_gib_strict = 0.22` | PASS |
| 6 | A 臂自证 | `arm_selfcheck.py`（端口 24699）：20/20 请求 200，`validate_session = 20` → **ratio = 1.0**，`within_ten_percent=true`，`pass=true` | PASS |
| 7 | Docker | Server `29.4.0`；`docker ps -a` / `docker volume ls` 无 `r84` 容器/卷 | PASS |
| 8 | plan 与 dry-run | `plan.txt` 84 行；`r84_campaign.py --dry-run` 84/84 匹配冻结 `rule_8` 正则；84 个唯一 slug；端口 25000–25083 连续；末行 `# legs=84 ports=25000-25083` | PASS |

A 臂自证的 `_selfcheck` 产物位于 `$D/legs/_selfcheck/arm-selfcheck.json`（下划线前缀，
`check.py:1101-1112` 不计入门禁腿）。

## 4. 执行协议（本轮实际采用）

- 逐腿只经 `python3 -B legs/scripts/r84_campaign.py --first N --last M`（分段推进，段间人工核对
  每腿 `meta.status`），**不使用** `run_campaign.sh`（fail-closed `exit 2`），**不使用**
  `checks/checks.sh`（R83 CLI）。
- 每腿：资源门 → `legrun.py`（独立 run dir + 全新卷 + 重新导入同一 fixture）→ stamp/scenario 校验
  → `LEDGER.jsonl` 追加 → **只提交 LEDGER** 的 `r84-leg:` 提交 → ≥2 s 间隔。
- 冻结协议（`protocol.md` §6 / `criteria.json` `rule_3b_leg_ledger`）要求每腿提交**只改 LEDGER**；
  腿证据由 `--closing` 逐文件 `git add`（命中 `.gitignore` 的用 `-f`）后随 `r84-campaign:` 提交入库。
  任务书 §5.6 的「每腿提交本腿证据」与冻结协议冲突时，以冻结协议为准（本轮记录该差异，不改判据）。
- 观测器全程 0/未设；配额与 fixture 未改；单机顺序执行，不并行跑其它负载。

## 5. 协调者书面裁定（逐字抄录）

### R-1（声明 CI 与 checker 的抽样顺序差）

`aggregate.py:227` 的 bootstrap 先抽 **F** 臂，冻结 checker 与 `second_impl` 先抽 **C** 臂，导致声明的
`ci.R_round` 与 checker 相差 ≤7.5e-4。**本轮不改驱动**（改驱动会变更 `drivers.sha256` 与起始条件）；
**判决一律以 checker 自身 CI 为准**，报告中如实标注该差异及量级。

### R-7（soak 门两臂读法）

冻结 checker 与生产者的 `soak` 门按**两臂**判定，而冻结 criteria 文本写的是「F 臂」——这是冻结件之间的
既有冲突，比文本更严。若 soak 门判 FAIL，只能表述为「**窗口比值未达 0.90**」，并同时给出 F 臂
E1/E2/E3 与两轮吞吐的实测值；**不得单方归因为候选回归**，也不得因此改写判据。

### R-8（`freeze.txt:135` 过期）

`drivers_sha256=9bf70f8b…` 指向上一版，属纯记录性（checker 不读它，读 `freeze.json`）。**禁止修改
冻结件**；权威登记为 `legs/drivers.sha256`（已在 `deviations.md` D-15 披露）。

## 6. 独立验证已披露的既有差异（只记录，不改代码）

- **R-3**：checker 不校验声明的 CI 数值（只复核点估计与门判定），报告中声明的 CI 仅作披露。
- **R-4**：探针出错时 `byte_identity=null` 仍 PASS（不变量缺证据不等于不变量成立，报告中显式标注）。
- **R-5**：生产者 Gate 0 仪器门只覆盖 5 项判据中的 2 项。
- **R-6**：生产者 latency/retention 门不计 A 臂的 fail/void（比 checker 宽松）；判决以 checker 为准。

## 7. 执行者观察的其它既有状态（不改冻结件）

- `crash-recovery/CONSTRUCTION/ORDER.json` 当前 sha256 前缀 `61275d01…`（176 行 / 8,304 B），与
  `freeze.txt:117` 的 `construction_probe_sha256_rev2=73cf81da…` 不同。该文件在冻结提交
  `0de49d9a` **之后**由 `9232289b`（Gate 0 rerun2，非腿证据提交）追加了 `gate0_epochs.rerun2`
  段；`stageB-fix/README.md:320` 已按「修改前后同为 `61275d01…`」记录该状态，`deviations.md`
  D-14 披露了 CP 与 Gate 0 的跨 epoch 组合。本轮**未修改**该文件。
- `legs/LEDGER.jsonl` 开跑前 0 字节（`e3b0c442…`），符合阶段 B 起点。

## 8. 时间线与逐腿结果

见本文件 §9 起（收尾时追加）。
