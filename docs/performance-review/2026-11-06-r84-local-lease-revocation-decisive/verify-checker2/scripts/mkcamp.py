#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Independent 84-leg campaign builder for the r84 checker re-verification.

Written from the checker's *requirements* (leg layout / LEDGER / perf-results / Gate 0-X1),
with numbers of our own choosing.  Never imports the checker.

Usage:
  python3 -B mkcamp.py <out_dir> <variant>

Variants (each changes exactly one variable against ``clean``):
  clean                 control: every gate must PASS
  f1ci-json             F1 json r1: tm10 ratio 1.05 but bootstrap CI upper >> 1.20
  f1ci-pb               same for F1 protobuf
  f1ci-l1               same for L1
  f1tm10                F1 json r1: tm10 ratio 1.30 with a tight CI (other single-sided case)
  w1total               W1 both rounds: platform ratio 1.05, total ratio 2.00
  b1tail                B1 r1: one 4.0 ms+ tail per leg so b1_tail_absolute_ms drives tail_rate
  zero-slow             no slow request anywhere (N-7 0/0)
  arm-swap              L1 r1: one C leg re-labelled arm A (N-3 injection)
  legtxt-arm            one L1 leg: leg.txt arm C, meta.json arm F (N-4 injection)
  gate0-repeat          Gate 0-X1 run1 tp differs by >10% from run2 (N-6)
  gate0-stall           Gate 0-X1 run1 slow_rate 0.36 (N-6)
  gate0-gap             Gate 0-X1 run1 block_gap_seconds 6.0 (N-6)
  gate0-empty           Gate 0-X1 run dirs present but summary.json removed (N-6)
"""
import hashlib
import json
import os
import shutil
import sys

FREEZE = 1794180751            # 2026-11-08T23:32:31Z, freeze.json frozen_at_utc
TS0 = 1794183000               # 2026-11-09T00:10:00Z, after the freeze
MTIME = float(FREEZE + 60)

# (scenario id, protocol, arms, legs/arm/round, timed samples per leg, kind)
SPEC = [
    ("F1.select-1", "json-pipeline", ["A", "C", "F"], 2, 125, "lat"),
    ("F1.select-1", "protobuf-pipeline", ["A", "C", "F"], 2, 125, "lat"),
    ("L1.list-20", "json-pipeline", ["C", "F"], 2, 125, "lat"),
    ("B1.batch-20", "json-pipeline", ["C", "F"], 4, 60, "lat"),
    ("H1.content-20mb", "json-cursor", ["C", "F"], 2, 20, "lat"),
    ("X1L.ladder", "json-pipeline", ["C", "F"], 1, 200, "x1l"),
    ("W1.insert", "json-pipeline", ["C", "F"], 2, 20, "w1"),
    ("X1S.c8-sustained", "json-pipeline", ["C", "F"], 4, 4000, "x1s"),
]

# control values (ms).  A is only used by retention.
MS = {"A": 20.0, "C": 10.0, "F": 10.5}
W1_TOTAL = {"C": 15.0, "F": 15.75}
W1_QUERY = {"C": 10.0, "F": 10.5}
BYTES = {
    "F1.select-1|json-pipeline": 312,
    "F1.select-1|protobuf-pipeline": 40,
    "L1.list-20|json-pipeline": 15627,
    "B1.batch-20|json-pipeline": 4968,
    "H1.content-20mb|json-cursor": 20608525,
    "W1.insert|json-pipeline": 256,
    "X1L.ladder|json-pipeline": 312,
    "X1S.c8-sustained|json-pipeline": 312,
}
STAMPS = {"criteria_sha256":
          "424aded18d4dfd82ba57b142d17525c6dc776e6092871276f4c35356d60e75df",
          "criteria_commit": "0123456789abcdef0123456789abcdef01234567",
          "freeze_tree": "fedcba9876543210fedcba9876543210fedcba98",
          "protocol_sha256": "89abcdef0123456789abcdef0123456789abcdef0123456789abcdef01234567",
          "freeze_tag_object": "absent"}
STAMPS["criteria_commit"] = os.environ.get("R84_CRITERIA_COMMIT", STAMPS["criteria_commit"])
STAMPS["freeze_tag_object"] = os.environ.get("R84_FREEZE_TAG", STAMPS["freeze_tag_object"])


def jwrite(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def lwrite(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def iso(epoch):
    import datetime
    return datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def tm10(vals):
    v = sorted(vals)
    k = len(v) * 10 // 100
    return sum(v[k:len(v) - k]) / float(len(v) - 2 * k)


def pctl(vals, q):
    v = sorted(vals)
    pos = (len(v) - 1) * q
    lo = int(pos // 1)
    frac = pos - lo
    hi = min(lo + 1, len(v) - 1)
    return v[lo] * (1 - frac) + v[hi] * frac


def lat_values(variant, scenario, protocol, arm, rnd, li):
    """Timed duration_ms values for one latency/w1 leg."""
    key = "%s|%s" % (scenario, protocol)
    n = 125 if key.startswith(("F1", "L1")) else (60 if key.startswith("B1") else 20)
    base = MS[arm]
    if key.startswith("B1"):
        # B1 lives below the 4.0 ms tail pin (real B1 p50 ~2.3 ms), otherwise every sample
        # would count as a tail and the band would be untestable.
        base = {"C": 2.0, "F": 2.1}[arm]
    vals = [base] * n

    def targeted(name):
        return variant == name and rnd == 1

    # B-1 class: point estimate compliant, upper bootstrap tail wide.  40 of 125 samples sit
    # above the 10% trim boundary of the pooled 500, so the point tm10 ignores them completely
    # while a resample that draws this leg twice keeps 30 of them inside the trimmed window.
    if targeted("f1ci-json") and key == "F1.select-1|json-pipeline" and arm == "F" and li == 1:
        vals = [80.5] * 20 + [base] * (n - 20)
    if targeted("f1ci-pb") and key == "F1.select-1|protobuf-pipeline" and arm == "F" and li == 1:
        vals = [80.5] * 20 + [base] * (n - 20)
    if targeted("f1ci-l1") and key == "L1.list-20|json-pipeline" and arm == "F" and li == 1:
        vals = [80.5] * 20 + [base] * (n - 20)

    # other single-sided case: point estimate over the ceiling, CI tight
    # CI boundary: 15 of the 20 tail samples survive a doubled resample, so the 97.5th
    # percentile of the leg bootstrap is (185*10.5 + 15*H)/200/10.0; H=30.5 -> exactly 1.20,
    # H=30.6 -> just above.
    if variant in ("f1ci-eq", "f1ci-eps") and key == "F1.select-1|json-pipeline" \
            and rnd == 1 and arm == "F" and li == 1:
        h = 30.5 if variant == "f1ci-eq" else 30.6
        vals = [h] * 20 + [base] * (n - 20)

    if targeted("f1tm10") and key == "F1.select-1|json-pipeline" and arm == "F":
        vals = [base * 1.15 / 1.05] * n

    # W1 total ratio 2.00 with a compliant platform ratio (query_ms absorbed into duration_ms)
    if variant == "w1total" and key == "W1.insert|json-pipeline" and arm == "F":
        vals = [W1_TOTAL["F"] + (W1_TOTAL["F"] - W1_QUERY["F"])] * n

    # one absolute-latency tail per B1 leg (crosses 4.0 ms but not 4x p50)
    if variant == "b1tail" and key == "B1.batch-20|json-pipeline" and rnd == 1:
        vals[0] = 6.0
    # N-5: F arm r1 carries a 20/240 tail above 4.0 ms, C carries none -> +8.33pp, Fisher p<0.05
    if variant == "b1tailf" and key == "B1.batch-20|json-pipeline" and rnd == 1 and arm == "F":
        # 5 tails in every F leg: the pooled 20/240 (8.33pp) stays inside the 24-sample trim,
        # so tm10 and its bootstrap CI do not move and only the B1-F4 band can decide.
        vals[:5] = [6.0] * 5
    return vals


def build(out, variant):
    if os.path.isdir(out):
        shutil.rmtree(out)
    legs_dir = os.path.join(out, "legs")
    os.makedirs(legs_dir)

    ledger = []
    tick = 0
    declared = {}
    x1s_pool = {}

    for scenario, protocol, arms, lpr, n_timed, kind in SPEC:
        if os.environ.get("R84_NO_A"):
            # isolation for the G6.10/G6.11 logic: the frozen rule_8 regex admits arm=[CF]
            # only, so a campaign with an A arm can never satisfy it (see the report).
            arms = [a for a in arms if a != "A"]
        key = "%s|%s" % (scenario, protocol)
        for rnd in (1, 2):
            for arm in arms:
                for li in range(1, lpr + 1):
                    idx = arms.index(arm) * lpr + li
                    lid = "%s-%s-r%d-%02d-%s" % (scenario.split(".")[0].lower(),
                                                 protocol.split("-")[0], rnd, idx, arm.lower())
                    p = os.path.join(legs_dir, lid)
                    os.makedirs(p)
                    tick += 1
                    start = TS0 + tick * 10
                    end = start + 1

                    raw = []
                    if kind == "lat":
                        for v in lat_values(variant, scenario, protocol, arm, rnd, li):
                            raw.append({"phase": "timed", "duration_ms": v, "status": 200,
                                        "response_bytes": BYTES[key]})
                    elif kind == "w1":
                        # duration_ms = platform + query_ms.  The platform clause reads
                        # duration-query, the total clause reads duration alone, so the
                        # w1total variant keeps the platform ratio at 1.05 and lifts only
                        # the total ratio (30.0/15.0 = 2.0) by raising query_ms.
                        dur, q = W1_TOTAL[arm], W1_QUERY[arm]
                        if variant == "w1total" and arm == "F":
                            dur, q = 30.0, 24.75
                        if variant == "w1eq" and arm == "F":
                            dur, q = 17.25, 12.0      # total 17.25/15.0 == 1.15 exactly
                        if variant == "w1eps" and arm == "F":
                            dur, q = 17.26, 12.01     # total 1.15067 > 1.15
                        if variant == "w1plat" and arm == "F":
                            dur, q = 15.75, 9.0       # platform (15.75-9.0)/5.0 = 1.35 > 1.10
                            # total stays 1.05
                        for _i in range(n_timed):
                            raw.append({"phase": "timed", "duration_ms": dur, "query_ms": q,
                                        "status": 200, "response_bytes": BYTES[key]})
                    elif kind == "x1l":
                        for lvl in (1, 4, 8, 16):
                            for _i in range(50):
                                raw.append({"level": lvl, "phase": "timed", "concurrency": lvl,
                                            "duration_ms": MS[arm], "status": 200,
                                            "response_bytes": BYTES[key]})
                        for lvl in (1, 4, 8, 16):
                            raw.append({"level": lvl, "record_type": "concurrency_metrics",
                                        "concurrency": lvl, "status": 200})
                    else:                                    # x1s
                        dur = 1000000 if arm == "C" else 1050000
                        for b in range(20):
                            for w in range(8):
                                for k in range(25):
                                    d = int(dur * 1.01) if b == 19 else dur
                                    if variant != "zero-slow" and b == 11 and w == 3 and k == 7:
                                        d = int(dur * 5)
                                    raw.append({"block": b, "offset": w * 25 + k, "worker": w,
                                                "duration_ns": d, "status": 200})
                        blocks = [{"block": b, "requests": 200,
                                   "wall_ms": 1000.0 if arm == "C" else 952.3809523809523,
                                   "throughput_qps": 200.0 if arm == "C" else 210.0,
                                   "warmup": b < 4} for b in range(20)]
                        jwrite(os.path.join(p, "soak", "summary.json"),
                               {"label": lid, "blocks": blocks, "timed_blocks": 16,
                                "warmup_blocks": 4, "concurrency": 8})
                        x1s_pool.setdefault(rnd, {}).setdefault(arm, []).append(
                            {"raw": raw, "blocks": blocks})

                    lwrite(os.path.join(p, "raw.jsonl"), raw)
                    jwrite(os.path.join(p, "metrics.json"),
                           {"after": {"platform": {"session_seats": 0, "active_permits": 0,
                                                   "unknown_held_permits": 0}}})
                    tm = W1_TOTAL[arm] if kind == "w1" else (1.0 if kind == "x1s" else MS[arm])
                    jwrite(os.path.join(p, "summary.json"),
                           {"label": lid, "scenario": scenario, "arm": arm, "round": rnd,
                            "tm10": tm, "n_timed": n_timed})
                    meta_arm, meta_idx = arm, li
                    if variant == "arm-swap" and key == "L1.list-20|json-pipeline" \
                            and rnd == 1 and arm == "C" and li == 1:
                        # silent swap: BOTH files say arm A and the indices stay contiguous,
                        # so only the per-cell leg count can see it (N-3).
                        meta_arm, meta_idx = "A", 1
                    elif variant == "arm-swap" and key == "L1.list-20|json-pipeline" \
                            and rnd == 1 and arm == "C" and li == 2:
                        meta_idx = 1
                    meta = {"scenario": scenario, "protocol": protocol, "arm": meta_arm,
                            "round": rnd,
                            "leg_index": meta_idx,
                            "audit_chain": {"head_equals_tail": True, "sequence_gap_count": 0,
                                            "previous_mismatch_count": 0},
                            "launcher_stop": {"outcome": "clean",
                                              "reason": "terminal_proof_written",
                                              "unresolved_operations": False},
                            "observer_check": {
                                "observed_switches": {"platform": {"PERI_DIAG_SLOW": "0",
                                                                   "PERI_NATIVE_GATE_TRACE": "0",
                                                                   "PERI_DURABILITY_OBSERVER": "0"}},
                                "launcher_sql_open_observer": False}}
                    meta.update(STAMPS)
                    if kind == "x1l":
                        meta["x1_levels"] = [{"level": lv,
                                              "harness_line": {"elapsed_ms": 90.0,
                                                               "qps": 1111.111}}
                                             for lv in (1, 4, 8, 16)]
                    jwrite(os.path.join(p, "meta.json"), meta)

                    txt_arm = arm
                    if variant == "arm-swap" and key == "L1.list-20|json-pipeline" \
                            and rnd == 1 and arm == "C" and li == 1:
                        txt_arm = "A"
                    if variant == "legtxt-arm" and key == "L1.list-20|json-pipeline" \
                            and rnd == 1 and arm == "C" and li == 1:
                        txt_arm = "F"
                    with open(os.path.join(p, "leg.txt"), "w", encoding="utf-8") as f:
                        f.write("scenario: %s\nprotocol: %s\narm: %s\nround: %d\n"
                                % (scenario, protocol, txt_arm, rnd))
                        f.write("start_utc: %s\n" % iso(start))
                        f.write("platform_sha256_start: aa11\nplatform_sha256_end: aa11\n")
                        f.write("worker_sha256_start: bb22\nworker_sha256_end: bb22\n")

                    soak_raw = os.path.join(p, "soak", "raw.jsonl")
                    ledger.append({"leg_id": lid, "start_utc": iso(start), "end_utc": iso(end),
                                   "raw_sha256": sha_file(os.path.join(p, "raw.jsonl")),
                                   "soak_raw_sha256": (sha_file(soak_raw)
                                                       if os.path.isfile(soak_raw) else None)})

        # ---- declared artefact (per-key, both rounds) --------------------------------
        if kind in ("x1s", "x1l"):
            continue
        per_round = {}
        for rnd in (1, 2):
            cvals, fvals = [], []
            for arm in arms:
                for li in range(1, lpr + 1):
                    idx = arms.index(arm) * lpr + li
                    lid = "%s-%s-r%d-%02d-%s" % (scenario.split(".")[0].lower(),
                                                 protocol.split("-")[0], rnd, idx, arm)
                    with open(os.path.join(legs_dir, lid, "raw.jsonl"), encoding="utf-8") as f:
                        vals = [float(json.loads(line)["duration_ms"])
                                for line in f if line.strip()]
                    if arm == "C":
                        cvals += vals
                    if arm == "F":
                        fvals += vals
            if not cvals or not fvals:
                continue
            per_round[str(rnd)] = {
                "F_over_C_tm10": tm10(fvals) / tm10(cvals),
                "F_over_C_p50": pctl(fvals, .5) / pctl(cvals, .5),
                "F_over_C_p75": pctl(fvals, .75) / pctl(cvals, .75),
                "F_over_C_p95": pctl(fvals, .95) / pctl(cvals, .95),
            }
        if per_round:
            declared[key] = {"rounds": per_round, "gate_sample_set": "mk",
                             "ci_sample_set": "mk"}

    # X1S declared block
    for rnd, arms in x1s_pool.items():
        rows_c = [x["raw"] for x in arms["C"]]
        rows_f = [x["raw"] for x in arms["F"]]

        def tp(blocks):
            req = sum(int(b["requests"]) for b in blocks if not b.get("warmup"))
            wall = sum(float(b["wall_ms"]) for b in blocks if not b.get("warmup"))
            return req / (wall / 1000.0)

        tpc = tp([b for x in arms["C"] for b in x["blocks"]])
        tpf = tp([b for x in arms["F"] for b in x["blocks"]])

        def slow(rows):
            d = sorted(float(r["duration_ns"]) for r in rows if int(r["block"]) >= 4)
            p50 = pctl(d, .50)
            return sum(1 for v in d if v > 4.0 * p50), len(d)

        sc, nc = slow([r for rs in rows_c for r in rs])
        sf, nf = slow([r for rs in rows_f for r in rs])
        slow_ratio = 1.0 if sc == 0 else (sf / float(nf)) / (sc / float(nc))

        def win(rows):
            first = last = 0
            for rs in rows:
                by = {}
                for r in rs:
                    if int(r["block"]) < 4:
                        continue
                    by.setdefault(int(r["worker"]), []).append(r)
                for _w, rr in sorted(by.items()):
                    rr.sort(key=lambda r: (int(r["block"]), int(r["offset"])))
                    first += sum(int(r["duration_ns"]) for r in rr[:80])
                    last += sum(int(r["duration_ns"]) for r in rr[-80:])
            return first, last

        fc, lc = win(rows_c)
        ff, lf = win(rows_f)

        def e3(which):
            blocks = []
            for x in (arms["C"] if which == "C" else arms["F"]):
                blocks += [b for b in x["blocks"] if not b.get("warmup")]
            blocks.sort(key=lambda b: int(b["block"]))
            return sum(b["throughput_qps"] for b in blocks[-3:]) / 3.0 / \
                (sum(b["throughput_qps"] for b in blocks[:3]) / 3.0)

        declared.setdefault("X1S.c8-sustained|json-pipeline", {}).setdefault("rounds", {})[
            str(rnd)] = {"R_round": tpf / tpc, "slow_rate_ratio": slow_ratio,
                         "E1": ff / float(lf), "E3": e3("F")}
    dk = declared["X1S.c8-sustained|json-pipeline"]
    dk["gate_sample_set"] = "mk"
    dk["ci_sample_set"] = "mk"

    gates = {g: {"status": "PASS"} for g in ("non_inferiority_latency", "non_inferiority_h1",
                                             "concurrency_x1", "soak", "write_w1", "retention")}
    jwrite(os.path.join(legs_dir, "perf-results.json"),
           {"schema": "mk", "gates": gates, "scenarios": declared,
            "byte_identity": {k: {"consistent": True} for k in BYTES}})
    lwrite(os.path.join(legs_dir, "LEDGER.jsonl"), ledger)

    # ---- Gate 0-X1: two C-arm runs ------------------------------------------------
    for name, tp_scale, extra in (("_gate0-x1-run1", 1.0, variant),
                                  ("_gate0-x1-run2", 1.0, "none")):
        d = os.path.join(legs_dir, name)
        os.makedirs(d)
        wall = 1000.0
        blocks = [{"block": b, "requests": 200, "wall_ms": wall, "warmup": b < 4}
                  for b in range(20)]
        if name.endswith("run1") and variant == "gate0-repeat":
            for b in blocks:
                if not b["warmup"]:
                    b["wall_ms"] = 1500.0
        summary = {"label": name, "blocks": blocks, "warmup_blocks": 4, "concurrency": 8,
                   "timed_blocks": 16, "block_gap_seconds": 1.2,
                   "initial_refill_seconds": 1.5,
                   "calibration": {"requests": 8, "failures": 0}}
        if name.endswith("run1") and variant == "gate0-gap":
            summary["block_gap_seconds"] = 6.0
        rows = []
        for b in range(20):
            for i in range(200):
                dns = 1000
                if name.endswith("run1") and variant == "gate0-stall" and b >= 4 and i < 72:
                    dns = 9000
                rows.append({"block": b, "offset": i, "worker": i % 8, "duration_ns": dns,
                             "status": 200})
        if variant == "gate0-empty" and name.endswith("run1"):
            pass                                  # written below, then removed
        jwrite(os.path.join(d, "summary.json"), summary)
        lwrite(os.path.join(d, "raw.jsonl"), rows)
    if variant == "gate0-empty":
        os.remove(os.path.join(legs_dir, "_gate0-x1-run1", "summary.json"))

    for root, _dirs, files in os.walk(legs_dir):
        for n in files:
            os.utime(os.path.join(root, n), (MTIME, MTIME))
    print("built %s variant=%s" % (out, variant))
    print("legs=%d" % len([d for d in os.listdir(legs_dir)
                           if os.path.isdir(os.path.join(legs_dir, d)) and not d.startswith("_")]))


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "clean")
