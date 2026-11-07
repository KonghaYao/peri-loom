#!/usr/bin/env python3
"""R77: check one W1 leg against criteria.json's leg_validity list.

Usage: leg_check.py <leg-dir>   -> JSON on stdout (the driver redirects it to leg-validity.json)

The checker only reads evidence files; it never contacts the stack and never
prints the connection file.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

RESPONSE_BYTES_MIN = 240
RESPONSE_BYTES_MAX = 280
TIMED_SAMPLES = 20
BAD_OUTCOMES = {"outcome_unknown", "session_moved", "audit_unavailable", "error",
                "mismatch", "expected_limit", "http_error", "decode_error",
                "transport_error"}
BAD_STATUSES = {429, 502, 503}


def read_leg_txt(path: pathlib.Path) -> dict:
    values = {}
    for line in path.read_text(errors="replace").splitlines():
        if "=" in line:
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip()
    return values


def read_raw(path: pathlib.Path) -> list:
    rows = []
    for line in path.read_text(errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        rows.append(json.loads(line))
    return rows


def load_json(path: pathlib.Path):
    return json.loads(path.read_text())


def observer_is_off(line: str) -> bool:
    match = re.search(r"platform observer ([A-Z_]+): (.*)$", line)
    if not match:
        return False
    value = match.group(2).strip()
    return value in ("unset", "", "0", "PERI_DURABILITY_OBSERVER=0",
                     "PERI_SQL_OPEN_OBSERVER=0", "PERI_COMPLETION_JOURNAL=0")


def main() -> int:
    legdir = pathlib.Path(sys.argv[1])
    violations = []
    notes = {}

    leg = read_leg_txt(legdir / "leg.txt")
    arm = leg.get("arm", "?")
    notes["arm"] = arm
    notes["leg"] = leg.get("leg", "?")
    notes["block"] = leg.get("block", "?")
    notes["order_in_block"] = leg.get("order_in_block", "?")

    raw_path = legdir / "harness-w1-json" / "raw.jsonl"
    rows = read_raw(raw_path) if raw_path.exists() else []
    timed = [r for r in rows if r.get("phase") == "timed"]
    notes["raw_samples"] = len(rows)
    notes["timed_samples"] = len(timed)
    notes["warmup_samples"] = len(rows) - len(timed)

    if len(timed) != TIMED_SAMPLES:
        violations.append("timed_samples=%d != %d" % (len(timed), TIMED_SAMPLES))

    indices = sorted(r.get("sample_index") for r in timed)
    if indices != list(range(1, TIMED_SAMPLES + 1)):
        violations.append("sample_index set is not 1..%d: %s" % (TIMED_SAMPLES, indices))

    bad_status = [r for r in rows if r.get("status") != 200]
    if bad_status:
        violations.append("non-200 samples: %s" % sorted({r.get("status") for r in bad_status}))
    bad_outcome = [r for r in rows if r.get("outcome") != "ok"]
    if bad_outcome:
        violations.append("non-ok outcomes: %s" % sorted({r.get("outcome") for r in bad_outcome}))
    bad_rows_written = [r for r in timed if r.get("rows_written") != 1]
    if bad_rows_written:
        violations.append("timed rows_written != 1 in %d samples" % len(bad_rows_written))
    out_of_band = [r for r in timed
                   if not (RESPONSE_BYTES_MIN <= int(r.get("response_bytes") or 0) <= RESPONSE_BYTES_MAX)]
    if out_of_band:
        violations.append("timed response_bytes outside [%d,%d]: %s" % (
            RESPONSE_BYTES_MIN, RESPONSE_BYTES_MAX,
            sorted({r.get("response_bytes") for r in out_of_band})))
    non_zero_concurrency = [r for r in timed if r.get("concurrency") not in (0, None)]
    if non_zero_concurrency:
        violations.append("timed samples with concurrency != 0")

    status_codes = {r.get("status") for r in rows}
    if status_codes & BAD_STATUSES:
        violations.append("bad HTTP status present: %s" % sorted(status_codes & BAD_STATUSES))
    outcomes = {r.get("outcome") for r in rows}
    if outcomes & BAD_OUTCOMES:
        violations.append("bad outcome present: %s" % sorted(outcomes & BAD_OUTCOMES))

    summary_path = legdir / "harness-w1-json" / "summary.json"
    if summary_path.exists():
        summary = load_json(summary_path)
        fixture = summary.get("fixture") or {}
        notes["fixture_complete"] = fixture.get("complete")
        if fixture.get("complete") is not True:
            violations.append("fixture complete != true")
        checks = fixture.get("checks") or []
        if not all(item.get("ok") for item in checks):
            violations.append("fixture checks failed: %s" % [c for c in checks if not c.get("ok")])
        # Harness warnings are recorded but are not an invalidation condition in
        # criteria.json. A real transport/decode problem already fails the sample
        # checks above; a benign cleanup/snapshot warning must not void a leg.
        notes["harness_warnings"] = summary.get("warnings") or []
        notes["harness_fatal"] = summary.get("fatal") or ""
        if summary.get("fatal"):
            violations.append("harness fatal: %s" % summary["fatal"])
    else:
        violations.append("missing summary.json")

    metrics_path = legdir / "metrics-after.json"
    if metrics_path.exists():
        metrics = load_json(metrics_path)
        for key in ("session_seats", "active_permits", "unknown_held_permits"):
            notes[key] = metrics.get(key)
            if metrics.get(key) != 0:
                violations.append("%s=%r != 0" % (key, metrics.get(key)))
        dropped = (metrics.get("audit") or {}).get("dropped_total")
        notes["audit_dropped_total"] = dropped
        if dropped not in (0, None):
            violations.append("audit.dropped_total=%r != 0" % (dropped,))
    else:
        violations.append("missing metrics-after.json")

    stop_path = legdir / "launcher-stop.json"
    if stop_path.exists():
        stop = load_json(stop_path)
        payload = json.loads(stop.get("payload", "{}"))
        notes["launcher_stop"] = {
            "outcome": payload.get("outcome"),
            "reason": payload.get("reason"),
            "unresolved_operations": payload.get("unresolved_operations"),
        }
        if payload.get("outcome") != "clean":
            violations.append("launcher-stop outcome=%r" % (payload.get("outcome"),))
        if payload.get("reason") != "terminal_proof_written":
            violations.append("launcher-stop reason=%r" % (payload.get("reason"),))
        if payload.get("unresolved_operations") is not False:
            violations.append("launcher-stop unresolved_operations=%r" % (payload.get("unresolved_operations"),))
    else:
        violations.append("missing launcher-stop.json")

    audit_path = legdir / "audit-verify.json"
    if audit_path.exists():
        audit = load_json(audit_path)
        notes["audit"] = {
            "chain_ok": audit.get("chain_ok"),
            "head_matches_tail": audit.get("head_matches_tail"),
            "records": audit.get("records"),
            "errors": audit.get("errors"),
        }
        if audit.get("chain_ok") is not True:
            violations.append("audit chain_ok != true")
        if audit.get("head_matches_tail") is not True:
            violations.append("audit head != tail")
        if audit.get("errors"):
            violations.append("audit verifier errors: %s" % audit.get("errors")[:3])
    else:
        violations.append("missing audit-verify.json")

    binaries_path = legdir / "binaries.txt"
    if binaries_path.exists():
        lines = binaries_path.read_text(errors="replace").splitlines()
        observer_lines = [line for line in lines if line.startswith("platform observer ")]
        notes["observer_lines"] = observer_lines
        if len(observer_lines) != 3 or not all(observer_is_off(line) for line in observer_lines):
            violations.append("observers not all off: %s" % observer_lines)
        worker_env = [line for line in lines if line.startswith("worker pid=")]
        notes["worker_env_lines"] = [
            re.sub(r"^.*env=", "", line).strip() for line in worker_env
        ]
        flag_lines = [line for line in worker_env if "PERI_SESSION_VALIDATION_LOCAL=0" in line]
        side_lines = [line for line in worker_env if "peri-loom-v1-side" in line]
        if arm == "b0":
            if not side_lines or not flag_lines:
                violations.append("b0 arm: PERI_SESSION_VALIDATION_LOCAL=0 not visible on side worker")
        else:
            if any("PERI_SESSION_VALIDATION_LOCAL=0" in line for line in worker_env):
                violations.append("%s arm: kill switch is set unexpectedly" % arm)
    else:
        violations.append("missing binaries.txt")

    for name in ("exit-code-w1.json", "settle-exit-code.json"):
        path = legdir / name
        if not path.exists():
            violations.append("missing %s" % name)
            continue
        code = load_json(path)
        value = code.get("driver", code.get("settle"))
        if value != 0:
            violations.append("%s exit=%r" % (name, value))

    stop_exit_path = legdir / "stop-exit.txt"
    if stop_exit_path.exists():
        value = stop_exit_path.read_text().strip()
        notes["stop_exit"] = value
        if value != "0":
            violations.append("docker stop exit=%s" % value)
    else:
        violations.append("missing stop-exit.txt")

    document = {
        "leg": leg.get("leg", "?"),
        "arm": arm,
        "valid": not violations,
        "violations": violations,
        "notes": notes,
    }
    print(json.dumps(document, indent=2, sort_keys=True))
    return 0 if not violations else 1


if __name__ == "__main__":
    sys.exit(main())
