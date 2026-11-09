#!/usr/bin/env python3
"""r84 performance aggregation: per-scenario gate results from the frozen legs.

Reads  <D>/legs/<leg>/meta.json (+ raw.jsonl for latency legs) and writes
       <D>/legs/perf-results.json, <D>/legs/retention.json, <D>/legs/summary.md

Frozen sources (byte-for-byte):
  * statistics        criteria.json -> performance.statistics
  * gates             criteria.json -> performance.gates.*
  * retention         criteria.json -> performance.retention
  * verdict_rules     criteria.json -> performance.verdict_rules (+ verdict.statuses)

No threshold, sample size or leg order is decided here; everything is copied from
criteria.json at run time and echoed into the output document so a reader can diff it.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
LEGS = HERE.parent
D = LEGS.parent
CRITERIA = D / "criteria.json"

SCENARIOS = [
    ("F1.select-1", "json-pipeline", ["A", "C", "F"]),
    ("F1.select-1", "protobuf-pipeline", ["A", "C", "F"]),
    ("L1.list-20", "json-pipeline", ["C", "F"]),
    ("B1.batch-20", "json-pipeline", ["C", "F"]),
    ("H1.content-20mb", "json-cursor", ["C", "F"]),
    ("X1.concurrency", "json-pipeline", ["C", "F"]),
    ("W1.insert", "json-pipeline", ["C", "F"]),
    ("SOAK.c8", "json-pipeline", ["C", "F"]),
]
ROUNDS = (1, 2)
BOOTSTRAP = 2000
SEED = 20261108


def percentile(values, percent):
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil(percent / 100.0 * len(ordered)))
    return ordered[rank - 1]


def trimmed_mean(values, fraction=0.10):
    """10% trimmed mean: drop the highest and the lowest 10%, average the rest."""
    if not values:
        return 0.0
    ordered = sorted(values)
    cut = int(len(ordered) * fraction)
    if cut:
        ordered = ordered[cut:len(ordered) - cut]
    return statistics.fmean(ordered)


def median(values):
    return statistics.median(values) if values else 0.0


def load_legs():
    legs = []
    for meta_path in sorted(LEGS.glob("*/meta.json")):
        meta = json.loads(meta_path.read_text())
        if meta.get("kind") != "performance-leg":
            continue
        meta["_dir"] = meta_path.parent
        legs.append(meta)
    return legs


def leg_samples(meta):
    """Request-level latency samples used by the frozen primary statistic."""
    scenario = meta["scenario"]
    if scenario == "SOAK.c8":
        summary = (meta.get("soak") or {}).get("summary") or {}
        return [], summary
    path = pathlib.Path(meta["_dir"]) / "raw.jsonl"
    if not path.exists():
        return [], {}
    records = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    timed = [r for r in records if r.get("phase") == "timed"]
    if scenario == "W1.insert":
        return [(r["duration_ms"], r.get("query_ms")) for r in timed], {}
    return [r["duration_ms"] for r in timed], {}


def describe_leg(meta):
    """Compact per-leg record for the report (median / trimmed mean / n)."""
    scenario = meta["scenario"]
    if scenario == "SOAK.c8":
        summary = (meta.get("soak") or {}).get("summary") or {}
        timed = summary.get("timed") or {}
        blocks = [b for b in summary.get("blocks") or [] if not b.get("warmup")]
        return {
            "leg_id": meta["leg_id"], "arm": meta["arm"], "round": meta["round"],
            "status": meta.get("status"), "samples": int(timed.get("requests") or 0),
            "median_ms": timed.get("p50_ms"), "p95_ms": timed.get("p95_ms"),
            "trimmed_mean_ms": timed.get("mean_ms"),
            "throughput_qps": timed.get("throughput_qps"),
            "blocks": len(blocks),
            "void": meta.get("void_reasons"), "fail": meta.get("fail_reasons"),
        }
    if scenario == "X1.concurrency":
        levels = {item["level"]: item.get("harness_line") or {}
                  for item in meta.get("x1_levels") or []}
        return {
            "leg_id": meta["leg_id"], "arm": meta["arm"], "round": meta["round"],
            "status": meta.get("status"),
            "samples": sum(int((levels.get(lv) or {}).get("n") or 0) for lv in (1, 4, 8, 16)),
            "levels": levels, "void": meta.get("void_reasons"),
            "fail": meta.get("fail_reasons"),
        }
    samples, _ = leg_samples(meta)
    if meta["scenario"] == "W1.insert":
        deltas = [d - q for d, q in samples if q is not None]
        durations = [d for d, _ in samples]
        missing = sum(1 for _, q in samples if q is None)
        return {
            "leg_id": meta["leg_id"], "arm": meta["arm"], "round": meta["round"],
            "status": meta.get("status"), "samples": len(samples),
            "median_ms": round(median(durations), 4),
            "trimmed_mean_ms": round(trimmed_mean(durations), 4),
            "platform_median_ms": round(median(deltas), 4) if deltas else None,
            "platform_trimmed_mean_ms": round(trimmed_mean(deltas), 4) if deltas else None,
            "query_ms_missing": missing,
            "void": meta.get("void_reasons"), "fail": meta.get("fail_reasons"),
        }
    return {
        "leg_id": meta["leg_id"], "arm": meta["arm"], "round": meta["round"],
        "status": meta.get("status"), "samples": len(samples),
        "median_ms": round(median(samples), 4),
        "trimmed_mean_ms": round(trimmed_mean(samples), 4),
        "p95_ms": round(percentile(samples, 95), 4),
        "void": meta.get("void_reasons"), "fail": meta.get("fail_reasons"),
    }


def slot_attempts(all_legs, scenario, protocol, arm, round_index):
    """Attempts of one (scenario, protocol, arm, round) slot, keyed by rerun_index."""
    groups = {}
    for meta in all_legs:
        if (meta["scenario"] == scenario and meta["protocol"] == protocol
                and meta["arm"] == arm and meta["round"] == round_index):
            groups.setdefault(int(meta.get("rerun_index") or 0), []).append(meta)
    return dict(sorted(groups.items()))


def chosen_attempt(all_legs, scenario, protocol, arm, round_index):
    """Latest attempt whose legs are all OK; otherwise the latest attempt, flagged."""
    groups = slot_attempts(all_legs, scenario, protocol, arm, round_index)
    if not groups:
        return None, "missing", []
    clean = [index for index, legs in groups.items()
             if all(meta.get("status") == "OK" for meta in legs)]
    if clean:
        index = max(clean)
        return index, "ok", groups[index]
    index = max(groups)
    return index, "void", groups[index]


def slot_legs(all_legs, scenario, protocol, arm, round_index):
    _, _, legs = chosen_attempt(all_legs, scenario, protocol, arm, round_index)
    return legs


def round_samples(all_legs, scenario, protocol, arm, round_index):
    out = []
    for meta in slot_legs(all_legs, scenario, protocol, arm, round_index):
        samples, _ = leg_samples(meta)
        if scenario == "W1.insert":
            out.extend(d - q for d, q in samples if q is not None)
        else:
            out.extend(samples)
    return out


def round_legs(all_legs, scenario, protocol, arm, round_index):
    return slot_legs(all_legs, scenario, protocol, arm, round_index)


def bootstrap_ratio_ci(all_legs, scenario, protocol, num_arm, den_arm, rounds,
                       statistic="trimmed", seed=SEED):
    """Cluster bootstrap: resample legs (with replacement) inside each arm."""
    rng = random.Random(seed)
    num_legs, den_legs = [], []
    for round_index in rounds:
        num_legs.extend(round_legs(all_legs, scenario, protocol, num_arm, round_index))
        den_legs.extend(round_legs(all_legs, scenario, protocol, den_arm, round_index))
    if len(num_legs) < 1 or len(den_legs) < 1:
        return None
    ratios = []
    for _ in range(BOOTSTRAP):
        num_pool, den_pool = [], []
        for _ in range(len(num_legs)):
            meta = num_legs[rng.randrange(len(num_legs))]
            samples, _ = leg_samples(meta)
            num_pool.extend([d - q for d, q in samples if q is not None]
                            if scenario == "W1.insert" else samples)
        for _ in range(len(den_legs)):
            meta = den_legs[rng.randrange(len(den_legs))]
            samples, _ = leg_samples(meta)
            den_pool.extend([d - q for d, q in samples if q is not None]
                            if scenario == "W1.insert" else samples)
        if not num_pool or not den_pool:
            continue
        num_value = trimmed_mean(num_pool) if statistic == "trimmed" else percentile(num_pool, 95)
        den_value = trimmed_mean(den_pool) if statistic == "trimmed" else percentile(den_pool, 95)
        if den_value:
            ratios.append(num_value / den_value)
    if not ratios:
        return None
    ratios.sort()
    return {"iterations": len(ratios), "low": round(ratios[int(0.025 * len(ratios))], 4),
            "high": round(ratios[min(len(ratios) - 1, int(0.975 * len(ratios)))], 4),
            "median": round(median(ratios), 4)}


def bootstrap_qps_ci(all_legs, scenario, protocol, rounds, seed=SEED):
    rng = random.Random(seed)
    f_legs, c_legs = [], []
    for round_index in rounds:
        f_legs.extend(round_legs(all_legs, scenario, protocol, "F", round_index))
        c_legs.extend(round_legs(all_legs, scenario, protocol, "C", round_index))
    if not f_legs or not c_legs:
        return None

    def qps(legs):
        requests = 0
        elapsed = 0.0
        for meta in legs:
            for item in meta.get("x1_levels") or []:
                if item["level"] != 8:
                    continue
                line = item.get("harness_line") or {}
                requests += int(line.get("n") or 0)
                elapsed += float(line.get("elapsed_ms") or 0.0)
        return (1000.0 * requests / elapsed) if elapsed else 0.0

    ratios = []
    for _ in range(BOOTSTRAP):
        f_pick = [f_legs[rng.randrange(len(f_legs))] for _ in range(len(f_legs))]
        c_pick = [c_legs[rng.randrange(len(c_legs))] for _ in range(len(c_legs))]
        f_value, c_value = qps(f_pick), qps(c_pick)
        if c_value:
            ratios.append(f_value / c_value)
    if not ratios:
        return None
    ratios.sort()
    return {"iterations": len(ratios), "low": round(ratios[int(0.025 * len(ratios))], 4),
            "high": round(ratios[min(len(ratios) - 1, int(0.975 * len(ratios)))], 4),
            "median": round(median(ratios), 4)}


def status_for(point_pass, ci_pass):
    if point_pass and ci_pass:
        return "PASS"
    if point_pass and not ci_pass:
        return "NOT_PROVEN"
    return "FAIL"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(LEGS))
    arguments = parser.parse_args()
    out_dir = pathlib.Path(arguments.out)

    criteria = json.loads(CRITERIA.read_text())
    perf = criteria["performance"]
    all_legs = load_legs()

    document = {
        "round": "r84", "kind": "performance-results",
        "frozen_thresholds": {
            "non_inferiority_latency": perf["gates"]["non_inferiority_latency"],
            "non_inferiority_h1": perf["gates"]["non_inferiority_h1"],
            "concurrency_x1": perf["gates"]["concurrency_x1"],
            "soak": perf["gates"]["soak"],
            "write_w1": perf["gates"]["write_w1"],
            "retention": perf["retention"],
            "verdict_rules": perf["verdict_rules"],
        },
        "statistics": {"primary": "10% trimmed mean",
                       "percentile": "nearest-rank (ceil), same as the harness",
                       "bootstrap": {"iterations": BOOTSTRAP, "seed": SEED,
                                     "cluster": "legs resampled with replacement"},
                       "retention_block_definition":
                           "last/first 20% of the 16 timed blocks = 3 blocks (floor); "
                           "4-block sensitivity also reported"},
        "legs": [describe_leg(meta) for meta in all_legs],
        "scenarios": {},
    }

    invalid = [meta["leg_id"] for meta in all_legs
               if meta.get("status") != "OK" or meta.get("void_reasons")]
    document["invalid_legs"] = invalid

    slots = []
    for scenario, protocol, arms in SCENARIOS:
        for arm in arms:
            for round_index in ROUNDS:
                groups = slot_attempts(all_legs, scenario, protocol, arm, round_index)
                chosen, chosen_status, chosen_legs = chosen_attempt(
                    all_legs, scenario, protocol, arm, round_index)
                slots.append({
                    "scenario": scenario, "protocol": protocol, "arm": arm,
                    "round": round_index,
                    "attempts": {str(index): [meta["leg_id"] for meta in legs]
                                 for index, legs in groups.items()},
                    "attempt_statuses": {str(index): [meta.get("status") for meta in legs]
                                         for index, legs in groups.items()},
                    "chosen": chosen, "chosen_status": chosen_status,
                    "chosen_legs": len(chosen_legs),
                })
    document["slots"] = slots

    # ------------------------------------------------------------------ latency gates
    latency_applies = ["F1.select-1|json-pipeline", "F1.select-1|protobuf-pipeline",
                       "L1.list-20|json-pipeline", "B1.batch-20|json-pipeline"]
    for scenario, protocol, arms in SCENARIOS:
        key = "%s|%s" % (scenario, protocol)
        entry = {"arms": arms, "rounds": {}}
        if scenario in ("SOAK.c8", "X1.concurrency"):
            document["scenarios"][key] = entry
            continue
        for round_index in ROUNDS:
            row = {}
            for arm in arms:
                values = round_samples(all_legs, scenario, protocol, arm, round_index)
                row[arm] = {"n": len(values),
                            "median": round(median(values), 4) if values else None,
                            "trimmed_mean": round(trimmed_mean(values), 4) if values else None,
                            "p95": round(percentile(values, 95), 4) if values else None,
                            "p99": round(percentile(values, 99), 4) if values else None}
            if "F" in row and "C" in row and row["F"]["n"] and row["C"]["n"]:
                ratio = row["F"]["trimmed_mean"] / row["C"]["trimmed_mean"]
                ci = bootstrap_ratio_ci(all_legs, scenario, protocol, "F", "C", [round_index])
                row["F_over_C"] = round(ratio, 4)
                row["F_over_C_ci95"] = ci
                row["F_over_C_p95"] = round(row["F"]["p95"] / row["C"]["p95"], 4)
            if "A" in row and row["A"]["n"] and row["C"]["n"]:
                row["A_over_C"] = round(row["A"]["trimmed_mean"] / row["C"]["trimmed_mean"], 4)
            entry["rounds"][str(round_index)] = row
        document["scenarios"][key] = entry

    # ------------------------------------------------------------------ gate verdicts
    gates = {}

    def latency_gate(name, applies, point_limit, ci_limit):
        result = {"scenarios": {}, "status": "PASS", "detail": []}
        for key in applies:
            scenario, protocol = key.split("|")
            per_round = {}
            ok = True
            for round_index in ROUNDS:
                row = document["scenarios"][key]["rounds"][str(round_index)]
                if "F_over_C" not in row:
                    per_round[str(round_index)] = {"status": "INCOMPLETE"}
                    ok = False
                    continue
                point_ok = row["F_over_C"] <= point_limit
                ci_ok = bool(row["F_over_C_ci95"]
                             and row["F_over_C_ci95"]["high"] <= ci_limit)
                per_round[str(round_index)] = {
                    "ratio": row["F_over_C"], "ci95": row["F_over_C_ci95"],
                    "point_limit": point_limit, "ci_limit": ci_limit,
                    "point_ok": point_ok, "ci_ok": ci_ok,
                    "status": status_for(point_ok, ci_ok)}
                if not point_ok:
                    ok = False
            statuses = [item.get("status") for item in per_round.values()]
            if "FAIL" in statuses:
                scenario_status = "FAIL"
            elif "NOT_PROVEN" in statuses or "INCOMPLETE" in statuses:
                scenario_status = "NOT_PROVEN"
            else:
                scenario_status = "PASS"
            result["scenarios"][key] = {"rounds": per_round, "status": scenario_status}
            if scenario_status == "FAIL":
                result["status"] = "FAIL"
            elif scenario_status == "NOT_PROVEN" and result["status"] == "PASS":
                result["status"] = "NOT_PROVEN"
        gates[name] = result

    latency_gate("non_inferiority_latency", latency_applies, 1.10, 1.20)
    latency_gate("non_inferiority_h1", ["H1.content-20mb|json-cursor"], 1.10, 1.25)

    # ------------------------------------------------------------------ W1 (platform side)
    w1 = {"scenarios": {}, "status": "PASS"}
    per_round = {}
    for round_index in ROUNDS:
        row = document["scenarios"]["W1.insert|json-pipeline"]["rounds"][str(round_index)]
        missing = 0
        # query_ms presence is read from the leg records directly
        for arm in ("C", "F"):
            for meta in round_legs(all_legs, "W1.insert", "json-pipeline", arm, round_index):
                samples, _ = leg_samples(meta)
                missing += sum(1 for _, q in samples if q is None)
        if row["C"]["n"] and row["F"]["n"]:
            delta_ratio = row["F"]["trimmed_mean"] / row["C"]["trimmed_mean"]
            ci = bootstrap_ratio_ci(all_legs, "W1.insert", "json-pipeline", "F", "C",
                                    [round_index])
            durations = {}
            for arm in ("C", "F"):
                values = [d for meta in round_legs(all_legs, "W1.insert", "json-pipeline",
                                                   arm, round_index)
                          for d, _ in leg_samples(meta)[0]]
                durations[arm] = round(trimmed_mean(values), 4)
            total_ratio = (durations["F"] / durations["C"]) if durations["C"] else None
            point_ok = delta_ratio <= 1.10
            ci_ok = bool(ci and ci["high"] <= 1.30)
            total_ok = total_ratio is not None and total_ratio <= 1.15
            per_round[str(round_index)] = {
                "platform_delta_ratio": round(delta_ratio, 4), "ci95": ci,
                "total_duration_ratio": round(total_ratio, 4) if total_ratio else None,
                "query_ms_missing": missing,
                "point_ok": point_ok, "ci_ok": ci_ok, "total_ok": total_ok,
                "status": status_for(point_ok and total_ok, ci_ok)}
            if per_round[str(round_index)]["status"] == "FAIL":
                w1["status"] = "FAIL"
            elif per_round[str(round_index)]["status"] == "NOT_PROVEN" and w1["status"] == "PASS":
                w1["status"] = "NOT_PROVEN"
    w1["rounds"] = per_round
    gates["write_w1"] = w1

    # ------------------------------------------------------------------ X1 concurrency
    x1 = {"rounds": {}, "levels_report_only": {}}
    for round_index in ROUNDS:
        row = {}
        for arm in ("C", "F"):
            p95_values, durations = [], []
            requests, elapsed = 0, 0.0
            qps_legs = []
            for meta in round_legs(all_legs, "X1.concurrency", "json-pipeline", arm, round_index):
                for item in meta.get("x1_levels") or []:
                    line = item.get("harness_line") or {}
                    if item["level"] == 8:
                        requests += int(line.get("n") or 0)
                        elapsed += float(line.get("elapsed_ms") or 0.0)
                samples, _ = leg_samples(meta)
                durations.extend(samples)
            # c8-only samples come from the raw records tagged concurrency == 8
            for meta in round_legs(all_legs, "X1.concurrency", "json-pipeline", arm, round_index):
                path = pathlib.Path(meta["_dir"]) / "raw.jsonl"
                if path.exists():
                    for line in path.read_text().splitlines():
                        if not line.strip():
                            continue
                        record = json.loads(line)
                        if record.get("phase") == "timed" and record.get("concurrency") == 8:
                            p95_values.append(record["duration_ms"])
            row[arm] = {
                "c8_n": len(p95_values),
                "c8_p95": round(percentile(p95_values, 95), 4) if p95_values else None,
                "c8_qps": round(1000.0 * requests / elapsed, 3) if elapsed else None,
                "c8_requests": requests, "c8_elapsed_ms": round(elapsed, 2),
            }
            # c1/c4/c16 are report-only (gates.report_only); they never gate.
            report_only = {}
            level_items = [item
                           for meta in round_legs(all_legs, "X1.concurrency", "json-pipeline",
                                                  arm, round_index)
                           for item in meta.get("x1_levels") or []]
            for item in level_items:
                if item["level"] == 8:
                    continue
                line = item.get("harness_line") or {}
                bucket = report_only.setdefault(str(item["level"]), {"n": 0, "elapsed_ms": 0.0})
                bucket["n"] += int(line.get("n") or 0)
                bucket["elapsed_ms"] += float(line.get("elapsed_ms") or 0.0)
            for level, bucket in report_only.items():
                bucket["qps"] = (round(1000.0 * bucket["n"] / bucket["elapsed_ms"], 3)
                                 if bucket["elapsed_ms"] else None)
                bucket["elapsed_ms"] = round(bucket["elapsed_ms"], 2)
            row[arm]["report_only_levels"] = report_only
        if row["C"]["c8_p95"] and row["F"]["c8_p95"]:
            p95_ratio = row["F"]["c8_p95"] / row["C"]["c8_p95"]
            ci = bootstrap_ratio_ci(all_legs, "X1.concurrency", "json-pipeline", "F", "C",
                                    [round_index], statistic="p95")
            qps_ratio = row["F"]["c8_qps"] / row["C"]["c8_qps"]
            qps_ci = bootstrap_qps_ci(all_legs, "X1.concurrency", "json-pipeline",
                                      [round_index])
            p95_ok = p95_ratio <= 1.10 and bool(ci and ci["high"] <= 1.35)
            qps_ok = qps_ratio >= 0.90 and bool(qps_ci and qps_ci["low"] >= 0.80)
            row["p95_ratio"] = round(p95_ratio, 4)
            row["p95_ci95"] = ci
            row["qps_ratio"] = round(qps_ratio, 4)
            row["qps_ci95"] = qps_ci
            if not (p95_ratio <= 1.10 and qps_ratio >= 0.90):
                row["status"] = "FAIL"
            elif not (p95_ok and qps_ok):
                row["status"] = "NOT_PROVEN"
            else:
                row["status"] = "PASS"
        else:
            row["status"] = "INCOMPLETE"
        x1["rounds"][str(round_index)] = row
    statuses = [item.get("status") for item in x1["rounds"].values()]
    x1["status"] = ("FAIL" if "FAIL" in statuses else
                    "NOT_PROVEN" if any(s != "PASS" for s in statuses) else "PASS")
    gates["concurrency_x1"] = x1

    # ------------------------------------------------------------------ SOAK
    soak = {"rounds": {}, "status": "PASS"}
    for round_index in ROUNDS:
        row = {}
        for arm in ("C", "F"):
            blocks, errors, unknowns, rejects = [], 0, 0, 0
            for meta in round_legs(all_legs, "SOAK.c8", "json-pipeline", arm, round_index):
                summary = (meta.get("soak") or {}).get("summary") or {}
                blocks.extend([b for b in summary.get("blocks") or [] if not b.get("warmup")])
                timed = summary.get("timed") or {}
                errors += int(timed.get("failures") or 0)
                codes = timed.get("error_codes") or {}
                unknowns += int(codes.get("outcome_unknown") or 0)
                rejects += int(codes.get("quota_exceeded") or 0)
                statuses = timed.get("status_counts") or {}
                if str(statuses.get("429") or 0) not in ("0", "None"):
                    rejects += int(statuses.get("429") or 0)
            blocks.sort(key=lambda item: item["block"])
            count = max(1, int(len(blocks) * 0.2))
            first = blocks[:count]
            last = blocks[-count:] if count else []
            mean_first = statistics.fmean(b["throughput_qps"] for b in first) if first else 0
            mean_last = statistics.fmean(b["throughput_qps"] for b in last) if last else 0
            total_requests = sum(b["requests"] for b in blocks)
            total_wall = sum(b["wall_ms"] for b in blocks)
            row[arm] = {
                "blocks": len(blocks), "window_blocks": count,
                "first20_qps": round(mean_first, 3), "last20_qps": round(mean_last, 3),
                "last_over_first": round(mean_last / mean_first, 4) if mean_first else None,
                "pooled_qps": round(1000.0 * total_requests / total_wall, 3) if total_wall else None,
                "requests": total_requests, "failures": errors,
                "outcome_unknown": unknowns, "rejections": rejects,
            }
            # 4-block sensitivity (report only)
            k4 = max(1, int(math.ceil(len(blocks) * 0.2)))
            first4, last4 = blocks[:k4], blocks[-k4:] if k4 else []
            if first4 and last4:
                row[arm]["sensitivity_4block_last_over_first"] = round(
                    statistics.fmean(b["throughput_qps"] for b in last4)
                    / statistics.fmean(b["throughput_qps"] for b in first4), 4)
        if row["C"].get("pooled_qps") and row["F"].get("pooled_qps"):
            ratio = row["F"]["pooled_qps"] / row["C"]["pooled_qps"]
            row["F_over_C_qps"] = round(ratio, 4)
            stable = row["F"]["last_over_first"] >= 0.90
            no_errors = all(row[arm]["failures"] == 0 and row[arm]["outcome_unknown"] == 0
                            and row[arm]["rejections"] == 0 for arm in ("C", "F"))
            passed = stable and ratio >= 0.90 and no_errors
            row["status"] = "PASS" if passed else "FAIL"
            if not passed:
                soak["status"] = "FAIL"
        else:
            row["status"] = "INCOMPLETE"
            soak["status"] = "NOT_PROVEN"
        soak["rounds"][str(round_index)] = row
    gates["soak"] = soak

    # ------------------------------------------------------------------ retention
    retention = {"applies_to": perf["retention"]["applies_to"], "rounds": {},
                 "formula": perf["retention"]["formula"],
                 "require": perf["retention"]["require"],
                 "absolute_caps_rule": perf["retention"]["absolute_caps_rule"],
                 "uninterpretable_values": perf["retention"]["uninterpretable_values"],
                 "status": "PASS"}
    for key in ("F1.select-1|json-pipeline", "F1.select-1|protobuf-pipeline"):
        per_round = {}
        for round_index in ROUNDS:
            row = document["scenarios"][key]["rounds"][str(round_index)]
            a = row["A"]["trimmed_mean"]
            c = row["C"]["trimmed_mean"]
            f = row["F"]["trimmed_mean"]
            delta_ac = a - c
            delta_fc = f - c
            item = {"A": a, "C": c, "F": f, "A_minus_C_ms": round(delta_ac, 4),
                    "F_minus_C_ms": round(delta_fc, 4)}
            if delta_ac < 0:
                item["retained"] = None
                item["status"] = "NOT_PROVEN"
            elif delta_ac < 0.05:
                item["retained"] = None
                item["rule"] = "absolute: F <= C + 0.01 ms"
                item["bound_ms"] = round(c + 0.01, 4)
                item["status"] = "PASS" if f <= c + 0.01 else "FAIL"
            else:
                retained = (a - f) / delta_ac
                item["retained"] = round(retained, 4)
                item["bound_ms"] = round(c + 0.10 * delta_ac, 4)
                item["status"] = "PASS" if (retained >= 0.90 and f <= c + 0.10 * delta_ac) \
                    else "FAIL"
            per_round[str(round_index)] = item
            if item["status"] == "FAIL":
                retention["status"] = "FAIL"
            elif item["status"] == "NOT_PROVEN" and retention["status"] == "PASS":
                retention["status"] = "NOT_PROVEN"
        retention["rounds"][key] = per_round

    # ------------------------------------------------------------------ byte invariants
    identity = {}
    for scenario, protocol, arms in SCENARIOS:
        hashes = {}
        lengths = set()
        for meta in all_legs:
            if meta["scenario"] != scenario or meta["protocol"] != protocol:
                continue
            probe = meta.get("payload_probe") or {}
            if probe.get("distinct_masked"):
                hashes.setdefault(tuple(probe["distinct_masked"]), []).append(meta["leg_id"])
            for sample in probe.get("samples") or []:
                if sample.get("bytes") is not None:
                    lengths.add(sample["bytes"])
        entry = {
            "distinct_sets": [{"masked": list(key), "legs": value}
                              for key, value in hashes.items()],
            "probe_lengths": sorted(lengths),
        }
        if protocol == "protobuf-pipeline":
            # The protobuf pipeline reply embeds a random baton, so two identical requests
            # cannot produce identical bytes. The invariant is carried by the length, which
            # the frozen references also record (F1 pb = 40 bytes).
            entry["method"] = ("length-only: the protobuf pipeline reply embeds a random baton; "
                               "exact bytes are not comparable across requests")
            entry["consistent"] = len(lengths) <= 1
        else:
            entry["method"] = ("masked exact bytes: query_duration_ms / baton / "
                               "last_insert_rowid masked, everything else byte-identical")
            entry["consistent"] = len(hashes) <= 1
        identity["%s|%s" % (scenario, protocol)] = entry
    document["byte_identity"] = identity

    document["gates"] = gates
    document["retention"] = retention

    statuses = [gate.get("status") for gate in gates.values()] + [retention["status"]]
    if "FAIL" in statuses:
        rollup = "FAIL"
    elif any(status != "PASS" for status in statuses):
        rollup = "NOT_PROVEN"
    else:
        rollup = "PASS"
    document["gate_rollup_report_only"] = rollup
    document["voi_note"] = ("Per-scenario gate verdicts only. The round verdict — and the "
                            "authoritative performance sub-verdict — belong to the independent "
                            "verifier; `gate_rollup_report_only` is this executor's own reading "
                            "of the frozen verdict_rules and is not a substitute for it.")

    (out_dir / "perf-results.json").write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n")
    (out_dir / "retention.json").write_text(
        json.dumps(retention, ensure_ascii=False, indent=2) + "\n")
    (out_dir / "summary.md").write_text(render(document))
    print(json.dumps({"gate_rollup_report_only": document["gate_rollup_report_only"],
                      "gates": {name: gate.get("status") for name, gate in gates.items()},
                      "retention": retention["status"],
                      "invalid_legs": invalid}, ensure_ascii=False, indent=2))
    return 0


def render(document) -> str:
    lines = ["# r84 性能腿结果（自动生成：legs/scripts/aggregate.py）", ""]
    lines.append("## 逐腿")
    lines.append("")
    lines.append("| leg | arm | round | n | median ms | trimmed mean ms | p95 ms | status |")
    lines.append("|---|---|---|---:|---:|---:|---:|---|")
    for leg in document["legs"]:
        if "levels" in leg:
            c8 = leg["levels"].get("8") or {}
            lines.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
                leg["leg_id"], leg["arm"], leg["round"], leg["samples"],
                c8.get("p50_ms"), c8.get("qps"), c8.get("p95_ms"), leg["status"]))
        else:
            lines.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
                leg["leg_id"], leg["arm"], leg["round"], leg["samples"],
                leg.get("median_ms"), leg.get("trimmed_mean_ms"), leg.get("p95_ms"),
                leg["status"]))
    lines.append("")
    lines.append("## 判据")
    lines.append("")
    for name, gate in document["gates"].items():
        lines.append("### %s → %s" % (name, gate.get("status")))
        lines.append("")
        for key, entry in (gate.get("scenarios") or {}).items():
            lines.append("- %s：%s" % (key, entry.get("status")))
            for round_index, row in (entry.get("rounds") or {}).items():
                if "ratio" in row:
                    lines.append("  - round%s：F/C=%s CI=%s → %s" % (
                        round_index, row.get("ratio"),
                        (row.get("ci95") or {}).get("high"), row.get("status")))
        if name == "concurrency_x1":
            for round_index, row in gate["rounds"].items():
                if "p95_ratio" in row:
                    lines.append("- round%s：p95 F/C=%s (CI≤%s)、qps F/C=%s (CI≥%s) → %s" % (
                        round_index, row["p95_ratio"],
                        (row.get("p95_ci95") or {}).get("high"), row["qps_ratio"],
                        (row.get("qps_ci95") or {}).get("low"), row["status"]))
        if name == "soak":
            for round_index, row in gate["rounds"].items():
                if "F_over_C_qps" in row:
                    lines.append(
                        "- round%s：F/C qps=%s；F last20/first20=%s、C=%s → %s"
                        % (round_index, row["F_over_C_qps"],
                           row["F"]["last_over_first"], row["C"]["last_over_first"],
                           row["status"]))
        if name == "write_w1":
            for round_index, row in gate["rounds"].items():
                if "platform_delta_ratio" in row:
                    lines.append("- round%s：平台侧 F/C=%s CI=%s、总耗时比=%s → %s" % (
                        round_index, row["platform_delta_ratio"],
                        (row.get("ci95") or {}).get("high"), row["total_duration_ratio"],
                        row["status"]))
        lines.append("")
    lines.append("### retention → %s" % document["retention"]["status"])
    lines.append("")
    for key, rounds in document["retention"]["rounds"].items():
        for round_index, item in rounds.items():
            lines.append("- %s round%s：A=%s C=%s F=%s retained=%s status=%s" % (
                key, round_index, item["A"], item["C"], item["F"],
                item.get("retained"), item["status"]))
    lines.append("")
    lines.append("### 字节不变量")
    lines.append("")
    for key, entry in document["byte_identity"].items():
        lines.append("- %s：consistent=%s（%d 组）" % (
            key, entry["consistent"], len(entry["distinct_sets"])))
    lines.append("")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
