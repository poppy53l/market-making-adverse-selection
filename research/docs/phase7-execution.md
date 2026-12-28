# Phase 7 execution specification

**Market Making Under Adverse Selection: Disentangling Execution Volume,
Information Asymmetry and Inventory Risk**

The approved Phase 6 protocol remains unchanged. Its complete 68-file
parent source was archived before implementation additions; source and
evidence checksums verified against
`30de0240832daf35f30f37c74912c3fa3520dbac1197b1301894bc3374a5d690`.
The original 173 tests passed in 5.50s before adding Phase 7 code.

The authoritative configurations reconcile to 233 partitioned arm/cells,
748,000 arm replications, 93,000 independent (seed,address) pairs and
178,480,000 arm-arrivals. E4's 60 economic cells are run in two partitions.
No scientific amendment is introduced by this execution specification.

Execution uses the unchanged vector engine, exact stored integer accounting
summaries and the original PCG64 stream mapping. Each batch is an atomic
prefix checkpoint. A committed chunk has a checksum, identity and consecutive
replication identifiers; orphan uncommitted chunks are deterministically
recomputed. Resuming verifies completed chunks and never appends duplicates.
Final cell files are separately checksummed.

The execution dependency snapshot covers all original source modules and
the new runner. Reporting/visualization code has its own later snapshot;
adding it cannot alter the execution implementation or cached results.
All original source/configuration/documentation files remain unchanged.

Commands from the project directory:

```text
python -m market_making.phase7_runner quick
python -m market_making.phase7_runner all --batch 250
python -m market_making.phase7_runner E6 --batch 250
python -m market_making.phase7_runner verify
python -m market_making.phase7_analysis
python -m market_making.phase7_figures
python -m market_making.phase7_audit
python -m pytest -q
python -m market_making.phase7_report
python -m market_making.phase7_package
```

`quick` means the frozen small event/vector integration subset; it does not
silently reduce any final replication budget. `all` executes E4 development,
freezes the selection checksum, executes the full profile, then independent
E4 evaluation. Running `E4` individually also enforces that order.
Completed cells are validated and reused. Errors create timestamped failure
records. The runner reports each completed cell. Figures read saved tables
and require no resimulation.

Memory measurements use psutil: Windows peak working set where available,
otherwise RSS sampled at batch boundaries, explicitly labelled. They are
not Python traced-allocation measurements. No primitive tapes persist:
one path at a time is generated. Exact package versions and the platform
are recorded at initialization.

Bootstrap implementation details fixed before final analysis: 2,000 row
resamples, seed 660001 plus 1000*experiment number plus group. E1 and E5
alpha-root estimators use the affine-alpha justification. E4 spread roots
remain brackets: no new interpolation assumption is introduced. Root sets
and topology frequencies retain discontinuities and no/multiple-root draws.
The additional requested mean/SD wealth ratio is descriptive, not annualized;
its analytic limit is g*sqrt(2)/(Delta*sqrt(f)) for positive Delta and f.
No exploratory fitted scaling slopes are required.

The operational correction and preserved v1 attempts are described in
`phase7-amendments.md`. The successful runner retries transient atomic file
replacement failures with bounded backoff.

## Clean-environment reproduction

Use Python 3.11+ (the recorded run uses 3.12.10), create a virtual environment,
install this source with `python -m pip install -e .`, then install the exact
packages listed in `results/phase7/metadata/requirements-environment.txt`.
The review package includes a complete source ZIP and Phase 6 verification
evidence ZIP, both with project-relative paths; extract them into the same
clean project root. Retain the five original configurations unchanged.

Run the integration check, full suite, verification, analysis, figures and
tests using the commands above. On a new reproduction, move aside existing
`results/phase7/` execution metadata and raw outputs rather than mixing
different software environments. The original source/evidence under
`results/metadata/phase6-protocol/` must remain available.

`python -m market_making.phase7_package` verifies finished research outputs,
creates source/output checksum records and builds a compact review ZIP.
The ZIP includes figures, machine-readable tables, validation, source and
provenance; it intentionally omits duplicated raw checkpoints. The full local
project retains all replication-level summaries for independent reanalysis.
