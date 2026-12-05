"""Policy-owned assembly of the reusable skrl SARSA backend."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from policy_support.tabular.contracts.segments import BackendFactory
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.parameters import LearningParameters
from policy_support.tabular.space import HistorySpace
from skrl_policy_support.sarsa import SarsaBackend
from skrl_policy_support.snapshots import BackendSnapshot


@dataclass(frozen=True, slots=True)
class SarsaBackendFactory[ActionT: Hashable](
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
    ) -> SarsaBackend[ActionT]:
        return SarsaBackend(metadata, space, self.parameters, self.seed)
