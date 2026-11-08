#!/usr/bin/env python3
"""A2: enumerate ALL line-level hunks v5 -> v6 with difflib, dump them for classification."""
import difflib, sys

V5 = '/private/tmp/r84-spec/r84-criteria-delta-v5.md'
V6 = '/private/tmp/r84-spec/r84-criteria-delta-v6.md'

a = open(V5, encoding='utf-8').read().splitlines(keepends=True)
b = open(V6, encoding='utf-8').read().splitlines(keepends=True)

sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
ops = [op for op in sm.get_opcodes() if op[0] != 'equal']
print('hunks (non-equal opcodes) = %d' % len(ops))
total_del = total_ins = 0
for i, (tag, i1, i2, j1, j2) in enumerate(ops):
    total_del += (i2 - i1)
    total_ins += (j2 - j1)
    print('\n===== HUNK %02d  %s  v5[%d..%d) -> v6[%d..%d)  del=%d ins=%d' %
          (i + 1, tag, i1 + 1, i2, j1 + 1, j2, i2 - i1, j2 - j1))
    for ln in a[i1:i2]:
        print('  -%s' % ln.rstrip('\n'))
    for ln in b[j1:j2]:
        print('  +%s' % ln.rstrip('\n'))
print('\nTOTAL: hunks=%d  deleted_lines=%d  inserted_lines=%d  net=%+d' % (len(ops), total_del, total_ins, total_ins - total_del))
