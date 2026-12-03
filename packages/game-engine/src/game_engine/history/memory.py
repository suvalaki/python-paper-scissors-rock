"""An append-only session log with bounded-window reads."""

from typing import override

from game_engine.contracts.history.base import HistoryStore
from game_engine.domain.validation import require_count


class InMemoryHistory[RecordT](HistoryStore[RecordT]):
    """Start empty; snapshots never alias the private mutable list."""

    def __init__(self) -> None:
        self._records: list[RecordT] = []

    @override
    def append(self, record: RecordT, /) -> None:
        self._records.append(record)

    @override
    def snapshot(self) -> tuple[RecordT, ...]:
        return tuple(self._records)

    @override
    def tail(self, limit: int, /) -> tuple[RecordT, ...]:
        require_count(limit, minimum=0, name="history limit")
        return tuple(self._records[-limit:]) if limit else ()
