# Reproducibility

## Layout and installation contract

The top level is the publication layer. `research/` preserves the scientific
tree's relative paths, including its original README and packaging metadata,
because these belong to the frozen checksum manifest. Original computational
source remains there; post-study extensions are in `src/market_making_revision/`.
Install from this repository's root:

```text
python -m venv .venv
```

Activate `.venv\Scripts\Activate.ps1` in PowerShell, or
`source .venv/bin/activate` in a POSIX shell, then:

```text
python -m pip install -e ".[research,dev,publication]"
python -m pytest -q
python tools/reproduce.py demo
python tools/reproduce.py verify
```

Editable installation is required for research runners to locate source-adjacent
data. A normal wheel installation is not the supported research-reproduction
workflow. The source ZIP is self-contained and does not use the original
development directory. Local testing is on Windows/Python 3.12.

## Lightweight validation and fresh experiments

```text
python tools/reproduce.py integration
python tools/reproduce.py quick
python tools/reproduce.py E3
python tools/reproduce.py full
```

`integration` compares the actual-book and vector engines using the small frozen
integration configuration. `quick` executes the 60-cell E4 development profile,
not the integration profile. Individual `E1`–`E7` commands use their existing
budgets; E4 runs development, freezes choices and then evaluates. `full` runs
all three final partitions in that order. Outputs are isolated under
`scratch/<task>/`. These are reproductions of the original random addresses,
not new independent scientific evidence.

The original runner's historical `quick` alias means integration; the wrapper
deliberately exposes the actual quick development configuration instead.
Completed archived results are verified, not silently resimulated.

Full execution was not repeated for publication preparation. Original wall time
was 5197.90 seconds; accumulated simulation-section elapsed time was 5140.19
seconds. The roughly 4428-second long-horizon cell is preserved. An in-run
observation of about 726 worker CPU seconds supports a non-CPU pause component
without identifying its cause or the final CPU total.

## Saved-result analysis and figures

```text
python tools/analyze_saved.py
python tools/publication_figures.py
python tools/claims.py
```

Analysis uses an isolated copy under `scratch/analysis`, leaving canonical tables
unchanged. Publication figures read only saved JSON tables. The ten original
figures remain at `research/results/phase7/figures`; seven publication figures
are exported in PDF/SVG/PNG under `report/figures`.

## Report and inspection

Install [Tectonic](https://tectonic-typesetting.github.io/) separately; version
0.17.0 is used for this candidate. Put `tectonic` on PATH, then:

```text
python tools/build_report.py
python tools/render_report.py
cffconvert --validate
```

Alternatively pass `--tectonic /path/to/tectonic` to the build script.
First compilation downloads the TeX support bundle and requires network access;
subsequent builds can use the compiler cache. LaTeX sources, bibliography and
vector figures are included. Page images are local QA outputs, not source data.

## Provenance and public derivatives

Original snapshots and ten original figures are preserved. The publication
manifest identifies distributed bytes. A disposition ledger identifies omitted
duplicate checkpoints/archives and redacted machine-path diagnostics, retaining
original hashes. Private originals and the full pre-edit checkpoint remain
outside the publication set. Historical output manifests describe that original
set and must not be mistaken for a checksum list of the curated distribution.

Historical source archives retain the original protocol-relative paths.
Four historical `egg-info` text files belong to the frozen manifest and are
retained intentionally. `setup.cfg` routes current editable-build metadata to
the publication root so installation cannot overwrite that frozen evidence.
Do not run the old packaging command over the frozen evidence: it writes new
environment and output manifests. Use `tools/reproduce.py verify` for current
distribution checks.

## Verification scope

See `docs/publication-verification.md` and `qa/checks.json` for the corrected
release's checks. Phase 9 review documents are historical preparation records.
The current workflow tests Ubuntu, Windows and macOS with Python 3.11–3.13.
Its actual run results and final public-clone evidence accompany the release.

Claim verification is read-only. To update publication metadata deliberately,
run `python tools/claims.py --write` followed by
`python tools/package.py --seal --output dist` after reviewing changes.
Ordinary `python tools/package.py --output dist` verifies the sealed manifest
and creates archives without changing tracked files. Package output must not
be the source root or its ancestor; any nested output directory is excluded.

Generated publication JSON uses deterministic UTF-8/LF bytes. Frozen research
files retain their original bytes via `.gitattributes`. The historical runner
and its serialization are preserved for provenance; current verification does
not rewrite their output. Fresh research runs are isolated under `scratch/`.
The four historical egg-info files must remain tracked; do not remove them
with a generic generated-file cleanup. CI verifies their Git membership.

## Version 1.1.0 analytical extensions

These deterministic calculations do not rerun the original experiments:

```bash
python -m pip install -e ".[research,dev,publication]"
python -m pytest -q
python tools/reproduce.py verify
python tools/claims.py
python tools/revision_analysis.py --check
python tools/revision_analysis.py --figures
python tools/verify_reading_editions.py
python tools/build_report.py
```

The report build requires Tectonic (or `--tectonic /path/to/tectonic`).
`revision_analysis.py` computes the new numerical record and report table;
`--figures` also exports PDF, SVG and 300-dpi PNG. `--check` compares committed
outputs without writing them. The original package is frozen under `research/`;
post-study code is in `src/market_making_revision/`. No random sampling is used
by the new analysis. The original reproduction instructions above remain applicable.
