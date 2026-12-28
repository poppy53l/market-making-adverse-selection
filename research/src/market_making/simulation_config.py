"""Exact currency grid and integration-only configuration."""

from dataclasses import dataclass, field
from decimal import Decimal
from fractions import Fraction

from market_making.config import MarketConfig


def fraction(value: str | float | int | Decimal) -> Fraction:
    if isinstance(value, bool):
        raise ValueError("boolean is not a monetary amount")
    try:
        decimal = Decimal(str(value))
        if not decimal.is_finite():
            raise ValueError("money must be finite")
        return Fraction(decimal)
    except (ArithmeticError, TypeError) as error:
        raise ValueError("invalid monetary amount") from error


def to_units(value: str | float | int | Decimal, unit: str = "0.001") -> int:
    scale = fraction(unit)
    if scale <= 0:
        raise ValueError("accounting unit must be positive")
    result = fraction(value) / scale
    if result.denominator != 1:
        raise ValueError("amount is incompatible with accounting unit")
    return result.numerator


@dataclass(frozen=True, slots=True)
class SimulationConfig:
    market: MarketConfig = field(default_factory=MarketConfig)
    half_spread: str = "0.05"
    cost: str = "0.005"
    tick_size: str = "0.01"
    accounting_unit: str = "0.001"
    initial_cash: str = "0"
    initial_inventory: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.market, MarketConfig):
            raise ValueError("market must be MarketConfig")
        if type(self.initial_inventory) is not int:
            raise ValueError("initial inventory must be an integer")
        mid, movement, spread, cost, tick, _ = self.units
        if spread <= 0 or tick <= 0 or cost < 0:
            raise ValueError("positive spread/tick and nonnegative cost required")
        if mid - spread <= 0 or (mid - spread) % tick or (mid + spread) % tick:
            raise ValueError("initial quotes must be positive and on tick")
        if movement % tick:
            raise ValueError("movement must preserve the quote tick grid")

    @property
    def units(self) -> tuple[int, int, int, int, int, int]:
        return tuple(to_units(v, self.accounting_unit) for v in (
            self.market.initial_price, self.market.movement, self.half_spread,
            self.cost, self.tick_size, self.initial_cash,
        ))

    def observed_units(self, reference: float) -> int:
        """Remove only float representation noise from Phase 2's public price.

        The exact lattice is configured in advance. No economic tick rounding.
        """
        scaled = fraction(reference) / fraction(self.accounting_unit)
        nearest = round(scaled)
        error = abs(fraction(reference) - nearest * fraction(self.accounting_unit))
        if error > min(Fraction(1, 10**9), fraction(self.accounting_unit) / 1000):
            raise ValueError("observed reference is outside the configured currency lattice")
        return nearest

    def check_int64_capacity(self, horizon: int) -> None:
        mid, move, spread, cost, _, cash = self.units
        max_price = abs(mid) + horizon * move + spread
        # Conservative bound for cash, wealth, decomposition and squared inventory.
        bound = 10 * (abs(cash) + (abs(self.initial_inventory) + horizon + 1)
                      * (max_price + cost + 1)
                      + horizon * (abs(self.initial_inventory) + horizon + 1) ** 2)
        if bound >= 2**63:
            raise ValueError("requested path can exceed int64 capacity")
