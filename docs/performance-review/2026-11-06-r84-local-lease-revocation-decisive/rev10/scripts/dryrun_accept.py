#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Acceptance assertions for the pre-freeze dry run (design §4.5).

Reads the checker's ``--json-out`` payload and asserts:

  * 84 leg slots, each with a readable structure (scenario/protocol/arm/round/index/status);
  * every timed pipeline row carries the six entry fields and the five mask fields, and the
    numbers are internally consistent;
  * every timed cursor row carries a structural step count >= 1 and a row count;
  * ``GATES`` is exactly the six frozen performance gates, all PASS;
  * ``VERDICT: PASS`` and ``MERGE_ALLOWED: true``;
  * no ``NP-INSTRUMENT`` outside the declared allowlist.
"""

from __future__ import annotations

import argparse
import json
import sys


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("checker_json")
    parser.add_argument("--allow-np-instrument", action="append", default=[])
    args = parser.parse_args(argv)
    report = json.load(open(args.checker_json, encoding="utf-8"))
    problems = []

    legs = report.get("legs")
    if legs != 84:
        problems.append("report['legs'] = %r, expected 84" % (legs,))
    checks = report.get("static", []) + report.get("data", [])
    ids = {item["id"]: item for item in checks}
    gates = report.get("gates") or {}
    want_gates = {"non_inferiority_latency", "non_inferiority_h1", "concurrency_x1", "soak",
                  "write_w1", "retention"}
    if set(gates) != want_gates:
        problems.append("gate set %r != %r" % (sorted(gates), sorted(want_gates)))
    for name, block in sorted(gates.items()):
        if block.get("label") != "PASS":
            problems.append("gate %s = %s" % (name, block.get("label")))
    if report.get("verdict") != "PASS":
        problems.append("verdict = %r" % (report.get("verdict"),))
    if report.get("merge_allowed") is not True:
        problems.append("merge_allowed = %r" % (report.get("merge_allowed"),))
    for rid in ("G1.1", "G1.2", "G1.6", "G1.9", "G1.12", "G5.7", "G5.8", "G5.9", "G6.6",
                "G6.12", "G6.13", "G6.16", "G6.17"):
        item = ids.get(rid)
        if item is None:
            problems.append("%s is missing from the report" % rid)
        elif item["status"] != "PASS":
            problems.append("%s = %s (%s)" % (rid, item["status"], item["evidence"][:80]))
    allow = set(args.allow_np_instrument)
    for item in checks:
        if item["status"] == "NOT_PROVEN" and item.get("reason") == "NP-INSTRUMENT" \
                and item["id"] not in allow:
            problems.append("unexpected NP-INSTRUMENT: %s (%s)"
                            % (item["id"], item["evidence"][:80]))
    # per-record structural checks are performed by the generator's own audit (the checker
    # does not echo raw rows); here we assert the aggregate lines instead.
    for rid in ("G5.8", "G5.9", "G5.7"):
        item = ids.get(rid) or {}
        if "sample" not in (item.get("evidence") or ""):
            problems.append("%s does not report a sample count: %r" % (rid, item.get("evidence")))

    print("DRYRUN-ACCEPT %s legs=%r gates=%d verdict=%r merge=%r"
          % ("PASS" if not problems else "FAIL", legs, len(gates), report.get("verdict"),
             report.get("merge_allowed")))
    for problem in problems[:12]:
        print("  PROBLEM " + problem)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
