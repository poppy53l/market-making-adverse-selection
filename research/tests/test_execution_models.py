"""Economics, boundaries, independent derivatives, grid and optional accounting."""

from decimal import Decimal, localcontext
from fractions import Fraction
from math import exp, log

import numpy as np
import pytest

from market_making.analytical import Baseline, baseline_moments
from market_making.config import MarketConfig
from market_making.execution import MandatoryExecution, ReservationValueExecution, SmoothExecution
from market_making.execution_analytical import (
    break_even_fraction, derivatives, from_probabilities, horizon_moments,
    predict, probabilities, selection_derivative,
)
from market_making.execution_enumeration import enumerate_optional
from market_making.monte_carlo import run_vectorized
from market_making.randomness import PrimitiveEvent, RandomStreams
from market_making.risk_analytical import terminal_wealth_moments
from market_making.simulation import run_event_driven
from market_making.simulation_config import SimulationConfig
from market_making.spread_grid import analyze_grid, reservation_candidates
from market_making.validate_execution import pooled_ratio


def same_engines(config, tape, model):
    a = run_event_driven(config, tape, detailed=True, execution=model)
    b = run_vectorized(config, tape, detailed=True, execution=model)
    assert a.summary == b.summary
    assert a.research == b.research
    for key in a.trace:
        np.testing.assert_array_equal(a.trace[key], b.trace[key], err_msg=key)
    return a


def test_mandatory_recovers_all_previous_moments_and_paths():
    model = MandatoryExecution()
    for alpha in (0, .3, 1):
        prediction = predict(model, alpha, .05, .1, .005)
        original = baseline_moments(Baseline(.05, alpha, .1, .005))
        assert float(prediction.per_arrival) == pytest.approx(original.mean)
        assert float(prediction.variance) == pytest.approx(original.variance)
        assert prediction.beta == Decimal(str(alpha))
        for horizon in (0, 1, 20):
            risk = horizon_moments(prediction, .1, horizon)
            old = terminal_wealth_moments(Baseline(.05, alpha, .1, .005), horizon)
            assert float(risk["wealth_variance"]) == pytest.approx(old.variance)
        config = SimulationConfig(market=MarketConfig(informed_fraction=alpha))
        tape = RandomStreams.from_seed(20261227).draw(30)
        new = same_engines(config, tape, model)
        old = run_event_driven(config, tape, detailed=True)
        assert new.summary == old.summary
        for key in old.trace:
            np.testing.assert_array_equal(new.trace[key], old.trace[key])


def test_probability_boundaries_and_no_indifference_trade():
    reservation = ReservationValueExecution(20)
    for s, expected in ((.099999, 1), (.1, 0), (.100001, 0)):
        assert probabilities(reservation, s, .1)[1] == expected
        assert reservation.willing(True, s, .1, 0) == bool(expected)
    assert probabilities(reservation, 0, 0) == (Decimal(1), Decimal(0))
    for model in (MandatoryExecution(), reservation, SmoothExecution()):
        assert model.willing(False, .05, .1, 0)
    tiny = predict(SmoothExecution(10000, 10000), .3, .1, .1, 0)
    assert tiny.fill > 0 and tiny.beta == Decimal(".3")
    assert float(tiny.fill) == 0  # Analytical API intentionally retains Decimal.
    tiny_grid = analyze_grid(SmoothExecution(10000, 10000), .3, 0, 0, [".1", ".2"])
    assert tiny_grid["per_arrival_optimum"]["spreads"] == [Decimal(".1")]
    assert tiny_grid["per_arrival_optimum"]["positive_profit"]
    assert tiny_grid["zero_ticks"] == []
    with pytest.raises(ValueError):
        ReservationValueExecution(0)
    with pytest.raises(ValueError):
        SmoothExecution(-1, 2)
    with pytest.raises(ValueError):
        SmoothExecution(2, float("nan"))
    with pytest.raises(ValueError):
        predict(reservation, 1.1, .05, .1, .005)
    with pytest.raises(ValueError):
        reservation.willing(True, .05, .1, 1)


def test_bayes_selection_and_derivatives_against_finite_differences():
    for model, direction in ((SmoothExecution(80, 20), 1),
                             (SmoothExecution(20, 20), 0),
                             (SmoothExecution(20, 60), -1),
                             (ReservationValueExecution(20), 1)):
        s = Decimal(".03")
        prediction = predict(model, ".3", s, ".1", ".005")
        derivative = derivatives(model, ".3", s, ".1", ".005")
        assert (prediction.uplift > 0) - (prediction.uplift < 0) == direction
        assert (derivative["beta_prime"] > 0) - (derivative["beta_prime"] < 0) == direction
        assert float(derivative["per_arrival_prime"]) == pytest.approx(float(derivative["decomposed_prime"]))
        with localcontext() as context:
            context.prec = 60
            step = Decimal("1e-10")
            lo, hi = (predict(model, ".3", s + sign * step, ".1", ".005") for sign in (-1, 1))
            numerical = (hi.beta - lo.beta) / (2 * step)
            assert float(derivative["beta_prime"]) == pytest.approx(float(numerical), abs=1e-9)
    s = log(.7 / .3) / 60
    assert float(derivatives(SmoothExecution(80, 20), .3, s, .1, .005)["per_execution_prime"]) == pytest.approx(-.5)
    with pytest.raises(ValueError, match="threshold"):
        derivatives(ReservationValueExecution(), .3, .1, .1, .005)
    assert selection_derivative(.3, 0, 0, 0, 0) is None


def test_break_even_degeneracies_direction_and_zero_volume():
    root = break_even_fraction(.05, .1, .005, 1, 1)
    assert root["root"] == Decimal(".45") and root["feasible"] and root["root_has_volume"]
    assert break_even_fraction(.05, .1, .005, 0, 0)["classification"] == "all_zero"
    assert break_even_fraction(.05, 0, .005, 1, 1)["classification"] == "all_positive"
    assert break_even_fraction(0, 0, .005, 1, 1)["classification"] == "all_negative"
    assert not break_even_fraction(0, .1, .005, 1, 1)["feasible"]
    # B exceeds A, so the inequality reverses; the algebraic root is infeasible.
    reverse = break_even_fraction(.2, .1, 0, ".01", 1)
    assert reverse["classification"] == "positive_above_root"
    assert not reverse["feasible"]
    endpoint = break_even_fraction(.1, .1, .005, ".2", 0)
    assert endpoint["root"] == 1 and endpoint["root_has_volume"] is False
    zero = from_probabilities(1, .1, .1, .005, ".2", 0)
    assert zero.fill == zero.per_arrival == zero.variance == 0
    assert zero.beta is None and zero.per_execution is None


def test_rational_enumeration_moments_and_probability_mass():
    for p_u, p_i in ((Fraction(1, 2), Fraction(3, 4)), (Fraction(1), Fraction(1)),
                     (Fraction(0), Fraction(0))):
        alpha = Fraction(3, 10)
        for horizon in (1, 2, 3):
            enumerated = enumerate_optional(alpha, p_u, p_i, 50, 100, 5, horizon)
            prediction = from_probabilities(".3", 50, 100, 5,
                                           Decimal(p_u.numerator) / p_u.denominator,
                                           Decimal(p_i.numerator) / p_i.denominator)
            theory = horizon_moments(prediction, 100, horizon)
            assert enumerated["probability_mass"] == 1
            for name in ("volume", "markout", "inventory", "wealth"):
                for moment in ("mean", "variance"):
                    assert float(enumerated["moments"][name][moment]) == pytest.approx(
                        float(theory[f"{name}_{moment}"]))
            if enumerated["fill"]:
                assert float(enumerated["beta"]) == pytest.approx(float(prediction.beta))
                assert float(enumerated["per_execution"]) == pytest.approx(float(prediction.per_execution))
            else:
                assert enumerated["beta"] is enumerated["per_execution"] is None


def test_grid_optimum_neighbors_ties_and_threshold_jump():
    model = ReservationValueExecution(20)
    result = analyze_grid(model, 0, ".01", ".005", [Decimal(i) / 100 for i in range(1, 21)])
    # Independent exhaustive float calculation; continuous maximum .055 is off-grid.
    independently = {i: exp(-20 * i / 100) * (i / 100 - .005) for i in range(1, 21)}
    winner = max(independently, key=independently.get)
    assert result["per_arrival_optimum"]["spreads"] == [Decimal(winner) / 100]
    assert result["per_execution_optimum"]["spreads"] == [Decimal(".2")]
    assert Decimal(".055") not in result["per_arrival_optimum"]["spreads"]
    ties = analyze_grid(model, 1, ".1", ".005", [".1", ".11", ".12"])
    assert ties["per_arrival_optimum"]["spreads"] == [Decimal(".1"), Decimal(".11"), Decimal(".12")]
    assert ties["per_arrival_optimum"]["all_zero_volume"]
    assert ties["per_execution_optimum"] is None
    with pytest.raises(ValueError, match="whole-tick"):
        analyze_grid(model, .3, .1, .005, [".055"])
    left = predict(model, ".3", ".0999999999", ".1", ".005").per_arrival
    at = predict(model, ".3", ".1", ".1", ".005").per_arrival
    assert float(at - left) == pytest.approx(.0015, abs=1e-10)


def test_optional_engines_across_models_and_execution_boundaries():
    tape = RandomStreams.from_seed(20261227, 999).draw(100)
    for model in (MandatoryExecution(), ReservationValueExecution(20),
                  SmoothExecution(80, 20), SmoothExecution(20, 80), SmoothExecution(20, 20)):
        for alpha in (0, .3, 1):
            for spread, movement in ((".05", .1), (".1", .1), (".11", .1), (".05", 0), (".02", .2)):
                config = SimulationConfig(market=MarketConfig(informed_fraction=alpha, movement=movement),
                                          half_spread=spread)
                result = same_engines(config, tape, model)
                assert result.summary["volume"] == int(result.trace["filled"].sum())
                missing = result.trace["filled"] == 0
                assert np.all(result.trace["cost"][missing] == 0)
                assert np.all(result.trace["markout"][missing] == 0)
                assert np.all(result.trace["execution_price"][missing] == 0)


def test_no_fill_steps_revalue_inventory_and_preserve_cash():
    model = ReservationValueExecution()
    config = SimulationConfig(market=MarketConfig(informed_fraction=1), half_spread=".1",
                              initial_inventory=2)
    result = same_engines(config, [PrimitiveEvent(1, .1, 1, 0)] * 3, model)
    assert result.summary["volume"] == result.summary["cost"] == 0
    assert result.summary["terminal_cash"] == 0
    assert result.summary["pnl"] == result.summary["revaluation"] == 600
    # Obtain inventory on step one; decline step two but still reveal its price.
    config = SimulationConfig(market=MarketConfig(informed_fraction=0))
    tape = [PrimitiveEvent(1, .5, 1, 0), PrimitiveEvent(1, .5, -1, .99)]
    result = same_engines(config, tape, model)
    np.testing.assert_array_equal(result.trace["filled"], [1, 0])
    assert result.trace["revaluation"][1] == -100
    assert result.trace["cash"][1] == result.trace["cash"][2]
    free = same_engines(SimulationConfig(cost="0"), tape, model)
    assert free.summary["cost"] == 0


def test_vector_execution_probabilities_do_not_call_event_model(monkeypatch):
    model = SmoothExecution(80, 20)
    def forbidden(*args, **kwargs):
        raise AssertionError("shared probability decision called")
    monkeypatch.setattr(SmoothExecution, "log_probabilities", forbidden)
    result = run_vectorized(SimulationConfig(), [PrimitiveEvent(1, .2, 1, 0)], execution=model)
    assert result.summary["volume"] == 1


def test_continuous_candidates_grid_globality_and_multiple_crossings():
    for alpha, rate in ((0, 20), (.3, 20), (.01, 100), (.95, 20)):
        candidates = reservation_candidates(alpha, ".1", ".005", rate, 0, .2)
        grid = analyze_grid(ReservationValueExecution(rate), alpha, ".1", ".005",
                            [Decimal(i) / 100 for i in range(1, 21)])
        # Monotone pieces imply tick maxima occur next to a stationary/boundary
        # candidate. Verify that independent candidate projection matches full grid.
        projected = set()
        for row in candidates["candidates"]:
            index = int(row["spread"] * 100)
            projected.update(i for i in (index - 1, index, index + 1) if 1 <= i <= 20)
        values = [predict(ReservationValueExecution(rate), alpha, Decimal(i) / 100,
                          ".1", ".005").per_arrival for i in projected]
        assert max(values) == grid["per_arrival_optimum"]["value"]
    multiple = analyze_grid(SmoothExecution(80, 20), ".0356", ".1", ".005",
                            [Decimal(i) / 100 for i in range(1, 21)])
    assert len(multiple["sign_change_brackets_not_roots"]) == 3
    jump = analyze_grid(ReservationValueExecution(20), ".95", ".1", ".005", [".09", ".1"])
    assert jump["threshold_sign_change_brackets"] == [(Decimal(".09"), Decimal(".1"))]
    assert jump["zero_ticks"] == []
    numerical_tie = analyze_grid(ReservationValueExecution(log(2) / .01), 0, ".001", 0,
                                 [".01", ".02"], tie_tolerance="1e-15")
    assert numerical_tie["per_arrival_optimum"]["positive_profit"]
    assert len(numerical_tie["per_arrival_optimum"]["spreads"]) == 2
    flat = reservation_candidates(1, ".1", ".005", 20, 0, .2)
    assert flat["flat_maximum_intervals"] == [[.1, .2]]
    assert flat["zero_volume_maximum"]


def test_pooled_estimands_preserve_undefined_and_sparse_cases():
    counts = np.array([50, 100, 0])
    ratio = pooled_ratio(np.array([25, 25, 0]), counts, Decimal(".3"))
    assert ratio["estimate"] == pytest.approx(1 / 3)  # Not mean(.5, .25).
    assert ratio["total_fills"] == 150 and ratio["se"] is not None
    missing = pooled_ratio(np.zeros(3), np.zeros(3), None)
    assert missing["estimate"] is None and missing["ci95"] is None
    sparse = pooled_ratio(np.array([1, 0, 0]), np.array([1, 1, 0]), Decimal(".3"))
    assert sparse["estimate"] == .5 and sparse["ci95"] is None
    with pytest.raises(ValueError):
        pooled_ratio(np.zeros(3), np.array([1, -1, 0]), None)
