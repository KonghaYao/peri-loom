# checks/ — performance-only checker

Read-only checker for the frozen r84 performance criteria. It never starts a stack, never
builds, never measures, and never writes outside `/private/tmp`.

## Files

| file | role |
|---|---|
| `check.py` | the checker: G1–G7 + A01–A24 + legacy R83 regression pins + mutation/liveness harnesses; since v7b every evaluated group folds into one verdict, and `MERGE_ALLOWED` / the exit code read only that verdict |
| `second_impl.py` | independent second implementation of percentile / trimmed mean / leg-cluster bootstrap / Fisher |
| `thresholds.json` | **static** threshold pin: 40 values with `criteria_line` + `source`, never derived at run time |
| `check-pins.json` | sha256/lines/bytes of the frozen sources, the appendix-C block pins, the legacy expectations |
| `fixtures/make_campaign.py` | synthetic 84-leg campaign (self-test fixture; not performance evidence) |
| `fixtures/inject_arm_swap.py` | reproduces the verifier's "move one L1 C leg to arm A" injection |
| `FIX-REPORT.md` | the repair report of this round: defect → fix → before/after evidence |

## Why the pin is a separate static file

If the checker recomputed the thresholds from the merged `criteria.json` at run time, a tampered
criteria file and a tampered threshold set would move together and A03 would degenerate into
`x == x`. So `thresholds.json` is written once and compared four ways:

1. its own sha256 vs `check-pins.json`;
2. the **literal text on the recorded criteria line** vs `criteria_line_text`, plus the parsed value,
   so a moved line is caught as well;
3. `criteria.json` whole-file sha256/lines/bytes vs the pin (G1.1) — and now also every entry of
   `pins.frozen_files` (G1.9: `FREEZE.md`, the delta, both changelogs, `make_r84_criteria.py`);
4. value equality against the appendix-C literal `thresholds` block of `r84-criteria-delta.md`
   (G1.8) — plus the block's own sha256 and the canonical assertion/threshold hashes (G1.10).

`thresholds.json` also records the `criteria_identity` it was cut against. Since the file itself is
byte-frozen (G1.2) it cannot be re-cut for a revision that moves no threshold, so G1.2b accepts the
recorded triple either when it equals the live `criteria.json` **or** when (i) `freeze.json` declares
that exact `(sha256, lines, bytes)` under `thresholds_lineage.superseded_criteria_identities` **and**
(ii) the live `criteria.json` is the tree pinned by `freeze.json.merged_criteria` (the r84-v7 case:
one string inside `preregistration_v84` changed, all 40 threshold lines stayed put and are pinned by
G1.7). A replaced, edited or blank-line-appended `criteria.json` still fails G1.2b, so the tamper
matrix rows 1/5/11 keep their original behaviour.

`pins.freeze_json` is enforced by G1.11 (file sha256, `frozen_at_utc`, `frozen_before_any_r84_leg`,
`merged_criteria` identity). One recorded sub-field, `merged_criteria.canonical_sha256`, cannot be
reproduced from the frozen bytes (the declared serializer yields `424aded1…`, the pin says
`946d5e31…`); it is **disclosed in the G1.11 evidence and registered as U-2** instead of being
silently enforced or silently ignored.

## Usage

```bash
# regression pins on the R83 evidence worktree (read only)
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --legacy-r83 --r83-root /private/tmp/r83-construction/wt

# r84 campaign (no legs yet => STATUS: NO_LEGS, exit 3)
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --legs <legs dir> --criteria criteria.json \
    --r83-root /private/tmp/r83-construction/wt [--json-out /private/tmp/x.json]

PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --self-test --r83-root /private/tmp/r83-construction/wt
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --crosscheck --r83-root /private/tmp/r83-construction/wt
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --self-check-mutation --r83-root /private/tmp/r83-construction/wt
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --threshold-liveness --r83-root /private/tmp/r83-construction/wt

# rebuild the 84-leg fixture (writes only under /private/tmp)
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/make_campaign.py /private/tmp/r84-clean
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --legs /private/tmp/r84-clean/legs --r83-root /private/tmp/r83-construction/wt
```

Exit codes: `0` pass, `1` fail / not-mergeable / not executable / unpinnable legacy item,
`2` checker error, `3` `STATUS: NO_LEGS`, `4` legacy `DRIFT` (> 5e-5).

## G-series items and `MERGE_ALLOWED` (v7b)

`MERGE_ALLOWED` and the campaign exit code read **one** value: the final verdict label computed by
`gate_mapping`, which folds **every** evaluated check line (`static + data`: G1–G6 and the
appendix-C `A01`–`A24` assertions). `merge_permitted(label)` is the only predicate:

```
merge_allowed := (final verdict == "PASS" and reasons == [])
exit code      := 0 iff merge_allowed   (EXIT_CHECKER_ERROR still wins when a line is ERROR)
```

There is no second gate list. v7 fed only G1/G2/G6 into the label and let G3/G5/G8 failures escape
through the exit code — `VERDICT: PASS` + `MERGE_ALLOWED: true` + exit 1 on a campaign with a 502, a
broken audit chain, a non-zero seat count, or a false `tm10` declaration. v7b closes that
(`v7-changelog.md` §9).

Folding, per `r84-criteria-delta.md` §10:

| group | frozen mapping | v7b implementation |
|---|---|---|
| G1 / G6 / G7b | leg void (V12) → rerun → exhausted ⇒ `NP-VOID` | FAIL → `NOT_PROVEN(NP-VOID)` |
| G2 | leg void (V11) → rerun → exhausted ⇒ `NP-VOID` | FAIL → `NOT_PROVEN(NP-VOID)` |
| G3 | 该门 `NP-EFFICACY` | FAIL → `NOT_PROVEN(NP-EFFICACY)` |
| G4 | checker error (no label) | FAIL → `CheckerError`: exit 2, `VERDICT: CHECKER_ERROR`, no `MERGE_ALLOWED` line |
| G5 | `FAIL` (`fail_conditions[0]/[1]`), never re-runnable | FAIL → `FAIL` |
| G7 | legacy self-check failure ⇒ checker not qualified | `--legacy-r83` is a separate mode (non-zero exit when the pinned FAIL is not reproduced); campaign mode does not run it |
| G8 | phase D D3 ⇒ `NP-REPORTING` (does not override FAIL) | FAIL → `NOT_PROVEN(NP-REPORTING)`; **unreachable today** because G8 is registered as `U-3` |
| A01–A24 | not covered by §10 (appendix-C post-merge assertions) | FAIL → `NOT_PROVEN(NP-VOID)`, same evidence-chain class as G1 |

The NOT_PROVEN half is still an explicit v7 completion of `verdict.merge_policy_override_v84`
("r84 中任何 NOT_PROVEN 一律不得合入"), not a transcription: a G item that is *unevaluable* keeps
its own NP id instead of borrowing the FAIL mapping `NP-VOID` (`v7-changelog.md` §3.2).

### Deterministic precedence (v7b explicitation, **not** a transcription)

The frozen table maps each group in isolation and says nothing about two non-PASS groups at once.
v7b fixes the order; the hard constraint is that no non-PASS combination may ever print
`MERGE_ALLOWED: true` or exit 0.

1. **Which label** — G4 error first; then
   `FAIL` (performance FAIL or G5 FAIL) > `NP-VOID` (G1/G2/G6/G7b/A-series) > `NP-EFFICACY` (G3) >
   `NP-REPORTING` (G8).
2. **Which reason inside NOT_PROVEN** — unchanged from v7: the frozen
   `statistics_v84.reason_priority`, i.e. `min(reason set, key=reason_priority.index)`
   (`NP-REPORTING > NP-VOID > NP-INSTRUMENT > NP-NOT-RUN > NP-TAIL > NP-EFFICACY`).

The two levels answer different questions (label class vs. reason inside NOT_PROVEN), so
`G3 FAIL + G6 NOT_PROVEN` yields `NP-EFFICACY` while `performance NOT_PROVEN(NP-EFFICACY) + G6
NOT_PROVEN` yields `NP-INSTRUMENT`. Both are non-mergeable.

`--self-test` checks `T23`–`T29` drive the four foldings, the A-series case, the `G5+G1`
combination, the G4 error path and the single-source predicate.


## What each gate evaluates

- `non_inferiority_latency` — **F1 json / F1 pb / L1** use `rule_f1_l1`: `tm10(F)/tm10(C) <= 1.10`
  **and** the 4-leg cluster-bootstrap 95% CI upper `<= 1.20`; **B1** uses the full `rule_b1`
  (tm10 + tm10 CI, p50 + p50 CI, p75, tail band). Every round and every `applies_to` scenario is
  evaluated; a scenario whose leg set is absent is `NOT_PROVEN(NP-INSTRUMENT)`, never skipped.
  `rule_dispatch` is resolved from the frozen criteria and must satisfy `coverage_assertion`
  (otherwise the checker raises instead of producing a label).
- `write_w1` — platform-side `(duration_ms - query_ms)` trimmed-mean ratio `<= 1.10` with CI
  `<= 1.30` **and** total-duration trimmed-mean ratio `<= 1.15` (point estimate, both rounds).
  The two clauses are reported separately; `sum(F)/sum(C)` is printed for transparency.
- `concurrency_x1` / `soak` — as before, plus Gate 0-X1 is now decided by its three numbers
  (`|ln(tp1/tp2)| <= 0.10`, both `slow_rate <= 0.35`, and the idle-gap quartet) instead of by the
  existence of `_gate0-x1-run1/2`. A missing run or a missing field is `NP-INSTRUMENT`.
- `retention`, `non_inferiority_h1` — unchanged.

## Leg roster (G2)

- `G2.8` scenario totals, `G2.9` campaign total, `G2.10` per-leg sample counts, `G2.11`
  `leg_index` 1..n inside a cell.
- `G2.12` **per `(scenario, round, arm)` leg count** against the frozen plan
  (`arms × legs_per_arm_per_round`; B1 = 4 from `rule_b1`, X1S = 4, SOAK.c8 = 0). Moving one L1 C
  leg to arm A keeps the scenario total and the per-cell index sequence valid, so only this check
  sees it; a G-series FAIL blocks the campaign verdict as `NOT_PROVEN(NP-VOID)`.
- `G2.13` `leg.txt` and `meta.json` must agree on `scenario` / `protocol` / `arm` / `round`
  (delta :1284). A missing or empty side is a contradiction, not a fallback.
- `G2.14` the X1S `legs_per_arm_per_round` pin must equal the frozen scenario value and
  `legs_total == 2 rounds × arms × lpr`.

## G6 (delta 10-G6)

`G6.8` LEDGER content anchors (`raw_sha256` / `soak_raw_sha256` vs the measured files, one line per
leg), `G6.9` strictly monotonic ledger `start_utc`, `G6.10` per-leg commit committer time inside
`[end_utc, next start_utc)`, `G6.11` the frozen `rule_8` grammar (both regexes are extracted
verbatim from `preregistration_v84.rule_8_commit_message`) and its agreement with `meta.json`,
`G6.12` `git merge-base --is-ancestor <criteria_commit> <HEAD>`, `G6.13` `freeze_tag_object`
(re-using `'absent'` as the legal disclosed value). The four git-dependent checks are
`NP-INSTRUMENT` when the evidence directory is not inside a worktree; a self-test builds a real
temporary repo to prove they work (`T21`).

## Zero slow requests (N-7)

`slow_rate(F)/slow_rate(C)` with `0/0` is defined as **1.0** ("no tail worsening", the best possible
result) and printed as a note; `C == 0` while `F > 0` is `+inf` so the frozen three-band ladder still
decides it. An arm with no timed rows at all raises inside `G3.8` (reported as a check, not a
traceback). A campaign whose SUT produces zero slow requests must never crash the checker.

## Threshold liveness

`--threshold-liveness` mutates every threshold a gate actually reads and requires the driven
decision to flip, then prints a `threshold → check id → before → after` matrix. A threshold that no
probe can flip is a FAIL, so a "pinned but never read" value (the B-1/B-2 class of defect) cannot
come back unnoticed. Two pins are exempt because the frozen text declares them redundant
(`x1_p95_hard_fail`, `b1_p50_hard_fail`: "implied by 1.10"); the exemptions are printed with their
criteria wording.

## Unimplemented registry

Every campaign run prints `-- unimplemented (registered, never silently missing) --` with `U-1..U-7`
(id, item, reason, needed artifact) and carries the same list in the JSON report. A check that
cannot be evaluated is therefore visible in the output instead of being absent from it.

`U-3` (G8 report front page) is the reason the G8 row in the folding table is **unreachable today**:
no `G8.*` line exists, so a `G8 FAIL` cannot occur. The branch is implemented and pinned by
`T25`, but nothing exercises it in a real campaign until `round-r84-verdict.md` parsing lands. Do not
read "G8 folded" as "G8 verified".

## Notes

- `--json-out` is refused outside `/private/tmp` **and** anywhere inside the evidence directory
  (the campaign worktree may itself live under `/private/tmp`, so the first rule alone would let a
  report file land next to the frozen artefacts).
- Every python invocation must use `-B` / `PYTHONDONTWRITEBYTECODE=1`: no `__pycache__` may appear
  next to the frozen artefacts.
- `checks/thresholds.json` carries pin metadata, so it is not byte-identical to the future
  top-level `thresholds.json` required by `preregistration_v84.rule_1_single_source`; the checker
  compares the `thresholds` object by value instead. See the construction report.
- `fixtures/` contains only synthetic generators; it is never read by the checker itself.
