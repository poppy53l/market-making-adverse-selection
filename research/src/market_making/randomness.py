"""Named, reproducible streams and immutable researcher-only primitive tapes."""

from dataclasses import dataclass
from typing import Iterable

import numpy as np

from market_making.config import finite_real, nonnegative_integer, validate_sign

STREAM_NAMES = ("price", "selection", "uninformed", "execution")


@dataclass(frozen=True, slots=True)
class PrimitiveEvent:
    """Latent draws for one arrival. Never pass this record to a strategy."""

    movement_sign: int
    selection_uniform: float
    uninformed_sign: int
    execution_uniform: float

    def __post_init__(self) -> None:
        validate_sign(self.movement_sign)
        validate_sign(self.uninformed_sign)
        for name in ("selection_uniform", "execution_uniform"):
            value = getattr(self, name)
            finite_real(name, value)
            if not 0 <= value < 1:
                raise ValueError(f"{name} must be in [0, 1)")


@dataclass(slots=True)
class RandomStreams:
    """Mutable generator state, owned by the experiment runner, not traders."""

    price: np.random.Generator
    selection: np.random.Generator
    uninformed: np.random.Generator
    execution: np.random.Generator

    @classmethod
    def from_seed(cls, seed: int, replication: int = 0) -> "RandomStreams":
        """Address replications directly; creation order does not affect draws."""
        nonnegative_integer("seed", seed)
        nonnegative_integer("replication", replication)
        root = np.random.SeedSequence(seed, spawn_key=(replication,))
        return cls(*(np.random.Generator(np.random.PCG64(s)) for s in root.spawn(4)))

    def draw(self, horizon: int) -> tuple[PrimitiveEvent, ...]:
        """One draw per stream per arrival, independent of downstream choices.

        Uniform draws also encode signs to preserve prefixes across chunk sizes.
        Returned tapes are suitable for small replay and validation jobs.
        """
        nonnegative_integer("horizon", horizon)
        price = self.price.random(horizon)
        selection = self.selection.random(horizon)
        uninformed = self.uninformed.random(horizon)
        execution = self.execution.random(horizon)
        return tuple(
            PrimitiveEvent(
                1 if p < 0.5 else -1, float(a),
                1 if u < 0.5 else -1, float(e),
            )
            for p, a, u, e in zip(price, selection, uninformed, execution)
        )


def validate_tape(events: Iterable[PrimitiveEvent]) -> tuple[PrimitiveEvent, ...]:
    tape = tuple(events)
    if not all(isinstance(event, PrimitiveEvent) for event in tape):
        raise ValueError("tape must contain PrimitiveEvent records")
    return tape
