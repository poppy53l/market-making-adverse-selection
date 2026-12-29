# Bayesian execution selection and profitability

> **Reading edition** · [Documentation index](../README.md) · [Frozen source](../../research/docs/adverse-selection.md)
>
> GitHub-compatible notation and links; the scientific text and numerical values are unchanged.

## Prior versus posterior

The arrival fraction alpha is the prior probability of an informed customer.
Observing an execution selects a subset of arrivals:

```math
\beta=\frac{\alpha p_I}{(1-\alpha)p_U+\alpha p_I}.
```

Subtracting alpha and simplifying gives

```math
\boxed{\beta-\alpha=\frac{\alpha(1-\alpha)(p_I-p_U)}{f}.}
```

For interior alpha and positive f, beta is above/equal/below alpha exactly
when pI is above/equal/below pU. At alpha=0 or 1 there is no interior
composition change; if the sole type never executes, beta is undefined.

When both types have positive execution probability and $`0<\alpha<1`$:

```math
\frac{\beta}{1-\beta}
=\frac{\alpha}{1-\alpha}\frac{p_I}{p_U}.
```

The likelihood ratio of observing a fill multiplies prior odds. At pU=0
and alpha*pI>0, posterior beta=1; odds are infinite, not a finite division.
At pI=0 and (1-alpha)*pU>0, beta=0. If f=0, no posterior exists.

Selection uplift beta-alpha is a probability-point difference. Selection
ratio beta/alpha (only alpha>0 and f>0) is multiplicative and can appear
large with a tiny prior; it is not the same quantity.

## Derivative, independently obtained by the quotient rule

At differentiable probabilities with f>0:

```math
\beta'=\frac{\alpha p_I'f-\alpha p_If'}{f^2}
=\boxed{\frac{\alpha(1-\alpha)(p_I'p_U-p_Ip_U')}{f^2}}.
```

For interior alpha and strictly positive probabilities:

```math
\beta'>0\iff\frac{p_I'}{p_I}>\frac{p_U'}{p_U}.
```

Writing the execution semi-elasticity
$`\eta_j=-d\log p_j/ds`$ gives

```math
\boxed{\beta'=\beta(1-\beta)(\eta_U-\eta_I).}
```

These formulas require differentiability; they must not be evaluated at
the reservation discontinuity. Semi-elasticities are per currency unit,
not ordinary elasticities (which would multiply by spread).

Economically, informed executions gain share when uninformed customers
withdraw proportionally faster. This is not universal:

- Mandatory: beta=alpha and beta'=0.
- Reservation below threshold: etaU=kU, etaI=0, hence beta rises for
  interior alpha and s>0; at the threshold beta drops to zero if any
  uninformed flow remains. Above threshold beta stays zero.
- Smooth: beta rises, stays equal to alpha, or falls according as
  kU>kI, kU=kI, or kU<kI. These directions are mechanically imposed by
  the specification, not discoveries about real markets.

## Profitability mechanisms

Per execution $`h=s-c-\Delta\beta`$, so

```math
h'=1-\Delta\beta',\quad
g'=f'h+fh'= \underbrace{f}_{\text{direct spread}}
+\underbrace{f'h}_{\text{volume effect}}
-\underbrace{f\Delta\beta'}_{\text{selection effect}}.
```

Profit per trade decreases exactly when $`\Delta\beta'>1`$.
Profit per arrival increases exactly when the sum of these three terms is
positive. If h is negative, reducing volume can improve g by avoiding
losses. Thus lower volume need not harm an already loss-making strategy.

For smooth exponentials, let d=kU-kI. Then
$`\beta'=d\beta(1-\beta)`$. A decline in h requires d>0 and
$`\Delta d\beta(1-\beta)>1`$. Since beta(1-beta)<=1/4,
$`\Delta d>4`$ is necessary, but not generally sufficient on a constrained
spread domain. It is sufficient somewhere on continuous s>=0 when
0<alpha<=1/2 because beta can reach 1/2. For alpha>1/2, beta already
exceeds 1/2 and increases, so the necessary/sufficient condition somewhere
on s>=0 is the stricter $`\Delta d\alpha(1-\alpha)>1`$.
Finite quote grids may miss the relevant region entirely.

For example, alpha=0.3, Delta=0.1, kU=80, kI=20 gives Delta*d=6.
At s=log(0.7/0.3)/60, beta=1/2 and h'=1-6/4=-0.5.
Wider spreads locally reduce profit per trade. Reversing the sensitivities
makes beta decrease and h'>1; equal sensitivities give h'=1.
These are mathematical examples under the reduced-form model.

## General break-even analysis

Let $`A=p_U(s)(s-c)`$, $`B=p_I(s)(s-\Delta-c)`$.
Then $`g=A+\alpha(B-A)=A-\alpha D`$, where
$`D=A-B=A+p_I(\Delta+c-s)`$.
For D!=0:

```math
\boxed{\alpha^*=\frac{A}{D}.}
```

The candidate expression is correct. If D>0, positive g means alpha<root;
if D<0 the inequality reverses. A root outside [0,1] is algebraic but not a
feasible participation threshold. With D=0, g is constant in alpha:
all positive if A>0, all negative if A<0, all zero if A=0.
Endpoint signs A and B classify nonnegative/nonpositive and boundary cases.

All-zero execution probabilities give g=0 for every alpha but no profit
per execution. A feasible root may also be a zero-volume endpoint, such as
alpha=1 above the reservation threshold; it is not executable break-even
trading. Check f at the root rather than reporting the root alone.

Spread roots can be multiple, absent, boundary-only or interrupted by a
discontinuity. A sign change over a jump does not imply a zero at the jump.
For example at s=Delta, reservation g jumps upward by alpha*c; neither
one-sided value need be zero. Do not interpolate a fictional crossing.

## Worked numerical interpretation

With alpha=0.3, s=0.05, Delta=0.1, c=0.005 and reservation kU=20:

- Informed arrival probability remains 0.3.
- Execution probability is 0.557516.
- Informed share among executions rises to 0.538102: uplift 0.238102
  probability points, not an increase in the number of informed arrivals.
- Mean markout falls from mandatory 0.015 per arrival to −0.004912
  under selective willingness.
- The break-even arrival fraction falls from 0.45 to approximately
  **0.231356**, with positive volume at that root.

The mechanism is mechanical here: informed customers keep executing below
their threshold while some profitable uninformed flow withdraws.
Reversing the relative sensitivities in the smooth model reverses the
composition effect, as the worked examples in `execution-models.md` show.

At s=Delta=0.1 in the reservation model, the break-even fraction formula
returns alpha*=1. But that endpoint has **zero execution**; it is not
profitable or operational break-even trading. For alpha=0.3 the threshold
profit jump is alpha*c=0.0015 per arrival.

The smooth case alpha=0.0356, kU=80, kI=20, Delta=0.1, c=0.005 has
three sign-change brackets on the tested 0.01 grid:
(0.01,0.02), (0.05,0.06), (0.09,0.10). Continuity supports crossings
inside these brackets, not a claim that the bracket endpoints are roots.
By contrast, reservation alpha=0.95 changes sign between 0.09 and 0.10
across the threshold jump; the code labels that discontinuity separately.
Source: `phase5-analysis.json`.
