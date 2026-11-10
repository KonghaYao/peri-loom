#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Append ``revision_10`` to the revision-9 criteria tree without moving a single line.

The only legal textual change in this revision is a new top-level key at the very end of
the file (design §6.4).  Everything above the root's closing brace is copied byte for byte
from the frozen revision-9 file, so the 40 ``criteria_line`` anchors recorded in
``checks/thresholds.json`` keep pointing at the same lines and the same literals.

Run:
    python3 -B rev10/scripts/make_rev10_criteria.py --rev9 <rev9/criteria.json> \
        --out rev10/criteria.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib

REV9_SHA256 = "b0ba48200f155296c2f2b6f87c43e71a50ed6d8e8c4135959b10afc74bf5a4b5"
REV9_FREEZE_SHA256 = "8fb3275f67456df6eceb6f41ade77eba2577fc066d9d2bf60d916393463bff3e"

REVISION_10 = {
    "revision": 10,
    "epoch": "r84-rev10",
    "supersedes": {
        "revision": 9,
        "criteria_sha256": REV9_SHA256,
        "freeze_sha256": REV9_FREEZE_SHA256,
    },
    "reason": (
        "rev9 的冻结仪器在执行中暴露出 7 项结构缺陷（A/B/C/D/E/F/G），使 84 腿在任何平台行为下都不可能"
        "给出可用判决；rev10 只修仪器与证据钉法，不改任何阈值、样本量、统计口径、腿序或门强度。"
        "另有一项在 Gate 0-REAL 上发现的判据前提错误（cursor 帧不含 query_duration_ms），"
        "以「补偿性收紧」替换，见 cursor_span_premise_correction。"
    ),
    "instrument_only": True,
    "invariants": {
        "thresholds": "40 个 (name,value) 与 criteria_line_text 逐字不变；thresholds.json 与 checks/thresholds.json 逐字节不变",
        "sample_sizes": "F1/L1 125、B1 60、H1 20、W1 20、X1L 4×50、X1S 8×500/3200 timed/4000 raw/16 块/8 客户端（逐字沿用 rev9）",
        "statistics": "tm10、线性插值分位、bootstrap 2000/seed 20261108、Fisher 单侧、tail 4.0 ms、slow 带、np_tail_band 逐字不变",
        "leg_plan": "legs/plan.txt 逐字节不变（84 腿 / 端口 25000–25083 / B1 8 元素 legs_order）",
        "candidate": "e5607b14 不改一个字节；两侧二进制不改一个字节",
        "appendix_c": "r84-criteria-rev10.md 的 appendix C 只重放 rev9 的 42 个 op（逐字节相同的 merged tree），rev10 的追加由本文件的顶层键承载，不进入 replay",
    },
    "instrument_fixes": {
        "A": "pipeline entry 计数改读 HTTP v3 的 results；request_entries 由请求体条目数得出（不是响应长度）；未知形态抛 PipelineShapeError，腿 FAIL 且不得产出 (0,0,0,0)",
        "B": "Measurement 改为属性访问（具名 helper）；谓词 not in (None, masked_sha) 逐字保留，只影响 outcome 标签，不进入任何估计量",
        "C": "五戳以 leg.txt 为正本、meta.json.stamp 为副本，两者必须存在且逐字相等；新增 G6.16 与冻结值逐条比对（闭合 V12）；缺失/不等由 NOT_PROVEN 收紧为 FAIL",
        "D": "legs/LEDGER.jsonl 从 frozen_files 移入 append_only_files（baseline 0 字节）；G1.9 其余 18 项仍逐字节；新增 G1.12（前缀 + 逐行可解析）与 G6.17（git 历史前缀重放）",
        "E": "protobuf wire 级 entry 计数：PipelineResp.field3 → StreamResult(1 ok / 2 error) → StreamResponse(1..8，冻结 scope 只允许 1/2) → ExecuteStreamResp.result(1) → StmtResult",
        "F": "protobuf 掩码下钻到 StmtResult.field4 / field8；真实响应上零 span 必须报错而不是静默；真实 40 B body 的 duration span 必须为 1",
        "G": "cursor response_step_count 改为结构扫描（step_begin 帧数），不再由掩码 key 数反推；G5.7 与结构扫描值比较",
    },
    "extension_invariants": {
        "response_entry_invariant_x1": {
            "id": "r84-rev10-entry-invariant-x1",
            "applies_to": [
                "X1L.ladder|json-pipeline",
                "X1S.c8-sustained|json-pipeline",
            ],
            "coverage_note": (
                "X1L 的 200 个 timed 样本携带 entry 字段并逐条受检；X1S 的 sustained driver 记录"
                "（block/offset/worker/duration_ns/bytes/ok）**不含** entry 字段，扩展不变量在其上"
                "不可求值，属显式登记的覆盖边界（X1S 仍受 G2.10 的 3,200 timed / 16 块与 G5.7 的"
                "掩码字节常量性约束）。若未来 sustained 记录补上 entry 字段，G5.9 自动开始校验。"
            ),
            "expected": {
                "X1L.ladder|json-pipeline": {
                    "request_entries": 2,
                    "execute": 1,
                    "close": 1,
                    "error": 0,
                },
                "X1S.c8-sustained|json-pipeline": {
                    "request_entries": 2,
                    "execute": 1,
                    "close": 1,
                    "error": 0,
                },
            },
            "rule": "与 performance.response_entry_invariant.rule 同一判据：execute == request_entries - close、close == 1、error == 0、total == request_entries",
            "gate": "G5.9",
            "added_by": "coordinator ruling R1 (2026-11-06): gate the X1 shapes without moving a criteria line",
            "note": (
                "performance.response_entry_invariant.expected 保持 rev9 字节不变（插入 X1 会移动 40 个 "
                "criteria_line）；X1 的记账由这条追加的扩展不变量 + G5.9 强制，因此 84/84 腿的 pipeline "
                "entry 记账全部受门禁"
            ),
            "mode": "no_platform_exemption",
            "mode_semantics": "X1 的 error entry 不是已知平台缺陷的签名；任何 error>0 一律 FAIL，不映射 NP-PLATFORM",
        }
    },
    "cursor_span_premise_correction": {
        "id": "r84-rev10-cursor-span-premise",
        "discovered_by": "Gate 0-REAL（真实栈、真实响应体，rev10/gate0/real-bodies/records/G0-R6.json）",
        "before": "performance.byte_invariant.span_accounting.occurrence_rule.query_duration_ms.cursor = 每个 step 1 个（response_step_count）",
        "after": (
            "cursor 帧（/v3/cursor 与 /v3-protobuf/cursor）不含 query_duration_ms：平台只在 pipeline 的 "
            "execute StmtResult 上输出该字段（hrana_http.go:1022、hrana_protobuf.go:761、"
            "hrana_v3_json_cursor.go:254 只写 affected_row_count/last_insert_rowid）。因此 cursor 的 duration "
            "span 期望值恒为 0；step 完整性改由三项独立断言承担"
        ),
        "compensating_checks": [
            "G5.7: response_step_count 必须等于独立结构扫描的 step_begin 帧数（defect G 修复后不再是自引）",
            "G5.7: 每个 cursor timed 样本的 response_step_count 必须等于请求里的 batch step 数（H1 = 1）；丢/重一帧 step 直接 FAIL",
            "G5.7: cursor 样本的 response_mask_span_keys 必须全部落在 {baton, last_insert_rowid} 内，且 last_insert_rowid 计数为 0",
            "G5.8: H1 另要求 response_rows == 8625（冻结 fixture 的消息数，performance.response_entry_invariant.h1_extra）",
        ],
        "why_not_a_relaxation": (
            "rev9 的 cursor 期望值由掩码器自身给出（ckeys.count(\"query_duration_ms\")），断言恒真、检测力为 0；"
            "新规则把「duration span 数 == step 数」换成一个不可满足的期望值（平台不输出该字段）为 0，"
            "同时加三条此前不存在的独立断言。PASS 集合严格缩小：任何丢 step、重 step、少行、改行都会翻红"
        ),
        "gate0_evidence": "gate0/real-bodies/records/G0-R6.json（steps/rows/span keys/5 次重复的差异区间）",
    },
    "request_entries_source": "the number of entries in the request body sent to /v3/pipeline (execute entries + close); never the response length",
    "protobuf_traversal": "PipelineResp.field3 -> StreamResult.ok(1)|error(2) -> StreamResponse.close(1)|execute(2) -> ExecuteStreamResp.result(1) -> StmtResult{field4 varint, field8 fixed64}",
    "rev9_disposition": "rev9 的 12 条腿只作证据，不复用、不补跑、不并入 rev10 的判决集合；第 13 条腿为 incomplete，不重跑",
    "mask_spec_id_note": "byte_invariant.mask_spec_id 保持 r84-v9-mask-1：闭集与替换字节未变，改动只是按判据原文实现下钻",
    "identity_model": {
        "model": "content_commit + package_commit（无 git tag）",
        "content_commit": "rev10/ 下除 freeze.json、freeze.txt、MANIFEST.sha256 之外的全部冻结件",
        "package_commit": "在 content_commit 之上仅追加上述三个身份文件",
        "rule": "freeze.json.freeze_commit == content_commit；freeze.json.package_commit == package_commit；freeze_tag_object = absent（rule_3c 允许并已披露）",
        "self_check": "git diff --name-only content_commit..package_commit 必须恰好是那三个路径",
    },
    "gate0_real_bodies": {
        "status": "PASS",
        "manifest": "gate0/real-bodies/manifest.json",
        "requirement": "冻结前必须在真实栈上抓取 JSON/protobuf 的真实响应体，并证明旧实现失败、新实现正确；合成夹具一律不构成 Gate 0",
    },
    "dry_run": {
        "requirement": "冻结前必须用 schema 精确的 84 腿数据集 + 真实 git 仓库跑完整 checker 链，并逐条锁定负向控制",
        "acceptance": "VERDICT PASS / MERGE_ALLOWED true / 84 槽位结构良好 / NP-INSTRUMENT 0（除显式登记项）",
    },
}


def render(rev9_bytes: bytes, revision10: dict) -> bytes:
    """Replace the root's closing brace with ``,\\n  "revision_10": {...}\\n}``."""
    if not rev9_bytes.endswith(b"}\n"):
        raise SystemExit("rev9 criteria.json must end with a closing brace and one LF")
    body = rev9_bytes[:-2]                      # drop the final ``}`` + LF
    if not body.endswith(b"\n"):
        raise SystemExit("unexpected rev9 tail: %r" % rev9_bytes[-8:])
    dumped = json.dumps(revision10, indent=2, ensure_ascii=False, sort_keys=False)
    indented = "\n".join(("  " + line) if line else line for line in dumped.splitlines())
    return body + b",\n" + b'  "revision_10": ' + indented.encode("utf-8") + b"\n}\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rev9", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    rev9_bytes = pathlib.Path(args.rev9).read_bytes()
    digest = hashlib.sha256(rev9_bytes).hexdigest()
    if digest != REV9_SHA256:
        raise SystemExit("rev9 criteria.json sha256 %s != frozen %s" % (digest, REV9_SHA256))
    merged = render(rev9_bytes, REVISION_10)
    # the merged file must still be JSON, and the prefix must be byte-identical
    document = json.loads(merged.decode("utf-8"))
    if list(document.keys())[-1] != "revision_10":
        raise SystemExit("revision_10 is not the last top-level key")
    prefix_lines = len(rev9_bytes.splitlines()) - 1
    prefix_bytes = len(rev9_bytes) - 2
    if merged[:prefix_bytes] != rev9_bytes[:prefix_bytes]:
        raise SystemExit("prefix bytes changed")
    pathlib.Path(args.out).write_bytes(merged)
    print("rev9_sha256   %s" % digest)
    print("prefix_lines  %d" % prefix_lines)
    print("prefix_bytes  %d  sha256 %s"
          % (prefix_bytes, hashlib.sha256(merged[:prefix_bytes]).hexdigest()))
    print("merged_bytes  %d  sha256 %s"
          % (len(merged), hashlib.sha256(merged).hexdigest()))
    print("merged_lines  %d" % len(merged.decode("utf-8").splitlines()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
