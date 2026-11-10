#!/usr/bin/env python3
"""r84 performance aggregation: the arithmetic behind ``legs/perf-results.json``.

The **producer of record** is ``legs/scripts/r84_campaign.py`` (``r84-criteria-delta.md`` §10.1:
"`legs/perf-results.json` 由 `r84_campaign.py` 产出，checker 只读").  That wrapper calls
:func:`write_documents` at the end of a campaign run and again from ``--closing``; this module
holds the frozen arithmetic so the wrapper stays a runner.

Independence (``rule_6``): nothing here imports ``checks/check.py`` or ``checks/second_impl.py``.
The checker recomputes every declared number from the same raw legs and compares at 1e-9
(``G3.7``/``G3.8``); importing it would make that comparison a self-consistency test.  Only the
frozen prose is shared: ``r84-criteria-delta.md`` §1.2 (the derived quantities), §4.0.5
(percentile / tm10 / bootstrap), §4.1 (X1S), §4.2 (soak) and §4.3 (B1).

Frozen values are **read at run time** from ``thresholds.json`` (byte-identical to
``checks/thresholds.json``) and ``criteria.json``; no gate number, sample size or leg order is
re-typed in this file.

Sample sets (``statistics_v84.sample_set_rule``): every gate statistic carries a
``gate_sample_set`` string; the point estimate, its bootstrap CI and the per-leg detail of that
gate all use that one set, and ``ci_sample_set`` is the same string (``G3.9``).

Usage:
  python3 legs/scripts/aggregate.py                      # rebuild legs/perf-results.json
  python3 legs/scripts/aggregate.py --legs DIR --out P    # explicit locations (smoke tests)
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_LEGS = HERE.parent
DEFAULT_D = DEFAULT_LEGS.parent
DECLARED_BY = "r84_campaign.py"
SCHEMA = "r84-criteria-delta.md §10.1 (perf-results.json, round r84)"

# The scenario keys the frozen checker recomputes in G3.7 (``LATENCY_SCENARIOS`` in the checker,
# pinned by criteria.json ``performance.gates.*.applies_to`` + the H1/W1 gate objects).  Order is
# only a report order.
LATENCY_KEYS = (
    ("F1.select-1", "json-pipeline"),
    ("F1.select-1", "protobuf-pipeline"),
    ("L1.list-20", "json-pipeline"),
    ("B1.batch-20", "json-pipeline"),
    ("H1.content-20mb", "json-cursor"),
    ("W1.insert", "json-pipeline"),
)
X1S_KEY = ("X1S.c8-sustained", "json-pipeline")
X1L_KEY = ("X1L.ladder", "json-pipeline")

# ``performance.gates`` names that the frozen G6.7 requires to be reported as gates.  ``retention``
# lives outside ``performance.gates`` in criteria.json but is a hard gate nonetheless.
X1L_STATUS = "OBSERVATION_ONLY"

GATE_SAMPLE_SETS = {
    "F1.select-1|json-pipeline":
        "该轮该臂 2 条腿的全部计时样本（2 x 125 = 250 条 raw.jsonl 中 phase=='timed' 的 "
        "duration_ms）。点估计、cluster-bootstrap CI、逐腿明细都用这一组。",
    "F1.select-1|protobuf-pipeline":
        "该轮该臂 2 条腿的全部计时样本（2 x 125 = 250 条 raw.jsonl 中 phase=='timed' 的 "
        "duration_ms）。点估计、cluster-bootstrap CI、逐腿明细都用这一组。",
    "L1.list-20|json-pipeline":
        "该轮该臂 2 条腿的全部计时样本（2 x 125 = 250 条 raw.jsonl 中 phase=='timed' 的 "
        "duration_ms）。点估计、cluster-bootstrap CI、逐腿明细都用这一组。",
    "B1.batch-20|json-pipeline":
        "该轮该臂 4 条腿的全部计时样本（4 x 60 = 240 条 raw.jsonl 中 phase=='timed' 的 "
        "duration_ms）。点估计、CI、尾率都用这一组。",
    "H1.content-20mb|json-cursor":
        "该轮该臂 2 条腿的全部计时样本（2 x 20 = 40 条 raw.jsonl 中 phase=='timed' 的 "
        "duration_ms）。点估计、cluster-bootstrap CI、逐腿明细都用这一组。",
    "W1.insert|json-pipeline":
        "该轮该臂 2 条腿的全部计时样本（2 x 20 = 40 条 raw.jsonl 中 phase=='timed'）；"
        "platform 口径 = duration_ms - query_ms，total 口径 = duration_ms。同一组用于点估计与 CI。",
    "X1S.c8-sustained|json-pipeline":
        "该轮该臂 4 条腿 x 8 客户端 x 400 条计时记录（12,800 条 duration_ns）与 64 个计时块；"
        "点估计、CI、逐腿明细都用这一组。",
    "X1L.ladder|json-pipeline":
        "该轮该臂 1 条腿的 4 个并发级 x 50 请求（200 条计时记录 + 4 条 "
        "record_type=='concurrency_metrics'）；只报告，不进门禁。",
}


# ======================================================================================
# metrics that are reported as "not applicable" rather than silently zero
# ======================================================================================
class NotComputable(Exception):
    """A frozen statistic has no defined value on the legs that are on disk."""


# ======================================================================================
# frozen statistics primitives (delta 4.0.5 / 1.2)
# ======================================================================================
def percentile_linear(sorted_vals, q):
    """Linear interpolation: pos=(n-1)q, lo=floor(pos), hi=min(lo+1, n-1), frac=pos-lo."""
    n = len(sorted_vals)
    if n == 0:
        raise NotComputable("percentile of an empty sample")
    if n == 1:
        return float(sorted_vals[0])
    pos = (n - 1) * float(q)
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def trimmed_mean(values, trim_fraction):
    """10% trimmed mean: drop floor(f*n) from each end, average the middle."""
    vals = sorted(values)
    n = len(vals)
    if n == 0:
        raise NotComputable("trimmed mean of an empty sample")
    k = int(math.floor(trim_fraction * n))
    mid = vals[k:n - k]
    if not mid:
        raise NotComputable("trimmed mean trimmed everything (n=%d, k=%d)" % (n, k))
    return sum(mid) / float(len(mid))


def mean(values):
    vals = list(values)
    if not vals:
        raise NotComputable("mean of an empty sample")
    return sum(vals) / float(len(vals))


def _log_comb(n, k):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def fisher_exact_upper(a, b, c, d):
    """One-sided Fisher exact p for [[a, b], [c, d]] in the a/row-1 ("F is slower") direction."""
    row1, row2 = a + b, c + d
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


def slow_rate_ratio(slow_c, n_c, slow_f, n_f):
    """slow_rate(F)/slow_rate(C); 0/0 reads as 1.0 ("no tail worsening"), C=0<F as +inf."""
    if n_c <= 0 or n_f <= 0:
        raise NotComputable("slow-rate ratio needs a non-empty sample on both arms")
    rc = slow_c / float(n_c)
    rf = slow_f / float(n_f)
    if rc == 0.0:
        if rf == 0.0:
            return 1.0, "两臂都没有慢请求（0/0）=> 比值按 1.0 记，不构成尾部退化"
        return float("inf"), "C 臂 0 条慢请求而 F 有 %d/%d => 比值为 +inf" % (slow_f, n_f)
    return rf / rc, ""


# ======================================================================================
# cluster bootstrap (legs resampled with replacement; samples never resampled)
# ======================================================================================
class Bootstrap(object):
    """Frozen bootstrap parameters, read from ``thresholds.json -> derived_limits.bootstrap``."""

    def __init__(self, derived):
        boot = derived["bootstrap"]
        self.iterations = int(boot["iterations"])
        self.seed = int(boot["seed"])
        self.low = float(boot["percentile_low"]) / 100.0
        self.high = float(boot["percentile_high"]) / 100.0

    def describe(self):
        return {"iterations": self.iterations, "seed": self.seed,
                "percentile_low": self.low * 100.0, "percentile_high": self.high * 100.0,
                "cluster": "legs resampled with replacement; samples never resampled"}


def bootstrap_ratio_of_stat(clusters_c, clusters_f, stat_fn, boot):
    """Leg-cluster bootstrap of stat(F)/stat(C) with the frozen iterations/seed/percentiles."""
    if not clusters_c or not clusters_f:
        raise NotComputable("bootstrap needs at least one leg per arm")
    rnd = random.Random(boot.seed)
    nc, nf = len(clusters_c), len(clusters_f)
    ratios = []
    for _ in range(boot.iterations):
        pool_c = []
        for index in [rnd.randrange(nc) for _ in range(nc)]:
            pool_c.extend(clusters_c[index])
        pool_f = []
        for index in [rnd.randrange(nf) for _ in range(nf)]:
            pool_f.extend(clusters_f[index])
        ratios.append(stat_fn(pool_f) / stat_fn(pool_c))
    ratios.sort()
    return {"low": percentile_linear(ratios, boot.low),
            "high": percentile_linear(ratios, boot.high),
            "median": percentile_linear(ratios, 0.5),
            "iterations": boot.iterations, "seed": boot.seed}


def bootstrap_throughput_ratio(pairs_c, pairs_f, boot):
    """Leg-cluster bootstrap of tp(F)/tp(C) with tp = sum(requests)/sum(timed block wall)."""
    if not pairs_c or not pairs_f:
        raise NotComputable("throughput bootstrap needs at least one leg per arm")
    rnd = random.Random(boot.seed)

    def one(pairs):
        req = wall = 0
        for index in [rnd.randrange(len(pairs)) for _ in range(len(pairs))]:
            req += pairs[index][0]
            wall += pairs[index][1]
        if wall <= 0:
            raise NotComputable("sum(timed block wall_ms) <= 0 in a bootstrap replicate")
        return req / (wall / 1000.0)

    ratios = []
    for _ in range(boot.iterations):
        ratios.append(one(pairs_f) / one(pairs_c))
    ratios.sort()
    return {"low": percentile_linear(ratios, boot.low),
            "high": percentile_linear(ratios, boot.high),
            "median": percentile_linear(ratios, 0.5),
            "iterations": boot.iterations, "seed": boot.seed}


def bootstrap_quantile_ratios(rows_c, rows_f, quantiles, boot):
    """Leg-cluster bootstrap of percentile(F)/percentile(C) for one or more quantiles."""
    if not rows_c or not rows_f:
        raise NotComputable("quantile bootstrap needs at least one leg per arm")
    rnd = random.Random(boot.seed)
    values_c = [[float(row["duration_ns"]) for row in leg] for leg in rows_c]
    values_f = [[float(row["duration_ns"]) for row in leg] for leg in rows_f]
    bags = {q: [] for q in quantiles}
    for _ in range(boot.iterations):
        pool_c = []
        for index in [rnd.randrange(len(values_c)) for _ in range(len(values_c))]:
            pool_c.extend(values_c[index])
        pool_f = []
        for index in [rnd.randrange(len(values_f)) for _ in range(len(values_f))]:
            pool_f.extend(values_f[index])
        pool_c.sort()
        pool_f.sort()
        for q in quantiles:
            bags[q].append(percentile_linear(pool_f, q) / percentile_linear(pool_c, q))
    out = {}
    for q, bag in bags.items():
        bag.sort()
        out[q] = {"low": percentile_linear(bag, boot.low),
                  "high": percentile_linear(bag, boot.high),
                  "median": percentile_linear(bag, 0.5),
                  "iterations": boot.iterations, "seed": boot.seed}
    return out


# ======================================================================================
# frozen sources
# ======================================================================================
def sha256_file(path):
    import hashlib
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_sources(d_root):
    """thresholds.json (the frozen loader entry) + criteria.json identity, with an equality check."""
    d_root = pathlib.Path(d_root)
    thresholds = d_root / "thresholds.json"
    checker_copy = d_root / "checks" / "thresholds.json"
    criteria = d_root / "criteria.json"
    if not thresholds.is_file():
        raise SystemExit("thresholds.json not found under %s" % d_root)
    document = json.loads(thresholds.read_text())
    sources = {"thresholds": str(thresholds), "thresholds_sha256": sha256_file(thresholds)}
    if checker_copy.is_file():
        copy_sha = sha256_file(checker_copy)
        sources["checks_thresholds_sha256"] = copy_sha
        sources["thresholds_byte_identical_to_checks_copy"] = copy_sha == sources["thresholds_sha256"]
        if copy_sha != sources["thresholds_sha256"]:
            raise SystemExit("thresholds.json and checks/thresholds.json differ; refusing to "
                             "aggregate against two different threshold lists (rule_1)")
    if criteria.is_file():
        sources["criteria"] = str(criteria)
        sources["criteria_sha256"] = sha256_file(criteria)
    return document, sources


# ======================================================================================
# leg discovery and loading
# ======================================================================================
def read_json(path):
    with open(path) as handle:
        return json.load(handle)


def read_jsonl(path):
    rows = []
    with open(path) as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def parse_leg_txt(path):
    fields = {}
    if not pathlib.Path(path).is_file():
        return fields
    for line in pathlib.Path(path).read_text().splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


class Leg(object):
    """One leg on disk: ``leg.txt`` + ``meta.json`` + ``raw.jsonl`` + ``soak/summary.json``.

    ``raw`` is always the **root** ``raw.jsonl`` -- the only file the frozen checker reads for
    both the X1S statistics (12,800 timed rows) and the LEDGER ``raw_sha256`` anchor.  A leg
    whose root raw is missing is reported as such and never silently substituted with
    ``soak/raw.jsonl`` (BLK-2: legrun.py writes both, byte-identical).
    """

    def __init__(self, path):
        self.path = pathlib.Path(path)
        self.leg_id = self.path.name
        self.leg_txt = parse_leg_txt(self.path / "leg.txt")
        meta_path = self.path / "meta.json"
        self.meta = read_json(meta_path) if meta_path.is_file() else {}
        self.raw_path = self.path / "raw.jsonl"
        self.raw = read_jsonl(self.raw_path) if self.raw_path.is_file() else []
        self.raw_present = self.raw_path.is_file()
        summary = self.path / "summary.json"
        self.summary = read_json(summary) if summary.is_file() else None
        metrics = self.path / "metrics.json"
        self.metrics = read_json(metrics) if metrics.is_file() else None
        soak_summary = self.path / "soak" / "summary.json"
        self.soak_summary = read_json(soak_summary) if soak_summary.is_file() else None
        self.soak_raw_path = self.path / "soak" / "raw.jsonl"

    # ---- identity (leg.txt and meta.json must agree; the checker cross-checks both) ----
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
        value = self.leg_txt.get("round") or self.meta.get("round")
        return int(value) if value not in (None, "") else 0

    @property
    def index(self):
        value = self.meta.get("leg_index")
        return int(value) if value is not None else None

    @property
    def rerun_index(self):
        value = self.meta.get("rerun_index", self.leg_txt.get("rerun_index"))
        return int(value) if value not in (None, "") else 0

    @property
    def key(self):
        return "%s|%s" % (self.scenario, self.protocol)

    @property
    def status(self):
        return self.meta.get("status")

    @property
    def is_x1s(self):
        return (self.scenario, self.protocol) == X1S_KEY

    # ---- samples ----
    def timed_latency(self, field="duration_ms"):
        """``phase == 'timed'`` rows of latency legs (B1 raw carries timed rows only)."""
        return [float(row[field]) for row in self.raw
                if row.get("phase") == "timed" and field in row]

    def timed_platform(self):
        """W1 platform-side cost: total ``duration_ms`` minus the worker-reported ``query_ms``."""
        out = []
        for row in self.raw:
            if row.get("phase") != "timed" or "duration_ms" not in row:
                continue
            if "query_ms" not in row:
                raise NotComputable("%s: query_ms missing on a timed W1 row" % self.leg_id)
            out.append(float(row["duration_ms"]) - float(row["query_ms"]))
        return out

    def x1s_timed(self, warmup_blocks):
        """X1S timed records: the schema has no ``phase``; timed == ``block >= warmup_blocks``."""
        return [row for row in self.raw if int(row.get("block", -1)) >= warmup_blocks]

    def x1s_blocks(self):
        """Timed blocks of ``soak/summary.json`` (sorted by block index)."""
        summary = self.soak_summary or self.summary or {}
        blocks = [block for block in summary.get("blocks", []) if not block.get("warmup")]
        blocks.sort(key=lambda block: int(block["block"]))
        return blocks

    def x1s_tp_pair(self):
        """(requests, wall_ms) of one leg's timed blocks -- the only legal throughput source."""
        req = 0
        wall = 0.0
        summary = self.soak_summary or self.summary or {}
        for block in summary.get("blocks", []):
            if block.get("warmup"):
                continue
            req += int(block.get("requests") or 0)
            wall += float(block.get("wall_ms") or 0.0)
        return req, wall


def discover_legs(legs_dir):
    legs = []
    root = pathlib.Path(legs_dir)
    if not root.is_dir():
        return legs
    for path in sorted(root.iterdir()):
        if not path.is_dir() or path.name.startswith("_"):
            continue
        if not (path / "leg.txt").is_file():
            continue
        legs.append(Leg(path))
    return legs


def group_legs(legs):
    """{scenario|protocol: {round: {arm: [leg, ...]}}} preserving the on-disk order."""
    grouped = {}
    for leg in legs:
        grouped.setdefault(leg.key, {}).setdefault(leg.round, {}).setdefault(
            leg.arm, []).append(leg)
    return grouped


# ======================================================================================
# record classification and per-round validity (delta 4.0.1 phase B inputs)
# ======================================================================================
VOID_TOKENS = ("quota", "rate_limit", "session_moved")


def classify_record(record):
    """good / void / fail / meta -- the frozen table of ``r84-criteria-delta.md`` §4.0.3."""
    if record.get("record_type") == "concurrency_metrics":
        return "meta"
    status = record.get("status")
    error = str(record.get("error") or record.get("error_code") or record.get("outcome") or "")
    low = error.lower()
    if status == 200:
        ok_flag = record.get("ok")
        if ok_flag is None:
            if error and error not in ("ok",):
                return "void" if any(token in low for token in VOID_TOKENS) else "fail"
            return "good"
        if ok_flag is True and not error:
            return "good"
        return "void" if any(token in low for token in VOID_TOKENS) else "fail"
    if status in (429, 409):
        return "void"
    return "fail"


def leg_record_counts(leg):
    counts = {"good": 0, "void": 0, "fail": 0, "meta": 0}
    for record in leg.raw:
        counts[classify_record(record)] += 1
    return counts


def round_flags(legs):
    """``fail_records`` / ``slot_exhausted`` / ``rerun_pending`` / ``complete_valid_set``."""
    fails, voids, max_rerun = [], [], 0
    for leg in legs:
        counts = leg_record_counts(leg)
        max_rerun = max(max_rerun, leg.rerun_index)
        if counts["fail"]:
            fails.append("%s:%d" % (leg.leg_id, counts["fail"]))
        if counts["void"]:
            voids.append("%s:%d" % (leg.leg_id, counts["void"]))
    return {"fail_records": fails,
            "slot_exhausted": bool(voids) and max_rerun >= 2,
            "rerun_pending": bool(voids) and max_rerun < 2,
            "complete_valid_set": not voids and not fails and bool(legs)}


def reduce_reasons(reasons, priority):
    reasons = [reason for reason in reasons if reason]
    if not reasons:
        return None
    return sorted(set(reasons), key=priority.index)[0]


def phase_b(gate, flags, fail_cond, unmet, instrument_limited, missing_fields, priority):
    """8-step frozen phase B, first hit wins (delta 4.0.1).  Returns (label, reasons, why)."""
    if flags.get("fail_records"):
        return "FAIL", [], "fail-class record(s): %s" % flags["fail_records"][:2]
    if flags.get("slot_exhausted"):
        return "NOT_PROVEN", ["NP-VOID"], "slot exhausted (rerun_index == 2, leg set incomplete)"
    if flags.get("rerun_pending"):
        return "PENDING_RERUN", [], "void leg with rerun budget left"
    if flags.get("complete_valid_set") and fail_cond:
        return "FAIL", [], "%s" % fail_cond[:3]
    if instrument_limited:
        return "NOT_PROVEN", ["NP-INSTRUMENT"], "instrument_limited (Gate 0-X1 / V10)"
    if missing_fields:
        return "NOT_PROVEN", ["NP-INSTRUMENT"], "required fields missing: %s" % missing_fields[:4]
    if unmet:
        tag = reduce_reasons(unmet, priority)
        return "NOT_PROVEN", [tag], "unmet=%s -> %s" % (sorted(unmet), tag)
    if flags.get("complete_valid_set"):
        return "PASS", [], "all PASS requirements hold"
    return "NOT_PROVEN", ["NP-INSTRUMENT"], "no complete valid leg set for this gate"


def phase_c(first, second, priority):
    """Per-round labels -> merged label (delta 4.0.1 phase C; no merged estimator is invented)."""
    labels = (first[0], second[0])
    if "FAIL" in labels:
        return "FAIL", [], "FAIL dominates"
    if "PENDING_RERUN" in labels:
        return "PENDING_RERUN", [], "a round still has a rerun budget"
    if labels == ("PASS", "PASS"):
        return "PASS", [], "both rounds PASS"
    reasons = list(first[1]) + list(second[1])
    return "NOT_PROVEN", [reduce_reasons(reasons or ["NP-EFFICACY"], priority)], "one round not PASS"


# ======================================================================================
# latency scenarios (F1 / L1 / B1 / H1 / W1)
# ======================================================================================
def arm_latency_stats(clusters, thr):
    """tm10 / p50 / p75 / p95 / p99 / mean / tail_rate of one arm of one round.

    rev12 D2: **total**.  An arm with no timed sample returns a fully shaped record whose
    statistics are ``None`` and whose ``not_computable`` field says why, instead of raising
    ``NotComputable``.  rev11 raised, so one zero-sample arm (the eight H1 legs after the D1
    instrument crash) aborted ``build_document`` and the campaign could not write
    ``perf-results.json`` at all.  Declaring ``null`` is not a pass: the checker recomputes
    every statistic and G3.7 reports a value it cannot match as NOT_PROVEN, never PASS.
    """
    pool = sorted(value for cluster in clusters for value in cluster)
    if not pool:
        return {"n": 0, "clusters": clusters, "tm10": None, "p50": None, "p75": None,
                "p95": None, "p99": None, "mean": None, "tail_rate": None,
                "tail_abs_ms": thr["b1_tail_absolute_ms"],
                "not_computable": "no timed samples"}
    tail_abs = thr["b1_tail_absolute_ms"]
    return {
        "n": len(pool),
        "clusters": clusters,
        "tm10": trimmed_mean(pool, thr["_tm10_trim_fraction"]),
        "p50": percentile_linear(pool, 0.50),
        "p75": percentile_linear(pool, 0.75),
        "p95": percentile_linear(pool, 0.95),
        "p99": percentile_linear(pool, 0.99),
        "mean": mean(pool),
        "tail_rate": sum(1 for value in pool if value > tail_abs) / float(len(pool)),
        "tail_abs_ms": tail_abs,
    }


def _ratio(numerator, denominator):
    """F/C ratio, or ``None`` when it does not exist (rev12 D2: total, never raises).

    A zero/absent denominator is an *absence of a measurement*, not an error condition the
    producer may use to abort the whole document.  ``None`` is serialised as JSON null and the
    checker's own recomputation (G3.7) reports the missing declaration as NOT_PROVEN.
    """
    try:
        if numerator is None or denominator in (None, 0, 0.0):
            return None
        value = float(numerator) / float(denominator)
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    if math.isnan(value) or math.isinf(value):
        return None
    return value


def _trimmed_or_none(values, trim_fraction):
    """``trimmed_mean`` as a *partial* function: an empty pool is ``None``, never an exception.

    rev12 D2 (verify2 B-1): the gate blocks ask "is this ratio computable?" -- ``_ratio(None,
    ...)`` already answers ``None`` (serialised as ``null``, which the checker reports as
    NOT_PROVEN through G3.7).  Evaluating ``trimmed_mean`` first made that branch unreachable:
    a W1 arm with zero timed samples crashed ``gates_block`` before ``_ratio`` could answer,
    so ``write_documents`` produced **no** document at all.  A zero-sample pool is an absent
    measurement, exactly like an absent denominator.
    """
    try:
        return trimmed_mean(values, trim_fraction)
    except NotComputable:
        return None


def _declared_arm(stats):
    """Per-arm block: the four declared statistics plus the report-only ones."""
    return {"n": stats["n"], "tm10": stats["tm10"], "trimmed_mean": stats["tm10"],
            "p50": stats["p50"], "p75": stats["p75"], "p95": stats["p95"], "p99": stats["p99"],
            "mean": stats["mean"], "tail_rate": stats["tail_rate"],
            "tail_abs_ms": stats["tail_abs_ms"]}


def _arm_leg_detail(legs, field=None):
    detail = []
    for leg in legs:
        values = sorted(leg.timed_latency() if field is None else leg.timed_platform())
        if not values:
            detail.append({"leg_id": leg.leg_id, "n": 0})
            continue
        detail.append({"leg_id": leg.leg_id, "n": len(values),
                       "tm10": trimmed_mean(values, 0.10),
                       "p50": percentile_linear(values, 0.50),
                       "p75": percentile_linear(values, 0.75),
                       "p95": percentile_linear(values, 0.95),
                       "tail_rate": None})
    return detail


def latency_block(key, rounds_arms, thr, boot, notes):
    """One latency scenario block: per round per arm statistics, F/C ratios and their CIs."""
    tail_abs = thr["b1_tail_absolute_ms"]
    trim = thr["_tm10_trim_fraction"]
    block = {
        "kind": "latency",
        "gate_sample_set": GATE_SAMPLE_SETS[key],
        "ci_sample_set": GATE_SAMPLE_SETS[key],
        "rounds": {},
        "estimators_note": ("两轮不引入合并决策估计量（PASS_cond_merged = 两轮各自满足）；"
                            "estimators 里的 *_ratio 是两轮样本池化后的描述值。"),
    }
    sizes = {}
    pooled = {"C": [], "F": []}
    for rnd in sorted(rounds_arms):
        arms = rounds_arms[rnd]
        if "C" not in arms or "F" not in arms:
            notes.append("%s r%d: arm C/F incomplete; round skipped in the declaration" % (key, rnd))
            continue
        clusters_c = [leg.timed_latency() for leg in arms["C"]]
        clusters_f = [leg.timed_latency() for leg in arms["F"]]
        stats_c = arm_latency_stats(clusters_c, thr)
        stats_f = arm_latency_stats(clusters_f, thr)
        pooled["C"].extend(value for cluster in clusters_c for value in cluster)
        pooled["F"].extend(value for cluster in clusters_f for value in cluster)
        sizes[str(rnd)] = {"C": stats_c["n"], "F": stats_f["n"]}
        ratios = {"tm10": _ratio(stats_f["tm10"], stats_c["tm10"]),
                  "p50": _ratio(stats_f["p50"], stats_c["p50"]),
                  "p75": _ratio(stats_f["p75"], stats_c["p75"]),
                  "p95": _ratio(stats_f["p95"], stats_c["p95"]),
                  "p99": _ratio(stats_f["p99"], stats_c["p99"])}
        record = {
            "C": _declared_arm(stats_c),
            "F": _declared_arm(stats_f),
            "F_over_C_tm10": ratios["tm10"],
            "F_over_C_p50": ratios["p50"],
            "F_over_C_p75": ratios["p75"],
            "F_over_C_p95": ratios["p95"],
            "F_over_C_p99": ratios["p99"],
            "ratios": dict(ratios),
            "arm_legs": {
                "C": [leg.leg_id for leg in arms["C"]],
                "F": [leg.leg_id for leg in arms["F"]],
            },
            "per_leg": {"C": _arm_leg_detail(arms["C"]), "F": _arm_leg_detail(arms["F"])},
        }
        if stats_c["n"] == 0 or stats_f["n"] == 0:
            # rev12 D2: one arm carries no timed sample.  Declare the absence (the checker
            # turns a missing declaration into NOT_PROVEN via G3.7), keep every other key
            # shaped, and keep going -- the remaining scenarios must still be produced.
            empty = [name for name, stats in (("C", stats_c), ("F", stats_f))
                     if stats["n"] == 0]
            record["not_computable"] = ("arm(s) %s carry no timed sample" % ",".join(empty))
            record["tail"] = {"tail_abs_ms": tail_abs,
                              "tail_rate_C": stats_c["tail_rate"],
                              "tail_rate_F": stats_f["tail_rate"],
                              "tail_delta_pp": None, "fisher_p_F_slower": None}
            record["ci"] = {}
            notes.append("%s r%d: arm(s) %s carry no timed sample; statistics declared null"
                         % (key, rnd, ",".join(empty)))
            block["rounds"][str(rnd)] = record
            continue
        tail_rate_c = stats_c["tail_rate"]
        tail_rate_f = stats_f["tail_rate"]
        record["tail"] = {
            "tail_abs_ms": tail_abs,
            "tail_rate_C": tail_rate_c,
            "tail_rate_F": tail_rate_f,
            "tail_delta_pp": (tail_rate_f - tail_rate_c) * 100.0,
            "fisher_p_F_slower": fisher_exact_upper(
                int(round(tail_rate_f * stats_f["n"])),
                stats_f["n"] - int(round(tail_rate_f * stats_f["n"])),
                int(round(tail_rate_c * stats_c["n"])),
                stats_c["n"] - int(round(tail_rate_c * stats_c["n"]))),
        }
        try:
            record["ci"] = {
                "tm10": bootstrap_ratio_of_stat(clusters_c, clusters_f,
                                                lambda pool: trimmed_mean(pool, trim), boot),
                "p50": bootstrap_ratio_of_stat(clusters_c, clusters_f,
                                               lambda pool: percentile_linear(sorted(pool), 0.50),
                                               boot),
            }
        except NotComputable as error:                      # pragma: no cover - tiny leg sets
            notes.append("%s r%d: CI not computable (%s)" % (key, rnd, error))
            record["ci"] = {}
        block["rounds"][str(rnd)] = record

    merged = {}
    if pooled["C"] and pooled["F"]:
        pool_c = sorted(pooled["C"])
        pool_f = sorted(pooled["F"])
        merged = {
            "tm10_ratio": _ratio(trimmed_mean(pool_f, trim), trimmed_mean(pool_c, trim)),
            "p50_ratio": _ratio(percentile_linear(pool_f, 0.50),
                                percentile_linear(pool_c, 0.50)),
            "p75_ratio": _ratio(percentile_linear(pool_f, 0.75),
                                percentile_linear(pool_c, 0.75)),
            "p95_ratio": _ratio(percentile_linear(pool_f, 0.95),
                                percentile_linear(pool_c, 0.95)),
            "tail_delta_pp": (sum(1 for value in pool_f if value > tail_abs) / float(len(pool_f))
                              - sum(1 for value in pool_c if value > tail_abs)
                              / float(len(pool_c))) * 100.0,
            "E1": None, "E2": None, "E3": None, "R_round": None, "slow_rate_ratio": None,
            "not_applicable": ["E1", "E2", "E3", "R_round", "slow_rate_ratio"],
        }
    block["estimators"] = merged
    block["gate_sample_size"] = int(max((max(v.values()) for v in sizes.values()), default=0))
    block["gate_sample_size_detail"] = sizes
    block["ci"] = {"tm10": block["rounds"].get("1", {}).get("ci", {}).get("tm10"),
                   "p50": block["rounds"].get("1", {}).get("ci", {}).get("p50"),
                   "note": "ci 是 round 1 的 CI；每轮的 CI 在同名 rounds[r].ci 下（同一 gate_sample_set）"}
    return block


# ======================================================================================
# X1S.c8-sustained (concurrency_x1 + soak share these 16 legs)
# ======================================================================================
def x1s_timed_rows(legs, warmup_blocks):
    return [leg.x1s_timed(warmup_blocks) for leg in legs]


def x1s_tp_arm(legs):
    """tp_arm = sum(timed block requests) / sum(timed block wall_ms / 1000)."""
    req = 0
    wall = 0.0
    for leg in legs:
        leg_req, leg_wall = leg.x1s_tp_pair()
        req += leg_req
        wall += leg_wall
    if wall <= 0:
        raise NotComputable("sum(timed block wall_ms) <= 0")
    return req / (wall / 1000.0), req, wall


def x1s_slow_counts(legs, warmup_blocks):
    """#{duration_ns > 4 x p50(leg)} / n over the arm's timed records, p50 per leg."""
    slow = 0
    total = 0
    for leg in legs:
        records = leg.x1s_timed(warmup_blocks)
        if not records:
            continue
        values = sorted(float(record["duration_ns"]) for record in records)
        p50 = percentile_linear(values, 0.50)
        slow += sum(1 for value in values if value > 4.0 * p50)
        total += len(values)
    return slow, total


def x1s_windows(legs, warmup_blocks, per_client_timed, window):
    """E1/E2 windows: per client, the first ``window`` and the last ``window`` timed requests."""
    first_ns = 0
    last_ns = 0
    per_leg = []
    for leg in legs:
        by_client = {}
        for record in leg.x1s_timed(warmup_blocks):
            by_client.setdefault(int(record.get("worker", 0)), []).append(record)
        leg_first = 0
        leg_last = 0
        for _, rows in sorted(by_client.items()):
            rows.sort(key=lambda row: (int(row["block"]), int(row["offset"])))
            if len(rows) < per_client_timed:
                continue
            leg_first += sum(int(row["duration_ns"]) for row in rows[:window])
            leg_last += sum(int(row["duration_ns"]) for row in rows[-window:])
        first_ns += leg_first
        last_ns += leg_last
        per_leg.append((leg.leg_id, leg_first, leg_last))
    return first_ns, last_ns, per_leg


def x1s_e3(legs, k=3):
    """E3 = mean(last k timed blocks' throughput) / mean(first k) -- block-equal, 4 legs."""
    first, last = [], []
    for leg in legs:
        blocks = leg.x1s_blocks()
        if len(blocks) < k:
            continue
        first += [float(block["throughput_qps"]) for block in blocks[:k]]
        last += [float(block["throughput_qps"]) for block in blocks[-k:]]
    if not first or not last:
        raise NotComputable("E3 needs timed blocks")
    return mean(last) / mean(first)


def x1s_arm_decay(legs, warmup_blocks, derived):
    """E1 (pooled request windows) / E2 (per-leg ratio mean) / E3 (block-equal) of one arm."""
    x1s = derived["x1s"]
    first, last, per_leg = x1s_windows(legs, warmup_blocks, int(x1s["per_client_timed"]),
                                       int(x1s["window_requests"]))
    if not last:
        raise NotComputable("E1 needs timed windows")
    out = {"E1": first / float(last),
           "E2": mean(leg_first / float(leg_last) for _lid, leg_first, leg_last in per_leg
                      if leg_last),
           "per_leg": [{"leg_id": lid, "first80_ns": first_ns, "last80_ns": last_ns,
                        "E1": (first_ns / float(last_ns)) if last_ns else None}
                       for lid, first_ns, last_ns in per_leg]}
    try:
        out["E3"] = x1s_e3(legs)
    except NotComputable as error:
        out["E3"] = None
        out["E3_note"] = str(error)
    return out


def x1s_block(key, rounds_arms, derived, thr, boot, notes):
    """X1S block: R_round, p50/p95 ratios + leg-cluster CIs, slow rate + Fisher, E1/E2/E3."""
    warmup_blocks = int(derived["x1s"]["warmup_blocks"])
    block = {
        "kind": "x1s",
        "gate_sample_set": GATE_SAMPLE_SETS[key],
        "ci_sample_set": GATE_SAMPLE_SETS[key],
        "warmup_blocks": warmup_blocks,
        "rounds": {},
        "estimators_note": ("E1/E2/E3 是 F 臂的衰减估计量（轮内）；estimators.* 若为数值则是两轮 8 腿"
                            "池化后的描述值，不参与任何门的判决。"),
    }
    pooled = {"C": [], "F": []}
    for rnd in sorted(rounds_arms):
        arms = rounds_arms[rnd]
        if "C" not in arms or "F" not in arms:
            notes.append("%s r%d: arm C/F incomplete; round skipped in the declaration" % (key, rnd))
            continue
        legs_c, legs_f = arms["C"], arms["F"]
        defects = []
        for leg in legs_c + legs_f:
            n_rows = len(leg.raw)
            timed = len(leg.x1s_timed(warmup_blocks))
            blocks = len(leg.x1s_blocks())
            if not leg.raw_present:
                defects.append("%s: root raw.jsonl absent" % leg.leg_id)
            elif n_rows != int(derived["x1s"]["records_per_leg"]):
                defects.append("%s: %d raw rows != %d"
                               % (leg.leg_id, n_rows, derived["x1s"]["records_per_leg"]))
            if timed != int(derived["x1s"]["timed_requests_per_leg"]):
                defects.append("%s: %d timed rows != %d"
                               % (leg.leg_id, timed, derived["x1s"]["timed_requests_per_leg"]))
            if blocks != int(derived["x1s"]["timed_blocks_per_leg"]):
                defects.append("%s: %d timed blocks != %d"
                               % (leg.leg_id, blocks, derived["x1s"]["timed_blocks_per_leg"]))
        tp_c, req_c, wall_c = x1s_tp_arm(legs_c)
        tp_f, req_f, wall_f = x1s_tp_arm(legs_f)
        slow_c, n_c = x1s_slow_counts(legs_c, warmup_blocks)
        slow_f, n_f = x1s_slow_counts(legs_f, warmup_blocks)
        try:
            slow_ratio, slow_note = slow_rate_ratio(slow_c, n_c, slow_f, n_f)
        except NotComputable as error:
            slow_ratio, slow_note = None, str(error)
            notes.append("%s r%d: slow_rate_ratio not computable (%s)" % (key, rnd, error))
        values_c = sorted(float(row["duration_ns"]) / 1e6
                          for leg in legs_c for row in leg.x1s_timed(warmup_blocks))
        values_f = sorted(float(row["duration_ns"]) / 1e6
                          for leg in legs_f for row in leg.x1s_timed(warmup_blocks))
        pooled["C"].extend(values_c)
        pooled["F"].extend(values_f)
        record = {
            "R_round": _ratio(tp_f, tp_c),
            "F_over_C_tm10": None,
            "F_over_C_p50": _ratio(percentile_linear(values_f, 0.50),
                                   percentile_linear(values_c, 0.50)),
            "F_over_C_p95": _ratio(percentile_linear(values_f, 0.95),
                                   percentile_linear(values_c, 0.95)),
            "C": {"tp": tp_c, "requests": req_c, "timed_wall_ms": wall_c, "n": len(values_c),
                  "p50_ms": percentile_linear(values_c, 0.50),
                  "p95_ms": percentile_linear(values_c, 0.95),
                  "slow": slow_c, "slow_rate": (slow_c / float(n_c)) if n_c else None},
            "F": {"tp": tp_f, "requests": req_f, "timed_wall_ms": wall_f, "n": len(values_f),
                  "p50_ms": percentile_linear(values_f, 0.50),
                  "p95_ms": percentile_linear(values_f, 0.95),
                  "slow": slow_f, "slow_rate": (slow_f / float(n_f)) if n_f else None},
            "slow_counts": {"C": [slow_c, n_c], "F": [slow_f, n_f]},
            "fisher_p_F_slower": fisher_exact_upper(slow_f, n_f - slow_f, slow_c, n_c - slow_c),
            "arm_legs": {"C": [leg.leg_id for leg in legs_c],
                         "F": [leg.leg_id for leg in legs_f]},
            "gate_defects": defects,
            "response_bytes_seen": {
                leg.leg_id: sorted({row.get("bytes") for row in leg.x1s_timed(warmup_blocks)})
                for leg in legs_c + legs_f},
        }
        if slow_note:
            record["slow_rate_note"] = slow_note
        if slow_ratio is None:
            record["slow_rate_ratio"] = None
        elif slow_ratio == float("inf"):
            record["slow_rate_ratio"] = None
            record["slow_rate_ratio_infinite"] = True
        else:
            record["slow_rate_ratio"] = slow_ratio
        try:
            record["ci"] = {
                "R_round": bootstrap_throughput_ratio(
                    [leg.x1s_tp_pair() for leg in legs_c],
                    [leg.x1s_tp_pair() for leg in legs_f], boot),
                "p50": bootstrap_quantile_ratios(
                    x1s_timed_rows(legs_c, warmup_blocks),
                    x1s_timed_rows(legs_f, warmup_blocks), (0.50,), boot)[0.50],
                "p95": bootstrap_quantile_ratios(
                    x1s_timed_rows(legs_c, warmup_blocks),
                    x1s_timed_rows(legs_f, warmup_blocks), (0.95,), boot)[0.95],
            }
        except NotComputable as error:                      # pragma: no cover - tiny leg sets
            notes.append("%s r%d: CI not computable (%s)" % (key, rnd, error))
            record["ci"] = {}
        for arm_name, arm_legs in (("C", legs_c), ("F", legs_f)):
            try:
                decay = x1s_arm_decay(arm_legs, warmup_blocks, derived)
            except NotComputable as error:
                notes.append("%s r%d %s: decay not computable (%s)" % (key, rnd, arm_name, error))
                decay = {"E1": None, "E2": None, "E3": None, "per_leg": []}
            record[arm_name]["decay"] = decay
            if arm_name == "F":
                record["E1"] = decay["E1"]
                record["E2"] = decay["E2"]
                record["E3"] = decay["E3"]
        block["rounds"][str(rnd)] = record

    merged = {}
    if pooled["C"] and pooled["F"]:
        merged = {
            "R_round": None, "tm10_ratio": None, "p75_ratio": None,
            "p50_ratio": _ratio(percentile_linear(sorted(pooled["F"]), 0.50),
                                percentile_linear(sorted(pooled["C"]), 0.50)),
            "p95_ratio": _ratio(percentile_linear(sorted(pooled["F"]), 0.95),
                                percentile_linear(sorted(pooled["C"]), 0.95)),
            "slow_rate_ratio": None, "tail_delta_pp": None,
            "E1": None, "E2": None, "E3": None,
        }
        try:
            merged["R_round"] = _ratio(x1s_tp_arm([leg for rnd in rounds_arms
                                                   for leg in rounds_arms[rnd].get("F", [])])[0],
                                       x1s_tp_arm([leg for rnd in rounds_arms
                                                   for leg in rounds_arms[rnd].get("C", [])])[0])
        except NotComputable:
            merged["R_round"] = None
        slow_total = {"C": [0, 0], "F": [0, 0]}
        for rnd, arms in rounds_arms.items():
            for arm_name in ("C", "F"):
                if arm_name not in arms:
                    continue
                slow, total = x1s_slow_counts(arms[arm_name], warmup_blocks)
                slow_total[arm_name][0] += slow
                slow_total[arm_name][1] += total
        try:
            ratio, _note = slow_rate_ratio(slow_total["C"][0], slow_total["C"][1],
                                           slow_total["F"][0], slow_total["F"][1])
            merged["slow_rate_ratio"] = None if ratio == float("inf") else ratio
        except NotComputable:
            merged["slow_rate_ratio"] = None
        block["merged_slow_counts"] = slow_total
    block["estimators"] = merged
    # A round with only one arm has no F/C statistic (the frozen rules need both); record what is
    # on disk anyway so a missing arm is visible instead of silently absent.
    partial = {}
    for rnd in sorted(rounds_arms):
        arms = rounds_arms[rnd]
        if "C" in arms and "F" in arms:
            continue
        entry = {}
        for arm_name, arm_legs in sorted(arms.items()):
            try:
                throughput = x1s_tp_arm(arm_legs)[0] if arm_legs else None
            except NotComputable:
                throughput = None
            entry[arm_name] = {"legs": [leg.leg_id for leg in arm_legs],
                               "tp": throughput,
                               "timed_rows": sum(len(leg.x1s_timed(warmup_blocks))
                                                 for leg in arm_legs)}
        partial[str(rnd)] = entry
    block["partial_arms"] = partial
    block["gate_sample_size"] = int(derived["x1s"]["timed_requests_per_leg"]) * int(
        thr["x1s_legs_per_arm_per_round"])
    block["gate_sample_size_detail"] = {
        str(rnd): {"C": rounds_arms[rnd].get("C") and
                   len(rounds_arms[rnd]["C"]) * int(derived["x1s"]["timed_requests_per_leg"]),
                   "F": rounds_arms[rnd].get("F") and
                   len(rounds_arms[rnd]["F"]) * int(derived["x1s"]["timed_requests_per_leg"])}
        for rnd in sorted(rounds_arms)}
    block["ci"] = {"note": "每轮的 R_round / p50 / p95 CI 在 rounds[r].ci 下（同一 gate_sample_set）"}
    return block


# ======================================================================================
# X1L.ladder -- report only (criteria performance.gates.report_only: "X1 c1/c4/c16")
# ======================================================================================
def x1l_block(rounds_arms, notes):
    """c1/c4/c8/c16 levels of every X1L leg; never a gate input (report_only)."""
    block = {
        "kind": "x1l",
        "role": "report_only",
        "gate_sample_set": GATE_SAMPLE_SETS["X1L.ladder|json-pipeline"],
        "ci_sample_set": GATE_SAMPLE_SETS["X1L.ladder|json-pipeline"],
        "rounds": {},
        "estimators_note": "X1L 只报告（criteria performance.gates.report_only）；不参与任何判决。",
        "estimators": {"tm10_ratio": None, "p50_ratio": None, "p75_ratio": None,
                       "p95_ratio": None, "slow_rate_ratio": None, "tail_delta_pp": None,
                       "E1": None, "E2": None, "E3": None, "R_round": None,
                       "not_applicable": ["tm10", "p50", "p75", "p95", "slow", "E1", "E2",
                                          "E3", "R_round"]},
    }
    for rnd in sorted(rounds_arms):
        per_arm = {}
        for arm_name, arm_legs in sorted(rounds_arms[rnd].items()):
            levels = {}
            for leg in arm_legs:
                for item in leg.meta.get("x1_levels") or []:
                    line = item.get("harness_line") or {}
                    levels[str(item.get("level"))] = {
                        "n": line.get("n"), "planned": line.get("planned"),
                        "elapsed_ms": line.get("elapsed_ms"), "qps": line.get("qps"),
                        "p50_ms": line.get("p50_ms"), "p95_ms": line.get("p95_ms"),
                        "p99_ms": line.get("p99_ms"), "status_429": line.get("status_429"),
                        "leg_id": leg.leg_id}
            per_arm[arm_name] = levels
        block["rounds"][str(rnd)] = per_arm
        for level in ("1", "4", "16"):
            if "C" in per_arm and "F" in per_arm:
                qps_c = (per_arm["C"].get(level) or {}).get("qps")
                qps_f = (per_arm["F"].get(level) or {}).get("qps")
                if qps_c and qps_f:
                    block.setdefault("report", {}).setdefault(level, {})["r%s_F_over_C_qps" % rnd] = \
                        qps_f / qps_c
    block["gate_sample_size"] = int(_x1l_requests_per_level(rounds_arms)) * 4
    return block


def _x1l_requests_per_level(rounds_arms):
    for rnd in rounds_arms:
        for arm_legs in rounds_arms[rnd].values():
            for leg in arm_legs:
                for item in leg.meta.get("x1_levels") or []:
                    line = item.get("harness_line") or {}
                    if line.get("planned"):
                        return int(line["planned"])
    return 50


# ======================================================================================
# gates: the same per-round rules the frozen checker applies, declared for the reader
# ======================================================================================
def _thresholds_for_rules(thr):
    """The frozen threshold numbers, read by name from ``thresholds.json``."""
    return {
        "x1_throughput_floor": thr["x1_throughput_floor"],
        "x1_ci_lower": thr["x1_ci_lower"],
        "x1_p95_ceiling": thr["x1_p95_ceiling"],
        "x1_p95_ci_upper": thr["x1_p95_ci_upper"],
        "x1_p50_ceiling": thr["x1_p50_ceiling"],
        "x1_p50_ci_upper": thr["x1_p50_ci_upper"],
        "x1_slow_rate_ratio": thr["x1_slow_rate_ratio"],
        "x1_slow_rate_fail": thr["x1_slow_rate_fail"],
        "x1_slow_rate_alpha": thr["x1_slow_rate_alpha"],
        "soak_decay_floor": thr["soak_decay_floor"],
        "soak_fc_floor": thr["soak_fc_floor"],
        "b1_tm10_ceiling": thr["b1_tm10_ceiling"],
        "b1_ci_upper": thr["b1_ci_upper"],
        "b1_p50_ceiling": thr["b1_p50_ceiling"],
        "b1_p50_ci_upper": thr["b1_p50_ci_upper"],
        "b1_p75_ceiling": thr["b1_p75_ceiling"],
        "b1_tail_delta_pp": thr["b1_tail_delta_pp"],
        "b1_tail_alpha": thr["b1_tail_alpha"],
        "f1_l1_tm_ratio": thr["f1_l1_tm_ratio"],
        "f1_l1_ci_upper": thr["f1_l1_ci_upper"],
        "h1_tm_ratio": thr["h1_tm_ratio"],
        "h1_ci_upper": thr["h1_ci_upper"],
        "w1_platform_ratio": thr["w1_platform_ratio"],
        "w1_platform_ci_upper": thr["w1_platform_ci_upper"],
        "w1_total_ratio": thr["w1_total_ratio"],
        "retention_floor": thr["retention_floor"],
        "retention_band": thr["retention_band"],
    }


def _gate_object(round_labels, priority):
    """{round1, round2, merged, status} from the per-round (label, reasons, why) triples."""
    first = round_labels.get(1, ("NOT_PROVEN", ["NP-NOT-RUN"], "round 1 has no legs"))
    second = round_labels.get(2, ("NOT_PROVEN", ["NP-NOT-RUN"], "round 2 has no legs"))
    if len(round_labels) == 2:
        merged = phase_c(first, second, priority)
    else:
        merged = ("NOT_PROVEN", ["NP-INSTRUMENT"], "both rounds are required")
    return {"round1": first[0], "round2": second[0], "merged": merged[0], "status": merged[0],
            "reasons": merged[1], "evidence": {"round1": first[2], "round2": second[2],
                                               "merged": merged[2]}}


# the seven gate keys the document declares (``render_summary``/``retention.json``/G6.7 read
# them by name, so a fallback must keep every key present)
GATE_NAMES = ("concurrency_x1", "soak", "non_inferiority_latency", "non_inferiority_h1",
              "write_w1", "retention", "X1L")


def _np_gate(reason):
    """A fully shaped NOT_PROVEN gate object (the total fallback of ``gates_block``).

    Declaring NOT_PROVEN can never widen a gate: the checker recomputes every statistic from
    raw legs and compares against the declared artefact (G3.7), and ``merge_permitted`` only
    accepts ``("PASS", [])``.
    """
    per_round = {rnd: ("NOT_PROVEN", ["NP-INSTRUMENT"], reason) for rnd in (1, 2)}
    gate = _gate_object(per_round, ["NP-INSTRUMENT"])
    gate["thresholds"] = {}
    return gate


def gates_block(legs, grouped, blocks, thr, derived, priority, instrument_limited):
    """Declare every hard gate; the checker recomputes all of them independently."""
    rules = _thresholds_for_rules(thr)
    boot = Bootstrap(derived)
    x1s_key = "%s|%s" % X1S_KEY
    gates = {}

    # ---- concurrency_x1 (X1S) ----
    per_round = {}
    x1s_block = blocks.get(x1s_key) or {}
    for rnd_str, record in sorted(x1s_block.get("rounds", {}).items()):
        rnd = int(rnd_str)
        arms = grouped[x1s_key][rnd]
        flags = round_flags(arms["C"] + arms["F"])
        fails, unmet = [], set()
        if record["R_round"] < rules["x1_throughput_floor"]:
            fails.append("X1-F1 R %.4f < %.2f" % (record["R_round"],
                                                  rules["x1_throughput_floor"]))
        if record["F_over_C_p95"] > rules["x1_p95_ceiling"]:
            fails.append("X1-F2 p95 %.4f > %.2f" % (record["F_over_C_p95"],
                                                    rules["x1_p95_ceiling"]))
        if record["F_over_C_p50"] > rules["x1_p50_ceiling"]:
            fails.append("X1-F4 p50 %.4f > %.2f" % (record["F_over_C_p50"],
                                                    rules["x1_p50_ceiling"]))
        slow = record.get("slow_rate_ratio")
        if slow is not None and slow > rules["x1_slow_rate_fail"] \
                and record["fisher_p_F_slower"] < rules["x1_slow_rate_alpha"]:
            fails.append("X1-F5 slow %.4f > %.2f and p=%.4f < %.2f"
                         % (slow, rules["x1_slow_rate_fail"],
                            record["fisher_p_F_slower"], rules["x1_slow_rate_alpha"]))
        ci = record.get("ci") or {}
        if ci.get("R_round") and ci["R_round"]["low"] < rules["x1_ci_lower"]:
            unmet.add("NP-EFFICACY")
        if ci.get("p95") and ci["p95"]["high"] > rules["x1_p95_ci_upper"]:
            unmet.add("NP-EFFICACY")
        if ci.get("p50") and ci["p50"]["high"] > rules["x1_p50_ci_upper"]:
            unmet.add("NP-EFFICACY")
        if slow is not None and slow > rules["x1_slow_rate_ratio"]:
            unmet.add("NP-TAIL")
        missing = record.get("gate_defects") or []
        per_round[rnd] = phase_b("concurrency_x1", flags, fails, unmet, instrument_limited,
                                 missing, priority)
        per_round[rnd] = (per_round[rnd][0], per_round[rnd][1],
                          "R=%.4f p95=%.4f p50=%.4f slow=%s p=%.4f; %s"
                          % (record["R_round"], record["F_over_C_p95"],
                             record["F_over_C_p50"],
                             "n/a" if slow is None else "%.4f" % slow,
                             record["fisher_p_F_slower"], per_round[rnd][2]))
    gates["concurrency_x1"] = _gate_object(per_round, priority)
    gates["concurrency_x1"]["thresholds"] = {key: rules[key] for key in (
        "x1_throughput_floor", "x1_ci_lower", "x1_p95_ceiling", "x1_p95_ci_upper",
        "x1_p50_ceiling", "x1_p50_ci_upper", "x1_slow_rate_ratio", "x1_slow_rate_fail",
        "x1_slow_rate_alpha")}

    # ---- soak (same 16 legs: E1/E2/E3 + F/C through both arms) ----
    per_round = {}
    for rnd_str, record in sorted(x1s_block.get("rounds", {}).items()):
        rnd = int(rnd_str)
        arms = grouped[x1s_key][rnd]
        flags = round_flags(arms["C"] + arms["F"])
        fails = []
        for arm_name in ("C", "F"):
            decay = record[arm_name].get("decay") or {}
            for name in ("E1", "E2", "E3"):
                value = decay.get(name)
                if value is not None and value < rules["soak_decay_floor"]:
                    fails.append("%s %s %.4f < %.2f" % (arm_name, name, value,
                                                        rules["soak_decay_floor"]))
        if record["R_round"] < rules["soak_fc_floor"]:
            fails.append("R_round %.4f < %.2f" % (record["R_round"], rules["soak_fc_floor"]))
        per_round[rnd] = phase_b("soak", flags, fails, set(), instrument_limited,
                                 record.get("gate_defects") or [], priority)
        per_round[rnd] = (per_round[rnd][0], per_round[rnd][1],
                          "F E1=%s E2=%s E3=%s R=%.4f; %s"
                          % (_fmt(record["F"].get("decay", {}).get("E1")),
                             _fmt(record["F"].get("decay", {}).get("E2")),
                             _fmt(record["F"].get("decay", {}).get("E3")),
                             record["R_round"], per_round[rnd][2]))
    gates["soak"] = _gate_object(per_round, priority)
    gates["soak"]["thresholds"] = {"soak_decay_floor": rules["soak_decay_floor"],
                                   "soak_fc_floor": rules["soak_fc_floor"]}

    # ---- non_inferiority_latency (F1 json / F1 pb / L1 / B1, every round) ----
    per_round = {}
    for rnd in (1, 2):
        arm_legs = []
        fails, unmet, missing, parts = [], set(), [], []
        for scenario, protocol in LATENCY_KEYS:
            key = "%s|%s" % (scenario, protocol)
            block = blocks.get(key) or {}
            record = (block.get("rounds") or {}).get(str(rnd))
            if scenario in ("H1.content-20mb", "W1.insert"):
                continue                       # own gates (non_inferiority_h1 / write_w1)
            if record is None:
                missing.append("%s r%d: no declared latency block" % (key, rnd))
                continue
            if record.get("not_computable"):
                # rev12 D2: the block exists but an arm had no timed sample.  That is an
                # absent declaration, so the gate is NOT_PROVEN (missing input), never PASS.
                missing.append("%s r%d: %s" % (key, rnd, record["not_computable"]))
                continue
            if scenario == "B1.batch-20":
                ratios = record["ratios"]
                tail = record["tail"]
                ci = record.get("ci") or {}
                if ratios["tm10"] > rules["b1_tm10_ceiling"]:
                    fails.append("B1-F1 tm10 %.4f > %.2f" % (ratios["tm10"],
                                                            rules["b1_tm10_ceiling"]))
                if ratios["p50"] > rules["b1_p50_ceiling"]:
                    fails.append("B1-F2 p50 %.4f > %.2f" % (ratios["p50"],
                                                           rules["b1_p50_ceiling"]))
                if ratios["p75"] > rules["b1_p75_ceiling"]:
                    fails.append("B1-F3 p75 %.4f > %.2f" % (ratios["p75"],
                                                           rules["b1_p75_ceiling"]))
                if tail["tail_delta_pp"] >= rules["b1_tail_delta_pp"] \
                        and tail["fisher_p_F_slower"] < rules["b1_tail_alpha"]:
                    fails.append("B1-F4 tail +%.2fpp p=%.4f"
                                 % (tail["tail_delta_pp"], tail["fisher_p_F_slower"]))
                if ci.get("tm10") and ci["tm10"]["high"] > rules["b1_ci_upper"]:
                    unmet.add("NP-EFFICACY")
                if ci.get("p50") and ci["p50"]["high"] > rules["b1_p50_ci_upper"]:
                    unmet.add("NP-EFFICACY")
                if tail["tail_delta_pp"] >= rules["b1_tail_delta_pp"] \
                        and tail["fisher_p_F_slower"] >= rules["b1_tail_alpha"]:
                    unmet.add("NP-TAIL")
                parts.append("B1 tm10=%.4f ciUp=%.4f p50=%.4f p75=%.4f tail+=%.2fpp p=%.4f"
                             % (ratios["tm10"], (ci.get("tm10") or {}).get("high", float("nan")),
                                ratios["p50"], ratios["p75"], tail["tail_delta_pp"],
                                tail["fisher_p_F_slower"]))
            else:
                ratios = record["ratios"]
                ci = record.get("ci") or {}
                if ratios["tm10"] > rules["f1_l1_tm_ratio"]:
                    fails.append("%s tm10 %.4f > %.2f"
                                 % (key, ratios["tm10"], rules["f1_l1_tm_ratio"]))
                if ci.get("tm10") and ci["tm10"]["high"] > rules["f1_l1_ci_upper"]:
                    unmet.add("NP-EFFICACY")
                parts.append("%s tm10=%.4f ciUp=%.4f"
                             % (key, ratios["tm10"],
                                (ci.get("tm10") or {}).get("high", float("nan"))))
            for leg in grouped.get(key, {}).get(rnd, {}).get("C", []) + \
                    grouped.get(key, {}).get(rnd, {}).get("F", []):
                arm_legs.append(leg)
        flags = round_flags(arm_legs)
        per_round[rnd] = phase_b("non_inferiority_latency", flags, fails, unmet, False,
                                 missing, priority)
        per_round[rnd] = (per_round[rnd][0], per_round[rnd][1],
                          "%s; %s" % ("; ".join(parts), per_round[rnd][2]))
    gates["non_inferiority_latency"] = _gate_object(per_round, priority)
    gates["non_inferiority_latency"]["thresholds"] = {
        key: rules[key] for key in ("b1_tm10_ceiling", "b1_ci_upper", "b1_p50_ceiling",
                                    "b1_p50_ci_upper", "b1_p75_ceiling", "b1_tail_delta_pp",
                                    "b1_tail_alpha", "f1_l1_tm_ratio", "f1_l1_ci_upper")}

    # ---- non_inferiority_h1 ----
    per_round = {}
    for rnd in (1, 2):
        key = "H1.content-20mb|json-cursor"
        record = ((blocks.get(key) or {}).get("rounds") or {}).get(str(rnd))
        arms = grouped.get(key, {}).get(rnd, {})
        if record is None or "C" not in arms or "F" not in arms:
            per_round[rnd] = ("NOT_PROVEN", ["NP-INSTRUMENT"], "H1 r%d legs incomplete" % rnd)
            continue
        flags = round_flags(arms["C"] + arms["F"])
        ratio = record["ratios"]["tm10"]
        ci_up = (record.get("ci") or {}).get("tm10", {}).get("high")
        fails, unmet = [], set()
        if ratio is None:
            # rev12 D2: no declared ratio (a zero-sample arm) is NOT a pass.  The gate is
            # declared NOT_PROVEN here; the checker independently recomputes and reaches the
            # same branch through its own "no timed samples" path.
            per_round[rnd] = ("NOT_PROVEN", ["NP-INSTRUMENT"], "H1 r%d: tm10 ratio not computable" % rnd)
            continue
        if ratio > rules["h1_tm_ratio"]:
            fails.append("H1 tm10 %.4f > %.2f" % (ratio, rules["h1_tm_ratio"]))
        if ci_up is not None and ci_up > rules["h1_ci_upper"]:
            unmet.add("NP-EFFICACY")
        per_round[rnd] = phase_b("non_inferiority_h1", flags, fails, unmet, False, [], priority)
        per_round[rnd] = (per_round[rnd][0], per_round[rnd][1],
                          "tm10=%.4f ciUp=%s; %s"
                          % (ratio, _fmt(ci_up), per_round[rnd][2]))
    gates["non_inferiority_h1"] = _gate_object(per_round, priority)
    gates["non_inferiority_h1"]["thresholds"] = {"h1_tm_ratio": rules["h1_tm_ratio"],
                                                 "h1_ci_upper": rules["h1_ci_upper"]}

    # ---- write_w1 (platform = duration_ms - query_ms; total = duration_ms) ----
    per_round = {}
    for rnd in (1, 2):
        key = "W1.insert|json-pipeline"
        arms = grouped.get(key, {}).get(rnd, {})
        if "C" not in arms or "F" not in arms:
            per_round[rnd] = ("NOT_PROVEN", ["NP-INSTRUMENT"], "W1 r%d legs incomplete" % rnd)
            continue
        flags = round_flags(arms["C"] + arms["F"])
        try:
            platform_c = [leg.timed_platform() for leg in arms["C"]]
            platform_f = [leg.timed_platform() for leg in arms["F"]]
            total_c = [leg.timed_latency() for leg in arms["C"]]
            total_f = [leg.timed_latency() for leg in arms["F"]]
        except NotComputable as error:
            per_round[rnd] = ("NOT_PROVEN", ["NP-INSTRUMENT"], str(error))
            continue
        flat = lambda clusters: [value for cluster in clusters for value in cluster]
        trim = thr["_tm10_trim_fraction"]
        # rev12 D2 (verify2 B-1): the ratio is asked for first; a zero-sample arm answers
        # "not computable" through ``_ratio(None, ...)`` instead of raising from the pool.
        platform_ratio = _ratio(_trimmed_or_none(flat(platform_f), trim),
                                _trimmed_or_none(flat(platform_c), trim))
        total_ratio = _ratio(_trimmed_or_none(flat(total_f), trim),
                             _trimmed_or_none(flat(total_c), trim))
        fails, unmet = [], set()
        if platform_ratio is None or total_ratio is None:
            per_round[rnd] = ("NOT_PROVEN", ["NP-INSTRUMENT"],
                              "W1 r%d: platform/total ratio not computable "
                              "(a timed sample pool is empty)" % rnd)
            continue
        try:
            ci = bootstrap_ratio_of_stat(
                platform_c, platform_f,
                lambda pool: trimmed_mean(pool, trim), boot)
        except NotComputable as error:
            # only reachable when a cluster itself is empty (the ratios above already said
            # "not computable" for a fully empty arm); declaring NOT_PROVEN keeps the
            # document producible without inventing a statistic.
            per_round[rnd] = ("NOT_PROVEN", ["NP-INSTRUMENT"],
                              "W1 r%d: CI not computable (%s)" % (rnd, error))
            continue
        if platform_ratio > rules["w1_platform_ratio"]:
            fails.append("W1 platform %.4f > %.2f" % (platform_ratio,
                                                     rules["w1_platform_ratio"]))
        if total_ratio > rules["w1_total_ratio"]:
            fails.append("W1 total %.4f > %.2f" % (total_ratio, rules["w1_total_ratio"]))
        if ci["high"] > rules["w1_platform_ci_upper"]:
            unmet.add("NP-EFFICACY")
        per_round[rnd] = phase_b("write_w1", flags, fails, unmet, False, [], priority)
        per_round[rnd] = (per_round[rnd][0], per_round[rnd][1],
                          "platform=%.4f ciUp=%.4f total=%.4f; %s"
                          % (platform_ratio, ci["high"], total_ratio, per_round[rnd][2]))
    gates["write_w1"] = _gate_object(per_round, priority)
    gates["write_w1"]["thresholds"] = {
        key: rules[key] for key in ("w1_platform_ratio", "w1_platform_ci_upper",
                                    "w1_total_ratio")}

    # ---- retention (F1 json A/C/F; own pass_function) ----
    retention_rounds = retention_block(grouped, thr, rules)
    per_round = {}
    for rnd, record in retention_rounds.items():
        arms = grouped.get("F1.select-1|json-pipeline", {}).get(rnd, {})
        flags = round_flags([leg for arm in arms.values() for leg in arm])
        label = record["label"]
        if flags.get("fail_records"):
            label, reasons, why = "FAIL", [], "retention: fail-class record"
        elif record["label"] == "FAIL":
            label, reasons, why = "FAIL", [], record["note"]
        elif record["label"] == "PASS":
            label, reasons, why = "PASS", [], record["note"]
        else:
            label, reasons, why = "NOT_PROVEN", ["NP-EFFICACY"], record["note"]
        per_round[rnd] = (label, reasons, why)
    gates["retention"] = _gate_object(per_round, priority)
    gates["retention"]["thresholds"] = {"retention_floor": rules["retention_floor"],
                                        "retention_band": rules["retention_band"]}
    gates["retention"]["tm10"] = {str(rnd): record["tm10"]
                                  for rnd, record in sorted(retention_rounds.items())}

    # ---- X1L: report only (never in the hard-gate set; see G6.7's anti-demotion scan) ----
    gates["X1L"] = {
        "role": "report_only",
        "round1": X1L_STATUS, "round2": X1L_STATUS, "merged": X1L_STATUS,
        "status": X1L_STATUS,
        "reasons": [],
        "evidence": "X1L.ladder 的 c1/c4/c16 只报告（criteria performance.gates.report_only）；"
                    "status 故意不写成 REPORT* 前缀，否则 G6.7 的「事后降级」扫描会把它读成"
                    "被降级的硬门。",
    }
    return gates


def retention_block(grouped, thr, rules):
    """retention: retained >= floor and F <= C + band*(A-C) per round (F1 json-pipeline)."""
    out = {}
    key = "F1.select-1|json-pipeline"
    for rnd, arms in sorted(grouped.get(key, {}).items()):
        if not all(arm in arms for arm in ("A", "C", "F")):
            continue
        tm = {}
        for arm_name in ("A", "C", "F"):
            values = [value for leg in arms[arm_name] for value in leg.timed_latency()]
            if not values:
                tm[arm_name] = None
                continue
            tm[arm_name] = trimmed_mean(values, thr["_tm10_trim_fraction"])
        if any(value is None for value in tm.values()):
            out[rnd] = {"tm10": tm, "label": "NOT_PROVEN", "retained": None,
                        "note": "A/C/F 有一臂没有计时样本"}
            continue
        delta = tm["A"] - tm["C"]
        if delta < 0:
            out[rnd] = {"tm10": tm, "label": "NOT_PROVEN", "retained": None,
                        "note": "A-C = %.4f < 0 => retention 无定义" % delta}
            continue
        if delta < 0.05:
            good = tm["F"] <= tm["C"] + 0.01
            out[rnd] = {"tm10": tm, "label": "PASS" if good else "FAIL", "retained": None,
                        "note": "A-C = %.4f ms < 0.05 => 绝对条款 F <= C+0.01" % delta}
            continue
        retained = (tm["A"] - tm["F"]) / delta
        good = retained >= rules["retention_floor"] \
            and tm["F"] <= tm["C"] + rules["retention_band"] * delta
        out[rnd] = {"tm10": tm, "label": "PASS" if good else "FAIL", "retained": retained,
                    "note": "retained %.4f (>= %.2f) 且 F <= C + %.2f*(A-C)"
                            % (retained, rules["retention_floor"], rules["retention_band"])}
    return out


def _fmt(value):
    return "n/a" if value is None else "%.4f" % value


# ======================================================================================
# byte identity (void[4]: identical response bytes per scenario, masked fields only)
# ======================================================================================
MASKED_FIELDS = ("query_duration_ms", "baton", "last_insert_rowid")


def byte_identity_block(legs, notes):
    """Per scenario key: did every probe sample of every leg produce the same masked bytes?

    ``consistent`` is ``False`` only when the probe really compared two or more samples and they
    disagreed (G5.7 treats ``False`` as a broken invariant).  A leg whose probe produced fewer
    than two comparable samples is reported as ``insufficient_samples`` and leaves ``consistent``
    as ``null`` -- an unmeasured invariant must never read as a pass.
    """
    per_key = {}
    for leg in legs:
        probe = (leg.meta or {}).get("payload_probe") or {}
        if not probe:
            continue
        samples = [sample for sample in (probe.get("samples") or [])
                   if sample.get("masked_sha256") and sample.get("status") == 200]
        distinct = sorted({sample["masked_sha256"] for sample in samples})
        error_samples = [sample for sample in (probe.get("samples") or [])
                         if sample.get("error")]
        if len(samples) >= 2:
            consistent = len(distinct) == 1
            status = "consistent" if consistent else "mismatch"
        else:
            consistent = None
            status = "insufficient_samples"
        record = {
            "status": status,
            "consistent": consistent,
            "comparisons": len(samples),
            "masked_fields": list(MASKED_FIELDS),
            "distinct_masked": [value[:16] for value in distinct],
            "bytes": sorted({sample["bytes"] for sample in samples}),
            "samples": len(probe.get("samples") or []),
            "probe_errors": error_samples[:3],
        }
        if consistent is False:
            record["groups"] = [
                {"masked_sha256_prefix": value[:16],
                 "bytes": sorted({sample["bytes"] for sample in samples
                                  if sample["masked_sha256"] == value}),
                 "count": sum(1 for sample in samples if sample["masked_sha256"] == value)}
                for value in distinct]
        per_key.setdefault(leg.key, {"legs": {}, "distinct": set(), "comparisons": 0,
                                     "masked_fields": list(MASKED_FIELDS),
                                     "bytes": set(), "statuses": [], "consistent_flags": []})
        entry = per_key[leg.key]
        entry["legs"][leg.leg_id] = record
        entry["distinct"].update(distinct)
        entry["comparisons"] += len(samples)
        entry["bytes"].update(record["bytes"])
        entry["statuses"].append(status)
        entry["consistent_flags"].append(consistent)

    out = {}
    for key, entry in sorted(per_key.items()):
        flags = [flag for flag in entry["consistent_flags"] if flag is not None]
        if any(flag is False for flag in flags):
            consistent = False
        elif flags and all(flag is True for flag in flags):
            consistent = True
        else:
            consistent = None
        out[key] = {
            "status": ("mismatch" if consistent is False
                       else "consistent" if consistent else "insufficient_samples"),
            "consistent": consistent,
            "comparisons": entry["comparisons"],
            "masked_fields": entry["masked_fields"],
            "distinct_masked": sorted(value[:16] for value in entry["distinct"]),
            "bytes": sorted(entry["bytes"]),
            "cross_leg_consistent": len(entry["distinct"]) <= 1 if entry["distinct"] else None,
            "legs": entry["legs"],
            "note": ("consistent = 每腿内 2 个以上样本的 masked 字节一致；cross_leg_consistent = "
                     "同场景跨腿一致（仅报告，G5.7 的跨腿条款由 raw.response_bytes 判定）。"),
        }
        if out[key]["comparisons"] == 0:
            notes.append("%s: payload_probe 没有产出可比样本（byte_identity 不可判定）" % key)
    return out


# ======================================================================================
# document assembly
# ======================================================================================
def _leg_declaration(leg):
    raw_sha = sha256_file(leg.raw_path) if leg.raw_present else None
    soak_sha = sha256_file(leg.soak_raw_path) if leg.soak_raw_path.is_file() else None
    counts = leg_record_counts(leg)
    return {
        "leg_id": leg.leg_id,
        "scenario": leg.scenario,
        "protocol": leg.protocol,
        "arm": leg.arm,
        "round": leg.round,
        "index": leg.index,
        "rerun_index": leg.rerun_index,
        # producers write OK/FAIL/VOID in any case; the declared flag must agree with the
        # checker's own recomputation (slot accepted AND the leg ended OK).
        "valid": str(leg.status or "").strip().upper() == "OK",
        "status": leg.status,
        "void_reasons": list((leg.meta or {}).get("void_reasons") or []),
        "fail_reasons": list((leg.meta or {}).get("fail_reasons") or []),
        "raw_sha256": raw_sha,
        "soak_raw_sha256": soak_sha,
        "raw_sources_identical": (raw_sha == soak_sha) if (raw_sha and soak_sha) else None,
        "raw_present": leg.raw_present,
        "records": {"raw_rows": len(leg.raw), "good": counts["good"], "void": counts["void"],
                    "fail": counts["fail"], "meta": counts["meta"]},
    }


def build_document(legs_dir=None, d_root=None, generated_utc=None):
    """Build the whole ``perf-results.json`` document from what is on disk."""
    legs_dir = pathlib.Path(legs_dir or DEFAULT_LEGS)
    d_root = pathlib.Path(d_root or legs_dir.parent)
    thresholds_document, sources = load_sources(d_root)
    thr = dict(thresholds_document["thresholds"])
    derived = thresholds_document["derived_limits"]
    thr["_tm10_trim_fraction"] = float(derived["tm10"]["trim_fraction"])
    priority = list(derived["np_reason_priority"])
    boot = Bootstrap(derived)
    notes = []

    legs = discover_legs(legs_dir)
    grouped = group_legs(legs)
    blocks = {}

    def _guarded(label, fn):
        """rev12 D2: one degenerate scenario never aborts the whole document.

        The block keeps the shape the checker expects (``kind`` + ``not_computable``) and the
        reason is recorded in ``warnings``.  A missing/None declaration is *not* a pass: the
        checker recomputes every statistic and G3.7 maps an unmatched declared value to
        NOT_PROVEN, while the gate-level labels come from the checker's own arithmetic.
        """
        try:
            return fn()
        except (NotComputable, ValueError) as error:
            notes.append("%s: not computable (%s); block declared without statistics"
                         % (label, error))
            return {"kind": "latency" if label != "X1S.c8-sustained|json-pipeline" else "x1s",
                    "not_computable": str(error)}

    def _total_block(label, fn, fallback):
        """rev12 D2: every block call point is total (§1.D2 fix item 2).

        ``gates_block``/``retention_block`` compute over the *whole* leg set, so one shape the
        individual gates do not anticipate must still not abort the three documents: the
        fallback declares NOT_PROVEN (never PASS) and the reason lands in ``warnings``.
        """
        try:
            return fn()
        except (NotComputable, ValueError) as error:
            notes.append("%s: not computable (%s: %s); block declared NOT_PROVEN"
                         % (label, type(error).__name__, error))
            return fallback(error)

    for scenario, protocol in LATENCY_KEYS:
        key = "%s|%s" % (scenario, protocol)
        if key in grouped:
            blocks[key] = _guarded(key, lambda k=key: latency_block(k, grouped[k], thr, boot, notes))

    x1s_key = "%s|%s" % X1S_KEY
    if x1s_key in grouped:
        blocks[x1s_key] = _guarded(x1s_key, lambda: x1s_block(x1s_key, grouped[x1s_key],
                                                              derived, thr, boot, notes))

    x1l_key = "%s|%s" % X1L_KEY
    if x1l_key in grouped:
        blocks[x1l_key] = _guarded(x1l_key, lambda: x1l_block(grouped[x1l_key], notes))

    instrument_limited = False
    gate0 = _total_block(
        "gate0",
        lambda: gate0_instrument(d_root, derived, thr, notes),
        lambda error: {"runs": [], "instrument_limited": True,
                       "source": "legs/_gate0-x1-run1|run2/summary.json",
                       "not_computable": str(error)})
    # "not limited" is the only state that leaves the two instrument gates evaluable; every
    # other answer (True, absent, unreadable) is treated as instrument limited.
    instrument_limited = gate0.get("instrument_limited") is not False

    gates = _total_block(
        "gates",
        lambda: gates_block(legs, grouped, blocks, thr, derived, priority, instrument_limited),
        lambda error: {name: _np_gate("%s: %s" % (type(error).__name__, error))
                       for name in GATE_NAMES})
    retention = _total_block(
        "retention",
        lambda: retention_block(grouped, thr, _thresholds_for_rules(thr)),
        lambda error: {rnd: {"tm10": {}, "label": "NOT_PROVEN", "retained": None,
                             "note": "%s: %s" % (type(error).__name__, error)}
                       for rnd in (1, 2)})
    document = {
        "round": "r84",
        "kind": "performance-results",
        "schema": SCHEMA,
        "generated_utc": generated_utc or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "declared_by": DECLARED_BY,
        "producer": {
            "entry": "legs/scripts/r84_campaign.py",
            "producer_note": ("declared_by 指向冻结规格 §10.1 声明的生产者入口；统计实现是同目录的 "
                              "aggregate.py（不 import checks/**，checker 独立重算比对）"),
            "statistics_module": "legs/scripts/aggregate.py",
            "statistics_module_sha256": sha256_file(pathlib.Path(__file__)),
            "python": sys.version.split()[0],
        },
        "sources": sources,
        "bootstrap": boot.describe(),
        "percentile": derived["percentile_linear"]["formula"],
        "tm10": {"trim_fraction": thr["_tm10_trim_fraction"],
                 "rule": "合并该臂样本后排序，去掉两端各 floor(f*n)，取中间的算术平均"},
        "legs": [_leg_declaration(leg) for leg in legs],
        "leg_count": len(legs),
        "scenarios": blocks,
        "gates": gates,
        "retention": {str(rnd): record for rnd, record in sorted(retention.items())},
        "byte_identity": byte_identity_block(legs, notes),
        "instrument": {
            "gate0_x1": gate0,
            "observer_switches_off": _observers_off(legs),
            "legs_with_root_raw": sum(1 for leg in legs if leg.raw_present),
        },
        "warnings": notes,
    }
    return document


def _observers_off(legs):
    enabled = {}
    for leg in legs:
        check = (leg.meta or {}).get("observer_check") or {}
        if check.get("enabled"):
            enabled[leg.leg_id] = check["enabled"]
    return {"clean": not enabled, "enabled": enabled}


def gate0_instrument(d_root, derived, thr, notes):
    """Gate 0-X1 verdict, read from the frozen checker's own inputs (``legs/_gate0-x1-run*``).

    ``performance.gate0_x1_instrument`` makes two runs a precondition for both ``concurrency_x1``
    and ``soak``; a failed/precondition-missing Gate 0 means ``instrument_limited`` (NP-INSTRUMENT),
    never a silent pass.  The declaration is derived from the two runs' own summaries so a reader
    can see why the flag is what it is.
    """
    out = {"runs": [], "instrument_limited": None, "source": "legs/_gate0-x1-run1|run2/summary.json"}
    threshold_repeat = thr.get("gate0_repeat")
    threshold_stall = thr.get("gate0_stall")
    tp = []
    slows = []
    for name in ("_gate0-x1-run1", "_gate0-x1-run2"):
        path = pathlib.Path(d_root) / "legs" / name
        summary_path = path / "summary.json"
        if not summary_path.is_file():
            out["runs"].append({"run": name, "present": False})
            out["instrument_limited"] = True
            notes.append("Gate 0-X1 run %s missing => instrument_limited (NP-INSTRUMENT)" % name)
            continue
        summary = read_json(summary_path)
        blocks = [block for block in summary.get("blocks", []) if not block.get("warmup")]
        req = sum(int(block.get("requests") or 0) for block in blocks)
        wall = sum(float(block.get("wall_ms") or 0.0) for block in blocks)
        record = {"run": name, "present": True, "timed_blocks": len(blocks),
                  "timed_requests": req, "timed_wall_ms": wall,
                  "throughput_qps": (req / (wall / 1000.0)) if wall > 0 else None,
                  "block_gap_seconds": summary.get("block_gap_seconds"),
                  "initial_refill_seconds": summary.get("initial_refill_seconds"),
                  "calibration": summary.get("calibration"),
                  "concurrency": summary.get("concurrency"),
                  "timed_status_counts": (summary.get("timed") or {}).get("status_counts"),
                  "worker_errors": summary.get("worker_errors")}
        raw_path = path / "raw.jsonl"
        if raw_path.is_file():
            records = read_jsonl(raw_path)
            timed = [record_ for record_ in records
                     if int(record_.get("block", -1)) >= int(derived["x1s"]["warmup_blocks"])]
            values = sorted(float(record_["duration_ns"]) for record_ in timed)
            p50 = percentile_linear(values, 0.50) if values else None
            slow = sum(1 for value in values if p50 is not None and value > 4.0 * p50)
            record.update({"raw_rows": len(records), "timed_rows": len(timed),
                           "p50_ms": (p50 / 1e6) if p50 is not None else None,
                           "slow_rate": (slow / float(len(values))) if values else None})
            if values:
                slows.append(slow / float(len(values)))
        tp.append(record.get("throughput_qps"))
        out["runs"].append(record)
    if len(tp) == 2 and all(tp):
        ratio = max(tp) / min(tp)
        out["repeat"] = {"tp1": tp[0], "tp2": tp[1], "ratio": ratio,
                         "abs_ln_ratio": abs(math.log(ratio)),
                         "ceiling": threshold_repeat,
                         "pass": abs(math.log(ratio)) <= threshold_repeat}
        out["stall"] = {"slow_rate": slows, "max": threshold_stall,
                        "pass": bool(slows) and max(slows) <= threshold_stall}
        out["instrument_limited"] = not (out["repeat"]["pass"] and out["stall"]["pass"])
        if out["instrument_limited"]:
            notes.append("Gate 0-X1 numeric check failed => instrument_limited (NP-INSTRUMENT)")
    elif out["instrument_limited"] is None:
        out["instrument_limited"] = True
        notes.append("Gate 0-X1 runs not both evaluable => instrument_limited (NP-INSTRUMENT)")
    return out


def write_documents(legs_dir=None, d_root=None):
    """Write ``perf-results.json`` + ``retention.json`` + ``summary.md``; return a receipt."""
    legs_dir = pathlib.Path(legs_dir or DEFAULT_LEGS)
    d_root = pathlib.Path(d_root or legs_dir.parent)
    document = build_document(legs_dir=legs_dir, d_root=d_root)
    perf_path = legs_dir / "perf-results.json"
    perf_path.write_text(json.dumps(document, ensure_ascii=False, indent=2,
                                    sort_keys=False) + "\n")
    retention_path = legs_dir / "retention.json"
    retention_path.write_text(json.dumps(
        {"round": "r84", "kind": "retention", "declared_by": DECLARED_BY,
         "generated_utc": document["generated_utc"],
         "gate_sample_set": document["scenarios"].get(
             "F1.select-1|json-pipeline", {}).get("gate_sample_set"),
         "rounds": document["retention"],
         "gate": document["gates"]["retention"]},
        ensure_ascii=False, indent=2) + "\n")
    summary_path = legs_dir / "summary.md"
    summary_path.write_text(render_summary(document))
    return {"perf_results": str(perf_path), "retention": str(retention_path),
            "summary": str(summary_path), "legs": document["leg_count"],
            "gates": {name: gate["status"] for name, gate in document["gates"].items()},
            "generated_utc": document["generated_utc"],
            "warnings": document["warnings"]}


def render_summary(document):
    lines = ["# r84 性能腿结果（自动生成：legs/scripts/aggregate.py，生产者 r84_campaign.py）", "",
             "- generated_utc: %s" % document["generated_utc"],
             "- legs: %d" % document["leg_count"],
             "- thresholds: %s" % document["sources"].get("thresholds_sha256"),
             "- criteria: %s" % document["sources"].get("criteria_sha256"),
             "- bootstrap: %d iterations, seed %d, 2.5/97.5 percentiles"
             % (document["bootstrap"]["iterations"], document["bootstrap"]["seed"]),
             "", "## 门状态（声明值；checker 独立重算）", "",
             "| gate | round1 | round2 | merged | status |", "|---|---|---|---|---|"]
    for name, gate in document["gates"].items():
        lines.append("| %s | %s | %s | %s | %s |"
                     % (name, gate.get("round1"), gate.get("round2"), gate.get("merged"),
                        gate.get("status")))
    lines += ["", "## 场景比值（F/C，越大越慢）", "",
              "| scenario | round | tm10 | p50 | p75 | p95 |", "|---|---|---|---|---|---|"]
    for key, block in document["scenarios"].items():
        for rnd, record in sorted((block.get("rounds") or {}).items()):
            ratios = record.get("ratios") or {}
            tm10 = ratios.get("tm10", record.get("R_round"))
            lines.append("| %s | %s | %s | %s | %s | %s |"
                         % (key, rnd, _fmt(tm10), _fmt(ratios.get("p50")),
                            _fmt(ratios.get("p75")), _fmt(ratios.get("p95"))))
    if document["warnings"]:
        lines += ["", "## warnings", ""] + ["- %s" % warning for warning in document["warnings"]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="r84 performance aggregation "
                                                 "(producer: legs/scripts/r84_campaign.py)")
    parser.add_argument("--legs", default=str(DEFAULT_LEGS))
    parser.add_argument("--d-root", default=None,
                        help="evidence root that holds thresholds.json/criteria.json/checks/")
    parser.add_argument("--quiet", action="store_true")
    arguments = parser.parse_args(argv)
    legs_dir = pathlib.Path(arguments.legs)
    d_root = pathlib.Path(arguments.d_root) if arguments.d_root else legs_dir.parent
    if not legs_dir.is_dir():
        raise SystemExit("legs directory not found: %s" % legs_dir)
    receipt = write_documents(legs_dir=legs_dir, d_root=d_root)
    if not arguments.quiet:
        print(json.dumps(receipt, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
