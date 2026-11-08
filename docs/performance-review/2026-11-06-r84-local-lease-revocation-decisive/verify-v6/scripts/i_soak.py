#!/usr/bin/env python3
"""Independent recomputation of the r84 document's numeric claims from R83 `legs/**`.

Everything is derived from raw.jsonl (per-request duration_ns) and
soak/summary.json (blocks[].throughput_qps). No value is read from the document.
"""
import json
import os
import statistics
import math

D = '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive'
CELLS = {('C', 1): [1, 4], ('F', 1): [2, 3], ('C', 2): [2, 3], ('F', 2): [1, 4]}
TIMED = lambda blk: blk >= 4      # 4 warmup blocks (0..3), then 16 timed


def leg_dir(arm, rnd, idx, kind='soak'):
    return os.path.join(D, 'legs', '%s-json-pipeline-%s-r%d-%d' % (kind, arm, rnd, idx))


def read_raw(arm, rnd, idx):
    p = os.path.join(leg_dir(arm, rnd, idx), 'soak', 'raw.jsonl')
    rows = []
    with open(p, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def read_summary(arm, rnd, idx):
    return json.load(open(os.path.join(leg_dir(arm, rnd, idx), 'soak', 'summary.json'), encoding='utf-8'))


def windows(rows):
    """first 80 / last 80 TIMED requests per client (worker), 400 timed per client."""
    by_client = {}
    for r in rows:
        if not TIMED(r['block']):
            continue
        by_client.setdefault(r['worker'], []).append(r)
    first = last = 0
    for w, rs in by_client.items():
        rs.sort(key=lambda r: (r['block'], r['offset']))
        assert len(rs) == 400, 'client %s timed=%d' % (w, len(rs))
        first += sum(r['duration_ns'] for r in rs[:80])
        last += sum(r['duration_ns'] for r in rs[320:])
    return first, last


def leg_e1(arm, rnd, idx):
    f, l = windows(read_raw(arm, rnd, idx))
    return f / l


print('=== §2.1 per-leg E1 (8 legs) ===')
legs = {}
for (arm, rnd), idxs in sorted(CELLS.items()):
    for idx in idxs:
        v = leg_e1(arm, rnd, idx)
        legs[(arm, rnd, idx)] = v
        print('  %s-r%d-leg%d  E1=%.6f' % (arm, rnd, idx, v))
vals = list(legs.values())
print('  order C-r1(1,4), F-r1(2,3), C-r2(2,3), F-r2(1,4):')
print('   %s' % ['%.4f' % legs[k] for k in
                 [('C', 1, 1), ('C', 1, 4), ('F', 1, 2), ('F', 1, 3),
                  ('C', 2, 2), ('C', 2, 3), ('F', 2, 1), ('F', 2, 4)]])
print('  doc: 0.8249/0.8731/1.0010/1.0033/1.0011/0.8164/0.9800/0.8526')
mean8 = statistics.fmean(vals)
sd8 = statistics.stdev(vals)
print('  8-leg mean = %.6f (doc 0.919044)   sd = %.6f (doc 0.084667)' % (mean8, sd8))

print('\n=== §2.1 cell E1 (request-pooled over 2 legs) ===')
cell_e1 = {}
for cell, idxs in sorted(CELLS.items()):
    f = l = 0
    for idx in idxs:
        a, b = windows(read_raw(cell[0], cell[1], idx))
        f += a
        l += b
    cell_e1[cell] = f / l
    print('  %s-r%d  E1=%.6f' % (cell[0], cell[1], cell_e1[cell]))
order = [('C', 1), ('F', 1), ('C', 2), ('F', 2)]
print('  doc: 0.849086 / 0.907609 / 1.002099 / 0.910518')
print('  got: %s' % ['%.6f' % cell_e1[k] for k in order])

print('\n=== §2.1 cell E2 (mean of per-leg ratios) ===')
cell_e2 = {}
for cell, idxs in sorted(CELLS.items()):
    rs = [leg_e1(cell[0], cell[1], i) for i in idxs]
    cell_e2[cell] = statistics.fmean(rs)
    print('  %s-r%d  E2=%.6f  (legs %s)' % (cell[0], cell[1], cell_e2[cell], ['%.4f' % x for x in rs]))
print('  doc: 0.8490 / 0.9087 / 1.0022 / 0.9163')

print('\n=== §2.1 merged E1 (4 legs per arm) ===')
for arm in ('C', 'F'):
    f = l = 0
    for rnd in (1, 2):
        for idx in CELLS[(arm, rnd)]:
            a, b = windows(read_raw(arm, rnd, idx))
            f += a
            l += b
    print('  %s merged E1 = %.6f' % (arm, f / l))
print('  doc: F 0.9091 / C 0.9220')

print('\n=== §2.1 attribution ratios ===')
print('  r1  0.907609/0.849086 = %.6f (doc 1.0689)' % (cell_e1[('F', 1)] / cell_e1[('C', 1)]))
print('  r2  0.910518/1.002099 = %.6f (doc 0.9086)' % (cell_e1[('F', 2)] / cell_e1[('C', 2)]))
# merged attribution
fC = lC = fF = lF = 0
for arm, acc in (('C', 'C'), ('F', 'F')):
    pass
merged = {}
for arm in ('C', 'F'):
    f = l = 0
    for rnd in (1, 2):
        for idx in CELLS[(arm, rnd)]:
            a, b = windows(read_raw(arm, rnd, idx))
            f += a
            l += b
    merged[arm] = f / l
print('  merged F/C = %.6f (doc 0.9860)' % (merged['F'] / merged['C']))
