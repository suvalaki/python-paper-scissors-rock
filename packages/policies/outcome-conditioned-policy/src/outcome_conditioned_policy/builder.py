"""Construct the OutcomeConditioned strategy without a configuration framework."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from outcome_conditioned_policy.policy import OutcomeConditionedPolicy
from policy_support.builders.base import HistoryPolicyBuilder


@dataclass(frozen=True, slots=True)
class OutcomeConditionedPolicyBuilder[ActionT: Hashable](HistoryPolicyBuilder[ActionT]):
    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> OutcomeConditionedPolicy[ActionT]:
        return OutcomeConditionedPolicy(catalogue)
