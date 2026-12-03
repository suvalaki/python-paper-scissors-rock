"""Wrap a policy action as a participant decision without model knowledge."""

from typing import override

from game_engine.contracts.participants.base import Participant
from game_engine.contracts.policies.base import Policy
from game_engine.domain.decisions import SelectedAction


class AiParticipant[ObservationT, ActionT](Participant[ObservationT, ActionT]):
    """Feedback and cleanup capabilities are registered separately at assembly."""

    def __init__(self, policy: Policy[ObservationT, ActionT]) -> None:
        self._policy = policy

    @override
    def choose(self, observation: ObservationT, /) -> SelectedAction[ActionT]:
        return SelectedAction(self._policy.choose(observation))
