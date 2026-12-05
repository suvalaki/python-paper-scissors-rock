"""Input validation callbacks contain no text or uncommitted choice."""

from collections.abc import Hashable
from typing import override

from game_cli.callbacks.events import ConsoleStage
from game_cli.callbacks.scopes import player_scope
from game_cli.parsing.base import InputParser
from game_cli.parsing.results import ParsedInput
from game_engine.contracts.middleware.base import OperationMiddleware
from game_engine.domain.state import MatrixObservation


class ObservedParser[ActionT: Hashable](
    InputParser[MatrixObservation[ActionT], ActionT]
):
    def __init__(
        self,
        parser: InputParser[MatrixObservation[ActionT], ActionT],
        middleware: OperationMiddleware[ConsoleStage],
    ) -> None:
        self._parser, self._middleware = parser, middleware

    @override
    def parse(
        self, raw: str, observation: MatrixObservation[ActionT], /
    ) -> ParsedInput[ActionT]:
        return self._middleware.call(
            ConsoleStage.INPUT_VALIDATION,
            player_scope(observation),
            lambda: self._parser.parse(raw, observation),
        )
