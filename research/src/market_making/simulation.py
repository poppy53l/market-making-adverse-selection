"""Integrated baseline: real order matching, then exact execution accounting."""

from typing import Iterable
from decimal import Decimal

import numpy as np

from market_making.accounting import Ledger
from market_making.market_events import MarketReplay
from market_making.market_maker import FixedSpreadMarketMaker, QuoteObservation
from market_making.metrics import SimulationResult, path_summary
from market_making.order_book import OrderBook
from market_making.orders import OrderRequest, OrderType, Side
from market_making.randomness import PrimitiveEvent, validate_tape
from market_making.simulation_config import SimulationConfig
from market_making.execution import ExecutionModel


def run_event_driven(config: SimulationConfig, events: Iterable[PrimitiveEvent],
                     *, detailed: bool = False,
                     execution: ExecutionModel | None = None) -> SimulationResult:
    if execution is not None and not isinstance(execution, ExecutionModel):
        raise ValueError("execution must be an ExecutionModel")
    tape = validate_tape(events)
    config.check_int64_capacity(len(tape))
    mid, _, spread, cost, tick, cash = config.units
    market = MarketReplay(config.market, tape)
    book = OrderBook()
    maker = FixedSpreadMarketMaker(spread, tick)
    ledger = Ledger(mid, tick, cost, cash, config.initial_inventory)
    trace = {
        "reference": [mid], "cash": [cash], "inventory": [config.initial_inventory],
        "wealth": [ledger.wealth], "drawdown": [0],
        **{key: [] for key in ("customer_sign", "execution_price", "spread", "adverse",
                              "cost", "markout", "cumulative_markout", "revaluation")},
    } if detailed else None
    if trace is not None and execution is not None:
        trace["filled"] = []
        trace["executed_sign"] = []
    informed_arrivals = informed_executions = 0
    absolute_sum = squared_sum = 0
    for step in range(len(tape)):
        public = market.observe()
        observed_mid = config.observed_units(public.mid_price)
        if observed_mid != ledger.reference:
            raise RuntimeError("public reference and ledger disagree")
        # Commitment must succeed before the customer can be released.
        maker.commit(QuoteObservation(step, observed_mid), book)
        ledger.begin_step()
        customer = market.release_order()
        informed = tape[step].selection_uniform < config.market.informed_fraction
        informed_arrivals += int(informed)
        # Researcher-side willingness, using the spread actually committed.
        committed_spread = Decimal(book.best_ask - book.best_bid) * tick * Decimal(config.accounting_unit) / 2
        willing = execution is None or execution.willing(
            informed, committed_spread, config.market.movement, tape[step].execution_uniform
        )
        execution_price = 0  # Sentinel only; no-fill traces also carry an explicit mask.
        if willing:
            request = OrderRequest(f"customer:{step}", "customer",
                                   Side.BUY if customer.sign == 1 else Side.SELL,
                                   OrderType.MARKET, customer.quantity)
            result = book.submit(request)
            if result.order.filled != 1 or result.order.expired or len(result.executions) != 1:
                raise RuntimeError("willing one-unit customer did not execute")
            fill = result.executions[0]
            maker.on_execution(fill)
            ledger.process(fill)
            execution_price = fill.price_ticks * tick
            informed_executions += int(informed)
        revealed = market.reveal()
        record = ledger.mark_reference(config.observed_units(revealed.mid_after))
        absolute_sum += abs(ledger.inventory)
        squared_sum += ledger.inventory**2
        if trace is not None:
            for key, value in (
                ("reference", ledger.reference), ("cash", ledger.cash),
                ("inventory", ledger.inventory), ("wealth", ledger.wealth),
                ("drawdown", record.drawdown), ("customer_sign", customer.sign),
                ("execution_price", execution_price),
                ("spread", record.spread), ("adverse", record.adverse), ("cost", record.cost),
                ("markout", record.markout), ("cumulative_markout", record.cumulative_markout),
                ("revaluation", record.revaluation),
            ):
                trace[key].append(value)
            if execution is not None:
                trace["filled"].append(int(willing))
                trace["executed_sign"].append(customer.sign if willing else 0)
    maker.cancel_quotes(book)
    if book.best_bid is not None or book.best_ask is not None:
        raise RuntimeError("stale terminal quote")
    if maker.notified_volume != ledger.buy_volume + ledger.sell_volume:
        raise RuntimeError("execution notification volume mismatch")
    summary = path_summary(
        horizon=len(tape), unit=config.accounting_unit, initial_wealth=ledger.initial_wealth,
        cash=ledger.cash, inventory=ledger.inventory, reference=ledger.reference,
        spread=ledger.spread, adverse=ledger.adverse, cost=ledger.cost,
        markout=ledger.markout, revaluation=ledger.revaluation,
        buy_volume=ledger.buy_volume, sell_volume=ledger.sell_volume,
        max_inventory=ledger.max_inventory, max_drawdown=ledger.max_drawdown,
        absolute_inventory_sum=absolute_sum, squared_inventory_sum=squared_sum,
    )
    research = {"informed_arrivals": informed_arrivals,
                "informed_executions": informed_executions} if execution is not None else None
    return SimulationResult(summary, {k: np.array(v, dtype=np.int64) for k, v in trace.items()}
                            if trace is not None else None, research)
