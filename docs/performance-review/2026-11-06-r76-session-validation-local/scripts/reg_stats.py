#!/usr/bin/env python3
"""R76 regression-gate aggregation.

Usage: reg_stats.py <evidence-dir> <out.json> [round ...]

Per scenario: pool all timed samples of the two A legs vs the two B legs inside
each round, report the per-round ratio and the pooled ratio. X1 reads the c8
level from the driver console line (n/elapsed); sustained-c8 reads
harness-c8/summary.json timed.throughput_qps. c16 429s are reported, never used.
"""
from __future__ import annotations

import json
import math
import pathlib
import re
import statistics
import sys

SCENARIOS = (
    ("W1.insert/json", "w1-json"),
    ("B1.batch-20/json", "b1-json"),
    ("B1.batch-20/protobuf", "b1-pb"),
    ("H1.content-20mb/json-cursor", "h1-json"),
)


def timed(path: pathlib.Path) -> list[float]:
    if not path.exists():
        return []
    values = []
    for line in path.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        if record.get("phase") != "timed":
            continue
        if record.get("concurrency"):
            continue
        values.append(float(record["duration_ms"]))
    return values


def median(values):
    return statistics.median(values) if values else None


def main() -> int:
    evidence = pathlib.Path(sys.argv[1])
    out = pathlib.Path(sys.argv[2])
    rounds = [int(value) for value in sys.argv[3:]] or [1, 2]
    document = {"rounds": {}, "scenarios": {}}

    for scenario, harness in SCENARIOS:
        overall = {"a": [], "b": [], "per_round": {}}
        for round_index in rounds:
            legs = {"a": [], "b": []}
            for suffix, side in (("a1", "a"), ("b1", "b"), ("b2", "b"), ("a2", "a")):
                legs[side].extend(timed(evidence / "legs" / "reg"
                                        / ("r%d-%s" % (round_index, suffix))
                                        / ("harness-" + harness) / "raw.jsonl"))
            if not legs["a"] or not legs["b"]:
                continue
            overall["per_round"]["r%d" % round_index] = {
                "a_samples": len(legs["a"]), "b_samples": len(legs["b"]),
                "a_p50": median(legs["a"]), "b_p50": median(legs["b"]),
                "ratio": median(legs["b"]) / median(legs["a"]),
            }
            overall["a"].extend(legs["a"])
            overall["b"].extend(legs["b"])
        if overall["a"] and overall["b"]:
            overall["a_samples"] = len(overall["a"])
            overall["b_samples"] = len(overall["b"])
            overall["a_p50"] = median(overall["a"])
            overall["b_p50"] = median(overall["b"])
            overall["ratio"] = overall["b_p50"] / overall["a_p50"]
        overall.pop("a")
        overall.pop("b")
        document["scenarios"][scenario] = overall

    x1 = {"levels": {}, "a_qps": [], "b_qps": [], "c16_429": {}}
    for round_index in rounds:
        for suffix in ("a1", "b1", "b2", "a2"):
            leg = "r%d-%s" % (round_index, suffix)
            side = "a" if suffix.startswith("a") else "b"
            driver = evidence / "legs" / "reg" / leg / "driver-x1.txt"
            if not driver.exists():
                continue
            for line in driver.read_text(errors="replace").splitlines():
                match = re.search(
                    r"X1 concurrency=\s*(\d+)\s+n=(\d+)/(\d+) elapsed=([0-9.]+)ms"
                    r"(?: p50=([0-9.]+)ms p95=([0-9.]+)ms p99=([0-9.]+)ms)? 429=(\d+)",
                    line)
                if not match:
                    continue
                level, done, planned, elapsed, p50, p95, p99, quota = match.groups()
                record = {
                    "leg": leg, "n": int(done), "planned": int(planned),
                    "qps": int(done) / (float(elapsed) / 1000.0),
                    "p50_ms": float(p50) if p50 else None,
                    "p95_ms": float(p95) if p95 else None,
                    "p99_ms": float(p99) if p99 else None,
                    "status_429": int(quota),
                }
                x1["levels"].setdefault(level, {})[leg] = record
                if level == "8" and record["status_429"] == 0 and int(done) == int(planned):
                    x1["a_qps" if side == "a" else "b_qps"].append(record["qps"])
                if level == "16":
                    x1["c16_429"][leg] = record["status_429"]
    if x1["a_qps"] and x1["b_qps"]:
        x1["a_median_qps"] = median(x1["a_qps"])
        x1["b_median_qps"] = median(x1["b_qps"])
        x1["c8_ratio"] = x1["b_median_qps"] / x1["a_median_qps"]
    document["scenarios"]["X1.concurrency/c8-qps"] = x1

    sustained = {"legs": {}, "a_qps": [], "b_qps": []}
    for round_index in rounds:
        for suffix in ("a1", "b1", "b2", "a2"):
            leg = "r%d-%s" % (round_index, suffix)
            side = "a" if suffix.startswith("a") else "b"
            summary = evidence / "legs" / "reg" / leg / "harness-c8" / "summary.json"
            if not summary.exists():
                continue
            document_row = json.loads(summary.read_text())
            value = (document_row.get("timed") or {}).get("throughput_qps")
            if value is None:
                continue
            sustained["legs"][leg] = {
                "qps": value,
                "failures": (document_row.get("timed") or {}).get("failures"),
                "status": (document_row.get("timed") or {}).get("status_counts"),
            }
            sustained["a_qps" if side == "a" else "b_qps"].append(value)
    if sustained["a_qps"] and sustained["b_qps"]:
        sustained["a_median_qps"] = median(sustained["a_qps"])
        sustained["b_median_qps"] = median(sustained["b_qps"])
        sustained["ratio"] = sustained["b_median_qps"] / sustained["a_median_qps"]
    document["scenarios"]["sustained-c8/qps"] = sustained

    document["rounds"] = {str(r): sorted(p.name for p in (evidence / "legs" / "reg").glob("r%d-*" % r)) for r in rounds}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    print(json.dumps(document, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
