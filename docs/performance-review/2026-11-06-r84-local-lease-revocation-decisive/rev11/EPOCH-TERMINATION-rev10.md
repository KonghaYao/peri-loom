# EPOCH-TERMINATION-rev10 — rev10 纪元终止登记（无判决）

本文件登记 revision 10 的终止事实、根因链、复现证据与边界。rev11 是独立 epoch：**不继承 rev10
的任何腿数据**，也不回溯修改 rev10 的任何字节。

## 1. 结论

- **rev10 无判决（NO_VERDICT）**：`measurement_legs_at_freeze = 0`，一条测量腿都没有跑。
- 终止原因是**包级仪器缺陷**，不是测量结果：`freeze.txt` 的 `freeze_tag_object` 值被
  `value.strip().split()[0]` 截断，G6.13/G6.16 把它当作 git 对象名，必然 FAIL。
- rev10 的冻结包（`rev10/freeze.json`、`freeze.txt`、`MANIFEST.sha256`）、复验证据
  （`rev10-run/`）与判决文档全部保持原字节；本文件只新增登记，不修改任何既有文件。
- rev11 不新增 `_prior-epoch-r84-rev10/MANIFEST.sha256`：rev10 贡献 0 条腿，0 字节 manifest
  会成为第二个 LEDGER 式陷阱。prior-epoch census 仍为 **47**（rev8 35 + rev9 12）。

## 2. 根因链（缺陷 INSTRUMENT-DEFECT-01）

```text
rev10/scripts/make_rev10_freeze.py:458
    freeze_tag_object=absent（rule_3c 允许；content/package 双提交见 H-decisions H-2）
        └─ 'absent' 与全角 '（' 之间没有 ASCII 空格
rev10/legs/scripts/leglib.py:70
    value.strip().split()[0] -> 'absent（rule_3c'
rev10/checks/check.py:587
    fields.setdefault(name, value.strip().split()[0] ...) -> 'absent（rule_3c'
rev10/checks/check.py:3497-3516（G6.13）
    tags = ['absent（rule_3c']；不是 'absent' -> 走 cat-file 分支
rev10/checks/check.py:3528-3594（G6.16）
    freeze_tag = 'absent（rule_3c'；!= 'absent' -> git cat-file -t 失败 -> FAIL
rev10/checks/check.py:4816-4833（判决映射）
    G6.16 FAIL -> NOT_PROVEN(NP-VOID) -> MERGE_ALLOWED: false
```

`freeze.json` 的 `identity_model.freeze_tag_object` 是 `absent`（干净的 JSON 值），但 G6.16 只读
`freeze.txt` 的解析结果；`freeze.txt` 与 `freeze.json` 的跨表示不一致因此无人发现。rev11 用
V15 的「跨表示一致性 + 正面 G6.13/G6.16 PASS + 负向对照」闭合这个缺口（H-18）。

## 3. 复现命令与观测

在 `rev10/` 下执行（只读）：

```bash
grep -n 'freeze_tag_object' freeze.txt
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import sys; sys.path.insert(0,'checks'); import check
print(repr(check._freeze_txt_fields(open('freeze.txt',encoding='utf-8').read())['freeze_tag_object']))"
PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import sys; sys.path.insert(0,'legs/scripts'); import leglib
print(repr(leglib.frozen_identity()['freeze_tag_object']))"
git -C /private/tmp/r84-construction/wt cat-file -t 'absent（rule_3c'; echo "exit=$?"
```

实测输出：

```text
34:freeze_tag_object=absent（rule_3c 允许；content/package 双提交见 H-decisions H-2）
'absent（rule_3c'
'absent（rule_3c'
fatal: Not a valid object name absent（rule_3c
exit=128
```

用 rev10 的生产者代码路径（`leglib.frozen_identity()` 读真实 `freeze.txt`）产出一条合成腿并跑
**未改动** checker：`G6.16 = FAIL`、`G6.13 = NOT_PROVEN`、判决映射
`NOT_PROVEN(NP-VOID)`、`MERGE_ALLOWED: false`。rev11 的 V15 负向对照用同一逻辑复现该结果
（证据见 `rev11-run/verify/v15/` 与 `rev11-run/verify/rev10-defect-repro/`）。

## 4. rev10 关键 sha256 清单

| 文件 | sha256 | lines / bytes |
|---|---|---|
| `rev10/criteria.json` | `f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff` | 7,357 / 432,839 |
| `rev10/thresholds.json` | `bf17e9a532b780fc58fd63fb8596c5b2e47cf7b7730bd827dc29c5856df7655e` | 726 / 26,162 |
| `rev10/checks/check.py` | `05c1393634d060937a61a14e90a157a1bdec8db4fb75b4ad9518872db476d5f3` | 6,763 / 340,168 |
| `rev10/checks/second_impl.py` | `591ff6443cf2fb839ba377efd410f3f6fd03da8d418558840410ec7c5d74e76f` | 482 / 17,846 |
| `rev10/checks/check-pins.json` | `297bfa95dbeec6b450728e7b221942cd0bce51b7d5377285ce8884af9381a12a` | 399 / 13,011 |
| `rev10/legs/plan.txt` | `d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1` | 86 / 3,663 |
| `rev10/freeze.json` | `a354db390f1e0968b07ad4da22ca1a6b3c24ed6c7992400e8cdc0e9b4260e2eb` | 241 / 10,162 |
| `rev10/freeze.txt` | `e97d5df6a843772116c497c518ca448b76c2f830383c77b80a90d6f2520edfa3` | 130 / 9,722 |
| `rev10/MANIFEST.sha256` | `78c6b53995db55eb4ee6a8b10d8bf0f39e2426375eb57055457870f046cd9bb0` | 46 / 4,482 |
| `rev10/gate0/real-bodies/manifest.json` | `7830c33e3cf6bcbafb8861eba97587d79d7a9bfb87dab6990d1e18adb54e5370` | 795 / 54,621 |
| `rev10/design/r84-rev10-criteria-design.md` | `179d69441b588076207c2539ed037e4c11d3d4acdc8b26d2f6d299867ad3c05e` | 963 / 67,679 |

权威链：`e634bccf`（content）→ `ed9695f4`（package）→ `2d420fff`（finalize）→ `1dd9c089`
（复验证据归档）。两次 `git diff --name-only` 都恰好是 `rev10/{MANIFEST.sha256, freeze.json,
freeze.txt}` 三个路径。

## 5. 未改动声明

rev11 工作开始前与结束后各生成一次 `rev11-run/verify/rev10-tree.sha256`（对 `rev10/`、
`rev10-run/`、`rev9/`、`rev9-run/`、`deviations.md`、`round-r84-verdict.md`、
`round-r84-rev9-verdict.md` 全树逐文件 sha256），两次 `diff` 必须为空（`rev10-tree.diff` 0 行）。
`git diff --quiet -- <这些路径>` 在开工前后都必须退出 0。

## 6. 无 tag

`git tag | wc -l` = **41**（全部为既有 tag），`git tag | grep -i r84 | wc -l` = **0**。
rev10 与 rev11 都不创建 tag；`freeze_tag_object=absent` 是 rule_3c 允许的、已披露的值。

## 7. 授权范围

- 不回溯改判：rev10 的 `round-r84-verdict.md`、`round-r84-rev9-verdict.md`、`deviations.md`
  保持原字节。
- 不删除证据：`rev10/`、`rev10-run/`、`rev9/`、`rev9-run/` 全树保留。
- 不把 rev10 当作 rev11 的起点：rev11 的 84 条腿必须全部重跑（`revision_10_reuses_revision_9_legs
  = false`，同理 rev11 不复用 rev10 的 0 条腿）。
- rev11 只修身份仪器：`criteria.json`、`checks/check.py`、`checks/second_impl.py`、两份
  `thresholds.json`、`legs/plan.txt` 与 rev10 逐字节相同。
