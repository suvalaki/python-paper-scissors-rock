"""Finite numerical rewards."""

from dataclasses import dataclass

from game_engine.domain.validation import require_finite


@dataclass(frozen=True, slots=True)
class Reward:
    """A validated reward independent of a particular reward strategy."""

    value: float

    def __post_init__(self) -> None:
        require_finite(self.value, name="reward")
