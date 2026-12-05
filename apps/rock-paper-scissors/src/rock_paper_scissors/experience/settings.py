"""Concrete root CLI composes the shared library settings and typed commands."""

from pathlib import Path
from typing import override

from pydantic import Field
from pydantic_settings import BaseSettings, CliSubCommand, SettingsConfigDict

from rock_paper_scissors.experience.benchmark_group import BenchmarkCommands
from rock_paper_scissors.experience.configuration import LibraryConfiguration
from rock_paper_scissors.experience.instructions_command import InstructionsCommand
from rock_paper_scissors.experience.legacy_play import LegacyPlayRequest
from rock_paper_scissors.experience.play_request import PlayRequest
from rock_paper_scissors.experience.policy_group import PolicyCommands
from rock_paper_scissors.experience.quick_play import QuickPlay
from rock_paper_scissors.experience.round_robin import RpsRoundRobin
from rock_paper_scissors.experience.watch_context import WatchContext
from rock_paper_scissors.experience.watch_match import WatchMatch
from rock_paper_scissors.experience.welcome_command import WelcomeCommand


class CommonShellSettings(BaseSettings):
    """Play Rock / Paper / Scissors, manage named opponents, or watch policies compete.

    Start here: policies list; play fixed-rock --forever; how-to-play.
    Configure an opponent once: policies create --help.
    Construct a temporary opponent: play --policy fixed -- --choice paper.
    Inspect policy arguments: play --policy sarsa -- --help.
    Launch the graphical terminal menu with rock-paper-scissors-tui.
    Training runs separately: rps-sarsa-train --help or rps-q-learning-train --help.
    Use COMMAND --help for arguments, defaults and examples. No command shows welcome.
    """

    model_config = SettingsConfigDict(
        frozen=True,
        extra="forbid",
        env_prefix="MATRIX_GAME_",
        env_nested_delimiter="__",
        cli_kebab_case="all",
        cli_enforce_required=True,
        cli_exit_on_error=False,
        cli_prog_name="rock-paper-scissors",
        cli_avoid_json=True,
        cli_use_class_docs_for_groups=True,
        cli_hide_none_type=True,
    )
    library: LibraryConfiguration = Field(
        default_factory=LibraryConfiguration,
        description="Shared CLI/TUI policy sources and retained-history limits. Root options precede the command.",
    )
    policy_manifest: Path | None = Field(
        default=None,
        description="Additional policy-library TOML layered after built-ins and user files for this invocation. Example: --policy-manifest team.toml policies list.",
    )
    welcome: CliSubCommand[WelcomeCommand]
    how_to_play: CliSubCommand[InstructionsCommand]
    quick_play: CliSubCommand[QuickPlay]
    policies: CliSubCommand[PolicyCommands]
    watch: CliSubCommand[WatchMatch]
    watch_context: CliSubCommand[WatchContext]
    round_robin: CliSubCommand[RpsRoundRobin]
    benchmarks: CliSubCommand[BenchmarkCommands]

    def library_configuration(self) -> LibraryConfiguration:
        return self.library.with_manifest(self.policy_manifest)


class ShellSettings(CommonShellSettings):
    """Play Rock / Paper / Scissors, manage named opponents, or watch policies compete.

    Start here: policies list; play fixed-rock --forever; how-to-play.
    Temporary opponent: play --policy fixed -- --choice paper.
    Policy arguments: play --policy sarsa -- --help.
    Save a configured recipe: policies create --help.
    Terminal menu: rock-paper-scissors-tui.
    Offline training: rps-sarsa-train --help or rps-q-learning-train --help.
    Use COMMAND --help for arguments, defaults and examples. No command shows welcome.
    """

    play: CliSubCommand[PlayRequest]

    @override
    def library_configuration(self) -> LibraryConfiguration:
        configuration = super().library_configuration()
        return (
            configuration.with_manifest(self.play.policy_manifest)
            if self.play
            else configuration
        )


class LegacyShellSettings(CommonShellSettings):
    """Compatibility parser for existing opponent subcommands."""

    play: CliSubCommand[LegacyPlayRequest]
