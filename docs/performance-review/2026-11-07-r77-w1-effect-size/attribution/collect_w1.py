#!/usr/bin/env python3
"""R77 归因：汇总 R75(reg) / R75(重测) / R76(reg) 的 W1 全部原始样本。

只读：源文件全部位于 docs/performance-review/ 下，本脚本不改动任何源文件。
输出：本目录下的 w1_all.json。
"""
import json
import os
import statistics as st

ROOT = "/Users/kk/code/peri-loom/docs/performance-review"
R75 = os.path.join(ROOT, "2026-11-06-r75-session-validation-local")
R76 = os.path.join(ROOT, "2026-11-06-r76-session-validation-local")

# (dataset, base_dir, leg_pattern_prefix, rounds)
SOURCES = [
    ("R75-reg", os.path.join(R75, "legs", "reg"), [1, 2]),
    ("R75-retest", os.path.join(R75, "legs", "w1"), [1, 2]),
    ("R76-reg", os.path.join(R76, "legs", "reg"), [1, 2]),
]
SUFFIXES = [("a1", "a"), ("b1", "b"), ("b2", "b"), ("a2", "a")]


def timed(path):
    out = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if r.get("phase") != "timed":
                continue
            if r.get("concurrency"):
                continue
            out.append(r)
    return out


def main():
    legs = []
    for dataset, base, rounds in SOURCES:
        for rnd in rounds:
            for suffix, arm in SUFFIXES:
                leg = "r%d-%s" % (rnd, suffix)
                p = os.path.join(base, leg, "harness-w1-json", "raw.jsonl")
                if not os.path.exists(p):
                    print("MISSING", dataset, leg)
                    continue
                recs = timed(p)
                legs.append({
                    "dataset": dataset,
                    "round": rnd,
                    "leg": leg,
                    "arm": arm,
                    "order": [s for s, _ in SUFFIXES].index(suffix) + 1,
                    "n": len(recs),
                    "durations": [r["duration_ms"] for r in recs],
                    "query_ms": [r.get("query_ms") for r in recs],
                    "idx": [r.get("sample_index") for r in recs],
                    "status": sorted({r.get("status") for r in recs}),
                    "outcome": sorted({r.get("outcome") for r in recs}),
                    "rows_written": sorted({r.get("rows_written") for r in recs}),
                    "resp_bytes": sorted({r.get("response_bytes") for r in recs}),
                    "conn_reused": sorted({r.get("connection_reused") for r in recs}),
                    "median": st.median([r["duration_ms"] for r in recs]),
                    "mean": st.mean([r["duration_ms"] for r in recs]),
                    "qmedian": st.median([r["query_ms"] for r in recs if r.get("query_ms") is not None]),
                    "qmean": st.mean([r["query_ms"] for r in recs if r.get("query_ms") is not None]),
                })
    json.dump({"legs": legs}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "w1_all.json"), "w"),
              ensure_ascii=False, indent=2)
    print("legs:", len(legs))


if __name__ == "__main__":
    main()
