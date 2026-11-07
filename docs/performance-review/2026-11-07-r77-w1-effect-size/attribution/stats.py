#!/usr/bin/env python3
"""R77 归因统计（纯标准库）：方差分解、样本级检验、MDE/功效蒙特卡洛。

输入：w1_all.json（由 collect_w1.py 生成，来自 R75/R76 证据的原始 timed 样本）。
所有随机过程固定种子。
"""
from __future__ import annotations

import itertools
import json
import math
import random
import statistics as st

RNG_SEED = 20261106
DATA = "w1_all.json"


# ---------------------------------------------------------------- 基础统计

def median(v):
    return st.median(v)


def mean(v):
    return st.mean(v)


def sd(v):
    return st.stdev(v) if len(v) > 1 else float("nan")


def log(v):
    return [math.log(x) for x in v]


def mw_u(x, y):
    """Mann-Whitney U（双侧），正态近似 + 并列校正 + 连续性校正。返回 (U, z, p)。"""
    n1, n2 = len(x), len(y)
    combined = [(v, 0) for v in x] + [(v, 1) for v in y]
    combined.sort()
    ranks = [0.0] * len(combined)
    i = 0
    tie_term = 0.0
    while i < len(combined):
        j = i
        while j + 1 < len(combined) and combined[j + 1][0] == combined[i][0]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[k] = avg
        t = j - i + 1
        tie_term += t ** 3 - t
        i = j + 1
    r1 = sum(r for r, (_, g) in zip(ranks, combined) if g == 0)
    u1 = r1 - n1 * (n1 + 1) / 2.0
    u2 = n1 * n2 - u1
    u = min(u1, u2)
    mu = n1 * n2 / 2.0
    n = n1 + n2
    sigma = math.sqrt(n1 * n2 / 12.0 * ((n + 1) - tie_term / (n * (n - 1))))
    if sigma == 0:
        return u, 0.0, 1.0
    z = (abs(u - mu) - 0.5) / sigma  # 连续性校正
    p = 2 * (1 - norm_cdf(abs(z)))
    return u, z, p


def norm_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def norm_ppf(p):
    """Acklam 近似，够用。"""
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00]
    plow, phigh = 0.02425, 1 - 0.02425
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
               ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > phigh:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
               ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / \
           (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


def quantile(v, q):
    s = sorted(v)
    if not s:
        return float("nan")
    k = (len(s) - 1) * q
    f = math.floor(k)
    c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


# ---------------------------------------------------------------- 估计量

def est_pooled_median(legs):
    """R76 现用：所有 timed 样本合并后取中位。legs = list[list[float]]"""
    flat = [x for leg in legs for x in leg]
    return median(flat)


def est_legmed_median(legs):
    """每腿取中位再跨腿取中位（F1 主指标用法）。"""
    return median([median(leg) for leg in legs])


def est_indexwise(legs, indices):
    """按样本序号配对：每个 index 取两臂跨腿中位，比值取几何平均。log 域。"""
    logs = []
    for idx in indices:
        vals = [leg[idx - 1] for leg in legs if len(leg) >= idx]
        if vals:
            logs.append(math.log(median(vals)))
    return math.exp(mean(logs))


def bootstrap_leg_ratio(a_legs, b_legs, stat, trials=10000, seed=RNG_SEED):
    rng = random.Random(seed)
    out = []
    for _ in range(trials):
        aa = [a_legs[rng.randrange(len(a_legs))] for _ in range(len(a_legs))]
        bb = [b_legs[rng.randrange(len(b_legs))] for _ in range(len(b_legs))]
        denom = stat(aa)
        if denom <= 0:
            continue
        out.append(stat(bb) / denom)
    out.sort()
    return {
        "p2_5": quantile(out, 0.025),
        "p50": quantile(out, 0.5),
        "p97_5": quantile(out, 0.975),
    }


def bootstrap_sample_ratio(a_vals, b_vals, trials=10000, seed=RNG_SEED):
    rng = random.Random(seed)
    out = []
    for _ in range(trials):
        aa = [a_vals[rng.randrange(len(a_vals))] for _ in a_vals]
        bb = [b_vals[rng.randrange(len(b_vals))] for _ in b_vals]
        out.append(median(bb) / median(aa))
    out.sort()
    return {"p2_5": quantile(out, 0.025), "p50": quantile(out, 0.5), "p97_5": quantile(out, 0.975)}


def permutation_test(a_vals, b_vals, trials=200000, seed=RNG_SEED):
    """标签置换，统计量 = log(median(B)) - log(median(A))；双侧。"""
    obs = math.log(median(b_vals)) - math.log(median(a_vals))
    pool = list(a_vals) + list(b_vals)
    n_a = len(a_vals)
    rng = random.Random(seed)
    hits = 0
    for _ in range(trials):
        rng.shuffle(pool)
        a = pool[:n_a]
        b = pool[n_a:]
        s = math.log(median(b)) - math.log(median(a))
        if abs(s) >= abs(obs) - 1e-12:
            hits += 1
    return obs, (hits + 1) / (trials + 1)


def permutation_test_leglevel(a_legs, b_legs, trials=200000, seed=RNG_SEED):
    """腿级置换：统计量 = median(log(leg medians)) 差。"""
    am = [math.log(median(l)) for l in a_legs]
    bm = [math.log(median(l)) for l in b_legs]
    obs = median(bm) - median(am)
    pool = am + bm
    n_a = len(am)
    rng = random.Random(seed)
    hits = 0
    for _ in range(trials):
        rng.shuffle(pool)
        s = median(pool[n_a:]) - median(pool[:n_a])
        if abs(s) >= abs(obs) - 1e-12:
            hits += 1
    return obs, (hits + 1) / (trials + 1)


# ---------------------------------------------------------------- 方差分解

def variance_components(legs):
    """log 尺度：legs = list[list[float]]。
    返回 within_var（腿内合并方差）、between_var（腿均值方差，已减去抽样成分）、ICC。"""
    logs = [log(l) for l in legs]
    k = len(logs[0])
    grand = mean([x for l in logs for x in l])
    ss_within = sum((x - mean(l)) ** 2 for l in logs for x in l)
    df_within = sum(len(l) - 1 for l in logs)
    v_within = ss_within / df_within
    leg_means = [mean(l) for l in logs]
    v_legmeans = st.variance(leg_means) if len(leg_means) > 1 else 0.0
    # E[var(leg means)] = sigma_b^2 + sigma_w^2 / k （等样本量）
    v_between = max(v_legmeans - v_within / k, 0.0)
    icc = v_between / (v_between + v_within) if (v_between + v_within) else 0.0
    return {
        "n_legs": len(logs),
        "k": k,
        "within_var_log": v_within,
        "within_sd_log": math.sqrt(v_within),
        "within_cv_pct": 100 * math.sqrt(math.exp(v_within) - 1),
        "between_var_log": v_between,
        "between_sd_log": math.sqrt(v_between),
        "between_cv_pct": 100 * math.sqrt(math.exp(v_between) - 1),
        "icc": icc,
        "grand_mean_log": grand,
        "leg_median_cv_pct": 100 * (sd([median(l) for l in logs]) / mean([median(l) for l in logs])),
        "leg_mean_cv_pct": 100 * (sd([mean(l) for l in logs]) / mean([mean(l) for l in logs])),
    }


# ---------------------------------------------------------------- MDE / 功效

def simulate_design(a_pool, b_pool, n_legs, est, delta, trials, seed):
    """从经验腿池里抽 n_legs 条 A 腿与 n_legs 条 B 腿（有放回），B 乘 delta，
    计算估计量。返回比值列表。"""
    rng = random.Random(seed)
    out = []
    for _ in range(trials):
        aa = [a_pool[rng.randrange(len(a_pool))] for _ in range(n_legs)]
        bb = [[x * delta for x in b_pool[rng.randrange(len(b_pool))]] for _ in range(n_legs)]
        d = est(aa)
        if d <= 0:
            continue
        out.append(est(bb) / d)
    return out


def summarize_sim(ratios, thresholds=(1.10,)):
    ratios = sorted(ratios)
    res = {
        "n": len(ratios),
        "p50": quantile(ratios, 0.5),
        "p90": quantile(ratios, 0.9),
        "p95": quantile(ratios, 0.95),
        "p99": quantile(ratios, 0.99),
    }
    for t in thresholds:
        res["p_ge_%s" % t] = sum(1 for r in ratios if r >= t) / len(ratios)
    return res


def mde_from_sim(ratios_by_delta, target=0.80, threshold=1.10):
    """在给定设计下，找到使 P(observed >= threshold) = target 的 delta（线性插值）。"""
    deltas = sorted(ratios_by_delta)
    probs = [ratios_by_delta[d]["p_ge_%s" % threshold] for d in deltas]
    for i in range(len(deltas)):
        if probs[i] >= target:
            if i == 0:
                return deltas[0]
            d0, d1 = deltas[i - 1], deltas[i]
            p0, p1 = probs[i - 1], probs[i]
            if p1 == p0:
                return d1
            return d0 + (d1 - d0) * (target - p0) / (p1 - p0)
    return None


# ---------------------------------------------------------------- 主流程

def main():
    legs = json.load(open(DATA))["legs"]
    by = {}
    for s in legs:
        by.setdefault(s["dataset"], []).append(s)

    report = {}
    for dataset, rows in by.items():
        a = [s["durations"] for s in rows if s["arm"] == "a"]
        b = [s["durations"] for s in rows if s["arm"] == "b"]
        qa = [s["query_ms"] for s in rows if s["arm"] == "a"]
        qb = [s["query_ms"] for s in rows if s["arm"] == "b"]
        flat_a = [x for l in a for x in l]
        flat_b = [x for l in b for x in l]
        fq_a = [x for l in qa for x in l]
        fq_b = [x for l in qb for x in l]
        u, z, p = mw_u(flat_a, flat_b)
        uq, zq, pq = mw_u(fq_a, fq_b)
        report[dataset] = {
            "n_a": len(flat_a), "n_b": len(flat_b),
            "a_median": median(flat_a), "b_median": median(flat_b),
            "pooled_ratio": median(flat_b) / median(flat_a),
            "a_legmed_median": est_legmed_median(a),
            "b_legmed_median": est_legmed_median(b),
            "legmed_ratio": est_legmed_median(b) / est_legmed_median(a),
            "a_mean": mean(flat_a), "b_mean": mean(flat_b),
            "mean_ratio": mean(flat_b) / mean(flat_a),
            "mw_p_duration": p, "mw_z": z,
            "q_pooled_ratio": median(fq_b) / median(fq_a),
            "q_mw_p": pq,
            "q_a_median": median(fq_a), "q_b_median": median(fq_b),
            "var_a": variance_components(a),
            "var_b": variance_components(b),
            "idx_mean_a": [mean([l[i] for l in a]) for i in range(5)],
            "idx_mean_b": [mean([l[i] for l in b]) for i in range(5)],
            "idx_median_a": [median([l[i] for l in a]) for i in range(5)],
            "idx_median_b": [median([l[i] for l in b]) for i in range(5)],
            "idx_ratio_of_means": [mean([l[i] for l in b]) / mean([l[i] for l in a]) for i in range(5)],
            "idx_ratio_of_medians": [median([l[i] for l in b]) / median([l[i] for l in a]) for i in range(5)],
        }
        # 去掉 index 4
        a4 = [[x for i, x in enumerate(l, 1) if i != 4] for l in a]
        b4 = [[x for i, x in enumerate(l, 1) if i != 4] for l in b]
        report[dataset]["no_idx4_pooled_ratio"] = (
            median([x for l in b4 for x in l]) / median([x for l in a4 for x in l]))
        # 只用 index 1..3,5 的腿中位
        report[dataset]["no_idx4_legmed_ratio"] = est_legmed_median(b4) / est_legmed_median(a4)
        # index 配对估计量（几何平均）
        report[dataset]["indexwise_ratio"] = est_indexwise(b, [1, 2, 3, 4, 5]) / est_indexwise(a, [1, 2, 3, 4, 5])
        report[dataset]["indexwise_no_idx4_ratio"] = (
            est_indexwise(b, [1, 2, 3, 5]) / est_indexwise(a, [1, 2, 3, 5]))

    # ---- R76：样本级与腿级检验
    r76 = by["R76-reg"]
    a = [s["durations"] for s in r76 if s["arm"] == "a"]
    b = [s["durations"] for s in r76 if s["arm"] == "b"]
    flat_a = [x for l in a for x in l]
    flat_b = [x for l in b for x in l]
    obs, p_perm = permutation_test(flat_a, flat_b)
    obs_leg, p_perm_leg = permutation_test_leglevel(a, b)
    r76_tests = {
        "mw_p": mw_u(flat_a, flat_b)[2],
        "perm_p_sample": p_perm,
        "perm_obs_logratio_sample": obs,
        "perm_p_leg": p_perm_leg,
        "perm_obs_logratio_leg": obs_leg,
        "boot_leg_pooledmedian": bootstrap_leg_ratio(a, b, est_pooled_median),
        "boot_sample_pooledmedian": bootstrap_sample_ratio(flat_a, flat_b),
        "boot_leg_legmed": bootstrap_leg_ratio(a, b, est_legmed_median),
        "ratio_pooled": median(flat_b) / median(flat_a),
    }
    report["R76_tests"] = r76_tests

    # ---- 全 24 腿合并（同候选、同场景、三窗口）作为臂无关噪声池
    all_rows = legs
    a_all = [s["durations"] for s in all_rows if s["arm"] == "a"]
    b_all = [s["durations"] for s in all_rows if s["arm"] == "b"]
    fa = [x for l in a_all for x in l]
    fb = [x for l in b_all for x in l]
    report["ALL_three_windows"] = {
        "n_a": len(fa), "n_b": len(fb),
        "a_median": median(fa), "b_median": median(fb),
        "pooled_ratio": median(fb) / median(fa),
        "mw_p": mw_u(fa, fb)[2],
        "perm_p_sample": permutation_test(fa, fb, trials=50000)[1],
        "boot_leg_pooledmedian": bootstrap_leg_ratio(a_all, b_all, est_pooled_median),
        "var_a": variance_components(a_all),
        "var_b": variance_components(b_all),
        "idx_ratio_of_medians": [median([l[i] for l in b_all]) / median([l[i] for l in a_all]) for i in range(5)],
        "idx_ratio_of_means": [mean([l[i] for l in b_all]) / mean([l[i] for l in a_all]) for i in range(5)],
        "no_idx4_pooled_ratio": (
            median([x for l in [[y for i, y in enumerate(l, 1) if i != 4] for l in b_all] for x in l])
            / median([x for l in [[y for i, y in enumerate(l, 1) if i != 4] for l in a_all] for x in l])),
    }

    # ---- 设计功效：从经验腿池重采样
    designs = {
        "n5_4legs": (4, est_pooled_median),
        "n5_4legs_legmed": (4, est_legmed_median),
        "n5_8legs": (8, est_pooled_median),
        "n40_4legs": (4, est_pooled_median),
        "n40_8legs": (8, est_pooled_median),
    }
    # n40：把每腿 5 样本扩大到 8 个"指数循环"以近似 40 样本腿（重复采样该腿的 5 样本集合）
    a40 = [l * 8 for l in a_all]
    b40 = [l * 8 for l in b_all]
    pools = {"n5": (a_all, b_all), "n40": (a40, b40)}

    mde = {}
    for name, (n_legs, est) in designs.items():
        pool = pools["n40"] if name.startswith("n40") else pools["n5"]
        probs = {}
        for delta in (1.00, 1.05, 1.10, 1.15, 1.20, 1.30):
            ratios = simulate_design(pool[0], pool[1], n_legs, est, delta, 2000, RNG_SEED + int(delta * 1000) + n_legs)
            probs[delta] = summarize_sim(ratios)
        mde[name] = {
            "power_curve": probs,
            "sig_rate_under_null(>=1.10)": probs[1.00]["p_ge_1.1"],
            "MDE80": mde_from_sim(probs, 0.80, 1.10),
            "MDE50": mde_from_sim(probs, 0.50, 1.10),
        }
    report["power"] = mde

    # ---- 在 R76 设计下，"观测到 1.1429" 的概率（零假设）
    nul = simulate_design(a_all, b_all, 4, est_pooled_median, 1.0, 20000, RNG_SEED + 99)
    nul_sorted = sorted(nul)
    report["null_dist_4legs_pooledmedian"] = {
        "p50": quantile(nul_sorted, 0.5),
        "p90": quantile(nul_sorted, 0.9),
        "p95": quantile(nul_sorted, 0.95),
        "p99": quantile(nul_sorted, 0.99),
        "p_ge_1_10": sum(1 for r in nul_sorted if r >= 1.10) / len(nul_sorted),
        "p_ge_1_1429": sum(1 for r in nul_sorted if r >= 1.1428804444876457) / len(nul_sorted),
        "p_ge_1_20": sum(1 for r in nul_sorted if r >= 1.20) / len(nul_sorted),
    }
    # 8 腿（16 腿）设计
    nul8 = simulate_design(a_all, b_all, 8, est_pooled_median, 1.0, 20000, RNG_SEED + 98)
    report["null_dist_8legs_pooledmedian"] = {
        "p50": quantile(nul8, 0.5), "p90": quantile(nul8, 0.9), "p95": quantile(nul8, 0.95),
        "p_ge_1_10": sum(1 for r in nul8 if r >= 1.10) / len(nul8),
        "p_ge_1_1429": sum(1 for r in nul8 if r >= 1.1428804444876457) / len(nul8),
    }

    print(json.dumps(report, ensure_ascii=False, indent=2))
    json.dump(report, open("stats_report.json", "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
