"""Validated CumulativeFrequency configuration owned by the policy library."""

from collections.abc import Hashable
from typing import Literal, override

from pydantic_settings import CliSuppress, SettingsConfigDict

from cumulative_frequency_policy.builder import CumulativeFrequencyPolicyBuilder
from cumulative_frequency_policy.policy import CumulativeFrequencyPolicy
from game_engine.domain.choices import ChoiceCatalogue
from policy_support.settings.base import HistoryPolicySettings


class CumulativeFrequencyPolicySettings[ActionT: Hashable](
    HistoryPolicySettings[ActionT]
):
    model_config = SettingsConfigDict(env_prefix="CUMULATIVE_FREQUENCY_")
    kind: CliSuppress[Literal["cumulative-frequency"]] = "cumulative-frequency"

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> CumulativeFrequencyPolicy[ActionT]:
        return CumulativeFrequencyPolicyBuilder[ActionT]().build(catalogue, seed)
