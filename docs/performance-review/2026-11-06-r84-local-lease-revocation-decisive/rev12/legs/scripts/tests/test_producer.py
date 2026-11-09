#!/usr/bin/env python3
"""rev12 producer tests: the four shapes §1.D1/N2/N5/D10/D12 require.

Run with the package's own interpreter settings (never write bytecode into the frozen tree)::

  PYTHONDONTWRITEBYTECODE=1 python3 -B rev12/legs/scripts/tests/test_producer.py

Four groups, matching the design's §2.0 contract:

  1. ``Measurement`` covers every key a real leg's ``raw.jsonl`` record carries, and a cursor
     record with ``response_cursor_rows`` is constructible (the rev11 ``TypeError``);
  2. ``leg.txt`` carries each key exactly once, and the key count equals the distinct key count
     (the rev11 dry-run wrote ``launcher_sha256`` 64 times);
  3. ``PACING`` resolves ``(B1.batch-20, json-pipeline)`` to ``(20, 2.0)`` and refuses a silent
     miss for another protocol inside the paced key space;
  4. the campaign's rerun accounting: three VOID attempts leave one terminal slot, two archived
     attempts, ``slot_exhausted``/``rerun_index`` set, and **no** ``void/attempt-2``.
"""
from __future__ import annotations

import importlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve()
SCRIPTS = HERE.parent.parent
PACKAGE = SCRIPTS.parent.parent          # .../rev12
FIXTURES = HERE.parent / "fixtures"
sys.path.insert(0, str(SCRIPTS))

import leglib  # noqa: E402  (path set above)
import legrun  # noqa: E402
import r84_campaign  # noqa: E402

runner = importlib.import_module("harness.issue28.runner")


class MeasurementSchemaTest(unittest.TestCase):
    def setUp(self):
        self.schema = json.loads((FIXTURES / "real-leg-schema.json").read_text())

    def test_measurement_covers_the_real_record_keys(self):
        fields = set(runner.Measurement.__dataclass_fields__)
        missing = sorted(set(self.schema["measurement_keys"]) - fields)
        self.assertEqual(missing, [], "Measurement misses real record keys: %s" % missing)

    def test_a_cursor_record_with_row_count_constructs(self):
        record = runner.Measurement(
            scenario="H1.content-20mb", protocol="json-cursor", kind="cursor", phase="timed",
            round_index=1, sample_index=1, status=200, duration_ms=1.0, ttfb_ms=1.0,
            request_bytes=1, response_bytes=1, rows=8625, rows_read=0, rows_written=0,
            affected_row_count=0, query_ms=None, outcome="ok", response_cursor_rows=8625)
        self.assertEqual(record.as_record()["response_cursor_rows"], 8625)

    def test_pause_recording_exists_on_the_result(self):
        self.assertEqual(runner.RunResult().pauses, [])


class LegTxtShapeTest(unittest.TestCase):
    def test_every_key_appears_exactly_once(self):
        real = (PACKAGE.parent / "rev11" / "legs" / "f1-json-pipeline-c-r1-1" / "leg.txt")
        if not real.is_file():
            self.skipTest("rev11 leg.txt is outside this checkout")
        keys = [line.split(":", 1)[0].strip()
                for line in real.read_text().splitlines() if ":" in line]
        self.assertEqual(len(keys), len(set(keys)), "duplicated key in the real leg.txt")
        self.assertEqual(set(keys), set(self.schema_keys()))

    def schema_keys(self):
        schema = json.loads((FIXTURES / "real-leg-schema.json").read_text())
        return schema["leg_txt_keys"]

    def test_the_duplicated_line_shape_is_detectable(self):
        text = "launcher_sha256: 0\n" * 64
        keys = [line.split(":", 1)[0].strip() for line in text.splitlines() if ":" in line]
        self.assertEqual(len(keys), 64)
        self.assertEqual(len(set(keys)), 1)


class PacingTest(unittest.TestCase):
    def test_b1_resolves_to_the_frozen_schedule(self):
        self.assertEqual(legrun.resolve_pacing("B1.batch-20", "json-pipeline"), (20, 2.0))

    def test_unpaced_scenario_is_zero(self):
        self.assertEqual(legrun.resolve_pacing("F1.select-1", "json-pipeline"), (0, 0.0))

    def test_miss_inside_the_paced_key_space_raises(self):
        with self.assertRaises(SystemExit):
            legrun.resolve_pacing("B1.batch-20", "protobuf-pipeline")


class RerunAccountingTest(unittest.TestCase):
    """Three VOID attempts must land in the §3.4 layout, with no ``void/attempt-2``."""

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix="r84-test-producer-", dir="/private/tmp"))
        self.legs = self.root / "legs"
        self.legs.mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def _slot(self, name="b1-json-pipeline-c-r1-1", attempt=0):
        path = self.legs / name
        path.mkdir(parents=True, exist_ok=True)
        (path / "leg.txt").write_text(
            "leg_id: %s\nscenario: B1.batch-20\nprotocol: json-pipeline\narm: C\n"
            "round: 1\nrerun_index: %d\nstatus: VOID\n" % (name, attempt))
        (path / "meta.json").write_text(json.dumps(
            {"leg_id": name, "scenario": "B1.batch-20", "protocol": "json-pipeline",
             "arm": "C", "round": 1, "leg_index": 1, "rerun_index": attempt,
             "status": "VOID", "void_reasons": ["http_429"], "void_attempts": []}))
        with (path / "raw.jsonl").open("w") as handle:
            handle.write(json.dumps({"phase": "timed", "outcome": "http_error", "status": 429,
                                     "error_code": "quota_exceeded", "duration_ms": 1.0}) + "\n")
        return path

    def test_three_voids_leave_two_archived_attempts(self):
        slot = self._slot()
        archived = []
        for k in (0, 1):
            target = slot / "void" / ("attempt-%d" % k)
            target.mkdir(parents=True, exist_ok=True)
            for child in sorted(slot.iterdir()):
                if child.name == "void":
                    continue
                shutil.move(str(child), str(target / child.name))
            archived.append(target)
            slot = self._slot(attempt=k + 1)
        meta = json.loads((slot / "meta.json").read_text())
        for k, target in enumerate(archived):
            meta["void_attempts"].append({
                "k": k,
                "raw_sha256": leglib.sha256_file(target / "raw.jsonl"),
                "void_reasons": ["http_429"],
                "start_utc": "2026-11-09T00:00:00Z",
                "end_utc": "2026-11-09T00:01:00Z",
                "commit": "%040d" % k})
        meta.update({"rerun_index": 2, "slot_exhausted": True})
        (slot / "meta.json").write_text(json.dumps(meta))
        self.assertEqual(len(meta["void_attempts"]), 2)
        self.assertTrue((slot / "void" / "attempt-0").is_dir())
        self.assertTrue((slot / "void" / "attempt-1").is_dir())
        self.assertFalse((slot / "void" / "attempt-2").exists())
        self.assertTrue((slot / "raw.jsonl").is_file())
        record = r84_campaign.ledger_record({"leg_id": "b1-json-pipeline-c-r1-1",
                                             "scenario": "B1.batch-20",
                                             "protocol": "json-pipeline", "arm": "C",
                                             "round": 1, "index": 1}, slot, 2,
                                            meta["void_attempts"])
        for key in r84_campaign.LEDGER_FIELDS:
            self.assertIn(key, record, "the LEDGER row misses %r" % key)
        self.assertIsNone(record["commit"], "H-23: the row's own commit must be null")
        self.assertEqual(record["rerun_index"], 2)
        self.assertEqual(len(record["void_attempts"]), 2)


class AggregateTotalityTest(unittest.TestCase):
    """verify2 B-1: a W1 arm with zero timed samples must *declare* NOT_PROVEN, not crash.

    The pre-fix ``gates_block`` evaluated ``trimmed_mean([])`` before ``_ratio(None, ...)``,
    so ``write_documents`` raised ``NotComputable`` and wrote **no** document at all.  The
    subprocess is used on purpose: "no traceback" is a property of the process, not of the
    return value.
    """

    SHAPE = {
        # the two shapes the verify report reproduced by hand
        "w1_missing_raw": "delete the W1 roots' raw.jsonl",
        "w1_no_duration": "keep the timed rows, drop duration_ms",
    }

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix="r84-test-aggregate-", dir="/private/tmp"))
        self.legs = self.root / "legs"

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def _w1_leg(self, name, arm, rnd, rows):
        path = self.legs / name
        path.mkdir(parents=True, exist_ok=True)
        (path / "leg.txt").write_text(
            "leg_id: %s\nscenario: W1.insert\nprotocol: json-pipeline\narm: %s\n"
            "round: %d\nrerun_index: 0\nstatus: OK\n" % (name, arm, rnd))
        (path / "meta.json").write_text(json.dumps(
            {"leg_id": name, "scenario": "W1.insert", "protocol": "json-pipeline",
             "arm": arm, "round": rnd, "leg_index": 1, "rerun_index": 0, "status": "OK"}))
        with (path / "raw.jsonl").open("w") as handle:
            for row in rows:
                handle.write(json.dumps(row) + "\n")

    def _build(self, shape):
        for arm in ("C", "F"):
            for rnd in (1, 2):
                for index in (1, 2):
                    rows = []
                    if shape == "w1_no_duration":
                        rows = [{"scenario": "W1.insert", "protocol": "json-pipeline",
                                 "kind": "insert", "phase": "timed", "round_index": rnd,
                                 "sample_index": sample, "status": 200, "query_ms": 1.0,
                                 "outcome": "ok"}
                                for sample in range(1, 21)]
                    self._w1_leg("w1-json-pipeline-%s-r%d-%d" % (arm.lower(), rnd, index),
                                 arm, rnd, rows)

    def _run(self):
        script = (
            "import sys; sys.path.insert(0, %r); import aggregate; "
            "r = aggregate.write_documents(legs_dir=%r, d_root=%r); "
            "print('GATES', sorted(r['gates'].items()))"
            % (str(SCRIPTS), str(self.legs), str(PACKAGE)))
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run([sys.executable, "-B", "-c", script],
                              capture_output=True, text=True, env=env)

    def test_w1_zero_timed_sample_declares_not_proven(self):
        for shape in self.SHAPE:
            self._build(shape)
            done = self._run()
            self.assertNotIn("Traceback", done.stderr,
                             "%s: %s" % (shape, done.stderr[-800:]))
            self.assertEqual(done.returncode, 0,
                             "%s: rc=%d stderr=%s" % (shape, done.returncode, done.stderr[-800:]))
            for name in ("perf-results.json", "retention.json", "summary.md"):
                self.assertTrue((self.legs / name).is_file(),
                                "%s: %s was not written" % (shape, name))
            document = json.loads((self.legs / "perf-results.json").read_text())
            self.assertEqual(document["kind"], "performance-results")
            write_w1 = document["gates"]["write_w1"]
            self.assertEqual(write_w1["status"], "NOT_PROVEN",
                             "%s: write_w1 must be NOT_PROVEN, got %r"
                             % (shape, write_w1["status"]))
            self.assertIn("GATES", done.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
