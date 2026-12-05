"""Single diagnostic snapshots complement pyperf's comparative timing results."""

from pathlib import Path

from pydantic import BaseModel, ValidationError
from pydantic_settings import CliApp, SettingsError

from game_benchmarks.history_growth import history_memory
from game_benchmarks.json_output import write_snapshot
from game_benchmarks.observed import observed_timings
from game_benchmarks.profiles.base import ApplicationMeasurements
from game_benchmarks.profiles.empty import EmptyApplicationMeasurements
from game_benchmarks.profiling import profile_workload
from game_benchmarks.reporting import (
    git_revision,
    operation_reports,
    source_fingerprint,
)
from game_benchmarks.schemas import MemoryPoint, OperationReport
from game_benchmarks.settings import DiagnosticSettings, WorkloadSettings
from game_cli.terminal import run_terminal, write_diagnostic


class DiagnosticReport(BaseModel):
    workload: WorkloadSettings
    git_revision: str
    source_sha256: str
    operations: list[OperationReport]
    application_operations: list[OperationReport]
    history_memory: list[MemoryPoint]


_NO_APPLICATION = EmptyApplicationMeasurements()


def diagnose(
    settings: DiagnosticSettings,
    root: Path,
    application_timings: ApplicationMeasurements = _NO_APPLICATION,
) -> None:
    workload = settings.workload()
    report = DiagnosticReport(
        workload=workload,
        git_revision=git_revision(root),
        source_sha256=source_fingerprint(root),
        operations=operation_reports(observed_timings(workload)),
        application_operations=operation_reports(
            application_timings(workload.rounds, workload.seed, workload.sample_limit)
        ),
        history_memory=history_memory(workload.rounds, workload.choices, workload.seed),
    )
    if settings.profile is not None:
        profile_workload(workload, settings.profile)
    write_snapshot(settings.output, report)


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
