"""A shared boundary measures completed round latency across component calls."""

from game_engine.measurement.samples import Operation, Tick
from game_engine.measurement.timing import OperationTimer


class RoundBoundary:
    def __init__(self, timer: OperationTimer) -> None:
        self._timer = timer
        self._start: Tick | None = None

    def begin(self) -> None:
        self._start = self._timer.start()

    def finish(self) -> None:
        start, self._start = self._start, None
        if start is not None:
            self._timer.finish(Operation.ROUND, start)

    def cancel(self) -> None:
        self._start = None
