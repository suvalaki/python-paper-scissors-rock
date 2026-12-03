"""Construct the TransitionResponse strategy without a configuration framework."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.builders.base import HistoryPolicyBuilder
from transition_response_policy.policy import TransitionResponsePolicy


@dataclass(frozen=True, slots=True)
class TransitionResponsePolicyBuilder[ActionT: Hashable](HistoryPolicyBuilder[ActionT]):
    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> TransitionResponsePolicy[ActionT]:
        return TransitionResponsePolicy(catalogue)
