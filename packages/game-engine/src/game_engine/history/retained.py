"""Bounded retention has an explicit extent and no complete snapshot capability."""

from collections import deque
from typing import override

from game_engine.contracts.history.retained import RetainedSessionHistory
from game_engine.domain.validation import require_count
from game_engine.history.window import RetainedWindow


class RetainedHistory[RecordT](RetainedSessionHistory[RecordT]):
    def __init__(self, capacity: int) -> None:
        require_count(capacity, minimum=1, name="retained history capacity")
        self._records: deque[RecordT] = deque(maxlen=capacity)
        self._total = 0

    @override
    def append(self, record: RecordT, /) -> None:
        self._records.append(record)
        self._total += 1

    @override
    def tail(self, limit: int, /) -> tuple[RecordT, ...]:
        require_count(limit, minimum=0, name="history limit")
        return tuple(self._records)[-limit:] if limit else ()

    @override
    def window(self) -> RetainedWindow[RecordT]:
        records = tuple(self._records)
        return RetainedWindow(self._total - len(records), self._total, records)
