"""Collection participants expose required delivery independently of observers."""

from collections.abc import Hashable
from typing import Protocol

from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.identities import DecisionId
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import PlayerTransition
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import LearningSample
from policy_support.tabular.shape import TableShape
from policy_training.stages import TrainingStage


class CollectionActor[ActionT: Hashable](Protocol):
    @property
    def delivery_stage(self) -> TrainingStage: ...
    def start(
        self, observation: MatrixObservation[ActionT], shape: TableShape
    ) -> None: ...
    def choose(
        self,
        decision: DecisionId,
        observation: MatrixObservation[ActionT],
        state: StateId,
    ) -> ActionT: ...
    def deliver(
        self,
        sample: LearningSample[StateId, ActionT],
        transition: PlayerTransition[MatrixObservation[ActionT], ActionT],
    ) -> None: ...
    def finish(
        self, observation: MatrixObservation[ActionT], boundary: RoundBoundary
    ) -> None: ...
    def quarantine(self) -> None: ...
