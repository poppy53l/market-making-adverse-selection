# Proposed architecture and incremental plan

## Implemented through Phase 6

- `src/market_making/analytical.py`: parameter validation, closed forms,
  exact primitive outcomes and probability-weighted moments.
- `tests/test_analytical.py`: independent numerical expectations, exact
  rational checks, boundaries and invalid parameters.
- `docs/mathematical-model.md`: derivations, assumptions, accounting and
  limitations.
- `docs/research-log.md`: decision history and milestone status.
- `config.py`: finite market parameters and primitive input validation.
- `randomness.py`: four named PCG64 streams, replication addressing and
  immutable primitive events for deterministic replay/common random numbers.
- `price_process.py`: additive price paths from integer displacement.
- `traders.py`: informed/uninformed information-specific decision methods.
- `market_events.py`: staged public observations, customer requests and
  price revelation; no matching, fills, inventory or strategy.
- `validate_primitives.py`: reproducible distribution diagnostic CLI.
- `tests/test_market_primitives.py`, `tests/test_reproducibility.py`,
  `tests/test_stochastic_validation.py`: deterministic contracts and
  prespecified statistical checks.
- `docs/stochastic-process.md`: probability derivations, timeline,
  precision, random stream design and validation method.
- `results/metadata/phase2-validation.json`: executed diagnostic results.
- `orders.py`: immutable requests, lifecycle snapshots, execution records,
  enums and exact decimal-to-tick conversion.
- `order_book.py`: sorted-price/FIFO matching, cancellation, replacement,
  depth snapshots and optional structural invariants.
- `benchmark_order_book.py`: deterministic workload timing, separate memory
  measurement and actual A–F example output.
- `tests/reference_book.py`: independent list-based matching oracle.
- `tests/test_order_book.py`, `tests/test_order_book_differential.py`:
  exchange semantics and randomized reference comparisons.
- `docs/order-book.md`: policies, architecture, complexity and review.
- `results/metadata/phase3-benchmark.json`: measured runtimes, memory
  allocations, environment metadata and example executions.
- `simulation_config.py`: exact currency grid, quote compatibility and
  vector integer-capacity checks.
- `market_maker.py`: public-observation fixed-spread quote commitment.
- `accounting.py`: quantity-aware integer cash/inventory ledger and independent
  execution-derived P&L decomposition.
- `risk_analytical.py`: terminal inventory distribution and wealth moments.
- `simulation.py`: actual-book integrated baseline, step identity checks,
  optional detailed traces.
- `monte_carlo.py`: independently calculated vectorized realized baseline paths.
- `metrics.py`: path and replication risk metrics with labelled units.
- `exact_validation.py`: rational short-horizon path enumeration.
- `validate_accounting.py`: exact/pilot/diagnostic/performance CLI stages.
- `tests/test_accounting.py`, `tests/test_integrated_simulation.py`,
  `tests/test_risk_metrics.py`: financial identities, engine equivalence,
  information ordering, risk/statistical calculations and exact enumeration.
- `docs/accounting.md`, `docs/inventory-risk.md`, `docs/simulation-engine.md`:
  accounting conventions, mathematical derivations and integration methodology.
- `results/metadata/phase4-*.json`: generated exact, pilot, diagnostic and
  performance records; superseded diagnostic file explicitly retained.
- `execution.py`: three customer willingness models using the existing
  execution uniform; no matching-engine probability sampling.
- `execution_analytical.py`: independent high-precision execution, selection,
  profitability, derivative, break-even and risk predictions.
- `execution_enumeration.py`: independent optional-fill path accounting with
  rational or high-precision numerical probability masses.
- `spread_grid.py`: complete feasible-grid optimization and independently
  constructed bounded continuous reservation candidates.
- `validate_execution.py`: limited enumeration, deterministic worked examples
  and prespecified replication diagnostics.
- `tests/test_execution_models.py`: execution economics, numerical boundaries,
  conditional estimands and independent-engine equivalence.
- `docs/execution-models.md`, `docs/adverse-selection.md`,
  `docs/spread-optimization.md`: Phase 5 model assumptions and analysis.
- `results/metadata/phase5-*.json`: generated Phase 5 evidence and archived
  pre-final-audit records.
- `execution.py`: adds `MatchedVolumeExecution`, fixed-cell researcher
  calibration with explicit stale-calibration rejection.
- `controlled.py`: calibration, volume/selection attribution and analytical
  shared-uniform markout covariance; never passed to the maker.
- `research_statistics.py`: paired replication means, variance influence
  SEs, Wilson/conditional bounded intervals and root-grid classification.
- `research_protocol.py`: five expanded configuration profiles, seed/domain
  validation, manifests, workload accounting and checksum freeze/verification.
- `phase6_pilot.py`: restricted planning/integration runner; independent
  vectorized and event-engine checks, retained summary archives.
- `precision_plan.py`: analytical precision budgets and horizon-stratified
  runtime extrapolation, no final simulations.
- `tests/test_research_protocol.py`: exact attribution, marginal inventory,
  wealth risk, pairing, sparse statistics, configuration and provenance tests.
- `docs/{research-design,hypotheses,statistical-methodology,controlled-comparisons}.md`:
  prospective protocol and scientific classification of evidence.
- `configs/phase6-*.json`, `results/metadata/phase6-*`: planned configurations,
  limited measured evidence and frozen review snapshot.

## Planned final structure

Remaining components are added only when implemented:

| Component | Responsibility |
|---|---|
| `price_process.py`, `traders.py` extensions | Optional alternative processes and imperfect information |
| `strategies.py` (if needed) | Inventory constraints and optional adaptive rules |
| `monte_carlo.py` extensions | Main-experiment sweep orchestration |
| `metrics.py` extensions, `plotting.py` | Further uncertainty analysis and figures from saved results |
| `experiments/` | Runnable experiment entry points, including `run_all` |
| `results/{figures,tables,metadata}/` | Generated outputs and provenance |
| `docs/{methodology,limitations}.md` | Execution details and threats to validity |
| `report/` | Report source and rendered research report |

Dependencies now include NumPy for random streams and arrays, plus pytest
for tests. Add Matplotlib for figures and SciPy only if needed for
well-defined numerical/statistical procedures. No redundant modules or
empty directories are created in advance.

Analytical functions do not generate simulation results. The independent
vectorized and order-book engines agree on tested predetermined event
sequences; each computes realized cash/positions rather than substituting
the analytical expected return.

Phase 1 uses real-valued currency amounts in formulas. Phase 3 strictly
rejects off-tick exchange quotes; reference mids and costs remain separate
currency values. Phase 4 preserves sub-tick fees in an exact integer ledger.
No quote-rounding policy is silently inferred from analytical formulas.

## Milestones

1. Mathematical foundation and exact tests — complete; user approved continuation.
2. Seeded market primitives, timeline and information boundaries — complete;
   user approved continuation.
3. Matching engine and order invariants — complete; user approved continuation.
4. Accounting, replay, event-driven/vectorized agreement — complete;
   user approved continuation.
5. Execution selection mathematics and implementation — complete;
   user approved continuation.
6. Research design, matched-volume controls, statistical planning and
   limited pilot — frozen for user review.
7. Final experiments and figures — pending protocol approval. Final report
   and external reproduction remain later deliverables; no adaptive strategy
   is authorized by the Phase 6 protocol.

The 5–7 day schedule is a development target, not a claim of elapsed work.
User review and knowledge checks occur before proceeding from each phase.
Public release, licensing and remote creation are separate decisions;
the private learning guide will remain outside the public repository.
