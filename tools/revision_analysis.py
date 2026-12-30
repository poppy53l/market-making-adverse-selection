"""Reproduce post-study calculations and two analytical figures; no simulations."""
from dataclasses import asdict
from decimal import Decimal, localcontext
from pathlib import Path
import argparse
import json

from market_making_revision.attribution import reservation_attribution, reservation_optimum
from publication_io import require, write_json, write_text

ROOT = Path(__file__).resolve().parents[1]


def serial(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {k:serial(v) for k,v in value.items()}
    if isinstance(value, (tuple,list)):
        return [serial(v) for v in value]
    return value


def calculate():
    with localcontext() as ctx:
        ctx.prec=60
        central=reservation_attribution(".3",".05",".1",".005",20)
        optimization = {name:reservation_optimum(a,d,c,k) for name,a,d,c,k in [
            ("central",.3,.1,.005,20),("slow_uninformed_decay",.3,.1,.005,5),
            ("low_informed_mass",.01,.3,.005,20),("uninformed_only",0,.1,.005,20)]}
        rows=json.loads((ROOT/"research/results/phase7/tables/all-cells.json").read_text())
        risk=[r for r in rows if r["experiment_id"]=="E6"]
        # Retain the original numerical-boundary convention, not a new coverage rule.
        means=sum(not r["confidence_interval_lower"]-1e-14 <= r["theoretical_value"] <= r["confidence_interval_upper"]+1e-14 for r in rows)
        beta=sum(not r["conditional"]["beta_interval"][0]-1e-14 <= float(r["theoretical_beta"]) <= r["conditional"]["beta_interval"][1]+1e-14
                 for r in rows if r["theoretical_beta"] is not None)
        variances=sum(not r[q]["interval"][0] <= float(r["risk_theory"][q]) <= r[q]["interval"][1]
                      for r in risk for q in ("inventory_variance","markout_variance","wealth_variance"))
        require((means,beta,variances)==(8,9,9),"Original interval exclusion counts changed")
        effects=json.loads((ROOT/"research/results/phase7/tables/controlled-attribution.json").read_text())
        original={r["effect"]:Decimal(str(r["empirical_estimate"])) for r in effects if r["group"]==20}
        return serial({
            "classification":"post-study analytical extensions; no new Monte Carlo observations",
            "central_parameters":{"alpha":".30","spread":".05","movement":".10","cost":".005","k_U":20},
            "central":asdict(central), "mandatory_break_even":Decimal(".045")/Decimal(".1"),
            "original_empirical_selection_ratio":original["selection"]/original["total"],
            "optimization":optimization,
            "coverage":{"mean_exclusions":means,"composition_exclusions":beta,"variance_exclusions":variances,
                        "original_mean_composition_boundary_tolerance":1e-14,
                        "raw_float_mean_exclusions":sum(not r["confidence_interval_lower"] <= r["theoretical_value"] <= r["confidence_interval_upper"] for r in rows),
                        "raw_float_composition_exclusions":sum(not r["conditional"]["beta_interval"][0] <= float(r["theoretical_beta"]) <= r["conditional"]["beta_interval"][1] for r in rows),
                        "mean_intervals":len(rows),"composition_intervals":sum(r["theoretical_beta"] is not None for r in rows),
                        "variance_intervals":3*len(risk),
                        "nominal_233_expectation":Decimal(233)*Decimal(".05"),
                        "nominal_54_expectation":Decimal(54)*Decimal(".05")}})


def tex_table(data):
    r=data["central"]
    lines=[]
    for label,v,s,ratio in [("Volume first","volume_first","selection_second","volume_first_ratio"),
                           ("Selection first","volume_second","selection_first","selection_first_ratio"),
                           ("Shapley","shapley_volume","shapley_selection","shapley_ratio")]:
        lines.append(f"{label} & {Decimal(r[v]):+.9f} & {Decimal(r[s]):+.9f} & "
                     f"{Decimal(r['total']):+.9f} & {100*Decimal(r[ratio]):.4f}\\% \\\\")
    return ("\\begin{tabular}{@{}lrrrr@{}}\n"
            "\\toprule Order & Volume & Selection & Total & Selection/total\\\\ \\midrule\n"
            +"\n".join(lines)+"\n\\bottomrule\n\\end{tabular}\n")


def figures(data):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,
                         "axes.spines.top":False,"axes.spines.right":False,
                         "axes.grid":True,"grid.alpha":.18,"pdf.fonttype":42,
                         "svg.fonttype":"none","svg.hashsalt":"analytical-revision-1.1.0"})
    out=ROOT/"report/figures"
    def save(fig,name):
        for ext in ("pdf","svg","png"):
            metadata={"Creator":"Deterministic post-study analytical calculation"}
            if ext=="pdf":
                metadata.update(CreationDate=None,ModDate=None)
            elif ext=="svg":
                metadata["Date"]=None
            fig.savefig(out/f"{name}.{ext}",dpi=300,metadata=metadata)
            if ext == "svg":
                # Git's text normalization must not change sealed figure bytes.
                path = out/f"{name}.{ext}"
                write_text(path, path.read_text(encoding="utf-8"))
        plt.close(fig)
    params=data["central_parameters"]
    spread,cost,movement,rate=map(float,(params["spread"],params["cost"],params["movement"],params["k_U"]))
    a=np.linspace(0,1,501)
    net=spread-cost
    star=float(data["mandatory_break_even"])
    central_alpha=float(params["alpha"])
    scale=(1-np.exp(-rate*spread))*(1-a)
    v=-scale*(net-a*movement)
    s=-scale*a*movement
    fig,axes=plt.subplots(1,2,figsize=(10,3.8),layout="constrained")
    ax=axes[0]
    ax.plot(a[:-1],100*a[:-1]/star,color="#0072B2",label="Selection / total change")
    ax.plot(a[:-1],100*(1-a[:-1]/star),color="#D55E00",label="Volume / total change")
    ax.axhline(100,color="gray",ls=":",lw=1)
    ax.axhline(0,color="black",lw=.8)
    ax.axvline(star,color="gray",ls="--",lw=1)
    central_ratio=float(data["central"]["volume_first_ratio"])
    ax.scatter([central_alpha],[100*central_ratio],color="#0072B2",zorder=4)
    ax.annotate(r"$\alpha=0.30$: exact $2/3$",(central_alpha,100*central_ratio),xytext=(.02,130),
                arrowprops={"arrowstyle":"-","color":"gray"},fontsize=9)
    ax.text(.47,205,r"$\alpha^\star=0.45$",fontsize=9)
    ax.scatter([1,1],[100/star,100*(1-1/star)],facecolors="white",
               edgecolors=["#0072B2","#D55E00"],zorder=4)
    ax.set(xlabel=r"Informed arrival fraction $\alpha$",ylabel="Signed allocation / total change (%)",
           title="Relative attribution: undefined at "+r"$\alpha=1$")
    ax.legend(loc="lower left",fontsize=8)
    ax=axes[1]
    ax.plot(a,v,color="#D55E00",label="Volume effect")
    ax.plot(a,s,color="#0072B2",label="Selection effect")
    ax.plot(a,v+s,color="#333333",ls="--",label="Total change")
    ax.axhline(0,color="black",lw=.8)
    ax.axvline(star,color="gray",ls=":",lw=1)
    ax.set(xlabel=r"Informed arrival fraction $\alpha$",ylabel="Change in markout (currency / arrival)",
           title="Absolute effects vanish at "+r"$\alpha=1$")
    ax.legend(loc="lower right",fontsize=8)
    save(fig,"selection-break-even")
    r=data["central"]
    vs=list(map(lambda k:float(r[k]),["volume_first","volume_second","shapley_volume"]))
    ss=list(map(lambda k:float(r[k]),["selection_second","selection_first","shapley_selection"]))
    total=float(r["total"])
    fig,ax=plt.subplots(figsize=(8,3.8),layout="constrained")
    x=np.arange(3)
    bars1=ax.bar(x-.2,vs,.36,color="#D55E00",label="Volume contribution",zorder=3)
    bars2=ax.bar(x+.2,ss,.36,color="#0072B2",label="Selection contribution",zorder=3)
    ax.bar_label(bars1,fmt="%+.6f",padding=4,fontsize=9)
    ax.bar_label(bars2,fmt="%+.6f",padding=4,fontsize=9,
                 bbox={"facecolor":"white","edgecolor":"none","pad":1})
    ax.scatter(x,np.repeat(total,3),color="black",marker="D",s=35,label="Invariant total",zorder=4)
    ax.axhline(total,color="black",ls=":",lw=1)
    ax.axhline(0,color="black",lw=.8)
    ax.set_xticks(x,["Volume first","Selection first","Shapley"])
    ax.set(ylabel="Change in markout (currency / arrival)",ylim=(-.029,.009),
           title="Analytical allocation depends on the counterfactual path")
    ax.legend(loc="lower left",ncol=3,fontsize=8)
    save(fig,"attribution-paths")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="Verify committed analytical outputs without rewriting")
    parser.add_argument("--figures",action="store_true")
    args=parser.parse_args()
    data=calculate()
    path=ROOT/"qa/analytical-v1.1.0.json"
    table=ROOT/"report/attribution-table.tex"
    if args.check:
        require(json.loads(path.read_text())==data,"Analytical output mismatch")
        require(table.read_text()==tex_table(data),"Report numerical table mismatch")
        readme=(ROOT/"README.md").read_text(encoding="utf-8").replace("−","-")
        keys=[("Volume first","volume_first","selection_second","volume_first_ratio"),
              ("Selection first","volume_second","selection_first","selection_first_ratio"),
              ("Shapley","shapley_volume","shapley_selection","shapley_ratio")]
        for label,v,s,ratio in keys:
            row=next(line for line in readme.splitlines() if line.startswith("| "+label+" |"))
            values=[D.strip().replace("%","") for D in row.split("|")[2:-1]]
            expected=[f"{Decimal(data['central'][k]):.9f}" for k in (v,s,"total")]
            expected.append(f"{100*Decimal(data['central'][ratio]):.4f}")
            require(list(map(Decimal,values))==list(map(Decimal,expected)),"README analytical table mismatch")
    else:
        write_json(path,data)
        write_text(table,tex_table(data))
    if args.figures:
        figures(data)
    print("Post-study analytical calculations and original exclusion counts verified.")


if __name__=="__main__":
    main()
