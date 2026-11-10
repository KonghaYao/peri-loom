#!/usr/bin/env python3
"""Render the 84-leg table for the execution report (reads leg-verify.csv)."""
from __future__ import annotations

import csv
import pathlib

D = pathlib.Path("/private/tmp/r84-construction/wt/docs/performance-review/"
                 "2026-11-06-r84-local-lease-revocation-decisive")
CSV = D / "rev12-run" / "campaign" / "leg-verify.csv"
OUT = pathlib.Path("/private/tmp/r84-leg-table.md")
ORDER = {"F1.select-1": 0, "L1.list-20": 1, "B1.batch-20": 2, "H1.content-20mb": 3,
         "X1L.ladder": 4, "W1.insert": 5, "X1S.c8-sustained": 6}
TICK = chr(96)


def num(value: str, fmt: str) -> str:
    return (fmt % float(value)) if value not in ("", "None") else "—"


def main() -> int:
    rows = list(csv.DictReader(CSV.open()))
    rows.sort(key=lambda row: (ORDER.get(row["scenario"], 9), row["protocol"],
                               int(row["round"]), row["arm"], int(row["index"])))
    lines = ["| # | leg_id | arm | r | status | p50 ms | p95 ms | rows | inv | commit |",
             "|---:|---|---|---:|---|---:|---:|---:|---|---|"]
    for index, row in enumerate(rows, 1):
        if row["leg_id"].startswith("x1s"):
            rowsval = "3200/16blk"
        elif row["leg_id"].startswith("x1l"):
            rowsval = "4 levels"
        else:
            rowsval = row["rows_value"] if row["rows_value"] not in ("", "None") else "—"
        commit = row["commit"][:10] if row["commit"] else "—"
        lines.append("| %d | %s%s%s | %s | %s | %s | %s | %s | %s | %s | %s%s%s |"
                     % (index, TICK, row["leg_id"], TICK, row["arm"], row["round"],
                        row["status"], num(row["p50_ms"], "%.3f"),
                        num(row["p95_ms"], "%.2f"), rowsval,
                        "green" if not row["problems"] else "CHECK", TICK, commit, TICK))
    OUT.write_text("\n".join(lines) + "\n")
    print("rows=%d -> %s" % (len(rows), OUT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
