#!/usr/bin/env python3
"""Build `adversarial-results.json` and the summary table from the leg documents.

The leg documents are the primary evidence; this script never re-judges them.  It
only collects `id` / `status` / `assertions[]` / `evidence[]` / `deviation` into the
shape frozen by `adversarial.md:382-383`, and prints the two tables used by
`README.md`.  Running it twice must produce the same JSON.
"""
from __future__ import annotations

import json
import pathlib

HERE = pathlib.Path(__file__).resolve()
ROOT = HERE.parents[1]  # .../adversarial/

LEGS = [
    ("AM-1", "AM-1/am1.json"),
    ("AM-2", "AM-2/am2.json"),
    ("AM-5", "AM-5/am5.json"),
    ("AM-9", "AM-1/am9.json"),
    ("AM-12", "AM-12/am12.json"),
]

# Items the frozen scope keeps out of the pass conditions.  They are listed so the
# report can say "not re-run" explicitly; the sort of status word below is not a
# criterion status (`adversarial.md:362-372`, `criteria.json` scope).
NOT_RERUN = [
    ("AM-3", "PASS (R82)", "R82 已 PASS；r84 §5 明确不重跑，只作 not_gating_but_must_be_reported"),
    ("AM-4", "PASS (R82)", "同上"),
    ("AM-6", "PARTIAL (R82, carried over)", "R82 PARTIAL（直证缺失，KG-4）；r84 不作 pass 条件"),
    ("AM-7", "PASS (R82)", "同上"),
    ("AM-8", "PASS (R82)", "同上"),
    ("AM-10", "PASS (R82)", "同上"),
    ("AM-11", "PARTIAL (R82) / excluded", "真实缺陷但被协调者排除；若构造中再次观测到只如实报告（SC-20）"),
    ("DEFECT-A-PRIME", "excluded", "被协调者排除；不修、不判 FAIL"),
]

DEVIATIONS = {
    "AM-1": [
        "采样间隔：中位 0.17 ms、p50 ≤10 ms，但 p95/max 在 query/落盘期间出现 15–18 ms 的"
        "长间隔；按 Q-9，中位达标且 3a/3b 均采到，记报告项而不判 PARTIAL。",
        "首版实现把 33 万行采样序列在拒绝语句之前写盘，使拒绝在 revoke 后约 5.9 ms 才发出，"
        "结果得到 409 session_moved（旧会话已被新 epoch 取代）。修正为「3a 采到后立即发语句」，"
        "并保留首版证据于 raw/attempt-1-pre-poll-order/。",
        "首版实现的 trace 采集用按文件大小切分的行读取，曾把 "
        "`level=warn event=lease_revalidation outcome=revoked reason=redeemed` 截成半行；"
        "改用带 partial-line 缓冲的 Tail 后 marker 完整。",
    ],
    "AM-2": [
        "grant 请求体：`AuthorityCommand::Grant` 的 `request.intent` 是裸 `GrantIntent`"
        "（`deny_unknown_fields`），而 `Challenge.intent` 是 `LeaseIntent`"
        "（`{kind:\"grant\", intent:{…}}`）。首版把 LeaseIntent 传给 Grant，收到 400 "
        "`invalid authority request`；两次尝试均留证。",
        "R77T2 的 `R77T2 visible=` 由 `#[ignore]` 子探针打印，父用例只断言。为落盘原始 marker，"
        "除父用例（exit 0）外还直接运行子探针并落盘其全部 `R77T2` 行。",
    ],
    "AM-5": [
        "断言 1 的字面「复核 pass 全部报 errors>0」与本项断言 5 的本地到期机制冲突："
        "本地 deadline 到期后 mode=Revoked，后续 pass 报 `polled=0 skipped=1 errors=0`"
        "（不再向 authority 发起调用）。主腿 115 个汇总行中 111 个 `polled=1 errors=1`、"
        "4 个 `polled=0 skipped=1 errors=0`（到期后）；首版 116 行中 113+3，结构相同。"
        "按字面判 PARTIAL；按「只算实际发起 authority 调用的 pass」的可达读法则 111/111"
        "成立。需协调者裁定，本轮不自行改判。",
        "到期后的拒绝在两次运行中命中 §1 的两条可达行：主腿 502 `upstream_rejected`"
        "（worker 文本 `SQL execution not entered: worker session closing`，第 2 行），"
        "首版 503 `sql_unavailable`（`local ownership revoked or detached`，第 3 行）。"
        "两次都按 §1 判 expected；按 `criteria.json` 的 explicitly_not_a_pass_condition，"
        "503 不得据此宣称 R81 已闭合。",
        "AM-5 不要求 close 会话（冻结原文只要求读在本地 deadline 前成功、到期后被拒），"
        "因此结束时 `session_seats=1` 是该构造的预期状态，不是泄漏；G0-3 断言 5 的 seats"
        "判据属 Gate 0 / AM-9，不适用于本项。",
    ],
    "AM-9": [
        "AM-9 与 AM-1 共用同一栈（AM-1 的末步 close 是它的时序前提），未单独起栈；"
        "冻结原文允许（`adversarial.md:121-127`），且这样才满足 close 后 ≤2 s 的窗口。",
    ],
    "AM-12": [
        "时序敏感性：同一构造在「采到 mode=revoked 后 5.9 ms 发出」时被平台路由层以 "
        "409 `placement_unavailable` 拒绝（首版，见 raw/attempt-1/），在 1.7 ms 发出时到达"
        "worker 并按 §1 得到 502 `upstream_rejected`（主腿）。两者都在派发前、都未落库；"
        "冻结 §1 只覆盖后者，故把前者作为可达性/时序证据记录，不改判据。",
        "主腿另做一次 re-grant 后的诊断 INSERT（不作为判定）：返回 200，读回仍只有 baseline 行"
        "（`diagnostic_after_regrant` / `diagnostic_readback`），说明 409 是路由层在 grant 重建窗口"
        "的确定性拒绝，不是写被 worker 接受。",
    ],
}


def load(relative: str):
    path = ROOT / relative
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return None


def collect(item_id: str, document: dict) -> dict:
    # evidence is declared explicitly per item to stay stable across runs
    declared = {
        "AM-1": ["AM-1/am1.json", "AM-1/raw/am1-polls.jsonl", "AM-1/raw/am1-trace.jsonl",
                 "AM-1/fixture-seed.txt"],
        "AM-2": ["AM-2/am2.json", "AM-2/raw/am2-polls.jsonl", "AM-2/raw/am2-trace.jsonl",
                 "AM-2/fixture-seed.txt"],
        "AM-5": ["AM-5/am5.json", "AM-5/markers.json", "AM-5/worker-stderr.log",
                 "AM-5/raw/am5-polls.jsonl", "AM-5/raw/am5-trace.jsonl"],
        "AM-9": ["AM-1/am9.json"],
        "AM-12": ["AM-12/am12.json", "AM-12/binaries.json", "AM-12/raw/am12-polls.jsonl",
                  "AM-12/raw/am12-trace.jsonl", "AM-12/fixture-seed.txt"],
    }
    evidence = declared.get(item_id, [])
    return {
        "id": item_id,
        "status": document.get("status"),
        "assertions": document.get("assertions") or
        [{"text": row["text"], "observed": row["observed"], "pass": row["pass"]}
         for row in (document.get("assertions") or [])],
        "evidence": evidence,
        "deviation": DEVIATIONS.get(item_id),
        "reason": document.get("reason"),
        "leg": document.get("leg"),
        "started_utc": document.get("started_utc"),
        "finished_utc": document.get("finished_utc"),
        "script_sha256": document.get("script_sha256"),
    }


def main() -> int:
    results = {"round": "r84", "kind": "adversarial subset (AM-1/2/5/9/12)",
               "scope_note": "adversarial.md §5: AM-3/4/7/8/10 are not re-run; AM-6 is carried "
                             "over; AM-11 and DEFECT-A-PRIME are excluded from the pass "
                             "conditions",
               "frozen_authority": {
                   "adversarial.md": "e1aaabc5ba41d5ed14afcaf25b23c922eb8700e9f93ad77e092116ed97510d21",
                   "criteria.json": "9e88918e137409861d82f34b76c44ce69abea7cec37741b813ff080fb5806af3",
                   "protocol.md": "bf3051fca8db4c77e2d4bf85772e24b6ffbd3d7d350c1b5ed5c190906f6ee21c",
                   "gate0.md": "a72df6846ad4d4366e417b9207854b65eebf9f313e8df25405a3f420c979a952",
               },
               "items": [], "not_rerun": [], "summary": {}}
    for item_id, relative in LEGS:
        document = load(relative)
        if document is None:
            results["items"].append({"id": item_id, "status": "UNVERIFIED",
                                     "assertions": [], "evidence": [relative],
                                     "deviation": ["leg document missing"]})
            continue
        results["items"].append(collect(item_id, document))

    for item_id, r82, rule in NOT_RERUN:
        results["not_rerun"].append({"id": item_id, "r82_status": r82, "r83_rule": rule})

    results["summary"] = {row["id"]: row["status"] for row in results["items"]}
    (ROOT / "adversarial-results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1) + "\n")

    print("id      status    assertions(pass/total)  deviation")
    for row in results["items"]:
        total = len(row["assertions"])
        passed = sum(1 for entry in row["assertions"] if entry.get("pass") is True)
        print("%-7s %-9s %s/%s  %s" % (row["id"], row["status"], passed, total,
                                       "yes" if row["deviation"] else "no"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
