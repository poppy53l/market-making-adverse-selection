"""Customer willingness, sampled once using the existing execution uniform."""

from dataclasses import dataclass
from decimal import Decimal, localcontext
from math import isfinite, log


def nonnegative(value: float, name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be finite and nonnegative")
    try:
        result = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"invalid {name}") from error
    if not isfinite(result) or result < 0:
        raise ValueError(f"{name} must be finite and nonnegative")
    return result


def log_decay(rate: float, spread: float) -> float:
    value = -rate * float(spread)
    if not isfinite(value):
        raise ValueError("execution exponent exceeds supported numerical range")
    return value


def threshold_active(spread: float, movement: float) -> bool:
    return Decimal(str(movement)) > Decimal(str(spread))


class ExecutionModel:
    """Interface only; researcher-side, never passed to the maker."""

    def log_probabilities(self, spread: float, movement: float) -> tuple[float, float]:
        raise NotImplementedError

    def willing(self, informed: bool, spread: float, movement: float, uniform: float) -> bool:
        if not isinstance(informed, bool) or not 0 <= uniform < 1:
            raise ValueError("boolean type and uniform in [0,1) required")
        u, i = self.log_probabilities(spread, movement)
        log_probability = i if informed else u
        if log_probability == float("-inf"):
            return False  # Structural zero, not numerical underflow.
        return uniform == 0 or log(uniform) < log_probability


@dataclass(frozen=True)
class MandatoryExecution(ExecutionModel):
    def log_probabilities(self, spread: float, movement: float) -> tuple[float, float]:
        nonnegative(spread, "spread")
        nonnegative(movement, "movement")
        return 0.0, 0.0


@dataclass(frozen=True)
class ReservationValueExecution(ExecutionModel):
    k_u: float = 20.0

    def __post_init__(self) -> None:
        rate = nonnegative(self.k_u, "k_u")
        if rate == 0:
            raise ValueError("k_u must be positive")
        object.__setattr__(self, "k_u", rate)

    def log_probabilities(self, spread: float, movement: float) -> tuple[float, float]:
        nonnegative(spread, "spread")
        nonnegative(movement, "movement")
        return log_decay(self.k_u, spread), 0.0 if threshold_active(spread, movement) else float("-inf")


@dataclass(frozen=True)
class SmoothExecution(ExecutionModel):
    k_u: float = 20.0
    k_i: float = 10.0

    def __post_init__(self) -> None:
        for name in ("k_u", "k_i"):
            rate = nonnegative(getattr(self, name), name)
            if rate == 0:
                raise ValueError(f"{name} must be positive")
            object.__setattr__(self, name, rate)

    def log_probabilities(self, spread: float, movement: float) -> tuple[float, float]:
        nonnegative(spread, "spread")
        nonnegative(movement, "movement")
        return log_decay(self.k_u, spread), log_decay(self.k_i, spread)


@dataclass(frozen=True)
class MatchedVolumeExecution(ExecutionModel):
    """Research-only random thinning, calibrated for one fixed market cell."""

    probability: Decimal
    spread: Decimal
    movement: Decimal

    def __post_init__(self) -> None:
        for name in ("probability", "spread", "movement"):
            value = getattr(self, name)
            if isinstance(value, bool):
                raise ValueError("boolean calibration is invalid")
            value = Decimal(str(value))
            if not value.is_finite() or value < 0:
                raise ValueError("finite nonnegative calibration required")
            object.__setattr__(self, name, value)
        if self.probability > 1:
            raise ValueError("probability exceeds one")

    def log_probabilities(self, spread: float, movement: float) -> tuple[float, float]:
        if Decimal(str(spread)) != self.spread or Decimal(str(movement)) != self.movement:
            raise ValueError("matched-volume control requires recalibration for this cell")
        with localcontext() as context:
            context.prec = 60
            value = float(self.probability.ln()) if self.probability else float("-inf")
        return value, value
