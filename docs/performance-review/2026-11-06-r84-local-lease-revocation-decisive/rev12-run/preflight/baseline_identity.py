#!/usr/bin/env python3
"""Take the r84 rev12 campaign baseline identity snapshot (execution role).

Read-only with respect to the frozen package: nothing under rev12/ is written.  Every
number in the output is recomputed here rather than trusted from the brief.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import subprocess

WT = pathlib.Path("/private/tmp/r84-construction/wt")
D = WT / "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
REV12 = D / "rev12"
FROZEN = {
    "criteria.json": "f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff",
    "thresholds.json": "bf17e9a532b780fc58fd63fb8596c5b2e47cf7b7730bd827dc29c5856df7655e",
    "legs/plan.txt": "d8f35529361e361b63d503768c1e832042b35a1645d93d856987a9c90acd82b1",
    "checks/check.py": "ed2c1aeb1cb3b0f21ec038a6ac121839f4c9d9cc3cd46aec8ba626e7c609c8fa",
    "MANIFEST.sha256": "4ef252559b326fce6474b9901dcfaac8a9976d786b72786a8872fe5c9da72dc8",
}


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(WT)] + list(args), capture_output=True,
                          text=True, check=False).stdout.strip()


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def listening(lo: int, hi: int) -> list[str]:
    out = subprocess.run(["lsof", "-nP", "-iTCP:%d-%d" % (lo, hi), "-sTCP:LISTEN"],
                         capture_output=True, text=True, check=False).stdout.splitlines()
    return [line for line in out[1:] if line.strip()]


def main() -> int:
    tracked = [line for line in git("ls-files", str(REV12.relative_to(WT))).splitlines() if line]
    porcelain = [line for line in git("status", "--porcelain", "--", str(REV12.relative_to(WT)))
                 .splitlines() if line]
    caches = sorted(str(path.relative_to(WT)) for path in REV12.rglob("__pycache__"))
    pycs = sorted(str(path.relative_to(WT)) for path in REV12.rglob("*.pyc"))
    frozen = {}
    for rel, expected in FROZEN.items():
        actual = sha256(REV12 / rel)
        frozen[rel] = {"expected": expected, "actual": actual, "match": actual == expected}
    ledger = REV12 / "legs" / "LEDGER.jsonl"
    document = {
        "head": git("rev-parse", "HEAD"),
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "main_sha": git("rev-parse", "main"),
        "r84_tag_count": len([tag for tag in git("tag", "-l", "r84*").splitlines() if tag]),
        "rev12_tracked": len(tracked),
        "rev12_dirty": len(porcelain),
        "rev12_dirty_lines": porcelain,
        "rev12_pycache_dirs": len(caches),
        "rev12_pyc_files": len(pycs),
        "rev12_pycache_paths": caches,
        "ledger_bytes": ledger.stat().st_size if ledger.exists() else None,
        "frozen": frozen,
        "frozen_all_match": all(item["match"] for item in frozen.values()),
        "ports_25000_25083_listening": listening(25000, 25083),
        "ports_25110_25119_listening": listening(25110, 25119),
        "manifest_lines": len((REV12 / "MANIFEST.sha256").read_text().splitlines()),
        "check_py_lines": len((REV12 / "checks" / "check.py").read_text().splitlines()),
        "plan_leg_lines": len([line for line in (REV12 / "legs" / "plan.txt").read_text()
                               .splitlines()
                               if line.strip() and not line.startswith("#")]),
    }
    document["ports_both_clear"] = (not document["ports_25000_25083_listening"]
                                    and not document["ports_25110_25119_listening"])
    print(json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if (document["frozen_all_match"] and document["ports_both_clear"]
                 and document["rev12_dirty"] == 0 and document["ledger_bytes"] == 0
                 and document["plan_leg_lines"] == 84) else 1


if __name__ == "__main__":
    raise SystemExit(main())
