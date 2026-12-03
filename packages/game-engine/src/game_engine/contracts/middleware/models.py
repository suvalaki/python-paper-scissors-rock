"""Shared operation context and completion models independent of callbacks."""

from dataclasses import dataclass
from enum import Enum, StrEnum
from typing import Generic, TypeVar
from uuid import UUID

from game_engine.domain.identities import DecisionId, PlayerId, SessionId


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
# Explicit covariance permits application stage unions; the checker currently
# infers frozen PEP 695 dataclasses as invariant.


@dataclass(frozen=True, slots=True)
class Invocation(Generic[StageT_co]):  # noqa: UP046
    source: UUID
    sequence: int
    stage: StageT_co
    scope: OperationScope


class Completion(StrEnum):
    SUCCESS = "success"
    SKIPPED = "skipped"
