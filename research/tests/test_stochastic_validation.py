"""Fixed seeds and prespecified family-wise probability bounds, not seed search."""

import pytest

from market_making.analytical import Baseline, enumerate_outcomes
from market_making.validate_primitives import validate_distribution


@pytest.mark.parametrize("alpha", [0, 0.3, 1])
def test_exact_direction_identities(alpha):
    rows = enumerate_outcomes(Baseline(0.05, alpha, 0.1))
    assert sum(r.probability * r.customer_sign * r.movement_sign for r in rows) == pytest.approx(alpha)
    assert sum(r.probability for r in rows if r.customer_sign == r.movement_sign) == pytest.approx((1 + alpha) / 2)
    assert sum(r.probability for r in rows if r.customer_sign != r.movement_sign) == pytest.approx((1 - alpha) / 2)


@pytest.mark.parametrize("replication", [0, 1])
def test_distribution_diagnostic(replication):
    result = validate_distribution(horizon=20_000, replication=replication)
    assert all(c["passed"] for c in result["bernoulli_checks"].values()), result
    assert result["price_increment_checks"]["passed"], result
    assert result["informed_always_matches"]
    # These are deterministic transformations of the tested match indicator.
    match = result["bernoulli_checks"]["direction_match"]["observed"]
    assert result["mean_customer_times_direction"] == pytest.approx(2 * match - 1)
    assert result["direction_mismatch_probability"] == pytest.approx(1 - match)
