"""Additive reference prices using exact integer displacement and float currency."""

from math import isfinite
from typing import Iterable

from market_making.config import MarketConfig, validate_sign


class SymmetricRandomWalk:
    """Consumes externally generated signs; contains no random generator.

    A Python integer tracks displacement. Prices are reconstructed from the
    origin, avoiding accumulation of repeated floating-point additions.
    """

    def __init__(self, config: MarketConfig):
        self._initial = config.initial_price
        self._movement = config.movement
        self._displacement = 0

    @property
    def current_price(self) -> float:
        return float(self._initial + self._movement * self._displacement)

    def advance(self, direction: int) -> float:
        validate_sign(direction)
        displacement = self._displacement + direction
        price = self._initial + self._movement * displacement
        if not isfinite(price):
            raise ValueError("price overflow; reduce movement or horizon")
        self._displacement = displacement
        return float(price)


def price_path(config: MarketConfig, directions: Iterable[int]) -> tuple[float, ...]:
    """Include the initial reference; zero steps therefore returns one price."""
    walk = SymmetricRandomWalk(config)
    return (walk.current_price, *(walk.advance(sign) for sign in directions))
