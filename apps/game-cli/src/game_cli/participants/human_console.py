"""Retry typed input rejections while preserving process-control exceptions."""

from typing import override

from game_cli.contracts.base import HumanPresentation, TextInput
from game_cli.game import Gesture, Observation
from game_cli.parsing.base import InputParser
from game_cli.parsing.gesture import GestureInputParser
from game_cli.parsing.results import RejectedInput
from game_engine.contracts.participants.base import Participant
from game_engine.domain.decisions import Decision


class HumanConsoleParticipant(Participant[Observation, Gesture]):
    def __init__(
        self,
        source: TextInput,
        view: HumanPresentation[Observation],
        parser: InputParser[Observation, Gesture] | None = None,
    ) -> None:
        self._source = source
        self._view = view
        self._parser = GestureInputParser() if parser is None else parser

    @override
    def choose(self, observation: Observation, /) -> Decision[Gesture]:
        while True:
            self._view.prompt(observation)
            raw = self._source.readline()
            result = self._parser.parse(raw, observation)
            if not isinstance(result, RejectedInput):
                return result
            self._view.invalid(raw)
