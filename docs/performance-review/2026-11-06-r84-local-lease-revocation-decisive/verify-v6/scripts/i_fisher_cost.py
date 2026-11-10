#!/usr/bin/env python3
"""§2.6/§11.3 R-10: exact hypergeometric power for the slow_rate gate.
§9: cost decomposition from legs/campaign.log leg boundaries.
§2.1 note: 1.0126 pooled / 1.0168 +- 0.0965 leg-mean for last8/first8.
"""
import json
import math
import os
import re
import statistics
from datetime import datetime

D = '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive'


def lcomb(n, k):
    if k < 0 or k > n:
        return float('-inf')
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def hypergeom_sf(k, N, K, n):
    """P(X >= k) for X ~ Hypergeometric(N, K, n)."""
    total = 0.0
    for x in range(k, min(K, n) + 1):
        # P(X=x) = C(K,x) C(N-K,n-x) / C(N,n)
        lp = lcomb(K, x) + lcomb(N - K, n - x) - lcomb(N, n)
        if lp == float('-inf'):
            continue
        total += math.exp(lp)
    return total


N = 25600
n_arm = 12800
base = 0.15
K_C = int(round(base * n_arm))          # 1920
print('=== R-10: exact hypergeometric (N=%d, n_arm=%d, baseline=%s) ===' % (N, n_arm, base))
print('  K_C = %d' % K_C)

# critical value: smallest k with P(X>=k | K=2*K_C) <= 0.01
K0 = 2 * K_C
crit = None
for k in range(1900, 2100):
    p = hypergeom_sf(k, N, K0, n_arm)
    if p <= 0.01:
        crit = k
        break
print('  critical k* = %d  null size P(X>=k*) = %.8f (doc 0.009953)' % (crit, hypergeom_sf(crit, N, K0, n_arm)))
print('  null size at k=1987 = %.8f' % hypergeom_sf(1987, N, K0, n_arm))

print('\n  power at true ratio r: F slow = 0.15*r*12800')
for r in (1.08, 1.14, 1.1404, 1.15):
    K_F = int(round(base * r * n_arm))
    K = K_C + K_F
    pw = hypergeom_sf(crit, N, K, n_arm)
    print('   r=%.4f  K_F=%d  power=%.6f  (%.4f%%)' % (r, K_F, pw, 100 * pw))
print('  doc: F=2074 -> 64.12% ; F=2073 -> 63.48% ; F=2072 -> 62.83% ; >99% needs ~1.1404')
for F in (2072, 2073, 2074):
    K = K_C + F
    pw = hypergeom_sf(crit, N, K, n_arm)
    print('   F=%d -> power=%.6f' % (F, pw))
# find ratio giving 99%
lo, hi = 1.10, 1.25
for _ in range(60):
    mid = (lo + hi) / 2
    K_F = int(round(base * mid * n_arm))
    if hypergeom_sf(crit, N, K_C + K_F, n_arm) >= 0.99:
        hi = mid
    else:
        lo = mid
print('  ratio for >=99%% power: %.4f (doc 1.1404)' % hi)

print('\n=== §9: cost decomposition from campaign.log ===')
log = os.path.join(D, 'legs', 'campaign.log')
lines = open(log, encoding='utf-8', errors='replace').read().splitlines()


def ts(line):
    m = re.match(r'^\[?(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)\]?', line.strip())
    return datetime.strptime(m.group(1), '%Y-%m-%dT%H:%M:%SZ') if m else None


starts = {}
ends = {}
order = []
for ln in lines:
    m = re.search(r'leg#(\d+)\s+(\S+)', ln)
    if m and 'rc=' not in ln:
        i = int(m.group(1))
        t = ts(ln)
        if t and i not in starts:
            starts[i] = t
            order.append(i)
    m2 = re.search(r'leg#(\d+)\s+rc=(\d+)', ln)
    if m2:
        i = int(m2.group(1))
        t = ts(ln)
        if t:
            ends[i] = t
print('  legs seen: %d (starts=%d ends=%d)' % (len(set(order)), len(starts), len(ends)))
durs = {i: (ends[i] - starts[i]).total_seconds() for i in sorted(ends) if i in starts}
print('  n legs with both boundaries = %d' % len(durs))
print('  sum of per-leg durations = %.1f s = %.3f min (doc 1415.0 s = 23.583 min)' % (
    sum(durs.values()), sum(durs.values()) / 60))
first, last = min(starts.values()), max(ends.values())
span = (last - first).total_seconds()
print('  first leg start -> last leg end = %.1f s = %.3f min (doc 1566.0 s = 26.100 min)' % (span, span / 60))
print('  difference = %.1f s = %.3f min (doc 151.0 s = 2.517 min)' % (span - sum(durs.values()), (span - sum(durs.values())) / 60))
seq = [i for i in sorted(starts) if i in ends]
gaps = [(starts[seq[k + 1]] - ends[seq[k]]).total_seconds() for k in range(len(seq) - 1)]
print('  gaps n=%d median=%.2f min=%.2f max=%.2f sum=%.1f' % (
    len(gaps), statistics.median(gaps), min(gaps), max(gaps), sum(gaps)))

print('\n  meta.*_utc cross-check')
tot_line = tot_meta = 0.0
diffs = {}
for i in sorted(durs):
    mp = None
    for d0 in os.listdir(os.path.join(D, 'legs')):
        if os.path.isdir(os.path.join(D, 'legs', d0)):
            cand = os.path.join(D, 'legs', d0, 'meta.json')
            if os.path.exists(cand):
                try:
                    mm = json.load(open(cand, encoding='utf-8'))
                except Exception:
                    continue
                if str(mm.get('start_utc')) == starts[i].strftime('%Y-%m-%dT%H:%M:%SZ'):
                    mp = mm
                    break
    if mp is None:
        continue
    a = datetime.strptime(mp['start_utc'], '%Y-%m-%dT%H:%M:%SZ')
    b = datetime.strptime(mp['end_utc'], '%Y-%m-%dT%H:%M:%SZ')
    d = (b - a).total_seconds()
    tot_meta += d
    tot_line += durs[i]
    diffs[durs[i] - d] = diffs.get(durs[i] - d, 0) + 1
print('  per-leg diff histogram (leg-boundary minus meta) = %s' % diffs)
print('  meta sum = %.1f s ; leg-boundary sum = %.1f s ; diff = %.1f s (doc 1409.0 / 1415.0 / 6.0)' % (
    tot_meta, tot_line, tot_line - tot_meta))

print('\n=== §2.1 note: pooled last8/first8 and leg-mean ===')
CELLS = {('C', 1): [1, 4], ('F', 1): [2, 3], ('C', 2): [2, 3], ('F', 2): [1, 4]}
TIMED = lambda b: b >= 4


def windows(arm, rnd, i):
    by = {}
    for line in open(os.path.join(D, 'legs', 'soak-json-pipeline-%s-r%d-%d' % (arm, rnd, i), 'soak', 'raw.jsonl'),
                     encoding='utf-8'):
        r = json.loads(line)
        if not TIMED(r['block']):
            continue
        by.setdefault(r['worker'], []).append(r)
    f = l = 0
    for w, rs in by.items():
        rs.sort(key=lambda r: (r['block'], r['offset']))
        f += sum(r['duration_ns'] for r in rs[:80])
        l += sum(r['duration_ns'] for r in rs[320:])
    return f, l


print('  (window = first80/last80 per client; the "last8/first8 blocks" variant needs block-level windows)')
tot_f = tot_l = 0
per_leg = []
for (arm, rnd), idxs in CELLS.items():
    for i in idxs:
        f, l = windows(arm, rnd, i)
        per_leg.append(l / f)
        tot_f += f
        tot_l += l
print('  pooled per-request last/first (inverse of E1) = %.6f' % (tot_l / tot_f))
print('  leg mean = %.6f  sd = %.6f  (doc 1.0168 +- 0.0965 for the block variant)' % (
    statistics.fmean(per_leg), statistics.stdev(per_leg)))

# block-level last8/first8
print('\n  block-level first8/last8 (doc: pooled 1.0126, leg mean 1.0168 sd 0.0965)')
pooled_f = pooled_l = 0.0
legvals = []
for (arm, rnd), idxs in CELLS.items():
    for i in idxs:
        s = json.load(open(os.path.join(D, 'legs', 'soak-json-pipeline-%s-r%d-%d' % (arm, rnd, i), 'soak',
                                        'summary.json'), encoding='utf-8'))
        tb = [b for b in s['blocks'] if not b['warmup']]
        first8 = statistics.fmean(b['throughput_qps'] for b in tb[:8])
        last8 = statistics.fmean(b['throughput_qps'] for b in tb[-8:])
        # normalise per leg by its own mean
        legmean = statistics.fmean(b['throughput_qps'] for b in tb)
        legvals.append((last8 / legmean) / (first8 / legmean))
        pooled_f += first8
        pooled_l += last8
print('  leg-mean of normalised last8/first8 = %.6f sd=%.6f' % (statistics.fmean(legvals), statistics.stdev(legvals)))
# pooled normalised: sum last8 / sum first8 across legs (equal leg weight after normalising)
print('  NOTE: pooled variant needs normalisation convention; see report')
