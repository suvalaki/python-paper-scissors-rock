"""Input parser strategies preserve their observation and action relationships."""

from abc import abstractmethod
from typing import Protocol

from game_cli.parsing.results import ParsedInput


class InputParser[ObservationT, ActionT](Protocol):
    @abstractmethod
    def parse(self, raw: str, observation: ObservationT, /) -> ParsedInput[ActionT]: ...
