"""Static contract probes only; no learner or update algorithm."""

from dataclasses import dataclass
from typing import assert_type, override

from game_engine.domain.choices import ChoiceCatalogue, ChoiceId
from game_engine.domain.identities import DecisionId
from policy_support.tabular.contracts.base import (
    ActionPreparer,
    LearnerBackend,
    SnapshotStore,
    ValueUpdater,
)
from policy_support.tabular.encoding.base import RollingStateEncoder, StateEncoder
from policy_support.tabular.encoding.joint_history import JointHistoryEncoder
from policy_support.tabular.history import JointHistory, JointMove
from policy_support.tabular.identities import StateId
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.models import LearningSample, PreparedDecision
from policy_support.tabular.space import HistorySpace


@dataclass(frozen=True)
class Snapshot:
    version: int


class ContractProbe[StateT, ActionT](LearnerBackend[StateT, ActionT, Snapshot]):
    def __init__(self, action: ActionT) -> None:
        self._action = action

    @override
    def prepare(
        self, decision: DecisionId, state: StateT, /
    ) -> PreparedDecision[StateT, ActionT]:
        return PreparedDecision(decision, state, self._action)

    @override
    def learn(self, sample: LearningSample[StateT, ActionT], /) -> None:
        pass

    @override
    def snapshot(self) -> Snapshot:
        return Snapshot(1)

    @override
    def restore(self, snapshot: Snapshot, /) -> None:
        pass


def inspect_composition(
    backend: LearnerBackend[StateId, ChoiceId, Snapshot],
    decision: DecisionId,
    sample: LearningSample[StateId, ChoiceId],
) -> None:
    preparer: ActionPreparer[StateId, ChoiceId] = backend
    updater: ValueUpdater[StateId, ChoiceId] = backend
    snapshots: SnapshotStore[Snapshot] = backend
    assert_type(
        preparer.prepare(decision, StateId(0)), PreparedDecision[StateId, ChoiceId]
    )
    updater.learn(sample)
    assert_type(snapshots.snapshot(), Snapshot)
    snapshots.restore(Snapshot(1))


catalogue = ChoiceCatalogue((ChoiceId(8), ChoiceId(2)))
concrete = JointHistoryEncoder(catalogue, HistorySpace(2, 2, TableLimits(21, 42, 168)))
encoder: StateEncoder[JointHistory[ChoiceId], StateId] = concrete
rolling: RollingStateEncoder[JointHistory[ChoiceId], StateId, JointMove[ChoiceId]] = (
    concrete
)
assert_type(
    encoder.encode(JointHistory((JointMove(ChoiceId(8), ChoiceId(2)),))), StateId
)
assert_type(encoder.decode(StateId(0)), JointHistory[ChoiceId])
assert_type(
    rolling.advance(rolling.initial, JointMove(ChoiceId(8), ChoiceId(2))), StateId
)
backend: LearnerBackend[StateId, ChoiceId, Snapshot] = ContractProbe[StateId, ChoiceId](
    ChoiceId(8)
)
