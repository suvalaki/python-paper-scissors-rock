"""Input validation callbacks contain no text or uncommitted choice."""

from typing import override

from game_cli.callbacks.events import ConsoleStage
from game_cli.callbacks.scopes import player_scope
from game_cli.game import Gesture, Observation
from game_cli.parsing.base import InputParser
from game_cli.parsing.results import ParsedInput
from game_engine.contracts.callbacks.middleware import OperationMiddleware


class ObservedParser(InputParser[Observation, Gesture]):
    def __init__(
        self,
        parser: InputParser[Observation, Gesture],
        middleware: OperationMiddleware[ConsoleStage],
    ) -> None:
        self._parser, self._middleware = parser, middleware

    @override
    def parse(self, raw: str, observation: Observation, /) -> ParsedInput[Gesture]:
        return self._middleware.call(
            ConsoleStage.INPUT_VALIDATION,
            player_scope(observation),
            lambda: self._parser.parse(raw, observation),
        )
