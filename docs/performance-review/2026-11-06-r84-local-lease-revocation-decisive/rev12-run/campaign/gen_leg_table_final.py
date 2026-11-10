#!/usr/bin/env python3
"""Render the final 84-leg table (port + qps included) for the execution report."""
from __future__ import annotations

import csv
import json
import pathlib

D = pathlib.Path("/private/tmp/r84-construction/wt/docs/performance-review/"
                 "2026-11-06-r84-local-lease-revocation-decisive")
LEGS = D / "rev12" / "legs"
OUT = pathlib.Path("/private/tmp/r84-leg-table-final.md")
ORDER = {"F1.select-1": 0, "L1.list-20": 1, "B1.batch-20": 2, "H1.content-20mb": 3,
         "X1L.ladder": 4, "W1.insert": 5, "X1S.c8-sustained": 6}
SHORT = {"json-pipeline": "json-pipe", "protobuf-pipeline": "pb-pipe",
         "json-cursor": "json-cur"}
TICK = chr(96)


def main() -> int:
    plan = {}
    for line in (LEGS / "plan.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        scenario, protocol, arm, rnd, index, port, _rerun = line.split("|")
        plan["%s-%s-%s-r%s-%s" % (scenario.split(".")[0].lower(), protocol.lower(),
                                  arm.lower(), rnd, index)] = {
            "scenario": scenario, "protocol": protocol, "port": int(port)}
    rows = list(csv.DictReader((D / "rev12-run" / "campaign" / "leg-verify.csv").open()))
    rows.sort(key=lambda row: plan[row["leg_id"]]["port"])
    lines = ["| # | leg_id | scenario | 协议 | 端口 | 状态 | p50 ms | p95 ms | qps | rows | "
             "不变量 | commit |",
             "|---:|---|---|---|---:|---|---:|---:|---:|---:|---|---|"]
    for index, row in enumerate(rows, 1):
        leg_id = row["leg_id"]
        info = plan[leg_id]
        qps = "—"
        soak = LEGS / leg_id / "soak" / "summary.json"
        if soak.is_file():
            timed = (json.loads(soak.read_text()).get("timed") or {})
            if timed.get("throughput_qps"):
                qps = "%.0f" % timed["throughput_qps"]
        elif leg_id.startswith("x1l"):
            summary = json.loads((LEGS / leg_id / "summary.json").read_text())
            qps = "/".join("%.0f" % (entry.get("requests", 0) * 1000.0
                                     / (entry.get("wall_ms") or 1))
                           for entry in summary.get("concurrency") or []
                           if entry.get("wall_ms"))
        if leg_id.startswith("x1s"):
            rowsval = "3200"
        elif leg_id.startswith("x1l"):
            rowsval = "4 档"
        else:
            rowsval = row["rows_value"] if row["rows_value"] not in ("", "None") else "—"
        p50 = ("%.3f" % float(row["p50_ms"])) if row["p50_ms"] not in ("", "None") else "—"
        p95 = ("%.2f" % float(row["p95_ms"])) if row["p95_ms"] not in ("", "None") else "—"
        lines.append("| %d | %s%s%s | %s | %s | %d | %s | %s | %s | %s | %s | %s | %s%s%s |"
                     % (index, TICK, leg_id, TICK, info["scenario"],
                        SHORT.get(info["protocol"], info["protocol"]), info["port"],
                        row["status"], p50, p95, qps, rowsval,
                        "green" if not row["problems"] else "CHECK",
                        TICK, (row["commit"] or "")[:10], TICK))
    OUT.write_text("\n".join(lines) + "\n")
    print("rows=%d -> %s" % (len(rows), OUT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
