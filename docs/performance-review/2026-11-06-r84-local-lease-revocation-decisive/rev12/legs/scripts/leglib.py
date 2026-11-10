"""Shared plumbing for the r84 performance legs (execution role).

Only pre-existing interfaces are used: the launcher (`dev.py`), the platform HTTP API,
the worker `/control` surface, `lsof`, `ps`, and the durable audit directory on disk.
No metric code, no delay injection, no probe binary, no repository modification.

`dev.py --no-build` builds neither the platform nor the worker; both binaries are the
frozen artefacts under /private/tmp/r84-stageA-exec/bin and are re-hashed at the start
and the end of every leg.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

# revision 10 is a self-contained epoch: the evidence dir is resolved from this file
# (legs/scripts/leglib.py -> rev10/), never hard-coded to another revision's directory.
# parents[0]=scripts, parents[1]=legs, parents[2]=rev10
D = pathlib.Path(__file__).resolve().parents[2]
LEGS = D / "legs"
BIN = pathlib.Path("/private/tmp/r84-stageA-exec/bin")
DEV_PY = pathlib.Path("/private/tmp/r84-stageA-exec/src/cand/prototypes/v1/platform/dev.py")
WT = pathlib.Path("/private/tmp/r84-construction/wt")
SEED_FIXTURE = WT / ("docs/performance-review/2026-11-04-r56-cursor-page-pipeline/"
                     "fixture/seed_fixture.py")
RUNS = pathlib.Path("/private/tmp/r84-stageA-exec/runs")
WORK = pathlib.Path("/private/tmp/r84-stageA-exec/perf")

PLATFORM = BIN / "peri-platform-cand"
WORKER_CAND = BIN / "peri-loom-cand"
WORKER_BASE = BIN / "peri-loom-base"
PERI_CLI = BIN / "peri"

SHA_PLATFORM = "a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560"
SHA_WORKER_CAND = "b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61"
SHA_WORKER_BASE = "1330e3990042eb5d311fc481e841ba42f78c7777758af76bc8a9883edf467987"
SHA_FIXTURE = "092c2ad78024084cc9364de6b7710276e2fd04a03a552cc61dd1699f86626210"
BASE_COMMIT = "e7242ea028353f050526ce2e5d142de13c010cb9"
CAND_COMMIT = "e5607b143ec2101628c7972a680a6362c9869965"
PRE_BASE_COMMIT = "5f811433"

SECRET_ENV = ("PERI_WORKER_AUTHORITY_TOKEN", "PERI_WORKER_CONTROL_TOKEN",
              "PERI_WORKER_SQL_TOKEN", "PERI_WORKER_KEY_TOKEN",
              "PERI_BOOTSTRAP_KEY", "PERI_KMS_ENDPOINT")


FREEZE_TXT = D / "freeze.txt"


def frozen_field(name: str):
    """Read one `name=value` line from the 「判据冻结」 section of freeze.txt."""
    if not FREEZE_TXT.exists():
        return None
    for line in FREEZE_TXT.read_text(errors="replace").splitlines():
        stripped = line.strip()
        if stripped.startswith(name) and "=" in stripped:
            key, _, value = stripped.partition("=")
            if key.strip() == name:
                return value.strip().split()[0] if value.strip() else None
    return None


def frozen_identity() -> dict:
    """The five rule_3a stamps plus the freeze tree, read from the frozen files."""
    freeze_commit = frozen_field("freeze_commit")
    tree = None
    if freeze_commit and re.fullmatch(r"[0-9a-f]{40}", freeze_commit):
        out = subprocess.run(["git", "-C", str(WT), "rev-parse", freeze_commit + "^{tree}"],
                             capture_output=True, text=True, check=False).stdout.strip()
        tree = out or None
    protocol = D / "protocol.md"
    criteria = D / "criteria.json"
    return {
        "criteria_sha256": sha256_file(criteria) if criteria.exists() else None,
        "criteria_commit": freeze_commit,
        "freeze_tree": tree,
        "protocol_sha256": sha256_file(protocol) if protocol.exists() else None,
        "freeze_tag_object": frozen_field("freeze_tag_object") or "absent",
    }


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha256_file(path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def frozen_dev_py_sha() -> str:
    """sha256 of the launcher exactly as committed at the candidate commit."""
    payload = subprocess.run(["git", "-C", str(WT), "show",
                              "%s:prototypes/v1/platform/dev.py" % CAND_COMMIT],
                             capture_output=True, check=False).stdout
    if not payload:
        raise SystemExit("cannot read dev.py from %s" % CAND_COMMIT)
    return hashlib.sha256(payload).hexdigest()


SHA_DEV_PY = frozen_dev_py_sha()


def redact(value):
    if isinstance(value, dict):
        return {k: ("<REDACTED>" if k.upper() in SECRET_ENV else redact(v))
                for k, v in value.items()}
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def write_json(path, payload):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(redact(payload), ensure_ascii=False, indent=2) + "\n")


def read_json(path):
    return json.loads(pathlib.Path(path).read_text())


def http_json(method: str, url: str, token: str | None, body=None, timeout: float = 60.0):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json"}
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


# --------------------------------------------------------------------------- host facts


def uname_srm() -> str:
    return subprocess.run(["uname", "-srm"], capture_output=True, text=True,
                          check=False).stdout.strip()


def load_average() -> list[float]:
    try:
        return [round(value, 2) for value in os.getloadavg()]
    except OSError:
        return []


def disk_free_gb(path: str = "/private/tmp") -> float:
    stat = os.statvfs(path)
    return round(stat.f_bavail * stat.f_frsize / (1 << 30), 2)


def memory_facts() -> dict:
    out = subprocess.run(["vm_stat"], capture_output=True, text=True, check=False).stdout
    page_size = 16384
    match = re.search(r"page size of (\d+) bytes", out)
    if match:
        page_size = int(match.group(1))
    values = {}
    for line in out.splitlines():
        key, _, rest = line.partition(":")
        raw = rest.strip().rstrip(".")
        if raw.isdigit():
            values[key.strip()] = int(raw)
    free = values.get("Pages free", 0) * page_size
    inactive = values.get("Pages inactive", 0) * page_size
    speculative = values.get("Pages speculative", 0) * page_size
    return {
        "page_size": page_size,
        "pages_free": values.get("Pages free", 0),
        "pages_inactive": values.get("Pages inactive", 0),
        "pages_speculative": values.get("Pages speculative", 0),
        "pages_wired": values.get("Pages wired down", 0),
        "free_gib_strict": round(free / (1 << 30), 2),
        "reclaimable_gib_with_inactive": round((free + inactive + speculative) / (1 << 30), 2),
    }


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(WT)] + list(args), capture_output=True,
                          text=True, check=False).stdout.strip()


def port_listening(port: int) -> bool:
    result = subprocess.run(["lsof", "-nP", "-iTCP:%d" % port, "-sTCP:LISTEN"],
                            capture_output=True, text=True, check=False)
    return bool(result.stdout.strip())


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


# --------------------------------------------------------------------------- stack


class Stack:
    def __init__(self, label: str, run_dir: pathlib.Path, port: int,
                 env_extra: dict, worker: pathlib.Path = WORKER_CAND,
                 platform: pathlib.Path = PLATFORM):
        self.label = label
        self.run_dir = pathlib.Path(run_dir)
        self.port = int(port)
        self.worker = pathlib.Path(worker)
        self.platform = pathlib.Path(platform)
        self.env_extra = dict(env_extra)
        self.log = WORK / "logs" / ("%s-launcher.log" % label)
        self.log.parent.mkdir(parents=True, exist_ok=True)
        self.process = None
        self.document = {
            "label": label, "run_dir": str(self.run_dir), "port": self.port,
            "worker": str(self.worker), "worker_sha256": sha256_file(self.worker),
            "platform": str(self.platform), "platform_sha256": sha256_file(self.platform),
            "dev_py": str(DEV_PY), "dev_py_sha256": sha256_file(DEV_PY),
            "env_extra": redact(self.env_extra), "started_utc": now_utc(),
        }

    def environment(self) -> dict:
        env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"],
               "TMPDIR": os.environ.get("TMPDIR", "/private/tmp"),
               "LANG": os.environ.get("LANG", "en_US.UTF-8"), "TZ": "UTC",
               "PERI_RUST_BINARY": str(self.worker),
               "PERI_PLATFORM_BINARY": str(self.platform),
               # The issue28 harness speaks the experimental Hrana surface (/db/...).
               # This is a protocol switch, not a diagnostic: it is identical in every arm.
               "PERI_HRANA_EXPERIMENTAL": "1"}
        env.update(self.env_extra)
        return env

    def launch(self, timeout: float = 240.0) -> bool:
        self.run_dir.parent.mkdir(parents=True, exist_ok=True)
        command = [sys.executable, str(DEV_PY), "--run-dir", str(self.run_dir),
                   "--no-build", "--listen", "127.0.0.1:%d" % self.port]
        with open(self.log, "wb") as log:
            self.process = subprocess.Popen(command, env=self.environment(), stdout=log,
                                            stderr=log, stdin=subprocess.DEVNULL,
                                            start_new_session=True)
        started = time.time()
        ready = {"ready": False, "timeout": timeout}
        while time.time() - started < timeout:
            if self.process.poll() is not None:
                text = self.log.read_text(errors="replace") if self.log.exists() else ""
                ready = {"ready": False, "exit_code": self.process.poll(),
                         "log_tail": text[-4000:]}
                break
            text = self.log.read_text(errors="replace") if self.log.exists() else ""
            if '{"ready": true' in text:
                ready = {"ready": True, "seconds": round(time.time() - started, 2)}
                break
            time.sleep(0.2)
        self.document["launch"] = {"command": command, "launcher_pid": self.process.pid,
                                   "log": str(self.log), "ready": ready}
        if not ready.get("ready"):
            return False
        self.read_stack()
        return True

    def read_stack(self):
        connection = read_json(self.run_dir / "connection.json")
        self.platform_config = read_json(self.run_dir / "platform.json")
        self.topology = read_json(self.run_dir / "topology.json")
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
        self.document["stack"] = {
            "gateway": self.endpoint,
            "workers": {name: entry["address"] for name, entry in self.worker_control.items()},
            "pids": self.pids,
        }

    def worker_environ(self) -> dict:
        return {name: ps_environ(pid) for name, pid in self.pids.items()
                if name.startswith("worker")}

    def metrics(self) -> dict:
        status, body, error = http_json("GET", self.endpoint + "/v1/metrics",
                                        self.global_key, None, 30.0)
        return {"status": status, "error": error, "result": (body or {}).get("result") or {}}

    def worker_metrics(self, worker_id: str = "worker-a") -> dict:
        entry = self.worker_control[worker_id]
        body = {"version": 1, "request_id": uuid.uuid4().hex,
                "command": {"command": "get_metrics"}}
        status, reply, error = http_json("POST", entry["address"] + "/control",
                                         entry["token"], body, 20.0)
        return {"status": status, "error": error, "result": reply}

    def seed(self, timeout: float = 600.0) -> dict:
        result = subprocess.run([sys.executable, str(SEED_FIXTURE),
                                 str(self.run_dir / "connection.json")],
                                capture_output=True, text=True, timeout=timeout)
        return {"exit_code": result.returncode,
                "stdout_tail": result.stdout.strip().splitlines()[-3:],
                "stderr_tail": result.stderr.strip().splitlines()[-2:]}

    def stop(self, timeout: float = 240.0) -> dict:
        if self.process is None:
            return {"stopped": False, "reason": "not started"}
        if self.process.poll() is not None:
            return {"stopped": True, "exit_code": self.process.poll(), "signal": None}
        started = time.time()
        self.process.send_signal(signal.SIGTERM)
        try:
            code = self.process.wait(timeout=timeout)
            return {"stopped": True, "exit_code": code, "signal": "SIGTERM",
                    "seconds": round(time.time() - started, 2)}
        except subprocess.TimeoutExpired:
            self.process.send_signal(signal.SIGKILL)
            code = self.process.wait(timeout=60)
            return {"stopped": True, "exit_code": code, "signal": "SIGKILL",
                    "deviation": "launcher required SIGKILL to stop",
                    "seconds": round(time.time() - started, 2)}

    def launcher_stop_record(self) -> dict:
        path = self.run_dir / "launcher-stop.json"
        record = {}
        try:
            signed = read_json(path)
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


GATE0_SUMMARY_KEYS = ("blocks", "warmup_blocks", "block_gap_seconds",
                      "initial_refill_seconds", "calibration", "concurrency")


def write_gate0_frame(run_dir, scenario, synthetic, blocks, port=None, run_meta=None,
                      pacing=None):
    """The **only** writer of a Gate 0 frame (summary.json / raw.jsonl / run.json).

    Two callers: the dry-run generator (``make_campaign_rev12.py``, ``synthetic=True``) and the
    real collectors (``gate0_x1.py`` / ``gate0_b1.py``, ``synthetic=False``).  They share this
    function on purpose -- a frame written twice by two different code paths is exactly how the
    rev11 dry run ended up unable to see that Gate 0 was missing.

    ``blocks`` entries carry ``requests`` / ``wall_ms`` / ``warmup`` (the numerical reader
    ``check.py:_gate0_run`` needs those three); ``summary.json`` also carries the five scenario
    fields and ``calibration.{requests,failures}`` / ``concurrency``.
    """
    import json
    import pathlib

    run_dir = pathlib.Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    block_records = []
    for index, block in enumerate(blocks):
        block_records.append({"block": index,
                              "requests": int(block.get("requests") or 0),
                              "wall_ms": float(block.get("wall_ms") or 0.0),
                              "warmup": bool(block.get("warmup")),
                              "failures": int(block.get("failures") or 0)})
    summary = {
        "scenario": scenario,
        "synthetic": bool(synthetic),
        "blocks": block_records,
        "warmup_blocks": int((run_meta or {}).get("warmup_blocks") or 0),
        "block_gap_seconds": float((run_meta or {}).get("block_gap_seconds") or 0.0),
        "initial_refill_seconds": float((run_meta or {}).get("initial_refill_seconds") or 0.0),
        "calibration": (run_meta or {}).get("calibration") or {"requests": 0, "failures": 0},
        "concurrency": int((run_meta or {}).get("concurrency") or 0),
    }
    write_json(run_dir / "summary.json", summary)
    raw_path = run_dir / "raw.jsonl"
    with raw_path.open("w", encoding="utf-8") as handle:
        for record in (run_meta or {}).get("raw") or []:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
    if not raw_path.is_file():                                    # always create the file
        raw_path.write_text("")
    run_document = {
        "scenario": scenario,
        "synthetic": bool(synthetic),
        "port": port,
        "start_utc": (run_meta or {}).get("start_utc"),
        "end_utc": (run_meta or {}).get("end_utc"),
        "launcher_stop": (run_meta or {}).get("launcher_stop"),
        "audit_chain": (run_meta or {}).get("audit_chain"),
        "platform_sha256": sha256_file(PLATFORM),
        "worker_sha256": sha256_file(WORKER_CAND),
        "quota": (run_meta or {}).get("quota"),
        "volume": (run_meta or {}).get("volume"),
    }
    if pacing is not None:
        run_document["pacing"] = pacing
    write_json(run_dir / "run.json", run_document)
    return {"dir": str(run_dir), "summary": summary, "run": run_document}


def gate0_manifest(run_dirs, scenario, synthetic):
    """``gate0/<scenario>/manifest.json``: per-file sha256 / lines / bytes for every run."""
    import pathlib

    runs = []
    for run_dir in run_dirs:
        path = pathlib.Path(run_dir)
        files = {}
        for name in ("summary.json", "raw.jsonl", "run.json"):
            candidate = path / name
            if candidate.is_file():
                files[name] = sha256_identity(candidate)
        runs.append({"run": path.name, "files": files})
    return {"scenario": scenario, "synthetic": bool(synthetic), "runs": runs}


def sha256_identity(path):
    """``{sha256, lines, bytes}`` -- the MANIFEST column shape (recomputable by any reader)."""
    payload = pathlib.Path(path).read_bytes()
    return {"sha256": hashlib.sha256(payload).hexdigest(),
            "lines": len(payload.decode("utf-8", "replace").splitlines()),
            "bytes": len(payload)}


def audit_chain(run_dir: pathlib.Path) -> dict:
    """Parse the durable audit log into count + chain continuity (no client involved)."""
    directory = pathlib.Path(run_dir) / "audit"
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
            "sequence_gaps": gaps[:20], "sequence_gap_count": len(gaps),
            "previous_mismatches": mismatches[:20],
            "previous_mismatch_count": len(mismatches),
            "tail_hash": tail_hash,
            "head_equals_tail": not gaps and not mismatches and tail_hash is not None,
            "next_expected_sequence": expected}


def arm_environment(arm: str) -> dict:
    """§3 of protocol.md: the only difference between the three arms."""
    if arm == "A":
        return {"PERI_SESSION_VALIDATION_LOCAL": "0",
                "PERI_LEASE_REVALIDATE_INTERVAL_MS": "0"}
    if arm == "C":
        return {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "0"}
    if arm == "F":
        return {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "1000"}
    raise SystemExit("unknown arm %r" % arm)


def check_worker_environ(arm: str, observed: dict) -> dict:
    """§3 arm_environment_rules[2..4] and void_conditions[8]."""
    checked = {}
    ok = True
    for name, environ in observed.items():
        local = environ.get("PERI_SESSION_VALIDATION_LOCAL")
        interval = environ.get("PERI_LEASE_REVALIDATE_INTERVAL_MS")
        if arm == "A":
            good = (local == "0" and interval == "0")
        elif arm == "C":
            good = (local is None and interval == "0")
        else:
            good = (local is None and interval == "1000")
        checked[name] = {"PERI_SESSION_VALIDATION_LOCAL": local,
                         "PERI_LEASE_REVALIDATE_INTERVAL_MS": interval, "matches_arm": good}
        ok = ok and good
    return {"ok": ok and bool(observed), "workers": checked}
