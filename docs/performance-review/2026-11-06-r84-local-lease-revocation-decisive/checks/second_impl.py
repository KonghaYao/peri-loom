#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Independent second implementation of the r84 statistical primitives.

Deliberately shares no code with ``check.py`` (no import, no copy-paste of helper
functions): the whole point is that two separately written implementations must
reproduce the same numbers on the same data (r84 pre-registration rule_6,
criteria.json performance.preregistration_v84.rule_6_analysis).

Primitives
----------
percentile_linear(sorted_vals, q)            linear interpolation (:1724)
trimmed_mean(values, trim_fraction=0.10)    10% trimmed mean  (:1766 / :1705)
cluster_bootstrap_ratio(legs_c, legs_f, ..) leg-cluster bootstrap CI (:1725-1729)
fisher_exact_upper(a, b, c, d)              one-sided Fisher for the slow-rate gate (:1806)

Seed semantics: ``random.Random(20261108)``; per iteration draw ``len(legs)`` indices
with replacement for the C arm and then for the F arm, in that order -- the same RNG
call sequence as the primary implementation, reached through ``Random.choice`` instead
of ``Random.randrange`` (both go to ``_randbelow``).
"""

from __future__ import annotations

import math
import random

ITERATIONS = 2000
SEED = 20261108


def percentile_linear(sorted_vals, q):
    """pos = (n-1)*q, linear between the two neighbouring order statistics."""
    values = list(sorted_vals)
    n = len(values)
    if n == 0:
        raise ValueError("percentile of an empty sequence")
    if n == 1:
        return float(values[0])
    scaled = q * (n - 1)
    whole = math.floor(scaled)
    remainder = scaled - whole
    nxt = whole + 1
    if nxt > n - 1:
        nxt = n - 1
    return float(values[whole]) + remainder * (float(values[nxt]) - float(values[whole]))


def trimmed_mean(values, trim_fraction=0.10):
    """Drop the same number of extremes at both ends, then average (integer-exact cut)."""
    values = sorted(values)
    n = len(values)
    # n * 10 // 100 is exactly floor(0.10 * n) without any binary-float rounding.
    cut = int(n) * 10 // 100
    kept = values[cut:n - cut] if cut else values
    if not kept:
        raise ValueError("trimmed mean removed every sample (n=%d, cut=%d)" % (n, cut))
    total = 0.0
    for v in kept:
        total += v
    return total / len(kept)


def _draw(rnd, count, n):
    return [rnd.choice(range(n)) for _ in range(count)]


def cluster_bootstrap_ratio(legs_c, legs_f, stat_fn, iterations=ITERATIONS, seed=SEED,
                            low=2.5, high=97.5):
    """Resample whole legs within each arm, recompute stat(F)/stat(C), take 2.5/97.5 pct."""
    nc = len(legs_c)
    nf = len(legs_f)
    if nc == 0 or nf == 0:
        raise ValueError("both arms need at least one leg")
    rnd = random.Random(seed)
    samples = []
    for _ in range(iterations):
        c_pool = []
        for idx in _draw(rnd, nc, nc):
            c_pool += list(legs_c[idx])
        f_pool = []
        for idx in _draw(rnd, nf, nf):
            f_pool += list(legs_f[idx])
        samples.append(stat_fn(f_pool) / stat_fn(c_pool))
    samples.sort()
    return {
        "low": percentile_linear(samples, low / 100.0),
        "high": percentile_linear(samples, high / 100.0),
        "median": percentile_linear(samples, 50 / 100.0),
        "iterations": iterations,
        "seed": seed,
    }


def _ln_choose(n, k):
    return math.lgamma(n + 1.0) - math.lgamma(k + 1.0) - math.lgamma(n - k + 1.0)


def fisher_exact_upper(a, b, c, d):
    """P(X >= a) for the 2x2 table [[a, b], [c, d]] under fixed margins (one-sided)."""
    top = a + b
    bottom = c + d
    first_col = a + c
    total = top + bottom
    if total == 0:
        return 1.0
    start = max(a, 0, first_col - bottom)
    stop = min(top, first_col)
    normaliser = _ln_choose(total, first_col)
    acc = 0.0
    for x in range(start, stop + 1):
        acc += math.exp(_ln_choose(top, x) + _ln_choose(bottom, first_col - x) - normaliser)
    return acc if acc < 1.0 else 1.0
