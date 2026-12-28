"""Minimal trader decisions with explicit and unequal information inputs."""

from dataclasses import dataclass

from market_making.config import validate_sign


@dataclass(frozen=True, slots=True)
class CustomerOrder:
    """Public mandatory one-unit request, not an exchange order or fill."""

    sign: int
    quantity: int = 1

    def __post_init__(self) -> None:
        validate_sign(self.sign)
        if isinstance(self.quantity, bool) or self.quantity != 1:
            raise ValueError("baseline customer quantity must be one")
        if not isinstance(self.quantity, int):
            raise ValueError("quantity must be an integer")


class InformedTrader:
    """Receives only the permitted next direction, not a future price path."""

    def decide(self, *, next_direction: int) -> CustomerOrder:
        validate_sign(next_direction)
        return CustomerOrder(next_direction)


class UninformedTrader:
    """Receives an independent private direction draw, no future information."""

    def decide(self, *, private_direction: int) -> CustomerOrder:
        validate_sign(private_direction)
        return CustomerOrder(private_direction)
