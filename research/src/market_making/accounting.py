"""Exact quantity-aware cash ledger, independent of quoting decisions."""

from dataclasses import dataclass

from market_making.orders import Execution


class AccountingError(ValueError):
    """Invalid financial event or failed accounting identity."""


@dataclass(frozen=True, slots=True)
class StepAccounting:
    cash: int
    inventory: int
    wealth: int
    spread: int
    adverse: int
    cost: int
    markout: int
    revaluation: int
    cumulative_markout: int
    drawdown: int


class Ledger:
    """Amounts are Python integer accounting units, not exchange ticks.

    begin_step -> process zero/many executions -> mark_reference.
    No cash/inventory changes occur on order submission.
    """

    def __init__(self, reference: int, tick_units: int, cost_units: int,
                 cash: int = 0, inventory: int = 0, participant: str = "maker"):
        if any(type(x) is not int for x in (reference, tick_units, cost_units, cash, inventory)):
            raise AccountingError("ledger values must be integer units")
        if reference <= 0 or tick_units <= 0 or cost_units < 0:
            raise AccountingError("invalid price/tick/cost")
        self.reference, self.tick_units, self.cost_units = reference, tick_units, cost_units
        self.cash, self.inventory, self.participant = cash, inventory, participant
        self.initial_wealth = cash + inventory * reference
        self.spread = self.adverse = self.cost = self.markout = self.revaluation = 0
        self.buy_volume = self.sell_volume = 0
        self.peak = self.initial_wealth
        self.max_drawdown = 0
        self.max_inventory = abs(inventory)
        self._seen: set[str] = set()
        self._open = False

    @property
    def wealth(self) -> int:
        return self.cash + self.inventory * self.reference

    def begin_step(self) -> None:
        if self._open:
            raise AccountingError("previous step is still open")
        self._old_wealth, self._old_inventory = self.wealth, self.inventory
        self._fills: list[tuple[int, int, int]] = []
        self._open = True

    def process(self, execution: Execution) -> None:
        if not self._open:
            raise AccountingError("begin step before executions")
        if execution.trade_id in self._seen:
            raise AccountingError("duplicate execution")
        buyer = execution.buyer == self.participant
        seller = execution.seller == self.participant
        if buyer == seller:
            raise AccountingError("maker must be on exactly one execution side")
        if (type(execution.quantity) is not int or execution.quantity <= 0
                or type(execution.price_ticks) is not int or execution.price_ticks <= 0):
            raise AccountingError("invalid execution quantity/price")
        quantity = execution.quantity
        position_change = quantity if buyer else -quantity
        price = execution.price_ticks * self.tick_units
        fee = quantity * self.cost_units
        self.cash -= position_change * price + fee
        self.inventory += position_change
        self.buy_volume += quantity if buyer else 0
        self.sell_volume += quantity if seller else 0
        self.max_inventory = max(self.max_inventory, abs(self.inventory))
        self._fills.append((position_change, price, fee))
        self._seen.add(execution.trade_id)

    def mark_reference(self, new_reference: int) -> StepAccounting:
        if not self._open or type(new_reference) is not int or new_reference <= 0:
            raise AccountingError("open step and positive integer reference required")
        change = new_reference - self.reference
        spread = sum(q * (self.reference - price) for q, price, _ in self._fills)
        adverse = sum(q * change for q, _, _ in self._fills)
        fee = sum(cost for _, _, cost in self._fills)
        # Markouts calculated directly from each execution, not as a residual.
        markout = sum(q * (new_reference - price) - cost for q, price, cost in self._fills)
        revaluation = self._old_inventory * change
        self.reference = new_reference
        if markout != spread + adverse - fee:
            raise AccountingError("trade markout decomposition failed")
        if self.wealth - self._old_wealth != revaluation + markout:
            raise AccountingError("step wealth identity failed")
        self.spread += spread
        self.adverse += adverse
        self.cost += fee
        self.markout += markout
        self.revaluation += revaluation
        if self.wealth - self.initial_wealth != self.spread + self.adverse - self.cost + self.revaluation:
            raise AccountingError("cumulative wealth decomposition failed")
        self.peak = max(self.peak, self.wealth)
        drawdown = self.peak - self.wealth
        self.max_drawdown = max(self.max_drawdown, drawdown)
        self._open = False
        return StepAccounting(self.cash, self.inventory, self.wealth, spread, adverse,
                              fee, markout, revaluation, self.markout, drawdown)
