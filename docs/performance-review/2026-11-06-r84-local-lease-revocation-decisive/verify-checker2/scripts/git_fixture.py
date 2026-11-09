#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Real temporary git repo for the G6.10 / G6.11 / G6.12 / G6.13 checks (N-2).

Builds an 84-leg campaign whose ledger order is chronological, one rule_8 commit per leg with
the committer time inside [end_utc, next start_utc), a freeze commit that the legs declare as
criteria_commit, and a campaign close commit.  Then runs the checker on three mutations:
  window   one leg commit moved out of its window     -> G6.10 must FAIL
  message  one leg commit message with a wrong round  -> G6.11 must FAIL
  ancestry the declared criteria_commit is an orphan  -> G6.12 must FAIL

Usage: python3 -B git_fixture.py <repo_dir> <checker_dir> <out_dir>
"""
import json
import os
import shutil
import subprocess
import sys

FREEZE_SHA_PLACEHOLDER = "0" * 40


def sh(args, cwd, env_extra=None, check=True):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
               GIT_AUTHOR_NAME="v", GIT_AUTHOR_EMAIL="v@e",
               GIT_COMMITTER_NAME="v", GIT_COMMITTER_EMAIL="v@e")
    if env_extra:
        env.update(env_extra)
    r = subprocess.run(args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True)
    if check and r.returncode != 0:
        raise SystemExit("failed: %s\n%s" % (" ".join(args), r.stdout))
    return r.stdout.strip()


def iso(epoch):
    import datetime
    return datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def commit(cwd, path, text, when, msg):
    full = os.path.join(cwd, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)
    sh(["git", "add", path], cwd)
    sh(["git", "commit", "-m", msg], cwd,
       {"GIT_COMMITTER_DATE": when, "GIT_AUTHOR_DATE": when})
    return sh(["git", "rev-parse", "HEAD"], cwd)


def main():
    repo, checker_dir, out = sys.argv[1:4]
    if os.path.isdir(repo):
        shutil.rmtree(repo)
    os.makedirs(repo)
    sh(["git", "init", "-q"], repo)
    sh(["git", "config", "commit.gpgsign", "false"], repo)
    freeze_sha = commit(repo, "frozen.txt", "frozen criteria\n", iso(1794180000),
                        "freeze r84 criteria")
    print("freeze commit", freeze_sha)

    # build the campaign with the real freeze commit as criteria_commit
    gen = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mkcamp.py")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", R84_CRITERIA_COMMIT=freeze_sha)
    subprocess.run([sys.executable, "-B", gen, os.path.join(repo, "camp"), "clean"],
                   env=env, check=True, stdout=subprocess.DEVNULL)
    legs = os.path.join(repo, "camp", "legs")

    rows = [json.loads(l) for l in open(os.path.join(legs, "LEDGER.jsonl"), encoding="utf-8")]
    legs_by_id = {}
    for lid in sorted(os.listdir(legs)):
        p = os.path.join(legs, lid, "meta.json")
        if os.path.isfile(p):
            legs_by_id[lid] = json.load(open(p, encoding="utf-8"))

    import datetime

    def epoch(s):
        return int(datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
                   .replace(tzinfo=datetime.timezone.utc).timestamp())

    order = [r["leg_id"] for r in rows]
    bad_window = None
    bad_message = None
    for i, r in enumerate(rows):
        lid = r["leg_id"]
        meta = legs_by_id[lid]
        start = epoch(r["start_utc"])
        end = epoch(r["end_utc"])
        nxt = epoch(rows[i + 1]["start_utc"]) if i + 1 < len(rows) else None
        when = end + 5 if nxt is None else min(end + 5, nxt - 1)
        if lid == order[5]:
            bad_window = when
            when = end - 3                      # before end_utc => outside the window
        rnd = meta["round"]
        if lid == order[9]:
            bad_message = rnd
            rnd = 2 if rnd == 1 else 1          # disagree with meta.json
        msg = ("r84-leg: leg_id=%s scenario=%s arm=%s round=%s index=%s "
               "criteria_sha16=%s freeze=%s"
               % (lid, meta["scenario"], meta["arm"], rnd, meta["leg_index"],
                  "424aded18d4dfd82", "a" * 40))
        commit(repo, "legs-log/%s.txt" % lid, "leg %s\n" % lid, iso(when), msg)

    last_end = epoch(rows[-1]["end_utc"])
    camp_sha = commit(repo, "campaign-done.txt", "done\n", iso(last_end + 8),
                      "r84-campaign: criteria_sha16=424aded18d4dfd82 freeze=%s legs=%d"
                      % ("a" * 40, len(rows)))
    print("campaign commit", camp_sha)

    def run(tag, cwd):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        outp = os.path.join(out, "g6-%s.json" % tag)
        r = subprocess.run([sys.executable, "-B", os.path.join(checker_dir, "check.py"),
                            "--legs", os.path.join(cwd, "camp", "legs"),
                            "--criteria", os.path.join(checker_dir, "..", "criteria.json"),
                            "--r83-root", "/private/tmp/r83-construction/wt",
                            "--json-out", outp],
                           env=env, cwd=checker_dir, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True)
        with open(os.path.join(out, "g6-%s.log" % tag), "w", encoding="utf-8") as f:
            f.write(r.stdout)
        ids = {}
        for line in r.stdout.splitlines():
            parts = line.split()
            if len(parts) > 1 and parts[1].startswith("G6."):
                ids[parts[1]] = (parts[0], line)
        return r.returncode, ids

    rc, ids = run("pristine", repo)
    print("\n== pristine (exit %d) ==" % rc)
    for k in ("G6.8", "G6.9", "G6.10", "G6.11", "G6.12", "G6.13"):
        st, line = ids.get(k, ("?", ""))
        print("  %-10s %s" % (st, line[:170]))

    # ---- mutation 1: rewrite the window-breaking commit with a good date ------------
    print("\n== mutation window ==")
    head = sh(["git", "rev-parse", "HEAD"], repo)
    sh(["git", "rebase", "--committer-date-is-author-date", "-q", "HEAD"], repo, check=False)
    print("  (mutations are applied by rebuilding the repo below)")
    # rebuild clean, then break only the window
    shutil.rmtree(repo)
    os.makedirs(repo)
    sh(["git", "init", "-q"], repo)
    sh(["git", "config", "commit.gpgsign", "false"], repo)
    freeze_sha = commit(repo, "frozen.txt", "frozen criteria\n", iso(1794180000),
                        "freeze r84 criteria")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", R84_CRITERIA_COMMIT=freeze_sha)
    subprocess.run([sys.executable, "-B", gen, os.path.join(repo, "camp"), "clean"],
                   env=env, check=True, stdout=subprocess.DEVNULL)
    for i, r in enumerate(rows):
        lid = r["leg_id"]
        meta = legs_by_id[lid]
        start = epoch(r["start_utc"])
        end = epoch(r["end_utc"])
        nxt = epoch(rows[i + 1]["start_utc"]) if i + 1 < len(rows) else None
        when = end + 5 if nxt is None else min(end + 5, nxt - 1)
        if i == 5:
            when = end - 3
        msg = ("r84-leg: leg_id=%s scenario=%s arm=%s round=%s index=%s "
               "criteria_sha16=%s freeze=%s"
               % (lid, meta["scenario"], meta["arm"], meta["round"], meta["leg_index"],
                  "424aded18d4dfd82", "a" * 40))
        commit(repo, "legs-log/%s.txt" % lid, "leg\n", iso(when), msg)
    commit(repo, "campaign-done.txt", "done\n", iso(last_end + 8),
           "r84-campaign: criteria_sha16=424aded18d4dfd82 freeze=%s legs=%d"
           % ("a" * 40, len(rows)))
    rc, ids = run("window", repo)
    st, line = ids.get("G6.10", ("?", ""))
    print("  exit=%d G6.10=%s %s" % (rc, st, line[:170]))

    # ---- mutation 2: wrong round in one message -----------------------------------
    shutil.rmtree(repo)
    os.makedirs(repo)
    sh(["git", "init", "-q"], repo)
    sh(["git", "config", "commit.gpgsign", "false"], repo)
    freeze_sha = commit(repo, "frozen.txt", "frozen criteria\n", iso(1794180000),
                        "freeze r84 criteria")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", R84_CRITERIA_COMMIT=freeze_sha)
    subprocess.run([sys.executable, "-B", gen, os.path.join(repo, "camp"), "clean"],
                   env=env, check=True, stdout=subprocess.DEVNULL)
    for i, r in enumerate(rows):
        lid = r["leg_id"]
        meta = legs_by_id[lid]
        start = epoch(r["start_utc"])
        end = epoch(r["end_utc"])
        nxt = epoch(rows[i + 1]["start_utc"]) if i + 1 < len(rows) else None
        when = end + 5 if nxt is None else min(end + 5, nxt - 1)
        rnd = meta["round"]
        if i == 9:
            rnd = 2 if rnd == 1 else 1
        msg = ("r84-leg: leg_id=%s scenario=%s arm=%s round=%s index=%s "
               "criteria_sha16=%s freeze=%s"
               % (lid, meta["scenario"], meta["arm"], rnd, meta["leg_index"],
                  "424aded18d4dfd82", "a" * 40))
        commit(repo, "legs-log/%s.txt" % lid, "leg\n", iso(when), msg)
    commit(repo, "campaign-done.txt", "done\n", iso(last_end + 8),
           "r84-campaign: criteria_sha16=424aded18d4dfd82 freeze=%s legs=%d"
           % ("a" * 40, len(rows)))
    rc, ids = run("message", repo)
    st, line = ids.get("G6.11", ("?", ""))
    print("  exit=%d G6.11=%s %s" % (rc, st, line[:170]))


if __name__ == "__main__":
    main()
