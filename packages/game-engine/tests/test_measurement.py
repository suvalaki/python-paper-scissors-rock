"""Deterministic timing, bounded aggregation, and behavioural equivalence."""

from typing import override

import pytest

from game_engine.callbacks.dispatcher import CallbackDispatcher
from game_engine.callbacks.events import (
    OperationEvent,
    OperationStarted,
    RuntimeNotification,
)
from game_engine.contracts.callbacks.base import Callback
from game_engine.contracts.measurement.base import Clock
from game_engine.contracts.middleware.models import RuntimeStage
from game_engine.contracts.participants.base import Participant
from game_engine.domain.choices import ChoiceId
from game_engine.domain.decisions import (
    CancellationReason,
    CancelledDecision,
    SelectedAction,
)
from game_engine.domain.identities import SessionContext, SessionId
from game_engine.domain.outcomes import CancelledSession, FailedSession
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation, MatrixState
from game_engine.domain.transitions import Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.callback import TimingCallback
from game_engine.measurement.labels import RuntimeStageLabeler
from game_engine.measurement.samples import Operation, Timing
from game_engine.measurement.session import MeasuredSession
from game_engine.measurement.timing import OperationTimer
from game_engine.rendering.null import NullRenderer
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.results import RuntimeEvent
from game_engine.runtime.session import SessionPlan

type Observation = MatrixObservation[ChoiceId]
type Record = Transition[Observation, ChoiceId]


class CountingClock(Clock):
    def __init__(self) -> None:
        self.wall, self.cpu = 0, 0

    @override
    def wall_ns(self) -> int:
        self.wall += 100
        return self.wall

    @override
    def cpu_ns(self) -> int:
        self.cpu += 20
        return self.cpu


class FixedParticipant(Participant[Observation, ChoiceId]):
    def __init__(self, action: ChoiceId) -> None:
        self.action = action

    @override
    def choose(self, observation: Observation, /) -> SelectedAction[ChoiceId]:
        return SelectedAction(self.action)


def test_timer_preserves_results_and_exception_identity() -> None:
    timings = BoundedTimings()
    timer = OperationTimer(CountingClock(), timings)
    value = ChoiceId(1)
    assert timer.measure(Operation.POLICY_DECISION, lambda: value) is value
    problem = ValueError("expected")

    def fail() -> None:
        raise problem

    with pytest.raises(ValueError) as caught:
        timer.measure(Operation.POLICY_DECISION, fail)
    assert caught.value is problem
    (summary,) = timings.snapshot()
    assert summary.count == 2
    assert summary.total_wall_ns == 200
    assert summary.total_cpu_ns == 40


def test_aggregation_has_bounded_windows_and_full_run_totals() -> None:
    timings = BoundedTimings(3)
    assert timings.snapshot() == ()
    for value in range(1, 1001):
        timings.record(Timing(Operation.TRANSITION, value, 1))
    (summary,) = timings.snapshot()
    assert summary.count == 1000
    assert summary.total_wall_ns == sum(range(1, 1001))
    assert summary.total_cpu_ns == 1000
    assert (summary.min_wall_ns, summary.max_wall_ns) == (1, 1000)
    assert summary.recent_wall_ns == (998, 999, 1000)
    assert summary.quantile_ns(0.0) == 998
    assert summary.quantile_ns(0.5) == 999
    assert summary.quantile_ns(0.99) == 1000
    timings.record(Timing(Operation.HISTORY_APPEND, 5, 2))
    timings.record(Timing(Operation.TRANSITION, 1001, 1))
    assert summary.recent_wall_ns == (998, 999, 1000)
    assert len(timings.snapshot()) == 2
    with pytest.raises(ValueError):
        summary.quantile_ns(1.1)


@pytest.mark.parametrize("limit", [0, -1, True])
def test_invalid_sample_limit(limit: int) -> None:
    with pytest.raises(ValueError):
        BoundedTimings(limit)


@pytest.mark.parametrize(("wall", "cpu"), [(-1, 0), (0, -1), (True, 0)])
def test_invalid_durations(wall: int, cpu: int) -> None:
    with pytest.raises(ValueError):
        Timing(Operation.ROUND, wall, cpu)


def test_measured_and_direct_sessions_have_identical_records(
    matrix_specification: MatrixSpecification[ChoiceId],
    session_id: SessionId,
) -> None:
    stores: list[InMemoryHistory[Record]] = []

    def fresh_history() -> InMemoryHistory[Record]:
        store = InMemoryHistory[Record]()
        stores.append(store)
        return store

    environment = MatrixEnvironment(ZeroSumMatrixRules(matrix_specification))
    plan = SessionPlan[MatrixState[ChoiceId], Observation, ChoiceId](
        SessionContext(session_id),
        10,
        environment,
        PlayerPair(FixedParticipant(ChoiceId(0)), FixedParticipant(ChoiceId(2))),
        fresh_history,
        NullRenderer[RuntimeEvent[Observation, ChoiceId]](),
        PlayerPair((), ()),
    )
    direct = plan.run()
    timings = BoundedTimings(2)
    timer = OperationTimer(CountingClock(), timings)
    measured = MeasuredSession(
        plan, timer, PlayerPair(Operation.POLICY_DECISION, Operation.POLICY_DECISION)
    ).run()
    assert direct == measured
    assert stores[0].snapshot() == stores[1].snapshot()
    by_operation = {item.operation: item for item in timings.snapshot()}
    assert by_operation[Operation.ROUND].count == 10
    assert by_operation[Operation.POLICY_DECISION].count == 20
    assert by_operation[Operation.TRANSITION].count == 10
    assert by_operation[Operation.HISTORY_APPEND].count == 10
    assert by_operation[Operation.RENDER].count == 11
    assert all(len(item.recent_wall_ns) <= 2 for item in timings.snapshot())


class CancelParticipant(Participant[Observation, ChoiceId]):
    @override
    def choose(self, observation: Observation, /) -> CancelledDecision:
        return CancelledDecision(CancellationReason.INPUT_CLOSED)


class FailRoundRenderer:
    def render(self, event: RuntimeEvent[Observation, ChoiceId], /) -> None:
        if isinstance(event, Transition):
            raise OSError("delivery failed")


class StageLog(Callback[OperationEvent[RuntimeStage] | RuntimeNotification]):
    def __init__(self) -> None:
        self.stages: list[RuntimeStage] = []

    @override
    def on_event(
        self, event: OperationEvent[RuntimeStage] | RuntimeNotification, /
    ) -> None:
        if isinstance(event, OperationStarted):
            self.stages.append(event.invocation.stage)


def test_cancelled_round_has_no_round_sample_or_pending_span(
    matrix_specification: MatrixSpecification[ChoiceId],
    session_id: SessionId,
) -> None:
    sink = BoundedTimings()
    timing = TimingCallback(CountingClock(), sink, RuntimeStageLabeler())
    callbacks = CallbackDispatcher((timing,))
    participant = CancelParticipant()
    plan = SessionPlan[MatrixState[ChoiceId], Observation, ChoiceId](
        SessionContext(session_id),
        1,
        MatrixEnvironment(ZeroSumMatrixRules(matrix_specification)),
        PlayerPair(participant, participant),
        InMemoryHistory[Record],
        NullRenderer[RuntimeEvent[Observation, ChoiceId]](),
        PlayerPair((), ()),
        callbacks=callbacks,
    )
    report = plan.run()
    assert isinstance(report.outcome, CancelledSession)
    assert report.outcome.progress.completed_rounds == 0
    assert Operation.ROUND not in {sample.operation for sample in sink.snapshot()}
    assert timing.pending_count == 0
    assert callbacks.diagnostics().total_failures == 0


def test_failed_delivery_is_not_a_completed_round_and_preserves_plan_observers(
    matrix_specification: MatrixSpecification[ChoiceId],
    session_id: SessionId,
) -> None:
    sink = BoundedTimings()
    log = StageLog()
    participant = FixedParticipant(ChoiceId(0))
    plan = SessionPlan[MatrixState[ChoiceId], Observation, ChoiceId](
        SessionContext(session_id),
        1,
        MatrixEnvironment(ZeroSumMatrixRules(matrix_specification)),
        PlayerPair(participant, participant),
        InMemoryHistory[Record],
        FailRoundRenderer(),
        PlayerPair((), ()),
        callbacks=CallbackDispatcher((log,)),
    )
    report = MeasuredSession(
        plan,
        OperationTimer(CountingClock(), sink),
        PlayerPair(Operation.POLICY_DECISION, Operation.POLICY_DECISION),
    ).run()
    assert isinstance(report.outcome, FailedSession)
    assert report.outcome.progress.completed_rounds == 1
    by_operation = {sample.operation: sample for sample in sink.snapshot()}
    assert Operation.ROUND not in by_operation
    assert by_operation[Operation.TRANSITION].count == 1
    assert by_operation[Operation.RENDER].count == 2
    assert RuntimeStage.ROUND in log.stages
    assert report.callback_diagnostics.total_failures == 0
