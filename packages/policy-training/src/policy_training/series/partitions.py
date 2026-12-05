"""Chronological half-open intervals permit explicit gaps and prohibit overlap."""

from dataclasses import dataclass
from enum import Enum

from game_engine.domain.validation import require_count


class HeldOutPartition(Enum):
    VALIDATION = "validation"
    TEST = "test"


@dataclass(frozen=True, slots=True)
class SeriesSlice:
    start: int
    stop: int

    def __post_init__(self) -> None:
        require_count(self.start, minimum=0, name="slice start")
        require_count(self.stop, minimum=1, name="slice stop")
        if self.stop <= self.start:
            raise ValueError("a series slice must be nonempty")

    @property
    def length(self) -> int:
        return self.stop - self.start


@dataclass(frozen=True, slots=True)
class ChronologicalPartitions:
    train: SeriesSlice
    validation: SeriesSlice
    test: SeriesSlice

    def __post_init__(self) -> None:
        if (
            self.train.stop > self.validation.start
            or self.validation.stop > self.test.start
        ):
            raise ValueError(
                "train, validation and test ranges must be chronological and disjoint"
            )

    def held_out(self, partition: HeldOutPartition) -> SeriesSlice:
        return {
            HeldOutPartition.VALIDATION: self.validation,
            HeldOutPartition.TEST: self.test,
        }[partition]

    def require_extent(self, length: int, rounds: int) -> None:
        require_count(length, minimum=0, name="source length")
        require_count(rounds, minimum=1, name="segment rounds")
        if self.test.stop > length:
            raise ValueError("partition exceeds source extent")
        if any(
            part.length % rounds for part in (self.train, self.validation, self.test)
        ):
            raise ValueError(
                "initial dataset collection requires complete equal-sized segments"
            )
