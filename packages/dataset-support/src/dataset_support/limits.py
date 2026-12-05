"""Explicit construction guard; it is not a performance target or cache policy."""

from dataclasses import dataclass

from game_engine.domain.validation import require_count


@dataclass(frozen=True, slots=True)
class DatasetLimits:
    max_records: int = 1_000_000

    def __post_init__(self) -> None:
        require_count(self.max_records, minimum=1, name="maximum dataset records")

    def require(self, count: int) -> None:
        require_count(count, minimum=0, name="record count")
        if count > self.max_records:
            raise ValueError("requested records exceed the dataset construction limit")


DEFAULT_LIMITS = DatasetLimits()
