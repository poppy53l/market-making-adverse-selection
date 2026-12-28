"""Independent randomized reference comparisons; preserve failing prefixes."""

from dataclasses import asdict, astuple
import json
from random import Random

import pytest

from reference_book import ReferenceBook
from market_making.order_book import OrderBook
from market_making.orders import OrderRequest, OrderType, Side


def normalize(book):
    return [
        dict(id=o.request.order_id, owner=o.request.participant, side=o.request.side.value,
             kind=o.request.kind.value, price=o.request.price_ticks,
             quantity=o.request.quantity, remaining=o.remaining, filled=o.filled,
             cancelled=o.cancelled, expired=o.expired, status=o.status.value,
             arrival=o.arrival_sequence)
        for o in book.orders()
    ]


@pytest.mark.parametrize("seed", [20261220, 20261221, 20261222])
def test_differential_randomized_sequences(seed, tmp_path):
    rng = Random(seed)  # Test-local; does not touch market primitive streams.
    book = OrderBook(check_invariants=True)
    reference = ReferenceBook()
    events = []
    totals = {"submit": 0, "cancel": 0, "replace": 0, "trades": 0}
    try:
        for step in range(1000):
            active = [r for r in reference.rows if r["remaining"]]
            choice = rng.random()
            if active and choice < 0.18:
                old = rng.choice(active)
                events.append({"operation": "cancel", "id": old["id"]})
                book.cancel(old["id"])
                reference.cancel(old["id"])
                totals["cancel"] += 1
            else:
                replacing = bool(active and choice < 0.36)
                old = rng.choice(active) if replacing else None
                side = Side(old["side"]) if replacing else rng.choice(list(Side))
                owner = old["owner"] if replacing else f"p{rng.randrange(4)}"
                kind = OrderType.LIMIT if replacing or rng.random() < 0.75 else OrderType.MARKET
                request = OrderRequest(
                    f"o{step}", owner, side, kind, rng.randint(1, 12),
                    rng.randint(9995, 10005) if kind == OrderType.LIMIT else None,
                )
                events.append({"operation": "replace" if replacing else "submit",
                               "old": old["id"] if replacing else None,
                               "request": asdict(request)})
                if replacing:
                    actual = book.replace(old["id"], request)
                    expected = reference.replace(old["id"], request)
                    totals["replace"] += 1
                else:
                    actual = book.submit(request)
                    expected = reference.submit(request)
                    totals["submit"] += 1
                assert [astuple(t) for t in actual.executions] == expected
                totals["trades"] += len(expected)
            assert normalize(book) == reference.rows
            for side in Side:
                depth = reference.depth(side.value)
                assert [astuple(level) for level in book.depth(side)] == depth
                best = book.best_bid if side == Side.BUY else book.best_ask
                assert best == (depth[0][0] if depth else None)
            book.assert_invariants()
        assert all(value > 0 for value in totals.values())
        # Replay the preserved requests without consuming any random state.
        replay = OrderBook()
        for event in events:
            if event["operation"] == "cancel":
                replay.cancel(event["id"])
            else:
                data = dict(event["request"])
                data["side"], data["kind"] = Side(data["side"]), OrderType(data["kind"])
                request = OrderRequest(**data)
                if event["operation"] == "replace":
                    replay.replace(event["old"], request)
                else:
                    replay.submit(request)
        assert replay.orders() == book.orders()
    except Exception:
        artifact = tmp_path / f"failing-sequence-{seed}.json"
        artifact.write_text(json.dumps(events, indent=2), encoding="utf-8")
        print(f"Failing event prefix saved to {artifact}")
        raise
