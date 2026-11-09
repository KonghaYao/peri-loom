# CP 脚本来源与适配说明（r84）

三个构造探针脚本**逐字节取自 R83 的冻结证据树**，未做任何修改：

| 脚本 | R83 源 blob（`git rev-parse f75ff67a:<path>`） | 本目录副本 sha256 |
|---|---|---|
| `CP-CR2/scripts/cp_cr2.py` | `eaec85f855bb530fa38c7d95dcbbc9e74db84f66` | `0637b2b6bbd4caee15a2d03f41e84e425ff670559ed4e72d8b155d4690e622b8` |
| `CP-CR3/scripts/cp_cr3.py` | `2d9ab6ed1e177c0a5e674395273d86af7f3164f8` | `5f5d028454e07d0bd0354f848f439320ad1d045f5fa7be3806114fec20af43e2` |
| `CP-CR4E/scripts/cp_cr4e.py` | `19d829db241777a8e0906c2949f1df7218161baa` | `421b2f8bcd587be613d879bbed75dcdf56c0cd51f159961d627385decfd064d1` |

- R83 源树：`/private/tmp/r83-construction/wt`，commit `f75ff67a`，
  目录 `docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/crash-recovery/CONSTRUCTION/`
- 取用方式：`git show f75ff67a:<path> > <副本>`（只读，未写入 `$R83`）

## 为什么可以逐字节复用

1. **判据块逐字相同**：把 R83 与 r84 的 `criteria.json` 里 `correctness.construction_probe`
   整块按 key 排序归一化后做 unified diff，**0 行差异**（见同目录 `criteria-identity.txt`）。
   这覆盖了三项的 `commands` / `success_criteria` / `on_failure` / `ordering_note` —— 包括
   CP-CR3 的 base 对照臂（`--role base`）与 CP-CR4E 的「标定阶段不得 kill -9」。
2. **所有 r84 差异都是 argv**：脚本不硬编码 R83 的任何路径、端口、二进制或结论数字。
   run 目录、输出目录、`dev.py`、平台、worker、`peri`、端口、seed 脚本、launcher 日志、
   diag 目录、凭证文件全部由命令行参数传入；`--interval-ms` / `--cycles` / `--label` 有默认值，
   本轮按 r84 的判据块显式传 `--interval-ms 1000 --cycles 3`。
3. **不沿用任何 R83 数字**：脚本只产出本次运行的观测值；`README.md` 里的期望值全部来自
   r84 的判据块与本次实测，不引用 R83 结论。

因此「适配」= 用 r84 的 argv 调用同一份冻结脚本。任何未来的修改必须在此文件追加新行并重算 sha256。

## 运行包装器

`run-cp-cr2.sh`、`run-cp-cr3-cand.sh`、`run-cp-cr3-base.sh`、`run-cp-cr4e.sh` 固定了 r84 的
argv、端口与目录约定（可用 `R84_*` 环境变量覆盖，默认值即本轮实际使用值）。
每个包装器在启动前检查端口空闲，并把命令行与退出码写入 `$D/crash-recovery/CONSTRUCTION/<ID>/argv.json`。

- 端口：CP-CR2 `24200`、CP-CR3 候选 `24210`、CP-CR3 base 对照 `24211`、CP-CR4E `24212`
  （全部落在 `criteria.json` 的构造探针端口段内）
- 重试：`R84_CP_ATTEMPT=<n>`；第 1 次尝试直接写 `<ID>/`，第 n>1 次写 `<ID>/attempt-<n>/`，
  run 目录加 `-attempt<n>` 后缀。**所有尝试全部保留，不删除。**
