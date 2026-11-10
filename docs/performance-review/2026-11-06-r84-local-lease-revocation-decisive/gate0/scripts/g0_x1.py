#!/usr/bin/env python3
"""Gate 0-X1: C arm, same binary, same fresh-volume shape, two consecutive X1S c8 runs.

Frozen text: criteria.json -> performance.gate0_x1_instrument.

  repeat   abs(ln(tp1/tp2)) <= 0.10 on summary.blocks[warmup=false].{requests,wall_ms}
  stall    both runs' slow_rate <= 0.35, slow_rate = #{duration_ns > 4*p50}/n over the
           run's timed records (same statistic as gates.concurrency_x1.slow_rate_clause)
  idle_gap block_gap_seconds <= 5.0 and initial_refill_seconds <= 5.0 and
           calibration.requests == concurrency and calibration.failures == 0

The two runs are instrument checks, not gate legs: they live under legs/_gate0-x1-run{1,2}
(underscore prefix, skipped by the checker) and are never counted in the 84 legs.

Nothing here changes a threshold; a failure is reported as instrument_limited and the data
is kept as-is (the frozen text allows at most 2 reruns and forbids rerunning to pass).
"""
from __future__ import annotations

import json
import math
import os
import pathlib
import statistics
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import g0lib as L  # noqa: E402

DRIVER = (L.WORK.parents[1] / "r84-construction/wt/docs/performance-review/"
          "2026-11-05-r72-deferred-close-default-ab/sustained_c8_driver.py")
LEGS = L.D / "legs"
PORTS = tuple(int(part) for part in os.environ.get("R84_G0_X1_PORTS", "25099,25084").split(","))
STALL_MAX = 0.35
REPEAT_MAX = 0.10
IDLE_GAP_MAX = 5.0
SLOW_FACTOR = 4.0


def run_once(index: int) -> dict:
    label = "g0-x1-run%d" % index
    run_dir = L.RUNS / label
    diag = L.WORK / ("diag-%s" % label)
    out_dir = LEGS / ("_gate0-x1-run%d" % index)
    diag.mkdir(parents=True, exist_ok=True)
    diag.chmod(0o700)
    # The launcher log is append-only and g0lib decides readiness by scanning it for
    # {"ready": true; a log left over from an earlier attempt would make a dead stack look
    # ready.  Each run starts from an empty log.
    stale_log = L.WORK / "logs" / ("%s-launcher.log" % label)
    stale_log.unlink(missing_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    record = {"id": "gate0-x1-run%d" % index, "label": label, "started_utc": L.now_utc(),
              "run_dir": str(run_dir), "port": PORTS[index - 1], "out_dir": str(out_dir),
              "arm": "C", "arm_env": {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "0",
                                      "PERI_HRANA_EXPERIMENTAL": "1",
                                      "PERI_SESSION_VALIDATION_LOCAL": "<unset>"}}
    # The Hrana HTTP route only exists when the platform runs with
    # PERI_HRANA_EXPERIMENTAL=1 (prototypes/v1/platform/service.go:323); without it every
    # request is a 404 and nothing is measured.  This is a transport switch, not an
    # observer/diagnostic switch.
    stack = L.Stack(label, run_dir, PORTS[index - 1], diag, L.BIN / "peri-loom-cand",
                    {"PERI_LEASE_REVALIDATE_INTERVAL_MS": "0",
                     "PERI_HRANA_EXPERIMENTAL": "1"})
    if not stack.launch():
        record["error"] = "stack did not start"
        record["launch"] = stack.document.get("launch")
        L.write_json(L.RAW / ("g0-x1-run%d.json" % index), record)
        return record
    record["stack"] = stack.document["stack"]
    record["binaries"] = {"worker_sha256": stack.document["worker_sha256"],
                          "platform_sha256": stack.document["platform_sha256"],
                          "dev_py_sha256": stack.document["dev_py_sha256"]}
    record["worker_environ"] = {
        name: L.ps_environ(pid).get("PERI_LEASE_REVALIDATE_INTERVAL_MS")
        for name, pid in stack.pids.items()}
    seed = stack.seed()
    record["seed"] = seed
    if seed["exit_code"] != 0:
        record["error"] = "seed failed"
        record["stop"] = stack.stop()
        L.write_json(L.RAW / ("g0-x1-run%d.json" % index), record)
        return record
    command = [sys.executable, str(DRIVER),
               "--connection-file", str(run_dir / "connection.json"),
               "--out", str(out_dir), "--leg", label,
               "--label", "r84-gate0-x1"]
    started = time.monotonic()
    completed = subprocess.run(command, capture_output=True, text=True, timeout=1800)
    record["driver"] = {"command": command[0:2] + ["<connection>", "--out", str(out_dir),
                                                  "--leg", label],
                        "exit_code": completed.returncode,
                        "seconds": round(time.monotonic() - started, 2),
                        "stdout_tail": completed.stdout.strip().splitlines()[-3:],
                        "stderr_tail": completed.stderr.strip().splitlines()[-3:]}
    (out_dir / "driver.log").write_text(
        "exit=%d\n--- stdout ---\n%s\n--- stderr ---\n%s\n"
        % (completed.returncode, completed.stdout, completed.stderr))
    record["stop"] = stack.stop()
    record["launcher_stop"] = stack.launcher_stop_record()
    record["finished_utc"] = L.now_utc()
    L.write_json(L.RAW / ("g0-x1-run%d.json" % index), record)
    return record


def measure(out_dir: pathlib.Path) -> dict:
    summary = json.loads((out_dir / "summary.json").read_text())
    raw = [json.loads(line) for line in (out_dir / "raw.jsonl").read_text().splitlines()
           if line.strip()]
    timed_blocks = [block for block in summary["blocks"] if not block["warmup"]]
    requests = sum(block["requests"] for block in timed_blocks)
    wall_ms = sum(block["wall_ms"] for block in timed_blocks)
    block_index = {block["block"] for block in timed_blocks}
    timed = [record for record in raw if record["block"] in block_index]
    durations = [record["duration_ns"] for record in timed]
    p50 = statistics.median(durations) if durations else None
    slow = (sum(1 for value in durations if value > SLOW_FACTOR * p50)
            if p50 else None)
    return {
        "timed_blocks": len(timed_blocks),
        "timed_requests": requests,
        "timed_wall_ms": wall_ms,
        "throughput_qps": (requests / (wall_ms / 1000.0)) if wall_ms else None,
        "telemetry_throughput_qps": summary["timed"].get("throughput_qps"),
        "p50_ns": p50,
        "slow_threshold_ns": (SLOW_FACTOR * p50) if p50 else None,
        "slow_count": slow,
        "slow_rate": (slow / len(durations)) if durations else None,
        "raw_records": len(raw),
        "block_gap_seconds": summary.get("block_gap_seconds"),
        "initial_refill_seconds": summary.get("initial_refill_seconds"),
        "calibration": summary.get("calibration"),
        "concurrency": summary.get("concurrency"),
        "errors": {"timed": summary["timed"].get("failures"),
                   "warmup": summary["warmup"].get("failures"),
                   "worker_errors": summary.get("worker_errors")},
        "status_counts": summary["timed"].get("status_counts"),
        "error_codes": summary["timed"].get("error_codes"),
        "deferred_session_close": summary.get("deferred_session_close"),
        "session_seats_after": summary.get("session_seats_after"),
        "active_permits_after": summary.get("active_permits_after"),
    }


def main() -> int:
    runs = [run_once(1), run_once(2)]
    measured = [measure(LEGS / ("_gate0-x1-run%d" % index)) for index in (1, 2)]
    required = ["throughput_qps", "slow_rate", "block_gap_seconds",
                "initial_refill_seconds", "calibration", "concurrency"]
    missing = [{"run": index + 1, "field": field}
               for index, item in enumerate(measured)
               for field in required if item.get(field) is None]
    if missing:
        verdict = {"status": "NP-INSTRUMENT", "reason": "missing_field", "missing": missing}
    else:
        ratio = measured[0]["throughput_qps"] / measured[1]["throughput_qps"]
        repeat_value = abs(math.log(ratio))
        repeat_ok = repeat_value <= REPEAT_MAX
        stall_ok = all(item["slow_rate"] <= STALL_MAX for item in measured)
        idle_ok = all(
            item["block_gap_seconds"] <= IDLE_GAP_MAX
            and item["initial_refill_seconds"] <= IDLE_GAP_MAX
            and item["calibration"]["requests"] == item["concurrency"]
            and item["calibration"]["failures"] == 0
            for item in measured)
        passed = repeat_ok and stall_ok and idle_ok
        verdict = {
            "status": "PASS" if passed else "NP-INSTRUMENT",
            "repeat": {"tp1": measured[0]["throughput_qps"],
                       "tp2": measured[1]["throughput_qps"], "ratio": ratio,
                       "abs_ln_ratio": repeat_value, "ceiling": REPEAT_MAX,
                       "pass": repeat_ok},
            "stall": {"slow_rate": [item["slow_rate"] for item in measured],
                      "max": STALL_MAX, "pass": stall_ok},
            "idle_gap": {"block_gap_seconds": [item["block_gap_seconds"]
                                                for item in measured],
                         "initial_refill_seconds": [item["initial_refill_seconds"]
                                                     for item in measured],
                         "calibration": [item["calibration"] for item in measured],
                         "concurrency": [item["concurrency"] for item in measured],
                         "max": IDLE_GAP_MAX, "pass": idle_ok},
        }
    document = {"id": "Gate 0-X1", "evaluated_utc": L.now_utc(), "driver": str(DRIVER),
                "driver_sha256": L.sha256_file(DRIVER) if DRIVER.exists() else None,
                "slow_rate_definition": "#{duration_ns > 4*p50}/n over the run's timed records",
                "runs": measured, "launcher_stop": [run.get("launcher_stop") for run in runs],
                "driver_exit_codes": [run.get("driver", {}).get("exit_code") for run in runs],
                "verdict": verdict,
                "note": "instrument check only; not a gate leg, not counted in the 84 legs"}
    L.write_json(L.RAW / "g0-x1-eval.json", document)
    print(json.dumps(verdict, ensure_ascii=False))
    return 0 if verdict["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
