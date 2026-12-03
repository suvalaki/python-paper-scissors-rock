"""An explicitly registered capability, independent of decision-making."""

from abc import abstractmethod
from typing import Protocol


class FeedbackReceiver[FeedbackT](Protocol):
    """Consume ordered typed feedback before the next decision request."""

    @abstractmethod
    def receive(self, feedback: FeedbackT, /) -> None: ...
