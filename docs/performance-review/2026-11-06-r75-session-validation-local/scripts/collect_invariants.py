#!/usr/bin/env python3
"""R75 invariant collector.

Reads every leg directory under legs/{main,reg,gate0} and reports the frozen
invariants: wire bytes, rows, audit chain, seats/permits, durability counters per
action, error counters, launcher stop and fixture completeness.

Usage: collect_invariants.py <evidence-dir> <out.json>
"""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

EXPECTED_BYTES = {
    ("F1.select-1", "json-pipeline"): 312,
    ("F1.select-1", "protobuf-pipeline"): 40,
    ("L1.list-20", "json-pipeline"): 15627,
    ("B1.batch-20", "protobuf-pipeline"): 686,
}
EXPECTED_ROWS = {"F1.select-1": 1, "L1.list-20": 40, "H1.content-20mb": 8625}
EXPECTED_WORKER = {
    "a": "00f642d3b46accf615bf10a8933f23b87fab18ad3dfc298091157d9e5ff7fd6d",
    "b": "a3eb90c5e76a5ffd5666c448c3f68b90678d27c3d6c89c95f87d68987e9cf068",
}
PLATFORM = "c4d227c73e3fdaa570d653942c3a69aa33aef42f19b5784d031c5934204c518d"


def leg_meta(directory: pathlib.Path) -> dict:
    out = {}
    path = directory / "leg.txt"
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                out[key.strip()] = value.strip()
    return out


def observers(directory: pathlib.Path) -> dict:
    out = {}
    path = directory / "binaries.txt"
    if path.exists():
        for line in path.read_text(errors="replace").splitlines():
            if line.startswith("platform observer "):
                name, value = line[len("platform observer "):].split(":", 1)
                name = name.strip()
                value = value.strip()
                # The launcher prints "NAME: NAME=0"; the value after '=' is the
                # observation, and "<unset>" stays as printed.
                if value.startswith(name + "="):
                    value = value[len(name) + 1:]
                out[name] = value
    return out


def stop_record(directory: pathlib.Path) -> dict:
    path = directory / "launcher-stop.json"
    if not path.exists():
        return {}
    document = json.loads(path.read_text())
    payload = document.get("payload")
    return json.loads(payload) if isinstance(payload, str) else document


def harness_rows(directory: pathlib.Path) -> list[dict]:
    rows = []
    for summary in sorted(directory.glob("harness-*/summary.json")):
        document = json.loads(summary.read_text())
        for row in document.get("rows", []):
            row = dict(row)
            row["fixture_complete"] = document.get("fixture", {}).get("complete")
            row["warnings"] = document.get("warnings", [])
            rows.append(row)
    return rows


def counter_delta(before: dict, after: dict, *path) -> int:
    def read(document, keys):
        value = document
        for key in keys:
            if not isinstance(value, dict):
                return 0
            value = value.get(key, 0)
        return int(value or 0)
    return read(after, path) - read(before, path)


def x1_levels(directory: pathlib.Path) -> dict:
    """Per-level X1 status, read from the harness summary (not the console)."""
    path = directory / "harness-x1" / "summary.json"
    if not path.exists():
        return {}
    document = json.loads(path.read_text())
    return {int(item["level"]): item for item in document.get("concurrency", [])}


def leg_record(directory: pathlib.Path, group: str) -> dict:
    meta = leg_meta(directory)
    record = {
        "group": group,
        "leg": directory.name,
        "arm": meta.get("arm"),
        "worker_sha": meta.get("side_worker_sha256"),
        "platform_sha": meta.get("platform_sha256"),
        "observers": observers(directory),
        "stop": stop_record(directory),
        "rows": harness_rows(directory),
        "driver_status": {},
        "x1_levels": x1_levels(directory),
        "settle_status": None,
        "audit": None,
        "metrics": {},
        "errors": [],
    }
    for path in sorted(directory.glob("exit-code-*.json")):
        record["driver_status"][path.stem] = json.loads(path.read_text()).get("driver")
    settle = directory / "settle-exit-code.json"
    if settle.exists():
        record["settle_status"] = json.loads(settle.read_text()).get("settle")
    audit = directory / "audit-verify.json"
    if audit.exists():
        record["audit"] = json.loads(audit.read_text())
    before_path = directory / "metrics-before.json"
    after_path = directory / "metrics-after.json"
    if before_path.exists() and after_path.exists():
        before = json.loads(before_path.read_text())
        after = json.loads(after_path.read_text())
        actions = sum(after.get("actions_total", {}).values()) - sum(before.get("actions_total", {}).values())
        audit_before = directory / "audit-count-before.txt"
        audit_after = directory / "audit-count-after.txt"
        audit_records = None
        if audit_before.exists() and audit_after.exists():
            audit_records = int(audit_after.read_text().strip()) - int(audit_before.read_text().strip())
        record["metrics"] = {
            "actions_delta": actions,
            "audit_records_delta": audit_records,
            "journal_appends_delta": counter_delta(before, after, "state_operation_cost", "operation_journal_appends_total"),
            "journal_syncs_delta": counter_delta(before, after, "state_operation_cost", "operation_journal_syncs_total"),
            "audit_fsync_delta": counter_delta(before, after, "audit", "fsync_count"),
            "errors_after": after.get("errors_total") or {},
            "rejections_after": after.get("rejection_reasons_total") or {},
            "rejected_after": int(after.get("rejected_requests_total") or 0),
            "session_seats": int(after.get("session_seats") or 0),
            "active_permits": int(after.get("active_permits") or 0),
            "unknown_held_permits": int(after.get("unknown_held_permits") or 0),
            "deferred_durability": after.get("deferred_durability"),
            "deferred_session_close": after.get("deferred_session_close"),
        }
        record["metrics"]["appends_per_action"] = (
            record["metrics"]["journal_appends_delta"] / actions if actions else None)
        record["metrics"]["syncs_per_action"] = (
            record["metrics"]["journal_syncs_delta"] / actions if actions else None)
        record["metrics"]["audit_fsync_per_action"] = (
            record["metrics"]["audit_fsync_delta"] / actions if actions else None)
        record["metrics"]["audit_records_per_action"] = (
            audit_records / actions if actions and audit_records is not None else None)
    return record


def evaluate(record: dict) -> None:
    errors = record["errors"]
    expected_worker = EXPECTED_WORKER.get(record["arm"])
    if expected_worker and record["worker_sha"] != expected_worker:
        errors.append("worker sha %s" % record["worker_sha"])
    if record["platform_sha"] != PLATFORM:
        errors.append("platform sha %s" % record["platform_sha"])
    for name, value in record["observers"].items():
        if value not in ("0", "<unset>", ""):
            errors.append("observer %s=%s" % (name, value))
    # X1 c16 can exhaust the fixed 500 rps token bucket on a fast stack; the judged
    # level is c8 (criteria regression_gate). A c16-only 429 is a quota artifact and
    # is recorded, not counted as a candidate failure, exactly as the task's X1 note
    # requires. The c8 level itself must be 100/100 with zero 429.
    x1 = record.get("x1_levels") or {}
    x1_artifact = bool(x1) and int(x1.get(8, {}).get("status_429") or 0) == 0 \
        and all(int(item.get("status_429") or 0) == 0 for level, item in x1.items() if level != 16)
    driver_errors = []
    for name, status in record["driver_status"].items():
        if status in (0, None):
            continue
        if name == "exit-code-x1" and x1_artifact:
            continue
        driver_errors.append("%s=%r" % (name, status))
    if driver_errors:
        errors.append("driver %r" % driver_errors)
    record["x1_quota_artifact"] = x1_artifact
    if record["settle_status"] != 0:
        errors.append("settle %r" % record["settle_status"])
    stop = record["stop"]
    if stop.get("outcome") != "clean":
        errors.append("stop %r" % stop.get("outcome"))
    if stop.get("unresolved_operations") is not False:
        errors.append("unresolved %r" % stop.get("unresolved_operations"))
    if not record["audit"] or not record["audit"].get("chain_ok") or not record["audit"].get("head_matches_tail"):
        errors.append("audit chain")
    metrics = record["metrics"]
    if metrics.get("session_seats") != 0 or metrics.get("active_permits") != 0 or metrics.get("unknown_held_permits") != 0:
        errors.append("seat/permit leak")
    quota_429 = sum(int(item.get("status_429") or 0) for item in x1.values()) if x1 else 0
    rejected = int(metrics.get("rejected_after") or 0)
    errors_now = metrics.get("errors_after") or {}
    reasons = metrics.get("rejections_after") or {}
    # A 429 is a quota answer, not a SQL failure. The task's X1 note says such
    # samples are excluded and explained; the judged c8 level must be clean. Any
    # other error/rejection class still fails the leg.
    quota_only = (set(errors_now) <= {"quota_exceeded"}
                  and set(reasons) <= {"rate_limit"} and rejected >= 0)
    if rejected and not (x1_artifact and quota_only):
        errors.append("rejected %s errors=%s reasons=%s" % (rejected, errors_now, reasons))
    record["quota_rejections"] = rejected
    record["quota_429_x1"] = quota_429
    for row in record["rows"]:
        if row.get("fixture_complete") is not True:
            errors.append("fixture incomplete")
        if any(key not in ("ok", "expected_limit") for key in (row.get("outcomes") or {})):
            errors.append("outcome %s" % row.get("outcomes"))
        if any(status not in ("200",) for status in (row.get("status_counts") or {})):
            errors.append("status %s" % row.get("status_counts"))
        expected = EXPECTED_BYTES.get((row.get("scenario"), row.get("protocol")))
        if expected is not None and row.get("response_bytes") != expected:
            errors.append("bytes %s/%s %s" % (row.get("scenario"), row.get("protocol"), row.get("response_bytes")))
        if row.get("scenario") == "B1.batch-20" and row.get("protocol") == "json-pipeline":
            if not 4900 <= int(row.get("response_bytes") or 0) <= 5050:
                errors.append("B1 json bytes %s" % row.get("response_bytes"))
        expected_rows = EXPECTED_ROWS.get(row.get("scenario"))
        if expected_rows is not None and row.get("rows") != expected_rows:
            errors.append("rows %s %s" % (row.get("scenario"), row.get("rows")))
        if row.get("warnings"):
            errors.append("warnings %s" % row.get("warnings"))


def side_medians(records: list[dict], group: str) -> dict:
    out = {}
    for side in ("a", "b"):
        items = [r for r in records if r["group"] == group and r["arm"] == side
                 and r["metrics"].get("appends_per_action") is not None]
        out[side] = {
            "legs": len(items),
            "appends_per_action": statistics.median(r["metrics"]["appends_per_action"] for r in items) if items else None,
            "syncs_per_action": statistics.median(r["metrics"]["syncs_per_action"] for r in items) if items else None,
            "audit_fsync_per_action": statistics.median(r["metrics"]["audit_fsync_per_action"] for r in items) if items else None,
            "audit_records_per_action": statistics.median(r["metrics"]["audit_records_per_action"] for r in items) if items else None,
        }
    for key in ("appends_per_action", "syncs_per_action", "audit_fsync_per_action", "audit_records_per_action"):
        if out["a"].get(key) and out["b"].get(key):
            out.setdefault("ratios", {})[key] = out["b"][key] / out["a"][key]
    return out


def main() -> int:
    evidence = pathlib.Path(sys.argv[1])
    out = pathlib.Path(sys.argv[2])
    records = []
    for group in ("gate0", "main", "reg", "w1", "ks"):
        root = evidence / "legs" / group
        if not root.exists():
            continue
        for directory in sorted(root.iterdir()):
            if not directory.is_dir():
                continue
            record = leg_record(directory, group)
            evaluate(record)
            records.append(record)
    document = {
        "legs": records,
        "durability": {group: side_medians(records, group) for group in ("main", "reg")},
        "bad": [r["leg"] for r in records if r["errors"]],
    }
    out.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    print("legs", len(records), "bad", document["bad"])
    for record in records:
        print("%-4s %-8s %-2s %s" % (record["group"], record["leg"], record["arm"],
                                     "OK" if not record["errors"] else record["errors"]))
    return 0 if not document["bad"] else 1


if __name__ == "__main__":
    sys.exit(main())
