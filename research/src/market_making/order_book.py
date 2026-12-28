"""Deterministic price-time book; no market-model imports or financial formulas."""

from bisect import bisect_left, insort
from collections import OrderedDict
from dataclasses import replace

from market_making.orders import (
    DepthLevel, Execution, Order, OrderError, OrderRequest, OrderType,
    Side, Status, Submission, identifier,
)


class OrderBook:
    """Sorted price arrays + FIFO levels + immutable order history.

    Single-threaded. IDs are unique across the lifetime of this book.
    Expensive full invariants are optional; request validation is always active.
    """

    def __init__(self, *, check_invariants: bool = False):
        self._prices: dict[Side, list[int]] = {Side.BUY: [], Side.SELL: []}
        self._levels: dict[Side, dict[int, OrderedDict[str, None]]] = {
            Side.BUY: {}, Side.SELL: {}
        }
        self._history: dict[str, Order] = {}
        self._arrival = 0
        self._trade = 0
        self._debug = check_invariants

    @property
    def best_bid(self) -> int | None:
        return self._prices[Side.BUY][-1] if self._prices[Side.BUY] else None

    @property
    def best_ask(self) -> int | None:
        return self._prices[Side.SELL][0] if self._prices[Side.SELL] else None

    @property
    def spread_ticks(self) -> int | None:
        if self.best_bid is None or self.best_ask is None:
            return None
        return self.best_ask - self.best_bid

    def order(self, order_id: str) -> Order:
        identifier(order_id)
        if order_id not in self._history:
            raise OrderError("unknown order id")
        return self._history[order_id]

    def orders(self) -> tuple[Order, ...]:
        """Historical snapshots in acceptance order, including terminal orders."""
        return tuple(self._history.values())

    def depth(self, side: Side) -> tuple[DepthLevel, ...]:
        if not isinstance(side, Side):
            raise OrderError("side must be a Side")
        prices = self._prices[side]
        ordered = reversed(prices) if side == Side.BUY else iter(prices)
        return tuple(
            DepthLevel(p, sum(self._history[i].remaining for i in self._levels[side][p]),
                       len(self._levels[side][p]))
            for p in ordered
        )

    def _validate_new(self, request: OrderRequest) -> None:
        if not isinstance(request, OrderRequest):
            raise OrderError("expected an OrderRequest")
        request.__post_init__()
        if request.order_id in self._history:
            raise OrderError("order id has already been used")

    def _remove(self, order: Order) -> None:
        request = order.request
        side, price = request.side, request.price_ticks
        level = self._levels[side][price]
        del level[request.order_id]
        if not level:
            del self._levels[side][price]
            prices = self._prices[side]
            prices.pop(bisect_left(prices, price))

    def _rest(self, order: Order) -> None:
        request = order.request
        side, price = request.side, request.price_ticks
        if price not in self._levels[side]:
            insort(self._prices[side], price)
            self._levels[side][price] = OrderedDict()
        self._levels[side][price][request.order_id] = None

    def submit(self, request: OrderRequest) -> Submission:
        self._validate_new(request)
        self._arrival += 1
        incoming = Order(request, self._arrival, request.quantity)
        opposite = Side.SELL if request.side == Side.BUY else Side.BUY
        executions = []
        while incoming.remaining and self._prices[opposite]:
            price = self.best_ask if request.side == Side.BUY else self.best_bid
            if request.kind == OrderType.LIMIT:
                if request.side == Side.BUY and price > request.price_ticks:
                    break
                if request.side == Side.SELL and price < request.price_ticks:
                    break
            resting_id = next(iter(self._levels[opposite][price]))
            resting = self._history[resting_id]
            quantity = min(incoming.remaining, resting.remaining)
            self._trade += 1
            buyer = request.participant if request.side == Side.BUY else resting.request.participant
            seller = resting.request.participant if request.side == Side.BUY else request.participant
            executions.append(Execution(
                f"T{self._trade}", resting_id, request.order_id,
                buyer, seller, price, quantity, self._trade,
            ))
            incoming = self._fill(incoming, quantity)
            updated = self._fill(resting, quantity)
            self._history[resting_id] = updated
            if not updated.remaining:
                self._remove(resting)
        if incoming.remaining:
            if request.kind == OrderType.MARKET:
                incoming = replace(incoming, expired=incoming.remaining, remaining=0,
                                   status=Status.EXPIRED)
            else:
                self._rest(incoming)
        self._history[request.order_id] = incoming
        self._check()
        return Submission(incoming, tuple(executions))

    @staticmethod
    def _fill(order: Order, quantity: int) -> Order:
        remaining = order.remaining - quantity
        return replace(order, remaining=remaining, filled=order.filled + quantity,
                       status=Status.PARTIAL if remaining else Status.FILLED)

    def _active(self, order_id: str) -> Order:
        order = self.order(order_id)
        if not order.remaining:
            raise OrderError("order is not active")
        return order

    def cancel(self, order_id: str) -> Order:
        order = self._active(order_id)
        self._remove(order)
        updated = replace(order, cancelled=order.remaining, remaining=0,
                          status=Status.CANCELLED)
        self._history[order_id] = updated
        self._check()
        return updated

    def replace(self, order_id: str, replacement: OrderRequest) -> Submission:
        """Cancel-and-new, always losing priority; validate before cancelling.

        Replacement quantity is the new outstanding quantity, not original total.
        Owner/side cannot change; replacement must be a limit order with a new ID.
        """
        old = self._active(order_id)
        self._validate_new(replacement)
        if (replacement.kind != OrderType.LIMIT
                or replacement.side != old.request.side
                or replacement.participant != old.request.participant):
            raise OrderError("replacement must retain owner and side and be a limit")
        self.cancel(order_id)
        return self.submit(replacement)

    def _check(self) -> None:
        if self._debug:
            self.assert_invariants()

    def assert_invariants(self) -> None:
        """O(N + L) structural/lifecycle audit; priority also tested differentially."""
        active = set()
        for side in Side:
            prices = self._prices[side]
            assert all(a < b for a, b in zip(prices, prices[1:]))
            assert set(prices) == set(self._levels[side])
            for price, level in self._levels[side].items():
                assert level
                previous = 0
                for order_id in level:
                    assert order_id not in active
                    active.add(order_id)
                    order = self._history[order_id]
                    assert order.remaining > 0
                    assert order.request.kind == OrderType.LIMIT
                    assert order.request.side == side and order.request.price_ticks == price
                    assert order.arrival_sequence > previous
                    previous = order.arrival_sequence
        assert self.best_bid is None or self.best_ask is None or self.best_bid < self.best_ask
        arrivals = set()
        for order_id, order in self._history.items():
            assert order.request.order_id == order_id
            assert order.arrival_sequence not in arrivals
            arrivals.add(order.arrival_sequence)
            assert min(order.remaining, order.filled, order.cancelled, order.expired) >= 0
            assert order.request.quantity == (
                order.remaining + order.filled + order.cancelled + order.expired
            )
            assert (order_id in active) == (order.remaining > 0)
            if order.status == Status.OPEN:
                assert order.remaining == order.request.quantity and not order.filled
            elif order.status == Status.PARTIAL:
                assert order.remaining and order.filled
            elif order.status == Status.FILLED:
                assert order.filled == order.request.quantity
            elif order.status == Status.CANCELLED:
                assert order.cancelled > 0 and order.remaining == 0
            elif order.status == Status.EXPIRED:
                assert order.expired > 0 and order.remaining == 0
                assert order.request.kind == OrderType.MARKET
