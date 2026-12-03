"""Condition on the predecessor, not the action or outcome being predicted."""

import pytest

from game_engine.domain.identities import PlayerId
from outcome_conditioned_policy.builder import OutcomeConditionedPolicyBuilder
from transition_response_policy.builder import TransitionResponsePolicyBuilder

from .support import harness


@pytest.mark.parametrize("player", tuple(PlayerId))
def test_outcome_conditions_on_opponent_previous_reward(player: PlayerId) -> None:
    game = harness(OutcomeConditionedPolicyBuilder[int](), player)
    # Opponent wins with paper, then chooses scissors after winning.
    # The latest paper win should therefore forecast scissors and choose rock.
    for own, opponent in ((0, 1), (0, 2), (0, 1)):
        game.advance(own, opponent)
    assert game.choose() == 0
    # The opponent has not yet chosen after a draw: use unconditional counts.
    game.advance(1, 1)
    assert game.choose() == 2


@pytest.mark.parametrize("player", tuple(PlayerId))
def test_outcome_unseen_backoff_and_each_outcome(player: PlayerId) -> None:
    game = harness(OutcomeConditionedPolicyBuilder[int](), player)
    game.advance(0, 0)  # Draw has no successor yet.
    assert game.choose() == 1
    game.advance(1, 0)  # Following a draw, opponent chooses rock and loses.
    assert game.choose() == 1
    game.advance(0, 1)  # Following a loss, opponent chooses paper and wins.
    assert game.choose() == 1
    game.advance(1, 0)  # Following a win, rock; current outcome is another loss.
    assert game.choose() == 2  # Loss successor was paper, despite rock's majority.


@pytest.mark.parametrize("player", tuple(PlayerId))
def test_transition_response_and_unseen_backoff(player: PlayerId) -> None:
    game = harness(TransitionResponsePolicyBuilder[int](), player)
    game.advance(0, 0)
    assert game.choose() == 1
    game.advance(0, 1)
    assert game.choose() == 1  # Paper has not had a successor: cumulative fallback.
    game.advance(0, 0)
    assert game.choose() == 2  # Rock -> paper, irrespective of rock's majority.
    game.advance(0, 1)
    assert game.choose() == 1  # Paper -> rock.
