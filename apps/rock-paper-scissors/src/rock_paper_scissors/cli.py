"""Pydantic Settings owns parsing; the entry point maps results to exit codes."""

import sys

from pydantic import ValidationError
from pydantic_settings import SettingsError

from game_cli.cli import exit_code
from game_cli.terminal import run_terminal, write_diagnostic
from game_engine.runtime.results import RunReport
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.game import Record


def _execute(args: list[str] | None) -> RunReport[Record]:
    application = GameApplication()
    return application.play(application.configure(args), sys.stdin, sys.stdout)


def _main(args: list[str] | None) -> int:
    try:
        report = _execute(args)
    except (SettingsError, ValidationError) as exc:
        write_diagnostic(f"Configuration error: {exc}")
        return 2
    except (OSError, UnicodeError) as exc:
        write_diagnostic(f"Terminal error: {exc}")
        return 1
    for diagnostic in report.diagnostics:
        write_diagnostic(diagnostic.message)
    return exit_code(report)


def main(args: list[str] | None = None) -> int:
    return run_terminal(lambda: _main(args))
