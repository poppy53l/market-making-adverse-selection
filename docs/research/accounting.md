# Exact financial accounting

> **Reading edition** · [Documentation index](../README.md) · [Frozen source](../../research/docs/accounting.md)
>
> GitHub-compatible notation and links; the scientific text and numerical values are unchanged.

## Units and conventions

The default ledger unit is **0.001 currency units**. Every ledger monetary
value is a Python integer: 100.05 is 100050 units and a 0.005 fee is 5 units.
The exchange tick is separately 0.01 = 10 ledger units. No fee is rounded
to exchange ticks. Configuration conversion uses exact decimal fractions
and rejects values incompatible with the selected ledger grid.

Customer buy means $`X=+1`$, maker sells and its inventory decreases.
`Ledger.process` receives actual immutable `Execution` records:

- Maker buyer: position change $`q=+\text{quantity}`$.
- Maker seller: position change $`q=-\text{quantity}`$.
- Cash change: $`-qP-|q|c`$.
- Inventory change: $`q`$.

Submitting, cancelling or replacing a quote changes no ledger cash or
inventory. Each execution must name the maker on exactly one side.
Duplicate trade IDs, self-trades and unrelated executions are rejected
before booking. Tick prices are multiplied by integer tick units.

## Step lifecycle and independent decomposition

`begin_step()` snapshots pre-trade inventory $`Q`$, reference $`M`$, and
wealth. Zero or more executions update cash and inventory. Only after the
next reference $`M'`$ is revealed does `mark_reference(M')` calculate:

```math
\begin{aligned}
\text{spread} &= \sum_j q_j(M-P_j),\\
\text{signed adverse component} &= \sum_j q_j(M'-M),\\
\text{positive costs} &= \sum_j |q_j|c,\\
\text{trade markouts} &= \sum_j[q_j(M'-P_j)-|q_j|c],\\
\text{prior inventory revaluation} &= Q(M'-M).
\end{aligned}
```

These are separate sums over execution records and the pre-trade snapshot;
no component is defined by subtracting the others from reported profit.
Actual wealth is calculated independently as `cash + inventory * reference`.
Runtime checks, not optional Python assertions, enforce exactly:

```math
\Delta W=\text{prior revaluation}+\text{trade markouts}
```

and

```math
W_T-W_0=\text{spread}+\text{signed adverse component}
-\text{positive costs}+\text{prior revaluation}.
```

For one-unit fixed-spread fills, these reduce to $`s`$, $`-X_tD_t`$, $`c`$,
$`\pi_t=s-X_tD_t-c`$, and $`Q_tD_t`$, respectively.
The signed adverse component can be positive on favorable uninformed
trades. It is not necessarily a positive loss amount.

For a step without fills, spread, costs and markout are zero; pre-existing
inventory still revalues. Multiple fills can be booked at one reference,
including quantities greater than one. Integrated baseline steps remain
exactly one customer unit.

## Deterministic examples

All monetary figures below are currency amounts; machine-readable ledger
outputs use 0.001 units. Actual integrated outputs are saved under
`accounting_examples` in `results/metadata/phase4-exact.json`.

| Case | Terminal cash | Inventory | Terminal wealth | Markout | Prior revaluation |
|---|---:|---:|---:|---:|---:|
| A: buy at 100.05, next mid 100.10 | 100.045 | −1 | −0.055 | −0.055 | 0 |
| B: buy at 100.05, next mid 99.90 | 100.045 | −1 | 0.145 | 0.145 | 0 |
| C: A with initial inventory 2 | 100.045 | 1 | 200.145 | −0.055 | 0.200 |
| D: maker buys 99.95, sells 100.05, constant mid | 0.090 | 0 | 0.090 | 0.090 total | 0 |

Case C begins with wealth 200, so **P&L is 0.145, not 200.145**.
Case D captures 0.10 gross spread and pays 0.01 total costs. Mirrored
customer sells, quantity-three round trips, no-fill revaluation and
multi-step price reversals are covered by deterministic tests.

## Terminal valuation and risk metrics

Terminal cash, inventory, reference, inventory market value, wealth and
wealth change are all reported separately. Remaining inventory is marked
at the terminal reference. There is no liquidation transaction or assumed
liquidation fee; marked wealth is not fully realized cash profit.

Drawdown in currency is

```math
\mathrm{DD}_t=\max_{0\leq u\leq t}W_u-W_t.
```

Initial wealth participates in the running peak, including when it is zero
or negative. Maximum drawdown is measured at end-of-step reference marks,
not every intrastep cash update. No percentage drawdown, percentage return
on zero initial capital, or annualization is calculated.

Maximum absolute inventory includes initial and execution-updated positions.
Time-mean absolute inventory and time-RMS use the $`T`$ post-trade inventories
$`Q_1,\ldots,Q_T`$. For zero-step diagnostic paths these time statistics
are defined as zero by software convention. Replication-level terminal RMS
and expected absolute inventory are separately labelled.

## Precision, failures and limitations

Python integer ledger arithmetic is exact on the configured currency grid.
Vectorized int64 arithmetic has a conservative preflight magnitude bound;
unsupported large horizons/scales raise rather than overflow silently.
Decimal reference noise from Phase 2 is reconciled to its already
specified lattice with an absolute tolerance at most $`10^{-9}`$ currency
and at most one-thousandth of a ledger unit. This is floating representation
noise removal, not discretionary quote rounding. Quote compatibility is
validated before running.

Invalid nonpositive references/quotes fail the run explicitly. No stopped
path is returned as a successful completed replication. Accounting identities
remain checked even in summary-only mode. Financing, borrow fees, dividends,
margin, inventory limits and liquidation costs remain outside this baseline.
Execution-ID deduplication retains O(T) IDs for a run; it is released with
the ledger at the end of each independent simulation.
