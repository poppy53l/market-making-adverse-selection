"""Deterministic primitives, boundaries and explicit information interfaces."""

from dataclasses import FrozenInstanceError, fields

import pytest

from market_making.config import MarketConfig
from market_making.market_events import MarketObservation, MarketReplay, customer_order
from market_making.price_process import SymmetricRandomWalk, price_path
from market_making.randomness import PrimitiveEvent
from market_making.traders import CustomerOrder, InformedTrader, UninformedTrader


def test_price_path_and_zero_movement():
    assert price_path(MarketConfig(), [1, -1, -1, 1]) == (
        100, 100.1, 100, 99.9, 100
    )
    assert price_path(MarketConfig(movement=0), [1, -1, 1]) == (100,) * 4
    assert price_path(MarketConfig(), []) == (100,)
    # The additive model is deliberately not floored.
    assert price_path(MarketConfig(initial_price=0.1, movement=0.2), [-1])[-1] == -0.1
    assert price_path(MarketConfig(), [1, -1] * 10000)[-1] == 100


def test_price_overflow_is_explicit_and_does_not_advance():
    walk = SymmetricRandomWalk(MarketConfig(initial_price=1e308, movement=1e308))
    with pytest.raises(ValueError, match="overflow"):
        walk.advance(1)
    assert walk.current_price == 1e308


@pytest.mark.parametrize("arguments", [
    {"initial_price": 0}, {"initial_price": -1}, {"movement": -1},
    {"informed_fraction": 1.1}, {"informed_fraction": -0.1},
    {"movement": float("nan")}, {"initial_price": float("inf")},
    {"movement": True}, {"movement": "0.1"},
])
def test_invalid_config(arguments):
    with pytest.raises(ValueError):
        MarketConfig(**arguments)


@pytest.mark.parametrize("sign", [0, 2, True, 1.0])
def test_invalid_signs(sign):
    with pytest.raises(ValueError):
        InformedTrader().decide(next_direction=sign)
    with pytest.raises(ValueError):
        SymmetricRandomWalk(MarketConfig()).advance(sign)


def test_trader_information_interfaces_and_signs():
    for sign in (-1, 1):
        assert InformedTrader().decide(next_direction=sign) == CustomerOrder(sign)
        assert UninformedTrader().decide(private_direction=sign) == CustomerOrder(sign)
    with pytest.raises(TypeError):
        UninformedTrader().decide(private_direction=1, next_direction=-1)
    with pytest.raises(TypeError):
        InformedTrader().decide(next_direction=1, future_path=[100, 101])
    with pytest.raises(ValueError):
        CustomerOrder(1, quantity=2)


def test_selection_boundaries_and_unused_execution_uniform():
    for uniform in (0, 0.999999):
        event = PrimitiveEvent(1, uniform, -1, 0.4)
        assert customer_order(event, 0).sign == -1
        assert customer_order(event, 1).sign == 1
    # Equality selects the uninformed branch, consistently with u < alpha.
    assert customer_order(PrimitiveEvent(1, 0.3, -1, 0), 0.3).sign == -1
    for execution in (0, 0.999999):
        assert customer_order(PrimitiveEvent(1, 0.2, -1, execution), 0.3).quantity == 1
    with pytest.raises(ValueError):
        PrimitiveEvent(1, 1, -1, 0.2)


def replay(events, config=MarketConfig()):
    market = MarketReplay(config, events)
    result = []
    for _ in events:
        observation = market.observe()
        order = market.release_order()
        result.append((observation, order, market.reveal()))
    with pytest.raises(StopIteration):
        market.observe()
    return result


def test_predetermined_replay_and_event_order():
    tape = (PrimitiveEvent(1, 0.1, -1, 0.7), PrimitiveEvent(-1, 0.9, 1, 0.1))
    records = replay(tape)
    assert records == replay(tape)
    assert [r[1].sign for r in records] == [1, 1]
    assert [r[2].mid_after for r in records] == [100.1, 100]
    market = MarketReplay(MarketConfig(), tape)
    with pytest.raises(RuntimeError):
        market.release_order()
    with pytest.raises(RuntimeError):
        market.reveal()
    market.observe()
    with pytest.raises(RuntimeError):
        market.observe()
    market.release_order()
    with pytest.raises(RuntimeError):
        market.release_order()
    market.reveal()
    with pytest.raises(RuntimeError):
        market.reveal()
    assert replay(()) == []


def test_public_snapshots_hide_future_and_identity():
    up = MarketReplay(MarketConfig(), [PrimitiveEvent(1, 0.1, 1, 0)])
    down = MarketReplay(MarketConfig(), [PrimitiveEvent(-1, 0.9, 1, 0)])
    left, right = up.observe(), down.observe()
    assert left == right == MarketObservation(0, 100)
    assert {f.name for f in fields(left)} == {"step", "mid_price"}
    assert up.release_order() == down.release_order() == CustomerOrder(1)
    assert {f.name for f in fields(CustomerOrder(1))} == {"sign", "quantity"}
    with pytest.raises(FrozenInstanceError):
        left.mid_price = 999
    first, second = up.reveal(), down.reveal()
    assert first.mid_after != second.mid_after
    assert {f.name for f in fields(first)} == {
        "step", "mid_before", "mid_after", "customer_sign"
    }


def test_uninformed_order_is_invariant_to_future_direction():
    up = PrimitiveEvent(1, 0.8, -1, 0.2)
    down = PrimitiveEvent(-1, 0.8, -1, 0.2)
    assert customer_order(up, 0.3) == customer_order(down, 0.3)
