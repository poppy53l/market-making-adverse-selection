"""Independent finite-path enumeration with rational or high-precision masses."""

from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product


def enumerate_optional(alpha, p_u, p_i, spread_units: int, movement_units: int,
                       cost_units: int, horizon: int) -> dict:
    """All primitive type/direction/sign/fill branches, integer realized accounting.

    All probabilities must be Fraction or all Decimal. Rational results are exact;
    Decimal results are numerical enumeration at 60 digits, not symbolic exactness.
    Currency output moments remain in accounting units and their squares.
    """
    probability_type = type(alpha)
    if probability_type not in (Fraction, Decimal) or any(type(p) is not probability_type for p in (p_u, p_i)):
        raise ValueError("use uniformly Fraction or Decimal probabilities")
    if not all(0 <= p <= 1 for p in (alpha, p_u, p_i)):
        raise ValueError("invalid probability")
    if type(horizon) is not int or not 1 <= horizon <= 3:
        raise ValueError("enumeration horizon must be 1..3")
    if any(type(x) is not int or x < 0 for x in (spread_units, movement_units, cost_units)):
        raise ValueError("nonnegative integer monetary inputs required")
    with localcontext() as context:
        context.prec = 60
        one = probability_type(1)
        branches = []
        for informed in (True, False):
            mass = alpha if informed else one - alpha
            willingness = p_i if informed else p_u
            for direction in (-1, 1):
                signs = (direction,) if informed else (-1, 1)
                for sign in signs:
                    for filled in (0, 1):
                        probability = mass / 2 / len(signs) * (willingness if filled else one - willingness)
                        if probability:
                            branches.append((probability, informed, direction, sign, filled))
        samples = []
        for path in product(branches, repeat=horizon):
            mass, cash, inventory, reference = one, 0, 0, 1000000
            volume = informed_count = marks = 0
            for probability, informed, direction, sign, filled in path:
                mass *= probability
                old_wealth, old_inventory = cash + inventory * reference, inventory
                next_reference = reference + direction * movement_units
                if filled:
                    price = reference + sign * spread_units
                    cash_flow = sign * price - cost_units
                    cash += cash_flow
                    inventory -= sign
                    mark = cash_flow - sign * next_reference
                    volume += 1
                    informed_count += int(informed)
                else:
                    mark = 0
                marks += mark
                wealth = cash + inventory * next_reference
                if wealth - old_wealth != old_inventory * (next_reference - reference) + mark:
                    raise RuntimeError("enumerated step accounting failed")
                reference = next_reference
            samples.append((mass, volume, informed_count, marks, inventory, wealth))
        mass_sum = sum(row[0] for row in samples)
        moments = {}
        for column, name in ((1, "volume"), (3, "markout"), (4, "inventory"), (5, "wealth")):
            mean = sum(row[0] * row[column] for row in samples)
            variance = sum(row[0] * (row[column] - mean) ** 2 for row in samples)
            moments[name] = {"mean": mean, "variance": variance}
        informed_mean = sum(row[0] * row[2] for row in samples)
        volume_mean = moments["volume"]["mean"]
        return {
            "arithmetic": "exact rational" if probability_type is Fraction else "60-digit numerical",
            "paths": len(samples), "probability_mass": mass_sum, "moments": moments,
            "fill": volume_mean / horizon, "informed_volume_mean": informed_mean,
            "beta": informed_mean / volume_mean if volume_mean else None,
            "per_arrival": moments["markout"]["mean"] / horizon,
            "per_execution": moments["markout"]["mean"] / volume_mean if volume_mean else None,
        }
