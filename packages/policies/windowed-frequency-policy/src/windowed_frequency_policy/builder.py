"""Construct the WindowedFrequency strategy without a configuration framework."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.builders.base import HistoryPolicyBuilder
from windowed_frequency_policy.policy import WindowedFrequencyPolicy


@dataclass(frozen=True, slots=True)
class WindowedFrequencyPolicyBuilder[ActionT: Hashable](HistoryPolicyBuilder[ActionT]):
    window: int = 20

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> WindowedFrequencyPolicy[ActionT]:
        return WindowedFrequencyPolicy(catalogue, self.window)
