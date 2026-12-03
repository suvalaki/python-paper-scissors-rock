"""Validated CounterLast configuration owned by the policy library."""

from collections.abc import Hashable
from typing import Literal, override

from pydantic_settings import CliSuppress, SettingsConfigDict

from counter_last_policy.builder import CounterLastPolicyBuilder
from counter_last_policy.policy import CounterLastPolicy
from game_engine.domain.choices import ChoiceCatalogue
from policy_support.settings.base import HistoryPolicySettings


class CounterLastPolicySettings[ActionT: Hashable](HistoryPolicySettings[ActionT]):
    model_config = SettingsConfigDict(env_prefix="COUNTER_LAST_")
    kind: CliSuppress[Literal["counter-last"]] = "counter-last"

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> CounterLastPolicy[ActionT]:
        return CounterLastPolicyBuilder[ActionT]().build(catalogue, seed)
