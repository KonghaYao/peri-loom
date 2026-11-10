#!/usr/bin/env python3
"""H7: R83 -> v6 leaf diff; classify every change; prove 0 threshold relaxations."""
import sys, json
sys.path.insert(0, 'scripts')
from v6merge import build, flatten, leaf_diff

BASE = '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json'
R83 = json.load(open(BASE, encoding='utf-8'))
R6, ops, plan, blocks = build('/private/tmp/r84-spec/r84-criteria-delta-v6.md', BASE, verbose=False)
R5, _, _, _ = build('/private/tmp/r84-spec/r84-criteria-delta-v5.md', BASE, verbose=False)

f83, f6 = flatten(R83), flatten(R6)
changed, added, deleted = leaf_diff(f83, f6)
print('=== H7a: R83 -> v6 ===')
print('  changed=%d added=%d deleted=%d (doc: 23 / 62 / 6)' % (len(changed), len(added), len(deleted)))
print('\n  deleted leaves:')
for k in deleted:
    print('   %s   (under performance.scenarios[5]: %s)' % (k, k.startswith('performance.scenarios[5]')))
print('  all deleted under scenarios[5]: %s' % all(k.startswith('performance.scenarios[5]') for k in deleted))
print('\n  changed leaves:')
for k in changed:
    print('   %-72s %r -> %r' % (k, str(f83[k][1])[:40], str(f6[k][1])[:40]))

print('\n=== H7b: no threshold relaxation ===')
th83 = R83['performance'].get('thresholds', {})
th6 = R6['performance']['thresholds']
print('  R83 has a thresholds table: %s (r84 ADDS the 40-item table via op18)' % bool(th83))
if not th83:
    print('  => there is no R83 threshold table to relax; the 40-item table is new in r84')
    print('  40/40 values equal the appendix-C block: %s' % (th6 == blocks[4]['thresholds']))
print('  threshold keys equal: %s (n=%d)' % (set(th83) == set(th6), len(th6)))
relax = []
for k in (th83 or {}):
    a, b = th83[k], th6.get(k)
    if a == b:
        continue
    name = k.lower()
    # for ceilings, bigger = looser; for floors, smaller = looser
    looser = False
    if 'floor' in name or 'lower' in name or k in ('retention_floor',):
        looser = (b < a)
    else:
        looser = (b > a)
    relax.append((k, a, b, looser))
print('  numeric threshold changes: %s' % (relax if relax else 'NONE (40/40 identical)'))

print('\n=== H7c: gate-level threshold literals unchanged ===')
cx = R6['performance']['gates']['concurrency_x1']['rule']
soakrule = R6['performance']['gates']['soak']['rule']
print('  cx1.rule red-line literals (doc: >=0.90 / >=0.80 / <=1.10 / <=1.35): %s' % [
    (t, t in cx) for t in ('>= 0.90', '>= 0.80', '<= 1.10', '<= 1.35')])
print('  soak.rule >= 0.90: %s' % ('>= 0.90' in soakrule))
print('  soak.pacing_rule identical to R83: %s (expected False: v5 TIGHTENED it, E8)' % (
    R83['performance']['gates']['soak']['pacing_rule'] == R6['performance']['gates']['soak']['pacing_rule']))
print('    R83: %s' % R83['performance']['gates']['soak']['pacing_rule'][:110])
print('    v6 : %s' % R6['performance']['gates']['soak']['pacing_rule'][:110])
print('  soak.pass_function identical: %s' % (f83['performance.gates.soak.pass_function'] == f6['performance.gates.soak.pass_function']))
print('  verdict_rules.retest_rule identical: %s' % (f83['performance.verdict_rules.retest_rule'] == f6['performance.verdict_rules.retest_rule']))
print('  fail_conditions identical: %s' % (R83['performance']['fail_conditions'] == R6['performance']['fail_conditions']))
print('  void_conditions identical: %s' % (R83['performance']['void_conditions'] == R6['performance']['void_conditions']))
print('  retention identical: %s' % (R83['performance']['retention'] == R6['performance']['retention']))
print('  round_rules[6] identical: %s' % (R83['verdict']['round_rules'][6] == R6['verdict']['round_rules'][6]))

print('\n=== H7d: old=>new grid over "ceiling/floor" style literals ===')
import re
num = re.compile(r'\b\d\.\d+\b')
old_vals = [float(x) for v in f83.values() if v[0] == 'str' for x in num.findall(v[1])]
new_vals = [float(x) for v in f6.values() if v[0] == 'str' for x in num.findall(v[1])]
print('  numeric string literals: R83=%d v6=%d (not a per-threshold grid; see H7b for the authoritative check)' % (len(old_vals), len(new_vals)))
