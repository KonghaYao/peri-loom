# checks/ — revision 10 checker

`check.py` 是 r84 的执行检查器；`second_impl.py` 是**独立第二实现**（统计 + 掩码 + entry 计数）；
`check-pins.json` 冻结所有输入的 sha256/lines/bytes，`thresholds.json` 是 40 个阈值的静态钉。

## 运行模式

| 模式 | 作用 |
|---|---|
| `--legs DIR --criteria FILE [--r83-root DIR]` | campaign 判决（无腿时 `STATUS: NO_LEGS` + exit 3） |
| `--legs DIR --freeze FILE --freeze-txt FILE` | **只用于干跑**：非默认 freeze 文件必须声明 `identity_frame="dryrun"`（G1.0） |
| `--self-test` | T1–T35 单元/结构断言（含 revision 10 新增的 T30–T35） |
| `--crosscheck --r83-root DIR` | 与 `second_impl.py` 对拍：统计 + JSON/protobuf 掩码 + entry 计数 + **真实 body** + 400 个非法域样本 |
| `--self-check-mutation` | 9 个阈值变异 + A03 根变异，每一个都必须翻转一个固定判决 |
| `--threshold-liveness` | 每个门阈值都必须能翻转它自己的判决 |
| `--mutation-matrix-rev10`（旧名 `--mutation-matrix-v9` 仍可用） | 28 条具名变异，全部走生产代码路径（含 G1.12 与 G5.9） |
| `--legacy-r83 --r83-root DIR` | R83 只读重放（G7） |

## revision 10 新增/收紧的门

| 门 | 内容 |
|---|---|
| **G1.0** | freeze 身份帧：非默认 `--freeze` 必须声明 `identity_frame=dryrun`，否则 FAIL |
| **G1.11** | freeze.json 钉住 `check-pins.json` 与 `MANIFEST.sha256` 的 sha；pins 钉住期望的 freeze 字段（双提交模型下唯一可达方向） |
| **G1.12** | `append_only_files`：冻结前缀 sha 不变 + 每一行可 JSON 解析（`baseline_bytes=0` 时前缀检查平凡，见 README） |
| **G5.7** | cursor：`response_step_count` 是**结构扫描**值（defect G）；cursor 的 duration span 期望为 0（Gate 0 实测前提更正）；另加 step/rows/span-key 三条断言 |
| **G5.8** | pipeline：`request_entries` 来自请求；追加 `total == request_entries` |
| **G5.9** | X1 扩展 entry 不变量（`criteria.revision_10.extension_invariants`），无平台豁免；X1S 的 schema 无 entry 字段（显式覆盖边界） |
| **G6.6 / G6.12 / G6.13** | 五戳读 `leg.txt` + `meta.stamp`，缺失/不等由 NP 收紧为 **FAIL** |
| **G6.16** | 五戳与冻结值逐条比对（criteria sha、protocol sha、`criteria_commit` 存在且为祖先、`freeze_tree`、tag） |
| **G6.17** | LEDGER 的 git 历史前缀重放：第 k 个 `r84-leg:` 提交的 blob == 最终前 k 行，且该 blob 行数 == k |

判决映射不变：G5 FAIL ⇒ `FAIL`；G1/G2/G6/A 系列 FAIL ⇒ `NOT_PROVEN(NP-VOID)`；
G3 ⇒ `NP-EFFICACY`；G8 ⇒ `NP-REPORTING`；任何 NOT_PROVEN ⇒ 关闭合入通道。

## 三实现的单一 wire 契约

`driver`（`legs/scripts/harness/issue28/hrana.py`）、`checker`（本目录 `check.py`）、
`oracle`（`second_impl.py`）各自实现同一份规格，算法形态不同：

- JSON pipeline：`{"baton": …, "results": [...]}`；`pipeline.entries` 一律拒绝。
- protobuf pipeline：`field3 → StreamResult(1 ok / 2 error) → StreamResponse(1 close / 2 execute)
  → ExecuteStreamResp(1) → StmtResult{4 varint, 8 fixed64}`。
- 掩码闭集：JSON `{query_duration_ms, last_insert_rowid, baton}`（按值类型，接受带引号的数字）；
  protobuf `{field4, field8}`，只改值字节。

## 证据

- 真实 body：`../gate0/real-bodies/`（6 例，含旧实现对照片）。
- 干跑：`../dry-run/`（验收摘要、17 条负向控制）。
- 身份：`../freeze.json`、`../freeze.txt`、`../MANIFEST.sha256`、`../scripts/selfcheck.py`。

## 自检

```bash
python3 -B checks/check.py --self-test --quiet
python3 -B checks/check.py --mutation-matrix-rev10 --quiet
python3 -B checks/check.py --crosscheck --r83-root /private/tmp/r83-construction/wt --quiet
python3 -B scripts/selfcheck.py
```
