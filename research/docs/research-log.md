# Research log

## 2026-12-20 — Phase 1 specification

- Inspected the existing workspace; created a new project directory.
  Existing projects were not used as sources of research results.
- Scope: mathematical foundation and analytical tests only.
- Fixed sign convention: customer buy +1, maker inventory change −1.
- Fixed baseline: IID primitive draws, one mandatory unit per arrival,
  additive symmetric fixed-size moves, constant spread and maker cost.
- Derived expected markout, thresholds, variance and cumulative IID
  markout moments before implementing calculations.
- Documented that prior inventory revaluation belongs in wealth P&L,
  separately from newly executed trade markouts.
- Chose to return an unclipped fraction threshold; zero movement raises
  an explicit exception because there is no unique threshold.
- Exact enumeration uses six primitive branches and cash/inventory value,
  separately from closed-form moments. Rational arithmetic tests provide
  an additional calculation route.
- No experiment, adaptive strategy, order book, external validation or
  real-market finding is claimed. Numerical examples are analytical.
- Architecture is proposed incrementally; future files are not placeholders.

### Remaining work

User review of Phase 1; then Phases 2–7 as described in `architecture.md`.
Research hypotheses and execution-selection assumptions must be recorded
before main experiments. Report conclusions must await actual results.

### Ownership

These artifacts are AI-assisted. The user subsequently approved Phase 1
for continuation. Knowledge-check answers are not yet recorded; approval
does not establish independent mastery or replication.

### Executed verification

- Created a new project-local virtual environment using Python 3.12.10 on
  Windows; installed the editable package with `.[dev]` successfully.
- Environment: pytest 9.2.0, pluggy 1.7.0, iniconfig 2.3.1,
  packaging 26.4, pygments 2.21.0, colorama 0.4.6.
- First complete run: 90 tests passed, with one pytest deprecation warning
  about an iterator used in test parametrization. Converted it to a list;
  this changed test collection syntax, not the mathematics or test cases.
- Final complete run: `python -m pytest -q`, **90 passed in 0.26 seconds**,
  no warnings reported.
- Tests cover the five documented numerical examples, 36 parameter-grid
  comparisons, an exact rational outcome tree, conditional means,
  break-even boundaries, zero movement, cumulative and two-step joint
  moments, 12 direct wealth-identity cases, and invalid input cases.
- This is deterministic analytical verification, not Monte Carlo evidence,
  a completed accounting-engine test suite, or independent replication.
- Linux commands are documented but were not executed on a Linux host.
- No remote repository, experiment seed, simulation horizon selection or
  empirical result exists at this milestone.

## 2026-12-20 — Phase 2 market inputs

### Review and decisions before validation

- User approved continuation through Phase 2 only.
- Reviewed Phase 1 signs, primitive probabilities, mean/variance,
  thresholds, zero movement and wealth identity: no mathematical
  inconsistency found. Kept its implementation and 90 tests unchanged.
- Added NumPy as a declared runtime dependency.
- Fixed stream order price/selection/uninformed/execution; use PCG64 and
  SeedSequence child streams, addressed by seed and replication ID.
- Generate all primitive draws even when a branch does not use them.
  This supports identical prefixes, chunking and common random numbers.
- Separate immutable public observations/orders/revealed records from
  researcher-owned hidden events. Staged replay rejects invalid ordering.
- Keep price displacement as an integer, reconstructing float reference
  prices from the origin. Do not silently clamp negative future prices.
- Document dummy movement directions at zero magnitude, floating precision,
  Python information-boundary limitations and future quote-commit obligations.
- Prespecified diagnostic seeds, sizes and Hoeffding tolerances in
  `stochastic-process.md` before executing diagnostics. No seed selection
  or tolerance adjustment after observing outcomes.

### Executed verification and observations

- Editable install succeeded on Windows, Python 3.12.10, NumPy 2.5.5,
  pytest 9.2.0.
- Complete suite: `python -m pytest -q` — **122 passed in 2.90 seconds**.
  Includes all 90 Phase 1 tests. No failures or warnings reported.
- Executed `python -m market_making.validate_primitives --output
  results/metadata/phase2-validation.json`.
- Seed 20261220, replications 0 and 1, each 100,000 arrivals,
  initial price 100, movement 0.1, informed probability 0.3.
- Both diagnostic runs passed all prespecified checks.
- Replication 0: informed frequency 0.30081; uninformed buy fraction
  0.49992134; match probability 0.65317; mean direction product 0.30634;
  mean increment −0.000368; increment variance 0.009999864576.
- Replication 1: informed frequency 0.29894; uninformed buy fraction
  0.49925827; match probability 0.64860; mean direction product 0.29720;
  mean increment −0.000064; increment variance 0.009999995904.
- Expected quantities are respectively 0.3, 0.5, 0.65, 0.3, 0 and 0.01.
  Each informed order matched its permitted direction in both runs.
- Diagnostic runtime was approximately 1.56 seconds per replication;
  this is not a matching-engine or large-sweep benchmark.
- Full-precision observations, tolerances, timestamps and environment
  versions are in the generated JSON. These are primitive validation
  observations, not findings about maker profitability.

### Scope and remaining work

No order book, market maker, adaptive strategy or full Monte Carlo
profitability experiments were implemented. No real-world validation,
Linux-host run, independent replication or competency score is claimed.
Information isolation is a tested API contract, not a Python sandbox;
future strategy integration must preserve it and enforce quote commitment.
Phase 2 now awaits user review before matching-engine work.

## 2026-12-20 — Phase 3 limit order book

### Approval and consistency review

- User approved Phase 2 and requested Phase 3 only.
- Reviewed the established mathematical model and staged public/private
  market interfaces. No mathematical inconsistency found.
- Preserved all Phase 1/2 implementation files, their assumptions, random
  streams, saved diagnostic outputs and 122 existing tests.

### Decisions before implementation

- Exchange-only module dependencies: no future directions, trader labels,
  participation parameter or analytical functions enter the matching engine.
- Chose sorted price arrays, ordered-dictionary FIFO levels and an ID index.
  Declared O(L) new-level insertion/removal rather than claiming universal
  constant-time cancellation. No lazy deletion.
- Strict positive integer tick quotes and exact decimal divisibility;
  off-tick inputs rejected. Reference mids and fees remain separate currency
  quantities. Half-tick mids and odd-tick spreads documented explicitly.
- Resting-price executions, market remainder expiry, lifetime ID uniqueness,
  immutable executions and order snapshots.
- Cancel-and-new replacement always loses priority, requires same owner/side
  and validates fully before cancellation. New quantity means outstanding
  replacement size. Self-trades explicitly allowed and recorded.
- Rejections raise exceptions without state change; they are not accepted
  lifecycle records. Historical accepted-order storage retained intentionally.

### Correctness validation

- Added independent list/dictionary reference matcher without shared
  production matching, fill or cancellation logic.
- Differential seeds: 20261220, 20261221, 20261222; 1,000 operations each.
  Compared all executions, full lifecycle snapshots, cancellation/expiry
  quantities, best prices and depth after every operation. No discrepancies.
- Added deterministic replay of each generated sequence. Failing prefixes
  are automatically saved to a reported pytest temporary path if a future
  discrepancy occurs.
- A–F examples and sell-side mirrors passed. Actual example executions and
  final order records are saved in the benchmark JSON.
- Scenario B actual buy VWAP: 100.0075; sell mirror: 99.9925.
- Initial full suite: 132 passed in 9.95 seconds.
- Final full suite after benchmark/documentation work:
  `python -m pytest -q` — **132 passed in 8.13 seconds**, no warnings.
- All 122 earlier tests passed unchanged. No seed or tolerance adjustments.

### Executed performance measurement

- Command: `python -m market_making.benchmark_order_book --output
  results/metadata/phase3-benchmark.json --hardware "Intel Core Ultra 5 125H;
  14 cores, 18 logical processors (Win32_Processor)"`.
- Hardware name/core counts confirmed using Windows `Win32_Processor`.
- Python 3.12.10 / Windows 11; three repetitions of each size/range.
  Workload generation excluded from engine timing; invariant scans outside
  timed regions; memory sampled in separate tracemalloc runs.
- At 1,000 / 10,000 / 100,000 operations, narrow-range median times were
  0.0157 / 0.1746 / 1.7713 seconds.
- Wide-range median times were 0.0170 / 0.1572 / 1.6118 seconds.
- Peak traced allocations at 100,000 operations: 16.11 / 16.42 MiB.
  Excludes prebuilt request objects and is not process RSS.
- Both largest runs retained 90,000 accepted order records and 8,572 active
  orders; final active price levels were 5 and 429. Historical storage
  grows deliberately, even though cancelled active entries are removed.
- Full runtime vectors, min/max variability, generation time, environment,
  workload description and A–F outputs are in the generated JSON.

### Final review and limitations

- Reviewed price/time priority, resting prices, terminal-order removal,
  duplicate IDs, quantity accounting, partial fills, decimal conversion,
  replacement atomicity and historical immutability.
- No unresolved critical or major correctness defects identified.
- Explicit limitations: O(L) price-array shifts, O(N) retained history,
  single-threaded book, allowed self-trades, no authentication, persistence
  or transactional failure recovery. Not a complete exchange.
- The reference matcher is independently coded within the same AI-assisted
  project; this is not external scientific replication or certification.
- Phase 4 integration must commit quotes before order release and process
  executions before price revelation. Nonpositive-reference handling is
  documented as a future explicit stop policy, not silently imposed on
  the existing random walk.
- No market maker, P&L engine, adaptive strategy or research profitability
  experiment implemented. Phase 3 awaits user review.

## 2026-12-20–21 — Phase 4 integration and financial accounting

### Review, derivation and implementation decisions

- User approved Phase 3 and requested Phase 4 only.
- Reviewed earlier mathematical signs and public/private replay interfaces;
  no inconsistency in Phases 1–3 was identified. All existing 132 tests and
  their underlying implementation files remain unchanged.
- Derived the exact binomial inventory distribution and distinguished
  expected signed inventory, expected absolute inventory, RMS, variance
  and pathwise maximum exposure.
- Independently derived conditional wealth moments and the vanishing
  within-step/cross-time covariance terms before implementation.
  The candidate terminal wealth variance is correct under the baseline.
- Added fixed-spread quoting with both old quotes cancelled before either
  replacement is submitted. The maker sees only step/reference and quote
  parameters, not alpha, labels, future orders or future price movements.
- The dedicated integration book must be empty after cancellation, avoiding
  unintended external liquidity and self-trades. Customer release follows
  successful quote commitment; cash/inventory booking precedes revelation.
- Used integer 0.001 currency units by default, preserving the 0.005 fee.
  Exchange ticks remain separate. Quantity-aware ledger records actual
  executions, never submissions. Duplicate or self-trade execution booking
  is rejected.
- Independently calculated spread, signed adverse component, positive costs,
  direct trade markouts, pre-trade inventory revaluation and cash-plus-
  inventory wealth. Exact identities are checked at every step.
- Added an independent NumPy realized-path implementation, not a call to
  ledger/engine or a substitution of analytical expected values.
- Summary mode retains no output traces; each replication owns fresh
  objects. Within-run book history and ledger deduplication remain O(T).

### Exact and deterministic validation

- `phase4-exact.json`: 20 combinations of T=1–4 and alpha
  0/0.3/0.45/0.8/1, comprising 5,032 positive-probability primitive paths.
- Rational probability/cash-flow enumeration agrees with the derived
  inventory distribution, wealth/markout means and variances.
- Each enumerated path also agrees with both actual-book and vectorized
  engines, including full integer-valued traces.
- Actual A/B/C/D accounting examples match requested values: wealth
  −0.055 / 0.145 / 200.145 / 0.09 respectively. C has initial wealth 200
  and therefore P&L 0.145. Examples are stored in the exact JSON.
- Tested mirrored directions, repeated buys/sells, alternating flow,
  reversals, fully/no-informed arrivals, zero movement, existing inventory,
  multiple fills in one step, quantity-three round trips, no-fill revaluation
  and initial zero/negative wealth drawdown.
- Additional integration tests verify failed quote commitment blocks order
  release and the vectorized engine does not delegate to ledger/book methods.

### Pilot and stochastic diagnostics

- Prespecified plan recorded in `docs/inventory-risk.md` before execution.
- Pilot: seed 20261224, 200 replications, T=1000, alpha=0.3.
  M0=200 guarantees positive quotes even on the all-down diagnostic path;
  this translation does not alter baseline P&L moments.
- Pilot relative wealth-variance SE: 18.10%; target 5%; selected count
  **2,622**, below the prespecified 20,000 cap.
- Diagnostics: seed 20261225, horizons 10/100/1000, five alpha values,
  2,622 independent replications per cell. Across alpha cells, common
  primitive seeds are intentional; horizon groups use separate addresses.
- All 90 seven-SE mean/variance checks passed.
- Approximate 95% intervals use replication-level CLT/influence-function
  standard errors, not an assumption of Gaussian terminal wealth.
- Precision limitation retained: relative wealth-variance SEs are
  4.02%–7.98%; 10/15 cells exceed the pilot's 5% target.
  No post-outcome replication-count or seed adjustment was made.
- At alpha=0.3, T=1000: wealth mean 13.9182 [11.1108,16.7257],
  wealth variance 5379.5012 [4809.5608,5949.4416], compared with 15
  and 5004.1. Markout variance 9.2751 versus 9.1; terminal inventory
  RMS 31.6718 versus sqrt(1000)=31.6228.

### Discovered reporting issue and correction

- Initial statistical aggregation gave a tiny spurious floating variance
  (about 1e-32) for identical fully-informed markouts, displacing degenerate
  mean/variance intervals. Two of six apparent marginal CI exclusions
  were numerical artifacts.
- Cause: floating reductions on a constant vector, not an accounting,
  theoretical-variance or simulation error.
- Corrected by detecting genuinely constant observed vectors and reporting
  their first observed value, zero variance and zero standard errors.
  Theory is not used to replace observed values.
- CI-exclusion counts use a 1e-10 numerical tolerance consistent with the
  pre-existing diagnostic numerical floor. Displayed interval endpoints
  and diagnostic acceptance rules are unchanged.
- Retained the original file as
  `phase4-diagnostics-before-constant-fix.json`.
- Reran the full diagnostic with identical seeds/counts into
  `phase4-diagnostics.json`. All 90 checks still pass; **four substantive
  marginal 95% interval exclusions** remain and are preserved.
- Compared corrected and original records: every inventory/wealth moment
  record is identical. Fully-informed markout variance is now exactly zero.
- Added strict constant-vector regression assertions.

### Engine comparison and measured performance

- Identical seed-20261226 tapes at 1,000/10,000 events; full integer trace
  equality checked outside timing.
- Three timed summary-mode repetitions each. Event-driven medians:
  0.2063 / 1.9829 seconds. Vectorized medians: 0.00147 / 0.00850 seconds.
- Peak traced allocations: event 1,118,123 / 10,341,860 bytes; vector
  157,960 / 1,535,011 bytes. Prebuilt tapes excluded; not process RSS.
- Performance results/configs/raw timings saved in `phase4-performance.json`.
  This measures the baseline workloads, not general exchange throughput.

### Final checks and audit

- Complete suite after the reporting correction and additional multi-fill
  test: `python -m pytest -q` — **145 passed in 4.24 seconds**, no warnings.
- Earlier milestones during this phase: 141 passed, then 143, then 144;
  none of the original 132 tests were removed or weakened.
- Reviewed signs, resting execution prices, event ordering, self-trading,
  stale quotes, double-counted spread/positions, cost signs, pre-trade
  exposure, float accumulation, terminal valuation, covariance assumptions,
  engine agreement, statistical limitations and memory lifecycle.
- No unresolved critical or major financial accounting discrepancy found.
  Statistical precision target was not uniformly met and remains a stated
  limitation, not a claim of complete precision.
- This is AI-assisted implementation and self-review, not independent
  scientific replication. Windows executed; Linux host not executed.
- No spread-sensitive execution, spread optimization, adaptive strategy or
  main research experiments implemented. Phase 4 awaits user review.

## 2026-12-21–22 — Phase 5 endogenous execution

### Review and prospective precision recommendation

- User approved Phase 4 and requested Phase 5 only.
- Reviewed the quantity-aware ledger, public/private timeline, independent
  engines and four-stream RNG. No inconsistency in the mandatory baseline
  was identified. All 145 earlier tests remain unchanged.
- Retained all earlier validation artifacts, including the Phase 4
  pre-correction statistical record. The original 10/15 precision shortfall
  and its acceptance rules are unchanged.
- Prospective planning from the worst Phase 4 relative variance SE
  (7.98% at R=2622) suggests about 6,680 replications for a 5% target under
  inverse-square-root scaling. Recommend 8,000–10,000 for relevant final
  inventory-risk cells, subject to a fresh tail/runtime pilot. No such final
  experiment was run and no precision guarantee is claimed.

### Mathematics specified before implementation

- Documented total fill probability, binomial volume under fixed IID rules,
  informed/uninformed counts, Bayes composition, uplift and odds.
- Independently derived the quotient-rule beta derivative and equivalent
  semi-elasticity condition.
- Derived per-arrival/per-execution profitability, the volume/spread/
  selection derivative decomposition, generalized break-even fraction,
  denominator degeneracies and inequality reversal.
- Treated the reservation threshold as a discontinuity: no informed trade
  at equality, fill drop alpha and profit jump alpha*c.
- Derived continuous first/second derivatives, bounded candidate analysis
  and exhaustive executable-grid optimization. No unrestricted smooth-mixture
  uniqueness claim was made.
- Extended inventory and wealth moments, explicitly requiring sign-symmetric
  type-conditional willingness. This is a necessary clarification of
  sufficient assumptions, not a correction to the mandatory model.

### Execution model and integration decisions

- Added only three requested models: mandatory, reservation value and one
  smooth reduced-form sensitivity model.
- Reservation uninformed willingness is exponential liquidity benefit;
  informed willingness follows positive next-price advantage. Maker fees
  do not enter the customer's reservation condition.
- Smooth informed willingness can accept disadvantageous informational
  trades; labelled reduced-form rather than rational profit maximization.
- Reused the existing execution uniform. No conditional stream skipping
  and no additional random generation in the book.
- Event engine computes willingness from the committed spread, then submits
  a market order only if willing. No artificial matching failures.
- No-fill steps still reveal prices and revalue old inventory. The integer
  ledger and matching engine were not modified.
- Maker interfaces remain free of execution models, alpha, labels and
  future draws. Hidden aggregate labels are returned only in the separate
  researcher result record.
- Default mandatory summaries and original trace keys are preserved.
  Optional traces include fill masks, executed signs and an explicit
  no-execution price sentinel.
- Vector execution classification is independently implemented; tests
  disable the event-model probability method to verify separation.

### Numerical findings and corrections

- First new complete suite: 152 passed, 2 failed; all prior 145 passed.
  Both failures exposed an equal-probability Decimal division artifact:
  uplift was about 1e-60 instead of exact zero, enough to misclassify sign.
- Corrected by using the exact identity beta=alpha and f=p when pU=pI.
  Did not loosen the tests. The next complete run passed 154 tests.
- Reviewed tiny probability handling: log-space sampling and Decimal theory
  preserve mathematical positivity even when float(exp(-1000)) is zero.
  Finite RNG resolution is explicitly documented as a limitation.
- Changed the new grid API's default tie tolerance to zero, with optional
  caller tolerance and no ties across positive/zero/negative sign classes.
  This avoids treating tiny positive objectives as zero-volume policies.
- Continuous all-informed reservation optima are flat intervals above the
  threshold; added interval metadata rather than implying only endpoint
  candidates maximize the objective.
- Added pooled-ratio estimand tests showing that trade weighting differs
  from averaging defined per-replication ratios. Zero/sparse volume remains
  null or explicitly inconclusive.
- Strengthened enumeration verification to Decimal relative/absolute scale
  1e-45 and directly checked conditional composition/profitability.

### Executed exact/numerical and deterministic analysis

- `phase5-enumeration.json`: 19 cases, 3,320 positive-probability paths,
  exact rational cases separately labelled from 60-digit exponential
  numerical enumeration. All comparisons passed.
- `phase5-analysis.json`: theoretical examples, full half-spread grid
  0.01–0.20 by 0.01, bounded continuous reservation candidates, break-even
  brackets and zero-volume/tie classifications.
- With alpha=.3, Delta=.1, c=.005:
  - Reservation kU=20 at s=.05: f=.557516, beta=.538102,
    g=−.004912, h=−.008810; break-even alpha approximately .231356.
  - At s=.1: informed customers decline; beta=0, g=.009000.
  - At s=.12: g=.007303 despite higher h=.115.
- Grid g maxima: mandatory .20; reservation .10; smooth kU=80/kI=20 .16.
  Their h maxima are .20. Claims apply to the stated finite grid.
- Uninformed-only continuous optimum .055 is off-tick; the exhaustive grid
  selects .06. Candidate-neighbor projection agrees with full enumeration
  in tests.
- Smooth alpha=.0356 has three sign-change brackets:
  (.01,.02), (.05,.06), (.09,.10).
- Reservation alpha=.95 has a threshold sign change between .09 and .10;
  it is labelled a jump bracket, not an interpolated break-even root.
- All-informed reservation spreads .10–.20 tie at zero volume and zero g;
  per-execution optimum is undefined, not profitable.

### Limited stochastic diagnostics

- Prespecified seed 20261227; 10 cases; R=2,000 independent replications
  each; T=100; per-case replication addresses separated by 10,000.
- All 60 primary mean/variance seven-SE checks passed. Secondary inventory
  checks also passed. Two marginal 95% exclusions remain reported.
- Pooled conditional estimates use summed numerators/total fills and
  replication-level ratio influence SEs; undefined per-path ratios are
  never averaged.
- Reservation below threshold: observed f=.557345; pooled beta=.536418
  [0.533430,0.539406]; pooled h=−.008646 [−.009159,−.008134].
- Sparse smooth case: 10 fills across 200,000 potential arrivals, 1,990
  zero-fill replications. Observed beta=.5 and h=−.035 retained; conditional
  CIs are null and conclusions explicitly inconclusive. Its asymptotic
  primary intervals are not strong validation evidence.
- The two structural no-volume cases retain null conditional statistics.
- Both engines matched full traces in three replications per diagnostic
  cell, in addition to the deterministic cross-model/parameter tests.
- Final diagnostic rerun completed successfully in 32.19 seconds.
  Timing is incidental diagnostic runtime, not a benchmark claim.
- Earlier Phase 5 analysis/diagnostic records were retained with
  `before-final-audit` suffixes. Final moment records agree with their
  earlier valid values; added statuses/tie metadata change interpretation,
  not observed paths.

### Final suite and scientific audit

- Final complete suite: `python -m pytest -q` — **156 passed in 16.47
  seconds**, no warnings reported. No earlier tests removed or weakened.
- Critical findings: none identified.
- Major finding resolved: equal-probability rounding could give a wrong
  qualitative selection direction.
- Minor findings resolved/clarified: tiny-positive grid ties and flat
  continuous zero-volume optimum representation.
- Reviewed rationality, assumption-implied findings, Bayes conditioning,
  one-time execution, fee separation, undefined statistics, discontinuities,
  finite-domain globality, no-fill revaluation, covariance assumptions,
  mandatory recovery, engine independence and precision disclosures.
- No unresolved critical or major correctness finding remains.
  Reduced-form behavior, sparse inference, finite RNG resolution and
  finite-domain optimality remain explicit limitations.
- This is AI-assisted self-review, not independent scientific replication.
  No final research sweep, adaptive strategy, Phase 6 work or final report
  was undertaken. Phase 5 awaits user review.

## 2026-12-26 — Phase 6 research design and controlled comparisons

### Authorization, scope and prior knowledge

- User approved Phase 5 and authorized research design, controlled
  comparisons and statistical planning, with only a limited planning pilot.
- Preserved all Phase 2–5 artifacts and all 156 previous tests. No final
  parameter sweeps, final figures, adaptive strategies or report were run.
- Recorded prior analytical/numerical findings, Phase 4's 10/15 precision
  shortfall and Phase 5's ten-fill sparse case. The whole project is not
  described as preregistered.

### Mathematics before implementation

- Created controlled-comparison derivations and H1–H9 register before adding
  the control implementation.
- Derived gA=s-c-alpha*Delta, gB=f*gA, gC=f(s-c-beta*Delta).
- Volume=(f-1)gA; selection=-alpha(1-alpha)Delta(pI-pU); sum equals total.
  At f=0 the unconditional formula remains defined, unlike beta/h.
- Checked adverse, favorable, equal-probability, alpha=0/1, Delta=0,
  mandatory, no-volume and negative-baseline cases. Neither effect is
  assumed always to be a loss.
- Requested example: gA=.015, gB=.0083627341323,
  gC=-.0049117976031; effects -.0066372658677 and -.0132745317354,
  total -.0199117976031. One-third/two-thirds is specific to these parameters.
- Derived equal B/C inventory increment and terminal marginal laws;
  Var(QT)=Tf. Wealth variances differ by T(vC-vB), not by the common
  Delta² f T(T-1)/2 term. Derived shared-uniform markout covariance.

### Implementation and protocol decisions

- Added immutable fixed-cell `MatchedVolumeExecution`, calibrated by the
  researcher; changed spread/movement requires explicit recalibration.
  No maker, ledger, order-book or random-stream interface was modified.
- Independent vectorized classification does not call the event model's
  probability method; tests disable that method to verify separation.
- Added attribution/calibration utilities, replication pairing/alignment,
  variance influence SEs, Wilson intervals, bounded conditional-profit
  intervals and row-preserving bootstrap utilities.
- Added exact one-step and two-step marginal inventory distribution tests,
  independent rational wealth enumeration and shared-uniform covariance tests.
- Specified seven experiments and ten figures. The primary metric is net
  markout per potential arrival, with explicit units and paired uncertainty.
- E3 has six triplets and an 18-effect Bonferroni family. Other intervals
  are pointwise; no family-wide claims from a collection of pointwise CIs.
- E4 has independent development/evaluation namespaces and a frozen-choice
  rule. Full evaluation grid is predeclared for transparency, not retuning.
- E6 uses fixed R=9,000 at six horizons; missed precision targets are
  reported, not repaired through unplanned sampling.
- Long horizons use reference=max(100,T*Delta+1), exploiting translation-
  invariant zero-inventory P&L without rejecting/resampling paths.
- Final alpha interpolation clarification: g is affine in alpha for all
  specified models with alpha-independent pU/pI, not just mandatory.
  Reservation spread discontinuities still prohibit interpolation.

### Limited planning evidence

- Pilot seed 630001: 27 arm/cells, R200, 2,820,000 timed arm-arrivals;
  1,400 independent tape addresses with within-group pairing/prefix reuse.
  Runtime 7.799s; compressed summary archive 136,881 bytes.
- Separate T3000 allocation probe used 3,000 more arrivals at pilot address
  9999999. Peak traced allocations 874,645 bytes; not a process-RSS claim.
- Pilot wealth-variance relative SE 14.63%–20.31%. Scaling to R9000 gives
  2.18%–3.03%, while older Phase 4 worst-case scaling gives 4.31%.
  Retained R9000 and disclosed uncertain tail extrapolation.
- Pilot CRN markout variance ratios 0–.8302. Equal-sensitivity B/C are
  pathwise identical; other comparisons benefited in this pilot.
  No universal efficiency assertion or seed replacement.
- Integration seed 650001: 24 cells, R3, T30, 2,160 timed arm-arrivals,
  plus 30-arrival allocation probe. All trace/summary/research outputs
  agreed exactly across engines; runtime .501s (rounded in documentation).
- Initial arrivals-only runtime extrapolation is retained in the pilot
  record. Final planning uses maximum measured seconds/replication at the
  next tested horizon, retaining short-path fixed overhead.
- Planned future work: 233 arm/cells, 748,000 arm replications, 93,000
  independent tape addresses, 178,480,000 arm-arrivals. Projected simulation
  716s, with 3x allowance 2,148s. No final experiments executed.
- Storage budget: 71.8 MB uncompressed numeric summaries, 250 MB output
  allowance; process-RAM engineering allowance 512 MB. These allowances
  are not measured process peaks and exclude the installation.
- Analytical precision table predicts all primary mean targets met;
  largest E3 simultaneous half-width .000439. Five cells fall below the
  conservative expected-fill budget for beta, retained with sparse rules.

### Testing, corrections and provenance

- First new complete suite: 172 passed, one new test failed because its
  synthetic markout fixture lay outside the model's possible payoff range.
  Corrected the fixture to feasible payoffs; did not weaken validation.
- Final complete suite: **173 passed in 5.23 seconds**. All 156 previous
  tests remain present and unchanged.
- Audit added finite-input validation for conditional statistics, explicit
  missing-Git-executable handling, evidence checksum verification and a
  two-step exact inventory-law comparison. No simulation formulas or
  observed pilot records were changed by these final robustness checks.
- New namespaces 610001–660001 are distinct from historical seed fields;
  original child-stream mapping remains unchanged.
- `git rev-parse --show-toplevel` confirmed no Git repository. The null
  historical commit is accurate; no commits/history/remotes were fabricated.
- Five expanded JSON configurations and prospective per-cell manifests
  include engine, parameters, R/T, streams/addresses, statistics, outputs,
  software versions and checksums. Source snapshot normalizes UTF-8 text
  line endings for Windows/Linux; evidence uses raw-byte SHA256 checksums.
- Freeze is for user review before Phase 7. Subsequent protocol edits must
  be versioned amendments, preserving this snapshot and stating whether
  final outputs had already been observed.

### Scientific audit and review boundary

- Critical findings: none identified.
- Major unresolved findings: none identified in this self-review.
- Resolved design concerns: short-path runtime overhead, explicit
  degenerate/sparse uncertainty, exact 18-effect family accounting,
  development/evaluation separation and finite-horizon price positivity.
- Remaining limitations: reduced-form smooth willingness, perfect informed
  foresight, fixed IID symmetry, unbounded inventory, finite quote grid,
  uncertain variance-tail precision and lack of external replication.
- Bootstrap root-topology reporting and final orchestration are specified
  for Phase 7; generic row-bootstrap and classification utilities exist,
  but final experiment results are not claimed.
- This is AI-assisted scientific self-review, not independent review.
  Phase 6 is frozen for user review; Phase 7 awaits explicit authorization.

### Five knowledge-check questions

1. Why can reducing execution volume improve expected profitability?
2. Why can B/C share terminal inventory distributions but differ in wealth?
3. Why estimate paired differences directly rather than combine independent-arm SEs?
4. Why is a zero-fill conditional estimate undefined rather than zero?
5. Why must a development-selected spread be frozen before held-out evaluation?
