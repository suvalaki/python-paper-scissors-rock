"""Typed Q-learning backend using the published maximum-value update."""

from collections.abc import Hashable

from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.space import HistorySpace
from skrl_policy_support.algorithms.q_learning import QLearningAdapter
from skrl_policy_support.backend import SkrlBackend
from skrl_policy_support.parameters import DEFAULT_PARAMETERS, LearningParameters


class QLearningBackend[ActionT: Hashable](SkrlBackend[ActionT]):
    def __init__(
        self,
        metadata: TableMetadata[ActionT],
        space: HistorySpace,
        parameters: LearningParameters = DEFAULT_PARAMETERS,
        seed: int | None = None,
    ) -> None:
        super().__init__(metadata, space, parameters, QLearningAdapter(), seed)
