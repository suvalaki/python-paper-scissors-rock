"""Publish prompt spans independently from reads and validation."""

from collections.abc import Hashable
from typing import override

from game_cli.callbacks.events import ConsoleStage
from game_cli.callbacks.scopes import player_scope
from game_cli.contracts.base import HumanPresentation
from game_engine.contracts.middleware.base import OperationMiddleware
from game_engine.domain.state import MatrixObservation


class ObservedPresentation[ActionT: Hashable](
    HumanPresentation[MatrixObservation[ActionT]]
):
    def __init__(
        self,
        view: HumanPresentation[MatrixObservation[ActionT]],
        middleware: OperationMiddleware[ConsoleStage],
    ) -> None:
        self._view, self._middleware = view, middleware

    @override
    def prompt(self, observation: MatrixObservation[ActionT], /) -> None:
        self._middleware.call(
            ConsoleStage.PROMPT,
            player_scope(observation),
            lambda: self._view.prompt(observation),
        )

    @override
    def invalid(self, raw: str, /) -> None:
        self._view.invalid(raw)
