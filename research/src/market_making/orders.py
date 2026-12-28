"""Exchange-only requests, immutable snapshots, and exact tick conversion."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from enum import StrEnum
from fractions import Fraction


class OrderError(ValueError):
    """Rejected request; the book has not been changed."""


class Side(StrEnum):
    BUY = "buy"
    SELL = "sell"


class OrderType(StrEnum):
    LIMIT = "limit"
    MARKET = "market"


class Status(StrEnum):
    OPEN = "open"
    PARTIAL = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


def positive_integer(value: int, name: str) -> None:
    if type(value) is not int or value <= 0:
        raise OrderError(f"{name} must be a positive Python integer")


def identifier(value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise OrderError("identifiers must be nonempty strings")


def _decimal(value: Decimal | str | int | float) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (Decimal, str, int, float)):
        raise OrderError("price must be a decimal-compatible number")
    try:
        result = Decimal(str(value))
    except InvalidOperation as error:
        raise OrderError("invalid decimal price") from error
    if not result.is_finite() or result <= 0:
        raise OrderError("price and tick size must be finite and positive")
    return result


def price_to_ticks(
    price: Decimal | str | int | float,
    tick_size: Decimal | str | int | float = "0.01",
) -> int:
    """Reject off-tick prices; decimal text interpretation, no tolerance/rounding."""
    ratio = Fraction(_decimal(price)) / Fraction(_decimal(tick_size))
    if ratio.denominator != 1:
        raise OrderError("price is off tick")
    return ratio.numerator


def ticks_to_price(
    ticks: int, tick_size: Decimal | str | int | float = "0.01"
) -> Decimal:
    """Return exact decimal currency, without the caller's precision rounding."""
    positive_integer(ticks, "ticks")
    tick = _decimal(tick_size)
    with localcontext() as context:
        context.prec = len(str(ticks)) + len(tick.as_tuple().digits) + 2
        return Decimal(ticks) * tick


@dataclass(frozen=True, slots=True)
class OrderRequest:
    order_id: str
    participant: str
    side: Side
    kind: OrderType
    quantity: int
    price_ticks: int | None = None

    def __post_init__(self) -> None:
        identifier(self.order_id)
        identifier(self.participant)
        if not isinstance(self.side, Side) or not isinstance(self.kind, OrderType):
            raise OrderError("side and kind must use their enum types")
        positive_integer(self.quantity, "quantity")
        if self.kind == OrderType.LIMIT:
            positive_integer(self.price_ticks, "price_ticks")
        elif self.price_ticks is not None:
            raise OrderError("market orders cannot specify a limit price")


@dataclass(frozen=True, slots=True)
class Order:
    request: OrderRequest
    arrival_sequence: int
    remaining: int
    filled: int = 0
    cancelled: int = 0
    expired: int = 0
    status: Status = Status.OPEN


@dataclass(frozen=True, slots=True)
class Execution:
    trade_id: str
    resting_order_id: str
    aggressive_order_id: str
    buyer: str
    seller: str
    price_ticks: int
    quantity: int
    sequence: int


@dataclass(frozen=True, slots=True)
class Submission:
    order: Order
    executions: tuple[Execution, ...]


@dataclass(frozen=True, slots=True)
class DepthLevel:
    price_ticks: int
    quantity: int
    orders: int
