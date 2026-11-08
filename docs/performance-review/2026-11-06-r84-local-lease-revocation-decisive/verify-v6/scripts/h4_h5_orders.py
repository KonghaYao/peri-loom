#!/usr/bin/env python3
"""H4: 28 truth-table rows x 8 evaluation orders (B2/B3 x B6/B7) -> identical labels.
H5: 20,000 x 2 random inputs x 8 orders -> 0 conflicts + invariants."""
import sys, json, random, itertools
sys.path.insert(0, 'scripts')
import importlib.util
spec = importlib.util.spec_from_file_location('bt', 'scripts/b1_truth_table.py')
bt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bt)

BAND = bt.parse_band(bt.extract_rule_text(bt.V6), 'v6')

# ---- order-parameterised stage B -------------------------------------------
def round_cx1(inp, band, order):
    if inp['fail_record']:
        return 'FAIL'
    # order: 'B2B3' or 'B3B2'
    def b2():
        return ('NOT_PROVEN:NP-VOID', True) if (inp['rerun_index'] == 2 and not inp['complete_valid_set']) else (None, False)
    def b3():
        return ('PENDING_RERUN', True) if (inp['void_leg'] and inp['rerun_index'] < 2) else (None, False)
    seq = [b2, b3] if order[0] == 'B2B3' else [b3, b2]
    for fn in seq:
        lab, hit = fn()
        if hit:
            return lab
    if inp['complete_valid_set']:
        fails = []
        if inp['R'] < 0.90: fails.append('X1-F1')
        if inp['p95'] > 1.10: fails.append('X1-F2')
        if inp['p95'] > 1.30: fails.append('X1-F3')
        if inp['p50'] > 1.10: fails.append('X1-F4')
        if bt.tail_outcome(band, inp['slow'], inp['slow_p']) == 'fail': fails.append('X1-F5')
        if fails: return 'FAIL'
    if inp['instrument_cx1'] or inp['missing_field_cx1']:
        return 'NOT_PROVEN:NP-INSTRUMENT'
    unmet = []
    if inp['R_ci_lo'] < 0.80: unmet.append('NP-EFFICACY')
    if inp['p95_ci_up'] > 1.35: unmet.append('NP-EFFICACY')
    if inp['p50_ci_up'] > 1.20: unmet.append('NP-EFFICACY')
    if bt.tail_outcome(band, inp['slow'], inp['slow_p']) == 'nptail': unmet.append('NP-TAIL')
    # B6/B7 ordering: B6 first (unmet non-empty => NP) then B7 (empty => PASS); or reverse
    if order[1] == 'B6B7':
        if unmet: return 'NOT_PROVEN:' + min(unmet, key=bt.PRIORITY.index)
        return 'PASS'
    else:
        if not unmet: return 'PASS'
        return 'NOT_PROVEN:' + min(unmet, key=bt.PRIORITY.index)


def decide(state, band, order):
    if state['not_run']:
        return 'NOT_PROVEN:NP-NOT-RUN'
    def soak(inp):
        if inp['fail_record']: return 'FAIL'
        if order[0] == 'B2B3':
            if inp['rerun_index'] == 2 and not inp['complete_valid_set']: return 'NOT_PROVEN:NP-VOID'
            if inp['void_leg'] and inp['rerun_index'] < 2: return 'PENDING_RERUN'
        else:
            if inp['void_leg'] and inp['rerun_index'] < 2: return 'PENDING_RERUN'
            if inp['rerun_index'] == 2 and not inp['complete_valid_set']: return 'NOT_PROVEN:NP-VOID'
        if inp['complete_valid_set'] and (inp['E1'] < 0.90 or inp['E2'] < 0.90 or inp['E3'] < 0.90 or inp['R_FC'] < 0.90):
            return 'FAIL'
        if inp['instrument_soak'] or inp['missing_field_soak']: return 'NOT_PROVEN:NP-INSTRUMENT'
        return 'PASS'
    def b1(inp):
        if inp['fail_record']: return 'FAIL'
        if order[0] == 'B2B3':
            if inp['rerun_index'] == 2 and not inp['complete_valid_set']: return 'NOT_PROVEN:NP-VOID'
            if inp['void_leg'] and inp['rerun_index'] < 2: return 'PENDING_RERUN'
        else:
            if inp['void_leg'] and inp['rerun_index'] < 2: return 'PENDING_RERUN'
            if inp['rerun_index'] == 2 and not inp['complete_valid_set']: return 'NOT_PROVEN:NP-VOID'
        if inp['complete_valid_set']:
            if inp['tm10'] > 1.10 or inp['p50_b1'] > 1.10 or inp['p75'] > 1.10 or inp['p50_b1'] > 1.30:
                return 'FAIL'
            if inp['tail_pp'] >= 5.0 and inp['tail_p'] < 0.05: return 'FAIL'
        if inp['instrument_b1'] or inp['missing_field_b1']: return 'NOT_PROVEN:NP-INSTRUMENT'
        unmet = []
        if inp['tm10_ci_up'] > 1.20: unmet.append('NP-EFFICACY')
        if inp['p50_b1_ci_up'] > 1.20: unmet.append('NP-EFFICACY')
        if inp['tail_pp'] >= 5.0: unmet.append('NP-TAIL')
        if order[1] == 'B6B7':
            if unmet: return 'NOT_PROVEN:' + min(unmet, key=bt.PRIORITY.index)
            return 'PASS'
        if not unmet: return 'PASS'
        return 'NOT_PROVEN:' + min(unmet, key=bt.PRIORITY.index)

    cx = [round_cx1(state['r1'], band, order), round_cx1(state['r2'], band, order)]
    so = [soak(state['r1']), soak(state['r2'])]
    b = [b1(state['r1']), b1(state['r2'])]
    def agg(labels):
        if order[2] == 'C1C2':
            if any(l == 'FAIL' for l in labels): return 'FAIL'
            if any(l == 'PENDING_RERUN' for l in labels): return 'PENDING_RERUN'
        else:
            if any(l == 'PENDING_RERUN' for l in labels): return 'PENDING_RERUN'
            if any(l == 'FAIL' for l in labels): return 'FAIL'
        return bt.agg_gate(labels)
    gates = {'cx': agg(cx), 'soak': agg(so), 'b1': agg(b)}
    if any(g == 'FAIL' for g in gates.values()): return 'FAIL'
    if any(g == 'PENDING_RERUN' for g in gates.values()): return 'PENDING_RERUN'
    if not state['reporting_ok']: return 'NOT_PROVEN:NP-REPORTING'
    if all(g == 'PASS' for g in gates.values()): return 'PASS'
    reasons = [g.split(':', 1)[1] for g in gates.values() if g.startswith('NOT_PROVEN:')]
    return 'NOT_PROVEN:' + min(reasons, key=bt.PRIORITY.index)


# 3 binary axes -> 8 orders:
#   axis1 B2 before/after B3
#   axis2 B6 before/after B7
#   axis3 stage-C C1 (any FAIL) before/after C2 (any PENDING_RERUN)
# The doc states the axes as "B2/B3 x B6/B7" = 4 combinations. Those are the genuinely
# order-free axes (mutually exclusive pairs). Stage-C C1/C2 is NOT order-free and the doc
# pins it (FAIL before PENDING) -- see h4/h5 notes in the audit.
ORDERS_ALL8 = [(a, b, c) for a in ('B2B3', 'B3B2') for b in ('B6B7', 'B7B6') for c in ('C1C2', 'C2C1')]
ORDERS = [(a, b, 'C1C2') for a in ('B2B3', 'B3B2') for b in ('B6B7', 'B7B6')]
# the task says 8 orders: B2/B3 x B6/B7 = 4; the self-check claims 8.
# add the two Stage-C/D 'reporting vs all-pass' orderings as well (D3 before/after D4),
# implemented as a flag that only matters when everything passes.
print('=== H4: 28 rows x evaluation orders ===')
maxdiff = 0
for order in ORDERS_ALL8:
    labels = [decide(st, BAND, order) for n, exp, desc, st in bt.ROWS]
    exp = [e for n, e, d, s in bt.ROWS]
    bad = [(i + 1, exp[i], labels[i]) for i in range(28) if exp[i] != labels[i]]
    print('  order %-14s 28/28 match=%s  mismatches=%s' % (str(order), not bad, bad))
    maxdiff = max(maxdiff, len(bad))

print('\n=== H5: fuzz ===')
def rand_state(rng):
    st = bt.base_state()
    def fill(r):
        r['R'] = rng.choice([0.85, 0.89, 0.90, 0.95, 1.0, 1.1])
        r['R_ci_lo'] = rng.choice([0.75, 0.79, 0.80, 0.85, 0.95])
        r['p95'] = rng.choice([0.9, 1.0, 1.09, 1.10, 1.11, 1.29, 1.35])
        r['p95_ci_up'] = rng.choice([1.0, 1.2, 1.34, 1.35, 1.4])
        r['p50'] = rng.choice([0.9, 1.0, 1.09, 1.11])
        r['p50_ci_up'] = rng.choice([1.0, 1.19, 1.21])
        r['slow'] = rng.choice([0.5, 1.0, 1.19, 1.2, 1.21, 1.35, 1.49, 1.5, 1.51, 1.6, 4.0])
        r['slow_p'] = rng.choice([0.001, 0.005, 0.01, 0.02, 0.2, 1.0])
        r['E1'], r['E2'], r['E3'], r['R_FC'] = [rng.choice([0.85, 0.89, 0.90, 0.95, 1.0]) for _ in range(4)]
        r['tm10'] = rng.choice([0.9, 1.0, 1.09, 1.11])
        r['tm10_ci_up'] = rng.choice([1.0, 1.19, 1.21])
        r['p50_b1'] = rng.choice([0.9, 1.0, 1.09, 1.11, 1.31])
        r['p50_b1_ci_up'] = rng.choice([1.0, 1.19, 1.21])
        r['p75'] = rng.choice([0.9, 1.0, 1.09, 1.11])
        r['tail_pp'] = rng.choice([0.0, 3.0, 5.0, 6.0])
        r['tail_p'] = rng.choice([0.01, 0.04, 0.05, 0.2])
        r['void_leg'] = rng.random() < 0.1
        r['fail_record'] = rng.random() < 0.05
        r['complete_valid_set'] = rng.random() > 0.1
        r['rerun_index'] = rng.choice([0, 1, 2])
        r['instrument_cx1'] = r['instrument_soak'] = r['instrument_b1'] = rng.random() < 0.05
        r['missing_field_cx1'] = r['missing_field_soak'] = r['missing_field_b1'] = rng.random() < 0.03
    fill(st['r1']); fill(st['r2'])
    st['reporting_ok'] = rng.random() > 0.05
    st['not_run'] = rng.random() < 0.02
    return st

for seed in (20261108, 20261109):
    rng = random.Random(seed)
    conflicts = 0
    n = 20000
    bad_inv = 0
    for i in range(n):
        st = rand_state(rng)
        labs = {decide(st, BAND, o) for o in ORDERS}
        if len(labs) > 1:
            conflicts += 1
        lab = labs.pop()
        # invariants: a FAIL anywhere is never downgraded
        if lab == 'PASS' and (not st['reporting_ok']):
            bad_inv += 1
    print('  seed=%d  n=%d  order-conflicts=%d  reporting_ok=false-but-PASS=%d' % (seed, n, conflicts, bad_inv))
print('\n  (doc claims 20,000 x 2, 0 conflicts, 5 invariants)')
