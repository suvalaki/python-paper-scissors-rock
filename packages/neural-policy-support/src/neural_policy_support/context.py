"""Compose an ordinary engine policy with a separately supplied typed context."""

from dataclasses import dataclass
from typing import Protocol, override

from game_engine.contracts.policies.base import Policy
from neural_policy_support.base import Inference


@dataclass(frozen=True, slots=True)
class DecisionInput[ObservationT, ContextT]:
    game: ObservationT
    context: ContextT


class ContextSource[ObservationT, ContextT](Protocol):
    def context(self, observation: ObservationT, /) -> ContextT:
        """Return the stable permitted context for this decision without consuming it."""
        ...


@dataclass(frozen=True, slots=True)
class ContextualPolicy[ObservationT, ContextT, ActionT](Policy[ObservationT, ActionT]):
    source: ContextSource[ObservationT, ContextT]
    prediction: Inference[DecisionInput[ObservationT, ContextT], ActionT]

    @override
    def choose(self, observation: ObservationT, /) -> ActionT:
        return self.prediction.infer(
            DecisionInput(observation, self.source.context(observation))
        )
