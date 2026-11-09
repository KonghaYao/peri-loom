#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Replay V2-V8 of protocol.md §9 against the revision-11 package (evidence only).

Every input is a frozen artefact (Gate 0-REAL records, the package itself, the revision-9
veto implementation) and every checker call is the unmodified revision-11 checker.  The
script writes nothing into the package: all copies live under /private/tmp.
"""

from __future__ import annotations

import base64
import json
import os
import pathlib
import random
import shutil
import subprocess
import sys

ROOT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else pathlib.Path(".").resolve()
REPO = pathlib.Path("/private/tmp/r84-construction/wt")
SCRATCH = pathlib.Path("/private/tmp/r84-rev11-v6")
DRYRUN = pathlib.Path("/private/tmp/r84-rev11-dryrun")
R83 = "/private/tmp/r83-construction/wt"

sys.path.insert(0, str(ROOT / "checks"))
sys.path.insert(0, str(ROOT / "legs" / "scripts"))
import check as checker                                              # noqa: E402
import second_impl                                                   # noqa: E402

results = []


def add(item, ok, detail):
    results.append({"item": item, "status": "PASS" if ok else "FAIL", "detail": detail})
    print("%s  %-4s %s" % ("PASS" if ok else "FAIL", item, detail))


def gate(body, codec):
    counts = checker.count_pipeline_entries(body, codec)
    return counts


def record(case):
    return json.loads((ROOT / "gate0" / "real-bodies" / "records" / ("G0-R%d.json" % case)).read_text())


def body_of(case):
    return base64.b64decode(record(case)["response_bytes_base64"])


def checker_status(pkg_root, legs_dir, freeze_dir, json_out):
    cmd = [sys.executable, "-B", str(pkg_root / "checks" / "check.py"),
           "--legs", str(legs_dir), "--criteria", str(pkg_root / "criteria.json"),
           "--r83-root", R83, "--freeze", str(freeze_dir / "freeze.json"),
           "--freeze-txt", str(freeze_dir / "freeze.txt"),
           "--json-out", str(json_out), "--quiet"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if not pathlib.Path(json_out).is_file():
        raise RuntimeError("checker wrote no JSON (rc=%d): %s / %s"
                           % (proc.returncode, proc.stdout[-300:], proc.stderr[-300:]))
    report = json.loads(pathlib.Path(json_out).read_text())
    statuses = {}
    for item in (report.get("static") or []) + (report.get("data") or []):
        statuses[item["id"]] = item.get("status")
    return statuses, proc


def main():
    # ---------------- V2: defect A on the real 312-byte reply ----------------
    body = body_of(1)
    counts = gate(body, "json")
    new = (counts["execute"], counts["close"], counts["error"], counts["total"])
    code = ("import base64,json\n"
            "from harness.issue28 import runner as R\n"
            "body=base64.b64decode(json.load(open(%r))['response_bytes_base64'])\n"
            "print(tuple(R.count_pipeline_entries(body)))\n"
            % str(ROOT / "gate0/real-bodies/records/G0-R1.json"))
    env = dict(os.environ, PYTHONPATH=str(REPO / "docs/performance-review/"
            "2026-11-06-r84-local-lease-revocation-decisive/rev9/legs/scripts"),
               PYTHONDONTWRITEBYTECODE="1")
    rev9_env = dict(env)
    old_out = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True,
                             env=rev9_env).stdout.strip()
    add("V2", new == (1, 1, 0, 2) and old_out == "(0, 0, 0, 0)",
        "real 312 B body: rev9=%s rev11=%s expected_counts=%r"
        % (old_out, new, record(1)["expected_counts"]))

    # ---------------- V3: A' deletion detection ----------------
    exp = {"request_entries": 2, "close": 1, "error": 0}
    base = {"phase": "timed", "outcome": "ok", "request_entries": 2,
            "response_execute_entries": 1, "response_close_entries": 1,
            "response_error_entries": 0, "response_total_entries": 2}
    deleted = dict(base, response_execute_entries=0, response_total_entries=1)
    intact_v, intact_p = checker.entry_accounting_verdict(dict(base), exp, "f1")
    del_v, del_p = checker.entry_accounting_verdict(dict(deleted), exp, "f1")
    bypass = dict(base, request_entries=1, response_total_entries=1,
                  response_execute_entries=1, response_close_entries=0)
    by_v, by_p = checker.entry_accounting_verdict(dict(bypass), exp, "f1")
    add("V3", intact_v == "ok" and del_v == "fail" and by_v == "fail",
        "intact=%s deleted=%s(%d problems) bypass=%s" % (intact_v, del_v, len(del_p), by_v))

    # ---------------- V4: defect B differential (10,000 random cases) ----------------
    from harness.issue28.runner import Measurement                       # noqa: E402

    def measurement(masked):
        return Measurement(scenario="F1.select-1", protocol="json-pipeline", kind="read",
                           phase="timed", round_index=1, sample_index=1, status=200,
                           duration_ms=1.0, ttfb_ms=0.4, request_bytes=102, response_bytes=1,
                           rows=1, rows_read=1, rows_written=0, affected_row_count=0,
                           query_ms=None, outcome="ok", response_masked_sha256=masked)

    rnd = random.Random(20261109)
    differences = 0
    exceptions = 0
    for _ in range(10000):
        prior = [{"response_masked_sha256": rnd.choice([None, "a", "b", "c"])}
                 for _ in range(rnd.randint(0, 4))]
        masked = rnd.choice([None, "a", "b", "c"])
        old = any(r.get("response_masked_sha256") not in (None, masked) for r in prior)
        try:
            new = any(m.response_masked_sha256 not in (None, masked)
                      for m in [measurement(p["response_masked_sha256"]) for p in prior])
        except Exception:                                                # noqa: BLE001
            exceptions += 1
            new = None
        if old != new:
            differences += 1
    old_on_measurement = None
    try:
        any(m.get("response_masked_sha256") for m in [measurement("a")])
    except AttributeError as error:
        old_on_measurement = str(error)
    add("V4", differences == 0 and exceptions == 0 and old_on_measurement,
        "10,000 random cases: 0 differences, 0 exceptions; old dict predicate on Measurement "
        "raises AttributeError (%s)" % (old_on_measurement or "none"))

    # ---------------- V5: defect C ruling + N05-N07 ----------------
    criteria = json.loads((ROOT / "criteria.json").read_text())
    rule = criteria["performance"]["preregistration_v84"]["rule_3a_leg_stamp"]
    legrun = (ROOT / "legs/scripts/legrun.py").read_text()
    campaign = (ROOT / "legs/scripts/r84_campaign.py").read_text()
    negatives = json.loads((ROOT / "dry-run/negative-controls.json").read_text())
    by_control = {c["control"]: c for c in negatives["controls"]}
    rule_ok = all(token in rule for token in
                  ("leg.txt", "meta.json", "criteria_sha256", "criteria_commit",
                   "freeze_tree", "protocol_sha256", "freeze_tag_object"))
    prod_ok = ("leglib.frozen_identity()" in legrun and
               all(token in legrun for token in ("criteria_sha256", "criteria_commit",
                                                 "freeze_tree", "protocol_sha256",
                                                 "freeze_tag_object")) and
               'meta.get("stamp")' in campaign)
    n_ok = all(by_control[c]["check_status"] == "FAIL" for c in ("N05", "N06", "N07"))
    add("V5", rule_ok and prod_ok and n_ok,
        "rule_3a names both locations and the five stamps; producer writes both; "
        "N05/N06/N07 all G6.6 FAIL")

    # ---------------- V6: defect D (LEDGER) ----------------
    #
    # G1.12 reads the *package* legs/LEDGER.jsonl (append_only_files), while G6.8/G6.17 read
    # the ledger of the --legs directory.  So the legal/broken append cases run against a
    # package copy, and the history-rewrite case runs against a dry-run copy.
    if SCRATCH.exists():
        shutil.rmtree(SCRATCH)
    SCRATCH.mkdir(parents=True)
    dry_status, _ = checker_status(ROOT, DRYRUN / "legs", DRYRUN / "identity",
                                   SCRATCH / "v6-baseline.json")
    legal = {"leg_id": "simulated-legal-append", "scenario": "F1.select-1",
             "protocol": "json-pipeline", "arm": "C", "round": 1, "index": 1,
             "start_utc": None, "end_utc": None, "raw_sha256": None,
             "soak_raw_sha256": None}
    pkgcopy = SCRATCH / "pkgcopy"
    shutil.copytree(ROOT, pkgcopy, symlinks=True)
    with open(pkgcopy / "legs/LEDGER.jsonl", "a", encoding="utf-8") as handle:
        handle.write(json.dumps(legal) + "\n")
    append_status, _ = checker_status(pkgcopy, DRYRUN / "legs", DRYRUN / "identity",
                                      SCRATCH / "v6-append.json")
    pkgbroken = SCRATCH / "pkgcopy-broken"
    shutil.copytree(ROOT, pkgbroken, symlinks=True)
    with open(pkgbroken / "legs/LEDGER.jsonl", "a", encoding="utf-8") as handle:
        handle.write('{"leg_id":"broken"\n')
    broken_status, _ = checker_status(pkgbroken, DRYRUN / "legs", DRYRUN / "identity",
                                      SCRATCH / "v6-broken.json")

    rewrite = SCRATCH / "dryrun-rewrite"
    shutil.copytree(DRYRUN, rewrite, symlinks=True)
    ledger = rewrite / "legs/LEDGER.jsonl"
    lines = ledger.read_text().splitlines()
    row = json.loads(lines[2])
    row["raw_sha256"] = "0" * 64
    lines[2] = json.dumps(row)
    ledger.write_text("\n".join(lines) + "\n")
    git_env = dict(os.environ, GIT_AUTHOR_NAME="v6", GIT_AUTHOR_EMAIL="v6@example.invalid",
                   GIT_COMMITTER_NAME="v6", GIT_COMMITTER_EMAIL="v6@example.invalid")
    subprocess.run(["git", "-C", str(rewrite), "add", "legs/LEDGER.jsonl"], check=True,
                   env=git_env)
    subprocess.run(["git", "-C", str(rewrite), "commit", "-q", "-m",
                    "tamper: rewrite ledger line 3"], check=True, env=git_env)
    rewrite_status, _ = checker_status(ROOT, rewrite / "legs", rewrite / "identity",
                                       SCRATCH / "v6-rewrite.json")

    selfcheck = subprocess.run([sys.executable, "-B",
                                str(pkgcopy / "scripts" / "selfcheck.py")],
                               capture_output=True, text=True,
                               env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    add("V6", dry_status.get("G1.12") == "PASS" and dry_status.get("G6.17") == "PASS"
        and append_status.get("G1.12") == "PASS" and broken_status.get("G1.12") == "FAIL"
        and rewrite_status.get("G6.17") == "FAIL" and "PASS   S3" in selfcheck.stdout
        and "PASS   S12" in selfcheck.stdout,
        "baseline G1.12/G6.17 PASS; +1 legal line G1.12 PASS; broken line G1.12 FAIL; "
        "rewritten line G6.17 FAIL; package copy + LEDGER append: S3/S12 PASS")

    # ---------------- V7: defect E/F on the real 40-byte protobuf body ----------------
    proto = body_of(2)
    pcounts = gate(proto, "protobuf")
    pnew = (pcounts["execute"], pcounts["close"], pcounts["error"], pcounts["total"])
    from harness.issue28.hrana import mask_response as driver_mask    # noqa: E402
    _dmasked, dspans, dkeys = driver_mask(proto, "protobuf")
    _cmasked, cspans = checker.mask_proto_body(proto)
    ckeys = [s[0] for s in cspans]
    oracle_sha, oracle_spans = second_impl.masked_sha256_proto(proto)
    oracle_keys = ["field-8-fixed64"] if oracle_spans == 1 else []
    rev9_code = ("import base64,json\n"
                 "from harness.issue28 import runner as R\n"
                 "body=base64.b64decode(json.load(open(%r))['response_bytes_base64'])\n"
                 "print(tuple(R._mask_protobuf(body)[2]))\n"
                 % str(ROOT / "gate0/real-bodies/records/G0-R2.json"))
    rev9_keys = subprocess.run([sys.executable, "-B", "-c", rev9_code], capture_output=True,
                               text=True, env=rev9_env).stdout.strip()
    trunc = proto[:-1]
    trunc_ok = True
    for func in (lambda b: checker.count_pipeline_entries(b, "protobuf"),
                 lambda b: checker.mask_proto_body(b),
                 lambda b: second_impl.masked_sha256_proto(b)):
        try:
            func(trunc)
            trunc_ok = False
        except Exception:                                                # noqa: BLE001
            pass
    add("V7", pnew == (1, 1, 0, 2) and dkeys == ckeys == oracle_keys == ["field-8-fixed64"]
        and rev9_keys == "()" and trunc_ok,
        "40 B body counts=%r; driver/checker/oracle spans=%r/%r/%r; rev9=%s; "
        "truncated body raises in all three" % (pnew, dkeys, ckeys, oracle_keys, rev9_keys))

    # ---------------- V8: defect G (cursor structural step count) ----------------
    r6 = record(6)
    head = base64.b64decode(r6["response_head_base64"])
    from harness.issue28.hrana import count_cursor_steps                # noqa: E402
    # the stored head/tail are 2 KiB slices; keep the complete JSON frames only
    complete = []
    for line in head.splitlines():
        try:
            json.loads(line)
        except ValueError:
            continue
        complete.append(line)
    steps = count_cursor_steps(b"\n".join(complete) + b"\n", "json")
    intact_rec = {"record_type": "cursor_timed", "phase": "timed", "outcome": "ok",
                  "response_step_count": 1, "request_steps": 1, "rows": 8625,
                  "request_entries": 2, "response_mask_span_keys": ["baton"],
                  "response_mask_span_count": 1, "__leg": "h1", "__key": "H1.content-20mb|json-cursor"}
    no_step = dict(intact_rec, response_step_count=0)
    extra_step = dict(intact_rec, response_step_count=2)
    invented = dict(intact_rec, response_mask_span_keys=["baton", "query_duration_ms"],
                    response_mask_span_count=2)
    zero_rows = dict(intact_rec, rows=0)
    problems = {
        "intact": checker._mask_occurrence_problems(dict(intact_rec), None),
        "step_deleted": checker._mask_occurrence_problems(dict(no_step), None),
        "step_duplicated": checker._mask_occurrence_problems(dict(extra_step), None),
        "invented_duration": checker._mask_occurrence_problems(dict(invented), None),
        "zero_rows": checker._mask_occurrence_problems(dict(zero_rows), None),
    }
    add("V8", steps.get("steps") == r6["cursor_frames"]["steps"] == 1
        and r6["cursor_frames"]["rows"] == 8625
        and not problems["intact"] and problems["step_deleted"] and problems["step_duplicated"]
        and problems["invented_duration"] and problems["zero_rows"],
        "G0-R6 head: steps=%r rows=%r; intact=%d problems, deleted/duplicated/invented/"
        "zero-rows each >=1" % (steps, r6["cursor_frames"]["rows"],
                                len(problems["intact"])))

    out = {"items": results, "status": "PASS" if all(r["status"] == "PASS" for r in results)
           else "FAIL"}
    (SCRATCH / "v2_v8.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print("V2-V8 %s (%d/%d)" % (out["status"],
                                sum(1 for r in results if r["status"] == "PASS"), len(results)))
    return 0 if out["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
