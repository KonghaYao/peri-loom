#!/usr/bin/env python3
"""G0-7: illegal PERI_LEASE_REVALIDATE_INTERVAL_MS must fail before serving.

Each case starts the candidate worker binary on its own loopback address with a private
cache directory. Nothing else is started (no authority, no platform): the frozen text only
asks for the worker process ("不建完整栈").
"""
from __future__ import annotations

import json
import pathlib
import signal
import subprocess
import sys
import time

sys.path.insert(0, '/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/gate0/scripts')
import g0lib as L  # noqa: E402

WORK = pathlib.Path("/private/tmp/r84-stageA-exec/g0/g7")
WORK.mkdir(parents=True, exist_ok=True)

BASE_ENV = {
    "PATH": "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin",
    "HOME": "/Users/kk",
    "TMPDIR": "/private/tmp",
    "LANG": "en_US.UTF-8",
    "TZ": "UTC",
    "PERI_WORKER_AUTHORITY_TOKEN": "a" * 32,
    "PERI_WORKER_CONTROL_TOKEN": "b" * 32,
    "PERI_WORKER_SQL_TOKEN": "c" * 32,
    "PERI_WORKER_KEY_TOKEN": "d" * 32,
    "PERI_KMS_ENDPOINT": "http://127.0.0.1:1",
}

CASES = [
    {"name": "low-49", "value": "49", "expect": "fail_range"},
    {"name": "high-30001", "value": "30001", "expect": "fail_range"},
    {"name": "zero", "value": "0", "expect": "start"},
    {"name": "min-50", "value": "50", "expect": "start"},
    {"name": "max-30000", "value": "30000", "expect": "start"},
    {"name": "alpha", "value": "abc", "expect": "fail_integer"},
    {"name": "negative", "value": "-1", "expect": "fail_integer"},
    {"name": "empty", "value": "", "expect": "fail_integer"},
]

RANGE_TEXT = "PERI_LEASE_REVALIDATE_INTERVAL_MS must be 0 (disabled) or within [50, 30000]"
INT_TEXT = "must be an integer number of milliseconds"

worker = L.BIN / "peri-loom-cand"
results = []
for index, case in enumerate(CASES):
    # r84 Gate 0 port block is 25084-25099 (16 ports); the 8 injections take the
    # ports left over once the stack-based gates have their slots.
    PORTS = (25086, 25089, 25091, 25094, 25095, 25096, 25097, 25098)
    port = PORTS[index]
    cache = WORK / ("cache-%s" % case["name"])
    cache.mkdir(parents=True, exist_ok=True)
    address = "127.0.0.1:%d" % port
    env = dict(BASE_ENV)
    env["PERI_LEASE_REVALIDATE_INTERVAL_MS"] = case["value"]
    command = [str(worker), "owned-worker", "http://127.0.0.1:1", str(cache), "worker-a",
               address]
    started = time.monotonic()
    process = subprocess.Popen(command, env=env, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                               start_new_session=True)
    record = {"case": case["name"], "value": case["value"], "expect": case["expect"],
              "command": command[0:2] + ["<authority>", str(cache), "worker-a", address],
              "port": port,
              "env": {k: v for k, v in env.items()
                      if k in ("PERI_LEASE_REVALIDATE_INTERVAL_MS",)},
              "sha256": L.sha256_file(worker)}
    if case["expect"] == "start":
        listening = L.wait_port(address, 20.0)
        time.sleep(2.5)
        alive = process.poll() is None
        process.send_signal(signal.SIGTERM)
        try:
            code = process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            process.send_signal(signal.SIGKILL)
            code = process.wait(timeout=20)
        out = process.stdout.read().decode("utf-8", "replace") if process.stdout else ""
        err = process.stderr.read().decode("utf-8", "replace") if process.stderr else ""
        trace_lines = [line for line in (out + err).splitlines()
                       if "NATIVE_LEASE_REVALIDATE" in line]
        record.update({"exit_code": code, "alive_before_stop": alive,
                       "listening": listening, "trace_lines": len(trace_lines),
                       "trace_sample": trace_lines[:2], "stdout_tail": out[-500:],
                       "stderr_tail": err[-800:]})
        record["pass"] = bool(listening.get("listening")) and alive and not trace_lines
        record["started_seconds"] = listening.get("seconds")
    else:
        try:
            code = process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            process.send_signal(signal.SIGKILL)
            code = process.wait(timeout=20)
        out = process.stdout.read().decode("utf-8", "replace") if process.stdout else ""
        err = process.stderr.read().decode("utf-8", "replace") if process.stderr else ""
        text = out + err
        wanted = RANGE_TEXT if case["expect"] == "fail_range" else INT_TEXT
        record.update({"exit_code": code, "stderr_text": text.strip()[-800:],
                       "elapsed_ms": round((time.monotonic() - started) * 1000, 1),
                       "contains_wanted": wanted in text, "wanted": wanted})
        record["pass"] = code != 0 and wanted in text
    results.append(record)
    print(json.dumps({k: record[k] for k in ("case", "pass", "exit_code")}, ensure_ascii=False))

summary = {"id": "G0-7", "started_utc": L.now_utc(), "worker": str(worker),
           "worker_sha256": L.sha256_file(worker),
           "cases": results,
           "all_pass": all(item["pass"] for item in results)}
L.write_json(L.RAW / "g0-7-injection.json", summary)
print("ALL_PASS=%s" % summary["all_pass"])
