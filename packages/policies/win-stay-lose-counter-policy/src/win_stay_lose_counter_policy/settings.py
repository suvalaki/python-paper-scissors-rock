"""Validated WinStayLoseCounter configuration owned by the policy library."""

from collections.abc import Hashable
from typing import Literal, override

from pydantic_settings import CliSuppress, SettingsConfigDict

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.settings.base import HistoryPolicySettings
from win_stay_lose_counter_policy.builder import WinStayLoseCounterPolicyBuilder
from win_stay_lose_counter_policy.policy import WinStayLoseCounterPolicy


class WinStayLoseCounterPolicySettings[ActionT: Hashable](
    HistoryPolicySettings[ActionT]
):
    model_config = SettingsConfigDict(env_prefix="WIN_STAY_LOSE_COUNTER_")
    kind: CliSuppress[Literal["win-stay-lose-counter"]] = "win-stay-lose-counter"

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> WinStayLoseCounterPolicy[ActionT]:
        return WinStayLoseCounterPolicyBuilder[ActionT]().build(catalogue, seed)
