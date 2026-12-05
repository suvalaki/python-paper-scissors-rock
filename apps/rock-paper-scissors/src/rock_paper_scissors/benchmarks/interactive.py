"""Profile terminal gameplay through the application's callback lifecycle."""

import sys

from pydantic import BaseModel, ValidationError
from pydantic_settings import CliApp, SettingsError

from game_benchmarks.console_labels import ConsoleStageLabeler
from game_benchmarks.errors import BenchmarkError
from game_benchmarks.json_output import write_snapshot
from game_benchmarks.reporting import operation_reports
from game_benchmarks.schemas import NonnegativeInt, OperationReport
from game_benchmarks.settings import InteractiveSettings
from game_benchmarks.telemetry import BenchmarkTelemetry, session_counts
from game_benchmarks.validation import Workload, require_completed
from game_cli.terminal import run_terminal, write_diagnostic
from game_engine.domain.decisions import CancellationReason
from game_engine.domain.outcomes import (
    CancelledSession,
    CompletedSession,
    FailedSession,
)
from game_engine.measurement.samples import Operation
from rock_paper_scissors.benchmarks.application import configure_game


class InteractiveReport(BaseModel):
    completed_rounds: NonnegativeInt
    operations: list[OperationReport]


def _profile(settings: InteractiveSettings) -> int:
    telemetry = BenchmarkTelemetry(1024, ConsoleStageLabeler())
    application, command = configure_game(telemetry, settings.rounds, settings.seed)
    result = application.play(command, sys.stdin, sys.stdout)
    telemetry.require_healthy()
    if (
        isinstance(result.outcome, FailedSession)
        or result.diagnostics
        or result.callback_diagnostics.total_failures
    ):
        raise BenchmarkError("profile session did not finish cleanly")
    if isinstance(result.outcome, CompletedSession):
        require_completed(result, settings.rounds, Workload.INTERACTIVE)
    rounds = result.outcome.progress.completed_rounds
    attempts = rounds + int(isinstance(result.outcome, CancelledSession))
    expected = session_counts(rounds)
    expected.update(
        {
            Operation.CONFIGURATION: 1,
            Operation.ASSEMBLY: 1,
            Operation.HUMAN_DECISION: attempts,
            Operation.POLICY_DECISION: rounds,
        }
    )
    telemetry.require_counts(expected)
    telemetry.require_minimums(
        {
            Operation.PROMPT: attempts,
            Operation.HUMAN_WAIT: attempts,
            Operation.INPUT_VALIDATION: rounds,
            Operation.OUTPUT: rounds + 1,
        }
    )
    write_snapshot(
        settings.output,
        InteractiveReport(
            completed_rounds=rounds,
            operations=operation_reports(telemetry.timings),
        ),
    )
    if (
        isinstance(result.outcome, CancelledSession)
        and result.outcome.reason is CancellationReason.INTERRUPTED
    ):
        return 130
    return 0


def _run(args: list[str] | None) -> int:
    try:
        settings = CliApp.run(
            InteractiveSettings, cli_args=args, cli_exit_on_error=False
        )
    except (SettingsError, ValidationError) as exc:
        write_diagnostic(f"Configuration error: {exc}")
        return 2
    try:
        return _profile(settings)
    except (OSError, RuntimeError, SettingsError, ValidationError) as exc:
        write_diagnostic(f"Profile error: {exc}")
        return 1


def main(args: list[str] | None = None) -> int:
    return run_terminal(lambda: _run(args))
