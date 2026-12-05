"""Outcome trends are mathematical projections over generic committed records."""

import gc
import tracemalloc
from dataclasses import replace
from enum import IntEnum
from io import StringIO
from typing import override
from uuid import uuid4

import pytest
from rich.console import Console

from game_cli.game import Record
from game_cli.statistics.base import OutcomeClassifier
from game_cli.statistics.exponential_outcomes import ExponentialOutcomeProjection
from game_cli.statistics.models import RoundOutcome, StatisticsUnavailable
from game_cli.statistics.projection import StatisticsProjection
from game_cli.statistics.trends import (
    EmptyOutcomeTrend,
    ObservedOutcomeTrend,
    OutcomeBarModel,
    OutcomeShares,
    UnavailableOutcomeTrend,
)
from game_cli.tui.shell.outcome_bars import OutcomeBarsView
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import (
    DecisionId,
    PlayerId,
    SessionContext,
    SessionId,
)
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules


class Move(IntEnum):
    LOW = 17
    MIDDLE = 41
    HIGH = 93
    TOP = 204


class AllLosses(OutcomeClassifier[Move]):
    @override
    def classify(self, record: Record[Move], player: PlayerId) -> RoundOutcome:
        return RoundOutcome.LOSS


def test_noncomplementary_classifier_cannot_invent_a_second_player_win() -> None:
    trend = ExponentialOutcomeProjection[Move](classifier=AllLosses())
    with pytest.raises(ValueError, match="complementary"):
        trend.accept(step(environment(), RoundOutcome.LOSS))
    assert trend.snapshot() == EmptyOutcomeTrend(20)


def environment(tolerance: float = 0) -> MatrixEnvironment[Move]:
    actions = tuple(Move)
    specification = MatrixSpecification(
        ChoiceCatalogue(actions),
        tuple(tuple(float(i - j) for j in range(4)) for i in range(4)),
        tolerance,
    )
    result = MatrixEnvironment(ZeroSumMatrixRules(specification))
    result.reset(SessionContext(SessionId(uuid4())))
    return result


def step(game: MatrixEnvironment[Move], outcome: RoundOutcome) -> Record[Move]:
    actions = {
        RoundOutcome.WIN: PlayerPair(Move.TOP, Move.LOW),
        RoundOutcome.DRAW: PlayerPair(Move.MIDDLE, Move.MIDDLE),
        RoundOutcome.LOSS: PlayerPair(Move.LOW, Move.TOP),
    }
    return game.step(
        JointAction(
            DecisionId(game.state.context.session, game.state.completed_rounds + 1),
            actions[outcome],
        )
    )


def observed(projection: ExponentialOutcomeProjection[Move]) -> ObservedOutcomeTrend:
    snapshot = projection.snapshot()
    assert isinstance(snapshot, ObservedOutcomeTrend)
    return snapshot


def test_first_outcome_is_one_hot_and_default_alpha_is_two_over_twenty_one() -> None:
    projection = ExponentialOutcomeProjection[Move]()
    assert projection.snapshot() == EmptyOutcomeTrend(20)
    assert projection.alpha == pytest.approx(2 / 21)
    game = environment()
    projection.accept(step(game, RoundOutcome.WIN))
    assert observed(projection).shares == OutcomeShares(1, 0, 0)
    projection.accept(step(game, RoundOutcome.DRAW))
    assert observed(projection).shares == OutcomeShares(19 / 21, 2 / 21, 0)


def test_known_exponential_sequence_and_span_one_follow_actual_outcomes() -> None:
    game = environment()
    projection = ExponentialOutcomeProjection[Move](span=3)
    latest = ExponentialOutcomeProjection[Move](span=1)
    expectations = (
        (RoundOutcome.WIN, OutcomeShares(1, 0, 0)),
        (RoundOutcome.DRAW, OutcomeShares(0.5, 0.5, 0)),
        (RoundOutcome.LOSS, OutcomeShares(0.25, 0.25, 0.5)),
        (RoundOutcome.LOSS, OutcomeShares(0.125, 0.125, 0.75)),
    )
    for index, (outcome, expected) in enumerate(expectations, 1):
        record = step(game, outcome)
        projection.accept(record)
        latest.accept(record)
        assert observed(projection).shares == expected
        assert observed(projection).samples == index
        assert observed(latest).shares == OutcomeShares(
            float(outcome is RoundOutcome.WIN),
            float(outcome is RoundOutcome.DRAW),
            float(outcome is RoundOutcome.LOSS),
        )


def test_duplicate_is_ignored_but_older_gapped_and_foreign_records_are_rejected() -> (
    None
):
    game = environment()
    records = tuple(step(game, outcome) for outcome in RoundOutcome)
    projection = ExponentialOutcomeProjection[Move]()
    with pytest.raises(ValueError, match="in order"):
        projection.accept(records[1])
    projection.accept(records[0])
    snapshot = projection.snapshot()
    projection.accept(records[0])
    assert projection.snapshot() == snapshot
    with pytest.raises(ValueError, match="in order"):
        projection.accept(records[2])
    assert projection.snapshot() == snapshot
    projection.accept(records[1])
    snapshot = projection.snapshot()
    with pytest.raises(ValueError, match="in order"):
        projection.accept(records[0])
    with pytest.raises(ValueError, match="one session"):
        projection.accept(step(environment(), RoundOutcome.WIN))
    assert projection.snapshot() == snapshot


def test_invalid_record_identity_does_not_advance_the_projection() -> None:
    record = step(environment(), RoundOutcome.WIN)
    altered = replace(record, decision=DecisionId(SessionId(uuid4()), 1))
    projection = ExponentialOutcomeProjection[Move]()
    with pytest.raises(ValueError, match="differs from its decision"):
        projection.accept(altered)
    assert projection.snapshot() == EmptyOutcomeTrend(20)


class DrawClassifier(OutcomeClassifier[Move]):
    @override
    def classify(self, record: Record[Move], player: PlayerId) -> RoundOutcome:
        return RoundOutcome.DRAW


def test_injected_classifier_is_used_and_default_classifier_respects_tolerance() -> (
    None
):
    record = step(environment(tolerance=4), RoundOutcome.WIN)
    default = ExponentialOutcomeProjection[Move]()
    default.accept(record)
    assert observed(default).shares == OutcomeShares(0, 1, 0)
    custom = ExponentialOutcomeProjection[Move](classifier=DrawClassifier())
    custom.accept(step(environment(), RoundOutcome.WIN))
    assert observed(custom).shares == OutcomeShares(0, 1, 0)


@pytest.mark.parametrize("span", (0, -1, True))
def test_invalid_spans_are_rejected(span: int) -> None:
    with pytest.raises((TypeError, ValueError)):
        ExponentialOutcomeProjection[Move](span)


@pytest.mark.parametrize(
    "values", ((float("nan"), 0.0, 1.0), (-0.1, 0.1, 1.0), (1.0, 1.0, 1.0))
)
def test_invalid_proportions_are_not_valid_trend_states(
    values: tuple[float, float, float],
) -> None:
    with pytest.raises(ValueError):
        OutcomeShares(*values)


def test_long_stream_stays_normalized_without_retaining_history() -> None:
    game = environment()
    projection = ExponentialOutcomeProjection[Move]()
    outcomes = tuple(RoundOutcome)
    for index in range(100):
        projection.accept(step(game, outcomes[index % 3]))
    tracemalloc.start()
    try:
        gc.collect()
        before, _ = tracemalloc.get_traced_memory()
        for index in range(6000):
            projection.accept(step(game, outcomes[index % 3]))
        gc.collect()
        after, _ = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    snapshot = observed(projection)
    assert snapshot.samples == 6100
    assert sum(
        (snapshot.shares.first_win, snapshot.shares.draw, snapshot.shares.second_win)
    ) == pytest.approx(1)
    assert after - before < 64 * 1024


def populated_bar() -> OutcomeBarModel[Move]:
    game = environment()
    statistics = StatisticsProjection(
        game.observe(PlayerId.FIRST).specification.catalogue
    )
    trend = ExponentialOutcomeProjection[Move]()
    for outcome in (RoundOutcome.WIN, RoundOutcome.DRAW, RoundOutcome.LOSS):
        record = step(game, outcome)
        statistics.accept(record)
        trend.accept(record)
    return OutcomeBarModel(statistics.snapshot(), trend.snapshot())


def render(model: OutcomeBarModel[Move], width: int) -> tuple[str, str]:
    view = OutcomeBarsView[Move]()
    assert view.widget.id == "outcome-bars"
    view.present(model)
    console = Console(
        width=width,
        height=40,
        record=True,
        file=StringIO(),
        force_terminal=True,
        color_system="truecolor",
        no_color=False,
        legacy_windows=False,
    )
    console.print(view.widget.content)
    return console.export_text(clear=False), console.export_svg(title="Outcome bars")


@pytest.mark.parametrize("width", (18, 20, 25, 30))
def test_bars_fit_narrow_columns_and_preserve_labels_percentages_and_rgb_colors(
    width: int,
) -> None:
    text, svg = render(populated_bar(), width)
    assert all(len(line) <= width for line in text.splitlines())
    assert text.index("P1 win") < text.index("Draw") < text.index("P2 win")
    assert "33.3%" in text
    assert "81.9%" in text and "8.6%" in text and "9.5%" in text
    assert "EMA span 20" in text and "alpha=2/21" in text
    assert len([line for line in text.splitlines() if "█" in line]) == 2
    assert all(color in svg for color in ("#4ade80", "#facc15", "#fb7185"))


def test_empty_and_unavailable_states_do_not_invent_percentages_or_parse_markup() -> (
    None
):
    empty = StatisticsProjection[Move](ChoiceCatalogue(tuple(Move))).snapshot()
    text, _ = render(OutcomeBarModel(empty, EmptyOutcomeTrend(20)), 25)
    assert "No completed rounds" in text and "No outcome samples" in text
    assert "%" not in text and "█" not in text
    populated = populated_bar()
    text, _ = render(
        OutcomeBarModel(StatisticsUnavailable("[bold]missing[/bold]"), populated.trend),
        30,
    )
    assert "[bold]missing[/bold]" in text
    assert "unavailable" in text and "%" not in text and "█" not in text


def test_unavailable_trend_preserves_valid_all_time_percentages() -> None:
    model = populated_bar()
    text, _ = render(
        OutcomeBarModel(
            model.statistics, UnavailableOutcomeTrend(20, "unsupported outcomes")
        ),
        30,
    )
    assert "33.3%" in text
    normalized = " ".join(text.split())
    assert "EMA unavailable" in normalized and "unsupported outcomes" in normalized
    assert len([line for line in text.splitlines() if "█" in line]) == 1
