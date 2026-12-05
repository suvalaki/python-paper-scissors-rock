"""A finite positive round budget preserves existing driver semantics."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import override

from game_engine.domain.boundaries import RoundBoundary, classify_round_boundary
from game_engine.domain.transitions import EnvironmentEnding
from game_engine.domain.validation import require_count
from game_engine.duration.base import SessionDuration


@dataclass(frozen=True, slots=True)
class FixedRounds(SessionDuration):
    count: int

    def __post_init__(self) -> None:
        require_count(self.count, minimum=1, name="round budget")

    @override
    def numbers(self) -> Iterator[int]:
        return iter(range(1, self.count + 1))

    @override
    def boundary(
        self, ending: EnvironmentEnding, *, round_number: int
    ) -> RoundBoundary:
        return classify_round_boundary(
            ending, round_number=round_number, round_limit=self.count
        )
