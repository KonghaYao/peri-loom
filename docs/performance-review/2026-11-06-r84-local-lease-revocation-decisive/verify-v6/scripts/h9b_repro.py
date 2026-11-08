#!/usr/bin/env python3
"""H9b: INDEPENDENT reconstruction of v6 from v5 using ONLY my own difflib opcodes
(does not import or reuse the v6-selfcheck edit list)."""
import hashlib
import difflib

V5 = '/private/tmp/r84-spec/r84-criteria-delta-v5.md'
V6 = '/private/tmp/r84-spec/r84-criteria-delta-v6.md'

v5 = open(V5, encoding='utf-8').read()
v6b = open(V6, 'rb').read()
a = v5.splitlines(keepends=True)
b = v6b.decode('utf-8').splitlines(keepends=True)
off = [0]
for ln in a:
    off.append(off[-1] + len(ln))
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
print('=== H9b: rebuild v6 from v5 using only my own difflib opcodes ===')
pieces = []
cursor = 0
nops = 0
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == 'equal':
        continue
    nops += 1
    pieces.append(v5[cursor:off[i1]])
    pieces.append(''.join(b[j1:j2]))
    cursor = off[i2]
    print('  op %-8s v5 lines[%d:%d] -> v6 lines[%d:%d]' % (tag, i1 + 1, i2, j1 + 1, j2))
pieces.append(v5[cursor:])
rebuilt = ''.join(pieces).encode('utf-8')
print('  opcode edits: %d' % nops)
print('  rebuilt bytes=%d sha256=%s' % (len(rebuilt), hashlib.sha256(rebuilt).hexdigest()))
print('  shipped bytes=%d sha256=%s' % (len(v6b), hashlib.sha256(v6b).hexdigest()))
print('  BYTE-IDENTICAL: %s' % (rebuilt == v6b))
