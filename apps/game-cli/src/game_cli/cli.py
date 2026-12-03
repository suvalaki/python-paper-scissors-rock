"""Pydantic Settings owns parsing; the entry point maps results to exit codes."""

import sys

from pydantic import ValidationError
from pydantic_settings import SettingsError

from game_cli.application import GameApplication
from game_cli.game import Record
from game_cli.terminal import run_terminal, write_diagnostic
from game_engine.domain.decisions import CancellationReason
from game_engine.domain.outcomes import CancelledSession, FailedSession
from game_engine.runtime.results import RunReport


def _execute(args: list[str] | None) -> RunReport[Record]:
    application = GameApplication()
    return application.play(application.configure(args), sys.stdin, sys.stdout)


def _exit_code(report: RunReport[Record]) -> int:
    if isinstance(report.outcome, FailedSession) or report.diagnostics:
        return 1
    if (
        isinstance(report.outcome, CancelledSession)
        and report.outcome.reason is CancellationReason.INTERRUPTED
    ):
        return 130
    return 0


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
    return _exit_code(report)


def main(args: list[str] | None = None) -> int:
    return run_terminal(lambda: _main(args))
