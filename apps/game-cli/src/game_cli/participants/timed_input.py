"""Measure only the blocking input operation, excluding prompts and parsing."""

from typing import override

from game_cli.contracts.base import TextInput
from game_engine.measurement.samples import Operation
from game_engine.measurement.timing import OperationTimer


class TimedInput(TextInput):
    def __init__(self, source: TextInput, timer: OperationTimer) -> None:
        self._source, self._timer = source, timer

    @override
    def readline(self) -> str:
        return self._timer.measure(Operation.HUMAN_WAIT, self._source.readline)
