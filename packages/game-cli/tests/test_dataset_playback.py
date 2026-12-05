"""Finite policy playback uses relative indexing and advances only on feedback."""

from uuid import uuid4

import pytest

from game_cli.playback import PlaybackOpponent, PlaybackSelection
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.decisions import JointAction
from game_engine.domain.feedback import (
    RoundCompleted,
    SessionEndReason,
    SessionFinished,
    SessionStarted,
)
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

CATALOGUE = ChoiceCatalogue((10, 20, 30))
SPEC = MatrixSpecification(
    CATALOGUE, ((0.0, -1.0, 1.0), (1.0, 0.0, -1.0), (-1.0, 1.0, 0.0))
)


def test_selection_is_relative_bounded_and_immutable() -> None:
    actions = [10, 20, 30, 20, 10]
    opponent = PlaybackSelection(1, 100).opponent(actions, CATALOGUE, first=1, stop=4)
    assert opponent.count == 2 and opponent.actions == (30, 20)
    actions[2] = 20
    assert opponent.actions == (30, 20)
    assert PlaybackSelection(1).opponent(actions, CATALOGUE).count == 4
    assert PlaybackSelection(0, 1).opponent(actions, CATALOGUE).actions == (10,)
    assert opponent.prepare().policy is not opponent.prepare().policy


@pytest.mark.parametrize(
    ("start", "count", "first", "stop"),
    (
        (-1, None, 0, None),
        (True, None, 0, None),
        (0, False, 0, None),
        (0, 0, 0, None),
        (0, None, 2, 2),
        (0, None, 3, 2),
        (0, None, 0, 10),
        (2, None, 1, 3),
        (0, None, -1, None),
    ),
)
def test_invalid_offsets_and_ranges(
    start: int, count: int | None, first: int, stop: int | None
) -> None:
    with pytest.raises(ValueError):
        PlaybackSelection(start, count).opponent(
            [10, 20, 30], CATALOGUE, first=first, stop=stop
        )


def test_invalid_playback_contents() -> None:
    with pytest.raises(ValueError, match="nonempty"):
        PlaybackOpponent(CATALOGUE, ())
    with pytest.raises(ValueError, match="catalogue"):
        PlaybackSelection().opponent((70,), CATALOGUE)


@pytest.mark.parametrize("seat", tuple(PlayerId))
def test_actor_repeats_decisions_until_feedback_and_restarts_each_session(
    seat: PlayerId,
) -> None:
    selected = PlaybackSelection(start=1, count=3).opponent(
        (10, 20, 30, 10, 30), CATALOGUE
    )
    configured = selected.prepare()
    (receiver,) = configured.feedback
    game = MatrixEnvironment(ZeroSumMatrixRules(SPEC))
    for limit in (1, 3):
        session = SessionId(uuid4())
        obs = game.reset(SessionContext(session)).for_player(seat)
        receiver.receive(SessionStarted(session, seat, obs))
        for i, expected in enumerate((20, 30, 10)[:limit], start=1):
            assert configured.policy.choose(obs) == expected
            assert configured.policy.choose(obs) == expected
            choices = (
                PlayerPair(expected, 10)
                if seat == PlayerId.FIRST
                else PlayerPair(10, expected)
            )
            decision = DecisionId(session, i)
            record = game.step(JointAction(decision, choices)).players.for_player(seat)
            feedback = RoundCompleted(decision, seat, record)
            receiver.receive(feedback)
            with pytest.raises(ValueError):
                receiver.receive(feedback)
            obs = record.after
        if limit == 3:
            with pytest.raises(ValueError, match="exhausted"):
                configured.policy.choose(obs)
        receiver.receive(
            SessionFinished(session, seat, limit, SessionEndReason.CANCELLED)
        )
        with pytest.raises(ValueError, match="active"):
            configured.policy.choose(obs)


def test_wrong_committed_move_is_rejected_without_advancing() -> None:
    configured = PlaybackSelection().opponent((20, 30), CATALOGUE).prepare()
    (receiver,) = configured.feedback
    game = MatrixEnvironment(ZeroSumMatrixRules(SPEC))
    session = SessionId(uuid4())
    before = game.reset(SessionContext(session)).first
    receiver.receive(SessionStarted(session, PlayerId.FIRST, before))
    decision = DecisionId(session, 1)
    bad = game.step(JointAction(decision, PlayerPair(10, 10))).players.first
    with pytest.raises(ValueError, match="playback record"):
        receiver.receive(RoundCompleted(decision, PlayerId.FIRST, bad))
    assert configured.policy.choose(before) == 20
