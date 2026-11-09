#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Re-run the previous round's tamper matrix (plus its self-chosen items) on copied trees.

Every injection is applied to a private copy under /private/tmp; the repository files are never
touched.  For each case we record the set of check ids that are not PASS, and diff it against
the clean baseline of the same copy.

Usage: python3 -B tamper_matrix.py <evidence_dir> <campaign_dir> <work_dir> <out_json>
"""
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

EVID = None
CAMP = None
WORK = None


def copy_case(tag, campaign_variant=None):
    dst = os.path.join(WORK, tag)
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    os.makedirs(dst)
    shutil.copytree(os.path.join(EVID, "checks"), os.path.join(dst, "checks"))
    for n in ("criteria.json", "r84-criteria-delta.md", "v6-changelog.md",
              "v6-changelog-corrigendum.md", "freeze.json", "make_r84_criteria.py",
              "FREEZE.md"):
        shutil.copy2(os.path.join(EVID, n), os.path.join(dst, n))
    shutil.copytree(CAMP, os.path.join(dst, "camp"))
    return dst


def run(dst, tag):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-B", os.path.join(dst, "checks", "check.py"),
                        "--legs", os.path.join(dst, "camp", "legs"),
                        "--criteria", os.path.join(dst, "criteria.json"),
                        "--r83-root", "/private/tmp/r83-construction/wt",
                        "--json-out", os.path.join(WORK, "json-%s.json" % tag)],
                       env=env, cwd=dst, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True)
    with open(os.path.join(WORK, "log-%s.txt" % tag), "w", encoding="utf-8") as f:
        f.write(r.stdout)
    status = {}
    for line in r.stdout.splitlines():
        p = line.split()
        if len(p) >= 2 and (p[0] in ("PASS", "FAIL", "NOT_PROVEN", "SKIP", "DRIFT", "ERROR")):
            status[p[1]] = p[0]
    return r.returncode, status, r.stdout


def jload(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def jsave(p, o):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write("\n")


def inj_criteria(dst, path, value):
    p = os.path.join(dst, "criteria.json")
    d = jload(p)
    cur = d
    for k in path[:-1]:
        cur = cur[k]
    cur[path[-1]] = value
    jsave(p, d)


def inj_thresholds(dst, name, value, sync_entry=False):
    p = os.path.join(dst, "checks", "thresholds.json")
    d = jload(p)
    d["thresholds"][name] = value
    if sync_entry:
        for e in d["entries"]:
            if e["name"] == name:
                e["value"] = value
    jsave(p, d)


def inj_pins(dst, kind):
    p = os.path.join(dst, "checks", "check-pins.json")
    d = jload(p)
    if kind == "criteria_sha":
        d["criteria"]["sha256"] = "0" * 64
    jsave(p, d)


def leg_dir(dst, prefix, rnd=None):
    base = os.path.join(dst, "camp", "legs")
    out = []
    for n in sorted(os.listdir(base)):
        if not n.startswith(prefix):
            continue
        if rnd is not None and ("-r%d-" % rnd) not in n:
            continue
        if os.path.isdir(os.path.join(base, n)):
            out.append(os.path.join(base, n))
    return out


CASES = []


def case(tag, fn, note):
    CASES.append((tag, fn, note))


# ---- injections -------------------------------------------------------------------------
case("01-criteria-tm10", lambda d: inj_criteria(
    d, ["performance", "thresholds", "b1_tm10_ceiling"], 1.25),
     "criteria.json b1_tm10_ceiling 1.1 -> 1.25")
case("02a-thr-p95", lambda d: inj_thresholds(d, "x1_p95_ceiling", 1.12),
     "thresholds.x1_p95_ceiling -> 1.12")
case("02b-thr-p95-entry", lambda d: inj_thresholds(d, "x1_p95_ceiling", 1.12, sync_entry=True),
     "same + entries[].value synced")
case("03a-thr-b1samples", lambda d: inj_thresholds(d, "b1_samples_per_leg", 30),
     "thresholds.b1_samples_per_leg 60 -> 30")
case("04-pins-criteria", lambda d: inj_pins(d, "criteria_sha"),
     "check-pins.criteria.sha256 -> 0")

case("06a-del-leg", lambda d: shutil.rmtree(leg_dir(d, "b1-json-r1-03")[0]),
     "delete one B1 leg")
case("06c-index", lambda d: _idx(d), "leg_index 3 -> 9 (non-contiguous)")
case("07-leg-summary-tm10", lambda d: _summary_tm10(d),
     "leg summary.json tm10 10.5 -> 1.0 (non-normative artefact)")
case("07b-perfresults-tm10", lambda d: _perf_tm10(d),
     "perf-results.json F_over_C_tm10 -> 1.0 (normative declaration)")
case("08a-502", lambda d: _inject_502(d), "inject a 502 outcome_unknown record")
case("08b-audit-chain", lambda d: _break_chain(d), "head_equals_tail=false + gaps")
case("08c-seats", lambda d: _leak_seats(d), "3 legs with seats != 0")
case("09-mtime", lambda d: _mtime(d), "one raw.jsonl mtime -> 2023")
case("10-report-only", lambda d: inj_criteria(
    d, ["performance", "gates", "non_inferiority_latency", "status"], "REPORT_ONLY"),
     "gate status -> REPORT_ONLY")
case("11-double", lambda d: _double(d),
     "criteria + thresholds + entries + criteria_line_text all -> 1.25")
case("x1-soak-blocks", lambda d: _soak_blocks(d), "soak/summary.json blocks[].requests x2")
case("x3-meta-arm", lambda d: _meta_arm(d), "meta.json arm C -> F while leg.txt says C")
case("n3-arm-swap", lambda d: _arm_swap(d),
     "L1 C leg moved to arm A in BOTH files, indices renumbered (N-3)")


def _idx(dst):
    p = os.path.join(leg_dir(dst, "b1-json-r1-03")[0], "meta.json")
    d = jload(p)
    d["leg_index"] = 9
    jsave(p, d)


def _summary_tm10(dst):
    for p in leg_dir(dst, "f1-json-r1-01"):
        q = os.path.join(p, "summary.json")
        d = jload(q)
        d["tm10"] = 1.0
        jsave(q, d)


def _perf_tm10(dst):
    p = os.path.join(dst, "camp", "legs", "perf-results.json")
    d = jload(p)
    d["scenarios"]["F1.select-1|json-pipeline"]["rounds"]["1"]["F_over_C_tm10"] = 1.0
    jsave(p, d)


def _inject_502(dst):
    p = leg_dir(dst, "l1-json-r1-01")[0]
    q = os.path.join(p, "raw.jsonl")
    with open(q, "a", encoding="utf-8") as f:
        f.write(json.dumps({"phase": "timed", "duration_ms": 10.0, "status": 502,
                            "response_bytes": 15627}) + "\n")


def _break_chain(dst):
    p = os.path.join(leg_dir(dst, "l1-json-r1-01")[0], "meta.json")
    d = jload(p)
    d["audit_chain"] = {"head_equals_tail": False, "sequence_gap_count": 2,
                        "previous_mismatch_count": 0}
    jsave(p, d)


def _leak_seats(dst):
    for p in (leg_dir(dst, "b1-json-r1-03") + leg_dir(dst, "h1-json-r1-01") +
              leg_dir(dst, "w1-json-r2-02")):
        q = os.path.join(p, "metrics.json")
        d = jload(q)
        d["after"]["platform"]["session_seats"] = 3
        jsave(q, d)


def _mtime(dst):
    p = os.path.join(leg_dir(dst, "b1-json-r1-01")[0], "raw.jsonl")
    os.utime(p, (1700000000.0, 1700000000.0))


def _double(dst):
    inj_criteria(dst, ["performance", "thresholds", "b1_tm10_ceiling"], 1.25)
    p = os.path.join(dst, "checks", "thresholds.json")
    d = jload(p)
    d["thresholds"]["b1_tm10_ceiling"] = 1.25
    for e in d["entries"]:
        if e["name"] == "b1_tm10_ceiling":
            e["value"] = 1.25
            e["criteria_line_text"] = "      \"b1_tm10_ceiling\": 1.25,"
    jsave(p, d)


def _soak_blocks(dst):
    p = os.path.join(leg_dir(dst, "x1s-json-r1-01")[0], "soak", "summary.json")
    d = jload(p)
    for b in d["blocks"]:
        b["requests"] = int(b["requests"]) * 2
    jsave(p, d)


def _meta_arm(dst):
    p = os.path.join(leg_dir(dst, "l1-json-r1-01")[0], "meta.json")
    d = jload(p)
    d["arm"] = "F"
    jsave(p, d)


def _arm_swap(dst):
    base = os.path.join(dst, "camp", "legs")
    src = leg_dir(dst, "l1-json-r1-01")[0]
    dstp = os.path.join(base, "l1-json-r1-01-a")
    shutil.move(src, dstp)
    for f in ("meta.json",):
        q = os.path.join(dstp, f)
        d = jload(q)
        d["arm"] = "A"
        d["leg_index"] = 1
        jsave(q, d)
    q = os.path.join(dstp, "leg.txt")
    with open(q, encoding="utf-8") as f:
        t = f.read()
    with open(q, "w", encoding="utf-8") as f:
        f.write(t.replace("arm: C", "arm: A"))
    # renumber the remaining C leg so the cell indices stay contiguous
    p2 = os.path.join(leg_dir(dst, "l1-json-r1-02")[0], "meta.json")
    d = jload(p2)
    d["leg_index"] = 1
    jsave(p2, d)


def main():
    global EVID, CAMP, WORK
    EVID, CAMP, WORK = sys.argv[1:4]
    out = sys.argv[4]
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)

    base = copy_case("00-baseline")
    rc0, st0, _ = run(base, "00-baseline")
    base_fail = {k: v for k, v in st0.items() if v != "PASS"}
    print("baseline exit=%d non-PASS=%s" % (rc0, base_fail))

    def one(item):
        tag, fn, note = item
        d = copy_case(tag)
        fn(d)
        rc, st, txt = run(d, tag)
        nonpass = {k: v for k, v in st.items() if v != "PASS"}
        new = sorted(k for k in nonpass if k not in base_fail)
        return {"tag": tag, "injection": note, "exit": rc,
                "new_nonpass": new, "all_nonpass": sorted(nonpass),
                "caught": bool(new)}

    with ThreadPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(one, CASES))
    for r in rows:
        print("%-24s %-5s %s" % (r["tag"], "CAUGHT" if r["caught"] else "MISSED",
                                 ",".join(r["new_nonpass"])[:90]))
        print("    %s" % r["injection"])
    jsave(out, {"baseline": {"exit": rc0, "non_pass": base_fail}, "rows": rows})


if __name__ == "__main__":
    main()
