# V18 fixtures — sixteen `meta` shapes and the three `T48c` crash tiers

This directory is the machine-readable half of design §5.3 (V18) and §6.3 item 27. It is a
**negative-control** fixture set: nothing here is measurement data, and nothing here is read
by the campaign.

## 1. The sixteen `meta` shapes (`shapes.json`, `check_shapes.py`)

`slot_layout_state` must be a **total** function and its two producer fields must be
type-strict (design v7 / verify6 I-4):

* `slot_exhausted` — missing ⇒ `False`; **present and not a `bool` ⇒ `third`**
  (`"yes"`, `1`, `0`, `[]`, `{}` are all uninterpretable, not "not exhausted");
* `rerun_index` — missing ⇒ `0`; **present and not an `int` ⇒ `third`**
  (`bool` is an `int` subclass and is rejected explicitly; `{}`, `[]`, `""`, `"0"`, `2.0`).

`third` has exactly one consequence: `G2.17` **FAIL**. No shape may reach `accepted`.

Frozen table (design §10.11(9.4)):

| shape | v6 prototype | rev12 | counts as |
|---|---|---|---|
| `rerun_index` missing / `0` / `1` + `void/attempt-0` + `void_attempts=[{k:0}]` | accepted | accepted | legal, unchanged (3) |
| `rerun_index` `{}` / `[]` / `""` / `"0"` | accepted | **third** | tightened (4) |
| `rerun_index` `true` / `2.0` | third | third | already third (2) |
| `slot_exhausted` missing / `false` | accepted | accepted | legal, unchanged (2) |
| `slot_exhausted` `"yes"` / `1` / `0` / `[]` / `{}` | accepted | **third** | tightened (5) |

Totals: **9 accepted → third, 0 third → accepted, 5 legal unchanged, 2 already third.**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/v18/check_shapes.py
# SHAPES total=16 accepted_to_third=9 third_to_accepted=0 legal_unchanged=5 already_third=2 mismatches=0
# V18-SHAPES PASS
```

## 2. The three `T48c` crash tiers (design §5.1, RISK ①)

`T48c` is the "a broken collector must still print a verdict" control. The three tiers differ
only in **where** the exception is raised; the required outcome differs because of the order in
`run_r84` (`g2_data` → `g3_data` → `g5_safety` → `g6_data` → `evaluate_campaign` →
`gate_mapping` → `_write_json_out`):

| tier | injection point | required outcome |
|---|---|---|
| **(a)** one gate block | inside `_x1s_concurrency_rounds` (or `_x1s_soak_rounds`) | that gate `NOT_PROVEN(NP-INSTRUMENT)`, `G6.18` FAIL, four verdict lines, `merge_allowed=false`; the other five gates keep their labels |
| **(b)** between two gate blocks | after `soak` was assigned `FAIL`, before `retention` | the already-assigned `soak=FAIL` is **preserved** (hard FAIL wins), the remaining gates `NP-INSTRUMENT`, `G6.18` FAIL |
| **(c)** first statement of `_evaluate_gate_blocks` | before any gate is assigned | **all six gates** exist and are `NP-INSTRUMENT`; `campaign_gates` has a record; `merge_permitted=False` |

Tier (c) is the one that proves "崩在第一个门之前 ⇒ 六门齐、全 NP-INSTRUMENT、`campaign_gates`
有记录、`merge_permitted=False`" (design §5.1, RISK ①).

**Status in this freeze package.** The sixteen-shape control is executable and is executed in
the freeze self-check (`check_shapes.py`). The three `T48c` tiers require a synthetic six-gate
data set plus monkeypatching of `_evaluate_gate_blocks`; they are specified here and are
**deferred to the independent verification stage** (design §6.3 item 9 / V18). They are *not*
claimed as executed by this package.

## 3. What is deliberately absent

* No `legs/` tree: V18 builds its inputs on the §5.3.2 base tree, not in this directory.
* No thresholds, no sample sizes, no expected performance numbers: this is an instrument
  fixture, not evidence.
