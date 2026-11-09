#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Hand-change 5 pinned thresholds in a COPY of the evidence dir and show the gate label flips.

Never touches the repository copy.  The overall campaign label is additionally forced to
NOT_PROVEN(NP-VOID) by the deliberate thresholds.json sha mismatch (that is itself the G1 pin
being live), so the object under test here is the per-gate label in the JSON report.

Usage: python3 -B thresh_flip.py <evidence_copy> <checker_py> <campaign_legs> <out.json>
"""
import json
import os
import subprocess
import sys

THR = None


def run(ev, checker, legs, out):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    cmd = [sys.executable, "-B", checker, "--legs", legs,
           "--criteria", os.path.join(ev, "criteria.json"),
           "--r83-root", "/private/tmp/r83-construction/wt",
           "--json-out", out]
    subprocess.run(cmd, env=env, cwd=ev, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    if not os.path.isfile(out):
        return None
    with open(out, encoding="utf-8") as f:
        return json.load(f)


def set_thr(ev, name, value):
    p = os.path.join(ev, "checks", "thresholds.json")
    doc = json.load(open(p, encoding="utf-8"))
    doc["thresholds"][name] = value
    with open(p, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")


def main():
    ev, checker, legs, out = sys.argv[1:5]
    cases = [
        ("f1_l1_ci_upper", 1.2, 1.6, "/private/tmp/r84v2/camp-f1ci-json/legs",
         "non_inferiority_latency"),
        ("w1_total_ratio", 1.15, 2.5, "/private/tmp/r84v2/camp-w1total/legs", "write_w1"),
        ("x1_throughput_floor", 0.9, 1.1, "/private/tmp/r84v2/camp-clean/legs", "concurrency_x1"),
        ("retention_floor", 0.9, 0.99, "/private/tmp/r84v2/camp-clean/legs", "retention"),
        ("b1_tail_absolute_ms", 4.0, 7.0, "/private/tmp/r84v2/camp-b1tailf/legs",
         "non_inferiority_latency"),
        ("soak_decay_floor", 0.9, 1.05, "/private/tmp/r84v2/camp-clean/legs", "soak"),
        ("x1_ci_lower", 0.8, 1.1, "/private/tmp/r84v2/camp-clean/legs", "concurrency_x1"),
    ]
    print("%-24s %-8s %-10s %-10s %s" % ("threshold", "from->to", "before", "after", "flip"))
    for name, old, new, lg, gate in cases:
        set_thr(ev, name, old)
        a = run(ev, checker, lg, os.path.join("/private/tmp/r84v2/json", "flip-before.json"))
        before = (a or {}).get("gates", {}).get(gate, {}).get("label")
        set_thr(ev, name, new)
        b = run(ev, checker, lg, os.path.join("/private/tmp/r84v2/json", "flip-after.json"))
        after = (b or {}).get("gates", {}).get(gate, {}).get("label")
        set_thr(ev, name, old)
        print("%-24s %-14s %-10s %-10s %s" % (name, "%s->%s" % (old, new), before, after,
                                              "YES" if before != after else "NO"))
    # leave the copy at the pinned values again


if __name__ == "__main__":
    main()
