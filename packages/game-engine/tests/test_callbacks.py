"""Lifecycle observation is typed, bounded, and independent of game correctness."""

import asyncio
import logging
from dataclasses import dataclass, field, replace
from typing import override

import pytest

from game_engine.callbacks.dispatcher import CallbackDispatcher
from game_engine.callbacks.events import (
    OperationFailed,
    OperationFinished,
    OperationStarted,
    RoundCommitted,
    RuntimeCallbackEvent,
    SessionEnded,
)
from game_engine.callbacks.logging import LoggingCallback
from game_engine.contracts.callbacks.base import Callback
from game_engine.contracts.lifecycle.base import SessionResource
from game_engine.contracts.middleware.models import RuntimeStage
from game_engine.contracts.participants.base import Participant
from game_engine.domain.choices import ChoiceId
from game_engine.domain.decisions import SelectedAction
from game_engine.domain.identities import SessionContext, SessionId
from game_engine.domain.outcomes import CompletedSession, FailureKind
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation, MatrixState
from game_engine.domain.transitions import Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.rendering.null import NullRenderer
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.results import RuntimeEvent
from game_engine.runtime.session import SessionPlan

type Observation = MatrixObservation[ChoiceId]
type Record = Transition[Observation, ChoiceId]
type Event = RuntimeCallbackEvent[Observation, ChoiceId]
type Plan = SessionPlan[MatrixState[ChoiceId], Observation, ChoiceId]


@dataclass
class FixedParticipant(Participant[Observation, ChoiceId]):
    @override
    def choose(self, observation: Observation, /) -> SelectedAction[ChoiceId]:
        return SelectedAction(ChoiceId(0))


@dataclass
class EventLog(Callback[Event]):
    events: list[Event] = field(default_factory=list)

    @override
    def on_event(self, event: Event, /) -> None:
        self.events.append(event)


class BrokenTextError(Exception):
    @override
    def __str__(self) -> str:
        raise RuntimeError("broken exception text")


@dataclass
class FailedObserver(Callback[Event]):
    error: BaseException

    @override
    def on_event(self, event: Event, /) -> None:
        raise self.error


@dataclass
class InterruptStage(Callback[Event]):
    stage: RuntimeStage
    error: BaseException
    event_type: (
        type[OperationStarted[RuntimeStage]] | type[OperationFinished[RuntimeStage]]
    )

    @override
    def on_event(self, event: Event, /) -> None:
        if (
            isinstance(event, (OperationStarted, OperationFinished))
            and isinstance(event, self.event_type)
            and event.invocation.stage is self.stage
        ):
            raise self.error


@dataclass
class CloseLog(SessionResource):
    name: str
    calls: list[str]
    error: BaseException | None = None

    @override
    def close(self) -> None:
        self.calls.append(self.name)
        if self.error is not None:
            raise self.error


@dataclass
class ReentrantObserver(Callback[Event]):
    plan: Plan | None = None
    attempted: bool = False

    @override
    def on_event(self, event: Event, /) -> None:
        if (
            isinstance(event, OperationStarted)
            and event.invocation.stage is RuntimeStage.ROUND
            and not self.attempted
        ):
            self.attempted = True
            assert self.plan is not None
            self.plan.run()


class ReenterOnEnd(ReentrantObserver):
    @override
    def on_event(self, event: Event, /) -> None:
        if isinstance(event, SessionEnded) and not self.attempted:
            self.attempted = True
            assert self.plan is not None
            self.plan.run()


@dataclass
class InterruptEnd(Callback[Event]):
    error: BaseException

    @override
    def on_event(self, event: Event, /) -> None:
        if isinstance(event, SessionEnded):
            raise self.error


@pytest.fixture
def plan(
    matrix_specification: MatrixSpecification[ChoiceId], session_id: SessionId
) -> Plan:
    participant = FixedParticipant()
    return SessionPlan(
        SessionContext(session_id),
        2,
        MatrixEnvironment(ZeroSumMatrixRules(matrix_specification)),
        PlayerPair(participant, participant),
        InMemoryHistory[Record],
        NullRenderer[RuntimeEvent[Observation, ChoiceId]](),
        PlayerPair((), ()),
    )


def test_typed_events_bracket_stages_and_commit_before_delivery(plan: Plan) -> None:
    log = EventLog()
    result = replace(plan, callbacks=CallbackDispatcher((log,))).run()
    assert isinstance(result.outcome, CompletedSession)
    assert isinstance(log.events[0], OperationStarted)
    assert log.events[0].invocation.stage is RuntimeStage.SESSION
    assert isinstance(log.events[-1], SessionEnded)
    started = [
        event.invocation for event in log.events if isinstance(event, OperationStarted)
    ]
    finished = [
        event.invocation for event in log.events if isinstance(event, OperationFinished)
    ]
    assert set(started) == set(finished)
    assert len(started) == len(set(started))
    assert [
        event.record.decision.round_number
        for event in log.events
        if isinstance(event, RoundCommitted)
    ] == [1, 2]
    for committed in (
        event for event in log.events if isinstance(event, RoundCommitted)
    ):
        index = log.events.index(committed)
        transition = log.events[index - 1]
        append = log.events[index + 1]
        assert isinstance(transition, OperationFinished)
        assert transition.invocation.stage is RuntimeStage.TRANSITION
        assert isinstance(append, OperationStarted)
        assert append.invocation.stage is RuntimeStage.HISTORY_APPEND
    # Before commitment, event payloads contain identities and stages, never choices.
    assert all(not hasattr(event, "record") for event in log.events[:7])


@pytest.mark.parametrize(
    "error",
    [OSError("logging unavailable"), BrokenTextError(), ValueError("x" * 10000)],
)
def test_observer_faults_are_bounded_and_do_not_veto_rounds(
    plan: Plan, error: Exception
) -> None:
    log = EventLog()
    callbacks = CallbackDispatcher[Event]((FailedObserver(error), log), failure_limit=2)
    report = replace(plan, callbacks=callbacks).run()
    assert isinstance(report.outcome, CompletedSession)
    assert len(log.events) > 2
    assert report.diagnostics == ()
    assert len(report.callback_diagnostics.failures) == 2
    assert report.callback_diagnostics.dropped == len(log.events) - 2
    assert all(
        f.kind is FailureKind.CALLBACK and len(f.message) <= 1024
        for f in report.callback_diagnostics.failures
    )


@pytest.mark.parametrize(
    "stage",
    [
        RuntimeStage.SESSION,
        RuntimeStage.HISTORY_CREATE,
        RuntimeStage.RESET,
        RuntimeStage.DECISION,
        RuntimeStage.TRANSITION,
        RuntimeStage.HISTORY_APPEND,
        RuntimeStage.RENDER,
        RuntimeStage.CLEANUP,
    ],
)
@pytest.mark.parametrize("event_type", [OperationStarted, OperationFinished])
def test_control_callbacks_preserve_first_error_and_attempt_all_closes(
    plan: Plan,
    stage: RuntimeStage,
    event_type: type[OperationStarted[RuntimeStage]]
    | type[OperationFinished[RuntimeStage]],
) -> None:
    calls: list[str] = []
    original = KeyboardInterrupt("observer interrupted")
    log = EventLog()
    callbacks = CallbackDispatcher[Event](
        (InterruptStage(stage, original, event_type), log)
    )
    # Session completion follows cleanup; earlier cleanup errors legitimately win.
    secondary = (
        None
        if stage is RuntimeStage.SESSION and event_type is OperationFinished
        else SystemExit(6)
    )
    resources = (CloseLog("first", calls, secondary), CloseLog("second", calls))
    configured = replace(plan, callbacks=callbacks, resources=resources)
    with pytest.raises(KeyboardInterrupt) as caught:
        configured.run()
    assert caught.value is original
    assert calls == ["second", "first"]
    assert isinstance(log.events[-1], SessionEnded)
    # Fan-out reaches the log despite the first observer's process-control exception.
    assert any(
        isinstance(event, (OperationStarted, OperationFinished))
        and isinstance(event, event_type)
        and event.invocation.stage is stage
        for event in log.events
    )


def test_control_after_transition_preserves_committed_progress(plan: Plan) -> None:
    log = EventLog()
    callbacks = CallbackDispatcher[Event](
        (
            InterruptStage(
                RuntimeStage.TRANSITION, asyncio.CancelledError(), OperationFinished
            ),
            log,
        )
    )
    with pytest.raises(asyncio.CancelledError):
        replace(plan, callbacks=callbacks).run()
    ended = log.events[-1]
    assert isinstance(ended, SessionEnded)
    assert ended.report.outcome.progress.completed_rounds == 1
    assert plan.environment.state.completed_rounds == 1
    assert any(
        isinstance(event, OperationFailed)
        and event.invocation.stage is RuntimeStage.SESSION
        for event in log.events
    )


def test_resources_are_closed_once_by_identity_and_cannot_be_reused(plan: Plan) -> None:
    calls: list[str] = []
    resource = CloseLog("shared", calls)
    owned = replace(plan, resources=(resource, resource))
    assert isinstance(owned.run().outcome, CompletedSession)
    with pytest.raises(RuntimeError, match="only run once"):
        owned.run()
    assert calls == ["shared"]


def test_invalid_budget_still_closes_resources(plan: Plan) -> None:
    calls: list[str] = []
    with pytest.raises(ValueError, match="round budget"):
        replace(plan, rounds=0, resources=(CloseLog("closed", calls),)).run()
    assert calls == ["closed"]


def test_ordinary_close_failure_does_not_skip_later_resources(plan: Plan) -> None:
    calls: list[str] = []
    report = replace(
        plan,
        resources=(
            CloseLog("first", calls),
            CloseLog("second", calls, OSError("close failed")),
        ),
    ).run()
    assert isinstance(report.outcome, CompletedSession)
    assert calls == ["second", "first"]
    assert [failure.kind for failure in report.diagnostics] == [FailureKind.CLEANUP]


def test_logging_uses_same_callback_interface(
    plan: Plan, caplog: pytest.LogCaptureFixture
) -> None:
    callback = LoggingCallback[Event](
        logging.getLogger("game.callbacks"), lambda event: type(event).__name__
    )
    with caplog.at_level(logging.INFO):
        report = replace(plan, callbacks=CallbackDispatcher((callback,))).run()
    assert isinstance(report.outcome, CompletedSession)
    assert "RoundCommitted" in caplog.text
    assert "SessionEnded" in caplog.text


def test_callback_failure_limit_is_validated() -> None:
    with pytest.raises(ValueError):
        CallbackDispatcher[Event]((), failure_limit=0)


def test_session_ended_control_propagates_after_exactly_once_cleanup(
    plan: Plan,
) -> None:
    calls: list[str] = []
    error = SystemExit(7)
    configured = replace(
        plan,
        resources=(CloseLog("closed", calls),),
        callbacks=CallbackDispatcher((InterruptEnd(error),)),
    )
    with pytest.raises(SystemExit) as caught:
        configured.run()
    assert caught.value is error
    assert calls == ["closed"]


@pytest.mark.parametrize("observer", [ReentrantObserver(), ReenterOnEnd()])
def test_reentrant_plan_use_is_rejected_without_resetting_live_environment(
    plan: Plan, observer: ReentrantObserver
) -> None:
    observer.plan = replace(plan, callbacks=CallbackDispatcher((observer,)))
    report = observer.plan.run()
    assert isinstance(report.outcome, CompletedSession)
    assert report.outcome.progress.completed_rounds == 2
    assert report.callback_diagnostics.total_failures == 1
    assert "already running" in report.callback_diagnostics.failures[0].message
    # Resource-free plans remain reusable after the first run exits.
    assert isinstance(observer.plan.run().outcome, CompletedSession)
