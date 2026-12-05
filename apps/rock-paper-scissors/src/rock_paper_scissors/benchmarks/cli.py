"""Pydantic Settings selects the workload; pyperf runs and stores its benchmarks."""

from pathlib import Path

from pydantic import ValidationError
from pydantic_settings import CliApp, SettingsError

from game_benchmarks.execution import run_benchmarks as run_suite
from game_benchmarks.settings import BenchmarkSettings
from game_cli.terminal import run_terminal, write_diagnostic
from rock_paper_scissors.benchmarks.profile import RockPaperScissorsSuite


def run_benchmarks(settings: BenchmarkSettings, root: Path) -> None:
    run_suite(settings, root, RockPaperScissorsSuite())


def _run(args: list[str] | None) -> int:
    try:
        settings = CliApp.run(BenchmarkSettings, cli_args=args, cli_exit_on_error=False)
    except (SettingsError, ValidationError) as exc:
        write_diagnostic(f"Configuration error: {exc}")
        return 2
    try:
        run_benchmarks(settings, Path.cwd())
    except (OSError, RuntimeError, SettingsError, ValidationError) as exc:
        write_diagnostic(f"Benchmark error: {exc}")
        return 1
    return 0


def main(args: list[str] | None = None) -> int:
    return run_terminal(lambda: _run(args))
