"""Decision and feedback capabilities are explicit assembly results."""

from collections.abc import Hashable
from dataclasses import dataclass

from game_cli.game import Observation
from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.contracts.policies.base import Policy
from game_engine.domain.feedback import PolicyFeedback


@dataclass(frozen=True, slots=True)
class ConfiguredOpponent[ActionT: Hashable]:
    policy: Policy[Observation[ActionT], ActionT]
    feedback: tuple[
        FeedbackReceiver[PolicyFeedback[Observation[ActionT], ActionT]], ...
    ]
