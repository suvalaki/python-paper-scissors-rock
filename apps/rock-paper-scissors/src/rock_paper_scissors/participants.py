"""Concrete convenience assembly for a human participant."""

from game_cli.contracts.base import HumanPresentation, TextInput
from game_cli.parsing.base import InputParser
from game_cli.participants.human_console import HumanConsoleParticipant as MatrixHuman
from rock_paper_scissors.game import Gesture, Observation
from rock_paper_scissors.parsing import GestureInputParser


class HumanConsoleParticipant(MatrixHuman[Observation, Gesture]):
    def __init__(
        self,
        source: TextInput,
        view: HumanPresentation[Observation],
        parser: InputParser[Observation, Gesture] | None = None,
    ) -> None:
        super().__init__(
            source, view, GestureInputParser() if parser is None else parser
        )
