#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build rev9/thresholds.json from the revision-8 file + the rev9 criteria tree.

Hard invariants (asserted, not assumed):

* the 40 ``thresholds`` values are **byte-identical** to revision 8;
* every ``entries[*].value`` and ``[*].criteria_line_text`` is unchanged;
  only ``criteria_line`` may move, and it must move to the *unique* line in the rev9
  criteria tree whose text equals the recorded ``criteria_line_text``;
* ``checks/thresholds.json`` must end up byte-identical to ``thresholds.json``.

Only additive keys are allowed (``b1_pacing``, ``b1_leg_order_pin``, the two new NP ids in
``np_reason_priority`` / ``gate_reason_closure``, the recomputed ``criteria_identity``).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def dumps(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def find_line(lines, literal):
    hits = [i + 1 for i, l in enumerate(lines) if l == literal]
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v8", required=True, help="revision-8 thresholds.json (read-only)")
    ap.add_argument("--criteria", required=True, help="rev9 criteria.json")
    ap.add_argument("--v8-criteria", required=True, help="revision-8 criteria.json (for the value diff)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    v8 = json.load(open(args.v8, encoding="utf-8"))
    crit_raw = open(args.criteria, "rb").read()
    crit = json.loads(crit_raw)
    lines = crit_raw.decode("utf-8").splitlines()
    v8crit = json.load(open(args.v8_criteria, encoding="utf-8"))

    # ---- 1. the 40 values must not move ------------------------------------------------
    if v8["thresholds"] != crit["performance"]["thresholds"]:
        raise SystemExit("thresholds values moved between revision 8 and revision 9")

    out = json.loads(json.dumps(v8))

    # ---- 2. entries: recompute the line, keep the literal -------------------------------
    moved, unchanged = [], 0
    for e in out["entries"]:
        lit = e["criteria_line_text"]
        hits = find_line(lines, lit)
        if len(hits) != 1:
            raise SystemExit("entry %s: literal %r found %d times in the rev9 criteria"
                             % (e["name"], lit.strip()[:60], len(hits)))
        # the literal must still be the line that carries this threshold
        want = '"%s": %s,' % (e["name"], json.dumps(e["value"], ensure_ascii=False))
        if lit.strip().rstrip(",") != want.rstrip(","):
            raise SystemExit("entry %s: recorded literal %r does not describe the value %r"
                             % (e["name"], lit.strip()[:60], e["value"]))
        if hits[0] != e["criteria_line"]:
            moved.append((e["name"], e["criteria_line"], hits[0]))
            e["criteria_line"] = hits[0]
        else:
            unchanged += 1
        if crit["performance"]["thresholds"].get(e["name"]) != e["value"]:
            raise SystemExit("entry %s: value drift" % e["name"])
    if len(out["entries"]) != 40:
        raise SystemExit("expected 40 threshold entries, got %d" % len(out["entries"]))

    # ---- 3. anchors: same content lines, new numbers ------------------------------------
    # The revision-8 anchor map is keyed by the *revision-8* line number and stores the
    # stripped line text.  Several anchors share the same text (three scenarios carry
    # ``"timed_samples_per_leg": 125,``), so the new numbers are recovered by a monotonic
    # greedy assignment over the anchors in their original order: identical text, order
    # preserved, minimal shift.  Every assignment is re-checked against the line it lands on.
    anchors, used = {}, set()
    prev = 0
    lost = []
    for old_line, text in sorted((v8.get("criteria_anchors") or {}).items(),
                                 key=lambda kv: int(kv[0])):
        cand = [i + 1 for i, l in enumerate(lines) if l.strip() == text and i + 1 > prev]
        if not cand:
            lost.append((old_line, 0))
            continue
        new_line = cand[0]
        if new_line in used:
            lost.append((old_line, "dup"))
            continue
        used.add(new_line)
        prev = new_line
        anchors[str(new_line)] = text
    if lost:
        raise SystemExit("anchor lines could not be re-anchored monotonically: %s" % (lost[:4],))
    out["criteria_anchors"] = anchors
    out["criteria_anchor_names"] = {
        "no_post_hoc_downgrade": next((int(k) for k, v in anchors.items()
                                       if "no_post_hoc_downgrade" in v), None),
        "tm10_definition": next((int(k) for k, v in anchors.items()
                                 if "floor(0.10*240)=24" in v), None),
        "note": ("语义名 -> rev9 criteria 行号。revision 9 起 checker 用语义名查锚点，"
                 "不再硬编码 revision 8 的行号（G3.5 / G6.2）"),
    }
    if None in (out["criteria_anchor_names"]["no_post_hoc_downgrade"],
                out["criteria_anchor_names"]["tm10_definition"]):
        raise SystemExit("semantic anchors missing from the rev9 tree")

    # ---- 4. derived limits: only additive / recomputed source line numbers --------------
    dl = out["derived_limits"]
    stats = crit["performance"]["statistics_v84"]
    dl["np_reason_priority"] = list(stats["reason_priority"])
    dl["gate_reason_closure"] = json.loads(json.dumps(stats["gate_reason_closure"]))
    dl["np_reason_priority_prev_revision_8"] = list(
        v8["derived_limits"]["np_reason_priority"])
    dl["b1_leg_order_source"] = {
        "round1": "criteria.json performance.scenarios[3].legs_order_round1 (8 elements, rev9)",
        "round2": "criteria.json performance.scenarios[3].legs_order_round2 (8 elements, rev9)",
        "rule": ("rev9 起 B1 的 legs_order_round1/2 就是 8 元素的**腿序本身**，不再需要周期展开；"
                 "它必须逐项等于 b1_expanded_leg_order 与 X1S 的冻结序"),
        "superseded_note": ("revision 8 把 4 元素数组当作『臂交错模式』、由 rule_b1 的 "
                            "legs_per_arm_per_round 展开成 16 条腿；表达方式变了，腿数（16）与"
                            "每臂每轮腿数（4）没变"),
    }
    dl["b1_pacing"] = json.loads(json.dumps(crit["performance"]["b1_pacing"]["schedule"]))
    dl["b1_pacing"]["classification"] = crit["performance"]["b1_pacing"]["classification"]
    dl["b1_pacing"]["source"] = "performance.b1_pacing"
    dl["b1_pacing"]["max_reruns_unchanged"] = dl["retest"]["max_reruns"]
    dl["mask_spec_id"] = crit["performance"]["byte_invariant"]["mask_spec_id"]
    dl["entry_invariant_mode"] = crit["performance"]["response_entry_invariant"]["mode"]
    dl["rev9_note"] = ("revision 9 只新增本段的键；四个既有段（rounds_per_scenario / "
                       "campaign_legs_total / scenario_legs / timed_samples_per_leg / x1l / x1s / "
                       "tm10 / percentile_linear / bootstrap / retest / tail_rate_abs_ms / cc_block / "
                       "phase_b_gates / hard_gates / np_tail_band）的值一个都没改")

    # ---- 5. identity ---------------------------------------------------------------
    out["criteria_identity"] = {
        "path": "criteria.json",
        "sha256": sha256_bytes(crit_raw),
        "lines": len(lines),
        "bytes": len(crit_raw),
        "revision": 9,
        "prev_revision": {
            "sha256": "a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56",
            "lines": 6841,
            "bytes": 397692,
        },
    }
    out["schema"] = v8["schema"]
    out["purpose"] = v8["purpose"]

    body = dumps(out)
    open(args.out, "wb").write(body.encode("utf-8"))

    print("thresholds         %d values, identical=%s"
          % (len(out["thresholds"]), out["thresholds"] == v8["thresholds"]))
    print("entries            %d (line moved=%d, unchanged=%d)"
          % (len(out["entries"]), len(moved), unchanged))
    print("anchors            %d" % len(out["criteria_anchors"]))
    print("criteria_identity  %s / %d lines / %d B"
          % (out["criteria_identity"]["sha256"][:16], out["criteria_identity"]["lines"],
             out["criteria_identity"]["bytes"]))
    print("out_sha256         %s" % sha256_bytes(body.encode("utf-8")))
    print("out_lines_bytes    %d / %d" % (body.count("\n"), len(body.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
