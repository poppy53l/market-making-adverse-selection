"""Statistical calculations and integration ordering independent of simulations."""

from math import sqrt

import numpy as np
import pytest

from market_making.metrics import replication_risk
from market_making.market_events import MarketReplay
from market_making.market_maker import FixedSpreadMarketMaker
from market_making.randomness import PrimitiveEvent
from market_making.simulation import run_event_driven
from market_making.simulation_config import SimulationConfig
from market_making.validate_accounting import moment_estimates
from market_making.accounting import Ledger
from market_making.monte_carlo import run_vectorized
from market_making.order_book import OrderBook


def test_replication_moments_and_nongaussian_variance_se():
    result = moment_estimates(np.array([1., 2., 3., 4.]), 2.5, 5 / 3)
    assert result["mean"] == 2.5
    assert result["variance"] == pytest.approx(5 / 3)
    assert result["mean_se"] == pytest.approx(sqrt(5 / 12))
    assert result["variance_se"] == pytest.approx(4 / (3 * sqrt(3)))
    assert result["mean_ci95"][0] == pytest.approx(2.5 - 1.96 * sqrt(5 / 12))
    degenerate = moment_estimates(np.full(20, -0.055), -0.055, 0)
    assert degenerate["mean_passed"] and degenerate["variance_passed"]
    assert degenerate["variance"] == 0
    assert degenerate["variance_se"] == 0
    assert degenerate["mean"] == -0.055
    risk = replication_risk(np.array([-2., 0, 4]), np.array([-2, 0, 2]))
    assert risk["probability_terminal_loss"] == pytest.approx(1 / 3)
    assert risk["mean_absolute_terminal_inventory"] == pytest.approx(4 / 3)
    assert risk["rms_terminal_inventory"] == pytest.approx(sqrt(8 / 3))


def test_failed_quote_commit_prevents_customer_release(monkeypatch):
    released = []
    original = MarketReplay.release_order

    def observe_release(self):
        released.append(True)
        return original(self)

    def reject_commit(self, observation, book):
        raise ValueError("quote rejected")

    monkeypatch.setattr(MarketReplay, "release_order", observe_release)
    monkeypatch.setattr(FixedSpreadMarketMaker, "commit", reject_commit)
    with pytest.raises(ValueError, match="quote rejected"):
        run_event_driven(SimulationConfig(), [PrimitiveEvent(1, .2, -1, .1)])
    assert released == []


def test_vectorized_engine_does_not_delegate_accounting_or_matching(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("independent engine called event-accounting implementation")

    monkeypatch.setattr(Ledger, "process", forbidden)
    monkeypatch.setattr(OrderBook, "submit", forbidden)
    result = run_vectorized(SimulationConfig(), [PrimitiveEvent(1, .2, -1, .1)])
    assert result.summary["pnl"] == -55
