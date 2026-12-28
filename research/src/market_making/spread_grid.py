"""Exhaustive feasible finite-grid analysis; never an unrestricted optimum claim."""

from decimal import Decimal, localcontext
from math import exp

from market_making.execution_analytical import PRECISION, horizon_moments, number, predict
from market_making.execution import ReservationValueExecution


def analyze_grid(model, alpha, movement, cost, spreads, *, reference="100",
                 tick_size="0.01", horizon=100, tie_tolerance="0") -> dict:
    values = sorted(set(map(number, spreads)))
    mid, tick, tolerance = map(number, (reference, tick_size, tie_tolerance))
    if not values or tick <= 0 or mid <= 0 or tolerance < 0:
        raise ValueError("nonempty domain, positive mid/tick and nonnegative tolerance required")
    rows = []
    with localcontext() as context:
        context.prec = PRECISION
        for s in values:
            bid, ask = (mid - s) / tick, (mid + s) / tick
            if s <= 0 or bid <= 0 or bid != bid.to_integral_value() or ask != ask.to_integral_value():
                raise ValueError("spread does not produce positive whole-tick two-sided quotes")
            prediction = predict(model, alpha, s, movement, cost)
            rows.append({"spread": s, "g": prediction.per_arrival, "h": prediction.per_execution,
                         "fill": prediction.fill, "beta": prediction.beta,
                         "risk": horizon_moments(prediction, movement, horizon)})

        def winners(field):
            eligible = [r for r in rows if r[field] is not None]
            if not eligible:
                return None
            maximum = max(r[field] for r in eligible)
            tied = [r for r in eligible if abs(r[field] - maximum) <= tolerance
                    and ((r[field] > 0) - (r[field] < 0))
                    == ((maximum > 0) - (maximum < 0))]
            return {"value": maximum, "spreads": [r["spread"] for r in tied],
                    "all_zero_volume": all(r["fill"] == 0 for r in tied),
                    "positive_profit": bool(maximum > 0)}

        zeros = [r["spread"] for r in rows if r["g"] == 0]
        near_zeros = [r["spread"] for r in rows if 0 < abs(r["g"]) <= tolerance]
        brackets = [(a["spread"], b["spread"]) for a, b in zip(rows, rows[1:])
                    if a["g"] * b["g"] < 0]
        discontinuities = [pair for pair in brackets
                           if isinstance(model, ReservationValueExecution)
                           and pair[0] < number(movement) <= pair[1]]
        return {"domain": "enumerated feasible grid only", "rows": rows,
                "tie_absolute_tolerance": tolerance,
                "per_arrival_optimum": winners("g"), "per_execution_optimum": winners("h"),
                "zero_ticks": zeros, "near_zero_ticks": near_zeros,
                "sign_change_brackets_not_roots": brackets,
                "threshold_sign_change_brackets": discontinuities}


def reservation_candidates(alpha, movement, cost, rate, lower=0, upper=.2) -> dict:
    """Bounded continuous candidates from derivative-monotone subintervals.

    Bisection only where a derivative sign crossing is bracketed. This is
    separate from the exhaustive executable-grid evaluator.
    """
    a, d, c, k, lo, hi = map(float, (alpha, movement, cost, rate, lower, upper))
    model = ReservationValueExecution(k)
    predict(model, a, lo, d, c)  # Validate economic inputs.
    if not lo < hi or not number(hi).is_finite() or k * hi > 700:
        raise ValueError("use finite ordered bounds and k*upper <= 700 for this float solver")
    candidates = {lo, hi}
    if lo <= d <= hi:
        candidates.add(d)
    stationary = c + 1 / k
    if a < 1 and max(lo, d) <= stationary <= hi:
        candidates.add(stationary)

    def lower_derivative(s):
        return (1 - a) * exp(-k * s) * (1 - k * (s - c)) + a

    end = min(hi, d)
    if lo < end:
        points = sorted({lo, end, *([c + 2 / k] if lo < c + 2 / k < end else [])})
        for left, right in zip(points, points[1:]):
            fl, fr = lower_derivative(left), lower_derivative(right)
            for x, value in ((left, fl), (right, fr)):
                if value == 0 and x < d:
                    candidates.add(x)
            if fl * fr < 0:
                for _ in range(80):
                    middle = (left + right) / 2
                    fm = lower_derivative(middle)
                    if fl * fm <= 0:
                        right = middle
                    else:
                        left, fl = middle, fm
                root = (left + right) / 2
                if root < d:
                    candidates.add(root)
    rows = [{"spread": s, "g": predict(model, a, str(s), d, c).per_arrival}
            for s in sorted(candidates)]
    best = max(row["g"] for row in rows)
    return {"domain": [lo, hi], "candidates": rows, "maximum": best,
            "maximizers": [r["spread"] for r in rows if r["g"] == best],
            "maximizers_note": "listed candidate points; flat intervals reported separately",
            "flat_maximum_intervals": [[max(lo, d), hi]] if a == 1 and hi >= d else [],
            "zero_volume_maximum": bool(a == 1 and hi >= d),
            "method": "piecewise analytical candidates; 80-step bracketed derivative bisection"}
