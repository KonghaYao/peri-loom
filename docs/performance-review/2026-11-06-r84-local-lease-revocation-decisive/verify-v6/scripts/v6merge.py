#!/usr/bin/env python3
"""Independent re-implementation of the r84 merge semantics (verifier-owned).

SPEC SOURCE (v5/v6 §0.4):
  path     := segment ( "." segment )*
  segment  := key | key "[" index "]" | "[" index "]"
  key      := [A-Za-z_][A-Za-z0-9_]*
  index    := 0 | [1-9][0-9]*
  replace  : path exists -> replace node (type change allowed); parent type unchanged
  add      : object key absent, or array with index == len (append)
  delete   : not used (count must be 0)

No fuzzy matching, no skipping. Any parse/apply failure => whole merge fails.
"""
import json
import re
import hashlib
import sys
import copy

SEG_RE = re.compile(r'^(?:([A-Za-z_][A-Za-z0-9_]*)(?:\[(0|[1-9][0-9]*)\])?|\[(0|[1-9][0-9]*)\])$')


def parse_path(path):
    """Return list of ('key', str) / ('idx', int). Raise on anything else."""
    if not isinstance(path, str) or path == '':
        raise ValueError('empty/non-str path: %r' % (path,))
    segs = []
    # split on '.' but only at top level (keys/indexes contain no quoted text here)
    for raw in path.split('.'):
        m = SEG_RE.match(raw)
        if not m:
            raise ValueError('bad segment %r in %r' % (raw, path))
        k, ki, i = m.group(1), m.group(2), m.group(3)
        if k is not None:
            segs.append(('key', k))
            if ki is not None:
                segs.append(('idx', int(ki)))
        else:
            segs.append(('idx', int(i)))
    return segs


def resolve(root, segs, op):
    cur = root
    for kind, val in segs:
        if kind == 'key':
            if not isinstance(cur, dict):
                raise KeyError('%s: %r is not an object' % (op, val))
            if val not in cur:
                raise KeyError('%s: missing key %r' % (op, val))
            cur = cur[val]
        else:
            if not isinstance(cur, list):
                raise KeyError('%s: [%d] on non-array' % (op, val))
            if val >= len(cur):
                raise KeyError('%s: index %d out of range (len=%d)' % (op, val, len(cur)))
            cur = cur[val]
    return cur


def resolve_parent(root, segs, op):
    """Return (parent_container, last_seg). Parent must exist."""
    if not segs:
        raise ValueError('%s: empty path' % op)
    return resolve(root, segs[:-1], op), segs[-1]


def apply_op(root, op):
    kind = op.get('op')
    path = op.get('path')
    segs = parse_path(path)
    if kind == 'replace':
        parent, last = resolve_parent(root, segs, 'replace')
        # ensure target exists
        resolve(root, segs, 'replace')
        if last[0] == 'key':
            if not isinstance(parent, dict):
                raise KeyError('replace: parent not object')
            parent[last[1]] = copy.deepcopy(op['value'])
        else:
            if not isinstance(parent, list):
                raise KeyError('replace: parent not array')
            parent[last[1]] = copy.deepcopy(op['value'])
        return root
    if kind == 'add':
        parent, last = resolve_parent(root, segs, 'add')
        if last[0] == 'key':
            if not isinstance(parent, dict):
                raise KeyError('add: parent not object')
            if last[1] in parent:
                raise KeyError('add: key %r already exists' % last[1])
            parent[last[1]] = copy.deepcopy(op['value'])
        else:
            if not isinstance(parent, list):
                raise KeyError('add: parent not array')
            if last[1] != len(parent):
                raise KeyError('add: index %d != len %d' % (last[1], len(parent)))
            parent.append(copy.deepcopy(op['value']))
        return root
    if kind == 'delete':
        raise RuntimeError('delete op present (spec says count must be 0)')
    raise RuntimeError('unknown op kind %r' % (kind,))


def apply_seq(base, ops):
    root = copy.deepcopy(base)
    for op in ops:
        root = apply_op(root, op)
    return root


def apply_indep(base, ops):
    """Each path resolved against the ORIGINAL tree; mutations applied into a copy.

    Equivalent reading per §0.4 for lists that only replace / append-at-len.
    Implementation: record (segs, value, kind) resolved against base, then write
    into the copy at the same path (append resolved positionally).
    """
    root = copy.deepcopy(base)
    planned = []
    for op in ops:
        kind = op.get('op')
        segs = parse_path(op.get('path'))
        # validate against original
        if kind == 'replace':
            resolve(base, segs, 'replace')
            planned.append((kind, segs, op['value']))
        elif kind == 'add':
            parent, last = resolve_parent(base, segs, 'add')
            if last[0] == 'key':
                if last[1] in parent:
                    raise KeyError('add: key exists')
            else:
                if last[1] != len(parent):
                    raise KeyError('add: index != len(original)')
            planned.append((kind, segs, op['value']))
        else:
            raise RuntimeError('unsupported op %r' % (kind,))
    for kind, segs, value in planned:
        if kind == 'replace':
            parent, last = resolve_parent(root, segs, 'replace-indep')
            if last[0] == 'key':
                parent[last[1]] = copy.deepcopy(value)
            else:
                parent[last[1]] = copy.deepcopy(value)
        else:
            parent, last = resolve_parent(root, segs, 'add-indep')
            if last[0] == 'key':
                parent[last[1]] = copy.deepcopy(value)
            else:
                parent.append(copy.deepcopy(value))
    return root


def canon(obj, path=''):
    """Deterministic canonical JSON for hashing."""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def flatten(obj, path='', out=None):
    """Faithful leaf enumeration: leaf == non-container (scalar / null).

    Paths are built with the same rule on both sides: keys joined with '.',
    array indexes as '[i]'. Empty containers are themselves recorded as leaves
    (documented, identical rule both sides).
    """
    if out is None:
        out = {}
    if isinstance(obj, dict):
        if not obj:
            out[path] = ('empty-object', '{}')
        for k, v in obj.items():
            flatten(v, (path + '.' + k) if path else k, out)
    elif isinstance(obj, list):
        if not obj:
            out[path] = ('empty-array', '[]')
        for i, v in enumerate(obj):
            flatten(v, '%s[%d]' % (path, i), out)
    else:
        # scalar: type-tagged repr to catch int/float/str/bool/null distinctions
        if obj is None:
            out[path] = ('null', 'null')
        elif isinstance(obj, bool):
            out[path] = ('bool', 'true' if obj else 'false')
        elif isinstance(obj, int):
            out[path] = ('int', str(obj))
        elif isinstance(obj, float):
            out[path] = ('float', repr(obj))
        else:
            out[path] = ('str', obj)
    return out


def leaf_diff(a, b):
    ka, kb = set(a), set(b)
    changed, added, deleted = [], sorted(kb - ka), sorted(ka - kb)
    for k in sorted(ka & kb):
        if a[k] != b[k]:
            changed.append(k)
    return changed, added, deleted


def load_blocks(md_path):
    s = open(md_path, encoding='utf-8').read()
    blocks = re.findall(r'```json\n(.*?)```', s, re.S)
    return [json.loads(b) for b in blocks]


def build(md_path, base_path, verbose=True):
    blocks = load_blocks(md_path)
    assert len(blocks) == 6, 'expected 6 json blocks, got %d' % len(blocks)
    plan = blocks[5]
    ops = plan['operations']
    base = json.load(open(base_path, encoding='utf-8'))
    root_seq = apply_seq(base, ops)
    root_ind = apply_indep(base, ops)
    ok = canon(root_seq) == canon(root_ind)
    if verbose:
        kinds = {}
        for o in ops:
            kinds[o['op']] = kinds.get(o['op'], 0) + 1
        print('  ops=%d kinds=%s' % (len(ops), kinds))
        print('  seq==indep: %s' % ok)
        print('  canonical sha256(seq)=%s' % hashlib.sha256(canon(root_seq).encode()).hexdigest())
    if not ok:
        raise RuntimeError('seq != indep for %s' % md_path)
    return root_seq, ops, plan, blocks


if __name__ == '__main__':
    pass
