"""Only worker launch is application-specific; pyperf owns the measurement loop."""

import subprocess  # nosec B404
import sys
from pathlib import Path

from pydantic import ValidationError
from pydantic_settings import CliApp, SettingsError

from game_benchmarks.reporting import git_revision, source_fingerprint
from game_cli.terminal import run_terminal, write_diagnostic
from policy_training.benchmark_settings import BenchmarkJob, BenchmarkSettings


def run_benchmark(settings: BenchmarkSettings, root: Path) -> None:
    if settings.output.exists():
        raise ValueError("select a new pyperf output file")
    settings.output.parent.mkdir(parents=True, exist_ok=True)
    job = BenchmarkJob(
        experiment=settings.experiment,
        segments=settings.segments,
        revision=git_revision(root),
        source_sha256=source_fingerprint(root),
    )
    command = [
        sys.executable,
        "-m",
        "policy_training.benchmark_worker",
        job.model_dump_json(),
        "--output",
        str(settings.output.resolve()),
    ]
    for flag, value in (
        ("--processes", settings.processes),
        ("--values", settings.values),
        ("--loops", settings.loops),
        ("--warmups", settings.warmups),
    ):
        if value is not None:
            command.extend((flag, str(value)))
    subprocess.run(command, check=True)  # nosec B603


def _run(
    args: list[str] | None, settings_type: type[BenchmarkSettings] = BenchmarkSettings
) -> int:
    try:
        settings = CliApp.run(settings_type, cli_args=args, cli_exit_on_error=False)
    except (ValidationError, SettingsError) as error:
        write_diagnostic(f"Configuration error: {error}")
        return 2
    try:
        run_benchmark(settings, Path.cwd())
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        write_diagnostic(f"Benchmark error: {error}")
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


def main(args: list[str] | None = None) -> int:
    return run_terminal(lambda: _run(args))


def run_with_settings(
    args: list[str] | None, settings_type: type[BenchmarkSettings]
) -> int:
    return run_terminal(lambda: _run(args, settings_type))
