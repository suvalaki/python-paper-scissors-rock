"""A callback-backed convenience for measuring standalone typed operations."""

from collections.abc import Callable
from enum import Enum

from game_engine.callbacks.diagnostics import CallbackDiagnostics
from game_engine.callbacks.dispatcher import CallbackDispatcher
from game_engine.callbacks.events import (
    OperationEvent,
)
from game_engine.contracts.measurement.base import Clock, MeasurementSink
from game_engine.contracts.middleware.models import ApplicationScope
from game_engine.measurement.base import StageLabeler
from game_engine.measurement.callback import TimingCallback
from game_engine.measurement.operation_labeler import OperationLabeler
from game_engine.measurement.samples import Operation, Timing
from game_engine.middleware.callbacks import CallbackMiddleware


class OperationTimer:
    def __init__(self, clock: Clock, sink: MeasurementSink[Timing]) -> None:
        self._clock, self._sink = clock, sink
        self._callbacks = CallbackDispatcher[OperationEvent[Operation]](
            (self.callback(OperationLabeler()),)
        )
        self._middleware = CallbackMiddleware(self._callbacks)

    def callback[StageT: Enum](
        self, labeler: StageLabeler[StageT], pending_limit: int = 128
    ) -> TimingCallback[StageT]:
        """Create an observer for the same clock and measurement destination."""
        return TimingCallback(self._clock, self._sink, labeler, pending_limit)

    def diagnostics(self) -> CallbackDiagnostics:
        return self._callbacks.diagnostics()

    def measure[ResultT](
        self, operation: Operation, call: Callable[[], ResultT]
    ) -> ResultT:
        return self._middleware.call(operation, ApplicationScope(), call)
