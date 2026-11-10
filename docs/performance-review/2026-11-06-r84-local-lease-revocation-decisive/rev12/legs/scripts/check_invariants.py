#!/usr/bin/env python3
"""Cross-leg invariant check for the r84 performance legs.

Writes <D>/legs/invariants.json. Every check maps to a frozen rule:
  * protocol.md §4.8 clean stop  -> launcher-stop clean / terminal_proof_written /
    unresolved_operations=false / exit code 0
  * performance.fail_conditions[1] -> audit chain head == tail, no sequence gaps
  * performance.void_conditions[3] -> fixture complete (and L1 row count)
  * performance.void_conditions[7] -> no observer switch on in the window
  * performance.void_conditions[8] -> worker environ matches the arm
  * protocol.md §7 / arm_environment_rules -> frozen timed sample count per scenario
  * protocol.md §4.7 -> seats / permits / unknown permits back to zero after the window
"""
from __future__ import annotations

import collections
import glob
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
LEGS = HERE.parent
# r84 per-leg timed sample counts (thresholds.json -> derived_limits.timed_samples_per_leg /
# x1s).  ``samples_timed`` is per leg, so B1 is 60 here (4 legs x 60 = 240 per arm per round is
# the *gate* sample set, not a per-leg number) and X1S is 3,200 per leg.
EXPECTED_SAMPLES = {
    ("F1.select-1", "json-pipeline"): 125,
    ("F1.select-1", "protobuf-pipeline"): 125,
    ("L1.list-20", "json-pipeline"): 125,
    ("B1.batch-20", "json-pipeline"): 60,
    ("H1.content-20mb", "json-cursor"): 20,
    ("X1L.ladder", "json-pipeline"): 200,          # raw.jsonl has 204 rows: +4 concurrency_metrics
    ("W1.insert", "json-pipeline"): 20,
    ("X1S.c8-sustained", "json-pipeline"): 3200,   # raw.jsonl has 4000 rows: +800 warm-up
}


def main() -> int:
    problems = collections.Counter()
    detail = []
    legs = []
    counts = set()
    for path in sorted(glob.glob(str(LEGS / "*/meta.json"))):
        meta = json.loads(pathlib.Path(path).read_text())
        if meta.get("kind") != "performance-leg":
            continue
        legs.append(meta)
        after = ((meta.get("metrics_after") or {}).get("platform") or {})
        expected = EXPECTED_SAMPLES.get((meta["scenario"], meta["protocol"]))
        checks = {
            "status_ok": meta.get("status") == "OK",
            "stop_clean": meta.get("stop_clean") is True,
            "launcher_stop_hmac": (meta.get("launcher_stop") or {}).get("hmac_verified") is True,
            "audit_head_eq_tail": (meta.get("audit_chain") or {}).get("head_equals_tail") is True,
            "audit_no_gap": (meta.get("audit_chain") or {}).get("sequence_gap_count") == 0,
            "audit_no_duplicate": (meta.get("audit_chain") or {}).get(
                "previous_mismatch_count") == 0,
            "fixture_complete": (meta.get("fixture") or {}).get("complete") is True,
            "environ_ok": (meta.get("worker_environ_observed") or {}).get("ok") is True,
            "observers_off": (meta.get("observer_check") or {}).get("clean") is True,
            "seats_after_zero": int(after.get("session_seats") or 0) == 0,
            "permits_after_zero": int(after.get("active_permits") or 0) == 0,
            "unknown_permits_zero": int(after.get("unknown_held_permits") or 0) == 0,
            "durability_v1": (after.get("audit") or {}).get("durability_source")
            == "audit_file_v1",
            "samples_match_frozen": meta.get("samples_timed") == expected,
            # BLK-2: every leg must publish the root raw.jsonl the checker reads, and a leg that
            # also has soak/raw.jsonl must carry the same anchor for both copies.
            "root_raw_present": meta.get("raw_sha256") is not None,
            "raw_anchor_consistent": (meta.get("soak_raw_sha256") is None
                                      or meta.get("raw_sha256") == meta.get("soak_raw_sha256")),
        }
        codes = {str(key): value for key, value in (meta.get("status_counts") or {}).items()}
        checks["no_429"] = "429" not in codes
        checks["no_5xx"] = not any(key.startswith("5") for key in codes)
        checks["no_409"] = "409" not in codes
        outcomes = meta.get("outcome_counts") or {}
        checks["no_outcome_unknown"] = "outcome_unknown" not in outcomes
        for name, value in checks.items():
            if not value:
                problems[name] += 1
                detail.append({"leg": meta["leg_id"], "check": name,
                               "status_counts": codes, "outcome_counts": outcomes,
                               "samples_timed": meta.get("samples_timed"),
                               "expected": expected})
        counts.add(len(checks))
    document = {
        "legs": len(legs),
        "checks_per_leg": sorted(counts),
        "problems": dict(problems),
        "problem_detail": detail,
        "all_ok": not problems,
        "ports": sorted({(meta.get("preflight") or {}).get("port") for meta in legs
                         if (meta.get("preflight") or {}).get("port")}),
        "run_dirs": sorted({meta["leg_id"] + " -> " + str(meta.get("launch", {}).get("command", [""])[-1])
                            for meta in legs if meta.get("launch")}),
    }
    (LEGS / "invariants.json").write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({key: document[key] for key in ("legs", "problems", "all_ok")},
                     ensure_ascii=False))
    return 0 if document["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
