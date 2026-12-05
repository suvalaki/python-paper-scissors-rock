"""A duration declares round enumeration and factual round boundaries."""

from abc import abstractmethod
from collections.abc import Iterator
from typing import Protocol

from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.transitions import EnvironmentEnding


class SessionDuration(Protocol):
    @abstractmethod
    def numbers(self) -> Iterator[int]: ...

    @abstractmethod
    def boundary(
        self, ending: EnvironmentEnding, *, round_number: int
    ) -> RoundBoundary: ...
