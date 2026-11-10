#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Re-run every cited case with the final generator and capture the raw output.

Usage: python3 -B run_cases.py <evidence_dir> <out_dir>
"""
import os
import subprocess
import sys

CASES = [
    ("clean", "control: every gate must PASS"),
    ("f1ci-json", "B-1: F1 json tm10 1.05 but CI upper 1.575"),
    ("f1ci-pb", "B-1: F1 protobuf the same"),
    ("f1ci-l1", "B-1: L1 the same"),
    ("f1tm10", "B-1 other side: tm10 1.15 with CI 1.15 <= 1.20"),
    ("f1ci-eq", "B-1 boundary: CI upper exactly 1.2000"),
    ("f1ci-eps", "B-1 boundary: CI upper 1.2007"),
    ("w1total", "B-2: platform 1.05, total 2.00"),
    ("w1eq", "B-2 boundary: total exactly 1.15"),
    ("w1eps", "B-2 boundary: total 1.15067"),
    ("w1plat", "B-2 other side: platform 1.35, total 1.05"),
    ("b1tailf", "N-5: 5 tails per F leg, +8.33pp"),
    ("zero-slow", "N-7: no slow request anywhere"),
    ("arm-swap", "N-3: L1 C leg -> arm A in both files, renumbered"),
    ("legtxt-arm", "N-4: leg.txt arm F vs meta.json arm C"),
    ("gate0-repeat", "N-6: Gate 0-X1 repeat 0.4055"),
    ("gate0-stall", "N-6: Gate 0-X1 slow_rate 0.36"),
    ("gate0-gap", "N-6: Gate 0-X1 block gap 6.0 s"),
    ("gate0-empty", "N-6: Gate 0-X1 run1 summary.json missing"),
]


def main():
    evid, out = sys.argv[1:3]
    gen = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mkcamp.py")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    os.makedirs(out, exist_ok=True)
    lines = []
    for variant, note in CASES:
        camp = "/private/tmp/r84v2/final-%s" % variant
        subprocess.run([sys.executable, "-B", gen, camp, variant], env=env, check=True,
                       stdout=subprocess.DEVNULL)
        r = subprocess.run([sys.executable, "-B", os.path.join(evid, "checks", "check.py"),
                            "--legs", os.path.join(camp, "legs"),
                            "--criteria", os.path.join(evid, "criteria.json"),
                            "--r83-root", "/private/tmp/r83-construction/wt"],
                           env=env, cwd=evid, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True)
        dst = os.path.join(out, "case-%s.txt" % variant)
        with open(dst, "w", encoding="utf-8") as f:
            f.write("# case: %s\nexit_code: %d\n\n" % (note, r.returncode))
            f.write(r.stdout)
        verdict = [l for l in r.stdout.splitlines() if l.startswith("VERDICT")]
        gates = [l for l in r.stdout.splitlines() if l.startswith("GATES")]
        lat = [l for l in r.stdout.splitlines() if l.strip().startswith("non_inferiority_latency r1")
               or l.strip().startswith("W1 ") or l.strip().startswith("Gate 0-X1")]
        lines.append("%-14s exit=%d %s" % (variant, r.returncode, verdict[0] if verdict else "?"))
        for x in gates + lat:
            lines.append("    " + x.strip()[:220])
    with open(os.path.join(out, "case-summary.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
