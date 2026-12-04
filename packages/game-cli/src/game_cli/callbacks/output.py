"""Bracket output and flush independently from formatting and human input."""

from typing import override

from game_cli.callbacks.events import ConsoleStage
from game_cli.contracts.base import TextOutput
from game_engine.contracts.middleware.base import OperationMiddleware
from game_engine.contracts.middleware.models import SessionScope


class ObservedOutput(TextOutput):
    def __init__(
        self,
        output: TextOutput,
        middleware: OperationMiddleware[ConsoleStage],
        scope: SessionScope,
    ) -> None:
        self._output, self._middleware, self._scope = output, middleware, scope

    @override
    def write(self, text: str, /) -> int:
        return self._middleware.call(
            ConsoleStage.OUTPUT, self._scope, lambda: self._output.write(text)
        )

    @override
    def flush(self) -> None:
        self._middleware.call(ConsoleStage.OUTPUT, self._scope, self._output.flush)
