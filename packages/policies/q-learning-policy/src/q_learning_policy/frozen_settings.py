"""File-backed frozen policy settings stay in the concrete policy package."""

from typing import Literal, override

from pydantic_settings import CliSuppress, SettingsConfigDict, SettingsError

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.settings.artifacts import TableArtifactSettings
from q_learning_policy.frozen import FrozenQLearningPolicy
from q_learning_policy.frozen_builder import FrozenQLearningPolicyBuilder


class FrozenQLearningPolicySettings[ActionT: str](TableArtifactSettings[ActionT]):
    model_config = SettingsConfigDict(env_prefix="FROZEN_Q_LEARNING_")
    kind: CliSuppress[Literal["frozen-q-learning"]] = "frozen-q-learning"

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> FrozenQLearningPolicy[ActionT]:
        try:
            return FrozenQLearningPolicyBuilder[ActionT](
                self.path, self.limits()
            ).build(catalogue, seed)
        except (OSError, UnicodeError, ValueError) as error:
            raise SettingsError(str(error)) from error
