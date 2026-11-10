#!/usr/bin/env python3
"""H6: falsifiability of the 24 post_merge_assertions.
Own mutation set: >=2 per assertion, 24/24 coverage; A22 additionally 3 BOGUS + 3 DEL.
A mutation "FLIPS" if the TARGET assertion evaluates False afterwards."""
import sys, json, copy
sys.path.insert(0, 'scripts')
from v6merge import build
from asrt import run_assertions

BASE = '/private/tmp/r83-construction/wt/docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive/criteria.json'
R83 = json.load(open(BASE, encoding='utf-8'))
R6, OPS, plan, blocks = build('/private/tmp/r84-spec/r84-criteria-delta-v6.md', BASE, verbose=False)
THR = blocks[4]['thresholds']
ASRT = plan['post_merge_assertions']
BY = {a['id']: a for a in ASRT}


def run(tree, ops):
    return run_assertions(tree, R83, THR, ops, ASRT, verbose=False)


M = []  # (id, name, fn(tree, ops) -> (tree, ops))


def add(aid, name, fn):
    M.append((aid, name, fn))


def setp(path, val):
    def f(t, o):
        cur = t
        parts = path.split('.')
        for p in parts[:-1]:
            cur = cur[p]
        cur[parts[-1]] = copy.deepcopy(val)
        return t, o
    return f


def append(path, val):
    def f(t, o):
        cur = t
        for p in path.split('.'):
            cur = cur[p]
        cur.append(copy.deepcopy(val))
        return t, o
    return f


def delp(path):
    def f(t, o):
        cur = t
        parts = path.split('.')
        for p in parts[:-1]:
            cur = cur[p]
        del cur[parts[-1]]
        return t, o
    return f


def editstr(path, old, new):
    def f(t, o):
        cur = t
        for p in path.split('.'):
            cur = cur[p]
        assert old in cur, (path, old)
        cur = cur.replace(old, new)
        # write back
        c2 = t
        parts = path.split('.')
        for p in parts[:-1]:
            c2 = c2[p]
        c2[parts[-1]] = cur
        return t, o
    return f

# A01
add('A01', 'duplicate add op (seq fails)', lambda t, o: (t, o + [copy.deepcopy([x for x in o if x['op'] == 'add'][0])]))
add('A01', 'non-JSON value (tuple) in tree', lambda t, o: (dict(t, round=(1, 2)), o))
# A02
add('A02', 'extra rule_dispatch key', lambda t, o: (t['performance']['gates']['non_inferiority_latency']['rule_dispatch'].__setitem__('X9', 'rule_x'), o)[0] and (t, o) or (t, o))
add('A02', 'rule_dispatch value renamed', lambda t, o: (t['performance']['gates']['non_inferiority_latency']['rule_dispatch'].__setitem__('B1.batch-20 json', 'rule_x'), o))
# A03
add('A03', 'x1_ci_lower 0.80->0.79', setp('performance.thresholds.x1_ci_lower', 0.79))
add('A03', 'retention_band 0.10->0.12', setp('performance.thresholds.retention_band', 0.12))
# A04
add('A04', 'CC-6 text +1 char', lambda t, o: (t['performance']['conclusion_ceiling_display']['items'][5].__setitem__('text', t['performance']['conclusion_ceiling_display']['items'][5]['text'] + '。'), o))
add('A04', 'block_bytes 1335->1336', setp('performance.conclusion_ceiling_display.block_bytes', 1336))
# A05
add('A05', 'percentile definition changed', setp('performance.statistics.percentile', 'nearest-rank'))
add('A05', 'statistics_v84.percentile_definition changed', setp('performance.statistics_v84.percentile_definition', 'nearest-rank'))
# A06
add('A06', 'second nearest-rank inserted', setp('performance.gates.soak.pacing_rule', 'nearest-rank'))
def _move_nr(t, o):
    v = t['performance']['statistics_v84'].pop('legacy_mode_note')
    t['performance']['statistics_v84']['legacy_mode_note_moved'] = v   # count stays 1, path changes
    return t, o
add('A06', 'nearest-rank moved to another key', _move_nr)
# A07
add('A07', 'void_conditions_v84 += 1', append('performance.void_conditions_v84', {'id': 'V99'}))
add('A07', 'instrument_conditions_v84 deleted', lambda t, o: (t['performance'].__setitem__('instrument_conditions_v84', []), o))
# A08
add('A08', 'V10 kind -> void', setp('performance.instrument_conditions_v84[0].kind', 'void') if False else
    (lambda t, o: (t['performance']['instrument_conditions_v84'][0].__setitem__('kind', 'void'), o)))
add('A08', 'V10 id -> V11', lambda t, o: (t['performance']['instrument_conditions_v84'][0].__setitem__('id', 'V11'), o))
# A09
add('A09', 'soak.pass_function +1 space', editstr('performance.gates.soak', '', '') if False else
    (lambda t, o: (t['performance']['gates']['soak'].__setitem__('pass_function', t['performance']['gates']['soak']['pass_function'] + ' '), o)))
add('A09', 'soak.pass_function word changed', lambda t, o: (t['performance']['gates']['soak'].__setitem__('pass_function', t['performance']['gates']['soak']['pass_function'].replace('PASS', 'PASSED')), o))
# A10
add('A10', 'soak.driver changed', lambda t, o: (t['performance']['gates']['soak'].__setitem__('driver', t['performance']['gates']['soak']['driver'] + 'x'), o))
add('A10', 'soak.driver truncated', lambda t, o: (t['performance']['gates']['soak'].__setitem__('driver', 'x'), o))
# A11
add('A11', 'retest_rule changed', lambda t, o: (t['performance']['verdict_rules'].__setitem__('retest_rule', 'x'), o))
add('A11', 'retest_rule +1 char', lambda t, o: (t['performance']['verdict_rules'].__setitem__('retest_rule', t['performance']['verdict_rules']['retest_rule'] + ' '), o))
# A12
add('A12', 'fail_conditions += 1', append('performance.fail_conditions', 'x'))
add('A12', 'void_conditions truncated', lambda t, o: (t['performance'].__setitem__('void_conditions', t['performance']['void_conditions'][:8]), o))
# A13
add('A13', 'retest_rule_addendum: 不是 void removed',
    lambda t, o: (t['performance']['verdict_rules_addendum_v84'].__setitem__('retest_rule_addendum', t['performance']['verdict_rules_addendum_v84']['retest_rule_addendum'].replace('不是 void', '不适用')), o))
add('A13', 'retest_rule_addendum: V10 removed',
    lambda t, o: (t['performance']['verdict_rules_addendum_v84'].__setitem__('retest_rule_addendum', t['performance']['verdict_rules_addendum_v84']['retest_rule_addendum'].replace('V10', 'V99')), o))
# A14
add('A14', 'round_rules[6] regains approval phrase',
    lambda t, o: (t['verdict']['round_rules'].__setitem__(6, t['verdict']['round_rules'][6] + ' 只有协调者显式批准'), o))
add('A14', 'round_rules[6] loses 不得合入',
    lambda t, o: (t['verdict']['round_rules'].__setitem__(6, t['verdict']['round_rules'][6].replace('不得合入', '')), o))
# A15
add('A15', 'scenarios[3].timed_samples_per_leg -> 59', lambda t, o: (t['performance']['scenarios'][3].__setitem__('timed_samples_per_leg', 59), o))
add('A15', 'revision_4 B1_timed_per_leg -> 59', setp('revision_4.numeric_authority.sample_sizes.B1_timed_per_leg', 59))
# A16
add('A16', 'superseded_by prefix', lambda t, o: (t['revision_3']['numeric_authority'].__setitem__('sample_sizes_superseded_by', 'revision_5'), o))
add('A16', 'superseded_by emptied', lambda t, o: (t['revision_3']['numeric_authority'].__setitem__('sample_sizes_superseded_by', ''), o))
# A17
add('A17', 'manifest dangling path', lambda t, o: (t['performance']['threshold_manifest'].append({'id': 'PX', 'path': 'no.such.path'}), o))
add('A17', 'manifest entry deleted', lambda t, o: (t['performance']['threshold_manifest'].pop(), o))
# A18
add('A18', 'superseded_paths replaced', setp('verdict.merge_policy_override_v84.superseded_paths', ['other']))
add('A18', 'priority prefix changed', setp('verdict.merge_policy_override_v84.priority', 'x'))
# A19
add('A19', 'residual phrase planted in soak.rule',
    lambda t, o: (t['performance']['gates']['soak'].__setitem__('rule', t['performance']['gates']['soak']['rule'] + ' 只有协调者显式批准'), o))
add('A19', 'residual phrase planted in cx1.note',
    lambda t, o: (t['performance']['gates']['concurrency_x1'].__setitem__('note', t['performance']['gates']['concurrency_x1']['note'] + ' 只有协调者显式批准'), o))
# A20
add('A20', 'cx1.level deleted', lambda t, o: (t['performance']['gates']['concurrency_x1'].pop('level'), o))
add('A20', 'soak.pacing_rule deleted', lambda t, o: (t['performance']['gates']['soak'].pop('pacing_rule'), o))
# A21 (3)
add('A21', 'swap NP-TAIL/NP-EFFICACY', lambda t, o: (t['performance']['statistics_v84'].__setitem__('reason_priority', ['NP-REPORTING','NP-VOID','NP-INSTRUMENT','NP-NOT-RUN','NP-EFFICACY','NP-TAIL']), o))
add('A21', 'soak closure gains NP-TAIL', lambda t, o: (t['performance']['statistics_v84']['gate_reason_closure'].__setitem__('soak', ['NP-VOID','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL']), o))
add('A21', 'one ID deleted', lambda t, o: (t['performance']['statistics_v84'].__setitem__('reason_priority', ['NP-REPORTING','NP-VOID','NP-INSTRUMENT','NP-NOT-RUN','NP-TAIL']), o))
# A22 (6: 3 BOGUS + 3 DEL)
add('A22', 'cx1 BOGUS', lambda t, o: (t['performance']['gates']['concurrency_x1'].__setitem__('not_proven_reasons', ['BOGUS']), o))
add('A22', 'soak BOGUS', lambda t, o: (t['performance']['gates']['soak'].__setitem__('not_proven_reasons', ['BOGUS']), o))
add('A22', 'b1 BOGUS', lambda t, o: (t['performance']['gates']['non_inferiority_latency'].__setitem__('not_proven_reasons', ['BOGUS']), o))
add('A22', 'cx1 DEL', lambda t, o: (t['performance']['gates']['concurrency_x1'].pop('not_proven_reasons'), o))
add('A22', 'soak DEL', lambda t, o: (t['performance']['gates']['soak'].pop('not_proven_reasons'), o))
add('A22', 'b1 DEL', lambda t, o: (t['performance']['gates']['non_inferiority_latency'].pop('not_proven_reasons'), o))
# A23
add('A23', 'extra delete op appended', lambda t, o: (t, o + [{'op': 'delete', 'path': 'performance.scenarios[5]'}]))
add('A23', 'one op dropped', lambda t, o: (t, o[:-1]))
# A24
add('A24', 'x1_throughput_floor -> 0.89', setp('performance.thresholds.x1_throughput_floor', 0.89))
add('A24', '41st threshold added', lambda t, o: (t['performance']['thresholds'].__setitem__('extra', 1.0), o))
# extra mutations to exceed 51 and widen coverage
add('A02', 'applies_to += X9', lambda t, o: (t['performance']['gates']['non_inferiority_latency']['applies_to'].append('X9'), o))
add('A05', 'percentile tweak', setp('performance.statistics.percentile', 'nearest-rank (linear)'))
add('A18', 'priority no longer starts with the required prefix', setp('verdict.merge_policy_override_v84.priority', 'X字段 > verdict.round_rules[*]'))
add('A24', 'x1_slow_rate_fail 1.50 -> 1.45', setp('performance.thresholds.x1_slow_rate_fail', 1.45))

print('=== H6: mutation testing ===')
print('  assertions=%d ; mutations=%d' % (len(ASRT), len(M)))
base = run(R83.__class__(R6) if False else R6, OPS)
print('  baseline all True: %s' % all(base.values()))
flipped = 0
covered = set()
fail_detail = []
for aid, name, fn in M:
    t = copy.deepcopy(R6)
    o = copy.deepcopy(OPS)
    try:
        r = fn(t, o)
        t2, o2 = r if isinstance(r, tuple) else (None, o)
        t = t2 if isinstance(t2, dict) else t   # in-place mutators return None/values
        o = o2 if o2 is not None else o
    except Exception as e:
        print('   %-4s %-46s MUTATION ERROR %s' % (aid, name, e))
        continue
    res = run(t, o)
    ok = (res.get(aid) is False)
    flipped += ok
    if ok:
        covered.add(aid)
    else:
        fail_detail.append((aid, name, res.get(aid)))
    print('   %-4s %-46s target=%s %s' % (aid, name, res.get(aid), 'FLIPPED' if ok else 'STILL_TRUE'))
print('\n  FLIPPED %d/%d ; coverage %d/%d' % (flipped, len(M), len(covered), len(ASRT)))
print('  uncovered: %s' % sorted(set(BY) - covered))
print('  STILL_TRUE: %s' % fail_detail)
