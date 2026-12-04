"""Pure validated construction; optional learner imports occur only when selected."""

from __future__ import annotations

from collections.abc import Hashable
from dataclasses import dataclass
from typing import TYPE_CHECKING, override

from game_engine.domain.validation import require_count
from policy_support.builders.base import FeedbackPolicyBuilder
from policy_support.tabular.errors import MissingLearnerDependencyError
from policy_support.tabular.options import DEFAULT_OPTIONS, TablePolicyOptions
from policy_support.tabular.parameters import DEFAULT_PARAMETERS, LearningParameters

if TYPE_CHECKING:
    from game_engine.domain.choices import ChoiceCatalogue
    from q_learning_policy.policy import QLearningPolicy


@dataclass(frozen=True, slots=True)
class QLearningPolicyBuilder[ActionT: Hashable](FeedbackPolicyBuilder[ActionT]):
    options: TablePolicyOptions = DEFAULT_OPTIONS
    parameters: LearningParameters = DEFAULT_PARAMETERS
    seed: int | None = None

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> QLearningPolicy[ActionT]:
        selected_seed = self.seed if self.seed is not None else seed
        if selected_seed is not None:
            require_count(selected_seed, minimum=0, name="seed")
            if selected_seed > 2**63 - 1:
                raise ValueError("seed exceeds signed int64")
        space = self.options.space(catalogue)
        try:
            from q_learning_policy.policy import QLearningPolicy
        except ModuleNotFoundError as error:
            if error.name is not None and error.name.split(".")[0] in {
                "skrl_policy_support",
                "skrl",
                "torch",
                "gymnasium",
                "numpy",
            }:
                raise MissingLearnerDependencyError(
                    "Install q-learning-policy[learning] or game-cli[learning] for adaptive Q-learning"
                ) from error
            raise
        return QLearningPolicy(
            catalogue, space, self.options.objective, self.parameters, selected_seed
        )
