#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Freeze the revision-9 criteria package.

Writes, in this order (each later file pins the earlier ones, so nothing is self-referential):

  1. legs/_prior-epoch-r84-rev8/MANIFEST.sha256   read-only census of the 35 revision-8 legs
  2. freeze.json                                  identities + epoch + Gate 0-ENTRY/BYTE record
  3. checks/check-pins.json                       every frozen file + appendix-C + freeze pin
  4. freeze.txt                                   human-readable freeze record
  5. MANIFEST.sha256                              the whole package, sha256sum -c clean

``--frozen-at`` must be the UTC instant of the freeze commit (or slightly before it).  The
script refuses to run if any revision-9 leg directory or LEDGER row already exists.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # .../rev9
EV = os.path.dirname(ROOT)                        # .../2026-11-06-r84-...


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def ident(rel):
    p = os.path.join(ROOT, rel)
    raw = open(p, "rb").read()
    return {"sha256": hashlib.sha256(raw).hexdigest(),
            "lines": len(raw.decode("utf-8").splitlines()),
            "bytes": len(raw)}


def canonical_pretty(obj):
    """The serialization the file itself uses (indent=2 + one LF); equals the file sha256."""
    return hashlib.sha256((json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
                          .encode("utf-8")).hexdigest()


def canonical(obj):
    """The checker's ``canonical_sha256``: sort_keys, compact separators, no trailing newline."""
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frozen-at", required=True, help="UTC instant, e.g. 2026-11-09T07:00:00Z")
    ap.add_argument("--r83", required=True)
    ap.add_argument("--rev8-criteria", required=True)
    ap.add_argument("--rev8-freeze-txt", required=True)
    ap.add_argument("--gate0-entry", required=True, help="manifest.json of Gate 0-ENTRY")
    ap.add_argument("--gate0-byte", required=True, help="manifest.json of Gate 0-BYTE")
    ap.add_argument("--generator-report", required=True, help="text of two generator runs")
    ap.add_argument("--freeze-commit", default=None,
                    help="40-hex commit that carries this freeze record (identity commit B); "
                         "written as freeze_commit= so rule_8 can stamp legs")
    ap.add_argument("--rev8-pins", required=True,
                    help="revision-8 check-pins.json (read-only): legacy_expectations + owner_rulings")
    args = ap.parse_args()

    # ---- 0. refuse to freeze an epoch that already has legs ---------------------------
    legs_dir = os.path.join(ROOT, "legs")
    # a leg directory is one that carries leg.txt; ``scripts/`` and ``_*`` are not legs
    leg_names = [n for n in sorted(os.listdir(legs_dir))
                 if os.path.isdir(os.path.join(legs_dir, n)) and not n.startswith("_")
                 and os.path.isfile(os.path.join(legs_dir, n, "leg.txt"))]
    ledger = os.path.join(legs_dir, "LEDGER.jsonl")
    ledger_rows = 0
    if os.path.isfile(ledger):
        ledger_rows = sum(1 for l in open(ledger, encoding="utf-8") if l.strip())
    if leg_names or ledger_rows:
        raise SystemExit("refusing to freeze: %d leg dirs / %d LEDGER rows already exist"
                         % (len(leg_names), ledger_rows))

    # ---- 1. census of the revision-8 legs (read-only; nothing is moved) --------------
    rev8_legs = os.path.join(EV, "legs")
    prior = []
    for name in sorted(os.listdir(rev8_legs)):
        p = os.path.join(rev8_legs, name)
        if not os.path.isdir(p) or name.startswith("_"):
            continue
        raw = os.path.join(p, "raw.jsonl")
        if not os.path.isfile(raw):
            continue
        prior.append((name, sha_file(raw), os.path.getsize(raw)))
    prior_dir = os.path.join(ROOT, "legs", "_prior-epoch-r84-rev8")
    os.makedirs(prior_dir, exist_ok=True)
    manifest_lines = ["# revision-8 (epoch r84-rev8) leg census taken at the revision-9 freeze",
                      "# read-only: the 35 directories stay where they are and keep their bytes;",
                      "# this file is the archive anchor G1.5 needs, not a move.",
                      "# legs=%d" % len(prior)]
    for name, sha, size in prior:
        manifest_lines.append("%s  %d  %s" % (sha, size, name))
    manifest_path = os.path.join(prior_dir, "MANIFEST.sha256")
    open(manifest_path, "w", encoding="utf-8").write("\n".join(manifest_lines) + "\n")
    manifest_rel = "legs/_prior-epoch-r84-rev8/MANIFEST.sha256"
    manifest_sha = sha_file(manifest_path)

    # ---- 2. freeze.json --------------------------------------------------------------
    crit = json.load(open(os.path.join(ROOT, "criteria.json"), encoding="utf-8"))
    rev8pins = json.load(open(args.rev8_pins, encoding="utf-8"))
    ge = json.load(open(args.gate0_entry, encoding="utf-8"))
    gb = json.load(open(args.gate0_byte, encoding="utf-8"))
    gen_text = open(args.generator_report, encoding="utf-8").read()
    m = re.search(r"merged_sha256\s+([0-9a-f]{64})", gen_text)
    gen_runs = re.findall(r"merged_sha256\s+([0-9a-f]{64})", gen_text)
    if len(gen_runs) != 2 or len(set(gen_runs)) != 1:
        raise SystemExit("generator report must contain two identical merged_sha256 runs, got %r"
                         % (gen_runs,))
    lm = re.search(r"merged_lines\s+(\d+)", gen_text)
    bm = re.search(r"merged_bytes\s+(\d+)", gen_text)
    leaf = re.search(r"leaf_diff\(R83\)\s+changed=(\d+) added=(\d+) deleted=(\d+)", gen_text)
    leaf8 = re.search(r"leaf_diff\(v8\)\s+changed=(\d+) added=(\d+) deleted=(\d+)", gen_text)
    ops = re.search(r"ops\s+(\d+) \{'replace': (\d+), 'add': (\d+)\}", gen_text)

    freeze = {
        "schema_version": "r84-freeze-v1",
        "round": "R84",
        "criteria_version": "r84-v9",
        "revision": 9,
        "epoch": "r84-rev9",
        "directory": "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev9",
        "frozen_at_utc": args.frozen_at,
        "freeze_commit": args.freeze_commit,
        "frozen_before_any_leg_of_epoch": True,
        "frozen_before_any_r84_leg": False,
        "measurement_legs_at_freeze": 0,
        "measurement_legs_at_freeze_prior_epochs": len(prior),
        "r84_measurement_data_in_repo": False,
        "supersedes": {
            "revision": 8,
            "freeze_txt": ident_abs(args.rev8_freeze_txt),
            "criteria": ident_abs(args.rev8_criteria),
            "freeze_commit": "0de49d9aa7ff5863ca2159becbd603f6364ea9fd",
            "verdict_document": "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/round-r84-verdict.md",
            "note": ("revision 8 的冻结件、35 条腿与判决文档逐字节不变；rev9 不重评它们，"
                     "也不把它们并入本 epoch 的 PASS/FAIL 集合"),
        },
        "prior_epoch_archive": {
            "epoch": "r84-rev8",
            "legs": len(prior),
            "manifest": manifest_rel,
            "manifest_sha256": manifest_sha,
            "read_only": True,
            "note": ("35 个腿目录仍在原处、仍为未跟踪状态、字节未改；本文件只是它们的 sha 清单，"
                     "供 G1.5 的纪元断言与人工复核使用"),
        },
        "inputs": {
            "r83_criteria": dict(ident_abs(args.r83), role="base tree every appendix-C op resolves against"),
            "revision_8_criteria": dict(ident_abs(args.rev8_criteria), role="leaf-diff baseline"),
            "delta": dict(ident("r84-criteria-rev9.md"), role="appendix C (41 ops) + literal thresholds"),
        },
        "merged_criteria": dict(ident("criteria.json"),
                               canonical_sha256=canonical(crit),
                               serialization=("json.dumps(indent=2, ensure_ascii=False) + one trailing LF "
                                             "(byte-identical round-trip of the R83 file)")),
        "generator": {
            "path": "scripts/make_rev9_criteria.py",
            "sha256": sha_file(os.path.join(ROOT, "scripts", "make_rev9_criteria.py")),
            "runs": 2,
            "deterministic": True,
            "merge_version": "r84-v9",
        },
        "ops": {
            "total": int(ops.group(1)) if ops else None,
            "replace": int(ops.group(2)) if ops else None,
            "add": int(ops.group(3)) if ops else None,
            "delete": 0,
            "note": ("revision 8 的 26 个 op 中 op[5] / op[14] / op[21] 的取值已折叠进 rev9 的扩展；"
                     "apply_indep 把每个路径解析到 R83，无法对 revision 8 自己新增的节点再追加"),
        },
        "leaf_counts": {
            "merged": {"lines": int(lm.group(1)) if lm else None,
                       "bytes": int(bm.group(1)) if bm else None},
        },
        "leaf_diff_r83_to_merged": {
            "changed": int(leaf.group(1)) if leaf else None,
            "added": int(leaf.group(2)) if leaf else None,
            "deleted": int(leaf.group(3)) if leaf else None,
        },
        "leaf_diff_revision_8_to_merged": {
            "changed": int(leaf8.group(1)) if leaf8 else None,
            "added": int(leaf8.group(2)) if leaf8 else None,
            "deleted": int(leaf8.group(3)) if leaf8 else None,
            "deleted_paths": [],
            "note": "0 deleted：rev9 不删除任何 revision 8 的叶子（只改文本、加节点、加数组元素）",
        },
        "thresholds": ident("thresholds.json"),
        "thresholds_lineage": {
            "path": "checks/thresholds.json",
            "sha256": ident("checks/thresholds.json")["sha256"],
            "lines": ident("checks/thresholds.json")["lines"],
            "bytes": ident("checks/thresholds.json")["bytes"],
            "recorded_criteria_identity": {"sha256": ident("criteria.json")["sha256"],
                                           "lines": ident("criteria.json")["lines"],
                                           "bytes": ident("criteria.json")["bytes"]},
            "superseded_criteria_identities": [
                {"sha256": "a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56",
                 "lines": 6841, "bytes": 397692, "label": "r84-v8"},
                {"sha256": "424aded18d4dfd82ba57b142d17525c6dc776e6092871276f4c35356d60e75df",
                 "lines": 6841, "bytes": 397691, "label": "r84-v6/v7"},
            ],
            "rule": ("40 个阈值逐值不变；rev9 只重新计算 criteria_line（插入导致的行号漂移）"
                     "并新增 b1_pacing / b1_leg_order_source / 两个 NP id"),
        },
        "checker": {
            "path": "checks/check.py",
            **ident("checks/check.py"),
            "second_impl": dict(ident("checks/second_impl.py")),
            # NOTE: deliberately NOT the identity of checks/check-pins.json - that file pins
            # freeze.json, and recording it back would make the pair oscillate forever.

            "rev9_changes": [
                "G5.7 重写为闭集掩码比较 + span 独立扫描 + payload_probe 三态",
                "G5.8 新增：pipeline entry 记账",
                "G6.14 / G6.15 新增：void/attempt-k 锚与 rerun_index 锚",
                "G2.3 / G2.4 / G2.13：B1 的 8 元素腿序；禁止顶层 -rerunN",
                "G1.5 / G1.11：纪元作用域的冻结断言 + 前置纪元归档清单",
                "G3.5 / G6.2：锚点改按语义名查找（不再硬编码行号）",
                "NP-PLATFORM / NP-BYTE 加入闭集",
                "--mutation-matrix-v9：12 条 + 1 条折叠用例",
            ],
        },
        "gate0_entry_byte": {
            "entry": {"status": ge.get("status"), "manifest": args.gate0_entry.replace(EV + "/", ""),
                      "manifest_sha256": sha_file(args.gate0_entry),
                      "cases": ge.get("cases"), "mismatches": ge.get("mismatches")},
            "byte": {"status": gb.get("status"), "manifest": args.gate0_byte.replace(EV + "/", ""),
                     "manifest_sha256": sha_file(args.gate0_byte),
                     "cases": gb.get("cases"), "mismatches": gb.get("mismatches")},
            "is_a_measurement_leg": False,
            "consumes_rerun_budget": False,
            "must_not_write": ["legs/<leg>", "legs/LEDGER.jsonl"],
        },
        "reproduction": [
            "python3 -B rev9/scripts/make_rev9_criteria.py --r83 <R83 criteria.json> "
            "--delta rev9/r84-criteria-rev9.md --out rev9/criteria.json   # twice, same sha256",
            "python3 -B rev9/scripts/make_rev9_thresholds.py --v8 ../thresholds.json "
            "--criteria rev9/criteria.json --v8-criteria ../criteria.json --out rev9/thresholds.json",
            "cmp rev9/thresholds.json rev9/checks/thresholds.json",
            "python3 -B rev9/scripts/make_rev9_freeze.py --frozen-at <UTC> ...",
            "python3 -B rev9/checks/check.py --mutation-matrix-v9 --self-test --crosscheck "
            "--legacy-r83 --r83-root /private/tmp/r83-construction/wt",
            "python3 -B rev9/scripts/selfcheck.py",
        ],
    }
    freeze_path = os.path.join(ROOT, "freeze.json")
    open(freeze_path, "w", encoding="utf-8").write(
        json.dumps(freeze, indent=2, ensure_ascii=False) + "\n")

    # ---- 3. check-pins.json ----------------------------------------------------------
    pins = {
        "schema": "r84-check-pins-v1",
        "revision": 9,
        "epoch": "r84-rev9",
        "thresholds": dict(ident("checks/thresholds.json"), path="checks/thresholds.json"),
        "criteria": dict(ident("criteria.json"), path="criteria.json"),
        "second_impl": dict(ident("checks/second_impl.py"), path="checks/second_impl.py"),
        "freeze_json": dict(ident("freeze.json"), path="freeze.json",
                            frozen_at_utc=freeze["frozen_at_utc"],
                            frozen_before_any_r84_leg=False,
                            frozen_before_any_leg_of_epoch=True,
                            epoch="r84-rev9",
                            prior_epoch_archive={"manifest": manifest_rel,
                                                 "sha256": manifest_sha,
                                                 "legs": len(prior)},
                            merged_criteria={
                                "path": "criteria.json",
                                "sha256": ident("criteria.json")["sha256"],
                                "lines": ident("criteria.json")["lines"],
                                "bytes": ident("criteria.json")["bytes"],
                                "canonical_sha256": canonical_pretty(crit)}),
        "r83_criteria": {
            "glob": "docs/performance-review/*r83-local-lease-revocation-decisive/criteria.json",
            "date_glob_is_not_assumed": True,
            **{k: v for k, v in ident_abs(args.r83).items() if k in ("sha256", "lines", "bytes")},
        },
        "frozen_files": {},
        "legacy_expectations": rev8pins.get("legacy_expectations") or {},
        "owner_rulings": rev8pins.get("owner_rulings") or {},
        "legacy_source": {
            "note": ("legacy_expectations / owner_rulings 逐字继承 revision 8 的 check-pins.json："
                     "它们描述的是 R83 的只读回归数字，rev9 一个数字都没改"),
        },
    }
    # appendix C pin
    text = open(os.path.join(ROOT, "r84-criteria-rev9.md"), encoding="utf-8").read()
    block = None
    for m in re.finditer(r"```json\n(.*?)```", text, re.S):
        try:
            obj = json.loads(m.group(1))
        except ValueError:
            continue
        if isinstance(obj, dict) and "post_merge_assertions" in obj:
            block = (m.group(1), obj)
            break
    if block is None:
        raise SystemExit("appendix C not found")
    raw_block, ap_obj = block
    inline = None
    hits = [json.loads(m.group(1)) for m in re.finditer(r"```json\n(.*?)```", text, re.S)
            if m.group(1).strip().startswith("{") and '"thresholds"' in m.group(1)]
    for h in hits:
        if isinstance(h, dict) and list(h.keys()) == ["thresholds"]:
            inline = h["thresholds"]
    if inline is None:
        raise SystemExit("literal thresholds block not found")
    thr_doc = json.load(open(os.path.join(ROOT, "thresholds.json"), encoding="utf-8"))
    pins["appendix_c"] = {
        "path": "r84-criteria-rev9.md",
        "sha256": sha_file(os.path.join(ROOT, "r84-criteria-rev9.md")),
        "selector": "single ```json fenced block whose top-level keys include 'post_merge_assertions'",
        "block_sha256": hashlib.sha256(raw_block.encode("utf-8")).hexdigest(),
        "operations": len(ap_obj["operations"]),
        "post_merge_assertions": len(ap_obj["post_merge_assertions"]),
        "assertion_ids": [a["id"] for a in ap_obj["post_merge_assertions"]],
        "assertions_sha256": canonical(ap_obj["post_merge_assertions"]),
        "inline_thresholds_sha256": canonical(inline),
        "inline_thresholds_equals_pin": inline == thr_doc["thresholds"],
        "merge_version": ap_obj.get("merge_version"),
        "ops_folded_from_revision_8": [5, 14, 21],
    }
    for rel in ("criteria.json", "thresholds.json", "checks/thresholds.json",
                "checks/check.py", "checks/second_impl.py", "checks/README.md",
                "r84-criteria-rev9.md", "protocol.md", "gate0.md", "adversarial.md",
                "README.md", "H-decisions.md", "legs/plan.txt", "legs/drivers.sha256",
                "legs/LEDGER.jsonl", "freeze.json", manifest_rel,
                "gate0/entry-parity/manifest.json", "gate0/byte-spans/manifest.json"):
        p = os.path.join(ROOT, rel)
        if os.path.isfile(p):
            pins["frozen_files"][rel] = ident(rel)
    pins_path = os.path.join(ROOT, "checks", "check-pins.json")
    open(pins_path, "w", encoding="utf-8").write(json.dumps(pins, indent=2, ensure_ascii=False) + "\n")

    # ---- 4. freeze.txt ---------------------------------------------------------------
    lines = [
        "r84 判据冻结清单（criteria revision 9）",
        "",
        "round=r84",
        "epoch=r84-rev9",
        "title=本地租约撤销的决策关键子集：修正 R82 的 6 项判据缺陷后，执行性能 A/C/F 三臂、retention 与崩溃恢复 CR-1…CR-4（含 CR-2）",
        "kind=独立验证轮（判据修复 + 性能三臂 + retention + 崩溃恢复子集；不做全矩阵重跑）",
        "branch=fix/r82-local-lease-revocation",
        "base_commit=ea63e9f69ba07458cdf150b1dc1c967faf1c61de",
        "candidate_commit=e5607b143ec2101628c7972a680a6362c9869965",
        "candidate_parent=5f811433645010a352444c1101f255721a873c5e",
        "",
        "revision=9",
        "supersedes_freeze_sha256=a6b30dbb9c5ca11b89523d1165953633bc31c79cb0bcea3a1d52288e7cd76acf",
        "supersedes_freeze_commit=0de49d9aa7ff5863ca2159becbd603f6364ea9fd",
        "revision_reason=revision 8 的 campaign 在 35/84 腿终止且三条独立充分理由判不可合入（round-r84-verdict.md）；revision 9 修 G5.7（checker 自增约束）、恢复 void_conditions[1] 可达性、给出同槽位 rerun 布局，并要求重跑自己的完整 84 腿",
        "user_authorization_quote=/perf-iteration 不用问我，你能自动执行，就自动执行，所有的能力都授权你执行",
        "",
        "=" * 81,
        "一、判据冻结（rule_7 只对本段求值）",
        "=" * 81,
        "",
        "frozen_at_utc=%s" % args.frozen_at,
        "freeze_commit=%s" % (args.freeze_commit or "PENDING_IDENTITY_COMMIT"),
        "frozen_before_any_leg_of_epoch=true",
        "frozen_before_any_r84_leg=false（revision 8 的 35 条腿已存在；本 epoch 一条腿都没有）",
        "measurement_legs_at_freeze=0",
        "measurement_legs_at_freeze_prior_epochs=%d" % len(prior),
        "prior_epoch_manifest=%s sha256=%s legs=%d" % (manifest_rel, manifest_sha, len(prior)),
        "legs_LEDGER_rows_at_freeze=0",
        "campaign_legs=%d" % int(json.load(open(os.path.join(ROOT, "thresholds.json"),
                                               encoding="utf-8"))["derived_limits"]
                                         ["campaign_legs_total"]["value"]),
        "",
        "criteria_version=r84-v9",
        "merge_version=r84-v9",
        "ops_total=%s replace=%s add=%s delete=0"
        % (freeze["ops"]["total"], freeze["ops"]["replace"], freeze["ops"]["add"]),
        "leaf_diff_r83_to_merged=changed=%s added=%s deleted=%s"
        % (freeze["leaf_diff_r83_to_merged"]["changed"],
           freeze["leaf_diff_r83_to_merged"]["added"],
           freeze["leaf_diff_r83_to_merged"]["deleted"]),
        "leaf_diff_revision_8_to_merged=changed=%s added=%s deleted=%s"
        % (freeze["leaf_diff_revision_8_to_merged"]["changed"],
           freeze["leaf_diff_revision_8_to_merged"]["added"],
           freeze["leaf_diff_revision_8_to_merged"]["deleted"]),
        "",
        "--- 内容文件（sha256 / lines / bytes；一律现算，不抄写）---",
    ]
    for rel in ("criteria.json", "thresholds.json", "checks/thresholds.json",
                "checks/check.py", "checks/second_impl.py", "checks/check-pins.json",
                "r84-criteria-rev9.md", "protocol.md", "gate0.md", "adversarial.md",
                "README.md", "H-decisions.md", "legs/plan.txt", "legs/drivers.sha256",
                "legs/LEDGER.jsonl", "freeze.json"):
        i = ident(rel)
        lines.append("%-28s sha256=%s lines=%d bytes=%d" % (rel, i["sha256"], i["lines"], i["bytes"]))
    lines += [
        "",
        "criteria_identity=%s lines=%s bytes=%s"
        % (freeze["merged_criteria"]["sha256"], freeze["merged_criteria"]["lines"],
           freeze["merged_criteria"]["bytes"]),
        "delta_sha256=%s" % freeze["inputs"]["delta"]["sha256"],
        "appendix_c_block_sha256=%s ops=%d assertions=%d"
        % (pins["appendix_c"]["block_sha256"], pins["appendix_c"]["operations"],
           pins["appendix_c"]["post_merge_assertions"]),
        "",
        "--- 40 个阈值（逐值与 revision 8 相同）---",
    ]
    for e in thr_doc["entries"]:
        lines.append("%-30s value=%-8s criteria_line=%-6d"
                     % (e["name"], json.dumps(e["value"]), e["criteria_line"]))
    lines += [
        "",
        "--- 驱动与二进制 ---",
        "drivers_sha256=legs/drivers.sha256 sha256=%s lines=%d bytes=%d"
        % (ident("legs/drivers.sha256")["sha256"], ident("legs/drivers.sha256")["lines"],
           ident("legs/drivers.sha256")["bytes"]),
        "harness=legs/scripts/harness/issue28/（rev9 自有副本；runner.py 已修 batch 分类顺序）",
        "candidate_changed=false（候选 e5607b14 未改动一个字节）",
        "",
        "--- Gate 0-ENTRY / Gate 0-BYTE ---",
        "gate0_entry=%s cases=%s manifest_sha256=%s"
        % (ge.get("status"), ge.get("cases"), pins["frozen_files"]["gate0/entry-parity/manifest.json"]["sha256"]),
        "gate0_byte=%s cases=%s manifest_sha256=%s"
        % (gb.get("status"), gb.get("cases"), pins["frozen_files"]["gate0/byte-spans/manifest.json"]["sha256"]),
        "gate0_is_measurement_leg=false",
        "",
        "--- 非回溯 ---",
        "revision_8_unchanged=true（冻结件、35 条腿、round-r84-verdict.md、corrigendum-1.md 逐字节不变）",
        "revision_9_reuses_revision_8_legs=false（必须跑自己的 84 腿）",
        "",
        "--- 复现 ---",
    ]
    for r in freeze["reproduction"]:
        lines.append("  $ " + r)
    ftxt = "\n".join(lines) + "\n"
    open(os.path.join(ROOT, "freeze.txt"), "w", encoding="utf-8").write(ftxt)

    # ---- 5. package manifest ---------------------------------------------------------
    entries = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, ROOT)
            # skip only the package manifest itself; the nested prior-epoch manifest IS part
            # of the package and must be listed
            if rel == "MANIFEST.sha256":
                continue
            entries.append((sha_file(p), rel))
    entries.sort(key=lambda t: t[1])
    open(os.path.join(ROOT, "MANIFEST.sha256"), "w", encoding="utf-8").write(
        "\n".join("%s  %s" % (s, r) for s, r in entries) + "\n")

    print("prior legs            %d" % len(prior))
    print("prior manifest        %s" % manifest_sha[:16])
    print("freeze.json           %s" % sha_file(freeze_path)[:16])
    print("check-pins.json       %s" % sha_file(pins_path)[:16])
    print("freeze.txt            %s" % sha_file(os.path.join(ROOT, "freeze.txt"))[:16])
    print("package files         %d" % len(entries))
    print("MANIFEST.sha256       %s" % sha_file(os.path.join(ROOT, "MANIFEST.sha256"))[:16])
    return 0


def ident_abs(p):
    raw = open(p, "rb").read()
    return {"path": p, "sha256": hashlib.sha256(raw).hexdigest(),
            "lines": len(raw.decode("utf-8").splitlines()), "bytes": len(raw)}


if __name__ == "__main__":
    sys.exit(main())
