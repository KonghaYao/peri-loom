#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V18 / §6.3 item 27 — the sixteen ``meta`` shapes against the *live* ``slot_layout_state``.

Design §10.11(9.4) freezes the expected table:

    rerun_index missing / 0 / 1-with-void        -> accepted   (legal, must not tighten)
    rerun_index {} / [] / "" / "0"               -> third      (v7 tightens accepted -> third)
    rerun_index true / 2.0                       -> third      (were already third)
    slot_exhausted missing / false               -> accepted   (legal, must not tighten)
    slot_exhausted "yes" / 1 / 0 / [] / {}       -> third      (v7 tightens accepted -> third)

Summary: **9 accepted -> third, 0 third -> accepted, 5 legal unchanged, 2 already third.**

Usage: ``PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/v18/check_shapes.py``
Exit 0 iff every shape lands on the frozen expectation.
"""

from __future__ import annotations

import json
import os
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
CHECKS = HERE.parent.parent
sys.path.insert(0, str(CHECKS))
import check as checker                                            # noqa: E402


class StubLeg:
    """Only the two attributes ``slot_layout_state`` reads."""

    def __init__(self, meta, path):
        self.meta = meta
        self.path = path


def main():
    doc = json.loads((HERE / "shapes.json").read_text(encoding="utf-8"))
    rows = doc["shapes"]
    tightened = loosened = unchanged = already = 0
    bad = []
    for row in rows:
        with tempfile.TemporaryDirectory() as tmp:
            if row["void_dirs"]:
                for name in row["void_dirs"]:
                    os.makedirs(os.path.join(tmp, "void", name))
            got = checker.slot_layout_state(StubLeg(dict(row["meta"]), tmp))
        want = row["expected_state"]
        if got != want:
            bad.append("%s: got %s want %s" % (row["name"], got, want))
        if row["expected_v6_state"] != want:
            if row["expected_v6_state"] == "accepted" and want == "third":
                tightened += 1
            elif row["expected_v6_state"] == "third" and want == "accepted":
                loosened += 1
        elif want == "accepted":
            unchanged += 1
        else:
            already += 1
        print("%-28s %-10s (v6 %s)" % (row["name"], got, row["expected_v6_state"]))
    print("SHAPES total=%d accepted_to_third=%d third_to_accepted=%d legal_unchanged=%d "
          "already_third=%d mismatches=%d"
          % (len(rows), tightened, loosened, unchanged, already, len(bad)))
    for item in bad:
        print("  " + item)
    print("V18-SHAPES %s" % ("PASS" if not bad else "FAIL"))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
