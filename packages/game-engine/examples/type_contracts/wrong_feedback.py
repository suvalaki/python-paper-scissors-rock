"""Decision-only policies cannot satisfy a feedback-capable contract."""

from typing import override

from game_engine.contracts.policies.base import FeedbackPolicy, Policy


class DecisionOnly(Policy[int, int]):
    @override
    def choose(self, observation: int, /) -> int:
        return observation


combined: FeedbackPolicy[int, int] = DecisionOnly()
