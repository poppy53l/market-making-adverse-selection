# v1.0.0 release notes

**Market Making Under Adverse Selection: Disentangling Execution Volume,
Information Asymmetry and Inventory Risk**

Stable publication of the corrected Phase 10 candidate. The original Phase 9
archives and hashes are preserved separately; this release has new manifests.

This independent undergraduate study combines exact integer accounting,
an event-driven price-time-priority exchange, an independently implemented
vectorized Monte Carlo engine and analytical moment calculations. Mandatory,
reservation-value and reduced-form smooth execution models support paired
volume/selection attribution and frozen, independently evaluated spread choices.

Seven experiments contain 233 partitioned cells, 748,000 arm replications
and 178,480,000 arm-arrivals across 93,000 independent addresses. The central
selective-execution result is negative despite a positive mandatory baseline.
Unrestricted inventory creates quadratic leading-order terminal wealth variance.
Precision shortfalls and interval exclusions remain visible.

The source distribution includes tests, original figures, full-precision tables,
replication summaries, frozen configurations and source provenance. The report
and saved-data publication figures can be rebuilt separately from simulation.

Known limitations include synthetic IID order flow, perfect informed foresight,
no empirical calibration, a single liquidity provider, unrestricted inventory,
asymptotic variance intervals. Engineering corrections address deterministic
serialization, frozen evidence tracking, historical QA counts, optimized-Python
verification and recursive packaging. The original 183 scientific tests are
joined by 14 publication regressions (197 total).

The approved 2,305-check numerical audit is carried forward; all 707 distributed
research files remain byte-identical to Phase 9. CI runs on Ubuntu, Windows and
macOS with Python 3.11–3.13. Exact run results, the release commit and public-clone
verification accompany this release in `publication-verification.json`.

Copyright status is unchanged. Public publication was authorized; no license
grant, DOI or institutional endorsement is claimed.
