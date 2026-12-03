"""Optional policy configuration can be embedded in any consuming application."""

from collections.abc import Hashable
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, CliSuppress, SettingsConfigDict

from game_engine.domain.choices import ChoiceCatalogue
from random_policy.builder import RandomPolicyBuilder
from random_policy.policy import RandomPolicy


class RandomPolicySettings[ActionT: Hashable](BaseSettings):
    """Select uniformly using an optional policy-specific seed."""

    model_config = SettingsConfigDict(
        env_prefix="RANDOM_POLICY_", extra="forbid", frozen=True
    )
    seed: int | None = Field(
        default=None, ge=0, description="Policy seed; overrides the session seed"
    )
    kind: CliSuppress[Literal["random"]] = "random"

    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> RandomPolicy[ActionT]:
        return RandomPolicyBuilder[ActionT](self.seed).build(catalogue, seed)
