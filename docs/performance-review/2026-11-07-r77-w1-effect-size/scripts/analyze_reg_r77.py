#!/usr/bin/env python3
"""R77: summarise the 8-leg regression gate.

Usage: analyze_reg_r77.py <evidence-dir>

Legs: legs/reg/reg-r{1,2}-{a1,b1,b2,a2} (2 rounds x A/B/B/A).
Scenarios and thresholds follow criteria.json's reused_from_R76.regression_gate:
  B1.batch-20 json/pb      B/A <= 1.10
  H1.content-20mb json     B/A <= 1.10
  F1.select-1 json/pb      B/A <= 1.10
  L1.list-20 json          B/A <= 1.10
  X1.concurrency c8 qps    B/A >= 0.90
  sustained-c8 qps         B/A >= 0.90
Each harness scenario is 1 warmup + 5 timed; leg-level statistic = median of the
five timed duration_ms values. Round ratio = mean of the two B leg medians over
the mean of the two A leg medians; merged ratio uses the median of all four leg
medians per arm. X1 c8 qps is parsed from the driver's
"X1 concurrency= 8 ... elapsed=...ms" line (same method as R75's aggregate).
"""
from __future__ import annotations

import json
import pathlib
import re
import statistics
import sys

DEFAULT_PREFIX = "reg"


def leg_names(prefix: str) -> dict:
    return {
        "r1": ("%s-r1-a1" % prefix, "%s-r1-b1" % prefix,
               "%s-r1-b2" % prefix, "%s-r1-a2" % prefix),
        "r2": ("%s-r2-a1" % prefix, "%s-r2-b1" % prefix,
               "%s-r2-b2" % prefix, "%s-r2-a2" % prefix),
    }
HARNESS = {
    "B1.batch-20/json": "b1-json",
    "B1.batch-20/protobuf": "b1-pb",
    "H1.content-20mb/json-cursor": "h1-json",
    "F1.select-1/json": "f1-json",
    "F1.select-1/protobuf": "f1-pb",
    "L1.list-20/json": "l1-json",
}
THRESHOLD = {
    "B1.batch-20/json": ("max", 1.10),
    "B1.batch-20/protobuf": ("max", 1.10),
    "H1.content-20mb/json-cursor": ("max", 1.10),
    "F1.select-1/json": ("max", 1.10),
    "F1.select-1/protobuf": ("max", 1.10),
    "L1.list-20/json": ("max", 1.10),
    "X1.concurrency/c8-qps": ("min", 0.90),
    "sustained-c8/qps": ("min", 0.90),
}


def timed_median(legdir: pathlib.Path, harness: str) -> float:
    values = []
    raw = legdir / ("harness-" + harness) / "raw.jsonl"
    for line in raw.read_text().splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        if record.get("phase") != "timed" or record.get("concurrency"):
            continue
        values.append(float(record["duration_ms"]))
    if len(values) != 5:
        raise SystemExit("%s/%s timed=%d != 5" % (legdir, harness, len(values)))
    return statistics.median(values)


def x1_c8_qps(legdir: pathlib.Path) -> float:
    text = (legdir / "driver-x1.txt").read_text(errors="replace")
    matches = re.findall(
        r"X1 concurrency=\s*8\s+n=(\d+)/(\d+)\s+elapsed=([0-9.]+)ms", text)
    if not matches:
        raise SystemExit("%s: no X1 c8 line" % legdir)
    done, planned, elapsed = matches[-1]
    return int(done) / (float(elapsed) / 1000.0)


def c8_qps(legdir: pathlib.Path) -> float:
    summary = json.loads((legdir / "harness-c8" / "summary.json").read_text())
    return float(summary["timed"]["throughput_qps"])


def ratio(metric: str, a_values: list[float], b_values: list[float]) -> float:
    if metric.startswith("X1.concurrency") or metric.startswith("sustained"):
        return statistics.median(b_values) / statistics.median(a_values)
    return statistics.median(b_values) / statistics.median(a_values)


def main() -> int:
    arguments = sys.argv[1:]
    prefix = DEFAULT_PREFIX
    if "--prefix" in arguments:
        prefix = arguments[arguments.index("--prefix") + 1]
        arguments = [a for a in arguments if a != "--prefix" and a != prefix]
    evidence = pathlib.Path(arguments[0])
    legs_map = leg_names(prefix)
    legs = {round_name: [evidence / "legs" / "reg" / leg for leg in names]
            for round_name, names in legs_map.items()}
    for paths in legs.values():
        for path in paths:
            if not (path / "leg-validity.json").exists():
                raise SystemExit("missing reg leg %s" % path)
            validity = json.loads((path / "leg-validity.json").read_text())
            if validity.get("valid") is not True:
                raise SystemExit("invalid reg leg %s: %s" % (path, validity.get("violations")))

    metrics = {}
    for name, harness in HARNESS.items():
        metrics[name] = {
            round_name: {
                "a": [timed_median(legs[round_name][0], harness),
                      timed_median(legs[round_name][3], harness)],
                "b": [timed_median(legs[round_name][1], harness),
                      timed_median(legs[round_name][2], harness)],
            } for round_name in legs_map}
    metrics["X1.concurrency/c8-qps"] = {
        round_name: {
            "a": [x1_c8_qps(legs[round_name][0]), x1_c8_qps(legs[round_name][3])],
            "b": [x1_c8_qps(legs[round_name][1]), x1_c8_qps(legs[round_name][2])],
        } for round_name in legs_map}
    metrics["sustained-c8/qps"] = {
        round_name: {
            "a": [c8_qps(legs[round_name][0]), c8_qps(legs[round_name][3])],
            "b": [c8_qps(legs[round_name][1]), c8_qps(legs[round_name][2])],
        } for round_name in legs_map}

    document = {"legs": {k: [str(p) for p in v] for k, v in legs.items()}, "metrics": {}}
    for name, rounds in metrics.items():
        all_a = [value for round_name in legs_map for value in rounds[round_name]["a"]]
        all_b = [value for round_name in legs_map for value in rounds[round_name]["b"]]
        round_ratios = {round_name: statistics.fmean(rounds[round_name]["b"])
                        / statistics.fmean(rounds[round_name]["a"])
                        for round_name in legs_map}
        merged = ratio(name, all_a, all_b)
        direction, threshold = THRESHOLD[name]
        passed = merged <= threshold if direction == "max" else merged >= threshold
        document["metrics"][name] = {
            "direction": direction,
            "threshold": threshold,
            "a_leg_values": all_a,
            "b_leg_values": all_b,
            "round_ratios": round_ratios,
            "merged_ratio": merged,
            "pass": passed,
        }

    out = evidence / "invariants" / ("reg-results.json" if prefix == DEFAULT_PREFIX else "%s-results.json" % prefix)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    for name, entry in document["metrics"].items():
        print("%-32s merged=%.4f round1=%.4f round2=%.4f %s" % (
            name, entry["merged_ratio"], entry["round_ratios"]["r1"],
            entry["round_ratios"]["r2"], "PASS" if entry["pass"] else "FAIL"))
    print("written_to", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
