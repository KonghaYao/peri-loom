#!/usr/bin/env python3
"""Post-campaign identity / integrity check for the rev12 r84 run (read-only).

Answers, in one machine-readable document, the questions the execution brief asks to be
recorded after the campaign: identity unchanged, frozen files unchanged, no push/tag, ledger
state, MANIFEST consistency, ports free, and the full commit chain.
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
OUT = D / "rev12-run" / "campaign"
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


def manifest_check() -> dict:
    """Recompute every row of MANIFEST.sha256; report mismatches (ledger is expected to drift)."""
    path = REV12 / "MANIFEST.sha256"
    rows, mismatch, missing = 0, [], []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        want, rel = parts[0], parts[-1]
        target = (REV12 / rel) if not rel.startswith("rev12/") else (D / rel)
        if not target.is_file():
            target = REV12 / rel.replace("rev12/", "", 1)
        rows += 1
        if not target.is_file():
            missing.append(rel)
            continue
        if sha256(target) != want:
            mismatch.append(rel)
    return {"rows": rows, "mismatch": mismatch, "missing": missing,
            "manifest_lines": len(path.read_text().splitlines())}


def main() -> int:
    tracked = [line for line in git("ls-files", str(REV12.relative_to(WT))).splitlines() if line]
    dirty = [line for line in git("status", "--porcelain", "--", str(REV12.relative_to(WT)))
             .splitlines() if line]
    ledger = REV12 / "legs" / "LEDGER.jsonl"
    frozen = {}
    for rel, expected in FROZEN.items():
        actual = sha256(REV12 / rel)
        frozen[rel] = {"expected": expected, "actual": actual, "match": actual == expected}
    leg_commits = [line.split("\t") for line in
                   git("log", "068b66e2..HEAD", "--format=%H\t%s").splitlines() if line]
    legs = [{"sha": sha, "subject": subject} for sha, subject in leg_commits
            if re.match(r"^r84-leg:", subject)]
    campaign = [{"sha": sha, "subject": subject} for sha, subject in leg_commits
                if re.match(r"^r84-campaign:", subject)]
    voids = [{"sha": sha, "subject": subject} for sha, subject in leg_commits
             if re.match(r"^r84-void:", subject)]
    others = [{"sha": sha, "subject": subject} for sha, subject in leg_commits
              if not re.match(r"^r84-(leg|campaign|void):", subject)]
    remotes = git("remote", "-v")
    upstream = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    document = {
        "head": git("rev-parse", "HEAD"),
        "head_note": ("HEAD at the moment of this snapshot.  A later commit that only adds "
                      "rev12-run/** evidence leaves the checker inputs untouched; compare "
                      "rev12_tree_sha below, not the HEAD line."),
        "rev12_tree_sha": git("rev-parse", "HEAD:" + str(REV12.relative_to(WT))),
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "main_sha": git("rev-parse", "main"),
        "main_is_ancestor": subprocess.run(
            ["git", "-C", str(WT), "merge-base", "--is-ancestor", "main", "HEAD"],
            capture_output=True).returncode == 0,
        "r84_tag_count": len([tag for tag in git("tag", "-l", "r84*").splitlines() if tag]),
        "rev12_tracked": len(tracked),
        "rev12_dirty": len(dirty),
        "rev12_dirty_lines": dirty,
        "rev12_pycache_dirs": len(list(REV12.rglob("__pycache__"))),
        "rev12_pyc_files": len(list(REV12.rglob("*.pyc"))),
        "ledger_lines": len(ledger.read_text().splitlines()) if ledger.is_file() else None,
        "ledger_bytes": ledger.stat().st_size if ledger.is_file() else None,
        "ledger_sha256": sha256(ledger) if ledger.is_file() else None,
        "frozen": frozen,
        "frozen_all_match": all(item["match"] for item in frozen.values()),
        "manifest": manifest_check(),
        "ports_25000_25083_listening": listening(25000, 25083),
        "ports_25110_25119_listening": listening(25110, 25119),
        "leg_commit_count": len(legs),
        "campaign_commit_count": len(campaign),
        "void_commit_count": len(voids),
        "other_commit_count": len(others),
        "leg_commits": legs,
        "campaign_commits": campaign,
        "void_commits": voids,
        "other_commits": others,
        "remotes": remotes.splitlines() if remotes else [],
        "upstream": upstream,
        "push_detected": bool(upstream) and subprocess.run(
            ["git", "-C", str(WT), "rev-list", "--count", "@{u}..HEAD"],
            capture_output=True, text=True, check=False).returncode == 0
            and git("rev-list", "--count", "@{u}..HEAD") not in ("", "0"),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "post-campaign-identity.json").write_text(
        json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    brief = {key: document[key] for key in
             ("head", "branch", "main_sha", "r84_tag_count", "rev12_tracked", "rev12_dirty",
              "rev12_pycache_dirs", "rev12_pyc_files", "ledger_lines", "ledger_bytes",
              "ledger_sha256", "frozen_all_match", "leg_commit_count", "campaign_commit_count",
              "void_commit_count", "other_commit_count", "upstream", "push_detected")}
    brief["manifest_rows"] = document["manifest"]["rows"]
    brief["manifest_mismatch"] = document["manifest"]["mismatch"]
    brief["manifest_missing"] = document["manifest"]["missing"]
    brief["ports_clear"] = (not document["ports_25000_25083_listening"]
                            and not document["ports_25110_25119_listening"])
    print(json.dumps(brief, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
