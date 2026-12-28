"""Reproducible local matching benchmark and deterministic example artifacts."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from decimal import Decimal
import gc
import json
import os
from pathlib import Path
import platform
from statistics import median
from time import perf_counter
import tracemalloc

from market_making.order_book import OrderBook
from market_making.orders import OrderRequest, OrderType, Side


def request(name: str, side: Side, quantity: int, price: int | None = None,
            owner: str | None = None) -> OrderRequest:
    return OrderRequest(name, owner or name, side,
                        OrderType.MARKET if price is None else OrderType.LIMIT,
                        quantity, price)


def workload(count: int, levels: int) -> list[tuple]:
    """Fixed ten-operation blocks; generation is outside engine timing.

    Bid requests remain below ask requests. Cancellations/replacements precede
    aggressive flow, so their targets are active. One-unit marketable limits
    have sufficient liquidity and never introduce unintended resting crosses.
    """
    events = []
    for batch in range(count // 10):
        prefix = f"{batch}-"
        bid, ask = 9900 - batch % levels, 10100 + batch % levels
        events.extend([
            ("submit", request(prefix + "a", Side.BUY, 5, bid)),
            ("submit", request(prefix + "b", Side.SELL, 5, ask, "seller")),
            ("submit", request(prefix + "c", Side.BUY, 3, bid)),
            ("submit", request(prefix + "d", Side.SELL, 3, ask)),
            ("cancel", prefix + "a"),
            ("replace", prefix + "b", request(prefix + "b2", Side.SELL, 4, ask, "seller")),
            ("submit", request(prefix + "e", Side.BUY, 3)),
            ("submit", request(prefix + "f", Side.SELL, 2)),
            ("submit", request(prefix + "g", Side.BUY, 1, 12000)),
            ("submit", request(prefix + "h", Side.SELL, 1, 8000)),
        ])
    return events


def execute(events: list[tuple]) -> OrderBook:
    book = OrderBook()
    for operation, *arguments in events:
        if operation == "submit":
            book.submit(*arguments)
        elif operation == "cancel":
            book.cancel(*arguments)
        else:
            book.replace(*arguments)
    return book


def examples() -> dict:
    """Compute requested A–F cases and mirrored sell-aggressor cases."""
    outputs = {}
    for resting in Side:
        taking = Side.SELL if resting == Side.BUY else Side.BUY
        direction = 1 if resting == Side.SELL else -1
        cases = {
            "A_FIFO": ([(10000, 5), (10000, 3)], None, 6, False),
            "B_levels": ([(10000, 3), (10000 + direction, 4),
                          (10000 + 2 * direction, 5)], None, 8, False),
            "C_limit": ([(10000, 4), (10000 + 2 * direction, 6)],
                        10000 + direction, 8, False),
            "D_cancel": ([(10000, 4)], None, 4, True),
            "E_shortfall": ([(10000, 2)], None, 5, False),
            "F_improvement": ([(10000, 2)], 10000 + 10 * direction, 2, False),
        }
        for name, (resting_orders, price, quantity, cancel) in cases.items():
            book = OrderBook(check_invariants=True)
            for index, (level, size) in enumerate(resting_orders):
                book.submit(request(chr(65 + index), resting, size, level))
            if cancel:
                book.cancel("A")
            result = book.submit(request("incoming", taking, quantity, price))
            volume = sum(t.quantity for t in result.executions)
            notional_ticks = sum(t.quantity * t.price_ticks for t in result.executions)
            outputs[f"{taking.value}_{name}"] = {
                "executions": [asdict(t) for t in result.executions],
                "orders": [asdict(o) for o in book.orders()],
                "vwap_currency": (
                    str(Decimal(notional_ticks) / Decimal(volume) / Decimal(100))
                    if volume else None
                ),
            }
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sizes", nargs="+", type=int, default=[1000, 10000, 100000])
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--hardware", default="not supplied; see processor field")
    args = parser.parse_args()
    if args.repetitions < 2 or any(n <= 0 or n % 10 for n in args.sizes):
        parser.error("use at least two repetitions and positive sizes divisible by ten")
    measurements = []
    execute(workload(100, 10))  # Untimed interpreter warm-up, no tuning.
    for levels in (10, 1000):
        for count in args.sizes:
            start = perf_counter()
            events = workload(count, levels)
            generation_time = perf_counter() - start
            times = []
            for _ in range(args.repetitions):
                gc.collect()
                start = perf_counter()
                book = execute(events)
                times.append(perf_counter() - start)
                # Full audit outside timing; no automatic expensive checks inside.
                book.assert_invariants()
                del book
            gc.collect()
            tracemalloc.start()
            memory_book = execute(events)
            current, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            depth = memory_book.depth(Side.BUY) + memory_book.depth(Side.SELL)
            measurements.append({
                "operations": count, "offered_levels_per_side": levels,
                "generation_seconds": generation_time,
                "runtime_seconds": times, "median_seconds": median(times),
                "minimum_seconds": min(times), "maximum_seconds": max(times),
                "operations_per_second": count / median(times),
                "traced_current_bytes": current, "traced_peak_bytes": peak,
                "final_active_orders": sum(d.orders for d in depth),
                "final_active_levels": len(depth),
                "retained_order_records": len(memory_book.orders()),
            })
            del memory_book
    payload = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(), "os": platform.platform(),
        "processor": platform.processor(), "hardware_supplied": args.hardware,
        "logical_cpu_count": os.cpu_count(),
        "workload": "deterministic ten-operation blocks v1; no random seed required",
        "repetitions": args.repetitions, "automatic_invariants": False,
        "memory_note": "separate tracemalloc run; excludes prebuilt requests, not process RSS",
        "git_commit": None,
        "git_note": "local project not yet initialized as a Git repository",
        "measurements": measurements, "matching_examples": examples(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    for item in measurements:
        print(f"{item['operations']:>6} ops; offered levels={item['offered_levels_per_side']:>4}; "
              f"median={item['median_seconds']:.4f}s; "
              f"range=[{item['minimum_seconds']:.4f}, {item['maximum_seconds']:.4f}]s; "
              f"{item['operations_per_second']:.0f} ops/s; "
              f"peak traced={item['traced_peak_bytes'] / 2**20:.2f} MiB")
    print(f"Saved benchmarks and A–F matching examples to {args.output}")


if __name__ == "__main__":
    main()
