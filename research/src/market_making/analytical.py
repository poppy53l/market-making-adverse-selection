"""Closed-form predictions and a separate exact finite-outcome calculation.

All monetary inputs use the same currency per unit. These functions model
mandatory one-unit execution, not inventory wealth distributions.
"""

from dataclasses import dataclass
from math import fsum, isfinite


def _nonnegative(name: str, value: float) -> None:
    if isinstance(value, bool) or not isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and nonnegative")


@dataclass(frozen=True)
class Baseline:
    """Parameters for independent, mandatory-execution baseline steps."""

    half_spread: float
    informed_fraction: float
    movement: float
    cost: float = 0.0

    def __post_init__(self) -> None:
        for name in ("half_spread", "informed_fraction", "movement", "cost"):
            _nonnegative(name, getattr(self, name))
        if self.informed_fraction > 1:
            raise ValueError("informed_fraction must be at most one")


@dataclass(frozen=True)
class Moments:
    mean: float
    variance: float


@dataclass(frozen=True)
class Outcome:
    informed: bool
    movement_sign: int
    customer_sign: int
    probability: float
    markout: float


def baseline_moments(model: Baseline) -> Moments:
    """Closed-form per-trade moments; never calls outcome enumeration."""
    alpha = model.informed_fraction
    return Moments(
        model.half_spread - alpha * model.movement - model.cost,
        model.movement**2 * (1 - alpha**2),
    )


def conditional_mean(model: Baseline, *, informed: bool) -> float:
    """Type-conditional prediction, including types of zero arrival mass."""
    if not isinstance(informed, bool):
        raise ValueError("informed must be a boolean")
    return model.half_spread - model.cost - (model.movement if informed else 0)


def break_even_fraction(model: Baseline) -> float:
    """Unclipped algebraic root, possibly outside [0, 1].

    No unique fraction threshold exists when movement is zero.
    """
    if model.movement == 0:
        raise ValueError("zero movement has no unique break-even fraction")
    return (model.half_spread - model.cost) / model.movement


def break_even_half_spread(model: Baseline) -> float:
    return model.informed_fraction * model.movement + model.cost


def cumulative_markout_moments(model: Baseline, horizon: int) -> Moments:
    """Moments of the sum of IID trade markouts, not inventory P&L."""
    if isinstance(horizon, bool) or not isinstance(horizon, int) or horizon < 0:
        raise ValueError("horizon must be a nonnegative integer")
    step = baseline_moments(model)
    return Moments(horizon * step.mean, horizon * step.variance)


def enumerate_outcomes(model: Baseline) -> tuple[Outcome, ...]:
    """Enumerate six primitive outcomes independently of closed-form moments.

    Markouts are calculated from cash and the post-trade inventory value,
    using a zero reference origin (translation does not affect markout).
    Zero-probability rows are retained to expose boundary cases.
    """
    rows = []
    for informed in (True, False):
        mass = model.informed_fraction if informed else 1 - model.informed_fraction
        for direction in (-1, 1):
            signs = (direction,) if informed else (-1, 1)
            for customer_sign in signs:
                probability = mass * 0.5 / len(signs)
                execution_price = customer_sign * model.half_spread
                cash_change = customer_sign * execution_price - model.cost
                inventory_change = -customer_sign
                next_reference = direction * model.movement
                markout = cash_change + inventory_change * next_reference
                rows.append(
                    Outcome(informed, direction, customer_sign, probability, markout)
                )
    return tuple(rows)


def enumerated_moments(model: Baseline) -> Moments:
    """Probability-weighted moments; never calls the closed-form formulas."""
    rows = enumerate_outcomes(model)
    mean = fsum(row.probability * row.markout for row in rows)
    variance = fsum(row.probability * (row.markout - mean) ** 2 for row in rows)
    return Moments(mean, variance)
