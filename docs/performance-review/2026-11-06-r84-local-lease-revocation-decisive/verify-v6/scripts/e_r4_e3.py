#!/usr/bin/env python3
"""E1/E2: reproduce E3 four cells with the '2 legs x 3 blocks' reading declared in v6 §1.2;
reproduce 0.8902/0.8977 with the '4 legs x 12 blocks' reading and show it does NOT match §2.1.
Also recompute E1/E2 to cross-check the table."""
import json, os, statistics

D = '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive'
CELLS = {('C', 1): [1, 4], ('F', 1): [2, 3], ('C', 2): [2, 3], ('F', 2): [1, 4]}


def load(arm, rnd, idx):
    p = os.path.join(D, 'legs', 'soak-json-pipeline-%s-r%d-%d' % (arm, rnd, idx), 'soak', 'summary.json')
    return json.load(open(p, encoding='utf-8'))


def timed_blocks(d):
    return [b for b in d['blocks'] if not b['warmup']]


def e3_blocks(d, idxs):
    tb = timed_blocks(d)
    return [tb[i]['throughput_qps'] for i in idxs]


print('=== E1: parse the reading FROM the v6 §1.2 comment text (not hardcoded) ===')
import re
s = open('/private/tmp/r84-spec/r84-criteria-delta-v6.md', encoding='utf-8').read()
seg = s[s.index('# E3 = mean'):s.index('若误读成')]
print('  text: %s' % ' '.join(seg.split())[:400])
m = re.search(r'跨\s*(\d+)\s*腿\s*(\d+)\s*块', seg)
legs_n, blocks_n = int(m.group(1)), int(m.group(2))
print('  parsed: legs=%d blocks=%d' % (legs_n, blocks_n))
m2 = re.search(r'前 3 块 = ([\d,]+)、后 3 块 = ([\d,]+)', seg)
front = [int(x) for x in m2.group(1).split(',')]
back = [int(x) for x in m2.group(2).split(',')]
print('  parsed front blocks=%s back blocks=%s' % (front, back))
print('  note: block index in summary.json is 0-based over ALL blocks (0..19);')
print('        "block 4..19" in the comment = the 16 timed blocks (0-based indices 0..15 of timed).')

# map: comment block numbers 4..19 are global 0-based block ids; timed = blocks with warmup False
print('\n=== E1b: verify timed block ids are exactly 4..19 ===')
d0 = load('C', 1, 1)
all_ids = [b['block'] for b in d0['blocks']]
timed_ids = [b['block'] for b in d0['blocks'] if not b['warmup']]
print('  all block ids: %s..%s (n=%d)' % (all_ids[0], all_ids[-1], len(all_ids)))
print('  timed block ids: %s (n=%d)' % (timed_ids, len(timed_ids)))
tb = timed_blocks(d0)
# find the timed-array indices for global ids in `front`/`back`
gid = [b['block'] for b in tb]
fi = [gid.index(g) for g in front]
bi = [gid.index(g) for g in back]
print('  timed-array indices: front=%s back=%s' % (fi, bi))

print('\n=== E1c: 2 legs x 3 blocks per cell (v6 comment reading) ===')
e3 = {}
for (arm, rnd), legs in sorted(CELLS.items()):
    first, last = [], []
    for idx in legs:
        d = load(arm, rnd, idx)
        first += e3_blocks(d, fi)
        last += e3_blocks(d, bi)
    v = (sum(last) / len(last)) / (sum(first) / len(first))
    e3[(arm, rnd)] = v
    print('  %s-r%d (legs %s): first n=%d mean=%.4f  last n=%d mean=%.4f  E3=%.6f' %
          (arm, rnd, legs, len(first), sum(first) / len(first), len(last), sum(last) / len(last), v))
print('  rounded: %s' % ['%.4f' % e3[k] for k in sorted(e3)])
TARGET = {('C', 1): 0.8675, ('F', 1): 0.8913, ('C', 2): 0.9124, ('F', 2): 0.9048}
print('  target : %s' % ['%.4f' % TARGET[k] for k in sorted(TARGET)])
print('  ALL MATCH: %s' % all(abs(e3[k] - TARGET[k]) < 5e-5 for k in TARGET))

print('\n=== E2: 4 legs x 12 blocks per ARM (the r84 design reading) ===')
e3_arm = {}
for arm in ('C', 'F'):
    first, last = [], []
    for rnd in (1, 2):
        for idx in CELLS[(arm, rnd)]:
            d = load(arm, rnd, idx)
            first += e3_blocks(d, fi)
            last += e3_blocks(d, bi)
    v = (sum(last) / len(last)) / (sum(first) / len(first))
    e3_arm[arm] = v
    print('  %s (4 legs): first n=%d mean=%.4f  last n=%d mean=%.4f  E3=%.6f -> %.4f' %
          (arm, len(first), sum(first) / len(first), len(last), sum(last) / len(last), v, v))
print('  rounded: %s' % {k: round(v, 4) for k, v in e3_arm.items()})
print('  expected per R4 report: {C: 0.8902, F: 0.8977}')

print('\n=== E2b: do those 4-leg values appear in §2.1? ===')
tbl = s[s.index('### 2.1 soak'):s.index('### 2.2')]
for arm, v in e3_arm.items():
    tgt = '%.4f' % v
    print('  %s arm 4-leg E3 = %s   appears in §2.1 table: %s' % (arm, tgt, tgt in tbl))
print('  §2.1 E3 column values: 0.8675 / 0.8913 / 0.9124 / 0.9048')

print('\n=== E3: cross-check E1 / E2 from the same legs ===')
def windows(d):
    w = d['window']
    return w
d = load('C', 1, 1)
print('  window keys: %s' % (list(d['window'].keys()) if isinstance(d.get('window'), dict) else type(d.get('window'))))
print('  timed keys: %s' % (list(d['timed'].keys())[:12] if isinstance(d.get('timed'), dict) else type(d.get('timed'))))
