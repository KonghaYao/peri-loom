#!/usr/bin/env python3
"""R77: compute the frozen primary/control estimators from the finished campaign.

Usage: analyze_r77.py <evidence-dir> [--out analysis.json] [--require-complete]

Refuses to run unless all 120 canonical legs are present and valid unless
--allow-incomplete is given (the flag exists for diagnostics only; the frozen
decision requires the full campaign).

Frozen formulas (criteria.json, do not edit):
  R  = exp( mean_j [ mean_{leg in B}  ln t_{leg,j} - mean_{leg in A} ln t_{leg,j} ] )
  R0 = exp( mean_j [ mean_{leg in B0} ln t_{leg,j} - mean_{leg in A} ln t_{leg,j} ] )
Sample universe: phase=timed, concurrency==0, sample_index 1..20, t=duration_ms.
"""
from __future__ import annotations

import json
import math
import pathlib
import random
import statistics
import sys

BOOTSTRAP_ITERATIONS = 10000
BOOTSTRAP_SEED = 20261106
ARMS = ("a", "b", "b0")


def load_json(path: pathlib.Path):
    return json.loads(path.read_text())


def phi(value: float) -> float:
    return 0.5 * (1.0 + math.erf(value / math.sqrt(2.0)))


def mann_whitney(xs: list[float], ys: list[float]) -> dict:
    """Two-sided Mann-Whitney U, normal approximation with tie and continuity correction."""
    combined = sorted([(v, 0) for v in xs] + [(v, 1) for v in ys])
    n1, n2 = len(xs), len(ys)
    ranks = [0.0] * len(combined)
    index = 0
    tie_term = 0.0
    while index < len(combined):
        end = index
        while end + 1 < len(combined) and combined[end + 1][0] == combined[index][0]:
            end += 1
        average = (index + end) / 2.0 + 1.0
        for position in range(index, end + 1):
            ranks[position] = average
        tie_size = end - index + 1
        tie_term += tie_size ** 3 - tie_size
        index = end + 1
    rank_sum = sum(rank for rank, (_, group) in zip(ranks, combined) if group == 0)
    u1 = rank_sum - n1 * (n1 + 1) / 2.0
    u2 = n1 * n2 - u1
    u = min(u1, u2)
    mean = n1 * n2 / 2.0
    total = n1 + n2
    variance = n1 * n2 / 12.0 * ((total + 1) - tie_term / (total * (total - 1)))
    if variance <= 0:
        return {"u": u, "z": 0.0, "p": 1.0}
    z = (u - mean + 0.5) / math.sqrt(variance)
    p = 2.0 * (1.0 - phi(abs(z)))
    return {"u": u, "u1": u1, "u2": u2, "z": z, "p": p,
            "n1": n1, "n2": n2, "ties_correction": tie_term}


def leg_series(legdir: pathlib.Path) -> dict:
    raw = legdir / "harness-w1-json" / "raw.jsonl"
    rows = [json.loads(line) for line in raw.read_text().splitlines() if line.strip()]
    timed = [r for r in rows
             if r.get("phase") == "timed" and (r.get("concurrency") or 0) == 0]
    by_index = {}
    for row in timed:
        by_index[int(row["sample_index"])] = row
    if sorted(by_index) != list(range(1, 21)):
        raise SystemExit("leg %s has sample indices %s" % (legdir, sorted(by_index)))
    return {
        "dir": str(legdir),
        "durations": [float(by_index[j]["duration_ms"]) for j in range(1, 21)],
        "query_ms": [float(by_index[j]["query_ms"] or 0.0) for j in range(1, 21)],
        "response_bytes": sorted({int(by_index[j]["response_bytes"]) for j in range(1, 21)}),
    }


def collect(evidence: pathlib.Path) -> tuple[list[dict], list[dict], list[dict]]:
    order = load_json(evidence / "r77-block-order.json")
    legs, voids, retries = [], [], []
    for block in order:
        block_dir = evidence / "legs" / block["block"]
        for spec in block["legs"]:
            leg_id, arm = spec["leg"], spec["arm"]
            original = block_dir / leg_id
            retry = block_dir / ("leg-retry-" + leg_id)
            chosen = None
            if retry.is_dir() and (load_json(retry / "leg-validity.json").get("valid") is True):
                chosen = retry
                retries.append({"leg": leg_id, "dir": str(retry)})
            elif original.is_dir() and (load_json(original / "leg-validity.json").get("valid") is True):
                chosen = original
            if chosen is None:
                raise SystemExit("missing valid leg %s/%s" % (block["block"], leg_id))
            validity = load_json(chosen / "leg-validity.json")
            legs.append({
                "block": block["block"],
                "leg": leg_id,
                "arm": arm,
                "order": spec["order"],
                **leg_series(chosen),
                "validity_notes": validity.get("notes", {}),
            })
            void_dir = block_dir / ("leg-void-" + leg_id)
            if void_dir.is_dir() and (void_dir / "leg-validity.json").exists():
                voids.append({"leg": leg_id,
                              "violations": load_json(void_dir / "leg-validity.json").get("violations", [])})
    return legs, voids, retries


def ratios(legs: list[dict]) -> dict:
    by_arm = {arm: [leg for leg in legs if leg["arm"] == arm] for arm in ARMS}
    logs = {arm: [[math.log(t) for t in leg["durations"]] for leg in by_arm[arm]]
            for arm in ARMS}
    means = {arm: [statistics.fmean(series[j] for series in logs[arm]) for j in range(20)]
             for arm in ARMS}
    r = math.exp(statistics.fmean(means["b"][j] - means["a"][j] for j in range(20)))
    r0 = math.exp(statistics.fmean(means["b0"][j] - means["a"][j] for j in range(20)))
    return {"r": r, "r0": r0, "log_means": means, "by_arm": by_arm}


def bootstrap(legs: list[dict], arm_other: str, iterations: int, seed: int) -> dict:
    rng = random.Random(seed)
    by_arm = {arm: [leg["durations"] for leg in legs if leg["arm"] == arm] for arm in ARMS}
    logs = {arm: [[math.log(t) for t in series] for series in by_arm[arm]] for arm in ARMS}
    values = []
    for _ in range(iterations):
        sample = {}
        for arm in ("a", arm_other):
            draw = [rng.choice(logs[arm]) for _ in range(len(logs[arm]))]
            sample[arm] = [statistics.fmean(series[j] for series in draw) for j in range(20)]
        values.append(math.exp(statistics.fmean(
            sample[arm_other][j] - sample["a"][j] for j in range(20))))
    values.sort()
    return {
        "iterations": iterations,
        "seed": seed,
        "resampling": "legs within arm, with replacement, independent across arms",
        "lower_2.5": values[int(0.025 * iterations)],
        "upper_97.5": values[int(0.975 * iterations) - 1],
        "median": values[iterations // 2],
    }


def block_estimates(legs: list[dict], arm_other: str) -> list[dict]:
    results = []
    blocks = sorted({leg["block"] for leg in legs})
    for block in blocks:
        subset = [leg for leg in legs if leg["block"] == block]
        a = [leg["durations"] for leg in subset if leg["arm"] == "a"]
        other = [leg["durations"] for leg in subset if leg["arm"] == arm_other]
        if len(a) != 2 or len(other) != 2:
            raise SystemExit("block %s does not have 2 legs per arm" % block)
        logs_a = [[math.log(t) for t in series] for series in a]
        logs_o = [[math.log(t) for t in series] for series in other]
        value = math.exp(statistics.fmean(
            statistics.fmean(series[j] for series in logs_o)
            - statistics.fmean(series[j] for series in logs_a)
            for j in range(20)))
        results.append({"block": block, "ratio": value})
    geometric = math.exp(statistics.fmean(math.log(item["ratio"]) for item in results))
    return {"blocks": results, "geometric_mean": geometric}


def main() -> int:
    arguments = [a for a in sys.argv[1:]]
    allow_incomplete = "--allow-incomplete" in arguments
    arguments = [a for a in arguments if not a.startswith("--")]
    if len(arguments) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    evidence = pathlib.Path(arguments[0])
    legs, voids, retries = collect(evidence)
    counts = {arm: sum(1 for leg in legs if leg["arm"] == arm) for arm in ARMS}
    if not allow_incomplete and counts != {"a": 40, "b": 40, "b0": 40}:
        raise SystemExit("campaign incomplete: %s (refusing to compute R)" % counts)

    result = ratios(legs)
    a = result["by_arm"]["a"]
    b = result["by_arm"]["b"]
    b0 = result["by_arm"]["b0"]

    profile = []
    for j in range(20):
        entry = {"sample_index": j + 1}
        for arm in ARMS:
            values = [leg["durations"][j] for leg in result["by_arm"][arm]]
            entry[arm] = {"mean": statistics.fmean(values),
                          "median": statistics.median(values)}
        entry["ratio_b"] = entry["b"]["mean"] / entry["a"]["mean"]
        entry["ratio_b0"] = entry["b0"]["mean"] / entry["a"]["mean"]
        profile.append(entry)

    def leg_stats(legs_arm):
        medians = [statistics.median(leg["durations"]) for leg in legs_arm]
        means = [statistics.fmean(leg["durations"]) for leg in legs_arm]
        return {"n": len(legs_arm),
                "leg_median": {"median": statistics.median(medians),
                               "mean": statistics.fmean(medians),
                               "sd": statistics.stdev(medians),
                               "min": min(medians), "max": max(medians)},
                "leg_mean": {"median": statistics.median(means),
                             "mean": statistics.fmean(means),
                             "sd": statistics.stdev(means),
                             "min": min(means), "max": max(means)}}

    def query_decomposition(legs_arm):
        leg_medians = [statistics.median(leg["query_ms"]) for leg in legs_arm]
        leg_residual = [statistics.median(
            leg["durations"][j] - leg["query_ms"][j] for j in range(20))
            for leg in legs_arm]
        return {"query_ms_leg_median_of_medians": statistics.median(leg_medians),
                "duration_minus_query_ms_leg_median_of_medians": statistics.median(leg_residual)}

    mw = mann_whitney([v for leg in a for v in leg["durations"]],
                      [v for leg in b for v in leg["durations"]])
    mw0 = mann_whitney([v for leg in a for v in leg["durations"]],
                       [v for leg in b0 for v in leg["durations"]])

    document = {
        "input": str(evidence),
        "legs": {"a": len(a), "b": len(b), "b0": len(b0)},
        "samples_per_arm": {"a": 20 * len(a), "b": 20 * len(b), "b0": 20 * len(b0)},
        "void_legs": voids,
        "retry_legs": retries,
        "response_bytes": {
            arm: sorted({value for leg in result["by_arm"][arm] for value in leg["response_bytes"]})
            for arm in ARMS},
        "R": result["r"],
        "R0": result["r0"],
        "R_bootstrap": bootstrap(legs, "b", BOOTSTRAP_ITERATIONS, BOOTSTRAP_SEED),
        "R0_bootstrap": bootstrap(legs, "b0", BOOTSTRAP_ITERATIONS, BOOTSTRAP_SEED),
        "mann_whitney_b_vs_a": mw,
        "mann_whitney_b0_vs_a": mw0,
        "per_sample_index_profile": profile,
        "leg_level": {arm: leg_stats(result["by_arm"][arm]) for arm in ARMS},
        "query_decomposition": {arm: query_decomposition(result["by_arm"][arm]) for arm in ARMS},
        "block_paired_b": block_estimates(legs, "b"),
        "block_paired_b0": block_estimates(legs, "b0"),
        "log_mean_per_index": {
            arm: {str(j + 1): result["log_means"][arm][j] for j in range(20)}
            for arm in ARMS},
        "leg_table": [
            {"block": leg["block"], "leg": leg["leg"], "arm": leg["arm"],
             "dir": leg["dir"],
             "median_ms": statistics.median(leg["durations"]),
             "mean_ms": statistics.fmean(leg["durations"]),
             "query_median_ms": statistics.median(leg["query_ms"]),
             "response_bytes": leg["response_bytes"]}
            for leg in legs],
    }
    out = evidence / "analysis.json"
    out.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    print(json.dumps({
        "R": document["R"], "R0": document["R0"],
        "R_ci": [document["R_bootstrap"]["lower_2.5"], document["R_bootstrap"]["upper_97.5"]],
        "R0_ci": [document["R0_bootstrap"]["lower_2.5"], document["R0_bootstrap"]["upper_97.5"]],
        "mw_p_b": mw["p"], "mw_p_b0": mw0["p"],
        "legs": document["legs"],
        "written_to": str(out),
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
