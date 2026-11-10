#!/usr/bin/env python3
"""Pre-flight resource gate: refuse to start a stack on a starved host.

The execution brief requires >= 3 GiB available memory (counting reclaimable inactive
pages, which is what macOS actually hands out) and >= 8 GiB free disk. Both numbers are
printed so the campaign log carries them.
"""
from __future__ import annotations

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import leglib  # noqa: E402

MIN_MEMORY_GIB = 3.0
MIN_DISK_GIB = 8.0


def main() -> int:
    memory = leglib.memory_facts()
    disk = leglib.disk_free_gb()
    ok = (memory["reclaimable_gib_with_inactive"] >= MIN_MEMORY_GIB
          and disk >= MIN_DISK_GIB)
    print(json.dumps({"free_gib_strict": memory["free_gib_strict"],
                      "reclaimable_gib_with_inactive":
                          memory["reclaimable_gib_with_inactive"],
                      "disk_free_gb": disk,
                      "min_memory_gib": MIN_MEMORY_GIB,
                      "min_disk_gib": MIN_DISK_GIB,
                      "ok": ok}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
