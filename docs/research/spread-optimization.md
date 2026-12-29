# Spread optimization — deterministic analysis, not a final research sweep

> **Reading edition** · [Documentation index](../README.md) · [Frozen source](../../research/docs/spread-optimization.md)
>
> GitHub-compatible notation and links; the scientific text and numerical values are unchanged.

The primary objective is expected net markout per **arrival**, g(s), on a
declared spread domain. Maximizing h(s) ignores lost volume. Zero-volume
g=0 is not positive profitability; h and beta are undefined there.

## Mandatory execution

g=s-alpha*Delta-c is increasing with slope 1. There is no finite optimum
on unrestricted s>=0; on a finite feasible grid the maximum is its largest
spread. This is a consequence of mandatory execution.

## Reservation model: analyze the two regions separately

Below the threshold:

```math
g_-=(1-\alpha)e^{-ks}(s-c)+\alpha(s-\Delta-c),
```

```math
g_-'=(1-\alpha)e^{-ks}[1-k(s-c)]+\alpha,
\quad
g_-''=(1-\alpha)k e^{-ks}[k(s-c)-2].
```

The derivative's minimum is at c+2/k and equals
alpha-(1-alpha)*exp(-kc-2). For interior alpha this can permit zero,
one tangential, or two stationary points of the extended lower expression.
Only points actually in 0<=s<Delta belong to the region. The first
derivative crossing from positive to negative is a local maximum; the
second is a local minimum. No unconditional uniqueness claim is justified.

At and above the threshold:

```math
g_+=(1-\alpha)e^{-ks}(s-c),\quad
g_+'=(1-\alpha)e^{-ks}[1-k(s-c)].
```

For alpha<1, the unconstrained stationary point is
$`\boxed{s=c+1/k}`$, with negative second derivative there.
It is eligible for this region only if it is at least Delta. Otherwise
the region's maximum is its left boundary Delta. For alpha=1, the entire
upper region has zero volume and zero g, not positive profit.

At the threshold:

```math
f(\Delta^-)-f(\Delta)=\alpha,\qquad
g(\Delta)-g(\Delta^-)=\alpha c.
```

With zero maker cost g is continuous but its slope/composition can still
change discontinuously. With c>0 the upward profit jump is economically
real in this model: the marginal informed fills just below the threshold
lose the maker approximately c each. At equality they are declined.
No differentiable formula is applied at this threshold.

For alpha<1 on unrestricted s>=0, some s>max(c,Delta) has g>0 and
g tends to zero as s tends to infinity. With nonnegative threshold jump,
a finite global maximum exists. To find it continuously requires checking
eligible lower-region critical points, s=0, the threshold and eligible
upper stationary point, plus any imposed domain boundaries. The lower
region's open endpoint must be treated as a one-sided limit.

## Smooth model

```math
g'=(1-\alpha)e^{-k_Us}[1-k_U(s-c)]
+\alpha e^{-k_Is}[1-k_I(s-c-\Delta)].
```

Each component's second derivative is its weighted exponential times
$`k_j[k_j(s-c_j)-2]`$, with cU=c and cI=c+Delta.
There need not be a unique local extremum. On unrestricted s>=0, positive
profit exists at sufficiently large s, while g tends to zero; hence a
finite maximum exists. No unsupported closed-form mixture optimum is claimed.
For alpha=0, the single-component optimum is c+1/kU. For alpha=1 it is
c+Delta+1/kI, subject to the reduced-form model's economic caveat.

## Executable finite grid

The implementation enumerates **every feasible tick** in the configured
finite domain. This certifies the maximum over that grid, not an unrestricted
continuous/global optimum. Candidate symmetric spreads must produce positive
whole-tick quotes around the chosen reference. The integrated engine
continues to require s>0. Half-tick mids can support half-tick half-spreads
when both bid and ask are whole ticks.

No continuous optimum is rounded silently. For example, c=0.005 and kU=20
give the uninformed optimum 0.055, which is not a valid whole-tick
half-spread around reference 100 at tick 0.01. Evaluate both neighbors,
not merely nearest-round it.

All maximizing ticks within a disclosed numerical tie tolerance are
returned. Zero-volume ties are labelled separately. The comparison also
returns the grid maximizers of h where defined, execution rates, beta,
and predicted inventory/wealth risk at a stated horizon. If a criterion
has no defined conditional values, its optimum is null.

The default tie tolerance is **zero** at the declared 60-digit arithmetic
precision. This prevents a blanket absolute tolerance from grouping very
small positive objectives with zero-volume objectives. Callers may request
a positive tolerance; ties do not cross positive/zero/negative sign classes.
Exact zero objective ticks and nonzero near-zero ticks are separately
labelled. A probability near zero is not a structural zero.

Grid break-even reporting distinguishes exact/within-tolerance zero values
from sign changes between consecutive grid points. It does not interpolate
those brackets into purported roots, especially across s=Delta.

## Independent numerical candidate check and executed grid examples

`reservation_candidates` searches a stated bounded continuous domain by
splitting the lower derivative at c+2/k (its monotonicity change), then
bisecting any derivative sign changes. It adds domain boundaries, the
reservation threshold and the eligible upper stationary point. It uses
80 bisection steps and ordinary float candidate locations; it does not
claim symbolic roots. The float solver requires k*upper<=700; the
high-precision exhaustive grid supports much smaller probabilities.

Tests project candidate neighbors onto the tick grid and compare with
complete enumeration of that grid. The alpha=1 flat upper region is
reported as an interval, not merely a list of its endpoint candidates.

For half-spreads 0.01 through 0.20 by 0.01, reference 100, tick 0.01,
Delta=0.1 and cost=0.005:

| Model | Alpha | Grid maximizer of g | Maximum g | Grid maximizer of h |
|---|---:|---:|---:|---:|
| Mandatory | 0.3 | 0.20 | 0.165000 | 0.20 |
| Reservation kU=20 | 0.3 | 0.10 | 0.009000 | 0.20 |
| Smooth kU=80,kI=20 | 0.3 | 0.16 | 0.000673 | 0.20 |
| Reservation kU=20, uninformed only | 0 | 0.06 | 0.016566 | 0.20 |

The last row's continuous optimum is 0.055, with objective approximately
0.016644. It is not executable around this reference at this tick size.
The 0.06 grid choice follows comparison of actual objective values, not
nearest rounding. The first three rows do not establish unrestricted
global optima; their claims are over the stated grid.

For alpha=1 in the reservation model, all tested spreads from 0.10 to
0.20 tie at g=0 with zero volume, and h has no defined maximizer.
These ties are not reported as profitable policies.
Generated numerical results are in `phase5-analysis.json`.

## Interpretation limits

Analytical optimization has no Monte Carlo selection noise, but remains
conditional on assumed execution functions. Later simulation-based parameter
selection must use separate development/evaluation replications and report
selection uncertainty. No spread grid in this phase is a final research
experiment or evidence of live-market profitability.
