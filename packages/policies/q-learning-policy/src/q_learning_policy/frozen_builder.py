"""Policy-owned construction of a lightweight portable frozen table."""

from dataclasses import dataclass
from pathlib import Path
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.artifacts.tables import load_catalogue_table
from policy_support.artifacts.text import TextActions
from policy_support.builders.base import FeedbackPolicyBuilder
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.options import DEFAULT_LIMITS
from policy_support.tabular.parameters import Algorithm
from q_learning_policy.frozen import FrozenQLearningPolicy


@dataclass(frozen=True, slots=True)
class FrozenQLearningPolicyBuilder[ActionT: str](FeedbackPolicyBuilder[ActionT]):
    path: Path
    limits: TableLimits = DEFAULT_LIMITS

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> FrozenQLearningPolicy[ActionT]:
        artifact = load_catalogue_table(
            self.path, catalogue, TextActions[ActionT](), self.limits
        )
        if artifact.algorithm is not Algorithm.Q_LEARNING:
            raise ValueError("artifact algorithm does not match frozen-q-learning")
        return FrozenQLearningPolicy(artifact.table)
