#!/usr/bin/env python3
"""R77: check one regression-gate leg.

Usage: reg_check.py <leg-dir>

Validates the generic stack/evidence conditions that apply to every reg leg:
all drivers exited 0, fixture complete, metrics settled to zero seats/permits,
zero audit drops, clean launcher stop, continuous audit chain, observers off,
kill switch absent on both arms, stop exit 0 and binary SHA lines present.
Scenario-level numbers (ratios, wire bytes) are reported in notes and judged by
the analysis step, not here.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

DRIVERS = ("b1-json", "b1-pb", "h1-json", "f1-json", "f1-pb", "l1-json", "x1", "c8")


def load(path: pathlib.Path):
    return json.loads(path.read_text())


def main() -> int:
    legdir = pathlib.Path(sys.argv[1])
    violations = []
    notes = {}

    leg = {}
    for line in (legdir / "leg.txt").read_text(errors="replace").splitlines():
        if "=" in line:
            key, _, value = line.partition("=")
            leg[key.strip()] = value.strip()
    notes["arm"] = leg.get("arm")
    notes["leg"] = leg.get("leg")

    exit_codes = {}
    for name in DRIVERS + ("group", "settle"):
        if name == "group":
            path = legdir / "exit-code.json"
        elif name == "settle":
            path = legdir / "settle-exit-code.json"
        else:
            path = legdir / ("exit-code-%s.json" % name)
        if not path.exists():
            violations.append("missing %s" % path.name)
            continue
        value = load(path)
        code = value.get("driver", value.get("group_driver", value.get("settle")))
        exit_codes[name] = code
        if code != 0 and name not in ("x1", "group"):
            violations.append("%s driver exit=%r" % (name, code))
    notes["driver_exit_codes"] = exit_codes

    seed = legdir / "seed.txt"
    if seed.exists():
        text = seed.read_text(errors="replace")
        notes["fixture_ok"] = "verify threads=201 messages=8625 chars=20177069 focus=8625" in text
        if not notes["fixture_ok"]:
            violations.append("fixture verify line missing")
    else:
        violations.append("missing seed.txt")

    metrics_path = legdir / "metrics-after.json"
    if metrics_path.exists():
        metrics = load(metrics_path)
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
        payload = json.loads(load(stop_path).get("payload", "{}"))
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
            violations.append("launcher-stop unresolved=%r" % (payload.get("unresolved_operations"),))
    else:
        violations.append("missing launcher-stop.json")

    audit_path = legdir / "audit-verify.json"
    if audit_path.exists():
        audit = load(audit_path)
        notes["audit"] = {key: audit.get(key) for key in
                          ("chain_ok", "head_matches_tail", "records", "errors")}
        if audit.get("chain_ok") is not True:
            violations.append("audit chain_ok != true")
        if audit.get("head_matches_tail") is not True:
            violations.append("audit head != tail")
        if audit.get("errors"):
            violations.append("audit verifier errors: %s" % audit.get("errors")[:3])
    else:
        violations.append("missing audit-verify.json")

    binaries = legdir / "binaries.txt"
    if binaries.exists():
        lines = binaries.read_text(errors="replace").splitlines()
        observer_lines = [line for line in lines if line.startswith("platform observer ")]
        notes["observer_lines"] = observer_lines
        pattern = re.compile(r"platform observer [A-Z_]+: (unset|)$|platform observer [A-Z_]+: PERI_[A-Z_]+=0$")
        if len(observer_lines) != 3 or not all(pattern.match(line) for line in observer_lines):
            violations.append("observers not all off: %s" % observer_lines)
        worker_env = [line for line in lines if line.startswith("worker pid=")]
        notes["worker_env_lines"] = [re.sub(r"^.*env=", "", line).strip() for line in worker_env]
        if any("PERI_SESSION_VALIDATION_LOCAL=0" in line for line in worker_env):
            violations.append("kill switch unexpectedly set on %s arm" % leg.get("arm"))
        if not any("sha256=" in line for line in lines):
            violations.append("binary sha lines missing")
    else:
        violations.append("missing binaries.txt")

    stop_exit = legdir / "stop-exit.txt"
    if stop_exit.exists():
        value = stop_exit.read_text().strip()
        notes["stop_exit"] = value
        if value != "0":
            violations.append("docker stop exit=%s" % value)
    else:
        violations.append("missing stop-exit.txt")

    # Scenario shape: 5 timed samples per harness scenario, concurrency free.
    for name in ("b1-json", "b1-pb", "h1-json", "f1-json", "f1-pb", "l1-json"):
        raw = legdir / ("harness-%s" % name) / "raw.jsonl"
        if not raw.exists():
            violations.append("missing harness-%s/raw.jsonl" % name)
            continue
        rows = [json.loads(line) for line in raw.read_text().splitlines() if line.strip()]
        timed = [row for row in rows if row.get("phase") == "timed"]
        notes["%s_timed" % name] = len(timed)
        if len(timed) != 5:
            violations.append("%s timed samples=%d != 5" % (name, len(timed)))
        bad = [row for row in rows
               if row.get("status") != 200 or not str(row.get("outcome", "")).startswith("ok")]
        if bad:
            violations.append("%s has non-200/non-ok samples: %s" %
                              (name, sorted({(row.get("status"), row.get("outcome")) for row in bad})))

    x1_summary = legdir / "harness-x1" / "summary.json"
    if x1_summary.exists():
        summary = load(x1_summary)
        levels = {int(item.get("level")): item for item in summary.get("concurrency", [])}
        notes["x1_levels"] = sorted(levels)
        level8 = levels.get(8)
        if level8 is None:
            violations.append("X1 summary has no level 8")
        else:
            notes["x1_c8"] = {key: level8.get(key) for key in
                              ("requests", "status_429", "errors", "verdict",
                               "median_ms", "p95_ms", "p99_ms")}
            if (level8.get("status_429") != 0 or level8.get("errors") != 0
                    or level8.get("verdict") != "PASS"):
                violations.append("X1 c8 is not clean: %r" % notes["x1_c8"])
        notes["x1_other_levels"] = {
            level: {key: item.get(key) for key in
                    ("status_429", "errors", "verdict", "rejection_reasons")}
            for level, item in levels.items() if level != 8}
        # The fixed 500 rps project bucket can be exceeded by the non-gated c16
        # level (100 requests in ~50 ms). R64/R65 recorded the same quota
        # boundary. It is reported, and only voids the leg if the rejection
        # reason is anything other than rate_limit.
        failing = sorted(level for level, item in levels.items()
                         if level != 8 and item.get("verdict") != "PASS")
        notes["x1_failing_levels_outside_gate"] = failing
        for level in failing:
            reasons = levels[level].get("rejection_reasons") or {}
            if set(reasons) - {"rate_limit"}:
                violations.append("X1 level %d failed for non-quota reasons: %r"
                                  % (level, reasons))
        if exit_codes.get("x1") not in (0, None) and not failing:
            violations.append("X1 driver exit=%r without an explained failing level"
                              % exit_codes.get("x1"))
    else:
        violations.append("missing harness-x1/summary.json")

    c8_summary = legdir / "harness-c8" / "summary.json"
    if c8_summary.exists():
        summary = load(c8_summary)
        notes["c8"] = {"timed": summary.get("timed"), "warmup": summary.get("warmup")}
    else:
        violations.append("missing harness-c8/summary.json")

    document = {
        "leg": notes["leg"],
        "arm": notes["arm"],
        "valid": not violations,
        "violations": violations,
        "notes": notes,
    }
    print(json.dumps(document, indent=2, sort_keys=True))
    return 0 if not violations else 1


if __name__ == "__main__":
    sys.exit(main())
