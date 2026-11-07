#!/usr/bin/env python3
"""R76 aggregation: per-pair ratios, Mann-Whitney, leg bootstrap, regression.

Usage:
  aggregate.py main  <evidence-dir> <out-prefix>
  aggregate.py reg   <evidence-dir> <out-prefix>

The `main` mode reads legs/main/p*/{harness-f1-json,harness-f1-pb,harness-l1-json}
and writes one JSON document per protocol with the frozen statistics.
The `reg` mode reads legs/reg/r*/ and summarises the regression gate.
"""
from __future__ import annotations

import json
import math
import pathlib
import random
import re
import statistics
import sys

PAIRS = 6
BOOTSTRAP = 10000
SEED = 20261106


def timed(path: pathlib.Path) -> list[float]:
    values = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            record = json.loads(line)
            if record.get("phase") != "timed":
                continue
            if record.get("concurrency"):
                continue
            values.append(float(record["duration_ms"]))
    return values


def leg_paths(evidence: pathlib.Path, group: str, leg: str, harness: str) -> pathlib.Path:
    return evidence / "legs" / group / leg / ("harness-" + harness) / "raw.jsonl"


def leg_meta(evidence: pathlib.Path, group: str, leg: str) -> dict:
    path = evidence / "legs" / group / leg / "leg.txt"
    out = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                out[key.strip()] = value.strip()
    return out


def median(values: list[float]) -> float:
    return statistics.median(values)


def mann_whitney(a: list[float], b: list[float]) -> dict:
    """Two-sided Mann-Whitney U with tie correction and continuity correction."""
    combined = [(value, 0) for value in a] + [(value, 1) for value in b]
    combined.sort()
    ranks = [0.0] * len(combined)
    index = 0
    tie_groups = []
    while index < len(combined):
        end = index + 1
        while end < len(combined) and combined[end][0] == combined[index][0]:
            end += 1
        average = (index + 1 + end) / 2.0
        for position in range(index, end):
            ranks[position] = average
        tie_groups.append(end - index)
        index = end
    rank_sum_a = sum(rank for rank, (_, side) in zip(ranks, combined) if side == 0)
    n_a, n_b = len(a), len(b)
    u_a = rank_sum_a - n_a * (n_a + 1) / 2.0
    u_b = n_a * n_b - u_a
    u = min(u_a, u_b)
    mean = n_a * n_b / 2.0
    total = n_a + n_b
    tie_term = sum(group ** 3 - group for group in tie_groups)
    variance = (n_a * n_b / 12.0) * ((total + 1) - tie_term / (total * (total - 1)))
    if variance <= 0:
        return {"u": u, "z": 0.0, "p": 1.0}
    z = (u - mean + 0.5) / math.sqrt(variance)
    p = math.erfc(abs(z) / math.sqrt(2.0))
    return {"u": u, "z": z, "p": p}


def leg_bootstrap(a_legs: list[list[float]], b_legs: list[list[float]]) -> dict:
    generator = random.Random(SEED)
    ratios = []
    for _ in range(BOOTSTRAP):
        sample_a = []
        sample_b = []
        for _ in range(len(a_legs)):
            sample_a.extend(a_legs[generator.randrange(len(a_legs))])
        for _ in range(len(b_legs)):
            sample_b.extend(b_legs[generator.randrange(len(b_legs))])
        median_a = statistics.median(sample_a)
        median_b = statistics.median(sample_b)
        if median_a > 0:
            ratios.append(median_b / median_a)
    ratios.sort()
    return {
        "samples": len(ratios),
        "lower": ratios[int(0.025 * len(ratios))],
        "upper": ratios[int(0.975 * len(ratios)) - 1],
        "median": statistics.median(ratios),
    }


def protocol_stats(evidence: pathlib.Path, harness: str) -> dict:
    pairs = []
    a_legs = []
    b_legs = []
    a_all = []
    b_all = []
    for pair in range(1, PAIRS + 1):
        name = "p%d" % pair
        sides = {"a": ["a1", "a2"], "b": ["b1", "b2"]}
        values = {"a": [], "b": []}
        for side, suffixes in sides.items():
            for suffix in suffixes:
                leg = "%s-%s" % (name, suffix)
                path = leg_paths(evidence, "main", leg, harness)
                data = timed(path)
                values[side].extend(data)
                if side == "a":
                    a_legs.append(data)
                else:
                    b_legs.append(data)
        a_all.extend(values["a"])
        b_all.extend(values["b"])
        pairs.append({
            "pair": name,
            "a_samples": len(values["a"]),
            "b_samples": len(values["b"]),
            "a_p50_ms": median(values["a"]),
            "b_p50_ms": median(values["b"]),
            "ratio": median(values["b"]) / median(values["a"]),
        })
    ratios = [item["ratio"] for item in pairs]
    result = {
        "protocol": harness,
        "pairs": pairs,
        "median_ratio": median(ratios),
        "pairs_below_one": sum(1 for value in ratios if value < 1.0),
        "pooled_a_samples": len(a_all),
        "pooled_b_samples": len(b_all),
        "pooled_a_p50_ms": median(a_all),
        "pooled_b_p50_ms": median(b_all),
        "pooled_ratio": median(b_all) / median(a_all),
        "mann_whitney": mann_whitney(a_all, b_all),
        "bootstrap": leg_bootstrap(a_legs, b_legs),
    }
    result["futility_median_first3"] = median(ratios[:3])
    return result


def verdict(protocol: dict) -> dict:
    checks = {
        "median_le_0.80": protocol["median_ratio"] <= 0.80,
        "at_least_5_of_6_below_1.00": protocol["pairs_below_one"] >= 5,
        "mann_whitney_p_lt_0.01": protocol["mann_whitney"]["p"] < 0.01,
        "bootstrap_upper_lt_0.90": protocol["bootstrap"]["upper"] < 0.90,
    }
    return {"checks": checks, "pass": all(checks.values())}


def regression_stats(evidence: pathlib.Path) -> dict:
    scenarios = {}

    def collect(scenario: str, harness: str, group: str = "reg") -> dict:
        a_values, b_values = [], []
        per_round = {}
        for round_index in (1, 2):
            ra, rb = [], []
            for suffix, side, bucket in (("a1", "a", ra), ("b1", "b", rb),
                                         ("b2", "b", rb), ("a2", "a", ra)):
                leg = "r%d-%s" % (round_index, suffix)
                bucket.extend(timed(leg_paths(evidence, group, leg, harness)))
            per_round["r%d" % round_index] = {
                "a_p50": median(ra), "b_p50": median(rb),
                "ratio": median(rb) / median(ra),
            }
            a_values.extend(ra)
            b_values.extend(rb)
        return {
            "a_samples": len(a_values), "b_samples": len(b_values),
            "a_p50_ms": median(a_values), "b_p50_ms": median(b_values),
            "ratio": median(b_values) / median(a_values),
            "per_round": per_round,
        }

    for name, harness in (("W1.insert/json", "w1-json"),
                          ("B1.batch-20/json", "b1-json"),
                          ("B1.batch-20/protobuf", "b1-pb"),
                          ("H1.content-20mb/json-cursor", "h1-json")):
        scenarios[name] = collect(name, harness)

    x1 = {"levels": {}, "c8_qps_ratio": None}
    qps = {"a": [], "b": []}
    for round_index in (1, 2):
        for leg in ("r%d-a1" % round_index, "r%d-a2" % round_index,
                    "r%d-b1" % round_index, "r%d-b2" % round_index):
            side = "a" if "-a" in leg else "b"
            driver = evidence / "legs" / "reg" / leg / "driver-x1.txt"
            if not driver.exists():
                continue
            for line in driver.read_text(errors="replace").splitlines():
                match = re.search(r"X1 concurrency=\s*(\d+)\s+n=(\d+)/(\d+) elapsed=([0-9.]+)ms", line)
                if not match:
                    continue
                level, done, planned, elapsed = match.groups()
                if level != "8":
                    continue
                record = {"leg": leg, "n": int(done), "planned": int(planned),
                          "elapsed_ms": float(elapsed),
                          "qps": int(done) / (float(elapsed) / 1000.0)}
                x1["levels"].setdefault(leg, record)
                qps[side].append(record["qps"])
    if qps["a"] and qps["b"]:
        x1["a_qps_median"] = median(qps["a"])
        x1["b_qps_median"] = median(qps["b"])
        x1["c8_qps_ratio"] = median(qps["b"]) / median(qps["a"])
    scenarios["X1.concurrency/c8-qps"] = x1

    sustained = {"qps": {}, "a_qps": [], "b_qps": []}
    for round_index in (1, 2):
        for leg in ("r%d-a1" % round_index, "r%d-a2" % round_index,
                    "r%d-b1" % round_index, "r%d-b2" % round_index):
            side = "a" if "-a" in leg else "b"
            summary = evidence / "legs" / "reg" / leg / "harness-c8" / "summary.json"
            if not summary.exists():
                continue
            document = json.loads(summary.read_text())
            value = document.get("timed", {}).get("throughput_qps")
            if value is None:
                continue
            sustained["qps"][leg] = value
            sustained["a_qps" if side == "a" else "b_qps"].append(value)
    if sustained["a_qps"] and sustained["b_qps"]:
        sustained["ratio"] = (median(sustained["b_qps"]) / median(sustained["a_qps"]))
    scenarios["sustained-c8/qps"] = sustained
    return scenarios


def main() -> int:
    mode = sys.argv[1]
    evidence = pathlib.Path(sys.argv[2])
    out = pathlib.Path(sys.argv[3])
    if mode == "main":
        document = {}
        for name, harness in (("json-pipeline", "f1-json"),
                              ("protobuf-pipeline", "f1-pb")):
            stats = protocol_stats(evidence, harness)
            stats["verdict"] = verdict(stats)
            document[name] = stats
        l1 = protocol_stats(evidence, "l1-json")
        l1["note"] = "secondary report only; regression gate <=1.10"
        document["L1.list-20/json-pipeline"] = l1
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
        print(json.dumps(document, indent=2, sort_keys=True))
        return 0
    if mode == "reg":
        document = regression_stats(evidence)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
        print(json.dumps(document, indent=2, sort_keys=True))
        return 0
    print("mode must be main or reg", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
