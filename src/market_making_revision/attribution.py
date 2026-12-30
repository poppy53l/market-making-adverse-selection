"""Signed counterfactual allocations, using the original 60-digit conventions."""
from dataclasses import dataclass
from decimal import Decimal, localcontext

from market_making.execution import ReservationValueExecution
from market_making.execution_analytical import (
    PRECISION, from_probabilities, number, probabilities,
)
from market_making.spread_grid import reservation_candidates


@dataclass(frozen=True)
class Attribution:
    fill: Decimal
    beta: Decimal | None
    mandatory: Decimal
    matched: Decimal
    selective: Decimal
    reverse_state: Decimal | None
    total: Decimal
    volume_first: Decimal
    selection_second: Decimal
    selection_first: Decimal | None
    volume_second: Decimal | None
    interaction: Decimal | None
    shapley_volume: Decimal | None
    shapley_selection: Decimal | None
    volume_first_ratio: Decimal | None
    selection_first_ratio: Decimal | None
    shapley_ratio: Decimal | None


def attribution(alpha, spread, movement, cost, p_u, p_i) -> Attribution:
    """A,B,C are unconditional states. D and reversed paths require fill > 0.

    Ratios are signed selection effects / total change, not probability shares.
    No epsilon replaces zero denominators. Decimal rounding is at 60 digits.
    """
    a, s, d, c, u, i = map(number, (alpha, spread, movement, cost, p_u, p_i))
    pred = from_probabilities(a, s, d, c, u, i)  # Original validation and moments.
    with localcontext() as ctx:
        ctx.prec = PRECISION
        net, f, beta = s-c, pred.fill, pred.beta
        A = net-a*d
        B, C = f*A, pred.per_arrival
        V1 = (f-1)*A
        S1 = -a*(1-a)*d*(i-u)
        total = V1+S1
        D = S2 = V2 = interaction = VS = SS = None
        if beta is not None:
            D = net-beta*d
            S2 = -(beta-a)*d
            V2 = (f-1)*D
            interaction = -(f-1)*(beta-a)*d
            VS, SS = (V1+V2)/2, (S1+S2)/2
        def ratio(value):
            return value/total if value is not None and total != 0 else None
        return Attribution(f,beta,A,B,C,D,total,V1,S1,S2,V2,interaction,VS,SS,
                           ratio(S1),ratio(S2),ratio(SS))


def reservation_attribution(alpha, spread, movement, cost, rate=20) -> Attribution:
    """Actual reservation regime, including informed abstention at equality."""
    model = ReservationValueExecution(rate)
    return attribution(alpha, spread, movement, cost,
                       *probabilities(model, spread, movement))


def reservation_closed_form(alpha, spread, movement, cost, p_u) -> dict:
    """Mathematical p_I=1 restriction; not a claim that spread < movement."""
    a,s,d,c,u = map(number, (alpha,spread,movement,cost,p_u))
    from_probabilities(a,s,d,c,u,1)
    with localcontext() as ctx:
        ctx.prec = PRECISION
        scale = (1-u)*(1-a)
        total = -scale*(s-c)
        return {"volume": -scale*(s-c-a*d), "selection": -scale*a*d,
                "total": total, "selection_ratio": a*d/(s-c) if total != 0 else None,
                "mandatory_break_even": (s-c)/d if d != 0 else None}


def reservation_optimum(alpha, movement, cost, rate=20) -> dict:
    """Unrestricted continuous candidates on s >= 0, not executable ticks.

    Reuses the frozen derivative-monotone bracket solver. For alpha < 1 the
    upper branch decreases after max(movement,cost+1/rate), so this bound is
    sufficient. Supports the original float solver's k*upper <= 700 range.
    Candidate values use Decimal; locations are approximate binary floats.
    """
    a,d,c,k = map(number, (alpha,movement,cost,rate))
    from_probabilities(a,0,d,c,1,1)
    model = ReservationValueExecution(k)
    k = number(model.k_u)
    with localcontext() as ctx:
        ctx.prec = PRECISION
        bound = max(d,c+1/k)
        result = reservation_candidates(a,d,c,k,lower=0,upper=bound)
        result["domain"] = "continuous half-spreads s >= 0"
        result["search_bound"] = bound
        result["jump"] = a*c if d > 0 else None  # No left domain at Delta=0.
        result["threshold_left_limit"] = (
            (1-a)*(-k*d).exp()*(d-c)-a*c if d > 0 else None)
        result["threshold_value"] = (1-a)*(-k*d).exp()*(d-c)
        result["flat_maximum_intervals"] = [[d,None]] if a == 1 else []
        result["method"] += "; analytical decreasing-tail bound"
        return result
