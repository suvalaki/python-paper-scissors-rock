"""The root settings compose a play command and named opponent commands."""

from pydantic_settings import (
    BaseSettings,
    CliSubCommand,
    SettingsConfigDict,
    SettingsError,
)

from fixed_policy.settings import FixedPolicySettings
from game_cli.commands.base import MatchSettings
from game_cli.commands.play import PlayCommand
from game_cli.game import Gesture
from random_policy.settings import RandomPolicySettings


class PlayArguments(MatchSettings):
    """Adapt the existing named CLI subcommands into a single play request."""

    random: CliSubCommand[RandomPolicySettings[Gesture]]
    fixed: CliSubCommand[FixedPolicySettings[Gesture]]

    def to_command(self) -> PlayCommand:
        if self.random is not None and self.fixed is not None:
            raise SettingsError("select exactly one opponent")
        opponent = self.random if self.random is not None else self.fixed
        if opponent is None:
            raise SettingsError("select a random or fixed opponent")
        return PlayCommand(rounds=self.rounds, seed=self.seed, opponent=opponent)


class GameSettings(BaseSettings):
    model_config = SettingsConfigDict(
        frozen=True,
        env_prefix="MATRIX_GAME_",
        env_nested_delimiter="__",
        cli_kebab_case=True,
        cli_enforce_required=True,
        cli_exit_on_error=False,
        cli_prog_name="matrix-game",
    )

    play: CliSubCommand[PlayArguments]
