"""Staged Phase 4 diagnostics; no strategy search or final research experiments."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from fractions import Fraction
import gc
import json
from math import ceil, sqrt
from pathlib import Path
import platform
from statistics import median
from time import perf_counter
import tracemalloc

import numpy as np

from market_making.analytical import Baseline, cumulative_markout_moments
from market_making.config import MarketConfig
from market_making.exact_validation import exact_paths
from market_making.metrics import replication_risk
from market_making.monte_carlo import run_vectorized
from market_making.randomness import RandomStreams
from market_making.risk_analytical import terminal_wealth_moments
from market_making.simulation import run_event_driven
from market_making.simulation_config import SimulationConfig


def moment_estimates(values: np.ndarray, expected_mean: float, expected_variance: float) -> dict:
    """IID replication-level CLT intervals, including non-Gaussian variance SE."""
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or len(values) < 2:
        raise ValueError("at least two scalar replications required")
    count = len(values)
    constant = bool(np.all(values == values[0]))
    mean = float(values[0]) if constant else float(values.mean())
    variance = 0.0 if constant else float(values.var(ddof=1))
    mean_se = sqrt(variance / count)
    influence = (values - mean) ** 2
    variance_se = 0.0 if constant else float(influence.std(ddof=1) / sqrt(count) * count / (count - 1))
    if expected_variance == 0:
        deterministic = float(np.ptp(values)) <= 1e-10
    else:
        deterministic = True
    return {
        "n": count, "mean": mean, "expected_mean": expected_mean, "mean_se": mean_se,
        "mean_ci95": [mean - 1.96 * mean_se, mean + 1.96 * mean_se],
        "variance": variance, "expected_variance": expected_variance,
        "variance_se": variance_se,
        "variance_ci95": [max(0, variance - 1.96 * variance_se), variance + 1.96 * variance_se],
        "mean_passed": abs(mean - expected_mean) <= 7 * mean_se + 1e-10 and deterministic,
        "variance_passed": abs(variance - expected_variance) <= 7 * variance_se + 1e-10 and deterministic,
    }


def sample(horizon: int, alpha: float, count: int, seed: int,
           replication_offset: int = 0) -> tuple[np.ndarray, float]:
    # M0=200 guarantees positive quotes for every T<=1000 fixed-move path.
    config = SimulationConfig(market=MarketConfig(initial_price=200, informed_fraction=alpha))
    observations = np.empty((count, 7))
    start = perf_counter()
    for r in range(count):
        tape = RandomStreams.from_seed(seed, replication_offset + r).draw(horizon)
        summary = run_vectorized(config, tape).summary
        observations[r] = (
            summary["terminal_inventory"], summary["markout"] * .001,
            summary["pnl"] * .001, summary["max_drawdown"] * .001,
            summary["max_absolute_inventory"], summary["time_mean_absolute_inventory"],
            summary["cost"] * .001,
        )
    return observations, perf_counter() - start


def pilot() -> dict:
    observations, runtime = sample(1000, .3, 200, 20261224)
    theory = terminal_wealth_moments(Baseline(.05, .3, .1, .005), 1000)
    moments = moment_estimates(observations[:, 2], theory.mean, theory.variance)
    relative_se = moments["variance_se"] / moments["variance"]
    needed = ceil(200 * (relative_se / .05) ** 2)
    selected = min(20000, max(2000, needed))
    return {
        "seed": 20261224, "replications": 200, "horizon": 1000, "alpha": .3,
        "initial_price": 200, "runtime_seconds": runtime,
        "wealth_moments": moments, "relative_variance_se": relative_se,
        "target_relative_variance_se": .05, "unbounded_required_replications": needed,
        "selected_replications": selected, "replication_cap": 20000,
        "cap_binding": needed > 20000,
        "diagnostic_seed": 20261225,
    }


def diagnostics(pilot_record: dict) -> dict:
    count = pilot_record["selected_replications"]
    cells = []
    for h_index, horizon in enumerate((10, 100, 1000)):
        for alpha in (0, .3, .45, .8, 1):
            observations, runtime = sample(horizon, alpha, count, 20261225, h_index * 100000)
            model = Baseline(.05, alpha, .1, .005)
            marks = cumulative_markout_moments(model, horizon)
            wealth = terminal_wealth_moments(model, horizon)
            estimates = {
                "inventory": moment_estimates(observations[:, 0], 0, horizon),
                "markout": moment_estimates(observations[:, 1], marks.mean, marks.variance),
                "wealth": moment_estimates(observations[:, 2], wealth.mean, wealth.variance),
            }
            squares = observations[:, 0] ** 2
            rms = sqrt(float(squares.mean()))
            rms_se = float(squares.std(ddof=1)) / sqrt(count) / (2 * rms)
            risk = replication_risk(observations[:, 2], observations[:, 0].astype(int))
            mean_drawdown = float(observations[:, 3].mean())
            risk.update(
                mean_max_drawdown=mean_drawdown,
                mean_max_absolute_inventory=float(observations[:, 4].mean()),
                mean_time_absolute_inventory=float(observations[:, 5].mean()),
                mean_cumulative_cost=float(observations[:, 6].mean()),
            )
            cells.append({
                "horizon": horizon, "alpha": alpha, "replications": count,
                "seed": 20261225, "replication_offset": h_index * 100000,
                "runtime_seconds": runtime, "moments": estimates,
                "inventory_rms": {"observed": rms, "expected": sqrt(horizon), "se": rms_se,
                                  "ci95": [max(0, rms - 1.96 * rms_se), rms + 1.96 * rms_se]},
                "risk": risk,
                "achieved_relative_wealth_variance_se": estimates["wealth"]["variance_se"] / estimates["wealth"]["variance"],
                "passed": all(m["mean_passed"] and m["variance_passed"] for m in estimates.values()),
            })
    outside = sum(
        not (m[field + "_ci95"][0] - 1e-10 <= m["expected_" + field]
             <= m[field + "_ci95"][1] + 1e-10)
        for cell in cells for m in cell["moments"].values() for field in ("mean", "variance")
    )
    return {
        "passed": all(c["passed"] for c in cells),
        "initial_price": 200, "movement": .1, "half_spread": .05, "cost": .005,
        "primary_comparisons": 90, "marginal_ci95_exclusions": outside,
        "ci_exclusion_numerical_tolerance": 1e-10,
        "method": "replication CLT; variance influence-function SE; seven-SE diagnostic gate",
        "cells": cells,
    }


def benchmark() -> list[dict]:
    measurements = []
    for horizon in (1000, 10000):
        config = SimulationConfig(market=MarketConfig(initial_price=2000))
        start = perf_counter()
        tape = RandomStreams.from_seed(20261226, horizon).draw(horizon)
        generation = perf_counter() - start
        a = run_event_driven(config, tape, detailed=True)
        b = run_vectorized(config, tape, detailed=True)
        if a.summary != b.summary or any(not np.array_equal(a.trace[k], b.trace[k]) for k in a.trace):
            raise RuntimeError("benchmark engines disagree")
        for name, engine in (("event_driven", run_event_driven), ("vectorized", run_vectorized)):
            times = []
            for _ in range(3):
                gc.collect()
                start = perf_counter()
                engine(config, tape)
                times.append(perf_counter() - start)
            gc.collect()
            tracemalloc.start()
            engine(config, tape)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            measurements.append({
                "engine": name, "horizon": horizon, "seed": 20261226,
                "replication": horizon, "config": asdict(config), "repetitions": 3,
                "generation_seconds": generation, "runtime_seconds": times,
                "median_seconds": median(times), "events_per_second": horizon / median(times),
                "peak_traced_bytes": peak, "identical_full_traces": True,
            })
    return measurements


def examples() -> dict:
    from market_making.randomness import PrimitiveEvent
    cases = {}
    for name, q, direction in (("A", 0, 1), ("B", 0, -1), ("C", 2, 1)):
        config = SimulationConfig(market=MarketConfig(informed_fraction=0), initial_inventory=q)
        cases[name] = run_event_driven(config, [PrimitiveEvent(direction, .5, 1, .5)]).summary
    config = SimulationConfig(market=MarketConfig(movement=0, informed_fraction=0))
    cases["D"] = run_event_driven(config, [PrimitiveEvent(1, .5, sign, .5) for sign in (-1, 1)]).summary
    return cases


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("exact", "pilot", "diagnostics", "benchmark"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pilot", type=Path)
    args = parser.parse_args()
    start = perf_counter()
    if args.stage == "exact":
        data = {"enumerations": [exact_paths(t, Fraction(a)) for a in ("0", "0.3", "0.45", "0.8", "1")
                                  for t in (1, 2, 3, 4)], "accounting_examples": examples()}
    elif args.stage == "pilot":
        data = pilot()
    elif args.stage == "diagnostics":
        if args.pilot is None:
            parser.error("--pilot is required for diagnostics")
        data = diagnostics(json.loads(args.pilot.read_text(encoding="utf-8"))["data"])
    else:
        data = benchmark()
    payload = {
        "stage": args.stage, "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(), "numpy": np.__version__, "os": platform.platform(),
        "processor": platform.processor(), "runtime_seconds": perf_counter() - start,
        "git_commit": None, "git_note": "local project not initialized as Git repository",
        "data": data,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {args.stage} to {args.output}; runtime={payload['runtime_seconds']:.2f}s")
    if isinstance(data, dict) and data.get("passed") is False:
        raise SystemExit("Diagnostic gate failed; inspect saved results")


if __name__ == "__main__":
    main()
