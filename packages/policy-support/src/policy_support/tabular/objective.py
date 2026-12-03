"""The continuing task treats round-budget boundaries as collection cutoffs."""

from dataclasses import dataclass

from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.transitions import Terminated
from game_engine.domain.validation import require_finite


@dataclass(frozen=True, slots=True)
class ContinuingDiscountedReward:
    discount: float

    def __post_init__(self) -> None:
        require_finite(self.discount, name="discount")
        if not 0 <= self.discount < 1:
            raise ValueError("continuing discount must be in [0, 1)")

    def bootstrap_discount(self, boundary: RoundBoundary, /) -> float:
        return 0.0 if isinstance(boundary, Terminated) else self.discount
