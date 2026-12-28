# Scientific and software review

Historical Phase 9 self-review. The approved numerical audit and corrected
publication engineering are described in `docs/publication-verification.md`.

Scope: AI-assisted critical self-review of the publication candidate. This is
not the independent-style final audit reserved for the next authorized stage.

## Quantitative research and skeptical academic review

| Severity | Finding | Resolution |
|---|---|---|
| Major | Raw arrival counts could be mistaken for independent sample size | Distinguish 178,480,000 arm-arrivals from 93,000 independent addresses and describe paired groups/prefixes. |
| Major | Precision achievement could conceal interval exclusions | Report 8 mean, 9 composition and 9 variance exclusions, including 4 wealth exclusions. Explain fourth-moment asymptotics and unresolved coverage. |
| Major | Shared E6 seed alone does not establish the dependence structure | Inspect the actual address/stream mapping; verify prefixes; calculate an explicitly exploratory influence-correlation matrix from saved paths. No coverage claim follows. |
| Major | Matched volume might be presented as an implementable strategy | State privileged calibration, expected rather than realized matching, and the counterfactual-specific attribution. |
| Major | Exchange features could overstate the primary experiment's realism | Separate tested general FIFO/partial-fill features from the single-maker, one-unit baseline. |
| Minor | Selected smooth spread differs from analytical maximizer | Retain .15 versus .16, report exact theoretical regret and held-out intervals; no retuning. |
| Minor | Separate heatmap scales could imply comparable magnitudes | Label independent scales prominently and retain the original shared-scale heatmap. |
| Improvement | Inventory curves overlap | Add relative residual panels and distinct open markers; do not shift data coordinates. |

Algebra reviewed: baseline mean/variance and feasible break-even; Bayes
execution composition; differentiable semi-elasticity condition; exact
volume/selection decomposition; event-order cash identity; conditional
covariance calculation; marginal inventory law and finite-horizon wealth
variance. Zero-volume and zero-movement boundaries remain explicit.

All seven experiments, negative and sparse outcomes, finite-grid limitations,
perfect foresight assumptions and lack of empirical calibration remain visible.
No novelty, production-trading or real-market profitability claim is made.

## Software engineering and reproducibility review

| Severity | Finding | Resolution |
|---|---|---|
| Major | Publication metadata would invalidate frozen verification | Preserve the research tree and build the publication layer above it. Scientific source and tests remain byte-identical. |
| Major | Four frozen egg-info text files were overwritten by initial installation | Restore original bytes; route current build metadata to the root through setup.cfg. Re-test fresh extraction and installation. |
| Major | Historical analysis regeneration can collide on timestamped archive names | Isolate analysis and move copied input tables aside before regeneration, avoiding changes to frozen numerical code. |
| Major | Private runtime command lines embedded in diagnostics | Redact only command lines in a disclosed derivative; retain original hash and full private checkpoint. Omit duplicate archives embedding those paths. |
| Minor | Historical quick CLI alias actually invokes integration | Provide an explicit wrapper distinguishing quick development from integration. |
| Minor | Initial citation command used an unavailable module entry point | Use the installed cffconvert CLI or its validated Citation API. |
| Improvement | Core dependency list cannot run research analysis | Add research/dev/publication extras; document external Tectonic and editable source installation. |

All computational modules receive syntax/import inventory review; sensitive
paths—randomness, runner, analysis, checkpointing and figure generation—receive
focused review. The validated computational implementation is not cosmetically
rewritten. Existing tests and fresh reproduction checks provide regression
evidence; they are not a claim of exhaustive formal code verification.

## Presentation review

The research question, waterfall and primary findings are visible at the top
of the README. The report, methods, source and tests have direct links.
Historical future-tense documents are explicitly labelled archival. Citation
metadata does not invent a release date, repository URL, DOI or license.
All report pages and all five new figures are visually reviewed at rendered
A4/report scale; full-resolution figure exports are also inspected.

## Remaining limitations and gates

- **Pending:** remote CI execution and Linux/macOS platform validation.
- **Pending:** license authorization, remote repository decision and publication.
- **Pending:** the separately authorized independent-style final audit.
- **Scientific uncertainty retained:** interval coverage, sparse conditional
  estimates and generalization beyond the synthetic model.

No unresolved critical or major issue is asserted away by those pending gates.
They remain explicit limits on publication authorization and compatibility
claims rather than completed checks.
