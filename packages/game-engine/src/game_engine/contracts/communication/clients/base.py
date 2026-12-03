"""Remote operations preserve the local policy and feedback relationships."""

from abc import abstractmethod
from typing import Protocol

from game_engine.contracts.policies.base import FeedbackPolicy


class PolicyClient[ObservationT, ActionT](
    FeedbackPolicy[ObservationT, ActionT], Protocol
):
    """A typed policy endpoint with explicit resource release."""

    @abstractmethod
    def close(self) -> None: ...
