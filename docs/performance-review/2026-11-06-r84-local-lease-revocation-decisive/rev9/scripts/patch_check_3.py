#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One-shot patcher part 3: testable helpers, the rerun-name gate, the 12-case matrix."""
from __future__ import annotations

import sys

PATH = "rev9/checks/check.py"


def rep(src, old, new, label):
    n = src.count(old)
    if n != 1:
        raise SystemExit("%s: anchor matched %d times" % (label, n))
    return src.replace(old, new)


HELPERS = r'''
def entry_accounting_verdict(rec, exp, key, mode=None, mode_scenarios=None):
    """One timed pipeline sample -> ``ok`` / ``fail`` / ``platform`` / ``skip``.

    ``skip`` means the sample is already owned by the void/fail tables (non-ok outcome, or a
    non-timed phase); G5.8 must not judge those twice.  Extracted so the mutation matrix can
    drive exactly the same code the gate uses.
    """
    if rec.get("record_type") == "concurrency_metrics" or rec.get("phase") != "timed":
        return "skip", []
    if rec.get("outcome") not in (None, "", "ok"):
        return "skip", []
    if not exp:
        return "skip", []
    got = {"request_entries": rec.get("request_entries"),
           "execute": rec.get("response_execute_entries"),
           "close": rec.get("response_close_entries"),
           "error": rec.get("response_error_entries")}
    problems = []
    if any(v is None for v in got.values()):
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
        return "ok", []
    signature = (got.get("error") or 0) > 0
    if signature and key in (mode_scenarios or set()) and \
            mode == "platform_known_gap_error_entry_signature":
        return "platform", problems
    return "fail", problems


def rerun_layout_violations(legs_dir, names):
    """rev9: no top-level ``<leg_id>-rerunN`` directory may exist (G2.13)."""
    import re as _re
    pat = _re.compile(r"-rerun\d+$")
    return sorted(n for n in names
                  if os.path.isdir(os.path.join(legs_dir, n)) and pat.search(n))


'''

MUT = r'''
# --------------------------------------------------------------------------------------
# rev9 mutation matrix -- 12 named mutations, each driven through the production code path
# --------------------------------------------------------------------------------------
def _mk_response(entries):
    """A minimal but wire-correct Hrana pipeline reply."""
    doc = {"baton": "b-0123456789abcdef", "pipeline": {"entries": entries}}
    return json.dumps(doc, separators=(",", ":")).encode("utf-8")


def _ok_execute(duration=1.234, rowid=None):
    res = {"cols": [{"name": "x", "decltype": None}], "rows": [[1]],
           "affected_row_count": 0, "query_duration_ms": duration}
    if rowid is not None:
        res["last_insert_rowid"] = rowid
    return {"type": "ok", "response": {"type": "execute", "result": res}}


def _close_entry():
    return {"type": "ok", "response": {"type": "close"}}


def _error_entry(code="quota_exceeded"):
    return {"type": "error", "error": {"message": code, "code": code}}


def _mk_leg_dir(root, leg_id, scenario="B1.batch-20", protocol="json-pipeline",
                arm="C", rnd=1, index=1, rerun_index=0, ledger_rows=None):
    d = os.path.join(root, leg_id)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "leg.txt"), "w", encoding="utf-8").write(
        "scenario: %s\nprotocol: %s\narm: %s\nround: %d\n" % (scenario, protocol, arm, rnd))
    meta = {"leg_index": index, "rerun_index": rerun_index, "scenario": scenario,
            "protocol": protocol, "arm": arm, "round": rnd}
    open(os.path.join(d, "meta.json"), "w", encoding="utf-8").write(json.dumps(meta))
    raw = [{"phase": "timed", "status": 200, "outcome": "ok", "duration_ms": 1.0,
            "response_bytes": 300, "request_entries": 2,
            "response_execute_entries": 1, "response_close_entries": 1,
            "response_error_entries": 0}]
    open(os.path.join(d, "raw.jsonl"), "w", encoding="utf-8").write(
        "\n".join(json.dumps(r) for r in raw) + "\n")
    return d


def mutation_matrix_v9(src):
    """12 mutations + 1 folding case.  Returns [(id, expected, actual, ok, note)]."""
    import tempfile
    rows = []

    def add(mid, expected, actual, note=""):
        rows.append((mid, expected, actual, expected == actual, note))

    # M01 / M02: the mask must react to a non-masked byte and must ignore the masked key
    base = _mk_response([_ok_execute(1.234), _close_entry()])
    m_a = masked_sha256(base, "json-pipeline")
    changed_row = _mk_response([_ok_execute(1.234), _close_entry()])
    changed_row = changed_row.replace(b'"rows":[[1]]', b'"rows":[[2]]')
    m_b = masked_sha256(changed_row, "json-pipeline")
    add("M01 non-masked byte changed -> detection", "CHANGED",
        "CHANGED" if m_a["sha256"] != m_b["sha256"] else "SAME",
        "row value 1 -> 2")
    changed_dur = _mk_response([_ok_execute(9.876), _close_entry()])
    m_c = masked_sha256(changed_dur, "json-pipeline")
    add("M02 only query_duration_ms changed -> masked sha identical", "SAME",
        "SAME" if m_a["sha256"] == m_c["sha256"] else "CHANGED",
        "1.234 -> 9.876, span %d" % m_a["span_count"])

    # M03 / M04: entry accounting
    exp = {"request_entries": 21, "execute": 20, "close": 1, "error": 0}
    good = {"phase": "timed", "outcome": "ok", "request_entries": 21,
            "response_execute_entries": 20, "response_close_entries": 1,
            "response_error_entries": 0}
    drop = dict(good, response_execute_entries=19, response_error_entries=0)
    add("M03 one execute entry dropped", "fail",
        entry_accounting_verdict(drop, exp, "B1.batch-20|json-pipeline",
                                 "platform_known_gap_error_entry_signature",
                                 {"B1.batch-20|json-pipeline"})[0])
    addextra = dict(good, response_execute_entries=21)
    add("M04 one execute entry added", "fail",
        entry_accounting_verdict(addextra, exp, "B1.batch-20|json-pipeline",
                                 "platform_known_gap_error_entry_signature",
                                 {"B1.batch-20|json-pipeline"})[0])
    sig = dict(good, response_execute_entries=19, response_error_entries=1)
    add("M05 error-entry signature on the B1 slot -> platform", "platform",
        entry_accounting_verdict(sig, exp, "B1.batch-20|json-pipeline",
                                 "platform_known_gap_error_entry_signature",
                                 {"B1.batch-20|json-pipeline"})[0])
    nonsig = dict(good, response_execute_entries=19, response_error_entries=0)
    add("M06 unexplained mismatch (no error entry) stays fail", "fail",
        entry_accounting_verdict(nonsig, exp, "B1.batch-20|json-pipeline",
                                 "platform_known_gap_error_entry_signature",
                                 {"B1.batch-20|json-pipeline"})[0])

    # M07: a 4-element B1 order must be rejected (the rev8 expression)
    class _Shim(object):
        pass
    shim = _Shim()
    shim.perf = json.loads(json.dumps(src.perf))
    shim.thr = src.thr
    shim.derived = src.derived
    shim.perf["scenarios"][3]["legs_order_round1"] = ["C", "F", "F", "C"]
    g2 = g2_static(shim)
    g23 = [r for r in g2 if r.id in ("G2.3", "G2.4")]
    add("M07 B1 legs_order back to 4 elements -> G2.3/G2.4 fail", "FAIL",
        "FAIL" if any(r.status == "FAIL" for r in g23) else "PASS")

    # M08 - M11: rerun layout / ledger, on a throwaway legs dir
    tmp = tempfile.mkdtemp(prefix="r84v9-mut-")
    try:
        d = _mk_leg_dir(tmp, "b1-json-pipeline-c-r1-1")
        os.makedirs(os.path.join(tmp, "b1-json-pipeline-c-r1-1-rerun1"), exist_ok=True)
        add("M08 top-level -rerun1 directory present", "FAIL",
            "FAIL" if rerun_layout_violations(
                tmp, os.listdir(tmp)) else "PASS")
        leg = Leg(d)
        # M09: void/attempt-0 next to an accepted root is the *legal* layout
        os.makedirs(os.path.join(d, "void", "attempt-0"), exist_ok=True)
        raw0 = os.path.join(d, "void", "attempt-0", "raw.jsonl")
        open(raw0, "w", encoding="utf-8").write('{"phase":"timed","status":200}\n')
        sha0 = sha256_file(raw0)
        meta = json.load(open(os.path.join(d, "meta.json")))
        meta["rerun_index"] = 1
        meta["void_attempts"] = [{"k": 0, "raw_sha256": sha0,
                                 "void_reasons": ["http_429"],
                                 "start_utc": "2026-11-09T00:00:00Z",
                                 "end_utc": "2026-11-09T00:01:00Z",
                                 "commit": "deadbeef"}]
        open(os.path.join(d, "meta.json"), "w", encoding="utf-8").write(json.dumps(meta))
        ledger = [{"leg_id": "b1-json-pipeline-c-r1-1", "rerun_index": 1,
                   "raw_sha256": sha256_file(os.path.join(d, "raw.jsonl")),
                   "start_utc": "2026-11-09T00:01:00Z", "void_attempts": meta["void_attempts"]}]
        open(os.path.join(tmp, "LEDGER.jsonl"), "w", encoding="utf-8").write(
            json.dumps(ledger[0]) + "\n")
        g6 = g6_ledger_and_git(src, [Leg(d)], tmp)
        g614 = [r for r in g6 if r.id == "G6.14"]
        add("M09 void/attempt-0 + accepted root -> G6.14 PASS", "PASS",
            g614[0].status if g614 else "MISSING")
        # M10: tamper the declared void sha
        meta2 = json.loads(json.dumps(meta))
        meta2["void_attempts"][0]["raw_sha256"] = "0" * 64
        open(os.path.join(d, "meta.json"), "w", encoding="utf-8").write(json.dumps(meta2))
        g6b = g6_ledger_and_git(src, [Leg(d)], tmp)
        g614b = [r for r in g6b if r.id == "G6.14"]
        add("M10 void/attempt-0 sha mismatch -> G6.14 FAIL", "FAIL",
            g614b[0].status if g614b else "MISSING")
        open(os.path.join(d, "meta.json"), "w", encoding="utf-8").write(json.dumps(meta))
        # M11: duplicate ledger id
        open(os.path.join(tmp, "LEDGER.jsonl"), "w", encoding="utf-8").write(
            json.dumps(ledger[0]) + "\n" + json.dumps(ledger[0]) + "\n")
        g6c = g6_ledger_and_git(src, [Leg(d)], tmp)
        g68 = [r for r in g6c if r.id == "G6.8"]
        add("M11 duplicate LEDGER leg_id -> G6.8 FAIL", "FAIL",
            g68[0].status if g68 else "MISSING")
    finally:
        _rmtree(tmp)

    # M12: rule_8 grammar -- r84-void: must not match, r84-leg: must match
    pats = rule_8_patterns(src)
    leg_msg = ("r84-leg: leg_id=b1-json-pipeline-c-r1-1 scenario=B1.batch-20 arm=C round=1 "
               "index=1 criteria_sha16=0000000000000000 freeze=0000000000000000000000000000"
               "0000000000000000")
    void_msg = "r84-void: leg_id=b1-json-pipeline-c-r1-1 attempt=0 reason=http_429"
    matches = bool(pats[0].search(leg_msg)) if pats else False
    not_matches = not any(p.search(void_msg) for p in pats)
    add("M12 r84-leg: matches rule_8, r84-void: does not", "PASS",
        "PASS" if (matches and not_matches) else "FAIL")

    # M13: NP-PLATFORM folding -> NOT_PROVEN and never mergeable
    d = dict(_round_verdict_flags([], src))
    d.update({"complete_valid_set": True, "platform_records": ["x:1"], "fail_cond": []})
    ev = phase_b(src, "non_inferiority_latency", 1, d)
    lab, allowed = phase_d(src, {"non_inferiority_latency": {"label": ev.label,
                                                            "reasons": ev.reasons}}, True, False)
    add("M13 NP-PLATFORM -> NOT_PROVEN and merge_allowed false", "NOT_PROVEN/False",
        "%s/%s" % (lab, allowed if allowed is not None else "?"),
        "reasons=%s" % (ev.reasons,))
    return rows


'''

MATRIX_CLI = r'''
def print_mutation_matrix_v9(src):
    rows = mutation_matrix_v9(src)
    bad_rows = 0
    for mid, exp, got, okk, note in rows:
        print("%-4s %-58s expected=%-18s actual=%-18s %s%s"
              % ("PASS" if okk else "FAIL", mid, exp, got,
                 "" if okk else "<-- MISMATCH", ("  [%s]" % note) if note else ""))
        if not okk:
            bad_rows += 1
    print("MUTATION-MATRIX-V9: %d case(s), %d mismatch(es)" % (len(rows), bad_rows))
    return 0 if bad_rows == 0 else 1


'''


def main():
    s = open(PATH, encoding="utf-8").read()

    # helpers before g5_safety's machinery block
    s = rep(s,
            '''MASK_SPEC_JSON_KEYS = ("query_duration_ms", "last_insert_rowid", "baton")''',
            HELPERS + '''MASK_SPEC_JSON_KEYS = ("query_duration_ms", "last_insert_rowid", "baton")''',
            "P13 helpers")

    # G5.8 uses the helper now
    old_loop = '''            entry_checked += 1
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
                entry_fail.append("%s: %s" % (leg.leg_id, problems[:1]))'''
    new_loop = '''            verdict, problems = entry_accounting_verdict(rec, exp, leg.key, mode, mode_scen)
            if verdict == "skip":
                continue
            entry_checked += 1
            if verdict == "ok":
                continue
            if verdict == "platform":
                entry_platform.append("%s: %s" % (leg.leg_id, problems[:1]))
            else:
                entry_fail.append("%s: %s" % (leg.leg_id, problems[:1]))'''
    s = rep(s, old_loop, new_loop, "P14 g5.8 helper")

    # G2.13: rerun-name gate inside g2_data
    s = rep(s,
            '''    total = len(legs)
    want = src.derived["campaign_legs_total"]["value"]
    out.append(ok("G2.9", "campaign legs on disk = %d == %d" % (total, want)) if total == want else
               bad("G2.9", "campaign legs on disk = %d != %d" % (total, want)))''',
            '''    total = len(legs)
    want = src.derived["campaign_legs_total"]["value"]
    out.append(ok("G2.9", "campaign legs on disk = %d == %d" % (total, want)) if total == want else
               bad("G2.9", "campaign legs on disk = %d != %d" % (total, want)))

    # rev9 G2.13: reruns live in the same slot (``void/attempt-k``); a top-level
    # ``<leg_id>-rerunN`` directory is the revision-8 layout and is rejected outright.
    legs_dir = os.path.dirname(legs[0].path) if legs else None
    layout_bad = rerun_layout_violations(legs_dir, os.listdir(legs_dir)) if legs_dir else []
    out.append(bad("G2.13", "top-level rerun directories present (forbidden in rev9): %s"
                   % layout_bad[:4]) if layout_bad else
               ok("G2.13", "no top-level <leg_id>-rerunN directory; every rerun lives inside "
                           "its own slot under void/attempt-k"))''', "P15 G2.13")

    # CLI flag + dispatch
    s = rep(s,
            '''    ap.add_argument("--legacy-r83", action="store_true", help="replay the R83 numbers (read only)")''',
            '''    ap.add_argument("--mutation-matrix-v9", action="store_true",
                    help="12 revision-9 mutations, each driven through the production code path")
    ap.add_argument("--legacy-r83", action="store_true", help="replay the R83 numbers (read only)")''',
            "P16 cli")

    s = rep(s,
            '''    # ---- legacy mode ----------------------------------------------------------------
    if args.legacy_r83:''',
            '''    # ---- revision-9 mutation matrix (no campaign evidence needed) --------------------
    if args.mutation_matrix_v9:
        rc = print_mutation_matrix_v9(src)
        print("VERDICT: %s" % ("PASS" if rc == 0 else "FAIL"))
        return rc

    # ---- legacy mode ----------------------------------------------------------------
    if args.legacy_r83:''', "P17 dispatch")

    s = rep(s, '''def print_unimplemented(stream=sys.stdout):''',
            MATRIX_CLI + '''def print_unimplemented(stream=sys.stdout):''', "P18 add matrix fn")

    open(PATH, "w", encoding="utf-8").write(s)
    print("part 3 applied; %d bytes" % len(s.encode("utf-8")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
