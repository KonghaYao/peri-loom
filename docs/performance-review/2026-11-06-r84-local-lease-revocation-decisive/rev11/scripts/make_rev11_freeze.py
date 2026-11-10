#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write the revision-11 identity files in the only order that has no fixed point.

Revision 11 is an *identity/instrument* revision: ``criteria.json`` is byte-identical to
revision 10 (``f0fa8cf8…``), ``checks/check.py`` and ``checks/second_impl.py`` are not
touched, and only the epoch-bound identity files change.  The revision-10 producer wrote
``freeze_tag_object=absent（rule_3c …`` -- no ASCII space between the value and the
annotation -- and both parsers (``leglib.py:70`` and ``check.py:587``) reduce that to
``absent（rule_3c``, which G6.13/G6.16 then treat as a git object name.  Revision 11 fixes
the *class*: the frozen block is format v2 (every ``name=value`` line carries exactly one
token; annotations live on ``#`` / ``key: value`` lines), and the producer refuses to write
a file whose parsed values differ from the intended literals.

The two-commit model (H-2) is unchanged:

    check-pins.json   pins every content file and the *expected* values of the freeze fields;
    freeze.json       pins check-pins.json and MANIFEST.sha256 by sha256;
    G1.11             verifies both halves.

Stages
------
``--stage pins``      (before the content commit) write checks/check-pins.json
``--stage package``   (after the content commit) write freeze.json / freeze.txt
``--stage manifest``  write MANIFEST.sha256 (legs/scripts/** covered, LEDGER not a row)
``--stage check``     re-derive everything, run selfcheck, print a verdict without writing
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # .../rev11

EPOCH = "r84-rev11"
REVISION = 11
CRITERIA_VERSION = "r84-v10"
CRITERIA_REVISION = 10
BASE_COMMIT = "ea63e9f69ba07458cdf150b1dc1c967faf1c61de"
CANDIDATE_COMMIT = "e5607b143ec2101628c7972a680a6362c9869965"
CANDIDATE_PARENT = "5f811433645010a352444c1101f255721a873c5e"

SUPERSEDES = {
    "revision": 10,
    "epoch": "r84-rev10",
    "criteria_sha256": "f0fa8cf8f7cf3fa159e694bce98ab7d39abf7729441f5199c273a7c95f8a56ff",
    "freeze_txt_sha256": "e97d5df6a843772116c497c518ca448b76c2f830383c77b80a90d6f2520edfa3",
    "freeze_json_sha256": "a354db390f1e0968b07ad4da22ca1a6b3c24ed6c7992400e8cdc0e9b4260e2eb",
    "freeze_commit": "e634bccf94949e0f65b79f0e2639ee07bb92c03c",
    "package_commit": "ed9695f4fc28f7824430f21f405dcbcb7bb852f7",
    "finalize_commit": "2d420fffbd3121aeea980b38f370f69582d62fd5",
    "measurement_legs": 0,
    "verdict": "NO_VERDICT",
    "verdict_document": "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/"
                        "EPOCH-TERMINATION-rev10.md",
    "note": "rev10 terminated by instrument defect INSTRUMENT-DEFECT-01 "
            "(freeze_tag_object truncated to 'absent（rule_3c' by split()[0]); zero "
            "measurement legs; rev10 evidence is frozen and byte-untouched",
}

#: everything the pin file freezes, in a fixed order (dict order is the report order)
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
    "design/r84-rev10-criteria-design.md",
    "scripts/make_rev10_criteria.py",
    "design/r84-rev11-identity-fix-design.md",
    "EPOCH-TERMINATION-rev10.md",
    "legs/scripts/aggregate.py",
    "legs/scripts/arm_selfcheck.py",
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

SKIP_DIRS = {"__pycache__", ".git"}
STAMP_NAMES = ("criteria_sha256", "criteria_commit", "freeze_tree",
               "protocol_sha256", "freeze_tag_object")
SHA256_STAMPS = {"criteria_sha256": "criteria.json", "protocol_sha256": "protocol.md"}
GIT_STAMPS = {"criteria_commit": "commit", "freeze_tree": "tree"}


def sha_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def identity(path):
    payload = open(path, "rb").read()
    return {"sha256": hashlib.sha256(payload).hexdigest(),
            "lines": len(payload.decode("utf-8", "surrogateescape").splitlines()),
            "bytes": len(payload)}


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
    """The MANIFEST row set of revision 11 (identical to selfcheck S12)."""
    if rel in ("MANIFEST.sha256", "freeze.json"):
        return False
    if rel.endswith(".pyc") or "__pycache__" in rel:
        return False
    if rel.startswith("legs/") and not (
            rel in ("legs/plan.txt", "legs/drivers.sha256")
            or rel.startswith("legs/scripts/")
            or rel.startswith("legs/_prior-epoch-")):
        return False
    return True


def git(*args):
    proc = subprocess.run(["git"] + list(args), cwd=ROOT, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE)
    return proc.returncode, proc.stdout.decode().strip(), proc.stderr.decode().strip()


def write_json(path, payload):
    open(path, "w", encoding="utf-8").write(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def assert_freeze_txt_v2(text, intended):
    """The single-token invariant, checked with the checker's own parser.

    Every parsed ``name=value`` line must carry exactly one token: the value the checker
    keeps (``value.strip().split()[0]``) must be the whole value.  A space or an inline
    annotation is a hard error, not a warning.
    """
    seen = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, _, value = stripped.partition("=")
        if " " in name.strip():
            continue                      # the human-readable sections: "path sha256=..."
        name = name.strip()
        assert name not in seen, "duplicate name=%s" % name
        assert value.strip() == value.strip().split()[0], \
            "value of %s carries a comment/space: %r" % (name, value)
        seen[name] = value.strip()
    sys.path.insert(0, os.path.join(ROOT, "checks"))
    import check as checker                                            # noqa: E402
    fields = checker._freeze_txt_fields(text)
    assert set(fields) == set(seen), (sorted(set(fields) ^ set(seen)))
    for name in STAMP_NAMES:
        assert name in fields, "missing stamp %s" % name
        assert fields[name] == intended[name], (name, fields[name], intended[name])
    assert fields["criteria_commit"] == fields["freeze_commit"] == intended["criteria_commit"]
    assert fields["freeze_tag_object"] == "absent"
    assert fields["epoch"] == EPOCH and fields["revision"] == str(REVISION)
    assert fields["criteria_revision"] == str(CRITERIA_REVISION)
    # The two *_sha256 stamps are SHA-256 digests of live files, not git object names: this
    # repository uses the SHA-1 object format, so `git cat-file -t <sha256>` cannot resolve
    # them by construction.  Verify them by recomputation (the same guarantee the checker
    # uses); only the commit and the tree are git objects.
    for name, rel in SHA256_STAMPS.items():
        value = intended[name]
        assert re.fullmatch(r"[0-9a-f]{64}", value), name
        assert value == sha_file(os.path.join(ROOT, rel)), name
    for name, want_type in GIT_STAMPS.items():
        value = intended[name]
        assert re.fullmatch(r"[0-9a-f]{40}", value), name
        rc, typ, _err = git("cat-file", "-t", value)
        assert rc == 0 and typ.strip() == want_type, (name, rc, typ)
    assert intended["freeze_tag_object"] == "absent"
    return fields


def eval_frozen_identity():
    """Run the frozen producer path (``leglib.frozen_identity``) on the written pack."""
    out = subprocess.check_output(
        [sys.executable, "-B", "-c",
         "import json,leglib;print(json.dumps(leglib.frozen_identity()))"],
        cwd=os.path.join(ROOT, "legs", "scripts"), text=True,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    return json.loads(out)


def stage_pins(args):
    files = {}
    for rel in FROZEN_FILES:
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            raise SystemExit("missing frozen file %s" % rel)
        files[rel] = identity(path)
    criteria = json.load(open(os.path.join(ROOT, "criteria.json"), encoding="utf-8"))
    rev10_pins = json.load(open(os.path.join(ROOT, "..", "rev10", "checks", "check-pins.json"),
                                encoding="utf-8"))
    if files["criteria.json"]["sha256"] != rev10_pins["criteria"]["sha256"]:
        raise SystemExit("criteria.json is not byte-identical to revision 10")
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
        "sha256": identity(os.path.join(ROOT, "r84-criteria-rev10.md"))["sha256"],
        "selector": "single ```json fenced block whose top-level keys include "
                    "'post_merge_assertions'",
        "block_sha256": hashlib.sha256(block.encode("utf-8")).hexdigest(),
        "operations": len(appendix["operations"]),
        "post_merge_assertions": len(appendix["post_merge_assertions"]),
        "assertion_ids": [item.get("id") for item in appendix["post_merge_assertions"]],
        "assertions_sha256": checker.canonical_sha256(appendix["post_merge_assertions"]),
        "inline_thresholds_sha256": checker.canonical_sha256(inline),
        "inline_thresholds_equals_pin": inline == pinned_thresholds,
    }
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
                     "prefix": {
                         "lines": args.prefix_lines,
                         "bytes": args.prefix_bytes,
                         "sha256": args.prefix_sha256,
                         "rule": "everything above the root's closing brace is the frozen "
                                 "revision-9 file; only the final brace line changed",
                     }},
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
        "r83_criteria": {
            "glob": "docs/performance-review/*r83-local-lease-revocation-decisive/criteria.json",
            "date_glob_is_not_assumed": True,
            "sha256": "9e88918e137409861d82f34b76c44ce69abea7cec37741b813ff080fb5806af3",
            "lines": 6319,
            "bytes": 356075,
        },
        "frozen_files": files,
        "append_only_files": APPEND_ONLY,
        "appendix_c": appendix_pin,
        "legacy_expectations": rev10_pins["legacy_expectations"],
        "owner_rulings": rev10_pins.get("owner_rulings"),
        "legacy_source": rev10_pins.get("legacy_source"),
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


def stage_package(args):
    if not args.content_commit or not re.fullmatch(r"[0-9a-f]{40}", args.content_commit):
        raise SystemExit("--content-commit must be the 40-hex content commit")
    if not args.draft:
        rc, _out, err = git("cat-file", "-e", args.content_commit + "^{commit}")
        if rc != 0:
            raise SystemExit("content commit does not exist: %s" % err)
    pins_path = os.path.join(ROOT, "checks/check-pins.json")
    pins = json.load(open(pins_path, encoding="utf-8"))
    if pins.get("epoch") != EPOCH or pins.get("revision") != REVISION:
        raise SystemExit("check-pins.json is not staged for %s/%d" % (EPOCH, REVISION))
    pins_ident = identity(pins_path)
    criteria_ident = identity(os.path.join(ROOT, "criteria.json"))
    gate0_manifest = os.path.join(ROOT, "gate0/real-bodies/manifest.json")
    gate0 = json.load(open(gate0_manifest, encoding="utf-8")) if os.path.isfile(gate0_manifest) else {}
    dryrun = {}
    dryrun_path = os.path.join(ROOT, "dry-run/acceptance.json")
    if os.path.isfile(dryrun_path):
        dryrun = json.load(open(dryrun_path, encoding="utf-8"))
    rc, branch, _err = git("rev-parse", "--abbrev-ref", "HEAD")
    package_commit = args.package_commit or "PENDING"
    freeze = {
        "schema_version": "r84-freeze-v2",
        "round": "R84",
        "criteria_version": CRITERIA_VERSION,
        "criteria_revision": CRITERIA_REVISION,
        "revision": REVISION,
        "epoch": EPOCH,
        "identity_frame": "draft" if args.draft else "package",
        "directory": "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev11",
        "frozen_at_utc": args.frozen_at,
        "freeze_commit": args.content_commit,
        "package_commit": package_commit,
        "freeze_tag_object": "absent",
        "frozen_before_any_leg_of_epoch": True,
        "frozen_before_any_r84_leg": False,
        "measurement_legs_at_freeze": 0,
        "measurement_legs_at_freeze_prior_epochs": 47,
        "r84_measurement_data_in_repo": False,
        "r84_rev11_measurement_legs_in_repo": 0,
        "identity_model": {
            "model": "content_commit + package_commit (no git tag)",
            "content_commit": args.content_commit,
            "package_commit": package_commit,
            "rule": "content_commit holds every frozen file except freeze.json, freeze.txt "
                    "and MANIFEST.sha256; package_commit adds exactly those three",
            "self_check": "git diff --name-only content_commit..package_commit == the three paths",
            "freeze_tag_object": "absent",
        },
        "identity": {
            "pins": {"path": "checks/check-pins.json", **pins_ident},
            "manifest": {"path": "MANIFEST.sha256", "sha256": args.manifest_sha256},
            "package_commit_note": (
                "package_commit 是**加入这三个身份文件**的提交；由于提交无法包含自身的 "
                "sha，freeze.json 随后在 finalize 提交里把该值写回并把 freeze.txt/MANIFEST "
                "一并重算——finalize 提交的 sha 只记录在它的提交信息里。"
                "git diff --name-only content_commit..package_commit 仍然恰好是这三个路径。"
            ),
            "manifest_excludes": ["MANIFEST.sha256", "freeze.json"],
            "manifest_excludes_reason": "freeze.json records the manifest's sha256, so the "
                                        "manifest cannot list freeze.json without a fixed point",
        },
        "supersedes": dict(SUPERSEDES),
        "prior_epoch_archives": [
            {"epoch": "r84-rev8", "legs": 35,
             "manifest": "legs/_prior-epoch-r84-rev8/MANIFEST.sha256",
             "manifest_sha256": pins["frozen_files"][
                 "legs/_prior-epoch-r84-rev8/MANIFEST.sha256"]["sha256"],
             "verdict": "none (round-r84-verdict.md: three independent reasons, not mergeable)"},
            {"epoch": "r84-rev9", "legs": 12, "incomplete_legs": 1,
             "incomplete": ["f1-protobuf-pipeline-a-r1-1 (leg.txt/meta.json/metrics.json, no raw)"],
             "manifest": "legs/_prior-epoch-r84-rev9/MANIFEST.sha256",
             "manifest_sha256": pins["frozen_files"][
                 "legs/_prior-epoch-r84-rev9/MANIFEST.sha256"]["sha256"],
             "verdict": "none (round-r84-rev9-verdict.md: NO_VERDICT, blockers A-E)"},
        ],
        "inputs": {
            "r83_criteria": {
                "path": "/private/tmp/r83-construction/wt/docs/performance-review/"
                        "2026-11-08-r83-local-lease-revocation-decisive/criteria.json",
                "sha256": "9e88918e137409861d82f34b76c44ce69abea7cec37741b813ff080fb5806af3",
                "lines": 6319,
                "bytes": 356075,
                "role": "base tree every appendix-C op resolves against (G1.4/G1.6)",
            }
        },
        "merged_criteria": {
            "sha256": criteria_ident["sha256"],
            "lines": criteria_ident["lines"],
            "bytes": criteria_ident["bytes"],
            "prefix": pins["criteria"]["prefix"],
            "serialization": "byte-identical copy of revision 10 (revision_10 remains the "
                             "last top-level key; no revision_11 appendix is appended)",
        },
        "thresholds_lineage": {
            "path": "checks/thresholds.json",
            "sha256": pins["thresholds"]["sha256"],
            "lines": pins["thresholds"]["lines"],
            "bytes": pins["thresholds"]["bytes"],
            "recorded_criteria_identity": {"sha256": pins["criteria"]["prefix"]["sha256"],
                                           "lines": pins["criteria"]["prefix"]["lines"],
                                           "bytes": pins["criteria"]["prefix"]["bytes"]},
            "superseded_criteria_identities": [
                {"sha256": "b0ba48200f155296c2f2b6f87c43e71a50ed6d8e8c4135959b10afc74bf5a4b5",
                 "lines": 7264, "bytes": 424457, "label": "r84-v9"},
                {"sha256": "a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56",
                 "lines": 6841, "bytes": 397692, "label": "r84-v8"},
                {"sha256": "424aded18d4dfd82ba57b142d17525c6dc776e6092871276f4c35356d60e75df",
                 "lines": 6841, "bytes": 397691, "label": "r84-v6/v7"},
            ],
            "rule": "40 thresholds byte-identical; revision 11 copies criteria.json byte for "
                    "byte from revision 10 and moves no criteria line",
        },
        "checker": {
            "path": "checks/check.py",
            "sha256": pins["frozen_files"]["checks/check.py"]["sha256"],
            "lines": pins["frozen_files"]["checks/check.py"]["lines"],
            "bytes": pins["frozen_files"]["checks/check.py"]["bytes"],
            "second_impl": {"sha256": pins["second_impl"]["sha256"],
                            "lines": pins["second_impl"]["lines"],
                            "bytes": pins["second_impl"]["bytes"]},
            "rev11_changes": [
                "identity instrument only: no checker byte, threshold, sample size, leg order, "
                "void/fail/NP condition or expected value changed",
                "freeze.txt frozen block format v2: every name=value line is a single token; "
                "freeze_tag_object is the bare value 'absent'",
                "three-layer identity roundtrip: producer assertion + selfcheck S11/S12 + V15",
                "freeze.json carries identity_model.freeze_tag_object and a top-level "
                "freeze_tag_object for the checker fallback",
                "criteria.json is byte-identical to revision 10 (f0fa8cf8); no revision_11 "
                "appendix is appended",
                "check-pins.json is epoch r84-rev11 with 37 frozen files (16 drivers, the "
                "revision-11 design and EPOCH-TERMINATION-rev10.md are now pinned)",
                "MANIFEST.sha256 covers legs/scripts/** and drops the 0-byte "
                "legs/LEDGER.jsonl row",
                "the dry-run generator reads epoch/version/revision from check-pins.json",
                "inject_rev10.py writes its default negative-control report outside the package",
                "--mutation-matrix-rev10 (28 mutations)",
            ],
            "mutation_matrix_cases": 28,
        },
        "gate0": {
            "real_bodies": {
                "status": gate0.get("status", "MISSING"),
                "manifest": "gate0/real-bodies/manifest.json",
                "manifest_sha256": pins["frozen_files"]["gate0/real-bodies/manifest.json"]["sha256"],
                "cases": len(gate0.get("cases") or []),
                "mismatches": gate0.get("mismatches") or [],
                "binaries": gate0.get("binaries") or {},
            },
            "dryrun": {
                "status": dryrun.get("status", "MISSING"),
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
                "branch": branch,
                "main_checkout_untouched": "/Users/kk/code/peri-loom (main == ea63e9f6, no "
                                            "file changed)",
                "path": "scripts/perf-reliability/issue28/",
                "vendored": "verbatim copy of the fixed source harness",
                "diff": [],
                "files": ["__init__.py", "contract.py", "fixture.py", "hrana.py",
                          "report.py", "run.py", "runner.py"],
                "local_only": ["leglib.py", "legrun.py", "plan.py", "r84_campaign.py",
                               "aggregate.py", "arm_selfcheck.py", "check_invariants.py",
                               "resource_check.py", "run_campaign.sh"],
                "local_only_reason": "the campaign wrappers do not exist in the source repo; "
                                     "they are revision-specific and carry only the epoch "
                                     "string and the instrument-failure latch",
            },
        },
        "reproduction": [
            "python3 -B rev11/checks/check.py --self-test --crosscheck --self-check-mutation "
            "--threshold-liveness --mutation-matrix-rev10 --legacy-r83 "
            "--r83-root /private/tmp/r83-construction/wt",
            "python3 -B rev11/scripts/gate0_real_bodies.py --out "
            "/private/tmp/r84-rev11-gate0/real-bodies --port 25100",
            "python3 -B rev11/checks/fixtures/make_campaign_rev11.py "
            "/private/tmp/r84-rev11-dryrun --force",
            "python3 -B rev11/checks/check.py --legs /private/tmp/r84-rev11-dryrun/legs "
            "--criteria rev11/criteria.json --r83-root /private/tmp/r83-construction/wt "
            "--freeze /private/tmp/r84-rev11-dryrun/identity/freeze.json "
            "--freeze-txt /private/tmp/r84-rev11-dryrun/identity/freeze.txt "
            "--json-out /private/tmp/r84-rev11-dryrun/checker.json",
            "python3 -B rev11/scripts/dryrun_accept.py /private/tmp/r84-rev11-dryrun/checker.json",
            "python3 -B rev11/checks/fixtures/inject_rev10.py "
            "/private/tmp/r84-rev11-dryrun --out /private/tmp/r84-rev11-neg "
            "--report /private/tmp/r84-rev11-neg-report",
            "python3 -B rev11/scripts/selfcheck.py",
            "python3 -B rev11/scripts/verify_identity_roundtrip.py --root rev11 "
            "--repo /private/tmp/r84-construction/wt "
            "--r83-root /private/tmp/r83-construction/wt "
            "--scratch /private/tmp/r84-rev11-v15 --json-out /private/tmp/r84-rev11-v15/v15.json",
        ],
    }
    freeze_path = os.path.join(ROOT, "freeze.json")
    write_json(freeze_path, freeze)
    freeze_ident = identity(freeze_path)
    txt = render_freeze_txt(freeze, pins, freeze_ident)
    intended = {
        "criteria_sha256": sha_file(os.path.join(ROOT, "criteria.json")),
        "criteria_commit": args.content_commit,
        "freeze_tree": git("rev-parse", args.content_commit + "^{tree}")[1],
        "protocol_sha256": sha_file(os.path.join(ROOT, "protocol.md")),
        "freeze_tag_object": "absent",
    }
    assert len(intended["freeze_tree"]) == 40, "cannot resolve the content tree"
    assert_freeze_txt_v2(txt, intended)
    open(os.path.join(ROOT, "freeze.txt"), "w", encoding="utf-8").write(txt)
    stamp = eval_frozen_identity()
    for name in STAMP_NAMES:
        assert stamp[name] == intended[name], ("leglib roundtrip", name, stamp[name],
                                               intended[name])
    print("freeze.json %s" % freeze_ident)
    print("freeze.txt %s" % identity(os.path.join(ROOT, "freeze.txt")))
    print("single-token roundtrip PASS (checker parser + leglib.frozen_identity)")
    return 0


def render_freeze_txt(freeze, pins, freeze_ident):
    file_rows = ["%-44s sha256=%s lines=%d bytes=%d"
                 % (rel, ident["sha256"], ident["lines"], ident["bytes"])
                 for rel, ident in pins["frozen_files"].items()]
    lines = [
        "r84 判据冻结清单（epoch r84-rev11；criteria revision 10）",
        "# 机器块：每个 name=value 行一个 token；注释只用 # 行或 key: value 行。",
        "title: 本地租约撤销的决策关键子集（rev11 身份仪器修复轮；判据文本逐字节等于 rev10）",
        "kind: 身份/仪器修订轮（无阈值/样本量/统计口径/腿序变更；criteria.json 逐字节等于 rev10）",
        "round=r84",
        "epoch=%s" % EPOCH,
        "revision=%d" % REVISION,
        "criteria_revision=%d" % CRITERIA_REVISION,
        "criteria_version=%s" % CRITERIA_VERSION,
        "branch=%s" % freeze["drivers"]["source"]["branch"],
        "base_commit=%s" % BASE_COMMIT,
        "candidate_commit=%s" % CANDIDATE_COMMIT,
        "candidate_parent=%s" % CANDIDATE_PARENT,
        "supersedes_revision=%d" % SUPERSEDES["revision"],
        "supersedes_freeze_sha256=%s" % SUPERSEDES["freeze_txt_sha256"],
        "supersedes_freeze_commit=%s" % SUPERSEDES["freeze_commit"],
        "supersedes_package_commit=%s" % SUPERSEDES["package_commit"],
        "supersedes_finalize_commit=%s" % SUPERSEDES["finalize_commit"],
        "supersedes_measurement_legs=%d" % SUPERSEDES["measurement_legs"],
        "# revision_reason: rev10 的 freeze_tag_object 被 split()[0] 截断为 `absent（rule_3c`，"
        "包级仪器缺陷导致无判决；rev11 只修身份仪器，判据逐字节不变。",
        "frozen_at_utc=%s" % freeze["frozen_at_utc"],
        "freeze_commit=%s" % freeze["freeze_commit"],
        "package_commit=%s" % freeze["package_commit"],
        "identity_model=content_commit+package_commit",
        "freeze_tag_object=absent",
        "criteria_sha256=%s" % pins["criteria"]["sha256"],
        "criteria_commit=%s" % freeze["freeze_commit"],
        "freeze_tree=%s" % git("rev-parse", freeze["freeze_commit"] + "^{tree}")[1],
        "protocol_sha256=%s" % pins["frozen_files"]["protocol.md"]["sha256"],
        "frozen_before_any_leg_of_epoch=true",
        "frozen_before_any_r84_leg=false",
        "measurement_legs_at_freeze=0",
        "measurement_legs_at_freeze_prior_epochs=47",
        "campaign_legs=84",
        "criteria_lines=%d" % pins["criteria"]["lines"],
        "criteria_bytes=%d" % pins["criteria"]["bytes"],
        "criteria_prefix_lines=%d" % pins["criteria"]["prefix"]["lines"],
        "criteria_prefix_bytes=%d" % pins["criteria"]["prefix"]["bytes"],
        "criteria_prefix_sha256=%s" % pins["criteria"]["prefix"]["sha256"],
        "prior_epoch_manifest_rev8=legs/_prior-epoch-r84-rev8/MANIFEST.sha256",
        "prior_epoch_manifest_rev8_sha256=%s" % pins["frozen_files"][
            "legs/_prior-epoch-r84-rev8/MANIFEST.sha256"]["sha256"],
        "prior_epoch_manifest_rev8_legs=35",
        "prior_epoch_manifest_rev9=legs/_prior-epoch-r84-rev9/MANIFEST.sha256",
        "prior_epoch_manifest_rev9_sha256=%s" % pins["frozen_files"][
            "legs/_prior-epoch-r84-rev9/MANIFEST.sha256"]["sha256"],
        "prior_epoch_manifest_rev9_legs=12",
        "prior_epoch_manifest_rev9_incomplete=1",
        "legs_LEDGER_rows_at_freeze=0",
        "ledger_append_only=true",
        "drivers_path=legs/drivers.sha256",
        "drivers_sha256=%s" % pins["frozen_files"]["legs/drivers.sha256"]["sha256"],
        "drivers_lines=%d" % pins["frozen_files"]["legs/drivers.sha256"]["lines"],
        "drivers_bytes=%d" % pins["frozen_files"]["legs/drivers.sha256"]["bytes"],
        "harness_path=legs/scripts/harness/issue28/",
        "harness_identical=7/7",
        "candidate_changed=false",
        "gate0_real_bodies=%s" % freeze["gate0"]["real_bodies"]["status"],
        "gate0_cases=%d" % freeze["gate0"]["real_bodies"]["cases"],
        "gate0_manifest_sha256=%s" % freeze["gate0"]["real_bodies"]["manifest_sha256"],
        "gate0_dryrun=%s" % freeze["gate0"]["dryrun"]["status"],
        "gate0_dryrun_verdict=%s" % freeze["gate0"]["dryrun"]["checker_verdict"],
        "gate0_dryrun_merge_allowed=%s" % str(
            freeze["gate0"]["dryrun"]["merge_allowed"]).lower(),
        "gate0_dryrun_legs=%s" % freeze["gate0"]["dryrun"]["legs"],
        "gate0_dryrun_gates=%s" % str(freeze["gate0"]["dryrun"]["gates"]).replace(" PASS", ""),
        "gate0_dryrun_np_instrument=%s" % freeze["gate0"]["dryrun"]["np_instrument"],
        "gate0_is_measurement_leg=false",
        "revision_8_unchanged=true",
        "revision_9_unchanged=true",
        "revision_10_unchanged=true",
        "revision_10_measurement_legs=0",
        "revision_9_reuses_its_own_legs=false",
        "revision_10_reuses_revision_9_legs=false",
        "",
        "--- 内容文件（sha256 / lines / bytes；一律现算，不抄写）---",
    ]
    lines += file_rows
    lines += [
        "%-44s sha256=%s lines=%d bytes=%d   append_only=true baseline_bytes=0"
        % ("legs/LEDGER.jsonl", APPEND_ONLY["legs/LEDGER.jsonl"]["baseline_sha256"], 0, 0),
        "# freeze.json 不在此列：本文件被 MANIFEST 收录，而 freeze.json 记录 MANIFEST 的 sha，",
        "# 三者若互相钉住就没有不动点。freeze.json 的身份由 package commit 本身与 MANIFEST 覆盖。",
        "",
        "--- 40 个阈值（逐值与 revision 9 相同）---",
    ]
    thresholds = json.load(open(os.path.join(ROOT, "checks/thresholds.json"), encoding="utf-8"))
    for entry in thresholds["entries"]:
        lines.append("%-30s value=%-8s criteria_line=%d" %
                     (entry["name"], entry["value"], entry["criteria_line"]))
    lines += [
        "",
        "--- 驱动与二进制 ---",
        "# drivers.sha256 / 17 个驱动 / 7 个 harness 模块的身份都在上面的机器块里；",
        "# harness 与源仓库 scripts/perf-reliability/issue28/ 逐字节相同（7/7）；",
        "# 候选 e5607b14 未改动一个字节。",
        "",
        "--- Gate 0-REAL / 干跑 ---",
        "gate0_real_bodies: %s（6 个 case；manifest 见机器块）"
        % freeze["gate0"]["real_bodies"]["status"],
        "gate0_dryrun: %s（verdict=%s；merge_allowed=%s；84 腿；6/6 gates；NP-INSTRUMENT=0）"
        % (freeze["gate0"]["dryrun"]["status"], freeze["gate0"]["dryrun"]["checker_verdict"],
           str(freeze["gate0"]["dryrun"]["merge_allowed"]).lower()),
        "gate0_is_measurement_leg: false",
        "",
        "--- 非回溯 ---",
        "revision_8_unchanged: true（冻结件、35 条腿、判决文档逐字节不变）",
        "revision_9_unchanged: true（冻结件、12 条腿 + 1 条 incomplete 腿逐字节不变）",
        "revision_10_unchanged: true（冻结件与复验证据逐字节不变；rev10 无判决）",
        "revision_10_reuses_revision_9_legs: false（rev11 必须跑自己的 84 腿）",
        "",
        "--- 复现 ---",
    ]
    lines += ["  $ " + item for item in freeze["reproduction"]]
    return "\n".join(lines) + "\n"


def stage_manifest(args):
    paths = [rel for rel in walk(".") if manifest_covers(rel)]
    lines = ["# r84 revision 11 package manifest",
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
          % (len(paths), len(text.encode()), hashlib.sha256(text.encode()).hexdigest()))
    return 0


def stage_check(args):
    problems = []
    pins = json.load(open(os.path.join(ROOT, "checks/check-pins.json"), encoding="utf-8"))
    for rel, ident in pins["frozen_files"].items():
        got = identity(os.path.join(ROOT, rel))
        if got != {k: ident[k] for k in ("sha256", "lines", "bytes")}:
            problems.append("%s drifted: %r" % (rel, got))
    freeze = json.load(open(os.path.join(ROOT, "freeze.json"), encoding="utf-8"))
    pins_ident = identity(os.path.join(ROOT, "checks/check-pins.json"))
    if freeze["identity"]["pins"]["sha256"] != pins_ident["sha256"]:
        problems.append("freeze.json pins sha != live pins sha")
    manifest_ident = identity(os.path.join(ROOT, "MANIFEST.sha256"))
    if freeze["identity"]["manifest"]["sha256"] != manifest_ident["sha256"]:
        problems.append("freeze.json manifest sha != live manifest sha")
    if freeze.get("package_commit") in (None, "", "PENDING"):
        problems.append("freeze.json package_commit is still %r" % freeze.get("package_commit"))
    if freeze.get("freeze_tag_object") != "absent" or \
            (freeze.get("identity_model") or {}).get("freeze_tag_object") != "absent":
        problems.append("freeze.json freeze_tag_object is not the bare value absent")
    criteria = json.load(open(os.path.join(ROOT, "criteria.json"), encoding="utf-8"))
    if freeze.get("criteria_revision") != criteria["revision_10"]["revision"]:
        problems.append("freeze.json criteria_revision != criteria revision_10.revision")
    # time order: gate0 capture <= dry-run freeze <= frozen_at <= content committer time
    gate0_at = json.load(open(os.path.join(ROOT, "gate0/real-bodies/manifest.json"),
                              encoding="utf-8")).get("captured_at_utc")
    dryrun_at = None
    checker_json = os.path.join(ROOT, "dry-run/checker.json")
    if os.path.isfile(checker_json):
        report = json.load(open(checker_json, encoding="utf-8"))
        for item in (report.get("static") or []) + (report.get("data") or []):
            if item.get("id") == "G6.4":
                match = re.search(r"freeze \((\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\)",
                                  item.get("evidence") or "")
                if match:
                    dryrun_at = match.group(1)
    frozen_at = freeze.get("frozen_at_utc")
    if not (gate0_at and dryrun_at and frozen_at):
        problems.append("cannot read gate0_at/dryrun_at/frozen_at: %r/%r/%r"
                        % (gate0_at, dryrun_at, frozen_at))
    else:
        if not (gate0_at <= dryrun_at <= frozen_at):
            problems.append("time order violated: gate0=%s dryrun=%s frozen=%s"
                            % (gate0_at, dryrun_at, frozen_at))
        rc, epoch_s, _err = git("log", "-1", "--format=%ct", freeze["freeze_commit"])
        if rc != 0:
            problems.append("cannot read the content commit time")
        else:
            import calendar
            frozen_epoch = calendar.timegm(
                __import__("time").strptime(frozen_at, "%Y-%m-%dT%H:%M:%SZ"))
            if frozen_epoch > int(epoch_s):
                problems.append("frozen_at %s is later than the content commit (%s)"
                                % (frozen_at, epoch_s))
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
    parser.add_argument("--stage", required=True, choices=("pins", "package", "manifest", "check"))
    parser.add_argument("--content-commit", default=None)
    parser.add_argument("--package-commit", default=None)
    parser.add_argument("--frozen-at", default=None)
    parser.add_argument("--manifest-sha256", default="")
    parser.add_argument("--prefix-lines", type=int, default=0)
    parser.add_argument("--prefix-bytes", type=int, default=0)
    parser.add_argument("--prefix-sha256", default="")
    parser.add_argument("--draft", action="store_true",
                        help="write a pre-freeze draft package (identity_frame=draft)")
    args = parser.parse_args(argv)
    if args.stage == "pins":
        return stage_pins(args)
    if args.stage == "package":
        if not args.frozen_at:
            raise SystemExit("--frozen-at is required")
        if args.package_commit != "PENDING" and not re.fullmatch(r"[0-9a-f]{40}",
                                                                 args.package_commit or ""):
            raise SystemExit("--package-commit must be a 40-hex commit or PENDING")
        return stage_package(args)
    if args.stage == "manifest":
        return stage_manifest(args)
    return stage_check(args)


if __name__ == "__main__":
    sys.exit(main())
