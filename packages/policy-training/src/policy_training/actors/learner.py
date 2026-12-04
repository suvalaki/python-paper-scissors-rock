"""Required learner updates use the same backend as online gameplay."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.identities import DecisionId
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import PlayerTransition
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import LearningSample
from policy_support.tabular.shape import TableShape
from policy_training.actors.base import CollectionActor
from policy_training.base import BoundLearner
from policy_training.stages import TrainingStage


@dataclass(frozen=True, slots=True)
class LearnerActor[ActionT: Hashable](CollectionActor[ActionT]):
    backend: BoundLearner[ActionT]
    delivery_stage = TrainingStage.UPDATE

    @override
    def start(self, observation: MatrixObservation[ActionT], shape: TableShape) -> None:
        metadata = self.backend.metadata
        if (
            metadata.shape != shape
            or metadata.player is not observation.player
            or metadata.specification != observation.specification
        ):
            raise ValueError(
                "learner metadata does not match its player/game observation"
            )
        self.backend.begin(observation.state.context.session)

    @override
    def choose(
        self,
        decision: DecisionId,
        observation: MatrixObservation[ActionT],
        state: StateId,
    ) -> ActionT:
        return self.backend.prepare(decision, state).action

    @override
    def deliver(
        self,
        sample: LearningSample[StateId, ActionT],
        transition: PlayerTransition[MatrixObservation[ActionT], ActionT],
    ) -> None:
        self.backend.learn(sample)

    @override
    def finish(
        self, observation: MatrixObservation[ActionT], boundary: RoundBoundary
    ) -> None:
        self.backend.finish()

    @override
    def quarantine(self) -> None:
        self.backend.quarantine()
