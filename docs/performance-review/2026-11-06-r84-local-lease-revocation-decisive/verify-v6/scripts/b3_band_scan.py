#!/usr/bin/env python3
"""B3: scan the merged tree's executable leaves for any residual OLD-band text.
B4: check the CC-6 hash pin (block_bytes / block_sha256 / per-item normalized_sha256)."""
import sys, json, re, hashlib
sys.path.insert(0, 'scripts')
from v6merge import build, flatten

BASE = '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json'
V5 = '/private/tmp/r84-spec/r84-criteria-delta-v5.md'
V6 = '/private/tmp/r84-spec/r84-criteria-delta-v6.md'

PATTERNS = [
    '1.20,1.50', '1.20, 1.50', '1.20，1.50',
    '(1.20,1.50]', '(1.20, 1.50]', '（1.20,1.50]',
    '1.20 < 比', '1.20 <　比',
]
print('=== B3: residual old-band scan on merged trees ===')
for tag, path in (('v5', V5), ('v6', V6)):
    root, ops, plan, blocks = build(path, BASE, verbose=False)
    leaves = flatten(root)
    hits = {}
    for p, (kind, val) in leaves.items():
        if kind != 'str':
            continue
        for pat in PATTERNS:
            if pat in val:
                hits.setdefault(p, []).append(pat)
    print('\n  [%s] leaves with old-band patterns: %d' % (tag, len(hits)))
    for p in sorted(hits):
        print('    %s  -> %s' % (p, hits[p]))
        print('       text: %s' % leaves[p][1][:200])

print('\n=== B3b: which paths in v6 contain "NOT_PROVEN(NP-TAIL)" / NP-TAIL definitions ===')
root6, _, _, _ = build(V6, BASE, verbose=False)
f6 = flatten(root6)
for p in sorted(f6):
    k, v = f6[p]
    if k == 'str' and 'NP-TAIL' in v:
        print('  %s' % p)

print('\n=== B4: CC-6 hash pin ===')
cc = root6['performance']['conclusion_ceiling_display']
print('  keys: %s' % list(cc.keys()))
print('  block_bytes = %s' % cc.get('block_bytes'))
print('  block_sha256 = %s' % cc.get('block_sha256'))
items = cc.get('items') or cc.get('checks')
if items:
    print('  items=%d' % len(items))
    for it in items:
        print('    %s  %s  bytes=%s sha=%s' % (it.get('id'), '', it.get('normalized_bytes'), it.get('normalized_sha256')))
# recompute block sha256 from joined item texts if possible
for key in ('block', 'text', 'body'):
    if key in cc:
        b = cc[key]
        print('  found raw block key %r len=%d' % (key, len(b.encode())))

# compare v5 CC block
root5, _, _, _ = build(V5, BASE, verbose=False)
cc5 = root5['performance']['conclusion_ceiling_display']
print('\n  v5 vs v6 CC block identical: %s' % (
    json.dumps(cc5, ensure_ascii=False, sort_keys=True) == json.dumps(cc, ensure_ascii=False, sort_keys=True)))

print('\n=== B4b: CC-6 text as it appears (the disclosed residual) ===')
for it in items or []:
    if str(it.get('id')) == 'CC-6':
        print('  %s' % json.dumps(it, ensure_ascii=False, indent=2)[:1500])
