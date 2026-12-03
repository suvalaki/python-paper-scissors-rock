"""Validated ImitateWinner configuration owned by the policy library."""

from collections.abc import Hashable
from typing import Literal, override

from pydantic_settings import CliSuppress, SettingsConfigDict

from game_engine.domain.choices import ChoiceCatalogue
from imitate_winner_policy.builder import ImitateWinnerPolicyBuilder
from imitate_winner_policy.policy import ImitateWinnerPolicy
from policy_support.settings.base import HistoryPolicySettings


class ImitateWinnerPolicySettings[ActionT: Hashable](HistoryPolicySettings[ActionT]):
    model_config = SettingsConfigDict(env_prefix="IMITATE_WINNER_")
    kind: CliSuppress[Literal["imitate-winner"]] = "imitate-winner"

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> ImitateWinnerPolicy[ActionT]:
        return ImitateWinnerPolicyBuilder[ActionT]().build(catalogue, seed)
