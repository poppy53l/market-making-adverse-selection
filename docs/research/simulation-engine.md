# Phase 4 integrated baseline

> **Reading edition** · [Documentation index](../README.md) · [Frozen source](../../research/docs/simulation-engine.md)
>
> GitHub-compatible notation and links; the scientific text and numerical values are unchanged.

## Architecture and information boundary

```text
immutable primitive tape (research runner only)
       |
       +--> MarketReplay.observe --> public exact QuoteObservation
       |                                  |
       |                         FixedSpreadMarketMaker
       |                                  |
       |                       cancel both old quotes; commit bid/ask
       |                                  |
       +--> release customer --> actual OrderBook.submit
       |                                  |
       |                       immutable Execution notification
       |                                  |
       |                         exact cash/inventory Ledger
       |                                  |
       +--> reveal reference --> markouts, revaluation, wealth, identity checks
```

The maker receives only step number and public reference units. Its
constructor receives half-spread and exchange tick units, not alpha, price
process config, hidden labels, random generators or a tape. It can access
the dedicated book to cancel/commit quotes, but that book has no hidden
market inputs. Python introspection is not treated as a security sandbox.

The integration function cannot release the customer until quote commitment
returns successfully. It requires one actual fill against the maker per
arrival, distinct maker/customer participant IDs, no expiry, and one
execution notification. Both old quotes are cancelled before either new
quote is submitted. The dedicated baseline book must then be empty:
unexpected external resting orders cause failure rather than changing the
mandatory-execution model. Terminal leftover quotes are cancelled.

Actual execution records drive the ledger before `MarketReplay.reveal`.
The maker's notification counter does not calculate financial state.
The integration does not implement inventory limits or skew.

## Configuration and grid compatibility

Defaults: reference 100, movement 0.1, alpha 0.3, half-spread 0.05,
cost 0.005, exchange tick 0.01, accounting unit 0.001, initial cash/inventory
zero. The initial reference ± half-spread must be positive exchange ticks.
Movement must be a whole number of ticks so subsequent quotes remain valid.
A reference of 100.005 with half-spread 0.005 is allowed: quotes are
100.00 and 100.01. A reference of 100 with that half-spread is rejected.

Zero spread remains valid for Phase 1 analytical functions, but is rejected
by the integrated two-sided resting-book baseline. Zero movement is allowed.
Nonzero initial inventory/cash are supported by the ledger and simulators;
the headline variance derivation uses zero inventory, with its extension
explicitly documented.

## Independent vectorized implementation

`run_vectorized` uses the same primitive tape but no order-book, maker or
ledger operations. It calculates:

```math
\begin{aligned}
D &= \Delta\epsilon,\quad X=\mathrm{where}(I,\epsilon,U),\\
M_{t+1} &= M_0+\mathrm{cumsum}(D)_t,\\
P_t &= M_t+X_ts,\\
Q_{t+1} &= Q_0-\mathrm{cumsum}(X)_t,\\
C_{t+1} &= C_0+\mathrm{cumsum}(X_tP_t-c)_t,\\
W_t &= C_t+Q_tM_t.
\end{aligned}
```

It computes markouts, revaluation and drawdown independently with array
operations. It shares validated configuration, result containers and
metric packaging, not execution/accounting logic or theoretical expected
profits. All monetary path arrays are integer units, allowing **exact**
comparison to the event engine rather than loose floating tolerances.

Equivalence relies on the dedicated single-maker book, exact symmetric
quotes, one-unit mandatory customer orders, no external resting liquidity,
no inventory constraints, no quote latency and no intervening trades.
General order-book behavior, optional execution, skew or impact cannot be
silently vectorized using these formulas.

## Outputs and memory

Both functions return `SimulationResult(summary, trace)`. Summary monetary
fields are integer `accounting_unit` amounts. Detailed mode additionally
returns reference, cash, inventory, wealth and drawdown arrays including
time zero, plus per-step customer sign, execution price, spread, adverse
component, positive cost, markout, cumulative markout and revaluation.

Summary mode omits retained per-step outputs. Event simulation still uses
O(T) book history and deduplication IDs within a single run, as declared
in Phase 3. Each replication constructs new book, maker and ledger instances,
so histories do not accumulate across replications. The vector implementation
uses O(T) temporary arrays even in summary mode. Diagnostic replications are
processed one at a time; large R-by-T path matrices are never retained.
This is bounded replication batching, not a fully vectorized replication axis.

No persistent global random state or global simulation history is used.
The original SeedSequence stream architecture remains unchanged.

## Exact enumeration and stochastic diagnostics

See `inventory-risk.md` for derivations and the prespecified validation
plan. `exact_validation.py` forms the six primitive branches with rational
probabilities and enumerates path products. It computes cash, positions,
wealth and newly traded unit values directly using `Fraction`, preserving
the dependence between customer signs and movement directions.

Horizon 1–4 results at alpha 0, 0.3, 0.45, 0.8 and 1 are saved in
`phase4-exact.json`. Every positive-probability path is also run through
both simulation engines with full trace comparison. Exact enumeration is
independent of Monte Carlo sampling; it is not external replication.

The diagnostic starting reference is 200 instead of 100, making even the
all-down $`T=1000`$ path quote-feasible. Translation leaves P&L predictions
unchanged. The pilot and diagnostic seeds were fixed before results.
Main research experiments, spread selection and adaptive quoting remain
out of scope.

## Reproduction

From the activated project environment:

```text
python -m pytest -q
python -m market_making.validate_accounting exact --output results/metadata/phase4-exact.json
python -m market_making.validate_accounting pilot --output results/metadata/phase4-pilot.json
python -m market_making.validate_accounting diagnostics --pilot results/metadata/phase4-pilot.json --output results/metadata/phase4-diagnostics.json
python -m market_making.validate_accounting benchmark --output results/metadata/phase4-performance.json
```

The diagnostic stage reads the pilot-selected replication count. Overwriting
artifacts changes timestamps/runtime, not fixed-seed path values in the
recorded environment.

Benchmarking uses identical tapes of 1,000 and 10,000 events, three timed
repetitions per engine, summary mode and separate tracemalloc runs excluding
prebuilt tapes. Full detailed traces are compared outside timing. Starting
reference 2000 avoids invalid prices on all benchmark paths. Runtime,
throughput, generation time and memory are saved, not inferred from asymptotic
complexity. Tracemalloc peak is not total process RSS.

## Executed engine comparison and performance

Every reported monetary/inventory trace comparison is **exact in integer
units**. There was no event/vector disagreement in the 5,032 enumerated
paths, adversarial/replay tests, or benchmark tapes.

On the local Windows/Python 3.12.10 environment, three summary-mode
timed repetitions gave:

| Engine | Events | Median seconds | Runtime range | Events/second | Peak traced bytes |
|---|---:|---:|---:|---:|---:|
| Event-driven | 1,000 | 0.2063 | 0.1975–0.2073 | 4,848 | 1,118,123 |
| Vectorized | 1,000 | 0.00147 | 0.00145–0.00162 | 678,196 | 157,960 |
| Event-driven | 10,000 | 1.9829 | 1.9382–2.0853 | 5,043 | 10,341,860 |
| Vectorized | 10,000 | 0.00850 | 0.00748–0.00881 | 1,177,094 | 1,535,011 |

Source: `phase4-performance.json`. The event engine includes actual quote
cancellation/commitment, matching, integer-ledger checks, public-price
conversion and retained order history. The vector engine omits those
general exchange operations under the proven baseline-specific equivalence.
The timing difference does not imply a general matching engine can be
replaced by these baseline arrays. No low-level optimization was introduced.

## Financial self-audit

| Risk examined | Verification |
|---|---|
| Customer/maker sign reversal | Buy/sell mirror examples and exact rational paths |
| Wrong execution price | Real-book resting fills compared to independent realized-price arrays |
| Look-ahead at quote time | Minimal public observation; failed commitment test prevents order release |
| Self-trades and stale quotes | Cancel both before commitment; empty dedicated book; distinct participants; ledger rejects self-trade |
| Duplicate executions or fees | Trade-ID deduplication; quantity-aware fee tests; no fee on no-fill steps |
| Double-counted spread or position | Separately derived execution terms and direct cash-plus-position wealth |
| Wrong inventory for revaluation | Snapshot before any fills; multi-fill and existing-inventory tests |
| Floating ledger drift | Integer accounting and full-array equality; no repeated float currency sums |
| Hidden liquidation | Separate cash, position value and terminal marked wealth |
| Invalid variance independence | Conditional covariance and martingale-difference derivation; exact enumeration |
| Misleading uncertainty | Constant-vector reporting bug corrected; original retained; 95% exclusions and precision shortfall disclosed |
| Replication memory growth | New objects each run, summary output, one replication at a time; per-run O(T) storage disclosed |

The reporting correction affected diagnostic summary intervals, not cash
flows, inventory, exact enumeration, engine equivalence or benchmark paths.
Corrected diagnostics were rerun with identical seeds/counts; all
inventory/wealth moment records were unchanged. Full test results and
correction chronology are recorded in the research log.

This is AI-assisted self-review, not independent scientific replication.
No unresolved critical or major financial accounting discrepancy was found.

## Phase 5 optional willingness integration

Both entry points now accept an optional `execution=` model. The default
continues to reproduce this document's mandatory baseline. At quote time,
the maker still sees no alpha, trader label, execution model or hidden draw.

After commitment and potential customer-direction release, the researcher
runner uses the reserved execution uniform to decide willingness. It submits
exactly one market order if willing, none otherwise. The book never samples
another execution probability. Execution notifications/bookkeeping remain
before price revelation; the ledger always marks the new reference even
when no order was submitted.

The vector engine independently forms F from type/spread probabilities,
then uses executed sign FX instead of X for cash and inventory. Its
revaluation still uses pre-trade inventory times **every** price increment.
Details, public/research result separation and no-fill sentinels are in
`execution-models.md`.

The Phase 4 timings above are historical measurements of that implementation
and workload, not updated Phase 5 performance claims. Earlier artifacts
remain intact. Generalized optional-execution risk requires fixed spread,
IID symmetric willingness and the dedicated available quote; future adaptive
or inventory-limited strategies require new derivations.
