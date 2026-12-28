"""Rational short-horizon enumeration, independently accounting each cash flow."""

from fractions import Fraction
from itertools import product

import numpy as np

from market_making.analytical import Baseline, cumulative_markout_moments
from market_making.config import MarketConfig
from market_making.monte_carlo import run_vectorized
from market_making.randomness import PrimitiveEvent
from market_making.risk_analytical import inventory_distribution, terminal_wealth_moments
from market_making.simulation import run_event_driven
from market_making.simulation_config import SimulationConfig


def exact_paths(horizon: int, alpha: Fraction, *, compare_engines: bool = True) -> dict:
    if type(horizon) is not int or not 1 <= horizon <= 4 or not 0 <= alpha <= 1:
        raise ValueError("enumeration requires T=1..4 and alpha in [0,1]")
    branches = []
    for direction in (-1, 1):
        branches.append((alpha / 2, direction, direction,
                         PrimitiveEvent(direction, float(alpha / 2), -direction, 0.5)))
        for sign in (-1, 1):
            if alpha < 1:
                branches.append(((1 - alpha) / 4, direction, sign,
                                 PrimitiveEvent(direction, float(alpha), sign, 0.5)))
    branches = [b for b in branches if b[0] > 0]
    samples = []
    distribution: dict[int, Fraction] = {}
    config = SimulationConfig(market=MarketConfig(informed_fraction=float(alpha)))
    for path in product(branches, repeat=horizon):
        probability, cash, inventory = Fraction(1), Fraction(0), 0
        mid, cumulative = Fraction(100), Fraction(0)
        for mass, direction, sign, _ in path:
            probability *= mass
            price = mid + sign * Fraction(1, 20)
            new_mid = mid + direction * Fraction(1, 10)
            old_wealth, old_inventory = cash + inventory * mid, inventory
            cash_flow = sign * price - Fraction(1, 200)
            cash += cash_flow
            inventory -= sign
            trade_mark = cash_flow - sign * new_mid
            cumulative += trade_mark
            new_wealth = cash + inventory * new_mid
            if new_wealth - old_wealth != old_inventory * (new_mid - mid) + trade_mark:
                raise RuntimeError("exact accounting identity failed")
            mid = new_mid
        wealth = cash + inventory * mid
        distribution[inventory] = distribution.get(inventory, Fraction(0)) + probability
        samples.append((probability, wealth, Fraction(inventory), cumulative))
        if compare_engines:
            tape = tuple(b[3] for b in path)
            event = run_event_driven(config, tape, detailed=True)
            vector = run_vectorized(config, tape, detailed=True)
            if event.summary != vector.summary:
                raise RuntimeError("enumerated engines disagree")
            for key in event.trace:
                if not np.array_equal(event.trace[key], vector.trace[key]):
                    raise RuntimeError(f"enumerated trace mismatch: {key}")
            if event.summary["pnl"] != wealth * 1000 or event.summary["markout"] != cumulative * 1000:
                raise RuntimeError("exact rational and execution accounting disagree")
    if sum(s[0] for s in samples) != 1:
        raise RuntimeError("path probability mass is not one")
    moments = {}
    for index, name in ((1, "wealth"), (2, "inventory"), (3, "markout")):
        mean = sum(p * row[index] for row in samples for p in (row[0],))
        variance = sum(row[0] * (row[index] - mean) ** 2 for row in samples)
        moments[name] = {"mean": str(mean), "variance": str(variance)}
    baseline = Baseline(0.05, float(alpha), 0.1, 0.005)
    wealth_theory = terminal_wealth_moments(baseline, horizon)
    mark_theory = cumulative_markout_moments(baseline, horizon)
    for name, theory in (("wealth", wealth_theory), ("markout", mark_theory)):
        if abs(float(Fraction(moments[name]["mean"])) - theory.mean) > 1e-12:
            raise RuntimeError("exact mean disagrees with theory")
        if abs(float(Fraction(moments[name]["variance"])) - theory.variance) > 1e-12:
            raise RuntimeError("exact variance disagrees with theory")
    if Fraction(moments["inventory"]["mean"]) != 0 or Fraction(moments["inventory"]["variance"]) != horizon:
        raise RuntimeError("inventory moments disagree")
    expected_distribution = inventory_distribution(horizon)
    if any(float(mass) != expected_distribution[q] for q, mass in distribution.items()):
        raise RuntimeError("binomial inventory distribution disagrees")
    return {
        "horizon": horizon, "alpha": str(alpha), "positive_probability_paths": len(samples),
        "moments_exact": moments,
        "inventory_distribution_exact": {str(q): str(p) for q, p in sorted(distribution.items())},
        "engines_compared": compare_engines, "passed": True,
    }
