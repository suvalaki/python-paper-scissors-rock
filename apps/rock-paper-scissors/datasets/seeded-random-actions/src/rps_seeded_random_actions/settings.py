"""Application-owned named settings compose the selected provider."""

from pydantic_settings import BaseSettings, SettingsConfigDict

from rps_seeded_random_actions.builder import RpsSeededRandomActionsBuilder
from seeded_random_actions.settings import SeededRandomActionsSettings


class RpsSeededRandomActionsSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RPS_RANDOM_ACTIONS_",
        env_nested_delimiter="__",
        extra="forbid",
        frozen=True,
    )
    provider: SeededRandomActionsSettings

    def builder(self) -> RpsSeededRandomActionsBuilder:
        return RpsSeededRandomActionsBuilder(
            self.provider.record_count, self.provider.seed, self.provider.limits()
        )
