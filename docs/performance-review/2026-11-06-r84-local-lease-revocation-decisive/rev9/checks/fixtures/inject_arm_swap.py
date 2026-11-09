#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reproduce the verifier's N-3 injection on any campaign fixture.

Takes one L1 leg of round 1 from arm C, re-labels it as arm A (both ``leg.txt`` and
``meta.json``), and renumbers the remaining C leg to index 1 so that the per-cell index
sequence is 1..n contiguous.  The scenario total (8 legs), the per-leg sample counts and
every declared statistic stay unchanged, so before G2.12 existed only this injection's
per-arm leg count could reveal it.

Usage: python3 -B inject_arm_swap.py <fixture_dir> [<out_dir>]
"""
import json
import os
import shutil
import sys

SCENARIO = "L1.list-20"
ROW = ("scenario", "protocol", "arm", "round")


def _read_leg_txt(path):
    out = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if ":" in line:
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip()
    return out


def _write_leg_txt(path, fields):
    order = ["scenario", "protocol", "arm", "round", "start_utc"]
    lines = ["%s: %s" % (k, fields[k]) for k in order if k in fields]
    for k, v in fields.items():
        if k not in order:
            lines.append("%s: %s" % (k, v))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def inject(src_dir, out_dir):
    legs_src = os.path.join(src_dir, "legs")
    legs_out = os.path.join(out_dir, "legs")
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    shutil.copytree(legs_src, legs_out)
    cands = []
    for name in sorted(os.listdir(legs_out)):
        p = os.path.join(legs_out, name)
        if not os.path.isdir(p) or name.startswith("_"):
            continue
        if not os.path.isfile(os.path.join(p, "leg.txt")):
            continue
        lt = _read_leg_txt(os.path.join(p, "leg.txt"))
        meta = json.load(open(os.path.join(p, "meta.json"), encoding="utf-8"))
        if lt.get("scenario") == SCENARIO and lt.get("round") == "1" and lt.get("arm") == "C":
            cands.append((int(meta.get("leg_index", 0)), p))
    if len(cands) != 2:
        raise SystemExit("expected exactly 2 L1 round-1 C legs, found %d" % len(cands))
    cands.sort()
    victim = cands[0][1]
    survivor = cands[1][1]
    lt = _read_leg_txt(os.path.join(victim, "leg.txt"))
    lt["arm"] = "A"
    _write_leg_txt(os.path.join(victim, "leg.txt"), lt)
    meta = json.load(open(os.path.join(victim, "meta.json"), encoding="utf-8"))
    meta["arm"] = "A"
    with open(os.path.join(victim, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
        f.write("\n")
    smeta = json.load(open(os.path.join(survivor, "meta.json"), encoding="utf-8"))
    smeta["leg_index"] = 1
    with open(os.path.join(survivor, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(smeta, f, ensure_ascii=False, indent=1)
        f.write("\n")
    for name in ("perf-results.json", "LEDGER.jsonl"):
        srcp = os.path.join(legs_src, name)
        if os.path.isfile(srcp):
            shutil.copy2(srcp, os.path.join(legs_out, name))
    print("arm swap injected: %s -> arm A, %s renumbered to index 1"
          % (os.path.basename(victim), os.path.basename(survivor)))


if __name__ == "__main__":
    inject(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else sys.argv[1] + "-armswap")
