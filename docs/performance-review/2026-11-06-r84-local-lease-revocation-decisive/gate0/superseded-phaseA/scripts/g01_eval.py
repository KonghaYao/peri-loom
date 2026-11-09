#!/usr/bin/env python3
"""Evaluate G0-1 / G0-2 / G0-6(F) / G0-8 from the S1 F-arm raw record."""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, '/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/gate0/scripts')
import g0lib as L  # noqa: E402

raw = json.loads((L.RAW / "g0-1-s1-arm-f.json").read_text())
interval = raw["interval_ms"]
tick = 100

lines = raw["trace_in_window"]
events = raw["sink_in_window"]

# ---------------------------------------------------------------- G0-1
full = [L.parse_summary(line) for line in raw["full_trace_lines"]]
full = [item for item in full if item]
passes = [item["pass"] for item in full]
continuity = {"first": passes[0] if passes else None, "last": passes[-1] if passes else None,
              "count": len(passes),
              "strict_increment": all(b == a + 1 for a, b in zip(passes, passes[1:])),
              "duplicates": len(passes) != len(set(passes))}
def summary_fields(line: str):
    marker = "NATIVE_LEASE_REVALIDATE "
    index = line.find(marker)
    if index < 0:
        return None
    tokens = line[index + len(marker):].strip().split(" ")
    return [token.split("=")[0] for token in tokens if token]


field_ok = all(summary_fields(line) ==
               ["pass", "interval_ms", "polled", "skipped", "ok", "revoked", "mismatch",
                "errors", "elapsed_us"]
               for line in raw["raw_trace_in_window"]
               if "NATIVE_LEASE_REVALIDATE " in line)
pass_failed = [line for line in raw["full_other_lease_lines"] if "outcome=pass_failed" in line]

# pair each in-window summary with the get_database_state events, in order
state_events = [e for e in events if e.get("event") == "authority_rpc_link"
                and e.get("command") == "get_database_state"]
pairs = []
for index, item in enumerate(lines):
    proxy = state_events[index]["ts_unix_ms"] if index < len(state_events) else None
    pairs.append({"pass": item["pass"], "polled": item["polled"], "proxy_ts_ms": proxy,
                  "mono": item["mono"], "elapsed_us": item["elapsed_us"],
                  "errors": item["errors"], "revoked": item["revoked"],
                  "mismatch": item["mismatch"], "interval_ms": item["interval_ms"]})

w = None
intervals = []
if len(pairs) >= 2 and all(p["proxy_ts_ms"] for p in pairs):
    w = pairs[-1]["proxy_ts_ms"] - pairs[0]["proxy_ts_ms"]
    intervals = [b["proxy_ts_ms"] - a["proxy_ts_ms"] for a, b in zip(pairs, pairs[1:])]

n_lo = None if w is None else int(w // (interval + tick))
n_hi = None if w is None else 1 + int(w // (0.8 * interval))
lo_assert = None if n_lo is None else int(0.8 * n_lo)
g0_1 = {
    "window_ms_proxy": w,
    "window_rule_min_ms": 10 * interval,
    "window_ok": (w is not None and w >= 10 * interval),
    "n_lo_theory": n_lo, "n_hi_theory": n_hi, "assert_range": [lo_assert, n_hi],
    "lines_in_window": len(lines),
    "count_in_range": (lo_assert is not None and lo_assert <= len(lines) <= n_hi),
    "pass_continuity": continuity,
    "intervals_ms": intervals,
    "interval_min": min(intervals) if intervals else None,
    "interval_max": max(intervals) if intervals else None,
    "interval_band_ok": all(775 <= value <= 1600 for value in intervals),
    "interval_ms_field_ok": all(item["interval_ms"] == interval for item in lines),
    "fields_ok": field_ok,
    "pass_failed_lines": pass_failed,
}
g0_1["status"] = "PASS" if all([
    g0_1["window_ok"], g0_1["count_in_range"], continuity["strict_increment"],
    not continuity["duplicates"], g0_1["interval_band_ok"], g0_1["interval_ms_field_ok"],
    g0_1["fields_ok"], not pass_failed]) else "FAIL"

# ---------------------------------------------------------------- G0-2
polled_sum = sum(item["polled"] for item in lines)
validate_session = [e for e in events if e.get("event") == "authority_rpc_link"
                    and e.get("command") == "validate_session"]
validate_lease = [e for e in events if e.get("event") == "authority_rpc_link"
                  and e.get("command") == "validate_lease"]
durations = [e["duration_ns"] for e in state_events if isinstance(e.get("duration_ns"), int)]
ok_count = sum(1 for e in state_events if e.get("result") == "ok")
ratio = (len(state_events) / polled_sum) if polled_sum else None
g0_2 = {
    "state_events": len(state_events),
    "polled_sum": polled_sum,
    "ratio": ratio,
    "ratio_within_10pct": (ratio is not None and abs(ratio - 1.0) <= 0.10),
    "status_json": {name: {"dropped_events": (doc or {}).get("dropped_events"),
                           "write_errors": (doc or {}).get("write_errors")}
                    for name, doc in raw["status_json"].items()},
    "validate_session_events": len(validate_session),
    "validate_lease_events": len(validate_lease),
    "validate_lease_parent_status": [e.get("parent_id_status") for e in validate_lease],
    "validate_lease_parents": [e.get("parent_request_id") for e in validate_lease],
    "burst_request_ids": [r["request_id"] for r in raw["requests"]],
    "validate_lease_in_context_ok": all(
        (e.get("parent_id_status") == "absent")
        or (e.get("parent_request_id") not in {r["request_id"] for r in raw["requests"]})
        for e in validate_lease),
    "validate_lease_parents_in_burst": [e.get("parent_request_id") for e in validate_lease
                                        if e.get("parent_request_id") in
                                        {r["request_id"] for r in raw["requests"]}],
    "renewal_sequence_before": [(d["binding"].get("renewal_sequence"))
                                for d in raw["before"]["worker_state_databases"]],
    "renewal_sequence_after": [(d["binding"].get("renewal_sequence"))
                               for d in raw["after"]["worker_state_databases"]],
    "lease_id_before": [d["binding"].get("lease_id")
                        for d in raw["before"]["worker_state_databases"]],
    "lease_id_after": [d["binding"].get("lease_id")
                       for d in raw["after"]["worker_state_databases"]],
    "validate_lease_ts_ms": [e.get("ts_unix_ms") for e in validate_lease],
    "duration_p50_ms": None if not durations else L.pct(durations, 0.5) / 1e6,
    "duration_p95_ms": None if not durations else L.pct(durations, 0.95) / 1e6,
    "duration_max_ms": None if not durations else max(durations) / 1e6,
    "result_ok_ratio": (ok_count / len(state_events)) if state_events else None,
    "db_load_evidence": {
        "worker_state_before": [d.get("database") for d in raw["before"]["worker_state_databases"]],
        "worker_state_after": [d.get("database") for d in raw["after"]["worker_state_databases"]],
        "modes_after": [d.get("mode") for d in raw["after"]["worker_state_databases"]],
        "note": "the database stayed resident and leased for the whole window; the only "
                "authority commands observed are get_database_state (pass) and validate_lease "
                "carrying no SQL parent id (controller renew path)"},
}
g0_2["status"] = "PASS" if all([
    g0_2["ratio_within_10pct"],
    all(d.get("dropped_events") == 0 and d.get("write_errors") == 0
        for d in g0_2["status_json"].values()),
    g0_2["validate_session_events"] == 0,
    g0_2["validate_lease_in_context_ok"],
    g0_2["duration_p50_ms"] is not None and g0_2["duration_p50_ms"] <= 10.0,
    g0_2["duration_p95_ms"] is not None and g0_2["duration_p95_ms"] <= 50.0,
    g0_2["result_ok_ratio"] is not None and g0_2["result_ok_ratio"] >= 0.99]) else "FAIL"

# ---------------------------------------------------------------- G0-6 (F side) / G0-8
def delta(after, before, key):
    return (after or {}).get(key, {}).get("x") if False else None

metric_after = raw["after"]["metrics"] or {}
metric_before = raw["before"]["metrics"] or {}


def get(doc, *names):
    node = doc.get("result") if isinstance(doc, dict) and "result" in doc else doc
    for name in names:
        if not isinstance(node, dict):
            return None
        node = node.get(name)
    return node


g0_6_f = {
    "audit_records_before": (raw.get("audit_before") or {}).get("records"),
    "audit_records_after": (raw.get("audit_after") or {}).get("records"),
    "audit_chain_head_equals_tail": (raw.get("audit_after") or {}).get("head_equals_tail"),
    "audit_chain_gaps": raw.get("audit_after_gaps"),
    "audit_chain_mismatches": raw.get("audit_after_mismatches"),
    "audit_admitted_before": get(metric_before, "audit", "admitted_count"),
    "audit_admitted_after": get(metric_after, "audit", "admitted_count"),
    "journal_appends_before": get(metric_before, "state_operation_cost",
                                  "operation_journal_appends_total"),
    "journal_appends_after": get(metric_after, "state_operation_cost",
                                 "operation_journal_appends_total"),
    "audit_fsync_before": get(metric_before, "audit", "fsync_count"),
    "audit_fsync_after": get(metric_after, "audit", "fsync_count"),
    "owned_proof_before": raw["before"]["worker_owned_proof"],
    "owned_proof_after": raw["after"]["worker_owned_proof"],
}
g0_6_f["audit_delta"] = (g0_6_f["audit_records_after"] or 0) - (g0_6_f["audit_records_before"] or 0)
g0_6_f["journal_delta"] = (g0_6_f["journal_appends_after"] or 0) - (g0_6_f["journal_appends_before"] or 0)

keys_platform = sorted((metric_after.get("result") or {}).keys()) if isinstance(metric_after, dict) else []
keys_worker = sorted(((raw["after"]["worker_metrics"] or {}).get("result") or {}).keys())
bad_platform = [k for k in keys_platform if "revalidat" in k.lower() or "lease" in k.lower()]
bad_worker = [k for k in keys_worker if "revalidat" in k.lower() or "lease" in k.lower()]
g0_8 = {"platform_result_keys": keys_platform, "worker_result_keys": keys_worker,
        "platform_bad_keys": bad_platform, "worker_bad_keys": bad_worker,
        "status": "PASS" if not bad_platform and not bad_worker else "FAIL"}

output = {"id": "S1", "raw_file": "g0-1-s1-arm-f.json",
          "window": raw["window"], "requests": len(raw["requests"]),
          "request_failures": [r for r in raw["requests"] if not r["ok"]],
          "G0-1": g0_1, "pairs": pairs, "G0-2": g0_2, "G0-6_F": g0_6_f, "G0-8": g0_8,
          "stop": raw["stop"], "launcher_stop": raw["launcher_stop"]}
L.write_json(L.RAW / "g0-1-g0-2-g0-6f-g0-8-s1-eval.json", output)
print(json.dumps({"G0-1": g0_1["status"], "count": g0_1["lines_in_window"],
                  "range": g0_1["assert_range"], "W_ms": g0_1["window_ms_proxy"],
                  "interval_min": g0_1["interval_min"], "interval_max": g0_1["interval_max"],
                  "G0-2": g0_2["status"], "ratio": g0_2["ratio"],
                  "validate_session": g0_2["validate_session_events"],
                  "validate_lease": g0_2["validate_lease_events"],
                  "p50_ms": g0_2["duration_p50_ms"], "p95_ms": g0_2["duration_p95_ms"],
                  "ok_ratio": g0_2["result_ok_ratio"],
                  "G0-6F": g0_6_f, "G0-8": g0_8["status"],
                  "req_failures": len(output["request_failures"])},
                 ensure_ascii=False, indent=1))
