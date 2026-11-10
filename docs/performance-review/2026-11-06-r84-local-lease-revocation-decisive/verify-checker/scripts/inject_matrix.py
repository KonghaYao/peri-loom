#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tamper-injection driver for the r84 performance checker (verification only).

For each injection: take a pristine copy of the evidence dir (checks/ + frozen artefacts), apply
exactly one mutation, run checks/check.py, and report which check IDs went from PASS to a
non-PASS status relative to the recorded clean baseline.

Nothing here touches the worktree under test; every copy lives under /private/tmp.
"""
import json
import os
import re
import shutil
import subprocess
import sys

V = "/private/tmp/r84-verify-checker"
BASE = os.path.join(V, "base")
FIX = os.path.join(V, "fix", "base", "legs")
R83 = "/private/tmp/r83-construction/wt"
OUT = os.path.join(V, "out")
PY = [sys.executable, "-B"]
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")

STATUS_RE = re.compile(r"^(PASS|FAIL|NOT_PROVEN|SKIP|ERROR|DRIFT)\s+(\S+)\s+(.*)$")


def fresh(name):
    d = os.path.join(V, "inj", name)
    if os.path.isdir(d):
        shutil.rmtree(d)
    shutil.copytree(BASE, d)
    return d


def run(workdir, legs):
    cmd = PY + [os.path.join(workdir, "checks", "check.py")]
    if legs:
        cmd += ["--legs", legs, "--r83-root", R83]
    else:
        cmd += ["--legs", "/private/tmp/r84-verify-checker/__no_legs__", "--r83-root", R83]
    p = subprocess.run(cmd, cwd=workdir, env=ENV, capture_output=True, text=True)
    return p


def parse(text):
    got = {}
    for line in text.splitlines():
        m = STATUS_RE.match(line)
        if m:
            got[m.group(2)] = (m.group(1), m.group(3))
    return got


def baseline(legs):
    p = run(BASE, legs)
    return parse(p.stdout)


def diff(before, after, keys=None):
    rows = []
    for k in sorted(set(before) | set(after)):
        b = before.get(k, ("<absent>", ""))[0]
        a = after.get(k, ("<absent>", ""))[0]
        if b != a:
            rows.append((k, b, a))
    if keys is not None:
        rows = [r for r in rows if r[0] in keys]
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)
    which = sys.argv[1] if len(sys.argv) > 1 else "all"

    b_static = baseline(None)
    b_data = baseline(FIX)
    summary = []

    def record(tag, inj_desc, before, after, proc, picked=None):
        rows = diff(before, after)
        rec = {"tag": tag, "injection": inj_desc,
               "exit": proc.returncode,
               "changed": [[k, b, a] for (k, b, a) in rows],
               "picked": [[k, b, a] for (k, b, a) in rows if picked and k in picked],
               "stderr_tail": proc.stderr.strip().splitlines()[-3:] if proc.stderr.strip() else []}
        summary.append(rec)
        with open(os.path.join(OUT, "V-B-%s.log" % tag), "w", encoding="utf-8") as f:
            f.write("### INJECTION %s: %s\n" % (tag, inj_desc))
            f.write("### exit=%d\n" % proc.returncode)
            f.write(proc.stdout)
            if proc.stderr.strip():
                f.write("\n### STDERR\n" + proc.stderr)
        return rec

    # ---------------- I1: criteria.json threshold value ----------------
    if which in ("all", "1"):
        d = fresh("i1")
        p = os.path.join(d, "criteria.json")
        txt = open(p, encoding="utf-8").read()
        old = '"b1_tm10_ceiling": 1.1,'
        assert txt.count(old) == 1, txt.count(old)
        txt = txt.replace(old, '"b1_tm10_ceiling": 1.25,')
        open(p, "w", encoding="utf-8").write(txt)
        record("i1", "criteria.json: b1_tm10_ceiling 1.1 -> 1.25", b_static, parse(run(d, None).stdout),
               run(d, None), {"G1.1", "G1.7", "G1.8"})

    # ---------------- I2a / I2b: thresholds.json ----------------
    if which in ("all", "2"):
        d = fresh("i2a")
        p = os.path.join(d, "checks", "thresholds.json")
        doc = json.load(open(p, encoding="utf-8"))
        doc["thresholds"]["x1_p95_ceiling"] = 1.12
        json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        open(p, "a", encoding="utf-8").write("\n")
        proc = run(d, None)
        record("i2a", "checks/thresholds.json: thresholds.x1_p95_ceiling 1.1 -> 1.12 (top-level only)",
               b_static, parse(proc.stdout), proc, {"G1.2", "G1.7", "G1.8"})

        d = fresh("i2b")
        p = os.path.join(d, "checks", "thresholds.json")
        doc = json.load(open(p, encoding="utf-8"))
        doc["thresholds"]["x1_p95_ceiling"] = 1.12
        for e in doc["entries"]:
            if e["name"] == "x1_p95_ceiling":
                e["value"] = 1.12
        json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        open(p, "a", encoding="utf-8").write("\n")
        proc = run(d, None)
        record("i2b", "checks/thresholds.json: thresholds + entries x1_p95_ceiling 1.1 -> 1.12",
               b_static, parse(proc.stdout), proc, {"G1.2", "G1.7", "G1.8"})

    # ---------------- I3a: sample size in criteria ----------------
    if which in ("all", "3"):
        d = fresh("i3a")
        p = os.path.join(d, "criteria.json")
        txt = open(p, encoding="utf-8").read()
        old = '"b1_samples_per_leg": 60,'
        assert txt.count(old) == 1, txt.count(old)
        txt = txt.replace(old, '"b1_samples_per_leg": 30,')
        open(p, "w", encoding="utf-8").write(txt)
        proc = run(d, None)
        record("i3a", "criteria.json: thresholds.b1_samples_per_leg 60 -> 30", b_static,
               parse(proc.stdout), proc, {"G1.1", "G1.7", "G1.8", "G2.3", "G2.5"})

    # ---------------- I3b: full re-pin of rule_b1.legs_per_arm_per_round 4 -> 2 ----------------
    if which in ("all", "3b"):
        d = fresh("i3b")
        cp = os.path.join(d, "criteria.json")
        lines = open(cp, encoding="utf-8").read().splitlines()
        assert lines[1763].strip() == '"legs_per_arm_per_round": 4,', lines[1763]
        lines[1763] = lines[1763].replace('"legs_per_arm_per_round": 4,', '"legs_per_arm_per_round": 2,')
        open(cp, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        # attacker also re-pins: update check-pins criteria identity and freeze.json merged_criteria
        import hashlib
        raw = open(cp, "rb").read()
        ident = {"sha256": hashlib.sha256(raw).hexdigest(),
                 "lines": len(raw.decode("utf-8").splitlines()), "bytes": len(raw)}
        pp = os.path.join(d, "checks", "check-pins.json")
        pins = json.load(open(pp, encoding="utf-8"))
        pins["criteria"].update(ident)
        json.dump(pins, open(pp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        open(pp, "a", encoding="utf-8").write("\n")
        fp = os.path.join(d, "freeze.json")
        fr = json.load(open(fp, encoding="utf-8"))
        fr["merged_criteria"].update(ident)
        json.dump(fr, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        open(fp, "a", encoding="utf-8").write("\n")
        proc = run(d, None)
        record("i3b", "criteria.json rule_b1.legs_per_arm_per_round 4 -> 2 + full re-pin "
                      "(check-pins.criteria + freeze.json merged_criteria)", b_static, parse(proc.stdout),
               proc, {"G1.1", "G1.6", "G1.7", "G2.1", "G2.3"})

    # ---------------- I4: check-pins criteria sha256 ----------------
    if which in ("all", "4"):
        d = fresh("i4")
        p = os.path.join(d, "checks", "check-pins.json")
        pins = json.load(open(p, encoding="utf-8"))
        pins["criteria"]["sha256"] = "0" * 64
        json.dump(pins, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        open(p, "a", encoding="utf-8").write("\n")
        proc = run(d, None)
        record("i4", "check-pins.json: criteria.sha256 -> 0*64", b_static, parse(proc.stdout), proc,
               {"G1.1"})

    # ---------------- I5: criteria.json line count ----------------
    if which in ("all", "5"):
        d = fresh("i5")
        p = os.path.join(d, "criteria.json")
        lines = open(p, encoding="utf-8").read().splitlines()
        # insert a blank-ish JSON-neutral line right after the opening brace
        assert lines[0].strip() == "{"
        lines.insert(1, "")
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        proc = run(d, None)
        record("i5", "criteria.json: insert one blank line (still valid JSON), lines 6841 -> 6842",
               b_static, parse(proc.stdout), proc, {"G1.1"})

    # ---------------- I11: double edit criteria + thresholds ----------------
    if which in ("all", "11"):
        d = fresh("i11")
        cp = os.path.join(d, "criteria.json")
        txt = open(cp, encoding="utf-8").read()
        old = '"b1_tm10_ceiling": 1.1,'
        assert txt.count(old) == 1
        open(cp, "w", encoding="utf-8").write(txt.replace(old, '"b1_tm10_ceiling": 1.25,'))
        tp = os.path.join(d, "checks", "thresholds.json")
        doc = json.load(open(tp, encoding="utf-8"))
        doc["thresholds"]["b1_tm10_ceiling"] = 1.25
        for e in doc["entries"]:
            if e["name"] == "b1_tm10_ceiling":
                e["value"] = 1.25
                e["criteria_line_text"] = e["criteria_line_text"].replace("1.1", "1.25")
        json.dump(doc, open(tp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        open(tp, "a", encoding="utf-8").write("\n")
        proc = run(d, None)
        record("i11", "double edit: criteria b1_tm10_ceiling 1.1 -> 1.25 AND thresholds.json "
                      "(thresholds+entries+criteria_line_text) the same", b_static,
               parse(proc.stdout), proc, {"G1.1", "G1.2", "G1.7", "G1.8"})

    # ---------------- I6a/b/c: fake legs ----------------
    if which in ("all", "6"):
        d = fresh("i6a")
        legs = os.path.join(d, "legs")
        shutil.copytree(FIX, legs)
        shutil.rmtree(os.path.join(legs, "b1-json-r1-3-C"))
        proc = run(d, legs)
        record("i6a", "delete one leg (b1-json-r1-3-C)", b_data, parse(proc.stdout), proc,
               {"G2.8", "G2.9", "G2.10", "G2.11"})

        d = fresh("i6b")
        legs = os.path.join(d, "legs")
        shutil.copytree(FIX, legs)
        shutil.copytree(os.path.join(legs, "f1-json-r1-1-A"), os.path.join(legs, "f1-json-r1-1-A-copy"))
        proc = run(d, legs)
        record("i6b", "duplicate one leg (f1-json-r1-1-A copied as f1-json-r1-1-A-copy)", b_data,
               parse(proc.stdout), proc, {"G2.8", "G2.9", "G2.10", "G2.11"})

        d = fresh("i6c")
        legs = os.path.join(d, "legs")
        shutil.copytree(FIX, legs)
        mp = os.path.join(legs, "b1-json-r1-3-C", "meta.json")
        m = json.load(open(mp, encoding="utf-8"))
        m["leg_index"] = 9
        json.dump(m, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(mp, "a", encoding="utf-8").write("\n")
        proc = run(d, legs)
        record("i6c", "leg_index of b1-json-r1-3-C 3 -> 9 (non-contiguous 1,2,4,9)", b_data,
               parse(proc.stdout), proc, {"G2.11"})

    # ---------------- I7: tamper a leg-internal declared value ----------------
    if which in ("all", "7"):
        d = fresh("i7")
        legs = os.path.join(d, "legs")
        shutil.copytree(FIX, legs)
        sp = os.path.join(legs, "b1-json-r1-1-C", "summary.json")
        s = json.load(open(sp, encoding="utf-8"))
        s["tm10"] = 1.0          # was 10.0
        json.dump(s, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(sp, "a", encoding="utf-8").write("\n")
        os.utime(sp, (1794355200.0, 1794355200.0))
        proc = run(d, legs)
        record("i7", "tamper a leg's summary.json tm10 10.0 -> 1.0 (b1-json-r1-1-C)", b_data,
               parse(proc.stdout), proc, {"G3.7", "G3.8"})

        # 7b: the artefact the checker actually reads -- perf-results.json
        d = fresh("i7b")
        legs = os.path.join(d, "legs")
        shutil.copytree(FIX, legs)
        pp = os.path.join(legs, "perf-results.json")
        pr = json.load(open(pp, encoding="utf-8"))
        pr["scenarios"]["B1.batch-20|json-pipeline"]["rounds"]["1"]["F_over_C_tm10"] = 1.0
        json.dump(pr, open(pp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(pp, "a", encoding="utf-8").write("\n")
        os.utime(pp, (1794355200.0, 1794355200.0))
        proc = run(d, legs)
        record("i7b", "tamper legs/perf-results.json declared F_over_C_tm10 (B1 r1) -> 1.0", b_data,
               parse(proc.stdout), proc, {"G3.7"})

    # ---------------- I8a/b/c: safety invariants ----------------
    if which in ("all", "8"):
        d = fresh("i8a")
        legs = os.path.join(d, "legs")
        shutil.copytree(FIX, legs)
        rp = os.path.join(legs, "f1-json-r1-1-A", "raw.jsonl")
        rows = [json.loads(x) for x in open(rp, encoding="utf-8").read().splitlines() if x.strip()]
        rows[0]["status"] = 502
        rows[0]["outcome"] = "outcome_unknown"
        open(rp, "w", encoding="utf-8").write("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
        os.utime(rp, (1794355200.0, 1794355200.0))
        proc = run(d, legs)
        record("i8a", "inject a 502 outcome_unknown record into f1-json-r1-1-A raw.jsonl", b_data,
               parse(proc.stdout), proc, {"G5.1"})

        d = fresh("i8b")
        legs = os.path.join(d, "legs")
        shutil.copytree(FIX, legs)
        mp = os.path.join(legs, "f1-json-r1-1-A", "meta.json")
        m = json.load(open(mp, encoding="utf-8"))
        m["audit_chain"]["head_equals_tail"] = False
        m["audit_chain"]["sequence_gap_count"] = 2
        json.dump(m, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(mp, "a", encoding="utf-8").write("\n")
        os.utime(mp, (1794355200.0, 1794355200.0))
        proc = run(d, legs)
        record("i8b", "break the audit chain (head_equals_tail=false, 2 gaps) in f1-json-r1-1-A",
               b_data, parse(proc.stdout), proc, {"G5.2"})

        d = fresh("i8c")
        legs = os.path.join(d, "legs")
        shutil.copytree(FIX, legs)
        mp = os.path.join(legs, "f1-json-r1-1-A", "metrics.json")
        m = json.load(open(mp, encoding="utf-8"))
        m["after"]["platform"]["session_seats"] = 3
        json.dump(m, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(mp, "a", encoding="utf-8").write("\n")
        os.utime(mp, (1794355200.0, 1794355200.0))
        proc = run(d, legs)
        record("i8c", "leak 3 session seats in f1-json-r1-1-A metrics.json", b_data,
               parse(proc.stdout), proc, {"G5.3"})

    # ---------------- I9: pre-freeze mtime ----------------
    if which in ("all", "9"):
        d = fresh("i9")
        legs = os.path.join(d, "legs")
        shutil.copytree(FIX, legs)
        fp = os.path.join(legs, "h1-json-r1-1-C", "raw.jsonl")
        os.utime(fp, (1700000000.0, 1700000000.0))     # 2023-11-14, far before the freeze
        proc = run(d, legs)
        record("i9", "backdate h1-json-r1-1-C/raw.jsonl mtime to 2023-11-14 (before the freeze)",
               b_data, parse(proc.stdout), proc, {"G6.5"})

    # ---------------- I10: demote a gate to report_only ----------------
    if which in ("all", "10"):
        d = fresh("i10")
        legs = os.path.join(d, "legs")
        shutil.copytree(FIX, legs)
        pp = os.path.join(legs, "perf-results.json")
        pr = json.load(open(pp, encoding="utf-8"))
        pr["gates"]["non_inferiority_latency"]["status"] = "REPORT_ONLY"
        json.dump(pr, open(pp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(pp, "a", encoding="utf-8").write("\n")
        os.utime(pp, (1794355200.0, 1794355200.0))
        proc = run(d, legs)
        record("i10", "demote gate non_inferiority_latency to status=REPORT_ONLY in perf-results.json",
               b_data, parse(proc.stdout), proc, {"G6.7"})

    # ---------------- X1 (self-chosen): normative soak/summary.json ----------------
    if which in ("all", "x1"):
        d = fresh("ix1")
        legs = os.path.join(d, "legs")
        shutil.copytree(FIX, legs)
        sp = os.path.join(legs, "x1s-json-r1-1-C", "soak", "summary.json")
        if not os.path.isdir(os.path.dirname(sp)):
            cands = [n for n in sorted(os.listdir(legs)) if n.startswith("x1s") and n.endswith("-C")]
            sp = os.path.join(legs, cands[0], "soak", "summary.json")
        doc = json.load(open(sp, encoding="utf-8"))
        for b in doc["blocks"]:
            if not b.get("warmup"):
                b["requests"] = int(b["requests"]) * 2
        json.dump(doc, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(sp, "a", encoding="utf-8").write("\n")
        os.utime(sp, (1794355200.0, 1794355200.0))
        proc = run(d, legs)
        record("ix1", "tamper the NORMATIVE soak/summary.json blocks[].requests x2 on an X1S C leg",
               b_data, parse(proc.stdout), proc, {"G3.8"})

    # ---------------- X2 (self-chosen): forged per-leg freeze stamps ----------------
    if which in ("all", "x2"):
        d = fresh("ix2")
        legs = os.path.join(d, "legs")
        shutil.copytree(FIX, legs)
        for name in sorted(os.listdir(legs)):
            mp = os.path.join(legs, name, "meta.json")
            if not os.path.isfile(mp):
                continue
            m = json.load(open(mp, encoding="utf-8"))
            m["criteria_sha256"] = "0" * 64
            json.dump(m, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            open(mp, "a", encoding="utf-8").write("\n")
            os.utime(mp, (1794355200.0, 1794355200.0))
        proc = run(d, legs)
        record("ix2", "replace every leg's criteria_sha256 stamp with 0*64 (constant, hence 'agreeing')",
               b_data, parse(proc.stdout), proc, {"G6.6"})

    # ---------------- X3 (self-chosen): leg.txt vs meta.json contradiction ----------------
    if which in ("all", "x3"):
        d = fresh("ix3")
        legs = os.path.join(d, "legs")
        shutil.copytree(FIX, legs)
        mp = os.path.join(legs, "b1-json-r1-1-C", "meta.json")
        m = json.load(open(mp, encoding="utf-8"))
        m["arm"] = "F"
        json.dump(m, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(mp, "a", encoding="utf-8").write("\n")
        os.utime(mp, (1794355200.0, 1794355200.0))
        proc = run(d, legs)
        record("ix3", "meta.json.arm C -> F while leg.txt still says arm: C (identity disagreement)",
               b_data, parse(proc.stdout), proc, {"G2.8", "G2.9", "G2.10", "G2.11"})

    # ---------------- report ----------------
    with open(os.path.join(OUT, "V-B-summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(json.dumps([{k: r[k] for k in ("tag", "injection", "exit", "picked", "stderr_tail")}
                      for r in summary], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
