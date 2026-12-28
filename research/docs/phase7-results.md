# Market Making Under Adverse Selection: Disentangling Execution Volume, Information Asymmetry and Inventory Risk

## Phase 7 — completed experiments and scientific evidence

This is the Phase 7 findings/review document, not the final Phase 9 technical report. All quantities below come from executed simulations or explicitly labelled analytical calculations. The study is synthetic and AI-assisted; it is not independent replication or evidence of real-market profitability.

## Completion and provenance

- **7 experiments; 233 partitioned arm/cells** (173 economic arm/cells, with E4's 60 repeated in independent evaluation).
- **748,000 arm replications; 93,000 independent seed/address pairs; 34 paired groups.**
- **178,480,000 retained final arm-arrivals**; the separate integration check adds 2,160.
- Accumulated elapsed time inside retained simulation sections: **5140.19s** (monotonic wall timer, not CPU time). Successful-run wall time including checkpoints: **5197.90s**.
- Simulation process peak working set: **44.66 MiB**; analysis peak working set: **121.32 MiB**.
- Analysis retained input arrays: 65,824,000 bytes. No event-level inputs persist.
- Complete regression suite: **183 passed in 8.83s**; all 173 parent tests preserved.
- Parent snapshot: `30de0240832daf35f30f37c74912c3fa3520dbac1197b1301894bc3374a5d690`.
- Separate execution and complete-reporting snapshots, software versions, seed partitions, cell/chunk checksums, timestamps and output hashes are recorded under `results/phase7/metadata/`.
- Windows atomic-replacement failures caused two superseded attempts. Original evidence and runner v1 remain archived; v2 adds bounded retries. All affected cells were rerun. **No scientific methodology amendment** was made; see `phase7-amendments.md`.
- Timings above exclude superseded/uncommitted work. Exact replay overhead from failed attempts was not fully measured.

The **12-minute estimate and 36-minute elapsed allowance were exceeded**. One T3000 cell recorded approximately 4,428 elapsed seconds. An in-run worker observation recorded about 726 CPU seconds across the process at that point, consistent with substantial non-CPU pauses/scheduling; the exact cause and final worker CPU total were not captured. The recorded elapsed time is not replaced with the estimate. See `validation/runtime-investigation.json`.
Resident-memory measurements stayed below the 512 MB planning budget. The in-run diagnostic also records Windows private committed/virtual bytes, which differ from resident RAM. New Phase 7 Python-traced allocation peaks were not measured; no Phase 6 probe is substituted.

## E1 — mandatory baseline and break-even

**Question/prediction:** does expected net markout follow g=s−c−alpha·Delta? At the frozen baseline the exact analytical break-even informed fraction is 0.45.
**Executed:** 21 cells, R=2,000, T=100. Maximum absolute mean error: 0.00020100 currency/arrival. 1/21 analytical means lie outside pointwise 95% intervals.
Observed empirical root/bracket record: `[{'kind': 'continuous_bracket', 'bracket': [0.45, 0.5], 'root': 0.4502429149797571}]`. Paired 2,000-draw bootstrap alpha-root interval: `[0.44643317715773434, 0.45396412723496393]`. Unique-branch fraction: 1.000.
**Interpretation:** the negative analytical slope is imposed by the information model; Monte Carlo estimates quantify implementation accuracy, not a discovery about financial markets. An affine-alpha interpolated empirical root is an estimator, not an observed extra grid cell. Variance estimates and theoretical moments are retained in the table.
**Evidence:** `tables/baseline-profitability.{json,csv}`, `break-even-bootstrap`; Figure 1. All intervals here are pointwise, and CRN makes errors across alpha correlated.

## E2 — endogenous execution selection

**Question/prediction:** beta=alpha·pI/f and beta'=beta(1−beta)(etaU−etaI) in smooth regions. The direction follows mechanically from relative withdrawal rates. Reservation informed execution ceases at s=Delta, including equality.
**Executed:** 24 cells, R=2,000, T=100. Representative s=.05 results:

| Model / sensitivities | Theoretical beta | Empirical beta | Wilson 95% interval | Conditional precision |
|---|---:|---:|---|---|
| reservation {'k_u': 20, 'k_i': 20} | 0.538102 | 0.539689 | [0.5367652591932002, 0.5426098757911173] | adequate |
| smooth {'k_u': 80, 'k_i': 20} | 0.895921 | 0.891415 | [0.8874863492604532, 0.8952235655016465] | adequate |
| smooth {'k_u': 20, 'k_i': 20} | 0.300000 | 0.300634 | [0.2973289824908971, 0.3039606201333631] | adequate |
| smooth {'k_u': 20, 'k_i': 60} | 0.054821 | 0.054457 | [0.05258864369068115, 0.056386996377629596] | adequate |

**Interpretation:** adverse, equal and favorable sensitivity specifications reverse or remove composition effects. Reservation's below-threshold behavior cannot be extrapolated through its jump. Maker costs do not enter the customer's reservation condition. Neighboring-spread estimates use paired ratio influence uncertainty, with individual sparse classifications retained.
**Evidence:** `execution-selection`, `selection-changes`; Figures 2,4,6. Counts, expected fills, zero-fill replications, pU/pI, uplift and intervals are saved for every cell.

## E3 — volume versus selection attribution

**Question/prediction:** relative to type-independent random thinning, V=(f−1)gA and S=−alpha(1−alpha)Delta(pI−pU), with V+S=gC−gA. Expected volume is matched; realized counts are not forced to agree.
**Executed:** six A/B/C triplets, R=4,000, T=100. All per-replication decompositions reconcile exactly in integer monetary units.

| Central baseline arm | Analytical g | Empirical g | Pointwise 95% CI |
|---|---:|---:|---|
| A | 0.015000 | 0.014958 | [0.014664, 0.015252] |
| B | 0.008363 | 0.008350 | [0.008128, 0.008572] |
| C | -0.004912 | -0.004840 | [-0.005038, -0.004643] |

| Scenario | Effect | Analytical | Empirical | Simultaneous 95% CI |
|---|---|---:|---:|---|
| reservation_below | volume | -0.006637 | -0.006608 | [-0.006916, -0.006300] |
| reservation_below | selection | -0.013275 | -0.013190 | [-0.013393, -0.012988] |
| reservation_below | total | -0.019912 | -0.019798 | [-0.020129, -0.019468] |
| reservation_threshold | volume | -0.058842 | -0.058583 | [-0.059028, -0.058139] |
| reservation_threshold | selection | 0.002842 | 0.002844 | [0.002736, 0.002953] |
| reservation_threshold | total | -0.056000 | -0.055739 | [-0.056179, -0.055300] |
| negative_baseline | volume | 0.004741 | 0.004739 | [0.004584, 0.004895] |
| negative_baseline | selection | -0.013275 | -0.013422 | [-0.013628, -0.013217] |
| negative_baseline | total | -0.008534 | -0.008683 | [-0.008906, -0.008460] |
| smooth_adverse | volume | 0.009864 | 0.009890 | [0.009523, 0.010257] |
| smooth_adverse | selection | -0.009837 | -0.009886 | [-0.010073, -0.009699] |
| smooth_adverse | total | 0.000027 | 0.000004 | [-0.000376, 0.000383] |
| smooth_favorable | volume | -0.010913 | -0.011081 | [-0.011463, -0.010698] |
| smooth_favorable | selection | 0.006680 | 0.006715 | [0.006568, 0.006863] |
| smooth_favorable | total | -0.004233 | -0.004365 | [-0.004730, -0.004000] |
| smooth_equal | volume | -0.009482 | -0.009455 | [-0.009824, -0.009087] |
| smooth_equal | selection | 0.000000 | 0.000000 | [0.000000, 0.000000] |
| smooth_equal | total | -0.009482 | -0.009455 | [-0.009824, -0.009087] |

Simultaneous-family exclusions: **0/18**. Maximum half-width: 0.00044479 currency/arrival.
**Interpretation:** the negative mandatory-profit case allows volume reduction to improve g. Favorable smooth selection makes the selection contribution positive; components may oppose one another. The equal-sensitivity selection contrast is identically zero under shared uniforms. The baseline's one-third/two-thirds split is a parameter-specific analytical identity, not a general percentage attribution. No unstable empirical percentage shares are used.
**Evidence:** `controlled-attribution`, `all-cells`; Figure 3. This attribution depends on the chosen random-thinning counterfactual, not unique real-world causal identification.

## E4 — development-selected spreads and held-out evaluation

**Question/prediction:** maximizing g and conditional h can select different executable ticks. Every one of 20 ticks was enumerated analytically. Development used R=2,000; independent held-out evaluation used R=4,000, each at T=100.
**Isolation:** the development selection and all its output checksums were frozen before any evaluation checkpoint began. Exact sample ties use the smallest spread. Evaluation rankings remain descriptive.

| Model | Analytical g ticks | Analytical h ticks | Frozen choice | Analytical regret | Held-out g [95% CI] |
|---|---|---|---:|---:|---|
| mandatory | ['0.20'] | ['0.20'] | 0.20 | 0.000000000 | 0.165088 [0.164795, 0.165382] |
| reservation | ['0.10'] | ['0.20'] | 0.10 | 0.000000000 | 0.008966 [0.008838, 0.009094] |
| smooth | ['0.16'] | ['0.20'] | 0.15 | 0.000000127 | 0.000661 [0.000644, 0.000678] |

**Interpretation:** conditional margins ignore the opportunities lost through nonexecution. The mandatory optimum at the upper grid boundary is not an unrestricted optimum. Regret is relative to the complete declared tick grid; near-optimality means <=.001 currency/arrival. Continuous reservation candidates are labelled separately from executable optima.
**Evidence:** `spread-optimization`, `analytical-grids`, `metadata/frozen-selection.json`; Figures 4–6,10. The optimization table retains paired held-out contrasts with baseline, analytical optimum and neighboring ticks, along with execution composition and risk metrics.

## E5 — profitability surfaces and break-even topology

**Question/prediction:** how do spread and informed participation jointly determine the sign of g? Analytical surfaces cover 21 alpha values x 20 ticks x three models; 18 prescribed cells were independently simulated.
Analytical grid cells: **1260**. Profit-sign counts: `{1: 800, 0: 21, -1: 439}`. Zero-volume cells: **11**.
Simulation validation: 0/18 pointwise mean intervals exclude their analytical values.
**Interpretation:** heatmap colors are analytical predictions, not 1,260 simulations. Diamonds identify actual validation locations. Exact positive-volume grid zeros, continuous brackets, discontinuity brackets, infeasible alpha roots and zero-volume boundaries are separately recorded. No interpolation crosses a reservation threshold; multiple/no-root bootstrap draws remain in the denominator.
**Evidence:** `analytical-surfaces`, `surface-validation`, `break-even-behavior`, `break-even-bootstrap`; Figure 7. Sparse alpha validation cannot establish every off-grid root empirically.

## E6 — inventory accumulation and marked wealth risk

**Question/predictions:** Var(QT)=Tf, terminal RMS=sqrt(Tf), Var(sum Y)=Tv, Var(WT−W0)=Tv+Delta²fT(T−1)/2. The quadratic leading term is asymptotic; exact finite-T formulas are plotted.
**Executed:** 18 cells, 9,000 independent replications each; horizons 10,30,100,300,1000,3000.

| Horizon | Arm | Inventory RMS | Wealth variance: theory | Wealth variance: empirical | Relative SE | Mean/SD |
|---:|---|---:|---:|---:|---:|---:|
| 10 | A | 3.148 | 0.5410 | 0.5226 | 2.29% | 0.2012 |
| 10 | B | 2.378 | 0.3022 | 0.2965 | 2.32% | 0.1456 |
| 10 | C | 2.376 | 0.2907 | 0.2906 | 2.46% | -0.1071 |
| 30 | A | 5.507 | 4.6230 | 4.5385 | 2.41% | 0.1984 |
| 30 | B | 4.157 | 2.5791 | 2.6231 | 2.41% | 0.1371 |
| 30 | C | 4.104 | 2.5446 | 2.4947 | 2.46% | -0.1009 |
| 100 | A | 9.886 | 50.4100 | 52.0110 | 2.73% | 0.1889 |
| 100 | B | 7.460 | 28.1099 | 30.2106 | 2.63% | 0.1364 |
| 100 | C | 7.468 | 27.9950 | 29.0299 | 2.68% | -0.1100 |
| 300 | A | 17.112 | 451.2300 | 458.7674 | 2.95% | 0.2049 |
| 300 | B | 12.849 | 251.5844 | 258.7119 | 2.78% | 0.1469 |
| 300 | C | 12.832 | 251.2398 | 251.5813 | 3.13% | -0.0952 |
| 1000 | A | 31.616 | 5004.1000 | 4792.7231 | 2.68% | 0.2111 |
| 1000 | B | 23.541 | 2789.9194 | 2700.0980 | 2.50% | 0.1560 |
| 1000 | C | 23.509 | 2788.7705 | 2638.1495 | 2.64% | -0.1001 |
| 3000 | A | 54.737 | 45012.3000 | 44176.5608 | 2.51% | 0.2187 |
| 3000 | B | 40.594 | 25095.2264 | 23934.0081 | 2.41% | 0.1710 |
| 3000 | C | 40.825 | 25091.7797 | 23740.3284 | 2.66% | -0.0838 |

Original variance-precision target: **18/18 met; 0/18 missed**. No sample budgets were changed.
**Interpretation:** terminal inventory RMS grows on a sqrt(T) scale, markout variance on a T scale and marked wealth variance has a T² leading term. No fitted slopes were forced to those values. The descriptive mean/SD limit is g*sqrt(2)/(Delta*sqrt(f)); it is not an annualized Sharpe ratio.
**Matched volume:** B/C share the theoretical marginal inventory distribution. Paired empirical CDF differences at pre-theory-scaled thresholds and their pointwise intervals are saved. Their wealth-variance difference is T(vC−vB); noisy estimates of a small difference between large variances do not prove exact equivalence or inequality.
**Pointwise variance exclusions:** 9/54 across inventory, markout and wealth variance intervals, including 4/18 wealth-variance intervals. These are retained despite all variance-SE targets being met. Precision and interval coverage are distinct. Arms and horizons share random inputs, so these exclusions are correlated. Exact enumeration and engine agreement provide implementation checks; no additional correctness defect was identified, and intervals or budgets were not changed.
**Evidence:** `inventory-risk`, `inventory-distributions`, `matched-inventory-risk`, `wealth-cdf`; Figures 8–9. Tables retain mean inventory, marked P&L, all variances/SDs, loss, drawdown, time/terminal RMS and intervals. CDF bands are pointwise; extreme tails remain limited by 9,000 paths.

| Horizon | Arm | Variance quantity | Analytical | Empirical | Signed error / SE |
|---:|---|---|---:|---:|---:|
| 30 | B | inventory_variance | 16.725468 | 17.282968 | 2.185 |
| 100 | A | markout_variance | 0.910000 | 0.883884 | -2.003 |
| 100 | B | wealth_variance | 28.109912 | 30.210634 | 2.642 |
| 100 | B | markout_variance | 0.512890 | 0.494404 | -2.495 |
| 100 | C | markout_variance | 0.398000 | 0.383087 | -2.590 |
| 300 | C | markout_variance | 1.194000 | 1.157292 | -2.124 |
| 1000 | C | wealth_variance | 2788.770465 | 2638.149505 | -2.161 |
| 3000 | B | wealth_variance | 25095.226356 | 23934.008105 | -2.016 |
| 3000 | C | wealth_variance | 25091.779661 | 23740.328392 | -2.143 |

## E7 — sensitivity and robustness

**Question/prediction:** surfaces and optimal ticks may depend on costs, movement, sensitivity and model. Fourteen one-at-a-time scenarios were simulated at s=.05, R=2,000, T=100; their full tick grids were evaluated analytically. Alpha sensitivity is separately covered by E1/E5.

| Scenario | Analytical optimal g ticks | Simulated g at .05 | 95% CI |
|---|---|---:|---|
| movement_.05 | ['0.06'] | 0.011602 | [0.011460, 0.011743] |
| movement_.10 | ['0.10'] | -0.004836 | [-0.005116, -0.004556] |
| movement_.20 | ['0.20'] | -0.035287 | [-0.035850, -0.034724] |
| cost_0 | ['0.10'] | -0.002203 | [-0.002483, -0.001923] |
| cost_.005 | ['0.10'] | -0.004996 | [-0.005273, -0.004720] |
| cost_.01 | ['0.10'] | -0.007794 | [-0.008071, -0.007517] |
| ku_5 | ['0.20'] | 0.007715 | [0.007335, 0.008095] |
| ku_10 | ['0.11'] | 0.002311 | [0.001971, 0.002651] |
| ku_20 | ['0.10'] | -0.005205 | [-0.005473, -0.004936] |
| ku_40 | ['0.10'] | -0.012256 | [-0.012446, -0.012066] |
| ku_80 | ['0.10'] | -0.015957 | [-0.016081, -0.015834] |
| smooth_80_20 | ['0.16'] | -0.005546 | [-0.005638, -0.005454] |
| smooth_20_20 | ['0.09'] | 0.005473 | [0.005219, 0.005728] |
| smooth_20_60 | ['0.06'] | 0.010680 | [0.010442, 0.010919] |

**Interpretation:** relative execution sensitivities can reverse the selection effect, while cost/movement changes alter profitability and executable optimal ticks. Matched-inventory equality depends on IID sign symmetry; it is not a robust claim for adaptive or inventory-limited markets. Repeated baseline scenarios are independently seeded checks, not independent economic discoveries.
Within the tested reservation cost range 0–.01, the g-optimal tick remains .10: profitability sensitivity does not necessarily imply optimizer movement. The smooth-adverse E3 scenario also has opposing volume/selection effects with a near-zero total; its simultaneous total-effect interval includes zero, so a net benefit or loss is unresolved.
**Evidence:** `sensitivity-analysis`, `sensitivity-simulations`; Figure 10. No conclusions extend beyond the tested execution families.

## Precision, sparse outcomes and unexpected findings

- Primary mean half-width target: **233/233 achieved** (development and evaluation counted separately).
- Pointwise primary mean CI exclusions: **8/233**; identifiers: `['quick/E4-0044', 'quick/E4-0045', 'full/E1-0018', 'full/E2-0026', 'full/E2-0039', 'full/E3-0048', 'full/E3-0052', 'full/E7-0107']`.
- Conditional beta precision statuses: `{'adequate': 233}`.
- Conditional h precision statuses: `{'adequate': 171, 'low_precision': 60, 'inconclusive': 2}`.
- Fill-rate half-width target: **231/233 achieved**. The B/C T=10 inventory cells miss the secondary .0025 probability target; their 90,000 arrivals are fewer than the ordinary mean-experiment cells' 200,000. Those cells still meet their primary wealth-variance precision target.
- Conditional-beta Wilson intervals exclude theory in **9/233** cells, retained independently of the adequate-width classification.
- Pointwise exclusions are retained and are not automatically software defects. CRN dependence precludes treating their count as 233 independent Bernoulli coverage trials.
- Undefined theoretical conditional regions remain visible on analytical surfaces; no executed conditional estimate is replaced with zero. Zero-fill replications remain in all unconditional means.
- Sparse conditional intervals are intentionally conservative. Precision of g does not imply precision of h or beta.
- The central matched-wealth variance contrast can be much less precise than marginal wealth variance; all such contrasts and intervals remain in `matched-inventory-risk`.

## Hypothesis evidence table

| Hypothesis | Evidence classification | Scope |
|---|---|---|
| H1 | Analytical identity verified; simulation errors quantified | Mandatory IID model; E1 |
| H2 | Analytical roots verified; empirical brackets/bootstrap uncertainty reported | Includes discontinuities, infeasible/no-volume roots; E1/E4/E5 |
| H3 | Mechanical Bayes prediction; supported within tested configurations subject to conditional precision | E2 |
| H4 | Model-sensitive direction, including reversal/equality and threshold discontinuity | E2/E7; not global monotonicity |
| H5 | Exact additive identity verified; paired effect estimates and simultaneous uncertainty reported | Six specified counterfactual triplets; E3 |
| H6 | Objective-dependent optima and held-out selected performance evaluated | Finite grid only; E4 |
| H7 | Analytical scaling verified; achieved variance precision reported without changing budgets | Fixed positive movement and nonzero execution; E6 |
| H8 | Sensitive to execution-model specification and parameters | OAT tested scenarios; E5/E7 |
| H9 | Marginal-law identity verified; empirical distribution/risk comparisons retain uncertainty | Equality of inventory laws does not imply wealth equality; E3/E6 |

These classifications do not elevate mathematical identities into discoveries about real financial markets. Any cell-level insufficient precision remains visible even when the analytical identity is known.

## Scientific figures and reproduction

- [01-profitability-informed-participation](../results/phase7/figures/01-profitability-informed-participation.png) — also PDF and SVG.
- [02-arrival-execution-composition](../results/phase7/figures/02-arrival-execution-composition.png) — also PDF and SVG.
- [03-controlled-profitability-attribution](../results/phase7/figures/03-controlled-profitability-attribution.png) — also PDF and SVG.
- [04-execution-probability-spread](../results/phase7/figures/04-execution-probability-spread.png) — also PDF and SVG.
- [05-profit-per-arrival-spread](../results/phase7/figures/05-profit-per-arrival-spread.png) — also PDF and SVG.
- [06-profit-per-execution-spread](../results/phase7/figures/06-profit-per-execution-spread.png) — also PDF and SVG.
- [07-profitability-heatmap](../results/phase7/figures/07-profitability-heatmap.png) — also PDF and SVG.
- [08-inventory-risk-scaling](../results/phase7/figures/08-inventory-risk-scaling.png) — also PDF and SVG.
- [09-terminal-wealth-distributions](../results/phase7/figures/09-terminal-wealth-distributions.png) — also PDF and SVG.
- [10-optimal-spread-sensitivity](../results/phase7/figures/10-optimal-spread-sensitivity.png) — also PDF and SVG.

All figures are generated from saved research tables. Run `python -m market_making.phase7_figures` for figure-only regeneration. Execution, resumption and clean-environment instructions are in `phase7-execution.md`. The compact external-review ZIP is `results/phase7/phase7-review-package.zip`; it contains figures, CSV/JSON tables, summaries, source archives and checksum provenance, without virtual environments, caches or event traces.

## Audit, limitations and next-stage recommendation

Mechanical completeness, exact paired conservation, seed/selection isolation, raw output integrity, integration equivalence and image resolution passed the recorded audit. The original source/evidence remains unchanged. The bounded file-write retry is the sole operational correction. Visual inspection and final test transcripts are retained in `results/phase7/validation/`.
Remaining limitations: perfect informed foresight, exogenous additive prices, fixed IID symmetry, unlimited inventory, reduced-form smooth willingness, finite quote grid, pointwise/asymptotic uncertainty and limited tail precision. Price translation protects finite-horizon validity but does not create an infinite-horizon positive-price model. External replication remains outstanding.
**Optional adaptive strategy:** defer it. The fixed-spread attribution and inventory-risk results already answer the central questions; adaptation would change the information set and invalidate several IID formulas. It warrants a separately authorized protocol only if inventory control becomes the main question.
No Phase 8 adaptive strategy, final Phase 9 technical report or external publication was undertaken.

## Five knowledge-check questions

1. Why can a lower execution rate improve profitability when the mandatory baseline loses money?
2. Why do common random numbers require paired, rather than independent-arm, standard errors?
3. Why can matched inventory laws coexist with different expected profits and wealth distributions?
4. Why is the development-selected spread's held-out estimate preferable to the evaluation-grid maximum?
5. Why does accurate mean markout estimation not establish precise conditional profits or tail risk?
