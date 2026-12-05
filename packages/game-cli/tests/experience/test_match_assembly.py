"""Typed two-policy and human plans use one runtime and bounded retained history."""

from dataclasses import replace
from enum import IntEnum
from io import StringIO
from typing import override

from fixed_policy.settings import FixedPolicySettings
from game_cli.experience.match import HumanPlan, MatrixMatch, PolicyPlan
from game_cli.experience.models import HumanIdentity, MatchInformation, PolicyIdentity
from game_cli.experience.state import MatchState
from game_cli.experience.terminal import ExperiencePresentationFactory
from game_cli.game import Observation, Record
from game_cli.labels.catalogue import CatalogueLabels
from game_cli.opponent import ConfiguredOpponent
from game_cli.parsing.catalogue import CatalogueInputParser
from game_cli.sessions.control import PlaybackControl
from game_cli.statistics.models import SessionStatistics
from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.feedback import (
    PolicyFeedback,
    RoundCompleted,
    SessionStarted,
)
from game_engine.domain.outcomes import CancelledSession, CompletedSession
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.duration.fixed import FixedRounds
from game_engine.duration.until_exit import UntilExit
from game_engine.history.retained import RetainedHistory


class Direction(IntEnum):
    NORTH = 10
    EAST = 20
    SOUTH = 30
    WEST = 40


class FeedbackCounter(
    FeedbackReceiver[PolicyFeedback[Observation[Direction], Direction]]
):
    def __init__(self) -> None:
        self.started = 0
        self.rounds = 0
        self.finished = 0

    @override
    def receive(
        self, feedback: PolicyFeedback[Observation[Direction], Direction], /
    ) -> None:
        if isinstance(feedback, SessionStarted):
            self.started += 1
        elif isinstance(feedback, RoundCompleted):
            self.rounds += 1
        else:
            self.finished += 1


def test_four_choice_integer_enum_prepared_match_and_feedback() -> None:
    specification = MatrixSpecification(
        ChoiceCatalogue(tuple(Direction)),
        tuple(tuple(float(i - j) for j in range(4)) for i in range(4)),
    )
    labels = CatalogueLabels(
        specification.catalogue, ("North", "East", "South", "West")
    )
    first_feedback, second_feedback = FeedbackCounter(), FeedbackCounter()
    first = ConfiguredOpponent(
        FixedPolicySettings[Direction](choice=Direction.WEST).build(
            specification.catalogue
        ),
        (first_feedback,),
    )
    second = ConfiguredOpponent(
        FixedPolicySettings[Direction](choice=Direction.NORTH).build(
            specification.catalogue
        ),
        (second_feedback,),
    )
    information = MatchInformation(
        "Directions",
        PlayerPair(
            PolicyIdentity("west", "West bot", "fixed"),
            PolicyIdentity("north", "North bot", "fixed"),
        ),
        "Five rounds",
        17,
    )
    match = MatrixMatch(
        specification,
        labels,
        PlayerPair(PolicyPlan(first), PolicyPlan(second)),
        information,
        FixedRounds(5),
        history_limit=2,
    )
    state = MatchState(information, match.catalogue, match.history_limit)
    output = StringIO()
    plan = match.build(
        StringIO(),
        output,
        ExperiencePresentationFactory(labels, state),
        PlaybackControl(),
    )
    history = RetainedHistory[Record[Direction]](2)
    plan = replace(plan, history_factory=lambda: history)
    state.bind(plan.context.session)
    report = plan.run()
    assert isinstance(report.outcome, CompletedSession)
    assert report.outcome.progress.completed_rounds == 5
    assert history.window().start_ordinal == 3
    assert history.window().total_records == 5
    assert len(history.window().records) == 2
    assert (first_feedback.started, first_feedback.rounds, first_feedback.finished) == (
        1,
        5,
        1,
    )
    assert (
        second_feedback.started,
        second_feedback.rounds,
        second_feedback.finished,
    ) == (1, 5, 1)
    snapshot = state.snapshot()
    assert isinstance(snapshot, SessionStatistics)
    assert snapshot.players.first.wins == 5
    assert snapshot.players.first.score == 15
    assert snapshot.players.first.actions[-1].action is Direction.WEST
    assert "West bot=West, North bot=North" in output.getvalue()
    assert "Choose" not in output.getvalue()


def test_until_exit_keeps_one_human_session_and_summary(
    information: MatchInformation,
    specification: MatrixSpecification[str],
    labels: CatalogueLabels[str],
) -> None:
    information = replace(
        information,
        participants=PlayerPair(
            HumanIdentity("Player"), PolicyIdentity("alpha", "Alpha bot", "fixed")
        ),
        duration="Until exit",
    )
    opponent = ConfiguredOpponent(
        FixedPolicySettings[str](choice="a").build(specification.catalogue), ()
    )
    match = MatrixMatch(
        specification,
        labels,
        PlayerPair(HumanPlan(CatalogueInputParser(labels)), PolicyPlan(opponent)),
        information,
        UntilExit(),
        history_limit=2,
    )
    state = MatchState(information, specification.catalogue, 2)
    output = StringIO()
    plan = match.build(
        StringIO("invalid\nDelta\nBeta\nq\n"),
        output,
        ExperiencePresentationFactory(labels, state),
        PlaybackControl(),
    )
    state.bind(plan.context.session)
    report = plan.run()
    assert isinstance(report.outcome, CancelledSession)
    assert report.outcome.progress.completed_rounds == 2
    assert [record.decision.round_number for record in state.recent] == [1, 2]
    assert all(
        record.decision.session == plan.context.session for record in state.recent
    )
    assert "Invalid choice" in output.getvalue()
    assert "Exited after 2 rounds" in output.getvalue()
    assert "Player=Delta, Alpha bot=Alpha" in output.getvalue()
