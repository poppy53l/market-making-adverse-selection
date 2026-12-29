# Phase 5 execution models — assumptions fixed before implementation

> **Reading edition** · [Documentation index](../README.md) · [Frozen source](../../research/docs/execution-models.md)
>
> GitHub-compatible notation and links; the scientific text and numerical values are unchanged.

## Review and scope

The Phase 4 ledger already supports zero fills and revalues prior inventory.
Both simulation engines currently implement mandatory fills; the extension
will preserve this default. The four-stream SeedSequence design already
generates an execution uniform per potential arrival, whether used or not.
Earlier validation artifacts and acceptance criteria remain unchanged.

Phase 4's wealth-variance precision target was exceeded in 10/15 cells:
relative SEs reached 7.98% at 2,622 replications. Under the prospective
approximation SE proportional to $`R^{-1/2}`$, that worst observed value
suggests $`2622(0.0798/0.05)^2\approx6680`$ replications for 5%.
8,000 and 10,000 would predict approximately 4.57% and 4.09%, respectively,
if the distribution and fourth-moment stability are comparable.
Recommend an 8,000–10,000 budget for relevant final inventory-risk cells,
subject to a new runtime/tail-precision pilot. These are planning estimates,
not guarantees or retroactive replacements for the Phase 4 results.

## Timing and probabilistic assumptions

There is one potential arrival per step. $`I`$ is informed with probability
$`\alpha`$; $`X=+1`$ means a customer buy. Price movement remains
$`D=\Delta\epsilon`$, with symmetric IID directions and perfect informed
predictions. $`F`$ indicates willingness to submit a one-unit market order.
The committed symmetric quote's half-spread determines willingness.

Conditional on trader type, spread and fixed magnitude, willingness uses
an independent uniform. Thus it is independent of **both** movement
direction and the customer's private direction. This symmetry is important:
independence from movement direction alone would not rule out a willingness
rule favoring uninformed buys over sells, which would invalidate zero
inventory drift. Across time, primitive draws are independent.

Willingness is sampled once, outside the matching engine, after quotes are
committed. A willing customer executes against the available maker quote.
A declining customer causes no submission, fill, fee or inventory update.
The reference price still moves; pre-existing inventory still revalues.

## A — mandatory execution

```math
p_U(s)=p_I(s)=1.
```

This reproduces the earlier analytical/control model. It is not a rational
voluntary-trade rule for unfavorable informed trades.

## B — reservation value (primary economic model)

For uninformed customers, let an independent private liquidity benefit
$`L\sim\mathrm{Exponential}(k_U)`$ be measured in currency per unit.
The customer executes if $`L>s`$, giving

```math
p_U(s)=e^{-k_Us},\quad k_U>0.
```

The rate $`k_U`$ has units reciprocal to currency per unit. It describes
a distribution of liquidity needs, not a calibrated real-market parameter.

The perfectly informed customer's next-price advantage is $`\Delta-s`$.
With zero **customer** fees and no extra private benefit,

```math
p_I(s)=\mathbf1_{\{\Delta>s\}}.
```

At equality the customer declines. The maker fee $`c`$ affects maker
profitability, not this customer's decision. No customer fee is silently
added to or subtracted from the maker fee.

Perfect next-step knowledge, fixed magnitude and a binary reservation rule
are deliberately strong assumptions. They create a genuine threshold:
just below $`\Delta`$, informed traders execute; at and above it, they stop.
At $`\Delta=0`$ no informed trader executes at any nonnegative spread.

## C — smooth reduced-form sensitivity model

```math
p_U(s)=e^{-k_Us},\qquad p_I(s)=e^{-k_Is},\quad k_U,k_I>0.
```

This is explicitly a **reduced-form willingness sensitivity**, not a
microfoundation of purely profit-maximizing perfectly informed traders.
In particular, it permits informed execution even at $`s\geq\Delta`$.
One could interpret non-informational motives or pressure to trade as
missing influences, but this implementation does not model or claim to
identify their distributions. Use C to check dependence on the execution
assumption, not as evidence that informed agents rationally accept losses.
Only one smooth alternative is introduced.

## Arrival volume and conditional composition

Total probability gives

```math
f=(1-\alpha)p_U+\alpha p_I,\quad E[V_T]=Tf.
```

For fixed probabilities and IID arrivals,

```math
V_T\sim\mathrm{Binomial}(T,f),\quad
\mathrm{Var}(V_T)=Tf(1-f).
```

Expected informed/uninformed counts are $`T\alpha p_I`$ and
$`T(1-\alpha)p_U`$. Individually each count has a binomial marginal;
the informed/uninformed/no-fill counts are jointly multinomial, not
independent. Varying deterministic probabilities gives a Poisson-binomial
volume; adaptive probabilities or dependent arrivals can invalidate even
that description.

For $`f>0`$, Bayes' theorem gives $`\beta=P(I=1\mid F=1)=\alpha p_I/f`$.
At $`f=0`$, both beta and profit per execution are undefined. Implementations
must preserve this as `None`/JSON `null`, not zero. Per-arrival markout
remains zero for a zero-volume policy; that is loss avoidance, not profit.

## New markout and portfolio moments

Define $`Y=F(s-c-XD)`$, $`a=s-c`$. By conditional expectation:

```math
g=E[Y]=(1-\alpha)p_Ua+\alpha p_I(a-\Delta),\qquad
h=E[Y\mid F=1]=a-\beta\Delta,\qquad g=fh.
```

The uninformed conditional second moment is $`a^2+\Delta^2`$;
the informed payoff is $`a-\Delta`$. Therefore

```math
E[Y^2]=(1-\alpha)p_U(a^2+\Delta^2)+\alpha p_I(a-\Delta)^2,
\quad v=\mathrm{Var}(Y)=E[Y^2]-g^2.
```

An equivalent, numerically stable total-variance calculation adds the
within-uninformed variance and squared deviations of the uninformed,
informed and no-fill component means from $`g`$.

Let $`Z=FX`$. Symmetric type-conditional willingness implies
$`E[Z]=0,\ E[Z^2]=f`$. Then $`Q_{t+1}=Q_t-Z_t`$ gives

```math
E[Q_T]=0,\quad\mathrm{Var}(Q_T)=Tf.
```

Conditional on $`V_T=v_0`$, terminal inventory is
$`v_0-2B`$, where $`B\sim\mathrm{Binomial}(v_0,1/2)`$.
It is a symmetric lazy random walk, not generally the earlier fixed-T
binomial inventory law.

For pre-trade inventory $`Q_t`$, the direct accounting identity is still

```math
\Delta W_t=Q_tD_t+Y_t.
```

With fixed spread and parameters, $`E[Y_t\mid\mathcal F_t]=g`$ and
$`E[Q_tD_t\mid\mathcal F_t]=0`$. Within-step covariance is

```math
Q_tE[D_tY_t]=Q_t\{aE[FD]-\Delta^2E[FX]\}=0.
```

Both expectations vanish by conditional sign symmetry; dependence between
the informed sign and movement is **not** ignored. Centered wealth
increments are martingale differences, so cross-time covariance terms
vanish by conditioning on past history. Since $`E[Q_t^2]=tf`$:

```math
\boxed{E[W_T-W_0]=Tg,\quad
\mathrm{Var}(W_T-W_0)=Tv+\Delta^2 f\,T(T-1)/2.}
```

Deterministic initial inventory q adds $`Tq^2\Delta^2`$ to the variance.
In particular, zero executions imply zero trade markout, not zero portfolio
risk when initial inventory is nonzero.

Setting both probabilities to one recovers every Phase 1/4 moment. These
derivations do not automatically apply to inventory-dependent willingness,
adaptive spreads, directional execution asymmetry, correlated arrivals,
random magnitudes or stopping at invalid quotes.

## Prespecified limited validation

This phase does not run final parameter sweeps.

- Exact rational enumeration: generic type-specific probabilities such as
  1/2 and 3/4, plus mandatory and zero-volume boundaries, at T=1–3.
- Exponential enumeration: Decimal arithmetic at 60 digits, explicitly
  labelled high-precision numerical rather than rational exactness.
- Independent engine paths: all three models, equality/below/above threshold,
  extreme/no/all-informed cases, zero movement, and no-fill revaluation.
- Stochastic diagnostic seed 20261227, 2,000 independent replications per
  selected case, T=100; no pilot-driven or post-outcome size tuning here.
  Cases: mandatory; reservation below/equal/above threshold; reservation
  fully informed at threshold (no execution); smooth kU>kI, =, <; zero
  movement at full information; and a very-low-volume smooth case.
- Means and variances use the already documented replication-level
  moment SEs and seven-SE diagnostic gate. With 10 cases and three primary
  variables (volume, markout, wealth), this gives 60 comparisons; bounded
  numerical tolerance 1e-10. This is not a finite-sample simultaneous test.
- Conditional estimands use pooled numerators divided by total fills:
  trade-weighted beta and markout per execution. Undefined replication
  ratios are never averaged. Ratio SEs use replication-level influence
  values $`A_r-\hat r B_r`$, divided by mean denominator and sqrt(R).
  No-fill pooled samples return null. If fewer than 100 total fills are
  observed, conditional inference is labelled sparse/inconclusive rather
  than certified by a wide interval.
- Numerical grid optimization is deterministic analysis of a specified
  finite domain, not a statistically selected trading result.

## Implemented interfaces and numerical behavior

`MandatoryExecution`, `ReservationValueExecution` and `SmoothExecution`
are immutable parameter objects. `run_event_driven(..., execution=model)`
and `run_vectorized(..., execution=model)` enable optional execution.
Omitting the argument preserves the mandatory model and its original trace
keys/summary values. The shared result container has an optional `research`
field; it is not passed to the maker.

The event engine calculates willingness from half the committed ask-minus-
bid spread. The vector engine independently implements the three probability
specifications without calling the event model's willingness/probability
methods. Both use the same pre-generated execution uniform exactly once.
The NumPy path independently calculates realized fills, cash and positions.
The accounting ledger and matching engine were not modified.

Optional traces add `filled` and `executed_sign`. Potential `customer_sign`
remains present on declined arrivals. `execution_price=0` is an explicit
no-fill sentinel, interpreted only together with the fill mask; zero is
never an actual exchange execution price. Hidden informed arrival/fill
counts live in the separate researcher record. The public quote observation
and maker constructor contain none of those labels or probabilities.

Sampling compares log uniforms to log probabilities, avoiding exp underflow.
A structural zero (reservation rejection) is distinct from a positive
exponential probability too small for ordinary float exponentiation.
The analytical API uses 60-digit Decimal calculations and serializes
probabilities as decimal strings; for example exp(-1000) remains positive.
Values outside even Decimal's exponent range raise explicitly.

Finite random generators have finite uniform resolution. Retaining a
positive theoretical probability does not make probabilities far below
that resolution empirically measurable. A uniform of zero is a valid
stored primitive; it selects any strictly positive probability under the
inverse-CDF convention. Extreme low-probability simulation should not be
interpreted as a calibrated experiment. No underflowed theoretical number
is silently labelled structural zero.

Equal probabilities are handled by the exact identity beta=alpha. The
initial implementation's Decimal division produced a spurious 1e-60 uplift
in this case. Tests caught it; the calculation was corrected without
loosening tests. For other exponential results, 60 digits denotes arithmetic
precision, not symbolic exactness.

## Executed validation results

Generated artifacts:

- `results/metadata/phase5-enumeration.json`: **19 cases**, **3,320 paths**;
  rational and 60-digit numerical enumeration separately labelled.
  Moment/composition checks use Decimal tolerance
  $`10^{-45}(1+|\text{expected}|)`$, not float truncation.
- `results/metadata/phase5-analysis.json`: theoretical worked examples,
  complete feasible grids and bounded continuous reservation candidates.
- `results/metadata/phase5-diagnostics.json`: 10 prespecified cells,
  2,000 independent replications each, 100 arrivals per replication.
- Files suffixed `before-final-audit` retain earlier Phase 5 output records.
  Earlier-phase artifacts were not replaced.

All **60 primary seven-SE checks passed**. Secondary inventory moment
checks also passed. Two theoretical values fall outside marginal 95%
intervals; one is in the sparse case where asymptotic intervals are not
strong validation evidence. Intervals were not widened or selectively omitted.

At alpha=0.3, Delta=0.1, maker cost=0.005:

| Model / half-spread | Theoretical fill rate | Theoretical beta | Theoretical g | Theoretical h |
|---|---:|---:|---:|---:|
| Mandatory / 0.05 | 1 | 0.300000 | 0.015000 | 0.015000 |
| Reservation kU=20 / 0.05 | 0.557516 | 0.538102 | −0.004912 | −0.008810 |
| Reservation kU=20 / 0.10 | 0.094735 | 0 | 0.009000 | 0.095000 |
| Reservation kU=20 / 0.12 | 0.063503 | 0 | 0.007303 | 0.115000 |
| Smooth kU=80,kI=20 / 0.02 | 0.342424 | 0.587273 | −0.014973 | −0.043727 |
| Smooth kU=kI=20 / 0.05 | 0.367879 | 0.300000 | 0.005518 | 0.015000 |
| Smooth kU=20,kI=60 / 0.05 | 0.272452 | 0.054821 | 0.010767 | 0.039518 |

These are derived predictions. Selected independent diagnostic observations:

| Case | Observed fill rate | Pooled beta [95% CI] | Pooled h [95% CI] |
|---|---:|---|---|
| Reservation below threshold | 0.557345 | 0.536418 [0.533430, 0.539406] | −0.008646 [−0.009159, −0.008134] |
| Smooth uninformed more sensitive | 0.341870 | 0.586480 [0.582765, 0.590195] | −0.043186 [−0.043803, −0.042569] |
| Smooth informed more sensitive | 0.273345 | 0.054766 [0.052835, 0.056697] | 0.039807 [0.038961, 0.040653] |

The sparse case produced only **10 executions**, with 1,990 zero-fill
replications. Its observed beta=0.5 and h=−0.035 are retained, but conditional
intervals are null and conclusions are explicitly inconclusive. Theoretical
beta=0.3 and h=0.015 do not make those ten trades representative.
The two structural zero-volume cases have null beta/h, zero trading costs
and zero markouts, not fictitious zero-valued conditional profits.

## Reproduction

```text
python -m pytest -q
python -m market_making.validate_execution enumeration --output results/metadata/phase5-enumeration.json
python -m market_making.validate_execution analysis --output results/metadata/phase5-analysis.json
python -m market_making.validate_execution diagnostics --output results/metadata/phase5-diagnostics.json
```

These are limited implementation/economic-mechanism diagnostics. No final
research sweep, strategy tuning on evaluation results or real-market
performance conclusion is included.

## Critical scientific self-review

| Classification | Finding and disposition |
|---|---|
| Critical | None identified in the executed review. |
| Major — resolved | Equal execution probabilities acquired a tiny nonzero uplift through division rounding, potentially misclassifying the direction of selection. Enforced the exact equal-probability identity; retained strict tests. |
| Minor — resolved | A blanket absolute grid tie tolerance could group extremely small positive objectives indiscriminately. Default tolerance is now zero, sign classes never mix, and tiny positive probabilities/objectives remain distinguishable from structural zero. |
| Minor — clarified | A continuous zero-volume optimum is a flat interval, not just endpoint candidates. Interval metadata now accompanies candidate lists. |
| Interpretation limitation | Smooth willingness is reduced-form, not a fully rational informed reservation rule. This is disclosed in assumptions, outputs and README. |
| Statistical limitation | Ten sparse-case fills cannot establish conditional composition/profitability; no conditional CI or strong validation claim is made. |
| Numerical limitation | Decimal theory preserves tiny positive probabilities, but finite RNG resolution limits rare-event simulation. |
| Scope limitation | Finite-grid maxima and bounded candidate calculations are not unrestricted or real-market optimality claims. |

Review checked one-time willingness sampling, customer/maker fee separation,
Bayesian conditioning, undefined conditional values, threshold jumps,
no-fill inventory revaluation, covariance assumptions, mandatory recovery
and independent simulation calculations. No unresolved critical or major
correctness finding remains. This is AI-assisted self-review, not external
scientific replication or a competency certification.
