"""A participant gate grants a round or returns a normal cancellation."""

from abc import abstractmethod
from dataclasses import dataclass
from typing import Protocol

from game_engine.domain.decisions import CancelledDecision


@dataclass(frozen=True, slots=True)
class RoundAllowed:
    """The controlled participant may choose for this round."""


type RoundPermission = RoundAllowed | CancelledDecision


class RoundGate(Protocol):
    @abstractmethod
    def wait(self) -> RoundPermission: ...
