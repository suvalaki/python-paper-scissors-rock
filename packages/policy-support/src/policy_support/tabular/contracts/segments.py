"""Generic segment, snapshot and factory contracts for online table policies."""

from collections.abc import Hashable
from typing import Protocol

from game_engine.domain.identities import SessionId
from policy_support.tabular.contracts.base import LearnerBackend
from policy_support.tabular.identities import StateId
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.space import HistorySpace


class SnapshotMetadata[ActionT: Hashable, SnapshotT](Protocol):
    def metadata(self, snapshot: SnapshotT) -> TableMetadata[ActionT]: ...


class SegmentBackend[ActionT: Hashable, SnapshotT](
    LearnerBackend[StateId, ActionT, SnapshotT], Protocol
):
    def begin(self, session: SessionId) -> None: ...
    def finish(self) -> None: ...
    def quarantine(self) -> None: ...


class BackendFactory[ActionT: Hashable, SnapshotT](
    SnapshotMetadata[ActionT, SnapshotT], Protocol
):
    def create(
        self, metadata: TableMetadata[ActionT], space: HistorySpace
    ) -> SegmentBackend[ActionT, SnapshotT]: ...
