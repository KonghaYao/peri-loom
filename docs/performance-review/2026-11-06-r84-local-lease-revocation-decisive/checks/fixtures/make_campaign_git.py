#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the 84-leg synthetic campaign *inside a real git repo* (r84 acceptance fixture).

``make_campaign.py`` writes the data tree; this wrapper adds the git half that G6.10-G6.13 read:

* one commit per leg whose committer time sits inside ``[end_utc, next start_utc)`` and whose
  message is the frozen ``rule_8`` grammar written literally from ``meta.json`` -- so the 8 A-arm
  legs really say ``arm=A``;
* a ``meta.criteria_commit`` pointing at an initial freeze commit (G6.12 ancestry);
* a closing ``r84-campaign:`` commit.

Everything is synthetic: the durations are constants, nothing here is performance evidence.

Usage: python3 -B make_campaign_git.py <out_dir> [criteria_sha256]
Negative control: ``R84_LIE_ARM_LEG=<leg_id>`` writes ``arm=C`` in that leg's message while
``meta.json`` still says ``A`` -- G6.11 must reject it (v7 did not weaken the meta cross-check).
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EVIDENCE_DIR = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import make_campaign  # noqa: E402  (fixture generator only)

GIT = ["git", "-c", "user.name=r84-fixture", "-c", "user.email=r84@example.invalid"]


def run(args, cwd, env=None):
    p = subprocess.run(GIT + args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise SystemExit("git %s failed: %s" % (" ".join(args), p.stderr.decode()))
    return p.stdout.decode().strip()


def iso(epoch):
    return datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def epoch(text):
    return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=datetime.timezone.utc).timestamp()


def commit(cwd, message, when):
    env = dict(os.environ, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    run(["add", "-A"], cwd)
    run(["commit", "-q", "--allow-empty", "-m", message], cwd, env)
    return run(["rev-parse", "HEAD"], cwd)


def criteria_sha256_default():
    with open(os.path.join(EVIDENCE_DIR, "criteria.json"), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main(out, criteria_sha256):
    make_campaign.build(out)
    legs_dir = os.path.join(out, "legs")
    run(["init", "-q"], out)
    # freeze commit: the ancestor every leg names as criteria_commit (G6.12)
    freeze_sha = commit(out, "r84 fixture freeze", "2026-11-09T15:00:00Z")
    rows = [json.loads(line) for line in open(os.path.join(legs_dir, "LEDGER.jsonl"),
                                              encoding="utf-8")]
    for row in rows:
        mp = os.path.join(legs_dir, row["leg_id"], "meta.json")
        meta = json.load(open(mp, encoding="utf-8"))
        meta["criteria_commit"] = freeze_sha
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)
            f.write("\n")
    # rewriting meta.json resets its mtime; G6.5 requires every leg file to be stamped at or after
    # the freeze, so restore the fixture's deterministic stamps (mirrors make_campaign).
    for root, _dirs, files in os.walk(legs_dir):
        for name in files:
            os.utime(os.path.join(root, name), (make_campaign.FREEZE_TS, make_campaign.FREEZE_TS))
    for row in rows:
        meta = json.load(open(os.path.join(legs_dir, row["leg_id"], "meta.json"),
                              encoding="utf-8"))
        arm_in_msg = "C" if os.environ.get("R84_LIE_ARM_LEG") == row["leg_id"] else meta["arm"]
        msg = ("r84-leg: leg_id=%s scenario=%s arm=%s round=%d index=%d "
               "criteria_sha16=%s freeze=%s"
               % (row["leg_id"], meta["scenario"], arm_in_msg, meta["round"],
                  meta["leg_index"], criteria_sha256[:16], freeze_sha))
        commit(out, msg, iso(int(epoch(row["end_utc"])) + 4))   # inside [end, next start)
    commit(out, "r84-campaign: criteria_sha16=%s freeze=%s legs=%d"
           % (criteria_sha256[:16], freeze_sha, len(rows)),
           iso(int(epoch(rows[-1]["end_utc"])) + 30))
    print("git fixture at %s (%d leg commits + campaign, freeze %s)"
          % (out, len(rows), freeze_sha[:12]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else criteria_sha256_default())
