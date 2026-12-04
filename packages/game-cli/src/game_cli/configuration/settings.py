"""Pydantic Settings owns terminal parsing and concrete type validation."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from pydantic_settings import CliApp, SettingsError

from game_cli.commands.play import PlayCommand
from game_cli.configuration.base import CommandConfiguration
from game_cli.settings import GameSettings


@dataclass(frozen=True, slots=True)
class SettingsConfiguration[ActionT: Hashable](CommandConfiguration[ActionT]):
    settings_type: type[GameSettings[ActionT]]

    @override
    def configure(self, args: list[str] | None = None) -> PlayCommand[ActionT]:
        settings = CliApp.run(
            self.settings_type, cli_args=args, cli_exit_on_error=False
        )
        command = settings.play
        if command is None:
            raise SettingsError("the play command is required")
        return command.to_command()
