#!/usr/bin/env python3
"""Negative probe for the new post-fact path.

Kill the recovery authority after seal takeover, then tamper one backend object
before the launcher's failure path runs its verifier. The attempt must stay
failed with no post seal: the verifier must not be bypassed and no fact may be
invented. Scratch volume only.
"""

import importlib.util
import json
import os
import pathlib
import signal
import time

spec = importlib.util.spec_from_file_location("g2b_driver", "/private/tmp/peri-g2b/driver.py")
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)

RUN = pathlib.Path("/private/tmp/peri-g2b-runs/n5-negative")
LISTEN = "127.0.0.1:23317"


def main():
    if RUN.exists():
        raise SystemExit("run directory already exists")
    RUN.mkdir(mode=0o700)
    evidence_dir = driver.volume_evidence("n5-negative")
    driver.setup_crash(RUN, LISTEN, evidence_dir)

    launcher = driver.Launcher(RUN, LISTEN, recover=True)
    seal_before = driver.seal_state(RUN)

    def awaiting():
        attempt = driver.latest_attempt(RUN)
        if attempt is None:
            return None
        try:
            record = driver.attempt_record(attempt)
        except (OSError, ValueError):
            return None
        if record.get("phase") != "authority_starting":
            return None
        pid = driver.find_pid(str(RUN) + "/authority")
        return pid if pid else None

    pid, _ = driver.poll_until(awaiting, 120, 0.002, "authority spawn")
    os.kill(launcher.process.pid, signal.SIGSTOP)

    def changed():
        current = driver.seal_state(RUN)
        return current if current.get("matches") == 1 and current.get("etag") != seal_before.get("etag") else None

    takeover, _ = driver.poll_until(changed, 60, 0.0005, "seal takeover")
    os.kill(pid, signal.SIGKILL)
    time.sleep(0.05)
    # Tamper one non-seal object while the launcher is still stopped.
    tampered = None
    for path in sorted((RUN / "backend").glob("*.obj")):
        envelope = json.loads(path.read_text())
        if envelope.get("key") == driver.SEAL_KEY:
            continue
        import base64
        raw = base64.b64decode(envelope["bytes"])
        envelope["bytes"] = base64.b64encode(bytes([raw[0] ^ 0xFF]) + raw[1:]).decode()
        path.write_text(json.dumps(envelope))
        tampered = path.name
        break
    os.kill(launcher.process.pid, signal.SIGCONT)
    code = launcher.await_exit(timeout=240)
    attempt = driver.latest_attempt(RUN)
    record = driver.attempt_record(attempt)
    result = {"launcher_exit": code, "tampered_object": tampered,
              "attempt_phase": record.get("phase"), "attempt_result": record.get("result"),
              "post": record.get("post"), "seal_at_kill": takeover,
              "stderr_tail": launcher.stderr_tail()[-1200:],
              "has_post_seal": isinstance(record.get("post"), dict)
              and isinstance(record.get("post", {}).get("seal"), dict)}
    driver.save(evidence_dir, "n5-negative.json", result)
    if code == 0:
        raise SystemExit("NEGATIVE TEST FAILED: launcher succeeded despite tampered backend")
    if result["has_post_seal"]:
        raise SystemExit("NEGATIVE TEST FAILED: attempt recorded post seal from a tampered store")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
