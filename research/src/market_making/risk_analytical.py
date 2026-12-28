"""Inventory and terminal-wealth predictions, independent of simulators."""

from math import comb

from market_making.analytical import Baseline, Moments, cumulative_markout_moments


def inventory_distribution(horizon: int) -> dict[int, float]:
    if type(horizon) is not int or horizon < 0:
        raise ValueError("horizon must be a nonnegative integer")
    return {horizon - 2 * k: comb(horizon, k) / 2**horizon for k in range(horizon + 1)}


def inventory_moments(horizon: int) -> Moments:
    if type(horizon) is not int or horizon < 0:
        raise ValueError("horizon must be a nonnegative integer")
    return Moments(0, horizon)


def terminal_wealth_moments(model: Baseline, horizon: int, initial_inventory: int = 0) -> Moments:
    if type(initial_inventory) is not int:
        raise ValueError("initial inventory must be an integer")
    marks = cumulative_markout_moments(model, horizon)
    exposure = horizon * initial_inventory**2 + horizon * (horizon - 1) / 2
    return Moments(marks.mean, marks.variance + model.movement**2 * exposure)
