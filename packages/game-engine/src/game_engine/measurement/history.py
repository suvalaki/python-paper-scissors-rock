"""Time appends and reads without taking a new full snapshot per round."""

from typing import override

from game_engine.contracts.history.base import HistoryStore
from game_engine.measurement.samples import Operation
from game_engine.measurement.timing import OperationTimer


class TimedHistory[RecordT](HistoryStore[RecordT]):
    def __init__(self, store: HistoryStore[RecordT], timer: OperationTimer) -> None:
        self._store, self._timer = store, timer

    @override
    def append(self, record: RecordT, /) -> None:
        self._timer.measure(
            Operation.HISTORY_APPEND, lambda: self._store.append(record)
        )

    @override
    def snapshot(self) -> tuple[RecordT, ...]:
        return self._timer.measure(Operation.HISTORY_READ, self._store.snapshot)

    @override
    def tail(self, limit: int, /) -> tuple[RecordT, ...]:
        return self._timer.measure(
            Operation.HISTORY_READ, lambda: self._store.tail(limit)
        )
