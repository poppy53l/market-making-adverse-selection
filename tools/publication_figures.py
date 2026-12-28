"""Publication-only rendering from unchanged full-precision saved tables."""
from pathlib import Path
from publication_io import require, write_json
import hashlib
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.lines import Line2D
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT/"research/results/phase7/tables"
OUT = ROOT/"report/figures"
COLORS = {"A": "#21618c", "B": "#ce8a20", "C": "#22816b"}
NAMES = {"A": "Mandatory", "B": "Matched volume", "C": "Selective"}
TITLE = "Market Making Under Adverse Selection: Disentangling Execution Volume, Information Asymmetry and Inventory Risk"

def table(name):
    return json.loads((TABLES/f"{name}.json").read_text(encoding="utf-8"))

def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "svg", "png"):
        meta = {"Title": TITLE, "Creator": "Saved-data publication renderer"}
        fig.savefig(OUT/f"{name}.{ext}", dpi=300, metadata=meta)
    plt.close(fig)

def segmented(ax, x, y, model, **kwargs):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    for mask in ([x < .1, x >= .1] if model == "reservation" else [np.ones(len(x), bool)]):
        ax.plot(x[mask], y[mask], **kwargs)

def generate():
    plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":10,
                         "axes.spines.top":False, "axes.spines.right":False,
                         "axes.grid":True, "grid.alpha":.18, "pdf.fonttype":42,
                         "svg.fonttype":"none", "legend.fontsize":9})
    rows = table("all-cells")
    arms = [next(r for r in rows if r["experiment_id"]=="E3" and r["group"]==20 and r["arm"]==a) for a in "ABC"]
    effects = [next(r for r in table("controlled-attribution") if r["group"]==20 and r["effect"]==e) for e in ("volume", "selection")]
    a,b,c = [r["empirical_estimate"] for r in arms]
    v,s = [r["empirical_estimate"] for r in effects]
    require(np.isclose(a+v,b,atol=1e-14) and np.isclose(b+s,c,atol=1e-14), "Waterfall conservation")
    fig,ax = plt.subplots(figsize=(8,3.8), layout="constrained")
    ax.bar([0,2,4],[a,b,c],width=.65,color=[COLORS[x] for x in "ABC"],zorder=3)
    ax.bar([1,3],[v,s],bottom=[a,b],width=.65,color="#bb5a4a",alpha=.85,zorder=3)
    for x,val in zip(range(4),[a,b,b,c]):
        ax.plot([x+.325,x+.675],[val,val],color="#8b8b8b",lw=1,ls="--")
    for x,r in zip([0,2,4],arms):
        ax.errorbar(x,r["empirical_estimate"],yerr=r["half_width"],fmt="none",ecolor="black",capsize=4,zorder=4)
    for x,val in enumerate([a,v,b,s,c]):
        top = [a,a,b,b,c][x]
        ax.annotate(f"{val:+.6f}",(x,top),xytext=(0,12 if top>=0 else -18),
                    textcoords="offset points",ha="center",fontsize=10,weight="bold")
    ax.axhline(0,color="#333333",lw=.9)
    ax.set_xticks(range(5),["Mandatory\nA","Volume\neffect","Matched volume\nB","Selection\neffect","Selective\nC"])
    ax.set(ylabel="Net markout (currency / arrival)",ylim=(-.009,.020))
    ax.set_title("Execution selection reverses the central profitability result",loc="left",pad=16,fontsize=12)
    save(fig,"profitability-waterfall")

    surfaces = table("analytical-surfaces")
    boundaries = table("break-even-behavior")
    fig,axes = plt.subplots(1,3,figsize=(10,3.8),layout="constrained",sharey=True)
    for ax,model in zip(axes,("mandatory","reservation","smooth")):
        rs = [r for r in surfaces if r["model"]==model]
        x = sorted({float(r["half_spread"]) for r in rs})
        y = sorted({r["informed_fraction"] for r in rs})
        z = np.array([[float(next(r["g"] for r in rs if float(r["half_spread"])==sx and r["informed_fraction"]==ay)) for sx in x] for ay in y])
        m = np.max(np.abs(z))
        im = ax.pcolormesh(x,y,z,shading="nearest",cmap="RdBu",norm=TwoSlopeNorm(0,-m,m),rasterized=True)
        br = sorted([r for r in boundaries if r["model"]==model and r["axis"]=="alpha" and r.get("feasible") and r.get("root_has_volume")],key=lambda r:float(r["spread"]))
        segmented(ax,[r["spread"] for r in br],[r["root"] for r in br],model,color="black",ls="--",lw=1.3)
        mc = [r for r in rows if r["experiment_id"]=="E5" and r["model"]==model]
        ax.scatter([r["half_spread"] for r in mc],[r["informed_fraction"] for r in mc],marker="D",s=27,facecolors="none",edgecolors="black")
        zero = [r for r in rs if float(r["fill"])==0]
        ax.scatter([float(r["half_spread"]) for r in zero],[r["informed_fraction"] for r in zero],marker="s",s=12,color="gray")
        if model=="reservation":
            ax.axvline(.1,color="black",ls=":",lw=1)
        ax.grid(False)
        ax.set(title=model.title(),xlabel="Half-spread (currency)",ylim=(0,1))
        fig.colorbar(im,ax=ax,orientation="horizontal",pad=.22,format="%.3f",label="Currency / arrival")
    axes[0].set_ylabel("Informed arrival fraction")
    fig.suptitle("Independent color scales — compare each panel's colorbar",fontsize=12)
    save(fig,"profitability-independent-scales")

    risk = table("inventory-risk")
    fig,axes = plt.subplots(2,3,figsize=(10,6),layout="constrained",gridspec_kw={"height_ratios":[2,1]})
    quantities = ["inventory_variance","markout_variance","wealth_variance"]
    labels = ["Inventory RMS (asset units)","Cumulative markout variance\n(currency²)","Terminal wealth variance\n(currency²)"]
    for arm,marker in zip("ABC",("o","s","^")):
        rs = sorted([r for r in risk if r["arm"]==arm],key=lambda r:r["horizon"])
        x = np.array([r["horizon"] for r in rs])
        for j,q in enumerate(quantities):
            theory = np.array([float(r["risk_theory"][q]) for r in rs])
            if j==0:
                theory = np.sqrt(theory)
                est = np.array([r["inventory_rms"] for r in rs])
                ci = np.array([r["inventory_rms_interval"] for r in rs])
            else:
                est = np.array([r[q]["estimate"] for r in rs])
                ci = np.array([r[q]["interval"] for r in rs])
            axes[0,j].plot(x,theory,color=COLORS[arm],lw=1.4,ls={"A":"-","B":"--","C":":"}[arm])
            err = np.array([est-ci[:,0],ci[:,1]-est])
            axes[0,j].errorbar(x,est,yerr=err,fmt=marker,ms=4,mfc="white",color=COLORS[arm],capsize=2,label=NAMES[arm])
            axes[1,j].errorbar(x,100*(est/theory-1),yerr=100*err/theory,fmt=marker,ms=4,mfc="white",color=COLORS[arm],capsize=2)
            axes[0,j].set(xscale="log",yscale="log",ylabel=labels[j])
            axes[1,j].set(xscale="log",xlabel="Horizon (arrivals)",ylabel="Error / theory (%)")
    for ax in axes[1]:
        ax.axhline(0,color="#555555",lw=.8)
    axes[0,0].legend()
    fig.suptitle("Risk scaling: analytical lines, simulated points and pointwise 95% intervals",fontsize=11)
    save(fig,"inventory-risk")

    sensitivity = table("sensitivity-analysis")
    fig,axes = plt.subplots(1,3,figsize=(9,3.7),layout="constrained")
    for ax,prefix,field,label in zip(axes,("ku_","cost_","movement_"),("k_u","cost","movement"),
                                   ("Uninformed sensitivity (1/currency)","Execution cost (currency)","Movement magnitude (currency)")):
        rs = sorted([r for r in sensitivity if r["scenario"].startswith(prefix)],key=lambda r:float(r["parameters"][field]))
        xs = [float(r["parameters"][field]) for r in rs]
        for i,r in enumerate(rs):
            ax.scatter([i]*len(r["near_optimal_spreads"]),list(map(float,r["near_optimal_spreads"])),marker="_",s=120,lw=2,color="#aaaaaa")
            ax.scatter([i]*len(r["g_optimum"]["spreads"]),list(map(float,r["g_optimum"]["spreads"])),marker="D",s=40,color=COLORS["C"],zorder=3)
        ax.set_xticks(range(len(xs)),[f"{x:g}" for x in xs])
        ax.set(xlabel=label,ylabel="Optimal half-spread (currency)",ylim=(0,.21))
    fig.suptitle("Reservation model: exact grid maximizers and near-optimal ticks",fontsize=12)
    fig.legend(handles=[Line2D([],[],marker="D",linestyle="",color=COLORS["C"],label="Exact maximizer"),
                        Line2D([],[],marker="_",markersize=12,linestyle="",color="#aaaaaa",label="Regret ≤ 0.001 / arrival")],
               loc="outside lower center",ncol=2)
    save(fig,"spread-sensitivity")

    grids = {r["model"]:r["grid"]["rows"] for r in table("analytical-grids")}
    opts = {r["model"]:r for r in table("spread-optimization")}
    fig,axes = plt.subplots(1,3,figsize=(9,3.5),layout="constrained")
    for ax,model in zip(axes,grids):
        gr = grids[model]
        segmented(ax,[r["spread"] for r in gr],[r["g"] for r in gr],model,color="#21618c",lw=1.5)
        rs = sorted([r for r in rows if r["seed_partition"]=="evaluation" and r["model"]==model],key=lambda r:r["half_spread"])
        ax.errorbar([r["half_spread"] for r in rs],[r["empirical_estimate"] for r in rs],yerr=[r["half_width"] for r in rs],fmt="o",mfc="white",color="#21618c",ms=3,capsize=2)
        ax.axvline(float(opts[model]["selected_spread"]),ls="--",color="#bb5a4a",lw=1)
        for x in opts[model]["analytical_g_optimum"]["spreads"]:
            ax.plot(float(x),float(opts[model]["analytical_g_optimum"]["value"]),"*",ms=11,color="#222222")
        ax.axhline(0,color="#555555",lw=.8)
        ax.set(title=model.title(),xlabel="Half-spread (currency)",ylabel="Markout (currency / arrival)")
    fig.supxlabel("Dashed: frozen development choice. Stars: analytical grid optima. Points: held-out 95% intervals.",fontsize=9)
    save(fig,"spread-objective")
    sources = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in TABLES.glob("*.json")}
    write_json(OUT/"sources.json", {"input_sha256":sources,"note":"Saved results only; no simulation rerun."})
    print("Generated five publication figures in PDF/SVG/PNG.")

if __name__=="__main__":
    generate()
