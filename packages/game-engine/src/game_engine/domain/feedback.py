"""Player-specific lifecycle feedback without driver-private records."""

from dataclasses import dataclass, field
from enum import Enum, auto

from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.identities import DecisionId, PlayerId, SessionId
from game_engine.domain.transitions import Continuing, PlayerTransition
from game_engine.domain.validation import require_count


class SessionEndReason(Enum):
    """Public session-ending categories without private failure diagnostics."""

    ROUND_BUDGET_REACHED = auto()
    ENVIRONMENT_TERMINATED = auto()
    CANCELLED = auto()
    FAILED = auto()


@dataclass(frozen=True, slots=True)
class SessionStarted[ObservationT]:
    """Initialize one player's private context from its observation."""

    session: SessionId
    player: PlayerId
    observation: ObservationT


@dataclass(frozen=True, slots=True)
class RoundCompleted[ObservationT, ActionT]:
    """Reveal only the chosen player's observation and transition data."""

    decision: DecisionId
    player: PlayerId
    transition: PlayerTransition[ObservationT, ActionT]
    boundary: RoundBoundary = field(default_factory=Continuing)


@dataclass(frozen=True, slots=True)
class SessionFinished:
    """Close private context without passing a complete driver history."""

    session: SessionId
    player: PlayerId
    completed_rounds: int
    reason: SessionEndReason

    def __post_init__(self) -> None:
        require_count(self.completed_rounds, minimum=0, name="completed_rounds")


type PolicyFeedback[ObservationT, ActionT] = (
    SessionStarted[ObservationT]
    | RoundCompleted[ObservationT, ActionT]
    | SessionFinished
)
