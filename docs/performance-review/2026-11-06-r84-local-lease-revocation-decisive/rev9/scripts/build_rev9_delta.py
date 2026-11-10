#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One-shot builder for rev9/r84-criteria-rev9.md (the revision-9 delta document).

Why a builder instead of hand-editing: the revision-9 op list has to be *mechanical*
(only ``add`` / ``replace``, every path resolvable against the pristine R83 tree so that
``apply_indep`` stays meaningful), and three of the revision-8 ops carry values that
revision 9 has to extend.  Folding those extensions into the revision-8 op values is the
only way to keep ``apply_seq == apply_indep == criteria.json`` (check G1.6); the
alternative - appending ops that target nodes revision 8 itself introduced - makes
``apply_indep`` raise, because it resolves every path against R83.

Inputs (read-only):
  $D/r84-criteria-delta.md      revision-8 delta; supplies the verbatim appendix-C block
                                (26 ops + A01..A24 + assertion_eval_contract) and the
                                verbatim literal ``thresholds`` block.
  R83 criteria.json             the pristine base every op is resolved against.

Output: rev9/r84-criteria-rev9.md  (prose + 4 fenced json blocks)

The output is frozen; this script is kept only so the delta can be re-derived and audited.
It is *not* the normative source: after freezing, the delta document is.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

JSON_BLOCK_RE = re.compile(r"```json\n(.*?)```", re.S)


def load_blocks(path):
    text = open(path, encoding="utf-8").read()
    out = []
    for m in JSON_BLOCK_RE.finditer(text):
        try:
            out.append((m.group(1), json.loads(m.group(1))))
        except ValueError:
            continue
    return out


def find_appendix_c(blocks):
    for raw, obj in blocks:
        if isinstance(obj, dict) and "post_merge_assertions" in obj:
            return raw, obj
    raise RuntimeError("revision-8 delta carries no appendix-C block")


def find_thresholds(blocks):
    hits = [obj for _, obj in blocks if isinstance(obj, dict) and list(obj.keys()) == ["thresholds"]]
    if len(hits) != 1:
        raise RuntimeError("expected exactly one literal thresholds block, got %d" % len(hits))
    return hits[0]


def dumps(obj):
    """The Pinned style of every r84 json file: indent=2, no ascii escaping, one trailing LF."""
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


# --------------------------------------------------------------------------------------
# revision-9 node values
# --------------------------------------------------------------------------------------

MASK_SPEC_ID = "r84-v9-mask-1"

BYTE_INVARIANT = {
    "id": "r84-rev9-byte-invariant",
    "implements": "performance.void_conditions[4] 的原文「响应字节与参考值不符（掩码 query_duration_ms 后必须逐字节相同）」；rev9 只把它实现成可执行规格，不新增门槛",
    "mask_spec_id": MASK_SPEC_ID,
    "replaces": "revision 8 的 checks/check.py G5.7 直接比较**未掩码**的 response_bytes 并要求跨腿恒定（checker 自增约束，criteria / checks/README.md / delta 均无该要求）；rev9 按本块重写，response_bytes 从此**只报告**，不参与任何门禁",
    "json": {
        "scope": [
            "F1.select-1|json-pipeline",
            "L1.list-20|json-pipeline",
            "B1.batch-20|json-pipeline",
            "H1.content-20mb|json-cursor",
            "W1.insert|json-pipeline"
        ],
        "algorithm": "字符串感知的单遍字节扫描：只有在字符串外、且处于对象键位置时才匹配下列键名；只替换值 token 的字节，其余字节原样拷贝，**不重新序列化**",
        "masked_keys": [
            {"key": "query_duration_ms", "value_kind": "number", "replacement_bytes": "0"},
            {"key": "last_insert_rowid", "value_kind": "integer", "replacement_bytes": "0"},
            {"key": "baton", "value_kind": "string", "replacement_bytes": "\"<MASKED>\""}
        ],
        "closed_set": "掩码键集合是闭集；不得在运行中扩充。任何其它键、任何行值、列名、状态位都必须原样进入 SHA-256",
        "forbidden": [
            "用会匹配字符串内容的朴素正则/子串替换",
            "把 JSON 解析成对象再重新序列化（会改变键序、转义与数字字面量）",
            "按样本挑选掩码集合"
        ]
    },
    "protobuf": {
        "scope": ["F1.select-1|protobuf-pipeline"],
        "algorithm": "wire 级 walker：按 tag/length 遍历 StmtResult，只改下列字段的**值字节**，tag 与长度字节原样保留",
        "masked_fields": [
            {"field": 8, "name": "query_duration_ms", "wire_type": "fixed64",
             "replacement_bytes": "8 x 0x00"},
            {"field": 4, "name": "last_insert_rowid", "wire_type": "varint",
             "replacement_bytes": "同字节长度的 varint 0（值字节全 0x80、末字节 0x00）"}
        ],
        "forbidden": ["重排字段", "删除字段", "改写未知字段", "重新编码整条消息"]
    },
    "span_accounting": {
        "fields": ["mask_spec_id", "response_masked_sha256", "response_masked_bytes",
                   "response_mask_span_count", "response_mask_span_keys", "response_step_count"],
        "occurrence_rule": {
            "query_duration_ms": {"per_execute_entry": 1,
                                  "cursor": "每个 step 1 个（response_step_count）",
                                  "protobuf": "field-8-fixed64，每个 execute 1 个"},
            "last_insert_rowid": {"exact": {"W1.insert|json-pipeline": 1},
                                  "otherwise": 0,
                                  "protobuf": "field-4-varint"},
            "baton": {"allowed": "0 / 1 / 每个 entry 1 个 / 每个 entry 1 个 + 顶层 1 个",
                      "note": "只有字符串值的 baton 被掩码；\"baton\": null 不算，也不补造字节"}
        },
        "check": "span_count == len(span_keys)；span_keys 只能取闭集内的键；duration 的 span 数必须等于 execute 数（cursor 为 step 数），因此丢一个 execute 会直接把这条断言打红",
        "rule": "response_mask_span_count 必须等于**独立的第二遍结构扫描**在同一响应字节里找到的、上述闭集键的出现次数；两者相等才证明「该掩的恰都被掩、不该掩的一个没掩」",
        "independent_scan": "第二遍扫描不得复用掩码器的中间状态（实现见 checks/second_impl.py 与 checks/check.py 的独立实现）",
        "mismatch_effect": "FAIL；不得改掩码集合来迁就实现"
    },
    "gate_rule": [
        "同一 (scenario, protocol) 的全部 timed 样本（跨两臂、两轮、全部腿）的 response_masked_sha256 必须等于唯一参考值；出现两个及以上取值 ⇒ FAIL（不是 void）",
        "payload_probe.byte_identity.consistent 必须为 true 且 comparisons >= 2；false ⇒ FAIL；null 或 comparisons < 2 ⇒ NOT_PROVEN(NP-BYTE)",
        "掩码 span 计数与独立扫描不符 ⇒ FAIL（先于哈希比较；能直接抓到丢 entry / 少 step）",
        "负向控制：改动任一未被掩码的字节（行值 / 列名 / 状态位 / 分隔符）⇒ 必须 FAIL；只改 query_duration_ms ⇒ 必须 PASS",
        "response_bytes 只报告，不参与任何门禁"
    ],
    "discovery_gate0": {
        "id": "Gate 0-BYTE",
        "procedure": "同一请求连发 5 次，逐字节 diff；差异区间的并集必须**恰好等于**声明的掩码 span 集合（键集合与字节区间都要相等）",
        "failure": "任何未声明差异 ⇒ NOT_PROVEN(NP-BYTE)，不得开跑；不得事后扩掩码集合",
        "evidence": "rev9/gate0/byte-spans/",
        "note": "NEW-3：revision 8 的 raw.jsonl 不含响应 body，因此 Gate 0-BYTE 用「记录形状 + wire 语法」的合成夹具做发现式检查，并声明它不替代真实栈的再次发现（真实栈的 span 计数由 G5.7 的逐样本独立扫描在 campaign 期间持续核对）"
    },
    "why_this_does_not_hide_a_regression": [
        "被掩码的三个字段不参与任何门禁统计：延迟取 duration_ms，行数取解析后的 rows，entry 数取 response_execute_entries",
        "非掩码字节全部进入 SHA-256；掩码键集合是闭集且由 Gate 0-BYTE 的差异发现得到，不是假设",
        "两臂使用同一个 mask_spec_id 与同一套掩码实现（driver 内同一函数）",
        "负向控制证明检测能力仍在：改动非掩码字节必须 FAIL",
        "span 计数与独立结构扫描相等，堵住「多掩一个键来掩盖差异」的路径"
    ]
}

RESPONSE_ENTRY_INVARIANT = {
    "id": "r84-rev9-entry-invariant",
    "rule": "每个 pipeline timed 样本必须满足 response_execute_entries == request_entries - response_close_entries，且 response_close_entries == 1，且 response_error_entries == 0",
    "expected": {
        "B1.batch-20|json-pipeline": {"request_entries": 21, "execute": 20, "close": 1, "error": 0},
        "F1.select-1|json-pipeline": {"request_entries": 2, "execute": 1, "close": 1, "error": 0},
        "F1.select-1|protobuf-pipeline": {"request_entries": 2, "execute": 1, "close": 1, "error": 0},
        "L1.list-20|json-pipeline": {"request_entries": 2, "execute": 1, "close": 1, "error": 0},
        "W1.insert|json-pipeline": {"request_entries": 2, "execute": 1, "close": 1, "error": 0}
    },
    "h1_extra": "H1.content-20mb|json-cursor 另要求 response_rows == 8625（冻结 fixture 的消息数）",
    "field_source": "raw.jsonl 每条记录新增 request_entries / response_execute_entries / response_close_entries / response_error_entries；driver 见 legs/scripts/harness/issue28/runner.py 的 _pipeline_measurement",
    "mode": "platform_known_gap_error_entry_signature",
    "mode_semantics": "归因结论（stageB-fail-analysis/corrigendum-1.md COR-1、drop-entry-verification.md P1-P8）：revision 8 的 B1 三腿**没有丢条目**——每个被拒的顶层 execute 被平台按 Hrana 语义替换为一条 77 B 的 type=\"error\"、code=quota_exceeded step entry（HTTP 仍 200），随后被 runner 的 batch 分类覆盖成 row_count_mismatch，使 void_conditions[1] 不可达。",
    "mode_rule": "只有当违规样本的 response_error_entries > 0（即 Branch B 的 error-entry 签名成立）时才允许映射为 NOT_PROVEN(NP-PLATFORM)；response_error_entries == 0 的记账不符属**未解释**，一律 FAIL（比设计文档的 Branch B 处置更严）",
    "mode_b_scenarios": ["B1.batch-20|json-pipeline"],
    "mode_change_control": "mode 与 mode_b_scenarios 在冻结时固定，运行中不得更改，也不得据实测结果切换分支",
    "void_interaction": "带 quota 类 error entry 的样本同时命中 void_conditions[1]（该腿 VOID、可按 retest_rule 重跑）；G5.8 只对**未被 void/fail 覆盖的 good 样本**求值，因此 VOID 腿不会被 G5.8 二次判 FAIL",
    "discovery_gate0": {
        "id": "Gate 0-ENTRY",
        "procedure": "用冻结的 entry 模板（ok execute ≈243.5-243.7 B、error entry 77 B、请求体 1413 B）生成 B1 形状的 pipeline 响应；对每种形态断言：quota 替换必须被识别为 error_entry>>0 且 classify_record 归 void；无替换必须 20/1/0；整条删除必须被判 FAIL",
        "failure": "任一断言不符 ⇒ NOT_PROVEN(NP-INSTRUMENT)，不得开跑",
        "evidence": "rev9/gate0/entry-parity/",
        "does_not_prove": "本 Gate 不重新测量平台（Branch 归因引用归档报告）；它证明的是 rev9 的仪器能区分「替换」与「删除」，以及修订后的 runner 不再覆盖 step 级 error_code"
    }
}

RERUN_LAYOUT = {
    "id": "r84-rev9-rerun-layout",
    "scope": "只用于 performance.void_conditions 列出的条件；fail_conditions 与性能不达阈值都不得重跑",
    "budget": {"max_reruns_per_slot": 2, "max_attempts_per_slot": 3},
    "slot_layout": {
        "accepted": "legs/<leg_id>/ 只保留被接受的尝试（leg.txt / meta.json / raw.jsonl / summary.json / metrics.json 等）",
        "void": "每次作废尝试整体移入 legs/<leg_id>/void/attempt-<k>/（k 从 0 起），字节不变；不得删除",
        "forbidden": "禁止顶层 <leg_id>-rerunN 目录；顶层腿目录数恒为 84"
    },
    "meta_fields": ["rerun_index（0|1|2）", "void_attempts[]：k / raw_sha256 / void_reasons / start_utc / end_utc / commit"],
    "ledger": {
        "rows": "每槽位恰好一行，共 84 行",
        "fields": ["leg_id", "scenario", "arm", "round", "index", "rerun_index", "raw_sha256",
                   "soak_raw_sha256", "start_utc", "end_utc", "void_attempts[]", "commit"],
        "no_duplicate": "同一个 leg_id 不得出现第二行（G6.8）"
    },
    "immediate_rerun": "一旦 VOID，必须在开始下一条槽位之前完成同一槽位的下一次尝试；这样 LEDGER 的 start_utc 仍严格单调（G6.9）",
    "port": "复用该槽位在 plan.txt 里分配的端口；preflight 必须 port_listening_before=false（上一栈已停）",
    "commit_prefix": {
        "accepted_attempt": "r84-leg:",
        "void_attempt": "r84-void:",
        "campaign_closing": "r84-campaign:",
        "rule": "r84-void: 不匹配 rule_8 的 r84-leg: 语法，因此 VOID 尝试的提交不参与 G6.10 的 per-leg 提交窗口；接受尝试的 r84-leg: 提交仍必须落在其窗口内"
    },
    "slot_exhausted": "第 3 次尝试仍 void ⇒ 该槽位耗尽 ⇒ 对应门 NOT_PROVEN(NP-VOID)",
    "ledger_anchors": {
        "G6.14": "void_attempts[*].raw_sha256 必须等于 void/attempt-k/raw.jsonl 的实测 sha256",
        "G6.15": "LEDGER 行的 rerun_index 必须等于接受尝试 meta.json 的 rerun_index"
    }
}

B1_PACING = {
    "id": "r84-rev9-b1-pacing",
    "classification": "测量条件变更（pre-freeze），**不是放宽**：阈值、样本量（60/腿）、统计口径、配额、腿数与 legs_order 全部不变",
    "approved_by": "协调者裁定 A1（2026-11-09）；授权原文见 revision_9.user_authorization_quote",
    "rejected_alternatives": {
        "A3_restore_n20": "拒绝：违反 revision_4.numeric_authority.sample_sizes『只允许上调』，属明确放宽，MDE 会退化到 19.4%-33.7%",
        "A4_raise_quota": "拒绝：违反 identity.quotas.mode『平台默认值，不放宽』，且会改变被测系统本身"
    },
    "schedule": {"blocks": 3, "block_samples": 20, "block_pause_seconds": 2.0,
                 "warmup_samples": 1, "payload_probe": "置于最后一块之后，且与上一块间隔 2.0 s"},
    "bucket_math": {
        "admissions_per_sample": 22,
        "admissions_per_block": 441,
        "requests_per_second": 500,
        "initial_tokens": 500,
        "refill": "500/s（admission.go:215-237）",
        "verdict": "441 < 500，块内不触顶；2.0 s 停顿补满 500 令牌，覆盖 warmup 与 payload probe 的余量"
    },
    "wall_clock": "每腿约 1.5 s 计时 + 2 x 2.0 s 停顿 ≈ 5.5 s；16 条 B1 腿合计 +64 s",
    "gate0_b1": "连续 3 条 B1 腿 rejected_requests_total 增量 = 0、rejection_reasons_total 无 rate_limit、pipeline 内无 quota_exceeded；任一非零 ⇒ 不冻结、不得靠重跑洗掉",
    "must_not": [
        "运行时调整块大小或停顿（该值在冻结前定死）",
        "把 pacing 当作性能改善的证据"
    ],
    "semantics_unchanged": "每臂每轮 4 腿 x 60 timed；timed 样本仍是背靠背的 20 连发，块内不插入任何 sleep；跨块停顿只改变样本的到达节奏，不改变每个样本的内容、顺序或统计口径"
}

GATE0_ENTRY_BYTE = {
    "id": "r84-rev9-gate0-entry-byte",
    "is_a_measurement_leg": False,
    "consumes_rerun_budget": False,
    "must_not_write": ["legs/<任何腿目录>", "legs/LEDGER.jsonl"],
    "entries": [
        {"id": "Gate 0-ENTRY", "evidence": "rev9/gate0/entry-parity/", "required": "PASS"},
        {"id": "Gate 0-BYTE", "evidence": "rev9/gate0/byte-spans/", "required": "PASS"}
    ],
    "timing": "必须在 rev9 freeze 之前完成；不成立则不得冻结",
    "status_recorded_in": "rev9/freeze.json 的 gate0_entry_byte 段"
}

SAMPLE_SIZE_INVARIANCE = {
    "id": "r84-rev9-sample-size-invariance",
    "statement": "rev9 不改变任何样本量：F1/L1 125、B1 60、H1 20、W1 20、X1L 4x50、X1S 8x500（3200 timed / 4000 raw / 16 块 / 8 客户端）",
    "b1_60_floor": "revision_4.numeric_authority.sample_sizes 的『只允许上调』继续有效；rev9 的 60 不得下降",
    "statistic": "tm10 / 线性插值分位 / cluster bootstrap 2000 次 seed 20261108 / Fisher 单侧 / tail 4.0 ms 全部逐值不变",
    "what_changed": "只有 B1 的到达节奏（b1_pacing）与证据字段（byte_invariant / response_entry_invariant）；两者都不进入统计公式"
}

REVISION_9 = {
    "revision": 9,
    "epoch": "r84-rev9",
    "supersedes_revision": 8,
    "supersedes_freeze_sha256": "a6b30dbb9c5ca11b89523d1165953633bc31c79cb0bcea3a1d52288e7cd76acf",
    "supersedes_criteria_sha256": "a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56",
    "user_authorization_quote": "/perf-iteration 不用问我，你能自动执行，就自动执行，所有的能力都授权你执行",
    "why_revision_9": [
        "revision 8 的 campaign 在 35/84 腿处终止（round-r84-verdict.md），三条独立充分理由使 rev8 不可合入：G5.7 是 checker 自增约束、B1 三腿本应 VOID、无合规重跑路径",
        "revision 9 只做三件事：把 void_conditions[4] 实现成可执行的掩码规格（G5.7 重写）、把 void_conditions[1] 恢复可达并把 entry 记账变成硬不变量（runner.py + G5.8）、给出合规的同槽位重跑布局（G2/G6 扩展）",
        "revision 9 **不改任何阈值、样本量、统计口径、配额、腿数与 legs_order 语义**；唯一非判据变化是 B1 到达节奏（A1，测量条件变更，pre-freeze）"
    ],
    "relaxations": {
        "threshold_values_changed": 0,
        "sample_sizes_changed": 0,
        "statistics_changed": 0,
        "quota_changed": 0,
        "legs_order_semantics_changed": 0,
        "measurement_condition_changes": [
            {"id": "A1", "what": "B1 由 60 连发改为 3 块 x 20 + 块间 2.0 s", "classification": "测量条件变更（pre-freeze），不是放宽", "evidence": "performance.b1_pacing"}
        ]
    },
    "tightenings": [
        "G5.8（entry 记账）新增为硬不变量：revision 8 完全没有这条",
        "void_conditions[3] 从『fixture 不完整或 L1 row_count_mismatch』收窄为『fixture 不完整』；完整 fixture 下的行数/entry 不符一律 FAIL（checker 本来就判 fail，rev9 让判据文本与实现一致）",
        "G5.7 由『未掩码 response_bytes 跨腿恒定』改为『闭集掩码后逐字节相同 + span 计数与独立扫描相等 + payload probe 三态』：删除的是一条 checker 自增约束，新增的是两条更细的约束",
        "G6.14/G6.15 新增 void/rerun 账本锚",
        "重跑布局写入判据（revision 8 只有一句 void_procedure，驱动实现的 -rerunN 与 checker 不相容）"
    ],
    "revision_8_is_unchanged": {
        "statement": "revision 8 的冻结件、35 条腿证据、round-r84-verdict.md 与 corrigendum-1.md 逐字节不变；rev9 不回溯改判 revision 8 的 35 条腿，也不把它们并入 rev9 的 PASS/FAIL 集合",
        "rev8_legs_carry": "35（34 OK + 1 VOID）",
        "rev9_reuses_rev8_legs": False,
        "reason": "rev9 的 driver 新增掩码/entry 字段，rev8 的 raw 不含这些字段，无法在 rev9 checker 下举证；因此 rev9 必须跑自己的完整 84 腿"
    },
    "epoch_semantics": {
        "frozen_before_any_leg_of_epoch": True,
        "frozen_before_any_r84_leg": False,
        "why": "冻结时刻已有 revision 8 的 35 条腿；『r84 从未开跑』不再成立，但『r84-rev9 这条 epoch 一条腿都没有』必须成立",
        "guards": [
            "G1.5 检查 freeze.frozen_before_any_leg_of_epoch == true 且 epoch 声明存在",
            "G1.11 检查 legs/LEDGER.jsonl 在冻结时为空（0 行），且不存在任何 rev9 腿目录",
            "G6.4 检查 frozen_at_utc 早于第一条腿的 start_utc"
        ]
    },
    "criteria_defect_fixes": [
        {"id": "FIX-9.1", "what": "G5.7 判据化（闭集掩码 + span 独立扫描）", "why": "revision 8 的 checker 比较未掩码 response_bytes，与 void_conditions[4] 原文冲突，真实 F1/L1 必 FAIL"},
        {"id": "FIX-9.2", "what": "runner.py 的 batch 分类顺序", "why": "void_conditions[1] 的『含 pipeline 内 quota_exceeded』子句在 revision 8 的 harness 里不可达（D-19）"},
        {"id": "FIX-9.3", "what": "同槽位 rerun 布局 + G6.14/G6.15", "why": "revision 8 不存在被冻结文本允许且不需手改 LEDGER 的重跑路径（C1）"},
        {"id": "FIX-9.4", "what": "void_conditions[3] 收窄", "why": "revision 8 把 L1 row_count_mismatch 写进 void，但 checker 实际判 fail；rev9 让文本与实现一致，方向为收紧"}
    ],
    "known_instrument_defects_disposition": {
        "R-1": "延后（不改驱动）：aggregate.py 与 checker 的 bootstrap 抽样顺序相反，声明的 ci.R_round 与 checker 相差 <=7.5e-4；判决一律以 checker 自身 CI 为准，报告标注该差异。rev9 不重写统计实现（重写会动 second_impl 对拍面）",
        "R-2": "显式声明：「第二次 --closing 必失败」不成立（git 允许空提交被拒，但不保证报错形态）；rev9 的 closing 在空暂存时 SystemExit，行为不变",
        "R-3": "显式声明：checker 不校验声明的 CI 数值，只复核点估计与门判定；报告中的 CI 仅作披露（rev9 不新增该门，属报告项）",
        "R-4": "修复（收紧）：payload_probe.byte_identity=null 或 comparisons<2 由 PASS 改为 NOT_PROVEN(NP-BYTE)；false 仍 FAIL",
        "R-5": "显式声明：生产者 Gate 0 仪器门只覆盖 5 项判据中的 2 项；rev9 不以生产者门代替 checker 门",
        "R-6": "修复（收紧，仅在生产者侧披露）：生产者 latency/retention 门不计 A 臂 fail/void，比 checker 宽松；rev9 继续以 checker 为唯一判决，生产者输出标 declared_by=r84_campaign.py 且不参与判决",
        "R-7": "消解（按更严者固定）：冻结 checks 的 soak 门按**两臂**判定，而 criteria 文本写 F 臂；rev9 采用两臂（更严），并在 revision_9 显式记录该冲突与消解，不再静默继承",
        "R-8": "修复：freeze.txt 的 drivers_sha256 行必须是 rev9 实测值（rev9 的 freeze.txt 不留过期行；drivers 清单见 legs/drivers.sha256）"
    },
    "not_retroactive": "revision 9 只对 revision 9 冻结之后的测量腿生效；不重评 revision 8 的 35 条腿，不修改其任何字节，不把 rev8 的 NOT_PROVEN 当作 rev9 的起点"
}

KG17 = {
    "id": "KG-17",
    "title": "B1 的 execute entry 记账在 revision 8 被配额拒绝与 harness 分类共同破坏（已在 rev9 闭合）",
    "fact": "revision 8 的三条 B1 腿各有 19 条 row_count_mismatch；经 drop-entry-verification.md P1-P8 与 corrigendum-1.md COR-1/COR-2 复核：平台没有丢条目，每个被 500 rps 令牌桶拒绝的顶层 execute 被替换为一条 77 B 的 type=\"error\"、code=quota_exceeded step entry（HTTP 仍 200），单条 ok execute entry 的字节数在六个分组反解为 242.4-243.7 B；runner.py:538-541 随后把 quota_exceeded 覆盖为 row_count_mismatch，使 void_conditions[1] 不可达",
    "consequence": "revision 8 的 B1 门不可计算（3/16 腿），且三条腿的分类错误",
    "closed_by": [
        "performance.b1_pacing：3 块 x 20 + 2.0 s，每块 441 次准入 < 500 令牌，消除拒绝来源",
        "legs/scripts/harness/issue28/runner.py 的分类顺序修复：step 级 error_code 不再被 batch 分类覆盖，void_conditions[1] 恢复可达",
        "performance.response_entry_invariant + G5.8：entry 记账成为硬不变量"
    ],
    "must_not": "不得把本项当作 rev9 的免责理由：rev9 中若出现 response_error_entries == 0 的记账不符，一律 FAIL；只有 error-entry 签名（error_entries > 0）才允许映射 NOT_PROVEN(NP-PLATFORM)"
}

VOID_CONDITIONS_V9 = [
    "出现 409 session_moved：窗口内出现一次即作废该腿，新栈新卷重跑；不得静默丢弃",
    "出现 429 或任何配额拒绝（含 pipeline 内 quota_exceeded）",
    "launcher-stop 非 clean、unresolved_operations=true、docker stop 退出码非 0",
    "fixture 不完整（fixture.complete != true，或 seed 的行数/字节数与冻结值不符）",
    "响应字节与参考值不符（按 performance.byte_invariant 的闭集掩码后必须逐字节相同；未掩码的 response_bytes 只报告，不参与门禁）",
    "平台/worker 二进制 sha256、launcher sha256 与冻结记录不符",
    "卷或端口复用（每条腿必须全新卷 + 重新 seed + 先探测端口）",
    "计时窗口内观测器/诊断开启（PERI_DIAG_* / PERI_NATIVE_GATE_TRACE / PERI_DURABILITY_OBSERVER / --sql-open-observer 任一非 0）",
    "worker environ 中该臂的环境变量与 arms 定义不符（例如 C 臂出现 PERI_SESSION_VALIDATION_LOCAL）"
]

FAIL_CONDITIONS_V9 = [
    "任一腿出现 outcome_unknown / HTTP 502 / 503 / audit_unavailable（本场景不应出现时）⇒ **FAIL，不是 void**；不得按 void_procedure 重跑，见 gates.*.pass_function 与 verdict_rules.retest_rule",
    "任一腿的审计链不连续（head != tail、缺号、重复）⇒ **FAIL，不是 void**；不得按 void_procedure 重跑，也不得补跑覆盖。审计链是本轮全部证据的载体，断裂的腿必须原样保留并判该场景 FAIL，见 gates.soak.pass_function、verdict_rules.retest_rule、SC-28 与 revision_4.numeric_authority.soak.fail_on",
    "任一 timed 样本的 pipeline entry 记账不符（response_execute_entries != request_entries - response_close_entries，或 response_close_entries != 1，或 response_error_entries != 0）⇒ **FAIL，不是 void**；不得按 void_procedure 重跑。唯一例外：performance.response_entry_invariant.mode == \"platform_known_gap_error_entry_signature\" 且该样本 response_error_entries > 0 且场景属 mode_b_scenarios ⇒ 该门 NOT_PROVEN(NP-PLATFORM)，整轮仍不可合入；response_error_entries == 0 的记账不符无此例外"
]

RETEST_RULE_V9 = (
    "补跑**只**用于 `performance.void_conditions` 列出的条件（session_moved=[0]；429/配额拒绝=[1]；"
    "launcher-stop=[2]；fixture=[3]；响应字节=[4]；二进制/launcher sha=[5]；卷或端口=[6]；观测器误开=[7]；"
    "worker environ=[8]）。**5xx / outcome_unknown / 503 / audit_unavailable 在 `performance.fail_conditions[0]`，"
    "审计链不连续在 `performance.fail_conditions[1]`，pipeline entry 记账不符在 `performance.fail_conditions[2]`，"
    "三者都是 FAIL、不是 void**，不得靠补跑洗掉。同一槽位最多 2 次重跑（共 3 次尝试）；第 3 次仍作废 → "
    "该场景判 NOT_PROVEN（void_exhausted）。补跑必须同参数、同顺序、新栈新卷，并按 "
    "`performance.rerun_layout` 落在**同一** `legs/<leg_id>/` 槽位（作废尝试移入 `void/attempt-<k>/`，"
    "不新建顶层 `-rerunN` 目录，不死记第二行 LEDGER）；作废腿的原始数据全部保留。"
    "性能数值不达阈值**不得**通过补跑重判。"
)


def freeze_revision_value(v8):
    """revision-8 object with only the fields revision 9 has to move, plus the new epoch keys.

    Every revision-8 key that is not listed here is carried over unchanged; that is what
    keeps the leaf diff of the block reviewable (and what stops a rewrite from silently
    dropping a record requirement).
    """
    out = json.loads(json.dumps(v8))
    out.update({
        "revision": 9,
        "epoch": "r84-rev9",
        "supersedes_freeze_sha256": "a6b30dbb9c5ca11b89523d1165953633bc31c79cb0bcea3a1d52288e7cd76acf",
        "supersedes_commit": "0de49d9aa7ff5863ca2159becbd603f6364ea9fd",
        "supersedes_frozen_at_utc": "2026-11-09T01:23:26Z",
        "revision_reason": ("revision 8 的 campaign 在 35/84 腿终止，三条独立充分理由判不可合入"
                            "（round-r84-verdict.md）：G5.7 是 checker 自增约束、B1 三腿本应 VOID、"
                            "无合规重跑路径。revision 9 修这三处（G5.7 判据化、runner 分类顺序、"
                            "同槽位 rerun 布局）并要求重跑自己的完整 84 腿 epoch；"
                            "不改任何阈值/样本量/统计口径/配额/腿序语义。"),
        "measurement_legs_at_freeze": 0,
        "measurement_legs_at_freeze_prior_epochs": 35,
        "performance_legs_started": False,
        "performance_legs_started_prior_epochs": True,
        "gate0_started": True,
        "gate0_started_note": ("Gate 0 / Gate 0-X1 已在 revision 8 完成；rev9 另做 Gate 0-ENTRY / "
                               "Gate 0-BYTE（非测量腿，不写 legs/、不写 LEDGER）"),
        "construction_probe_started": False,
    })
    out["note"] = ("revision 9 是一次 epoch 重置：不继承 revision 8 的任何腿数据，不回溯改判，"
                   "不修改 revision 8 的任何字节。revision 8 的原始 note 保留在 "
                   "revision_9.revision_8_is_unchanged 与 ../round-r84-verdict.md 中。")
    out["change_control"] = ("criteria.json / thresholds.json / checks/** / protocol.md / gate0.md / "
                             "adversarial.md / 本文件在冻结后只读；执行期间任何偏离写入 deviations.md "
                             "并显式降级")
    return out


def freeze_value(v8):
    """revision-8 ``freeze`` block with the epoch keys added; nothing removed."""
    out = json.loads(json.dumps(v8))
    out.update({
        "revision": 9,
        "epoch": "r84-rev9",
        "supersedes_freeze_sha256": "a6b30dbb9c5ca11b89523d1165953633bc31c79cb0bcea3a1d52288e7cd76acf",
        "revision_reason": ("revision 8 不可合入（35/84 腿 + 3 条独立理由）；revision 9 修判据/驱动缺陷"
                            "并要求全量重跑自己的 84 腿 epoch"),
        "frozen_before_measurement": True,
        "frozen_before_any_leg_of_epoch": True,
        "frozen_before_any_r84_leg": False,
        "measurement_legs_at_freeze": 0,
        "measurement_legs_at_freeze_prior_epochs": 35,
        "performance_legs_started": False,
        "gate0_started": True,
        "construction_probe_started": False,
    })
    mrf = out["must_record_at_freeze"]
    mrf["note"] = (
        "rev9 的内容文件（criteria.json、thresholds.json、checks/check.py、checks/second_impl.py、"
        "checks/check-pins.json、protocol.md、gate0.md、adversarial.md）的 sha256/行数/字节数记录于 "
        "rev9/freeze.txt；freeze.txt 自身 sha256 由协调者与验证者独立回查（文件不能包含自身哈希）。"
        "必须同时记录 revision=9、epoch=r84-rev9、supersedes_freeze_sha256 与 revision_reason。"
        "字节数必须现算，不得抄写。revision 8 的原始 note 保留在 "
        "revision_9.revision_8_is_unchanged 与本目录 ../freeze.txt 中。"
    )
    ms = out["must_record_at_measurement_start"]
    ms["epoch_rule"] = (
        "rev9 的 leg.txt 必须记录 epoch=r84-rev9 与 freeze_commit；freeze_commit 必须等于 freeze.txt "
        "的冻结提交；revision 8 的 35 条腿不属本 epoch"
    )
    return out


# Assertions A11 / A12 / A21 / A23 in the revision-8 appendix encode "revision 8 did not
# touch these R83 strings" / "there are exactly 6 NP ids" / "there are 26 ops".  Revision 9
# *does* touch exactly those three places, so the assertions are re-based onto the rev9
# invariant instead of being dropped: the untouched entries are still required to be
# byte-identical to R83, the legacy six NP ids must keep their relative order, and the op
# count becomes the pinned 41.
ASSERTION_OVERRIDES = {
    "A11": {
        "id": "A11",
        "desc": ("retest_rule 仍只允许 void 条件重跑、仍点名三个 FAIL 类、上限仍是 2，"
                 "且指向同槽位布局"),
        "check": ("all(s in root['performance']['verdict_rules']['retest_rule'] for s in "
                  "('fail_conditions[0]', 'fail_conditions[1]', 'fail_conditions[2]', "
                  "'同一槽位最多 2 次重跑', 'performance.rerun_layout'))"
                  " and root['performance']['rerun_layout']['budget']['max_reruns_per_slot'] == 2"
                  " and root['performance']['rerun_layout']['budget']['max_attempts_per_slot'] == 3"),
    },
    "A12": {
        "id": "A12",
        "desc": ("fail_conditions[0..1] 与 void_conditions[0,1,2,5..8] 与 R83 逐字相同；"
                 "只允许 void_conditions[3]/[4] 变更与 fail_conditions[2] 新增"),
        "check": ("root['performance']['fail_conditions'][0] == "
                  "r83['performance']['fail_conditions'][0]"
                  " and root['performance']['fail_conditions'][1] == "
                  "r83['performance']['fail_conditions'][1]"
                  " and len(root['performance']['fail_conditions']) == 3"
                  " and len(root['performance']['void_conditions']) == 9"
                  " and all(root['performance']['void_conditions'][i] == "
                  "r83['performance']['void_conditions'][i] for i in (0, 1, 2, 5, 6, 7, 8))"),
    },
    "A21": {
        "id": "A21",
        "desc": ("8 个 NP ID 齐全；revision 8 的 6 个 ID 相对次序不变；三门闭集等于 "
                 "reason_priority 投影到自身集合的子序列；soak 闭集不含 REPORTING/TAIL/EFFICACY"),
        "check": ("root['performance']['statistics_v84']['reason_priority'][0:2] == "
                  "['NP-REPORTING', 'NP-VOID']"
                  " and [x for x in root['performance']['statistics_v84']['reason_priority']"
                  " if x in {'NP-REPORTING', 'NP-VOID', 'NP-INSTRUMENT', 'NP-NOT-RUN', "
                  "'NP-TAIL', 'NP-EFFICACY'}]"
                  " == ['NP-REPORTING', 'NP-VOID', 'NP-INSTRUMENT', 'NP-NOT-RUN', "
                  "'NP-TAIL', 'NP-EFFICACY']"
                  " and 'NP-PLATFORM' in root['performance']['statistics_v84']['reason_priority']"
                  " and 'NP-BYTE' in root['performance']['statistics_v84']['reason_priority']"
                  " and len(root['performance']['statistics_v84']['reason_priority']) == 8"
                  " and all(root['performance']['statistics_v84']['gate_reason_closure'][g] == "
                  "[x for x in root['performance']['statistics_v84']['reason_priority'] "
                  "if x in set(root['performance']['statistics_v84']['gate_reason_closure'][g])] "
                  "for g in ('concurrency_x1', 'soak', 'non_inferiority_latency'))"
                  " and 'NP-REPORTING' not in "
                  "root['performance']['statistics_v84']['gate_reason_closure']['soak']"),
    },
    "A23": {
        "id": "A23",
        "desc": "op 清单只含 replace/add，计数 42（revision 8 的 26 + revision 9 的 16）",
        "check": "len(OPS) == 42 and all(o['op'] in ('replace', 'add') for o in OPS)",
    },
}


def rebase_assertions(assertions):
    out = []
    for a in assertions:
        out.append(json.loads(json.dumps(ASSERTION_OVERRIDES.get(a["id"], a))))
    return out


def build_ops(v8_ops, v8_gate_latency, v8_stats, v8_triggers,
              v8_freeze_revision=None, v8_freeze=None, v8_gate_h1=None):
    ops = []
    for i, op in enumerate(v8_ops):
        op = json.loads(json.dumps(op))
        if i == 5:                                  # replace performance.gates.non_inferiority_latency
            gate = json.loads(json.dumps(v8_gate_latency))
            gate["not_proven_reasons"] = ["NP-VOID", "NP-PLATFORM", "NP-BYTE", "NP-INSTRUMENT",
                                          "NP-NOT-RUN", "NP-TAIL", "NP-EFFICACY"]
            gate["rule_b1"]["NOT_PROVEN"] = (
                "按 §4.0.1 的阶段 B：槽位耗尽 ⇒ NP-VOID；instrument ⇒ NP-INSTRUMENT；从未开跑 ⇒ NP-NOT-RUN；"
                "pipeline entry 记账不符且带 error-entry 签名 ⇒ NP-PLATFORM（整轮仍不可合入）；"
                "若同时存在「tm10 或 p50 的 CI 上界超阈」（NP-EFFICACY）与「尾率差 >= +5pp 但 Fisher p >= 0.05」"
                "（NP-TAIL），标签取 §4.0.4 序的最小元 **NP-TAIL**。本字段只列出可能成员，**不表示求值顺序**。"
            )
            op["value"] = gate
        elif i == 14:                               # add performance.statistics_v84
            stats = json.loads(json.dumps(v8_stats))
            stats["not_proven_reasons"]["NP-PLATFORM"] = (
                "平台既有行为（pipeline entry 记账不符且样本带 error-entry 签名）使门不可评估，"
                "非候选因果；整轮仍不可合入"
            )
            stats["not_proven_reasons"]["NP-BYTE"] = (
                "掩码字节不变量无法举证：Gate 0-BYTE 的差异发现不成立，或 payload_probe.byte_identity "
                "为 null / comparisons < 2（B9）"
            )
            stats["reason_priority"] = ["NP-REPORTING", "NP-VOID", "NP-PLATFORM", "NP-BYTE",
                                        "NP-INSTRUMENT", "NP-NOT-RUN", "NP-TAIL", "NP-EFFICACY"]
            closures = stats["gate_reason_closure"]
            closures["non_inferiority_latency"] = ["NP-VOID", "NP-PLATFORM", "NP-BYTE", "NP-INSTRUMENT",
                                                   "NP-NOT-RUN", "NP-TAIL", "NP-EFFICACY"]
            closures["non_inferiority_h1"] = ["NP-VOID", "NP-BYTE", "NP-INSTRUMENT",
                                              "NP-NOT-RUN", "NP-TAIL", "NP-EFFICACY"]
            stats["reason_mapping_from_r83"]["掩码字节不变量不可举证（Gate 0-BYTE / payload probe）"] = "NP-BYTE"
            stats["reason_mapping_from_r83"]["平台 error-entry 替换使 entry 记账门不可评估"] = "NP-PLATFORM"
            stats["r84_rev9_note"] = (
                "revision 9 只新增 NP-PLATFORM / NP-BYTE 两个标签并把它们插入 reason_priority 的固定位置；"
                "既有六个标签的相对次序不变，因此任何不含新标签的原因集合仍然归约到与 revision 8 相同的标签。"
                "gate_reason_closure 只增加成员，不删除成员。"
            )
            op["value"] = stats
        elif i == 21:                               # replace performance.verdict_rules.NOT_PROVEN_triggers
            trig = list(v8_triggers)
            trig.append("pipeline entry 记账不符：样本带 error-entry 签名（response_error_entries > 0）"
                        "且场景属 mode_b_scenarios => NOT_PROVEN(NP-PLATFORM)；不带签名 => FAIL（fail_conditions[2]）")
            trig.append("掩码字节不变量不可举证（Gate 0-BYTE 差异发现不成立，或 payload_probe.byte_identity "
                        "为 null/comparisons < 2）=> NOT_PROVEN(NP-BYTE)，不得开跑")
            op["value"] = trig
        ops.append(op)

    ops.extend([
        {"op": "replace", "path": "performance.scenarios[3].legs_order_round1",
         "value": ["C", "F", "F", "C", "C", "F", "F", "C"]},
        {"op": "replace", "path": "performance.scenarios[3].legs_order_round2",
         "value": ["F", "C", "C", "F", "F", "C", "C", "F"]},
        {"op": "replace", "path": "performance.void_conditions", "value": VOID_CONDITIONS_V9},
        {"op": "replace", "path": "performance.fail_conditions", "value": FAIL_CONDITIONS_V9},
        {"op": "replace", "path": "performance.verdict_rules.retest_rule", "value": RETEST_RULE_V9},
        # the H1 gate joins gate_reason_closure in rev9 (NP-BYTE), so its object has to carry
        # the same closed set - G4.3 requires "each gate object mirrors its closure".
        {"op": "replace", "path": "performance.gates.non_inferiority_h1",
         "value": dict(json.loads(json.dumps(v8_gate_h1)),
                       not_proven_reasons=["NP-VOID", "NP-BYTE", "NP-INSTRUMENT", "NP-NOT-RUN",
                                           "NP-TAIL", "NP-EFFICACY"])},
        {"op": "add", "path": "performance.response_entry_invariant", "value": RESPONSE_ENTRY_INVARIANT},
        {"op": "add", "path": "performance.byte_invariant", "value": BYTE_INVARIANT},
        {"op": "add", "path": "performance.rerun_layout", "value": RERUN_LAYOUT},
        {"op": "add", "path": "performance.b1_pacing", "value": B1_PACING},
        {"op": "add", "path": "performance.gate0_entry_byte", "value": GATE0_ENTRY_BYTE},
        {"op": "add", "path": "performance.sample_size_invariance_rev9", "value": SAMPLE_SIZE_INVARIANCE},
        {"op": "add", "path": "revision_9", "value": REVISION_9},
        {"op": "add", "path": "known_gaps[17]", "value": KG17},
        {"op": "replace", "path": "freeze_revision", "value": freeze_revision_value(v8_freeze_revision)},
        {"op": "replace", "path": "freeze", "value": freeze_value(v8_freeze)}
    ])
    return ops


PROSE = """# r84 criteria revision 9（本地租约撤销：性能判决判据）

- revision：**9**；epoch：**r84-rev9**；上一版：revision 8（`freeze.txt` sha256 `a6b30dbb…`）
- 性质：**判据包修订**（不是复验报告、不是测量记录）。本文件与同目录的 `criteria.json`、
  `thresholds.json`、`checks/`、`protocol.md`、`gate0.md`、`adversarial.md` 一起冻结。
- 基线：`main@ea63e9f6`；候选：`e5607b14`（`fix/r82-local-lease-revocation`，merge-base `5f811433`，
  12 文件 / +1511 −12）。**候选代码在 revision 9 中未改动一个字节。**
- 用户授权原文：`/perf-iteration 不用问我，你能自动执行，就自动执行，所有的能力都授权你执行`

## 0. 这一版为什么存在

revision 8 的 campaign 在 **35/84 腿**处终止（`../round-r84-verdict.md`），三条**独立充分**理由
使 rev8 不可合入：

1. **G5.7 是 checker 自增约束**：`checks/check.py` 比较**未掩码**的 `response_bytes` 并要求跨腿恒定，
   而 `criteria.json` 的 `void_conditions[4]` 写的是「掩码 `query_duration_ms` 后必须逐字节相同」。
   真实 F1 json 的 `response_bytes` 为 309–325、L1 为 15,624–15,638，差异精确等于
   `query_duration_ms` 的文本长度差 ⇒ 真实数据必 FAIL。
2. **B1 三腿本应 VOID**：`void_conditions[1]` 明写「含 pipeline 内 `quota_exceeded`」，驱动已实现该检查
   （`legs/scripts/legrun.py:536-538`），但 `runner.py:538-541` 在 `kind=="batch"` 时覆盖 `error_code`，
   使该检查不可达（`deviations.md` D-19）。
3. **无合规重跑路径**：`void_procedure` 只写「移入 `legs/<leg>/void/`」，驱动实现的是 `-rerunN` 顶层目录，
   与 checker 的 G2.8/G2.9/G2.11/G2.12 不相容；原地替换 LEDGER 属手改，被禁止。

revision 9 只修这三处，并把它们变成可执行、可复验的规格；**不放宽任何阈值、样本量、统计口径、配额、
腿数或 `legs_order` 语义**（逐值举证见 `README.md` §3 与 `scripts/selfcheck.py` 的输出）。

## 1. 本文件的结构

四个围栏 json 块，按出现顺序：

| # | 块 | 作用 |
|---|---|---|
| 1 | appendix C（`merge_target=criteria.json`，`merge_version=r84-v9`） | R83 `criteria.json` → **rev9** `criteria.json` 的完整算子链（41 ops）+ 24 条 post-merge 断言 + 断言求值契约 |
| 2 | `revision_9_patch` | 同一算子链的**偏移表**：哪些 op 折叠了 revision 8 的取值、每个 op 归属哪个修订理由（供审阅，不参与生成） |
| 3 | `thresholds` | 40 个阈值的唯一合法字面量（`THRESHOLDS_JSON` 的唯一来源）；值与 revision 8 **逐值相同** |
| 4 | `revision_9_post_merge_assertions` | revision 9 新增的 4 条断言（A25–A28），与块 1 的 A01–A24 一起由 `checks/check.py --legs` 求值 |

生成方式（确定性）：`scripts/make_rev9_criteria.py --r83 <R83 criteria.json> --delta <本文件> --out criteria.json`。
连跑两次 sha256 必须相同；与 revision 8 的叶子 diff 必须等于 `revision_9_patch.expected_leaf_diff`。

## 2. 与 revision 8 的差异（逐项）

| 项 | revision 8 | revision 9 | 方向 |
|---|---|---|---|
| `void_conditions[4]` 的可执行规格 | 无（checker 自行比较未掩码字节） | `performance.byte_invariant`（JSON 字符串感知闭集掩码 + protobuf wire 级掩码 + span 独立扫描 + Gate 0-BYTE） | 判据化（收紧） |
| pipeline entry 记账 | 无 | `performance.response_entry_invariant` + `fail_conditions[2]` + G5.8 | 新增（收紧） |
| `void_conditions[1]` 可达性 | 不可达（runner 覆盖） | 可达（runner 分类顺序修复） | 恢复原语义 |
| `void_conditions[3]` | 「fixture 不完整或 L1 `row_count_mismatch`」 | 「fixture 不完整」 | 收紧（行数不符改 FAIL） |
| 重跑布局 | 只有一句 `void_procedure` | `performance.rerun_layout` + G6.14/G6.15 | 新增（可执行） |
| B1 `legs_order` | 4 元素（交错模式） | 8 元素（= `thresholds.b1_expanded_leg_order` = X1S 序） | 表达改变，语义不变 |
| B1 到达节奏 | 60 连发 | 3 块 × 20 + 块间 2.0 s | 测量条件变更（pre-freeze，非放宽） |
| NP 词汇 | 6 个 | 8 个（+`NP-PLATFORM`、`NP-BYTE`） | 新增（只能更不宽松） |
| 40 个阈值 | — | **逐值不变** | 无变化 |
| 样本量 / 统计口径 / 配额 | — | **逐字段不变** | 无变化 |

## 3. 非回溯声明

revision 9 只对 revision 9 冻结之后的测量腿生效。revision 8 的 35 条腿、`round-r84-verdict.md`、
`stageB-fail-analysis/corrigendum-1.md` 与全部冻结件**逐字节不变**；rev9 不重评它们，也不把它们并入
rev9 的 PASS/FAIL 集合。rev9 必须跑自己的完整 84 腿（驱动新增掩码/entry 字段，rev8 的 raw 无法举证）。

## 4. 冻结后的行为约束

冻结后 `criteria.json` / `thresholds.json` / `checks/**` / `protocol.md` / `gate0.md` / `adversarial.md`
只读。允许的动作只有：按 `performance.rerun_layout` 在**同一槽位**补跑；把偏离写入 `deviations.md`
并显式降级。任何 NOT_PROVEN 都不得合入。
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v8-delta", required=True)
    ap.add_argument("--v8-criteria", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    blocks = load_blocks(args.v8_delta)
    raw_ap, ap_obj = find_appendix_c(blocks)
    thr_obj = find_thresholds(blocks)
    v8 = json.load(open(args.v8_criteria, encoding="utf-8"))

    ops = build_ops(ap_obj["operations"],
                    v8["performance"]["gates"]["non_inferiority_latency"],
                    v8["performance"]["statistics_v84"],
                    v8["performance"]["verdict_rules"]["NOT_PROVEN_triggers"],
                    v8["freeze_revision"], v8["freeze"],
                    v8["performance"]["gates"]["non_inferiority_h1"])

    rev9_assertions = [
        {"id": "A25",
         "desc": "B1 的 legs_order_round1/2 必须是 8 元素，且逐项等于 X1S 的冻结序",
         "check": "root['performance']['scenarios'][3]['legs_order_round1'] == "
                  "['C','F','F','C','C','F','F','C']"
                  " and root['performance']['scenarios'][3]['legs_order_round2'] == "
                  "['F','C','C','F','F','C','C','F']"
                  " and root['performance']['scenarios'][3]['legs_order_round1'] == "
                  "root['performance']['scenarios'][8]['legs_order_round1']"
                  " and root['performance']['scenarios'][3]['legs_order_round2'] == "
                  "root['performance']['scenarios'][8]['legs_order_round2']"},
        {"id": "A26",
         "desc": "entry 不变量的期望值必须与 B1 的 20 连发 + 1 close 一致，且 fail_conditions 有 3 条",
         "check": "root['performance']['response_entry_invariant']['expected']"
                  "['B1.batch-20|json-pipeline'] == "
                  "{'request_entries': 21, 'execute': 20, 'close': 1, 'error': 0}"
                  " and len(root['performance']['fail_conditions']) == 3"},
        {"id": "A27",
         "desc": "byte_invariant 的掩码键集合是闭集，且每个 gated 场景都有条目",
         "check": "sorted(k['key'] for k in "
                  "root['performance']['byte_invariant']['json']['masked_keys']) == "
                  "['baton', 'last_insert_rowid', 'query_duration_ms']"
                  " and sorted(f['field'] for f in "
                  "root['performance']['byte_invariant']['protobuf']['masked_fields']) == [4, 8]"
                  " and len(root['performance']['byte_invariant']['json']['scope']) == 5"},
        {"id": "A28",
         "desc": "reason_priority 必须是全序且含全部 8 个 NP 标签；gate_reason_closure 必须落在其中",
         "check": "root['performance']['statistics_v84']['reason_priority'] == "
                  "['NP-REPORTING', 'NP-VOID', 'NP-PLATFORM', 'NP-BYTE', 'NP-INSTRUMENT', "
                  "'NP-NOT-RUN', 'NP-TAIL', 'NP-EFFICACY']"
                  " and sorted(root['performance']['statistics_v84']"
                  "['not_proven_reasons'].keys()) == "
                  "['NP-BYTE', 'NP-EFFICACY', 'NP-INSTRUMENT', 'NP-NOT-RUN', 'NP-PLATFORM', "
                  "'NP-REPORTING', 'NP-TAIL', 'NP-VOID']"
                  " and all(set(v) <= set(root['performance']['statistics_v84']"
                  "['reason_priority']) for v in "
                  "root['performance']['statistics_v84']['gate_reason_closure'].values())"},
    ]

    appendix = {
        "merge_target": "criteria.json",
        "merge_version": "r84-v9",
        "path_grammar": ap_obj["path_grammar"],
        "ordering": ("按列表顺序应用；只有 add / replace。每个路径必须能在**原始 R83 树**上解析"
                     "（apply_indep 的成立条件）。revision 8 的 26 个 op 中，op[5] / op[14] / op[21] "
                     "的三个取值已折叠进 revision 9 的扩展（gate rule_b1.NOT_PROVEN 文本、"
                     "statistics_v84 的 NP 词汇与闭包、NOT_PROVEN_triggers 的两条新触发），"
                     "因为 apply_indep 把每个路径解析到 R83，无法对 revision 8 自己新增的节点再追加。"),
        "op_kinds_allowed": ["add", "replace"],
        "operations": ops,
        "post_merge_assertions": rebase_assertions(ap_obj["post_merge_assertions"]) + rev9_assertions,
        "assertion_eval_contract": ap_obj["assertion_eval_contract"],
    }

    patch_meta = {
        "revision_9_patch": {
            "base": "R83 criteria.json（见 --r83；身份由 check-pins.json 的 r83_criteria 段钉住）",
            "generated_by": "scripts/make_rev9_criteria.py",
            "appendix_c_operations": len(ops),
            "op_counts": {
                "replace": sum(1 for o in ops if o["op"] == "replace"),
                "add": sum(1 for o in ops if o["op"] == "add"),
            },
            "folded_revision_8_ops": [
                {"index": 5, "path": "performance.gates.non_inferiority_latency",
                 "why": "rule_b1.NOT_PROVEN 需要写入 NP-PLATFORM"},
                {"index": 14, "path": "performance.statistics_v84",
                 "why": "新增 NP-PLATFORM / NP-BYTE、重排 reason_priority、扩 gate_reason_closure"},
                {"index": 21, "path": "performance.verdict_rules.NOT_PROVEN_triggers",
                 "why": "新增两条触发条件"},
            ],
            "new_ops": [o["path"] for o in ops[26:]],
            "expected_leaf_diff": {
                "note": "相对 revision 8 的叶子 diff（changed / added / deleted）；由生成器实测并写入 freeze.json",
                "changed": None,
                "added": None,
                "deleted": 0,
            },
            "revision_8_chain_unchanged": (
                "revision 8 自己的 delta（../r84-criteria-delta.md）在本文件之外逐字节未改；"
                "复验者必须用它独立重放 R83 → revision 8，断言逐字节等于 ../criteria.json"
            ),
        }
    }

    out = PROSE
    out += "\n## 5. appendix C：R83 → revision 9 的完整算子链\n\n```json\n"
    out += json.dumps(appendix, indent=2, ensure_ascii=False) + "\n```\n"
    out += "\n## 6. revision 9 的折叠表（审阅用，不参与生成）\n\n```json\n"
    out += json.dumps(patch_meta, indent=2, ensure_ascii=False) + "\n```\n"
    out += "\n## 7. 40 个阈值的唯一合法字面量（值与 revision 8 逐值相同）\n\n```json\n"
    out += json.dumps(thr_obj, indent=2, ensure_ascii=False) + "\n```\n"
    out += "\n## 8. revision 9 新增的 post-merge 断言（A25–A28）\n\n```json\n"
    out += json.dumps({"revision_9_post_merge_assertions": rev9_assertions},
                      indent=2, ensure_ascii=False) + "\n```\n"

    with open(args.out, "w", encoding="utf-8") as f:
        f.write(out)
    print("wrote %s (%d bytes, %d lines)" % (args.out, len(out.encode("utf-8")),
                                             out.count("\n")))
    print("ops: %d (replace=%d add=%d)" % (len(ops),
                                           patch_meta["revision_9_patch"]["op_counts"]["replace"],
                                           patch_meta["revision_9_patch"]["op_counts"]["add"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
