"""Build one human participant from the supplied typed input and presentation."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_cli.contracts.base import ConsolePresentation, TextInput
from game_cli.experience.match_base import ParticipantPlan
from game_cli.experience.participant_model import ConfiguredParticipant
from game_cli.game import Observation
from game_cli.parsing.base import InputParser
from game_cli.participants.human_console import HumanConsoleParticipant


@dataclass(frozen=True, slots=True)
class HumanPlan[ActionT: Hashable](ParticipantPlan[ActionT]):
    parser: InputParser[Observation[ActionT], ActionT]

    @override
    def build(
        self,
        source: TextInput,
        presentation: ConsolePresentation[Observation[ActionT], ActionT],
    ) -> ConfiguredParticipant[ActionT]:
        participant = HumanConsoleParticipant(source, presentation, self.parser)
        return ConfiguredParticipant(participant, ())
