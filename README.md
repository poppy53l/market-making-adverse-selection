# Market Making Under Adverse Selection: Disentangling Execution Volume, Information Asymmetry and Inventory Risk

Independent undergraduate research on how trade volume, informed execution
and inventory exposure affect a market maker’s profitability.

[Research report (PDF)](report/market-making-adverse-selection.pdf) ·
[Analytical revision](docs/analytical-revision.md) ·
[Reproduce](docs/reproducibility.md) · [Documentation](docs/README.md)

## What changes when customers choose whether to trade?

A profitable arrival population can generate unprofitable executions when
informed customers trade more readily than uninformed customers. Matching
execution volume isolates that selection effect, but the percentage attributed
to it depends on the counterfactual order.

**The central two-thirds result is an analytical identity.** While all informed
arrivals execute, the volume-first signed selection allocation equals
the informed arrival fraction divided by the mandatory break-even fraction:

```math
\frac{S_1}{C-A}=\frac{\alpha\Delta}{s-c}=\frac{\alpha}{\alpha^\star},
\qquad \alpha^\star=\frac{s-c}{\Delta}.
```

This requires a nonzero total change, positive movement magnitude and nonzero
net spread. At the central parameters, it is exactly **0.30 / 0.45 = 2/3**.
The relationship is model-specific, not a universal causal attribution.

![Analytical comparison of attribution orders](report/figures/attribution-paths.png)

*Post-study analytical calculations; signed changes in currency per potential
arrival. The total is invariant. The reversed path uses a hypothetical state
that is generally infeasible with the original arrival population.*

## Principal mathematical findings

| Analytical allocation | Volume | Selection | Total | Signed selection / total |
|---|---:|---:|---:|---:|
| Volume first | −0.006637266 | −0.013274532 | −0.019911798 | 66.6667% |
| Selection first | +0.003898355 | −0.023810153 | −0.019911798 | 119.5781% |
| Shapley | −0.001369455 | −0.018542342 | −0.019911798 | 93.1224% |

Values are generated from the [full-precision analytical output](qa/analytical-v1.1.0.json).
They are not new Monte Carlo observations.

- **Attribution order matters.** Reducing volume hurts a profitable mix but helps
  once conditional execution profitability is negative. The exact interaction is
  $`I=-\Delta(f-1)(\beta-\alpha)`$.
- **Shapley is symmetric, not uniquely causal.** It averages both orders and
  assigns half their interaction to each factor. The original matched-volume
  control remains the primary experimentally grounded comparison.
- **Threshold optimization is assumption-dependent.** The central reservation
  optimum $`s=\Delta=0.10`$ follows from the informed participation cutoff and
  sufficient derivative conditions. Other configurations optimize elsewhere.
- **Volume is not wealth risk.** Equal fill probability matches the marginal
  inventory law under IID sign symmetry, but not the terminal wealth distribution.

Undefined ratios remain undefined, including zero total change. Reverse-order
and Shapley allocations also require positive execution probability.
Contributions can have opposing signs and exceed 100% of the total change.

## Model and original experiments

The maker quotes a fixed half-spread $`s`$ around an exogenous reference price.
An informed fraction $`\alpha`$ knows the next price sign; its fixed magnitude
is $`\Delta`$. Execution costs are $`c`$. Type-specific execution probabilities
are $`p_U,p_I`$, unconditional fill probability is $`f`$, and informed
execution share is $`\beta`$:

```math
f=(1-\alpha)p_U+\alpha p_I,\qquad
\beta=\frac{\alpha p_I}{f},\qquad
g=f(s-c-\beta\Delta).
```

Conditional quantities require $`f>0`$. Unconditional profit remains defined
as $`g=f(s-c)-\alpha p_I\Delta`$ at zero execution.

Original experiments assess exact accounting, event-driven/vectorized consistency,
paired attribution uncertainty, finite-sample spread selection, held-out performance,
inventory risk and execution-model sensitivity. They validate behavior within
the synthetic model; they are not observations from financial markets.

The original empirical selection ratio was approximately **66.62%**, compared
with the exact theoretical two-thirds under the original order. Development
and held-out evaluation remain separate; no spread choice has been retuned.
All original interval exclusions and unsuccessful precision targets are retained.

[Original findings](docs/results.md) ·
[Statistical diagnostics](docs/statistical-diagnostics.md) ·
[Original claim index](qa/claims.json) ·
[Model derivation](docs/research/mathematical-model.md)

## Reproduce

Python **3.11–3.13**; CI covers Ubuntu, Windows and macOS.

```bash
python -m pip install -e ".[research,dev,publication]"
python -m pytest -q
python tools/reproduce.py verify
python tools/claims.py
python tools/revision_analysis.py --check
python tools/revision_analysis.py --figures
python tools/build_report.py
```

The report build requires [Tectonic](https://tectonic-typesetting.github.io/).
See [installation and reproduction instructions](docs/reproducibility.md).
The new calculations are deterministic; they do not rerun the original
178.48 million arm-arrivals.

The original price-time-priority book, exact integer ledger, simulation engines,
protocol, configurations, seeds and all **707 frozen research files** are
preserved. New analysis is isolated in `src/market_making_revision/`.
The original **197 tests** are retained alongside the new analytical tests.
Publication and [CI verification](https://github.com/poppy53l/market-making-adverse-selection/actions/workflows/tests.yml)
include historical integrity checks.

## Scope and provenance

**Version 1.1.0 adds post-study analytical extensions**, not preregistered
findings or new market evidence. Assumptions include IID arrivals, perfect
informed foresight, deterministic movement magnitude, reduced-form participation
and unrestricted inventory. No adaptive strategy, reinforcement learning,
live trading or empirical calibration is implemented.

Frozen Markdown originals retain historical formatting for checksum verification.
The [documentation index](docs/README.md) directs readers to compatible reading
editions; their scientific bodies are checked against the originals.

**Hamza Berrahou El Badmoussi** — Telematics Engineering Student,
Universidad Politécnica de Cartagena (UPCT), Spain.
Independent undergraduate research, developed with AI assistance; no
institutional endorsement or peer-review claim.

[Citation metadata](CITATION.cff) · [Verified references](report/references.bib) ·
[Release notes](CHANGELOG.md) ·
[Latest release](https://github.com/poppy53l/market-making-adverse-selection/releases/latest)

## License

Original software and visualization scripts: [MIT](LICENSE).
Original report, research exposition and scientific figures:
[CC BY 4.0](LICENSE-RESEARCH.md).
Third-party material retains its terms. Numerical datasets receive no additional
dataset/database-rights grant; see [licensing scope](docs/licensing.md).

Copyright © 2026 Hamza Berrahou El Badmoussi.
