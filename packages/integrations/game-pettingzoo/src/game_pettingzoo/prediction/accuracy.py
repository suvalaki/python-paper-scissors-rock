"""Classification rewards are independent of a data source and model."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_pettingzoo.prediction.contracts import OutcomeRule


@dataclass(frozen=True, slots=True)
class AccuracyRule[TargetT: Hashable](OutcomeRule[TargetT]):
    labels: tuple[TargetT, ...]
    correct: float = 1.0
    incorrect: float = -1.0

    def __post_init__(self) -> None:
        if len(self.labels) < 2 or len(set(self.labels)) != len(self.labels):
            raise ValueError("prediction labels must form a unique action catalogue")

    @property
    @override
    def action_count(self) -> int:
        return len(self.labels)

    @override
    def target_index(self, target: TargetT) -> int:
        return self.labels.index(target)

    @override
    def reward(self, action: int, target: TargetT) -> float:
        return self.correct if action == self.target_index(target) else self.incorrect
