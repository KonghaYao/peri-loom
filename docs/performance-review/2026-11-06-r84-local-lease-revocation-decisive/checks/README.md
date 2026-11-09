# checks/ — performance-only checker (construction round, no measurements yet)

Read-only checker for the frozen r84 performance criteria. It never starts a stack, never
builds, never measures, and never writes outside `/private/tmp`.

## Files

| file | role |
|---|---|
| `check.py` | the checker: G1–G7 + A01–A24 + legacy R83 regression pins + mutation harness |
| `second_impl.py` | independent second implementation of percentile / trimmed mean / leg-cluster bootstrap / Fisher |
| `thresholds.json` | **static** threshold pin: 40 values with `criteria_line` + `source`, never derived at run time |
| `check-pins.json` | sha256/lines/bytes of `criteria.json`, `thresholds.json`, `freeze.json`, the R83 criteria, appendix C, and every legacy expectation |

## Why the pin is a separate static file

If the checker recomputed the thresholds from the merged `criteria.json` at run time, a tampered
criteria file and a tampered threshold set would move together and A03 would degenerate into
`x == x`. So `thresholds.json` is written once and compared four ways:

1. its own sha256 vs `check-pins.json`;
2. the **literal text on the recorded criteria line** vs `criteria_line_text`, plus the parsed value,
   so a moved line is caught as well;
3. `criteria.json` whole-file sha256/lines/bytes vs the pin;
4. value equality against the appendix-C literal `thresholds` block of `r84-criteria-delta.md` —
   the only legal `THRESHOLDS_JSON` source per the frozen `assertion_eval_contract`.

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
```

Exit codes: `0` pass, `1` fail / not-mergeable / not executable, `2` checker error,
`3` `STATUS: NO_LEGS`, `4` legacy `DRIFT` (> 5e-5).

## Where each judgement comes from

- thresholds and per-item provenance: `thresholds.json` → `entries[].source` (`FREEZE.md` §5.1 row,
  plus `FO-rulings.md` §6.1 where the ruling also pins the value);
- leg counts and B1 = 4 legs/arm/round: `FO-rulings.md` §2 (F-O1) and §6.2, pinned in
  `derived_limits.scenario_legs`; `legs_order_round*` is an arm-interleave pattern, never a leg count;
- `SOAK.c8` = 0 legs: `FO-rulings.md` §3 (F-O2);
- three-state decision order A→B→C→D, the six NP ids and the reason reduction: `criteria.json`
  `performance.verdict_rules` / `statistics_v84` and `r84-criteria-delta.md` 4.0.1–4.0.5;
- A01–A24: the frozen appendix-C `post_merge_assertions`, evaluated verbatim with the globals of
  the frozen `assertion_eval_contract` (`__builtins__` empty; `thr` bound to a raising sentinel
  because no assertion reads it);
- NP-TAIL band edges (`<= 1.20` pass, `> 1.50` **and** `p < 0.01` fail, everything else `> 1.20`
  is `NOT_PROVEN`): `criteria.json:1806` + thresholds `x1_slow_rate_*`;
- the legacy numbers: `check-pins.json` → `legacy_expectations`, with the source field for each.

## Notes

- `--json-out` is refused outside `/private/tmp`.
- Every python invocation must use `-B` / `PYTHONDONTWRITEBYTECODE=1`: no `__pycache__` may appear
  next to the frozen artefacts.
- `checks/thresholds.json` carries pin metadata, so it is not byte-identical to the future
  top-level `thresholds.json` required by `preregistration_v84.rule_1_single_source`; the checker
  compares the `thresholds` object by value instead. See the construction report.
