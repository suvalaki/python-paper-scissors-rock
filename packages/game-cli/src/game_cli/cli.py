"""Shared result-to-process mapping; concrete entry points belong to applications."""

from game_cli.terminal import run_terminal, write_diagnostic
from game_engine.domain.decisions import CancellationReason
from game_engine.domain.outcomes import CancelledSession, FailedSession
from game_engine.runtime.results import RunReport


def exit_code[RecordT](report: RunReport[RecordT]) -> int:
    if isinstance(report.outcome, FailedSession) or report.diagnostics:
        return 1
    if (
        isinstance(report.outcome, CancelledSession)
        and report.outcome.reason is CancellationReason.INTERRUPTED
    ):
        return 130
    return 0


def main(args: list[str] | None = None) -> int:
    def migrated() -> int:
        write_diagnostic(
            "game-cli is a library. Run rock-paper-scissors (or matrix-game), "
            "or python -m rock_paper_scissors."
        )
        return 2

    return run_terminal(migrated)
