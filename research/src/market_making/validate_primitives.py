"""Reproducible distribution diagnostic, not a profitability experiment.

Run: python -m market_making.validate_primitives --output PATH
"""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from math import log, sqrt
from pathlib import Path
import platform
from time import perf_counter

import numpy as np

from market_making.analytical import Baseline, enumerate_outcomes
from market_making.config import MarketConfig, nonnegative_integer
from market_making.market_events import customer_order
from market_making.price_process import price_path
from market_making.randomness import RandomStreams, STREAM_NAMES


def validate_distribution(
    seed: int = 20261220, horizon: int = 100_000, replication: int = 0
) -> dict:
    """Audit IID primitive statistics with prespecified Hoeffding bounds.

    The probability budget is 1e-6 across seven Bernoulli checks per run.
    Conditional checks use the realized uninformed sample count.
    """
    nonnegative_integer("horizon", horizon)
    if horizon == 0:
        raise ValueError("distribution validation needs a positive horizon")
    started = perf_counter()
    config = MarketConfig()
    tape = RandomStreams.from_seed(seed, replication).draw(horizon)
    epsilon = np.array([e.movement_sign for e in tape])
    informed = np.array([e.selection_uniform < config.informed_fraction for e in tape])
    private = np.array([e.uninformed_sign for e in tape])
    signs = np.array([customer_order(e, config.informed_fraction).sign for e in tape])
    rows = enumerate_outcomes(Baseline(0, config.informed_fraction, config.movement))
    expected_match = sum(r.probability for r in rows if r.customer_sign == r.movement_sign)
    masks = {
        "price_up": (epsilon == 1, 0.5),
        "informed_arrival": (informed, config.informed_fraction),
        "private_buy": (private == 1, 0.5),
        "customer_buy": (signs == 1, 0.5),
        "direction_match": (signs == epsilon, expected_match),
        "uninformed_buy": (signs[~informed] == 1, 0.5),
        "uninformed_match": (signs[~informed] == epsilon[~informed], 0.5),
    }
    checks = {}
    for name, (sample, expected) in masks.items():
        count = len(sample)
        if count == 0:
            raise ValueError("diagnostic requires some uninformed observations")
        observed = float(sample.mean())
        bound = sqrt(log(2 * len(masks) / 1e-6) / (2 * count))
        checks[name] = {
            "n": count, "observed": observed, "expected": expected,
            "absolute_tolerance": bound,
            "passed": abs(observed - expected) <= bound,
        }
    # Validate actual represented prices, not just latent signs.
    prices = np.array(price_path(config, epsilon.tolist()))
    increments = np.diff(prices)
    price_bound = checks["price_up"]["absolute_tolerance"]
    mean_tolerance = 2 * config.movement * price_bound + 1e-12
    variance_tolerance = (2 * config.movement * price_bound) ** 2 + 1e-12
    mean = float(increments.mean())
    variance = float(increments.var(ddof=0))
    increment_checks = {
        "mean": mean, "expected_mean": 0.0, "mean_tolerance": mean_tolerance,
        "variance_ddof0": variance, "expected_variance": config.movement**2,
        "variance_tolerance": variance_tolerance,
        "passed": abs(mean) <= mean_tolerance and
        abs(variance - config.movement**2) <= variance_tolerance,
    }
    return {
        "kind": "primitive_distribution_validation",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(), "numpy": np.__version__,
        "seed": seed, "replication": replication, "horizon": horizon,
        "generator": "PCG64", "stream_order": list(STREAM_NAMES),
        "config": asdict(config), "family_failure_bound": 1e-6,
        "bernoulli_checks": checks, "price_increment_checks": increment_checks,
        "mean_customer_times_direction": float((signs * epsilon).mean()),
        "direction_mismatch_probability": float((signs != epsilon).mean()),
        "informed_always_matches": bool((signs[informed] == epsilon[informed]).all()),
        "runtime_seconds": perf_counter() - started,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    runs = [validate_distribution(replication=r) for r in (0, 1)]
    passed = all(
        all(check["passed"] for check in run["bernoulli_checks"].values())
        and run["price_increment_checks"]["passed"] and run["informed_always_matches"]
        for run in runs
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps({"passed": passed, "runs": runs}, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Primitive validation passed={passed}; saved {args.output}")
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
