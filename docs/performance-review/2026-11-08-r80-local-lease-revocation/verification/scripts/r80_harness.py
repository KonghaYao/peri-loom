#!/usr/bin/env python3
"""R80 independent verification harness.

Subcommands implement the Gate 0 windows and the adversarial/CR constructions
against a live launcher stack started by the caller. Every subcommand writes a
JSON document to --out and prints nothing secret.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import r80_api  # noqa: E402

TRACE = re.compile(
    r"NATIVE_LEASE_REVALIDATE pass=(?P<pass>\d+) interval_ms=(?P<interval>\d+) "
    r"polled=(?P<polled>\d+) skipped=(?P<skipped>\d+) ok=(?P<ok>\d+) "
    r"revoked=(?P<revoked>\d+) mismatch=(?P<mismatch>\d+) "
    r"errors=(?P<errors>\d+) elapsed_us=(?P<elapsed>\d+)")


def read_lines(path: pathlib.Path) -> list[str]:
    try:
        return path.read_text(errors="replace").splitlines()
    except FileNotFoundError:
        return []


def trace_entries(lines: list[str]) -> list[dict]:
    out = []
    for index, line in enumerate(lines):
        match = TRACE.search(line)
        if match:
            entry = {key: int(value) for key, value in match.groupdict().items()}
            entry["line"] = index
            out.append(entry)
    return out


def worker_pid(run_dir: pathlib.Path, worker: str) -> int:
    topology = json.loads((run_dir / "topology.json").read_text())
    return int(topology["processes"][worker]["pid"])


def sink_events(run_dir: pathlib.Path, worker: str, diag_dir: pathlib.Path) -> list[dict]:
    pid = worker_pid(run_dir, worker)
    events = []
    for path in [diag_dir / ("rust-slow-%d.jsonl" % pid)]:
        for line in read_lines(path):
            try:
                events.append(json.loads(line))
            except ValueError:
                continue
    return events


def journal_records(run_dir: pathlib.Path) -> list[dict]:
    path = run_dir / "platform" / "operations" / "journal"
    records = []
    for line in read_lines(path):
        try:
            records.append(json.loads(line))
        except ValueError:
            continue
    return records


def audit_count(run_dir: pathlib.Path) -> int:
    paths = [run_dir / "audit" / "events.json"]
    paths += sorted((run_dir / "audit").glob("events.json.segment.*"))
    total = 0
    for path in paths:
        total += len(read_lines(path))
    return total


def percentiles(values: list[float]) -> dict:
    if not values:
        return {}
    ordered = sorted(values)
    def at(fraction):
        index = min(len(ordered) - 1, max(0, int(round(fraction * (len(ordered) - 1)))))
        return ordered[index]
    return {"count": len(ordered), "min": ordered[0], "p50": at(0.50),
            "p90": at(0.90), "p95": at(0.95), "p99": at(0.99), "max": ordered[-1],
            "mean": statistics.fmean(ordered)}


def pipeline_once(client, sql="SELECT 1", want_rows=True):
    body = client.pipeline_json([
        {"type": "execute", "sql": sql, "want_rows": want_rows},
        {"type": "close"},
    ])
    return body


def import_hrana():
    import importlib.util
    path = pathlib.Path("/Users/kk/code/peri-loom/scripts/perf-reliability/issue28/hrana.py")
    spec = importlib.util.spec_from_file_location("issue28_hrana", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def run_f1(connection: pathlib.Path, out_dir: pathlib.Path, samples: int,
           warmup: int, extra: list[str] | None = None) -> dict:
    run_py = "/Users/kk/code/peri-loom/scripts/perf-reliability/issue28/run.py"
    out_dir.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, run_py, "--connection-file", str(connection),
               "--out", str(out_dir), "--scenario", "F1", "--protocol", "json-pipeline",
               "--rounds", "1", "--warmup", str(warmup), "--samples", str(samples)]
    if extra:
        command += extra
    completed = subprocess.run(command, capture_output=True, text=True, timeout=600)
    summary = {}
    for path in out_dir.glob("*.summary.json"):
        summary = json.loads(path.read_text())
    return {"command": command, "exit": completed.returncode,
            "stdout_tail": completed.stdout[-2000:], "stderr_tail": completed.stderr[-2000:],
            "summary": summary}


# ---------------------------------------------------------------- subcommands

def cmd_window(stack: r80_api.Stack, args) -> dict:
    worker = args.worker
    log_path = stack.run_dir / "logs" / (worker + ".log")
    before_lines = len(read_lines(log_path))
    before_audit = audit_count(stack.run_dir)
    before_metrics = stack.metrics()
    before_journal = len(journal_records(stack.run_dir))
    started = time.time()
    harness = run_f1(pathlib.Path(args.connection), pathlib.Path(args.harness_out),
                     args.samples, args.warmup)
    while time.time() - started < args.seconds:
        time.sleep(0.5)
    ended = time.time()
    lines = read_lines(log_path)
    after_lines = len(lines)
    new_trace = trace_entries(lines[before_lines:])
    for entry in new_trace:
        entry["line"] += before_lines
    events = sink_events(stack.run_dir, worker, pathlib.Path(args.diag_dir))
    window_events = [event for event in events
                     if event.get("ts_unix_ms") is not None
                     and started * 1000 - 1000 <= event["ts_unix_ms"] <= ended * 1000 + 1000]
    strict_events = [event for event in window_events
                     if event.get("event") == "authority_rpc_link"
                     and event.get("command") == "get_database_state"
                     and started * 1000 <= event["ts_unix_ms"] <= ended * 1000]
    by_command: dict[str, list[dict]] = {}
    for event in window_events:
        if event.get("event") == "authority_rpc_link":
            by_command.setdefault(event.get("command", "?"), []).append(event)
    state_calls = by_command.get("get_database_state", [])
    stamps = sorted(event["ts_unix_ms"] for event in state_calls)
    gaps = [later - earlier for earlier, later in zip(stamps, stamps[1:])]
    durations = [event["duration_ns"] for event in state_calls if event.get("result") == "ok"]
    ok_calls = [event for event in state_calls if event.get("result") == "ok"]
    after_metrics = stack.metrics()
    return {
        "window_seconds": ended - started,
        "period_ms": args.period,
        "pipelines": {"samples": args.samples, "warmup": args.warmup,
                      "exit": harness["exit"],
                      "summary_outcomes": harness["summary"].get("scenarios")},
        "trace": {
            "lines_added": len(new_trace),
            "polled_sum": sum(entry["polled"] for entry in new_trace),
            "revoked_sum": sum(entry["revoked"] for entry in new_trace),
            "mismatch_sum": sum(entry["mismatch"] for entry in new_trace),
            "errors_sum": sum(entry["errors"] for entry in new_trace),
            "skipped_sum": sum(entry["skipped"] for entry in new_trace),
            "elapsed_us": percentiles([entry["elapsed"] for entry in new_trace]),
            "polled_values": sorted({entry["polled"] for entry in new_trace}),
        },
        "rpc_link": {
            "window_event_total": len(window_events),
            "commands": {name: len(items) for name, items in sorted(by_command.items())},
            "get_database_state": {
                "count": len(state_calls),
                "strict_window_count": len(strict_events),
                "ok": len(ok_calls),
                "duration_ns": percentiles([float(value) for value in durations]),
                "gap_ms": percentiles([float(value) for value in gaps]),
                "first_ts_ms": stamps[0] if stamps else None,
                "last_ts_ms": stamps[-1] if stamps else None,
            },
            "validate_session": len(by_command.get("validate_session", [])),
            "validate_lease": len(by_command.get("validate_lease", [])),
        },
        "audit_records": {"before": before_audit, "after": audit_count(stack.run_dir)},
        "journal_lines": {"before": before_journal,
                          "after": len(journal_records(stack.run_dir))},
        "metrics": {
            "before": {key: before_metrics.get(key) for key in
                       ("session_seats", "active_permits", "deferred_durability",
                        "rejected_requests_total", "rejection_reasons_total")},
            "after": {key: after_metrics.get(key) for key in
                      ("session_seats", "active_permits", "deferred_durability",
                       "rejected_requests_total", "rejection_reasons_total")},
        },
        "harness": harness,
    }


def cmd_revoke_case(stack: r80_api.Stack, args) -> dict:
    worker = args.worker
    log_path = stack.run_dir / "logs" / (worker + ".log")
    session = stack.open_session()
    read_before = stack.query(session, "SELECT count(*) FROM threads")
    state_before = stack.worker_state(worker)
    entry_before = stack.database_entry(state_before)
    authority_before = stack.database_state()
    epoch = authority_before["epoch"]
    before_lines = len(read_lines(log_path))
    before_journal = len(journal_records(stack.run_dir))
    before_audit = audit_count(stack.run_dir)
    before_metrics = stack.metrics()
    started = time.time()
    revoke_status, revoke_document = stack.revoke(epoch)
    invalidation_ms = None
    revoked_lines = []
    responses = []
    first_after = None
    deadline = started + args.timeout_seconds
    while time.time() < deadline:
        time.sleep(args.poll_seconds)
        lines = read_lines(log_path)
        if invalidation_ms is None:
            for line in lines[before_lines:]:
                if "event=lease_revalidation outcome=revoked" in line:
                    invalidation_ms = (time.time() - started) * 1000.0
                    revoked_lines.append(line)
        status, document = stack.query(session, "SELECT count(*) FROM threads")
        rows = document.get("result") if status == 200 and document.get("ok") else None
        elapsed = (time.time() - started) * 1000.0
        responses.append({"t_ms": round(elapsed, 1), "status": status,
                          "ok": bool(document.get("ok")), "rows": rows,
                          "error": document.get("error")})
        if first_after is None and status != 200:
            first_after = responses[-1]
        if first_after is not None and invalidation_ms is not None:
            break
    lines = read_lines(log_path)
    new_trace = trace_entries(lines[before_lines:])
    new_warn = [line for line in lines[before_lines:]
                if "event=lease_revalidation" in line]
    time.sleep(0.15)
    state_after = stack.worker_state(worker)
    entry_after = stack.database_entry(state_after)
    sessions_after = None
    try:
        sessions_after = stack.worker_metrics(worker).get("sessions")
    except Exception as error:  # noqa: BLE001
        sessions_after = {"error": str(error)}
    # The next call must not report an isolation: an isolated namespace answers
    # 409 database_isolated for every attempt until an operator releases it.
    isolation_status, isolation_document = stack.sql("/v1/sql/open",
                                                     {"database": stack.database})
    write_result = None
    if args.write_check:
        write_status, write_document = stack.execute(
            session,
            "INSERT INTO threads (id,title,created_at,updated_at,message_count,hidden,archived) "
            "VALUES ('r80-am12','x',1,1,0,0,0)")
        write_result = {"status": write_status, "ok": bool(write_document.get("ok")),
                        "error": write_document.get("error")}
    reopen_status, reopen_document = stack.sql("/v1/sql/open", {"database": stack.database})
    new_journal = journal_records(stack.run_dir)[before_journal:]
    touched = []
    for record in new_journal:
        payload = record.get("payload") or {}
        for key, value in (payload.get("set") or {}).items():
            touched.append({"action": value.get("action"), "state": value.get("state"),
                            "business_outcome": value.get("business_outcome"),
                            "may_have_committed": value.get("may_have_committed"),
                            "execution_completed": value.get("execution_completed")})
    try:
        stack.close_session(session)
    except Exception:  # noqa: BLE001 - session is expected to be gone
        pass
    return {
        "revoke": {"epoch": epoch, "status": revoke_status,
                   "result": revoke_document.get("result")},
        "invalidation_ms_after_revoke": invalidation_ms,
        "lease_revalidation_lines": new_warn,
        "trace_lines_in_case": new_trace,
        "responses": responses,
        "first_non_200_after_revoke": first_after,
        "worker_state_before": entry_before,
        "worker_state_after": entry_after,
        "sessions_after": sessions_after,
        "open_after_status": isolation_status,
        "open_after_ok": bool(isolation_document.get("ok")),
        "open_after_error": isolation_document.get("error"),
        "write_after_status": write_result,
        "reopen_status": reopen_status,
        "reopen_error": reopen_document.get("error"),
        "metrics_before": {key: before_metrics.get(key) for key in
                           ("session_seats", "active_permits", "unknown_held_permits",
                            "deferred_durability", "rejected_requests_total")},
        "metrics_after": {key: stack.metrics().get(key) for key in
                          ("session_seats", "active_permits", "unknown_held_permits",
                           "deferred_durability", "rejected_requests_total")},
        "journal_new_records": touched,
        "audit_records_before": before_audit,
        "audit_records_after": audit_count(stack.run_dir),
        "stale_rows_served_after_revoke": sum(
            1 for item in responses if item["status"] == 200 and item["t_ms"] < (invalidation_ms or 0)),
    }


def cmd_renew_race(stack: r80_api.Stack, args) -> dict:
    import threading
    worker = args.worker
    log_path = stack.run_dir / "logs" / (worker + ".log")
    session = stack.open_session()
    stack.query(session, "SELECT count(*) FROM threads")
    authority = stack.database_state()
    binding = authority["binding"]
    ttl = max(30000, authority["remaining_ttl_ms"])
    hrana = import_hrana()
    target = hrana.Target.from_file(args.connection)
    client = hrana.HranaClient(target)
    if args.wait_for_renewal:
        # Start right after a controller renewal: the next scheduled one is a full
        # renewal interval away, so an out-of-band renewal cannot race the window.
        baseline = (stack.database_state()["epoch"],
                    stack.database_state()["binding"]["renewal_sequence"])
        deadline = time.time() + args.wait_timeout_seconds
        while time.time() < deadline:
            current = stack.database_state()
            if (current["epoch"], current["binding"]["renewal_sequence"]) != baseline:
                break
            time.sleep(0.1)
    before_lines = len(read_lines(log_path))
    renews = []
    renew_error = []

    def renew_loop():
        for index in range(args.renews):
            try:
                current = stack.database_state()
                intent_binding = current["binding"]
                sequence = intent_binding["renewal_sequence"] + 1
                status, document = stack.renew(intent_binding, sequence, ttl)
                renews.append({"sequence": sequence, "status": status,
                               "ok": bool(document.get("ok")), "error": document.get("error")})
            except Exception as error:  # noqa: BLE001
                renew_error.append(str(error))
            time.sleep(args.renew_gap_ms / 1000.0)

    thread = threading.Thread(target=renew_loop) if args.pipelines else None
    if thread:
        thread.start()
    pipelines = []
    started = time.time()
    if args.pipelines:
        for index in range(args.pipelines):
            response = pipeline_once(client)
            parsed = hrana.parse_pipeline_json(response.body)
            ok = response.status == 200 and all(item.ok for item in parsed.results)
            pipelines.append({"status": response.status, "ok": ok,
                              "rows": sum(item.rows for item in parsed.results)})
        if thread:
            thread.join()
    else:
        deadline = time.time() + args.read_seconds
        while time.time() < deadline:
            status, document = stack.query(session, "SELECT count(*) FROM threads")
            pipelines.append({"status": status, "ok": bool(document.get("ok"))})
            time.sleep(args.read_gap_ms / 1000.0)
    # A session that survived the renew storm must still answer.
    survived_status, survived_document = stack.query(session, "SELECT count(*) FROM threads")
    lines = read_lines(log_path)
    new_trace = trace_entries(lines[before_lines:])
    new_warn = [line for line in lines[before_lines:] if "event=lease_revalidation" in line]
    entry_after = stack.database_entry(stack.worker_state(worker))
    client.close()
    try:
        stack.close_session(session)
    except Exception:  # noqa: BLE001
        pass
    return {
        "renews": renews,
        "renew_errors": renew_error,
        "renew_ok": sum(1 for item in renews if item["ok"]),
        "requests": {"n": len(pipelines),
                     "ok": sum(1 for item in pipelines if item["ok"]),
                     "non_200": sum(1 for item in pipelines if item["status"] != 200)},
        "session_survived": {"status": survived_status,
                             "rows": (survived_document.get("result") or [[None]])[0][0]
                             if survived_status == 200 else None},
        "trace": {"lines": len(new_trace),
                  "revoked": sum(entry["revoked"] for entry in new_trace),
                  "mismatch": sum(entry["mismatch"] for entry in new_trace),
                  "polled": sum(entry["polled"] for entry in new_trace),
                  "errors": sum(entry["errors"] for entry in new_trace)},
        "lease_revalidation_lines": new_warn,
        "worker_state_after": entry_after,
        "elapsed_seconds": time.time() - started,
    }


def cmd_cursor_case(stack: r80_api.Stack, args) -> dict:
    worker = args.worker
    hrana = import_hrana()
    target = hrana.Target.from_file(args.connection)
    client = hrana.HranaClient(target)
    first = client.cursor_json(args.sql)
    parsed_first = hrana.parse_cursor_json(first.body)
    pages = [{"stage": "first", "status": first.status, "rows": parsed_first.rows,
              "frames": parsed_first.frames, "errors": parsed_first.errors,
              "baton": bool(parsed_first.baton)}]
    authority = stack.database_state()
    revoke_status, revoke_document = stack.revoke(authority["epoch"])
    log_path = stack.run_dir / "logs" / (worker + ".log")
    before_lines = len(read_lines(log_path))
    invalidation_seen = False
    deadline = time.time() + args.timeout_seconds
    while time.time() < deadline:
        for line in read_lines(log_path)[before_lines:]:
            if "event=lease_revalidation outcome=revoked" in line:
                invalidation_seen = True
        if invalidation_seen:
            break
        time.sleep(0.05)
    page = client.cursor_json(args.sql, baton=parsed_first.baton)
    parsed_page = hrana.parse_cursor_json(page.body)
    pages.append({"stage": "fetch-after-invalidation", "status": page.status,
                  "rows": parsed_page.rows, "frames": parsed_page.frames,
                  "errors": parsed_page.errors,
                  "raw_head": page.body[:400].decode("utf-8", "replace")})
    try:
        close = client.close_cursor(parsed_first.baton, "json")
        close_parsed = hrana.parse_cursor_json(close.body)
        closed = {"status": close.status, "errors": close_parsed.errors,
                  "raw_head": close.body[:300].decode("utf-8", "replace")}
    except Exception as error:  # noqa: BLE001
        closed = {"error": str(error)}
    client.close()
    isolation_status, isolation_document = stack.sql("/v1/sql/open",
                                                     {"database": stack.database})
    return {
        "revoke": {"status": revoke_status,
                   "result": revoke_document.get("result"),
                   "error": revoke_document.get("error")},
        "invalidation_seen": invalidation_seen,
        "pages": pages,
        "cursor_close": closed,
        "open_after_status": isolation_status,
        "open_after_error": isolation_document.get("error"),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--connection", required=True)
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--worker", default="worker-a")
    sub = parser.add_subparsers(dest="command", required=True)

    window = sub.add_parser("window")
    window.add_argument("--seconds", type=float, default=35.0)
    window.add_argument("--samples", type=int, default=20)
    window.add_argument("--warmup", type=int, default=0)
    window.add_argument("--period", type=int, default=1000)
    window.add_argument("--harness-out", required=True)
    window.add_argument("--diag-dir", required=True)

    revoke = sub.add_parser("revoke-case")
    revoke.add_argument("--timeout-seconds", type=float, default=4.0)
    revoke.add_argument("--poll-seconds", type=float, default=0.05)
    revoke.add_argument("--write-check", action="store_true")

    renew = sub.add_parser("renew-race")
    renew.add_argument("--renews", type=int, default=20)
    renew.add_argument("--renew-gap-ms", type=int, default=100)
    renew.add_argument("--read-seconds", type=float, default=4.0)
    renew.add_argument("--read-gap-ms", type=int, default=25)
    renew.add_argument("--pipelines", type=int, default=0)
    renew.add_argument("--wait-for-renewal", action="store_true")
    renew.add_argument("--wait-timeout-seconds", type=float, default=25.0)

    cursor = sub.add_parser("cursor-case")
    cursor.add_argument("--sql", default="SELECT id, length(content) FROM messages")
    cursor.add_argument("--timeout-seconds", type=float, default=4.0)

    arguments = parser.parse_args()
    stack = r80_api.load(arguments.connection, arguments.run_dir)
    handler = {"window": cmd_window, "revoke-case": cmd_revoke_case,
               "renew-race": cmd_renew_race, "cursor-case": cmd_cursor_case}[arguments.command]
    result = handler(stack, arguments)
    out = pathlib.Path(arguments.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"out": str(out), "ok": True}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
