"""Policy-owned assembly of the reusable skrl Q-learning backend."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from policy_support.tabular.contracts.segments import BackendFactory
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.parameters import LearningParameters
from policy_support.tabular.space import HistorySpace
from skrl_policy_support.q_learning import QLearningBackend
from skrl_policy_support.snapshots import BackendSnapshot


@dataclass(frozen=True, slots=True)
class QLearningBackendFactory[ActionT: Hashable](
    BackendFactory[ActionT, BackendSnapshot[ActionT]]
):
    parameters: LearningParameters
    seed: int | None

    @override
    def metadata(self, snapshot: BackendSnapshot[ActionT]) -> TableMetadata[ActionT]:
        return snapshot.table.metadata

    @override
    def create(
        self, metadata: TableMetadata[ActionT], space: HistorySpace
    ) -> QLearningBackend[ActionT]:
        return QLearningBackend(metadata, space, self.parameters, self.seed)
