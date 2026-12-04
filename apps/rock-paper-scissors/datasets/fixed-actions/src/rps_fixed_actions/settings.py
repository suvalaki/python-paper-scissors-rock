"""Named settings retain the concrete action type."""

from pydantic_settings import BaseSettings, SettingsConfigDict

from fixed_actions.settings import FixedActionsSettings
from rock_paper_scissors.game import Gesture
from rps_fixed_actions.builder import RpsFixedActionsBuilder


class RpsFixedActionsSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RPS_FIXED_ACTIONS_",
        env_nested_delimiter="__",
        extra="forbid",
        frozen=True,
    )
    provider: FixedActionsSettings[Gesture]

    def builder(self) -> RpsFixedActionsBuilder:
        return RpsFixedActionsBuilder(
            self.provider.choice, self.provider.record_count, self.provider.limits()
        )
