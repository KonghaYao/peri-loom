import argparse
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


source = pathlib.Path(__file__).resolve().parents[1] / "dev.py"
spec = importlib.util.spec_from_file_location("peri_session_validation_launcher", source)
dev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dev)


class ChildrenStarted(RuntimeError):
    pass


class SessionValidationEnvironmentTests(unittest.TestCase):
    def test_explicit_values_reach_only_worker_children(self):
        # Exercise the actual launcher's child environments, using a small real
        # subprocess instead of starting a database or opening service sockets.
        probe = (
            "import json,os; print(json.dumps({"
            "'value':os.environ.get('PERI_SESSION_VALIDATION_LOCAL'),"
            "'unrelated':os.environ.get('PERI_UNRELATED_SECRET')}))"
        )
        for value in (None, "0", "1", "unexpected"):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as directory:
                environment = dev.safe_environment()
                environment["PERI_UNRELATED_SECRET"] = "synthetic-not-live"
                if value is not None:
                    environment["PERI_SESSION_VALIDATION_LOCAL"] = value
                project = dev.Project(argparse.Namespace(
                    run_dir=directory, no_build=True, backend="local",
                    listen="127.0.0.1:19443", tls=False,
                    writer_admission=False, sql_open_observer=False,
                ))
                observed = {}

                def start_probe(name, command, child_environment):
                    child = subprocess.run(
                        [sys.executable, "-c", probe], env=child_environment,
                        capture_output=True, text=True, check=True, timeout=5,
                    )
                    observed[name] = json.loads(child.stdout)

                try:
                    with patch.dict(dev.os.environ, environment, clear=True), \
                            patch.object(dev, "free_address", side_effect=[
                                "127.0.0.1:19444", "127.0.0.1:19445",
                                "127.0.0.1:19446", "127.0.0.1:19447",
                            ]), \
                            patch.object(dev, "verify_addresses_available"), \
                            patch.object(project, "start", side_effect=start_probe), \
                            patch.object(project, "start_maintenance", side_effect=ChildrenStarted):
                        with self.assertRaises(ChildrenStarted):
                            project.run()
                finally:
                    project.release_run_lock()
                self.assertEqual(set(observed), {"authority", "platform", "worker-a", "worker-b"})
                for name, child in observed.items():
                    self.assertEqual(child["value"], value if name.startswith("worker-") else None)
                    self.assertIsNone(child["unrelated"])


if __name__ == "__main__":
    unittest.main()
