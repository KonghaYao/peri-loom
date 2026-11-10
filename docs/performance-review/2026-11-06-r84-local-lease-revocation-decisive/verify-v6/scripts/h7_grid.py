#!/usr/bin/env python3
"""H7 support: old(v5) => new(v6) truth-grid over (slow_ratio, p). Proves 0 relaxations."""
def v5_true(slow, p):
    if slow <= 1.20:
        return False
    if slow > 1.50 and p < 0.01:
        return True
    if 1.20 < slow <= 1.50:
        return True
    return False


def v6_true(slow, p):
    if slow <= 1.20:
        return False
    if slow > 1.50 and p < 0.01:
        return True
    return True


print('=== H7: old(v5) => new(v6) truth-grid over (slow_ratio, p) ===')
print('  semantics: "true" = the band fires (NP-TAIL) or the catastrophe gate fires (FAIL)')
slow_vals = [0.50 + 0.005 * i for i in range(501)]
p_vals = [0.001 * i for i in range(1001)]
relax = tighten = same = 0
ex_relax = []
for s in slow_vals:
    for p in p_vals:
        a, b = v5_true(s, p), v6_true(s, p)
        if a and not b:
            relax += 1
            ex_relax.append((s, p))
        elif b and not a:
            tighten += 1
        elif a and b:
            same += 1
print('  pairs = %d' % (len(slow_vals) * len(p_vals)))
print('  old-true / new-false (RELAXATIONS) = %d  %s' % (relax, ex_relax[:5]))
print('  old-false / new-true (TIGHTENINGS) = %d' % tighten)
print('  both true                          = %d' % same)
print('  doc claims relaxations 0 (its own grid yields 6600 tightenings; grid shape unpublished)')
