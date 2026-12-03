"""Correlate bounded operation spans independently of gameplay components."""

from dataclasses import dataclass
from enum import Enum
from typing import override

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
    Completion,
    Invocation,
)
from game_engine.domain.validation import require_count
from game_engine.measurement.base import StageLabeler
from game_engine.measurement.samples import Operation, Tick, Timing


@dataclass(frozen=True, slots=True)
class _StartedTiming:
    operation: Operation
    tick: Tick


class TimingCallback[StageT: Enum](
    Callback[OperationEvent[StageT] | RuntimeNotification]
):
    """Dispatcher-owned observer errors never replace the observed operation.

    Span state is removed before reading the finish clock or recording a sample.
    A failed clock or sink therefore cannot strand an invocation in memory.
    Labelers must return the same operation for every event of an invocation.
    """

    def __init__(
        self,
        clock: Clock,
        sink: MeasurementSink[Timing],
        labeler: StageLabeler[StageT],
        pending_limit: int = 128,
    ) -> None:
        require_count(pending_limit, minimum=1, name="pending timing limit")
        self._clock, self._sink, self._labeler = clock, sink, labeler
        self._limit = pending_limit
        self._pending: dict[Invocation[StageT], _StartedTiming] = {}

    @property
    def pending_count(self) -> int:
        """A completed measurement stream must have no open invocations."""
        return len(self._pending)

    @override
    def on_event(self, event: OperationEvent[StageT] | RuntimeNotification, /) -> None:
        if isinstance(event, RuntimeNotification):
            return
        if isinstance(event, OperationStarted):
            self._start(event.invocation)
        else:
            self._finish(event)

    def _tick(self) -> Tick:
        return Tick(self._clock.wall_ns(), self._clock.cpu_ns())

    def _start(self, invocation: Invocation[StageT]) -> None:
        operation = self._labeler.label(invocation)
        if operation is None:
            return
        if invocation in self._pending:
            raise ValueError("timing invocation started more than once")
        if len(self._pending) >= self._limit:
            raise ValueError("pending timing limit exceeded")
        self._pending[invocation] = _StartedTiming(operation, self._tick())

    def _finish(
        self, event: OperationFinished[StageT] | OperationFailed[StageT]
    ) -> None:
        started = self._pending.pop(event.invocation, None)
        if started is None:
            if self._labeler.label(event.invocation) is not None:
                raise ValueError("timing invocation finished without a start")
            return
        if self._discard(event, started.operation):
            return
        end = self._tick()
        self._sink.record(
            Timing(
                started.operation,
                end.wall_ns - started.tick.wall_ns,
                end.cpu_ns - started.tick.cpu_ns,
            )
        )

    @staticmethod
    def _discard(
        event: OperationFinished[StageT] | OperationFailed[StageT], operation: Operation
    ) -> bool:
        if isinstance(event, OperationFinished):
            return event.completion is Completion.SKIPPED
        return operation is Operation.ROUND
