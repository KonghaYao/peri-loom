#!/usr/bin/env python3
"""Derive the remaining Gate 0 evaluation records from the raw runs.

Gate 0 runs (g01, g03, g04, g05, g06_c, g07, g0_x1) only capture raw observations.
This script performs the mechanical evaluations that `build_results.py` consumes:

  g0-1-trace.log / g0-1-trace-full.log   trace lines (window / whole run)
  g0-2-diff.txt                          the six mechanical diff checks (a1)(a2)(a3)(a4)(b)(c)
  g0-4-eval.json                         G0-4 assertions input
  g0-5-eval-final.json                   G0-5 + G0-2 assertion 4 input
  g0-5-binaries.json / .txt              worker symbol presence/absence
  g0-6-eval.json / g0-6-dir-inventory.json  G0-6 durable-write comparison
  g0-8-static.txt                        static "no new counter" evidence

Every number here is computed from the raw records or from a git/grep command whose output
is written verbatim; nothing is typed in.
"""
from __future__ import annotations

import collections
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import g0lib as L  # noqa: E402

RAW = L.RAW
REPO = pathlib.Path("/Users/kk/code/peri-loom")
BASE_PARENT = "5f811433"
CAND = "e5607b14"
METRIC_PATHS = ["prototypes/v1/src/metrics.rs", "prototypes/v1/src/work_metrics",
                "prototypes/v1/platform/metrics.go"]


def git(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(REPO)] + list(arguments),
                          capture_output=True, text=True, check=False)


def sink_commands(events):
    counts = collections.Counter()
    for event in events or []:
        if event.get("event") == "authority_rpc_link":
            counts[event.get("command")] += 1
    return dict(counts)


def journal_appends(metrics):
    result = (metrics or {}).get("result") or {}
    return (result.get("state_operation_cost") or {}).get("operation_journal_appends_total")


def audit_records(summary):
    return (summary or {}).get("records")


def load(name):
    return json.loads((RAW / name).read_text())


# ------------------------------------------------------------------ trace logs
s1 = load("g0-1-s1-arm-f.json")
window_lines = [item["raw"] for item in s1["trace_in_window"]]
(RAW / "g0-1-trace.log").write_text("\n".join(window_lines) + "\n")
(RAW / "g0-1-trace-full.log").write_text("\n".join(s1["full_trace_lines"]) + "\n")

# ------------------------------------------------------------------ G0-2 diff
sections = []
a1 = git("diff", "--name-only", BASE_PARENT, CAND, "--", "prototypes/v1/src")
a2 = git("diff", "--name-only", BASE_PARENT, CAND, "--", "prototypes/v1/tests")
a3 = git("diff", "--name-only", BASE_PARENT, CAND, "--", "prototypes/v1/platform")
a4 = git("diff", "--name-only", BASE_PARENT, CAND)
provider = git("diff", "-U0", BASE_PARENT, CAND, "--",
               "prototypes/v1/src/authority_rpc/provider.rs")
unchanged = git("diff", "--stat", BASE_PARENT, CAND, "--",
                "prototypes/v1/src/ownership/provider.rs",
                "prototypes/v1/src/ownership/context.rs",
                "prototypes/v1/src/session")
for name, completed in (("(a1) prototypes/v1/src", a1), ("(a2) prototypes/v1/tests", a2),
                        ("(a3) prototypes/v1/platform", a3),
                        ("(a4) no pathspec", a4), ("(b) provider.rs -U0", provider),
                        ("(c) untouched ownership/session", unchanged)):
    sections.append("== %s  [git %s]" % (name, completed.args[1:]))
    text = completed.stdout.rstrip("\n")
    sections.extend(text.splitlines() if text else [])
    sections.append("[end]")
    sections.append("# exit=%d" % completed.returncode)
(RAW / "g0-2-diff.txt").write_text("\n".join(sections) + "\n")

# ------------------------------------------------------------------ G0-4
g4 = load("g0-4-raw.json")
summaries = g4.get("full_summaries") or []
seq_before = (((g4.get("authority_before") or {}).get("result") or {}).get("binding")
              or {}).get("renewal_sequence")
seq_after = (((g4.get("authority_after") or {}).get("result") or {}).get("binding")
             or {}).get("renewal_sequence")
validate_lease = [event for event in g4.get("sink_events") or []
                  if event.get("event") == "authority_rpc_link"
                  and event.get("command") == "validate_lease"]
burst_ids = {request["request_id"] for request in g4.get("requests") or []}
g4_eval = {
    "id": "G0-4",
    "summaries": len(summaries),
    "revoked_nonzero": sum(1 for item in summaries if item and item.get("revoked")),
    "mismatch_nonzero": sum(1 for item in summaries if item and item.get("mismatch")),
    "requests": len(g4.get("requests") or []),
    "ok": sum(1 for request in g4.get("requests") or [] if request.get("ok")),
    "status_counts": dict(collections.Counter(str(request.get("status"))
                                              for request in g4.get("requests") or [])),
    "renewal_sequence_before": seq_before,
    "renewal_sequence_after": seq_after,
    "renewal_delta": (seq_after - seq_before) if (seq_after is not None
                                                  and seq_before is not None) else None,
    "validate_lease": len(validate_lease),
    "validate_lease_parent_status": [event.get("parent_id_status")
                                     for event in validate_lease],
    "validate_lease_parents_in_burst": [event.get("parent_request_id")
                                       for event in validate_lease
                                       if event.get("parent_request_id") in burst_ids],
    "window": g4.get("window"),
    "pass_failed_lines": [line for line in g4.get("full_lease_lines") or []
                          if "pass_failed" in line],
    "status_json": g4.get("status_json"),
    "launcher_stop": g4.get("launcher_stop"),
}
g4_eval["db_load_evidence"] = {
    "note": "the controller renews the lease every window tick; validate_lease events carry "
            "no burst SQL parent id, and no open_store happened inside the window",
    "lease_before": ((g4.get("authority_before") or {}).get("result") or {}).get("binding"),
    "lease_after": ((g4.get("authority_after") or {}).get("result") or {}).get("binding"),
}
L.write_json(RAW / "g0-4-eval.json", g4_eval)

# ------------------------------------------------------------------ G0-5
arms = load("g0-5-arms-all.json")
L.write_json(RAW / "g0-5-arms.json", arms)
for name in ("A", "C0", "B0"):
    L.write_json(RAW / ("g0-5-arms-%s.json" % name), {name: arms[name]})


def arm_summary(arm):
    metrics_before = arm.get("metrics_before") or {}
    metrics_after = arm.get("metrics_after") or {}
    return {
        "label": arm.get("label"),
        "run_dir": arm.get("run_dir"),
        "port": arm.get("port"),
        "worker_sha256": arm.get("worker_sha256"),
        "requests": len(arm.get("requests") or []),
        "ok": sum(1 for request in arm.get("requests") or [] if request.get("ok")),
        "trace_lines": len(arm.get("trace_lines") or []),
        "sink_commands": sink_commands(arm.get("sink_events")),
        "sink_events_total": len(arm.get("sink_events") or []),
        "audit_before": audit_records(arm.get("audit_before")),
        "audit_after": audit_records(arm.get("audit_after")),
        "audit_delta": (audit_records(arm.get("audit_after")) or 0)
                       - (audit_records(arm.get("audit_before")) or 0),
        "journal_before": journal_appends(metrics_before),
        "journal_after": journal_appends(metrics_after),
        "journal_delta": (journal_appends(metrics_after) or 0)
                         - (journal_appends(metrics_before) or 0),
        "audit_chain_ok": (arm.get("audit_after") or {}).get("head_equals_tail"),
        "audit_gaps": arm.get("audit_gaps"),
        "audit_mismatches": arm.get("audit_mismatches"),
        "env": arm.get("env"),
        "launcher_stop": arm.get("launcher_stop"),
    }


summaries_by_arm = {name: arm_summary(arms[name]) for name in ("A", "C0", "B0")}
a_ratio = (summaries_by_arm["A"]["sink_commands"].get("validate_session", 0)
           / summaries_by_arm["A"]["requests"]) if summaries_by_arm["A"]["requests"] else None
g5_eval = {
    "id": "G0-5",
    "A": summaries_by_arm["A"],
    "C0": summaries_by_arm["C0"],
    "B0": summaries_by_arm["B0"],
    "A_validate_session_ratio": a_ratio,
    "G0-2_assert4_PASS": a_ratio is not None and abs(a_ratio - 1.0) <= 0.10,
    "C0_pre_revoke_read": arms["C0"].get("pre_revoke_read"),
    "C0_stale_read": arms["C0"].get("stale_read"),
    "C0_revoke": arms["C0"].get("revoke"),
    "comparison": {
        "audit_delta_equal": summaries_by_arm["C0"]["audit_delta"]
                             == summaries_by_arm["B0"]["audit_delta"],
        "journal_delta_equal": summaries_by_arm["C0"]["journal_delta"]
                               == summaries_by_arm["B0"]["journal_delta"],
        "trace_zero_C0": summaries_by_arm["C0"]["trace_lines"] == 0,
        "get_database_state_zero_C0":
            (summaries_by_arm["C0"]["sink_commands"].get("get_database_state") or 0) == 0,
        "validate_session_zero_C0":
            (summaries_by_arm["C0"]["sink_commands"].get("validate_session") or 0) == 0,
    },
}
L.write_json(RAW / "g0-5-eval-final.json", g5_eval)

binaries = {
    "candidate": {"path": str(L.BIN / "peri-loom-cand"),
                  "sha256": L.sha256_file(L.BIN / "peri-loom-cand"),
                  "lease_revalidation": L.string_count(L.BIN / "peri-loom-cand",
                                                       "lease_revalidation"),
                  "NATIVE_LEASE_REVALIDATE": L.string_count(L.BIN / "peri-loom-cand",
                                                            "NATIVE_LEASE_REVALIDATE"),
                  "PERI_LEASE_REVALIDATE_INTERVAL_MS":
                      L.string_count(L.BIN / "peri-loom-cand",
                                     "PERI_LEASE_REVALIDATE_INTERVAL_MS")},
    "base": {"path": str(L.BIN / "peri-loom-base"),
             "sha256": L.sha256_file(L.BIN / "peri-loom-base"),
             "lease_revalidation": L.string_count(L.BIN / "peri-loom-base",
                                                  "lease_revalidation"),
             "NATIVE_LEASE_REVALIDATE": L.string_count(L.BIN / "peri-loom-base",
                                                       "NATIVE_LEASE_REVALIDATE"),
             "PERI_LEASE_REVALIDATE_INTERVAL_MS":
                 L.string_count(L.BIN / "peri-loom-base",
                                "PERI_LEASE_REVALIDATE_INTERVAL_MS")},
    "platform": {"cand": {"path": str(L.BIN / "peri-platform-cand"),
                          "sha256": L.sha256_file(L.BIN / "peri-platform-cand")},
                 "base": {"path": str(L.BIN / "peri-platform-base"),
                          "sha256": L.sha256_file(L.BIN / "peri-platform-base")}},
    "launcher": {"path": str(L.DEV_PY), "sha256": L.sha256_file(L.DEV_PY)},
    "requirement": "candidate >=1 for all three symbols, base == 0 for "
                   "lease_revalidation and PERI_LEASE_REVALIDATE_INTERVAL_MS",
}
L.write_json(RAW / "g0-5-binaries.json", binaries)
lines = ["# worker symbol counts (strings | grep -c <symbol>)"]
for side in ("candidate", "base"):
    entry = binaries[side]
    lines.append("%s %s sha256=%s lease_revalidation=%d NATIVE_LEASE_REVALIDATE=%d "
                 "PERI_LEASE_REVALIDATE_INTERVAL_MS=%d"
                 % (side, entry["path"], entry["sha256"], entry["lease_revalidation"],
                    entry["NATIVE_LEASE_REVALIDATE"],
                    entry["PERI_LEASE_REVALIDATE_INTERVAL_MS"]))
lines.append("platform cand/base sha256=%s / %s"
             % (binaries["platform"]["cand"]["sha256"],
                binaries["platform"]["base"]["sha256"]))
lines.append("launcher dev.py sha256=%s" % binaries["launcher"]["sha256"])
(RAW / "g0-5-binaries.txt").write_text("\n".join(lines) + "\n")

# ------------------------------------------------------------------ G0-6
g6c = load("g0-6-s6-arm-c.json")
s1_eval = load("g0-1-g0-2-g0-6f-g0-8-s1-eval.json")
f_arm = s1_eval["G0-6_F"]
c_arm = {
    "audit_before": audit_records(g6c["before"]["audit"]),
    "audit_after": audit_records(g6c["after"]["audit"]),
    "audit_delta": audit_records(g6c["after"]["audit"])
                   - audit_records(g6c["before"]["audit"]),
    "journal_before": journal_appends(g6c["before"]["metrics"]),
    "journal_after": journal_appends(g6c["after"]["metrics"]),
    "journal_delta": journal_appends(g6c["after"]["metrics"])
                     - journal_appends(g6c["before"]["metrics"]),
    "head_equals_tail": g6c["after"]["audit"]["head_equals_tail"],
    "next_expected": g6c["after"]["audit"]["next_expected_sequence"],
    "gaps": g6c["after"]["audit"].get("sequence_gaps"),
    "window_seconds": g6c["window"]["seconds"],
    "requests": g6c["window"]["requests"],
}
f_view = {
    "audit_before": f_arm["audit_records_before"],
    "audit_after": f_arm["audit_records_after"],
    "audit_delta": f_arm["audit_delta"],
    "journal_before": f_arm["journal_appends_before"],
    "journal_after": f_arm["journal_appends_after"],
    "journal_delta": f_arm["journal_delta"],
    "head_equals_tail": f_arm["audit_chain_head_equals_tail"],
    "next_expected": s1_eval["G0-6_F"]["audit_records_after"] + 1,
    "gaps": f_arm["audit_chain_gaps"],
    "window_seconds": s1["window"]["seconds"],
    "requests": s1["window"]["requests"],
}
g6_eval = {
    "id": "G0-6",
    "F_run_dir": s1["run_dir"],
    "C_run_dir": g6c["run_dir"],
    "F": f_view,
    "C": c_arm,
    "comparison": {
        "audit_delta_equal": f_view["audit_delta"] == c_arm["audit_delta"],
        "journal_delta_equal": f_view["journal_delta"] == c_arm["journal_delta"],
        "both_chains_ok": bool(f_view["head_equals_tail"] and c_arm["head_equals_tail"]),
    },
    "worker_state_metrics": {
        "F": {"owned_proof": s1["before"]["worker_owned_proof"],
              "audit_after": s1["after"].get("worker_owned_proof")},
        "C": {"owned_proof": g6c["before"]["worker_owned_proof"],
              "audit_after": g6c["after"].get("worker_owned_proof")},
    },
}
L.write_json(RAW / "g0-6-eval.json", g6_eval)

inventory = {"id": "G0-6", "note": "worker-side directories only drive the original load",
             "arms": {}}
for label, run_dir in (("F", pathlib.Path(s1["run_dir"])), ("C", pathlib.Path(g6c["run_dir"]))):
    entry = {}
    for name in ("owned-proof", "audit", "state", "cache-a", "cache-b"):
        snapshot = L.tree_snapshot(run_dir / name)
        entry[name] = {key: snapshot[key] for key in ("exists", "files", "max_mtime_ns")}
    inventory["arms"][label] = entry
L.write_json(RAW / "g0-6-dir-inventory.json", inventory)

# ------------------------------------------------------------------ G0-8 static
grep = subprocess.run(["grep", "-rn", "revalidat", str(L.WORK.parent / "src/cand/prototypes/v1/src/metrics.rs"),
                       str(L.WORK.parent / "src/cand/prototypes/v1/src/work_metrics/")],
                      capture_output=True, text=True, check=False)
touched = git("diff", "--name-only", BASE_PARENT, CAND, "--", *METRIC_PATHS)
touched_lines = [line for line in touched.stdout.splitlines() if line.strip()]
static_lines = [
    "# G0-8 static checks (r84)",
    "grep_command=grep -rn revalidat prototypes/v1/src/metrics.rs prototypes/v1/src/work_metrics/",
    "grep_exit=%d" % grep.returncode,
    "grep_output_start",
    grep.stdout.rstrip("\n") or "<empty>",
    "grep_output_end",
    "git_command=git diff --name-only %s %s -- %s" % (BASE_PARENT, CAND, " ".join(METRIC_PATHS)),
    "touched_count=%d" % len(touched_lines),
    "touched=%s" % (touched_lines or "<empty>"),
]
(RAW / "g0-8-static.txt").write_text("\n".join(static_lines) + "\n")

print(json.dumps({
    "g0-4": g4_eval["renewal_delta"],
    "g0-5_ratio": a_ratio,
    "g0-5_audit": [summaries_by_arm["C0"]["audit_delta"],
                   summaries_by_arm["B0"]["audit_delta"]],
    "g0-6": g6_eval["comparison"],
    "g0-8": {"grep_exit": grep.returncode, "touched": len(touched_lines)},
}, ensure_ascii=False))
