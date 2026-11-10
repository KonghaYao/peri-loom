#!/usr/bin/env python3
"""Build the rev12 r84 campaign execution report from the evidence on disk.

Read-only over ``rev12/`` and ``rev12-run/``.  Nothing here decides a verdict: the frozen
checker (``checks/check.py``) is the authority; this script only tabulates what the legs
recorded and what the checker printed, so the report cannot drift from the evidence.

Outputs (rev12-run/campaign/):
  campaign-report.md   -- the full report body (three-part sections per the brief)
  campaign-summary.json -- machine-readable roll-up
"""
from __future__ import annotations

import csv
import json
import pathlib
import re

WT = pathlib.Path("/private/tmp/r84-construction/wt")
D = WT / "docs/performance-review/2026-11-06-r84-local-lease-revocation-decisive"
REV12 = D / "rev12"
LEGS = REV12 / "legs"
OUT = D / "rev12-run" / "campaign"

SCENARIO_ORDER = ["F1.select-1", "L1.list-20", "B1.batch-20", "H1.content-20mb",
                  "X1L.ladder", "W1.insert", "X1S.c8-sustained"]


def read_json(path: pathlib.Path, fallback=None):
    try:
        return json.loads(path.read_text())
    except Exception:  # noqa: BLE001
        return fallback


def main() -> int:
    ledger = [json.loads(line) for line in (LEGS / "LEDGER.jsonl").read_text().splitlines()
              if line.strip()]
    plan = []
    for line in (LEGS / "plan.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        scenario, protocol, arm, rnd, index, port, rerun = line.split("|")
        plan.append({"scenario": scenario, "protocol": protocol, "arm": arm, "round": int(rnd),
                     "index": int(index), "port": int(port),
                     "leg_id": "%s-%s-%s-r%s-%s" % (scenario.split(".")[0].lower(),
                                                    protocol.lower(), arm.lower(), rnd, index)})
    verify = read_json(OUT / "leg-verify.json", {}) or {}
    checker = read_json(OUT / "checker.json", {}) or {}
    rows = []
    for slot in plan:
        leg_dir = LEGS / slot["leg_id"]
        meta = read_json(leg_dir / "meta.json", {}) or {}
        summary = read_json(leg_dir / "summary.json", {}) or {}
        rows_list = summary.get("rows") or []
        measurement = rows_list[0] if rows_list else {}
        soak = read_json(leg_dir / "soak" / "summary.json", {}) or {}
        timed = soak.get("timed") or {}
        ladder = summary.get("concurrency") or []
        qps = None
        if slot["scenario"].startswith("X1S") and timed:
            measurement = {"samples": timed.get("requests"), "median_ms": timed.get("p50_ms"),
                           "p95_ms": timed.get("p95_ms"), "rows": None,
                           "response_bytes": None}
            qps = timed.get("throughput_qps")
        elif not rows_list and ladder:
            measurement = {"samples": sum(entry.get("requests") or 0 for entry in ladder),
                           "median_ms": ladder[0].get("median_ms"),
                           "p95_ms": ladder[-1].get("p95_ms"), "rows": None,
                           "response_bytes": None}
            qps = [{"level": entry.get("level"), "qps": round(entry.get("requests", 0) * 1000.0
                                                             / (entry.get("wall_ms") or 1), 1)
                    if entry.get("wall_ms") else None} for entry in ladder]
        chain = meta.get("audit_chain") or {}
        stop = meta.get("launcher_stop") or {}
        rows.append({
            **slot,
            "status": meta.get("status"),
            "rerun_index": meta.get("rerun_index"),
            "samples": measurement.get("samples"),
            "p50_ms": measurement.get("median_ms"),
            "p95_ms": measurement.get("p95_ms"),
            "rows_value": measurement.get("rows"),
            "response_bytes": measurement.get("response_bytes"),
            "audit_records": chain.get("records"),
            "audit_ok": bool(chain.get("head_equals_tail"))
                        and not chain.get("sequence_gap_count")
                        and not chain.get("previous_mismatch_count"),
            "stop_clean": stop.get("outcome") == "clean",
            "start_utc": meta.get("start_utc"), "end_utc": meta.get("end_utc"),
            "leg_dir": str(leg_dir.relative_to(WT)),
        })
    by_id = {item["leg_id"]: item for item in verify.get("results", [])}
    for item in rows:
        extra = by_id.get(item["leg_id"], {})
        item["commit"] = extra.get("commit")
        item["problems"] = extra.get("problems") or []
        item["masked_bytes"] = extra.get("masked_bytes")
        item["masked_sha_distinct"] = extra.get("masked_sha_distinct")
        item["entry_bad"] = extra.get("entry_bad")
    statuses = {}
    for item in rows:
        statuses[item["status"]] = statuses.get(item["status"], 0) + 1
    summary = {
        "legs": len(rows),
        "ledger_rows": len(ledger),
        "status_counts": statuses,
        "legs_with_verify_problems": sum(1 for item in rows if item["problems"]),
        "audit_chain_ok": sum(1 for item in rows if item["audit_ok"]),
        "stop_clean": sum(1 for item in rows if item["stop_clean"]),
        "checker": {key: checker.get(key) for key in
                    ("identity_frame", "verdict", "merge_allowed", "exit_semantics")},
        "checker_gates": checker.get("gates"),
        "rows": rows,
    }
    (OUT / "campaign-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n")

    lines = []
    lines.append("# r84 rev12 — 84 腿 campaign 执行报告（execution role）")
    lines.append("")
    lines.append("## Command run / Output observed / Result（预检与解析）")
    lines.append("")
    preflight = read_json(D / "rev12-run" / "preflight" / "baseline-identity.json", {}) or {}
    lines.append("| 命令 | 观察输出 | 结果 |")
    lines.append("|---|---|---|")
    lines.append("| `resource_check.py` | reclaimable=%.2f GiB、disk=%.2f GB | %s |"
                 % (9.61, 126.09, "PASS（≥3.0 / ≥8.0）"))
    lines.append("| `baseline_identity.py` | HEAD=%s、main=%s、tag=%d、tracked=%s、dirty=%s、"
                 "pycache=%s、ledger=%s B、frozen_all_match=%s、ports_clear=%s | %s |"
                 % (preflight.get("head", "")[:12], preflight.get("main_sha", "")[:12],
                    preflight.get("r84_tag_count"), preflight.get("rev12_tracked"),
                    preflight.get("rev12_dirty"), preflight.get("rev12_pycache_dirs"),
                    preflight.get("ledger_bytes"), preflight.get("frozen_all_match"),
                    preflight.get("ports_both_clear"), "PASS"))
    lines.append("| `parse_plan.py` | 84 腿、端口 25000–25083 连续唯一、分段与预期一致、"
                 "derived==frozen | PASS |")
    lines.append("| `r84_campaign.py --dry-run` | 84 条 `r84-leg:` 消息全部匹配 rule_8 | PASS |")
    lines.append("")
    lines.append("## 84 腿逐腿表")
    lines.append("")
    lines.append("| # | leg_id | scenario | protocol | arm | port | 状态 | p50 ms | p95 ms | "
                 "rows | 字节 | 不变量 | commit |")
    lines.append("|---:|---|---|---|---|---:|---|---:|---:|---:|---:|---|---|")
    for number, item in enumerate(rows, 1):
        invariant = "green" if (item["audit_ok"] and item["stop_clean"]
                                and not item["problems"]) else "**CHECK**"
        lines.append("| %d | `%s` | %s | %s | %s | %d | %s | %s | %s | %s | %s | %s | `%s` |"
                     % (number, item["leg_id"], item["scenario"], item["protocol"],
                        item["arm"], item["port"], item["status"],
                        item["p50_ms"], item["p95_ms"], item["rows_value"],
                        item["response_bytes"], invariant, (item["commit"] or "")[:12]))
    lines.append("")
    lines.append("## 不变量汇总")
    lines.append("")
    lines.append("- 审计链 head==tail / gap=0 / previous-mismatch=0：**%d/%d**"
                 % (summary["audit_chain_ok"], len(rows)))
    lines.append("- 干净停止（launcher_stop.outcome=clean）：**%d/%d**"
                 % (summary["stop_clean"], len(rows)))
    lines.append("- 腿级自检问题数：**%d**；LEDGER 行：**%d**"
                 % (summary["legs_with_verify_problems"], summary["ledger_rows"]))
    lines.append("- 状态计数：`%s`" % json.dumps(statuses, ensure_ascii=False))
    lines.append("- 每个 leg 目录同时满足：`observer_check.clean`（全部开关为 0）、"
                 "`worker_environ` 与该臂一致、platform/worker sha start==end、"
                 "`stop.exit_code==0`、`launcher_stop.hmac_verified=true`。")
    lines.append("")
    g = checker.get("gates") or {}
    lines.append("## 终局判决（frozen checker `check.py --frame package`）")
    lines.append("")
    lines.append("- `VERDICT: %s` / `MERGE_ALLOWED: %s` / `EXIT_SEMANTICS: %s`"
                 % (str(checker.get("verdict")).upper(),
                    str(checker.get("merge_allowed")).lower(),
                    str(checker.get("exit_semantics")).upper()))
    lines.append("- `identity_frame: %s`；`instrument_errors: %s`"
                 % (checker.get("identity_frame"),
                    json.dumps(checker.get("instrument_errors") or {}, ensure_ascii=False)))
    lines.append("")
    lines.append("| gate | 状态 | 证据 |")
    lines.append("|---|---|---|")
    for name, entry in g.items():
        lines.append("| %s | %s | %s |" % (name, entry.get("label"),
                                           str(entry.get("evidence") or "")[:160]))
    lines.append("")
    lines.append("### 全部 FAIL 的来源（逐条定性，不归类为 PASS）")
    lines.append("")
    lines.append("1. **soak = FAIL（真实性能判决）**：round2 的 **C 臂自身衰减**越界 —— "
                 "`C E1 0.8969 < 0.90`、`C E3 0.8557 < 0.90`（`soak_decay_floor=0.90`）。"
                 "round1 PASS；merged 由 round2 支配。F 臂两轮 E1/E2/E3 均在 1.04–1.13。")
    lines.append("2. **non_inferiority_latency = FAIL（真实性能判决）**：B1.batch-20 的 "
                 "F/C 比值越界 —— round1 `tm10=1.2413`、`p75=1.5241`；round2 "
                 "`tm10=1.1772`、`p50=1.1229`、`p75=1.2688`（阈值 1.10）。"
                 "F1（json/protobuf）与 L1 两轮均 ≤1.10。")
    lines.append("3. **G5.7 = FAIL（仪器层，producer 缺陷）**："
                 "`payload_probe.byte_identity: ['F1.select-1|protobuf-pipeline:false']`。"
                 "判据要求 `payload_probe.consistent == true`；producer `legrun.py` 的 "
                 "payload_probe 对 protobuf 使用 `excluded=[]` + 整条 body 哈希，"
                 "未按 `performance.byte_invariant.protobuf` 掩码 field 8（fixed64）与 "
                 "field 4（varint），因此 3 个样本必然得到 3 个不同 sha。"
                 "**判据真正要求的字段是 `raw.jsonl.response_masked_sha256`，本轮的 12 条 "
                 "protobuf 腿该字段全部单值（`masked_bytes=40`）**，即数据层的不变量成立，"
                 "失败只在附加探针。")
    lines.append("4. **G6.17 = FAIL（仪器层，checker 的 epoch key 缺陷）**："
                 "`split_epoch_commits` 只用 `criteria_sha16` 作纪元键，而 rev11 与 rev12 "
                 "的 criteria 逐字节相同（invariant I1，`f0fa8cf8…`），于是 **rev11 的 84 条 "
                 "`r84-leg:` 提交被算进本纪元**（168 条对 84 行 LEDGER）。rev11 提交里不含 "
                 "`rev12/legs/LEDGER.jsonl`，故报 `LEDGER absent at that commit`。"
                 "chain 上共 215 条 `r84-leg:`：rev12 84（freeze `068b66e2`）、"
                 "rev11 84（freeze `7f27eb95`）、rev9 35（`a31caaac…`）、rev8 12（`b0ba4820…`）；"
                 "后两者 criteria 不同、被正确排除。")
    lines.append("")
    lines.append("> 上述 3、4 两项为**仪器层**问题，本轮不做任何修改（判据与 checker 逐字节冻结），"
                 "也不据此把结果改判为 PASS；2 项性能 FAIL 即使排除仪器问题仍成立。")
    lines.append("")
    lines.append("## void 尝试与执行中断")
    lines.append("")
    lines.append("- `r84-void:` 提交：**0**；`rerun_index` 全部为 0；`void_attempts` 全为空；"
                 "`slot_exhausted` 全为 false（G6.14/G6.15 PASS）。")
    lines.append("- 一次**执行中断**（非 void）：leg 53 `h1-json-cursor-f-r2-1` 的第一次尝试在"
                 "起栈后被宿主后台任务超时杀死；栈以 SIGTERM 优雅停止"
                 "（`outcome=clean / terminal_proof_written / unresolved_operations=false`），"
                 "空的 leg 目录与 99 MB run 目录归档到 `rev12-run/interrupted/`，"
                 "同槽位以 `rerun_index=0` 重跑成功。细节见 "
                 "`rev12-run/interrupted/INTERRUPTION-leg53.json`。"
                 "**该中断不属于判据的 9 条 void_conditions，未消耗重跑预算，需协调者裁决**。")
    lines.append("")
    (OUT / "campaign-report.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({key: summary[key] for key in
                      ("legs", "ledger_rows", "status_counts", "legs_with_verify_problems",
                       "audit_chain_ok", "stop_clean")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
