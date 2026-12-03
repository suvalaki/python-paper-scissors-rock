"""Fixed policy construction belongs to the reusable strategy package."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from fixed_policy.policy import FixedPolicy
from game_engine.contracts.policies.builders.base import PolicyBuilder
from game_engine.domain.choices import ChoiceCatalogue


@dataclass(frozen=True, slots=True)
class FixedPolicyBuilder[ActionT: Hashable](PolicyBuilder[ActionT]):
    choice: ActionT

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> FixedPolicy[ActionT]:
        return FixedPolicy(self.choice, catalogue)
