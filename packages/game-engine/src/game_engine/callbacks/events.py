"""Immutable event envelopes expose metadata before commitment and records afterward."""

from dataclasses import dataclass
from enum import Enum, StrEnum
from typing import Generic, TypeVar
from uuid import UUID

from game_engine.domain.identities import DecisionId, PlayerId, SessionId
from game_engine.domain.transitions import Transition
from game_engine.runtime.results import RunReport


class RuntimeStage(StrEnum):
    SESSION = "session"
    HISTORY_CREATE = "history_create"
    HISTORY_READ = "history_read"
    RESET = "reset"
    DECISION = "decision"
    TRANSITION = "transition"
    HISTORY_APPEND = "history_append"
    FEEDBACK = "feedback"
    RENDER = "render"
    ROUND = "round"
    CLEANUP = "cleanup"


@dataclass(frozen=True, slots=True)
class ApplicationScope:
    """An application operation can precede session creation."""


@dataclass(frozen=True, slots=True)
class SessionScope:
    session: SessionId


@dataclass(frozen=True, slots=True)
class RoundScope:
    decision: DecisionId


@dataclass(frozen=True, slots=True)
class PlayerScope:
    decision: DecisionId
    player: PlayerId


type OperationScope = ApplicationScope | SessionScope | RoundScope | PlayerScope


StageT_co = TypeVar("StageT_co", bound=Enum, covariant=True)
# Explicit covariance lets application event unions consume narrower engine stages.
# The current checker infers frozen PEP 695 dataclasses as invariant.


@dataclass(frozen=True, slots=True)
class Invocation(Generic[StageT_co]):  # noqa: UP046
    source: UUID
    sequence: int
    stage: StageT_co
    scope: OperationScope


class Completion(StrEnum):
    SUCCESS = "success"
    SKIPPED = "skipped"


@dataclass(frozen=True, slots=True)
class OperationStarted(Generic[StageT_co]):  # noqa: UP046
    invocation: Invocation[StageT_co]


@dataclass(frozen=True, slots=True)
class OperationFinished(Generic[StageT_co]):  # noqa: UP046
    invocation: Invocation[StageT_co]
    completion: Completion


@dataclass(frozen=True, slots=True)
class OperationFailed(Generic[StageT_co]):  # noqa: UP046
    invocation: Invocation[StageT_co]
    exception_name: str
    message: str


type OperationEvent[StageT: Enum] = (
    OperationStarted[StageT] | OperationFinished[StageT] | OperationFailed[StageT]
)


@dataclass(frozen=True, slots=True)
class RuntimeNotification:
    """Driver-only notifications are not policy observations or feedback."""


@dataclass(frozen=True, slots=True)
class RoundCommitted[ObservationT, ActionT](RuntimeNotification):
    record: Transition[ObservationT, ActionT]


@dataclass(frozen=True, slots=True)
class SessionEnded[RecordT](RuntimeNotification):
    report: RunReport[RecordT]


type RuntimeCallbackEvent[ObservationT, ActionT] = (
    OperationEvent[RuntimeStage]
    | RoundCommitted[ObservationT, ActionT]
    | SessionEnded[Transition[ObservationT, ActionT]]
)
