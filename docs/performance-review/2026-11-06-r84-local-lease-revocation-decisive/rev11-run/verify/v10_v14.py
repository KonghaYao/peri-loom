#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V10-V14 replay for the revision-11 package (evidence only; read-only on the package)."""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(sys.argv[1]).resolve()
REPO = pathlib.Path("/private/tmp/r84-construction/wt")
CONTENT = "7f27eb95943efdfb8ec84ac9c1cb8b28a84a63d1"
PACKAGE = "8da441ff68ef8ff67c11781dadcb93302d3e05a2"
FINALIZE = "9adaf113feff1def890c27dcc43a1c9d2abd9c10"
VERIFY = ROOT.parent / "rev11-run" / "verify"


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def main():
    out = {}

    # ---------------- V10: no relaxation ----------------
    lines = []
    pairs = ["criteria.json", "thresholds.json", "checks/thresholds.json", "checks/check.py",
             "checks/second_impl.py", "checks/README.md", "r84-criteria-rev10.md", "gate0.md",
             "adversarial.md", "legs/plan.txt",
             "legs/_prior-epoch-r84-rev8/MANIFEST.sha256",
             "legs/_prior-epoch-r84-rev9/MANIFEST.sha256",
             "gate0/real-bodies/manifest.json",
             "design/r84-rev10-criteria-design.md", "scripts/make_rev10_criteria.py"]
    bad = 0
    for rel in pairs:
        same = (ROOT.parent / "rev10" / rel).read_bytes() == (ROOT / rel).read_bytes()
        lines.append("%s  %s" % ("OK   " if same else "DIFF ", rel))
        bad += 0 if same else 1
    a = json.loads((ROOT.parent / "rev10/checks/check-pins.json").read_text())
    b = json.loads((ROOT / "checks/check-pins.json").read_text())
    diffs = []

    def walk(x, y, path=""):
        if type(x) != type(y):
            diffs.append(("TYPE", path)); return
        if isinstance(x, dict):
            for k in sorted(set(x) | set(y)):
                walk(x.get(k), y.get(k), path + "/" + k)
        elif isinstance(x, list):
            if x != y:
                diffs.append(("LIST", path))
        elif x != y:
            diffs.append(("DIFF", path))

    walk(a, b)
    protected = ("/criteria", "/thresholds", "/second_impl", "/r83_criteria", "/appendix_c",
                 "/legacy_expectations", "/append_only_files")
    protected_hits = [d for d in diffs if d[1].startswith(protected)]
    new_paths = [d[1] for d in diffs if d[0] == "TYPE" and d[1].startswith("/frozen_files/")]
    lines.append("pins pointer diffs: %d (protected-subtree diffs: %d, new frozen_files: %d)"
                 % (len(diffs), len(protected_hits), len(new_paths)))
    for d in diffs:
        lines.append("  %s %s" % d)
    delta_name = len(re.findall(r"r84-criteria-rev10\.md", (ROOT / "checks/check.py").read_text()))
    lines.append("DEFAULT_DELTA filename occurrences in check.py: %d (file is byte-identical to "
                 "revision 10)" % delta_name)
    ok10 = bad == 0 and not protected_hits and delta_name >= 1
    lines.append("V10 %s" % ("PASS" if ok10 else "FAIL"))
    (VERIFY / "v10.log").write_text("\n".join(lines) + "\n")
    out["V10"] = "PASS" if ok10 else "FAIL"

    # ---------------- V11: Gate 0-REAL freshness ----------------
    fresh = json.loads(pathlib.Path("/private/tmp/r84-rev11-gate0/real-bodies/manifest.json").read_text())
    frozen = json.loads((ROOT / "gate0/real-bodies/manifest.json").read_text())
    sem = json.loads((ROOT.parent / "rev11-run" / "build" / "gate0-semantic.json").read_text()) \
        if (ROOT.parent / "rev11-run" / "build" / "gate0-semantic.json").is_file() else {}
    lines = [
        "fresh status=%s cases=%s mismatches=%r" % (fresh.get("status"),
                                                     len(fresh.get("cases") or []),
                                                     fresh.get("mismatches")),
        "fresh listening_before=%r listening_after=%r" % (fresh.get("listening_before"),
                                                          fresh.get("listening_after")),
        "fresh durability_source=%s launcher_stop=%r" % (
            fresh.get("durability_source"), (fresh.get("launcher_stop") or {}).get("outcome")),
        "frozen status=%s cases=%s" % (frozen.get("status"), len(frozen.get("cases") or [])),
        "semantic compare: %s %r" % (sem.get("status"), sem.get("problems")),
    ]
    ok11 = (fresh.get("status") == "PASS" and len(fresh.get("cases") or []) == 6
            and not fresh.get("mismatches") and not fresh.get("listening_before")
            and not fresh.get("listening_after") and sem.get("status") == "PASS"
            and (fresh.get("launcher_stop") or {}).get("outcome") == "clean")
    lines.append("V11 %s" % ("PASS" if ok11 else "FAIL"))
    (VERIFY / "v11.log").write_text("\n".join(lines) + "\n")
    out["V11"] = "PASS" if ok11 else "FAIL"

    # ---------------- V12: rev9 disposition ----------------
    rev9 = ROOT.parent / "rev9"
    rows = [line for line in (ROOT / "legs/_prior-epoch-r84-rev9/MANIFEST.sha256")
            .read_text().splitlines() if line.strip() and not line.startswith("#")]
    lines, ok_rows, bad_rows = [], 0, 0
    for row in rows:
        digest, size, rest = row.split(None, 2)
        name = rest.split()[0]
        leg = rev9 / "legs" / name
        raw = leg / "raw.jsonl"
        target = raw if raw.is_file() else leg / "meta.json"
        got = sha(target)
        note = "" if raw.is_file() else "incomplete(no raw.jsonl)"
        if got == digest and target.stat().st_size == int(size):
            ok_rows += 1
            lines.append("OK   %s %s %d" % (name, target.name, target.stat().st_size))
        else:
            bad_rows += 1
            lines.append("BAD  %s %s %d (manifest %s/%s) %s"
                         % (name, target.name, target.stat().st_size, digest[:12], size, note))
    leg_dirs = sorted(p.name for p in (ROOT / "legs").iterdir() if p.is_dir())
    measurement = [d for d in leg_dirs if not d.startswith("_prior-epoch") and d != "scripts"]
    lines.append("rev11/legs dirs: %r; measurement legs: %d" % (leg_dirs, len(measurement)))
    lines.append("rev9 census rows=%d ok=%d bad=%d (13th incomplete row is the known F-6 gap)"
                 % (len(rows), ok_rows, bad_rows))
    ok12 = ok_rows == 12 and bad_rows == 1 and not measurement
    lines.append("V12 %s" % ("PASS" if ok12 else "FAIL"))
    (VERIFY / "v12.log").write_text("\n".join(lines) + "\n")
    out["V12"] = "PASS" if ok12 else "FAIL"

    # ---------------- V13: vendored harness ----------------
    source = REPO / "scripts/perf-reliability/issue28"
    names = ["__init__.py", "contract.py", "fixture.py", "hrana.py", "report.py", "run.py",
             "runner.py"]
    lines, good = [], 0
    for name in names:
        same = (ROOT / "legs/scripts/harness/issue28" / name).read_bytes() == \
            (source / name).read_bytes()
        good += 1 if same else 0
        lines.append("%s  %s" % ("OK  " if same else "DIFF", name))
    lines.append("V13 %d/%d %s" % (good, len(names), "PASS" if good == len(names) else "FAIL"))
    (VERIFY / "v13.log").write_text("\n".join(lines) + "\n")
    out["V13"] = "PASS" if good == len(names) else "FAIL"

    # ---------------- V14: freeze order + commits ----------------
    diff1 = run(["git", "-C", str(REPO), "diff", "--name-only",
                 "%s..%s" % (CONTENT, PACKAGE)]).stdout.strip().splitlines()
    diff2 = run(["git", "-C", str(REPO), "diff", "--name-only",
                 "%s..%s" % (PACKAGE, FINALIZE)]).stdout.strip().splitlines()
    log = run(["git", "-C", str(REPO), "log", "--format=%h %ci %s",
               "%s~1..%s" % (CONTENT, FINALIZE)]).stdout.strip()
    frozen_at = (ROOT.parent / "rev11-run" / "build" / "frozen_at.txt").read_text().splitlines()
    gate0_at = frozen.get("captured_at_utc")
    dryrun_at = None
    report = json.loads((ROOT / "dry-run/checker.json").read_text())
    for item in (report.get("static") or []) + (report.get("data") or []):
        if item.get("id") == "G6.4":
            match = re.search(r"freeze \((\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\)",
                              item.get("evidence") or "")
            dryrun_at = match.group(1) if match else None
    commit_epoch = int(run(["git", "-C", str(REPO), "log", "-1", "--format=%ct",
                            CONTENT]).stdout.strip())
    import calendar
    import time
    frozen_epoch = calendar.timegm(time.strptime(frozen_at[0], "%Y-%m-%dT%H:%M:%SZ"))
    tags = run(["git", "-C", str(REPO), "tag"]).stdout.split()
    leg_dirs = sorted(p.name for p in (ROOT / "legs").iterdir() if p.is_dir())
    lines = [
        "diff content..package (%d):" % len(diff1)] + ["  " + p for p in diff1] + [
        "diff package..finalize (%d):" % len(diff2)] + ["  " + p for p in diff2] + [
        "git log:", log,
        "gate0_at=%s dryrun_at=%s frozen_at=%s content_committer_epoch=%d"
        % (gate0_at, dryrun_at, frozen_at[0], commit_epoch),
        "time order holds: %s" % (gate0_at <= dryrun_at <= frozen_at[0]
                                  and frozen_epoch <= commit_epoch),
        "rev11/legs dirs: %r" % leg_dirs,
        "tags=%d r84_tags=%d" % (len(tags), len([t for t in tags if "r84" in t.lower()])),
    ]
    ok14 = (len(diff1) == 3 and len(diff2) == 3
            and all(p.endswith(("freeze.json", "freeze.txt", "MANIFEST.sha256")) for p in diff1)
            and all(p.endswith(("freeze.json", "freeze.txt", "MANIFEST.sha256")) for p in diff2)
            and gate0_at <= dryrun_at <= frozen_at[0] and frozen_epoch <= commit_epoch
            and not [d for d in leg_dirs if not d.startswith("_prior-epoch") and d != "scripts"]
            and len(tags) == 41 and not [t for t in tags if "r84" in t.lower()])
    lines.append("V14 %s" % ("PASS" if ok14 else "FAIL"))
    (VERIFY / "v14.log").write_text("\n".join(lines) + "\n")
    out["V14"] = "PASS" if ok14 else "FAIL"

    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if all(v == "PASS" for v in out.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
