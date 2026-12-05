"""Participant construction and learner assembly preserve domain relationships."""

from collections.abc import Hashable
from typing import Protocol, override

from policy_support.tabular.contracts.segments import BackendFactory, SegmentBackend
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.space import HistorySpace
from policy_training.opponents import Opponent as Opponent
from policy_training.opponents import OpponentFactory as OpponentFactory
from skrl_policy_support.snapshots import BackendSnapshot


class BoundLearner[ActionT: Hashable](
    SegmentBackend[ActionT, BackendSnapshot[ActionT]], Protocol
):
    @property
    def metadata(self) -> TableMetadata[ActionT]: ...


class LearnerFactory[ActionT: Hashable](
    BackendFactory[ActionT, BackendSnapshot[ActionT]], Protocol
):
    """The same factory contract used by the independently packaged policies."""

    @override
    def create(
        self, metadata: TableMetadata[ActionT], space: HistorySpace
    ) -> BoundLearner[ActionT]: ...
