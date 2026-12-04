"""Meaningful policy phases carry only their valid bounded context."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import TypeIs

from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.state import MatrixObservation
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import PreparedDecision


@dataclass(frozen=True, slots=True)
class PolicyContext[ActionT: Hashable]:
    observation: MatrixObservation[ActionT]
    state: StateId


@dataclass(frozen=True, slots=True)
class Idle:
    pass


@dataclass(frozen=True, slots=True)
class Faulted:
    pass


@dataclass(frozen=True, slots=True)
class Ready[ActionT: Hashable]:
    context: PolicyContext[ActionT]


@dataclass(frozen=True, slots=True)
class Chosen[ActionT: Hashable]:
    context: PolicyContext[ActionT]
    prepared: PreparedDecision[StateId, ActionT]


@dataclass(frozen=True, slots=True)
class Ended[ActionT: Hashable]:
    context: PolicyContext[ActionT]
    boundary: RoundBoundary


type PolicyPhase[ActionT: Hashable] = (
    Idle | Faulted | Ready[ActionT] | Chosen[ActionT] | Ended[ActionT]
)


def is_live[ActionT: Hashable](
    phase: PolicyPhase[ActionT],
) -> TypeIs[Ready[ActionT] | Chosen[ActionT]]:
    return isinstance(phase, (Ready, Chosen))


def is_chosen[ActionT: Hashable](
    phase: PolicyPhase[ActionT],
) -> TypeIs[Chosen[ActionT]]:
    return isinstance(phase, Chosen)
