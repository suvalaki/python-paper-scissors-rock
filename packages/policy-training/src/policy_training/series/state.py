"""Only delivered commitments advance a cursor; uncertain actors stay faulted."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import TypeIs

from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.identities import DecisionId
from game_engine.domain.state import MatrixObservation
from policy_support.tabular.identities import StateId


@dataclass(frozen=True, slots=True)
class UnstartedCursor:
    pass


@dataclass(frozen=True, slots=True)
class ReadyCursor[ActionT: Hashable]:
    index: int
    observation: MatrixObservation[ActionT]
    boundary: RoundBoundary


@dataclass(frozen=True, slots=True)
class PendingCursor[ActionT: Hashable]:
    index: int
    decision: DecisionId
    observation: MatrixObservation[ActionT]
    encoded_state: StateId
    action: ActionT


@dataclass(frozen=True, slots=True)
class FinishedCursor:
    index: int


@dataclass(frozen=True, slots=True)
class FaultedCursor:
    index: int


type CursorState[ActionT: Hashable] = (
    UnstartedCursor
    | ReadyCursor[ActionT]
    | PendingCursor[ActionT]
    | FinishedCursor
    | FaultedCursor
)


def is_pending[ActionT: Hashable](
    state: CursorState[ActionT],
) -> TypeIs[PendingCursor[ActionT]]:
    return isinstance(state, PendingCursor)


def is_ready[ActionT: Hashable](
    state: CursorState[ActionT],
) -> TypeIs[ReadyCursor[ActionT]]:
    return isinstance(state, ReadyCursor)
