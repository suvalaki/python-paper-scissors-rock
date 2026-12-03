"""The root settings compose a play command and named opponent commands."""

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, CliSubCommand, SettingsConfigDict

from game_cli.opponents.fixed import FixedOpponentSettings
from game_cli.opponents.random import RandomOpponentSettings


class PlayCommand(BaseModel):
    """Play a bounded match against one selected opponent."""

    rounds: int = Field(default=3, gt=0, description="Number of rounds to play")
    seed: int | None = Field(default=None, ge=0, description="Optional random seed")
    random: CliSubCommand[RandomOpponentSettings]
    fixed: CliSubCommand[FixedOpponentSettings]


class GameSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MATRIX_GAME_",
        env_nested_delimiter="__",
        cli_kebab_case=True,
        cli_enforce_required=True,
        cli_exit_on_error=False,
        cli_prog_name="matrix-game",
    )

    play: CliSubCommand[PlayCommand]
