#!/usr/bin/env python3
"""F1: THRESHOLDS_JSON provenance is pinned; A03 also compares against an inline 40-item literal.
F2: 6 threshold mutations under (a) honest binding (appendix-C block) and (b) VACUOUS binding
    (THRESHOLDS_JSON := root['performance']['thresholds'], i.e. x == x).
    v6 must be 6/6 False in BOTH; v5 must be 6/6 True under the vacuous binding."""
import sys, json, copy, re
sys.path.insert(0, 'scripts')
from v6merge import build
from asrt import run_assertions, make_globals

BASE = '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json'
V5 = '/private/tmp/r84-spec/r84-criteria-delta-v5.md'
V6 = '/private/tmp/r84-spec/r84-criteria-delta-v6.md'
R83 = json.load(open(BASE, encoding='utf-8'))
R5, ops5, plan5, b5 = build(V5, BASE, verbose=False)
R6, ops6, plan6, b6 = build(V6, BASE, verbose=False)

print('=== F1a: the contract text (v6) ===')
contract = plan6['assertion_eval_contract']
print('  %s' % contract[contract.find('THRESHOLDS_JSON'):contract.find('THRESHOLDS_JSON') + 700])
print('  forbids root: %s' % ('禁止从合并后的 root 取值' in contract))
print('  forbids backfill: %s' % ('从合并树回填' in contract))
print('  names two legal sources: %s / %s' % ('附录 C 的 thresholds 块' in contract, '26 个 op 重放' in contract))

print('\n=== F1b: A03 inline literal ===')
a03 = [a for a in plan6['post_merge_assertions'] if a['id'] == 'A03'][0]['check']
m = re.search(r"== (\{[^}]*\}) and root", a03)
lit = eval(m.group(1), {'__builtins__': {}})
print('  inline literal n=%d' % len(lit))
appc = b6[4]['thresholds']
print('  inline literal == appendix-C thresholds block: %s' % (lit == appc))
print('  inline literal == merged root thresholds     : %s' % (lit == R6['performance']['thresholds']))
print('  A03 still also compares to THRESHOLDS_JSON   : %s' % ('== THRESHOLDS_JSON' in a03))
print('  v5 A03: %s' % [a for a in plan5['post_merge_assertions'] if a['id'] == 'A03'][0]['check'][:120])

MUTS = {
    'x1_ci_lower 0.80 -> 0.79': ('x1_ci_lower', 0.79),
    'x1_throughput_floor 0.90 -> 0.89': ('x1_throughput_floor', 0.89),
    'x1_p95_ci_upper 1.35 -> 1.40': ('x1_p95_ci_upper', 1.40),
    'b1_p50_hard_fail 1.30 -> 1.25': ('b1_p50_hard_fail', 1.25),
    'retention_band 0.10 -> 0.12': ('retention_band', 0.12),
    'soak_decay_floor 0.90 -> 0.88': ('soak_decay_floor', 0.88),
}

def a03_with(tree, plan, thr_binding, ops):
    res = run_assertions(tree, R83, thr_binding, ops, plan['post_merge_assertions'], verbose=False)
    return res['A03']

print('\n=== F2: 6 threshold mutations ===')
print('  -- honest binding (THRESHOLDS_JSON := appendix-C block) --')
h6 = h5 = 0
for name, (k, v) in MUTS.items():
    t6 = copy.deepcopy(R6); t6['performance']['thresholds'][k] = v
    t5 = copy.deepcopy(R5); t5['performance']['thresholds'][k] = v
    r6 = a03_with(t6, plan6, b6[4]['thresholds'], ops6)
    r5 = a03_with(t5, plan5, b5[4]['thresholds'], ops5)
    h6 += (0 if r6 else 1); h5 += (0 if r5 else 1)
    print('   %-34s v6=%-5s v5=%-5s' % (name, r6, r5))
print('   honest: v6 %d/6 False, v5 %d/6 False' % (h6, h5))

print('\n  -- VACUOUS binding (THRESHOLDS_JSON := root[performance][thresholds]) --')
v6n = v5n = 0
for name, (k, v) in MUTS.items():
    t6 = copy.deepcopy(R6); t6['performance']['thresholds'][k] = v
    t5 = copy.deepcopy(R5); t5['performance']['thresholds'][k] = v
    r6 = a03_with(t6, plan6, t6['performance']['thresholds'], ops6)
    r5 = a03_with(t5, plan5, t5['performance']['thresholds'], ops5)
    v6n += (0 if r6 else 1); v5n += (1 if r5 else 0)
    print('   %-34s v6=%-5s v5=%-5s' % (name, r6, r5))
print('   vacuous: v6 flipped False %d/6 (required 6/6), v5 still True %d/6 (required 6/6)' % (v6n, v5n))
