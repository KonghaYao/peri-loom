#!/usr/bin/env python3
"""Archive the previous epoch's per-leg run dirs / launcher logs before rev12 measures.

Why this is needed (execution-side prerequisite, not a criteria change):
  * ``legrun.py`` refuses to start when ``RUNS/perf-<slug>`` already exists -- it requires a
    genuinely fresh run dir per leg (brief: "每腿全新卷 + 全新 run dir").
  * The rev11 campaign left all 84 ``RUNS/perf-<slug>`` dirs in place (local mtime
    2026-11-09 18:12-18:46 == UTC 10:12-10:45, exactly rev11's ``start_utc`` window), and its
    84 ``perf/logs/<slug>-launcher.log`` files would be opened with mode "wb" and truncated.
  * Precedent in the same tree: ``runs-prior-epoch-r84-rev8`` and ``runs-prior-epoch-r84-rev9``.

Nothing is deleted: every directory/file is *renamed* into
``runs-prior-epoch-r84-rev11/`` and ``perf/logs-prior-epoch-r84-rev11/``, and each move is
recorded with its size + sha256 (files) in ``archive-receipt.json``.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import shutil

STAGE = pathlib.Path("/private/tmp/r84-stageA-exec")
WT = pathlib.Path("/private/tmp/r84-construction/wt")
REV12 = (WT / "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
         / "rev12")
OUT = WT / ("docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
            "/rev12-run/preflight")
RUNS_PRIOR = STAGE / "runs-prior-epoch-r84-rev11"
LOGS_PRIOR = STAGE / "perf" / "logs-prior-epoch-r84-rev11"


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def plan_slugs() -> list[str]:
    slugs = []
    for line in (REV12 / "legs" / "plan.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        scenario, protocol, arm, rnd, index, _port, _rerun = line.split("|")
        slugs.append("%s-%s-%s-r%s-%s" % (scenario.split(".")[0].lower(), protocol.lower(),
                                          arm.lower(), rnd, index))
    return slugs


def main() -> int:
    slugs = plan_slugs()
    receipt = {"slugs": len(slugs), "runs_prior": str(RUNS_PRIOR), "logs_prior": str(LOGS_PRIOR),
               "run_dirs_moved": [], "logs_moved": [], "absent": [], "refused": []}
    RUNS_PRIOR.mkdir(parents=True, exist_ok=True)
    LOGS_PRIOR.mkdir(parents=True, exist_ok=True)
    for slug in slugs:
        source = STAGE / "runs" / ("perf-" + slug)
        if not source.is_dir():
            receipt["absent"].append(slug)
        else:
            target = RUNS_PRIOR / source.name
            if target.exists():
                receipt["refused"].append({"slug": slug, "reason": "target exists"})
            else:
                listing = sorted(str(child.relative_to(source)) for child in source.iterdir())
                size = sum(path.stat().st_size for path in source.rglob("*") if path.is_file())
                shutil.move(str(source), str(target))
                receipt["run_dirs_moved"].append({"slug": slug, "from": str(source),
                                                  "to": str(target), "entries": len(listing),
                                                  "bytes": size})
        log = STAGE / "perf" / "logs" / ("%s-launcher.log" % slug)
        if log.is_file():
            target = LOGS_PRIOR / log.name
            if target.exists():
                receipt["refused"].append({"slug": slug, "reason": "log target exists"})
            else:
                digest = sha256(log)
                shutil.move(str(log), str(target))
                receipt["logs_moved"].append({"slug": slug, "to": str(target),
                                              "sha256": digest, "bytes": target.stat().st_size})
    receipt["runs_moved"] = len(receipt["run_dirs_moved"])
    receipt["logs_moved_count"] = len(receipt["logs_moved"])
    receipt["ok"] = (not receipt["refused"]
                     and receipt["runs_moved"] + len(receipt["absent"]) == len(slugs))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "archive-receipt.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print(json.dumps({key: receipt[key] for key in
                      ("slugs", "runs_moved", "logs_moved_count", "absent", "refused", "ok")},
                     ensure_ascii=False))
    print(json.dumps({"runs_prior": str(RUNS_PRIOR), "logs_prior": str(LOGS_PRIOR)},
                     ensure_ascii=False))
    return 0 if receipt["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
