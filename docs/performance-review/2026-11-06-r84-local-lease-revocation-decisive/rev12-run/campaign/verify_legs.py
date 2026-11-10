#!/usr/bin/env python3
"""Per-leg invariant self-check for the rev12 r84 campaign (execution-side, read-only).

This is NOT the frozen checker (`checks/check.py` stays the sole authority for the verdict).
It exists so that a leg which already violates a hard invariant is noticed immediately rather
than 84 legs later, and so the final report can show every leg's numbers in one table.

Checks per leg (all read from the leg's own evidence):
  * `meta.json.status` and the void/fail reason lists;
  * five stamps present and equal to the frozen values;
  * platform/worker sha256 start == end == frozen;
  * observer switches all off (`observer_check.clean`);
  * `launcher_stop`: clean / terminal_proof_written / unresolved_operations=false / hmac;
  * `stop.exit_code == 0`;
  * audit chain: head_equals_tail, zero sequence gaps, zero previous-hash mismatches;
  * HTTP status counts and outcome counts: no 429/5xx/outcome_unknown/audit_unavailable/
    session_moved/rate-limit shape;
  * `metrics_after`: active_permits / session_seats / unknown_held_permits at zero and a
    `durability_source`;
  * fixture `complete` and the frozen fixture numbers;
  * `raw.jsonl` sha256 == `meta.raw_sha256` == the LEDGER row's `raw_sha256`;
  * exactly one LEDGER row per leg_id, and its `rerun_index` matches `meta.rewun_index`;
  * the `r84-leg:` commit exists for that leg_id and touches only `legs/LEDGER.jsonl`.

Usage:  python3 -B verify_legs.py [--legs a,b,c]   (default: every leg dir on disk)
Output: rev12-run/campaign/leg-verify.json + leg-verify.csv + a console summary.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import pathlib
import re
import subprocess

WT = pathlib.Path("/private/tmp/r84-construction/wt")
D = WT / "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
REV12 = D / "rev12"
LEGS = REV12 / "legs"
OUT = D / "rev12-run" / "campaign"
FROZEN = {
    "criteria_sha256": "f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff",
    "criteria_commit": "068b66e20100697aa5250fac876071bed7241121",
    "freeze_tree": "8dd8f19e24229258279644e832046fe356b8626e",
    "protocol_sha256": "6f60e4376a24db2fc9d5afbd9ea431075c8fb699002e226bd13f48482697d679",
    "freeze_tag_object": "absent",
}
SHA_PLATFORM = "a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560"
SHA_WORKER = "b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61"
BAD_STATUS = {"429", "500", "502", "503", "504"}
BAD_OUTCOME = {"outcome_unknown", "audit_unavailable", "session_moved", "rate_limit",
               "quota_exceeded", "error", "expected_limit"}


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: pathlib.Path):
    try:
        return json.loads(path.read_text())
    except Exception:  # noqa: BLE001
        return None


def walk(node, prefix=""):
    """Yield (dotted_key, value) for every leaf, so seat/permit names are found by suffix."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield from walk(value, "%s.%s" % (prefix, key) if prefix else str(key))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk(value, "%s[%d]" % (prefix, index))
    else:
        yield prefix, node


def zero_fields(metrics: dict) -> dict:
    wanted = {}
    for key, value in walk(metrics or {}):
        leaf = key.rsplit(".", 1)[-1].lower()
        if leaf in ("active_permits", "session_seats", "unknown_held_permits", "held_permits",
                    "peak_sessions"):
            wanted[key] = value
    return wanted


def durability_source(metrics: dict) -> str | None:
    for key, value in walk(metrics or {}):
        if key.endswith("durability_source"):
            return value
    return None


def ledger_rows() -> list[dict]:
    path = LEGS / "LEDGER.jsonl"
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text().splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def git_commits() -> dict:
    """leg_id -> list of {sha, files} for every `r84-leg:` commit **of this campaign**.

    The range starts at the rev12 freeze commit: rev9/rev10/rev11 used the same leg_id
    slugs, so an unbounded `git log` would count their commits as duplicates of ours.
    ``@@`` starts each record so the blank line ``--name-only`` inserts between the header
    and the file list can never be mistaken for a record separator.
    """
    out = subprocess.run(["git", "-C", str(WT), "log", "%s..HEAD" % FROZEN["criteria_commit"],
                          "--format=@@%H%x09%s", "--name-only"],
                         capture_output=True, text=True, check=False).stdout
    commits: dict[str, list] = {}
    current = None
    for line in out.splitlines():
        if line.startswith("@@"):
            header = line[2:].split("\t", 1)
            sha, subject = header[0], header[1] if len(header) > 1 else ""
            current = None
            if subject.startswith("r84-leg:"):
                match = re.search(r"leg_id=([a-z0-9-]+)", subject)
                if match:
                    current = {"sha": sha, "subject": subject, "files": []}
                    commits.setdefault(match.group(1), []).append(current)
        elif line.strip() and current is not None:
            current["files"].append(line.strip())
    return commits


def check_leg(leg_dir: pathlib.Path, ledger: dict, commits: dict) -> dict:
    slug = leg_dir.name
    meta = read_json(leg_dir / "meta.json") or {}
    summary = read_json(leg_dir / "summary.json") or {}
    result = {"leg_id": slug, "problems": [], "notes": []}
    result["status"] = meta.get("status")
    result["scenario"] = meta.get("scenario")
    result["protocol"] = meta.get("protocol")
    result["arm"] = meta.get("arm")
    result["round"] = meta.get("round")
    result["index"] = meta.get("leg_index")
    result["rerun_index"] = meta.get("rerun_index")
    if result["status"] != "OK":
        result["problems"].append("status=%r void=%r fail=%r"
                                  % (meta.get("status"), meta.get("void_reasons"),
                                     meta.get("fail_reasons")))
    stamp = meta.get("stamp") or {}
    for name, expected in FROZEN.items():
        if stamp.get(name) != expected:
            result["problems"].append("stamp.%s=%r != %r" % (name, stamp.get(name), expected))
    preflight = meta.get("preflight") or {}
    if preflight.get("platform_sha256") != SHA_PLATFORM:
        result["problems"].append("platform_sha256 != frozen")
    if preflight.get("worker_sha256") != SHA_WORKER:
        result["problems"].append("worker_sha256 != frozen")
    if meta.get("platform_sha256_end") != meta.get("platform_sha256_start"):
        result["problems"].append("platform sha changed during the leg")
    if meta.get("worker_sha256_end") != meta.get("worker_sha256_start"):
        result["problems"].append("worker sha changed during the leg")
    observer = meta.get("observer_check") or {}
    if not observer.get("clean"):
        result["problems"].append("observer_check.clean is not true")
    stop = meta.get("launcher_stop") or {}
    if not (stop.get("outcome") == "clean"
            and stop.get("reason") == "terminal_proof_written"
            and stop.get("unresolved_operations") is False):
        result["problems"].append("launcher_stop not clean: %r" % (stop,))
    if stop.get("hmac_verified") is not True:
        result["problems"].append("launcher_stop.hmac_verified is not true")
    if (meta.get("stop") or {}).get("exit_code") != 0:
        result["problems"].append("stop.exit_code=%r" % (meta.get("stop") or {}).get("exit_code"))
    chain = meta.get("audit_chain") or {}
    result["audit_records"] = chain.get("records")
    if not chain.get("head_equals_tail"):
        result["problems"].append("audit chain head != tail")
    if chain.get("sequence_gap_count"):
        result["problems"].append("audit sequence gaps=%r" % chain.get("sequence_gap_count"))
    if chain.get("previous_mismatch_count"):
        result["problems"].append("audit previous mismatches=%r"
                                  % chain.get("previous_mismatch_count"))
    status_counts = meta.get("status_counts") or {}
    result["status_counts"] = status_counts
    for code in BAD_STATUS:
        if int(status_counts.get(code, 0) or 0) > 0:
            result["problems"].append("HTTP %s x%s" % (code, status_counts.get(code)))
    outcome_counts = meta.get("outcome_counts") or {}
    result["outcome_counts"] = outcome_counts
    for name in BAD_OUTCOME:
        if int(outcome_counts.get(name, 0) or 0) > 0:
            result["problems"].append("outcome %s x%s" % (name, outcome_counts.get(name)))
    zeros = zero_fields(meta.get("metrics_after") or {})
    result["zero_fields"] = zeros
    for key, value in zeros.items():
        leaf = key.rsplit(".", 1)[-1].lower()
        if leaf in ("active_permits", "session_seats", "unknown_held_permits", "held_permits"):
            if value not in (0, None):
                result["problems"].append("%s=%r (expected 0)" % (key, value))
    result["durability_source"] = durability_source(meta.get("metrics_after") or {})
    fixture = summary.get("fixture") or {}
    is_soak = str(result.get("scenario_key") or "").startswith("X1S") or "X1S" in str(
        meta.get("scenario") or "")
    if is_soak:
        # X1S writes its evidence under soak/ (producer design): timeness in soak.timed, fixture
        # completeness in soak.calibration (the soak driver re-seeds and calibrates itself).
        soak = read_json(leg_dir / "soak" / "summary.json") or {}
        calibration = soak.get("calibration") or {}
        timed = soak.get("timed") or {}
        result["soak_calibration"] = {"requests": calibration.get("requests"),
                                      "failures": calibration.get("failures")}
        result["soak_timed"] = {"requests": timed.get("requests"),
                                "failures": timed.get("failures"),
                                "status_counts": timed.get("status_counts"),
                                "p50_ms": timed.get("p50_ms"), "p95_ms": timed.get("p95_ms"),
                                "qps": timed.get("throughput_qps")}
        result["p50_ms"] = timed.get("p50_ms")
        result["p95_ms"] = timed.get("p95_ms")
        result["rows_value"] = None
        result["samples"] = timed.get("requests")
        if calibration.get("failures") not in (0, None):
            result["problems"].append("soak calibration failures=%r"
                                      % calibration.get("failures"))
        if timed.get("failures") not in (0, None):
            result["problems"].append("soak timed failures=%r" % timed.get("failures"))
        bad_codes = {code: count for code, count in (timed.get("status_counts") or {}).items()
                     if code != "200" and count}
        if bad_codes:
            result["problems"].append("soak timed non-200 statuses=%r" % bad_codes)
        if soak.get("worker_errors"):
            result["problems"].append("soak worker_errors=%r" % soak.get("worker_errors"))
        for name in ("session_seats_after", "active_permits_after"):
            if soak.get(name) not in (0, None):
                result["problems"].append("soak %s=%r" % (name, soak.get(name)))
    else:
        if fixture.get("complete") is not True:
            result["problems"].append("fixture.complete is not true")
        for name, expected in (("threads", 201), ("messages", 8625),
                               ("content_chars", 20177069)):
            if fixture.get(name) != expected:
                result["problems"].append("fixture.%s=%r != %r"
                                          % (name, fixture.get(name), expected))
        quotas = fixture.get("quotas") or {}
        for name, expected in (("max_sessions", 16), ("max_concurrent", 100),
                               ("requests_per_second", 500), ("max_result_bytes", 4194304),
                               ("max_sql_bytes", 65536)):
            if quotas.get(name) != expected:
                result["problems"].append("quota.%s=%r != %r"
                                          % (name, quotas.get(name), expected))
    raw = leg_dir / "raw.jsonl"
    result["raw_lines"] = (sum(1 for _ in raw.open("rb")) if raw.is_file() else None)
    raw_sha = sha256(raw) if raw.is_file() else None
    result["raw_sha256"] = raw_sha
    if raw_sha != meta.get("raw_sha256"):
        result["problems"].append("raw.jsonl sha != meta.raw_sha256")
    row = ledger.get(slug)
    if row is None:
        result["problems"].append("no LEDGER row")
    else:
        if row.get("raw_sha256") != raw_sha:
            result["problems"].append("LEDGER raw_sha256 != measured")
        if int(row.get("rerun_index") or 0) != int(meta.get("rerun_index") or 0):
            result["problems"].append("LEDGER rerun_index != meta.rerun_index")
        if row.get("commit") is not None:
            result["problems"].append("LEDGER commit is not null")
    legs = commits.get(slug) or []
    if len(legs) != 1:
        result["problems"].append("r84-leg commits=%d (expected 1)" % len(legs))
    else:
        files = [name for name in legs[0]["files"] if name.strip()]
        expected_file = str((LEGS / "LEDGER.jsonl").relative_to(WT))
        if files != [expected_file]:
            result["problems"].append("r84-leg commit files=%r" % (files,))
        result["commit"] = legs[0]["sha"]
    rows = summary.get("rows") or []
    if rows:
        first = rows[0]
        result["p50_ms"] = first.get("median_ms")
        result["p95_ms"] = first.get("p95_ms")
        result["rows_value"] = first.get("rows")
        result["response_bytes"] = first.get("response_bytes")
        result["samples"] = first.get("samples")
        result["scenario_key"] = first.get("scenario")
    elif summary.get("concurrency"):
        # X1L.ladder is report-only: its summary carries one entry per concurrency level and an
        # empty ``rows`` list.  Report the four levels instead of a single p50/p95.
        levels = [{"level": entry.get("level"), "requests": entry.get("requests"),
                   "median_ms": entry.get("median_ms"), "p95_ms": entry.get("p95_ms"),
                   "status_429": entry.get("status_429"), "errors": entry.get("errors")}
                  for entry in summary.get("concurrency") or []]
        result["ladder"] = levels
        result["p50_ms"] = levels[0]["median_ms"] if levels else None
        result["p95_ms"] = levels[-1]["p95_ms"] if levels else None
        result["samples"] = sum(entry["requests"] or 0 for entry in levels)
        result["scenario_key"] = "X1L.ladder"
        for entry in levels:
            if entry["status_429"]:
                result["problems"].append("X1L level %s status_429=%s"
                                          % (entry["level"], entry["status_429"]))
            if entry["errors"]:
                result["problems"].append("X1L level %s errors=%s"
                                          % (entry["level"], entry["errors"]))
    probe = meta.get("payload_probe") or {}
    result["payload_probe_consistent"] = probe.get("consistent")
    # The judging byte-invariant fields live in raw.jsonl (harness-computed per the frozen mask
    # spec).  `meta.payload_probe` is legrun's own extra probe: its protobuf arm masks nothing
    # (excluded=[]) so its `consistent=false` on protobuf legs is NOT a criteria signal.
    raw_rows = [json.loads(line) for line in raw.read_text().splitlines() if line.strip()] \
        if raw.is_file() else []
    masked_shas = {row.get("response_masked_sha256") for row in raw_rows
                   if row.get("response_masked_sha256") is not None}
    masked_bytes = {row.get("response_masked_bytes") for row in raw_rows
                    if row.get("response_masked_bytes") is not None}
    mask_specs = {row.get("mask_spec_id") for row in raw_rows}
    mask_errors = [row.get("mask_error") for row in raw_rows if row.get("mask_error")]
    result["masked_sha_distinct"] = len(masked_shas)
    result["masked_bytes"] = sorted(value for value in masked_bytes if value is not None)
    result["mask_spec_id"] = sorted(value for value in mask_specs if value is not None)
    if is_soak:
        # README (checks/): "X1S 的 schema 无 entry 字段（显式覆盖边界）"; the soak raw carries no
        # mask fields either, so the byte/entry invariants do not apply to this scenario.
        result["masked_sha_distinct"] = None
        result["masked_bytes"] = None
        result["entry_bad"] = 0
    else:
        if len(masked_shas) != 1:
            result["problems"].append("response_masked_sha256 not single-valued (%d)"
                                      % len(masked_shas))
        if len(masked_bytes) != 1:
            result["problems"].append("response_masked_bytes not single-valued (%r)"
                                      % (sorted(value for value in masked_bytes
                                                if value is not None),))
        if mask_errors:
            result["problems"].append("mask_error present: %r" % mask_errors[0])
        entry_bad = []
        for row in raw_rows:
            entries = row.get("request_entries")
            if entries is None:
                continue
            execute = row.get("response_execute_entries")
            close = row.get("response_close_entries")
            error = row.get("response_error_entries")
            if not (execute == entries - (close or 0) and close == 1 and error == 0):
                entry_bad.append([entries, execute, close, error])
        result["entry_bad"] = len(entry_bad)
        if entry_bad:
            result["problems"].append("entry invariant violated in %d samples: %r"
                                      % (len(entry_bad), entry_bad[:2]))
    if str(result.get("scenario_key") or "").startswith("H1"):
        cursor_rows = {row.get("response_cursor_rows") for row in raw_rows}
        cursor_rows = {value for value in cursor_rows if value is not None}
        result["cursor_rows"] = sorted(cursor_rows)
        if cursor_rows != {8625}:
            result["problems"].append("H1 response_cursor_rows=%r != 8625"
                                      % (sorted(cursor_rows),))
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--legs", default="")
    arguments = parser.parse_args()
    wanted = [name for name in arguments.legs.split(",") if name]
    leg_dirs = sorted(path for path in LEGS.iterdir()
                      if path.is_dir() and not path.name.startswith("_")
                      and (path / "leg.txt").is_file())
    if wanted:
        leg_dirs = [path for path in leg_dirs if path.name in wanted]
    ledger = {row.get("leg_id"): row for row in ledger_rows()}
    commits = git_commits()
    results = [check_leg(path, ledger, commits) for path in leg_dirs]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "leg-verify.json").write_text(json.dumps(
        {"legs": len(results), "ledger_rows": len(ledger),
         "problems": sum(1 for item in results if item["problems"]),
         "results": results}, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    columns = ["leg_id", "scenario", "protocol", "arm", "round", "index", "status", "samples",
               "p50_ms", "p95_ms", "rows_value", "response_bytes", "masked_sha_distinct",
               "masked_bytes", "entry_bad", "cursor_rows", "audit_records",
               "durability_source", "commit", "problems"]
    with (OUT / "leg-verify.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for item in results:
            row = dict(item)
            row["problems"] = "; ".join(item["problems"])
            writer.writerow(row)
    bad = [item for item in results if item["problems"]]
    print("legs=%d ledger_rows=%d with_problems=%d" % (len(results), len(ledger), len(bad)))
    for item in bad:
        print("  %-30s %s" % (item["leg_id"], "; ".join(item["problems"])[:300]))
    return 0 if not bad and len(ledger) == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
