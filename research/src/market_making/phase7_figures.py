"""Regenerate all ten scientific figures exclusively from saved research tables."""

import argparse
from math import sqrt
from pathlib import Path
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.lines import Line2D
import numpy as np
import psutil

from market_making.phase7_runner import OUT, read_json, atomic_json, sha, now

COLORS = {"mandatory":"#0072B2","reservation":"#009E73","smooth":"#CC79A7",
          "A":"#0072B2","B":"#E69F00","C":"#009E73"}
NAMES = {"mandatory":"Mandatory","reservation":"Reservation","smooth":"Smooth (80, 20)",
         "A":"A · Mandatory","B":"B · Matched volume","C":"C · Selective"}
STEMS = [
    "01-profitability-informed-participation","02-arrival-execution-composition",
    "03-controlled-profitability-attribution","04-execution-probability-spread",
    "05-profit-per-arrival-spread","06-profit-per-execution-spread",
    "07-profitability-heatmap","08-inventory-risk-scaling",
    "09-terminal-wealth-distributions","10-optimal-spread-sensitivity",
]


def style():
    plt.rcParams.update({
        "font.family":"DejaVu Sans","font.size":10,"axes.titlesize":11,"axes.labelsize":10,
        "legend.fontsize":8,"figure.facecolor":"white","axes.facecolor":"white",
        "axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,
        "grid.alpha":.18,"grid.linewidth":.6,"lines.linewidth":1.6,
        "savefig.dpi":300,"svg.fonttype":"none","pdf.fonttype":42,
    })


def table(name,root=OUT):
    return read_json(root/"tables"/f"{name}.json")


def segmented(ax,x,y,model,*,threshold=.1,**kwargs):
    x,y = np.asarray(x,dtype=float),np.asarray(y,dtype=float)
    if model=="reservation":
        for j,mask in enumerate((x<threshold,x>=threshold)):
            options = kwargs if j==0 else kwargs|{"label":"_nolegend_"}
            ax.plot(x[mask],y[mask],**options)
    else:
        ax.plot(x,y,**kwargs)


def errors(ax,x,est,lower,upper,**kwargs):
    est = np.asarray(est,dtype=float)
    ax.errorbar(x,est,yerr=np.maximum(0,np.array([est-np.asarray(lower),np.asarray(upper)-est])),
                fmt="o",ms=3.5,capsize=2,elinewidth=1,**kwargs)


def save(fig,index,caption,root=OUT):
    folder = root/"figures"
    folder.mkdir(parents=True,exist_ok=True)
    fig.suptitle(f"{index}. {caption}",fontsize=14,fontweight="bold")
    # Constrained layout is solved by the renderer before each export.
    for extension in ("png","pdf","svg"):
        fig.savefig(folder/f"{STEMS[index-1]}.{extension}",dpi=300,
                    metadata={"Creator":"Phase 7 saved-data scientific visualization"} if extension!="png" else None)
    plt.close(fig)


def generate(root=OUT):
    began = time.perf_counter()
    style()
    all_rows = table("all-cells",root)
    grids = {r["model"]:r["grid"]["rows"] for r in table("analytical-grids",root)}
    opts = {r["model"]:r for r in table("spread-optimization",root)}
    baseline = table("baseline-profitability",root)
    fig,ax = plt.subplots(2,1,figsize=(8,6),sharex=True,layout="constrained",gridspec_kw={"height_ratios":[2,1]})
    x = [r["informed_fraction"] for r in baseline]
    theory = np.array([r["theoretical_value"] for r in baseline])
    est = np.array([r["empirical_estimate"] for r in baseline])
    lo,hi = [np.array([r[k] for r in baseline]) for k in ("confidence_interval_lower","confidence_interval_upper")]
    ax[0].plot(x,theory,color=COLORS["mandatory"],label="Analytical expectation")
    errors(ax[0],x,est,lo,hi,color="#222222",label="Simulation · pointwise 95% CI")
    ax[0].axhline(0,color="#555555",lw=.8)
    ax[0].axvline(.45,color="#555555",ls=":",label=r"Analytical break-even $\alpha=0.45$")
    ax[0].set_ylabel("Net markout (currency/arrival)")
    ax[0].legend(loc="lower left")
    errors(ax[1],x,est-theory,lo-theory,hi-theory,color=COLORS["mandatory"])
    ax[1].axhline(0,color="#555555",lw=.8)
    ax[1].set(xlabel="Informed arrival fraction",ylabel="Simulation − theory\n(currency/arrival)")
    save(fig,1,"Profitability versus informed participation",root)

    selection = table("execution-selection",root)
    fig,axes = plt.subplots(2,2,figsize=(10,7),sharex=True,sharey=True,layout="constrained")
    titles = ["Reservation (20)","Smooth (80, 20): adverse","Smooth (20, 20): equal","Smooth (20, 60): favorable"]
    colors = [COLORS["reservation"],COLORS["smooth"],"#0072B2","#D55E00"]
    for ax,group,title,color in zip(axes.flat,range(10,14),titles,colors):
        rows = sorted([r for r in selection if r["group"]==group],key=lambda r:r["half_spread"])
        x = [r["half_spread"] for r in rows]
        segmented(ax,x,[float(r["theoretical_beta"]) for r in rows],rows[0]["model"],color=color,label="Analytical executed share")
        for r in rows:
            c = r["conditional"]
            if c["beta"] is not None:
                errors(ax,[r["half_spread"]],[c["beta"]],[c["beta_interval"][0]],[c["beta_interval"][1]],color=color)
        ax.axhline(.3,color="#555555",ls="--",label="Arrival fraction = 0.30")
        if group==10:
            ax.axvline(.1,color="#777777",ls=":",lw=.8)
        ax.set(title=title,ylim=(-.04,1.04),xlabel="Half-spread (currency)",ylabel="Informed fraction")
    axes[0,0].legend(loc="upper left")
    fig.supxlabel("Points: simulation; whiskers: pointwise Wilson 95% intervals",fontsize=9)
    save(fig,2,"Arrival share versus execution share",root)

    effects = table("controlled-attribution",root)
    fig,axes = plt.subplots(1,2,figsize=(12,6),layout="constrained",sharey=True)
    labels = ["Reservation below","Reservation threshold","Negative baseline","Smooth adverse","Smooth favorable","Smooth equal"]
    for j,group in enumerate(range(20,26)):
        for k,arm in enumerate("ABC"):
            r = next(r for r in all_rows if r["experiment_id"]=="E3" and r["group"]==group and r["arm"]==arm)
            y = j+(k-1)*.19
            axes[0].plot(r["theoretical_value"],y,"|",color=COLORS[arm],ms=12)
            axes[0].errorbar(r["empirical_estimate"],y,xerr=r["half_width"],fmt="o",ms=4,capsize=2,
                            color=COLORS[arm],label=NAMES[arm] if j==0 else None)
        for k,effect in enumerate(("volume","selection","total")):
            r = next(r for r in effects if r["group"]==group and r["effect"]==effect)
            color = ["#E69F00","#009E73","#333333"][k]
            y = j+(k-1)*.19
            axes[1].plot(r["theoretical_value"],y,"|",color=color,ms=12)
            axes[1].errorbar(r["empirical_estimate"],y,xerr=r["half_width"],fmt="o",ms=4,capsize=2,color=color,
                            label=effect.title() if j==0 else None)
    for ax in axes:
        ax.axvline(0,color="#777777",lw=.8)
        ax.set_yticks(range(6),labels)
        ax.set_xlabel("Currency per potential arrival")
        ax.legend(loc="upper center",bbox_to_anchor=(.5,-.12),ncol=3,fontsize=8)
    axes[0].invert_yaxis()
    axes[0].set_title("A / B / C outcomes · pointwise 95% CIs")
    axes[1].set_title("Paired effects · simultaneous 18-effect family")
    fig.supxlabel("Vertical ticks: analytical values. Absolute effects; no percentage attribution.",fontsize=9)
    save(fig,3,"Controlled profitability attribution",root)

    for index,field,ylabel,title in (
        (4,"fill","Execution probability","Execution probability versus half-spread"),
        (5,"g","Currency per potential arrival","Expected profit per arrival versus half-spread"),
        (6,"h","Currency per execution","Expected profit per execution versus half-spread")):
        fig,axes = plt.subplots(1,3,figsize=(12,4.5),layout="constrained")
        for ax,model in zip(axes,("mandatory","reservation","smooth")):
            rows = sorted([r for r in all_rows if r["seed_partition"]=="evaluation" and r["model"]==model],key=lambda r:r["half_spread"])
            g = grids[model]
            x = [float(r["spread"]) for r in g]
            y = [float(r[field]) if r[field] is not None else np.nan for r in g]
            segmented(ax,x,y,model,color=COLORS[model],label="Analytical")
            for r in rows:
                if field=="fill":
                    val,ci = r["empirical_fill"],r["fill_interval"]
                elif field=="g":
                    val,ci = r["empirical_estimate"],[r["confidence_interval_lower"],r["confidence_interval_upper"]]
                else:
                    val,ci = r["conditional"]["h"],r["conditional"]["h_interval"]
                if val is not None:
                    errors(ax,[r["half_spread"]],[val],[ci[0]],[ci[1]],color=COLORS[model],
                           markerfacecolor="white" if field=="h" and r["conditional"]["h_status"]!="adequate" else COLORS[model])
                else:
                    ax.text(r["half_spread"],.03,"×",transform=ax.get_xaxis_transform(),ha="center")
            ax.axvline(.05,color="#777777",ls=":",lw=1,label="Fixed baseline")
            if field=="g":
                ax.axvline(float(opts[model]["selected_spread"]),color=COLORS[model],ls="--",lw=1,label="Frozen selection")
                for s in opts[model]["analytical_g_optimum"]["spreads"]:
                    ax.plot(float(s),float(opts[model]["analytical_g_optimum"]["value"]),"*",ms=11,
                            color="#222222",label="Analytical grid optimum")
            if field in ("g","h"):
                ax.axhline(0,color="#555555",lw=.8)
            ax.set(title=NAMES[model],xlabel="Half-spread (currency)",ylabel=ylabel)
            if field=="fill":
                ax.set_ylim(-.03,1.06)
            ax.legend(loc="best")
        note = ("Open markers: conditional precision below adequate; ×: undefined. Hoeffding 95% intervals."
                if field=="h" else "Points: independent evaluation. Pointwise 95% intervals may be smaller than markers.")
        fig.supxlabel(note,fontsize=9)
        save(fig,index,title,root)

    surfaces = table("analytical-surfaces",root)
    boundaries = table("break-even-behavior",root)
    fig,axes = plt.subplots(1,3,figsize=(12,4.6),layout="constrained",sharey=True)
    maxabs = max(abs(float(r["g"])) for r in surfaces)
    norm = TwoSlopeNorm(vmin=-maxabs,vcenter=0,vmax=maxabs)
    for ax,model in zip(axes,("mandatory","reservation","smooth")):
        rows = [r for r in surfaces if r["model"]==model]
        x = sorted({float(r["half_spread"]) for r in rows})
        y = sorted({r["informed_fraction"] for r in rows})
        z = np.array([[float(next(r["g"] for r in rows if r["informed_fraction"]==a and float(r["half_spread"])==s)) for s in x] for a in y])
        image = ax.pcolormesh(x,y,z,cmap="RdBu",norm=norm,shading="nearest",rasterized=True)
        zero_volume = np.array([[float(next(r["fill"] for r in rows if r["informed_fraction"]==a and float(r["half_spread"])==s))==0 for s in x] for a in y])
        for iy,ix in zip(*np.where(zero_volume)):
            ax.plot(x[ix],y[iy],"s",color="#888888",ms=5)
        br = [r for r in boundaries if r["model"]==model and r["axis"]=="alpha" and r.get("feasible") and r.get("root_has_volume")]
        segmented(ax,[float(r["spread"]) for r in br],[float(r["root"]) for r in br],model,color="#111111",ls="--",label="Analytical break-even")
        mc = [r for r in all_rows if r["experiment_id"]=="E5" and r["model"]==model]
        ax.scatter([r["half_spread"] for r in mc],[r["informed_fraction"] for r in mc],
                   marker="D",s=27,facecolors="none",edgecolors="#111111",linewidths=1)
        if model=="reservation":
            ax.axvline(.1,color="#111111",ls=":",lw=1)
        ax.set(title=NAMES[model],xlabel="Half-spread (currency)",ylim=(0,1),xlim=(.005,.205))
        ax.grid(False)
    axes[0].set_ylabel("Informed arrival fraction")
    fig.colorbar(image,ax=axes,shrink=.8,label="Analytical net markout (currency/arrival)")
    fig.supxlabel("Diamonds: 18 simulated validation cells. Gray: zero volume. Thresholds are not interpolated.",fontsize=9)
    save(fig,7,"Analytical profitability surfaces and validation locations",root)

    risk = table("inventory-risk",root)
    fig,axes = plt.subplots(1,3,figsize=(12,4.6),layout="constrained")
    for arm in "ABC":
        rows = sorted([r for r in risk if r["arm"]==arm],key=lambda r:r["horizon"])
        x = [r["horizon"] for r in rows]
        specs = [
            ([sqrt(float(r["risk_theory"]["inventory_variance"])) for r in rows],
             [r["inventory_rms"] for r in rows],[r["inventory_rms_interval"] for r in rows],"Terminal inventory RMS (asset units)"),
            ([float(r["risk_theory"]["markout_variance"]) for r in rows],
             [r["markout_variance"]["estimate"] for r in rows],[r["markout_variance"]["interval"] for r in rows],"Cumulative markout variance (currency²)"),
            ([float(r["risk_theory"]["wealth_variance"]) for r in rows],
             [r["wealth_variance"]["estimate"] for r in rows],[r["wealth_variance"]["interval"] for r in rows],"Terminal wealth variance (currency²)")]
        for ax,(theory,est,ci,label) in zip(axes,specs):
            ax.plot(x,theory,color=COLORS[arm],label=NAMES[arm])
            errors(ax,x,est,[c[0] for c in ci],[c[1] for c in ci],color=COLORS[arm])
            ax.set(xscale="log",yscale="log",xlabel="Horizon (potential arrivals)",ylabel=label)
    axes[0].legend()
    fig.supxlabel("Lines: exact finite-horizon predictions. Points: 9,000 replications; pointwise 95% intervals.",fontsize=9)
    save(fig,8,"Inventory and portfolio-risk scaling",root)

    cdf = table("wealth-cdf",root)
    fig,axes = plt.subplots(1,3,figsize=(12,4.6),layout="constrained",sharey=True)
    for ax,T in zip(axes,(100,1000,3000)):
        for arm in "ABC":
            rows = [r for r in cdf if r["horizon"]==T and r["arm"]==arm]
            x = [r["x"] for r in rows]
            ax.step(x,[r["cdf"] for r in rows],where="post",color=COLORS[arm],label=NAMES[arm])
            ax.fill_between(x,[r["interval"][0] for r in rows],[r["interval"][1] for r in rows],
                            step="post",alpha=.12,color=COLORS[arm])
            # Analytical mean marker, not a Gaussian fitted density.
            ax.plot(rows[0]["theoretical_mean"],.02,"|",ms=10,color=COLORS[arm])
        ax.axvline(0,color="#555555",ls=":",lw=1)
        ax.set(title=f"T = {T:,}",xlabel="Terminal marked P&L (currency)",ylim=(0,1))
    axes[0].set_ylabel("Empirical cumulative probability")
    axes[0].legend(loc="upper left")
    fig.supxlabel("Pointwise Wilson 95% bands; ticks at analytical means. No Gaussian distribution assumed.",fontsize=9)
    save(fig,9,"Terminal wealth distributions",root)

    sensitivity = table("sensitivity-analysis",root)
    fig,axes = plt.subplots(1,4,figsize=(13,4.6),layout="constrained")
    for ax,prefix,field,label in zip(axes[:3],("ku_","cost_","movement_"),
                                   ("k_u","cost","movement"),
                                   ("Uninformed sensitivity (1/currency)","Transaction cost (currency)","Movement magnitude (currency)")):
        rows = sorted([r for r in sensitivity if r["scenario"].startswith(prefix)],key=lambda r:float(r["parameters"][field]))
        for r in rows:
            x = float(r["parameters"][field])
            ax.scatter([x]*len(r["near_optimal_spreads"]),[float(s) for s in r["near_optimal_spreads"]],
                       color="#BBBBBB",marker="_",s=55)
            ax.scatter([x]*len(r["g_optimum"]["spreads"]),[float(s) for s in r["g_optimum"]["spreads"]],
                       color=COLORS["reservation"],marker="s",s=35)
        ax.set(xlabel=label,ylabel="Optimal half-spread (currency)",ylim=(0,.21))
        if prefix=="cost_":
            ax.set_xticks([0,.005,.01],["0",".005",".010"])
    for j,model in enumerate(("mandatory","reservation","smooth")):
        r = opts[model]["held_out"]
        errors(axes[3],[j],[r["empirical_estimate"]],[r["confidence_interval_lower"]],[r["confidence_interval_upper"]],
               color=COLORS[model])
    axes[3].set_xticks(range(3),["Mandatory","Reservation","Smooth"],rotation=25)
    axes[3].set(ylabel="Held-out markout (currency/arrival)",title="Frozen E4 choices")
    axes[3].axhline(0,color="#555555",lw=.8)
    fig.supxlabel("Squares: analytical grid maximizers. Gray ticks: regret ≤ 0.001/arrival. No fitted sensitivity curves.",fontsize=9)
    save(fig,10,"Optimal executable-spread sensitivity",root)

    files = sorted((root/"figures").glob("*"))
    atomic_json(root/"metadata/figures.json",{"generated":now(),"seconds":time.perf_counter()-began,
        "source":"saved JSON tables only","count":10,"formats":["PNG 300 DPI","PDF","SVG"],
        "peak_rss_bytes":getattr(psutil.Process().memory_info(),"peak_wset",psutil.Process().memory_info().rss),
        "files":{p.name:sha(p) for p in files},"matplotlib":matplotlib.__version__})
    print(f"Generated ten figures in PNG/PDF/SVG from saved tables ({time.perf_counter()-began:.2f}s).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    generate()
