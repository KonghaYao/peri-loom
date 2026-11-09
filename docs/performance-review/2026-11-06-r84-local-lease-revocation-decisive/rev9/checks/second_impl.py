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


# --------------------------------------------------------------------------------------
# revision 9 additions: the masked-byte invariant and the pipeline entry accounting
#
# Written from the specification only (performance.byte_invariant and
# performance.response_entry_invariant in criteria.json).  Different algorithm on purpose:
# here the JSON walk is a recursive-descent reader that records value offsets while it
# parses, whereas check.py uses a flat token stream; the protobuf walk here decodes into
# (field, wire, value-span) triples first and masks in a second step.
# --------------------------------------------------------------------------------------

MASK_JSON_KEYS = ("baton", "last_insert_rowid", "query_duration_ms")
MASK_PROTO_FIELDS = (4, 8)


class _Reader(object):
    """A very small JSON reader that remembers where each value token starts and ends."""

    def __init__(self, buf):
        self.b = buf
        self.i = 0
        self.n = len(buf)

    def _ws(self):
        while self.i < self.n and self.b[self.i] in b" \t\r\n":
            self.i += 1

    def _string_span(self):
        start = self.i
        assert self.b[self.i] == 0x22
        self.i += 1
        while self.i < self.n:
            c = self.b[self.i]
            if c == 0x5C:
                self.i += 2
                continue
            self.i += 1
            if c == 0x22:
                return start, self.i
        raise ValueError("unterminated string")

    def _scalar_span(self):
        start = self.i
        while self.i < self.n and self.b[self.i] not in b",}] \t\r\n":
            self.i += 1
        return start, self.i

    def walk(self, out):
        """Append (key, value_start, value_end) for every object member, recursively."""
        self._ws()
        c = self.b[self.i]
        if c == 0x7B:                                            # '{'
            self.i += 1
            while True:
                self._ws()
                if self.b[self.i] == 0x7D:
                    self.i += 1
                    return
                ks, ke = self._string_span()
                key = self.b[ks + 1:ke - 1].decode("utf-8", "replace")
                self._ws()
                if self.b[self.i] != 0x3A:
                    raise ValueError("expected ':'")
                self.i += 1
                self._ws()
                vs = self.i
                self.walk(out)
                ve = self.i
                out.append((key, vs, ve))
                self._ws()
                if self.b[self.i] == 0x2C:
                    self.i += 1
                    continue
                if self.b[self.i] == 0x7D:
                    self.i += 1
                    return
                raise ValueError("expected ',' or '}'")
        if c == 0x5B:                                            # '['
            self.i += 1
            while True:
                self._ws()
                if self.b[self.i] == 0x5D:
                    self.i += 1
                    return
                self.walk(out)
                self._ws()
                if self.b[self.i] == 0x2C:
                    self.i += 1
                    continue
                if self.b[self.i] == 0x5D:
                    self.i += 1
                    return
                raise ValueError("expected ',' or ']'")
        if c == 0x22:
            self._string_span()
            return
        self._scalar_span()


def _maskable(key, token):
    """Only a *string* baton and *numeric* durations/rowids are masked.

    ``"baton": null`` is not a string: masking it would invent bytes the platform never
    emitted, so it is left alone (check.py applies the same rule).
    """
    if key == "baton":
        return token[:1] == b'"'
    return token[:1] in b"-+.0123456789"


def mask_spans_json(body):
    """[(key, start, length)] for the closed key set, outermost-first (document order)."""
    reader = _Reader(body)
    found = []
    reader.walk(found)
    found.sort(key=lambda t: t[1])
    return [(k, s, e - s) for (k, s, e) in found
            if k in MASK_JSON_KEYS and _maskable(k, body[s:e])]


def masked_sha256_json(body):
    import hashlib
    spans = mask_spans_json(body)
    out = bytearray()
    prev = 0
    for key, start, length in spans:
        out += body[prev:start]
        out += b"0" if key != "baton" else b'"<MASKED>"'
        prev = start + length
    out += body[prev:]
    return hashlib.sha256(bytes(out)).hexdigest(), len(spans)


def _read_varint(buf, i):
    value = 0
    shift = 0
    start = i
    while True:
        if i >= len(buf):
            raise ValueError("truncated varint")
        b = buf[i]
        value += (b & 0x7F) << shift
        shift += 7
        i += 1
        if b < 0x80:
            return value, i, start


def proto_fields(buf):
    """Decode the top level of a protobuf message into [(field, wire, value_start, value_end)]."""
    out = []
    i = 0
    while i < len(buf):
        tag, i, _ = _read_varint(buf, i)
        field = tag >> 3
        wire = tag & 7
        if wire == 0:
            _v, j, _s = _read_varint(buf, i)
            out.append((field, 0, i, j))
            i = j
        elif wire == 1:
            out.append((field, 1, i, i + 8))
            i += 8
        elif wire == 2:
            length, j, _s = _read_varint(buf, i)
            out.append((field, 2, j, j + length))
            i = j + length
        elif wire == 5:
            out.append((field, 5, i, i + 4))
            i += 4
        else:
            raise ValueError("wire type %d" % wire)
    return out


def masked_sha256_proto(buf):
    import hashlib
    out = bytearray(buf)
    count = 0
    for field, wire, start, end in proto_fields(buf):
        if field not in MASK_PROTO_FIELDS:
            continue
        if wire == 1:
            out[start:end] = b"\x00" * 8
        elif wire == 0:
            out[start:end] = b"\x80" * (end - start - 1) + b"\x00"
        else:
            continue
        count += 1
    return hashlib.sha256(bytes(out)).hexdigest(), count


def count_pipeline_entries(body):
    """execute / close / error entry counts of a Hrana pipeline reply (structural, no masking)."""
    import json as _json
    doc = _json.loads(body.decode("utf-8"))
    ents = (doc.get("pipeline") or {}).get("entries") or []
    ex = sum(1 for e in ents
             if e.get("type") == "ok" and (e.get("response") or {}).get("type") == "execute")
    cl = sum(1 for e in ents
             if e.get("type") == "ok" and (e.get("response") or {}).get("type") == "close")
    er = sum(1 for e in ents if e.get("type") == "error")
    return {"execute": ex, "close": cl, "error": er, "total": len(ents)}
