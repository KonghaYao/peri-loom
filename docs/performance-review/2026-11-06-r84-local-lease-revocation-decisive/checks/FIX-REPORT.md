# r84 checker repair report (construction round)

> **Snapshot notice (added by r84-v7)**: this report describes the round that created `checks/`, and
> its hash table below is that round's (v6) identity. r84-v7 later changed `criteria.json`
> (`rule_8` arm class), `checks/check.py` (G1/G2/G6 `NOT_PROVEN` now blocks the merge; G1.2b accepts
> the declared `thresholds_lineage`) and the pins. The operative hashes are in
> `checks/check-pins.json`; the v7 rationale is in `../v7-changelog.md` and `README.md`
> ("G-series items and `MERGE_ALLOWED` (v7)").

Scope: this round repaired **only** `checks/`. Nothing outside `checks/` was modified; the frozen
sources (`criteria.json`, `r84-criteria-delta.md`, `freeze.json`, `FREEZE.md`, both changelogs,
`make_r84_criteria.py`) were re-hashed after every run and are byte-identical to their pins.

```
criteria.json                 424aded18d4dfd82…  6841 lines  397691 B
r84-criteria-delta.md         b92cc3f7d5948e2f…  2572 lines  224750 B
freeze.json                   67dc75c4e3ea5eee…   352 lines   17748 B
FREEZE.md                     0538a89175bdb794…  1040 lines   71072 B
v6-changelog.md               4a67b7e11e783135…   244 lines   23383 B
v6-changelog-corrigendum.md   a20145d94e224c3d…   182 lines   10869 B
make_r84_criteria.py          c03049d28ec97040…   282 lines   11025 B
```

No threshold value was changed. `checks/thresholds.json` and `checks/check-pins.json` are untouched;
every value this round needed (`f1_l1_ci_upper`, `f1_l1_tm_ratio`, `w1_total_ratio`,
`b1_tail_absolute_ms`, `gate0_repeat`, `gate0_stall`, `gate0_idle_gap_max_seconds`,
`x1s_legs_per_arm_per_round`) was already present with `criteria_line` + `source` metadata.

## Files changed

| file | change |
|---|---|
| `checks/check.py` | +1563 / −167 lines (3040 → 4374): B-1, B-2, N-1, N-3, N-4, N-5, N-6, N-7, N-8, the liveness harness, the unimplemented registry, T13–T21 |
| `checks/README.md` | rewritten (110 lines changed): new modes, new check IDs, 0/0 semantics, pin semantics, unimplemented list |
| `checks/fixtures/make_campaign.py` | new, 332 lines: synthetic 84-leg campaign (`clean` / `zero-slow`) with LEDGER + Gate 0-X1 runs |
| `checks/fixtures/inject_arm_swap.py` | new, 87 lines: reproduces the verifier's arm-reassignment injection |
| `checks/FIX-REPORT.md` | new (this file) |

## B-1 — `non_inferiority_latency` ignored the F1/L1 CI upper bound (blocking)

Fixed by `resolve_latency_scenarios()` (rule dispatch read from the frozen criteria, with the
frozen `coverage_assertion` enforced as a checker error) + `f1_l1_round_verdict()` (single
authority, also used by the liveness harness). Both halves are printed per scenario per round:

```
non_inferiority_latency r1: F1.select-1 tm10=1.0500(tm<=1.10) ciUp=5.2500(ci<=1.20);
  F1.select-1 pb tm10=1.0500(tm<=1.10) ciUp=1.0500(ci<=1.20); L1.list-20 …; B1.batch-20 …
  -> NOT_PROVEN
```

Thresholds come from `src.thr` only (`f1_l1_tm_ratio`, `f1_l1_ci_upper`); no literal is used.
A missing scenario/arm in a round is `NP-INSTRUMENT` (`missing_fields`), so an absent F1 pb or L1
block can no longer leave the gate at PASS.

**Before / after** (fixture `inj/igreen`, F1 json r1 CI upper = 5.25):

| | pre-fix | post-fix |
|---|---|---|
| gate line | `non_inferiority_latency=PASS` | `non_inferiority_latency=NOT_PROVEN` |
| round label | `PASS` (ciUp=5.2500 ignored) | `NOT_PROVEN(NP-EFFICACY)` |
| overall | `VERDICT: PASS`, exit 0 | `VERDICT: FAIL`, exit 1 |

Same on `inj/ici`. Unit-level: self-test **T14** (`tm10=1.05, ciUp=1.05 → PASS`,
`ciUp=5.25 → NOT_PROVEN`, `tm10=1.12 → FAIL`).

## B-2 — `write_w1` ignored the total-duration ratio (blocking)

`w1_round_verdict(platform_ratio, platform_ci_up, total_ratio, thr)` now evaluates all three
clauses and the evidence line shows each one:

```
W1 r1 platform=1.0000 ciUp=1.0500 (<=1.30) total=2.0000 (<=1.15) [sum ratio 2.0000]   -> FAIL
```

"总耗时比" is implemented as the trimmed-mean ratio of `duration_ms` (the frozen primary
statistic applied to total duration); `sum(F)/sum(C)` is printed alongside so the reading is
visible. `w1_total_ratio` is read from the pin.

**Before / after** (fixture `inj/iw1`, platform ratio 1.0, total ratio 2.0):

| | pre-fix | post-fix |
|---|---|---|
| gate line | `write_w1=PASS` | `write_w1=FAIL` |
| round label | `PASS` (only the platform half read) | `FAIL (W1 total 2.0000 > 1.15)` |

Unit-level: **T15**. Liveness: L26 (`w1_total_ratio`).

## N-7 — 0/0 slow rate crashed the checker

`slow_rate_ratio()` defines `0/0 = 1.0` ("no tail worsening", printed as a note) and `C=0, F>0 =
+inf`; an arm with no timed rows raises and is reported as a `G3.8` failure instead of a traceback.

**Before / after** (fixture `zeroslow`, built by `make_campaign.py … zero-slow`):

| | pre-fix | post-fix |
|---|---|---|
| result | `ZeroDivisionError: division by zero` + traceback, exit 1 | `PASS G3.8 … [r1 0/0 slow requests on both arms => ratio defined as 1.0 …]`, six gates evaluated, `VERDICT: PASS` |

Unit-level: **T13**. The verifier's `inj/iz1` behaves the same way (pre: traceback; post: no
traceback, but that fixture also changed the E1 durations without re-declaring them, so its `G3.8`
reports an E1 mismatch — fixture collateral, documented below).

## N-5 — `b1_tail_absolute_ms` was hardcoded

`arm_latency_metrics(legs, thr)` now takes `tail_abs = thr["b1_tail_absolute_ms"]`; every call site
passes `src.thr`. Mutation **M10** runs the fixed sample set through `arm_latency_metrics` itself:
`4.0 → 10.0` flips `FAIL → PASS` (tail rate 3/6 → 0/6). Liveness L19 repeats it as a threshold row,
so the pin is now read on the real code path (before: `tail_abs = 4.0` at `check.py:928` and the pin
was never consulted).

## N-8 — legacy mode printed item ids and exited 0 on missing legs

- every legacy result id is now `G7.0/G7.1…G7.10/G7.c16`; the item id (`soak_C_r1`) is evidence
  text only;
- if any legacy item is `NOT_PROVEN` the run prints
  `STATUS: NOT_PROVEN(NP-NOT-RUN) -- 1 unpinnable item(s): G7.1` and exits `1`.

**Before / after** (R83 copy with `soak-json-pipeline-C-r1-1` removed):

| | pre-fix | post-fix |
|---|---|---|
| line | `NOT_PROVEN soak_C_r1 cannot replay: …` | `NOT_PROVEN G7.1  soak_C_r1 cannot replay: …` |
| tail | `VERDICT: FAIL`, **exit 0** | `STATUS: NOT_PROVEN(NP-NOT-RUN) -- 1 unpinnable item(s): G7.1`, **exit 1** |

The 10 pinned numbers still reproduce on the intact R83 tree (`--legacy-r83`: 13 PASS, exit 0,
`G7.1…G7.10` all MATCH within 5e-5).

## N-1 — `frozen_files` / `appendix_c` / `freeze_json` were never read

Option (a) implemented (the pins now enforce something) because the verifier's own grand-slam showed
that editing the delta produced no FAIL, i.e. "pinned" had no force.

- **G1.9** `verify_frozen_files()`: sha256/lines/bytes of all 7 `pins.frozen_files` entries.
- **G1.10** `verify_appendix_c()`: sha256 of the fenced appendix-C block
  (`9ddb3862…c633c8`), operation count 26, assertion count 24, the assertion-id list, canonical
  `assertions_sha256` / `inline_thresholds_sha256` (canonicalization:
  `json.dumps(sort_keys=True, ensure_ascii=False, separators=(",", ":"))`, verified to reproduce both
  pins), `inline_thresholds_equals_pin`, and the delta's own sha256.
- **G1.11** `freeze_json` block: file sha256, `frozen_at_utc`, `frozen_before_any_r84_leg`,
  `merged_criteria` identity; `r83_input` identity when that path exists.
- **U-2 (disclosed, not enforced)**: `merged_criteria.canonical_sha256 = 946d5e31…` cannot be
  reproduced from `criteria.json` (its file sha256 is `424aded1…` and its declared
  `json.dumps(indent=2, ensure_ascii=False)+LF` round-trip is also `424aded1…`). Enforcing it would
  fail every legitimate campaign, so it is printed in the G1.11 evidence and registered as U-2.

**Before / after** (copy of the evidence dir with one byte appended to `v6-changelog.md`, and a second
copy with one byte appended to the delta):

| tamper | pre-fix | post-fix |
|---|---|---|
| `v6-changelog.md` +1 byte | 0 FAIL lines (exit 3, NO_LEGS) | `FAIL G1.9 … v6-changelog.md: 6dd7fb34…/245/23384 != pin 4a67b7e1…/244/23383` |
| `r84-criteria-delta.md` +1 byte | 0 FAIL lines (exit 3) | `FAIL G1.9 …` **and** `FAIL G1.10 appendix-C pins do not hold: ['delta sha256 != pin']` |

Unit-level: **T20** (copies of all 7 files match; appending one byte is caught).

## N-3 / N-4 — leg-ownership tampering was invisible

- **G2.12** `g2_cell_violations()`: per `(scenario, round, arm)` leg count against
  `expected_legs_per_scenario` (B1 = 4 from `rule_b1` / F-O1, X1S = 4 with `legs_total` 16,
  SOAK.c8 = 0), plus "illegal arm" detection.
- **G2.13**: `leg.txt` and `meta.json` must agree on `scenario` / `protocol` / `arm` / `round`;
  a missing or empty side counts as a contradiction.
- **G2.14**: the previously dead `x1s_legs_per_arm_per_round` pin is now compared with the frozen
  scenario value and `legs_total`.
- A FAILED G1/G2/G6 check now blocks the campaign verdict (`NOT_PROVEN(NP-VOID)`), matching the
  frozen G1/G2/G6 → void mapping; `NOT_PROVEN` G-items are not upgraded to failures.

**Before / after** (own injection `fixtures/inject_arm_swap.py`: one L1 round-1 C leg re-labelled
arm A in both files, remaining C leg renumbered to index 1 so the per-cell index sequence stays
1..n; scenario total 8, sample counts and declared statistics unchanged):

| | pre-fix | post-fix |
|---|---|---|
| G2.8 / G2.9 / G2.11 | PASS / PASS / PASS | PASS / PASS / PASS (unchanged, as expected) |
| new check | — | `FAIL G2.12 2 cells: 'L1… r1 arm C: 1 legs != 2', "r1 illegal arm 'A' …"` |
| verdict | `VERDICT: PASS`, exit 0 | `VERDICT: NOT_PROVEN(NP-VOID)`, `MERGE_ALLOWED: false`, exit 1 |

`leg.txt`/`meta.json` contradiction (verifier `inj/ix3`: `b1-json-r1-1-C` has `arm: C` in leg.txt
and `"arm": "F"` in meta.json): pre-fix no check reports it; post-fix
`FAIL G2.13 1 leg.txt/meta.json identity contradictions: ["b1-json-r1-1-C arm: leg.txt='C' != meta.json='F'"]`.
Verifier `inj/iarm2` (empty `arm:` line in leg.txt, `arm: A` in meta) is caught by both G2.12 and
G2.13 post-fix. Note: verifier `inj/iarm` moves the leg without renumbering, so the pre-fix G2.11
already flagged `indices [2]`; the renumbered injection above is the case that was invisible.

## N-6 — Gate 0-X1 was decided by directory existence

`gate0_x1()` now evaluates the three frozen numeric checks (`gate0_repeat`,
`gate0_stall`, `gate0_idle_gap_max_seconds`) from `summary.blocks[warmup=false]`,
`raw.duration_ns` (`#{d > 4·p50}/n`) and the `block_gap_seconds` / `initial_refill_seconds` /
`calibration.requests` / `calibration.failures` / `concurrency` quartet. Missing run **or** missing
field ⇒ `NP-INSTRUMENT` with the offending field named; the frozen `asymmetry_note` is preserved
(evaluated at B5, after B4 FAIL).

**Before / after** (fixture `inj/igreen` has both `_gate0-x1-run*` directories but empty):

| | pre-fix | post-fix |
|---|---|---|
| mechanism | `Gate 0-X1 present` (directories exist) | `Gate 0-X1 NP-INSTRUMENT: _gate0-x1-run1: summary.json missing; …` |
| `concurrency_x1` / `soak` | `PASS` / `PASS` | `NOT_PROVEN` / `NOT_PROVEN` |

Numeric flips are proven by **T16** (good runs not limited; `slow_rate 0.40` limited;
`block_gap 6.0 s` limited) and by liveness L29–L31. The synthetic campaign carries two real Gate 0
runs and reports `Gate 0-X1 pass: repeat=0.0000 (<=0.10), slow_rate 0.0015/0.0015 (<=0.35)…`.

## N-2 — the six delta §10-G6 items

| # | delta 10-G6 item | evaluable on r84 artefacts? | implementation | self-test |
|---|---|---|---|---|
| 1 | `LEDGER` line `raw_sha256` / `soak_raw_sha256` equals the measured file | yes (LEDGER is a required artefact) | **G6.8**: one line per leg, every hash recomputed, unknown/duplicate/missing lines are failures | clean campaign: 84/84 PASS |
| 2 | per-leg ledger commit time ∈ `[end_utc, next start_utc)` | yes, but needs the evidence worktree's git history | **G6.10**: uses the ledger `commit`/`commit_sha` or the `rule_8` message to find the commit, reads `%cI`, right edge = next leg's `start_utc` (last leg: campaign commit) | **T21** (real temp repo: PASS; shifting `end_utc` past the commit ⇒ FAIL) |
| 3 | ledger `start_utc` strictly monotonic | yes | **G6.9** | clean campaign: 84 lines monotonic |
| 4 | commit message matches the `rule_8` regex | yes, needs git | **G6.11**: both anchored regexes are extracted verbatim from `preregistration_v84.rule_8_commit_message`; message fields must equal `meta.json` | **T21** |
| 5 | ancestry (`rule_4`: freeze commit is an ancestor of the evidence head) | yes, needs git | **G6.12**: `git merge-base --is-ancestor <criteria_commit> <HEAD>`; unreadable commit ⇒ NP-INSTRUMENT | **T21** |
| 6 | tag object sha constant (if present) | yes, needs git; `absent` is legal per `rule_3c` | **G6.13**: constancy across legs + `git cat-file -t` when the stamp is not `absent` | **T21** (`absent` path); the non-`absent` path is implemented but not self-tested |

Already implemented before this round: five stamps constant (G6.6), `frozen_at_utc <= first leg`
(G6.4), no leg file predates the freeze (G6.5). When the evidence dir is not inside a git worktree
the four git-dependent items are `NP-INSTRUMENT` (never silently absent) and are also named in the
unimplemented registry only where they are structurally unevaluable (U-1, U-5).

## Threshold liveness (mandatory item 10)

`--threshold-liveness` mutates every gate threshold and requires the driven decision to flip; the
matrix is printed. 38 thresholds flip, 2 are exempt because the frozen text declares them redundant.

| threshold | check id | before → after |
|---|---|---|
| `x1_throughput_floor` | concurrency_x1/X1-F1 | FAIL → PASS |
| `x1_ci_lower` | concurrency_x1/X1-P2 | PASS → NOT_PROVEN |
| `x1_p95_ceiling` | concurrency_x1/X1-F2 | FAIL → PASS |
| `x1_p95_ci_upper` | concurrency_x1/X1-P4 | PASS → NOT_PROVEN |
| `x1_p50_ceiling` | concurrency_x1/X1-F4 | FAIL → PASS |
| `x1_p50_ci_upper` | concurrency_x1/X1-P6 | PASS → NOT_PROVEN |
| `x1_slow_rate_ratio` | concurrency_x1/X1-P7 | NOT_PROVEN → PASS |
| `x1_slow_rate_fail` | concurrency_x1/X1-F5 | NOT_PROVEN → FAIL |
| `x1_slow_rate_alpha` | concurrency_x1/X1-F5 | NOT_PROVEN → FAIL |
| `soak_decay_floor` | soak/E1-E3 | FAIL → PASS |
| `soak_fc_floor` | soak/R_round | FAIL → PASS |
| `b1_tm10_ceiling` | non_inferiority_latency/B1-F1 | FAIL → PASS |
| `b1_ci_upper` | non_inferiority_latency/B1-NP-EFFICACY | NOT_PROVEN → PASS |
| `b1_p50_ceiling` | non_inferiority_latency/B1-F2 | FAIL → PASS |
| `b1_p50_ci_upper` | non_inferiority_latency/B1-P6 | NOT_PROVEN → PASS |
| `b1_p75_ceiling` | non_inferiority_latency/B1-F3 | FAIL → PASS |
| `b1_tail_delta_pp` | non_inferiority_latency/B1-NP-TAIL | NOT_PROVEN → PASS |
| `b1_tail_alpha` | non_inferiority_latency/B1-F4 | FAIL → NOT_PROVEN |
| `b1_tail_absolute_ms` | non_inferiority_latency/B1-tail-rate | FAIL → PASS |
| `f1_l1_tm_ratio` | non_inferiority_latency/F1-L1-tm10 | FAIL → PASS |
| `f1_l1_ci_upper` | non_inferiority_latency/F1-L1-ciUp | NOT_PROVEN → PASS |
| `h1_tm_ratio` | non_inferiority_h1/tm10 | FAIL → PASS |
| `h1_ci_upper` | non_inferiority_h1/ciUp | NOT_PROVEN → PASS |
| `w1_platform_ratio` | write_w1/platform | FAIL → PASS |
| `w1_platform_ci_upper` | write_w1/platform-ci | NOT_PROVEN → PASS |
| `w1_total_ratio` | write_w1/total | FAIL → PASS |
| `retention_floor` | retention/floor | PASS → FAIL |
| `retention_band` | retention/band | PASS → FAIL |
| `gate0_repeat` | concurrency_x1+soak/NP-INSTRUMENT | FAIL → PASS |
| `gate0_stall` | concurrency_x1+soak/NP-INSTRUMENT | FAIL → PASS |
| `gate0_idle_gap_max_seconds` | concurrency_x1+soak/NP-INSTRUMENT | FAIL → PASS |
| `b1_legs_per_arm_per_round` | G2.3 | PASS → FAIL |
| `b1_samples_per_leg` | G2.3 | PASS → FAIL |
| `x1s_legs_per_arm_per_round` | G2.14 | PASS → FAIL |
| `x1s_records_per_leg` | G2.6 | PASS → FAIL |
| `x1s_timed_requests_per_leg` | G2.6 | PASS → FAIL |
| `x1s_timed_blocks_per_leg` | G2.6 | PASS → FAIL |
| `x1s_clients` | G2.6 | PASS → FAIL |
| `b1_p50_hard_fail` | — | EXEMPT (`rule_b1.FAIL_cond.B1-F5`: explicitly redundant, implied by B1-F2) |
| `x1_p95_hard_fail` | — | EXEMPT (`p95_clause.hard_fail_redundant`: >1.30 implied by 1.10) |

`L99` fails if any threshold is neither exercised nor exempt, so a future dead pin is caught.

## Self-test evidence (all run with `PYTHONDONTWRITEBYTECODE=1 python3 -B`)

| command | result |
|---|---|
| `--self-test` | T1, T2, T2b, T3–T12, **T13** (0/0), **T14** (F1/L1 two halves), **T14b** (B1 three halves), **T15** (W1 total), **T16** (Gate 0 numeric), **T17** (liveness), **T18** (registry), **T19** (per-arm counts), **T20** (frozen pins), **T21** (G6 git half) — all PASS |
| `--crosscheck` | X1–X4 PASS (second_impl agreement, incl. the real R83 legs) |
| `--self-check-mutation` | M1–M8 + **M10** + M9 (A03 anti-self-证) PASS |
| `--threshold-liveness` | 38 rows flip, L99 PASS, 2 documented exemptions |
| combined run | **76 PASS / 0 FAIL / `VERDICT: PASS` / exit 0** |
| `--legacy-r83` | `G7.1…G7.10` all MATCH (0.867538 / 0.891293 / 0.912352 / 0.904830 / 0.830189 / 1.500000 / 0.757254 / 0.687731 / 1.094390 / 1.325507), `G7.verdict` FAIL reproduced, exit 0 |
| `--legs /nonexistent` | `STATUS: NO_LEGS`, `VERDICT: NOT_PROVEN(NP-NOT-RUN)`, exit 3, no traceback, nothing written |

## Synthetic 84-leg campaign

`fixtures/make_campaign.py /private/tmp/r84-clean` (84 legs, 84 ledger lines, 2 Gate 0 runs) then
`check.py --legs …/legs --r83-root …`:

```
PASS G1.9 / G1.10 / G1.11 / G2.12 / G2.13 / G2.14 / G3.7 (48 statistics) / G6.8 / G6.9
GATES: concurrency_x1=PASS non_inferiority_h1=PASS non_inferiority_latency=PASS
       retention=PASS soak=PASS write_w1=PASS
VERDICT: PASS
MERGE_ALLOWED: true
unimplemented: U-1 … U-7
```

82 PASS lines, 0 FAIL. Exit code is 1 only because G6.11/G6.12/G6.13 are `NP-INSTRUMENT`: the
fixture lives in `/private/tmp`, not inside a git worktree. The same three checks are exercised on a
real temporary repository by **T21**; inside the campaign worktree they will evaluate normally.
(The `--legs /nonexistent` contract is unchanged.)

## Deviations and open items

1. **`p50` CI fix (extra, same defect class as B-1).** The old code set
   `rec["p50_ci_up"] = ci["high"]`, i.e. B1's p50 CI clause reused the tm10 CI. It now computes a
   separate leg-cluster bootstrap of the median (`p50_stat`). This can only tighten B1; the R83
   legacy numbers are unaffected (they use the tm10 CI only).
2. **G-series → verdict wiring.** A FAILED G1/G2/G6 check now forces `NOT_PROVEN(NP-VOID)`; the
   frozen mapping also mentions a retest step, which is not modelled (no rerun orchestration here).
3. **U-2** — `freeze.json merged_criteria.canonical_sha256` is not reproducible; disclosed, not
   enforced. Needs the bytes that produced `946d5e31…` or a corrected freeze file.
4. **U-1** — `rule_7`'s five-content-file check needs `freeze.txt` and `protocol.md` / `gate0.md` /
   `adversarial.md` at the freeze commit; none of them exist in this evidence dir.
5. **U-3** — G8 report front page (`round-r84-verdict.md`) is not implemented; the report does not
   exist during construction.
6. **U-4** — `concurrency_x1` merged assertions X1-M1/M2/M3 (phase C C4) are not computed. `phase_c`
   accepts `merged_ok` but nothing supplies it. The frozen note says it does not change the verdict
   set, but it is still a clause; registered.
7. **U-6** — X1-F7 (per-leg summary cross-check inside the gate) is only partially covered
   (audit-chain continuity in G5.2, sample counts in G2.10).
8. **U-7** — the legacy mode reads the R83 worktree legs in place instead of copying them into the
   run directory and recording `legacy_data_source = <commit>:<path>`.
9. **U-5** — `owner_rulings` identity needs the two ruling documents, which live outside the repo.
10. **Verifier fixture `inj/iz1`** also changed the X1S last-block durations without re-declaring
    `E1`, so after the N-7 fix its `G3.8` legitimately reports an E1 mismatch. The clean N-7 control
    is the `zero-slow` variant of `make_campaign.py`, whose declarations are derived from its own raw
    data.
11. **`G6.13` non-`absent` path** is implemented (`git cat-file -t`) but only the `absent` branch is
    self-tested; a real campaign with a tag exercises the other branch.
12. **No performance/measurement claim** is made anywhere in this round; the fixtures are
    synthetic and every duration is a constant.
13. **`--json-out` hardening (extra).** The campaign worktree itself lives under
    `/private/tmp/r84-construction/wt`, so the old "inside `/private/tmp`" rule allowed a
    `--json-out` inside the evidence directory (a report-shaped file next to the frozen artefacts).
    It is now refused there as well; `/private/tmp/**` output is unchanged.

## Reproduce

```bash
D=docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive
cd $D
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --self-test --crosscheck \
    --self-check-mutation --threshold-liveness --r83-root /private/tmp/r83-construction/wt
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --legacy-r83 --r83-root /private/tmp/r83-construction/wt
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/make_campaign.py /private/tmp/r84-clean
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --legs /private/tmp/r84-clean/legs \
    --r83-root /private/tmp/r83-construction/wt
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/make_campaign.py /private/tmp/r84-zero zero-slow
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --legs /private/tmp/r84-zero/legs --r83-root /private/tmp/r83-construction/wt
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/inject_arm_swap.py /private/tmp/r84-clean /private/tmp/r84-armswap
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/check.py --legs /private/tmp/r84-armswap/legs
```

This file is delivered by the single `fix(r84)：…` commit that introduces it; the commit hash is
recorded in the round report (`git log -1 --format=%H -- checks/FIX-REPORT.md`).
