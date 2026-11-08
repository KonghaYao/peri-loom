#!/usr/bin/env python3
"""R83 revision 6 mechanical checks (C01..C44).

Every PASS is produced by a computed comparison against `git show <REV>:<path>`;
no expected result table is stored here.  `checks.sh` is the only entry point.

Revision 6 is a review-once-then-freeze-bytes model: every revision 5 sentence
must survive verbatim (C39 multiset + C41 sentence/value pins), additions are
closed-world (clause mirrors, pure pointers, revision_6 records or machine
proved exempt_new entries), and load-bearing assertions carry an explicit
polarity (C44).  The checker only proves "no drift from the verified revision 5
baseline"; it does not prove that the baseline prose is semantically right.
"""
import json
import os
import re
import subprocess
import sys

REV = os.environ["REV"]
D = os.environ["D"]
OUT = os.environ.get("OUT", "")
REV3 = "39c7fbca912596f25e798d03413b39908e2040ab"
CAND = "e5607b14"
CAND_PARENT = "5f811433"

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = ["criteria.json", "protocol.md", "gate0.md", "adversarial.md", "freeze.txt"]

REV4 = "d981c0f370019d097a7095a1e4979c95237c28ca"
REV5_BASE = "2477168fe6520d4e5a548c87fb932197c763b59f"
MIRROR_FILES = {"criteria.json", "protocol.md", "gate0.md", "adversarial.md", "freeze.txt"}
CLAUSE_KINDS = {"ordered_steps", "verbatim", "counts", "invariant"}
NEG_MARKERS = ["不", "禁止", "不得", "勿", "无需", "不要", "删除", "已删除", "废止", "不再", "取代", "没有"]
NEG_WINDOW = 40

# C44: a negation marker only counts when it negates the assertion itself.
# Single characters such as 不 false-positive on 不连续 / 不变量, so the
# polarity check uses multi-character markers only.
POLARITY_NEG_MARKERS = ["不是", "并非", "不属于", "不要求", "无需", "不必", "不得视为", "没有"]
POLARITY_TOKENS = {
    "MUST": ["必须", "要求", "恰好", "只在", "仅当"],
    "MUST_NOT": ["不得", "禁止", "不允许", "不是", "不得返回", "不得进入", "不得把",
                 "不得靠", "不得改用", "不得改", "不变"],
    "JUDGMENT_FAIL": ["FAIL", "不是 void"],
    "JUDGMENT_VOID": ["void", "作废重跑", "判据缺陷"],
    "PROCEDURE": ["→", "立即", "随后", "SIGSTOP", "SIGKILL", "revoke", "commands",
                  "mode=revoked", "10 ms"],
}
# C41: the migration ledger is a closed constant.  Revision 6 has none.
MIGRATIONS = []

# C39: closed-world classification of sentences that do not exist in BASE.
C39_SKIP_PREFIXES = ("clauses.", "freeze.", "freeze_revision.", "performance.threshold_manifest")
C39_HISTORY_PREFIXES = ("revision_log.", "revision_3.", "revision_4.", "revision_5.",
                        "revision_6.", "known_gaps.", "scope.", "criteria_defect_fixes.")
C39_POINTER_RE = r"^(见|参见|详见)\s*clause\s+[A-Z0-9][A-Z0-9-]{2,31}[。；]?$"
C39_MACHINE_RE = re.compile(
    r"^(sentence|value|clause|checker|report|criteria\.json|protocol\.md|gate0\.md|adversarial\.md)\s")
C39_MARKER_RE = re.compile(r"<!--\s*R83-CLAUSE:[^>]*?(BEGIN|END)\s*-->|\[R83-CLAUSE:[^\]]*?(BEGIN|END)\]")
C39_CITED = re.compile(r"(R83-CLAUSE:[A-Z0-9][A-Z0-9-]*|条款 [A-Z0-9][A-Z0-9-]{2,31})")

# sha256(EXPECT)[:16] of the 40 revision 5 checks.  C42 recomputes the current
# EXPECT strings and requires its `checker_delta` line to list exactly the IDs
# whose text differs from this table (plus the IDs that do not exist here).
REV5_EXPECT_SHA = {
    "C01": "ec55bd4517960153", "C02": "ebd97111463fbdac", "C03": "e409f216dd3cb28d",
    "C04": "422534ddedfa9321", "C05": "29ec362b569ac67b", "C06": "c9275b0c091c3065",
    "C07": "6b19179d7712978d", "C08": "8566909129de1dde", "C09": "75ad864c53e123a1",
    "C10": "2aa69ddc6eee846e", "C11": "e83a193a70727f31", "C12": "9a3040c76d92b46c",
    "C13": "43b60e5bc7db069f", "C14": "b9c2fd9c1cad7d6e", "C15": "6e5e8733223db6bf",
    "C16": "0d8d97f7bddfe2bd", "C17": "6ff46e7e017d229e", "C18": "fc2a9a5431ecafd9",
    "C19": "6e5ad0c2b2238a0a", "C20": "e9909dfe92feaa3c", "C21": "c260330aee1fc177",
    "C22": "554ee4f0ad6bf43f", "C23": "b0acf20afe4b8a0f", "C24": "1c0bd5ca8f8a51fa",
    "C25": "e9586242aa280a6e", "C26": "549a1342503af699", "C27": "0103a83cffb2d0f8",
    "C28": "4e1b7ec9e84ef0a9", "C29": "c792f695b0051ad3", "C30": "3f8b72e98a577e53",
    "C31": "4743b65a93321f0d", "C32": "ef55e373241412be", "C33": "5719e47ca9053271",
    "C34": "e562644562816328", "C35": "9bb3d84e0eee559e", "C36": "390e0bb685db4013",
    "C37": "1eeacf371776dd24", "C38": "05e4be266748ad4b", "C39": "7698a281f02ae2d5",
    "C40": "5b574e93d1efc6d4",
}
REV5_CHECKER_REGISTERED = 40
CHECKER_FILES = ["check.py", "checks.sh", "README.md"]

CAL_LOCATIONS = [
    ("criteria.calibration.procedure", "criteria.json", "correctness.crash_recovery.items.CR-4.cr4e_construction.calibration.procedure", "full"),
    ("criteria.CP-CR4E.commands", "criteria.json", "correctness.construction_probe.items.CP-CR4E.commands", "full"),
    ("protocol.md §12.4 calibration", "protocol.md", "R83-CLAUSE:CR4E-CAL", "steps"),
    ("adversarial.md §3 calibration", "adversarial.md", "R83-CLAUSE:CR4E-CAL", "steps"),
    ("adversarial.md §7 CP-CR4E", "adversarial.md", "R83-CLAUSE:CR4E-CAL-7", "steps"),
    ("freeze.txt R83-B4 calibration", "freeze.txt", "R83-CLAUSE:CR4E-CAL", "full"),
]
FRM_LOCATIONS = [
    ("criteria.formal.procedure", "criteria.json", "correctness.crash_recovery.items.CR-4.cr4e_construction.formal.procedure", "full"),
    ("criteria.formal.assertions", "criteria.json", "correctness.crash_recovery.items.CR-4.cr4e_construction.formal.assertions", "invariants"),
    ("protocol.md §12.4 formal", "protocol.md", "R83-CLAUSE:CR4E-FRM", "full"),
    ("adversarial.md §3 formal", "adversarial.md", "R83-CLAUSE:CR4E-FRM", "full"),
    ("freeze.txt R83-B4 formal", "freeze.txt", "R83-CLAUSE:CR4E-FRM", "full"),
]
FRM_INVARIANTS = [
    r"Q0\s*==\s*0", r"Qn\s*(?:>=|≥)\s*request_bytes",
    r"t_kill_request\s*<\s*t_cont", r"t_kill_done\s*<\s*t_cont",
    r"t_kill_request\s*[−\-]\s*t_inc\s*≤\s*60\s*ms",
    r"P_kill\s*==\s*P_inc", r"P_inc\s*(?:>=|≥)\s*2", r"t_revoke_reply",
]
FRM_FULL_EXTRA = [r"pass\s*=\s*P_inc\s*\+\s*1", r"t_kill_request\s*[−\-]\s*t_inc\s*≤\s*60\s*ms"]
FRM_FORBIDDEN = [r"errors\s*(?:>=|≥)\s*1", r"elapsed_us", r"200000", r"被杀 pass 的汇总行"]


def _norm(s):
    s = re.sub(r"\s+", " ", s)
    s = s.replace("**", "").replace("`", "")
    return s


def _negated(s, start, end, forward=False):
    lo = max(0, start - NEG_WINDOW)
    j = start - 1
    while j >= lo and s[j] not in "，。；,;\n":
        j -= 1
    back = s[j + 1:start]
    fwd = ""
    if forward:
        hi = min(len(s), end + NEG_WINDOW)
        k = end
        while k < hi and s[k] not in "，。；,;\n":
            k += 1
        fwd = s[end:k]
    w = back + " " + fwd
    return any(n in w for n in NEG_MARKERS)


def _first_pos(s, pattern):
    for m in re.finditer(pattern, s):
        if not _negated(s, m.start(), m.end()):
            return m.start()
    return None


def _forbidden_hits(s, pattern):
    return [m for m in re.finditer(pattern, s) if not _negated(s, m.start(), m.end(), forward=True)]


def _textify(v):
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return " ".join(_textify(x) for x in v)
    if isinstance(v, dict):
        return jstr(v)
    return str(v)


def _block(doc, anchor):
    pat = re.compile(r"<!--\s*" + re.escape(anchor) + r"\s*BEGIN\s*-->\n(.*?)\n[ \t]*<!--\s*" + re.escape(anchor) + r"\s*END\s*-->", re.S)
    m = pat.search(doc)
    if not m:
        m = re.search(r"\[" + re.escape(anchor) + r" BEGIN\]\n(.*?)\n\[" + re.escape(anchor) + r" END\]", doc, re.S)
    return m.group(1) if m else None


def _block_ranges(doc, anchor):
    lines = doc.split("\n")
    start = end = None
    for i, ln in enumerate(lines, 1):
        if re.search(r"(<!--\s*" + re.escape(anchor) + r"\s*BEGIN\s*-->|\[" + re.escape(anchor) + r" BEGIN\])", ln):
            start = i + 1
        elif re.search(r"(<!--\s*" + re.escape(anchor) + r"\s*END\s*-->|\[" + re.escape(anchor) + r" END\])", ln) and start is not None:
            end = i - 1
            break
    return (start, end) if start is not None and end is not None else None


def _mirror_segment(mir, crit, docs):
    if mir["file"] == "criteria.json":
        return _textify(jget(crit, mir["path"]))
    return _block(docs[mir["file"]], mir.get("anchor") or mir.get("path"))


def _clause_items(crit):
    return (crit.get("clauses") or {}).get("items") or []


def _manifest(ft):
    out = {}
    for m in re.finditer(r"^clause ([A-Z0-9][A-Z0-9-]{2,31}) sha256=([0-9a-f]{64}) mirrors=(\d+) files=([a-z0-9.,_-]+)$", ft, re.M):
        out[m.group(1)] = (m.group(2), int(m.group(3)), m.group(4).split(","))
    return out


def parse_g02(assert5):
    t = _norm(assert5)
    claims = []
    for m in re.finditer(r"git diff --name-only 5f811433 e5607b14 -- (prototypes/v1/[A-Za-z0-9_./-]+)", t):
        rest = t[m.end():m.end() + 700]
        cuts = [i for i in (rest.find("；"), rest.find("(a2)"), rest.find("(a3)"), rest.find("(a4)"), rest.find("(b)")) if i >= 0]
        window = rest[: min(cuts)] if cuts else rest
        n = re.search(r"恰好(?:等于)?\s*(\d+)\s*项", window)
        paths = re.findall(r"(prototypes/v1/[A-Za-z0-9_./-]+)", window)
        claims.append({"pathspec": m.group(1), "n": int(n.group(1)) if n else None, "paths": paths})
    return claims


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def show(path, rev=None):
    return git("show", f"{rev or REV}:{path}")


def text(name, rev=None):
    return show(f"{D}/{name}", rev).decode("utf-8")


def jload(name, rev=None):
    return json.loads(show(f"{D}/{name}", rev))


def jget(obj, path):
    cur = obj
    for part in path.split("."):
        m = re.match(r"^([A-Za-z0-9_-]*)\[([^\]]+)\]$", part)
        if m:
            if m.group(1):
                cur = cur[m.group(1)]
            key = m.group(2)
            cur = cur[int(key)] if key.isdigit() else next(x for x in cur if str(x.get("id")) == key)
        elif part.startswith("["):
            key = part[1:-1]
            cur = cur[int(key)] if key.isdigit() else next(x for x in cur if str(x.get("id")) == key)
        elif isinstance(cur, list):
            if part.startswith("[") and part.endswith("]"):
                cur = cur[int(part[1:-1])]
            else:
                cur = next(x for x in cur if str(x.get("id")) == part)
        else:
            cur = cur[part]
    return cur


def jstr(value):
    return json.dumps(value, ensure_ascii=False)


def section(md, start, end_prefixes):
    i = md.index(start)
    j = len(md)
    for p in end_prefixes:
        k = md.find(p, i + len(start))
        if k != -1:
            j = min(j, k)
    return md[i:j]


def sha256_of_bytes(b):
    import hashlib
    return hashlib.sha256(b).hexdigest()


def sorted_lines(out):
    return [x for x in out.decode().split("\n") if x]


# ------------------------------------------------- revision 6 shared helpers
def _norm_md(s):
    return re.sub(r"^- ", "", _norm(s))


def _base_docs():
    return {n: show(f"{D}/{n}", REV5_BASE).decode("utf-8") for n in DOCS}


def _base_criteria():
    return json.loads(show(f"{D}/criteria.json", REV5_BASE))


def _canon(v):
    return json.dumps(v, ensure_ascii=False, sort_keys=True)


def _clean_doc(doc):
    """Drop machine records and R83-CLAUSE markers before sentence segmentation.

    These lines are parsed and pinned by C02/C37/C41/C42; they are not prose and
    must not act as paragraph separators either.
    """
    out = []
    for ln in doc.split("\n"):
        if C39_MACHINE_RE.match(ln):
            continue
        if C39_MARKER_RE.search(ln):
            continue
        out.append(ln)
    return "\n".join(out)


def _md_keep(sentence, tokens):
    """A sentence enters the multiset if it is CJK-rich or carries a pinned token.

    The token rule is a strengthening: a short line such as the CR4E-CLS
    classification carries only six CJK characters but is load-bearing, so it
    must still be compared byte for byte.
    """
    return _cjk_len(sentence) >= 8 or any(t and t in sentence for t in tokens)


def _md_in_ranges(line_no, ranges):
    return any(lo <= line_no <= hi for lo, hi in ranges)


def _md_sentences(doc, tokens=(), ranges=()):
    out = []
    for i, ln in enumerate(doc.split("\n"), 1):
        if C39_MACHINE_RE.match(ln) or C39_MARKER_RE.search(ln):
            continue
        for part in re.split(r"[。；]", ln):
            p = _norm(part)
            if p and (_md_keep(p, tokens) or _md_in_ranges(i, ranges)):
                out.append((p, ln))
    return out


def _md_sentence_lines(doc, tokens=(), ranges=()):
    """[(line_no, sentence)] with 1-based line numbers, markers excluded."""
    out = []
    for i, ln in enumerate(doc.split("\n"), 1):
        if C39_MACHINE_RE.match(ln) or C39_MARKER_RE.search(ln):
            continue
        for part in re.split(r"[。；]", ln):
            p = _norm(part)
            if p and (_md_keep(p, tokens) or _md_in_ranges(i, ranges)):
                out.append((i, p))
    return out


def _criteria_sentences(crit, skip_meta=True):
    """[(path, sentence)] for every string leaf, id-aware paths."""
    out = []
    for path, body in _criteria_leaves(crit):
        if skip_meta and path.startswith(C39_SKIP_PREFIXES):
            continue
        for s in _split_sentences(_norm(body)):
            ns = _norm(s)
            if _cjk_len(ns) >= 8:
                out.append((path, ns))
    return out


def _criteria_mirror_paths(crit):
    paths = []
    for cl in _clause_items(crit):
        for m in cl.get("mirrors") or []:
            if m.get("file") == "criteria.json" and m.get("path"):
                paths.append(m["path"])
    return paths


def _path_under(path, prefixes):
    return any(path == p or path.startswith(p + ".") or path.startswith(p + "[") for p in prefixes)


def _revision_block_ranges(ft):
    """All [R83-REVISION-*RECORD BEGIN/END] ranges except the renamed rev5 one."""
    ranges = []
    lines = ft.split("\n")
    start = None
    for i, ln in enumerate(lines, 1):
        if re.search(r"^\[R83-REVISION-[A-Z0-9-]*RECORD BEGIN\]$", ln.strip()):
            start = i
        elif re.search(r"^\[R83-REVISION-[A-Z0-9-]*RECORD END\]$", ln.strip()) and start is not None:
            ranges.append((start, i))
            start = None
    return ranges


def _paragraph_at(ft, line_no):
    lines = ft.split("\n")
    i = min(max(line_no - 1, 0), len(lines) - 1)
    lo = i
    while lo > 0 and lines[lo - 1].strip():
        lo -= 1
    hi = i
    while hi + 1 < len(lines) and lines[hi + 1].strip():
        hi += 1
    return "\n".join(lines[lo:hi + 1])


def _exempt_entry_ok(crit, entry):
    kind = entry.get("kind")
    ids = set((crit.get("clauses") or {}).get("required_ids") or [])
    sent = entry.get("sentence") or ""
    path = entry.get("path") or ""
    if kind == "pointer":
        m = re.match(C39_POINTER_RE, sent)
        if not m:
            return False
        cid = re.search(r"[A-Z0-9][A-Z0-9-]{2,31}", sent)
        return bool(cid and cid.group(0) in ids)
    if kind == "historical_record":
        if "→" in sent or "⇒" in sent:
            return False
        if not path.startswith(("revision_log.", "revision_3.", "revision_4.", "revision_5.",
                                "revision_6.", "known_gaps.", "scope.")):
            return False
        if path.startswith("revision_6.") and not C39_CITED.search(sent):
            return False
        return True
    if kind == "quoted_defect":
        return path.startswith("criteria_defect_fixes.") and bool(
            re.search(r"(B-\d+|D-\d+|R\d-B\d+)", sent))
    return False


def _pin_eval(crit, docs, base_crit, base_docs):
    """C41 records/values predicate.  Returns a list of human readable failures."""
    bad = []
    cl = crit.get("clauses") or {}
    pins = cl.get("pinned") or []
    pvs = cl.get("pinned_values") or []
    ids = [p.get("id") for p in pins]
    if len(set(ids)) != len(ids):
        bad.append("duplicate pinned ids")
    for p in pins:
        pid = p.get("id", "?")
        sent = p.get("sentence") or ""
        occ = p.get("occurrences")
        if not sent:
            bad.append(f"{pid}: empty sentence")
            continue
        if p.get("sha256") != sha256_of_bytes(_norm(sent).encode()):
            bad.append(f"{pid}: recorded sha256 != normalized sentence")
        src = p.get("source")
        path = p.get("path")
        if src:
            hay_base = _norm(base_docs[src["file"]])
            hay_rev = _norm(_textify(jget(crit, path))) if path else ""
            n_base = hay_base.count(_norm(sent))
            n_rev = hay_rev.count(_norm(sent))
            if n_base != src.get("occurrences"):
                bad.append(f"{pid}: BASE {src['file']} count {n_base} != {src.get('occurrences')}")
            if n_rev != occ:
                bad.append(f"{pid}: REV {path} count {n_rev} != {occ}")
            continue
        if p.get("file") == "criteria.json" and path:
            n_base = _norm(_textify(jget(base_crit, path))).count(_norm(sent))
            n_rev = _norm(_textify(jget(crit, path))).count(_norm(sent))
        else:
            n_base = _norm(base_docs[p["file"]]).count(_norm(sent))
            n_rev = _norm(docs[p["file"]]).count(_norm(sent))
        if n_base != occ:
            bad.append(f"{pid}: BASE count {n_base} != {occ}")
        if n_rev != occ:
            bad.append(f"{pid}: REV count {n_rev} != {occ}")
    for pv in pvs:
        path = pv.get("path", "?")
        try:
            b = jget(base_crit, path)
            r = jget(crit, path)
        except Exception:
            bad.append(f"value {path}: unresolved")
            continue
        ex = pv.get("exclude") or []
        if ex:
            if not isinstance(b, dict) or not isinstance(r, dict):
                bad.append(f"value {path}: exclude on a non-dict")
                continue
            b = {k: v for k, v in b.items() if k not in ex}
            r = {k: v for k, v in r.items() if k not in ex}
        want = sha256_of_bytes(_canon(b).encode())
        if pv.get("sha256") != want:
            bad.append(f"value {path}: recorded sha256 != BASE")
        if sha256_of_bytes(_canon(r).encode()) != want:
            bad.append(f"value {path}: REV differs from BASE")
    return bad


def _sentence_set_eval(crit, docs, base_crit, base_docs):
    """C39 predicate: missing must be empty, every addition must be classified."""
    from collections import Counter
    bad = []
    base_c = Counter(_criteria_sentences(base_crit))
    rev_c = Counter(_criteria_sentences(crit))
    mirror_paths = _criteria_mirror_paths(crit)
    ids = set((crit.get("clauses") or {}).get("required_ids") or [])
    exempt = (crit.get("clauses") or {}).get("exempt_new") or []
    for (path, sent), n in (base_c - rev_c).items():
        if n > 0:
            bad.append(f"missing criteria {path}: {sent[:40]}")
    rev_leaves = {p: _norm(t) for p, t in _criteria_leaves(crit)}
    for (path, sent), n in (rev_c - base_c).items():
        if n <= 0:
            continue
        if _path_under(path, mirror_paths):
            continue
        if path.startswith(C39_HISTORY_PREFIXES) and "→" not in sent and "⇒" not in sent:
            if path.startswith(("revision_6.", "revision_log.revision_6.")):
                record = crit.get("revision_6") if path.startswith("revision_6.") else None
                if record is not None and C39_CITED.search(_canon(record)):
                    continue
            else:
                continue
        if any(e.get("file") == "criteria.json" and e.get("sha256") == sha256_of_bytes(sent.encode())
               and _exempt_entry_ok(crit, e) for e in exempt):
            continue
        bad.append(f"unclassified criteria {path}: {sent[:40]}")
    md_maps = _md_block_line_map(docs, _clause_items(crit))
    base_md_maps = _md_block_line_map(base_docs, _clause_items(crit))
    rec_ranges = _revision_block_ranges(docs["freeze.txt"])
    tokens = [p.get("token") or "" for p in (crit.get("clauses") or {}).get("pinned") or []]
    for name in DOCS:
        if name == "criteria.json":
            continue
        base_ranges = base_md_maps.get(name, [])
        base_sent = Counter(s for s, _ in _md_sentences(base_docs[name], tokens, base_ranges))
        budget = dict(base_sent)
        ranges = md_maps.get(name, [])
        for line_no, sent in _md_sentence_lines(docs[name], tokens, ranges):
            if budget.get(sent, 0) > 0:
                budget[sent] -= 1
                continue
            if any(lo <= line_no <= hi for lo, hi in ranges):
                continue
            if re.match(C39_POINTER_RE, sent):
                m = re.search(r"[A-Z0-9][A-Z0-9-]{2,31}", sent)
                if m and m.group(0) in ids:
                    continue
            if name == "freeze.txt" and any(lo < line_no < hi for lo, hi in rec_ranges):
                para = _paragraph_at(docs[name], line_no)
                if "→" not in sent and "⇒" not in sent and C39_CITED.search(para):
                    continue
            if any(e.get("file") == name and e.get("sha256") == sha256_of_bytes(sent.encode())
                   and _exempt_entry_ok(crit, e) for e in exempt):
                continue
            bad.append(f"unclassified {name}:{line_no}: {sent[:40]}")
        for sent, n in budget.items():
            if n > 0:
                bad.append(f"missing {name}: {sent[:40]}")
    return bad


def _structured_eval(crit, docs):
    bad = []
    for cl in _clause_items(crit):
        specs = cl.get("structured") or []
        for spec in specs:
            sid = f"{cl['id']}/{spec.get('id')}"
            if spec.get("file") == "criteria.json":
                path = spec.get("path", "")
                try:
                    seg = _norm(_textify(jget(crit, path)))
                except Exception:
                    bad.append(f"{sid}: path unresolved {path}")
                    continue
            else:
                seg = _block(docs[spec.get("file", "")], spec.get("anchor", ""))
                if seg is None:
                    bad.append(f"{sid}: block missing")
                    continue
                seg = _norm(seg)
            if spec.get("split"):
                ms = list(re.finditer(spec["extract"], seg))
                if len(ms) != 1:
                    bad.append(f"{sid}: extract matched {len(ms)} times, need 1")
                    continue
                parts = re.split(spec["split"], ms[0].group(1))
                want = spec.get("expect") or []
                if parts != want:
                    bad.append(f"{sid}: tuple {parts} != {want}")
                slot_path = spec.get("expect_slot4_path")
                if slot_path:
                    slot4 = jget(crit, slot_path)
                    if len(parts) != 6 or parts[4] != "<" + slot4 + ">":
                        bad.append(f"{sid}: slot5 {parts[4] if len(parts) > 4 else '?'} != <{slot4}>")
                continue
            ms = list(re.finditer(spec["extract"], seg))
            if not ms:
                bad.append(f"{sid}: extract absent")
                continue
            want = jget(crit, spec["expect_path"]) if spec.get("expect_path") else spec.get("expect")
            for m in ms:
                got = m.group(1) if m.groups() else m.group(0)
                if got != want:
                    bad.append(f"{sid}: {got!r} != {want!r}")
    return bad


def _polarity_negated(sentence, start):
    lo = max(0, start - NEG_WINDOW)
    j = start - 1
    while j >= lo and sentence[j] not in "，。；,;\n：:":
        j -= 1
    back = sentence[j + 1:start]
    return any(m in back for m in POLARITY_NEG_MARKERS)


def _polarity_eval(crit, docs=None):
    bad = []
    cl = crit.get("clauses") or {}
    pol = cl.get("polarity") or {}
    if sorted(pol.get("allowed") or []) != sorted(POLARITY_TOKENS):
        bad.append(f"polarity.allowed={pol.get('allowed')}")
    if pol.get("tokens") != POLARITY_TOKENS:
        bad.append("polarity.tokens != checker constant")
    recs = cl.get("pinned") or []
    by_id = {r.get("id"): r for r in recs}
    for r in recs:
        rid = r.get("id", "?")
        if docs is not None:
            if r.get("source"):
                hay = _norm(docs[r["source"]["file"]])
            elif r.get("file") == "criteria.json" and r.get("path"):
                hay = _norm(_textify(jget(crit, r["path"])))
            else:
                hay = _norm(docs[r["file"]])
            if hay.count(_norm(r.get("sentence") or "")) != r.get("occurrences"):
                bad.append(f"{rid}: sentence is not present in {r.get('file')}")
        polarity = r.get("polarity")
        if polarity not in POLARITY_TOKENS:
            bad.append(f"{rid}: unknown polarity {polarity!r}")
            continue
        tok = r.get("token") or ""
        sent = r.get("sentence") or ""
        if not tok:
            bad.append(f"{rid}: empty token")
            continue
        n = sent.count(tok)
        if n != 1:
            bad.append(f"{rid}: token count {n} != 1")
        if not any(w in tok for w in POLARITY_TOKENS[polarity]):
            bad.append(f"{rid}: token {tok!r} outside {polarity} lexicon")
        if not any(m in tok for m in POLARITY_NEG_MARKERS):
            pos = sent.find(tok)
            if pos >= 0 and _polarity_negated(sent, pos):
                bad.append(f"{rid}: token is negated")
        for pat in r.get("forbidden") or []:
            if re.search(pat, sent):
                bad.append(f"{rid}: forbidden polarity {pat!r}")
        for w in r.get("witnesses") or []:
            o = by_id.get(w)
            if not o:
                bad.append(f"{rid}: witness {w} missing")
                continue
            compat = {polarity, o.get("polarity")}
            if not (polarity == o.get("polarity") or compat == {"MUST_NOT", "JUDGMENT_FAIL"}):
                bad.append(f"{rid}: witness {w} polarity {o.get('polarity')} incompatible")
            if o.get("token") and o["token"] not in (o.get("sentence") or ""):
                bad.append(f"{rid}: witness {w} token absent")
    return bad


def _pointer_eval(crit):
    bad = []
    for e in (crit.get("clauses") or {}).get("exempt_new") or []:
        if not _exempt_entry_ok(crit, e):
            bad.append(f"exempt_new {e.get('kind')} {str(e.get('sentence') or e.get('path'))[:40]}")
    return bad


def _mutate_sentence(doc, sentence, old, new):
    if doc.count(sentence) != 1:
        return None
    i = doc.index(sentence)
    seg = doc[i:i + len(sentence)]
    if seg.count(old) != 1:
        return None
    return doc[:i] + seg.replace(old, new) + doc[i + len(sentence):]


def _mutate_raw(doc, old, new, scope=None):
    """Byte-level mutation used by C43 on the raw (un-normalized) documents."""
    if scope is not None:
        lines = doc.split("\n")
        hits = [i for i, ln in enumerate(lines) if scope in ln]
        if len(hits) != 1 or lines[hits[0]].count(old) != 1:
            return None
        lines[hits[0]] = lines[hits[0]].replace(old, new)
        return "\n".join(lines)
    if doc.count(old) != 1:
        return None
    return doc.replace(old, new)


def _delete_sentence_line(doc, sentence):
    lines = doc.split("\n")
    hits = [i for i, ln in enumerate(lines) if sentence in ln]
    if len(hits) != 1:
        return None
    return "\n".join(lines[:hits[0]] + lines[hits[0] + 1:])


CHECKS = []


def check(cid, expect, fail_meaning):
    def deco(fn):
        CHECKS.append({"id": cid, "expect": expect, "fail_meaning": fail_meaning, "fn": fn})
        return fn
    return deco


# ---------------------------------------------------------------- C01
@check("C01", "criteria.json parses as JSON (exit 0)", "frozen criteria is unparseable; every later check is meaningless")
def c01():
    jload("criteria.json")
    return True, "json.loads(criteria.json) succeeded"


# ---------------------------------------------------------------- C02
@check("C02", "4 content files match freeze.txt sha256/lines/bytes (12/12)", "content changed without re-freezing, or header transcription is wrong")
def c02():
    ft = text("freeze.txt")
    pat = re.compile(r"^(criteria\.json|protocol\.md|gate0\.md|adversarial\.md)\s+sha256=([0-9a-f]{64})\s+lines=(\d+)\s+bytes=(\d+)$", re.M)
    rec = {m.group(1): (m.group(2), int(m.group(3)), int(m.group(4))) for m in pat.finditer(ft)}
    bad = []
    seen = []
    for name in ["criteria.json", "protocol.md", "gate0.md", "adversarial.md"]:
        b = show(f"{D}/{name}")
        got = (sha256_of_bytes(b), b.count(b"\n"), len(b))
        seen.append(f"{name}:{got[0][:12]}/{got[1]}/{got[2]}")
        if name not in rec:
            bad.append(f"{name}: missing in freeze.txt")
        elif rec[name] != got:
            bad.append(f"{name}: freeze={rec[name]} actual={got}")
    return len(bad) == 0, " | ".join(seen) + ("" if not bad else " || MISMATCH: " + "; ".join(bad))



# ---------------------------------------------------------------- C03
@check("C03", "revision=6 and supersedes chain point at rev5 (e6ff51bc / 2477168f / 2026-11-08T11:12:35Z)", "frozen chain does not continue revision 5")
def c03():
    c = jload("criteria.json")
    ft = text("freeze.txt")
    exp_sha = "e6ff51bca5f2131b332652dd866d920f34d3711d52b0f42ae125e128f4ce6497"
    exp_commit = REV5_BASE
    exp_time = "2026-11-08T11:12:35Z"
    bad = []
    for label, obj in [("freeze_revision", c["freeze_revision"]), ("freeze", c["freeze"])]:
        if obj.get("revision") != 6:
            bad.append(f"{label}.revision={obj.get('revision')}")
        if obj.get("supersedes_freeze_sha256") != exp_sha:
            bad.append(f"{label}.supersedes_freeze_sha256")
    fr = c["freeze_revision"]
    if fr.get("supersedes_commit") != exp_commit:
        bad.append("freeze_revision.supersedes_commit")
    if fr.get("supersedes_frozen_at_utc") != exp_time:
        bad.append("freeze_revision.supersedes_frozen_at_utc")
    for token in ["revision=6", f"supersedes_freeze_sha256={exp_sha}", f"supersedes_commit={exp_commit}", f"supersedes_frozen_at_utc={exp_time}"]:
        if token not in ft:
            bad.append(f"freeze.txt missing {token}")
    return len(bad) == 0, "ok" if not bad else "; ".join(bad)



# ---------------------------------------------------------------- C04
@check("C04", "four zero/false declarations present in freeze.txt + criteria.freeze + freeze_revision; only revision 3 may omit construction_probe_started", "frozen after measurements started, or a declaration was dropped")
def c04():
    ft = text("freeze.txt")
    c = jload("criteria.json")
    exp = [("measurement_legs_at_freeze", 0), ("performance_legs_started", False),
           ("gate0_started", False), ("construction_probe_started", False)]
    exempt = {"39c7fbca912596f25e798d03413b39908e2040ab": {"construction_probe_started"}}
    rev = git("rev-parse", REV).decode().strip()
    strict = rev not in exempt
    bad = []
    for k, v in exp:
        lit = "0" if isinstance(v, int) and not isinstance(v, bool) else "false"
        if strict or k not in exempt.get(rev, set()):
            if f"{k}={lit}" not in ft:
                bad.append(f"freeze.txt missing {k}")
            if c["freeze"].get(k) != v:
                bad.append(f"freeze.{k}={c['freeze'].get(k)!r}")
            if c["freeze_revision"].get(k) != v:
                bad.append(f"freeze_revision.{k}={c['freeze_revision'].get(k)!r}")
        else:
            fz = c["freeze"].get(k)
            fr = c["freeze_revision"].get(k, False)
            if fz not in (None, False):
                bad.append(f"freeze.{k}={fz!r} on the exempt revision")
            if fr not in (None, False):
                bad.append(f"freeze_revision.{k}={fr!r} on the exempt revision")
    return len(bad) == 0, f"strict={strict} exempt={sorted(exempt.get(rev, set()))}" + ("" if not bad else " || " + "; ".join(bad))



# ---------------------------------------------------------------- C05
@check("C05", "all 59 performance gates / retention / arms / round rules / sample sizes equal the rev5 baseline, and 58 of them also equal rev4 (soak.pass_function is the single intended wording fix)", "a threshold or sample size was relaxed or rewritten; must go back to the coordinator")
def c05():
    paths = [m["path"] for m in jget(jload("criteria.json"), "performance.threshold_manifest")]
    assert len(paths) == 59 and len(set(paths)) == 59
    a = jload("criteria.json")
    b5 = jload("criteria.json", REV5_BASE)
    b4 = jload("criteria.json", REV4)
    manifest = {m["path"] for m in jget(a, "performance.threshold_manifest")}
    bad = []
    if manifest != set(paths):
        bad.append("threshold_manifest paths != the 59 frozen paths")
    for p in paths:
        va = jget(a, p)
        if va != jget(b5, p):
            bad.append(f"{p}: differs from rev5")
        if p != "performance.gates.soak.pass_function":
            if va != jget(b4, p):
                bad.append(f"{p}: differs from rev4")
        else:
            v = jget(a, p)
            if "审计链不连续（`fail_conditions[1]`）" not in v or "审计链断裂" in v:
                bad.append(f"{p}: soak wording regressed")
    return len(bad) == 0, f"compared {len(paths)} paths against rev5 and rev4 (58); bad={bad}"



# ---------------------------------------------------------------- C06
@check("C06", "every gate rule's decimals equal numeric_authority.gates[*].decimals_in_order; H1 sample statement equals H1_timed_per_leg x legs_per_arm_per_round; sample sizes not reduced", "gate text and numeric authority disagree, or the sample-size statement was reduced")
def c06():
    a = jload("criteria.json")
    c = a
    na = jget(c, "revision_4.numeric_authority")
    g = jget(na, "gates")
    rules = {
        "non_inferiority_latency": jget(c, "performance.gates.non_inferiority_latency.rule"),
        "non_inferiority_h1": jget(c, "performance.gates.non_inferiority_h1.rule"),
        "concurrency_x1": jget(c, "performance.gates.concurrency_x1.rule"),
        "write_w1": jget(c, "performance.gates.write_w1.rule"),
        "retention": jget(c, "performance.retention.require"),
        "soak": jget(c, "performance.gates.soak.rule"),
    }
    bad = []
    for name, rule in rules.items():
        want = [f"{x:.2f}" for x in jget(g, name + ".decimals_in_order")]
        got = re.findall(r"\d+\.\d+", rule)
        if got != want:
            bad.append(f"{name}: {got} != {want}")
    ss = jget(na, "sample_sizes")
    legs = jget(g, "non_inferiority_h1.legs_per_arm_per_round")
    h1 = rules["non_inferiority_h1"]
    m1 = re.search(r"每腿\s*(\d+)\s*个 timed 样本", h1)
    m2 = re.search(r"共\s*(\d+)\s*个样本", h1)
    if not m1 or int(m1.group(1)) != ss["H1_timed_per_leg"]:
        bad.append("H1 per-leg statement")
    if not m2 or int(m2.group(1)) != ss["H1_timed_per_leg"] * legs:
        bad.append("H1 total-sample statement")
    b4 = jload("criteria.json", REV4)
    ss4 = jget(b4, "revision_4.numeric_authority.sample_sizes")
    for k, v in ss.items():
        if isinstance(v, int) and isinstance(ss4.get(k), int) and v < ss4[k]:
            bad.append(f"{k} reduced vs rev4")
    sa = c["performance"]["scenarios"]
    sb = b4["performance"]["scenarios"]
    for x, y in zip(sa, sb):
        if x.get("timed_samples_per_leg") is not None and x["timed_samples_per_leg"] < y["timed_samples_per_leg"]:
            bad.append(f"{x.get('id')}/{x.get('protocol')} timed reduced")
    xa = next(s for s in sa if s.get("id") == "X1.concurrency")
    xb = next(s for s in sb if s.get("id") == "X1.concurrency")
    if xa.get("requests_per_level") != 50 or xa["requests_per_level"] < xb["requests_per_level"]:
        bad.append("X1.requests_per_level")
    qa = next(s for s in sa if s.get("id") == "SOAK.c8")
    qb = next(s for s in sb if s.get("id") == "SOAK.c8")
    if qa.get("requests_per_leg") != 500 or qa.get("warmup_requests_per_client") != 100:
        bad.append("SOAK counts")
    if qa["requests_per_leg"] < qb["requests_per_leg"]:
        bad.append("SOAK reduced")
    return len(bad) == 0, f"6 gate rules + sample statements compared; bad={bad}"



# ---------------------------------------------------------------- C07/C08/C09/C10
def diff_names(*extra):
    return git("diff", "--name-only", CAND_PARENT, CAND, *extra).decode("utf-8").split("\n")


def sorted_names(*extra):
    return sorted([x for x in diff_names(*extra) if x], key=lambda s: s.encode())


@check("C07", "G0-2(a1): exactly one `-- prototypes/v1/src` claim, its count and path set equal git and numeric_authority.g0_2_diff_allowlist.src_6; no 4th pathspec", "pathspec and declared set still disagree (rev3 permanent FAIL)")
def c07():
    c = jload("criteria.json")
    assert5 = jget(c, "correctness.gate0.gates.G0-2.assert")[5]
    claims = parse_g02(assert5)
    src = [x for x in claims if x["pathspec"] == "prototypes/v1/src"]
    got = sorted_names("--", "prototypes/v1/src")
    allow = sorted(jget(c, "revision_4.numeric_authority.g0_2_diff_allowlist.src_6"), key=lambda s: s.encode())
    bad = []
    if len(src) != 1:
        bad.append(f"src claims={len(src)}")
    else:
        cl = src[0]
        if cl["n"] != len(cl["paths"]):
            bad.append(f"declared count {cl['n']} != listed {len(cl['paths'])}")
        if cl["n"] != len(got) or sorted(cl["paths"], key=lambda s: s.encode()) != got:
            bad.append(f"declared paths != git ({len(cl['paths'])} vs {len(got)})")
    if got != allow:
        bad.append("git(src) != numeric_authority.src_6")
    if len(set(x["pathspec"] for x in claims)) != 3 or len(claims) != 3:
        bad.append(f"pathspec set={sorted(set(x['pathspec'] for x in claims))} claims={len(claims)}")
    return len(bad) == 0, f"claims={[(x['pathspec'], x['n'], len(x['paths'])) for x in claims]} bad={bad}"


@check("C08", "G0-2(a2): exactly one `-- prototypes/v1/tests` claim, count/paths equal git == tests_3; missing section is a failure", "integration tests are mixed into the src set, or the (a2) section was dropped")
def c08():
    c = jload("criteria.json")
    assert5 = jget(c, "correctness.gate0.gates.G0-2.assert")[5]
    claims = parse_g02(assert5)
    mine = [x for x in claims if x["pathspec"] == "prototypes/v1/tests"]
    got = sorted_names("--", "prototypes/v1/tests")
    want = sorted(jget(c, "revision_4.numeric_authority.g0_2_diff_allowlist.tests_3"), key=lambda s: s.encode())
    bad = []
    if len(mine) != 1:
        bad.append(f"tests claims={len(mine)}")
    else:
        cl = mine[0]
        if cl["n"] != len(cl["paths"]) or cl["n"] != len(got) or sorted(cl["paths"], key=lambda s: s.encode()) != got:
            bad.append("declared != git")
    if got != want:
        bad.append("git(tests) != tests_3")
    return len(bad) == 0, f"git={len(got)} bad={bad}"


@check("C09", "G0-2(a3): exactly one `-- prototypes/v1/platform` claim, count/paths equal git == platform_3; missing section is a failure", "platform allowlist is incomplete, or the (a3) section was dropped")
def c09():
    c = jload("criteria.json")
    assert5 = jget(c, "correctness.gate0.gates.G0-2.assert")[5]
    claims = parse_g02(assert5)
    mine = [x for x in claims if x["pathspec"] == "prototypes/v1/platform"]
    got = sorted_names("--", "prototypes/v1/platform")
    want = sorted(jget(c, "revision_4.numeric_authority.g0_2_diff_allowlist.platform_3"), key=lambda s: s.encode())
    bad = []
    if len(mine) != 1:
        bad.append(f"platform claims={len(mine)}")
    else:
        cl = mine[0]
        if cl["n"] != len(cl["paths"]) or cl["n"] != len(got) or sorted(cl["paths"], key=lambda s: s.encode()) != got:
            bad.append("declared != git")
    if got != want:
        bad.append("git(platform) != platform_3")
    return len(bad) == 0, f"git={len(got)} bad={bad}"


@check("C10", "G0-2(a4): whole-repo diff == 12 == src6 ∪ tests3 ∪ platform3, the text declares 12 and names no 13th", "an undeclared production change is present, or the (a4) union statement was dropped")
def c10():
    c = jload("criteria.json")
    assert5 = jget(c, "correctness.gate0.gates.G0-2.assert")[5]
    core = assert5.find("(a4)")
    bad = []
    if core < 0:
        bad.append("no (a4) section")
    else:
        window = assert5[core:core + 400]
        if not re.search(r"12\s*项", window):
            bad.append("(a4) does not declare 12 items")
        if "13" not in window:
            bad.append("(a4) does not forbid a 13th item")
    got = sorted_names()
    na = jget(c, "revision_4.numeric_authority.g0_2_diff_allowlist")
    union = sorted(set(na["src_6"]) | set(na["tests_3"]) | set(na["platform_3"]), key=lambda s: s.encode())
    if len(got) != 12:
        bad.append(f"git all={len(got)}")
    if got != union:
        bad.append("git all != declared union")
    return len(bad) == 0, f"git={len(got)} bad={bad}"


# ---------------------------------------------------------------- C11
@check("C11", "provider.rs has exactly 2 hunks (+3/-1 and +25/0, total +28/-1); text says 125-149 and 28 plus lines, not 132-150", "line range or plus-line placement still disagrees with the real diff")
def c11():
    diff = git("diff", "-U0", CAND_PARENT, CAND, "--", "prototypes/v1/src/authority_rpc/provider.rs").decode()
    hunks = []
    cur = None
    for ln in diff.split("\n"):
        if ln.startswith("@@"):
            cur = {"header": ln.split("@@")[1].strip(), "plus": 0, "minus": 0}
            hunks.append(cur)
        elif cur is not None:
            if ln.startswith("+") and not ln.startswith("+++"):
                cur["plus"] += 1
            elif ln.startswith("-") and not ln.startswith("---"):
                cur["minus"] += 1
    exp = [{"header": "-4 +4,3", "plus": 3, "minus": 1},
           {"header": "-122,0 +125,25", "plus": 25, "minus": 0}]
    c = jload("criteria.json")
    text5 = jget(c, "correctness.gate0.gates.G0-2.assert")[5]
    na = jget(c, "revision_4.numeric_authority.g0_2_provider_hunks")
    bad = []
    if hunks != exp:
        bad.append(f"hunks={hunks}")
    if na.get("total") != {"plus": 28, "minus": 1}:
        bad.append(f"numeric total={na.get('total')}")
    if [h.get("plus") for h in na.get("hunks", [])] != [3, 25]:
        bad.append("numeric hunks plus counts")
    for token in ["125–149", "28 条 `+`", "3 条 `+`", "25 条 `+`"]:
        if token not in text5:
            bad.append(f"text missing {token}")
    if "132-150" in text5:
        bad.append("text still says 132-150")
    if "每一条 `+` 行都落在新增的 `fn database_state`" in text5:
        bad.append("text still claims every plus line is inside the fn")
    return len(bad) == 0, f"hunks={hunks} bad={bad}"


# ---------------------------------------------------------------- C12
@check("C12", "diff --stat for ownership/provider.rs, ownership/context.rs, src/session is empty", "local validation switch or lease_window was modified")
def c12():
    out = git("diff", "--stat", CAND_PARENT, CAND, "--", "prototypes/v1/src/ownership/provider.rs",
              "prototypes/v1/src/ownership/context.rs", "prototypes/v1/src/session").decode()
    return out.strip() == "", f"lines={len(out.strip().splitlines())}"


# ---------------------------------------------------------------- C13
@check("C13", "no detail.command anywhere in the scoped fields/docs; G0-2 counting premise has dropped==0", "sink field name is not addressable (events are flattened)")
def c13():
    c = jload("criteria.json")
    scoped = [
        ("G0-2.assert[0..2]", jstr(jget(c, "correctness.gate0.gates.G0-2.assert")[:3])),
        ("cr4e_construction", jstr(jget(c, "correctness.crash_recovery.items.CR-4.cr4e_construction"))),
        ("FIX-3", jstr(jget(c, "criteria_defect_fixes.FIX-3"))),
        ("KG-3.fact", jget(c, "known_gaps.KG-3.fact")),
        ("gate0.md", text("gate0.md")),
        ("adversarial.md", text("adversarial.md")),
        ("protocol.md", text("protocol.md")),
    ]
    bad = [name for name, body in scoped if "detail.command" in body]
    a0 = jget(c, "correctness.gate0.gates.G0-2.assert")[0]
    if "dropped == 0" not in a0:
        bad.append("G0-2.assert[0] lacks dropped == 0")
    if 'event == "authority_rpc_link"' not in a0:
        bad.append("G0-2.assert[0] lacks the event filter")
    return len(bad) == 0, f"scanned {len(scoped)} scopes; bad={bad}"


# ---------------------------------------------------------------- C14
@check("C14", "G0-1 formula and substituted values exact; live text has [21, 38] and no un-negated 39/ceil/+1", "interval math is self-contradictory again")
def c14():
    c = jload("criteria.json")
    g = jget(c, "correctness.gate0.gates.G0-1")
    im = g["interval_math"]
    na = jget(c, "revision_4.numeric_authority.g0_1")
    bad = []
    exp = {"W_ms": 30000, "I_ms": 1000, "n_lo_theory": 27, "n_hi_theory": 38, "assert_range": [21, 38]}
    if na.get("substituted") != exp:
        bad.append(f"numeric substituted={na.get('substituted')}")
    for token in ["floor(W / (I + tick))", "1 + floor(W / (0.8 × I))", "[floor(0.8 × n_lo_theory), n_hi_theory]"]:
        if token not in jstr(im):
            bad.append(f"interval_math missing {token}")
    sub = im["substituted"]
    for token in ["=27", "=38", "[floor(0.8×27)=21, 38]"]:
        if token not in sub:
            bad.append(f"substituted text missing {token}")
    gate0 = text("gate0.md")
    g1 = section(gate0, "## G0-1", ["\n## "])
    g1 = " ".join(ln for ln in g1.split("\n") if ("n_lo_theory" in ln) or ("n_hi_theory" in ln) or ("[21, 38]" in ln))
    live = g["assert"][0] + " " + sub + " " + g1
    if "[21, 38]" not in live:
        bad.append("live text lacks [21, 38]")
    for token in ["39", "ceil(", "+1"]:
        for clause in re.split(r"[。；\n]", live):
            if token in clause:
                if not any(neg in clause for neg in ["不带", "不出现", "不是", "不再", "不得", "没有"]):
                    bad.append(f"live text has un-negated {token!r}")
    return len(bad) == 0, f"bad={bad}"


# ---------------------------------------------------------------- C15
@check("C15", "AM-5: two independent readings, conjunction formula, no 互斥, no un-negated 'must both appear'", "judgement collapses back to conjunction or keeps contradictory wording")
def c15():
    c = jload("criteria.json")
    two = jget(c, "correctness.adversarial.items.AM-5.expiry_marker_note.two_readings")
    adv = section(text("adversarial.md"), "### AM-5", ["\n### ", "\n## "])
    bad = []
    for name, body in [("criteria", two), ("adversarial", adv)]:
        if "count(NATIVE_LEASE_EXPIRED) ≥ 1" not in body:
            bad.append(f"{name}: missing count(NATIVE_LEASE_EXPIRED) >= 1")
        if ("count(event=lease_revalidation outcome=revoked) = 0" not in body) and ("count(outcome=revoked) = 0" not in body):
            bad.append(f"{name}: missing revoked==0 counting form")
        if "互斥" in body:
            bad.append(f"{name}: still says 互斥")
        for phrase in ["两者都必须出现", "两条都要出现", "必须同时出现"]:
            for clause in re.split(r"[。；\n]", body):
                if phrase in clause:
                    if not any(neg in clause for neg in ["不得", "禁止", "不是"]):
                        bad.append(f"{name}: un-negated {phrase}")
        if "不得" not in body:
            bad.append(f"{name}: missing the negative instruction")
    return len(bad) == 0, f"bad={bad}"


# ---------------------------------------------------------------- C16
@check("C16", "AM-12 fail_if/pass_function/adversarial FAIL all allow the __go_buildinfo fallback; how uses git archive only", "fallback can never be used, so any buildinfo difference is a FAIL")
def c16():
    c = jload("criteria.json")
    am = jget(c, "correctness.adversarial.items.AM-12")
    fail3 = am["fail_if"][3]
    pf = am["pass_function"]
    how = am["binary_identity_note"]["how"]
    adv = section(text("adversarial.md"), "### AM-12", ["\n### ", "\n## "])
    bad = []
    if not ("sha256 不等" in fail3 and "未按" in fail3 and "fallback" in fail3):
        bad.append("fail_if[3] lacks the fallback exception")
    if not ("fallback" in pf and "或" in pf):
        bad.append("pass_function lacks the OR-branch")
    if not ("fallback" in adv and "先按" in adv):
        bad.append("adversarial FAIL line lacks fallback attribution")
    if "git archive" not in how:
        bad.append("how does not use git archive")
    if "git worktree add" in how:
        for clause in re.split(r"[。；\n]", how):
            if "git worktree add" in clause:
                if not any(neg in clause for neg in ["禁止", "不得", "不是"]):
                    bad.append("how still allows git worktree add")
    return len(bad) == 0, f"bad={bad}"



# ---------------------------------------------------------------- C17
@check("C17", "void_conditions has exactly 9 items and none mentions the audit chain or 5xx; fail_conditions[0]=5xx/unknown classes, [1]=audit chain, both FAIL not void; 429 is void[1]; retest_rule/SC-28 reference both", "fail-open path still lets a 5xx or a broken audit chain be rerun as void")
def c17():
    c = jload("criteria.json")
    vc = jget(c, "performance.void_conditions")
    fc = jget(c, "performance.fail_conditions")
    rr = jget(c, "performance.verdict_rules.retest_rule")
    sc28 = jget(c, "self_consistency.checked.SC-28.ruling")
    so = jget(c, "performance.gates.soak.pass_function")
    bad = []
    if len(vc) != 9:
        bad.append(f"void len={len(vc)}")
    for i, item in enumerate(vc):
        for token in ["outcome_unknown", "502", "503", "audit_unavailable", "审计链"]:
            if token in item:
                bad.append(f"void[{i}] mentions {token}")
    if "session_moved" not in vc[0]:
        bad.append("void[0] is not session_moved")
    if "429" not in vc[1]:
        bad.append("void[1] is not the 429 item")
    if len(fc) != 2:
        bad.append(f"fail len={len(fc)}")
    f0 = fc[0] if fc else ""
    f1 = fc[1] if len(fc) > 1 else ""
    for token in ["outcome_unknown", "502", "503", "audit_unavailable", "FAIL", "不是 void"]:
        if token not in f0:
            bad.append(f"fail_conditions[0] missing {token}")
    for token in ["审计链", "FAIL", "不是 void"]:
        if token not in f1:
            bad.append(f"fail_conditions[1] missing {token}")
    if "void_conditions[1]" not in rr or "fail_conditions[1]" not in rr:
        bad.append("retest_rule does not reference void_conditions[1] and fail_conditions[1]")
    for token in ["void_conditions[1]", "fail_conditions[0..1]", "审计链"]:
        if token not in sc28:
            bad.append(f"SC-28 missing {token}")
    if "审计链不连续" not in so:
        bad.append("gates.soak.pass_function does not name the audit chain")
    if "审计链不连续" not in jstr(jget(c, "revision_4.numeric_authority.soak.fail_on")):
        bad.append("numeric_authority.soak.fail_on does not name the audit chain")
    return len(bad) == 0, f"bad={bad}"



# ---------------------------------------------------------------- C18
@check("C18", "CR-4e calibration and formal invariants hold in each of 6 + 5 locations independently (no cross-file concatenation)", "the construction still demands two mutually exclusive follow-up actions, or one location drifted")
def c18():
    c = jload("criteria.json")
    docs = {n: text(n) for n in DOCS}
    cal = (c.get("clauses") or {}).get("items") or []
    cal_cl = next((x for x in cal if x["id"] == "CR4E-CAL"), None)
    frm_cl = next((x for x in cal if x["id"] == "CR4E-FRM"), None)
    if cal_cl is None or frm_cl is None:
        return False, "clauses CR4E-CAL / CR4E-FRM missing (revision < 5 tree)"
    bad = []

    def seg(kind, path, form):
        return _mirror_segment({"file": kind, "path": path}, c, docs)

    for name, fname, key, form in CAL_LOCATIONS:
        body = seg(fname, key, form)
        if body is None:
            bad.append(f"{name}: block/value missing")
            continue
        s = _norm(body)
        last = -1
        for st in cal_cl["steps"]:
            p = _first_pos(s, st)
            if p is None:
                bad.append(f"{name}: calibration step missing {st!r}")
                break
            if p <= last:
                bad.append(f"{name}: calibration step out of order {st!r}")
                break
            last = p
        for f in cal_cl.get("forbidden", []):
            if _forbidden_hits(s, f):
                bad.append(f"{name}: calibration forbidden {f!r}")
        if form == "full":
            for a, b in [("5 s", "增量"), ("3 s", "汇总行"), ("10 s", "恢复|errors == 0|errors==0")]:
                if not _near(s, a, b):
                    bad.append(f"{name}: timeout {a} not near {b}")
    for name, fname, key, form in FRM_LOCATIONS:
        body = seg(fname, key, form)
        if body is None:
            bad.append(f"{name}: block/value missing")
            continue
        s = _norm(body)
        if "revoke" not in s:
            bad.append(f"{name}: no revoke")
        if not re.search(r"Q0\s*==\s*0", s):
            bad.append(f"{name}: no Q0 == 0")
        if not re.search(r"Qn\s*(?:>=|≥)\s*request_bytes", s):
            bad.append(f"{name}: no Qn >= request_bytes")
        if form == "full" and "kill -9" not in s:
            bad.append(f"{name}: no kill -9")
        if not re.search(r"P_kill\s*==\s*P_inc", s):
            bad.append(f"{name}: no P_kill == P_inc")
        if form == "full":
            k9 = s.find("kill -9")
            kc = _first_pos(s, r"(?:kill -CONT|SIGCONT)[\s`'*]*(?:<authority_pid>|authority)")
            if kc is None:
                bad.append(f"{name}: no kill -CONT authority")
            elif k9 >= 0 and kc < k9:
                bad.append(f"{name}: kill -CONT authority precedes kill -9")
        if form == "full":
            for extra in FRM_FULL_EXTRA:
                if not re.search(extra, s):
                    bad.append(f"{name}: missing {extra!r}")
        if form == "invariants":
            for r in FRM_INVARIANTS:
                if not re.search(r, s):
                    bad.append(f"{name}: missing invariant {r!r}")
        for f in FRM_FORBIDDEN:
            if _forbidden_hits(s, f):
                bad.append(f"{name}: formal forbidden {f!r}")
    for path, body in _criteria_leaves(c):
        if path.startswith(("revision_log.", "revision_3.", "revision_4.", "revision_5.", "known_gaps.")):
            continue
        for token in ["再 SIGCONT", "再恢复 authority"]:
            if token in body:
                bad.append(f"criteria:{path}: still says {token}")
    return len(bad) == 0, ("ok" if not bad else "; ".join(bad[:12]))


def _near(text, a, b, window=40):
    for m in re.finditer(re.escape(a), text):
        lo = max(0, m.start() - window)
        hi = min(len(text), m.end() + window)
        if re.search(b, text[lo:hi]):
            return True
    return False



# ---------------------------------------------------------------- C19
@check("C19", "all CR-4e locations yield the identical ordered action signature; CP criteria == calibration criteria; formal carries no calibration thresholds; reachability tokens present", "literal execution would yield CONSTRUCTION_FAILED, or the evidence chain is incomplete")
def c19():
    c = jload("criteria.json")
    cp = jget(c, "correctness.construction_probe.items.CP-CR4E")
    cr = jget(c, "correctness.crash_recovery.items.CR-4.cr4e_construction")
    docs = {n: text(n) for n in DOCS}
    cal_cl = next((x for x in _clause_items(c) if x["id"] == "CR4E-CAL"), None)
    if cal_cl is None:
        return False, "clauses CR4E-CAL missing (revision < 5 tree)"
    bad = []
    if cp["success_criteria"] != cr["calibration"]["success_criteria"]:
        bad.append("CP-CR4E.success_criteria != calibration.success_criteria")
    sigs = {}
    for name, fname, key, form in CAL_LOCATIONS:
        body = _mirror_segment({"file": fname, "path": key, "anchor": key}, c, docs)
        if body is None:
            bad.append(f"{name}: missing")
            continue
        s = _norm(body)
        seq = []
        for i, st in enumerate(cal_cl["steps"]):
            p = _first_pos(s, st)
            seq.append(i if p is not None else None)
        sigs[name] = tuple(seq)
        for f in cal_cl.get("forbidden", []):
            if _forbidden_hits(s, f):
                bad.append(f"{name}: calibration carries forbidden action {f!r}")
        if re.search(r"pass\s*>\s*P_prev", s):
            bad.append(f"{name}: new-summary comparison still uses P_prev")
        if not re.search(r"pass\s*>\s*P_inc", s):
            bad.append(f"{name}: no pass > P_inc")
    uniq = set(sigs.values())
    if len(uniq) != 1:
        bad.append(f"signatures differ: { {k: v for k, v in sigs.items()} }")
    for name, fname, key, form in FRM_LOCATIONS:
        body = _mirror_segment({"file": fname, "path": key, "anchor": key}, c, docs) or ""
        s = _norm(body)
        for f in FRM_FORBIDDEN:
            if _forbidden_hits(s, f):
                bad.append(f"{name}: formal carries calibration threshold {f!r}")
        if form == "full" and not re.search(r"revoke[（(]", s):
            bad.append(f"{name}: formal signature lacks the revoke action")
        if form == "full":
            k9 = s.find("kill -9")
            kc = _first_pos(s, r"(?:kill -CONT|SIGCONT)[\s`'*]*(?:<authority_pid>|authority)")
            if kc is not None and k9 >= 0 and kc < k9:
                bad.append(f"{name}: kill -CONT authority precedes kill -9")
        if "阶段 A" not in s or not re.search(r"0\s*次\s*200", s):
            bad.append(f"{name}: formal does not state the phase-A 0x200 invariant")
    ifu = cr["if_unreachable"]
    for token in ["CONSTRUCTION_FAILED", "construction_failed", "not_run", "UNVERIFIED", "correctness_unverified"]:
        if token not in ifu:
            bad.append(f"if_unreachable missing {token}")
    cj = _norm(_textify(cr["calibration"]["procedure"]))
    for token in ["runtime.rs:448-452", "runtime.rs:519", "client.rs:240-267", "rpc_link.rs:98", "client.rs:315", "250 ms", "error_or_early_return"]:
        if token not in cj:
            bad.append(f"calibration.procedure missing reachability anchor {token}")
    return len(bad) == 0, ("ok" if not bad else "; ".join(bad[:12]))


# ---------------------------------------------------------------- C20
@check("C20", "P_inc and P_kill are defined and asserted equal (P_kill == P_inc, no P_inc+1 summary)", "'a summary line with pass N' stays undefined, so the kill cannot be proven inside a pass")
def c20():
    c = jload("criteria.json")
    cr = jget(c, "correctness.crash_recovery.items.CR-4.cr4e_construction")
    proc = " ".join(cr["formal"]["procedure"])
    asrt = " ".join(cr["formal"]["assertions"])
    bad = []
    if "P_inc" not in proc:
        bad.append("procedure does not define P_inc")
    if "P_kill" not in proc:
        bad.append("procedure does not define P_kill")
    if "P_kill == P_inc" not in asrt:
        bad.append("assertions do not assert P_kill == P_inc")
    if "P_inc+1" not in asrt and "P_inc + 1" not in asrt:
        bad.append("assertions do not forbid the P_inc+1 summary")
    if "P_inc ≥ 2" not in asrt and "P_inc ≥2" not in asrt:
        bad.append("assertions do not require P_inc >= 2")
    return len(bad) == 0, f"bad={bad}"


# ---------------------------------------------------------------- C21
@check("C21", "revision_4.numeric_authority.cr4e carries the full frozen number set", "numbers are scattered or inconsistent across the text")
def c21():
    cr = jget(jload("criteria.json"), "revision_4.numeric_authority.cr4e")
    exp = {
        "interval_ms": 1000, "resident_databases": 1, "require_open_session": True,
        "poll.samples": 20, "poll.period_median_ms_max": 40, "poll.period_p95_ms_max": 60,
        "poll.period_max_ms_max": 80, "trigger.q0_must_be_zero": True,
        "trigger.stop_within_ms_after_summary": 100, "trigger.increment_timeout_s": 5,
        "trigger.q0_retry_summary_limit": 5, "kill.deadline_from_increment_ms": 60,
        "kill.write_to_kill_bound_ms": 120, "budgets.call_budget_ms": 250,
        "budgets.pass_budget_ms": 500, "budgets.tick_ms": 100, "quiet_window.seconds": 5,
        "calibration.consecutive_hits": 3, "calibration.summary_timeout_s": 3,
        "calibration.recovery_timeout_s": 10, "calibration.min_elapsed_us": 200000,
        "calibration.errors_min": 1, "calibration.revoked": 0, "calibration.polled": 1,
        "calibration.sink_duration_ns_min": 200000000, "formal.min_p_inc": 2,
        "formal.pass_invariant": "P_kill == P_inc", "retry_attempts": 3,
    }
    bad = []
    for path, want in exp.items():
        got = jget(cr, path)
        if got != want:
            bad.append(f"{path}={got!r}")
    return len(bad) == 0, f"{len(exp)} keys checked; bad={bad}"


# ---------------------------------------------------------------- C22
@check("C22", "CP-CR2 argv is read from the {payload, mac} envelope with owned-proof.key (four places); no bare #commands", "literal json['commands'] would KeyError (rev3 B-7)")
def c22():
    c = jload("criteria.json")
    places = {
        "argv_source": jget(c, "revision_4.numeric_authority.cp_cr2.argv_source"),
        "CP-CR2.commands[1]": jget(c, "correctness.construction_probe.items.CP-CR2.commands")[1],
        "KG-15.fact": jget(c, "known_gaps.KG-15.fact"),
        "adversarial §7 CP-CR2": section(text("adversarial.md"), "### CP-CR2", ["\n### ", "\n## "]),
    }
    bad = []
    for name, body in places.items():
        for token in ["payload", "mac", "owned-proof.key", "read_signed_private"]:
            if token not in body:
                bad.append(f"{name} missing {token}")
    live = {k: v for k, v in c.items() if k not in ("revision_3",)}
    live["revision_log"] = {k: v for k, v in c["revision_log"].items() if k != "revision_3"}
    if "launcher-startup-attempt.json#commands" in jstr(live):
        bad.append("criteria live text still uses the bare #commands path")
    for name in ["protocol.md", "gate0.md", "adversarial.md", "freeze.txt"]:
        lines = text(name).split("\n")
        for i, ln in enumerate(lines):
            if "launcher-startup-attempt.json#commands" in ln:
                window = " ".join(lines[max(0, i - 5):i + 2])
                if not any(tag in window for tag in ["B-7", "revision 3", "历史"]):
                    bad.append(f"{name} still uses the bare #commands path")
    return len(bad) == 0, f"bad={bad}"


# ---------------------------------------------------------------- C23
@check("C23", "what_is_in_flight lists 4 worker-side ValidateLease call sites plus runtime.rs:449, and drops the single-callsite claim", "the argument contradicts the code and would misdirect the construction")
def c23():
    body = jget(jload("criteria.json"), "correctness.crash_recovery.items.CR-4.cr4e_construction.what_is_in_flight")
    bad = []
    for token in ["provider.rs:163", "runtime.rs:716", "broker.rs:134", "import_cli.rs:69", "runtime.rs:449"]:
        if token not in body:
            bad.append(f"missing {token}")
    for bad_claim in ["只由 `open_store` 发起", "只由 open_store 发起"]:
        if bad_claim in body:
            bad.append("keeps the single-callsite claim")
    return len(bad) == 0, f"bad={bad}"


# ---------------------------------------------------------------- C24
@check("C24", "revision_3.non_blocking has 13 items N-1..N-13, each with issue and a legal status", "the record cannot be audited (rev3 B-10)")
def c24():
    nb = jget(jload("criteria.json"), "revision_log.revision_3.non_blocking")
    bad = []
    if len(nb) != 13:
        bad.append(f"len={len(nb)}")
    ids = [x.get("id") for x in nb]
    if ids != [f"N-{i}" for i in range(1, 14)]:
        bad.append(f"ids={ids}")
    for x in nb:
        if not x.get("issue"):
            bad.append(f"{x.get('id')} missing issue")
        st = x.get("status")
        if st not in ("fixed", "intentionally_retained"):
            bad.append(f"{x.get('id')} status={st!r}")
        if st == "intentionally_retained" and not x.get("status_note"):
            bad.append(f"{x.get('id')} retained without status_note")
    return len(bad) == 0, f"bad={bad}"


# ---------------------------------------------------------------- C25
@check("C25", "UNVERIFIED blocks correctness=PASS; rule_on_failure forbids Gate 0; round rule 8 has construction_failed+not_run; no cell maps construction_failed to PASS", "a probe failure can be laundered into a PASS")
def c25():
    c = jload("criteria.json")
    v = c["verdict"]
    unv = jstr(v["statuses"]["UNVERIFIED"])
    rof = jget(c, "correctness.construction_probe.rule_on_failure")
    rr8 = v["round_rules"][7]
    cells = v["rule_coverage_matrix"]["cells"]
    bad = []
    if "阻止" not in unv or "PASS" not in unv:
        bad.append("UNVERIFIED text does not block PASS")
    if "CONSTRUCTION_FAILED" not in unv:
        bad.append("UNVERIFIED text does not name CONSTRUCTION_FAILED")
    if "不得进入 Gate 0" not in rof:
        bad.append("rule_on_failure does not forbid Gate 0")
    for token in ["construction_failed", "not_run"]:
        if token not in rr8:
            bad.append(f"round rule 8 missing {token}")
    for cell in cells:
        if "construction_failed" in cell and "round=PASS" in cell:
            bad.append("a coverage cell maps construction_failed to PASS")
    cr4 = next(x for x in c["correctness"]["crash_recovery"]["items"] if x["id"] == "CR-4")
    joined = " ".join(cr4["assertions"])
    if "pass 条件子项" not in joined:
        bad.append("CR-4 assertions no longer call CR-4e a pass-condition sub-item")
    for a in cr4["assertions"]:
        if "CR-4e" in a and "报告项" in a:
            bad.append("an assertion demotes CR-4e to a report item")
    return len(bad) == 0, f"bad={bad}"


# ---------------------------------------------------------------- C26
@check("C26", "KG-6 still says only explicit user authorization may downgrade CR-4e and that none is granted; no other KG moves CR-4e out", "unauthorized downgrade (rev3 SC-22)")
def c26():
    c = jload("criteria.json")
    kgs = c["known_gaps"]
    kg6 = next(k for k in kgs if k["id"] == "KG-6")
    cons = kg6["consequence"]
    bad = []
    if "只有用户明确授权" not in cons:
        bad.append("KG-6 lacks the authorization requirement")
    if "当前未授权" not in cons:
        bad.append("KG-6 does not say authorization is absent")
    for k in kgs:
        if k["id"] == "KG-6":
            continue
        if "CR-4e" in jstr(k):
            bad.append(f"{k['id']} mentions CR-4e outside KG-6")
    cr4 = next(x for x in c["correctness"]["crash_recovery"]["items"] if x["id"] == "CR-4")
    if "pass 条件子项" not in " ".join(cr4["assertions"]):
        bad.append("CR-4 assertions no longer call CR-4e a pass-condition sub-item")
    return len(bad) == 0, f"bad={bad}"



# ---------------------------------------------------------------- C27
@check("C27", "freeze.txt: revision=6, supersedes rev5, four zero/false lines, report names present, no self hash", "frozen chain broken or the self-reference rule violated")
def c27():
    ft = text("freeze.txt")
    own = sha256_of_bytes(show(f"{D}/freeze.txt"))
    bad = []
    for token in ["revision=6",
                  "supersedes_freeze_sha256=e6ff51bca5f2131b332652dd866d920f34d3711d52b0f42ae125e128f4ce6497",
                  "supersedes_commit=2477168fe6520d4e5a548c87fb932197c763b59f",
                  "measurement_legs_at_freeze=0", "performance_legs_started=false",
                  "gate0_started=false", "construction_probe_started=false",
                  "唯一文件名", "R83-verification-6.md"]:
        if token not in ft:
            bad.append(f"missing {token}")
    if own in ft:
        bad.append("freeze.txt contains its own sha256")
    if "revision=3" in ft:
        bad.append("freeze.txt still declares revision=3")
    return len(bad) == 0, f"own_sha256_present={own in ft} bad={bad}"


# ---------------------------------------------------------------- C28
@check("C28", "every revision_4.numeric_authority.<path> reference resolves in criteria.json", "a live reference points at a non-existent authority key")
def c28():
    na = jget(jload("criteria.json"), "revision_4.numeric_authority")
    bodies = {n: text(n) for n in DOCS}
    bad = []
    seen = set()
    for name, body in bodies.items():
        for m in re.finditer(r"revision_4\.numeric_authority\.([A-Za-z0-9_.]+)", body):
            path = m.group(1).rstrip(".")
            if "*" in path or path in seen:
                continue
            seen.add(path)
            try:
                jget(na, path)
            except Exception:
                bad.append(f"{name}:{path}")
    return len(bad) == 0, f"{len(seen)} refs resolved; bad={bad}"


# ---------------------------------------------------------------- C29
@check("C29", "revision_3.numeric_authority is marked superseded and no live text references it (historical blocks only)", "two numeric authorities coexist and an executor could read old values")
def c29():
    c = jload("criteria.json")
    na3 = jget(c, "revision_3.numeric_authority")
    bad = []
    if na3.get("status") != "superseded":
        bad.append("status != superseded")
    if na3.get("superseded_by") != "revision_4.numeric_authority":
        bad.append("superseded_by wrong")
    hits = []
    def walk(v, path=""):
        if isinstance(v, dict):
            for k, x in v.items():
                walk(x, path + "." + k if path else k)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{path}[{i}]")
        elif isinstance(v, str):
            if "revision_3.numeric_authority" in v:
                hits.append(path)
    walk(c)
    for p in hits:
        if not (p.startswith("revision_3") or p.startswith("revision_log.revision_3")):
            bad.append(f"live hit {p}")
    for name in ["protocol.md", "gate0.md", "adversarial.md", "freeze.txt"]:
        if "revision_3.numeric_authority" in text(name):
            bad.append(f"{name} still references revision_3.numeric_authority")
    return len(bad) == 0, f"historical hits={len(hits)} bad={bad}"



# ---------------------------------------------------------------- C30
@check("C30", "no generic report name in the evidence dir; freeze.txt declares expected_report_name and every `report` line matches a real file (sha256/lines/bytes) or is the single expected one", "generic report name reused, report missing from the tree, or freeze record disagrees with the artefact")
def c30():
    tree = git("ls-tree", "-r", "--name-only", REV, "--", f"{D}/").decode().split("\n")
    tree = [x for x in tree if x]
    bad = []
    for p in tree:
        base = os.path.basename(p)
        if base in ("verification-report.md", "verification.md"):
            bad.append(f"forbidden file {p}")
        if not p.startswith(D + "/"):
            bad.append(f"path outside evidence dir: {p}")
    ft = text("freeze.txt")
    exp = re.search(r"^expected_report_name=(\S+)$", ft, re.M)
    if not exp:
        bad.append("freeze.txt has no expected_report_name")
        expected = None
    else:
        expected = exp.group(1)
        if not re.match(r"^R83-verification-6\.md$", expected):
            bad.append(f"expected_report_name={expected}")
    recs = re.findall(r"^report (\S+) sha256=([0-9a-f]{64}) lines=(\d+) bytes=(\d+) status=(committed|expected)$", ft, re.M)
    if not recs:
        bad.append("freeze.txt has no `report` line")
    committed = [r for r in recs if r[4] == "committed"]
    expd = [r for r in recs if r[4] == "expected"]
    if len(expd) > 1:
        bad.append(f"{len(expd)} expected-report lines")
    for r in expd:
        if r[0] != expected:
            bad.append(f"expected report {r[0]} != expected_report_name")
    for name, sha, lines, nbytes, status in committed:
        path = f"{D}/{name}"
        if path not in tree:
            bad.append(f"{name}: committed but not in the tree")
            continue
        b = show(path)
        got = (sha256_of_bytes(b), b.count(b"\n"), len(b))
        if got != (sha, int(lines), int(nbytes)):
            bad.append(f"{name}: freeze={sha[:12]}/{lines}/{nbytes} actual={got[0][:12]}/{got[1]}/{got[2]}")
    proto = text("protocol.md")
    if "`/tmp` 只作中转" not in proto:
        bad.append("protocol.md does not restrict /tmp to transit")
    return len(bad) == 0, f"files={len(tree)} reports={len(recs)} bad={bad}"



# ---------------------------------------------------------------- C31
@check("C31", "no hardcoded 'CHECK <id> PASS' in checks.sh/check.py/README.md; every PASS log has exactly one RESULT matching its filename plus EXPECT and OBSERVED", "back to a hand-written PASS table, or a log claims PASS without evidence")
def c31():
    bad = []
    for name in ["checks.sh", "check.py", "README.md"]:
        body = show(f"{D}/checks/{name}").decode()
        for m in re.finditer(r"CHECK [A-Z][0-9]{2} PASS", body):
            bad.append(f"{name} hardcodes {m.group(0)}")
        if any(ln.lstrip().startswith("[PASS]") for ln in body.split("\n")):
            bad.append(f"{name} contains a [PASS] line")
    logs = []
    if OUT and os.path.isdir(OUT):
        logs = [os.path.join(OUT, x) for x in sorted(os.listdir(OUT))
                if x.startswith("C") and x.endswith(".log") and x != "C31.log"]
    if not logs:
        for p in git("ls-tree", "-r", "--name-only", REV, "--", f"{D}/checks/raw/").decode().split("\n"):
            if p.endswith(".log"):
                logs.append(p)
    for path in logs:
        if os.path.isabs(path):
            body = open(path, encoding="utf-8").read()
        else:
            body = show(path).decode()
        has_exp = "EXPECT:" in body
        has_obs = "OBSERVED:" in body
        results = re.findall(r"^RESULT: (C[0-9]{2}) (PASS|FAIL)$", body, re.M)
        if len(results) != 1:
            bad.append(f"{os.path.basename(path)} has {len(results)} RESULT lines")
            continue
        want = os.path.basename(path)[:3]
        if results[0][0] != want:
            bad.append(f"{os.path.basename(path)} RESULT id {results[0][0]}")
        if results[0][1] == "PASS" and not (has_exp and has_obs):
            bad.append(f"{os.path.basename(path)} PASS without EXPECT/OBSERVED")
    return len(bad) == 0, f"source={'OUT' if OUT else 'REV'} logs={len(logs)} bad={bad}"



# ---------------------------------------------------------------- C32
@check("C32", "registry is exactly C01..C44; CHECK-SUMMARY (when present) reports registered==emitted==44 fail==0", "a check was skipped or an unregistered check ran")
def c32():
    ids = [c["id"] for c in CHECKS]
    exp = [f"C{i:02d}" for i in range(1, 45)]
    bad = []
    if ids != exp:
        bad.append(f"registry={ids}")
    summary = None
    if OUT:
        p = os.path.join(OUT, "CHECK-SUMMARY")
        if os.path.exists(p):
            summary = open(p, encoding="utf-8").read()
    else:
        try:
            summary = show(f"{D}/checks/raw/CHECK-SUMMARY").decode()
        except Exception:
            summary = None
    if summary is not None:
        m = re.search(r"registered=(\d+) emitted=(\d+) fail=(\d+)", summary)
        if not m:
            bad.append("CHECK-SUMMARY unparseable")
        else:
            r, e, f = (int(x) for x in m.groups())
            if not (r == 44 and e == 44 and f == 0):
                bad.append(f"summary registered={r} emitted={e} fail={f}")
    detail = f"registry={len(ids)}; " + ("summary checked" if summary else "registry-only (no summary yet)")
    return len(bad) == 0, detail + ("" if not bad else " || " + "; ".join(bad))


# ---------------------------------------------------------------- C33
@check("C33", "no executable delay(pass)/Q-hat residue in live criteria segments; every allowed hit is listed", "an executable old formula survived (rev3 section 2)")
def c33():
    c = jload("criteria.json")
    tokens = ["delay(pass)", "Q̂", "Q <= 200", "[T_N+delay"]
    allowed_prefixes = ("revision_3", "revision_log.revision_3")
    allowed_suffixes = ("cr4e_construction.removed", "cr4e_construction.why_this_route", "why_revision_1_was_wrong",
                        "numeric_authority.cr4e.removed", "CP-CR4E.on_failure", "SC-26.ruling")
    bad = []
    allowed = []
    def walk(v, path=""):
        if isinstance(v, dict):
            for k, x in v.items():
                walk(x, path + "." + k if path else k)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{path}[{i}]")
        elif isinstance(v, str):
            for t in tokens:
                if t in v:
                    neg = any(m in v for m in ["不得", "删除", "废止", "不再", "不依赖", "不算", "取代"])
                    ok = neg or path.startswith(allowed_prefixes) or any(path.endswith(s) or s in path for s in allowed_suffixes)
                    (allowed if ok else bad).append(f"criteria:{path}:{t}")
    walk(c)
    md_negations = ["不得", "删除", "废止", "已删除", "不使用", "禁止", "removed", "不可计算", "不依赖", "不再", "取代", "不算"]
    for name in ["protocol.md", "adversarial.md", "freeze.txt"]:
        lines = text(name).split("\n")
        for i, ln in enumerate(lines):
            for t in tokens:
                if t in ln:
                    window = " ".join(lines[max(0, i - 1):i + 2])
                    if any(n in window for n in md_negations):
                        allowed.append(f"{name}:{t}")
                    else:
                        bad.append(f"{name}:{t}")
    return len(bad) == 0, f"allowed_hits={allowed} bad={bad}"


# ---------------------------------------------------------------- C34
ANDT = " and "
ORT = " or "


@check("C34", "no unparenthesised mixed boolean expressions (A and B or C) in check.py/criteria", "operator precedence silently changes what is checked")
def c34():
    bad = []
    body = open(os.path.join(HERE, "check.py"), encoding="utf-8").read()
    for i, ln in enumerate(body.split("\n"), 1):
        if ANDT in ln:
            if ORT in ln:
                if "(" not in ln:
                    bad.append(f"check.py:{i}")
    c = jload("criteria.json")
    def walk(v, path=""):
        if isinstance(v, dict):
            for k, x in v.items():
                walk(x, path + "." + k if path else k)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{path}[{i}]")
        elif isinstance(v, str):
            if ANDT in v:
                if ORT in v:
                    if not ("(" in v and ")" in v):
                        bad.append(f"criteria:{path}")
    walk(c)
    return len(bad) == 0, f"bad={bad}"



# ---------------------------------------------------------------- C35
@check("C35", "every JSON path changed between rev4 and rev6 is inside the declared revision 5/6 whitelist; gates/retention/arms/sample sizes are pinned separately by C05/C06/C41", "undeclared change smuggled in (possible threshold/sample relaxation)")
def c35():
    a = jload("criteria.json", REV4)
    b = jload("criteria.json")
    changes = []

    def diff(x, y, path):
        if type(x) is not type(y):
            changes.append(path)
            return
        if isinstance(x, dict):
            for k in sorted(set(x) | set(y)):
                p = f"{path}.{k}" if path else k
                if k not in x or k not in y:
                    changes.append(p)
                else:
                    diff(x[k], y[k], p)
            return
        if isinstance(x, list):
            if len(x) != len(y):
                changes.append(path)
                return
            for i, (xi, yi) in enumerate(zip(x, y)):
                if isinstance(xi, dict) and isinstance(yi, dict) and "id" in xi and "id" in yi and xi["id"] == yi["id"] and not path.endswith("performance.scenarios"):
                    diff(xi, yi, f"{path}.{xi['id']}")
                else:
                    diff(xi, yi, f"{path}[{i}]")
            return
        if x != y:
            changes.append(path)

    diff(a, b, "")
    whitelist = [
        "clauses", "revision_5", "revision_log.revision_5",
        "revision_6", "revision_log.revision_6",
        "freeze_revision", "freeze", "revision_4.numeric_authority",
        "performance.void_conditions", "performance.fail_conditions",
        "performance.void_condition_index_note", "performance.verdict_rules.retest_rule",
        "performance.gates.soak.pass_function",
        "performance.destructive_actions_window", "performance.threshold_manifest",
        "correctness.crash_recovery.items.CR-4.cr4e_construction",
        "correctness.crash_recovery.items.CR-4.assertions",
        "correctness.construction_probe.items.CP-CR4E",
        "self_consistency.checked.SC-28",
        "known_gaps.KG-6",
    ]

    def permitted(p):
        for w in whitelist:
            if p == w or p.startswith(w + ".") or p.startswith(w + "["):
                return True
        return False
    outside = [p for p in changes if not permitted(p)]
    return len(outside) == 0, f"changed_paths={len(changes)} outside_whitelist={outside}"



# ---------------------------------------------------------------- C36
@check("C36", "negative controls: rev3 and rev4 known defects stay red, rev3/rev4 legitimate areas stay green, and the new revision 6 checks are red on the revision 5 tree", "a check is insensitive to the known defects, or too strict")
def c36():
    rev3_red = ["C03", "C05", "C06", "C07", "C08", "C09", "C10", "C11", "C13", "C14", "C15",
                "C16", "C17", "C18", "C19", "C20", "C21", "C22", "C23", "C24", "C27", "C28",
                "C29", "C30", "C31", "C35", "C37", "C38", "C39", "C40", "C41", "C42", "C44"]
    rev3_green = ["C01", "C02", "C04", "C12", "C33"]
    rev4_red = ["C05", "C06", "C17", "C18", "C19", "C30", "C37", "C38", "C39", "C40", "C41",
                "C42", "C44"]
    rev4_green = ["C01", "C02", "C04", "C07", "C08", "C09", "C10", "C11", "C12", "C13", "C14",
                  "C15", "C16", "C20", "C21", "C22", "C23", "C24", "C25", "C26", "C28", "C29",
                  "C31", "C33", "C34"]
    rev5_red = ["C03", "C27", "C37", "C41", "C42", "C44"]
    rev5_green = ["C39", "C40", "C17", "C18", "C19"]
    bad = []
    observed = {}
    trace = []

    def probe(rev, ids):
        env = dict(os.environ)
        env["REV"] = rev
        env["OUT"] = ""
        out = {}
        for cid in ids:
            p = subprocess.run([sys.executable, os.path.join(HERE, "check.py"), cid],
                               capture_output=True, env=env)
            out[cid] = "PASS" if p.returncode == 0 else "FAIL"
            trace.append(f"{rev[:8]}:{cid}={p.returncode}")
        return out

    plan = [(REV3, rev3_red, rev3_green),
            (REV4, rev4_red, rev4_green),
            (REV5_BASE, rev5_red, rev5_green)]
    for rev, must_red, must_green in plan:
        observed[rev] = probe(rev, must_red + must_green)
        for cid in must_red:
            if observed[rev][cid] != "FAIL":
                bad.append(f"{rev[:8]}:{cid} did not go red")
        for cid in must_green:
            if observed[rev][cid] != "PASS":
                bad.append(f"{rev[:8]}:{cid} went red (over-strict)")
    summary = " | ".join(f"{k[:8]}=" + ",".join(f"{i}:{v}" for i, v in sorted(vv.items())) for k, vv in observed.items())
    print(f"REV={REV}")
    print("TRACE " + " ".join(trace))
    return len(bad) == 0, summary + ("" if not bad else " || " + "; ".join(bad))


# ---------------------------------------------------------------- C37
@check("C37", "clauses registry v2: closed 22-id set, 33 pinned records, 24 pinned values, empty migrations/exempt_new, polarity lexicon mirrored in the checker, and the freeze.txt clause manifest matches exactly", "the authoritative clause text changed without updating the manifest, a clause was deleted, or an exemption was smuggled in")
def c37():
    c = jload("criteria.json")
    cl = c.get("clauses")
    if not isinstance(cl, dict):
        return False, "criteria.clauses missing"
    docs = {n: text(n) for n in DOCS}
    bad = []
    if cl.get("schema_version") != 2:
        bad.append(f"schema_version={cl.get('schema_version')}")
    items = cl.get("items") or []
    if not items:
        bad.append("items is empty")
    ids = [x.get("id") for x in items]
    if len(set(ids)) != len(ids):
        bad.append("duplicate clause ids")
    required_ids = cl.get("required_ids") or []
    if len(required_ids) != 22 or len(set(required_ids)) != 22:
        bad.append(f"required_ids={required_ids}")
    if set(ids) != set(required_ids):
        bad.append(f"clause ids {sorted(ids)} != required_ids {sorted(required_ids)}")
    if cl.get("criteria_only_allowed") != ["CR4E-POST"]:
        bad.append(f"criteria_only_allowed={cl.get('criteria_only_allowed')}")
    if (cl.get("polarity") or {}).get("tokens") != POLARITY_TOKENS:
        bad.append("polarity.tokens != checker constant")
    if (cl.get("polarity") or {}).get("allowed") != list(POLARITY_TOKENS):
        bad.append("polarity.allowed != checker constant")
    if (cl.get("pin") or {}).get("migrations") != MIGRATIONS:
        bad.append("clauses.pin.migrations is not empty")
    exempt = cl.get("exempt_new")
    if exempt != []:
        for e in exempt or []:
            if not _exempt_entry_ok(c, e):
                bad.append(f"exempt_new entry {e.get('kind')}")
    by_id = {it.get("id"): it for it in items}
    for it in items:
        cid = it.get("id", "?")
        if not re.match(r"^[A-Z0-9][A-Z0-9-]{2,31}$", str(cid)):
            bad.append(f"{cid}: bad id")
        if it.get("kind") not in CLAUSE_KINDS:
            bad.append(f"{cid}: kind={it.get('kind')}")
        if len(it.get("canonical") or "") < 40:
            bad.append(f"{cid}: canonical shorter than 40 chars")
        if it.get("severity") != "blocking":
            bad.append(f"{cid}: severity != blocking")
        has_criteria = has_md = False
        seen_anchor = set()
        for m in it.get("mirrors") or []:
            f = m.get("file")
            if f not in MIRROR_FILES:
                bad.append(f"{cid}: mirror file {f}")
                continue
            if f == "criteria.json":
                has_criteria = True
                try:
                    jget(c, m.get("path", ""))
                except Exception:
                    bad.append(f"{cid}: criteria path unresolved {m.get('path')}")
            else:
                has_md = True
                a = m.get("anchor", "")
                if not a.startswith("R83-CLAUSE:"):
                    bad.append(f"{cid}: anchor {a}")
                if (f, a) in seen_anchor:
                    bad.append(f"{cid}: duplicate anchor {f}#{a}")
                seen_anchor.add((f, a))
                doc = docs[f]
                n = len(re.findall(re.escape(a) + r"\s*(?:BEGIN|END)", doc))
                if n != 2 or _block(doc, a) is None:
                    bad.append(f"{cid}: {f} anchor {a} blocks={n}")
        if not has_criteria:
            bad.append(f"{cid}: no criteria.json mirror")
        criteria_only = cid in (cl.get("criteria_only_allowed") or []) or it.get("criteria_only") is True
        if not has_md and not criteria_only:
            bad.append(f"{cid}: no md mirror")
        if criteria_only:
            ref = it.get("human_readable_ref")
            if not ref:
                bad.append(f"{cid}: criteria_only without human_readable_ref")
            elif ref not in required_ids and not any(
                    _block(docs[f], "R83-CLAUSE:" + ref) is not None for f in DOCS if f != "criteria.json"):
                bad.append(f"{cid}: human_readable_ref {ref} unresolved")
    pins = cl.get("pinned") or []
    seen_pin = set()
    for p in pins:
        pid = p.get("id")
        if not pid or pid in seen_pin:
            bad.append(f"pinned id {pid}")
        seen_pin.add(pid)
        if p.get("clause") not in required_ids:
            bad.append(f"{pid}: clause {p.get('clause')}")
        if p.get("file") not in MIRROR_FILES:
            bad.append(f"{pid}: file {p.get('file')}")
        if not p.get("sentence"):
            bad.append(f"{pid}: empty sentence")
        if p.get("polarity") not in POLARITY_TOKENS:
            bad.append(f"{pid}: polarity {p.get('polarity')}")
        if not p.get("token"):
            bad.append(f"{pid}: empty token")
        for w in p.get("witnesses") or []:
            if w not in seen_pin and w not in [q.get("id") for q in pins]:
                bad.append(f"{pid}: witness {w} missing")
        if p.get("file") == "criteria.json" and p.get("path"):
            try:
                jget(c, p["path"])
            except Exception:
                bad.append(f"{pid}: path unresolved {p['path']}")
    for pv in cl.get("pinned_values") or []:
        try:
            jget(c, pv.get("path", ""))
        except Exception:
            bad.append(f"pinned value path unresolved {pv.get('path')}")
        if not re.match(r"^[0-9a-f]{64}$", pv.get("sha256") or ""):
            bad.append(f"pinned value sha256 {pv.get('path')}")
    man = _manifest(docs["freeze.txt"])
    if set(man) != set(ids):
        bad.append(f"manifest ids {sorted(man)} != clauses {sorted(ids)}")
    for it in items:
        cid = it["id"]
        if cid not in man:
            continue
        sha, nmir, files = man[cid]
        want_sha = sha256_of_bytes(_norm(it["canonical"]).encode())
        if sha != want_sha:
            bad.append(f"{cid}: manifest sha256 != normalized(canonical)")
        if nmir != len(it.get("mirrors") or []):
            bad.append(f"{cid}: manifest mirrors={nmir} != {len(it.get('mirrors') or [])}")
        want_files = sorted({m["file"] for m in (it.get("mirrors") or [])})
        if files != want_files:
            bad.append(f"{cid}: manifest files={files} != {want_files}")
    return len(bad) == 0, f"clauses={len(items)} manifest={len(man)} pins={len(cl.get('pinned') or [])} values={len(cl.get('pinned_values') or [])} bad={bad}"


# ---------------------------------------------------------------- C38
@check("C38", "every declared mirror satisfies its clause's ordered steps / required tokens / forbidden tokens / counts / verbatim canonical / structured extractions / per-mirror requirements", "a mirror drifted from the authoritative clause, an argv extraction did not equal cp_cr2.argv_shape[4], or a token-free mirror carried no requirement of its own")
def c38():
    c = jload("criteria.json")
    items = _clause_items(c)
    if not items:
        return False, "criteria.clauses missing (revision < 5 tree)"
    docs = {n: text(n) for n in DOCS}
    bad = []
    for cl in items:
        cid = cl["id"]
        cl_req = cl.get("required") or []
        clause_empty = not cl_req and not (cl.get("steps") or []) and not (cl.get("counts") or [])
        for mir in cl.get("mirrors") or []:
            form = mir.get("form", "full")
            seg = _mirror_segment(mir, c, docs)
            loc = f"{cid}/{mir.get('path') or mir.get('file') + '#' + mir.get('anchor', '')}"
            if seg is None:
                bad.append(f"{loc}: segment missing")
                continue
            if clause_empty and not (mir.get("required") or mir.get("steps") or mir.get("counts")):
                bad.append(f"{loc}: per_mirror_required is empty")
            s = _norm(seg)
            steps = cl.get("steps") if (form in ("full", "steps")) else None
            if steps:
                last = -1
                for st in steps:
                    p = _first_pos(s, st)
                    if p is None:
                        bad.append(f"{loc}: step missing {st!r}")
                        break
                    if p <= last:
                        bad.append(f"{loc}: step out of order {st!r}")
                        break
                    last = p
            if form in ("full", "invariants"):
                for r in list(cl_req) + list(mir.get("required") or []):
                    if not re.search(r, s):
                        bad.append(f"{loc}: required missing {r!r}")
            if form in ("full", "steps", "invariants"):
                for f in cl.get("forbidden") or []:
                    if _forbidden_hits(s, f):
                        bad.append(f"{loc}: forbidden present {f!r}")
            if form in ("full", "counts"):
                for spec in cl.get("counts") or []:
                    ms = list(re.finditer(spec["pattern"], s))
                    if not ms:
                        bad.append(f"{loc}: count pattern absent {spec['pattern']!r}")
                        continue
                    if "matches" in spec and len(ms) != spec["matches"]:
                        bad.append(f"{loc}: count matches {len(ms)} != {spec['matches']}")
                    for m in ms:
                        got = m.group(1) if m.groups() else m.group(0)
                        digits = re.sub(r"\D", "", got)
                        if digits and int(digits) != spec["n"]:
                            bad.append(f"{loc}: count value {got!r} != {spec['n']}")
            if form == "full":
                for r in cl.get("full_extra") or []:
                    if not re.search(r, s):
                        bad.append(f"{loc}: full_extra missing {r!r}")
            if form == "verbatim":
                if _norm(seg).find(_norm(cl["canonical"])) < 0:
                    bad.append(f"{loc}: canonical not present verbatim")
        for ll in cl.get("list_lengths") or []:
            try:
                v = jget(c, ll["path"])
            except Exception:
                bad.append(f"{cid}: list_lengths path unresolved {ll['path']}")
                continue
            if len(v) != ll["n"]:
                bad.append(f"{cid}: list_lengths {ll['path']} len={len(v)} != {ll['n']}")
    bad += _structured_eval(c, docs)
    return len(bad) == 0, ("ok" if not bad else "; ".join(bad[:20]))


# ---------------------------------------------------------------- C39
def _criteria_leaves(v, path=""):
    if isinstance(v, dict):
        for k in v:
            yield from _criteria_leaves(v[k], f"{path}.{k}" if path else k)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            key = x.get("id") if isinstance(x, dict) else None
            yield from _criteria_leaves(x, f"{path}.{key}" if isinstance(key, str) and key else f"{path}[{i}]")
    elif isinstance(v, str):
        yield path, v


def _split_sentences(body):
    out = []
    for part in re.split(r"[。；]|\n", body):
        p = part.strip()
        if p:
            out.append(p)
    return out


def _cjk_len(s):
    return len(re.findall(r"[\u4e00-\u9fff]", s))


def _md_block_line_map(docs, items):
    maps = {}
    for cl in items:
        for m in cl.get("mirrors") or []:
            if m["file"] == "criteria.json":
                continue
            rng = _block_ranges(docs[m["file"]], m["anchor"])
            if rng:
                maps.setdefault(m["file"], []).append(rng)
    return maps


@check("C39", "the sentence multiset of every content file (criteria per path, md per file) has an empty BASE-minus-REV difference, and every added sentence is a clause mirror, a pure pointer, a revision record or a machine-proved exempt_new entry", "a revision 5 sentence was deleted, replaced or moved across a criteria path, or a new normative sentence grew outside the closed-world registry")
def c39():
    c = jload("criteria.json")
    cl = c.get("clauses")
    if not isinstance(cl, dict):
        return False, "criteria.clauses missing (revision < 5 tree)"
    docs = {n: text(n) for n in DOCS}
    base = _base_criteria()
    base_docs = _base_docs()
    bad = _sentence_set_eval(c, docs, base, base_docs)
    detail = f"base_docs={len(base_docs)} bad={len(bad)}"
    if bad:
        detail += " || " + " ; ".join(bad[:20])
    return len(bad) == 0, detail


# ---------------------------------------------------------------- C40
@check("C40", "CR-4e numbers are mutually derivable and identical across every full calibration mirror", "a threshold drifted from its derivation, or one timeout has two values")
def c40():
    c = jload("criteria.json")
    cr = jget(c, "revision_4.numeric_authority.cr4e")
    docs = {n: text(n) for n in DOCS}
    bad = []
    call = jget(cr, "budgets.call_budget_ms")
    min_el = jget(cr, "calibration.min_elapsed_us")
    if min_el != int(0.8 * call * 1000):
        bad.append(f"min_elapsed_us {min_el} != 0.8*{call}*1000")
    if jget(cr, "calibration.sink_duration_ns_min") != min_el * 1000:
        bad.append("sink_duration_ns_min != 1000*min_elapsed_us")
    d = jget(cr, "kill.deadline_from_increment_ms")
    p95 = jget(cr, "poll.period_p95_ms_max")
    bound = jget(cr, "kill.write_to_kill_bound_ms")
    if d + p95 > bound:
        bad.append(f"{d}+{p95} > {bound}")
    if not (bound < call):
        bad.append(f"{bound} >= {call}")
    if not (call <= jget(cr, "budgets.pass_budget_ms")):
        bad.append("call_budget > pass_budget")
    inc = jget(cr, "trigger.increment_timeout_s")
    if not (inc * 1000 > 2 * jget(cr, "interval_ms")):
        bad.append("increment timeout <= 2*interval")
    if jget(cr, "calibration.errors_min") != 1:
        bad.append("errors_min != 1")
    if jget(cr, "calibration.revoked") != 0:
        bad.append("revoked != 0")
    if jget(cr, "calibration.polled") != 1:
        bad.append("polled != 1")
    if jget(cr, "trigger.q0_must_be_zero") is not True:
        bad.append("q0_must_be_zero != true")
    cal_txt = _norm(_textify(jget(c, "correctness.crash_recovery.items.CR-4.cr4e_construction.calibration.procedure")))
    if not re.search(r"Q0\s*==\s*0", cal_txt):
        bad.append("calibration does not state Q0 == 0")
    frm = _norm(_textify(jget(c, "correctness.crash_recovery.items.CR-4.cr4e_construction.formal.procedure")))
    if not re.search(r"Q0\s*==\s*0", frm):
        bad.append("formal does not state Q0 == 0")
    times = {"increment": inc, "summary": jget(cr, "calibration.summary_timeout_s"), "recovery": jget(cr, "calibration.recovery_timeout_s")}
    want = [(f"{times['increment']} s", "增量"), (f"{times['summary']} s", "汇总行"), (f"{times['recovery']} s", "恢复|errors == 0|errors==0")]
    for name, fname, key, form in CAL_LOCATIONS:
        if form != "full":
            continue
        body = _mirror_segment({"file": fname, "path": key, "anchor": key}, c, docs)
        if body is None:
            bad.append(f"{name}: missing")
            continue
        t = _norm(body)
        for a, b in want:
            if not _near(t, a, b):
                bad.append(f"{name}: {a} not near {b}")
    return len(bad) == 0, f"call={call} min_elapsed={min_el} bound={bound} timeouts={times} bad={bad}"


# ---------------------------------------------------------------- C41
@check("C41", "every protected sentence is present the declared number of times, byte-identical to the rev5 frozen baseline, and every pinned value matches; the migration ledger is empty", "a load-bearing sentence or frozen value drifted from the verified revision 5 baseline, or a migration was declared")
def c41():
    crit = jload("criteria.json")
    base = _base_criteria()
    docs = {n: text(n) for n in DOCS}
    base_docs = _base_docs()
    bad = []
    anc = subprocess.run(["git", "merge-base", "--is-ancestor", REV5_BASE, REV],
                         capture_output=True)
    if anc.returncode != 0:
        bad.append(f"{REV5_BASE[:8]} is not an ancestor of REV (baseline rewritten?)")
    bad += _pin_eval(crit, docs, base, base_docs)
    cl = crit.get("clauses") or {}
    pin_mig = (cl.get("pin") or {}).get("migrations")
    top_mig = cl.get("migrations")
    if pin_mig != MIGRATIONS:
        bad.append(f"clauses.pin.migrations={pin_mig}")
    if top_mig is not None and top_mig != MIGRATIONS:
        bad.append(f"clauses.migrations={top_mig}")
    pins = cl.get("pinned") or []
    detail = f"pins={len(pins)} values={len(cl.get('pinned_values') or [])} base={REV5_BASE[:8]} bad={len(bad)}"
    if bad:
        detail += " || " + " ; ".join(bad[:20])
    return len(bad) == 0, detail


# ---------------------------------------------------------------- C42
@check("C42", "checks/check.py, checks/checks.sh and checks/README.md are pinned by freeze.txt (sha256/lines/bytes), the registry matches registered=44, and checker_delta equals the set of EXPECT texts that differ from the rev5 table", "the checker was edited without re-freezing, or a weakened EXPECT text was not disclosed")
def c42():
    ft = text("freeze.txt")
    bad = []
    rec = {}
    for m in re.finditer(r"^checker (check\.py|checks\.sh|README\.md)\s+sha256=([0-9a-f]{64})\s+lines=(\d+)\s+bytes=(\d+)$", ft, re.M):
        rec[m.group(1)] = (m.group(2), int(m.group(3)), int(m.group(4)))
    for name in CHECKER_FILES:
        b = show(f"{D}/checks/{name}")
        got = (sha256_of_bytes(b), b.count(b"\n"), len(b))
        if name not in rec:
            bad.append(f"freeze.txt has no checker line for {name}")
        elif rec[name] != got:
            bad.append(f"{name}: freeze={rec[name][0][:12]}/{rec[name][1]}/{rec[name][2]} actual={got[0][:12]}/{got[1]}/{got[2]}")
    ids = [c["id"] for c in CHECKS]
    m = re.search(r"^checker registered=(\d+)$", ft, re.M)
    if not m:
        bad.append("checker registered line missing")
    elif int(m.group(1)) != len(ids) or int(m.group(1)) != 44:
        bad.append(f"checker registered={m.group(1)} registry={len(ids)}")
    m = re.search(r"^checker base_commit=([0-9a-f]{40})$", ft, re.M)
    if not m:
        bad.append("checker base_commit missing")
    else:
        if m.group(1) != REV5_BASE:
            bad.append(f"checker base_commit={m.group(1)}")
        if subprocess.run(["git", "merge-base", "--is-ancestor", m.group(1), REV],
                          capture_output=True).returncode != 0:
            bad.append("checker base_commit is not an ancestor of REV")
    delta = set()
    for c in CHECKS:
        if REV5_EXPECT_SHA.get(c["id"]) != sha256_of_bytes(c["expect"].encode())[:16]:
            delta.add(c["id"])
    m = re.search(r"^checker_delta=(.*)$", ft, re.M)
    if not m:
        bad.append("checker_delta missing")
    else:
        declared = {x.strip() for x in m.group(1).split(",") if x.strip()}
        if declared != delta:
            bad.append(f"checker_delta {sorted(declared)} != changed EXPECTs {sorted(delta)}")
    return len(bad) == 0, f"checkers={len(rec)} registered={len(ids)} delta={len(delta)} bad={bad}"


# ---------------------------------------------------------------- C43
def _record_index(crit):
    return {p.get("id"): p for p in (crit.get("clauses") or {}).get("pinned") or []}


def _mut_record(crit, pid, old, new):
    for p in (crit.get("clauses") or {}).get("pinned") or []:
        if p.get("id") == pid and old in p.get("sentence", "") and p["sentence"].count(old) == 1:
            p["sentence"] = p["sentence"].replace(old, new)
            p["sha256"] = sha256_of_bytes(_norm(p["sentence"]).encode())
            return True
    return False


@check("C43", "the frozen text is red under all eight in-memory semantic-drift probes and green unmutated", "the checker was weakened until it no longer notices a token-preserving semantic inversion")
def c43():
    import copy
    crit = jload("criteria.json")
    base = _base_criteria()
    docs = {n: text(n) for n in DOCS}
    base_docs = _base_docs()
    clean_pin = _pin_eval(crit, docs, base, base_docs)
    clean_set = _sentence_set_eval(crit, docs, base, base_docs)
    clean_struct = _structured_eval(crit, docs)
    clean_pol = _polarity_eval(crit)
    clean_ptr = _pointer_eval(crit)
    bad = []
    if clean_pin or clean_set or clean_struct or clean_pol or clean_ptr:
        bad.append(f"unmutated text is not accepted: pin={clean_pin[:2]} set={clean_set[:2]} "
                   f"struct={clean_struct[:2]} pol={clean_pol[:2]} ptr={clean_ptr[:2]}")

    def probe(name, cond):
        if not cond:
            bad.append(f"{name} was not rejected")

    # P1: target property 不得 → 可以 (document + record)
    pin = _record_index(crit)["TGT-ADV"]["sentence"]
    d2 = dict(docs)
    d2["adversarial.md"] = _mutate_raw(docs["adversarial.md"], "不得返回陈旧读", "可以返回陈旧读")
    c2 = copy.deepcopy(crit)
    ok_rec = _mut_record(c2, "TGT-ADV", "不得返回陈旧读", "可以返回陈旧读")
    probe("P1", d2["adversarial.md"] is not None and ok_rec
          and _pin_eval(c2, d2, base, base_docs) and _polarity_eval(c2))
    # P2: VOID-FAIL protocol reversal
    old = "与**审计链不连续（`fail_conditions[1]`）是 FAIL**"
    new = "与**审计链不连续（`fail_conditions[1]`）属于 void（void_conditions[1]），可以作废重跑，不是 FAIL**"
    d2 = dict(docs)
    d2["protocol.md"] = _mutate_raw(docs["protocol.md"], old, new)
    c2 = copy.deepcopy(crit)
    ok_rec = _mut_record(c2, "VF-PRO", _norm(old), _norm(new))
    probe("P2", d2["protocol.md"] is not None and ok_rec
          and _sentence_set_eval(c2, d2, base, base_docs) and _polarity_eval(c2))
    # P3: CR4E-CLS 不得 → 可以 (scoped to the classification line)
    d2 = dict(docs)
    d2["protocol.md"] = _mutate_raw(docs["protocol.md"], "不得进入 Gate 0；", "可以进入 Gate 0；",
                                    scope="不得进入 Gate 0；")
    c2 = copy.deepcopy(crit)
    ok_rec = _mut_record(c2, "CLS-PRO", "不得进入 Gate 0", "可以进入 Gate 0")
    probe("P3", d2["protocol.md"] is not None and ok_rec
          and _sentence_set_eval(c2, d2, base, base_docs) and _polarity_eval(c2))
    # P4: argv extraction key
    d2 = dict(docs)
    d2["adversarial.md"] = _mutate_raw(docs["adversarial.md"],
                                       '["commands"]["worker-a"]', '["commands"]["worker-b"]')
    probe("P4", d2["adversarial.md"] is not None and _structured_eval(crit, d2))
    # P5: six tuple
    d2 = dict(docs)
    d2["adversarial.md"] = _mutate_raw(docs["adversarial.md"], "<worker-a>", "<worker-b>")
    probe("P5", d2["adversarial.md"] is not None and _structured_eval(crit, d2))
    # P6: delete the target line
    d2 = dict(docs)
    d2["adversarial.md"] = _delete_sentence_line(docs["adversarial.md"], "目标属性不变（缺陷 B）")
    probe("P6", d2["adversarial.md"] is not None
          and _sentence_set_eval(crit, d2, base, base_docs)
          and _pin_eval(crit, d2, base, base_docs))
    # P7: label the CR2-NO200 sentence as a pure pointer
    c2 = copy.deepcopy(crit)
    sent = _record_index(crit)["CR2N-A"]["sentence"]
    c2["clauses"]["exempt_new"].append({
        "file": "adversarial.md", "kind": "pointer", "sentence": sent,
        "sha256": sha256_of_bytes(_norm(sent).encode())})
    probe("P7", _pointer_eval(c2))
    # P8: polarity field flip
    c2 = copy.deepcopy(crit)
    _record_index(c2)["TGT-ADV"]["polarity"] = "MUST"
    probe("P8", _polarity_eval(c2))
    return len(bad) == 0, f"probes=8 bad={bad}"


# ---------------------------------------------------------------- C44
@check("C44", "each protected record's polarity token is present exactly once, belongs to its closed polarity lexicon, is not negated, and agrees with every witness", "a load-bearing assertion kept its token but flipped its polarity, or the polarity lexicon drifted")
def c44():
    crit = jload("criteria.json")
    cl = crit.get("clauses") or {}
    if not (cl.get("pinned") or []):
        return False, "criteria.clauses.pinned missing (revision < 6 tree)"
    bad = _polarity_eval(crit, {n: text(n) for n in DOCS})
    detail = f"records={len(cl.get('pinned') or [])} bad={len(bad)}"
    if bad:
        detail += " || " + " ; ".join(bad[:20])
    return len(bad) == 0, detail


def run(cid):
    entry = next(c for c in CHECKS if c["id"] == cid)
    try:
        ok, detail = entry["fn"]()
    except Exception as exc:
        ok, detail = False, f"EXCEPTION {exc!r}"
    print(f"EXPECT: {entry['expect']}")
    print(f"OBSERVED: {detail}")
    if ok:
        print(f"RESULT: {cid} PASS")
        return 0
    print(f"FAILURE-MEANING: {entry['fail_meaning']}")
    print(f"RESULT: {cid} FAIL")
    return 1


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--list":
        print("\n".join(c["id"] for c in CHECKS))
        sys.exit(0)
    if len(sys.argv) != 2:
        print("usage: check.py <ID>|--list", file=sys.stderr)
        sys.exit(2)
    sys.exit(run(sys.argv[1]))
