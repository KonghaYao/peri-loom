#!/usr/bin/env python3
"""§2.2 / §2.3 recomputation from R83 x1 legs (block-wall-clock figures)."""
import json, os, statistics, math

D='/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive'
CELLS={('C',1):[1,4],('F',1):[2,3],('C',2):[2,3],('F',2):[1,4]}
TIMED = lambda blk: blk >= 4
def legdir(arm,rnd,idx,kind='soak'):
    return os.path.join(D,'legs','%s-json-pipeline-%s-r%d-%d'%(kind,arm,rnd,idx))
def summ(arm,rnd,idx,kind='soak'):
    return json.load(open(os.path.join(legdir(arm,rnd,idx,kind),'soak','summary.json'),encoding='utf-8'))

def tp_from_blocks(s, warmup=False):
    req=wall=0
    for b in s['blocks']:
        if b.get('warmup', False)==warmup or (not warmup):
            pass
    # explicit filter
    req=sum(b['requests'] for b in s['blocks'] if bool(b.get('warmup'))==warmup)
    wall=sum(b['wall_ms'] for b in s['blocks'] if bool(b.get('warmup'))==warmup)
    return req/(wall/1000.0)

print('=== §2.2 per-round throughput (warmup=false only) ===')
res={}
for (arm,rnd),idxs in sorted(CELLS.items()):
    req=wall=0
    for i in idxs:
        s=summ(arm,rnd,i)
        req+=sum(b['requests'] for b in s['blocks'] if not b['warmup'])
        wall+=sum(b['wall_ms'] for b in s['blocks'] if not b['warmup'])
    res[(arm,rnd)]=req/(wall/1000.0)
    print('  %s-r%d  tp=%.2f qps' % (arm,rnd,res[(arm,rnd)]))
print('  doc: C-r1 1176.06  F-r1 1300.34  C-r2 1164.44  F-r2 1108.49')
print('  r1 F/C = %.4f (doc 1.1057)' % (res[('F',1)]/res[('C',1)]))
print('  r2 F/C = %.4f (doc 0.9519)' % (res[('F',2)]/res[('C',2)]))

print('\n=== §2.2 naive check: counting warmup blocks would break it ===')
for (arm,rnd),idxs in sorted(CELLS.items()):
    req=wall=0
    for i in idxs:
        s=summ(arm,rnd,i)
        req+=sum(b['requests'] for b in s['blocks'])
        wall+=sum(b['wall_ms'] for b in s['blocks'])
    print('  %s-r%d all-20-blocks tp=%.2f' % (arm,rnd,req/(wall/1000.0)))

print('\n=== §2.2 merged 8 legs ===')
# pooled Sum req / Sum wall over both arms both rounds
def pooled(arm):
    req=wall=0
    for rnd in (1,2):
        for i in CELLS[(arm,rnd)]:
            s=summ(arm,rnd,i)
            req+=sum(b['requests'] for b in s['blocks'] if not b['warmup'])
            wall+=sum(b['wall_ms'] for b in s['blocks'] if not b['warmup'])
    return req/(wall/1000.0)
pC,pF=pooled('C'),pooled('F')
print('  pooled C=%.4f F=%.4f  merged F/C = %.6f (doc 1.022693 / 1.02269)' % (pC,pF,pF/pC))
# per-leg tp arithmetic mean ratio
tps={}
for (arm,rnd),idxs in CELLS.items():
    for i in idxs:
        s=summ(arm,rnd,i)
        req=sum(b['requests'] for b in s['blocks'] if not b['warmup'])
        wall=sum(b['wall_ms'] for b in s['blocks'] if not b['warmup'])
        tps[(arm,rnd,i)]=req/(wall/1000.0)
mC=statistics.fmean([v for k,v in tps.items() if k[0]=='C'])
mF=statistics.fmean([v for k,v in tps.items() if k[0]=='F'])
print('  per-leg mean C=%.4f F=%.4f  ratio = %.6f (doc 1.032099 / 1.03210)' % (mC,mF,mF/mC))

print('\n=== §2.3 duty cycle (per-leg pairing) ===')
duties=[]; duties_all=[]
for (arm,rnd),idxs in sorted(CELLS.items()):
    for i in idxs:
        s=summ(arm,rnd,i)
        meta=json.load(open(os.path.join(legdir(arm,rnd,i),'meta.json'),encoding='utf-8'))
        timed_wall=sum(b['wall_ms'] for b in s['blocks'] if not b['warmup'])/1000.0
        all_wall=sum(b['wall_ms'] for b in s['blocks'])/1000.0
        ts=meta.get('timed_seconds') or meta.get('x1',{}).get('timed_seconds')
        duties.append(timed_wall/ts); duties_all.append(all_wall/ts)
        print('  %s-r%d-%d timed_wall=%.3fs all_wall=%.3fs timed_seconds=%.2f duty=%.2f%% all=%.2f%%' %
              (arm,rnd,i,timed_wall,all_wall,ts,100*timed_wall/ts,100*all_wall/ts))
print('  doc duty(timed) 7.82%%-10.15%%   got %.3f%%-%.3f%%' % (100*min(duties),100*max(duties)))
print('  doc duty(all)  10.61%%-12.37%%   got %.3f%%-%.3f%%' % (100*min(duties_all),100*max(duties_all)))

print('\n=== §2.2 per-level qps arithmetic mean (8 legs) 1531/1050/1149/1134 ===')
levels={}
for (arm,rnd),idxs in sorted(CELLS.items()):
    for i in idxs:
        meta=json.load(open(os.path.join(legdir(arm,rnd,i,'x1'),'meta.json'),encoding='utf-8'))
        for lv in meta.get('x1_levels',[]):
            l=lv['level']
            q=lv['harness_line']['qps']
            levels.setdefault(l,[]).append(q)
for l in sorted(levels):
    print('  c%-3d n=%d arithmetic mean qps = %.2f' % (l,len(levels[l]),statistics.fmean(levels[l])))


print('\n=== §2.2 p95 / p99 per round (linear interpolation, pooled per arm-round) ===')
def pct(xs, q):
    xs = sorted(xs); n = len(xs)
    if n == 1: return xs[0]
    pos = (n - 1) * q
    lo = int(pos); hi = min(lo + 1, n - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)

for rnd in (1, 2):
    vals = {}
    for arm in ('C', 'F'):
        xs = []
        for i in CELLS[(arm, rnd)]:
            p = os.path.join(legdir(arm, rnd, i), 'soak', 'raw.jsonl')
            for line in open(p, encoding='utf-8'):
                r = json.loads(line)
                if TIMED(r['block']):
                    xs.append(r['duration_ns'])
        vals[arm] = xs
        print('  %s-r%d n=%d  p95=%.1f ns  p99=%.1f ns' % (arm, rnd, len(xs), pct(xs, 0.95), pct(xs, 0.99)))
    print('  r%d p95 F/C = %.4f (doc %s)' % (rnd, pct(vals['F'],0.95)/pct(vals['C'],0.95), '0.8872' if rnd==1 else '1.0269'))
    print('  r%d p99 F/C = %.4f (doc %s)' % (rnd, pct(vals['F'],0.99)/pct(vals['C'],0.99), '0.9199' if rnd==1 else '1.0536'))
