"""A timing or memory label is valid only after the requested workload completed."""

from enum import StrEnum

from game_benchmarks.errors import BenchmarkError
from game_engine.domain.outcomes import CompletedSession
from game_engine.runtime.results import RunReport


class Workload(StrEnum):
    SCALAR = "scalar workload"
    APPLICATION = "application benchmark"
    HISTORY = "history memory workload"
    PROFILE = "profile workload"
    INTERACTIVE = "interactive profile workload"


def require_completed[RecordT](
    report: RunReport[RecordT], requested_rounds: int, workload: Workload
) -> CompletedSession[RecordT]:
    """Preserve the record type while rejecting partial or faulted evidence."""
    if report.diagnostics or report.callback_diagnostics.total_failures:
        raise BenchmarkError(f"{workload} returned diagnostic failures")
    outcome = report.outcome
    if not isinstance(outcome, CompletedSession):
        raise BenchmarkError(f"{workload} did not complete")
    completed = outcome.progress.completed_rounds
    if completed != requested_rounds:
        raise BenchmarkError(
            f"{workload} expected {requested_rounds} rounds; completed {completed}"
        )
    return outcome
