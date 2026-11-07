#!/usr/bin/env python3
"""Independently verify a peri-loom audit chain directory.

Evidence produced elsewhere was checked by an ad-hoc verifier that was not
committed; this file is the R75 verifier. It reads every audit record in
sequence order (rotated `events.json.segment.*` files plus the live
`events.json`/`events.json.gz`), re-derives each record hash from the exact
payload bytes in the file, checks the `previous` link, and requires the chain
head file to name the last record.

Usage: verify_audit.py <audit-dir>   -> JSON on stdout
"""
from __future__ import annotations

import gzip
import hashlib
import json
import pathlib
import sys


def read_lines(path: pathlib.Path):
    if path.suffix == ".gz":
        with gzip.open(path, "rb") as handle:
            for line in handle:
                if line.strip():
                    yield line
    else:
        with open(path, "rb") as handle:
            for line in handle:
                if line.strip():
                    yield line


def record_files(directory: pathlib.Path):
    segments = []
    live = []
    for entry in directory.iterdir():
        name = entry.name
        if name.startswith("events.json.segment."):
            segments.append(entry)
        elif name in ("events.json", "events.json.gz"):
            live.append(entry)
    # Segments are named `.segment.<020d start sequence>`; sorting the file
    # names sorts by start sequence.
    return sorted(segments) + sorted(live)


def exact_payload(line: bytes) -> bytes | None:
    marker = b'"payload":'
    start = line.find(marker)
    if start < 0:
        return None
    start += len(marker)
    decoder = json.JSONDecoder()
    text = line[start:].decode("utf-8")
    _, end = decoder.raw_decode(text)
    return text[:end].encode("utf-8")


def main() -> int:
    directory = pathlib.Path(sys.argv[1])
    files = record_files(directory)
    previous = "0" * 64
    expected_sequence = 1
    records = 0
    errors = []
    last = None
    for path in files:
        for number, line in enumerate(read_lines(path), start=1):
            try:
                document = json.loads(line)
                payload = document["payload"]
                digest = document["hash"]
            except Exception as error:  # noqa: BLE001 - evidence must not crash
                errors.append("%s:%d decode %s" % (path.name, number, type(error).__name__))
                continue
            encoded = exact_payload(line)
            if encoded is None:
                errors.append("%s:%d payload span missing" % (path.name, number))
                continue
            actual = hashlib.sha256(encoded).hexdigest()
            if actual != digest:
                errors.append("%s:%d hash mismatch" % (path.name, number))
            if payload.get("sequence") != expected_sequence:
                errors.append("%s:%d sequence %r != %d" % (
                    path.name, number, payload.get("sequence"), expected_sequence))
            if payload.get("previous") != previous:
                errors.append("%s:%d previous link mismatch" % (path.name, number))
            previous = digest
            expected_sequence += 1
            records += 1
            last = {"sequence": payload.get("sequence"), "hash": digest}

    head = None
    head_path = directory / "events.json.head"
    if head_path.exists():
        try:
            envelope = json.loads(head_path.read_text())
            head = envelope.get("payload")
        except Exception as error:  # noqa: BLE001
            errors.append("head decode %s" % type(error).__name__)

    head_matches_tail = bool(
        head and last
        and head.get("sequence") == last["sequence"]
        and head.get("hash") == last["hash"]
        and head.get("version") == 1
    )
    print(json.dumps({
        "chain_ok": not errors,
        "head_matches_tail": head_matches_tail,
        "records": records,
        "files": [path.name for path in files],
        "first_previous": "0" * 64,
        "last": last,
        "head": head,
        "errors": errors[:20],
    }, indent=2, sort_keys=True))
    return 0 if not errors and head_matches_tail else 1


if __name__ == "__main__":
    sys.exit(main())
