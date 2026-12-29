# Prospective hypothesis register

> **Reading edition** · [Documentation index](../README.md) · [Frozen source](../../research/docs/hypotheses.md)
>
> GitHub-compatible notation and links; the scientific text and numerical values are unchanged.

All entries belong to protocol v1. The identities and many qualitative
directions were known before Phase 6. Simulation agreement tests implementation
under assumptions; it is not an independent discovery or proof of realism.
The primary estimand is net markout per potential arrival, in currency.

## H1 — information asymmetry

- Question/prediction: does mandatory markout follow $`s-c-\alpha\Delta`$?
- IV: alpha; DV/primary metric: replication mean markout per arrival.
- Controls: fixed spread, movement, cost, horizon, mandatory fills.
- Method/evidence: analytical curve plus independent-replication means/CIs,
  CRN across alpha; inspect errors versus Monte Carlo SE.
- Contradiction: persistent deviations inconsistent with accounted numerical
  and sampling uncertainty. Negative slope is mechanically -Delta.
- Experiment: E1; exact identity, not a significance-based discovery.

## H2 — break-even prediction

- Question: does empirical break-even behavior agree with analytic roots?
- IV: alpha and executable spread; DV/primary: root/bracket classification.
- Controls: model, cost, movement; no interpolation across jumps.
- Method/evidence: analytical roots/limits, tick sign brackets, paired
  replication bootstrap; affine-alpha interpolation for the specified models
  whose type-conditional probabilities are independent of alpha.
- Contradiction: systematic bracket disagreement after sampling/grid
  uncertainty; no-root, multiple-root and zero-volume outcomes are allowed.
- Experiments: E1/E4-development/E5. Formula is mechanical; finite-grid and
  empirical uncertainty behavior require numerical investigation.

## H3 — execution selection

- Prediction: beta>alpha iff pI>pU for interior alpha and positive f.
- IV: model, alpha, spread; DV/primary: pooled informed share minus alpha.
- Controls: symmetric IID directions, perfect information, fixed rates.
- Method/evidence: pooled counts and Wilson intervals; keep no-fill
  replications for unconditional outcomes.
- Contradiction: materially wrong conditioning/frequencies beyond precision.
- Experiment: E2. Direction follows mechanically from Bayes' theorem.

## H4 — spread-dependent selection

- Prediction: beta increases where etaU>etaI; equality and reversal allowed.
- IV: spread and relative sensitivities; DV/primary: beta(s), paired
  neighboring-spread changes.
- Controls: alpha, Delta, cost, model within each curve.
- Method/evidence: analytic derivatives, pooled ratios and paired
  replication uncertainty; display threshold left/right limits separately.
- Contradiction: local behavior inconsistent with derivative/threshold
  prediction after uncertainty; global monotonicity is not hypothesized.
- Experiments: E2/E7. Mechanically specified direction; magnitude is examined.

## H5 — controlled profitability decomposition

- Prediction: C-B=-alpha(1-alpha)Delta(pI-pU), after matching expected volume.
- IV: mandatory/control/selective arm and selected spread/model cases.
- DV/primary: paired per-arrival volume, selection and total effects.
- Controls: same market parameters and primitive tape within each triplet.
- Method/evidence: direct replication differences, Bonferroni family of
  18 effect intervals, theoretical effects and empirical CRN efficiency.
- Contradiction: decomposition/matching failures or persistent mean errors;
  neither effect is required always to be negative.
- Experiment: E3. Attribution is an exact counterfactual identity; its
  numerical importance is model-specific, not real-world causal evidence.

## H6 — spread optimization

- Question: can g-optimal and h-optimal executable spreads differ?
- IV: spread, model; DV/primary: full-grid analytic optimum and held-out g
  of a development-selected tick; secondary regret and neighboring ticks.
- Controls: fixed alpha/Delta/cost; predeclared grid and tie handling.
- Method/evidence: exhaustive analytic grid, separate development/evaluation,
  paired held-out contrasts; no evaluation retuning.
- Contradiction: equality of optima in a case is a legitimate negative
  result, not a failure. Only the claim “may differ” is made.
- Experiment: E4. Numerical optimizer/selection behavior is investigated;
  analytical optima in some baseline cases were already observed in Phase 5.

## H7 — inventory risk

- Prediction: for fixed positive Delta and f, wealth variance has leading
  term Delta² f T²/2; inventory RMS grows as sqrt(T f).
- IV: horizon and A/B/C arm; DV/primary: terminal wealth variance;
  secondary inventory RMS, markout variance, loss probability, drawdown.
- Controls: alpha=.3, s=.05, cost=.005, ku=20, zero initial position.
- Method/evidence: independent replication moments and variance influence
  SEs; theoretical scaling, no annualized Sharpe ratio.
- Contradiction: systematic scaling/moment error under the stated assumptions.
- Experiment: E6. Leading order is derived, not discovered by a fitted slope.

## H8 — model sensitivity

- Question: how stable are surfaces/optima to execution specification?
- IV: one-at-a-time ku, Delta, cost, and three smooth sensitivity regimes.
- DV/primary: analytic g-optimal tick and regret; secondary simulated g/f/beta.
- Controls: all non-varied baseline parameters; no broad Cartesian product.
- Method/evidence: full tick enumeration per scenario and selected MC cells.
- Contradiction: stability/no material change is allowed and preserved.
- Experiments: E5/E7. Directions depend on assumptions; sensitivity is not
  model selection based on attractive outcomes.

## H9 — matched-volume inventory risk

- Prediction: B and C share the complete marginal inventory law, not their
  realized paths; wealth-variance difference is T(vC-vB).
- IV: B/C arm and horizon; DV/primary: inventory moment/distribution
  comparison and paired estimate of marginal wealth-variance difference.
- Controls: identical alpha/Delta, fixed spread, IID symmetric willingness.
- Method/evidence: exact short-path enumeration, empirical inventory
  frequencies, replication influence SE for difference of variances.
- Contradiction: distribution/moment discrepancies exceeding precision;
  unequal realized volume is not a contradiction.
- Experiments: E3/E6. Equality is a mathematical consequence of the model.

## Optional, excluded from this protocol

Adaptive quoting and inventory-constrained strategies are not implemented
or evaluated here. Any future adaptive hypothesis needs its own information
set, development/evaluation split, theory changes and protocol amendment.
