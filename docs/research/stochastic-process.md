# Phase 2 — stochastic market inputs and information boundaries

> **Reading edition** · [Documentation index](../README.md) · [Frozen source](../../research/docs/stochastic-process.md)
>
> GitHub-compatible notation and links; the scientific text and numerical values are unchanged.

## Consistency review of Phase 1

The six branches sum to one. The customer-sign convention, cash-flow
markout, both variance derivations, unclipped break-even root, zero-movement
exception, and prior-inventory revaluation identity are consistent.
No mathematical correction was required. Phase 1 functionality and tests
are retained. Its analytical API uses Python floats; overflow or poorly
resolved monetary magnitudes remain outside a useful numerical domain.

## Financial meaning and probability derivations

Nature generates a symmetric next direction $`\epsilon`$. A hidden
Bernoulli indicator $`I`$ selects the informed type with probability
$`\alpha`$. An independent symmetric direction $`U`$ supplies the uninformed
decision. All primitives are independent within and across arrivals.

```math
X=I\epsilon+(1-I)U,\qquad
X\epsilon=I+(1-I)U\epsilon.
```

Informed orders match the movement with certainty. Uninformed orders match
with probability one half. Total probability therefore gives

```math
P(X=\epsilon)=\alpha+(1-\alpha)/2=(1+\alpha)/2,
\quad P(X\ne\epsilon)=(1-\alpha)/2.
```

Since $`X\epsilon`$ is +1 on a match and −1 otherwise,

```math
E[X\epsilon]=P(\text{match})-P(\text{mismatch})=\alpha.
```

Also $`P(X=1)=\alpha/2+(1-\alpha)/2=1/2`$: symmetric overall order
flow can still be adversely selected.

These one-step identities require perfect informed direction matching,
uninformed matching probability one half, and informed mass $`\alpha`$.
The mutually independent symmetric primitives are sufficient assumptions;
cross-time independence is additionally needed for the IID validation
bounds and later cumulative formulas. Mandatory execution makes arrival
and execution composition identical. These identities must not be blindly
applied conditional on fills after spread-sensitive selection is added.

For $`D_t=M_{t+1}-M_t=\Delta\epsilon_t`$:

```math
E[D_t]=0,\quad E[D_t^2]=\Delta^2,\quad
\mathrm{Var}(D_t)=\Delta^2.
```

Thus $`E[M_t]=M_0`$ and $`\mathrm{Var}(M_t)=t\Delta^2`$ under
independence and fixed initial price. The price *levels* are correlated
over time even though the increments are independent.

At $`\Delta=0`$, prices are constant. The latent sign still takes ±1 and
is used by the same trader rule to preserve random-stream coupling.
Matching that dummy sign is not economically useful prediction: the
realized price increment is zero, and $`\mathrm{sign}(D_t)=0`$.
Do not substitute that zero for $`\epsilon_t`$ in the direction identities.

## Price representation

`SymmetricRandomWalk` keeps a Python integer displacement
$`Z_t=\sum_{j<t}\epsilon_j`$ and reconstructs $`M_t=M_0+\Delta Z_t`$.
This avoids drift from repeated floating-point addition. Currency prices
remain binary floating-point approximations, not exact decimals; tests use
tolerance where subtraction is involved. At normal parameters (100, 0.1),
errors are tiny relative to the intended future 0.01 tick size.
At extreme price scales, movements below floating-point resolution may be
lost; this representation does not guarantee exact financial accounting.
Nonfinite inputs and price overflow are rejected. Zero/negative *subsequent*
prices are allowed, preserving the unbounded additive model rather than
silently introducing a floor. Initial price must be positive.

No quote tick rounding occurs in Phase 2. Integer exchange ticks and
sub-tick fee accounting will be specified before order-book implementation.

## Randomness architecture

`RandomStreams.from_seed(seed, replication)` constructs
`SeedSequence(seed, spawn_key=(replication,))` and spawns four children,
in the frozen order:

1. price direction;
2. trader-selection uniform;
3. uninformed direction;
4. execution-decision uniform, reserved and currently ignored.

Each child uses an explicit `Generator(PCG64(child))`. Directions map a
uniform draw below 0.5 to +1, otherwise −1. Type selection is
`selection_uniform < alpha`; equality is uninformed. Seed and replication
are nonnegative integers. No module-level global random state is used.
The streams are statistically independent by construction of the
pseudorandom design, not a mathematical proof of physical independence.

Every arrival consumes one uniform from **every** stream regardless of
type or future fill policy. This prevents branching from shifting later
draws. Uniform-based signs also keep chunked generation identical to a
single draw of the same total length.

The same seed and replication reproduce a tape in the same recorded
environment. Exact long-term replay should save primitive records as JSON
(`dataclasses.asdict` followed by `json.dumps`) and record NumPy version;
do not assume version-independent bitwise behavior of every NumPy API.
Replication addressing is independent of generation order.

Common random numbers mean reusing the same tape for competing parameters
or strategies, not searching for a favorable seed. Changing $`\alpha`$
changes which selection uniforms designate informed arrivals without
changing prices or primitive signs. Later paired comparisons must use
replication-level paired differences. Exogenous tape generation alone does
not implement a strategy comparison.

## Information and staged timeline

| Stage | Available information | Hidden information |
|---|---|---|
| Quote time: `observe()` | Immutable `MarketObservation(step, mid_price)` and externally retained past public records | Current/future draws and trader labels |
| Quote commitment (future runner) | Existing observable state and past history | Same hidden inputs |
| `release_order()` | `CustomerOrder(sign, quantity=1)` | Type, next direction, future tape |
| Future execution/accounting | Public customer request and committed quotes | Next reference price |
| `reveal()` | `RevealedStep(step, mid_before, mid_after, customer_sign)` | Trader identity and later events |
| Next observation | Updated reference price | Next arrival's hidden inputs |

`MarketReplay` enforces observe → order → reveal and rejects skipped,
repeated or premature calls. It does **not** implement quotes, matching or
cash/inventory. The future runner is responsible for committing quotes
between observation and release, and accounting before reveal.

Only the runner owns `MarketReplay`, its config, and its primitive tape.
Future strategies must receive observations, never this engine, random
generators, configs containing latent participation, or diagnostics.
`InformedTrader.decide` receives only `next_direction`;
`UninformedTrader.decide` receives only `private_direction`.
Both produce requests without a type label.

Pre-generating the tape is equivalent to drawing at the specified time
only because the strategy is not given the tape. Immutable slotted
snapshots reduce accidental leaks and cannot expose future fields through
their normal API. Python private attributes are **not a security sandbox**;
malicious introspection is not prevented. Tests establish API-level
separation and staged order, not the absence of all future integration bugs.

## Future execution selection

The current mandatory one-unit request is separate from future eligibility
and matching. `execution_uniform` is reserved for a later execution policy,
so adding spread-sensitive willingness need not perturb price/type draws.
No execution probability, quote policy, fill or spread optimization is
implemented in this phase.

## Prespecified stochastic validation

Before running the diagnostic, fix seed 20261220, replication IDs 0 and 1,
100,000 arrivals per diagnostic run, $`\alpha=0.3`$, $`\Delta=0.1`$,
and $`M_0=100`$. Unit tests use 20,000 arrivals with the same seed and
replication IDs for speed; this overlap is intentional implementation
validation, not independent evaluation data.

Seven Bernoulli averages are checked: up-move, informed arrival, private
buy, customer buy, direction match, uninformed buy and uninformed match.
For each sample of size $`n`$, Hoeffding's inequality bounds the probability
of absolute error exceeding

```math
b_n=\sqrt{\log(2k/\delta)/(2n)},\quad k=7,\quad\delta=10^{-6}.
```

By a union bound the seven checks fail with probability at most $`\delta`$
under the IID model, regardless of dependence between the checked metrics.
Conditional uninformed checks use their realized sample count; conditioning
on the type selection leaves the relevant signs independent and symmetric.
Across the two replications the failure bound is at most $`2\cdot10^{-6}`$.
Fixed seeds prevent run-to-run flakiness; bounds are conservative bug
detectors, **not** 95% confidence intervals or a profitability study.

For observed up-move fraction $`\hat p`$,
$`\bar D=\Delta(2\hat p-1)`$ and the population-denominator empirical
variance is $`\Delta^2-\bar D^2`$.
Therefore price mean tolerance is $`2\Delta b_n`$ and variance tolerance
is $`4\Delta^2b_n^2`$, with an additional $`10^{-12}`$ absolute numerical
allowance for represented-price subtraction at these fixed parameters.
The direction-product mean and mismatch fraction are deterministic
transforms of the checked match fraction, not additional independent tests.

Replay and boundary tests remain deterministic. Distribution checks do not
prove independence or model realism. Main research experiments, uncertainty
intervals, seed-separated development/evaluation and the final competency
assessment remain later work.

## Reproduction

```text
python -m pip install -e ".[dev]"
python -m pytest -q
python -m market_making.validate_primitives --output results/metadata/phase2-validation.json
```

The JSON records software versions, seeds, configuration, empirical
statistics, fixed tolerances, timestamps and runtimes. It stores no trading
performance claim. Detailed tapes cost O(T) memory and generation/replay
take O(T) time; this phase favors transparent debugging over large sweeps.
