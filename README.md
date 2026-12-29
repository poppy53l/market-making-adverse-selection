# Market Making Under Adverse Selection: Disentangling Execution Volume, Information Asymmetry and Inventory Risk

An independent quantitative market microstructure study using analytical models and Monte Carlo simulation.

[Research report](report/market-making-adverse-selection.pdf) ·
[Mathematical model](docs/research/mathematical-model.md) ·
[Documentation](docs/README.md) ·
[Methodology](research/docs/statistical-methodology.md) ·
[Findings](docs/results.md) ·
[Reproduce](docs/reproducibility.md) ·
[Source](research/src/market_making) ·
[Tests](research/tests)

## Research question

**How does execution selection change a market maker's profitability, and when can wider spreads mitigate adverse selection?**

A market maker supplies liquidity by quoting prices at which customers can buy
or sell. The bid–ask spread can compensate for trading costs, but customers with
better information tend to trade when the quoted price is unfavorable to the
maker. Wider spreads also change which customers choose to trade. Consequently,
profit per executed trade and profit per potential arrival need not move together.
Meanwhile, accumulated inventory exposes the maker to price changes even when
no new trade occurs. This project studies these mechanisms in a deliberately
simplified synthetic market. Analytical predictions are checked with Monte Carlo
experiments, and a matched-volume control separates reduced participation from
changes in executed-order composition. The objective is transparent measurement
under stated assumptions, rather than a claim of real-market profitability.

![Controlled profitability decomposition](report/figures/profitability-waterfall.png)

*Central reservation configuration: half-spread 0.05, price movement 0.10,
cost 0.005, informed arrival share 0.30 and uninformed sensitivity 20.
Bars show empirical currency per potential arrival. Whiskers on totals are
pointwise 95% intervals; paired effect intervals are reported in the paper.
Matching concerns expected volume, not realized fill counts.*

## Principal findings

- **Break-even:** the mandatory model predicts an informed arrival fraction of
  45%. The empirical estimate is **45.0243%**, with paired-bootstrap 95%
  interval **[44.6433%, 45.3964%]**.
- **Composition:** informed customers account for 30% of arrivals but
  **53.9689% of executions** in the central reservation configuration;
  the analytical execution share is 53.8102%.
- **Attribution:** empirical markout falls from **+0.014958** under mandatory
  execution to **−0.004840425** under selective execution. Selection accounts
  for approximately **66.62%** of this deterioration under the chosen
  counterfactual. The corresponding theoretical share is exactly two-thirds
  for this configuration, not a universal attribution.
- **Spread choice:** analytical grid optima are **0.20, 0.10 and 0.16**
  for mandatory, reservation and smooth execution. Development selects
  **0.20, 0.10 and 0.15**; the smooth choice has analytical regret of only
  **1.2685 × 10⁻⁷ currency per arrival**.
- **Risk:** under the IID, sign-symmetric model, unrestricted inventory produces
  quadratic leading-order terminal wealth variance. Positive expected trade
  markout does not eliminate inventory exposure.

All numerical claims link to full-precision evidence through the
[claim index](qa/claims.json). Negative and inconclusive results are retained.

## Model

Let $s$ denote half-spread, $c$ execution cost, $\Delta$ movement magnitude
and $\alpha$ the informed arrival fraction. Mandatory one-step net markout is

$$\mathbb E[\pi]=s-\alpha\Delta-c.$$

With type-specific execution probabilities $p_U(s)$ and $p_I(s)$,

$$f(s)=(1-\alpha)p_U(s)+\alpha p_I(s),\qquad
\beta(s)=\frac{\alpha p_I(s)}{f(s)},$$

$$g(s)=f(s)\bigl(s-c-\beta(s)\Delta\bigr).$$

Here $f$ is the fill probability, $\beta$ the informed share of executions,
and $g$ expected markout per arrival. Conditional quantities require $f>0$;
profit per execution is $h=g/f$. At zero volume, $g=0$ while $h,\beta$
are undefined.

For mandatory A, matched-volume B and selective C:

$$g_C-g_A=\underbrace{(f-1)g_A}_{\text{volume effect}}
+\underbrace{-\alpha(1-\alpha)\Delta(p_I-p_U)}_{\text{selection effect}},
\qquad g_B=fg_A.$$

The control uses true research parameters outside the maker's information set.
It is a counterfactual, not an implementable strategy.

For zero initial inventory, horizon $T$, inventory $Q_T$, marked wealth
$W_T$, and one-step markout variance $v$,

$$\mathrm{Var}(Q_T)=Tf,\qquad
\mathrm{Var}(W_T-W_0)=Tv+\Delta^2 f T(T-1)/2.$$

These formulas require the specified IID primitives and symmetric execution;
they do not automatically extend to adaptive quoting or correlated flow.

## Evidence and methodology

Seven experiments contain **233 partitioned cells**, **748,000 arm replications**
and **178,480,000 final arm-arrivals**. There are **93,000 independent
seed/replication addresses across 34 paired groups**. Shared arms and horizon
prefixes mean arm-arrivals are not independent observations.

The study combines a symmetric random walk, informed and uninformed customers,
fixed spreads, mandatory/reservation/smooth execution, exact integer accounting
and independently implemented event-driven and vectorized engines, covered by
**183 existing regression tests**. The exchange
supports price-time priority, FIFO matching, cancellation and partial fills;
the main experiments use one-unit orders and a single liquidity provider.

Common random numbers support paired contrasts. Development choices are frozen
before independent evaluation. A prospective protocol follows earlier analytical
and exploratory work; this is not a claim of complete preregistration.

| Central execution arm | Analytical fill probability | Analytical informed execution share | Empirical markout / arrival |
|---|---:|---:|---:|
| Mandatory A | 1.000000 | 0.300000 | +0.014958000 |
| Matched volume B | 0.557516 | 0.300000 | +0.008349950 |
| Reservation C | 0.557516 | 0.538102 | −0.004840425 |

![Inventory and portfolio-risk scaling](report/figures/inventory-risk.png)

*Lines are finite-horizon predictions; markers and whiskers show simulation
estimates and pointwise 95% intervals. Residual panels retain discrepancies.*

Precision targets are met for **233/233** primary means and **18/18**
wealth variances, but only **231/233** fill rates. Conditional-profit cells
are **171 adequate, 60 low precision and two inconclusive**.
Retained theoretical-value exclusions affect **8/233 mean intervals,
9/233 composition intervals and 9/54 variance intervals**.
Precision is not evidence of nominal interval coverage; see
[statistical diagnostics](docs/statistical-diagnostics.md).

## Architecture

```mermaid
flowchart LR
  R[Separate random streams] --> H[Hidden type and next movement]
  P[Public reference and inventory] --> M[Fixed-spread maker]
  M --> B[Price-time-priority book]
  H --> E[Customer execution decision]
  E --> B
  B --> A[Exact cash and inventory ledger]
  H --> A
  A --> S[Replication summaries]
  R --> V[Independent vector engine]
  V --> S
  S --> T[Paired statistics and saved tables]
  T --> F[Report and figures]
```

Hidden events reach the customer model and post-event accounting, not the maker
interface. The researcher-only matched-volume calibration is similarly isolated.
The [architecture notes](research/docs/architecture.md) describe the interfaces.

## Install and run

Python **3.11–3.13** is tested by the Ubuntu, Windows and macOS
[GitHub Actions matrix](https://github.com/poppy53l/market-making-adverse-selection/actions/workflows/tests.yml).
See [release verification](docs/publication-verification.md) for the recorded results.

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[research,dev]"
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[research,dev]"
```

Use the extracted source tree and editable installation: research runners locate
their frozen configuration and evidence alongside the source.
Core simulation requires NumPy; the research extra adds Matplotlib and psutil;
the development extra adds pytest. PDF inspection/citation validation use the
publication extra. Tectonic is a separately installed LaTeX compiler.

```bash
python tools/reproduce.py demo
python -m pytest -q
python tools/reproduce.py verify
python tools/reproduce.py integration
python tools/publication_figures.py
```

The demonstration compares complete traces from both engines on three small
paths. It does not require the full study.

## Reproduce the research

[Reproduction instructions](docs/reproducibility.md) distinguish saved-result
verification, the quick development profile, individual experiments, complete
fresh execution and isolated analysis. New simulation outputs go to `scratch/`.

```bash
python tools/reproduce.py quick
python tools/reproduce.py E3
python tools/reproduce.py full
python tools/build_report.py
```

The original successful run took **5,197.90 seconds (86.6 minutes)**, including
an elapsed-time outlier; timed simulation sections totaled **5,140.19 seconds**,
not CPU time. Simulation peak resident memory was about **44.7 MiB**.
Hardware, scheduling and environment affect runtime. Full execution is excluded
from routine CI.

## Scope, references and authorship

Limitations include synthetic independent arrivals, perfect informed foresight,
fixed price movements, simplified participation, unrestricted inventory and
terminal reference-price marking. There is no empirical calibration, exchange
latency, competing maker, queue-position competition or production trading claim.
Adaptive strategies are deferred.

The paper relates the model to Glosten–Milgrom (1985), Kyle (1985),
Ho–Stoll (1981) and Avellaneda–Stoikov (2008), without claiming to reproduce
their complete models. See the [verified bibliography](report/references.bib).

**Hamza Berrahou El Badmoussi** — Telematics Engineering Student,
Universidad Politécnica de Cartagena (UPCT), Spain.
Independent undergraduate research, developed with AI assistance; no
institutional endorsement or peer-review claim.

[Citation metadata](CITATION.cff) · [Licensing status](docs/licensing.md) ·
[Stable release](https://github.com/poppy53l/market-making-adverse-selection/releases/latest)

Stable version **1.0.1**.

## License

The original software and simulation code are licensed under the
[MIT License](LICENSE).

The original research report, scientific figures and research exposition are
licensed under [Creative Commons Attribution 4.0 International](LICENSE-RESEARCH.md).
Visualization scripts use MIT; original figures use CC BY 4.0. Third-party
material retains its own terms; see [licensing scope](docs/licensing.md).

Copyright © 2026 Hamza Berrahou El Badmoussi.
