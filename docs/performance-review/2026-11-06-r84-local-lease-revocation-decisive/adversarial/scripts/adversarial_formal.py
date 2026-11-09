#!/usr/bin/env python3
"""r84 adversarial subset executor (AM-1 / AM-2 / AM-5 / AM-9 / AM-12).

The frozen authority for this file is
`docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/`
(`adversarial.md`, `criteria.json` `correctness.adversarial.items`,
`gate0.md` G0-3, `protocol.md` §12).  Nothing in `prototypes/` is modified:
every leg starts a fresh launcher stack from the candidate binaries, in a fresh
run directory, on a fresh volume, and only observes/steers processes through
signals and the public control planes.

The heavy lifting (stack launch, environment assembly, signed startup intent,
replacement worker, audit chain, tails) is reused from the already-frozen
crash-recovery driver `crash-recovery/scripts/cr_formal.py` so the adversarial
legs are executed by the same, already-reviewed machinery.

Usage examples are in `run-am*.sh` next to this file.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import pathlib
import signal
import subprocess
import sys
import time
import uuid

HERE = pathlib.Path(__file__).resolve()
EVIDENCE = HERE.parents[2]  # .../<round>/
CR_FORMAL = EVIDENCE / "crash-recovery" / "scripts" / "cr_formal.py"


def load_module(path: pathlib.Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CRF = load_module(CR_FORMAL, "cr_formal")
Stack = CRF.Stack
Tail = CRF.Tail
now_utc = CRF.now_utc
sha256_file = CRF.sha256_file
redact = CRF.redact
http = CRF.http
audit_chain = CRF.audit_chain
epoch_of = CRF.epoch_of
parse_summary = CRF.parse_summary
signed_payload = CRF.signed_payload
read_signed_private = CRF.read_signed_private
recorded_argv = CRF.recorded_argv

NON_200 = (403, 409, 502, 503)
SECTION1 = (
    # ordered: the first matching worker text decides the expectation
    ("unknown worker session", 502, "upstream_rejected"),
    ("worker session closing", 502, "upstream_rejected"),
    ("local ownership revoked or detached", 503, "sql_unavailable"),
)


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def write_json(path: pathlib.Path, document) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, ensure_ascii=False, indent=1, sort_keys=False) + "\n")


def read_text(path: pathlib.Path) -> str:
    try:
        return path.read_text(errors="replace")
    except FileNotFoundError:
        return ""


def tail_since(path: pathlib.Path, offset: int) -> tuple[list[str], int]:
    """Return (new lines, new offset) without ever seeking backwards."""
    try:
        size = path.stat().st_size
    except FileNotFoundError:
        return [], offset
    if size < offset:
        offset = 0
    if size == offset:
        return [], offset
    with open(path, "rb") as handle:
        handle.seek(offset)
        chunk = handle.read(size - offset)
    return chunk.decode("utf-8", "replace").splitlines(), size


def classify_section1(worker_text: str | None, status, code) -> dict:
    """The frozen classification matrix is a function of the worker text."""
    row = None
    if worker_text:
        for phrase, expected_status, expected_code in SECTION1:
            if phrase in worker_text:
                row = {"worker_text_contains": phrase, "expected_http": expected_status,
                       "expected_code": expected_code}
                break
    if row is None:
        return {"matched": False, "worker_text": worker_text, "http": status, "code": code,
                "judgement": "no section-1 row matched the recorded worker text"}
    return {
        "matched": True,
        "worker_text": worker_text,
        "row": row,
        "http": status,
        "code": code,
        "http_matches": status == row["expected_http"],
        "code_matches": code == row["expected_code"],
        "judgement": "expected" if (status == row["expected_http"]
                                    and code == row["expected_code"]) else "mismatch",
    }


def worker_text_from_platform_log(path: pathlib.Path, offset: int) -> dict:
    """The platform log keeps the raw worker text on its failure line."""
    lines, new_offset = tail_since(path, offset)
    found = []
    for line in lines:
        marker = "worker_error="
        if marker in line:
            found.append({"line": line.strip()[:1200],
                          "worker_error": line.split(marker, 1)[1].strip()[:800]})
    return {"lines": lines, "worker_errors": found, "new_offset": new_offset}


def journal_operations(run_dir: pathlib.Path) -> dict:
    """Replay the operation journal's set/remove deltas into final records."""
    path = run_dir / "platform" / "operations" / "journal"
    operations: dict[str, dict] = {}
    revisions = 0
    applied = 0
    try:
        lines = path.read_text(errors="replace").splitlines()
    except FileNotFoundError:
        lines = []
    parsed = []
    for line in lines:
        if not line.strip():
            continue
        try:
            payload = json.loads(line).get("payload") or {}
        except ValueError:
            continue
        if not isinstance(payload, dict) or "revision" not in payload:
            continue
        parsed.append(payload)
    parsed.sort(key=lambda item: item.get("revision") or 0)
    for payload in parsed:
        revisions = max(revisions, int(payload.get("revision") or 0))
        for operation_id, record in (payload.get("set") or {}).items():
            operations[operation_id] = record
            applied += 1
        for operation_id in payload.get("remove") or []:
            operations.pop(operation_id, None)
    return {"path": str(path), "journal_lines": len(lines), "revisions": revisions,
            "applied_set_entries": applied, "operations": operations}


def operations_for(operations: dict, action: str, since_revision: int | None = None) -> list[dict]:
    found = [record for record in operations.values() if record.get("action") == action]
    found.sort(key=lambda record: record.get("started_unix_ms") or 0)
    return found


def metrics_record(stack: Stack) -> dict:
    snapshot = stack.metrics()
    envelope = snapshot.get("metrics") if snapshot.get("status") == 200 else None
    # /v1/metrics answers with the management envelope {version, request_id, ok,
    # result, error}; the published account lives under `result`.
    metrics = envelope.get("result") if isinstance(envelope, dict) else None
    keys = {}
    if isinstance(metrics, dict):
        keys = {
            "session_seats": metrics.get("session_seats"),
            "active_permits": metrics.get("active_permits"),
            "unknown_held_permits": metrics.get("unknown_held_permits"),
            "deferred_durability": metrics.get("deferred_durability"),
            "deferred_session_close": metrics.get("deferred_session_close"),
            "audit": (metrics.get("audit") or {}).get("durability_source"),
            "rejection_reasons_total": metrics.get("rejection_reasons_total"),
        }
    return {"status": snapshot.get("status"), "error_text": snapshot.get("error_text"),
            "keys": keys, "raw": metrics, "envelope_keys": list(envelope)[:12]
            if isinstance(envelope, dict) else None}


def worker_metrics(stack: Stack, worker_id: str) -> dict:
    entry = stack.worker_control[worker_id]
    body = {"version": 1, "request_id": uuid.uuid4().hex,
            "command": {"command": "get_metrics"}}
    status, reply, error = http("POST", entry["address"] + "/control", entry["token"],
                                body, 30.0)
    result = (reply or {}) if status == 200 else {}
    if status == 200 and isinstance(reply, dict) and "result" in reply:
        result = reply.get("result") or {}
    retirement = (result or {}).get("retirement") or {}
    return {
        "status": status, "error_text": error,
        "sessions": (result or {}).get("sessions"),
        "ownership_failures": (result or {}).get("ownership_failures"),
        "ownership_failures_count": (result or {}).get("ownership_failures_count"),
        "retirement": retirement,
        "retirement_checks": {
            "available_true": retirement.get("available") is True,
            "retiring_databases": retirement.get("retiring_databases"),
            "quarantined_databases": retirement.get("quarantined_databases"),
            "quarantine_tombstones": retirement.get("quarantine_tombstones"),
            "pending_statements": retirement.get("pending_statements"),
            "pending_io": retirement.get("pending_io"),
            "retained_engines": retirement.get("retained_engines"),
            "retained_connections": retirement.get("retained_connections"),
            "native_instances": retirement.get("native_instances"),
            "instances_len": len(retirement.get("instances") or []),
            "native_matches_instances": retirement.get("native_instances")
            == len(retirement.get("instances") or []),
        },
    }


# ---------------------------------------------------------------------------
# worker state sampling
# ---------------------------------------------------------------------------
class Sampler:
    """Polls the worker's get_worker_state and the worker stderr trace."""

    def __init__(self, stack: Stack, worker_id: str):
        self.stack = stack
        self.worker_id = worker_id
        self.log = stack.logs[worker_id] if hasattr(stack, "logs") else None
        # `Tail` keeps partial lines in a buffer: polling a log that is still being
        # written must never split a trace line (a truncated
        # `level=warn event=lease_revalidation outcome=revoked reason=redeemed` line
        # would silently defeat every marker assertion).
        self.tail = Tail(self.log) if self.log is not None else None
        self.samples: list[dict] = []
        self.trace: list[dict] = []
        self.errors: list[dict] = []
        self.before: list[dict] = []

    def begin_window(self) -> None:
        """Drain the pre-window trace and start counting only from here.

        Without this the marker arrays of AM-5 would also count revocation lines
        printed before the SIGSTOP, and the latency of AM-1's first
        `outcome=revoked` line would be measured against read-time instead of
        print-time.
        """
        self.collect_trace()
        self.before = self.trace
        self.trace = []
        self.samples = []
        self.errors = []

    def poll(self) -> dict:
        started = time.monotonic()
        state = self.stack.worker_state(self.worker_id, timeout=5.0)
        finished = time.monotonic()
        entry = epoch_of(state.get("databases") or [], self.stack.database)
        sample = {
            "t_mono": round(started, 6),
            "completed_mono": round(finished, 6),
            "elapsed_ms": round((finished - started) * 1000.0, 3),
            "status": state.get("status"),
            "mode": (entry or {}).get("mode"),
            "epoch": (entry or {}).get("epoch"),
            "remaining_ttl_ms": (entry or {}).get("remaining_ttl_ms"),
            "databases": len(state.get("databases") or []),
            "error_text": state.get("error_text"),
        }
        if state.get("status") != 200:
            self.errors.append(sample)
        self.samples.append(sample)
        self.collect_trace()
        return sample

    def collect_trace(self) -> None:
        if self.tail is None:
            return
        for line in self.tail.new_lines():
            if ("lease_revalidation" in line or "NATIVE_LEASE" in line
                    or "pass_failed" in line or "NATIVE_LEASE_EXPIRED" in line):
                self.trace.append({"t_mono": round(time.monotonic(), 6), "line": line})

    def summary(self) -> dict:
        gaps = []
        previous = None
        for sample in self.samples:
            if previous is not None:
                gaps.append(sample["t_mono"] - previous)
            previous = sample["t_mono"]
        ordered = sorted(gaps)
        def percentile(value: float):
            if not ordered:
                return None
            index = min(len(ordered) - 1, int(round(value * (len(ordered) - 1))))
            return round(ordered[index] * 1000.0, 3)

        def find(**conditions) -> dict | None:
            for sample in self.samples:
                if all(sample.get(key) == value for key, value in conditions.items()):
                    return sample
            return None

        return {
            "samples": len(self.samples),
            "interval_ms": {"median": percentile(0.5), "p95": percentile(0.95),
                            "max": round(max(ordered) * 1000.0, 3) if ordered else None},
            "error_samples": len(self.errors),
            "first_revoked": find(mode="revoked"),
            "first_acquiring": find(mode="acquiring"),
            "trace_lines": len(self.trace),
        }


def trace_find(sampler: Sampler, needle: str) -> list[dict]:
    return [entry for entry in sampler.trace if needle in entry["line"]]


def trace_markers(sampler: Sampler) -> dict:
    expired = [index + 1 for index, entry in enumerate(sampler.trace)
               if "NATIVE_LEASE_EXPIRED" in entry["line"]]
    revoked = [index + 1 for index, entry in enumerate(sampler.trace)
               if "event=lease_revalidation outcome=revoked" in entry["line"]
               or "outcome=revoked database=" in entry["line"]]
    return {"native_lease_expired": expired, "lease_revalidation_revoked": revoked}


def poll_until(sampler: Sampler, predicate, timeout: float,
               fast_seconds: float = 10.0, fast_sleep: float = 0.0,
               slow_sleep: float = 0.02) -> dict:
    started = time.monotonic()
    while time.monotonic() - started < timeout:
        sample = sampler.poll()
        if predicate(sampler, sample):
            return {"reached": True, "seconds": round(time.monotonic() - started, 3),
                    "sample": sample}
        elapsed = time.monotonic() - started
        time.sleep(fast_sleep if elapsed < fast_seconds else slow_sleep)
    return {"reached": False, "seconds": round(time.monotonic() - started, 3)}


# ---------------------------------------------------------------------------
# authority control: grant to another worker (AM-2)
# ---------------------------------------------------------------------------
def grant_to_worker(stack: Stack, worker_id: str, epoch_before: int,
                    ttl_ms: int = 30000) -> dict:
    """Challenge + Grant(worker_id, epoch_before+1), exactly the authority API."""
    grant_intent = {
        "database": stack.database,
        "worker_id": worker_id,
        "epoch": epoch_before + 1,
        "expected_epoch": epoch_before,
        "lease_id": "am2-" + uuid.uuid4().hex[:16],
        "ttl_ms": ttl_ms,
        "role": "writer",
    }
    # `AuthorityCommand::Challenge` takes a `LeaseIntent`
    # (`{kind:"grant", intent:<GrantIntent>}`) while `GrantRequest.intent` is a bare
    # `GrantIntent` with `deny_unknown_fields`; both shapes are taken from
    # `src/ownership/types.rs:103-138`.
    lease_intent = {"kind": "grant", "intent": grant_intent}
    challenge = stack.authority({"command": "challenge", "intent": lease_intent},
                                timeout=20.0)
    nonce = (challenge.get("result") or {}).get("nonce")
    record = {"intent": grant_intent, "lease_intent": lease_intent,
              "challenge": challenge, "nonce_present": bool(nonce)}
    if not nonce:
        record["grant"] = None
        return record
    request_id = uuid.uuid4().hex
    body = {"version": 1, "request_id": request_id,
            "command": {"command": "grant",
                        "request": {"request_id": request_id, "nonce": nonce,
                                    "intent": grant_intent}}}
    started = time.monotonic()
    # The authority requires `request.request_id == RpcRequest.request_id`
    # (`server.rs:1263-1268`), so the envelope identity is built here rather than
    # through `Stack.authority`, which mints its own request id.
    status, reply, error_text = http("POST", stack.authority_url, stack.authority_token,
                                     body, 20.0)
    finished = time.monotonic()
    grant = {"status": status, "request_body": body,
             "result": redact((reply or {}).get("result")),
             "error": redact((reply or {}).get("error")), "error_text": error_text}
    record.update({"request_id": request_id, "grant": grant,
                   "t_request_mono": round(started, 6),
                   "t_reply_mono": round(finished, 6),
                   "round_trip_ms": round((finished - started) * 1000.0, 3)})
    return record


# ---------------------------------------------------------------------------
# common leg scaffolding
# ---------------------------------------------------------------------------
def bootstrap(arguments, document: dict, *, need_worker_ids=("worker-a",)):
    """Preflight, launch, layout, verify, seed.  Returns (stack, failure)."""
    out = pathlib.Path(arguments.out)
    out.mkdir(parents=True, exist_ok=True)
    stack = Stack(arguments, out)
    preflight = stack.preflight()
    document["preflight"] = preflight
    floor = stack.environment_ok(preflight)
    document["environment_floor"] = floor
    if not floor["ok"]:
        stack.force_cleanup()
        return stack, "environment below floor (memory/disk/port/ulimit)"
    if not stack.launch():
        document["stack_launch"] = stack.doc.get("stack_launch")
        stack.force_cleanup()
        return stack, "stack did not become ready"
    stack.read_layout()
    document["binaries"] = {
        "platform": {"path": arguments.platform,
                     "sha256": sha256_file(pathlib.Path(arguments.platform))},
        "worker": {"path": arguments.worker,
                   "sha256": sha256_file(pathlib.Path(arguments.worker))},
        "dev_py": {"path": arguments.dev_py,
                   "sha256": sha256_file(pathlib.Path(arguments.dev_py))},
        "seed": {"path": arguments.seed,
                 "sha256": sha256_file(pathlib.Path(arguments.seed))},
    }
    document["stack_verification"] = stack.verify_stack()
    document["fixture_seed"] = stack.seed()
    if document["fixture_seed"]["exit_code"] != 0:
        stack.force_cleanup()
        return stack, "fixture seed failed"
    stack.worker_a_tail = Tail(stack.logs["worker-a"]) if hasattr(stack, "logs") else None
    return stack, None


def fixture_counts(stack: Stack, session: str) -> dict:
    reading = stack.query(
        session,
        "SELECT (SELECT count(*) FROM threads), (SELECT count(*) FROM messages), "
        "(SELECT sum(length(content)) FROM messages), "
        "(SELECT count(*) FROM messages WHERE thread_id='issue28-focus')")
    expected = [201, 8625, 20177069, 8625]
    return {"reading": reading, "expected": expected,
            "ok": reading.get("rows") == expected}


def finish(arguments, document: dict, status: str, reason=None, name: str = "leg.json") -> int:
    out = pathlib.Path(arguments.out)
    document["script_sha256"] = sha256_file(HERE)
    document["status"] = status
    if reason:
        document["reason"] = reason
    document["finished_utc"] = now_utc()
    write_json(out / name, document)
    # Failures still deserve a non-zero exit so a shell driver cannot miss them.
    return 0 if status == "PASS" else 1


# ---------------------------------------------------------------------------
# AM-1 + AM-9
# ---------------------------------------------------------------------------
def leg_am1(arguments) -> int:
    out = pathlib.Path(arguments.out)
    document = {
        "leg": "AM-1",
        "kind": "adversarial-e2e",
        "started_utc": now_utc(),
        "frozen_authority": {
            "adversarial": "adversarial.md §2 AM-1 (lines 53-79)",
            "criteria": "criteria.json correctness.adversarial.items[AM-1]",
            "classification": "adversarial.md §1 (lines 19-41)",
            "seats": "gate0.md G0-3 assertion 5",
        },
        "construction": "native /v1/sql/open -> /v1/sql/query -> authority revoke -> "
                        "get_worker_state poll <=10ms -> /v1/sql/query (expected refusal) "
                        "-> /v1/sql/close (explicit, AM-9 timing precondition)",
        "assertions": [],
        "deviations": [],
    }
    stack, failure = bootstrap(arguments, document)
    if failure:
        return finish(arguments, document, "UNVERIFIED", failure, "am1.json")

    status, session, body, error = stack.open_session()
    document["session_open"] = {"status": status, "error": redact((body or {}).get("error")),
                                "error_text": error,
                                "session_suffix": (session or "")[-6:] if session else None}
    if not session:
        stack.force_cleanup()
        return finish(arguments, document, "UNVERIFIED", "no SQL session", "am1.json")
    stack.session = session
    document["fixture"] = fixture_counts(stack, session)

    reading = stack.query(session, "SELECT id, title FROM threads WHERE id='issue28-focus'")
    document["read_before_revoke"] = reading

    state_before = stack.worker_state("worker-a")
    entry_before = epoch_of(state_before.get("databases") or [], stack.database)
    document["worker_a_before"] = {"status": state_before.get("status"),
                                   "databases": state_before.get("databases")}
    if entry_before is None or not isinstance(entry_before.get("epoch"), int):
        stack.force_cleanup()
        return finish(arguments, document, "UNVERIFIED",
                      "worker-a does not hold the target database before revoke", "am1.json")
    epoch_before = entry_before["epoch"]
    document["epoch_before"] = epoch_before
    document["audit_before"] = audit_chain(stack.run_dir)

    sampler = Sampler(stack, "worker-a")
    sampler.begin_window()
    platform_log = stack.logs["platform"]
    platform_offset = platform_log.stat().st_size if platform_log.exists() else 0

    revoke = stack.revoke(epoch_before)
    document["revoke"] = revoke
    if revoke.get("http_status") != 200:
        stack.force_cleanup()
        return finish(arguments, document, "UNVERIFIED", "authority revoke failed", "am1.json")
    t_revoke_reply = revoke["t_reply_mono"]

    # The frozen step order is revoke -> poll -> *then* the refused statement.  The
    # refusal must be observed while the worker still reports the revoked mode; if the
    # statement were sent after the re-grant it would be a session-moved answer from the
    # fresh epoch, not the post-revocation refusal this item is about.
    def revoked_seen(sampler_ref: Sampler, sample: dict) -> bool:
        return (bool(trace_find(sampler_ref, "reason=redeemed"))
                or (sample.get("mode") == "revoked"
                    and sample.get("remaining_ttl_ms") == 0
                    and sample.get("epoch") == epoch_before))

    poll_3a = poll_until(sampler, revoked_seen, timeout=float(arguments.poll_seconds),
                         fast_seconds=8.0, fast_sleep=0.0, slow_sleep=0.005)
    three_a_early = next((record for record in sampler.samples
                          if record.get("mode") == "revoked"
                          and record.get("remaining_ttl_ms") == 0
                          and record.get("epoch") == epoch_before), None)
    document["phase_3a"] = {"poll": poll_3a, "sample": three_a_early,
                            "summary": sampler.summary()}

    def epoch_seen(sampler_ref: Sampler, _sample: dict) -> bool:
        return any(record.get("epoch") == epoch_before + 1
                   and record.get("mode") in ("acquiring", "writer", "readonly", "draining")
                   for record in sampler_ref.samples)

    document["samples_path"] = "raw/am1-polls.jsonl"
    (out / "raw").mkdir(parents=True, exist_ok=True)

    # assertion 1: <=400 ms trace line
    revoked_lines = trace_find(sampler, "reason=redeemed")
    latency = (round((revoked_lines[0]["t_mono"] - t_revoke_reply) * 1000.0, 3)
               if revoked_lines else None)
    document["phase_3a"]["revoked_line"] = revoked_lines[0] if revoked_lines else None
    document["phase_3a"]["revoked_line_latency_ms"] = latency
    document["assertions"].append({
        "text": "<=400 ms after the revoke reply a line `outcome=revoked reason=redeemed` appears",
        "observed": {"latency_ms": latency,
                     "lines": [entry["line"] for entry in revoked_lines][:4]},
        "pass": bool(revoked_lines) and latency is not None and latency <= 400.0,
    })

    # assertion 2: next statement refused, four-tuple recorded (immediately after 3a)
    refusal = stack.query(session, "SELECT id, title FROM threads WHERE id='issue28-focus'")
    log_delta = worker_text_from_platform_log(platform_log, platform_offset)
    document["platform_log_delta"] = log_delta
    worker_text = (log_delta["worker_errors"] or [{}])[-1].get("worker_error")
    code = (refusal.get("error") or {}).get("code")
    four = classify_section1(worker_text, refusal["status"], code)
    document["refusal_four_tuple"] = four
    document["assertions"].append({
        "text": "the next statement is refused; the (worker text, HTTP, code) four-tuple is "
                "recorded and matches the §1 classification matrix",
        "observed": four,
        "pass": four["matched"] and four["judgement"] == "expected",
    })

    # operation journal evidence for the refused statement
    journal = journal_operations(stack.run_dir)
    document["journal"] = {key: journal[key] for key in
                           ("journal_lines", "revisions", "applied_set_entries")}
    query_records = [record for record in journal["operations"].values()
                     if record.get("action") == "query"]
    document["journal_query_records"] = query_records[-3:]
    not_executed = [record for record in query_records
                    if record.get("state") == "terminal"
                    and record.get("business_outcome") == "not_executed"]
    document["assertions"].append({
        "text": "the refused statement's operation record is terminal/not_executed with "
                "execution_proven=false and may_have_committed=false",
        "observed": {"not_executed_records": len(not_executed),
                     "sample": not_executed[-1] if not_executed else None},
        "pass": bool(not_executed) and all(
            record.get("execution_proven") is False
            and record.get("may_have_committed") is False
            and record.get("ambiguous") is False
            for record in not_executed),
    })

    # assertion 3a / 3b (two separate sampling points, two separate rows).
    # 3b needs the controller's automatic re-grant, which is what the frozen
    # item means by "after the re-grant" (no operator grant is issued here).
    poll_3b = poll_until(sampler, epoch_seen, timeout=float(arguments.poll_seconds),
                        fast_seconds=float(arguments.poll_seconds), fast_sleep=0.01)
    document["phase_3b"] = {"poll": poll_3b, "summary": sampler.summary()}
    with open(out / "raw" / "am1-polls.jsonl", "w") as handle:
        for sample in sampler.samples:
            handle.write(json.dumps(sample, ensure_ascii=False) + "\n")
    with open(out / "raw" / "am1-trace.jsonl", "w") as handle:
        for entry in sampler.trace:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    three_a = next((record for record in sampler.samples
                    if record.get("mode") == "revoked"
                    and record.get("remaining_ttl_ms") == 0
                    and record.get("epoch") == epoch_before), None)
    three_b = next((record for record in sampler.samples
                    if record.get("epoch") == epoch_before + 1
                    and record.get("mode") in ("acquiring", "writer", "readonly", "draining")),
                   None)
    document["assertions"].append({
        "text": "3a: a sampling point has mode=revoked, remaining_ttl_ms=0 and "
                "epoch == the pre-revoke epoch",
        "observed": three_a, "pass": three_a is not None,
    })
    document["assertions"].append({
        "text": "3b: a *different* sampling point after the re-grant has "
                "epoch == pre-revoke epoch + 1 and mode in {acquiring, writer, readonly, draining}",
        "observed": three_b,
        "pass": three_b is not None and three_b is not three_a,
    })

    # assertion 4 / 5: explicit close then seats == 0 within 2 s
    close = stack.close_session(session)
    document["close"] = close
    seats = []
    started = time.monotonic()
    while time.monotonic() - started < 2.0:
        record = metrics_record(stack)
        seats.append({"t_mono": round(time.monotonic(), 6),
                      "session_seats": record["keys"].get("session_seats"),
                      "status": record["status"]})
        if record["keys"].get("session_seats") == 0:
            break
        time.sleep(0.5)
    document["seats_after_close"] = seats
    document["assertions"].append({
        "text": "session_seats == 0 within 2 s after the explicit close (<=500 ms sampling)",
        "observed": seats,
        "pass": bool(seats) and seats[-1]["session_seats"] == 0
        and (seats[-1]["t_mono"] - started) <= 2.0,
    })
    document["assertions"].append({
        "text": "the explicit close was answered (HTTP status recorded; the seat account is "
                "the binding judgement)",
        "observed": close, "pass": close.get("status") is not None,
    })

    # assertion 6: no isolation / outcome_unknown / may_have_committed
    document["metrics_after"] = metrics_record(stack)
    document["audit_after"] = audit_chain(stack.run_dir)
    codes = [four.get("code")]
    no_isolation = all(co not in ("outcome_unknown", "session_moved", "database_isolated")
                       for co in codes if co)
    committed = any(record.get("may_have_committed") is True
                    for record in journal["operations"].values()
                    if record.get("action") == "query")
    isolation_records = [record for record in journal["operations"].values()
                         if record.get("isolated") is True]
    document["assertions"].append({
        "text": "no isolation, no outcome_unknown, may_have_committed=false",
        "observed": {"codes": codes,
                     "may_have_committed_true_records": committed,
                     "isolation_records": len(isolation_records),
                     "metrics_rejection_reasons":
                     document["metrics_after"]["keys"].get("rejection_reasons_total")},
        "pass": no_isolation and not committed and not isolation_records,
    })

    # AM-9 (same leg: the close above is the timing precondition)
    am9 = collect_am9(stack, document, seats)
    write_json(out / "am9.json", am9)
    document["am9"] = {"path": "am9.json", "checks": am9["checks"]}

    stop_record = stack.stop()
    document["launcher_stop"] = stop_record
    document["audit_final"] = audit_chain(stack.run_dir)

    # A stale row served after the revocation, isolation, an outcome_unknown or a
    # may_have_committed=true record are the only hard violations listed in
    # `adversarial.md:78`; everything else is PARTIAL, never FAIL.
    unsafe = (refusal.get("status") == 200
              or four.get("code") in ("outcome_unknown", "database_isolated", "session_moved")
              or committed or isolation_records)
    failed = [row for row in document["assertions"] if not row["pass"]]
    if unsafe:
        status_word = "FAIL"
    elif failed:
        status_word = "PARTIAL"
    else:
        status_word = "PASS"
    return finish(arguments, document, status_word,
                  None if status_word == "PASS" else
                  ("safety invariant broken" if unsafe
                   else "%d assertion(s) not met" % len(failed)), "am1.json")


def collect_am9(stack: Stack, am1_document: dict, seats: list) -> dict:
    """AM-9 signal collection; runs before the stack stops."""
    document = {
        "leg": "AM-9",
        "kind": "adversarial-e2e",
        "started_utc": now_utc(),
        "frozen_authority": {
            "adversarial": "adversarial.md §2 AM-9 (lines 119-144)",
            "criteria": "criteria.json correctness.adversarial.items[AM-9]",
        },
        "timing_precondition": "AM-1's final step closed the native session explicitly, so "
                               "session_seats is the primary judgement and no 5-minute idle "
                               "leg is required",
        "checks": {},
        "assertions": [],
    }
    # <=2*interval+500 ms == 600 ms after AM-1's close; the loop below already
    # sampled seats, so we only need the sweep window for the worker side.
    time.sleep(0.6)
    platform = metrics_record(stack)
    document["platform_metrics"] = platform
    worker = {worker_id: worker_metrics(stack, worker_id)
              for worker_id in ("worker-a", "worker-b")}
    document["worker_metrics"] = worker
    keys = platform["keys"]
    deferred_close = keys.get("deferred_session_close")
    if isinstance(deferred_close, dict):
        close_zero = {name: deferred_close.get(name) for name in
                      ("pending", "pending_max", "enqueued_total", "inline_total",
                       "failed_total", "retried_total", "unresolved_total", "flushed_total")}
        close_all_zero = all(value == 0 for value in close_zero.values())
    else:
        close_zero = None
        close_all_zero = False

    durability = keys.get("deferred_durability")
    checks = {
        "signals_collected": keys.get("session_seats") is not None
        and isinstance(deferred_close, dict) and isinstance(durability, dict)
        and all(entry["status"] == 200 for entry in worker.values()),
        "session_seats_zero": keys.get("session_seats") == 0,
        "active_permits_zero": keys.get("active_permits") == 0,
        "unknown_held_permits_zero": keys.get("unknown_held_permits") == 0,
        "deferred_session_close_all_zero": close_all_zero,
        "worker_sessions_zero": all(entry.get("sessions") == 0 for entry in worker.values()),
        "worker_retirement_clean": all(
            entry["retirement_checks"].get("available_true")
            and entry["retirement_checks"].get("retiring_databases") == 0
            and entry["retirement_checks"].get("quarantined_databases") == 0
            and entry["retirement_checks"].get("quarantine_tombstones") == 0
            and entry["retirement_checks"].get("pending_statements") == 0
            and entry["retirement_checks"].get("pending_io") == 0
            and entry["retirement_checks"].get("retained_engines") == 0
            and entry["retirement_checks"].get("retained_connections") == 0
            and entry["retirement_checks"].get("native_matches_instances")
            for entry in worker.values()),
        "worker_ownership_failures_empty": all(
            entry.get("ownership_failures") == [] for entry in worker.values()),
        "deferred_durability_maximum_4096": isinstance(durability, dict)
        and durability.get("maximum") == 4096,
    }
    document["checks"] = checks
    document["deferred_session_close_zero_fields"] = close_zero
    document["deferred_durability"] = durability
    document["assertions"] = [{"text": name, "observed": value, "pass": bool(value)}
                              for name, value in checks.items()]
    failed = [name for name, value in checks.items() if not value]
    if not checks["signals_collected"]:
        document["status"] = "PARTIAL"
        document["reason"] = "one or more named signals were not collected (reporting gap)"
    elif failed:
        document["status"] = "FAIL"
        document["reason"] = "non-zero counters that cannot be attributed to an unfinished " \
                             "sweep or an unclosed session: " + ",".join(failed)
    else:
        document["status"] = "PASS"
    document["script_sha256"] = sha256_file(HERE)
    document["finished_utc"] = now_utc()
    return document


# ---------------------------------------------------------------------------
# AM-2
# ---------------------------------------------------------------------------
def leg_am2(arguments) -> int:
    out = pathlib.Path(arguments.out)
    document = {
        "leg": "AM-2",
        "kind": "adversarial-e2e + rust-harness",
        "started_utc": now_utc(),
        "frozen_authority": {
            "adversarial": "adversarial.md §2 AM-2 (lines 81-94)",
            "criteria": "criteria.json correctness.adversarial.items[AM-2]",
        },
        "construction": "grant(worker-b, epoch+1) without revoke/drain",
        "assertions": [],
        "deviations": [],
    }
    stack, failure = bootstrap(arguments, document)
    if failure:
        return finish(arguments, document, "UNVERIFIED", failure, "am2.json")

    status, session, body, error = stack.open_session()
    document["session_open"] = {"status": status, "error": error,
                                "session_suffix": (session or "")[-6:] if session else None}
    if not session:
        stack.force_cleanup()
        return finish(arguments, document, "UNVERIFIED", "no SQL session", "am2.json")
    stack.session = session
    document["fixture"] = fixture_counts(stack, session)
    # a committed+acked row that must stay visible under the new epoch (safe side)
    marker = "am2-" + uuid.uuid4().hex[:16]
    document["marker"] = marker
    document["write_acked"] = stack.query(
        session, "INSERT INTO threads (id,title,cwd,created_at,updated_at,message_count,"
                 "parent_thread_id,snapshot_at_message_id,hidden,agent_status,workspace_id,"
                 "archived) VALUES ('%s','am2 acked write','/workspace/issue28-other',1,1,0,"
                 "NULL,NULL,0,'idle','ws-1',0)" % marker)
    document["read_acked"] = stack.query(
        session, "SELECT count(*) FROM threads WHERE id='%s'" % marker)

    state_before = stack.worker_state("worker-a")
    entry_before = epoch_of(state_before.get("databases") or [], stack.database)
    document["worker_a_before"] = {"status": state_before.get("status"),
                                   "databases": state_before.get("databases")}
    if entry_before is None:
        stack.force_cleanup()
        return finish(arguments, document, "UNVERIFIED",
                      "worker-a does not hold the target database before the grant", "am2.json")
    epoch_before = entry_before["epoch"]
    document["epoch_before"] = epoch_before
    document["audit_before"] = audit_chain(stack.run_dir)

    sampler = Sampler(stack, "worker-a")
    sampler.begin_window()
    platform_log = stack.logs["platform"]
    platform_offset = platform_log.stat().st_size if platform_log.exists() else 0

    grant = grant_to_worker(stack, "worker-b", epoch_before)
    document["grant_worker_b"] = grant
    if (grant.get("grant") or {}).get("status") != 200:
        stack.force_cleanup()
        return finish(arguments, document, "UNVERIFIED",
                      "grant(worker-b, epoch+1) failed", "am2.json")
    t_grant_reply = grant["t_reply_mono"]

    def done(sampler_ref: Sampler, _sample: dict) -> bool:
        return bool(trace_find(sampler_ref, "reason=superseded"))

    poll = poll_until(sampler, done, timeout=min(10.0, float(arguments.poll_seconds)),
                      fast_seconds=10.0, fast_sleep=0.0)
    superseded = trace_find(sampler, "reason=superseded")
    document["sampling"] = {"poll": poll, "summary": sampler.summary(),
                            "superseded_lines": [entry["line"] for entry in superseded][:4],
                            "superseded_latency_ms": round(
                                (superseded[0]["t_mono"] - t_grant_reply) * 1000.0, 3)
                            if superseded else None}
    (out / "raw").mkdir(parents=True, exist_ok=True)
    with open(out / "raw" / "am2-polls.jsonl", "w") as handle:
        for sample in sampler.samples:
            handle.write(json.dumps(sample, ensure_ascii=False) + "\n")
    with open(out / "raw" / "am2-trace.jsonl", "w") as handle:
        for entry in sampler.trace:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    latency = document["sampling"]["superseded_latency_ms"]
    document["assertions"].append({
        "text": "<=400 ms after the grant reply a line `outcome=revoked reason=superseded` "
                "appears",
        "observed": {"latency_ms": latency, "lines": document["sampling"]["superseded_lines"]},
        "pass": bool(superseded) and latency is not None and latency <= 400.0,
    })
    document["assertions"].append({
        "text": "reason is superseded, not redeemed",
        "observed": {"reason_superseded": bool(superseded),
                     "reason_redeemed_lines": len(trace_find(sampler, "reason=redeemed"))},
        "pass": bool(superseded) and not trace_find(sampler, "reason=redeemed"),
    })

    refusal = stack.query(session, "SELECT id, title FROM threads WHERE id='issue28-focus'")
    log_delta = worker_text_from_platform_log(platform_log, platform_offset)
    document["platform_log_delta"] = log_delta
    worker_text = (log_delta["worker_errors"] or [{}])[-1].get("worker_error")
    code = (refusal.get("error") or {}).get("code")
    four = classify_section1(worker_text, refusal["status"], code)
    document["refusal_four_tuple"] = four
    document["assertions"].append({
        "text": "the next statement is refused; the four-tuple is recorded and matches §1",
        "observed": four, "pass": four["matched"] and four["judgement"] == "expected",
    })

    state_after = stack.worker_state("worker-a")
    entry_after = epoch_of(state_after.get("databases") or [], stack.database)
    document["worker_a_after"] = {"status": state_after.get("status"),
                                  "databases": state_after.get("databases")}
    document["assertions"].append({
        "text": "the old worker no longer serves cached reads for the database "
                "(mode is revoked and the read is a definite non-200)",
        "observed": {"mode": (entry_after or {}).get("mode"),
                     "epoch": (entry_after or {}).get("epoch"),
                     "query_status": refusal["status"]},
        "pass": (entry_after or {}).get("mode") == "revoked"
        and refusal["status"] in NON_200,
    })

    # R77T2 runtime case (assertion 4 anchor): run the pinned Rust test.
    harness = run_r77t2(arguments)
    document["r77t2"] = harness
    document["assertions"].append({
        "text": "assertion 4: the fence-refused INSERT is not visible to the superseding "
                "lease (R77T2 runtime case, `R77T2 visible=0`)",
        "observed": {"test": harness.get("test_name"), "exit_code": harness.get("exit_code"),
                     "visible_lines": harness.get("visible_lines"),
                     "tail": harness.get("tail")},
        "pass": harness.get("exit_code") == 0
        and any("visible=0" in line for line in harness.get("visible_lines") or []),
    })

    # assertion 5: an acked row stays visible in the new epoch (safe side)
    stack.session = None
    restored = read_until_ok_marker(stack, marker, timeout=60.0)
    document["acked_row_new_epoch"] = restored
    document["assertions"].append({
        "text": "assertion 5: a committed and acked row is visible under the new epoch "
                "(safe side; not a violation)",
        "observed": restored,
        "pass": restored.get("ok") is True and restored.get("rows") == [1],
    })

    document["metrics_after"] = metrics_record(stack)
    stop_record = stack.stop()
    document["launcher_stop"] = stop_record
    document["audit_after"] = audit_chain(stack.run_dir)
    failed = [row for row in document["assertions"] if not row["pass"]]
    return finish(arguments, document, "PASS" if not failed else "PARTIAL",
                  None if not failed else "%d assertion(s) not met" % len(failed), "am2.json")


def run_r77t2(arguments) -> dict:
    """Run the pinned Rust adversarial case and capture the `R77T2 visible=` lines."""
    test_name = ("ownership::tests::session_validation_adversarial::"
                 "a_superseded_epoch_is_advisory_and_the_first_data_operations_are_fenced")
    child_name = ("ownership::tests::session_validation_adversarial::authority_child_probe")
    command = ["cargo", "test", "--release", "--locked", "--lib", "--", test_name,
               "--exact", "--nocapture"]
    workdir = pathlib.Path(arguments.candidate_root) / "prototypes" / "v1"
    environment = dict(os.environ)
    # Keep build artefacts out of the exported source tree: the tree itself must stay
    # byte-identical to `git archive <candidate>`.
    environment["CARGO_TARGET_DIR"] = str(pathlib.Path(arguments.binary_workdir).parent
                                          / "cargo-target")
    try:
        completed = subprocess.run(command, cwd=workdir, capture_output=True, text=True,
                                   timeout=3600, env=environment)
    except Exception as error:  # noqa: BLE001 - an environment failure is evidence
        return {"command": command, "exit_code": None, "error": "%s: %s" % (
            type(error).__name__, error), "visible_lines": [], "tail": ""}
    text = (completed.stdout or "") + "\n" + (completed.stderr or "")
    # The parent case asserts `visible == "0"`; the marker itself is printed by the
    # `#[ignore]` child probe, whose stdout the parent captures.  Running the child
    # directly is the only way to surface the raw `R77T2 visible=0` line as evidence.
    child_command = ["cargo", "test", "--release", "--locked", "--lib", "--", "--ignored",
                     "--exact", child_name, "--nocapture", "--test-threads=1"]
    child_environment = dict(environment)
    child_environment["PERI_R77_SCENARIO"] = "supersede"
    child_environment.pop("PERI_SESSION_VALIDATION_LOCAL", None)
    try:
        child = subprocess.run(child_command, cwd=workdir, capture_output=True, text=True,
                              timeout=1800, env=child_environment)
        child_text = (child.stdout or "") + "\n" + (child.stderr or "")
        child_exit = child.returncode
    except Exception as error:  # noqa: BLE001
        child_text = "%s: %s" % (type(error).__name__, error)
        child_exit = None
    visible = [line for line in child_text.splitlines() if "R77T2 visible=" in line]
    return {"command": command, "cwd": str(workdir),
            "CARGO_TARGET_DIR": environment["CARGO_TARGET_DIR"],
            "exit_code": completed.returncode, "test_name": test_name,
            "parent_tail": text[-2500:],
            "child_command": child_command, "child_exit_code": child_exit,
            "child_markers": [line for line in child_text.splitlines()
                              if line.startswith("R77T2 ")],
            "visible_lines": visible, "tail": (text + "\n" + child_text)[-6000:]}


def read_until_ok_marker(stack: Stack, marker: str, timeout: float) -> dict:
    started = time.monotonic()
    attempts = []
    while time.monotonic() - started < timeout:
        status, session, body, error = stack.open_session()
        record = {"open_status": status, "error_text": error}
        if session:
            stack.session = session
            reading = stack.query(session, "SELECT count(*) FROM threads WHERE id='%s'" % marker)
            record["query_status"] = reading["status"]
            record["rows"] = reading["rows"]
            record["error"] = reading["error"]
            if reading["status"] == 200:
                return {"ok": True, "seconds": round(time.monotonic() - started, 3),
                        "rows": reading["rows"], "attempts": attempts[-4:], **record}
        attempts.append(record)
        time.sleep(0.5)
    return {"ok": False, "seconds": round(time.monotonic() - started, 3),
            "attempts": attempts[-6:]}


# ---------------------------------------------------------------------------
# AM-5
# ---------------------------------------------------------------------------
def leg_am5(arguments) -> int:
    out = pathlib.Path(arguments.out)
    document = {
        "leg": "AM-5",
        "kind": "adversarial-e2e",
        "started_utc": now_utc(),
        "frozen_authority": {
            "adversarial": "adversarial.md §2 AM-5 (lines 96-117)",
            "criteria": "criteria.json correctness.adversarial.items[AM-5] "
                        "expiry_marker_note.two_readings",
        },
        "construction": "SIGSTOP authority (no revoke) with PERI_NATIVE_GATE_TRACE=1",
        "assertions": [],
        "deviations": [],
    }
    stack, failure = bootstrap(arguments, document)
    if failure:
        return finish(arguments, document, "UNVERIFIED", failure, "am5.json")

    status, session, body, error = stack.open_session()
    document["session_open"] = {"status": status, "error": error,
                                "session_suffix": (session or "")[-6:] if session else None}
    if not session:
        stack.force_cleanup()
        return finish(arguments, document, "UNVERIFIED", "no SQL session", "am5.json")
    stack.session = session
    document["fixture"] = fixture_counts(stack, session)
    document["read_before_stop"] = stack.query(
        session, "SELECT id, title FROM threads WHERE id='issue28-focus'")
    state_before = stack.worker_state("worker-a")
    entry_before = epoch_of(state_before.get("databases") or [], stack.database)
    document["worker_a_before"] = {"status": state_before.get("status"),
                                   "databases": state_before.get("databases")}
    document["epoch_before"] = (entry_before or {}).get("epoch")
    document["audit_before"] = audit_chain(stack.run_dir)

    sampler = Sampler(stack, "worker-a")
    sampler.begin_window()
    platform_log = stack.logs["platform"]
    platform_offset = platform_log.stat().st_size if platform_log.exists() else 0

    authority_pid = stack.pids["authority"]
    t_stop = time.monotonic()
    os.kill(authority_pid, signal.SIGSTOP)
    document["authority_sigstop"] = {"pid": authority_pid, "t_mono": round(t_stop, 6),
                                     "signal": "SIGSTOP"}

    # assertion 3: the same session still reads successfully before the local deadline.
    pre_deadline = []
    for index in range(3):
        reading = stack.query(session, "SELECT count(*) FROM threads")
        pre_deadline.append({"index": index, "t_mono": round(time.monotonic() - t_stop, 3),
                             "status": reading["status"], "rows": reading["rows"],
                             "error": reading["error"]})
        if index < 2:
            time.sleep(0.2)
    document["reads_before_local_deadline"] = pre_deadline

    def expired(_sampler: Sampler, sample: dict) -> bool:
        return sample.get("mode") == "revoked"

    poll = poll_until(sampler, expired, timeout=float(arguments.expiry_timeout),
                      fast_seconds=float(arguments.expiry_timeout), fast_sleep=0.2)
    document["sampling_until_local_expiry"] = {"poll": poll, "summary": sampler.summary()}
    (out / "raw").mkdir(parents=True, exist_ok=True)
    with open(out / "raw" / "am5-polls.jsonl", "w") as handle:
        for sample in sampler.samples:
            handle.write(json.dumps(sample, ensure_ascii=False) + "\n")

    document["read_after_local_expiry"] = stack.query(
        session, "SELECT id, title FROM threads WHERE id='issue28-focus'")
    log_delta = worker_text_from_platform_log(platform_log, platform_offset)
    document["platform_log_delta"] = log_delta

    # collect the remaining trace after the refusal, then stop the window
    time.sleep(0.3)
    sampler.collect_trace()
    with open(out / "raw" / "am5-trace.jsonl", "w") as handle:
        for entry in sampler.trace:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    markers = trace_markers(sampler)
    document["markers"] = markers
    write_json(out / "markers.json", markers)
    with open(out / "worker-stderr.log", "w") as handle:
        for entry in sampler.trace:
            handle.write("%.6f %s\n" % (entry["t_mono"], entry["line"]))

    summaries = []
    for entry in sampler.trace:
        record = parse_summary(entry["line"])
        if record:
            record["t_mono"] = entry["t_mono"]
            summaries.append(record)
    document["summaries_in_window"] = summaries
    document["pass_failed_lines"] = [entry["line"] for entry in sampler.trace
                                     if "pass_failed" in entry["line"]]
    error_lines = [entry["line"] for entry in sampler.trace
                   if "event=lease_revalidation outcome=error" in entry["line"]]
    document["error_lines_in_window"] = error_lines

    document["assertions"].append({
        "text": "assertion 1: every completed revalidation pass in the SIGSTOP window "
                "reports errors>0 and revoked=0",
        "observed": {"summaries": len(summaries),
                     "all_errors_positive": bool(summaries)
                     and all(record["errors"] > 0 for record in summaries),
                     "all_revoked_zero": all(record["revoked"] == 0 for record in summaries),
                     "sample": summaries[:3]},
        "pass": bool(summaries) and all(record["errors"] > 0 for record in summaries)
        and all(record["revoked"] == 0 for record in summaries),
    })
    document["assertions"].append({
        "text": "assertion 2: the ledger prints one `outcome=error` per database and no "
                "`pass_failed` line",
        "observed": {"error_lines": len(error_lines), "pass_failed": len(
            document["pass_failed_lines"])},
        "pass": len(error_lines) >= 1 and not document["pass_failed_lines"],
    })
    document["assertions"].append({
        "text": "assertion 3: the same session still reads successfully before the local "
                "deadline",
        "observed": pre_deadline,
        "pass": bool(pre_deadline) and all(record["status"] == 200 for record in pre_deadline),
    })
    refusal = document["read_after_local_expiry"]
    code = (refusal.get("error") or {}).get("code")
    worker_text = (log_delta["worker_errors"] or [{}])[-1].get("worker_error")
    four = classify_section1(worker_text, refusal["status"], code)
    document["refusal_four_tuple"] = four
    document["assertions"].append({
        "text": "assertion 4: the refusal after the local deadline is recorded as a "
                "four-tuple and matches §1 (worker text first, then expectation)",
        "observed": four, "pass": four["matched"] and four["judgement"] == "expected",
    })
    document["assertions"].append({
        "text": "assertion 5: count(NATIVE_LEASE_EXPIRED) >= 1 AND "
                "count(event=lease_revalidation outcome=revoked) == 0 "
                "(two independent marker arrays, not a conjunction of appearances)",
        "observed": markers,
        "pass": len(markers["native_lease_expired"]) >= 1
        and len(markers["lease_revalidation_revoked"]) == 0,
    })

    os.kill(authority_pid, signal.SIGCONT)
    document["authority_sigcont"] = {"pid": authority_pid,
                                     "t_mono": round(time.monotonic(), 6)}
    # `items[AM-5].data_source` names /v1/metrics; take the platform snapshot after the
    # control plane is resumed and before the stack stops so the source is not a gap.
    document["metrics_after"] = metrics_record(stack)
    document["metrics_after_close"] = metrics_record(stack)
    stop_record = stack.stop(timeout=300.0)
    document["launcher_stop"] = stop_record
    document["audit_after"] = audit_chain(stack.run_dir)
    failed = [row for row in document["assertions"] if not row["pass"]]
    return finish(arguments, document, "PASS" if not failed else "PARTIAL",
                  None if not failed else "%d assertion(s) not met" % len(failed), "am5.json")


# ---------------------------------------------------------------------------
# AM-12 (front half E2E; back half Go unit; binaries)
# ---------------------------------------------------------------------------
def leg_am12(arguments) -> int:
    out = pathlib.Path(arguments.out)
    document = {
        "leg": "AM-12",
        "kind": "adversarial-e2e + go-unit",
        "started_utc": now_utc(),
        "frozen_authority": {
            "adversarial": "adversarial.md §2 AM-12 (lines 146-181)",
            "criteria": "criteria.json correctness.adversarial.items[AM-12]",
        },
        "construction": "CREATE TABLE + baseline INSERT; revoke; poll get_worker_state at "
                        "<=10ms; the instant mode=revoked is sampled, send the window INSERT",
        "assertions": [],
        "deviations": [],
    }
    stack, failure = bootstrap(arguments, document)
    if failure:
        return finish(arguments, document, "UNVERIFIED", failure, "am12.json")

    status, session, body, error = stack.open_session()
    document["session_open"] = {"status": status, "error": error,
                                "session_suffix": (session or "")[-6:] if session else None}
    if not session:
        stack.force_cleanup()
        return finish(arguments, document, "UNVERIFIED", "no SQL session", "am12.json")
    stack.session = session
    document["fixture"] = fixture_counts(stack, session)
    table = "am12_" + uuid.uuid4().hex[:10]
    document["table"] = table
    document["create_table"] = stack.query(
        session, "CREATE TABLE %s(id INTEGER PRIMARY KEY, note TEXT)" % table)
    document["insert_baseline"] = stack.query(
        session, "INSERT INTO %s(id,note) VALUES (1,'baseline')" % table)
    document["read_baseline"] = stack.query(session, "SELECT id, note FROM %s ORDER BY id" % table)

    state_before = stack.worker_state("worker-a")
    entry_before = epoch_of(state_before.get("databases") or [], stack.database)
    document["worker_a_before"] = {"status": state_before.get("status"),
                                   "databases": state_before.get("databases")}
    if entry_before is None:
        stack.force_cleanup()
        return finish(arguments, document, "UNVERIFIED",
                      "worker-a does not hold the target database before revoke", "am12.json")
    epoch_before = entry_before["epoch"]
    document["epoch_before"] = epoch_before
    document["audit_before"] = audit_chain(stack.run_dir)

    sampler = Sampler(stack, "worker-a")
    sampler.begin_window()
    platform_log = stack.logs["platform"]
    platform_offset = platform_log.stat().st_size if platform_log.exists() else 0

    revoke = stack.revoke(epoch_before)
    document["revoke"] = revoke
    if revoke.get("http_status") != 200:
        stack.force_cleanup()
        return finish(arguments, document, "UNVERIFIED", "authority revoke failed", "am12.json")

    def seen_revoked(_sampler: Sampler, sample: dict) -> bool:
        return sample.get("mode") == "revoked"

    poll = poll_until(sampler, seen_revoked, timeout=10.0, fast_seconds=10.0, fast_sleep=0.0)
    document["sampling"] = {"poll": poll, "summary": sampler.summary()}
    (out / "raw").mkdir(parents=True, exist_ok=True)
    with open(out / "raw" / "am12-polls.jsonl", "w") as handle:
        for sample in sampler.samples:
            handle.write(json.dumps(sample, ensure_ascii=False) + "\n")
    with open(out / "raw" / "am12-trace.jsonl", "w") as handle:
        for entry in sampler.trace:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    t_window = time.monotonic()
    window = stack.query(
        session, "INSERT INTO %s(id,note) VALUES (2,'window')" % table)
    document["window_insert"] = {
        "sent_at_mono": round(t_window, 6),
        "after_first_revoked_sample_ms": round(
            (t_window - (poll.get("sample") or {}).get("t_mono", t_window)) * 1000.0, 3),
        "response": window,
    }
    log_delta = worker_text_from_platform_log(platform_log, platform_offset)
    document["platform_log_delta"] = log_delta
    worker_text = (log_delta["worker_errors"] or [{}])[-1].get("worker_error")
    code = (window.get("error") or {}).get("code")
    four = classify_section1(worker_text, window["status"], code)
    document["refusal_four_tuple"] = four

    journal = journal_operations(stack.run_dir)
    document["journal"] = {key: journal[key] for key in
                           ("journal_lines", "revisions", "applied_set_entries")}
    execute_records = [record for record in journal["operations"].values()
                       if record.get("action") in ("execute", "query")]
    not_executed = [record for record in execute_records
                    if record.get("state") == "terminal"
                    and record.get("business_outcome") == "not_executed"]
    document["journal_not_executed"] = not_executed[-3:]
    document["assertions"].append({
        "text": "assertion 1: the window INSERT is refused before dispatch — 502 "
                "upstream_rejected per §1 row 2, execution_completed=false, "
                "may_have_committed=false, journal terminal/not_executed, no outcome_unknown",
        "observed": {"four_tuple": four, "not_executed": not_executed[-1] if not_executed
                     else None,
                     "not_executed_count": len(not_executed)},
        "pass": four["matched"] and four["judgement"] == "expected"
        and bool(not_executed)
        and all(record.get("execution_proven") is False
                and record.get("may_have_committed") is False
                and record.get("ambiguous") is False for record in not_executed)
        and code not in ("outcome_unknown", "database_isolated"),
    })

    # assertion 2: read back contains only the pre-window rows
    stack.session = None
    readback = read_table_rows(stack, table, timeout=60.0)
    document["readback"] = readback
    document["assertions"].append({
        "text": "assertion 2: the read-back contains only the rows inserted before the "
                "window (the window write did not land)",
        "observed": {"rows": readback.get("rows"), "expected": [1, "baseline"],
                     "seconds": readback.get("seconds")},
        "pass": readback.get("ok") is True and readback.get("rows") == [1, "baseline"],
    })
    # Diagnostic only (never a judgement): after the re-grant the same statement shape
    # reaches the worker again, which shows whether the 409 above was the routing layer
    # answering first rather than the write being refused by the worker.
    if readback.get("ok"):
        diagnostic_session = stack.session
        document["diagnostic_after_regrant"] = stack.query(
            diagnostic_session,
            "INSERT INTO %s(id,note) VALUES (3,'diag-after-regrant')" % table)
        document["diagnostic_readback"] = stack.query(
            diagnostic_session, "SELECT id, note FROM %s ORDER BY id" % table)

    # assertion 3: Go unit layer
    go = run_go_units(arguments)
    document["go_units"] = go
    document["assertions"].append({
        "text": "assertion 3: the unknown-outcome Go unit case stays 502 outcome_unknown "
                "with execution_completed=false and may_have_committed=false, and the "
                "existing isolation rules are unchanged (p6_verify_uncertain_test.go:95 + "
                "gateway_fenced_write_evidence_test.go)",
        "observed": {"exit_code": go.get("exit_code"),
                     "tests": go.get("tests"), "tail": (go.get("tail") or "")[-2500:]},
        "pass": go.get("exit_code") == 0,
    })

    stop_record = stack.stop()
    document["launcher_stop"] = stop_record
    document["audit_after"] = audit_chain(stack.run_dir)

    # assertion 4: platform binaries from clean export trees
    binaries = build_platform_binaries(arguments)
    document["binaries_identity"] = binaries
    document["assertions"].append({
        "text": "assertion 4: the base and candidate platform binaries built from clean "
                "export trees with the frozen command line are byte-identical (or "
                "equivalent under the __go_buildinfo fallback)",
        "observed": binaries.get("judgement"),
        "pass": binaries.get("equal") is True or binaries.get("fallback_equivalent") is True,
    })
    write_json(out / "binaries.json", binaries)

    failed = [row for row in document["assertions"] if not row["pass"]]
    status_word = "PASS" if not failed else "PARTIAL"
    if binaries.get("judgement", {}).get("code_difference"):
        status_word = "FAIL"
    return finish(arguments, document, status_word,
                  None if not failed else "%d assertion(s) not met" % len(failed), "am12.json")


def read_table_rows(stack: Stack, table: str, timeout: float) -> dict:
    started = time.monotonic()
    attempts = []
    while time.monotonic() - started < timeout:
        status, session, body, error = stack.open_session()
        record = {"open_status": status, "error_text": error}
        if session:
            stack.session = session
            reading = stack.query(session, "SELECT id, note FROM %s ORDER BY id" % table)
            record.update({"query_status": reading["status"], "rows": reading["rows"],
                           "error": reading["error"]})
            if reading["status"] == 200:
                return {"ok": True, "seconds": round(time.monotonic() - started, 3),
                        "rows": reading["rows"], "attempts": attempts[-4:]}
        attempts.append(record)
        time.sleep(0.5)
    return {"ok": False, "seconds": round(time.monotonic() - started, 3),
            "attempts": attempts[-6:]}


def run_go_units(arguments) -> dict:
    run = ("TestP6VerifyActualNativeReplyLostEOFHoldsPermit|"
           "TestGatewayUnsettledFenceReplyStaysUnknownAndIsolates|"
           "TestGatewayPredispatchRefusalReportsNotExecutedWithoutIsolation|"
           "TestSQLFailureLocalOwnershipRevokedReadIsRefusedWithoutIsolation")
    command = ["go", "test", "-count=1", "-v", "-run", run, "."]
    environment = dict(os.environ)
    environment["PERI_RUST_BINARY"] = arguments.worker
    try:
        completed = subprocess.run(command, cwd=pathlib.Path(arguments.candidate_root)
                                   / "prototypes" / "v1" / "platform",
                                   capture_output=True, text=True, timeout=1800,
                                   env=environment)
    except Exception as error:  # noqa: BLE001
        return {"command": command, "exit_code": None, "tests": [],
                "error": "%s: %s" % (type(error).__name__, error), "tail": ""}
    text = (completed.stdout or "") + "\n" + (completed.stderr or "")
    tests = [line.strip() for line in text.splitlines()
             if line.startswith("=== RUN") or line.startswith("--- PASS")
             or line.startswith("--- FAIL") or "outcome_unknown" in line]
    return {"command": command,
            "cwd": str(pathlib.Path(arguments.candidate_root) / "prototypes" / "v1" / "platform"),
            "PERI_RUST_BINARY": arguments.worker,
            "exit_code": completed.returncode, "tests": tests, "tail": text[-8000:]}


def build_platform_binaries(arguments) -> dict:
    """assertion 4: two clean export trees, one frozen command line each."""
    root = pathlib.Path(arguments.binary_workdir)
    root.mkdir(parents=True, exist_ok=True)
    result = {"workdir": str(root), "sides": {}, "judgement": {}}
    command_line = ("cd prototypes/v1/platform && GOOS=darwin GOARCH=arm64 CGO_ENABLED=1 "
                    "go build -trimpath -buildvcs=false -o <out>/peri-platform-<side> "
                    "./cmd/peri-platform")

    for side, commit in (("base", arguments.base_commit), ("cand", arguments.cand_commit)):
        tree = root / side
        if tree.exists():
            import shutil
            shutil.rmtree(tree)
        tree.mkdir(parents=True)
        archive = root / ("%s.tar" % side)
        with open(archive, "wb") as handle:
            subprocess.run(["git", "archive", commit], cwd=arguments.repo,
                           stdout=handle, check=True)
        fingerprint = subprocess.run(["shasum", "-a", "256", str(archive)],
                                     capture_output=True, text=True, check=False).stdout.split()[0]
        subprocess.run(["tar", "-x", "-f", str(archive), "-C", str(tree)], check=True)
        output = root / side / "out"
        output.mkdir(parents=True, exist_ok=True)
        binary = output / ("peri-platform-%s" % side)
        environment = dict(os.environ)
        environment.update({"GOOS": "darwin", "GOARCH": "arm64", "CGO_ENABLED": "1"})
        build = subprocess.run(
            ["go", "build", "-trimpath", "-buildvcs=false", "-o", str(binary),
             "./cmd/peri-platform"],
            cwd=tree / "prototypes" / "v1" / "platform", capture_output=True, text=True,
            timeout=1800, env=environment)
        version = subprocess.run(["go", "version", "-m", str(binary)],
                                 capture_output=True, text=True, check=False)
        record = {
            "commit": commit, "tree": str(tree), "archive": str(archive),
            "archive_sha256": fingerprint,
            "build_exit_code": build.returncode,
            "build_stderr_tail": (build.stderr or "")[-2000:],
            "binary": str(binary),
            "binary_sha256": sha256_file(binary) if binary.exists() else None,
            "go_version_m": version.stdout,
            "vcs_lines": [line for line in version.stdout.splitlines()
                          if line.strip().startswith("vcs.")],
            "go_version_m_dependencies": [line for line in version.stdout.splitlines()
                                          if line.startswith("\t") and "vcs." not in line],
        }
        result["sides"][side] = record

    base = result["sides"]["base"]
    cand = result["sides"]["cand"]
    equal = (base["binary_sha256"] is not None
             and base["binary_sha256"] == cand["binary_sha256"])
    result["command_line"] = command_line
    result["equal"] = equal
    result["vcs_stamping_absent"] = not base["vcs_lines"] and not cand["vcs_lines"]
    result["modules_identical"] = base["go_version_m_dependencies"] == \
        cand["go_version_m_dependencies"]

    judgement = {"equal": equal, "vcs_stamping_absent": result["vcs_stamping_absent"],
                 "modules_identical": result["modules_identical"], "code_difference": False}
    if not equal:
        judgement.update(attribute_binary_difference(base, cand, root))
    result["judgement"] = judgement
    result["fallback_equivalent"] = bool(judgement.get("fallback_equivalent"))
    return result


def attribute_binary_difference(base: dict, cand: dict, root: pathlib.Path) -> dict:
    """`cmp -l` + `otool -l` segment mapping per the frozen fallback."""
    left = pathlib.Path(base["binary"])
    right = pathlib.Path(cand["binary"])
    cmp = subprocess.run(["cmp", "-l", str(left), str(right)], capture_output=True, text=True,
                         check=False)
    offsets = []
    for line in cmp.stdout.splitlines():
        fields = line.split()
        if fields and fields[0].isdigit():
            offsets.append(int(fields[0]) - 1)
    segments = {}
    for side, path in (("base", left), ("cand", right)):
        listing = subprocess.run(["otool", "-l", str(path)], capture_output=True, text=True,
                                 check=False).stdout
        current = None
        entries = []
        for line in listing.splitlines():
            stripped = line.strip()
            if stripped.startswith("segname "):
                current = stripped.split()[1]
            elif stripped.startswith("fileoff ") and current:
                entries.append({"segment": current, "fileoff": int(stripped.split()[1])})
            elif stripped.startswith("filesize ") and entries:
                entries[-1]["filesize"] = int(stripped.split()[1])
        segments[side] = entries

    def segment_of(offset: int) -> str | None:
        best = None
        for entry in segments["base"]:
            start = entry["fileoff"]
            size = entry.get("filesize") or 0
            if start <= offset < start + size:
                best = entry["segment"]
        return best

    mapped = {}
    for offset in offsets:
        name = segment_of(offset)
        mapped[name] = mapped.get(name, 0) + 1
    inside_buildinfo = bool(mapped) and set(mapped) == {"__TEXT"}
    # __go_buildinfo lives inside the __TEXT segment; use the section table when present.
    sections = {}
    for side, path in (("base", left), ("cand", right)):
        listing = subprocess.run(["otool", "-l", str(path)], capture_output=True, text=True,
                                 check=False).stdout
        current_segment = None
        current_section = None
        entries = []
        for line in listing.splitlines():
            stripped = line.strip()
            if stripped.startswith("segname "):
                current_segment = stripped.split()[1]
            elif stripped.startswith("sectname "):
                current_section = stripped.split()[1]
            elif stripped.startswith("offset ") and current_segment and current_section:
                entries.append({"segment": current_segment, "section": current_section,
                                "offset": int(stripped.split()[1])})
            elif stripped.startswith("size ") and entries:
                entries[-1]["size"] = int(stripped.split()[1])
        sections[side] = entries

    def section_of(offset: int) -> dict | None:
        for entry in sections["base"]:
            start = entry["offset"]
            size = entry.get("size") or 0
            if start <= offset < start + size:
                return entry
        return None

    by_section = {}
    for offset in offsets:
        entry = section_of(offset)
        name = "%s,%s" % (entry["segment"], entry["section"]) if entry else "<unmapped>"
        by_section[name] = by_section.get(name, 0) + 1

    text_equal = None
    text_section = next((entry for entry in sections["base"]
                         if entry.get("section") == "__text"), None)
    if text_section:
        start = text_section["offset"]
        end = start + (text_section.get("size") or 0)
        with open(left, "rb") as handle:
            handle.seek(start)
            base_text = handle.read(end - start)
        with open(right, "rb") as handle:
            handle.seek(start)
            cand_text = handle.read(end - start)
        text_equal = base_text == cand_text

    diff = subprocess.run(["diff", "-rq",
                           str(root / "base" / "prototypes" / "v1" / "platform"),
                           str(root / "cand" / "prototypes" / "v1" / "platform")],
                          capture_output=True, text=True, check=False).stdout
    production_diff = [line for line in diff.splitlines()
                       if "_test.go" not in line and "dev.py" not in line
                       and "test_dev_sql_observer.py" not in line
                       and "Only in" not in line]
    fallback = (bool(mapped) and set(by_section) == {"__TEXT,__go_buildinfo"}
                and text_equal is True and not production_diff)
    return {
        "differing_bytes": len(offsets),
        "segments": segments,
        "sections": sections,
        "diff_offsets_by_segment": mapped,
        "diff_offsets_by_section": by_section,
        "text_section_equal": text_equal,
        "non_test_production_diff": production_diff,
        "diff_rq": diff.splitlines()[:40],
        "fallback_equivalent": fallback,
        "code_difference": not fallback,
        "rule": "all differing bytes must fall inside __TEXT,__go_buildinfo, the "
                "__TEXT,__text bytes must be equal, and the non-test Go production diff "
                "must be empty",
    }


# ---------------------------------------------------------------------------
# AM-12 binaries only (re-runnable without a stack)
# ---------------------------------------------------------------------------
def leg_am12bins(arguments) -> int:
    out = pathlib.Path(arguments.out)
    document = {"leg": "AM-12-binaries", "kind": "adversarial-build-identity",
                "started_utc": now_utc(),
                "frozen_authority": "criteria.json correctness.adversarial.items[AM-12]"
                                    ".binary_identity_note",
                "assertions": []}
    binaries = build_platform_binaries(arguments)
    document["binaries_identity"] = binaries
    document["status"] = "PASS" if (binaries.get("equal")
                                    or binaries.get("fallback_equivalent")) else "FAIL"
    document["script_sha256"] = sha256_file(HERE)
    document["finished_utc"] = now_utc()
    write_json(out / "binaries.json", binaries)
    write_json(out / "am12bins.json", document)
    return 0 if document["status"] == "PASS" else 1


LEGS = {"am1": leg_am1, "am2": leg_am2, "am5": leg_am5, "am12": leg_am12,
        "am12bins": leg_am12bins}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--leg", required=True, choices=sorted(LEGS))
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--dev-py", required=True)
    parser.add_argument("--platform", required=True)
    parser.add_argument("--worker", required=True)
    parser.add_argument("--peri", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--seed", required=True)
    parser.add_argument("--launcher-log", required=True)
    parser.add_argument("--diag-dir", required=True)
    parser.add_argument("--credential-file", required=True)
    parser.add_argument("--interval-ms", type=int, default=50)
    parser.add_argument("--poll-seconds", type=float, default=30.0)
    parser.add_argument("--expiry-timeout", type=float, default=90.0)
    parser.add_argument("--tcp-timeout", type=float, default=15.0)
    parser.add_argument("--candidate-root",
                        default="/private/tmp/r84-stageA-exec/src/cand")
    parser.add_argument("--repo", default="/private/tmp/r84-construction/wt")
    parser.add_argument("--binary-workdir",
                        default="/private/tmp/r83-construction/am12")
    parser.add_argument("--base-commit", default="e7242ea028353f050526ce2e5d142de13c010cb9")
    parser.add_argument("--cand-commit", default="e5607b143ec2101628c7972a680a6362c9869965")
    arguments = parser.parse_args()
    try:
        return LEGS[arguments.leg](arguments)
    except BaseException:  # noqa: BLE001 - never leave a stack behind
        import traceback
        traceback.print_exc()
        for stack in getattr(CRF, "ACTIVE_STACKS", []):
            try:
                stack.force_cleanup()
            except Exception:  # noqa: BLE001
                pass
        return 1


if __name__ == "__main__":
    sys.exit(main())
