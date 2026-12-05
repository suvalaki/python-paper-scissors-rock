"""Separate read/write capabilities and their combined store contract."""

from abc import abstractmethod
from typing import Protocol


class HistoryReader[RecordT](Protocol):
    """Read completed records without granting mutation rights."""

    @abstractmethod
    def snapshot(self) -> tuple[RecordT, ...]:
        """Return completed records in append order."""
        ...

    @abstractmethod
    def tail(self, limit: int, /) -> tuple[RecordT, ...]:
        """Return at most limit latest records; zero is empty, negatives invalid."""
        ...


class HistoryWriter[RecordT](Protocol):
    """Append a completed record without replacing prior records."""

    @abstractmethod
    def append(self, record: RecordT, /) -> None: ...


class SessionHistory[RecordT](Protocol):
    """Runtime storage needs append/tail, without promising full retention."""

    @abstractmethod
    def append(self, record: RecordT, /) -> None: ...

    @abstractmethod
    def tail(self, limit: int, /) -> tuple[RecordT, ...]: ...


class HistoryStore[RecordT](
    HistoryReader[RecordT], HistoryWriter[RecordT], SessionHistory[RecordT], Protocol
):
    """The full store reads and writes the same record type."""
