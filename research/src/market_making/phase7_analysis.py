"""Statistical tables from verified saved Phase 7 replication summaries."""

from collections import Counter
from dataclasses import asdict
from decimal import Decimal
import csv
import json
from math import sqrt
from pathlib import Path
import time

import numpy as np
import psutil

from market_making.execution_analytical import (
    predict, probabilities, horizon_moments, break_even_fraction, derivatives,
)
from market_making.phase7_runner import (
    ROOT, OUT, TITLE, PARENT, load_plan, load_cell, freeze_selection, initialize,
    read_json, atomic_json, sha, now,
)
from market_making.research_protocol import execution, BASE, SPREADS, ALPHAS, MODELS, SENSITIVITIES
from market_making.research_statistics import (
    mean_interval, paired, variance_interval, variance_difference,
    wilson, conditional_statistics, break_even_grid, bootstrap_paired_curves,
)
from market_making.spread_grid import analyze_grid, reservation_candidates


def serial(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value,np.generic):
        return value.item()
    raise TypeError(type(value).__name__)


def save_table(name,rows):
    directory = OUT/"tables"
    directory.mkdir(exist_ok=True)
    # Each regeneration archives changed derived tables; raw observations stay immutable.
    for extension in ("json","csv"):
        path = directory/f"{name}.{extension}"
        if path.exists():
            archive = OUT/"superseded"/f"analysis-{time.time_ns()}"
            archive.mkdir(parents=True)
            path.rename(archive/path.name)
    payload = json.loads(json.dumps(rows,default=serial,allow_nan=False))
    atomic_json(directory/f"{name}.json",payload)
    if rows:
        fields = list(dict.fromkeys(k for row in payload for k in row))
        with (directory/f"{name}.csv").open("w",newline="",encoding="utf-8") as file:
            writer = csv.DictWriter(file,fieldnames=fields)
            writer.writeheader()
            for row in payload:
                writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v
                                 for k,v in row.items()})


def metric(values,theory=None,*,family=1,target=.001):
    result = mean_interval(values,family=family)
    return {"theoretical_value":float(theory) if theory is not None else None,
            "theoretical_decimal":str(theory) if theory is not None else None,
            "empirical_estimate":result["estimate"],"standard_error":result["se"],
            "confidence_interval_lower":result["interval"][0],
            "confidence_interval_upper":result["interval"][1],"half_width":result["half_width"],
            "absolute_error":abs(result["estimate"]-float(theory)) if theory is not None else None,
            "theory_in_interval":result["interval"][0]-1e-14 <= float(theory) <= result["interval"][1]+1e-14 if theory is not None else None,
            "precision_status":"achieved" if result["half_width"] <= target else "missed",
            "degeneracy":result["status"],"family_size":family,
            "statistical_method":"replication normal mean interval"}


def summarize(profile,cell,data):
    model = execution(cell)
    p = predict(model,cell["alpha"],cell["spread"],cell["movement"],cell["cost"])
    u,i = probabilities(model,cell["spread"],cell["movement"])
    T,R = cell["horizon"],len(data)
    g = data[:,1]*.001/T
    conditional = conditional_statistics(data[:,4],data[:,5],data[:,1]*.001,horizon=T,
        expected_fill=float(p.fill),spread=float(cell["spread"]),cost=float(cell["cost"]),movement=float(cell["movement"]))
    fill_interval = wilson(int(data[:,4].sum()),R*T)
    risks = horizon_moments(p,cell["movement"],T)
    inventory_second = mean_interval(data[:,3]**2)
    wvar = variance_interval(data[:,2]*.001)
    mvar = variance_interval(data[:,1]*.001)
    qvar = variance_interval(data[:,3])
    rms = sqrt(float(np.mean(data[:,3]**2)))
    derivative = None
    if cell["arm"] != "B":
        try:
            derivative = derivatives(model,cell["alpha"],cell["spread"],cell["movement"],cell["cost"])
        except ValueError:
            derivative = {"status":"threshold_discontinuity"}
    return {
        "experiment_id":cell["experiment"],"configuration_id":cell["id"],"seed_partition":profile,
        "seed":load_plan(profile)["seed"],"model":cell["model"],"arm":cell["arm"],"group":cell["group"],
        "scenario":cell.get("name",cell["model"]),"informed_fraction":cell["alpha"],
        "half_spread":float(cell["spread"]),"movement_magnitude":float(cell["movement"]),
        "transaction_cost":float(cell["cost"]),"execution_parameters":{"k_u":cell["k_u"],"k_i":cell["k_i"]},
        "horizon":T,"replication_count":R,"total_arrivals":R*T,
        "total_executions":int(data[:,4].sum()),"informed_execution_count":int(data[:,5].sum()),
        "informed_arrivals":int(data[:,6].sum()),"p_U":u,"p_I":i,
        **metric(g,p.per_arrival),"theoretical_fill":p.fill,
        "empirical_fill":float(data[:,4].sum()/(R*T)),"fill_interval":fill_interval,
        "fill_precision_status":"achieved" if max(abs(x-data[:,4].sum()/(R*T)) for x in fill_interval)<=.0025 else "missed",
        "theoretical_beta":p.beta,"theoretical_h":p.per_execution,
        "selection_uplift":conditional["beta"]-cell["alpha"] if conditional["beta"] is not None else None,
        "conditional":conditional,"derivatives":derivative,
        "risk_theory":risks,"inventory_mean":mean_interval(data[:,3]),
        "inventory_variance":qvar,"inventory_rms":rms,
        "inventory_rms_interval":[sqrt(max(0,x)) for x in inventory_second["interval"]],
        "wealth_mean":mean_interval(data[:,2]*.001),"wealth_variance":wvar,
        "wealth_sd":sqrt(wvar["estimate"]),"wealth_sd_interval":[sqrt(x) for x in wvar["interval"]],
        "markout_variance":mvar,"loss_probability":float(np.mean(data[:,2]<0)),
        "loss_interval":wilson(int(np.sum(data[:,2]<0)),R),
        "drawdown":mean_interval(data[:,7]*.001),"time_rms_inventory":mean_interval(data[:,8]),
        "variance_precision_status":"achieved" if wvar["relative_se"] is not None and wvar["relative_se"]<=.05 else "undefined" if wvar["relative_se"] is None else "missed",
        "mean_to_sd":float(data[:,2].mean()*.001/sqrt(wvar["estimate"])) if wvar["estimate"] else None,
        "mean_to_sd_theoretical_limit":float(p.per_arrival)*sqrt(2)/(float(cell["movement"])*sqrt(float(p.fill))) if p.fill and float(cell["movement"]) else None,
    }


def roots(x,g,f,threshold=None,interpolate=False):
    out = []
    for j in range(len(x)):
        if f[j] == 0:
            continue
        if g[j] == 0:
            out.append({"kind":"sample_zero","bracket":[float(x[j]),float(x[j])],
                        "root":float(x[j]) if interpolate else None})
        if j and f[j-1]>0 and g[j-1]*g[j]<0:
            jump = threshold is not None and x[j-1]<threshold<=x[j]
            out.append({"kind":"discontinuity_bracket" if jump else "continuous_bracket",
                        "bracket":[float(x[j-1]),float(x[j])],
                        "root":float(x[j-1]-g[j-1]*(x[j]-x[j-1])/(g[j]-g[j-1])) if interpolate and not jump else None})
    return out


def bootstrap_roots(label,x,curve,f,seed,*,threshold=None,interpolate=False):
    samples = bootstrap_paired_curves(curve,seed=seed,draws=2000)
    counts = Counter()
    unique = []
    brackets = Counter()
    for g in samples:
        r = roots(x,g,f,threshold,interpolate)
        topology = "no_root" if not r else "multiple" if len(r)>1 else r[0]["kind"]
        counts[topology] += 1
        if len(r)==1 and r[0]["kind"] != "discontinuity_bracket":
            unique.append(r[0])
        for item in r:
            brackets[str(item["bracket"])] += 1
    eligible = len(unique)>=1900
    values = [r["root"] for r in unique if r["root"] is not None]
    return {"curve":label,"bootstrap_seed":seed,"draws":2000,"topology_counts":dict(counts),
            "bracket_counts":dict(brackets),"observed":roots(x,curve.mean(axis=0),f,threshold,interpolate),
            "unique_branch_fraction":len(unique)/2000,
            "root_percentile_interval":np.quantile(values,[.025,.975]).tolist() if eligible and values and interpolate else None,
            "bracket_endpoint_percentile_envelope":[float(np.quantile([r["bracket"][0] for r in unique],.025)),
                float(np.quantile([r["bracket"][1] for r in unique],.975))] if eligible else None,
            "zero_volume_grid_points":[float(a) for a,b in zip(x,f) if b==0],
            "interpolation":"affine alpha only" if interpolate else "none; spread brackets"}


def main():
    began = time.perf_counter()
    initialize()
    frozen = freeze_selection()
    rows, arrays, cells, runtime = [], {}, {}, []
    for profile in ("quick","full","evaluation"):
        for cell in load_plan(profile)["cells"]:
            key = (profile,cell["id"])
            data = load_cell(profile,cell)
            arrays[key],cells[key] = data,cell
            rows.append(summarize(profile,cell,data))
            state = read_json(OUT/"checkpoints"/profile/cell["id"]/"checkpoint.json")
            if profile=="evaluation" and state["start"] <= frozen["timestamp"]:
                raise ValueError("evaluation began before development selection was frozen")
            runtime.append({"seed_partition":profile,"configuration_id":cell["id"],"experiment_id":cell["experiment"],
                "start":state["start"],"finish":state["finish"],"replications":state["completed"],
                "arm_arrivals":state["arrivals"],"compute_seconds":state["compute_seconds"],
                "peak_rss_bytes":state["peak_rss_bytes"],"memory_method":state["memory_method"],
                "output_sha256":state["output_sha256"],"status":state["status"]})
    if len(rows)!=233 or sum(r["total_arrivals"] for r in rows)!=178480000:
        raise ValueError("incomplete matrix")
    save_table("all-cells",rows)
    for name,e in (("baseline-profitability","E1"),("execution-selection","E2"),
                   ("surface-validation","E5"),("inventory-risk","E6"),("sensitivity-simulations","E7")):
        save_table(name,[r for r in rows if r["experiment_id"]==e])
    save_table("statistical-precision",[{k:r[k] for k in (
        "experiment_id","configuration_id","seed_partition","replication_count","total_arrivals",
        "theoretical_value","empirical_estimate","standard_error","confidence_interval_lower",
        "confidence_interval_upper","half_width","absolute_error","theory_in_interval",
        "precision_status","variance_precision_status","conditional")} for r in rows])
    save_table("runtime-memory",runtime)

    effects = []
    for group in range(20,26):
        group_cells = {c["arm"]:c for (p,_),c in cells.items() if p=="full" and c["group"]==group}
        data = {a:arrays[("full",c["id"])] for a,c in group_cells.items()}
        predictions = {a:predict(execution(c),c["alpha"],c["spread"],c["movement"],c["cost"]) for a,c in group_cells.items()}
        if not np.array_equal(data["B"][:,1]-data["A"][:,1]+data["C"][:,1]-data["B"][:,1],
                              data["C"][:,1]-data["A"][:,1]):
            raise AssertionError("integer additive conservation failed")
        for effect,left,right in (("volume","B","A"),("selection","C","B"),("total","C","A")):
            a,b = data[left],data[right]
            T = group_cells[left]["horizon"]
            contrast = paired(a[:,0],a[:,1]*.001/T,b[:,0],b[:,1]*.001/T,family=18)
            effects.append({"experiment_id":"E3","group":group,"scenario":group_cells[left]["name"],
                "effect":effect,"replication_count":len(a),"seed_partition":"full",
                **metric((a[:,1]-b[:,1])*.001/T,predictions[left].per_arrival-predictions[right].per_arrival,family=18),
                "CRN_variance_ratio":contrast["CRN_variance_ratio"],"additive_conservation":"exact integer per replication"})
    save_table("controlled-attribution",effects)

    surfaces, boundaries, grids = [], [], []
    for model_params in MODELS:
        c = BASE|model_params
        model = execution(c)
        for alpha in ALPHAS:
            grid = analyze_grid(model,alpha,c["movement"],c["cost"],SPREADS)
            for r in grid["rows"]:
                surfaces.append({"model":c["model"],"informed_fraction":alpha,
                    "half_spread":r["spread"],"g":r["g"],"h":r["h"],"fill":r["fill"],"beta":r["beta"],
                    "source":"analytical_not_simulated","profit_sign":int(r["g"]>0)-int(r["g"]<0)})
            boundaries.append({"model":c["model"],"alpha":alpha,"axis":"spread","source":"analytical",
                "classifications":break_even_grid(SPREADS,[r["g"] for r in grid["rows"]],[r["fill"] for r in grid["rows"]],
                    discontinuities=[float(c["movement"])] if c["model"]=="reservation" else [])})
        for spread in SPREADS:
            u,i = probabilities(model,spread,c["movement"])
            boundaries.append({"model":c["model"],"spread":spread,"axis":"alpha","source":"analytical",
                               **break_even_fraction(spread,c["movement"],c["cost"],u,i)})
        grids.append({"model":c["model"],"grid":analyze_grid(model,.3,c["movement"],c["cost"],SPREADS)})
    save_table("analytical-surfaces",surfaces)
    save_table("analytical-grids",grids)

    optimization = []
    for choice in frozen["selection"]["choices"]:
        group = choice["group"]
        eval_cells = sorted([c for (p,_),c in cells.items() if p=="evaluation" and c["group"]==group],key=lambda c:float(c["spread"]))
        selected = next(c for c in eval_cells if c["spread"]==choice["spread"])
        data = arrays[("evaluation",selected["id"])]
        grid = next(g["grid"] for g in grids if g["model"]==selected["model"])
        optimum = grid["per_arrival_optimum"]
        index = eval_cells.index(selected)
        comparison_spreads = {".05",*[str(s) for s in optimum["spreads"]]}
        comparison_spreads.update(c["spread"] for j,c in enumerate(eval_cells) if abs(j-index)==1)
        contrasts = []
        for target in eval_cells:
            if any(Decimal(target["spread"])==Decimal(s) for s in comparison_spreads):
                other = arrays[("evaluation",target["id"])]
                contrasts.append({"reference_spread":target["spread"],
                    **paired(data[:,0],data[:,1]*.001/100,other[:,0],other[:,1]*.001/100)})
        gselected = predict(execution(selected),selected["alpha"],selected["spread"],selected["movement"],selected["cost"]).per_arrival
        evaluation = next(r for r in rows if r["seed_partition"]=="evaluation" and r["configuration_id"]==selected["id"])
        optimization.append({"model":selected["model"],"group":group,"selected_spread":selected["spread"],
            "selection_checksum":frozen["checksum"],"selection_frozen_at":frozen["timestamp"],
            "analytical_g_optimum":optimum,"analytical_h_optimum":grid["per_execution_optimum"],
            "boundary_solution":any(s in (Decimal(".01"),Decimal(".20")) for s in optimum["spreads"]),
            "zero_volume_ticks":[r["spread"] for r in grid["rows"] if not r["fill"]],
            "regret":optimum["value"]-gselected,"near_optimal":optimum["value"]-gselected<=Decimal(".001"),
            "held_out":evaluation,"paired_contrasts":contrasts,
            "continuous_reservation":reservation_candidates(.3,.1,.005,20,.01,.20) if selected["model"]=="reservation" else None})
    save_table("spread-optimization",optimization)

    sensitivity = []
    for params in SENSITIVITIES:
        c = BASE|params
        grid = analyze_grid(execution(c),c["alpha"],c["movement"],c["cost"],SPREADS)
        sensitivity.append({"scenario":params["name"],"parameters":c,"g_optimum":grid["per_arrival_optimum"],
            "h_optimum":grid["per_execution_optimum"],
            "near_optimal_spreads":[r["spread"] for r in grid["rows"] if grid["per_arrival_optimum"]["value"]-r["g"]<=Decimal(".001")],
            "grid":grid,"break_even_alpha_at_baseline":break_even_fraction(c["spread"],c["movement"],c["cost"],
                *probabilities(execution(c),c["spread"],c["movement"]))})
    save_table("sensitivity-analysis",sensitivity)

    bootstraps = []
    for experiment in ("E1","E4","E5"):
        profile = "quick" if experiment=="E4" else "full"
        groups = sorted({c["group"] for (p,_),c in cells.items() if p==profile and c["experiment"]==experiment})
        for group in groups:
            gc = [c for (p,_),c in cells.items() if p==profile and c["group"]==group]
            spreads = sorted({c["spread"] for c in gc}) if experiment=="E5" else [None]
            for offset,spread in enumerate(spreads):
                cc = [c for c in gc if spread is None or c["spread"]==spread]
                axis = "spread" if experiment=="E4" else "alpha"
                cc.sort(key=lambda c:float(c[axis]))
                x = [float(c[axis]) for c in cc]
                matrix = np.column_stack([arrays[(profile,c["id"])][:,1]*.001/c["horizon"] for c in cc])
                f = [float(predict(execution(c),c["alpha"],c["spread"],c["movement"],c["cost"]).fill) for c in cc]
                seed = 660001+1000*int(experiment[1])+group+offset*100000
                bootstraps.append(bootstrap_roots(f"{experiment}-group{group}-s{spread}",x,matrix,f,seed,
                    threshold=float(cc[0]["movement"]) if experiment=="E4" and cc[0]["model"]=="reservation" else None,
                    interpolate=experiment!="E4"))
    save_table("break-even-behavior",boundaries)
    save_table("break-even-bootstrap",bootstraps)

    selection_changes = []
    for group in range(10,14):
        cc = sorted([c for (p,_),c in cells.items() if p=="full" and c["group"]==group],key=lambda c:float(c["spread"]))
        for left,right in zip(cc[1:],cc[:-1]):
            a,b = [arrays[("full",c["id"])] for c in (left,right)]
            ba,bb = a[:,5].sum()/a[:,4].sum(),b[:,5].sum()/b[:,4].sum()
            # Replication-level ratio influence functions retain paired covariance.
            influence = (a[:,5]-ba*a[:,4])/a[:,4].mean()-(b[:,5]-bb*b[:,4])/b[:,4].mean()
            interval = mean_interval(influence)
            selection_changes.append({"group":group,"model":left["model"],"from_spread":right["spread"],
                "to_spread":left["spread"],"beta_change":float(ba-bb),"se":interval["se"],
                "interval":[float(ba-bb-interval["half_width"]),float(ba-bb+interval["half_width"])],
                "method":"paired ratio influence normal approximation; see individual sparse statuses",
                "crosses_threshold":left["model"]=="reservation" and float(right["spread"])<.1<=float(left["spread"])})
    save_table("selection-changes",selection_changes)

    distributions,matched_risk,wealth_cdf = [],[],[]
    for T in (10,30,100,300,1000,3000):
        cc = {c["arm"]:c for (p,_),c in cells.items() if p=="full" and c["experiment"]=="E6" and c["horizon"]==T}
        for arm,c in cc.items():
            data = arrays[("full",c["id"])]
            f = float(predict(execution(c),c["alpha"],c["spread"],c["movement"],c["cost"]).fill)
            pmf = np.array([1.])
            for _ in range(T):
                pmf = np.convolve(pmf,[f/2,1-f,f/2])
            values,counts = np.unique(data[:,3].astype(int),return_counts=True)
            hist = dict(zip(values,counts))
            for q in range(-T,T+1):
                if pmf[q+T] > 1e-12 or q in hist:
                    n = int(hist.get(q,0))
                    distributions.append({"horizon":T,"arm":arm,"inventory":q,"count":n,
                        "empirical_probability":n/len(data),"theoretical_probability":float(pmf[q+T]),
                        "pointwise_interval":wilson(n,len(data)),"theory_method":"float64 IID convolution"})
            if T in (100,1000,3000):
                # Grid fixed from theory before consulting empirical distribution.
                r = horizon_moments(predict(execution(c),c["alpha"],c["spread"],c["movement"],c["cost"]),c["movement"],T)
                mean,sd = float(r["wealth_mean"]),sqrt(float(r["wealth_variance"]))
                for x in np.linspace(mean-4*sd,mean+4*sd,161):
                    n = int(np.sum(data[:,2]*.001<=x))
                    wealth_cdf.append({"horizon":T,"arm":arm,"x":float(x),"cdf":n/len(data),
                        "interval":wilson(n,len(data)),"theoretical_mean":mean,"theoretical_sd":sd})
        b,a = arrays[("full",cc["B"]["id"])],arrays[("full",cc["C"]["id"])]
        pb,pc = [predict(execution(cc[k]),cc[k]["alpha"],cc[k]["spread"],cc[k]["movement"],cc[k]["cost"]) for k in "BC"]
        f = float(pc.fill)
        cdf_differences = []
        for q in sorted(set(round(z*sqrt(T*f)) for z in (-3,-2,-1,0,1,2,3))):
            cdf_differences.append({"inventory_threshold":q,**paired(a[:,0],(a[:,3]<=q).astype(float),
                b[:,0],(b[:,3]<=q).astype(float))})
        matched_risk.append({"horizon":T,"theoretical_variance_difference":T*(pc.variance-pb.variance),
            **variance_difference(a[:,0],a[:,2]*.001,b[:,0],b[:,2]*.001),
            "inventory_cdf_differences":cdf_differences})
    save_table("inventory-distributions",distributions)
    save_table("matched-inventory-risk",matched_risk)
    save_table("wealth-cdf",wealth_cdf)
    summary = {"title":TITLE,"parent":PARENT,"status":"complete","experiments":7,"partitioned_cells":233,
        "arm_replications":sum(r["replication_count"] for r in rows),
        "arm_arrivals":sum(r["total_arrivals"] for r in rows),
        "independent_replication_addresses":sum(sum({c["group"]:c["replications"] for c in load_plan(p)["cells"]}.values()) for p in ("quick","full","evaluation")),
        "paired_groups":sum(len({c["group"] for c in load_plan(p)["cells"]}) for p in ("quick","full","evaluation")),
        "mean_precision_met":sum(r["precision_status"]=="achieved" for r in rows),
        "pointwise_mean_CI_exclusions":[f'{r["seed_partition"]}/{r["configuration_id"]}' for r in rows if not r["theory_in_interval"]],
        "E3_family_CI_exclusions":[r["scenario"]+"/"+r["effect"] for r in effects if not r["theory_in_interval"]],
        "E6_variance_precision_met":sum(r["variance_precision_status"]=="achieved" for r in rows if r["experiment_id"]=="E6"),
        "conditional_beta_statuses":dict(Counter(r["conditional"]["beta_status"] for r in rows)),
        "conditional_h_statuses":dict(Counter(r["conditional"]["h_status"] for r in rows)),
        "simulation_compute_seconds":sum(r["compute_seconds"] for r in runtime),
        "simulation_peak_rss_bytes":max(r["peak_rss_bytes"] for r in runtime),
        "analysis_peak_rss_bytes":getattr(psutil.Process().memory_info(),"peak_wset",psutil.Process().memory_info().rss),
        "retained_input_array_bytes":sum(a.nbytes for a in arrays.values()),
        "analysis_seconds":time.perf_counter()-began,"completed":now()}
    atomic_json(OUT/"metadata/statistical-summary.json",summary)
    print(json.dumps(summary,indent=2))


if __name__ == "__main__":
    main()
