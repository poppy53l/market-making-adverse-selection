"""Research calibration and high-precision counterfactual attribution."""

from decimal import Decimal, localcontext

from market_making.execution import MatchedVolumeExecution
from market_making.execution_analytical import (
    PRECISION, from_probabilities, number, probabilities,
)


def calibrate_control(model, alpha, spread, movement) -> MatchedVolumeExecution:
    u, i = probabilities(model, spread, movement)
    prediction = from_probabilities(alpha, spread, movement, 0, u, i)
    return MatchedVolumeExecution(prediction.fill, number(spread), number(movement))


def decomposition(alpha, spread, movement, cost, p_u, p_i) -> dict:
    """Unconditional formulas remain defined even at zero execution."""
    with localcontext() as context:
        context.prec = PRECISION
        a, s, d, c, u, i = map(number, (alpha, spread, movement, cost, p_u, p_i))
        C = from_probabilities(a, s, d, c, u, i)
        A = from_probabilities(a, s, d, c, 1, 1)
        B = from_probabilities(a, s, d, c, C.fill, C.fill)
        return {
            "A": A, "B": B, "C": C,
            "volume": (C.fill - 1) * A.per_arrival,
            "selection": -a * (1 - a) * d * (i - u),
            "total": C.per_arrival - A.per_arrival,
            "inventory_increment_law": (C.fill / 2, 1 - C.fill, C.fill / 2),
            "wealth_variance_difference_per_step": C.variance - B.variance,
        }


def paired_markout_variance(alpha, movement, left, right) -> Decimal:
    """left/right=(spread,cost,pU,pI), shared uniforms and market primitives."""
    with localcontext() as context:
        context.prec = PRECISION
        a, d = map(number, (alpha, movement))
        s1, c1, u1, i1 = map(number, left)
        s2, c2, u2, i2 = map(number, right)
        p = from_probabilities(a, s1, d, c1, u1, i1)
        q = from_probabilities(a, s2, d, c2, u2, i2)
        x, y = s1 - c1, s2 - c2
        product = (1-a)*min(u1, u2)*(x*y+d*d) + a*min(i1, i2)*(x-d)*(y-d)
        value = p.variance + q.variance - 2*(product-p.per_arrival*q.per_arrival)
        if value < 0 and abs(value) < Decimal("1e-55"):
            return Decimal(0)
        if value < 0:
            raise ArithmeticError("negative paired variance")
        return value
