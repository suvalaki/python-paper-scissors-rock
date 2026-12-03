"""Construct the ContextMatching strategy without a configuration framework."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from context_matching_policy.policy import ContextMatchingPolicy
from game_engine.domain.choices import ChoiceCatalogue
from policy_support.builders.base import HistoryPolicyBuilder


@dataclass(frozen=True, slots=True)
class ContextMatchingPolicyBuilder[ActionT: Hashable](HistoryPolicyBuilder[ActionT]):
    window: int = 100
    depth: int = 3
    minimum_support: int = 2

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> ContextMatchingPolicy[ActionT]:
        return ContextMatchingPolicy(
            catalogue, self.window, self.depth, self.minimum_support
        )
