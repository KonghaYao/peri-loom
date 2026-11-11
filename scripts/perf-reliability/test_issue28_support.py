"""Offline tests for the Issue 28 harness.

These tests only exercise wire encoding/decoding, statistics, and the report
contract. They are not performance evidence and never open a socket.
"""
import json
import pathlib
import struct
import sys
import unittest
from types import SimpleNamespace

PERF_ROOT = pathlib.Path(__file__).resolve().parent
# rev12 D1: the campaign kept a snapshot of the keys a real leg record carries.  Resolve it
# from the repository root (not an absolute path) so a checkout in another directory still
# works; the test skips itself when the evidence directory is absent.
REAL_LEG_SCHEMA = (PERF_ROOT.parent.parent / "docs" / "performance-review"
                   / "2026-11-06-r84-local-lease-revocation-decisive" / "rev12" / "legs"
                   / "scripts" / "tests" / "fixtures" / "real-leg-schema.json")
if str(PERF_ROOT) not in sys.path:
    sys.path.insert(0, str(PERF_ROOT))

from issue28 import contract, hrana, report, runner  # noqa: E402
from issue28 import run as issue28_run  # noqa: E402
from issue28.fixture import DatasetCheck, Fixture  # noqa: E402
from issue28.hrana import FatalTransportError, Target  # noqa: E402
from issue28.runner import ConcurrencyMetrics, Measurement, RunResult  # noqa: E402


def pb_bytes(number, value):
    return hrana.field_bytes(number, value)


def pb_varint(number, value):
    return hrana.field_varint(number, value)


def pb_double(number, value):
    return hrana.varint((number << 3) | 1) + struct.pack("<d", value)


def pb_row(text):
    return pb_bytes(1, pb_bytes(4, text.encode()))


def frame(payload):
    return hrana.varint(len(payload)) + payload


class ProtobufEncodingTests(unittest.TestCase):
    def test_integer_arguments_are_zigzag(self):
        encoded = hrana.encode_value(10)
        fields = hrana.read_fields(encoded)
        self.assertEqual([(field.number, field.wire) for field in fields], [(2, 0)])
        self.assertEqual(fields[0].value, 20)

    def test_pipeline_execute_and_close_shape(self):
        body = hrana.encode_pipeline([
            {"type": "execute", "sql": "SELECT ?", "want_rows": True, "args": (10,)},
            {"type": "close"},
        ])
        top = hrana.read_fields(body)
        self.assertEqual([field.number for field in top], [2, 2])

        execute_request = hrana.read_fields(top[0].value)
        self.assertEqual([(field.number, field.wire) for field in execute_request], [(2, 2)])
        execute = hrana.read_fields(execute_request[0].value)
        self.assertEqual([(field.number, field.wire) for field in execute], [(1, 2)])
        statement = hrana.read_fields(execute[0].value)
        self.assertEqual(statement[0].number, 1)
        self.assertEqual(statement[0].value, b"SELECT ?")
        self.assertIn((3, 2), [(field.number, field.wire) for field in statement])
        self.assertIn((5, 0), [(field.number, field.wire) for field in statement])

        close = hrana.read_fields(hrana.read_fields(top[1].value)[0].value)
        self.assertEqual(close, [])

    def test_cursor_request_shape(self):
        body = hrana.encode_cursor("SELECT 1", True, ())
        top = hrana.read_fields(body)
        self.assertEqual([(field.number, field.wire) for field in top], [(2, 2)])
        batch = hrana.read_fields(top[0].value)
        self.assertEqual([field.number for field in batch], [1])
        step = hrana.read_fields(batch[0].value)
        self.assertEqual([field.number for field in step], [2])
        statement = hrana.read_fields(step[0].value)
        self.assertEqual(statement[0].value, b"SELECT 1")


class ProtobufResponseTests(unittest.TestCase):
    def _statement(self, rows=(), affected=0, read=0, written=0, query=1.25):
        payload = pb_bytes(1, b"cols")
        for row in rows:
            payload += pb_bytes(2, row)
        payload += pb_varint(3, affected)
        payload += pb_varint(6, read)
        payload += pb_varint(7, written)
        payload += pb_double(8, query)
        return payload

    def _pipeline(self, *results, baton=b"baton"):
        body = pb_bytes(1, baton) if baton else b""
        for result in results:
            body += pb_bytes(3, result)
        return body

    def test_execute_result(self):
        stmt = self._statement(rows=(pb_row("a"), pb_row("b")), affected=1,
                               read=2, written=0)
        stream = pb_bytes(2, pb_bytes(1, stmt))  # StreamResponse.execute -> StatementResult
        body = self._pipeline(pb_bytes(1, stream))  # StreamResult.ok
        reply = hrana.parse_pipeline_protobuf(body)
        self.assertEqual(reply.baton, "baton")
        result = reply.results[0]
        self.assertTrue(result.ok)
        self.assertEqual(result.response_type, "execute")
        self.assertEqual(result.rows, 2)
        self.assertEqual(result.affected_row_count, 1)
        self.assertEqual(result.rows_read, 2)
        self.assertAlmostEqual(result.query_ms, 1.25)

    def test_error_result(self):
        # Hrana 3 proto: `message = 1`, `code = 2` (HRANA_3_SPEC.md appendix).
        error = pb_bytes(1, b"statement result exceeded budget") + pb_bytes(2, b"result_limit")
        body = self._pipeline(pb_bytes(2, error))  # StreamResult.error
        result = hrana.parse_pipeline_protobuf(body).results[0]
        self.assertFalse(result.ok)
        self.assertEqual(result.error_code, "result_limit")
        self.assertEqual(result.error_message, "statement result exceeded budget")

    def test_close_result(self):
        body = self._pipeline(pb_bytes(1, pb_bytes(1, b"")))
        result = hrana.parse_pipeline_protobuf(body).results[0]
        self.assertTrue(result.ok)
        self.assertEqual(result.response_type, "close")

    def test_cursor_frames(self):
        header = frame(pb_bytes(1, b"cursor-baton"))
        rows = frame(pb_bytes(4, pb_row("a"))) + frame(pb_bytes(4, pb_row("b")))
        end = frame(pb_bytes(2, b""))
        reply = hrana.parse_cursor_protobuf(header + rows + end)
        self.assertEqual(reply.baton, "cursor-baton")
        self.assertEqual(reply.rows, 2)
        self.assertEqual(reply.frames, 4)  # header + two rows + step_end
        self.assertEqual(reply.errors, [])


class JsonParsingTests(unittest.TestCase):
    def test_pipeline_reply(self):
        body = json.dumps({
            "baton": "b",
            "results": [
                {"type": "ok", "response": {"type": "execute", "result": {
                    "cols": [], "rows": [[{"type": "integer", "value": "1"}]],
                    "affected_row_count": 0, "rows_read": 0,
                    "rows_written": 0, "query_duration_ms": 0.5,
                }}},
                {"type": "ok", "response": {"type": "close"}},
            ],
        }).encode()
        reply = hrana.parse_pipeline_json(body)
        self.assertEqual(reply.baton, "b")
        self.assertEqual(reply.results[0].rows, 1)
        self.assertEqual(reply.results[0].query_ms, 0.5)
        self.assertEqual(reply.results[1].response_type, "close")

    def test_cursor_reply(self):
        body = b"\n".join([
            b'{"baton":"b"}',
            b'{"type":"step_begin","step":0,"cols":[]}',
            b'{"type":"row","row":[]}',
            b'{"type":"row","row":[]}',
            b'{"type":"step_end","affected_row_count":0,"last_insert_rowid":null}',
        ])
        reply = hrana.parse_cursor_json(body)
        self.assertEqual(reply.baton, "b")
        self.assertEqual(reply.rows, 2)
        self.assertEqual(reply.frames, 5)  # baton header + four entry lines
        self.assertEqual(reply.errors, [])


class RunnerRequestShapeTests(unittest.TestCase):
    def _spec(self, kind, **kwargs):
        return contract.ScenarioSpec(
            key=kind, title=kind, kind=kind,
            protocols=(contract.JSON_PIPELINE,), **kwargs)

    def test_single_execute_closes_by_default(self):
        requests = runner._pipeline_requests(
            self._spec("read"), "SELECT 1", (), True, True)
        self.assertEqual([item["type"] for item in requests], ["execute", "close"])

    def test_baton_execute_keeps_the_stream_open(self):
        spec = self._spec("baton", sql="SELECT 1", want_rows=True, baton_executes=10)
        requests = runner._pipeline_requests(spec, "SELECT 1", (), True, False)
        self.assertEqual([item["type"] for item in requests], ["execute"])
        self.assertEqual(requests[0]["args"], ())

    def test_batch_executes_then_closes(self):
        spec = self._spec("batch", sql="SELECT 1", want_rows=True, batch_size=20)
        requests = runner._pipeline_requests(spec, "SELECT 1", (), True, True)
        self.assertEqual([item["type"] for item in requests], ["execute"] * 20 + ["close"])


class ReportTests(unittest.TestCase):
    def _fixture(self, complete=True, projection=0):
        checks = [DatasetCheck("threads", 201, 201, complete)]
        return Fixture(
            threads=201, messages=8625, content_chars=20177069,
            content_bytes=23505319, focus_thread="thread", focus_messages=8625,
            focus_content_bytes=23505319, list_cwd="/tmp", list_threads=20,
            empty_cwd="/tmp/missing", projection_non_null=1,
            projection_bytes=projection, quotas={"max_concurrent": 16},
            checks=checks,
        )

    def _measurement(self, scenario, protocol, duration, index=1, **overrides):
        values = dict(
            scenario=scenario, protocol=protocol, kind="read", phase="timed",
            round_index=1, sample_index=index, status=200,
            duration_ms=duration, ttfb_ms=duration / 2, request_bytes=1,
            response_bytes=10, rows=1, rows_read=0, rows_written=0,
            affected_row_count=0, query_ms=0.2, outcome="ok",
        )
        values.update(overrides)
        return Measurement(**values)

    def _scenario(self, key, protocols, target_ms=None, kind="read", **kwargs):
        return contract.ScenarioSpec(
            key=key, title=key, kind=kind, protocols=protocols,
            target_ms=target_ms, expected_rows=1, **kwargs)

    def test_median_and_percentile(self):
        self.assertEqual(report._median([3.0, 1.0, 2.0]), 2.0)
        self.assertEqual(report._median([4.0, 1.0, 2.0, 3.0]), 2.5)
        self.assertEqual(report._percentile([1.0, 2.0, 3.0], 95), 3.0)

    def test_verdict_uses_median_and_target(self):
        scenario = self._scenario(
            "F1", (contract.JSON_PIPELINE,), target_ms=10.0)
        result = RunResult()
        for index in range(1, 16):
            result.measurements.append(self._measurement(
                "F1", "json-pipeline", 5.0, index))
        rows = report.summarize(result, [scenario], self._fixture())
        self.assertEqual(rows[0].verdict, "PASS")

        for index in range(1, 9):
            result.measurements[index - 1] = self._measurement(
                "F1", "json-pipeline", 20.0, index)
        rows = report.summarize(result, [scenario], self._fixture())
        self.assertEqual(rows[0].verdict, "FAIL")

    def test_expected_result_limit_is_a_pass_for_r1(self):
        scenario = contract.ScenarioSpec(
            key="R1", title="R1", kind="limit", protocols=(contract.JSON_PIPELINE,),
            target_ms=120.0, expect_result_limit=True)
        result = RunResult()
        for index in range(1, 16):
            result.measurements.append(self._measurement(
                "R1", "json-pipeline", 100.0, index, outcome="expected_limit",
                error_code="result_limit", status=200, rows=0))
        rows = report.summarize(result, [scenario], self._fixture())
        self.assertEqual(rows[0].verdict, "PASS")

    def test_projection_note_and_quota_note(self):
        fixture = self._fixture(projection=0)
        rows = report.summarize(RunResult(), [], fixture)
        markdown = report.render_markdown(
            rows, [], fixture, {"platform_label": "HEAD abc / rust test",
                                "rounds": 3, "warmup": 1, "samples": 5},
            [], "")
        self.assertIn("HEAD abc / rust test", markdown)
        self.assertIn("projection", markdown)
        self.assertIn("max_concurrent=16", markdown)


class ConcurrencyVerdictTests(unittest.TestCase):
    def _measurement(self, index, status=200, outcome="ok", concurrency=16):
        return Measurement(
            scenario="X1.concurrency", protocol="json-pipeline", kind="concurrency",
            phase="timed", round_index=1, sample_index=index, status=status,
            duration_ms=1.0, ttfb_ms=0.5, request_bytes=1, response_bytes=1,
            rows=1, rows_read=0, rows_written=0, affected_row_count=0,
            query_ms=0.1, outcome=outcome, concurrency=concurrency)

    def _items(self, count=100):
        return [self._measurement(index) for index in range(1, count + 1)]

    def _metrics(self, planned=100, **drained):
        values = {"active_permits": 0, "unknown_held_permits": 0, "session_seats": 0}
        values.update(drained)
        return ConcurrencyMetrics(
            level=16, before={}, after={}, drained=values, drain_ms=1.0,
            requests=planned, status_counts={}, error_codes={}, planned=planned)

    def test_complete_success_passes(self):
        self.assertEqual(report._concurrency_verdict(self._items(), self._metrics()), "PASS")

    def test_http_500_fails(self):
        items = self._items()
        items[42] = self._measurement(43, status=500, outcome="http_error")
        self.assertEqual(report._concurrency_verdict(items, self._metrics()), "FAIL")

    def test_driver_error_outcome_fails(self):
        items = self._items()
        items[7] = self._measurement(8, outcome="driver_error")
        self.assertEqual(report._concurrency_verdict(items, self._metrics()), "FAIL")

    def test_missing_ledger_entry_fails(self):
        items = self._items(99)
        self.assertEqual(report._concurrency_verdict(items, self._metrics()), "FAIL")

    def test_429_fails(self):
        items = self._items()
        items[0] = self._measurement(1, status=429, outcome="http_error")
        self.assertEqual(report._concurrency_verdict(items, self._metrics()), "FAIL")

    def test_undrained_resources_fail(self):
        for drained in ({"active_permits": 1},
                        {"unknown_held_permits": 1},
                        {"session_seats": 1}):
            with self.subTest(drained=drained):
                self.assertEqual(
                    report._concurrency_verdict(self._items(), self._metrics(**drained)),
                    "FAIL")

    def test_rejected_requests_fail(self):
        metrics = self._metrics()
        metrics.before = {"rejected_requests_total": 3}
        metrics.after = {"rejected_requests_total": 4}
        self.assertEqual(report._concurrency_verdict(self._items(), metrics), "FAIL")

    def test_expected_limit_needs_explicit_permission(self):
        items = self._items()
        items[0] = self._measurement(1, outcome="expected_limit")
        metrics = self._metrics()
        self.assertEqual(report._concurrency_verdict(items, metrics), "FAIL")
        metrics.allow_expected_limit = True
        self.assertEqual(report._concurrency_verdict(items, metrics), "PASS")


class _FakeMetrics:
    def snapshot(self):
        return {
            "active_permits": 0,
            "unknown_held_permits": 0,
            "session_seats": 0,
            "rejected_requests_total": 0,
        }


class _FakeClient:
    def close(self):
        pass


class _FakeTarget:
    @staticmethod
    def build():
        return Target(
            endpoint="https://example.invalid", project_api_key="p",
            global_api_key="g",
            database={"branch": "main",
                      "namespace": {"tenant": "t", "database": "d"}})


class _LedgerRunner(runner.Runner):
    def __init__(self, spec, failure_index=0, error_factory=None):
        super().__init__(
            target=_FakeTarget.build(), fixture=None, scenarios=[spec],
            metrics=_FakeMetrics(), concurrency_requests=4)
        self.failure_index = failure_index
        self.error_factory = error_factory or (
            lambda: RuntimeError("simulated driver failure"))

    def _client(self, name):
        return _FakeClient()

    def _request_once(self, *, spec, protocol, client, sql, args, want_rows,
                      phase, round_index, sample_index, operation="",
                      concurrency=0, baton=None, baton_reused=False,
                      close_stream=True):
        return Measurement(
            scenario=spec.key, protocol=protocol.name, kind=spec.kind,
            phase=phase, round_index=round_index, sample_index=sample_index,
            status=200, duration_ms=1.0, ttfb_ms=0.5, request_bytes=1,
            response_bytes=1, rows=1, rows_read=0, rows_written=0,
            affected_row_count=0, query_ms=0.1, outcome="ok",
            concurrency=concurrency)

    def _concurrent_one(self, spec, protocol, local, level, index):
        if index == self.failure_index:
            raise self.error_factory()
        return self._request_once(
            spec=spec, protocol=protocol, client=None, sql=spec.sql,
            args=spec.args, want_rows=spec.want_rows, phase="timed",
            round_index=1, sample_index=index + 1, concurrency=level)


class ConcurrencyLedgerTests(unittest.TestCase):
    def _spec(self):
        return contract.ScenarioSpec(
            key="X1.concurrency", title="X1", kind="concurrency",
            protocols=(contract.JSON_PIPELINE,), sql="SELECT 1",
            expected_rows=1, concurrency_levels=(4,))

    def test_exception_still_becomes_a_measurement(self):
        result = _LedgerRunner(self._spec()).run()
        self.assertEqual(len(result.measurements), 4)
        self.assertEqual(result.concurrency[0].requests, 4)
        self.assertEqual(result.concurrency[0].planned, 4)
        failed = [item for item in result.measurements if item.outcome != "ok"]
        self.assertEqual(len(failed), 1)
        self.assertEqual(failed[0].outcome, "driver_error")
        self.assertEqual(failed[0].error_code, "RuntimeError")
        self.assertEqual(failed[0].status, 0)
        summary = report.concurrency_summary(result)
        self.assertEqual(summary[0]["requests"], 4)
        self.assertEqual(summary[0]["planned"], 4)
        self.assertEqual(summary[0]["verdict"], "FAIL")

    def test_fatal_transport_is_recorded_before_abort(self):
        result = _LedgerRunner(
            self._spec(), error_factory=lambda: FatalTransportError("authentication rejected"),
        ).run()
        self.assertTrue(result.fatal)
        self.assertEqual(len(result.measurements), 4)
        self.assertEqual(
            [item.outcome for item in result.measurements].count("transport_error"), 1)


class ExitCodeTests(unittest.TestCase):
    def test_concurrency_failure_is_not_waived_by_allow_misses(self):
        concurrency = [{"level": 16, "requests": 99, "planned": 100, "verdict": "FAIL"}]
        self.assertEqual(issue28_run.resolve_exit_code([], concurrency, "", True, True), 1)

    def test_clean_run_exits_zero(self):
        concurrency = [{"level": 16, "requests": 100, "planned": 100, "verdict": "PASS"}]
        self.assertEqual(issue28_run.resolve_exit_code([], concurrency, "", True, False), 0)

    def test_fatal_or_incomplete_fixture_exits_two(self):
        self.assertEqual(issue28_run.resolve_exit_code([], [], "fatal", True, True), 2)
        self.assertEqual(issue28_run.resolve_exit_code([], [], "", False, True), 2)

    def test_regular_failure_honors_allow_misses(self):
        rows = [SimpleNamespace(verdict="FAIL")]
        self.assertEqual(issue28_run.resolve_exit_code(rows, [], "", True, False), 1)
        self.assertEqual(issue28_run.resolve_exit_code(rows, [], "", True, True), 0)


class ConcurrencyArgumentTests(unittest.TestCase):
    def test_requests_default_and_override(self):
        default = issue28_run._parse_args(["--connection-file", "private.json"])
        self.assertEqual(default.concurrency_requests, 100)
        override = issue28_run._parse_args([
            "--connection-file", "private.json", "--concurrency-requests", "7"])
        self.assertEqual(override.concurrency_requests, 7)

    def test_zero_requests_is_rejected(self):
        with self.assertRaises(SystemExit):
            issue28_run._parse_args([
                "--connection-file", "private.json", "--concurrency-requests", "0"])

# ---------------------------------------------------------------------------------------
# r84 revision 10 -- real-body wire contract (issue #30 instrumentation)
#
# Both vectors below are *real platform replies*, not fixtures: they were captured from a
# live peri-loom stack and archived read-only in
# docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev9-run/
# instrument-defect/probe.json (F1.select-1, 312 B JSON / 40 B protobuf).  The JSON body is
# byte-identical to the frozen ``body_masked`` field of that probe; the protobuf body is the
# ``first_bytes_hex`` field (its trailer 8 bytes are the reference query_duration_ms).
# ---------------------------------------------------------------------------------------
REAL_JSON_F1 = (
    b'{"baton":null,"results":[{"response":{"result":{"affected_row_count":0,"cols":[{"decltyp'
    b'e":null,"name":"1"}],"last_insert_rowid":null,"query_duration_ms":0.194542,"rows":[[{"ty'
    b'pe":"integer","value":"1"}]],"rows_read":0,"rows_written":0},"type":"execute"},"type":"o'
    b'k"},{"response":{"type":"close"},"type":"ok"}]}\n'
)
REAL_PROTO_F1 = bytes.fromhex(
    "1a200a1e121c0a1a0a030a013112040a02100218003000380041"
    "93a7aca6eb89b63f1a040a020a00"
)


class Revision10WireContractTests(unittest.TestCase):
    def test_real_json_body_is_312_bytes_and_accounts_exactly(self):
        self.assertEqual(len(REAL_JSON_F1), 312)
        counts = hrana.count_pipeline_entries(REAL_JSON_F1, "json")
        self.assertEqual((counts["execute"], counts["close"], counts["error"], counts["total"]),
                         (1, 1, 0, 2))
        self.assertFalse(counts["baton"])

    def test_real_protobuf_body_is_40_bytes_and_accounts_exactly(self):
        self.assertEqual(len(REAL_PROTO_F1), 40)
        counts = hrana.count_pipeline_entries(REAL_PROTO_F1, "protobuf")
        self.assertEqual((counts["execute"], counts["close"], counts["error"], counts["total"]),
                         (1, 1, 0, 2))
        self.assertFalse(counts["baton"])
        top = [number for number, _wire, _start, _end in hrana.iter_proto_fields(REAL_PROTO_F1)]
        self.assertEqual(top, [3, 3])

    def test_real_json_mask_touches_only_the_duration(self):
        masked, spans, keys = hrana.mask_response(REAL_JSON_F1, "json")
        self.assertEqual(keys, ["query_duration_ms"])
        self.assertEqual(spans[0][0], "query_duration_ms")
        self.assertEqual(len(masked), len(REAL_JSON_F1) - len(b"0.194542") + 1)
        self.assertEqual(masked.count(b'"baton":null'), 1)      # null baton is never masked

    def test_real_protobuf_mask_touches_only_the_fixed64_value(self):
        masked, spans, keys = hrana.mask_response(REAL_PROTO_F1, "protobuf")
        self.assertEqual(keys, ["field-8-fixed64"])
        self.assertEqual(len(masked), len(REAL_PROTO_F1))
        differing = [i for i, (a, b) in enumerate(zip(REAL_PROTO_F1, masked)) if a != b]
        start, length = spans[0][1], spans[0][2]
        self.assertEqual(differing, list(range(start, start + length)))

    def test_json_shape_errors_are_named(self):
        cases = [
            b'{"baton":null,"pipeline":{"entries":[]}}',
            b'{"results":null}',
            b'{"results":[{"type":"ok"}]}',
            b'{"results":[{"type":"nope","response":{}}]}',
            b'{"results":[{"type":"ok","response":{"type":"nope"}}]}',
            b'{"results":[{"type":"error","error":"flat"}]}',
            b'[]',
            b'not json',
            b'\xff\xfe',
        ]
        for body in cases:
            with self.assertRaises(hrana.PipelineShapeError):
                hrana.count_pipeline_entries(body, "json")

    def test_protobuf_shape_errors_are_named(self):
        cases = [
            REAL_PROTO_F1[:-1],
            REAL_PROTO_F1[:2],
            bytes.fromhex("1a040a020801"),                       # StreamResponse.1 not length-delimited
            bytes.fromhex("1a040a021a00"),                       # StreamResponse.3 outside the scope
            bytes.fromhex("1a040a020d00"),                       # field 13 inside StreamResponse
            bytes.fromhex("1a060a040a000a00"),                   # two ok responses
            bytes.fromhex("1a00"),                               # neither ok nor error
        ]
        for body in cases:
            with self.assertRaises(hrana.ProtoShapeError):
                hrana.count_pipeline_entries(body, "protobuf")

    def test_batch_shape_counts_twenty_plus_close(self):
        entries = []
        for index in range(20):
            entries.append({"type": "ok", "response": {"type": "execute", "result": {
                "cols": [], "rows": [], "affected_row_count": 0, "query_duration_ms": 0.1}}})
        entries.append({"type": "ok", "response": {"type": "close"}})
        body = json.dumps({"baton": None, "results": entries}, separators=(",", ":")).encode()
        counts = hrana.count_pipeline_entries(body, "json")
        self.assertEqual((counts["execute"], counts["close"], counts["total"]), (20, 1, 21))

    def test_cursor_steps_are_structural_not_mask_derived(self):
        lines = [b'{"baton":"b-1"}',
                 b'{"type":"step_begin","step":0,"cols":[{"name":"content"}]}',
                 b'{"type":"row","row":["a"]}',
                 b'{"type":"step_end","affected_row_count":0,"last_insert_rowid":null}']
        body = b"\n".join(lines) + b"\n"
        self.assertEqual(hrana.count_cursor_steps(body, "json"),
                         {"steps": 1, "rows": 1, "errors": 0, "frames": 4})
        dropped = b"\n".join(lines[:1] + lines[2:]) + b"\n"
        self.assertEqual(hrana.count_cursor_steps(dropped, "json")["steps"], 0)
        frames = (b"\x02\x0a\x00" + b"\x02\x0a\x00" + b"\x03\x22\x01a" + b"\x02\x12\x00")
        self.assertEqual(hrana.count_cursor_steps(frames, "protobuf"),
                         {"steps": 1, "rows": 1, "errors": 0, "frames": 4})

    def test_prior_masked_sha_predicate_is_value_identical_to_the_dict_form(self):
        import random
        rnd = random.Random(20261110)
        owner = runner.Runner.__new__(runner.Runner)
        scenarios = ["F1.select-1", "L1.list-20", "B1.batch-20"]
        protocols = ["json-pipeline", "protobuf-pipeline", "json-cursor"]
        for _ in range(2000):
            spec = SimpleNamespace(key=rnd.choice(scenarios))
            protocol = SimpleNamespace(name=rnd.choice(protocols))
            owner.result = RunResult()
            for _sample in range(rnd.randrange(0, 4)):
                owner.result.measurements.append(Measurement(
                    scenario=rnd.choice(scenarios), protocol=rnd.choice(protocols),
                    kind="read", phase="timed", round_index=1, sample_index=1,
                    status=200, duration_ms=1.0, ttfb_ms=0.5, request_bytes=1,
                    response_bytes=1, rows=1, rows_read=0, rows_written=0,
                    affected_row_count=0, query_ms=0.1, outcome="ok",
                    response_masked_sha256=rnd.choice([None, "a", "b"])))
            masked_sha = rnd.choice(["a", "b"])
            records = [record.as_record() for record in owner.result.measurements]
            legacy = any(record.get("response_masked_sha256") not in (None, masked_sha)
                         for record in records
                         if record.get("scenario") == spec.key
                         and record.get("protocol") == protocol.name)
            current = owner._prior_masked_sha_differs(spec, protocol, masked_sha)
            self.assertEqual(legacy, current)


class Revision10RequestEntryTests(unittest.TestCase):
    """A/B regression guards: request_entries comes from the request, shape errors are fatal."""

    def _runner(self, body, codec="json"):
        spec = contract.ScenarioSpec(
            key="F1.select-1", title="F1", kind="read",
            protocols=(contract.JSON_PIPELINE,), sql="SELECT 1", expected_rows=None)
        run = runner.Runner(target=_FakeTarget.build(), fixture=None, scenarios=[spec],
                            metrics=_FakeMetrics(), concurrency_requests=1)
        raw = hrana.RawResponse(
            status=200, headers={}, body=body, started_ns=0, headers_ns=1,
            completed_ns=2, request_bytes=10, connection_id=1, connection_reused=True)
        reply = hrana.parse_pipeline_json(body) if codec == "json" else None
        protocol = contract.JSON_PIPELINE
        measurement = run._pipeline_measurement(
            spec, protocol, raw, reply, "timed", 1, 1, "", 0, False, 2)
        return run, measurement

    def test_request_entries_is_the_request_length(self):
        one_execute = json.dumps({"baton": None, "results": [
            {"type": "ok", "response": {"type": "execute", "result": {
                "cols": [], "rows": [], "affected_row_count": 0, "query_duration_ms": 1.0}}},
            {"type": "ok", "response": {"type": "close"}}]},
            separators=(",", ":")).encode()
        _run, measurement = self._runner(one_execute)
        self.assertEqual(measurement.request_entries, 2)
        self.assertEqual(measurement.response_total_entries, 2)
        self.assertEqual(measurement.outcome, "ok")

    def test_dropped_execute_is_detected(self):
        close_only = b'{"baton":null,"results":[{"type":"ok","response":{"type":"close"}}]}'
        _run, measurement = self._runner(close_only)
        self.assertEqual(measurement.request_entries, 2)
        self.assertEqual(measurement.response_execute_entries, 0)
        self.assertEqual(measurement.outcome, "entry_mismatch")
        self.assertEqual(measurement.error_code, "execute_entry_count_mismatch")

    def test_old_pipeline_shape_is_an_instrument_failure_not_a_zero(self):
        legacy = b'{"baton":null,"pipeline":{"entries":[{"type":"ok","response":{"type":"close"}}]}}'
        run, measurement = self._runner(legacy)
        self.assertTrue(run.result.instrument_fatal)
        self.assertIn("PipelineShapeError", run.result.instrument_error)
        self.assertIn("PipelineShapeError", measurement.entry_count_error)
        self.assertIsNone(measurement.response_execute_entries)
        self.assertIsNone(measurement.response_total_entries)

class Revision10ScalarEncodingTests(unittest.TestCase):
    """The platform emits ``last_insert_rowid`` as a JSON string; the mask must accept it."""

    def test_quoted_rowid_is_masked_like_a_bare_integer(self):
        quoted = b'{"baton":null,"results":[{"response":{"result":{"cols":[],"rows":[],' \
                 b'"affected_row_count":1,"last_insert_rowid":"6","query_duration_ms":1.0},' \
                 b'"type":"execute"},"type":"ok"}]}'
        bare = quoted.replace(b'"last_insert_rowid":"6"', b'"last_insert_rowid":6')
        masked_quoted, spans_quoted, _keys = hrana.mask_response(quoted, "json")
        masked_bare, spans_bare, _keys2 = hrana.mask_response(bare, "json")
        self.assertEqual([span[0] for span in spans_quoted],
                         ["last_insert_rowid", "query_duration_ms"])
        self.assertEqual([span[0] for span in spans_bare],
                         ["last_insert_rowid", "query_duration_ms"])
        self.assertIn(b'"last_insert_rowid":0', masked_quoted)
        self.assertIn(b'"last_insert_rowid":0', masked_bare)

    def test_null_and_object_tokens_are_not_masked(self):
        for token in (b"null", b"{}", b'[]', b'"abc"'):
            body = (b'{"baton":null,"results":[{"response":{"result":{"cols":[],"rows":[],'
                    b'"affected_row_count":0,"last_insert_rowid":' + token +
                    b',"query_duration_ms":1.0},"type":"execute"},"type":"ok"}]}')
            masked, spans, _keys = hrana.mask_response(body, "json")
            self.assertEqual([span[0] for span in spans], ["query_duration_ms"], token)


class Revision12MeasurementSchemaTests(unittest.TestCase):
    """rev12 D1: the cursor collector passed ``response_cursor_rows`` into a ``Measurement``
    that did not declare it, so every cursor record raised ``TypeError``; the sample pool
    stayed empty and the frozen checker crashed after 84/84 legs produced no verdict.  The
    dataclass must cover the keys the real producer writes, and a cursor record carrying the
    row count must stay constructible.
    """

    def setUp(self):
        if not REAL_LEG_SCHEMA.is_file():
            self.skipTest("real leg schema fixture is outside this checkout: %s"
                          % REAL_LEG_SCHEMA)
        self.schema = json.loads(REAL_LEG_SCHEMA.read_text())

    def test_measurement_covers_the_real_record_keys(self):
        keys = self.schema.get("measurement_keys")
        self.assertTrue(keys, "real-leg-schema.json carries no measurement_keys")
        # Subset, not equality: optional fields are allowed.  The rev11 crash was a *missing*
        # field, which ``Measurement(..., **cextra)`` turns into a TypeError at construction.
        missing = sorted(set(keys) - set(Measurement.__dataclass_fields__))
        self.assertEqual(missing, [],
                         "Measurement misses real record keys: %s" % ", ".join(missing))

    def test_a_cursor_record_keeps_its_row_count(self):
        record = Measurement(
            scenario="H1.content-20mb", protocol="json-cursor", kind="cursor",
            phase="timed", round_index=1, sample_index=1, status=200,
            duration_ms=1.0, ttfb_ms=1.0, request_bytes=1, response_bytes=1,
            rows=8625, rows_read=0, rows_written=0, affected_row_count=0,
            query_ms=None, outcome="ok", response_cursor_rows=8625)
        self.assertEqual(record.response_cursor_rows, 8625)
        self.assertEqual(record.as_record()["response_cursor_rows"], 8625)

    def test_the_cursor_collector_writes_the_row_count_into_the_record(self):
        # A null baton keeps the collector offline: no cursor close is attempted.  This is
        # the exact path that raised TypeError in rev11 (``cextra`` expanded into the
        # dataclass constructor), so it also fails if the assignment is dropped.
        body = b"\n".join([
            b'{"baton":null}',
            b'{"type":"step_begin","step":0,"cols":[{"name":"content"}]}',
            b'{"type":"row","row":["a"]}',
            b'{"type":"row","row":["b"]}',
            b'{"type":"step_end","affected_row_count":0,"last_insert_rowid":null}',
        ]) + b"\n"
        spec = contract.ScenarioSpec(
            key="H1.content-20mb", title="H1", kind="cursor",
            protocols=(contract.JSON_CURSOR,), expected_rows=2)
        run = runner.Runner(target=_FakeTarget.build(), fixture=None, scenarios=[spec],
                            metrics=_FakeMetrics(), concurrency_requests=1)
        raw = hrana.RawResponse(
            status=200, headers={}, body=body, started_ns=0, headers_ns=1,
            completed_ns=2, request_bytes=10, connection_id=1, connection_reused=True)
        measurement = run._cursor_measurement(
            spec, contract.JSON_CURSOR, None, raw, hrana.parse_cursor_json(body),
            "timed", 1, 1, "", 0)
        self.assertEqual(measurement.outcome, "ok")
        self.assertEqual(measurement.response_cursor_rows, 2)
        self.assertEqual(measurement.as_record()["response_cursor_rows"], 2)


if __name__ == "__main__":
    unittest.main()
