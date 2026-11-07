#!/usr/bin/env python3
"""R77 归因：只读提取 R76/R75 W1 证据中的原始逐样本数据。

不修改任何仓库文件；输出只写到本目录。
"""
import json
import os
import statistics as st
import sys

ROOT = "/Users/kk/code/peri-loom/docs/performance-review"
R76 = os.path.join(ROOT, "2026-11-06-r76-session-validation-local")
R75 = os.path.join(ROOT, "2026-11-06-r75-session-validation-local")

R76_W1_LEGS = {
    # leg: (round, arm, order_in_round)
    "r1-a1": (1, "a", 1),
    "r1-b1": (1, "b", 2),
    "r1-b2": (1, "b", 3),
    "r1-a2": (1, "a", 4),
    "r2-a1": (2, "a", 1),
    "r2-b1": (2, "b", 2),
    "r2-b2": (2, "b", 3),
    "r2-a2": (2, "a", 4),
}


def load_raw(leg_dir, harness="harness-w1-json"):
    p = os.path.join(leg_dir, harness, "raw.jsonl")
    rows = []
    with open(p, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def summarize(name, rows):
    timed = [r for r in rows if r.get("phase") == "timed"]
    warm = [r for r in rows if r.get("phase") == "warmup"]
    d = [r["duration_ms"] for r in timed]
    q = [r["query_ms"] for r in timed if r.get("query_ms") is not None]
    return {
        "leg": name,
        "n_timed": len(d),
        "n_warmup": len(warm),
        "durations": d,
        "query_ms": q,
        "median": st.median(d) if d else None,
        "query_median": st.median(q) if q else None,
        "status": [r.get("status") for r in timed],
        "outcome": [r.get("outcome") for r in timed],
        "resp_bytes": sorted({r.get("response_bytes") for r in timed}),
        "rows_written": sorted({r.get("rows_written") for r in timed}),
        "sample_idx": [r.get("sample_index") for r in timed],
        "started": [r.get("started_utc") or r.get("ts") for r in timed],
    }


def main():
    out = {}
    for leg, meta in R76_W1_LEGS.items():
        rows = load_raw(os.path.join(R76, "legs", "reg", leg))
        s = summarize(leg, rows)
        s["round"] = meta[0]
        s["arm"] = meta[1]
        s["order"] = meta[2]
        out[leg] = s
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
