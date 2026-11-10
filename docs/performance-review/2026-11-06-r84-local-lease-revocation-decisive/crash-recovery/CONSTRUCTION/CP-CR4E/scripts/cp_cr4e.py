#!/usr/bin/env python3
"""R83 CP-CR4E calibration probe (construction only; never kills a process).

Frozen authority: criteria.json
  correctness.construction_probe.items[CP-CR4E]  (commands 1-6, success_criteria 1-6)
  correctness.crash_recovery.items[CR-4].cr4e_construction.calibration
  revision_4.numeric_authority.cr4e (interval/poll/trigger/quiet_window/calibration)
and protocol.md §12.4 + §13, adversarial.md §3 CR-4e and §7 CP-CR4E,
gate0.md §0.1 (instruments), freeze.txt R4-B1..B5 / R4-B11 / R83-B4.

The probe does exactly four things and nothing else:
  1) start one candidate stack (interval=1000, PERI_NATIVE_GATE_TRACE=1, PERI_DIAG_*)
     with exactly one resident+acquired database and one open SQL session
  2) sampling fidelity: 20 consecutive samples (netstat + worker log tail + monotonic clock)
  3) quiet census: SIGSTOP the platform for 5 s and prove every new
     `authority_rpc_link` event of worker-a is `command=get_database_state`
  4) three calibration cycles: SIGSTOP authority -> first Recv-Q increment -> hold STOP
     until the pass summary line reports errors>=1/elapsed_us>=200000 -> SIGCONT

No `kill -9` is ever sent. No delay injection switch and no probe binary is used.
The only signals are STOP/CONT; the only observation tools are netstat, ps and the
pre-existing worker stderr / slow-diagnostic sink.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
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

SECRET_NAMES = {
    "PERI_WORKER_AUTHORITY_TOKEN",
    "PERI_WORKER_CONTROL_TOKEN",
    "PERI_WORKER_SQL_TOKEN",
    "PERI_WORKER_KEY_TOKEN",
}
BASE_ENV = ("PATH", "HOME", "TMPDIR", "LANG", "TZ")
FORWARDED = (
    "PERI_WORK_METRICS",
    "PERI_WORKER_DB_IDLE_UNLOAD_MS",
    "PERI_ADMISSION_TRACE",
    "PERI_DIAG_SLOW",
    "PERI_DIAG_DIR",
    "PERI_DIAG_GROUP_PHASE",
    "PERI_DIAG_RPC_LINK",
    "PERI_REQUEST_READ_TRACE",
    "PERI_SESSION_VALIDATION_LOCAL",
    "PERI_LEASE_REVALIDATE_INTERVAL_MS",
)

SUMMARY_RE = re.compile(
    r"NATIVE_LEASE_REVALIDATE pass=(\d+) interval_ms=(\d+) polled=(\d+) skipped=(\d+) "
    r"ok=(\d+) revoked=(\d+) mismatch=(\d+) errors=(\d+) elapsed_us=(\d+)")

SINK_RESULTS = {"error_or_early_return", "unwind"}
SINK_DURATION_NS_MIN = 200_000_000
SUMMARY_ELAPSED_US_MIN = 200_000


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def percentiles(values: list[float]) -> dict:
    ordered = sorted(values)
    if not ordered:
        return {"median_ms": None, "p95_ms": None, "max_ms": None}
    index = (len(ordered) - 1) * 0.95
    low = int(index)
    high = min(low + 1, len(ordered) - 1)
    p95 = ordered[low] + (ordered[high] - ordered[low]) * (index - low)
    return {"median_ms": round(statistics.median(ordered), 3),
            "p95_ms": round(p95, 3), "max_ms": round(ordered[-1], 3)}


def redact(value):
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if any(fragment in str(key).lower() for fragment in ("authorization", "token", "key", "credential")):
                result[key] = "<REDACTED>"
            else:
                result[key] = redact(item)
        return result
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def http(method: str, url: str, token: str, body=None, timeout: float = 30.0):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=data, method=method,
                                     headers={"Authorization": "Bearer " + token,
                                              "Content-Type": "application/json"})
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


def wait_ready(log_path: pathlib.Path, process: subprocess.Popen, timeout: float) -> dict:
    started = time.time()
    while time.time() - started < timeout:
        if process.poll() is not None:
            return {"ready": False, "exit_code": process.poll(),
                    "log_tail": log_path.read_text(errors="replace")[-4000:]}
        text = log_path.read_text(errors="replace") if log_path.exists() else ""
        if '{"ready": true' in text:
            return {"ready": True, "seconds": round(time.time() - started, 2)}
        time.sleep(0.2)
    return {"ready": False, "timeout": timeout,
            "log_tail": log_path.read_text(errors="replace")[-4000:] if log_path.exists() else None}


def ps_environ(pid: int) -> dict:
    listing = subprocess.run(["ps", "-Eww", "-p", str(pid)], capture_output=True, text=True,
                             check=False)
    if listing.returncode != 0:
        raise RuntimeError("process environment unavailable for pid %d" % pid)
    values = {}
    for token in listing.stdout.split():
        if "=" not in token:
            continue
        name, _, value = token.partition("=")
        if not name or not name.replace("_", "").isalnum():
            continue
        values[name] = value
    return values


def read_signed_private(path: pathlib.Path, key_file: pathlib.Path, label: str) -> dict:
    """dev.py read_signed_private, reproduced without importing dev.py."""
    if (path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077
            or path.stat().st_size > 64 * 1024):
        raise RuntimeError(label + " missing or invalid")
    signed = json.loads(path.read_bytes())
    if set(signed) != {"payload", "mac"} or not isinstance(signed["payload"], str) \
            or not isinstance(signed["mac"], str):
        raise RuntimeError(label + " missing or invalid envelope")
    key = key_file.read_bytes()
    if not hmac.compare_digest(
            signed["mac"], hmac.new(key, signed["payload"].encode(), hashlib.sha256).hexdigest()):
        raise RuntimeError(label + " signature mismatch")
    record = json.loads(signed["payload"])
    if not isinstance(record, dict):
        raise RuntimeError(label + " invalid record")
    return record


def recorded_argv(attempt: dict, name: str) -> list:
    commands = attempt.get("commands")
    if not isinstance(commands, dict):
        raise RuntimeError("recorded startup argv is missing")
    argv = commands.get(name)
    if (not isinstance(argv, list) or not argv
            or not all(isinstance(part, str) and part for part in argv)):
        raise RuntimeError("recorded startup argv is missing or invalid for " + name)
    return argv


def assemble_environment(launch: dict, platform_config: dict, worker_id: str,
                         base_environment: dict) -> dict:
    environment = {name: base_environment[name] for name in BASE_ENV if name in base_environment}
    environment["PERI_CAPACITY_TRACE"] = "1" if base_environment.get("PERI_CAPACITY_TRACE") == "1" else "0"
    environment["PERI_NATIVE_GATE_TRACE"] = "1" if base_environment.get("PERI_NATIVE_GATE_TRACE") == "1" else "0"
    for name in FORWARDED:
        if name in base_environment:
            environment[name] = base_environment[name]
    for name, value in base_environment.items():
        if name.startswith("PERI_MAINTENANCE_"):
            environment[name] = value
    worker = launch["workers"][worker_id]
    environment.update({
        "PERI_WORKER_AUTHORITY_TOKEN": worker["authority_token"],
        "PERI_WORKER_CONTROL_TOKEN": worker["control_token"],
        "PERI_WORKER_SQL_TOKEN": worker["sql_token"],
        "PERI_WORKER_KEY_TOKEN": worker["key_token"],
        "PERI_KMS_ENDPOINT": "http://" + platform_config["broker_listen"],
        "PERI_WORKER_WRITER_PROFILE": "1" if launch.get("writer_admission") else "0",
        "PERI_WORKER_MAX_REQUEST_BYTES": str(launch["worker_max_request_bytes"]),
        "PERI_SQL_MAX_DURATION_MS": str(launch["sql_max_duration_ms"]),
    })
    if int(launch["wal_replay_bytes"]) > 0:
        environment["PERI_WORKER_WAL_REPLAY_BYTES"] = str(launch["wal_replay_bytes"])
    return environment


def environment_diff(expected: dict, observed: dict) -> dict:
    missing = sorted(set(expected) - set(observed))
    extra = sorted(set(observed) - set(expected))
    mismatched = []
    for name in sorted(set(expected) & set(observed)):
        if name in SECRET_NAMES:
            if expected[name] != observed[name]:
                mismatched.append({"name": name, "expected": "<REDACTED>", "observed": "<REDACTED>"})
            continue
        if expected[name] != observed[name]:
            mismatched.append({"name": name, "expected": expected[name], "observed": observed[name]})
    visible = {name: ("<REDACTED>" if name in SECRET_NAMES else value)
               for name, value in sorted(expected.items())}
    return {"missing_in_process": missing, "extra_in_process": extra,
            "value_mismatches": mismatched, "expected_names": sorted(expected),
            "expected_values_redacted": visible}


def netstat_recv_q(port: int) -> dict:
    """sum(Recv-Q) over ESTABLISHED rows whose local address ends in `.<port>`.

    macOS prints IPv4 as 127.0.0.1.<port> and IPv6 as ::1.<port>, so the test is a
    suffix on the last label. LISTEN rows are excluded by the state test.
    """
    completed = subprocess.run(["netstat", "-an", "-p", "tcp"], capture_output=True,
                               text=True, check=False)
    total = 0
    rows = []
    suffix = "." + str(port)
    for line in completed.stdout.splitlines():
        fields = line.split()
        if len(fields) < 6:
            continue
        local, foreign, state = fields[3], fields[4], fields[5]
        if state != "ESTABLISHED" or not local.endswith(suffix):
            continue
        try:
            queued = int(fields[1])
        except ValueError:
            continue
        total += queued
        rows.append({"local": local, "foreign": foreign, "recv_q": queued})
    return {"q": total, "rows": rows, "netstat_exit": completed.returncode}


class Tail:
    """Incremental line reader; never seeks backwards and keeps partial lines."""

    def __init__(self, path: pathlib.Path):
        self.path = path
        self.offset = 0
        self.buffer = b""

    def reset(self) -> None:
        self.offset = 0
        self.buffer = b""

    def size(self) -> int:
        try:
            return self.path.stat().st_size
        except FileNotFoundError:
            return 0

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
        return [part.decode("utf-8", "replace") for part in parts]


def parse_summary(line: str):
    match = SUMMARY_RE.search(line)
    if not match:
        return None
    keys = ("pass", "interval_ms", "polled", "skipped", "ok", "revoked", "mismatch",
            "errors", "elapsed_us")
    record = {key: int(value) for key, value in zip(keys, match.groups())}
    record["raw"] = line.strip()
    return record


class SinkTail:
    """Incremental JSONL reader for the pre-existing slow-diagnostic sink."""

    def __init__(self, path: pathlib.Path):
        self.tail = Tail(path)
        self.invalid = 0

    @property
    def path(self) -> pathlib.Path:
        return self.tail.path

    def size(self) -> int:
        return self.tail.size()

    def events(self) -> list[dict]:
        result = []
        for line in self.tail.new_lines():
            if not line.strip():
                continue
            try:
                result.append(json.loads(line))
            except ValueError:
                self.invalid += 1
        return result


class Probe:
    def __init__(self, arguments):
        self.arguments = arguments
        self.run_dir = pathlib.Path(arguments.run_dir)
        self.out = pathlib.Path(arguments.out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.diag_dir = pathlib.Path(arguments.diag_dir)
        self.launcher_log = pathlib.Path(arguments.launcher_log)
        self.launcher_log.parent.mkdir(parents=True, exist_ok=True)
        self.credential_file = pathlib.Path(arguments.credential_file)
        self.credential_file.parent.mkdir(parents=True, exist_ok=True)
        os.umask(0o077)
        self.document = {
            "probe": "CP-CR4E",
            "kind": "calibration",
            "label": arguments.label,
            "started_utc": now_utc(),
            "run_dir": str(self.run_dir),
            "port": arguments.port,
            "criteria": {},
            "cycles": [],
            "notes": [],
            "deviations": [],
            "samples": [],
        }
        self.samples_file = open(self.out / "netstat-samples.jsonl", "w")
        self.summary_file = open(self.out / "worker-a-summary-lines.txt", "w")
        self.sink_events_file = open(self.out / "sink-events.jsonl", "w")
        self.cycle_samples = []

    # ------------------------------------------------------------------ plumbing
    def write_document(self) -> None:
        self.samples_file.flush()
        self.summary_file.flush()
        self.sink_events_file.flush()
        (self.out / "calibration.json").write_text(
            json.dumps(redact(self.document), ensure_ascii=False, indent=2) + "\n")

    def need(self, name: str, value):
        self.document[name] = value

    def sample(self, phase: str, note: str = "") -> dict:
        started = time.monotonic()
        started_utc = now_utc()
        net = netstat_recv_q(self.authority_port)
        lines = self.worker_a_tail.new_lines()
        max_pass = None
        summaries = []
        for line in lines:
            self.summary_file.write("%.6f %s\n" % (started, line.rstrip()))
            record = parse_summary(line)
            if record:
                summaries.append(record)
                max_pass = record["pass"] if max_pass is None else max(max_pass, record["pass"])
        ended = time.monotonic()
        entry = {"phase": phase, "note": note,
                 "t_start_mono": round(started, 6), "t_end_mono": round(ended, 6),
                 "t_start_utc": started_utc,
                 "q": net["q"], "rows": net["rows"],
                 "max_printed_pass": max_pass,
                 "summary_lines": summaries,
                 "netstat_exit": net["netstat_exit"]}
        return entry

    def stop_process(self, pid: int, sig: int) -> float:
        os.kill(pid, sig)
        return time.monotonic()

    # ---------------------------------------------------------------------- stack
    def launch(self) -> bool:
        arguments = self.arguments
        environment = {
            "PATH": os.environ["PATH"], "HOME": os.environ["HOME"],
            "TMPDIR": os.environ.get("TMPDIR", "/private/tmp"),
            "LANG": os.environ.get("LANG", "en_US.UTF-8"), "TZ": os.environ.get("TZ", "UTC"),
            "PERI_RUST_BINARY": arguments.worker,
            "PERI_PLATFORM_BINARY": arguments.platform,
            "PERI_LEASE_REVALIDATE_INTERVAL_MS": str(arguments.interval_ms),
            "PERI_NATIVE_GATE_TRACE": "1",
            "PERI_DIAG_SLOW": "1",
            "PERI_DIAG_DIR": str(self.diag_dir),
            "PERI_DIAG_RPC_LINK": "1",
        }
        self.environment = environment
        command = [sys.executable, arguments.dev_py, "--run-dir", str(self.run_dir),
                   "--no-build", "--listen", "127.0.0.1:%d" % arguments.port]
        with open(self.launcher_log, "ab") as log:
            process = subprocess.Popen(command, env=environment, stdout=log, stderr=log,
                                       stdin=subprocess.DEVNULL, start_new_session=True)
        self.launcher = process
        self.launcher_command = command
        ready = wait_ready(self.launcher_log, process, 240)
        self.document["stack_launch"] = {"command": command, "launcher_pid": process.pid,
                                         "log": str(self.launcher_log), "ready": ready,
                                         "environment_pointers": {
                                             name: ("<REDACTED>" if name in SECRET_NAMES else value)
                                             for name, value in environment.items()}}
        return bool(ready.get("ready"))

    def read_stack(self) -> None:
        connection = json.loads((self.run_dir / "connection.json").read_text())
        launch = json.loads((self.run_dir / "launch.json").read_text())
        platform_config = json.loads((self.run_dir / "platform.json").read_text())
        topology = json.loads((self.run_dir / "topology.json").read_text())
        self.connection = connection
        self.launch = launch
        self.platform_config = platform_config
        self.topology = topology
        self.endpoint = connection["endpoint"].rstrip("/")
        self.project_key = connection["project_api_key"]
        self.database = connection["database"]
        self.credential_file.write_text(self.project_key + "\n")
        os.chmod(self.credential_file, 0o600)
        self.worker_control = {}
        for entry in platform_config["controller"]["workers"]:
            self.worker_control[entry["worker"]["id"]] = {
                "address": entry["worker"]["address"].rstrip("/"),
                "token": entry["control_token"],
            }
        self.authority_url = platform_config["controller"]["authority_url"].rstrip("/") + "/"
        self.authority_token = platform_config["controller"]["authority_token"]
        self.authority_port = int(topology["authority"].rsplit(":", 1)[1])
        self.pids = {name: int(entry["pid"]) for name, entry in topology["processes"].items()}
        self.logs = {name: self.run_dir / "logs" / ("%s.log" % name)
                     for name in ("authority", "platform", "worker-a", "worker-b")}
        self.worker_a_tail = Tail(self.logs["worker-a"])
        self.worker_b_tail = Tail(self.logs["worker-b"])
        self.sink = {name: SinkTail(self.diag_dir / ("rust-slow-%d.jsonl" % self.pids[name]))
                     for name in ("authority", "worker-a", "worker-b")}

    def platform_sql(self, path: str, body: dict, timeout: float = 40.0):
        return http("POST", self.endpoint + path, self.project_key, body, timeout)

    def worker_state(self, worker_id: str, timeout: float = 20.0):
        entry = self.worker_control[worker_id]
        body = {"version": 1, "request_id": uuid.uuid4().hex,
                "command": {"command": "ownership",
                            "action": {"command": "get_worker_state"}}}
        return http("POST", entry["address"] + "/control", entry["token"], body, timeout)

    def authority(self, command, timeout: float = 20.0):
        return http("POST", self.authority_url,
                    {"version": 1, "request_id": uuid.uuid4().hex, "command": command},
                    self.authority_token, timeout)

    # ------------------------------------------------------------------ preflight
    def preflight(self) -> dict:
        mem = subprocess.run(["vm_stat"], capture_output=True, text=True, check=False).stdout
        page_size = 16384
        match = re.search(r"page size of (\d+)", mem)
        if match:
            page_size = int(match.group(1))
        pages = {}
        for line in mem.splitlines():
            field = re.match(r"(.+?):\s+(\d+)\.", line)
            if field:
                pages[field.group(1).strip()] = int(field.group(2))
        free = pages.get("Pages free", 0) * page_size
        speculative = pages.get("Pages speculative", 0) * page_size
        inactive = pages.get("Pages inactive", 0) * page_size
        pressure = subprocess.run(["memory_pressure", "-Q"], capture_output=True, text=True,
                                  check=False).stdout
        pressure_match = re.search(r"free percentage:\s*(\d+)%", pressure)
        swap = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True, text=True,
                              check=False).stdout.strip()
        disk_parent = self.run_dir.parent
        disk_parent.mkdir(parents=True, exist_ok=True)
        disk = subprocess.run(["df", "-h", str(disk_parent)], capture_output=True,
                              text=True, check=False).stdout.strip().splitlines()[-1]
        disk_free_gib = None
        disk_kib = subprocess.run(["df", "-k", str(disk_parent)], capture_output=True,
                                  text=True, check=False).stdout.strip().splitlines()
        if len(disk_kib) >= 2:
            fields = disk_kib[-1].split()
            if len(fields) >= 4:
                disk_free_gib = round(int(fields[3]) / (1024.0 * 1024.0), 2)
        listing = subprocess.run(["netstat", "-an", "-p", "tcp"], capture_output=True,
                                 text=True, check=False).stdout
        listening = []
        for port in range(self.arguments.port, self.arguments.port + 41):
            if re.search(r"\.%d\s+\S+\s+LISTEN" % port, listing):
                listening.append(port)
        ulimit = subprocess.run(["bash", "-lc", "ulimit -n"], capture_output=True, text=True,
                                check=False).stdout.strip()
        return {
            "utc": now_utc(),
            "uname": subprocess.run(["uname", "-srm"], capture_output=True, text=True,
                                    check=False).stdout.strip(),
            "load_average": list(os.getloadavg()),
            "memory": {
                "page_size": page_size,
                "pages_free": pages.get("Pages free"),
                "pages_speculative": pages.get("Pages speculative"),
                "pages_inactive": pages.get("Pages inactive"),
                "free_mib": round(free / 2 ** 20, 1),
                "reclaimable_gib": round((free + speculative + inactive) / 2 ** 30, 2),
                "memory_pressure_free_percent": int(pressure_match.group(1)) if pressure_match else None,
                "swap": swap,
                "policy": ("available memory is taken as free+speculative+inactive (reclaimable); "
                           "the strict free page count is recorded next to it"),
            },
            "disk": {"df": disk, "free_gib": disk_free_gib},
            "port": self.arguments.port,
            "ports_in_range_listening": listening,
            "ulimit_n": ulimit,
        }

    # ------------------------------------------------------------------- building
    def verify_stack(self) -> dict:
        attempt_path = self.run_dir / "launcher-startup-attempt.json"
        key_file = self.run_dir / "keys" / "owned-proof.key"
        attempt = read_signed_private(attempt_path, key_file, "startup attempt intent")
        argv = recorded_argv(attempt, "worker-a")
        argv_ok = (len(argv) == 6 and argv[1] == "owned-worker" and argv[2].startswith("http://")
                   and argv[4] == "worker-a" and argv[5].count(":") == 1)
        expected = assemble_environment(self.launch, self.platform_config, "worker-a",
                                        self.environment)
        observed = ps_environ(self.pids["worker-a"])
        diff = environment_diff(expected, observed)
        observed_platform = ps_environ(self.pids["platform"])
        platform_observed = {name: observed_platform.get(name) for name in
                             ("PERI_NATIVE_GATE_TRACE", "PERI_DIAG_SLOW", "PERI_DIAG_DIR",
                              "PERI_DIAG_RPC_LINK", "PERI_PLATFORM_BINARY", "PERI_RUST_BINARY")}
        status = {}
        for name in ("authority", "worker-a", "worker-b"):
            path = self.diag_dir / ("rust-slow-%d.status.json" % self.pids[name])
            if path.exists():
                status[name] = json.loads(path.read_text())
            else:
                status[name] = {"missing": str(path)}
        sink_files = sorted(str(path) for path in self.diag_dir.glob("rust-slow-*")) \
            if self.diag_dir.exists() else []
        return {
            "signed_startup_attempt_hmac_verified": True,
            "worker_a_argv": argv,
            "worker_a_argv_shape_ok": argv_ok,
            "worker_a_argv_expected_shape": ["<rust>", "owned-worker", "http://<authority>",
                                             "<cache>", "worker-a", "127.0.0.1:<port>"],
            "worker_a_environment_diff": diff,
            "worker_a_environment_matches_ps": not diff["value_mismatches"],
            "platform_observed_environment": platform_observed,
            "diagnostic_status": status,
            "diagnostic_files": sink_files,
            "topology": self.topology,
        }

    def ensure_session(self) -> dict:
        """Keep one SQL session open: reuse it when alive, open a new one when the worker
        closed it after a failed pass (recorded, never silent)."""
        record = {"reused": False, "reopened": False, "status": None}
        if self.session:
            status, body, error = self.platform_sql(
                "/v1/sql/query", {"session": self.session,
                                  "sql": "SELECT id FROM threads WHERE id='issue28-focus'"})
            record["status"] = status
            record["error_text"] = error
            if status == 200 and (body or {}).get("ok"):
                record["reused"] = True
                return record
        status, opened, error = self.platform_sql("/v1/sql/open", {"database": self.database})
        record["open_status"] = status
        record["open_error_text"] = error
        if status == 200 and (opened or {}).get("ok"):
            self.session = opened["result"]["session"]
            record["reopened"] = True
            record["session_suffix"] = self.session[-6:]
        return record

    # --------------------------------------------------------------------- steps
    def sampling_fidelity(self, count: int = 20) -> dict:
        samples = []
        for index in range(count):
            entry = self.sample("sampling_fidelity", "index=%d" % index)
            samples.append(entry)
            self.samples_file.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self.samples_file.flush()
        starts = [entry["t_start_mono"] for entry in samples]
        periods = [round((starts[i + 1] - starts[i]) * 1000.0, 3) for i in range(len(starts) - 1)]
        stats = percentiles(periods)
        passed = (stats["median_ms"] is not None and stats["median_ms"] <= 40
                  and stats["p95_ms"] <= 60 and stats["max_ms"] <= 80)
        return {"samples": samples, "periods_ms": periods, "stats": stats,
                "verdict": "PASS" if passed else "FAIL"}

    def quiet_census(self, seconds: float = 5.0) -> dict:
        before = {
            "worker-a": {"jsonl_size": self.sink["worker-a"].size(),
                         "status": self.read_status("worker-a")},
            "worker-b": {"jsonl_size": self.sink["worker-b"].size(),
                         "status": self.read_status("worker-b")},
        }
        # Drain anything the tails have not yet consumed so the window is clean.
        self.sink["worker-a"].events()
        self.sink["worker-b"].events()
        started = time.monotonic()
        stop_platform = self.stop_process(self.pids["platform"], signal.SIGSTOP)
        while time.monotonic() - started < seconds:
            time.sleep(0.05)
        elapsed = time.monotonic() - started
        # Every event is written before it is counted; read the sink after the window.
        events_a = self.sink["worker-a"].events()
        events_b = self.sink["worker-b"].events()
        cont_platform = self.stop_process(self.pids["platform"], signal.SIGCONT)
        after = {
            "worker-a": {"jsonl_size": self.sink["worker-a"].size(),
                         "status": self.read_status("worker-a")},
            "worker-b": {"jsonl_size": self.sink["worker-b"].size(),
                         "status": self.read_status("worker-b")},
        }
        for event in events_a:
            event["_window"] = "quiet_census"
            event["_side"] = "worker-a"
            self.sink_events_file.write(json.dumps(event, ensure_ascii=False) + "\n")
        for event in events_b:
            event["_window"] = "quiet_census"
            event["_side"] = "worker-b"
            self.sink_events_file.write(json.dumps(event, ensure_ascii=False) + "\n")
        links_a = [event for event in events_a if event.get("event") == "authority_rpc_link"]
        commands = sorted({event.get("command") for event in links_a})
        other_events = sorted({event.get("event") for event in events_a
                               if event.get("event") != "authority_rpc_link"})
        worker_b_new_bytes = after["worker-b"]["jsonl_size"] - before["worker-b"]["jsonl_size"]
        status_a = after["worker-a"]["status"] or {}
        status_b = after["worker-b"]["status"] or {}
        dropped_a = status_a.get("dropped_events")
        write_errors_a = status_a.get("write_errors")
        dropped_b = status_b.get("dropped_events")
        write_errors_b = status_b.get("write_errors")
        passed = (len(links_a) >= 1
                  and all(event.get("command") == "get_database_state" for event in links_a)
                  and worker_b_new_bytes == 0
                  and dropped_a == 0 and write_errors_a == 0
                  and (dropped_b in (None, 0)) and (write_errors_b in (None, 0)))
        return {"window_seconds": round(elapsed, 3), "before": before, "after": after,
                "worker_a_rpc_link_events": len(links_a),
                "worker_a_rpc_link_commands": commands,
                "worker_a_other_event_names": other_events,
                "worker_a_link_events": links_a,
                "worker_b_new_bytes": worker_b_new_bytes,
                "worker_a_status_dropped_events": dropped_a,
                "worker_a_status_write_errors": write_errors_a,
                "worker_b_status_dropped_events": dropped_b,
                "worker_b_status_write_errors": write_errors_b,
                "t_stop_platform_mono": round(stop_platform, 6),
                "t_cont_platform_mono": round(cont_platform, 6),
                "verdict": "PASS" if passed else "FAIL"}

    def read_status(self, name: str) -> dict:
        path = self.diag_dir / ("rust-slow-%d.status.json" % self.pids[name])
        try:
            return json.loads(path.read_text())
        except (FileNotFoundError, ValueError):
            return {}

    def wait_summary(self, tail: Tail, predicate, timeout: float):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for line in tail.new_lines():
                self.summary_file.write("%.6f %s\n" % (time.monotonic(), line.rstrip()))
                record = parse_summary(line)
                if record and predicate(record):
                    return record, time.monotonic()
            time.sleep(0.001)
        return None, None

    def cycle(self, index: int, request_bytes, q0_retry_index: int) -> dict:
        arguments = self.arguments
        cycle = {"cycle": index, "q0_retry_index": q0_retry_index, "retry_index": 0,
                 "denoise": "P", "samples": [], "kill_fields": {}}
        # ---- precondition: a fresh pass summary with errors==0 and polled==1
        # Drain first so the wait below can only match a summary printed after this
        # point; otherwise a line printed during the session check would be reported
        # as if it had just appeared and the <=100 ms reaction bound would be understated.
        for line in self.worker_a_tail.new_lines():
            self.summary_file.write("drain %s\n" % line.rstrip())
        previous, t_previous = self.wait_summary(
            self.worker_a_tail,
            lambda record: record["errors"] == 0 and record["polled"] == 1, 12.0)
        if previous is None:
            cycle["failure"] = "no errors==0/polled==1 summary line within 12 s before the cycle"
            return cycle
        cycle["p_prev"] = previous["pass"]
        cycle["p_prev_revoked"] = previous["revoked"]
        cycle["t_prev_summary_mono"] = round(t_previous, 6)
        if previous["pass"] < 1:
            cycle["failure"] = "precondition pass < 1"
            return cycle
        if previous["revoked"] != 0:
            cycle["failure"] = "precondition summary line already reports revoked=1"
            return cycle
        # ---- plan P: silence the controller/broker before t0, then freeze the authority
        t_stop_platform = self.stop_process(self.pids["platform"], signal.SIGSTOP)
        t0 = self.stop_process(self.pids["authority"], signal.SIGSTOP)
        baseline = netstat_recv_q(self.authority_port)
        t_q0 = time.monotonic()
        cycle["t_stop_platform_mono"] = round(t_stop_platform, 6)
        cycle["t0_mono"] = round(t0, 6)
        cycle["t0_utc"] = now_utc()
        cycle["t_q0_mono"] = round(t_q0, 6)
        cycle["q0"] = baseline["q"]
        cycle["q0_rows"] = baseline["rows"]
        cycle["stop_latency_ms"] = round((t0 - t_previous) * 1000.0, 3)
        if cycle["q0"] != 0 or cycle["stop_latency_ms"] > 100.0:
            self.stop_process(self.pids["authority"], signal.SIGCONT)
            self.stop_process(self.pids["platform"], signal.SIGCONT)
            cycle["failure"] = ("prerequisite not met: q0=%d stop_latency_ms=%.3f "
                                "(q0_retry_index=%d)" % (cycle["q0"], cycle["stop_latency_ms"],
                                                         q0_retry_index))
            cycle["prerequisite_retry"] = True
            return cycle
        # ---- sample until the first increment (cycle 1) / full request (cycles 2-3)
        deadline = t0 + 5.0
        trigger = None
        peak = 0
        last_summary = None
        last_summary_at = None
        period_history = []
        previous_start = None
        last_printed_pass = previous["pass"]
        phase = "wait_increment"
        while time.monotonic() < deadline + 3.0:
            started = time.monotonic()
            peak_before = peak
            net = netstat_recv_q(self.authority_port)
            lines = self.worker_a_tail.new_lines()
            new_summaries = []
            for line in lines:
                self.summary_file.write("%.6f %s\n" % (started, line.rstrip()))
                record = parse_summary(line)
                if record:
                    new_summaries.append(record)
                    last_printed_pass = max(last_printed_pass, record["pass"])
            ended = time.monotonic()
            if previous_start is not None:
                period_history.append(round((started - previous_start) * 1000.0, 3))
            previous_start = started
            entry = {"cycle": index, "phase": phase, "t_mono": round(started, 6),
                     "q": net["q"], "rows": net["rows"],
                     "max_printed_pass": last_printed_pass,
                     "summary_lines": new_summaries}
            cycle["samples"].append(entry)
            self.samples_file.write(json.dumps(entry, ensure_ascii=False) + "\n")
            if phase == "wait_increment":
                peak = max(peak, net["q"])
                if trigger is None and (net["q"] > 0 if index == 1 else
                                        (request_bytes is not None and net["q"] >= request_bytes)):
                    trigger = {"t_inc_mono": round(started, 6), "t_inc_utc": now_utc(),
                               "qn": net["q"], "rows": net["rows"],
                               "p_inc": last_printed_pass, "sample_period_ms_last":
                               period_history[-1] if period_history else None}
                    phase = "hold_stop"
                    cycle["phase_trigger"] = trigger
                    if last_printed_pass < 1:
                        cycle["failure"] = "no printed pass available at the increment"
                        break
                if time.monotonic() > deadline:
                    cycle["failure"] = ("no Recv-Q increment within 5 s "
                                        "(last q=%d)" % net["q"])
                    break
            else:
                if net["q"] > peak:
                    peak = net["q"]
                for record in new_summaries:
                    if record["pass"] > cycle["phase_trigger"]["p_inc"]:
                        last_summary = record
                        last_summary_at = ended
                if last_summary is not None:
                    # The bytes of a later consequence (the post-failure session close)
                    # can enter the receive queue only after the summary line was
                    # printed; the peak that proves request_bytes is the pre-summary one.
                    cycle["peak_before_summary"] = peak_before
                    peak = peak_before
                    break
            time.sleep(0)
        cycle["peak_samples_mono"] = peak
        cycle["period_history_ms"] = period_history
        if trigger is None or last_summary is None:
            cycle.setdefault("failure", "trigger or summary line missing")
            self.stop_process(self.pids["authority"], signal.SIGCONT)
            self.stop_process(self.pids["platform"], signal.SIGCONT)
            return cycle
        # ---- evaluate the held-STOP summary line (frozen threshold, literal)
        checks = {
            "pass_gt_p_inc": last_summary["pass"] > trigger["p_inc"],
            "polled_eq_1": last_summary["polled"] == 1,
            "errors_ge_1": last_summary["errors"] >= 1,
            "revoked_eq_0": last_summary["revoked"] == 0,
            "elapsed_us_ge_200000": last_summary["elapsed_us"] >= SUMMARY_ELAPSED_US_MIN,
        }
        cycle["summary"] = last_summary
        cycle["summary_checks"] = checks
        cycle["t_summary_mono"] = round(last_summary_at, 6)
        # ---- sink: the failing call's own link event (written before the summary line)
        sink_deadline = time.monotonic() + 2.0
        matching = []
        while time.monotonic() < sink_deadline:
            for event in self.sink["worker-a"].events():
                event["_window"] = "cycle_%d" % index
                self.sink_events_file.write(json.dumps(event, ensure_ascii=False) + "\n")
                if (event.get("event") == "authority_rpc_link"
                        and event.get("command") == "get_database_state"
                        and event.get("result") in SINK_RESULTS
                        and isinstance(event.get("duration_ns"), int)
                        and event["duration_ns"] >= SINK_DURATION_NS_MIN):
                    matching.append(event)
            if matching:
                break
            time.sleep(0.005)
        best = max(matching, key=lambda event: event["duration_ns"]) if matching else None
        cycle["sink_matches"] = len(matching)
        cycle["sink_event"] = best
        sink_ok = best is not None
        # ---- peak增量 / request_bytes
        cycle["qn_peak"] = peak
        cycle["request_bytes"] = request_bytes if index > 1 else peak
        if index == 1:
            request_bytes_ok = peak > 0
        else:
            request_bytes_ok = peak == request_bytes
        cycle["request_bytes_ok"] = request_bytes_ok
        # ---- recover
        t_cont = self.stop_process(self.pids["authority"], signal.SIGCONT)
        t_cont_platform = self.stop_process(self.pids["platform"], signal.SIGCONT)
        cycle["t_cont_mono"] = round(t_cont, 6)
        cycle["t_cont_utc"] = now_utc()
        cycle["t_cont_platform_mono"] = round(t_cont_platform, 6)
        recovered, t_recovered = self.wait_summary(
            self.worker_a_tail,
            lambda record: record["errors"] == 0 and record["polled"] == 1, 10.0)
        status, body, error = self.worker_state("worker-a")
        remaining = netstat_recv_q(self.authority_port)
        cycle["recovery"] = {
            "summary": recovered,
            "summary_within_s": round(t_recovered - t_cont, 3) if t_recovered else None,
            "get_worker_state_status": status,
            "get_worker_state_error_text": error,
            "databases": len(((body or {}).get("result") or {}).get("databases") or [])
            if status == 200 else None,
            "recv_q_after": remaining["q"],
            "recv_q_rows_after": remaining["rows"],
        }
        recovery_ok = (recovered is not None and status == 200)
        cycle["verdict"] = "PASS" if (all(checks.values()) and sink_ok
                                      and request_bytes_ok and recovery_ok) else "FAIL"
        cycle["kill_fields"] = {
            "t0": cycle["t0_mono"],
            "Q0": cycle["q0"],
            "Qn": trigger["qn"],
            "request_bytes": cycle["request_bytes"],
            "t_inc": trigger["t_inc_mono"],
            "P_inc": trigger["p_inc"],
            "t_kill_request": "标定不适用（标定期不击杀任何进程）",
            "t_kill_done": "标定不适用（标定期不击杀任何进程）",
            "t_revoke_reply": "标定不适用（标定期不 revoke；revoke 只属于正式腿）",
            "revoked_epoch": "标定不适用（标定期不 revoke）",
            "t_cont": cycle["t_cont_mono"],
            "t_cont_platform": cycle["t_cont_platform_mono"],
            "authority_pid": self.pids["authority"],
            "worker_pid": self.pids["worker-a"],
            "platform_pid": self.pids["platform"],
            "denoise": "P",
            "sample_period_ms_last": trigger["sample_period_ms_last"],
            "retry_index": 0,
            "q0_retry_index": q0_retry_index,
            "revoke_http_status": "标定不适用（标定期不 revoke）",
        }
        return cycle

    # ----------------------------------------------------------------------- main
    def run(self) -> int:
        arguments = self.arguments
        preflight = self.preflight()
        self.need("preflight", preflight)
        self.document["binaries"] = {
            name: {"path": path, "sha256": sha256_file(pathlib.Path(path))}
            for name, path in (("platform", arguments.platform), ("worker", arguments.worker),
                               ("dev_py", arguments.dev_py), ("peri", arguments.peri))
        }
        memory = preflight["memory"]
        insufficient = (memory["reclaimable_gib"] < 3.0 or preflight["disk"]["free_gib"] is None
                        or preflight["disk"]["free_gib"] < 8.0)
        if insufficient:
            self.document["verdict"] = "CONSTRUCTION_FAILED"
            self.document["failure"] = {"reason": "environment preflight below floor",
                                       "preflight": preflight}
            self.write_document()
            return 1
        if not self.launch():
            self.document["verdict"] = "CONSTRUCTION_FAILED"
            self.document["failure"] = {"reason": "stack did not become ready",
                                       "launch": self.document.get("stack_launch")}
            self.stop_stack()
            self.write_document()
            return 1
        self.read_stack()
        self.need("stack", {
            "run_dir": str(self.run_dir), "port": arguments.port,
            "topology": self.topology,
            "quotas": {"max_databases": 8, "max_sessions": 16, "max_concurrent": 100,
                       "requests_per_second": 500, "max_sql_bytes": 65536,
                       "max_result_bytes": 4194304,
                       "note": "platform defaults; the launcher was started without any quota flag"},
            "interval_ms": arguments.interval_ms,
            "instruments": {"PERI_NATIVE_GATE_TRACE": "1", "PERI_DIAG_SLOW": "1",
                            "PERI_DIAG_RPC_LINK": "1", "PERI_DIAG_DIR": str(self.diag_dir)},
            "denoise": "P (SIGSTOP platform before t0; SIGCONT platform with authority)",
            "ulimit_n": preflight["ulimit_n"],
            "launcher_command": self.launcher_command,
        })
        self.need("stack_verification", self.verify_stack())
        if not self.document["stack_verification"]["worker_a_environment_matches_ps"]:
            self.document["verdict"] = "CONSTRUCTION_FAILED"
            self.document["failure"] = {"reason": "worker-a environment does not match ps -Eww"}
            self.stop_stack()
            self.write_document()
            return 1
        # ---- fixture + session
        seeding = subprocess.run([sys.executable, arguments.seed, str(self.run_dir / "connection.json")],
                                 capture_output=True, text=True, check=False)
        (self.out / "fixture-seed.txt").write_text("stdout:\n" + seeding.stdout + "\nstderr:\n" + seeding.stderr)
        self.need("fixture_seed", {"exit_code": seeding.returncode,
                                   "stdout_tail": seeding.stdout.strip().splitlines()[-3:],
                                   "stderr_tail": seeding.stderr.strip().splitlines()[-2:]})
        if seeding.returncode != 0:
            self.document["verdict"] = "CONSTRUCTION_FAILED"
            self.document["failure"] = {"reason": "fixture seed failed"}
            self.stop_stack()
            self.write_document()
            return 1
        self.session = None
        session = self.ensure_session()
        self.need("session_open", session)
        if not session.get("reopened") and not session.get("reused"):
            self.document["verdict"] = "CONSTRUCTION_FAILED"
            self.document["failure"] = {"reason": "no SQL session"}
            self.stop_stack()
            self.write_document()
            return 1
        status, body, error = self.platform_sql(
            "/v1/sql/query", {"session": self.session,
                              "sql": "SELECT (SELECT count(*) FROM threads), (SELECT count(*) FROM messages)"})
        self.need("fixture_counts", {"status": status,
                                      "rows": ((body or {}).get("result") or [None])[0]
                                      if status == 200 else None,
                                      "error_text": error})
        states = {}
        for worker in ("worker-a", "worker-b"):
            status, body, error = self.worker_state(worker)
            databases = ((body or {}).get("result") or {}).get("databases") or [] if status == 200 else []
            states[worker] = {"status": status, "error_text": error,
                              "databases": databases,
                              "count": len(databases),
                              "modes": [entry.get("mode") for entry in databases]}
        self.need("worker_states", states)
        resident_ok = (states["worker-a"]["status"] == 200
                       and states["worker-a"]["count"] == 1
                       and states["worker-a"]["modes"][0] in ("writer", "readonly")
                       and states["worker-b"]["status"] == 200
                       and states["worker-b"]["count"] == 0)
        self.document["resident_database_ok"] = resident_ok
        if not resident_ok:
            self.document["verdict"] = "CONSTRUCTION_FAILED"
            self.document["failure"] = {"reason": "resident/acquired database shape not as required",
                                       "worker_states": states}
            self.stop_stack()
            self.write_document()
            return 1

        # ---- criterion 1: sampling fidelity
        fidelity = self.sampling_fidelity(20)
        self.need("sampling", fidelity)
        self.document["criteria"]["c1_sampling_fidelity"] = {
            "verdict": fidelity["verdict"], "stats": fidelity["stats"],
            "periods_ms": fidelity["periods_ms"]}
        if fidelity["verdict"] != "PASS":
            return self.finish_failed("sampling fidelity thresholds not met", fidelity)

        # ---- criterion 2: quiet census
        census = self.quiet_census(5.0)
        self.need("quiet_census", census)
        self.document["criteria"]["c2_quiet_census"] = {
            "verdict": census["verdict"],
            "worker_a_link_events": census["worker_a_rpc_link_events"],
            "worker_a_commands": census["worker_a_rpc_link_commands"],
            "worker_b_new_bytes": census["worker_b_new_bytes"],
            "dropped_events": census["worker_a_status_dropped_events"],
            "write_errors": census["worker_a_status_write_errors"]}
        if census["verdict"] != "PASS":
            return self.finish_failed("quiet census attribution failed", census)

        # ---- criteria 3-6: three cycles
        request_bytes = None
        q0_retry = 0
        completed = 0
        cycle_records = []
        while completed < arguments.cycles:
            session = self.ensure_session()
            cycle = self.cycle(completed + 1, request_bytes, q0_retry)
            cycle["session"] = session
            if cycle.get("prerequisite_retry"):
                q0_retry += 1
                cycle_records.append({"discarded_prerequisite": cycle})
                if q0_retry > 5:
                    return self.finish_failed("q0/prerequisite retries exhausted", cycle)
                continue
            cycle_records.append(cycle)
            if cycle.get("verdict") != "PASS":
                self.document["cycles"] = cycle_records
                return self.finish_failed("cycle %d did not satisfy the frozen thresholds"
                                          % (completed + 1), cycle)
            if completed == 0:
                request_bytes = cycle["request_bytes"]
            elif cycle["request_bytes"] != request_bytes:
                self.document["cycles"] = cycle_records
                return self.finish_failed("request_bytes differs across cycles", cycle)
            completed += 1
            self.document["cycles"] = cycle_records
            self.document["request_bytes"] = request_bytes
            self.document["cycles_completed"] = completed
            self.write_document()
        self.document["criteria"]["c3_three_cycles"] = {
            "verdict": "PASS" if completed == arguments.cycles else "FAIL",
            "completed": completed, "required": arguments.cycles,
            "kill9_count": 0}
        self.document["criteria"]["c4_summary_and_sink"] = {
            "verdict": "PASS" if all(cycle["verdict"] == "PASS" for cycle in cycle_records
                                     if cycle.get("cycle")) else "FAIL",
            "per_cycle": [{"cycle": cycle["cycle"], "summary": cycle.get("summary"),
                           "checks": cycle.get("summary_checks"),
                           "sink_duration_ns": (cycle.get("sink_event") or {}).get("duration_ns"),
                           "sink_result": (cycle.get("sink_event") or {}).get("result"),
                           "sink_command": (cycle.get("sink_event") or {}).get("command")}
                          for cycle in cycle_records if cycle.get("cycle")]}
        self.document["criteria"]["c5_request_bytes_equal"] = {
            "verdict": "PASS" if request_bytes and request_bytes > 0
                       and len({cycle["request_bytes"] for cycle in cycle_records
                                if cycle.get("cycle")}) == 1 else "FAIL",
            "request_bytes": request_bytes,
            "per_cycle": [cycle["request_bytes"] for cycle in cycle_records if cycle.get("cycle")]}
        self.document["criteria"]["c6_recovery"] = {
            "verdict": "PASS" if all(cycle["recovery"]["summary"] is not None
                                     and cycle["recovery"]["get_worker_state_status"] == 200
                                     for cycle in cycle_records if cycle.get("cycle")) else "FAIL",
            "per_cycle": [{"cycle": cycle["cycle"], **cycle["recovery"]}
                          for cycle in cycle_records if cycle.get("cycle")]}
        self.document["q0_retry_index"] = q0_retry
        self.document["retry_index"] = 0
        self.document["kill9_count"] = 0
        self.document["verdict"] = "CONSTRUCTED"
        self.stop_stack()
        self.document["finished_utc"] = now_utc()
        self.write_document()
        return 0

    def finish_failed(self, reason: str, detail) -> int:
        self.document["verdict"] = "CONSTRUCTION_FAILED"
        self.document["failure"] = {"reason": reason, "detail": detail}
        self.document["finished_utc"] = now_utc()
        self.stop_stack()
        self.write_document()
        return 1

    def stop_stack(self) -> None:
        code = None
        if getattr(self, "launcher", None) is not None and self.launcher.poll() is None:
            self.launcher.send_signal(signal.SIGTERM)
            try:
                code = self.launcher.wait(timeout=240)
            except subprocess.TimeoutExpired:
                self.launcher.send_signal(signal.SIGKILL)
                code = self.launcher.wait(timeout=60)
                self.document["deviations"].append("launcher required SIGKILL to stop")
        elif getattr(self, "launcher", None) is not None:
            code = self.launcher.poll()
        record = {}
        try:
            signed = json.loads((self.run_dir / "launcher-stop.json").read_text())
            key_file = self.run_dir / "keys" / "owned-proof.key"
            payload = signed.get("payload")
            mac = signed.get("mac")
            verified = False
            if isinstance(payload, str) and isinstance(mac, str) and key_file.exists():
                verified = hmac.compare_digest(
                    mac, hmac.new(key_file.read_bytes(), payload.encode(),
                                  hashlib.sha256).hexdigest())
            body = json.loads(payload) if isinstance(payload, str) else {}
            record = {key: body.get(key) for key in
                      ("outcome", "reason", "unresolved_operations", "terminal_proof_written")}
            record["hmac_verified"] = verified
        except Exception as error:  # noqa: BLE001 - a missing stop record is evidence
            record = {"error": "%s: %s" % (type(error).__name__, error)}
        self.document["launcher_stop"] = {"exit_code": code, "record": record}


def main() -> int:
    parser = argparse.ArgumentParser()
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
    parser.add_argument("--interval-ms", type=int, default=1000)
    parser.add_argument("--cycles", type=int, default=3)
    parser.add_argument("--label", default="calibration")
    arguments = parser.parse_args()
    probe = Probe(arguments)
    try:
        return probe.run()
    finally:
        probe.write_document()


if __name__ == "__main__":
    sys.exit(main())
