# E1 独立验证证据（P0 本地卷 post-ready 恢复）

日期：2026-11-06
分支/HEAD：`feat/p0-post-ready-recovery` / `982916cd3f94698191a33e6841a17d1ddf6be5f6`

## 判定

- N1：**FAIL**（崩溃现场、evidence、plan、seal 接管正确；launcher 在 `post_seal_facts()` 处
  因缺少未声明的 Python `blake3` 模块确定性失败，单次 `--recover` 到不了 `authority_ready`/`stopped`）
- N5：**FAIL**（已命中「接管后、ready 前」窗口；新 attempt 读取新 seal、未复用 evidence；
  但 `attempt-1.post.seal` 为 null，冻结不变式不可满足，且新 attempt 未完成/未作恢复决策）
- 恢复中再次 SIGKILL（额外）：**PARTIAL**（现场未被破坏、无伪造 clean terminal；重跑以同一
  launcher 错误失败而非继续完成/恢复决策式拒绝；第 3 次 `--recover` 因真实干净停止留下的
  clean marker 走非 evidence 路径并生成 clean terminal）

总判定：**VERDICT: FAIL**

完整报告：`.peri/plans/verification-report.md`（工作区，未提交）。
原始证据：`/private/tmp/peri-w1e1-evidence/`（未删除）。

## 目录

- `n1-1-*`：N1 卷的启动/恢复/正常启动日志、各阶段现场快照、独立 `authority-verify` 输出。
- `n1-1-pre-kill/`、`n1-1-post-kill/`：注入前后的 seal 信封、authority marker、launcher 记录原件副本。
- `n5-1-*`、`x1-*`、`x2-*`：N5 与额外场景的注入结果、重跑日志、attempt 快照、最终 inspect。
- `attempts/`：n1-1、n5-1、x2-1、x2-2 的 attempt/plan/evidence/storage/platform 原件副本。
- `manifest.json`：75 个文件的源路径与 SHA-256；复制前逐文件扫描，无命中，`skipped_for_redaction=[]`。

## 未复制（按禁用清单）

`launch.json`、`connection.json`、`authority-workers.json`、`keys/*`。
