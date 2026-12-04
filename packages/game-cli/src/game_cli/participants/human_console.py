"""Retry typed input rejections while preserving process-control exceptions."""

from typing import override

from game_cli.contracts.base import HumanPresentation, TextInput
from game_cli.parsing.base import InputParser
from game_cli.parsing.results import RejectedInput
from game_engine.contracts.participants.base import Participant
from game_engine.domain.decisions import Decision


class HumanConsoleParticipant[ObservationT, ActionT](
    Participant[ObservationT, ActionT]
):
    def __init__(
        self,
        source: TextInput,
        view: HumanPresentation[ObservationT],
        parser: InputParser[ObservationT, ActionT],
    ) -> None:
        self._source = source
        self._view = view
        self._parser = parser

    @override
    def choose(self, observation: ObservationT, /) -> Decision[ActionT]:
        while True:
            self._view.prompt(observation)
            raw = self._source.readline()
            result = self._parser.parse(raw, observation)
            if not isinstance(result, RejectedInput):
                return result
            self._view.invalid(raw)
