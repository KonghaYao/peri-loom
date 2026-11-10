#!/usr/bin/env python3
"""B1/B2: literal implementation of the NP-TAIL band parsed FROM THE DOCUMENT TEXT,
then run the §6.2 28-row truth table against v6 and v5 bands.

Band parsing is text-driven (not hardcoded): we extract the `concurrency_x1.rule`
string from each document's appendix-C op O03 and derive:
    pass_le      : slow <= pass_le  -> criterion satisfied
    catastrophe  : slow >  hi and p < alpha -> FAIL (B4, before reduction)
    band         : v6 = "slow > lo, no upper bound"
                   v5 = "lo < slow <= hi"
B2 also proves §6.2 is byte-identical between v5 and v6.
"""
import json
import re
import sys

V5 = '/private/tmp/r84-spec/r84-criteria-delta-v5.md'
V6 = '/private/tmp/r84-spec/r84-criteria-delta-v6.md'
PRIORITY = ['NP-REPORTING', 'NP-VOID', 'NP-INSTRUMENT', 'NP-NOT-RUN', 'NP-TAIL', 'NP-EFFICACY']


# ---------------------------------------------------------------- band parsing
def extract_rule_text(path):
    """Locate the concurrency_x1 'rule' string in the appendix-C op block."""
    s = open(path, encoding='utf-8').read()
    blocks = re.findall(r'```json\n(.*?)```', s, re.S)
    plan = json.loads(blocks[5])
    for op in plan['operations']:
        if op.get('path') == 'performance.gates.concurrency_x1':
            return op['value']['rule']
    raise RuntimeError('concurrency_x1 op not found in %s' % path)


def parse_band(rule, tag):
    print('  [%s] rule text (NP-TAIL segment):' % tag)
    # isolate the slow_rate part
    i = rule.find('slow_rate')
    print('      ...%s' % rule[i:i + 260].replace('\n', ' '))
    pass_le = None
    m = re.search(r'slow_rate 比\s*<=\s*([0-9.]+)\s*通过', rule)
    if m:
        pass_le = float(m.group(1))
    hi = None
    alpha = None
    m = re.search(r'>\s*([0-9.]+)\s*且单侧 Fisher p\s*<\s*([0-9.]+)\s*判 FAIL', rule)
    if m:
        hi, alpha = float(m.group(1)), float(m.group(2))
    # v6 form: "其余 slow_rate 比 > 1.20（...）一律记 NOT_PROVEN(NP-TAIL)，该带没有上界"
    v6m = re.search(r'其余 slow_rate 比\s*>\s*([0-9.]+).*?该带没有上界', rule, re.S)
    v6_form = bool(v6m)
    # v5 form: "(1.20,1.50]"  /  "1.20 < 比 <= 1.50"
    m5 = re.search(r'\(\s*([0-9.]+)\s*,\s*([0-9.]+)\s*\]', rule)
    m5b = re.search(r'([0-9.]+)\s*<\s*比\s*<=\s*([0-9.]+)', rule)
    band_lo = band_hi = None
    if v6m:
        band_lo = float(v6m.group(1))
    if m5:
        band_lo, band_hi = float(m5.group(1)), float(m5.group(2))
    elif m5b:
        band_lo, band_hi = float(m5b.group(1)), float(m5b.group(2))
    pred = {
        'pass_le': pass_le,
        'cat_hi': hi,
        'cat_alpha': alpha,
        'band_lo': band_lo,
        'band_hi': None if v6_form else band_hi,
        'form': 'v6-unbounded' if v6_form else 'v5-closed-open',
    }
    print('      parsed: pass_le=%s  catastrophe=(slow>%s and p<%s)  band=(%s, %s]' % (
        pred['pass_le'], pred['cat_hi'], pred['cat_alpha'],
        pred['band_lo'],
        'inf' if pred['band_hi'] is None else pred['band_hi']))
    if pred['pass_le'] is None or pred['cat_hi'] is None:
        raise RuntimeError('band parse failed for %s' % tag)
    return pred


# ---------------------------------------------------------------- gate model
def tail_outcome(band, slow, p):
    """Return one of: 'pass' (criterion satisfied / no unmet item),
                      'fail' (catastrophe gate B4), 'nptail' (unmet NP-TAIL)."""
    # B4 catastrophe first (spec: X1-F5 evaluated in B4, before B6 reduction)
    if slow > band['cat_hi'] and p < band['cat_alpha']:
        return 'fail'
    if slow <= band['pass_le']:
        return 'pass'
    lo = band['band_lo']
    hi = band['band_hi']
    if hi is None:
        return 'nptail' if slow > lo else 'pass'
    return 'nptail' if (lo < slow <= hi) else 'pass'


def round_cx1(inp, band):
    """Stage B for concurrency_x1, one round."""
    if inp['fail_record']:
        return 'FAIL'
    if inp['rerun_index'] == 2 and not inp['complete_valid_set']:
        return 'NOT_PROVEN:NP-VOID'
    if inp['void_leg'] and inp['rerun_index'] < 2:
        return 'PENDING_RERUN'
    # B4 FAIL_cond
    if inp['complete_valid_set']:
        fails = []
        if inp['R'] < 0.90:
            fails.append('X1-F1')
        if inp['p95'] > 1.10:
            fails.append('X1-F2')
        if inp['p95'] > 1.30:
            fails.append('X1-F3')
        if inp['p50'] > 1.10:
            fails.append('X1-F4')
        t = tail_outcome(band, inp['slow'], inp['slow_p'])
        if t == 'fail':
            fails.append('X1-F5')
        if fails:
            return 'FAIL'
    if inp['instrument_cx1'] or inp['missing_field_cx1']:
        return 'NOT_PROVEN:NP-INSTRUMENT'
    # B6 unmet
    unmet = []
    if inp['R_ci_lo'] < 0.80:
        unmet.append('NP-EFFICACY')
    if inp['p95_ci_up'] > 1.35:
        unmet.append('NP-EFFICACY')
    if inp['p50_ci_up'] > 1.20:
        unmet.append('NP-EFFICACY')
    if tail_outcome(band, inp['slow'], inp['slow_p']) == 'nptail':
        unmet.append('NP-TAIL')
    if unmet:
        return 'NOT_PROVEN:' + min(unmet, key=PRIORITY.index)
    return 'PASS'


def round_soak(inp):
    if inp['fail_record']:
        return 'FAIL'
    if inp['rerun_index'] == 2 and not inp['complete_valid_set']:
        return 'NOT_PROVEN:NP-VOID'
    if inp['void_leg'] and inp['rerun_index'] < 2:
        return 'PENDING_RERUN'
    if inp['complete_valid_set']:
        if (inp['E1'] < 0.90 or inp['E2'] < 0.90 or inp['E3'] < 0.90 or inp['R_FC'] < 0.90):
            return 'FAIL'
    if inp['instrument_soak'] or inp['missing_field_soak']:
        return 'NOT_PROVEN:NP-INSTRUMENT'
    return 'PASS'   # soak has no CI/tail clause; FAIL_cond is exhaustive


def round_b1(inp):
    if inp['fail_record']:
        return 'FAIL'
    if inp['rerun_index'] == 2 and not inp['complete_valid_set']:
        return 'NOT_PROVEN:NP-VOID'
    if inp['void_leg'] and inp['rerun_index'] < 2:
        return 'PENDING_RERUN'
    if inp['complete_valid_set']:
        if inp['tm10'] > 1.10:
            return 'FAIL'
        if inp['p50_b1'] > 1.10:
            return 'FAIL'
        if inp['p75'] > 1.10:
            return 'FAIL'
        if inp['p50_b1'] > 1.30:
            return 'FAIL'
        if inp['tail_pp'] >= 5.0 and inp['tail_p'] < 0.05:
            return 'FAIL'
    if inp['instrument_b1'] or inp['missing_field_b1']:
        return 'NOT_PROVEN:NP-INSTRUMENT'
    unmet = []
    if inp['tm10_ci_up'] > 1.20:
        unmet.append('NP-EFFICACY')
    if inp['p50_b1_ci_up'] > 1.20:
        unmet.append('NP-EFFICACY')
    if inp['tail_pp'] >= 5.0:
        unmet.append('NP-TAIL')
    if unmet:
        return 'NOT_PROVEN:' + min(unmet, key=PRIORITY.index)
    return 'PASS'


def agg_gate(labels, merged_ok=True):
    """Stage C. merged_ok only meaningful for gates that HAVE a merged clause
    (only concurrency_x1 does; C4 fires only when merged consistency fails)."""
    if any(l == 'FAIL' for l in labels):
        return 'FAIL'
    if any(l == 'PENDING_RERUN' for l in labels):
        return 'PENDING_RERUN'
    if all(l == 'PASS' for l in labels):
        return 'PASS' if merged_ok else 'NOT_PROVEN:NP-EFFICACY'
    reasons = []
    for l in labels:
        if l.startswith('NOT_PROVEN:'):
            reasons.append(l.split(':', 1)[1])
    if not reasons:
        raise RuntimeError('C5 with no NOT_PROVEN reason: %r' % (labels,))
    return 'NOT_PROVEN:' + min(reasons, key=PRIORITY.index)


def decide(state, band):
    """Stage A -> D."""
    if state['not_run']:
        return 'NOT_PROVEN:NP-NOT-RUN'
    cx = [round_cx1(state['r1'], band), round_cx1(state['r2'], band)]
    so = [round_soak(state['r1']), round_soak(state['r2'])]
    b1 = [round_b1(state['r1']), round_b1(state['r2'])]
    gates = {'concurrency_x1': agg_gate(cx), 'soak': agg_gate(so),
             'non_inferiority_latency': agg_gate(b1)}
    if any(g == 'FAIL' for g in gates.values()):
        return 'FAIL'
    if any(g == 'PENDING_RERUN' for g in gates.values()):
        return 'PENDING_RERUN'
    if not state['reporting_ok']:
        return 'NOT_PROVEN:NP-REPORTING'
    if all(g == 'PASS' for g in gates.values()):
        return 'PASS'
    reasons = [g.split(':', 1)[1] for g in gates.values() if g.startswith('NOT_PROVEN:')]
    return 'NOT_PROVEN:' + min(reasons, key=PRIORITY.index)


# ---------------------------------------------------------------- row inputs
def default_round():
    return {
        'R': 1.00, 'R_ci_lo': 0.93, 'R_ci_hi': 1.04,
        'p95': 1.00, 'p95_ci_lo': 0.92, 'p95_ci_up': 1.10,
        'p50': 1.00, 'p50_ci_up': 1.08,
        'slow': 1.00, 'slow_p': 1.0,
        'E1': 1.00, 'E2': 1.00, 'E3': 1.00, 'R_FC': 1.00,
        'tm10': 1.00, 'tm10_ci_up': 1.10, 'p50_b1': 1.00, 'p50_b1_ci_up': 1.08,
        'p75': 1.00, 'tail_pp': 0.0, 'tail_p': 1.0,
        'void_leg': False, 'fail_record': False, 'complete_valid_set': True,
        'rerun_index': 0,
        # B5 scope: instrument_limited only hits the gates that SHARE the X1S legs
        # (concurrency_x1 + soak). non_inferiority_latency has its own legs.
        'instrument_cx1': False, 'instrument_soak': False, 'instrument_b1': False,
        'missing_field_cx1': False, 'missing_field_soak': False, 'missing_field_b1': False,
    }


def base_state():
    return {'r1': default_round(), 'r2': default_round(),
            'reporting_ok': True, 'not_run': False}


ROWS = []


def row(n, expect, desc, mutate):
    st = base_state()
    mutate(st)
    ROWS.append((n, expect, desc, st))


row(1, 'PASS', '全部取默认 PASS 值', lambda s: None)
row(2, 'FAIL', 'p95=1.12, CI=[0.99,1.26] (r1)',
    lambda s: s['r1'].update(p95=1.12, p95_ci_lo=0.99, p95_ci_up=1.26))
row(3, 'NOT_PROVEN:NP-EFFICACY', 'p95=1.08, CI=[0.99,1.40]',
    lambda s: s['r1'].update(p95=1.08, p95_ci_lo=0.99, p95_ci_up=1.40))
row(4, 'NOT_PROVEN:NP-TAIL', 'slow=1.35', lambda s: s['r1'].update(slow=1.35, slow_p=1.0))
row(5, 'FAIL', 'slow=1.60, p=0.005', lambda s: s['r1'].update(slow=1.60, slow_p=0.005))
row(6, 'NOT_PROVEN:NP-TAIL', 'slow=1.60, p=0.02', lambda s: s['r1'].update(slow=1.60, slow_p=0.02))
row(7, 'FAIL', 'R1=0.895', lambda s: s['r1'].update(R=0.895))
row(8, 'NOT_PROVEN:NP-EFFICACY', 'R=0.905 两轮, CI 下界=0.78',
    lambda s: [s['r1'].update(R=0.905, R_ci_lo=0.78), s['r2'].update(R=0.905, R_ci_lo=0.78)])
row(9, 'FAIL', 'soak E1(r1)=0.895', lambda s: s['r1'].update(E1=0.895))
row(10, 'FAIL', 'soak E1(r1)=0.930, E3(r1)=0.885', lambda s: s['r1'].update(E1=0.930, E3=0.885))
def _instr(s):
    s['r1'].update(instrument_cx1=True, instrument_soak=True)
row(11, 'NOT_PROVEN:NP-INSTRUMENT', 'instrument_limited(r1)（B5 只作用于 cx1+soak）', _instr)
row(12, 'FAIL', 'instrument_limited(r1) + R1=0.88',
    lambda s: s['r1'].update(instrument_cx1=True, instrument_soak=True, R=0.88))
row(13, 'NOT_PROVEN:NP-VOID', '槽位作废达 2 次重跑（无 fail 记录）',
    lambda s: s['r1'].update(rerun_index=2, complete_valid_set=False))
row(14, 'NOT_PROVEN:NP-EFFICACY', 'B1 tm10=1.05, CI 上界=1.25',
    lambda s: s['r1'].update(tm10=1.05, tm10_ci_up=1.25))
row(15, 'FAIL', 'B1 p75=1.15 (tm10=1.02)', lambda s: s['r1'].update(p75=1.15, tm10=1.02))
row(16, 'NOT_PROVEN:NP-REPORTING', '缺 CC-3（其余全 PASS）', lambda s: s.update(reporting_ok=False))
row(17, 'NOT_PROVEN:NP-TAIL', 'B1 尾率差=+6pp, p=0.20',
    lambda s: s['r1'].update(tail_pp=6.0, tail_p=0.20))
row(18, 'FAIL', 'p95=1.29', lambda s: s['r1'].update(p95=1.29))
row(19, 'FAIL', 'F slow=0.40 / C slow=0.10 (比 4.00, p<0.01)',
    lambda s: s['r1'].update(slow=4.00, slow_p=0.001))
row(20, 'NOT_PROVEN:NP-INSTRUMENT', '两臂 slow 均 0.40 (比 1.00) — V10 (C>0.35)',
    lambda s: s['r1'].update(slow=1.00, slow_p=1.0, instrument_cx1=True, instrument_soak=True))
row(21, 'FAIL', 'X1 p50=1.15', lambda s: s['r1'].update(p50=1.15))
row(22, 'FAIL', 'B1 p50=1.20 (tm10=1.08, CI=1.15)',
    lambda s: s['r1'].update(p50_b1=1.20, p50_b1_ci_up=1.15, tm10=1.08))
row(23, 'NOT_PROVEN:NP-NOT-RUN', 'not_run', lambda s: s.update(not_run=True))
row(24, 'NOT_PROVEN:NP-INSTRUMENT', '采集缺失 duration_ns（X1S 字段 → cx1+soak）',
    lambda s: [s['r1'].update(missing_field_cx1=True, missing_field_soak=True),
               s['r2'].update(missing_field_cx1=True, missing_field_soak=True)])
row(25, 'NOT_PROVEN:NP-TAIL', 'p95_CI=1.40 且 slow=1.30 (单轮)',
    lambda s: s['r1'].update(p95_ci_up=1.40, slow=1.30))
row(26, 'NOT_PROVEN:NP-TAIL', 'B1 CI 超阈 + 尾率 +6pp p=0.20',
    lambda s: s['r1'].update(tm10=1.05, tm10_ci_up=1.25, tail_pp=6.0, tail_p=0.20))
row(27, 'PENDING_RERUN', 'soak 某腿 1 条 429 (rerun_index=0)',
    lambda s: s['r1'].update(void_leg=True, rerun_index=0))
row(28, 'NOT_PROVEN:NP-VOID', 'soak 同腿 429 且 rerun_index=2',
    lambda s: s['r1'].update(void_leg=True, rerun_index=2, complete_valid_set=False))


def run(band, tag):
    print('=== running 28-row truth table against %s band ===' % tag)
    ok = 0
    diffs = []
    for n, expect, desc, st in ROWS:
        got = decide(st, band)
        good = (got == expect)
        ok += good
        if not good:
            diffs.append((n, expect, got, desc))
            print('  row %2d  EXPECT %-26s GOT %-26s  <-- MISMATCH  (%s)' % (n, expect, got, desc))
    print('  %s RESULT: %d/28 match' % (tag, ok))
    return ok, diffs


if __name__ == '__main__':
    print('=== B0: parse the band literally from each document ===')
    r5 = extract_rule_text(V5)
    r6 = extract_rule_text(V6)
    b5 = parse_band(r5, 'v5')
    b6 = parse_band(r6, 'v6')

    print('\n=== thresholds must be character-identical (1.20/1.50/0.01) ===')
    for k in ('pass_le', 'cat_hi', 'cat_alpha'):
        print('  %-10s v5=%s v6=%s  equal=%s' % (k, b5[k], b6[k], b5[k] == b6[k]))

    print()
    ok6, d6 = run(b6, 'v6')
    print()
    ok5, d5 = run(b5, 'v5')

    print('\n=== B1 verdict ===')
    print('  v6: %d/28  (required 28/28)  -> %s' % (ok6, 'PASS' if ok6 == 28 else 'FAIL'))
    print('  v5: %d/28  (required 27/28)  -> %s' % (ok5, 'PASS' if ok5 == 27 else 'FAIL'))
    print('  v5 differences: %s' % ([(n, e, g) for n, e, g, d in d5],))
    print('  only-difference-is-row-6: %s' % ([n for n, e, g, d in d5] == [6]))
    if d5:
        print('  row6 detail: expected=%s got=%s  (%s)' % (d5[0][1], d5[0][2], d5[0][3]))
        print('  => v5 literal implementation gives PASS for slow=1.60,p=0.02 (self-contradiction vs its own truth table)')

    print('\n=== B2: §6.2 truth table byte-identical? ===')
    import hashlib
    def sect(path, start_marker, end_marker):
        s = open(path, encoding='utf-8').read()
        i = s.index(start_marker)
        j = s.index(end_marker, i)
        return s[i:j]
    t5 = sect(V5, '### 6.2 真值表', '**唯一性论证')
    t6 = sect(V6, '### 6.2 真值表', '**唯一性论证')
    print('  v5 §6.2 bytes=%d sha256=%s' % (len(t5), hashlib.sha256(t5.encode()).hexdigest()[:32]))
    print('  v6 §6.2 bytes=%d sha256=%s' % (len(t6), hashlib.sha256(t6.encode()).hexdigest()[:32]))
    print('  byte-identical: %s' % (t5 == t6))
    for tok in ('1.20', '1.50', '0.01', '1.30', '1.35', '1.10'):
        print('  token %-5s v5_count=%d v6_count=%d' % (tok, t5.count(tok), t6.count(tok)))
