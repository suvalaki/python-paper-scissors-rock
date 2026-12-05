"""Continuous sessions end through participant cancellation or environment ending."""

from collections.abc import Iterator
from dataclasses import dataclass
from itertools import count
from typing import override

from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.transitions import EnvironmentEnding
from game_engine.domain.validation import require_count
from game_engine.duration.base import SessionDuration


@dataclass(frozen=True, slots=True)
class UntilExit(SessionDuration):
    @override
    def numbers(self) -> Iterator[int]:
        return count(1)

    @override
    def boundary(
        self, ending: EnvironmentEnding, *, round_number: int
    ) -> RoundBoundary:
        require_count(round_number, minimum=1, name="round number")
        return ending
