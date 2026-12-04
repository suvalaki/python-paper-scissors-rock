"""Combined backend contracts preserve state, action and snapshot relationships."""

from abc import abstractmethod
from typing import Protocol

from game_engine.domain.identities import DecisionId
from policy_support.tabular.models import LearningSample, PreparedDecision


class ActionPreparer[StateT, ActionT](Protocol):
    """Repeated preparation of one decision/state returns its same selected action."""

    @abstractmethod
    def prepare(
        self, decision: DecisionId, state: StateT, /
    ) -> PreparedDecision[StateT, ActionT]: ...


class ValueUpdater[StateT, ActionT](Protocol):
    """Consume identified committed samples once; never synthesize missing delivery."""

    @abstractmethod
    def learn(self, sample: LearningSample[StateT, ActionT], /) -> None: ...


class SnapshotStore[SnapshotT](Protocol):
    """Snapshot/restore the same declared type at a validated safe boundary."""

    @abstractmethod
    def snapshot(self) -> SnapshotT: ...

    @abstractmethod
    def restore(self, snapshot: SnapshotT, /) -> None: ...


class LearnerBackend[StateT, ActionT, SnapshotT](
    ActionPreparer[StateT, ActionT],
    ValueUpdater[StateT, ActionT],
    SnapshotStore[SnapshotT],
    Protocol,
):
    """One owner prepares decisions, learns transitions and manages its snapshots.

    A successful learn confirms that sample once; uncertain mutation is not
    automatically retried. Concrete adapters own ordering and failure quarantine.
    Segment context and persistent learned state have separate lifetimes.
    """
