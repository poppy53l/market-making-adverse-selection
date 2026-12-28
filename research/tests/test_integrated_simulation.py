"""Real book integration, adversarial tapes, exact paths, and independent arrays."""

from dataclasses import fields
from fractions import Fraction

import numpy as np
import pytest

from market_making.config import MarketConfig
from market_making.exact_validation import exact_paths
from market_making.market_maker import FixedSpreadMarketMaker, QuoteObservation
from market_making.monte_carlo import run_vectorized
from market_making.order_book import OrderBook
from market_making.randomness import PrimitiveEvent, RandomStreams
from market_making.risk_analytical import inventory_moments, terminal_wealth_moments
from market_making.analytical import Baseline
from market_making.simulation import run_event_driven
from market_making.simulation_config import SimulationConfig, to_units


def assert_engines(config, tape):
    a = run_event_driven(config, tape, detailed=True)
    b = run_vectorized(config, tape, detailed=True)
    assert a.summary == b.summary
    for key in a.trace:
        np.testing.assert_array_equal(a.trace[key], b.trace[key], err_msg=key)
    assert run_event_driven(config, tape).summary == a.summary
    assert run_vectorized(config, tape).summary == a.summary
    return a


def test_quote_replacement_and_information_interface():
    maker = FixedSpreadMarketMaker(50, 10)
    book = OrderBook(check_invariants=True)
    first = QuoteObservation(0, 100000)
    maker.commit(first, book)
    assert (book.best_bid, book.best_ask) == (9995, 10005)
    maker.commit(QuoteObservation(1, 100100), book)
    assert (book.best_bid, book.best_ask) == (10005, 10015)
    assert sum(o.remaining for o in book.orders()) == 2
    assert all(o.cancelled == 1 for o in book.orders()[:2])
    assert {f.name for f in fields(first)} == {"step", "reference_units"}
    assert not any(hasattr(maker, name) for name in ("market", "tape", "alpha", "informed_fraction"))
    with pytest.raises(ValueError):
        maker.commit(first, book)


def test_accounting_examples_through_actual_book():
    for direction, expected in ((1, -55), (-1, 145)):
        result = assert_engines(SimulationConfig(market=MarketConfig(informed_fraction=0)),
                                [PrimitiveEvent(direction, 0.9, 1, 0)])
        assert result.summary["terminal_cash"] == 100045
        assert result.summary["terminal_inventory"] == -1
        assert result.summary["terminal_wealth"] == expected
    zero = SimulationConfig(market=MarketConfig(movement=0, informed_fraction=0))
    roundtrip = assert_engines(zero, [PrimitiveEvent(1, 0.5, sign, 0) for sign in (-1, 1)])
    assert (roundtrip.summary["spread"], roundtrip.summary["cost"], roundtrip.summary["pnl"]) == (100, 10, 90)


def test_adversarial_and_random_path_equivalence():
    patterns = [
        [(1, 1)] * 100, [(-1, -1)] * 100,
        [(1, -1)] * 100, [(-1, 1)] * 100,
        [(1, 1), (-1, -1)] * 50,
        [(1, 1)] * 50 + [(-1, 1)] * 50,
    ]
    for alpha in (0, 0.3, 1):
        config = SimulationConfig(market=MarketConfig(informed_fraction=alpha))
        for pattern in patterns:
            tape = [PrimitiveEvent(e, 0.2, u, 0.5) for e, u in pattern]
            result = assert_engines(config, tape)
            assert result.summary["volume"] == len(tape)
        assert_engines(config, RandomStreams.from_seed(20261223).draw(200))
    assert_engines(SimulationConfig(initial_inventory=2, initial_cash="1.005"), [])
    assert_engines(SimulationConfig(initial_inventory=-2), RandomStreams.from_seed(2).draw(100))
    # Half-tick reference / half-spread with valid whole-tick quotes.
    assert_engines(SimulationConfig(
        market=MarketConfig(initial_price=100.005), half_spread="0.005"
    ), RandomStreams.from_seed(3).draw(30))


def test_invalid_configs_and_nonpositive_price_stop():
    for kwargs in ({"half_spread": "0"}, {"cost": "-0.005"}, {"cost": "0.0005"},
                   {"half_spread": "0.005"}, {"tick_size": "0"}, {"initial_inventory": True},
                   {"market": MarketConfig(movement=0.005)}):
        with pytest.raises(ValueError):
            SimulationConfig(**kwargs)
    with pytest.raises(ValueError):
        to_units("0.0005")
    config = SimulationConfig(market=MarketConfig(initial_price=0.1, movement=0.1))
    tape = [PrimitiveEvent(-1, 0.1, -1, 0)]
    for engine in (run_event_driven, run_vectorized):
        with pytest.raises(ValueError):
            engine(config, tape)
    with pytest.raises(ValueError, match="int64"):
        SimulationConfig().check_int64_capacity(10**12)


def test_exact_short_horizon_inventory_and_wealth():
    for horizon in (1, 2, 3, 4):
        result = exact_paths(horizon, Fraction(3, 10))
        assert result["passed"]
        assert inventory_moments(horizon).variance == horizon
    for alpha in (0, 1):
        assert exact_paths(3, Fraction(alpha))["passed"]
    # At full information, one-step markout is deterministic; later wealth is not.
    assert terminal_wealth_moments(Baseline(.05, 1, .1, .005), 1).variance == 0
    assert terminal_wealth_moments(Baseline(.05, 1, .1, .005), 4).variance == pytest.approx(.06)
