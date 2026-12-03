"""Committed progress and the first process-control failure survive finalization."""

from dataclasses import dataclass, field

from game_engine.callbacks.errors import exception_text
from game_engine.domain.decisions import CancellationReason
from game_engine.domain.identities import SessionId
from game_engine.domain.outcomes import (
    CancelledSession,
    FailedSession,
    Failure,
    FailureKind,
    NoProgress,
    Progress,
    RecordedProgress,
    SessionOutcome,
)
from game_engine.runtime.results import RunReport


@dataclass(slots=True)
class ExecutionState[RecordT]:
    progress: Progress[RecordT] = field(default_factory=NoProgress)
    primary: BaseException | None = None
    diagnostics: list[Failure] = field(default_factory=list)
    report: RunReport[RecordT] | None = None
    closed: set[int] = field(default_factory=set)

    def commit(self, record: RecordT) -> None:
        self.progress = RecordedProgress(self.progress.completed_rounds + 1, record)

    def capture(self, error: BaseException) -> None:
        if self.primary is None:
            self.primary = error
        elif self.primary is not error:
            BaseException.add_note(
                self.primary, f"Finalization also raised: {exception_text(error)}"
            )

    def aborted(self, session: SessionId) -> SessionOutcome[RecordT]:
        if isinstance(self.primary, Exception):
            return FailedSession(
                session,
                self.progress,
                Failure(FailureKind.RUNTIME, exception_text(self.primary)),
            )
        reason = (
            CancellationReason.INTERRUPTED
            if isinstance(self.primary, KeyboardInterrupt)
            else CancellationReason.REQUESTED
        )
        return CancelledSession(session, self.progress, reason)
