"""Deliberately slow independent list matcher, only for differential testing."""


class ReferenceBook:
    def __init__(self):
        self.rows = []
        self.trades = 0

    def submit(self, request):
        row = dict(
            id=request.order_id, owner=request.participant, side=request.side.value,
            kind=request.kind.value, price=request.price_ticks, quantity=request.quantity,
            remaining=request.quantity, filled=0, cancelled=0, expired=0,
            status="open", arrival=len(self.rows) + 1,
        )
        trades = []
        # Re-sort all eligible resting orders independently for each submission.
        eligible = [
            old for old in self.rows
            if old["remaining"] and old["side"] != row["side"]
            and (row["kind"] == "market"
                 or (row["side"] == "buy" and old["price"] <= row["price"])
                 or (row["side"] == "sell" and old["price"] >= row["price"]))
        ]
        eligible.sort(key=lambda old: (
            old["price"] if row["side"] == "buy" else -old["price"], old["arrival"]
        ))
        for old in eligible:
            if not row["remaining"]:
                break
            amount = min(old["remaining"], row["remaining"])
            self.trades += 1
            buyer, seller = (row["owner"], old["owner"]) if row["side"] == "buy" else (
                old["owner"], row["owner"]
            )
            trades.append((f"T{self.trades}", old["id"], row["id"], buyer, seller,
                           old["price"], amount, self.trades))
            for item in (old, row):
                item["remaining"] -= amount
                item["filled"] += amount
                item["status"] = "partially_filled" if item["remaining"] else "filled"
        if row["remaining"] and row["kind"] == "market":
            row["expired"] = row["remaining"]
            row["remaining"] = 0
            row["status"] = "expired"
        self.rows.append(row)
        return trades

    def cancel(self, order_id):
        row = next(r for r in self.rows if r["id"] == order_id)
        assert row["remaining"] > 0
        row["cancelled"] = row["remaining"]
        row["remaining"] = 0
        row["status"] = "cancelled"

    def replace(self, order_id, request):
        self.cancel(order_id)
        return self.submit(request)

    def depth(self, side):
        totals = {}
        for row in self.rows:
            if row["remaining"] and row["side"] == side:
                qty, count = totals.get(row["price"], (0, 0))
                totals[row["price"]] = (qty + row["remaining"], count + 1)
        return [(p, *totals[p]) for p in sorted(totals, reverse=side == "buy")]
