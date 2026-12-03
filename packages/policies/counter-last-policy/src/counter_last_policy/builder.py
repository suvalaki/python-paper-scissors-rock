"""Construct the CounterLast strategy without a configuration framework."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from counter_last_policy.policy import CounterLastPolicy
from game_engine.domain.choices import ChoiceCatalogue
from policy_support.builders.base import HistoryPolicyBuilder


@dataclass(frozen=True, slots=True)
class CounterLastPolicyBuilder[ActionT: Hashable](HistoryPolicyBuilder[ActionT]):
    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> CounterLastPolicy[ActionT]:
        return CounterLastPolicy(catalogue)
