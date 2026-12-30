# Mathematical revision — v1.1.0

[Report](../report/market-making-adverse-selection.pdf) ·
[Documentation](README.md) · [Reproduction](reproducibility.md)

These are **post-study analytical extensions**. The original predictions,
prospective hypotheses, Monte Carlo results and configurations are preserved.
The report contains numbered propositions and proofs; this page summarizes
the definitions and their domain restrictions.

## States and signed allocations

Write $`a=s-c`$, with nonnegative half-spread, execution cost and movement
magnitude. Arrival fraction and execution probabilities lie in $`[0,1]`$.
For $`f>0`$:

```math
g(f,\beta)=f(a-\beta\Delta),\qquad
A=g(1,\alpha),\ B=g(f,\alpha),\ C=g(f,\beta),\ D=g(1,\beta).
```

```math
V_1=(f-1)(a-\alpha\Delta),\quad S_1=-f\Delta(\beta-\alpha),
\qquad
S_2=-\Delta(\beta-\alpha),\quad V_2=(f-1)(a-\beta\Delta).
```

Both orders sum to $`L=C-A`$. For $`f<1`$, the volume effects have opposite
signs exactly when $`(a-\alpha\Delta)(a-\beta\Delta)<0`$.
Under adverse selection, that is $`\alpha\Delta<a<\beta\Delta`$.

The original B is implementable by type-independent random thinning.
Fixed arrival mass requires $`f\beta\leq\alpha`$ and
$`f(1-\beta)\leq1-\alpha`$. At unit execution this forces
$`\beta=\alpha`$: D is generally infeasible without changing the population
or constraints. The reversed order is an analytical sensitivity, not a new
experimental arm or a trading strategy.

## Closed-form reservation result

For $`p_I=1`$, set $`K=(1-p_U)(1-\alpha)`$. Then:

```math
V_1=-K(a-\alpha\Delta),\qquad S_1=-K\alpha\Delta,\qquad L=-Ka.
```

For $`K>0`$ and $`a\ne0`$:

```math
R_1=\frac{S_1}{L}=\frac{\alpha\Delta}{a}.
```

If additionally $`\Delta>0`$, this equals $`\alpha/\alpha^\star`$, where
$`\alpha^\star=a/\Delta`$. The common factor K cancels from the ratio;
absolute effects still depend on execution probability. The actual strict
reservation model requires $`s<\Delta`$ to have $`p_I=1`$.

With positive net spread, below mandatory break-even the effects are both
nonpositive; at break-even volume contributes zero; above it volume reduction
is beneficial and the signed selection allocation exceeds 100%.
A negative net spread instead permits a negative signed allocation of a
positive total improvement. These ratios are not conventional percentage shares.

For general execution probabilities:

```math
L=(f-1)a+\alpha(1-p_I)\Delta,\qquad
S_1=-\alpha(1-\alpha)\Delta(p_I-p_U).
```

```math
aS_1-\alpha\Delta L=\alpha\Delta(1-p_I)(a-\alpha\Delta).
```

When $`aL\ne0`$ and $`\alpha\Delta>0`$, the simplified identity therefore
holds exactly if $`p_I=1`$ **or** the mandatory mean is zero.
With zero informed mass or zero movement it holds trivially wherever defined.

### Boundaries

- At $`\alpha=1`$ or $`p_U=1`$ in the restricted regime, K and total change
  vanish: ratios are undefined.
- At $`\alpha=0`$, selection is zero; its ratio is zero only for nonzero total change.
- At $`p_U=0,\alpha>0`$, fill is alpha and all executions are informed.
  At zero alpha too, execution composition is undefined.
- At $`s=c`$, restricted volume and selection effects can cancel exactly.
- At $`\Delta=0`$, the mandatory break-even fraction is undefined.
  The strict reservation rule has no informed executions at nonnegative spreads.
- At zero execution, A/B/C unconditional expectations remain defined, but
  beta, profit per execution, D, reversed effects and Shapley allocations do not.
- Any zero total change makes attribution ratios undefined, never automatically zero.
- A mandatory break-even fraction outside $`[0,1]`$ is not a feasible crossing.

## Interaction and Shapley allocation

```math
\frac{\partial g}{\partial f}=a-\beta\Delta,\qquad
\frac{\partial g}{\partial\beta}=-f\Delta,\qquad
\frac{\partial^2g}{\partial f\,\partial\beta}=-\Delta.
```

```math
I=C-B-D+A=-\Delta(f-1)(\beta-\alpha).
```

For reduced volume and positive movement, I is positive under adverse selection,
negative under favorable selection, and zero when either factor is unchanged.

```math
V_{\mathrm{Sh}}=(f-1)\left[a-\frac{\Delta(\alpha+\beta)}2\right]=V_1+I/2,
\qquad
S_{\mathrm{Sh}}=-\frac{1+f}{2}\Delta(\beta-\alpha)=S_2+I/2.
```

Their sum is L. Symmetric allocation of the interaction follows averaging
both orders, not a uniquely correct economic or causal interpretation.
For nonzero L, $`R_2=R_1/f`$ and $`R_{\mathrm{Sh}}=(1+1/f)R_1/2`$.

The central analytical comparison is generated in
[the report table](../report/attribution-table.tex), using
[full-precision output](../qa/analytical-v1.1.0.json).
The exact two-thirds volume-first result explains the original empirical
approximately 66.62%; alternative analytical allocations do not replace
the original paired uncertainty estimates.

## Reservation optimization

```math
g(s)=
\begin{cases}
(1-\alpha)e^{-ks}(s-c)+\alpha(s-c-\Delta),&s<\Delta,\\
(1-\alpha)e^{-ks}(s-c),&s\geq\Delta.
\end{cases}
```

The upper-branch optimum for alpha below one is
$`\max(\Delta,c+1/k)`$. Below the threshold the derivative is
$`(1-\alpha)e^{-ks}[1-k(s-c)]+\alpha`$.
Its extended minimum is $`\alpha-(1-\alpha)e^{-(kc+2)}`$ at
$`c+2/k`$; eligible zero crossings and endpoints supply global candidates.
At positive Delta, the upward jump is exactly $`\alpha c`$.

A sufficient condition for global threshold optimality is
$`\Delta\geq c+1/k`$ and $`\alpha\geq(1-\alpha)e^{-(kc+2)}`$.
The first condition is necessary when alpha is below one; the second is not.
The central parameters satisfy both. Counterexamples in the reproducible output
include a slow uninformed decay with optimum 0.205 and a low-informed-mass
configuration with an optimum strictly below its threshold.

Continuous optima are not executable tick-grid optima. Uninformed-only
continuous spread 0.055 becomes 0.06 on the specified 0.01 grid.
At alpha one, all spreads at or above Delta maximize zero profit at zero volume.

## Verification and references

`python tools/revision_analysis.py --check` verifies the analytical outputs,
report table and original interval-exclusion counts. New tests use exact rational
state comparisons, deterministic parameter sweeps and the original grid evaluator.
Continuous candidate locations use the existing bounded float solver; values
use 60-digit decimal arithmetic. The numerical search range is documented in its API.

- Shapley, L. S. (1952), *A Value for N-Person Games*, RAND P-295.
  [Original source](https://www.rand.org/pubs/papers/P295.html), DOI 10.7249/P0295.
- Shorrocks, A. F. (2013), *Decomposition procedures for distributional analysis:
  a unified framework based on the Shapley value*, **The Journal of Economic
  Inequality**, 11, 99–126.
  [Publisher](https://doi.org/10.1007/s10888-011-9214-z).
  Online publication was in 2012; 2013 is the issue year.

These references support the attribution framework; no claim of novelty for
the model-specific applications is made.
