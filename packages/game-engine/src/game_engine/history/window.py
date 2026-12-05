"""A retained window explicitly records which earlier records were evicted."""

from dataclasses import dataclass

from game_engine.domain.validation import require_count


@dataclass(frozen=True, slots=True)
class RetainedWindow[RecordT]:
    start_ordinal: int
    total_records: int
    records: tuple[RecordT, ...]

    def __post_init__(self) -> None:
        require_count(self.start_ordinal, minimum=0, name="retained start ordinal")
        require_count(self.total_records, minimum=0, name="total record count")
        if not isinstance(self.records, tuple):
            raise TypeError("retained records must be an immutable tuple")
        if self.start_ordinal + len(self.records) != self.total_records:
            raise ValueError("retained extent must account for every appended record")
