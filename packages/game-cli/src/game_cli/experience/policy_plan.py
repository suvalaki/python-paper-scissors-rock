"""Build one policy participant without duplicating policy-owned updates."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_cli.contracts.base import ConsolePresentation, TextInput
from game_cli.experience.match_base import ParticipantPlan
from game_cli.experience.participant_model import ConfiguredParticipant
from game_cli.game import Observation
from game_cli.opponent import ConfiguredOpponent
from game_engine.participants.ai import AiParticipant


@dataclass(frozen=True, slots=True)
class PolicyPlan[ActionT: Hashable](ParticipantPlan[ActionT]):
    configured: ConfiguredOpponent[ActionT]

    @override
    def build(
        self,
        source: TextInput,
        presentation: ConsolePresentation[Observation[ActionT], ActionT],
    ) -> ConfiguredParticipant[ActionT]:
        return ConfiguredParticipant(
            AiParticipant(self.configured.policy), self.configured.feedback
        )
