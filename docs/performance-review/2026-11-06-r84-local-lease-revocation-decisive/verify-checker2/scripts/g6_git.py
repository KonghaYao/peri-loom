#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G6.10 / G6.11 / G6.12 / G6.13 under a real git history (N-2), arm A excluded.

The frozen rule_8 regex admits ``arm=[CF]`` only, while the frozen F1 scenarios carry an A arm,
so a faithful campaign can never satisfy it (demonstrated separately).  This fixture runs the
same four checks on a campaign without the A arm so the *logic* can be exercised, then breaks
one thing at a time:

  pristine  every rule_8 message correct, committer times inside [end_utc, next start_utc)
  window    one leg commit 3 s BEFORE its end_utc            -> G6.10 must FAIL
  message   one leg commit declares the wrong round          -> G6.11 must FAIL
  ancestry  the declared criteria_commit is an orphan commit -> G6.12 must FAIL
  tag       freeze_tag_object set to a non-existent object   -> G6.13 must be NP, not PASS

Usage: python3 -B g6_git.py <repo> <checker_dir> <out_dir>
"""
import datetime
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, "mkcamp.py")


def epoch(s):
    return int(datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
               .replace(tzinfo=datetime.timezone.utc).timestamp())


def iso(e):
    return datetime.datetime.fromtimestamp(e, datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def sh(args, cwd, extra=None, check=True):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
               GIT_AUTHOR_NAME="v", GIT_AUTHOR_EMAIL="v@e",
               GIT_COMMITTER_NAME="v", GIT_COMMITTER_EMAIL="v@e")
    if extra:
        env.update(extra)
    r = subprocess.run(args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True)
    if check and r.returncode != 0:
        raise SystemExit("failed: %s\n%s" % (" ".join(args), r.stdout))
    return r.stdout.strip()


def commit(cwd, path, text, when, msg):
    full = os.path.join(cwd, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)
    sh(["git", "add", path], cwd)
    sh(["git", "commit", "-m", msg], cwd,
       {"GIT_COMMITTER_DATE": when, "GIT_AUTHOR_DATE": when})
    return sh(["git", "rev-parse", "HEAD"], cwd)


def leg_msg(lid, meta, rnd=None, index=None):
    return ("r84-leg: leg_id=%s scenario=%s arm=%s round=%s index=%s "
            "criteria_sha16=%s freeze=%s"
            % (lid, meta["scenario"], meta["arm"], rnd if rnd is not None else meta["round"],
               index if index is not None else meta["leg_index"],
               "424aded18d4dfd82", "a" * 40))


def build(repo, criteria_commit_override=None, tag=None, break_kind=None):
    if os.path.isdir(repo):
        shutil.rmtree(repo)
    os.makedirs(repo)
    sh(["git", "init", "-q"], repo)
    sh(["git", "config", "commit.gpgsign", "false"], repo)
    freeze = commit(repo, "frozen.txt", "frozen\n", iso(1794180000), "freeze r84 criteria")
    if break_kind == "ancestry":
        # an orphan branch commit that is NOT an ancestor of the campaign HEAD
        base = sh(["git", "rev-parse", "--abbrev-ref", "HEAD"], repo)
        sh(["git", "checkout", "-q", "--orphan", "orphan"], repo)
        sh(["git", "rm", "-rf", ".", "--quiet"], repo, check=False)
        orphan = commit(repo, "orphan.txt", "x\n", iso(1794180010), "orphan freeze")
        sh(["git", "checkout", "-q", base], repo)          # back to the real branch
        print("  orphan", orphan[:12], "on branch", base,
              "ancestor?", sh(["git", "merge-base", "--is-ancestor", orphan, "HEAD"],
                              repo, check=False) == "")
        declared = orphan
    else:
        declared = criteria_commit_override or freeze
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", R84_NO_A="1",
               R84_CRITERIA_COMMIT=declared)
    if tag:
        env["R84_FREEZE_TAG"] = tag
    subprocess.run([sys.executable, "-B", GEN, os.path.join(repo, "camp"), "clean"],
                   env=env, check=True, stdout=subprocess.DEVNULL)
    legs = os.path.join(repo, "camp", "legs")
    rows = [json.loads(l) for l in open(os.path.join(legs, "LEDGER.jsonl"), encoding="utf-8")]
    metas = {}
    for lid in sorted(os.listdir(legs)):
        p = os.path.join(legs, lid, "meta.json")
        if os.path.isfile(p):
            metas[lid] = json.load(open(p, encoding="utf-8"))
    for i, r in enumerate(rows):
        lid = r["leg_id"]
        start, end = epoch(r["start_utc"]), epoch(r["end_utc"])
        nxt = epoch(rows[i + 1]["start_utc"]) if i + 1 < len(rows) else None
        when = end + 5 if nxt is None else min(end + 5, nxt - 1)
        rnd = None
        if break_kind == "window" and i == 5:
            when = end - 3
        if break_kind == "message" and i == 9:
            rnd = 2 if metas[lid]["round"] == 1 else 1
        commit(repo, "legs-log/%s.txt" % lid, "leg\n", iso(when), leg_msg(lid, metas[lid], rnd=rnd))
    last_end = epoch(rows[-1]["end_utc"])
    commit(repo, "campaign-done.txt", "done\n", iso(last_end + 8),
           "r84-campaign: criteria_sha16=424aded18d4dfd82 freeze=%s legs=%d"
           % ("a" * 40, len(rows)))
    return legs


def run(tag, checker_dir, legs, out):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    outp = os.path.join(out, "g6n-%s.json" % tag)
    r = subprocess.run([sys.executable, "-B", os.path.join(checker_dir, "check.py"),
                        "--legs", legs,
                        "--criteria", os.path.join(checker_dir, "..", "criteria.json"),
                        "--r83-root", "/private/tmp/r83-construction/wt", "--json-out", outp],
                       env=env, cwd=checker_dir, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True)
    with open(os.path.join(out, "g6n-%s.log" % tag), "w", encoding="utf-8") as f:
        f.write(r.stdout)
    ids = {}
    for line in r.stdout.splitlines():
        p = line.split()
        if len(p) > 1 and p[1].startswith("G6."):
            ids[p[1]] = (p[0], line)
    return r.returncode, ids


def show(tag, rc, ids):
    print("== %s (exit %d) ==" % (tag, rc))
    for k in ("G6.10", "G6.11", "G6.12", "G6.13"):
        st, line = ids.get(k, ("?", ""))
        print("  %-6s %-11s %s" % (k, st, line[11:150]))


def main():
    repo, checker_dir, out = sys.argv[1:4]
    for tag, kw in (("pristine", {}),
                    ("window", {"break_kind": "window"}),
                    ("message", {"break_kind": "message"}),
                    ("ancestry", {"break_kind": "ancestry"}),
                    ("tag-missing", {"tag": "f" * 40})):
        legs = build(repo, **kw)
        rc, ids = run(tag, checker_dir, legs, out)
        show(tag, rc, ids)


if __name__ == "__main__":
    main()
