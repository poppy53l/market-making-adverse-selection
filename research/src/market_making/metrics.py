"""Currency-unit path metrics and replication-level risk summaries."""

from math import sqrt
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SimulationResult:
    summary: dict
    trace: dict[str, np.ndarray] | None
    research: dict | None = None


def path_summary(
    *, horizon: int, unit: str, initial_wealth: int, cash: int, inventory: int,
    reference: int, spread: int, adverse: int, cost: int, markout: int,
    revaluation: int, buy_volume: int, sell_volume: int, max_inventory: int,
    max_drawdown: int, absolute_inventory_sum: int, squared_inventory_sum: int,
) -> dict:
    wealth = cash + inventory * reference
    return {
        "horizon": horizon, "accounting_unit": unit,
        "terminal_cash": cash, "terminal_inventory": inventory,
        "terminal_reference": reference,
        "terminal_inventory_value": inventory * reference,
        "terminal_wealth": wealth, "pnl": wealth - initial_wealth,
        "spread": spread, "adverse": adverse, "cost": cost,
        "markout": markout, "revaluation": revaluation,
        "buy_volume": buy_volume, "sell_volume": sell_volume,
        "volume": buy_volume + sell_volume,
        "max_absolute_inventory": max_inventory, "max_drawdown": max_drawdown,
        "time_mean_absolute_inventory": absolute_inventory_sum / horizon if horizon else 0.0,
        "time_rms_inventory": sqrt(squared_inventory_sum / horizon) if horizon else 0.0,
    }


def replication_risk(pnl: np.ndarray, inventory: np.ndarray) -> dict:
    """Input P&L in currency; inventory units. No annualization or return ratio."""
    pnl, inventory = np.asarray(pnl), np.asarray(inventory)
    if pnl.ndim != 1 or len(pnl) < 2 or pnl.shape != inventory.shape:
        raise ValueError("need matching replication vectors with at least two observations")
    values, counts = np.unique(inventory, return_counts=True)
    return {
        "mean_terminal_pnl": float(pnl.mean()),
        "sd_terminal_pnl": float(pnl.std(ddof=1)),
        "probability_terminal_loss": float((pnl < 0).mean()),
        "mean_terminal_inventory": float(inventory.mean()),
        "mean_absolute_terminal_inventory": float(np.abs(inventory).mean()),
        "rms_terminal_inventory": float(np.sqrt(np.mean(inventory.astype(float) ** 2))),
        "terminal_inventory_distribution": {str(v): int(n) for v, n in zip(values, counts)},
    }
