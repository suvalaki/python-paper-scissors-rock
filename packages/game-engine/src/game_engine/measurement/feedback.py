"""Observe registered feedback processing without knowing a learning algorithm."""

from typing import override

from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.measurement.samples import Operation
from game_engine.measurement.timing import OperationTimer


class TimedFeedback[FeedbackT](FeedbackReceiver[FeedbackT]):
    def __init__(
        self, receiver: FeedbackReceiver[FeedbackT], timer: OperationTimer
    ) -> None:
        self._receiver, self._timer = receiver, timer

    @override
    def receive(self, feedback: FeedbackT, /) -> None:
        self._timer.measure(
            Operation.FEEDBACK, lambda: self._receiver.receive(feedback)
        )
