"""Bind private dataset context to an ordinary RPS policy without changing game observations."""

from dataclasses import dataclass
from typing import override

from dataset_support.features import ContextObservation
from game_engine.domain.state import MatrixObservation
from neural_policy_support.base import Inference, InputEncoder
from neural_policy_support.context import ContextSource, DecisionInput
from neural_policy_support.observations import FeatureWindow
from rps_game_definition.game import STANDARD_GAME, Gesture


@dataclass(frozen=True, slots=True)
class DatasetContext(ContextSource[MatrixObservation[Gesture], ContextObservation]):
    observations: tuple[ContextObservation, ...]

    @override
    def context(self, observation: MatrixObservation[Gesture], /) -> ContextObservation:
        index = observation.state.completed_rounds
        if index >= len(self.observations):
            raise ValueError("dataset context is exhausted at this decision")
        return self.observations[index]


@dataclass(frozen=True, slots=True)
class RpsContextDecision(
    Inference[DecisionInput[MatrixObservation[Gesture], ContextObservation], Gesture]
):
    encoder: InputEncoder[ContextObservation, FeatureWindow]
    network: Inference[FeatureWindow, int]
    actions: tuple[Gesture, ...]

    @override
    def infer(
        self,
        observation: DecisionInput[MatrixObservation[Gesture], ContextObservation],
        /,
    ) -> Gesture:
        if observation.game.specification != STANDARD_GAME:
            raise ValueError(
                "this context binding requires the declared RPS action catalogue and payoffs"
            )
        index = self.network.infer(self.encoder.encode(observation.context))
        if isinstance(index, bool) or not 0 <= index < len(self.actions):
            raise ValueError(
                "model prediction is outside its explicit RPS action mapping"
            )
        return self.actions[index]
