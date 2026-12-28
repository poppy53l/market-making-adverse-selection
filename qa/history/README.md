# Historical QA

`phase9/` preserves preparation logs from the sealed Phase 9 candidate.
Its consolidated run verified 81 claim-index entries; the later final
extraction verified the expanded 94-entry index. These are different stages,
not two claims about the same current run. The current 94-entry checker is
read-only and is run in ordinary and optimized Python in CI.

The original final archive and exact-final extraction certificate are
preserved outside this corrected repository. Their hashes appear in
`qa/phase9-baseline.json`. `qa/tests.txt` remains the original scientific
183-test evidence referenced by the research claim index.
