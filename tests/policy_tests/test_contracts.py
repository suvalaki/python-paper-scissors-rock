"""Every strategy satisfies the same generic lifecycle and determinism contract."""

from dataclasses import replace
from uuid import UUID

import pytest

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.feedback import (
    SessionEndReason,
    SessionFinished,
    SessionStarted,
)
from game_engine.domain.identities import PlayerId, SessionId
from game_engine.domain.specification import MatrixSpecification
from policy_support.builders.base import HistoryPolicyBuilder

from .cases import BUILDERS
from .support import CATALOGUE, SPECIFICATION, Harness, harness


@pytest.mark.parametrize("builder", BUILDERS)
@pytest.mark.parametrize("player", tuple(PlayerId))
def test_cold_start_repeatability_seed_independence_and_reset(
    builder: HistoryPolicyBuilder[int], player: PlayerId
) -> None:
    first = Harness(builder.build(CATALOGUE, seed=0), SPECIFICATION, player)
    second = Harness(builder.build(CATALOGUE, seed=99), SPECIFICATION, player)
    assert first.choose() == second.choose() == 0
    for own, opponent in ((1, 2), (2, 2), (0, 1), (2, 0), (1, 1)):
        first.advance(own, opponent)
        second.advance(own, opponent)
        assert first.choose() == first.choose() == second.choose()
    first.finish()
    reused = Harness(first.policy, SPECIFICATION, player)
    pristine = Harness(builder.build(CATALOGUE), SPECIFICATION, player)
    assert reused.choose() == 0
    for own, opponent in (
        (1, 0),
        (0, 2),
        (2, 1),
        (1, 1),
        (2, 0),
        (0, 1),
        (0, 0),
        (2, 2),
        (1, 2),
    ):
        reused.advance(own, opponent)
        pristine.advance(own, opponent)
        assert reused.choose() == pristine.choose()
    reused.finish(SessionEndReason.CANCELLED)


@pytest.mark.parametrize("builder", BUILDERS)
@pytest.mark.parametrize("actions", [(9,), (9, 3), (9, 3, 7, 4)])
def test_arbitrary_catalogues_and_catalogue_order_ties(
    builder: HistoryPolicyBuilder[int], actions: tuple[int, ...]
) -> None:
    catalogue = ChoiceCatalogue(actions)
    specification = MatrixSpecification(
        catalogue, tuple(tuple(0.0 for _ in actions) for _ in actions)
    )
    game = Harness(builder.build(catalogue), specification)
    assert game.choose() == actions[0]
    game.advance(actions[0], actions[-1])
    assert game.choose() in actions
    # Every reward-based response ties; reactive imitation can copy last.
    if len(actions) == 1:
        assert game.choose() == actions[0]
    game.finish()


def test_reject_inactive_and_mismatched_observations_without_changing_memory() -> None:
    game = harness(BUILDERS[0])
    initial = game.observation
    with pytest.raises(ValueError, match="observation"):
        game.policy.choose(replace(initial, player=PlayerId.SECOND))
    with pytest.raises(ValueError, match="finish"):
        game.policy.receive(SessionStarted(game.session, game.player, initial))
    game.finish()
    with pytest.raises(ValueError, match="active"):
        game.policy.choose(initial)
    # Finish can arrive before start after another component failed initialization.
    game.finish(SessionEndReason.FAILED)
    resumed = Harness(game.policy, SPECIFICATION)
    assert resumed.choose() == 0


def test_start_validates_catalogue_player_session_and_fresh_state() -> None:
    game = harness(BUILDERS[0])
    initial = game.observation
    game.advance(0, 1)
    nonempty = game.observation
    game.finish()
    invalid = (
        SessionStarted(SessionId(UUID(int=2)), game.player, initial),
        SessionStarted(game.session, PlayerId.SECOND, initial),
        SessionStarted(game.session, game.player, nonempty),
        SessionStarted(
            game.session,
            game.player,
            replace(
                initial,
                specification=MatrixSpecification(
                    ChoiceCatalogue((2, 1, 0)), SPECIFICATION.rewards
                ),
            ),
        ),
    )
    for event in invalid:
        with pytest.raises(ValueError, match="fresh compatible"):
            game.policy.receive(event)
    assert Harness(game.policy, SPECIFICATION).choose() == 0


def test_finish_checks_identity_and_nonregression_but_allows_failed_delivery_gap() -> (
    None
):
    game = harness(BUILDERS[0])
    game.advance(0, 0)
    for event in (
        SessionFinished(
            SessionId(UUID(int=2)), game.player, 1, SessionEndReason.FAILED
        ),
        SessionFinished(game.session, PlayerId.SECOND, 1, SessionEndReason.FAILED),
        SessionFinished(game.session, game.player, 0, SessionEndReason.FAILED),
    ):
        with pytest.raises(ValueError, match="progress"):
            game.policy.receive(event)
    game.policy.receive(
        SessionFinished(game.session, game.player, 2, SessionEndReason.FAILED)
    )
    assert Harness(game.policy, SPECIFICATION).choose() == 0
