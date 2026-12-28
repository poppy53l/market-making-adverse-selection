"""Limited planning/integration jobs only. No Phase 7 execution entry point."""

import argparse
from dataclasses import asdict
from decimal import Decimal
import json
from pathlib import Path
import platform
import time
import tracemalloc

import numpy as np

from market_making.controlled import decomposition
from market_making.execution_analytical import predict, probabilities, horizon_moments
from market_making.monte_carlo import run_vectorized
from market_making.randomness import RandomStreams
from market_making.research_protocol import (
    canonical_checksum, execution, make_plan, simulation_config, validate_plan, workload,
)
from market_making.research_statistics import (
    conditional_statistics, mean_interval, paired, variance_difference, variance_interval,
)
from market_making.simulation import run_event_driven

COLUMNS = ("markout_per_arrival", "wealth", "inventory", "fills", "informed_fills",
           "max_drawdown", "time_rms_inventory")


def json_default(value):
    if isinstance(value, Decimal):
        return str(value)
    if hasattr(value, "__dataclass_fields__"):
        return asdict(value)
    raise TypeError(type(value).__name__)


def execute_limited(plan):
    validate_plan(plan)
    if plan["profile"] not in ("pilot","integration"):
        raise ValueError("Phase 6 runner only permits planning pilot and integration")
    expected = make_plan(plan["profile"])
    if plan != expected:
        raise ValueError("limited run must match the prespecified configuration exactly")
    data = {}
    timings = {}
    start = time.perf_counter()
    for cell in plan["cells"]:
        config, model = simulation_config(cell), execution(cell)
        observations = []
        began = time.perf_counter()
        for r in range(cell["replications"]):
            tape = RandomStreams.from_seed(plan["seed"], cell["group"]*100000+r).draw(cell["horizon"])
            result = run_vectorized(config, tape, execution=model,
                                    detailed=plan["profile"] == "integration")
            if plan["profile"] == "integration":
                actual = run_event_driven(config, tape, detailed=True, execution=model)
                if result.summary != actual.summary or result.research != actual.research:
                    raise AssertionError("independent engine output mismatch")
                for key in actual.trace:
                    np.testing.assert_array_equal(actual.trace[key], result.trace[key], err_msg=key)
            s = result.summary
            observations.append([s["markout"]*.001/cell["horizon"], s["pnl"]*.001,
                                 s["terminal_inventory"], s["volume"],
                                 result.research["informed_executions"], s["max_drawdown"]*.001,
                                 s["time_rms_inventory"]])
        timings[cell["id"]] = time.perf_counter()-began
        data[cell["id"]] = np.asarray(observations)
    elapsed = time.perf_counter()-start
    summaries = []
    for cell in plan["cells"]:
        x = data[cell["id"]]
        theory = predict(execution(cell), cell["alpha"], cell["spread"],cell["movement"],cell["cost"])
        risk = horizon_moments(theory, cell["movement"],cell["horizon"])
        summaries.append({
            "id": cell["id"], "seconds": timings[cell["id"]], "theory": theory, "risk_theory": risk,
            "mean_markout": mean_interval(x[:,0]), "wealth_variance": variance_interval(x[:,1]),
            "inventory_variance": variance_interval(x[:,2]),
            "conditional": conditional_statistics(
                x[:,3],x[:,4],x[:,0]*cell["horizon"],horizon=cell["horizon"],
                expected_fill=float(theory.fill), spread=float(cell["spread"]),
                cost=float(cell["cost"]),movement=float(cell["movement"])),
        })
    comparisons = []
    for cell in plan["cells"]:
        if cell["arm"] != "C":
            continue
        arms = {c["arm"]: c for c in plan["cells"]
                if c["group"] == cell["group"] and c["horizon"] == cell["horizon"]}
        ids = list(range(cell["replications"]))
        for name,left,right in (("volume","B","A"),("selection","C","B"),("total","C","A")):
            x, y = data[arms[left]["id"]], data[arms[right]["id"]]
            comparisons.append({"cell":cell["id"],"effect":name,
                                "paired_markout":paired(ids,x[:,0],ids,y[:,0]),
                                "wealth_variance_difference":variance_difference(ids,x[:,1],ids,y[:,1])})
    # Separate allocation probe: excludes tracing overhead from measured runtime.
    cell = max(plan["cells"],key=lambda c:c["horizon"])
    tracemalloc.start()
    tape = RandomStreams.from_seed(plan["seed"],9999999).draw(cell["horizon"])
    run_vectorized(simulation_config(cell),tape,execution=execution(cell))
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rate = elapsed/workload(plan)["arm_arrivals"]
    projections = {profile: workload(make_plan(profile)) |
                   {"seconds_linear_projection": workload(make_plan(profile))["arm_arrivals"]*rate,
                    "seconds_conservative_3x": workload(make_plan(profile))["arm_arrivals"]*rate*3}
                   for profile in ("quick","full","evaluation")}
    example = decomposition(".3",".05",".1",".005",
                            *probabilities(execution(make_plan("pilot")["cells"][2]),".05",".1"))
    return data, {
        "kind":"planning_only_not_final_evidence","configuration_checksum":canonical_checksum(plan),
        "python":platform.python_version(),"numpy":np.__version__,"platform":platform.platform(),
        "elapsed_seconds":elapsed,"columns":COLUMNS,"workload":workload(plan),
        "peak_traced_single_path_bytes":peak,"memory_scope":"Python/NumPy traced allocations; not process RSS",
        "projection_caveat":"linear extrapolation from pilot; 3x runtime allowance, not a guarantee",
        "projections":projections,"example":example,"cells":summaries,"comparisons":comparisons,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile",choices=("pilot","integration"))
    args = parser.parse_args()
    plan = json.loads(Path(f"configs/phase6-{args.profile}.json").read_text())
    directory = Path("results/metadata")
    output = directory/f"phase6-{args.profile}.json"
    archive = directory/f"phase6-{args.profile}-replications.npz"
    if output.exists() or archive.exists():
        raise ValueError("preserve existing pilot artifacts; use a documented amendment for reruns")
    data, result = execute_limited(plan)
    np.savez_compressed(archive, **data)
    result["replication_archive"] = str(archive)
    result["archive_bytes"] = archive.stat().st_size
    output.write_text(json.dumps(result,default=json_default,indent=2,allow_nan=False)+"\n")
    print(f"Saved {output}; {result['elapsed_seconds']:.2f}s")


if __name__ == "__main__":
    main()
