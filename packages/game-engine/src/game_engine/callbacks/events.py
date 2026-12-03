"""Immutable event envelopes expose metadata before commitment and records afterward."""

from dataclasses import dataclass
from enum import Enum
from typing import Generic, TypeVar

from game_engine.contracts.middleware.models import Completion, Invocation, RuntimeStage
from game_engine.domain.transitions import Transition
from game_engine.runtime.results import RunReport

StageT_co = TypeVar("StageT_co", bound=Enum, covariant=True)
# Explicit covariance lets application event unions consume narrower engine stages.
# The current checker infers frozen PEP 695 dataclasses as invariant.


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
