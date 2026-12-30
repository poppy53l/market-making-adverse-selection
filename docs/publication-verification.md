# Stable publication engineering

The original v1.0.0 evidence below remains historical. Patch v1.0.1 adds
authorized licensing and report notices without changing scientific evidence.
Current checks are in `qa/licensing-checks.json`; final CI and public release
verification accompany the patch release.

The numerical portion of Phase 10 was approved by the author, who also reports
independently re-executing all 2,305 checks with identical results. Engineering
corrections do not change the scientific implementation or results.

## Five corrected defects

1. **Serialization:** publication JSON is sorted, UTF-8, LF-terminated, rejects
   nonfinite numbers and is written as bytes. Claim verification is read-only;
   `--write` is an explicit pre-seal operation. Git preserves frozen research
   bytes verbatim. Archive members have sorted paths, fixed timestamps and
   explicit permissions. ZIP compression bytes may depend on the zlib version;
   manifest and JSON bytes do not depend on host text encoding or newline rules.
2. **Frozen tracking:** the four manifest-required historical egg-info files
   are explicitly tracked despite the preserved nested ignore rule. Regression
   tests check all manifest-listed members are in the Git index.
3. **QA counts:** original Phase 9 logs are labelled historical. Current
   verification checks all **94** claim entries. The **183** tests referenced
   in the research report are the preserved scientific suite; publication
   regression tests are additional.
4. **Mandatory checks:** missing/altered manifest evidence, checkpoint identity,
   workload and claim failures raise explicit exceptions, including under `-O`.
5. **Packaging:** the resolved output subtree is excluded, as are old release
   archives outside the four explicitly retained frozen source archives.
   Regression tests package twice into a custom nested directory.

## Evidence and commands

`qa/checks.json` records the corrected local validation. Archived Phase 9
records under `qa/history/phase9/` are not current execution certificates.
`qa/tests.txt` remains the historical 183-test evidence referenced by the
unchanged scientific claim. Current test totals are reported by CI.

```text
python -m pip install -e ".[research,dev,publication]"
python -m pytest -q
python tools/reproduce.py verify
python tools/claims.py
python -O tools/claims.py
python -O tools/reproduce.py verify
python tools/reproduce.py verify
git diff --exit-code
```

CI runs the same scientific and publication tests on fresh checkouts for
Ubuntu, Windows and macOS with Python 3.11–3.13:
https://github.com/poppy53l/market-making-adverse-selection/actions/workflows/tests.yml

The original release is attached to its exact final commit:
https://github.com/poppy53l/market-making-adverse-selection/releases/tag/v1.0.0

Final run IDs, public-clone checks, commit identifier and asset checksums are
recorded in the release's `publication-verification.json` asset, avoiding a
self-referential commit identifier inside the commit itself.

## Version 1.1.0 verification

The mathematical revision retains the original research and adds a separate
post-study analytical package. Run `python tools/check_publication.py` for
tests, original evidence, analytical outputs, reading-edition consistency and
citation checks. The unchanged nine-platform/Python combinations run in
[GitHub Actions](https://github.com/poppy53l/market-making-adverse-selection/actions/workflows/tests.yml).
Release-specific verification and checksums accompany the
[published release](https://github.com/poppy53l/market-making-adverse-selection/releases/latest).
Historical records above describe their original versions.
