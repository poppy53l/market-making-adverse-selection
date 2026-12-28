"""Validated synthetic-market parameters; no strategy parameters or hidden state."""

from dataclasses import dataclass
from math import isfinite
from numbers import Real


def finite_real(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value):
        raise ValueError(f"{name} must be a finite real number")


def nonnegative_integer(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a nonnegative Python integer")


def validate_sign(sign: int) -> None:
    if isinstance(sign, bool) or not isinstance(sign, int) or sign not in (-1, 1):
        raise ValueError("direction must be an integer -1 or +1")


@dataclass(frozen=True, slots=True)
class MarketConfig:
    initial_price: float = 100.0
    movement: float = 0.1
    informed_fraction: float = 0.3

    def __post_init__(self) -> None:
        for name in ("initial_price", "movement", "informed_fraction"):
            finite_real(name, getattr(self, name))
        if self.initial_price <= 0:
            raise ValueError("initial_price must be positive")
        if self.movement < 0:
            raise ValueError("movement must be nonnegative")
        if not 0 <= self.informed_fraction <= 1:
            raise ValueError("informed_fraction must be in [0, 1]")
