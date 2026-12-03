"""Publish blocking-read spans without exposing terminal input text."""

from typing import override

from game_cli.callbacks.events import ConsoleStage
from game_cli.contracts.base import TextInput
from game_engine.contracts.middleware.base import OperationMiddleware
from game_engine.contracts.middleware.models import SessionScope


class ObservedInput(TextInput):
    def __init__(
        self,
        source: TextInput,
        middleware: OperationMiddleware[ConsoleStage],
        scope: SessionScope,
    ) -> None:
        self._source, self._middleware, self._scope = source, middleware, scope

    @override
    def readline(self) -> str:
        return self._middleware.call(
            ConsoleStage.HUMAN_WAIT, self._scope, self._source.readline
        )
