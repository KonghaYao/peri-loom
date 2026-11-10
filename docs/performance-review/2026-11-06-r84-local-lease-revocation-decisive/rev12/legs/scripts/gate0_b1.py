#!/usr/bin/env python3
"""Gate 0-B1 collector: three B1-shaped runs that prove the frozen 2.0 s pause happened.

The frozen ``performance.b1_pacing`` schedule is 3 blocks x 20 timed samples with a 2.0 s pause
between blocks.  revision 11 looked the schedule up with the wrong key, so the pause never ran
and nothing in the package could tell.  This collector measures the shape *before* the campaign
so ``check.py:G1.14`` can refuse a package whose pause is unproven:

  legs/_gate0-b1-run{1,2,3}/{summary.json,raw.jsonl,run.json}
  gate0/b1/manifest.json

``run.json`` carries ``pacing`` (``blocks`` / ``block_samples`` / ``block_pause_seconds`` /
``timed_seconds`` / ``pause_observed``), the same structure legrun writes into ``meta.json``.

Ports: 25112-25114 (inside the 25110-25119 slice the ordering task allows; the design's
25120-25129 range is not available here -- recorded in deviations).

Usage::

  PYTHONDONTWRITEBYTECODE=1 python3 -B legs/scripts/gate0_b1.py
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "harness"))
import leglib  # noqa: E402
from issue28 import run as harness_run  # noqa: E402
from issue28.fixture import MetricsApi, discover  # noqa: E402
from issue28.hrana import Target  # noqa: E402
from issue28.contract import JSON_PIPELINE, ScenarioSpec, build_scenarios  # noqa: E402
from issue28.runner import Runner  # noqa: E402

BLOCKS = 3
BLOCK_SAMPLES = 20
BLOCK_PAUSE_SECONDS = 2.0
SAMPLES = BLOCKS * BLOCK_SAMPLES


def one_run(name: str, port: int) -> dict:
    run_dir = leglib.RUNS / ("gate0-b1-" + name)
    out_dir = leglib.LEGS / name
    stack = leglib.Stack(label="gate0-b1-" + name, run_dir=run_dir, port=port, env_extra={})
    started = leglib.now_utc()
    if not stack.launch():
        raise SystemExit("stack did not become ready for %s" % name)
    try:
        stack.read_stack()
        if stack.seed().get("exit_code") != 0:
            raise SystemExit("fixture seed failed for %s" % name)
        target = Target.from_file(run_dir / "connection.json")
        fixture = discover(target)
        # the frozen B1 scenario, taken from the contract (never re-declared here)
        spec = [candidate for candidate in build_scenarios(fixture, include_optional=False)
                if candidate.key == "B1.batch-20"][0]
        runner = Runner(target=target, fixture=fixture, scenarios=[spec], rounds=1, warmup=0,
                        samples=SAMPLES, metrics=MetricsApi(target), concurrency_requests=50,
                        sample_pause_every=BLOCK_SAMPLES,
                        sample_pause_seconds=BLOCK_PAUSE_SECONDS)
        result = runner.run()
        out_dir.mkdir(parents=True, exist_ok=True)
        harness_run._write_raw(result, out_dir / "raw.jsonl")
        records = [json.loads(line) for line in (out_dir / "raw.jsonl").read_text().splitlines()
                   if line.strip()]
        blocks = []
        for index in range(BLOCKS):
            chunk = records[index * BLOCK_SAMPLES:(index + 1) * BLOCK_SAMPLES]
            wall = sum(float(record.get("duration_ms") or 0.0) for record in chunk)
            blocks.append({"requests": len(chunk), "wall_ms": wall, "warmup": False,
                           "failures": sum(1 for record in chunk
                                           if record.get("outcome") != "ok")})
        timed_seconds = sum(float(record.get("duration_ms") or 0.0) for record in records) / 1000.0
        pauses = [{"after_sample": int(item["after_sample"]), "seconds": float(item["seconds"])}
                  for item in getattr(result, "pauses", [])]
        pacing = {"blocks": BLOCKS, "block_samples": BLOCK_SAMPLES,
                  "block_pause_seconds": BLOCK_PAUSE_SECONDS,
                  "timed_seconds": round(timed_seconds + sum(p["seconds"] for p in pauses), 3),
                  "measured_seconds": round(timed_seconds, 3),
                  "pause_observed": pauses}
        end = leglib.now_utc()
        stop = stack.stop()
        stop_record = stack.launcher_stop_record()
        chain = leglib.audit_chain(run_dir)
        frame = leglib.write_gate0_frame(
            out_dir, "b1", False, blocks, port=port,
            run_meta={"warmup_blocks": 0,
                      "block_gap_seconds": BLOCK_PAUSE_SECONDS,
                      "initial_refill_seconds": 0.0,
                      "calibration": {"requests": len(records), "failures": 0},
                      "concurrency": 1, "raw": records, "start_utc": started, "end_utc": end,
                      "launcher_stop": dict(stop_record, exit_code=stop.get("exit_code")),
                      "audit_chain": chain, "quota": "default", "volume": str(run_dir)},
            pacing=pacing)
        return {"run": name, "port": port, "frame": frame, "pacing": pacing,
                "raw_rows": len(records), "stop_record": stop_record}
    finally:
        if stack.process is not None and stack.process.poll() is None:
            stack.stop()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Gate 0-B1 collector (3 paced runs)")
    parser.add_argument("--port1", type=int, default=25112)
    parser.add_argument("--port2", type=int, default=25113)
    parser.add_argument("--port3", type=int, default=25114)
    args = parser.parse_args(argv)
    ports = (args.port1, args.port2, args.port3)
    for port in ports:
        if leglib.port_listening(port):
            raise SystemExit("port %d is already listening; refusing to collect Gate 0-B1" % port)
    names = ("_gate0-b1-run1", "_gate0-b1-run2", "_gate0-b1-run3")
    receipts = [one_run(name, port) for name, port in zip(names, ports)]
    manifest = leglib.gate0_manifest([leglib.LEGS / name for name in names], "b1", False)
    path = leglib.D / "gate0" / "b1" / "manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    leglib.write_json(path, manifest)
    print(json.dumps({"runs": [{"run": r["run"], "port": r["port"], "raw_rows": r["raw_rows"],
                                "pauses": len(r["pacing"]["pause_observed"]),
                                "timed_seconds": r["pacing"]["timed_seconds"]}
                               for r in receipts],
                      "manifest": str(path)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
