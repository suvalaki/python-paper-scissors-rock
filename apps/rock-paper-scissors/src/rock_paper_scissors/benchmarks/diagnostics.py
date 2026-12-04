"""Single diagnostic snapshots complement pyperf's comparative timing results."""

from pathlib import Path

from pydantic import ValidationError
from pydantic_settings import CliApp, SettingsError

from game_benchmarks.diagnostics import diagnose as diagnose_matrix
from game_benchmarks.settings import DiagnosticSettings
from game_cli.terminal import run_terminal, write_diagnostic
from rock_paper_scissors.benchmarks.application import application_timings


def diagnose(settings: DiagnosticSettings, root: Path) -> None:
    diagnose_matrix(settings, root, application_timings)


def _run(args: list[str] | None) -> int:
    try:
        settings = CliApp.run(
            DiagnosticSettings, cli_args=args, cli_exit_on_error=False
        )
    except (SettingsError, ValidationError) as error:
        write_diagnostic(f"Configuration error: {error}")
        return 2
    try:
        diagnose(settings, Path.cwd())
    except (OSError, RuntimeError, SettingsError, ValidationError) as error:
        write_diagnostic(f"Diagnostic error: {error}")
        return 1
    return 0


def main(args: list[str] | None = None) -> int:
    return run_terminal(lambda: _run(args))
