"""Examples, lifecycle rules, tick conversion and invalid-request atomicity."""

from dataclasses import FrozenInstanceError, astuple
from decimal import Decimal, localcontext

import pytest

from market_making.order_book import OrderBook
from market_making.orders import (
    OrderError, OrderRequest, OrderType, Side, Status, price_to_ticks, ticks_to_price,
)


def limit(name, side, price, quantity, owner=None):
    return OrderRequest(name, owner or name, side, OrderType.LIMIT, quantity, price)


def market(name, side, quantity):
    return OrderRequest(name, name, side, OrderType.MARKET, quantity)


@pytest.mark.parametrize("resting", [Side.SELL, Side.BUY])
def test_scenarios_a_through_f_on_both_sides(resting):
    taking = Side.BUY if resting == Side.SELL else Side.SELL
    direction = 1 if resting == Side.SELL else -1
    book = OrderBook(check_invariants=True)
    book.submit(limit("A", resting, 10000, 5))
    book.submit(limit("B", resting, 10000, 3))
    trades = book.submit(market("M", taking, 6)).executions
    assert [(t.resting_order_id, t.quantity) for t in trades] == [("A", 5), ("B", 1)]
    assert book.order("B").remaining == 2
    assert book.order("A").status == Status.FILLED

    book = OrderBook(check_invariants=True)
    for name, offset, qty in (("A", 0, 3), ("B", 1, 4), ("C", 2, 5)):
        book.submit(limit(name, resting, 10000 + direction * offset, qty))
    trades = book.submit(market("M", taking, 8)).executions
    assert [(t.resting_order_id, t.quantity) for t in trades] == [("A", 3), ("B", 4), ("C", 1)]
    assert book.order("C").remaining == 4
    vwap = sum(t.price_ticks * t.quantity for t in trades) / 8
    assert vwap == 10000 + direction * 0.75

    book = OrderBook(check_invariants=True)
    book.submit(limit("A", resting, 10000, 4))
    book.submit(limit("B", resting, 10000 + direction * 2, 6))
    result = book.submit(limit("L", taking, 10000 + direction, 8))
    assert [(t.price_ticks, t.quantity) for t in result.executions] == [(10000, 4)]
    assert result.order.remaining == 4 and result.order.status == Status.PARTIAL
    assert book.order("B").remaining == 6
    assert book.spread_ticks == 1
    # Cancelling the unfilled contra remainder prevents later execution.
    cancelled = book.cancel("B")
    assert cancelled.cancelled == 6 and cancelled.remaining == 0
    assert not book.submit(market("empty", taking, 20)).executions

    book = OrderBook(check_invariants=True)
    book.submit(limit("A", resting, 10000, 2))
    result = book.submit(market("large", taking, 5))
    assert result.order.filled == 2 and result.order.expired == 3
    assert result.order.status == Status.EXPIRED and result.order.remaining == 0
    assert book.best_bid is None and book.best_ask is None
    assert book.spread_ticks is None

    book.submit(limit("new", resting, 10000, 1))
    improved = book.submit(limit("cross", taking, 10000 + direction * 10, 1))
    assert improved.executions[0].price_ticks == 10000


def test_price_priority_beats_arrival_and_equality_crosses():
    book = OrderBook(check_invariants=True)
    book.submit(limit("worse", Side.SELL, 10002, 2))
    book.submit(limit("better", Side.SELL, 10000, 1))
    result = book.submit(limit("buyer", Side.BUY, 10000, 2))
    assert result.executions[0].resting_order_id == "better"
    assert book.best_bid == 10000 and book.best_ask == 10002
    assert [astuple(d) for d in book.depth(Side.SELL)] == [(10002, 2, 1)]


def test_replacement_loses_priority_and_is_atomic_on_invalid_request():
    book = OrderBook(check_invariants=True)
    book.submit(limit("A", Side.SELL, 10000, 5, "owner"))
    book.submit(limit("B", Side.SELL, 10000, 3))
    book.submit(market("first", Side.BUY, 1))
    before = book.orders()
    for replacement in (
        limit("A", Side.SELL, 10000, 2, "owner"),
        limit("bad-owner", Side.SELL, 10000, 2, "other"),
        limit("bad-side", Side.BUY, 10000, 2, "owner"),
        OrderRequest("bad-type", "owner", Side.SELL, OrderType.MARKET, 2),
    ):
        with pytest.raises(OrderError):
            book.replace("A", replacement)
        assert book.orders() == before
    book.replace("A", limit("A2", Side.SELL, 10000, 2, "owner"))
    assert book.order("A").filled == 1 and book.order("A").cancelled == 4
    trades = book.submit(market("last", Side.BUY, 4)).executions
    assert [(t.resting_order_id, t.quantity) for t in trades] == [("B", 3), ("A2", 1)]
    book.submit(limit("bid", Side.BUY, 9999, 2))
    moved = book.replace("A2", limit("A3", Side.SELL, 9999, 2, "owner"))
    assert moved.order.status == Status.FILLED
    assert moved.executions[0].price_ticks == 9999


def test_terminal_orders_invalid_requests_and_historical_immutability():
    book = OrderBook(check_invariants=True)
    original = book.submit(limit("A", Side.SELL, 10000, 2, "same")).order
    trade = book.submit(limit("B", Side.BUY, 10000, 2, "same")).executions[0]
    assert trade.buyer == trade.seller == "same"  # Explicitly allowed self-trade.
    assert original.remaining == 2  # Historical snapshot does not mutate.
    with pytest.raises(FrozenInstanceError):
        trade.quantity = 9
    before = book.orders()
    for order_id in ("A", "B", "unknown"):
        with pytest.raises(OrderError):
            book.cancel(order_id)
    with pytest.raises(OrderError):
        book.submit(limit("A", Side.BUY, 9999, 1))
    with pytest.raises(OrderError):
        book.submit(None)
    assert book.orders() == before
    accepted = book.submit(limit("C", Side.BUY, 9999, 1))
    assert accepted.order.arrival_sequence == 3
    book.cancel("C")
    with pytest.raises(OrderError):
        book.cancel("C")
    book.assert_invariants()


def test_input_validation_and_tick_precision():
    assert price_to_ticks(100.01) == 10001
    assert ticks_to_price(10001) == Decimal("100.01")
    assert price_to_ticks("0.015", "0.005") == 3
    assert ticks_to_price(3, "0.005") == Decimal("0.015")
    for bad in (0, -1, True, float("nan"), float("inf"), "x", "100.005", 0.1 + 0.2):
        with pytest.raises(OrderError):
            price_to_ticks(bad)
    for tick in (0, -1, "NaN", True):
        with pytest.raises(OrderError):
            price_to_ticks(100, tick)
    with localcontext() as context:
        context.prec = 3
        assert price_to_ticks("12345678901234567890.01") == 1234567890123456789001
        assert ticks_to_price(1234567890123456789001) == Decimal("12345678901234567890.01")
    for qty in (0, -1, True, 1.5):
        with pytest.raises(OrderError):
            limit("bad", Side.BUY, 10000, qty)
    for price in (None, 0, -1, True, 100.0):
        with pytest.raises(OrderError):
            limit("bad", Side.BUY, price, 1)
    with pytest.raises(OrderError):
        OrderRequest("bad", "x", Side.BUY, OrderType.MARKET, 1, 10000)
    with pytest.raises(OrderError):
        OrderRequest("bad", "x", "buy", OrderType.LIMIT, 1, 10000)
    with pytest.raises(OrderError):
        limit("", Side.BUY, 10000, 1)


def test_debug_checks_do_not_change_results():
    results = []
    for debug in (False, True):
        book = OrderBook(check_invariants=debug)
        results.append((
            book.submit(limit("A", Side.SELL, 10000, 3)),
            book.submit(market("B", Side.BUY, 2)),
            book.cancel("A"), book.orders(),
        ))
    assert results[0] == results[1]
