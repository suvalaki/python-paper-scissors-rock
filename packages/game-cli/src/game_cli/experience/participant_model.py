"""Participant construction keeps decisions and feedback capabilities explicit."""

from collections.abc import Hashable
from dataclasses import dataclass

from game_cli.game import Observation
from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.contracts.participants.base import Participant
from game_engine.domain.feedback import PolicyFeedback


@dataclass(frozen=True, slots=True)
class ConfiguredParticipant[ActionT: Hashable]:
    participant: Participant[Observation[ActionT], ActionT]
    feedback: tuple[
        FeedbackReceiver[PolicyFeedback[Observation[ActionT], ActionT]], ...
    ]
