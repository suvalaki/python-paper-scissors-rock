"""Participant construction and learner assembly preserve domain relationships."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import Protocol, override

from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.contracts.policies.base import Policy
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.feedback import PolicyFeedback
from game_engine.domain.state import MatrixObservation
from policy_support.tabular.contracts.segments import BackendFactory, SegmentBackend
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.space import HistorySpace
from skrl_policy_support.snapshots import BackendSnapshot


@dataclass(frozen=True, slots=True)
class Opponent[ActionT: Hashable]:
    policy: Policy[MatrixObservation[ActionT], ActionT]
    receivers: tuple[
        FeedbackReceiver[PolicyFeedback[MatrixObservation[ActionT], ActionT]], ...
    ] = ()

    def receive(
        self, feedback: PolicyFeedback[MatrixObservation[ActionT], ActionT]
    ) -> None:
        for receiver in self.receivers:
            receiver.receive(feedback)


class OpponentFactory[ActionT: Hashable](Protocol):
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int
    ) -> Opponent[ActionT]: ...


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
