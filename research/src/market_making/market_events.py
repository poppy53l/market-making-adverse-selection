"""Staged market-input replay, without matching, accounting or a quoting strategy."""

from dataclasses import dataclass
from typing import Iterable

from market_making.config import MarketConfig
from market_making.price_process import SymmetricRandomWalk
from market_making.randomness import PrimitiveEvent, validate_tape
from market_making.traders import CustomerOrder, InformedTrader, UninformedTrader


@dataclass(frozen=True, slots=True)
class MarketObservation:
    """Only information available at quote time; history is supplied by the runner."""

    step: int
    mid_price: float


@dataclass(frozen=True, slots=True)
class RevealedStep:
    """Post-movement public record; trader identity remains hidden."""

    step: int
    mid_before: float
    mid_after: float
    customer_sign: int


def customer_order(event: PrimitiveEvent, informed_fraction: float) -> CustomerOrder:
    """Research-runner dispatch. Latent inputs must not enter strategy APIs."""
    # Reuse configuration validation rather than duplicate probability rules.
    MarketConfig(informed_fraction=informed_fraction)
    if event.selection_uniform < informed_fraction:
        return InformedTrader().decide(next_direction=event.movement_sign)
    return UninformedTrader().decide(private_direction=event.uninformed_sign)


class MarketReplay:
    """Enforce observe -> release order -> reveal, for one arrival at a time.

    The future runner must call release_order only after committing its quotes.
    No strategies, quotes, executions or inventory are implemented here.
    """

    def __init__(self, config: MarketConfig, events: Iterable[PrimitiveEvent]):
        self._config = config
        self._events = validate_tape(events)
        self._walk = SymmetricRandomWalk(config)
        self._step = 0
        self._phase = "observe"
        self._order: CustomerOrder | None = None

    def observe(self) -> MarketObservation:
        if self._phase != "observe":
            raise RuntimeError("finish the current step before observing again")
        if self._step == len(self._events):
            raise StopIteration("end of event tape")
        self._phase = "order"
        return MarketObservation(self._step, self._walk.current_price)

    def release_order(self) -> CustomerOrder:
        if self._phase != "order":
            raise RuntimeError("observe before releasing the order")
        self._order = customer_order(
            self._events[self._step], self._config.informed_fraction
        )
        self._phase = "reveal"
        return self._order

    def reveal(self) -> RevealedStep:
        if self._phase != "reveal":
            raise RuntimeError("release the order before revealing the price")
        assert self._order is not None
        before = self._walk.current_price
        after = self._walk.advance(self._events[self._step].movement_sign)
        record = RevealedStep(self._step, before, after, self._order.sign)
        self._step += 1
        self._phase = "observe"
        self._order = None
        return record
