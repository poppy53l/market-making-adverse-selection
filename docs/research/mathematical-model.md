# Mathematical model — Phase 1

> **Reading edition** · [Documentation index](../README.md) · [Frozen source](../../research/docs/mathematical-model.md)
>
> GitHub-compatible notation and links; the scientific text and numerical values are unchanged.

Status: analytical baseline specified; implementation diagnostics are separate
from final research experiments. See [inventory-risk.md](inventory-risk.md)
for the Phase 4 inventory distribution and independently derived terminal
wealth variance, including the conditional-covariance calculation.
Optional execution is a separately specified Phase 5 extension in
[execution-models.md](execution-models.md),
[adverse-selection.md](adverse-selection.md) and
[spread-optimization.md](spread-optimization.md). The mandatory baseline
below remains unchanged.
All prices, spreads, costs and markouts are in arbitrary currency units per
unit of the asset. This is a pedagogical synthetic model, not an empirical
description of an exchange.

## 1. Financial intuition and notation

A market maker supplies liquidity by quoting a price at which it buys
(bid) and a higher price at which it sells (ask). An incoming customer
can trade immediately against these quotes. The spread compensates the
maker for costs, inventory exposure and possible informational disadvantage;
it is not guaranteed profit.

| Symbol | Meaning |
|---|---|
| $`t=0,\ldots,T-1`$ | Arrival-step index; not a calibrated physical clock |
| $`T`$ | Fixed, nonnegative integer number of arrival steps |
| $`M_t`$ | Reference mid-price before step $`t`$'s execution |
| $`s\geq0`$ | Half-spread; full quoted spread is $`2s`$ |
| $`\alpha\in[0,1]`$ | Probability an arrival is informed |
| $`I_t`$ | Informed indicator, Bernoulli with parameter $`\alpha`$ |
| $`\Delta\geq0`$ | Fixed absolute size of the next price movement |
| $`\epsilon_t\in\{-1,+1\}`$ | Symmetric movement direction |
| $`U_t\in\{-1,+1\}`$ | Symmetric independent uninformed customer direction |
| $`X_t\in\{-1,+1\}`$ | Customer sign: +1 buys, −1 sells |
| $`c\geq0`$ | Maker transaction cost per executed unit |
| $`P_t`$ | Execution price |
| $`Q_t,C_t`$ | Maker inventory and cash just before execution |
| $`W_t=C_t+Q_tM_t`$ | Pre-execution mark-to-market wealth |
| $`\pi_t`$ | One-step markout of the newly executed trade, net of cost |
| $`S_T=\sum_{t=0}^{T-1}\pi_t`$ | Cumulative one-step trade markouts |

Bernoulli means a variable taking 1 with the stated probability and 0
otherwise. Expectation is a probability-weighted average; variance measures
squared dispersion around that average.

## 2. Price, quotes and independence

```math
M_{t+1}=M_t+\epsilon_t\Delta,\qquad
P(\epsilon_t=1)=P(\epsilon_t=-1)=1/2.
```

```math
\mathrm{Bid}_t=M_t-s,\qquad
\mathrm{Ask}_t=M_t+s.
```

The primitive triples $`(I_t,\epsilon_t,U_t)`$ are independent across time.
Within each triple the three variables are mutually independent.
Parameters are fixed before the experiment. Define

```math
X_t=I_t\epsilon_t+(1-I_t)U_t.
```

Thus the executed sign is *not* independent of the next movement when
$`\alpha>0`$. Inventories depend on past orders; current primitive draws
are independent of that past. Initial cash, inventory and price are fixed.

Each arrival executes exactly one unit, even if execution is unfavorable
to the customer. Informed customers know only the next direction and the
public fixed movement magnitude. They buy before up-moves and sell before
down-moves. Uninformed customers choose independently of that movement.
At $`\Delta=0`$ the direction is a mathematically harmless dummy.

Mandatory execution deliberately suppresses price-sensitive demand.
It is a validation baseline, not a defensible model of voluntary informed
trading at spreads larger than the informational advantage.

## 3. Event timeline and information

1. The maker observes $`M_t,Q_t,C_t`$ and historical revealed observations.
2. The maker posts the fixed quotes using only that information.
3. Nature draws the hidden next direction and trader type.
4. An informed trader receives the next direction; an uninformed trader
   draws its independent sign. Neither label nor future direction is given
   to the maker.
5. Execute one unit at $`P_t=M_t+X_ts`$; debit maker cost once.
6. Update cash and inventory.
7. Reveal $`M_{t+1}`$ and mark inventory to market.
8. Record outcomes; replace quotes for the next arrival.

The analytical functions are researcher-side predictions, not a quoting
strategy interface. Future implementation must keep researcher diagnostics
(including hidden labels) outside the maker's observable state.

## 4. Deriving markout from cash flows

For a customer buy, the maker sells: cash increases by $`M_t+s-c`$;
the new short unit is worth $`-M_{t+1}`$. For a customer sell, the
maker buys: cash decreases by $`M_t-s+c`$; the new long unit is worth
$`M_{t+1}`$. Both cases give

```math
\pi_t=X_tP_t-c-X_tM_{t+1}
     =s-X_t(M_{t+1}-M_t)-c.
```

This marks only the newly traded unit against the *next* reference price.
It does not close the trade or liquidate the whole portfolio.

For uninformed orders, independence and symmetry imply
$`E[U_t\epsilon_t]=E[U_t]E[\epsilon_t]=0`$, hence

```math
E[\pi_t\mid I_t=0]=s-c.
```

For informed orders, $`X_t=\epsilon_t`$ and
$`\epsilon_t^2=1`$, hence

```math
E[\pi_t\mid I_t=1]=s-\Delta-c.
```

The law of total expectation weights these two conditional means:

```math
\boxed{E[\pi_t]=(1-\alpha)(s-c)+\alpha(s-\Delta-c)
                 =s-\alpha\Delta-c.}
```

Conditional expressions at a zero-probability type are counterfactual
type-specific model predictions, rather than conditioning on an observed
positive-probability event.

Sensitivities are $`\partial E[\pi]/\partial s=1`$,
$`\partial E[\pi]/\partial\alpha=-\Delta`$,
$`\partial E[\pi]/\partial\Delta=-\alpha`$, and
$`\partial E[\pi]/\partial c=-1`$.
These follow mechanically from mandatory execution; they are not evidence
that widening a spread increases real trading profits.

## 5. Break-even boundaries

For $`\Delta>0`$, solving $`s-\alpha\Delta-c=0`$ gives

```math
\boxed{\alpha^*=(s-c)/\Delta},\qquad
\boxed{s^*=\alpha\Delta+c}.
```

Mean markout is positive for $`\alpha<\alpha^*`$, zero at the root and
negative above it. Do not clip the root to $`[0,1]`$:

- $`\alpha^*<0`$: all feasible fractions lose in expectation.
- $`\alpha^*=0`$: only $`\alpha=0`$ breaks even.
- $`0<\alpha^*<1`$: a feasible interior crossing.
- $`\alpha^*=1`$: all fractions below one are profitable; one breaks even.
- $`\alpha^*>1`$: all feasible fractions are profitable in this model.

If $`\Delta=0`$, the mean is $`s-c`$ for every fraction: all break even
when $`s=c`$, and none do otherwise. There is no unique fraction threshold.
The half-spread root remains valid. With mandatory execution and no
upper bound on $`s`$, expected markout grows without bound, so there is
no finite profit-maximizing spread.

## 6. Variance: two derivations

Let $`Y_t=X_t\epsilon_t`$. Its probabilities are

```math
P(Y_t=1)=\alpha+(1-\alpha)/2=(1+\alpha)/2,\quad
P(Y_t=-1)=(1-\alpha)/2.
```

Consequently $`E[Y_t]=\alpha`$, $`E[Y_t^2]=1`$, and

```math
\boxed{\mathrm{Var}(\pi_t)
 =\Delta^2\mathrm{Var}(Y_t)=\Delta^2(1-\alpha^2).}
```

Adding a fixed spread or subtracting a fixed cost does not affect variance.

Independently, the law of total variance gives

```math
\mathrm{Var}(\pi)
=E[\mathrm{Var}(\pi\mid I)]
 +\mathrm{Var}(E[\pi\mid I])
=(1-\alpha)\Delta^2+\alpha(1-\alpha)\Delta^2.
```

Uninformed trades have variance $`\Delta^2`$, informed trades have zero
conditional variance, and their conditional means differ by $`\Delta`$.
This simplifies to the same result. Lower variance at high information
does not imply better outcomes: at $`\alpha=1`$ the markout can be a
deterministic loss.

Since the primitive steps are independent and parameters fixed, markouts
are independent and identically distributed (IID):

```math
E[S_T]=T(s-\alpha\Delta-c),\qquad
\mathrm{Var}(S_T)=T\Delta^2(1-\alpha^2).
```

For $`T>0`$, the mean markout has standard deviation
$`\Delta\sqrt{(1-\alpha^2)/T}`$. More exactly,

```math
S_T=T(s-c+\Delta)-2\Delta K,\quad
K\sim\mathrm{Binomial}(T,(1+\alpha)/2).
```

Correlated primitives or adaptive quotes invalidate the simple IID variance
sum: covariance terms would also be required.

## 7. Exact primitive outcome enumeration

Six disjoint branches describe all type/direction/order outcomes:

| Type | $`\epsilon`$ | $`X`$ | Probability | Net markout |
|---|---:|---:|---:|---:|
| Informed | +1 | +1 | $`\alpha/2`$ | $`s-\Delta-c`$ |
| Informed | −1 | −1 | $`\alpha/2`$ | $`s-\Delta-c`$ |
| Uninformed | +1 | +1 | $`(1-\alpha)/4`$ | $`s-\Delta-c`$ |
| Uninformed | +1 | −1 | $`(1-\alpha)/4`$ | $`s+\Delta-c`$ |
| Uninformed | −1 | +1 | $`(1-\alpha)/4`$ | $`s+\Delta-c`$ |
| Uninformed | −1 | −1 | $`(1-\alpha)/4`$ | $`s-\Delta-c`$ |

Probabilities sum to $`\alpha+(1-\alpha)=1`$. Combining equal payoffs
gives probabilities $`(1+\alpha)/2`$ and $`(1-\alpha)/2`$.
Their weighted mean is

```math
\frac{1+\alpha}{2}(s-c-\Delta)
+\frac{1-\alpha}{2}(s-c+\Delta)=s-c-\alpha\Delta.
```

Their second moment is

```math
E[\pi^2]=(s-c)^2-2(s-c)\alpha\Delta+\Delta^2.
```

Subtracting $`E[\pi]^2`$ leaves $`\Delta^2(1-\alpha^2)`$.
The implementation enumerates branches, computes cash plus the value of
the new inventory, and then directly weights centered squared deviations.
It does not call the closed-form moment functions.

### Numerical enumeration

Set $`s=0.05,\Delta=0.10,c=0.005,\alpha=0.30`$.
The two informed rows each have probability 0.15 and profit −0.055.
The four uninformed rows each have probability 0.175, with two profits
−0.055 and two profits +0.145. Thus

```math
E[\pi]=0.65(-0.055)+0.35(0.145)=0.015,
```

```math
\mathrm{Var}(\pi)
=0.65(-0.055-0.015)^2+0.35(0.145-0.015)^2=0.0091.
```

## 8. Inventory accounting is not the markout sum

Using pre-trade $`Q_t,C_t`$,

```math
Q_{t+1}=Q_t-X_t,\qquad C_{t+1}=C_t+X_tP_t-c.
```

Substituting into $`W_{t+1}=C_{t+1}+Q_{t+1}M_{t+1}`$ gives

```math
\boxed{W_{t+1}-W_t=Q_t(M_{t+1}-M_t)+\pi_t.}
```

The first term revalues the *previous* inventory. Summing gives

```math
W_T-W_0=
\underbrace{Ts}_{\text{spread revenue}}
-\underbrace{\sum_t X_t\epsilon_t\Delta}_{\text{signed adverse markout}}
-\underbrace{Tc}_{\text{costs}}
+\underbrace{\sum_t Q_t\epsilon_t\Delta}_{\text{prior inventory revaluation}}.
```

The signed adverse term can be negative for favorable individual trades;
its expectation is $`T\alpha\Delta`$.
By independence of the current movement from the past,
$`E[Q_t\epsilon_t\Delta]=0`$. Therefore expected terminal wealth change
equals expected cumulative markout in this baseline. Their realized paths
and variances do not coincide. Inventory magnifies exposure to subsequent
moves even when the expected revaluation is zero. In fact, for fixed
$`Q_0=q`$, $`E[Q_t^2]=q^2+t`$ because customer signs are IID symmetric.
This describes growing inventory risk, not a wealth variance formula.

**Accounting example:** $`M_t=100,s=0.05,c=0.005,Q_t=2,C_t=0`$.
An informed customer buys before an up-move of 0.10:
new cash = 100.045, new inventory = 1, new wealth = 200.145.
Old wealth = 200; wealth change = 0.145.
This equals $`2(0.10)+(-0.055)`$, not −0.055 alone.

Terminal policy: value remaining inventory at $`M_T`$; no actual
liquidation or liquidation charge is included. Later liquidation scenarios
must debit an explicitly separate charge. There is no financing,
borrowing fee, margin constraint or dividend in this baseline.
If later execution is optional, use a fill indicator $`F_t`$:

```math
\Delta W_t=Q_t\Delta M_t+
F_t(s-X_t\Delta M_t-c).
```

No fill contributes zero trade markout and zero transaction cost, but
existing inventory still changes value.

## 9. Numerical predictions (not simulation observations)

All examples use $`\Delta=0.10,s=0.05,c=0.005`$.

| $`\alpha`$ | Mean per trade | Variance per trade | Interpretation |
|---:|---:|---:|---|
| 0.00 | 0.045 | 0.010000 | Spread less cost, no expected adverse selection |
| 0.30 | 0.015 | 0.009100 | Information consumes 0.030 of gross spread |
| 0.45 | 0.000 | 0.007975 | Break-even, not risk-free |
| 0.80 | −0.035 | 0.003600 | Spread insufficient for informed flow |
| 1.00 | −0.055 | 0.000000 | Every new trade has the same negative markout |

The fraction threshold is 0.45. At $`\alpha=0.30`$, the half-spread
threshold is 0.035 (full spread 0.070).
For 10,000 independent steps at $`\alpha=0.30`$, expected cumulative
markout is 150 and its variance is 91. This is **not** a prediction that
terminal inventory wealth has variance 91.

## 10. Weaknesses and boundaries of interpretation

- The additive random walk can reach zero or negative prices over long
  horizons. It has no price floor, mean reversion or proportional volatility.
- Perfect information about the next move is extreme; information does not
  decay and has no acquisition cost.
- Prices are exogenous: trades have no market impact.
- Mandatory execution omits reservation values and spread-volume effects.
- One arrival per step, one unit, symmetric signs and independent steps
  omit clustered order flow, variable sizes and intraday patterns.
- Fixed symmetric quotes omit competition, queue position, latency and
  inventory management. No full exchange is represented.
- The reference price is assumed observable and is not constructed from
  other participants' quotes.
- Wealth at the reference mid is a valuation convention, not guaranteed
  cash proceeds from liquidation.
- Analytical/enumeration agreement checks algebra and implementation,
  not scientific realism or real-world profitability.

The central later investigation is execution selection: how the spread
changes *which* traders execute, not simply how much each execution earns.
Spread-sensitive functions, conditional composition, their derivatives,
and optimization will be derived and frozen before Phase 5 experiments.
They are deliberately not implemented as baseline assumptions here.
