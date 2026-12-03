"""Construct the MirrorLast strategy without a configuration framework."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from mirror_last_policy.policy import MirrorLastPolicy
from policy_support.builders.base import HistoryPolicyBuilder


@dataclass(frozen=True, slots=True)
class MirrorLastPolicyBuilder[ActionT: Hashable](HistoryPolicyBuilder[ActionT]):
    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> MirrorLastPolicy[ActionT]:
        return MirrorLastPolicy(catalogue)
