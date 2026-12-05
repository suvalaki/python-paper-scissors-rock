"""Provider-owned optional Pydantic Settings."""

from collections.abc import Hashable
from typing import Literal

from pydantic_settings import CliSuppress, SettingsConfigDict

from dataset_support.settings import FiniteDatasetSettings
from fixed_actions.builder import FixedActionsBuilder
from game_engine.domain.choices import ChoiceCatalogue


class FixedActionsSettings[ActionT: Hashable](FiniteDatasetSettings):
    model_config = SettingsConfigDict(
        env_prefix="FIXED_ACTIONS_", arbitrary_types_allowed=True
    )
    kind: CliSuppress[Literal["fixed-actions"]] = "fixed-actions"
    choice: ActionT

    def builder(
        self, catalogue: ChoiceCatalogue[ActionT]
    ) -> FixedActionsBuilder[ActionT]:
        return FixedActionsBuilder(
            catalogue, self.choice, self.record_count, self.limits()
        )
