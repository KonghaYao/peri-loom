#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run the **17 inherited rev10 negative controls** against a rev12-layout rehearsal tree.

Why this exists (deviation D-44): design §1.N2 / D-29 moved the rehearsal legs from
``<root>/legs`` to ``<root>/<ROUND_DIR>/legs`` so that ``G6.17`` goes through the real relative
path.  ``checks/fixtures/inject_rev10.py`` still resolves ``<root>/legs`` (its 17 control
definitions are frozen and must stay byte-identical).  This module therefore *re-binds* the
five path helpers and the checker invocation of the imported module -- it never copies or
edits a control definition -- and then calls ``inject_rev10.main()`` unchanged.

The result is the same 17 controls, the same expected checks and the same report format; only
the legs directory and the evaluation frame (``dryrun``) follow the current layout.

Usage::

  PYTHONDONTWRITEBYTECODE=1 python3 -B checks/fixtures/inherited_controls_rev12.py \\
      /private/tmp/r84-rev12-dryrun \\
      --out /private/tmp/r84-neg10-trees --report /private/tmp/r84-neg10-report
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import inject_rev10 as legacy                                        # noqa: E402

ROUND_DIR = "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12"


def legs_dir(tree):
    """The rehearsal legs directory of the current layout."""
    return pathlib.Path(tree) / ROUND_DIR / "legs"


def _rewrite(path, mutator):
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    rows = mutator(rows)
    path.write_text("".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows))


def edit_leg(tree, leg_id, mutator):
    _rewrite(legs_dir(tree) / leg_id / "raw.jsonl", mutator)


def edit_leg_txt(tree, leg_id, mutator):
    path = legs_dir(tree) / leg_id / "leg.txt"
    lines = path.read_text().splitlines()
    path.write_text("\n".join(mutator(lines)) + "\n")


def edit_meta(tree, leg_id, mutator):
    path = legs_dir(tree) / leg_id / "meta.json"
    meta = json.loads(path.read_text())
    mutator(meta)
    path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")


def edit_ledger(tree, mutator):
    _rewrite(legs_dir(tree) / "LEDGER.jsonl", mutator)


def checker_status(tree, criteria=None, check_py=None, extra_env=None):
    """``inject_rev10.checker_status`` with the rev12 legs path and ``--frame dryrun``."""
    out = pathlib.Path(tree) / "checker.json"
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if extra_env:
        env.update(extra_env)
    # the checker resolves every package-relative artefact (gate0/**, pins, MANIFEST) from
    # ``dirname(--criteria)``; the rehearsal tree carries its own copies, so the default must
    # point inside the tree or G1.11/G1.13/G1.14 compare the tree's bytes with the package's.
    tree_criteria = pathlib.Path(tree) / ROUND_DIR / "criteria.json"
    default_criteria = tree_criteria if tree_criteria.is_file() else (legacy.ROOT / "criteria.json")
    # use the *tree's* checker when it has one: its DEFAULT_PINS/THRESHOLDS/DELTA resolve
    # next to itself, exactly like the standard rehearsal invocation.  (The package checker
    # would silently compare the tree's bytes against the package's pins.)
    tree_check = pathlib.Path(tree) / ROUND_DIR / "checks" / "check.py"
    default_check = tree_check if tree_check.is_file() else legacy.CHECK
    command = [sys.executable, "-B", str(check_py or default_check),
               "--legs", str(legs_dir(tree)),
               "--criteria", str(criteria or default_criteria),
               "--frame", "dryrun",
               "--r83-root", legacy.R83,
               "--freeze", str(pathlib.Path(tree) / "identity/freeze.json"),
               "--freeze-txt", str(pathlib.Path(tree) / "identity/freeze.txt"),
               "--json-out", str(out), "--quiet"]
    proc = subprocess.run(command, cwd=str(legacy.ROOT), stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env=env)
    stdout = proc.stdout.decode("utf-8", "replace")
    stderr = proc.stderr.decode("utf-8", "replace")
    if not out.is_file():
        return {}, "CHECKER-ERROR", (stdout + stderr)[-400:]
    report = json.loads(out.read_text())
    status = {}
    for item in report.get("static", []) + report.get("data", []):
        status[item["id"]] = (item["status"], item["evidence"])
    return status, report.get("verdict"), ""


def control_cursor_step_mismatch(tree):
    """N13's mutation, re-anchored to the rev12 record schema (D-44b).

    ``inject_rev10`` selects the H1 rows by ``record_type == "cursor_timed"``; the rev12
    rehearsal writes ``Measurement.as_record()`` rows (``kind="read-cursor"``,
    ``phase="timed"``, no ``record_type``), so the original selector matches nothing and the
    control silently stops testing anything.  The mutation itself (``response_step_count = 2``) and the
    expected check (``G5.7`` FAIL) are unchanged.
    """
    edit_leg(tree, "h1-json-cursor-c-r1-1",
             lambda rows: [dict(row, response_step_count=2)
                           if row.get("kind") == "read-cursor" and row.get("phase") == "timed"
                           else row for row in rows])


def install():
    legacy.edit_leg = edit_leg
    legacy.edit_leg_txt = edit_leg_txt
    legacy.edit_meta = edit_meta
    legacy.edit_ledger = edit_ledger
    legacy.checker_status = checker_status
    # ``CONTROLS`` stores the function object at import time, so the re-anchored mutation has
    # to replace that entry (same id, same title, same expected check, same position).
    legacy.CONTROLS = [
        (entry[0], entry[1], control_cursor_step_mismatch, entry[3]) + tuple(entry[4:])
        if entry[0] == "N13" else entry
        for entry in legacy.CONTROLS]


def main(argv=None):
    install()
    return legacy.main(argv)


if __name__ == "__main__":
    sys.exit(main())
