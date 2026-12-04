"""Concrete apps specialize typed command schemas and own policy registration."""

from abc import ABC, abstractmethod
from collections.abc import Hashable

from pydantic_settings import BaseSettings, CliSubCommand, SettingsConfigDict

from game_cli.commands.base import MatchSettings
from game_cli.commands.play import PlayCommand


class PlayArguments[ActionT: Hashable](MatchSettings, ABC):
    @abstractmethod
    def to_command(self) -> PlayCommand[ActionT]: ...


class GameSettings[ActionT: Hashable](BaseSettings):
    model_config = SettingsConfigDict(
        frozen=True,
        env_prefix="MATRIX_GAME_",
        env_nested_delimiter="__",
        cli_kebab_case=True,
        cli_enforce_required=True,
        cli_exit_on_error=False,
    )
    play: CliSubCommand[PlayArguments[ActionT]]
