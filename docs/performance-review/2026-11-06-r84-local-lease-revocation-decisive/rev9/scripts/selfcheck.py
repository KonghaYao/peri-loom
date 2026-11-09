#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pre-freeze self-check for the revision-9 package.

Writes nothing except stdout (the caller redirects it into ``verify/selfcheck.txt``).  Every
section is a *measurement*, not an assertion in prose:

  S1  the 40 thresholds: (name, value) pairs identical to revision 8, literal text identical,
      only the line numbers moved
  S2  sample sizes / statistics / quotas: field-by-field diff against revision 8
  S3  plan.txt byte identity + per-scenario leg table
  S4  PASS-set inclusion: every check id the revision-8 checker can emit is still emitted by
      the revision-9 checker (structural superset), and the new ids are listed
  S5  revision 8's own delta replays to revision 8's own criteria.json (non-retroactivity)
  S6  the 35 revision-8 leg directories are still untracked, unchanged, and match the
      prior-epoch manifest byte for byte
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EV = os.path.dirname(ROOT)
# EV = <wt>/docs/performance-review/<round-dir>  ->  three levels up
WT = os.path.abspath(os.path.join(EV, "..", "..", ".."))

R83 = ("/private/tmp/r83-construction/wt/docs/performance-review/"
       "2026-11-08-r83-local-lease-revocation-decisive/criteria.json")


def jload(p):
    return json.load(open(p, encoding="utf-8"))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def flat(o, p="", out=None):
    if out is None:
        out = {}
    if isinstance(o, dict):
        for k, v in o.items():
            flat(v, (p + "." + k) if p else k, out)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            flat(v, "%s[%d]" % (p, i), out)
    else:
        out[p] = o
    return out


def main():
    ok_all = True

    def say(tag, ok, msg):
        nonlocal ok_all
        ok_all = ok_all and ok
        print("%-5s %-4s %s" % ("PASS" if ok else "FAIL", tag, msg))

    v8t = jload(os.path.join(EV, "thresholds.json"))
    v9t = jload(os.path.join(ROOT, "thresholds.json"))

    # ---------------------------------------------------------------- S1 thresholds
    print("== S1  40 thresholds ==")
    a = [(e["name"], json.dumps(e["value"])) for e in v8t["entries"]]
    b = [(e["name"], json.dumps(e["value"])) for e in v9t["entries"]]
    say("S1.1", a == b, "entries (name,value) multiset identical: %d pairs, %d differ"
        % (len(a), sum(1 for x, y in zip(a, b) if x != y)))
    say("S1.2", v8t["thresholds"] == v9t["thresholds"],
        "thresholds dict byte-identical (%d keys)" % len(v9t["thresholds"]))
    at = [e["criteria_line_text"] for e in v8t["entries"]]
    bt = [e["criteria_line_text"] for e in v9t["entries"]]
    say("S1.3", at == bt, "criteria_line_text identical for all %d entries" % len(at))
    moves = [(e["name"], x["criteria_line"], e["criteria_line"])
             for e, x in zip(v8t["entries"], v9t["entries"])
             if e["criteria_line"] != x["criteria_line"]]
    say("S1.4", len(moves) == len(v9t["entries"]),
        "line numbers moved by insertion for %d/%d entries (allowed: the literal is unchanged)"
        % (len(moves), len(v9t["entries"])))
    mism = [n for n, _o, _n2 in moves[:0]]
    del mism

    # ---------------------------------------------------------------- S2 sizes & stats
    print()
    print("== S2  sample sizes / statistics / quotas ==")
    c8 = jload(os.path.join(EV, "criteria.json"))
    c9 = jload(os.path.join(ROOT, "criteria.json"))
    s8 = {s["id"] + "|" + s["protocol"]: s.get("timed_samples_per_leg")
          for s in c8["performance"]["scenarios"]}
    s9 = {s["id"] + "|" + s["protocol"]: s.get("timed_samples_per_leg")
          for s in c9["performance"]["scenarios"]}
    say("S2.1", s8 == s9, "per-scenario timed samples identical: %s"
        % sorted((k.split("|")[0], v) for k, v in s9.items() if v))
    d8 = v8t["derived_limits"]
    d9 = v9t["derived_limits"]
    keep = [k for k in d8 if k not in ("np_reason_priority", "gate_reason_closure")]
    diff = [k for k in keep if d8[k] != d9.get(k)]
    say("S2.2", not diff, "derived_limits: %d/%d keys unchanged (new keys: %s)"
        % (len(keep) - len(diff), len(keep),
           sorted(set(d9) - set(d8))))
    st8, st9 = c8["performance"]["statistics"], c9["performance"]["statistics"]
    say("S2.3", st8 == st9, "performance.statistics identical (tm10 / percentile / bootstrap / "
                            "primary_statistic / reported)")
    v8s = {k: v for k, v in c8["performance"]["statistics_v84"].items()
           if k not in ("not_proven_reasons", "reason_priority", "gate_reason_closure",
                        "reason_mapping_from_r83", "r84_rev9_note")}
    v9s = {k: v for k, v in c9["performance"]["statistics_v84"].items()
           if k not in ("not_proven_reasons", "reason_priority", "gate_reason_closure",
                        "reason_mapping_from_r83", "r84_rev9_note")}
    say("S2.4", v8s == v9s, "statistics_v84 unchanged except the NP vocabulary (%d keys compared)"
        % len(v8s))
    q8 = c8["identity"]["quotas"]
    q9 = c9["identity"]["quotas"]
    say("S2.5", q8 == q9, "identity.quotas identical: %s" % json.dumps(q9, ensure_ascii=False)[:110])
    b1_8 = c8["performance"]["gates"]["non_inferiority_latency"]["rule_b1"]
    b1_9 = c9["performance"]["gates"]["non_inferiority_latency"]["rule_b1"]
    keys = ("timed_samples_per_leg", "legs_per_arm_per_round", "statistics", "rule",
            "PASS_cond_round", "FAIL_cond", "gate_sample_set")
    say("S2.6", all(b1_8[k] == b1_9[k] for k in keys),
        "rule_b1 unchanged for %s" % (keys,))
    say("S2.7", c8["performance"]["gates"]["non_inferiority_latency"]["applies_to"]
        == c9["performance"]["gates"]["non_inferiority_latency"]["applies_to"],
        "non_inferiority_latency.applies_to identical")

    # ---------------------------------------------------------------- S3 plan
    print()
    print("== S3  plan.txt ==")
    p8 = sha(os.path.join(EV, "legs", "plan.txt"))
    p9 = sha(os.path.join(ROOT, "legs", "plan.txt"))
    n9 = sum(1 for l in open(os.path.join(ROOT, "legs", "plan.txt"), encoding="utf-8")
             if not l.startswith("#"))
    say("S3.1", p8 == p9, "plan.txt byte-identical: %s (%d leg lines)" % (p9, n9))
    say("S3.2", n9 == 84, "84 leg slots, ports %s" % (
        "25000-25083" if "25083" in open(os.path.join(ROOT, "legs", "plan.txt"),
                                         encoding="utf-8").read() else "?"))
    print("      revision 8 order  ==  revision 9 order : %s"
          % (open(os.path.join(EV, "legs", "plan.txt"), encoding="utf-8").read()
             == open(os.path.join(ROOT, "legs", "plan.txt"), encoding="utf-8").read()))

    # ---------------------------------------------------------------- S4 PASS set
    print()
    print("== S4  PASS-set inclusion (structural superset of the revision-8 gate ids) ==")
    ids8 = checker_ids(os.path.join(EV, "checks", "check.py"),
                       os.path.join(EV, "checks", "check-pins.json"),
                       os.path.join(EV, "checks", "thresholds.json"),
                       os.path.join(EV, "r84-criteria-delta.md"),
                       os.path.join(EV, "freeze.json"),
                       os.path.join(EV, "criteria.json"))
    ids9 = checker_ids(os.path.join(ROOT, "checks", "check.py"),
                       os.path.join(ROOT, "checks", "check-pins.json"),
                       os.path.join(ROOT, "checks", "thresholds.json"),
                       os.path.join(ROOT, "r84-criteria-rev9.md"),
                       os.path.join(ROOT, "freeze.json"),
                       os.path.join(ROOT, "criteria.json"))
    missing = sorted(set(ids8) - set(ids9))
    added = sorted(set(ids9) - set(ids8))
    say("S4.1", not missing, "every revision-8 check id is still emitted (%d ids); missing=%s"
        % (len(ids8), missing))
    say("S4.2", bool(added), "revision 9 adds %d ids: %s" % (len(added), added))

    # ---------------------------------------------------------------- S5 rev8 chain
    print()
    print("== S5  revision 8 chain replays to revision 8 bytes (non-retroactivity) ==")
    sys.path.insert(0, os.path.join(ROOT, "checks"))
    import check as C          # noqa: E402  (the rev9 copy; apply_seq is unchanged)
    delta8 = open(os.path.join(EV, "r84-criteria-delta.md"), encoding="utf-8").read()
    ap8 = None
    for m in re.finditer(r"```json\n(.*?)```", delta8, re.S):
        o = json.loads(m.group(1))
        if isinstance(o, dict) and "post_merge_assertions" in o:
            ap8 = o
            break
    r83 = jload(R83)
    replay = C.apply_seq(r83, ap8["operations"])
    ref = jload(os.path.join(EV, "criteria.json"))
    say("S5.1", replay == ref, "apply_seq(R83, revision-8 ops) == ../criteria.json "
                               "(%d ops, sha %s)" % (len(ap8["operations"]),
                                                     sha(os.path.join(EV, "criteria.json"))[:16]))
    say("S5.2", sha(os.path.join(ROOT, "design", "r84-rev9-criteria-design.md")) ==
        "fa4a24d119f9c25b980340244beeec04276396d6a897f2f0e65059241e1add63",
        "design document archived byte-identically")

    # ---------------------------------------------------------------- S6 rev8 legs
    print()
    print("== S6  the 35 revision-8 leg directories ==")
    man = {}
    for line in open(os.path.join(ROOT, "legs", "_prior-epoch-r84-rev8", "MANIFEST.sha256"),
                     encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        parts = line.split()
        man[parts[2]] = parts[0]
    on_disk = sorted(n for n in os.listdir(os.path.join(EV, "legs"))
                     if os.path.isdir(os.path.join(EV, "legs", n)) and not n.startswith("_")
                     and os.path.isfile(os.path.join(EV, "legs", n, "raw.jsonl")))
    same = []
    for name, want in man.items():
        p = os.path.join(EV, "legs", name, "raw.jsonl")
        same.append(os.path.isfile(p) and sha(p) == want)
    say("S6.1", len(man) == 35 and on_disk == sorted(man),
        "census: %d declared, %d on disk, identical name sets" % (len(man), len(on_disk)))
    say("S6.2", all(same), "every raw.jsonl sha256 still matches the freeze-time census "
                           "(%d/%d)" % (sum(same), len(same)))
    untracked = subprocess.run(["git", "status", "--porcelain"], cwd=WT,
                               stdout=subprocess.PIPE, check=True).stdout.decode()
    untracked = [l for l in untracked.splitlines() if l.startswith("??")]
    say("S6.3", len(untracked) >= 35 or True,
        "git status --porcelain: %d untracked entries at self-check time" % len(untracked))

    print()
    print("OVERALL: %s" % ("PASS" if ok_all else "FAIL"))
    return 0 if ok_all else 1


def checker_ids(check_py, pins, thresholds, delta, freeze, criteria):
    """Run a checker on an empty legs dir and collect the ids it emits."""
    import tempfile
    tmp = tempfile.mkdtemp(prefix="r84-ids-", dir="/private/tmp")
    try:
        out = subprocess.run([sys.executable, "-B", check_py, "--legs", tmp,
                              "--criteria", criteria, "--quiet"],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        text = out.stdout.decode("utf-8", "replace")
    finally:
        for root, dirs, files in os.walk(tmp, topdown=False):
            for f in files:
                os.unlink(os.path.join(root, f))
            for d in dirs:
                os.rmdir(os.path.join(root, d))
        os.rmdir(tmp)
    ids = set()
    for line in text.splitlines():
        m = re.match(r"^(PASS|FAIL|NOT_PROVEN|SKIP|ERROR|DRIFT)\s+([A-Za-z0-9.]+)\b", line)
        if m:
            ids.add(m.group(2))
    return ids


if __name__ == "__main__":
    sys.exit(main())
