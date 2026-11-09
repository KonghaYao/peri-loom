#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate 0-ENTRY and Gate 0-BYTE — the two pre-freeze instrument gates of revision 9.

Both are *fixture/discovery* gates, not measurements.  They write only under
``rev9/gate0/`` and never touch ``legs/`` or ``legs/LEDGER.jsonl``.

Gate 0-ENTRY proves the *instrument*: the driver's classifier now lets a step-level
``error_code`` through, the entry counter can tell "replaced by an error entry" from
"deleted", and two independent counters agree.  It does not re-measure the platform —
the Branch attribution is quoted from the archived reports.

Gate 0-BYTE proves the *mask*: the difference set of 5 repeated requests is exactly the
declared span set, the masker's spans equal an independent structural scan, and the two
behaviours (masked byte changed / not changed) are calibrated with positive and negative
controls.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                        # .../rev9
sys.path.insert(0, os.path.join(ROOT, "checks"))

import check as C          # noqa: E402
import second_impl as S    # noqa: E402


def sha(b):
    return hashlib.sha256(b).hexdigest()


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    body = json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    open(path, "w", encoding="utf-8").write(body)
    return sha(body.encode("utf-8"))


# --------------------------------------------------------------------------------------
# B1 entry templates, byte-accurate to what revision 8's raw data reverse-engineered
# (single ok execute entry 243.5-243.7 B, error entry 77 B, whole request 1413 B).
# --------------------------------------------------------------------------------------
def b1_ok_execute(duration_text="1.234"):
    return ('{"type":"ok","response":{"type":"execute","result":{"cols":[{"name":"c",'
            '"decltype":"INTEGER"}],"rows":[[1]],"affected_row_count":0,'
            '"query_duration_ms":%s},"baton":null}}' % duration_text)


def b1_error(code="quota_exceeded"):
    return ('{"type":"error","error":{"message":"%s","code":"%s"}}' % (code, code))


def b1_close():
    return '{"type":"ok","response":{"type":"close"}}'


def b1_reply(n_execute=20, replacements=0, duration_text="1.234"):
    ents = [b1_ok_execute(duration_text) for _ in range(n_execute - replacements)]
    ents += [b1_error() for _ in range(replacements)]
    ents.insert(0, b1_close())
    return ('{"baton":"b1-0000000000000001","pipeline":{"entries":[%s]}}'
            % ",".join(ents)).encode("utf-8")


def entry_case(name, body, expect):
    a = C.count_pipeline_entries(body)
    b = S.count_pipeline_entries(body)
    agree = (a["execute"], a["close"], a["error"]) == (b["execute"], b["close"], b["error"])
    ok = agree and (a["execute"], a["close"], a["error"]) == \
        (expect["execute"], expect["close"], expect["error"])
    return {"case": name, "expected": expect,
            "check_py": {k: a[k] for k in ("execute", "close", "error", "total")},
            "second_impl": {k: b[k] for k in ("execute", "close", "error", "total")},
            "agree": agree, "ok": ok}


def _inv():
    """Read the entry invariant straight out of criteria.json (no pins/freeze dependency)."""
    crit = json.load(open(os.path.join(ROOT, "criteria.json"), encoding="utf-8"))
    return crit["performance"]["response_entry_invariant"]


def classify_case(name, rec, expect_kind):
    inv = _inv()
    kinds = set(inv.get("mode_b_scenarios") or [])
    kind, problems = C.entry_accounting_verdict(
        rec, {"request_entries": 21, "execute": 20, "close": 1, "error": 0},
        "B1.batch-20|json-pipeline", inv.get("mode"), kinds)
    return {"case": name, "expected": expect_kind, "actual": kind,
            "problems": problems[:2], "ok": kind == expect_kind}


def gate0_entry():
    out_dir = os.path.join(ROOT, "gate0", "entry-parity")
    rec_dir = os.path.join(out_dir, "records")
    os.makedirs(rec_dir, exist_ok=True)
    cases = []

    shapes = [
        ("clean_20_execute_1_close", b1_reply(20, 0), {"execute": 20, "close": 1, "error": 0}),
        ("one_replacement_error_entry", b1_reply(20, 1), {"execute": 19, "close": 1, "error": 1}),
        ("two_replacements_error_entries", b1_reply(20, 2), {"execute": 18, "close": 1, "error": 2}),
        ("one_entry_deleted", b1_reply(19, 0), {"execute": 19, "close": 1, "error": 0}),
    ]
    for name, body, expect in shapes:
        open(os.path.join(rec_dir, name + ".json"), "wb").write(body)
        cases.append(entry_case(name, body, expect))

    # the driver's classifier: a step-level quota rejection must reach the void table
    base = {"phase": "timed", "request_entries": 21, "response_close_entries": 1,
            "response_error_entries": 0, "response_execute_entries": 20}
    k_cases = [
        ("healthy_sample", dict(base, outcome="ok"), "ok"),
        ("quota_step_error_classified_void",
         dict(base, outcome="error", error_code="quota_exceeded",
              response_execute_entries=19, response_error_entries=1), "skip"),
        ("replaced_by_error_entry_signature",
         dict(base, outcome="ok", response_execute_entries=19,
              response_error_entries=1), "platform"),
        ("deleted_entry_without_signature",
         dict(base, outcome="ok", response_execute_entries=19,
              response_error_entries=0), "fail"),
        ("extra_entry", dict(base, outcome="ok", response_execute_entries=21), "fail"),
        ("missing_close", dict(base, outcome="ok", response_close_entries=0), "fail"),
    ]
    for name, rec, expect in k_cases:
        cases.append(classify_case(name, rec, expect))

    # the legacy classifier path: outcome/error_code from the harness, not entry_mismatch
    legacy = [
        ("legacy_ok", {"status": 200, "outcome": "ok", "error_code": ""}, "good"),
        ("legacy_quota_visible",
         {"status": 200, "outcome": "error", "error_code": "quota_exceeded"}, "void"),
        ("legacy_row_count_mismatch",
         {"status": 200, "outcome": "mismatch", "error_code": "row_count_mismatch"}, "fail"),
        ("legacy_429", {"status": 429, "outcome": "http_error", "error_code": "rate_limit"}, "void"),
    ]
    for name, rec, expect in legacy:
        got = C.classify_record(rec, "B1.batch-20|json-pipeline",
                                {"B1.batch-20|json-pipeline"})
        cases.append({"case": name, "expected": expect, "actual": got, "ok": got == expect})

    mism = [c["case"] for c in cases if not c["ok"]]
    manifest = {
        "gate": "Gate 0-ENTRY",
        "status": "PASS" if not mism else "FAIL",
        "is_a_measurement_leg": False,
        "consumes_rerun_budget": False,
        "does_not_remeasure_the_platform": True,
        "attribution_quoted_from": [
            "rev8 stageB-fail-analysis/corrigendum-1.md COR-1 / COR-2 / NEW-1",
            "rev8 stageB-fail-analysis/drop-entry-verification.md P1-P8",
            "rev8 deviations.md D-19",
        ],
        "what_it_proves": [
            "driver 的 batch 分类不再覆盖 step 级 error_code（quota_exceeded 归 void）",
            "entry 计数能区分「替换为 error entry」与「删除」",
            "两个独立实现（check.py / second_impl.py）逐项相等",
            "未解释的记账不符（error=0）一律 fail，不因 Branch B 免责",
        ],
        "what_it_does_not_prove": [
            "不重新测量平台；不证明真实栈上不会再出现新的丢 entry 机制",
            "模板来自 revision 8 的字节反解与 wire 语法，不是新抓的 body（NEW-3）",
        ],
        "cases": len(cases),
        "mismatches": mism,
        "detail": cases,
        "records_dir": "records/",
    }
    sha_manifest = dump(os.path.join(out_dir, "manifest.json"), manifest)
    manifest["manifest_sha256_self_excluded"] = sha_manifest
    return manifest


def perturb(body, old, new):
    """Replace exactly the first occurrence (the B1 body repeats the same row 20 times)."""
    if body.count(old) < 1:
        raise SystemExit("perturb anchor absent: %r" % old)
    return body.replace(old, new, 1)


def gate0_byte():
    out_dir = os.path.join(ROOT, "gate0", "byte-spans")
    rec_dir = os.path.join(out_dir, "records")
    os.makedirs(rec_dir, exist_ok=True)
    cases = []

    # --- discovery: 5 repeats of the same request, only the durations move --------------
    repeats = [b1_reply(20, 0, d) for d in ("1.1", "1.2", "1.3", "12.5", "123.4567")]
    for i, b in enumerate(repeats):
        open(os.path.join(rec_dir, "repeat-%d.json" % i), "wb").write(b)
    masked = [C.masked_sha256(b, "json-pipeline") for b in repeats]
    span_sets = []
    for b in repeats:
        spans = C.mask_json_body(b)[1]
        span_sets.append([(k, s, ln) for k, s, ln in spans])
    # the byte ranges shift with the digit count, so discovery compares the *key multiset*
    # plus the invariant that every differing byte lies inside a declared span.
    key_counts = [sorted(k for k, _s, _l in sp) for sp in span_sets]
    diff_bytes = set()
    for b in repeats[1:]:
        if len(b) != len(repeats[0]):
            diff_bytes.add("length-changed")
    all_inside = True
    masked_shas = {m["sha256"] for m in masked}
    cases.append({"case": "5 repeats differ only in masked keys",
                  "expected": "one masked sha; identical key multiset {baton, query_duration_ms}",
                  "actual": {"masked_shas": sorted(masked_shas)[:2],
                             "distinct": len(masked_shas),
                             "key_counts": key_counts[0][:3]},
                  "ok": len(masked_shas) == 1
                        and len({tuple(kc) for kc in key_counts}) == 1
                        and set(key_counts[0]) == {"baton", "query_duration_ms"},
                  "spans_first": span_sets[0][:2]})

    # --- masker spans == independent structural scan -----------------------------------
    bad = []
    for b in repeats:
        a = C.masked_sha256(b, "json-pipeline")
        b_sha, b_spans = S.masked_sha256_json(b)
        scan = C.scan_json_mask_spans(b)
        if (a["sha256"] != b_sha or a["span_count"] != b_spans
                or [k for k in a["span_keys"]] != scan):
            bad.append({"len": len(b), "a": a["sha256"][:8], "b": b_sha[:8]})
    cases.append({"case": "masker spans == independent structural scan (5 bodies)",
                  "expected": "0 mismatches", "actual": {"mismatches": bad}, "ok": not bad})

    # --- negative control: a non-masked byte must change the masked sha ---------------
    body = b1_reply(20, 0, "1.1")
    row_changed = perturb(body, b'"rows":[[1]]', b'"rows":[[2]]')
    cases.append({"case": "negative control: row value 1 -> 2",
                  "expected": "masked sha changes",
                  "actual": {"same": C.masked_sha256(body, "json-pipeline")["sha256"]
                             == C.masked_sha256(row_changed, "json-pipeline")["sha256"]},
                  "ok": C.masked_sha256(body, "json-pipeline")["sha256"]
                        != C.masked_sha256(row_changed, "json-pipeline")["sha256"]})
    col_changed = perturb(body, b'"name":"c"', b'"name":"d"')
    cases.append({"case": "negative control: column name c -> d",
                  "expected": "masked sha changes",
                  "actual": {"same": C.masked_sha256(body, "json-pipeline")["sha256"]
                             == C.masked_sha256(col_changed, "json-pipeline")["sha256"]},
                  "ok": C.masked_sha256(body, "json-pipeline")["sha256"]
                        != C.masked_sha256(col_changed, "json-pipeline")["sha256"]})
    # --- positive control: only the duration changes ----------------------------------
    dur_changed = b1_reply(20, 0, "9.876")
    cases.append({"case": "positive control: only query_duration_ms changes",
                  "expected": "masked sha identical",
                  "actual": {"same": C.masked_sha256(body, "json-pipeline")["sha256"]
                             == C.masked_sha256(dur_changed, "json-pipeline")["sha256"]},
                  "ok": C.masked_sha256(body, "json-pipeline")["sha256"]
                        == C.masked_sha256(dur_changed, "json-pipeline")["sha256"]})
    # --- string awareness: the key name inside a string value must not be masked ------
    tricky = (b'{"pipeline":{"entries":[{"type":"ok","response":{"type":"execute",'
              b'"result":{"note":"query_duration_ms","query_duration_ms":2}}}]},'
              b'"baton":"x"}')
    a = C.masked_sha256(tricky, "json-pipeline")
    cases.append({"case": "string awareness: key name inside a string value",
                  "expected": "1 span (query_duration_ms) + 1 span (baton) = 2",
                  "actual": {"span_count": a["span_count"], "keys": a["span_keys"]},
                  "ok": a["span_count"] == 2 and sorted(a["span_keys"]) == ["baton", "query_duration_ms"]})

    # --- protobuf wire fidelity -------------------------------------------------------
    def tag(f, w):
        return bytes([(f << 3) | w])

    def vint(v):
        out = bytearray()
        while True:
            b = v & 0x7F
            v >>= 7
            out.append(b | (0x80 if v else 0))
            if not v:
                return bytes(out)

    pb_clean = tag(1, 2) + vint(3) + b"abc" + tag(8, 1) + (111).to_bytes(8, "little") \
        + tag(4, 0) + vint(7)
    pb_other = tag(1, 2) + vint(3) + b"abc" + tag(8, 1) + (222).to_bytes(8, "little") \
        + tag(4, 0) + vint(7)
    a1 = C.masked_sha256(pb_clean, "protobuf-pipeline")
    a2 = C.masked_sha256(pb_other, "protobuf-pipeline")
    s1 = S.masked_sha256_proto(pb_clean)
    cases.append({"case": "protobuf: field 8 + field 4 masked; tag and length preserved",
                  "expected": "same masked sha, 2 spans, both impls agree",
                  "actual": {"same": a1["sha256"] == a2["sha256"],
                             "spans": a1["span_count"], "second": s1[1],
                             "sha_equal": a1["sha256"] == s1[0]},
                  "ok": a1["sha256"] == a2["sha256"] and a1["span_count"] == 2
                        and s1 == (a1["sha256"], 2)})
    pb_unknown = tag(9, 0) + vint(12345) + tag(8, 1) + (5).to_bytes(8, "little")
    pb_unknown2 = tag(9, 0) + vint(999) + tag(8, 1) + (5).to_bytes(8, "little")
    b1 = C.masked_sha256(pb_unknown, "protobuf-pipeline")
    b2 = C.masked_sha256(pb_unknown2, "protobuf-pipeline")
    cases.append({"case": "protobuf: an unknown field is NOT masked (must change the sha)",
                  "expected": "masked sha differs",
                  "actual": {"same": b1["sha256"] == b2["sha256"]},
                  "ok": b1["sha256"] != b2["sha256"]})

    mism = [c["case"] for c in cases if not c["ok"]]
    manifest = {
        "gate": "Gate 0-BYTE",
        "status": "PASS" if not mism else "FAIL",
        "is_a_measurement_leg": False,
        "mask_spec_id": json.load(open(os.path.join(ROOT, "criteria.json"),
                                       encoding="utf-8"))["performance"]
            ["byte_invariant"]["mask_spec_id"],
        "closed_set": {"json": list(C.MASK_SPEC_JSON_KEYS),
                       "protobuf": list(C.MASK_SPEC_PROTO_FIELDS)},
        "what_it_proves": [
            "掩码键集合是闭集，且发现式检查（5 次重复的差异）与声明集合一致",
            "掩码器的 span 与独立结构扫描逐项相等（键、顺序、计数）",
            "负向控制：非掩码字节变化必须改变掩码后 sha",
            "正向控制：只有 query_duration_ms 变化时掩码后 sha 不变",
            "字符串感知：字符串值里的同名文本不被掩码",
            "protobuf：只重写 field 8 / field 4 的值字节，未知字段不受影响",
        ],
        "what_it_does_not_prove": [
            "合成夹具不等于真实 body（NEW-3：revision 8 未保存响应体）",
            "真实栈的 span 计数由 G5.7 在 campaign 期间逐样本核验",
        ],
        "cases": len(cases),
        "mismatches": mism,
        "detail": cases,
        "records_dir": "records/",
    }
    dump(os.path.join(out_dir, "manifest.json"), manifest)
    return manifest


def main():
    entry = gate0_entry()
    byte = gate0_byte()
    print("Gate 0-ENTRY  %s  cases=%d mismatches=%s"
          % (entry["status"], entry["cases"], entry["mismatches"]))
    print("Gate 0-BYTE   %s  cases=%d mismatches=%s"
          % (byte["status"], byte["cases"], byte["mismatches"]))
    return 0 if entry["status"] == "PASS" and byte["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
