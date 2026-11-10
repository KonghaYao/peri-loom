#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write the revision-12 identity files in the only order that has no fixed point.

Revision 12 is an *instrument* revision: ``criteria.json`` stays byte-identical to
revision 10 (``f0fa8cf8…``) and ``thresholds.json`` to ``bf17e9a5…``; what changes is the
checker (the rev12 instrument fix, whose last three corrections are the ones the design
labels "prototype delta 3 hunk / +12 / −6") plus the epoch-bound documents and identity
files.

The two-commit model (H-2, inherited from revision 11) is unchanged:

    check-pins.json   pins every content file and the *expected* values of the freeze fields;
    freeze.json       pins check-pins.json and MANIFEST.sha256 by sha256;
    G1.11             verifies both halves.

Stages (design §2.1 / §11.3(C))
-------------------------------
``--stage pins``      (before the content commit) write checks/check-pins.json
``--stage manifest``  (after the content commit) write MANIFEST.sha256
``--stage finalize``  (after the package commit) write freeze.json / freeze.txt and re-run
                      ``--stage manifest`` so the manifest covers the new freeze.txt row
``--stage check``     re-derive everything and print a verdict without writing

The pin count is always computed from the live files (never hand-written); ``--stage pins``
fails if a listed file is missing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # .../rev12
EPOCH = "r84-rev12"
REVISION = 12
CRITERIA_VERSION = "r84-v10"
CRITERIA_REVISION = 10
BASE_COMMIT = "ea63e9f69ba07458cdf150b1dc1c967faf1c61de"
CANDIDATE_COMMIT = "e5607b143ec2101628c7972a680a6362c9869965"
CANDIDATE_PARENT = "5f811433645010a352444c1101f255721a873c5e"
BRANCH = "round/r84-construction"

# Everything the checker (G1.x) may pin.  ``legs/LEDGER.jsonl`` is append-only evidence and
# is deliberately *not* a frozen file (G1.12 / G6.17); campaign legs are not rows either.
FROZEN_FILES = [
    "criteria.json",
    "thresholds.json",
    "checks/thresholds.json",
    "checks/check.py",
    "checks/second_impl.py",
    "checks/README.md",
    "r84-criteria-rev10.md",
    "protocol.md",
    "gate0.md",
    "adversarial.md",
    "README.md",
    "H-decisions.md",
    "legs/plan.txt",
    "legs/drivers.sha256",
    "legs/_prior-epoch-r84-rev8/MANIFEST.sha256",
    "legs/_prior-epoch-r84-rev9/MANIFEST.sha256",
    "gate0/real-bodies/manifest.json",
    "gate0/real-bodies/INHERITANCE.json",
    "design/r84-rev10-criteria-design.md",
    "design/r84-rev11-identity-fix-design.md",
    "design/r84-rev12-instrument-fix-design.md",
    "EPOCH-TERMINATION-rev10.md",
    "scripts/make_rev12_freeze.py",
    "scripts/selfcheck.py",
    "legs/scripts/aggregate.py",
    "legs/scripts/check_invariants.py",
    "legs/scripts/leglib.py",
    "legs/scripts/legrun.py",
    "legs/scripts/plan.py",
    "legs/scripts/r84_campaign.py",
    "legs/scripts/resource_check.py",
    "legs/scripts/run_campaign.sh",
    "legs/scripts/harness/issue28/__init__.py",
    "legs/scripts/harness/issue28/contract.py",
    "legs/scripts/harness/issue28/fixture.py",
    "legs/scripts/harness/issue28/hrana.py",
    "legs/scripts/harness/issue28/report.py",
    "legs/scripts/harness/issue28/run.py",
    "legs/scripts/harness/issue28/runner.py",
    # rev12 additions (design section 11.3.B)
    "checks/fixtures/inject_rev12.py",
    "checks/fixtures/make_campaign_rev12.py",
    "checks/dryrun-expectations.json",
    "legs/scripts/aggregate_selfcheck.py",
    "legs/scripts/gate0_x1.py",
    "legs/scripts/gate0_b1.py",
    "legs/scripts/tests/test_producer.py",
    "legs/scripts/tests/fixtures/real-leg-schema.json",
    "gate0/x1/manifest.json",
    "gate0/b1/manifest.json",
    "replay-expectations.json",
]

APPEND_ONLY = {
    "legs/LEDGER.jsonl": {
        "baseline_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "baseline_lines": 0,
        "baseline_bytes": 0,
        "rule": "append-only campaign evidence: the frozen prefix must never change, one "
                "r84-leg commit appends exactly one line (protocol.md §7)",
        "anchors": ["G1.12", "G6.8", "G6.9", "G6.10", "G6.11", "G6.17"],
        "not_a_driver": "revision 9 froze this file at 0 bytes inside frozen_files, so the "
                        "first legal append failed G1.9; it is no longer a driver and no "
                        "longer a frozen file",
    }
}

SUPERSEDES = {
    "revision": 11,
    "epoch": "r84-rev11",
    "criteria_sha256": "f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff",
    "freeze_txt_sha256": "2bdbda18c3e4a83fee3ffbc7e91af06db24478053164a35f223c917adf9966ef",
    "freeze_json_sha256": "f86c740df9fde2352612d1005b180c449a93c1d4f9231732bf371cc73338008d",
    "freeze_commit": "7f27eb95943efdfb8ec84ac9c1cb8b28a84a63d1",
    "package_commit": "8da441ff68ef8ff67c11781dadcb93302d3e05a2",
    "finalize_commit": "9adaf113",
    "measurement_legs": 0,
    "verdict": "NO_VERDICT",
    "verdict_document": "round-r84-rev11-verdict.md",
    "note": "rev11 was terminated without a verdict (round-r84-rev11-verdict.md: the 84 legs "
            "ran but the instrument could not produce a merge decision); zero measurement "
            "data is inherited and rev11/ stays byte-untouched",
}

SKIP_DIRS = {"__pycache__", ".git"}


def sha_bytes(payload):
    return hashlib.sha256(payload).hexdigest()


def identity(path):
    payload = open(path, "rb").read()
    return {"sha256": sha_bytes(payload),
            "lines": len(payload.decode("utf-8", "surrogateescape").splitlines()),
            "bytes": len(payload)}


def write_json(path, payload):
    open(path, "w", encoding="utf-8").write(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def walk(relative="."):
    base = os.path.join(ROOT, relative)
    for name in sorted(os.listdir(base)):
        if name in SKIP_DIRS:
            continue
        path = os.path.join(base, name)
        rel = os.path.relpath(path, ROOT)
        if os.path.isdir(path):
            for item in walk(rel):
                yield item
        else:
            yield rel


def manifest_covers(rel):
    if rel in ("MANIFEST.sha256", "freeze.json"):
        return False
    if rel.startswith("legs/") and not (
            rel in ("legs/plan.txt", "legs/drivers.sha256")
            or rel.startswith("legs/scripts/")
            or rel.startswith("legs/_prior-epoch-")):
        return False
    return True


def git(*args):
    proc = subprocess.run(["git", "-C", os.path.dirname(ROOT), "--no-pager"] + list(args),
                          capture_output=True, text=True)
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def rev11_pins():
    path = os.path.join(ROOT, "..", "rev11", "checks", "check-pins.json")
    return json.load(open(path, encoding="utf-8"))


def stage_pins(args):
    files = {}
    for rel in FROZEN_FILES:
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            raise SystemExit("missing frozen file %s" % rel)
        files[rel] = identity(path)
    criteria = json.load(open(os.path.join(ROOT, "criteria.json"), encoding="utf-8"))
    predecessor = rev11_pins()
    if files["criteria.json"]["sha256"] != predecessor["criteria"]["sha256"]:
        raise SystemExit("criteria.json is not byte-identical to revision 10")
    if files["thresholds.json"]["sha256"] != predecessor["thresholds"]["sha256"]:
        raise SystemExit("thresholds.json is not byte-identical to revision 11")
    if criteria["revision_10"]["revision"] != CRITERIA_REVISION:
        raise SystemExit("criteria revision_10.revision != %d" % CRITERIA_REVISION)

    sys.path.insert(0, os.path.join(ROOT, "checks"))
    import check as checker                                            # noqa: E402
    delta_text = open(os.path.join(ROOT, "r84-criteria-rev10.md"), encoding="utf-8").read()
    appendix, block = checker._load_appendix_c(delta_text)
    inline = checker._load_inline_thresholds(delta_text)
    pinned_thresholds = json.load(open(os.path.join(ROOT, "checks/thresholds.json"),
                                       encoding="utf-8"))["thresholds"]
    appendix_pin = {
        "path": "r84-criteria-rev10.md",
        "sha256": files["r84-criteria-rev10.md"]["sha256"],
        "selector": "single ```json fenced block whose top-level keys include "
                    "'post_merge_assertions'",
        "block_sha256": sha_bytes(block.encode("utf-8")),
        "operations": len(appendix["operations"]),
        "post_merge_assertions": len(appendix["post_merge_assertions"]),
        "assertion_ids": [item.get("id") for item in appendix["post_merge_assertions"]],
        "assertions_sha256": checker.canonical_sha256(appendix["post_merge_assertions"]),
        "inline_thresholds_sha256": checker.canonical_sha256(inline),
        "inline_thresholds_equals_pin": inline == pinned_thresholds,
    }
    # the criteria prefix (revision-9 bytes above the root's closing brace) is derived live
    raw = open(os.path.join(ROOT, "criteria.json"), "rb").read()
    lines = raw.splitlines(keepends=True)
    if not lines[-1].strip() == b"}":
        raise SystemExit("criteria.json does not end with the root closing brace")
    # The revision-9 file is everything *above* the comma that introduces the appended
    # ``"revision_10"`` key: that is the frozen prefix (7,263 lines / 424,455 B / cf1eb46a).
    rev10_at = next((i for i, line in enumerate(lines)
                     if line.lstrip().startswith(b'"revision_10":')), None)
    if rev10_at is None or rev10_at < 2:
        raise SystemExit("criteria.json has no top-level revision_10 key")
    cut = rev10_at - 1
    while cut > 0 and lines[cut].strip() not in (b",",):
        cut -= 1
    if cut <= 0:
        raise SystemExit("cannot locate the comma before revision_10")
    prefix_bytes = b"".join(lines[:cut])
    prefix = {"lines": len(prefix_bytes.decode("utf-8").splitlines()),
              "bytes": len(prefix_bytes),
              "sha256": sha_bytes(prefix_bytes),
              "rule": "everything above the root's closing brace is the frozen revision-9 "
                      "file; only the final brace line changed"}

    pinned = {
        "schema": "r84-check-pins-v2",
        "revision": REVISION,
        "epoch": EPOCH,
        "thresholds": {"path": "checks/thresholds.json",
                       **{k: files["checks/thresholds.json"][k]
                          for k in ("sha256", "lines", "bytes")}},
        "criteria": {"path": "criteria.json",
                     "sha256": files["criteria.json"]["sha256"],
                     "lines": files["criteria.json"]["lines"],
                     "bytes": files["criteria.json"]["bytes"],
                     "prefix": prefix},
        "second_impl": {"path": "checks/second_impl.py",
                        "sha256": files["checks/second_impl.py"]["sha256"],
                        "lines": files["checks/second_impl.py"]["lines"],
                        "bytes": files["checks/second_impl.py"]["bytes"]},
        "freeze_identity_expected": {
            "epoch": EPOCH,
            "criteria_version": CRITERIA_VERSION,
            "revision": REVISION,
            "criteria_revision": CRITERIA_REVISION,
            "frozen_before_any_leg_of_epoch": True,
            "frozen_before_any_r84_leg": False,
            "measurement_legs_at_freeze": 0,
            "measurement_legs_at_freeze_prior_epochs": 47,
            "prior_epoch_archives": [
                {"epoch": "r84-rev8", "legs": 35,
                 "manifest": "legs/_prior-epoch-r84-rev8/MANIFEST.sha256"},
                {"epoch": "r84-rev9", "legs": 12, "incomplete_legs": 1,
                 "manifest": "legs/_prior-epoch-r84-rev9/MANIFEST.sha256"},
            ],
            "merged_criteria": {"sha256": files["criteria.json"]["sha256"],
                                "lines": files["criteria.json"]["lines"],
                                "bytes": files["criteria.json"]["bytes"]},
            "thresholds": {"sha256": files["checks/thresholds.json"]["sha256"],
                           "lines": files["checks/thresholds.json"]["lines"],
                           "bytes": files["checks/thresholds.json"]["bytes"]},
            "freeze_tag_object": "absent",
            "identity_model": "content_commit + package_commit, no git tag",
        },
        "r83_criteria": predecessor["r83_criteria"],
        "frozen_files": files,
        "append_only_files": APPEND_ONLY,
        "appendix_c": appendix_pin,
        "legacy_expectations": predecessor["legacy_expectations"],
        "owner_rulings": predecessor.get("owner_rulings"),
        "legacy_source": predecessor.get("legacy_source"),
        "candidate": {
            "commit": CANDIDATE_COMMIT,
            "parent": CANDIDATE_PARENT,
            "must_remain_untouched": True,
        },
    }
    write_json(os.path.join(ROOT, "checks/check-pins.json"), pinned)
    print("pins written: %d frozen files, %d append-only"
          % (len(files), len(APPEND_ONLY)))
    return 0


def stage_manifest(args):
    paths = [rel for rel in walk(".") if manifest_covers(rel)]
    lines = ["# r84 revision 12 package manifest",
             "# covers every frozen file except MANIFEST.sha256 itself and freeze.json",
             "# (freeze.json records this file's sha256, so it cannot be one of its own rows;",
             "#  the identity pair is covered by the commit and by selfcheck S2/S3/S12),",
             "# legs/scripts/** (the drivers the campaign actually executes) are covered;",
             "# legs/LEDGER.jsonl is append-only evidence (G1.12/G6.8/G6.17), not a manifest row,",
             "# and legs/<leg_id>/** campaign evidence is outside this manifest by design",
             "# format: sha256  lines  bytes  path"]
    for rel in sorted(paths):
        ident = identity(os.path.join(ROOT, rel))
        lines.append("%s  %d  %d  %s" % (ident["sha256"], ident["lines"], ident["bytes"], rel))
    text = "\n".join(lines) + "\n"
    open(os.path.join(ROOT, "MANIFEST.sha256"), "w", encoding="utf-8").write(text)
    print("manifest written: %d files, %d bytes, sha256 %s"
          % (len(paths), len(text.encode()), sha_bytes(text.encode())))
    return 0


def parse_freeze_txt(text):
    fields = {}
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if "=" not in line or ":" in line.split("=", 1)[0]:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        if " " in name:          # human-readable rows, same rule as check._freeze_txt_fields
            continue
        fields[name] = value.strip()
    return fields


def render_freeze_txt(freeze, pins):
    prefix = pins["criteria"]["prefix"]
    files = pins["frozen_files"]
    dryrun = json.load(open(os.path.join(ROOT, "dry-run/acceptance.json"), encoding="utf-8"))
    rows = [
        "r84 判据冻结清单（epoch %s；criteria revision %d）" % (EPOCH, CRITERIA_REVISION),
        "# 机器块：每个 name=value 行一个 token；注释只用 # 行或 key: value 行。",
        "title: 本地租约撤销的决策关键子集（rev12 仪器最小修复轮；判据文本逐字节等于 rev10）",
        "kind: 仪器修订轮（无阈值/样本量/统计口径/腿序变更；criteria.json 逐字节等于 rev10）",
        "round=r84",
        "epoch=%s" % EPOCH,
        "revision=%d" % REVISION,
        "criteria_revision=%d" % CRITERIA_REVISION,
        "criteria_version=%s" % CRITERIA_VERSION,
        "branch=%s" % BRANCH,
        "base_commit=%s" % BASE_COMMIT,
        "candidate_commit=%s" % CANDIDATE_COMMIT,
        "candidate_parent=%s" % CANDIDATE_PARENT,
        "supersedes_revision=%d" % SUPERSEDES["revision"],
        "supersedes_freeze_sha256=%s" % SUPERSEDES["freeze_txt_sha256"],
        "supersedes_freeze_commit=%s" % SUPERSEDES["freeze_commit"],
        "supersedes_package_commit=%s" % SUPERSEDES["package_commit"],
        "supersedes_finalize_commit=%s" % SUPERSEDES["finalize_commit"],
        "supersedes_measurement_legs=%d" % SUPERSEDES["measurement_legs"],
        "# revision_reason: rev11 的 84 腿 campaign 未产出可合入判决；rev12 只修仪器（checker 的"
        " 判决可得性与槽位类型判据），判据逐字节不变；Gate 0-REAL 按 R1 继承 rev10。",
        "frozen_at_utc=%s" % freeze["frozen_at_utc"],
        "freeze_commit=%s" % freeze["freeze_commit"],
        "package_commit=%s" % freeze["package_commit"],
        "identity_model=content_commit+package_commit",
        "freeze_tag_object=absent",
        "criteria_sha256=%s" % pins["criteria"]["sha256"],
        "criteria_commit=%s" % freeze["freeze_commit"],
        "freeze_tree=%s" % freeze["identity_model"]["freeze_tree"],
        "protocol_sha256=%s" % files["protocol.md"]["sha256"],
        "frozen_before_any_leg_of_epoch=true",
        "frozen_before_any_r84_leg=false",
        "measurement_legs_at_freeze=0",
        "measurement_legs_at_freeze_prior_epochs=47",
        "campaign_legs=84",
        "criteria_lines=%d" % pins["criteria"]["lines"],
        "criteria_bytes=%d" % pins["criteria"]["bytes"],
        "criteria_prefix_lines=%d" % prefix["lines"],
        "criteria_prefix_bytes=%d" % prefix["bytes"],
        "criteria_prefix_sha256=%s" % prefix["sha256"],
        "prior_epoch_manifest_rev8=legs/_prior-epoch-r84-rev8/MANIFEST.sha256",
        "prior_epoch_manifest_rev8_sha256=%s"
        % files["legs/_prior-epoch-r84-rev8/MANIFEST.sha256"]["sha256"],
        "prior_epoch_manifest_rev8_legs=35",
        "prior_epoch_manifest_rev9=legs/_prior-epoch-r84-rev9/MANIFEST.sha256",
        "prior_epoch_manifest_rev9_sha256=%s"
        % files["legs/_prior-epoch-r84-rev9/MANIFEST.sha256"]["sha256"],
        "prior_epoch_manifest_rev9_legs=12",
        "prior_epoch_manifest_rev9_incomplete=1",
        "legs_LEDGER_rows_at_freeze=0",
        "ledger_append_only=true",
        "drivers_path=legs/drivers.sha256",
        "drivers_sha256=%s" % files["legs/drivers.sha256"]["sha256"],
        "drivers_lines=%d" % files["legs/drivers.sha256"]["lines"],
        "drivers_bytes=%d" % files["legs/drivers.sha256"]["bytes"],
        "harness_path=legs/scripts/harness/issue28/",
        "harness_identical=7/7",
        "candidate_changed=false",
        "gate0_real_bodies=PASS",
        "gate0_cases=6",
        "gate0_manifest_sha256=%s" % files["gate0/real-bodies/manifest.json"]["sha256"],
        "gate0_real_source_epoch=r84-rev10",
        "gate0_real_source_package_commit=ed9695f4fc28f7824430f21f405dcbcb7bb852f7",
        "gate0_real_inheritance=gate0/real-bodies/INHERITANCE.json",
        "gate0_dryrun=%s" % dryrun.get("status"),
        "gate0_dryrun_verdict=%s" % dryrun.get("verdict"),
        "gate0_dryrun_merge_allowed=%s" % str(bool(dryrun.get("merge_allowed"))).lower(),
        "gate0_dryrun_legs=%d" % int(dryrun.get("legs") or 0),
        "gate0_dryrun_gates=%s" % (dryrun.get("gates") or "").split()[0],
        "gate0_dryrun_np_instrument=%d" % int(dryrun.get("np_instrument") or 0),
        "gate0_is_measurement_leg=false",
        "revision_11_unchanged=true",
        "revision_11_measurement_legs=0",
        "checks_pins=checks/check-pins.json",
        # manifest / check-pins 的 sha 不写进本文件：freeze.txt 是 MANIFEST 的一行，
        # 任何写进这里的 manifest sha 都会形成一个没有不动点的自指（见 freeze.json.identity）
        "manifest=MANIFEST.sha256",
        "checker_sha256=%s" % files["checks/check.py"]["sha256"],
        "second_impl_sha256=%s" % files["checks/second_impl.py"]["sha256"],
        "drivers_rows=%d" % len([l for l in open(
            os.path.join(ROOT, "legs/drivers.sha256"), encoding="utf-8")
            if re.match(r"^[0-9a-f]{64}", l)]),
        "",
        "--- 内容文件（sha256 / lines / bytes；一律现算，不抄写）---",
    ]
    for rel, ident in files.items():
        rows.append("%-44s sha256=%s lines=%d bytes=%d"
                    % (rel, ident["sha256"], ident["lines"], ident["bytes"]))
    rows += [
        "",
        "--- 说明 ---",
        "revision_11_unchanged: true（rev11 的字节在本轮零改动；rev11 无判决）",
        "revision_12_is_instrument_only: true（判据/阈值/样本量/统计/腿序/void/fail/NP 语义不变）",
        "",
        "--- 复现 ---",
    ]
    rows += ["  $ " + item for item in freeze["reproduction"]]
    rows.append("")
    return "\n".join(rows)


def build_freeze(args, pins):
    content = args.content_commit
    package = args.package_commit
    pref = rev11_pins()
    freeze_path = os.path.join(ROOT, "freeze.json")
    predecessor = json.load(open(os.path.join(ROOT, "..", "rev11", "freeze.json"),
                                 encoding="utf-8"))
    gate0_manifest = os.path.join(ROOT, "gate0/real-bodies/manifest.json")
    gate0 = json.load(open(gate0_manifest, encoding="utf-8"))
    dryrun = json.load(open(os.path.join(ROOT, "dry-run/acceptance.json"),
                            encoding="utf-8"))
    pins_ident = identity(os.path.join(ROOT, "checks/check-pins.json"))
    manifest_path = os.path.join(ROOT, "MANIFEST.sha256")
    manifest_ident = identity(manifest_path) if os.path.isfile(manifest_path) else {}
    rc, tree, err = git("rev-parse", content + "^{tree}")
    if rc != 0:
        raise SystemExit("cannot resolve the content tree: %s" % err)
    doc = {
        "schema_version": "r84-freeze-v2",
        "round": "R84",
        "criteria_version": CRITERIA_VERSION,
        "criteria_revision": CRITERIA_REVISION,
        "revision": REVISION,
        "epoch": EPOCH,
        "identity_frame": "package",
        "directory": "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12",
        "frozen_at_utc": args.frozen_at,
        "freeze_commit": content,
        "package_commit": package,
        "freeze_tag_object": "absent",
        "frozen_before_any_leg_of_epoch": True,
        "frozen_before_any_r84_leg": False,
        "measurement_legs_at_freeze": 0,
        "measurement_legs_at_freeze_prior_epochs": 47,
        "r84_measurement_data_in_repo": False,
        "r84_rev12_measurement_legs_in_repo": 0,
        "identity_model": {
            "model": "content_commit + package_commit (no git tag)",
            "content_commit": content,
            "package_commit": package,
            "freeze_tree": tree,
            "rule": "content_commit holds every frozen file except freeze.json, freeze.txt "
                    "and MANIFEST.sha256; package_commit adds exactly those three",
            "self_check": "git diff --name-only content_commit..package_commit == the three "
                          "paths",
            "freeze_tag_object": "absent",
        },
        "identity": {
            "pins": {"path": "checks/check-pins.json",
                     "sha256": pins_ident["sha256"],
                     "lines": pins_ident["lines"],
                     "bytes": pins_ident["bytes"]},
            "manifest": {"path": "MANIFEST.sha256",
                         "sha256": manifest_ident.get("sha256", "")},
            "package_commit_note": predecessor["identity"]["package_commit_note"],
            "manifest_excludes": ["MANIFEST.sha256", "freeze.json"],
            "manifest_excludes_reason": predecessor["identity"]["manifest_excludes_reason"],
        },
        "supersedes": SUPERSEDES,
        "prior_epoch_archives": [
            {"epoch": "r84-rev8", "legs": 35,
             "manifest": "legs/_prior-epoch-r84-rev8/MANIFEST.sha256"},
            {"epoch": "r84-rev9", "legs": 12, "incomplete_legs": 1,
             "manifest": "legs/_prior-epoch-r84-rev9/MANIFEST.sha256"},
        ],
        "inputs": predecessor["inputs"],
        "merged_criteria": {
            "sha256": pins["criteria"]["sha256"],
            "lines": pins["criteria"]["lines"],
            "bytes": pins["criteria"]["bytes"],
            "prefix": pins["criteria"]["prefix"],
            "serialization": "byte-identical copy of revision 10 (revision_10 remains the "
                             "last top-level key; no revision_12 appendix is appended)",
        },
        "thresholds_lineage": {
            "path": "checks/thresholds.json",
            "sha256": pins["thresholds"]["sha256"],
            "lines": pins["thresholds"]["lines"],
            "bytes": pins["thresholds"]["bytes"],
            "recorded_criteria_identity": pins["criteria"]["prefix"],
            "superseded_criteria_identities":
                predecessor["thresholds_lineage"]["superseded_criteria_identities"],
            "rule": "40 thresholds byte-identical; revision 12 copies criteria.json byte for "
                    "byte from revision 10 and moves no criteria line",
        },
        "checker": {
            "path": "checks/check.py",
            "sha256": pins["frozen_files"]["checks/check.py"]["sha256"],
            "lines": pins["frozen_files"]["checks/check.py"]["lines"],
            "bytes": pins["frozen_files"]["checks/check.py"]["bytes"],
            "second_impl": {
                "sha256": pins["frozen_files"]["checks/second_impl.py"]["sha256"],
                "lines": pins["frozen_files"]["checks/second_impl.py"]["lines"],
                "bytes": pins["frozen_files"]["checks/second_impl.py"]["bytes"],
            },
            "rev12_changes": [
                "instrument only: no criteria byte, threshold, sample size, leg order, "
                "void/fail/NP condition or expected value changed",
                "verdict availability: five arm_latency_metrics call sites degrade to the "
                "existing NOT_PROVEN/NP-INSTRUMENT branches; g3_data crash points hardened; "
                "module-level guards print the four verdict lines",
                "slot_layout_state is total and type-strict: slot_exhausted must be a bool, "
                "rerun_index must be an int (bool excluded); anything else lands on the "
                "existing third state and G2.17 FAIL",
                "soak block extracted as _x1s_soak_rounds (accumulator soak_lines); "
                "docstring says 'semantically identical', not byte-identical",
                "_guard_rows reports the collector failure without a reason string "
                "(reason=None); gate_mapping step (5) folds it as NP-INSTRUMENT",
            ],
            "lineage": {
                "base": "rev11/checks/check.py sha256 "
                        "05c1393634d060937a61a14e90a157a1bdec8db4fb75b4ad9518872db476d5f3",
                "delta_vs_base": "30 hunks / +431 / -89 (difflib by content)",
            },
        },
        "gate0": {
            "real_bodies": {
                "status": "PASS",
                "manifest": "gate0/real-bodies/manifest.json",
                "manifest_sha256": pins["frozen_files"]["gate0/real-bodies/manifest.json"]["sha256"],
                "cases": len(gate0.get("cases") or []),
                "mismatches": gate0.get("mismatches") or [],
                "binaries": gate0.get("binaries") or {},
                "inheritance": {
                    "declared_in": "gate0/real-bodies/INHERITANCE.json",
                    "source_epoch": "r84-rev10",
                    "source_package_commit": "ed9695f4fc28f7824430f21f405dcbcb7bb852f7",
                    "source_manifest_sha256":
                        "7830c33e3cf6bcbafb8861eba97587d79d7a9bfb87dab6990d1e18adb54e5370",
                    "byte_identical_to": "../rev10/gate0/real-bodies (cmp 7/7)",
                    "rationale": "inherited as parser-consistency input; rev12 does not "
                                 "change the parsing path",
                },
            },
            "dryrun": {
                "status": dryrun.get("status"),
                "checker_verdict": dryrun.get("verdict"),
                "merge_allowed": dryrun.get("merge_allowed"),
                "legs": dryrun.get("legs"),
                "gates": dryrun.get("gates"),
                "np_instrument": dryrun.get("np_instrument"),
                "negative_controls": dryrun.get("negative_controls"),
                "dataset_manifest": "dry-run/dataset-manifest.txt",
                "note": "pre-freeze draft identity; the post-freeze replay is V9's job",
            },
            "is_a_measurement_leg": False,
            "consumes_rerun_budget": False,
            "must_not_write": ["legs/<leg>", "legs/LEDGER.jsonl"],
        },
        "drivers": {
            "path": "legs/drivers.sha256",
            "sha256": pins["frozen_files"]["legs/drivers.sha256"]["sha256"],
            "source": {
                "repo": "/private/tmp/r84-construction/wt",
                "branch": BRANCH,
                "main_checkout_untouched": "/Users/kk/code/peri-loom (main == ea63e9f6, no "
                                            "file changed)",
                "path": "scripts/perf-reliability/issue28/",
                "vendored": "verbatim copy of the fixed source harness",
                "diff": [],
                "files": ["__init__.py", "contract.py", "fixture.py", "hrana.py",
                          "report.py", "run.py", "runner.py"],
                "local_only": ["leglib.py", "legrun.py", "plan.py", "r84_campaign.py",
                               "aggregate.py", "check_invariants.py",
                               "resource_check.py", "run_campaign.sh"],
                "local_only_reason": "the campaign wrappers do not exist in the source repo; "
                                     "they are revision-specific and carry only the epoch "
                                     "string and the instrument-failure latch",
            },
        },
        "reproduction": [
            "python3 -B rev12/checks/check.py --self-test --crosscheck --self-check-mutation "
            "--threshold-liveness --mutation-matrix-rev10 --legacy-r83 "
            "--r83-root /private/tmp/r83-construction/wt",
            "python3 -B rev12/checks/fixtures/make_campaign_rev12.py "
            "/private/tmp/r84-rev12-dryrun --force",
            "python3 -B rev12/checks/check.py --legs /private/tmp/r84-rev12-dryrun/legs "
            "--criteria rev12/criteria.json --r83-root /private/tmp/r83-construction/wt "
            "--freeze /private/tmp/r84-rev12-dryrun/identity/freeze.json "
            "--freeze-txt /private/tmp/r84-rev12-dryrun/identity/freeze.txt "
            "--json-out /private/tmp/r84-rev12-dryrun/checker.json",
            "python3 -B rev12/scripts/dryrun_accept.py "
            "/private/tmp/r84-rev12-dryrun/checker.json",
            "python3 -B rev12/checks/fixtures/inject_rev10.py "
            "/private/tmp/r84-rev12-dryrun --out /private/tmp/r84-rev12-neg "
            "--report /private/tmp/r84-rev12-neg-report",
            "python3 -B rev12/scripts/selfcheck.py",
            "python3 -B rev12/scripts/make_rev12_freeze.py --stage check",
        ],
    }
    write_json(freeze_path, doc)
    return doc


def stage_package(args):
    """Write the three identity files before the package commit exists.

    ``package_commit`` is the literal ``PENDING`` here; ``--stage finalize`` rewrites it with
    the real package commit and recomputes the manifest.  The package commit therefore already
    carries the three paths, and the finalize commit changes exactly the same three.
    """
    if not re.fullmatch(r"[0-9a-f]{40}", args.content_commit or ""):
        raise SystemExit("--content-commit must be the 40-hex content commit")
    rc, _out, err = git("cat-file", "-e", args.content_commit + "^{commit}")
    if rc != 0:
        raise SystemExit("content commit does not exist: %s" % err)
    pins = json.load(open(os.path.join(ROOT, "checks/check-pins.json"), encoding="utf-8"))
    if pins.get("epoch") != EPOCH or pins.get("revision") != REVISION:
        raise SystemExit("check-pins.json is not staged for %s/%d" % (EPOCH, REVISION))
    doc = build_freeze(args, pins)
    text = render_freeze_txt(doc, pins)
    open(os.path.join(ROOT, "freeze.txt"), "w", encoding="utf-8").write(text)
    stage_manifest(args)
    doc["identity"]["manifest"]["sha256"] = identity(
        os.path.join(ROOT, "MANIFEST.sha256"))["sha256"]
    write_json(os.path.join(ROOT, "freeze.json"), doc)
    stage_manifest(args)
    print("package staged with package_commit=PENDING; freeze.json %s"
          % identity(os.path.join(ROOT, "freeze.json"))["sha256"])
    return 0


def stage_finalize(args):
    for name in ("content_commit", "package_commit"):
        value = getattr(args, name)
        if not re.fullmatch(r"[0-9a-f]{40}", value or ""):
            raise SystemExit("--%s must be a 40-hex commit" % name.replace("_", "-"))
        rc, _out, err = git("cat-file", "-e", value + "^{commit}")
        if rc != 0:
            raise SystemExit("%s commit does not exist: %s" % (name, err))
    pins = json.load(open(os.path.join(ROOT, "checks/check-pins.json"), encoding="utf-8"))
    if pins.get("epoch") != EPOCH or pins.get("revision") != REVISION:
        raise SystemExit("check-pins.json is not staged for %s/%d" % (EPOCH, REVISION))
    doc = build_freeze(args, pins)
    text = render_freeze_txt(doc, pins)
    fields = parse_freeze_txt(text)
    intended = {
        "criteria_sha256": pins["criteria"]["sha256"],
        "criteria_commit": doc["freeze_commit"],
        "freeze_tree": doc["identity_model"]["freeze_tree"],
        "protocol_sha256": pins["frozen_files"]["protocol.md"]["sha256"],
        "freeze_tag_object": "absent",
    }
    for name, want in intended.items():
        if fields.get(name) != want:
            raise SystemExit("freeze.txt %s %r != intended %r" % (name, fields.get(name), want))
    for name, value in fields.items():
        if value != value.split()[0]:
            raise SystemExit("freeze.txt %s value is not a single token: %r" % (name, value))
    open(os.path.join(ROOT, "freeze.txt"), "w", encoding="utf-8").write(text)
    # freeze.txt is a manifest row -> recompute the manifest and re-pin its identity
    stage_manifest(args)
    doc["identity"]["manifest"]["sha256"] = identity(
        os.path.join(ROOT, "MANIFEST.sha256"))["sha256"]
    write_json(os.path.join(ROOT, "freeze.json"), doc)
    # the manifest must cover the final freeze.txt bytes; freeze.json itself is excluded
    stage_manifest(args)
    print("freeze.json %s" % identity(os.path.join(ROOT, "freeze.json"))["sha256"])
    print("freeze.txt %s" % identity(os.path.join(ROOT, "freeze.txt"))["sha256"])
    return 0


def stage_check(args):
    problems = []
    pins = json.load(open(os.path.join(ROOT, "checks/check-pins.json"), encoding="utf-8"))
    for rel, want in pins["frozen_files"].items():
        got = identity(os.path.join(ROOT, rel))
        if any(got[k] != want[k] for k in ("sha256", "lines", "bytes")):
            problems.append("%s drifted: %r" % (rel, got))
    freeze = json.load(open(os.path.join(ROOT, "freeze.json"), encoding="utf-8"))
    if freeze["identity"]["pins"]["sha256"] != identity(
            os.path.join(ROOT, "checks/check-pins.json"))["sha256"]:
        problems.append("freeze.json pins sha != live pins sha")
    if freeze["identity"]["manifest"]["sha256"] != identity(
            os.path.join(ROOT, "MANIFEST.sha256"))["sha256"]:
        problems.append("freeze.json manifest sha != live manifest sha")
    if freeze.get("freeze_tag_object") != "absent" or \
            (freeze.get("identity_model") or {}).get("freeze_tag_object") != "absent":
        problems.append("freeze.json freeze_tag_object is not the bare value absent")
    if not re.fullmatch(r"[0-9a-f]{40}", str(freeze.get("package_commit"))):
        problems.append("freeze.json package_commit is not a commit")
    # manifest self-check
    ok = bad = 0
    for line in open(os.path.join(ROOT, "MANIFEST.sha256"), encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^([0-9a-f]{64})  (\d+)  (\d+)  (\S.*)$", line)
        if not match:
            problems.append("unparsable manifest row: %s" % line[:60])
            continue
        digest, lines, size, rel = match.groups()
        got = identity(os.path.join(ROOT, rel))
        if (got["sha256"], got["lines"], got["bytes"]) != (digest, int(lines), int(size)):
            bad += 1
        else:
            ok += 1
    print("MANIFEST ok=%d bad=%d" % (ok, bad))
    if bad:
        problems.append("MANIFEST has %d bad row(s)" % bad)
    selfcheck = subprocess.run([sys.executable, "-B",
                                os.path.join(ROOT, "scripts", "selfcheck.py")],
                               cwd=ROOT, capture_output=True, text=True,
                               env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    print(selfcheck.stdout.strip())
    if selfcheck.returncode != 0:
        problems.append("selfcheck failed")
    print("SELFCHECK %s" % ("PASS" if not problems else "FAIL"))
    for problem in problems[:8]:
        print("  " + problem)
    return 0 if not problems else 1


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", required=True,
                        choices=("pins", "manifest", "package", "finalize", "check"))
    parser.add_argument("--content-commit", default=None)
    parser.add_argument("--package-commit", default=None)
    parser.add_argument("--frozen-at", default=None)
    args = parser.parse_args(argv)
    if args.stage == "pins":
        return stage_pins(args)
    if args.stage == "manifest":
        return stage_manifest(args)
    if args.stage == "package":
        if not args.frozen_at:
            raise SystemExit("--frozen-at is required")
        return stage_package(args)
    if args.stage == "finalize":
        if not args.frozen_at:
            raise SystemExit("--frozen-at is required")
        return stage_finalize(args)
    return stage_check(args)


if __name__ == "__main__":
    sys.exit(main())
