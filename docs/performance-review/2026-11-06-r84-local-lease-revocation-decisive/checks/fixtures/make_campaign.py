#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a synthetic, internally consistent 84-leg r84 campaign (self-test fixture only).

Nothing here is performance evidence: every duration is a constant, the point of the fixture is
to exercise the checker's *data* paths end to end (G2/G3/G5/G6 + the six campaign gates) so that
a checker bug shows up as a FAIL on a fixture instead of on a real campaign.

Composition (FO-rulings 6.2): F1 json 12 / F1 pb 12 / L1 8 / B1 16 / H1 8 / X1L 4 / W1 8 /
SOAK 0 / X1S 16 = 84 legs.  Arm constants: A=20.0 ms, C=10.0 ms, F=10.5 ms (F/C = 1.05, which
keeps every cluster-bootstrap CI tight), W1 duration 15.0/15.75 with query_ms 10.0/10.5 (platform
ratio and total ratio both 1.05).

Also emits legs/LEDGER.jsonl (rule_3b shape: leg_id / start_utc / end_utc / raw_sha256) and the
two Gate 0-X1 runs (summary.json + raw.jsonl) so G6.8/G6.9 and Gate 0-X1 are actually evaluated.

Variants: ``clean`` (default, one slow sample per client) and ``zero-slow`` (no slow sample at
all -- the best possible tail result, used by the N-7 negative control).

Usage: python3 -B make_campaign.py <out_dir> [clean|zero-slow]
"""
import hashlib
import json
import os
import shutil
import sys

FREEZE_TS = 1794355200.0          # 2026-11-09T16:00:00Z, after freeze.json frozen_at_utc
TS0 = 1794355200                 # first leg start (epoch seconds)

SPECS = [
    # (scenario, protocol, arms, legs_per_arm_per_round, timed_per_leg, extra)
    ("F1.select-1", "json-pipeline", ["A", "C", "F"], 2, 125, {}),
    ("F1.select-1", "protobuf-pipeline", ["A", "C", "F"], 2, 125, {}),
    ("L1.list-20", "json-pipeline", ["C", "F"], 2, 125, {}),
    ("B1.batch-20", "json-pipeline", ["C", "F"], 4, 60, {}),
    ("H1.content-20mb", "json-cursor", ["C", "F"], 2, 20, {}),
    ("X1L.ladder", "json-pipeline", ["C", "F"], 1, 200, {"x1l": True}),
    ("W1.insert", "json-pipeline", ["C", "F"], 2, 20, {"w1": True}),
    ("X1S.c8-sustained", "json-pipeline", ["C", "F"], 4, 4000, {"x1s": True}),
]

ARM_MS = {"A": 20.0, "C": 10.0, "F": 10.5}
W1_MS = {"A": 20.0, "C": 15.0, "F": 15.75}
W1_QUERY = {"A": 13.333333333333334, "C": 10.0, "F": 10.5}
BYTES = {"F1.select-1|json-pipeline": 312, "F1.select-1|protobuf-pipeline": 40,
         "L1.list-20|json-pipeline": 15627, "B1.batch-20|json-pipeline": 4968,
         "H1.content-20mb|json-cursor": 20608525, "W1.insert|json-pipeline": 256,
         "X1L.ladder|json-pipeline": 312, "X1S.c8-sustained|json-pipeline": 312}
STAMPS = {"criteria_sha256": "a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56",
          "criteria_commit": "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef",
          "freeze_tree": "cafebabecafebabecafebabecafebabecafebabe",
          "protocol_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
          # rule_3c: 'absent' is a legal value for an optional third-party anchor
          "freeze_tag_object": "absent"}


def write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def write_lines(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def mean(xs):
    xs = list(xs)
    return sum(xs) / float(len(xs))


def pctl(vals, q):
    v = sorted(vals)
    n = len(v)
    pos = (n - 1) * q
    lo = int(pos // 1)
    frac = pos - lo
    hi = min(lo + 1, n - 1)
    return v[lo] * (1 - frac) + v[hi] * frac


def tm10(vals):
    v = sorted(vals)
    k = len(v) * 10 // 100
    return mean(v[k:len(v) - k])


def x1s_windows(rows_by_leg):
    first = last = 0
    for rows in rows_by_leg:
        by_client = {}
        for r in rows:
            if int(r["block"]) < 4:
                continue
            by_client.setdefault(int(r["worker"]), []).append(r)
        for _w, rs in sorted(by_client.items()):
            rs.sort(key=lambda r: (int(r["block"]), int(r["offset"])))
            first += sum(int(r["duration_ns"]) for r in rs[:80])
            last += sum(int(r["duration_ns"]) for r in rs[-80:])
    return first, last


def x1s_slow(rows):
    d = sorted(float(r["duration_ns"]) for r in rows if int(r["block"]) >= 4)
    p50 = pctl(d, 0.50)
    return sum(1 for v in d if v > 4.0 * p50), len(d)


def x1s_tp(blocks):
    req = sum(int(b["requests"]) for b in blocks if not b.get("warmup"))
    wall = sum(float(b["wall_ms"]) for b in blocks if not b.get("warmup"))
    return req / (wall / 1000.0)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def iso(epoch):
    import datetime
    return datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def build(out, variant="clean"):
    if os.path.isdir(out):
        shutil.rmtree(out)
    legs_dir = os.path.join(out, "legs")
    os.makedirs(legs_dir)

    scenarios_decl = {}
    x1s_decl = {}
    ledger = []
    tick = 0

    for scenario, protocol, arms, lpr, n_timed, extra in SPECS:
        key = "%s|%s" % (scenario, protocol)
        for rnd in (1, 2):
            for arm in arms:
                for li in range(1, lpr + 1):
                    # rule_8 pins leg_id to [a-z0-9-]+, so the arm suffix is lowercased here;
                    # meta.json / leg.txt keep the canonical uppercase arm ("A"/"C"/"F").
                    lid = "%s-%s-r%d-%d-%s" % (scenario.split(".")[0].lower(),
                                               protocol.split("-")[0], rnd,
                                               (len(arms) * lpr * (rnd - 1))
                                               + (arms.index(arm) * lpr) + li, arm.lower())
                    p = os.path.join(legs_dir, lid)
                    os.makedirs(p)
                    tick += 1
                    start_epoch = TS0 + tick * 10
                    end_epoch = start_epoch + 1

                    raw = []
                    if extra.get("x1s"):
                        for b in range(20):
                            warm = b < 4
                            for w in range(8):
                                for k in range(25):
                                    d = 1000
                                    if not warm and b == 19:
                                        d = 1010
                                    if variant != "zero-slow" and not warm and b == 12 \
                                            and w == 0 and k == 0:
                                        d = 9000          # exactly one slow sample per client
                                    raw.append({"block": b, "offset": w * 25 + k, "worker": w,
                                                "duration_ns": d, "status": 200})
                        blocks = []
                        for b in range(20):
                            q = 200.0 if b < 17 else 198.0
                            blocks.append({"block": b, "requests": 200, "wall_ms": 1000.0,
                                           "throughput_qps": q, "warmup": b < 4})
                        write(os.path.join(p, "soak", "summary.json"),
                              {"label": lid, "blocks": blocks, "timed_blocks": 16,
                               "warmup_blocks": 4, "concurrency": 8})
                    elif extra.get("x1l"):
                        for lvl in (1, 4, 8, 16):
                            for _i in range(50):
                                raw.append({"level": lvl, "phase": "timed", "concurrency": lvl,
                                            "duration_ms": ARM_MS[arm], "status": 200,
                                            "response_bytes": BYTES[key]})
                        for lvl in (1, 4, 8, 16):
                            raw.append({"level": lvl, "record_type": "concurrency_metrics",
                                        "concurrency": lvl, "status": 200})
                    elif extra.get("w1"):
                        for _i in range(n_timed):
                            raw.append({"phase": "timed", "duration_ms": W1_MS[arm],
                                        "query_ms": W1_QUERY[arm], "status": 200,
                                        "response_bytes": BYTES[key]})
                    else:
                        for _i in range(n_timed):
                            raw.append({"phase": "timed", "duration_ms": ARM_MS[arm],
                                        "status": 200, "response_bytes": BYTES[key]})

                    write_lines(os.path.join(p, "raw.jsonl"), raw)
                    write(os.path.join(p, "metrics.json"),
                          {"after": {"platform": {"session_seats": 0, "active_permits": 0,
                                                  "unknown_held_permits": 0}}})
                    write(os.path.join(p, "summary.json"),
                          {"label": lid, "scenario": scenario, "arm": arm, "round": rnd,
                           "tm10": W1_MS[arm] if extra.get("w1") else ARM_MS[arm],
                           "n_timed": n_timed})
                    meta = {"scenario": scenario, "protocol": protocol, "arm": arm,
                            "round": rnd, "leg_index": li,
                            "audit_chain": {"head_equals_tail": True, "sequence_gap_count": 0,
                                            "previous_mismatch_count": 0},
                            "launcher_stop": {"outcome": "clean",
                                              "reason": "terminal_proof_written",
                                              "unresolved_operations": False},
                            "observer_check": {
                                "observed_switches": {"platform": {"PERI_DIAG_SLOW": "0"}},
                                "launcher_sql_open_observer": False}}
                    meta.update(STAMPS)
                    if extra.get("x1l"):
                        meta["x1_levels"] = [
                            {"level": lv, "harness_line": {"elapsed_ms": 88.0,
                                                           "qps": 1136.364}}
                            for lv in (1, 4, 8, 16)]
                    write(os.path.join(p, "meta.json"), meta)
                    with open(os.path.join(p, "leg.txt"), "w", encoding="utf-8") as f:
                        f.write("scenario: %s\nprotocol: %s\narm: %s\nround: %d\n"
                                % (scenario, protocol, arm, rnd))
                        f.write("start_utc: %s\n" % iso(start_epoch))
                        f.write("platform_sha256_start: aaaa\nplatform_sha256_end: aaaa\n")
                        f.write("worker_sha256_start: bbbb\nworker_sha256_end: bbbb\n")

                    soak_raw = os.path.join(p, "soak", "raw.jsonl")
                    ledger.append({
                        "leg_id": lid,
                        "start_utc": iso(start_epoch),
                        "end_utc": iso(end_epoch),
                        "raw_sha256": sha256_file(os.path.join(p, "raw.jsonl")),
                        "soak_raw_sha256": (sha256_file(soak_raw)
                                            if os.path.isfile(soak_raw) else None),
                    })

                    if extra.get("x1s"):
                        blocks_read = json.load(open(os.path.join(p, "soak", "summary.json")))
                        x1s_decl.setdefault(rnd, {}).setdefault(arm, []).append(
                            {"raw": raw, "blocks": blocks_read["blocks"]})

        if extra.get("x1s") or extra.get("x1l"):
            continue
        cvals, fvals = [], []
        for arm in arms:
            if arm == "C":
                cvals += [(W1_MS if extra.get("w1") else ARM_MS)["C"]] * (n_timed * lpr)
            if arm == "F":
                fvals += [(W1_MS if extra.get("w1") else ARM_MS)["F"]] * (n_timed * lpr)
        if not cvals or not fvals:
            continue
        ratios = {}
        for name, fn in (("tm10", tm10), ("p50", lambda v: pctl(v, .5)),
                         ("p75", lambda v: pctl(v, .75)), ("p95", lambda v: pctl(v, .95))):
            ratios[name] = fn(fvals) / fn(cvals)
        for rnd in (1, 2):
            scenarios_decl.setdefault(key, {}).setdefault("rounds", {})[str(rnd)] = {
                "F_over_C_tm10": ratios["tm10"], "F_over_C_p50": ratios["p50"],
                "F_over_C_p75": ratios["p75"], "F_over_C_p95": ratios["p95"],
            }
        scenarios_decl[key]["gate_sample_set"] = "fixture"
        scenarios_decl[key]["ci_sample_set"] = "fixture"

    for rnd, arms in x1s_decl.items():
        rows_c = [x["raw"] for x in arms["C"]]
        rows_f = [x["raw"] for x in arms["F"]]
        tpc = x1s_tp([b for x in arms["C"] for b in x["blocks"]])
        tpf = x1s_tp([b for x in arms["F"] for b in x["blocks"]])
        sc, nc = x1s_slow([r for rows in rows_c for r in rows])
        sf, nf = x1s_slow([r for rows in rows_f for r in rows])
        first_c, last_c = x1s_windows(rows_c)
        first_f, last_f = x1s_windows(rows_f)

        def e3(which):
            blocks = []
            for x in (arms["C"] if which == "C" else arms["F"]):
                blocks += [b for b in x["blocks"] if not b.get("warmup")]
            blocks.sort(key=lambda b: int(b["block"]))
            return mean([b["throughput_qps"] for b in blocks[-3:]]) / \
                mean([b["throughput_qps"] for b in blocks[:3]])

        scenarios_decl.setdefault("X1S.c8-sustained|json-pipeline", {}).setdefault(
            "rounds", {})[str(rnd)] = {
            "R_round": tpf / tpc,
            "slow_rate_ratio": 1.0 if sc == 0 else (sf / float(nf)) / (sc / float(nc)),
            "E1": first_f / float(last_f),
            "E3": e3("F"),
        }
    scenarios_decl["X1S.c8-sustained|json-pipeline"]["gate_sample_set"] = "fixture"
    scenarios_decl["X1S.c8-sustained|json-pipeline"]["ci_sample_set"] = "fixture"

    gates = {}
    for g in ("non_inferiority_latency", "non_inferiority_h1", "concurrency_x1", "soak",
              "write_w1", "retention"):
        gates[g] = {"status": "PASS"}
    write(os.path.join(legs_dir, "perf-results.json"),
          {"schema": "fixture", "gates": gates, "scenarios": scenarios_decl,
           "byte_identity": {k: {"consistent": True} for k in BYTES}})

    write_lines(os.path.join(legs_dir, "LEDGER.jsonl"), ledger)

    # Gate 0-X1: two C-arm runs with the frozen fields (summary blocks + calibration + raw ns)
    for name in ("_gate0-x1-run1", "_gate0-x1-run2"):
        d = os.path.join(legs_dir, name)
        os.makedirs(d)
        blocks = [{"block": b, "requests": 200, "wall_ms": 1000.0, "warmup": b < 4}
                  for b in range(20)]
        write(os.path.join(d, "summary.json"),
              {"label": name, "blocks": blocks, "warmup_blocks": 4, "concurrency": 8,
               "timed_blocks": 16, "block_gap_seconds": 1.2, "initial_refill_seconds": 1.5,
               "calibration": {"requests": 8, "failures": 0}})
        rows = [{"block": b, "offset": i, "worker": i % 8, "duration_ns": 1000, "status": 200}
                for b in range(20) for i in range(200)]
        write_lines(os.path.join(d, "raw.jsonl"), rows)

    # deterministic mtimes strictly after the freeze (mirrors the campaign wrapper's stamps)
    for root, _dirs, files in os.walk(legs_dir):
        for n in files:
            os.utime(os.path.join(root, n), (FREEZE_TS, FREEZE_TS))
    n_legs = len([d for d in os.listdir(legs_dir)
                  if not d.startswith("_") and os.path.isdir(os.path.join(legs_dir, d))])
    print("fixture built at %s (%d legs, %d ledger lines)" % (legs_dir, n_legs, len(ledger)))


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "clean")
