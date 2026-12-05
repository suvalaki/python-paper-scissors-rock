"""Validated WindowedFrequency configuration owned by the policy library."""

from collections.abc import Hashable
from typing import Literal, override

from pydantic import Field
from pydantic_settings import CliSuppress, SettingsConfigDict

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.memory.limits import MAX_WINDOW
from policy_support.settings.base import HistoryPolicySettings
from policy_support.settings.counts import Count
from windowed_frequency_policy.builder import WindowedFrequencyPolicyBuilder
from windowed_frequency_policy.policy import WindowedFrequencyPolicy


class WindowedFrequencyPolicySettings[ActionT: Hashable](
    HistoryPolicySettings[ActionT]
):
    model_config = SettingsConfigDict(env_prefix="WINDOWED_FREQUENCY_")
    kind: CliSuppress[Literal["windowed-frequency"]] = "windowed-frequency"
    window: Count = Field(
        default=20,
        ge=1,
        le=MAX_WINDOW,
        description="Most recent opponent moves counted; older evidence is forgotten. 1 counters the last move.",
    )

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> WindowedFrequencyPolicy[ActionT]:
        return WindowedFrequencyPolicyBuilder[ActionT](self.window).build(
            catalogue, seed
        )
