# Matched-volume counterfactual

> **Reading edition** · [Documentation index](../README.md) · [Frozen source](../../research/docs/controlled-comparisons.md)
>
> GitHub-compatible notation and links; the scientific text and numerical values are unchanged.

## Definition and information boundary

Compare A (mandatory), B (type-independent random execution at rate f),
and C (selective reservation-value or existing smooth execution).
For C, $`f=(1-\alpha)p_U+\alpha p_I`$. In B, both type-specific
probabilities are f. Calibration uses the researcher's true alpha and the
selective specification, not information available to the maker. B is a
research counterfactual, **not an implementable quoting strategy**.

All three arms use the same primitive tape within each replication:
price direction, customer-type uniform, uninformed direction and execution
uniform. Different execution thresholds yield different fills. No rank
matching or forced equality of realized volume is performed. Across
replications, SeedSequence addresses are distinct.

## First-principles decomposition

Write a=s-c. Mandatory markout has mean $`g_A=a-\alpha\Delta`$.
In B, F is independent of type and sign, so

```math
g_B=f(a-\alpha\Delta).
```

In C, total expectation or Bayes gives

```math
g_C=(1-\alpha)p_Ua+\alpha p_I(a-\Delta)=f(a-\beta\Delta)
```

when f>0. The unconditional expression also covers f=0.
Subtracting rather than assuming either effect is a loss:

```math
\begin{aligned}
V&=g_B-g_A=(f-1)(a-\alpha\Delta),\\
S&=g_C-g_B=-f\Delta(\beta-\alpha)\\
 &=-\alpha(1-\alpha)\Delta(p_I-p_U),\\
G&=g_C-g_A=V+S.
\end{aligned}
```

The last expression for S remains valid at f=0, where beta is undefined.

- If mandatory markout is positive, suppressing executions reduces its
  expected value: V<=0. If it is negative, V>=0 because loss-making
  opportunities are removed. If f=1 or gA=0, V=0.
- For interior alpha and Delta>0, S is negative/zero/positive exactly when
  pI is greater than/equal to/less than pU. At alpha=0/1 or Delta=0, S=0.
- At f=0, B and C have zero trade markout; conditional statistics are
  undefined and S=0. A can still have nonzero expected markout.

This is an exact model-based attribution relative to a particular random-
thinning counterfactual, not unique empirical causal identification.
Alternative controls can allocate the total change differently.
Absolute currency-per-arrival effects are primary. Percentages are not
reported generally. The worked example below has nonzero total effect and
same-signed components, making shares interpretable.

## Requested numerical example

For alpha=.30, Delta=.10, s=.05, c=.005, kU=20, the primary reservation
model gives $`p_U=e^{-1}`$, $`p_I=1`$, $`f=.7e^{-1}+.3`$.
Thus $`g_A=.015`$, $`g_B=.015f`$, and
$`g_C=.7e^{-1}(.045)+.3(-.055)`$.

Here

```math
V=-.0105(1-e^{-1}),\quad S=-.021(1-e^{-1}).
```

The one-third/two-thirds allocation is **exact for these parameters**,
not a universal proportion. It follows from
$`(s-c-\alpha\Delta)/(s-c)=1/3`$.
Generated numerical values and verification are saved by the Phase 6 pilot.

## Inventory and wealth distributions

For either B or C, sign symmetry and type-conditional direction-independent
willingness give

```math
P(\Delta Q=1)=P(\Delta Q=-1)=f/2,\quad P(\Delta Q=0)=1-f.
```

The increments are IID within each arm. Their entire terminal inventory
distributions are therefore identical convolutions of this lazy-walk law,
with $`E Q_T=0`$ and $`\mathrm{Var}(Q_T)=Tf`$.
This is equality of marginal laws, not pathwise equality on coupled tapes.

For each arm separately the centered wealth increment is a martingale
difference. Its within-step covariance is
$`Q_t[(s-c)E(FD)-\Delta^2E(FX)]=0`$; both expectations vanish
under the specified sign symmetry. Hence

```math
\mathrm{Var}(W_T^j-W_0)=Tv_j+\Delta^2fT(T-1)/2,\quad j=B,C,
```

```math
\boxed{\mathrm{Var}(W_T^C-W_0)-\mathrm{Var}(W_T^B-W_0)
=T(v_C-v_B).}
```

Equal volume/inventory laws do not imply equal markout means, markout
variance, wealth means or wealth distributions. The common quadratic term
can dominate as T increases, making relative risk differences small even
when expected profitability differs materially.

## Paired variance planning

For two arms j,k at possibly different spreads but the same alpha/Delta,
let $`a_j=s_j-c_j`$. With a shared execution uniform:

```math
E[Y_jY_k]=(1-\alpha)\min(p_{Uj},p_{Uk})(a_ja_k+\Delta^2)
+\alpha\min(p_{Ij},p_{Ik})(a_j-\Delta)(a_k-\Delta).
```

Consequently

```math
\mathrm{Var}(Y_j-Y_k)=v_j+v_k-2(E[Y_jY_k]-g_jg_k).
```

This is used for prospective budgets; it does not replace simulated
paired differences. Empirical CRN efficiency is
$`\mathrm{Var}(Z_j-Z_k)/(\mathrm{Var}(Z_j)+\mathrm{Var}(Z_k))`$.
A ratio above one is possible and must be reported, not repaired by
changing seeds. Difference of marginal wealth variances is not the same
quantity as variance of a paired wealth difference.
