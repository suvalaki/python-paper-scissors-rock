"""Selected, cancelled, and jointly committed decision data."""

from dataclasses import dataclass
from enum import Enum, auto

from game_engine.domain.identities import DecisionId
from game_engine.domain.players import PlayerPair


class CancellationReason(Enum):
    """Application-visible reasons a participant can cancel."""

    REQUESTED = auto()
    INPUT_CLOSED = auto()
    INTERRUPTED = auto()


@dataclass(frozen=True, slots=True)
class SelectedAction[ActionT]:
    """A participant supplied an action."""

    action: ActionT


@dataclass(frozen=True, slots=True)
class CancelledDecision:
    """A participant cancelled without supplying an action."""

    reason: CancellationReason


type Decision[ActionT] = SelectedAction[ActionT] | CancelledDecision


@dataclass(frozen=True, slots=True)
class JointAction[ActionT]:
    """Both choices committed for the same prospective round."""

    decision: DecisionId
    choices: PlayerPair[ActionT]
