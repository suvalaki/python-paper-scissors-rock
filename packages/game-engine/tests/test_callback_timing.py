"""Observer failures and malformed lifecycle streams cannot affect game calls."""

import asyncio
from enum import StrEnum
from typing import override
from uuid import UUID

import pytest

from game_engine.callbacks.dispatcher import CallbackDispatcher
from game_engine.callbacks.events import (
    OperationEvent,
    OperationFailed,
    OperationFinished,
    OperationStarted,
    RuntimeNotification,
)
from game_engine.contracts.callbacks.base import Callback
from game_engine.contracts.measurement.base import Clock, MeasurementSink
from game_engine.contracts.middleware.models import (
    ApplicationScope,
    Completion,
    Invocation,
    PlayerScope,
    RuntimeStage,
)
from game_engine.domain.identities import DecisionId, PlayerId, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.base import StageLabeler
from game_engine.measurement.callback import TimingCallback
from game_engine.measurement.labels import RuntimeStageLabeler
from game_engine.measurement.samples import Operation, Timing
from game_engine.measurement.timing import OperationTimer
from game_engine.middleware.callbacks import CallbackMiddleware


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


class FaultClock(Clock):
    def __init__(self, failed_read: int, error: BaseException) -> None:
        self.failed_read, self.error = failed_read, error
        self.reads = 0

    def _read(self) -> int:
        self.reads += 1
        if self.reads == self.failed_read:
            raise self.error
        return self.reads * 100

    @override
    def wall_ns(self) -> int:
        return self._read()

    @override
    def cpu_ns(self) -> int:
        return self._read()


class FaultSink(MeasurementSink[Timing]):
    def __init__(self, error: BaseException) -> None:
        self.error = error

    @override
    def record(self, sample: Timing, /) -> None:
        raise self.error


def invocation(stage: RuntimeStage, sequence: int = 1) -> Invocation[RuntimeStage]:
    return Invocation(UUID(int=1), sequence, stage, ApplicationScope())


@pytest.mark.parametrize("failed_read", [1, 2, 3, 4])
def test_broken_clock_preserves_results_and_drains_spans(failed_read: int) -> None:
    sink = BoundedTimings()
    callback = TimingCallback(
        FaultClock(failed_read, OSError("clock unavailable")),
        sink,
        RuntimeStageLabeler(),
    )
    callbacks = CallbackDispatcher[OperationEvent[RuntimeStage]]((callback,))
    result = object()
    assert (
        CallbackMiddleware(callbacks).call(
            RuntimeStage.RESET, ApplicationScope(), lambda: result
        )
        is result
    )
    assert callbacks.diagnostics().total_failures >= 1
    assert callback.pending_count == 0
    assert sink.snapshot() == ()


@pytest.mark.parametrize("failed_read", [1, 2, 3, 4])
def test_broken_clock_preserves_original_exception(failed_read: int) -> None:
    original = ValueError("game failed")
    timer = OperationTimer(
        FaultClock(failed_read, OSError("clock unavailable")), BoundedTimings()
    )

    def fail() -> None:
        raise original

    with pytest.raises(ValueError) as caught:
        timer.measure(Operation.RESET, fail)
    assert caught.value is original
    assert timer.diagnostics().total_failures >= 1


def test_sink_failure_preserves_results_and_is_visible() -> None:
    timer = OperationTimer(CountingClock(), FaultSink(OSError("sink unavailable")))
    result = object()
    assert timer.measure(Operation.RENDER, lambda: result) is result
    assert timer.diagnostics().total_failures == 1


def test_sink_failure_drains_correlation_before_recording() -> None:
    timing = TimingCallback(
        CountingClock(), FaultSink(OSError("sink unavailable")), RuntimeStageLabeler()
    )
    callbacks = CallbackDispatcher[OperationEvent[RuntimeStage]]((timing,))
    event = invocation(RuntimeStage.RESET)
    callbacks.publish(OperationStarted(event))
    callbacks.publish(OperationFinished(event, Completion.SUCCESS))
    assert timing.pending_count == 0
    assert callbacks.diagnostics().total_failures == 1


@pytest.mark.parametrize(
    "original", [KeyboardInterrupt(), SystemExit(7), asyncio.CancelledError()]
)
def test_sink_control_cannot_replace_original_control(original: BaseException) -> None:
    secondary = SystemExit(9)
    timer = OperationTimer(CountingClock(), FaultSink(secondary))

    def fail() -> None:
        raise original

    with pytest.raises(type(original)) as caught:
        timer.measure(Operation.RENDER, fail)
    assert caught.value is original
    assert timer.diagnostics().total_failures == 1


def test_successful_call_propagates_sink_process_control() -> None:
    error = asyncio.CancelledError()
    timer = OperationTimer(CountingClock(), FaultSink(error))
    with pytest.raises(asyncio.CancelledError) as caught:
        timer.measure(Operation.RENDER, lambda: None)
    assert caught.value is error


class InterruptStart(Callback[OperationEvent[RuntimeStage]]):
    def __init__(self, error: BaseException) -> None:
        self.error = error

    @override
    def on_event(self, event: OperationEvent[RuntimeStage], /) -> None:
        if isinstance(event, OperationStarted):
            raise self.error


def test_start_control_attempts_terminal_event_and_closes_timing() -> None:
    timing = TimingCallback(CountingClock(), BoundedTimings(), RuntimeStageLabeler())
    error = KeyboardInterrupt()
    callbacks = CallbackDispatcher[OperationEvent[RuntimeStage]](
        (timing, InterruptStart(error))
    )
    calls: list[None] = []
    with pytest.raises(KeyboardInterrupt) as caught:
        CallbackMiddleware(callbacks).call(
            RuntimeStage.RESET, ApplicationScope(), lambda: calls.append(None)
        )
    assert caught.value is error
    assert calls == []
    assert timing.pending_count == 0


def test_overlapping_invocations_are_correlated_by_identity() -> None:
    sink = BoundedTimings()
    timing = TimingCallback(CountingClock(), sink, RuntimeStageLabeler())
    first = invocation(RuntimeStage.RESET, 1)
    second = invocation(RuntimeStage.TRANSITION, 2)
    timing.on_event(OperationStarted(first))
    timing.on_event(OperationStarted(second))
    timing.on_event(OperationFinished(first, Completion.SUCCESS))
    timing.on_event(OperationFinished(second, Completion.SUCCESS))
    by_operation = {sample.operation: sample for sample in sink.snapshot()}
    assert by_operation[Operation.RESET].total_wall_ns == 200
    assert by_operation[Operation.TRANSITION].total_wall_ns == 200
    assert timing.pending_count == 0


def test_equal_sequences_from_distinct_sources_do_not_collide() -> None:
    sink = BoundedTimings()
    timing = TimingCallback(CountingClock(), sink, RuntimeStageLabeler())
    first = invocation(RuntimeStage.RESET)
    second = Invocation(UUID(int=2), 1, RuntimeStage.RESET, ApplicationScope())
    for event in (first, second):
        timing.on_event(OperationStarted(event))
    for event in (second, first):
        timing.on_event(OperationFinished(event, Completion.SUCCESS))
    (summary,) = sink.snapshot()
    assert summary.count == 2
    assert summary.recent_wall_ns == (100, 300)
    assert timing.pending_count == 0


@pytest.mark.parametrize("completion", list(Completion))
def test_only_successful_rounds_record_latency(completion: Completion) -> None:
    sink = BoundedTimings()
    timing = TimingCallback(CountingClock(), sink, RuntimeStageLabeler())
    event = invocation(RuntimeStage.ROUND)
    timing.on_event(OperationStarted(event))
    timing.on_event(OperationFinished(event, completion))
    assert timing.pending_count == 0
    assert len(sink.snapshot()) == int(completion is Completion.SUCCESS)


def test_failed_round_is_discarded_and_other_failure_is_timed() -> None:
    sink = BoundedTimings()
    timing = TimingCallback(CountingClock(), sink, RuntimeStageLabeler())
    for stage in (RuntimeStage.ROUND, RuntimeStage.RESET):
        event = invocation(stage)
        timing.on_event(OperationStarted(event))
        timing.on_event(OperationFailed(event, "ValueError", "failed"))
    (summary,) = sink.snapshot()
    assert summary.operation is Operation.RESET
    assert summary.count == 1
    assert timing.pending_count == 0


def test_pending_spans_are_bounded_and_malformed_events_are_visible() -> None:
    timing = TimingCallback(
        CountingClock(), BoundedTimings(), RuntimeStageLabeler(), pending_limit=1
    )
    callbacks = CallbackDispatcher[OperationEvent[RuntimeStage]]((timing,))
    first = invocation(RuntimeStage.RESET, 1)
    rejected = invocation(RuntimeStage.RESET, 2)
    callbacks.publish(OperationStarted(first))
    callbacks.publish(OperationStarted(first))
    callbacks.publish(OperationStarted(rejected))
    assert timing.pending_count == 1
    callbacks.publish(OperationFinished(rejected, Completion.SUCCESS))
    callbacks.publish(OperationFinished(first, Completion.SUCCESS))
    callbacks.publish(OperationFinished(first, Completion.SUCCESS))
    assert timing.pending_count == 0
    assert callbacks.diagnostics().total_failures == 4


def test_player_scope_selects_declared_participant_operation() -> None:
    decision = DecisionId(SessionId(UUID(int=2)), 1)
    labeler = RuntimeStageLabeler(
        PlayerPair(Operation.HUMAN_DECISION, Operation.POLICY_DECISION)
    )
    first = Invocation(
        UUID(int=1), 1, RuntimeStage.DECISION, PlayerScope(decision, PlayerId.FIRST)
    )
    second = Invocation(
        UUID(int=1), 2, RuntimeStage.DECISION, PlayerScope(decision, PlayerId.SECOND)
    )
    assert labeler.label(first) is Operation.HUMAN_DECISION
    assert labeler.label(second) is Operation.POLICY_DECISION
    with pytest.raises(ValueError, match="player scope"):
        labeler.label(invocation(RuntimeStage.DECISION))


class ApplicationStage(StrEnum):
    LOAD = "load"
    OMIT = "omit"


class ApplicationLabeler(StageLabeler[ApplicationStage]):
    @override
    def label(self, event: Invocation[ApplicationStage], /) -> Operation | None:
        if event.stage is ApplicationStage.LOAD:
            return Operation.CONFIGURATION
        return None


def test_custom_stage_labels_and_notifications_compose() -> None:
    sink = BoundedTimings()
    timing = TimingCallback(CountingClock(), sink, ApplicationLabeler())
    callbacks = CallbackDispatcher[OperationEvent[ApplicationStage]]((timing,))
    middleware = CallbackMiddleware(callbacks)
    for stage in ApplicationStage:
        middleware.call(stage, ApplicationScope(), lambda: None)
    timing.on_event(RuntimeNotification())
    (summary,) = sink.snapshot()
    assert summary.operation is Operation.CONFIGURATION
    assert callbacks.diagnostics().total_failures == 0


@pytest.mark.parametrize("limit", [0, -1, True])
def test_invalid_pending_limit(limit: int) -> None:
    with pytest.raises(ValueError, match="pending timing limit"):
        TimingCallback(CountingClock(), BoundedTimings(), RuntimeStageLabeler(), limit)
