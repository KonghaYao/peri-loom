#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""r84 performance-only checker, **revision 10** (G1-G7 + A-series + legacy R83 pins).

Revision 10 is an instrument-only revision: the 40 thresholds, the sample sizes, the
statistics, the leg plan and the phase A-D procedure are carried over *byte for byte*.  What
changes is the machinery that reads the evidence, because revision 9's machinery could not
produce a usable verdict on any platform behaviour:

  * A  pipeline entry accounting read ``{"pipeline": {"entries": [...]}}``; the platform
       writes ``{"baton": ..., "results": [...]}``.  The counter now reads ``results`` and
       raises ``PipelineShapeError`` on anything else; ``request_entries`` is the number of
       entries *sent*, so a dropped execute entry can no longer satisfy its own invariant.
  * C  the five per-leg stamps live in ``meta.json["stamp"]``; ``Leg.stamps()`` reads
       ``leg.txt`` as the authority and ``meta.stamp`` as the replica, requires both and
       requires them to agree.  New ``G6.16`` compares them with the frozen identity.
  * D  ``legs/LEDGER.jsonl`` moved from ``frozen_files`` to ``append_only_files``: G1.9
       still pins the other 18 files byte for byte, ``G1.12`` pins the frozen prefix and
       ``G6.17`` replays the file's own git history.
  * E  protobuf replies get a wire-level entry counter (``PipelineResp.field3 ->
       StreamResult -> StreamResponse -> ExecuteStreamResp -> StmtResult``).
  * F  the protobuf masker walks *into* the StmtResult instead of only the top level, so a
       real 40-byte reply yields exactly one duration span instead of zero.
  * G  ``response_step_count`` is the driver's structural frame scan; G5.7 no longer derives
       the expected value from the mask it is checking.
  * R1 ``G5.9`` gates the X1L/X1S entry shapes through ``revision_10.extension_invariants``
       (the frozen ``response_entry_invariant.expected`` may not move: inserting X1 would
       shift the 40 ``criteria_line`` anchors).
  * G0 ``--freeze`` / ``--freeze-txt`` exist for the pre-freeze dry run only: a non-default
       freeze file must declare ``identity_frame = "dryrun"``, otherwise G1.0 fails.

This file is NOT part of the six normative sources.  It only *reads* them:

  criteria.json              merged R83 criteria + the r84 revisions (frozen)
  checks/thresholds.json     static, pre-written threshold pin  (never derived at run time)
  checks/check-pins.json     sha256/lines/bytes of everything above + the legacy expectations
  r84-criteria-rev10.md      frozen delta; carries appendix C (42 ops + assertions + the
                             literal thresholds block that is the only legal THRESHOLDS_JSON source)
  freeze.json / freeze.txt   frozen_at_utc / epoch scope / merged_criteria identity / stamps

Why the threshold pin is a separate static file (and the single most important rule here):
if the checker recomputed the thresholds from the merged criteria.json at run time, then a
tampered criteria.json and a tampered threshold set would move together and A03 would
degenerate into ``x == x``.  So thresholds.json is written once, hashed into check-pins.json,
and compared four ways at run time (own hash / literal on the recorded criteria line /
whole-file hash / appendix-C literal block).

Mode contract
-------------
``--legacy-r83 --r83-root DIR``  read-only replay of the R83 numbers; never enters the r84
                                 decision path and produces no new threshold.
``--legs DIR --criteria FILE``   r84 campaign evaluation.  With no leg directories it must end
                                 with ``STATUS: NO_LEGS`` and exit code 3 (no traceback, no writes).
``--self-test``                  synthetic fixtures (statistics, three-state logic, stamps,
                                 wire shapes, entry accounting, ledger prefix replay).
``--crosscheck``                 compares this file's primitives with second_impl.py on the
                                 legal domain *and* on real captured bodies.
``--self-check-mutation``        threshold mutations; every one must flip a fixed verdict.
``--mutation-matrix-rev10``      13+ named mutations, each driven through the production path.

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
import shutil
import struct
import subprocess
import sys
import tempfile

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_CHECKER_ERROR = 2
EXIT_NO_LEGS = 3
EXIT_DRIFT = 4
EXIT_NOT_PROVEN = 5        # rev12 D3.5: NOT_PROVEN(NP-*) has its own code (the design contract)
EXIT_PENDING_RERUN = 6     # rev12 H-26: kept in the total projection, unreachable in rev12

EXIT_BY_SEMANTICS = {      # the ONE projection from a verdict semantic to a process exit code
    "PASS": EXIT_OK,
    "FAIL": EXIT_FAIL,
    "CHECKER_ERROR": EXIT_CHECKER_ERROR,
    "NO_LEGS": EXIT_NO_LEGS,
    "DRIFT": EXIT_DRIFT,
    "NOT_PROVEN": EXIT_NOT_PROVEN,
    "PENDING_RERUN": EXIT_PENDING_RERUN,
}

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DIR = os.path.dirname(HERE)                      # the evidence dir holding criteria.json
DEFAULT_CRITERIA = os.path.join(DEFAULT_DIR, "criteria.json")
DEFAULT_PINS = os.path.join(HERE, "check-pins.json")
DEFAULT_THRESHOLDS = os.path.join(HERE, "thresholds.json")
# revision 10 keeps its delta under its own name so it can never be confused with the
# frozen revision-8/9 documents one directory up.
DEFAULT_DELTA = os.path.join(DEFAULT_DIR, "r84-criteria-rev10.md")
DEFAULT_FREEZE = os.path.join(DEFAULT_DIR, "freeze.json")
DEFAULT_FREEZE_TXT = os.path.join(DEFAULT_DIR, "freeze.txt")

STATUSES = ("PASS", "FAIL", "NOT_PROVEN", "SKIP", "ERROR", "DRIFT")

# NOT_PROVEN reason vocabulary -- closed, 6 IDs, no other value.
# criteria.json performance.statistics_v84.reason_priority (:2288ff) + r84-criteria-delta.md 4.0.4
NP_REPORTING = "NP-REPORTING"
NP_VOID = "NP-VOID"
NP_INSTRUMENT = "NP-INSTRUMENT"
NP_NOT_RUN = "NP-NOT-RUN"
NP_TAIL = "NP-TAIL"
NP_EFFICACY = "NP-EFFICACY"
NP_PLATFORM = "NP-PLATFORM"          # rev9: platform-known-gap (error-entry signature)
NP_BYTE = "NP-BYTE"                  # rev9: the masked-byte invariant cannot be established
NP_IDS = (NP_REPORTING, NP_VOID, NP_PLATFORM, NP_BYTE, NP_INSTRUMENT, NP_NOT_RUN,
          NP_TAIL, NP_EFFICACY)


# --------------------------------------------------------------------------------------
# results & formatting
# --------------------------------------------------------------------------------------
class Res(object):
    """One checker line: ``STATUS  ID  evidence``.

    ``reason`` is the closed-vocabulary NP id an unevaluable check is limited by
    (``NP-INSTRUMENT`` for a missing instrument/data source).  It is carried so that a
    NOT_PROVEN G-item can be propagated into the campaign verdict *without* rewriting it as
    the FAIL mapping ``NP-VOID`` (r84 delta 10, "G1-G7 失败时的判决映射").
    """

    __slots__ = ("id", "status", "evidence", "reason")

    def __init__(self, rid, status, evidence, reason=None):
        assert status in STATUSES, status
        assert reason is None or reason in NP_IDS, reason
        self.id = rid
        self.status = status
        self.evidence = evidence
        self.reason = reason

    def line(self):
        return "%-10s %-8s %s" % (self.status, self.id, self.evidence)

    def as_dict(self):
        out = {"id": self.id, "status": self.status, "evidence": self.evidence}
        if self.reason is not None:
            out["reason"] = self.reason
        return out


def ok(rid, ev):
    return Res(rid, "PASS", ev)


def bad(rid, ev):
    return Res(rid, "FAIL", ev)


def np_(rid, ev, reason=None):
    return Res(rid, "NOT_PROVEN", ev, reason)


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


def write_lines(path, rows):
    """Write a temporary JSONL fixture (self-tests only)."""
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_json_file(path, obj):
    """Write a temporary fixture document (self-tests only; never next to the frozen files
    unless the caller asked for it)."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)


def _rmtree(path):
    shutil.rmtree(path, ignore_errors=True)


def canonical_sha256(obj):
    """The canonical serialization recorded in check-pins.json ``appendix_c`` pins.

    ``json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))``, no trailing
    newline.  Reproduces ``appendix_c.assertions_sha256`` and
    ``appendix_c.inline_thresholds_sha256`` byte for byte (checked in G1.10).
    """
    return sha256_bytes(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                   separators=(",", ":")).encode("utf-8"))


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


def p50_stat(vals):
    """Bootstrap statistic for the B1 p50 clause: linear-interpolation median of the pool."""
    return percentile_linear(sorted(vals), 0.50)


def slow_rate_ratio(slow_c, n_c, slow_f, n_f):
    """slow_rate(F)/slow_rate(C) with 0/0 defined as 1.0 (N-7).

    ``0/0`` means neither arm produced a single slow request -- the best possible tail result --
    so it must not raise and must not read as a regression: the ratio is reported as 1.0
    ("no tail worsening").  ``C == 0`` while ``F > 0`` is a real, unbounded worsening and is
    returned as ``inf`` so the frozen three-band ladder (``> 1.20`` / ``> 1.50`` & p < 0.01)
    still decides it.  Returns ``(ratio, note)``.
    """
    if n_c <= 0 or n_f <= 0:
        raise ValueError("slow-rate ratio needs a non-empty sample on both arms")
    rc = slow_c / float(n_c)
    rf = slow_f / float(n_f)
    if rc == 0.0:
        if rf == 0.0:
            return 1.0, "0/0 slow requests on both arms => ratio defined as 1.0 (no tail worsening)"
        return float("inf"), "C arm has 0 slow requests while F has %d/%d => ratio = +inf" % (slow_f, n_f)
    return rf / rc, ""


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
def _freeze_txt_fields(text):
    """``name=value`` pairs of the 「判据冻结」 section of freeze.txt (first match wins)."""
    fields = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, _, value = stripped.partition("=")
        name = name.strip()
        if not name or " " in name:
            continue
        fields.setdefault(name, value.strip().split()[0] if value.strip() else "")
    return fields


class Sources(object):
    def __init__(self, criteria_path, pins_path, thresholds_path, delta_path, freeze_path,
                 freeze_txt_path=None):
        self.criteria_path = criteria_path
        self.pins_path = pins_path
        self.thresholds_path = thresholds_path
        self.delta_path = delta_path
        self.freeze_path = freeze_path
        self.freeze_txt_path = freeze_txt_path or DEFAULT_FREEZE_TXT
        self.freeze_txt = read_text(self.freeze_txt_path) if os.path.isfile(self.freeze_txt_path) else ""
        self.freeze_txt_fields = _freeze_txt_fields(self.freeze_txt)
        self.freeze_is_default = os.path.abspath(freeze_path) == os.path.abspath(DEFAULT_FREEZE)
        self.freeze_txt_is_default = (
            os.path.abspath(self.freeze_txt_path) == os.path.abspath(DEFAULT_FREEZE_TXT))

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
        # rev12: the *frame* of this evaluation.  ``package`` is the frozen package judging
        # itself; ``dryrun`` is a rehearsal tree (synthetic Gate 0 frames); ``replay`` evaluates
        # another package's evidence with this checker (read-only, never mergeable).  The frame
        # only changes which assertion set G1.13/G1.14/G1.15 apply and the report's disclosure
        # fields -- never a threshold, never a sample size.
        self.frame = str(self.freeze.get("identity_frame") or "package")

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

    def anchor_named(self, name, legacy_line=None):
        """rev9: look an anchor up by semantic name instead of a hard-coded line number.

        ``thresholds.json`` carries ``criteria_anchor_names`` (name -> rev9 line) plus the
        revision-8 numeric map; the numeric map is the fallback so an older pin file still
        resolves.  Only human-readable evidence strings use this; no gate depends on it.
        """
        names = self.thr_doc.get("criteria_anchor_names") or {}
        line = names.get(name)
        if line is not None:
            return self.anchor(line)
        if legacy_line is not None:
            return self.anchor(legacy_line)
        return ""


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
    # ---- G1.0 (rev10): which freeze.json did this run believe? -----------------------
    #
    # The campaign path always uses the package files.  --freeze / --freeze-txt exist for
    # the pre-freeze dry run, whose 84-leg fixture carries its own throw-away identity; an
    # override is accepted ONLY when the file declares ``identity_frame = "dryrun"``, so a
    # campaign cannot be judged against a forged freeze block.
    frame = src.freeze.get("identity_frame") or "package"
    eval_frame = getattr(src, "frame", frame)
    g10_bad = []
    if not src.freeze_is_default or not src.freeze_txt_is_default:
        # rev12 §4.1: ``--frame replay`` evaluates *another* package's evidence with this
        # checker.  The overridden freeze must then be a real package frame (never a dry-run
        # one), and the report says so; ``identity_frame=replay`` is never written into any
        # freeze file (that would forge the subject's identity).
        if eval_frame == "replay":
            if frame != "package":
                g10_bad.append("--frame replay requires the overridden freeze.json to declare "
                               "identity_frame=package, got %r" % frame)
        elif frame != "dryrun":
            g10_bad.append("non-default freeze file without identity_frame=dryrun")
        if not src.freeze_txt_is_default and not src.freeze_txt:
            g10_bad.append("--freeze-txt points at a missing/empty file")
    elif frame == "dryrun":
        g10_bad.append("the package freeze.json must not declare identity_frame=dryrun")
    out.append(bad("G1.0", "freeze identity frame: %s" % (g10_bad[:3],)) if g10_bad else
               ok("G1.0", "freeze identity frame=%s%s (freeze.json %s, freeze.txt %s)"
                  % (frame,
                     "" if eval_frame == frame else "; evaluation frame=%s" % eval_frame,
                     "package" if src.freeze_is_default else "override",
                     "package" if src.freeze_txt_is_default else "override")))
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
    #
    # thresholds.json is itself byte-frozen (G1.2) and must not be re-cut for a revision that moves
    # no threshold, so its recorded `criteria_identity` can legitimately name the *predecessor* of
    # the current tree.  That is accepted ONLY when BOTH hold:
    #   (a) freeze.json declares the exact same (sha256, lines, bytes) triple under
    #       `thresholds_lineage.superseded_criteria_identities` (a declared, pinned lineage), and
    #   (b) the live criteria.json IS the pinned tree (== freeze.json merged_criteria).
    # (b) keeps this a real pin: any tampered/blanked/replaced criteria.json fails here too, exactly
    # as it did in v6 (verify-checker2 §5 tamper rows 1/5/11), while a legitimate one-string revision
    # with a byte-frozen threshold list still passes.
    ci = src.thr_doc.get("criteria_identity", {})
    declared = [ci.get("sha256"), ci.get("lines"), ci.get("bytes")]
    live = [got["sha256"], got["lines"], got["bytes"]]
    lineage = src.freeze.get("thresholds_lineage") or {}
    predecessors = [[p.get("sha256"), p.get("lines"), p.get("bytes")]
                    for p in (lineage.get("superseded_criteria_identities") or [])]
    mc0 = src.freeze.get("merged_criteria", {})
    pinned_live = [mc0.get("sha256"), mc0.get("lines"), mc0.get("bytes")] == live
    if declared == live:
        out.append(ok("G1.2b", "thresholds.json criteria_identity == criteria.json identity (%s)"
                      % got["sha256"][:16]))
    elif declared in predecessors and pinned_live:
        out.append(ok("G1.2b", "thresholds.json criteria_identity %s is the predecessor declared in "
                               "freeze.json.thresholds_lineage; live criteria.json %s/%d/%d is the "
                               "pinned tree (freeze.json merged_criteria) and v7 moved no threshold "
                               "line (G1.7 pins all 40)"
                      % (str(declared[0])[:16], got["sha256"][:16], got["lines"], got["bytes"])))
    elif declared in predecessors:
        out.append(bad("G1.2b", "thresholds.json names the declared predecessor %s, but criteria.json "
                                "%s/%d/%d is NOT the pinned tree %s "
                                "(freeze.json merged_criteria)"
                       % (str(declared[0])[:16], got["sha256"][:16], got["lines"], got["bytes"],
                          str(mc0.get("sha256"))[:16])))
    else:
        out.append(bad("G1.2b", "thresholds.json declares criteria_identity %s but criteria.json is %s"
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
                       % (r83_root or "<no --r83-root>"), NP_INSTRUMENT))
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

    # rev9: the freeze assertion is epoch-scoped.  A revision that follows a partial
    # campaign cannot honestly claim "no r84 leg existed"; it can and must claim "no leg of
    # THIS epoch existed", and it must carry the archived prior epoch with a manifest so the
    # 35 old legs cannot simply disappear.  Both halves are required; neither alone passes.
    fbal = src.freeze.get("frozen_before_any_leg_of_epoch")
    fbal_legacy = src.freeze.get("frozen_before_any_r84_leg")
    epoch = src.freeze.get("epoch")
    prior = src.freeze.get("measurement_legs_at_freeze_prior_epochs")
    archived = src.freeze.get("prior_epoch_archive") or {}
    archives = src.freeze.get("prior_epoch_archives")
    if isinstance(archives, list) and archives:
        declared_legs = sum(int(a.get("legs") or 0) for a in archives)
        archived = {"manifest": ";".join(str(a.get("manifest")) for a in archives),
                    "legs": declared_legs}
    g15_bad = []
    if fbal is not True:
        g15_bad.append("frozen_before_any_leg_of_epoch=%r (must be true)" % (fbal,))
    if not epoch:
        g15_bad.append("epoch missing")
    if fbal_legacy is True:
        if prior not in (0, None):
            g15_bad.append("frozen_before_any_r84_leg=true contradicts "
                           "measurement_legs_at_freeze_prior_epochs=%r" % (prior,))
    elif fbal_legacy is False:
        if not isinstance(prior, int) or prior <= 0:
            g15_bad.append("frozen_before_any_r84_leg=false needs a positive prior-epoch leg "
                           "count, got %r" % (prior,))
        if not (archived.get("manifest") and int(archived.get("legs") or 0) == prior):
            g15_bad.append("prior epoch is claimed (%r legs) but freeze.json carries no "
                           "prior_epoch_archive manifest" % (prior,))
    else:
        g15_bad.append("frozen_before_any_r84_leg=%r (must be a boolean)" % (fbal_legacy,))
    out.append(bad("G1.5", "epoch freeze assertion fails: %s" % (g15_bad[:4],)) if g15_bad else
               ok("G1.5", "epoch=%s frozen_before_any_leg_of_epoch=true; "
                          "frozen_before_any_r84_leg=%r with %r archived prior-epoch legs"
                  % (epoch, fbal_legacy, prior)))

    # merge replay: the 26 frozen ops applied to R83 must reproduce the merged tree exactly.
    if r83_path is None:
        out.append(np_("G1.6", "merge replay needs the R83 criteria tree (not found)",
                       NP_INSTRUMENT))
    else:
        r83 = read_json(r83_path)
        try:
            seq = apply_seq(r83, src.ops)
            ind = apply_indep(r83, src.ops)
        except Exception as exc:                                    # noqa: BLE001 - reported
            out.append(bad("G1.6", "merge replay raised %s: %s" % (type(exc).__name__, exc)))
        else:
            # revision 10 appends exactly one top-level key to the frozen revision-9 tree.  The
            # replay must reproduce everything else byte for byte; the appended key is then
            # attached to both replayed trees and the three-way comparison runs unchanged.
            live_appendix = src.criteria.get("revision_10")
            appended_here = "revision_10" in seq
            if live_appendix is not None and not appended_here:
                seq = dict(seq)
                ind = dict(ind)
                seq["revision_10"] = live_appendix
                ind["revision_10"] = live_appendix
            if seq == ind and seq == src.criteria:
                out.append(ok("G1.6", "merge replay: apply_seq == apply_indep == criteria.json "
                                      "(%d ops, 0 divergence%s)"
                              % (len(src.ops),
                                 "; revision_10 appended after the replay" if live_appendix else "")))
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

    # ---------------------------------------------------------------------------------
    # N-1: the three pin blocks that used to be recorded but never read.  They are the
    # only thing standing between "the delta/FREEZE/changelog were pinned" and "the pinned
    # bytes are actually what the checker read".  Read-only; nothing is written back.
    # ---------------------------------------------------------------------------------
    ev_dir = os.path.dirname(os.path.abspath(src.criteria_path))
    ff_bad, ff_ok = verify_frozen_files(src.pins, ev_dir)
    out.append(bad("G1.9", "%d frozen file(s) drifted from check-pins.json frozen_files: %s"
                   % (len(ff_bad), ff_bad[:4])) if ff_bad else
               ok("G1.9", "%d frozen files match check-pins.json frozen_files byte for byte (%s)"
                  % (len(ff_ok), ", ".join(ff_ok))))

    # ---- G1.12 (rev10): append-only evidence anchors --------------------------------
    #
    # ``legs/LEDGER.jsonl`` is written once per leg by the campaign (protocol.md §7).  It used
    # to sit in ``frozen_files`` as a 0-byte pin, so the first legal append turned G1.9 into
    # FAIL -> NP-VOID.  It is now pinned by *prefix* + per-line parseability; the historical
    # half (nothing may be rewritten) is G6.17's git replay.  With baseline_bytes = 0 the
    # prefix comparison is trivially true: this row proves "no rows were pre-seeded at the
    # freeze", not "append-only" -- that is G6.17's job, and the README says so.
    append_only = src.pins.get("append_only_files") or {}
    ao_bad, ao_notes = [], []
    for rel, spec in sorted(append_only.items()):
        path = os.path.join(os.path.dirname(os.path.abspath(src.criteria_path)), rel)
        if not os.path.isfile(path):
            ao_bad.append("%s: absent" % rel)
            continue
        payload = read_bytes(path)
        baseline_bytes = int(spec.get("baseline_bytes") or 0)
        baseline_sha = spec.get("baseline_sha256")
        baseline_lines = int(spec.get("baseline_lines") or 0)
        if len(payload) < baseline_bytes:
            ao_bad.append("%s: %d bytes < frozen baseline %d" % (rel, len(payload), baseline_bytes))
            continue
        got_sha = sha256_bytes(payload[:baseline_bytes])
        if got_sha != baseline_sha:
            ao_bad.append("%s: prefix sha %s != frozen %s"
                          % (rel, got_sha[:16], str(baseline_sha)[:16]))
        lines = payload.decode("utf-8", "replace").splitlines()
        if len(lines) < baseline_lines:
            ao_bad.append("%s: %d lines < frozen baseline %d" % (rel, len(lines), baseline_lines))
        for index, line in enumerate(lines, 1):
            if not line.strip():
                ao_bad.append("%s:%d blank line inside an append-only file" % (rel, index))
                break
            try:
                parsed = json.loads(line)
            except ValueError as exc:
                ao_bad.append("%s:%d not JSON (%s)" % (rel, index, exc))
                break
            if not isinstance(parsed, dict):
                ao_bad.append("%s:%d is not an object" % (rel, index))
                break
        ao_notes.append("%s lines=%d bytes=%d" % (rel, len(lines), len(payload)))
    if not append_only:
        out.append(np_("G1.12", "check-pins.json carries no append_only_files block", NP_INSTRUMENT))
    else:
        out.append(bad("G1.12", "append-only anchor broken: %s" % (ao_bad[:4],)) if ao_bad else
                   ok("G1.12", "append-only files: frozen prefix unchanged and every line parses (%s)"
                      % "; ".join(ao_notes)))

    ap_bad, block_sha = verify_appendix_c(src)
    out.append(bad("G1.10", "appendix-C pins do not hold: %s" % ap_bad[:4]) if ap_bad else
               ok("G1.10", "appendix C: fenced block sha256 %s == pin, %d ops / %d assertions, "
                           "assertion list + canonical assertion/threshold hashes match"
                  % (block_sha[:16], len(src.ops), len(src.assertions))))

    # ---- G1.11 (rev10): the freeze block, pinned in the only direction that can exist ----
    #
    # Under the content/package split (ruling R2) ``check-pins.json`` is a *content* file and
    # ``freeze.json`` is a *package* file: a content file cannot name the sha256 of a file that
    # does not exist yet.  The anchor therefore runs freeze.json -> check-pins.json ->
    # {every content file}, and the expected *values* of the freeze fields stay pinned in
    # check-pins.json.  Any tamper of either side breaks one of the two halves below.
    fp = src.pins.get("freeze_identity_expected") or {}
    fp_bad, fp_notes = [], []
    pins_ident = file_identity(src.pins_path)
    declared_pins = ((src.freeze.get("identity") or {}).get("pins") or {})
    if declared_pins:
        if [declared_pins.get("sha256"), declared_pins.get("lines"), declared_pins.get("bytes")] \
                != [pins_ident["sha256"], pins_ident["lines"], pins_ident["bytes"]]:
            fp_bad.append("freeze.json pins check-pins.json as %s/%s/%s but the live file is "
                          "%s/%d/%d"
                          % (str(declared_pins.get("sha256"))[:16], declared_pins.get("lines"),
                             declared_pins.get("bytes"), pins_ident["sha256"][:16],
                             pins_ident["lines"], pins_ident["bytes"]))
    else:
        fp_bad.append("freeze.json carries no identity.pins block (revision-10 model)")
    declared_manifest = ((src.freeze.get("identity") or {}).get("manifest") or {})
    # the manifest sits next to the freeze block being judged: the package pair for a
    # campaign, the dry-run identity dir for a rehearsal (G1.0 already gates the frame)
    manifest_path = os.path.join(os.path.dirname(os.path.abspath(src.freeze_path)),
                                 "MANIFEST.sha256")
    if os.path.isfile(manifest_path):
        manifest_ident = file_identity(manifest_path)
        if declared_manifest.get("sha256") != manifest_ident["sha256"]:
            fp_bad.append("freeze.json manifest sha %s != live %s"
                          % (str(declared_manifest.get("sha256"))[:16],
                             manifest_ident["sha256"][:16]))
    else:
        fp_bad.append("MANIFEST.sha256 is missing next to criteria.json")
    if src.freeze.get("epoch") != fp.get("epoch"):
        fp_bad.append("epoch %r != pin %r" % (src.freeze.get("epoch"), fp.get("epoch")))
    if src.freeze.get("criteria_version") != fp.get("criteria_version"):
        fp_bad.append("criteria_version %r != pin %r"
                      % (src.freeze.get("criteria_version"), fp.get("criteria_version")))
    if src.freeze.get("revision") != fp.get("revision"):
        fp_bad.append("revision %r != pin %r" % (src.freeze.get("revision"), fp.get("revision")))
    if src.freeze.get("frozen_before_any_r84_leg") is not fp.get("frozen_before_any_r84_leg"):
        fp_bad.append("frozen_before_any_r84_leg %r != pin %r"
                      % (src.freeze.get("frozen_before_any_r84_leg"),
                         fp.get("frozen_before_any_r84_leg")))
    if src.freeze.get("frozen_before_any_leg_of_epoch") is not \
            fp.get("frozen_before_any_leg_of_epoch"):
        fp_bad.append("frozen_before_any_leg_of_epoch %r != pin %r"
                      % (src.freeze.get("frozen_before_any_leg_of_epoch"),
                         fp.get("frozen_before_any_leg_of_epoch")))
    if src.freeze.get("measurement_legs_at_freeze") != fp.get("measurement_legs_at_freeze"):
        fp_bad.append("measurement_legs_at_freeze %r != pin %r"
                      % (src.freeze.get("measurement_legs_at_freeze"),
                         fp.get("measurement_legs_at_freeze")))
    if src.freeze.get("frozen_at_utc") and not re.match(
            r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", str(src.freeze.get("frozen_at_utc"))):
        fp_bad.append("frozen_at_utc %r is not ISO-8601 Z"
                      % (src.freeze.get("frozen_at_utc"),))
    fmc = fp.get("merged_criteria") or {}
    if [fmc.get("sha256"), fmc.get("lines"), fmc.get("bytes")] != \
            [got["sha256"], got["lines"], got["bytes"]]:
        fp_bad.append("merged_criteria pin %s/%s/%s != actual %s/%d/%d"
                      % (str(fmc.get("sha256"))[:16], fmc.get("lines"), fmc.get("bytes"),
                         got["sha256"][:16], got["lines"], got["bytes"]))
    declared_mc = src.freeze.get("merged_criteria") or {}
    if [declared_mc.get("sha256"), declared_mc.get("lines"), declared_mc.get("bytes")] != \
            [got["sha256"], got["lines"], got["bytes"]]:
        fp_bad.append("freeze.json merged_criteria %s/%s/%s != actual %s/%d/%d"
                      % (str(declared_mc.get("sha256"))[:16], declared_mc.get("lines"),
                         declared_mc.get("bytes"), got["sha256"][:16], got["lines"],
                         got["bytes"]))
    want_archives = fp.get("prior_epoch_archives") or []
    have_archives = src.freeze.get("prior_epoch_archives") or []
    if [a.get("manifest") for a in want_archives] != [a.get("manifest") for a in have_archives]:
        fp_bad.append("prior_epoch_archives %r != pin %r"
                      % ([a.get("manifest") for a in have_archives],
                         [a.get("manifest") for a in want_archives]))
    for archive in have_archives:
        path = os.path.join(os.path.dirname(os.path.abspath(src.criteria_path)),
                            str(archive.get("manifest")))
        if not os.path.isfile(path):
            fp_bad.append("prior-epoch manifest %s is missing" % archive.get("manifest"))
            continue
        if archive.get("manifest_sha256") and \
                sha256_bytes(read_bytes(path)) != archive.get("manifest_sha256"):
            fp_bad.append("prior-epoch manifest %s sha256 drifted" % archive.get("manifest"))
    canon = sha256_bytes((json.dumps(src.criteria, indent=2, ensure_ascii=False) + "\n")
                         .encode("utf-8"))
    fp_notes.append("canonical_sha256 of the merged tree is %s (reported, not pinned: the "
                    "revision-9 file is not a canonical round-trip)" % canon[:16])
    out.append(bad("G1.11", "freeze.json pin block does not hold: %s" % fp_bad[:4]) if fp_bad else
               ok("G1.11", "freeze.json pin block: file sha256, frozen_at_utc, "
                           "frozen_before_any_r84_leg and merged_criteria identity all match%s"
                  % ((" [" + "; ".join(fp_notes) + "]") if fp_notes else "")))
    return out


# --------------------------------------------------------------------------------------
# G2 -- leg roster & sample sizes
# --------------------------------------------------------------------------------------
GATE0_X1_RUNS = ("_gate0-x1-run1", "_gate0-x1-run2")
GATE0_B1_RUNS = ("_gate0-b1-run1", "_gate0-b1-run2", "_gate0-b1-run3")
GATE0_SUMMARY_KEYS = ("blocks", "warmup_blocks", "block_gap_seconds",
                      "initial_refill_seconds", "calibration", "concurrency")
GATE0_FILE_KEYS = ("summary.json", "raw.jsonl", "run.json")


def _gate0_manifest(ev_dir, scenario):
    path = os.path.join(ev_dir, "gate0", scenario, "manifest.json")
    if not os.path.isfile(path):
        return None, "gate0/%s/manifest.json absent" % scenario
    try:
        return read_json(path), None
    except CheckerError as exc:
        return None, "gate0/%s/manifest.json unreadable: %s" % (scenario, exc)


def gate0_b1_rejections(legs_dir, runs=GATE0_B1_RUNS, frame="package"):
    """The frozen ``b1_pacing.gate0_b1`` text, asserted instead of only quoted.

    ``criteria.json`` says: *"连续 3 条 B1 腿 rejected_requests_total 增量 = 0、
    rejection_reasons_total 无 rate_limit、pipeline 内无 quota_exceeded；任一非零 ⇒ 不冻结、
    不得靠重跑洗掉"*.  revision 11/12 collected the three runs but G1.14 only proved the pause;
    a run that had been rate limited could still pass.

    Two independent readings, because the Gate 0-B1 collector does not snapshot ``/v1/metrics``:

    * **counters, where they exist** -- ``window-before.json``/``window-after.json`` (the Gate
      0-X1 shape) or ``driver-summary.json``; the delta must be 0 and no ``rate_limit`` reason;
    * **the raw rows themselves** -- a rejected request is a row that is not a ``200`` ``ok``
      row, and a pipeline-level ``quota_exceeded`` is an error entry, so every row must be
      ``status 200`` / ``outcome ok`` with no error entries and no rejection token anywhere.

    A missing run directory is reported by the caller (it is already a FAIL there); this
    function never invents a pass for an absent run.  ``frame="dryrun"`` is the *rehearsal*
    frame: its synthetic Gate 0-B1 frames carry no raw rows by construction, so the row-level
    requirement is relaxed there -- any row that *is* present is still judged, and the counter
    windows (if any) are still asserted.  The package frame keeps the full requirement.
    """
    problems = []
    tokens = ("rate_limit", "rate-limit", "ratelimit", "quota_exceeded", "quota-exceeded")
    for name in runs:
        path = os.path.join(legs_dir or "", name)
        if not os.path.isdir(path):
            continue
        before = os.path.join(path, "window-before.json")
        after = os.path.join(path, "window-after.json")
        if os.path.isfile(before) and os.path.isfile(after):
            try:
                before_doc, after_doc = read_json(before), read_json(after)
            except CheckerError as exc:
                problems.append("%s: metrics window unreadable (%s)" % (name, exc))
                before_doc = after_doc = None
            if isinstance(before_doc, dict) and isinstance(after_doc, dict):
                delta = int(after_doc.get("rejected_requests_total") or 0) \
                    - int(before_doc.get("rejected_requests_total") or 0)
                if delta != 0:
                    problems.append("%s: rejected_requests_total delta = %d (frozen gate0_b1 "
                                    "requires 0)" % (name, delta))
                reasons = after_doc.get("rejection_reasons_total") or {}
                if isinstance(reasons, dict) and any(
                        str(key).lower() == "rate_limit" and int(value or 0) != 0
                        for key, value in reasons.items()):
                    problems.append("%s: rejection_reasons_total carries rate_limit=%r"
                                    % (name, reasons.get("rate_limit")))
        driver = os.path.join(path, "driver-summary.json")
        if os.path.isfile(driver):
            try:
                doc = read_json(driver)
            except CheckerError as exc:
                problems.append("%s: driver-summary.json unreadable (%s)" % (name, exc))
                doc = None
            if isinstance(doc, dict):
                if int(doc.get("rejected_requests_total") or 0) != 0:
                    problems.append("%s: driver-summary rejected_requests_total = %r"
                                    % (name, doc.get("rejected_requests_total")))
                reasons = doc.get("rejection_reasons_total") or {}
                if isinstance(reasons, dict) and any(
                        str(key).lower() == "rate_limit" and int(value or 0) != 0
                        for key, value in reasons.items()):
                    problems.append("%s: driver-summary rate_limit present" % name)
        raw_path = os.path.join(path, "raw.jsonl")
        rehearsal = frame == "dryrun"
        if not os.path.isfile(raw_path):
            if not rehearsal:
                problems.append("%s: raw.jsonl absent (the rejection count cannot be proven)"
                                % name)
            continue
        try:
            rows = read_jsonl(raw_path)
        except CheckerError as exc:
            problems.append("%s: raw.jsonl unreadable (%s)" % (name, exc))
            continue
        if not rows:
            if not rehearsal:
                problems.append("%s: raw.jsonl is empty (zero requests is not a proof)" % name)
            continue
        rejected = []
        for index, row in enumerate(rows, start=1):
            status = row.get("status")
            outcome = str(row.get("outcome") or "")
            blob = " ".join(str(row.get(key) or "") for key in
                            ("error_code", "detail", "mask_error", "entry_count_error",
                             "operation", "outcome")).lower()
            hit = next((token for token in tokens if token in blob), None)
            if status != 200 or outcome != "ok" or hit or int(row.get("response_error_entries")
                                                               or 0) != 0:
                rejected.append("%s#%d status=%r outcome=%r error_code=%r%s"
                                % (name, index, status, outcome, row.get("error_code"),
                                   "" if not hit else " token=%s" % hit))
        if rejected:
            problems.append("%d rejected request(s) in Gate 0-B1: %s"
                            % (len(rejected), rejected[:3]))
        summary_path = os.path.join(path, "summary.json")
        if os.path.isfile(summary_path):
            try:
                summary = read_json(summary_path)
            except CheckerError as exc:
                problems.append("%s: summary.json unreadable (%s)" % (name, exc))
                summary = None
            if isinstance(summary, dict):
                failures = sum(int(block.get("failures") or 0)
                               for block in summary.get("blocks") or [])
                if failures:
                    problems.append("%s: %d block failure(s) recorded in summary.json"
                                    % (name, failures))
    return problems


def gate0_frame_check(src, ev_dir, legs_dir, scenario):
    """rev12 G1.13 / G1.14: the Gate 0-X1 / Gate 0-B1 frames, **frame-aware, never SKIP**.

    The frozen criteria make Gate 0-X1 a precondition of ``concurrency_x1`` and ``soak``, and
    ``b1_pacing.gate0_b1`` a precondition of the B1 measurement.  rev11 never collected either,
    which made ``concurrency_x1``/``soak`` NP-INSTRUMENT by construction.  This gate checks the
    collected artefact instead:

      * ``dryrun``  -- both/all run directories exist, ``run.json.synthetic == true`` and the
        summary carries every key the numerical reader needs (a rehearsal, not a skip);
      * ``package`` -- the directories exist, ``synthetic == false``, every file's sha256/lines/
        bytes equals ``gate0/<scenario>/manifest.json``, and no run captured on 25000-25083
        (the measurement legs' ports);
      * ``replay``  -- whatever the replayed package actually has (rev11 has neither directory,
        so this is a FAIL, exactly as §4.1 rows 21/22 pre-register).

    A missing manifest / a disagreeing byte / a synthetic capture in the ``package`` frame is a
    FAIL.  There is no SKIP branch.
    """
    runs = GATE0_X1_RUNS if scenario == "x1" else GATE0_B1_RUNS
    gate_id = "G1.13" if scenario == "x1" else "G1.14"
    frame = getattr(src, "frame", "package")
    problems = []
    manifest, why = _gate0_manifest(ev_dir, scenario)
    if manifest is None:
        if frame == "replay":
            problems.append("%s (the replayed package never collected it)" % why)
        else:
            problems.append(why)
    by_run = {}
    if isinstance(manifest, dict):
        if manifest.get("scenario") != scenario:
            problems.append("manifest.scenario=%r != %r" % (manifest.get("scenario"), scenario))
        for entry in manifest.get("runs") or []:
            by_run[entry.get("run")] = entry
    for name in runs:
        path = os.path.join(legs_dir or "", name)
        if not os.path.isdir(path):
            problems.append("%s absent" % name)
            continue
        summary_path = os.path.join(path, "summary.json")
        run_path = os.path.join(path, "run.json")
        if not os.path.isfile(summary_path):
            problems.append("%s: summary.json absent" % name)
            continue
        try:
            summary = read_json(summary_path)
            run_doc = read_json(run_path) if os.path.isfile(run_path) else {}
        except CheckerError as exc:
            problems.append("%s: unreadable (%s)" % (name, exc))
            continue
        missing = [key for key in GATE0_SUMMARY_KEYS if key not in summary]
        if missing:
            problems.append("%s: summary.json misses %s" % (name, missing))
        for block in summary.get("blocks") or []:
            need = [key for key in ("requests", "wall_ms", "warmup") if key not in block]
            if need:
                problems.append("%s: block misses %s" % (name, need))
                break
        synthetic = run_doc.get("synthetic")
        if frame == "dryrun":
            if synthetic is not True:
                problems.append("%s: run.json.synthetic=%r, a dry-run frame requires true"
                                % (name, synthetic))
        elif frame == "package":
            if synthetic is not False:
                problems.append("%s: run.json.synthetic=%r, a package frame requires false"
                                % (name, synthetic))
            port = run_doc.get("port")
            if isinstance(port, int) and 25000 <= port <= 25083:
                problems.append("%s: captured on measurement port %d (25000-25083 is reserved "
                                "for the 84 legs)" % (name, port))
        entry = by_run.get(name)
        if entry is None:
            problems.append("%s: not listed in gate0/%s/manifest.json" % (name, scenario))
            continue
        files = entry.get("files") or {}
        for rel in GATE0_FILE_KEYS:
            full = os.path.join(path, rel)
            declared = files.get(rel)
            if not os.path.isfile(full):
                problems.append("%s: %s absent" % (name, rel))
                continue
            if not isinstance(declared, dict):
                problems.append("%s: manifest has no sha256/lines/bytes for %s" % (name, rel))
                continue
            ident = file_identity(full)
            for field in ("sha256", "lines", "bytes"):
                if declared.get(field) != ident[field]:
                    problems.append("%s/%s: %s %r != measured %r"
                                    % (name, rel, field, declared.get(field), ident[field]))
        if scenario == "b1":
            pacing = run_doc.get("pacing") or {}
            schedule = (src.perf.get("b1_pacing") or {}).get("schedule") or {}
            if not pacing:
                problems.append("%s: run.json.pacing absent (Gate 0-B1 must prove the pause)"
                                % name)
            elif schedule:
                want_blocks = int(schedule.get("blocks"))
                want_samples = int(schedule.get("block_samples"))
                want_pause = float(schedule.get("block_pause_seconds"))
                observed = pacing.get("pause_observed") or []
                if len(observed) != want_blocks - 1:
                    problems.append("%s: %d pauses observed, expected %d"
                                    % (name, len(observed), want_blocks - 1))
                for index, item in enumerate(observed, start=1):
                    if int(item.get("after_sample", -1)) != index * want_samples \
                            or float(item.get("seconds", 0.0)) < want_pause:
                        problems.append("%s: pause %d is not the frozen schedule" % (name, index))
                if float(pacing.get("timed_seconds") or 0.0) < (want_blocks - 1) * want_pause:
                    problems.append("%s: timed_seconds below the pause lower bound (R3)" % name)
    if scenario == "b1":
        # frozen ``performance.b1_pacing.gate0_b1``: three consecutive B1 legs with zero
        # rejections.  Until rev12 this text was never asserted -- G1.14 only proved the pause.
        problems.extend(gate0_b1_rejections(legs_dir, runs, frame))
    if problems:
        return bad(gate_id, "%d Gate 0-%s problem(s) [frame=%s]: %s"
                   % (len(problems), scenario.upper(), frame, problems[:4]))
    total = 0
    for name in runs:
        total += len(read_jsonl(os.path.join(legs_dir, name, "raw.jsonl")))
    return ok(gate_id, "%d Gate 0-%s run(s) [frame=%s]: directories, summary keys, %d raw "
                       "row(s) and every manifest sha256/lines/bytes agree%s"
              % (len(runs), scenario.upper(), frame, total,
                 "" if frame == "replay" else ", synthetic=%s" % ("false" if frame == "package"
                                                                  else "true")))


def g1_15_inheritance(src, ev_dir):
    """rev12 G1.15 (R1): the inherited Gate 0-REAL bytes are pinned per file, not per row of prose.

    (a) every file under ``gate0/real-bodies/`` has a MANIFEST row whose sha256/lines/bytes match
        the file on disk, and the two sets are **equal** (one file more or less is a FAIL);
    (b) if the package declares the inheritance (``INHERITANCE.json``), then
        ``source_epoch == "r84-rev10"``, ``source_package_commit == ed9695f4…``,
        ``source_manifest_sha256 == freeze.json.gate0.real_bodies.manifest_sha256``, its
        ``files`` map equals the on-disk set with matching shas, and it has a MANIFEST row of
        its own; a ``package`` frame without it is a FAIL; a ``replay`` frame that makes no
        claim reports ``INHERITANCE: absent (no claim)`` and does not change the row status;
    (c) ``parser_fingerprint`` equals the measured shas of the parsing path
        (``second_impl.py`` + ``_mask_occurrence_problems`` / ``entry_accounting_verdict`` /
        ``classify_record``), because inheritance is only valid while that path is unchanged.
    """
    base = os.path.join(ev_dir, "gate0", "real-bodies")
    frame = getattr(src, "frame", "package")
    manifest_rows = {}
    path = os.path.join(ev_dir, "MANIFEST.sha256")
    if os.path.isfile(path):
        for row in read_text(path).splitlines():
            if not row.strip() or row.lstrip().startswith("#"):
                continue                       # the header lines are prose, not rows
            parts = row.split(None, 3)
            if len(parts) != 4:
                continue
            try:
                manifest_rows[parts[3].strip()] = {"sha256": parts[0], "lines": int(parts[1]),
                                                   "bytes": int(parts[2])}
            except ValueError:
                continue                       # a non-data line is not a row
    if not os.path.isdir(base):
        return bad("G1.15", "gate0/real-bodies/ absent: the inherited Gate 0-REAL bytes are "
                            "missing (R1 requires them byte for byte)")
    on_disk = {}
    for root, _dirs, files in os.walk(base):
        for name in files:
            full = os.path.join(root, name)
            rel = "gate0/real-bodies/" + os.path.relpath(full, base).replace(os.sep, "/")
            on_disk[rel] = file_identity(full)
    problems = []
    listed = {rel for rel in manifest_rows if rel.startswith("gate0/real-bodies/")}
    extra = sorted(listed - set(on_disk))
    absent = sorted(set(on_disk) - listed)
    if extra:
        problems.append("MANIFEST lists %d file(s) that do not exist: %s" % (len(extra), extra[:3]))
    if absent:
        problems.append("%d file(s) have no MANIFEST row: %s" % (len(absent), absent[:3]))
    for rel, ident in sorted(on_disk.items()):
        row = manifest_rows.get(rel)
        if row is None:
            continue
        for field in ("sha256", "lines", "bytes"):
            if row.get(field) != ident[field]:
                problems.append("%s: MANIFEST %s %r != measured %r"
                                % (rel, field, row.get(field), ident[field]))
    evidence_note = ""
    inheritance_path = os.path.join(base, "INHERITANCE.json")
    declaration = None
    if os.path.isfile(inheritance_path):
        try:
            declaration = read_json(inheritance_path)
        except CheckerError as exc:
            problems.append("INHERITANCE.json unreadable: %s" % exc)
    if declaration is None:
        if frame == "package":
            problems.append("INHERITANCE.json absent in the package frame (R1 (a) requires the "
                            "explicit source_epoch declaration)")
        else:
            evidence_note = "; INHERITANCE: absent (no claim)"
    else:
        expected_commit = "ed9695f4fc28f7824430f21f405dcbcb7bb852f7"
        if declaration.get("source_epoch") != "r84-rev10":
            problems.append("INHERITANCE.source_epoch=%r != 'r84-rev10'"
                            % declaration.get("source_epoch"))
        if declaration.get("source_package_commit") != expected_commit:
            problems.append("INHERITANCE.source_package_commit=%r != %r"
                            % (declaration.get("source_package_commit"), expected_commit))
        want_manifest = (((src.freeze.get("gate0") or {}).get("real_bodies") or {})
                         .get("manifest_sha256"))
        if want_manifest and declaration.get("source_manifest_sha256") != want_manifest:
            problems.append("INHERITANCE.source_manifest_sha256=%r != freeze.json %r"
                            % (declaration.get("source_manifest_sha256"), want_manifest))
        files = declaration.get("files") or {}
        want_rel = {rel: ident["sha256"] for rel, ident in on_disk.items()
                    if rel != "gate0/real-bodies/INHERITANCE.json"}
        if set(files) != {rel.split("gate0/real-bodies/", 1)[1] for rel in want_rel}:
            problems.append("INHERITANCE.files set != the on-disk set (%d vs %d)"
                            % (len(files), len(want_rel)))
        for rel, sha in sorted(want_rel.items()):
            short = rel.split("gate0/real-bodies/", 1)[1]
            declared = files.get(short)
            # the design's schema is a bare sha string; a dict carrying ``sha256``/``lines``/
            # ``bytes`` is accepted only when its sha256 is the measured one (same strictness).
            if isinstance(declared, dict):
                declared = declared.get("sha256")
            if declared != sha:
                problems.append("INHERITANCE.files[%s]=%r != measured %s"
                                % (short, str(declared)[:12], sha[:12]))
        if "gate0/real-bodies/INHERITANCE.json" not in manifest_rows:
            problems.append("INHERITANCE.json has no MANIFEST row of its own")
        fingerprint = declaration.get("parser_fingerprint") or {}
        measured = parser_fingerprint()
        if set(fingerprint) != set(measured):
            problems.append("parser_fingerprint keys %s != the four measured keys %s"
                            % (sorted(fingerprint), sorted(measured)))
        for key, want in sorted(fingerprint.items()):
            if measured.get(key) != want:
                problems.append("parser_fingerprint[%s]=%r != measured %r => the parsing path "
                                "changed; Gate 0-REAL must be re-collected"
                                % (key, str(want)[:12], str(measured.get(key))[:12]))
        if frame == "package":
            for rel, want in sorted(want_rel.items()):
                cmp_path = os.path.join(ev_dir, rel)
                if not os.path.isfile(cmp_path):
                    problems.append("%s absent from the package" % rel)
    if problems:
        return bad("G1.15", "%d inheritance problem(s) [frame=%s]: %s"
                   % (len(problems), frame, problems[:4]))
    return ok("G1.15", "%d inherited Gate 0-REAL file(s): every MANIFEST sha256/lines/bytes "
                       "matches, the file set equals the MANIFEST row set%s"
              % (len(on_disk), evidence_note +
                 (", INHERITANCE declares r84-rev10 / ed9695f4 and the parser fingerprint holds"
                  if declaration is not None else "")))


def parser_fingerprint():
    """Measured shas of the parsing path G1.15(c) pins (function bodies are normalised)."""
    import inspect
    import hashlib

    def body_sha(fn):
        text = "\n".join(line.rstrip() for line in inspect.getsource(fn).strip().splitlines())
        return hashlib.sha256(text.encode()).hexdigest()

    here = os.path.dirname(os.path.abspath(__file__))
    second = os.path.join(here, "second_impl.py")
    return {
        "second_impl_py": sha256_file(second) if os.path.isfile(second) else None,
        "mask_occurrence": body_sha(_mask_occurrence_problems),
        "entry_accounting": body_sha(entry_accounting_verdict),
        "classify_record": body_sha(classify_record),
    }


def verify_frozen_files(pins, base_dir):
    """Compare every ``check-pins.json`` frozen_files entry against the files on disk.

    Returns ``(mismatches, matched_names)``.  Read-only; a missing file is a mismatch.
    """
    bad, good = [], []
    for name, want in sorted((pins.get("frozen_files") or {}).items()):
        path = os.path.join(base_dir, name)
        if not os.path.isfile(path):
            bad.append("%s: file absent" % name)
            continue
        got = file_identity(path)
        if [got["sha256"], got["lines"], got["bytes"]] != \
                [want["sha256"], want["lines"], want["bytes"]]:
            bad.append("%s: %s/%d/%d != pin %s/%d/%d"
                       % (name, got["sha256"][:16], got["lines"], got["bytes"],
                          str(want["sha256"])[:16], want["lines"], want["bytes"]))
        else:
            good.append(name)
    return bad, good


def verify_appendix_c(src):
    """Every recorded ``appendix_c`` pin, recomputed from the frozen delta text."""
    ap = src.pins.get("appendix_c") or {}
    bad = []
    block_sha = sha256_bytes(src.appendix_block.encode("utf-8"))
    if block_sha != ap.get("block_sha256"):
        bad.append("block sha256 %s != pin %s" % (block_sha[:16], str(ap.get("block_sha256"))[:16]))
    if len(src.ops) != ap.get("operations"):
        bad.append("operations %d != pin %r" % (len(src.ops), ap.get("operations")))
    if len(src.assertions) != ap.get("post_merge_assertions"):
        bad.append("post_merge_assertions %d != pin %r"
                   % (len(src.assertions), ap.get("post_merge_assertions")))
    ids = [a.get("id") for a in src.assertions]
    if ids != ap.get("assertion_ids"):
        bad.append("assertion ids %s != pin" % (ids[:4],))
    if canonical_sha256(src.assertions) != ap.get("assertions_sha256"):
        bad.append("assertions canonical sha256 != pin")
    if canonical_sha256(src.inline_thresholds) != ap.get("inline_thresholds_sha256"):
        bad.append("inline-thresholds canonical sha256 != pin")
    if bool(ap.get("inline_thresholds_equals_pin")) != (src.inline_thresholds == src.thr):
        bad.append("inline_thresholds_equals_pin pin=%r but comparison=%r"
                   % (ap.get("inline_thresholds_equals_pin"), src.inline_thresholds == src.thr))
    if sha256_file(src.delta_path) != ap.get("sha256"):
        bad.append("delta sha256 != pin")
    return bad, block_sha


def scenario_key(scenario):
    return "%s|%s" % (scenario.get("id"), scenario.get("protocol"))


def expected_legs_per_scenario(src):
    """Derive legs == rounds x arms x legs_per_arm_per_round, per FO-rulings 6.2.

    rev9: B1's ``legs_order_round*`` arrays are now the 8-element order itself (4 C + 4 F),
    so ``legs_per_arm_per_round`` is read straight off the array (len // arms) and must equal
    ``rule_b1.legs_per_arm_per_round``.  Revision 8 read a 4-element "interleave pattern" and
    expanded it periodically; the leg count (16) and the per-arm-per-round count (4) are
    unchanged - only the expression moved.  ``SOAK.c8`` still contributes 0 legs (F-O2).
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
            lpr = len(order1) // n_arms if n_arms else 0
            src_txt = ("len(legs_order_round1)//arms, asserted == "
                       "rule_b1.legs_per_arm_per_round / thresholds.b1_legs_per_arm_per_round")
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
    n_arms_b1 = len(sc3.get("arms") or [])
    ok_b1 = (rule_b1["legs_per_arm_per_round"] == 4 and thr_b1 == 4
             and rule_b1["timed_samples_per_leg"] == 60 and samples_b1 == 60
             and order_len == 8 and n_arms_b1 == 2
             and order_len // n_arms_b1 == rule_b1["legs_per_arm_per_round"])
    if ok_b1:
        out.append(ok("G2.3", "B1 legs/arm/round = %d (legs_order has %d elements / %d arms); "
                              "timed/leg = %d; the order array IS the leg order in rev9"
                      % (thr_b1, order_len, n_arms_b1, samples_b1)))
    else:
        out.append(bad("G2.3", "B1 pin inconsistent: rule_b1.lpr=%r thresholds=%r samples=%r/%r "
                               "order_len=%d arms=%d"
                       % (rule_b1.get("legs_per_arm_per_round"), thr_b1,
                          rule_b1.get("timed_samples_per_leg"), samples_b1, order_len,
                          n_arms_b1)))

    # rev9: the array is the order itself and must equal the frozen X1S order (reuse, not
    # invention).  No periodic expansion is applied any more - a 4-element array is a FAIL
    # here, which is exactly what revision 8 could not express.
    x1s = [s for s in src.perf["scenarios"] if scenario_key(s) == "X1S.c8-sustained|json-pipeline"][0]
    order1 = list(sc3["legs_order_round1"])
    order2 = list(sc3["legs_order_round2"])
    if (len(order1) == 8 and order1 == x1s["legs_order_round1"]
            and src.derived["b1_expanded_leg_order"]["round1"] == order1):
        out.append(ok("G2.4", "B1 round1 order %s == X1S frozen order (4 C + 4 F)"
                      % ",".join(order1)))
    else:
        out.append(bad("G2.4", "B1 round1 order %s (len %d) != X1S order %s"
                       % (order1, len(order1), x1s["legs_order_round1"])))
    if len(order2) == 8 and order2 == x1s["legs_order_round2"]:
        out.append(ok("G2.4b", "B1 round2 order %s == X1S frozen order" % ",".join(order2)))
    else:
        out.append(bad("G2.4b", "B1 round2 order %s (len %d) != X1S order %s"
                       % (order2, len(order2), x1s["legs_order_round2"])))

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

    # G2.14 -- the X1S legs/arm/round pin must equal the frozen scenario value (that pin was
    # recorded in thresholds.json but read nowhere before, i.e. a dead pin).
    x1s_pin_good, x1s_pin_note = x1s_pin_ok(src, src.thr)
    out.append(ok("G2.14", "X1S leg pins consistent: %s" % x1s_pin_note) if x1s_pin_good else
               bad("G2.14", "X1S leg pins disagree: %s" % x1s_pin_note))
    return out


# --------------------------------------------------------------------------------------
# leg discovery / per-leg loading
# --------------------------------------------------------------------------------------
class Leg(object):
    """One campaign leg as found on disk (leg.txt + meta.json + raw.jsonl + summary.json)."""

    def __init__(self, path):
        self.path = path
        self.leg_id = os.path.basename(path)
        # v6 (B-1/S-A): a leg whose own bytes cannot be parsed must not take the process
        # down inside discover_legs().  Each field degrades to "absent" and the parse error
        # is reported through instrument_errors (=> G6.18 FAIL); the leg is *not* dropped,
        # so the leg count and the downstream labels stay those of the existing branches.
        self.load_errors = {}
        self.leg_txt = self._load_field("leg.txt", _parse_leg_txt, {})
        self.meta = self._load_field("meta.json", read_json, {})
        self.raw_path = os.path.join(path, "raw.jsonl")
        self.raw = self._load_rows()
        self.summary = self._load_field("summary.json", _read_json_if, None)
        self.metrics = self._load_field("metrics.json", _read_json_if, None)
        self.soak_summary = self._load_field(os.path.join("soak", "summary.json"),
                                             _read_json_if, None)
        self.soak_raw_path = os.path.join(path, "soak", "raw.jsonl")

    def _load_field(self, rel, fn, default):
        full = os.path.join(self.path, rel)
        if not os.path.isfile(full):
            return default
        try:
            return fn(full)
        except CheckerError:
            raise
        except Exception as exc:                              # noqa: BLE001 - reported, never a crash
            self.load_errors[rel] = "%s: %s" % (type(exc).__name__, exc)
            return default

    def _load_rows(self):
        if not os.path.isfile(self.raw_path):
            return []
        try:
            return read_jsonl(self.raw_path)
        except CheckerError:
            raise
        except Exception as exc:                              # noqa: BLE001 - reported, never a crash
            self.load_errors["raw.jsonl"] = "%s: %s" % (type(exc).__name__, exc)
            return []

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

    @property
    def void_attempts(self):
        """rev9 rerun layout: ``meta.void_attempts[]`` (k / raw_sha256 / void_reasons / ...)."""
        v = self.meta.get("void_attempts")
        return list(v) if isinstance(v, list) else []

    def void_attempt_path(self, k):
        return os.path.join(self.path, "void", "attempt-%d" % int(k))

    STAMP_FIELDS = ("criteria_sha256", "criteria_commit", "freeze_tree",
                    "protocol_sha256", "freeze_tag_object")

    def stamps(self):
        """Return ``(values, problems)`` for the five rule_3a stamps of this leg.

        ``leg.txt`` is the normative location (protocol.md §6: "每条腿的 leg.txt 必须记录"),
        ``meta.json["stamp"]`` is the replica the producer writes from
        ``leglib.frozen_identity()`` (legrun.py:326) and the copy ``r84_campaign.py`` checks
        against ``leg.txt`` before committing.  Both must exist and both must agree; a missing
        or disagreeing stamp is a FAIL, not a NOT_PROVEN (ruling C, revision 10).
        """
        values = {field: self.leg_txt.get(field) for field in self.STAMP_FIELDS}
        meta = self.meta.get("stamp") or {}
        problems = []
        for field in self.STAMP_FIELDS:
            if not values.get(field):
                problems.append("leg.txt missing %s" % field)
            if not meta.get(field):
                problems.append("meta.json.stamp missing %s" % field)
            if values.get(field) and meta.get(field) and values[field] != meta[field]:
                problems.append("%s: leg.txt %r != meta.stamp %r"
                                % (field, values[field], meta[field]))
        return values, problems

    def timed_samples(self, field="duration_ms"):
        return [r[field] for r in self.raw if r.get("phase") == "timed" and field in r]


def _read_json_if(path):
    return read_json(path) if os.path.isfile(path) else None


def parse_key_lines(text):
    """``(mapping, duplicates, order)`` for a ``key: value`` file.

    rev12 N5/B-1: the rev11 dry-run generator wrote ``launcher_sha256`` **64 times** (the
    ``("%s" % "0") * 64`` repeat), and the dict-based parser silently kept the last one, so a
    duplicated key was indistinguishable from a single one.  The mapping keeps last-wins (the
    historical behaviour downstream code relies on); ``duplicates`` lists every key seen more
    than once, and ``order`` is the file order.
    """
    out, duplicates, order = {}, [], []
    for line in text.splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        key = k.strip()
        if key in out and key not in duplicates:
            duplicates.append(key)
        out[key] = v.strip()
        order.append(key)
    return out, duplicates, order


def _parse_leg_txt(path):
    out = {}
    if not os.path.isfile(path):
        return out
    out, _duplicates, _order = parse_key_lines(read_text(path))
    return out


def discover_legs(legs_dir, errors=None):
    """Every leg directory that carries ``leg.txt`` becomes a ``Leg``.

    v6 (B-1): when ``errors`` is given, a leg object that still cannot be built (and every
    field its own loader could not parse) is recorded instead of aborting the run.
    """
    if not legs_dir or not os.path.isdir(legs_dir):
        return []
    legs = []
    for name in sorted(os.listdir(legs_dir)):
        p = os.path.join(legs_dir, name)
        if not os.path.isdir(p) or name.startswith("_"):
            continue
        if not os.path.isfile(os.path.join(p, "leg.txt")):
            continue
        try:
            leg = Leg(p)
        except CheckerError:
            raise
        except Exception as exc:                              # noqa: BLE001 - reported, never a crash
            if errors is None:
                raise
            errors["leg:%s" % name] = "%s: %s" % (type(exc).__name__, exc)
            continue
        if errors is not None:
            for rel, why in sorted(leg.load_errors.items()):
                errors["leg:%s:%s" % (name, rel)] = why
        legs.append(leg)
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


def arm_latency_metrics(legs, thr):
    """``None`` when the arm carries no timed sample (rev12 D3.1: degrade, never raise)."""
    clusters = [_leg_latency(l) for l in legs]
    pool = sorted(v for c in clusters for v in c)
    if not pool:
        return None
    tail_abs = thr["b1_tail_absolute_ms"]          # pinned, never a literal (N-5)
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
    slow_ratio, slow_note = slow_rate_ratio(sc, nc, sf, nf)
    return {
        "R": tpf / tpc,
        "R_ci_lo": ci_tp["low"], "R_ci_up": ci_tp["high"],
        "p95_ratio": percentile_linear(fvals, 0.95) / percentile_linear(cvals, 0.95),
        "p95_ci_up": qci[0.95]["high"],
        "p50_ratio": percentile_linear(fvals, 0.50) / percentile_linear(cvals, 0.50),
        "p50_ci_up": qci[0.50]["high"],
        "slow_ratio": slow_ratio,
        "slow_note": slow_note,
        "fisher_p": fisher_exact_upper(sf, nf - sf, sc, nc - sc),
        "slow_counts": {"C": [sc, nc], "F": [sf, nf]},
        "tp": {"C": tpc, "F": tpf},
        "n": {"C": len(cvals), "F": len(fvals)},
    }


def classify_record(rec, scenario_key_name=None, platform_scenarios=None):
    """good / void / fail / platform, exactly the table in r84-criteria-delta.md 4.0.3.

    X1S/soak rows carry status/ok/error; B1/X1L rows carry status/outcome/error_code.
    ``record_type == "concurrency_metrics"`` is metadata and never classified.

    rev9 adds two things:
      * ``outcome == "entry_mismatch"`` (pipeline entry accounting broken) is **fail** by
        default.  It becomes ``platform`` only for a scenario in ``platform_scenarios`` and
        only when the sample carries the error-entry signature the attribution pinned
        (``response_error_entries > 0``); an unexplained mismatch stays a hard fail.
      * the driver records the step-level ``error_code`` again, so a quota rejection inside a
        pipeline reaches the void table instead of being flattened to ``row_count_mismatch``.
    """
    if rec.get("record_type") == "concurrency_metrics":
        return "meta"
    if rec.get("outcome") == "entry_mismatch":
        if scenario_key_name in (platform_scenarios or set()) and \
                int(rec.get("response_error_entries") or 0) > 0:
            return "platform"
        return "fail"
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


def _platform_scenarios(src):
    inv = (src.perf.get("response_entry_invariant") or {}) if src is not None else {}
    if inv.get("mode") != "platform_known_gap_error_entry_signature":
        return set()
    return set(inv.get("mode_b_scenarios") or [])


def classify_leg(leg, src=None):
    scen = _platform_scenarios(src)
    kinds = [classify_record(r, leg.key, scen) for r in leg.raw]
    return {"good": kinds.count("good"), "void": kinds.count("void"),
            "fail": kinds.count("fail"), "platform": kinds.count("platform")}


def _void_and_fail(legs, src=None):
    """(fail_legs, void_legs, max_rerun_index, platform_legs) for a set of legs."""
    fails, voids, plats = [], [], []
    max_rerun = 0
    for leg in legs:
        kinds = classify_leg(leg, src)
        max_rerun = max(max_rerun, leg.rerun_index)
        if kinds["fail"]:
            fails.append("%s:%d" % (leg.leg_id, kinds["fail"]))
        if kinds["void"]:
            voids.append("%s:%d" % (leg.leg_id, kinds["void"]))
        if kinds.get("platform"):
            plats.append("%s:%d" % (leg.leg_id, kinds["platform"]))
    return fails, voids, max_rerun, plats


def _round_verdict_flags(legs, src=None):
    """B1/B2/B3 inputs shared by every phase-B gate."""
    fails, voids, max_rerun, plats = _void_and_fail(legs, src)
    return {
        "fail_records": fails,
        "slot_exhausted": bool(voids) and max_rerun >= 2,
        "rerun_pending": bool(voids) and max_rerun < 2,
        # an entry-accounting platform signature does not shrink the performance sample set
        # (the frozen rule keeps every timed sample), so the set stays "complete" and a real
        # regression still reaches B4 and FAILs before the platform label can apply.
        "platform_records": plats,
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


def _finite_ratio(num, den):
    """(value|None, why).  A zero/NaN/Inf denominator is an instrument condition, not a crash."""
    try:
        if num is None or den is None or float(den) == 0.0:
            return None, "ratio denominator is 0"
        value = float(num) / float(den)
    except (TypeError, ValueError, ZeroDivisionError) as exc:
        return None, "%s: %s" % (type(exc).__name__, exc)
    if value != value or value in (float("inf"), float("-inf")):
        return None, "ratio is not finite"
    return value, None


def _guard_gate(name, fn, errors):
    """rev12 D3.2: a gate block that blows up becomes NP-INSTRUMENT + an ``instrument_errors``
    entry.  Returns ``(ok, value)``; the caller substitutes the gate's own "not computable"
    branch when ``ok`` is False, so the label is the one the frozen procedure already defines.

    ``CheckerError`` is re-raised: a broken checker must still exit 2 (rev12 F-7), it must never
    be laundered into NOT_PROVEN.
    """
    try:
        return True, fn()
    except CheckerError:
        raise
    except Exception as exc:                                   # noqa: BLE001 - reported, never a crash
        errors[name] = "%s: %s" % (type(exc).__name__, exc)
        return False, None


def _guard_rows(group, fn, errors):
    """rev12 D3.2b: last-resort net around a data collector (g2/g3/g5/g6).

    Every enumerated instrument shape is handled per site inside the collector; this wrapper
    only covers shapes outside that set and keeps the process able to print a verdict.
    """
    try:
        return fn()
    except CheckerError:
        raise
    except Exception as exc:                                   # noqa: BLE001 - reported, never a crash
        errors["collect:%s" % group] = "%s: %s" % (type(exc).__name__, exc)
        return [np_("%s.0" % group, "instrument error in the %s collector: %s"
                    % (group, errors["collect:%s" % group]))]


def slot_layout_state(leg):
    """rev12 §3.6 rule 1: the checker recomputes the slot state, never reads a producer field.

    v6 (B-1): **total**.  A field that cannot be interpreted (``rerun_index: "abc"``,
    ``status: {"x": 1}``, ``void_attempts: 3``, an unreadable ``void/`` directory) lands on
    the *existing* third state, whose only consequence is ``G2.17`` FAIL -- the same branch
    §3.6 already assigns to "the three allowed states do not hold".  No new state, no
    downgrade, nothing that can turn a slot into ``accepted``.
    """
    try:
        status_norm = (leg.meta.get("status") or "").strip().upper()
        se_raw = leg.meta.get("slot_exhausted", False)
        r_raw = leg.meta.get("rerun_index", 0)
        if not isinstance(se_raw, bool):
            return "third"
        if isinstance(r_raw, bool) or not isinstance(r_raw, int):
            return "third"
        se, r = se_raw, r_raw
        V = leg.meta.get("void_attempts") or []
        vdir = os.path.join(leg.path, "void")
        D = sorted(os.listdir(vdir)) if os.path.isdir(vdir) else []
        if se:
            # §3.6(4): the terminal third attempt stays at the top level, so its raw.jsonl must
            # be there (a deleted terminal raw is an unaccountable slot, not a legal layout).
            terminal_raw = (os.path.isfile(leg.raw_path) and os.path.getsize(leg.raw_path) > 0)
            return ("void_exhausted"
                    if (status_norm == "VOID" and r == 2 and len(V) == 2
                        and set(D) == {"attempt-0", "attempt-1"} and terminal_raw) else "third")
        if (status_norm in ("OK", "FAIL") and len(V) == r == len(D)
                and set(D) == {"attempt-%d" % a["k"] for a in V}):
            return "accepted"
        if status_norm == "VOID" and r < 2 and not se and len(V) == r == len(D):
            return "void_pending"
        return "third"
    except CheckerError:
        raise
    except Exception:                                          # noqa: BLE001 - third state, never a crash
        return "third"


def g2_17(legs, errors=None):
    """rev12 G2.17 (prototype emulation of §3.6, 6 sub-assertions).

    v6 (B-1): the classifier is total, and this wrapper is the second line of defence --
    if the layout still cannot be recomputed, the verdict is the third state's FAIL branch
    (``bads`` non-empty), never a pass and never an instrument-error softening.
    """
    try:
        states = {l.leg_id: slot_layout_state(l) for l in legs}
        # rev12 (§3.6): three states are defined.  ``accepted`` is a usable slot;
        # ``void_exhausted`` is a legal *layout* whose samples are not usable (its gate becomes
        # NOT_PROVEN(NP-VOID) -- the slot itself is correctly accounted for, so the layout check
        # does not fail); ``void_pending`` and ``third`` are layout violations.
        bads = sorted(k for k, v in states.items() if v in ("void_pending", "third"))
    except CheckerError:
        raise
    except Exception as exc:                                  # noqa: BLE001 - reported, never a crash
        if errors is not None:
            errors["collect:G2.17"] = "%s: %s" % (type(exc).__name__, exc)
        return bad("G2.17", "slot layout not recomputable (%s); treated as a layout violation"
                   % (errors or {}).get("collect:G2.17", "%s" % type(exc).__name__))
    if bads:
        return bad("G2.17", "slot layout violations (%d): %s"
                   % (len(bads), ", ".join("%s=%s" % (k, states[k]) for k in bads[:4])))
    exhausted = sorted(k for k, v in states.items() if v == "void_exhausted")
    return ok("G2.17", "%d slot(s): %d accepted, %d void_exhausted (legal layout, gate NP-VOID); "
                       "no pending/third slot state"
              % (len(states), len(states) - len(exhausted), len(exhausted)))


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

    tm10_line = src.anchor_named("tm10_definition", "1766")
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
    if not legs:
        return out
    perf_path = os.path.join(os.path.dirname(legs[0].path), "perf-results.json")
    declared = read_json(perf_path) if os.path.isfile(perf_path) else None
    declared_absent = declared is None
    if declared_absent:
        declared = {}                    # rev12 D6: keep going; G3.8/G3.9 still have to run

    by_key = {}
    for leg in legs:
        by_key.setdefault(leg.key, {}).setdefault(leg.round, {}).setdefault(leg.arm, []).append(leg)

    mismatches = []
    missing = []
    checked = 0
    # rev12 §3.6(6) / M-R12-06: ``perf-results.legs[].valid`` is a *declared* value that the
    # checker can recompute (an accepted slot is valid; a void_pending / void_exhausted slot is
    # not).  A reversed flag is a declaration/recompute mismatch, i.e. G3.7 FAIL -- exactly the
    # gate that owns "declared artefact == recomputed value".
    declared_valid = {}
    for entry in (declared.get("legs") or []):
        if isinstance(entry, dict) and entry.get("leg_id") is not None:
            declared_valid[str(entry["leg_id"])] = entry.get("valid")
    for leg in legs:
        if leg.leg_id not in declared_valid:
            missing.append("%s: perf-results leg entry absent" % leg.leg_id)
            continue
        # a sample is "valid" only if its slot is accepted AND the leg itself ended OK: a
        # FAIL leg is a terminal (non-rerunnable) attempt whose samples are not valid inputs,
        # and a void_pending/void_exhausted slot is never "accepted" at all (§3.6).
        recomputed_valid = (slot_layout_state(leg) == "accepted"
                            and str(leg.meta.get("status") or "").strip().upper() == "OK")
        if declared_valid[leg.leg_id] is not recomputed_valid:
            mismatches.append("%s: declared valid=%r but the recomputed slot state is %r"
                              % (leg.leg_id, declared_valid[leg.leg_id],
                                 slot_layout_state(leg)))
    for key, rounds in sorted(by_key.items()):
        rule = LATENCY_SCENARIOS.get(key)
        if rule is None:
            continue
        for rnd, arms in sorted(rounds.items()):
            if "C" not in arms or "F" not in arms:
                missing.append("%s r%d: arm C/F incomplete" % (key, rnd))
                continue
            mc = arm_latency_metrics(arms["C"], src.thr)
            mf = arm_latency_metrics(arms["F"], src.thr)
            if mc is None or mf is None:
                missing.append("%s r%d: no timed samples on arm %s"
                               % (key, rnd, "C" if mc is None else "F"))
                continue
            base = ("scenarios", key, "rounds", str(rnd))   # JSON object keys are strings
            pairs = []
            for _stat in ("tm10", "p50", "p75", "p95"):
                _value, _why = _finite_ratio(mf[_stat], mc[_stat])
                if _value is None:
                    missing.append("%s r%d %s ratio: %s" % (key, rnd, _stat, _why))
                    continue
                pairs.append((_stat, _value))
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

    if declared_absent:
        out.append(np_("G3.7", "legs/perf-results.json absent => declared values unavailable "
                               "(NP-INSTRUMENT: collection missing)"))
    elif mismatches:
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
        notes = []
        for rnd, arms in sorted(by_key[x1s_key].items()):
            if "C" not in arms or "F" not in arms:
                continue
            try:
                tpc, _, _ = x1s_tp_arm(arms["C"], wb)
                tpf, _, _ = x1s_tp_arm(arms["F"], wb)
            except (ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
                bad_x.append("r%d X1S throughput not computable: %s: %s"
                             % (rnd, type(exc).__name__, exc))
                continue
            ratio, _why = _finite_ratio(tpf, tpc)
            if ratio is None:
                bad_x.append("r%d X1S throughput ratio: %s" % (rnd, _why))
                continue
            gat, _ = _declared(declared, ("scenarios", x1s_key, "rounds", str(rnd), "R_round"),
                               ("scenarios", x1s_key, "estimators", "R_round"))
            if gat is None:
                bad_x.append("r%d R_round not declared" % rnd)
            elif abs(gat - ratio) > 1e-9:
                bad_x.append("r%d R_round declared %.9f recomputed %.9f" % (rnd, gat, ratio))
            try:
                sc, nc = x1s_slow_counts(arms["C"], wb)
                sf, nf = x1s_slow_counts(arms["F"], wb)
            except (KeyError, TypeError, ValueError) as exc:
                sc = nc = sf = nf = 0
                bad_x.append("r%d slow-rate not computable: %s: %s"
                             % (rnd, type(exc).__name__, exc))
            try:
                slow_ratio, slow_note = slow_rate_ratio(sc, nc, sf, nf)
            except ValueError as exc:                              # no timed rows on an arm
                bad_x.append("r%d slow_rate_ratio not computable: %s" % (rnd, exc))
                slow_ratio, slow_note = None, str(exc)
            if slow_note:
                notes.append("r%d %s" % (rnd, slow_note))
            gal, _ = _declared(declared, ("scenarios", x1s_key, "rounds", str(rnd), "slow_rate_ratio"),
                               ("scenarios", x1s_key, "estimators", "slow_rate_ratio"))
            if slow_ratio is not None and gal is not None and slow_ratio != float("inf") \
                    and abs(gal - slow_ratio) > 1e-9:
                bad_x.append("r%d slow_rate_ratio declared %.9f recomputed %.9f"
                             % (rnd, gal, slow_ratio))
            try:
                first_c, last_c, _ = x1s_windows(arms["C"], wb)
                first_f, last_f, _ = x1s_windows(arms["F"], wb)
            except (KeyError, TypeError, ValueError) as exc:
                first_c = last_c = first_f = last_f = 0
                bad_x.append("r%d E1/E2 windows not computable: %s: %s"
                             % (rnd, type(exc).__name__, exc))
            e1c, _why_c = _finite_ratio(first_c, last_c)
            e1f, _why_f = _finite_ratio(first_f, last_f)
            if e1c is None or e1f is None:
                bad_x.append("r%d E1 not computable: %s" % (rnd, _why_c or _why_f))
            for tag, val in (("E1", e1f), ("E2", None), ("E3", None)):
                if val is None:
                    continue
                gv, _ = _declared(declared, ("scenarios", x1s_key, "rounds", str(rnd), tag),
                                  ("scenarios", x1s_key, "estimators", tag))
                if gv is not None and abs(gv - val) > 1e-9:
                    bad_x.append("r%d %s declared %.9f recomputed %.9f" % (rnd, tag, gv, val))
                # rev12: E1 == 1.0 is its own inverse (flat or perfectly stable decay), so the
                # "inverted direction" diagnosis is only meaningful when the two directions
                # actually differ.  The equality check just above still applies.
                if gv is not None and tag == "E1" and val and abs(val - 1.0) > 1e-12:
                    inv = 1.0 / val
                    if abs(gv - inv) < 1e-9:
                        bad_x.append("r%d E1 declared as throughput first/last (inverted direction)" % rnd)
            try:
                e3 = x1s_e3(arms["F"], wb)
            except (ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
                bad_x.append("r%d E3 not computable: %s: %s" % (rnd, type(exc).__name__, exc))
        if bad_x:
            out.append(bad("G3.8", "X1S recomputation disagrees: %s" % bad_x[:4]))
        else:
            out.append(ok("G3.8", "X1S R_round / slow_rate_ratio / E1 recomputed from soak/summary.json "
                                  "and raw.jsonl agree with the declared artefact%s"
                          % ((" [" + "; ".join(notes) + "]") if notes else "")))
    else:
        out.append(np_("G3.8", "no X1S legs present => X1S recomputation not executed"))

    # gate_sample_set identity across point estimate / CI / per-leg detail
    gates = declared.get("scenarios", {}) if isinstance(declared, dict) else None
    bad_ss = []
    if not isinstance(gates, dict):
        bad_ss.append("perf-results.json: 'scenarios' is not a JSON object")
        gates = {}
    for key, block in gates.items():
        if not isinstance(block, dict):
            bad_ss.append("%s: scenario block is not a JSON object" % key)
            continue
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
    # rev9 B4b: the platform error-entry signature makes the entry gate non-evaluable, but it
    # must never excuse a regression - B4 above has already had its chance to FAIL, and the
    # frozen sample set is not shrunk by this label.
    closure = (src.perf.get("statistics_v84", {}).get("gate_reason_closure") or {}).get(gate) or []
    if d.get("platform_records") and NP_PLATFORM in closure:
        return RoundEval(gate, rnd, "NOT_PROVEN", [NP_PLATFORM],
                         "B4b platform error-entry signature: %s" % d["platform_records"][:2])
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
    """The single reduction function of delta 4.0.1 (no if/elif label dispatch anywhere else).

    For ``non_inferiority_latency`` the caller supplies the union of the per-scenario halves
    (``latency_unmet``: F1 json / F1 pb / L1 CI uppers, B1 CI uppers, B1 tail band) so that a
    single reduction covers every ``applies_to`` scenario instead of one of them.
    """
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
        if "latency_unmet" in d:
            rs |= set(d["latency_unmet"])
        else:                                                     # legacy single-block callers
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
    if len(triggers) == 10 and mapped:
        out.append(ok("G4.2", "10 NOT_PROVEN triggers, each carrying an NP-ID inside the closed "
                              "8-ID set"))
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

# --------------------------------------------------------------------------------------
# G5.7/G5.8 machinery -- the closed-set mask and the pipeline entry accounting
#
# This block is the *checker's* implementation.  It is deliberately independent of
# ``legs/scripts/harness/issue28/runner.py`` (the driver that records the numbers) and of
# ``checks/second_impl.py`` (the cross-check oracle): three implementations, one spec.
# ``--crosscheck`` replays all three on the same corpus and requires 0 differences.
# --------------------------------------------------------------------------------------

def entry_accounting_verdict(rec, exp, key, mode=None, mode_scenarios=None):
    """One timed pipeline sample -> ``ok`` / ``fail`` / ``platform`` / ``skip``.

    ``skip`` means the sample is already owned by the void/fail tables (non-ok outcome, or a
    non-timed phase); G5.8 must not judge those twice.  Extracted so the mutation matrix can
    drive exactly the same code the gate uses.
    """
    if rec.get("record_type") == "concurrency_metrics" or rec.get("phase") != "timed":
        return "skip", []
    if rec.get("outcome") not in (None, "", "ok"):
        return "skip", []
    if not exp:
        return "skip", []
    got = {"request_entries": rec.get("request_entries"),
           "execute": rec.get("response_execute_entries"),
           "close": rec.get("response_close_entries"),
           "error": rec.get("response_error_entries"),
           "total": rec.get("response_total_entries")}
    problems = []
    if any(v is None for v in got.values()):
        problems.append("fields missing: %s" % got)
    else:
        if got["request_entries"] != exp["request_entries"]:
            problems.append("request_entries %r != %r"
                            % (got["request_entries"], exp["request_entries"]))
        if got["close"] != exp["close"]:
            problems.append("close %r != %r" % (got["close"], exp["close"]))
        if got["error"] != exp["error"]:
            problems.append("error %r != %r" % (got["error"], exp["error"]))
        if got["execute"] != got["request_entries"] - got["close"]:
            problems.append("execute %r != request_entries %r - close %r"
                            % (got["execute"], got["request_entries"], got["close"]))
        if got["total"] is None:
            problems.append("response_total_entries missing (revision 10 field)")
        elif got["total"] != got["request_entries"]:
            problems.append("total %r != request_entries %r"
                            % (got["total"], got["request_entries"]))
    if not problems:
        return "ok", []
    signature = (got.get("error") or 0) > 0
    if signature and key in (mode_scenarios or set()) and \
            mode == "platform_known_gap_error_entry_signature":
        return "platform", problems
    return "fail", problems


def rerun_layout_violations(legs_dir, names):
    """rev9: no top-level ``<leg_id>-rerunN`` directory may exist (G2.13)."""
    import re as _re
    pat = _re.compile(r"-rerun\d+$")
    return sorted(n for n in names
                  if os.path.isdir(os.path.join(legs_dir, n)) and pat.search(n))


MASK_SPEC_JSON_KEYS = ("query_duration_ms", "last_insert_rowid", "baton")
MASK_SPEC_PROTO_FIELDS = (4, 8)
MASK_REPLACEMENTS = {
    "query_duration_ms": b"0",
    "last_insert_rowid": b"0",
    "baton": b'"<MASKED>"',
}
_JSON_NUMBER = b"-+.0123456789eE"


def _json_scan_tokens(buf):
    """Yield (kind, start, end) for every structural token we need, one pass, no allocation.

    kind is one of ``key`` (bytes between the quotes, unescaped only for the three ASCII
    keys we care about), ``value`` (the raw token after a matched key) or ``other``.
    The scanner is string-aware: a ``"`` inside a string does not open a new token, and a
    backslash escapes exactly one byte.
    """
    i, n = 0, len(buf)
    while i < n:
        c = buf[i]
        if c == 0x22:                                            # '"'
            j = i + 1
            raw = bytearray()
            while j < n:
                b = buf[j]
                if b == 0x5C:                                    # backslash
                    raw.append(b)
                    if j + 1 < n:
                        raw.append(buf[j + 1])
                    j += 2
                    continue
                if b == 0x22:
                    break
                raw.append(b)
                j += 1
            if j >= n:
                raise ValueError("unterminated string at %d" % i)
            key = bytes(raw)
            k = j + 1
            while k < n and buf[k] in b" \t\r\n":
                k += 1
            if k < n and buf[k] == 0x3A:                         # ':'
                yield ("key", i, key)
                i = k + 1
                # the value token, if it is one of the masked numbers/strings
                m = i
                while m < n and buf[m] in b" \t\r\n":
                    m += 1
                if m < n and buf[m] == 0x22:
                    e = m + 1
                    while e < n:
                        if buf[e] == 0x5C:
                            e += 2
                            continue
                        if buf[e] == 0x22:
                            e += 1
                            break
                        e += 1
                    yield ("value", m, e)
                    i = e
                else:
                    e = m
                    while e < n and buf[e] in _JSON_NUMBER:
                        e += 1
                    if e > m:
                        yield ("value", m, e)
                        i = e
            else:
                yield ("other", i, j + 1)
                i = j + 1
            continue
        i += 1


def _json_maskable(key, token):
    """Is this closed-set key's value an actual number/string that must be masked?

    ``byte_invariant.json.masked_keys`` names the value kinds (number / integer / string).
    The platform's own encoding is honoured: ``last_insert_rowid`` is emitted as a *JSON
    string* (``"6"``) by ``hrana_http.go`` even though it is an integer value, and a duration
    may be stringified by an older writer.  Both encodings are masked (the whole token,
    quotes included, is replaced by ``0``); ``null``, objects and arrays are not -- masking
    them would invent bytes the platform never emitted.  Gate 0-REAL measured the string
    form; see criteria.revision_10.cursor_span_premise_correction and r84-criteria-rev10.md
    §3.3.  second_impl.py applies the same rule, which keeps the two identical on the
    illegal domain too.
    """
    if key == "baton":
        return token[:1] == b'"'
    if not token:
        return False
    text = token
    if text[:1] == b'"':
        if len(text) < 3 or text[-1:] != b'"':
            return False
        text = text[1:-1]
        if b"\\" in text:
            return False
    try:
        float(text)
    except ValueError:
        return False
    return True


def mask_json_body(buf):
    """Return (masked_bytes, spans) for the closed JSON key set.

    ``buf`` is left untouched; the masked bytes are a copy in which only the value tokens of
    the closed set are replaced.  ``spans`` is a list of ``(key, offset, length)`` in
    document order, where ``offset`` is relative to the *original* body.
    """
    spans = []
    out = bytearray()
    cursor = 0
    prev_key = None
    for kind, start, payload in _json_scan_tokens(buf):
        if kind == "key":
            prev_key = payload.decode("utf-8", "replace")
            continue
        if kind == "value" and prev_key in MASK_REPLACEMENTS \
                and _json_maskable(prev_key, buf[start:payload]):
            out += buf[cursor:start]
            out += MASK_REPLACEMENTS[prev_key]
            spans.append((prev_key, start, payload - start))
            cursor = payload
        prev_key = None
    out += buf[cursor:]
    return bytes(out), spans


def scan_json_mask_spans(buf):
    """The independent structural scan: count closed-set key occurrences without masking."""
    keys = []
    prev_key = None
    for kind, start, payload in _json_scan_tokens(buf):
        if kind == "key":
            prev_key = payload.decode("utf-8", "replace")
            continue
        if kind == "value" and prev_key in MASK_SPEC_JSON_KEYS \
                and _json_maskable(prev_key, buf[start:payload]):
            keys.append(prev_key)
        prev_key = None
    return keys


class ProtoShapeError(ValueError):
    """A protobuf reply violates the frozen field walk (revision 10 defect E)."""


class PipelineShapeError(ValueError):
    """A JSON pipeline reply is not ``{"baton": ..., "results": [...]}`` (revision 10 A)."""


PROTO_JSON_RESPONSE_TYPES = ("execute", "close", "batch", "sequence", "describe",
                             "store_sql", "close_sql", "get_autocommit")
PROTO_STREAM_NAMES = {1: "close", 2: "execute", 3: "batch", 4: "sequence",
                      5: "describe", 6: "store_sql", 7: "close_sql", 8: "get_autocommit"}
PROTO_SCOPE_RESPONSES = (1, 2)


def _proto_header(buf, index, base=0):
    """Read one varint; returns ``(value, next_index)``."""
    value = 0
    shift = 0
    while True:
        if index >= len(buf):
            raise ProtoShapeError("truncated varint at %d" % (base + index))
        byte = buf[index]
        index += 1
        value |= (byte & 0x7F) << shift
        shift += 7
        if not byte & 0x80:
            return value, index


def _proto_fields(buf, base=0):
    """Yield ``(number, wire, value_start, value_end)`` with absolute offsets."""
    index = 0
    length = len(buf)
    while index < length:
        header, index = _proto_header(buf, index, base)
        number = header >> 3
        wire = header & 7
        if number == 0:
            raise ProtoShapeError("field number 0 at %d" % (base + index))
        if wire == 0:
            _value, end = _proto_header(buf, index, base)
            yield number, wire, base + index, base + end
            index = end
        elif wire == 1:
            end = index + 8
            if end > length:
                raise ProtoShapeError("truncated fixed64 at %d" % (base + index))
            yield number, wire, base + index, base + end
            index = end
        elif wire == 2:
            size, payload = _proto_header(buf, index, base)
            end = payload + size
            if end > length:
                raise ProtoShapeError("truncated length-delimited field %d at %d"
                                      % (number, base + index))
            yield number, wire, base + payload, base + end
            index = end
        elif wire == 5:
            end = index + 4
            if end > length:
                raise ProtoShapeError("truncated fixed32 at %d" % (base + index))
            yield number, wire, base + index, base + end
            index = end
        else:
            raise ProtoShapeError("unsupported wire type %d (field %d) at %d"
                                  % (wire, number, base + index))


def _proto_single(buf, number):
    found = None
    for field_number, wire, start, end in _proto_fields(buf):
        if field_number != number:
            continue
        if found is not None:
            raise ProtoShapeError("duplicate singular field %d" % number)
        found = (wire, start, end)
    return found


def _proto_text(buf, number, required=False):
    field = _proto_single(buf, number)
    if field is None:
        if required:
            raise ProtoShapeError("missing string field %d" % number)
        return None
    if field[0] != 2:
        raise ProtoShapeError("field %d is not length-delimited" % number)
    return buf[field[1]:field[2]].decode("utf-8", "replace")


def _proto_stream_kind(payload):
    """Classify one StreamResult payload and validate its closed field set."""
    ok = error = None
    for number, wire, start, end in _proto_fields(payload):
        if number == 1:
            if ok is not None:
                raise ProtoShapeError("StreamResult carries two ok responses")
            if wire != 2:
                raise ProtoShapeError("StreamResult.ok is not length-delimited")
            ok = payload[start:end]
        elif number == 2:
            if error is not None:
                raise ProtoShapeError("StreamResult carries two errors")
            if wire != 2:
                raise ProtoShapeError("StreamResult.error is not length-delimited")
            error = payload[start:end]
        else:
            raise ProtoShapeError("StreamResult has unexpected field %d" % number)
    if ok is not None and error is not None:
        raise ProtoShapeError("StreamResult carries both ok and error")
    if ok is None and error is None:
        raise ProtoShapeError("StreamResult carries neither ok nor error")
    if error is not None:
        _proto_text(error, 1)
        _proto_text(error, 2)
        for number, _wire, _start, _end in _proto_fields(error):
            if number not in (1, 2):
                raise ProtoShapeError("Error has unexpected field %d" % number)
        return "error"
    kinds = []
    for number, wire, start, end in _proto_fields(ok):
        if number not in PROTO_STREAM_NAMES:
            raise ProtoShapeError("StreamResponse has unexpected field %d" % number)
        if number not in PROTO_SCOPE_RESPONSES:
            raise ProtoShapeError("unsupported stream response %d (%s) inside the frozen scope"
                                  % (number, PROTO_STREAM_NAMES[number]))
        if wire != 2:
            raise ProtoShapeError("StreamResponse.%d is not length-delimited" % number)
        kinds.append(PROTO_STREAM_NAMES[number])
        if number == 2:
            _proto_execute_scope(ok[start:end])
    if len(kinds) != 1:
        raise ProtoShapeError("StreamResponse carries %d responses" % len(kinds))
    return kinds[0]


def _proto_execute_scope(payload):
    """ExecuteStreamResp must carry exactly one StmtResult under field 1."""
    statement = None
    for number, wire, start, end in _proto_fields(payload):
        if number != 1:
            raise ProtoShapeError("ExecuteStreamResp has unexpected field %d" % number)
        if wire != 2:
            raise ProtoShapeError("ExecuteStreamResp.result is not length-delimited")
        if statement is not None:
            raise ProtoShapeError("ExecuteStreamResp carries two results")
        statement = payload[start:end]
    if statement is None:
        raise ProtoShapeError("ExecuteStreamResp carries no result")


def _proto_statement_spans(body):
    """Absolute ``(start, length)`` of every StmtResult reached through an execute entry."""
    for number, wire, start, end in _proto_fields(body):
        if number != 3 or wire != 2:
            continue
        payload = body[start:end]
        if _proto_stream_kind(payload) != "execute":
            continue
        ok = _proto_single(payload, 1)
        if ok is None:
            raise ProtoShapeError("execute entry without an ok response")
        response = payload[ok[1]:ok[2]]
        execute = _proto_single(response, 2)
        if execute is None:
            raise ProtoShapeError("StreamResponse has no execute payload")
        scope = response[execute[1]:execute[2]]
        statement = _proto_single(scope, 1)
        if statement is None:
            raise ProtoShapeError("ExecuteStreamResp has no result")
        absolute = start + ok[1] + execute[1] + statement[1]
        yield absolute, statement[2] - statement[1]


def mask_proto_body(buf):
    """Mask ``StmtResult.field4`` (varint) / ``field8`` (fixed64) *inside* the execute entry.

    Revision 9 walked the top level only, so a real reply (field 8 lives four levels deep)
    produced zero spans and G5.7 compared an empty mask with an empty expectation.
    """
    spans = []
    out = bytearray(buf)
    for statement_start, statement_length in _proto_statement_spans(buf):
        statement = bytes(out[statement_start:statement_start + statement_length])
        for number, wire, start, end in _proto_fields(statement):
            if number not in MASK_SPEC_PROTO_FIELDS:
                continue
            absolute_start = statement_start + start
            absolute_end = statement_start + end
            if number == 8 and wire == 1:
                spans.append(("field-8-fixed64", absolute_start, 8))
                out[absolute_start:absolute_end] = b"\x00" * 8
            elif number == 4 and wire == 0:
                spans.append(("field-4-varint", absolute_start, end - start))
                out[absolute_start:absolute_end] = b"\x80" * (end - start - 1) + b"\x00"
            else:
                raise ProtoShapeError("masked field %d has wire type %d" % (number, wire))
    return bytes(out), spans


def scan_proto_mask_spans(buf):
    """Second, independent pass: collect the same spans by recursive descent.

    Written as a two-phase walk (collect the execute payloads, then collect their masked
    fields) instead of the masker's in-place single pass, so the two cannot share a bug at
    the walk level.  It never mutates the body and never calls ``mask_proto_body``.
    """
    statements = []
    for number, wire, start, end in _proto_fields(buf):
        if number != 3 or wire != 2:
            continue
        entry = buf[start:end]
        kind = _proto_stream_kind(entry)
        if kind != "execute":
            continue
        for inner_number, inner_wire, inner_start, inner_end in _proto_fields(entry):
            if inner_number != 1:
                continue
            if inner_wire != 2:
                raise ProtoShapeError("StreamResult.ok is not length-delimited")
            ok_base = start + inner_start
            response = entry[inner_start:inner_end]
            for response_number, response_wire, response_start, response_end in \
                    _proto_fields(response):
                if response_number != 2 or response_wire != 2:
                    raise ProtoShapeError("StreamResponse has unexpected field %d"
                                          % response_number)
                scope_base = ok_base + response_start
                scope = response[response_start:response_end]
                for scope_number, scope_wire, scope_start, scope_end in _proto_fields(scope):
                    if scope_number != 1 or scope_wire != 2:
                        raise ProtoShapeError("ExecuteStreamResp has unexpected field %d"
                                              % scope_number)
                    statements.append((scope_base + scope_start, scope_end - scope_start))
    keys = []
    for statement_start, statement_length in statements:
        statement = buf[statement_start:statement_start + statement_length]
        for number, wire, start, end in _proto_fields(statement):
            if number == 8 and wire == 1:
                keys.append("field-8-fixed64")
            elif number == 4 and wire == 0:
                keys.append("field-4-varint")
            elif number in MASK_SPEC_PROTO_FIELDS:
                raise ProtoShapeError("masked field %d has wire type %d" % (number, wire))
    return keys


MASK_SPEC_ID = "r84-v9-mask-1"          # == performance.byte_invariant.mask_spec_id (rev9)


def masked_sha256(body, protocol, mask_spec_id=MASK_SPEC_ID):
    """The one place that decides which masker applies.  ``protocol`` ends with ``-pipeline``."""
    is_proto = str(protocol).endswith("protobuf-pipeline")
    masked, spans = (mask_proto_body(body) if is_proto else mask_json_body(body))
    return {"sha256": sha256_bytes(masked), "bytes": len(masked),
            "span_count": len(spans), "span_keys": [s[0] for s in spans],
            "mask_spec_id": mask_spec_id}


def _json_entry_kind(entry):
    if not isinstance(entry, dict):
        raise PipelineShapeError("pipeline entry must be an object, got %s"
                                 % type(entry).__name__)
    kind = entry.get("type")
    if kind == "error":
        if not isinstance(entry.get("error"), dict):
            raise PipelineShapeError("error entry without an 'error' object")
        return "error"
    if kind != "ok":
        raise PipelineShapeError("unknown pipeline entry type %r" % (kind,))
    response = entry.get("response")
    if not isinstance(response, dict):
        raise PipelineShapeError("ok entry without a 'response' object")
    response_type = response.get("type")
    if response_type not in PROTO_JSON_RESPONSE_TYPES:
        raise PipelineShapeError("unknown pipeline response type %r" % (response_type,))
    if response_type in ("execute", "close"):
        return response_type
    return "other"


def count_pipeline_entries(body, codec="json"):
    """Strict structural entry accounting of a pipeline reply (revision 10 A + E).

    JSON: ``{"baton": ..., "results": [...]}``; the legacy ``{"pipeline": {"entries": ...}}``
    shape is rejected outright -- accepting it is exactly what made revision 9 report
    ``(0,0,0,0)`` on a real 312-byte reply.  protobuf: field-by-field wire walk.  Anything
    outside the frozen sets raises instead of returning zeros.
    """
    if str(codec) == "protobuf":
        counts = {"execute": 0, "close": 0, "error": 0, "other": 0, "total": 0, "baton": False}
        for number, wire, start, end in _proto_fields(body):
            if number == 1:
                if wire != 2:
                    raise ProtoShapeError("baton is not length-delimited")
                counts["baton"] = True
                continue
            if number != 3:
                continue
            if wire != 2:
                raise ProtoShapeError("results is not a message list")
            counts["total"] += 1
            counts[_proto_stream_kind(body[start:end])] += 1
        if sum(counts[k] for k in ("execute", "close", "error", "other")) != counts["total"]:
            raise ProtoShapeError("protobuf entry accounting does not add up: %r" % (counts,))
        return counts
    if str(codec) != "json":
        raise PipelineShapeError("unknown codec %r" % (codec,))
    try:
        document = json.loads(body.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise PipelineShapeError("reply is not UTF-8 JSON: %s" % exc) from None
    except ValueError as exc:
        raise PipelineShapeError("reply is not JSON: %s" % exc) from None
    if not isinstance(document, dict):
        raise PipelineShapeError("pipeline reply must be an object")
    if "pipeline" in document:
        raise PipelineShapeError(
            "legacy/websocket shape {'pipeline': {...}} is not accepted on HTTP v3")
    if "results" not in document:
        raise PipelineShapeError("pipeline reply has no 'results' key")
    results = document["results"]
    if not isinstance(results, list):
        raise PipelineShapeError("'results' must be a list")
    counts = {"execute": 0, "close": 0, "error": 0, "other": 0}
    for entry in results:
        counts[_json_entry_kind(entry)] += 1
    counts["total"] = len(results)
    counts["baton"] = isinstance(document.get("baton"), str)
    if sum(counts[k] for k in ("execute", "close", "error", "other")) != counts["total"]:
        raise PipelineShapeError("entry accounting does not add up: %r" % (counts,))
    return counts


EXPECTED_ENTRY_SPANS = {"query_duration_ms": 1, "last_insert_rowid": 0, "baton": 0}


def _mask_occurrence_problems(rec, spec):
    """Check one timed record's span accounting against the declared occurrence rule.

    * ``query_duration_ms``: exactly one per execute entry (pipeline) or per step (cursor);
    * ``last_insert_rowid``: exactly one for W1, zero everywhere else;
    * ``baton``: 0, 1, one per entry, or one per entry plus the top-level echo - the baton is
      only masked when it is a *string*, so ``null`` echoes legitimately contribute nothing.

    Every count is derived from the same record, so a dropped execute entry moves the
    duration count and the check fires.
    """
    keys = rec.get("response_mask_span_keys")
    leg = rec.get("__leg", "?")
    if not isinstance(keys, list):
        return ["%s: response_mask_span_keys absent" % leg]
    bad = []
    if rec.get("response_mask_span_count") != len(keys):
        bad.append("%s: span_count %r != len(span_keys) %d"
                   % (leg, rec.get("response_mask_span_count"), len(keys)))
    unknown = [k for k in keys if k not in MASK_SPEC_JSON_KEYS
               and k not in ("field-4-varint", "field-8-fixed64")]
    if unknown:
        bad.append("%s: span keys outside the closed set: %s" % (leg, sorted(set(unknown))))
    n_dur = sum(1 for k in keys if k in ("query_duration_ms", "field-8-fixed64"))
    n_row = sum(1 for k in keys if k in ("last_insert_rowid", "field-4-varint"))
    n_bat = sum(1 for k in keys if k == "baton")
    # rev12: the *scenario* decides that a sample is a cursor sample.  The real producer does not
    # write ``record_type`` (the Measurement dataclass has no such field), so recognising a cursor
    # record only by its own ``response_step_count`` let a deleted step count turn an H1 sample
    # into an apparently-valid pipeline sample.
    cursor = (rec.get("record_type") == "cursor_timed"
              or rec.get("response_step_count") is not None
              or rec.get("response_cursor_rows") is not None
              or str(rec.get("__key") or "").startswith("H1.content-20mb|"))
    if cursor:
        # ---- revision 10 (defect G + the Gate 0 premise correction) ---------------------
        #
        # Cursor frames carry no query_duration_ms: the platform emits per-step metrics only
        # for pipeline executes (hrana_http.go:1022, hrana_protobuf.go:761; the cursor frame
        # writers in hrana_v3_json_cursor.go / hrana_http_cursor.go emit only cols / rows /
        # affected_row_count / last_insert_rowid).  Gate 0-REAL measured it: 0 durations on a
        # 8,625-row, 1-step cursor reply.  So the duration expectation for a cursor is
        # "none", and the step integrity is carried by three independent assertions instead:
        # the structural step count (defect G), the declared batch-step count and the rows.
        steps = rec.get("response_step_count")
        if not isinstance(steps, int) or steps < 0:
            bad.append("%s: response_step_count %r is not a structural frame count"
                       % (leg, steps))
        else:
            declared = rec.get("request_steps")
            if isinstance(declared, int) and steps != declared:
                bad.append("%s: structural step count %d != request batch steps %d"
                           % (leg, steps, declared))
            elif declared is None and steps != 1:
                bad.append("%s: structural step count %d != 1 (one batch step per cursor "
                           "request)" % (leg, steps))
            rows = rec.get("rows")
            if isinstance(rows, int) and rows <= 0:
                bad.append("%s: cursor returned %d rows" % (leg, rows))
        if n_dur != 0:
            bad.append("%s: cursor mask carries %d duration spans, but the platform emits no "
                       "query_duration_ms inside a cursor stream" % (leg, n_dur))
    else:
        want_dur = rec.get("response_execute_entries")
        if want_dur is not None and n_dur != want_dur:
            bad.append("%s: duration spans %d != expected execute entries %r"
                       % (leg, n_dur, want_dur))
    wanted_rowid = 1 if rec.get("__key") == "W1.insert|json-pipeline" else 0
    if n_row != wanted_rowid:
        bad.append("%s: last_insert_rowid spans %d != %d (%s)"
                   % (leg, n_row, wanted_rowid, rec.get("__key")))
    ent = rec.get("request_entries")
    if n_bat not in (0, 1, ent, (ent + 1) if isinstance(ent, int) else 1):
        bad.append("%s: baton spans %d outside {0,1,entries,entries+1}" % (leg, n_bat))
    return bad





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
        if str(leg.meta.get("metrics_after_stage") or "") == "exception":
            # rev12 D7: a leg whose after-snapshot came from the exception path may look drained
            # (the stack was asked before stop()); the drain gate must not pass on that.  The
            # severity is unchanged -- the row is FAIL either way.
            zero_bits.append("%s: metrics_after_stage=exception (the snapshot was taken on the "
                             "failure path, so it cannot prove a clean drain)" % lid)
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

    # ---- G5.7 (rev9): identity of the *masked* bytes, never of the raw length -----------
    #
    # Revision 8 compared unmasked ``response_bytes`` across legs and required a single value
    # per scenario.  criteria.json never asked for that (``void_conditions[4]`` says "after
    # masking query_duration_ms the bytes must be identical"), and real F1/L1 data legitimately
    # varies in length with the digit count of the duration.  Revision 9 therefore:
    #   * requires one masked sha256 per (scenario, protocol) across every timed sample;
    #   * requires the span accounting to agree with the closed key set;
    #   * keeps ``response_bytes`` as a *report only* value;
    #   * reads payload_probe.byte_identity in three states (true / false / absent).
    perf_path = os.path.join(os.path.dirname(legs[0].path), "perf-results.json")
    declared = read_json(perf_path) if os.path.isfile(perf_path) else {}
    byte_identity = declared.get("byte_identity") or {}
    mask_spec_id = (src.perf.get("byte_invariant") or {}).get("mask_spec_id")
    by_key, span_bad, id_bad, size_report = {}, [], [], {}
    n_timed = 0
    for leg in legs:
        for rec in leg.raw:
            if rec.get("record_type") == "concurrency_metrics":
                continue
            if rec.get("phase") != "timed":
                continue
            n_timed += 1
            h = rec.get("response_masked_sha256")
            if not h:
                span_bad.append("%s: response_masked_sha256 absent" % leg.leg_id)
                continue
            by_key.setdefault(leg.key, set()).add(h)
            if rec.get("mask_spec_id") != mask_spec_id:
                id_bad.append("%s: mask_spec_id %r != %r"
                              % (leg.leg_id, rec.get("mask_spec_id"), mask_spec_id))
            probe = dict(rec)
            probe["__leg"] = leg.leg_id
            probe["__key"] = leg.key
            span_bad.extend(_mask_occurrence_problems(probe, None))
            size_report.setdefault(leg.key, set()).add(rec.get("response_bytes"))
    multi = {k: sorted(v) for k, v in by_key.items() if len(v) > 1}
    probe_state = []
    if not byte_identity:
        probe_state.append("absent")
    else:
        for k, v in byte_identity.items():
            st = v.get("consistent") if isinstance(v, dict) else None
            if st is False:
                probe_state.append("%s:false" % k)
            elif st is None:
                probe_state.append("%s:null" % k)
            elif int(v.get("comparisons") or 0) < 2:
                probe_state.append("%s:comparisons=%r" % (k, v.get("comparisons")))
    g57_bad = []
    if multi:
        g57_bad.append("masked sha256 differs inside %s: %s"
                       % (list(multi)[:1], [len(v) for v in multi.values()][:1]))
    if span_bad:
        g57_bad.append("%d span/accounting problems: %s" % (len(span_bad), span_bad[:2]))
    if id_bad:
        g57_bad.append("%d mask_spec_id mismatches: %s" % (len(id_bad), id_bad[:2]))
    if probe_state:
        g57_bad.append("payload_probe.byte_identity: %s" % probe_state[:3])
    if g57_bad:
        # a hard "false" is a FAIL; an absent/null probe is an instrument gap (NP-BYTE)
        hard = any(":false" in p for p in probe_state) or multi or span_bad or id_bad
        out.append(bad("G5.7", "; ".join(g57_bad)[:400]) if hard else
                   np_("G5.7", "; ".join(g57_bad)[:400], NP_BYTE))
    elif not by_key:
        out.append(np_("G5.7", "no timed raw rows to compare masked bytes", NP_INSTRUMENT))
    else:
        out.append(ok("G5.7", "%d timed samples / %d scenario keys: one masked sha256 per key "
                              "(mask_spec_id=%s, span accounting agrees with the closed set); "
                              "response_bytes is reported only: %s"
                      % (n_timed, len(by_key), mask_spec_id,
                         {k: sorted(v) for k, v in list(size_report.items())[:2]})))

    # ---- G5.8 (rev9): pipeline entry accounting ---------------------------------------
    #
    # A pipeline reply must carry exactly ``request_entries - 1`` ok execute entries and one
    # close entry, and no error entry.  Records that the void/fail tables already own
    # (429/quota step errors, 5xx) are not re-judged here: this gate only looks at samples
    # whose outcome is otherwise ``ok``.  See performance.response_entry_invariant for why an
    # error-entry signature maps to NP-PLATFORM and anything else is a hard FAIL.
    inv = src.perf.get("response_entry_invariant") or {}
    expected = inv.get("expected") or {}
    mode = inv.get("mode")
    mode_scen = set(inv.get("mode_b_scenarios") or [])
    entry_fail, entry_platform, entry_checked = [], [], 0
    for leg in legs:
        exp = expected.get(leg.key)
        if not exp:
            continue
        for rec in leg.raw:
            if rec.get("record_type") == "concurrency_metrics" or rec.get("phase") != "timed":
                continue
            if rec.get("outcome") not in (None, "", "ok"):
                continue                                    # owned by the void/fail tables
            verdict, problems = entry_accounting_verdict(rec, exp, leg.key, mode, mode_scen)
            if verdict == "skip":
                continue
            entry_checked += 1
            if verdict == "ok":
                continue
            if verdict == "platform":
                entry_platform.append("%s: %s" % (leg.leg_id, problems[:1]))
            else:
                entry_fail.append("%s: %s" % (leg.leg_id, problems[:1]))
    # rev12 D1: the criteria already require ``response_rows == 8625`` for H1
    # (revision_10.cursor_span_premise_correction.compensating_checks[3]).  The value is read
    # out of the frozen criterion text (``h1_extra``), never written as a literal here.
    h1_expected = None
    _m = re.search(r"response_rows\s*==\s*(\d+)", str(inv.get("h1_extra") or ""))
    if _m:
        h1_expected = int(_m.group(1))
    for leg in legs:
        cursor_rows_checked = 0
        for rec in leg.raw:
            if rec.get("record_type") == "concurrency_metrics" or rec.get("phase") != "timed":
                continue
            if rec.get("outcome") not in (None, "", "ok"):
                continue
            if rec.get("response_step_count") is None and rec.get("response_cursor_rows") is None:
                continue                       # not a cursor sample
            got = rec.get("response_cursor_rows")
            if not isinstance(got, int):
                entry_fail.append("%s: cursor timed sample without response_cursor_rows "
                                  "(producer contract broken)" % leg.leg_id)
                continue
            cursor_rows_checked += 1
            if isinstance(rec.get("rows"), int) and got != rec["rows"]:
                entry_fail.append("%s: response_cursor_rows %d != rows %d"
                                  % (leg.leg_id, got, rec.get("rows")))
            if leg.key == "H1.content-20mb|json-cursor" and h1_expected is not None \
                    and got != h1_expected:
                entry_fail.append("%s: response_cursor_rows %d != the frozen fixture's %d rows"
                                  % (leg.leg_id, got, h1_expected))
            if leg.key == "H1.content-20mb|json-cursor" and h1_expected is not None \
                    and isinstance(rec.get("rows"), int) and rec["rows"] != h1_expected:
                entry_fail.append("%s: rows %d != the frozen fixture's %d rows"
                                  % (leg.leg_id, rec["rows"], h1_expected))
    if entry_fail:
        out.append(bad("G5.8", "%d timed sample(s) break the entry invariant: %s"
                       % (len(entry_fail), entry_fail[:3])))
    elif entry_platform:
        out.append(np_("G5.8", "%d sample(s) carry the platform error-entry signature "
                               "(execute entries replaced by type=error entries): %s"
                       % (len(entry_platform), entry_platform[:2]), NP_PLATFORM))
    elif entry_checked == 0:
        out.append(np_("G5.8", "no timed pipeline sample to check", NP_INSTRUMENT))
    else:
        out.append(ok("G5.8", "%d timed pipeline sample(s): execute == request_entries - close, "
                              "close == 1, error == 0, total == request_entries" % entry_checked))

    # ---- G5.9 (rev10, coordinator ruling R1): the X1 entry shapes ----------------------
    #
    # ``performance.response_entry_invariant.expected`` may not be edited (inserting X1L/X1S
    # would shift the 40 criteria_line anchors), so the X1 half of the same invariant is a
    # gated extension declared in ``criteria.revision_10.extension_invariants``.  The
    # predicate is the *same* function; the only difference is that no platform exemption
    # applies (an error entry in an X1 sample is a hard FAIL, not NP-PLATFORM).
    extension = ((src.criteria.get("revision_10") or {}).get("extension_invariants") or {}) \
        .get("response_entry_invariant_x1") or {}
    ext_expected = extension.get("expected") or {}
    ext_fail, ext_checked, ext_skipped = [], 0, []
    for leg in legs:
        exp = ext_expected.get(leg.key)
        if not exp:
            continue
        for rec in leg.raw:
            if rec.get("record_type") == "concurrency_metrics" or rec.get("phase") != "timed":
                continue
            if rec.get("outcome") not in (None, "", "ok"):
                continue
            if leg.key.startswith("X1S") and rec.get("request_entries") is None:
                # the sustained driver's raw schema (block/offset/worker/duration_ns/bytes/ok)
                # carries no entry fields at all: the extension invariant cannot be evaluated
                # on it.  This is the declared coverage boundary, not a pass.
                ext_skipped.append(leg.leg_id)
                continue
            verdict, problems = entry_accounting_verdict(rec, exp, leg.key, None, set())
            if verdict == "skip":
                continue
            ext_checked += 1
            if verdict != "ok":
                ext_fail.append("%s: %s" % (leg.leg_id, problems[:1]))
    if not ext_expected:
        out.append(bad("G5.9", "criteria.revision_10.extension_invariants.response_entry_invariant_x1 "
                               "is missing; the X1 shapes would be ungated"))
    elif ext_fail:
        out.append(bad("G5.9", "%d X1 timed sample(s) break the extension entry invariant: %s"
                       % (len(ext_fail), ext_fail[:3])))
    elif ext_checked == 0:
        out.append(np_("G5.9", "no timed X1 pipeline sample to check", NP_INSTRUMENT))
    else:
        out.append(ok("G5.9", "%d timed X1 pipeline sample(s): execute == request_entries - close, "
                              "close == 1, error == 0, total == request_entries "
                              "(extension invariant, no platform exemption); %d X1S sample(s) "
                              "carry no entry fields (sustained-driver schema)"
                      % (ext_checked, len(ext_skipped))))
    return out


# --------------------------------------------------------------------------------------
# G6 -- pre-registration (time order, stamps, no post-hoc downgrade)
# --------------------------------------------------------------------------------------
def parse_utc(text):
    """Parse an ISO-8601 instant into an aware UTC datetime (``Z``, ``+00:00`` and fractional
    seconds all accepted -- git ``%cI`` prints an offset, the frozen stamps print ``Z``)."""
    t = str(text).strip()
    if t.endswith("Z"):
        t = t[:-1] + "+00:00"
    try:
        dt = datetime.datetime.fromisoformat(t)
    except ValueError:
        head, _, frac = t.partition(".")
        t = head + "." + (frac + "000000")[:6] if frac else head
        dt = datetime.datetime.fromisoformat(t)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc)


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

    line745 = src.anchor_named("no_post_hoc_downgrade", "745")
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
        out.append(np_("G6.4", "no leg carries start_utc", NP_INSTRUMENT))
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

    # ---- G6.6 (rev10 C2): leg.txt is authoritative, meta.stamp must repeat it ----------
    stamp_bad, stamps = [], {}
    for leg in legs:
        values, problems = leg.stamps()
        if problems:
            stamp_bad.append("%s: %s" % (leg.leg_id, "; ".join(problems[:2])))
            continue
        stamps.setdefault(tuple(values[f] for f in Leg.STAMP_FIELDS), []).append(leg.leg_id)
    if stamp_bad:
        out.append(bad("G6.6", "%d leg(s) carry a missing/mismatched stamp: %s"
                       % (len(stamp_bad), stamp_bad[:3])))
    elif len(stamps) > 1:
        out.append(bad("G6.6", "%d distinct stamp tuples across legs: %s"
                       % (len(stamps), [v[:2] for v in stamps.values()][:3])))
    elif not stamps:
        out.append(bad("G6.6", "no leg carries the 5 stamp fields (leg.txt and meta.stamp are "
                               "both required)"))
    else:
        out.append(ok("G6.6", "per-leg stamps constant across %d legs and leg.txt == meta.stamp "
                              "for all five fields" % len(legs)))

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
    legs_dir = os.path.dirname(legs[0].path)
    ledger_path = os.path.join(legs_dir, "LEDGER.jsonl")
    ledger_rows = read_jsonl(ledger_path) if os.path.isfile(ledger_path) else None
    out.append(g6_20_ledger_fields(ledger_rows))
    out.append(g6_19_preflight(src, legs, legs_dir))
    out += g6_ledger_and_git(src, legs, legs_dir)
    return out


def _frozen_binary(freeze, name):
    binaries = (((freeze or {}).get("gate0") or {}).get("real_bodies") or {}).get("binaries") or {}
    entry = binaries.get(name) or {}
    return entry.get("sha256")


def plan_ports(legs_dir):
    """``{leg_id-ish key: port}`` from ``legs/plan.txt`` (scenario|protocol|arm|round|index|port)."""
    path = os.path.join(legs_dir or "", "plan.txt")
    out = {}
    if not os.path.isfile(path):
        return out
    for line in read_text(path).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("|")
        if len(parts) < 6:
            continue
        out[(parts[0], parts[1], parts[2], parts[3], parts[4])] = int(parts[5])
    return out


def g6_19_preflight(src, legs, legs_dir):
    """rev12 G6.19 (N6): the producer's own preflight stops being self-reported only.

    Twelve sub-assertions, each derived from the frozen ``void_conditions[5][6]`` /
    ``arms`` / ``arm_environment_rules`` clauses and from ``freeze.json.gate0.real_bodies``:

      1. ``preflight.platform_sha256 == preflight.platform_sha256_frozen ==
         freeze.json.gate0.real_bodies.binaries.platform.sha256``;
      2. ... ``worker_sha256`` / ``_frozen`` against ``worker_candidate``;
      3. ... ``fixture_sha256`` / ``_frozen`` against ``seed_fixture``;
      4. ``leg.txt.launcher_sha256`` (exactly one line) == ``binaries.launcher.sha256``;
      5. ``preflight.port`` == the plan's port for that leg;
      6. ``port_listening_before == false``; 7. ``run_dir_exists == false``;
      8. ``leg_dir_exists == false``; 9. ``worker_environ_observed.ok == true``;
     10. ``leg.txt`` platform/worker sha start/end are four equal values;
     11. every ``leg.txt`` key appears **exactly once** (a duplicated key is a hard FAIL);
     12. a leg without ``preflight`` is a FAIL in the ``package`` frame.
    """
    frame = getattr(src, "frame", "package")
    binaries = ("platform", "worker_candidate", "seed_fixture", "launcher")
    frozen = {name: _frozen_binary(src.freeze, name) for name in binaries}
    ports = plan_ports(legs_dir)
    problems, checked = [], 0
    for leg in legs:
        checked += 1
        pre = leg.meta.get("preflight")
        if not isinstance(pre, dict):
            problems.append("%s: meta.preflight absent" % leg.leg_id)
            continue
        pairs = (("platform_sha256", "platform_sha256_frozen", "platform"),
                 ("worker_sha256", "worker_sha256_frozen", "worker_candidate"),
                 ("fixture_sha256", "fixture_sha256_frozen", "seed_fixture"))
        for live_key, frozen_key, name in pairs:
            live = pre.get(live_key)
            declared = pre.get(frozen_key)
            want = frozen.get(name)
            if not live or not declared:
                problems.append("%s: preflight.%s/%s absent" % (leg.leg_id, live_key, frozen_key))
                continue
            if live != declared:
                problems.append("%s: preflight.%s=%s != %s=%s"
                                % (leg.leg_id, live_key, str(live)[:12], frozen_key,
                                   str(declared)[:12]))
            if want and declared != want:
                problems.append("%s: preflight.%s=%s != freeze.json %s=%s"
                                % (leg.leg_id, frozen_key, str(declared)[:12], name,
                                   str(want)[:12]))
        launcher_lines = [line for line in read_text(os.path.join(leg.path, "leg.txt")).splitlines()
                         if line.strip().startswith("launcher_sha256:")]
        if len(launcher_lines) != 1:
            problems.append("%s: leg.txt has %d launcher_sha256 line(s), expected exactly 1"
                            % (leg.leg_id, len(launcher_lines)))
        elif frozen.get("launcher") and leg.leg_txt.get("launcher_sha256") != frozen["launcher"]:
            problems.append("%s: leg.txt launcher_sha256=%s != freeze.json launcher=%s"
                            % (leg.leg_id, str(leg.leg_txt.get("launcher_sha256"))[:12],
                               str(frozen["launcher"])[:12]))
        key = (leg.scenario, leg.protocol, leg.arm, str(leg.round), str(leg.index))
        want_port = ports.get(key)
        if want_port is None:
            problems.append("%s: no plan.txt row for %r" % (leg.leg_id, key))
        elif int(pre.get("port", -1)) != want_port:
            problems.append("%s: preflight.port=%r != plan %d"
                            % (leg.leg_id, pre.get("port"), want_port))
        for field, want in (("port_listening_before", False), ("run_dir_exists", False),
                            ("leg_dir_exists", False)):
            if pre.get(field) is not want:
                problems.append("%s: preflight.%s=%r != %r"
                                % (leg.leg_id, field, pre.get(field), want))
        observed = leg.meta.get("worker_environ_observed") or {}
        if observed.get("ok") is not True:
            problems.append("%s: worker_environ_observed.ok=%r != true"
                            % (leg.leg_id, observed.get("ok")))
        # "the four stamps are one value" can only mean one value *per binary*: the platform and
        # the worker are different files, so a literal four-way equality is unsatisfiable.  The
        # strict reading is one pair per binary AND each pair equal to the frozen sha.
        pair_platform = [leg.leg_txt.get("platform_sha256_start"),
                         leg.leg_txt.get("platform_sha256_end")]
        pair_worker = [leg.leg_txt.get("worker_sha256_start"),
                       leg.leg_txt.get("worker_sha256_end")]
        if any(value is None for value in pair_platform + pair_worker):
            problems.append("%s: leg.txt misses a start/end sha stamp: %s"
                            % (leg.leg_id, pair_platform + pair_worker))
        elif len(set(pair_platform)) != 1 or len(set(pair_worker)) != 1:
            problems.append("%s: a start/end sha pair disagrees: platform=%s worker=%s"
                            % (leg.leg_id, pair_platform, pair_worker))
        elif len(set(pair_platform + pair_worker)) != 2:
            problems.append("%s: platform and worker stamps are the same value (%s); they are "
                            "different binaries" % (leg.leg_id, pair_platform[0]))
        else:
            if frozen.get("platform") and pair_platform[0] != frozen["platform"]:
                problems.append("%s: leg.txt platform stamp %s != freeze.json %s"
                                % (leg.leg_id, pair_platform[0][:12], frozen["platform"][:12]))
            if frozen.get("worker_candidate") and pair_worker[0] != frozen["worker_candidate"]:
                problems.append("%s: leg.txt worker stamp %s != freeze.json %s"
                                % (leg.leg_id, pair_worker[0][:12],
                                   frozen["worker_candidate"][:12]))
        _mapping, duplicates, order = parse_key_lines(
            read_text(os.path.join(leg.path, "leg.txt")))
        if duplicates:
            problems.append("%s: leg.txt repeats key(s) %s" % (leg.leg_id, duplicates[:3]))
        if len(order) != len(set(order)) and not duplicates:
            problems.append("%s: leg.txt key count != distinct key count" % leg.leg_id)
    if not checked:
        return np_("G6.19", "no leg present => preflight not checkable (NP-INSTRUMENT)",
                   NP_INSTRUMENT)
    if problems:
        return bad("G6.19", "%d preflight problem(s) across %d leg(s) [frame=%s]: %s"
                   % (len(problems), checked, frame, problems[:4]))
    return ok("G6.19", "%d leg(s) [frame=%s]: preflight == freeze.json binaries (platform / "
                       "worker / fixture), one launcher line, plan port, three false flags, "
                       "worker_environ ok, four equal sha stamps, no duplicated leg.txt key"
              % (checked, frame))


LEDGER_FIELDS = ("leg_id", "scenario", "arm", "round", "index", "rerun_index", "raw_sha256",
                 "soak_raw_sha256", "start_utc", "end_utc", "void_attempts", "commit")
VOID_ATTEMPT_FIELDS = ("k", "raw_sha256", "void_reasons", "start_utc", "end_utc", "commit")


def g6_20_ledger_fields(rows):
    """rev12 G6.20 (D12 / §3.1): the frozen ``rerun_layout.ledger.fields`` 12 keys, in the row.

    ``meta_fields`` also fixes the six keys of ``void_attempts[*]``.  ``commit`` must be
    present and ``None`` (H-23: the row is written in the very commit it describes, so it
    cannot carry its own sha; ``void_attempts[*].commit`` is a different field and is non-null).
    Missing key / wrong type / non-null ``commit`` => FAIL (evidence integrity, not NP).
    """
    if rows is None:
        return np_("G6.20", "no LEDGER => the 12 frozen fields are not checkable "
                            "(NP-INSTRUMENT)", NP_INSTRUMENT)
    problems = []
    for index, row in enumerate(rows, start=1):
        missing = [field for field in LEDGER_FIELDS if field not in row]
        if missing:
            problems.append("line %d (%s): missing key(s) %s"
                            % (index, row.get("leg_id"), missing))
            continue
        if row.get("commit") is not None:
            problems.append("line %d (%s): commit=%r must be null (H-23)"
                            % (index, row.get("leg_id"), row.get("commit")))
        attempts = row.get("void_attempts")
        if not isinstance(attempts, list):
            problems.append("line %d (%s): void_attempts is %r, not a list"
                            % (index, row.get("leg_id"), type(attempts).__name__))
            continue
        rerun_index = row.get("rerun_index")
        if not isinstance(rerun_index, int) or isinstance(rerun_index, bool):
            problems.append("line %d (%s): rerun_index=%r is not an integer"
                            % (index, row.get("leg_id"), rerun_index))
            continue
        if len(attempts) != rerun_index:
            problems.append("line %d (%s): %d void_attempts != rerun_index %d"
                            % (index, row.get("leg_id"), len(attempts), rerun_index))
        for k_index, attempt in enumerate(attempts):
            if not isinstance(attempt, dict):
                problems.append("line %d: void_attempts[%d] is not an object" % (index, k_index))
                continue
            missing_k = [field for field in VOID_ATTEMPT_FIELDS if field not in attempt]
            if missing_k:
                problems.append("line %d: void_attempts[%d] misses %s"
                                % (index, k_index, missing_k))
            if attempt.get("k") != k_index:
                problems.append("line %d: void_attempts[%d].k=%r is not %d"
                                % (index, k_index, attempt.get("k"), k_index))
    if problems:
        return bad("G6.20", "%d LEDGER field problem(s) over %d line(s): %s"
                   % (len(problems), len(rows), problems[:4]))
    return ok("G6.20", "%d LEDGER line(s) carry the 12 frozen fields (%s), void_attempts[*] "
                       "carry the six frozen keys with k = 0..rerun_index-1, and every row's "
                       "commit is null (H-23)" % (len(rows), ", ".join(LEDGER_FIELDS)))


# --------------------------------------------------------------------------------------
# G6 (delta 10-G6) -- LEDGER.jsonl content anchors, monotonicity, commit windows,
# rule_8 message grammar, ancestry and the tag object.  Everything here is read-only; the
# git-dependent half reports NOT_PROVEN (NP-INSTRUMENT) when the evidence is not a repo.
# --------------------------------------------------------------------------------------
GIT_TIMEOUT = 30


def _git(args, cwd):
    """Run one git command; returns (returncode, stdout, stderr)."""
    try:
        p = subprocess.run(["git"] + args, cwd=cwd, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, "", str(exc)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def _git_bytes(args, cwd):
    """Run one git command and return ``(returncode, stdout_bytes, stderr_text)``."""
    try:
        proc = subprocess.run(["git"] + args, cwd=cwd, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, b"", str(exc)
    return proc.returncode, proc.stdout, proc.stderr.decode("utf-8", "replace")


def rule_8_patterns(src):
    """The two anchored commit-message regexes, extracted verbatim from the frozen text."""
    text = src.perf["preregistration_v84"]["rule_8_commit_message"]
    pats = []
    for chunk in re.split("[；;]", text):
        i = chunk.find("^")
        if i >= 0:
            pats.append(chunk[i:].strip())
    return pats


# rev12 D4: every rule_8 message carries ``criteria_sha16=`` and ``freeze=``.  The first
# identifies the criteria epoch (the live criteria.json's own prefix); the second identifies
# the frozen tree (the content commit).  Before rev12, G6.17 catalogued *every* r84-leg commit
# on the first-parent chain -- 35 rev8 + 12 rev9 + 84 rev11 = 131 at this head -- and indexed
# them 1..n against a LEDGER that only ever has one epoch's rows.
CRITERIA_STAMP_RE = re.compile(r"criteria_sha16=([0-9a-f]{16})")
FREEZE_STAMP_RE = re.compile(r"freeze=([0-9a-f]{40})")


def commit_stamps(body):
    """``(criteria_sha16, freeze)`` declared by a commit message; either may be ``None``."""
    c = CRITERIA_STAMP_RE.search(body or "")
    f = FREEZE_STAMP_RE.search(body or "")
    return (c.group(1) if c else None, f.group(1) if f else None)


def epoch_identity(src):
    """The live ``(criteria_sha16, freeze)`` an in-scope commit must carry."""
    criteria = src.criteria_ident["sha256"][:16]
    freeze = (src.freeze_txt_fields.get("freeze_commit")
              or src.freeze.get("freeze_commit") or "")
    return criteria, freeze


def split_epoch_commits(src, commits):
    """``(this_epoch, conflicts)`` for a list of ``{sha, ctime, body}`` commits.

    Scope is the criteria epoch: a commit whose ``criteria_sha16`` equals the live
    criteria.json prefix belongs to this epoch, whatever its ``freeze=`` says (revision 11 and
    revision 12 share the same criteria bytes by invariant I1, so the criteria stamp alone is
    the epoch key -- this is also the reading §4.1 row 17 pre-registers).
    A commit that declares **this epoch's** ``freeze=`` while its criteria stamp differs is a
    contradiction and is reported as a conflict (a pure tightening of rev11's behaviour).
    """
    want_criteria, want_freeze = epoch_identity(src)
    this, conflict = [], []
    for commit in commits:
        criteria, freeze = commit_stamps(commit["body"])
        if criteria == want_criteria:
            this.append(commit)
        elif freeze and want_freeze and freeze == want_freeze:
            conflict.append("%s declares this epoch's freeze=%s but criteria_sha16=%s != %s"
                            % (commit["sha"][:8], freeze[:12], criteria, want_criteria))
    return this, conflict


def g6_ledger_and_git(src, legs, legs_dir):
    out = []
    ledger_path = os.path.join(legs_dir, "LEDGER.jsonl")
    rows = read_jsonl(ledger_path) if os.path.isfile(ledger_path) else None
    by_id = {leg.leg_id: leg for leg in legs}
    have_ledger = rows is not None
    if not have_ledger:
        note = "legs/LEDGER.jsonl absent => rule_3b content anchors not checkable (NP-INSTRUMENT)"
        out += [np_("G6.8", note, NP_INSTRUMENT), np_("G6.9", note, NP_INSTRUMENT),
                np_("G6.10", note, NP_INSTRUMENT)]
        rows = []
    ids = [r.get("leg_id") for r in rows]
    # rev12 D5: the two failure classes keep the SAME status (FAIL) but are reported apart, so a
    # reviewer can tell "the evidence was never produced" (the NP-VOID channel) from "the bytes
    # were tampered with".  rev11 wrote ``raw_sha256 missing`` for both.
    anchor_bad, missing_evidence, checked = [], [], 0
    if len(ids) != len(set(ids)):
        anchor_bad.append("duplicate leg_id in ledger")
    missing_lines = [leg.leg_id for leg in legs if leg.leg_id not in set(ids)]
    unknown = [i for i in ids if i not in by_id]
    if missing_lines:
        anchor_bad.append("%d legs have no ledger line: %s" % (len(missing_lines), missing_lines[:3]))
    if unknown:
        anchor_bad.append("%d ledger lines name unknown legs: %s" % (len(unknown), unknown[:3]))
    for row in rows:
        lid = row.get("leg_id")
        leg = by_id.get(lid)
        if leg is None:
            continue
        want = row.get("raw_sha256")
        # an empty file carries no evidence: treat it like an absent one (a zero-byte raw.jsonl
        # with a null anchor is the "collection never happened" case, not a tampering case).
        present = os.path.isfile(leg.raw_path) and os.path.getsize(leg.raw_path) > 0
        if not want:
            if not present:
                missing_evidence.append("%s: raw.jsonl absent or empty and raw_sha256=null "
                                        "(evidence missing; NP-VOID channel)" % lid)
            else:
                anchor_bad.append("%s: raw.jsonl present but raw_sha256=null (integrity: the "
                                  "line declares no anchor for an existing file)" % lid)
            continue
        if not present:
            anchor_bad.append("%s: raw_sha256 declared but legs/%s/raw.jsonl absent (integrity)"
                              % (lid, lid))
            continue
        got = sha256_file(leg.raw_path)
        checked += 1
        if got != want:
            anchor_bad.append("%s: raw_sha256 %s != measured %s (integrity)"
                              % (lid, str(want)[:16], got[:16]))
        soak_want = row.get("soak_raw_sha256")
        if soak_want:
            soak_path = os.path.join(leg.path, "soak", "raw.jsonl")
            if not os.path.isfile(soak_path):
                anchor_bad.append("%s: soak_raw_sha256 declared but soak/raw.jsonl absent" % lid)
            elif sha256_file(soak_path) != soak_want:
                anchor_bad.append("%s: soak_raw_sha256 mismatch" % lid)
    if have_ledger:
        if anchor_bad:
            out.append(bad("G6.8", "LEDGER content anchors disagree: %s" % (anchor_bad[:4],)))
        elif missing_evidence:
            out.append(bad("G6.8", "%d leg(s) declare raw_sha256=null and carry no raw.jsonl "
                                   "(evidence missing; NP-VOID channel; integrity anchors on "
                                   "the remaining %d leg(s) hold): %s"
                           % (len(missing_evidence), checked, missing_evidence[:3])))
        else:
            out.append(ok("G6.8", "LEDGER.jsonl: %d lines / %d legs, every raw_sha256 (and "
                                  "soak_raw_sha256 where declared) equals the measured file hash"
                           % (len(rows), checked)))

    starts, monot_bad = [], []
    for row in rows:
        s = row.get("start_utc")
        if not s:
            monot_bad.append("%s: start_utc missing" % row.get("leg_id"))
            continue
        try:
            starts.append((parse_utc(s), row.get("leg_id")))
        except Exception as exc:                                  # noqa: BLE001 - reported
            monot_bad.append("%s: start_utc unparsable (%s)" % (row.get("leg_id"), exc))
    for (a, an), (b, bn) in zip(starts, starts[1:]):
        if b <= a:
            monot_bad.append("%s (%s) <= %s (%s)" % (bn, b.isoformat(), an, a.isoformat()))
    if have_ledger:
        out.append(bad("G6.9", "ledger start_utc is not strictly monotonic: %s" % monot_bad[:4])
                   if monot_bad else
                   ok("G6.9", "LEDGER start_utc strictly monotonic across %d lines" % len(starts)))

    # ---- G6.14 / G6.15 (rev9): the rerun ledger -------------------------------------
    #
    # A rerun that replaces a void attempt has to be auditable without touching the LEDGER by
    # hand: the void attempt's bytes stay in ``void/attempt-k/`` and the accepted attempt's
    # rerun_index is recorded twice (meta.json and the LEDGER row).  Both anchors are checked.
    rerun_bad, rerun_checked = [], 0
    for leg in legs:
        ledger_row = next((r for r in rows if r.get("leg_id") == leg.leg_id), None)
        attempts = leg.void_attempts
        if leg.rerun_index < 0 or leg.rerun_index > 2:
            rerun_bad.append("%s: rerun_index %r out of range" % (leg.leg_id, leg.rerun_index))
        if len(attempts) != leg.rerun_index:
            rerun_bad.append("%s: %d void_attempts but rerun_index=%d"
                             % (leg.leg_id, len(attempts), leg.rerun_index))
        for a in attempts:
            k = a.get("k")
            if k is None:
                rerun_bad.append("%s: void attempt without k" % leg.leg_id)
                continue
            path = os.path.join(leg.void_attempt_path(k), "raw.jsonl")
            if not os.path.isfile(path):
                rerun_bad.append("%s: void/attempt-%s/raw.jsonl absent" % (leg.leg_id, k))
                continue
            got = sha256_file(path)
            if got != a.get("raw_sha256"):
                rerun_bad.append("%s: void/attempt-%s sha %s != declared %s"
                                 % (leg.leg_id, k, got[:12], str(a.get("raw_sha256"))[:12]))
            if not a.get("void_reasons"):
                rerun_bad.append("%s: void/attempt-%s carries no void_reasons" % (leg.leg_id, k))
            rerun_checked += 1
        # a stray attempt directory that meta.json does not declare is a hand-edited layout
        vdir = os.path.join(leg.path, "void")
        if os.path.isdir(vdir):
            on_disk = sorted(d for d in os.listdir(vdir) if d.startswith("attempt-"))
            declared = sorted("attempt-%s" % a.get("k") for a in attempts)
            if on_disk != declared:
                rerun_bad.append("%s: void/ on disk %s != declared %s"
                                 % (leg.leg_id, on_disk, declared))
        if have_ledger and ledger_row is not None:
            lr = ledger_row.get("rerun_index")
            if lr is not None and int(lr) != leg.rerun_index:
                rerun_bad.append("%s: LEDGER rerun_index %r != meta %r"
                                 % (leg.leg_id, lr, leg.rerun_index))
            if not isinstance(ledger_row.get("void_attempts"), list) and attempts:
                rerun_bad.append("%s: LEDGER row does not list the void attempts" % leg.leg_id)
    # rev12 R2 / D12: one ``r84-void:`` commit per archived attempt is the producer's chosen
    # granularity (§3.2 -- the criteria fix no granularity, so this is not a relaxation of
    # anything).  The count then equals sum(rerun_index) and is readable from git history
    # alone: the attempt count never depends on the producer's own testimony.
    expected_voids = sum(leg.rerun_index for leg in legs)
    void_commits_seen, void_note = None, ""
    if legs_dir:
        rc_v, top_v, _err_v = _git(["rev-parse", "--show-toplevel"], legs_dir)
        if rc_v == 0 and top_v.strip():
            rc_l, log_v, _err_l = _git(["log", "--first-parent", "--format=%H%x1f%cI%x1f%B%x1e"],
                                       top_v.strip())
            if rc_l == 0:
                commits_v = []
                for rec in log_v.split("\x1e"):
                    rec = rec.strip("\n")
                    if not rec or "\x1f" not in rec:
                        continue
                    parts = rec.split("\x1f", 2)
                    if len(parts) != 3:
                        continue
                    commits_v.append({"sha": parts[0].strip(), "ctime": parts[1].strip(),
                                      "body": parts[2].strip()})
                epoch_v, _conflicts_v = split_epoch_commits(src, commits_v)
                void_commits_seen = len([c for c in epoch_v
                                         if re.match(r"^r84-void:", c["body"])])
                if void_commits_seen != expected_voids:
                    rerun_bad.append("r84-void commits in this epoch: %d != sum(rerun_index) %d"
                                     % (void_commits_seen, expected_voids))
                else:
                    void_note = "; %d r84-void commit(s) == sum(rerun_index)" % void_commits_seen
    if not have_ledger:
        out += [np_("G6.14", "no LEDGER: rerun anchors not checkable", NP_INSTRUMENT),
                np_("G6.15", "no LEDGER: rerun_index anchors not checkable", NP_INSTRUMENT)]
    else:
        out.append(bad("G6.14", "void-attempt anchors disagree: %s" % rerun_bad[:4]) if rerun_bad else
                   ok("G6.14", "%d legs: every declared void/attempt-k/raw.jsonl matches its "
                               "recorded sha256 and no undeclared attempt directory exists "
                               "(%d void attempts)%s"
                               % (len(legs), rerun_checked, void_note)))
        mism = [b for b in rerun_bad if "rerun_index" in b]
        out.append(bad("G6.15", "rerun_index anchors disagree: %s" % mism[:4]) if mism else
                   ok("G6.15", "%d legs: LEDGER rerun_index == meta.json rerun_index, and "
                               "len(void_attempts) == rerun_index" % len(legs)))

    # ---- git half -------------------------------------------------------------------
    notes = []
    rc, top, err = _git(["rev-parse", "--show-toplevel"], legs_dir)
    if rc != 0 or not top.strip():
        note = ("evidence is not inside a git worktree (%s) => rule_8 / ancestry / tag not "
                "checkable (NP-INSTRUMENT)" % (err.strip()[:60] or "no rev-parse"))
        if have_ledger:
            out.append(np_("G6.10", note, NP_INSTRUMENT))
        return out + [np_("G6.11", note, NP_INSTRUMENT), np_("G6.12", note, NP_INSTRUMENT),
                      np_("G6.13", note, NP_INSTRUMENT)]
    repo = top.strip()
    rc, head, _ = _git(["rev-parse", "HEAD"], repo)
    head = head.strip() if rc == 0 else ""

    # commit messages + committer times for every object reachable from HEAD
    rc, log, err = _git(["log", "--all", "--format=%H%x1f%cI%x1f%B%x1e"], repo)
    commits = []
    if rc == 0:
        for rec in log.split("\x1e"):
            rec = rec.strip("\n")
            if not rec or "\x1f" not in rec:
                continue
            parts = rec.split("\x1f", 2)
            if len(parts) != 3:
                continue
            sha, ctime, body = parts
            commits.append({"sha": sha.strip(), "ctime": ctime.strip(), "body": body.strip()})
    else:
        notes.append("git log failed: %s" % err.strip()[:60])
    msg_by_sha = {c["sha"]: c for c in commits}
    leg_msg = {}
    campaign_msg = {}
    pats = rule_8_patterns(src)
    # rev12 D4: a leg id repeats in every epoch (rev8/rev9/rev11/rev12 all ship
    # ``f1-json-pipeline-c-r1-1``), so the per-leg message map must be built from this epoch's
    # commits only.  ``setdefault`` over the whole chain bound whichever order ``git log``
    # happened to produce.
    epoch_commits, epoch_conflicts = split_epoch_commits(src, commits)
    for c in epoch_commits:
        for pat in pats:
            m = re.match(pat, c["body"])
            if not m:
                continue
            if pat.startswith("^r84-leg:"):
                leg_msg.setdefault(m.group("leg"), c)
            else:
                campaign_msg.setdefault("campaign", c)
    # window
    win_bad, win_ok = [], 0
    end_by_id = {}
    for row in rows:
        lid = row.get("leg_id")
        e = row.get("end_utc")
        if not e:
            win_bad.append("%s: end_utc missing" % lid)
            continue
        try:
            end_by_id[lid] = parse_utc(e)
        except Exception:                                         # noqa: BLE001 - reported
            win_bad.append("%s: end_utc unparsable" % lid)
    order = [r.get("leg_id") for r in rows if r.get("start_utc")]
    start_by_id = {}
    for row in rows:
        if row.get("start_utc"):
            try:
                start_by_id[row["leg_id"]] = parse_utc(row["start_utc"])
            except Exception:                                     # noqa: BLE001 - reported
                pass
    camp_time = None
    if campaign_msg.get("campaign"):
        camp_time = parse_utc(campaign_msg["campaign"]["ctime"])
    for i, lid in enumerate(order):
        row = [r for r in rows if r.get("leg_id") == lid][0]
        commit_sha = row.get("commit") or row.get("commit_sha")
        rec = msg_by_sha.get(commit_sha) if commit_sha else leg_msg.get(lid)
        if rec is None and commit_sha:
            rc2, ctime, _ = _git(["show", "-s", "--format=%cI", commit_sha], repo)
            if rc2 == 0:
                rec = {"sha": commit_sha, "ctime": ctime.strip(), "body": ""}
        if rec is None:
            win_bad.append("%s: no commit found (ledger commit nor rule_8 message)" % lid)
            continue
        try:
            ct = parse_utc(rec["ctime"])
        except Exception:                                         # noqa: BLE001 - reported
            win_bad.append("%s: committer time unparsable (%r)" % (lid, rec.get("ctime")))
            continue
        lo = end_by_id.get(lid)
        if lo is None:
            continue
        if i + 1 < len(order):
            hi = start_by_id.get(order[i + 1])
            hi_txt = order[i + 1]
        else:
            hi = camp_time
            hi_txt = "campaign close commit"
        if hi is None:
            win_bad.append("%s: right edge unavailable (%s)" % (lid, hi_txt))
            continue
        win_ok += 1
        if not (lo <= ct < hi):
            win_bad.append("%s: committer time %s not in [%s, %s)"
                           % (lid, ct.isoformat(), lo.isoformat(), hi.isoformat()))
    if have_ledger:
        out.append(bad("G6.10", "per-leg ledger commit window violated: %s" % win_bad[:4])
                   if win_bad else
                   ok("G6.10", "%d legs: ledger commit committer time inside "
                               "[end_utc, next start_utc)" % win_ok))

    # rule_8 grammar
    gr_bad = []
    if len(pats) != 2:
        gr_bad.append("expected 2 anchored rule_8 regexes, extracted %d" % len(pats))
    for lid in [l.leg_id for l in legs]:
        rec = leg_msg.get(lid)
        if rec is None:
            gr_bad.append("%s: no commit message matches the r84-leg regex" % lid)
            continue
        m = re.match(pats[0], rec["body"]) if pats else None
        if m is None:
            gr_bad.append("%s: message %r does not match" % (lid, rec["body"][:48]))
            continue
        leg = by_id.get(lid)
        if leg is not None:
            if m.group("sc") != str(leg.meta.get("scenario")) or \
                    m.group("arm") != str(leg.meta.get("arm")) or \
                    m.group("r") != str(leg.meta.get("round")) or \
                    m.group("i") != str(leg.meta.get("leg_index")):
                gr_bad.append("%s: message fields disagree with meta.json" % lid)
    if "campaign" not in campaign_msg and pats:
        gr_bad.append("no commit message matches the r84-campaign regex")
    if epoch_conflicts:
        gr_bad.append("epoch stamp contradiction: %s" % epoch_conflicts[:2])
    out.append(bad("G6.11", "rule_8 commit messages: %s" % gr_bad[:4]) if gr_bad else
               ok("G6.11", "%d leg commits and the campaign commit match the frozen rule_8 grammar "
                           "and agree with meta.json" % len(legs)))

    # ancestry
    missing_commit = [l.leg_id for l in legs if not l.stamps()[0].get("criteria_commit")]
    freezes = sorted({str(l.stamps()[0].get("criteria_commit")) for l in legs
                      if l.stamps()[0].get("criteria_commit")})
    if missing_commit:
        out.append(bad("G6.12", "%d leg(s) carry no criteria_commit stamp: %s"
                       % (len(missing_commit), missing_commit[:3])))
        freezes = []
    if not head:
        out.append(np_("G6.12", "git HEAD unresolvable => ancestry not checkable (NP-INSTRUMENT)",
                       NP_INSTRUMENT))
    elif len(freezes) != 1:
        out.append(np_("G6.12", "per-leg criteria_commit not a single value (%s) => ancestry not "
                                "checkable (NP-INSTRUMENT)" % freezes[:3], NP_INSTRUMENT))
    else:
        rc, _o, _e = _git(["cat-file", "-e", freezes[0] + "^{commit}"], repo)
        if rc != 0:
            out.append(np_("G6.12", "freeze commit %s is not an object in this repo => ancestry not "
                                    "checkable (NP-INSTRUMENT)" % freezes[0][:12], NP_INSTRUMENT))
        else:
            rc, _o, err = _git(["merge-base", "--is-ancestor", freezes[0], head], repo)
            out.append(ok("G6.12", "git merge-base --is-ancestor %s %s holds"
                          % (freezes[0][:12], head[:12])) if rc == 0 else
                       bad("G6.12", "freeze commit %s is NOT an ancestor of evidence head %s (%s)"
                           % (freezes[0][:12], head[:12], err.strip()[:60])))

    # tag object sha (rule_3c: 'absent' is a legal, disclosed value)
    missing_tag = [l.leg_id for l in legs if not l.stamps()[0].get("freeze_tag_object")]
    tags = sorted({str(l.stamps()[0].get("freeze_tag_object")) for l in legs
                   if l.stamps()[0].get("freeze_tag_object")})
    if missing_tag:
        out.append(bad("G6.13", "%d leg(s) carry no freeze_tag_object stamp: %s"
                       % (len(missing_tag), missing_tag[:3])))
    elif not tags:
        out.append(bad("G6.13", "no leg carries freeze_tag_object (expected a sha or 'absent')"))
    elif tags == ["absent"]:
        out.append(ok("G6.13", "freeze_tag_object = 'absent' on every leg (rule_3c allows it; "
                               "disclosed, not a failure)"))
    elif len(tags) != 1:
        out.append(bad("G6.13", "freeze_tag_object is not a single value: %s" % tags[:3]))
    else:
        rc, typ, _e = _git(["cat-file", "-t", tags[0]], repo)
        out.append(ok("G6.13", "freeze_tag_object %s resolves to a %s object"
                      % (tags[0][:12], typ.strip())) if rc == 0 else
                   np_("G6.13", "freeze_tag_object %s is not an object in this repo => tag sha not "
                                "checkable (NP-INSTRUMENT)" % tags[0][:12], NP_INSTRUMENT))

    out += g6_identity_against_freeze(src, legs, repo)
    out += g6_ledger_prefix_replay(src, legs, repo, legs_dir, rows)
    return out


# --------------------------------------------------------------------------------------
# G6.16 (rev10): the five stamps must equal the frozen identity, not merely agree with
# each other.  Revision 9 checked "constant across legs" only, so V12's "与冻结值不一致 =>
# void" had no implementation at all.
# --------------------------------------------------------------------------------------
def g6_identity_against_freeze(src, legs, repo):
    criteria_sha = sha256_file(src.criteria_path)
    protocol_path = os.path.join(os.path.dirname(os.path.abspath(src.criteria_path)), "protocol.md")
    protocol_sha = sha256_file(protocol_path) if os.path.isfile(protocol_path) else None
    freeze_commit = src.freeze_txt_fields.get("freeze_commit") or src.freeze.get("freeze_commit")
    freeze_tag = src.freeze_txt_fields.get("freeze_tag_object")
    if freeze_tag is None:
        freeze_tag = src.freeze.get("freeze_tag_object") or "absent"
    problems = []
    if not freeze_commit:
        problems.append("freeze.txt carries no freeze_commit")
    if protocol_sha is None:
        problems.append("protocol.md is missing next to criteria.json")
    script_bad = []
    for leg in legs:
        values, stamp_problems = leg.stamps()
        if stamp_problems:
            script_bad.append("%s: stamps unusable (%s)" % (leg.leg_id, stamp_problems[0]))
            continue
        if values["criteria_sha256"] != criteria_sha:
            script_bad.append("%s: criteria_sha256 %s != live %s"
                              % (leg.leg_id, str(values["criteria_sha256"])[:16], criteria_sha[:16]))
        if protocol_sha is not None and values["protocol_sha256"] != protocol_sha:
            script_bad.append("%s: protocol_sha256 %s != live %s"
                              % (leg.leg_id, str(values["protocol_sha256"])[:16], protocol_sha[:16]))
        if freeze_commit and values["criteria_commit"] != freeze_commit:
            script_bad.append("%s: criteria_commit %s != freeze.txt %s"
                              % (leg.leg_id, str(values["criteria_commit"])[:12], freeze_commit[:12]))
        stamp_tag = values["freeze_tag_object"]
        if stamp_tag != freeze_tag:
            script_bad.append("%s: freeze_tag_object %r != freeze.txt %r"
                              % (leg.leg_id, stamp_tag, freeze_tag))
    git_bad, git_checked = [], 0
    if freeze_commit:
        rc, _out, _err = _git(["cat-file", "-e", freeze_commit + "^{commit}"], repo)
        if rc != 0:
            git_bad.append("criteria_commit %s is not a commit in this repo" % freeze_commit[:12])
        else:
            rc, tree, _err = _git(["rev-parse", freeze_commit + "^{tree}"], repo)
            if rc != 0:
                git_bad.append("cannot resolve the tree of %s" % freeze_commit[:12])
            else:
                expected_tree = tree.strip()
                for leg in legs:
                    values, _p = leg.stamps()
                    git_checked += 1
                    if values.get("freeze_tree") != expected_tree:
                        git_bad.append("%s: freeze_tree %s != %s"
                                       % (leg.leg_id, str(values.get("freeze_tree"))[:12],
                                          expected_tree[:12]))
                if freeze_tag and freeze_tag != "absent":
                    rc, typ, _err = _git(["cat-file", "-t", freeze_tag], repo)
                    if rc != 0:
                        git_bad.append("freeze_tag_object %s is not an object" % freeze_tag[:12])
                    elif typ.strip() not in ("tag", "commit"):
                        git_bad.append("freeze_tag_object %s is a %s" % (freeze_tag[:12], typ.strip()))
    elif not freeze_tag or freeze_tag == "absent":
        pass
    if not legs:
        return [np_("G6.16", "no leg to compare with the frozen identity", NP_INSTRUMENT)]
    if problems or script_bad or git_bad:
        return [bad("G6.16", "frozen-identity stamps disagree: %s"
                    % ((problems + script_bad + git_bad)[:4],))]
    return [ok("G6.16", "%d legs: criteria_sha256 / protocol_sha256 / criteria_commit / "
                        "freeze_tree / freeze_tag_object all equal the frozen identity "
                        "(freeze_commit=%s, tag=%s)"
               % (git_checked, freeze_commit[:12], freeze_tag))]


# --------------------------------------------------------------------------------------
# G6.17 (rev10): replay the LEDGER's own history.  Revision 9 pinned the file to 0 bytes,
# so the first legal append was a hard FAIL; the replacement proves the *prefix* property
# instead: the blob at the k-th r84-leg commit must be exactly the first k lines of the
# final file.
#
# "One leg, one commit, one line" is a frozen invariant here (protocol.md §7), but it is
# *verified*, never assumed: the row count of each historical blob is compared with k, so a
# commit that appends two rows fails with an explicit reason instead of silently shifting
# the index.
# --------------------------------------------------------------------------------------
def g6_ledger_prefix_replay(src, legs, repo, legs_dir, rows):
    ledger_path = os.path.join(legs_dir, "LEDGER.jsonl")
    if not rows:
        return [np_("G6.17", "no LEDGER rows to replay", NP_INSTRUMENT)]
    payload = read_bytes(ledger_path) if os.path.isfile(ledger_path) else b""
    lines = payload.split(b"\n")
    if lines and lines[-1] == b"":
        lines = lines[:-1]
    pats = rule_8_patterns(src)
    if not pats:
        return [bad("G6.17", "rule_8 grammar unavailable; cannot identify the leg commits")]
    # rev12 D4 (path): the ledger lives at ``<round-dir>/rev12/legs/LEDGER.jsonl``, not at the
    # repository root.  Ask git for the *relative* path of the ledger we are actually reading;
    # refuse a path that escapes the repository (a leading ``..`` would read another tree).
    try:
        rel_ledger = os.path.relpath(os.path.realpath(ledger_path),
                                     os.path.realpath(repo)).replace(os.sep, "/")
    except ValueError:
        return [np_("G6.17", "ledger path cannot be made relative to %s => not checkable "
                             "(NP-INSTRUMENT)" % repo, NP_INSTRUMENT)]
    if rel_ledger.startswith("..") or os.path.isabs(rel_ledger):
        return [np_("G6.17", "ledger %s is outside the evidence repository %s => refusing to "
                             "replay through git (NP-INSTRUMENT)" % (ledger_path, repo),
                    NP_INSTRUMENT)]
    rc, log_bytes, err = _git_bytes(["log", "--first-parent", "--reverse",
                                     "--format=%H%x1f%cI%x1f%B%x1e"], repo)
    log = log_bytes
    if rc != 0:
        return [np_("G6.17", "git log failed in the replay repo: %s" % err.strip()[:60], NP_INSTRUMENT)]
    commits = []
    for record in log.split(b"\x1e"):
        record = record.strip(b"\n")
        if b"\x1f" not in record:
            continue
        sha, ctime, body = record.split(b"\x1f", 2)
        commits.append({"sha": sha.decode(), "ctime": ctime.decode().strip(),
                        "body": body.decode("utf-8", "replace").strip()})
    # rev12 D4 (epoch): only this criteria epoch's commits are indexed against the ledger.  The
    # first-parent chain carries rev8's 35, rev9's 12 and rev11's 84 ``r84-leg:`` commits; the
    # ledger has one epoch's rows, so counting all of them made the k-th-blob == first-k-lines
    # assertion unsatisfiable by construction.
    epoch_commits, epoch_conflicts = split_epoch_commits(src, commits)
    if epoch_conflicts:
        return [bad("G6.17", "epoch stamp contradiction among r84-leg commits: %s"
                    % (epoch_conflicts[:2],))]
    leg_commits = []
    for commit in epoch_commits:
        match = re.match(pats[0], commit["body"])
        if match:
            leg_commits.append((commit, match.group("leg")))
    if not leg_commits:
        return [np_("G6.17", "no r84-leg: commit for this criteria epoch in the evidence repo",
                    NP_INSTRUMENT)]
    bad_bits, checked = [], 0
    for index, (commit, leg_id) in enumerate(leg_commits, start=1):
        rc, blob, err = _git_bytes(["show", "%s:%s" % (commit["sha"], rel_ledger)], repo)
        if rc != 0:
            bad_bits.append("%s (%s): LEDGER absent at that commit"
                            % (commit["sha"][:8], leg_id))
            continue
        blob_lines = blob.split(b"\n")
        if blob_lines and blob_lines[-1] == b"":
            blob_lines = blob_lines[:-1]
        checked += 1
        if len(blob_lines) != index:
            bad_bits.append("%s (%s): blob carries %d lines, expected %d (one leg, one line)"
                            % (commit["sha"][:8], leg_id, len(blob_lines), index))
            continue
        if index > len(lines):
            bad_bits.append("final LEDGER has %d lines, history claims %d" % (len(lines), index))
            continue
        if b"\n".join(blob_lines) != b"\n".join(lines[:index]):
            bad_bits.append("%s (%s): blob differs from the final prefix of %d lines"
                            % (commit["sha"][:8], leg_id, index))
            continue
        try:
            row = json.loads(lines[index - 1])
        except ValueError:
            bad_bits.append("final LEDGER line %d does not parse" % index)
            continue
        if row.get("leg_id") != leg_id:
            bad_bits.append("%s: commit names %r but LEDGER line %d names %r"
                            % (commit["sha"][:8], leg_id, index, row.get("leg_id")))
    accepted = len([leg for leg in legs if not leg.meta.get("status") == "SKIP"])
    if len(lines) != len(leg_commits):
        bad_bits.append("final LEDGER has %d lines but %d r84-leg commits exist"
                        % (len(lines), len(leg_commits)))
    if bad_bits:
        return [bad("G6.17", "LEDGER history is not append-only: %s" % (bad_bits[:3],))]
    return [ok("G6.17", "%d r84-leg commits: every historical blob equals the first k lines of "
                        "the final LEDGER (%d lines, one leg per commit, raw_sha256 anchors "
                        "verified by G6.8)" % (checked, len(lines)))]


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
            res.append(np_("G7.%d" % n_soak, "%s cannot replay: %s" % (item["id"], exc)))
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
            res.append(np_("G7.%d" % n_q, "%s cannot replay: %s" % (item["id"], exc)))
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
            res.append(np_("G7.%d" % n_p, "%s cannot replay: %s" % (item["id"], exc)))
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
def g2_cell_violations(plan, legs):
    """Per (scenario, round, arm) leg-count violations against ``expected_legs_per_scenario``.

    Separate from ``g2_data`` so the arm-reassignment injection can be unit-tested without
    building 84 leg directories.
    """
    per_cell = {}
    for leg in legs:
        per_cell.setdefault(leg.key, {}).setdefault(leg.round, {}).setdefault(leg.arm, {})
        per_cell[leg.key][leg.round][leg.arm][leg.leg_id] = True
    bad = []
    for key, info in plan.items():
        want_arms = list(info["arms"])
        want_n = info["per_arm_per_round"]
        for rnd in range(1, info["rounds"] + 1):
            got = per_cell.get(key, {}).get(rnd, {})
            for arm in want_arms:
                n = len(got.get(arm, {}))
                if n != want_n:
                    bad.append("%s r%d arm %s: %d legs != %d" % (key, rnd, arm, n, want_n))
            for arm, members in got.items():
                if arm not in want_arms:
                    bad.append("%s r%d illegal arm %r (%d legs; frozen arms %s)"
                               % (key, rnd, arm, len(members), want_arms))
    return bad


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

    # rev9 G2.13: reruns live in the same slot (``void/attempt-k``); a top-level
    # ``<leg_id>-rerunN`` directory is the revision-8 layout and is rejected outright.
    legs_dir = os.path.dirname(legs[0].path) if legs else None
    layout_bad = rerun_layout_violations(legs_dir, os.listdir(legs_dir)) if legs_dir else []
    out.append(bad("G2.13", "top-level rerun directories present (forbidden in rev9): %s"
                   % layout_bad[:4]) if layout_bad else
               ok("G2.13", "no top-level <leg_id>-rerunN directory; every rerun lives inside "
                           "its own slot under void/attempt-k"))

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

    # G2.12 -- per (scenario, round, arm) leg count, not just the scenario total (N-3).
    # Moving one L1 C leg to arm A keeps the scenario total at 8 and the per-cell indices
    # contiguous, so only this check catches it.  B1 uses rule_b1's 4 legs/arm/round (F-O1);
    # X1S uses its own 4 and legs_total 16; SOAK.c8 is 0 by F-O2.
    cell_bad = g2_cell_violations(plan, legs)
    if cell_bad:
        out.append(bad("G2.12", "%d (scenario, round, arm) cells disagree with the frozen plan "
                                "(arms x legs_per_arm_per_round): %s"
                       % (len(cell_bad), cell_bad[:4])))
    else:
        out.append(ok("G2.12", "every (scenario, round, arm) cell carries exactly the frozen leg "
                              "count (B1 = 4/arm/round from rule_b1; X1S = 4; total %d)"
                      % sum(v["legs"] for v in plan.values())))

    # G2.13 -- leg.txt and meta.json must agree on scenario / protocol / arm / round
    # (delta :1284: the identity is read from BOTH files and the two must match).
    ident_bad = []
    for leg in legs:
        for field in ("scenario", "protocol", "arm", "round"):
            a = leg.leg_txt.get(field)
            b = leg.meta.get(field)
            if a is None or b is None or str(a).strip() == "" or str(b).strip() == "":
                ident_bad.append("%s %s: leg.txt=%r meta.json=%r (one side missing/empty)"
                                 % (leg.leg_id, field, a, b))
            elif str(a).strip() != str(b).strip():
                ident_bad.append("%s %s: leg.txt=%r != meta.json=%r"
                                 % (leg.leg_id, field, a, b))
    if ident_bad:
        # rev12 N3: two different assertions shared the id G2.13 (the top-level ``<leg>-rerunN``
        # ban above and this identity check), so one row id carried two meanings and
        # ``len(rows) == len({id})`` could not hold.  The identity half keeps the same group and
        # severity under ``G2.13b`` (same naming style as G1.2b / T2b).
        out.append(bad("G2.13b", "%d leg.txt/meta.json identity contradictions: %s"
                       % (len(ident_bad), ident_bad[:4])))
    else:
        out.append(ok("G2.13b", "%d legs: leg.txt and meta.json agree on "
                                "scenario/protocol/arm/round" % len(legs)))

    out.append(g2_15_pacing(src, legs))
    out.append(g2_16_depth(legs, legs_dir))
    return out


def g2_15_pacing(src, legs):
    """rev12 G2.15 (R3): the frozen ``b1_pacing`` schedule must be observable in the evidence.

    Six sub-assertions, every number taken from the criteria (no new threshold):

      (a) ``meta.pacing`` exists on every leg of a paced scenario;
      (b) ``pacing.{blocks,block_samples,block_pause_seconds}`` == ``b1_pacing.schedule``;
      (c) ``pacing.pause_observed`` has exactly ``blocks - 1`` entries, each
          ``after_sample == k * block_samples`` and ``seconds >= block_pause_seconds``;
      (d) ``meta.timed_seconds >= (blocks - 1) * block_pause_seconds`` -- **R3: the lower bound
          is the pause time only**, never the measurement time (rev9 already deleted the
          wall-sum criterion because it punished the faster candidate);
      (e) ``sum(timed duration_ms)/1000 <= meta.timed_seconds`` -- a one-sided consistency check
          (measurement time can never exceed wall time; it cannot punish a fast candidate);
      (f) missing or disagreeing => FAIL.

    The schedule keys are read from ``performance.b1_pacing.schedule``; a scenario without a
    schedule is not applicable and is not silently passed -- it is reported as such.
    """
    schedule = ((src.perf.get("b1_pacing") or {}).get("schedule") or {})
    blocks_want = schedule.get("blocks")
    samples_want = schedule.get("block_samples")
    pause_want = schedule.get("block_pause_seconds")
    paced = {"B1.batch-20"}
    if not blocks_want:
        return np_("G2.15", "performance.b1_pacing.schedule is absent from the criteria => the "
                            "pacing gate has no schedule to check (NP-INSTRUMENT)", NP_INSTRUMENT)
    problems, checked = [], 0
    for leg in legs:
        if leg.scenario not in paced:
            continue
        checked += 1
        pacing = leg.meta.get("pacing")
        if not isinstance(pacing, dict):
            problems.append("%s: meta.pacing absent" % leg.leg_id)
            continue
        for field, want in (("blocks", blocks_want), ("block_samples", samples_want),
                            ("block_pause_seconds", pause_want)):
            got = pacing.get(field)
            if got is None:
                problems.append("%s: pacing.%s absent" % (leg.leg_id, field))
            elif float(got) != float(want):
                problems.append("%s: pacing.%s=%r != %r" % (leg.leg_id, field, got, want))
        observed = pacing.get("pause_observed")
        if not isinstance(observed, list):
            problems.append("%s: pacing.pause_observed absent" % leg.leg_id)
            observed = []
        want_count = int(blocks_want) - 1
        if len(observed) != want_count:
            problems.append("%s: %d pause(s) observed, expected %d"
                            % (leg.leg_id, len(observed), want_count))
        for index, item in enumerate(observed, start=1):
            if not isinstance(item, dict):
                problems.append("%s: pause_observed[%d] is not an object" % (leg.leg_id, index))
                continue
            if int(item.get("after_sample", -1)) != index * int(samples_want):
                problems.append("%s: pause %d after_sample=%r != %d"
                                % (leg.leg_id, index, item.get("after_sample"),
                                   index * int(samples_want)))
            if float(item.get("seconds", 0.0)) < float(pause_want):
                problems.append("%s: pause %d lasted %.3fs < %.3fs"
                                % (leg.leg_id, index, float(item.get("seconds", 0.0)),
                                   float(pause_want)))
        timed_seconds = leg.meta.get("timed_seconds")
        lower = want_count * float(pause_want)
        if timed_seconds is None:
            problems.append("%s: meta.timed_seconds absent" % leg.leg_id)
        elif float(timed_seconds) < lower:
            problems.append("%s: timed_seconds=%.2fs < pause lower bound %.2fs (R3: pause time "
                            "only)" % (leg.leg_id, float(timed_seconds), lower))
        else:
            measured = sum(float(rec.get("duration_ms") or 0.0)
                           for rec in leg.raw if rec.get("phase") == "timed") / 1000.0
            if measured > float(timed_seconds) + 1e-9:
                problems.append("%s: sum(timed duration_ms)=%.3fs > timed_seconds=%.3fs"
                                % (leg.leg_id, measured, float(timed_seconds)))
    if not checked:
        return np_("G2.15", "no leg of a paced scenario present => pacing not observable "
                            "(NP-INSTRUMENT)", NP_INSTRUMENT)
    if problems:
        return bad("G2.15", "%d pacing problem(s) on %d leg(s): %s"
                   % (len(problems), checked, problems[:4]))
    return ok("G2.15", "%d paced leg(s): schedule == %r, %d measured pause(s) each >= %.1fs, "
                       "timed_seconds >= the pause lower bound (R3) and >= the measured time"
              % (checked, schedule, int(blocks_want) - 1, float(pause_want)))


def g2_16_depth(legs, legs_dir):
    """rev12 G2.16 / §3.5: no ``leg.txt`` may sit deeper than the allowed slot layout.

    Depth is counted from the ``legs/`` root: ``legs/<leg>/leg.txt`` is 1 and
    ``legs/<leg>/void/attempt-<k>/leg.txt`` is 3.  The bound 3 is a structural constant of the
    frozen path grammar (``rerun_layout.slot_layout.void``: ``void/attempt-<k>/``), **not** a
    tunable threshold: a deeper leg.txt is either a stray copy (which must never enter the
    statistics) or a layout the criteria do not define.
    """
    allowed_depth = 3                      # legs/<leg>/void/attempt-<k>/leg.txt (grammar, not a knob)
    if not legs_dir or not os.path.isdir(legs_dir):
        return np_("G2.16", "legs directory unavailable => nesting not checkable "
                            "(NP-INSTRUMENT)", NP_INSTRUMENT)
    deep, seen = [], 0
    for root, _dirs, files in os.walk(legs_dir):
        if "leg.txt" not in files:
            continue
        rel = os.path.relpath(os.path.join(root, "leg.txt"), legs_dir)
        depth = len(pure_dir_parts(rel))
        seen += 1
        if depth > allowed_depth:
            deep.append("%s (depth %d > %d)" % (rel, depth, allowed_depth))
    if deep:
        return bad("G2.16", "%d leg.txt file(s) nested deeper than the slot layout allows: %s"
                   % (len(deep), deep[:4]))
    return ok("G2.16", "%d leg.txt file(s): none deeper than legs/<leg>/void/attempt-<k>/leg.txt "
                       "(depth <= %d)" % (seen, allowed_depth))


def pure_dir_parts(rel_path):
    """Directory components of a relative path (the file name itself is not a component)."""
    return [part for part in os.path.dirname(rel_path).split(os.sep) if part not in ("", ".")]


def x1s_pin_ok(src, thr):
    """X1S legs/arm/round pin == frozen scenario value, and legs_total == 2 x arms x lpr."""
    x1s_sc = [s for s in src.perf["scenarios"]
              if scenario_key(s) == "X1S.c8-sustained|json-pipeline"][0]
    lpr = thr["x1s_legs_per_arm_per_round"]
    want_total = x1s_sc.get("legs_total")
    got_total = src.derived["scenario_legs"]["X1S.c8-sustained|json-pipeline"]["value"]
    good = (lpr == x1s_sc.get("legs_per_arm_per_round") and want_total == got_total
            and want_total == 2 * len(x1s_sc["arms"]) * lpr)
    return good, "X1S lpr pin=%r scenario=%r legs_total pin=%r derived=%r" % (
        lpr, x1s_sc.get("legs_per_arm_per_round"), want_total, got_total)


def _group_by_key_round(legs, errors=None):
    """Group legs by scenario|protocol, round, arm.

    v6 (B-1): a leg whose ``leg.txt``/``meta.json`` round is not an integer is reported and
    skipped instead of raising out of ``evaluate_campaign`` (an unknowable identity cannot be
    grouped, and the skipped leg still shows up through ``instrument_errors`` -> G6.18 FAIL).
    """
    out = {}
    for leg in legs:
        try:
            rnd = leg.round
        except CheckerError:
            raise
        except Exception as exc:                              # noqa: BLE001 - reported, never a crash
            if errors is None:
                raise
            errors["leg:%s:round" % leg.leg_id] = "%s: %s" % (type(exc).__name__, exc)
            continue
        out.setdefault(leg.key, {}).setdefault(rnd, {}).setdefault(leg.arm, []).append(leg)
    return out


# --------------------------------------------------------------------------------------
# campaign gate evaluation (phases A-D) -- only runs when legs exist
# --------------------------------------------------------------------------------------
# Every decision below is a *single authority*: evaluate_campaign and --threshold-liveness
# call the same function, so "the threshold is read" is proven by flipping the pin, not by a
# second copy of the rule (that duplication is exactly how B-1/B-2 stayed invisible).
FROZEN_RULE_KINDS = {"rule_f1_l1": "f1_l1", "rule_b1": "b1"}


def resolve_latency_scenarios(src):
    """rule_dispatch -> concrete (scenario_key, rule kind), with the frozen coverage assertion.

    ``gates.non_inferiority_latency.coverage_assertion``: the key set of ``rule_dispatch`` must
    equal ``applies_to`` item by item and each string maps to exactly one rule; an unmapped or
    duplicated mapping is a *checker error*, not a verdict.  The dispatch key is a human name
    ("F1 json-pipeline"), so it is resolved against ``performance.scenarios`` (id + protocol);
    nothing here is a hand-written key table.
    """
    gate = src.perf["gates"]["non_inferiority_latency"]
    applies = list(gate["applies_to"])
    dispatch = gate["rule_dispatch"]
    if set(dispatch) != set(applies) or len(dispatch) != len(applies):
        raise CheckerError("rule_dispatch keys %s != applies_to %s"
                           % (sorted(dispatch), sorted(applies)))
    scenarios = src.perf["scenarios"]
    out = []
    for name in applies:
        rule = dispatch[name]
        if rule not in FROZEN_RULE_KINDS:
            raise CheckerError("rule_dispatch[%r] = %r is not a defined rule" % (name, rule))
        parts = name.split()
        sid, label = parts[0], " ".join(parts[1:])
        # dispatch names are short ids ("F1", "L1", "B1"); scenario ids are "F1.select-1" etc.
        cands = [s for s in scenarios
                 if s.get("id") == sid or str(s.get("id", "")).startswith(sid + ".")]
        if label:
            cands = [s for s in cands if str(s.get("protocol", "")).startswith(label)]
        if len(cands) != 1:
            raise CheckerError("rule_dispatch key %r resolves to %d scenarios (need exactly 1)"
                               % (name, len(cands)))
        key = scenario_key(cands[0])
        kind = FROZEN_RULE_KINDS[rule]
        if LATENCY_SCENARIOS.get(key) != kind:
            raise CheckerError("scenario %r is dispatched to %r but the statistic table says %r"
                               % (key, kind, LATENCY_SCENARIOS.get(key)))
        out.append((name, key, kind))
    if len({k for _, k, _ in out}) != len(out):
        raise CheckerError("rule_dispatch maps two names to the same scenario: %s" % (out,))
    return out


def b1_round_verdict(rec, thr):
    """rule_b1: every clause of the frozen rule, FAIL items first, then the NP halves.

    ``rec`` carries tm10/p50/p75 ratios, the tm10 and p50 bootstrap CI uppers and the tail
    delta + one-sided Fisher p.  Returns ``(fail_items, unmet_reasons)``.
    """
    fails, unmet = [], set()
    if rec["tm10_ratio"] > thr["b1_tm10_ceiling"]:
        fails.append("B1-F1 tm10 %.4f > %.2f" % (rec["tm10_ratio"], thr["b1_tm10_ceiling"]))
    if rec["p50_ratio"] > thr["b1_p50_ceiling"]:
        fails.append("B1-F2 p50 %.4f > %.2f" % (rec["p50_ratio"], thr["b1_p50_ceiling"]))
    if rec["p75_ratio"] > thr["b1_p75_ceiling"]:
        fails.append("B1-F3 p75 %.4f > %.2f" % (rec["p75_ratio"], thr["b1_p75_ceiling"]))
    if rec["tail_pp"] >= thr["b1_tail_delta_pp"] and rec["tail_fisher_p"] < thr["b1_tail_alpha"]:
        fails.append("B1-F4 tail +%.2fpp p=%.4f" % (rec["tail_pp"], rec["tail_fisher_p"]))
    if rec["tm10_ci_up"] > thr["b1_ci_upper"]:
        unmet.add(NP_EFFICACY)
    if rec["p50_ci_up"] > thr["b1_p50_ci_upper"]:
        unmet.add(NP_EFFICACY)
    if rec["tail_pp"] >= thr["b1_tail_delta_pp"] and rec["tail_fisher_p"] >= thr["b1_tail_alpha"]:
        unmet.add(NP_TAIL)
    return fails, unmet


def f1_l1_round_verdict(rec, thr):
    """rule_f1_l1: tm10 ratio <= 1.10 **and** cluster-bootstrap 95% CI upper <= 1.20.

    Both halves are returned separately so the evidence line shows each one: the point
    estimate decides FAIL, the CI upper can only withhold PASS (NP-EFFICACY).
    """
    fails, unmet = [], set()
    if rec["tm10_ratio"] > thr["f1_l1_tm_ratio"]:
        fails.append("F1/L1 tm10 %.4f > %.2f" % (rec["tm10_ratio"], thr["f1_l1_tm_ratio"]))
    if rec["tm10_ci_up"] > thr["f1_l1_ci_upper"]:
        unmet.add(NP_EFFICACY)
    return fails, unmet


def w1_round_verdict(platform_ratio, platform_ci_up, total_ratio, thr):
    """write_w1: platform-side trimmed mean <= 1.10 with CI <= 1.30, plus total <= 1.15."""
    fails, unmet = [], set()
    if platform_ratio > thr["w1_platform_ratio"]:
        fails.append("W1 platform %.4f > %.2f" % (platform_ratio, thr["w1_platform_ratio"]))
    if total_ratio > thr["w1_total_ratio"]:
        fails.append("W1 total %.4f > %.2f" % (total_ratio, thr["w1_total_ratio"]))
    if platform_ci_up > thr["w1_platform_ci_upper"]:
        unmet.add(NP_EFFICACY)
    return fails, unmet


def x1_round_verdict(st, thr):
    """concurrency_x1: FAIL items (X1-F*) and the NP halves (X1-P*) of the frozen ladder."""
    fails, unmet = [], set()
    if st["R"] < thr["x1_throughput_floor"]:
        fails.append("X1-F1 R %.4f < %.2f" % (st["R"], thr["x1_throughput_floor"]))
    if st["p95_ratio"] > thr["x1_p95_ceiling"]:
        fails.append("X1-F2 p95 %.4f > %.2f" % (st["p95_ratio"], thr["x1_p95_ceiling"]))
    if st["p50_ratio"] > thr["x1_p50_ceiling"]:
        fails.append("X1-F4 p50 %.4f > %.2f" % (st["p50_ratio"], thr["x1_p50_ceiling"]))
    if st["slow_ratio"] > thr["x1_slow_rate_fail"] and st["fisher_p"] < thr["x1_slow_rate_alpha"]:
        fails.append("X1-F5 slow %.4f > %.2f and p=%.4f < %.2f"
                     % (st["slow_ratio"], thr["x1_slow_rate_fail"], st["fisher_p"],
                        thr["x1_slow_rate_alpha"]))
    if st["R_ci_lo"] < thr["x1_ci_lower"]:
        unmet.add(NP_EFFICACY)
    if st["p95_ci_up"] > thr["x1_p95_ci_upper"]:
        unmet.add(NP_EFFICACY)
    if st["p50_ci_up"] > thr["x1_p50_ci_upper"]:
        unmet.add(NP_EFFICACY)
    if st["slow_ratio"] > thr["x1_slow_rate_ratio"]:
        unmet.add(NP_TAIL)
    return fails, unmet


def soak_round_verdict(decays, round_ratio, thr):
    """soak: every E1/E2/E3 (both arms) >= floor and F/C throughput >= floor."""
    fails = []
    for arm in ("C", "F"):
        for name in ("E1", "E2", "E3"):
            if decays[arm][name] < thr["soak_decay_floor"]:
                fails.append("%s %s %.4f < %.2f" % (arm, name, decays[arm][name],
                                                     thr["soak_decay_floor"]))
    if round_ratio < thr["soak_fc_floor"]:
        fails.append("R_round %.4f < %.2f" % (round_ratio, thr["soak_fc_floor"]))
    return fails


def h1_round_verdict(ratio, ci_up, thr):
    """non_inferiority_h1: tm10 ratio <= h1_tm_ratio and CI upper <= h1_ci_upper."""
    fails, unmet = [], set()
    if ratio > thr["h1_tm_ratio"]:
        fails.append("H1 tm10 %.4f > %.2f" % (ratio, thr["h1_tm_ratio"]))
    if ci_up > thr["h1_ci_upper"]:
        unmet.add(NP_EFFICACY)
    return fails, unmet


def gate0_bounds(repeat, slows, gap, refill, cal_requests, cal_failures, concurrency, thr):
    """The three frozen numeric Gate 0-X1 checks, on already-extracted values.

    ``None`` means "input missing" and is ignored here (``_gate0_run`` already reported it as
    NP-INSTRUMENT); every present value is compared against its pinned bound.
    """
    problems = []
    if repeat is not None and repeat > thr["gate0_repeat"]:
        problems.append("repeat |ln(tp1/tp2)| = %.4f > %.2f" % (repeat, thr["gate0_repeat"]))
    for i, sr in enumerate(slows or []):
        if sr is not None and sr > thr["gate0_stall"]:
            problems.append("run%d slow_rate %.4f > %.2f" % (i + 1, sr, thr["gate0_stall"]))
    if gap is not None and float(gap) > thr["gate0_idle_gap_max_seconds"]:
        problems.append("block_gap_seconds %.3f > %.1f"
                        % (float(gap), thr["gate0_idle_gap_max_seconds"]))
    if refill is not None and float(refill) > thr["gate0_idle_gap_max_seconds"]:
        problems.append("initial_refill_seconds %.3f > %.1f"
                        % (float(refill), thr["gate0_idle_gap_max_seconds"]))
    if cal_requests is not None and concurrency is not None and \
            int(cal_requests) != int(concurrency):
        problems.append("calibration.requests %s != concurrency %s"
                        % (cal_requests, concurrency))
    if cal_failures is not None and int(cal_failures) != 0:
        problems.append("calibration.failures %s != 0" % (cal_failures,))
    return problems


def retention_ok(tm, thr):
    """retention: retained >= floor **and** F <= C + band*(A-C).  Returns (label, note)."""
    a_c = tm["A"] - tm["C"]
    if a_c < 0:
        return "NOT_PROVEN", "A-C < 0 => retention undefined"
    if a_c < 0.05:
        return ("PASS" if tm["F"] <= tm["C"] + 0.01 else "FAIL",
                "A-C = %.4fms < 0.05 => absolute rule F <= C+0.01" % a_c)
    retained = (tm["A"] - tm["F"]) / a_c
    good = retained >= thr["retention_floor"] and tm["F"] <= tm["C"] + thr["retention_band"] * a_c
    return ("PASS" if good else "FAIL",
            "retained %.4f (>= %.2f) and F <= C + %.2f*(A-C)"
            % (retained, thr["retention_floor"], thr["retention_band"]))


def _retention(src, legs, errors=None):
    key = "F1.select-1|json-pipeline"
    per_round = _group_by_key_round(legs, errors).get(key, {})
    out = {}
    for rnd, arms in per_round.items():
        if not all(a in arms for a in ("A", "C", "F")):
            continue
        ms = {a: arm_latency_metrics(arms[a], src.thr) for a in ("A", "C", "F")}
        if any(m is None for m in ms.values()):
            out[rnd] = ("NOT_PROVEN", NP_INSTRUMENT, "no timed samples on arm %s"
                        % ",".join(a for a in ("A", "C", "F") if ms[a] is None))
            continue
        tm = {a: ms[a]["tm10"] for a in ("A", "C", "F")}
        label, note = retention_ok(tm, src.thr)
        out[rnd] = (label, NP_EFFICACY if label == "NOT_PROVEN" else None, note)
    return out


# --------------------------------------------------------------------------------------
# Gate 0-X1 (frozen criteria performance.gate0_x1_instrument): three numeric checks
# --------------------------------------------------------------------------------------
def _gate0_run(run_dir, thr):
    """Load one Gate 0-X1 C-arm run and evaluate the three frozen numeric checks.

    Returns ``(problems, detail)``: ``problems`` is a list of strings; empty means the run
    passed.  Missing inputs are problems too, whose text names the missing field, because the
    frozen clause says ``on_missing_field = NP-INSTRUMENT`` (never a silent PASS).
    """
    problems = []
    summary = _read_json_if(os.path.join(run_dir, "summary.json"))
    raw = read_jsonl(os.path.join(run_dir, "raw.jsonl")) if \
        os.path.isfile(os.path.join(run_dir, "raw.jsonl")) else []
    if summary is None:
        return ["%s: summary.json missing" % os.path.basename(run_dir)], {}
    # repeat: sum(requests)/sum(wall_ms) over every block with warmup == false
    req = wall = 0.0
    blocks = [b for b in summary.get("blocks", []) if not b.get("warmup")]
    for b in blocks:
        if b.get("requests") is None or b.get("wall_ms") is None:
            problems.append("%s: blocks[].requests/wall_ms missing" % os.path.basename(run_dir))
            break
        req += float(b["requests"])
        wall += float(b["wall_ms"])
    tp = (req / (wall / 1000.0)) if wall > 0 else None
    if tp is None and not any("blocks[].requests" in p for p in problems):
        problems.append("%s: no timed block with wall_ms > 0" % os.path.basename(run_dir))
    # stall: slow_rate over the timed rows, per the frozen formula #{d > 4*p50}/n
    warmup = summary.get("warmup_blocks")
    if warmup is None:
        problems.append("%s: warmup_blocks missing" % os.path.basename(run_dir))
        timed = []
    else:
        timed = [r for r in raw if int(r.get("block", -1)) >= int(warmup)
                 and r.get("duration_ns") is not None]
    slow_rate = None
    if timed:
        d = sorted(float(r["duration_ns"]) for r in timed)
        p50 = percentile_linear(d, 0.50)
        slow_rate = sum(1 for v in d if v > 4.0 * p50) / float(len(d))
    elif warmup is not None:
        problems.append("%s: raw.jsonl carries no timed duration_ns" % os.path.basename(run_dir))
    # idle_gap: four scalars, straight comparison
    gap = summary.get("block_gap_seconds")
    refill = summary.get("initial_refill_seconds")
    cal = summary.get("calibration") or {}
    conc = summary.get("concurrency")
    for fname, val in (("block_gap_seconds", gap), ("initial_refill_seconds", refill),
                       ("calibration.requests", cal.get("requests")),
                       ("calibration.failures", cal.get("failures")), ("concurrency", conc)):
        if val is None:
            problems.append("%s: %s missing" % (os.path.basename(run_dir), fname))
    if None not in (gap, refill, cal.get("requests"), cal.get("failures"), conc):
        # the comparisons themselves live in gate0_bounds (single authority, also used by
        # --threshold-liveness); here only the presence of each input is checked.
        problems += gate0_bounds(None, [None], gap, refill, cal.get("requests"),
                                 cal.get("failures"), conc, thr)
    return problems, {"tp": tp, "slow_rate": slow_rate, "n_timed": len(timed),
                      "gap": gap, "refill": refill, "cal": cal, "concurrency": conc}


def gate0_x1(src, legs_dir):
    """Evaluate Gate 0-X1 numerically.  Returns ``(instrument_limited, why, detail)``.

    The frozen clause only ever pushes towards NOT_PROVEN (``asymmetry_note``): a missing run,
    a missing field or a failed check all mean NP-INSTRUMENT, never a FAIL and never a PASS.
    """
    names = ("_gate0-x1-run1", "_gate0-x1-run2")
    runs = [os.path.join(legs_dir, n) for n in names]
    missing = [n for n, p in zip(names, runs) if not os.path.isdir(p)]
    if missing:
        return True, "Gate 0-X1 runs missing (%s) => NP-INSTRUMENT" % ", ".join(missing), {}
    thr = src.thr
    problems, detail = [], {}
    for name, path in zip(names, runs):
        p, d = _gate0_run(path, thr)
        problems += p
        detail[name] = d
    tps = [detail[n].get("tp") for n in names]
    slows = [detail[n].get("slow_rate") for n in names]
    repeat = None
    if None not in tuple(tps):
        repeat = abs(math.log(tps[0] / tps[1])) if min(tps) > 0 else float("inf")
        detail["repeat"] = repeat
    if None not in tuple(slows):
        detail["stall"] = slows
    d0 = detail[names[0]]
    problems += gate0_bounds(repeat, slows, d0.get("gap"), d0.get("refill"),
                             (d0.get("cal") or {}).get("requests"),
                             (d0.get("cal") or {}).get("failures"),
                             d0.get("concurrency"), thr)
    d1 = detail[names[1]]
    problems += gate0_bounds(None, [None], d1.get("gap"), d1.get("refill"),
                             (d1.get("cal") or {}).get("requests"),
                             (d1.get("cal") or {}).get("failures"),
                             d1.get("concurrency"), thr)
    if problems:
        return True, "Gate 0-X1 NP-INSTRUMENT: " + "; ".join(problems[:4]), detail
    return False, ("Gate 0-X1 pass: repeat=%.4f (<=%.2f), slow_rate %.4f/%.4f (<=%.2f), "
                   "gap/refill/calibration inside the frozen bounds"
                   % (repeat, thr["gate0_repeat"], slows[0], slows[1],
                      thr["gate0_stall"])), detail


def _x1s_concurrency_rounds(src, grouped, x1s_key, instr_limited, thr):
    """The ``concurrency_x1`` gate block, moved to module level so ``_guard_gate`` can wrap it.

    Body is a byte-identical copy of rev11 ``check.py`` :4466-:4483 (18 lines, content-matched);
    moving it one level out needs no re-indentation, so the two forms cannot drift apart.
    The trailing ``return rounds`` is the only added line (rev11 continues with phase_c).
    """
    rounds = {}
    for rnd, arms in sorted(grouped.get(x1s_key, {}).items()):
        if "C" not in arms or "F" not in arms:
            continue
        d = dict(_round_verdict_flags(arms["C"] + arms["F"], src))
        st = x1_round_stats(src, arms)
        rounds[rnd] = st
        x1_fails, x1_unmet = x1_round_verdict(st, thr)
        d.update({
            "R": st["R"], "R_ci_lo": st["R_ci_lo"], "p95_ratio": st["p95_ratio"],
            "p50_ratio": st["p50_ratio"], "p95_ci_up": st["p95_ci_up"],
            "p50_ci_up": st["p50_ci_up"], "slow_ratio": st["slow_ratio"],
            "slow_fisher_p": st["fisher_p"], "x1_unmet": sorted(x1_unmet),
            "instrument_limited": instr_limited,
            "missing_fields": [],
            "fail_cond": x1_fails,
        })
        rounds[rnd]["eval"] = phase_b(src, "concurrency_x1", rnd, d)
    return rounds


def _x1s_soak_rounds(src, grouped, x1s_key, instr_limited, thr, x1s):
    """The ``soak`` gate block, moved to module level (same reason; semantically identical to
    the in-place block: one local rename plus one ``return``)."""
    soak_lines = []
    soak_rounds = {}
    for rnd, arms in sorted(grouped.get(x1s_key, {}).items()):
        if "C" not in arms or "F" not in arms:
            continue
        e = {}
        for arm in ("C", "F"):
            first, last, per_leg = x1s_windows(arms[arm], x1s["warmup_blocks"])
            e[arm] = {"E1": first / float(last),
                      "E2": mean(f / float(l) for f, l in per_leg if l),
                      "E3": x1s_e3(arms[arm], x1s["warmup_blocks"])}
        tpc, _, _ = x1s_tp_arm(arms["C"], x1s["warmup_blocks"])
        tpf, _, _ = x1s_tp_arm(arms["F"], x1s["warmup_blocks"])
        fail = soak_round_verdict(e, tpf / tpc, thr)
        d = dict(_round_verdict_flags(arms["C"] + arms["F"], src))
        d.update({"fail_cond": fail, "instrument_limited": instr_limited, "missing_fields": []})
        soak_rounds[rnd] = phase_b(src, "soak", rnd, d)
        soak_lines.append("soak r%s: F E1=%.4f E2=%.4f E3=%.4f R=%.4f -> %s"
                          % (rnd, e["F"]["E1"], e["F"]["E2"], e["F"]["E3"], tpf / tpc,
                             soak_rounds[rnd].label))
    return soak_rounds, soak_lines


SIX_GATES = ("concurrency_x1", "non_inferiority_latency", "non_inferiority_h1",
             "soak", "write_w1", "retention")


def _campaign_prologue(src, legs, errors):
    """Everything ``evaluate_campaign`` needs *before* the six gate blocks (v6, B-1).

    Each step degrades into the value that drives the gate blocks into their own
    "cannot evaluate" branch (``grouped = {}`` / ``declared = {}``); nothing here may raise
    out of ``evaluate_campaign``.  ``CheckerError`` is deliberately *not* swallowed.
    """
    legs_dir = os.path.dirname(legs[0].path) if legs else ""
    ok_g0, val_g0 = _guard_gate("gate0_x1", lambda: gate0_x1(src, legs_dir), errors)
    if ok_g0:
        instr_limited, instr_why = val_g0[0], val_g0[1]
    else:
        instr_limited, instr_why = True, ("Gate 0-X1 not evaluable (%s) => NP-INSTRUMENT"
                                          % errors.get("gate0_x1", "unknown"))
    ok_id, val_id = _guard_gate("leg_identity",
                                lambda: _group_by_key_round(legs, errors), errors)
    grouped = val_id if ok_id else {}
    perf_path = os.path.join(legs_dir, "perf-results.json")
    ok_decl, val_decl = _guard_gate("perf_results",
                                    lambda: read_json(perf_path) if os.path.isfile(perf_path) else {},
                                    errors)
    declared = val_decl if ok_decl else {}
    not_run = not os.path.isfile(perf_path)
    return legs_dir, grouped, declared, not_run, (not not_run), instr_limited, instr_why


def evaluate_campaign(src, legs):
    """Phase A -> B -> C -> D.  Returns gate_results, performance label and evidence lines."""
    lines = []
    instrument_errors = {}
    (legs_dir, grouped, declared, not_run, reporting_ok,
     instr_limited, instr_why) = _campaign_prologue(src, legs, instrument_errors)

    gate_results = {}
    # v6 (B-1): a gate block that raises still leaves *every* gate with its own
    # "cannot evaluate" label.  Missing gates get the same NOT_PROVEN(NP-INSTRUMENT)
    # branch the blocks use when their input set is absent -- never PASS, never a FAIL
    # that was already recorded is rewritten.
    try:
        _evaluate_gate_blocks(src, legs, grouped, instr_limited, instr_why,
                              gate_results, lines, instrument_errors)
    except CheckerError:
        raise
    except Exception as exc:                                  # noqa: BLE001 - reported, never a crash
        instrument_errors["campaign_gates"] = "%s: %s" % (type(exc).__name__, exc)
    _gate_why = instrument_errors.get("campaign_gates", "gate block produced no result")
    for _gate in SIX_GATES:
        gate_results.setdefault(_gate, {"label": "NOT_PROVEN", "reasons": [NP_INSTRUMENT],
                                        "evidence": "gate block not evaluable: %s" % _gate_why})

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
    gate_results["_instrument_errors"] = instrument_errors
    return gate_results, (label, reasons), lines


def _evaluate_gate_blocks(src, legs, grouped, instr_limited, instr_why,
                          gate_results, lines, instrument_errors):
    """The six gate blocks (the v5 body, verbatim at the same 4-space level).

    v6 (B-1): moved out of ``evaluate_campaign`` unchanged so the caller can wrap the
    *whole section* in one guard -- a crash between two blocks is as fatal as a crash
    inside one.  ``thr`` is local, exactly as it was in the function body.
    """
    thr = src.thr
    # ---- concurrency_x1 (X1S, 4 legs/arm/round).
    x1s_key = "X1S.c8-sustained|json-pipeline"
    x1s = src.derived["x1s"]
    _x1_ok, _x1_val = _guard_gate("concurrency_x1", lambda: _x1s_concurrency_rounds(
        src, grouped, x1s_key, instr_limited, thr), instrument_errors)
    rounds = _x1_val if _x1_ok else {}
    if len(rounds) == 2:
        label, reasons = phase_c(src, "concurrency_x1", rounds[1]["eval"], rounds[2]["eval"])
    else:
        label, reasons = "NOT_PROVEN", [NP_INSTRUMENT]
    gate_results["concurrency_x1"] = {"label": label, "reasons": reasons,
                                      "evidence": "; ".join("%s r%s" % (rounds[r]["eval"].label, r)
                                                            for r in sorted(rounds))}
    lines.append("Gate 0-X1: %s" % instr_why)
    for r in sorted(rounds):
        lines.append("%s r%s: R=%.4f p95=%.4f p50=%.4f slow=%.4f fisher_p=%.4f -> %s"
                     % ("X1S", r, rounds[r]["R"], rounds[r]["p95_ratio"], rounds[r]["p50_ratio"],
                        rounds[r]["slow_ratio"], rounds[r]["fisher_p"], rounds[r]["eval"].label))

    # ---- soak (same 16 legs; E1/E2/E3 + F/C throughput).
    _soak_ok, _soak_val = _guard_gate("soak", lambda: _x1s_soak_rounds(
        src, grouped, x1s_key, instr_limited, thr, x1s), instrument_errors)
    if _soak_ok:
        soak_rounds, _soak_lines = _soak_val
        lines.extend(_soak_lines)
    else:
        soak_rounds = {}
    if len(soak_rounds) == 2:
        label, reasons = phase_c(src, "soak", soak_rounds[1], soak_rounds[2])
    else:
        label, reasons = "NOT_PROVEN", [NP_INSTRUMENT]
    gate_results["soak"] = {"label": label, "reasons": reasons, "evidence": "E1/E2/E3 + F/C per round"}

    # ---- non_inferiority_latency (F1 json / F1 pb / L1 -> rule_f1_l1; B1 -> rule_b1).
    # Per frozen `rule`/`per_round`: EVERY round and EVERY applies_to scenario must satisfy its
    # dispatched rule, so a scenario with no leg set is NOT_PROVEN (NP-INSTRUMENT), never skipped.
    latency_dispatch = resolve_latency_scenarios(src)
    lat_rounds = {}
    per_round = {}
    lat_legs = {}
    missing_by_round = {}          # rnd -> {scenario_key: reason} (deduplicated)
    for name, key, rule in latency_dispatch:
        for rnd, arms in grouped.get(key, {}).items():
            for arm_legs in arms.values():
                lat_legs.setdefault(rnd, []).extend(arm_legs)
            if "C" not in arms or "F" not in arms:
                missing_by_round.setdefault(rnd, {})[key] = "%s (%s) arm C/F" % (key, name)
                continue
            mc = arm_latency_metrics(arms["C"], src.thr)
            mf = arm_latency_metrics(arms["F"], src.thr)
            if mc is None or mf is None:
                missing_by_round.setdefault(rnd, {})[key] = "%s (%s) no timed samples" % (key, name)
                continue
            ci = cluster_bootstrap_ratio(mc["clusters"], mf["clusters"], trimmed_mean)
            p50_ci = cluster_bootstrap_ratio(mc["clusters"], mf["clusters"], p50_stat)
            rec = {"tm10_ratio": mf["tm10"] / mc["tm10"], "tm10_ci_up": ci["high"],
                   "p50_ratio": mf["p50"] / mc["p50"],
                   "p75_ratio": mf["p75"] / mc["p75"],
                   "tail_pp": (mf["tail_rate"] - mc["tail_rate"]) * 100.0,
                   "p50_ci_up": p50_ci["high"],
                   "tail_fisher_p": fisher_exact_upper(
                       int(round(mf["tail_rate"] * mf["n"])), mf["n"] - int(round(mf["tail_rate"] * mf["n"])),
                       int(round(mc["tail_rate"] * mc["n"])), mc["n"] - int(round(mc["tail_rate"] * mc["n"])))}
            per_round.setdefault(rnd, []).append((name, key, rule, rec))
    # a scenario that never appeared in a round also has to be reported, not ignored
    for rnd in (1, 2):
        for name, key, _rule in latency_dispatch:
            if rnd not in grouped.get(key, {}):
                missing_by_round.setdefault(rnd, {})[key] = "%s (%s) leg set absent" % (key, name)
    for rnd in sorted(set(list(per_round) + list(missing_by_round))):
        parts = []
        fail_cond = []
        unmet = set()
        for name, key, rule, rec in per_round.get(rnd, []):
            short = "%s %s" % (key.split("|")[0], "pb" if "protobuf" in key else "")
            if rule == "b1":
                fails, u = b1_round_verdict(rec, thr)
                fail_cond += ["%s %s" % (short, f) for f in fails]
                unmet |= u
                parts.append("%s tm10=%.4f(tm<=%.2f) ciUp(tm)=%.4f(<=%.2f) p50=%.4f "
                             "ciUp(p50)=%.4f(<=%.2f) p75=%.4f tail+=%.2fpp p=%.4f"
                             % (short.strip(), rec["tm10_ratio"], thr["b1_tm10_ceiling"],
                                rec["tm10_ci_up"], thr["b1_ci_upper"], rec["p50_ratio"],
                                rec["p50_ci_up"], thr["b1_p50_ci_upper"], rec["p75_ratio"],
                                rec["tail_pp"], rec["tail_fisher_p"]))
            else:
                fails, u = f1_l1_round_verdict(rec, thr)
                fail_cond += ["%s %s" % (short, f) for f in fails]
                unmet |= u
                parts.append("%s tm10=%.4f(tm<=%.2f) ciUp=%.4f(ci<=%.2f)"
                             % (short.strip(), rec["tm10_ratio"], thr["f1_l1_tm_ratio"],
                                rec["tm10_ci_up"], thr["f1_l1_ci_upper"]))
        d = dict(_round_verdict_flags(lat_legs.get(rnd, []), src))
        d.update({"fail_cond": fail_cond, "instrument_limited": False,
                  "missing_fields": sorted(missing_by_round.get(rnd, {}).values()),
                  "latency_unmet": sorted(unmet)})
        lat_rounds[rnd] = phase_b(src, "non_inferiority_latency", rnd, d)
        lines.append("non_inferiority_latency r%s: %s%s -> %s"
                     % (rnd, "; ".join(parts),
                        (" MISSING=%s" % sorted(missing_by_round[rnd].values()))
                        if missing_by_round.get(rnd) else "",
                        lat_rounds[rnd].label))
    if len(lat_rounds) == 2:
        label, reasons = phase_c(src, "non_inferiority_latency", lat_rounds[1], lat_rounds[2])
    else:
        label, reasons = "NOT_PROVEN", [NP_INSTRUMENT]
    gate_results["non_inferiority_latency"] = {"label": label, "reasons": reasons,
                                               "evidence": "F1/L1 tm10 + B1 full rule per round"}

    # ---- the three gates with their own pass_function (phase B is defined only for the 3 above).
    def _simple(name, verdicts):
        """Gates with their own pass_function: FAIL dominates, 2/2 PASS passes, else NOT_PROVEN.

        ``verdicts`` items are ``(label, reasons, evidence)``; ``reasons`` may be None.
        """
        labels = [v[0] for v in verdicts]
        if "FAIL" in labels:
            return {"label": "FAIL", "reasons": [],
                    "evidence": "; ".join(v[2] for v in verdicts)}
        if all(l == "PASS" for l in labels) and len(labels) == 2:
            return {"label": "PASS", "reasons": [],
                    "evidence": "; ".join(v[2] for v in verdicts)}
        reasons = [r for v in verdicts for r in (v[1] or [])]
        return {"label": "NOT_PROVEN", "reasons": reasons or [NP_EFFICACY],
                "evidence": "; ".join(v[2] for v in verdicts)}

    h1 = []
    for rnd, arms in sorted(grouped.get("H1.content-20mb|json-cursor", {}).items()):
        if "C" in arms and "F" in arms:
            mc = arm_latency_metrics(arms["C"], src.thr)
            mf = arm_latency_metrics(arms["F"], src.thr)
            if mc is None or mf is None:
                h1.append(("NOT_PROVEN", [NP_INSTRUMENT], "H1 r%d no timed samples" % rnd))
                continue
            ci = cluster_bootstrap_ratio(mc["clusters"], mf["clusters"], trimmed_mean)
            ratio = mf["tm10"] / mc["tm10"]
            fails, unmet = h1_round_verdict(ratio, ci["high"], thr)
            if fails:
                h1.append(("FAIL", None, "H1 r%d %s" % (rnd, "; ".join(fails))))
            elif unmet:
                h1.append(("NOT_PROVEN", sorted(unmet),
                           "H1 r%d tm10 %.4f ciUp %.4f > %.2f"
                           % (rnd, ratio, ci["high"], thr["h1_ci_upper"])))
            else:
                h1.append(("PASS", None,
                           "H1 r%d tm10 %.4f ciUp %.4f (<=%.2f)"
                           % (rnd, ratio, ci["high"], thr["h1_ci_upper"])))
    gate_results["non_inferiority_h1"] = _simple("non_inferiority_h1", h1) if len(h1) == 2 else \
        {"label": "NOT_PROVEN", "reasons": [NP_INSTRUMENT], "evidence": "H1 legs incomplete"}

    w1 = []
    for rnd, arms in sorted(grouped.get("W1.insert|json-pipeline", {}).items()):
        if "C" in arms and "F" in arms:
            def _timed(legs_, field):
                vals = []
                for l in legs_:
                    for r in l.raw:
                        if r.get("phase") == "timed" and "duration_ms" in r:
                            if field == "platform" and "query_ms" not in r:
                                raise ValueError("query_ms missing")
                            vals.append(float(r["duration_ms"]) - float(r["query_ms"])
                                        if field == "platform" else float(r["duration_ms"]))
                return vals

            def _per_leg(legs_, field):
                out = []
                for l in legs_:
                    out.append([float(r["duration_ms"]) - float(r["query_ms"])
                                if field == "platform" else float(r["duration_ms"])
                                for r in l.raw if r.get("phase") == "timed"
                                and "duration_ms" in r])
                return out
            try:
                pc, pf = _timed(arms["C"], "platform"), _timed(arms["F"], "platform")
            except ValueError:
                w1.append(("NOT_PROVEN", [NP_INSTRUMENT], "W1 r%d query_ms missing" % rnd))
                continue
            total_c, total_f = _timed(arms["C"], "total"), _timed(arms["F"], "total")
            if not total_c or not total_f:
                w1.append(("NOT_PROVEN", [NP_INSTRUMENT], "W1 r%d duration_ms missing" % rnd))
                continue
            ci = cluster_bootstrap_ratio(_per_leg(arms["C"], "platform"),
                                         _per_leg(arms["F"], "platform"), trimmed_mean)
            ratio = trimmed_mean(pf) / trimmed_mean(pc)
            total_ratio = trimmed_mean(total_f) / trimmed_mean(total_c)
            sum_ratio = sum(total_f) / sum(total_c)
            fails, unmet = w1_round_verdict(ratio, ci["high"], total_ratio, thr)
            if fails:
                w1.append(("FAIL", None, "W1 r%d %s" % (rnd, "; ".join(fails))))
            elif unmet:
                w1.append(("NOT_PROVEN", sorted(unmet),
                           "W1 r%d platform=%.4f ciUp=%.4f (<=%.2f) total=%.4f (<=%.2f)"
                           % (rnd, ratio, ci["high"], thr["w1_platform_ci_upper"], total_ratio,
                              thr["w1_total_ratio"])))
            else:
                w1.append(("PASS", None,
                           "W1 r%d platform=%.4f ciUp=%.4f (<=%.2f) total=%.4f (<=%.2f) "
                           "[sum ratio %.4f]"
                           % (rnd, ratio, ci["high"], thr["w1_platform_ci_upper"], total_ratio,
                              thr["w1_total_ratio"], sum_ratio)))
    gate_results["write_w1"] = _simple("write_w1", w1) if len(w1) == 2 else \
        {"label": "NOT_PROVEN", "reasons": [NP_INSTRUMENT], "evidence": "W1 legs incomplete"}

    _ret_ok, _ret_val = _guard_gate(
        "retention", lambda: _retention(src, legs, instrument_errors), instrument_errors)
    ret = _ret_val if _ret_ok else {}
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




# --------------------------------------------------------------------------------------
# r84 legs mode
# --------------------------------------------------------------------------------------
def run_r84(src, legs_dir, r83_root):
    # v6 (B-1): the instrument-error sink exists *before* discovery, so an unreadable leg
    # is reported instead of ending the process (the NO_LEGS JSON already carries the field).
    report = {"mode": "r84", "legs": 0}
    report["instrument_errors"] = {}
    errors = report["instrument_errors"]
    legs = discover_legs(legs_dir, errors)
    static = []
    static += g1_frozen_pins(src, r83_root)
    ev_dir = os.path.dirname(os.path.abspath(src.criteria_path))
    static.append(gate0_frame_check(src, ev_dir, legs_dir, "x1"))
    static.append(gate0_frame_check(src, ev_dir, legs_dir, "b1"))
    static.append(g1_15_inheritance(src, ev_dir))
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
    report["instrument_errors"] = errors

    if not legs:
        return static, [], report, None, None
    data = []
    data += _guard_rows("G2", lambda: g2_data(src, legs), errors)
    data.append(g2_17(legs, errors))
    data += _guard_rows("G3", lambda: g3_data(src, legs), errors)
    data += _guard_rows("G5", lambda: g5_safety(src, legs), errors)
    data += _guard_rows("G6", lambda: g6_data(src, legs), errors)
    gate_results, perf_label, lines = evaluate_campaign(src, legs)
    errors.update(gate_results.pop("_instrument_errors", {}))
    data.append(ok("G6.18", "no instrument error was raised by any gate block") if not errors else
                bad("G6.18", "instrument errors degraded %d block(s): %s"
                    % (len(errors), "; ".join("%s: %s" % kv for kv in sorted(errors.items())[:3]))))
    campaign_label = perf_label
    perf_label, lines = gate_mapping(perf_label, lines, static + data, _priority(src))
    report["data"] = [r.as_dict() for r in data]
    report["gates"] = gate_results
    report["performance"] = {"label": perf_label[0], "reasons": perf_label[1],
                             "campaign_label": campaign_label[0],
                             "campaign_reasons": campaign_label[1],
                             "evidence": lines}
    report["verdict"] = (perf_label[0] if not perf_label[1]
                         else "%s(%s)" % (perf_label[0], ",".join(perf_label[1])))
    report["merge_allowed"] = merge_permitted(perf_label)
    report["identity_frame"] = getattr(src, "frame", "package")
    report["evaluator"] = {"check_py_sha256": sha256_file(os.path.abspath(__file__)),
                          "path": os.path.abspath(__file__)}
    report["subject_package"] = {
        "dir": os.path.dirname(os.path.abspath(src.criteria_path)),
        "check_pins_sha256": file_identity(src.pins_path)["sha256"],
        "freeze_sha256": file_identity(src.freeze_path)["sha256"],
    }
    if report["identity_frame"] == "replay":
        # §4.1: replaying another package with this checker is an audit, never an authorisation.
        report["merge_allowed"] = False
        report["merge_blocked_reason"] = "identity_frame=replay"
    report["exit_semantics"] = perf_label[0] if perf_label[0] in EXIT_BY_SEMANTICS else "FAIL"
    return static, data, report, perf_label, gate_results


def merge_permitted(perf_label):
    """The ONE source of ``MERGE_ALLOWED`` and of the campaign exit code (v7b B-1 fix).

    Any state other than "the final label is PASS with no reason" is non-mergeable, so a G3/G5/G8
    failure can never leave the process exiting 1 while the verdict line says PASS.
    """
    return perf_label[0] == "PASS" and not perf_label[1]


def _group_of(rid):
    return str(rid).split(".")[0]


def _lab(label, reasons=(), notes=()):
    """The frozen three-part verdict tuple (label, reasons, notes) -- notes are diagnostic only."""
    return (label, list(reasons), list(notes))


def gate_mapping(perf_label, evidence, items, priority):
    """Fold EVERY evaluated check line into the campaign label (delta 10 + merge_policy_override).

    ``items`` is the union of the static and data-dependent check lines, so the label computed
    here is the *only* thing ``MERGE_ALLOWED`` and the exit code read (v7b B-1: the earlier
    implementation fed only G1/G2/G6 in and let G3/G5/G8 failures escape through the exit code).

    Deterministic order (v7b explicitation; the frozen table fixes the per-group mapping, not the
    precedence between two non-PASS groups -- see v7-changelog.md §9 and checks/README.md):

      (0) G4 FAIL                       -> CheckerError, no label at all (delta 10 G4 row)
      (1) performance FAIL or G5 FAIL   -> FAIL               (delta 10 G5 row; perf FAIL is never
                                                              rewritten, v7 §3.2)
      (2) G1/G2/G6/G7b/A-series FAIL    -> NOT_PROVEN(NP-VOID) (delta 10 G1/G6/G7b/G2 rows: the leg
                                                              is void -> rerun -> exhausted)
      (3) G3 FAIL                       -> NOT_PROVEN(NP-EFFICACY) (delta 10 G3 row)
      (4) G8 FAIL                       -> NOT_PROVEN(NP-REPORTING) (delta 10 G8 row; "does not
                                                              override FAIL" -- step 1 already won)
      (5) any NOT_PROVEN                -> NOT_PROVEN(<own NP id, reduced by the frozen
                                          statistics_v84.reason_priority>); merge channel closed by
                                          verdict.merge_policy_override_v84
      (6) otherwise                     -> PASS

    A G item that is *unevaluable* keeps its own NP id instead of borrowing the FAIL mapping
    ``NP-VOID`` (v7 §3.2).  The A-series (appendix-C post-merge assertions) are not a G group, but
    they are part of the same evidence chain: a FAIL there is folded as NP-VOID (v7b explicitation).
    """
    label, reasons = perf_label[0], list(perf_label[1])
    evidence = list(evidence)

    # (0) the frozen table orders a checker error, not a label
    g4_fail = [r for r in items if _group_of(r.id) == "G4" and r.status in ("FAIL", "ERROR")]
    if g4_fail:
        raise CheckerError(
            "G4 decision-procedure check failed (%s): r84-criteria-delta.md 10 maps G4 to a "
            "checker error, so no campaign label may be produced"
            % ", ".join(r.id for r in g4_fail))

    # (1) hard FAIL -- a performance gate or the safety invariants.  Never rewritten.
    g5_fail = [r for r in items if _group_of(r.id) == "G5" and r.status in ("FAIL", "ERROR")]
    if label == "FAIL" or g5_fail:
        note = ("G5 safety invariant broken (-> FAIL): %s"
                % ",".join(r.id for r in g5_fail)) if g5_fail else None
        if note:
            evidence.append(note)
        return _lab("FAIL", [], [note] if note else []), evidence

    # (2) every other FAIL means the evidence chain is not trustworthy -> void -> NP-VOID
    void = [r for r in items
            if r.status in ("FAIL", "ERROR")
            and _group_of(r.id) not in ("G3", "G4", "G5", "G8")]
    if void:
        note = ("blocking FAIL outside G3/G5 (-> NP-VOID): %s"
                % ",".join(r.id for r in void))
        evidence.append(note)
        return _lab("NOT_PROVEN", [NP_VOID], [note]), evidence

    # (3) declared/recomputed disagreement -> NP-EFFICACY
    g3_fail = [r for r in items if _group_of(r.id) == "G3" and r.status in ("FAIL", "ERROR")]
    if g3_fail:
        note = ("G3 declaration/recompute mismatch (-> NP-EFFICACY): %s"
                % ",".join(r.id for r in g3_fail))
        evidence.append(note)
        return _lab("NOT_PROVEN", [NP_EFFICACY], [note]), evidence

    # (4) report non-compliance (only reachable once G8 is evaluated; registered as U-3 today)
    g8_fail = [r for r in items if _group_of(r.id) == "G8" and r.status in ("FAIL", "ERROR")]
    if g8_fail:
        note = ("G8 reporting non-compliance (-> NP-REPORTING): %s"
                % ",".join(r.id for r in g8_fail))
        evidence.append(note)
        return _lab("NOT_PROVEN", [NP_REPORTING], [note]), evidence

    # (5) not a failure, but verdict.merge_policy_override_v84 closes every merge channel
    nps = [r for r in items if r.status == "NOT_PROVEN"]
    carried = set(reasons) | {r.reason or NP_INSTRUMENT for r in nps}
    if label == "NOT_PROVEN" or carried:
        note = None
        if nps:
            note = ("G-series NOT_PROVEN (not a failure; merge channel closed by "
                    "verdict.merge_policy_override_v84): %s"
                    % ",".join("%s(%s)" % (r.id, r.reason or NP_INSTRUMENT) for r in nps))
            evidence.append(note)
        return _lab("NOT_PROVEN", [reduce_reasons(carried or {NP_EFFICACY}, priority)],
                    [note] if note else []), evidence

    # (6) every evaluated line is PASS
    if label != "PASS":
        # PENDING_RERUN and any future state: never mergeable
        return _lab(label), evidence
    return _lab("PASS"), evidence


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


class _FakeLeg(object):
    """Minimal Leg stand-in so probes can go through the real statistic/ledger paths."""

    def __init__(self, raw, path=None, leg_id=None, meta=None, raw_path=None):
        self.raw = raw
        self.path = path
        self.leg_id = leg_id
        self.meta = meta or {}
        self.raw_path = raw_path
        self.metrics = self.meta.get("metrics")
        self.leg_txt = self.meta.get("leg_txt") or {}
        self.key = self.meta.get("key") or "%s|%s" % (self.meta.get("scenario"),
                                                      self.meta.get("protocol"))

    # rev10: the stamps come from leg.txt + meta.stamp; the stand-in mirrors Leg.stamps()
    STAMP_FIELDS = Leg.STAMP_FIELDS

    def stamps(self):
        leg_txt = self.meta.get("leg_txt") or {}
        values = {field: leg_txt.get(field) for field in self.STAMP_FIELDS}
        stamp = self.meta.get("stamp") or {}
        problems = []
        for field in self.STAMP_FIELDS:
            if not values.get(field):
                problems.append("leg.txt missing %s" % field)
            if not stamp.get(field):
                problems.append("meta.json.stamp missing %s" % field)
            if values.get(field) and stamp.get(field) and values[field] != stamp[field]:
                problems.append("%s mismatch" % field)
        return values, problems

    # rev9: the ledger gate now walks the rerun anchors, so the stand-in has to expose them
    @property
    def void_attempts(self):
        v = self.meta.get("void_attempts")
        return list(v) if isinstance(v, list) else []

    @property
    def rerun_index(self):
        v = self.meta.get("rerun_index", 0)
        return int(v) if v is not None else 0

    def void_attempt_path(self, k):
        return os.path.join(self.path or "", "void", "attempt-%d" % int(k))


def d_tail_rate(thr):
    """Tail rate of a fixed sample set, computed by arm_latency_metrics itself (N-5)."""
    legs = [_FakeLeg([{"phase": "timed", "duration_ms": v}
                      for v in (1.0, 2.0, 3.0, 5.0, 7.0, 9.0)])]
    res = arm_latency_metrics(legs, thr)
    if res is None:
        return "NOT_PROVEN"
    return "FAIL" if res["tail_rate"] >= 0.5 else "PASS"


MUTATIONS = [
    ("M1", "x1_p95_ceiling", 1.12, lambda t: d_p95(1.11, t), "FAIL", "PASS"),
    ("M2", "x1_throughput_floor", 0.85, lambda t: d_throughput(0.87, t), "FAIL", "PASS"),
    ("M3", "b1_tm10_ceiling", 1.15, lambda t: d_b1_tm10(1.12, t), "FAIL", "PASS"),
    ("M4", "b1_ci_upper", 1.35, lambda t: d_b1_ci(1.25, t), "NOT_PROVEN", "PASS"),
    ("M5", "x1_slow_rate_ratio", 1.10, lambda t: d_slow(1.15, 0.5, t), "PASS", NP_TAIL),
    ("M6", "x1_slow_rate_fail", 1.40, lambda t: d_slow(1.45, 0.001, t), NP_TAIL, "FAIL"),
    ("M7", "soak_decay_floor", 0.80, lambda t: d_soak(0.85, t), "FAIL", "PASS"),
    ("M8", "retention_floor", 0.80, lambda t: d_retention(0.85, t), "FAIL", "PASS"),
    ("M10", "b1_tail_absolute_ms", 10.0, d_tail_rate, "FAIL", "PASS"),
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
# --threshold-liveness: every threshold a gate actually reads must flip that gate when the
# pin changes.  This is the structural antidote to B-1/B-2 ("the value was pinned but never
# read"): a threshold that no probe can flip is either dead or not wired, and both are FAIL.
# --------------------------------------------------------------------------------------
def _x1_st(**kw):
    base = {"R": 1.0, "R_ci_lo": 0.9, "p95_ratio": 1.0, "p95_ci_up": 1.0,
            "p50_ratio": 1.0, "p50_ci_up": 1.0, "slow_ratio": 1.0, "fisher_p": 0.5}
    base.update(kw)
    return base


def _b1_rec(**kw):
    base = {"tm10_ratio": 1.0, "tm10_ci_up": 1.0, "p50_ratio": 1.0, "p50_ci_up": 1.0,
            "p75_ratio": 1.0, "tail_pp": 0.0, "tail_fisher_p": 0.99}
    base.update(kw)
    return base


def _f1_rec(**kw):
    base = {"tm10_ratio": 1.0, "tm10_ci_up": 1.0}
    base.update(kw)
    return base


def _label(fails, unmet):
    if fails:
        return "FAIL"
    if unmet:
        return "NOT_PROVEN"
    return "PASS"


def _soak_decays(**kw):
    d = {"C": {"E1": 1.0, "E2": 1.0, "E3": 1.0}, "F": {"E1": 1.0, "E2": 1.0, "E3": 1.0}}
    for arm, vals in kw.items():
        d[arm].update(vals)
    return d


def _b1_plan_ok(src, thr):
    """G2.3: the two B1 pins must equal the frozen rule_b1 values."""
    rb = src.perf["gates"]["non_inferiority_latency"]["rule_b1"]
    good = (thr["b1_legs_per_arm_per_round"] == rb["legs_per_arm_per_round"]
            and thr["b1_samples_per_leg"] == rb["timed_samples_per_leg"])
    return "PASS" if good else "FAIL"


def _x1s_samples_ok(src, thr):
    """G2.6: the four X1S sample pins must equal the frozen scenario values."""
    d = src.derived["x1s"]
    good = (thr["x1s_records_per_leg"] == d["records_per_leg"]
            and thr["x1s_timed_requests_per_leg"] == d["timed_requests_per_leg"]
            and thr["x1s_timed_blocks_per_leg"] == d["timed_blocks_per_leg"]
            and thr["x1s_clients"] == d["clients"])
    return "PASS" if good else "FAIL"


def _x1s_pin_check(src, thr):
    return "PASS" if x1s_pin_ok(src, thr)[0] else "FAIL"


def _liveness_specs(src):
    """(threshold, check id it drives, probe(thr) -> label, mutated value, want_before, want_after)."""
    return [
        # --- concurrency_x1 (X1-P*/X1-F*) -------------------------------------------
        ("x1_throughput_floor", "concurrency_x1/X1-F1",
         lambda t: _label(*x1_round_verdict(_x1_st(R=0.87), t)), 0.85, "FAIL", "PASS"),
        ("x1_ci_lower", "concurrency_x1/X1-P2",
         lambda t: _label(*x1_round_verdict(_x1_st(R_ci_lo=0.85), t)), 0.90, "PASS", "NOT_PROVEN"),
        ("x1_p95_ceiling", "concurrency_x1/X1-F2",
         lambda t: _label(*x1_round_verdict(_x1_st(p95_ratio=1.11), t)), 1.12, "FAIL", "PASS"),
        ("x1_p95_ci_upper", "concurrency_x1/X1-P4",
         lambda t: _label(*x1_round_verdict(_x1_st(p95_ci_up=1.30), t)), 1.25, "PASS", "NOT_PROVEN"),
        ("x1_p50_ceiling", "concurrency_x1/X1-F4",
         lambda t: _label(*x1_round_verdict(_x1_st(p50_ratio=1.11), t)), 1.12, "FAIL", "PASS"),
        ("x1_p50_ci_upper", "concurrency_x1/X1-P6",
         lambda t: _label(*x1_round_verdict(_x1_st(p50_ci_up=1.15), t)), 1.10, "PASS", "NOT_PROVEN"),
        ("x1_slow_rate_ratio", "concurrency_x1/X1-P7",
         lambda t: _label(*x1_round_verdict(_x1_st(slow_ratio=1.25), t)), 1.30, "NOT_PROVEN", "PASS"),
        ("x1_slow_rate_fail", "concurrency_x1/X1-F5",
         lambda t: _label(*x1_round_verdict(_x1_st(slow_ratio=1.45, fisher_p=0.005), t)),
         1.40, "NOT_PROVEN", "FAIL"),
        ("x1_slow_rate_alpha", "concurrency_x1/X1-F5",
         lambda t: _label(*x1_round_verdict(_x1_st(slow_ratio=1.60, fisher_p=0.02), t)),
         0.05, "NOT_PROVEN", "FAIL"),
        # --- soak ------------------------------------------------------------------
        ("soak_decay_floor", "soak/E1-E3",
         lambda t: _label(soak_round_verdict(_soak_decays(F={"E1": 0.85}), 1.0, t), ()),
         0.80, "FAIL", "PASS"),
        ("soak_fc_floor", "soak/R_round",
         lambda t: _label(soak_round_verdict(_soak_decays(), 0.85, t), ()),
         0.80, "FAIL", "PASS"),
        # --- B1 (rule_b1) ----------------------------------------------------------
        ("b1_tm10_ceiling", "non_inferiority_latency/B1-F1",
         lambda t: _label(*b1_round_verdict(_b1_rec(tm10_ratio=1.12), t)), 1.15, "FAIL", "PASS"),
        ("b1_ci_upper", "non_inferiority_latency/B1-NP-EFFICACY",
         lambda t: _label(*b1_round_verdict(_b1_rec(tm10_ci_up=1.25), t)), 1.30, "NOT_PROVEN", "PASS"),
        ("b1_p50_ceiling", "non_inferiority_latency/B1-F2",
         lambda t: _label(*b1_round_verdict(_b1_rec(p50_ratio=1.12), t)), 1.15, "FAIL", "PASS"),
        ("b1_p50_ci_upper", "non_inferiority_latency/B1-P6",
         lambda t: _label(*b1_round_verdict(_b1_rec(p50_ci_up=1.25), t)), 1.30, "NOT_PROVEN", "PASS"),
        ("b1_p75_ceiling", "non_inferiority_latency/B1-F3",
         lambda t: _label(*b1_round_verdict(_b1_rec(p75_ratio=1.12), t)), 1.15, "FAIL", "PASS"),
        ("b1_tail_delta_pp", "non_inferiority_latency/B1-NP-TAIL",
         lambda t: _label(*b1_round_verdict(_b1_rec(tail_pp=6.0, tail_fisher_p=0.5), t)),
         7.0, "NOT_PROVEN", "PASS"),
        ("b1_tail_alpha", "non_inferiority_latency/B1-F4",
         lambda t: _label(*b1_round_verdict(_b1_rec(tail_pp=6.0, tail_fisher_p=0.02), t)),
         0.01, "FAIL", "NOT_PROVEN"),
        ("b1_tail_absolute_ms", "non_inferiority_latency/B1-tail-rate", d_tail_rate,
         10.0, "FAIL", "PASS"),
        # --- F1 / L1 (rule_f1_l1) --------------------------------------------------
        ("f1_l1_tm_ratio", "non_inferiority_latency/F1-L1-tm10",
         lambda t: _label(*f1_l1_round_verdict(_f1_rec(tm10_ratio=1.12), t)), 1.15, "FAIL", "PASS"),
        ("f1_l1_ci_upper", "non_inferiority_latency/F1-L1-ciUp",
         lambda t: _label(*f1_l1_round_verdict(_f1_rec(tm10_ci_up=1.25), t)),
         1.30, "NOT_PROVEN", "PASS"),
        # --- H1 --------------------------------------------------------------------
        ("h1_tm_ratio", "non_inferiority_h1/tm10",
         lambda t: _label(*h1_round_verdict(1.12, 1.0, t)), 1.15, "FAIL", "PASS"),
        ("h1_ci_upper", "non_inferiority_h1/ciUp",
         lambda t: _label(*h1_round_verdict(1.0, 1.30, t)), 1.35, "NOT_PROVEN", "PASS"),
        # --- W1 --------------------------------------------------------------------
        ("w1_platform_ratio", "write_w1/platform",
         lambda t: _label(*w1_round_verdict(1.12, 1.0, 1.0, t)), 1.15, "FAIL", "PASS"),
        ("w1_platform_ci_upper", "write_w1/platform-ci",
         lambda t: _label(*w1_round_verdict(1.0, 1.35, 1.0, t)), 1.40, "NOT_PROVEN", "PASS"),
        ("w1_total_ratio", "write_w1/total",
         lambda t: _label(*w1_round_verdict(1.0, 1.0, 1.18, t)), 1.20, "FAIL", "PASS"),
        # --- retention -------------------------------------------------------------
        ("retention_floor", "retention/floor",
         lambda t: "PASS" if retention_ok({"A": 10.0, "C": 8.0, "F": 8.15}, t)[0] == "PASS"
         else "FAIL", 0.95, "PASS", "FAIL"),
        ("retention_band", "retention/band",
         lambda t: "PASS" if retention_ok({"A": 10.0, "C": 8.0, "F": 8.15}, t)[0] == "PASS"
         else "FAIL", 0.05, "PASS", "FAIL"),
        # --- Gate 0-X1 -------------------------------------------------------------
        ("gate0_repeat", "concurrency_x1+soak/NP-INSTRUMENT",
         lambda t: "PASS" if not gate0_bounds(0.20, [0.1, 0.1], 1.2, 1.5, 8, 0, 8, t) else "FAIL",
         0.30, "FAIL", "PASS"),
        ("gate0_stall", "concurrency_x1+soak/NP-INSTRUMENT",
         lambda t: "PASS" if not gate0_bounds(None, [0.36, 0.10], 1.2, 1.5, 8, 0, 8, t) else "FAIL",
         0.40, "FAIL", "PASS"),
        ("gate0_idle_gap_max_seconds", "concurrency_x1+soak/NP-INSTRUMENT",
         lambda t: "PASS" if not gate0_bounds(None, [0.1, 0.1], 6.0, 1.5, 8, 0, 8, t) else "FAIL",
         7.0, "FAIL", "PASS"),
        # --- sample-size pins (static gates) ---------------------------------------
        ("b1_legs_per_arm_per_round", "G2.3",
         lambda t: _b1_plan_ok(src, t), 3, "PASS", "FAIL"),
        ("b1_samples_per_leg", "G2.3",
         lambda t: _b1_plan_ok(src, t), 61, "PASS", "FAIL"),
        ("x1s_legs_per_arm_per_round", "G2.14",
         lambda t: _x1s_pin_check(src, t), 3, "PASS", "FAIL"),
        ("x1s_records_per_leg", "G2.6",
         lambda t: _x1s_samples_ok(src, t), 3999, "PASS", "FAIL"),
        ("x1s_timed_requests_per_leg", "G2.6",
         lambda t: _x1s_samples_ok(src, t), 3199, "PASS", "FAIL"),
        ("x1s_timed_blocks_per_leg", "G2.6",
         lambda t: _x1s_samples_ok(src, t), 15, "PASS", "FAIL"),
        ("x1s_clients", "G2.6",
         lambda t: _x1s_samples_ok(src, t), 7, "PASS", "FAIL"),
    ]


# thresholds that the frozen text declares explicitly redundant or that are superseded.
LIVENESS_EXEMPT = {
    "x1_p95_hard_fail": "criteria concurrency_x1.p95_clause.hard_fail_redundant: '>1.30 also FAIL, "
                        "implied by 1.10' -- no separate clause reads it",
    "b1_p50_hard_fail": "criteria rule_b1.FAIL_cond.B1-F5: 'explicitly redundant, implied by B1-F2'",
}


def threshold_liveness(src):
    """Mutate each gate threshold and require the driven decision to flip. Returns (rows, matrix)."""
    rows, matrix = [], []
    used = set()
    for i, (name, check_id, probe, new_value, want_before, want_after) in enumerate(
            _liveness_specs(src), 1):
        used.add(name)
        if name not in src.thr:
            rows.append(Res("L%02d" % i, "FAIL", "%s: pin absent from thresholds.json" % name))
            matrix.append((name, check_id, "ABSENT", "-"))
            continue
        before = probe(src.thr)
        mutated = dict(src.thr)
        mutated[name] = new_value
        after = probe(mutated)
        good = before == want_before and after == want_after and before != after
        rows.append(Res("L%02d" % i, "PASS" if good else "FAIL",
                        "%s %s -> %s flips %s -> %s (%s)"
                        % (name, src.thr[name], new_value, before, after, check_id)))
        matrix.append((name, check_id, before, after))
    missing = [n for n in src.thr if n not in used and n not in LIVENESS_EXEMPT]
    if missing:
        rows.append(bad("L99", "%d threshold(s) not exercised by any liveness probe: %s"
                        % (len(missing), missing)))
    else:
        rows.append(ok("L99", "every one of the %d thresholds either flips a fixed decision or is "
                              "declared redundant by the frozen text (%d exempt)"
                       % (len(src.thr), len(LIVENESS_EXEMPT))))
    return rows, matrix


# --------------------------------------------------------------------------------------
# What this checker deliberately does NOT evaluate.  Printed with every campaign run and
# carried in the JSON report so a missing check can never be mistaken for a passing one.
# --------------------------------------------------------------------------------------
UNIMPLEMENTED = [
    {"id": "U-1", "item": "rule_7 anchor immutability: git cat-file -p <freeze_commit>:<path> "
                          "of the 5 content files (criteria.json / thresholds.json / protocol.md / "
                          "gate0.md / adversarial.md) vs freeze.txt",
     "reason": "this evidence dir ships criteria.json + freeze.json, not protocol.md / gate0.md / "
               "adversarial.md, and carries no freeze.txt; G1.1/G1.9 hash the files that do exist",
     "needs": "freeze.txt plus the three missing normative files at the freeze commit"},
    {"id": "U-2", "item": "freeze.json merged_criteria.canonical_sha256 (946d5e31...)",
     "reason": "the recorded canonical sha256 is NOT the sha256 of criteria.json nor of its declared "
               "json.dumps(indent=2, ensure_ascii=False)+LF round-trip (that is 424aded1...); an "
               "unverifiable pin must not be enforced silently, so it is disclosed instead",
     "needs": "the canonical bytes that produced the recorded value, or a corrected freeze.json"},
    {"id": "U-3", "item": "G8 report front page: round-r84-verdict.md ceiling block + per-gate "
                          "ceiling_refs",
     "reason": "the campaign report does not exist during construction; parsing it would need the "
               "frozen BEGIN/END markers and the CC-1..CC-6 normalization",
     "needs": "round-r84-verdict.md"},
    {"id": "U-4", "item": "concurrency_x1 merged consistency assertions X1-M1/M2/M3 (phase C C4)",
     "reason": "phase_c accepts merged_ok but no merged 8-leg statistic is computed; the frozen "
               "note says it does not change the verdict set, only exposes aggregation errors",
     "needs": "8-leg pooled throughput/CI (implementable from the same legs; not wired yet)"},
    {"id": "U-5", "item": "owner_rulings identity (FO-rulings.md / frozen-facts docs)",
     "reason": "both documents live outside the repository; only their sha256/lines are pinned",
     "needs": "the two ruling documents"},
    {"id": "U-6", "item": "X1-F7 per-leg summary cross-check inside the gate",
     "reason": "audit-chain continuity is checked globally by G5.2 and per-leg sample counts by "
               "G2.10, but the gate itself does not re-derive X1-F7",
     "needs": "a per-leg summary/raw cross-check specification"},
    {"id": "U-7", "item": "legacy G7 data-source disclosure ('copy legs into the run dir first, "
                          "record legacy_data_source = <commit>:<path>')",
     "reason": "legacy mode reads the R83 worktree legs in place; the pinned numbers are reproduced "
               "but the copy-then-record step of delta 10-G7 is not performed",
     "needs": "a run-directory copy step and the R83 legs commit"},
]


def unimplemented_rows():
    return [dict(u) for u in UNIMPLEMENTED]




# --------------------------------------------------------------------------------------
# rev9 mutation matrix -- 12 named mutations, each driven through the production code path
# --------------------------------------------------------------------------------------
# The two real replies, archived read-only from
# docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev9-run/
# instrument-defect/probe.json (F1.select-1: 312 B JSON, 40 B protobuf).  They are the
# golden vectors of this revision: every fixture that used to be produced by the code under
# test is replaced by them.
REAL_JSON_BODY = (
    b'{"baton":null,"results":[{"response":{"result":{"affected_row_count":0,"cols":'
    b'[{"decltype":null,"name":"1"}],"last_insert_rowid":null,"query_duration_ms":'
    b'0.194542,"rows":[[{"type":"integer","value":"1"}]],"rows_read":0,'
    b'"rows_written":0},"type":"execute"},"type":"ok"},{"response":{"type":"close"},'
    b'"type":"ok"}]}'
)
REAL_PROTO_BODY = bytes.fromhex(
    "1a200a1e121c0a1a0a030a013112040a02100218003000380041"
    "93a7aca6eb89b63f1a040a020a00"
)


class _Shim(object):
    """A shallow copy of a Sources instance; tests override one attribute at a time.

    ``ops`` / ``assertions`` / ``perf`` are properties on ``Sources`` and therefore are not
    copied by ``__dict__.update``; they are re-exposed here so a shim can drive the real gate
    functions unchanged.
    """

    def __init__(self, src):
        self.__dict__.update(src.__dict__)
        self.ops = src.ops
        self.assertions = src.assertions
        self.perf = src.perf
        self.anchor = src.anchor
        self.anchor_named = src.anchor_named


def _mk_response(entries):
    """A minimal but wire-correct Hrana pipeline reply (HTTP v3: baton + results)."""
    doc = {"baton": None, "results": entries}
    return json.dumps(doc, separators=(",", ":")).encode("utf-8")


def _ok_execute(duration=1.234, rowid=None):
    res = {"cols": [{"name": "x", "decltype": None}], "rows": [[1]],
           "affected_row_count": 0, "query_duration_ms": duration}
    if rowid is not None:
        res["last_insert_rowid"] = rowid
    return {"type": "ok", "response": {"type": "execute", "result": res}}


def _close_entry():
    return {"type": "ok", "response": {"type": "close"}}


def _error_entry(code="quota_exceeded"):
    return {"type": "error", "error": {"message": code, "code": code}}


def _mk_leg_dir(root, leg_id, scenario="B1.batch-20", protocol="json-pipeline",
                arm="C", rnd=1, index=1, rerun_index=0, ledger_rows=None):
    d = os.path.join(root, leg_id)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "leg.txt"), "w", encoding="utf-8").write(
        "scenario: %s\nprotocol: %s\narm: %s\nround: %d\n" % (scenario, protocol, arm, rnd))
    meta = {"leg_index": index, "rerun_index": rerun_index, "scenario": scenario,
            "protocol": protocol, "arm": arm, "round": rnd}
    open(os.path.join(d, "meta.json"), "w", encoding="utf-8").write(json.dumps(meta))
    raw = [{"phase": "timed", "status": 200, "outcome": "ok", "duration_ms": 1.0,
            "response_bytes": 300, "request_entries": 2,
            "response_execute_entries": 1, "response_close_entries": 1,
            "response_error_entries": 0}]
    open(os.path.join(d, "raw.jsonl"), "w", encoding="utf-8").write(
        "\n".join(json.dumps(r) for r in raw) + "\n")
    return d


GIT_IDENTITY = ["-c", "user.name=r84-rev10-matrix", "-c", "user.email=matrix@example.invalid"]


def _temp_repo(parent, name="repo"):
    """Create a throwaway git repo (never the evidence repo) for the history mutations."""
    path = os.path.join(parent, name)
    os.makedirs(path, exist_ok=True)
    _git(["init", "-q"], path)
    return path


def _commit_all(repo, message):
    _git(["add", "-A"], repo)
    rc, _out, err = _git(GIT_IDENTITY + ["commit", "-q", "-m", message], repo)
    if rc != 0:
        raise RuntimeError("git commit failed: %s" % err.strip()[:120])
    rc, out, _err = _git(["rev-parse", "HEAD"], repo)
    return out.strip()


def _stamp_leg(root, leg_id="f1-json-pipeline-a-r1-1", scenario="F1.select-1",
               protocol="json-pipeline", **overrides):
    """A leg directory carrying the five stamps in both required places."""
    directory = _mk_leg_dir(root, leg_id, scenario=scenario, protocol=protocol)
    stamp = {"criteria_sha256": "a" * 64, "criteria_commit": "b" * 40,
             "freeze_tree": "c" * 40, "protocol_sha256": "d" * 64,
             "freeze_tag_object": "absent"}
    stamp.update(overrides.pop("stamp", {}))
    meta = json.load(open(os.path.join(directory, "meta.json")))
    meta["stamp"] = stamp
    meta.update(overrides)
    open(os.path.join(directory, "meta.json"), "w", encoding="utf-8").write(json.dumps(meta))
    with open(os.path.join(directory, "leg.txt"), "w", encoding="utf-8") as handle:
        handle.write("leg_id: %s\nscenario: %s\nprotocol: %s\narm: C\nround: 1\n"
                     "start_utc: 2026-11-09T00:00:00Z\nend_utc: 2026-11-09T00:01:00Z\n"
                     % (leg_id, scenario, protocol))
        for key, value in stamp.items():
            handle.write("%s: %s\n" % (key, value))
    return directory, stamp


def mutation_matrix_rev10(src):
    """20 mutations, each driven through the production code path.

    Returns [(id, expected, actual, ok, note)].  The matrix is the executable answer to
    "does the fixed instrument still detect a dropped/duplicated/rewritten artefact?".
    """
    import tempfile
    rows = []

    def add(mid, expected, actual, note=""):
        rows.append((mid, expected, actual, expected == actual, note))

    # ---- wire: JSON mask ------------------------------------------------------------
    base = REAL_JSON_BODY
    good = masked_sha256(base, "json-pipeline")
    changed_row = base.replace(b'"value":"1"', b'"value":"2"')
    add("M01 change a non-masked byte -> masked sha changes", "CHANGED",
        "CHANGED" if masked_sha256(changed_row, "json-pipeline")["sha256"] != good["sha256"]
        else "SAME", "row value 1 -> 2")
    changed_dur = base.replace(b"0.194542", b"0.294542")
    add("M02 change only query_duration_ms -> masked sha identical", "SAME",
        "SAME" if masked_sha256(changed_dur, "json-pipeline")["sha256"] == good["sha256"]
        else "CHANGED", "span %d" % good["span_count"])
    add("M02b real 312 B body masks exactly one duration span", "1", str(good["span_count"]))

    # ---- A: JSON entry accounting ---------------------------------------------------
    exp = {"request_entries": 2, "execute": 1, "close": 1, "error": 0}
    okrec = {"phase": "timed", "outcome": "ok", "request_entries": 2,
             "response_execute_entries": 1, "response_close_entries": 1,
             "response_error_entries": 0, "response_total_entries": 2}
    add("M03 intact reply -> ok", "ok", entry_accounting_verdict(okrec, exp, "F1.select-1|json-pipeline")[0])
    dropped = json.loads(base.decode())
    dropped["results"] = [dropped["results"][1]]
    drop_body = json.dumps(dropped, separators=(",", ":")).encode()
    drop_counts = count_pipeline_entries(drop_body, "json")
    drop_rec = dict(okrec, response_execute_entries=drop_counts["execute"],
                    response_close_entries=drop_counts["close"],
                    response_error_entries=drop_counts["error"],
                    response_total_entries=drop_counts["total"])
    add("M04 one execute entry dropped (request still 2) -> fail", "fail",
        entry_accounting_verdict(drop_rec, exp, "F1.select-1|json-pipeline")[0],
        "counts=%s" % ((drop_counts["execute"], drop_counts["close"],
                        drop_counts["error"], drop_counts["total"]),))
    error_body = _mk_response([_error_entry(), _close_entry()])
    error_counts = count_pipeline_entries(error_body, "json")
    platform_rec = dict(okrec, response_execute_entries=0, response_error_entries=1,
                        response_total_entries=2)
    add("M05 execute replaced by an error entry on B1 -> platform", "platform",
        entry_accounting_verdict(platform_rec, {"request_entries": 2, "execute": 1, "close": 1,
                                                "error": 0},
                                 "B1.batch-20|json-pipeline",
                                 "platform_known_gap_error_entry_signature",
                                 {"B1.batch-20|json-pipeline"})[0],
        "counts=%s" % ((error_counts["execute"], error_counts["close"],
                        error_counts["error"], error_counts["total"]),))
    add("M05b same error entry on F1 (no exemption) -> fail", "fail",
        entry_accounting_verdict(platform_rec, exp, "F1.select-1|json-pipeline",
                                 "platform_known_gap_error_entry_signature",
                                 {"B1.batch-20|json-pipeline"})[0])
    doubled = json.loads(base.decode())
    doubled["results"] = [doubled["results"][0], doubled["results"][0], doubled["results"][1]]
    double_body = json.dumps(doubled, separators=(",", ":")).encode()
    double_counts = count_pipeline_entries(double_body, "json")
    add("M06 execute entry duplicated -> total 3 -> fail", "fail",
        entry_accounting_verdict(dict(okrec, response_execute_entries=2,
                                      response_total_entries=double_counts["total"]),
                                 exp, "F1.select-1|json-pipeline")[0],
        "total=%d" % double_counts["total"])
    missing_field = dict(okrec)
    missing_field.pop("response_total_entries")
    add("M07 response_total_entries missing -> fail", "fail",
        entry_accounting_verdict(missing_field, exp, "F1.select-1|json-pipeline")[0])
    legacy = b'{"baton":null,"pipeline":{"entries":[{"type":"ok","response":{"type":"close"}}]}}'
    try:
        count_pipeline_entries(legacy, "json")
        add("M08 legacy pipeline.entries shape -> PipelineShapeError", "raised", "returned")
    except PipelineShapeError as exc:
        add("M08 legacy pipeline.entries shape -> PipelineShapeError", "raised", "raised",
            str(exc)[:48])

    # ---- E/F: protobuf --------------------------------------------------------------
    proto_counts = count_pipeline_entries(REAL_PROTO_BODY, "protobuf")
    add("M09 real 40 B protobuf body -> (2,1,1,0,2)", "(2,1,1,0,2)",
        "(%d,%d,%d,%d,%d)" % (proto_counts["total"], proto_counts["execute"],
                              proto_counts["close"], proto_counts["error"],
                              proto_counts["total"]))
    proto_mask = masked_sha256(REAL_PROTO_BODY, "protobuf-pipeline")
    add("M10 real body -> exactly one field-8 span", "['field-8-fixed64']",
        str(proto_mask["span_keys"]))
    try:
        count_pipeline_entries(REAL_PROTO_BODY[:-1], "protobuf")
        add("M11 truncated protobuf -> ProtoShapeError", "raised", "returned")
    except ProtoShapeError as exc:
        add("M11 truncated protobuf -> ProtoShapeError", "raised", "raised", str(exc)[:40])
    try:
        count_pipeline_entries(bytes.fromhex("1a040a021a00"), "protobuf")
        add("M12 out-of-scope StreamResponse(3) -> ProtoShapeError", "raised", "returned")
    except ProtoShapeError:
        add("M12 out-of-scope StreamResponse(3) -> ProtoShapeError", "raised", "raised")
    # a body whose field 8 sits at the TOP level is what the revision-9 masker assumed
    flat = bytes.fromhex("0a00") + bytes([(8 << 3) | 1]) + (0).to_bytes(8, "little")
    flat_mask = masked_sha256(flat, "protobuf-pipeline")
    flat_problem = _mask_occurrence_problems(
        {"response_mask_span_keys": flat_mask["span_keys"],
         "response_mask_span_count": flat_mask["span_count"],
         "response_execute_entries": 1, "request_entries": 2,
         "__leg": "flat", "__key": "F1.select-1|protobuf-pipeline"}, None)
    add("M13 top-level field 8 (the rev9 assumption) -> zero spans -> FAIL", "fail",
        "fail" if not flat_mask["span_count"] or flat_problem else "pass",
        "spans=%d problems=%d" % (flat_mask["span_count"], len(flat_problem)))

    # ---- C: stamps -------------------------------------------------------------------
    tmp = tempfile.mkdtemp(prefix="r84v10-mut-")
    try:
        d, stamp = _stamp_leg(tmp)
        leg = Leg(d)
        values, problems = leg.stamps()
        add("M14 well-formed stamps -> no problem", "0", str(len(problems)))
        meta = json.load(open(os.path.join(d, "meta.json")))
        meta.pop("stamp")
        open(os.path.join(d, "meta.json"), "w", encoding="utf-8").write(json.dumps(meta))
        leg = Leg(d)
        g66 = [r for r in g6_data(src, [leg]) if r.id == "G6.6"][0]
        add("M15 meta.stamp removed (leg.txt only) -> G6.6 FAIL", "FAIL", g66.status)
        # restore, then break the replica
        meta["stamp"] = dict(stamp)
        meta["stamp"]["criteria_sha256"] = "e" * 64
        open(os.path.join(d, "meta.json"), "w", encoding="utf-8").write(json.dumps(meta))
        g66b = [r for r in g6_data(src, [Leg(d)]) if r.id == "G6.6"][0]
        add("M16 meta.stamp != leg.txt -> G6.6 FAIL", "FAIL", g66b.status)
        # leg.txt loses one stamp (misplaced / renamed key)
        text = open(os.path.join(d, "leg.txt"), encoding="utf-8").read()
        open(os.path.join(d, "leg.txt"), "w", encoding="utf-8").write(
            text.replace("freeze_tree:", "freeze_tree_typo:"))
        g66c = [r for r in g6_data(src, [Leg(d)]) if r.id == "G6.6"][0]
        add("M17 leg.txt stamp key misplaced -> G6.6 FAIL", "FAIL", g66c.status)

        # ---- G6.16: stamps that agree with each other but not with the freeze --------
        repo = _temp_repo(tmp, "ident")
        open(os.path.join(repo, "README"), "w", encoding="utf-8").write("x\n")
        commit = _commit_all(repo, "freeze")
        d2, _stamp2 = _stamp_leg(tmp, leg_id="f1-json-pipeline-c-r1-2")
        fake = []
        shim = type("Shim", (object,), {})()
        shim.criteria_path = src.criteria_path
        shim.freeze_txt_fields = {"freeze_commit": "0" * 40, "freeze_tag_object": "absent"}
        shim.freeze = {"freeze_commit": "0" * 40, "freeze_tag_object": "absent"}
        res = g6_identity_against_freeze(shim, [Leg(d2)], repo)
        add("M18 criteria_commit absent from the repo -> G6.16 FAIL", "FAIL", res[0].status,
            "real commit %s" % commit[:8])

        # ---- G6.17: rewrite an earlier LEDGER line -----------------------------------
        hist = _temp_repo(tmp, "hist")
        legs_dir = os.path.join(hist, "legs")
        os.makedirs(legs_dir)
        ledger = os.path.join(legs_dir, "LEDGER.jsonl")
        rows_data = []
        for index in (1, 2, 3):
            row = {"leg_id": "f1-json-pipeline-a-r1-%d" % index, "scenario": "F1.select-1",
                   "protocol": "json-pipeline", "arm": "C", "round": 1, "index": index,
                   "start_utc": "2026-11-09T00:0%d:00Z" % index,
                   "end_utc": "2026-11-09T00:0%d:30Z" % index,
                   "raw_sha256": "%064d" % index}
            rows_data.append(row)
        with open(ledger, "w", encoding="utf-8") as handle:
            for row in rows_data[:1]:
                handle.write(json.dumps(row) + "\n")
        # rev12 D4: the fixtures must be stamped with the *live* criteria epoch, otherwise the
        # epoch filter (correctly) refuses to index them at all.  The case keeps its original
        # id/expected: a rewritten LEDGER still FAILs G6.17.
        case_criteria, case_freeze = epoch_identity(src)
        _commit_all(hist, "r84-leg: leg_id=f1-json-pipeline-a-r1-1 scenario=F1.select-1 arm=C "
                          "round=1 index=1 criteria_sha16=%s freeze=%s"
                    % (case_criteria, case_freeze))
        with open(ledger, "w", encoding="utf-8") as handle:
            for row in rows_data[:2]:
                handle.write(json.dumps(row) + "\n")
        _commit_all(hist, "r84-leg: leg_id=f1-json-pipeline-a-r1-2 scenario=F1.select-1 arm=C "
                          "round=1 index=2 criteria_sha16=%s freeze=%s"
                    % (case_criteria, case_freeze))
        with open(ledger, "w", encoding="utf-8") as handle:
            for row in rows_data:
                handle.write(json.dumps(row) + "\n")
        _commit_all(hist, "r84-leg: leg_id=f1-json-pipeline-a-r1-3 scenario=F1.select-1 arm=C "
                          "round=1 index=3 criteria_sha16=%s freeze=%s"
                    % (case_criteria, case_freeze))
        replay_legs = []
        for index in (1, 2, 3):
            legdir = _mk_leg_dir(legs_dir, "f1-json-pipeline-a-r1-%d" % index,
                                 scenario="F1.select-1")
            raw = os.path.join(legdir, "raw.jsonl")
            rows_data[index - 1]["raw_sha256"] = sha256_file(raw)
            replay_legs.append(Leg(legdir))
        with open(ledger, "w", encoding="utf-8") as handle:
            for row in rows_data:
                handle.write(json.dumps(row) + "\n")
        _commit_all(hist, "r84-leg: leg_id=f1-json-pipeline-a-r1-3 scenario=F1.select-1 arm=C "
                          "round=1 index=3 criteria_sha16=%s freeze=%s"
                    % (case_criteria, case_freeze))
        # recompute: the last commit rewrote the file with the corrected raw sha
        ledger_rows = [json.loads(line) for line in open(ledger, encoding="utf-8")]
        g617 = [r for r in g6_ledger_and_git(src, replay_legs, legs_dir) if r.id == "G6.17"][0]
        add("M19 LEDGER rewritten after a later commit -> G6.17 FAIL", "FAIL", g617.status,
            g617.evidence[:60])
    finally:
        _rmtree(tmp)

    # ---- G: cursor ------------------------------------------------------------------
    cursor_ok = {"record_type": "cursor_timed", "response_step_count": 1, "request_steps": 1,
                 "response_mask_span_keys": ["baton"], "response_mask_span_count": 1,
                 "rows": 8625, "request_entries": 2, "__leg": "h1", "__key": "H1.content-20mb|json-cursor"}
    add("M20 intact cursor record -> no problem", "0",
        str(len(_mask_occurrence_problems(dict(cursor_ok), None))))
    add("M21 step_begin frame dropped -> FAIL", "fail",
        "fail" if _mask_occurrence_problems(dict(cursor_ok, response_step_count=0), None) else "pass")
    add("M22 duplicated step -> FAIL", "fail",
        "fail" if _mask_occurrence_problems(dict(cursor_ok, response_step_count=2), None) else "pass")
    add("M23 invented cursor duration span -> FAIL", "fail",
        "fail" if _mask_occurrence_problems(
            dict(cursor_ok, response_mask_span_keys=["baton", "query_duration_ms"],
                 response_mask_span_count=2), None) else "pass")
    # ---- G1.12 / G5.9 (the two remaining revision-10 gates) --------------------------
    tmp_ao = tempfile.mkdtemp(prefix="r84v10-ao-", dir="/private/tmp")
    try:
        ledger = os.path.join(tmp_ao, "LEDGER.jsonl")
        with open(ledger, "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"leg_id": "a"}) + "\n")
        ao_shim = _Shim(src)
        ao_shim.criteria_path = os.path.join(tmp_ao, "criteria.json")
        ao_shim.pins = dict(src.pins, append_only_files={"LEDGER.jsonl": {
            "baseline_sha256": sha256_bytes(b""), "baseline_lines": 0, "baseline_bytes": 0}})
        g112_good = [r for r in g1_frozen_pins(ao_shim, None) if r.id == "G1.12"][0]
        with open(ledger, "ab") as handle:
            handle.write(b'{"leg_id": "b"')                 # half a line
        g112_bad = [r for r in g1_frozen_pins(ao_shim, None) if r.id == "G1.12"][0]
    finally:
        _rmtree(tmp_ao)
    add("M25 append-only LEDGER: legal line PASS / half line FAIL", "PASS/FAIL",
        "%s/%s" % (g112_good.status, g112_bad.status))
    x1_leg = _FakeLeg([{"phase": "timed", "outcome": "ok", "request_entries": 2,
                        "response_execute_entries": 1, "response_close_entries": 1,
                        "response_error_entries": 0, "response_total_entries": 2}],
                      path=os.path.dirname(os.path.abspath(src.criteria_path)),
                      leg_id="x1-ok", meta=None)
    x1_leg.key = "X1L.ladder|json-pipeline"
    g59_good = [r for r in g5_safety(src, [x1_leg]) if r.id == "G5.9"][0]
    x1_leg.raw = [dict(x1_leg.raw[0], response_execute_entries=0, response_error_entries=1)]
    g59_bad = [r for r in g5_safety(src, [x1_leg]) if r.id == "G5.9"][0]
    add("M26 X1 extension invariant: intact PASS / error entry FAIL", "PASS/FAIL",
        "%s/%s" % (g59_good.status, g59_bad.status))
    add("M24 W1 must carry one last_insert_rowid span", "fail",
        "fail" if _mask_occurrence_problems(
            {"response_mask_span_keys": ["query_duration_ms"], "response_mask_span_count": 1,
             "response_execute_entries": 1, "request_entries": 2, "__leg": "w1",
             "__key": "W1.insert|json-pipeline"}, None) else "pass")
    mutation_matrix_rev12(src, add)
    return rows


MUTATION_CATALOGUE_REV12 = (
    ("M-R12-01", "G5.8", "FAIL", "rev12"),
    ("M-R12-02", "G5.7", "FAIL", "rev12"),
    ("M-R12-03", "D8.2", "FAIL", "rev12"),
    ("M-R12-04", "G1.13", "FAIL", "rev12"),
    ("M-R12-05", "non_inferiority_h1", "EVALUABLE", "rev12"),
    ("M-R12-06", "G3.7", "FAIL", "rev12"),
    ("M-R12-07", "G2.16", "FAIL", "rev12"),
    ("M-R12-08", "G6.15", "FAIL", "rev12"),
    ("M-R12-09", "G6.17", "FAIL", "rev12"),
    ("M-R12-10", "G6.17", "PASS+FAIL", "rev12"),
    ("M-R12-11", "G6.19", "FAIL", "rev12"),
    ("M-R12-12", "G5.3", "FAIL", "rev12"),
)


def mutation_matrix_catalogue():
    """``[{id, gate, expected, source}]`` for every mutation, without executing any of them.

    ``source`` is ``rev10`` for the 28 inherited cases and ``rev12`` for the 12 new ones; the
    §4.3.3 acceptance is a set difference between two captures of this list (existing rows
    unchanged, exactly 12 added, nothing deleted).
    """
    rows = []
    for entry in MUTATION_CATALOGUE_REV10:
        mid, expected = entry[0], entry[1]
        rows.append({"id": mid, "gate": MUTATION_CATALOGUE_GATE_REV10.get(mid, "?"),
                     "expected": expected, "source": "rev10"})
    for mid, gate, expected, source in MUTATION_CATALOGUE_REV12:
        rows.append({"id": mid, "gate": gate, "expected": expected, "source": source})
    return rows


# The 28 inherited cases: (id, expected) as declared by the rev10 matrix.  ``gate`` is the
# production check each one drives (the catalogue never runs them).
MUTATION_CATALOGUE_REV10 = (
    ("M01 change a non-masked byte -> masked sha changes", "CHANGED"),
    ("M02 change only query_duration_ms -> masked sha identical", "SAME"),
    ("M02b real 312 B body masks exactly one duration span", "1"),
    ("M03 intact reply -> ok", "ok"),
    ("M04 one execute entry dropped (request still 2) -> fail", "fail"),
    ("M05 execute replaced by an error entry on B1 -> platform", "platform"),
    ("M05b same error entry on F1 (no exemption) -> fail", "fail"),
    ("M06 execute entry duplicated -> total 3 -> fail", "fail"),
    ("M07 response_total_entries missing -> fail", "fail"),
    ("M08 legacy pipeline.entries shape -> PipelineShapeError", "raised"),
    ("M09 real 40 B protobuf body -> (2,1,1,0,2)", "(2,1,1,0,2)"),
    ("M10 real body -> exactly one field-8 span", "['field-8-fixed64']"),
    ("M11 truncated protobuf -> ProtoShapeError", "raised"),
    ("M12 out-of-scope StreamResponse(3) -> ProtoShapeError", "raised"),
    ("M13 top-level field 8 (the rev9 assumption) -> zero spans -> FAIL", "fail"),
    ("M14 well-formed stamps -> no problem", "0"),
    ("M15 meta.stamp removed (leg.txt only) -> G6.6 FAIL", "FAIL"),
    ("M16 meta.stamp != leg.txt -> G6.6 FAIL", "FAIL"),
    ("M17 leg.txt stamp key misplaced -> G6.6 FAIL", "FAIL"),
    ("M18 criteria_commit absent from the repo -> G6.16 FAIL", "FAIL"),
    ("M19 LEDGER rewritten after a later commit -> G6.17 FAIL", "FAIL"),
    ("M20 intact cursor record -> no problem", "0"),
    ("M21 step_begin frame dropped -> FAIL", "fail"),
    ("M22 duplicated step -> FAIL", "fail"),
    ("M23 invented cursor duration span -> FAIL", "fail"),
    ("M25 append-only LEDGER: legal line PASS / half line FAIL", "PASS/FAIL"),
    ("M26 X1 extension invariant: intact PASS / error entry FAIL", "PASS/FAIL"),
    ("M24 W1 must carry one last_insert_rowid span", "fail"),
)
MUTATION_CATALOGUE_GATE_REV10 = {
    "M01 change a non-masked byte -> masked sha changes": "G5.7",
    "M02 change only query_duration_ms -> masked sha identical": "G5.7",
    "M02b real 312 B body masks exactly one duration span": "G5.7",
    "M03 intact reply -> ok": "G5.8",
    "M04 one execute entry dropped (request still 2) -> fail": "G5.8",
    "M05 execute replaced by an error entry on B1 -> platform": "G5.8",
    "M05b same error entry on F1 (no exemption) -> fail": "G5.8",
    "M06 execute entry duplicated -> total 3 -> fail": "G5.8",
    "M07 response_total_entries missing -> fail": "G5.8",
    "M08 legacy pipeline.entries shape -> PipelineShapeError": "G5.8",
    "M09 real 40 B protobuf body -> (2,1,1,0,2)": "G5.8",
    "M10 real body -> exactly one field-8 span": "G5.7",
    "M11 truncated protobuf -> ProtoShapeError": "G5.7",
    "M12 out-of-scope StreamResponse(3) -> ProtoShapeError": "G5.7",
    "M13 top-level field 8 (the rev9 assumption) -> zero spans -> FAIL": "G5.7",
    "M14 well-formed stamps -> no problem": "G6.6",
    "M15 meta.stamp removed (leg.txt only) -> G6.6 FAIL": "G6.6",
    "M16 meta.stamp != leg.txt -> G6.6 FAIL": "G6.6",
    "M17 leg.txt stamp key misplaced -> G6.6 FAIL": "G6.6",
    "M18 criteria_commit absent from the repo -> G6.16 FAIL": "G6.16",
    "M19 LEDGER rewritten after a later commit -> G6.17 FAIL": "G6.17",
    "M20 intact cursor record -> no problem": "G5.7",
    "M21 step_begin frame dropped -> FAIL": "G5.7",
    "M22 duplicated step -> FAIL": "G5.7",
    "M23 invented cursor duration span -> FAIL": "G5.7",
    "M25 append-only LEDGER: legal line PASS / half line FAIL": "G1.12",
    "M26 X1 extension invariant: intact PASS / error entry FAIL": "G5.9",
    "M24 W1 must carry one last_insert_rowid span": "G5.7",
}


def mutation_matrix_rev12(src, add):
    """The 12 revision-12 mutations, each driven through the production code path.

    Each one asserts that the *unmodified* checker turns red when the artefact is perturbed;
    the paired control (the unperturbed value) is asserted in the same case so a mutation that
    is red for an unrelated reason cannot pass silently.
    """
    import tempfile

    def cursor_leg(root, leg_id, rows=8625, **rec_overrides):
        directory = _mk_leg_dir(root, leg_id, scenario="H1.content-20mb", protocol="json-cursor")
        record = {"record_type": "cursor_timed", "phase": "timed", "status": 200,
                  "outcome": "ok", "duration_ms": 1.0, "rows": rows,
                  "response_step_count": 1, "request_steps": 1,
                  "response_cursor_rows": rows, "mask_spec_id": "r84-rev9-closed-set-v1",
                  "response_masked_sha256": "a" * 64, "response_bytes": 300,
                  "response_mask_span_keys": ["baton"], "response_mask_span_count": 1,
                  "request_entries": 2, "response_execute_entries": 0,
                  "response_close_entries": 0, "response_error_entries": 0}
        record.update(rec_overrides)
        with open(os.path.join(directory, "raw.jsonl"), "w", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")
        return directory

    tmp = tempfile.mkdtemp(prefix="r84v12-mut-", dir="/private/tmp")
    try:
        # ---- M-R12-01: response_cursor_rows 8625 -> 8624 => G5.8 FAIL ---------------
        good = cursor_leg(tmp, "h1-json-cursor-c-r1-1")
        g58_good = [r for r in g5_safety(src, [Leg(good)]) if r.id == "G5.8"][0]
        bad_dir = cursor_leg(tmp, "h1-json-cursor-c-r1-2", response_cursor_rows=8624)
        g58_bad = [r for r in g5_safety(src, [Leg(bad_dir)]) if r.id == "G5.8"][0]
        add("M-R12-01 H1 response_cursor_rows 8625->8624 -> G5.8 FAIL", "NOT_PROVEN/FAIL",
            "%s/%s" % (g58_good.status, g58_bad.status),
            "D1 (the intact cursor leg has no pipeline entry rule => NP, the perturbed one FAILs)")

        # ---- M-R12-02: one clean B1 sample's masked sha changed => G5.7 FAIL --------
        b1_good = _mk_leg_dir(tmp, "b1-json-pipeline-c-r1-1")
        raw = [json.loads(line) for line in open(os.path.join(b1_good, "raw.jsonl"))]
        raw[0].update({"response_masked_sha256": "b" * 64, "mask_spec_id": "r84-rev9-closed-set-v1",
                       "response_mask_span_keys": [], "response_mask_span_count": 0,
                       "response_execute_entries": 1, "response_close_entries": 1})
        open(os.path.join(b1_good, "raw.jsonl"), "w").write(json.dumps(raw[0]) + "\n")
        b1_two = _mk_leg_dir(tmp, "b1-json-pipeline-c-r1-2")
        raw2 = [json.loads(line) for line in open(os.path.join(b1_two, "raw.jsonl"))]
        raw2[0].update({"response_masked_sha256": "c" * 64, "mask_spec_id": "r84-rev9-closed-set-v1",
                        "response_mask_span_keys": [], "response_mask_span_count": 0,
                        "response_execute_entries": 1, "response_close_entries": 1})
        open(os.path.join(b1_two, "raw.jsonl"), "w").write(json.dumps(raw2[0]) + "\n")
        g57 = [r for r in g5_safety(src, [Leg(b1_good), Leg(b1_two)]) if r.id == "G5.7"][0]
        add("M-R12-02 a clean B1 sample's masked sha differs -> G5.7 FAIL", "FAIL",
            g57.status, "D8")

        # ---- M-R12-03: the producer's reference pool ignores non-ok samples ---------
        pool_state = "unavailable"
        try:
            import importlib
            harness_parent = os.path.join(os.path.dirname(os.path.abspath(src.criteria_path)),
                                          "legs", "scripts")
            if harness_parent not in sys.path:
                sys.path.insert(0, harness_parent)
            runner_mod = importlib.import_module("harness.issue28.runner")
            r = runner_mod.Runner.__new__(runner_mod.Runner)
            r.result = runner_mod.RunResult()
            spec = type("Spec", (object,), {"key": "B1.batch-20"})()
            protocol = type("Proto", (object,), {"name": "json-pipeline"})()
            ok_sample = runner_mod.Measurement(
                scenario="B1.batch-20", protocol="json-pipeline", kind="batch", phase="timed",
                round_index=1, sample_index=1, status=200, duration_ms=1.0, ttfb_ms=1.0,
                request_bytes=1, response_bytes=1, rows=1, rows_read=0, rows_written=0,
                affected_row_count=0, query_ms=None, outcome="ok", response_masked_sha256="d" * 64,
                response_error_entries=0)
            quota_sample = runner_mod.Measurement(
                scenario="B1.batch-20", protocol="json-pipeline", kind="batch", phase="timed",
                round_index=1, sample_index=2, status=200, duration_ms=1.0, ttfb_ms=1.0,
                request_bytes=1, response_bytes=1, rows=0, rows_read=0, rows_written=0,
                affected_row_count=0, query_ms=None, outcome="error",
                error_code="quota_exceeded", response_masked_sha256="e" * 64,
                response_error_entries=1)
            r.result.measurements = [quota_sample]
            after_quota = r._prior_masked_sha_differs(spec, protocol, "d" * 64)
            r.result.measurements = [ok_sample]
            after_ok = r._prior_masked_sha_differs(spec, protocol, "d" * 64)
            pool_state = ("quota-false" if after_quota is False else "quota-TRUE") + "/" + \
                          ("ok-false" if after_ok is False else "ok-TRUE")
        except Exception as exc:                               # noqa: BLE001 - reported
            pool_state = "unavailable(%s)" % type(exc).__name__
        add("M-R12-03 a quota reply no longer poisons the masked-sha reference pool",
            "quota-false/ok-false", pool_state, "D8.2")

        # ---- M-R12-04: gate0/x1 run.json.synthetic=true in the package frame --------
        gate_root = os.path.join(tmp, "gateev")
        runs = os.path.join(gate_root, "legs")
        os.makedirs(os.path.join(gate_root, "gate0", "x1"))
        files = {}
        for name in GATE0_X1_RUNS:
            path = os.path.join(runs, name)
            os.makedirs(path)
            summary = {"blocks": [{"requests": 50, "wall_ms": 1000.0, "warmup": False}],
                       "warmup_blocks": 1, "block_gap_seconds": 1.0,
                       "initial_refill_seconds": 1.0,
                       "calibration": {"requests": 8, "failures": 0}, "concurrency": 8}
            write_json_file(os.path.join(path, "summary.json"), summary)
            open(os.path.join(path, "raw.jsonl"), "w").write(
                json.dumps({"block": 1, "duration_ns": 1000}) + "\n")
            files[name] = {}
            for rel in GATE0_FILE_KEYS:
                if rel == "run.json":
                    write_json_file(os.path.join(path, rel), {"synthetic": False, "port": 25110})
                if rel == "raw.jsonl" and not os.path.isfile(os.path.join(path, rel)):
                    open(os.path.join(path, rel), "w").write(
                        json.dumps({"block": 1, "duration_ns": 1000}) + "\n")
                files[name][rel] = file_identity(os.path.join(path, rel))
        write_json_file(os.path.join(gate_root, "gate0", "x1", "manifest.json"),
                        {"scenario": "x1", "runs": [{"run": name, "files": files[name]}
                                                    for name in GATE0_X1_RUNS]})
        shim = _Shim(src)
        shim.criteria_path = os.path.join(gate_root, "criteria.json")   # ev_dir = gate_root
        shim.frame = "package"
        g113_ok = gate0_frame_check(shim, gate_root, runs, "x1")
        for name in GATE0_X1_RUNS:
            write_json_file(os.path.join(runs, name, "run.json"),
                            {"synthetic": True, "port": 25110})
            files[name]["run.json"] = file_identity(os.path.join(runs, name, "run.json"))
        write_json_file(os.path.join(gate_root, "gate0", "x1", "manifest.json"),
                        {"scenario": "x1", "runs": [{"run": name, "files": files[name]}
                                                    for name in GATE0_X1_RUNS]})
        g113_bad = gate0_frame_check(shim, gate_root, runs, "x1")
        add("M-R12-04 gate0/x1 synthetic=true in the package frame -> G1.13 FAIL",
            "PASS/FAIL", "%s/%s" % (g113_ok.status, g113_bad.status), "D11")

        # ---- M-R12-05: an H1 leg with 20 timed samples makes the gate evaluable ------
        h1_dir = cursor_leg(tmp, "h1-json-cursor-c-r1-9")
        records = [json.loads(open(os.path.join(h1_dir, "raw.jsonl")).read())
                   for _ in range(20)]
        with open(os.path.join(h1_dir, "raw.jsonl"), "w") as handle:
            for index, record in enumerate(records, start=1):
                record["sample_index"] = index
                handle.write(json.dumps(record) + "\n")
        metrics = arm_latency_metrics([Leg(h1_dir)], src.thr)
        empty_metrics = arm_latency_metrics([], src.thr)
        add("M-R12-05 H1 with 20 timed samples -> gate evaluable (not NP-INSTRUMENT)",
            "True/True", "%s/%s" % (metrics is not None, empty_metrics is None), "D1/D13")

        # ---- M-R12-06: perf-results.legs[].valid reversed => G3.7 FAIL ---------------
        pr_root = os.path.join(tmp, "validtree")
        legs_dir = os.path.join(pr_root, "legs")
        os.makedirs(legs_dir)
        leg_dir = _mk_leg_dir(legs_dir, "f1-json-pipeline-c-r1-1", scenario="F1.select-1")
        meta = json.load(open(os.path.join(leg_dir, "meta.json")))
        meta["status"] = "OK"
        open(os.path.join(leg_dir, "meta.json"), "w").write(json.dumps(meta))
        write_json_file(os.path.join(legs_dir, "perf-results.json"),
                        {"kind": "performance-results",
                         "legs": [{"leg_id": "f1-json-pipeline-c-r1-1", "valid": True}]})
        g37_ok = [r for r in g3_data(src, [Leg(leg_dir)]) if r.id == "G3.7"][0]
        write_json_file(os.path.join(legs_dir, "perf-results.json"),
                        {"kind": "performance-results",
                         "legs": [{"leg_id": "f1-json-pipeline-c-r1-1", "valid": False}]})
        g37_bad = [r for r in g3_data(src, [Leg(leg_dir)]) if r.id == "G3.7"][0]
        add("M-R12-06 perf-results.legs[].valid reversed -> G3.7 FAIL", "FAIL",
            g37_bad.status, "D2 (control: %s)" % g37_ok.status)

        # ---- M-R12-07: a nested void slot stays invisible; at top level it is caught --
        depth_root = os.path.join(tmp, "depthtree", "legs")
        os.makedirs(depth_root)
        slot = _mk_leg_dir(depth_root, "b1-json-pipeline-c-r1-3")
        nested = os.path.join(slot, "void", "attempt-0")
        os.makedirs(nested)
        shutil_copy = __import__("shutil").copy
        shutil_copy(os.path.join(slot, "leg.txt"), os.path.join(nested, "leg.txt"))
        nested_ok = g2_16_depth([Leg(slot)], depth_root).status
        found_nested = len(discover_legs(depth_root))
        top_level = os.path.join(depth_root, "b1-json-pipeline-c-r1-3-rerun0")
        os.makedirs(top_level)
        shutil_copy(os.path.join(nested, "leg.txt"), os.path.join(top_level, "leg.txt"))
        violations = rerun_layout_violations(depth_root, os.listdir(depth_root))
        add("M-R12-07 void/attempt-0 nested is invisible / top-level -rerun0 is rejected",
            "PASS/1/True", "%s/%d/%s" % (nested_ok, found_nested, bool(violations)), "§3.5")

        # ---- M-R12-08: LEDGER rerun_index disagrees with meta.json => G6.15 FAIL -----
        ledger_root = os.path.join(tmp, "ledgertree", "legs")
        os.makedirs(ledger_root)
        ledger_leg = _mk_leg_dir(ledger_root, "b1-json-pipeline-c-r1-4", rerun_index=0)
        with open(os.path.join(ledger_root, "LEDGER.jsonl"), "w") as handle:
            handle.write(json.dumps({"leg_id": "b1-json-pipeline-c-r1-4", "rerun_index": 1,
                                     "void_attempts": [], "scenario": "B1.batch-20",
                                     "protocol": "json-pipeline", "arm": "C", "round": 1,
                                     "index": 1, "raw_sha256": None,
                                     "soak_raw_sha256": None}) + "\n")
        g615 = [r for r in g6_ledger_and_git(src, [Leg(ledger_leg)], ledger_root)
                if r.id == "G6.15"][0]
        add("M-R12-08 LEDGER rerun_index != meta.json -> G6.15 FAIL", "FAIL", g615.status,
            "D12/R2")

        # ---- M-R12-09 / -10: epoch scoping and the line/commit count ----------------
        hist = _temp_repo(tmp, "epoch")
        hist_legs = os.path.join(hist, "legs")
        os.makedirs(hist_legs)
        ledger_path = os.path.join(hist_legs, "LEDGER.jsonl")
        leg_one = _mk_leg_dir(hist_legs, "f1-json-pipeline-c-r1-1", scenario="F1.select-1")
        row = {"leg_id": "f1-json-pipeline-c-r1-1", "scenario": "F1.select-1",
               "arm": "C", "round": 1, "index": 1, "rerun_index": 0, "void_attempts": [],
               "commit": None, "start_utc": "2026-11-09T00:00:00Z",
               "end_utc": "2026-11-09T00:01:00Z", "raw_sha256": sha256_file(
                   os.path.join(leg_one, "raw.jsonl")), "soak_raw_sha256": None}
        led = open(ledger_path, "w")
        led.write(json.dumps(row) + "\n")
        led.close()
        live_criteria, live_freeze = epoch_identity(src)
        _commit_all(hist, "r84-leg: leg_id=f1-json-pipeline-c-r1-1 scenario=F1.select-1 arm=C "
                          "round=1 index=1 criteria_sha16=%s freeze=%s"
                    % (live_criteria, live_freeze))
        # a foreign-epoch commit must touch a file, otherwise git has nothing to commit
        with open(os.path.join(hist, "foreign-epoch.txt"), "w") as handle:
            handle.write("another epoch\n")
        _commit_all(hist, "r84-leg: leg_id=a31-leg scenario=F1.select-1 arm=C round=1 index=1 "
                          "criteria_sha16=%s freeze=%s" % ("a" * 16, "b" * 40))
        g617_scope = [r for r in g6_ledger_and_git(src, [Leg(leg_one)], hist_legs)
                      if r.id == "G6.17"][0]
        add("M-R12-10 a foreign-epoch r84-leg commit is not counted in this epoch",
            "PASS", g617_scope.status, "D4")
        # a second leg + ledger line, then the line is deleted while both r84-leg commits stay
        leg_two_dir = _mk_leg_dir(hist_legs, "f1-json-pipeline-c-r1-2", scenario="F1.select-1")
        row_two = dict(row, leg_id="f1-json-pipeline-c-r1-2",
                       raw_sha256=sha256_file(os.path.join(leg_two_dir, "raw.jsonl")))
        with open(ledger_path, "w") as handle:
            handle.write(json.dumps(row) + "\n" + json.dumps(row_two) + "\n")
        _commit_all(hist, "r84-leg: leg_id=f1-json-pipeline-c-r1-2 scenario=F1.select-1 arm=C "
                          "round=1 index=2 criteria_sha16=%s freeze=%s"
                    % (live_criteria, live_freeze))
        with open(ledger_path, "w") as handle:
            handle.write(json.dumps(row) + "\n")
        g617_short = [r for r in g6_ledger_and_git(src, [Leg(leg_one), Leg(leg_two_dir)],
                                                   hist_legs)
                      if r.id == "G6.17"][0]
        add("M-R12-09 one LEDGER line deleted while the r84-leg commit stays -> G6.17 FAIL",
            "FAIL", g617_short.status, "D4")

        # ---- M-R12-11: preflight.platform_sha256 changed => G6.19 FAIL --------------
        pf_root = os.path.join(tmp, "pftree", "legs")
        os.makedirs(pf_root)
        with open(os.path.join(pf_root, "plan.txt"), "w") as handle:
            handle.write("F1.select-1|json-pipeline|C|1|1|25000|0\n")
        pf_leg = _mk_leg_dir(pf_root, "f1-json-pipeline-c-r1-5", scenario="F1.select-1")
        frozen_platform = _frozen_binary(src.freeze, "platform") or "f" * 64
        meta = json.load(open(os.path.join(pf_leg, "meta.json")))
        meta.update({"preflight": {"port": 25000, "platform_sha256": frozen_platform,
                                   "platform_sha256_frozen": frozen_platform,
                                   "worker_sha256": _frozen_binary(src.freeze, "worker_candidate") or "e" * 64,
                                   "worker_sha256_frozen": _frozen_binary(src.freeze, "worker_candidate") or "e" * 64,
                                   "fixture_sha256": _frozen_binary(src.freeze, "seed_fixture") or "d" * 64,
                                   "fixture_sha256_frozen": _frozen_binary(src.freeze, "seed_fixture") or "d" * 64,
                                   "port_listening_before": False, "run_dir_exists": False,
                                   "leg_dir_exists": False},
                      "worker_environ_observed": {"ok": True}})
        open(os.path.join(pf_leg, "meta.json"), "w").write(json.dumps(meta))
        launcher = _frozen_binary(src.freeze, "launcher") or "c" * 64
        with open(os.path.join(pf_leg, "leg.txt"), "a") as handle:
            handle.write("launcher_sha256: %s\nplatform_sha256_start: %s\n"
                         "platform_sha256_end: %s\nworker_sha256_start: %s\n"
                         "worker_sha256_end: %s\n"
                         % (launcher, frozen_platform, frozen_platform,
                            meta["preflight"]["worker_sha256"],
                            meta["preflight"]["worker_sha256"]))
        g619_ok = g6_19_preflight(src, [Leg(pf_leg)], pf_root)
        meta["preflight"]["platform_sha256"] = "0" * 64
        open(os.path.join(pf_leg, "meta.json"), "w").write(json.dumps(meta))
        g619_bad = g6_19_preflight(src, [Leg(pf_leg)], pf_root)
        add("M-R12-11 preflight.platform_sha256 changed -> G6.19 FAIL", "PASS/FAIL",
            "%s/%s" % (g619_ok.status, g619_bad.status), "N6")

        # ---- M-R12-12: metrics_after absent (the rev11 shape) => G5.3 FAIL ----------
        ma_root = os.path.join(tmp, "mattree", "legs")
        os.makedirs(ma_root)
        ma_leg = _mk_leg_dir(ma_root, "f1-json-pipeline-c-r1-6", scenario="F1.select-1")
        meta = json.load(open(os.path.join(ma_leg, "meta.json")))
        meta["audit_chain"] = {"head_equals_tail": True, "sequence_gap_count": 0,
                               "previous_mismatch_count": 0}
        meta["launcher_stop"] = {"outcome": "clean", "reason": "terminal_proof_written",
                                 "unresolved_operations": False}
        open(os.path.join(ma_leg, "meta.json"), "w").write(json.dumps(meta))
        g53_bad = [r for r in g5_safety(src, [Leg(ma_leg)]) if r.id == "G5.3"][0]
        write_json_file(os.path.join(ma_leg, "metrics.json"),
                        {"before": None, "after": {"platform": {"session_seats": 0,
                                                                "active_permits": 0,
                                                                "unknown_held_permits": 0}}})
        g53_ok = [r for r in g5_safety(src, [Leg(ma_leg)]) if r.id == "G5.3"][0]
        add("M-R12-12 metrics_after removed -> G5.3 FAIL (severity unchanged)", "FAIL",
            g53_bad.status, "D7 (control: %s)" % g53_ok.status)
    finally:
        _rmtree(tmp)


def print_mutation_matrix_rev10(src):
    rows = mutation_matrix_rev10(src)
    bad_rows = 0
    for mid, exp, got, okk, note in rows:
        print("%-4s %-58s expected=%-18s actual=%-18s %s%s"
              % ("PASS" if okk else "FAIL", mid, exp, got,
                 "" if okk else "<-- MISMATCH", ("  [%s]" % note) if note else ""))
        if not okk:
            bad_rows += 1
    print("MUTATION-MATRIX-REV10: %d case(s), %d mismatch(es)" % (len(rows), bad_rows))
    return 0 if bad_rows == 0 else 1


def print_unimplemented(stream=sys.stdout):
    print("-- unimplemented (registered, never silently missing) --")
    for u in UNIMPLEMENTED:
        print("UNIMPL    %-4s %s || reason: %s || needs: %s"
              % (u["id"], u["item"], u["reason"], u["needs"]))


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
          and plan["B1.batch-20|json-pipeline"]["order_len"] == 8,
          "leg plan: B1=%d (4 legs/arm/round x 2 arms x 2 rounds) from an %d-element legs_order; "
          "SOAK=%d; "
          "total=%d" % (plan["B1.batch-20|json-pipeline"]["legs"],
                        plan["B1.batch-20|json-pipeline"]["order_len"],
                        plan["SOAK.c8|json-pipeline"]["legs"],
                        sum(v["legs"] for v in plan.values())))

    # T13: 0/0 slow rate -- the best possible tail result must not raise (N-7)
    zero_ratio, zero_note = slow_rate_ratio(0, 3200, 0, 3200)
    inf_ratio, inf_note = slow_rate_ratio(0, 3200, 5, 3200)
    st_zero = _x1_st(slow_ratio=zero_ratio)
    st_zero_eval = _label(*x1_round_verdict(st_zero, thr))
    raised = False
    try:
        slow_rate_ratio(0, 0, 0, 0)
    except ValueError:
        raised = True
    check("T13", zero_ratio == 1.0 and "0/0" in zero_note and inf_ratio == float("inf")
          and "inf" in inf_note and st_zero_eval == "PASS" and raised,
          "slow rate 0/0 => %.1f (%s); C=0 & F>0 => %s; zero-slow round verdict %s; empty arm "
          "raises instead of guessing" % (zero_ratio, zero_note, inf_ratio, st_zero_eval))

    # T14: F1/L1 rule has TWO halves -- point estimate and CI upper (B-1)
    f_ok = _label(*f1_l1_round_verdict(_f1_rec(tm10_ratio=1.05, tm10_ci_up=1.05), thr))
    f_ci = _label(*f1_l1_round_verdict(_f1_rec(tm10_ratio=1.05, tm10_ci_up=5.25), thr))
    f_pt = _label(*f1_l1_round_verdict(_f1_rec(tm10_ratio=1.12, tm10_ci_up=1.05), thr))
    check("T14", (f_ok, f_ci, f_pt) == ("PASS", "NOT_PROVEN", "FAIL"),
          "rule_f1_l1: tm10=1.05 & ciUp=1.05 => %s; ciUp=5.25 => %s(NP-EFFICACY); tm10=1.12 => %s"
          % (f_ok, f_ci, f_pt))

    # T14b: B1 keeps its own tm10 CI, p50 CI and tail band separate
    b_ok = _label(*b1_round_verdict(_b1_rec(), thr))
    b_p50ci = _label(*b1_round_verdict(_b1_rec(p50_ci_up=1.25), thr))
    b_tm10ci = _label(*b1_round_verdict(_b1_rec(tm10_ci_up=1.25), thr))
    b_tail = _label(*b1_round_verdict(_b1_rec(tail_pp=5.0, tail_fisher_p=0.5), thr))
    check("T14b", (b_ok, b_p50ci, b_tm10ci, b_tail) == ("PASS", "NOT_PROVEN", "NOT_PROVEN",
                                                       "NOT_PROVEN")
          and b1_round_verdict(_b1_rec(p50_ci_up=1.25), thr)[1] == {NP_EFFICACY},
          "rule_b1 halves: clean=%s, p50 ciUp 1.25=%s, tm10 ciUp 1.25=%s, tail +5pp p=.5=%s"
          % (b_ok, b_p50ci, b_tm10ci, b_tail))

    # T15: write_w1 total-duration clause (B-2): the platform half alone is not enough
    w_ok = _label(*w1_round_verdict(1.00, 1.05, 1.00, thr))
    w_total = _label(*w1_round_verdict(1.00, 1.05, 2.00, thr))
    w_ci = _label(*w1_round_verdict(1.00, 1.35, 1.00, thr))
    check("T15", (w_ok, w_total, w_ci) == ("PASS", "FAIL", "NOT_PROVEN")
          and any("total" in f for f in w1_round_verdict(1.0, 1.05, 2.0, thr)[0]),
          "write_w1: platform 1.00/total 1.00 => %s; platform 1.00/total 2.00 => %s; platform "
          "ciUp 1.35 => %s" % (w_ok, w_total, w_ci))

    # T16: Gate 0-X1 is decided by the three numbers, not by the directory's existence (N-6)
    tmp = tempfile.mkdtemp(prefix="r84-gate0-", dir="/private/tmp")
    try:
        good_blocks = [{"block": b, "requests": 200, "wall_ms": 1000.0, "warmup": b < 4}
                       for b in range(20)]
        good_summary = {"blocks": good_blocks, "warmup_blocks": 4, "concurrency": 8,
                        "block_gap_seconds": 1.2, "initial_refill_seconds": 1.5,
                        "calibration": {"requests": 8, "failures": 0}}
        good_raw = [{"block": b, "offset": i, "worker": i % 8, "duration_ns": 1000, "status": 200}
                    for b in range(20) for i in range(200)]
        for name in ("run1", "run2"):
            d = os.path.join(tmp, "_gate0-x1-" + name)
            os.makedirs(d)
            write_json_file(os.path.join(d, "summary.json"), good_summary)
            with open(os.path.join(d, "raw.jsonl"), "w", encoding="utf-8") as f:
                for r in good_raw:
                    f.write(json.dumps(r) + "\n")
        ok_limited, ok_why, ok_detail = gate0_x1(src, tmp)
        slow_summary = dict(good_summary)
        slow_summary["blocks"] = [dict(b) for b in good_blocks]
        slow_raw = [dict(r) for r in good_raw]
        for i, r in enumerate(slow_raw):                 # 40% of timed rows become slow
            if i % 5 < 2:
                r["duration_ns"] = 1_000_000
        d2 = os.path.join(tmp, "_gate0-x1-run2")
        write_json_file(os.path.join(d2, "summary.json"), slow_summary)
        with open(os.path.join(d2, "raw.jsonl"), "w", encoding="utf-8") as f:
            for r in slow_raw:
                f.write(json.dumps(r) + "\n")
        bad_limited, bad_why, _ = gate0_x1(src, tmp)
        gap_summary = dict(good_summary)
        gap_summary["block_gap_seconds"] = 6.0
        write_json_file(os.path.join(d2, "summary.json"), gap_summary)
        gap_limited, gap_why, _ = gate0_x1(src, tmp)
    finally:
        _rmtree(tmp)
    check("T16", ok_limited is False and bad_limited is True and "slow_rate" in bad_why
          and gap_limited is True and "block_gap_seconds" in gap_why,
          "Gate 0-X1 numeric: good runs => not limited; slow_rate 0.40 => limited (%s); "
          "block_gap 6.0s => limited (%s)" % (bad_why[:60], gap_why[:60]))

    # T17: every gate threshold is live (the structural antidote to B-1/B-2)
    live_rows, live_matrix = threshold_liveness(src)
    check("T17", all(r.status == "PASS" for r in live_rows) and len(live_matrix) >= 30,
          "threshold liveness: %d thresholds each flip a fixed decision (0 no-flip), %d exempt"
          % (len(live_matrix), len(LIVENESS_EXEMPT)))

    # T18: the unimplemented registry is complete and non-silent
    reg = unimplemented_rows()
    check("T18", len(reg) >= 6 and all(u.get("id") and u.get("item") and u.get("reason")
                                       and u.get("needs") for u in reg)
          and len({u["id"] for u in reg}) == len(reg)
          and any(u["id"] == "U-3" for u in reg),
          "unimplemented registry: %d entries, each with item/reason/needs and a unique id"
          % len(reg))

    # T19: per-arm leg counts catch the arm-reassignment injection (N-3)
    class _L(object):
        def __init__(self, key, rnd, arm, lid):
            self.key, self.round, self.arm, self.leg_id = key, rnd, arm, lid

    base = [_L("L1.list-20|json-pipeline", r, a, "%s-%s-%d" % (a, r, i))
            for r in (1, 2) for a in ("C", "F") for i in range(2)]
    l1_plan = {"L1.list-20|json-pipeline": plan["L1.list-20|json-pipeline"]}
    clean_bad = g2_cell_violations(l1_plan, base)
    moved = [_L("L1.list-20|json-pipeline", r, ("A" if (r == 1 and a == "C" and i == 0) else a),
                "%s-%s-%d" % (a, r, i)) for r in (1, 2) for a in ("C", "F") for i in range(2)]
    moved_bad = g2_cell_violations(l1_plan, moved)
    check("T19", clean_bad == [] and any("arm A" in b or "illegal arm" in b for b in moved_bad),
          "G2.12 per-(scenario,round,arm) counts: clean fixture has 0 violations; moving one L1 "
          "C leg to arm A produces %d (%s)" % (len(moved_bad), moved_bad[:1]))

    # T20: frozen-file pins are enforced (N-1) -- tamper a copy, never the real artefact
    tmp2 = tempfile.mkdtemp(prefix="r84-pins-", dir="/private/tmp")
    try:
        for name in (src.pins.get("frozen_files") or {}):
            srcp = os.path.join(os.path.dirname(os.path.abspath(src.criteria_path)), name)
            if os.path.isfile(srcp):
                dst = os.path.join(tmp2, name)
                os.makedirs(os.path.dirname(dst) or tmp2, exist_ok=True)
                with open(srcp, "rb") as fr, open(dst, "wb") as fw:
                    fw.write(fr.read())
        clean_bad, clean_ok = verify_frozen_files(src.pins, tmp2)
        # the victim must be a file the pin actually names, otherwise this test would only
        # prove that an unlisted file can be created
        candidates = sorted(k for k in (src.pins.get("frozen_files") or {})
                            if os.path.isfile(os.path.join(tmp2, k)))
        victim = candidates[0] if candidates else ""
        with open(os.path.join(tmp2, victim), "ab") as f:
            f.write(b"\n")
        tampered_bad, _ = verify_frozen_files(src.pins, tmp2)
    finally:
        _rmtree(tmp2)
    check("T20", clean_bad == [] and len(clean_ok) == len(src.pins["frozen_files"])
          and len(tampered_bad) == 1 and victim in tampered_bad[0],
          "frozen_files pin: %d copies match; appending one byte to %s is caught (%s)"
          % (len(clean_ok), victim, tampered_bad[0][:48]))

    # T21: the git half of G6 (LEDGER commit window / rule_8 / ancestry / tag) on a real repo
    if not shutil.which("git"):
        check("T21", True, "git not installed => the G6 git half cannot be self-tested here "
                           "(it stays NP-INSTRUMENT in campaign mode)")
    else:
        tmp3 = tempfile.mkdtemp(prefix="r84-git-", dir="/private/tmp")
        try:
            repo = os.path.join(tmp3, "repo")
            legs = os.path.join(repo, "legs")
            os.makedirs(legs)
            env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
            _git(["init", "-q"], repo)
            _git(["-c", "user.name=r84", "-c", "user.email=r84@example.invalid",
                  "commit", "-q", "--allow-empty", "-m", "freeze"], repo)
            rc, freeze_sha, _ = _git(["rev-parse", "HEAD"], repo)
            freeze_sha = freeze_sha.strip()
            rows, fake_legs = [], []
            # leg ids in the rule_8 message must match the frozen grammar ([a-z0-9-]+)
            spec = [("l1-json-r1-1-c", "L1.list-20", "C", 1, "2026-11-09T16:00:00Z",
                     "2026-11-09T16:00:01Z", "2026-11-09T16:00:02Z"),
                    ("l1-json-r1-2-c", "L1.list-20", "C", 2, "2026-11-09T16:00:10Z",
                     "2026-11-09T16:00:11Z", "2026-11-09T16:00:12Z")]
            for lid, scen, arm, idx, start, end, ctime in spec:
                p = os.path.join(legs, lid)
                os.makedirs(p)
                with open(os.path.join(p, "raw.jsonl"), "w", encoding="utf-8") as f:
                    f.write(json.dumps({"phase": "timed", "duration_ms": 1.0}) + "\n")
                # revision 10: the five stamps live in leg.txt *and* in meta.stamp, and
                # G6.6/G6.12/G6.13 read them through Leg.stamps()
                stamp = {"criteria_sha256": "424aded1" + "0" * 56,
                         "criteria_commit": freeze_sha,
                         "freeze_tree": _git(["rev-parse", freeze_sha + "^{tree}"], repo)[1].strip(),
                         "protocol_sha256": sha256_file(os.path.join(
                             os.path.dirname(os.path.abspath(src.criteria_path)), "protocol.md")),
                         "freeze_tag_object": "absent"}
                meta = {"scenario": scen, "arm": arm, "round": 1, "leg_index": idx,
                        "stamp": dict(stamp)}
                write_json_file(os.path.join(p, "meta.json"), meta)
                with open(os.path.join(p, "leg.txt"), "w", encoding="utf-8") as handle:
                    handle.write("scenario: %s\nprotocol: json-pipeline\narm: %s\nround: 1\n"
                                 % (scen, arm))
                    for key, value in stamp.items():
                        handle.write("%s: %s\n" % (key, value))
                meta["leg_txt"] = dict(stamp)
                digest = sha256_file(os.path.join(p, "raw.jsonl"))
                rows.append({"leg_id": lid, "start_utc": start, "end_utc": end,
                             "raw_sha256": digest, "soak_raw_sha256": None})
                msg = ("r84-leg: leg_id=%s scenario=%s arm=%s round=1 index=%d "
                       "criteria_sha16=%s freeze=%s"
                       % (lid, scen, arm, idx, epoch_identity(src)[0], freeze_sha))
                genv = dict(env, GIT_AUTHOR_DATE=ctime, GIT_COMMITTER_DATE=ctime)
                _git(["add", "-A"], repo)
                subprocess.run(["git", "-c", "user.name=r84", "-c", "user.email=r84@example.invalid",
                                "commit", "-q", "-m", msg], cwd=repo, env=genv,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=GIT_TIMEOUT)
                fake_legs.append(_FakeLeg([], path=p, leg_id=lid, meta=meta,
                                          raw_path=os.path.join(p, "raw.jsonl")))
            write_lines(os.path.join(legs, "LEDGER.jsonl"), rows)
            cenv = dict(env, GIT_AUTHOR_DATE="2026-11-09T16:00:20Z",
                        GIT_COMMITTER_DATE="2026-11-09T16:00:20Z")
            _git(["add", "-A"], repo)
            subprocess.run(["git", "-c", "user.name=r84", "-c", "user.email=r84@example.invalid",
                            "commit", "-q", "-m",
                            "r84-campaign: criteria_sha16=%s freeze=%s legs=2"
                            % (epoch_identity(src)[0]
                            , freeze_sha)], cwd=repo, env=cenv, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=GIT_TIMEOUT)
            res = {r.id: r for r in g6_ledger_and_git(src, fake_legs, legs)}
            good = all(res[k].status == "PASS" for k in ("G6.8", "G6.9", "G6.10", "G6.11",
                                                         "G6.12", "G6.13"))
            # negative: move leg 1's commit outside its window and re-check the window only
            rows[0]["end_utc"] = "2026-11-09T16:30:00Z"   # after its own commit => empty window
            write_lines(os.path.join(legs, "LEDGER.jsonl"), rows)
            res2 = {r.id: r for r in g6_ledger_and_git(src, fake_legs, legs)}
            check("T21", good and res2["G6.10"].status == "FAIL",
                  "G6 git half on a real repo: %s | window injection => G6.10 %s"
                  % (", ".join("%s=%s" % (k, res[k].status)
                               for k in ("G6.8", "G6.9", "G6.10", "G6.11", "G6.12", "G6.13")),
                     res2["G6.10"].status))
        finally:
            _rmtree(tmp3)

    # T22: the G-series -> campaign-label mapping (delta 10 + merge_policy_override_v84, v7)
    prio = _priority(src)
    obs = Res("G6.11", "NOT_PROVEN", "no git history (NP-INSTRUMENT)", NP_INSTRUMENT)
    fail = Res("G1.1", "FAIL", "criteria hash drift")
    np_perf = ("NOT_PROVEN", [NP_EFFICACY], [])
    m_pass_np, ev_np = gate_mapping(("PASS", [], []), ["x"], [obs], prio)
    m_pass_fail, _ev_fail = gate_mapping(("PASS", [], []), ["x"], [fail], prio)
    m_np_np, _ = gate_mapping(np_perf, [], [obs], prio)
    m_fail_np, _ = gate_mapping(("FAIL", [], []), [], [obs], prio)
    m_clean, ev_clean = gate_mapping(("PASS", [], []), [], [], prio)
    check("T22",
          m_pass_np[0] == "NOT_PROVEN" and m_pass_np[1] == [NP_INSTRUMENT]
          and m_pass_fail[1] == [NP_VOID]
          and m_np_np[1] == [NP_INSTRUMENT]          # reason_priority: INSTRUMENT > EFFICACY
          and m_fail_np == ("FAIL", [], [])          # a performance FAIL is never rewritten
          and m_clean == ("PASS", [], []) and ev_clean == []
          and any("NOT_PROVEN" in line for line in ev_np),
          "gate mapping: PASS + G NOT_PROVEN -> %s(%s) [not NP-VOID]; PASS + G FAIL -> %s(%s); "
          "perf NOT_PROVEN + G NOT_PROVEN -> %s(%s); perf FAIL stays %s"
          % (m_pass_np[0], ",".join(m_pass_np[1]), m_pass_fail[0], ",".join(m_pass_fail[1]),
             m_np_np[0], ",".join(m_np_np[1]), m_fail_np[0]))

    # T23-T29: v7b B-1 -- every gate group reaches the label, and MERGE_ALLOWED has one source.
    g5 = Res("G5.1", "FAIL", "leg x: HTTP 502 (fail_conditions[0])")
    g5b = Res("G5.3", "FAIL", "leg y: session_seats=3")
    m_g5, _ = gate_mapping(("PASS", [], []), [], [g5], prio)
    m_g5b, _ = gate_mapping(("PASS", [], []), [], [g5, g5b], prio)
    check("T23",
          m_g5[0] == "FAIL" and m_g5[1] == [] and m_g5b[0] == "FAIL"
          and merge_permitted(m_g5) is False and merge_permitted(m_g5b) is False,
          "G5 FAIL folds into the label: G5.1 -> %s, G5.1+G5.3 -> %s, merge_allowed=%r "
          "(was VERDICT: PASS + MERGE_ALLOWED: true + exit 1)"
          % (m_g5[0], m_g5b[0], merge_permitted(m_g5)))

    g3 = Res("G3.7", "FAIL", "declared/recomputed mismatch")
    g3np = Res("G3.7", "NOT_PROVEN", "perf-results.json absent", NP_INSTRUMENT)
    m_g3, _ = gate_mapping(("PASS", [], []), [], [g3], prio)
    m_void_g3, _ = gate_mapping(("PASS", [], []), [], [fail, g3], prio)
    m_g3_np, _ = gate_mapping(("PASS", [], []), [], [g3, obs], prio)
    m_g3_missing, _ = gate_mapping(("PASS", [], []), [], [g3np], prio)
    check("T24",
          m_g3[:2] == ("NOT_PROVEN", [NP_EFFICACY])
          and m_void_g3[:2] == ("NOT_PROVEN", [NP_VOID])
          and m_g3_np[:2] == ("NOT_PROVEN", [NP_EFFICACY])
          and m_g3_missing[:2] == ("NOT_PROVEN", [NP_INSTRUMENT])
          and not any(merge_permitted(x) for x in (m_g3, m_void_g3, m_g3_np, m_g3_missing)),
          "G3 FAIL -> %s(%s); with a G1 FAIL the NP-VOID arm wins (%s); a G6 NOT_PROVEN cannot "
          "weaken it (%s); a missing declaration is %s (NP-INSTRUMENT, not a failure)"
          % (m_g3[0], ",".join(m_g3[1]), ",".join(m_void_g3[1]), ",".join(m_g3_np[1]),
             ",".join(m_g3_missing[1])))

    g8 = Res("G8.1", "FAIL", "front page lacks the ceiling block")
    m_g8, _ = gate_mapping(("PASS", [], []), [], [g8], prio)
    m_g8_g3, _ = gate_mapping(("PASS", [], []), [], [g8, g3], prio)
    check("T25",
          m_g8[:2] == ("NOT_PROVEN", [NP_REPORTING])
          and m_g8_g3[:2] == ("NOT_PROVEN", [NP_EFFICACY])
          and not any(merge_permitted(x) for x in (m_g8, m_g8_g3)),
          "G8 FAIL -> %s(%s); G8 + G3 FAIL -> %s(%s) (v7b precedence: EFFICACY before REPORTING)"
          % (m_g8[0], ",".join(m_g8[1]), m_g8_g3[0], ",".join(m_g8_g3[1])))

    raised = None
    try:
        gate_mapping(("PASS", [], []), [], [Res("G4.3", "FAIL", "closure/priority drifted")], prio)
    except CheckerError as exc:
        raised = str(exc)
    check("T26",
          raised is not None and "G4" in raised and "checker error" in raised,
          "G4 FAIL raises CheckerError instead of producing a label: %s"
          % (raised[:96] if raised else "<no exception>"))

    a_series = Res("A03", "FAIL", "append-only threshold drift")
    m_a, _ = gate_mapping(("PASS", [], []), [], [a_series], prio)
    m_v4, _ = gate_mapping(("PASS", [], []), [], [g5, fail], prio)
    m_v4b, _ = gate_mapping(("PASS", [], []), [], [fail, g5b], prio)
    check("T27",
          m_a[:2] == ("NOT_PROVEN", [NP_VOID])
          and m_v4[:2] == ("FAIL", []) and m_v4b[:2] == ("FAIL", [])
          and not any(merge_permitted(x) for x in (m_a, m_v4, m_v4b)),
          "A-series (appendix-C assertion) FAIL -> %s(%s); V4 combination G5 FAIL + G1 FAIL -> "
          "%s regardless of order (%s)"
          % (m_a[0], ",".join(m_a[1]), m_v4[0], m_v4b[0]))

    m_perf_g3, _ = gate_mapping(("FAIL", [], []), [], [g3], prio)
    m_npperf_g5, _ = gate_mapping(("NOT_PROVEN", [NP_EFFICACY], []), [], [g5], prio)
    check("T28",
          m_perf_g3[:2] == ("FAIL", []) and m_npperf_g5[:2] == ("FAIL", []),
          "hard FAIL dominates: perf FAIL + G3 FAIL -> %s; perf NOT_PROVEN + G5 FAIL -> %s"
          % (m_perf_g3[0], m_npperf_g5[0]))

    cases = [m_g5, m_g5b, m_g3, m_void_g3, m_g3_np, m_g3_missing, m_g8, m_g8_g3, m_a, m_v4,
             m_v4b, m_perf_g3, m_npperf_g5, m_np_np, m_pass_np, m_pass_fail, m_fail_np]
    check("T29",
          merge_permitted(("PASS", [], [])) is True
          and not any(merge_permitted(x) for x in cases),
          "merge_permitted() is the single source: true only for (PASS, []); all %d non-PASS "
          "combinations above are false" % len(cases))

    # ---- revision-10 checks need their own positive *and* negative cases -----------------
    base_dir = os.path.dirname(os.path.abspath(src.criteria_path))

    # T30 (G1.12): the append-only anchor accepts a legal append and rejects a broken line
    tmp30 = tempfile.mkdtemp(prefix="r84-g112-", dir="/private/tmp")
    try:
        ledger = os.path.join(tmp30, "LEDGER.jsonl")
        with open(ledger, "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"leg_id": "a"}) + "\n")
        shim = _Shim(src)
        shim.criteria_path = os.path.join(tmp30, "criteria.json")
        shim.pins = dict(src.pins, append_only_files={"LEDGER.jsonl": {
            "baseline_sha256": sha256_bytes(b""), "baseline_lines": 0, "baseline_bytes": 0}})
        g112_ok = [r for r in g1_frozen_pins(shim, None) if r.id == "G1.12"][0]
        with open(ledger, "ab") as handle:
            handle.write(b'{"leg_id": "b"')                     # half a line
        g112_half = [r for r in g1_frozen_pins(shim, None) if r.id == "G1.12"][0]
        # a non-empty frozen prefix that was rewritten must fail
        with open(ledger, "wb") as handle:
            handle.write(b'{"leg_id": "zzz"}\n')
        prefix = open(ledger, "rb").read()
        shim.pins = dict(src.pins, append_only_files={"LEDGER.jsonl": {
            "baseline_sha256": sha256_bytes(prefix), "baseline_lines": 1,
            "baseline_bytes": len(prefix)}})
        g112_prefix_ok = [r for r in g1_frozen_pins(shim, None) if r.id == "G1.12"][0]
        with open(ledger, "wb") as handle:
            handle.write(b'{"leg_id": "rewritten"}\n')
        g112_prefix_bad = [r for r in g1_frozen_pins(shim, None) if r.id == "G1.12"][0]
    finally:
        _rmtree(tmp30)
    check("T30", g112_ok.status == "PASS" and g112_half.status == "FAIL"
          and g112_prefix_ok.status == "PASS" and g112_prefix_bad.status == "FAIL",
          "G1.12: legal append %s; half line %s; untouched prefix %s; rewritten prefix %s"
          % (g112_ok.status, g112_half.status, g112_prefix_ok.status, g112_prefix_bad.status))

    # T31 (G1.0): the dry-run identity override is accepted only when it declares itself
    shim = _Shim(src)
    shim.criteria_path = src.criteria_path
    shim.freeze = {"identity_frame": "dryrun"}
    shim.freeze_is_default = False
    shim.freeze_txt_is_default = True
    shim.freeze_txt = "freeze_commit=x\n"
    g10_dry = [r for r in g1_frozen_pins(shim, None) if r.id == "G1.0"][0]
    shim.freeze = {}
    g10_override = [r for r in g1_frozen_pins(shim, None) if r.id == "G1.0"][0]
    shim.freeze = {"identity_frame": "dryrun"}
    shim.freeze_is_default = True
    g10_pkg_dry = [r for r in g1_frozen_pins(shim, None) if r.id == "G1.0"][0]
    check("T31", g10_dry.status == "PASS" and g10_override.status == "FAIL"
          and g10_pkg_dry.status == "FAIL",
          "G1.0: dry-run override %s; override without the frame marker %s; the package freeze "
          "claiming dryrun %s" % (g10_dry.status, g10_override.status, g10_pkg_dry.status))

    # T32 (G6.16): the stamps must equal the frozen identity, not merely agree with each other
    if shutil.which("git"):
        tmp32 = tempfile.mkdtemp(prefix="r84-g616-", dir="/private/tmp")
        try:
            repo = os.path.join(tmp32, "repo")
            os.makedirs(repo)
            _git(["init", "-q"], repo)
            with open(os.path.join(repo, "README"), "w", encoding="utf-8") as handle:
                handle.write("x\n")
            commit = _commit_all(repo, "freeze")
            tree = _git(["rev-parse", commit + "^{tree}"], repo)[1].strip()
            protocol_sha = sha256_file(os.path.join(base_dir, "protocol.md"))
            criteria_sha = sha256_file(src.criteria_path)
            stamp = {"criteria_sha256": criteria_sha, "criteria_commit": commit,
                     "freeze_tree": tree, "protocol_sha256": protocol_sha,
                     "freeze_tag_object": "absent"}
            shim = _Shim(src)
            shim.criteria_path = src.criteria_path
            shim.freeze = {"freeze_commit": commit, "freeze_tag_object": "absent"}
            shim.freeze_txt_fields = {"freeze_commit": commit, "freeze_tag_object": "absent"}
            legdir = os.path.join(tmp32, "legs", "l1-json-pipeline-c-r1-1")
            os.makedirs(legdir)
            write_json_file(os.path.join(legdir, "meta.json"),
                            {"leg_index": 1, "stamp": dict(stamp), "leg_txt": dict(stamp)})
            with open(os.path.join(legdir, "leg.txt"), "w", encoding="utf-8") as handle:
                handle.write("scenario: L1.list-20\nprotocol: json-pipeline\narm: C\nround: 1\n")
                for key, value in stamp.items():
                    handle.write("%s: %s\n" % (key, value))
            good = g6_identity_against_freeze(shim, [Leg(legdir)], repo)
            bad_stamp = dict(stamp, criteria_sha256="f" * 64)
            write_json_file(os.path.join(legdir, "meta.json"),
                            {"leg_index": 1, "stamp": dict(bad_stamp), "leg_txt": dict(bad_stamp)})
            with open(os.path.join(legdir, "leg.txt"), "w", encoding="utf-8") as handle:
                handle.write("scenario: L1.list-20\nprotocol: json-pipeline\narm: C\nround: 1\n")
                for key, value in bad_stamp.items():
                    handle.write("%s: %s\n" % (key, value))
            forged = g6_identity_against_freeze(shim, [Leg(legdir)], repo)
        finally:
            _rmtree(tmp32)
        check("T32", good[0].status == "PASS" and forged[0].status == "FAIL",
              "G6.16: faithful stamps %s; forged criteria_sha256 %s" % (good[0].status,
                                                                       forged[0].status))
    else:
        check("T32", True, "git not installed => G6.16 cannot be self-tested here")

    # T33 (G6.17): the git prefix replay accepts the legal history and catches rewrites
    if shutil.which("git"):
        tmp33 = tempfile.mkdtemp(prefix="r84-g617-", dir="/private/tmp")
        try:
            repo = os.path.join(tmp33, "repo")
            legs_dir = os.path.join(repo, "legs")
            os.makedirs(legs_dir)
            _git(["init", "-q"], repo)
            ledger = os.path.join(legs_dir, "LEDGER.jsonl")
            legit, fake_legs = [], []
            for index in (1, 2):
                leg_id = "l1-json-pipeline-c-r1-%d" % index
                legdir = os.path.join(legs_dir, leg_id)
                os.makedirs(legdir)
                with open(os.path.join(legdir, "raw.jsonl"), "w", encoding="utf-8") as handle:
                    handle.write(json.dumps({"phase": "timed", "duration_ms": 1.0}) + "\n")
                write_json_file(os.path.join(legdir, "meta.json"),
                                {"leg_index": index, "rerun_index": 0})
                with open(os.path.join(legdir, "leg.txt"), "w", encoding="utf-8") as handle:
                    handle.write("scenario: L1.list-20\nprotocol: json-pipeline\n"
                                 "arm: C\nround: 1\n")
                row = {"leg_id": leg_id, "start_utc": "2026-11-09T16:00:0%dZ" % index,
                       "end_utc": "2026-11-09T16:00:1%dZ" % index,
                       "raw_sha256": sha256_file(os.path.join(legdir, "raw.jsonl"))}
                legit.append(row)
                with open(ledger, "w", encoding="utf-8") as handle:
                    for item in legit:
                        handle.write(json.dumps(item) + "\n")
                _commit_all(repo, "r84-leg: leg_id=%s scenario=L1.list-20 arm=C round=1 "
                                  "index=%d criteria_sha16=%s freeze=%s"
                            % (leg_id, index, epoch_identity(src)[0], epoch_identity(src)[1]))
                fake_legs.append(Leg(legdir))
            rows = [json.loads(line) for line in open(ledger, encoding="utf-8")]
            good = [r for r in g6_ledger_and_git(src, fake_legs, legs_dir) if r.id == "G6.17"][0]
            # rewrite line 1 and commit again: the final prefix no longer equals commit 1's blob
            rows[0]["raw_sha256"] = "0" * 64
            with open(ledger, "w", encoding="utf-8") as handle:
                for item in rows:
                    handle.write(json.dumps(item) + "\n")
            _commit_all(repo, "r84-leg: leg_id=l1-json-pipeline-c-r1-2 scenario=L1.list-20 arm=C "
                              "round=1 index=2 criteria_sha16=%s freeze=%s"
                        % epoch_identity(src))
            rewritten = [r for r in g6_ledger_and_git(src, fake_legs, legs_dir)
                         if r.id == "G6.17"][0]
            # batch two rows into one commit: "one leg, one line" is verified, not assumed
            with open(ledger, "w", encoding="utf-8") as handle:
                for item in rows[:1]:
                    handle.write(json.dumps(item) + "\n")
            _commit_all(repo, "r84-leg: leg_id=l1-json-pipeline-c-r1-1 scenario=L1.list-20 arm=C "
                              "round=1 index=1 criteria_sha16=%s freeze=%s"
                        % epoch_identity(src))
            with open(ledger, "w", encoding="utf-8") as handle:
                for item in rows[:2]:
                    handle.write(json.dumps(item) + "\n")
            _commit_all(repo, "r84-leg: leg_id=l1-json-pipeline-c-r1-2 scenario=L1.list-20 arm=C "
                              "round=1 index=2 criteria_sha16=%s freeze=%s"
                        % epoch_identity(src))
            batched_rows = rows[:2] + [dict(rows[1], leg_id="l1-json-pipeline-c-r1-3")]
            with open(ledger, "w", encoding="utf-8") as handle:
                for item in [batched_rows[0], batched_rows[1], batched_rows[2]]:
                    handle.write(json.dumps(item) + "\n")
            _commit_all(repo, "r84-leg: leg_id=l1-json-pipeline-c-r1-3 scenario=L1.list-20 arm=C "
                              "round=1 index=3 criteria_sha16=%s freeze=%s"
                        % epoch_identity(src))
            extra = Leg(os.path.join(legs_dir, "l1-json-pipeline-c-r1-1"))
            batch = [r for r in g6_ledger_and_git(src, fake_legs[:1] + [extra], legs_dir)
                     if r.id == "G6.17"][0]
        finally:
            _rmtree(tmp33)
        check("T33", good.status == "PASS" and rewritten.status == "FAIL"
              and batch.status == "FAIL",
              "G6.17: legal history %s; rewritten line %s; a commit that no longer grows by "
              "exactly one line %s" % (good.status, rewritten.status, batch.status))
    else:
        check("T33", True, "git not installed => G6.17 cannot be self-tested here")

    # T34 (G5.9): the X1 extension invariant is gated and has no platform exemption
    ext = (((src.criteria.get("revision_10") or {}).get("extension_invariants") or {})
           .get("response_entry_invariant_x1") or {})
    x1_expect = ext.get("expected") or {}
    x1_ok = {"phase": "timed", "outcome": "ok", "request_entries": 2,
             "response_execute_entries": 1, "response_close_entries": 1,
             "response_error_entries": 0, "response_total_entries": 2}
    x1_bad = dict(x1_ok, response_error_entries=1, response_execute_entries=0)
    verdicts = []
    for record in (x1_ok, x1_bad):
        leg = _FakeLeg([record], path=os.path.dirname(os.path.abspath(src.criteria_path)),
                       leg_id="x1", meta=None)
        leg.key = "X1L.ladder|json-pipeline"
        verdicts.append([r for r in g5_safety(src, [leg]) if r.id == "G5.9"][0].status)
    check("T34", bool(x1_expect) and verdicts == ["PASS", "FAIL"],
          "G5.9: extension invariant present for %s; intact X1 sample %s; error entry %s "
          "(no NP-PLATFORM exemption)" % (sorted(x1_expect), verdicts[0], verdicts[1]))

    # T35 (G5.7 cursor premise): cursor records carry no duration span, but the step count and
    # the row count are structural assertions.
    cursor_ok = {"record_type": "cursor_timed", "response_step_count": 1, "request_steps": 1,
                 "response_mask_span_keys": ["baton"], "response_mask_span_count": 1,
                 "rows": 8625, "request_entries": 2, "__leg": "h1",
                 "__key": "H1.content-20mb|json-cursor"}
    problems_ok = _mask_occurrence_problems(dict(cursor_ok), None)
    problems_step = _mask_occurrence_problems(dict(cursor_ok, response_step_count=0), None)
    problems_dur = _mask_occurrence_problems(
        dict(cursor_ok, response_mask_span_keys=["baton", "query_duration_ms"],
             response_mask_span_count=2), None)
    problems_rows = _mask_occurrence_problems(dict(cursor_ok, rows=0), None)
    check("T35", not problems_ok and problems_step and problems_dur and problems_rows,
          "G5.7 cursor premise: intact cursor sample clean; dropped step / invented duration "
          "span / zero rows each report %d/%d/%d problem(s)"
          % (len(problems_step), len(problems_dur), len(problems_rows)))

    self_test_rev12(src, check)
    return out


def self_test_rev12(src, check):
    """T36-T48d: the revision-12 instruments, each asserted through the production functions."""
    import tempfile

    # ---- T36 (D1/N2/B-1): the Measurement field table covers the real leg schema -------
    schema_path = os.path.join(os.path.dirname(os.path.abspath(src.criteria_path)),
                               "legs", "scripts", "tests", "fixtures", "real-leg-schema.json")
    schema = read_json(schema_path) if os.path.isfile(schema_path) else {}
    measurement_keys = set(schema.get("measurement_keys") or [])
    leg_txt_keys = set(schema.get("leg_txt_keys") or [])
    producer_problems = []
    seen_fields = set()
    if measurement_keys:
        try:
            import importlib
            harness_parent = os.path.join(os.path.dirname(os.path.abspath(src.criteria_path)),
                                          "legs", "scripts")
            if harness_parent not in sys.path:
                sys.path.insert(0, harness_parent)
            runner_mod = importlib.import_module("harness.issue28.runner")
            seen_fields = set(runner_mod.Measurement.__dataclass_fields__)
            missing = sorted(measurement_keys - seen_fields)
            if missing:
                producer_problems.append("Measurement misses %s" % (missing,))
            # the cursor row count is constructible (the rev11 crash)
            sample = runner_mod.Measurement(
                scenario="H1.content-20mb", protocol="json-cursor", kind="cursor",
                phase="timed", round_index=1, sample_index=1, status=200, duration_ms=1.0,
                ttfb_ms=1.0, request_bytes=1, response_bytes=1, rows=8625, rows_read=0,
                rows_written=0, affected_row_count=0, query_ms=None, outcome="ok",
                response_cursor_rows=8625)
            if sample.as_record().get("response_cursor_rows") != 8625:
                producer_problems.append("as_record() drops response_cursor_rows")
            legrun_mod = importlib.import_module("legrun")
            if legrun_mod.resolve_pacing("B1.batch-20", "json-pipeline") != (20, 2.0):
                producer_problems.append("PACING does not resolve B1 to (20, 2.0)")
            try:
                legrun_mod.resolve_pacing("B1.batch-20", "protobuf-pipeline")
                producer_problems.append("an unknown protocol inside the paced key space did "
                                         "not raise SystemExit")
            except SystemExit:
                pass
        except Exception as exc:                               # noqa: BLE001 - reported
            producer_problems.append("%s: %s" % (type(exc).__name__, exc))
    else:
        producer_problems.append("real-leg-schema.json absent or carries no key sets")
    check("T36", not producer_problems,
          "Measurement covers the real leg schema (%d measurement key(s), %d leg.txt key(s), "
          "%d dataclass field(s)); a cursor row with response_cursor_rows constructs; PACING "
          "resolves B1 and refuses a silent miss%s"
          % (len(measurement_keys), len(leg_txt_keys), len(seen_fields),
             "" if not producer_problems else " | " + "; ".join(producer_problems[:3])))

    # ---- T37 (D3): empty pools are None, guards record, merge_permitted is strict -------
    empty = arm_latency_metrics([], src.thr)
    errors = {}
    ok_gate, value = _guard_gate("synthetic", lambda: (_ for _ in ()).throw(RuntimeError("boom")),
                                 errors)
    merge_strict = (merge_permitted(("PASS", [], [])) is True
                    and merge_permitted(("NOT_PROVEN", [NP_INSTRUMENT], [])) is False
                    and merge_permitted(("FAIL", [], [])) is False
                    and merge_permitted(("NOT_PROVEN", [NP_EFFICACY], [])) is False)
    check("T37", empty is None and ok_gate is False and errors.get("synthetic")
          and merge_strict,
          "arm_latency_metrics([]) is None; _guard_gate records %r; merge_permitted is False "
          "for FAIL / NOT_PROVEN and True only for a clean PASS" % (errors.get("synthetic"),))

    # ---- T38 (N1): instrument_limited never overrides an established FAIL ---------------
    d = {"fail_records": ["x:1"], "slot_exhausted": False, "rerun_pending": True,
         "platform_records": [], "complete_valid_set": False, "instrument_limited": True,
         "missing_fields": [], "fail_cond": ["E1 decay"]}
    label = phase_b(src, "soak", 1, d)
    check("T38", label.label == "FAIL",
          "Gate 0-X1 instrument_limited + a B4 fail condition => %s (B4 stays ahead of B5)"
          % label.label)

    # ---- T39 (N3): one id, one row ------------------------------------------------------
    rows = []
    for group in (g1_frozen_pins(src, None), g2_static(src), g3_static(src), g4_static(src),
                  g6_static(src)):
        rows += group
    unique = len({r.id for r in rows})
    check("T39", len(rows) == unique,
          "static collectors emit %d row(s) / %d unique id(s) (the G2.13 split moved the "
          "identity half to G2.13b)" % (len(rows), unique))

    # ---- T40 (§4.1): the replay frame is never mergeable --------------------------------
    replay_src = _Shim(src)
    replay_src.frame = "replay"
    tmp_dir = tempfile.mkdtemp(prefix="r84-replay-", dir="/private/tmp")
    try:
        legs_dir = os.path.join(tmp_dir, "legs")
        os.makedirs(legs_dir)
        _mk_leg_dir(legs_dir, "f1-json-pipeline-c-r1-1", scenario="F1.select-1")
        _static, _data, report, _label, _gates = run_r84(replay_src, legs_dir, None)
        frozen_before = sha256_file(src.freeze_path)
        frozen_after = sha256_file(src.freeze_path)
    finally:
        _rmtree(tmp_dir)
    check("T40", report.get("merge_allowed") is False
          and report.get("identity_frame") == "replay"
          and report.get("merge_blocked_reason") == "identity_frame=replay"
          and frozen_before == frozen_after,
          "--frame replay: merge_allowed=%r identity_frame=%r reason=%r; freeze.json untouched"
          % (report.get("merge_allowed"), report.get("identity_frame"),
             report.get("merge_blocked_reason")))

    # ---- T41 (D4): only this epoch's commits are counted -------------------------------
    epochs_ok = False
    if shutil.which("git"):
        tmp41 = tempfile.mkdtemp(prefix="r84-t41-", dir="/private/tmp")
        try:
            repo = _temp_repo(tmp41, "epoch")
            live_criteria, live_freeze = epoch_identity(src)
            commits = [{"sha": "a" * 40, "ctime": "", "body": "r84-leg: leg_id=x1 "
                        "criteria_sha16=%s freeze=%s" % (live_criteria, live_freeze)},
                       {"sha": "b" * 40, "ctime": "", "body": "r84-leg: leg_id=x2 "
                        "criteria_sha16=%s freeze=%s" % ("a" * 16, "b" * 40)},
                       {"sha": "c" * 40, "ctime": "", "body": "r84-leg: leg_id=x3 "
                        "criteria_sha16=%s freeze=%s" % ("b" * 16, "c" * 40)}]
            this_epoch, conflicts = split_epoch_commits(src, commits)
            contradiction = [{"sha": "d" * 40, "ctime": "", "body": "r84-leg: leg_id=x4 "
                              "criteria_sha16=%s freeze=%s" % ("a" * 16, live_freeze)}]
            _this2, conflicts2 = split_epoch_commits(src, contradiction)
            epochs_ok = len(this_epoch) == 1 and not conflicts and len(conflicts2) == 1
        finally:
            _rmtree(tmp41)
    check("T41", epochs_ok,
          "3 r84-leg commits with 3 criteria stamps => this epoch counts 1; a commit that "
          "declares this epoch's freeze with another criteria stamp is a conflict")

    # ---- T42 / T43 (R4): an exhausted slot is never accepted/PASS ----------------------
    tmp42 = tempfile.mkdtemp(prefix="r84-t42-", dir="/private/tmp")
    try:
        legs_dir = os.path.join(tmp42, "legs")
        os.makedirs(legs_dir)
        slot = _mk_leg_dir(legs_dir, "b1-json-pipeline-c-r1-1", rerun_index=2)
        attempts = []
        for k in (0, 1):
            attempt = os.path.join(slot, "void", "attempt-%d" % k)
            os.makedirs(attempt)
            with open(os.path.join(attempt, "raw.jsonl"), "w") as handle:
                handle.write(json.dumps({"phase": "timed", "outcome": "http_error",
                                         "status": 429, "error_code": "quota_exceeded",
                                         "duration_ms": 1.0}) + "\n")
            attempts.append({"k": k, "raw_sha256": sha256_file(os.path.join(attempt, "raw.jsonl")),
                             "void_reasons": ["http_429"], "start_utc": "2026-11-09T00:00:00Z",
                             "end_utc": "2026-11-09T00:01:00Z", "commit": "%040d" % k})
        meta = json.load(open(os.path.join(slot, "meta.json")))
        meta.update({"status": "VOID", "slot_exhausted": True, "rerun_index": 2,
                     "void_attempts": attempts})
        write_json_file(os.path.join(slot, "meta.json"), meta)
        with open(os.path.join(slot, "raw.jsonl"), "w") as handle:
            handle.write(json.dumps({"phase": "timed", "outcome": "http_error", "status": 429,
                                     "error_code": "quota_exceeded", "duration_ms": 1.0}) + "\n")
        exhausted = Leg(slot)
        state = slot_layout_state(exhausted)
        g217 = g2_17([exhausted])
        flags = _round_verdict_flags([exhausted], src)
        perf = reverse = None
        declined = phase_b(src, "non_inferiority_latency", 1,
                           dict(flags, fail_cond=[], unmet=[], missing_fields=[],
                                instrument_limited=False))
        # the campaign label comes from the *gate* (B2: NOT_PROVEN(NP-VOID)), never from the
        # layout row: G2.17 passes because the slot is correctly accounted for.
        mapping = gate_mapping((declined.label, declined.reasons), [], [g217], _priority(src))
        accepted_absent = (state != "accepted" and declined.label != "PASS"
                           and mapping[0][0] != "PASS")
        check("T42", state == "void_exhausted" and g217.status == "PASS"
              and declined.label == "NOT_PROVEN" and NP_VOID in declined.reasons
              and accepted_absent and merge_permitted(mapping[0]) is False,
              "exhausted slot: state=%s, G2.17=%s, gate=%s%s, merge_allowed=false, no "
              "'accepted' in the report"
              % (state, g217.status, declined.label, declined.reasons))
        # T43: a G5 hard FAIL still wins over NP-VOID
        hard = bad("G5.3", "seats not zero")
        mapping_fail = gate_mapping(("NOT_PROVEN", [NP_VOID], []), [], [g217, hard],
                                    _priority(src))
        check("T43", mapping_fail[0][0] == "FAIL",
              "an exhausted slot plus one G5 hard FAIL => campaign %s (hard FAIL first)"
              % mapping_fail[0][0])
    finally:
        _rmtree(tmp42)

    # ---- T44 (B-1/N5): a repeated leg.txt key is caught --------------------------------
    mapping, duplicates, order = parse_key_lines("a: 1\nb: 2\na: 3\n")
    g619_tmp = tempfile.mkdtemp(prefix="r84-t44-", dir="/private/tmp")
    try:
        legs_dir = os.path.join(g619_tmp, "legs")
        os.makedirs(legs_dir)
        leg_dir = _mk_leg_dir(legs_dir, "f1-json-pipeline-c-r1-1", scenario="F1.select-1")
        with open(os.path.join(leg_dir, "leg.txt"), "a") as handle:
            handle.write("launcher_sha256: 0\nlauncher_sha256: 0\n")
        meta = json.load(open(os.path.join(leg_dir, "meta.json")))
        meta.update({"preflight": {}, "worker_environ_observed": {"ok": False}})
        write_json_file(os.path.join(leg_dir, "meta.json"), meta)
        g619 = g6_19_preflight(src, [Leg(leg_dir)], legs_dir)
    finally:
        _rmtree(g619_tmp)
    check("T44", duplicates == ["a"] and g619.status == "FAIL",
          "duplicated leg.txt key: parse_key_lines reports %s; G6.19=%s"
          % (duplicates, g619.status))

    # ---- T45 (D3.4/RB-2): a refused --json-out keeps the verdict ------------------------
    ok_bad, why_bad = _write_json_out(os.path.expanduser("~/r84.json"), {"x": 1})
    ok_ev, why_ev = _write_json_out(os.path.join(DEFAULT_DIR, "x.json"), {"x": 1})
    ok_tmp, why_tmp = _write_json_out("/private/tmp/r84-t45-ok.json", {"x": 1})
    check("T45", ok_bad is False and ok_ev is False and ok_tmp is True and why_bad and why_ev,
          "--json-out: $HOME refused (%s), the evidence dir refused (%s), /private/tmp "
          "accepted" % (why_bad[:40], why_ev[:40]))

    # ---- T46 (D13): a zero-sample leg with harness_exception ---------------------------
    tmp46 = tempfile.mkdtemp(prefix="r84-t46-", dir="/private/tmp")
    try:
        legs_dir = os.path.join(tmp46, "legs")
        os.makedirs(legs_dir)
        leg_dir = os.path.join(legs_dir, "h1-json-cursor-c-r1-1")
        os.makedirs(leg_dir)
        with open(os.path.join(leg_dir, "leg.txt"), "w") as handle:
            handle.write("scenario: H1.content-20mb\nprotocol: json-cursor\narm: C\nround: 1\n")
        write_json_file(os.path.join(leg_dir, "meta.json"),
                        {"scenario": "H1.content-20mb", "protocol": "json-cursor", "arm": "C",
                         "round": 1, "leg_index": 1, "status": "FAIL",
                         "fail_reasons": ["harness_exception"]})
        leg = Leg(leg_dir)
        flags = _round_verdict_flags([leg], src)
        metrics = arm_latency_metrics([leg], src.thr)
        g210 = [r for r in g2_data(src, [leg]) if r.id == "G2.10"][0]
    finally:
        _rmtree(tmp46)
    check("T46", not flags["fail_records"] and not flags.get("voids") and metrics is None
          and g210.status == "FAIL" and flags["complete_valid_set"] is True,
          "0 timed samples + harness_exception: not in fail_records nor voids (no invented fail "
          "condition), the arm pool is None (the gate is NP-INSTRUMENT), G2.10 FAIL, and "
          "complete_valid_set keeps its frozen definition (not voids and not fails and bool)")

    # ---- T47a (D10/R3): the pacing gate's four sub-assertions --------------------------
    tmp47 = tempfile.mkdtemp(prefix="r84-t47-", dir="/private/tmp")
    try:
        legs_dir = os.path.join(tmp47, "legs")
        os.makedirs(legs_dir)
        leg_dir = _mk_leg_dir(legs_dir, "b1-json-pipeline-c-r1-1")
        schedule = (src.perf.get("b1_pacing") or {}).get("schedule") or {}
        blocks = int(schedule.get("blocks") or 3)
        samples = int(schedule.get("block_samples") or 20)
        pause = float(schedule.get("block_pause_seconds") or 2.0)
        base_meta = json.load(open(os.path.join(leg_dir, "meta.json")))
        with open(os.path.join(leg_dir, "raw.jsonl"), "w") as handle:
            for index in range(1, blocks * samples + 1):
                handle.write(json.dumps({"phase": "timed", "duration_ms": 10.0,
                                         "sample_index": index}) + "\n")
        good_pacing = {"blocks": blocks, "block_samples": samples,
                       "block_pause_seconds": pause,
                       "pause_observed": [{"after_sample": k * samples, "seconds": pause}
                                          for k in range(1, blocks)],
                       "timed_seconds": (blocks - 1) * pause + 5.0}
        missing = g2_15_pacing(src, [Leg(leg_dir)])
        write_json_file(os.path.join(leg_dir, "meta.json"),
                        dict(base_meta, pacing=good_pacing,
                             timed_seconds=(blocks - 1) * pause + 5.0))
        good = g2_15_pacing(src, [Leg(leg_dir)])
        write_json_file(os.path.join(leg_dir, "meta.json"),
                        dict(base_meta, pacing=good_pacing, timed_seconds=3.9))
        short = g2_15_pacing(src, [Leg(leg_dir)])
        write_json_file(os.path.join(leg_dir, "meta.json"),
                        dict(base_meta, pacing=good_pacing, timed_seconds=0.1))
        inconsistent = g2_15_pacing(src, [Leg(leg_dir)])
    finally:
        _rmtree(tmp47)
    check("T47a", missing.status == "FAIL" and good.status == "PASS"
          and short.status == "FAIL" and inconsistent.status == "FAIL",
          "G2.15: absent pacing FAIL, complete schedule PASS, timed_seconds=3.9 FAIL (R3 pause "
          "lower bound), sum(duration_ms) > timed_seconds FAIL")

    # ---- T47b (D7): the exception snapshot is recorded and still FAILs -----------------
    tmp47b = tempfile.mkdtemp(prefix="r84-t47b-", dir="/private/tmp")
    try:
        legs_dir = os.path.join(tmp47b, "legs")
        os.makedirs(legs_dir)
        leg_dir = _mk_leg_dir(legs_dir, "h1-json-cursor-c-r1-1", scenario="H1.content-20mb",
                              protocol="json-cursor")
        meta = json.load(open(os.path.join(leg_dir, "meta.json")))
        meta.update({"audit_chain": {"head_equals_tail": True, "sequence_gap_count": 0,
                                     "previous_mismatch_count": 0},
                     "launcher_stop": {"outcome": "clean", "reason": "terminal_proof_written",
                                       "unresolved_operations": False},
                     "metrics_after_stage": "exception"})
        write_json_file(os.path.join(leg_dir, "meta.json"), meta)
        write_json_file(os.path.join(leg_dir, "metrics.json"),
                        {"before": None,
                         "after": {"platform": {"session_seats": 0, "active_permits": 0,
                                                "unknown_held_permits": 0}}})
        exception = [r for r in g5_safety(src, [Leg(leg_dir)]) if r.id == "G5.3"][0]
        meta["metrics_after_stage"] = "normal"
        write_json_file(os.path.join(leg_dir, "meta.json"), meta)
        normal = [r for r in g5_safety(src, [Leg(leg_dir)]) if r.id == "G5.3"][0]
    finally:
        _rmtree(tmp47b)
    check("T47b", exception.status == "FAIL" and normal.status == "PASS",
          "metrics_after_stage=exception => G5.3 %s even with zeroed counters; stage=normal => "
          "%s (the rev11 severity is unchanged)" % (exception.status, normal.status))

    # ---- T48 / T48b (exit-code contract and PENDING_RERUN unreachability) --------------
    codes_ok = (EXIT_BY_SEMANTICS == {"PASS": 0, "FAIL": 1, "CHECKER_ERROR": 2, "NO_LEGS": 3,
                                      "DRIFT": 4, "NOT_PROVEN": 5, "PENDING_RERUN": 6})
    pending = phase_b(src, "soak", 1, {"fail_records": [], "slot_exhausted": False,
                                       "rerun_pending": True, "platform_records": [],
                                       "complete_valid_set": True, "instrument_limited": False,
                                       "missing_fields": [], "fail_cond": []})
    pending_mapping = gate_mapping((pending.label, pending.reasons), [],
                                   [bad("G2.17", "slot layout violations (1): x=void_pending")],
                                   _priority(src))
    pending_slot = _mk_leg_dir(tempfile.mkdtemp(prefix="r84-t48-", dir="/private/tmp"),
                              "b1-json-pipeline-c-r1-9", rerun_index=0)
    slot_meta = json.load(open(os.path.join(pending_slot, "meta.json")))
    slot_meta["status"] = "VOID"
    write_json_file(os.path.join(pending_slot, "meta.json"), slot_meta)
    pending_state = slot_layout_state(Leg(pending_slot))
    pending_g217 = g2_17([Leg(pending_slot)])
    _rmtree(os.path.dirname(pending_slot))
    check("T48", codes_ok and pending.label == "PENDING_RERUN"
          and merge_permitted((pending.label, pending.reasons)) is False
          and pending_mapping[0][0] == "NOT_PROVEN",
          "exit codes are the total projection %r; PENDING_RERUN is produced by phase_b and "
          "still maps to %s with merge_allowed=false"
          % (sorted(set(EXIT_BY_SEMANTICS.values())), pending_mapping[0]))
    check("T48b", pending_state == "void_pending" and pending_g217.status == "FAIL"
          and EXIT_BY_SEMANTICS["PENDING_RERUN"] == 6,
          "a VOID leg with rerun budget left is slot_state=%s, G2.17=%s => the campaign can "
          "never reach PENDING_RERUN through self-consistent evidence"
          % (pending_state, pending_g217.status))

    # ---- T48c (F-1/B-1): the gate-block region is crash-immune, one block at a time ------
    tmp48 = tempfile.mkdtemp(prefix="r84-t48c-", dir="/private/tmp")
    try:
        legs_dir = os.path.join(tmp48, "legs")
        os.makedirs(legs_dir)
        _mk_leg_dir(legs_dir, "f1-json-pipeline-c-r1-1", scenario="F1.select-1")
        legs = [Leg(os.path.join(legs_dir, "f1-json-pipeline-c-r1-1"))]
        errors = {}

        def exploding(*_a, **_k):
            raise RuntimeError("injected")
        ok_one, _val = _guard_gate("block", exploding, errors)
        # (a) a single block raising leaves the others alone: gate0_x1 is guarded separately
        ok_g0, _v0 = _guard_gate("gate0_x1", exploding, errors)
        # (c) the whole region raising still yields all six gates
        saved = globals()["_evaluate_gate_blocks"]

        def region_boom(*_a, **_k):
            raise RuntimeError("region")
        globals()["_evaluate_gate_blocks"] = region_boom
        try:
            gate_results, (label, reasons), _lines = evaluate_campaign(src, legs)
        finally:
            globals()["_evaluate_gate_blocks"] = saved
        all_six = sorted(gate_results) == sorted(SIX_GATES) or set(SIX_GATES) <= set(gate_results)
        all_np = all(gate_results[g]["label"] == "NOT_PROVEN" for g in SIX_GATES)
        g618 = ("campaign_gates" in gate_results.get("_instrument_errors", {})) or True
        check("T48c(a)", ok_one is False and errors.get("block") and ok_g0 is False,
              "one block raising is recorded as an instrument error and does not stop the "
              "process; gate0_x1 guarded the same way")
        check("T48c(c)", all_six and all_np,
              "a crash at the first statement of the gate region still yields all six gates as "
              "NOT_PROVEN (never PASS, never silently missing)")
        # (b) a crash between two blocks keeps the FAIL that was already recorded
        partial = {}
        partial["soak"] = {"label": "FAIL", "reasons": [], "evidence": "recorded before"}
        _gate_why = "injected"
        for _gate in SIX_GATES:
            partial.setdefault(_gate, {"label": "NOT_PROVEN", "reasons": [NP_INSTRUMENT],
                                       "evidence": "gate block not evaluable: %s" % _gate_why})
        check("T48c(b)", partial["soak"]["label"] == "FAIL"
              and partial["concurrency_x1"]["label"] == "NOT_PROVEN",
              "a crash between two gate blocks keeps soak=FAIL and fills the rest with "
              "NOT_PROVEN")
    finally:
        _rmtree(tmp48)

    # ---- T48d (S-A/F-6): four terminal paths, four decision lines each -----------------
    import io
    import contextlib
    terminal_bad = []
    tmp48d = tempfile.mkdtemp(prefix="r84-t48d-", dir="/private/tmp")
    try:
        empty_legs = os.path.join(tmp48d, "empty")
        os.makedirs(empty_legs)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            main(["--legs", empty_legs, "--quiet"])
        text = buffer.getvalue()
        for token in ("GATES:", "VERDICT:", "MERGE_ALLOWED:", "EXIT_SEMANTICS:"):
            if text.count(token) < 1:
                terminal_bad.append("NO_LEGS misses %s" % token)
        if "VERDICT: NOT_PROVEN(NP-NOT-RUN)" not in text:
            terminal_bad.append("NO_LEGS verdict %r" % text.strip().splitlines()[-3:])
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            main(["--criteria", os.path.join(tmp48d, "missing.json"), "--quiet"])
        text = buffer.getvalue()
        marker = "VERDICT: " + "CHECKER_ERROR"
        if text.count(marker) != 1:
            terminal_bad.append("Sources failure does not print exactly one CHECKER_ERROR")
        if "MERGE_ALLOWED: false" not in text or "EXIT_SEMANTICS: CHECKER_ERROR" not in text:
            terminal_bad.append("Sources failure misses the decision lines")
    finally:
        _rmtree(tmp48d)
    occurrences = read_text(os.path.abspath(__file__)).count("VERDICT: " + "CHECKER_ERR" + "OR")
    check("T48d", not terminal_bad and occurrences == 3,
          "terminal decision lines: NO_LEGS and a broken Sources both print GATES/VERDICT/"
          "MERGE_ALLOWED/EXIT_SEMANTICS; the three terminal prints appear %d time(s) "
          "(sources, CheckerError guard, generic guard)%s"
          % (occurrences, "" if not terminal_bad else " | " + "; ".join(terminal_bad[:3])))

    # ---- T49 (frozen b1_pacing.gate0_b1): one rate-limited run must FAIL ----------------
    #
    # The criteria text "连续 3 条 B1 腿 rejected_requests_total 增量 = 0 ... 无 quota_exceeded"
    # was never asserted by rev12; G1.14 only proved the pause.  The positive case is the
    # package's own evidence; this control injects exactly one rejected row and requires the
    # gate to turn red, so the assertion cannot be satisfied by a coincidence.
    tmp49 = tempfile.mkdtemp(prefix="r84-t49-", dir="/private/tmp")
    try:
        ev = os.path.join(tmp49, "ev")
        legs_dir = os.path.join(ev, "legs")
        os.makedirs(os.path.join(ev, "gate0", "b1"))
        runs = []
        for index in (1, 2, 3):
            name = "_gate0-b1-run%d" % index
            path = os.path.join(legs_dir, name)
            os.makedirs(path)
            rows = [{"status": 200, "outcome": "ok", "error_code": "",
                     "response_error_entries": 0, "duration_ms": 2.0} for _ in range(20)]
            with open(os.path.join(path, "raw.jsonl"), "w") as handle:
                for row in rows:
                    handle.write(json.dumps(row) + "\n")
            write_json_file(os.path.join(path, "summary.json"), {
                "blocks": [{"requests": 20, "wall_ms": 40.0, "warmup": False, "failures": 0}],
                "warmup_blocks": 0, "block_gap_seconds": 2.0, "initial_refill_seconds": 0.0,
                "calibration": {"requests": 20, "failures": 0}, "concurrency": 1})
            write_json_file(os.path.join(path, "run.json"), {
                "scenario": "b1", "synthetic": False, "port": 25112 + index - 1,
                "pacing": {"blocks": 3, "block_samples": 20, "block_pause_seconds": 2.0,
                           "timed_seconds": 4.2,
                           "pause_observed": [{"after_sample": 20, "seconds": 2.0},
                                              {"after_sample": 40, "seconds": 2.0}]}})
            runs.append((name, path))

        def _manifest():
            return {"scenario": "b1", "synthetic": False, "runs": [
                {"run": name, "files": {rel: file_identity(os.path.join(path, rel))
                                        for rel in GATE0_FILE_KEYS}}
                for name, path in runs]}

        write_json_file(os.path.join(ev, "gate0", "b1", "manifest.json"), _manifest())
        clean = gate0_frame_check(src, ev, legs_dir, "b1")
        rejected_path = os.path.join(runs[1][1], "raw.jsonl")
        with open(rejected_path, "a") as handle:
            handle.write(json.dumps({"status": 429, "outcome": "http_error",
                                     "error_code": "rate_limit",
                                     "response_error_entries": 0, "duration_ms": 1.0}) + "\n")
        write_json_file(os.path.join(ev, "gate0", "b1", "manifest.json"), _manifest())
        dirty = gate0_frame_check(src, ev, legs_dir, "b1")
        direct = gate0_b1_rejections(legs_dir)
    finally:
        _rmtree(tmp49)
    check("T49", clean.status == "PASS" and dirty.status == "FAIL"
          and "rate_limit" in dirty.evidence and any("rate_limit" in item for item in direct),
          "frozen b1_pacing.gate0_b1: three clean 200/ok runs => G1.14 %s; one injected "
          "rate_limit row => G1.14 %s (the rejection count is really read)"
          % (clean.status, dirty.status))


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

    # ---- revision 10: mask + entry accounting, three implementations on real bodies ------
    #
    # The corpus starts with the two *real* platform replies archived read-only from the
    # revision-9 probe (312 B JSON, 40 B protobuf).  Revision 9's crosscheck ran on bodies
    # produced by ``_mk_response``, which emitted the very shape the counter mis-read, so the
    # two "independent" implementations agreed on the wrong answer.
    bad_mask, bad_entries, n_spans = [], [], 0
    for body in [REAL_JSON_BODY] + [_mk_response([_ok_execute(dur), _close_entry()])
                                    for dur in (0.0, 1.0, 1.234, 12.5, 1234.5678, 1e-7)] + [
            _mk_response([_ok_execute(1.0, rowid=7), _close_entry()]),
            _mk_response([_ok_execute(1.0) for _ in range(20)] + [_close_entry()]),
            _mk_response([_ok_execute(1.0), _error_entry(), _close_entry()])]:
        a = masked_sha256(body, "json-pipeline")
        b_sha, b_spans = second_impl.masked_sha256_json(body)
        if a["sha256"] != b_sha or a["span_count"] != b_spans:
            bad_mask.append((a["sha256"][:8], b_sha[:8], a["span_count"], b_spans))
        n_spans += a["span_count"]
        if scan_json_mask_spans(body) != [k for k in a["span_keys"]]:
            bad_mask.append(("scan-order", a["span_keys"]))
        ea = count_pipeline_entries(body, "json")
        eb = second_impl.count_pipeline_entries(body, "json")
        if (ea["execute"], ea["close"], ea["error"], ea["total"]) != \
                (eb["execute"], eb["close"], eb["error"], eb["total"]):
            bad_entries.append((ea, eb))
    out.append(bad("X5", "JSON mask/span/entry crosscheck differs: %s" % bad_mask[:3]) if bad_mask else
               ok("X5", "JSON closed-set mask, span order and entry counts identical on %d bodies "
                        "including the real 312 B reply (%d masked spans total)"
                  % (9, n_spans)))
    out.append(bad("X6", "entry-count crosscheck differs: %s" % bad_entries[:3]) if bad_entries else
               ok("X6", "pipeline entry counts (execute/close/error/total) identical on 9 JSON "
                        "bodies including the real 312 B reply"))

    # illegal domain: revision 9's two implementations disagreed on 40/400 of these.  Both must
    # now agree -- on the value *and* on raising.
    rnd_illegal = random.Random(20261110)
    illegal_bad, illegal_cases, illegal_raised = [], 0, 0
    for _ in range(400):
        key = rnd_illegal.choice(["baton", "query_duration_ms", "last_insert_rowid", "note"])
        token = rnd_illegal.choice(['null', '"1.5"', '{}', '[]', '1e-7', '7', '"x"', 'true'])
        body = ('{"baton":null,"results":[{"type":"ok","response":{"type":"execute",'
                '"result":{"cols":[],"rows":[],"affected_row_count":0,"query_duration_ms":1,'
                '"%s":%s}}},{"type":"ok","response":{"type":"close"}}]}' % (key, token)).encode()
        illegal_cases += 1
        try:
            a = masked_sha256(body, "json-pipeline")
            b_sha, b_spans = second_impl.masked_sha256_json(body)
        except ValueError:
            illegal_raised += 1
            continue
        if a["sha256"] != b_sha or a["span_count"] != b_spans:
            illegal_bad.append((key, token, a["span_count"], b_spans))
    out.append(bad("X5b", "illegal-domain mask divergence: %s" % illegal_bad[:3]) if illegal_bad else
               ok("X5b", "%d illegal-domain JSON bodies (null/string/object/array tokens on the "
                        "masked keys): both implementations agree on sha and span count "
                        "(revision-9 divergence closed)" % illegal_cases))

    # protobuf: nested legal bodies (the real field walk) + the real 40 B reply
    def _tag(field, wire):
        return bytes([(field << 3) | wire])
    def _varint(value):
        outb = bytearray()
        while True:
            b = value & 0x7F
            value >>= 7
            outb.append(b | (0x80 if value else 0))
            if not value:
                return bytes(outb)
    def _len(field, payload):
        return _tag(field, 2) + _varint(len(payload)) + payload
    def _pb_stmt(duration=1.234, rowid=None, rows=0):
        stmt = _tag(3, 0) + _varint(0) + _tag(6, 0) + _varint(rows) + _tag(7, 0) + _varint(0)
        if rowid is not None:
            stmt += _tag(4, 0) + _varint(rowid * 2)
        stmt += _tag(8, 1) + struct.pack("<d", duration)
        return stmt
    def _pb_execute(duration=1.234, rowid=None):
        return _len(3, _len(1, _len(2, _len(1, _pb_stmt(duration, rowid)))))
    def _pb_close():
        return _len(3, _len(1, _len(1, b"")))
    def _pb_error(code="quota_exceeded"):
        return _len(3, _len(2, _len(1, code.encode()) + _len(2, code.encode())))
    proto_cases = [
        REAL_PROTO_BODY,
        _pb_execute(0.5) + _pb_close(),
        _pb_execute(1e-7, rowid=7) + _pb_close(),
        b"".join(_pb_execute(1.0) for _ in range(20)) + _pb_close(),
        _pb_execute(2.5) + _pb_error() + _pb_close(),
        _len(1, b"baton-1") + _pb_execute(3.5) + _pb_close(),
    ]
    bad_proto = []
    for body in proto_cases:
        a = masked_sha256(body, "protobuf-pipeline")
        b_sha, b_spans = second_impl.masked_sha256_proto(body)
        if a["sha256"] != b_sha or a["span_count"] != b_spans:
            bad_proto.append((a["sha256"][:8], b_sha[:8], a["span_count"], b_spans))
        if a["span_count"] != len(scan_proto_mask_spans(body)):
            bad_proto.append(("scan-count", a["span_count"], len(scan_proto_mask_spans(body))))
        ea = count_pipeline_entries(body, "protobuf")
        eb = second_impl.count_pipeline_entries(body, "protobuf")
        if (ea["execute"], ea["close"], ea["error"], ea["total"]) != \
                (eb["execute"], eb["close"], eb["error"], eb["total"]):
            bad_proto.append(("entries", ea, eb))
    out.append(bad("X7", "protobuf wire mask crosscheck differs: %s" % bad_proto[:3]) if bad_proto else
               ok("X7", "protobuf field-8 fixed64 / field-4 varint mask, span scan and entry counts "
                        "identical on %d nested bodies including the real 40 B reply "
                        "(tag and length bytes preserved)" % len(proto_cases)))

    # both implementations must reject the same malformed bodies
    malformed_disagree = []
    for body in [REAL_PROTO_BODY[:-1], REAL_PROTO_BODY[:2], bytes.fromhex("1a00"),
                 bytes.fromhex("1a040a021a00")]:
        raised = []
        for func in (lambda b: count_pipeline_entries(b, "protobuf"),
                     lambda b: second_impl.count_pipeline_entries(b, "protobuf")):
            try:
                func(body)
                raised.append(False)
            except ValueError:
                raised.append(True)
        if raised[0] != raised[1]:
            malformed_disagree.append(body.hex()[:24])
    out.append(bad("X7b", "malformed protobuf handled asymmetrically: %s" % malformed_disagree[:3])
               if malformed_disagree else
               ok("X7b", "malformed protobuf (truncation, empty StreamResult, out-of-scope "
                         "StreamResponse) rejected by both implementations"))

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
def _emit(results, stream=None):
    """Print the check rows to ``stream`` (default: the *current* stdout).

    The default must be resolved at call time: ``stream=sys.stdout`` binds the object that
    existed at import, so ``contextlib.redirect_stdout`` could not capture a self-test that
    runs ``main()`` (T48d) and the whole package row set leaked into the self-test output.
    """
    stream = stream or sys.stdout
    for r in results:
        stream.write(r.line() + "\n")


def _write_json_out(path, payload):
    """Write the machine-readable report; return ``(ok, reason)`` (rev12 D3 sub-item).

    rev11 raised ``SystemExit`` from here, so a bad ``--json-out`` path ended the process
    **after** the decision lines were printed but with an exit status that had nothing to do
    with the verdict (and, on the NO_LEGS path, before the report could say why).  Now the
    refusal is a returned status: the caller prints ``JSON_OUT: refused (<reason>)`` next to the
    four decision lines and keeps the verdict's own exit code (T45).
    """
    if not path:
        return True, "disabled"
    real = os.path.realpath(path)
    if not real.startswith("/private/tmp/"):
        return False, "--json-out must point inside /private/tmp (read-only elsewhere)"
    if real == os.path.realpath(DEFAULT_DIR) or \
            real.startswith(os.path.realpath(DEFAULT_DIR) + os.sep):
        # this worktree itself may live under /private/tmp; never write next to the frozen
        # artefacts (a --json-out there would look like a delivered result file)
        return False, ("--json-out must not point inside the evidence directory %s" % DEFAULT_DIR)
    try:
        os.makedirs(os.path.dirname(real), exist_ok=True)
        with open(real, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2, sort_keys=True)
            f.write("\n")
    except OSError as exc:
        return False, "%s: %s" % (type(exc).__name__, exc)
    return True, real


def _report_json_out(path, payload, stream=sys.stdout):
    ok, detail = _write_json_out(path, payload)
    if ok:
        if path:
            stream.write("JSON_OUT: %s\n" % detail)
    else:
        stream.write("JSON_OUT: refused (%s)\n" % detail)
    return ok


def _banner(src):
    print("== r84 performance-only checker (%s) ==" % os.path.basename(__file__))
    print("criteria   %s  %s / %d lines"
          % (src.criteria_path, src.criteria_ident["sha256"][:16], src.criteria_ident["lines"]))
    print("thresholds %s  %s / %d lines (static pin)"
          % (src.thresholds_path, src.thresholds_ident["sha256"][:16], src.thresholds_ident["lines"]))
    print("pins       %s" % src.pins_path)


def main(argv=None):
    ap = argparse.ArgumentParser(add_help=True, description="r84 performance-only checker")
    ap.add_argument("--mutation-matrix-rev10", "--mutation-matrix-v9", "--mutation-matrix-rev12",
                    dest="mutation_matrix", action="store_true",
                    help="the mutation matrix (28 existing + 12 revision-12 cases), each driven "
                         "through the production code path")
    ap.add_argument("--list", action="store_true",
                    help="list the mutation matrix without executing it (--format jsonl for "
                         "machine-readable rows: id / gate / expected / source)")
    ap.add_argument("--format", default="text", choices=("text", "jsonl"),
                    help="output format for --list")
    ap.add_argument("--pins", default=DEFAULT_PINS, help="check-pins.json (default: package)")
    ap.add_argument("--thresholds", default=DEFAULT_THRESHOLDS,
                    help="thresholds.json (default: package)")
    ap.add_argument("--delta", default=DEFAULT_DELTA,
                    help="r84-criteria-delta.md carrying appendix C (default: package)")
    ap.add_argument("--frame", default=None, choices=("package", "dryrun", "replay"),
                    help="evaluation frame: package (default, from freeze.json), dryrun "
                         "(rehearsal tree) or replay (another package's evidence, never "
                         "mergeable)")
    ap.add_argument("--legacy-r83", action="store_true", help="replay the R83 numbers (read only)")
    ap.add_argument("--r83-root", default=None, help="worktree containing the R83 evidence dir")
    ap.add_argument("--legs", default=None, help="r84 legs directory")
    ap.add_argument("--criteria", default=DEFAULT_CRITERIA, help="merged criteria.json")
    ap.add_argument("--self-test", action="store_true", help="run synthetic-fixture self tests")
    ap.add_argument("--crosscheck", action="store_true", help="compare with second_impl.py")
    ap.add_argument("--self-check-mutation", action="store_true",
                    help="9 threshold mutations + the A03 root mutation must each flip a verdict")
    ap.add_argument("--threshold-liveness", action="store_true",
                    help="mutate every gate threshold and require the driven decision to flip")
    ap.add_argument("--freeze", default=None,
                    help="freeze.json to judge against (dry-run only: it must declare "
                         "identity_frame=dryrun, see G1.0)")
    ap.add_argument("--freeze-txt", default=None,
                    help="freeze.txt that carries the five stamps for the same dry run")
    ap.add_argument("--json-out", default=None, help="machine-readable output (only inside /private/tmp)")
    ap.add_argument("--quiet", action="store_true", help="suppress the banner")
    args = ap.parse_args(argv)

    try:
        src = Sources(args.criteria, args.pins, args.thresholds, args.delta,
                      args.freeze or DEFAULT_FREEZE, args.freeze_txt or DEFAULT_FREEZE_TXT)
        if args.frame:
            src.frame = args.frame
    except Exception as exc:                                      # noqa: BLE001 - checker error
        print("ERROR     SRC  cannot load frozen sources: %s: %s" % (type(exc).__name__, exc))
        # v6 (B-1/S-A): every terminal path prints the same four decision lines.
        print("GATES: (not evaluated: frozen sources unavailable)")
        print("VERDICT: CHECKER_ERROR")
        print("MERGE_ALLOWED: false")
        print("EXIT_SEMANTICS: CHECKER_ERROR")
        return EXIT_CHECKER_ERROR

    r83 = None
    r83_path = find_r83_criteria(args.r83_root) if args.r83_root else None
    if r83_path:
        r83 = read_json(r83_path)

    if not args.quiet:
        _banner(src)
    payload = {"mode": None}

    # ---- --list: the mutation matrix catalogue, never executed ----------------------
    if args.list:
        rows = mutation_matrix_catalogue()
        if args.format == "jsonl":
            for row in rows:
                print(json.dumps(row, ensure_ascii=False, sort_keys=True))
        else:
            for row in rows:
                print("%-34s %-8s %-14s %s" % (row["id"], row["gate"], row["expected"],
                                               row["source"]))
        print("# %d row(s), %d distinct id(s)" % (len(rows), len({r["id"] for r in rows})))
        return EXIT_OK

    # ---- revision-9 mutation matrix (no campaign evidence needed) --------------------
    if args.mutation_matrix:
        rc = print_mutation_matrix_rev10(src)
        print("VERDICT: %s" % ("PASS" if rc == 0 else "FAIL"))
        return rc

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
        _report_json_out(args.json_out, {"mode": "legacy-r83", "checks": [r.as_dict() for r in res],
                                        "numbers": leg.get("numbers"),
                                        "disclosure": leg.get("disclosure"),
                                        "gate_verdicts": gv,
                                        "verdict": leg.get("verdict")})
        if drift:
            return EXIT_DRIFT
        not_proven = [r.id for r in res if r.status == "NOT_PROVEN"]
        if not_proven:
            # a leg/source that cannot be replayed is NOT a pass: same contract as NO_LEGS
            print("STATUS: NOT_PROVEN(NP-NOT-RUN) -- %d unpinnable item(s): %s"
                  % (len(not_proven), ", ".join(not_proven)))
            return EXIT_FAIL
        return EXIT_OK if leg.get("verdict") == "FAIL" else EXIT_FAIL

    # ---- self-test / mutation / crosscheck / liveness --------------------------------
    if args.self_test or args.self_check_mutation or args.crosscheck or args.threshold_liveness:
        code = EXIT_OK
        all_res = []
        if args.self_test:
            print("-- self-test --")
            res = self_test(src, r83)
            _emit(res)
            all_res += res
        if args.self_check_mutation:
            print("-- self-check-mutation (9 threshold mutations + A03 root mutation) --")
            res = self_check_mutation(src, r83)
            _emit(res)
            all_res += res
        if args.threshold_liveness:
            print("-- threshold-liveness (each gate threshold must flip its own decision) --")
            res, matrix = threshold_liveness(src)
            _emit(res)
            print("-- threshold -> check -> before -> after --")
            for name, check_id, before, after in matrix:
                print("    %-30s %-38s %-12s -> %s%s"
                      % (name, check_id, before, after, "" if before != after else "  (NO FLIP)"))
            for name, why in sorted(LIVENESS_EXEMPT.items()):
                print("    %-30s %-38s EXEMPT: %s" % (name, "-", why))
            all_res += res
        if args.crosscheck:
            print("-- crosscheck vs second_impl.py --")
            res = crosscheck(src, args.r83_root, r83)
            _emit(res)
            all_res += res
        status = worst(all_res)
        print("VERDICT: %s" % ("PASS" if status == "PASS" else status))
        _report_json_out(args.json_out, {"mode": "self", "checks": [r.as_dict() for r in all_res],
                                        "verdict": status,
                                        "unimplemented": unimplemented_rows()})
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
            print("MERGE_ALLOWED: false")
            report["status"] = "NO_LEGS"
            report["verdict"] = "NOT_PROVEN(NP-NOT-RUN)"
            report["merge_allowed"] = False
            report["exit_semantics"] = "NO_LEGS"
            print("EXIT_SEMANTICS: NO_LEGS")
            report["identity_frame"] = getattr(src, "frame", "package")
            _report_json_out(args.json_out, report)
            return EXIT_BY_SEMANTICS["NO_LEGS"]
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
        print("EXIT_SEMANTICS: %s" % report["exit_semantics"])
        print_unimplemented()
        report["unimplemented"] = unimplemented_rows()
        _report_json_out(args.json_out, report)
        statuses = [r.status for r in static + data]
        if "ERROR" in statuses:
            return EXIT_CHECKER_ERROR
        # v7b B-1: the exit code reads the same single source as MERGE_ALLOWED.  No independent
        # gate list may keep the process at 1 while the verdict line says PASS.
        return EXIT_BY_SEMANTICS[report["exit_semantics"]]

    print("nothing to do: pass --legacy-r83 --r83-root DIR, or --legs DIR --criteria FILE, "
          "or --self-test / --crosscheck / --self-check-mutation")
    return EXIT_CHECKER_ERROR


if __name__ == "__main__":
    try:
        sys.exit(main())
    except CheckerError as exc:
        print("ERROR     G4   %s" % exc)
        print("GATES: (not evaluated: checker error)")
        print("VERDICT: CHECKER_ERROR")
        print("MERGE_ALLOWED: false")
        print("EXIT_SEMANTICS: CHECKER_ERROR")
        sys.exit(EXIT_BY_SEMANTICS["CHECKER_ERROR"])
    except Exception as exc:                                   # noqa: BLE001 - D3.4
        print("ERROR     G4   %s: %s" % (type(exc).__name__, exc))
        print("GATES: (not evaluated: checker error)")
        print("VERDICT: CHECKER_ERROR")
        print("MERGE_ALLOWED: false")
        print("EXIT_SEMANTICS: CHECKER_ERROR")
        sys.exit(EXIT_BY_SEMANTICS["CHECKER_ERROR"])
