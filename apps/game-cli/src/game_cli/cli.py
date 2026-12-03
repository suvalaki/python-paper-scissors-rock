"""Pydantic Settings owns parsing; the entry point maps results to exit codes."""

import sys

from pydantic import ValidationError
from pydantic_settings import CliApp, SettingsError, get_subcommand

from game_cli.assembly import play_game
from game_cli.game import Record
from game_cli.opponents.fixed import FixedOpponentSettings
from game_cli.opponents.random import RandomOpponentSettings
from game_cli.settings import GameSettings, PlayCommand
from game_engine.domain.decisions import CancellationReason
from game_engine.domain.outcomes import CancelledSession, FailedSession
from game_engine.runtime.results import RunReport


def _execute(args: list[str] | None) -> RunReport[Record]:
    settings = CliApp.run(GameSettings, cli_args=args, cli_exit_on_error=False)
    command = get_subcommand(settings, cli_exit_on_error=False)
    if not isinstance(command, PlayCommand):
        raise SettingsError("the play command is required")
    opponent = get_subcommand(command, cli_exit_on_error=False)
    if not isinstance(opponent, RandomOpponentSettings | FixedOpponentSettings):
        raise SettingsError("select a random or fixed opponent")
    return play_game(command, opponent, sys.stdin, sys.stdout)


def _exit_code(report: RunReport[Record]) -> int:
    if isinstance(report.outcome, FailedSession) or report.diagnostics:
        return 1
    if (
        isinstance(report.outcome, CancelledSession)
        and report.outcome.reason is CancellationReason.INTERRUPTED
    ):
        return 130
    return 0


def main(args: list[str] | None = None) -> int:
    try:
        report = _execute(args)
    except (SettingsError, ValidationError) as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    except OSError as exc:
        print(f"Terminal error: {exc}", file=sys.stderr)
        return 1
    for diagnostic in report.diagnostics:
        print(diagnostic.message, file=sys.stderr)
    return _exit_code(report)
