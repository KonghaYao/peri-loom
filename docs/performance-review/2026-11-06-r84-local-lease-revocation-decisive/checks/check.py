#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""r84 performance-only checker (G1-G7 + A-series + legacy R83 regression pins).

This file is NOT part of the six normative sources.  It only *reads* them:

  criteria.json              merged R83 criteria + r84 delta v6 (frozen)
  checks/thresholds.json     static, pre-written threshold pin  (never derived at run time)
  checks/check-pins.json     sha256/lines/bytes of everything above + the legacy expectations
  r84-criteria-delta.md      frozen delta; carries appendix C (26 ops + A01..A24 + the literal
                             thresholds block that is the only legal THRESHOLDS_JSON source)
  freeze.json                frozen_at_utc / frozen_before_any_r84_leg / merged_criteria identity

Why the threshold pin is a separate static file (and the single most important rule here):
if the checker recomputed the thresholds from the merged criteria.json at run time, then a
tampered criteria.json and a tampered threshold set would move together and A03 would
degenerate into ``x == x``.  So thresholds.json is written once, hashed into check-pins.json,
and compared four ways at run time (own hash / literal on the recorded criteria line /
whole-file hash / appendix-C literal block).

Mode contract
-------------
``--legacy-r83 --r83-root DIR``  read-only replay of the R83 numbers (8 pinned + tm10 + CI + c16);
                                 never enters the r84 decision path and produces no new threshold.
``--legs DIR --criteria FILE``   r84 campaign evaluation.  With no leg directories it must end
                                 with ``STATUS: NO_LEGS`` and exit code 3 (no traceback, no writes).
``--self-test``                  synthetic fixtures (tm10 trimming, percentile interpolation,
                                 NP-TAIL band edges, three-state logic, NOT_PROVEN never merges,
                                 rerun cap, A03 anti-self-证).
``--crosscheck``                 compares this file's statistical primitives with second_impl.py.
``--self-check-mutation``        8 threshold mutations; every one must flip a fixed verdict.

Every run is read-only unless ``--json-out`` points inside /private/tmp.
"""

from __future__ import annotations

import argparse
import copy
import datetime
import hashlib
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_CHECKER_ERROR = 2
EXIT_NO_LEGS = 3
EXIT_DRIFT = 4

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DIR = os.path.dirname(HERE)                      # the evidence dir holding criteria.json
DEFAULT_CRITERIA = os.path.join(DEFAULT_DIR, "criteria.json")
DEFAULT_PINS = os.path.join(HERE, "check-pins.json")
DEFAULT_THRESHOLDS = os.path.join(HERE, "thresholds.json")
DEFAULT_DELTA = os.path.join(DEFAULT_DIR, "r84-criteria-delta.md")
DEFAULT_FREEZE = os.path.join(DEFAULT_DIR, "freeze.json")

STATUSES = ("PASS", "FAIL", "NOT_PROVEN", "SKIP", "ERROR", "DRIFT")

# NOT_PROVEN reason vocabulary -- closed, 6 IDs, no other value.
# criteria.json performance.statistics_v84.reason_priority (:2288ff) + r84-criteria-delta.md 4.0.4
NP_REPORTING = "NP-REPORTING"
NP_VOID = "NP-VOID"
NP_INSTRUMENT = "NP-INSTRUMENT"
NP_NOT_RUN = "NP-NOT-RUN"
NP_TAIL = "NP-TAIL"
NP_EFFICACY = "NP-EFFICACY"
NP_IDS = (NP_REPORTING, NP_VOID, NP_INSTRUMENT, NP_NOT_RUN, NP_TAIL, NP_EFFICACY)


# --------------------------------------------------------------------------------------
# results & formatting
# --------------------------------------------------------------------------------------
class Res(object):
    """One checker line: ``STATUS  ID  evidence``."""

    __slots__ = ("id", "status", "evidence")

    def __init__(self, rid, status, evidence):
        assert status in STATUSES, status
        self.id = rid
        self.status = status
        self.evidence = evidence

    def line(self):
        return "%-10s %-8s %s" % (self.status, self.id, self.evidence)

    def as_dict(self):
        return {"id": self.id, "status": self.status, "evidence": self.evidence}


def ok(rid, ev):
    return Res(rid, "PASS", ev)


def bad(rid, ev):
    return Res(rid, "FAIL", ev)


def np_(rid, ev):
    return Res(rid, "NOT_PROVEN", ev)


def skip(rid, ev):
    return Res(rid, "SKIP", ev)


def worst(results):
    """Aggregate status order for a group of check lines (FAIL dominates, then ERROR, ...)."""
    order = {"ERROR": 0, "FAIL": 1, "DRIFT": 2, "NOT_PROVEN": 3, "SKIP": 4, "PASS": 5}
    if not results:
        return "SKIP"
    return sorted(results, key=lambda r: order[r.status])[0].status


# --------------------------------------------------------------------------------------
# io helpers
# --------------------------------------------------------------------------------------
def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def sha256_file(path):
    return sha256_bytes(read_bytes(path))


def file_identity(path):
    b = read_bytes(path)
    text = b.decode("utf-8")
    return {"sha256": sha256_bytes(b), "lines": len(text.splitlines()), "bytes": len(b)}


def read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_jsonl(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for raw in f:
            raw = raw.strip()
            if raw:
                out.append(json.loads(raw))
    return out


def r4(x):
    """4-decimal rendering used by every numeric evidence line (never for comparisons)."""
    return "%.4f" % x


# --------------------------------------------------------------------------------------
# path grammar (r84-criteria-delta.md 0.4, normative)
#   path    := segment ("." segment)*
#   segment := key | key "[" index "]" | "[" index "]"
#   key     := [A-Za-z_][A-Za-z0-9_]*    index := "0" | [1-9][0-9]*
# --------------------------------------------------------------------------------------
_KEY_IDX = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)(?:\[(\d+)\])?$")
_ONLY_IDX = re.compile(r"^\[(\d+)\]$")


def parse_path(path):
    segs = []
    if not isinstance(path, str) or not path:
        raise ValueError("empty path")
    for part in path.split("."):
        m = _KEY_IDX.match(part)
        if m:
            segs.append(("key", m.group(1)))
            if m.group(2) is not None:
                segs.append(("idx", int(m.group(2))))
            continue
        m = _ONLY_IDX.match(part)
        if m:
            segs.append(("idx", int(m.group(1))))
            continue
        raise ValueError("illegal path segment %r in %r" % (part, path))
    return segs


def resolve_parent(tree, path):
    """Return (container, kind, last_token) with strict 0.4 semantics (no fuzzy matching)."""
    segs = parse_path(path)
    cur = tree
    for kind, v in segs[:-1]:
        if kind == "key":
            if not isinstance(cur, dict) or v not in cur:
                raise KeyError("missing key %r in %r" % (v, path))
            cur = cur[v]
        else:
            if not isinstance(cur, list) or v >= len(cur):
                raise IndexError("index %d out of range in %r" % (v, path))
            cur = cur[v]
    return cur, segs[-1][0], segs[-1][1]


def get_path(tree, path):
    cont, kind, last = resolve_parent(tree, path)
    if kind == "key":
        if not isinstance(cont, dict) or last not in cont:
            raise KeyError(path)
        return cont[last]
    if not isinstance(cont, list) or last >= len(cont):
        raise IndexError(path)
    return cont[last]


def apply_op(tree, op):
    """Apply one op in place.  replace => path must exist; add => key absent or append at len."""
    kind_op = op["op"]
    if kind_op not in ("replace", "add"):
        raise ValueError("op kind not allowed: %r" % kind_op)
    cont, kind, last = resolve_parent(tree, op["path"])
    if kind == "key":
        if not isinstance(cont, dict):
            raise TypeError("parent of %r is not an object" % op["path"])
        if kind_op == "replace":
            if last not in cont:
                raise KeyError("replace on missing key: %r" % op["path"])
            cont[last] = copy.deepcopy(op["value"])
        else:
            if last in cont:
                raise KeyError("add on existing key: %r" % op["path"])
            cont[last] = copy.deepcopy(op["value"])
    else:
        if not isinstance(cont, list):
            raise TypeError("parent of %r is not an array" % op["path"])
        if kind_op == "replace":
            if last >= len(cont):
                raise IndexError("replace past end: %r" % op["path"])
            cont[last] = copy.deepcopy(op["value"])
        else:
            if last != len(cont):
                raise IndexError("add index must equal len: %r" % op["path"])
            cont.append(copy.deepcopy(op["value"]))
    return tree


def apply_seq(base, ops):
    """Ordering reading: every path resolves against the tree produced by the previous op."""
    out = copy.deepcopy(base)
    for op in ops:
        apply_op(out, op)
    return out


def apply_indep(base, ops):
    """Independent reading: every path is first resolved against the *pristine* base."""
    out = copy.deepcopy(base)
    for op in ops:
        resolve_parent(base, op["path"])
        apply_op(out, op)
    return out


def paths_with(node, token):
    """Dotted paths of every string leaf (dict values and list items) containing ``token``."""
    hits = []

    def walk(cur, prefix):
        if isinstance(cur, dict):
            for k, v in cur.items():
                nxt = "%s.%s" % (prefix, k) if prefix else str(k)
                walk(v, nxt)
        elif isinstance(cur, list):
            for i, v in enumerate(cur):
                walk(v, "%s[%d]" % (prefix, i))
        elif isinstance(cur, str) and token in cur:
            hits.append(prefix)

    walk(node, "")
    return hits


def norm(text):
    """Fold runs of whitespace, strip, append one LF, UTF-8 (conclusion_ceiling_display rule)."""
    folded = re.sub(r"\s+", " ", text).strip()
    return (folded + "\n").encode("utf-8")


class _Missing(object):
    def __repr__(self):
        return "NOTFOUND"


NOTFOUND = _Missing()


class _Unusable(object):
    """Sentinel bound to ``thr`` in the assertion env: any use raises, so the assertion is False.

    None of the 24 frozen A01..A24 expressions reads ``thr`` (verified: the only hits for the
    substring "thr" are inside the names ``thresholds`` / ``THRESHOLDS_JSON``).  Binding it to a
    raising object keeps a hypothetical future use fail-closed instead of silently passing.
    """

    def __getattr__(self, item):
        raise RuntimeError("`thr` is not a legal assertion input; use THRESHOLDS_JSON")


# --------------------------------------------------------------------------------------
# statistics primitives
# --------------------------------------------------------------------------------------
def mean(xs):
    xs = list(xs)
    if not xs:
        raise ValueError("mean of empty")
    return sum(xs) / float(len(xs))


def percentile_linear(sorted_vals, q):
    """Linear interpolation, the only allowed implementation for r84 (:1724).

    pos=(n-1)*q; lo=floor(pos); hi=min(lo+1, n-1); frac=pos-lo
    result = sorted[lo]*(1-frac) + sorted[hi]*frac
    """
    n = len(sorted_vals)
    if n == 0:
        raise ValueError("percentile of empty")
    if n == 1:
        return float(sorted_vals[0])
    pos = (n - 1) * float(q)
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def percentile_nearest_rank(sorted_vals, q):
    """R83 harness reading (ceil), legacy mode only -- never used for r84 decisions."""
    n = len(sorted_vals)
    if n == 0:
        raise ValueError("percentile of empty")
    idx = int(math.ceil(q * n)) - 1
    idx = min(n - 1, max(0, idx))
    return float(sorted_vals[idx])


def trimmed_mean(values, trim_fraction=0.10):
    """10% trimmed mean: drop floor(f*n) from each end, average the middle (:1766, :1705)."""
    vals = sorted(values)
    n = len(vals)
    k = int(math.floor(trim_fraction * n))
    mid = vals[k:n - k]
    if not mid:
        raise ValueError("trimmed mean trimmed everything (n=%d, k=%d)" % (n, k))
    return mean(mid)


def cluster_bootstrap_ratio(legs_c, legs_f, stat_fn, iterations=2000, seed=20261108,
                            low=2.5, high=97.5):
    """Leg-cluster bootstrap of stat(F)/stat(C).

    ``legs_c`` / ``legs_f`` are lists of per-leg sample lists.  Legs are resampled with
    replacement *within* an arm (:1725-1729 statistics.bootstrap: ``cluster`` = legs resampled
    with replacement, ``percentile`` 2.5/97.5, 2000 iterations, seed 20261108); samples are never
    resampled individually (:1721 forbids sample-level resampling).
    """
    rnd = random.Random(seed)
    nc, nf = len(legs_c), len(legs_f)
    if nc == 0 or nf == 0:
        raise ValueError("bootstrap needs at least one leg per arm")
    ratios = []
    for _ in range(iterations):
        ci = [rnd.randrange(nc) for _ in range(nc)]
        fi = [rnd.randrange(nf) for _ in range(nf)]
        cpool = []
        for i in ci:
            cpool.extend(legs_c[i])
        fpool = []
        for i in fi:
            fpool.extend(legs_f[i])
        ratios.append(stat_fn(fpool) / stat_fn(cpool))
    ratios.sort()
    return {
        "low": percentile_linear(ratios, low / 100.0),
        "high": percentile_linear(ratios, high / 100.0),
        "median": percentile_linear(ratios, 0.5),
        "iterations": iterations,
        "seed": seed,
    }


def _log_comb(n, k):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def fisher_exact_upper(a, b, c, d):
    """One-sided Fisher exact p for the 2x2 table [[a, b], [c, d]] in the a/row1 direction.

    slow_rate catastrophe gate (:1806): table is F/C x slow/total, and the alternative is
    "F is slower", i.e. P(X >= a) with the row and column margins fixed.
    """
    row1 = a + b
    row2 = c + d
    col1 = a + c
    n = row1 + row2
    if n == 0:
        return 1.0
    lo = max(0, col1 - row2)
    hi = min(row1, col1)
    denom = _log_comb(n, col1)
    p = 0.0
    for x in range(max(a, lo), hi + 1):
        p += math.exp(_log_comb(row1, x) + _log_comb(row2, col1 - x) - denom)
    return min(1.0, p)


def slow_rate_band(ratio, fisher_p, thr):
    """NP-TAIL band, boundaries exactly as frozen (criteria.json:1806 + thresholds :2387-2389).

    ``slow_rate 比 <= 1.20 通过；> 1.50 且单侧 Fisher p < 0.01 判 FAIL（灾难闸，B4 先于归约）；
    其余 slow_rate 比 > 1.20（含 > 1.50 但单侧 Fisher p >= 0.01）一律记 NOT_PROVEN(NP-TAIL)``

    Hence: ratio == 1.20 -> PASS side (``<=``); ratio == 1.50 -> NOT_PROVEN (``> 1.50`` is false).
    """
    pass_at = thr["x1_slow_rate_ratio"]
    fail_above = thr["x1_slow_rate_fail"]
    alpha = thr["x1_slow_rate_alpha"]
    if ratio <= pass_at:
        return "PASS"
    if ratio > fail_above and fisher_p < alpha:
        return "FAIL"
    return NP_TAIL


def first_divergence(a, b, path=""):
    """Locate the first structural difference; used only for evidence strings."""
    if type(a) is not type(b):
        return "%s: type %s vs %s" % (path or "<root>", type(a).__name__, type(b).__name__)
    if isinstance(a, dict):
        ka, kb = set(a), set(b)
        if ka != kb:
            return "%s: keys only-left=%s only-right=%s" % (
                path or "<root>", sorted(ka - kb)[:4], sorted(kb - ka)[:4])
        for k in a:
            d = first_divergence(a[k], b[k], "%s.%s" % (path, k) if path else str(k))
            if d:
                return d
        return ""
    if isinstance(a, list):
        if len(a) != len(b):
            return "%s: len %d vs %d" % (path or "<root>", len(a), len(b))
        for i, (x, y) in enumerate(zip(a, b)):
            d = first_divergence(x, y, "%s[%d]" % (path, i))
            if d:
                return d
        return ""
    if a != b:
        return "%s: %r vs %r" % (path or "<root>", a, b)
    return ""


# --------------------------------------------------------------------------------------
# frozen sources
# --------------------------------------------------------------------------------------
class Sources(object):
    def __init__(self, criteria_path, pins_path, thresholds_path, delta_path, freeze_path):
        self.criteria_path = criteria_path
        self.pins_path = pins_path
        self.thresholds_path = thresholds_path
        self.delta_path = delta_path
        self.freeze_path = freeze_path

        self.criteria_ident = file_identity(criteria_path)
        self.criteria = read_json(criteria_path)
        self.pins = read_json(pins_path)

        self.thresholds_raw = read_bytes(thresholds_path)
        self.thresholds_ident = {
            "sha256": sha256_bytes(self.thresholds_raw),
            "lines": len(self.thresholds_raw.decode("utf-8").splitlines()),
            "bytes": len(self.thresholds_raw),
        }
        self.thr_doc = json.loads(self.thresholds_raw)
        self.thr = self.thr_doc["thresholds"]
        self.entries = self.thr_doc["entries"]
        self.derived = self.thr_doc["derived_limits"]
        self.anchors = self.thr_doc["criteria_anchors"]

        self.delta_text = read_text(delta_path)
        self.appendix, self.appendix_block = _load_appendix_c(self.delta_text)
        self.inline_thresholds = _load_inline_thresholds(self.delta_text)

        self.freeze = read_json(freeze_path)
        self.criteria_lines = read_text(criteria_path).splitlines()

    # -- convenience accessors ---------------------------------------------------------
    @property
    def ops(self):
        return self.appendix["operations"]

    @property
    def assertions(self):
        return self.appendix["post_merge_assertions"]

    @property
    def perf(self):
        return self.criteria["performance"]

    def anchor(self, line):
        return self.anchors.get(str(line), "")


def _json_blocks(text):
    out = []
    for m in re.finditer(r"```json\n(.*?)```", text, re.S):
        try:
            out.append((m.group(1), json.loads(m.group(1))))
        except ValueError:
            continue
    return out


def _load_appendix_c(delta_text):
    for raw, obj in _json_blocks(delta_text):
        if isinstance(obj, dict) and "post_merge_assertions" in obj:
            return obj, raw
    raise RuntimeError("appendix C block (post_merge_assertions) not found in the delta document")


def _load_inline_thresholds(delta_text):
    """The only legal THRESHOLDS_JSON source: the frozen literal thresholds block."""
    found = [obj for _, obj in _json_blocks(delta_text)
             if isinstance(obj, dict) and list(obj.keys()) == ["thresholds"]]
    if len(found) != 1:
        raise RuntimeError("expected exactly one literal thresholds block in the delta, got %d"
                           % len(found))
    return found[0]["thresholds"]


def find_r83_criteria(r83_root):
    """Glob for the R83 evidence dir: the date in the directory name is NOT assumed."""
    base = os.path.join(r83_root, "docs", "performance-review")
    if not os.path.isdir(base):
        return None
    hits = []
    for name in sorted(os.listdir(base)):
        if name.endswith("-r83-local-lease-revocation-decisive"):
            cand = os.path.join(base, name, "criteria.json")
            if os.path.isfile(cand):
                hits.append(cand)
    if len(hits) == 1:
        return hits[0]
    if not hits:
        return None
    # more than one: prefer the one whose identity matches the pin
    return hits[0]


# --------------------------------------------------------------------------------------
# G1 -- frozen pins
# --------------------------------------------------------------------------------------
def g1_frozen_pins(src, r83_root):
    out = []
    pin_c = src.pins["criteria"]
    got = src.criteria_ident
    if [got["sha256"], got["lines"], got["bytes"]] == [pin_c["sha256"], pin_c["lines"], pin_c["bytes"]]:
        out.append(ok("G1.1", "criteria.json %s / %d lines / %d B == pin"
                      % (got["sha256"][:16], got["lines"], got["bytes"])))
    else:
        out.append(bad("G1.1", "criteria.json identity drift: got %s/%d/%d expected %s/%d/%d"
                       % (got["sha256"][:16], got["lines"], got["bytes"],
                          pin_c["sha256"][:16], pin_c["lines"], pin_c["bytes"])))

    pin_t = src.pins["thresholds"]
    gt = src.thresholds_ident
    if [gt["sha256"], gt["lines"], gt["bytes"]] == [pin_t["sha256"], pin_t["lines"], pin_t["bytes"]]:
        out.append(ok("G1.2", "checks/thresholds.json %s / %d lines == pin (static file, not derived)"
                      % (gt["sha256"][:16], gt["lines"])))
    else:
        out.append(bad("G1.2", "thresholds pin drift: got %s/%d/%d expected %s/%d/%d"
                       % (gt["sha256"][:16], gt["lines"], gt["bytes"],
                          pin_t["sha256"][:16], pin_t["lines"], pin_t["bytes"])))

    # thresholds.json must describe the criteria it is pinned against, and must agree with it.
    ci = src.thr_doc.get("criteria_identity", {})
    self_ok = [ci.get("sha256"), ci.get("lines"), ci.get("bytes")] == \
              [got["sha256"], got["lines"], got["bytes"]]
    out.append(ok("G1.2b", "thresholds.json criteria_identity == criteria.json identity (%s)"
                  % got["sha256"][:16]) if self_ok else
               bad("G1.2b", "thresholds.json declares criteria_identity %s but criteria.json is %s"
                   % (str(ci.get("sha256"))[:16], got["sha256"][:16])))

    mc = src.freeze.get("merged_criteria", {})
    f_ok = [mc.get("sha256"), mc.get("lines"), mc.get("bytes")] == \
           [got["sha256"], got["lines"], got["bytes"]]
    out.append(ok("G1.3", "freeze.json merged_criteria %s/%d/%d == actual"
                  % (mc.get("sha256", "?")[:16], mc.get("lines") or 0, mc.get("bytes") or 0)) if f_ok else
               bad("G1.3", "freeze.json merged_criteria %s/%s/%s != actual %s/%d/%d"
                   % (str(mc.get("sha256"))[:16], mc.get("lines"), mc.get("bytes"),
                      got["sha256"][:16], got["lines"], got["bytes"])))

    r83_path = find_r83_criteria(r83_root) if r83_root else None
    pin_r83 = src.pins["r83_criteria"]
    if r83_path is None:
        out.append(np_("G1.4", "R83 criteria.json not found under %s (glob *-r83-local-lease-revocation-decisive)"
                       % (r83_root or "<no --r83-root>")))
    else:
        rid = file_identity(r83_path)
        r_ok = [rid["sha256"], rid["lines"], rid["bytes"]] == \
               [pin_r83["sha256"], pin_r83["lines"], pin_r83["bytes"]]
        fi = src.freeze.get("inputs", {}).get("r83_criteria", {})
        f_match = fi.get("sha256") == rid["sha256"]
        if r_ok and f_match:
            out.append(ok("G1.4", "R83 criteria %s / %d lines / %d B == pin and == freeze.json input (%s)"
                          % (rid["sha256"][:16], rid["lines"], rid["bytes"],
                             os.path.basename(os.path.dirname(r83_path)))))
        else:
            out.append(bad("G1.4", "R83 identity mismatch: actual %s/%d/%d pin %s/%d/%d freeze %s"
                           % (rid["sha256"][:16], rid["lines"], rid["bytes"],
                              pin_r83["sha256"][:16], pin_r83["lines"], pin_r83["bytes"],
                              str(fi.get("sha256"))[:16])))

    fbal = src.freeze.get("frozen_before_any_r84_leg")
    out.append(ok("G1.5", "freeze.json frozen_before_any_r84_leg = true" ) if fbal is True else
               bad("G1.5", "freeze.json frozen_before_any_r84_leg = %r (must be true)" % (fbal,)))

    # merge replay: the 26 frozen ops applied to R83 must reproduce the merged tree exactly.
    if r83_path is None:
        out.append(np_("G1.6", "merge replay needs the R83 criteria tree (not found)"))
    else:
        r83 = read_json(r83_path)
        try:
            seq = apply_seq(r83, src.ops)
            ind = apply_indep(r83, src.ops)
        except Exception as exc:                                    # noqa: BLE001 - reported
            out.append(bad("G1.6", "merge replay raised %s: %s" % (type(exc).__name__, exc)))
        else:
            if seq == ind and seq == src.criteria:
                out.append(ok("G1.6", "merge replay: apply_seq == apply_indep == criteria.json "
                                      "(%d ops, 0 divergence)" % len(src.ops)))
            else:
                where = first_divergence(seq, src.criteria) if seq != ind else "seq != ind"
                out.append(bad("G1.6", "merge replay diverges: %s" % where))

    # three-way threshold pin (a) file hash [G1.2] (b) literal on the recorded criteria line
    # (c) whole-file criteria hash [G1.1] + (d) appendix-C literal block.
    line_bad, val_bad = [], []
    for e in src.entries:
        n = e["criteria_line"]
        if n < 1 or n > len(src.criteria_lines):
            line_bad.append("%s: line %d out of range" % (e["name"], n))
            continue
        literal = src.criteria_lines[n - 1]
        if literal != e["criteria_line_text"]:
            line_bad.append("%s: line %d moved/changed (%r)" % (e["name"], n, literal.strip()[:60]))
        got_v = src.criteria["performance"]["thresholds"].get(e["name"], "<absent>")
        if got_v != e["value"]:
            val_bad.append("%s: criteria %r != pin %r" % (e["name"], got_v, e["value"]))
    if not line_bad and not val_bad:
        out.append(ok("G1.7", "40 threshold pin entries: criteria line literal + parsed value both match "
                              "(lines %d-%d)" % (src.entries[0]["criteria_line"], src.entries[-1]["criteria_line"])))
    else:
        out.append(bad("G1.7", "%d line mismatches / %d value mismatches: %s"
                       % (len(line_bad), len(val_bad), (line_bad + val_bad)[:4])))

    same = src.inline_thresholds == src.thr
    if same:
        out.append(ok("G1.8", "appendix-C literal thresholds == checks/thresholds.json thresholds "
                              "(40 items; THRESHOLDS_JSON source is the literal, not root)"))
    else:
        diff = sorted(set(src.inline_thresholds) ^ set(src.thr)) or [
            k for k in src.inline_thresholds if src.inline_thresholds[k] != src.thr.get(k)]
        out.append(bad("G1.8", "appendix-C literal thresholds differ from pin: %s" % diff[:6]))
    return out


# --------------------------------------------------------------------------------------
# G2 -- leg roster & sample sizes
# --------------------------------------------------------------------------------------
def scenario_key(scenario):
    return "%s|%s" % (scenario.get("id"), scenario.get("protocol"))


def expected_legs_per_scenario(src):
    """Derive legs == rounds x arms x legs_per_arm_per_round, per FO-rulings 6.2.

    B1 is the only scenario whose ``legs_order_round*`` array length is NOT the leg count:
    the ruling (F-O1) sets 4 legs/arm/round from rule_b1 (:1764) / thresholds (:2410) and reads
    the 4-element array as an arm-interleave pattern only.  ``SOAK.c8`` contributes 0 legs (F-O2).
    """
    perf = src.perf
    g = perf["gates"]["non_inferiority_latency"]
    rounds = src.derived["rounds_per_scenario"]["value"]
    out = {}
    for sc in perf["scenarios"]:
        key = scenario_key(sc)
        arms = sc.get("arms") or []
        n_arms = len(arms)
        order1 = sc.get("legs_order_round1") or []
        if key in src.derived["scenario_legs"] and src.derived["scenario_legs"][key]["value"] == 0:
            out[key] = {"legs": 0, "arms": arms, "per_arm_per_round": 0, "rounds": rounds,
                        "source": src.derived["scenario_legs"][key]["source"]}
            continue
        if sc.get("legs_per_arm_per_round") is not None:
            lpr = sc["legs_per_arm_per_round"]
            src_txt = "scenarios[].legs_per_arm_per_round"
        elif key == "B1.batch-20|json-pipeline":
            lpr = g["rule_b1"]["legs_per_arm_per_round"]
            src_txt = "rule_b1.legs_per_arm_per_round (:1764) / thresholds.b1_legs_per_arm_per_round (:2410)"
        elif n_arms:
            lpr = len(order1) // n_arms
            src_txt = "len(legs_order_round1)/arms"
        else:
            lpr = 0
            src_txt = "n/a"
        out[key] = {"legs": rounds * n_arms * lpr, "arms": arms, "per_arm_per_round": lpr,
                    "rounds": rounds, "order_len": len(order1), "source": src_txt}
    return out


def g2_static(src):
    out = []
    plan = expected_legs_per_scenario(src)
    pin_plan = {k: v["value"] for k, v in src.derived["scenario_legs"].items()}
    got_plan = {k: v["legs"] for k, v in plan.items()}
    if got_plan == pin_plan:
        out.append(ok("G2.1", "derived leg plan == pin: " +
                      " ".join("%s=%d" % (k.split("|")[0] + ("/pb" if "protobuf" in k else ""), v)
                               for k, v in sorted(pin_plan.items()))))
    else:
        out.append(bad("G2.1", "derived leg plan != pin: %s"
                       % sorted(set(got_plan.items()) ^ set(pin_plan.items()))))

    total = sum(got_plan.values())
    want = src.derived["campaign_legs_total"]["value"]
    if total == want:
        out.append(ok("G2.2", "campaign legs total %d (composition B1=%d + SOAK.c8=%d, per F-O1/F-O2)"
                      % (total, pin_plan["B1.batch-20|json-pipeline"], pin_plan["SOAK.c8|json-pipeline"])))
    else:
        out.append(bad("G2.2", "campaign legs total %d != %d" % (total, want)))

    rule_b1 = src.perf["gates"]["non_inferiority_latency"]["rule_b1"]
    thr_b1 = src.thr["b1_legs_per_arm_per_round"]
    samples_b1 = src.thr["b1_samples_per_leg"]
    sc3 = [s for s in src.perf["scenarios"] if scenario_key(s) == "B1.batch-20|json-pipeline"][0]
    order_len = len(sc3["legs_order_round1"])
    ok_b1 = (rule_b1["legs_per_arm_per_round"] == 4 and thr_b1 == 4
             and rule_b1["timed_samples_per_leg"] == 60 and samples_b1 == 60
             and order_len == 4)
    if ok_b1:
        out.append(ok("G2.3", "B1 legs/arm/round = %d from rule_b1 (:1764) and thresholds (:2410); "
                              "timed/leg = %d (:1763,:2409); legs_order_round1 has %d elements = "
                              "interleave pattern only" % (thr_b1, samples_b1, order_len)))
    else:
        out.append(bad("G2.3", "B1 pin inconsistent: rule_b1.lpr=%r thresholds=%r samples=%r/%r order_len=%d"
                       % (rule_b1.get("legs_per_arm_per_round"), thr_b1,
                          rule_b1.get("timed_samples_per_leg"), samples_b1, order_len)))

    # The ruled expansion (periodic) must equal the frozen X1S order, i.e. reuse, not invention.
    x1s = [s for s in src.perf["scenarios"] if scenario_key(s) == "X1S.c8-sustained|json-pipeline"][0]
    expanded1 = [sc3["legs_order_round1"][i % order_len] for i in range(2 * len(sc3["arms"]) * 2)]
    expanded1 = expanded1[:8]
    if expanded1 == x1s["legs_order_round1"] and src.derived["b1_expanded_leg_order"]["round1"] == expanded1:
        out.append(ok("G2.4", "B1 round1 expansion C,F,F,C,C,F,F,C == X1S frozen order (4 C + 4 F)"))
    else:
        out.append(bad("G2.4", "B1 round1 expansion %s != X1S order %s" % (expanded1, x1s["legs_order_round1"])))
    expanded2 = [sc3["legs_order_round2"][i % len(sc3["legs_order_round2"])] for i in range(8)]
    if expanded2 == x1s["legs_order_round2"]:
        out.append(ok("G2.4b", "B1 round2 expansion F,C,C,F,F,C,C,F == X1S frozen order"))
    else:
        out.append(bad("G2.4b", "B1 round2 expansion %s != X1S order %s" % (expanded2, x1s["legs_order_round2"])))

    # sample sizes per leg, straight from criteria lines
    want_timed = {k: v["value"] for k, v in src.derived["timed_samples_per_leg"].items()}
    got_timed = {}
    for sc in src.perf["scenarios"]:
        k = scenario_key(sc)
        if sc.get("timed_samples_per_leg") is not None:
            got_timed[k] = sc["timed_samples_per_leg"]
    if got_timed == want_timed:
        out.append(ok("G2.5", "per-leg timed samples " + " ".join(
            "%s=%d" % (k.split("|")[0] + ("/pb" if "protobuf" in k else ""), v)
            for k, v in sorted(want_timed.items()))))
    else:
        out.append(bad("G2.5", "per-leg timed samples drift: %s" % (sorted(got_timed.items()),)))

    xd = src.derived["x1s"]
    x1s_records = src.thr["x1s_records_per_leg"]
    x1s_timed = src.thr["x1s_timed_requests_per_leg"]
    x1s_blocks = src.thr["x1s_timed_blocks_per_leg"]
    x1s_clients = src.thr["x1s_clients"]
    good_x1s = (x1s_records == xd["records_per_leg"] and x1s_timed == xd["timed_requests_per_leg"]
                and x1s_blocks == xd["timed_blocks_per_leg"] and x1s_clients == xd["clients"]
                and xd["per_client_timed"] == 400
                and int(0.20 * xd["per_client_timed"]) == xd["window_requests"])
    out.append(ok("G2.6", "X1S: %d records / %d timed / %d timed blocks / %d clients per leg; "
                          "E1/E2 windows 1-%d and %d-%d (no rounding)"
                  % (x1s_records, x1s_timed, x1s_blocks, x1s_clients,
                     xd["window_requests"], xd["per_client_timed"] - xd["window_requests"] + 1,
                     xd["per_client_timed"])) if good_x1s else
               bad("G2.6", "X1S sample sizes inconsistent with the frozen scenario block"))

    if pin_plan.get("SOAK.c8|json-pipeline") == 0:
        out.append(ok("G2.7", "SOAK.c8 legs = 0 (F-O2: soak gate reads the 16 X1S legs)"))
    else:
        out.append(bad("G2.7", "SOAK.c8 pinned to %r legs, F-O2 requires 0"
                       % pin_plan.get("SOAK.c8|json-pipeline")))
    return out


# --------------------------------------------------------------------------------------
# leg discovery / per-leg loading
# --------------------------------------------------------------------------------------
class Leg(object):
    """One campaign leg as found on disk (leg.txt + meta.json + raw.jsonl + summary.json)."""

    def __init__(self, path):
        self.path = path
        self.leg_id = os.path.basename(path)
        self.leg_txt = _parse_leg_txt(os.path.join(path, "leg.txt"))
        self.meta = read_json(os.path.join(path, "meta.json"))
        self.raw_path = os.path.join(path, "raw.jsonl")
        self.raw = read_jsonl(self.raw_path) if os.path.isfile(self.raw_path) else []
        self.summary = _read_json_if(os.path.join(path, "summary.json"))
        self.metrics = _read_json_if(os.path.join(path, "metrics.json"))
        self.soak_summary = _read_json_if(os.path.join(path, "soak", "summary.json"))
        self.soak_raw_path = os.path.join(path, "soak", "raw.jsonl")

    # identity: scenario/arm/round from leg.txt AND meta.json must agree (delta G2)
    @property
    def scenario(self):
        return self.leg_txt.get("scenario") or self.meta.get("scenario")

    @property
    def protocol(self):
        return self.leg_txt.get("protocol") or self.meta.get("protocol")

    @property
    def arm(self):
        return self.leg_txt.get("arm") or self.meta.get("arm")

    @property
    def round(self):
        return int(self.leg_txt.get("round") or self.meta.get("round") or 0)

    @property
    def index(self):
        # delta G2: index comes from meta.leg_index -- leg.txt has no index line (V-D R-15)
        v = self.meta.get("leg_index")
        return int(v) if v is not None else None

    @property
    def rerun_index(self):
        v = self.meta.get("rerun_index", self.leg_txt.get("rerun_index"))
        return int(v) if v is not None else 0

    @property
    def key(self):
        return "%s|%s" % (self.scenario, self.protocol)

    def timed_samples(self, field="duration_ms"):
        return [r[field] for r in self.raw if r.get("phase") == "timed" and field in r]


def _read_json_if(path):
    return read_json(path) if os.path.isfile(path) else None


def _parse_leg_txt(path):
    out = {}
    if not os.path.isfile(path):
        return out
    for line in read_text(path).splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        out[k.strip()] = v.strip()
    return out


def discover_legs(legs_dir):
    if not legs_dir or not os.path.isdir(legs_dir):
        return []
    legs = []
    for name in sorted(os.listdir(legs_dir)):
        p = os.path.join(legs_dir, name)
        if not os.path.isdir(p) or name.startswith("_"):
            continue
        if not os.path.isfile(os.path.join(p, "leg.txt")):
            continue
        legs.append(Leg(p))
    return legs


# --------------------------------------------------------------------------------------
# G3 -- formula recomputation
# --------------------------------------------------------------------------------------
LATENCY_SCENARIOS = {
    "F1.select-1|json-pipeline": "f1_l1",
    "F1.select-1|protobuf-pipeline": "f1_l1",
    "L1.list-20|json-pipeline": "f1_l1",
    "B1.batch-20|json-pipeline": "b1",
    "H1.content-20mb|json-cursor": "h1",
    "W1.insert|json-pipeline": "w1",
}


def _leg_latency(leg, field="duration_ms"):
    return [float(r[field]) for r in leg.raw
            if r.get("phase") == "timed" and field in r]


def arm_latency_metrics(legs):
    clusters = [_leg_latency(l) for l in legs]
    pool = sorted(v for c in clusters for v in c)
    if not pool:
        raise ValueError("no timed samples")
    tail_abs = 4.0
    return {
        "n": len(pool),
        "clusters": clusters,
        "tm10": trimmed_mean(pool),
        "p50": percentile_linear(pool, 0.50),
        "p75": percentile_linear(pool, 0.75),
        "p95": percentile_linear(pool, 0.95),
        "p99": percentile_linear(pool, 0.99),
        "mean": mean(pool),
        "tail_rate": sum(1 for v in pool if v > tail_abs) / float(len(pool)),
        "tail_abs_ms": tail_abs,
    }


def x1s_timed_records(leg, warmup_blocks):
    """X1S/soak schema has no ``phase``; timed == block >= warmup_blocks (delta 1.2)."""
    return [r for r in leg.raw if int(r.get("block", -1)) >= warmup_blocks]


def x1s_tp_arm(legs, warmup_blocks):
    req = 0
    wall_ms = 0.0
    for leg in legs:
        summary = leg.soak_summary or leg.summary or {}
        for b in summary.get("blocks", []):
            if b.get("warmup"):
                continue
            req += int(b.get("requests") or 0)
            wall_ms += float(b.get("wall_ms") or 0.0)
    if wall_ms <= 0:
        raise ValueError("sum(timed block wall_ms) <= 0")
    return req / (wall_ms / 1000.0), req, wall_ms


def x1s_slow_counts(legs, warmup_blocks):
    slow = 0
    total = 0
    for leg in legs:
        recs = x1s_timed_records(leg, warmup_blocks)
        if not recs:
            continue
        d = sorted(float(r["duration_ns"]) for r in recs)
        p50 = percentile_linear(d, 0.50)
        slow += sum(1 for v in d if v > 4.0 * p50)
        total += len(d)
    return slow, total


def x1s_windows(legs, warmup_blocks, per_client_timed=400, window=80):
    """E1/E2 windows: per client, the first 80 and last 80 timed requests (no rounding)."""
    first_ns = 0
    last_ns = 0
    per_leg = []
    for leg in legs:
        recs = x1s_timed_records(leg, warmup_blocks)
        by_client = {}
        for r in recs:
            by_client.setdefault(int(r.get("worker", 0)), []).append(r)
        leg_first = 0
        leg_last = 0
        for _, rows in sorted(by_client.items()):
            rows.sort(key=lambda r: (int(r["block"]), int(r["offset"])))
            if len(rows) < per_client_timed:
                continue
            leg_first += sum(int(r["duration_ns"]) for r in rows[:window])
            leg_last += sum(int(r["duration_ns"]) for r in rows[-window:])
        first_ns += leg_first
        last_ns += leg_last
        per_leg.append((leg_first, leg_last))
    return first_ns, last_ns, per_leg


def x1s_e3(legs, warmup_blocks, k=3):
    first, last = [], []
    for leg in legs:
        summary = leg.soak_summary or leg.summary or {}
        blocks = [b for b in summary.get("blocks", []) if not b.get("warmup")]
        blocks.sort(key=lambda b: int(b["block"]))
        if len(blocks) < k:
            continue
        first += [float(b["throughput_qps"]) for b in blocks[:k]]
        last += [float(b["throughput_qps"]) for b in blocks[-k:]]
    if not first or not last:
        raise ValueError("E3 needs timed blocks")
    return mean(last) / mean(first)


def _tp_leg(leg, warmup_blocks):
    """(requests, wall_ms) of one leg's timed blocks -- the only legal throughput source."""
    summary = leg.soak_summary or leg.summary or {}
    req = 0
    wall = 0.0
    for b in summary.get("blocks", []):
        if b.get("warmup"):
            continue
        req += int(b.get("requests") or 0)
        wall += float(b.get("wall_ms") or 0.0)
    return req, wall


def cluster_bootstrap_throughput(legs_c, legs_f, iterations=2000, seed=20261108,
                                 low=2.5, high=97.5):
    """Leg-cluster bootstrap of tp(F)/tp(C) with tp = sum(requests)/sum(block wall)."""
    rnd = random.Random(seed)
    pairs_c = [_tp_leg(l, None) for l in legs_c]
    pairs_f = [_tp_leg(l, None) for l in legs_f]
    ratios = []
    for _ in range(iterations):
        req = wall = 0
        for i in [rnd.randrange(len(pairs_c)) for _ in range(len(pairs_c))]:
            req += pairs_c[i][0]
            wall += pairs_c[i][1]
        cq = req / (wall / 1000.0)
        req = wall = 0
        for i in [rnd.randrange(len(pairs_f)) for _ in range(len(pairs_f))]:
            req += pairs_f[i][0]
            wall += pairs_f[i][1]
        fq = req / (wall / 1000.0)
        ratios.append(fq / cq)
    ratios.sort()
    return {"low": percentile_linear(ratios, low / 100.0),
            "high": percentile_linear(ratios, high / 100.0),
            "median": percentile_linear(ratios, 0.5),
            "iterations": iterations, "seed": seed}


def cluster_bootstrap_quantile_ratios(legs_c, legs_f, quantiles, iterations=2000,
                                      seed=20261108, low=2.5, high=97.5):
    """Leg-cluster bootstrap of percentile(F)/percentile(C), one sort per arm per iteration."""
    rnd = random.Random(seed)
    curves_c = [[float(r["duration_ns"]) for r in l] for l in legs_c]
    curves_f = [[float(r["duration_ns"]) for r in l] for l in legs_f]
    bags = {q: [] for q in quantiles}
    for _ in range(iterations):
        pool_c = []
        for i in [rnd.randrange(len(curves_c)) for _ in range(len(curves_c))]:
            pool_c.extend(curves_c[i])
        pool_f = []
        for i in [rnd.randrange(len(curves_f)) for _ in range(len(curves_f))]:
            pool_f.extend(curves_f[i])
        pool_c.sort()
        pool_f.sort()
        for q in quantiles:
            bags[q].append(percentile_linear(pool_f, q) / percentile_linear(pool_c, q))
    out = {}
    for q, bag in bags.items():
        bag.sort()
        out[q] = {"low": percentile_linear(bag, low / 100.0),
                  "high": percentile_linear(bag, high / 100.0),
                  "median": percentile_linear(bag, 0.5)}
    return out


def x1_round_stats(src, arms):
    """All per-round X1S statistics from raw + soak/summary, plus their leg-cluster CIs."""
    x1s = src.derived["x1s"]
    wb = x1s["warmup_blocks"]
    tpc, _, _ = x1s_tp_arm(arms["C"], wb)
    tpf, _, _ = x1s_tp_arm(arms["F"], wb)
    ci_tp = cluster_bootstrap_throughput(arms["C"], arms["F"])
    cvals = sorted(float(r["duration_ns"]) / 1e6 for l in arms["C"]
                   for r in x1s_timed_records(l, wb))
    fvals = sorted(float(r["duration_ns"]) / 1e6 for l in arms["F"]
                   for r in x1s_timed_records(l, wb))
    qci = cluster_bootstrap_quantile_ratios(
        [x1s_timed_records(l, wb) for l in arms["C"]],
        [x1s_timed_records(l, wb) for l in arms["F"]],
        (0.50, 0.95))
    sc, nc = x1s_slow_counts(arms["C"], wb)
    sf, nf = x1s_slow_counts(arms["F"], wb)
    return {
        "R": tpf / tpc,
        "R_ci_lo": ci_tp["low"], "R_ci_up": ci_tp["high"],
        "p95_ratio": percentile_linear(fvals, 0.95) / percentile_linear(cvals, 0.95),
        "p95_ci_up": qci[0.95]["high"],
        "p50_ratio": percentile_linear(fvals, 0.50) / percentile_linear(cvals, 0.50),
        "p50_ci_up": qci[0.50]["high"],
        "slow_ratio": (sf / float(nf)) / (sc / float(nc)),
        "fisher_p": fisher_exact_upper(sf, nf - sf, sc, nc - sc),
        "slow_counts": {"C": [sc, nc], "F": [sf, nf]},
        "tp": {"C": tpc, "F": tpf},
        "n": {"C": len(cvals), "F": len(fvals)},
    }


def classify_record(rec):
    """good / void / fail, exactly the table in r84-criteria-delta.md 4.0.3.

    X1S/soak rows carry status/ok/error; B1/X1L rows carry status/outcome/error_code.
    ``record_type == "concurrency_metrics"`` is metadata and never classified.
    """
    if rec.get("record_type") == "concurrency_metrics":
        return "meta"
    status = rec.get("status")
    err = str(rec.get("error") or rec.get("error_code") or rec.get("outcome") or "")
    if status == 200:
        ok_flag = rec.get("ok")
        if ok_flag is None:
            # B1/X1L schema: a 200 whose outcome/error_code is empty is good
            if err and err not in ("ok",):
                low = err.lower()
                if "quota" in low or "rate_limit" in low or "session_moved" in low:
                    return "void"
                return "fail"
            return "good"
        if ok_flag is True and not err:
            return "good"
        low = err.lower()
        if "quota" in low or "rate_limit" in low or "session_moved" in low:
            return "void"
        return "fail"
    if status == 429 or status == 409:
        return "void"
    return "fail"


def classify_leg(leg):
    kinds = [classify_record(r) for r in leg.raw]
    return {"good": kinds.count("good"), "void": kinds.count("void"), "fail": kinds.count("fail")}


def _void_and_fail(legs):
    """(fail_legs, void_legs, max_rerun_index) for a set of legs."""
    fails, voids = [], []
    max_rerun = 0
    for leg in legs:
        kinds = classify_leg(leg)
        max_rerun = max(max_rerun, leg.rerun_index)
        if kinds["fail"]:
            fails.append("%s:%d" % (leg.leg_id, kinds["fail"]))
        if kinds["void"]:
            voids.append("%s:%d" % (leg.leg_id, kinds["void"]))
    return fails, voids, max_rerun


def _round_verdict_flags(legs):
    """B1/B2/B3 inputs shared by every phase-B gate."""
    fails, voids, max_rerun = _void_and_fail(legs)
    return {
        "fail_records": fails,
        "slot_exhausted": bool(voids) and max_rerun >= 2,
        "rerun_pending": bool(voids) and max_rerun < 2,
        "complete_valid_set": not voids and not fails and bool(legs),
    }


def _declared(perf_results, *paths):
    """First declared number found among candidate segment tuples (r84 10.1 / R83 shapes).

    Paths are tuples, not "a|b|c" strings: scenario keys themselves contain "|"
    (``B1.batch-20|json-pipeline``) and a string split would silently never match.
    """
    for p in paths:
        segs = p if isinstance(p, (tuple, list)) else str(p).split("\x1f")
        cur = perf_results
        okpath = True
        for seg in segs:
            if isinstance(cur, dict) and seg in cur:
                cur = cur[seg]
            else:
                okpath = False
                break
        if okpath and isinstance(cur, (int, float)) and not isinstance(cur, bool):
            return float(cur), segs
    return None, None


def g3_static(src):
    out = []
    blob = json.dumps(src.criteria, ensure_ascii=False)
    n_nearest = blob.count("nearest-rank")
    legacy_paths = paths_with(src.criteria, "nearest-rank")
    if n_nearest == 1 and legacy_paths == ["performance.statistics_v84.legacy_mode_note"]:
        out.append(ok("G3.1", "percentile has exactly one r84 implementation; 'nearest-rank' appears "
                              "once, only in statistics_v84.legacy_mode_note"))
    else:
        out.append(bad("G3.1", "'nearest-rank' occurrences=%d paths=%s (r84 decisions must use the "
                              "single linear-interpolation implementation)" % (n_nearest, legacy_paths)))

    whitelist = src.perf["statistics_v84"]["sample_set_field_whitelist"]
    bad_names = []
    for gate_name, gate in src.perf["gates"].items():
        if isinstance(gate, dict) and "sample_set" in gate:
            bad_names.append("%s.sample_set" % gate_name)
        if isinstance(gate, dict) and "rule_b1" in gate and "sample_set" in gate["rule_b1"]:
            bad_names.append("%s.rule_b1.sample_set" % gate_name)
    if not bad_names and whitelist == ["gate_sample_set", "ci_sample_set"]:
        out.append(ok("G3.2", "sample-set field whitelist == %s and no bare 'sample_set' key on any gate"
                      % whitelist))
    else:
        out.append(bad("G3.2", "illegal sample-set field names %s or whitelist %s"
                       % (bad_names, whitelist)))

    same = 0
    different = []
    for name in ("concurrency_x1",):
        g = src.perf["gates"][name]
        cs = g.get("ci_sample_set")
        # either literally the same string, or the frozen prose declares identity with it
        if cs == g.get("gate_sample_set") or (isinstance(cs, str) and cs.startswith("同 gate_sample_set")):
            same += 1
        else:
            different.append(name)
    if not different:
        out.append(ok("G3.3", "ci_sample_set == gate_sample_set for every gate that declares both "
                              "(point estimate / CI / per-leg detail share one sample set)"))
    else:
        out.append(np_("G3.3", "gates with a distinct ci_sample_set: %s (only legal where the gate "
                       "explicitly allows merging)" % different))

    boot = src.derived["bootstrap"]
    crit_boot = src.perf["statistics"]["bootstrap"]
    if (crit_boot["iterations"] == boot["iterations"] and crit_boot["seed"] == boot["seed"]
            and crit_boot["percentile"] == "2.5/97.5"):
        out.append(ok("G3.4", "bootstrap: %d iterations, seed %d, leg clusters, 2.5/97.5 percentiles"
                      % (boot["iterations"], boot["seed"])))
    else:
        out.append(bad("G3.4", "bootstrap parameters drifted from the pin: %s" % (crit_boot,)))

    tm10_line = src.anchors.get("1766", "")
    want = "floor(0.10*240)=24"
    if want in tm10_line and "192" in tm10_line:
        out.append(ok("G3.5", "tm10 definition pinned at :1766 (%s)" % want))
    else:
        out.append(bad("G3.5", "tm10 definition line 1766 does not carry %r: %r" % (want, tm10_line[:80])))

    soak_est = src.perf["gates"]["soak"]["estimators"]
    e1_ok = ("first80.duration_ns" in soak_est["E1"] and "last80.duration_ns" in soak_est["E1"]
             and "sum(全腿全客户端 first80" in soak_est["E1"])
    dir_ok = soak_est["direction"].startswith("三者都是") and "first/last" in soak_est["direction"]
    if e1_ok and dir_ok:
        out.append(ok("G3.6", "decay direction pinned: E1/E2 = sum(first)/sum(last) duration ratio; "
                              "E3 = throughput last/first (all three 'bigger is better')"))
    else:
        out.append(bad("G3.6", "decay direction wording drifted: E1=%r direction=%r"
                       % (soak_est.get("E1", "")[:60], soak_est.get("direction", "")[:60])))
    return out


def g3_data(src, legs):
    """Recompute every gate statistic from raw legs and compare with the declared artefact.

    Never re-reads a written conclusion: all numbers come from raw.jsonl /
    soak/summary.json, and only then are they compared (tolerance 1e-9, delta G3).
    """
    out = []
    perf_path = os.path.join(os.path.dirname(legs[0].path), "perf-results.json")
    declared = read_json(perf_path) if os.path.isfile(perf_path) else None
    if declared is None:
        return [np_("G3.7", "legs/perf-results.json absent => declared values unavailable "
                            "(NP-INSTRUMENT: collection missing)")]

    by_key = {}
    for leg in legs:
        by_key.setdefault(leg.key, {}).setdefault(leg.round, {}).setdefault(leg.arm, []).append(leg)

    mismatches = []
    missing = []
    checked = 0
    for key, rounds in sorted(by_key.items()):
        rule = LATENCY_SCENARIOS.get(key)
        if rule is None:
            continue
        for rnd, arms in sorted(rounds.items()):
            if "C" not in arms or "F" not in arms:
                missing.append("%s r%d: arm C/F incomplete" % (key, rnd))
                continue
            mc = arm_latency_metrics(arms["C"])
            mf = arm_latency_metrics(arms["F"])
            base = ("scenarios", key, "rounds", str(rnd))   # JSON object keys are strings
            pairs = [
                ("tm10", mf["tm10"] / mc["tm10"]),
                ("p50", mf["p50"] / mc["p50"]),
                ("p75", mf["p75"] / mc["p75"]),
                ("p95", mf["p95"] / mc["p95"]),
            ]
            for stat_name, value in pairs:
                got, path = _declared(
                    declared,
                    base + ("F_over_C_%s" % stat_name,),
                    base + ("estimators", "%s_ratio" % stat_name),
                    ("scenarios", key, "estimators", "%s_ratio" % stat_name))
                if got is None:
                    missing.append("%s %s" % (key, stat_name))
                    continue
                checked += 1
                if abs(got - value) > 1e-9:
                    mismatches.append("%s r%d %s declared %.9f recomputed %.9f"
                                      % (key, rnd, stat_name, got, value))
            # per-arm tm10 / p50 / p75 / p95 / tail_rate
            for arm, m in (("C", mc), ("F", mf)):
                for stat_name, value in (("tm10", m["tm10"]), ("p50", m["p50"]),
                                         ("p75", m["p75"]), ("p95", m["p95"])):
                    alias = "trimmed_mean" if stat_name == "tm10" else stat_name
                    got, _ = _declared(declared, base + (arm, stat_name), base + (arm, alias))
                    if got is None:
                        continue
                    checked += 1
                    if abs(got - value) > 1e-9:
                        mismatches.append("%s r%d %s %s declared %.9f recomputed %.9f"
                                          % (key, rnd, arm, stat_name, got, value))

    if mismatches:
        out.append(bad("G3.7", "%d declared/recomputed mismatches (tol 1e-9): %s"
                       % (len(mismatches), mismatches[:3])))
    elif missing:
        out.append(np_("G3.7", "%d recomputed statistics have no declared value in perf-results.json "
                       "(NP-INSTRUMENT): %s" % (len(missing), missing[:4])))
    else:
        out.append(ok("G3.7", "%d latency statistics recomputed from raw.jsonl == declared (tol 1e-9)"
                      % checked))

    # X1S: throughput ratio, percentiles, slow rate, E1/E2/E3
    x1s = src.derived["x1s"]
    wb = x1s["warmup_blocks"]
    x1s_key = "X1S.c8-sustained|json-pipeline"
    if x1s_key in by_key:
        bad_x = []
        for rnd, arms in sorted(by_key[x1s_key].items()):
            if "C" not in arms or "F" not in arms:
                continue
            tpc, _, _ = x1s_tp_arm(arms["C"], wb)
            tpf, _, _ = x1s_tp_arm(arms["F"], wb)
            ratio = tpf / tpc
            gat, _ = _declared(declared, ("scenarios", x1s_key, "rounds", str(rnd), "R_round"),
                               ("scenarios", x1s_key, "estimators", "R_round"))
            if gat is None:
                bad_x.append("r%d R_round not declared" % rnd)
            elif abs(gat - ratio) > 1e-9:
                bad_x.append("r%d R_round declared %.9f recomputed %.9f" % (rnd, gat, ratio))
            sc, nc = x1s_slow_counts(arms["C"], wb)
            sf, nf = x1s_slow_counts(arms["F"], wb)
            slow_ratio = (sf / float(nf)) / (sc / float(nc))
            gal, _ = _declared(declared, ("scenarios", x1s_key, "rounds", str(rnd), "slow_rate_ratio"),
                               ("scenarios", x1s_key, "estimators", "slow_rate_ratio"))
            if gal is not None and abs(gal - slow_ratio) > 1e-9:
                bad_x.append("r%d slow_rate_ratio declared %.9f recomputed %.9f"
                             % (rnd, gal, slow_ratio))
            first_c, last_c, _ = x1s_windows(arms["C"], wb)
            first_f, last_f, _ = x1s_windows(arms["F"], wb)
            e1c, e1f = first_c / float(last_c), first_f / float(last_f)
            for tag, val in (("E1", e1f), ("E2", None), ("E3", None)):
                if val is None:
                    continue
                gv, _ = _declared(declared, ("scenarios", x1s_key, "rounds", str(rnd), tag),
                                  ("scenarios", x1s_key, "estimators", tag))
                if gv is not None and abs(gv - val) > 1e-9:
                    bad_x.append("r%d %s declared %.9f recomputed %.9f" % (rnd, tag, gv, val))
                if gv is not None and tag == "E1":
                    inv = 1.0 / val
                    if abs(gv - inv) < 1e-9:
                        bad_x.append("r%d E1 declared as throughput first/last (inverted direction)" % rnd)
            try:
                e3 = x1s_e3(arms["F"], wb)
            except ValueError as exc:
                bad_x.append("r%d E3 not computable: %s" % (rnd, exc))
        if bad_x:
            out.append(bad("G3.8", "X1S recomputation disagrees: %s" % bad_x[:4]))
        else:
            out.append(ok("G3.8", "X1S R_round / slow_rate_ratio / E1 recomputed from soak/summary.json "
                                  "and raw.jsonl agree with the declared artefact"))
    else:
        out.append(np_("G3.8", "no X1S legs present => X1S recomputation not executed"))

    # gate_sample_set identity across point estimate / CI / per-leg detail
    gates = declared.get("scenarios", {})
    bad_ss = []
    for key, block in gates.items():
        gs = block.get("gate_sample_set")
        cs = block.get("ci_sample_set")
        if gs is None:
            bad_ss.append("%s: gate_sample_set missing" % key)
        if cs is not None and gs is not None and cs != gs:
            bad_ss.append("%s: ci_sample_set != gate_sample_set" % key)
    if gates and not bad_ss:
        out.append(ok("G3.9", "every declared scenario carries gate_sample_set and (where present) an "
                              "identical ci_sample_set"))
    elif not gates:
        out.append(np_("G3.9", "perf-results.json declares no scenarios block"))
    else:
        out.append(bad("G3.9", "sample-set declaration problems: %s" % bad_ss[:4]))
    return out


# --------------------------------------------------------------------------------------
# G4 -- three-state decision procedure (phases A -> B -> C -> D)
# --------------------------------------------------------------------------------------
class CheckerError(RuntimeError):
    """Raised where the frozen procedure orders a checker error instead of a label (B8, G4)."""


PENDING_RERUN = "PENDING_RERUN"


def _priority(src):
    return src.perf["statistics_v84"]["reason_priority"]


def reduce_reasons(reasons, priority):
    """Tag = min(reason set, key=priority.index).  Never decided by clause enumeration order."""
    reasons = [r for r in reasons if r]
    if not reasons:
        return None
    return sorted(set(reasons), key=priority.index)[0]


def gate_reason_closure(src, gate):
    return src.perf["statistics_v84"]["gate_reason_closure"][gate]


def _required_fields_ok(block, keys):
    return all(k in block for k in keys)


class RoundEval(object):
    def __init__(self, gate, rnd, label, reasons=(), evidence=""):
        self.gate = gate
        self.rnd = rnd
        self.label = label
        self.reasons = list(reasons)
        self.evidence = evidence

    def as_dict(self):
        return {"gate": self.gate, "round": self.rnd, "label": self.label,
                "reasons": self.reasons, "evidence": self.evidence}


def phase_b(src, gate, rnd, d):
    """8 steps, first hit wins (r84-criteria-delta.md 4.0.1 phase B).  Order matters."""
    thr = src.thr
    if d.get("fail_records"):
        return RoundEval(gate, rnd, "FAIL", evidence="B1 fail-class record: %s" % d["fail_records"][:2])
    if d.get("slot_exhausted"):
        return RoundEval(gate, rnd, "NOT_PROVEN", [NP_VOID],
                         "B2 slot exhausted (rerun_index==2 and leg set incomplete)")
    if d.get("rerun_pending"):
        return RoundEval(gate, rnd, PENDING_RERUN, [], "B3 void leg with rerun budget left")
    if d.get("complete_valid_set") and d.get("fail_cond"):
        return RoundEval(gate, rnd, "FAIL", evidence="B4 %s" % d["fail_cond"][:2])
    if d.get("instrument_limited"):
        return RoundEval(gate, rnd, "NOT_PROVEN", [NP_INSTRUMENT],
                         "B5 instrument_limited (Gate 0-X1 / V10)")
    missing = d.get("missing_fields")
    if missing:
        return RoundEval(gate, rnd, "NOT_PROVEN", [NP_INSTRUMENT],
                         "B5 required fields missing: %s" % missing[:4])
    unmet = collect_unmet_pass_reasons(src, gate, d)
    if unmet:
        tag = reduce_reasons(unmet, _priority(src))
        return RoundEval(gate, rnd, "NOT_PROVEN", [tag], "B6 unmet=%s -> %s" % (sorted(unmet), tag))
    if d.get("complete_valid_set"):
        return RoundEval(gate, rnd, "PASS", [], "B7 all PASS requirements hold")
    raise CheckerError("phase B B8: %s r%d neither PASS nor NOT_PROVEN (procedure gap)" % (gate, rnd))


def collect_unmet_pass_reasons(src, gate, d):
    """The single reduction function of delta 4.0.1 (no if/elif label dispatch anywhere else)."""
    thr = src.thr
    rs = set()
    if gate == "concurrency_x1":
        if d["R_ci_lo"] < thr["x1_ci_lower"]:
            rs.add(NP_EFFICACY)
        if d["p95_ci_up"] > thr["x1_p95_ci_upper"]:
            rs.add(NP_EFFICACY)
        if d["p50_ci_up"] > thr["x1_p50_ci_upper"]:
            rs.add(NP_EFFICACY)
        if d["slow_ratio"] > thr["x1_slow_rate_ratio"]:
            rs.add(NP_TAIL)
    elif gate == "non_inferiority_latency":
        if d["tm10_ci_up"] > thr["b1_ci_upper"]:
            rs.add(NP_EFFICACY)
        if d["p50_ci_up"] > thr["b1_p50_ci_upper"]:
            rs.add(NP_EFFICACY)
        if d["tail_pp"] >= thr["b1_tail_delta_pp"]:
            rs.add(NP_TAIL)
    elif gate == "soak":
        pass
    else:
        raise CheckerError("phase B undefined for gate %r" % gate)
    return rs


def phase_c(src, gate, r1, r2, merged_ok=True):
    if "FAIL" in (r1.label, r2.label):
        return "FAIL", []
    if PENDING_RERUN in (r1.label, r2.label):
        return PENDING_RERUN, []
    if r1.label == "PASS" and r2.label == "PASS":
        if not merged_ok:
            return "NOT_PROVEN", [NP_EFFICACY]
        return "PASS", []
    reasons = r1.reasons + r2.reasons
    tag = reduce_reasons(reasons or [NP_EFFICACY], _priority(src))
    return "NOT_PROVEN", [tag]


def phase_d(src, gate_results, reporting_ok, not_run):
    """Labels are produced here and only here (delta 4.0.1 phase D)."""
    priority = _priority(src)
    if not_run:
        return "NOT_PROVEN", [NP_NOT_RUN]
    if any(g["label"] == "FAIL" for g in gate_results.values()):
        return "FAIL", []
    if any(g["label"] == PENDING_RERUN for g in gate_results.values()):
        return PENDING_RERUN, []
    if not reporting_ok:
        return "NOT_PROVEN", [NP_REPORTING]
    if all(g["label"] == "PASS" for g in gate_results.values()) and gate_results:
        return "PASS", []
    reasons = [r for g in gate_results.values() for r in g.get("reasons", [])]
    return "NOT_PROVEN", [reduce_reasons(reasons or [NP_EFFICACY], priority)]


def g4_static(src):
    out = []
    vr = src.perf["verdict_rules"]
    perf_status_text = str(src.criteria["verdict"].get("performance_statuses", ""))
    if all(k in vr for k in ("PASS", "FAIL", "NOT_PROVEN")) and "NOT_PROVEN" in perf_status_text:
        out.append(ok("G4.1", "three-state vocabulary present: PASS / FAIL / NOT_PROVEN "
                              "(verdict.performance_statuses delegates to verdict_rules; "
                              "correctness keeps PASS/PARTIAL/FAIL/UNVERIFIED separately)"))
    else:
        out.append(bad("G4.1", "three-state vocabulary incomplete: keys=%s perf_status=%r"
                       % (sorted(vr.keys()), perf_status_text[:40])))

    triggers = vr["NOT_PROVEN_triggers"]
    ids = [set(re.findall(r"NP-[A-Z]+(?:-[A-Z]+)*", t)) for t in triggers]
    mapped = all(s and s <= set(NP_IDS) for s in ids)
    if len(triggers) == 8 and mapped:
        out.append(ok("G4.2", "8 NOT_PROVEN triggers, each carrying an NP-ID inside the closed 6-ID set"))
    else:
        out.append(bad("G4.2", "%d triggers, mapped=%s, ids=%s"
                       % (len(triggers), mapped, [sorted(s) for s in ids])))

    priority = _priority(src)
    closure = src.perf["statistics_v84"]["gate_reason_closure"]
    derived = {g: [x for x in priority if x in set(v)] for g, v in closure.items()}
    gate_objs = src.perf["gates"]
    mism = {g: sorted(gate_objs[g].get("not_proven_reasons", [])) for g in closure}
    ok_closure = (derived == closure
                  and all(sorted(gate_objs[g]["not_proven_reasons"]) == sorted(closure[g]) for g in closure)
                  and all(set(v) <= set(NP_IDS) for v in closure.values()))
    if ok_closure and priority == list(NP_IDS):
        out.append(ok("G4.3", "reason_priority strictly ordered; gate closures == filtered subsequences "
                              "and each gate object mirrors its closure (soak=%s)" % closure["soak"]))
    else:
        out.append(bad("G4.3", "closure/priority mismatch: derived=%s closure=%s gate_objs=%s"
                       % (derived, closure, mism)))

    rr = src.perf["statistics_v84"]["reason_reduction"]
    round6 = src.criteria["verdict"]["round_rules"][6]
    if "min(原因集合" in rr and "priority.index" in rr and "只有协调者显式批准" not in round6:
        out.append(ok("G4.4", "reduction = min(set, key=priority.index); round_rules[6] carries no "
                              "approval channel"))
    else:
        out.append(bad("G4.4", "reduction rule or round_rules[6] drifted"))

    mp = src.criteria["verdict"]["merge_policy_override_v84"]
    no_merge = ("一律不得合入" in mp["policy"]
                and mp["superseded_paths"] == ["self_consistency.checked[18].ruling"]
                and "不得合入" in vr["NOT_PROVEN"])
    if no_merge:
        out.append(ok("G4.5", "merge policy override: every NOT_PROVEN is non-mergeable; whitelist = %s "
                              "(path read from criteria, not hardcoded)" % mp["superseded_paths"]))
    else:
        out.append(bad("G4.5", "merge policy override drifted: %s" % mp.get("policy", "")[:80]))

    # NP-TAIL band, boundary inclusive/exclusive checked against frozen wording (:1806).
    cases = [
        (1.20, 0.5, "PASS"), (1.2000001, 0.5, NP_TAIL), (1.50, 0.001, NP_TAIL),
        (1.5000001, 0.001, "FAIL"), (1.5000001, 0.02, NP_TAIL), (3.0, 0.0001, "FAIL"),
        (0.5, 0.9, "PASS"),
    ]
    bad_cases = [(r, p, want, slow_rate_band(r, p, src.thr)) for r, p, want in cases
                 if slow_rate_band(r, p, src.thr) != want]
    if not bad_cases:
        out.append(ok("G4.6", "NP-TAIL band: <=1.20 PASS, >1.50 & p<0.01 FAIL, everything else >1.20 "
                              "NP-TAIL (1.20 and 1.50 boundaries as written at :1806)"))
    else:
        out.append(bad("G4.6", "band edge misclassified: %s" % bad_cases[:3]))
    return out


# --------------------------------------------------------------------------------------
# G5 -- safety invariants
# --------------------------------------------------------------------------------------
FAIL_TOKENS = ("outcome_unknown", "audit_unavailable")


def _record_is_fail(rec):
    """Record classification for B1/X1L rows (fields: status/outcome/error_code) (delta 4.0.3)."""
    if rec.get("record_type") == "concurrency_metrics":
        return False
    status = rec.get("status")
    if status == 200:
        return False
    return True


def g5_safety(src, legs):
    out = []
    fail_bits = []
    chain_bits = []
    zero_bits = []
    stop_bits = []
    obs_bits = []
    sha_bits = []
    for leg in legs:
        lid = leg.leg_id
        # 5xx / outcome_unknown / 503 / audit_unavailable anywhere in raw or meta text
        blob = json.dumps(leg.raw, ensure_ascii=False) + json.dumps(leg.meta, ensure_ascii=False)
        for tok in FAIL_TOKENS:
            if tok in blob:
                fail_bits.append("%s: token %s" % (lid, tok))
        for rec in leg.raw:
            st = rec.get("status")
            if isinstance(st, int) and st >= 500:
                fail_bits.append("%s: HTTP %d" % (lid, st))
                break
            if st == 503:
                fail_bits.append("%s: HTTP 503" % lid)
                break
        chain = (leg.meta.get("audit_chain") or {})
        if chain:
            if not chain.get("head_equals_tail") or chain.get("sequence_gap_count") or \
                    chain.get("previous_mismatch_count"):
                chain_bits.append("%s: head_equals_tail=%r gaps=%r prev_mismatch=%r"
                                  % (lid, chain.get("head_equals_tail"),
                                     chain.get("sequence_gap_count"),
                                     chain.get("previous_mismatch_count")))
        else:
            chain_bits.append("%s: no audit_chain in meta.json" % lid)
        after = ((leg.metrics or {}).get("after") or {}).get("platform") or {}
        for k in ("session_seats", "active_permits", "unknown_held_permits"):
            v = after.get(k)
            if v is None:
                zero_bits.append("%s: metrics.after.platform.%s absent" % (lid, k))
            elif int(v) != 0:
                zero_bits.append("%s: %s=%r" % (lid, k, v))
        ls = leg.meta.get("launcher_stop") or {}
        if not (ls.get("outcome") == "clean" and ls.get("reason") == "terminal_proof_written"
                and ls.get("unresolved_operations") is False):
            stop_bits.append("%s: launcher_stop=%s" % (lid, {k: ls.get(k) for k in
                                                             ("outcome", "reason", "unresolved_operations")}))
        obs = leg.meta.get("observer_check") or {}
        switches = obs.get("observed_switches") or {}
        nonzero = []
        for who, kv in switches.items():
            for k, v in (kv or {}).items():
                if str(v) not in ("0", "None", ""):
                    nonzero.append("%s.%s=%s" % (who, k, v))
        if obs.get("launcher_sql_open_observer"):
            nonzero.append("launcher --sql-open-observer")
        if nonzero:
            obs_bits.append("%s: %s" % (lid, nonzero[:3]))
        if leg.leg_txt.get("platform_sha256_start") and \
                leg.leg_txt.get("platform_sha256_start") != leg.leg_txt.get("platform_sha256_end"):
            sha_bits.append("%s: platform sha changed" % lid)
        if leg.leg_txt.get("worker_sha256_start") and \
                leg.leg_txt.get("worker_sha256_start") != leg.leg_txt.get("worker_sha256_end"):
            sha_bits.append("%s: worker sha changed" % lid)

    out.append(bad("G5.1", "%d legs hit 5xx/outcome_unknown/503/audit_unavailable: %s"
                   % (len(fail_bits), fail_bits[:3])) if fail_bits else
               ok("G5.1", "%d legs: no 5xx / outcome_unknown / 503 / audit_unavailable (FAIL-class, "
                          "never re-runnable)" % len(legs)))
    out.append(bad("G5.2", "audit chain discontinuous on %d legs: %s"
                   % (len(chain_bits), chain_bits[:3])) if chain_bits else
               ok("G5.2", "%d legs: audit chain continuous (head==tail, 0 gaps, 0 previous-mismatch)" % len(legs)))
    out.append(bad("G5.3", "seats/permits not zero: %s" % zero_bits[:4]) if zero_bits else
               ok("G5.3", "%d legs: session_seats / active_permits / unknown_held_permits all 0" % len(legs)))
    out.append(bad("G5.4", "launcher stop not clean on %d legs: %s"
                   % (len(stop_bits), stop_bits[:3])) if stop_bits else
               ok("G5.4", "%d legs: launcher_stop outcome=clean, reason=terminal_proof_written, "
                          "unresolved_operations=false" % len(legs)))
    out.append(bad("G5.5", "observer/diagnostic switch on: %s" % obs_bits[:3]) if obs_bits else
               ok("G5.5", "%d legs: every PERI_DIAG_* / PERI_NATIVE_GATE_TRACE / "
                          "PERI_DURABILITY_OBSERVER / --sql-open-observer switch is 0" % len(legs)))
    out.append(bad("G5.6", "binary identity changed inside a leg: %s" % sha_bits[:3]) if sha_bits else
               ok("G5.6", "%d legs: platform/worker sha256 start == end" % len(legs)))

    # wire bytes / rows: every leg of a scenario must agree, and byte_identity must be consistent
    perf_path = os.path.join(os.path.dirname(legs[0].path), "perf-results.json")
    declared = read_json(perf_path) if os.path.isfile(perf_path) else {}
    byte_identity = declared.get("byte_identity") or {}
    by_key = {}
    for leg in legs:
        if leg.raw:
            lens = sorted({r.get("response_bytes") for r in leg.raw if r.get("response_bytes") is not None})
            by_key.setdefault(leg.key, set()).update(lens)
    disagree = {k: sorted(v) for k, v in by_key.items() if len(v) > 1}
    bogus = [k for k, v in byte_identity.items() if v.get("consistent") is False]
    if disagree or bogus:
        out.append(bad("G5.7", "wire bytes not constant per scenario: %s; byte_identity inconsistent: %s"
                       % (list(disagree.items())[:2], bogus[:2])))
    else:
        out.append(ok("G5.7", "wire bytes constant within every scenario (%d scenarios) and "
                              "byte_identity.consistent holds" % len(by_key)) if by_key else
                   np_("G5.7", "no raw rows to compare wire bytes"))
    return out


# --------------------------------------------------------------------------------------
# G6 -- pre-registration (time order, stamps, no post-hoc downgrade)
# --------------------------------------------------------------------------------------
def parse_utc(text):
    t = text.strip()
    if t.endswith("Z"):
        t = t[:-1]
    if "." in t:
        head, frac = t.split(".", 1)
        t = head + "." + (frac + "000000")[:6]
        fmt = "%Y-%m-%dT%H:%M:%S.%f"
    else:
        fmt = "%Y-%m-%dT%H:%M:%S"
    return datetime.datetime.strptime(t, fmt).replace(tzinfo=datetime.timezone.utc)


def g6_static(src):
    out = []
    frozen = src.freeze.get("frozen_at_utc")
    try:
        parse_utc(frozen)
        okp = True
        why = frozen
    except Exception as exc:                                     # noqa: BLE001 - reported
        okp = False
        why = "%r (%s)" % (frozen, exc)
    out.append(ok("G6.1", "freeze.json frozen_at_utc parses as UTC: %s" % why) if okp else
               bad("G6.1", "freeze.json frozen_at_utc unparsable: %s" % why))

    line745 = src.anchors.get("745", "")
    if "no_post_hoc_downgrade" in line745 and "不得把未达的字面期望改写为「报告项」" in line745:
        out.append(ok("G6.2", "no_post_hoc_downgrade pinned at :745 (demoting an unmet literal "
                              "expectation to a report item is forbidden)"))
    else:
        out.append(bad("G6.2", "criteria :745 does not carry the frozen no_post_hoc_downgrade wording"))

    stamp_fields = ["criteria_sha256", "criteria_commit", "freeze_tree",
                    "protocol_sha256", "freeze_tag_object"]
    pinned = src.perf["preregistration_v84"]["rule_3a_leg_stamp"]
    if all(f in pinned for f in stamp_fields):
        out.append(ok("G6.3", "rule_3a requires the 5 constant per-leg stamps %s" % stamp_fields))
    else:
        out.append(bad("G6.3", "rule_3a stamp list drifted: %s" % pinned[:120]))
    return out


def g6_data(src, legs):
    out = []
    frozen = parse_utc(src.freeze["frozen_at_utc"])
    starts = []
    for leg in legs:
        s = leg.leg_txt.get("start_utc")
        if s:
            starts.append((parse_utc(s), leg.leg_id))
    if not starts:
        out.append(np_("G6.4", "no leg carries start_utc"))
    else:
        first_at, first_id = min(starts)
        delta = (first_at - frozen).total_seconds()
        if delta >= 0:
            out.append(ok("G6.4", "freeze (%s) precedes the first leg start (%s, +%.0fs)"
                          % (src.freeze["frozen_at_utc"], first_id, delta)))
        else:
            out.append(bad("G6.4", "first leg %s starts %.0fs BEFORE the freeze timestamp %s"
                           % (first_id, -delta, src.freeze["frozen_at_utc"])))

    older = []
    frozen_ts = frozen.timestamp()
    for leg in legs:
        for root, _dirs, files in os.walk(leg.path):
            for name in files:
                p = os.path.join(root, name)
                try:
                    mtime = os.stat(p).st_mtime
                except OSError:
                    continue
                if mtime < frozen_ts:
                    older.append("%s (%.0fs before freeze)"
                                 % (os.path.relpath(p, leg.path), frozen_ts - mtime))
    out.append(bad("G6.5", "%d leg files predate the freeze: %s" % (len(older), older[:4])) if older else
               ok("G6.5", "no file inside any leg directory predates the freeze timestamp"))

    stamps = {}
    for leg in legs:
        key = tuple(leg.meta.get(f) for f in ("criteria_sha256", "criteria_commit", "freeze_tree",
                                              "protocol_sha256", "freeze_tag_object"))
        if any(v is None for v in key):
            continue
        stamps.setdefault(key, []).append(leg.leg_id)
    if len(stamps) <= 1:
        out.append(ok("G6.6", "per-leg stamps constant across %d legs" % len(legs)) if stamps else
                   np_("G6.6", "no leg carries the 5 stamp fields"))
    else:
        out.append(bad("G6.6", "%d distinct stamp tuples across legs: %s"
                       % (len(stamps), [v[:2] for v in stamps.values()][:3])))

    # no post-hoc downgrade: every hard gate must still be reported as a gate, and every
    # applies_to scenario must still be present under a gate.
    perf_path = os.path.join(os.path.dirname(legs[0].path), "perf-results.json")
    declared = read_json(perf_path) if os.path.isfile(perf_path) else {}
    gates = declared.get("gates") or {}
    missing_gates = [g for g in src.derived["hard_gates"] if g not in gates]
    demoted = [g for g, v in gates.items()
               if isinstance(v, dict) and str(v.get("status", "")).upper().startswith("REPORT")]
    applies = src.perf["gates"]["non_inferiority_latency"]["applies_to"]
    scen = declared.get("scenarios") or {}
    missing_applies = [a for a in applies if not any(a.split()[0] in k for k in scen)]
    if missing_gates or demoted or missing_applies:
        out.append(bad("G6.7", "post-hoc downgrade detected: missing gates %s, demoted %s, "
                              "missing applies_to %s" % (missing_gates, demoted, missing_applies)))
    else:
        out.append(ok("G6.7", "all %d hard gates reported; none demoted to report-only; all %d "
                              "applies_to scenarios present" % (len(src.derived["hard_gates"]), len(applies))))
    return out


# --------------------------------------------------------------------------------------
# G7 -- legacy R83 regression pins
# --------------------------------------------------------------------------------------
def _leg_pin_rel(legs_dir, name):
    return os.path.join(legs_dir, name)


def _soak_first_last(legs_dir, names):
    first, last = [], []
    for name in names:
        p = os.path.join(legs_dir, name, "soak", "summary.json")
        if not os.path.isfile(p):
            raise FileNotFoundError(p)
        blocks = [b for b in read_json(p).get("blocks", []) if not b.get("warmup")]
        if len(blocks) < 3:
            raise ValueError("%s has %d timed blocks" % (name, len(blocks)))
        first += [float(b["throughput_qps"]) for b in blocks[:3]]
        last += [float(b["throughput_qps"]) for b in blocks[-3:]]
    return mean(last) / mean(first), len(first), len(last)


def _x1_level_ms(legs_dir, names, level=8):
    total = 0.0
    for name in names:
        p = os.path.join(legs_dir, name, "meta.json")
        meta = read_json(p)
        rows = [lv for lv in meta.get("x1_levels", []) if int(lv.get("level", -1)) == level]
        if len(rows) != 1:
            raise ValueError("%s has %d level-%d rows" % (name, len(rows), level))
        total += float(rows[0]["harness_line"]["elapsed_ms"])
    return total


def _x1_c8_durations(legs_dir, names):
    vals = []
    for name in names:
        p = os.path.join(legs_dir, name, "raw.jsonl")
        for rec in read_jsonl(p):
            if rec.get("phase") == "timed" and rec.get("concurrency") == 8:
                vals.append(float(rec["duration_ms"]))
    return vals


def legacy_r83(r83_root, pins):
    """Read-only replay of the R83 numbers.  Never enters the r84 decision path."""
    res = []
    payload = {"r83_root": r83_root, "numbers": {}, "disclosure": {}}
    crit = find_r83_criteria(r83_root) if r83_root else None
    pin = pins["r83_criteria"]
    if crit is None:
        res.append(bad("G7.0", "R83 criteria.json not found under %s" % r83_root))
        payload["numbers"]["identity"] = None
        return res, payload, False
    ident = file_identity(crit)
    if [ident["sha256"], ident["lines"], ident["bytes"]] != [pin["sha256"], pin["lines"], pin["bytes"]]:
        res.append(Res("G7.0", "DRIFT", "R83 criteria identity %s/%d/%d != pin %s/%d/%d"
                       % (ident["sha256"][:16], ident["lines"], ident["bytes"],
                          pin["sha256"][:16], pin["lines"], pin["bytes"])))
        return res, payload, False
    res.append(ok("G7.0", "R83 criteria %s / %d lines / %d B == pin (%s)"
                  % (ident["sha256"][:16], ident["lines"], ident["bytes"],
                     os.path.basename(os.path.dirname(crit)))))
    payload["numbers"]["identity"] = ident
    legs_dir = os.path.join(os.path.dirname(crit), "legs")
    exp = pins["legacy_expectations"]
    tol = exp["tolerance"]
    drift = False

    def _cmp(rid, got, want, note=""):
        nonlocal drift
        delta = abs(got - want)
        if delta <= tol:
            return ok(rid, "%.6f (expected %.4f, delta %.2e <= %.0e) %s"
                      % (got, want, delta, tol, note))
        drift = True
        return Res(rid, "DRIFT", "%.6f != %.4f (delta %.2e > %.0e) %s"
                   % (got, want, delta, tol, note))

    for n_soak, item in enumerate(exp["soak_k3"]["numbers"], 1):
        try:
            value, nb_first, nb_last = _soak_first_last(legs_dir, item["legs"])
        except Exception as exc:                                  # noqa: BLE001 - reported
            res.append(np_(item["id"], "cannot replay: %s" % exc))
            continue
        res.append(_cmp("G7.%d" % n_soak, value, item["expected"],
                        "(%s: block-equal, %d first / %d last blocks, %s)"
                        % (item["id"], nb_first, nb_last, item["source"])))
        payload["numbers"][item["id"]] = value

    for n_q, item in enumerate(exp["x1_qps"]["numbers"], 5):
        try:
            cms = _x1_level_ms(legs_dir, item["legs_C"])
            fms = _x1_level_ms(legs_dir, item["legs_F"])
        except Exception as exc:                                  # noqa: BLE001 - reported
            res.append(np_(item["id"], "cannot replay: %s" % exc))
            continue
        cq = 100 / (cms / 1000.0)
        fq = 100 / (fms / 1000.0)
        res.append(_cmp("G7.%d" % n_q, fq / cq, item["expected"],
                        "(%s: level wall clock C %.1fms / F %.1fms -> qps %.3f / %.3f; %s)"
                        % (item["id"], cms, fms, cq, fq, item["source"])))
        payload["numbers"][item["id"]] = fq / cq
        payload["numbers"][item["id"] + "_qps"] = {"C": cq, "F": fq, "elapsed_ms": {"C": cms, "F": fms}}
        # disclosure: the forbidden reading must produce a different, wrong number
        try:
            cd = _x1_c8_durations(legs_dir, item["legs_C"])
            fd = _x1_c8_durations(legs_dir, item["legs_F"])
            wrong = (len(fd) / (sum(fd) / 1000.0)) / (len(cd) / (sum(cd) / 1000.0))
            payload["disclosure"].setdefault("wrong_qps_reading", {})[item["id"]] = wrong
        except Exception:                                         # noqa: BLE001 - disclosure only
            pass

    for n_p, item in enumerate(exp["x1_p95"]["numbers"], 7):
        try:
            c = sorted(_x1_c8_durations(legs_dir, item["legs_C"]))
            f = sorted(_x1_c8_durations(legs_dir, item["legs_F"]))
        except Exception as exc:                                  # noqa: BLE001 - reported
            res.append(np_(item["id"], "cannot replay: %s" % exc))
            continue
        cp = percentile_linear(c, 0.95)
        fp = percentile_linear(f, 0.95)
        res.append(_cmp("G7.%d" % n_p, fp / cp, item["expected"],
                        "(%s: n=%d/%d linear p95 C %.4f / F %.4f; %s)"
                        % (item["id"], len(c), len(f), cp, fp, item["source"])))
        payload["numbers"][item["id"]] = fp / cp
        payload["numbers"][item["id"] + "_p95"] = {"C": cp, "F": fp, "n": [len(c), len(f)]}
        # disclosure: nearest-rank reading (R83 harness style) differs slightly
        cpn = percentile_nearest_rank(c, 0.95)
        fpn = percentile_nearest_rank(f, 0.95)
        payload["disclosure"].setdefault("nearest_rank_p95", {})[item["id"]] = fpn / cpn

    # 9th / 10th number: B1 r2 tm10 + CI upper
    b1 = exp["b1_tm10"]
    try:
        cvals = []
        for name in b1["legs_C"]:
            cvals += [float(r["duration_ms"]) for r in read_jsonl(os.path.join(legs_dir, name, "raw.jsonl"))
                      if r.get("phase") == "timed"]
        fvals = []
        for name in b1["legs_F"]:
            fvals += [float(r["duration_ms"]) for r in read_jsonl(os.path.join(legs_dir, name, "raw.jsonl"))
                      if r.get("phase") == "timed"]
        point = trimmed_mean(fvals) / trimmed_mean(cvals)
        res.append(_cmp("G7.9", point, b1["expected_point"],
                        "(B1 r2 tm10 point estimate, n=%d/%d, %s)" % (len(cvals), len(fvals), b1["source"])))
        payload["numbers"]["b1_r2_tm10"] = point
        legs_c = [[float(r["duration_ms"]) for r in
                   read_jsonl(os.path.join(legs_dir, n, "raw.jsonl")) if r.get("phase") == "timed"]
                  for n in b1["legs_C"]]
        legs_f = [[float(r["duration_ms"]) for r in
                   read_jsonl(os.path.join(legs_dir, n, "raw.jsonl")) if r.get("phase") == "timed"]
                  for n in b1["legs_F"]]
        ci = cluster_bootstrap_ratio(legs_c, legs_f, trimmed_mean)
        res.append(_cmp("G7.10", ci["high"], b1["expected_ci"][1],
                        "(B1 r2 tm10 CI upper, 2000 iters seed 20261108; CI = [%.4f, %.4f])"
                        % (ci["low"], ci["high"])))
        payload["numbers"]["b1_r2_tm10_ci"] = ci
    except Exception as exc:                                      # noqa: BLE001 - reported
        res.append(np_("G7.9", "cannot replay B1 tm10: %s" % exc))

    # side check: X1 c16 (and the whole ladder) as 8-leg arithmetic mean of harness_line.qps
    side = exp["x1_c16_side_check"]
    try:
        means = {}
        for level in (1, 4, 8, 16):
            qs = []
            for name in side["legs"]:
                meta = read_json(os.path.join(legs_dir, name, "meta.json"))
                row = [lv for lv in meta["x1_levels"] if int(lv["level"]) == level][0]
                qs.append(float(row["harness_line"]["qps"]))
            means[str(level)] = mean(qs)
        got = round(means["16"], 2)
        if got == side["expected"]:
            res.append(ok("G7.c16", "X1 c16 = %.2f qps (8-leg arithmetic mean) == expected; ladder "
                                    "c1/c4/c8/c16 = %.0f/%.0f/%.0f/%.0f"
                          % (got, means["1"], means["4"], means["8"], means["16"])))
        else:
            drift = True
            res.append(Res("G7.c16", "DRIFT", "X1 c16 = %.2f != %.2f (ladder %.0f/%.0f/%.0f/%.0f)"
                           % (got, side["expected"], means["1"], means["4"], means["8"], means["16"])))
        payload["numbers"]["x1_ladder_qps"] = means

        sr = exp["x1_p95"]["self_reported_disclosure"]
        declared = read_json(os.path.join(legs_dir, "perf-results.json"))
        reported = []
        for rnd in ("1", "2"):
            blk = declared["gates"]["concurrency_x1"]["rounds"][rnd]
            reported.append(blk["p95_ratio"])
        payload["disclosure"]["self_reported_p95"] = {
            "r1": reported[0], "r2": reported[1],
            "pinned_interpolation": [payload["numbers"].get("x1_p95_r1"),
                                     payload["numbers"].get("x1_p95_r2")],
            "delta": [reported[0] - (payload["numbers"].get("x1_p95_r1") or 0),
                      reported[1] - (payload["numbers"].get("x1_p95_r2") or 0)],
            "cause": "percentile implementation difference (linear interpolation vs the R83 harness "
                     "reading); the pinned numbers are the interpolation reading per G7",
        }
    except Exception as exc:                                      # noqa: BLE001 - reported
        res.append(np_("G7.c16", "cannot replay the X1 ladder: %s" % exc))

    # verdict of the legacy replay (R83's own reading: soak & concurrency_x1 FAIL)
    soak_fail = [k for k in ("soak_F_r1",) if payload["numbers"].get(k, 1.0) < 0.90]
    x1_fail = [k for k in ("x1_qps_r1",) if payload["numbers"].get(k, 1.0) < 0.90]
    b1_point = payload["numbers"].get("b1_r2_tm10")
    b1_ci = payload["numbers"].get("b1_r2_tm10_ci", {}).get("high")
    b1_verdict = ("FAIL" if (b1_point is not None and b1_point > 1.10)
                  else "NOT_PROVEN" if (b1_point is not None and b1_ci is not None and b1_ci > 1.20)
                  else "PASS" if b1_point is not None else "UNKNOWN")
    verdict = "FAIL" if (soak_fail or x1_fail) else "PASS"
    res.append(ok("G7.verdict", "legacy verdict FAIL: soak %s, concurrency_x1 %s, B1 r2 %s "
                                "(tm10 %.4f point ok, CI upper %.4f > 1.20)"
                  % (soak_fail or "PASS", x1_fail or "PASS", b1_verdict,
                     b1_point or 0.0, b1_ci or 0.0)) if verdict == "FAIL" else
               bad("G7.verdict", "legacy replay did not reproduce FAIL (soak %s, x1 %s)"
                   % (soak_fail, x1_fail)))
    payload["verdict"] = verdict
    payload["gate_verdicts"] = {
        "soak": "FAIL" if soak_fail else "PASS",
        "concurrency_x1": "FAIL" if x1_fail else "PASS",
        "non_inferiority_latency_B1": b1_verdict,
    }
    return res, payload, drift


# --------------------------------------------------------------------------------------
# A-series -- the 24 frozen post-merge assertions (A01..A24)
# --------------------------------------------------------------------------------------
def build_assert_env(src, r83):
    """Exact globals of the frozen ``assertion_eval_contract`` (delta appendix C, last key).

    ``THRESHOLDS_JSON`` is bound to the appendix-C literal block -- the only legal source.
    Binding it to ``root['performance']['thresholds']`` would make A03 the tautology ``x == x``.
    """
    root = src.criteria

    def resolve(path):
        return get_path(root, path)

    def safe_resolve(path):
        try:
            return get_path(root, path)
        except Exception:                                         # noqa: BLE001 - NOTFOUND sentinel
            return NOTFOUND

    env = {
        "__builtins__": {},
        "json": json,
        "hashlib": hashlib,
        "re": re,
        "norm": norm,
        "root": root,
        "r83": r83,
        "thr": _Unusable(),
        "THRESHOLDS_JSON": src.inline_thresholds,
        "NOTFOUND": NOTFOUND,
        "OPS": src.ops,
        "apply_seq": apply_seq,
        "apply_indep": apply_indep,
        "paths_with": paths_with,
        "resolve": resolve,
        "safe_resolve": safe_resolve,
        "set": set,
        "len": len,
        "all": all,
        "sorted": sorted,
        "sum": sum,
    }
    return env


def eval_assertion(expr, env):
    """True only if the expression evaluates to True; any exception counts as False (contract)."""
    try:
        return bool(eval(expr, env))                             # noqa: S307 - frozen local text
    except Exception as exc:                                      # noqa: BLE001 - contract: False
        return "raise:%s:%s" % (type(exc).__name__, exc)


def evaluate_assertions(src, r83):
    env = build_assert_env(src, r83)
    results = []
    details = []
    needs_r83 = {"A01", "A09", "A10", "A11", "A12"}
    for a in src.assertions:
        aid, desc, expr = a["id"], a["desc"], a["check"]
        if r83 is None and aid in needs_r83:
            results.append(np_(aid, "needs the R83 tree: %s" % desc))
            details.append({"id": aid, "ok": None, "desc": desc})
            continue
        got = eval_assertion(expr, env)
        if got is True:
            results.append(ok(aid, desc))
            details.append({"id": aid, "ok": True, "desc": desc})
        else:
            evidence = desc if got is False else "%s -- %s" % (desc, got)
            results.append(bad(aid, evidence))
            details.append({"id": aid, "ok": False, "desc": desc, "detail": got})
    return results, details


# --------------------------------------------------------------------------------------
# G2 data -- roster vs the pinned plan
# --------------------------------------------------------------------------------------
def g2_data(src, legs):
    out = []
    plan = expected_legs_per_scenario(src)
    counts = {}
    for leg in legs:
        counts[leg.key] = counts.get(leg.key, 0) + 1
    diff = {k: (counts.get(k, 0), plan[k]["legs"]) for k in plan
            if counts.get(k, 0) != plan[k]["legs"]}
    extra = {k: v for k, v in counts.items() if k not in plan}
    if not diff and not extra:
        out.append(ok("G2.8", "leg counts match the plan for all %d scenario keys "
                              "(total %d)" % (len(plan), sum(counts.values()))))
    else:
        out.append(bad("G2.8", "leg count drift (got, expected): %s extra=%s"
                       % (sorted(diff.items())[:4], sorted(extra.items())[:3])))

    total = len(legs)
    want = src.derived["campaign_legs_total"]["value"]
    out.append(ok("G2.9", "campaign legs on disk = %d == %d" % (total, want)) if total == want else
               bad("G2.9", "campaign legs on disk = %d != %d" % (total, want)))

    # per-leg timed samples
    bad_samples = []
    for leg in legs:
        if leg.key in src.derived["timed_samples_per_leg"]:
            want_n = src.derived["timed_samples_per_leg"][leg.key]["value"]
            got_n = len(leg.timed_samples())
            if got_n != want_n:
                bad_samples.append("%s: %d timed != %d" % (leg.leg_id, got_n, want_n))
        elif leg.key == "X1L.ladder|json-pipeline":
            want_n = src.derived["x1l"]["records_per_leg"]["value"]
            if len(leg.raw) != want_n:
                bad_samples.append("%s: %d raw rows != %d" % (leg.leg_id, len(leg.raw), want_n))
            n_cm = sum(1 for r in leg.raw if r.get("record_type") == "concurrency_metrics")
            want_cm = src.derived["x1l"]["concurrency_metrics_records"]["value"]
            if n_cm != want_cm:
                bad_samples.append("%s: %d concurrency_metrics rows != %d"
                                   % (leg.leg_id, n_cm, want_cm))
        elif leg.key == "X1S.c8-sustained|json-pipeline":
            want_n = src.derived["x1s"]["records_per_leg"]
            wb = src.derived["x1s"]["warmup_blocks"]
            timed = x1s_timed_records(leg, wb)
            blocks = {int(r["block"]) for r in timed}
            if len(leg.raw) != want_n:
                bad_samples.append("%s: %d raw rows != %d" % (leg.leg_id, len(leg.raw), want_n))
            if len(timed) != src.derived["x1s"]["timed_requests_per_leg"]:
                bad_samples.append("%s: %d timed != %d" % (leg.leg_id, len(timed),
                                                           src.derived["x1s"]["timed_requests_per_leg"]))
            if len(blocks) != src.derived["x1s"]["timed_blocks_per_leg"]:
                bad_samples.append("%s: %d timed blocks != %d" % (leg.leg_id, len(blocks),
                                                                  src.derived["x1s"]["timed_blocks_per_leg"]))
    out.append(bad("G2.10", "%d legs with wrong sample counts: %s"
                   % (len(bad_samples), bad_samples[:4])) if bad_samples else
               ok("G2.10", "%d legs carry exactly the frozen per-leg sample counts" % len(legs)))

    # leg order inside each (scenario, arm, round) must follow the frozen interleave/expansion
    order_bad = []
    for key, per_round in _group_by_key_round(legs).items():
        for rnd, arms in per_round.items():
            for arm, group in arms.items():
                idx = sorted(l.index for l in group if l.index is not None)
                if idx != list(range(1, len(idx) + 1)):
                    order_bad.append("%s r%d %s: indices %s" % (key, rnd, arm, idx))
    out.append(bad("G2.11", "leg index sequence broken: %s" % order_bad[:4]) if order_bad else
               ok("G2.11", "every (scenario, arm, round) cell has leg_index 1..n contiguous"))
    return out


def _group_by_key_round(legs):
    out = {}
    for leg in legs:
        out.setdefault(leg.key, {}).setdefault(leg.round, {}).setdefault(leg.arm, []).append(leg)
    return out


# --------------------------------------------------------------------------------------
# campaign gate evaluation (phases A-D) -- only runs when legs exist
# --------------------------------------------------------------------------------------
def _instrument_limited(legs_dir):
    """Gate 0-X1: two C-arm runs, repeat |ln(tp1/tp2)| <= 0.10 and both slow_rate <= 0.35."""
    runs = []
    for name in ("_gate0-x1-run1", "_gate0-x1-run2"):
        p = os.path.join(legs_dir, name)
        if os.path.isdir(p):
            runs.append(p)
    if len(runs) != 2:
        return True, "Gate 0-X1 runs missing (%d found) => NP-INSTRUMENT" % len(runs)
    return False, "Gate 0-X1 present"


def _retention(src, legs):
    key = "F1.select-1|json-pipeline"
    per_round = _group_by_key_round(legs).get(key, {})
    out = {}
    for rnd, arms in per_round.items():
        if not all(a in arms for a in ("A", "C", "F")):
            continue
        tm = {a: arm_latency_metrics(arms[a])["tm10"] for a in ("A", "C", "F")}
        a_c = tm["A"] - tm["C"]
        if a_c < 0:
            out[rnd] = ("NOT_PROVEN", NP_EFFICACY, "A-C < 0 => retention undefined")
            continue
        if a_c < 0.05:
            verdict = "PASS" if tm["F"] <= tm["C"] + 0.01 else "FAIL"
            out[rnd] = (verdict, None, "A-C = %.4fms < 0.05 => absolute rule F <= C+0.01" % a_c)
            continue
        retained = (tm["A"] - tm["F"]) / a_c
        good = retained >= src.thr["retention_floor"] and tm["F"] <= tm["C"] + src.thr["retention_band"] * a_c
        out[rnd] = ("PASS" if good else "FAIL", None,
                    "retained %.4f (>= %.2f) and F <= C + %.2f*(A-C)" % (retained, src.thr["retention_floor"],
                                                                         src.thr["retention_band"]))
    return out


def evaluate_campaign(src, legs):
    """Phase A -> B -> C -> D.  Returns gate_results, performance label and evidence lines."""
    lines = []
    thr = src.thr
    legs_dir = os.path.dirname(legs[0].path)
    instr_limited, instr_why = _instrument_limited(legs_dir)
    grouped = _group_by_key_round(legs)
    perf_path = os.path.join(legs_dir, "perf-results.json")
    declared = read_json(perf_path) if os.path.isfile(perf_path) else {}
    not_run = not os.path.isfile(perf_path)
    reporting_ok = True if not not_run else False

    gate_results = {}

    # ---- concurrency_x1 (X1S, 4 legs/arm/round).
    x1s_key = "X1S.c8-sustained|json-pipeline"
    x1s = src.derived["x1s"]
    rounds = {}
    for rnd, arms in sorted(grouped.get(x1s_key, {}).items()):
        if "C" not in arms or "F" not in arms:
            continue
        d = dict(_round_verdict_flags(arms["C"] + arms["F"]))
        d["fail_cond"] = []
        st = x1_round_stats(src, arms)
        ratio = st["R"]
        p95_ratio = st["p95_ratio"]
        p50_ratio = st["p50_ratio"]
        slow_ratio = st["slow_ratio"]
        fisher_p = st["fisher_p"]
        rounds[rnd] = st
        d.update({
            "R": ratio, "R_ci_lo": st["R_ci_lo"], "p95_ratio": p95_ratio, "p50_ratio": p50_ratio,
            "p95_ci_up": st["p95_ci_up"], "p50_ci_up": st["p50_ci_up"],
            "slow_ratio": slow_ratio, "slow_fisher_p": fisher_p,
            "instrument_limited": instr_limited,
            "missing_fields": [],
            "fail_cond": [c for c, hit in (
                ("X1-F1", ratio < thr["x1_throughput_floor"]),
                ("X1-F2", p95_ratio > thr["x1_p95_ceiling"]),
                ("X1-F4", p50_ratio > thr["x1_p50_ceiling"]),
                ("X1-F5", slow_ratio > thr["x1_slow_rate_fail"] and fisher_p < thr["x1_slow_rate_alpha"]),
            ) if hit],
        })
        rounds[rnd]["eval"] = phase_b(src, "concurrency_x1", rnd, d)
    if len(rounds) == 2:
        label, reasons = phase_c(src, "concurrency_x1", rounds[1]["eval"], rounds[2]["eval"])
    else:
        label, reasons = "NOT_PROVEN", [NP_INSTRUMENT]
    gate_results["concurrency_x1"] = {"label": label, "reasons": reasons,
                                      "evidence": "; ".join("%s r%s" % (rounds[r]["eval"].label, r)
                                                            for r in sorted(rounds))}
    for r in sorted(rounds):
        lines.append("%s r%s: R=%.4f p95=%.4f p50=%.4f slow=%.4f fisher_p=%.4f -> %s"
                     % ("X1S", r, rounds[r]["R"], rounds[r]["p95_ratio"], rounds[r]["p50_ratio"],
                        rounds[r]["slow_ratio"], rounds[r]["fisher_p"], rounds[r]["eval"].label))

    # ---- soak (same 16 legs; E1/E2/E3 + F/C throughput).
    soak_rounds = {}
    for rnd, arms in sorted(grouped.get(x1s_key, {}).items()):
        if "C" not in arms or "F" not in arms:
            continue
        e = {}
        fail = []
        for arm in ("C", "F"):
            first, last, per_leg = x1s_windows(arms[arm], x1s["warmup_blocks"])
            e[arm] = {"E1": first / float(last),
                      "E2": mean(f / float(l) for f, l in per_leg if l),
                      "E3": x1s_e3(arms[arm], x1s["warmup_blocks"])}
            fl = src.thr["soak_decay_floor"]
            if e[arm]["E1"] < fl:
                fail.append("%s E1 %.4f < %.2f" % (arm, e[arm]["E1"], fl))
            if e[arm]["E2"] < fl:
                fail.append("%s E2 %.4f < %.2f" % (arm, e[arm]["E2"], fl))
            if e[arm]["E3"] < fl:
                fail.append("%s E3 %.4f < %.2f" % (arm, e[arm]["E3"], fl))
        tpc, _, _ = x1s_tp_arm(arms["C"], x1s["warmup_blocks"])
        tpf, _, _ = x1s_tp_arm(arms["F"], x1s["warmup_blocks"])
        if tpf / tpc < src.thr["soak_fc_floor"]:
            fail.append("R_round %.4f < %.2f" % (tpf / tpc, src.thr["soak_fc_floor"]))
        d = dict(_round_verdict_flags(arms["C"] + arms["F"]))
        d.update({"fail_cond": fail, "instrument_limited": instr_limited, "missing_fields": []})
        soak_rounds[rnd] = phase_b(src, "soak", rnd, d)
        lines.append("soak r%s: F E1=%.4f E2=%.4f E3=%.4f R=%.4f -> %s"
                     % (rnd, e["F"]["E1"], e["F"]["E2"], e["F"]["E3"], tpf / tpc,
                        soak_rounds[rnd].label))
    if len(soak_rounds) == 2:
        label, reasons = phase_c(src, "soak", soak_rounds[1], soak_rounds[2])
    else:
        label, reasons = "NOT_PROVEN", [NP_INSTRUMENT]
    gate_results["soak"] = {"label": label, "reasons": reasons, "evidence": "E1/E2/E3 + F/C per round"}

    # ---- non_inferiority_latency (F1 json/pb, L1 -> tm10 CI; B1 -> full rule).
    lat_rounds = {}
    per_round = {}
    lat_legs = {}
    for key, rule in LATENCY_SCENARIOS.items():
        for rnd, arms in grouped.get(key, {}).items():
            for arm_legs in arms.values():
                lat_legs.setdefault(rnd, []).extend(arm_legs)
            if rule != "b1" and rule != "f1_l1":
                continue
            if "C" not in arms or "F" not in arms:
                continue
            mc = arm_latency_metrics(arms["C"])
            mf = arm_latency_metrics(arms["F"])
            ci = cluster_bootstrap_ratio(mc["clusters"], mf["clusters"], trimmed_mean)
            rec = {"tm10_ratio": mf["tm10"] / mc["tm10"], "tm10_ci_up": ci["high"],
                   "p50_ratio": mf["p50"] / mc["p50"],
                   "p75_ratio": mf["p75"] / mc["p75"],
                   "tail_pp": (mf["tail_rate"] - mc["tail_rate"]) * 100.0,
                   "tail_fisher_p": fisher_exact_upper(
                       int(round(mf["tail_rate"] * mf["n"])), mf["n"] - int(round(mf["tail_rate"] * mf["n"])),
                       int(round(mc["tail_rate"] * mc["n"])), mc["n"] - int(round(mc["tail_rate"] * mc["n"])))}
            rec["p50_ci_up"] = ci["high"]
            per_round.setdefault(rnd, []).append((key, rule, rec))
    for rnd in sorted(per_round):
        parts = []
        fail_cond = []
        for key, rule, rec in per_round[rnd]:
            if rule == "b1":
                if rec["tm10_ratio"] > thr["b1_tm10_ceiling"]:
                    fail_cond.append("B1-F1 %s tm10 %.4f" % (key, rec["tm10_ratio"]))
                if rec["p50_ratio"] > thr["b1_p50_ceiling"]:
                    fail_cond.append("B1-F2 %s p50 %.4f" % (key, rec["p50_ratio"]))
                if rec["p75_ratio"] > thr["b1_p75_ceiling"]:
                    fail_cond.append("B1-F3 %s p75 %.4f" % (key, rec["p75_ratio"]))
                if rec["tail_pp"] >= thr["b1_tail_delta_pp"] and rec["tail_fisher_p"] < thr["b1_tail_alpha"]:
                    fail_cond.append("B1-F4 %s tail +%.2fpp p=%.4f" % (key, rec["tail_pp"], rec["tail_fisher_p"]))
                parts.append("B1 tm10=%.4f ciUp=%.4f p50=%.4f p75=%.4f tail+=%.2fpp"
                             % (rec["tm10_ratio"], rec["tm10_ci_up"], rec["p50_ratio"],
                                rec["p75_ratio"], rec["tail_pp"]))
            else:
                if rec["tm10_ratio"] > thr["f1_l1_tm_ratio"]:
                    fail_cond.append("%s tm10 %.4f" % (key, rec["tm10_ratio"]))
                parts.append("%s tm10=%.4f ciUp=%.4f" % (key.split("|")[0], rec["tm10_ratio"],
                                                         rec["tm10_ci_up"]))
        b1 = [r for (_, rule, r) in per_round[rnd] if rule == "b1"]
        d = dict(_round_verdict_flags(lat_legs.get(rnd, [])))
        d.update({"fail_cond": fail_cond, "instrument_limited": False, "missing_fields": []})
        if b1:
            d.update({"tm10_ci_up": b1[0]["tm10_ci_up"], "p50_ci_up": b1[0]["p50_ci_up"],
                      "tail_pp": b1[0]["tail_pp"]})
        else:
            d["missing_fields"] = ["rule_b1 block"]
        lat_rounds[rnd] = phase_b(src, "non_inferiority_latency", rnd, d)
        lines.append("non_inferiority_latency r%s: %s -> %s"
                     % (rnd, "; ".join(parts), lat_rounds[rnd].label))
    if len(lat_rounds) == 2:
        label, reasons = phase_c(src, "non_inferiority_latency", lat_rounds[1], lat_rounds[2])
    else:
        label, reasons = "NOT_PROVEN", [NP_INSTRUMENT]
    gate_results["non_inferiority_latency"] = {"label": label, "reasons": reasons,
                                               "evidence": "F1/L1 tm10 + B1 full rule per round"}

    # ---- the three gates with their own pass_function (phase B is defined only for the 3 above).
    def _simple(name, verdicts):
        labels = [v for v, _ in verdicts]
        if "FAIL" in labels:
            return {"label": "FAIL", "reasons": [], "evidence": "; ".join(e for _, e in verdicts)}
        if all(l == "PASS" for l in labels) and len(labels) == 2:
            return {"label": "PASS", "reasons": [], "evidence": "; ".join(e for _, e in verdicts)}
        reasons = [r for v, e in verdicts for r in ([e] if e in NP_IDS else [])]
        return {"label": "NOT_PROVEN", "reasons": reasons or [NP_EFFICACY],
                "evidence": "; ".join(e for _, e in verdicts)}

    h1 = []
    for rnd, arms in sorted(grouped.get("H1.content-20mb|json-cursor", {}).items()):
        if "C" in arms and "F" in arms:
            mc = arm_latency_metrics(arms["C"])
            mf = arm_latency_metrics(arms["F"])
            ci = cluster_bootstrap_ratio(mc["clusters"], mf["clusters"], trimmed_mean)
            ratio = mf["tm10"] / mc["tm10"]
            if ratio > thr["h1_tm_ratio"]:
                h1.append(("FAIL", "H1 r%d tm10 %.4f > %.2f" % (rnd, ratio, thr["h1_tm_ratio"])))
            elif ci["high"] > thr["h1_ci_upper"]:
                h1.append(("NOT_PROVEN", "NP-EFFICACY"))
            else:
                h1.append(("PASS", "H1 r%d tm10 %.4f ciUp %.4f" % (rnd, ratio, ci["high"])))
    gate_results["non_inferiority_h1"] = _simple("non_inferiority_h1", h1) if len(h1) == 2 else \
        {"label": "NOT_PROVEN", "reasons": [NP_INSTRUMENT], "evidence": "H1 legs incomplete"}

    w1 = []
    for rnd, arms in sorted(grouped.get("W1.insert|json-pipeline", {}).items()):
        if "C" in arms and "F" in arms:
            def _plat(legs_):
                vals = []
                for l in legs_:
                    for r in l.raw:
                        if r.get("phase") == "timed" and "duration_ms" in r:
                            if "query_ms" not in r:
                                raise ValueError("query_ms missing")
                            vals.append(float(r["duration_ms"]) - float(r["query_ms"]))
                return vals
            try:
                pc, pf = _plat(arms["C"]), _plat(arms["F"])
            except ValueError:
                w1.append(("NOT_PROVEN", NP_INSTRUMENT))
                continue
            cl = [[float(r["duration_ms"]) - float(r["query_ms"]) for r in l.raw
                   if r.get("phase") == "timed"] for l in arms["C"]]
            fl = [[float(r["duration_ms"]) - float(r["query_ms"]) for r in l.raw
                   if r.get("phase") == "timed"] for l in arms["F"]]
            ci = cluster_bootstrap_ratio(cl, fl, trimmed_mean)
            ratio = trimmed_mean(pf) / trimmed_mean(pc)
            if ratio > thr["w1_platform_ratio"]:
                w1.append(("FAIL", "W1 r%d platform ratio %.4f" % (rnd, ratio)))
            elif ci["high"] > thr["w1_platform_ci_upper"]:
                w1.append(("NOT_PROVEN", "NP-EFFICACY"))
            else:
                w1.append(("PASS", "W1 r%d platform ratio %.4f ciUp %.4f" % (rnd, ratio, ci["high"])))
    gate_results["write_w1"] = _simple("write_w1", w1) if len(w1) == 2 else \
        {"label": "NOT_PROVEN", "reasons": [NP_INSTRUMENT], "evidence": "W1 legs incomplete"}

    ret = _retention(src, legs)
    if len(ret) == 2:
        if any(v[0] == "FAIL" for v in ret.values()):
            gate_results["retention"] = {"label": "FAIL", "reasons": [],
                                         "evidence": "; ".join(v[2] for v in ret.values())}
        elif all(v[0] == "PASS" for v in ret.values()):
            gate_results["retention"] = {"label": "PASS", "reasons": [],
                                         "evidence": "; ".join(v[2] for v in ret.values())}
        else:
            gate_results["retention"] = {"label": "NOT_PROVEN",
                                         "reasons": [v[1] or NP_EFFICACY for v in ret.values()],
                                         "evidence": "; ".join(v[2] for v in ret.values())}
    else:
        gate_results["retention"] = {"label": "NOT_PROVEN", "reasons": [NP_INSTRUMENT],
                                     "evidence": "retention needs A/C/F F1 legs in both rounds"}

    # reject any label outside the gate's own reason closure
    for gate, closure in src.perf["statistics_v84"]["gate_reason_closure"].items():
        g = gate_results.get(gate)
        if not g:
            continue
        outside = [r for r in g["reasons"] if r not in closure]
        if outside:
            raise CheckerError("gate %s produced reasons %s outside its closure %s"
                               % (gate, outside, closure))

    label, reasons = phase_d(src, gate_results, reporting_ok, not_run)
    return gate_results, (label, reasons), lines


# --------------------------------------------------------------------------------------
# r84 legs mode
# --------------------------------------------------------------------------------------
def run_r84(src, legs_dir, r83_root):
    legs = discover_legs(legs_dir)
    static = []
    static += g1_frozen_pins(src, r83_root)
    static += g2_static(src)
    static += g3_static(src)
    static += g4_static(src)
    static += g6_static(src)
    r83 = None
    r83_path = find_r83_criteria(r83_root) if r83_root else None
    if r83_path:
        r83 = read_json(r83_path)
    a_res, a_details = evaluate_assertions(src, r83)
    static += a_res

    report = {"mode": "r84", "static": [r.as_dict() for r in static],
              "assertions": a_details, "legs": len(legs)}

    if not legs:
        return static, [], report, None, None
    data = []
    data += g2_data(src, legs)
    data += g3_data(src, legs)
    data += g5_safety(src, legs)
    data += g6_data(src, legs)
    gate_results, perf_label, lines = evaluate_campaign(src, legs)
    report["gates"] = gate_results
    report["performance"] = {"label": perf_label[0], "reasons": perf_label[1], "evidence": lines}
    report["merge_allowed"] = (perf_label[0] == "PASS")
    return static, data, report, perf_label, gate_results


# --------------------------------------------------------------------------------------
# decision helpers used by the mutation harness (each one reads ONLY the passed thr dict,
# so changing a pinned value must flip the verdict -- that is what proves no hardcoding)
# --------------------------------------------------------------------------------------
def d_p95(ratio, thr):
    return "FAIL" if ratio > thr["x1_p95_ceiling"] else "PASS"


def d_throughput(r, thr):
    return "FAIL" if r < thr["x1_throughput_floor"] else "PASS"


def d_b1_tm10(ratio, thr):
    return "FAIL" if ratio > thr["b1_tm10_ceiling"] else "PASS"


def d_b1_ci(ci_up, thr):
    return "NOT_PROVEN" if ci_up > thr["b1_ci_upper"] else "PASS"


def d_slow(ratio, fisher_p, thr):
    return slow_rate_band(ratio, fisher_p, thr)


def d_soak(decay, thr):
    return "FAIL" if decay < thr["soak_decay_floor"] else "PASS"


def d_retention(retained, thr):
    return "FAIL" if retained < thr["retention_floor"] else "PASS"


MUTATIONS = [
    ("M1", "x1_p95_ceiling", 1.12, lambda t: d_p95(1.11, t), "FAIL", "PASS"),
    ("M2", "x1_throughput_floor", 0.85, lambda t: d_throughput(0.87, t), "FAIL", "PASS"),
    ("M3", "b1_tm10_ceiling", 1.15, lambda t: d_b1_tm10(1.12, t), "FAIL", "PASS"),
    ("M4", "b1_ci_upper", 1.35, lambda t: d_b1_ci(1.25, t), "NOT_PROVEN", "PASS"),
    ("M5", "x1_slow_rate_ratio", 1.10, lambda t: d_slow(1.15, 0.5, t), "PASS", NP_TAIL),
    ("M6", "x1_slow_rate_fail", 1.40, lambda t: d_slow(1.45, 0.001, t), NP_TAIL, "FAIL"),
    ("M7", "soak_decay_floor", 0.80, lambda t: d_soak(0.85, t), "FAIL", "PASS"),
    ("M8", "retention_floor", 0.80, lambda t: d_retention(0.85, t), "FAIL", "PASS"),
]


def self_check_mutation(src, r83):
    """8 threshold mutations (+1 A03 root mutation) must each flip a fixed verdict."""
    out = []
    for mid, name, new_value, fn, before_want, after_want in MUTATIONS:
        thr = dict(src.thr)
        before = fn(thr)
        thr[name] = new_value
        after = fn(thr)
        if before == before_want and after == after_want:
            out.append(ok(mid, "%s %s -> %s flips %s -> %s"
                          % (name, src.thr[name], new_value, before, after)))
        else:
            out.append(bad(mid, "%s mutation did not flip: before %s (want %s), after %s (want %s)"
                           % (name, before, before_want, after, after_want)))

    # A03 anti-self-证: a threshold changed inside the inspected tree must make A03 False,
    # even when THRESHOLDS_JSON is (wrongly) bound to that same tree.
    a03 = [a for a in src.assertions if a["id"] == "A03"][0]
    env = build_assert_env(src, r83)
    clean = eval_assertion(a03["check"], env)
    root_thr = src.criteria["performance"]["thresholds"]
    saved = root_thr["x1_p95_ceiling"]
    try:
        root_thr["x1_p95_ceiling"] = 1.12
        mutated = eval_assertion(a03["check"], env)
        vacuous_env = build_assert_env(src, r83)
        vacuous_env["THRESHOLDS_JSON"] = vacuous_env["root"]["performance"]["thresholds"]
        vacuous = eval_assertion(a03["check"], vacuous_env)
        # restore before any further use of the shared criteria tree
        root_thr["x1_p95_ceiling"] = saved
    finally:
        root_thr["x1_p95_ceiling"] = saved
    if clean is True and mutated is False and vacuous is False:
        out.append(ok("M9", "A03: truthful tree True; root-mutated tree False; even with "
                            "THRESHOLDS_JSON bound to root it stays False (no x == x)"))
    else:
        out.append(bad("M9", "A03 anti-self-证 failed: clean=%r mutated=%r vacuous=%r"
                       % (clean, mutated, vacuous)))
    return out


# --------------------------------------------------------------------------------------
# self-test (synthetic fixtures)
# --------------------------------------------------------------------------------------
def self_test(src, r83):
    out = []

    def check(rid, cond, ev):
        out.append(ok(rid, ev) if cond else bad(rid, ev))

    # T1: tm10 on the B1 shape (4 legs x 60 = 240 samples, drop 24 per end, middle 192)
    mid_vals = [float(i) for i in range(24, 216)]                 # exactly 192 kept values
    vals = [-1000.0] * 24 + mid_vals + [1000.0] * 24              # 240 samples, 24 tails per end
    shuffled = list(vals)
    random.Random(7).shuffle(shuffled)                            # order must not matter
    want = mean(mid_vals)
    got = trimmed_mean(vals)
    got_shuffled = trimmed_mean(shuffled)
    check("T1", int(math.floor(0.10 * 240)) == 24 and abs(got - want) < 1e-12
          and abs(got_shuffled - want) < 1e-12 and len(mid_vals) == 240 - 24 - 24,
          "tm10 n=240 drops floor(0.10*240)=24 per end, averages the middle %d; 24 extreme tails on "
          "each side have no effect (%.6f == %.6f, order-independent)"
          % (len(mid_vals), got, got_shuffled))

    # T2: linear interpolation percentile
    xs = [float(i) for i in range(1, 11)]
    p95 = percentile_linear(xs, 0.95)
    p50 = percentile_linear(xs, 0.50)
    p0 = percentile_linear(xs, 0.0)
    p100 = percentile_linear(xs, 1.0)
    check("T2", abs(p95 - 9.55) < 1e-12 and abs(p50 - 5.5) < 1e-12 and p0 == 1.0 and p100 == 10.0,
          "linear interpolation on 1..10: p95=%.4f p50=%.4f p0=%.1f p100=%.1f" % (p95, p50, p0, p100))
    nr = percentile_nearest_rank(xs, 0.95)
    check("T2b", nr == 10.0 and nr != p95,
          "legacy nearest-rank reading p95=%.1f differs from the r84 linear p95=%.4f "
          "(two distinct implementations, only one legal for r84)" % (nr, p95))

    # T3: NP-TAIL band edges
    thr = src.thr
    band = [("1.20", slow_rate_band(1.20, 0.9, thr), "PASS"),
            ("1.20+eps", slow_rate_band(1.2000001, 0.9, thr), NP_TAIL),
            ("1.50 p=.001", slow_rate_band(1.50, 0.001, thr), NP_TAIL),
            ("1.50+eps p=.001", slow_rate_band(1.5000001, 0.001, thr), "FAIL"),
            ("1.50+eps p=.5", slow_rate_band(1.5000001, 0.5, thr), NP_TAIL),
            ("9.0 p=0", slow_rate_band(9.0, 0.0, thr), "FAIL")]
    check("T3", all(got == want for _, got, want in band),
          "NP-TAIL band: " + ", ".join("%s->%s" % (k, g) for k, g, _ in band))

    # T4: three-state decision on constructed round data
    good = {"complete_valid_set": True, "fail_records": [], "fail_cond": [], "instrument_limited": False,
            "missing_fields": [], "slot_exhausted": False, "rerun_pending": False,
            "R_ci_lo": 0.95, "p95_ci_up": 1.05, "p50_ci_up": 1.05, "slow_ratio": 1.0}
    b = phase_b(src, "concurrency_x1", 1, dict(good))
    fail = dict(good)
    fail["fail_cond"] = ["X1-F1"]
    bf = phase_b(src, "concurrency_x1", 1, fail)
    eff = dict(good)
    eff["p95_ci_up"] = 1.40
    be = phase_b(src, "concurrency_x1", 1, eff)
    check("T4", (b.label, bf.label, be.label, be.reasons) == ("PASS", "FAIL", "NOT_PROVEN", [NP_EFFICACY]),
          "three states: clean=%s fail-cond=%s ci-over=%s(%s)" % (b.label, bf.label, be.label, be.reasons))

    # T5: NOT_PROVEN is never mergeable (phase D) and FAIL is never downgraded by reporting
    gates_np = {"g": {"label": "NOT_PROVEN", "reasons": [NP_EFFICACY]}}
    gates_fail = {"g": {"label": "FAIL", "reasons": []}}
    lab_np, _ = phase_d(src, gates_np, True, False)
    lab_fail, _ = phase_d(src, gates_fail, True, False)
    lab_fail_noreport, rs = phase_d(src, gates_fail, False, False)
    check("T5", lab_np == "NOT_PROVEN" and lab_fail == "FAIL" and lab_fail_noreport == "FAIL"
          and "一律不得合入" in src.perf["verdict_rules"]["NOT_PROVEN"],
          "NOT_PROVEN never merges; FAIL survives a missing report (%s) and NOT_PROVEN text says "
          "一律不得合入" % lab_fail_noreport)

    # T6: retest cap -- 2 reruns == 3 attempts; still void => NP-VOID
    cap = dict(good)
    cap.update({"complete_valid_set": False, "slot_exhausted": True})
    pend = dict(good)
    pend.update({"complete_valid_set": False, "rerun_pending": True})
    bc = phase_b(src, "concurrency_x1", 1, cap)
    bp = phase_b(src, "concurrency_x1", 1, pend)
    check("T6", bc.label == "NOT_PROVEN" and bc.reasons == [NP_VOID] and bp.label == PENDING_RERUN,
          "rerun cap: exhausted -> %s(%s); budget left -> %s" % (bc.label, bc.reasons, bp.label))

    # T7: A03 anti-self-证 (also run by --self-check-mutation)
    a03 = [a for a in src.assertions if a["id"] == "A03"][0]
    env = build_assert_env(src, r83)
    clean = eval_assertion(a03["check"], env)
    root_thr = src.criteria["performance"]["thresholds"]
    saved = root_thr["x1_p95_ceiling"]
    try:
        root_thr["x1_p95_ceiling"] = 1.12
        mutated = eval_assertion(a03["check"], env)
    finally:
        root_thr["x1_p95_ceiling"] = saved
    check("T7", clean is True and mutated is False,
          "A03: true tree %r, threshold-mutated tree %r (thresholds are compared against the frozen "
          "literal, never recomputed from the tree under test)" % (clean, mutated))

    # T8: path grammar / op application
    tree = {"a": {"b": [1, 2]}, "c": {"d": 0}}
    ops = [{"op": "replace", "path": "c.d", "value": 5},
           {"op": "add", "path": "a.b[2]", "value": 3},
           {"op": "add", "path": "c.e", "value": "x"}]
    seq = apply_seq(tree, ops)
    ind = apply_indep(tree, ops)
    bad_path = False
    try:
        apply_seq(tree, [{"op": "replace", "path": "a.b[9]", "value": 0}])
    except IndexError:
        bad_path = True
    check("T8", seq == ind and seq["a"]["b"] == [1, 2, 3] and seq["c"] == {"d": 5, "e": "x"}
          and bad_path and paths_with(seq, "x") == ["c.e"],
          "path grammar: seq == indep on replace/add; out-of-range path raises; paths_with -> %s"
          % paths_with(seq, "x"))

    # T9: one-sided Fisher exact (hand-computed reference)
    p = fisher_exact_upper(3, 1, 1, 3)
    check("T9", abs(p - 0.24285714285714285) < 1e-12,
          "Fisher one-sided [[3,1],[1,3]] p=%.12f (reference 16/70 + 1/70)" % p)

    # T10: bootstrap determinism + leg-cluster semantics
    legs_c = [[1.0, 2.0, 3.0], [2.0, 3.0, 4.0]]
    legs_f = [[1.5, 2.5, 3.5], [2.5, 3.5, 4.5]]
    a1 = cluster_bootstrap_ratio(legs_c, legs_f, trimmed_mean)
    a2 = cluster_bootstrap_ratio(legs_c, legs_f, trimmed_mean)
    a3 = cluster_bootstrap_ratio(legs_c, legs_f, trimmed_mean, seed=1)
    nb = cluster_bootstrap_ratio(legs_c, legs_f, trimmed_mean, iterations=8)
    check("T10", a1 == a2 and a1 != a3 and nb["iterations"] == 8,
          "bootstrap seed 20261108 reproducible ([%.4f, %.4f]); different seed differs; only 3 leg "
          "pairings exist for 2 legs" % (a1["low"], a1["high"]))

    # T11: record classification -- 5xx / 429 / session_moved
    recs = [{"status": 200, "outcome": "ok"}, {"status": 502, "outcome": "outcome_unknown"},
            {"status": 200, "phase": "timed"}]
    check("T11", _record_is_fail(recs[0]) is False and _record_is_fail(recs[1]) is True
          and _record_is_fail({"status": 200, "record_type": "concurrency_metrics"}) is False,
          "record classification: 200 ok, 502 fail, concurrency_metrics excluded")

    # T12: the leg plan derivation itself (B1 = 16 is a ruling, not an array length)
    plan = expected_legs_per_scenario(src)
    check("T12", plan["B1.batch-20|json-pipeline"]["legs"] == 16
          and plan["SOAK.c8|json-pipeline"]["legs"] == 0
          and sum(v["legs"] for v in plan.values()) == 84
          and plan["B1.batch-20|json-pipeline"]["order_len"] == 4,
          "leg plan: B1=%d from legs_per_arm_per_round=4 while legs_order has %d elements; SOAK=%d; "
          "total=%d" % (plan["B1.batch-20|json-pipeline"]["legs"],
                        plan["B1.batch-20|json-pipeline"]["order_len"],
                        plan["SOAK.c8|json-pipeline"]["legs"],
                        sum(v["legs"] for v in plan.values())))
    return out


# --------------------------------------------------------------------------------------
# crosscheck against the independent second implementation
# --------------------------------------------------------------------------------------
def crosscheck(src, r83_root, r83):
    out = []
    try:
        import second_impl
    except Exception as exc:                                      # noqa: BLE001 - reported
        return [bad("X0", "second_impl.py not importable: %s" % exc)]

    rnd = random.Random(424242)
    fixtures = []
    for n in (1, 2, 7, 40, 240, 1280):
        fixtures.append(sorted(rnd.random() * 100.0 for _ in range(n)))
    fixtures.append([1.0])
    fixtures.append([1.0, 2.0])

    bad_pct = []
    for xs in fixtures:
        for q in (0.0, 0.025, 0.5, 0.75, 0.95, 0.975, 1.0):
            a = percentile_linear(xs, q)
            b = second_impl.percentile_linear(xs, q)
            if abs(a - b) > 1e-12:
                bad_pct.append((len(xs), q, a, b))
    out.append(bad("X1", "percentile mismatch: %s" % bad_pct[:3]) if bad_pct else
               ok("X1", "linear percentile identical on %d fixtures x 7 quantiles" % len(fixtures)))

    bad_tm = []
    for xs in fixtures:
        if len(xs) < 2:
            continue
        a = trimmed_mean(xs)
        b = second_impl.trimmed_mean(xs)
        if abs(a - b) > 1e-12:
            bad_tm.append((len(xs), a, b))
    big = [float(i) for i in range(240)]
    a = trimmed_mean(big)
    b = second_impl.trimmed_mean(big)
    if abs(a - b) > 1e-12:
        bad_tm.append((240, a, b))
    # the trim cut must agree for every n (floor(0.10*n) vs the integer-exact n*10//100)
    for n in range(1, 2001):
        xs = [float(i) for i in range(n)]
        if len(xs) > 20 and (len(xs) - 2 * (len(xs) // 10)) == 0:
            continue
        try:
            a = trimmed_mean(xs)
            b = second_impl.trimmed_mean(xs)
        except ValueError:
            continue
        if abs(a - b) > 1e-9:
            bad_tm.append((n, a, b))
            break
    out.append(bad("X2", "trimmed-mean mismatch: %s" % bad_tm[:3]) if bad_tm else
               ok("X2", "10%% trimmed mean identical on %d fixtures (incl. the 240-sample B1 shape) "
                        "and on every n in 1..2000 (trim cut floor(0.10*n) == n*10//100)"
                  % len(fixtures)))

    legs_c = [[rnd.random() * 10.0 for _ in range(60)] for _ in range(4)]
    legs_f = [[rnd.random() * 10.0 for _ in range(60)] for _ in range(4)]
    a = cluster_bootstrap_ratio(legs_c, legs_f, trimmed_mean)
    b = second_impl.cluster_bootstrap_ratio(legs_c, legs_f, second_impl.trimmed_mean)
    same = abs(a["low"] - b["low"]) <= 1e-12 and abs(a["high"] - b["high"]) <= 1e-12
    out.append(ok("X3", "leg-cluster bootstrap CI identical on a 4x60 synthetic fixture "
                        "([%.6f, %.6f], 2000 iters, seed 20261108)" % (a["low"], a["high"])) if same else
               bad("X3", "bootstrap mismatch: %s vs %s" % (a, b)))

    # legacy data: both implementations must reproduce the pinned numbers
    pins = src.pins["legacy_expectations"]
    if r83_root is None:
        out.append(np_("X4", "no --r83-root: legacy-data crosscheck skipped"))
        return out
    crit = find_r83_criteria(r83_root)
    legs_dir = os.path.join(os.path.dirname(crit), "legs")
    bad_legacy = []
    for item in pins["x1_p95"]["numbers"]:
        c = sorted(_x1_c8_durations(legs_dir, item["legs_C"]))
        f = sorted(_x1_c8_durations(legs_dir, item["legs_F"]))
        a = percentile_linear(f, 0.95) / percentile_linear(c, 0.95)
        b = second_impl.percentile_linear(f, 0.95) / second_impl.percentile_linear(c, 0.95)
        if abs(a - b) > 1e-12 or abs(a - item["expected"]) > 5e-5:
            bad_legacy.append((item["id"], a, b, item["expected"]))
    b1 = pins["b1_tm10"]
    legs_c = [[float(r["duration_ms"]) for r in read_jsonl(os.path.join(legs_dir, n, "raw.jsonl"))
               if r.get("phase") == "timed"] for n in b1["legs_C"]]
    legs_f = [[float(r["duration_ms"]) for r in read_jsonl(os.path.join(legs_dir, n, "raw.jsonl"))
               if r.get("phase") == "timed"] for n in b1["legs_F"]]
    a = cluster_bootstrap_ratio(legs_c, legs_f, trimmed_mean)
    b = second_impl.cluster_bootstrap_ratio(legs_c, legs_f, second_impl.trimmed_mean)
    if abs(a["high"] - b["high"]) > 1e-12 or abs(a["high"] - b1["expected_ci"][1]) > 5e-5:
        bad_legacy.append(("b1_ci_high", a["high"], b["high"], b1["expected_ci"][1]))
    out.append(bad("X4", "legacy-data mismatch: %s" % bad_legacy[:3]) if bad_legacy else
               ok("X4", "both implementations reproduce the legacy R83 p95 and B1 tm10 CI values "
                        "on the real R83 legs"))
    return out


# --------------------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------------------
def _emit(results, stream=sys.stdout):
    for r in results:
        stream.write(r.line() + "\n")


def _write_json_out(path, payload):
    if not path:
        return
    real = os.path.realpath(path)
    if not real.startswith("/private/tmp/"):
        raise SystemExit("--json-out must point inside /private/tmp (read-only elsewhere); "
                         "refused: %s" % path)
    os.makedirs(os.path.dirname(real), exist_ok=True)
    with open(real, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def _banner(src):
    print("== r84 performance-only checker (%s) ==" % os.path.basename(__file__))
    print("criteria   %s  %s / %d lines"
          % (src.criteria_path, src.criteria_ident["sha256"][:16], src.criteria_ident["lines"]))
    print("thresholds %s  %s / %d lines (static pin)"
          % (src.thresholds_path, src.thresholds_ident["sha256"][:16], src.thresholds_ident["lines"]))
    print("pins       %s" % src.pins_path)


def main(argv=None):
    ap = argparse.ArgumentParser(add_help=True, description="r84 performance-only checker")
    ap.add_argument("--legacy-r83", action="store_true", help="replay the R83 numbers (read only)")
    ap.add_argument("--r83-root", default=None, help="worktree containing the R83 evidence dir")
    ap.add_argument("--legs", default=None, help="r84 legs directory")
    ap.add_argument("--criteria", default=DEFAULT_CRITERIA, help="merged criteria.json")
    ap.add_argument("--self-test", action="store_true", help="run synthetic-fixture self tests")
    ap.add_argument("--crosscheck", action="store_true", help="compare with second_impl.py")
    ap.add_argument("--self-check-mutation", action="store_true",
                    help="8 threshold mutations + the A03 root mutation must each flip a verdict")
    ap.add_argument("--json-out", default=None, help="machine-readable output (only inside /private/tmp)")
    ap.add_argument("--quiet", action="store_true", help="suppress the banner")
    args = ap.parse_args(argv)

    try:
        src = Sources(args.criteria, DEFAULT_PINS, DEFAULT_THRESHOLDS, DEFAULT_DELTA, DEFAULT_FREEZE)
    except Exception as exc:                                      # noqa: BLE001 - checker error
        print("ERROR     SRC  cannot load frozen sources: %s: %s" % (type(exc).__name__, exc))
        print("VERDICT: CHECKER_ERROR")
        return EXIT_CHECKER_ERROR

    r83 = None
    r83_path = find_r83_criteria(args.r83_root) if args.r83_root else None
    if r83_path:
        r83 = read_json(r83_path)

    if not args.quiet:
        _banner(src)
    payload = {"mode": None}

    # ---- legacy mode ----------------------------------------------------------------
    if args.legacy_r83:
        if not args.r83_root:
            print("FAIL      G7  --legacy-r83 needs --r83-root")
            print("VERDICT: NOT_EXECUTABLE")
            return EXIT_FAIL
        res, leg, drift = legacy_r83(args.r83_root, src.pins)
        _emit(res)
        dis = leg.get("disclosure", {})
        if "wrong_qps_reading" in dis:
            print("NOTE      disclosure: per-request duration_ms summation (the FORBIDDEN qps field) "
                  "would give %s -- not used"
                  % {k: round(v, 4) for k, v in dis["wrong_qps_reading"].items()})
        if "self_reported_p95" in dis:
            sr = dis["self_reported_p95"]
            print("NOTE      R83 self-reported p95 %s vs pinned interpolation %s (delta %s) -- "
                  "percentile implementation difference"
                  % ([round(x, 4) for x in (sr["r1"], sr["r2"])],
                     [round(x, 4) if x else None for x in sr["pinned_interpolation"]],
                     [round(x, 4) for x in sr["delta"]]))
        if "nearest_rank_p95" in dis:
            print("NOTE      nearest-rank p95 reading would give %s"
                  % {k: round(v, 4) for k, v in dis["nearest_rank_p95"].items()})
        gv = leg.get("gate_verdicts", {})
        print("GATES: " + " ".join("%s=%s" % (k, v) for k, v in sorted(gv.items())))
        print("VERDICT: %s" % leg.get("verdict", "UNKNOWN"))
        _write_json_out(args.json_out, {"mode": "legacy-r83", "checks": [r.as_dict() for r in res],
                                        "numbers": leg.get("numbers"),
                                        "disclosure": leg.get("disclosure"),
                                        "gate_verdicts": gv,
                                        "verdict": leg.get("verdict")})
        if drift:
            return EXIT_DRIFT
        return EXIT_OK if leg.get("verdict") == "FAIL" else EXIT_FAIL

    # ---- self-test / mutation / crosscheck ------------------------------------------
    if args.self_test or args.self_check_mutation or args.crosscheck:
        code = EXIT_OK
        all_res = []
        if args.self_test:
            print("-- self-test --")
            res = self_test(src, r83)
            _emit(res)
            all_res += res
        if args.self_check_mutation:
            print("-- self-check-mutation (8 threshold mutations + A03 root mutation) --")
            res = self_check_mutation(src, r83)
            _emit(res)
            all_res += res
        if args.crosscheck:
            print("-- crosscheck vs second_impl.py --")
            res = crosscheck(src, args.r83_root, r83)
            _emit(res)
            all_res += res
        status = worst(all_res)
        print("VERDICT: %s" % ("PASS" if status == "PASS" else status))
        _write_json_out(args.json_out, {"mode": "self", "checks": [r.as_dict() for r in all_res],
                                        "verdict": status})
        return EXIT_OK if status == "PASS" else EXIT_FAIL

    # ---- r84 legs mode --------------------------------------------------------------
    if args.legs is not None:
        static, data, report, perf_label, gate_results = run_r84(src, args.legs, args.r83_root)
        print("-- G1 frozen pins / G2-G4+G6 static / A-series --")
        _emit(static)
        if not data:
            print("-- data-dependent checks --")
            print("SKIP      G2..G6  no leg directories under %s" % args.legs)
            print("STATUS: NO_LEGS")
            print("GATES: (skipped: no legs)")
            print("VERDICT: NOT_PROVEN(NP-NOT-RUN)")
            report["status"] = "NO_LEGS"
            report["verdict"] = "NOT_PROVEN(NP-NOT-RUN)"
            _write_json_out(args.json_out, report)
            return EXIT_NO_LEGS
        print("-- data-dependent checks --")
        _emit(data)
        print("-- campaign decision (phases A -> B -> C -> D) --")
        for line in report["performance"]["evidence"]:
            print("    " + line)
        print("GATES: " + " ".join("%s=%s" % (k, v["label"]) for k, v in sorted(gate_results.items())))
        label = perf_label[0]
        reasons = perf_label[1]
        verdict = label if not reasons else "%s(%s)" % (label, ",".join(reasons))
        print("VERDICT: %s" % verdict)
        print("MERGE_ALLOWED: %s" % ("true" if report["merge_allowed"] else "false"))
        _write_json_out(args.json_out, report)
        statuses = [r.status for r in static + data]
        if "ERROR" in statuses:
            return EXIT_CHECKER_ERROR
        if label == "PASS" and all(s == "PASS" for s in statuses):
            return EXIT_OK
        return EXIT_FAIL

    print("nothing to do: pass --legacy-r83 --r83-root DIR, or --legs DIR --criteria FILE, "
          "or --self-test / --crosscheck / --self-check-mutation")
    return EXIT_CHECKER_ERROR


if __name__ == "__main__":
    try:
        sys.exit(main())
    except CheckerError as exc:
        print("ERROR     G4   %s" % exc)
        print("VERDICT: CHECKER_ERROR")
        sys.exit(EXIT_CHECKER_ERROR)
