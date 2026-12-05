"""Session binding and projection failures cannot replace valid current history."""

from dataclasses import replace
from typing import override
from uuid import uuid4

import pytest

from game_cli.experience.models import MatchInformation
from game_cli.experience.state import MatchState
from game_cli.game import Record
from game_cli.statistics.base import OutcomeClassifier
from game_cli.statistics.models import (
    RoundOutcome,
    SessionStatistics,
    StatisticsUnavailable,
)
from game_cli.statistics.projection import StatisticsProjection
from game_cli.statistics.trends import UnavailableOutcomeTrend
from game_engine.domain.identities import PlayerId, SessionId
from game_engine.domain.outcomes import (
    CompletedSession,
    CompletionReason,
    RecordedProgress,
)
from game_engine.domain.specification import MatrixSpecification


class BrokenClassifier(OutcomeClassifier[str]):
    @override
    def classify(self, record: Record[str], player: PlayerId) -> RoundOutcome:
        raise RuntimeError("classification failed")


class AllDraws(OutcomeClassifier[str]):
    @override
    def classify(self, record: Record[str], player: PlayerId) -> RoundOutcome:
        return RoundOutcome.DRAW


class AllLosses(OutcomeClassifier[str]):
    @override
    def classify(self, record: Record[str], player: PlayerId) -> RoundOutcome:
        return RoundOutcome.LOSS


def test_noncomplementary_outcomes_keep_scores_but_disable_three_way_trend(
    information: MatchInformation,
    specification: MatrixSpecification[str],
    records: tuple[Record[str], ...],
) -> None:
    state = MatchState(information, specification.catalogue, classifier=AllLosses())
    state.bind(records[0].decision.session)
    for record in records:
        assert state.accept(record)
    statistics = state.snapshot()
    assert isinstance(statistics, SessionStatistics)
    assert statistics.players.first.wins == statistics.players.second.wins == 0
    assert statistics.players.first.losses == statistics.players.second.losses == 5
    assert statistics.players.first.score == 6
    assert tuple(state.recent) == records
    trend = state.trend_snapshot()
    assert isinstance(trend, UnavailableOutcomeTrend)
    assert "complementary" in trend.reason


def test_binding_rejects_foreign_and_evicted_duplicates(
    information: MatchInformation,
    specification: MatrixSpecification[str],
    records: tuple[Record[str], ...],
) -> None:
    state = MatchState(information, specification.catalogue, 2)
    assert not state.accept(records[0])
    session = records[0].decision.session
    state.bind(session)
    state.bind(session)
    with pytest.raises(ValueError, match="rebound"):
        state.bind(SessionId(uuid4()))
    for record in records:
        assert state.accept(record)
    assert not state.accept(records[0])
    assert not state.accept(records[-1])
    foreign = replace(
        records[-1], decision=replace(records[-1].decision, session=SessionId(uuid4()))
    )
    assert not state.accept(foreign)
    assert tuple(state.recent) == records[-2:]
    snapshot = state.snapshot()
    assert isinstance(snapshot, SessionStatistics)
    assert snapshot.completed_rounds == 5
    assert (
        snapshot.players.first.wins,
        snapshot.players.first.losses,
        snapshot.players.first.draws,
    ) == (3, 1, 1)
    assert snapshot.players.first.score == 6


def test_finish_reconciles_the_last_committed_record_exactly_once(
    information: MatchInformation,
    specification: MatrixSpecification[str],
    records: tuple[Record[str], ...],
) -> None:
    state = MatchState(information, specification.catalogue, 2)
    state.bind(records[0].decision.session)
    for record in records[:-1]:
        state.accept(record)
    outcome = CompletedSession(
        records[0].decision.session,
        RecordedProgress(5, records[-1]),
        CompletionReason.ROUND_BUDGET_REACHED,
    )
    summary = state.finish(outcome)
    assert summary.recent == records[-2:]
    assert isinstance(summary.statistics, SessionStatistics)
    assert summary.statistics.completed_rounds == 5
    assert state.finish(outcome) == summary
    with pytest.raises(ValueError, match="identify this match"):
        state.finish(replace(outcome, session=SessionId(uuid4())))
    with pytest.raises(ValueError, match="final record"):
        state.finish(replace(outcome, progress=RecordedProgress(4, records[-1])))


def test_broken_statistics_preserve_final_committed_history(
    information: MatchInformation,
    specification: MatrixSpecification[str],
    records: tuple[Record[str], ...],
) -> None:
    state = MatchState(information, specification.catalogue, 2, BrokenClassifier())
    state.bind(records[0].decision.session)
    for record in records[:-1]:
        assert state.accept(record)
    outcome = CompletedSession(
        records[0].decision.session,
        RecordedProgress(5, records[-1]),
        CompletionReason.ROUND_BUDGET_REACHED,
    )
    summary = state.finish(outcome)
    assert summary.recent == records[-2:]
    assert isinstance(summary.statistics, StatisticsUnavailable)
    assert summary.statistics.reason == "classification failed"


def test_specialized_classifier_changes_counts_and_preserves_canonical_score(
    information: MatchInformation,
    specification: MatrixSpecification[str],
    records: tuple[Record[str], ...],
) -> None:
    state = MatchState(information, specification.catalogue, classifier=AllDraws())
    state.bind(records[0].decision.session)
    for record in records:
        state.accept(record)
    snapshot = state.snapshot()
    assert isinstance(snapshot, SessionStatistics)
    assert snapshot.players.first.draws == 5
    assert snapshot.players.first.wins == 0
    assert snapshot.players.first.score == 6


def test_failed_snapshot_still_reconciles_history_at_finish(
    information: MatchInformation,
    specification: MatrixSpecification[str],
    records: tuple[Record[str], ...],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state = MatchState(information, specification.catalogue, 2)
    state.bind(records[0].decision.session)
    state.accept(records[0])

    def failed_snapshot(self: StatisticsProjection[str]) -> SessionStatistics[str]:
        raise RuntimeError("snapshot failed")

    monkeypatch.setattr(StatisticsProjection, "snapshot", failed_snapshot)
    assert isinstance(state.snapshot(), StatisticsUnavailable)
    outcome = CompletedSession(
        records[0].decision.session,
        RecordedProgress(2, records[1]),
        CompletionReason.ROUND_BUDGET_REACHED,
    )
    summary = state.finish(outcome)
    assert summary.recent == records[:2]
    assert isinstance(summary.statistics, StatisticsUnavailable)
    assert summary.statistics.reason == "snapshot failed"


@pytest.mark.parametrize("capacity", [0, -1, True])
def test_history_capacity_is_validated(
    information: MatchInformation,
    specification: MatrixSpecification[str],
    capacity: int,
) -> None:
    with pytest.raises((ValueError, TypeError)):
        MatchState(information, specification.catalogue, capacity)
