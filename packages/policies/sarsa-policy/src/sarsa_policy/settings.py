"""SARSA-owned Pydantic Settings, independent of the consuming application."""

from __future__ import annotations

from collections.abc import Hashable
from typing import TYPE_CHECKING, Literal, override

from pydantic_settings import CliSuppress, SettingsConfigDict, SettingsError

from policy_support.settings.tabular import TablePolicySettings
from policy_support.tabular.errors import MissingLearnerDependencyError
from sarsa_policy.builder import SarsaPolicyBuilder

if TYPE_CHECKING:
    from game_engine.domain.choices import ChoiceCatalogue
    from sarsa_policy.policy import SarsaPolicy


class SarsaPolicySettings[ActionT: Hashable](TablePolicySettings[ActionT]):
    model_config = SettingsConfigDict(env_prefix="SARSA_")
    kind: CliSuppress[Literal["sarsa"]] = "sarsa"

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> SarsaPolicy[ActionT]:
        try:
            return SarsaPolicyBuilder[ActionT](
                self.options(), self.parameters(), self.seed
            ).build(catalogue, seed)
        except (ValueError, MissingLearnerDependencyError) as error:
            raise SettingsError(str(error)) from error
