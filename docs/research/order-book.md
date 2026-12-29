# Phase 3 — deterministic limit order book

> **Reading edition** · [Documentation index](../README.md) · [Frozen source](../../research/docs/order-book.md)
>
> GitHub-compatible notation and links; the scientific text and numerical values are unchanged.

## Scope and pre-implementation review

Phases 1 and 2 have consistent sign conventions, analytical markout
predictions, price increments and staged information release. No change
to their mathematics, random streams or existing 122 tests is required.
The book imports only exchange representations, never model parameters,
future prices, trader labels, random streams or analytical profitability.

The book matches orders. It does not update cash, inventory, reference
prices, fees or trader beliefs. These are separate integration concerns.

## Data structure choice

Options considered:

- A single list is easy to audit but scanning/sorting for every match is
  expensive. It is used in the independent test reference.
- A deque per price gives convenient FIFO but removing an arbitrary
  cancelled ID requires scanning or tombstones.
- Heaps find best prices efficiently, but cancelled empty levels need
  stale-entry management or indexed-heap machinery.
- Sorted price lists plus ordered mappings give a transparent trade-off:
  direct best prices, direct cancellation within a level, and linear
  price-list shifting when a level appears/disappears.

Selected structure:

```text
validated immutable OrderRequest
             |
             v
        OrderBook.submit
             |
    opposite best price <---- sorted ascending price lists
             |
    first resting ID <------- price -> OrderedDict[order_id, None]
             |
    immutable order state <-- order_id -> latest Order snapshot
             |
    resting-price execution -> immutable Execution tuple
             |
    residual limit rests / residual market expires
```

An ordered dictionary provides FIFO insertion and direct ID removal.
Both side lists are ascending: best bid is the final buy price and best
ask is the first sell price. No lazy deletion or stale entries exist.
Empty levels are removed immediately.

## Matching rules and lifecycle

- Buy limits consume asks at or below their limit; sell limits consume bids
  at or above their limit. Equality is marketable.
- Market orders consume the best available contra liquidity without a
  price bound. All executions use the **resting** price.
- Better prices take priority over arrival; equal prices use FIFO.
- Each fill uses the smaller remaining quantity. A remaining limit rests;
  a remaining market order expires and never rests.
- Requests have positive integer quantities, explicit `Side`/`OrderType`
  enums, nonblank IDs and, for limits, positive integer tick prices.
- Order IDs cannot be reused, even after terminal status. Arrival sequence
  numbers count accepted submissions; trade sequence numbers count fills.
  Trade IDs (`T1`, `T2`, …) are unique within a book, not globally.
- Status is `open`, `partially_filled`, `filled`, `cancelled` or `expired`.
  An expired market order may have a positive filled quantity.
- Every historical order satisfies
  `original = remaining + filled + cancelled + expired`.
  Terminal orders have zero remaining quantity.
- A cancellation retires the active remainder. Cancelling an unknown or
  terminal order raises `OrderError`.
- Replacement validates the new request **before** cancelling the old
  remainder. It requires a new ID, the same owner and side, and limit type.
  New quantity means new outstanding quantity, not original total quantity.
  **Every replacement loses priority**, including size reductions at the
  same price. A changed price can execute immediately.
- Rejections raise `OrderError`, leave the book unchanged and do not consume
  sequences or reserve IDs. No rejected order is accepted into book history.
  A future runner can retain its rejected request and exception as an audit.
- Self-trades are allowed: buyer and seller identifiers may be equal.
  There is no self-trade prevention, hidden cancellation rule or owner
  authorization layer. Future market-maker/customer IDs should be distinct.

`OrderRequest`, `Order`, `Execution`, `Submission` and `DepthLevel` are
frozen, slotted dataclasses. Later fills replace the internal order snapshot,
not any previously returned snapshot. Execution tuples are immutable.

## Prices, ticks and reference values

Default tick size is 0.01 currency units. The book accepts integer ticks;
it contains no floating-point price arithmetic.

`price_to_ticks` interprets decimal text (including `str(float)`), computes
an exact rational ratio, and rejects prices not exactly divisible by the
tick size. It does not round or use a hidden tolerance. Decimal strings or
`Decimal` inputs are recommended. For example, 100.01 maps to 10001 ticks,
whereas 100.005 is rejected at a 0.01 tick.
Floating arithmetic such as `0.1 + 0.2` can produce off-tick text and is
deliberately rejected rather than silently altered.

`ticks_to_price` returns a `Decimal`, using adequate local precision even
when the caller's Decimal precision is small. Invalid, nonpositive,
nonfinite and boolean inputs are rejected.

The reference mid-price is **not** necessarily a valid exchange quote.
For bids/asks of 100.00/100.01, the full spread is 0.01, the implied
mid is 100.005 and half-spread is 0.005. Such a book is valid because both
quotes are whole ticks. A future strategy using reference mid plus/minus a
half-spread must either choose grid-compatible quotes or explicitly specify
rounding. This engine does not make that strategy decision.

Costs such as 0.005 are currency amounts, not exchange prices, and must
remain representable separately in the future accounting engine. They
never pass through `price_to_ticks`. No transaction cost is rounded here.

Phase 2 may produce nonpositive reference prices. The book itself has no
reference price and continues to reject all nonpositive order prices.
For future integration, the baseline policy will be to stop the affected
run explicitly when the reference becomes nonpositive; never floor the
reference or silently discard invalid quotes. This is a declared integration
policy, **not an implemented modification of Phase 2**. Such stops must be
reported rather than counted as complete research replications.

## Complexity

Let $`L`$ be active price levels, $`A`$ active orders, $`N`$ retained
historical orders, $`F`$ fills for an incoming order, and $`K`$ emptied levels.
Dictionary bounds below are expected average-case, not adversarial worst-case.

| Operation | Cost with automatic full checks disabled |
|---|---|
| Rest at existing level | Expected O(1) |
| Rest at new level | O(log L) search + O(L) list shifting |
| Cancel, level remains occupied | Expected O(1) |
| Cancel final order at level | O(log L) search + O(L) list shifting |
| Best bid / ask / spread | O(1) |
| Match incoming order | Expected O(F + K L); residual new level adds O(L) |
| Replace | Cancellation + matching/insertion costs |
| Full depth snapshot | Expected O(A + L), quantities summed on request |
| Historical order snapshot tuple | O(N) |
| Full structural invariants | Expected O(N + L) time and O(N + L) temporary space |

Integer/dictionary operations assume ordinary bounded-size practical keys;
arbitrarily large Python integers and pathological hashes are not constant
cost. String-key hash tables have expected constant access, not guaranteed
constant worst-case access. Price-list shifts are worst-case linear; no
amortized-logarithmic level insertion/removal claim is made.

Book storage is O(N + A + L). All accepted order records are deliberately
retained for lifecycle inspection and lifetime ID uniqueness. History grows
with submissions, including filled/cancelled orders; this is **not** stale
active-book storage. Execution records are returned, not accumulated by the
book. Resetting the book between runs releases its history. Large persistent
sessions would need an explicit archival/ID-retention design.

Automatic invariant checks can be enabled with
`OrderBook(check_invariants=True)`. They scan historical state and therefore
make long runs substantially slower. Request validation is never disabled.
Use `assert_invariants()` explicitly after a timed workload.
Structural invariants do not reconstruct every historical execution;
priority and resting execution prices are additionally checked by examples
and an independent reference engine.

## Required examples and expected arithmetic

The benchmark CLI writes **actual** executions, final order snapshots and
VWAPs for A–F and their sell-aggressor mirrors into its JSON artifact.

| Case | Buy-aggressor result | Sell-aggressor mirror |
|---|---|---|
| A: FIFO | A 5, B 1; B remainder 2 | Same quantities at bid 100.00 |
| B: levels | A 3 @100.00; B 4 @100.01; C 1 @100.02; C remainder 4 | Prices 100.00, 99.99, 99.98 |
| C: limit | 4 @100.00, 4 buy units rest @100.01; ask @100.02 untouched | 4 @100.00, 4 sell units rest @99.99; bid @99.98 untouched |
| D: cancel | Cancelled A never executes; incoming market expires | Same |
| E: shortfall | Fill 2, expire 3, zero resting market remainder | Same |
| F: improvement | Limit 100.10 executes at resting 100.00 | Limit 99.90 executes at resting 100.00 |

For B, VWAP is
$`(3(100.00)+4(100.01)+1(100.02))/8=100.0075`$.
The sell mirror gives 99.9925. VWAP may be off-tick even though every
individual execution price is on-tick.

## Differential validation and critical review

`tests/reference_book.py` scans a plain list of historical dictionaries,
collects eligible active orders and sorts them afresh by price/arrival.
It shares request representations, **not matching, filling or cancellation
logic**, with production code.

Three fixed test seeds (20261220, 20261221, 20261222) each generate 1,000
mixed submissions, markets, cancellations and replacements, with small
repeated price ranges and varied quantities. After every operation tests
compare full execution sequences, prices/quantities/participants, complete
order histories including cancelled/expired quantities, both best prices,
and aggregated depth. Production invariants also run after each operation.
The sequence is replayed without RNG to verify deterministic final state.
On any discrepancy the failing prefix is written as JSON to pytest's
reported temporary directory; copy that artifact before temporary cleanup.

Other tests target priority loss on replacement, invalid replacement
atomicity, fully filled/cancelled ID reuse, old snapshot immutability,
strict decimal conversion at low precision and identical behavior with
debug checks on/off. This is a self-review using an independently written
test implementation, not independent scientific replication.

## Benchmark methodology

Run from the project directory:

```text
python -m market_making.benchmark_order_book --output results/metadata/phase3-benchmark.json
```

Default sizes are 1,000, 10,000 and 100,000 operations; three repetitions
per size, for two offered price ranges (10 and 1,000 levels per side).
Each deterministic block contains four resting submissions, a cancellation,
a replacement, two market orders and two marketable limits. No random seed
is needed for this fixed workload. Event generation is timed separately.
One untimed 100-operation warm-up precedes measurement.

Each repetition creates a fresh book. Garbage collection runs before timing;
normal collection stays enabled during timing. Invariants run outside the
timed region. Report median, min/max and every individual runtime. A
separate `tracemalloc` pass reports current and peak traced allocations
excluding prebuilt requests. This is neither total process memory nor RSS.
Final active orders/levels and retained history counts disclose the actual
book size; offered ranges are not claims about simultaneous depth.

The JSON records interpreter, OS, CPU identification, logical CPU count,
timestamps and an optional supplied hardware label. Results are local
throughput measurements, not exchange-latency, production-capacity or
cross-machine claims. No strategy, accounting or network work is included.

### Executed local results (2026-12-20)

Python 3.12.10, Windows 11, Intel Core Ultra 5 125H (14 cores,
18 logical processors), three timed repetitions:

| Operations | Offered levels/side | Median seconds | Min–max seconds | Ops/second | Peak traced MiB |
|---:|---:|---:|---:|---:|---:|
| 1,000 | 10 | 0.0157 | 0.0152–0.0179 | 63,701 | 0.13 |
| 10,000 | 10 | 0.1746 | 0.1713–0.1752 | 57,262 | 1.30 |
| 100,000 | 10 | 1.7713 | 1.7358–1.7919 | 56,456 | 16.11 |
| 1,000 | 1,000 | 0.0170 | 0.0120–0.0179 | 58,912 | 0.14 |
| 10,000 | 1,000 | 0.1572 | 0.1348–0.1731 | 63,623 | 1.42 |
| 100,000 | 1,000 | 1.6118 | 1.5920–1.6949 | 62,044 | 16.42 |

Source: `results/metadata/phase3-benchmark.json`, `measurements`.
At 100,000 operations both workloads retain 90,000 order records and
8,572 active orders. The final active level counts are 5 and 429 respectively.
Memory growth reflects deliberately retained order history as well as
active liquidity. This workload does not stress worst-case distinct-level
insertion. Small timing differences and the faster wide-range run do not
establish that a larger book is inherently faster: interpreter warm-up,
workload fill patterns and machine scheduling can contribute.

### Final skeptical self-review

| Risk examined | Evidence / outcome |
|---|---|
| Wrong price/FIFO priority or execution price | Both-side examples and per-operation differential execution comparisons pass |
| Stale cancellations / filled order reuse | Immediate removal, lifecycle rejection tests and reference histories agree |
| Duplicate identifiers | Lifetime history rejection; invalid calls do not consume sequences |
| Quantity loss / overfill / partial-fill errors | Per-order conservation checks and independent full-state comparisons |
| Decimal rounding | Rational divisibility and low-context-precision conversion tests pass |
| Historical execution mutation | Frozen execution/request/order snapshots and mutation test |
| Replacement inconsistency | Validate-before-cancel, fresh priority, same-price and marketable replacements tested |
| Memory growth | Expected O(N) retained history measured and explicitly documented |
| Invalid requests corrupt state | Invalid submit/replacement/cancellation snapshots unchanged in tests |

No unresolved critical or major correctness issue was identified in this
review. Remaining limitations are the explicit lifecycle-history memory
cost, linear level-list updates, single-threading and lack of exchange
authorization/transactional recovery. Tests are evidence, not proof of
correctness for all possible inputs. This review is AI-assisted self-review,
not independent external review.

## Phase 4 interface and remaining limitations

The future runner owns the book:

1. Obtain public observation from `MarketReplay.observe()`.
2. Commit maker quotes via `submit`/`cancel`/`replace`.
3. Release the customer request.
4. Translate it to a one-unit exchange request and call `submit`.
5. Deliver returned immutable executions to accounting.
6. Update cash and inventory, charging costs once.
7. Call `MarketReplay.reveal()`.
8. Mark the inventory to the revealed reference.

The book never receives the tape. Two-sided quoting is two explicit orders,
not an atomic multi-order batch. No authorization, concurrency, persistence,
auctions, hidden liquidity, latency, message recovery, risk controls,
participant capital checks or self-trade prevention are implemented.
Invalid requests are atomic under normal operation; recovery from memory
exhaustion or process failure is not transactional. No market maker or P&L
engine is included in Phase 3.
