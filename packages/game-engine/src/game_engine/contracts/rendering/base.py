"""Typed presentation without terminal dependencies."""

from abc import abstractmethod
from typing import Protocol


class Renderer[EventT](Protocol):
    """Present a public event without mutating it."""

    @abstractmethod
    def render(self, event: EventT, /) -> None: ...
