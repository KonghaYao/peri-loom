#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Two extra injections for the r84 checker re-verification.

  repin  : change rule_b1.legs_per_arm_per_round 4 -> 2 in criteria.json and then re-pin every
           hash the bundle records (check-pins.criteria, check-pins.frozen_files[criteria.json],
           freeze.json.merged_criteria, freeze.json itself, thresholds.criteria_identity,
           check-pins.frozen_files[freeze.json]) so only the *content* checks can see it.
           Expected: G1.6 (delta replay) and G2.1/G2.3.
  status : set performance.gates.non_inferiority_latency.status = REPORT_ONLY inside
           legs/perf-results.json (not in criteria.json).  Expected: G6.7.

Usage: python3 -B extra_injections.py <evidence_dir> <campaign_dir> <work_dir>
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def ident(p):
    b = open(p, "rb").read()
    return {"sha256": hashlib.sha256(b).hexdigest(),
            "lines": len(b.decode("utf-8").splitlines()), "bytes": len(b)}


def jload(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def jsave(p, o):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write("\n")


def run(d, tag, work):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-B", os.path.join(d, "checks", "check.py"),
                        "--legs", os.path.join(d, "camp", "legs"),
                        "--criteria", os.path.join(d, "criteria.json"),
                        "--r83-root", "/private/tmp/r83-construction/wt",
                        "--json-out", os.path.join(work, "x-json-%s.json" % tag)],
                       env=env, cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    open(os.path.join(work, "x-log-%s.txt" % tag), "w", encoding="utf-8").write(r.stdout)
    st = {}
    for line in r.stdout.splitlines():
        p = line.split()
        if len(p) >= 2 and p[0] in ("PASS", "FAIL", "NOT_PROVEN", "ERROR", "SKIP"):
            st[p[1]] = p[0]
    return r.returncode, st, r.stdout


def copy_case(evid, camp, work, tag):
    d = os.path.join(work, tag)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    shutil.copytree(os.path.join(evid, "checks"), os.path.join(d, "checks"))
    for n in ("criteria.json", "r84-criteria-delta.md", "v6-changelog.md",
              "v6-changelog-corrigendum.md", "freeze.json", "make_r84_criteria.py", "FREEZE.md"):
        shutil.copy2(os.path.join(evid, n), os.path.join(d, n))
    shutil.copytree(camp, os.path.join(d, "camp"))
    return d


def main():
    evid, camp, work = sys.argv[1:4]
    os.makedirs(work, exist_ok=True)
    base = copy_case(evid, camp, work, "x01-base")
    rc0, st0, _ = run(base, "x01-base", work)
    base_np = {k: v for k, v in st0.items() if v != "PASS"}
    print("baseline exit=%d non-PASS=%s" % (rc0, base_np))

    # ---- repin ------------------------------------------------------------------------
    d = copy_case(evid, camp, work, "x02-repin")
    cp = os.path.join(d, "criteria.json")
    c = jload(cp)
    c["performance"]["gates"]["non_inferiority_latency"]["rule_b1"][
        "legs_per_arm_per_round"] = 2
    jsave(cp, c)
    ci = ident(cp)
    pins_p = os.path.join(d, "checks", "check-pins.json")
    pins = jload(pins_p)
    pins["criteria"].update(ci)
    for e in pins.get("frozen_files", []):
        if isinstance(e, dict) and str(e.get("path", "")).endswith("criteria.json"):
            e.update(ci)
    jsave(pins_p, pins)
    thr_p = os.path.join(d, "checks", "thresholds.json")
    thr = jload(thr_p)
    thr["criteria_identity"] = dict(ci, path="criteria.json")
    jsave(thr_p, thr)
    fz_p = os.path.join(d, "freeze.json")
    fz = jload(fz_p)
    fz["merged_criteria"].update(ci)
    jsave(fz_p, fz)
    fi = ident(fz_p)
    pins = jload(pins_p)
    for e in pins.get("frozen_files", []):
        if isinstance(e, dict) and str(e.get("path", "")).endswith("freeze.json"):
            e.update(fi)
    jsave(pins_p, pins)
    rc, st, txt = run(d, "x02-repin", work)
    new = sorted(k for k, v in st.items() if v != "PASS" and k not in base_np)
    print("\nrepin: exit=%d new-non-PASS=%s" % (rc, new))
    for k in ("G1.1", "G1.2b", "G1.3", "G1.6", "G1.9", "G2.1", "G2.3"):
        print("   %-6s %s" % (k, st.get(k)))
    print("   verdict:", [l for l in txt.splitlines() if l.startswith("VERDICT")])

    # ---- perf-results gate status -> REPORT_ONLY --------------------------------------
    d = copy_case(evid, camp, work, "x03-status")
    pr = os.path.join(d, "camp", "legs", "perf-results.json")
    o = jload(pr)
    o["gates"]["non_inferiority_latency"] = {"status": "REPORT_ONLY"}
    jsave(pr, o)
    rc, st, txt = run(d, "x03-status", work)
    new = sorted(k for k, v in st.items() if v != "PASS" and k not in base_np)
    print("\nstatus: exit=%d new-non-PASS=%s" % (rc, new))
    for line in txt.splitlines():
        if "G6.7" in line:
            print("   " + line[:190])


if __name__ == "__main__":
    main()
