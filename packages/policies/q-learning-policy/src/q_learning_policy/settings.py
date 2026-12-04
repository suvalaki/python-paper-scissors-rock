"""Q-learning-owned Pydantic Settings, independent of the consuming application."""

from __future__ import annotations

from collections.abc import Hashable
from typing import TYPE_CHECKING, Literal, override

from pydantic_settings import CliSuppress, SettingsConfigDict, SettingsError

from policy_support.settings.tabular import TablePolicySettings
from policy_support.tabular.errors import MissingLearnerDependencyError
from q_learning_policy.builder import QLearningPolicyBuilder

if TYPE_CHECKING:
    from game_engine.domain.choices import ChoiceCatalogue
    from q_learning_policy.policy import QLearningPolicy


class QLearningPolicySettings[ActionT: Hashable](TablePolicySettings[ActionT]):
    model_config = SettingsConfigDict(env_prefix="Q_LEARNING_")
    kind: CliSuppress[Literal["q-learning"]] = "q-learning"

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> QLearningPolicy[ActionT]:
        try:
            return QLearningPolicyBuilder[ActionT](
                self.options(), self.parameters(), self.seed
            ).build(catalogue, seed)
        except (ValueError, MissingLearnerDependencyError) as error:
            raise SettingsError(str(error)) from error
