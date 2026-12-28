"""High-precision theoretical predictions independent of execution decisions."""

from dataclasses import dataclass
from decimal import Decimal, localcontext

from market_making.execution import (
    MandatoryExecution, MatchedVolumeExecution, ReservationValueExecution, SmoothExecution,
)

PRECISION = 60


def number(value) -> Decimal:
    if isinstance(value, bool):
        raise ValueError("boolean is not a numerical parameter")
    try:
        result = Decimal(str(value))
    except ArithmeticError as error:
        raise ValueError("invalid number") from error
    if not result.is_finite():
        raise ValueError("finite parameter required")
    return result


def probabilities(model, spread, movement) -> tuple[Decimal, Decimal]:
    """Re-derive probabilities with Decimal exp; never calls log_probabilities."""
    s, d = number(spread), number(movement)
    if s < 0 or d < 0:
        raise ValueError("nonnegative spread and movement required")
    with localcontext() as context:
        context.prec = PRECISION
        if isinstance(model, MandatoryExecution):
            return Decimal(1), Decimal(1)
        if isinstance(model, MatchedVolumeExecution):
            if s != model.spread or d != model.movement:
                raise ValueError("matched-volume control requires recalibration")
            return model.probability, model.probability
        if isinstance(model, (ReservationValueExecution, SmoothExecution)):
            u = (-number(model.k_u) * s).exp()
            if u == 0:
                raise ValueError("positive uninformed probability exceeds Decimal exponent range")
            if isinstance(model, ReservationValueExecution):
                return u, Decimal(int(d > s))
            i = (-number(model.k_i) * s).exp()
            if i == 0:
                raise ValueError("positive informed probability exceeds Decimal exponent range")
            return u, i
        raise ValueError("unsupported execution model")


@dataclass(frozen=True)
class ExecutionPrediction:
    fill: Decimal
    beta: Decimal | None
    uplift: Decimal | None
    per_arrival: Decimal
    per_execution: Decimal | None
    second_moment: Decimal
    variance: Decimal
    informed_fill: Decimal
    uninformed_fill: Decimal


def from_probabilities(alpha, spread, movement, cost, p_u, p_i) -> ExecutionPrediction:
    alpha, s, d, c, u, i = map(number, (alpha, spread, movement, cost, p_u, p_i))
    if not 0 <= alpha <= 1 or not 0 <= u <= 1 or not 0 <= i <= 1:
        raise ValueError("probabilities must lie in [0,1]")
    if min(s, d, c) < 0:
        raise ValueError("spread/movement/cost must be nonnegative")
    with localcontext() as context:
        context.prec = PRECISION
        w_u, w_i = (1 - alpha) * u, alpha * i
        fill = u if u == i else w_u + w_i
        a = s - c
        mean = w_u * a + w_i * (a - d)
        beta = (alpha if u == i else w_i / fill) if fill else None
        conditional = a - beta * d if beta is not None else None
        second = w_u * (a * a + d * d) + w_i * (a - d) ** 2
        # Stable total variance, avoiding cancellation when probability is tiny.
        variance = w_u * d * d + w_u * (a - mean) ** 2 + w_i * (a - d - mean) ** 2 + (1 - fill) * mean**2
        return ExecutionPrediction(fill, beta, beta - alpha if beta is not None else None,
                                   mean, conditional, second, variance, w_i, w_u)


def predict(model, alpha, spread, movement, cost) -> ExecutionPrediction:
    return from_probabilities(alpha, spread, movement, cost,
                              *probabilities(model, spread, movement))


def selection_derivative(alpha, p_u, p_i, dp_u, dp_i) -> Decimal | None:
    a, u, i, du, di = map(number, (alpha, p_u, p_i, dp_u, dp_i))
    if not 0 <= a <= 1 or not 0 <= u <= 1 or not 0 <= i <= 1:
        raise ValueError("invalid probability")
    with localcontext() as context:
        context.prec = PRECISION
        fill = (1 - a) * u + a * i
        return a * (1 - a) * (di * u - i * du) / fill**2 if fill else None


def derivatives(model, alpha, spread, movement, cost) -> dict:
    if isinstance(model, MatchedVolumeExecution):
        raise ValueError("cell-calibrated control has no specified spread derivative")
    s, d, a = map(number, (spread, movement, alpha))
    u, i = probabilities(model, s, d)
    if isinstance(model, ReservationValueExecution) and s == d:
        raise ValueError("execution probabilities are not differentiable at threshold")
    with localcontext() as context:
        context.prec = PRECISION
        du = Decimal(0) if isinstance(model, MandatoryExecution) else -number(model.k_u) * u
        di = -number(model.k_i) * i if isinstance(model, SmoothExecution) else Decimal(0)
        prediction = from_probabilities(a, s, d, cost, u, i)
        bp = selection_derivative(a, u, i, du, di)
        fp = (1 - a) * du + a * di
        hp = 1 - d * bp if bp is not None else None
        gp = (1 - a) * (du * (s - number(cost)) + u) + a * (di * (s - d - number(cost)) + i)
        return {"fill_prime": fp, "beta_prime": bp, "per_execution_prime": hp,
                "per_arrival_prime": gp,
                "decomposed_prime": fp * prediction.per_execution + prediction.fill * hp if hp is not None else None}


def break_even_fraction(spread, movement, cost, p_u, p_i) -> dict:
    # Validate economic inputs without duplicating their validation rules.
    from_probabilities(0, spread, movement, cost, p_u, p_i)
    s, d, c, u, i = map(number, (spread, movement, cost, p_u, p_i))
    with localcontext() as context:
        context.prec = PRECISION
        A, B = u * (s - c), i * (s - d - c)
        denominator = A - B
        if denominator == 0:
            return {"root": None, "classification": "all_zero" if A == 0 else
                    ("all_positive" if A > 0 else "all_negative"),
                    "feasible": None, "root_has_volume": None}
        root = A / denominator
        feasible = 0 <= root <= 1
        return {"root": root, "classification": "positive_below_root" if denominator > 0 else "positive_above_root",
                "feasible": feasible,
                "root_has_volume": bool((1 - root) * u + root * i > 0) if feasible else None}


def horizon_moments(prediction: ExecutionPrediction, movement, horizon: int,
                    initial_inventory: int = 0) -> dict:
    if type(horizon) is not int or horizon < 0 or type(initial_inventory) is not int:
        raise ValueError("invalid horizon or initial inventory")
    d = number(movement)
    if d < 0:
        raise ValueError("movement must be nonnegative")
    with localcontext() as context:
        context.prec = PRECISION
        f, v = prediction.fill, prediction.variance
        return {
            "volume_mean": horizon * f, "volume_variance": horizon * f * (1 - f),
            "informed_volume_mean": horizon * prediction.informed_fill,
            "uninformed_volume_mean": horizon * prediction.uninformed_fill,
            "inventory_mean": Decimal(initial_inventory), "inventory_variance": horizon * f,
            "markout_mean": horizon * prediction.per_arrival, "markout_variance": horizon * v,
            "wealth_mean": horizon * prediction.per_arrival,
            "wealth_variance": horizon * v + d*d * (
                horizon * initial_inventory**2 + f * horizon * (horizon - 1) / 2),
        }
