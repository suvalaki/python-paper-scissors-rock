"""AI contracts preserve the same observation and action types throughout."""

from abc import abstractmethod
from typing import Protocol

from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.domain.feedback import PolicyFeedback


class Policy[ObservationT, ActionT](Protocol):
    """Select an action from permitted information."""

    @abstractmethod
    def choose(self, observation: ObservationT, /) -> ActionT: ...


class FeedbackPolicy[ObservationT, ActionT](
    Policy[ObservationT, ActionT],
    FeedbackReceiver[PolicyFeedback[ObservationT, ActionT]],
    Protocol,
):
    """Combined decision and feedback contract with matching generic types."""
