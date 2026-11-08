#!/usr/bin/env python3
"""Report the launcher's own `verify_no_unresolved_operations` verdict.

Imports the frozen launcher (candidate `dev.py`, extracted byte-for-byte from
e5607b14) and calls its function directly instead of re-implementing the rule.
The platform state is read read-only; nothing is modified.

Usage: r82_verify.py --run-dir DIR --out FILE
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import sys

DEV = pathlib.Path("/private/tmp/r82/r82v/dev-r82.py")


def load_dev():
    spec = importlib.util.spec_from_file_location("dev_r82_verify", DEV)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def unresolved_operations(run_directory: pathlib.Path) -> list[dict]:
    path = run_directory / "platform" / "state.json"
    if not path.exists():
        return []
    envelope = json.loads(path.read_text())
    state = envelope.get("payload") or {}
    out = []
    for key, record in (state.get("operations") or {}).items():
        if not isinstance(record, dict):
            out.append({"key": key, "malformed": True})
            continue
        out.append({"key": key, "source": record.get("source"),
                    "action": record.get("action"), "state": record.get("state"),
                    "business_outcome": record.get("business_outcome"),
                    "cleanup_outcome": record.get("cleanup_outcome"),
                    "may_have_committed": record.get("may_have_committed"),
                    "execution_completed": record.get("execution_completed"),
                    "execution_proven": record.get("execution_proven"),
                    "ambiguous": record.get("ambiguous"),
                    "retirement_pending": record.get("retirement_pending"),
                    "local_resources_retired": record.get("local_resources_retired"),
                    "decision": record.get("decision")})
    return out


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    run_directory = pathlib.Path(args.run_dir)
    platform = json.loads((run_directory / "platform.json").read_text())
    configuration = platform.get("owned_stop_proof") or {}
    document = {"run_dir": str(run_directory), "verdict": None, "error": None,
                "cause": None, "operations": unresolved_operations(run_directory)}
    try:
        dev = load_dev()
        dev.verify_no_unresolved_operations(run_directory, configuration)
        document["verdict"] = "pass"
    except Exception as error:  # noqa: BLE001 - the refusal text is the evidence
        document["verdict"] = "fail"
        document["error"] = "%s: %s" % (type(error).__name__, error)
        cause = error.__cause__
        document["cause"] = None if cause is None else "%s: %s" % (type(cause).__name__, cause)
    pathlib.Path(args.out).write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"verdict": document["verdict"], "error": document["error"],
                      "cause": document["cause"],
                      "operations": len(document["operations"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
