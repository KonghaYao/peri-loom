#!/usr/bin/env python3
"""Supplementary probe: does the takeover conditional write (seal.rs Match(old_etag))
reject a concurrent takeover in the real binary?

Not part of the frozen N5/N12 matrices. The source store is a CLEAN seal copy, so
both authorities evaluate a normal (clean) takeover and race on the same etag.
"""

import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import time

RUST = "/private/tmp/peri-g2b-bin/peri-loom-v1"
SOURCE_BACKEND = pathlib.Path("/private/tmp/peri-g2b-runs/n12-1/backend")
ROOT = pathlib.Path("/private/tmp/peri-g2b-cas-race")
PORTS = (23317, 23319)
WORKERS = ROOT / "workers.json"
ATTEMPTS = int(sys.argv[1]) if len(sys.argv) > 1 else 20


def main():
    if ROOT.exists():
        shutil.rmtree(ROOT)
    ROOT.mkdir(mode=0o700)
    WORKERS.write_text(json.dumps({"probe-worker": "9" * 64}))
    os.chmod(WORKERS, 0o600)
    env = dict(os.environ)
    env["PERI_AUTHORITY_CONTROL_TOKEN"] = "8" * 64
    env["PERI_AUTHORITY_WORKERS_FILE"] = str(WORKERS)
    env["PERI_LOCAL_OBJECT_PACK"] = "0"
    results = []
    for attempt in range(1, ATTEMPTS + 1):
        base = ROOT / ("run-%02d" % attempt)
        base.mkdir(mode=0o700)
        shutil.copytree(SOURCE_BACKEND, base / "backend")
        os.chmod(base / "backend", 0o700)
        for name in ("state-a", "state-b"):
            (base / name).mkdir(mode=0o700)
        processes = []
        started = time.monotonic()
        for index, port in enumerate(PORTS):
            state = base / ("state-a" if index == 0 else "state-b")
            processes.append(subprocess.Popen(
                [RUST, "authority", str(base / "backend"), "127.0.0.1:%d" % port, str(state)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
                start_new_session=True))
        time.sleep(1.2)
        outcomes = []
        for process in processes:
            alive = process.poll() is None
            if alive:
                process.kill()
            process.wait(timeout=30)
            stderr = (process.stderr.read() or "").strip()
            outcomes.append({"alive_at_1_2s": alive, "exit": process.returncode,
                             "stderr": stderr[-500:]})
        seal = None
        for path in (base / "backend").glob("*.obj"):
            envelope = json.loads(path.read_text())
            if envelope.get("key") == "authority-control/single-authority-seal":
                import base64
                seal = {"etag": envelope["etag"],
                        "record": json.loads(base64.b64decode(envelope["bytes"]))}
        results.append({"attempt": attempt, "seconds": round(time.monotonic() - started, 3),
                        "outcomes": outcomes, "seal": seal})
        shutil.rmtree(base)
    cas = [item for item in results
           if any("precondition failed" in outcome["stderr"] for outcome in item["outcomes"])]
    dirty = [item for item in results
             if any("dirty backend authority seal" in outcome["stderr"] for outcome in item["outcomes"])]
    both_ready = [item for item in results
                  if sum(1 for outcome in item["outcomes"] if "ready" in outcome["stderr"]) >= 2]
    summary = {"attempts": ATTEMPTS,
               "cas_rejected_attempts": [item["attempt"] for item in cas],
               "dirty_seal_refusal_attempts": [item["attempt"] for item in dirty],
               "both_ready_attempts": [item["attempt"] for item in both_ready],
               "results": results}
    (ROOT / "cas-race.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({key: summary[key] for key in
                      ("attempts", "cas_rejected_attempts", "dirty_seal_refusal_attempts",
                       "both_ready_attempts")}))


if __name__ == "__main__":
    main()
