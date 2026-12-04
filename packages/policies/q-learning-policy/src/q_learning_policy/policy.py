"""Adaptive Q-learning gameplay policy; parameter updates stay inside its backend."""

from collections.abc import Hashable

from game_engine.domain.choices import ChoiceCatalogue
from policy_support.tabular.adaptive import AdaptiveTablePolicy
from policy_support.tabular.objective import ContinuingDiscountedReward
from policy_support.tabular.parameters import LearningParameters
from policy_support.tabular.space import HistorySpace
from q_learning_policy.backend import QLearningBackendFactory
from q_learning_policy.frozen import FrozenQLearningPolicy
from skrl_policy_support.snapshots import BackendSnapshot


class QLearningPolicy[ActionT: Hashable](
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
            catalogue,
            space,
            objective,
            QLearningBackendFactory[ActionT](parameters, seed),
        )

    def frozen(self) -> FrozenQLearningPolicy[ActionT]:
        return FrozenQLearningPolicy(self.snapshot().table)
