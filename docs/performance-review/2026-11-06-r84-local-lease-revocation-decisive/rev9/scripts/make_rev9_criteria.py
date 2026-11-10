#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""revision-9 criteria generator: R83 criteria.json + rev9 delta -> rev9 criteria.json.

The only authoritative semantics is the delta document's appendix C
(``post_merge_assertions`` block).  This generator is deliberately mechanical:

  path     := segment ( "." segment )*
  segment  := key | key "[" index "]" | "[" index "]"
  key      := [A-Za-z_][A-Za-z0-9_]*
  index    := "0" | [1-9][0-9]*

  replace : path exists -> replace node (type change allowed; parent type fixed)
  add     : object key absent, or array with index == len
  delete  : rejected (rev9 uses zero deletes)

Both readings are computed and must agree: ``apply_seq`` (apply in list order) and
``apply_indep`` (resolve every path against the pristine base, then write into a copy).
That equivalence is exactly what keeps every op resolvable against R83 -- which is also
why the three revision-8 ops that revision 9 has to extend carry the extension inside
their own ``value`` instead of being followed by an op on a node revision 8 introduced.

Any parse/apply failure aborts the whole merge; nothing is skipped.  No network access,
inputs are opened read-only, the output is the only file written.

Output style is pinned to the R83 file's style: json.dumps(indent=2, ensure_ascii=False)
+ one trailing LF.  Verified by round-tripping the R83 file byte-for-byte before any op
is applied.

Usage:
  python3 make_rev9_criteria.py --r83 <R83 criteria.json> \
      --delta <r84-criteria-rev9.md> --out <rev9/criteria.json>
"""
from __future__ import annotations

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
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_path(path):
    if not isinstance(path, str) or not path:
        raise ValueError("empty or non-string path: %r" % (path,))
    segments = []
    for raw in path.split("."):
        m = SEGMENT_RE.match(raw)
        if not m:
            raise ValueError("illegal segment %r in path %r" % (raw, path))
        key, key_index, bare_index = m.group(1), m.group(2), m.group(3)
        if key is not None:
            segments.append(("key", key))
            if key_index is not None:
                segments.append(("index", int(key_index)))
        else:
            segments.append(("index", int(bare_index)))
    return segments


def resolve(root, segments, op_label):
    cur = root
    for kind, value in segments:
        if kind == "key":
            if not isinstance(cur, dict):
                raise KeyError("%s: %r on a non-object" % (op_label, value))
            if value not in cur:
                raise KeyError("%s: missing key %r" % (op_label, value))
            cur = cur[value]
        else:
            if not isinstance(cur, list):
                raise KeyError("%s: [%d] on a non-array" % (op_label, value))
            if value >= len(cur):
                raise KeyError("%s: index %d out of range (len=%d)"
                               % (op_label, value, len(cur)))
            cur = cur[value]
    return cur


def resolve_parent(root, segments, op_label):
    if not segments:
        raise ValueError("%s: empty path" % op_label)
    return resolve(root, segments[:-1], op_label), segments[-1]


def apply_op(root, op, index):
    label = "op[%d] %s %s" % (index, op.get("op"), op.get("path"))
    kind = op.get("op")
    segments = parse_path(op.get("path"))
    if kind == "replace":
        resolve(root, segments, label)                       # target must exist
        parent, last = resolve_parent(root, segments, label)
        if last[0] == "key":
            if not isinstance(parent, dict):
                raise KeyError("%s: replace parent is not an object" % label)
            parent[last[1]] = copy.deepcopy(op["value"])
        else:
            if not isinstance(parent, list):
                raise KeyError("%s: replace parent is not an array" % label)
            parent[last[1]] = copy.deepcopy(op["value"])
        return root
    if kind == "add":
        parent, last = resolve_parent(root, segments, label)
        if last[0] == "key":
            if not isinstance(parent, dict):
                raise KeyError("%s: add parent is not an object" % label)
            if last[1] in parent:
                raise KeyError("%s: add key %r already exists" % (label, last[1]))
            parent[last[1]] = copy.deepcopy(op["value"])
        else:
            if not isinstance(parent, list):
                raise KeyError("%s: add parent is not an array" % label)
            if last[1] != len(parent):
                raise KeyError("%s: add index %d != len %d"
                               % (label, last[1], len(parent)))
            parent.append(copy.deepcopy(op["value"]))
        return root
    raise RuntimeError("%s: op kind %r is forbidden in r84 (only replace/add)"
                       % (label, kind))


def apply_sequential(base, ops):
    root = copy.deepcopy(base)
    for i, op in enumerate(ops):
        root = apply_op(root, op, i)
    return root


def apply_independent(base, ops):
    planned = []
    for i, op in enumerate(ops):
        label = "op[%d] %s %s" % (i, op.get("op"), op.get("path"))
        kind = op.get("op")
        segments = parse_path(op.get("path"))
        if kind == "replace":
            resolve(base, segments, label)
        elif kind == "add":
            parent, last = resolve_parent(base, segments, label)
            if last[0] == "key":
                if last[1] in parent:
                    raise KeyError("%s: add key %r already exists" % (label, last[1]))
            elif last[1] != len(parent):
                raise KeyError("%s: add index %d != base len %d"
                               % (label, last[1], len(parent)))
        else:
            raise RuntimeError("%s: op kind %r is forbidden" % (label, kind))
        planned.append((kind, segments, copy.deepcopy(op["value"])))
    root = copy.deepcopy(base)
    for kind, segments, value in planned:
        parent, last = resolve_parent(root, segments, "indep write")
        if last[0] == "key":
            parent[last[1]] = value
        else:
            if kind == "add":
                if last[1] != len(parent):
                    raise KeyError("indep: append index moved")
                parent.append(value)
            else:
                parent[last[1]] = value
    return root


def load_appendix(delta_path):
    text = open(delta_path, encoding="utf-8").read()
    for m in JSON_BLOCK_RE.finditer(text):
        try:
            obj = json.loads(m.group(1))
        except ValueError:
            continue
        if isinstance(obj, dict) and "post_merge_assertions" in obj:
            return obj
    raise RuntimeError("appendix C block (post_merge_assertions) not found in %s" % delta_path)


def flatten(obj, path="", out=None):
    """Leaf enumeration: scalars/null are leaves; empty containers count as leaves."""
    if out is None:
        out = {}
    if isinstance(obj, dict):
        if not obj:
            out[path] = ("empty-object", "{}")
        for k, v in obj.items():
            flatten(v, (path + "." + k) if path else k, out)
    elif isinstance(obj, list):
        if not obj:
            out[path] = ("empty-array", "[]")
        for i, v in enumerate(obj):
            flatten(v, "%s[%d]" % (path, i), out)
    elif obj is None:
        out[path] = ("null", "null")
    elif isinstance(obj, bool):
        out[path] = ("bool", "true" if obj else "false")
    elif isinstance(obj, int):
        out[path] = ("int", str(obj))
    elif isinstance(obj, float):
        out[path] = ("float", repr(obj))
    else:
        out[path] = ("str", obj)
    return out


def leaf_diff(a, b):
    ka, kb = set(a), set(b)
    changed = [k for k in sorted(ka & kb) if a[k] != b[k]]
    return changed, sorted(kb - ka), sorted(ka - kb)


def serialize(root):
    return (json.dumps(root, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--r83", required=True, help="R83 criteria.json (read-only base)")
    ap.add_argument("--delta", required=True, help="r84-criteria-rev9.md (read-only)")
    ap.add_argument("--out", required=True, help="rev9 criteria.json to write")
    ap.add_argument("--prev", default=None,
                    help="optional revision-8 criteria.json, for the leaf diff report")
    args = ap.parse_args()

    base_raw = open(args.r83, "rb").read()
    base = json.loads(base_raw)
    if serialize(base) != base_raw:
        raise RuntimeError("R83 file does not round-trip through the pinned style; "
                           "refusing to emit a different serialization")

    plan = load_appendix(args.delta)
    if plan.get("merge_target") != "criteria.json":
        raise RuntimeError("unexpected merge_target %r" % (plan.get("merge_target"),))
    if sorted(plan.get("op_kinds_allowed", [])) != ["add", "replace"]:
        raise RuntimeError("unexpected op_kinds_allowed %r" % (plan.get("op_kinds_allowed"),))
    ops = plan["operations"]
    counts = {}
    for op in ops:
        counts[op["op"]] = counts.get(op["op"], 0) + 1

    root_seq = apply_sequential(base, ops)
    root_ind = apply_independent(base, ops)
    if json.dumps(root_seq, ensure_ascii=False, sort_keys=True, separators=(",", ":")) != \
       json.dumps(root_ind, ensure_ascii=False, sort_keys=True, separators=(",", ":")):
        raise RuntimeError("sequential and independent applications disagree")

    out_bytes = serialize(root_seq)
    if args.out != "-":
        with open(args.out, "wb") as f:
            f.write(out_bytes)

    base_leaves = flatten(base)
    merged_leaves = flatten(root_seq)
    changed, added, deleted = leaf_diff(base_leaves, merged_leaves)
    empty_kinds = ("empty-object", "empty-array")
    base_empty = sum(1 for v in base_leaves.values() if v[0] in empty_kinds)
    merged_empty = sum(1 for v in merged_leaves.values() if v[0] in empty_kinds)
    print("base_sha256       %s" % sha256_file(args.r83))
    print("delta_sha256      %s" % sha256_file(args.delta))
    print("merge_version     %s" % plan.get("merge_version"))
    print("ops               %d %s" % (len(ops), counts))
    print("assertions        %d" % len(plan["post_merge_assertions"]))
    print("merged_sha256     %s" % hashlib.sha256(out_bytes).hexdigest())
    print("merged_lines      %d" % out_bytes.count(b"\n"))
    print("merged_bytes      %d" % len(out_bytes))
    print("scalar_leaves     R83=%d merged=%d"
          % (len(base_leaves) - base_empty, len(merged_leaves) - merged_empty))
    print("empty_containers  R83=%d merged=%d" % (base_empty, merged_empty))
    print("leaves_total      R83=%d merged=%d" % (len(base_leaves), len(merged_leaves)))
    print("leaf_diff(R83)    changed=%d added=%d deleted=%d"
          % (len(changed), len(added), len(deleted)))
    if args.prev:
        prev = json.load(open(args.prev, encoding="utf-8"))
        pl = flatten(prev)
        ch, ad, de = leaf_diff(pl, merged_leaves)
        print("leaf_diff(v8)     changed=%d added=%d deleted=%d" % (len(ch), len(ad), len(de)))
        print("changed           %s" % (ch[:40],))
        print("added             %s" % (ad[:40],))
        print("deleted           %s" % (de[:20],))
    return 0


if __name__ == "__main__":
    sys.exit(main())
