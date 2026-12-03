"""Publish prompt spans independently from reads and validation."""

from typing import override

from game_cli.callbacks.events import ConsoleStage
from game_cli.callbacks.scopes import player_scope
from game_cli.contracts.base import HumanPresentation
from game_cli.game import Observation
from game_engine.contracts.callbacks.middleware import OperationMiddleware


class ObservedPresentation(HumanPresentation[Observation]):
    def __init__(
        self,
        view: HumanPresentation[Observation],
        middleware: OperationMiddleware[ConsoleStage],
    ) -> None:
        self._view, self._middleware = view, middleware

    @override
    def prompt(self, observation: Observation, /) -> None:
        self._middleware.call(
            ConsoleStage.PROMPT,
            player_scope(observation),
            lambda: self._view.prompt(observation),
        )

    @override
    def invalid(self, raw: str, /) -> None:
        self._view.invalid(raw)
