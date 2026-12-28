# Statistical methodology — Phase 6 protocol v1

Status: prospective final-experiment specification, frozen for user review.
Phase 4/5 diagnostics and the Phase 6 planning pilot are development evidence.
See [research-design.md](research-design.md) for scope and budgets and
[controlled-comparisons.md](controlled-comparisons.md) for attribution.

## Estimands, units and sampling units

For replication r with T potential arrivals, F is the fill indicator,
I the informed-type indicator, Y the net one-step trade markout,
Q the post-step inventory and W marked portfolio wealth.
One independent replication is the sampling unit for paths and comparisons.
Within-path wealth observations are **not** IID.

| Quantity | Population estimand | Estimator and units |
|---|---|---|
| **Primary: net markout per potential arrival** | g=E[Y] | mean of Zr=sum(Yrt)/T; currency/arrival |
| Markout per execution | h=E[Y]/E[F], only f>0 | sum of all markouts / all fills; currency/execution |
| Execution rate | f=E[F] | all fills/(RT); probability |
| Informed execution share | beta=E[IF]/E[F], only f>0 | informed fills / all fills; probability |
| Expected total P&L | E[WT-W0]=Tg here | mean marked terminal wealth change; currency |
| Terminal wealth SD | sqrt(Var(WT-W0)) | square root of unbiased sample variance; currency |
| Probability of loss | P(WT-W0<0) | mean terminal-loss indicator; probability; zero is not loss |
| Maximum drawdown | E[max(t<=T){max(u<=t)Wu-Wt}] | mean replication maximum currency drawdown, including W0 |
| Terminal RMS inventory | sqrt(E[QT²]) | sqrt(mean(QrT²)); units of asset |
| Time RMS inventory | E[sqrt(sum(t=1..T)Qt²/T)] | mean of path RMS; asset units; distinct from terminal RMS |
| Volume / selection / total effects | gB-gA / gC-gB / gC-gA | mean paired differences in Z; currency/arrival |
| Break-even alpha | feasible positive-volume roots of g(alpha,s)=0 | analytic roots and empirical brackets; fraction of arrivals |
| Optimal executable half-spread | argmax over declared tick grid of g or defined h | all analytic ties; empirical selection below; currency |
| Regret at s | max_grid g - g(s) | exact analytic regret and held-out contrasts; currency/arrival |

Using potential arrivals as denominator compares opportunity-normalized
profit across differing volumes. A strategy that barely trades cannot
appear superior solely because it conditions on its few executions.
Cumulative markout and portfolio wealth are labelled separately: the latter
includes inventory revaluation, even during no-fill steps.

## Intervals and degenerate cases

- Confidence level: 95%. Primary mean intervals use sample SE across
  independent replications, `sd(Z)/sqrt(R)`, with normal critical values.
  At R>=2,000 this is a Monte Carlo approximation, not an exact coverage claim.
- For IID fills use Wilson binomial intervals over RT trials. Conditional on
  the number of fills, informed fill labels are IID Bernoulli(beta), so
  Wilson intervals apply to beta. These are justified only for this fixed,
  IID, sign-symmetric execution model.
- Terminal loss uses a Wilson interval over R independent terminal paths.
- Variance SE uses the replication influence values
  `(Wr-mean(W))²`; SE is their sample SD divided by sqrt(R).
  Intervals are asymptotic and lower endpoints truncated at zero.
  SD intervals transform variance-interval endpoints.
- Paired differences of marginal variances use influence differences
  `(WCr-mean(WC))²-(WBr-mean(WB))²`, not independent-arm SEs.
- Drawdown and mean time RMS use replication means/SEs. For terminal RMS,
  first form an interval for E[QT²], truncate its lower bound at zero,
  then take square roots.
- An empirically constant sample is labelled **empirically degenerate**,
  not proof of zero population uncertainty. A known structural constant
  (e.g. zero movement and no other random payoff component) may be labelled
  exact only with its analytic justification.
- Retain estimates and precision failures; do not widen intervals until
  a theoretical value is included. Normal mean intervals in sparse cases
  are diagnostic approximations, not strong validation evidence.

## Precision and fixed budgets

SE and confidence half-width are different: at pointwise 95% confidence,
half-width is approximately 1.96 SE. For a known one-step variance v,
the planned markout SE is sqrt(v/(RT)). Required replication count for
half-width epsilon is `ceil(z² v/(T epsilon²))`, with minimum R=2,000
for final mean experiments. There is no relative-error target for g.

| Outcome | Target | Minimum / fixed budget / cap | If missed |
|---|---|---|---|
| g near or away from zero | pointwise half-width <=0.001 currency/arrival | R>=2,000, T=100; E4 held-out R=4,000; cap as in configuration | report achieved width and inconclusive precision |
| Fill rate | pointwise half-width <=0.0025 probability points | 200,000 arrivals per ordinary cell; worst-case requirement about 153,659 | report width; no seed searching |
| beta | maximum distance from estimate to Wilson endpoint <=0.025 | expected-count planning: worst-case approx 1,537 fills; actual interval governs | apply sparse classification |
| Conditional h | conservative 95% half-width <=0.002 currency/execution | expected fills >=ceil(2 Delta² log(40)/0.002²); e.g. 18,445 at Delta=.1 | apply sparse classification |
| E3 paired effects | simultaneous half-width <=0.001 currency/arrival | 6 triplets, R=4,000, T=100; 18-effect family | retain wide intervals and report failure |
| Terminal wealth variance | relative SE <=5% where variance>0 | E6 fixed R=9,000 per arm/horizon, no increase after results; future amendment cap 10,000 | report shortfall, no retrospective acceptance change |
| Paired wealth-variance difference | absolute SE and interval, no relative target near zero | same E6 replication rows | no claim of equivalence from an insignificant difference |
| Loss, drawdown, inventory summaries | descriptive 95% intervals | same E6 rows, no separate stopping rule | label uncertainty; no confirmatory tail claims |

For E3, use the analytically derived shared-uniform covariance in
`controlled.py` to predict variance of paired differences. Actual intervals
use observed differences. The E3 family contains **six scenarios times three
effects = 18 intervals**; z=Phi^-1(1-.05/36).
Minimum budget is R=4,000, maximum is the same in this protocol; if formula
planning predicts a miss, the cell is labelled low-precision prospectively.
The machine-readable precision table records each cell's expected fills,
predicted mean half-width and the formula-based required R.

Phase 4: 10/15 cells missed a 5% relative variance-SE target at R=2,622.
Scaling its worst 7.98% yields about 4.31% at R=9,000 (4.57% at 8,000,
4.09% at 10,000). This is a planning extrapolation, not a guarantee.
Phase 5: ten fills and 1,990 zero-fill paths across 200,000 arrivals.
Those historical results, original rules and artifacts are preserved.

The pilot uses only R=200; it can assess runtime and approximate variance
constants, not establish final tail precision. It cannot authorize adaptive
sample-size increases. If targets fail in Phase 7, report that failure.
Any further sampling requires a dated amendment, fresh seed namespace,
new maximum budget, and separate original/amended results.

## Sparse policy

Every cell records total arrivals, observed/expected executions, informed
executions and zero-execution replication count. Zero-fill paths remain in
all unconditional estimates. No mean of nonempty per-path ratios is used.

Statuses are based on precision, not an arbitrary minimum trade count:

The adequate targets resolve composition differences of a few percentage
points and conditional-profit differences of a few accounting units.
The low-precision cutoffs (.10 probability and .01 currency) permit only
coarse mechanism comparisons; they cannot support claims about smaller
effects. These are prospective study conventions, not universal thresholds.

| Status | beta | h |
|---|---|---|
| Adequate | max Wilson endpoint distance <=.025 | max conservative endpoint distance <=.002 |
| Low precision | >.025 and <=.10 | >.002 and <=.01 |
| Inconclusive | >.10 | >.01 |
| Undefined | zero observed fills | zero observed fills |

For h, each executed markout is bounded in
`[s-c-Delta, s-c+Delta]`. A conditional-on-count Hoeffding interval has
half-width `Delta*sqrt(2 log(40)/Nfill)`, clipped to those bounds.
This intentionally conservative finite-sample policy does not collapse to
zero width just because a sparse observed sample is constant.
For beta, use Wilson rather than a Wald interval, including at 0/1 counts.
Zero observed fills with f>0 is an undefined **sample estimate**, not a
structurally zero population. At theoretical f=0, h and beta are also
undefined population quantities. Never substitute zero.

## Pairing, streams and multiplicity

Seed namespaces are specified in the configurations. A replication address
is `100000*group + r`, r=0,...,R-1. `RandomStreams.from_seed` preserves its
original four PCG64/SeedSequence children in order:
price, type selection, uninformed sign, execution.
Within a group, all arms/spreads use identical primitive tapes. Horizons
share prefixes. Replication identifiers are independent; curves within
a replication are correlated. Separate groups have disjoint addresses.

Calculate C-A, B-A, C-B and wider-minus-baseline differences **per row**,
then estimate their mean and SE. Save replication IDs with results.
Report `Var(paired difference)/(Var(left)+Var(right))` as a CRN diagnostic:
below one is a gain, above one a loss, zero denominator is undefined.
Never switch seeds because the coupling was inefficient.

E3's 18 intervals use Bonferroni simultaneous coverage (asymptotic normal
component intervals). Other plotted intervals are explicitly pointwise.
No universal claim across all cells is inferred from individual intervals.
H1–H5/H7/H9 identities are checked algebraically, not discovered through
p-values. Exploratory sensitivity panels carry no family-wide significance
claim. Held-out E4 comparisons are descriptive pointwise contrasts; if a
later report requires a family-wide claim, an amendment must specify it
before inspecting those evaluation contrasts.

## Break-even and bootstrap

Report the existing analytic break-even-fraction formula with feasibility
and positive-volume checks. At fixed spread the selective model's g is
affine in alpha because pU,pI do not depend on alpha; analytic interpolation
in alpha is therefore valid. For empirical curves, report grid brackets
first; linear interpolation is only a labelled estimator under that affine
model, not an extra observed tick.

Across spread, preserve:
1. Exact analytic/grid zero with positive volume.
2. Continuous-model sign-change bracket (not an exact root).
3. Bracket spanning a reservation discontinuity; do not infer a root.
   Call it a jump over zero only if one-sided analytical limits establish it.
4. Infeasible analytic root outside [0,1] or the declared spread domain.
5. Zero-volume boundary/region, with undefined h and beta.
6. No root/bracket and multiple brackets.

Sample estimates equal to zero are not declared exact population roots.
Use uncertainty bands and unresolved-sign labels for empirical cells.
Bootstrap whole replication rows of the spread/alpha curve, 2,000 draws,
using the separate bootstrap namespace plus a deterministic experiment/group
offset. Reclassify every draw; retain counts of no-root, multiple-root,
discontinuity and zero-volume outcomes. Report percentile intervals for
matched root branches only when >=95% of draws support the same unique
continuous branch. Otherwise report bracket sets and topology frequencies.
No interpolation across reservation thresholds, no deletion of failed
bootstrap branches. Bootstrap intervals quantify Monte Carlo uncertainty,
not discretization or model uncertainty.

## Optimization and held-out evaluation

Enumerate all 20 feasible ticks analytically, retain all tied maximizers
using the existing zero-default-tolerance, 60-digit objective comparison.
Document grid-boundary optima and zero-volume optima. The primary optimizer
maximizes g; h is a distinct conditional objective.

Development: `quick` profile, R=2,000, T=100, three models, all 20 ticks.
Choose the empirical g maximizer; on an exact sample tie choose the smallest
tick. Save the choice and development checksum before opening evaluation.
Do not use evaluation results to retune.

Evaluation: independent `evaluation` profile, R=4,000, T=100, the same full
grid predeclared so no post-selection config editing is required. Primary
reporting concerns the frozen choice, baseline .05, analytic optimum(s)
and adjacent ticks to the frozen choice. Save/report the full grid too;
do not promote its observed maximum as a new selected strategy.

Define economically near-optimal as analytic regret <=0.001 currency per
potential arrival (one accounting unit per opportunity; not an exchange
tick or a percentage return). Report exact regret and held-out g contrasts.
This tolerance is a disclosed synthetic-study convention, not a universal
economic materiality threshold.
