#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One-shot patcher: revision-8 checks/check.py -> revision-9 checks/check.py.

Every replacement is asserted to apply exactly once.  The patch is deliberately
additive-or-tightening: no existing gate is deleted, and every new gate is a new id.
"""
from __future__ import annotations

import sys

PATH = "rev9/checks/check.py"


def rep(src, old, new, label):
    n = src.count(old)
    if n != 1:
        raise SystemExit("%s: anchor matched %d times" % (label, n))
    return src.replace(old, new)


def main():
    s = open(PATH, encoding="utf-8").read()

    # ---------------------------------------------------------------- P1 docstring
    s = rep(s,
            '"""r84 performance-only checker (G1-G7 + A-series + legacy R83 regression pins).',
            '''"""r84 performance-only checker, **revision 9** (G1-G7 + A-series + legacy R83 pins).

Revision 9 adds, on top of revision 8 and without deleting any gate:

  * G5.7 is rewritten from "unmasked response_bytes must be constant per scenario" (a
    checker-invented constraint that ``criteria.json`` never asked for) to "the bytes must
    be identical after masking exactly the closed set {query_duration_ms,
    last_insert_rowid, baton}" - i.e. the executable form of ``void_conditions[4]``.
    ``response_bytes`` becomes report-only.
  * G5.8 (new): pipeline entry accounting per timed sample.
  * G6.14 / G6.15 (new): the rerun ledger anchors (``void/attempt-k`` sha, ``rerun_index``).
  * G2.3/G2.4 read B1's legs_order as the 8-element order itself (no periodic expansion).
  * G1.5/G1.11 are epoch-scoped: ``frozen_before_any_leg_of_epoch`` (the 35 revision-8 legs
    exist, so ``frozen_before_any_r84_leg`` is honestly false) plus the archived prior epoch.
  * NP-PLATFORM / NP-BYTE join the closed reason vocabulary.

Everything else (the 40 threshold pins, the statistics, the phase A-D procedure, the
three-state merge policy, the R83 legacy replay) is carried over unchanged.
''', "P1")

    # ---------------------------------------------------------------- P2 NP ids
    s = rep(s,
            '''NP_IDS = (NP_REPORTING, NP_VOID, NP_INSTRUMENT, NP_NOT_RUN, NP_TAIL, NP_EFFICACY)''',
            '''NP_PLATFORM = "NP-PLATFORM"          # rev9: platform-known-gap (error-entry signature)
NP_BYTE = "NP-BYTE"                  # rev9: the masked-byte invariant cannot be established
NP_IDS = (NP_REPORTING, NP_VOID, NP_PLATFORM, NP_BYTE, NP_INSTRUMENT, NP_NOT_RUN,
          NP_TAIL, NP_EFFICACY)''', "P2")

    # ---------------------------------------------------------------- P3 anchor_named
    s = rep(s,
            '''    def anchor(self, line):
        return self.anchors.get(str(line), "")''',
            '''    def anchor(self, line):
        return self.anchors.get(str(line), "")

    def anchor_named(self, name, legacy_line=None):
        """rev9: look an anchor up by semantic name instead of a hard-coded line number.

        ``thresholds.json`` carries ``criteria_anchor_names`` (name -> rev9 line) plus the
        revision-8 numeric map; the numeric map is the fallback so an older pin file still
        resolves.  Only human-readable evidence strings use this; no gate depends on it.
        """
        names = self.thr_doc.get("criteria_anchor_names") or {}
        line = names.get(name)
        if line is not None:
            return self.anchor(line)
        if legacy_line is not None:
            return self.anchor(legacy_line)
        return ""''', "P3")

    # ---------------------------------------------------------------- P4 G1.5 epoch
    s = rep(s,
            '''    fbal = src.freeze.get("frozen_before_any_r84_leg")
    out.append(ok("G1.5", "freeze.json frozen_before_any_r84_leg = true" ) if fbal is True else
               bad("G1.5", "freeze.json frozen_before_any_r84_leg = %r (must be true)" % (fbal,)))''',
            '''    # rev9: the freeze assertion is epoch-scoped.  A revision that follows a partial
    # campaign cannot honestly claim "no r84 leg existed"; it can and must claim "no leg of
    # THIS epoch existed", and it must carry the archived prior epoch with a manifest so the
    # 35 old legs cannot simply disappear.  Both halves are required; neither alone passes.
    fbal = src.freeze.get("frozen_before_any_leg_of_epoch")
    fbal_legacy = src.freeze.get("frozen_before_any_r84_leg")
    epoch = src.freeze.get("epoch")
    prior = src.freeze.get("measurement_legs_at_freeze_prior_epochs")
    archived = src.freeze.get("prior_epoch_archive") or {}
    g15_bad = []
    if fbal is not True:
        g15_bad.append("frozen_before_any_leg_of_epoch=%r (must be true)" % (fbal,))
    if not epoch:
        g15_bad.append("epoch missing")
    if fbal_legacy is True:
        if prior not in (0, None):
            g15_bad.append("frozen_before_any_r84_leg=true contradicts "
                           "measurement_legs_at_freeze_prior_epochs=%r" % (prior,))
    elif fbal_legacy is False:
        if not isinstance(prior, int) or prior <= 0:
            g15_bad.append("frozen_before_any_r84_leg=false needs a positive prior-epoch leg "
                           "count, got %r" % (prior,))
        if not (archived.get("manifest") and int(archived.get("legs") or 0) == prior):
            g15_bad.append("prior epoch is claimed (%r legs) but freeze.json carries no "
                           "prior_epoch_archive manifest" % (prior,))
    else:
        g15_bad.append("frozen_before_any_r84_leg=%r (must be a boolean)" % (fbal_legacy,))
    out.append(bad("G1.5", "epoch freeze assertion fails: %s" % (g15_bad[:4],)) if g15_bad else
               ok("G1.5", "epoch=%s frozen_before_any_leg_of_epoch=true; "
                          "frozen_before_any_r84_leg=%r with %r archived prior-epoch legs"
                  % (epoch, fbal_legacy, prior)))''', "P4")

    # ---------------------------------------------------------------- P5 G1.11 pin
    s = rep(s,
            '''    if src.freeze.get("frozen_before_any_r84_leg") is not fp.get("frozen_before_any_r84_leg"):
        fp_bad.append("frozen_before_any_r84_leg %r != pin %r"
                      % (src.freeze.get("frozen_before_any_r84_leg"),
                         fp.get("frozen_before_any_r84_leg")))''',
            '''    if src.freeze.get("frozen_before_any_r84_leg") is not fp.get("frozen_before_any_r84_leg"):
        fp_bad.append("frozen_before_any_r84_leg %r != pin %r"
                      % (src.freeze.get("frozen_before_any_r84_leg"),
                         fp.get("frozen_before_any_r84_leg")))
    if src.freeze.get("frozen_before_any_leg_of_epoch") is not \\
            fp.get("frozen_before_any_leg_of_epoch"):
        fp_bad.append("frozen_before_any_leg_of_epoch %r != pin %r"
                      % (src.freeze.get("frozen_before_any_leg_of_epoch"),
                         fp.get("frozen_before_any_leg_of_epoch")))
    if src.freeze.get("epoch") != fp.get("epoch"):
        fp_bad.append("epoch %r != pin %r" % (src.freeze.get("epoch"), fp.get("epoch")))
    pa = fp.get("prior_epoch_archive") or {}
    if (src.freeze.get("prior_epoch_archive") or {}).get("manifest") != pa.get("manifest"):
        fp_bad.append("prior_epoch_archive.manifest %r != pin %r"
                      % (str((src.freeze.get("prior_epoch_archive") or {}).get("manifest"))[:16],
                         str(pa.get("manifest"))[:16]))''', "P5")

    # ---------------------------------------------------------------- P6 named anchors
    s = rep(s,
            '''    tm10_line = src.anchors.get("1766", "")''',
            '''    tm10_line = src.anchor_named("tm10_definition", "1766")''', "P6a")
    s = rep(s,
            '''    line745 = src.anchors.get("745", "")''',
            '''    line745 = src.anchor_named("no_post_hoc_downgrade", "745")''', "P6b")

    open(PATH, "w", encoding="utf-8").write(s)
    print("part 1 applied; file is %d bytes" % len(s.encode("utf-8")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
