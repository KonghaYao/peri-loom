#!/usr/bin/env python3
"""R77 归因：两因素模型（腿固定效应 + 样本序号固定效应）分离确定性剖面与随机抖动，
并给出腿级聚类 bootstrap 的臂效应区间。

背景：W1 的腿内离散几乎全部来自「样本序号剖面」（第 1 个样本偏慢、第 4 个样本周期性
停顿 ~19ms），该剖面在两臂、全部 24 条腿中重复出现。把它当噪声会把 MDE 估高数倍。
"""
from __future__ import annotations

import json
import math
import random
import statistics as st

DATA = "w1_all.json"
SEED = 20261106


def fit(rows, use_leg=True):
    """log y ~ intercept + arm + index dummies + leg dummies。返回 beta、残差、残差 sd。"""
    legs = sorted({r["leg"] for r in rows})
    indices = sorted({r["idx"] for r in rows})
    names = ["intercept", "arm_b"]
    names += ["idx_%d" % i for i in indices[1:]]
    if use_leg:
        names += ["leg_%s" % l for l in legs[1:]]
    X = []
    y = []
    for r in rows:
        row = [1.0, 1.0 if r["arm"] == "b" else 0.0]
        row += [1.0 if r["idx"] == i else 0.0 for i in indices[1:]]
        if use_leg:
            row += [1.0 if r["leg"] == l else 0.0 for l in legs[1:]]
        X.append(row)
        y.append(math.log(r["y"]))
    p = len(X[0])
    n = len(X)
    xtx = [[sum(X[k][i] * X[k][j] for k in range(n)) for j in range(p)] for i in range(p)]
    xty = [sum(X[k][i] * y[k] for k in range(n)) for i in range(p)]
    # 高斯消元
    m = [xtx[i][:] + [xty[i]] for i in range(p)]
    for col in range(p):
        piv = max(range(col, p), key=lambda r: abs(m[r][col]))
        m[col], m[piv] = m[piv], m[col]
        pv = m[col][col]
        for r in range(col + 1, p):
            f = m[r][col] / pv
            if f:
                for c in range(col, p + 1):
                    m[r][c] -= f * m[col][c]
    beta = [0.0] * p
    for r in range(p - 1, -1, -1):
        s = m[r][p] - sum(m[r][c] * beta[c] for c in range(r + 1, p))
        beta[r] = s / m[r][r]
    resid = [y[k] - sum(beta[i] * X[k][i] for i in range(p)) for k in range(n)]
    ssr = sum(r * r for r in resid)
    df = n - p
    return {
        "n": n, "df": df, "k_params": p,
        "arm_log": beta[1],
        "ratio": math.exp(beta[1]),
        "resid_sd": math.sqrt(ssr / df),
        "resid": resid,
        "index_coef": {names[2 + i]: beta[2 + i] for i in range(len(indices) - 1)},
    }


def cluster_bootstrap(rows, trials=2000, seed=SEED):
    """按腿重采样（A 侧 4 或 12 条腿，B 侧同），重拟合 model A（arm+index），取臂效应。"""
    rng = random.Random(seed)
    legs_a = sorted({r["leg"] for r in rows if r["arm"] == "a"})
    legs_b = sorted({r["leg"] for r in rows if r["arm"] == "b"})
    by_leg = {}
    for r in rows:
        by_leg.setdefault(r["leg"], []).append(r)
    out = []
    for _ in range(trials):
        sample = []
        for _ in range(len(legs_a)):
            leg = legs_a[rng.randrange(len(legs_a))]
            sample.extend(by_leg[leg])
        for _ in range(len(legs_b)):
            leg = legs_b[rng.randrange(len(legs_b))]
            sample.extend(by_leg[leg])
        try:
            res = fit(sample, use_leg=False)
        except ZeroDivisionError:
            continue
        out.append(res["ratio"])
    out.sort()
    def q(p):
        k = (len(out) - 1) * p
        f = math.floor(k)
        c = min(f + 1, len(out) - 1)
        return out[f] + (out[c] - out[f]) * (k - f)
    return {"p2_5": q(0.025), "p50": q(0.5), "p97_5": q(0.975), "n": len(out)}


def per_dataset(legs):
    out = {}
    for name in ("R75-reg", "R75-retest", "R76-reg", "ALL"):
        rows = []
        for s in legs:
            if name != "ALL" and s["dataset"] != name:
                continue
            for i, d in zip(s["idx"], s["durations"]):
                rows.append({"arm": s["arm"], "idx": i, "leg": s["dataset"] + "/" + s["leg"], "y": d})
        a = fit(rows, use_leg=False)
        b = fit(rows, use_leg=True)
        out[name] = {
            "n": len(rows),
            "model_arm_index": {"ratio": a["ratio"], "resid_sd": a["resid_sd"], "df": a["df"]},
            "model_arm_index_leg": {"ratio": b["ratio"], "resid_sd": b["resid_sd"], "df": b["df"],
                                     "index_coef": b["index_coef"]},
            "cluster_bootstrap_arm_index": cluster_bootstrap(rows, trials=2000),
        }
    return out


def main():
    legs = json.load(open(DATA))["legs"]
    res = per_dataset(legs)

    # 残差结构：逐腿残差的自相关 / 是否还有 idx 残余
    rows = []
    for s in legs:
        for i, d in zip(s["idx"], s["durations"]):
            rows.append({"arm": s["arm"], "idx": i, "leg": s["dataset"] + "/" + s["leg"], "y": d})
    full = fit(rows, use_leg=True)
    resid_by_leg = {}
    for r, e in zip(rows, full["resid"]):
        resid_by_leg.setdefault(r["leg"], []).append(e)
    lag1 = []
    for leg, es in resid_by_leg.items():
        if len(es) > 2:
            m = st.mean(es)
            num = sum((es[i] - m) * (es[i + 1] - m) for i in range(len(es) - 1))
            den = sum((e - m) ** 2 for e in es)
            if den:
                lag1.append(num / den)
    res["residual_diagnostics"] = {
        "lag1_autocorr_mean": st.mean(lag1),
        "lag1_autocorr_values": lag1,
        "resid_sd_full_model": full["resid_sd"],
        "resid_by_index_sd": {
            str(idx): st.stdev([e for r, e in zip(rows, full["resid"]) if r["idx"] == idx])
            for idx in (1, 2, 3, 4, 5)
        },
        "resid_by_leg_median_abs": {k: st.median([abs(x) for x in v]) for k, v in resid_by_leg.items()},
    }
    print(json.dumps(res, ensure_ascii=False, indent=2))
    json.dump(res, open("twoway_report.json", "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
