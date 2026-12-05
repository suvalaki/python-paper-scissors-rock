"""Score recorded outcomes through the same engine rules as interactive RPS."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_pettingzoo.prediction.contracts import OutcomeRule


@dataclass(frozen=True, slots=True)
class MatrixOutcomeRule[TargetT: Hashable, ActionT: Hashable](OutcomeRule[TargetT]):
    labels: tuple[TargetT, ...]
    opponent_actions: tuple[ActionT, ...]
    specification: MatrixSpecification[ActionT]

    def __post_init__(self) -> None:
        if len(self.labels) != len(self.opponent_actions) or len(
            set(self.labels)
        ) != len(self.labels):
            raise ValueError(
                "every recorded target requires one explicit opponent action"
            )
        if any(
            a not in self.specification.catalogue.actions for a in self.opponent_actions
        ):
            raise ValueError("recorded target mapping is outside the game catalogue")

    @property
    @override
    def action_count(self) -> int:
        return len(self.specification.catalogue.actions)

    @override
    def target_index(self, target: TargetT) -> int:
        rewards = tuple(self.reward(i, target) for i in range(self.action_count))
        return rewards.index(max(rewards))

    @override
    def reward(self, action: int, target: TargetT) -> float:
        opponent = self.opponent_actions[self.labels.index(target)]
        chosen = self.specification.catalogue.actions[action]
        return (
            ZeroSumMatrixRules(self.specification)
            .evaluate(PlayerPair(chosen, opponent))
            .first.value
        )
