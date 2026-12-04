"""Finite typed datasets expose the engine's read-only history capability."""

from collections.abc import Hashable
from dataclasses import dataclass

from game_engine.contracts.history.base import HistoryReader
from game_engine.domain.validation import require_count


@dataclass(frozen=True, slots=True)
class HistoryExtent:
    record_count: int
    max_consumer_lookback: int
    source_predecessors: int = 0

    def __post_init__(self) -> None:
        for count in (
            self.record_count,
            self.max_consumer_lookback,
            self.source_predecessors,
        ):
            require_count(count, minimum=0, name="history extent")
        if self.max_consumer_lookback != self.record_count:
            raise ValueError("a complete finite artifact retains its declared extent")


@dataclass(frozen=True, slots=True)
class ActionPoint[ActionT: Hashable]:
    ordinal: int
    action: ActionT

    def __post_init__(self) -> None:
        require_count(self.ordinal, minimum=0, name="action ordinal")


@dataclass(frozen=True, slots=True)
class DatasetArtifact[RecordT, ProvenanceT]:
    history: HistoryReader[RecordT]
    extent: HistoryExtent
    provenance: ProvenanceT

    def __post_init__(self) -> None:
        if len(self.history.snapshot()) != self.extent.record_count:
            raise ValueError("reader record count differs from artifact extent")
