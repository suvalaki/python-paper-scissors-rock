"""Construct the RecencyWeighted strategy without a configuration framework."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.builders.base import HistoryPolicyBuilder
from recency_weighted_policy.policy import RecencyWeightedPolicy


@dataclass(frozen=True, slots=True)
class RecencyWeightedPolicyBuilder[ActionT: Hashable](HistoryPolicyBuilder[ActionT]):
    window: int = 20

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> RecencyWeightedPolicy[ActionT]:
        return RecencyWeightedPolicy(catalogue, self.window)
