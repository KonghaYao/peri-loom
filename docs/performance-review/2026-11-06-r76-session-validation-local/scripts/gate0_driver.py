#!/usr/bin/env python3
"""R75 Gate 0: count authority RPC commands emitted by the worker diag sink.

Sends exactly N `[execute(SELECT 1), close]` json-pipeline requests, segmented
between two diag-file line-count snapshots, and reports the authority commands
observed in the appended events. The connection file is read for the endpoint
and key and is never printed.

Usage: gate0_driver.py <connection.json> <container> <requests> <out-dir>
"""
from __future__ import annotations

import collections
import json
import pathlib
import subprocess
import sys
import time

REPO = pathlib.Path("/Users/kk/code/peri-loom")
sys.path.insert(0, str(REPO / "scripts" / "perf-reliability"))

from issue28.hrana import HranaClient, Target  # noqa: E402

WAIT = REPO / "docs/performance-review/2026-11-06-r76-session-validation-local/scripts/wait_settled.py"
DIAG = "/data/peri/diag"


def line_counts(container: str) -> dict:
    script = ('for f in %s/*.jsonl; do [ -e "$f" ] && echo "$f $(wc -l < "$f")"; done' % DIAG)
    result = subprocess.run(["docker", "exec", container, "sh", "-c", script],
                            capture_output=True, text=True, check=True)
    counts = {}
    for line in result.stdout.splitlines():
        parts = line.rsplit(" ", 1)
        if len(parts) == 2 and parts[1].isdigit():
            counts[parts[0]] = int(parts[1])
    return counts


def worker_env(container: str) -> list[str]:
    script = r'''
    for cmd in /proc/[0-9]*/cmdline; do
      first=$(tr "\0" "\n" < "$cmd" 2>/dev/null | head -1)
      case "$first" in
        */peri-loom-v1-base|*/peri-loom-v1-side)
          pid=${cmd#/proc/}; pid=${pid%/cmdline}
          echo "pid=$pid exe=$first $(tr "\0" "\n" < /proc/$pid/environ 2>/dev/null | grep -E "^(PERI_SESSION_VALIDATION_LOCAL|PERI_DIAG_SLOW|PERI_DIAG_RPC_LINK)=" | tr "\n" " ")"
          ;;
      esac
    done
    '''
    result = subprocess.run(["docker", "exec", container, "sh", "-c", script],
                            capture_output=True, text=True)
    return [line for line in result.stdout.splitlines() if line.strip()]


def settle(connection: pathlib.Path, directory: pathlib.Path, label: str) -> int:
    return subprocess.run([sys.executable, str(WAIT), str(connection),
                           str(directory / ("metrics-%s.json" % label)),
                           str(directory / ("settle-%s.json" % label)),
                           "--timeout", "30"],
                          capture_output=True, text=True).returncode


def pipeline(client: HranaClient) -> int:
    response = client.pipeline_json([
        {"type": "execute", "sql": "SELECT 1", "want_rows": True},
        {"type": "close"},
    ])
    return response.status


def main() -> int:
    connection = pathlib.Path(sys.argv[1])
    container = sys.argv[2]
    requests = int(sys.argv[3])
    out = pathlib.Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)

    target = Target.from_file(str(connection))
    client = HranaClient(target)
    env = worker_env(container)

    warmup_status = pipeline(client)
    settle(connection, out, "warmup")
    time.sleep(1.0)
    before = line_counts(container)

    statuses = collections.Counter()
    started = time.monotonic()
    for _ in range(requests):
        statuses[pipeline(client)] += 1
    elapsed_ms = (time.monotonic() - started) * 1000.0

    settle(connection, out, "after")
    time.sleep(1.5)
    after = line_counts(container)

    subprocess.run(["docker", "cp", "%s:%s" % (container, DIAG), str(out / "diag")],
                   check=True)
    commands = collections.Counter()
    per_file = {}
    for path in sorted((out / "diag").glob("*.jsonl")):
        key = "/data/peri/diag/" + path.name
        skip = before.get(key, 0)
        observed = collections.Counter()
        lines = path.read_text(errors="replace").splitlines()
        for line in lines[skip:]:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("event") == "authority_rpc_link" and event.get("phase") == "complete":
                observed[event.get("command", "?")] += 1
        per_file[path.name] = {
            "appended": max(0, after.get(key, len(lines)) - skip),
            "commands": dict(observed),
        }
        commands.update(observed)

    document = {
        "requests": requests,
        "status_counts": dict(statuses),
        "elapsed_ms": round(elapsed_ms, 3),
        "warmup_status": warmup_status,
        "worker_env": env,
        "diag_before": before,
        "diag_after": after,
        "commands": dict(commands),
        "per_file": per_file,
    }
    (out / "gate0.json").write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    print(json.dumps(document, indent=2, sort_keys=True))
    return 0 if statuses.get(200) == requests else 1


if __name__ == "__main__":
    sys.exit(main())
