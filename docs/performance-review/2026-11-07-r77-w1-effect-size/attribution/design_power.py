#!/usr/bin/env python3
"""R77 归因：按「腿偏移 + 样本序号剖面 + 周期性停顿 + 逐请求抖动」模型，
模拟不同 W1 测量设计的假 FAIL 率与功效（80% power 的 MDE）。

模型参数由 24 条既有 W1 腿（R75-reg 8 + R75-retest 8 + R76-reg 8）估计：
  leg_offset   ~ N(0, s^2),  s = 0.14（log 尺度；腿级基线水平 sd）
  index_profile: idx1..5 的经验剖面（log 相对偏移），k>5 时按周期 5 重复
  spike_extra  ~ N(0.65, 0.20^2) 出现在 idx ≡ 4 (mod 5) 的样本上
  noise        ~ N(0, 0.195^2)   逐请求抖动（去掉 idx4 后的腿内残差）
  arm effect   : B 侧整体乘 delta

估计量：
  INDEX_FE   = 每个样本序号上先取该臂全部腿的 log 均值，再跨序号取均值，作差
  POOLEDMED  = 全部 timed 样本合并取中位，B/A
  LEGMED     = 每腿中位，再跨腿取中位，B/A
"""
from __future__ import annotations

import json
import math
import random
import statistics as st

LEG_SD = 0.14
NOISE_SD = 0.195
SPIKE_MU = 0.65
SPIKE_SD = 0.20
# 经验剖面（24 腿 idx1..5 的 log 均值，去掉整体均值）
PROFILE = None
SEED = 20261106


def empirical_profile():
    legs = json.load(open("w1_all.json"))["legs"]
    means = []
    for i in (1, 2, 3, 4, 5):
        vals = [math.log(d) for s in legs for j, d in zip(s["idx"], s["durations"]) if j == i]
        means.append(st.mean(vals))
    grand = st.mean(means)
    return [m - grand for m in means]


def make_leg(rng, k, delta=1.0, arm="a"):
    out = []
    leg_off = rng.gauss(0, LEG_SD)
    for i in range(1, k + 1):
        prof = PROFILE[(i - 1) % 5]
        extra = 0.0
        if (i - 1) % 5 == 3:  # idx ≡ 4 (mod 5)
            extra = rng.gauss(SPIKE_MU, SPIKE_SD)
        y = leg_off + prof + extra + rng.gauss(0, NOISE_SD)
        if arm == "b":
            y += math.log(delta)
        out.append(math.exp(y))
    return out


def est_index_fe(a_legs, b_legs):
    k = len(a_legs[0])
    diffs = []
    for i in range(k):
        ma = st.mean([math.log(l[i]) for l in a_legs])
        mb = st.mean([math.log(l[i]) for l in b_legs])
        diffs.append(mb - ma)
    return math.exp(st.mean(diffs))


def est_pooled_median(a_legs, b_legs):
    a = [x for l in a_legs for x in l]
    b = [x for l in b_legs for x in l]
    return st.median(b) / st.median(a)


def est_legmed(a_legs, b_legs):
    return st.median([st.median(l) for l in b_legs]) / st.median([st.median(l) for l in a_legs])


def simulate(legs_per_arm, k, estimator, delta, trials, seed):
    rng = random.Random(seed)
    out = []
    for _ in range(trials):
        a = [make_leg(rng, k, 1.0, "a") for _ in range(legs_per_arm)]
        b = [make_leg(rng, k, delta, "b") for _ in range(legs_per_arm)]
        out.append(estimator(a, b))
    return out


def summarise(vals, threshold=1.10):
    vals = sorted(vals)
    def q(p):
        idx = (len(vals) - 1) * p
        f = math.floor(idx); c = min(f + 1, len(vals) - 1)
        return vals[f] + (vals[c] - vals[f]) * (idx - f)
    return {
        "p50": q(0.5), "p90": q(0.9), "p95": q(0.95), "p99": q(0.99),
        "p_ge_thr": sum(1 for v in vals if v >= threshold) / len(vals),
    }


def main():
    global PROFILE
    PROFILE = empirical_profile()
    print("empirical index profile (log):",
          [round(x, 3) for x in PROFILE])

    designs = [
        ("R76 现状 L=2 k=5 pooled-median", 2, 5, est_pooled_median, 6000),
        ("R76 现状 L=2 k=5 leg-median", 2, 5, est_legmed, 6000),
        ("L=8  k=20 index-FE", 8, 20, est_index_fe, 3000),
        ("L=20 k=20 index-FE", 20, 20, est_index_fe, 3000),
        ("L=40 k=20 index-FE", 40, 20, est_index_fe, 3000),
        ("L=40 k=40 index-FE", 40, 40, est_index_fe, 3000),
        ("L=40 k=20 leg-median", 40, 20, est_legmed, 3000),
    ]
    out = {}
    for name, L, k, est, trials in designs:
        row = {}
        for delta in (1.00, 1.05, 1.10, 1.15):
            vals = simulate(L, k, est, delta, trials, SEED + int(delta * 1000) + L * 7 + k)
            row["delta_%.2f" % delta] = summarise(vals)
        out[name] = row
        f0 = row["delta_1.00"]["p_ge_thr"]
        pw10 = row["delta_1.10"]["p_ge_thr"]
        print(f"{name:36} P(FAIL|H0)={f0:6.3f}  P(FAIL|真值1.10)={pw10:6.3f}  "
              f"P(FAIL|真值1.15)={row['delta_1.15']['p_ge_thr']:6.3f}  "
              f"null p50={row['delta_1.00']['p50']:.3f} p95={row['delta_1.00']['p95']:.3f}")
    json.dump({"profile": PROFILE, "designs": out}, open("design_power.json", "w"),
              ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
