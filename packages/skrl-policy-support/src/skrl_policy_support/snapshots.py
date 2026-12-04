"""Immutable safe-boundary state, without serialization or unrestricted pickle."""

from collections.abc import Hashable
from dataclasses import dataclass

from game_engine.domain.validation import require_count
from policy_support.tabular.data import TableData
from skrl_policy_support.parameters import Algorithm, LearningParameters


@dataclass(frozen=True, slots=True)
class BackendSnapshot[ActionT: Hashable]:
    table: TableData[ActionT]
    algorithm: Algorithm
    parameters: LearningParameters
    updates: int
    random_state: bytes

    def __post_init__(self) -> None:
        require_count(self.updates, minimum=0, name="update count")
        if self.updates != sum(sum(row) for row in self.table.visits):
            raise ValueError("updates must equal total visit count")
        if not isinstance(self.random_state, bytes) or not self.random_state:
            raise ValueError("snapshot random state must be nonempty immutable bytes")
