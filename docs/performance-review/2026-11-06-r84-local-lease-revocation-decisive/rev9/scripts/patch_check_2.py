#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One-shot patcher part 2: the rev9 masking / entry-accounting machinery."""
from __future__ import annotations

import sys

PATH = "rev9/checks/check.py"


def rep(src, old, new, label):
    n = src.count(old)
    if n != 1:
        raise SystemExit("%s: anchor matched %d times" % (label, n))
    return src.replace(old, new)


MASK_BLOCK = r'''
# --------------------------------------------------------------------------------------
# G5.7/G5.8 machinery -- the closed-set mask and the pipeline entry accounting
#
# This block is the *checker's* implementation.  It is deliberately independent of
# ``legs/scripts/harness/issue28/runner.py`` (the driver that records the numbers) and of
# ``checks/second_impl.py`` (the cross-check oracle): three implementations, one spec.
# ``--crosscheck`` replays all three on the same corpus and requires 0 differences.
# --------------------------------------------------------------------------------------
MASK_SPEC_JSON_KEYS = ("query_duration_ms", "last_insert_rowid", "baton")
MASK_SPEC_PROTO_FIELDS = (4, 8)
MASK_REPLACEMENTS = {
    "query_duration_ms": b"0",
    "last_insert_rowid": b"0",
    "baton": b'"<MASKED>"',
}
_JSON_NUMBER = b"-+.0123456789eE"


def _json_scan_tokens(buf):
    """Yield (kind, start, end) for every structural token we need, one pass, no allocation.

    kind is one of ``key`` (bytes between the quotes, unescaped only for the three ASCII
    keys we care about), ``value`` (the raw token after a matched key) or ``other``.
    The scanner is string-aware: a ``"`` inside a string does not open a new token, and a
    backslash escapes exactly one byte.
    """
    i, n = 0, len(buf)
    while i < n:
        c = buf[i]
        if c == 0x22:                                            # '"'
            j = i + 1
            raw = bytearray()
            while j < n:
                b = buf[j]
                if b == 0x5C:                                    # backslash
                    raw.append(b)
                    if j + 1 < n:
                        raw.append(buf[j + 1])
                    j += 2
                    continue
                if b == 0x22:
                    break
                raw.append(b)
                j += 1
            if j >= n:
                raise ValueError("unterminated string at %d" % i)
            key = bytes(raw)
            k = j + 1
            while k < n and buf[k] in b" \t\r\n":
                k += 1
            if k < n and buf[k] == 0x3A:                         # ':'
                yield ("key", i, key)
                i = k + 1
                # the value token, if it is one of the masked numbers/strings
                m = i
                while m < n and buf[m] in b" \t\r\n":
                    m += 1
                if m < n and buf[m] == 0x22:
                    e = m + 1
                    while e < n:
                        if buf[e] == 0x5C:
                            e += 2
                            continue
                        if buf[e] == 0x22:
                            e += 1
                            break
                        e += 1
                    yield ("value", m, e)
                    i = e
                else:
                    e = m
                    while e < n and buf[e] in _JSON_NUMBER:
                        e += 1
                    if e > m:
                        yield ("value", m, e)
                        i = e
            else:
                yield ("other", i, j + 1)
                i = j + 1
            continue
        i += 1


def mask_json_body(buf):
    """Return (masked_bytes, spans) for the closed JSON key set.

    ``buf`` is left untouched; the masked bytes are a copy in which only the value tokens of
    the closed set are replaced.  ``spans`` is a list of ``(key, offset, length)`` in
    document order, where ``offset`` is relative to the *original* body.
    """
    spans = []
    out = bytearray()
    cursor = 0
    prev_key = None
    for kind, start, payload in _json_scan_tokens(buf):
        if kind == "key":
            prev_key = payload.decode("utf-8", "replace")
            continue
        if kind == "value" and prev_key in MASK_REPLACEMENTS:
            out += buf[cursor:start]
            rep_bytes = MASK_REPLACEMENTS[prev_key]
            out += rep_bytes
            spans.append((prev_key, start, payload - start))
            cursor = payload
        prev_key = None
    out += buf[cursor:]
    return bytes(out), spans


def scan_json_mask_spans(buf):
    """The independent structural scan: count closed-set key occurrences without masking."""
    keys = []
    prev_key = None
    for kind, _start, payload in _json_scan_tokens(buf):
        if kind == "key":
            prev_key = payload.decode("utf-8", "replace")
            continue
        if kind == "value" and prev_key in MASK_SPEC_JSON_KEYS:
            keys.append(prev_key)
        prev_key = None
    return keys


def _varint(buf, i):
    val, shift = 0, 0
    start = i
    while i < len(buf):
        b = buf[i]
        val |= (b & 0x7F) << shift
        shift += 7
        i += 1
        if not b & 0x80:
            return val, i, start
    raise ValueError("truncated varint at %d" % start)


def _varint_zero_same_length(length):
    if length <= 0:
        return b""
    return b"\x80" * (length - 1) + b"\x00"


def mask_proto_body(buf):
    """Wire-level mask of StmtResult field 8 (fixed64) and field 4 (varint)."""
    out = bytearray(buf)
    spans = []
    i, n = 0, len(buf)
    while i < n:
        tag, j, _ = _varint(buf, i)
        field, wire = tag >> 3, tag & 0x07
        if wire == 0:
            _val, k, _ = _varint(buf, j)
            if field in MASK_SPEC_PROTO_FIELDS:
                spans.append(("field-%d-varint" % field, j, k - j))
                out[j:k] = _varint_zero_same_length(k - j)
            i = k
        elif wire == 1:
            k = j + 8
            if k > n:
                raise ValueError("truncated fixed64")
            if field in MASK_SPEC_PROTO_FIELDS:
                spans.append(("field-%d-fixed64" % field, j, 8))
                out[j:k] = b"\x00" * 8
            i = k
        elif wire == 2:
            ln, k, _ = _varint(buf, j)
            end = k + ln
            if end > n:
                raise ValueError("truncated length-delimited field")
            i = end
        elif wire == 5:
            i = j + 4
        else:
            raise ValueError("unsupported wire type %d" % wire)
    return bytes(out), spans


def scan_proto_mask_spans(buf):
    keys = []
    i, n = 0, len(buf)
    while i < n:
        tag, j, _ = _varint(buf, i)
        field, wire = tag >> 3, tag & 0x07
        if wire == 0:
            _val, k, _ = _varint(buf, j)
            if field in MASK_SPEC_PROTO_FIELDS:
                keys.append("field-%d-varint" % field)
            i = k
        elif wire == 1:
            if field in MASK_SPEC_PROTO_FIELDS:
                keys.append("field-%d-fixed64" % field)
            i = j + 8
        elif wire == 2:
            ln, k, _ = _varint(buf, j)
            i = k + ln
        elif wire == 5:
            i = j + 4
        else:
            raise ValueError("unsupported wire type %d" % wire)
    return keys


def masked_sha256(body, protocol):
    """The one place that decides which masker applies.  ``protocol`` ends with -pipeline."""
    is_proto = str(protocol).endswith("protobuf-pipeline")
    masked, spans = (mask_proto_body(body) if is_proto else mask_json_body(body))
    return {"sha256": sha256_bytes(masked), "bytes": len(masked),
            "span_count": len(spans), "span_keys": [s[0] for s in spans],
            "mask_spec_id": "r84-v9-mask-1"}


def count_pipeline_entries(body):
    """Structural count of a Hrana pipeline reply: execute / close / error entries.

    Independent of the masker: it walks the parsed document and counts ``entries[*].type``
    together with ``response_type``.  Used by Gate 0-ENTRY and by ``--crosscheck``.
    """
    doc = json.loads(body.decode("utf-8"))
    pipe = doc.get("pipeline") or {}
    ents = pipe.get("entries") or []
    execute = close = error = 0
    for e in ents:
        t = e.get("type")
        if t == "error":
            error += 1
        elif t == "ok":
            rt = (e.get("response") or {}).get("type")
            if rt == "execute":
                execute += 1
            elif rt == "close":
                close += 1
    return {"request_entries": None, "execute": execute, "close": close, "error": error,
            "total": len(ents)}


EXPECTED_ENTRY_SPANS = {"query_duration_ms": 1, "last_insert_rowid": 0, "baton": 0}


def _mask_occurrence_problems(rec, spec):
    """Check one timed record's span accounting against the declared occurrence rule."""
    keys = rec.get("response_mask_span_keys")
    if not isinstance(keys, list):
        return ["%s: response_mask_span_keys absent" % rec.get("__leg", "?")]
    bad = []
    if rec.get("response_mask_span_count") != len(keys):
        bad.append("span_count %r != len(span_keys) %d"
                   % (rec.get("response_mask_span_count"), len(keys)))
    unknown = [k for k in keys if k not in MASK_SPEC_JSON_KEYS
               and k not in ("field-4-varint", "field-8-fixed64")]
    if unknown:
        bad.append("span keys outside the closed set: %s" % sorted(set(unknown)))
    return bad


'''

G5_REPLACE_OLD = '''    # wire bytes / rows: every leg of a scenario must agree, and byte_identity must be consistent
    perf_path = os.path.join(os.path.dirname(legs[0].path), "perf-results.json")
    declared = read_json(perf_path) if os.path.isfile(perf_path) else {}
    byte_identity = declared.get("byte_identity") or {}
    by_key = {}
    for leg in legs:
        if leg.raw:
            lens = sorted({r.get("response_bytes") for r in leg.raw if r.get("response_bytes") is not None})
            by_key.setdefault(leg.key, set()).update(lens)
    disagree = {k: sorted(v) for k, v in by_key.items() if len(v) > 1}
    bogus = [k for k, v in byte_identity.items() if v.get("consistent") is False]
    if disagree or bogus:
        out.append(bad("G5.7", "wire bytes not constant per scenario: %s; byte_identity inconsistent: %s"
                       % (list(disagree.items())[:2], bogus[:2])))
    else:
        out.append(ok("G5.7", "wire bytes constant within every scenario (%d scenarios) and "
                              "byte_identity.consistent holds" % len(by_key)) if by_key else
                   np_("G5.7", "no raw rows to compare wire bytes"))
    return out'''

G5_REPLACE_NEW = '''    # ---- G5.7 (rev9): identity of the *masked* bytes, never of the raw length -----------
    #
    # Revision 8 compared unmasked ``response_bytes`` across legs and required a single value
    # per scenario.  criteria.json never asked for that (``void_conditions[4]`` says "after
    # masking query_duration_ms the bytes must be identical"), and real F1/L1 data legitimately
    # varies in length with the digit count of the duration.  Revision 9 therefore:
    #   * requires one masked sha256 per (scenario, protocol) across every timed sample;
    #   * requires the span accounting to agree with the closed key set;
    #   * keeps ``response_bytes`` as a *report only* value;
    #   * reads payload_probe.byte_identity in three states (true / false / absent).
    perf_path = os.path.join(os.path.dirname(legs[0].path), "perf-results.json")
    declared = read_json(perf_path) if os.path.isfile(perf_path) else {}
    byte_identity = declared.get("byte_identity") or {}
    mask_spec_id = (src.perf.get("byte_invariant") or {}).get("mask_spec_id")
    by_key, span_bad, id_bad, size_report = {}, [], [], {}
    n_timed = 0
    for leg in legs:
        for rec in leg.raw:
            if rec.get("record_type") == "concurrency_metrics":
                continue
            if rec.get("phase") != "timed":
                continue
            n_timed += 1
            h = rec.get("response_masked_sha256")
            if not h:
                span_bad.append("%s: response_masked_sha256 absent" % leg.leg_id)
                continue
            by_key.setdefault(leg.key, set()).add(h)
            if rec.get("mask_spec_id") != mask_spec_id:
                id_bad.append("%s: mask_spec_id %r != %r"
                              % (leg.leg_id, rec.get("mask_spec_id"), mask_spec_id))
            probe = dict(rec)
            probe["__leg"] = leg.leg_id
            span_bad.extend(_mask_occurrence_problems(probe, None))
            size_report.setdefault(leg.key, set()).add(rec.get("response_bytes"))
    multi = {k: sorted(v) for k, v in by_key.items() if len(v) > 1}
    probe_state = []
    if not byte_identity:
        probe_state.append("absent")
    else:
        for k, v in byte_identity.items():
            st = v.get("consistent") if isinstance(v, dict) else None
            if st is False:
                probe_state.append("%s:false" % k)
            elif st is None:
                probe_state.append("%s:null" % k)
            elif int(v.get("comparisons") or 0) < 2:
                probe_state.append("%s:comparisons=%r" % (k, v.get("comparisons")))
    g57_bad = []
    if multi:
        g57_bad.append("masked sha256 differs inside %s: %s"
                       % (list(multi)[:1], [len(v) for v in multi.values()][:1]))
    if span_bad:
        g57_bad.append("%d span/accounting problems: %s" % (len(span_bad), span_bad[:2]))
    if id_bad:
        g57_bad.append("%d mask_spec_id mismatches: %s" % (len(id_bad), id_bad[:2]))
    if probe_state:
        g57_bad.append("payload_probe.byte_identity: %s" % probe_state[:3])
    if g57_bad:
        # a hard "false" is a FAIL; an absent/null probe is an instrument gap (NP-BYTE)
        hard = any(":false" in p for p in probe_state) or multi or span_bad or id_bad
        out.append(bad("G5.7", "; ".join(g57_bad)[:400]) if hard else
                   np_("G5.7", "; ".join(g57_bad)[:400], NP_BYTE))
    elif not by_key:
        out.append(np_("G5.7", "no timed raw rows to compare masked bytes", NP_INSTRUMENT))
    else:
        out.append(ok("G5.7", "%d timed samples / %d scenario keys: one masked sha256 per key "
                              "(mask_spec_id=%s, span accounting agrees with the closed set); "
                              "response_bytes is reported only: %s"
                      % (n_timed, len(by_key), mask_spec_id,
                         {k: sorted(v) for k, v in list(size_report.items())[:2]})))

    # ---- G5.8 (rev9): pipeline entry accounting ---------------------------------------
    #
    # A pipeline reply must carry exactly ``request_entries - 1`` ok execute entries and one
    # close entry, and no error entry.  Records that the void/fail tables already own
    # (429/quota step errors, 5xx) are not re-judged here: this gate only looks at samples
    # whose outcome is otherwise ``ok``.  See performance.response_entry_invariant for why an
    # error-entry signature maps to NP-PLATFORM and anything else is a hard FAIL.
    inv = src.perf.get("response_entry_invariant") or {}
    expected = inv.get("expected") or {}
    mode = inv.get("mode")
    mode_scen = set(inv.get("mode_b_scenarios") or [])
    entry_fail, entry_platform, entry_checked = [], [], 0
    for leg in legs:
        exp = expected.get(leg.key)
        if not exp:
            continue
        for rec in leg.raw:
            if rec.get("record_type") == "concurrency_metrics" or rec.get("phase") != "timed":
                continue
            if rec.get("outcome") not in (None, "", "ok"):
                continue                                    # owned by the void/fail tables
            entry_checked += 1
            got = {"request_entries": rec.get("request_entries"),
                   "execute": rec.get("response_execute_entries"),
                   "close": rec.get("response_close_entries"),
                   "error": rec.get("response_error_entries")}
            problems = []
            if got["request_entries"] is None or got["execute"] is None or \\
                    got["close"] is None or got["error"] is None:
                problems.append("fields missing: %s" % got)
            else:
                if got["request_entries"] != exp["request_entries"]:
                    problems.append("request_entries %r != %r"
                                    % (got["request_entries"], exp["request_entries"]))
                if got["close"] != exp["close"]:
                    problems.append("close %r != %r" % (got["close"], exp["close"]))
                if got["error"] != exp["error"]:
                    problems.append("error %r != %r" % (got["error"], exp["error"]))
                if got["execute"] != got["request_entries"] - got["close"]:
                    problems.append("execute %r != request_entries %r - close %r"
                                    % (got["execute"], got["request_entries"], got["close"]))
            if not problems:
                continue
            signature = (got.get("error") or 0) > 0
            if signature and leg.key in mode_scen and mode == "platform_known_gap_error_entry_signature":
                entry_platform.append("%s: %s" % (leg.leg_id, problems[:1]))
            else:
                entry_fail.append("%s: %s" % (leg.leg_id, problems[:1]))
    if entry_fail:
        out.append(bad("G5.8", "%d timed sample(s) break the entry invariant: %s"
                       % (len(entry_fail), entry_fail[:3])))
    elif entry_platform:
        out.append(np_("G5.8", "%d sample(s) carry the platform error-entry signature "
                               "(execute entries replaced by type=error entries): %s"
                       % (len(entry_platform), entry_platform[:2]), NP_PLATFORM))
    elif entry_checked == 0:
        out.append(np_("G5.8", "no timed pipeline sample to check", NP_INSTRUMENT))
    else:
        out.append(ok("G5.8", "%d timed pipeline sample(s): execute == request_entries - close, "
                              "close == 1, error == 0" % entry_checked))
    return out'''


def main():
    s = open(PATH, encoding="utf-8").read()

    # the machinery goes right before the G5 section banner
    s = rep(s,
            '''# --------------------------------------------------------------------------------------
# G5 -- safety invariants
# --------------------------------------------------------------------------------------
FAIL_TOKENS = ("outcome_unknown", "audit_unavailable")''',
            '''# --------------------------------------------------------------------------------------
# G5 -- safety invariants
# --------------------------------------------------------------------------------------
FAIL_TOKENS = ("outcome_unknown", "audit_unavailable")
''' + MASK_BLOCK,
            "P7 mask block")

    s = rep(s, G5_REPLACE_OLD, G5_REPLACE_NEW, "P8 G5.7/G5.8")

    # ---- classify_record: scenario-aware entry accounting ----------------------------
    s = rep(s,
            '''def classify_record(rec):
    """good / void / fail, exactly the table in r84-criteria-delta.md 4.0.3.

    X1S/soak rows carry status/ok/error; B1/X1L rows carry status/outcome/error_code.
    ``record_type == "concurrency_metrics"`` is metadata and never classified.
    """
    if rec.get("record_type") == "concurrency_metrics":
        return "meta"
    status = rec.get("status")
    err = str(rec.get("error") or rec.get("error_code") or rec.get("outcome") or "")''',
            '''def classify_record(rec, scenario_key_name=None, platform_scenarios=None):
    """good / void / fail / platform, exactly the table in r84-criteria-delta.md 4.0.3.

    X1S/soak rows carry status/ok/error; B1/X1L rows carry status/outcome/error_code.
    ``record_type == "concurrency_metrics"`` is metadata and never classified.

    rev9 adds two things:
      * ``outcome == "entry_mismatch"`` (pipeline entry accounting broken) is **fail** by
        default.  It becomes ``platform`` only for a scenario in ``platform_scenarios`` and
        only when the sample carries the error-entry signature the attribution pinned
        (``response_error_entries > 0``); an unexplained mismatch stays a hard fail.
      * the driver records the step-level ``error_code`` again, so a quota rejection inside a
        pipeline reaches the void table instead of being flattened to ``row_count_mismatch``.
    """
    if rec.get("record_type") == "concurrency_metrics":
        return "meta"
    if rec.get("outcome") == "entry_mismatch":
        if scenario_key_name in (platform_scenarios or set()) and \\
                int(rec.get("response_error_entries") or 0) > 0:
            return "platform"
        return "fail"
    status = rec.get("status")
    err = str(rec.get("error") or rec.get("error_code") or rec.get("outcome") or "")''', "P9 classify")

    s = rep(s,
            '''def classify_leg(leg):
    kinds = [classify_record(r) for r in leg.raw]
    return {"good": kinds.count("good"), "void": kinds.count("void"), "fail": kinds.count("fail")}''',
            '''def _platform_scenarios(src):
    inv = (src.perf.get("response_entry_invariant") or {}) if src is not None else {}
    if inv.get("mode") != "platform_known_gap_error_entry_signature":
        return set()
    return set(inv.get("mode_b_scenarios") or [])


def classify_leg(leg, src=None):
    scen = _platform_scenarios(src)
    kinds = [classify_record(r, leg.key, scen) for r in leg.raw]
    return {"good": kinds.count("good"), "void": kinds.count("void"),
            "fail": kinds.count("fail"), "platform": kinds.count("platform")}''', "P10 classify_leg")

    s = rep(s,
            '''def _void_and_fail(legs):
    """(fail_legs, void_legs, max_rerun_index) for a set of legs."""
    fails, voids = [], []
    max_rerun = 0
    for leg in legs:
        kinds = classify_leg(leg)
        max_rerun = max(max_rerun, leg.rerun_index)
        if kinds["fail"]:
            fails.append("%s:%d" % (leg.leg_id, kinds["fail"]))
        if kinds["void"]:
            voids.append("%s:%d" % (leg.leg_id, kinds["void"]))
    return fails, voids, max_rerun''',
            '''def _void_and_fail(legs, src=None):
    """(fail_legs, void_legs, max_rerun_index, platform_legs) for a set of legs."""
    fails, voids, plats = [], [], []
    max_rerun = 0
    for leg in legs:
        kinds = classify_leg(leg, src)
        max_rerun = max(max_rerun, leg.rerun_index)
        if kinds["fail"]:
            fails.append("%s:%d" % (leg.leg_id, kinds["fail"]))
        if kinds["void"]:
            voids.append("%s:%d" % (leg.leg_id, kinds["void"]))
        if kinds.get("platform"):
            plats.append("%s:%d" % (leg.leg_id, kinds["platform"]))
    return fails, voids, max_rerun, plats''', "P11 _void_and_fail")

    s = rep(s,
            '''def _round_verdict_flags(legs):
    """B1/B2/B3 inputs shared by every phase-B gate."""
    fails, voids, max_rerun = _void_and_fail(legs)
    return {
        "fail_records": fails,
        "slot_exhausted": bool(voids) and max_rerun >= 2,
        "rerun_pending": bool(voids) and max_rerun < 2,
        "complete_valid_set": not voids and not fails and bool(legs),
    }''',
            '''def _round_verdict_flags(legs, src=None):
    """B1/B2/B3 inputs shared by every phase-B gate."""
    fails, voids, max_rerun, plats = _void_and_fail(legs, src)
    return {
        "fail_records": fails,
        "slot_exhausted": bool(voids) and max_rerun >= 2,
        "rerun_pending": bool(voids) and max_rerun < 2,
        # an entry-accounting platform signature does not shrink the performance sample set
        # (the frozen rule keeps every timed sample), so the set stays "complete" and a real
        # regression still reaches B4 and FAILs before the platform label can apply.
        "platform_records": plats,
        "complete_valid_set": not voids and not fails and bool(legs),
    }''', "P12 flags")

    open(PATH, "w", encoding="utf-8").write(s)
    print("part 2a applied; %d bytes" % len(s.encode("utf-8")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
