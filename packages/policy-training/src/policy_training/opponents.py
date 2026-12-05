"""Reconstructible opponent contracts independent of a learner framework."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import Protocol

from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.contracts.policies.base import Policy
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.feedback import PolicyFeedback
from game_engine.domain.state import MatrixObservation


@dataclass(frozen=True, slots=True)
class Opponent[ActionT: Hashable]:
    policy: Policy[MatrixObservation[ActionT], ActionT]
    receivers: tuple[
        FeedbackReceiver[PolicyFeedback[MatrixObservation[ActionT], ActionT]], ...
    ] = ()

    def receive(
        self, feedback: PolicyFeedback[MatrixObservation[ActionT], ActionT]
    ) -> None:
        for receiver in self.receivers:
            receiver.receive(feedback)


class OpponentFactory[ActionT: Hashable](Protocol):
    def build(
        self, catalogue: ChoiceCatalogue[ActionT], seed: int
    ) -> Opponent[ActionT]: ...
