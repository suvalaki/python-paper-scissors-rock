"""The application composes typed console callbacks with the engine lifecycle."""

from typing import TYPE_CHECKING

from pydantic_settings import CliApp, SettingsError, get_subcommand

from game_cli.callbacks.events import ConsoleStage, GameCallbackEvent
from game_cli.commands.play import PlayCommand
from game_cli.construction import construct_game
from game_cli.contracts.base import TextInput, TextOutput
from game_cli.game import Gesture, Observation, Record
from game_cli.settings import GameSettings, PlayArguments
from game_engine.callbacks.events import ApplicationScope
from game_engine.callbacks.middleware import CallbackMiddleware
from game_engine.callbacks.null_middleware import NoopMiddleware
from game_engine.contracts.callbacks.base import Callbacks
from game_engine.domain.state import MatrixState
from game_engine.runtime.results import RunReport
from game_engine.runtime.session import SessionPlan

if TYPE_CHECKING:
    from game_engine.contracts.callbacks.middleware import OperationMiddleware


class GameApplication:
    def __init__(self, callbacks: Callbacks[GameCallbackEvent] | None = None) -> None:
        self._callbacks = callbacks
        self._middleware: OperationMiddleware[ConsoleStage] = (
            NoopMiddleware[ConsoleStage]()
            if callbacks is None
            else CallbackMiddleware[ConsoleStage](callbacks)
        )

    def configure(self, args: list[str] | None = None) -> PlayCommand:
        return self._middleware.call(
            ConsoleStage.CONFIGURATION,
            ApplicationScope(),
            lambda: self._configure(args),
        )

    @staticmethod
    def _configure(args: list[str] | None) -> PlayCommand:
        settings = CliApp.run(GameSettings, cli_args=args, cli_exit_on_error=False)
        command = get_subcommand(settings, cli_exit_on_error=False)
        if not isinstance(command, PlayArguments):
            raise SettingsError("the play command is required")
        return command.to_command()

    def build(
        self, command: PlayCommand, source: TextInput, output: TextOutput
    ) -> SessionPlan[MatrixState[Gesture], Observation, Gesture]:
        return self._middleware.call(
            ConsoleStage.ASSEMBLY,
            ApplicationScope(),
            lambda: construct_game(
                command, source, output, self._middleware, self._callbacks
            ),
        )

    def play(
        self, command: PlayCommand, source: TextInput, output: TextOutput
    ) -> RunReport[Record]:
        return self.build(command, source, output).run()
