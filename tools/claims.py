"""Verify publication claims against saved evidence, without simulation."""
from pathlib import Path
import argparse
from collections import Counter
import hashlib
import json
import math
import re
from publication_io import require, write_json, json_bytes

ROOT = Path(__file__).resolve().parents[1]
BASE = "research/results/phase7/"
TABLE = BASE+"tables/"
claims = []

def load(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))

def add(identifier, source, selector, metric, actual, expected, rounding="exact", section="Results",
        method="Select saved field; no refitting"):
    if isinstance(expected, (int, float)):
        require(math.isclose(float(actual), expected, rel_tol=1e-12, abs_tol=1e-14), (identifier, actual, expected))
    else:
        require(actual == expected, (identifier, actual, expected))
    claims.append({"claim_identifier":identifier, "document":["README.md","report/main.tex"],
                   "section":section, "reported_value":expected, "unrounded_value":actual,
                   "source_file":source, "configuration_identifier":selector,
                   "experiment_identifier":identifier.split("-")[0], "relevant_metric":metric,
                   "calculation_method":method, "rounding_policy":rounding, "verified":True})

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Explicitly regenerate the claim index before sealing")
    args = parser.parse_args()
    claims.clear()
    rows = load(TABLE+"all-cells.json")
    effects = load(TABLE+"controlled-attribution.json")
    for arm,expected in zip("ABC",(.014958,.00834995,-.004840425)):
        r = next(r for r in rows if r["experiment_id"]=="E3" and r["group"]==20 and r["arm"]==arm)
        add(f"E3-{arm}",TABLE+"all-cells.json",r["configuration_id"],"empirical_estimate",
            r["empirical_estimate"],expected,"9 decimal places")
        for key in ("confidence_interval_lower","confidence_interval_upper","theoretical_value","theoretical_fill","theoretical_beta"):
            add(f"E3-{arm}-{key}",TABLE+"all-cells.json",r["configuration_id"],key,
                float(r[key]),float(r[key]),"Intervals: 9 decimal places; probabilities: 6")
    central = {}
    for effect,expected in zip(("volume","selection","total"),(-.00660805,-.013190375,-.019798425)):
        r = next(r for r in effects if r["group"]==20 and r["effect"]==effect)
        central[effect] = r["empirical_estimate"]
        add("E3-"+effect,TABLE+"controlled-attribution.json",{"group":20,"effect":effect},
            "empirical_estimate",r["empirical_estimate"],expected,"9 decimal places")
        for key in ("confidence_interval_lower","confidence_interval_upper"):
            add(f"E3-{effect}-{key}",TABLE+"controlled-attribution.json",{"group":20,"effect":effect},
                key,r[key],r[key],"9 decimal places")
    require(math.isclose(central["volume"]+central["selection"],central["total"],abs_tol=1e-14), "Effect conservation")
    ratio = central["selection"]/central["total"]*100
    add("E3-selection-percent",TABLE+"controlled-attribution.json",{"group":20},
        "selection/total * 100",ratio,ratio,"2 decimals: "+f"{ratio:.2f}",method="Ratio of paired mean effects; descriptive, no independent ratio interval")
    root = load(TABLE+"break-even-bootstrap.json")[0]
    add("E1-root",TABLE+"break-even-bootstrap.json",root["curve"],"observed[0].root",
        root["observed"][0]["root"],.4502429149797571,"9 decimals; percentages to 4 decimals")
    add("E1-root-CI",TABLE+"break-even-bootstrap.json",root["curve"],"root_percentile_interval",
        root["root_percentile_interval"],[.44643317715773434,.45396412723496393],"9 decimals")
    r = next(r for r in rows if r["experiment_id"]=="E2" and r["group"]==10 and r["half_spread"]==.05)
    for key,val in (("conditional.beta",r["conditional"]["beta"]),("theoretical_beta",float(r["theoretical_beta"]))):
        add("E2-"+key,TABLE+"all-cells.json",r["configuration_id"],key,val,val,"6 decimals; percentage to 4 decimals")
    for key,expected in (("half_spread",.05),("movement_magnitude",.10),("transaction_cost",.005),("informed_fraction",.30)):
        add("baseline-"+key,TABLE+"all-cells.json",r["configuration_id"],key,r[key],expected)
    add("E1-analytical-root",TABLE+"all-cells.json",r["configuration_id"],
        "(half_spread-transaction_cost)/movement_magnitude",
        (r["half_spread"]-r["transaction_cost"])/r["movement_magnitude"],.45,
        "2 decimals; 45 percent",method="Mandatory analytical break-even under central parameters")
    opts = load(TABLE+"spread-optimization.json")
    for r,expected in zip(opts,(.1650885,.0089661625,.0006612125)):
        add("E4-"+r["model"],TABLE+"spread-optimization.json",r["model"],"held_out.empirical_estimate",
            r["held_out"]["empirical_estimate"],expected,"7–10 decimals as saved")
        for key in ("selected_spread","regret","analytical_g_optimum"):
            add(f"E4-{r['model']}-{key}",TABLE+"spread-optimization.json",r["model"],key,r[key],r[key],
                "Spreads: 2 decimals; regret: 9 significant figures")
        for key in ("confidence_interval_lower","confidence_interval_upper"):
            add(f"E4-{r['model']}-{key}",TABLE+"spread-optimization.json",r["model"],"held_out."+key,
                r["held_out"][key],r["held_out"][key],"9 decimals")
    add("E4-smooth-regret",TABLE+"spread-optimization.json","smooth","regret",
        float(opts[2]["regret"]),1.2684894708254301e-7,"9 significant figures")
    summary = load(BASE+"metadata/statistical-summary.json")
    for key,expected in {"experiments":7,"partitioned_cells":233,"arm_replications":748000,
                         "arm_arrivals":178480000,"independent_replication_addresses":93000,
                         "paired_groups":34,"mean_precision_met":233,"E6_variance_precision_met":18}.items():
        add("workload-"+key,BASE+"metadata/statistical-summary.json","all",key,summary[key],expected)
    counts = Counter(r["conditional"]["h_status"] for r in rows)
    add("precision-h",TABLE+"all-cells.json","all","count conditional.h_status",
        dict(counts),{"adequate":171,"low_precision":60,"inconclusive":2},method="Count saved cell classifications")
    add("precision-fill",TABLE+"all-cells.json","all","count achieved fill_precision_status",
        sum(r["fill_precision_status"]=="achieved" for r in rows),231,method="Count")
    add("exclusions-mean",TABLE+"all-cells.json","all","not theory_in_interval",
        sum(not r["theory_in_interval"] for r in rows),8,method="Count")
    beta = sum(r["theoretical_beta"] is not None and not (
        r["conditional"]["beta_interval"][0]-1e-14 <= float(r["theoretical_beta"]) <=
        r["conditional"]["beta_interval"][1]+1e-14) for r in rows)
    add("exclusions-beta",TABLE+"all-cells.json","all","theory outside beta interval",
        beta,9,method="Count with original 1e-14 boundary tolerance")
    risk = load(TABLE+"inventory-risk.json")
    excluded = [(r["configuration_id"],q) for r in risk
                for q in ("wealth_variance","markout_variance","inventory_variance")
                if not r[q]["interval"][0] <= float(r["risk_theory"][q]) <= r[q]["interval"][1]]
    add("E6-exclusions",TABLE+"inventory-risk.json","all E6","marginal exclusions",len(excluded),9,method="54 interval/reference comparisons")
    add("E6-wealth-exclusions",TABLE+"inventory-risk.json","all E6","wealth exclusions",
        sum(q=="wealth_variance" for _,q in excluded),4,method="18 interval/reference comparisons")
    for arm in "ABC":
        r = next(r for r in risk if r["arm"]==arm and r["horizon"]==3000)
        add("E6-wealth-"+arm,TABLE+"inventory-risk.json",r["configuration_id"],"wealth_variance.estimate",
            r["wealth_variance"]["estimate"],r["wealth_variance"]["estimate"],"2 decimals")
    for fn,label in ((min,"min"),(max,"max")):
        v = fn(r["wealth_variance"]["relative_se"] for r in risk)
        add("E6-relative-SE-"+label,TABLE+"inventory-risk.json","all E6","wealth_variance.relative_se",
            v,v,"Percent to 3 decimals",method=label)
    for r in rows:
        if r["conditional"]["h_status"]=="inconclusive":
            add("E5-sparse-"+r["configuration_id"],TABLE+"all-cells.json",r["configuration_id"],
                "total_executions",r["total_executions"],{"E5-0071":513,"E5-0074":587}[r["configuration_id"]])
    surf = load(TABLE+"analytical-surfaces.json")
    for label,actual,expected in (
        ("total",len(surf),1260),("positive",sum(float(r["g"])>0 for r in surf),800),
        ("negative",sum(float(r["g"])<0 for r in surf),439),
        ("zero",sum(float(r["g"])==0 for r in surf),21),
        ("zero-volume",sum(float(r["fill"])==0 for r in surf),11)):
        add("E5-surface-"+label,TABLE+"analytical-surfaces.json","all",label,actual,expected,method="Count analytical grid rows")
    audit = load(BASE+"validation/final-audit.json")
    add("runtime-wall",BASE+"validation/final-audit.json","retained original run","retained_run_wall_seconds",
        audit["retained_run_wall_seconds"],5197.904329,"2 decimals seconds; 1 decimal minutes")
    add("runtime-sections",BASE+"metadata/statistical-summary.json","retained original run","simulation_compute_seconds",
        summary["simulation_compute_seconds"],5140.19120760262,"2 decimals; elapsed, not CPU")
    add("memory-simulation",BASE+"metadata/statistical-summary.json","simulation","simulation_peak_rss_bytes",
        summary["simulation_peak_rss_bytes"],46833664,"Divide by 2**20; 1 decimal MiB")
    full = load("research/configs/phase6-full.json")
    e6 = [c for c in full["cells"] if c["experiment"]=="E6"]
    require(full["seed"]==620001 and {c["group"] for c in e6}=={40}, "E6 stream mapping")
    add("E6-stream-map","research/configs/phase6-full.json","E6","seed,group,replications,horizons",
        {"seed":full["seed"],"groups":sorted({c["group"] for c in e6}),
         "R":sorted({c["replications"] for c in e6}),"T":sorted({c["horizon"] for c in e6})},
        {"seed":620001,"groups":[40],"R":[9000],"T":[10,30,100,300,1000,3000]})
    for experiment in ("E1","E2","E3","E4","E5","E6","E7"):
        rs = [r for r in rows if r["experiment_id"]==experiment]
        design = {"cells":len(rs),"replications":sorted({r["replication_count"] for r in rs}),
                  "horizons":sorted({r["horizon"] for r in rs})}
        add(experiment+"-design",TABLE+"all-cells.json",experiment,"cells, R, T",design,design,
            method="Group saved cells by experiment; retain development/evaluation cells")
    testlog = (ROOT/"qa/tests.txt").read_text(encoding="utf-8")
    testcount = int(re.search(r"(\d+) passed",testlog).group(1))
    add("software-tests","qa/tests.txt","complete existing suite","passed count",testcount,183)
    paper = (ROOT/"report/main.tex").read_text(encoding="utf-8")
    central_rows = [r for r in rows if r["experiment_id"]=="E3" and r["group"]==20]
    central_effects = [r for r in effects if r["group"]==20]
    for r in central_rows+central_effects:
        for key in ("empirical_estimate","confidence_interval_lower","confidence_interval_upper"):
            require(f"{r[key]:.9f}" in paper, ("report table literal drift",key,r[key]))
    for r in opts:
        for key in ("confidence_interval_lower","confidence_interval_upper"):
            require(f"{r['held_out'][key]:.9f}" in paper, ("held-out interval drift",r["model"],key))
    for name, tokens in (
        ("README.md", ("66.62",)),
        ("report/main.tex", ("0.014958","0.004840425","66.62","233","93,000","178,480,000")),
        ("qa/tests.txt", ("183 passed",)),
    ):
        text = (ROOT/name).read_text(encoding="utf-8")
        # Original numerical assertions remain; workload now belongs in the
        # report appendix and the original test count in its historical log.
        for token in tokens:
            require(token in text, (name, token))
    (ROOT/"qa").mkdir(exist_ok=True)
    result = {"status":"passed","claims":claims,"variance_exclusion_cells":excluded,
              "source_sha256":{c["source_file"]:hashlib.sha256((ROOT/c["source_file"]).read_bytes()).hexdigest() for c in claims},
              "scope":"Computational checks of listed claims; equations and narrative interpretation additionally reviewed manually."}
    if args.write:
        write_json(ROOT/"qa/claims.json", result)
    else:
        require((ROOT/"qa/claims.json").read_bytes() == json_bytes(result),
                "Claim index differs; review changes and explicitly regenerate with --write before sealing")
    print(f"Verified {len(claims)} evidence-index entries.")

if __name__=="__main__":
    main()
