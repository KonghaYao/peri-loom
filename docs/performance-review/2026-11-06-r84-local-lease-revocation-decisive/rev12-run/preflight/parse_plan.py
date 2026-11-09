#!/usr/bin/env python3
"""Parse the frozen 84-leg plan independently and compare it line by line.

`rev12/legs/scripts/plan.py` must NOT be executed during execution: its last statement is
``(HERE.parent / "plan.txt").write_text(...)``, i.e. it rewrites the frozen plan.  This
script re-derives the same plan from ``criteria.json`` + ``thresholds.json`` with its own
arithmetic and then compares the re-derivation byte for byte against the frozen
``legs/plan.txt``.  Read-only over the frozen package.

Outputs (to rev12-run/preflight/):
  plan-parsed.json   -- 84 rows with leg_id/scenario/protocol/arm/round/index/port
  plan-check.txt     -- human-readable table + the comparison verdict
"""
from __future__ import annotations

import hashlib
import json
import pathlib

WT = pathlib.Path("/private/tmp/r84-construction/wt")
D = WT / "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
REV12 = D / "rev12"
OUT = D / "rev12-run" / "preflight"
PORT_BASE = 25000

# The segmentation the execution brief predicts; a mismatch is reported, never "fixed".
EXPECTED_SEGMENTS = [
    ("F1.select-1", "json-pipeline", 1, 12),
    ("F1.select-1", "protobuf-pipeline", 13, 24),
    ("L1.list-20", "json-pipeline", 25, 32),
    ("B1.batch-20", "json-pipeline", 33, 48),
    ("H1.content-20mb", "json-cursor", 49, 56),
    ("X1L.ladder", "json-pipeline", 57, 60),
    ("W1.insert", "json-pipeline", 61, 68),
    ("X1S.c8-sustained", "json-pipeline", 69, 84),
]


def slug(row: dict) -> str:
    return "%s-%s-%s-r%d-%d" % (row["scenario"].split(".")[0].lower(), row["protocol"].lower(),
                                row["arm"].lower(), row["round"], row["index"])


def derive() -> list[dict]:
    criteria = json.loads((REV12 / "criteria.json").read_text())
    thresholds = json.loads((REV12 / "thresholds.json").read_text())
    performance = criteria["performance"]
    limits = thresholds["derived_limits"]
    expected = limits["scenario_legs"]
    b1 = [s for s in performance["scenarios"]
          if "%s|%s" % (s["id"], s["protocol"]) == "B1.batch-20|json-pipeline"][0]
    problems = []
    for rnd in (1, 2):
        if list(b1["legs_order_round%d" % rnd]) != list(
                limits["b1_expanded_leg_order"]["round%d" % rnd]):
            problems.append("B1 round%d order drifts from the thresholds pin" % rnd)
    rows, port = [], PORT_BASE
    for scenario in performance["scenarios"]:
        key = "%s|%s" % (scenario["id"], scenario["protocol"])
        if key not in expected:
            problems.append("scenario not pinned: %s" % key)
            continue
        total = expected[key]["value"]
        if total == 0:
            continue
        orders = [list(scenario["legs_order_round%d" % rnd]) for rnd in (1, 2)]
        if sum(len(order) for order in orders) != total:
            problems.append("leg count mismatch for %s" % key)
            continue
        for round_index in (1, 2):
            seen: dict[str, int] = {}
            for arm in orders[round_index - 1]:
                seen[arm] = seen.get(arm, 0) + 1
                rows.append({"scenario": scenario["id"], "protocol": scenario["protocol"],
                             "arm": arm, "round": round_index, "index": seen[arm],
                             "port": port})
                port += 1
    campaign_total = limits["campaign_legs_total"]["value"]
    if len(rows) != campaign_total:
        problems.append("campaign total frozen %d vs derived %d" % (campaign_total, len(rows)))
    return rows, problems


def read_frozen() -> list[dict]:
    rows = []
    for line in (REV12 / "legs" / "plan.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        scenario, protocol, arm, rnd, index, port, rerun = line.split("|")
        rows.append({"scenario": scenario, "protocol": protocol, "arm": arm,
                     "round": int(rnd), "index": int(index), "port": int(port),
                     "rerun_index": int(rerun)})
    return rows


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    derived, problems = derive()
    frozen = read_frozen()
    lines = ["# %3s %-24s %-18s %s %s %6s %-30s %s"
             % ("#", "scenario", "protocol", "a", "r", "index", "leg_id", "port")]
    mismatch = []
    for number, (left, right) in enumerate(zip(derived, frozen), 1):
        same = (left["scenario"] == right["scenario"] and left["protocol"] == right["protocol"]
                and left["arm"] == right["arm"] and left["round"] == right["round"]
                and left["index"] == right["index"] and left["port"] == right["port"]
                and right["rerun_index"] == 0)
        if not same:
            mismatch.append({"n": number, "derived": left, "frozen": right})
        lines.append("%4d %-24s %-18s %s %d %5d %-30s %6d %s"
                     % (number, right["scenario"], right["protocol"], right["arm"],
                        right["round"], right["index"], slug(right), right["port"],
                        "OK" if same else "MISMATCH"))
    if len(derived) != len(frozen):
        mismatch.append({"length": [len(derived), len(frozen)]})
    ports = [row["port"] for row in frozen]
    segments = []
    for scenario, protocol, lo, hi in EXPECTED_SEGMENTS:
        block = [row for row in frozen[lo - 1:hi]]
        ok = all(row["scenario"] == scenario and row["protocol"] == protocol for row in block)
        segments.append({"expected": [scenario, protocol, lo, hi], "ok": ok,
                         "observed": sorted({(row["scenario"], row["protocol"]) for row in block})})
    arms = [row["arm"] for row in frozen]
    summary = {
        "legs": len(frozen),
        "derived_legs": len(derived),
        "ports_first_last": [ports[0], ports[-1]] if ports else None,
        "ports_contiguous": ports == list(range(25000, 25000 + len(ports))),
        "ports_unique": len(set(ports)) == len(ports),
        "line_mismatches": mismatch,
        "derivation_problems": problems,
        "segments": segments,
        "segments_all_ok": all(item["ok"] for item in segments),
        "arm_counts": {arm: arms.count(arm) for arm in sorted(set(arms))},
        "rerun_index_all_zero": all(row["rerun_index"] == 0 for row in frozen),
        "plan_sha256": hashlib.sha256(
            (REV12 / "legs" / "plan.txt").read_bytes()).hexdigest(),
    }
    lines.append("")
    lines.append("# derived == frozen: %s" % (not mismatch))
    lines.append("# ports 25000..25083 contiguous+unique: %s / %s"
                 % (summary["ports_contiguous"], summary["ports_unique"]))
    lines.append("# segments match the brief: %s" % summary["segments_all_ok"])
    lines.append("# arm counts: %s" % json.dumps(summary["arm_counts"], sort_keys=True))
    lines.append("# plan sha256: %s" % summary["plan_sha256"])
    (OUT / "plan-check.txt").write_text("\n".join(lines) + "\n")
    (OUT / "plan-parsed.json").write_text(json.dumps(
        {"summary": summary, "rows": [{**row, "leg_id": slug(row)} for row in frozen]},
        ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print("\n".join(lines[-5:]))
    return 0 if (not mismatch and not problems and summary["ports_contiguous"]
                 and summary["ports_unique"] and summary["segments_all_ok"]
                 and summary["rerun_index_all_zero"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
