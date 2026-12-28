"""Exact execution-ledger examples, including quantity and no-fill paths."""

import pytest

from market_making.accounting import AccountingError, Ledger
from market_making.orders import Execution


def execution(sign=1, quantity=1, price=10005, trade_id="T1"):
    return Execution(trade_id, "quote", "customer", "customer" if sign == 1 else "maker",
                     "maker" if sign == 1 else "customer", price, quantity, 1)


def test_examples_a_b_c_and_mirrors():
    for sign in (1, -1):
        for initial_inventory in (0, 2 * sign):
            for direction in (1, -1):
                ledger = Ledger(100000, 10, 5, inventory=initial_inventory)
                initial = ledger.wealth
                ledger.begin_step()
                ledger.process(execution(sign, price=10000 + sign * 5))
                record = ledger.mark_reference(100000 + direction * 100)
                expected_mark = 45 - sign * direction * 100
                assert ledger.cash == sign * (100000 + sign * 50) - 5
                assert ledger.inventory == initial_inventory - sign
                assert record.markout == expected_mark
                assert record.revaluation == initial_inventory * direction * 100
                assert ledger.wealth - initial == expected_mark + record.revaluation
    ledger = Ledger(100000, 10, 5, inventory=2)
    ledger.begin_step()
    ledger.process(execution())
    record = ledger.mark_reference(100100)
    assert (ledger.cash, ledger.inventory, ledger.wealth) == (100045, 1, 200145)
    assert (record.markout, record.revaluation) == (-55, 200)


def test_round_trip_quantity_and_no_fill():
    for first in (-1, 1):
        ledger = Ledger(100000, 10, 5)
        for index, sign in enumerate((first, -first)):
            ledger.begin_step()
            ledger.process(execution(sign, quantity=3, price=10000 + sign * 5, trade_id=f"T{index}"))
            ledger.mark_reference(100000)
        assert ledger.inventory == 0
        assert (ledger.spread, ledger.cost, ledger.wealth) == (300, 30, 270)
    ledger = Ledger(100000, 10, 5, inventory=2)
    ledger.begin_step()
    record = ledger.mark_reference(100100)
    assert (record.markout, record.cost, record.spread, record.adverse) == (0, 0, 0, 0)
    assert record.revaluation == 200 and ledger.wealth == 200200


def test_duplicates_self_trade_and_stage_errors_do_not_book_cash():
    ledger = Ledger(100000, 10, 5)
    with pytest.raises(AccountingError):
        ledger.process(execution())
    ledger.begin_step()
    with pytest.raises(AccountingError):
        ledger.begin_step()
    with pytest.raises(AccountingError):
        ledger.process(Execution("self", "a", "b", "maker", "maker", 10000, 1, 1))
    assert ledger.cash == 0 and ledger.inventory == 0
    ledger.process(execution())
    cash, inventory = ledger.cash, ledger.inventory
    with pytest.raises(AccountingError):
        ledger.process(execution())
    assert (ledger.cash, ledger.inventory) == (cash, inventory)
    ledger.mark_reference(100100)
    with pytest.raises(AccountingError):
        ledger.mark_reference(100200)


def test_currency_drawdown_includes_initial_peak():
    ledger = Ledger(100000, 10, 5)
    ledger.begin_step()
    ledger.process(execution())
    record = ledger.mark_reference(100100)
    assert record.drawdown == 55 and ledger.max_drawdown == 55
    ledger.begin_step()
    ledger.mark_reference(100200)
    assert ledger.max_drawdown == 155
    ledger.begin_step()
    ledger.mark_reference(99900)
    assert ledger.wealth == 145 and ledger.max_drawdown == 155


def test_multiple_fills_use_once_only_pretrade_inventory():
    ledger = Ledger(100000, 10, 5, inventory=2)
    ledger.begin_step()
    ledger.process(execution(-1, quantity=3, price=9995, trade_id="buy"))
    ledger.process(execution(1, quantity=1, price=10005, trade_id="sell"))
    record = ledger.mark_reference(100100)
    assert (ledger.cash, ledger.inventory, ledger.wealth) == (-199820, 4, 200580)
    assert (record.spread, record.adverse, record.cost) == (200, 200, 20)
    assert record.markout == 380 and record.revaluation == 200
    assert (ledger.buy_volume, ledger.sell_volume) == (3, 1)
    # Negative initial wealth still has a well-defined currency drawdown.
    short = Ledger(100000, 10, 5, inventory=-1)
    short.begin_step()
    short.mark_reference(100100)
    assert short.max_drawdown == 100
