# Phase 7 operational correction register

## Execution v2 — bounded Windows atomic-replacement retries

Before E4 development selection or any evaluation results existed, two
attempts stopped with Windows error 5 (access denied) during atomic
checkpoint replacement in the OneDrive directory. The first run completed
one cell; resumption completed nine cells in total before the second error.
One incomplete cell and orphan chunk files were retained.

The original runner, its execution snapshot, failure records, integration
outputs and partial development outputs are preserved under
`results/phase7/superseded/execution-v1/`. They are excluded from final
statistical aggregation. The original Phase 6 parent is unchanged.

Correction: bounded exponential backoff on `PermissionError` while replacing
an atomic file; fail explicitly after 12 attempts. No random draw, model,
estimator, sample-size, selection or scientific hypothesis changes.
The corrected execution snapshot is recorded separately. All final cells,
including the nine previously completed development cells, and the frozen
integration subset are executed under v2. This is an operational amendment,
not a revision of the scientific protocol to alter results.

The reported 178,480,000 final arm-arrivals count unique retained research
observations. Superseded attempts and integration validation are additional
work. Compute timings attached to retained checkpoints exclude failed,
uncommitted work; exact CPU time/arrival replay overhead from the two failed
attempts was not fully instrumented and is not fabricated.

## Elapsed-time outlier investigation

The source field `compute_seconds` is measured using `perf_counter`: it is
elapsed time inside simulation sections, **not process CPU time**. One
T=3000 selective cell recorded about 4,428 seconds. This is retained as
observed and causes the elapsed runtime to exceed the planning allowance.

During ongoing evaluation, `validation/runtime-investigation.json` records
the process tree, CPU counters and the affected cell's chunk timestamps.
The actual Python worker had accumulated about 726 CPU seconds at that
observation, substantially less than total elapsed time. The wrapper's tiny
CPU count is separately labelled and not substituted for the worker's.
This supports a substantial non-CPU pause/scheduling component; the exact
cause (such as suspension or resource contention) was not instrumented.
No timings are normalized, deleted or replaced with the planning estimate.
All samples and replication budgets are retained.

## Rendering-only corrections

The initial figure command exported seven figures and stopped because the
new visualization module lacked a `sqrt` import. Partial exports were
preserved under `superseded/figures-incomplete-first-export/`.
After adding the import, all ten figures rendered. Visual inspection found
duplicated reservation-branch legend labels and crowded cost ticks.
Those were corrected; the pre-audit exports remain preserved. A regression
check verifies that segmented curves expose only one legend entry.
No statistical table or simulation output changed.
