"""The benchmark command writes explicitly versioned evidence without timing assertions."""

from pathlib import Path

from pydantic import ValidationError
from pydantic_settings import CliApp, SettingsError

from game_benchmarks.artifacts import publish_report
from game_benchmarks.settings import BenchmarkSettings
from game_benchmarks.suite import profile_workload, run_suite
from game_cli.terminal import run_terminal, write_diagnostic


def _run(args: list[str] | None) -> int:
    try:
        settings = CliApp.run(BenchmarkSettings, cli_args=args, cli_exit_on_error=False)
    except (SettingsError, ValidationError) as exc:
        write_diagnostic(f"Configuration error: {exc}")
        return 2
    try:
        report = run_suite(settings, Path.cwd())
        profile = profile_workload(settings)
        publish_report(settings.output, report, profile)
        try:
            print(
                f"Wrote {settings.output}; instrumentation wall-time ratio {report.instrumentation_wall_ratio:.3f}x"
            )
        except ValueError as exc:
            write_diagnostic(f"Benchmark output error: {exc}")
            return 1
    except (OSError, RuntimeError, SettingsError, ValidationError) as exc:
        write_diagnostic(f"Benchmark error: {exc}")
        return 1
    return 0


def main(args: list[str] | None = None) -> int:
    return run_terminal(lambda: _run(args))
