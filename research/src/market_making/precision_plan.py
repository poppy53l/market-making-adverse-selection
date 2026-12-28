"""Analytical budget tables and pilot-based projections; never runs simulations."""

import json
from math import ceil, log, sqrt
from pathlib import Path
from statistics import NormalDist

from market_making.controlled import paired_markout_variance
from market_making.execution_analytical import predict, probabilities
from market_making.research_protocol import execution, make_plan, workload


def build():
    pilot = json.loads(Path("results/metadata/phase6-pilot.json").read_text())
    pilot_plan = make_plan("pilot")
    timings = {c["id"]: c["seconds"] for c in pilot["cells"]}
    # Include tape creation, path summaries and fixed per-replication overhead.
    # Use the slowest observed per-replication rate at the next tested horizon.
    rates = {t: max(timings[c["id"]]/c["replications"] for c in pilot_plan["cells"]
                    if c["horizon"] == t) for t in (100,1000,3000)}
    z = NormalDist().inv_cdf(.975)
    rows, comparisons, totals, experiments = [], [], {}, {}
    for profile in ("quick","full","evaluation"):
        plan = make_plan(profile)
        seconds = 0.
        for cell in plan["cells"]:
            model = execution(cell)
            p = predict(model,cell["alpha"],cell["spread"],cell["movement"],cell["cost"])
            n = cell["replications"]*cell["horizon"]
            half = z*sqrt(float(p.variance)/n)
            predicted_fills = n*float(p.fill)
            rows.append({"profile":profile,"cell":cell["id"],"expected_executions":predicted_fills,
                         "g_half_width":half,"g_target":.001,"g_target_predicted_met":half<=.001,
                         "R_formula_for_g":ceil(z*z*float(p.variance)/(cell["horizon"]*.001**2)),
                         "beta_worst_case_half_width_planning":z/(2*sqrt(predicted_fills)) if predicted_fills else None,
                         "h_hoeffding_half_width_planning":float(cell["movement"])*sqrt(2*log(40)/predicted_fills) if predicted_fills else None})
            t = next(t for t in rates if t >= cell["horizon"])
            projected = rates[t]*cell["replications"]
            seconds += projected
            key = profile+"/"+cell["experiment"]
            e = experiments.setdefault(key,dict(cells=0,arm_replications=0,arm_arrivals=0,seconds=0.))
            e["cells"] += 1
            e["arm_replications"] += cell["replications"]
            e["arm_arrivals"] += n
            e["seconds"] += projected
            if cell["experiment"] == "E3" and cell["arm"] == "C":
                arms = {c["arm"]:c for c in plan["cells"] if c["group"] == cell["group"]}
                for effect, left, right in (("volume","B","A"),("selection","C","B"),("total","C","A")):
                    params = []
                    for arm in (left,right):
                        c = arms[arm]
                        params.append((c["spread"],c["cost"],*probabilities(execution(c),c["spread"],c["movement"])))
                    v = paired_markout_variance(cell["alpha"],cell["movement"],*params)
                    z_family = NormalDist().inv_cdf(1-.05/36)
                    width = z_family*sqrt(float(v)/n)
                    comparisons.append({"cell":cell["id"],"effect":effect,"family":18,
                                        "predicted_half_width":width,"target_met":width<=.001,
                                        "R_formula":ceil(z_family*z_family*float(v)/(cell["horizon"]*.001**2))})
        totals[profile] = workload(plan) | {"seconds_horizon_stratified":seconds,
                                           "seconds_3x_allowance":3*seconds}
    risk_se = [c["wealth_variance"]["relative_se"] for c in pilot["cells"][:9]]
    return {"kind":"planning_only_analytical_no_final_simulation",
            "runtime_method":"maximum observed seconds/replication at next pilot horizon; 3x allowance",
            "pilot_seconds_per_replication":rates,"profiles":totals,"experiments":experiments,
            "risk_relative_SE_pilot_range":[min(risk_se),max(risk_se)],
            "risk_relative_SE_scaled_R9000_range":[min(risk_se)*sqrt(200/9000),max(risk_se)*sqrt(200/9000)],
            "cells":rows,"E3_paired_precision":comparisons}


if __name__ == "__main__":
    output = Path("results/metadata/phase6-precision-plan.json")
    if output.exists():
        raise ValueError("preserve previous planning records; use a versioned amendment")
    result = build()
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:result[k] for k in ("profiles","experiments","risk_relative_SE_scaled_R9000_range")},indent=2))
