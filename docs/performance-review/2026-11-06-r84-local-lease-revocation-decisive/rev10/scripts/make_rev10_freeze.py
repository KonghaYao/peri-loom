#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write the revision-10 identity files in the only order that has no fixed point.

The two-commit model (coordinator ruling R2) makes ``check-pins.json`` a *content* file and
``freeze.json`` / ``freeze.txt`` / ``MANIFEST.sha256`` package files.  A content file cannot
name the sha256 of a package file that does not exist yet, so the anchor runs in one
direction only:

    check-pins.json   pins every content file (criteria, thresholds, checker, docs, plan,
                      drivers, prior-epoch censuses, Gate 0 manifest) and the *expected*
                      values of the freeze fields;
    freeze.json       pins check-pins.json and MANIFEST.sha256 by sha256;
    G1.11             verifies both halves (expected fields == live freeze.json AND
                      freeze.json.identity.pins.sha256 == live pins sha256).

Stages
------
``--stage pins``      (before the content commit) write checks/check-pins.json
``--stage package``   (after the content commit) write freeze.json / freeze.txt / MANIFEST
``--stage check``     re-derive everything and print a verdict without writing
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # .../rev10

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

SEARCH_DIRS = (".", "checks", "legs", "legs/scripts", "legs/scripts/harness",
               "legs/scripts/harness/issue28", "gate0", "gate0/real-bodies", "scripts",
               "dry-run", "design")

SKIP_DIRS = {"__pycache__", ".git"}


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


def git(*args):
    proc = subprocess.run(["git"] + list(args), cwd=ROOT, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE)
    return proc.returncode, proc.stdout.decode().strip(), proc.stderr.decode().strip()


def write_json(path, payload):
    open(path, "w", encoding="utf-8").write(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def stage_pins(args):
    files = {}
    for rel in FROZEN_FILES:
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            raise SystemExit("missing frozen file %s" % rel)
        files[rel] = identity(path)
    criteria = json.load(open(os.path.join(ROOT, "criteria.json"), encoding="utf-8"))
    rev9_pins = json.load(open(os.path.join(ROOT, "..", "rev9", "checks", "check-pins.json"),
                               encoding="utf-8"))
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
        "revision": 10,
        "epoch": "r84-rev10",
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
            "epoch": "r84-rev10",
            "criteria_version": "r84-v10",
            "revision": 10,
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
        "legacy_expectations": rev9_pins["legacy_expectations"],
        "owner_rulings": rev9_pins.get("owner_rulings"),
        "legacy_source": rev9_pins.get("legacy_source"),
        "candidate": {
            "commit": "e5607b143ec2101628c7972a680a6362c9869965",
            "parent": "5f811433645010a352444c1101f255721a873c5e",
            "must_remain_untouched": True,
        },
    }
    write_json(os.path.join(ROOT, "checks/check-pins.json"), pinned)
    print("pins written: %d frozen files, %d append-only"
          % (len(files), len(APPEND_ONLY)))
    return 0


def stage_package(args):
    if not args.content_commit or len(args.content_commit) != 40:
        raise SystemExit("--content-commit must be the 40-hex content commit")
    if not args.draft:
        rc, _out, err = git("cat-file", "-e", args.content_commit + "^{commit}")
        if rc != 0:
            raise SystemExit("content commit does not exist: %s" % err)
    pins_path = os.path.join(ROOT, "checks/check-pins.json")
    pins = json.load(open(pins_path, encoding="utf-8"))
    pins_ident = identity(pins_path)
    criteria_ident = identity(os.path.join(ROOT, "criteria.json"))
    gate0_manifest = os.path.join(ROOT, "gate0/real-bodies/manifest.json")
    gate0 = json.load(open(gate0_manifest, encoding="utf-8")) if os.path.isfile(gate0_manifest) else {}
    dryrun = {}
    dryrun_path = os.path.join(ROOT, "dry-run/acceptance.json")
    if os.path.isfile(dryrun_path):
        dryrun = json.load(open(dryrun_path, encoding="utf-8"))
    freeze = {
        "schema_version": "r84-freeze-v2",
        "round": "R84",
        "criteria_version": "r84-v10",
        "revision": 10,
        "epoch": "r84-rev10",
        "identity_frame": "draft" if args.draft else "package",
        "directory": "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev10",
        "frozen_at_utc": args.frozen_at,
        "freeze_commit": args.content_commit,
        "package_commit": args.package_commit,
        "frozen_before_any_leg_of_epoch": True,
        "frozen_before_any_r84_leg": False,
        "measurement_legs_at_freeze": 0,
        "measurement_legs_at_freeze_prior_epochs": 47,
        "r84_measurement_data_in_repo": False,
        "r84_rev10_measurement_legs_in_repo": 0,
        "identity_model": {
            "model": "content_commit + package_commit (no git tag)",
            "content_commit": args.content_commit,
            "package_commit": args.package_commit,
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
        "supersedes": {
            "revision": 9,
            "criteria_sha256": "b0ba48200f155296c2f2b6f87c43e71a50ed6d8e8c4135959b10afc74bf5a4b5",
            "freeze_txt_sha256": "8fb3275f67456df6eceb6f41ade77eba2577fc066d9d2bf60d916393463bff3e",
            "freeze_commit": "bda9d3968d2d984eff762503ba2c8a882eaacd46",
            "verdict_document": "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/"
                                "round-r84-rev9-verdict.md",
            "note": "rev9 的 12 条腿与 1 条 incomplete 腿只作证据，不并入 rev10 的判决集合；rev9 无判决",
        },
        "prior_epoch_archives": [
            {"epoch": "r84-rev8", "legs": 35,
             "manifest": "legs/_prior-epoch-r84-rev8/MANIFEST.sha256",
             "manifest_sha256": "f3d35c58af0ca962898bf0edcce98460c1e452cb406abdf236a2e72aec06ecdb",
             "verdict": "none (round-r84-verdict.md: three independent reasons, not mergeable)"},
            {"epoch": "r84-rev9", "legs": 12, "incomplete_legs": 1,
             "incomplete": ["f1-protobuf-pipeline-a-r1-1 (leg.txt/meta.json/metrics.json, no raw)"],
             "manifest": "legs/_prior-epoch-r84-rev9/MANIFEST.sha256",
             "manifest_sha256": args.prior_rev9_manifest_sha256,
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
            "serialization": "revision-9 bytes with the root's closing brace replaced by the "
                             "appended revision_10 object (json.dumps indent=2, ensure_ascii=False)",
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
            "rule": "40 thresholds byte-identical; rev10 appends revision_10 at the end of the "
                    "file and moves no criteria line",
        },
        "checker": {
            "path": "checks/check.py",
            "sha256": pins["frozen_files"]["checks/check.py"]["sha256"],
            "lines": pins["frozen_files"]["checks/check.py"]["lines"],
            "bytes": pins["frozen_files"]["checks/check.py"]["bytes"],
            "second_impl": {"sha256": pins["second_impl"]["sha256"],
                            "lines": pins["second_impl"]["lines"],
                            "bytes": pins["second_impl"]["bytes"]},
            "rev10_changes": [
                "G1.0 freeze identity frame (default vs dry-run)",
                "G1.12 append-only prefix + per-line JSON",
                "G5.7 cursor premise correction + structural step count",
                "G5.8 total == request_entries",
                "G5.9 X1 extension entry invariant (revision_10.extension_invariants)",
                "G6.6/G6.12/G6.13 read leg.txt + meta.stamp and FAIL on missing/mismatch",
                "G6.16 forged/frozen identity comparison",
                "G6.17 LEDGER git prefix replay",
                "--mutation-matrix-rev10 (20 mutations)",
            ],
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
                "branch": "round/r84-construction",
                "main_checkout_untouched": "/Users/kk/code/peri-loom (main == ea63e9f6, no file "
                                            "changed)",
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
            "python3 -B rev10/scripts/make_rev10_criteria.py --rev9 rev9/criteria.json "
            "--out rev10/criteria.json",
            "python3 -B rev10/scripts/gate0_real_bodies.py --out rev10/gate0/real-bodies "
            "--port 25100",
            "python3 -B rev10/checks/fixtures/make_campaign_rev10.py /private/tmp/r84-rev10-dryrun",
            "python3 -B rev10/checks/fixtures/make_campaign_git_rev10.py /private/tmp/r84-rev10-dryrun",
            "python3 -B rev10/checks/check.py --legs /private/tmp/r84-rev10-dryrun/legs "
            "--freeze /private/tmp/r84-rev10-dryrun/identity/freeze.json "
            "--freeze-txt /private/tmp/r84-rev10-dryrun/identity/freeze.txt",
            "python3 -B rev10/scripts/dryrun_accept.py /private/tmp/r84-rev10-dryrun/checker.json",
            "python3 -B rev10/scripts/selfcheck.py",
        ],
    }
    freeze_path = os.path.join(ROOT, "freeze.json")
    write_json(freeze_path, freeze)
    freeze_ident = identity(freeze_path)
    txt = render_freeze_txt(freeze, pins, freeze_ident)
    open(os.path.join(ROOT, "freeze.txt"), "w", encoding="utf-8").write(txt)
    print("freeze.json %s" % freeze_ident)
    return 0


def render_freeze_txt(freeze, pins, freeze_ident):
    lines = [
        "r84 判据冻结清单（criteria revision 10）",
        "",
        "round=r84",
        "epoch=r84-rev10",
        "revision=10",
        "title=本地租约撤销的决策关键子集：修正 rev9 的 7 项仪器缺陷后，重跑 84 腿（性能 A/C/F 三臂 + 保留期）",
        "kind=仪器修订轮（无阈值/样本量/统计口径/腿序变更；重跑完整 84 腿）",
        "branch=%s" % git("rev-parse", "--abbrev-ref", "HEAD")[1],
        "base_commit=ea63e9f69ba07458cdf150b1dc1c967faf1c61de",
        "candidate_commit=e5607b143ec2101628c7972a680a6362c9869965",
        "candidate_parent=5f811433645010a352444c1101f255721a873c5e",
        "",
        "revision=10",
        "supersedes_freeze_sha256=8fb3275f67456df6eceb6f41ade77eba2577fc066d9d2bf60d916393463bff3e",
        "supersedes_freeze_commit=bda9d3968d2d984eff762503ba2c8a882eaacd46",
        "revision_reason=rev9 的仪器在 12 条腿上暴露出 5 项阻断（A-E）与 2 项（F/G）；rev10 只修仪器与证据钉法，"
        "并要求重跑自己的完整 84 腿",
        "",
        "=================================================================================",
        "一、判据冻结（rule_7 只对本段求值）",
        "=================================================================================",
        "",
        "frozen_at_utc=%s" % freeze["frozen_at_utc"],
        "freeze_commit=%s" % freeze["freeze_commit"],
        "package_commit=%s" % freeze["package_commit"],
        "identity_model=content_commit + package_commit（无 git tag）",
        "frozen_before_any_leg_of_epoch=true",
        "frozen_before_any_r84_leg=false（rev8 的 35 条与 rev9 的 12 条腿已存在；本 epoch 一条腿都没有）",
        "measurement_legs_at_freeze=0",
        "measurement_legs_at_freeze_prior_epochs=47",
        "prior_epoch_manifest=legs/_prior-epoch-r84-rev8/MANIFEST.sha256 "
        "sha256=f3d35c58af0ca962898bf0edcce98460c1e452cb406abdf236a2e72aec06ecdb legs=35 verdict=none",
        "prior_epoch_manifest=legs/_prior-epoch-r84-rev9/MANIFEST.sha256 "
        "sha256=%s legs=12 incomplete=1 verdict=none" % freeze["prior_epoch_archives"][1]["manifest_sha256"],
        "legs_LEDGER_rows_at_freeze=0 append_only=true",
        "campaign_legs=84",
        "freeze_tag_object=absent（rule_3c 允许；content/package 双提交见 H-decisions H-2）",
        "",
        "criteria_version=r84-v10",
        "criteria_prefix_lines=%d prefix_bytes=%d prefix_sha256=%s"
        % (pins["criteria"]["prefix"]["lines"], pins["criteria"]["prefix"]["bytes"],
           pins["criteria"]["prefix"]["sha256"]),
        "criteria_identity=%s lines=%d bytes=%d"
        % (pins["criteria"]["sha256"], pins["criteria"]["lines"], pins["criteria"]["bytes"]),
        "",
        "--- 内容文件（sha256 / lines / bytes；一律现算，不抄写）---",
    ]
    for rel, ident in pins["frozen_files"].items():
        lines.append("%-44s sha256=%s lines=%d bytes=%d"
                     % (rel, ident["sha256"], ident["lines"], ident["bytes"]))
    lines += [
        "%-44s sha256=%s lines=%d bytes=%d   append_only=true baseline_bytes=0"
        % ("legs/LEDGER.jsonl", APPEND_ONLY["legs/LEDGER.jsonl"]["baseline_sha256"], 0, 0),
        "# freeze.json 不在此列：本文件被 MANIFEST 收录，而 freeze.json 记录 MANIFEST 的 sha，",
        "# 三者若互相钉住就没有不动点。freeze.json 的身份由 package commit 本身与 MANIFEST 覆盖。",
        "# freeze.json 的身份见 package commit 与 MANIFEST（本文件不复述它的 sha，否则三者成环）",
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
        "drivers_sha256=legs/drivers.sha256 sha256=%s lines=%d bytes=%d"
        % (pins["frozen_files"]["legs/drivers.sha256"]["sha256"],
           pins["frozen_files"]["legs/drivers.sha256"]["lines"],
           pins["frozen_files"]["legs/drivers.sha256"]["bytes"]),
        "harness=legs/scripts/harness/issue28/（与源仓库 scripts/perf-reliability/issue28/ 逐字节相同：7/7）",
        "candidate_changed=false（候选 e5607b14 未改动一个字节）",
        "",
        "--- Gate 0-REAL / 干跑 ---",
        "gate0_real_bodies=%s cases=%d manifest_sha256=%s"
        % (freeze["gate0"]["real_bodies"]["status"],
           freeze["gate0"]["real_bodies"]["cases"],
           freeze["gate0"]["real_bodies"]["manifest_sha256"]),
        "gate0_dryrun=%s verdict=%s merge_allowed=%s legs=%s gates=%s"
        % (freeze["gate0"]["dryrun"]["status"], freeze["gate0"]["dryrun"]["checker_verdict"],
           freeze["gate0"]["dryrun"]["merge_allowed"], freeze["gate0"]["dryrun"]["legs"],
           freeze["gate0"]["dryrun"]["gates"]),
        "gate0_is_measurement_leg=false",
        "",
        "--- 非回溯 ---",
        "revision_8_unchanged=true（冻结件、35 条腿、判决文档逐字节不变）",
        "revision_9_unchanged=true（冻结件、12 条腿 + 1 条 incomplete 腿逐字节不变）",
        "revision_9_reuses_its_own_legs=false（rev10 必须跑自己的 84 腿）",
        "revision_10_reuses_revision_9_legs=false",
        "",
        "--- 复现 ---",
    ]
    lines += ["  $ " + item for item in freeze["reproduction"]]
    return "\n".join(lines) + "\n"


def stage_manifest(args):
    paths = []
    for rel in walk("."):
        # freeze.json records this manifest's sha256, so it cannot be one of its own rows:
        # the two identity files are covered by the commit itself and by selfcheck's S2/S3.
        if rel in ("MANIFEST.sha256", "freeze.json"):
            continue
        if rel.startswith("legs/") and os.path.basename(rel) not in (
                "plan.txt", "drivers.sha256", "LEDGER.jsonl") and "/_" not in rel:
            continue
        if rel.endswith(".pyc") or "__pycache__" in rel:
            continue
        paths.append(rel)
    lines = ["# r84 revision 10 package manifest",
             "# covers every frozen file except MANIFEST.sha256 itself and freeze.json",
             "# (freeze.json records this file's sha256, so it cannot be one of its own rows;",
             "#  the identity pair is covered by the commit and by selfcheck S2/S3),",
             "# the append-only legs/LEDGER.jsonl and the legs/<leg_id>/** evidence dirs",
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
    print("SELFCHECK %s" % ("PASS" if not problems else "FAIL"))
    for problem in problems[:6]:
        print("  " + problem)
    return 0 if not problems else 1


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", required=True, choices=("pins", "package", "manifest", "check"))
    parser.add_argument("--content-commit", default=None)
    parser.add_argument("--package-commit", default=None)
    parser.add_argument("--frozen-at", default=None)
    parser.add_argument("--manifest-sha256", default="")
    parser.add_argument("--prior-rev9-manifest-sha256", default="")
    parser.add_argument("--prefix-lines", type=int, default=0)
    parser.add_argument("--prefix-bytes", type=int, default=0)
    parser.add_argument("--prefix-sha256", default="")
    parser.add_argument("--draft", action="store_true",
                        help="write a pre-freeze draft package (identity_frame=draft)")
    args = parser.parse_args(argv)
    if args.stage == "pins":
        return stage_pins(args)
    if args.stage == "package":
        return stage_package(args)
    if args.stage == "manifest":
        return stage_manifest(args)
    return stage_check(args)


if __name__ == "__main__":
    sys.exit(main())
