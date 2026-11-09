#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Independent recompute of the R83 legacy numbers.

Deliberately does NOT import checks/check.py or checks/second_impl.py.
Everything (mean, linear-interpolation percentile, trimmed mean, load) is
re-derived here from the raw R83 evidence.

Usage: python3 -B independent_recompute.py <r83_evidence_dir>
"""
import json
import os
import sys


def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(p):
    out = []
    with open(p, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def mean(xs):
    xs = list(xs)
    return sum(xs) / float(len(xs))


def pct_linear(vals, q):
    """Linear interpolation percentile, pos = (n-1)*q  (the sas/Excel/NumPy default)."""
    v = sorted(vals)
    n = len(v)
    if n == 1:
        return v[0]
    pos = (n - 1) * q
    lo = int(pos // 1)
    frac = pos - lo
    if lo + 1 >= n:
        return v[lo]
    return v[lo] + frac * (v[lo + 1] - v[lo])


def trimmed_mean(vals, frac=0.10):
    v = sorted(vals)
    k = int(len(v) * frac)          # floor
    core = v[k:len(v) - k]
    return mean(core)


def soak_ratio(legs_dir, legs):
    first, last = [], []
    for name in legs:
        blocks = [b for b in load_json(os.path.join(legs_dir, name, "soak", "summary.json"))["blocks"]
                  if not b.get("warmup")]
        first += [float(b["throughput_qps"]) for b in blocks[:3]]
        last += [float(b["throughput_qps"]) for b in blocks[-3:]]
    return mean(last) / mean(first), len(first), len(last)


def x1_level_elapsed_ms(legs_dir, legs, level=8):
    total = 0.0
    for name in legs:
        meta = load_json(os.path.join(legs_dir, name, "meta.json"))
        rows = [r for r in meta["x1_levels"] if int(r["level"]) == level]
        assert len(rows) == 1, (name, len(rows))
        total += float(rows[0]["harness_line"]["elapsed_ms"])
    return total


def x1_c8_durations(legs_dir, legs):
    vals = []
    for name in legs:
        for r in load_jsonl(os.path.join(legs_dir, name, "raw.jsonl")):
            if r.get("phase") == "timed" and r.get("concurrency") == 8:
                vals.append(float(r["duration_ms"]))
    return vals


def main():
    root = sys.argv[1]
    legs_dir = os.path.join(root, "legs")
    pins = load_json(os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "base", "checks", "check-pins.json"))["legacy_expectations"] \
        if len(sys.argv) > 2 and sys.argv[2] == "--pins-from-base" else None

    res = {}

    # 1..4 soak
    for item in [("soak_C_r1", 0.8675, ["soak-json-pipeline-C-r1-1", "soak-json-pipeline-C-r1-4"]),
                 ("soak_F_r1", 0.8913, ["soak-json-pipeline-F-r1-2", "soak-json-pipeline-F-r1-3"]),
                 ("soak_C_r2", 0.9124, ["soak-json-pipeline-C-r2-2", "soak-json-pipeline-C-r2-3"]),
                 ("soak_F_r2", 0.9048, ["soak-json-pipeline-F-r2-1", "soak-json-pipeline-F-r2-4"])]:
        key, want, names = item
        try:
            val, nf, nl = soak_ratio(legs_dir, names)
            res[key] = {"computed": val, "pinned": want, "delta": abs(val - want),
                        "n_first": nf, "n_last": nl}
        except Exception as exc:                                  # noqa: BLE001
            res[key] = {"error": "%s: %s" % (type(exc).__name__, exc), "pinned": want}

    # 5..6 X1 c8 qps ratio from level wall clock
    for item in [("x1_qps_r1", 0.8302,
                  ["x1-json-pipeline-C-r1-1", "x1-json-pipeline-C-r1-4"],
                  ["x1-json-pipeline-F-r1-2", "x1-json-pipeline-F-r1-3"]),
                 ("x1_qps_r2", 1.5000,
                  ["x1-json-pipeline-C-r2-2", "x1-json-pipeline-C-r2-3"],
                  ["x1-json-pipeline-F-r2-1", "x1-json-pipeline-F-r2-4"])]:
        key, want, c, f = item
        try:
            cms = x1_level_elapsed_ms(legs_dir, c)
            fms = x1_level_elapsed_ms(legs_dir, f)
            cq, fq = 100 / (cms / 1000.0), 100 / (fms / 1000.0)
            res[key] = {"computed": fq / cq, "pinned": want, "delta": abs(fq / cq - want),
                        "elapsed_ms": {"C": cms, "F": fms}, "qps": {"C": cq, "F": fq}}
        except Exception as exc:                                  # noqa: BLE001
            res[key] = {"error": "%s: %s" % (type(exc).__name__, exc), "pinned": want}

    # 7..8 X1 c8 p95 ratio from merged per-request durations
    for item in [("x1_p95_r1", 0.7573,
                  ["x1-json-pipeline-C-r1-1", "x1-json-pipeline-C-r1-4"],
                  ["x1-json-pipeline-F-r1-2", "x1-json-pipeline-F-r1-3"]),
                 ("x1_p95_r2", 0.6877,
                  ["x1-json-pipeline-C-r2-2", "x1-json-pipeline-C-r2-3"],
                  ["x1-json-pipeline-F-r2-1", "x1-json-pipeline-F-r2-4"])]:
        key, want, c, f = item
        try:
            cd = sorted(x1_c8_durations(legs_dir, c))
            fd = sorted(x1_c8_durations(legs_dir, f))
            cp, fp = pct_linear(cd, 0.95), pct_linear(fd, 0.95)
            res[key] = {"computed": fp / cp, "pinned": want, "delta": abs(fp / cp - want),
                        "n": [len(cd), len(fd)], "p95": {"C": cp, "F": fp}}
        except Exception as exc:                                  # noqa: BLE001
            res[key] = {"error": "%s: %s" % (type(exc).__name__, exc), "pinned": want}

    # 9 B1 r2 tm10 point estimate (supplementary)
    try:
        cvals, fvals = [], []
        for name in ["b1-json-pipeline-C-r2-2", "b1-json-pipeline-C-r2-3"]:
            cvals += [float(r["duration_ms"]) for r in
                      load_jsonl(os.path.join(legs_dir, name, "raw.jsonl")) if r.get("phase") == "timed"]
        for name in ["b1-json-pipeline-F-r2-1", "b1-json-pipeline-F-r2-4"]:
            fvals += [float(r["duration_ms"]) for r in
                      load_jsonl(os.path.join(legs_dir, name, "raw.jsonl")) if r.get("phase") == "timed"]
        val = trimmed_mean(fvals) / trimmed_mean(cvals)
        res["b1_r2_tm10"] = {"computed": val, "pinned": 1.0944, "delta": abs(val - 1.0944),
                             "n": [len(cvals), len(fvals)]}
    except Exception as exc:                                      # noqa: BLE001
        res["b1_r2_tm10"] = {"error": "%s: %s" % (type(exc).__name__, exc), "pinned": 1.0944}

    print(json.dumps(res, ensure_ascii=False, indent=1, sort_keys=True))
    bad = [k for k, v in res.items() if "error" in v or v["delta"] > 5e-05]
    print("MISMATCH_KEYS: %s" % (bad or "none"))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
