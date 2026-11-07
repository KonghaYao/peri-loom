#!/usr/bin/env python3
"""R77 归因：log 尺度双臂 + 样本序号固定效应（index 固定效应）的最小二乘估计。

模型：log(duration_ij) = mu + arm_i + index_j + e_ij
因为 index 效应（尤以 index 4 的周期性停顿）在两臂间共有且量级远大于臂效应，
把它作为固定效应扣掉后可以把臂效应的标准误压到很小。

纯标准库实现（正规方程 + 手动求逆）。
"""
from __future__ import annotations

import json
import math
import statistics as st

DATA = "w1_all.json"


def solve(a, b):
    """高斯消元（列主元）。a: n x n, b: n."""
    n = len(a)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-12:
            return None
        m[col], m[piv] = m[piv], m[col]
        pv = m[col][col]
        for r in range(col + 1, n):
            f = m[r][col] / pv
            if f:
                for c in range(col, n + 1):
                    m[r][c] -= f * m[col][c]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        s = m[r][n] - sum(m[r][c] * x[c] for c in range(r + 1, n))
        x[r] = s / m[r][r]
    return x


def invert(a):
    n = len(a)
    inv = [[0.0] * n for _ in range(n)]
    for i in range(n):
        e = [0.0] * n
        e[i] = 1.0
        col = solve(a, e)
        for r in range(n):
            inv[r][i] = col[r]
    return inv


def design(rows, arm_key="arm", idx_key="idx"):
    """rows: list of dicts with arm, idx, y. 返回 (X, y, names)。"""
    indices = sorted({r[idx_key] for r in rows})
    names = ["intercept", "arm_b"] + ["idx_%d" % i for i in indices[1:]]
    X = []
    y = []
    for r in rows:
        row = [1.0, 1.0 if r[arm_key] == "b" else 0.0]
        for i in indices[1:]:
            row.append(1.0 if r[idx_key] == i else 0.0)
        X.append(row)
        y.append(math.log(r["y"]))
    return X, y, names


def ols(rows):
    X, y, names = design(rows)
    p = len(X[0])
    n = len(X)
    xtx = [[sum(X[k][i] * X[k][j] for k in range(n)) for j in range(p)] for i in range(p)]
    xty = [sum(X[k][i] * y[k] for k in range(n)) for i in range(p)]
    beta = solve(xtx, xty)
    resid = [y[k] - sum(beta[i] * X[k][i] for i in range(p)) for k in range(n)]
    ssr = sum(r * r for r in resid)
    df = n - p
    sigma2 = ssr / df
    inv = invert(xtx)
    se_beta = [math.sqrt(sigma2 * inv[i][i]) for i in range(p)]
    # 臂效应
    b = beta[1]
    se = se_beta[1]
    from math import sqrt
    t = b / se
    # 双侧 p（正态近似；df 不大时偏乐观，另报 df）
    pval = 2 * (1 - 0.5 * (1 + math.erf(abs(t) / sqrt(2))))
    return {
        "n": n, "df": df, "k_params": p,
        "arm_beta_log": b, "arm_se_log": se,
        "ratio": math.exp(b),
        "ci95_ratio": [math.exp(b - 1.96 * se), math.exp(b + 1.96 * se)],
        "t": t, "p_normal": pval,
        "resid_sd_log": math.sqrt(sigma2),
        "resid_cv_pct": 100 * math.sqrt(math.exp(sigma2) - 1),
        "index_coef": dict(zip(names[2:], beta[2:])),
    }


def ols_no_index(rows):
    """只用 arm 作解释变量的朴素估计（对照）。"""
    a = [math.log(r["y"]) for r in rows if r["arm"] == "a"]
    b = [math.log(r["y"]) for r in rows if r["arm"] == "b"]
    diff = st.mean(b) - st.mean(a)
    se = math.sqrt(st.variance(a) / len(a) + st.variance(b) / len(b))
    return {"ratio": math.exp(diff), "se_log": se,
            "ci95_ratio": [math.exp(diff - 1.96 * se), math.exp(diff + 1.96 * se)],
            "p_normal": 2 * (1 - 0.5 * (1 + math.erf(abs(diff / se) / math.sqrt(2))))}


def main():
    legs = json.load(open(DATA))["legs"]
    out = {}
    groups = {"R75-reg": None, "R75-retest": None, "R76-reg": None, "ALL": None}
    for name in groups:
        rows = []
        for s in legs:
            if name != "ALL" and s["dataset"] != name:
                continue
            for i, d in zip(s["idx"], s["durations"]):
                rows.append({"arm": s["arm"], "idx": i, "y": d})
        if not rows:
            continue
        out[name] = {
            "n": len(rows),
            "index_fixed_effects": ols(rows),
            "naive": ols_no_index(rows),
        }

    # 逐 index 的臂效应（每 index 单独 4 vs 4）
    per_index = {}
    for idx in (1, 2, 3, 4, 5):
        rows = []
        for s in legs:
            for i, d in zip(s["idx"], s["durations"]):
                if i == idx:
                    rows.append({"arm": s["arm"], "idx": idx, "y": d})
        a = [math.log(r["y"]) for r in rows if r["arm"] == "a"]
        b = [math.log(r["y"]) for r in rows if r["arm"] == "b"]
        diff = st.mean(b) - st.mean(a)
        se = math.sqrt(st.variance(a) / len(a) + st.variance(b) / len(b))
        per_index[idx] = {
            "n_a": len(a), "n_b": len(b),
            "a_mean_ms": math.exp(st.mean(a)), "b_mean_ms": math.exp(st.mean(b)),
            "ratio": math.exp(diff),
            "ci95": [math.exp(diff - 1.96 * se), math.exp(diff + 1.96 * se)],
        }
    out["per_index_all_windows"] = per_index

    # 周期性停顿幅度：duration(idx4) - mean(idx2,3,5)，逐腿
    spikes = []
    for s in legs:
        d = {i: x for i, x in zip(s["idx"], s["durations"])}
        base = st.mean([d[2], d[3], d[5]])
        spikes.append({"dataset": s["dataset"], "leg": s["leg"], "arm": s["arm"],
                       "base_ms": base, "idx4_ms": d[4], "excess_ms": d[4] - base,
                       "excess_ratio": d[4] / base})
    a_ex = [x["excess_ms"] for x in spikes if x["arm"] == "a"]
    b_ex = [x["excess_ms"] for x in spikes if x["arm"] == "b"]
    out["spike_excess"] = {
        "legs": spikes,
        "a_mean_ms": st.mean(a_ex), "a_median_ms": st.median(a_ex),
        "b_mean_ms": st.mean(b_ex), "b_median_ms": st.median(b_ex),
        "a_ratio_mean": st.mean([x["excess_ratio"] for x in spikes if x["arm"] == "a"]),
        "b_ratio_mean": st.mean([x["excess_ratio"] for x in spikes if x["arm"] == "b"]),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    json.dump(out, open("anova_report.json", "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
