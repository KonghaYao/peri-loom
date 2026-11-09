"""Shared plumbing for the r84 Gate 0 checks.

Only pre-existing interfaces are used: the launcher (`dev.py`), the platform HTTP API,
the worker `/control` command surface, `netstat`, `ps` and the frozen slow-diagnostic
sink. No metric code, no delay injection, no probe binary.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import signal
import socket
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

D = pathlib.Path(os.environ.get(
    "R84_G0_D", "/private/tmp/r84-construction/wt/docs/performance-review/"
                "2026-11-06-r84-local-lease-revocation-decisive"))
RAW = pathlib.Path(os.environ.get("R84_G0_RAW", str(D / "gate0" / "raw")))
BIN = pathlib.Path(os.environ.get("R84_G0_BIN", "/private/tmp/r84-stageA-exec/bin"))
DEV_PY = pathlib.Path(os.environ.get(
    "R84_G0_DEV_PY", "/private/tmp/r84-stageA-exec/src/cand/prototypes/v1/platform/dev.py"))
SEED = pathlib.Path("/private/tmp/r84-construction/wt/scripts/perf-reliability/issue28/"
                    "fixture.py").parent / "run.py"
SEED_FIXTURE = pathlib.Path("/private/tmp/r84-construction/wt/docs/performance-review/"
                            "2026-11-04-r56-cursor-page-pipeline/fixture/seed_fixture.py")
WORK = pathlib.Path(os.environ.get("R84_G0_WORK", "/private/tmp/r84-stageA-exec/g0"))
# rerun1 用新的 run 根目录（launcher 的 dirty-marker 语义拒绝复用旧目录）；
# 不设环境变量时仍落在阶段 A 的 runs 目录，行为与阶段 A 完全一致。
RUNS = pathlib.Path(os.environ.get("R84_G0_RUNS", "/private/tmp/r84-stageA-exec/runs"))

SUMMARY_RE = re.compile(
    r"NATIVE_LEASE_REVALIDATE pass=(\d+) interval_ms=(\d+) polled=(\d+) skipped=(\d+) "
    r"ok=(\d+) revoked=(\d+) mismatch=(\d+) errors=(\d+) elapsed_us=(\d+)")
REVOKED_RE = re.compile(
    r"level=warn event=lease_revalidation outcome=revoked database=(\S+) reason=(\w+)")
RECOVERED_RE = re.compile(r"level=info event=lease_revalidation outcome=recovered")

SECRET_ENV = ("PERI_WORKER_AUTHORITY_TOKEN", "PERI_WORKER_CONTROL_TOKEN",
              "PERI_WORKER_SQL_TOKEN", "PERI_WORKER_KEY_TOKEN")


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha256_file(path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def redact(value):
    if isinstance(value, dict):
        return {k: ("<REDACTED>" if k.upper() in SECRET_ENV else redact(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def http_json(method: str, url: str, token: str | None, body=None, timeout: float = 30.0,
              extra_headers: dict | None = None):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if extra_headers:
        headers.update(extra_headers)
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            try:
                return response.status, json.loads(raw or b"{}"), None
            except ValueError:
                return response.status, {"raw": raw[:800].decode("utf-8", "replace")}, None
    except urllib.error.HTTPError as error:
        raw = error.read() or b"{}"
        try:
            return error.code, json.loads(raw), None
        except ValueError:
            return error.code, {"raw": raw[:800].decode("utf-8", "replace")}, None
    except Exception as error:  # noqa: BLE001 - a transport failure is evidence
        return None, None, "%s: %s" % (type(error).__name__, error)


class Tail:
    """Incremental line reader that keeps partial lines and never seeks backwards."""

    def __init__(self, path: pathlib.Path):
        self.path = pathlib.Path(path)
        self.offset = 0
        self.buffer = b""

    def reset(self) -> None:
        self.offset = 0
        self.buffer = b""

    def seek_end(self) -> int:
        """Skip everything written so far; only lines appended afterwards are returned."""
        try:
            self.offset = self.path.stat().st_size
        except FileNotFoundError:
            self.offset = 0
        self.buffer = b""
        return self.offset

    def new_lines(self) -> list[str]:
        try:
            size = self.path.stat().st_size
        except FileNotFoundError:
            return []
        if size < self.offset:
            self.offset = 0
            self.buffer = b""
        if size == self.offset:
            return []
        with open(self.path, "rb") as handle:
            handle.seek(self.offset)
            chunk = handle.read(size - self.offset)
        self.offset = size
        data = self.buffer + chunk
        parts = data.split(b"\n")
        self.buffer = parts.pop()
        return [p.decode("utf-8", "replace") for p in parts]


class SinkTail:
    def __init__(self, path: pathlib.Path):
        self.tail = Tail(path)
        self.invalid = 0

    def reset(self) -> None:
        self.tail.reset()

    def seek_end(self) -> int:
        return self.tail.seek_end()

    def size(self) -> int:
        return self.tail.size()

    def events(self) -> list[dict]:
        out = []
        for line in self.tail.new_lines():
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                self.invalid += 1
        return out


def parse_summary(line: str):
    match = SUMMARY_RE.search(line)
    if not match:
        return None
    keys = ("pass", "interval_ms", "polled", "skipped", "ok", "revoked", "mismatch",
            "errors", "elapsed_us")
    record = {key: int(value) for key, value in zip(keys, match.groups())}
    record["raw"] = line.strip()
    return record


def string_count(path, needle) -> int:
    """Count lines of `strings <path> | grep -c <needle>` (0 when grep finds nothing)."""
    strings = subprocess.run(["strings", str(path)], capture_output=True, text=True,
                             check=False).stdout
    return sum(1 for line in strings.splitlines() if needle in line)


def wait_ready(log_path: pathlib.Path, process: subprocess.Popen, timeout: float) -> dict:
    started = time.time()
    while time.time() - started < timeout:
        if process.poll() is not None:
            text = log_path.read_text(errors="replace") if log_path.exists() else ""
            return {"ready": False, "exit_code": process.poll(), "log_tail": text[-4000:]}
        text = log_path.read_text(errors="replace") if log_path.exists() else ""
        if '{"ready": true' in text:
            return {"ready": True, "seconds": round(time.time() - started, 2)}
        time.sleep(0.2)
    text = log_path.read_text(errors="replace") if log_path.exists() else ""
    return {"ready": False, "timeout": timeout, "log_tail": text[-4000:]}


def wait_port(address: str, timeout: float) -> dict:
    host, _, port = address.rpartition(":")
    host = host.strip("[]")
    started = time.time()
    while time.time() - started < timeout:
        try:
            with socket.create_connection((host, int(port)), timeout=0.5):
                return {"listening": True, "seconds": round(time.time() - started, 3)}
        except OSError:
            time.sleep(0.02)
    return {"listening": False, "timeout": timeout}


def port_busy(port: int) -> bool:
    listing = subprocess.run(["netstat", "-an", "-p", "tcp"], capture_output=True,
                             text=True, check=False).stdout
    return bool(re.search(r"\.%d\s+\S+\s+LISTEN" % port, listing))


def ps_environ(pid: int) -> dict:
    out = subprocess.run(["ps", "-Eww", "-p", str(pid)], capture_output=True,
                         text=True, check=False).stdout
    lines = out.strip().splitlines()
    if len(lines) < 2:
        return {}
    result = {}
    for token in lines[-1].split(" "):
        if "=" in token:
            name, _, value = token.partition("=")
            result[name] = value
    return result


def pct(values, p):
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * p
    low = int(index)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (index - low)


class Stack:
    def __init__(self, label: str, run_dir: pathlib.Path, port: int, diag_dir: pathlib.Path,
                 worker: pathlib.Path, env_extra: dict, platform: pathlib.Path = None):
        self.label = label
        self.run_dir = pathlib.Path(run_dir)
        self.port = port
        self.diag_dir = pathlib.Path(diag_dir)
        self.worker = pathlib.Path(worker)
        self.platform = pathlib.Path(platform or (BIN / "peri-platform-cand"))
        self.env_extra = dict(env_extra)
        self.log = WORK / "logs" / ("%s-launcher.log" % label)
        self.log.parent.mkdir(parents=True, exist_ok=True)
        self.process = None
        self.document = {"label": label, "run_dir": str(self.run_dir), "port": port,
                         "worker": str(self.worker), "worker_sha256": sha256_file(self.worker),
                         "platform": str(self.platform),
                         "platform_sha256": sha256_file(self.platform),
                         "dev_py": str(DEV_PY), "dev_py_sha256": sha256_file(DEV_PY),
                         "env_extra": redact(self.env_extra), "started_utc": now_utc()}

    def environment(self) -> dict:
        env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"],
               "TMPDIR": os.environ.get("TMPDIR", "/private/tmp"),
               "LANG": os.environ.get("LANG", "en_US.UTF-8"), "TZ": "UTC",
               "PERI_RUST_BINARY": str(self.worker),
               "PERI_PLATFORM_BINARY": str(self.platform)}
        env.update(self.env_extra)
        return env

    def launch(self, timeout: float = 240.0) -> bool:
        self.run_dir.parent.mkdir(parents=True, exist_ok=True)
        command = [sys.executable, str(DEV_PY), "--run-dir", str(self.run_dir),
                   "--no-build", "--listen", "127.0.0.1:%d" % self.port]
        with open(self.log, "ab") as log:
            self.process = subprocess.Popen(command, env=self.environment(), stdout=log,
                                            stderr=log, stdin=subprocess.DEVNULL,
                                            start_new_session=True)
        ready = wait_ready(self.log, self.process, timeout)
        self.document["launch"] = {"command": command, "launcher_pid": self.process.pid,
                                   "log": str(self.log), "ready": ready}
        import atexit
        atexit.register(self._emergency_stop)
        if not ready.get("ready"):
            return False
        self.read_stack()
        return True

    def _emergency_stop(self):
        try:
            if self.process is not None and self.process.poll() is None:
                self.process.send_signal(signal.SIGTERM)
                self.process.wait(timeout=180)
        except Exception:  # noqa: BLE001 - an atexit hook must not mask the real error
            pass

    def read_stack(self):
        connection = json.loads((self.run_dir / "connection.json").read_text())
        self.platform_config = json.loads((self.run_dir / "platform.json").read_text())
        self.topology = json.loads((self.run_dir / "topology.json").read_text())
        self.endpoint = connection["endpoint"].rstrip("/")
        self.project_key = connection["project_api_key"]
        self.global_key = connection["global_api_key"]
        self.database = connection["database"]
        self.pids = {name: int(entry["pid"])
                     for name, entry in self.topology["processes"].items()}
        self.worker_control = {}
        for entry in self.platform_config["controller"]["workers"]:
            self.worker_control[entry["worker"]["id"]] = {
                "address": entry["worker"]["address"].rstrip("/"),
                "token": entry["control_token"],
            }
        self.authority_url = self.platform_config["controller"]["authority_url"].rstrip("/") + "/"
        self.authority_token = self.platform_config["controller"]["authority_token"]
        self.logs = {name: self.run_dir / "logs" / ("%s.log" % name)
                     for name in ("authority", "platform", "worker-a", "worker-b")}
        self.document["stack"] = {
            "gateway": self.endpoint,
            "authority": self.authority_url,
            "workers": {name: entry["address"] for name, entry in self.worker_control.items()},
            "pids": self.pids}

    # ------------------------------------------------------------------ actions
    def metrics(self):
        return http_json("GET", self.endpoint + "/v1/metrics", self.global_key, None, 30.0)

    def sql(self, path: str, body: dict, timeout: float = 40.0):
        return http_json("POST", self.endpoint + path, self.project_key, body, timeout)

    def open_session(self, database=None):
        return self.sql("/v1/sql/open", {"database": database or self.database})

    def open_session_id(self, database=None):
        status, body, error = self.open_session(database)
        session = ((body or {}).get("result") or {}).get("session")
        return status, session, body, error

    def query(self, session: str, sql: str, args=None):
        body = {"session": session, "sql": sql}
        if args:
            body["args"] = args
        return self.sql("/v1/sql/query", body)

    def close_session(self, session: str):
        return self.sql("/v1/sql/close", {"session": session})

    def worker_state(self, worker_id: str = "worker-a", timeout: float = 20.0):
        entry = self.worker_control[worker_id]
        body = {"version": 1, "request_id": uuid.uuid4().hex,
                "command": {"command": "ownership",
                            "action": {"command": "get_worker_state"}}}
        return http_json("POST", entry["address"] + "/control", entry["token"], body, timeout)

    def worker_metrics(self, worker_id: str = "worker-a", timeout: float = 20.0):
        entry = self.worker_control[worker_id]
        body = {"version": 1, "request_id": uuid.uuid4().hex,
                "command": {"command": "get_metrics"}}
        return http_json("POST", entry["address"] + "/control", entry["token"], body, timeout)

    def authority(self, command, timeout: float = 20.0, request_id: str | None = None):
        identifier = request_id or uuid.uuid4().hex
        return http_json("POST", self.authority_url, self.authority_token,
                         {"version": 1, "request_id": identifier, "command": command},
                         timeout)

    def hrana_pipeline(self, requests, timeout: float = 60.0, request_id: str | None = None):
        """One Hrana JSON pipeline request, exactly the F1 wire shape."""
        namespace = self.database["namespace"]
        path = "/db/%s/%s/%s/v3/pipeline" % (namespace["tenant"], namespace["database"],
                                            self.database["branch"])
        encoded = []
        for request in requests:
            if request["type"] == "close":
                encoded.append({"type": "close"})
                continue
            statement = {"sql": request["sql"], "want_rows": bool(request.get("want_rows"))}
            if request.get("args"):
                statement["args"] = list(request["args"])
            encoded.append({"type": "execute", "stmt": statement})
        headers = {"X-Request-ID": request_id} if request_id else None
        return http_json("POST", self.endpoint + path, self.project_key,
                         {"requests": encoded}, timeout, headers)

    def seed(self, timeout: float = 300.0) -> dict:
        result = subprocess.run([sys.executable, str(SEED_FIXTURE),
                                 str(self.run_dir / "connection.json")],
                                capture_output=True, text=True, timeout=timeout)
        return {"exit_code": result.returncode, "stdout_tail": result.stdout.strip().splitlines()[-3:],
                "stderr_tail": result.stderr.strip().splitlines()[-2:]}

    def stop(self, timeout: float = 240.0) -> dict:
        if self.process is None:
            return {"stopped": False, "reason": "not started"}
        if self.process.poll() is not None:
            return {"stopped": True, "exit_code": self.process.poll(), "signal": None}
        self.process.send_signal(signal.SIGTERM)
        try:
            code = self.process.wait(timeout=timeout)
            return {"stopped": True, "exit_code": code, "signal": "SIGTERM"}
        except subprocess.TimeoutExpired:
            self.process.send_signal(signal.SIGKILL)
            code = self.process.wait(timeout=60)
            return {"stopped": True, "exit_code": code, "signal": "SIGKILL",
                    "deviation": "launcher required SIGKILL to stop"}

    def launcher_stop_record(self) -> dict:
        path = self.run_dir / "launcher-stop.json"
        record = {}
        try:
            signed = json.loads(path.read_text())
            key_file = self.run_dir / "keys" / "owned-proof.key"
            payload = signed.get("payload")
            mac = signed.get("mac")
            verified = False
            if isinstance(payload, str) and isinstance(mac, str) and key_file.exists():
                import hmac as _hmac
                verified = _hmac.compare_digest(
                    mac, _hmac.new(key_file.read_bytes(), payload.encode(),
                                   hashlib.sha256).hexdigest())
            body = json.loads(payload) if isinstance(payload, str) else {}
            record = {key: body.get(key) for key in
                      ("outcome", "reason", "unresolved_operations", "terminal_proof_written")}
            record["hmac_verified"] = verified
        except Exception as error:  # noqa: BLE001 - a missing stop record is evidence
            record = {"error": "%s: %s" % (type(error).__name__, error)}
        return record


def write_json(path, payload):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def audit_chain(run_dir: pathlib.Path) -> dict:
    """Parse the durable audit log into count + chain continuity (no client involved)."""
    directory = run_dir / "audit"
    files = sorted(p for p in directory.glob("events*") if p.is_file()
                   and not p.name.endswith((".head", ".lock", ".floor"))) if directory.exists() else []
    previous = None
    expected = None
    records = 0
    gaps = []
    mismatches = []
    tail_hash = None
    first_sequence = None
    last_sequence = None
    for path in files:
        for line in path.read_text(errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError:
                gaps.append({"file": path.name, "reason": "unparsable"})
                continue
            payload = record.get("payload") or {}
            sequence = payload.get("sequence")
            records += 1
            if first_sequence is None:
                first_sequence = sequence
            if expected is not None and sequence != expected:
                gaps.append({"file": path.name, "expected": expected, "actual": sequence})
            if previous is not None and payload.get("previous") != previous:
                mismatches.append({"file": path.name, "sequence": sequence,
                                   "expected_previous": previous,
                                   "actual_previous": payload.get("previous")})
            if isinstance(sequence, int):
                expected = sequence + 1
                last_sequence = sequence
            previous = record.get("hash")
            tail_hash = record.get("hash")
    return {"files": [p.name for p in files], "records": records,
            "first_sequence": first_sequence, "last_sequence": last_sequence,
            "sequence_gaps": gaps, "previous_mismatches": mismatches,
            "tail_hash": tail_hash,
            "head_equals_tail": not gaps and not mismatches and tail_hash is not None,
            "next_expected_sequence": expected}


def tree_snapshot(root: pathlib.Path) -> dict:
    entries = {}
    if not root.exists():
        return {"root": str(root), "exists": False, "files": 0, "max_mtime_ns": 0}
    for path in root.rglob("*"):
        if path.is_file():
            stat = path.stat()
            entries[str(path.relative_to(root))] = {"size": stat.st_size,
                                                    "mtime_ns": stat.st_mtime_ns}
    return {"root": str(root), "exists": True, "files": len(entries),
            "max_mtime_ns": max((v["mtime_ns"] for v in entries.values()), default=0),
            "digest": hashlib.sha256(json.dumps(
                {k: (v["size"], v["mtime_ns"]) for k, v in sorted(entries.items())},
                sort_keys=True).encode()).hexdigest(),
            "entries": entries}
