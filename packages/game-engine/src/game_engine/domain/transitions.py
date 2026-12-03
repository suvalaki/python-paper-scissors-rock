"""Completed transitions and explicit environment-ending variants."""

from dataclasses import dataclass

from game_engine.domain.identities import DecisionId
from game_engine.domain.players import PlayerPair
from game_engine.domain.rewards import Reward


@dataclass(frozen=True, slots=True)
class Continuing:
    """The environment has further valid interaction steps."""


@dataclass(frozen=True, slots=True)
class Terminated:
    """The rules have reached a terminal environment state."""


type EnvironmentEnding = Continuing | Terminated


@dataclass(frozen=True, slots=True)
class PlayerTransition[ObservationT, ActionT]:
    """One player's permitted view of a completed interaction."""

    before: ObservationT
    action: ActionT
    reward: Reward
    after: ObservationT


@dataclass(frozen=True, slots=True)
class Transition[ObservationT, ActionT]:
    """The driver's complete record; policies receive only their own view."""

    decision: DecisionId
    players: PlayerPair[PlayerTransition[ObservationT, ActionT]]
    ending: EnvironmentEnding
