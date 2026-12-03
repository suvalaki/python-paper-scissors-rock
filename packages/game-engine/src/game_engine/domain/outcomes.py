"""Session progress and distinct terminal outcomes."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Literal

from game_engine.domain.decisions import CancellationReason
from game_engine.domain.identities import SessionId
from game_engine.domain.validation import require_count


class CompletionReason(Enum):
    """Distinguish an execution budget from environment termination."""

    ROUND_BUDGET_REACHED = auto()
    ENVIRONMENT_TERMINATED = auto()


class FailureKind(Enum):
    """Closed failure categories at the runtime boundary."""

    INITIALIZATION = auto()
    INVALID_ACTION = auto()
    PARTICIPANT = auto()
    ENVIRONMENT = auto()
    HISTORY = auto()
    FEEDBACK = auto()
    RENDERING = auto()
    COMMUNICATION = auto()
    CLEANUP = auto()
    CALLBACK = auto()
    RUNTIME = auto()


@dataclass(frozen=True, slots=True)
class Failure:
    """Diagnostic information kept separate from player feedback."""

    kind: FailureKind
    message: str

    def __post_init__(self) -> None:
        if not self.message.strip():
            raise ValueError("failure message must not be blank")


@dataclass(frozen=True, slots=True)
class NoProgress:
    """No completed transition exists."""

    @property
    def completed_rounds(self) -> Literal[0]:
        return 0


@dataclass(frozen=True, slots=True)
class RecordedProgress[RecordT]:
    """A non-empty history retains its latest committed record."""

    completed_rounds: int
    last_record: RecordT

    def __post_init__(self) -> None:
        require_count(self.completed_rounds, minimum=1, name="completed_rounds")


type Progress[RecordT] = NoProgress | RecordedProgress[RecordT]


@dataclass(frozen=True, slots=True)
class CompletedSession[RecordT]:
    """A completed session has made progress."""

    session: SessionId
    progress: RecordedProgress[RecordT]
    reason: CompletionReason


@dataclass(frozen=True, slots=True)
class CancelledSession[RecordT]:
    """Cancellation can occur before or after committed transitions."""

    session: SessionId
    progress: Progress[RecordT]
    reason: CancellationReason


@dataclass(frozen=True, slots=True)
class FailedSession[RecordT]:
    """Failure retains committed progress without implying a replay."""

    session: SessionId
    progress: Progress[RecordT]
    failure: Failure


type SessionOutcome[RecordT] = (
    CompletedSession[RecordT] | CancelledSession[RecordT] | FailedSession[RecordT]
)
