"""Cancellation and failure preserve explicit progress without fake actions."""

from typing import Literal, assert_type

import pytest

from game_engine.domain.choices import ChoiceId
from game_engine.domain.decisions import (
    CancellationReason,
    CancelledDecision,
    Decision,
    SelectedAction,
)
from game_engine.domain.feedback import SessionEndReason, SessionFinished
from game_engine.domain.identities import PlayerId, SessionId
from game_engine.domain.outcomes import (
    CancelledSession,
    CompletedSession,
    CompletionReason,
    FailedSession,
    Failure,
    FailureKind,
    NoProgress,
    RecordedProgress,
    SessionOutcome,
)


def test_participant_cancellation_has_no_action() -> None:
    decision: Decision[ChoiceId] = CancelledDecision(CancellationReason.INPUT_CLOSED)
    assert isinstance(decision, CancelledDecision)
    assert not hasattr(decision, "action")
    selected: Decision[ChoiceId] = SelectedAction(ChoiceId(2))
    assert selected.action == ChoiceId(2)


def test_no_progress_is_distinct_from_recorded_progress() -> None:
    empty = NoProgress()
    assert_type(empty.completed_rounds, Literal[0])
    assert empty.completed_rounds == 0
    assert not hasattr(empty, "last_record")
    recorded = RecordedProgress(2, ChoiceId(1))
    assert_type(recorded.last_record, ChoiceId)
    assert recorded.completed_rounds == 2


@pytest.mark.parametrize("count", [0, -1, True])
def test_recorded_progress_requires_a_positive_count(count: int) -> None:
    with pytest.raises(ValueError, match="completed_rounds"):
        RecordedProgress(count, ChoiceId(0))


def test_outcome_variants_preserve_last_committed_record(session_id: SessionId) -> None:
    record = ChoiceId(1)
    progress = RecordedProgress(1, record)
    completed: SessionOutcome[ChoiceId] = CompletedSession(
        session_id, progress, CompletionReason.ROUND_BUDGET_REACHED
    )
    cancelled: SessionOutcome[ChoiceId] = CancelledSession(
        session_id, progress, CancellationReason.REQUESTED
    )
    failed: SessionOutcome[ChoiceId] = FailedSession(
        session_id, progress, Failure(FailureKind.RENDERING, "presentation failed")
    )
    assert completed.progress.last_record is record
    assert isinstance(cancelled.progress, RecordedProgress)
    assert cancelled.progress.last_record is record
    assert isinstance(failed.progress, RecordedProgress)
    assert failed.progress.last_record is record
    before_first: SessionOutcome[ChoiceId] = CancelledSession(
        session_id, NoProgress(), CancellationReason.INTERRUPTED
    )
    assert isinstance(before_first.progress, NoProgress)


@pytest.mark.parametrize("message", ["", " ", "\n\t"])
def test_blank_failure_diagnostics_are_rejected(message: str) -> None:
    with pytest.raises(ValueError, match="blank"):
        Failure(FailureKind.COMMUNICATION, message)


def test_session_feedback_can_finish_without_disclosing_failure_details(
    session_id: SessionId,
) -> None:
    feedback = SessionFinished(session_id, PlayerId.FIRST, 0, SessionEndReason.FAILED)
    assert not hasattr(feedback, "failure")
    assert not hasattr(feedback, "last_record")
    with pytest.raises(ValueError, match="completed_rounds"):
        SessionFinished(session_id, PlayerId.FIRST, -1, SessionEndReason.CANCELLED)
