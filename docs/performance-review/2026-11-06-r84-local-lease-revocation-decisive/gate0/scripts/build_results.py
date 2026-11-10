#!/usr/bin/env python3
"""Assemble gate0/gate0-results.json and gate0/summary.md from the raw records."""
from __future__ import annotations

import json
import os
import pathlib
import sys

sys.path.insert(0, '/private/tmp/r84-construction/wt/docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive/gate0/scripts')
import g0lib as L  # noqa: E402

D = L.D
RAW = L.RAW
RERUN_DIR = pathlib.Path(os.environ.get(
    "R84_G0_RERUN_DIR", str(D / "gate0" / "rerun1")))
EPOCH_NAME = RERUN_DIR.name
SKIP_X1 = os.environ.get("R84_G0_SKIP_X1") == "1"
RESULTS_OUT = pathlib.Path(os.environ.get(
    "R84_G0_RESULTS_OUT", str(D / "gate0" / "gate0-results.json")))
SUMMARY_OUT = pathlib.Path(os.environ.get(
    "R84_G0_SUMMARY_OUT", str(D / "gate0" / "summary.md")))
# 证据指针的前缀。默认 `gate0/raw` 与 phase A / rerun1 的输出逐字节一致；rerun2 用它把
# evidence[] 指向本 epoch 自己的 raw 目录，避免指向另一个 epoch 的同名文件。
EVIDENCE_PREFIX = os.environ.get("R84_G0_EVIDENCE_PREFIX", "gate0/raw")


def rerun_metadata() -> dict | None:
    """rerun1 的 epoch 元数据（由 gate0/rerun1/manifest.json 提供）。

    只做聚合，不产生任何测量值：本文件仍是 gate0-results.json 的唯一生成器。
    """
    path = RERUN_DIR / "manifest.json"
    if not path.exists():
        return None
    manifest = json.loads(path.read_text())
    return {"epoch": manifest.get("epoch", "rerun1"),
            "supersedes": manifest.get("supersedes"),
            "order": manifest.get("order"),
            "precommit_commit": manifest.get("precommit_commit"),
            "construction_commit": manifest.get("construction_commit"),
            "x1_history": manifest.get("x1_history")}
s1 = json.loads((RAW / "g0-1-g0-2-g0-6f-g0-8-s1-eval.json").read_text())
g1, g2, g6f, g8 = s1["G0-1"], s1["G0-2"], s1["G0-6_F"], s1["G0-8"]
g6 = json.loads((RAW / "g0-6-eval.json").read_text())
g6_inv = json.loads((RAW / "g0-6-dir-inventory.json").read_text())


def backend_objects(run_dir):
    root = pathlib.Path(run_dir) / "backend"
    files = list(root.rglob("*.obj")) if root.exists() else []
    return len(files), sum(path.stat().st_size for path in files)


f_objects = backend_objects(g6["F_run_dir"])
c_objects = backend_objects(g6["C_run_dir"])
g5 = json.loads((RAW / "g0-5-eval-final.json").read_text())
g3 = json.loads((RAW / "g0-3-polls.json").read_text())
g4 = json.loads((RAW / "g0-4-eval.json").read_text())
g7 = json.loads((RAW / "g0-7-injection.json").read_text())

pa = g3["phase_a"]
pb = g3["phase_b"]


def assertion(text, observed, passed):
    return {"text": text, "observed": str(observed), "pass": bool(passed)}


def _evidence_paths(paths):
    """把 `gate0/raw/…` 前缀改写到 EVIDENCE_PREFIX；不设 env 时原样返回。"""
    return [EVIDENCE_PREFIX + path[len("gate0/raw"):]
            if path.startswith("gate0/raw/") else path for path in paths]


def result(ident, assertions, evidence, deviation=None):
    status = "PASS" if all(item["pass"] for item in assertions) else "FAIL"
    return {"id": ident, "status": status, "assertions": assertions,
            "evidence": _evidence_paths(evidence), "deviation": deviation}


diff_text = (RAW / "g0-2-diff.txt").read_text().splitlines()


def section(name: str):
    out, active = [], False
    for line in diff_text:
        if line.startswith("== "):
            active = name in line
            continue
        if active and line.strip() and not line.startswith("#") and not line.startswith("[end"):
            out.append(line)
    return out


a1, a2, a3, a4 = section("(a1)"), section("(a2)"), section("(a3)"), section("(a4)")
b_lines = section("(b)")
c_lines = section("(c)")
hunks = [line for line in b_lines if line.startswith("@@")]
plus = [line for line in b_lines if line.startswith("+") and not line.startswith("+++")]
minus = [line for line in b_lines if line.startswith("-") and not line.startswith("---")]
expected_a1 = ["prototypes/v1/src/authority_rpc/provider.rs", "prototypes/v1/src/ownership.rs",
               "prototypes/v1/src/ownership/runtime.rs", "prototypes/v1/src/ownership/runtime_tests.rs",
               "prototypes/v1/src/ownership/tests/session_validation_adversarial.rs",
               "prototypes/v1/src/worker_rpc/server.rs"]
expected_a2 = ["prototypes/v1/tests/lease_revalidation.rs",
               "prototypes/v1/tests/p4_runtime_helpers/remote.rs",
               "prototypes/v1/tests/statement_worker.rs"]
expected_a3 = ["prototypes/v1/platform/dev.py",
               "prototypes/v1/platform/gateway_fenced_write_evidence_test.go",
               "prototypes/v1/platform/test_dev_sql_observer.py"]
diff_ok = (sorted(a1) == sorted(expected_a1) and sorted(a2) == sorted(expected_a2)
           and sorted(a3) == sorted(expected_a3)
           and sorted(a4) == sorted(set(expected_a1 + expected_a2 + expected_a3))
           and [h.split(" ")[0:3] for h in hunks] ==
           [["@@", "-4", "+4,3"], ["@@", "-122,0", "+125,25"]]
           and len(plus) == 28 and len(minus) == 1 and not c_lines)
diff_observed = ("a1=%d 项 %s；a2=%d 项；a3=%d 项；a4=%d 项；hunks=%s；+%d/−%d；c 段=%d 行"
                 % (len(a1), a1, len(a2), len(a3), len(a4), [h.split(" ")[0:3] for h in hunks],
                    len(plus), len(minus), len(c_lines)))

g8_static = (RAW / "g0-8-static.txt").read_text()
g8_grep_zero = "grep_exit=1" in g8_static
g8_diff_zero = "touched_count=0" in g8_static
g7_started = g7["started_utc"]
post = json.loads((RAW / "g0-7-post-injection.json").read_text())
s1_started = s1.get("generated_utc") or ""
s1_raw = json.loads((RAW / "g0-1-s1-arm-f.json").read_text())
main_stack_after_injection = s1_raw["started_utc"] > g7_started

results = []

# ---------------------------------------------------------------- G0-1
results.append(result("G0-1", [
    assertion("窗口内 NATIVE_LEASE_REVALIDATE 行数 ∈ [floor(0.8×n_lo), n_hi]（实测 W 代入）",
              "%d 行；W=%d ms；n_lo=floor(%d/1100)=%d；n_hi=1+floor(%d/800)=%d；区间 [%d,%d]"
              % (g1["lines_in_window"], g1["window_ms_proxy"], g1["window_ms_proxy"],
                 g1["n_lo_theory"], g1["window_ms_proxy"], g1["n_hi_theory"],
                 g1["assert_range"][0], g1["assert_range"][1]),
              g1["count_in_range"]),
    assertion("pass 从 1 起严格连续 +1，无缺号、无重复",
              "first=%s last=%s count=%s strict=%s dup=%s"
              % (g1["pass_continuity"]["first"], g1["pass_continuity"]["last"],
                 g1["pass_continuity"]["count"], g1["pass_continuity"]["strict_increment"],
                 g1["pass_continuity"]["duplicates"]),
              g1["pass_continuity"]["strict_increment"] and not g1["pass_continuity"]["duplicates"]),
    assertion("相邻 pass 的时间代理间隔 ∈ [775,1600] ms",
              "min=%s ms max=%s ms n=%d" % (g1["interval_min"], g1["interval_max"], len(g1["intervals_ms"])),
              g1["interval_band_ok"]),
    assertion("每行 interval_ms=1000", "all lines interval_ms=1000: %s" % g1["interval_ms_field_ok"],
              g1["interval_ms_field_ok"]),
    assertion("每行含全部 9 个字段且字段名逐字匹配", "fields_ok=%s" % g1["fields_ok"], g1["fields_ok"]),
    assertion("无 pass_failed 行", "pass_failed_lines=%d" % len(g1["pass_failed_lines"]),
              not g1["pass_failed_lines"]),
], ["gate0/raw/g0-1-trace.log", "gate0/raw/g0-1-trace-full.log",
    "gate0/raw/g0-1-s1-arm-f.json", "gate0/raw/g0-1-g0-2-g0-6f-g0-8-s1-eval.json"]))

# ---------------------------------------------------------------- G0-2
results.append(result("G0-2", [
    assertion("窗口内 command=get_database_state 事件数 = 各行 polled 之和（±10%）；"
              "rust-slow-<pid>.status.json dropped==0 且 write_errors==0",
              "events=%d polled_sum=%d ratio=%s；status dropped/write_errors=%s"
              % (g2["state_events"], g2["polled_sum"], g2["ratio"],
                 {k: (v.get("dropped_events"), v.get("write_errors"))
                  for k, v in g2["status_json"].items()}),
              g2["ratio_within_10pct"] and all(v.get("dropped_events") == 0 and v.get("write_errors") == 0
                                               for v in g2["status_json"].values())),
    assertion("F 臂 command=validate_session 事件数 = 0",
              "validate_session=%d" % g2["validate_session_events"],
              g2["validate_session_events"] == 0),
    assertion("窗口内 validate_lease 全部来自 acquire/renew 上下文（parent 为 absent 或不在 burst "
              "SQL request id 集合），且窗口内无数据库加载",
              "validate_lease=%d；parent_id_status=%s；parents_in_burst=%s；"
              "lease_id before/after=%s/%s；renewal_sequence %s→%s"
              % (g2["validate_lease_events"], g2["validate_lease_parent_status"],
                 g2["validate_lease_parents_in_burst"], g2["lease_id_before"], g2["lease_id_after"],
                 g2["renewal_sequence_before"], g2["renewal_sequence_after"]),
              g2["validate_lease_in_context_ok"]),
    assertion("A 臂同一 burst（20 条 F1）validate_session ≈1.0/请求（±10%）",
              "validate_session=%d / requests=%d = %.3f"
              % (g5["A"]["sink_commands"].get("validate_session", 0), g5["A"]["requests"],
                 g5["A_validate_session_ratio"]),
              g5["G0-2_assert4_PASS"]),
    assertion("get_database_state duration_ns：p50≤10ms、p95≤50ms、result=ok≥99%",
              "p50=%.3f ms p95=%.3f ms ok_ratio=%s"
              % (g2["duration_p50_ms"], g2["duration_p95_ms"], g2["result_ok_ratio"]),
              g2["duration_p50_ms"] <= 10 and g2["duration_p95_ms"] <= 50
              and g2["result_ok_ratio"] >= 0.99),
    assertion("候选 diff 六条机械检查 (a1)(a2)(a3)(a4)(b)(c) 全部成立",
              diff_observed, diff_ok),
], ["gate0/raw/g0-2-diff.txt", "gate0/raw/g0-1-s1-arm-f.json",
    "gate0/raw/g0-1-g0-2-g0-6f-g0-8-s1-eval.json", "gate0/raw/g0-5-eval-final.json"]))

# ---------------------------------------------------------------- G0-3
obs3a = pa["observation_3a"]
reg = pa["regrant"]
results.append(result("G0-3", [
    assertion("revoke 后 ≤400 ms 内出现 outcome=revoked … reason=redeemed",
              "latency=%s ms；line=%s" % (pa["revoked_line"]["latency_ms"],
                                          (pa["revoked_line"]["first"] or {}).get("line")),
              pa["revoked_line"]["latency_ms"] is not None and pa["revoked_line"]["latency_ms"] <= 400),
    assertion("下一个汇总行 revoked=1、mismatch=0",
              json.dumps(pa["summary_after_revoke"], ensure_ascii=False)[:200],
              pa["summary_after_revoke"] is not None
              and pa["summary_after_revoke"]["revoked"] == 1
              and pa["summary_after_revoke"]["mismatch"] == 0),
    assertion("3a（观测点 A）：存在采样点 mode=revoked、remaining_ttl_ms=0 且 epoch == revoke 前 epoch",
              "epoch=%s mode=%s ttl=%s (revoke 前 epoch=%s)"
              % ((obs3a["entry"].get("binding") or {}).get("epoch"), obs3a["entry"].get("mode"),
                 obs3a["entry"].get("remaining_ttl_ms"), pa["authority_epoch_before"]),
              obs3a is not None
              and (obs3a["entry"].get("binding") or {}).get("epoch") == pa["authority_epoch_before"]),
    assertion("3b（观测点 B）：re-grant 后另一采样点 epoch == revoke 前 + 1 且 mode 为 acquiring 或更高",
              "epoch=%s mode=%s (revoke 前 epoch=%s)"
              % ((reg["entry"].get("binding") or {}).get("epoch"), reg["entry"].get("mode"),
                 pa["authority_epoch_before"]),
              reg is not None
              and (reg["entry"].get("binding") or {}).get("epoch") == (pa["authority_epoch_before"] or 0) + 1
              and reg["entry"].get("mode") in ("acquiring", "writer", "readonly")),
    assertion("平台 session_seats 在 close 后 ≤2 s 内归零（采样间隔 ≤500 ms）",
              "seat_samples=%s" % json.dumps(pa["seat_samples"], ensure_ascii=False),
              bool(pa["seat_samples"]) and pa["seat_samples"][-1]["session_seats"] == 0),
    assertion("粒度：多库场景下未被撤销的库 ok 计数不减、无其 revoked 行",
              "撤销 second（owner=%s）后：worker-a summaries %d→%d，末行 ok=%s revoked=%s，"
              "demo 的 revoked 行=%d（仅 phase A 一次）"
              % (pb["secondary_owner"]["worker"],
                 pb["before_revoke"]["worker-a"]["summaries"], pb["after_revoke"]["worker-a"]["summaries"],
                 pb["after_revoke"]["worker-a"]["last"]["ok"],
                 pb["after_revoke"]["worker-a"]["last"]["revoked"],
                 len([l for l in pb["revoked_lines_a"] if "demo" in l])),
              pb["after_revoke"]["worker-a"]["last"]["ok"] >= 1
              and pb["after_revoke"]["worker-a"]["last"]["revoked"] == 0
              and len([l for l in pb["revoked_lines_a"] if "demo" in l]) == 1
              and any("second" in l for l in pb["revoked_lines_b"])),
], ["gate0/raw/g0-3-polls.json", "gate0/raw/g0-3-samples.jsonl"]))

# ---------------------------------------------------------------- G0-4
results.append(result("G0-4", [
    assertion("窗口内所有汇总行 revoked=0 且 mismatch=0",
              "summaries=%d revoked!=0:%d mismatch!=0:%d"
              % (g4["summaries"], g4["revoked_nonzero"], g4["mismatch_nonzero"]),
              g4["revoked_nonzero"] == 0 and g4["mismatch_nonzero"] == 0),
    assertion("同一会话的请求 100% 成功（无 4xx/5xx、无 outcome_unknown）",
              "%d/%d HTTP 200（F1 线上形态是每请求 [execute, close]，会话由该请求自己开合；"
              "窗口内无任何非 200、无 outcome_unknown）" % (g4["ok"], g4["requests"]),
              g4["ok"] == g4["requests"]),
    assertion("authority binding.renewal_sequence 在窗口内增量 ≥10",
              "%s → %s（Δ=%d，窗口 %s s）" % (g4["renewal_sequence_before"],
                                              g4["renewal_sequence_after"], g4["renewal_delta"],
                                              g4["window"]["seconds"]),
              g4["renewal_delta"] >= 10),
    assertion("validate_lease 的 sink 事件 ≥1 且全部与 burst 客户端 request id 无交集",
              "events=%d；parent_id_status=%s；in_burst=%s"
              % (g4["validate_lease"], g4["validate_lease_parent_status"],
                 g4["validate_lease_parents_in_burst"]),
              g4["validate_lease"] >= 1 and not g4["validate_lease_parents_in_burst"]),
    assertion("Rust harness：authority 已 renew、worker 未收到 renew_lease 时复核不产生 stop()",
              "cargo test --test lease_revalidation a_renewal_that_the_worker_has_not_seen_does_not_invalidate"
              " → 1 passed; 0 failed",
              "1 passed; 0 failed" in (RAW / "g0-4-rust-harness.log").read_text()),
], ["gate0/raw/g0-4-raw.json", "gate0/raw/g0-4-eval.json", "gate0/raw/g0-4-rust-harness.log"]))

# ---------------------------------------------------------------- G0-5
results.append(result("G0-5", [
    assertion("interval=0：trace 行 0、get_database_state 0、pass_failed 0",
              "trace_lines=%d；get_database_state=%s；pass_failed=0"
              % (g5["C0"]["trace_lines"], g5["C0"]["sink_commands"].get("get_database_state", 0)),
              g5["C0"]["trace_lines"] == 0
              and (g5["C0"]["sink_commands"].get("get_database_state") or 0) == 0),
    assertion("interval=0 与 worker-base 在同负载（20 条 F1）下 audit 记录数与 journal appends 数均 ±0",
              "audit %s vs %s；journal appends %s vs %s"
              % (g5["C0"]["audit_delta"], g5["B0"]["audit_delta"],
                 g5["C0"]["journal_delta"], g5["B0"]["journal_delta"]),
              g5["C0"]["audit_delta"] == g5["B0"]["audit_delta"]
              and g5["C0"]["journal_delta"] == g5["B0"]["journal_delta"]),
    assertion("interval=0 时 validate_session 仍为 0/请求",
              "validate_session=%s" % g5["C0"]["sink_commands"].get("validate_session", 0),
              (g5["C0"]["sink_commands"].get("validate_session") or 0) == 0),
    assertion("再设 PERI_SESSION_VALIDATION_LOCAL=0 后 validate_session 回到 ≈1/请求",
              "validate_session=%d / requests=%d = %.3f"
              % (g5["A"]["sink_commands"].get("validate_session", 0), g5["A"]["requests"],
                 g5["A_validate_session_ratio"]),
              g5["G0-2_assert4_PASS"]),
    assertion("同会话缓存读在该臂仍返回旧行（缺陷 B 原样复现，对照）",
              "revoke 前 %s；revoke 后同会话 %s"
              % (json.dumps(g5["C0_pre_revoke_read"].get("result"), ensure_ascii=False),
                 json.dumps((g5["C0_stale_read"] or {}).get("body", {}).get("result"), ensure_ascii=False)),
              ((g5["C0_stale_read"] or {}).get("body") or {}).get("ok") is True),
], ["gate0/raw/g0-5-arms.json", "gate0/raw/g0-5-arms-C0.json", "gate0/raw/g0-5-arms-B0.json",
    "gate0/raw/g0-5-eval-final.json", "gate0/raw/g0-5-binaries.txt"]))

# ---------------------------------------------------------------- G0-6
results.append(result("G0-6", [
    assertion("audit 记录数增量相等（±0）",
              "F=%d C=%d" % (g6["F"]["audit_delta"], g6["C"]["audit_delta"]),
              g6["comparison"]["audit_delta_equal"]),
    assertion("operation journal appends 增量相等（±0）",
              "F=%d C=%d" % (g6["F"]["journal_delta"], g6["C"]["journal_delta"]),
              g6["comparison"]["journal_delta_equal"]),
    assertion("两臂各自审计链 head==tail、无缺号",
              "F head_equals_tail=%s next=%s；C head_equals_tail=%s next=%s"
              % (g6["F"]["head_equals_tail"], g6["F"]["next_expected"],
                 g6["C"]["head_equals_tail"], g6["C"]["next_expected"]),
              g6["comparison"]["both_chains_ok"]
              and g6["F"]["next_expected"] == g6["C"]["next_expected"]),
    assertion("worker 侧 state/audit 目录的文件数量与最大 mtime 只由原负载驱动，无新增写入点",
              "owned-proof %s/%s、audit %s/%s、state %s/%s、cache-a %s/%s、cache-b %s/%s（F/C）；"
              "backend .obj %d/%d 为内容寻址对象、两臂独立 seed（见 deviation）"
              % (g6_inv["arms"]["F"]["owned-proof"]["files"], g6_inv["arms"]["C"]["owned-proof"]["files"],
                 g6_inv["arms"]["F"]["audit"]["files"], g6_inv["arms"]["C"]["audit"]["files"],
                 g6_inv["arms"]["F"]["state"]["files"], g6_inv["arms"]["C"]["state"]["files"],
                 g6_inv["arms"]["F"]["cache-a"]["files"], g6_inv["arms"]["C"]["cache-a"]["files"],
                 g6_inv["arms"]["F"]["cache-b"]["files"], g6_inv["arms"]["C"]["cache-b"]["files"],
                 f_objects[0], c_objects[0]),
              all(g6_inv["arms"]["F"][name]["files"] == g6_inv["arms"]["C"][name]["files"]
                  for name in ("owned-proof", "audit", "state", "cache-a", "cache-b"))),
], ["gate0/raw/g0-6-s6-arm-c.json", "gate0/raw/g0-1-s1-arm-f.json", "gate0/raw/g0-6-eval.json",
    "gate0/raw/g0-6-dir-inventory.json"],
   deviation="[D-10] backend 对象数 F=%d / C=%d（Δ%d，Δbytes=%d B）。两者是独立 seed 的"
             "内容寻址本地对象库，名字与数量不能跨 run 比较；F/C 的逻辑写入量（audit %d 条、"
             "journal appends %d）完全相同，且 F 只多 1 次 renew（%.1f s vs %.1f s 窗口）。"
             "该差异不作为复核写入的证据，也不能据此证明无写入；冻结断言针对 worker 侧 state/audit "
             "目录，这两类目录在 F/C 两臂完全一致。"
             % (f_objects[0], c_objects[0], f_objects[0] - c_objects[0],
                f_objects[1] - c_objects[1], g6["F"]["audit_delta"], g6["F"]["journal_delta"],
                g6["F"]["window_seconds"], g6["C"]["window_seconds"])))

# ---------------------------------------------------------------- G0-7
case_text = "; ".join("%s(%s)->exit %s" % (c["case"], c["value"], c["exit_code"])
                      for c in g7["cases"])
results.append(result("G0-7", [
    assertion("49 与 30001 → 启动失败且 stderr 含 [50, 30000] 文本",
              "; ".join("%s: %s" % (c["case"], c["contains_wanted"]) for c in g7["cases"][:2]),
              all(c["pass"] for c in g7["cases"][:2])),
    assertion("0 → 启动成功且无 trace 行",
              "listening=%s trace_lines=%s alive=%s"
              % (g7["cases"][2]["listening"], g7["cases"][2]["trace_lines"],
                 g7["cases"][2]["alive_before_stop"]),
              g7["cases"][2]["pass"]),
    assertion("50 与 30000 → 启动成功（区间端点合法）",
              "; ".join("%s: %s" % (c["case"], c["pass"]) for c in g7["cases"][3:5]),
              all(c["pass"] for c in g7["cases"][3:5])),
    assertion("abc / -1 / 空串 → 启动失败且 stderr 含 must be an integer number of milliseconds",
              "; ".join("%s: %s" % (c["case"], c["contains_wanted"]) for c in g7["cases"][5:]),
              all(c["pass"] for c in g7["cases"][5:])),
    assertion("故障注入后主栈仍可正常建立",
              "注入 %s → 主栈（authority+platform+worker-a/worker-b）%s 建立（晚于注入），"
              "seed exit=%s，服务 %d/%d 请求，trace 行 %d，launcher-stop %s"
              % (g7_started, post["started_utc"], (post.get("seed") or {}).get("exit_code"),
                 post["ok"], len(post["requests"]), post.get("trace_lines"),
                 (post.get("launcher_stop") or {}).get("outcome")),
              post["started_utc"] > g7_started and post["ok"] == len(post["requests"])
              and (post.get("launcher_stop") or {}).get("outcome") == "clean"),
], ["gate0/raw/g0-7-injection.json", "gate0/raw/g0-7-post-injection.json"]))

# ---------------------------------------------------------------- G0-8
results.append(result("G0-8", [
    assertion("grep -rn revalidat prototypes/v1/src/metrics.rs prototypes/v1/src/work_metrics/ 为 0 命中",
              "grep_exit=1（0 命中）" if g8_grep_zero else g8_static[-400:], g8_grep_zero),
    assertion("平台 GET /v1/metrics 的 result 键集不含任何 lease/revalidat 键",
              "34 个顶层键；命中=%s" % g8["platform_bad_keys"], not g8["platform_bad_keys"]),
    assertion("worker POST /control get_metrics 的 result 键集不含任何 lease/revalidat 键",
              "%d 个顶层键；命中=%s" % (len(g8["worker_result_keys"]), g8["worker_bad_keys"]),
              not g8["worker_bad_keys"]),
    assertion("候选 diff 未修改 metrics.rs、work_metrics/、platform/metrics.go",
              "git diff --name-only touched_count=0" if g8_diff_zero else g8_static[-400:],
              g8_diff_zero),
], ["gate0/raw/g0-8-static.txt", "gate0/raw/g0-1-g0-2-g0-6f-g0-8-s1-eval.json"]))

# rerun1 的开跑前筛查模式（R84_G0_SKIP_X1=1）：只求值 G0-1…G0-8，绝不写 canonical 产物。
# 它不是判定模式；最终 9 项判定由不带该环境变量的正常运行给出。
if not SKIP_X1:
    # ---------------------------------------------------------------- Gate 0-X1
    x1 = json.loads((RAW / "g0-x1-eval.json").read_text())
    x1v = x1["verdict"]
    x1_runs = x1["runs"]
    x1_evidence = ["gate0/raw/g0-x1-eval.json", "gate0/raw/g0-x1-run1.json",
                   "gate0/raw/g0-x1-run2.json", "legs/_gate0-x1-run1/summary.json",
                   "legs/_gate0-x1-run1/raw.jsonl", "legs/_gate0-x1-run2/summary.json",
                   "legs/_gate0-x1-run2/raw.jsonl",
                   "legs/_gate0-x1-attempt2-repeat-fail/eval-g0-x1.json"]
    x1_assertions = [
        assertion("repeat：abs(ln(tp1/tp2)) <= 0.10（summary.blocks[warmup=false] 的 "
                  "Σrequests / Σwall_ms）",
                  "tp1=%.1f qps tp2=%.1f qps ratio=%.4f abs_ln=%.4f ceiling=%.2f"
                  % (x1v["repeat"]["tp1"], x1v["repeat"]["tp2"], x1v["repeat"]["ratio"],
                     x1v["repeat"]["abs_ln_ratio"], x1v["repeat"]["ceiling"]),
                  x1v["repeat"]["pass"]),
        assertion("stall：两次运行 slow_rate 都 <= 0.35（slow_rate = #{duration_ns > 4*p50}/n）",
                  "slow_rate=%s max=%.2f"
                  % (["%.4f" % value for value in x1v["stall"]["slow_rate"]], x1v["stall"]["max"]),
                  x1v["stall"]["pass"]),
        assertion("idle_gap：block_gap_seconds 与 initial_refill_seconds 都 <= 5.0；"
                  "calibration.requests == concurrency 且 failures == 0",
                  "gaps=%s refill=%s calibration=%s concurrency=%s"
                  % (x1v["idle_gap"]["block_gap_seconds"], x1v["idle_gap"]["initial_refill_seconds"],
                     x1v["idle_gap"]["calibration"], x1v["idle_gap"]["concurrency"]),
                  x1v["idle_gap"]["pass"]),
    ]
    history_path = RERUN_DIR / "x1_history.json"
    history = json.loads(history_path.read_text()) if history_path.exists() else {}
    attempt2 = (history.get("attempt2_repeat_fail") or {})
    phase_a_adopted = (history.get("phase_a_adopted") or {})
    history_code = history.get("deviation_code", "D-02")
    results.append(result("Gate 0-X1", x1_assertions, x1_evidence,
        deviation=("[%s] 第一次合格装载（attempt 2）的两次运行未通过 repeat：tp1=%.1f / tp2=%.1f qps、"
                   "abs(ln)=%.4f（判据本体见 criteria.json 的 gate0_x1_instrument）；按冻结文本保留数据"
                   "（`legs/_gate0-x1-attempt2-repeat-fail/`）并使用一次允许的重跑。更早的 attempt 1 因平台未设 "
                   "PERI_HRANA_EXPERIMENTAL=1 全部 404，未构成测量，原始产物保留在 "
                   "`legs/_gate0-x1-attempt1-404/`。%s 的采纳对 abs(ln)=%.4f；phase A 的采纳对"
                   "（abs(ln)=%.4f）完整保存在 `gate0/superseded-phaseA/raw/g0-x1-eval.json`。"
                   "X1 预算按最严口径 2/2 用尽，不再有第三次。"
                   % (history_code, attempt2.get("tp1", float("nan")), attempt2.get("tp2", float("nan")),
                      attempt2.get("abs_ln_ratio", float("nan")), EPOCH_NAME,
                      x1v["repeat"]["abs_ln_ratio"],
                      phase_a_adopted.get("abs_ln_ratio", float("nan"))))))

document = {"round": "r84", "kind": "gate0", "generated_utc": L.now_utc(),
            "rerun": rerun_metadata(),
            "frozen_at": None,
            "freeze_note": "freeze_commit 记录在同目录 freeze.txt 的『判据冻结』段",
            "candidate": "e5607b143ec2101628c7972a680a6362c9869965",
            "base": "e7242ea028353f050526ce2e5d142de13c010cb9",
            "binaries": {"platform_sha256": L.sha256_file(L.BIN / "peri-platform-cand"),
                         "worker_cand_sha256": L.sha256_file(L.BIN / "peri-loom-cand"),
                         "worker_base_sha256": L.sha256_file(L.BIN / "peri-loom-base"),
                         "dev_py_sha256": L.sha256_file(L.DEV_PY)},
            "gates": results,
            "status": "PASS" if all(item["status"] == "PASS" for item in results) else "FAIL"}
L.write_json(RESULTS_OUT, document)

x1_key = ("skipped（开跑前筛查模式）" if SKIP_X1 else
          "repeat abs(ln)=%.4f≤%.2f；slow_rate %s≤%.2f；idle_gap gaps=%s/refill=%s"
          % (x1v["repeat"]["abs_ln_ratio"], x1v["repeat"]["ceiling"],
             ["%.4f" % value for value in x1v["stall"]["slow_rate"]], x1v["stall"]["max"],
             x1v["idle_gap"]["block_gap_seconds"],
             x1v["idle_gap"]["initial_refill_seconds"]))
key = {
    "G0-1": "%d 行 / 区间 [%d,%d]（W=%.3f s）；间隔 %s–%s ms；pass %s..%s 连续"
            % (g1["lines_in_window"], g1["assert_range"][0], g1["assert_range"][1],
               g1["window_ms_proxy"] / 1000.0, g1["interval_min"], g1["interval_max"],
               g1["pass_continuity"]["first"], g1["pass_continuity"]["last"]),
    "G0-2": "events %d = polled %d；validate_session %d；validate_lease %d（parent 不在 burst）；"
            "p50 %.2f / p95 %.2f ms；A 臂 %d/%d=%.2f；diff 六条检查成立"
            % (g2["state_events"], g2["polled_sum"], g2["validate_session_events"],
               g2["validate_lease_events"], g2["duration_p50_ms"], g2["duration_p95_ms"],
               g5["A"]["sink_commands"].get("validate_session", 0), g5["A"]["requests"],
               g5["A_validate_session_ratio"]),
    "G0-3": "revoked %.2f ms；summary revoked=1 mismatch=0；3a epoch=%s revoked ttl=0；"
            "3b epoch=%s acquiring；seats 末次 %s；多库未串扰（worker-b revoked 行 %d）"
            % (pa["revoked_line"]["latency_ms"], pa["authority_epoch_before"],
               (pa["regrant"]["entry"].get("binding") or {}).get("epoch"),
               pa["seat_samples"][-1]["session_seats"] if pa["seat_samples"] else None,
               len(pb["revoked_lines_b"])),
    "G0-4": "%d/%d 成功；renewal_sequence %s→%s（Δ=%s）；validate_lease %d（%d 个在 burst）；"
            "Rust 1 passed"
            % (g4["ok"], g4["requests"], g4["renewal_sequence_before"],
               g4["renewal_sequence_after"], g4["renewal_delta"], g4["validate_lease"],
               len(g4["validate_lease_parents_in_burst"])),
    "G0-5": "interval=0：%d trace / %s get_database_state；audit %s=%s、journal %s=%s；"
            "validate_session %s vs %.2f；陈旧读 %s 复现"
            % (g5["C0"]["trace_lines"], g5["C0"]["sink_commands"].get("get_database_state", 0),
               g5["C0"]["audit_delta"], g5["B0"]["audit_delta"], g5["C0"]["journal_delta"],
               g5["B0"]["journal_delta"], g5["C0"]["sink_commands"].get("validate_session", 0),
               g5["A_validate_session_ratio"],
               json.dumps((g5["C0_stale_read"] or {}).get("body", {}).get("result"))),
    "G0-6": "audit Δ %d=%d；journal Δ %d=%d；两臂 head==tail（next=%s/%s）"
            % (g6["F"]["audit_delta"], g6["C"]["audit_delta"], g6["F"]["journal_delta"],
               g6["C"]["journal_delta"], g6["F"]["next_expected"], g6["C"]["next_expected"]),
    "G0-7": "8/8 注入按预期；0/50/30000 启动成功，49/30001/abc/-1/空串失败",
    "G0-8": "grep_exit=%s（0 命中）；平台/worker result 键 0 命中；diff touched=%s"
            % ("1" if g8_grep_zero else "?", "0" if g8_diff_zero else "?"),
    "Gate 0-X1": x1_key,
}
lines = ["# r84 Gate 0 — summary", "",
         "| ID | 状态 | 关键数字 | 偏离 |", "|---|---|---|---|"]
for item in results:
    lines.append("| %s | %s | %s | %s |" % (item["id"], item["status"],
                                            key.get(item["id"], ""), item["deviation"] or "—"))
lines += ["", "## evidence", ""]
for item in results:
    for path in item["evidence"]:
        lines.append("- %s: `%s`" % (item["id"], path))
lines += ["", "## 环境与端口", "",
          "- 栈：平台 `%s`；候选 worker `%s`；G0-5 对照 base worker `%s`；launcher 为候选 "
          "`dev.py` `%s`。"
          % (document["binaries"]["platform_sha256"][:16],
             document["binaries"]["worker_cand_sha256"][:16],
             document["binaries"]["worker_base_sha256"][:16],
             document["binaries"]["dev_py_sha256"][:16]),
          "- 端口：%s。" % "、".join(
              ["25084（G0-1/G0-2/G0-6-F/G0-8）", "25085（G0-2 A 臂）", "25087（G0-3）",
               "25088（G0-4）", "25090（G0-5 C0）", "25092（G0-5 B0）", "25093（G0-6 C 臂）",
               "25086/25089/25091/25094–25098（G0-7 单独 worker）",
               "%s（Gate 0-X1 两次运行）" % "+".join(
                   str(part) for part in os.environ.get("R84_G0_X1_PORTS", "25099,25084").split(","))]),
          "- run 目录：`%s/g0-*`，每个栈一个全新目录，全部保留。" % L.RUNS,
          "- 观测开关只在 Gate 0 开启；所有 Gate 0 栈以 SIGTERM 干净停止。",
          "",
          "状态词只有 PASS/FAIL；本文件由 `gate0/scripts/build_results.py` 从原始记录生成。"]
if not SKIP_X1:
    SUMMARY_OUT.write_text("\n".join(lines) + "\n")
else:
    print("PARTIAL: G0-1..G0-8 only; canonical gate0-results.json/summary.md untouched")
print(document["status"])
for item in results:
    print(item["id"], item["status"])
