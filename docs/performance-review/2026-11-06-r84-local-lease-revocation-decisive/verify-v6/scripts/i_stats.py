#!/usr/bin/env python3
"""Independent recomputation, part 2: variance/MDE, CVs, bootstrap CI, G7 legacy, R-10, cost."""
import json
import os
import math
import random
import statistics

D = '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive'
CELLS = {('C', 1): [1, 4], ('F', 1): [2, 3], ('C', 2): [2, 3], ('F', 2): [1, 4]}
TIMED = lambda b: b >= 4


def leg(arm, rnd, i, kind='soak'):
    base = os.path.join(D, 'legs', '%s-json-pipeline-%s-r%d-%d' % (kind, arm, rnd, i))
    return base


def smoke_summary(arm, rnd, i):
    return json.load(open(os.path.join(leg(arm, rnd, i), 'soak', 'summary.json'), encoding='utf-8'))


def leg_tp(arm, rnd, i):
    s = smoke_summary(arm, rnd, i)
    req = sum(b['requests'] for b in s['blocks'] if not b['warmup'])
    wall = sum(b['wall_ms'] for b in s['blocks'] if not b['warmup'])
    return req / (wall / 1000.0)


def pct(xs, q):
    xs = sorted(xs)
    n = len(xs)
    pos = (n - 1) * q
    lo = int(pos); hi = min(lo + 1, n - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


print('=== §2.4 sigma_leg: cell residual (df=4) from log block-wall tp ===')
logs = {}
for (arm, rnd), idxs in CELLS.items():
    for i in idxs:
        logs[(arm, rnd, i)] = math.log(leg_tp(arm, rnd, i))
cellmean = {}
for cell in CELLS:
    vs = [logs[(cell[0], cell[1], i)] for i in CELLS[cell]]
    cellmean[cell] = statistics.fmean(vs)
sse_cell = sum((v - cellmean[(k[0], k[1])]) ** 2 for k, v in logs.items())
sigma_cell = math.sqrt(sse_cell / 4)
print('  SSE(cell residual)=%.8f  sigma=%.6f = %.4f%%' % (sse_cell, sigma_cell, 100 * sigma_cell))
se4 = sigma_cell * math.sqrt(2 / 4)
print('  SE(4 legs) = sigma*sqrt(2/4) = %.6f = %.4f%%' % (se4, 100 * se4))
print('  MDE(2.8xSE) = %.6f = %.4f%%' % (2.8 * se4, 100 * 2.8 * se4))

print('\n=== §2.4/§E5 additive model (mu + arm + round, df=5) ===')
mu = statistics.fmean(logs.values())
arms = {}
rnds = {}
for (arm, rnd, i), v in logs.items():
    arms.setdefault(arm, []).append(v)
    rnds.setdefault(rnd, []).append(v)
a_eff = {a: statistics.fmean(v) - mu for a, v in arms.items()}
b_eff = {r: statistics.fmean(v) - mu for r, v in rnds.items()}
sse_add = sum((v - (mu + a_eff[k[0]] + b_eff[k[1]])) ** 2 for k, v in logs.items())
print('  SSE(additive) = %.8f (doc 0.026416)' % sse_add)
print('  sqrt(SSE/5)   = %.6f = %.4f%% (doc 7.2685%%)' % (math.sqrt(sse_add / 5), 100 * math.sqrt(sse_add / 5)))

print('\n=== §2.4 per-leg p95 CV (3,200 samples per leg) ===')
p95s = {'C': [], 'F': []}
for (arm, rnd), idxs in CELLS.items():
    for i in idxs:
        xs = []
        for line in open(os.path.join(leg(arm, rnd, i), 'soak', 'raw.jsonl'), encoding='utf-8'):
            r = json.loads(line)
            if TIMED(r['block']):
                xs.append(r['duration_ns'])
        p95s[arm].append(pct(xs, 0.95))
for arm in ('C', 'F'):
    m = statistics.fmean(p95s[arm]); s = statistics.stdev(p95s[arm])
    print('  %s: n=%d mean=%.1f sd=%.1f  CV=%.4f%% (doc %s)' % (arm, len(p95s[arm]), m, s, 100 * s / m,
          '5.44%' if arm == 'C' else '11.34%'))

print('\n=== §2.4 r(tp, decay) and bootstrap CI (n=8, seed 20261108, 20k) ===')
tp = {k: leg_tp(*k) for k in logs}
dec = {}
for (arm, rnd, i) in logs:
    f = l = 0
    by = {}
    for line in open(os.path.join(leg(arm, rnd, i), 'soak', 'raw.jsonl'), encoding='utf-8'):
        r = json.loads(line)
        if not TIMED(r['block']):
            continue
        by.setdefault(r['worker'], []).append(r)
    for w, rs in by.items():
        rs.sort(key=lambda r: (r['block'], r['offset']))
        f += sum(r['duration_ns'] for r in rs[:80])
        l += sum(r['duration_ns'] for r in rs[320:])
    dec[(arm, rnd, i)] = f / l
xs = [tp[k] for k in sorted(logs)]
ys = [dec[k] for k in sorted(logs)]
r = statistics.correlation(xs, ys)
print('  r = %.6f (doc -0.0936)' % r)


def pearson(a, b):
    return statistics.correlation(a, b)


rng = random.Random(20261108)
boot = []
n = len(xs)
for _ in range(20000):
    idx = [rng.randrange(n) for _ in range(n)]
    boot.append(pearson([xs[i] for i in idx], [ys[i] for i in idx]))
boot.sort()
print('  bootstrap 95%% CI = [%.4f, %.4f]  (doc [-0.800, 0.835])' % (boot[500], boot[19499]))

print('\n=== §2.4 B1 per-leg CV (8 legs x 20 samples) ===')
b1 = {}
for (arm, rnd), idxs in CELLS.items():
    for i in idxs:
        rows = [json.loads(l) for l in open(os.path.join(leg(arm, rnd, i, 'b1'), 'raw.jsonl'), encoding='utf-8')]
        timed = [r['duration_ms'] for r in rows if r.get('phase') == 'timed']
        b1[(arm, rnd, i)] = timed
        assert len(timed) == 20, (arm, rnd, i, len(timed))
for name, fn in (('p50', lambda v: pct(v, 0.50)), ('p75', lambda v: pct(v, 0.75)),
                 ('tm10', lambda v: statistics.fmean(sorted(v)[2:-2]))):
    vals = [fn(v) for v in b1.values()]
    m = statistics.fmean(vals); s = statistics.stdev(vals)
    print('  %-4s mean=%.4f sd=%.4f CV=%.4f%%' % (name, m, s, 100 * s / m))

print('\n=== §2.6 B1 r2 tm10 ratio + cluster bootstrap CI (2000, seed 20261108) ===')
def tm10(v):
    sv = sorted(v)
    k = math.floor(0.10 * len(sv))
    return statistics.fmean(sv[k:len(sv) - k])
C = [b1[('C', 2, 2)], b1[('C', 2, 3)]]
F = [b1[('F', 2, 1)], b1[('F', 2, 4)]]
r2 = tm10([x for leg in F for x in leg]) / tm10([x for leg in C for x in leg])
print('  point estimate = %.6f (doc 1.0944 / task 1.094390)' % r2)
rng = random.Random(20261108)
bs = []
for _ in range(2000):
    cs = [x for leg in C for x in rng.choices(leg, k=len(leg))]
    fs = [x for leg in F for x in rng.choices(leg, k=len(leg))]
    bs.append(tm10(fs) / tm10(cs))
bs.sort()
print('  bootstrap 95%% CI = [%.4f, %.4f] (doc [0.8834, 1.3255])' % (bs[50], bs[1949]))
# r1
C1 = [b1[('C', 1, 1)], b1[('C', 1, 4)]]
F1 = [b1[('F', 1, 2)], b1[('F', 1, 3)]]
r1 = tm10([x for leg in F1 for x in leg]) / tm10([x for leg in C1 for x in leg])
print('  r1 point = %.4f (doc 0.9183)' % r1)

print('\n=== §10 G7 legacy: X1 ladder c8 pooled qps (qps = n/ sum(elapsed)) ===')
for rnd in (1, 2):
    out = {}
    for arm in ('C', 'F'):
        n = 0; el = 0.0
        samples = []
        for i in CELLS[(arm, rnd)]:
            rows = [json.loads(l) for l in open(os.path.join(leg(arm, rnd, i, 'x1'), 'raw.jsonl'), encoding='utf-8')]
            for r in rows:
                if r.get('concurrency') == 8:
                    n += 1
                    el += r['duration_ms']
                    samples.append(r['duration_ms'])
        out[arm] = (n / (el / 1000.0), pct(samples, 0.95))
    print('  r%d  C qps=%.4f p95=%.4f | F qps=%.4f p95=%.4f | F/C qps=%.4f p95=%.4f' %
          (rnd, out['C'][0], out['C'][1], out['F'][0], out['F'][1],
           out['F'][0] / out['C'][0], out['F'][1] / out['C'][1]))
print('  doc: qps 0.8302 / 1.5000 ; p95 0.7573 / 0.6877')
