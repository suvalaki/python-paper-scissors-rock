"""Required evaluation accounting is independent of optional telemetry."""

from dataclasses import dataclass, field
from typing import override

from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.identities import DecisionId
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import PlayerTransition
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import LearningSample
from policy_support.tabular.shape import TableShape
from policy_training.actors.base import CollectionActor
from policy_training.stages import TrainingStage


@dataclass(slots=True)
class CoverageActor(CollectionActor[str]):
    wrapped: CollectionActor[str]
    visited: set[tuple[StateId, str]] = field(default_factory=set)

    @property
    @override
    def delivery_stage(self) -> TrainingStage:
        return self.wrapped.delivery_stage

    @override
    def start(self, observation: MatrixObservation[str], shape: TableShape) -> None:
        self.wrapped.start(observation, shape)

    @override
    def choose(
        self, decision: DecisionId, observation: MatrixObservation[str], state: StateId
    ) -> str:
        return self.wrapped.choose(decision, observation, state)

    @override
    def deliver(
        self,
        sample: LearningSample[StateId, str],
        transition: PlayerTransition[MatrixObservation[str], str],
    ) -> None:
        self.wrapped.deliver(sample, transition)
        self.visited.add((sample.state, sample.action))

    @override
    def finish(
        self, observation: MatrixObservation[str], boundary: RoundBoundary
    ) -> None:
        self.wrapped.finish(observation, boundary)

    @override
    def quarantine(self) -> None:
        self.wrapped.quarantine()
