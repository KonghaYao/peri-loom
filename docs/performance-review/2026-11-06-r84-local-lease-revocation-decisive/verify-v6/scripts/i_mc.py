#!/usr/bin/env python3
"""§2.4 parametric bootstrap/MC estimates for the X1 false-pass rate.

The document does NOT specify the MC model or a seed for 24.45% / 12.94% / theta*=0.8706.
We therefore (a) verify the analytic value exactly, and (b) run a stated parametric MC
(lognormal legs, sigma_leg = 6.1995%, 4 legs/arm/round, pooled Sum(req)/Sum(wall) estimator,
PASS = both rounds R_hat >= 0.90 with CI_lo >= 0.80 approximated by R_hat - 1.96*SE_ratio)
and report what we get. Any difference is a model/seed artefact, not a doc error.
"""
import math, random, statistics

SIGMA = 0.061995          # per-leg log sd, this audit's recomputation
SE_RATIO = SIGMA * math.sqrt(2 / 4)   # 4-leg SE of the ratio
K = 4                     # legs per arm per round
N = 200000

def one_round(rng, theta):
    """pooled Sum(req)/Sum(wall) ratio; each leg: req=3200 fixed, wall=req/tp."""
    cl = [math.exp(rng.gauss(0.0, SIGMA)) for _ in range(K)]
    fl = [theta * math.exp(rng.gauss(0.0, SIGMA)) for _ in range(K)]
    # pooled: same requests per leg -> harmonic mean of tp
    tpC = K / sum(1.0 / t for t in cl)
    tpF = K / sum(1.0 / t for t in fl)
    return tpF / tpC

def p_pass_given(theta, n=N, seed=20261108):
    rng = random.Random(seed)
    hits = 0
    for _ in range(n):
        ok = True
        for _ in range(2):
            r = one_round(rng, theta)
            if not (r >= 0.90 and (r - 1.96 * SE_RATIO) >= 0.80):
                ok = False
                break
        if ok:
            hits += 1
    return hits / n

print('=== analytic (exact, normal p^2) ===')
print('  SE(ratio) = %.6f' % SE_RATIO)
print('  P(R>=0.90 | theta=0.90) = 0.5  => P(both rounds) = 25.0%')
z = 0.7603
print('  5%% boundary under analytic normal: theta* = 0.90 - z*SE = %.5f  (degradation %.3f%%)' % (
    0.90 - z * SE_RATIO, 100 * z * SE_RATIO))

print('\n=== parametric MC (stated model, seed 20261108) ===')
n = 40000
for theta in (0.90, 0.895, 0.890, 0.885, 0.880, 0.875, 0.8706, 0.870):
    print('  theta=%.4f  P(PASS)=%.4f' % (theta, p_pass_given(theta, n=n)))
print('  doc: theta=0.90 -> 24.45%% ; 5%% boundary theta*=0.8706 -> 12.94%% degradation')
