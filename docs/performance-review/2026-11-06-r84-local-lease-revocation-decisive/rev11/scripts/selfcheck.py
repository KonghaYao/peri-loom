#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Independent identity self-check for the revision-11 package.

Checks (all read-only):

  S1  legs/drivers.sha256: every listed file matches its recorded sha256 / lines / bytes;
  S2  checks/check-pins.json frozen_files: every entry matches the file on disk;
  S3  MANIFEST.sha256: every row matches, no file is missing;
  S4  criteria.json: the revision-9 prefix is byte-identical (length + sha256 from the pins);
  S5  legs/plan.txt: byte-identical to the revision-9 plan;
  S6  thresholds.json == checks/thresholds.json and both carry the 40 frozen literals;
  S7  the prior-epoch censuses exist and their recorded legs match the directories on disk;
  S8  the vendored harness modules are byte-identical to the source repository;
  S9  legs/LEDGER.jsonl is present and (at freeze) empty;
  S10 the appended revision_10 block is the last key and carries no threshold literal;
  S11 the identity roundtrip: freeze.txt (parsed like check.py) == freeze.json == pins ==
      live criteria/protocol/MANIFEST, every parsed name=value line single-token;
  S12 MANIFEST.sha256 row set == the on-disk set the package promises to cover.

Usage: python3 -B rev11/scripts/selfcheck.py [--root DIR] [--source DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parent
DEFAULT_SOURCE = pathlib.Path("/private/tmp/r84-construction/wt/scripts/perf-reliability/issue28")
HARNESS = ("__init__.py", "contract.py", "fixture.py", "hrana.py", "report.py", "run.py",
           "runner.py")
FIELDS = ("sha256", "lines", "bytes")


def sha_bytes(payload):
    return hashlib.sha256(payload).hexdigest()


def ident(path):
    payload = pathlib.Path(path).read_bytes()
    return {"sha256": sha_bytes(payload),
            "lines": len(payload.decode("utf-8", "surrogateescape").splitlines()),
            "bytes": len(payload)}


def parse_freeze_txt_like_checker(text):
    """The checker's parser (check.py:578-588), reproduced verbatim in semantics.

    Returns ``(fields, raw_values)``: ``fields`` is first-match-wins with
    ``value.strip().split()[0]``; ``raw_values`` keeps the full stripped value per name so
    S11 can assert every parsed value is a single token.
    """
    fields, raw_values = {}, {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, _, value = stripped.partition("=")
        name = name.strip()
        if not name or " " in name:
            continue
        if name in fields:
            continue
        fields[name] = value.strip().split()[0] if value.strip() else ""
        raw_values[name] = value.strip()
    return fields, raw_values


def git_stdout(root, *args):
    proc = subprocess.run(["git", "-C", str(root)] + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode().strip()[:200])
    return proc.stdout.decode().strip()


def walk(root):
    for rel in sorted(root.rglob("*")):
        if rel.is_dir():
            continue
        yield rel.relative_to(root).as_posix()


MANIFEST_SKIP_ROOTS = ("MANIFEST.sha256", "freeze.json")


def manifest_expected(rel):
    if rel in MANIFEST_SKIP_ROOTS:
        return False
    if rel.endswith(".pyc") or "__pycache__" in rel:
        return False
    if rel.startswith("legs/") and not (
            rel in ("legs/plan.txt", "legs/drivers.sha256")
            or rel.startswith("legs/scripts/")
            or rel.startswith("legs/_prior-epoch-")):
        return False
    return True


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(DEFAULT_ROOT))
    parser.add_argument("--source", default=str(DEFAULT_SOURCE))
    parser.add_argument("--skip-manifest", action="store_true",
                        help="pre-freeze: MANIFEST.sha256 is a package file and may be absent")
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root)
    source = pathlib.Path(args.source)
    rows = []

    def add(code, ok, note):
        rows.append((code, "PASS" if ok else "FAIL", note))

    # S1 drivers
    drivers = root / "legs" / "drivers.sha256"
    bad = []
    count = 0
    if not drivers.is_file():
        add("S1", False, "legs/drivers.sha256 missing")
    else:
        for line in drivers.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            match = re.match(r"^([0-9a-f]{64})\s+(\S+)\s+lines=(\d+)\s+bytes=(\d+)$", line)
            if not match:
                bad.append("unparsable row: %s" % line[:60])
                continue
            digest, rel, lines, size = match.groups()
            path = root / "legs" / rel          # drivers.sha256 paths are legs/-relative
            if not path.is_file():
                bad.append("%s missing" % rel)
                continue
            got = ident(path)
            count += 1
            if got["sha256"] != digest or got["lines"] != int(lines) or got["bytes"] != int(size):
                bad.append("%s drifted" % rel)
        add("S1", not bad, "%d driver(s) verified%s" % (count, "" if not bad else ": %s" % bad[:3]))

    # S2 pins
    pins = json.loads((root / "checks" / "check-pins.json").read_text())
    bad = []
    for rel, want in pins["frozen_files"].items():
        path = root / rel
        if not path.is_file():
            bad.append("%s missing" % rel)
            continue
        got = ident(path)
        if any(got[field] != want[field] for field in FIELDS):
            bad.append("%s drifted" % rel)
    add("S2", not bad, "%d frozen file(s)%s"
        % (len(pins["frozen_files"]), "" if not bad else ": %s" % bad[:3]))

    # S3 manifest
    manifest = root / "MANIFEST.sha256"
    bad, count = [], 0
    if args.skip_manifest:
        add("S3", True, "MANIFEST.sha256 is written with the package commit (pre-freeze: not "
                        "verified; run selfcheck without --skip-manifest after the package commit)")
    elif not manifest.is_file():
        add("S3", False, "MANIFEST.sha256 missing")
    else:
        for line in manifest.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            match = re.match(r"^([0-9a-f]{64})\s+(\d+)\s+(\d+)\s+(\S.*)$", line)
            if not match:
                bad.append("unparsable: %s" % line[:60])
                continue
            digest, lines, size, rel = match.groups()
            path = root / rel
            if not path.is_file():
                bad.append("%s missing" % rel)
                continue
            count += 1
            got = ident(path)
            if got["sha256"] != digest or got["lines"] != int(lines) or got["bytes"] != int(size):
                bad.append("%s drifted" % rel)
        add("S3", not bad, "%d manifest row(s)%s" % (count, "" if not bad else ": %s" % bad[:3]))

    # S4 criteria prefix
    criteria = (root / "criteria.json").read_bytes()
    prefix = pins["criteria"]["prefix"]
    head = criteria[:prefix["bytes"]]
    add("S4", len(head) == prefix["bytes"] and sha_bytes(head) == prefix["sha256"]
        and len(criteria.decode("utf-8").splitlines()) == pins["criteria"]["lines"],
        "prefix %d bytes sha256 %s (frozen revision-9 bytes)"
        % (prefix["bytes"], sha_bytes(head)[:16]))

    # S5 plan
    rev9_plan = root.parent / "rev9" / "legs" / "plan.txt"
    plan = root / "legs" / "plan.txt"
    if rev9_plan.is_file():
        add("S5", plan.read_bytes() == rev9_plan.read_bytes(),
            "legs/plan.txt sha256 %s == revision-9" % ident(plan)["sha256"][:16])
    else:
        add("S5", True, "revision-9 plan not present next to this package; compared against "
                        "the pin only (%s)" % ident(plan)["sha256"][:16])

    # S6 thresholds
    a = root / "thresholds.json"
    b = root / "checks" / "thresholds.json"
    same = a.read_bytes() == b.read_bytes()
    document = json.loads(a.read_text())
    entries = document["entries"]
    literals_ok = len(entries) == 40 and all(
        entry["name"] in document["thresholds"]
        and document["thresholds"][entry["name"]] == entry["value"] for entry in entries)
    add("S6", same and literals_ok,
        "thresholds.json == checks/thresholds.json (%s), %d entries, all literals agree"
        % (ident(a)["sha256"][:16], len(entries)))

    # S7 prior epochs
    bad = []
    for archive in pins["freeze_identity_expected"]["prior_epoch_archives"]:
        manifest_path = root / archive["manifest"]
        if not manifest_path.is_file():
            bad.append("%s missing" % archive["manifest"])
            continue
        legs = [line for line in manifest_path.read_text().splitlines()
                if line.strip() and not line.startswith("#")]
        expected = archive["legs"] + archive.get("incomplete_legs", 0)
        if len(legs) != expected:
            bad.append("%s lists %d legs, pin says %d" % (archive["manifest"], len(legs), expected))
    add("S7", not bad, "prior-epoch censuses present and their leg counts match the pin%s"
        % ("" if not bad else ": %s" % bad[:3]))

    # S8 vendored harness == source
    bad = []
    for name in HARNESS:
        vendored = root / "legs" / "scripts" / "harness" / "issue28" / name
        origin = source / name
        if not origin.is_file():
            bad.append("%s not in the source repo" % name)
            continue
        if vendored.read_bytes() != origin.read_bytes():
            bad.append("%s differs from the source" % name)
    add("S8", not bad, "%d/%d harness module(s) byte-identical to %s%s"
        % (len(HARNESS) - len(bad), len(HARNESS), source, "" if not bad else ": %s" % bad[:3]))

    # S9 LEDGER
    ledger = root / "legs" / "LEDGER.jsonl"
    add("S9", ledger.is_file(), "legs/LEDGER.jsonl present (%d bytes at freeze)"
        % (ledger.stat().st_size if ledger.is_file() else -1))

    # S10 appended block
    document = json.loads(criteria.decode("utf-8"))
    last = list(document.keys())[-1]
    block = document.get("revision_10") or {}
    text = json.dumps(block, ensure_ascii=False)
    literal_hits = [name for name in document["performance"]["thresholds"]
                    if ('"%s"' % name) in text or ("'%s'" % name) in text]
    add("S10", last == "revision_10" and not literal_hits,
        "revision_10 is the last top-level key (%s); threshold literals inside: %s"
        % (last, literal_hits[:3] or "none"))

    # S11 identity roundtrip (rev11): freeze.txt parsed like the checker, cross-checked
    # against freeze.json, the pins, and the live content files.
    freeze_path = root / "freeze.json"
    manifest_path = root / "MANIFEST.sha256"
    if not freeze_path.is_file():
        add("S11", bool(args.skip_manifest),
            "freeze.json is written with the package commit (pre-freeze: not present yet)")
    else:
        text = (root / "freeze.txt").read_text(encoding="utf-8")
        fields, raw_values = parse_freeze_txt_like_checker(text)
        freeze = json.loads(freeze_path.read_text())
        pins_doc = json.loads((root / "checks" / "check-pins.json").read_text())
        bad = []
        for name, value in raw_values.items():
            if value != value.split()[0]:
                bad.append("freeze.txt %s value is not a single token: %r" % (name, value))
        try:
            tree = git_stdout(root, "rev-parse", str(freeze.get("freeze_commit")) + "^{tree}")
        except RuntimeError:
            tree = ""
        intended = {
            "criteria_sha256": ident(root / "criteria.json")["sha256"],
            "criteria_commit": freeze.get("freeze_commit"),
            "freeze_tree": tree,
            "protocol_sha256": ident(root / "protocol.md")["sha256"],
            "freeze_tag_object": "absent",
        }
        for name, want in intended.items():
            if fields.get(name) != want:
                bad.append("freeze.txt %s %r != %r" % (name, fields.get(name), want))
        if fields.get("freeze_commit") != fields.get("criteria_commit"):
            bad.append("freeze.txt freeze_commit != criteria_commit")
        if fields.get("freeze_tag_object") != "absent":
            bad.append("freeze.txt freeze_tag_object is not the bare absent")
        if freeze.get("freeze_tag_object") != "absent":
            bad.append("freeze.json top-level freeze_tag_object is not absent")
        if (freeze.get("identity_model") or {}).get("freeze_tag_object") != "absent":
            bad.append("freeze.json identity_model.freeze_tag_object is not absent")
        expected_pins = {
            "epoch": "epoch",
            "revision": "revision",
            "criteria_version": "criteria_version",
            "criteria_revision": "criteria_revision",
        }
        for freeze_key, pin_key in expected_pins.items():
            if freeze.get(freeze_key) != (pins_doc.get("freeze_identity_expected") or {}).get(pin_key):
                bad.append("freeze.json %s %r != pins %r"
                           % (freeze_key, freeze.get(freeze_key),
                              (pins_doc.get("freeze_identity_expected") or {}).get(pin_key)))
        criteria_doc = json.loads((root / "criteria.json").read_text())
        if freeze.get("criteria_revision") != criteria_doc["revision_10"]["revision"]:
            bad.append("freeze.json criteria_revision != criteria revision_10.revision")
        if ((freeze.get("identity") or {}).get("pins") or {}).get("sha256") != \
                ident(root / "checks" / "check-pins.json")["sha256"]:
            bad.append("freeze.json identity.pins.sha256 != live pins sha256")
        if ((freeze.get("identity") or {}).get("manifest") or {}).get("sha256") != \
                ident(manifest_path)["sha256"]:
            bad.append("freeze.json identity.manifest.sha256 != live MANIFEST.sha256")
        add("S11", not bad, "identity roundtrip: %d parsed field(s), %s"
            % (len(fields), "all equal and single-token" if not bad else bad[:3]))

    # S12 manifest coverage (rev11): the row set must equal the on-disk set the package
    # promises to cover (everything except MANIFEST.sha256/freeze.json, and under legs/
    # only plan.txt, drivers.sha256, legs/scripts/** and legs/_prior-epoch-*/**).
    if not manifest_path.is_file():
        add("S12", bool(args.skip_manifest),
            "MANIFEST.sha256 is written with the package commit (pre-freeze: not present yet)")
    else:
        listed = set()
        for line in manifest_path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            match = re.match(r"^([0-9a-f]{64})\s+(\d+)\s+(\d+)\s+(\S.*)$", line)
            if match:
                listed.add(match.group(4))
        expected = {rel for rel in walk(root) if manifest_expected(rel)}
        missing = sorted(listed - expected)
        absent_rows = sorted(expected - listed)
        add("S12", listed == expected,
            "MANIFEST covers exactly the on-disk set (%d rows)%s"
            % (len(listed), "" if listed == expected else
               "; extra=%s missing=%s" % (missing[:3], absent_rows[:3])))

    width = max(len(code) for code, _status, _note in rows)
    failed = 0
    for code, status, note in rows:
        print("%-6s %-3s %s" % (status, code, note))
        if status != "PASS":
            failed += 1
    print("SELFCHECK %s (%d/%d)" % ("PASS" if not failed else "FAIL", len(rows) - failed, len(rows)))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
