# Research design — Phase 6 protocol v1

**Status:** frozen for user review before Phase 7. Final experiments require
user authorization. No final sweep or research figure was generated in
Phase 6. This is a prospective protocol for the remaining experiments,
**not a claim that the whole project was preregistered**.

## Research questions and evidence categories

Central question: **How does endogenous execution selection affect market
maker profitability, and when can spread adjustment mitigate adverse
selection losses?**

Secondary questions address volume versus composition attribution,
break-even informed participation/spread, conditions for rising informed
execution share and falling profit per execution, inventory risk, execution
model sensitivity and stability of optimal executable spreads.

| Category | Examples and interpretation |
|---|---|
| Mathematical identities | Bayes conditioning, exact cash/wealth accounting, additive attribution; verify algebra, not statistical significance |
| Analytical predictions | g, beta derivatives, break-even formulas, IID inventory and wealth moments; conditional on model assumptions |
| Prior implementation diagnostics | Phase 4's 15 cells, 2,622 replications and variance-precision shortfall; Phase 5's 19 enumerations, ten diagnostic cells and ten-fill sparse case |
| Previously observed numerical/exploratory findings | Phase 5 finite-grid g optima .20/.10/.16 for mandatory/reservation/smooth baseline; differing g/h optima; multiple smooth crossings; reservation threshold jump |
| Prospective final simulations | E1–E7 below with fresh full/evaluation namespaces; Monte Carlo accuracy and finite-grid selection behavior |
| Sensitivity analysis | E7's one-at-a-time parameter changes; no search for the most attractive model |
| Planning evidence | Phase 6 limited runtime/precision pilot and engine checks; not final hypothesis evidence |
| Optional extensions | Adaptive/inventory-constrained strategies, other processes, external replication; outside this protocol |

The [hypothesis register](hypotheses.md) specifies H1–H9, variables, controls,
estimands, contradictions and evidence requirements. Most directional
predictions are mechanical consequences of the synthetic assumptions.
Scientific value lies in transparent attribution, comparing objectives,
finite-grid costs and quantifying risk under explicit assumptions—not
discovering a real-market trading edge.

## Common parameters and price domain

Baseline: reference 100, inventory/cash zero, tick .01, accounting unit .001,
half-spread .05, Delta .10, cost .005, alpha .30 and reservation kU=20.
All units are synthetic currency or asset units, never annualized returns.
One unit is quoted on each side; customer willingness is sampled once.

Analytical grids: alpha=0,.05,...,1 and spread=.01,.02,...,.20.
Every spread is executable around the declared reference and movement
lattice. Full analytical surfaces are cheap; Monte Carlo uses the selected
cells below. Costs, movements and sensitivity grids are used one at a time,
not in an unnecessary Cartesian product.

An additive symmetric walk has no positive lower bound over an unlimited
horizon. At each finite T use
`initial_reference=max(100, T*Delta+1)` in all compared arms.
Then even the worst T downward moves leave positive reference and quotes
for every spread <=.20. For E6, references are 100 through T=300, 101 at
T=1,000 and 301 at T=3,000. P&L with zero initial inventory is translation
invariant; this changes the price level, not profitability or risk.
Never discard or resample a path because its price is unfavorable.
These results do not describe an infinite-horizon positive-price process.

## Models and controlled comparisons

A: mandatory. B: research-only random thinning at the selective model's
unconditional fill rate. C: reservation-value or existing smooth execution.
B is calibrated separately for each cell using true alpha, outside the
maker interface; it is not an implementable strategy.

Expected volumes match; realized counts need not. Each replication shares
the four primitive streams across arms. Derivations and boundary conditions
are in [controlled-comparisons.md](controlled-comparisons.md).

For the requested reservation example:

| Quantity | Theoretical currency per arrival |
|---|---:|
| gA | +0.0150000000 |
| gB | +0.0083627341 |
| gC | -0.0049117976 |
| Volume effect | -0.0066372659 |
| Selection effect | -0.0132745317 |
| Total effect | -0.0199117976 |

The exact one-third/two-thirds allocation holds only for this configuration.
No general effect percentages are planned; absolute effects remain primary.
B/C share the entire marginal inventory law, not realized paths or wealth
distributions. Here vC-vB=-.00114889829 currency² per step.

## Final experiment matrix

All Monte Carlo cells use the independently implemented vectorized engine.
The actual-book engine is used for the integration subset below.
All T=100 cells use reference 100. `R` counts independent replications **per
cell**; cells in a paired group share those replication identifiers.
Full expanded cells, parameter values and groups are in `configs/`.

| Experiment and objective | Final grid / scenarios | R, T | Required tables and figures | Estimated simulation seconds |
|---|---|---|---|---:|
| E1: mandatory linearity and break-even | 21 alpha values, baseline otherwise | 2,000; 100 | g estimates/theory/errors/SE; analytic and empirical alpha root; Fig 1 | 23 (70 allowance) |
| E2: endogenous composition and local spread effects | reservation kU20; smooth (80,20),(20,20),(20,60), each at s=.02,.05,.09,.10,.12,.20: 24 cells | 2,000; 100 | f, beta, h, counts/statuses, adjacent-spread contrasts; Figs 2,4,6 | 27 (80) |
| E3: volume/composition attribution | six scenarios below, A/B/C in each: 18 cells | 4,000; 100 | paired volume/selection/total effects, 18 simultaneous intervals, CRN efficiency; Fig 3 | 40 (120) |
| E4: objective differences and selected-spread regret | all 20 spreads; mandatory, reservation kU20, smooth (80,20) | development 2,000; evaluation 4,000; T100 | all analytic optima, development choice, held-out contrasts, neighbors/regret; Figs 4–6,10 | 66+133 (199+399) |
| E5: break-even and surface validation | analytical 21x20 for three E4 models; MC reservation and smooth (80,20), alpha=.1,.5,.9 x s=.03,.10,.18: 18 cells | 2,000; 100 | surfaces, root/bracket topology, selected-cell residuals; Fig 7 | 20 (60) |
| E6: inventory/wealth scaling and matched risk | A/B/C reservation baseline at T=10,30,100,300,1000,3000: 18 cells | 9,000; each stated T | inventory frequencies/RMS, markout/wealth variances, paired variance difference, loss/drawdown; Figs 8,9 | 392 (1,175) |
| E7: robustness and optimal-spread stability | 14 OAT scenarios below; analytical full spread grid; MC at fixed s=.05 | 2,000; 100 | g/f/beta, analytic optimal ticks and near-optimal sets, regret; Fig 10 | 16 (47) |

Times are horizon-stratified projections from the limited local pilot,
rounded; parenthetical values apply a 3x allowance. They exclude final
bootstrap, figure rendering and report work, which are not yet executed.
E1/E2/E5/E7 use pointwise replication-mean or binomial intervals; E3 uses
paired differences; E4 uses held-out paired contrasts; E6 uses replication
moment and influence-function uncertainty. Detailed estimands and intervals
are in [statistical-methodology.md](statistical-methodology.md).

**E3's six scenarios**, with baseline parameters unless overridden:
1. Reservation below threshold, s=.05.
2. Reservation at threshold, s=.10.
3. Reservation with negative mandatory profitability, alpha=.70.
4. Adverse smooth selection, kU80/kI20, s=.02.
5. Favorable smooth selection, kU20/kI60.
6. Equal smooth sensitivities, kU20/kI20.

**E7's 14 labelled scenarios:** Delta=.05,.10,.20; cost=0,.005,.01;
reservation kU=5,10,20,40,80; smooth pairs (80,20),(20,20),(20,60).
Repeated baseline scenarios are intentionally separately seeded checks,
not extra independent economic configurations or separately counted claims.
The fixed .05 Monte Carlo tick avoids choosing validation cells after seeing
the analytic optimum. E4 handles actual optimization evaluation.

**Seed and stream policy by experiment:** full seed 620001, E1 group 1;
E2 groups 10–13; E3 groups 20–25; E5 groups 30–31; E6 group 40 with prefix
coupling across horizons; E7 groups 50–63. E4 development uses seed 610001,
evaluation 640001, groups 70–72. Replication address is group*100000+r.
Pilot uses 630001/groups 80–86, integration 650001/groups 90–95,100–101.
Bootstrap has its own 660001 namespace. Prior seeds 20261220–20261227
are never reused for final development/evaluation.

## Limited Phase 6 pilot actually executed

- Pilot: 27 arm/cells, 200 replications each, 2,820,000 arm-arrivals.
  Nine risk cells (three arms x T=100,1000,3000) plus six E3-style triplets
  at T=100. There are 1,400 independent tape replication addresses, with
  deliberate reuse across arms/horizons.
- Runtime: **7.80 seconds** for simulation, tape generation and collection
  on the available environment; Python 3.12.10 / NumPy 2.5.5.
- Separate single-path allocation probe: **874,645 traced bytes** at T3000.
  This measures Python/NumPy allocations, not process RSS or operating-system
  peak memory. The probe uses an additional pilot-only address, 9999999,
  at T3000; its 3,000 arrivals are excluded from the timing workload.
- Pilot compressed replication archive: **136,881 bytes**.
- Risk-cell relative wealth-variance SE: **14.63%–20.31%** at R200.
  Naive scaling to R9000 gives **2.18%–3.03%**; the older Phase 4 worst-case
  scaling gives **4.31%**. Neither guarantees precision; retain R9000.
- Analytical planning predicts all mean-markout half-width targets met.
  The largest E3 simultaneous paired half-width is .000439 currency/arrival.
  Five planned cells have expected fills below the conservative 1,537-fill
  beta planning budget; actual Wilson intervals determine their status.
- Observed paired markout CRN variance ratios ranged **0–0.8302**.
  Zero occurs in the equal-probability selection contrast; there B/C are
  coupled identically. Other ratios below one indicate pilot efficiency
  gains, not a universal guarantee.
- Integration: **24 cells x 3 replications x 30 arrivals**, 2,160
  arm-arrivals, both engines compared on every retained trace; **0.50s**.
  Includes favorable/adverse/equal cases, the threshold and alpha=0/1.
  Its separate allocation probe uses another 30 arrivals.

Artifacts: `results/metadata/phase6-pilot.json`,
`phase6-pilot-replications.npz`, corresponding integration files and
`phase6-precision-plan.json`. No pilot interval is promoted to final evidence.
Archive row r has replication address `group*100000+r` from its configuration;
columns are specified in the JSON record.

## Computational and storage budget

| Profile | Arm cells | Arm replications | Independent tape addresses | Arm arrivals |
|---|---:|---:|---:|---:|
| Quick development (E4) | 60 | 120,000 | 6,000 | 12,000,000 |
| Full (E1–3,E5–7) | 113 | 388,000 | 75,000 | 142,480,000 |
| Independent E4 evaluation | 60 | 240,000 | 12,000 | 24,000,000 |
| **Total future** | **233** | **748,000** | **93,000** | **178,480,000** |

Distinguish arm replications from independent tape addresses: paired arm
outcomes are correlated. Total projected simulation runtime is **716s
(11.9 minutes)**, or **2,148s (35.8 minutes)** with a 3x allowance.
The raw pilot artifact also retains a simpler arrivals-only extrapolation;
the horizon-stratified planning file is preferred because it accounts
conservatively for per-path overhead at short horizons.

Use sequential cells or one paired group at a time; no unnecessary
event-history retention. Twelve 8-byte summary/ID fields per arm replication
budget about **71.8 MB uncompressed** across all future results.
The largest E6 group is about 15.6 MB; a bootstrap 4000x20 curve is .64 MB.
Allow **512 MB process RAM** and **250 MB output storage**, excluding Python
installation and future figures. These are engineering budgets, not measured
process peaks. Python/NumPy overhead and bootstrap work must be checked
when the Phase 7 runner is implemented. No GPU or parallel agent execution
is needed on the target 32 GB laptop.

## Figure specifications (planned, not generated)

Use distinct symbols/legends for theory versus simulation. All money axes
say currency, currency/arrival or currency/execution explicitly. Theory
requires no confidence band; simulation intervals measure MC error.
Pointwise intervals are labelled as such; only Fig 3's 18 effects have
the specified family adjustment. Do not connect across reservation jumps.

| Figure | Scientific question, data source | Axes and theoretical overlay | Simulation uncertainty, interpretation and limitations |
|---|---|---|---|
| 1. Profitability vs informed participation | H1/H2; E1 | x alpha (fraction), y g (currency/arrival); mandatory affine line and analytic root | independent-replication mean estimates/95% CIs; falling expected trade markout, not portfolio SD or real-market evidence |
| 2. Arrival vs executed informed share | H3/H4; E2 | x s (currency), y beta and horizontal alpha (fractions), model facets; analytic beta | pooled shares/Wilson CIs, sparse statuses; changes reflect conditional composition, not more informed arrivals; threshold branches separated |
| 3. Controlled contribution decomposition | H5; E3 | x six scenarios, y B-A and C-B (currency/arrival), total marker; analytic effects | paired simultaneous 18-effect intervals; signed components can offset; no general percentage allocation |
| 4. Execution probability vs spread | E2/E4 | x s (currency), y f (probability), analytic model curves | held-out fill fractions/Wilson pointwise intervals; no extrapolation past grid; reservation jump marked |
| 5. Profit per arrival vs spread | H6; E4 | x s, y g (currency/arrival), analytic full grid, baseline/selected/optimal tick markers | held-out replication CIs and paired contrasts; selected tick frozen; observed evaluation maximum not a new optimum |
| 6. Profit per execution vs spread | H4/H6; E2/E4 | x s, y h (currency/execution), analytic defined branches | pooled ratios with conservative conditional intervals; sparse/undefined values visibly omitted as undefined, not plotted as zero; differs from g |
| 7. Profitability heatmap | H2/H8; E5 | x s, y alpha, color g (currency/arrival); analytic root curves or bracket markers | selected MC cell residual/error annotations with pointwise CIs; no smooth contour across discontinuity, zero-volume regions separately shaded |
| 8. Inventory risk scaling | H7/H9; E6 | x T arrivals, separate y panels terminal RMS Q (units), Var cumulative markout and Var wealth (currency²); analytic sqrt(Tf), Tv and full wealth formula | replication/influence intervals; log axes only for positive quantities; distinguish asymptotic leading term from exact finite-T curve |
| 9. Terminal wealth distributions | H7/H9; E6 T=100,1000,3000 | x WT-W0 (currency), y empirical CDF (probability), A/B/C overlays; analytic mean/SD annotations, no Gaussian curve assumption | pointwise Wilson CDF intervals at fixed displayed x, loss probability interval; tail accuracy limited by R, no equality claim from similar curves |
| 10. Optimal-spread sensitivity | H6/H8; E4/E7 | x varied kU, cost or Delta in separate panels, y executable optimal s (currency); analytic maximizing sets and near-optimal ticks | E4 frozen development choice with held-out g intervals in separate inset; E7 simulation at .05 is validation, not empirical reoptimization; staircase/discontinuous optima are retained |

## Reproducibility and review freeze

Configuration files:

- `configs/phase6-quick.json`: E4 development, not a final result.
- `configs/phase6-full.json`: final E1–3/E5–7; not executed.
- `configs/phase6-pilot.json`: limited planning only.
- `configs/phase6-evaluation.json`: independent held-out E4; not executed.
- `configs/phase6-integration.json`: limited actual-book comparison.

`research_protocol.py` validates accounting/domain constraints, seed
separation, pairing budgets, output location and manifest consistency.
Each manifest lists every cell, parameters, engine, seed/address, R, T,
statistics, output, versions, configuration hash and source snapshot.
`precision_plan.py` calculates analytic precision tables without simulation.
`phase6_pilot.py` accepts only the exact pilot/integration configurations.

The null Git commit is genuine: `git rev-parse --show-toplevel` found no
repository. No Git history was invented. The freeze uses a sorted SHA256
checksum manifest of UTF-8/LF-normalized source, tests, documentation,
configurations, README and pyproject, plus a separate evidence index.
The manifest is an integrity/reproduction record, not a timestamp authority,
external preregistration or independent review.

```text
python -m pytest -q
python -m market_making.research_protocol verify
```

In a clean reproduction copy, preparation and limited diagnostics are:

```text
python -m market_making.research_protocol prepare
python -m market_making.phase6_pilot pilot
python -m market_making.phase6_pilot integration
python -m market_making.precision_plan
```

Diagnostic commands refuse to overwrite existing evidence; use a clean
output copy to reproduce. `research_protocol freeze` creates the initial
review snapshot and refuses to replace it. User review changes require a
dated protocol-v2 amendment describing rationale and whether evaluation
outputs were already viewed, with new configs/checksums. Once approved,
verify the snapshot before Phase 7. Never silently rewrite hypotheses,
budgets, exclusions or tie rules after seeing final results.

## Final audit and remaining limitations

Complete suite: **173 passed in 5.23 seconds**, including all 156 existing
tests. The final test transcript is retained in
`results/metadata/phase6-tests.txt`.

- Hypotheses distinguish identities from numerical/selection questions.
- Attribution is tied to a specified counterfactual, not unique causal
  identification; matching expected volume does not equalize portfolio risk.
- Precision targets use absolute error near zero; sparse policy is
  interval-driven, and R9000 risk precision remains a target.
- Pilot means/variances are not treated as final evidence.
- Development and evaluation have separate seeds; selected spread must be
  saved before reading evaluation outputs.
- Full matrix avoids a broad Cartesian simulation sweep; byte/runtime
  estimates retain conservative allowances and measurement scope.
- Reproducibility uses source hashes because Git is unavailable.
- Smooth willingness remains reduced-form; perfect foresight, IID flow,
  fixed spreads, unlimited inventory and exogenous additive prices limit
  external validity. No independence or Gaussian assumption is made for
  within-path wealth.
- Bootstrap root topology, final orchestration and figures are specified
  here for Phase 7, not claimed executed in Phase 6.

No unresolved critical or major scientific-design issue was identified in
this AI-assisted self-review. External review/replication and user approval
remain separate milestones.
