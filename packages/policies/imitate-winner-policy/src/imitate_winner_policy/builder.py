"""Construct the ImitateWinner strategy without a configuration framework."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from imitate_winner_policy.policy import ImitateWinnerPolicy
from policy_support.builders.base import HistoryPolicyBuilder


@dataclass(frozen=True, slots=True)
class ImitateWinnerPolicyBuilder[ActionT: Hashable](HistoryPolicyBuilder[ActionT]):
    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> ImitateWinnerPolicy[ActionT]:
        return ImitateWinnerPolicy(catalogue)
