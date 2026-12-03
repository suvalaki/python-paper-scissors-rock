"""Construct the WinStayLoseCounter strategy without a configuration framework."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.builders.base import HistoryPolicyBuilder
from win_stay_lose_counter_policy.policy import WinStayLoseCounterPolicy


@dataclass(frozen=True, slots=True)
class WinStayLoseCounterPolicyBuilder[ActionT: Hashable](HistoryPolicyBuilder[ActionT]):
    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> WinStayLoseCounterPolicy[ActionT]:
        return WinStayLoseCounterPolicy(catalogue)
