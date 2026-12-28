"""Prespecified Phase 5 enumeration, examples, grid checks and limited diagnostics."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from fractions import Fraction
import json
from math import sqrt
from pathlib import Path
import platform
from time import perf_counter

import numpy as np

from market_making.config import MarketConfig
from market_making.execution import MandatoryExecution, ReservationValueExecution, SmoothExecution
from market_making.execution_analytical import (
    break_even_fraction, derivatives, from_probabilities, horizon_moments, predict, probabilities,
)
from market_making.execution_enumeration import enumerate_optional
from market_making.monte_carlo import run_vectorized
from market_making.randomness import RandomStreams
from market_making.simulation import run_event_driven
from market_making.simulation_config import SimulationConfig
from market_making.spread_grid import analyze_grid, reservation_candidates
from market_making.validate_accounting import moment_estimates


def cases():
    return [
        ("mandatory", MandatoryExecution(), .3, ".05", .1),
        ("reservation_below", ReservationValueExecution(20), .3, ".05", .1),
        ("reservation_equal", ReservationValueExecution(20), .3, ".10", .1),
        ("reservation_above", ReservationValueExecution(20), .3, ".12", .1),
        ("reservation_no_volume", ReservationValueExecution(20), 1, ".10", .1),
        ("smooth_uninformed_more_sensitive", SmoothExecution(80, 20), .3, ".02", .1),
        ("smooth_equal_sensitivity", SmoothExecution(20, 20), .3, ".05", .1),
        ("smooth_informed_more_sensitive", SmoothExecution(20, 60), .3, ".05", .1),
        ("reservation_zero_movement", ReservationValueExecution(20), 1, ".05", 0),
        ("smooth_sparse", SmoothExecution(200, 200), .3, ".05", .1),
    ]


def pooled_ratio(numerator: np.ndarray, denominator: np.ndarray, expected) -> dict:
    numerator, denominator = np.asarray(numerator, dtype=float), np.asarray(denominator, dtype=float)
    if (numerator.ndim != 1 or numerator.shape != denominator.shape or len(numerator) < 2
            or not np.isfinite(numerator).all() or not np.isfinite(denominator).all()
            or np.any(denominator < 0) or np.any(denominator != np.floor(denominator))):
        raise ValueError("finite replication vectors and nonnegative integer fill counts required")
    total = int(denominator.sum())
    if not total:
        return {"estimate": None, "expected": expected, "se": None, "ci95": None,
                "total_fills": 0, "status": "undefined: no observed executions"}
    ratio = float(numerator.sum() / total)
    if total < 100:
        return {"estimate": ratio, "expected": expected, "se": None, "ci95": None,
                "total_fills": total, "status": "sparse: conditional inference inconclusive"}
    influence = numerator - ratio * denominator
    se = float(influence.std(ddof=1) / sqrt(len(numerator)) / denominator.mean())
    return {"estimate": ratio, "expected": expected, "se": se,
            "ci95": [ratio - 1.96 * se, ratio + 1.96 * se],
            "total_fills": total, "status": "trade-weighted ratio; replication-level delta SE"}


def enumeration_validation() -> dict:
    results = []
    for label, alpha, u, i in (
        ("rational_mixed", Fraction(3, 10), Fraction(1, 2), Fraction(3, 4)),
        ("mandatory", Fraction(3, 10), Fraction(1), Fraction(1)),
        ("zero_volume", Fraction(3, 10), Fraction(0), Fraction(0)),
    ):
        for horizon in (1, 2, 3):
            output = enumerate_optional(alpha, u, i, 50, 100, 5, horizon)
            prediction = from_probabilities(".3", 50, 100, 5,
                                           Decimal(u.numerator) / u.denominator,
                                           Decimal(i.numerator) / i.denominator)
            theory = horizon_moments(prediction, 100, horizon)
            verify_enumeration(output, theory)
            results.append({"case": label, "horizon": horizon, "enumeration": output, "theory": theory})
    for label, model, alpha, spread, movement in cases():
        u, i = probabilities(model, spread, movement)
        config = SimulationConfig(market=MarketConfig(informed_fraction=alpha, movement=movement),
                                  half_spread=spread)
        _, d, s, c, _, _ = config.units
        output = enumerate_optional(Decimal(str(alpha)), u, i, s, d, c, 2)
        theory = horizon_moments(from_probabilities(alpha, s, d, c, u, i), d, 2)
        verify_enumeration(output, theory)
        results.append({"case": label, "horizon": 2, "enumeration": output, "theory": theory})
    return {"passed": True, "comparisons": results,
            "note": "enumeration monetary units are 0.001 currency; variances are squared units"}


def verify_enumeration(enumeration: dict, theory: dict) -> None:
    with localcontext() as context:
        context.prec = 60

        def decimal(value):
            return (Decimal(value.numerator) / Decimal(value.denominator)
                    if isinstance(value, Fraction) else Decimal(value))

        def close(observed, expected):
            return abs(decimal(observed) - decimal(expected)) <= Decimal("1e-45") * (1 + abs(decimal(expected)))

        if not close(enumeration["probability_mass"], 1):
            raise RuntimeError("probability mass mismatch")
        for name in ("volume", "inventory", "markout", "wealth"):
            for moment in ("mean", "variance"):
                if not close(enumeration["moments"][name][moment], theory[name + "_" + moment]):
                    raise RuntimeError(f"enumeration mismatch: {name} {moment}")
        if not close(enumeration["informed_volume_mean"], theory["informed_volume_mean"]):
            raise RuntimeError("informed execution count mismatch")
        if theory["volume_mean"]:
            if not close(enumeration["beta"], theory["informed_volume_mean"] / theory["volume_mean"]):
                raise RuntimeError("conditional composition mismatch")
            if not close(enumeration["per_execution"], theory["markout_mean"] / theory["volume_mean"]):
                raise RuntimeError("conditional profit mismatch")
        elif enumeration["beta"] is not None or enumeration["per_execution"] is not None:
            raise RuntimeError("zero-volume conditional value should be undefined")


def deterministic_analysis() -> dict:
    predictions = []
    for label, model, alpha, spread, movement in cases():
        p = predict(model, alpha, spread, movement, ".005")
        u, i = probabilities(model, spread, movement)
        derivative = None if isinstance(model, ReservationValueExecution) and Decimal(spread) == Decimal(str(movement)) else derivatives(
            model, alpha, spread, movement, ".005")
        predictions.append({"case": label, "alpha": alpha, "spread": spread, "movement": movement,
                            "model": type(model).__name__, "parameters": asdict(model),
                            "p_u": u, "p_i": i, "prediction": asdict(p), "derivatives": derivative,
                            "break_even": break_even_fraction(spread, movement, ".005", u, i)})
    domain = [Decimal(tick) / 100 for tick in range(1, 21)]
    grids = {}
    for label, model, alpha in (
        ("mandatory", MandatoryExecution(), .3),
        ("reservation", ReservationValueExecution(20), .3),
        ("smooth", SmoothExecution(80, 20), .3),
        ("uninformed_only_off_tick", ReservationValueExecution(20), 0),
        ("zero_volume_ties", ReservationValueExecution(20), 1),
        ("smooth_multiple_crossings", SmoothExecution(80, 20), .0356),
        ("reservation_jump_crossing", ReservationValueExecution(20), .95),
    ):
        grids[label] = analyze_grid(model, alpha, ".1", ".005",
                                   domain if label != "zero_volume_ties" else domain[9:])
    continuous = {str(a): reservation_candidates(a, ".1", ".005", 20, 0, .2)
                  for a in (0, .3, .95, 1)}
    return {"worked_examples": predictions, "grid_analyses": grids,
            "reservation_continuous_candidates": continuous}


def diagnostics() -> dict:
    count, horizon, seed = 2000, 100, 20261227
    results = []
    for index, (label, model, alpha, spread, movement) in enumerate(cases()):
        config = SimulationConfig(market=MarketConfig(initial_price=200, movement=movement,
                                                      informed_fraction=alpha), half_spread=spread)
        observations = np.empty((count, 5))  # V, cumulative marks, wealth, Q, informed fills
        start = perf_counter()
        for r in range(count):
            tape = RandomStreams.from_seed(seed, index * 10000 + r).draw(horizon)
            vector = run_vectorized(config, tape, execution=model, detailed=r < 3)
            if r < 3:
                event = run_event_driven(config, tape, execution=model, detailed=True)
                if event.summary != vector.summary or event.research != vector.research:
                    raise RuntimeError("diagnostic engine summary disagreement")
                for key in event.trace:
                    if not np.array_equal(event.trace[key], vector.trace[key]):
                        raise RuntimeError(f"diagnostic trace disagreement: {key}")
            summary = vector.summary
            observations[r] = (summary["volume"], summary["markout"] * .001,
                               summary["pnl"] * .001, summary["terminal_inventory"],
                               vector.research["informed_executions"])
        p = predict(model, alpha, spread, movement, ".005")
        theory = horizon_moments(p, movement, horizon)
        estimates = {name: moment_estimates(observations[:, column],
                                            float(theory[name + "_mean"]), float(theory[name + "_variance"]))
                     for column, name in ((0, "volume"), (1, "markout"), (2, "wealth"))}
        inventory = moment_estimates(observations[:, 3], 0, float(theory["inventory_variance"]))
        beta = pooled_ratio(observations[:, 4], observations[:, 0], p.beta)
        h = pooled_ratio(observations[:, 1], observations[:, 0], p.per_execution)
        results.append({
            "case": label, "config": asdict(config), "execution_model": type(model).__name__,
            "execution_parameters": asdict(model), "horizon": horizon, "replications": count,
            "seed": seed, "replication_offset": index * 10000,
            "theory": asdict(p), "moments": estimates, "secondary_inventory": inventory,
            "pooled_beta": beta, "pooled_markout_per_execution": h,
            "observed_fill_rate": float(observations[:, 0].mean() / horizon),
            "observed_markout_per_arrival": float(observations[:, 1].mean() / horizon),
            "zero_fill_replications": int((observations[:, 0] == 0).sum()),
            "inference_status": ("sparse: asymptotic intervals are not strong validation evidence"
                                 if 0 < float(p.fill) and observations[:, 0].sum() < 100
                                 else "prespecified implementation diagnostic"),
            "paired_engine_replications_checked": 3,
            "runtime_seconds": perf_counter() - start,
            "passed": all(m["mean_passed"] and m["variance_passed"] for m in estimates.values()),
        })
    exclusions = sum(
        not (m[field + "_ci95"][0] - 1e-10 <= m["expected_" + field] <= m[field + "_ci95"][1] + 1e-10)
        for cell in results for m in cell["moments"].values() for field in ("mean", "variance")
    )
    return {"passed": all(c["passed"] for c in results), "primary_comparisons": 60,
            "marginal_ci95_exclusions": exclusions, "cells": results}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("enumeration", "analysis", "diagnostics"))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    start = perf_counter()
    data = {"enumeration": enumeration_validation, "analysis": deterministic_analysis,
            "diagnostics": diagnostics}[args.stage]()
    payload = {"stage": args.stage, "timestamp_utc": datetime.now(timezone.utc).isoformat(),
               "python": platform.python_version(), "numpy": np.__version__, "os": platform.platform(),
               "runtime_seconds": perf_counter() - start, "git_commit": None,
               "data": data}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"Saved {args.stage}: {args.output}; {payload['runtime_seconds']:.2f}s")
    if data.get("passed") is False:
        raise SystemExit("Diagnostic gate failed; inspect retained results")


if __name__ == "__main__":
    main()
