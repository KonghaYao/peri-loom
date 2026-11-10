#!/usr/bin/env python3
"""r84 criteria generator: R83 criteria.json + r84 delta v6 -> merged criteria.json.

The only authoritative semantics is the delta document's section 0.4 (Appendix C
is the executable op list). This generator is deliberately mechanical:

  path     := segment ( "." segment )*
  segment  := key | key "[" index "]" | "[" index "]"
  key      := [A-Za-z_][A-Za-z0-9_]*
  index    := "0" | [1-9][0-9]*

  replace : path exists -> replace node (type change allowed; parent type fixed)
  add     : object key absent, or array with index == len
  delete  : rejected (r84 uses zero deletes)

Any parse/apply failure aborts the whole merge; nothing is skipped. No network
access, inputs are opened read-only, output is the only file written.

Output style is pinned to the R83 file's style: json.dumps(indent=2,
ensure_ascii=False) + one trailing LF. Verified by round-tripping the R83 file
byte-for-byte before any op is applied.

Usage:
  python3 make_r84_criteria.py --base <R83 criteria.json> \
      --delta <r84-criteria-delta-v6.md> --out <criteria.json>
"""
import argparse
import copy
import hashlib
import json
import re
import sys

SEGMENT_RE = re.compile(
    r'^(?:([A-Za-z_][A-Za-z0-9_]*)(?:\[(0|[1-9][0-9]*)\])?|\[(0|[1-9][0-9]*)\])$'
)
JSON_BLOCK_RE = re.compile(r'```json\n(.*?)```', re.S)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def parse_path(path):
    if not isinstance(path, str) or not path:
        raise ValueError('empty or non-string path: %r' % (path,))
    segments = []
    for raw in path.split('.'):
        m = SEGMENT_RE.match(raw)
        if not m:
            raise ValueError('illegal segment %r in path %r' % (raw, path))
        key, key_index, bare_index = m.group(1), m.group(2), m.group(3)
        if key is not None:
            segments.append(('key', key))
            if key_index is not None:
                segments.append(('index', int(key_index)))
        else:
            segments.append(('index', int(bare_index)))
    return segments


def resolve(root, segments, op_label):
    cur = root
    for kind, value in segments:
        if kind == 'key':
            if not isinstance(cur, dict):
                raise KeyError('%s: %r on a non-object' % (op_label, value))
            if value not in cur:
                raise KeyError('%s: missing key %r' % (op_label, value))
            cur = cur[value]
        else:
            if not isinstance(cur, list):
                raise KeyError('%s: [%d] on a non-array' % (op_label, value))
            if value >= len(cur):
                raise KeyError('%s: index %d out of range (len=%d)'
                               % (op_label, value, len(cur)))
            cur = cur[value]
    return cur


def resolve_parent(root, segments, op_label):
    if not segments:
        raise ValueError('%s: empty path' % op_label)
    return resolve(root, segments[:-1], op_label), segments[-1]


def apply_op(root, op, index):
    label = 'op[%d] %s %s' % (index, op.get('op'), op.get('path'))
    kind = op.get('op')
    segments = parse_path(op.get('path'))
    if kind == 'replace':
        resolve(root, segments, label)  # target must exist
        parent, last = resolve_parent(root, segments, label)
        if last[0] == 'key':
            if not isinstance(parent, dict):
                raise KeyError('%s: replace parent is not an object' % label)
            parent[last[1]] = copy.deepcopy(op['value'])
        else:
            if not isinstance(parent, list):
                raise KeyError('%s: replace parent is not an array' % label)
            parent[last[1]] = copy.deepcopy(op['value'])
        return root
    if kind == 'add':
        parent, last = resolve_parent(root, segments, label)
        if last[0] == 'key':
            if not isinstance(parent, dict):
                raise KeyError('%s: add parent is not an object' % label)
            if last[1] in parent:
                raise KeyError('%s: add key %r already exists' % (label, last[1]))
            parent[last[1]] = copy.deepcopy(op['value'])
        else:
            if not isinstance(parent, list):
                raise KeyError('%s: add parent is not an array' % label)
            if last[1] != len(parent):
                raise KeyError('%s: add index %d != len %d'
                               % (label, last[1], len(parent)))
            parent.append(copy.deepcopy(op['value']))
        return root
    raise RuntimeError('%s: op kind %r is forbidden in r84 (only replace/add)'
                       % (label, kind))


def apply_sequential(base, ops):
    root = copy.deepcopy(base)
    for i, op in enumerate(ops):
        root = apply_op(root, op, i)
    return root


def apply_independent(base, ops):
    """Resolve every path against the pristine base, then write into a copy.

    Section 0.4 says both readings are equivalent for a list that only uses
    replace / append-at-len; this is asserted at runtime.
    """
    planned = []
    for i, op in enumerate(ops):
        label = 'op[%d] %s %s' % (i, op.get('op'), op.get('path'))
        kind = op.get('op')
        segments = parse_path(op.get('path'))
        if kind == 'replace':
            resolve(base, segments, label)
        elif kind == 'add':
            parent, last = resolve_parent(base, segments, label)
            if last[0] == 'key':
                if last[1] in parent:
                    raise KeyError('%s: add key %r already exists' % (label, last[1]))
            elif last[1] != len(parent):
                raise KeyError('%s: add index %d != base len %d'
                               % (label, last[1], len(parent)))
        else:
            raise RuntimeError('%s: op kind %r is forbidden' % (label, kind))
        planned.append((kind, segments, copy.deepcopy(op['value'])))
    root = copy.deepcopy(base)
    for kind, segments, value in planned:
        parent, last = resolve_parent(root, segments, 'indep write')
        if last[0] == 'key':
            parent[last[1]] = value
        else:
            if kind == 'add':
                if last[1] != len(parent):
                    raise KeyError('indep: append index moved')
                parent.append(value)
            else:
                parent[last[1]] = value
    return root


def load_plan(delta_path):
    text = open(delta_path, encoding='utf-8').read()
    blocks = JSON_BLOCK_RE.findall(text)
    plans = [json.loads(b) for b in blocks if '"merge_target"' in b]
    if len(plans) != 1:
        raise RuntimeError('expected exactly one merge plan block, got %d' % len(plans))
    plan = plans[0]
    if plan.get('merge_target') != 'criteria.json':
        raise RuntimeError('unexpected merge_target %r' % (plan.get('merge_target'),))
    if sorted(plan.get('op_kinds_allowed', [])) != ['add', 'replace']:
        raise RuntimeError('unexpected op_kinds_allowed %r'
                           % (plan.get('op_kinds_allowed'),))
    return blocks, plan


def flatten(obj, path='', out=None):
    """Leaf enumeration: scalars/null are leaves; empty containers count as leaves."""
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
    elif obj is None:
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
    changed = [k for k in sorted(ka & kb) if a[k] != b[k]]
    return changed, sorted(kb - ka), sorted(ka - kb)


def serialize(root):
    return (json.dumps(root, indent=2, ensure_ascii=False) + '\n').encode('utf-8')


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--base', required=True, help='R83 criteria.json (read-only)')
    ap.add_argument('--delta', required=True, help='r84-criteria-delta-v6.md (read-only)')
    ap.add_argument('--out', required=True, help='merged criteria.json to write')
    args = ap.parse_args()

    base_raw = open(args.base, 'rb').read()
    base = json.loads(base_raw)
    base_style = serialize(base)
    if base_style != base_raw:
        raise RuntimeError('R83 file does not round-trip through the pinned style; '
                           'refusing to emit a different serialization')

    blocks, plan = load_plan(args.delta)
    ops = plan['operations']
    counts = {}
    for op in ops:
        counts[op['op']] = counts.get(op['op'], 0) + 1
    if counts != {'replace': 13, 'add': 13}:
        raise RuntimeError('expected 13 replace + 13 add, got %r' % (counts,))

    root_seq = apply_sequential(base, ops)
    root_ind = apply_independent(base, ops)
    if json.dumps(root_seq, ensure_ascii=False, sort_keys=True, separators=(',', ':')) != \
       json.dumps(root_ind, ensure_ascii=False, sort_keys=True, separators=(',', ':')):
        raise RuntimeError('sequential and independent applications disagree')

    out_bytes = serialize(root_seq)
    with open(args.out, 'wb') as f:
        f.write(out_bytes)

    base_leaves = flatten(base)
    merged_leaves = flatten(root_seq)
    changed, added, deleted = leaf_diff(base_leaves, merged_leaves)
    empty_kinds = ('empty-object', 'empty-array')
    base_empty = sum(1 for v in base_leaves.values() if v[0] in empty_kinds)
    merged_empty = sum(1 for v in merged_leaves.values() if v[0] in empty_kinds)
    print('base_sha256      %s' % sha256_file(args.base))
    print('delta_sha256     %s' % sha256_file(args.delta))
    print('json_blocks      %d (plan = block %d)'
          % (len(blocks), blocks.index(next(b for b in blocks if '"merge_target"' in b))))
    print('ops              %d %s' % (len(ops), counts))
    print('merged_sha256    %s' % hashlib.sha256(out_bytes).hexdigest())
    print('merged_lines     %d' % out_bytes.count(b'\n'))
    print('merged_bytes     %d' % len(out_bytes))
    print('scalar_leaves    R83=%d merged=%d'
          % (len(base_leaves) - base_empty, len(merged_leaves) - merged_empty))
    print('empty_containers R83=%d merged=%d' % (base_empty, merged_empty))
    print('leaves_total     R83=%d merged=%d' % (len(base_leaves), len(merged_leaves)))
    print('leaf_diff        changed=%d added=%d deleted=%d'
          % (len(changed), len(added), len(deleted)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
