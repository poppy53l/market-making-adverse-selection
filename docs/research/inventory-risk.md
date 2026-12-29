# Inventory and terminal wealth risk — derivation before implementation

> **Reading edition** · [Documentation index](../README.md) · [Frozen source](../../research/docs/inventory-risk.md)
>
> GitHub-compatible notation and links; the scientific text and numerical values are unchanged.

## Assumptions and filtration

Use the Phase 1 IID primitive model, mandatory one-unit execution, constant
half-spread $`s`$, cost $`c`$, movement magnitude $`\Delta`$, informed
fraction $`\alpha`$, zero initial inventory, no inventory limits, and terminal
marking at the reference price. The filtration $`\mathcal F_t`$ contains
all revealed history strictly before arrival $`t`$. Inventory $`Q_t`$ is
$`\mathcal F_t`$-measurable; the current primitive draw is independent of it.
Customer sign $`X_t`$ and movement $`D_t=\Delta\epsilon_t`$ are not independent.

## Inventory distribution

By cash/position conventions, $`Q_{t+1}=Q_t-X_t`$. Each customer sign is
marginally symmetric: $`P(X_t=1)=\alpha/2+(1-\alpha)/2=1/2`$.
Signs are independent across time because the primitive triples are IID.
Thus, for $`B_T`$, the number of customer buys,

```math
B_T\sim\mathrm{Binomial}(T,1/2),\quad Q_T=T-2B_T,
\quad P(Q_T=T-2k)=2^{-T}{T\choose k}.
```

Consequently

```math
E[Q_T]=0,\quad\mathrm{Var}(Q_T)=E[Q_T^2]=T,\quad
\mathrm{RMS}(Q_T)=\sqrt{E[Q_T^2]}=\sqrt T.
```

This distribution is independent of $`\alpha`$, but the dependence between
inventory and price histories is not.

Expected signed inventory can be zero even when almost every path holds
a risky position. Distinguish:

- Expected inventory: $`E[Q_T]`$, a signed average across replications.
- Expected absolute inventory:
  $`E|Q_T|=2^{-T}\sum_{k=0}^T {T\choose k}|T-2k|`$.
- Terminal RMS inventory: $`\sqrt{E[Q_T^2]}`$, not $`E|Q_T|`$.
- Inventory variance: $`E[(Q_T-EQ_T)^2]`$.
- Maximum absolute inventory: $`\max_{0\leq t\leq T}|Q_t|`$, a path statistic.

Jensen's inequality gives $`E|Q_T|\leq\sqrt{E[Q_T^2]}`$.
For large $`T`$, $`E|Q_T|\approx\sqrt{2T/\pi}`$; this is an asymptotic
approximation, not an exact formula. Time-averaged absolute/RMS inventory
along one path is different again; the software labels the sampling axis.

## Wealth identity from executions

With execution price $`P_t=M_t+X_ts`$,

```math
C_{t+1}=C_t+X_tP_t-c,\quad Q_{t+1}=Q_t-X_t.
```

Substituting in $`W_t=C_t+Q_tM_t`$ yields

```math
\pi_t=s-X_tD_t-c,\qquad
G_t=W_{t+1}-W_t=Q_tD_t+\pi_t.
```

The previous position revalues by $`Q_tD_t`$; the newly executed position's
revaluation is already included in $`\pi_t`$.

## First-principles variance derivation

Let $`\mu=s-c-\alpha\Delta`$, $`R_t=Q_tD_t`$,
and $`A_t=\pi_t-\mu=-\Delta(X_t\epsilon_t-\alpha)`$.
Then $`G_t-\mu=R_t+A_t`$.

Conditional on history:

```math
E[R_t\mid\mathcal F_t]=0,\quad E[A_t\mid\mathcal F_t]=0,
```

```math
\mathrm{Var}(R_t\mid\mathcal F_t)=Q_t^2\Delta^2,\quad
\mathrm{Var}(A_t\mid\mathcal F_t)=\Delta^2(1-\alpha^2).
```

The within-step conditional covariance is **not assumed zero**:

```math
E[R_tA_t\mid\mathcal F_t]
=-Q_t\Delta^2 E[\epsilon_t(X_t\epsilon_t-\alpha)]
=-Q_t\Delta^2(E[X_t]-\alpha E[\epsilon_t])=0.
```

This uses sign symmetry and fixed magnitude. It does not assert independence
of $`X_t`$ and $`\epsilon_t`$.

Therefore centered wealth increments are martingale differences:

```math
E[G_t-\mu\mid\mathcal F_t]=0,\quad
\mathrm{Var}(G_t\mid\mathcal F_t)
=\Delta^2(Q_t^2+1-\alpha^2).
```

For $`u<t`$, $`G_u-\mu`$ is known at time $`t`$, so

```math
E[(G_u-\mu)(G_t-\mu)]
=E[(G_u-\mu)E[G_t-\mu\mid\mathcal F_t]]=0.
```

Likewise the cross-time covariances between centered markout and inventory
revaluation vanish in either time ordering. The within-step covariance
vanishes by the direct calculation above. The two cumulative components
are uncorrelated under these assumptions, not necessarily independent.

The law of total variance gives
$`\mathrm{Var}(G_t)=\Delta^2(t+1-\alpha^2)`$, since $`E[Q_t^2]=t`$
and the conditional mean is the constant $`\mu`$. Summing:

```math
\boxed{E[W_T-W_0]=T(s-\alpha\Delta-c)}
```

```math
\boxed{\mathrm{Var}(W_T-W_0)
=\Delta^2\left[T(1-\alpha^2)+\frac{T(T-1)}2\right].}
```

The candidate formula is correct under the stated assumptions.
Uncorrelated increments need not be independent: their conditional
variance depends on the random inventory accumulated from earlier events.

For deterministic initial inventory $`q`$, replace $`t`$ by $`q^2+t`$
inside the variance sum, adding $`Tq^2\Delta^2`$. The mean is unchanged.
Initial cash shifts wealth levels, not P&L or variance.

## Risk scaling and interpretation

Cumulative one-step markout has variance $`T\Delta^2(1-\alpha^2)=O(T)`$.
Terminal wealth has an additional inventory variance of
$`\Delta^2 T(T-1)/2=O(T^2)`$. For fixed $`\Delta>0`$,

```math
\mathrm{SD}(W_T-W_0)\sim \Delta T/\sqrt2.
```

Increasing the horizon does not diversify unrestricted inventory risk
like a sum of independent, identically distributed trade markouts.

```math
\frac{E[W_T-W_0]}{\mathrm{SD}(W_T-W_0)}
\longrightarrow\frac{\sqrt2(s-\alpha\Delta-c)}{\Delta}.
```

This is a dimensionless mean-to-standard-deviation ratio for a specified
synthetic horizon, **not an annualized Sharpe ratio**. At a zero variance
boundary it is undefined, rather than automatically infinite performance.
At $`\Delta=0`$ wealth is deterministic; at $`\alpha=1`$ individual
markouts are deterministic but inventory still creates wealth risk for
$`T>1`$.

Adaptive quotes, inventory limits, asymmetric or dependent arrivals,
random movement magnitudes, spread-dependent execution and liquidation
costs require new derivations. The equations do not automatically survive
stopped paths at invalid nonpositive quotes. Validation below uses horizons
and starting prices for which all diagnostic paths are feasible.

## Prespecified Phase 4 validation plan

1. Enumerate six primitive outcomes independently, preserving the dependence
   of $`X`$ on $`\epsilon`$, for horizons 1–4. Use rational probabilities and
   cash flows; compare the exact distribution moments to formulas and to
   actual event-driven paths. No sampling uncertainty applies.
2. Pilot: seed 20261224, 200 replications, $`T=1000,\alpha=0.3`$.
   Measure runtime and the standard error of squared centered terminal
   wealth. Select production replication count from a relative variance
   standard-error target of 5%, with a floor of 2,000 and cap of 20,000.
   The cap is a workload bound; report if precision is not achieved.
3. Diagnostics: seed 20261225, $`T\in\{10,100,1000\}`$,
   $`\alpha\in\{0,0.3,0.45,0.8,1\}`$. Use $`M_0=200`$ for the pilot and
   diagnostics, guaranteeing positive quotes even on the all-down path at
   $`T=1000`$; this changes no translation-invariant P&L prediction.
   Reuse primitive seeds across alpha
   for controlled comparisons; use distinct replication addresses across
   horizons. No inference treats the parameter cells as independent.
4. For each cell, report replication-level means and sample variances of
   inventory, cumulative markout and terminal wealth, with 95% intervals.
   Variance standard errors use empirical influence values
   $`(Z_i-\bar Z)^2`$; the large-replication CLT is applied across independent
   replications, **not to individual wealth paths or time steps**. Terminal
   wealth need not be normally distributed. RMS uncertainty uses the delta
   method applied to the replication average of $`Q_T^2`$.
5. Implementation acceptance: six primary discrepancies per cell
   (three means and three variances), seven-standard-error tolerance,
   plus a $`10^{-10}`$ absolute numerical floor. This is a conservative
   diagnostic threshold across 90 comparisons, not a finite-sample
   family-wise guarantee. Marginal 95% intervals are not simultaneous.
   Degenerate theoretical variance requires deterministic observed values.
   All failures are retained and investigated; no seed/tolerance retuning.

The pilot and diagnostic seeds are different, but neither dataset is a
final development/evaluation strategy experiment. Replication counts and
actual observations are recorded below and in the generated metadata.

### Numerical correction during audit

The initial diagnostic aggregation used `np.mean`/`np.var` even on identical
floating values. For deterministic markouts this produced an approximately
$`10^{-32}`$ variance and a numerically displaced zero-width mean interval.
The exact integer ledger and vectorized paths were unaffected.

The corrected estimator detects a constant replication vector and uses its
first observed value and exactly zero variance/standard errors. It does not
replace observations with theoretical values. CI-exclusion counting uses
the same $`10^{-10}`$ numerical scale already used in acceptance checks,
while displayed interval endpoints remain unmodified. Acceptance rules,
sample sizes and seeds are unchanged. The original artifact is retained as
`phase4-diagnostics-before-constant-fix.json`; it is historical, not the
current statistical report.

## Executed exact results

All 20 horizon/alpha combinations passed. In total **5,032
positive-probability primitive paths** were checked with rational cash
flows and both engines. For alpha 0.3:

| T | Expected wealth / markout | Wealth variance | Markout variance | Inventory variance |
|---:|---:|---:|---:|---:|
| 1 | 0.015 | 0.0091 | 0.0091 | 1 |
| 2 | 0.030 | 0.0282 | 0.0182 | 2 |
| 3 | 0.045 | 0.0573 | 0.0273 | 3 |
| 4 | 0.060 | 0.0964 | 0.0364 | 4 |

These are exact enumerated quantities, not Monte Carlo estimates. At
T=4, inventory probabilities at −4, −2, 0, 2 and 4 are
1/16, 1/4, 3/8, 1/4 and 1/16. Full rational moments and distributions
are in `results/metadata/phase4-exact.json`.

## Executed stochastic diagnostics

The pilot selected **2,622 replications per cell**, using an observed
relative wealth-variance SE of 18.10% from 200 pilot replications.
The cap did not bind. Fifteen diagnostic cells were executed with the
separate diagnostic seed. All **90 seven-SE checks passed**.

The corrected report has **four marginal 95% interval exclusions** among
90 comparisons. This is not a failure of the separately prespecified
diagnostic gate; marginal intervals were never simultaneous tests.
No excluded interval was widened or omitted.

Selected results for alpha 0.3 (currency and squared-currency units):

| T | Wealth mean [95% CI] | Theory mean | Wealth variance [95% CI] | Theory variance |
|---:|---|---:|---|---:|
| 10 | 0.1488 [0.1212, 0.1764] | 0.15 | 0.5210 [0.4793, 0.5628] | 0.541 |
| 100 | 1.6959 [1.4228, 1.9690] | 1.50 | 50.9117 [45.6618, 56.1617] | 50.410 |
| 1000 | 13.9182 [11.1108, 16.7257] | 15.00 | 5379.5012 [4809.5608, 5949.4416] | 5004.100 |

At T=1000, cumulative markout mean is 15.0702, variance 9.2751, and
terminal inventory RMS is 31.6718, compared with predictions 15, 9.1 and
31.6228. Wealth standard deviations across T=10/100/1000 are
0.7218/7.1352/73.3451; predictions are 0.7355/7.1/70.7397.
This limited diagnostic is consistent with the derived near-linear
wealth standard-deviation growth. It is not a new empirical law.

**Precision limitation:** relative wealth-variance SEs range from 4.02%
to 7.98%; **10 of 15 cells exceed the pilot's 5% target**. The target was
an estimate from one finite pilot, not a guarantee across regimes.
The fixed diagnostic count was retained rather than selectively extending
cells after observing results. These intervals are suitable for the current
implementation check, not precise final comparisons of strategies.

Complete results, including all alpha values, mean/variance SEs, risk
metrics, terminal inventory frequencies and seed addresses are in
`results/metadata/phase4-diagnostics.json`. Confidence calculations use
independent replications, never treat dependent within-path wealth
observations as IID, and make no Gaussian terminal-wealth assumption.

## Phase 5 optional-execution extension and prospective budget

With type-conditional symmetric willingness independent of current signs,
$`f=P(F=1)`$, $`Y=F(s-c-XD)`$, $`g=E[Y]`$, and $`v=\mathrm{Var}(Y)`$:

```math
E[Q_T]=0,\quad\mathrm{Var}(Q_T)=Tf,\quad
E[\Delta W_T]=Tg,\quad
\mathrm{Var}(\Delta W_T)=Tv+\Delta^2 fT(T-1)/2.
```

The full derivation and conditions are in `execution-models.md`. The
covariance calculation uses both E[FD]=0 and E[FX]=0; merely assuming
independence from movement direction without sign-symmetric customer
willingness would not suffice.

For the reservation example alpha=0.3, s=0.05, Delta=0.1, cost=0.005,
kU=20 and T=100, predictions are:

- Expected volume / inventory variance: 55.751561.
- Volume variance: 24.669195.
- Expected informed executions: 30; uninformed: 25.751561.
- Expected cumulative markout / wealth change: −0.491180.
- Cumulative markout variance: 0.39799994.
- Terminal wealth variance: 27.995023.

These are theoretical values saved in `phase5-analysis.json`, not new
observations replacing Phase 4 data.

The earlier precision limitation remains unchanged. A prospective
8,000–10,000 independent-replication budget predicts roughly 4.57%–4.09%
relative wealth-variance SE when scaling the worst observed Phase 4 SE.
This needs a fresh tail/runtime pilot for final experiments, especially
with sparse execution. The original 2,622-replication results, intervals
and acceptance rules have not been revised.
