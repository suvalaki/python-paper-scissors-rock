"""Lightweight greedy evaluation of immutable table values, without a learner."""

from collections.abc import Hashable
from typing import override

from game_engine.domain.feedback import SessionStarted
from game_engine.domain.identities import DecisionId
from game_engine.domain.state import MatrixObservation
from policy_support.tabular.allocation.context_only import NoTerminalRow
from policy_support.tabular.allocation.terminal_row import ReservedTerminalRow
from policy_support.tabular.data import TableData
from policy_support.tabular.identities import StateId
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.models import LearningSample
from policy_support.tabular.policy_base import TablePolicy
from policy_support.tabular.policy_context import Idle
from policy_support.tabular.space import HistorySpace


class FrozenTablePolicy[ActionT: Hashable](TablePolicy[ActionT]):
    def __init__(self, table: TableData[ActionT]) -> None:
        shape = table.metadata.shape
        allocation = ReservedTerminalRow() if shape.terminal_rows else NoTerminalRow()
        space = HistorySpace(
            shape.choice_count,
            shape.history_length,
            TableLimits(shape.state_count, shape.entries, shape.payload_bytes),
            shape.precision,
            allocation,
        )
        super().__init__(
            table.metadata.specification.catalogue, space, table.metadata.objective
        )
        self._table = table

    @property
    def table(self) -> TableData[ActionT]:
        return self._table

    @override
    def _on_start(
        self,
        metadata: TableMetadata[ActionT],
        event: SessionStarted[MatrixObservation[ActionT]],
    ) -> None:
        self.table.metadata.require_compatible(metadata)

    @override
    def _select(self, decision: DecisionId, state: StateId) -> ActionT:
        row = self.table.values[state.index]
        return self._catalogue.actions[max(range(len(row)), key=row.__getitem__)]

    @override
    def _learn(self, sample: LearningSample[StateId, ActionT]) -> None:
        pass

    @override
    def _on_finish(self) -> None:
        pass

    @override
    def _on_fault(self) -> None:
        pass

    def reset_context(self) -> None:
        self._require_inactive()
        self._phase = Idle()
