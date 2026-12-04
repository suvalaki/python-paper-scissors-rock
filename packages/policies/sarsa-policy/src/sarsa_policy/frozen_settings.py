"""File-backed frozen policy settings stay in the concrete policy package."""

from typing import Literal, override

from pydantic_settings import CliSuppress, SettingsConfigDict, SettingsError

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.settings.artifacts import TableArtifactSettings
from sarsa_policy.frozen import FrozenSarsaPolicy
from sarsa_policy.frozen_builder import FrozenSarsaPolicyBuilder


class FrozenSarsaPolicySettings[ActionT: str](TableArtifactSettings[ActionT]):
    model_config = SettingsConfigDict(env_prefix="FROZEN_SARSA_")
    kind: CliSuppress[Literal["frozen-sarsa"]] = "frozen-sarsa"

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> FrozenSarsaPolicy[ActionT]:
        try:
            return FrozenSarsaPolicyBuilder[ActionT](self.path, self.limits()).build(
                catalogue, seed
            )
        except (OSError, UnicodeError, ValueError) as error:
            raise SettingsError(str(error)) from error
