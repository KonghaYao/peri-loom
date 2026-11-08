#!/usr/bin/env python3
"""R80 independent-verification client.

Reads the private connection file and the launcher's run directory, and talks to
four surfaces directly:

  * the gateway SQL API (project key)            -- session / query / cursor
  * the gateway metrics API (global key)         -- platform counters
  * the authority RPC (control token)            -- get_database_state / revoke / renew / grant
  * each worker /control endpoint (control token)-- ownership worker state

Secrets are read from the run directory files and never printed: every helper
returns parsed JSON, and the CLI prints only caller-chosen fields.
"""
from __future__ import annotations

import json
import pathlib
import urllib.error
import urllib.request
import uuid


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
        self.run_dir = run_dir
        self.platform = json.loads((run_dir / "platform.json").read_text())
        self.topology = json.loads((run_dir / "topology.json").read_text())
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

    def open_session(self) -> str:
        status, document = self.sql("/v1/sql/open", {"database": self.database})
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

    # -- authority -------------------------------------------------------

    def authority(self, command: dict, request_id: str | None = None):
        body = {"version": 1, "request_id": request_id or uuid.uuid4().hex, "command": command}
        return _post(self.authority_url, body, self.authority_token, 30.0)
    def database_state(self):
        status, document = self.authority(
            {"command": "get_database_state", "database": self.database})
        if status != 200:
            raise RuntimeError("authority state failed: HTTP %d %r" % (status, document))
        return document["result"]

    def revoke(self, expected_epoch: int):
        request_id = uuid.uuid4().hex
        return self.authority({
            "command": "revoke",
            "request": {"request_id": request_id, "database": self.database,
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
              lease_id: str, role: str = "writer"):
        intent = {"kind": "grant",
                  "intent": {"database": self.database, "worker_id": worker_id,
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

    def database_entry(self, worker_state: dict):
        key = "%s/%s" % (self.database["namespace"]["tenant"],
                         self.database["namespace"]["database"])
        for entry in worker_state.get("databases") or []:
            if entry.get("database") == self.database:
                return entry
        return None


def load(connection: str, run_dir: str) -> Stack:
    return Stack(pathlib.Path(connection), pathlib.Path(run_dir))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--connection", required=True)
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("command", choices=("state", "metrics", "workers", "worker"))
    parser.add_argument("--worker", default="worker-a")
    arguments = parser.parse_args()
    stack = load(arguments.connection, arguments.run_dir)
    if arguments.command == "state":
        print(json.dumps(stack.database_state(), indent=2, sort_keys=True))
    elif arguments.command == "metrics":
        print(json.dumps(stack.metrics(), indent=2, sort_keys=True))
    elif arguments.command == "workers":
        out = {}
        for worker in stack.workers:
            try:
                state = stack.worker_state(worker)
                out[worker] = {"databases": state.get("databases"),
                               "failures": state.get("failures")}
            except Exception as error:  # noqa: BLE001 - report, never hide
                out[worker] = {"error": str(error)}
        print(json.dumps(out, indent=2, sort_keys=True))
    else:
        print(json.dumps(stack.worker_state(arguments.worker), indent=2, sort_keys=True))
