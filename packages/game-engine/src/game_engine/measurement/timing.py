"""Measure typed operations without changing their return values."""

from collections.abc import Callable

from game_engine.contracts.measurement.base import Clock, MeasurementSink
from game_engine.measurement.samples import Operation, Tick, Timing


class OperationTimer:
    def __init__(self, clock: Clock, sink: MeasurementSink[Timing]) -> None:
        self._clock = clock
        self._sink = sink

    def start(self) -> Tick:
        return Tick(self._clock.wall_ns(), self._clock.cpu_ns())

    def finish(self, operation: Operation, start: Tick) -> None:
        wall, cpu = self._clock.wall_ns(), self._clock.cpu_ns()
        self._sink.record(Timing(operation, wall - start.wall_ns, cpu - start.cpu_ns))

    def measure[ResultT](
        self, operation: Operation, call: Callable[[], ResultT]
    ) -> ResultT:
        start = self.start()
        try:
            return call()
        finally:
            self.finish(operation, start)
