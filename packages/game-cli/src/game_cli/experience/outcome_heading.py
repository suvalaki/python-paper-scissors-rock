"""Describe canonical completion consistently in text and widget summaries."""

from collections.abc import Hashable

from game_cli.experience.words import counted
from game_cli.game import Outcome
from game_engine.domain.outcomes import CancelledSession, CompletedSession


def outcome_heading[ActionT: Hashable](outcome: Outcome[ActionT]) -> str:
    rounds = counted(outcome.progress.completed_rounds, "round")
    if isinstance(outcome, CompletedSession):
        return f"Completed {rounds}."
    if isinstance(outcome, CancelledSession):
        return f"Exited after {rounds} ({outcome.reason.name.lower()})."
    return f"Failed after {rounds}: {outcome.failure.message}"
