#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V15 — identity roundtrip on the *real* revision-11 package.

Revision 10 never exercised this path: its dry-run fixture hard-coded
``freeze_tag_object: absent`` and never called ``leglib.frozen_identity()``, so the real
``freeze.txt`` was never parsed by the producer and G6.13/G6.16 were never asserted to PASS
on real bytes.  This verifier closes that gap:

  1. parse the real ``rev11/freeze.txt`` with the unmodified checker parser;
  2. evaluate the frozen producer path (``leglib.frozen_identity()``) on the real package;
  3. require the five stamps to agree across ``freeze.txt``, ``leglib`` and the live
     ``criteria.json`` / ``protocol.md`` / ``freeze_commit`` tree; the two ``*_sha256``
     stamps must equal the recomputed SHA-256 of the live files (they are file digests, not
     git object names: this repository uses the SHA-1 object format), and ``criteria_commit``
     / ``freeze_tree`` must resolve with ``git cat-file -t`` to ``commit`` / ``tree``;
  4. require ``freeze.json`` to agree with ``freeze.txt`` and with the live
     ``criteria.json`` / ``check-pins.json`` / ``MANIFEST.sha256``;
  5. clone the repository into ``/private/tmp``, synthesize one leg with the frozen producer
     path, and run the **unmodified** checker: G6.6, G6.12, G6.13 and G6.16 must be PASS;
  6. negative control: corrupt ``freeze_tag_object`` back to revision 10's
     ``absent（rule_3c`` (no ASCII space), regenerate the stamps, rerun the same checker:
     G6.16 must FAIL and G6.13 must not be PASS.

Everything is read-only for the source repository; the clone and every artifact live under
``--scratch`` (which must be under ``/private/tmp``).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

STAMP_NAMES = ("criteria_sha256", "criteria_commit", "freeze_tree",
               "protocol_sha256", "freeze_tag_object")
#: SHA-256 digests of live files (not git object names; the repository uses SHA-1)
SHA256_STAMPS = {"criteria_sha256": "criteria.json", "protocol_sha256": "protocol.md"}
GIT_STAMPS = {"criteria_commit": "commit", "freeze_tree": "tree"}
VERDICT_GATES = ("G6.6", "G6.12", "G6.13", "G6.16")


def sha_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def identity(path):
    payload = pathlib.Path(path).read_bytes()
    return {"sha256": hashlib.sha256(payload).hexdigest(),
            "lines": len(payload.decode("utf-8", "surrogateescape").splitlines()),
            "bytes": len(payload)}


def run(cmd, cwd=None):
    proc = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True)
    return proc.returncode, proc.stdout, proc.stderr


def git(repo, *args):
    return run(["git", "-C", str(repo)] + list(args))


def frozen_identity(root):
    """Evaluate ``leglib.frozen_identity()`` with the frozen producer code path."""
    rc, out, err = run([sys.executable, "-B", "-c",
                        "import json,leglib;print(json.dumps(leglib.frozen_identity()))"],
                       cwd=str(pathlib.Path(root) / "legs" / "scripts"))
    if rc != 0:
        raise SystemExit("leglib.frozen_identity failed: %s" % err.strip()[:400])
    return json.loads(out)


def git_type(repo, value):
    rc, out, _err = git(repo, "cat-file", "-t", value)
    return (out.strip() if rc == 0 else None), rc


def synthetic_leg(legs_dir, stamp, now):
    """One leg in the exact shape legrun.py writes (leg.txt + meta.json + raw.jsonl)."""
    leg_dir = legs_dir / "v15-identity-probe"
    leg_dir.mkdir(parents=True, exist_ok=True)
    start_utc = now
    end_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + 1))
    (leg_dir / "leg.txt").write_text("\n".join([
        "leg_id: v15-identity-probe",
        "scenario: F1.select-1",
        "protocol: json-pipeline",
        "arm: C",
        "round: 1",
        "start_utc: %s" % start_utc,
        "end_utc: %s" % end_utc,
        "port: 25000",
        "samples_timed: 1",
        "status: ok",
        "rerun_index: 0",
        "criteria_sha256: %s" % stamp["criteria_sha256"],
        "criteria_commit: %s" % stamp["criteria_commit"],
        "freeze_tree: %s" % stamp["freeze_tree"],
        "protocol_sha256: %s" % stamp["protocol_sha256"],
        "freeze_tag_object: %s" % stamp["freeze_tag_object"],
        "",
    ]))
    meta = {
        "leg_id": "v15-identity-probe",
        "scenario": "F1.select-1", "protocol": "json-pipeline", "arm": "C",
        "round": 1, "leg_index": 1, "rerun_index": 0, "epoch": "r84-rev11",
        "kind": "identity-probe", "measurement_leg": False,
        "start_utc": start_utc, "end_utc": end_utc,
        "stamp": dict(stamp),
        "audit_chain": {"head_equals_tail": True, "sequence_gap_count": 0,
                        "previous_mismatch_count": 0, "records": 1},
        "launcher_stop": {"outcome": "clean", "reason": "terminal_proof_written",
                          "unresolved_operations": False, "hmac_verified": True},
        "metrics": {"before": {"platform": {"session_seats": 0, "active_permits": 0,
                                            "unknown_held_permits": 0}},
                    "after": {"platform": {"session_seats": 0, "active_permits": 0,
                                           "unknown_held_permits": 0}}},
        "status": "ok", "fail_reasons": [], "void_reasons": [],
        "samples_timed": 1, "port": 25000,
    }
    (leg_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    record = {
        "scenario": "F1.select-1", "protocol": "json-pipeline", "kind": "read",
        "phase": "timed", "round_index": 1, "sample_index": 1,
        "status": 200, "duration_ms": 1.0, "ttfb_ms": 0.4, "request_bytes": 102,
        "rows": 1, "rows_read": 1, "rows_written": 0, "affected_row_count": 0,
        "query_ms": 0.05, "outcome": "ok", "error_code": "", "detail": "",
        "operation": "", "concurrency": 0, "baton_reused": False,
        "connection_reused": True, "request_id": "v15-identity-probe-1",
        "baton_out": "b-1", "cleanup_ms": 0.0, "cleanup_error": "",
        "request_entries": 2, "response_execute_entries": 1,
        "response_close_entries": 1, "response_error_entries": 0,
        "response_total_entries": 2, "response_step_count": None, "request_steps": None,
    }
    (leg_dir / "raw.jsonl").write_text(json.dumps(record, ensure_ascii=False) + "\n")
    return leg_dir


def run_checker(root, legs_dir, r83_root, json_out):
    cmd = [sys.executable, "-B", str(pathlib.Path(root) / "checks" / "check.py"),
           "--legs", str(legs_dir),
           "--criteria", str(pathlib.Path(root) / "criteria.json"),
           "--r83-root", str(r83_root),
           "--json-out", str(json_out), "--quiet"]
    rc, out, err = run(cmd)
    if rc not in (0, 1):
        raise SystemExit("checker did not run (rc=%d): %s / %s"
                         % (rc, out.strip()[-400:], err.strip()[-400:]))
    if not pathlib.Path(json_out).is_file():
        raise SystemExit("checker wrote no JSON: %s" % out.strip()[-400:])
    report = json.loads(pathlib.Path(json_out).read_text())
    statuses = {}
    for item in (report.get("static") or []) + (report.get("data") or []):
        statuses[item["id"]] = item.get("status")
    return statuses, report


def rewrite_stamp(leg_dir, stamp):
    leg_txt = leg_dir / "leg.txt"
    lines = []
    for line in leg_txt.read_text().splitlines():
        key = line.partition(":")[0].strip()
        lines.append("%s: %s" % (key, stamp[key]) if key in STAMP_NAMES else line)
    leg_txt.write_text("\n".join(lines) + "\n")
    meta_path = leg_dir / "meta.json"
    meta = json.loads(meta_path.read_text())
    meta["stamp"] = dict(stamp)
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".", help="the rev11 package directory")
    parser.add_argument("--repo", default="/private/tmp/r84-construction/wt",
                        help="the repository that holds the freeze commit")
    parser.add_argument("--r83-root", default="/private/tmp/r83-construction/wt")
    parser.add_argument("--scratch", default="/private/tmp/r84-rev11-v15")
    parser.add_argument("--json-out", default=None)
    parser.add_argument("--commit", default=None,
                        help="commit to check out in the clone (default: the repo's HEAD)")
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root).resolve()
    scratch = pathlib.Path(args.scratch).resolve()
    if not str(scratch).startswith("/private/tmp"):
        raise SystemExit("--scratch must live under /private/tmp")
    if not (root / "freeze.txt").is_file() or not (root / "freeze.json").is_file():
        raise SystemExit("the package is not frozen yet: %s" % root)

    sys.path.insert(0, str(root / "checks"))
    import check as checker                                            # noqa: E402

    problems = []
    text = (root / "freeze.txt").read_text(encoding="utf-8")
    fields = checker._freeze_txt_fields(text)
    freeze = json.loads((root / "freeze.json").read_text())
    pins = json.loads((root / "checks" / "check-pins.json").read_text())
    stamp = frozen_identity(root)

    # (1) five stamps: freeze.txt == leglib == live files/git
    live = {
        "criteria_sha256": sha_file(root / "criteria.json"),
        "criteria_commit": freeze.get("freeze_commit"),
        "freeze_tree": git(args.repo, "rev-parse", str(freeze.get("freeze_commit")) + "^{tree}")[1].strip(),
        "protocol_sha256": sha_file(root / "protocol.md"),
        "freeze_tag_object": "absent",
    }
    for name in STAMP_NAMES:
        if not (fields.get(name) == stamp.get(name) == live.get(name)):
            problems.append("%s: freeze.txt=%r leglib=%r live=%r"
                            % (name, fields.get(name), stamp.get(name), live.get(name)))
    if fields.get("freeze_commit") != fields.get("criteria_commit"):
        problems.append("freeze_commit != criteria_commit")

    # (2) each stamp is checkable: the two SHA-256 digests equal the live files (recompute),
    # and the commit/tree are real git objects of the expected type.  `absent` is disclosed.
    git_types = {}
    for name, rel in SHA256_STAMPS.items():
        value = live[name]
        recomputed = sha_file(root / rel)
        git_types[name] = {"value": value, "recomputed": recomputed, "kind": "sha256"}
        if value != recomputed:
            problems.append("%s %s != recomputed %s" % (name, str(value)[:16],
                                                        recomputed[:16]))
    for name, want_type in GIT_STAMPS.items():
        value = live[name]
        typ, rc = git_type(args.repo, value)
        git_types[name] = {"value": value, "type": typ, "rc": rc, "kind": "git"}
        if rc != 0 or typ != want_type:
            problems.append("%s %s does not resolve to a %s (rc=%d, type=%r)"
                            % (name, str(value)[:12], want_type, rc, typ))
    if live["freeze_tag_object"] != "absent":
        problems.append("freeze_tag_object is not absent")

    # (3) cross-representation and live-file consistency
    if freeze.get("freeze_commit") != fields.get("freeze_commit"):
        problems.append("freeze.json freeze_commit != freeze.txt freeze_commit")
    if (freeze.get("identity_model") or {}).get("freeze_tag_object") != "absent":
        problems.append("freeze.json identity_model.freeze_tag_object is not absent")
    if freeze.get("freeze_tag_object") != "absent":
        problems.append("freeze.json top-level freeze_tag_object is not absent")
    merged = freeze.get("merged_criteria") or {}
    if merged.get("sha256") != sha_file(root / "criteria.json") or \
            merged.get("lines") != identity(root / "criteria.json")["lines"] or \
            merged.get("bytes") != identity(root / "criteria.json")["bytes"]:
        problems.append("freeze.json merged_criteria != live criteria.json")
    pins_live = identity(root / "checks" / "check-pins.json")
    if ((freeze.get("identity") or {}).get("pins") or {}).get("sha256") != pins_live["sha256"]:
        problems.append("freeze.json identity.pins.sha256 != live pins")
    manifest_live = identity(root / "MANIFEST.sha256")
    if ((freeze.get("identity") or {}).get("manifest") or {}).get("sha256") != \
            manifest_live["sha256"]:
        problems.append("freeze.json identity.manifest.sha256 != live MANIFEST.sha256")
    for freeze_key, pin_key in (("epoch", "epoch"), ("revision", "revision"),
                                ("criteria_version", "criteria_version"),
                                ("criteria_revision", "criteria_revision")):
        if freeze.get(freeze_key) != pins["freeze_identity_expected"].get(pin_key):
            problems.append("freeze.json %s != pins.freeze_identity_expected.%s"
                            % (freeze_key, pin_key))

    # (4) clone + synthetic leg + unmodified checker (positive assertions)
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)
    clone = scratch / "repo"
    rc, _out, err = run(["git", "clone", "--shared", "--no-checkout", args.repo, str(clone)])
    if rc != 0:
        raise SystemExit("git clone failed: %s" % err.strip()[:400])
    commit = args.commit
    if not commit:
        rc, out, _err = git(args.repo, "rev-parse", "HEAD")
        commit = out.strip()
    rc, _out, err = git(clone, "checkout", "-q", commit)
    if rc != 0:
        raise SystemExit("git checkout %s failed: %s" % (commit, err.strip()[:400]))
    clone_root = clone / "docs" / "performance-review" / \
        "2026-11-06-r84-local-lease-revocation-decisive" / "rev11"
    clone_legs = clone_root / "legs"
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    leg_dir = synthetic_leg(clone_legs, stamp, now)
    positive, positive_report = run_checker(clone_root, clone_legs, args.r83_root,
                                            scratch / "v15-checker.json")
    for gate in VERDICT_GATES:
        if positive.get(gate) != "PASS":
            problems.append("positive: %s = %r (expected PASS)" % (gate, positive.get(gate)))

    # (5) negative control: reproduce revision 10's defect verbatim
    bad = scratch / "repo-bad"
    shutil.copytree(clone, bad, symlinks=True)
    bad_root = bad / "docs" / "performance-review" / \
        "2026-11-06-r84-local-lease-revocation-decisive" / "rev11"
    bad_txt = bad_root / "freeze.txt"
    payload = bad_txt.read_text(encoding="utf-8")
    marker = "freeze_tag_object=absent\n"
    negative_applied = False
    negative = {}
    if payload.count(marker) != 1:
        problems.append("negative control: expected exactly one %r line, found %d"
                        % (marker.strip(), payload.count(marker)))
    else:
        bad_txt.write_text(payload.replace(marker, "freeze_tag_object=absent（rule_3c\n", 1))
        negative_applied = True
        bad_stamp = frozen_identity(bad_root)
        rewrite_stamp(bad_root / "legs" / "v15-identity-probe", bad_stamp)
        negative, _negative_report = run_checker(bad_root, bad_root / "legs", args.r83_root,
                                                 scratch / "v15-checker-bad.json")
        if negative.get("G6.16") != "FAIL":
            problems.append("negative control: G6.16 = %r (expected FAIL)"
                            % negative.get("G6.16"))
        if negative.get("G6.13") == "PASS":
            problems.append("negative control: G6.13 unexpectedly PASS")

    result = {
        "tool": "V15 identity roundtrip",
        "package": str(root),
        "stamps": {name: {"freeze_txt": fields.get(name), "leglib": stamp.get(name),
                          "live": live.get(name)} for name in STAMP_NAMES},
        "git_types": git_types,
        "json_text": {
            "freeze_commit": freeze.get("freeze_commit") == fields.get("freeze_commit"),
            "merged_criteria": merged.get("sha256") == sha_file(root / "criteria.json"),
            "pins": ((freeze.get("identity") or {}).get("pins") or {}).get("sha256")
                    == pins_live["sha256"],
            "manifest": ((freeze.get("identity") or {}).get("manifest") or {}).get("sha256")
                    == manifest_live["sha256"],
        },
        "positive": {gate: positive.get(gate) for gate in VERDICT_GATES},
        "positive_report": str(scratch / "v15-checker.json"),
        "negative_control": {
            "applied": negative_applied,
            "gates": {gate: negative.get(gate) for gate in VERDICT_GATES},
            "report": str(scratch / "v15-checker-bad.json"),
        },
        "problems": problems,
        "status": "PASS" if not problems else "FAIL",
    }
    if args.json_out:
        pathlib.Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(args.json_out).write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("V15 %s" % result["status"])
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
