#!/usr/bin/env python3
"""Redact one-shot authority challenge nonces from the recorded evidence.

The challenge nonce is a 30 s single-use credential: it is consumed by the grant
that follows it, but it is still credential material and must not sit in a
repository.  The value is replaced with `<REDACTED>` while `nonce_present`,
`nonce_length` and `nonce_sha256_16` keep the evidence verifiable.

Run from `adversarial/` after a leg; idempotent.
"""
from __future__ import annotations

import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def redact_nonce(container: dict, key: str = "nonce") -> bool:
    value = container.get(key)
    if not isinstance(value, str) or value.startswith("<REDACTED"):
        return False
    container[key] = "<REDACTED>"
    container["nonce_length"] = len(value)
    container["nonce_sha256_16"] = hashlib.sha256(value.encode()).hexdigest()[:16]
    return True


def walk(node) -> int:
    changed = 0
    if isinstance(node, dict):
        if redact_nonce(node):
            changed += 1
        for value in node.values():
            changed += walk(value)
    elif isinstance(node, list):
        for value in node:
            changed += walk(value)
    return changed


def main() -> int:
    total = 0
    for path in sorted(ROOT.rglob("*.json")):
        try:
            document = json.loads(path.read_text())
        except (ValueError, OSError):
            continue
        changed = walk(document)
        if changed:
            path.write_text(json.dumps(document, ensure_ascii=False, indent=1) + "\n")
            total += changed
            print("redacted %d nonce field(s) in %s" % (changed, path.relative_to(ROOT)))
    print("total redacted fields: %d" % total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
