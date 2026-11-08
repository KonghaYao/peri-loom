#!/usr/bin/env python3
"""R83 revision 4 mechanical checks (C01..C36).

Every PASS is produced by a computed comparison against `git show <REV>:<path>`;
no expected result table is stored here.  `checks.sh` is the only entry point.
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
        if isinstance(cur, list):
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
@check("C03", "revision=4 and supersedes chain point at rev3 (eead80bf / 39c7fbca / 2026-11-08T09:25:17Z)", "frozen chain does not continue revision 3")
def c03():
    c = jload("criteria.json")
    ft = text("freeze.txt")
    exp_sha = "eead80bf6a5c630df5a1b086af9f8d68ecd7df47cf2ab522cb06b41a43bbe7db"
    exp_commit = "39c7fbca912596f25e798d03413b39908e2040ab"
    exp_time = "2026-11-08T09:25:17Z"
    bad = []
    for label, obj in [("freeze_revision", c["freeze_revision"]), ("freeze", c["freeze"])]:
        if obj.get("revision") != 4:
            bad.append(f"{label}.revision={obj.get('revision')}")
        if obj.get("supersedes_freeze_sha256") != exp_sha:
            bad.append(f"{label}.supersedes_freeze_sha256")
    fr = c["freeze_revision"]
    if fr.get("supersedes_commit") != exp_commit:
        bad.append("freeze_revision.supersedes_commit")
    if fr.get("supersedes_frozen_at_utc") != exp_time:
        bad.append("freeze_revision.supersedes_frozen_at_utc")
    for token in ["revision=4", f"supersedes_freeze_sha256={exp_sha}", f"supersedes_commit={exp_commit}", f"supersedes_frozen_at_utc={exp_time}"]:
        if token not in ft:
            bad.append(f"freeze.txt missing {token}")
    return len(bad) == 0, "ok" if not bad else "; ".join(bad)


# ---------------------------------------------------------------- C04
@check("C04", "four zero/false declarations present and consistent (freeze.txt + criteria.freeze + freeze_revision)", "frozen after measurements started, or a declaration was dropped")
def c04():
    ft = text("freeze.txt")
    c = jload("criteria.json")
    exp = [("measurement_legs_at_freeze", 0), ("performance_legs_started", False),
           ("gate0_started", False), ("construction_probe_started", False)]
    bad = []
    for k, v in exp:
        lit = "0" if isinstance(v, int) and not isinstance(v, bool) else "false"
        if f"{k}={lit}" not in ft:
            bad.append(f"freeze.txt missing {k}")
    fz = c["freeze"]
    for k, v in exp:
        if fz.get(k) != v:
            bad.append(f"freeze.{k}={fz.get(k)!r}")
    fr = c["freeze_revision"]
    for k, v in exp[:3]:
        if fr.get(k) != v:
            bad.append(f"freeze_revision.{k}={fr.get(k)!r}")
    if "construction_probe_started" in fr and fr["construction_probe_started"] is not False:
        bad.append("freeze_revision.construction_probe_started must be false when present")
    detail = "freeze.txt 4/4; freeze 4/4; freeze_revision 3+ keys (rev3 lacks construction_probe_started by design)"
    return len(bad) == 0, detail + ("" if not bad else " || " + "; ".join(bad))


# ---------------------------------------------------------------- C05
@check("C05", "all performance gates / retention / arms are byte-identical to rev3", "a threshold was relaxed or rewritten; must go back to the coordinator")
def c05():
    paths = [
        "performance.gates.non_inferiority_latency.rule",
        "performance.gates.non_inferiority_h1.rule",
        "performance.gates.concurrency_x1.rule",
        "performance.gates.soak.rule",
        "performance.gates.write_w1.rule",
        "performance.retention.require",
        "performance.retention.absolute_caps_rule",
        "performance.retention.uninterpretable_values",
        "performance.arms",
    ]
    a = jload("criteria.json")
    b = jload("criteria.json", REV3)
    bad = []
    for p in paths:
        if jget(a, p) != jget(b, p):
            bad.append(p)
    return len(bad) == 0, f"compared {len(paths)} paths; changed={bad}"


# ---------------------------------------------------------------- C06
@check("C06", "sample sizes unchanged or larger; F1/L1=125 B1/H1/W1=20 X1=50 SOAK=500/100", "sample size was reduced to buy pass probability")
def c06():
    a = jload("criteria.json")
    b = jload("criteria.json", REV3)
    if "revision_4" in a:
        ss = jget(a, "revision_4.numeric_authority.sample_sizes")
    else:
        ss = jget(a, "revision_3.numeric_authority.sample_sizes")
    old = jget(b, "revision_3.numeric_authority.sample_sizes")
    exp = {"F1_timed_per_leg": 125, "L1_timed_per_leg": 125, "B1_timed_per_leg": 20,
           "H1_timed_per_leg": 20, "W1_timed_per_leg": 20, "X1_requests_per_level": 50,
           "SOAK_requests_per_leg": 500, "SOAK_warmup_per_leg": 100}
    bad = []
    for k, v in exp.items():
        if ss.get(k) != v:
            bad.append(f"{k}={ss.get(k)}")
        if isinstance(old.get(k), int) and ss.get(k, -1) < old[k]:
            bad.append(f"{k} reduced vs rev3")
    sa = a["performance"]["scenarios"]
    sb = b["performance"]["scenarios"]
    pairs = []
    for x, y in zip(sa, sb):
        if x.get("timed_samples_per_leg") is not None:
            pairs.append((x.get("id"), x.get("protocol"), x["timed_samples_per_leg"], y["timed_samples_per_leg"]))
    for ident, proto, now, was in pairs:
        if now < was:
            bad.append(f"{ident}/{proto} timed {was}->{now}")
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
    return len(bad) == 0, f"numeric_authority + {len(pairs)} scenarios compared; bad={bad}"


# ---------------------------------------------------------------- C07/C08/C09/C10
def diff_names(*extra):
    return git("diff", "--name-only", CAND_PARENT, CAND, *extra).decode("utf-8").split("\n")


def sorted_names(*extra):
    return sorted([x for x in diff_names(*extra) if x], key=lambda s: s.encode())


SRC6 = ["prototypes/v1/src/authority_rpc/provider.rs", "prototypes/v1/src/ownership.rs",
        "prototypes/v1/src/ownership/runtime.rs", "prototypes/v1/src/ownership/runtime_tests.rs",
        "prototypes/v1/src/ownership/tests/session_validation_adversarial.rs",
        "prototypes/v1/src/worker_rpc/server.rs"]
TESTS3 = ["prototypes/v1/tests/lease_revalidation.rs", "prototypes/v1/tests/p4_runtime_helpers/remote.rs",
          "prototypes/v1/tests/statement_worker.rs"]
PLATFORM3 = ["prototypes/v1/platform/dev.py", "prototypes/v1/platform/gateway_fenced_write_evidence_test.go",
             "prototypes/v1/platform/test_dev_sql_observer.py"]


@check("C07", "git diff --name-only <parent> <cand> -- prototypes/v1/src == exactly 6 paths, and G0-2.assert[5] names them", "pathspec and declared set still disagree (rev3 permanent FAIL)")
def c07():
    got = sorted_names("--", "prototypes/v1/src")
    text5 = jget(jload("criteria.json"), "correctness.gate0.gates.G0-2.assert")[5]
    missing = [p for p in SRC6 if p not in text5]
    ok = (got == SRC6) and not missing
    return ok, f"observed={got} missing_in_text={missing}"


@check("C08", "git diff --name-only <parent> <cand> -- prototypes/v1/tests == exactly 3 paths", "integration tests are mixed into the src set")
def c08():
    got = sorted_names("--", "prototypes/v1/tests")
    return got == TESTS3, f"observed={got}"


@check("C09", "git diff --name-only <parent> <cand> -- prototypes/v1/platform == exactly 3 paths", "platform allowlist is incomplete")
def c09():
    got = sorted_names("--", "prototypes/v1/platform")
    return got == PLATFORM3, f"observed={got}"


@check("C10", "whole-repo diff == 12 paths == src6 union tests3 union platform3 (no 13th)", "an undeclared production change is present")
def c10():
    got = sorted_names()
    union = sorted(SRC6 + TESTS3 + PLATFORM3, key=lambda s: s.encode())
    return (len(got) == 12) and (got == union), f"observed({len(got)})={got}"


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
@check("C17", "void_conditions has 10 items with no 5xx; fail_conditions has all four 5xx/unknown classes; 429 is void[1]", "fail-open path still lets a 5xx leg be rerun as void")
def c17():
    c = jload("criteria.json")
    vc = jget(c, "performance.void_conditions")
    fc = jget(c, "performance.fail_conditions")
    rr = jget(c, "performance.verdict_rules.retest_rule")
    sc28 = jget(c, "self_consistency.checked.SC-28.ruling")
    bad = []
    if len(vc) != 10:
        bad.append(f"void len={len(vc)}")
    for item in vc:
        for token in ["outcome_unknown", "502", "503", "audit_unavailable"]:
            if token in item:
                bad.append(f"void item mentions {token}")
    if "429" not in vc[1]:
        bad.append("void[1] is not the 429 item")
    f0 = fc[0] if fc else ""
    for token in ["outcome_unknown", "502", "503", "audit_unavailable", "FAIL", "不是 void"]:
        if token not in f0:
            bad.append(f"fail_conditions[0] missing {token}")
    if "void_conditions[1]" not in rr:
        bad.append("retest_rule does not reference void_conditions[1]")
    if "void_conditions[1]" not in sc28 or "fail_conditions" not in sc28:
        bad.append("SC-28 not updated")
    return len(bad) == 0, f"bad={bad}"


# ---------------------------------------------------------------- C18
@check("C18", "CR-4e single action path: calibration has no kill -9, formal has no errors/elapsed requirement, no 再 SIGCONT", "the construction still demands two mutually exclusive follow-up actions")
def c18():
    c = jload("criteria.json")
    cp = jget(c, "correctness.construction_probe.items.CP-CR4E")
    cr = jget(c, "correctness.crash_recovery.items.CR-4.cr4e_construction")
    calib = " ".join(cp["commands"]) + " " + " ".join(cr["calibration"]["procedure"])
    formal = " ".join(cr["formal"]["procedure"]) + " " + " ".join(cr["formal"]["assertions"])
    docs = {n: text(n) for n in DOCS}
    live_fields = jstr(cp) + " " + jstr(cr)
    bad = []
    if "kill -9" in calib:
        bad.append("calibration mentions kill -9")
    if "保持 STOP" not in calib:
        bad.append("calibration does not keep STOP")
    if "kill -9" not in formal:
        bad.append("formal leg has no kill -9")
    for token in ["errors≥1", "errors ≥ 1", "200000", "elapsed_us"]:
        if token in formal:
            bad.append(f"formal still requires {token}")
    for token in ["再 SIGCONT", "再恢复 authority"]:
        if token in live_fields:
            bad.append(f"criteria live CR-4e text still says {token}")
    for name, body in docs.items():
        for token in ["再 SIGCONT", "再恢复 authority"]:
            if token in body:
                bad.append(f"{name} still says {token}")
    for name in ["protocol.md", "adversarial.md", "freeze.txt"]:
        body = docs[name]
        if "标定" not in body:
            bad.append(f"{name}: no calibration/formal separation")
    return len(bad) == 0, f"bad={bad}"


# ---------------------------------------------------------------- C19
@check("C19", "CP-CR4E.success_criteria == calibration.success_criteria; calibration proves sampling/quiet/blocking; formal proves t_kill<t_cont and <=60ms", "literal execution would yield CONSTRUCTION_FAILED, or the evidence chain is incomplete")
def c19():
    c = jload("criteria.json")
    cp = jget(c, "correctness.construction_probe.items.CP-CR4E")
    cr = jget(c, "correctness.crash_recovery.items.CR-4.cr4e_construction")
    cal = cr["calibration"]["success_criteria"]
    fa = " ".join(cr["formal"]["assertions"])
    bad = []
    if cp["success_criteria"] != cal:
        bad.append("CP-CR4E.success_criteria != calibration.success_criteria")
    cj = " ".join(cal)
    for token in ["中位 ≤40 ms", "p95 ≤60 ms", "静默普查", "polled==1", "errors≥1", "revoked==0",
                  "elapsed_us≥200000", "command=get_database_state", "error_or_early_return",
                  "duration_ns≥200000000"]:
        if token not in cj:
            bad.append(f"calibration missing {token}")
    for token in ["t_kill < t_cont", "t_kill_done < t_cont", "t_kill_request − t_inc ≤ 60 ms", "P_kill == P_inc"]:
        if token not in fa:
            bad.append(f"formal assertions missing {token}")
    return len(bad) == 0, f"bad={bad}"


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
    return len(bad) == 0, f"bad={bad}"


# ---------------------------------------------------------------- C27
@check("C27", "freeze.txt: revision=4, supersedes rev3, four zero/false lines, no self hash, landing rule present", "frozen chain broken or the self-reference rule violated")
def c27():
    ft = text("freeze.txt")
    own = sha256_of_bytes(show(f"{D}/freeze.txt"))
    bad = []
    for token in ["revision=4", "supersedes_freeze_sha256=eead80bf6a5c630df5a1b086af9f8d68ecd7df47cf2ab522cb06b41a43bbe7db",
                  "supersedes_commit=39c7fbca912596f25e798d03413b39908e2040ab",
                  "measurement_legs_at_freeze=0", "performance_legs_started=false",
                  "gate0_started=false", "construction_probe_started=false",
                  "唯一文件名", "verification-r83-rev4.md"]:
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
@check("C30", "no verification-report.md in the evidence dir; rev4 report name is verification-r83-rev4.md; all evidence under the dir", "generic report name reused and overwrote evidence (facts F-73)")
def c30():
    tree = git("ls-tree", "-r", "--name-only", REV, "--", f"{D}/").decode().split("\n")
    tree = [x for x in tree if x]
    bad = []
    for p in tree:
        if os.path.basename(p) == "verification-report.md":
            bad.append(f"forbidden file {p}")
        if not p.startswith(D + "/"):
            bad.append(f"path outside evidence dir: {p}")
    ft = text("freeze.txt")
    if "verification-r83-rev4.md" not in ft:
        bad.append("freeze.txt does not name the rev4 report")
    proto = text("protocol.md")
    if "`/tmp` 只作中转" not in proto:
        bad.append("protocol.md does not restrict /tmp to transit")
    return len(bad) == 0, f"files={len(tree)} bad={bad}"


# ---------------------------------------------------------------- C31
@check("C31", "no hardcoded 'CHECK <id> PASS' in checks.sh/check.py; every PASS log line has EXPECT and OBSERVED", "back to a hand-written PASS table (rev3 section 18)")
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
        logs = [os.path.join(OUT, x) for x in sorted(os.listdir(OUT)) if x.startswith("C") and x.endswith(".log")]
    if not logs:
        for p in git("ls-tree", "-r", "--name-only", REV, "--", f"{D}/checks/raw/").decode().split("\n"):
            if p.endswith(".log"):
                logs.append(p)
    files_scanned = 0
    for path in logs:
        if os.path.isabs(path):
            body = open(path, encoding="utf-8").read()
        else:
            body = show(path).decode()
        files_scanned += 1
        has_exp = "EXPECT:" in body
        has_obs = "OBSERVED:" in body
        for ln in body.split("\n"):
            if re.match(r"^RESULT: C[0-9]{2} PASS$", ln):
                if not (has_exp and has_obs):
                    bad.append(f"{os.path.basename(path)} has PASS without EXPECT/OBSERVED")
    return len(bad) == 0, f"source={'OUT' if OUT else 'REV'} bad={bad}"


# ---------------------------------------------------------------- C32
@check("C32", "registry is exactly C01..C36; CHECK-SUMMARY (when present) reports registered==emitted==36 fail==0", "a check was skipped or an unregistered check ran")
def c32():
    ids = [c["id"] for c in CHECKS]
    exp = [f"C{i:02d}" for i in range(1, 37)]
    bad = []
    if ids != exp:
        bad.append(f"registry={ids}")
    summary = None
    if OUT and os.path.exists(os.path.join(OUT, "CHECK-SUMMARY")):
        summary = open(os.path.join(OUT, "CHECK-SUMMARY"), encoding="utf-8").read()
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
            if not (r == 36 and e == 36 and f == 0):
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
@check("C35", "every JSON path changed between rev3 and rev4 is inside the declared whitelist; gates/retention/arms/sample sizes unchanged", "undeclared change smuggled in (possible threshold/sample relaxation)")
def c35():
    a = jload("criteria.json", REV3)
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
        "freeze_revision", "freeze", "revision_4", "revision_log.revision_4",
        "revision_log.revision_3.non_blocking",
        "revision_3.numeric_authority.status", "revision_3.numeric_authority.superseded_by",
        "correctness.gate0.gates.G0-2.assert", "correctness.gate0.gates.G0-2.data_source",
        "correctness.adversarial.items.AM-5.expiry_marker_note.two_readings",
        "correctness.adversarial.items.AM-12.fail_if", "correctness.adversarial.items.AM-12.pass_function",
        "correctness.adversarial.items.AM-12.binary_identity_note.how",
        "correctness.construction_probe.items.CP-CR4E",
        "correctness.construction_probe.items.CP-CR2.commands[1]",
        "correctness.crash_recovery.items.CR-4.cr4e_construction",
        "performance.void_conditions", "performance.fail_conditions", "performance.void_condition_index_note",
        "performance.void_procedure", "performance.verdict_rules.retest_rule",
        "self_consistency.checked.SC-25", "self_consistency.checked.SC-26",
        "self_consistency.checked.SC-27", "self_consistency.checked.SC-28",
        "known_gaps.KG-3", "known_gaps.KG-6", "known_gaps.KG-15",
        "criteria_defect_fixes.FIX-3.addresses", "criteria_defect_fixes.FIX-3.r83_rule",
        "identity.binaries.platform_candidate.build",
    ]
    def permitted(p):
        for w in whitelist:
            if p == w or p.startswith(w + ".") or p.startswith(w + "["):
                return True
        return False
    outside = [p for p in changes if not permitted(p)]
    return len(outside) == 0, f"changed_paths={len(changes)} outside_whitelist={outside}"


# ---------------------------------------------------------------- C36
@check("C36", "negative control on rev3: group A and B FAIL, group C PASS", "a check is insensitive to the known defects, or too strict")
def c36():
    group_a = ["C07", "C11", "C13", "C15", "C16", "C17", "C18", "C19", "C20", "C22", "C23", "C24"]
    group_b = ["C03", "C27", "C28", "C29", "C30", "C31"]
    group_c = ["C01", "C02", "C04", "C05", "C06", "C08", "C09", "C10", "C12", "C33"]
    env = dict(os.environ)
    env["REV"] = REV3
    env["OUT"] = ""
    bad = []
    observed = {}
    for cid in group_a + group_b + group_c:
        p = subprocess.run([sys.executable, os.path.join(HERE, "check.py"), cid],
                           capture_output=True, env=env)
        observed[cid] = "PASS" if p.returncode == 0 else "FAIL"
    for cid in group_a + group_b:
        if observed[cid] != "FAIL":
            bad.append(f"{cid} did not go red on rev3")
    for cid in group_c:
        if observed[cid] != "PASS":
            bad.append(f"{cid} went red on rev3 (over-strict)")
    summary = " ".join(f"{k}={v}" for k, v in observed.items())
    return len(bad) == 0, summary + ("" if not bad else " || " + "; ".join(bad))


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
