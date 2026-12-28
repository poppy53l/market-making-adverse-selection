"""Generate the factual Phase 7 findings document from saved evidence."""

from collections import Counter

from market_making.phase7_runner import ROOT, OUT, TITLE, read_json


def t(name):
    return read_json(OUT/"tables"/f"{name}.json")


def f(value,digits=6):
    return "undefined" if value is None else f"{float(value):.{digits}f}"


def ci(row):
    return f'[{f(row["confidence_interval_lower"])}, {f(row["confidence_interval_upper"])}]'


def main():
    summary = read_json(OUT/"metadata/statistical-summary.json")
    audit = read_json(OUT/"validation/final-audit.json")
    effects,opts,risk = t("controlled-attribution"),t("spread-optimization"),t("inventory-risk")
    rows = t("all-cells")
    beta_exclusions = sum(r["theoretical_beta"] is not None and not (
        r["conditional"]["beta_interval"][0]-1e-14 <= float(r["theoretical_beta"])
        <= r["conditional"]["beta_interval"][1]+1e-14) for r in rows)
    bootstrap = t("break-even-bootstrap")
    root = next(r for r in bootstrap if r["curve"].startswith("E1"))
    baseline = t("baseline-profitability")
    selection = t("execution-selection")
    sens = t("sensitivity-analysis")
    sim_sens = t("sensitivity-simulations")
    variance_exclusions = [(r,k,key) for r in risk for k,key in (
        ("wealth_variance","wealth_variance"),("markout_variance","markout_variance"),
        ("inventory_variance","inventory_variance"))
        if not r[k]["interval"][0]<=float(r["risk_theory"][key])<=r[k]["interval"][1]]
    surfaces = t("analytical-surfaces")
    e3base = [r for r in rows if r["experiment_id"]=="E3" and r["group"]==20]
    tests = (OUT/"validation/tests.txt").read_text(encoding="utf-8-sig").strip().splitlines()[-1]
    body = [
        f"# {TITLE}","", "## Phase 7 — completed experiments and scientific evidence","",
        "This is the Phase 7 findings/review document, not the final Phase 9 technical report. "
        "All quantities below come from executed simulations or explicitly labelled analytical calculations. "
        "The study is synthetic and AI-assisted; it is not independent replication or evidence of real-market profitability.","",
        "## Completion and provenance","",
        f"- **7 experiments; 233 partitioned arm/cells** (173 economic arm/cells, with E4's 60 repeated in independent evaluation).",
        f"- **{summary['arm_replications']:,} arm replications; {summary['independent_replication_addresses']:,} independent seed/address pairs; {summary['paired_groups']} paired groups.**",
        f"- **{summary['arm_arrivals']:,} retained final arm-arrivals**; the separate integration check adds 2,160.",
        f"- Accumulated elapsed time inside retained simulation sections: **{summary['simulation_compute_seconds']:.2f}s** "
        f"(monotonic wall timer, not CPU time). Successful-run wall time including checkpoints: **{audit['retained_run_wall_seconds']:.2f}s**.",
        f"- Simulation process peak working set: **{summary['simulation_peak_rss_bytes']/1024**2:.2f} MiB**; analysis peak working set: **{summary['analysis_peak_rss_bytes']/1024**2:.2f} MiB**.",
        f"- Analysis retained input arrays: {summary['retained_input_array_bytes']:,} bytes. No event-level inputs persist.",
        f"- Complete regression suite: **{tests}**; all 173 parent tests preserved.",
        "- Parent snapshot: `30de0240832daf35f30f37c74912c3fa3520dbac1197b1301894bc3374a5d690`.",
        "- Separate execution and complete-reporting snapshots, software versions, seed partitions, "
        "cell/chunk checksums, timestamps and output hashes are recorded under `results/phase7/metadata/`.",
        "- Windows atomic-replacement failures caused two superseded attempts. Original evidence and "
        "runner v1 remain archived; v2 adds bounded retries. All affected cells were rerun. "
        "**No scientific methodology amendment** was made; see `phase7-amendments.md`.",
        "- Timings above exclude superseded/uncommitted work. Exact replay overhead from failed attempts was not fully measured.","",
        "The **12-minute estimate and 36-minute elapsed allowance were exceeded**. One T3000 cell "
        "recorded approximately 4,428 elapsed seconds. An in-run worker observation recorded about 726 CPU seconds "
        "across the process at that point, consistent with substantial non-CPU pauses/scheduling; "
        "the exact cause and final worker CPU total were not captured. The recorded elapsed time is not "
        "replaced with the estimate. See `validation/runtime-investigation.json`.",
        "Resident-memory measurements stayed below the 512 MB planning budget. The in-run diagnostic also "
        "records Windows private committed/virtual bytes, which differ from resident RAM. "
        "New Phase 7 Python-traced allocation peaks were not measured; no Phase 6 probe is substituted.","",
        "## E1 — mandatory baseline and break-even","",
        "**Question/prediction:** does expected net markout follow g=s−c−alpha·Delta? "
        "At the frozen baseline the exact analytical break-even informed fraction is 0.45.",
        f"**Executed:** 21 cells, R=2,000, T=100. Maximum absolute mean error: "
        f"{max(r['absolute_error'] for r in baseline):.8f} currency/arrival. "
        f"{sum(not r['theory_in_interval'] for r in baseline)}/21 analytical means lie outside pointwise 95% intervals.",
        f"Observed empirical root/bracket record: `{root['observed']}`. "
        f"Paired 2,000-draw bootstrap alpha-root interval: `{root['root_percentile_interval']}`. "
        f"Unique-branch fraction: {root['unique_branch_fraction']:.3f}.",
        "**Interpretation:** the negative analytical slope is imposed by the information model; "
        "Monte Carlo estimates quantify implementation accuracy, not a discovery about financial markets. "
        "An affine-alpha interpolated empirical root is an estimator, not an observed extra grid cell. "
        "Variance estimates and theoretical moments are retained in the table.",
        "**Evidence:** `tables/baseline-profitability.{json,csv}`, `break-even-bootstrap`; Figure 1. "
        "All intervals here are pointwise, and CRN makes errors across alpha correlated.","",
        "## E2 — endogenous execution selection","",
        "**Question/prediction:** beta=alpha·pI/f and beta'=beta(1−beta)(etaU−etaI) in smooth regions. "
        "The direction follows mechanically from relative withdrawal rates. Reservation informed "
        "execution ceases at s=Delta, including equality.",
        "**Executed:** 24 cells, R=2,000, T=100. Representative s=.05 results:","",
        "| Model / sensitivities | Theoretical beta | Empirical beta | Wilson 95% interval | Conditional precision |",
        "|---|---:|---:|---|---|",
    ]
    for r in selection:
        if r["half_spread"]==.05:
            c = r["conditional"]
            body.append(f"| {r['model']} {r['execution_parameters']} | {f(r['theoretical_beta'])} | "
                        f"{f(c['beta'])} | {c['beta_interval']} | {c['beta_status']} |")
    body += [
        "", "**Interpretation:** adverse, equal and favorable sensitivity specifications reverse or remove "
        "composition effects. Reservation's below-threshold behavior cannot be extrapolated through its jump. "
        "Maker costs do not enter the customer's reservation condition. Neighboring-spread estimates use paired "
        "ratio influence uncertainty, with individual sparse classifications retained.",
        "**Evidence:** `execution-selection`, `selection-changes`; Figures 2,4,6. Counts, expected fills, "
        "zero-fill replications, pU/pI, uplift and intervals are saved for every cell.","",
        "## E3 — volume versus selection attribution","",
        "**Question/prediction:** relative to type-independent random thinning, "
        "V=(f−1)gA and S=−alpha(1−alpha)Delta(pI−pU), with V+S=gC−gA. "
        "Expected volume is matched; realized counts are not forced to agree.",
        "**Executed:** six A/B/C triplets, R=4,000, T=100. "
        "All per-replication decompositions reconcile exactly in integer monetary units.","",
        "| Central baseline arm | Analytical g | Empirical g | Pointwise 95% CI |",
        "|---|---:|---:|---|",
    ]
    for r in sorted(e3base,key=lambda r:r["arm"]):
        body.append(f"| {r['arm']} | {f(r['theoretical_value'])} | {f(r['empirical_estimate'])} | {ci(r)} |")
    body += ["","| Scenario | Effect | Analytical | Empirical | Simultaneous 95% CI |",
             "|---|---|---:|---:|---|"]
    for r in effects:
        body.append(f"| {r['scenario']} | {r['effect']} | {f(r['theoretical_value'])} | "
                    f"{f(r['empirical_estimate'])} | {ci(r)} |")
    body += [
        "", f"Simultaneous-family exclusions: **{len(summary['E3_family_CI_exclusions'])}/18**. "
        f"Maximum half-width: {max(r['half_width'] for r in effects):.8f} currency/arrival.",
        "**Interpretation:** the negative mandatory-profit case allows volume reduction to improve g. "
        "Favorable smooth selection makes the selection contribution positive; components may oppose one another. "
        "The equal-sensitivity selection contrast is identically zero under shared uniforms. "
        "The baseline's one-third/two-thirds split is a parameter-specific analytical identity, not a general "
        "percentage attribution. No unstable empirical percentage shares are used.",
        "**Evidence:** `controlled-attribution`, `all-cells`; Figure 3. "
        "This attribution depends on the chosen random-thinning counterfactual, not unique real-world causal identification.","",
        "## E4 — development-selected spreads and held-out evaluation","",
        "**Question/prediction:** maximizing g and conditional h can select different executable ticks. "
        "Every one of 20 ticks was enumerated analytically. Development used R=2,000; "
        "independent held-out evaluation used R=4,000, each at T=100.",
        "**Isolation:** the development selection and all its output checksums were frozen before any "
        "evaluation checkpoint began. Exact sample ties use the smallest spread. Evaluation rankings remain descriptive.","",
        "| Model | Analytical g ticks | Analytical h ticks | Frozen choice | Analytical regret | Held-out g [95% CI] |",
        "|---|---|---|---:|---:|---|",
    ]
    for r in opts:
        body.append(f"| {r['model']} | {r['analytical_g_optimum']['spreads']} | "
                    f"{r['analytical_h_optimum']['spreads']} | {r['selected_spread']} | {f(r['regret'],9)} | "
                    f"{f(r['held_out']['empirical_estimate'])} {ci(r['held_out'])} |")
    body += [
        "", "**Interpretation:** conditional margins ignore the opportunities lost through nonexecution. "
        "The mandatory optimum at the upper grid boundary is not an unrestricted optimum. "
        "Regret is relative to the complete declared tick grid; near-optimality means <=.001 currency/arrival. "
        "Continuous reservation candidates are labelled separately from executable optima.",
        "**Evidence:** `spread-optimization`, `analytical-grids`, `metadata/frozen-selection.json`; Figures 4–6,10. "
        "The optimization table retains paired held-out contrasts with baseline, analytical optimum and neighboring ticks, "
        "along with execution composition and risk metrics.","",
        "## E5 — profitability surfaces and break-even topology","",
        "**Question/prediction:** how do spread and informed participation jointly determine the sign of g? "
        "Analytical surfaces cover 21 alpha values x 20 ticks x three models; 18 prescribed cells were independently simulated.",
        f"Analytical grid cells: **{len(surfaces)}**. Profit-sign counts: "
        f"`{dict(Counter(r['profit_sign'] for r in surfaces))}`. "
        f"Zero-volume cells: **{sum(float(r['fill'])==0 for r in surfaces)}**.",
        f"Simulation validation: {sum(not r['theory_in_interval'] for r in rows if r['experiment_id']=='E5')}/18 "
        "pointwise mean intervals exclude their analytical values.",
        "**Interpretation:** heatmap colors are analytical predictions, not 1,260 simulations. Diamonds identify "
        "actual validation locations. Exact positive-volume grid zeros, continuous brackets, discontinuity "
        "brackets, infeasible alpha roots and zero-volume boundaries are separately recorded. "
        "No interpolation crosses a reservation threshold; multiple/no-root bootstrap draws remain in the denominator.",
        "**Evidence:** `analytical-surfaces`, `surface-validation`, `break-even-behavior`, "
        "`break-even-bootstrap`; Figure 7. Sparse alpha validation cannot establish every off-grid root empirically.","",
        "## E6 — inventory accumulation and marked wealth risk","",
        "**Question/predictions:** Var(QT)=Tf, terminal RMS=sqrt(Tf), Var(sum Y)=Tv, "
        "Var(WT−W0)=Tv+Delta²fT(T−1)/2. "
        "The quadratic leading term is asymptotic; exact finite-T formulas are plotted.",
        "**Executed:** 18 cells, 9,000 independent replications each; horizons 10,30,100,300,1000,3000.","",
        "| Horizon | Arm | Inventory RMS | Wealth variance: theory | Wealth variance: empirical | Relative SE | Mean/SD |",
        "|---:|---|---:|---:|---:|---:|---:|",
    ]
    for r in sorted(risk,key=lambda r:(r["horizon"],r["arm"])):
        body.append(f"| {r['horizon']} | {r['arm']} | {f(r['inventory_rms'],3)} | "
                    f"{f(r['risk_theory']['wealth_variance'],4)} | {f(r['wealth_variance']['estimate'],4)} | "
                    f"{100*r['wealth_variance']['relative_se']:.2f}% | {f(r['mean_to_sd'],4)} |")
    body += [
        "", f"Original variance-precision target: **{summary['E6_variance_precision_met']}/18 met; "
        f"{18-summary['E6_variance_precision_met']}/18 missed**. No sample budgets were changed.",
        "**Interpretation:** terminal inventory RMS grows on a sqrt(T) scale, markout variance on a T scale "
        "and marked wealth variance has a T² leading term. No fitted slopes were forced to those values. "
        "The descriptive mean/SD limit is g*sqrt(2)/(Delta*sqrt(f)); it is not an annualized Sharpe ratio.",
        "**Matched volume:** B/C share the theoretical marginal inventory distribution. Paired empirical CDF "
        "differences at pre-theory-scaled thresholds and their pointwise intervals are saved. "
        "Their wealth-variance difference is T(vC−vB); noisy estimates of a small difference between large "
        "variances do not prove exact equivalence or inequality.",
        f"**Pointwise variance exclusions:** {len(variance_exclusions)}/54 across inventory, markout and wealth "
        f"variance intervals, including {sum(k=='wealth_variance' for _,k,_ in variance_exclusions)}/18 "
        "wealth-variance intervals. These are retained despite all variance-SE targets being met. "
        "Precision and interval coverage are distinct. Arms and horizons share random inputs, so these "
        "exclusions are correlated. Exact enumeration and engine agreement provide implementation checks; "
        "no additional correctness defect was identified, and intervals or budgets were not changed.",
        "**Evidence:** `inventory-risk`, `inventory-distributions`, `matched-inventory-risk`, `wealth-cdf`; "
        "Figures 8–9. Tables retain mean inventory, marked P&L, all variances/SDs, loss, drawdown, time/terminal RMS "
        "and intervals. CDF bands are pointwise; extreme tails remain limited by 9,000 paths.","",
        "| Horizon | Arm | Variance quantity | Analytical | Empirical | Signed error / SE |",
        "|---:|---|---|---:|---:|---:|",
        *[f"| {r['horizon']} | {r['arm']} | {k} | {f(r['risk_theory'][key],6)} | "
          f"{f(r[k]['estimate'],6)} | {(r[k]['estimate']-float(r['risk_theory'][key]))/r[k]['se']:.3f} |"
          for r,k,key in variance_exclusions],
        "",
        "## E7 — sensitivity and robustness","",
        "**Question/prediction:** surfaces and optimal ticks may depend on costs, movement, sensitivity and model. "
        "Fourteen one-at-a-time scenarios were simulated at s=.05, R=2,000, T=100; "
        "their full tick grids were evaluated analytically. Alpha sensitivity is separately covered by E1/E5.","",
        "| Scenario | Analytical optimal g ticks | Simulated g at .05 | 95% CI |",
        "|---|---|---:|---|",
    ]
    for r in sens:
        sim = next(x for x in sim_sens if x["scenario"]==r["scenario"])
        body.append(f"| {r['scenario']} | {r['g_optimum']['spreads']} | {f(sim['empirical_estimate'])} | {ci(sim)} |")
    body += [
        "", "**Interpretation:** relative execution sensitivities can reverse the selection effect, while "
        "cost/movement changes alter profitability and executable optimal ticks. Matched-inventory equality "
        "depends on IID sign symmetry; it is not a robust claim for adaptive or inventory-limited markets. "
        "Repeated baseline scenarios are independently seeded checks, not independent economic discoveries.",
        "Within the tested reservation cost range 0–.01, the g-optimal tick remains .10: "
        "profitability sensitivity does not necessarily imply optimizer movement. The smooth-adverse "
        "E3 scenario also has opposing volume/selection effects with a near-zero total; its simultaneous "
        "total-effect interval includes zero, so a net benefit or loss is unresolved.",
        "**Evidence:** `sensitivity-analysis`, `sensitivity-simulations`; Figure 10. "
        "No conclusions extend beyond the tested execution families.","",
        "## Precision, sparse outcomes and unexpected findings","",
        f"- Primary mean half-width target: **{summary['mean_precision_met']}/233 achieved** "
        "(development and evaluation counted separately).",
        f"- Pointwise primary mean CI exclusions: **{len(summary['pointwise_mean_CI_exclusions'])}/233**; "
        f"identifiers: `{summary['pointwise_mean_CI_exclusions']}`.",
        f"- Conditional beta precision statuses: `{summary['conditional_beta_statuses']}`.",
        f"- Conditional h precision statuses: `{summary['conditional_h_statuses']}`.",
        f"- Fill-rate half-width target: **{sum(r['fill_precision_status']=='achieved' for r in rows)}/233 achieved**. "
        "The B/C T=10 inventory cells miss the secondary .0025 probability target; "
        "their 90,000 arrivals are fewer than the ordinary mean-experiment cells' 200,000. "
        "Those cells still meet their primary wealth-variance precision target.",
        f"- Conditional-beta Wilson intervals exclude theory in **{beta_exclusions}/233** "
        "cells, retained independently of the adequate-width classification.",
        "- Pointwise exclusions are retained and are not automatically software defects. "
        "CRN dependence precludes treating their count as 233 independent Bernoulli coverage trials.",
        "- Undefined theoretical conditional regions remain visible on analytical surfaces; no executed conditional "
        "estimate is replaced with zero. Zero-fill replications remain in all unconditional means.",
        "- Sparse conditional intervals are intentionally conservative. Precision of g does not imply precision of h or beta.",
        "- The central matched-wealth variance contrast can be much less precise than marginal wealth variance; "
        "all such contrasts and intervals remain in `matched-inventory-risk`.","",
        "## Hypothesis evidence table","",
        "| Hypothesis | Evidence classification | Scope |",
        "|---|---|---|",
        "| H1 | Analytical identity verified; simulation errors quantified | Mandatory IID model; E1 |",
        "| H2 | Analytical roots verified; empirical brackets/bootstrap uncertainty reported | Includes discontinuities, infeasible/no-volume roots; E1/E4/E5 |",
        "| H3 | Mechanical Bayes prediction; supported within tested configurations subject to conditional precision | E2 |",
        "| H4 | Model-sensitive direction, including reversal/equality and threshold discontinuity | E2/E7; not global monotonicity |",
        "| H5 | Exact additive identity verified; paired effect estimates and simultaneous uncertainty reported | Six specified counterfactual triplets; E3 |",
        "| H6 | Objective-dependent optima and held-out selected performance evaluated | Finite grid only; E4 |",
        "| H7 | Analytical scaling verified; achieved variance precision reported without changing budgets | Fixed positive movement and nonzero execution; E6 |",
        "| H8 | Sensitive to execution-model specification and parameters | OAT tested scenarios; E5/E7 |",
        "| H9 | Marginal-law identity verified; empirical distribution/risk comparisons retain uncertainty | Equality of inventory laws does not imply wealth equality; E3/E6 |","",
        "These classifications do not elevate mathematical identities into discoveries about real financial markets. "
        "Any cell-level insufficient precision remains visible even when the analytical identity is known.","",
        "## Scientific figures and reproduction","",
    ]
    from market_making.phase7_figures import STEMS
    for stem in STEMS:
        body.append(f"- [{stem}](../results/phase7/figures/{stem}.png) — also PDF and SVG.")
    body += [
        "", "All figures are generated from saved research tables. Run "
        "`python -m market_making.phase7_figures` for figure-only regeneration. "
        "Execution, resumption and clean-environment instructions are in `phase7-execution.md`. "
        "The compact external-review ZIP is `results/phase7/phase7-review-package.zip`; it contains "
        "figures, CSV/JSON tables, summaries, source archives and checksum provenance, without virtual "
        "environments, caches or event traces.","",
        "## Audit, limitations and next-stage recommendation","",
        "Mechanical completeness, exact paired conservation, seed/selection isolation, raw output integrity, "
        "integration equivalence and image resolution passed the recorded audit. The original source/evidence "
        "remains unchanged. The bounded file-write retry is the sole operational correction. "
        "Visual inspection and final test transcripts are retained in `results/phase7/validation/`.",
        "Remaining limitations: perfect informed foresight, exogenous additive prices, fixed IID symmetry, "
        "unlimited inventory, reduced-form smooth willingness, finite quote grid, pointwise/asymptotic uncertainty "
        "and limited tail precision. Price translation protects finite-horizon validity but does not create "
        "an infinite-horizon positive-price model. External replication remains outstanding.",
        "**Optional adaptive strategy:** defer it. The fixed-spread attribution and inventory-risk results already "
        "answer the central questions; adaptation would change the information set and invalidate several IID "
        "formulas. It warrants a separately authorized protocol only if inventory control becomes the main question.",
        "No Phase 8 adaptive strategy, final Phase 9 technical report or external publication was undertaken.","",
        "## Five knowledge-check questions","",
        "1. Why can a lower execution rate improve profitability when the mandatory baseline loses money?",
        "2. Why do common random numbers require paired, rather than independent-arm, standard errors?",
        "3. Why can matched inventory laws coexist with different expected profits and wealth distributions?",
        "4. Why is the development-selected spread's held-out estimate preferable to the evaluation-grid maximum?",
        "5. Why does accurate mean markout estimation not establish precise conditional profits or tail risk?","",
    ]
    (ROOT/"docs/phase7-results.md").write_text("\n".join(body),encoding="utf-8")
    print("Generated docs/phase7-results.md from saved tables.")


if __name__ == "__main__":
    main()
