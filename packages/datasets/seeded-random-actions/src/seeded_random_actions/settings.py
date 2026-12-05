"""Random provider settings require a finite count and explicit seed."""

from collections.abc import Hashable
from typing import Literal

from pydantic import Field
from pydantic_settings import CliSuppress, SettingsConfigDict

from dataset_support.settings import Count, FiniteDatasetSettings
from game_engine.domain.choices import ChoiceCatalogue
from seeded_random_actions.builder import SeededRandomActionsBuilder


class SeededRandomActionsSettings(FiniteDatasetSettings):
    model_config = SettingsConfigDict(env_prefix="SEEDED_RANDOM_ACTIONS_")
    kind: CliSuppress[Literal["seeded-random-actions"]] = "seeded-random-actions"
    seed: Count = Field(ge=0)

    def builder[ActionT: Hashable](
        self, catalogue: ChoiceCatalogue[ActionT]
    ) -> SeededRandomActionsBuilder[ActionT]:
        return SeededRandomActionsBuilder(
            catalogue, self.record_count, self.seed, self.limits()
        )
