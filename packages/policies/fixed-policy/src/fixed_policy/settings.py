"""Generic validated configuration preserves the consuming game's action type."""

from collections.abc import Hashable
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, CliSuppress, SettingsConfigDict

from fixed_policy.builder import FixedPolicyBuilder
from fixed_policy.policy import FixedPolicy
from game_engine.domain.choices import ChoiceCatalogue


class FixedPolicySettings[ActionT: Hashable](BaseSettings):
    """Always select the configured catalogue identity."""

    model_config = SettingsConfigDict(
        env_prefix="FIXED_POLICY_", extra="forbid", frozen=True
    )
    choice: ActionT = Field(
        description="Catalogue move played on every round; this policy ignores history and does not learn."
    )
    kind: CliSuppress[Literal["fixed"]] = "fixed"

    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> FixedPolicy[ActionT]:
        return FixedPolicyBuilder(self.choice).build(catalogue, seed)
