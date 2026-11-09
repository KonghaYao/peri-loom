#!/usr/bin/env python3
"""Run one R83 performance leg (one scenario x one protocol x one arm x one round).

Frozen procedure: docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/
protocol.md sections 4-8. Every leg gets a brand-new run directory (hence a brand-new
local volume), a re-seed of the frozen fixture, a warm-up outside the metrics window,
one timed pass at the frozen sample size, before/after metric snapshots, and a clean
SIGTERM stop.

Nothing here changes a threshold, a sample size or the frozen leg order.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import pathlib
import re
import shutil
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
# revision 9 is a self-contained epoch: the harness lives inside this directory and its
# bytes are pinned by legs/drivers.sha256, so a change to the shared repo copy cannot move
# a frozen campaign.
sys.path.insert(0, str(HERE / "harness"))
sys.path.insert(0, str(HERE.parents[4] / "scripts" / "perf-reliability"))

import leglib  # noqa: E402
from issue28 import run as harness_run  # noqa: E402
from issue28.contract import build_scenarios  # noqa: E402
from issue28.fixture import MetricsApi, discover  # noqa: E402
from issue28.hrana import (  # noqa: E402
    FatalTransportError,
    HranaClient,
    HranaError,
    Target,
    parse_cursor_json,
)
from issue28.runner import Runner  # noqa: E402

# r84 frozen ids -> timed samples per leg (criteria.json scenarios + thresholds.json
# derived_limits.timed_samples_per_leg).  X1S.c8-sustained is driven by the sustained
# driver (8 clients x 500 requests, 100 warm-up + 400 timed per client).
SAMPLES = {
    ("F1.select-1", "json-pipeline"): 125,
    ("F1.select-1", "protobuf-pipeline"): 125,
    ("L1.list-20", "json-pipeline"): 125,
    ("B1.batch-20", "json-pipeline"): 60,
    ("H1.content-20mb", "json-cursor"): 20,
    ("W1.insert", "json-pipeline"): 20,
    ("X1L.ladder", "json-pipeline"): 50,
    ("X1S.c8-sustained", "json-pipeline"): 500,
}
# revision 9, performance.b1_pacing: 3 blocks x 20 timed samples with a 2.0 s pause between
# blocks.  Every other scenario keeps the revision-8 behaviour (back-to-back, no pause).
#
# rev12 D10: the table is keyed by ``(scenario, protocol)`` and must be *looked up* with the
# same tuple.  rev11 looked it up with the bare scenario string, so ``PACING.get`` always
# missed and the 2.0 s pause never ran (16/16 B1 legs recorded 1.42-1.54 s of timed work
# where the frozen schedule needs >= 4.0 s of pauses alone).  ``PACING_KEYS`` makes a silent
# miss impossible: a key inside the table's own key space that does not resolve is a hard
# error, not a default.
B1_PACING_BLOCKS = 3
B1_PACING_BLOCK_SAMPLES = 20
B1_PACING_PAUSE_SECONDS = 2.0
PACING = {
    ("B1.batch-20", "json-pipeline"): (B1_PACING_BLOCK_SAMPLES, B1_PACING_PAUSE_SECONDS),
}
PACING_KEYS = set(PACING)


def resolve_pacing(scenario, protocol):
    """``(pause_every, pause_seconds)`` for this leg, or ``(0, 0.0)`` outside the table.

    A ``(scenario, protocol)`` pair that is in ``PACING_KEYS`` (by scenario, any protocol)
    but has no explicit entry is a producer bug: raise instead of quietly measuring without
    the frozen pause.
    """
    key = (scenario, protocol)
    if key in PACING:
        return PACING[key]
    if any(scenario == known[0] for known in PACING_KEYS):
        raise SystemExit("pacing table has an entry for scenario %r but not for protocol %r; "
                         "refusing to run without the frozen pause" % (scenario, protocol))
    return (0, 0.0)
# frozen r84 id -> harness (scripts/perf-reliability/issue28) scenario key
HARNESS_ALIAS = {"X1L.ladder": "X1.concurrency", "X1S.c8-sustained": "SOAK.c8"}
SCENARIO_ORDER = ["F1.select-1", "L1.list-20", "B1.batch-20", "H1.content-20mb",
                  "X1L.ladder", "W1.insert", "X1S.c8-sustained"]
RUNS_FROM = {
    "F1.select-1": 1, "L1.list-20": 1, "B1.batch-20": 1, "H1.content-20mb": 1,
    "X1L.ladder": 4, "W1.insert": 1, "X1S.c8-sustained": 1,
}
MASK = re.compile(rb'"query_duration_ms":[-0-9eE+.\s]+')
MASK_BATON = re.compile(rb'"baton":"[^"\\]*"')
MASK_ROWID = re.compile(rb'"last_insert_rowid":[-0-9]+')
X1_LINE = re.compile(
    r"X1 concurrency=\s*(\d+)\s+n=(\d+)/(\d+)\s+elapsed=([0-9.]+)ms\s+"
    r"p50=([0-9.]+)ms\s+p95=([0-9.]+)ms\s+p99=([0-9.]+)ms\s+429=(\d+)")


class Tee:
    def __init__(self, real):
        self.real = real
        self.buffer = io.StringIO()

    def write(self, text):
        self.real.write(text)
        self.buffer.write(text)

    def flush(self):
        self.real.flush()


def mask_duration(body: bytes) -> bytes:
    """Mask the three fields that legitimately vary between identical requests."""
    body = MASK.sub(b'"query_duration_ms":0', body)
    body = MASK_BATON.sub(b'"baton":"<MASKED>"', body)
    return MASK_ROWID.sub(b'"last_insert_rowid":0', body)


def payload_probe(scenario: str, protocol: str, target, fixture, client: HranaClient,
                  samples: int = 3) -> dict:
    """Cross-arm byte invariant: same response shape, the volatile fields masked.

    ``scenario`` is the frozen r84 id; two of them carry a different harness key
    (``X1L.ladder`` -> ``X1.concurrency``, ``X1S.c8-sustained`` -> ``SOAK.c8``).  The alias is
    resolved **here** on purpose: the previous revision read an undefined local name, the
    ``NameError`` was swallowed by the per-sample handler, ``distinct_masked`` stayed empty and
    the ``byte_identity`` invariant read as vacuously true.  ``consistent`` is therefore now an
    explicit tri-state: ``True``/``False`` once at least two samples were compared, ``None``
    when the probe produced fewer than two comparable samples (an unmeasured invariant must
    never read as a pass), plus the byte lengths and hash prefixes of every group.
    """
    harness_scenario = HARNESS_ALIAS.get(scenario, scenario)
    spec = next((item for item in build_scenarios(fixture) if item.key == harness_scenario), None)
    out = []
    table = "issue28_probe_table"
    if protocol == "protobuf-pipeline":
        mask = {"excluded": [], "covers": ["status", "body_len_prefix", "response_body"]}
    else:
        mask = {"excluded": ["query_duration_ms", "baton", "last_insert_rowid"],
                "covers": ["status", "response_body_after_masking"]}
    # `SOAK.c8` and `W1.insert` do not need the harness contract entry (their probe SQL is fixed
    # below); every other scenario does, so a missing spec there is an instrument error.
    if spec is None and harness_scenario not in ("SOAK.c8", "W1.insert"):
        return {"samples": [], "distinct_masked": [], "statuses": [], "mask": mask,
                "consistent": None, "comparisons": 0,
                "error": "no harness scenario %r in build_scenarios" % harness_scenario}

    def run_pipeline(sql_text, args_value, rows=True, batch=1):
        requests = [{"type": "execute", "sql": sql_text, "want_rows": rows,
                     "args": list(args_value)} for _ in range(batch)]
        requests.append({"type": "close"})
        return client.pipeline_json(requests)

    for _ in range(samples):
        try:
            if harness_scenario == "W1.insert":
                # Same starting state for every sample, otherwise last_insert_rowid moves.
                run_pipeline('DROP TABLE IF EXISTS "%s"' % table, (), rows=False)
                run_pipeline('CREATE TABLE "%s" (payload TEXT)' % table, (), rows=False)
                sql, args, batch = ('INSERT INTO "%s" (payload) VALUES (\'issue28\')' % table,
                                    (), 1)
            elif harness_scenario == "B1.batch-20":
                sql, args, batch = spec.sql, spec.args, 20
            elif harness_scenario == "SOAK.c8":
                # the sustained driver's request is the implicit-open F1 pipeline
                sql, args, batch = "SELECT 1", (), 1
            else:
                sql, args, batch = spec.sql, spec.args, 1
            if protocol == "json-cursor":
                raw = client.cursor_json(sql, args=args, want_rows=True)
                body = raw.body
                if raw.status == 200:
                    reply = parse_cursor_json(body)
                    client.close_cursor(reply.baton, "json")
            elif protocol == "protobuf-pipeline":
                raw = client.pipeline_protobuf([{"type": "execute", "sql": sql,
                                                 "want_rows": True, "args": list(args)},
                                                {"type": "close"}])
                body = raw.body
            else:
                raw = run_pipeline(sql, args, batch=batch)
                body = raw.body
            if protocol == "protobuf-pipeline":
                masked = len(body).to_bytes(8, "big") + body
            else:
                masked = mask_duration(body)
            out.append({"status": raw.status, "bytes": len(body),
                        "masked_sha256": leglib.sha256_bytes(masked)})
        except Exception as error:  # noqa: BLE001 - a probe failure is evidence
            out.append({"status": None, "error": "%s: %s" % (type(error).__name__, error)})
            break
    if harness_scenario == "W1.insert":
        try:
            run_pipeline('DROP TABLE IF EXISTS "%s"' % table, (), rows=False)
        except Exception:  # noqa: BLE001 - best effort cleanup
            pass
    groups = {}
    for item in out:
        digest = item.get("masked_sha256")
        if not digest:
            continue
        group = groups.setdefault(digest, {"masked_sha256": digest, "bytes": set(), "count": 0})
        group["count"] += 1
        if item.get("bytes") is not None:
            group["bytes"].add(item["bytes"])
    comparisons = sum(group["count"] for group in groups.values())
    consistent = (len(groups) == 1) if comparisons >= 2 else None
    document = {
        "samples": out,
        "distinct_masked": sorted(groups),
        "statuses": sorted({item.get("status") for item in out}),
        "mask": mask,
        "masked_fields": mask["excluded"],
        "compared_fields": mask["covers"],
        "comparisons": comparisons,
        "bytes": sorted({item["bytes"] for item in out if item.get("bytes") is not None}),
        "consistent": consistent,
    }
    if consistent is False:
        document["groups"] = [
            {"masked_sha256_prefix": digest[:16], "count": group["count"],
             "bytes": sorted(group["bytes"])}
            for digest, group in sorted(groups.items())]
    return document


def snapshot(stack: leglib.Stack) -> dict:
    metrics = stack.metrics()
    result = metrics.get("result") or {}
    worker = {name: stack.worker_metrics(name).get("result") for name in stack.worker_control}
    return {
        "utc": leglib.now_utc(),
        "http_status": metrics.get("status"),
        "error": metrics.get("error"),
        "platform": result,
        "workers": worker,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--arm", required=True, choices=("A", "C", "F"))
    parser.add_argument("--round", type=int, required=True, choices=(1, 2))
    parser.add_argument("--leg-index", type=int, required=True,
                        help="1-based index inside the frozen arm order of that round")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--rerun-index", type=int, default=0)
    parser.add_argument("--note", default="")
    parser.add_argument("--scratch", action="store_true",
                        help="plumbing smoke only: write outside the evidence tree, "
                             "never a measurement leg")
    arguments = parser.parse_args()

    scenario, protocol, arm = arguments.scenario, arguments.protocol, arguments.arm
    if (scenario, protocol) not in SAMPLES:
        raise SystemExit("unsupported scenario/protocol: %s %s" % (scenario, protocol))
    samples = SAMPLES[(scenario, protocol)]
    harness_scenario = HARNESS_ALIAS.get(scenario, scenario)
    # rule_8 pins leg_id to [a-z0-9-]; the arm lives in meta.json, not in the case of the id.
    slug = "%s-%s-%s-r%d-%d" % (scenario.split(".")[0].lower(), protocol.lower(), arm.lower(),
                                arguments.round, arguments.leg_index)
    leg_dir = leglib.LEGS / slug
    run_dir = leglib.RUNS / ("perf-" + slug)
    void_attempts = []
    if arguments.scratch:
        leg_dir = leglib.WORK / "scratch" / slug
        run_dir = leglib.RUNS / ("scratch-" + slug)
    if leg_dir.exists():
        # revision 9, performance.rerun_layout: a rerun replaces the slot in place after the
        # voided attempt's evidence is moved, byte for byte, into void/attempt-<k>/.
        if not arguments.rerun_index:
            raise SystemExit("leg directory already exists: %s" % leg_dir)
        previous = json.loads((leg_dir / "meta.json").read_text(encoding="utf-8")) \
            if (leg_dir / "meta.json").is_file() else {}
        k = int(arguments.rerun_index) - 1
        archive = leg_dir / "void" / ("attempt-%d" % k)
        declared = list(previous.get("void_attempts") or [])
        if archive.exists() or any(int(a.get("k", -1)) == k for a in declared):
            raise SystemExit("void attempt %d already archived for %s" % (k, slug))
        if int(previous.get("rerun_index") or 0) != int(arguments.rerun_index) - 1:
            raise SystemExit("slot %s rerun_index=%r does not follow %d"
                             % (slug, previous.get("rerun_index"), arguments.rerun_index))
        archive.mkdir(parents=True, exist_ok=True)
        # rev12: the slot directory cannot be moved into its own subtree (``void/`` lives inside
        # it).  Move the attempt's children instead; they are renamed, never copied, so the
        # bytes are unchanged and ``G6.14`` can still re-hash them.
        for child in sorted(leg_dir.iterdir()):
            if child.name == "void":
                continue
            shutil.move(str(child), str(archive / child.name))
        raw_path = archive / "raw.jsonl"
        declared.append({
            "k": k,
            "raw_sha256": leglib.sha256_file(raw_path) if raw_path.is_file() else None,
            "void_reasons": list(previous.get("void_reasons") or []),
            "start_utc": previous.get("start_utc"),
            "end_utc": previous.get("end_utc"),
            "commit": previous.get("commit"),
        })
        void_attempts = declared

    started = leglib.now_utc()
    platform_sha_start = leglib.sha256_file(leglib.PLATFORM)
    worker_sha_start = leglib.sha256_file(leglib.WORKER_CAND)
    launcher_sha = leglib.sha256_file(leglib.DEV_PY)
    fixture_sha = leglib.sha256_file(leglib.SEED_FIXTURE)
    host = {"uname_srm": leglib.uname_srm(), "load_avg": leglib.load_average(),
            "disk_free_gb": leglib.disk_free_gb(), "memory": leglib.memory_facts()}

    preflight = {
        "port": arguments.port,
        "port_listening_before": leglib.port_listening(arguments.port),
        "run_dir_exists": run_dir.exists(),
        "leg_dir_exists": leg_dir.exists(),
        "platform_sha256": platform_sha_start,
        "platform_sha256_frozen": leglib.SHA_PLATFORM,
        "worker_sha256": worker_sha_start,
        "worker_sha256_frozen": leglib.SHA_WORKER_CAND,
        "launcher_sha256": launcher_sha,
        "fixture_sha256": fixture_sha,
        "fixture_sha256_frozen": leglib.SHA_FIXTURE,
        "head": leglib.git("rev-parse", "HEAD"),
        "prototypes_diff_vs_5f811433": leglib.git("diff", "--stat", leglib.PRE_BASE_COMMIT,
                                                  "HEAD", "--", "prototypes/"),
        "prototypes_diff_vs_head": leglib.git("diff", "--stat", "HEAD", "--", "prototypes/"),
    }
    if (preflight["port_listening_before"] or preflight["run_dir_exists"]
            or preflight["leg_dir_exists"]):
        raise SystemExit("preflight failed: %s" % json.dumps(preflight, ensure_ascii=False))
    if platform_sha_start != leglib.SHA_PLATFORM or worker_sha_start != leglib.SHA_WORKER_CAND:
        raise SystemExit("binary sha mismatch: %s" % json.dumps(preflight, ensure_ascii=False))
    if launcher_sha != leglib.SHA_DEV_PY:
        raise SystemExit("launcher sha mismatch: %s != %s" % (launcher_sha, leglib.SHA_DEV_PY))

    leg_dir.mkdir(parents=True, exist_ok=True)
    document = {
        "leg_id": slug, "scenario": scenario, "protocol": protocol, "arm": arm,
        "round": arguments.round, "leg_index": arguments.leg_index,
        "rerun_index": arguments.rerun_index, "note": arguments.note,
        "void_attempts": void_attempts,
        "epoch": leglib.frozen_field("epoch") or "r84-rev12",
        "kind": "performance-leg", "measurement_leg": True,
        "start_utc": started, "host": host, "preflight": preflight,
        "frozen_samples_timed": samples,
        "arm_env_injected": leglib.arm_environment(arm),
        "stamp": leglib.frozen_identity(),
        "quote_command_reference": "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/protocol.md",
    }
    stack = leglib.Stack(label=slug, run_dir=run_dir, port=arguments.port,
                         env_extra=leglib.arm_environment(arm))
    void = []
    fail = []
    try:
        if not stack.launch():
            document["launch_failed"] = True
            void.append("launch_failed")
            raise RuntimeError("stack did not become ready")
        document["launch"] = stack.document["launch"]

        observed = stack.worker_environ()
        environ_check = leglib.check_worker_environ(arm, observed)
        document["worker_environ_observed"] = environ_check
        if not environ_check["ok"]:
            void.append("worker_environ_mismatch")

        # void_conditions[7]: no throughput-changing observer may be on in the window.
        observer_names = ("PERI_DIAG_SLOW", "PERI_DIAG_DIR", "PERI_DIAG_GROUP_PHASE",
                          "PERI_DIAG_RPC_LINK", "PERI_NATIVE_GATE_TRACE",
                          "PERI_DURABILITY_OBSERVER", "PERI_REQUEST_READ_TRACE",
                          "PERI_ADMISSION_TRACE", "PERI_WORK_METRICS")
        process_env = {name: leglib.ps_environ(pid) for name, pid in stack.pids.items()}
        observers = {}
        observed_switches = {}
        for name, environ in process_env.items():
            seen = {key: environ.get(key) for key in observer_names if key in environ}
            if seen:
                observed_switches[name] = seen
            enabled = {key: value for key, value in seen.items()
                       if value not in ("0", "", "false", "False")}
            if enabled:
                observers[name] = enabled
        document["observer_check"] = {"enabled": observers, "clean": not observers,
                                      "observed_switches": observed_switches,
                                      "launcher_sql_open_observer": False}
        if observers:
            void.append("observer_enabled")

        seed = stack.seed()
        document["seed"] = seed
        if seed["exit_code"] != 0:
            void.append("seed_failed")
            raise RuntimeError("seed failed: %r" % seed)

        target = Target.from_file(run_dir / "connection.json")
        fixture = discover(target)
        document["fixture"] = fixture.as_record()
        if not fixture.complete:
            void.append("fixture_incomplete")
        metrics_api = MetricsApi(target)
        scenarios = build_scenarios(fixture)

        def selected(kind_levels=None, concurrency_requests=None):
            spec = next(item for item in scenarios if item.key == harness_scenario)
            protocols = tuple(item for item in spec.protocols if item.name == protocol)
            spec = harness_run._with_protocols(spec, protocols)
            if kind_levels is not None:
                from dataclasses import replace
                spec = replace(spec, concurrency_levels=kind_levels)
            return spec

        # --- warm-up (outside both metric snapshots) -------------------------
        warmup_started = time.perf_counter()
        if harness_scenario == "SOAK.c8":
            pass  # the sustained driver owns its 4 warm-up blocks (100/client)
        elif harness_scenario == "X1.concurrency":
            for level in (1, 4, 8, 16):
                runner = Runner(target=target, fixture=fixture,
                                scenarios=[selected((level,), 10)],
                                rounds=1, warmup=0, samples=1, metrics=metrics_api,
                                concurrency_requests=10)
                runner.run()
        else:
            runner = Runner(target=target, fixture=fixture, scenarios=[selected()],
                            rounds=1, warmup=0, samples=1, metrics=metrics_api,
                            concurrency_requests=50)
            runner.run()
        document["warmup_seconds"] = round(time.perf_counter() - warmup_started, 2)

        # --- before snapshot -------------------------------------------------
        document["metrics_before"] = snapshot(stack)

        # --- timed pass ------------------------------------------------------
        timed_started = time.perf_counter()
        pause_every, pause_seconds = 0, 0.0
        if harness_scenario == "SOAK.c8":
            soak_out = leg_dir / "soak"
            command = [sys.executable,
                       str(leglib.WT / "docs/performance-review/2026-11-05-r72-deferred-close-default-ab/"
                                      "sustained_c8_driver.py"),
                       "--connection-file", str(run_dir / "connection.json"),
                       "--out", str(soak_out), "--leg", slug]
            completed = subprocess.run(command, capture_output=True, text=True, timeout=900)
            (leg_dir / "soak-driver.log").write_text(
                "exit=%d\n--- stdout ---\n%s\n--- stderr ---\n%s\n"
                % (completed.returncode, completed.stdout, completed.stderr))
            document["soak"] = {"exit_code": completed.returncode,
                                "summary": json.loads((soak_out / "summary.json").read_text())
                                if (soak_out / "summary.json").exists() else None}
            raw_path = soak_out / "raw.jsonl"
            if raw_path.exists() and document["soak"]["summary"]:
                timed_blocks = {block["block"] for block in
                                document["soak"]["summary"]["blocks"] if not block["warmup"]}
                sizes = set()
                bad_rows = 0
                timed_records = 0
                for line in raw_path.read_text().splitlines():
                    if not line.strip():
                        continue
                    record = json.loads(line)
                    if record.get("block") not in timed_blocks:
                        continue
                    timed_records += 1
                    sizes.add(record.get("bytes"))
                    if not record.get("ok"):
                        bad_rows += 1
                document["soak"]["byte_probe"] = {
                    "timed_records": timed_records,
                    "distinct_bytes": sorted(size for size in sizes if size is not None),
                    "not_ok": bad_rows,
                }
            # The sustained driver writes soak/raw.jsonl; the frozen checker reads the **root**
            # raw.jsonl for every X1S leg (G2.10's 4,000 rows / 3,200 timed / 16 blocks, G6.8's
            # raw_sha256 anchor, and the x1s_* statistics).  Publish the same bytes at the leg
            # root so both paths exist and hash identically; nothing else about the leg changes.
            if raw_path.exists():
                root_raw = leg_dir / "raw.jsonl"
                if not root_raw.exists():
                    shutil.copyfile(raw_path, root_raw)
                document["raw_sha256"] = leglib.sha256_file(root_raw)
                document["soak_raw_sha256"] = leglib.sha256_file(raw_path)
                document["raw_sources_identical"] = (
                    document["raw_sha256"] == document["soak_raw_sha256"])
                if not document["raw_sources_identical"]:
                    void.append("soak_root_raw_mismatch")
            else:
                document["raw_sha256"] = None
                document["soak_raw_sha256"] = None
                document["raw_sources_identical"] = False
                void.append("soak_raw_missing")
            result = None
        elif harness_scenario == "X1.concurrency":
            merged = None
            per_level = []
            for index, level in enumerate((1, 4, 8, 16)):
                if index:
                    time.sleep(2.0)  # frozen inter-level pacing: >= 2 s
                runner = Runner(target=target, fixture=fixture,
                                scenarios=[selected((level,), 50)],
                                rounds=1, warmup=0, samples=50, metrics=metrics_api,
                                concurrency_requests=50)
                tee = Tee(sys.stderr)
                with contextlib.redirect_stderr(tee):
                    piece = runner.run()
                parsed = {}
                for match in X1_LINE.finditer(tee.buffer.getvalue()):
                    parsed[int(match.group(1))] = {
                        "n": int(match.group(2)), "planned": int(match.group(3)),
                        "elapsed_ms": float(match.group(4)), "p50_ms": float(match.group(5)),
                        "p95_ms": float(match.group(6)), "p99_ms": float(match.group(7)),
                        "status_429": int(match.group(8)),
                    }
                record = parsed.get(level) or {}
                if record.get("n") and record.get("elapsed_ms"):
                    record["qps"] = round(1000.0 * record["n"] / record["elapsed_ms"], 3)
                per_level.append({"level": level, "measurements": len(piece.measurements),
                                  "harness_line": record,
                                  "warnings": piece.warnings, "fatal": piece.fatal})
                if merged is None:
                    merged = piece
                else:
                    merged.measurements.extend(piece.measurements)
                    merged.concurrency.extend(piece.concurrency)
                    merged.warnings.extend(piece.warnings)
                    merged.fatal = merged.fatal or piece.fatal
            result = merged
            document["x1_levels"] = per_level
        else:
            pause_every, pause_seconds = resolve_pacing(scenario, protocol)
            runner = Runner(target=target, fixture=fixture, scenarios=[selected()],
                            rounds=1, warmup=0, samples=samples, metrics=metrics_api,
                            concurrency_requests=50,
                            sample_pause_every=pause_every,
                            sample_pause_seconds=pause_seconds)
            result = runner.run()
        document["timed_seconds"] = round(time.perf_counter() - timed_started, 2)
        # rev12 D10: the frozen b1_pacing schedule becomes observable evidence.  ``blocks`` is
        # derived from the resolved pause cadence (one block per ``pause_every`` samples), so a
        # table miss can never be papered over by a hand-written constant.
        pause_observed = []
        if result is not None:
            pause_observed = [{"after_sample": int(item["after_sample"]),
                               "seconds": float(item["seconds"])}
                              for item in getattr(result, "pauses", [])]
        blocks = (samples // pause_every) if pause_every else 1
        document["pacing"] = {
            "blocks": blocks,
            "block_samples": pause_every if pause_every else samples,
            "block_pause_seconds": pause_seconds,
            "resolved": [pause_every, pause_seconds],
            "timed_seconds": document["timed_seconds"],
            "pause_observed": pause_observed,
        }

        if result is not None:
            harness_run._write_raw(result, leg_dir / "raw.jsonl")
            rows = harness_run.summarize(result, [selected()], fixture)
            concurrency = harness_run.concurrency_summary(result)
            metadata = {"platform_label": "native-local",
                        "py": sys.version.split()[0], "head": leglib.git("rev-parse", "HEAD"),
                        "samples": samples, "warmup": 0, "rounds": 1}
            document["harness"] = {
                "rows": [row.as_record() for row in rows],
                "concurrency": concurrency,
                "warnings": result.warnings, "fatal": result.fatal,
            }
            (leg_dir / "summary.json").write_text(json.dumps(
                {"metadata": metadata, "fixture": fixture.as_record(),
                 "rows": [row.as_record() for row in rows], "concurrency": concurrency,
                 "warnings": result.warnings, "fatal": result.fatal},
                ensure_ascii=False, indent=2) + "\n")
            (leg_dir / "summary.md").write_text(
                harness_run.render_markdown(rows, concurrency, fixture, metadata,
                                            result.warnings, result.fatal))

        # --- byte-shape invariant probe (outside the timed window) ----------
        try:
            probe_client = HranaClient(target, timeout=120.0)
            try:
                document["payload_probe"] = payload_probe(scenario, protocol, target,
                                                          fixture, probe_client)
            finally:
                probe_client.close()
        except Exception as error:  # noqa: BLE001 - recorded, not fatal
            document["payload_probe"] = {"error": "%s: %s" % (type(error).__name__, error)}

        # --- after snapshot --------------------------------------------------
        if harness_scenario == "SOAK.c8":
            time.sleep(1.0)
        else:
            drained = 0
            while drained < 20:
                snap = stack.metrics().get("result") or {}
                if (int(snap.get("session_seats") or 0) == 0
                        and int(snap.get("active_permits") or 0) == 0):
                    break
                drained += 1
                time.sleep(0.25)
        document["metrics_after"] = snapshot(stack)
        document["metrics_after_stage"] = "normal"

        # --- invariants from the harness records -----------------------------
        if result is not None:
            timed = [item for item in result.timed]
            document["samples_timed"] = len(timed)
            statuses = {}
            outcomes = {}
            for item in timed:
                statuses[str(item.status)] = statuses.get(str(item.status), 0) + 1
                outcomes[item.outcome] = outcomes.get(item.outcome, 0) + 1
            document["status_counts"] = statuses
            document["outcome_counts"] = outcomes
            if any(item.status == 429 for item in timed):
                void.append("http_429")
            if any(item.outcome == "expected_limit" for item in timed):
                void.append("quota_rejection")
            if any(item.error_code in ("quota_exceeded", "session_limit",
                                       "concurrency_limit") for item in timed):
                void.append("quota_rejection")
            if any(item.status >= 500 or item.outcome in ("outcome_unknown", "transport_error",
                                                          "http_error", "decode_error")
                   for item in timed):
                fail.append("5xx_or_unknown_or_transport")
            if any(item.error_code == "session_moved" or "session_moved" in (item.detail or "")
                   for item in timed):
                void.append("session_moved")
            if any(item.status == 409 for item in timed):
                void.append("http_409")
            if harness_scenario == "L1.list-20" and any(item.rows != fixture.list_threads
                                                for item in timed):
                void.append("row_count_mismatch")
            # revision 10 (A/E/F): the instrument could not read the platform's reply shape.
            # This is a FAIL of the leg (fail_conditions shape), not a void and never a zero
            # entry count: the sample keeps entry_count_error / mask_error for the checker.
            if result.instrument_fatal:
                fail.append("instrument_shape_error")
                document["instrument_error"] = result.instrument_error
        else:
            soak = document.get("soak") or {}
            summary = soak.get("summary") or {}
            timed_block = summary.get("timed") or {}
            document["samples_timed"] = int(timed_block.get("requests") or 0)
            codes = (timed_block.get("error_codes") or {})
            statuses = {str(k): v for k, v in (timed_block.get("status_counts") or {}).items()}
            document["status_counts"] = statuses
            document["outcome_counts"] = codes
            # The sustained driver populates error_codes with the Hrana error code or a
            # synthetic http_/decode/row_count marker; the R72 collector is not used here.
            if any(int(v) for k, v in statuses.items() if k == "429"):
                void.append("http_429")
            if any("quota" in str(key) for key in codes):
                void.append("quota_rejection")
            if any(str(key).startswith("http_5") for key in codes):
                fail.append("5xx")
            if "outcome_unknown" in codes:
                fail.append("outcome_unknown")
            if int(timed_block.get("failures") or 0):
                fail.append("soak_request_failures")
            if (soak.get("summary") or {}).get("worker_errors"):
                fail.append("soak_worker_errors")
            if soak.get("exit_code") not in (0, None):
                fail.append("soak_driver_exit")
    except Exception as error:  # noqa: BLE001 - keep partial evidence and stop the stack
        document["exception"] = "%s: %s" % (type(error).__name__, error)
        if "seed_failed" not in void and "launch_failed" not in void:
            fail.append("harness_exception")
    finally:
        # rev12 D7: the after-snapshot belongs to the leg's lifecycle, not to the happy path.
        # rev11 took it at the end of ``try``; the eight H1 legs crashed before that point, so
        # ``metrics.json`` was written as ``{"after": null}`` with no ``metrics_after`` key at
        # all.  Take it here, before ``stack.stop()``, and mark the stage: the value is
        # diagnostic only, but G5.3 FAILs on ``stage == "exception"`` regardless of the numbers
        # (a crashed leg never passes the drain gate by "looking drained").
        if "metrics_after" not in document:
            running = stack.process is not None and stack.process.poll() is None
            if running:
                try:
                    document["metrics_after"] = snapshot(stack)
                    document["metrics_after_stage"] = "exception"
                except Exception as error:                     # noqa: BLE001 - reported, never a crash
                    document["metrics_after_stage"] = "exception"
                    document["metrics_after_error"] = "%s: %s" % (type(error).__name__, error)
            else:
                document["metrics_after_stage"] = "exception"
                document["metrics_after_error"] = "stack not running at the exception snapshot"
        document["stop"] = stack.stop()
        document["launcher_stop"] = stack.launcher_stop_record()
        try:
            document["audit_chain"] = leglib.audit_chain(run_dir)
        except Exception as error:  # noqa: BLE001
            document["audit_chain"] = {"error": "%s: %s" % (type(error).__name__, error)}
        document["end_utc"] = leglib.now_utc()
        document["platform_sha256_end"] = leglib.sha256_file(leglib.PLATFORM)
        document["worker_sha256_end"] = leglib.sha256_file(leglib.WORKER_CAND)
        document["platform_sha256_start"] = platform_sha_start
        document["worker_sha256_start"] = worker_sha_start

        stop_ok = (document["stop"].get("exit_code") == 0
                   and document["launcher_stop"].get("outcome") == "clean"
                   and document["launcher_stop"].get("reason") == "terminal_proof_written"
                   and document["launcher_stop"].get("unresolved_operations") is False)
        document["stop_clean"] = stop_ok
        if not stop_ok:
            void.append("launcher_stop_not_clean")
        if document["launcher_stop"].get("hmac_verified") is not True:
            void.append("launcher_stop_unverified")
        chain = document["audit_chain"]
        if not chain.get("head_equals_tail"):
            fail.append("audit_chain_discontinuous")
        if (document["platform_sha256_end"] != platform_sha_start
                or document["worker_sha256_end"] != worker_sha_start):
            void.append("binary_sha_changed")
        if leglib.disk_free_gb() < 8.0:
            document["disk_low_at_end"] = True

        # Both raw anchors are recorded in meta.json as well as in the LEDGER line, so a reader
        # can see that the root raw (the file the checker reads) is the same content as
        # soak/raw.jsonl for the sustained legs and absent (None) elsewhere.
        if "raw_sha256" not in document:
            root_raw = leg_dir / "raw.jsonl"
            document["raw_sha256"] = leglib.sha256_file(root_raw) if root_raw.is_file() else None
        if "soak_raw_sha256" not in document:
            soak_raw = leg_dir / "soak" / "raw.jsonl"
            document["soak_raw_sha256"] = (leglib.sha256_file(soak_raw)
                                           if soak_raw.is_file() else None)
        if document.get("raw_sha256") and document.get("soak_raw_sha256"):
            document["raw_sources_identical"] = (document["raw_sha256"]
                                                 == document["soak_raw_sha256"])
        document["void_reasons"] = sorted(set(void))
        document["fail_reasons"] = sorted(set(fail))
        document["void"] = document["void_reasons"][0] if document["void_reasons"] else None
        if document["void_reasons"]:
            document["status"] = "VOID"
        elif document["fail_reasons"]:
            document["status"] = "FAIL"
        else:
            document["status"] = "OK"

        leglib.write_json(leg_dir / "meta.json", document)
        leglib.write_json(leg_dir / "metrics.json",
                          {"before": document.get("metrics_before"),
                           "after": document.get("metrics_after")})
        (leg_dir / "leg.txt").write_text("\n".join([
            "leg_id: %s" % slug,
            "scenario: %s" % scenario,
            "protocol: %s" % protocol,
            "arm: %s" % arm,
            "round: %d" % arguments.round,
            "start_utc: %s" % started,
            "end_utc: %s" % document["end_utc"],
            "uname_srm: %s" % host["uname_srm"],
            "load_avg: %s" % host["load_avg"],
            "disk_free_gb: %s" % host["disk_free_gb"],
            "memory_free_gib_strict: %s" % host["memory"]["free_gib_strict"],
            "memory_reclaimable_gib_with_inactive: %s"
            % host["memory"]["reclaimable_gib_with_inactive"],
            "platform_sha256_start: %s" % platform_sha_start,
            "platform_sha256_end: %s" % document["platform_sha256_end"],
            "worker_sha256_start: %s" % worker_sha_start,
            "worker_sha256_end: %s" % document["worker_sha256_end"],
            "launcher_sha256: %s" % launcher_sha,
            "fixture_sha256: %s" % fixture_sha,
            "image_digest: native-local (%s)" % host["uname_srm"],
            "quotas: %s" % json.dumps((document.get("fixture") or {}).get("quotas") or {}),
            "arm_env_injected: %s" % json.dumps(leglib.arm_environment(arm)),
            "worker_environ_observed: %s" % json.dumps(
                document.get("worker_environ_observed") or {}),
            "observer_check: %s" % json.dumps(document.get("observer_check") or {}),
            "durability_source: %s"
            % (((document.get("metrics_after") or {}).get("platform") or {}).get("audit")
               or {}).get("durability_source"),
            "samples_timed: %s" % document.get("samples_timed"),
            # rev12 D10: the resolved pacing cadence and the measured pauses live in leg.txt as
            # well as meta.json; G2.15 reads meta.json and G6.19 requires each key exactly once.
            "pacing: %s" % json.dumps(document.get("pacing") or {}, sort_keys=True),
            "port: %d" % arguments.port,
            "run_dir: %s" % run_dir,
            "void: %s" % document["void"],
            "fail_reasons: %s" % document["fail_reasons"],
            "criteria_sha256: %s" % (document["stamp"]["criteria_sha256"]),
            "criteria_commit: %s" % (document["stamp"]["criteria_commit"]),
            "freeze_tree: %s" % (document["stamp"]["freeze_tree"]),
            "protocol_sha256: %s" % (document["stamp"]["protocol_sha256"]),
            "freeze_tag_object: %s" % (document["stamp"]["freeze_tag_object"]),
            "rerun_index: %d" % arguments.rerun_index,
            "status: %s" % document["status"],
            "",
        ]))
    print(json.dumps({"leg": slug, "status": document.get("status"),
                      "samples_timed": document.get("samples_timed"),
                      "void": document.get("void_reasons"),
                      "fail": document.get("fail_reasons"),
                      "stop_clean": document.get("stop_clean")}, ensure_ascii=False))
    return 0 if document.get("status") == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
