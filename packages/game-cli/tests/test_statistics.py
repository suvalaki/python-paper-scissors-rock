"""Statistics retain exact committed counts while complete history is absent."""

from dataclasses import replace
from uuid import UUID

import pytest

from game_cli.statistics.models import RoundOutcome
from game_cli.statistics.projection import StatisticsProjection
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import DecisionId, SessionContext, SessionId
from game_engine.domain.outcomes import (
    CompletedSession,
    CompletionReason,
    RecordedProgress,
)
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules

type Record = Transition[MatrixObservation[int], int]


def records() -> tuple[ChoiceCatalogue[int], tuple[Record, ...]]:
    catalogue = ChoiceCatalogue((0, 1, 2))
    specification = MatrixSpecification(
        catalogue, ((0.0, -1.0, 1.0), (1.0, 0.0, -1.0), (-1.0, 1.0, 0.0))
    )
    env = MatrixEnvironment(ZeroSumMatrixRules(specification))
    context = SessionContext(SessionId(UUID(int=61)))
    env.reset(context)
    actions = ((1, 0), (1, 0), (0, 0), (0, 1), (0, 1), (2, 1))
    return catalogue, tuple(
        env.step(JointAction(DecisionId(context.session, index), PlayerPair(*pair)))
        for index, pair in enumerate(actions, 1)
    )


def test_statistics_use_all_rounds_for_rate_and_canonical_scores() -> None:
    catalogue, history = records()
    projection = StatisticsProjection(catalogue)
    for record in history:
        projection.accept(record)
    projection.accept(history[-1])
    projection.accept(history[0])
    stats = projection.snapshot()
    assert stats.completed_rounds == 6
    first, second = stats.players.first, stats.players.second
    assert (first.wins, first.losses, first.draws, first.score) == (3, 2, 1, 1)
    assert (second.wins, second.losses, second.draws, second.score) == (2, 3, 1, -1)
    assert first.win_rate == 0.5
    assert tuple(cell.count for cell in first.actions) == (3, 2, 1)
    assert first.current_streak is not None
    assert first.current_streak.outcome is RoundOutcome.WIN
    assert first.current_streak.length == 1
    assert (
        first.longest_win_streak,
        first.longest_loss_streak,
        first.longest_draw_streak,
    ) == (2, 2, 1)


def test_final_record_reconciliation_covers_delivery_failure_once() -> None:
    catalogue, history = records()
    projection = StatisticsProjection(catalogue)
    for record in history[:-1]:
        projection.accept(record)
    last = history[-1]
    outcome = CompletedSession(
        last.decision.session,
        RecordedProgress(6, last),
        CompletionReason.ROUND_BUDGET_REACHED,
    )
    projection.reconcile(outcome)
    first = projection.snapshot()
    projection.reconcile(outcome)
    assert projection.snapshot() == first
    assert first.completed_rounds == 6


def test_projection_rejects_missing_rounds_or_another_session() -> None:
    catalogue, history = records()
    projection = StatisticsProjection(catalogue)
    assert projection.snapshot().players.first.win_rate == 0
    with pytest.raises(ValueError, match="every committed round"):
        projection.accept(history[1])
    projection.accept(history[0])
    other = replace(history[1], decision=DecisionId(SessionId(UUID(int=62)), 2))
    with pytest.raises(ValueError, match="one session"):
        projection.accept(other)
