import importlib.util
import json
import pathlib
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest

SOURCE = pathlib.Path(__file__).resolve().parents[1] / "dev.py"
SPEC = importlib.util.spec_from_file_location("peri_dev_recovery", SOURCE)
dev = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = dev
SPEC.loader.exec_module(dev)


class Arguments:
    def __init__(self, run_dir):
        self.run_dir = str(run_dir)
        self.recover = True
        self.backend = "local"
        self.listen = "127.0.0.1:19443"
        self.tls = False


def configuration(root):
    return {
        "generation": "a" * 64,
        "directory": str(root / "owned-proof"),
        "key_file": str(root / "owned-proof.key"),
        "workers": {"worker-a": "b" * 64, "worker-b": "c" * 64},
    }


def project_for(root):
    project = dev.Project(Arguments(root))
    project.config = {"owned_stop_proof": configuration(root), "broker_listen": "127.0.0.1:19444"}
    project.launch = {"backend": "local", "listen": "127.0.0.1:19443",
                      "authority": "127.0.0.1:19445",
                      "workers": {"worker-a": {"address": "127.0.0.1:19446"},
                                  "worker-b": {"address": "127.0.0.1:19447"}},
                      "local_object_pack": False, "completion_journal": False}
    return project


def synthetic_platform():
    return {
        "version": 1,
        "kind": "platform_recovery_inspection",
        "state": {"revision": 11, "checksum": "d" * 64, "floor_revision": 11,
                  "operations_checkpoint": "11", "owned_run_generation": "e" * 64},
        "journal": {"sha256": "f" * 64, "records": 8, "verified": True},
        "operations": {"total": 1, "terminal": 1, "pending": 0,
                       "known": ["operation-1"], "unknown": [],
                       "terminal_sha256": "1" * 64},
        "audit": {"head": "2" * 64, "records": 16, "verified": True, "rotation_pending": False},
        "platform_digest": "",
        "failure": None,
    }


def synthetic_storage():
    return {
        "version": 1,
        "kind": "storage_verification",
        "backend": "local",
        "root": {"revision": 19, "incarnation": "3" * 64, "checksum": "4" * 64},
        "seal": {"present": True, "clean": False, "owner": "5" * 64,
                 "etag": "6" * 64, "sha256": "7" * 64},
        "manifest": {"generation": 1, "checksum": "8" * 64, "logical_db_size": 4096,
                     "page_count": 1, "segments": {"0": "9" * 64}},
        "wal": {"index_checksum": "a" * 64, "commit_lsn": 4, "frame_count": 4,
                "chunks": 4, "receipts_verified": True},
        "counts": {"objects_verified": 18, "blobs_verified": 0},
        "storage_digest": "",
        "failure": None,
    }


def with_digest(report, field):
    body = {key: value for key, value in report.items() if key not in (field, "failure")}
    report[field] = dev.canonical_sha256(body)
    return report


class CanonicalJsonTests(unittest.TestCase):
    def test_encoding_is_deterministic_and_matches_frozen_rules(self):
        value = {"z": 1, "a": [True, False, "text"], "m": {"b": 2, "a": 1}}
        self.assertEqual(dev.canonical_json_text(value),
                         '{"a":["true","false","text"],"m":{"a":1,"b":2},"z":1}')
        self.assertEqual(dev.canonical_json_text(value), dev.canonical_json_text(value))

    def test_null_float_and_non_string_keys_are_rejected(self):
        for invalid in (None, 1.5, {"a": None}, {1: "x"}):
            with self.assertRaises(ValueError):
                dev.canonical_json_text(invalid)

    def test_argv_digest_is_sha256_of_canonical_array(self):
        argv = ["peri-loom-v1", "authority", "backend"]
        self.assertEqual(dev.argv_sha256(argv), dev.canonical_sha256(argv))
        self.assertNotEqual(dev.argv_sha256(argv), dev.argv_sha256(argv + ["--reconciled"]))

    def test_is_sha256_requires_lowercase_64_hex(self):
        self.assertTrue(dev.is_sha256("a" * 64))
        self.assertFalse(dev.is_sha256("A" * 64))
        self.assertFalse(dev.is_sha256("a" * 63))


class ReadinessTests(unittest.TestCase):
    def test_decision_table(self):
        cases = [
            ({"ready": True}, {"operations": {"total": 0}}, "announced", "launcher_attempt"),
            ({"ready": False}, {"operations": {"total": 1}}, "announced", "operations_inference"),
            (None, {"operations": {"total": 1}}, "announced", "operations_inference"),
            ({"ready": False}, {"operations": {"total": 0}}, "not_announced", "launcher_attempt"),
            (None, {"operations": {"total": 0}}, "unknown", "unknown"),
            (None, None, "unknown", "unknown"),
        ]
        with tempfile.TemporaryDirectory() as root:
            project = project_for(pathlib.Path(root))
            for attempt, platform, value, source in cases:
                with self.subTest(attempt=attempt, platform=platform):
                    self.assertEqual(project.recovery_readiness(attempt, platform),
                                     {"value": value, "source": source})


class AttemptLifecycleTests(unittest.TestCase):
    def test_attempt_directories_are_private_numbered_and_atomic(self):
        with tempfile.TemporaryDirectory() as root:
            root = pathlib.Path(root)
            (root / "authority").mkdir()
            (root / "authority/authority.lock").write_bytes(b"dirty\n")
            project = project_for(root)
            first = project.begin_recovery_attempt(configuration(root))
            self.assertEqual(first["attempt"], 1)
            directory = project.recovery_attempt["directory"]
            self.assertEqual(stat.S_IMODE(directory.stat().st_mode), 0o700)
            attempt_path = directory / "attempt.json"
            self.assertEqual(stat.S_IMODE(attempt_path.stat().st_mode), 0o600)
            self.assertEqual(json.loads(attempt_path.read_text())["phase"], "prepared")
            self.assertEqual([entry.name for entry in directory.iterdir()], ["attempt.json"])

            project.write_recovery_attempt(configuration(root), phase="evidence_ready")
            self.assertEqual(json.loads(attempt_path.read_text())["phase"], "evidence_ready")

            second = project.begin_recovery_attempt(configuration(root))
            self.assertEqual(second["attempt"], 2)
            self.assertNotEqual(project.recovery_attempt["directory"], directory)

    def test_failure_classification_uses_phase(self):
        with tempfile.TemporaryDirectory() as root:
            root = pathlib.Path(root)
            (root / "authority").mkdir()
            (root / "authority/authority.lock").write_bytes(b"dirty\n")
            project = project_for(root)
            project.begin_recovery_attempt(configuration(root))
            project.fail_recovery_attempt(RuntimeError("inspection failed"))
            record = json.loads((project.recovery_attempt["directory"] / "attempt.json").read_text())
            self.assertEqual(record["phase"], "failed")
            self.assertEqual(record["result"]["outcome"], "refused")

            project.begin_recovery_attempt(configuration(root))
            project.write_recovery_attempt(configuration(root), phase="authority_starting")
            project.fail_recovery_attempt(RuntimeError("authority failed"))
            record = json.loads((project.recovery_attempt["directory"] / "attempt.json").read_text())
            self.assertEqual(record["result"]["outcome"], "failed")

    def test_clean_result_is_never_overwritten_by_a_failure(self):
        with tempfile.TemporaryDirectory() as root:
            root = pathlib.Path(root)
            (root / "authority").mkdir()
            (root / "authority/authority.lock").write_bytes(b"dirty\n")
            project = project_for(root)
            project.begin_recovery_attempt(configuration(root))
            project.write_recovery_attempt(configuration(root), phase="stopped",
                                           result={"outcome": "clean"})
            project.fail_recovery_attempt(RuntimeError("late failure"))
            record = json.loads((project.recovery_attempt["directory"] / "attempt.json").read_text())
            self.assertEqual(record["result"]["outcome"], "clean")


class ReportTests(unittest.TestCase):
    def test_report_digest_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as root:
            project = project_for(pathlib.Path(root))
            storage = with_digest(synthetic_storage(), "storage_digest")
            self.assertTrue(project.report_digest_valid(storage, "storage_digest"))
            storage["wal"]["commit_lsn"] += 1
            self.assertFalse(project.report_digest_valid(storage, "storage_digest"))
            storage = with_digest(synthetic_storage(), "storage_digest")
            storage["failure"] = {"step": "x", "message": "y"}
            self.assertFalse(project.report_digest_valid(storage, "storage_digest"))

    def test_recovery_tool_keeps_a_failure_report(self):
        with tempfile.TemporaryDirectory() as root:
            root = pathlib.Path(root)
            project = project_for(root)
            output = root / "report.json"
            script = textwrap.dedent(
                "import json,sys\n"
                "json.dump({'version':1,'failure':{'step':'audit','message':'broken'}}, open(sys.argv[1],'w'))\n"
                "sys.exit(1)\n")
            report, error = project.run_recovery_tool(
                [sys.executable, "-c", script, str(output)], output, "probe")
            self.assertIsNotNone(error)
            self.assertEqual(report["failure"]["step"], "audit")
            self.assertIn("probe failed", str(error))


class PreFactsTests(unittest.TestCase):
    def prepare(self, root):
        (root / "authority").mkdir()
        (root / "authority/authority.lock").write_bytes(b"dirty\n")
        stop = root / "launcher-stop.json"
        archive = root / "launcher-stop.pre-recovery.json"
        stage = {"name": "authority", "joined": True, "pid": 4242,
                 "argv_sha256": dev.argv_sha256(["rust", "authority"])}
        stop.write_text(json.dumps({"generation": "a" * 64, "stages": [stage]}))
        archive.write_text(stop.read_text())
        return stop, archive, {"generation": "a" * 64, "stages": [stage]}

    def test_missing_join_evidence_refuses_pre_recovery_volume(self):
        with tempfile.TemporaryDirectory() as root:
            root = pathlib.Path(root)
            stop, archive, record = self.prepare(root)
            project = project_for(root)
            record["stages"][0].pop("joined")
            with self.assertRaisesRegex(RuntimeError, "join was not observed"):
                project.recovery_pre_facts(stop, archive, record,
                                           synthetic_platform(), with_digest(synthetic_storage(), "storage_digest"))

    def test_missing_pid_or_argv_refuses(self):
        with tempfile.TemporaryDirectory() as root:
            root = pathlib.Path(root)
            stop, archive, record = self.prepare(root)
            project = project_for(root)
            for field in ("pid", "argv_sha256"):
                candidate = json.loads(json.dumps(record))
                candidate["stages"][0].pop(field)
                with self.assertRaisesRegex(RuntimeError, "pid/argv"):
                    project.recovery_pre_facts(stop, archive, candidate,
                                               synthetic_platform(), with_digest(synthetic_storage(), "storage_digest"))

    def test_successful_pre_facts_match_the_frozen_schema(self):
        with tempfile.TemporaryDirectory() as root:
            root = pathlib.Path(root)
            stop, archive, record = self.prepare(root)
            project = project_for(root)
            storage = with_digest(synthetic_storage(), "storage_digest")
            pre, extras = project.recovery_pre_facts(stop, archive, record,
                                                     synthetic_platform(), storage)
            self.assertEqual(set(pre), {"marker", "stop_record_sha256", "stop_record_archive_sha256",
                                        "seal", "authority", "storage_digest", "operations_digest",
                                        "known", "unknown"})
            self.assertEqual(pre["marker"], "dirty")
            self.assertEqual(pre["authority"], {"pid": 4242,
                                                "argv_sha256": dev.argv_sha256(["rust", "authority"]),
                                                "joined": True})
            self.assertEqual(pre["seal"]["etag"], "6" * 64)
            self.assertEqual(extras, {"operations_checkpoint": 11, "root_revision": 19})

    def test_wal_without_a_committed_prefix_is_refused(self):
        with tempfile.TemporaryDirectory() as root:
            root = pathlib.Path(root)
            stop, archive, record = self.prepare(root)
            project = project_for(root)
            storage = with_digest(synthetic_storage(), "storage_digest")
            storage["wal"]["commit_lsn"] = 0
            with self.assertRaisesRegex(RuntimeError, "committed prefix"):
                project.recovery_pre_facts(stop, archive, record, synthetic_platform(), storage)


class EvidenceTests(unittest.TestCase):
    def test_evidence_is_version_two_with_local_replay_semantics(self):
        with tempfile.TemporaryDirectory() as root:
            root = pathlib.Path(root)
            project = project_for(root)
            platform = with_digest(synthetic_platform(), "platform_digest")
            storage = with_digest(synthetic_storage(), "storage_digest")
            pre = {"seal": {"owner": "5" * 64, "etag": "6" * 64, "sha256": "7" * 64, "clean": False},
                   "authority": {"pid": 4242, "argv_sha256": "b" * 64, "joined": True}}
            evidence = project.recovery_evidence(configuration(root), pre,
                                                 {"operations_checkpoint": 11, "root_revision": 19},
                                                 platform, storage)
            self.assertEqual(evidence["version"], 2)
            self.assertEqual(evidence["backend"], "local")
            self.assertEqual(evidence["readiness"], "announced")
            self.assertFalse(evidence["operations"]["readback_verified"])
            self.assertTrue(evidence["operations"]["durable_prefix_replayed"])
            self.assertEqual(evidence["operations"]["operations_checkpoint"], 11)
            self.assertEqual(evidence["operations"]["floor_revision"], 11)
            self.assertEqual(evidence["operations"]["root_revision"], 19)
            self.assertEqual(evidence["storage_digest"], storage["storage_digest"])
            self.assertNotIn("preserved_snapshot", evidence)
            self.assertNotIn("remote_terminal", evidence)


class LockTests(unittest.TestCase):
    def test_flock_is_free_detects_a_live_owner(self):
        with tempfile.TemporaryDirectory() as root:
            path = pathlib.Path(root) / "state.lock"
            path.write_bytes(b"")
            script = textwrap.dedent(
                "import fcntl,sys\n"
                "handle=open(sys.argv[1],'r')\n"
                "fcntl.flock(handle, fcntl.LOCK_EX)\n"
                "print('locked', flush=True)\n"
                "sys.stdin.read(1)\n")
            child = subprocess.Popen([sys.executable, "-c", script, str(path)],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
            try:
                self.assertEqual(child.stdout.readline().strip(), "locked")
                self.assertFalse(dev.flock_is_free(path))
            finally:
                child.stdin.write("x")
                child.stdin.flush()
                child.wait(timeout=10)
            self.assertTrue(dev.flock_is_free(path))


class SourceShapeTests(unittest.TestCase):
    def test_failed_recovery_is_not_a_startup_failure(self):
        source = SOURCE.read_text()
        self.assertIn("and not project.recovery", source)


if __name__ == "__main__":
    unittest.main()
