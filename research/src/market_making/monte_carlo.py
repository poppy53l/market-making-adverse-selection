"""Independent vectorized realized baseline paths, not theoretical expectations."""

from typing import Iterable
from decimal import Decimal, localcontext
from math import isfinite, log

import numpy as np

from market_making.metrics import SimulationResult, path_summary
from market_making.randomness import PrimitiveEvent, validate_tape
from market_making.simulation_config import SimulationConfig
from market_making.execution import (
    MandatoryExecution, MatchedVolumeExecution, ReservationValueExecution, SmoothExecution,
)


def run_vectorized(config: SimulationConfig, events: Iterable[PrimitiveEvent],
                   *, detailed: bool = False, execution=None) -> SimulationResult:
    """No ledger, maker or book calls; derive arrays directly from primitive draws."""
    tape = validate_tape(events)
    horizon = len(tape)
    config.check_int64_capacity(horizon)
    mid, movement, spread, fee, _, initial_cash = config.units
    epsilon = np.fromiter((e.movement_sign for e in tape), dtype=np.int64, count=horizon)
    private = np.fromiter((e.uninformed_sign for e in tape), dtype=np.int64, count=horizon)
    informed = np.fromiter((e.selection_uniform < config.market.informed_fraction for e in tape),
                           dtype=bool, count=horizon)
    sign = np.where(informed, epsilon, private)
    # Independent probability classification: no execution-model method calls.
    if execution is None or isinstance(execution, MandatoryExecution):
        filled = np.ones(horizon, dtype=bool)
    elif isinstance(execution, MatchedVolumeExecution):
        if (Decimal(config.half_spread) != execution.spread
                or Decimal(str(config.market.movement)) != execution.movement):
            raise ValueError("matched-volume control requires recalibration")
        with localcontext() as context:
            context.prec = 60
            threshold = float(execution.probability.ln()) if execution.probability else -np.inf
        draws = np.fromiter((log(e.execution_uniform) if e.execution_uniform else -np.inf
                             for e in tape), dtype=float, count=horizon)
        filled = (draws < threshold) & (threshold != -np.inf)
    elif isinstance(execution, (ReservationValueExecution, SmoothExecution)):
        s = float(Decimal(config.half_spread))
        log_u = -execution.k_u * s
        if not isfinite(log_u):
            raise ValueError("execution exponent exceeds supported numerical range")
        if isinstance(execution, ReservationValueExecution):
            log_i = 0.0 if Decimal(str(config.market.movement)) > Decimal(config.half_spread) else -np.inf
        else:
            log_i = -execution.k_i * s
            if not isfinite(log_i):
                raise ValueError("execution exponent exceeds supported numerical range")
        # Standard-library log matches scalar boundary behavior; array decisions
        # and all realized cash/position calculations remain vectorized.
        log_uniform = np.fromiter((log(e.execution_uniform) if e.execution_uniform else -np.inf
                                   for e in tape), dtype=float, count=horizon)
        probabilities = np.where(informed, log_i, log_u)
        filled = (log_uniform < probabilities) & (probabilities != -np.inf)
    else:
        raise ValueError("unsupported execution model")
    executed_sign = sign * filled
    increments = epsilon * movement
    reference = np.concatenate(([mid], mid + np.cumsum(increments)))
    if np.any(reference <= 0) or np.any(reference[:-1] - spread <= 0):
        raise ValueError("nonpositive reference or bid; baseline path stopped")
    quoted_price = reference[:-1] + sign * spread
    execution_price = np.where(filled, quoted_price, 0)
    inventory = np.concatenate(([config.initial_inventory],
                                config.initial_inventory - np.cumsum(executed_sign)))
    cash = np.concatenate(([initial_cash],
                            initial_cash + np.cumsum(executed_sign * quoted_price - filled * fee)))
    wealth = cash + inventory * reference
    costs = filled.astype(np.int64) * fee
    spreads = filled.astype(np.int64) * spread
    adverse = -executed_sign * increments
    markout = executed_sign * (quoted_price - reference[1:]) - costs
    revaluation = inventory[:-1] * increments
    cumulative = np.cumsum(markout)
    drawdown = np.maximum.accumulate(wealth) - wealth
    if not np.array_equal(np.diff(wealth), revaluation + markout):
        raise RuntimeError("vectorized step wealth identity failed")
    if not np.array_equal(wealth[1:] - wealth[0], np.cumsum(spreads + adverse - costs + revaluation)):
        raise RuntimeError("vectorized cumulative decomposition failed")
    summary = path_summary(
        horizon=horizon, unit=config.accounting_unit, initial_wealth=int(wealth[0]),
        cash=int(cash[-1]), inventory=int(inventory[-1]), reference=int(reference[-1]),
        spread=int(spreads.sum()), adverse=int(adverse.sum()), cost=int(costs.sum()),
        markout=int(markout.sum()), revaluation=int(revaluation.sum()),
        buy_volume=int((executed_sign == -1).sum()), sell_volume=int((executed_sign == 1).sum()),
        max_inventory=int(np.abs(inventory).max()), max_drawdown=int(drawdown.max()),
        absolute_inventory_sum=int(np.abs(inventory[1:]).sum()),
        squared_inventory_sum=int((inventory[1:] ** 2).sum()),
    )
    trace = dict(reference=reference, cash=cash, inventory=inventory, wealth=wealth,
                 drawdown=drawdown, customer_sign=sign, execution_price=execution_price,
                 spread=spreads, adverse=adverse, cost=costs, markout=markout,
                 cumulative_markout=cumulative, revaluation=revaluation) if detailed else None
    if trace is not None and execution is not None:
        trace.update(filled=filled.astype(np.int64), executed_sign=executed_sign)
    research = {"informed_arrivals": int(informed.sum()),
                "informed_executions": int((informed & filled).sum())} if execution is not None else None
    return SimulationResult(summary, trace, research)
