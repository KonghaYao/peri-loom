#!/usr/bin/env python3
"""R76 statistics: main protocol ratios, Mann-Whitney, leg bootstrap, durability.

Usage:
  r76_stats.py main <evidence-dir> <out.json>
  r76_stats.py durability <evidence-dir> <out.json>
  r76_stats.py selftest

The statistical functions are the same estimators R75 froze (and R76 keeps
verbatim). `selftest` checks the asymptotic Mann-Whitney against an exact
permutation enumeration on small samples and checks the bootstrap is stable
under the fixed seed.
"""
from __future__ import annotations

import itertools
import json
import math
import pathlib
import random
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


def protocol_stats(evidence: pathlib.Path, harness: str, pairs: int = PAIRS) -> dict:
    pairs_out = []
    a_legs = []
    b_legs = []
    a_all = []
    b_all = []
    for pair in range(1, pairs + 1):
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
        pairs_out.append({
            "pair": name,
            "a_samples": len(values["a"]),
            "b_samples": len(values["b"]),
            "a_p50_ms": median(values["a"]),
            "b_p50_ms": median(values["b"]),
            "ratio": median(values["b"]) / median(values["a"]),
        })
    ratios = [item["ratio"] for item in pairs_out]
    result = {
        "protocol": harness,
        "pairs": pairs_out,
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


def read_json(path: pathlib.Path) -> dict:
    return json.loads(path.read_text())


def counter(document: dict, *path: str) -> int:
    value = document
    for key in path:
        if not isinstance(value, dict):
            return 0
        value = value.get(key, 0)
    return int(value or 0)


def leg_arm(directory: pathlib.Path) -> str:
    meta = {}
    path = directory / "leg.txt"
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                meta[key.strip()] = value.strip()
    return meta.get("arm", "?")


def durability(evidence: pathlib.Path) -> dict:
    arms = {"a": [], "b": []}
    for pair in range(1, PAIRS + 1):
        for suffix in ("a1", "b1", "b2", "a2"):
            leg = "p%d-%s" % (pair, suffix)
            directory = evidence / "legs" / "main" / leg
            arm = leg_arm(directory)
            before = read_json(directory / "metrics-before.json")
            after = read_json(directory / "metrics-after.json")
            actions = (sum(after.get("actions_total", {}).values())
                       - sum(before.get("actions_total", {}).values()))
            audit_before = int((directory / "audit-count-before.txt").read_text().strip())
            audit_after = int((directory / "audit-count-after.txt").read_text().strip())
            record = {
                "leg": leg,
                "arm": arm,
                "actions": actions,
                "journal_appends": counter(after, "state_operation_cost",
                                           "operation_journal_appends_total")
                - counter(before, "state_operation_cost", "operation_journal_appends_total"),
                "journal_syncs": counter(after, "state_operation_cost",
                                         "operation_journal_syncs_total")
                - counter(before, "state_operation_cost", "operation_journal_syncs_total"),
                "journal_sync_ns": counter(after, "state_operation_cost",
                                           "operation_journal_sync_ns_total")
                - counter(before, "state_operation_cost", "operation_journal_sync_ns_total"),
                "audit_records": audit_after - audit_before,
                "audit_fsyncs": counter(after, "audit", "fsync_count")
                - counter(before, "audit", "fsync_count"),
                "audit_fsync_ns": counter(after, "audit", "fsync_ns_total")
                - counter(before, "audit", "fsync_ns_total"),
                "deferred_pending_max": (after.get("deferred_durability") or {}).get("pending_max"),
                "deferred_inline_total": (after.get("deferred_durability") or {}).get("inline_total"),
            }
            arms[arm].append(record)

    def pooled(records: list[dict]) -> dict:
        total = {key: sum(record[key] for record in records)
                 for key in ("actions", "journal_appends", "journal_syncs", "journal_sync_ns",
                             "audit_records", "audit_fsyncs", "audit_fsync_ns")}
        result = dict(total)
        result["legs"] = len(records)
        result["journal_appends_per_action"] = total["journal_appends"] / total["actions"]
        result["journal_syncs_per_action"] = total["journal_syncs"] / total["actions"]
        result["audit_records_per_action"] = total["audit_records"] / total["actions"]
        result["audit_fsync_per_action"] = total["audit_fsyncs"] / total["actions"]
        result["journal_sync_cost_ms"] = (total["journal_sync_ns"] / total["journal_syncs"] / 1e6
                                          if total["journal_syncs"] else None)
        result["audit_fsync_cost_ms"] = (total["audit_fsync_ns"] / total["audit_fsyncs"] / 1e6
                                         if total["audit_fsyncs"] else None)
        result["records_per_journal_barrier"] = (total["journal_appends"]
                                                 / total["journal_syncs"]
                                                 if total["journal_syncs"] else None)
        result["records_per_audit_barrier"] = (total["audit_records"] / total["audit_fsyncs"]
                                               if total["audit_fsyncs"] else None)
        return result

    a = pooled(arms["a"])
    b = pooled(arms["b"])
    ratio = lambda key: (b[key] / a[key]) if a[key] else None
    result = {
        "per_leg": arms,
        "pooled": {"a": a, "b": b},
        "clauses": {
            "a_journal_appends_per_action": {
                "a": a["journal_appends_per_action"], "b": b["journal_appends_per_action"],
                "ratio": ratio("journal_appends_per_action"),
                "pass": 0.90 <= ratio("journal_appends_per_action") <= 1.10,
            },
            "b_audit_records_per_action": {
                "a": a["audit_records_per_action"], "b": b["audit_records_per_action"],
                "ratio": ratio("audit_records_per_action"),
                "pass": 0.90 <= ratio("audit_records_per_action") <= 1.10,
            },
            "c_journal_syncs_per_action": {
                "a": a["journal_syncs_per_action"], "b": b["journal_syncs_per_action"],
                "ratio": ratio("journal_syncs_per_action"),
                "pass": ratio("journal_syncs_per_action") <= 1.10,
            },
            "d_audit_fsync_per_action": {
                "a": a["audit_fsync_per_action"], "b": b["audit_fsync_per_action"],
                "ratio": ratio("audit_fsync_per_action"),
                "pass": ratio("audit_fsync_per_action") <= 1.10,
            },
            "e_per_barrier_cost": {
                "journal": {"a_ms": a["journal_sync_cost_ms"], "b_ms": b["journal_sync_cost_ms"],
                            "ratio": (b["journal_sync_cost_ms"] / a["journal_sync_cost_ms"])
                            if a["journal_sync_cost_ms"] else None},
                "audit": {"a_ms": a["audit_fsync_cost_ms"], "b_ms": b["audit_fsync_cost_ms"],
                          "ratio": (b["audit_fsync_cost_ms"] / a["audit_fsync_cost_ms"])
                          if a["audit_fsync_cost_ms"] else None},
                "pass": (b["journal_sync_cost_ms"] / a["journal_sync_cost_ms"] >= 0.90
                         and b["audit_fsync_cost_ms"] / a["audit_fsync_cost_ms"] >= 0.90),
            },
            "g_records_per_barrier": {
                "journal": {"a": a["records_per_journal_barrier"],
                            "b": b["records_per_journal_barrier"],
                            "ratio": (b["records_per_journal_barrier"]
                                      / a["records_per_journal_barrier"])},
                "audit": {"a": a["records_per_audit_barrier"],
                          "b": b["records_per_audit_barrier"],
                          "ratio": (b["records_per_audit_barrier"]
                                    / a["records_per_audit_barrier"])},
            },
        },
    }
    # Criterion (g): records per barrier must not fall below 1.00 of baseline, and a
    # fall together with fewer barriers is a FAIL. Records-per-barrier going UP is
    # the safe direction (deeper coalescing), so >= 1.00 passes.
    result["clauses"]["g_records_per_barrier"]["pass"] = (
        result["clauses"]["g_records_per_barrier"]["journal"]["ratio"] >= 1.00
        and result["clauses"]["g_records_per_barrier"]["audit"]["ratio"] >= 1.00)
    return result


def exact_mann_whitney_p(a: list[float], b: list[float]) -> float:
    """Exact two-sided permutation p for tiny samples (no ties assumed)."""
    observed = abs(sum(1 for x in a for y in b if x > y)
                   - sum(1 for x in a for y in b if x < y))
    universe = a + b
    n_a = len(a)
    count = 0
    total = 0
    for positions in itertools.combinations(range(len(universe)), n_a):
        left = [universe[i] for i in positions]
        right = [universe[i] for i in range(len(universe)) if i not in positions]
        delta = abs(sum(1 for x in left for y in right if x > y)
                    - sum(1 for x in left for y in right if x < y))
        total += 1
        if delta >= observed:
            count += 1
    return count / total


def selftest() -> int:
    generator = random.Random(7)
    failures = []
    for _ in range(200):
        n = generator.randint(2, 5)
        a = [generator.uniform(0, 10) for _ in range(n)]
        b = [generator.uniform(0, 10) for _ in range(n)]
        # The asymptotic p with continuity correction differs from the exact
        # permutation p on tiny samples; require the same side of 0.05 only.
        asymptotic = mann_whitney(a, b)["p"]
        exact = exact_mann_whitney_p(a, b)
        if (asymptotic < 0.05) != (exact < 0.05):
            failures.append((a, b, asymptotic, exact))
    print(json.dumps({
        "exact_permutation_cases": 200,
        "disagreements_at_0.05": len(failures),
        "example": failures[:2],
    }, indent=2))
    # Bootstrap determinism under the fixed seed.
    legs_a = [[float(i + j) for j in range(10)] for i in range(12)]
    legs_b = [[float(i + j) * 0.7 for j in range(10)] for i in range(12)]
    first = leg_bootstrap(legs_a, legs_b)
    second = leg_bootstrap(legs_a, legs_b)
    print(json.dumps({"bootstrap_stable": first == second, "first": first}, indent=2))
    return 0 if not failures and first == second else 1


def main() -> int:
    mode = sys.argv[1]
    if mode == "selftest":
        return selftest()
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
    elif mode == "durability":
        document = durability(evidence)
    else:
        print("mode must be main, durability or selftest", file=sys.stderr)
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    print(json.dumps(document, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
