#!/usr/bin/env python3
"""H8: 72 real legs — launcher_stop three fields + terminal_proof_written all None."""
import json, os
from collections import Counter

D = '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive'
legs = sorted(d for d in os.listdir(os.path.join(D, 'legs')) if os.path.isdir(os.path.join(D, 'legs', d)))
print('leg dirs: %d' % len(legs))
c = Counter()
bad = []
with_stopobj = 0
for d in legs:
    mp = os.path.join(D, 'legs', d, 'meta.json')
    if not os.path.exists(mp):
        continue
    m = json.load(open(mp, encoding='utf-8'))
    ls = m.get('launcher_stop')
    if isinstance(ls, dict):
        with_stopobj += 1
        key = (ls.get('status'), ls.get('terminal_proof_written'), ls.get('unresolved_operations'))
    else:
        key = ('<no-launcher_stop-object>', None, None)
    c[key] += 1
    t = m.get('terminal_proof_written', '<absent>')
    c[('terminal_proof_written@meta', t)] += 1
print('  launcher_stop object present in %d/%d legs' % (with_stopobj, len(legs)))
for k, v in sorted(c.items(), key=lambda x: str(x[0])):
    print('   %-70s %d' % (str(k), v))
print('  launcher-stop.json files under legs/: %d' % sum(
    1 for root, dirs, files in os.walk(os.path.join(D, 'legs')) if 'launcher-stop.json' in files))
# seats/permits
seats = permits = unknown = 0
for d in legs:
    mp = os.path.join(D, 'legs', d, 'meta.json')
    if not os.path.exists(mp):
        continue
    m = json.load(open(mp, encoding='utf-8'))
    ma = m.get('metrics_after', {}).get('body', m.get('metrics_after', {}))
    if isinstance(ma, dict):
        s = ma.get('session_seats', ma.get('sessions', {}).get('session_seats') if isinstance(ma.get('sessions'), dict) else None)
        p = ma.get('active_permits', ma.get('sessions', {}).get('active_permits') if isinstance(ma.get('sessions'), dict) else None)
        u = ma.get('unknown_held_permits')
        seats += (s == 0); permits += (p == 0); unknown += (u == 0)
print('  metrics_after session_seats==0: %d ; active_permits==0: %d ; unknown_held_permits==0: %d' % (seats, permits, unknown))
