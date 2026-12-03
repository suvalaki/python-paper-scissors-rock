"""State, observation, and transition relationships for an environment."""

from abc import abstractmethod
from typing import Protocol

from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import PlayerId, SessionContext
from game_engine.domain.players import PlayerPair
from game_engine.domain.transitions import Transition


class Environment[StateT, ObservationT, ActionT](Protocol):
    """An environment accepts both choices in one atomic interaction."""

    @property
    @abstractmethod
    def state(self) -> StateT:
        """Return driver-visible state, which may contain private information."""
        ...

    @abstractmethod
    def reset(self, context: SessionContext, /) -> PlayerPair[ObservationT]:
        """Reset a session and return each player's permitted initial view."""
        ...

    @abstractmethod
    def observe(self, player: PlayerId, /) -> ObservationT:
        """Return a snapshot excluding pending choices and opponent secrets."""
        ...

    @abstractmethod
    def step(
        self, actions: JointAction[ActionT], /
    ) -> Transition[ObservationT, ActionT]:
        """Commit a valid joint action; reject invalid or stale actions unchanged."""
        ...
