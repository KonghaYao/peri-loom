#!/usr/bin/env python3
"""H3: independent implementation of the R83 `clauses` contract, run on
   (a) R83 original tree and (b) merged tree, for v5 and v6.

Contract highlights (criteria.json clauses.*):
 - clause paths are PLAIN dotted paths that may use an id selector on arrays
   (items.CR-4 where items is a list of {id: ...}); this is NOT the appendix-C grammar.
 - normalization: collapse whitespace; drop ** and backticks; drop leading "- "/">" .
 - forms: full / steps / invariants / verbatim / counts.
 - required regexes are python re.search; forbidden strings must not appear outside a
   negation window; steps must appear in strictly increasing first non-negated position.
 - clause-level `required` applies to EVERY mirror.
"""
import sys, json, re, os, hashlib
sys.path.insert(0, 'scripts')
from v6merge import build

D = '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive'
BASE = os.path.join(D, 'criteria.json')
R83 = json.load(open(BASE, encoding='utf-8'))
CL = R83['clauses']
NEG = CL['matching']['negation_markers']


def norm(t):
    t = re.sub(r'\s+', ' ', t)
    t = t.replace('**', '').replace('`', '')
    t = re.sub(r'(^|\s)[->]\s', r'\1', t)
    return t.strip()


def resolve_path(tree, path):
    cur = tree
    for part in path.split('.'):
        m = re.match(r'^(.+)\[(\d+)\]$', part)
        if m:
            cur = cur[m.group(1)][int(m.group(2))]
            continue
        if isinstance(cur, dict):
            if part not in cur:
                raise KeyError('missing key %r' % part)
            cur = cur[part]
        elif isinstance(cur, list):
            hit = [x for x in cur if isinstance(x, dict) and x.get('id') == part]
            if not hit:
                raise KeyError('no array element with id %r' % part)
            cur = hit[0]
        else:
            raise KeyError('cannot descend into %r with %r' % (type(cur), part))
    return cur


def text_at(tree, path):
    v = resolve_path(tree, path)
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)


def anchor_text(filename, anchor):
    """Extract the <!-- R83-CLAUSE:x BEGIN --> ... <!-- R83-CLAUSE:x END --> block."""
    s = open(os.path.join(D, filename), encoding='utf-8').read()
    begin = s.find('<!-- %s BEGIN -->' % anchor)
    if begin >= 0:
        end = s.find('<!-- %s END -->' % anchor, begin)
        if end > begin:
            return s[begin:end]
    i = s.find(anchor)
    if i < 0:
        return None
    j = s.find('\n\n', i)
    return s[i:(j if j > 0 else len(s))]


def negated_before(txt, idx):
    w = txt[max(0, idx - 40):idx]
    return any(m in w for m in NEG)


def check(tree, tag, verbose_bad=8):
    stats = {'mirror_required_ok': 0, 'mirror_required_bad': 0, 'clause_required_ok': 0,
             'clause_required_bad': 0, 'forbidden_ok': 0, 'forbidden_bad': 0,
             'steps_ok': 0, 'steps_bad': 0, 'mirrors': 0,
             'pin_ok': 0, 'pin_bad': 0, 'pin_with_path': 0, 'pin_prose': 0}
    bad = []
    for item in CL['items']:
        c_req = item.get('required') or []
        c_forb = item.get('forbidden') or []
        for m in item['mirrors']:
            stats['mirrors'] += 1
            src = m['file']
            if src == 'criteria.json':
                try:
                    txt = norm(text_at(tree, m['path']))
                except Exception as e:
                    bad.append((item['id'], src, m.get('path'), 'resolve:%s' % e))
                    stats['mirror_required_bad'] += 1
                    continue
            else:
                at = anchor_text(src, m.get('anchor', ''))
                if at is None:
                    bad.append((item['id'], src, m.get('anchor'), 'anchor missing'))
                    stats['mirror_required_bad'] += 1
                    continue
                txt = norm(at)
            form = m.get('form', 'invariants')
            # required
            if form in ('full', 'invariants', 'verbatim'):
                for rx in c_req:
                    if re.search(rx, txt):
                        stats['clause_required_ok'] += 1
                    else:
                        stats['clause_required_bad'] += 1
                        bad.append((item['id'], src, m.get('path') or m.get('anchor'), 'clause req %r' % rx))
                for rx in (m.get('required') or []):
                    if re.search(rx, txt):
                        stats['mirror_required_ok'] += 1
                    else:
                        stats['mirror_required_bad'] += 1
                        bad.append((item['id'], src, m.get('path') or m.get('anchor'), rx))
            # forbidden
            if form in ('full', 'invariants', 'steps', 'verbatim'):
                for fb in (c_forb + (m.get('forbidden') or [])):
                    idxs = [mm.start() for mm in re.finditer(re.escape(fb), txt)]
                    live = [i for i in idxs if not negated_before(txt, i)]
                    if live:
                        stats['forbidden_bad'] += 1
                        bad.append((item['id'], src, m.get('path') or m.get('anchor'), 'FORBIDDEN %r' % fb))
                    else:
                        stats['forbidden_ok'] += 1
            # steps
            if form in ('full', 'steps'):
                pos_last = -1
                ok = True
                for srx in (m.get('steps') or item.get('steps') or []):
                    pos = None
                    for mm in re.finditer(srx, txt):
                        if not negated_before(txt, mm.start()):
                            pos = mm.start()
                            break
                    if pos is None or pos <= pos_last:
                        ok = False
                        bad.append((item['id'], src, m.get('path') or m.get('anchor'), 'STEP %r pos=%s last=%s' % (srx, pos, pos_last)))
                        break
                    pos_last = pos
                stats['steps_ok' if ok else 'steps_bad'] += 1
    for p in CL['pinned']:
        if 'path' in p:
            stats['pin_with_path'] += 1
            try:
                txt = text_at(tree, p['path'])
            except Exception:
                txt = ''
        else:
            stats['pin_prose'] += 1
            txt = open(os.path.join(D, p['file']), encoding='utf-8').read()
        n = norm(txt).count(norm(p['sentence']))
        h = hashlib.sha256(norm(p['sentence']).encode()).hexdigest()
        if n == p.get('occurrences', 1) and h == p['sha256']:
            stats['pin_ok'] += 1
        else:
            stats['pin_bad'] += 1
            bad.append((p['id'], p['file'], p.get('path', '(prose)'), 'occ=%d/%s sha_ok=%s' % (n, p.get('occurrences'), h == p['sha256'])))
    print('  [%s] mirrors=%d  clause-req %d ok/%d bad  mirror-req %d ok/%d bad  forbidden %d ok/%d bad  steps %d ok/%d bad' % (
        tag, stats['mirrors'], stats['clause_required_ok'], stats['clause_required_bad'],
        stats['mirror_required_ok'], stats['mirror_required_bad'],
        stats['forbidden_ok'], stats['forbidden_bad'], stats['steps_ok'], stats['steps_bad']))
    print('        pins: %d ok / %d bad  (with path=%d, prose=%d)' % (
        stats['pin_ok'], stats['pin_bad'], stats['pin_with_path'], stats['pin_prose']))
    for b in bad[:verbose_bad]:
        print('        BAD %s' % (b,))
    return stats


print('=== H3: clauses contract on R83 and on both merged trees ===')
print('  items=%d mirrors=%d pins=%d (path=%d, prose=%d)' % (
    len(CL['items']), sum(len(i['mirrors']) for i in CL['items']), len(CL['pinned']),
    sum(1 for p in CL['pinned'] if 'path' in p), sum(1 for p in CL['pinned'] if 'path' not in p)))
for tag, path in (('v5', '/private/tmp/r84-spec/r84-criteria-delta-v5.md'),
                  ('v6', '/private/tmp/r84-spec/r84-criteria-delta-v6.md')):
    tree, _, _, _ = build(path, BASE, verbose=False)
    check(R83, tag + '-R83')
    check(tree, tag + '-merged')
