#!/usr/bin/env python3
"""A0: validate the merge semantics independently.
A1: prove v5->v6 merged-tree leaf diff is exactly the 6 declared leaves."""
import sys, json, hashlib
sys.path.insert(0, 'scripts')
from v6merge import build, flatten, leaf_diff, canon

BASE = '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json'
V5 = '/private/tmp/r84-spec/r84-criteria-delta-v5.md'
V6 = '/private/tmp/r84-spec/r84-criteria-delta-v6.md'

print('=== A0: op inventory (independent replay) ===')
r5, ops5, plan5, blocks5 = build(V5, BASE)
r6, ops6, plan6, blocks6 = build(V6, BASE)

print('  v5 merge_version=%r v6 merge_version=%r' % (plan5.get('merge_version'), plan6.get('merge_version')))
print('  v5 op paths == v6 op paths: %s' % ([o['path'] for o in ops5] == [o['path'] for o in ops6]))
print('  v5 op kinds  == v6 op kinds : %s' % ([o['op'] for o in ops5] == [o['op'] for o in ops6]))
# which ops differ in value?
for i, (a, b) in enumerate(zip(ops5, ops6)):
    if canon(a.get('value')) != canon(b.get('value')) or a.get('op') != b.get('op'):
        print('  op[%d] differs: path=%s' % (i, a.get('path')))

print('\n=== A1: leaf diff v5-merged -> v6-merged ===')
f5, f6 = flatten(r5), flatten(r6)
changed, added, deleted = leaf_diff(f5, f6)
print('changed=%d added=%d deleted=%d' % (len(changed), len(added), len(deleted)))
DECLARED = {
    'performance.gates.concurrency_x1.rule': 'R1 band',
    'performance.gates.concurrency_x1.slow_rate_clause.middle': 'R1 band',
    'performance.statistics_v84.not_proven_reasons.NP-TAIL': 'R1 band',
    'performance.verdict_rules.NOT_PROVEN_triggers[6]': 'R1 band',
    'performance.statistics.sample_count_check': 'R3 typography',
    'performance.statistics_v84.version': 'version self-reference',
}
for k in changed:
    print('  CHANGED %s   [declared: %s]' % (k, DECLARED.get(k, '*** UNDECLARED ***')))
for k in added:
    print('  ADDED   %s' % k)
for k in deleted:
    print('  DELETED %s' % k)
print('not-declared = %s' % [k for k in changed if k not in DECLARED])
print('declared-but-unchanged = %s' % [k for k in DECLARED if k not in changed])

print('\n=== A1b: raw value pairs for the 6 leaves ===')
for k in changed:
    print('--- %s' % k)
    print('  v5: %r' % (f5[k],))
    print('  v6: %r' % (f6[k],))

print('\n=== A0b: total leaf counts ===')
print('  R83 base leaves=%d  v5 leaves=%d  v6 leaves=%d' % (len(flatten(json.load(open(BASE)))), len(f5), len(f6)))

print('\n=== A0c: blocks 1..5 equality (non-op blocks) ===')
for i in range(5):
    same = canon(blocks5[i]) == canon(blocks6[i])
    print('  block%02d identical=%s' % (i+1, same))
    if not same:
        fc, fa, fd = leaf_diff(flatten(blocks5[i]), flatten(blocks6[i]))
        print('     changed=%s added=%s deleted=%s' % (fc, fa, fd))
