# Market Making Under Adverse Selection

> **Reading edition** · [Documentation index](../README.md) · [Frozen source](../../research/README.md)
>
> GitHub-compatible notation and links; the scientific text and numerical values are unchanged.
>
> **Historical Phase 6 overview.** Status statements and test counts below describe that
> frozen stage, not the completed study. See the [current project overview](../../README.md)
> and [final findings](../results.md) for the published results.

A mathematical and Monte Carlo study of profitability, spread optimization
and information asymmetry.

**Research question:** How does informed trading affect market maker
profitability, and when can spread adjustment mitigate adverse selection?
The central mechanism studies how spread-sensitive execution
changes the composition of executed order flow.

**Current status: Phase 6 — prospective experimental design, frozen for review.**
Mandatory, reservation-value and one smooth sensitivity model are integrated
with the actual order book and exact ledger. Independent vectorized paths
agree on tested cases. Main research experiments remain future work.

The research-only matched-volume control separates expected volume and
selection effects. The [research protocol](../../research/docs/research-design.md) specifies
seven experiments, fresh development/evaluation seeds, precision budgets
and ten planned figures. Only the limited planning pilot and integration
checks have run; Phase 7 awaits approval.

**Model-implied findings:** wider spreads increase the informed share of
executions only when uninformed customers withdraw proportionally faster.
Under the reservation model, informed execution stops at its value threshold,
so composition is not globally increasing with spread. Profit per arrival
and profit per trade can favor different spreads.

Current validation: **173 passing tests**, preserving all 156 Phase 5 tests.
Phase 5 adds 19 enumeration cases
and 10 limited diagnostic cells. The sparse case has only 10 fills and
inconclusive conditional estimates. The earlier variance-precision shortfall
is retained; [uncertainty and corrections are reported explicitly](inventory-risk.md).

For execution probabilities $`p_U,p_I`$:

```math
f=(1-\alpha)p_U+\alpha p_I,\quad
\beta=\frac{\alpha p_I}{f},\quad
g=f(s-c-\beta\Delta).
```

Here beta is the informed share **among executions**, defined only when
f>0; g is expected net markout per arrival. At zero volume g=0, while
conditional profit and composition are undefined.

For mandatory one-unit execution with half-spread $`s`$, informed arrival
fraction $`\alpha`$, fixed price movement $`\Delta`$, and per-unit cost $`c`$:

```math
E[\pi]=s-\alpha\Delta-c,\qquad
\mathrm{Var}(\pi)=\Delta^2(1-\alpha^2).
```

These describe the next-price markout of a new trade, **not the variance
of a portfolio carrying inventory**. Mandatory execution cannot establish
a meaningful unconstrained optimal spread.

With zero initial inventory and the stated IID assumptions:

```math
\mathrm{Var}(Q_T)=T,\qquad
\mathrm{Var}(W_T-W_0)=
\Delta^2\left[T(1-\alpha^2)+\frac{T(T-1)}2\right].
```

Expected signed inventory can be zero while exposure grows. Unrestricted
inventory makes terminal wealth variance grow quadratically with horizon,
unlike the linear growth of cumulative markout variance. This is a
model-implied result, not evidence of real-world profitability.

## Read and reproduce

- [Research design, experiment matrix and pilot](../../research/docs/research-design.md)
- [H1–H9 hypothesis register](hypotheses.md)
- [Statistical methodology and sparse-execution rules](../../research/docs/statistical-methodology.md)
- [Matched-volume derivations](controlled-comparisons.md)

Verify the reviewed protocol snapshot:

```text
python -m market_making.research_protocol verify
```

Configurations are in `configs/phase6-*.json`; per-profile manifests and
source/evidence checksums are in `results/metadata/phase6-protocol/`.
Git history is unavailable in this project directory; the checksum snapshot
records provenance without inventing a commit. See the research design for
clean-copy pilot reproduction commands and amendment rules.

- [Step-by-step mathematical model](mathematical-model.md)
- [Proposed architecture and milestones](../../research/docs/architecture.md)
- [Stochastic process, trader information and validation](stochastic-process.md)
- [Order book: rules, examples, complexity and benchmarks](order-book.md)
- [Exact financial accounting](accounting.md)
- [Inventory risk and wealth-variance derivation](inventory-risk.md)
- [Integrated simulation and validation commands](simulation-engine.md)
- [Execution models and limited validation](execution-models.md)
- [Bayesian adverse selection](adverse-selection.md)
- [Spread optimization and its domain restrictions](spread-optimization.md)
- [Research log](../../research/docs/research-log.md)

Python 3.11+; Windows or Linux:

```text
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` in PowerShell, or
`source .venv/bin/activate` on Linux, then:

```text
python -m pip install -e ".[dev]"
python -m pytest -q
python -m market_making.validate_primitives --output results/metadata/phase2-validation.json
python -m market_making.benchmark_order_book --output results/metadata/phase3-benchmark.json
```

Phase 4 reproduction:

```text
python -m market_making.validate_accounting exact --output results/metadata/phase4-exact.json
python -m market_making.validate_accounting pilot --output results/metadata/phase4-pilot.json
python -m market_making.validate_accounting diagnostics --pilot results/metadata/phase4-pilot.json --output results/metadata/phase4-diagnostics.json
python -m market_making.validate_accounting benchmark --output results/metadata/phase4-performance.json
```

Phase 5 reproduction:

```text
python -m market_making.validate_execution enumeration --output results/metadata/phase5-enumeration.json
python -m market_making.validate_execution analysis --output results/metadata/phase5-analysis.json
python -m market_making.validate_execution diagnostics --output results/metadata/phase5-diagnostics.json
```

The package contains closed-form predictions and a separate exact
finite-outcome calculation. Tests check their agreement, rational
enumeration, numerical examples, degeneracies and parameter validation.
NumPy supplies four separate random streams: price, trader selection,
uninformed direction and execution decisions. Immutable primitive
tapes support replay and future common-random-number comparisons.

The Phase 2 diagnostic saves observed primitive frequencies and
prespecified probability-based tolerances. It is an implementation check,
not a profitability result. See the [saved validation record](../../research/results/metadata/phase2-validation.json).

The book uses sorted price lists, FIFO ordered dictionaries and an ID index.
It receives no future-price information or trader labels. Execution records
are immutable; invalid requests leave the book unchanged. Price conversion
rejects off-tick quotes, while costs remain separate currency amounts.
See [benchmark and matching-example outputs](../../research/results/metadata/phase3-benchmark.json).
These local timings are not exchange-capacity claims.

## Scope and limitations

Synthetic model only; no live trading, broker connection or external market
data. Perfect foresight, exogenous prices and IID arrivals are deliberate
simplifications. Mandatory execution remains the control. The smooth
execution model is reduced-form and can permit informed trades with negative
informational advantage. Agreement with formulas validates implementation
under assumptions, not realism.

The integrated baseline assumes one-unit mandatory execution, no inventory
limits and terminal reference marking, not liquidation. Accounting uses
0.001 currency units by default so 0.005 fees remain exact. Current
replication-level intervals are implementation diagnostics, not a final
strategy evaluation.

Current spread optimization exhaustively evaluates a specified finite quote
grid; it is not a claim of an executable unrestricted continuous optimum.
Later phases will add main research experiments, figures and a report.
Literature references will be verified before inclusion in the research
report. No adaptive strategy is implemented.
