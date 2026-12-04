"""Adaptive SARSA gameplay policy; parameter updates stay inside its backend."""

from collections.abc import Hashable

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.tabular.adaptive import AdaptiveTablePolicy
from policy_support.tabular.objective import ContinuingDiscountedReward
from policy_support.tabular.parameters import LearningParameters
from policy_support.tabular.space import HistorySpace
from sarsa_policy.backend import SarsaBackendFactory
from sarsa_policy.frozen import FrozenSarsaPolicy
from skrl_policy_support.snapshots import BackendSnapshot


class SarsaPolicy[ActionT: Hashable](
    AdaptiveTablePolicy[ActionT, BackendSnapshot[ActionT]]
):
    def __init__(
        self,
        catalogue: ChoiceCatalogue[ActionT],
        space: HistorySpace,
        objective: ContinuingDiscountedReward,
        parameters: LearningParameters,
        seed: int | None,
    ) -> None:
        super().__init__(
            catalogue, space, objective, SarsaBackendFactory[ActionT](parameters, seed)
        )

    def frozen(self) -> FrozenSarsaPolicy[ActionT]:
        return FrozenSarsaPolicy(self.snapshot().table)
