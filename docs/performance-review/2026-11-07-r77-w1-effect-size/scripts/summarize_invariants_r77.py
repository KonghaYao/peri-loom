#!/usr/bin/env python3
"""R77: aggregate the validity/invariant evidence across the 120 W1 legs.

Usage: summarize_invariants_r77.py <evidence-dir>

Reads only evidence files (leg-validity.json, leg.txt, harness raw.jsonl,
container logs, metrics-after.json) and writes invariants/w1-invariants.json.
No estimator is computed here.
"""
from __future__ import annotations

import collections
import json
import pathlib
import re
import sys


def main() -> int:
    evidence = pathlib.Path(sys.argv[1])
    legs = sorted(evidence.glob("legs/w1b*/*/leg-validity.json"))
    arms = collections.Counter()
    valid = 0
    violations = []
    audit_ok = 0
    audit_records = []
    seats = collections.Counter()
    dropped = collections.Counter()
    response_bytes = set()
    observers = collections.Counter()
    stop_exits = collections.Counter()
    worker_env = collections.Counter()
    binaries = collections.Counter()
    fixture_ok = 0
    status_counts = collections.Counter()
    outcome_counts = collections.Counter()
    log_patterns = collections.Counter()
    sample_counts = collections.Counter()
    query_ms_present = 0

    for path in legs:
        document = json.loads(path.read_text())
        notes = document.get("notes", {})
        arms[document.get("arm")] += 1
        if document.get("valid") is True:
            valid += 1
        else:
            violations.append({"leg": document.get("leg"),
                               "violations": document.get("violations")})
        audit = notes.get("audit") or {}
        if audit.get("chain_ok") is True and audit.get("head_matches_tail") is True:
            audit_ok += 1
        if isinstance(audit.get("records"), int):
            audit_records.append(audit["records"])
        for key in ("session_seats", "active_permits", "unknown_held_permits"):
            seats[key] += int(bool(notes.get(key)))
        dropped[str(notes.get("audit_dropped_total"))] += 1
        if isinstance(notes.get("fixture_complete"), bool):
            fixture_ok += int(notes["fixture_complete"])
        for line in notes.get("observer_lines") or []:
            observers[re.sub(r"^platform observer [A-Z_]+: ", "", line)] += 1
        for line in notes.get("worker_env_lines") or []:
            worker_env[line] += 1
        stop_exits[str(notes.get("stop_exit"))] += 1

        legdir = path.parent
        leg_txt = {}
        for line in (legdir / "leg.txt").read_text(errors="replace").splitlines():
            if "=" in line:
                key, _, value = line.partition("=")
                leg_txt[key.strip()] = value.strip()
        binaries["platform=%s worker_a=%s worker_b=%s" % (
            leg_txt.get("platform_sha256"), leg_txt.get("worker_base_sha256"),
            leg_txt.get("worker_cand_sha256"))] += 1

        raw = legdir / "harness-w1-json" / "raw.jsonl"
        rows = [json.loads(line) for line in raw.read_text().splitlines() if line.strip()]
        timed = [row for row in rows if row.get("phase") == "timed"]
        sample_counts[len(timed)] += 1
        for row in rows:
            status_counts[str(row.get("status"))] += 1
            outcome_counts[str(row.get("outcome"))] += 1
            if isinstance(row.get("response_bytes"), int):
                response_bytes.add(int(row["response_bytes"]))
            if row.get("query_ms") is not None:
                query_ms_present += 1
        log = (legdir / "container.txt")
        if log.exists():
            text = log.read_text(errors="replace")
            for pattern in ("outcome_unknown", "session_moved", "audit_unavailable",
                            "quota_exceeded", "status 429", "HTTP 502", "HTTP 503"):
                if pattern in text:
                    log_patterns[pattern] += 1

    document = {
        "legs_total": len(legs),
        "legs_valid": valid,
        "arms": dict(arms),
        "violations": violations,
        "audit": {
            "chain_ok_and_head_eq_tail": audit_ok,
            "records_min": min(audit_records) if audit_records else None,
            "records_max": max(audit_records) if audit_records else None,
            "records_total": sum(audit_records),
        },
        "session_seats_nonzero_legs": seats["session_seats"],
        "active_permits_nonzero_legs": seats["active_permits"],
        "unknown_held_permits_nonzero_legs": seats["unknown_held_permits"],
        "audit_dropped_total_values": dict(dropped),
        "fixture_complete_legs": fixture_ok,
        "response_bytes": sorted(response_bytes),
        "observer_values": dict(observers),
        "worker_env_values": dict(worker_env),
        "stop_exit_values": dict(stop_exits),
        "binary_combinations": dict(binaries),
        "timed_sample_counts": dict(sample_counts),
        "query_ms_present_samples": query_ms_present,
        "sample_status_counts": dict(status_counts),
        "sample_outcome_counts": dict(outcome_counts),
        "container_log_pattern_hits": dict(log_patterns),
    }
    out = evidence / "invariants" / "w1-invariants.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    print(json.dumps({key: document[key] for key in (
        "legs_total", "legs_valid", "arms", "audit", "response_bytes",
        "observer_values", "stop_exit_values", "timed_sample_counts",
        "sample_status_counts", "sample_outcome_counts",
        "container_log_pattern_hits")}, indent=2, sort_keys=True))
    print("written_to", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
