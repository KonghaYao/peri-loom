# Gate 0 — revision 10（只保留真实响应体）

revision 8/9 的 Gate 0 有两处闭环错误，本轮整体作废并用 Gate 0-REAL 取代：

1. **Gate 0-ENTRY 的夹具由被测实现生成**：`{"baton":…,"pipeline":{"entries":[…]}}` 与被测计数器同错，
   于是「两个独立实现」一致地错。
2. **Gate 0-BYTE 的 protobuf 夹具是扁平编码**：`tag(8,1)` 写在顶层，而真实响应的 field 8 在四层嵌套内。

## Gate 0-REAL 的输入与断言

- 栈：`dev.py --no-build --listen 127.0.0.1:25100`，全新 run 目录 + 全新 seed
  （fixture 复核 `threads=201 / messages=8625 / chars=20177009`）。
- 二进制：平台 `a51b5725…`、worker 候选 `b6952052…`、worker 基线 `1330e399…`、
  launcher `10c44c8a…`、seed 脚本 `092c2ad7…`（manifest 记录现值）。
- 6 个 case × 5 次重复：F1 json、F1 protobuf、B1 json、L1 json、W1 json、H1 cursor。
- 断言：
  - JSON：顶层键集合 `{baton, results}`；entry 计数；掩码键闭集；掩码后 5 次逐字节相同。
  - protobuf：顶层 field 序列 `[3,3]`；**无 field 1（无 baton）**；每个 execute 有 field 8；
    duration span 数 == execute 数。
  - H1：结构扫描 1 个 step、8,625 行、0 个 duration span、1 个 baton span。
- 对照片（同一份字节）：冻结的 rev9 实现必须
  - JSON 计数器返回 `(0,0,0,0)`；
  - protobuf 计数器抛 `UnicodeDecodeError`，掩码器返回 0 个 span。

## 结果（冻结前一次）

| case | 场景 | 协议 | 新实现 | 旧实现 | 备注 |
|---|---|---|---|---|---|
| G0-R1 | F1.select-1 | json-pipeline | `(1,1,0,total 2)`，1 span | `(0,0,0,0)` | 312 B 级真实回复 |
| G0-R2 | F1.select-1 | protobuf-pipeline | `(1,1,0,2)`，`field-8-fixed64` ×1 | `UnicodeDecodeError` + 0 span | 40 B |
| G0-R3 | B1.batch-20 | json-pipeline | `(20,1,0,21)`，20 span | `(0,0,0,0)` | |
| G0-R4 | L1.list-20 | json-pipeline | `(1,1,0,2)`，1 span | `(0,0,0,0)` | rows=40 |
| G0-R5 | W1.insert | json-pipeline | `(1,1,0,2)`，2 span（duration + rowid） | `(0,0,0,0)` | `last_insert_rowid` 是字符串 `"6"` |
| G0-R6 | H1.content-20mb | json-cursor | steps=1、rows=8,625、1 span（baton） | step 数由掩码反推（恒真） | 20.6 MB |

详见 `gate0/real-bodies/manifest.json`（status / mismatches / 端口前后 / 资源预检 / 二进制 sha /
durability_source / 配额 / launcher_stop）与 `records/G0-R*.json`。

## 仍然继承的 Gate 0

- **Gate 0-X1**（并发 instrument gate，`_gate0-x1-run1/2`）不变：三条数值检查（repeat ≤ 0.10、
  slow_rate ≤ 0.35、idle gap/refill/校准）+ 「缺失即 NP-INSTRUMENT」的不对称规则。
- Gate 0 **不是**测量腿：不写 `legs/`、不写 LEDGER、不消耗重跑预算。
