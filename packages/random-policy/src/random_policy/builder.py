"""Construct a policy-owned random stream without terminal or settings dependencies."""

from collections.abc import Hashable
from dataclasses import dataclass
from random import Random
from typing import override

from game_engine.contracts.policies.builders.base import PolicyBuilder
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.validation import require_count
from random_policy.policy import RandomPolicy


@dataclass(frozen=True, slots=True)
class RandomPolicyBuilder[ActionT: Hashable](PolicyBuilder[ActionT]):
    seed: int | None = None

    def __post_init__(self) -> None:
        if self.seed is not None:
            require_count(self.seed, minimum=0, name="policy seed")

    @override
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int | None = None
    ) -> RandomPolicy[ActionT]:
        selected_seed = self.seed if self.seed is not None else seed
        if selected_seed is not None:
            require_count(selected_seed, minimum=0, name="session seed")
        # Reproducible gameplay requires an independent deterministic stream.
        return RandomPolicy(Random(selected_seed))  # nosec B311
