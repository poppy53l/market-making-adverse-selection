"""Deterministic mathematical checks; no stochastic acceptance thresholds."""

from fractions import Fraction
from itertools import product
from math import fsum

import pytest

from market_making.analytical import (
    Baseline,
    baseline_moments,
    break_even_fraction,
    break_even_half_spread,
    conditional_mean,
    cumulative_markout_moments,
    enumerate_outcomes,
    enumerated_moments,
)


@pytest.mark.parametrize(
    "alpha,mean,variance",
    [
        (0, 0.045, 0.01),
        (0.30, 0.015, 0.0091),
        (0.45, 0, 0.007975),
        (0.80, -0.035, 0.0036),
        (1, -0.055, 0),
    ],
)
def test_documented_examples(alpha, mean, variance):
    model = Baseline(0.05, alpha, 0.1, 0.005)
    for actual in (baseline_moments(model), enumerated_moments(model)):
        assert actual.mean == pytest.approx(mean, abs=1e-14)
        assert actual.variance == pytest.approx(variance, abs=1e-14)


@pytest.mark.parametrize(
    "spread,alpha,movement,cost",
    list(product((0, 0.05, 0.2), (0, 0.3, 1), (0, 0.1), (0, 0.005))),
)
def test_closed_form_against_primitive_enumeration(spread, alpha, movement, cost):
    model = Baseline(spread, alpha, movement, cost)
    rows = enumerate_outcomes(model)
    assert len(rows) == 6
    assert fsum(row.probability for row in rows) == pytest.approx(1)
    assert all(0 <= row.probability <= 1 for row in rows)
    assert all(row.customer_sign == row.movement_sign for row in rows if row.informed)
    exact = enumerated_moments(model)
    formula = baseline_moments(model)
    assert exact.mean == pytest.approx(formula.mean, abs=1e-14)
    assert exact.variance == pytest.approx(formula.variance, abs=1e-14)


def test_exact_rational_tree_independent_of_float_formulas():
    # Explicit primitive table: no formula or production enumeration generates it.
    probabilities = [Fraction(3, 20)] * 2 + [Fraction(7, 40)] * 4
    profits = [Fraction(-11, 200)] * 3 + [
        Fraction(29, 200), Fraction(29, 200), Fraction(-11, 200)
    ]
    mean = sum(p * x for p, x in zip(probabilities, profits))
    variance = sum(p * (x - mean) ** 2 for p, x in zip(probabilities, profits))
    assert sum(probabilities) == 1
    assert mean == Fraction(3, 200)
    assert variance == Fraction(91, 10000)
    actual = enumerated_moments(Baseline(0.05, 0.3, 0.1, 0.005))
    assert actual.mean == pytest.approx(float(mean))
    assert actual.variance == pytest.approx(float(variance))


def test_type_conditional_predictions():
    model = Baseline(0.05, 0.3, 0.1, 0.005)
    for informed, expected in ((False, 0.045), (True, -0.055)):
        subset = [r for r in enumerate_outcomes(model) if r.informed == informed]
        conditional = fsum(r.probability * r.markout for r in subset) / fsum(
            r.probability for r in subset
        )
        assert conditional == pytest.approx(expected)
        assert conditional_mean(model, informed=informed) == pytest.approx(expected)
    with pytest.raises(ValueError):
        conditional_mean(model, informed=1)


@pytest.mark.parametrize("spread,root", [(0, -0.05), (0.005, 0), (0.05, 0.45), (0.105, 1), (0.2, 1.95)])
def test_unclipped_fraction_roots(spread, root):
    assert break_even_fraction(Baseline(spread, 0.3, 0.1, 0.005)) == pytest.approx(root)


def test_half_spread_root_and_full_spread_distinction():
    model = Baseline(0.05, 0.3, 0.1, 0.005)
    root = break_even_half_spread(model)
    assert root == pytest.approx(0.035)
    assert 2 * root == pytest.approx(0.07)
    assert baseline_moments(Baseline(root, 0.3, 0.1, 0.005)).mean == pytest.approx(0)


@pytest.mark.parametrize("spread", [0, 0.005, 0.05])
def test_zero_movement_has_no_unique_fraction_root(spread):
    model = Baseline(spread, 0.3, 0, 0.005)
    with pytest.raises(ValueError, match="no unique"):
        break_even_fraction(model)
    assert baseline_moments(model).variance == 0
    assert baseline_moments(model).mean == pytest.approx(spread - 0.005)
    assert break_even_half_spread(model) == 0.005


def test_cumulative_markout_prediction():
    model = Baseline(0.05, 0.3, 0.1, 0.005)
    actual = cumulative_markout_moments(model, 10_000)
    assert actual.mean == pytest.approx(150)
    assert actual.variance == pytest.approx(91)
    assert cumulative_markout_moments(model, 0).mean == 0
    assert cumulative_markout_moments(model, 0).variance == 0


def test_two_step_joint_enumeration():
    model = Baseline(0.05, 0.3, 0.1, 0.005)
    rows = enumerate_outcomes(model)
    joint = [(a.probability * b.probability, a.markout + b.markout)
             for a, b in product(rows, repeat=2)]
    mean = fsum(p * x for p, x in joint)
    variance = fsum(p * (x - mean) ** 2 for p, x in joint)
    prediction = cumulative_markout_moments(model, 2)
    assert mean == pytest.approx(prediction.mean)
    assert variance == pytest.approx(prediction.variance)


@pytest.mark.parametrize(
    "customer_sign,direction,inventory",
    list(product((-1, 1), (-1, 1), (-2, 0, 2))),
)
def test_algebraic_wealth_identity(customer_sign, direction, inventory):
    # Direct cash/wealth arithmetic; no simulation/accounting engine yet.
    mid, cash, spread, cost, movement = 100, 17, 0.05, 0.005, direction * 0.1
    price = mid + customer_sign * spread
    new_cash = cash + customer_sign * price - cost
    new_inventory = inventory - customer_sign
    wealth_change = new_cash + new_inventory * (mid + movement) - (cash + inventory * mid)
    markout = spread - customer_sign * movement - cost
    assert wealth_change == pytest.approx(inventory * movement + markout)


@pytest.mark.parametrize("field", ["half_spread", "informed_fraction", "movement", "cost"])
@pytest.mark.parametrize("bad", [-1, float("nan"), float("inf"), float("-inf"), True])
def test_invalid_parameters(field, bad):
    arguments = dict(half_spread=0.05, informed_fraction=0.3, movement=0.1, cost=0.005)
    arguments[field] = bad
    with pytest.raises(ValueError):
        Baseline(**arguments)


def test_fraction_above_one():
    with pytest.raises(ValueError):
        Baseline(0.05, 1.01, 0.1)


@pytest.mark.parametrize("bad", [-1, 1.5, True])
def test_invalid_horizon(bad):
    with pytest.raises(ValueError):
        cumulative_markout_moments(Baseline(0.05, 0.3, 0.1), bad)
