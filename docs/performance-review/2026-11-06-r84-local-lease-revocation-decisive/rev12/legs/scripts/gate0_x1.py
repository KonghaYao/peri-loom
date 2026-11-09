#!/usr/bin/env python3
"""Gate 0-X1 collector: two sustained runs of the frozen X1S shape, before the freeze.

The frozen criteria make Gate 0-X1 a precondition of ``concurrency_x1`` and ``soak``
(``performance.gate0_x1_instrument``).  revision 11/12 inherited the *REAL* bodies but never
collected this one, which left both gates NP-INSTRUMENT by construction.  This script collects
it once, on a throw-away stack, and writes exactly what `check.py:G1.13` and `_gate0_run` read:

  legs/_gate0-x1-run1/{summary.json,raw.jsonl,run.json}
  legs/_gate0-x1-run2/{...}
  gate0/x1/manifest.json              (per-file sha256 / lines / bytes)

Both runs use the **same** sustained driver as the X1S measurement legs (the r72
``sustained_c8_driver.py``), the same concurrency and the same block geometry, so the
repeat/stall checks compare like with like.

Ports: the design reserves 25110-25119 for this collection; the task that ordered this run
narrowed the usable slice to 25110-25119, so run1 uses 25110 and run2 25111.

Usage::

  PYTHONDONTWRITEBYTECODE=1 python3 -B legs/scripts/gate0_x1.py [--port1 25110] [--port2 25111]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import leglib  # noqa: E402

DRIVER = (leglib.WT / "docs/performance-review/2026-11-05-r72-deferred-close-default-ab"
          / "sustained_c8_driver.py")
# The sustained driver **refuses** any value other than the frozen X1S geometry
# (requests_per_client=500, warmup_per_client=100), which is exactly what Gate 0-X1 has to
# reproduce: the gate compares the two runs' throughput and stall behaviour with each other.
CONCURRENCY = 8
REQUESTS_PER_CLIENT = 500
WARMUP_PER_CLIENT = 100
REQUESTS_PER_BLOCK = 200
BLOCK_GAP_SECONDS = 1.2
INITIAL_REFILL_SECONDS = 1.5


def one_run(name: str, port: int, keep_stack_logs: bool = True) -> dict:
    run_dir = leglib.RUNS / ("gate0-x1-" + name)
    out_dir = leglib.LEGS / name
    stack = leglib.Stack(label="gate0-x1-" + name, run_dir=run_dir, port=port,
                         env_extra={})
    started = leglib.now_utc()
    if not stack.launch():
        raise SystemExit("stack did not become ready for %s: %s"
                         % (name, json.dumps(stack.document.get("launch") or {}, default=str)[:400]))
    try:
        stack.read_stack()
        seeded = stack.seed()
        if seeded.get("exit_code") != 0:
            raise SystemExit("fixture seed failed for %s: %s" % (name, seeded))
        out_dir.mkdir(parents=True, exist_ok=True)
        command = [sys.executable, str(DRIVER),
                   "--connection-file", str(run_dir / "connection.json"),
                   "--out", str(out_dir), "--leg", name,
                   "--concurrency", str(CONCURRENCY),
                   "--requests-per-client", str(REQUESTS_PER_CLIENT),
                   "--warmup-per-client", str(WARMUP_PER_CLIENT),
                   "--requests-per-block", str(REQUESTS_PER_BLOCK),
                   "--block-gap-seconds", str(BLOCK_GAP_SECONDS),
                   "--initial-refill-seconds", str(INITIAL_REFILL_SECONDS)]
        import subprocess
        completed = subprocess.run(command, capture_output=True, text=True, timeout=1800)
        (out_dir / "driver.log").write_text(
            "exit=%d\n--- stdout ---\n%s\n--- stderr ---\n%s\n"
            % (completed.returncode, completed.stdout, completed.stderr))
        if completed.returncode != 0:
            raise SystemExit("sustained driver failed for %s (exit %d): %s"
                             % (name, completed.returncode, completed.stderr[-600:]))
        summary = json.loads((out_dir / "summary.json").read_text())
        raw = [json.loads(line) for line in (out_dir / "raw.jsonl").read_text().splitlines()
               if line.strip()]
        blocks = [{"requests": block.get("requests"), "wall_ms": block.get("wall_ms"),
                   "warmup": bool(block.get("warmup")), "failures": block.get("failures")}
                  for block in summary.get("blocks") or []]
        end = leglib.now_utc()
        launcher_stop = stack.stop()
        stop_record = stack.launcher_stop_record()
        chain = leglib.audit_chain(run_dir)
        frame = leglib.write_gate0_frame(
            out_dir, "x1", False, blocks, port=port,
            run_meta={"warmup_blocks": summary.get("warmup_blocks"),
                      "block_gap_seconds": summary.get("block_gap_seconds"),
                      "initial_refill_seconds": summary.get("initial_refill_seconds"),
                      "calibration": summary.get("calibration"),
                      "concurrency": summary.get("concurrency"),
                      "raw": raw, "start_utc": started, "end_utc": end,
                      "launcher_stop": dict(stop_record, exit_code=launcher_stop.get("exit_code")),
                      "audit_chain": chain,
                      "quota": (summary.get("payload") or "default"),
                      "volume": str(run_dir)},
            pacing=None)
        # the driver's own summary stays available for a reader; the frame is authoritative
        (out_dir / "driver-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        (out_dir / "driver.log").unlink(missing_ok=True) if not keep_stack_logs else None
        return {"run": name, "port": port, "frame": frame, "stop": launcher_stop,
                "stop_record": stop_record, "audit_chain": chain, "raw_rows": len(raw)}
    finally:
        if stack.process is not None and stack.process.poll() is None:
            stack.stop()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Gate 0-X1 collector (2 sustained runs)")
    parser.add_argument("--port1", type=int, default=25110)
    parser.add_argument("--port2", type=int, default=25111)
    parser.add_argument("--keep-logs", action="store_true")
    args = parser.parse_args(argv)
    for port in (args.port1, args.port2):
        if leglib.port_listening(port):
            raise SystemExit("port %d is already listening; refusing to collect Gate 0-X1" % port)
    receipts = []
    for name, port in (("_gate0-x1-run1", args.port1), ("_gate0-x1-run2", args.port2)):
        receipts.append(one_run(name, port, keep_stack_logs=args.keep_logs))
        time.sleep(2.0)
    manifest = leglib.gate0_manifest([leglib.LEGS / "_gate0-x1-run1",
                                      leglib.LEGS / "_gate0-x1-run2"], "x1", False)
    manifest_path = leglib.D / "gate0" / "x1" / "manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    leglib.write_json(manifest_path, manifest)
    print(json.dumps({"runs": [{"run": r["run"], "port": r["port"],
                                "raw_rows": r["raw_rows"],
                                "launcher_stop": r["stop_record"].get("outcome")}
                               for r in receipts],
                      "manifest": str(manifest_path)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
