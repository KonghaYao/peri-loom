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
    """Only a *string* baton and a *numeric* duration/rowid are masked.

    The declared value kinds come from ``performance.byte_invariant.json.masked_keys``
    (number / integer / string).  Anything else -- ``"baton": null``, a stringified
    duration, an object -- is left untouched: masking it would invent bytes the platform
    never emitted.  ``check.py`` applies the same rule; revision 9's two implementations
    disagreed here on 40/400 illegal-domain cases (see r84-criteria-rev10.md §3.3).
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


# -- protobuf: decode first, mask second (no shared code with check.py) -----------------

PROTO_STREAM_NAMES = {1: "close", 2: "execute", 3: "batch", 4: "sequence",
                      5: "describe", 6: "store_sql", 7: "close_sql", 8: "get_autocommit"}
PROTO_SCOPE = (1, 2)


class ProtoShapeError(ValueError):
    """The protobuf body is outside the frozen field walk."""


class PipelineShapeError(ValueError):
    """The JSON body is outside the frozen HTTP-v3 shape."""


def _read_varint(buf, i):
    value = 0
    shift = 0
    start = i
    while True:
        if i >= len(buf):
            raise ProtoShapeError("truncated varint at %d" % start)
        b = buf[i]
        value |= (b & 0x7F) << shift
        shift += 7
        i += 1
        if not b & 0x80:
            return value, i, start


def proto_fields(buf, base=0):
    """Decode one message into [(field, wire, value_start, value_end)] with absolute offsets."""
    out = []
    i = 0
    while i < len(buf):
        tag, i, _tag_start = _read_varint(buf, i)
        field = tag >> 3
        wire = tag & 7
        if field == 0:
            raise ProtoShapeError("field number 0")
        if wire == 0:
            _v, j, _s = _read_varint(buf, i)
            out.append((field, 0, base + i, base + j))
            i = j
        elif wire == 1:
            if i + 8 > len(buf):
                raise ProtoShapeError("truncated fixed64")
            out.append((field, 1, base + i, base + i + 8))
            i += 8
        elif wire == 2:
            length, j, _s = _read_varint(buf, i)
            if j + length > len(buf):
                raise ProtoShapeError("truncated payload")
            out.append((field, 2, base + j, base + j + length))
            i = j + length
        elif wire == 5:
            if i + 4 > len(buf):
                raise ProtoShapeError("truncated fixed32")
            out.append((field, 5, base + i, base + i + 4))
            i += 4
        else:
            raise ProtoShapeError("unsupported wire type %d (field %d)" % (wire, field))
    return out


def _single(fields, number):
    found = None
    for field, wire, start, end in fields:
        if field != number:
            continue
        if found is not None:
            raise ProtoShapeError("duplicate field %d" % number)
        found = (wire, start, end)
    return found


def stream_kind(body, start, end):
    """Classify one StreamResult payload; validates the closed field set."""
    payload = body[start:end]
    fields = proto_fields(payload)
    ok = [item for item in fields if item[0] == 1]
    err = [item for item in fields if item[0] == 2]
    other = [item for item in fields if item[0] not in (1, 2)]
    if other:
        raise ProtoShapeError("StreamResult has field %d" % other[0][0])
    if len(ok) > 1 or len(err) > 1:
        raise ProtoShapeError("StreamResult repeats a oneof arm")
    if ok and err:
        raise ProtoShapeError("StreamResult carries ok and error")
    if not ok and not err:
        raise ProtoShapeError("StreamResult is empty")
    if err:
        _f, _wire, es, ee = err[0]
        if _wire != 2:
            raise ProtoShapeError("StreamResult.error is not length-delimited")
        for field, _w, _s, _e in proto_fields(payload[es:ee]):
            if field not in (1, 2):
                raise ProtoShapeError("Error has field %d" % field)
        return "error"
    _f, _wire, os_, oe = ok[0]
    if _wire != 2:
        raise ProtoShapeError("StreamResult.ok is not length-delimited")
    arms = proto_fields(payload[os_:oe])
    if len(arms) != 1:
        raise ProtoShapeError("StreamResponse carries %d responses" % len(arms))
    number, wire, a_s, a_e = arms[0]
    if number not in PROTO_STREAM_NAMES:
        raise ProtoShapeError("StreamResponse has field %d" % number)
    if number not in PROTO_SCOPE:
        raise ProtoShapeError("unsupported stream response %d" % number)
    if wire != 2:
        raise ProtoShapeError("StreamResponse.%d is not length-delimited" % number)
    if number == 2:
        scope = proto_fields(payload[os_ + a_s: os_ + a_e])
        results = [item for item in scope if item[0] == 1]
        if [item[0] for item in scope] != [1] * len(scope) or len(results) != 1:
            raise ProtoShapeError("ExecuteStreamResp is not a single result")
    return PROTO_STREAM_NAMES[number]


def statement_spans(body):
    """Absolute (start, length) of every StmtResult under an execute entry."""
    out = []
    for number, wire, start, end in proto_fields(body):
        if number != 3 or wire != 2:
            continue
        if stream_kind(body, start, end) != "execute":
            continue
        entry = body[start:end]
        ok = _single(proto_fields(entry), 1)
        response = entry[ok[1]:ok[2]]
        execute = _single(proto_fields(response), 2)
        scope = response[execute[1]:execute[2]]
        statement = _single(proto_fields(scope), 1)
        if statement is None:
            raise ProtoShapeError("ExecuteStreamResp has no result")
        out.append((start + ok[1] + execute[1] + statement[1], statement[2] - statement[1]))
    return out


def masked_sha256_proto(body):
    import hashlib
    out = bytearray(body)
    count = 0
    for statement_start, statement_length in statement_spans(body):
        statement = bytes(body[statement_start:statement_start + statement_length])
        for field, wire, start, end in proto_fields(statement):
            if field not in MASK_PROTO_FIELDS:
                continue
            absolute_start = statement_start + start
            absolute_end = statement_start + end
            if field == 8 and wire == 1:
                out[absolute_start:absolute_end] = b"\x00" * 8
            elif field == 4 and wire == 0:
                out[absolute_start:absolute_end] = b"\x80" * (end - start - 1) + b"\x00"
            else:
                raise ProtoShapeError("masked field %d has wire type %d" % (field, wire))
            count += 1
    return hashlib.sha256(bytes(out)).hexdigest(), count


JSON_RESPONSE_TYPES = ("execute", "close", "batch", "sequence", "describe",
                       "store_sql", "close_sql", "get_autocommit")


def count_pipeline_entries(body, codec="json"):
    """execute / close / error / other / total / baton of a pipeline reply (strict)."""
    if str(codec) == "protobuf":
        counts = {"execute": 0, "close": 0, "error": 0, "other": 0, "total": 0, "baton": False}
        for number, wire, start, end in proto_fields(body):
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
            counts[stream_kind(body, start, end)] += 1
        if sum(counts[k] for k in ("execute", "close", "error", "other")) != counts["total"]:
            raise ProtoShapeError("accounting does not add up")
        return counts
    if str(codec) != "json":
        raise PipelineShapeError("unknown codec %r" % (codec,))
    import json as _json
    try:
        document = _json.loads(body.decode("utf-8"))
    except UnicodeDecodeError as error:
        raise PipelineShapeError("not UTF-8 JSON: %s" % error) from None
    except ValueError as error:
        raise PipelineShapeError("not JSON: %s" % error) from None
    if not isinstance(document, dict):
        raise PipelineShapeError("reply must be an object")
    if "pipeline" in document:
        raise PipelineShapeError("legacy pipeline.entries shape")
    if not isinstance(document.get("results"), list):
        raise PipelineShapeError("'results' must be a list")
    counts = {"execute": 0, "close": 0, "error": 0, "other": 0}
    for entry in document["results"]:
        if not isinstance(entry, dict):
            raise PipelineShapeError("entry must be an object")
        kind = entry.get("type")
        if kind == "error":
            if not isinstance(entry.get("error"), dict):
                raise PipelineShapeError("error entry without an error object")
            counts["error"] += 1
            continue
        if kind != "ok":
            raise PipelineShapeError("unknown entry type %r" % (kind,))
        response = entry.get("response")
        if not isinstance(response, dict) or response.get("type") not in JSON_RESPONSE_TYPES:
            raise PipelineShapeError("unknown response type")
        response_type = response["type"]
        counts[response_type if response_type in ("execute", "close") else "other"] += 1
    counts["total"] = len(document["results"])
    counts["baton"] = isinstance(document.get("baton"), str)
    return counts
