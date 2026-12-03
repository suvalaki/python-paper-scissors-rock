"""A successful session cannot claim an empty history."""

from game_engine.domain.identities import SessionId
from game_engine.domain.outcomes import (
    CompletedSession,
    CompletionReason,
    NoProgress,
)


def misuse(session: SessionId) -> None:
    CompletedSession(session, NoProgress(), CompletionReason.ROUND_BUDGET_REACHED)
