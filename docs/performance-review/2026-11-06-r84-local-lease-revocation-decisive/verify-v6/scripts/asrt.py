#!/usr/bin/env python3
"""Independent evaluator for the 24 post_merge_assertions, faithful to the
`assertion_eval_contract`: globals with __builtins__ = {} (empty), exceptions => False.

Provides ONLY the names the contract lists:
  json, hashlib, re, norm, root, r83, thr, THRESHOLDS_JSON, NOTFOUND,
  OPS, apply_seq, apply_indep, paths_with, resolve, safe_resolve,
  set, len, all, sorted, sum
"""
import json
import hashlib
import re
import sys

sys.path.insert(0, 'scripts')
from v6merge import apply_seq, apply_indep, parse_path

BASE = '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json'


def norm(t):
    """fold runs of whitespace -> single space, strip, append one LF; UTF-8 bytes."""
    if isinstance(t, bytes):
        t = t.decode('utf-8')
    return (re.sub(r'\s+', ' ', t).strip() + '\n').encode('utf-8')


class _NotFound(object):
    def __repr__(self):
        return 'NOTFOUND'


NOTFOUND = _NotFound()


def resolve(root, path):
    segs = parse_path(path)
    cur = root
    for kind, val in segs:
        if kind == 'key':
            cur = cur[val]
        else:
            cur = cur[val]
    return cur


def safe_resolve(root, path):
    try:
        return resolve(root, path)
    except Exception:
        return NOTFOUND


def paths_with(root, needle, path='', out=None):
    """Every leaf path (dotted/indexed) whose string value contains `needle`."""
    if out is None:
        out = []
    if isinstance(root, dict):
        for k, v in root.items():
            paths_with(v, needle, (path + '.' + k) if path else k, out)
    elif isinstance(root, list):
        for i, v in enumerate(root):
            paths_with(v, needle, '%s[%d]' % (path, i), out)
    else:
        if isinstance(root, str) and needle in root:
            out.append(path)
    return out


def make_globals(root, r83, thresholds_literal, ops):
    g = {
        '__builtins__': {},
        'json': json,
        'hashlib': hashlib,
        're': re,
        'norm': norm,
        'root': root,
        'r83': r83,
        'thr': (root.get('performance') or {}).get('thresholds'),
        'THRESHOLDS_JSON': thresholds_literal,
        'NOTFOUND': NOTFOUND,
        'OPS': ops,
        'apply_seq': apply_seq,
        'apply_indep': apply_indep,
        'paths_with': lambda r, s: paths_with(r, s),
        'resolve': lambda p: resolve(root, p),
        'safe_resolve': lambda p: safe_resolve(root, p),
        'set': set, 'len': len, 'all': all, 'sorted': sorted, 'sum': sum,
    }
    return g


def run_assertions(tree, r83, thresholds_literal, ops, assertions, verbose=True):
    g = make_globals(tree, r83, thresholds_literal, ops)
    results = {}
    for a in assertions:
        try:
            val = eval(a['check'], dict(g))
        except Exception as e:
            val = False
            if verbose:
                print('      %s raised %s: %s -> False' % (a['id'], type(e).__name__, e))
        results[a['id']] = bool(val)
    return results
