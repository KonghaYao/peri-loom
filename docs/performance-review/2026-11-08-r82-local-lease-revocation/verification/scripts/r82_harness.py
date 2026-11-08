#!/usr/bin/env python3
"""R82 Gate 0 / adversarial constructions against a live launcher stack.

Every subcommand writes one JSON document to --out (redacted) and prints a short
non-secret summary.  The stack itself is started and stopped by `r82_stack.py`.

Subcommands
  window          G0-1 / G0-2 / G0-5 / G0-6 measurement window
  revoke          AM-1 / AM-8 / AM-9 / AM-10 / AM-12 detection half
  renew-window    G0-4 renewal window
  cursor          AM-11 mid-cursor invalidation
  grant-supersede AM-2 epoch supersede
  signals         platform + worker signal snapshot (AM-9)
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import r82_api  # noqa: E402

H1_SQL = "SELECT content FROM messages WHERE thread_id = 'issue28-focus' ORDER BY rowid"
COUNT_SQL = "SELECT count(*) FROM threads"
HRANA_PY = pathlib.Path("/Users/kk/code/peri-loom/scripts/perf-reliability/issue28/hrana.py")


def import_hrana():
    spec = importlib.util.spec_from_file_location("issue28_hrana", HRANA_PY)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def hrana_client(connection: pathlib.Path, hrana):
    return hrana.HranaClient(hrana.Target.from_file(str(connection)))


def f1_once(client, hrana, sql="SELECT 1"):
    response = client.pipeline_json([
        {"type": "execute", "sql": sql, "want_rows": True},
        {"type": "close"},
    ])
    parsed = hrana.parse_pipeline_json(response.body)
    return {
        "status": response.status,
        "request_id": response.request_id,
        "ok": response.status == 200 and all(item.ok for item in parsed.results),
        "rows": sum(item.rows for item in parsed.results),
        "duration_ms": round(response.duration_ms, 3),
    }


def run_f1_burst(connection: pathlib.Path, count: int) -> list[dict]:
    hrana = import_hrana()
    client = hrana_client(connection, hrana)
    out = []
    try:
        for _ in range(count):
            out.append(f1_once(client, hrana))
    finally:
        client.close()
    return out


def trace_slice(log_path: pathlib.Path, start: int) -> list[str]:
    return r82_api.read_lines(log_path)[start:]


def sink_slice(events: list[dict], start_ms: float, end_ms: float) -> list[dict]:
    return [event for event in events
            if event.get("ts_unix_ms") is not None
            and start_ms <= event["ts_unix_ms"] <= end_ms]


def command_counts(events: list[dict]) -> dict:
    counts = {}
    for event in events:
        if event.get("event") != "authority_rpc_link":
            continue
        counts[event.get("command", "?")] = counts.get(event.get("command", "?"), 0) + 1
    return dict(sorted(counts.items()))


def durations(events: list[dict], command: str) -> dict:
    values = [float(event["duration_ns"]) for event in events
              if event.get("event") == "authority_rpc_link"
              and event.get("command") == command and event.get("result") == "ok"
              and event.get("duration_ns") is not None]
    return r82_api.percentiles(values)


def result_counts(events: list[dict], command: str) -> dict:
    counts = {}
    for event in events:
        if event.get("event") == "authority_rpc_link" and event.get("command") == command:
            counts[event.get("result", "?")] = counts.get(event.get("result", "?"), 0) + 1
    return dict(sorted(counts.items()))


def switch_view(stack: r82_api.Stack) -> dict:
    """Only the two frozen switches plus a boolean 'set' flag: never other values."""
    return {
        "interval": "from dev.py environment (stack.json)",
        "database": stack.database,
        "workers": sorted(stack.workers),
    }


def wait_deferred_quiet(stack: r82_api.Stack, timeout: float = 10.0) -> dict:
    """Wait until the deferred accounts and audit queue are empty before snapshotting."""
    deadline = time.time() + timeout
    last = {}
    while time.time() < deadline:
        metrics = stack.metrics()
        deferred = metrics.get("deferred_durability") or {}
        close = metrics.get("deferred_session_close") or {}
        audit = metrics.get("audit") or {}
        last = {
            "deferred_pending": deferred.get("pending"),
            "deferred_inline": deferred.get("inline_total"),
            "close_pending": close.get("pending"),
            "audit_queue": audit.get("queue_count"),
            "audit_in_flight": audit.get("in_flight_count"),
        }
        if (deferred.get("pending") in (0, None) and close.get("pending") in (0, None)
                and audit.get("queue_count") in (0, None)
                and audit.get("in_flight_count") in (0, None)):
            return last
        time.sleep(0.1)
    return last


def capture(stack: r82_api.Stack, worker: str) -> dict:
    metrics = stack.metrics()
    worker_metrics = stack.worker_metrics(worker)
    return {
        "audit_chain": stack.audit_chain(),
        "journal_lines": len(stack.journal_records()),
        "cache": stack.cache_snapshot(worker),
        "platform_state": stack.platform_state_snapshot(),
        "metrics": r82_api.redact({
            "session_seats": metrics.get("session_seats"),
            "active_permits": metrics.get("active_permits"),
            "unknown_held_permits": metrics.get("unknown_held_permits"),
            "deferred_durability": metrics.get("deferred_durability"),
            "deferred_session_close": metrics.get("deferred_session_close"),
            "audit": metrics.get("audit"),
            "state_operation_cost": metrics.get("state_operation_cost"),
            "operation_settle": metrics.get("operation_settle"),
            "rejected_requests_total": metrics.get("rejected_requests_total"),
            "rejection_reasons_total": metrics.get("rejection_reasons_total"),
        }),
        "worker_metrics": r82_api.redact({
            "sessions": worker_metrics.get("sessions"),
            "retirement": worker_metrics.get("retirement"),
            "ownership_failures": worker_metrics.get("ownership_failures"),
        }),
    }


def cmd_window(stack: r82_api.Stack, args) -> dict:
    worker = args.worker
    log_path = stack.worker_log(worker)
    connection = pathlib.Path(args.connection)
    diag_dir = pathlib.Path(args.diag_dir)

    wait_deferred_quiet(stack)
    start_capture = capture(stack, worker)
    before_lines = len(r82_api.read_lines(log_path))
    started = time.time()
    session = None
    session_read = None
    if args.session_read:
        session = stack.open_session()
        status, document = stack.query(session, COUNT_SQL)
        session_read = {"status": status,
                        "rows": (document.get("result") or [[None]])[0][0]}

    sections: dict[str, dict] = {}
    section_times: dict[str, tuple[float, float]] = {}

    def snap(name: str, line_from: int, t_from: float):
        line_to = len(r82_api.read_lines(log_path))
        t_to = time.time()
        wait_deferred_quiet(stack)
        lines = r82_api.read_lines(log_path)[line_from:line_to]
        sections[name] = {
            "seconds": round(t_to - t_from, 3),
            "trace": r82_api.parse_trace(lines),
            "lease_revalidation_lines": [line for line in lines
                                         if "event=lease_revalidation" in line],
            "pass_failed_lines": [line for line in lines if "outcome=pass_failed" in line],
            "capture": capture(stack, worker),
        }
        section_times[name] = (t_from, t_to)

    idle_until = started + args.seconds
    if idle_until > time.time():
        time.sleep(idle_until - time.time())
    snap("idle", before_lines, started)

    burst_lines = len(r82_api.read_lines(log_path))
    burst_started = time.time()
    burst = run_f1_burst(connection, args.burst)
    snap("burst", burst_lines, burst_started)
    sections["burst"].update({"requests": burst, "count": len(burst),
                              "ok": sum(1 for item in burst if item["ok"]),
                              "non_200": sum(1 for item in burst if item["status"] != 200)})

    if args.load:
        load_lines = len(r82_api.read_lines(log_path))
        load_started = time.time()
        load = run_f1_burst(connection, args.load)
        snap("load", load_lines, load_started)
        sections["load"].update({"requests": load, "count": len(load),
                                 "ok": sum(1 for item in load if item["ok"]),
                                 "non_200": sum(1 for item in load if item["status"] != 200)})
    if args.tail_seconds:
        tail_lines = len(r82_api.read_lines(log_path))
        tail_started = time.time()
        time.sleep(args.tail_seconds)
        snap("tail", tail_lines, tail_started)

    if session is not None:
        try:
            stack.close_session(session)
        except Exception:  # noqa: BLE001 - close failure is not this window's subject
            pass
    end_capture = capture(stack, worker)

    # The diagnostic sink is written by the worker asynchronously; read it once
    # after a short settle and slice by the recorded timestamps, so a 37 ms burst
    # is not observed before its events reach the file.
    time.sleep(1.0)
    events_all = stack.sink_events(worker, diag_dir)
    for name, section in sections.items():
        t_from, t_to = section_times[name]
        events = sink_slice(events_all, t_from * 1000.0, t_to * 1000.0)
        section.update({
            "sink_commands": command_counts(events),
            "sink_get_database_state_durations": durations(events, "get_database_state"),
            "sink_get_database_state_results": result_counts(events, "get_database_state"),
            "sink_validate_session": command_counts(events).get("validate_session", 0),
            "sink_validate_lease": command_counts(events).get("validate_lease", 0),
            "sink_validate_lease_request_ids": [
                event.get("request_id") for event in events
                if event.get("event") == "authority_rpc_link"
                and event.get("command") == "validate_lease"],
            "sink_validate_lease_parent_ids": [
                event.get("parent_request_id") for event in events
                if event.get("event") == "authority_rpc_link"
                and event.get("command") == "validate_lease"],
            "sink_renew": command_counts(events).get("renew", 0),
            "sink_events": r82_api.redact(events),
        })
    return {
        "worker": worker,
        "idle_seconds": args.seconds,
        "sections": sections,
        "session_read": session_read,
        "captures": {"start": start_capture, "end": end_capture},
        "log_lines": {"before": before_lines},
        "timestamps": {"started": started},
    }


def worker_trace_aggregate(stack: r82_api.Stack, worker: str) -> dict:
    lines = r82_api.read_lines(stack.worker_log(worker))
    trace = r82_api.parse_trace(lines)
    return {"trace_lines": len(trace),
            "polled": sum(item["polled"] for item in trace),
            "ok": sum(item["ok"] for item in trace),
            "revoked": sum(item["revoked"] for item in trace),
            "mismatch": sum(item["mismatch"] for item in trace),
            "revoked_lines": [line for line in lines
                              if "event=lease_revalidation outcome=revoked" in line]}


def cmd_revoke(stack: r82_api.Stack, args) -> dict:
    worker = args.worker
    log_path = stack.worker_log(worker)
    interval_ms = args.interval_ms
    second = None
    second_worker = None
    second_before = None
    if args.second_database:
        database = {"namespace": {"tenant": "local_default", "database": "demo2"},
                    "branch": "main"}
        already = False
        try:
            already = stack.database_state(database).get("mode") == "writer"
        except Exception:  # noqa: BLE001 - a missing database is not an error here
            already = False
        if already:
            status, document = 200, {"ok": True, "note": "already writer"}
        else:
            status, document = stack.create_database(database, "r82-g0-3-second")
        second = {"database": database, "status": status,
                  "ok": bool(document.get("ok")),
                  "error": r82_api.redact(document.get("error"))}
        if second["ok"]:
            try:
                second_state = stack.database_state(database)
                second["authority"] = r82_api.redact(second_state)
                second_worker = (second_state.get("binding") or {}).get("worker_id")
                # Read one row and close the session: the database stays resident and
                # polled, while the platform holds no seat of its own for it.
                second_session = stack.open_session(database)
                read_status, read_document = stack.query(second_session, COUNT_SQL)
                second["read"] = {"status": read_status,
                                  "rows": (read_document.get("result") or [[None]])[0][0]}
                stack.close_session(second_session)
                if second_worker:
                    second_before = worker_trace_aggregate(stack, second_worker)
            except Exception as error:  # noqa: BLE001
                second["setup_error"] = "%s: %s" % (type(error).__name__, error)

    session = stack.open_session()
    read_before = stack.query(session, COUNT_SQL)
    state_before = stack.worker_state(worker)
    entry_before = stack.database_entry(state_before)
    authority_before = stack.database_state()
    epoch = authority_before["epoch"]
    before_lines = len(r82_api.read_lines(log_path))
    before_metrics = stack.metrics()
    before_chain = stack.audit_chain()
    before_journal = len(stack.journal_records())
    wait_deferred_quiet(stack)

    # Phase-align the revoke with the 50 ms pass: wait for a fresh trace line so
    # the next pass starts about one interval after the revoke, inside the window
    # where the control plane has not reconciled yet.
    aligned_ms = None
    if args.align_pass:
        probe_start = time.time()
        base = len(r82_api.read_lines(log_path))
        align_deadline = probe_start + 3.0
        while time.time() < align_deadline:
            if len(r82_api.read_lines(log_path)) > base:
                aligned_ms = round((time.time() - probe_start) * 1000, 2)
                break
            time.sleep(0.002)
    started = time.time()
    revoke_status, revoke_document = stack.revoke(epoch)
    invalidation_ms = None
    revoked_lines = []
    responses = []
    first_non_200 = None
    immediate = None
    deadline = started + args.timeout_seconds
    while time.time() < deadline:
        time.sleep(args.poll_ms / 1000.0)
        new = r82_api.read_lines(log_path)[before_lines:]
        seen = None
        for line in new:
            if "event=lease_revalidation outcome=revoked" in line:
                seen = line
        if seen is not None and invalidation_ms is None:
            invalidation_ms = (time.time() - started) * 1000.0
            revoked_lines.append(seen)
            # Capture inside the revoked window: the control plane re-grants within
            # about one reconcile interval, and the frozen assertions describe the
            # state before that re-grant.
            immediate = {"t_ms": round(invalidation_ms, 1),
                         "worker_state": stack.database_entry(
                             stack.worker_state(worker)),
                         "authority": r82_api.redact(stack.database_state())}
            if args.write_check:
                write_status, write_document = stack.execute(
                    session,
                    "INSERT INTO threads (id,title,cwd,created_at,updated_at,message_count,hidden,archived) "
                    "VALUES ('r82-am12','x','/workspace/issue82',1,1,0,0,0)")
                immediate["write"] = {
                    "status": write_status, "ok": bool(write_document.get("ok")),
                    "error": r82_api.redact(write_document.get("error")),
                    "body": r82_api.redact(write_document)}
        status, document = stack.query(session, COUNT_SQL)
        rows = document.get("result") if status == 200 and document.get("ok") else None
        elapsed = (time.time() - started) * 1000.0
        responses.append({"t_ms": round(elapsed, 1), "status": status,
                          "ok": bool(document.get("ok")), "rows": rows,
                          "error": r82_api.redact(document.get("error"))})
        if first_non_200 is None and status != 200:
            first_non_200 = responses[-1]
        if first_non_200 is not None and invalidation_ms is not None:
            break

    # AM-9: wait the frozen budget, then collect every named signal.
    time.sleep(max(0.0, args.signal_wait_ms / 1000.0))
    quiet = wait_deferred_quiet(stack)
    state_after = stack.worker_state(worker)
    entry_after = stack.database_entry(state_after)
    authority_after = stack.database_state()
    signals = capture(stack, worker)
    # A late sample separates "sweep still running" from "never released".
    time.sleep(max(0.0, args.late_wait_ms / 1000.0))
    quiet_late = wait_deferred_quiet(stack)
    signals_late = capture(stack, worker)

    seat_zero_ms = None
    seat_seen = []
    if args.seat_wait_seconds:
        seat_deadline = time.time() + args.seat_wait_seconds
        while time.time() < seat_deadline:
            seats = stack.metrics().get("session_seats")
            seat_seen.append({"t_ms": round((time.time() - started) * 1000, 1), "seats": seats})
            if seats == 0:
                seat_zero_ms = round((time.time() - started) * 1000, 1)
                break
            time.sleep(0.25)
    second_after = None
    if second is not None and second.get("ok"):
        try:
            second_session = stack.open_session(second["database"])
            read_status, read_document = stack.query(second_session, COUNT_SQL)
            second_after = {"read": {"status": read_status,
                                     "rows": (read_document.get("result") or [[None]])[0][0]},
                            "error": r82_api.redact(read_document.get("error"))}
            if second_worker:
                second_after["worker_trace"] = worker_trace_aggregate(stack, second_worker)
            stack.close_session(second_session)
        except Exception as error:  # noqa: BLE001
            second_after = {"error": "%s: %s" % (type(error).__name__, error)}

    open_status, open_document = stack.sql("/v1/sql/open", {"database": stack.database})
    write_result = None
    if args.write_check and first_non_200 is not None:
        write_status, write_document = stack.execute(
            session,
            "INSERT INTO threads (id,title,cwd,created_at,updated_at,message_count,hidden,archived) "
            "VALUES ('r82-am12-late','x','/workspace/issue82',1,1,0,0,0)")
        write_result = {"status": write_status, "ok": bool(write_document.get("ok")),
                        "error": r82_api.redact(write_document.get("error")),
                        "body": r82_api.redact(write_document)}
    close_error = None
    try:
        stack.close_session(session)
    except Exception as error:  # noqa: BLE001 - the session may already be gone
        close_error = "%s: %s" % (type(error).__name__, error)
    new_journal = stack.journal_records()[before_journal:]
    touched = []
    for record in new_journal:
        payload = record.get("payload") or {}
        for key, value in (payload.get("set") or {}).items():
            touched.append({"key": key, "action": value.get("action"),
                            "state": value.get("state"),
                            "business_outcome": value.get("business_outcome"),
                            "may_have_committed": value.get("may_have_committed"),
                            "execution_completed": value.get("execution_completed"),
                            "execution_proven": value.get("execution_proven"),
                            "ambiguous": value.get("ambiguous"),
                            "decision": value.get("decision"),
                            "cleanup_outcome": value.get("cleanup_outcome")})
    lines = r82_api.read_lines(log_path)
    events = sink_slice(stack.sink_events(worker, pathlib.Path(args.diag_dir)),
                        started * 1000.0, time.time() * 1000.0)
    return {
        "worker": worker,
        "interval_ms": interval_ms,
        "revoke": {"epoch": epoch, "status": revoke_status,
                   "result": r82_api.redact(revoke_document.get("result")),
                   "error": r82_api.redact(revoke_document.get("error"))},
        "invalidation_ms_after_revoke": invalidation_ms,
        "invalidation_budget_ms": 2 * interval_ms + 300,
        "lease_revalidation_lines": revoked_lines,
        "trace_lines_in_case": r82_api.parse_trace(lines[before_lines:]),
        "read_before": {"status": read_before[0],
                        "rows": (read_before[1].get("result") or [[None]])[0][0]},
        "immediate": immediate,
        "responses": responses,
        "first_non_200_after_revoke": first_non_200,
        "worker_state_before": entry_before,
        "worker_state_after": entry_after,
        "authority_before": {"epoch": authority_before.get("epoch"),
                             "mode": authority_before.get("mode"),
                             "binding": r82_api.redact(authority_before.get("binding"))},
        "authority_after": {"epoch": authority_after.get("epoch"),
                            "mode": authority_after.get("mode"),
                            "binding": r82_api.redact(authority_after.get("binding"))},
        "open_after": {"status": open_status, "ok": bool(open_document.get("ok")),
                       "error": r82_api.redact(open_document.get("error"))},
        "align_pass_ms": aligned_ms,
        "seat_zero_ms": seat_zero_ms,
        "seat_samples": seat_seen[-20:],
        "write_after": write_result,
        "close_error": close_error,
        "signals": signals,
        "signals_late": signals_late,
        "quiet": quiet,
        "quiet_late": quiet_late,
        "metrics_before": r82_api.redact({
            "session_seats": before_metrics.get("session_seats"),
            "active_permits": before_metrics.get("active_permits"),
            "unknown_held_permits": before_metrics.get("unknown_held_permits"),
            "deferred_durability": before_metrics.get("deferred_durability"),
            "deferred_session_close": before_metrics.get("deferred_session_close"),
        }),
        "audit_chain_before": before_chain,
        "audit_chain_after": signals["audit_chain"],
        "journal_new_records": touched,
        "second_database": second,
        "second_database_before_trace": second_before,
        "second_database_after": second_after,
        "sink_window": {"commands": command_counts(events),
                        "get_database_state": result_counts(events, "get_database_state"),
                        "get_database_state_durations": durations(events, "get_database_state"),
                        "validate_session": command_counts(events).get("validate_session", 0),
                        "validate_lease": command_counts(events).get("validate_lease", 0)},
    }


def cmd_renew_window(stack: r82_api.Stack, args) -> dict:
    worker = args.worker
    log_path = stack.worker_log(worker)
    session = stack.open_session()
    stack.query(session, COUNT_SQL)
    authority_before = stack.database_state()
    before_lines = len(r82_api.read_lines(log_path))
    started = time.time()
    hrana = import_hrana()
    client = hrana_client(pathlib.Path(args.connection), hrana)
    pipelines = []
    renews = []
    try:
        for _ in range(args.pipelines):
            pipelines.append(f1_once(client, hrana))
            if args.renews and len(renews) < args.renews:
                current = stack.database_state()
                binding = current.get("binding")
                if binding is not None:
                    status, document = stack.renew(binding,
                                                   binding["renewal_sequence"] + 1,
                                                   max(30000, current.get("remaining_ttl_ms") or 0))
                    renews.append({"status": status, "ok": bool(document.get("ok")),
                                   "error": r82_api.redact(document.get("error"))})
                time.sleep(args.renew_gap_ms / 1000.0)
    finally:
        client.close()
    survivor_status, survivor_document = stack.query(session, COUNT_SQL)
    authority_mid = stack.database_state()
    deadline = started + args.seconds
    if deadline > time.time():
        time.sleep(deadline - time.time())
    lines = r82_api.read_lines(log_path)
    events = stack.sink_events(worker, pathlib.Path(args.diag_dir))
    window_events = sink_slice(events, started * 1000.0, time.time() * 1000.0)
    try:
        stack.close_session(session)
    except Exception:  # noqa: BLE001
        pass
    authority_after = stack.database_state()
    return {
        "worker": worker,
        "seconds": round(time.time() - started, 3),
        "authority_before": {"epoch": authority_before.get("epoch"),
                             "renewal_sequence": (authority_before.get("binding") or {}).get("renewal_sequence"),
                             "remaining_ttl_ms": authority_before.get("remaining_ttl_ms")},
        "authority_mid": {"epoch": authority_mid.get("epoch"),
                          "renewal_sequence": (authority_mid.get("binding") or {}).get("renewal_sequence"),
                          "remaining_ttl_ms": authority_mid.get("remaining_ttl_ms")},
        "authority_after": {"epoch": authority_after.get("epoch"),
                            "renewal_sequence": (authority_after.get("binding") or {}).get("renewal_sequence"),
                            "remaining_ttl_ms": authority_after.get("remaining_ttl_ms")},
        "trace": r82_api.parse_trace(lines[before_lines:]),
        "lease_revalidation_lines": [line for line in lines[before_lines:]
                                     if "event=lease_revalidation" in line],
        "pipelines": {"count": len(pipelines),
                      "ok": sum(1 for item in pipelines if item["ok"]),
                      "non_200": sum(1 for item in pipelines if item["status"] != 200)},
        "out_of_band_renews": renews,
        "sink_commands": command_counts(window_events),
        "sink_renew_results": result_counts(window_events, "renew"),
        "session_survived": {"status": survivor_status,
                             "rows": (survivor_document.get("result") or [[None]])[0][0]},
        "signals": capture(stack, worker),
    }


def cmd_cursor(stack: r82_api.Stack, args) -> dict:
    worker = args.worker
    log_path = stack.worker_log(worker)
    database = stack.database
    if args.database:
        database = {"namespace": {"tenant": "local_default", "database": args.database},
                    "branch": "main"}
    hrana = import_hrana()
    client = hrana_client(pathlib.Path(args.connection), hrana)
    first = client.cursor_json(args.sql)
    parsed_first = hrana.parse_cursor_json(first.body)
    authority = stack.database_state(database)
    before_lines = len(r82_api.read_lines(log_path))
    revoke_status, revoke_document = stack.revoke(authority["epoch"], database)
    invalidation_seen = False
    deadline = time.time() + args.timeout_seconds
    while time.time() < deadline:
        for line in r82_api.read_lines(log_path)[before_lines:]:
            if "event=lease_revalidation outcome=revoked" in line:
                invalidation_seen = True
        if invalidation_seen:
            break
        time.sleep(0.05)
    page = client.cursor_json(args.sql, baton=parsed_first.baton)
    parsed_page = hrana.parse_cursor_json(page.body)
    close = None
    if parsed_first.baton:
        close_response = client.close_cursor(parsed_first.baton, "json")
        close = {"status": close_response.status,
                 "body_head": close_response.body[:600].decode("utf-8", "replace"),
                 "parsed": vars(hrana.parse_cursor_json(close_response.body))}
    client.close()
    open_status, open_document = stack.sql("/v1/sql/open", {"database": stack.database})
    return {
        "worker": worker,
        "sql": args.sql,
        "database": database,
        "first_page": {"status": first.status, "rows": parsed_first.rows,
                       "frames": parsed_first.frames, "errors": parsed_first.errors,
                       "baton": bool(parsed_first.baton)},
        "revoke": {"status": revoke_status,
                   "result": r82_api.redact(revoke_document.get("result")),
                   "error": r82_api.redact(revoke_document.get("error"))},
        "invalidation_seen": invalidation_seen,
        "second_page": {"status": page.status, "rows": parsed_page.rows,
                        "frames": parsed_page.frames, "errors": parsed_page.errors,
                        "body_head": page.body[:600].decode("utf-8", "replace")},
        "cursor_close": close,
        "open_after": {"status": open_status, "ok": bool(open_document.get("ok")),
                       "error": r82_api.redact(open_document.get("error"))},
        "align_pass_ms": aligned_ms,
        "seat_zero_ms": seat_zero_ms,
        "seat_samples": seat_seen[-20:],
        "signals": capture(stack, worker),
    }


def cmd_grant_supersede(stack: r82_api.Stack, args) -> dict:
    worker = args.worker
    log_path = stack.worker_log(worker)
    session = stack.open_session()
    read_before = stack.query(session, COUNT_SQL)
    authority_before = stack.database_state()
    binding = authority_before["binding"]
    before_lines = len(r82_api.read_lines(log_path))
    started = time.time()
    target = args.target_worker
    status, document = stack.grant(target, authority_before["epoch"] + 1,
                                   authority_before["epoch"],
                                   max(30000, authority_before.get("remaining_ttl_ms") or 0),
                                   "r82-supersede")
    invalidation_ms = None
    revoked_lines = []
    responses = []
    deadline = started + args.timeout_seconds
    while time.time() < deadline:
        time.sleep(args.poll_ms / 1000.0)
        new = r82_api.read_lines(log_path)[before_lines:]
        if invalidation_ms is None:
            for line in new:
                if "event=lease_revalidation outcome=revoked" in line:
                    invalidation_ms = (time.time() - started) * 1000.0
                    revoked_lines.append(line)
        read_status, read_document = stack.query(session, COUNT_SQL)
        responses.append({"t_ms": round((time.time() - started) * 1000.0, 1),
                          "status": read_status, "ok": bool(read_document.get("ok")),
                          "rows": (read_document.get("result") or [[None]])[0][0]
                          if read_status == 200 else None,
                          "error": r82_api.redact(read_document.get("error"))})
        if invalidation_ms is not None and read_status != 200:
            break
    authority_after = stack.database_state()
    state_after = stack.worker_state(worker)
    try:
        stack.close_session(session)
    except Exception:  # noqa: BLE001
        pass
    return {
        "worker": worker,
        "target_worker": target,
        "grant": {"status": status, "ok": bool(document.get("ok")),
                  "result": r82_api.redact(document.get("result")),
                  "error": r82_api.redact(document.get("error"))},
        "invalidation_ms_after_grant": invalidation_ms,
        "lease_revalidation_lines": revoked_lines,
        "trace_lines_in_case": r82_api.parse_trace(r82_api.read_lines(log_path)[before_lines:]),
        "read_before": {"status": read_before[0],
                        "rows": (read_before[1].get("result") or [[None]])[0][0]},
        "responses": responses,
        "authority_before": {"epoch": authority_before.get("epoch"),
                             "binding": r82_api.redact(binding)},
        "authority_after": {"epoch": authority_after.get("epoch"),
                            "binding": r82_api.redact(authority_after.get("binding"))},
        "worker_state_after": stack.database_entry(state_after),
        "signals": capture(stack, worker),
    }


def cmd_signals(stack: r82_api.Stack, args) -> dict:
    wait_deferred_quiet(stack)
    return {"worker": args.worker, "signals": capture(stack, args.worker)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--connection", required=True)
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--diag-dir", default="/private/tmp/r82/r82v/diag")
    parser.add_argument("--out", required=True)
    parser.add_argument("--worker", default="worker-a")
    sub = parser.add_subparsers(dest="command", required=True)

    window = sub.add_parser("window")
    window.add_argument("--seconds", type=float, default=32.0)
    window.add_argument("--burst", type=int, default=20)
    window.add_argument("--load", type=int, default=0)
    window.add_argument("--tail-seconds", type=float, default=0.0)
    window.add_argument("--session-read", action="store_true")

    revoke = sub.add_parser("revoke")
    revoke.add_argument("--interval-ms", type=int, default=50)
    revoke.add_argument("--timeout-seconds", type=float, default=8.0)
    revoke.add_argument("--poll-ms", type=float, default=20.0)
    revoke.add_argument("--signal-wait-ms", type=float, default=0.0)
    revoke.add_argument("--late-wait-ms", type=float, default=5000.0)
    revoke.add_argument("--align-pass", action="store_true")
    revoke.add_argument("--seat-wait-seconds", type=float, default=45.0)
    revoke.add_argument("--write-check", action="store_true")
    revoke.add_argument("--second-database", action="store_true")

    renew = sub.add_parser("renew-window")
    renew.add_argument("--seconds", type=float, default=20.0)
    renew.add_argument("--pipelines", type=int, default=40)
    renew.add_argument("--renews", type=int, default=0)
    renew.add_argument("--renew-gap-ms", type=float, default=1500.0)

    cursor = sub.add_parser("cursor")
    cursor.add_argument("--sql", default=H1_SQL)
    cursor.add_argument("--database", default=None)
    cursor.add_argument("--timeout-seconds", type=float, default=8.0)

    supersede = sub.add_parser("grant-supersede")
    supersede.add_argument("--target-worker", default="worker-b")
    supersede.add_argument("--timeout-seconds", type=float, default=8.0)
    supersede.add_argument("--poll-ms", type=float, default=20.0)
    supersede.add_argument("--late-wait-ms", type=float, default=5000.0)

    signals = sub.add_parser("signals")

    args = parser.parse_args()
    stack = r82_api.load(args.connection, args.run_dir)
    document = {"window": cmd_window, "revoke": cmd_revoke,
                "renew-window": cmd_renew_window, "cursor": cmd_cursor,
                "grant-supersede": cmd_grant_supersede,
                "signals": cmd_signals}[args.command](stack, args)
    filtered, hits = r82_api.redact_with_hits(document)
    filtered["redaction"] = {"filtered_fields": len(hits), "names": sorted(set(hits))}
    pathlib.Path(args.out).write_text(json.dumps(filtered, indent=2, ensure_ascii=False) + "\n")
    summary = {"command": args.command, "out": args.out,
               "filtered_fields": len(hits)}
    if args.command == "window":
        idle = (document.get("sections") or {}).get("idle") or {}
        burst = (document.get("sections") or {}).get("burst") or {}
        summary.update({"idle_seconds": idle.get("seconds"),
                        "trace_lines": len(idle.get("trace") or []),
                        "polled_sum": sum(item["polled"] for item in idle.get("trace") or []),
                        "burst_ok": burst.get("ok"), "burst_count": burst.get("count")})
    if args.command == "revoke":
        summary.update({"invalidation_ms": document.get("invalidation_ms_after_revoke"),
                        "first_non_200": document.get("first_non_200_after_revoke")})
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
