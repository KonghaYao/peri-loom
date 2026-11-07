#!/usr/bin/env python3
"""R77: summarise campaign progress from the evidence tree.

Usage:
  r77_progress.py <evidence-dir> [--write] [--block N]

Scans legs/<block>/<leg-dir>/leg-validity.json and writes legs/progress.json.
A block is complete when each of its six canonical leg ids has a valid leg
directory, either under the original name or under leg-retry-<leg-id>.
leg-void-* directories are reported together with the violations that voided
them; they never count towards completion.

Exit codes with --block N: 0 = block complete, 1 = block incomplete.
"""
from __future__ import annotations

import datetime
import json
import pathlib
import sys


def load(path: pathlib.Path):
    try:
        return json.loads(path.read_text())
    except Exception:
        return None


def canonical(directory_name: str, leg_ids: set[str]) -> str | None:
    if directory_name in leg_ids:
        return directory_name
    for prefix in ("leg-retry-", "leg-void-"):
        if directory_name.startswith(prefix) and directory_name[len(prefix):] in leg_ids:
            return directory_name[len(prefix):]
    return None


def validity(legdir: pathlib.Path) -> dict | None:
    path = legdir / "leg-validity.json"
    return load(path) if path.exists() else None


def main() -> int:
    positional = []
    write = False
    only_block = None
    arguments = sys.argv[1:]
    index = 0
    while index < len(arguments):
        argument = arguments[index]
        if argument == "--write":
            write = True
            index += 1
        elif argument == "--block":
            only_block = int(arguments[index + 1])
            index += 2
        elif argument.startswith("--"):
            print("unknown argument: %s" % argument, file=sys.stderr)
            return 2
        else:
            positional.append(argument)
            index += 1
    if len(positional) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    evidence = pathlib.Path(positional[0])
    order = json.loads((evidence / "r77-block-order.json").read_text())

    blocks_out = []
    total_valid = 0
    void_records = []
    retry_records = []
    first_incomplete = None

    for block in order:
        name = block["block"]
        number = int(name[3:])
        leg_ids = {leg["leg"] for leg in block["legs"]}
        block_dir = evidence / "legs" / name
        entries = {}
        if block_dir.is_dir():
            for entry in sorted(block_dir.iterdir()):
                if entry.is_dir():
                    entries[entry.name] = entry

        valid_ids = set()
        void_ids = set()
        retry_ids = set()
        missing = []
        for leg in block["legs"]:
            leg_id = leg["leg"]
            original = entries.get(leg_id)
            retry = entries.get("leg-retry-" + leg_id)
            if retry is not None and (validity(retry) or {}).get("valid") is True:
                valid_ids.add(leg_id)
                retry_ids.add(leg_id)
            elif original is not None and (validity(original) or {}).get("valid") is True:
                valid_ids.add(leg_id)
            else:
                missing.append(leg_id)
            void_dir = entries.get("leg-void-" + leg_id)
            if void_dir is not None:
                void_ids.add(leg_id)
                doc = validity(void_dir) or {}
                void_records.append({
                    "block": name,
                    "leg": leg_id,
                    "arm": leg["arm"],
                    "dir": str(void_dir.relative_to(evidence)),
                    "violations": doc.get("violations", []),
                })
            if retry is not None:
                doc = validity(retry) or {}
                retry_records.append({
                    "block": name,
                    "leg": leg_id,
                    "arm": leg["arm"],
                    "dir": str(retry.relative_to(evidence)),
                    "valid": doc.get("valid"),
                    "violations": doc.get("violations", []),
                })

        if len(valid_ids) == 6:
            status = "complete"
        elif valid_ids or void_ids:
            status = "partial"
        else:
            status = "pending"
        if status != "complete" and first_incomplete is None:
            first_incomplete = name
        total_valid += len(valid_ids)
        blocks_out.append({
            "block": name,
            "number": number,
            "status": status,
            "valid_legs": sorted(valid_ids),
            "missing_legs": missing,
            "void_legs": sorted(void_ids),
            "retry_legs": sorted(retry_ids),
        })

    document = {
        "updated_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "campaign": "r77",
        "blocks_total": len(order),
        "legs_total": sum(len(b["legs"]) for b in order),
        "legs_valid": total_valid,
        "first_incomplete_block": first_incomplete,
        "void_attempts": void_records,
        "retries": retry_records,
        "blocks": blocks_out,
    }

    if write:
        target = evidence / "legs" / "progress.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
        print("wrote %s (valid=%d/%d, first_incomplete=%s)" % (
            target, total_valid, document["legs_total"], first_incomplete))
    else:
        print(json.dumps(document, indent=2, sort_keys=True))

    if only_block is not None:
        for entry in blocks_out:
            if entry["number"] == only_block:
                return 0 if entry["status"] == "complete" else 1
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
