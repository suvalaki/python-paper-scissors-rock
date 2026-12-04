"""Required transition delivery and prepared decisions retain their generic types."""

from dataclasses import dataclass

from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.identities import DecisionId
from game_engine.domain.rewards import Reward


@dataclass(frozen=True, slots=True)
class PreparedDecision[StateT, ActionT]:
    decision: DecisionId
    state: StateT
    action: ActionT


@dataclass(frozen=True, slots=True)
class LearningSample[StateT, ActionT]:
    decision: DecisionId
    state: StateT
    action: ActionT
    reward: Reward
    next_state: StateT
    boundary: RoundBoundary
