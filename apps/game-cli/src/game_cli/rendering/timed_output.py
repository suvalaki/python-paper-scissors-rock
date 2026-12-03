"""Separate output and flush costs from the surrounding formatting time."""

from typing import override

from game_cli.contracts.base import TextOutput
from game_engine.measurement.samples import Operation
from game_engine.measurement.timing import OperationTimer


class TimedOutput(TextOutput):
    def __init__(self, output: TextOutput, timer: OperationTimer) -> None:
        self._output, self._timer = output, timer

    @override
    def write(self, text: str, /) -> int:
        return self._timer.measure(Operation.OUTPUT, lambda: self._output.write(text))

    @override
    def flush(self) -> None:
        self._timer.measure(Operation.OUTPUT, self._output.flush)
