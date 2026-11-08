#!/usr/bin/env python3
"""R82 independent-verification client.

Read-only extension of
`docs/performance-review/2026-11-08-r80-local-lease-revocation/verification/scripts/r80_api.py`
(the extension AM-9 requires: `retirement`, `deferred_session_close`, audit-chain
continuity, worker cache/state file snapshots).

Surfaces (all read from the private run directory; nothing secret is printed):

  * gateway SQL API (project key)             -- session / query / cursor
  * gateway metrics API (global key)          -- platform counters
  * authority RPC (control token)             -- get_database_state / revoke / renew / grant
  * each worker /control (control token)      -- ownership state and metrics
  * run-directory files                       -- audit chain, journal, caches

`redact()` is applied by the harness before anything is written to evidence: keys
whose lower-cased name contains a blacklisted fragment are dropped entirely, and
protocol §10 records how many fields were filtered.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import urllib.error
import urllib.request
import uuid

BLACKLIST = ("authorization", "token", "api_key", "secret", "password", "private_key")

TRACE = re.compile(
    r"NATIVE_LEASE_REVALIDATE pass=(?P<pass>\d+) interval_ms=(?P<interval>\d+) "
    r"polled=(?P<polled>\d+) skipped=(?P<skipped>\d+) ok=(?P<ok>\d+) "
    r"revoked=(?P<revoked>\d+) mismatch=(?P<mismatch>\d+) "
    r"errors=(?P<errors>\d+) elapsed_us=(?P<elapsed>\d+)")


def redact(value, hits=None):
    """Drop fields whose key name contains a blacklisted fragment (protocol §10)."""
    if hits is None:
        hits = []
    if isinstance(value, dict):
        kept = {}
        for key, item in value.items():
            lowered = str(key).lower()
            if any(fragment in lowered for fragment in BLACKLIST):
                hits.append(str(key))
                continue
            kept[key] = redact(item, hits)
        return kept
    if isinstance(value, list):
        return [redact(item, hits) for item in value]
    return value


def redact_with_hits(value):
    """Return (redacted value, list of filtered field names)."""
    hits = []
    filtered = redact(value, hits)
    return filtered, hits


def _post(url: str, body: dict, token: str, timeout: float = 30.0):
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url, data=data,
        headers={"Authorization": "Bearer " + token,
                 "Content-Type": "application/json",
                 "X-Request-ID": uuid.uuid4().hex},
        method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        raw = error.read() or b"{}"
        try:
            document = json.loads(raw)
        except ValueError:
            document = {"raw": raw[:400].decode("utf-8", "replace")}
        return error.code, document


def _get(url: str, token: str, timeout: float = 30.0):
    request = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        raw = error.read() or b"{}"
        try:
            document = json.loads(raw)
        except ValueError:
            document = {"raw": raw[:400].decode("utf-8", "replace")}
        return error.code, document


class Stack:
    def __init__(self, connection: pathlib.Path, run_dir: pathlib.Path):
        self.connection = json.loads(connection.read_text())
        self.endpoint = self.connection["endpoint"].rstrip("/")
        self.database = self.connection["database"]
        self.project_key = self.connection["project_api_key"]
        self.global_key = self.connection["global_api_key"]
        self.run_dir = pathlib.Path(run_dir)
        self.platform = json.loads((self.run_dir / "platform.json").read_text())
        self.topology = json.loads((self.run_dir / "topology.json").read_text())
        self.authority_url = self.platform["controller"]["authority_url"].rstrip("/") + "/"
        self.authority_token = self.platform["controller"]["authority_token"]
        self.workers = {}
        for entry in self.platform["controller"]["workers"]:
            worker = entry["worker"]
            self.workers[worker["id"]] = {
                "address": worker["address"].rstrip("/"),
                "token": entry["control_token"],
            }

    # -- gateway SQL -----------------------------------------------------

    def sql(self, path: str, body: dict, timeout: float = 120.0):
        return _post(self.endpoint + path, body, self.project_key, timeout)

    def open_session(self, database: dict | None = None) -> str:
        status, document = self.sql("/v1/sql/open", {"database": database or self.database})
        if status != 200 or not document.get("ok"):
            raise RuntimeError("open failed: HTTP %d %r" % (status, document.get("error")))
        return document["result"]["session"]

    def query(self, session: str, sql: str):
        return self.sql("/v1/sql/query", {"session": session, "sql": sql})

    def execute(self, session: str, sql: str):
        return self.sql("/v1/sql/execute", {"session": session, "sql": sql})

    def close_session(self, session: str):
        return self.sql("/v1/sql/close", {"session": session})

    def cursor_start(self, session: str, sql: str, max_rows: int = 1):
        return self.sql("/v1/sql/cursor/start",
                        {"session": session, "sql": sql, "max_rows": max_rows})

    def cursor_fetch(self, session: str, max_rows: int = 1):
        return self.sql("/v1/sql/cursor/fetch",
                        {"session": session, "max_rows": max_rows})

    def cursor_close(self, session: str):
        return self.sql("/v1/sql/cursor/close", {"session": session})

    def metrics(self):
        status, document = _get(self.endpoint + "/v1/metrics", self.global_key)
        if status != 200:
            raise RuntimeError("metrics failed: HTTP %d" % status)
        return document["result"]

    def create_database(self, database: dict, database_id: str):
        """Create a second database through the platform control plane."""
        status, document = _post(
            self.endpoint + "/v1/databases/create",
            {"request_id": database_id, "project": "default", "database": database,
             "role": "writer"},
            self.project_key, 60.0)
        return status, document

    # -- authority -------------------------------------------------------

    def authority(self, command: dict, request_id: str | None = None):
        body = {"version": 1, "request_id": request_id or uuid.uuid4().hex, "command": command}
        return _post(self.authority_url, body, self.authority_token, 30.0)

    def database_state(self, database: dict | None = None):
        status, document = self.authority(
            {"command": "get_database_state", "database": database or self.database})
        if status != 200:
            raise RuntimeError("authority state failed: HTTP %d %r" % (status, document))
        return document["result"]

    def revoke(self, expected_epoch: int, database: dict | None = None):
        request_id = uuid.uuid4().hex
        return self.authority({
            "command": "revoke",
            "request": {"request_id": request_id, "database": database or self.database,
                        "expected_epoch": expected_epoch}}, request_id)

    def challenge(self, intent: dict):
        status, document = self.authority({"command": "challenge", "intent": intent})
        if status != 200:
            raise RuntimeError("challenge failed: HTTP %d %r" % (status, document))
        return document["result"]["nonce"]

    def renew(self, binding: dict, sequence: int, ttl_ms: int):
        intent = {"kind": "renew",
                  "intent": {"binding": binding, "sequence": sequence, "ttl_ms": ttl_ms}}
        nonce = self.challenge(intent)
        request_id = uuid.uuid4().hex
        return self.authority({
            "command": "renew",
            "request": {"request_id": request_id, "nonce": nonce, "intent": intent["intent"]}},
            request_id)

    def grant(self, worker_id: str, epoch: int, expected_epoch: int, ttl_ms: int,
              lease_id: str, role: str = "writer", database: dict | None = None):
        target = database or self.database
        intent = {"kind": "grant",
                  "intent": {"database": target, "worker_id": worker_id,
                             "epoch": epoch, "expected_epoch": expected_epoch,
                             "lease_id": lease_id, "ttl_ms": ttl_ms, "role": role}}
        nonce = self.challenge(intent)
        request_id = uuid.uuid4().hex
        return self.authority({
            "command": "grant",
            "request": {"request_id": request_id, "nonce": nonce, "intent": intent["intent"]}},
            request_id)

    # -- worker control --------------------------------------------------

    def worker_state(self, worker_id: str):
        entry = self.workers[worker_id]
        body = {"version": 1, "request_id": uuid.uuid4().hex,
                "command": {"command": "ownership",
                            "action": {"command": "get_worker_state"}}}
        status, document = _post(entry["address"] + "/control", body, entry["token"], 30.0)
        if status != 200:
            raise RuntimeError("worker state failed: HTTP %d %r" % (status, document))
        return document["result"]

    def worker_metrics(self, worker_id: str):
        entry = self.workers[worker_id]
        body = {"version": 1, "request_id": uuid.uuid4().hex,
                "command": {"command": "get_metrics"}}
        status, document = _post(entry["address"] + "/control", body, entry["token"], 30.0)
        if status != 200:
            raise RuntimeError("worker metrics failed: HTTP %d %r" % (status, document))
        return document["result"]

    def database_entry(self, worker_state: dict, database: dict | None = None):
        target = database or self.database
        for entry in worker_state.get("databases") or []:
            if entry.get("database") == target:
                return entry
        return None

    # -- run-directory observation ---------------------------------------

    def worker_log(self, worker_id: str) -> pathlib.Path:
        return self.run_dir / "logs" / (worker_id + ".log")

    def worker_pid(self, worker_id: str) -> int:
        return int(self.topology["processes"][worker_id]["pid"])

    def sink_events(self, worker_id: str, diag_dir: pathlib.Path) -> list[dict]:
        pid = self.worker_pid(worker_id)
        path = pathlib.Path(diag_dir) / ("rust-slow-%d.jsonl" % pid)
        events = []
        try:
            lines = path.read_text(errors="replace").splitlines()
        except FileNotFoundError:
            return events
        for line in lines:
            try:
                events.append(json.loads(line))
            except ValueError:
                continue
        return events

    def journal_records(self) -> list[dict]:
        path = self.run_dir / "platform" / "operations" / "journal"
        records = []
        try:
            lines = path.read_text(errors="replace").splitlines()
        except FileNotFoundError:
            return records
        for line in lines:
            try:
                records.append(json.loads(line))
            except ValueError:
                continue
        return records

    def audit_files(self) -> list[pathlib.Path]:
        directory = self.run_dir / "audit"
        segments = []
        for path in directory.glob("events.json.segment.*"):
            suffix = path.name.rsplit(".", 1)[-1]
            if suffix.isdigit():
                segments.append((int(suffix), path))
        segments.sort()
        files = [path for _, path in segments]
        tail = directory / "events.json"
        if tail.exists():
            files.append(tail)
        return files

    def audit_chain(self) -> dict:
        """Walk every audit file in sequence order and check the hash chain."""
        previous = None
        expected = None
        records = 0
        gaps = []
        previous_mismatches = []
        per_file = []
        first_sequence = None
        last_sequence = None
        tail_hash = None
        for path in self.audit_files():
            count = 0
            try:
                lines = path.read_text(errors="replace").splitlines()
            except FileNotFoundError:
                continue
            for line in lines:
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except ValueError:
                    gaps.append({"file": path.name, "reason": "unparsable"})
                    continue
                payload = record.get("payload") or {}
                sequence = payload.get("sequence")
                count += 1
                records += 1
                if first_sequence is None:
                    first_sequence = sequence
                if expected is not None and sequence != expected:
                    gaps.append({"file": path.name, "expected": expected, "actual": sequence})
                if previous is not None and payload.get("previous") != previous:
                    previous_mismatches.append({"file": path.name, "sequence": sequence,
                                                "expected_previous": previous,
                                                "actual_previous": payload.get("previous")})
                if isinstance(sequence, int):
                    expected = sequence + 1
                    last_sequence = sequence
                previous = record.get("hash")
                tail_hash = record.get("hash")
            per_file.append({"file": path.name, "records": count})
        return {
            "records": records,
            "first_sequence": first_sequence,
            "last_sequence": last_sequence,
            "sequence_gaps": gaps,
            "previous_mismatches": previous_mismatches,
            "tail_hash": tail_hash,
            "per_file": per_file,
            # head == tail in the frozen wording means: the walked chain has no gap,
            # no previous-hash mismatch, and the last hash is the walked tail.
            "head_equals_tail": not gaps and not previous_mismatches and tail_hash is not None,
            "next_expected_sequence": expected,
        }

    def directory_snapshot(self, path: pathlib.Path) -> dict:
        entries = []
        if not path.exists():
            return {"path": str(path), "exists": False, "files": 0,
                    "digest": None, "max_mtime_ns": None}
        for item in sorted(path.rglob("*")):
            if not item.is_file():
                continue
            stat = item.stat()
            entries.append({"rel": str(item.relative_to(path)), "size": stat.st_size,
                            "mtime_ns": stat.st_mtime_ns})
        encoded = json.dumps(entries, sort_keys=True).encode("utf-8")
        return {"path": str(path), "exists": True, "files": len(entries),
                "digest": hashlib.sha256(encoded).hexdigest(),
                "max_mtime_ns": max((entry["mtime_ns"] for entry in entries), default=None),
                "entries": entries}

    def cache_snapshot(self, worker_id: str) -> dict:
        suffix = worker_id.rsplit("-", 1)[-1]
        return self.directory_snapshot(self.run_dir / ("cache-" + suffix))

    def platform_state_snapshot(self) -> dict:
        return self.directory_snapshot(self.run_dir / "platform")


def load(connection: str, run_dir: str) -> Stack:
    return Stack(pathlib.Path(connection), pathlib.Path(run_dir))


def parse_trace(lines: list[str]) -> list[dict]:
    out = []
    for index, line in enumerate(lines):
        match = TRACE.search(line)
        if match:
            entry = {key: int(value) for key, value in match.groupdict().items()}
            entry["line"] = index
            out.append(entry)
    return out


def read_lines(path: pathlib.Path) -> list[str]:
    try:
        return path.read_text(errors="replace").splitlines()
    except FileNotFoundError:
        return []


def percentiles(values: list[float]) -> dict:
    if not values:
        return {}
    ordered = sorted(values)

    def at(fraction):
        index = min(len(ordered) - 1, max(0, int(round(fraction * (len(ordered) - 1)))))
        return ordered[index]

    return {"count": len(ordered), "min": ordered[0], "p50": at(0.50), "p90": at(0.90),
            "p95": at(0.95), "p99": at(0.99), "max": ordered[-1],
            "mean": sum(ordered) / len(ordered)}
