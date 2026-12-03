"""Construct the CumulativeFrequency strategy without a configuration framework."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from cumulative_frequency_policy.policy import CumulativeFrequencyPolicy
from game_engine.domain.choices import ChoiceCatalogue
from policy_support.builders.base import HistoryPolicyBuilder


@dataclass(frozen=True, slots=True)
class CumulativeFrequencyPolicyBuilder[ActionT: Hashable](
    HistoryPolicyBuilder[ActionT]
):
    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> CumulativeFrequencyPolicy[ActionT]:
        return CumulativeFrequencyPolicy(catalogue)
