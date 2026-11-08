#!/usr/bin/env python3
"""Recompute the complete prose inventory of the revision 5 frozen tree.

The inventory is a total function of the revision 5 frozen bytes: every line of
`protocol.md`, `gate0.md`, `adversarial.md` and `freeze.txt` is split on `[。；]`
and every segment carrying at least one CJK character is recorded, and every
string leaf of `criteria.json` (id-aware paths) is split on `[。；\\n]` the same
way.  Only machine records are excluded:

* lines inside `[R83-SENTENCE-PIN]`, `[R83-PINNED-VALUE]` and
  `[R83-REVISION-*-RECORD]` blocks (owned by C41/C47),
* `<!-- R83-CLAUSE:<ID> BEGIN|END -->` marker lines (owned by C37/C38),
* `freeze.txt` header key=value lines, the revision title, and the
  `sentence|pinned_value|clause|checker|report|<content file>` records
  (owned by C02/C30/C37/C41/C42/C47).

`[R83-CLAUSE:*]` blocks are *not* machine blocks: their content is normative
prose and is part of the inventory (it is additionally pinned by C38 digests).

The output is canonical JSON (``sort_keys=True``, separators ``(",", ":")``)
so that ``sha256`` of the byte string is stable across Python versions.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

BASE_COMMIT = "2477168fe6520d4e5a548c87fb932197c763b59f"
D = "docs/performance-review/2026-11-08-r83-local-lease-revocation-decisive"
DOCS = ["protocol.md", "gate0.md", "adversarial.md", "freeze.txt"]
CJK = re.compile(r"[\u4e00-\u9fff]")
MACHINE_BLOCK = re.compile(
    r"^\[R83-(?:SENTENCE-PIN|PINNED-VALUE|REVISION-[A-Z0-9-]*RECORD) (BEGIN|END)\]$")
CLAUSE_MARKER = re.compile(
    r"^\s*<!--\s*R83-CLAUSE:[A-Z0-9][A-Z0-9-]*\s+(BEGIN|END)\s*-->\s*$")
FREEZE_KV = re.compile(r"^[a-z][a-z0-9_]*=.*$")
FREEZE_TITLE = re.compile(r"^R83 判据冻结清单（revision \d+）$")
FREEZE_RECORD = re.compile(
    r"^(sentence|pinned_value|clause|checker|report|"
    r"criteria\.json|protocol\.md|gate0\.md|adversarial\.md)\s")
SKIP_PREFIXES = ("clauses", "freeze", "freeze_revision",
                 "performance.threshold_manifest")


def norm(text):
    """The inventory normal form: collapse whitespace and strip."""
    return re.sub(r"\s+", " ", text).strip()


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def git_show(repo_root, rev, path):
    out = subprocess.run(["git", "-C", repo_root, "show", f"{rev}:{D}/{path}"],
                         check=True, capture_output=True)
    return out.stdout.decode("utf-8")


def _under(path, prefixes):
    return any(path == p or path.startswith(p + ".") or path.startswith(p + "[")
               for p in prefixes)


def _criteria_leaves(value, path=""):
    if isinstance(value, dict):
        for key in value:
            child = f"{path}.{key}" if path else key
            yield from _criteria_leaves(value[key], child)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            key = item.get("id") if isinstance(item, dict) else None
            child = (f"{path}.{key}" if isinstance(key, str) and key
                     else f"{path}[{index}]")
            yield from _criteria_leaves(item, child)
    elif isinstance(value, str):
        yield path, value


def _md_records(name, doc):
    in_block = False
    for line_no, line in enumerate(doc.split("\n"), 1):
        stripped = line.strip()
        match = MACHINE_BLOCK.match(stripped)
        if match:
            in_block = match.group(1) == "BEGIN"
            continue
        if in_block:
            continue
        if CLAUSE_MARKER.match(line):
            continue
        if name == "freeze.txt":
            if FREEZE_KV.match(line) or FREEZE_TITLE.match(line) or FREEZE_RECORD.match(line):
                continue
        for part in re.split(r"[。；]", line):
            text = norm(part)
            if text and CJK.search(text):
                yield {"scope": "md", "file": name, "line": line_no,
                       "text": text, "sha256": sha256_text(text)}


def _criteria_records(criteria):
    for path, body in _criteria_leaves(criteria):
        if _under(path, SKIP_PREFIXES):
            continue
        for part in re.split(r"[。；\n]", norm(body)):
            text = norm(part)
            if text and CJK.search(text):
                yield {"scope": "criteria", "path": path,
                       "text": text, "sha256": sha256_text(text)}


def build_inventory(repo_root, rev=BASE_COMMIT):
    """Return the sorted record list; a pure function of the frozen bytes."""
    records = []
    for name in DOCS:
        records.extend(_md_records(name, git_show(repo_root, rev, name)))
    criteria = json.loads(git_show(repo_root, rev, "criteria.json"))
    records.extend(_criteria_records(criteria))
    records.sort(key=lambda r: (
        r["scope"], r.get("file") or "", r.get("line") or 0,
        r.get("path") or "", r["sha256"], r["text"]))
    return records


def canonical(records):
    return json.dumps(records, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def summarize(records):
    return {
        "total": len(records),
        "md": sum(1 for r in records if r["scope"] == "md"),
        "criteria": sum(1 for r in records if r["scope"] == "criteria"),
        "digest": hashlib.sha256(canonical(records).encode("utf-8")).hexdigest(),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=os.getcwd())
    parser.add_argument("--rev", default=BASE_COMMIT)
    parser.add_argument("--output", help="write canonical JSON here (else stdout)")
    args = parser.parse_args(argv)
    records = build_inventory(args.repo_root, args.rev)
    body = canonical(records)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(body)
            handle.write("\n")
    else:
        sys.stdout.write(body + "\n")
    summary = summarize(records)
    sys.stderr.write("total={total} md={md} criteria={criteria} digest={digest}\n"
                     .format(**summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
