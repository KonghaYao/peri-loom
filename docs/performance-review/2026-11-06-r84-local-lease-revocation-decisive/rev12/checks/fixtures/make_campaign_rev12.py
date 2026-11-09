#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the schema-exact 84-leg dry-run dataset *and* its throw-away git history.

Why this exists: revision 9's fixture was produced by the code under test (``_mk_response``
emitted ``{"pipeline": {"entries": [...]}}``, the very shape the counter mis-read) and its
``meta.json`` put the five stamps at the top level, so the full checker chain had never run
on the producer's real schema.  This generator instead:

  * takes every mask/entry value from the Gate 0-REAL capture (``rev12/gate0/real-bodies``)
    -- never from a fixture of its own making;
  * writes ``leg.txt`` with the five stamps *and* ``meta.stamp`` (both, identical);
  * writes ``raw.jsonl`` with the complete ``Measurement.as_record()`` field set;
  * builds a real git repo: a freeze commit, 84 ``r84-leg:`` commits (one line of LEDGER
    each) and one ``r84-campaign:`` commit, with committer dates inside the frozen windows;
  * declares ``perf-results.json`` from the fixture with the frozen estimators.

The durations are constants (A=10.5 ms, C=F=10.0 ms with a fixed per-sample jitter), so the
six gates are PASS by construction.  This is a *rehearsal of the instrument*: it is not
performance evidence and must never be quoted as one.
"""

from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent                                   # .../rev12
CHECKS = ROOT / "checks"
SCRIPTS = ROOT / "legs" / "scripts"
sys.path.insert(0, str(CHECKS))
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "harness"))
import check as checker                                      # noqa: E402
import aggregate as producer                                 # noqa: E402
import leglib                                                # noqa: E402
from issue28 import runner as harness_runner                 # noqa: E402

#: the dry run is laid out exactly like the package: the LEDGER must be reachable through the
#: real *relative* path from the repository root, otherwise ``G6.17`` is never exercised (the
#: revision-11 dry run put ``legs/`` at the repository root and hid both defects behind it).
ROUND_DIR = "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/rev12"


def measurement_record(**fields):
    """One ``raw.jsonl`` record built from the **real** ``Measurement`` dataclass.

    ``fields`` may only name real dataclass fields; anything else raises ``TypeError`` -- which
    is precisely how the revision-11 dry run would have caught the missing
    ``response_cursor_rows`` field instead of hand-writing it into the fixture.
    """
    return harness_runner.Measurement(**fields).as_record()

PLAN = ROOT / "legs" / "plan.txt"
GATE0 = ROOT / "gate0" / "real-bodies" / "records"
GIT_IDENTITY = ["-c", "user.name=r84-rev12-dryrun", "-c", "user.email=dryrun@example.invalid"]
STAMP_FIELDS = ("criteria_sha256", "criteria_commit", "freeze_tree", "protocol_sha256",
                "freeze_tag_object")

#: the dry-run identity comes from the epoch pins, never from a hard-coded literal
PINS = json.loads((ROOT / "checks" / "check-pins.json").read_text())
FREEZE_EXPECTED = PINS["freeze_identity_expected"]
EPOCH = FREEZE_EXPECTED["epoch"]
REVISION = FREEZE_EXPECTED["revision"]
CRITERIA_VERSION = FREEZE_EXPECTED["criteria_version"]
CRITERIA_REVISION = FREEZE_EXPECTED["criteria_revision"]

#: per-sample jitter, identical for the C and F arms so every ratio is exactly 1.0
JITTER = [0.0, 0.4, -0.4, 0.2, -0.2, 0.1, -0.1, 0.3, -0.3, 0.05]


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def sha256_file(path) -> str:
    return sha256_bytes(pathlib.Path(path).read_bytes())


def git(args, cwd, env=None):
    proc = subprocess.run(["git"] + list(args), cwd=str(cwd), stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env=env)
    return proc.returncode, proc.stdout.decode().strip(), proc.stderr.decode().strip()


def write_json(path, payload):
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def write_jsonl(path, rows):
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(path).write_text("".join(json.dumps(row, ensure_ascii=False,
                                                     separators=(",", ":")) + "\n"
                                          for row in rows))


def load_gate0():
    records = {}
    for path in sorted(GATE0.glob("G0-R*.json")):
        record = json.loads(path.read_text())
        records[record["scenario"] + "|" + record["protocol"]] = record
    return records


def mask_fields(record, count_execute):
    """The mask/entry fields of one timed sample, taken from the real capture."""
    keys = record["mask_span_keys"]
    if count_execute != 1:
        keys = ["query_duration_ms"] * count_execute
    return {
        "mask_spec_id": record["mask_spec_id"],
        "response_masked_sha256": record["masked_sha256"],
        "response_masked_bytes": record["response_bytes"],
        "response_mask_span_count": len(keys),
        "response_mask_span_keys": keys,
        "response_bytes": record["response_bytes"],
    }


def read_plan():
    rows = []
    for line in PLAN.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        scenario, protocol, arm, rnd, index, port, rerun = line.split("|")
        rows.append({"scenario": scenario, "protocol": protocol, "arm": arm,
                     "round": int(rnd), "index": int(index), "port": int(port),
                     "rerun_index": int(rerun),
                     "leg_id": "%s-%s-%s-r%s-%s" % (scenario.split(".")[0].lower(),
                                                    protocol.replace("-pipeline", "")
                                                    .replace("-cursor", "-cursor"),
                                                    arm.lower(), rnd, index)})
    return rows


def leg_kind(scenario):
    if scenario.startswith("X1L"):
        return "concurrency"
    if scenario.startswith("X1S"):
        return "soak"
    if scenario.startswith("W1"):
        return "write"
    if scenario.startswith("H1"):
        return "read-cursor"
    if scenario.startswith("B1"):
        return "batch"
    return "read"


def build_raw_leg(records, plan_row):
    """Pipeline / cursor records for one leg (X1L and X1S have their own shape)."""
    scenario = plan_row["scenario"]
    protocol = plan_row["protocol"]
    key = scenario + "|" + protocol
    kind = leg_kind(scenario)
    # X1L/X1S share the F1 shape exactly ([execute, close], json-pipeline); Gate 0 covers it
    # once (G0-R1) and the X1 extension invariant re-checks the entry counts per sample.
    record = records.get(key) or records["F1.select-1|json-pipeline"]
    counts = record["entry_counts"] or {"execute": 1, "close": 1, "error": 0, "total": 2}
    request_entries = counts["total"]
    rows = []
    if kind == "soak":
        return rows
    if scenario.startswith("X1L"):
        return _x1l_rows(record, counts, request_entries, plan_row)
    samples = {"F1": 125, "L1": 125, "B1": 60, "H1": 20, "W1": 20}[scenario.split(".")[0]]
    base = {"A": 20.0, "C": 10.0, "F": 10.0}[plan_row["arm"]]
    expected_rows = {"F1": 1, "L1": 40, "B1": 20, "H1": 8625, "W1": 0}[scenario.split(".")[0]]
    for sample_index in range(1, samples + 1):
        duration = base + JITTER[(sample_index - 1) % len(JITTER)]
        fields = {
            "scenario": scenario, "protocol": protocol, "kind": kind, "phase": "timed",
            "round_index": plan_row["round"], "sample_index": sample_index,
            "status": 200, "duration_ms": round(duration, 6),
            "ttfb_ms": round(duration * 0.4, 6),
            "request_bytes": 1413 if scenario.startswith("B1") else 102,
            "response_bytes": 300,
            "rows": expected_rows, "rows_read": expected_rows,
            "rows_written": 1 if scenario.startswith("W1") else 0,
            "affected_row_count": 1 if scenario.startswith("W1") else 0,
            "query_ms": round(duration * 0.05, 6),
            "outcome": "ok", "error_code": "", "detail": "",
            "operation": "", "concurrency": 0, "baton_reused": False,
            "connection_reused": True,
            "request_id": "dryrun-%s-%d" % (plan_row["leg_id"], sample_index),
            "baton_out": "" if scenario.startswith("X1") else "b-%d" % sample_index,
            "cleanup_ms": 0.0, "cleanup_error": "",
        }
        if kind == "read-cursor":
            fields.update({
                "request_entries": 2,
                "response_step_count": record["cursor_frames"]["steps"],
                "request_steps": 1,
                "response_cursor_rows": expected_rows,
            })
        else:
            fields.update({
                "request_entries": request_entries,
                "response_execute_entries": counts["execute"],
                "response_close_entries": counts["close"],
                "response_error_entries": counts["error"],
                "response_total_entries": counts["total"],
            })
        mask = mask_fields(record, counts["execute"])
        fields["mask_spec_id"] = mask["mask_spec_id"]
        fields["response_masked_sha256"] = mask["response_masked_sha256"]
        fields["response_masked_bytes"] = mask["response_masked_bytes"]
        fields["response_mask_span_count"] = mask["response_mask_span_count"]
        fields["response_mask_span_keys"] = mask["response_mask_span_keys"]
        if kind == "read-cursor":
            fields["response_mask_span_count"] = len(record["mask_span_keys"])
            fields["response_mask_span_keys"] = record["mask_span_keys"]
        if scenario.startswith("W1") and "last_insert_rowid" not in fields["response_mask_span_keys"]:
            fields["response_mask_span_keys"] = ["last_insert_rowid", "query_duration_ms"]
            fields["response_mask_span_count"] = 2
        rows.append(measurement_record(**fields))
    return rows


def _x1l_rows(record, counts, request_entries, plan_row):
    """200 timed records (4 levels x 50) + the 4 ``concurrency_metrics`` rows (G2.10)."""
    rows = []
    per_level = 50
    for level in (1, 4, 8, 16):
        for offset in range(1, per_level + 1):
            duration = 20.0 + level * 0.5 + JITTER[(offset - 1) % len(JITTER)]
            rows.append({
                "scenario": plan_row["scenario"], "protocol": plan_row["protocol"],
                "kind": "concurrency", "phase": "timed",
                "round_index": plan_row["round"], "sample_index": offset, "status": 200,
                "duration_ms": round(duration, 6), "ttfb_ms": round(duration * 0.4, 6),
                "request_bytes": 102, "rows": 1, "rows_read": 1, "rows_written": 0,
                "affected_row_count": 0, "query_ms": round(duration * 0.05, 6),
                "outcome": "ok", "error_code": "", "detail": "", "operation": "",
                "concurrency": level, "baton_reused": False, "connection_reused": True,
                "request_id": "dryrun-x1l-%d-%d" % (level, offset), "baton_out": "",
                "cleanup_ms": 0.0, "cleanup_error": "",
                "request_entries": request_entries,
                "response_execute_entries": counts["execute"],
                "response_close_entries": counts["close"],
                "response_error_entries": counts["error"],
                "response_total_entries": counts["total"],
                "response_step_count": None, "request_steps": None,
                **mask_fields(record, counts["execute"]),
            })
    for level in (1, 4, 8, 16):
        rows.append({
            "record_type": "concurrency_metrics", "level": level,
            "before": {"active_permits": 0, "session_seats": 0},
            "after": {"active_permits": 0, "session_seats": 0},
            "drained": {"active_permits": 0, "session_seats": 0},
            "drain_ms": 0.0, "requests": per_level,
            "status_counts": {"200": per_level}, "error_codes": {},
            "planned": per_level, "allow_expected_limit": False,
        })
    return rows


def build_soak(plan_row, records):
    """16 blocks x 8 clients x 25 requests = 4000 records, 4 warmup blocks (X1S)."""
    root = pathlib.Path(plan_row["leg_dir"]) / "soak"
    root.mkdir(parents=True, exist_ok=True)
    blocks = []
    rows = []
    block_count = 20
    warmup = 4
    per_client = 25
    for block in range(block_count):
        requests = 0
        wall_ms = 0.0
        for worker in range(8):
            for offset in range(1, per_client + 1):
                duration_ns = 2400000 + JITTER[(offset - 1) % len(JITTER)] * 1000
                requests += 1
                wall_ms += duration_ns / 1_000_000.0
                rows.append({
                    "block": block, "offset": offset, "worker": worker,
                    "duration_ns": int(duration_ns), "bytes": 312, "ok": True,
                    "status": 200,
                })
        blocks.append({
            "block": block, "warmup": block < warmup, "requests": requests,
            "wall_ms": round(wall_ms / 8.0, 6),
            "throughput_qps": round(requests / (wall_ms / 8.0 / 1000.0), 6),
        })
    write_jsonl(root / "raw.jsonl", rows)
    write_json(root / "summary.json", {"blocks": blocks, "worker_errors": 0,
                                       "timed": {"requests": 8 * per_client * (block_count - warmup)}})
    return rows


FROZEN = {name: entry.get("sha256")
          for name, entry in ((((json.loads((ROOT / "freeze.json").read_text()).get("gate0") or {})
                                .get("real_bodies") or {}).get("binaries") or {})).items()}
SCHEDULE = ((json.loads((ROOT / "criteria.json").read_text()).get("performance") or {})
            .get("b1_pacing") or {}).get("schedule") or {}


def dry_pacing(plan_row):
    """The pacing block the real producer writes, derived from the frozen schedule."""
    import legrun as producer_legrun
    pause_every, pause_seconds = producer_legrun.resolve_pacing(plan_row["scenario"],
                                                                plan_row["protocol"])
    if not pause_every:
        samples = {"F1": 125, "L1": 125, "B1": 60, "H1": 20, "W1": 20,
                   "X1L": 50, "X1S": 500}[plan_row["scenario"].split(".")[0]]
        return {"blocks": 1, "block_samples": samples, "block_pause_seconds": 0.0,
                "resolved": [0, 0.0], "pause_observed": []}
    blocks = int(SCHEDULE.get("blocks") or 3)
    return {"blocks": blocks,
            "block_samples": int(pause_every),
            "block_pause_seconds": float(pause_seconds),
            "resolved": [int(pause_every), float(pause_seconds)],
            "pause_observed": [{"after_sample": k * int(pause_every),
                                "seconds": float(pause_seconds)}
                               for k in range(1, blocks)]}


def dry_timed_seconds(plan_row, rows):
    """Wall clock = measured time + the scheduled pauses (so (d) and (e) of G2.15 both hold)."""
    pacing = dry_pacing(plan_row)
    measured = sum(float(row.get("duration_ms") or 0.0) for row in rows) / 1000.0
    pauses = sum(item["seconds"] for item in pacing["pause_observed"])
    return round(measured + pauses, 3)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("out", help="dry-run root (must live under /private/tmp)")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    out = pathlib.Path(args.out)
    if not str(out).startswith("/private/tmp"):
        raise SystemExit("the dry-run root must live under /private/tmp")
    if out.exists():
        if not args.force:
            raise SystemExit("%s exists; pass --force to rebuild" % out)
        shutil.rmtree(out)
    out.mkdir(parents=True)
    legs_dir = out / ROUND_DIR / "legs"
    legs_dir.mkdir(parents=True)
    relative_legs = pathlib.Path(ROUND_DIR) / "legs"

    plan_rows = read_plan()
    if len(plan_rows) != 84:
        raise SystemExit("plan.txt has %d legs" % len(plan_rows))
    # G6.19 compares each leg's preflight port with the frozen plan row; the dry run carries
    # the plan file next to its legs exactly like the package does.
    shutil.copyfile(PLAN, legs_dir / "plan.txt")

    # ---- the dry run judges itself: copy the criteria next to the manifests ------------
    #
    # ``check.py`` resolves every package-relative artefact (``gate0/x1/manifest.json``,
    # ``MANIFEST.sha256``, ``gate0/real-bodies/``) from ``dirname(--criteria)``.  A rehearsal
    # that keeps pointing at the package cannot check its own Gate 0 frame; copying the frozen
    # bytes into the rehearsal tree and passing ``--pins/--thresholds/--delta`` keeps the
    # *evaluation inputs* identical while the *subject* becomes the rehearsal.
    for relative in ("criteria.json", "thresholds.json", "protocol.md", "r84-criteria-rev10.md",
                     "MANIFEST.sha256", "H-decisions.md", "README.md", "adversarial.md",
                     "gate0.md", "EPOCH-TERMINATION-rev10.md", "freeze.json", "freeze.txt",
                     "replay-expectations.json"):
        source = ROOT / relative
        if source.is_file():
            shutil.copyfile(source, out / ROUND_DIR / relative)
    for relative in ("checks", "gate0", "scripts", "design", "legs/_prior-epoch-r84-rev8",
                     "legs/_prior-epoch-r84-rev9", "legs/scripts"):
        source = ROOT / relative
        if source.is_dir():
            shutil.copytree(source, out / ROUND_DIR / relative, dirs_exist_ok=True)
    shutil.copyfile(ROOT / "legs" / "plan.txt", out / ROUND_DIR / "legs" / "plan.txt")
    shutil.copyfile(ROOT / "legs" / "drivers.sha256", out / ROUND_DIR / "legs" / "drivers.sha256")

    # ---- git repo + freeze content commit (F1) ---------------------------------------
    repo = out
    git(["init", "-q"], repo)
    (repo / "dryrun-marker.txt").write_text(
        "r84 rev12 dry-run identity (the macOS default filesystem is case-insensitive, so the\n"
        "marker file must not be named IDENTITY: it would collide with identity/)\n")
    git(["add", "-A"], repo)
    rc, _out, err = git(GIT_IDENTITY + ["commit", "-q", "-m", "freeze: dry-run identity"], repo)
    if rc != 0:
        raise SystemExit("freeze commit failed: %s" % err)
    _rc, freeze_commit, _err = git(["rev-parse", "HEAD"], repo)
    _rc, freeze_tree, _err = git(["rev-parse", "HEAD^{tree}"], repo)
    stamp = {
        "criteria_sha256": sha256_file(ROOT / "criteria.json"),
        "criteria_commit": freeze_commit,
        "freeze_tree": freeze_tree,
        "protocol_sha256": sha256_file(ROOT / "protocol.md"),
        "freeze_tag_object": "absent",
    }
    identity = out / "identity"
    identity.mkdir(exist_ok=True)
    frozen_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    write_json(identity / "freeze.json", {
        "schema_version": "r84-freeze-v2-dryrun",
        "identity_frame": "dryrun",
        "dryrun": True,
        "epoch": EPOCH,
        "criteria_version": CRITERIA_VERSION,
        "criteria_revision": CRITERIA_REVISION,
        "revision": REVISION,
        "freeze_tag_object": "absent",
        "frozen_at_utc": frozen_at,
        "freeze_commit": freeze_commit,
        "package_commit": freeze_commit,
        "frozen_before_any_leg_of_epoch": True,
        "frozen_before_any_r84_leg": False,
        "measurement_legs_at_freeze": 0,
        "measurement_legs_at_freeze_prior_epochs": 47,
        "identity_model": {"freeze_tag_object": "absent"},
        "prior_epoch_archives": [
            {"epoch": archive["epoch"], "legs": archive["legs"],
             **({"incomplete_legs": archive["incomplete_legs"]}
                if archive.get("incomplete_legs") else {}),
             "manifest": archive["manifest"],
             "manifest_sha256": sha256_file(ROOT / archive["manifest"])}
            for archive in FREEZE_EXPECTED["prior_epoch_archives"]
        ],
        "thresholds_lineage": {
            "path": "checks/thresholds.json",
            "sha256": sha256_file(ROOT / "checks/thresholds.json"),
            "lines": len((ROOT / "checks/thresholds.json").read_text().splitlines()),
            "bytes": (ROOT / "checks/thresholds.json").stat().st_size,
            "recorded_criteria_identity": {
                "sha256": "b0ba48200f155296c2f2b6f87c43e71a50ed6d8e8c4135959b10afc74bf5a4b5",
                "lines": 7264, "bytes": 424457},
            "superseded_criteria_identities": [
                {"sha256": "b0ba48200f155296c2f2b6f87c43e71a50ed6d8e8c4135959b10afc74bf5a4b5",
                 "lines": 7264, "bytes": 424457, "label": "r84-v9"},
                {"sha256": "a31caaac7ae7f9c043bb57de1595dd61b9b88945bcb51909c4ce4c6455ab2d56",
                 "lines": 6841, "bytes": 397692, "label": "r84-v8"},
                {"sha256": "424aded18d4dfd82ba57b142d17525c6dc776e6092871276f4c35356d60e75df",
                 "lines": 6841, "bytes": 397691, "label": "r84-v6/v7"},
            ],
        },
        "inputs": {"r83_criteria": {
            "path": "/private/tmp/r83-construction/wt/docs/performance-review/"
                    "2026-11-08-r83-local-lease-revocation-decisive/criteria.json",
            "sha256": "9e88918e137409861d82f34b76c44ce69abea7cec37741b813ff080fb5806af3",
            "lines": 6319, "bytes": 356075}},
        "merged_criteria": {"sha256": sha256_file(ROOT / "criteria.json"),
                            "lines": len((ROOT / "criteria.json").read_text().splitlines()),
                            "bytes": (ROOT / "criteria.json").stat().st_size},
        "identity": {"pins": {"path": "checks/check-pins.json",
                              "sha256": sha256_file(ROOT / "checks/check-pins.json"),
                              "lines": len((ROOT / "checks/check-pins.json").read_text().splitlines()),
                              "bytes": (ROOT / "checks/check-pins.json").stat().st_size},
                     "manifest": {"path": "MANIFEST.sha256"}},
        "note": "throw-away identity for the pre-freeze dry run (G1.0 identity_frame=dryrun)",
    })
    manifest_lines = ["# r84 rev12 dry-run identity manifest (throw-away)",
                      "# every identity file of the pre-freeze rehearsal"]
    for path in sorted(identity.glob("*")):
        if path.name == "MANIFEST.sha256":
            continue
        manifest_lines.append("%s  %s" % (sha256_file(path), path.name))
    (identity / "MANIFEST.sha256").write_text("\n".join(manifest_lines) + "\n")
    freeze_doc = json.loads((identity / "freeze.json").read_text())
    freeze_doc["identity"]["manifest"]["sha256"] = sha256_file(identity / "MANIFEST.sha256")
    write_json(identity / "freeze.json", freeze_doc)
    (identity / "freeze.txt").write_text(
        "r84 rev12 dry-run identity\n\n"
        "# machine block: every name=value line carries exactly one token\n"
        "epoch=%s\n"
        "revision=%d\n"
        "criteria_revision=%d\n"
        "criteria_version=%s\n"
        "frozen_at_utc=%s\n"
        "freeze_commit=%s\n"
        "package_commit=%s\n"
        "identity_model=content_commit+package_commit\n"
        "freeze_tag_object=absent\n"
        "criteria_sha256=%s\n"
        "protocol_sha256=%s\n"
        "frozen_before_any_leg_of_epoch=true\n"
        "frozen_before_any_r84_leg=false\n"
        "measurement_legs_at_freeze=0\n"
        "measurement_legs_at_freeze_prior_epochs=47\n"
        % (EPOCH, REVISION, CRITERIA_REVISION, CRITERIA_VERSION, frozen_at, freeze_commit,
           freeze_commit, stamp["criteria_sha256"], stamp["protocol_sha256"]))

    # ---- legs -------------------------------------------------------------------------
    gate0 = load_gate0()
    base_time = calendar.timegm(time.strptime(frozen_at, "%Y-%m-%dT%H:%M:%SZ")) + 3600
    ledger = []
    for order, plan_row in enumerate(plan_rows):
        leg_id = plan_row["leg_id"]
        leg_dir = legs_dir / leg_id
        leg_dir.mkdir()
        plan_row["leg_dir"] = str(leg_dir)
        start = base_time + order * 10
        end = start + 2
        start_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(start))
        end_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(end))
        rows = build_raw_leg(gate0, plan_row)
        soak_rows = None
        if plan_row["scenario"].startswith("X1S"):
            soak_rows = build_soak(plan_row, gate0)
            write_jsonl(leg_dir / "raw.jsonl", soak_rows)
            rows = soak_rows
        else:
            write_jsonl(leg_dir / "raw.jsonl", rows)
        raw_sha = sha256_file(leg_dir / "raw.jsonl")
        summary_rows = [{"scenario": plan_row["scenario"], "protocol": plan_row["protocol"],
                         "arm": plan_row["arm"], "round": plan_row["round"],
                         "tm10": 10.0, "n_timed": len(rows)}]
        write_json(leg_dir / "summary.json",
                   {"metadata": {"dryrun": True}, "rows": summary_rows})
        write_json(leg_dir / "metrics.json",
                   {"before": {"platform": {"session_seats": 0, "active_permits": 0,
                                            "unknown_held_permits": 0}},
                    "after": {"platform": {"session_seats": 0, "active_permits": 0,
                                           "unknown_held_permits": 0}}})
        with open(leg_dir / "leg.txt", "w", encoding="utf-8") as handle:
            handle.write("leg_id: %s\n" % leg_id)
            handle.write("scenario: %s\nprotocol: %s\narm: %s\nround: %d\n"
                         % (plan_row["scenario"], plan_row["protocol"], plan_row["arm"],
                            plan_row["round"]))
            handle.write("start_utc: %s\nend_utc: %s\n" % (start_utc, end_utc))
            handle.write("platform_sha256_start: %s\nplatform_sha256_end: %s\n"
                         % ("a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560",
                            "a51b572545818b4ec399e7545a378a102dc0f9a96919920383f4f55c23224560"))
            handle.write("worker_sha256_start: %s\nworker_sha256_end: %s\n"
                         % ("b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61",
                            "b6952052ea304e377295bd3024ef049f28b90b6856ed1b2898b41fa0b1429d61"))
            handle.write("launcher_sha256: %s\n" % FROZEN["launcher"])
            handle.write("fixture_sha256: %s\n" % FROZEN["seed_fixture"])
            handle.write("port: %d\nsamples_timed: %d\nstatus: OK\nrerun_index: %d\n"
                         % (plan_row["port"], len(rows), plan_row["rerun_index"]))
            handle.write("pacing: %s\n" % json.dumps(dry_pacing(plan_row), sort_keys=True))
            for field in STAMP_FIELDS:
                handle.write("%s: %s\n" % (field, stamp[field]))
        meta = {
            "pacing": dry_pacing(plan_row),
            "timed_seconds": dry_timed_seconds(plan_row, rows),
            "preflight": {
                "port": plan_row["port"],
                "port_listening_before": False, "run_dir_exists": False,
                "leg_dir_exists": False,
                "platform_sha256": FROZEN["platform"],
                "platform_sha256_frozen": FROZEN["platform"],
                "worker_sha256": FROZEN["worker_candidate"],
                "worker_sha256_frozen": FROZEN["worker_candidate"],
                "fixture_sha256": FROZEN["seed_fixture"],
                "fixture_sha256_frozen": FROZEN["seed_fixture"],
                "launcher_sha256": FROZEN["launcher"],
            },
            "worker_environ_observed": {"ok": True},
            "leg_id": leg_id, "scenario": plan_row["scenario"],
            "protocol": plan_row["protocol"], "arm": plan_row["arm"],
            "round": plan_row["round"], "leg_index": plan_row["index"],
            "rerun_index": plan_row["rerun_index"], "epoch": EPOCH, "kind": "dryrun",
            "start_utc": start_utc, "end_utc": end_utc,
            "stamp": dict(stamp),
            "audit_chain": {"head_equals_tail": True, "sequence_gap_count": 0,
                            "previous_mismatch_count": 0, "records": 1000},
            "launcher_stop": {"outcome": "clean", "reason": "terminal_proof_written",
                              "unresolved_operations": False, "hmac_verified": True},
            "observer_check": {"enabled": [], "clean": True, "observed_switches": {
                "platform": {"PERI_DIAG_DIR": "0", "PERI_NATIVE_GATE_TRACE": "0",
                             "PERI_DURABILITY_OBSERVER": "0"},
                "worker": {"PERI_DIAG_DIR": "0", "PERI_NATIVE_GATE_TRACE": "0",
                           "PERI_DURABILITY_OBSERVER": "0"}},
                "launcher_sql_open_observer": False},
            "metrics": {"before": {"platform": {"session_seats": 0, "active_permits": 0,
                                                "unknown_held_permits": 0}},
                        "after": {"platform": {"session_seats": 0, "active_permits": 0,
                                               "unknown_held_permits": 0}}},
            "payload_probe": {"samples": [
                {"masked_sha256": mask_fields(
                    gate0.get(plan_row["scenario"] + "|" + plan_row["protocol"])
                    or gate0["F1.select-1|json-pipeline"], 1)["response_masked_sha256"],
                 "status": 200, "bytes": 312, "sample": index} for index in range(3)]},
            "status": "OK", "fail_reasons": [], "void_reasons": [],
            "raw_sha256": raw_sha,
            "samples_timed": len(rows),
            "port": plan_row["port"],
        }
        if plan_row["scenario"].startswith("X1S"):
            meta["soak_raw_sha256"] = sha256_file(leg_dir / "soak" / "raw.jsonl")
        if plan_row["scenario"].startswith("X1L"):
            meta["x1_levels"] = [
                {"level": level, "harness_line": {"qps": 100.0, "elapsed_ms": 500.0},
                 "before": {"session_seats": 0}, "after": {"session_seats": 0}}
                for level in (1, 4, 8, 16)]
        write_json(leg_dir / "meta.json", meta)
        # G6.5: everything inside a leg must be newer than the freeze timestamp
        now = time.time()
        for path in sorted(leg_dir.rglob("*")):
            os.utime(path, (now, now))
        ledger.append({"leg_id": leg_id, "scenario": plan_row["scenario"],
                       "arm": plan_row["arm"],
                       "round": plan_row["round"], "index": plan_row["index"],
                       "start_utc": start_utc, "end_utc": end_utc,
                       "raw_sha256": raw_sha,
                       "soak_raw_sha256": meta.get("soak_raw_sha256"),
                       "rerun_index": plan_row["rerun_index"],
                       "void_attempts": [],
                       "commit": None,
                       "raw_equals_soak": (raw_sha is not None
                                           and raw_sha == meta.get("soak_raw_sha256"))})

    # Gate 0-X1 / Gate 0-B1 frames, written by the **same** function the real collectors use
    # (``leglib.write_gate0_frame``), only with ``synthetic=True``.  A dry run without them
    # would hide the fact that the package has no Gate 0 at all.
    for run in ("_gate0-x1-run1", "_gate0-x1-run2"):
        blocks = [{"requests": 200, "wall_ms": 200.0, "warmup": index < 1,
                   "failures": 0} for index in range(5)]
        raw = [{"block": index, "offset": offset, "worker": 0, "duration_ns": 2400000,
                "bytes": 312, "ok": True}
               for index in range(5) for offset in range(1, 41)]
        leglib.write_gate0_frame(legs_dir / run, "x1", True, blocks, port=25110,
                                 run_meta={"warmup_blocks": 1, "block_gap_seconds": 2.0,
                                           "initial_refill_seconds": 0.5,
                                           "calibration": {"requests": 8, "failures": 0},
                                           "concurrency": 8, "raw": raw,
                                           "start_utc": start_utc, "end_utc": end_utc,
                                           "launcher_stop": {"outcome": "clean",
                                                             "reason": "dryrun"},
                                           "audit_chain": {"head_equals_tail": True,
                                                           "sequence_gap_count": 0,
                                                           "previous_mismatch_count": 0},
                                           "quota": "dryrun", "volume": "dryrun"})
    b1_pacing = dry_pacing({"scenario": "B1.batch-20", "protocol": "json-pipeline"})
    b1_pacing["timed_seconds"] = (b1_pacing["blocks"] - 1) * b1_pacing["block_pause_seconds"] + 1.0
    for run in ("_gate0-b1-run1", "_gate0-b1-run2", "_gate0-b1-run3"):
        blocks = [{"requests": 20, "wall_ms": 200.0, "warmup": False, "failures": 0}
                  for _ in range(3)]
        leglib.write_gate0_frame(legs_dir / run, "b1", True, blocks, port=25112,
                                 run_meta={"warmup_blocks": 0, "block_gap_seconds": 2.0,
                                           "initial_refill_seconds": 0.0,
                                           "calibration": {"requests": 60, "failures": 0},
                                           "concurrency": 1, "raw": [],
                                           "start_utc": start_utc, "end_utc": end_utc,
                                           "launcher_stop": {"outcome": "clean",
                                                             "reason": "dryrun"},
                                           "audit_chain": {"head_equals_tail": True,
                                                           "sequence_gap_count": 0,
                                                           "previous_mismatch_count": 0},
                                           "quota": "dryrun", "volume": "dryrun"},
                                 pacing=b1_pacing)
    for scenario, runs in (("x1", ("_gate0-x1-run1", "_gate0-x1-run2")),
                           ("b1", ("_gate0-b1-run1", "_gate0-b1-run2", "_gate0-b1-run3"))):
        manifest = leglib.gate0_manifest([legs_dir / run for run in runs], scenario, True)
        write_json(out / ROUND_DIR / "gate0" / scenario / "manifest.json", manifest)
    # the rehearsal carries its **own** pins: the three files this generator rewrites
    # (the two Gate 0 manifests and the copied replay-expectations.json) are re-derived here,
    # so G1.9 judges the rehearsal instead of reporting the package's identities as drift.
    copied_pins_path = out / ROUND_DIR / "checks" / "check-pins.json"
    if copied_pins_path.is_file():
        copied_pins = json.loads(copied_pins_path.read_text())
        for rel in ("gate0/x1/manifest.json", "gate0/b1/manifest.json",
                    "replay-expectations.json"):
            path = out / ROUND_DIR / rel
            if path.is_file():
                payload = path.read_bytes()
                copied_pins.setdefault("frozen_files", {})[rel] = {
                    "sha256": sha256_bytes(payload),
                    "lines": len(payload.decode("utf-8").splitlines()),
                    "bytes": len(payload)}
        write_json(copied_pins_path, copied_pins)
        # the rehearsal's own freeze.json must pin *that* file, otherwise G1.11 reports the
        # rehearsal identity as broken (it compares the live pins with the freeze's ``identity``
        # block, not with the package's).
        for copied_freeze_path in (out / "identity" / "freeze.json",
                                   out / ROUND_DIR / "freeze.json"):
            if not copied_freeze_path.is_file():
                continue
            copied_freeze = json.loads(copied_freeze_path.read_text())
            pins_bytes = copied_pins_path.read_bytes()
            copied_freeze.setdefault("identity", {})["pins"] = {
                "path": "checks/check-pins.json",
                "sha256": sha256_bytes(pins_bytes),
                "lines": len(pins_bytes.decode("utf-8").splitlines()),
                "bytes": len(pins_bytes)}
            write_json(copied_freeze_path, copied_freeze)

    write_jsonl(legs_dir / "LEDGER.jsonl", ledger)
    # ``perf-results.json`` is produced by the **real** producer (``aggregate.write_documents``),
    # never written by this generator: a hand-written declaration would hide exactly the D2 defect
    # (an arm with no timed sample aborting the document).
    receipt = producer.write_documents(legs_dir=legs_dir, d_root=ROOT)
    write_json(out / ROUND_DIR / "aggregate-receipt.json", receipt)

    # ---- identity commit (F2) then the 84 leg commits and the campaign commit ---------
    git(["add", "-A"], repo)
    rc, _out, err = git(GIT_IDENTITY + ["commit", "-q", "-m",
                                        "freeze: dry-run identity metadata"], repo)
    if rc != 0:
        raise SystemExit("identity commit failed: %s" % err)
    # LEGGER must start empty in the freeze commits: rewrite it after the commit and let the
    # per-leg commits grow it one line at a time.
    ledger_path = legs_dir / "LEDGER.jsonl"
    ledger_path.write_text("")
    git(["add", str(relative_legs / "LEDGER.jsonl")], repo)
    rc, _out, err = git(GIT_IDENTITY + ["commit", "-q", "-m", "freeze: empty LEDGER"], repo)
    if rc != 0:
        raise SystemExit("empty-ledger commit failed: %s" % err)
    for index, row in enumerate(ledger, start=1):
        with open(ledger_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
        message = ("r84-leg: leg_id=%s scenario=%s arm=%s round=%s index=%s "
                   "criteria_sha16=%s freeze=%s"
                   % (row["leg_id"], row["scenario"], row["arm"], row["round"], row["index"],
                      stamp["criteria_sha256"][:16], stamp["criteria_commit"]))
        commit_time = base_time + (index - 1) * 10 + 5
        env = dict(os.environ,
                   GIT_AUTHOR_DATE=time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                 time.gmtime(commit_time)),
                   GIT_COMMITTER_DATE=time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                    time.gmtime(commit_time)))
        git(["add", str(relative_legs / "LEDGER.jsonl")], repo)
        rc, _out, err = git(GIT_IDENTITY + ["commit", "-q", "-m", message], repo, env=env)
        if rc != 0:
            raise SystemExit("leg commit %d failed: %s" % (index, err))
    campaign_time = base_time + len(ledger) * 10 + 5
    env = dict(os.environ,
               GIT_AUTHOR_DATE=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(campaign_time)),
               GIT_COMMITTER_DATE=time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                time.gmtime(campaign_time)))
    git(["add", "-A"], repo)
    rc, _out, err = git(GIT_IDENTITY + ["commit", "-q", "--allow-empty", "-m",
                                        "r84-campaign: criteria_sha16=%s freeze=%s legs=84"
                                        % (stamp["criteria_sha256"][:16],
                                           stamp["criteria_commit"])], repo, env=env)
    if rc != 0:
        raise SystemExit("campaign commit failed: %s" % err)

    # ---- dataset manifest -------------------------------------------------------------
    manifest = []
    for path in sorted(legs_dir.rglob("*")):
        if path.is_dir():
            continue
        manifest.append("%s  %d  %s" % (sha256_file(path), path.stat().st_size,
                                        path.relative_to(out)))
    (out / "dataset-manifest.txt").write_text("\n".join(manifest) + "\n")
    write_json(out / "dryrun.json", {
        "root": str(out), "legs": len(ledger), "freeze_commit": freeze_commit,
        "freeze_tree": freeze_tree, "frozen_at_utc": frozen_at,
        "files": len(manifest), "stamp": stamp,
        "note": "synthetic durations (A=20.0, C=F=10.0 ms); instrument rehearsal only",
    })
    # ---- self-check (N2.5(i)-(v)): the generator validates its own output ---------------
    #
    # A rehearsal that cannot fail is a rehearsal that hides defects: the revision-11 generator
    # hand-wrote a key the producer did not have and put ``legs/`` at the repository root, so
    # both real blockers were structurally invisible.  Every assertion below is a hard exit.
    expectations = json.loads((CHECKS / "dryrun-expectations.json").read_text())
    problems = []
    if len(ledger) != expectations["legs"]:
        problems.append("legs %d != %d" % (len(ledger), expectations["legs"]))
    if len(manifest) < expectations["min_files"]:
        problems.append("files %d < %d" % (len(manifest), expectations["min_files"]))
    per_scenario = {}
    for path in legs_dir.iterdir():
        if not path.is_dir() or path.name.startswith("_") or not (path / "leg.txt").is_file():
            continue                       # scripts/ and the _gate0-* frames are not legs
        scenario = json.loads((path / "meta.json").read_text()).get("scenario")
        per_scenario[scenario] = per_scenario.get(scenario, 0) + 1
    for scenario, want in expectations["legs_per_scenario"].items():
        if want == 0 and scenario not in per_scenario:
            continue
        if per_scenario.get(scenario, 0) != want:
            problems.append("%s: %d legs != %d"
                            % (scenario, per_scenario.get(scenario, 0), want))
    h1 = [path for path in legs_dir.iterdir()
          if path.is_dir() and path.name.startswith("h1-")]
    for path in h1:
        timed = [json.loads(line) for line in (path / "raw.jsonl").read_text().splitlines()
                 if line.strip()]
        if len(timed) != expectations["h1_timed_samples_per_leg"]:
            problems.append("%s: %d timed samples != %d"
                            % (path.name, len(timed),
                               expectations["h1_timed_samples_per_leg"]))
    perf_results = legs_dir / "perf-results.json"
    if not perf_results.is_file():
        problems.append("the producer did not write legs/perf-results.json")
    else:
        document = json.loads(perf_results.read_text())
        if document.get("kind") != "performance-results":
            problems.append("perf-results.kind=%r" % document.get("kind"))
        if document.get("leg_count") != expectations["legs"]:
            problems.append("perf-results.leg_count=%r" % document.get("leg_count"))
    for rel in ("retention.json", "summary.md"):
        if not (legs_dir / rel).is_file():
            problems.append("the producer did not write legs/%s" % rel)
    for path in legs_dir.glob("*/leg.txt"):
        keys = [line.split(":", 1)[0].strip() for line in path.read_text().splitlines()
                if ":" in line]
        if len(keys) != len(set(keys)):
            problems.append("%s: repeated leg.txt key" % path.parent.name)
            break
    if problems:
        raise SystemExit("dry-run self-check failed: %s" % problems[:6])
    print("dry-run built at %s (%d legs, %d files, freeze %s)"
          % (out, len(ledger), len(manifest), freeze_commit[:12]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
