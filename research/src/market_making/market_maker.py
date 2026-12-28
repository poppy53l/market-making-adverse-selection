"""Fixed quoting using public integer-valued observations only."""

from dataclasses import dataclass

from market_making.order_book import OrderBook
from market_making.orders import Execution, OrderRequest, OrderType, Side


@dataclass(frozen=True, slots=True)
class QuoteObservation:
    step: int
    reference_units: int


class FixedSpreadMarketMaker:
    """No market config, latent identity, RNG or event tape enters this object."""

    def __init__(self, spread_units: int, tick_units: int, participant: str = "maker"):
        if type(spread_units) is not int or type(tick_units) is not int:
            raise ValueError("spread and tick units must be integers")
        if spread_units <= 0 or tick_units <= 0 or not participant:
            raise ValueError("positive spread/tick and nonempty participant required")
        self.spread_units = spread_units
        self.tick_units = tick_units
        self.participant = participant
        self._outstanding: tuple[str, ...] = ()
        self._last_step = -1
        self.notified_volume = 0

    def quotes(self, observation: QuoteObservation) -> tuple[OrderRequest, OrderRequest]:
        mid = observation.reference_units
        bid, ask = mid - self.spread_units, mid + self.spread_units
        if type(mid) is not int or bid <= 0 or bid >= ask:
            raise ValueError("invalid reference or two-sided quotes")
        if bid % self.tick_units or ask % self.tick_units:
            raise ValueError("quotes are off tick")
        return tuple(
            OrderRequest(f"{self.participant}:{observation.step}:{side.value}",
                         self.participant, side, OrderType.LIMIT, 1, price // self.tick_units)
            for side, price in ((Side.BUY, bid), (Side.SELL, ask))
        )

    def commit(self, observation: QuoteObservation, book: OrderBook) -> None:
        if observation.step <= self._last_step:
            raise ValueError("quote steps must increase")
        quotes = self.quotes(observation)  # Validate both before modifying the book.
        self.cancel_quotes(book)
        # This baseline uses a dedicated maker/customer book. An unexpected
        # resting order could cross a new quote; reject instead of self-trading.
        if book.best_bid is not None or book.best_ask is not None:
            raise ValueError("baseline maker requires an empty book after cancellation")
        for request in quotes:
            result = book.submit(request)
            if result.executions:
                raise RuntimeError("maker quote unexpectedly executed during commitment")
        self._outstanding = tuple(request.order_id for request in quotes)
        self._last_step = observation.step

    def cancel_quotes(self, book: OrderBook) -> None:
        for order_id in self._outstanding:
            if book.order(order_id).remaining:
                book.cancel(order_id)
        self._outstanding = ()

    def on_execution(self, execution: Execution) -> None:
        if (execution.buyer == self.participant) == (execution.seller == self.participant):
            raise ValueError("execution must involve maker on exactly one side")
        self.notified_volume += execution.quantity
