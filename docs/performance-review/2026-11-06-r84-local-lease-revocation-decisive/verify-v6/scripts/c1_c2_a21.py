#!/usr/bin/env python3
"""C1: A21 = ordered literal list equality; 3 closures = filtered subsequence of reason_priority.
     Verify all 7 NP-ID lists have 0 exceptions.
C2: permutation mutations — v6 must go 6/6 False; v5 must stay 4/6 True on the same inputs.
Also: whole-tree sweep for any OTHER place that defines ordering."""
import sys, json, copy
sys.path.insert(0, 'scripts')
from v6merge import build, flatten
from asrt import run_assertions

BASE = '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json'
V5 = '/private/tmp/r84-spec/r84-criteria-delta-v5.md'
V6 = '/private/tmp/r84-spec/r84-criteria-delta-v6.md'

R5, ops5, plan5, blocks5 = build(V5, BASE, verbose=False)
R6, ops6, plan6, blocks6 = build(V6, BASE, verbose=False)
R83 = json.load(open(BASE, encoding='utf-8'))
THR = blocks6[4]['thresholds']           # appendix-C thresholds block (legal source)
THR5 = blocks5[4]['thresholds']

print('=== thresholds block identical v5 vs v6: %s (n=%d) ===' % (THR == THR5, len(THR)))
print('=== merged thresholds == appendix-C block: v5=%s v6=%s ===' % (
    R5['performance']['thresholds'] == THR5, R6['performance']['thresholds'] == THR))

print('\n=== H1: 24 assertions on both trees ===')
for tag, tree, ops, plan, thr in (('v5', R5, ops5, plan5, THR5), ('v6', R6, ops6, plan6, THR)):
    res = run_assertions(tree, R83, thr, ops, plan['post_merge_assertions'], verbose=True)
    bad = [k for k, v in res.items() if not v]
    print('  [%s] %d/%d True  failures=%s' % (tag, sum(res.values()), len(res), bad))

print('\n=== C1: the 7 NP-ID lists vs reason_priority filtered subsequence ===')
sv = R6['performance']['statistics_v84']
prio = sv['reason_priority']
def sub(ids):
    return [x for x in prio if x in ids]
lists = {
    'statistics_v84.reason_priority': prio,
    'gate_reason_closure.concurrency_x1': sv['gate_reason_closure']['concurrency_x1'],
    'gate_reason_closure.non_inferiority_latency': sv['gate_reason_closure']['non_inferiority_latency'],
    'gate_reason_closure.soak': sv['gate_reason_closure']['soak'],
    'gates.concurrency_x1.not_proven_reasons': R6['performance']['gates']['concurrency_x1']['not_proven_reasons'],
    'gates.soak.not_proven_reasons': R6['performance']['gates']['soak']['not_proven_reasons'],
    'gates.non_inferiority_latency.not_proven_reasons': R6['performance']['gates']['non_inferiority_latency']['not_proven_reasons'],
}
exceptions = 0
for name, lst in lists.items():
    if name.endswith('reason_priority'):
        ok = lst == ['NP-REPORTING','NP-VOID','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-EFFICACY']
        print('  %-52s = literal priority  ok=%s' % (name, ok))
    else:
        ok = lst == sub(set(lst))
        exceptions += (0 if ok else 1)
        print('  %-52s = filtered subseq  ok=%s  (%s)' % (name, ok, lst))
print('  exceptions: %d (required 0)' % exceptions)

print('\n=== C1b: whole-tree sweep for any OTHER ordering definition ===')
f6 = flatten(R6)
cands = []
for p, (kind, v) in f6.items():
    if kind != 'str':
        continue
    if ('priority.index' in v or 'priority_order' in v or '优先序' in v
            or 'reason_priority' in v or 'priority' == p.split('.')[-1]):
        cands.append(p)
for p in sorted(cands):
    print('  %s' % p)
print('  (total %d text leaves mention ordering/priority)' % len(cands))

print('\n=== C2: permutation mutations on A21 ===')
MUTS = {
    'swap NP-TAIL <-> NP-EFFICACY (tail pair)': lambda r: r['performance']['statistics_v84']['reason_priority'].__setitem__(
        slice(None), ['NP-REPORTING','NP-VOID','NP-INSTRUMENT','NP-NOT-RUN','NP-EFFICACY','NP-TAIL']),
    'swap NP-VOID <-> NP-INSTRUMENT': lambda r: r['performance']['statistics_v84'].__setitem__(
        'reason_priority', ['NP-REPORTING','NP-INSTRUMENT','NP-VOID','NP-NOT-RUN','NP-TAIL','NP-EFFICACY']),
    'swap NP-REPORTING <-> NP-EFFICACY (ends)': lambda r: r['performance']['statistics_v84'].__setitem__(
        'reason_priority', ['NP-EFFICACY','NP-VOID','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL','NP-REPORTING']),
    'move NP-NOT-RUN to front': lambda r: r['performance']['statistics_v84'].__setitem__(
        'reason_priority', ['NP-NOT-RUN','NP-REPORTING','NP-VOID','NP-INSTRUMENT','NP-TAIL','NP-EFFICACY']),
    'reverse whole list': lambda r: r['performance']['statistics_v84'].__setitem__(
        'reason_priority', ['NP-EFFICACY','NP-TAIL','NP-NOT-RUN','NP-INSTRUMENT','NP-VOID','NP-REPORTING']),
    'swap NP-EFFICACY <-> NP-NOT-RUN': lambda r: r['performance']['statistics_v84'].__setitem__(
        'reason_priority', ['NP-REPORTING','NP-VOID','NP-INSTRUMENT','NP-EFFICACY','NP-TAIL','NP-NOT-RUN']),
}

def a21(tree, plan, thr, ops, r83):
    res = run_assertions(tree, r83, thr, ops, plan['post_merge_assertions'], verbose=False)
    return res['A21']

print('  baseline A21: v6=%s  v5=%s' % (a21(R6,plan6,THR,ops6,R83), a21(R5,plan5,THR5,ops5,R83)))
v6_t, v5_t = 0, 0
for name, mut in MUTS.items():
    t6 = copy.deepcopy(R6); mut(t6)
    t5 = copy.deepcopy(R5); mut(t5)
    r6 = a21(t6, plan6, THR, ops6, R83)
    r5 = a21(t5, plan5, THR5, ops5, R83)
    v6_t += (0 if r6 else 1)
    v5_t += (1 if r5 else 0)
    print('  %-46s v6 A21=%-5s  v5 A21=%-5s' % (name, r6, r5))
print('  => v6 flipped to False: %d/6 (required 6/6)' % v6_t)
print('  => v5 still True      : %d/6 (required 4/6)' % v5_t)
