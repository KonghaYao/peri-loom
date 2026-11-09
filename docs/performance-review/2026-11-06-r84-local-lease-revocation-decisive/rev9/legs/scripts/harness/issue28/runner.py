"""Execution engine for the Issue 28 performance plan."""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import sys
import threading
import time
import uuid
from dataclasses import dataclass, field

from .contract import ScenarioSpec
from .fixture import Fixture, MetricsApi, SqlApi
from .hrana import (
    FatalTransportError,
    HranaClient,
    HranaError,
    Target,
    parse_cursor_json,
    parse_cursor_protobuf,
    parse_pipeline_json,
    parse_pipeline_protobuf,
    redact_error,
)


@dataclass
class Measurement:
    scenario: str
    protocol: str
    kind: str
    phase: str
    round_index: int
    sample_index: int
    status: int
    duration_ms: float
    ttfb_ms: float
    request_bytes: int
    response_bytes: int
    rows: int
    rows_read: int
    rows_written: int
    affected_row_count: int
    query_ms: float | None
    outcome: str
    error_code: str = ""
    detail: str = ""
    operation: str = ""
    concurrency: int = 0
    baton_reused: bool = False
    connection_reused: bool = False
    request_id: str = ""
    baton_out: str = ""
    cleanup_ms: float = 0.0
    cleanup_error: str = ""
    # ---- revision 9 evidence fields (performance.byte_invariant / response_entry_invariant)
    request_entries: int | None = None
    response_execute_entries: int | None = None
    response_close_entries: int | None = None
    response_error_entries: int | None = None
    mask_spec_id: str = ""
    response_masked_sha256: str = ""
    response_masked_bytes: int | None = None
    response_mask_span_count: int | None = None
    response_mask_span_keys: list | None = None
    response_step_count: int | None = None
    entry_count_error: str = ""
    mask_error: str = ""

    def as_record(self) -> dict:
        record = self.__dict__.copy()
        return record


@dataclass
class ConcurrencyMetrics:
    level: int
    before: dict
    after: dict
    drained: dict
    drain_ms: float
    requests: int
    status_counts: dict
    error_codes: dict
    planned: int = 0
    allow_expected_limit: bool = False


@dataclass
class RunResult:
    measurements: list[Measurement] = field(default_factory=list)
    concurrency: list[ConcurrencyMetrics] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    fatal: str = ""

    @property
    def timed(self) -> list[Measurement]:
        return [item for item in self.measurements if item.phase == "timed"]


class Runner:
    def __init__(
            self,
            target: Target,
            fixture: Fixture,
            scenarios: list[ScenarioSpec],
            rounds: int = 3,
            warmup: int = 1,
            samples: int = 5,
            metrics: MetricsApi | None = None,
            concurrency_requests: int = 100,
            sample_pause_every: int = 0,
            sample_pause_seconds: float = 0.0):
        if concurrency_requests < 1:
            raise ValueError("concurrency_requests must be at least 1")
        self.target = target
        self.fixture = fixture
        self.scenarios = scenarios
        self.rounds = rounds
        self.warmup = warmup
        self.samples = samples
        self.metrics = metrics
        self.concurrency_requests = concurrency_requests
        # revision 9, performance.b1_pacing: pause between blocks of *timed* samples.  The
        # default (0) reproduces the revision-8 behaviour exactly; the campaign passes
        # 20 / 2.0 for B1 only.  The pause never lands inside a block, so a block is still
        # 20 back-to-back requests.
        self.sample_pause_every = int(sample_pause_every)
        self.sample_pause_seconds = float(sample_pause_seconds)
        self.result = RunResult()
        self._clients: dict[str, HranaClient] = {}
        self._concurrency_clients: list[HranaClient] = []
        self._concurrency_lock = threading.Lock()

    def run(self) -> RunResult:
        try:
            for spec in self.scenarios:
                if spec.kind == "concurrency":
                    self._run_concurrency(spec)
                    continue
                for protocol in spec.protocols:
                    if spec.kind == "baton":
                        self._run_baton(spec, protocol)
                    elif spec.kind == "write":
                        self._run_write(spec, protocol)
                    else:
                        self._run_standard(spec, protocol)
        except FatalTransportError as error:
            self.result.fatal = self._redact(str(error))
            self.result.warnings.append("fatal transport error: " + self.result.fatal)
        finally:
            for client in self._clients.values():
                client.close()
            with self._concurrency_lock:
                for client in self._concurrency_clients:
                    client.close()
            self._clients.clear()
        return self.result

    # -- standard reads ----------------------------------------------------

    def _run_standard(self, spec: ScenarioSpec, protocol) -> None:
        client = self._client(protocol.name)
        for round_index in range(1, self.rounds + 1):
            for phase, count in (("warmup", self.warmup), ("timed", self.samples)):
                for sample_index in range(1, count + 1):
                    self._pause_between_blocks(phase, sample_index)
                    measurement = self._request_once(
                        spec=spec,
                        protocol=protocol,
                        client=client,
                        sql=spec.sql,
                        args=spec.args,
                        want_rows=spec.want_rows,
                        phase=phase,
                        round_index=round_index,
                        sample_index=sample_index,
                    )
                    if measurement is None:
                        return
                    if measurement.cleanup_error:
                        self.result.warnings.append(
                            "%s/%s cursor close failed: %s" % (
                                spec.key, protocol.name, measurement.cleanup_error))
                    self.result.measurements.append(measurement)
        self._progress(spec, protocol)

    def _run_write(self, spec: ScenarioSpec, protocol) -> None:
        client = self._client(protocol.name)
        for round_index in range(1, self.rounds + 1):
            for phase, count in (("warmup", self.warmup), ("timed", self.samples)):
                for sample_index in range(1, count + 1):
                    self._pause_between_blocks(phase, sample_index)
                    table = "issue28_w_%s" % uuid.uuid4().hex[:12]
                    sql = _write_sql(spec.write_operation, table)
                    try:
                        self._setup_write(client, spec.write_operation, table)
                        measurement = self._request_once(
                            spec=spec,
                            protocol=protocol,
                            client=client,
                            sql=sql,
                            args=(),
                            want_rows=False,
                            phase=phase,
                            round_index=round_index,
                            sample_index=sample_index,
                            operation=spec.write_operation,
                        )
                        if measurement is None:
                            return
                        self.result.measurements.append(measurement)
                        if not measurement.outcome.startswith("ok"):
                            # A write with a lost reply may have committed. Stop
                            # the scenario instead of issuing another write.
                            self.result.warnings.append(
                                "%s/%s write stopped after %s" % (
                                    spec.key, protocol.name, measurement.outcome))
                            self._progress(spec, protocol)
                            return
                    finally:
                        self._cleanup_write(client, table)
        self._progress(spec, protocol)

    def _run_baton(self, spec: ScenarioSpec, protocol) -> None:
        client = self._client(protocol.name)
        first_error = ""
        for round_index in range(1, self.rounds + 1):
            for phase, count in (("warmup", self.warmup), ("timed", self.samples)):
                for cycle in range(1, count + 1):
                    baton = ""
                    try:
                        for index in range(spec.baton_executes):
                            measurement = self._request_once(
                                spec=spec,
                                protocol=protocol,
                                client=client,
                                sql=spec.sql,
                                args=spec.args,
                                want_rows=spec.want_rows,
                                phase=phase,
                                round_index=round_index,
                                sample_index=(cycle - 1) * spec.baton_executes + index + 1,
                                baton=baton,
                                close_stream=False,
                                baton_reused=bool(baton),
                            )
                            if measurement is None:
                                return
                            self.result.measurements.append(measurement)
                            if measurement.baton_out:
                                baton = measurement.baton_out
                            if not measurement.outcome.startswith("ok") and not first_error:
                                first_error = measurement.error_code or measurement.outcome
                            if not baton:
                                break
                    finally:
                        if baton:
                            try:
                                closed = client.pipeline_json(
                                    [{"type": "close"}], baton=baton)
                                closed_reply = parse_pipeline_json(closed.body)
                                if any(not item.ok for item in closed_reply.results):
                                    self.result.warnings.append(
                                        "baton close rejected for %s" % spec.key)
                            except FatalTransportError as error:
                                self.result.warnings.append(
                                    "baton close transport failure for %s: %s" % (
                                        spec.key, type(error).__name__))
                            except HranaError:
                                self.result.warnings.append(
                                    "baton close decode failure for %s" % spec.key)
                            except Exception as error:  # noqa: BLE001 - evidence must survive
                                self.result.warnings.append(
                                    "baton close failed for %s: %s" % (
                                        spec.key, type(error).__name__))
                    if first_error:
                        break
                if first_error:
                    break
            if first_error:
                break
        self._progress(spec, protocol)

    def _pause_between_blocks(self, phase, sample_index):
        if phase != "timed" or self.sample_pause_every <= 0:
            return
        if sample_index > 1 and (sample_index - 1) % self.sample_pause_every == 0:
            time.sleep(self.sample_pause_seconds)

    def _progress(self, spec: ScenarioSpec, protocol) -> None:
        timed = [item for item in self.result.measurements
                 if item.scenario == spec.key and item.protocol == protocol.name
                 and item.phase == "timed"]
        if not timed:
            return
        durations = sorted(item.duration_ms for item in timed)
        print("  %-24s %-18s n=%-3d median=%7.2fms p95=%7.2fms" % (
            spec.key, protocol.name, len(durations), _median(durations),
            _p95(durations)), file=sys.stderr)

    # -- writes ------------------------------------------------------------

    def _setup_write(self, client: HranaClient, operation: str, table: str) -> None:
        if operation == "create":
            return
        self._untimed_sql(client, _write_sql("create", table))
        if operation == "delete":
            self._untimed_sql(
                client, "INSERT INTO \"%s\" (payload) VALUES ('issue28')" % table)

    def _cleanup_write(self, client: HranaClient, table: str) -> None:
        try:
            self._untimed_sql(client, 'DROP TABLE IF EXISTS "%s"' % table)
        except Exception as error:  # noqa: BLE001 - cleanup must be visible
            self.result.warnings.append(
                "cleanup failed for %s: %s" % (table, type(error).__name__))

    def _untimed_sql(self, client: HranaClient, sql: str) -> None:
        raw = client.pipeline_json([
            {"type": "execute", "sql": sql, "want_rows": False, "args": ()},
            {"type": "close"},
        ])
        if raw.status != 200:
            raise HranaError("setup HTTP %d" % raw.status)
        reply = parse_pipeline_json(raw.body)
        failure = next((item for item in reply.results if not item.ok), None)
        if failure is not None:
            raise HranaError("setup %s" % failure.error_code)

    # -- concurrency -------------------------------------------------------

    def _run_concurrency(self, spec: ScenarioSpec) -> None:
        if self.metrics is None:
            self.result.warnings.append("concurrency skipped: no metrics client")
            return
        protocol = spec.protocols[0]
        warmup_client = self._client(protocol.name)
        self._request_once(
            spec=spec, protocol=protocol, client=warmup_client,
            sql=spec.sql, args=spec.args, want_rows=spec.want_rows,
            phase="warmup", round_index=1, sample_index=1,
            concurrency=0,
        )
        for level in spec.concurrency_levels:
            before = self._metrics_snapshot("before %d" % level)
            started = time.monotonic()
            local = threading.local()
            planned = self.concurrency_requests
            measurements: list[Measurement] = []
            fatal: FatalTransportError | None = None
            with concurrent.futures.ThreadPoolExecutor(max_workers=level) as pool:
                futures = {
                    pool.submit(self._concurrent_one, spec, protocol, local, level, index): index
                    for index in range(planned)
                }
                for future in concurrent.futures.as_completed(futures):
                    index = futures[future]
                    try:
                        measurements.append(future.result())
                    except FatalTransportError as error:
                        measurements.append(self._failed_measurement(
                            spec, protocol, level, index, error, "transport_error"))
                        if fatal is None:
                            fatal = error
                    except Exception as error:  # noqa: BLE001 - keep evidence
                        measurements.append(self._failed_measurement(
                            spec, protocol, level, index, error, "driver_error"))
                        self.result.warnings.append(
                            "concurrency level %d request %d failed: %s" % (
                                level, index + 1, type(error).__name__))
            elapsed_ms = (time.monotonic() - started) * 1000.0
            with self._concurrency_lock:
                clients = list(self._concurrency_clients)
                self._concurrency_clients.clear()
            for client in clients:
                client.close()
            after = self._metrics_snapshot("after %d" % level)
            drained, drain_ms = self._drain_metrics(level)
            measurements.sort(key=lambda item: item.sample_index)
            status_counts: dict[str, int] = {}
            error_codes: dict[str, int] = {}
            for item in measurements:
                self.result.measurements.append(item)
                status_counts[str(item.status)] = status_counts.get(str(item.status), 0) + 1
                if item.error_code:
                    error_codes[item.error_code] = error_codes.get(item.error_code, 0) + 1
            self.result.concurrency.append(ConcurrencyMetrics(
                level=level,
                before=before,
                after=after,
                drained=drained,
                drain_ms=drain_ms,
                requests=len(measurements),
                status_counts=status_counts,
                error_codes=error_codes,
                planned=planned,
                allow_expected_limit=spec.expect_result_limit,
            ))
            durations = sorted(item.duration_ms for item in measurements)
            print("  X1 concurrency=%-2d n=%d/%d elapsed=%.0fms p50=%.2fms p95=%.2fms p99=%.2fms 429=%d" % (
                level, len(durations), planned, elapsed_ms, _p50(durations), _p95(durations),
                _p99(durations), status_counts.get("429", 0)), file=sys.stderr)
            if fatal is not None:
                raise fatal

    def _failed_measurement(self, spec, protocol, level: int, index: int,
                            error: Exception, outcome: str) -> Measurement:
        return Measurement(
            scenario=spec.key, protocol=protocol.name, kind=spec.kind,
            phase="timed", round_index=1, sample_index=index + 1,
            status=0, duration_ms=0.0, ttfb_ms=0.0,
            request_bytes=0, response_bytes=0, rows=0, rows_read=0,
            rows_written=0, affected_row_count=0, query_ms=None,
            outcome=outcome, error_code=type(error).__name__,
            detail=self._redact(str(error)), concurrency=level)

    def _concurrent_one(self, spec, protocol, local, level: int, index: int) -> Measurement:
        client = getattr(local, "client", None)
        if client is None:
            client = HranaClient(self.target)
            local.client = client
            with self._concurrency_lock:
                self._concurrency_clients.append(client)
        measurement = self._request_once(
            spec=spec, protocol=protocol, client=client,
            sql=spec.sql, args=spec.args, want_rows=spec.want_rows,
            phase="timed", round_index=1, sample_index=index + 1,
            concurrency=level,
        )
        if measurement is None:
            raise HranaError("concurrency request produced no measurement")
        return measurement

    def _metrics_snapshot(self, label: str) -> dict:
        try:
            return self.metrics.snapshot()
        except Exception as error:  # noqa: BLE001 - metrics are evidence, not control
            self.result.warnings.append(
                "metrics snapshot %s failed: %s" % (label, type(error).__name__))
            return {}

    def _drain_metrics(self, level: int) -> tuple[dict, float]:
        started = time.monotonic()
        snapshot: dict = {}
        for _ in range(20):
            snapshot = self._metrics_snapshot("drain %d" % level)
            if snapshot.get("active_permits") == 0 and snapshot.get("unknown_held_permits") == 0:
                break
            time.sleep(0.5)
        return snapshot, (time.monotonic() - started) * 1000.0

    # -- requests ----------------------------------------------------------

    def _request_once(
            self,
            *,
            spec: ScenarioSpec,
            protocol,
            client: HranaClient,
            sql: str,
            args,
            want_rows: bool,
            phase: str,
            round_index: int,
            sample_index: int,
            operation: str = "",
            concurrency: int = 0,
            baton: str | None = None,
            baton_reused: bool = False,
            close_stream: bool = True) -> Measurement | None:
        try:
            if protocol.mode == "pipeline":
                requests = _pipeline_requests(spec, sql, args, want_rows, close_stream)
                if protocol.codec == "json":
                    raw = client.pipeline_json(requests, baton=baton)
                    reply = parse_pipeline_json(raw.body) if raw.status == 200 else None
                else:
                    raw = client.pipeline_protobuf(requests, baton=baton)
                    reply = parse_pipeline_protobuf(raw.body) if raw.status == 200 else None
                return self._pipeline_measurement(
                    spec, protocol, raw, reply, phase, round_index, sample_index,
                    operation, concurrency, baton_reused)
            if protocol.mode == "cursor":
                if protocol.codec == "json":
                    raw = client.cursor_json(sql, args=args, want_rows=want_rows, baton=baton)
                    reply = parse_cursor_json(raw.body) if raw.status == 200 else None
                else:
                    raw = client.cursor_protobuf(sql, args=args, want_rows=want_rows, baton=baton)
                    reply = parse_cursor_protobuf(raw.body) if raw.status == 200 else None
                return self._cursor_measurement(
                    spec, protocol, client, raw, reply, phase, round_index,
                    sample_index, operation, concurrency)
            raise HranaError("unsupported protocol mode %r" % protocol.mode)
        except HranaError as error:
            self.result.warnings.append(
                "%s/%s decode failure: %s" % (spec.key, protocol.name, type(error).__name__))
            return Measurement(
                scenario=spec.key, protocol=protocol.name, kind=spec.kind,
                phase=phase, round_index=round_index, sample_index=sample_index,
                status=0, duration_ms=0.0, ttfb_ms=0.0,
                request_bytes=0, response_bytes=0, rows=0, rows_read=0,
                rows_written=0, affected_row_count=0, query_ms=None,
                outcome="decode_error", error_code=type(error).__name__,
                detail=self._redact(str(error)), operation=operation,
                concurrency=concurrency, baton_reused=baton_reused)
        except FatalTransportError as error:
            if "authentication rejected" in str(error):
                raise
            # A dead keep-alive socket is not a SQL outcome. Do not retry the
            # request; record it and let the next sample use a fresh socket.
            self.result.warnings.append(
                "%s/%s transport error: %s" % (
                    spec.key, protocol.name, type(error).__name__))
            return Measurement(
                scenario=spec.key, protocol=protocol.name, kind=spec.kind,
                phase=phase, round_index=round_index, sample_index=sample_index,
                status=0, duration_ms=0.0, ttfb_ms=0.0,
                request_bytes=0, response_bytes=0, rows=0, rows_read=0,
                rows_written=0, affected_row_count=0, query_ms=None,
                outcome=("outcome_unknown" if spec.kind == "write"
                         else "transport_error"),
                error_code=type(error).__name__,
                detail=self._redact(str(error)), operation=operation,
                concurrency=concurrency, baton_reused=baton_reused)

    def _pipeline_measurement(self, spec, protocol, raw, reply, phase,
                              round_index, sample_index, operation, concurrency,
                              baton_reused) -> Measurement:
        error_code = ""
        detail = ""
        if raw.status != 200:
            error_code, detail = _http_error(raw)
            rows = rows_read = rows_written = affected = 0
            query_ms = None
            outcome = "http_error"
        elif reply is None:
            error_code, detail = "empty_reply", ""
            rows = rows_read = rows_written = affected = 0
            query_ms = None
            outcome = "decode_error"
        else:
            failures = [item for item in reply.results if not item.ok]
            executes = [item for item in reply.results if item.ok and item.response_type == "execute"]
            rows = sum(item.rows for item in executes)
            rows_read = sum(item.rows_read for item in executes)
            rows_written = sum(item.rows_written for item in executes)
            affected = sum(item.affected_row_count for item in executes)
            durations = [item.query_ms for item in executes if item.query_ms is not None]
            if len(durations) == 1:
                query_ms = durations[0]
            elif durations:
                query_ms = sum(durations)
            else:
                query_ms = None
            if failures:
                # revision 9 (NEW-1 / D-19): the step-level code is preserved.  Revision 8
                # let the ``kind == "batch"`` branch below overwrite it with
                # ``row_count_mismatch``, which made void_conditions[1]'
                # "quota_exceeded inside a pipeline" clause unreachable.
                error_code = failures[0].error_code or "error"
                detail = failures[0].error_message or ""
                outcome = "expected_limit" if _is_result_limit(error_code) else "error"
            else:
                outcome = "ok"
            if spec.expected_rows is not None and spec.kind != "batch":
                if rows != spec.expected_rows:
                    outcome = "mismatch"
                    error_code = "row_count_mismatch"
                    detail = "expected %d rows, got %d" % (spec.expected_rows, rows)
            if spec.kind == "batch" and spec.expected_rows is not None and not failures:
                if rows != spec.expected_rows:
                    outcome = "mismatch"
                    error_code = "row_count_mismatch"
                    detail = "expected %d rows, got %d" % (spec.expected_rows, rows)
            if spec.kind == "write" and operation in ("insert", "delete") and affected != 1:
                outcome = "mismatch"
                error_code = "affected_row_count_mismatch"
                detail = "expected 1 affected row, got %d" % affected
        extra = {}
        if reply is not None and raw.status == 200:
            try:
                ex, cl, er, total = count_pipeline_entries(raw.body)
            except Exception as exc:                              # noqa: BLE001 - reported
                extra["entry_count_error"] = "%s: %s" % (type(exc).__name__, exc)
            else:
                # request_entries = the entries the platform was asked to run: every
                # top-level execute plus the close (the pipeline itself carries the baton).
                req_entries = total
                extra.update({"request_entries": req_entries,
                              "response_execute_entries": ex,
                              "response_close_entries": cl,
                              "response_error_entries": er})
                if outcome == "ok" and not (cl == 1 and er == 0 and ex == req_entries - cl):
                    # An otherwise-clean sample whose entries do not add up: this is the
                    # rev9 fail_conditions[2] shape.  ``want`` is irrelevant here.
                    outcome = "entry_mismatch"
                    error_code = "execute_entry_count_mismatch"
                    detail = ("entries: request=%d execute=%d close=%d error=%d"
                              % (req_entries, ex, cl, er))
            try:
                masked, spans, span_keys, masked_bytes = mask_response(raw.body, protocol.name)
            except Exception as exc:                              # noqa: BLE001 - reported
                extra["mask_error"] = "%s: %s" % (type(exc).__name__, exc)
            else:
                masked_sha = hashlib.sha256(masked).hexdigest()
                if (outcome == "ok"
                        and any(r.get("response_masked_sha256") not in (None, masked_sha)
                                for r in self.result.measurements
                                if r.get("scenario") == spec.key
                                and r.get("protocol") == protocol.name)):
                    outcome = "mismatch"
                    error_code = "masked_bytes_mismatch"
                    detail = "masked response bytes differ from the first sample of this scenario"
                extra.update({"mask_spec_id": MASK_SPEC_ID,
                              "response_masked_sha256": masked_sha,
                              "response_masked_bytes": masked_bytes,
                              "response_mask_span_count": len(spans),
                              "response_mask_span_keys": span_keys,
                              "response_step_count": None})
        return Measurement(
            scenario=spec.key, protocol=protocol.name, kind=spec.kind,
            phase=phase, round_index=round_index, sample_index=sample_index,
            status=raw.status, duration_ms=raw.duration_ms, ttfb_ms=raw.ttfb_ms,
            request_bytes=raw.request_bytes, response_bytes=len(raw.body),
            rows=rows, rows_read=rows_read, rows_written=rows_written,
            affected_row_count=affected, query_ms=query_ms, outcome=outcome,
            error_code=error_code, detail=self._redact(detail), operation=operation,
            concurrency=concurrency, baton_reused=baton_reused,
            connection_reused=raw.connection_reused, request_id=raw.request_id,
            baton_out=(reply.baton or "") if reply is not None else "",
            **extra)

    def _cursor_measurement(self, spec, protocol, client, raw, reply, phase,
                            round_index, sample_index, operation, concurrency) -> Measurement:
        error_code = ""
        detail = ""
        cleanup_ms = 0.0
        cleanup_error = ""
        if raw.status != 200:
            error_code, detail = _http_error(raw)
            rows = 0
            outcome = "http_error"
        elif reply is None:
            error_code, detail = "empty_reply", ""
            rows = 0
            outcome = "decode_error"
        else:
            rows = reply.rows
            if reply.errors:
                error_code = reply.errors[0]
                detail = ", ".join(reply.errors[:3])
                outcome = "expected_limit" if _is_result_limit(error_code) else "error"
            else:
                outcome = "ok"
            if spec.expected_rows is not None and rows != spec.expected_rows:
                outcome = "mismatch"
                error_code = "row_count_mismatch"
                detail = "expected %d rows, got %d" % (spec.expected_rows, rows)
        if reply is not None and reply.baton:
            started = time.monotonic_ns()
            try:
                closed = client.close_cursor(reply.baton, protocol.codec)
                cleanup_ms = (time.monotonic_ns() - started) / 1_000_000.0
                if closed.status != 200:
                    cleanup_error = "cursor close HTTP %d" % closed.status
                else:
                    closed_reply = (parse_pipeline_json(closed.body)
                                    if protocol.codec == "json"
                                    else parse_pipeline_protobuf(closed.body))
                    if any(not item.ok for item in closed_reply.results):
                        cleanup_error = "cursor close rejected"
            except FatalTransportError as error:
                if "authentication rejected" in str(error):
                    raise
                cleanup_ms = (time.monotonic_ns() - started) / 1_000_000.0
                cleanup_error = type(error).__name__
            except (HranaError, OSError) as error:
                cleanup_ms = (time.monotonic_ns() - started) / 1_000_000.0
                cleanup_error = type(error).__name__
        cextra = {}
        if raw.status == 200 and raw.body:
            try:
                cmasked, cspans, ckeys, cbytes = mask_response(raw.body, protocol.name)
            except Exception as exc:                              # noqa: BLE001 - reported
                cextra["mask_error"] = "%s: %s" % (type(exc).__name__, exc)
            else:
                cextra.update({"mask_spec_id": MASK_SPEC_ID,
                               "response_masked_sha256": hashlib.sha256(cmasked).hexdigest(),
                               "response_masked_bytes": cbytes,
                               "response_mask_span_count": len(cspans),
                               "response_mask_span_keys": ckeys,
                               "response_step_count": ckeys.count("query_duration_ms")})
        return Measurement(
            scenario=spec.key, protocol=protocol.name, kind=spec.kind,
            phase=phase, round_index=round_index, sample_index=sample_index,
            status=raw.status, duration_ms=raw.duration_ms, ttfb_ms=raw.ttfb_ms,
            request_bytes=raw.request_bytes, response_bytes=len(raw.body),
            rows=rows, rows_read=0, rows_written=0, affected_row_count=0,
            query_ms=None, outcome=outcome, error_code=error_code,
            detail=self._redact(detail), operation=operation,
            concurrency=concurrency, connection_reused=raw.connection_reused,
            request_id=raw.request_id, cleanup_ms=cleanup_ms,
            cleanup_error=cleanup_error, **cextra)

    def _client(self, protocol_name: str) -> HranaClient:
        client = self._clients.get(protocol_name)
        if client is None:
            client = HranaClient(self.target)
            self._clients[protocol_name] = client
        return client

    def _redact(self, text: str) -> str:
        return redact_error(text, self.target)


def _pipeline_requests(spec: ScenarioSpec, sql: str, args, want_rows: bool,
                       close_stream: bool) -> list[dict]:
    if spec.kind == "batch":
        requests = [{
            "type": "execute",
            "sql": spec.sql,
            "want_rows": spec.want_rows,
            "args": spec.args,
        } for _ in range(spec.batch_size)]
    else:
        requests = [{
            "type": "execute",
            "sql": sql,
            "want_rows": want_rows,
            "args": tuple(args),
        }]
    if close_stream:
        requests.append({"type": "close"})
    return requests


def _write_sql(operation: str, table: str) -> str:
    quoted = '"%s"' % table
    if operation == "create":
        return "CREATE TABLE %s (id INTEGER PRIMARY KEY, payload TEXT)" % quoted
    if operation == "insert":
        return "INSERT INTO %s (payload) VALUES ('issue28')" % quoted
    if operation == "delete":
        return "DELETE FROM %s" % quoted
    if operation == "drop":
        return "DROP TABLE %s" % quoted
    raise ValueError("unknown write operation %r" % operation)


def _http_error(raw) -> tuple[str, str]:
    body = raw.body[:512]
    try:
        document = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        text = body.decode("utf-8", "replace").strip()
        code = "http_%d" % raw.status
        if raw.status == 413 and text:
            code = text
        return code, text[:200]
    error = document.get("error")
    if isinstance(error, dict):
        return str(error.get("code") or "http_%d" % raw.status), str(error.get("message") or "")
    if isinstance(error, str):
        return error, error
    return "http_%d" % raw.status, ""


MASK_SPEC_ID = "r84-v9-mask-1"
_MASK_KEYS = ("query_duration_ms", "last_insert_rowid", "baton")
_MASK_NUMBER = b"-+.0123456789eE"


def _json_value_tokens(buf):
    """(key, value_start, value_end) for every object member, string-aware, one pass.

    A key only counts when it sits outside a string, so ``"note":"query_duration_ms"``
    never matches.  The reader is deliberately tiny: the driver only ever sees one wire
    shape (the Hrana JSON envelope).
    """
    i, n = 0, len(buf)
    pending = None
    while i < n:
        if pending is not None:
            # a key was just read: consume exactly one value token, whatever its kind
            while i < n and buf[i] in b" \t\r\n":
                i += 1
            if i >= n:
                return
            if buf[i] == 0x22:
                e = i + 1
                while e < n:
                    if buf[e] == 0x5C:
                        e += 2
                        continue
                    if buf[e] == 0x22:
                        e += 1
                        break
                    e += 1
                yield pending, i, e
                i = e
            else:
                e = i
                while e < n and buf[e] in _MASK_NUMBER:
                    e += 1
                if e > i:
                    yield pending, i, e
                    i = e
            pending = None
            continue
        c = buf[i]
        if c == 0x22:
            j = i + 1
            raws = bytearray()
            while j < n:
                b = buf[j]
                if b == 0x5C:
                    raws += buf[j:j + 2]
                    j += 2
                    continue
                if b == 0x22:
                    break
                raws.append(b)
                j += 1
            if j >= n:
                raise ValueError("unterminated string")
            k = j + 1
            while k < n and buf[k] in b" \t\r\n":
                k += 1
            if k < n and buf[k] == 0x3A:
                pending = bytes(raws).decode("utf-8", "replace")
                i = k + 1
                continue
            i = j + 1
            pending = None
            continue
        i += 1


def mask_response(body: bytes, protocol_name: str):
    """Closed-set mask of one response body -> (masked, spans, span_keys, masked_bytes)."""
    if str(protocol_name).endswith("protobuf-pipeline"):
        return _mask_protobuf(body)
    out = bytearray()
    spans = []
    cursor = 0
    for key, start, end in _json_value_tokens(body):
        if key not in _MASK_KEYS:
            continue
        token = body[start:end]
        if key == "baton":
            if token[:1] != b'"':
                continue                      # "baton": null is not a string; do not invent bytes
            replacement = b'"<MASKED>"'
        else:
            if token[:1] not in _MASK_NUMBER:
                continue
            replacement = b"0"
        out += body[cursor:start]
        out += replacement
        spans.append((key, start, end - start))
        cursor = end
    out += body[cursor:]
    return bytes(out), spans, [s[0] for s in spans], len(out)


def _read_varint(buf, i):
    value = 0
    shift = 0
    while True:
        if i >= len(buf):
            raise ValueError("truncated varint")
        b = buf[i]
        value += (b & 0x7F) << shift
        shift += 7
        i += 1
        if b < 0x80:
            return value, i


def _mask_protobuf(buf):
    out = bytearray(buf)
    spans = []
    i, n = 0, len(buf)
    while i < n:
        tag, j = _read_varint(buf, i)
        field, wire = tag >> 3, tag & 7
        if wire == 0:
            _v, k = _read_varint(buf, j)
            if field in (4, 8):
                out[j:k] = b"\x80" * (k - j - 1) + b"\x00"
                spans.append(("field-%d-varint" % field, j, k - j))
            i = k
        elif wire == 1:
            k = j + 8
            if field in (4, 8):
                out[j:k] = b"\x00" * 8
                spans.append(("field-%d-fixed64" % field, j, 8))
            i = k
        elif wire == 2:
            ln, k = _read_varint(buf, j)
            i = k + ln
        elif wire == 5:
            i = j + 4
        else:
            raise ValueError("wire type %d" % wire)
    return bytes(out), spans, [s[0] for s in spans], len(out)


def count_pipeline_entries(body: bytes):
    """execute / close / error / total entry counts of a Hrana pipeline reply."""
    doc = json.loads(body.decode("utf-8"))
    ents = (doc.get("pipeline") or {}).get("entries") or []
    ex = sum(1 for e in ents
             if e.get("type") == "ok" and (e.get("response") or {}).get("type") == "execute")
    cl = sum(1 for e in ents
             if e.get("type") == "ok" and (e.get("response") or {}).get("type") == "close")
    er = sum(1 for e in ents if e.get("type") == "error")
    return ex, cl, er, len(ents)


def _is_result_limit(code: str) -> bool:
    lowered = code.lower()
    return "result_limit" in lowered or "too_large" in lowered or "413" in lowered


def _median(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def _percentile(values: list[float], percent: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    import math
    rank = max(1, math.ceil(percent / 100.0 * len(ordered)))
    return ordered[rank - 1]


def _p50(values: list[float]) -> float:
    return _percentile(values, 50)


def _p95(values: list[float]) -> float:
    return _percentile(values, 95)


def _p99(values: list[float]) -> float:
    return _percentile(values, 99)
