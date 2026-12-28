"""Prospective replication-level Monte Carlo uncertainty (currency, not returns)."""

from math import log, sqrt
from statistics import NormalDist

import numpy as np


def vector(values):
    x = np.asarray(values, dtype=float)
    if x.ndim != 1 or len(x) < 2 or not np.isfinite(x).all():
        raise ValueError("at least two finite replication observations required")
    return x


def mean_interval(values, *, family=1):
    x = vector(values)
    if type(family) is not int or family < 1:
        raise ValueError("positive family size required")
    z = NormalDist().inv_cdf(1 - .05 / (2 * family))
    estimate = float(x.mean())
    se = float(x.std(ddof=1) / sqrt(len(x)))
    return {"estimate": estimate, "se": se, "half_width": z * se,
            "interval": [estimate-z*se, estimate+z*se], "family": family,
            "status": "empirically_degenerate" if se == 0 else "normal_MC_approximation"}


def paired(left_ids, left, right_ids, right, *, family=1):
    x, y = vector(left), vector(right)
    ids, other = list(left_ids), list(right_ids)
    if (ids != other or len(ids) != len(x) or x.shape != y.shape
            or len(set(ids)) != len(ids)):
        raise ValueError("unique aligned replication identifiers required")
    result = mean_interval(x-y, family=family)
    denominator = x.var(ddof=1) + y.var(ddof=1)
    result["CRN_variance_ratio"] = float((x-y).var(ddof=1)/denominator) if denominator else None
    return result


def variance_interval(values):
    x = vector(values)
    centered = x-x.mean()
    estimate = float(x.var(ddof=1))
    influence = centered**2
    se = float(influence.std(ddof=1)/sqrt(len(x)))
    return {"estimate": estimate, "se": se,
            "relative_se": se/estimate if estimate else None,
            "interval": [max(0., estimate-1.959963984540054*se),
                         estimate+1.959963984540054*se],
            "status": "empirically_degenerate" if estimate == 0 else "fourth_moment_asymptotic"}


def variance_difference(left_ids, left, right_ids, right):
    paired(left_ids, left, right_ids, right)  # Alignment validation.
    x, y = vector(left), vector(right)
    estimate = float(x.var(ddof=1)-y.var(ddof=1))
    influence = (x-x.mean())**2-(y-y.mean())**2
    se = float(influence.std(ddof=1)/sqrt(len(x)))
    return {"estimate": estimate, "se": se,
            "interval": [estimate-1.959963984540054*se, estimate+1.959963984540054*se]}


def wilson(successes, trials):
    if (type(successes) is not int or type(trials) is not int
            or not 0 <= successes <= trials):
        raise ValueError("valid integer counts required")
    if trials == 0:
        return None
    z = 1.959963984540054
    p = successes/trials
    denominator = 1+z*z/trials
    center = (p+z*z/(2*trials))/denominator
    half = z*sqrt(p*(1-p)/trials+z*z/(4*trials**2))/denominator
    return [max(0., center-half), min(1., center+half)]


def conditional_statistics(fills, informed, markout, *, horizon, expected_fill,
                           spread, cost, movement):
    n, k, y = vector(fills), vector(informed), vector(markout)
    if (n.shape != k.shape or n.shape != y.shape or type(horizon) is not int or horizon < 1
            or not np.isfinite([expected_fill,spread,cost,movement]).all()
            or np.any(n < 0) or np.any(n > horizon) or np.any(n != np.floor(n))
            or np.any(k < 0) or np.any(k > n) or np.any(k != np.floor(k))
            or not 0 <= expected_fill <= 1 or min(spread, cost, movement) < 0
            or np.any(np.abs(y-n*(spread-cost)) > n*movement+1e-10)):
        raise ValueError("invalid conditional sufficient statistics")
    count, informed_count = int(n.sum()), int(k.sum())
    result = {"arrivals": len(n)*horizon, "executions": count,
              "informed_executions": informed_count, "zero_fill_replications": int((n == 0).sum()),
              "expected_executions": len(n)*horizon*expected_fill}
    if not count:
        result.update(beta=None, h=None, beta_interval=None, h_interval=None,
                      beta_status="undefined", h_status="undefined")
        return result
    beta, h = informed_count/count, float(y.sum()/count)
    bi = wilson(informed_count, count)
    # Conditional executed markouts are IID bounded in [s-c-Delta,s-c+Delta].
    # Hoeffding remains non-degenerate with one fill or a constant observed sample.
    half = movement*sqrt(2*log(40)/count)
    hi = [max(spread-cost-movement, h-half), min(spread-cost+movement, h+half)]

    def status(width, adequate, low):
        return "adequate" if width <= adequate else ("low_precision" if width <= low else "inconclusive")

    result.update(beta=beta, h=h, beta_interval=bi, h_interval=hi,
                  beta_status=status(max(beta-bi[0], bi[1]-beta), .025, .10),
                  h_status=status(max(h-hi[0], hi[1]-h), .002, .01))
    return result


def break_even_grid(spreads, profits, fills, *, discontinuities=()):
    s, g, f = [np.asarray(v, dtype=float) for v in (spreads, profits, fills)]
    if (s.ndim != 1 or not len(s) or s.shape != g.shape or s.shape != f.shape
            or not np.isfinite(np.concatenate((s,g,f))).all()
            or np.any(np.diff(s) <= 0) or np.any(f < 0) or np.any(f > 1)):
        raise ValueError("ordered finite grid and valid fill rates required")
    rows = []
    for j in range(len(s)):
        if f[j] == 0:
            rows.append({"kind": "zero_volume_boundary", "spread": float(s[j])})
        elif g[j] == 0:
            rows.append({"kind": "exact_grid_zero", "spread": float(s[j])})
        if j and g[j-1]*g[j] < 0:
            jump = any(s[j-1] < d <= s[j] for d in discontinuities)
            rows.append({"kind": "discontinuity_bracket" if jump else "sign_change_bracket",
                         "bracket": [float(s[j-1]), float(s[j])]})
    return rows or [{"kind": "no_grid_root_or_bracket"}]


def bootstrap_paired_curves(values, *, seed, draws=2000):
    """Resample entire replication rows, preserving cross-spread dependence."""
    x = np.asarray(values, dtype=float)
    if (x.ndim != 2 or len(x) < 2 or not np.isfinite(x).all()
            or type(draws) is not int or draws < 1):
        raise ValueError("finite replication-by-cell matrix required")
    rng = np.random.Generator(np.random.PCG64(seed))
    return np.array([x[rng.integers(0, len(x), len(x))].mean(axis=0) for _ in range(draws)])
