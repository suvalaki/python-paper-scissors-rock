"""The runnable application supplies the game and concrete configuration."""

from typing import override

from game_cli.application import GameApplication as MatrixApplication
from game_cli.commands.play import PlayCommand as MatrixPlayCommand
from game_cli.configuration.settings import SettingsConfiguration
from game_engine.contracts.callbacks.base import Callbacks
from rock_paper_scissors.callbacks import GameCallbackEvent
from rock_paper_scissors.commands import PlayCommand
from rock_paper_scissors.definition import DEFINITION
from rock_paper_scissors.game import Gesture
from rock_paper_scissors.settings import GameSettings


class GameApplication(MatrixApplication[Gesture]):
    def __init__(self, callbacks: Callbacks[GameCallbackEvent] | None = None) -> None:
        super().__init__(DEFINITION, SettingsConfiguration(GameSettings), callbacks)

    @override
    def configure(self, args: list[str] | None = None) -> PlayCommand:
        command = super().configure(args)
        if not isinstance(command, PlayCommand):
            raise TypeError(
                "rock-paper-scissors configuration returned another command type"
            )
        return command

    @override
    def configure_request(self, command: MatrixPlayCommand[Gesture]) -> PlayCommand:
        accepted = super().configure_request(command)
        if not isinstance(accepted, PlayCommand):
            raise TypeError("rock-paper-scissors received another command type")
        return accepted
