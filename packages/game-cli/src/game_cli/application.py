"""Compose typed configuration, console components and the engine lifecycle."""

from collections.abc import Hashable
from typing import TYPE_CHECKING

from game_cli.callbacks.events import ConsoleStage, GameCallbackEvent
from game_cli.commands.play import PlayCommand
from game_cli.configuration.base import CommandConfiguration
from game_cli.construction import construct_game
from game_cli.contracts.base import TextInput, TextOutput
from game_cli.definition import MatrixConsoleDefinition
from game_cli.game import Observation, Record
from game_engine.contracts.callbacks.base import Callbacks
from game_engine.contracts.middleware.models import ApplicationScope
from game_engine.domain.state import MatrixState
from game_engine.middleware.callbacks import CallbackMiddleware
from game_engine.middleware.noop import NoopMiddleware
from game_engine.runtime.results import RunReport
from game_engine.runtime.session import SessionPlan

if TYPE_CHECKING:
    from game_engine.contracts.middleware.base import OperationMiddleware


class GameApplication[ActionT: Hashable]:
    def __init__(
        self,
        definition: MatrixConsoleDefinition[ActionT],
        configuration: CommandConfiguration[ActionT],
        callbacks: Callbacks[GameCallbackEvent[ActionT]] | None = None,
    ) -> None:
        self.definition, self.configuration, self.callbacks = (
            definition,
            configuration,
            callbacks,
        )
        self._middleware: OperationMiddleware[ConsoleStage] = (
            NoopMiddleware[ConsoleStage]()
            if callbacks is None
            else CallbackMiddleware[ConsoleStage](callbacks)
        )

    def configure(self, args: list[str] | None = None) -> PlayCommand[ActionT]:
        return self._middleware.call(
            ConsoleStage.CONFIGURATION,
            ApplicationScope(),
            lambda: self.configuration.configure(args),
        )

    def configure_request(self, command: PlayCommand[ActionT]) -> PlayCommand[ActionT]:
        """Accept an already validated request without parsing CLI text again."""
        return self._middleware.call(
            ConsoleStage.CONFIGURATION,
            ApplicationScope(),
            lambda: command,
        )

    def build(
        self, command: PlayCommand[ActionT], source: TextInput, output: TextOutput
    ) -> SessionPlan[MatrixState[ActionT], Observation[ActionT], ActionT]:
        return self._middleware.call(
            ConsoleStage.ASSEMBLY,
            ApplicationScope(),
            lambda: construct_game(
                self.definition,
                command,
                source,
                output,
                self._middleware,
                self.callbacks,
            ),
        )

    def play(
        self, command: PlayCommand[ActionT], source: TextInput, output: TextOutput
    ) -> RunReport[Record[ActionT]]:
        return self.build(command, source, output).run()
