# Precision, coverage and shared random inputs

The final tables retain eight primary mean, nine composition and nine variance
interval exclusions. Four of the nine variance exclusions concern terminal
wealth, out of eighteen wealth-variance intervals. No estimates, seeds, sample
sizes or intervals were changed to improve agreement.

## Actual E6 mapping

`research/configs/phase6-full.json` assigns all eighteen E6 cells seed 620001,
group 40. `phase7_runner.observations` computes address `4000000 + r`,
for `r=0,...,8999`. `RandomStreams.from_seed` constructs
`SeedSequence(seed, spawn_key=(address,))`, spawning four PCG64 children in the
order price, type selection, uninformed sign, execution.

`draw(T)` takes one uniform from each stream per arrival and derives signs
from those uniforms. Recreating a generator at the same address therefore
shares the entire primitive prefix across horizons, as well as the tape across
arms. Distinct replication addresses are the independent Monte Carlo units.
The 54 reported marginal variances are not 54 independent coverage trials.

## What this does and does not establish

For each variance, the implementation estimates uncertainty from the sample
standard deviation of squared centered replication outcomes divided by the
square root of the replication count. This is a fourth-moment/influence-value
asymptotic normal interval, with the lower endpoint truncated at zero.
It does not assume Gaussian terminal wealth, but finite-sample behavior can
depend on skewness and tail estimation in the squared outcomes.

The 2.285%–3.132% wealth-variance relative SE range satisfies the prespecified
5% precision criterion. That is a statement about estimated uncertainty width,
not nominal 95% coverage. Shared paths can cluster exclusions, but correlation
does not explain away any individual discrepancy. Equally, a single dependent
set of exclusions cannot establish that the interval procedure is invalid.

No separate coverage experiment was executed. Repeated independent datasets,
designed before inspection and clearly separated from the frozen experiments,
would be needed to estimate coverage. Existing exact enumerations, engine
agreement and algebraic checks provide complementary implementation evidence,
not a coverage proof. The remaining coverage uncertainty is a limitation.

## Saved-path exploratory dependence diagnostic

`python tools/e6_diagnostics.py` computes the correlation matrix of the
54 squared-centered influence vectors from the unchanged 9,000 saved E6 paths.
It also verifies the generator's common-prefix behavior directly.
Off-diagonal correlations range from approximately −0.0290 to 0.7201
(median 0.0120). The complete matrix is in `qa/e6-dependence.json`.
This is explicitly exploratory descriptive analysis, not a coverage experiment:
dependence varies substantially across outcomes and does not justify dismissing
the nine exclusions as a single perfectly correlated event.

The two inconclusive conditional-profit cells, `full/E5-0071` and
`full/E5-0074`, contain 513 and 587 fills. All zero-fill replications remain in
unconditional estimates. Conditional estimates use pooled sums, not the mean
of ratios after dropping empty paths.

## Version 1.1.0 clarification: precision and coverage

The original counts remain 8/233 mean exclusions, 9/233 composition exclusions
and 9/54 variance exclusions. Mean/composition counts use the original `1e-14`
numerical boundary tolerance; endpoints are unmodified. Raw floating-point
comparisons give 9 and 11 respectively. Both conventions are recorded in
[`qa/analytical-v1.1.0.json`](../qa/analytical-v1.1.0.json).

If every marginal interval had exactly 95% coverage, expected exclusion totals
would be **11.65** for 233 intervals and **2.70** for 54, by linearity of
expectation. Dependence affects clustering and the distribution of totals,
not this expectation under the stated marginal assumption. These nominal
references do not establish calibration of the actual finite-sample procedures.

No independent-binomial significance test is appropriate for the coupled
intervals. Dependence also does not dismiss the 9/54 variance exclusions.
Finite samples, higher moments, tail representation and asymptotic variance
estimation can contribute; the present evidence does not isolate their causes.
Precision targets, marginal coverage and simultaneous coverage are different
properties. All exclusions and unsuccessful precision targets remain visible.
No experiments were selectively rerun.
