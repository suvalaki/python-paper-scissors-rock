"""Participant decisions include explicit cancellation."""

from abc import abstractmethod
from typing import Protocol

from game_engine.domain.decisions import Decision


class Participant[ObservationT, ActionT](Protocol):
    """Provide a choice or cancellation without exposing an input mechanism."""

    @abstractmethod
    def choose(self, observation: ObservationT, /) -> Decision[ActionT]: ...
