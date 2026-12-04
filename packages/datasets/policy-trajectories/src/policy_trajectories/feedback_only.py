"""Explicit adapters distinguish decision-only and feedback-aware fixed policies."""

from collections.abc import Hashable
from typing import override

from game_engine.contracts.policies.base import FeedbackPolicy
from game_engine.domain.feedback import PolicyFeedback
from game_engine.domain.state import MatrixObservation
from policy_trajectories.base import ManagedPolicy


class FeedbackOnlyPolicy[ActionT: Hashable](ManagedPolicy[ActionT]):
    """Forward feedback to a resource-free policy; weights remain fixed."""

    def __init__(
        self, policy: FeedbackPolicy[MatrixObservation[ActionT], ActionT]
    ) -> None:
        self._policy = policy

    @property
    @override
    def identity(self) -> object:
        return self._policy

    @override
    def choose(self, observation: MatrixObservation[ActionT], /) -> ActionT:
        return self._policy.choose(observation)

    @override
    def receive(
        self, feedback: PolicyFeedback[MatrixObservation[ActionT], ActionT], /
    ) -> None:
        self._policy.receive(feedback)

    @override
    def close(self) -> None:
        pass
