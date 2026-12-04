"""An immutable collection implementing the engine's read-only history capability."""

from dataclasses import dataclass
from typing import override

from game_engine.contracts.history.base import HistoryReader
from game_engine.domain.validation import require_count


@dataclass(frozen=True, slots=True)
class FrozenHistory[RecordT](HistoryReader[RecordT]):
    """Preserve a finite tuple; callers own immutability of individual records."""

    records: tuple[RecordT, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.records, tuple):
            raise TypeError("dataset records must be an immutable tuple")

    @override
    def snapshot(self) -> tuple[RecordT, ...]:
        return self.records

    @override
    def tail(self, limit: int, /) -> tuple[RecordT, ...]:
        require_count(limit, minimum=0, name="history limit")
        return self.records[-limit:] if limit else ()
